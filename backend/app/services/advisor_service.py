"""خدمة التوصيات المالية (Agent 4).

كل التوصيات هنا تُستخرج بقواعد بالكود من تقرير Agent 3.
الحدود المستخدمة قواعد إرشادية شائعة وليست قواعد إلزامية.
"""

from decimal import Decimal

ZERO = Decimal("0")
TENTH = Decimal("0.1")
CENT = Decimal("0.01")

CONCENTRATION_THRESHOLD = Decimal("40")  # % من إجمالي المصروفات في بند واحد
HIGH_EXPENSE_RATIO = Decimal("80")  # % من الإيرادات
MIN_COVERAGE_MONTHS = Decimal("3")
RESERVE_MONTHS = Decimal("6")

PRIORITY_ORDER = {"high": 0, "medium": 1, "low": 2}


def _d(value) -> Decimal:
    return Decimal(str(value))


def _fmt(value: Decimal) -> str:
    return f"{value:,.2f}"


def recommend(report: dict) -> list[dict]:
    if report.get("period") is None:
        return []

    kpis = report["kpis"]
    cash = _d(kpis["cash_balance"])
    revenue = _d(kpis["total_revenue"])
    expenses = _d(kpis["total_expenses"])
    net_profit = _d(kpis["net_profit"])
    payables = _d(kpis["payables"])

    forecast = report["forecast"]
    runway = forecast["runway_months"]
    months = forecast["months_of_data"]
    outflows = _d(report["cash_flow"]["operating"]["outflows"])
    expense_items = report["income_statement"]["expenses"]["items"]
    invoices = report["invoices"]

    recs: list[dict] = []

    def add(priority, category, rec_id, title, detail, basis):
        recs.append(
            {
                "id": rec_id,
                "priority": priority,
                "category": category,
                "title": title,
                "detail": detail,
                "basis": basis,
            }
        )

    # 1) السيولة: مدة كفاية النقدية
    if runway is not None:
        if runway < 3:
            add(
                "high",
                "cash",
                "low_runway",
                "خفّضي الصرف التشغيلي فوراً",
                f"بمعدل الصرف التشغيلي الحالي تكفي النقدية حوالي {runway} شهر. "
                "راجعي المصروفات القابلة للتأجيل أو التقليل، وأسرعي تحصيل المستحقات.",
                {"runway_months": runway},
            )
        elif runway < 6:
            add(
                "medium",
                "cash",
                "low_runway",
                "راقبي معدل الصرف التشغيلي",
                f"بمعدل الصرف التشغيلي الحالي تكفي النقدية حوالي {runway} شهر. "
                "ضعي خطة لزيادة التدفق الداخل أو ضبط المصروفات قبل أن تقترب المدة من 3 أشهر.",
                {"runway_months": runway},
            )

    # 2) الربحية
    if net_profit < ZERO:
        add(
            "high",
            "profitability",
            "net_loss",
            "الشركة تحقق خسارة في الفترة",
            f"صافي الخسارة {_fmt(abs(net_profit))} جنيه. راجعي التسعير ومصادر الإيراد "
            "وأكبر بنود المصروفات.",
            {"net_profit": float(net_profit)},
        )

    if revenue == ZERO and expenses > ZERO:
        add(
            "medium",
            "profitability",
            "no_revenue",
            "لا توجد إيرادات مسجّلة",
            f"تم تسجيل مصروفات بقيمة {_fmt(expenses)} جنيه دون أي إيراد. "
            "تأكدي من تسجيل فواتير البيع أو راجعي مصادر الدخل.",
            {"expenses": float(expenses)},
        )
    elif revenue > ZERO:
        ratio = (expenses / revenue * 100).quantize(TENTH)
        if ratio > HIGH_EXPENSE_RATIO:
            add(
                "medium",
                "expenses",
                "high_expense_ratio",
                "نسبة المصروفات مرتفعة",
                f"المصروفات تمثل {ratio}% من الإيرادات. راجعي البنود الأكبر "
                "وابحثي عن فرص لتقليل التكلفة.",
                {"expense_ratio_pct": float(ratio)},
            )

    # 3) تركّز المصروفات في بند واحد
    if expenses > ZERO and len(expense_items) > 1:
        top = max(expense_items, key=lambda i: i["amount"])
        top_amount = _d(top["amount"])
        share = (top_amount / expenses * 100).quantize(TENTH)
        if share >= CONCENTRATION_THRESHOLD:
            add(
                "medium",
                "expenses",
                "concentrated_expense",
                f"بند «{top['name']}» هو أكبر مصروف",
                f"يمثل {share}% من إجمالي المصروفات ({_fmt(top_amount)} جنيه). "
                "راجعي هذا البند أولاً عند التفكير في خفض التكاليف.",
                {"share_pct": float(share), "amount": float(top_amount)},
            )

    # 4) الموردون
    if payables > ZERO and payables > cash:
        add(
            "medium",
            "payables",
            "payables_exceed_cash",
            "جدولي سداد الموردين",
            f"التزامات الموردين ({_fmt(payables)} جنيه) أكبر من النقدية ({_fmt(cash)} جنيه). "
            "رتّبي أولويات السداد وتفاوضي على مواعيد الاستحقاق.",
            {"payables": float(payables), "cash": float(cash)},
        )

    # 5) تغطية النقدية للمصروفات التشغيلية (عندما لا يوجد عجز تشغيلي)
    if runway is None and outflows > ZERO and cash > ZERO:
        monthly_out = outflows / Decimal(months)
        coverage = (cash / monthly_out).quantize(TENTH)
        if coverage < MIN_COVERAGE_MONTHS:
            add(
                "medium",
                "cash",
                "low_cash_coverage",
                "النقدية تغطي مصروفات أشهر قليلة",
                f"النقدية تغطي حوالي {coverage} شهر من المصروفات التشغيلية. "
                "فكّري في رفع الاحتياطي النقدي.",
                {"coverage_months": float(coverage)},
            )
        elif coverage < RESERVE_MONTHS:
            add(
                "low",
                "cash",
                "reserve_below_target",
                "الاحتياطي النقدي أقل من المستهدف الإرشادي",
                f"النقدية تغطي حوالي {coverage} شهر من المصروفات التشغيلية. "
                "قاعدة إرشادية شائعة (وليست إلزامية) هي احتياطي من 3 إلى 6 أشهر.",
                {"coverage_months": float(coverage)},
            )
        else:
            surplus = (cash - monthly_out * RESERVE_MONTHS).quantize(CENT)
            if surplus > ZERO:
                add(
                    "low",
                    "cash",
                    "surplus_available",
                    "يوجد فائض نقدي فوق الاحتياطي الإرشادي",
                    f"النقدية تزيد عن احتياطي 6 أشهر بنحو {_fmt(surplus)} جنيه. "
                    "يمكن دراسة توظيف جزء منه (سداد التزامات أو استثمار منخفض المخاطر) "
                    "بعد استشارة مختص.",
                    {"surplus": float(surplus)},
                )

    # 6) جودة الدفاتر
    if invoices["pending_count"]:
        add(
            "medium",
            "bookkeeping",
            "pending_invoices",
            "فواتير لم تُعتمد بعد",
            f"يوجد {invoices['pending_count']} فاتورة بقيمة {_fmt(_d(invoices['pending_total']))} جنيه "
            "لم تدخل الدفاتر. اعتمديها ليصبح التقرير المالي دقيقاً.",
            {
                "count": invoices["pending_count"],
                "total": invoices["pending_total"],
            },
        )

    if invoices["needs_review_count"]:
        add(
            "medium",
            "bookkeeping",
            "needs_review_invoices",
            "فواتير تحتاج مراجعة بشرية",
            f"يوجد {invoices['needs_review_count']} فاتورة بها فروق في الأرقام أو مكررة. "
            "راجعيها لتجنب خطأ محاسبي.",
            {"count": invoices["needs_review_count"]},
        )

    if forecast["low_history"]:
        add(
            "low",
            "data",
            "low_history",
            "التوصيات مبنية على بيانات قليلة",
            f"البيانات المتاحة تغطي {months} شهر فقط، لذلك التوصيات إرشادية وتزداد دقتها "
            "مع تراكم الأشهر.",
            {"months_of_data": months},
        )

    recs.sort(key=lambda r: PRIORITY_ORDER[r["priority"]])
    return recs