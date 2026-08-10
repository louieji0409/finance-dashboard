"""
Classification service — turns AI classification into ledger assignments.

Wraps ai_extraction.classify_transactions and writes the results back onto the
Transaction rows (account_id, status, confidence, rationale). A transaction is
only assigned when the model's confidence clears the threshold; otherwise it is
left PENDING for human review.
"""

from sqlalchemy.orm import Session

from app.models.schemas import Transaction, Account, TransactionStatus
from app.services import ai_extraction


def classify_and_apply(
    db: Session,
    transactions: list[Transaction],
    min_confidence: float = 0.5,
) -> dict:
    """Classify the given transactions and apply high-confidence results.

    Returns a summary dict {classified, unclassified}.
    """
    if not transactions:
        return {"classified": 0, "unclassified": 0}

    accounts = (
        db.query(Account).filter(Account.is_active.is_(True)).all()
    )
    accounts_payload = [
        {"code": a.code, "name": a.name, "account_type": a.account_type.value}
        for a in accounts
    ]
    code_to_id = {a.code: a.id for a in accounts}

    txn_payload = [
        {
            "index": i,
            "date": t.date.isoformat() if t.date else "",
            "description": t.description,
            "amount": t.amount,
        }
        for i, t in enumerate(transactions)
    ]

    results = ai_extraction.classify_transactions(txn_payload, accounts_payload)
    by_index = {r.index: r for r in results}

    classified = 0
    for i, txn in enumerate(transactions):
        r = by_index.get(i)
        if r is None:
            continue
        txn.ai_confidence = r.confidence
        txn.ai_rationale = r.rationale
        account_id = code_to_id.get(r.account_code) if r.account_code else None
        if account_id is not None and r.confidence >= min_confidence:
            txn.account_id = account_id
            if txn.status == TransactionStatus.PENDING:
                txn.status = TransactionStatus.MAPPED
            classified += 1

    return {"classified": classified, "unclassified": len(transactions) - classified}
