import shutil
import tempfile
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.agents.advisor_agent import run as run_advisor_agent
from app.agents.cashflow_agent import run as run_cashflow_agent
from app.agents.invoice_parser import MIME_TYPES, parse_invoice
from app.db.database import get_db
from app.models import Account, AuditLog, Company, Invoice
from app.schemas import (
    AccountOut,
    ApproveIn,
    InvoiceIn,
    InvoiceOut,
    RejectIn,
)
from app.services.approval_service import (
    ApprovalError,
    approve_invoice,
    reject_invoice,
)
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
        .order_by(Invoice.issue_date.desc(), Invoice.id.desc())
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


@router.get("/companies/{company_id}/invoices/{invoice_id}/review")
def get_invoice_review(
    company_id: int, invoice_id: int, db: Session = Depends(get_db)
):
    get_company_or_404(db, company_id)
    stmt = (
        select(AuditLog)
        .where(
            AuditLog.company_id == company_id,
            AuditLog.entity_type == "invoice",
            AuditLog.entity_id == invoice_id,
            AuditLog.action == "invoice_created",
        )
        .order_by(AuditLog.id.desc())
    )
    log = db.scalars(stmt).first()
    problems = (log.details or {}).get("problems", []) if log else []
    return {"invoice_id": invoice_id, "problems": problems}


@router.post(
    "/companies/{company_id}/invoices", response_model=InvoiceOut, status_code=201
)
def upload_invoice(company_id: int, data: InvoiceIn, db: Session = Depends(get_db)):
    get_company_or_404(db, company_id)
    invoice, _problems = create_invoice(db, company_id, data)
    return invoice


@router.post(
    "/companies/{company_id}/invoices/scan",
    response_model=InvoiceOut,
    status_code=201,
)
def scan_invoice(
    company_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    get_company_or_404(db, company_id)

    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in MIME_TYPES:
        raise HTTPException(status_code=400, detail="Unsupported file type")

    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        shutil.copyfileobj(file.file, tmp)
        tmp_path = tmp.name

    try:
        data = parse_invoice(tmp_path)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Could not read invoice: {exc}")
    finally:
        Path(tmp_path).unlink(missing_ok=True)

    data.source_file = file.filename
    invoice, _problems = create_invoice(db, company_id, data)
    return invoice


@router.post(
    "/companies/{company_id}/invoices/{invoice_id}/approve",
    response_model=InvoiceOut,
)
def approve(
    company_id: int,
    invoice_id: int,
    data: ApproveIn,
    db: Session = Depends(get_db),
):
    get_company_or_404(db, company_id)
    try:
        return approve_invoice(
            db,
            company_id,
            invoice_id,
            data.expense_account_id,
            data.acknowledge_problems,
        )
    except ApprovalError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message)


@router.post(
    "/companies/{company_id}/invoices/{invoice_id}/reject",
    response_model=InvoiceOut,
)
def reject(
    company_id: int,
    invoice_id: int,
    data: RejectIn,
    db: Session = Depends(get_db),
):
    get_company_or_404(db, company_id)
    try:
        return reject_invoice(db, company_id, invoice_id, data.reason)
    except ApprovalError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message)


@router.get("/companies/{company_id}/reports/trial-balance")
def get_trial_balance(company_id: int, db: Session = Depends(get_db)):
    get_company_or_404(db, company_id)
    return trial_balance(db, company_id)


@router.get("/companies/{company_id}/reports/expenses")
def get_expenses(company_id: int, db: Session = Depends(get_db)):
    get_company_or_404(db, company_id)
    return expenses_summary(db, company_id)


@router.get("/companies/{company_id}/reports/cashflow")
def get_cashflow(
    company_id: int, use_ai: bool = True, db: Session = Depends(get_db)
):
    get_company_or_404(db, company_id)
    return run_cashflow_agent(db, company_id, use_ai=use_ai)


@router.get("/companies/{company_id}/advisor")
def get_advisor(
    company_id: int, use_ai: bool = True, db: Session = Depends(get_db)
):
    get_company_or_404(db, company_id)
    return run_advisor_agent(db, company_id, use_ai=use_ai)