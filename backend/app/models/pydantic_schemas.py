from pydantic import BaseModel
from typing import Optional
from datetime import date, datetime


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
    category: Optional[str]

    model_config = {"from_attributes": True}


class TransactionUpdate(BaseModel):
    category: Optional[str] = None


# ---------------------------------------------------------------------------
# Expense Report
# ---------------------------------------------------------------------------
class CategorySummary(BaseModel):
    category: str
    total: float
    count: int
    percentage: float


class TopTransaction(BaseModel):
    date: date
    description: str
    amount: float
    category: Optional[str]


class ExpenseReport(BaseModel):
    year: int
    month: int
    title: str
    total_spend: float
    total_income: float
    transaction_count: int
    categories: list[CategorySummary]
    top_transactions: list[TopTransaction]
