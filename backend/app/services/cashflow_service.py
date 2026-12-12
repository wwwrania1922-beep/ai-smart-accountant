"""خدمة التدفق النقدي والتقارير المالية.

كل الأرقام هنا تُحسب بالكود (Decimal) من القيود المحاسبية.
لا يوجد أي حساب بالذكاء الاصطناعي في هذا الملف.
"""

from collections import defaultdict
from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Account, Invoice, JournalEntry, JournalLine

ZERO = Decimal("0")
CENT = Decimal("0.01")
TENTH = Decimal("0.1")

CASH_CODE = "1000"  # حساب النقدية
PAYABLES_CODE = "2000"  # حساب الموردين
FIXED_ASSET_PREFIX = "15"  # الأصول الثابتة (أنشطة استثمارية)
FORECAST_MONTHS = 3


def _q(value: Decimal) -> Decimal:
    return value.quantize(CENT)


def _fmt(value: Decimal) -> str:
    return f"{value:,.2f}"


def _plain(obj):
    """تحويل Decimal وdate لأنواع JSON عادية."""
    if isinstance(obj, Decimal):
        return float(_q(obj))
    if isinstance(obj, dict):
        return {k: _plain(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_plain(v) for v in obj]
    if isinstance(obj, date):
        return obj.isoformat()
    return obj


def _month_key(d: date) -> str:
    return f"{d.year}-{d.month:02d}"


def _next_months(last: date, count: int) -> list[str]:
    keys = []
    year, month = last.year, last.month
    for _ in range(count):
        month += 1
        if month > 12:
            month = 1
            year += 1
        keys.append(f"{year}-{month:02d}")
    return keys


def _load(db: Session, company_id: int):
    accounts = {
        a.id: a
        for a in db.scalars(select(Account).where(Account.company_id == company_id))
    }
    rows = db.execute(
        select(
            JournalLine.entry_id,
            JournalLine.account_id,
            JournalLine.debit,
            JournalLine.credit,
            JournalEntry.entry_date,
            JournalEntry.description,
        )
        .join(JournalEntry, JournalEntry.id == JournalLine.entry_id)
        .where(JournalEntry.company_id == company_id)
        .order_by(JournalEntry.entry_date, JournalEntry.id, JournalLine.id)
    ).all()
    return accounts, rows


def _items(accounts, balances, acc_type: str, sign: int) -> list[dict]:
    items = []
    for acc in sorted(accounts.values(), key=lambda a: a.code):
        if acc.type != acc_type:
            continue
        amount = _q(sign * balances.get(acc.id, ZERO))
        if amount != ZERO:
            items.append({"code": acc.code, "name": acc.name, "amount": amount})
    return items


def _sum(items: list[dict]) -> Decimal:
    return _q(sum((i["amount"] for i in items), ZERO))


def _category(other_ids, accounts) -> str:
    """تصنيف الحركة النقدية حسب الحساب المقابل."""
    others = [accounts[i] for i in other_ids if i in accounts]
    if any(a.type == "equity" for a in others):
        return "financing"
    if any(a.code.startswith(FIXED_ASSET_PREFIX) for a in others):
        return "investing"
    return "operating"


def _forecast(cash_balance: Decimal, monthly_operating, last_date) -> dict:
    months_of_data = max(1, len(monthly_operating))
    avg_net = _q(sum(monthly_operating.values(), ZERO) / Decimal(months_of_data))

    runway = None
    if avg_net < ZERO:
        if cash_balance > ZERO:
            runway = (cash_balance / -avg_net).quantize(TENTH)
        else:
            runway = ZERO

    projection = []
    if last_date is not None:
        for step, month in enumerate(
            _next_months(last_date, FORECAST_MONTHS), start=1
        ):
            projection.append(
                {"month": month, "cash": _q(cash_balance + avg_net * step)}
            )

    return {
        "months_of_data": months_of_data,
        "avg_monthly_operating_net": avg_net,
        "runway_months": runway,
        "projection": projection,
        "projection_months": FORECAST_MONTHS,
        "low_history": months_of_data < 3,
    }


def _invoice_stats(db: Session, company_id: int) -> dict:
    rows = db.execute(
        select(
            Invoice.status,
            func.count(Invoice.id),
            func.coalesce(func.sum(Invoice.total), 0),
        )
        .where(Invoice.company_id == company_id)
        .group_by(Invoice.status)
    ).all()
    return {status: (count, Decimal(str(total))) for status, count, total in rows}


def _alerts(
    *,
    has_entries,
    books_balanced,
    cash,
    forecast,
    payables,
    revenue,
    expenses,
    expense_ratio,
    pending,
    needs_review,
) -> list[dict]:
    alerts = []

    def add(level, code, message):
        alerts.append({"level": level, "code": code, "message": message})

    if not has_entries:
        add("info", "no_data", "لا توجد قيود محاسبية مسجّلة بعد.")
        return alerts

    if not books_balanced:
        add(
            "critical",
            "unbalanced_books",
            "إجمالي المدين لا يساوي إجمالي الدائن، يجب مراجعة القيود المحاسبية.",
        )

    if cash < ZERO:
        add("critical", "negative_cash", f"رصيد النقدية سالب ({_fmt(cash)} جنيه).")

    runway = forecast["runway_months"]
    if runway is not None:
        if runway < 3:
            add(
                "critical",
                "low_runway",
                f"بمعدل الصرف التشغيلي الحالي ستكفي النقدية حوالي {runway} شهر فقط.",
            )
        elif runway < 6:
            add(
                "warning",
                "low_runway",
                f"بمعدل الصرف التشغيلي الحالي ستكفي النقدية حوالي {runway} شهر.",
            )
        else:
            add(
                "info",
                "negative_operating_flow",
                f"صافي التدفق التشغيلي سالب، وتكفي النقدية حوالي {runway} شهر.",
            )

    if payables > cash:
        add(
            "warning",
            "payables_exceed_cash",
            f"التزامات الموردين ({_fmt(payables)} جنيه) أكبر من النقدية المتاحة ({_fmt(cash)} جنيه).",
        )

    if revenue == ZERO and expenses > ZERO:
        add("warning", "no_revenue", "لا توجد إيرادات مسجّلة مقابل المصروفات.")
    elif expense_ratio is not None and expense_ratio > Decimal("80"):
        add(
            "warning",
            "high_expense_ratio",
            f"المصروفات تمثل {expense_ratio}% من الإيرادات.",
        )

    pending_count, pending_total = pending
    if pending_count:
        add(
            "info",
            "pending_invoices",
            f"يوجد {pending_count} فاتورة في انتظار الاعتماد بقيمة {_fmt(pending_total)} جنيه لم تدخل الدفاتر بعد.",
        )

    if needs_review:
        add(
            "info",
            "needs_review_invoices",
            f"يوجد {needs_review} فاتورة تحتاج مراجعة بشرية (مكررة أو بها فروق في الأرقام).",
        )

    if forecast["low_history"]:
        add(
            "info",
            "low_history",
            f"التوقعات مبنية على بيانات {forecast['months_of_data']} شهر فقط، فهي تقديرية.",
        )

    if not any(a["level"] in ("critical", "warning") for a in alerts):
        alerts.insert(
            0,
            {
                "level": "ok",
                "code": "healthy",
                "message": "لا توجد مؤشرات على عجز نقدي متوقع.",
            },
        )

    return alerts


def build_report(db: Session, company_id: int) -> dict:
    accounts, rows = _load(db, company_id)

    # الرصيد = مدين - دائن لكل حساب
    balances = defaultdict(lambda: ZERO)
    total_debit = ZERO
    total_credit = ZERO
    for r in rows:
        debit = r.debit or ZERO
        credit = r.credit or ZERO
        balances[r.account_id] += debit - credit
        total_debit += debit
        total_credit += credit

    # قائمة الدخل
    revenue_items = _items(accounts, balances, "revenue", -1)
    expense_items = _items(accounts, balances, "expense", 1)
    total_revenue = _sum(revenue_items)
    total_expenses = _sum(expense_items)
    net_profit = _q(total_revenue - total_expenses)
    profit_margin = None
    expense_ratio = None
    if total_revenue > ZERO:
        profit_margin = (net_profit / total_revenue * 100).quantize(TENTH)
        expense_ratio = (total_expenses / total_revenue * 100).quantize(TENTH)

    # الميزانية العمومية
    asset_items = _items(accounts, balances, "asset", 1)
    liability_items = _items(accounts, balances, "liability", -1)
    equity_items = _items(accounts, balances, "equity", -1)
    if net_profit != ZERO:
        equity_items.append(
            {"code": "", "name": "صافي ربح (خسارة) الفترة", "amount": net_profit}
        )
    total_assets = _sum(asset_items)
    total_liabilities = _sum(liability_items)
    total_equity = _sum(equity_items)
    sheet_balanced = total_assets == _q(total_liabilities + total_equity)

    # قائمة التدفقات النقدية (بالطريقة المباشرة)
    cash_ids = {a.id for a in accounts.values() if a.code == CASH_CODE}
    entries: dict[int, dict] = {}
    for r in rows:
        e = entries.setdefault(
            r.entry_id,
            {
                "date": r.entry_date,
                "description": r.description,
                "cash": ZERO,
                "others": set(),
            },
        )
        if r.account_id in cash_ids:
            e["cash"] += (r.debit or ZERO) - (r.credit or ZERO)
        else:
            e["others"].add(r.account_id)

    operating = investing = financing = ZERO
    operating_in = operating_out = ZERO
    monthly_operating = defaultdict(lambda: ZERO)
    movements = []
    for e in entries.values():
        amount = e["cash"]
        if amount == ZERO:
            continue
        category = _category(e["others"], accounts)
        if category == "operating":
            operating += amount
            if amount > ZERO:
                operating_in += amount
            else:
                operating_out += -amount
            monthly_operating[_month_key(e["date"])] += amount
        elif category == "investing":
            investing += amount
        else:
            financing += amount
        movements.append(
            {
                "date": e["date"],
                "description": e["description"],
                "category": category,
                "amount": _q(amount),
            }
        )

    cash_balance = _q(sum((balances.get(i, ZERO) for i in cash_ids), ZERO))
    net_change = _q(operating + investing + financing)

    payables = ZERO
    for acc in accounts.values():
        if acc.code == PAYABLES_CODE:
            payables = _q(-balances.get(acc.id, ZERO))

    first_date = rows[0].entry_date if rows else None
    last_date = rows[-1].entry_date if rows else None
    forecast = _forecast(cash_balance, monthly_operating, last_date)

    stats = _invoice_stats(db, company_id)
    pending = stats.get("pending_review", (0, ZERO))
    needs_review = stats.get("needs_review", (0, ZERO))[0]

    alerts = _alerts(
        has_entries=bool(rows),
        books_balanced=total_debit == total_credit,
        cash=cash_balance,
        forecast=forecast,
        payables=payables,
        revenue=total_revenue,
        expenses=total_expenses,
        expense_ratio=expense_ratio,
        pending=pending,
        needs_review=needs_review,
    )

    report = {
        "company_id": company_id,
        "period": {"from": first_date, "to": last_date} if rows else None,
        "kpis": {
            "cash_balance": cash_balance,
            "total_revenue": total_revenue,
            "total_expenses": total_expenses,
            "net_profit": net_profit,
            "payables": payables,
            "operating_cash_flow": _q(operating),
            "expense_ratio_pct": expense_ratio,
        },
        "income_statement": {
            "revenue": {"items": revenue_items, "total": total_revenue},
            "expenses": {"items": expense_items, "total": total_expenses},
            "net_profit": net_profit,
            "profit_margin_pct": profit_margin,
        },
        "balance_sheet": {
            "assets": {"items": asset_items, "total": total_assets},
            "liabilities": {"items": liability_items, "total": total_liabilities},
            "equity": {"items": equity_items, "total": total_equity},
            "is_balanced": sheet_balanced,
        },
        "cash_flow": {
            "operating": {
                "inflows": _q(operating_in),
                "outflows": _q(operating_out),
                "net": _q(operating),
            },
            "investing": {"net": _q(investing)},
            "financing": {"net": _q(financing)},
            "net_change": net_change,
            "movements": movements,
        },
        "forecast": forecast,
        "invoices": {
            "pending_count": pending[0],
            "pending_total": _q(pending[1]),
            "needs_review_count": needs_review,
        },
        "alerts": alerts,
    }
    return _plain(report)