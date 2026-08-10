from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    Date,
    DateTime,
    ForeignKey,
    Boolean,
    Text,
    Enum as SAEnum,
)
from sqlalchemy.orm import relationship
from datetime import datetime
import enum

from app.database import Base


class AccountType(str, enum.Enum):
    # Profit & Loss accounts
    INCOME = "income"
    COST_OF_GOODS_SOLD = "cost_of_goods_sold"
    EXPENSE = "expense"
    OTHER_INCOME = "other_income"
    OTHER_EXPENSE = "other_expense"
    # Balance sheet accounts
    ASSET = "asset"
    LIABILITY = "liability"
    EQUITY = "equity"


# Account types that appear on the Profit & Loss statement.
PL_ACCOUNT_TYPES = {
    AccountType.INCOME,
    AccountType.COST_OF_GOODS_SOLD,
    AccountType.EXPENSE,
    AccountType.OTHER_INCOME,
    AccountType.OTHER_EXPENSE,
}

# Account types that appear on the Balance Sheet.
BALANCE_SHEET_ACCOUNT_TYPES = {
    AccountType.ASSET,
    AccountType.LIABILITY,
    AccountType.EQUITY,
}


class TransactionStatus(str, enum.Enum):
    PENDING = "pending"
    MAPPED = "mapped"
    MANUALLY_OVERRIDDEN = "manually_overridden"
    EXCLUDED = "excluded"


class DocumentType(str, enum.Enum):
    BANK_STATEMENT = "bank_statement"
    CREDIT_CARD_STATEMENT = "credit_card_statement"
    INVOICE = "invoice"


class DocumentStatus(str, enum.Enum):
    UPLOADED = "uploaded"
    EXTRACTED = "extracted"
    FAILED = "failed"


class InvoiceDirection(str, enum.Enum):
    PAYABLE = "payable"      # a bill we owe a vendor (accounts payable)
    RECEIVABLE = "receivable"  # an invoice we issued a customer (accounts receivable)


# ---------------------------------------------------------------------------
# Chart of Accounts
# ---------------------------------------------------------------------------
class Account(Base):
    __tablename__ = "accounts"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(20), unique=True, nullable=False, index=True)
    name = Column(String(200), nullable=False)
    account_type = Column(SAEnum(AccountType), nullable=False)
    parent_id = Column(Integer, ForeignKey("accounts.id"), nullable=True)
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)
    display_order = Column(Integer, default=0)
    # Opening balance for balance-sheet accounts (assets/liabilities/equity).
    opening_balance = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)

    parent = relationship("Account", remote_side=[id], backref="children")
    transactions = relationship("Transaction", back_populates="account")


# ---------------------------------------------------------------------------
# Upload batches – one per file upload
# ---------------------------------------------------------------------------
class UploadBatch(Base):
    __tablename__ = "upload_batches"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String(500), nullable=False)
    upload_date = Column(DateTime, default=datetime.utcnow)
    period_year = Column(Integer, nullable=False)
    period_month = Column(Integer, nullable=False)
    row_count = Column(Integer, default=0)
    status = Column(String(50), default="uploaded")

    transactions = relationship("Transaction", back_populates="batch")


# ---------------------------------------------------------------------------
# Individual transactions
# ---------------------------------------------------------------------------
class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    batch_id = Column(Integer, ForeignKey("upload_batches.id"), nullable=False)
    date = Column(Date, nullable=False)
    description = Column(Text, nullable=False)
    amount = Column(Float, nullable=False)
    original_category = Column(String(200), nullable=True)
    account_id = Column(Integer, ForeignKey("accounts.id"), nullable=True)
    status = Column(SAEnum(TransactionStatus), default=TransactionStatus.PENDING)
    memo = Column(Text, nullable=True)
    # Source document this transaction was extracted from (if any).
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=True)
    # AI classification metadata.
    ai_confidence = Column(Float, nullable=True)
    ai_rationale = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    batch = relationship("UploadBatch", back_populates="transactions")
    account = relationship("Account", back_populates="transactions")
    document = relationship("Document", back_populates="transactions")


# ---------------------------------------------------------------------------
# Source documents – uploaded PDFs / images processed by the AI engine
# ---------------------------------------------------------------------------
class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String(500), nullable=False)
    doc_type = Column(SAEnum(DocumentType), nullable=False)
    status = Column(SAEnum(DocumentStatus), default=DocumentStatus.UPLOADED)
    period_year = Column(Integer, nullable=True)
    period_month = Column(Integer, nullable=True)
    # Raw structured JSON returned by the extraction model, for auditing.
    extracted_json = Column(Text, nullable=True)
    error = Column(Text, nullable=True)
    upload_date = Column(DateTime, default=datetime.utcnow)

    transactions = relationship("Transaction", back_populates="document")
    invoice = relationship(
        "Invoice", back_populates="document", uselist=False
    )


# ---------------------------------------------------------------------------
# Invoices – accounts payable / receivable extracted from documents
# ---------------------------------------------------------------------------
class Invoice(Base):
    __tablename__ = "invoices"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=True)
    direction = Column(SAEnum(InvoiceDirection), nullable=False)
    counterparty = Column(String(300), nullable=False)
    invoice_number = Column(String(100), nullable=True)
    issue_date = Column(Date, nullable=True)
    due_date = Column(Date, nullable=True)
    currency = Column(String(10), nullable=True)
    subtotal = Column(Float, nullable=True)
    tax = Column(Float, nullable=True)
    total = Column(Float, nullable=False, default=0.0)
    is_paid = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    document = relationship("Document", back_populates="invoice")
    line_items = relationship(
        "InvoiceLineItem", back_populates="invoice", cascade="all, delete-orphan"
    )


class InvoiceLineItem(Base):
    __tablename__ = "invoice_line_items"

    id = Column(Integer, primary_key=True, index=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=False)
    description = Column(Text, nullable=False)
    quantity = Column(Float, nullable=True)
    unit_price = Column(Float, nullable=True)
    amount = Column(Float, nullable=False, default=0.0)

    invoice = relationship("Invoice", back_populates="line_items")


# ---------------------------------------------------------------------------
# Mapping rules – reusable description -> account mappings
# ---------------------------------------------------------------------------
class MappingRule(Base):
    __tablename__ = "mapping_rules"

    id = Column(Integer, primary_key=True, index=True)
    pattern = Column(String(500), nullable=False, index=True)
    match_type = Column(String(20), default="contains")  # contains | exact | regex
    account_id = Column(Integer, ForeignKey("accounts.id"), nullable=False)
    priority = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    account = relationship("Account")
