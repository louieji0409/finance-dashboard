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
    INCOME = "income"
    COST_OF_GOODS_SOLD = "cost_of_goods_sold"
    EXPENSE = "expense"
    OTHER_INCOME = "other_income"
    OTHER_EXPENSE = "other_expense"


class TransactionStatus(str, enum.Enum):
    PENDING = "pending"
    MAPPED = "mapped"
    MANUALLY_OVERRIDDEN = "manually_overridden"
    EXCLUDED = "excluded"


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
    created_at = Column(DateTime, default=datetime.utcnow)

    batch = relationship("UploadBatch", back_populates="transactions")
    account = relationship("Account", back_populates="transactions")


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


# ---------------------------------------------------------------------------
# Earnings agent – public companies to track
# ---------------------------------------------------------------------------
class WatchlistCompany(Base):
    __tablename__ = "watchlist_companies"

    id = Column(Integer, primary_key=True, index=True)
    ticker = Column(String(20), unique=True, nullable=False, index=True)
    cik = Column(String(10), nullable=True)  # zero-padded SEC CIK, resolved on demand
    name = Column(String(300), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    analyses = relationship(
        "EarningsAnalysis", back_populates="company", cascade="all, delete-orphan"
    )


# ---------------------------------------------------------------------------
# Earnings agent – one analysis per (company, filing period)
# ---------------------------------------------------------------------------
class EarningsAnalysis(Base):
    __tablename__ = "earnings_analyses"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(
        Integer, ForeignKey("watchlist_companies.id"), nullable=False, index=True
    )
    ticker = Column(String(20), nullable=False, index=True)
    cik = Column(String(10), nullable=True)

    form_type = Column(String(20), nullable=True)  # 10-Q | 10-K
    fiscal_period = Column(String(30), nullable=True)  # e.g. "Q2 FY2025"
    filing_date = Column(Date, nullable=True)
    period_end = Column(Date, nullable=True, index=True)
    accession_number = Column(String(30), nullable=True)

    # Computed metrics + Claude narrative are stored as JSON text so the shape
    # can evolve without a migration.
    metrics_json = Column(Text, nullable=True)
    summary = Column(Text, nullable=True)
    highlights_json = Column(Text, nullable=True)
    risks_json = Column(Text, nullable=True)
    llm_model = Column(String(100), nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    company = relationship("WatchlistCompany", back_populates="analyses")
