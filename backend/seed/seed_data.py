from datetime import date
from decimal import Decimal

from app.db.database import SessionLocal
from app.models import (
    Account,
    Company,
    Invoice,
    InvoiceItem,
    JournalEntry,
    JournalLine,
)

VAT_RATE = Decimal("0.14")

ACCOUNTS = [
    ("1000", "النقدية", "asset"),
    ("1200", "ضريبة القيمة المضافة - مدخلات", "asset"),
    ("1500", "الأجهزة والمعدات", "asset"),
    ("2000", "الموردون", "liability"),
    ("2100", "ضريبة القيمة المضافة - مخرجات", "liability"),
    ("3000", "رأس المال", "equity"),
    ("4000", "إيرادات المبيعات", "revenue"),
    ("5100", "الإيجار", "expense"),
    ("5300", "المرتبات", "expense"),
    ("5400", "مصروفات مكتبية", "expense"),
    ("5500", "مصروفات نقل", "expense"),
]

# بيانات وهمية بالكامل
INVOICES = [
    {
        "number": "INV-001",
        "supplier": "مكتبة سوهاج للأدوات المكتبية",
        "tax_id": "100-200-301",
        "date": date(2026, 11, 3),
        "account": "5400",
        "items": [("ورق A4", "10", "150.00"), ("أقلام", "20", "12.50")],
    },
    {
        "number": "INV-002",
        "supplier": "شركة الدلتا لتوريد الأجهزة",
        "tax_id": "100-200-302",
        "date": date(2026, 11, 10),
        "account": "1500",
        "items": [("لابتوب", "1", "20000.00")],
    },
    {
        "number": "INV-003",
        "supplier": "مؤسسة الصعيد للنقل",
        "tax_id": "100-200-303",
        "date": date(2026, 11, 17),
        "account": "5500",
        "items": [("خدمة نقل", "3", "500.00")],
    },
]


def seed():
    db = SessionLocal()
    try:
        if db.query(Company).first():
            print("Seed data already exists")
            return

        company = Company(name="شركة النيل للتجارة (تجريبية)", tax_id="123-456-789")
        db.add(company)
        db.flush()

        accounts = {}
        for code, name, acc_type in ACCOUNTS:
            acc = Account(company_id=company.id, code=code, name=name, type=acc_type)
            db.add(acc)
            accounts[code] = acc
        db.flush()

        for inv in INVOICES:
            items = []
            for desc, qty, price in inv["items"]:
                q, p = Decimal(qty), Decimal(price)
                items.append(
                    InvoiceItem(
                        description=desc,
                        quantity=q,
                        unit_price=p,
                        tax_rate=Decimal("14"),
                        line_total=q * p,
                    )
                )

            subtotal = sum(i.line_total for i in items)
            tax = (subtotal * VAT_RATE).quantize(Decimal("0.01"))
            total = subtotal + tax

            invoice = Invoice(
                company_id=company.id,
                invoice_number=inv["number"],
                supplier_name=inv["supplier"],
                supplier_tax_id=inv["tax_id"],
                issue_date=inv["date"],
                subtotal=subtotal,
                tax_amount=tax,
                total=total,
                status="approved",
                items=items,
            )
            db.add(invoice)
            db.flush()

            lines = [
                JournalLine(account_id=accounts[inv["account"]].id, debit=subtotal),
                JournalLine(account_id=accounts["1200"].id, debit=tax),
                JournalLine(account_id=accounts["2000"].id, credit=total),
            ]
            total_debit = sum(l.debit for l in lines if l.debit)
            total_credit = sum(l.credit for l in lines if l.credit)
            assert total_debit == total_credit, "القيد غير متوازن"

            db.add(
                JournalEntry(
                    company_id=company.id,
                    invoice_id=invoice.id,
                    entry_date=inv["date"],
                    description=f"فاتورة {inv['number']} - {inv['supplier']}",
                    lines=lines,
                )
            )

        db.commit()
        print(
            "Seed done:",
            db.query(Company).count(), "company,",
            db.query(Account).count(), "accounts,",
            db.query(Invoice).count(), "invoices,",
            db.query(JournalEntry).count(), "journal entries",
        )
    finally:
        db.close()


if __name__ == "__main__":
    seed()