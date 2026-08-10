"""
AI extraction & classification engine — the "CPA agent" brain.

Uses the Anthropic Claude API to:
  1. Read bank / credit-card statement PDFs and pull out every transaction.
  2. Read invoice PDFs / images and pull out structured invoice fields.
  3. Classify transactions into the company's chart of accounts, the way a
     bookkeeper would, with a confidence score and a short rationale.

Credentials: the Anthropic SDK resolves the API key from the environment
(ANTHROPIC_API_KEY). Nothing is hard-coded here. If no key is configured the
functions raise AIConfigError, which the routers surface as a clean 503 so the
rest of the app keeps working without AI.
"""

from __future__ import annotations

import base64
import json
from dataclasses import dataclass
from typing import Optional

from app.services import settings_store


class AIConfigError(RuntimeError):
    """Raised when the AI engine cannot run (missing SDK or API key)."""


class AIExtractionError(RuntimeError):
    """Raised when the model response can't be turned into usable data."""


def _client():
    try:
        import anthropic
    except ImportError as e:  # pragma: no cover - dependency missing
        raise AIConfigError(
            "The 'anthropic' package is not installed. Run "
            "`pip install -r requirements.txt`."
        ) from e

    key = settings_store.get_api_key()
    if not key:
        raise AIConfigError(
            "No Anthropic API key configured. Open the Settings page and paste "
            "your key to enable the AI engine."
        )
    return anthropic.Anthropic(api_key=key)


# ---------------------------------------------------------------------------
# Document -> content block helpers
# ---------------------------------------------------------------------------
_IMAGE_MEDIA = {
    "png": "image/png",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "gif": "image/gif",
    "webp": "image/webp",
}


def _document_block(file_bytes: bytes, suffix: str) -> dict:
    """Build a Claude content block for a PDF or image, from its file bytes."""
    suffix = suffix.lower().lstrip(".")
    data = base64.standard_b64encode(file_bytes).decode("utf-8")
    if suffix == "pdf":
        return {
            "type": "document",
            "source": {
                "type": "base64",
                "media_type": "application/pdf",
                "data": data,
            },
        }
    if suffix in _IMAGE_MEDIA:
        return {
            "type": "image",
            "source": {
                "type": "base64",
                "media_type": _IMAGE_MEDIA[suffix],
                "data": data,
            },
        }
    raise AIExtractionError(
        f"Unsupported document type '.{suffix}'. Provide a PDF or image "
        f"({', '.join(_IMAGE_MEDIA)})."
    )


def _company_preamble() -> str:
    company_name, company_context = settings_store.get_company()
    parts = ["You are a meticulous CPA/bookkeeper doing a company's books."]
    if company_name:
        parts.append(f"The company is called {company_name}.")
    if company_context:
        parts.append(company_context)
    return " ".join(parts)


def _run_structured(content_blocks: list, schema: dict, system: str) -> dict:
    """Call the model and return the validated JSON object.

    The company preamble is prepended to every task-specific system prompt so
    classifications reflect the business set in Settings.
    """
    client = _client()
    resp = client.messages.create(
        model=settings_store.get_model(),
        max_tokens=16000,
        system=_company_preamble() + " " + system,
        messages=[{"role": "user", "content": content_blocks}],
        output_config={"format": {"type": "json_schema", "schema": schema}},
    )
    if resp.stop_reason == "refusal":
        raise AIExtractionError(
            "The model declined to process this document. Check the file and "
            "try again."
        )
    text = next((b.text for b in resp.content if b.type == "text"), None)
    if not text:
        raise AIExtractionError("The model returned no structured output.")
    try:
        return json.loads(text)
    except json.JSONDecodeError as e:  # pragma: no cover - defensive
        raise AIExtractionError(f"Could not parse model output: {e}") from e


# ---------------------------------------------------------------------------
# 1. Statement extraction (bank / credit card)
# ---------------------------------------------------------------------------
_STATEMENT_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "account_holder": {"type": "string"},
        "statement_period": {"type": "string"},
        "currency": {"type": "string"},
        "transactions": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "date": {"type": "string", "description": "ISO 8601, YYYY-MM-DD"},
                    "description": {"type": "string"},
                    "amount": {
                        "type": "number",
                        "description": (
                            "Signed amount. Positive = money in (deposit/credit/"
                            "income), negative = money out (withdrawal/charge/expense)."
                        ),
                    },
                },
                "required": ["date", "description", "amount"],
            },
        },
    },
    "required": ["transactions"],
}

_STATEMENT_SYSTEM = (
    "Extract EVERY transaction line from the attached bank or credit-card "
    "statement. Do not include running balances, summaries, or subtotal rows — "
    "only real dated transactions. Normalize every date to YYYY-MM-DD. Sign each "
    "amount from the company's perspective: deposits and credits that increase "
    "cash are positive; withdrawals, payments, and card charges are negative. "
    "On a credit-card statement, purchases are negative and payments/refunds are "
    "positive. Be exhaustive and accurate — this feeds the general ledger."
)


@dataclass
class ExtractedTransaction:
    date: str
    description: str
    amount: float


@dataclass
class StatementExtraction:
    account_holder: Optional[str]
    statement_period: Optional[str]
    currency: Optional[str]
    transactions: list[ExtractedTransaction]


def extract_statement(file_bytes: bytes, suffix: str) -> StatementExtraction:
    """Extract all transactions from a bank / credit-card statement document."""
    data = _run_structured(
        [
            _document_block(file_bytes, suffix),
            {"type": "text", "text": "Extract all transactions from this statement."},
        ],
        _STATEMENT_SCHEMA,
        _STATEMENT_SYSTEM,
    )
    txns = [
        ExtractedTransaction(
            date=t["date"],
            description=t["description"].strip(),
            amount=float(t["amount"]),
        )
        for t in data.get("transactions", [])
    ]
    return StatementExtraction(
        account_holder=data.get("account_holder"),
        statement_period=data.get("statement_period"),
        currency=data.get("currency"),
        transactions=txns,
    )


