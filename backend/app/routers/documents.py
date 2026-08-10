"""
Documents router — the CPA agent's front door.

Upload a bank/credit-card statement or an invoice (PDF or image) and the AI
engine reads it:
  - statements  -> a batch of Transactions (ready to classify)
  - invoices    -> a structured Invoice (accounts payable / receivable)

Then classify the extracted transactions into the chart of accounts with one
call to /api/documents/{id}/classify (or the batch-wide transactions endpoint).
"""

import json
from datetime import date, datetime
from pathlib import Path

from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.config import UPLOAD_DIR
from app.models.schemas import (
    Document,
    DocumentType,
    DocumentStatus,
    Invoice,
    InvoiceLineItem,
    InvoiceDirection,
    UploadBatch,
    Transaction,
    TransactionStatus,
)
from app.models.pydantic_schemas import DocumentOut, DocumentDetail, InvoiceOut
from app.services import ai_extraction

router = APIRouter()

_SUPPORTED = ("pdf", "png", "jpg", "jpeg", "gif", "webp")


def _parse_date(value):
    if not value:
        return None
    try:
        return datetime.strptime(value[:10], "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return None


@router.get("/", response_model=list[DocumentOut])
def list_documents(db: Session = Depends(get_db)):
    return db.query(Document).order_by(Document.upload_date.desc()).all()


@router.get("/{doc_id}", response_model=DocumentDetail)
def get_document(doc_id: int, db: Session = Depends(get_db)):
    doc = db.query(Document).get(doc_id)
    if not doc:
        raise HTTPException(404, "Document not found")
    return doc


@router.post("/", response_model=DocumentDetail, status_code=201)
def upload_document(
    file: UploadFile = File(...),
    doc_type: DocumentType = Form(...),
    period_year: int = Form(None),
    period_month: int = Form(None),
    db: Session = Depends(get_db),
):
    """Upload a statement or invoice PDF/image and run AI extraction on it."""
    if not file.filename:
        raise HTTPException(400, "No file provided")
    suffix = file.filename.rsplit(".", 1)[-1].lower()
    if suffix not in _SUPPORTED:
        raise HTTPException(
            400, f"Unsupported file type '.{suffix}'. Supported: {', '.join(_SUPPORTED)}"
        )

    file_bytes = file.file.read()

    # Persist the raw file for auditing.
    dest = UPLOAD_DIR / file.filename
    with open(dest, "wb") as f:
        f.write(file_bytes)

    doc = Document(
        filename=file.filename,
        doc_type=doc_type,
        status=DocumentStatus.UPLOADED,
        period_year=period_year,
        period_month=period_month,
    )
    db.add(doc)
    db.flush()

    try:
        if doc_type == DocumentType.INVOICE:
            _extract_invoice(db, doc, file_bytes, suffix)
        else:
            _extract_statement(db, doc, file_bytes, suffix, period_year, period_month)
        doc.status = DocumentStatus.EXTRACTED
    except ai_extraction.AIConfigError as e:
        db.rollback()
        raise HTTPException(503, str(e))
    except ai_extraction.AIExtractionError as e:
        doc.status = DocumentStatus.FAILED
        doc.error = str(e)
        db.commit()
        db.refresh(doc)
        raise HTTPException(422, str(e))

    db.commit()
    db.refresh(doc)
    return doc


def _extract_statement(db, doc, file_bytes, suffix, year, month):
    result = ai_extraction.extract_statement(file_bytes, suffix)
    doc.extracted_json = json.dumps(
        {
            "account_holder": result.account_holder,
            "statement_period": result.statement_period,
            "currency": result.currency,
            "count": len(result.transactions),
        }
    )

    # One upload batch per statement document, so it slots into the existing
    # transaction/reporting flow.
    batch = UploadBatch(
        filename=doc.filename,
        period_year=year or 0,
        period_month=month or 0,
        row_count=len(result.transactions),
        status="parsed",
    )
    db.add(batch)
    db.flush()

    for t in result.transactions:
        txn_date = _parse_date(t.date)
        if txn_date is None:
            continue
        db.add(
            Transaction(
                batch_id=batch.id,
                document_id=doc.id,
                date=txn_date,
                description=t.description,
                amount=t.amount,
                status=TransactionStatus.PENDING,
            )
        )


def _extract_invoice(db, doc, file_bytes, suffix):
    result = ai_extraction.extract_invoice(file_bytes, suffix)
    doc.extracted_json = json.dumps({"counterparty": result.counterparty, "total": result.total})

    invoice = Invoice(
        document_id=doc.id,
        direction=InvoiceDirection(result.direction),
        counterparty=result.counterparty,
        invoice_number=result.invoice_number,
        issue_date=_parse_date(result.issue_date),
        due_date=_parse_date(result.due_date),
        currency=result.currency,
        subtotal=result.subtotal,
        tax=result.tax,
        total=result.total,
    )
    db.add(invoice)
    db.flush()
    for li in result.line_items:
        db.add(
            InvoiceLineItem(
                invoice_id=invoice.id,
                description=li.description,
                quantity=li.quantity,
                unit_price=li.unit_price,
                amount=li.amount,
            )
        )


@router.post("/{doc_id}/classify", response_model=DocumentDetail)
def classify_document(
    doc_id: int,
    min_confidence: float = 0.5,
    db: Session = Depends(get_db),
):
    """Run AI classification on the transactions extracted from this document."""
    doc = db.query(Document).get(doc_id)
    if not doc:
        raise HTTPException(404, "Document not found")

    txns = [t for t in doc.transactions if t.status == TransactionStatus.PENDING]
    if not txns:
        return doc

    from app.services.classification import classify_and_apply

    try:
        classify_and_apply(db, txns, min_confidence=min_confidence)
    except ai_extraction.AIConfigError as e:
        raise HTTPException(503, str(e))
    except ai_extraction.AIExtractionError as e:
        raise HTTPException(422, str(e))

    db.commit()
    db.refresh(doc)
    return doc


@router.delete("/{doc_id}", status_code=204)
def delete_document(doc_id: int, db: Session = Depends(get_db)):
    doc = db.query(Document).get(doc_id)
    if not doc:
        raise HTTPException(404, "Document not found")
    # Detach transactions from batches created for this document, then remove.
    for txn in list(doc.transactions):
        db.delete(txn)
    if doc.invoice:
        db.delete(doc.invoice)
    db.delete(doc)
    db.commit()
