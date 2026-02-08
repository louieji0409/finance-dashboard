from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
import io

from app.database import get_db
from app.models.pydantic_schemas import ExpenseReport
from app.services.reporting import generate_expense_report
from app.services.export import export_report_to_excel, export_report_to_pdf

router = APIRouter()


@router.get("/expenses", response_model=ExpenseReport)
def get_expense_report(
    year: int = Query(...),
    month: int = Query(...),
    db: Session = Depends(get_db),
):
    """Generate a monthly expense summary with category breakdowns."""
    return generate_expense_report(db, year, month)


@router.get("/expenses/export/excel")
def export_excel(
    year: int = Query(...),
    month: int = Query(...),
    db: Session = Depends(get_db),
):
    report = generate_expense_report(db, year, month)
    buf = export_report_to_excel(report)
    return StreamingResponse(
        io.BytesIO(buf),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=expenses_{year}_{month:02d}.xlsx"},
    )


@router.get("/expenses/export/pdf")
def export_pdf(
    year: int = Query(...),
    month: int = Query(...),
    db: Session = Depends(get_db),
):
    report = generate_expense_report(db, year, month)
    buf = export_report_to_pdf(report)
    return StreamingResponse(
        io.BytesIO(buf),
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=expenses_{year}_{month:02d}.pdf"},
    )
