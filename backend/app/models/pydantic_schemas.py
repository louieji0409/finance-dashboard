from pydantic import BaseModel
from typing import Optional
from datetime import date, datetime
from app.models.schemas import (
    AccountType,
    TransactionStatus,
    DocumentType,
    DocumentStatus,
    InvoiceDirection,
)


# ---------------------------------------------------------------------------
# Account
# ---------------------------------------------------------------------------
class AccountCreate(BaseModel):
    code: str
    name: str
    account_type: AccountType
    parent_id: Optional[int] = None
    description: Optional[str] = None
    display_order: int = 0
    opening_balance: float = 0.0


class AccountUpdate(BaseModel):
    name: Optional[str] = None
    account_type: Optional[AccountType] = None
    parent_id: Optional[int] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None
    display_order: Optional[int] = None
    opening_balance: Optional[float] = None


class AccountOut(BaseModel):
    id: int
    code: str
    name: str
    account_type: AccountType
    parent_id: Optional[int]
    description: Optional[str]
    is_active: bool
    display_order: int
    opening_balance: float = 0.0

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Upload Batch
# ---------------------------------------------------------------------------
class UploadBatchOut(BaseModel):
    id: int
    filename: str
    upload_date: datetime
    period_year: int
    period_month: int
    row_count: int
    status: str

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Transaction
# ---------------------------------------------------------------------------
class TransactionOut(BaseModel):
    id: int
    batch_id: int
    date: date
    description: str
    amount: float
    original_category: Optional[str]
    account_id: Optional[int]
    status: TransactionStatus
    memo: Optional[str]
    document_id: Optional[int] = None
    ai_confidence: Optional[float] = None
    ai_rationale: Optional[str] = None

    model_config = {"from_attributes": True}


class TransactionUpdate(BaseModel):
    account_id: Optional[int] = None
    status: Optional[TransactionStatus] = None
    memo: Optional[str] = None


# ---------------------------------------------------------------------------
# Mapping Rule
# ---------------------------------------------------------------------------
class MappingRuleCreate(BaseModel):
    pattern: str
    match_type: str = "contains"
    account_id: int
    priority: int = 0


class MappingRuleUpdate(BaseModel):
    pattern: Optional[str] = None
    match_type: Optional[str] = None
    account_id: Optional[int] = None
    priority: Optional[int] = None
    is_active: Optional[bool] = None


class MappingRuleOut(BaseModel):
    id: int
    pattern: str
    match_type: str
    account_id: int
    priority: int
    is_active: bool

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Report request / response
# ---------------------------------------------------------------------------
class PLReportRequest(BaseModel):
    year: int
    month: int


class PLReportCompareRequest(BaseModel):
    year: int
    months: list[int]


class PLLineItem(BaseModel):
    account_code: str
    account_name: str
    amount: float


class PLSection(BaseModel):
    section_name: str
    line_items: list[PLLineItem]
    total: float


class PLReport(BaseModel):
    year: int
    month: int
    title: str
    sections: list[PLSection]
    net_income: float


# ---------------------------------------------------------------------------
# Documents (AI-processed source files)
# ---------------------------------------------------------------------------
class DocumentOut(BaseModel):
    id: int
    filename: str
    doc_type: DocumentType
    status: DocumentStatus
    period_year: Optional[int]
    period_month: Optional[int]
    error: Optional[str]
    upload_date: datetime

    model_config = {"from_attributes": True}


class InvoiceLineItemOut(BaseModel):
    id: int
    description: str
    quantity: Optional[float]
    unit_price: Optional[float]
    amount: float

    model_config = {"from_attributes": True}


class InvoiceOut(BaseModel):
    id: int
    document_id: Optional[int]
    direction: InvoiceDirection
    counterparty: str
    invoice_number: Optional[str]
    issue_date: Optional[date]
    due_date: Optional[date]
    currency: Optional[str]
    subtotal: Optional[float]
    tax: Optional[float]
    total: float
    is_paid: bool
    line_items: list[InvoiceLineItemOut] = []

    model_config = {"from_attributes": True}


class InvoiceUpdate(BaseModel):
    is_paid: Optional[bool] = None
    counterparty: Optional[str] = None
    total: Optional[float] = None


class DocumentDetail(DocumentOut):
    """A document plus everything the AI engine produced from it."""
    transactions: list[TransactionOut] = []
    invoice: Optional[InvoiceOut] = None


# ---------------------------------------------------------------------------
# Classification result
# ---------------------------------------------------------------------------
class ClassifyResult(BaseModel):
    classified: int
    unclassified: int
    transactions: list[TransactionOut] = []


# ---------------------------------------------------------------------------
# Balance Sheet
# ---------------------------------------------------------------------------
class BSLineItem(BaseModel):
    account_code: str
    account_name: str
    amount: float


class BSSection(BaseModel):
    section_name: str
    line_items: list[BSLineItem]
    total: float


class BalanceSheet(BaseModel):
    year: int
    month: int
    title: str
    as_of: str
    assets: BSSection
    liabilities: BSSection
    equity: BSSection
    total_liabilities_and_equity: float
    balanced: bool
