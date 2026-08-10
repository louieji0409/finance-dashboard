"""
Reporting service – generates P&L reports from mapped transactions.

The report structure follows the QuickBooks P&L template defined in
backend/app/templates/quickbooks_pl_template.json.

TODO: ===================================================================
  1. Upload your actual QuickBooks P&L template (see template file for format).
  2. Adjust SECTION_ORDER and account_type groupings to match your template.
=====================================================================
"""

import calendar
import json
from datetime import date
from typing import Optional
from sqlalchemy import extract, func
from sqlalchemy.orm import Session

from app.models.schemas import Transaction, Account, AccountType, TransactionStatus
from app.models.pydantic_schemas import (
    PLReport,
    PLSection,
    PLLineItem,
    BalanceSheet,
    BSSection,
    BSLineItem,
)
from app.config import QUICKBOOKS_PL_TEMPLATE_PATH

_MAPPED_STATUSES = [TransactionStatus.MAPPED, TransactionStatus.MANUALLY_OVERRIDDEN]

_MONTH_NAMES = [
    "", "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]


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


# ---------------------------------------------------------------------------
# Balance Sheet
# ---------------------------------------------------------------------------
def _period_end(year: int, month: int) -> date:
    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, last_day)


def _cumulative_net_income(db: Session, as_of: date) -> float:
    """Cumulative P&L net income for all mapped transactions through as_of.

    Uses the same signing convention as generate_pl_report:
    Net = Income - |COGS| - |Expenses| + Other Income - |Other Expense|.
    """
    totals = {}
    rows = (
        db.query(Account.account_type, func.sum(Transaction.amount))
        .join(Transaction, Transaction.account_id == Account.id)
        .filter(
            Transaction.status.in_(_MAPPED_STATUSES),
            Transaction.date <= as_of,
        )
        .group_by(Account.account_type)
        .all()
    )
    for atype, total in rows:
        totals[atype] = round(total or 0.0, 2)

    income = totals.get(AccountType.INCOME, 0.0)
    cogs = totals.get(AccountType.COST_OF_GOODS_SOLD, 0.0)
    expenses = totals.get(AccountType.EXPENSE, 0.0)
    other_inc = totals.get(AccountType.OTHER_INCOME, 0.0)
    other_exp = totals.get(AccountType.OTHER_EXPENSE, 0.0)
    return round(income - abs(cogs) - abs(expenses) + other_inc - abs(other_exp), 2)


def _bs_section(db: Session, as_of: date, account_type: AccountType) -> BSSection:
    """Build a balance-sheet section: opening balance + cumulative activity."""
    accounts = (
        db.query(Account)
        .filter(Account.account_type == account_type, Account.is_active.is_(True))
        .order_by(Account.display_order, Account.code)
        .all()
    )
    activity = dict(
        db.query(Account.id, func.sum(Transaction.amount))
        .join(Transaction, Transaction.account_id == Account.id)
        .filter(
            Account.account_type == account_type,
            Transaction.status.in_(_MAPPED_STATUSES),
            Transaction.date <= as_of,
        )
        .group_by(Account.id)
        .all()
    )

    line_items = []
    for a in accounts:
        balance = round((a.opening_balance or 0.0) + (activity.get(a.id) or 0.0), 2)
        # Skip zero-balance accounts with no opening balance to keep it clean.
        if balance == 0 and not a.opening_balance:
            continue
        line_items.append(
            BSLineItem(account_code=a.code, account_name=a.name, amount=balance)
        )
    total = round(sum(li.amount for li in line_items), 2)
    return BSSection(
        section_name=account_type.value.title().replace("_", " "),
        line_items=line_items,
        total=total,
    )


def generate_balance_sheet(db: Session, year: int, month: int) -> BalanceSheet:
    """Generate a Balance Sheet as of the last day of the given month.

    Note: this system stores single-entry transactions, so the statement is an
    approximation. Retained earnings is derived from cumulative P&L net income;
    seed opening balances on asset/liability/equity accounts for accuracy.
    """
    as_of = _period_end(year, month)

    assets = _bs_section(db, as_of, AccountType.ASSET)
    liabilities = _bs_section(db, as_of, AccountType.LIABILITY)
    equity = _bs_section(db, as_of, AccountType.EQUITY)

    # Add derived retained earnings (cumulative net income) as an equity line.
    retained = _cumulative_net_income(db, as_of)
    if retained != 0:
        equity.line_items.append(
            BSLineItem(
                account_code="RE",
                account_name="Retained Earnings (current period)",
                amount=retained,
            )
        )
        equity.total = round(equity.total + retained, 2)

    total_le = round(liabilities.total + equity.total, 2)
    balanced = abs(assets.total - total_le) < 0.01

    return BalanceSheet(
        year=year,
        month=month,
        title=f"Balance Sheet – as of {as_of.isoformat()}",
        as_of=as_of.isoformat(),
        assets=assets,
        liabilities=liabilities,
        equity=equity,
        total_liabilities_and_equity=total_le,
        balanced=balanced,
    )
