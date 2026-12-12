from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401
from app.agents.cashflow_agent import _allowed, _fallback, _grounded
from app.db.database import Base
from app.models import Account, Company, JournalEntry, JournalLine
from app.services.cashflow_service import build_report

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

# نفس بيانات الـ seed (3 فواتير مشتريات + 6 قيود نقدية)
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


def make_company(db, name="شركة اختبار"):
    company = Company(name=name)
    db.add(company)
    db.flush()
    accounts = {}
    for code, acc_name, acc_type in ACCOUNTS:
        acc = Account(company_id=company.id, code=code, name=acc_name, type=acc_type)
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


def load_demo(db):
    company, accounts = make_company(db)
    for entry_date, description, lines in DEMO_ENTRIES:
        add_entry(db, company, accounts, entry_date, description, lines)
    return company


def test_demo_numbers(db):
    company = load_demo(db)
    r = build_report(db, company.id)

    assert r["kpis"]["cash_balance"] == 126020.0
    assert r["income_statement"]["revenue"]["total"] == 43000.0
    assert r["income_statement"]["expenses"]["total"] == 16250.0
    assert r["income_statement"]["net_profit"] == 26750.0

    bs = r["balance_sheet"]
    assert bs["assets"]["total"] == 149275.0
    assert bs["liabilities"]["total"] == 22525.0
    assert bs["equity"]["total"] == 126750.0
    assert bs["is_balanced"] is True

    cf = r["cash_flow"]
    assert cf["operating"]["inflows"] == 49020.0
    assert cf["operating"]["outflows"] == 23000.0
    assert cf["operating"]["net"] == 26020.0
    assert cf["investing"]["net"] == 0.0
    assert cf["financing"]["net"] == 100000.0
    assert cf["net_change"] == 126020.0

    fc = r["forecast"]
    assert fc["runway_months"] is None
    assert [p["cash"] for p in fc["projection"]] == [152040.0, 178060.0, 204080.0]
    assert [p["month"] for p in fc["projection"]] == ["2026-12", "2027-01", "2027-02"]
    assert not any(a["level"] in ("critical", "warning") for a in r["alerts"])


def test_cash_deficit_raises_critical_alert(db):
    company, accounts = make_company(db)
    add_entry(db, company, accounts, date(2026, 11, 1), "رأس المال",
              [("1000", "10000", "0"), ("3000", "0", "10000")])
    add_entry(db, company, accounts, date(2026, 11, 5), "مرتبات",
              [("5300", "8000", "0"), ("1000", "0", "8000")])

    r = build_report(db, company.id)

    assert r["kpis"]["cash_balance"] == 2000.0
    assert r["income_statement"]["net_profit"] == -8000.0
    assert 0 < r["forecast"]["runway_months"] < 1
    runway_alerts = [a for a in r["alerts"] if a["code"] == "low_runway"]
    assert runway_alerts and runway_alerts[0]["level"] == "critical"


def test_empty_company_does_not_crash(db):
    company, _ = make_company(db)
    r = build_report(db, company.id)

    assert r["period"] is None
    assert r["kpis"]["cash_balance"] == 0.0
    assert r["forecast"]["projection"] == []
    assert r["alerts"][0]["code"] == "no_data"


def test_grounding_guard_blocks_invented_numbers(db):
    company = load_demo(db)
    report = build_report(db, company.id)
    allowed = _allowed(report)

    assert _grounded(["رصيد النقدية 126,020.00 جنيه وصافي الربح 26,750.00 جنيه."], allowed)
    assert _grounded(["رصيد النقدية ١٢٦٠٢٠ جنيه"], allowed)
    assert not _grounded(["رصيد النقدية 999,999.00 جنيه."], allowed)


def test_fallback_summary_uses_real_numbers(db):
    company = load_demo(db)
    report = build_report(db, company.id)
    summary = _fallback(report)["summary"]

    assert "26,750.00" in summary
    assert "126,020.00" in summary