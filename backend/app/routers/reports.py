from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import Optional
import io

from app.database import get_db
from app.models.pydantic_schemas import PLReport
from app.services.reporting import generate_pl_report, generate_pl_comparison
from app.services.export import export_pl_to_excel, export_pl_to_pdf

router = APIRouter()


@router.get("/pl", response_model=PLReport)
def get_pl_report(
    year: int = Query(...),
    month: int = Query(...),
    db: Session = Depends(get_db),
):
    """Generate a single-month P&L report following the QuickBooks template."""
    return generate_pl_report(db, year, month)


@router.get("/pl/compare")
def get_pl_comparison(
    year: int = Query(...),
    months: str = Query(..., description="Comma-separated month numbers, e.g. '1,2,3'"),
    db: Session = Depends(get_db),
):
    """Generate a month-by-month P&L comparison."""
    month_list = [int(m.strip()) for m in months.split(",")]
    return generate_pl_comparison(db, year, month_list)


@router.get("/pl/export/excel")
def export_pl_excel(
    year: int = Query(...),
    month: int = Query(...),
    db: Session = Depends(get_db),
):
    report = generate_pl_report(db, year, month)
    buf = export_pl_to_excel(report)
    return StreamingResponse(
        io.BytesIO(buf),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=PL_{year}_{month:02d}.xlsx"},
    )


@router.get("/pl/export/pdf")
def export_pl_pdf(
    year: int = Query(...),
    month: int = Query(...),
    db: Session = Depends(get_db),
):
    report = generate_pl_report(db, year, month)
    buf = export_pl_to_pdf(report)
    return StreamingResponse(
        io.BytesIO(buf),
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=PL_{year}_{month:02d}.pdf"},
    )
