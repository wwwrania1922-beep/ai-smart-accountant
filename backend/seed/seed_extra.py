from datetime import date
from decimal import Decimal

from app.db.database import SessionLocal
from app.models import Account, Company, JournalEntry, JournalLine

TAG = "[تجريبي] "

# (التاريخ، الوصف، [(كود الحساب، مدين، دائن)])
ENTRIES = [
    (
        date(2026, 11, 1),
        "إيداع رأس المال",
        [("1000", "100000.00", "0"), ("3000", "0", "100000.00")],
    ),
    (
        date(2026, 11, 1),
        "إيجار شهر نوفمبر",
        [("5100", "4000.00", "0"), ("1000", "0", "4000.00")],
    ),
    (
        date(2026, 11, 5),
        "مبيعات نقدية",
        [
            ("1000", "28500.00", "0"),
            ("4000", "0", "25000.00"),
            ("2100", "0", "3500.00"),
        ],
    ),
    (
        date(2026, 11, 18),
        "مبيعات نقدية",
        [
            ("1000", "20520.00", "0"),
            ("4000", "0", "18000.00"),
            ("2100", "0", "2520.00"),
        ],
    ),
    (
        date(2026, 11, 20),
        "سداد جزء من مستحقات الموردين",
        [("2000", "10000.00", "0"), ("1000", "0", "10000.00")],
    ),
    (
        date(2026, 11, 25),
        "مرتبات شهر نوفمبر",
        [("5300", "9000.00", "0"), ("1000", "0", "9000.00")],
    ),
]


def seed_extra():
    db = SessionLocal()
    try:
        company = db.query(Company).first()
        if company is None:
            print("Run seed.seed_data first")
            return

        already = (
            db.query(JournalEntry)
            .filter(JournalEntry.description.like(f"{TAG}%"))
            .first()
        )
        if already:
            print("Extra seed data already exists")
            return

        accounts = {
            a.code: a
            for a in db.query(Account).filter(Account.company_id == company.id)
        }

        for entry_date, description, lines in ENTRIES:
            journal_lines = [
                JournalLine(
                    account_id=accounts[code].id,
                    debit=Decimal(debit),
                    credit=Decimal(credit),
                )
                for code, debit, credit in lines
            ]
            total_debit = sum(l.debit for l in journal_lines)
            total_credit = sum(l.credit for l in journal_lines)
            assert total_debit == total_credit, f"قيد غير متوازن: {description}"

            db.add(
                JournalEntry(
                    company_id=company.id,
                    entry_date=entry_date,
                    description=f"{TAG}{description}",
                    lines=journal_lines,
                )
            )

        db.commit()
        print(f"Added {len(ENTRIES)} demo journal entries")
    finally:
        db.close()


if __name__ == "__main__":
    seed_extra()