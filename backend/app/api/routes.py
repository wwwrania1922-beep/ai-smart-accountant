from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db.database import get_db
from app.models import Account, Company, Invoice
from app.schemas import AccountOut, InvoiceIn, InvoiceOut
from app.services.invoice_service import create_invoice
from app.services.report_service import expenses_summary, trial_balance

router = APIRouter()


def get_company_or_404(db: Session, company_id: int) -> Company:
    company = db.get(Company, company_id)
    if company is None:
        raise HTTPException(status_code=404, detail="Company not found")
    return company


@router.get("/companies/{company_id}/accounts", response_model=list[AccountOut])
def list_accounts(company_id: int, db: Session = Depends(get_db)):
    get_company_or_404(db, company_id)
    stmt = (
        select(Account)
        .where(Account.company_id == company_id)
        .order_by(Account.code)
    )
    return db.scalars(stmt).all()


@router.get("/companies/{company_id}/invoices", response_model=list[InvoiceOut])
def list_invoices(company_id: int, db: Session = Depends(get_db)):
    get_company_or_404(db, company_id)
    stmt = (
        select(Invoice)
        .where(Invoice.company_id == company_id)
        .options(selectinload(Invoice.items))
        .order_by(Invoice.issue_date.desc())
    )
    return db.scalars(stmt).all()


@router.get(
    "/companies/{company_id}/invoices/{invoice_id}", response_model=InvoiceOut
)
def get_invoice(company_id: int, invoice_id: int, db: Session = Depends(get_db)):
    get_company_or_404(db, company_id)
    stmt = (
        select(Invoice)
        .where(Invoice.id == invoice_id, Invoice.company_id == company_id)
        .options(selectinload(Invoice.items))
    )
    invoice = db.scalars(stmt).first()
    if invoice is None:
        raise HTTPException(status_code=404, detail="Invoice not found")
    return invoice


@router.post(
    "/companies/{company_id}/invoices", response_model=InvoiceOut, status_code=201
)
def upload_invoice(company_id: int, data: InvoiceIn, db: Session = Depends(get_db)):
    get_company_or_404(db, company_id)
    invoice, _problems = create_invoice(db, company_id, data)
    return invoice


@router.get("/companies/{company_id}/reports/trial-balance")
def get_trial_balance(company_id: int, db: Session = Depends(get_db)):
    get_company_or_404(db, company_id)
    return trial_balance(db, company_id)


@router.get("/companies/{company_id}/reports/expenses")
def get_expenses(company_id: int, db: Session = Depends(get_db)):
    get_company_or_404(db, company_id)
    return expenses_summary(db, company_id)