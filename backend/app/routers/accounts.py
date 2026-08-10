from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Optional

from app.database import get_db
from app.models.schemas import Account, AccountType
from app.models.pydantic_schemas import AccountCreate, AccountUpdate, AccountOut

router = APIRouter()


@router.get("/", response_model=list[AccountOut])
def list_accounts(
    account_type: Optional[AccountType] = None,
    active_only: bool = True,
    db: Session = Depends(get_db),
):
    q = db.query(Account)
    if account_type:
        q = q.filter(Account.account_type == account_type)
    if active_only:
        q = q.filter(Account.is_active.is_(True))
    return q.order_by(Account.display_order, Account.code).all()


@router.post("/", response_model=AccountOut, status_code=201)
def create_account(payload: AccountCreate, db: Session = Depends(get_db)):
    if db.query(Account).filter(Account.code == payload.code).first():
        raise HTTPException(400, f"Account code '{payload.code}' already exists")
    acct = Account(**payload.model_dump())
    db.add(acct)
    db.commit()
    db.refresh(acct)
    return acct


@router.put("/{account_id}", response_model=AccountOut)
def update_account(account_id: int, payload: AccountUpdate, db: Session = Depends(get_db)):
    acct = db.query(Account).get(account_id)
    if not acct:
        raise HTTPException(404, "Account not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(acct, k, v)
    db.commit()
    db.refresh(acct)
    return acct


@router.delete("/{account_id}", status_code=204)
def delete_account(account_id: int, db: Session = Depends(get_db)):
    acct = db.query(Account).get(account_id)
    if not acct:
        raise HTTPException(404, "Account not found")
    acct.is_active = False
    db.commit()


@router.post("/seed-defaults", status_code=201)
def seed_default_accounts(db: Session = Depends(get_db)):
    """Seed a starter Chart of Accounts based on common QuickBooks P&L categories.

    TODO: Customize these defaults to match YOUR specific QuickBooks Chart of Accounts.
    """
    defaults = [
        # Income
        ("4000", "Sales / Revenue", AccountType.INCOME, 100),
        ("4100", "Service Revenue", AccountType.INCOME, 110),
        ("4200", "Other Revenue", AccountType.INCOME, 120),
        # COGS
        ("5000", "Cost of Goods Sold", AccountType.COST_OF_GOODS_SOLD, 200),
        ("5100", "Materials & Supplies", AccountType.COST_OF_GOODS_SOLD, 210),
        ("5200", "Direct Labor", AccountType.COST_OF_GOODS_SOLD, 220),
        # Expenses
        ("6000", "Payroll Expenses", AccountType.EXPENSE, 300),
        ("6100", "Rent / Lease", AccountType.EXPENSE, 310),
        ("6200", "Utilities", AccountType.EXPENSE, 320),
        ("6300", "Office Supplies", AccountType.EXPENSE, 330),
        ("6400", "Insurance", AccountType.EXPENSE, 340),
        ("6500", "Professional Fees", AccountType.EXPENSE, 350),
        ("6600", "Marketing & Advertising", AccountType.EXPENSE, 360),
        ("6700", "Travel & Meals", AccountType.EXPENSE, 370),
        ("6800", "Depreciation & Amortization", AccountType.EXPENSE, 380),
        ("6900", "Miscellaneous Expense", AccountType.EXPENSE, 390),
        # Other Income / Expense
        ("7000", "Interest Income", AccountType.OTHER_INCOME, 400),
        ("7100", "Other Income", AccountType.OTHER_INCOME, 410),
        ("8000", "Interest Expense", AccountType.OTHER_EXPENSE, 500),
        ("8100", "Other Expense", AccountType.OTHER_EXPENSE, 510),
        # Assets
        ("1000", "Cash & Bank", AccountType.ASSET, 10),
        ("1100", "Accounts Receivable", AccountType.ASSET, 20),
        ("1200", "Inventory", AccountType.ASSET, 30),
        ("1500", "Fixed Assets", AccountType.ASSET, 40),
        # Liabilities
        ("2000", "Accounts Payable", AccountType.LIABILITY, 50),
        ("2100", "Credit Card Payable", AccountType.LIABILITY, 60),
        ("2500", "Loans Payable", AccountType.LIABILITY, 70),
        # Equity
        ("3000", "Owner's Equity", AccountType.EQUITY, 80),
        ("3900", "Retained Earnings", AccountType.EQUITY, 90),
    ]
    created = 0
    for code, name, atype, order in defaults:
        if not db.query(Account).filter(Account.code == code).first():
            db.add(Account(code=code, name=name, account_type=atype, display_order=order))
            created += 1
    db.commit()
    return {"created": created}
