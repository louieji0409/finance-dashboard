"""
Reporting service -- generates monthly expense summaries from categorized transactions.
"""

from sqlalchemy import extract
from sqlalchemy.orm import Session

from app.models.schemas import Transaction
from app.models.pydantic_schemas import (
    ExpenseReport,
    CategorySummary,
    TopTransaction,
)

MONTH_NAMES = [
    "", "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]


def generate_expense_report(db: Session, year: int, month: int) -> ExpenseReport:
    """Generate a monthly expense summary with category breakdowns and top transactions."""

    txns = (
        db.query(Transaction)
        .filter(
            extract("year", Transaction.date) == year,
            extract("month", Transaction.date) == month,
        )
        .order_by(Transaction.date)
        .all()
    )

    # Separate expenses (negative amounts) from income (positive)
    expenses = [t for t in txns if t.amount < 0]
    income_txns = [t for t in txns if t.amount >= 0]

    total_spend = round(sum(abs(t.amount) for t in expenses), 2)
    total_income = round(sum(t.amount for t in income_txns), 2)

    # Category breakdown (expenses only)
    cat_totals: dict[str, dict] = {}
    for t in expenses:
        cat = t.category or "Other"
        if cat not in cat_totals:
            cat_totals[cat] = {"total": 0.0, "count": 0}
        cat_totals[cat]["total"] += abs(t.amount)
        cat_totals[cat]["count"] += 1

    categories = []
    for cat, data in sorted(cat_totals.items(), key=lambda x: x[1]["total"], reverse=True):
        pct = round((data["total"] / total_spend * 100) if total_spend > 0 else 0, 1)
        categories.append(
            CategorySummary(
                category=cat,
                total=round(data["total"], 2),
                count=data["count"],
                percentage=pct,
            )
        )

    # Top transactions by absolute amount
    sorted_by_amount = sorted(txns, key=lambda t: abs(t.amount), reverse=True)
    top_transactions = [
        TopTransaction(
            date=t.date,
            description=t.description,
            amount=t.amount,
            category=t.category,
        )
        for t in sorted_by_amount[:10]
    ]

    return ExpenseReport(
        year=year,
        month=month,
        title=f"Expense Report -- {MONTH_NAMES[month]} {year}",
        total_spend=total_spend,
        total_income=total_income,
        transaction_count=len(txns),
        categories=categories,
        top_transactions=top_transactions,
    )