# ---------------------------------------------------------------------------
# 2. Invoice extraction
# ---------------------------------------------------------------------------
_INVOICE_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "direction": {
            "type": "string",
            "enum": ["payable", "receivable"],
            "description": (
                "payable = a bill the company owes a vendor; "
                "receivable = an invoice the company issued to a customer."
            ),
        },
        "counterparty": {"type": "string", "description": "Vendor or customer name"},
        "invoice_number": {"type": "string"},
        "issue_date": {"type": "string", "description": "ISO 8601, YYYY-MM-DD"},
        "due_date": {"type": "string", "description": "ISO 8601, YYYY-MM-DD"},
        "currency": {"type": "string"},
        "subtotal": {"type": "number"},
        "tax": {"type": "number"},
        "total": {"type": "number"},
        "line_items": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "description": {"type": "string"},
                    "quantity": {"type": "number"},
                    "unit_price": {"type": "number"},
                    "amount": {"type": "number"},
                },
                "required": ["description", "amount"],
            },
        },
    },
    "required": ["direction", "counterparty", "total", "line_items"],
}

_INVOICE_SYSTEM = (
    "Extract the structured fields from the attached invoice. Decide the "
    "direction: if the company is the one being billed (the 'Bill To' party), "
    "it is 'payable'; if the company issued the invoice (the 'From'/vendor party), "
    "it is 'receivable'. Normalize dates to YYYY-MM-DD. Amounts are numbers "
    "without currency symbols. Capture each line item. If a field is missing on "
    "the document, omit it rather than guessing."
)


@dataclass
class InvoiceLine:
    description: str
    quantity: Optional[float]
    unit_price: Optional[float]
    amount: float


@dataclass
class InvoiceExtraction:
    direction: str
    counterparty: str
    invoice_number: Optional[str]
    issue_date: Optional[str]
    due_date: Optional[str]
    currency: Optional[str]
    subtotal: Optional[float]
    tax: Optional[float]
    total: float
    line_items: list[InvoiceLine]


def extract_invoice(file_bytes: bytes, suffix: str) -> InvoiceExtraction:
    """Extract structured invoice data from an invoice PDF or image."""
    data = _run_structured(
        [
            _document_block(file_bytes, suffix),
            {"type": "text", "text": "Extract the structured data from this invoice."},
        ],
        _INVOICE_SCHEMA,
        _INVOICE_SYSTEM,
    )
    lines = [
        InvoiceLine(
            description=li["description"].strip(),
            quantity=li.get("quantity"),
            unit_price=li.get("unit_price"),
            amount=float(li["amount"]),
        )
        for li in data.get("line_items", [])
    ]
    return InvoiceExtraction(
        direction=data["direction"],
        counterparty=data["counterparty"].strip(),
        invoice_number=data.get("invoice_number"),
        issue_date=data.get("issue_date"),
        due_date=data.get("due_date"),
        currency=data.get("currency"),
        subtotal=data.get("subtotal"),
        tax=data.get("tax"),
        total=float(data["total"]),
        line_items=lines,
    )


# ---------------------------------------------------------------------------
# 3. Transaction classification
# ---------------------------------------------------------------------------
def _classify_schema(n: int) -> dict:
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "classifications": {
                "type": "array",
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "properties": {
                        "index": {"type": "integer"},
                        "account_code": {"type": "string"},
                        "confidence": {
                            "type": "number",
                            "description": "0.0 - 1.0",
                        },
                        "rationale": {"type": "string"},
                    },
                    "required": ["index", "account_code", "confidence"],
                },
            }
        },
        "required": ["classifications"],
    }


@dataclass
class Classification:
    index: int
    account_code: Optional[str]
    confidence: float
    rationale: Optional[str]


def classify_transactions(
    transactions: list[dict],
    accounts: list[dict],
) -> list[Classification]:
    """Assign each transaction to a chart-of-accounts code.

    `transactions` is a list of {index, date, description, amount}.
    `accounts` is a list of {code, name, account_type}.
    Returns one Classification per transaction. account_code may be None when
    the model is not confident enough to map the transaction.
    """
    if not transactions:
        return []

    accounts_text = "\n".join(
        f"  {a['code']}  {a['name']}  ({a['account_type']})" for a in accounts
    )
    txn_lines = "\n".join(
        f"  [{t['index']}] {t.get('date','')}  {t['description']}  "
        f"{t['amount']:+.2f}"
        for t in transactions
    )

    system = (
        "Classify each transaction into exactly one account from the "
        "company's chart of accounts, the way a careful bookkeeper would. Use "
        "the account CODE. Match on the payee/description and the sign of the "
        "amount (income vs expense). If no account is a reasonable fit, return "
        "an empty account_code and a low confidence rather than forcing a match. "
        "Give a brief rationale for each."
    )
    user = (
        "CHART OF ACCOUNTS:\n"
        + accounts_text
        + "\n\nTRANSACTIONS (index, date, description, signed amount):\n"
        + txn_lines
        + "\n\nReturn one classification per transaction, keyed by index."
    )

    data = _run_structured(
        [{"type": "text", "text": user}],
        _classify_schema(len(transactions)),
        system,
    )
    out = []
    for c in data.get("classifications", []):
        code = c.get("account_code") or None
        out.append(
            Classification(
                index=int(c["index"]),
                account_code=code,
                confidence=float(c.get("confidence", 0.0)),
                rationale=c.get("rationale"),
            )
        )
    return out
