from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401
from app.db.database import Base
from app.models import Account, AuditLog, Company, JournalEntry
from app.schemas import InvoiceIn, InvoiceItemIn
from app.services.approval_service import (
    ApprovalError,
    approve_invoice,
    reject_invoice,
)
from app.services.invoice_service import create_invoice

ACCOUNTS = [
    ("1000", "النقدية", "asset"),
    ("1200", "ضريبة مدخلات", "asset"),
    ("2000", "الموردون", "liability"),
    ("4000", "إيرادات المبيعات", "revenue"),
    ("5400", "مصروفات مكتبية", "expense"),
]


@pytest.fixture()
def env():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    db = sessionmaker(bind=engine)()

    company = Company(name="شركة اختبار")
    db.add(company)
    db.flush()
    accounts = {}
    for code, name, acc_type in ACCOUNTS:
        acc = Account(company_id=company.id, code=code, name=name, type=acc_type)
        db.add(acc)
        accounts[code] = acc
    db.flush()

    yield db, company, accounts

    db.close()
    engine.dispose()


def make_invoice(db, company, number="T-1"):
    data = InvoiceIn(
        invoice_number=number,
        supplier_name="مورد تجريبي",
        issue_date=date(2026, 11, 20),
        subtotal=Decimal("1000.00"),
        tax_amount=Decimal("140.00"),
        total=Decimal("1140.00"),
        items=[
            InvoiceItemIn(
                description="خدمة",
                quantity=Decimal("2"),
                unit_price=Decimal("500.00"),
                tax_rate=Decimal("14"),
            )
        ],
    )
    invoice, _ = create_invoice(db, company.id, data)
    return invoice


def test_approve_creates_balanced_entry(env):
    db, company, acc = env
    invoice = make_invoice(db, company)
    assert invoice.status == "pending_review"

    approved = approve_invoice(db, company.id, invoice.id, acc["5400"].id)
    assert approved.status == "approved"

    entry = db.scalars(
        select(JournalEntry).where(JournalEntry.invoice_id == invoice.id)
    ).one()
    lines = {l.account_id: l for l in entry.lines}
    assert lines[acc["5400"].id].debit == Decimal("1000.00")
    assert lines[acc["1200"].id].debit == Decimal("140.00")
    assert lines[acc["2000"].id].credit == Decimal("1140.00")
    assert sum(l.debit for l in entry.lines) == sum(l.credit for l in entry.lines)

    log = db.scalars(
        select(AuditLog).where(AuditLog.action == "invoice_approved")
    ).one()
    assert log.entity_id == invoice.id


def test_cannot_approve_twice(env):
    db, company, acc = env
    invoice = make_invoice(db, company)
    approve_invoice(db, company.id, invoice.id, acc["5400"].id)

    with pytest.raises(ApprovalError) as exc:
        approve_invoice(db, company.id, invoice.id, acc["5400"].id)
    assert exc.value.status_code == 409

    entries = db.scalars(
        select(JournalEntry).where(JournalEntry.invoice_id == invoice.id)
    ).all()
    assert len(entries) == 1


def test_duplicate_needs_acknowledgement(env):
    db, company, acc = env
    make_invoice(db, company, "D-1")
    duplicate = make_invoice(db, company, "D-1")
    assert duplicate.status == "needs_review"

    with pytest.raises(ApprovalError) as exc:
        approve_invoice(db, company.id, duplicate.id, acc["5400"].id)
    assert exc.value.status_code == 409

    approved = approve_invoice(
        db, company.id, duplicate.id, acc["5400"].id, acknowledge_problems=True
    )
    assert approved.status == "approved"


def test_reject_creates_no_entry(env):
    db, company, acc = env
    invoice = make_invoice(db, company)

    rejected = reject_invoice(db, company.id, invoice.id, "بيانات غير صحيحة")
    assert rejected.status == "rejected"
    assert (
        db.scalars(
            select(JournalEntry).where(JournalEntry.invoice_id == invoice.id)
        ).first()
        is None
    )

    with pytest.raises(ApprovalError) as exc:
        approve_invoice(db, company.id, invoice.id, acc["5400"].id)
    assert exc.value.status_code == 409


def test_wrong_account_type_is_rejected(env):
    db, company, acc = env
    invoice = make_invoice(db, company)

    with pytest.raises(ApprovalError) as exc:
        approve_invoice(db, company.id, invoice.id, acc["4000"].id)
    assert exc.value.status_code == 400

    db.refresh(invoice)
    assert invoice.status == "pending_review"