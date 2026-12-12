from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401
from app.agents.advisor_agent import _fallback
from app.db.database import Base
from app.models import Account, Company, JournalEntry, JournalLine
from app.schemas import InvoiceIn, InvoiceItemIn
from app.services.advisor_service import recommend
from app.services.cashflow_service import build_report
from app.services.invoice_service import create_invoice

ACCOUNTS = [
    ("1000", "النقدية", "asset"),
    ("1200", "ضريبة مدخلات", "asset"),
    ("1500", "الأجهزة والمعدات", "asset"),
    ("2000", "الموردون", "liability"),
    ("2100", "ضريبة مخرجات", "liability"),
    ("3000", "رأس المال", "equity"),
    ("4000", "إيرادات المبيعات", "revenue"),
    ("5100", "الإيجار", "expense"),
    ("5300", "المرتبات", "expense"),
    ("5400", "مصروفات مكتبية", "expense"),
    ("5500", "مصروفات نقل", "expense"),
]

DEMO_ENTRIES = [
    (date(2026, 11, 1), "رأس المال", [("1000", "100000", "0"), ("3000", "0", "100000")]),
    (date(2026, 11, 1), "إيجار", [("5100", "4000", "0"), ("1000", "0", "4000")]),
    (date(2026, 11, 3), "فاتورة 1", [("5400", "1750", "0"), ("1200", "245", "0"), ("2000", "0", "1995")]),
    (date(2026, 11, 5), "مبيعات", [("1000", "28500", "0"), ("4000", "0", "25000"), ("2100", "0", "3500")]),
    (date(2026, 11, 10), "فاتورة 2", [("1500", "20000", "0"), ("1200", "2800", "0"), ("2000", "0", "22800")]),
    (date(2026, 11, 17), "فاتورة 3", [("5500", "1500", "0"), ("1200", "210", "0"), ("2000", "0", "1710")]),
    (date(2026, 11, 18), "مبيعات", [("1000", "20520", "0"), ("4000", "0", "18000"), ("2100", "0", "2520")]),
    (date(2026, 11, 20), "سداد موردين", [("2000", "10000", "0"), ("1000", "0", "10000")]),
    (date(2026, 11, 25), "مرتبات", [("5300", "9000", "0"), ("1000", "0", "9000")]),
]


@pytest.fixture()
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    session = sessionmaker(bind=engine)()
    yield session
    session.close()
    engine.dispose()


def make_company(db):
    company = Company(name="شركة اختبار")
    db.add(company)
    db.flush()
    accounts = {}
    for code, name, acc_type in ACCOUNTS:
        acc = Account(company_id=company.id, code=code, name=name, type=acc_type)
        db.add(acc)
        accounts[code] = acc
    db.flush()
    return company, accounts


def add_entry(db, company, accounts, entry_date, description, lines):
    db.add(
        JournalEntry(
            company_id=company.id,
            entry_date=entry_date,
            description=description,
            lines=[
                JournalLine(
                    account_id=accounts[code].id,
                    debit=Decimal(debit),
                    credit=Decimal(credit),
                )
                for code, debit, credit in lines
            ],
        )
    )
    db.flush()


def recs_for(db, company):
    return recommend(build_report(db, company.id))


def test_demo_recommendations(db):
    company, accounts = make_company(db)
    for entry_date, description, lines in DEMO_ENTRIES:
        add_entry(db, company, accounts, entry_date, description, lines)

    recs = recs_for(db, company)
    by_id = {r["id"]: r for r in recs}

    assert set(by_id) == {"concentrated_expense", "reserve_below_target", "low_history"}
    assert by_id["concentrated_expense"]["basis"]["share_pct"] == 55.4
    assert "55.4%" in by_id["concentrated_expense"]["detail"]
    assert "9,000.00" in by_id["concentrated_expense"]["detail"]
    assert by_id["reserve_below_target"]["basis"]["coverage_months"] == 5.5


def test_deficit_scenario(db):
    company, accounts = make_company(db)
    add_entry(db, company, accounts, date(2026, 11, 1), "رأس المال",
              [("1000", "10000", "0"), ("3000", "0", "10000")])
    add_entry(db, company, accounts, date(2026, 11, 5), "مرتبات",
              [("5300", "8000", "0"), ("1000", "0", "8000")])

    recs = recs_for(db, company)
    ids = {r["id"] for r in recs}

    assert {"low_runway", "net_loss", "no_revenue"} <= ids
    assert recs[0]["priority"] == "high"
    assert "low_cash_coverage" not in ids


def test_surplus_scenario(db):
    company, accounts = make_company(db)
    add_entry(db, company, accounts, date(2026, 11, 1), "رأس المال",
              [("1000", "100000", "0"), ("3000", "0", "100000")])
    add_entry(db, company, accounts, date(2026, 11, 1), "إيجار",
              [("5100", "4000", "0"), ("1000", "0", "4000")])
    add_entry(db, company, accounts, date(2026, 11, 5), "مبيعات",
              [("1000", "28500", "0"), ("4000", "0", "25000"), ("2100", "0", "3500")])

    by_id = {r["id"]: r for r in recs_for(db, company)}

    assert "surplus_available" in by_id
    assert by_id["surplus_available"]["basis"]["surplus"] == 100500.0


def test_empty_company_has_no_recommendations(db):
    company, _ = make_company(db)
    assert recs_for(db, company) == []


def test_invoice_status_recommendations(db):
    company, accounts = make_company(db)
    add_entry(db, company, accounts, date(2026, 11, 1), "رأس المال",
              [("1000", "100000", "0"), ("3000", "0", "100000")])

    data = InvoiceIn(
        invoice_number="P-1",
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
    create_invoice(db, company.id, data)
    create_invoice(db, company.id, data)  # مكررة

    ids = {r["id"] for r in recs_for(db, company)}
    assert {"pending_invoices", "needs_review_invoices"} <= ids


def test_fallback_narrative():
    assert _fallback([])["top_actions"] == []

    recs = [
        {"priority": "high", "title": "أ"},
        {"priority": "low", "title": "ب"},
    ]
    result = _fallback(recs)
    assert result["top_actions"] == ["أ", "ب"]
    assert "2" in result["summary"]