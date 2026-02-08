"""
Data ingestion service -- parses uploaded CSV / Excel files into Transaction rows
and automatically categorizes each transaction using AI heuristics.
"""

from pathlib import Path
import pandas as pd
from sqlalchemy.orm import Session

from app.models.schemas import UploadBatch, Transaction
from app.services.categorization import categorize_transaction

# Flexible column detection: map common column header variations to canonical names
COLUMN_ALIASES = {
    "date": ["date", "transaction date", "trans date", "posted date", "posting date"],
    "description": [
        "description", "memo", "payee", "merchant", "name",
        "transaction description", "details", "narrative",
    ],
    "amount": ["amount", "total", "sum", "value", "transaction amount"],
    "debit": ["debit", "withdrawal", "withdrawals", "out"],
    "credit": ["credit", "deposit", "deposits", "in"],
}


def _read_file(filepath: Path) -> pd.DataFrame:
    suffix = filepath.suffix.lower()
    if suffix == ".csv":
        return pd.read_csv(filepath)
    elif suffix in (".xlsx", ".xls"):
        return pd.read_excel(filepath)
    else:
        raise ValueError(f"Unsupported file type: {suffix}")


def _normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Map various column name formats to canonical internal names."""
    lower_cols = {c.lower().strip(): c for c in df.columns}
    rename = {}

    for canonical, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            if alias in lower_cols and canonical not in rename.values():
                rename[lower_cols[alias]] = canonical
                break

    df = df.rename(columns=rename)

    # Merge separate debit/credit columns into a single amount
    if "amount" not in df.columns and "debit" in df.columns and "credit" in df.columns:
        df["debit"] = pd.to_numeric(df["debit"], errors="coerce").fillna(0)
        df["credit"] = pd.to_numeric(df["credit"], errors="coerce").fillna(0)
        df["amount"] = df["credit"] - df["debit"]

    required = {"date", "description", "amount"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(
            f"Missing required columns: {missing}. "
            f"Available columns: {list(df.columns)}. "
            f"Expected columns like: date, description, amount (or debit/credit)."
        )
    return df


def parse_upload(
    db: Session,
    filepath: Path,
    filename: str,
    period_year: int,
    period_month: int,
) -> UploadBatch:
    df = _read_file(filepath)
    df = _normalize_columns(df)

    # Coerce types
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date"])
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0)

    batch = UploadBatch(
        filename=filename,
        period_year=period_year,
        period_month=period_month,
        row_count=len(df),
        status="uploaded",
    )
    db.add(batch)
    db.flush()

    for _, row in df.iterrows():
        desc = str(row["description"]).strip()
        amount = float(row["amount"])
        category = categorize_transaction(desc, amount)

        txn = Transaction(
            batch_id=batch.id,
            date=row["date"].date() if hasattr(row["date"], "date") else row["date"],
            description=desc,
            amount=amount,
            category=category,
        )
        db.add(txn)

    batch.status = "categorized"
    db.commit()
    db.refresh(batch)
    return batch
