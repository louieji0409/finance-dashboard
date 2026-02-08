"""
Reporting service – generates P&L reports from mapped transactions.

The report structure follows the QuickBooks P&L template defined in
backend/app/templates/quickbooks_pl_template.json.

TODO: ===================================================================
  1. Upload your actual QuickBooks P&L template (see template file for format).
  2. Adjust SECTION_ORDER and account_type groupings to match your template.
=====================================================================
"""

import json
from typing import Optional
from sqlalchemy import extract, func
from sqlalchemy.orm import Session

from app.models.schemas import Transaction, Account, AccountType, TransactionStatus
from app.models.pydantic_schemas import PLReport, PLSection, PLLineItem
from app.config import QUICKBOOKS_PL_TEMPLATE_PATH


# Default section ordering – mirrors a standard QuickBooks P&L
SECTION_ORDER = [
    ("Income", AccountType.INCOME),
    ("Cost of Goods Sold", AccountType.COST_OF_GOODS_SOLD),
    ("Expenses", AccountType.EXPENSE),
    ("Other Income", AccountType.OTHER_INCOME),
    ("Other Expense", AccountType.OTHER_EXPENSE),
]


def _load_template() -> Optional[dict]:
    """Load the QuickBooks P&L template if it exists."""
    if QUICKBOOKS_PL_TEMPLATE_PATH.exists():
        with open(QUICKBOOKS_PL_TEMPLATE_PATH) as f:
            return json.load(f)
    return None


def _aggregate_by_account(db: Session, year: int, month: int, account_type: AccountType):
    """Sum transaction amounts grouped by account for a given period."""
    rows = (
        db.query(
            Account.code,
            Account.name,
            Account.display_order,
            func.sum(Transaction.amount).label("total"),
        )
        .join(Transaction, Transaction.account_id == Account.id)
        .filter(
            Account.account_type == account_type,
            Transaction.status.in_([TransactionStatus.MAPPED, TransactionStatus.MANUALLY_OVERRIDDEN]),
            extract("year", Transaction.date) == year,
            extract("month", Transaction.date) == month,
        )
        .group_by(Account.id)
        .order_by(Account.display_order, Account.code)
        .all()
    )
    return rows


def generate_pl_report(db: Session, year: int, month: int) -> PLReport:
    template = _load_template()

    sections: list[PLSection] = []

    for section_name, acct_type in SECTION_ORDER:
        rows = _aggregate_by_account(db, year, month, acct_type)
        line_items = [
            PLLineItem(account_code=r.code, account_name=r.name, amount=round(r.total, 2))
            for r in rows
        ]
        section_total = round(sum(li.amount for li in line_items), 2)

        # TODO: If using a custom template, apply template-specific ordering,
        # renamed labels, and sub-section groupings here.
        if template and section_name in template.get("sections", {}):
            tmpl_section = template["sections"][section_name]
            # Re-order line items to match template account order
            ordered_codes = tmpl_section.get("account_order", [])
            if ordered_codes:
                code_map = {li.account_code: li for li in line_items}
                ordered = [code_map[c] for c in ordered_codes if c in code_map]
                remaining = [li for li in line_items if li.account_code not in ordered_codes]
                line_items = ordered + remaining

        sections.append(
            PLSection(section_name=section_name, line_items=line_items, total=section_total)
        )

    # Net Income = Income - COGS - Expenses + Other Income - Other Expense
    income = next((s.total for s in sections if s.section_name == "Income"), 0)
    cogs = next((s.total for s in sections if s.section_name == "Cost of Goods Sold"), 0)
    expenses = next((s.total for s in sections if s.section_name == "Expenses"), 0)
    other_inc = next((s.total for s in sections if s.section_name == "Other Income"), 0)
    other_exp = next((s.total for s in sections if s.section_name == "Other Expense"), 0)

    net_income = round(income - abs(cogs) - abs(expenses) + other_inc - abs(other_exp), 2)

    month_names = [
        "", "January", "February", "March", "April", "May", "June",
        "July", "August", "September", "October", "November", "December",
    ]

    return PLReport(
        year=year,
        month=month,
        title=f"Profit & Loss – {month_names[month]} {year}",
        sections=sections,
        net_income=net_income,
    )


def generate_pl_comparison(db: Session, year: int, months: list[int]) -> dict:
    """Generate side-by-side P&L for multiple months."""
    reports = []
    for m in sorted(months):
        reports.append(generate_pl_report(db, year, m))

    return {
        "year": year,
        "months": sorted(months),
        "reports": [r.model_dump() for r in reports],
    }
