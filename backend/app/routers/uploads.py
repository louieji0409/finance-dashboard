from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from sqlalchemy.orm import Session
import shutil

from app.database import get_db
from app.config import UPLOAD_DIR
from app.models.schemas import UploadBatch
from app.models.pydantic_schemas import UploadBatchOut
from app.services.ingestion import parse_upload

router = APIRouter()


@router.get("/", response_model=list[UploadBatchOut])
def list_batches(db: Session = Depends(get_db)):
    return db.query(UploadBatch).order_by(UploadBatch.upload_date.desc()).all()


@router.post("/", response_model=UploadBatchOut, status_code=201)
def upload_file(
    file: UploadFile = File(...),
    period_year: int = Form(...),
    period_month: int = Form(...),
    db: Session = Depends(get_db),
):
    """Upload a CSV or Excel file containing monthly financial transactions.

    The file should have at minimum columns for:
    - date (transaction date)
    - description (payee / memo)
    - amount (positive = income, negative = expense — or use separate debit/credit columns)

    TODO: Adjust column-mapping expectations in services/ingestion.py to match
    your actual bank / credit-card / ledger export format.
    """
    if not file.filename:
        raise HTTPException(400, "No file provided")

    suffix = file.filename.rsplit(".", 1)[-1].lower()
    if suffix not in ("csv", "xlsx", "xls"):
        raise HTTPException(400, "Only CSV and Excel files are supported")

    # Save raw file
    dest = UPLOAD_DIR / file.filename
    with open(dest, "wb") as f:
        shutil.copyfileobj(file.file, f)

    # Parse and create records
    batch = parse_upload(
        db=db,
        filepath=dest,
        filename=file.filename,
        period_year=period_year,
        period_month=period_month,
    )
    return batch


@router.delete("/{batch_id}", status_code=204)
def delete_batch(batch_id: int, db: Session = Depends(get_db)):
    batch = db.query(UploadBatch).get(batch_id)
    if not batch:
        raise HTTPException(404, "Batch not found")
    for txn in batch.transactions:
        db.delete(txn)
    db.delete(batch)
    db.commit()
