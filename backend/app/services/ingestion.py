"""
Data ingestion service — parses uploaded CSV / Excel files into Transaction rows.

TODO: ===================================================================
  The column-mapping logic below assumes a generic format:
    - "date"        → transaction date
    - "description" → payee / memo
    - "amount"      → signed dollar amount (positive = income, negative = expense)

  If your bank / credit-card / ledger exports use different column names
  (e.g. "Date", "Payee", "Debit", "Credit"), update COLUMN_MAP and the
  normalize_row() function below.
=====================================================================
"""

from pathlib import Path
from datetime import date
import pandas as pd
from sqlalchemy.orm import Session

from app.models.schemas import UploadBatch, Transaction, TransactionStatus

# ---------------------------------------------------------------------------
# TODO: Update these mappings to match your actual export columns.
# Keys = canonical names used internally, Values = column header in your file.
# ---------------------------------------------------------------------------
COLUMN_MAP = {
    "date": "date",
    "description": "description",
    "amount": "amount",
    # If your file has separate debit/credit columns instead of a single amount:
    # "debit": "debit",
    # "credit": "credit",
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
    """Rename columns from the uploaded file to canonical internal names."""
    # Case-insensitive lookup
    lower_cols = {c.lower().strip(): c for c in df.columns}

    rename = {}
    for canonical, expected in COLUMN_MAP.items():
        if expected.lower() in lower_cols:
            rename[lower_cols[expected.lower()]] = canonical

    df = df.rename(columns=rename)

    # TODO: If your file uses separate debit/credit columns, merge them:
    # if "debit" in df.columns and "credit" in df.columns:
    #     df["amount"] = df["credit"].fillna(0) - df["debit"].fillna(0)

    required = {"date", "description", "amount"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(
            f"Missing required columns after mapping: {missing}. "
            f"Available columns: {list(df.columns)}. "
            f"Update COLUMN_MAP in services/ingestion.py to match your file."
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

    # Coerce date column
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
        txn = Transaction(
            batch_id=batch.id,
            date=row["date"].date() if hasattr(row["date"], "date") else row["date"],
            description=str(row["description"]).strip(),
            amount=float(row["amount"]),
            original_category=str(row.get("category", "")) if "category" in df.columns else None,
            status=TransactionStatus.PENDING,
        )
        db.add(txn)

    batch.status = "parsed"
    db.commit()
    db.refresh(batch)
    return batch
