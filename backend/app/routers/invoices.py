"""Invoices router — accounts payable / receivable extracted from documents."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.schemas import Invoice, InvoiceDirection
from app.models.pydantic_schemas import InvoiceOut, InvoiceUpdate

router = APIRouter()


@router.get("/", response_model=list[InvoiceOut])
def list_invoices(
    direction: Optional[InvoiceDirection] = None,
    unpaid_only: bool = False,
    db: Session = Depends(get_db),
):
    q = db.query(Invoice)
    if direction is not None:
        q = q.filter(Invoice.direction == direction)
    if unpaid_only:
        q = q.filter(Invoice.is_paid.is_(False))
    return q.order_by(Invoice.id.desc()).all()


@router.get("/{invoice_id}", response_model=InvoiceOut)
def get_invoice(invoice_id: int, db: Session = Depends(get_db)):
    inv = db.query(Invoice).get(invoice_id)
    if not inv:
        raise HTTPException(404, "Invoice not found")
    return inv


@router.put("/{invoice_id}", response_model=InvoiceOut)
def update_invoice(invoice_id: int, payload: InvoiceUpdate, db: Session = Depends(get_db)):
    inv = db.query(Invoice).get(invoice_id)
    if not inv:
        raise HTTPException(404, "Invoice not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(inv, k, v)
    db.commit()
    db.refresh(inv)
    return inv
