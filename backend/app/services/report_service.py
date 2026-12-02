from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Account, JournalEntry, JournalLine

CENT = Decimal("0.01")
ZERO = Decimal("0")


def trial_balance(db: Session, company_id: int) -> dict:
    accounts = db.scalars(
        select(Account).where(Account.company_id == company_id).order_by(Account.code)
    ).all()

    totals = {a.id: [ZERO, ZERO] for a in accounts}

    lines = db.execute(
        select(JournalLine.account_id, JournalLine.debit, JournalLine.credit)
        .join(JournalEntry, JournalEntry.id == JournalLine.entry_id)
        .where(JournalEntry.company_id == company_id)
    ).all()

    for account_id, debit, credit in lines:
        totals[account_id][0] += debit or ZERO
        totals[account_id][1] += credit or ZERO

    rows = []
    for a in accounts:
        debit, credit = totals[a.id]
        rows.append(
            {
                "code": a.code,
                "name": a.name,
                "type": a.type,
                "debit": debit.quantize(CENT),
                "credit": credit.quantize(CENT),
                "balance": (debit - credit).quantize(CENT),
            }
        )

    total_debit = sum((r["debit"] for r in rows), ZERO)
    total_credit = sum((r["credit"] for r in rows), ZERO)

    return {
        "rows": rows,
        "total_debit": total_debit,
        "total_credit": total_credit,
        "is_balanced": total_debit == total_credit,
    }


def expenses_summary(db: Session, company_id: int) -> dict:
    tb = trial_balance(db, company_id)
    items = [
        {"code": r["code"], "name": r["name"], "amount": r["balance"]}
        for r in tb["rows"]
        if r["type"] == "expense" and r["balance"] != ZERO
    ]
    total = sum((i["amount"] for i in items), ZERO)
    return {"items": items, "total": total}