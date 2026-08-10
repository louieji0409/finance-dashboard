from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional

from app.database import get_db
from app.models.schemas import Transaction, TransactionStatus
from app.models.pydantic_schemas import TransactionOut, TransactionUpdate, ClassifyResult

router = APIRouter()


@router.get("/", response_model=list[TransactionOut])
def list_transactions(
    batch_id: Optional[int] = None,
    status: Optional[TransactionStatus] = None,
    year: Optional[int] = None,
    month: Optional[int] = None,
    limit: int = Query(500, le=5000),
    offset: int = 0,
    db: Session = Depends(get_db),
):
    q = db.query(Transaction)
    if batch_id is not None:
        q = q.filter(Transaction.batch_id == batch_id)
    if status is not None:
        q = q.filter(Transaction.status == status)
    if year is not None:
        from sqlalchemy import extract
        q = q.filter(extract("year", Transaction.date) == year)
    if month is not None:
        from sqlalchemy import extract
        q = q.filter(extract("month", Transaction.date) == month)
    return q.order_by(Transaction.date).offset(offset).limit(limit).all()


@router.put("/{txn_id}", response_model=TransactionOut)
def update_transaction(txn_id: int, payload: TransactionUpdate, db: Session = Depends(get_db)):
    """Manually override the account assignment or status for a single transaction."""
    txn = db.query(Transaction).get(txn_id)
    if not txn:
        raise HTTPException(404, "Transaction not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(txn, k, v)
    if payload.account_id is not None and txn.status == TransactionStatus.PENDING:
        txn.status = TransactionStatus.MANUALLY_OVERRIDDEN
    db.commit()
    db.refresh(txn)
    return txn


@router.post("/apply-rules", status_code=200)
def apply_rules(
    batch_id: Optional[int] = None,
    db: Session = Depends(get_db),
):
    """Apply all active mapping rules to pending transactions."""
    from app.services.mapping import apply_mapping_rules

    count = apply_mapping_rules(db, batch_id=batch_id)
    return {"mapped": count}


@router.post("/ai-classify", response_model=ClassifyResult)
def ai_classify(
    batch_id: Optional[int] = None,
    min_confidence: float = 0.5,
    db: Session = Depends(get_db),
):
    """Use the AI engine (CPA agent) to classify PENDING transactions into
    the chart of accounts. Optionally scope to a single upload batch."""
    from fastapi import HTTPException
    from app.services.classification import classify_and_apply
    from app.services import ai_extraction

    q = db.query(Transaction).filter(Transaction.status == TransactionStatus.PENDING)
    if batch_id is not None:
        q = q.filter(Transaction.batch_id == batch_id)
    txns = q.order_by(Transaction.date).all()

    try:
        summary = classify_and_apply(db, txns, min_confidence=min_confidence)
    except ai_extraction.AIConfigError as e:
        raise HTTPException(503, str(e))
    except ai_extraction.AIExtractionError as e:
        raise HTTPException(422, str(e))

    db.commit()
    for t in txns:
        db.refresh(t)
    return ClassifyResult(
        classified=summary["classified"],
        unclassified=summary["unclassified"],
        transactions=txns,
    )
