from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import extract
from typing import Optional

from app.database import get_db
from app.models.schemas import Transaction
from app.models.pydantic_schemas import TransactionOut, TransactionUpdate

router = APIRouter()

CATEGORIES = [
    "Rent & Housing", "Groceries", "Food & Dining", "Transportation", "Auto",
    "Utilities", "Subscriptions", "Shopping", "Travel", "Healthcare",
    "Insurance", "Entertainment", "Fitness", "Education", "Personal Care",
    "Gifts & Donations", "Fees & Charges", "Income", "Transfer", "Other",
]


@router.get("/", response_model=list[TransactionOut])
def list_transactions(
    batch_id: Optional[int] = None,
    category: Optional[str] = None,
    year: Optional[int] = None,
    month: Optional[int] = None,
    limit: int = Query(500, le=5000),
    offset: int = 0,
    db: Session = Depends(get_db),
):
    q = db.query(Transaction)
    if batch_id is not None:
        q = q.filter(Transaction.batch_id == batch_id)
    if category is not None:
        q = q.filter(Transaction.category == category)
    if year is not None:
        q = q.filter(extract("year", Transaction.date) == year)
    if month is not None:
        q = q.filter(extract("month", Transaction.date) == month)
    return q.order_by(Transaction.date.desc()).offset(offset).limit(limit).all()


@router.put("/{txn_id}", response_model=TransactionOut)
def update_transaction(txn_id: int, payload: TransactionUpdate, db: Session = Depends(get_db)):
    """Override the AI-assigned category for a transaction."""
    txn = db.query(Transaction).get(txn_id)
    if not txn:
        raise HTTPException(404, "Transaction not found")
    if payload.category is not None:
        txn.category = payload.category
    db.commit()
    db.refresh(txn)
    return txn


@router.get("/categories")
def list_categories():
    """Return available category options."""
    return CATEGORIES
