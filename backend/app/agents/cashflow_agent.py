"""Agent 3: التدفق النقدي والتقارير المالية.

الأرقام تأتي جاهزة من cashflow_service (كود). هذا الـ Agent يصيغ ملخصاً بالعربية
بواسطة Gemini، ويرفض أي ملخص يحتوي رقماً غير موجود في التقرير.
"""

import hashlib
import json
import logging
import os
import re
import time

from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.agents.invoice_parser import MODEL
from app.models import AuditLog
from app.services.cashflow_service import build_report

load_dotenv()

logger = logging.getLogger(__name__)

FALLBACK_TTL_SECONDS = 120
_CACHE: dict[str, tuple[float | None, dict]] = {}

PROMPT = """You are the Cash Flow & Financial Reporting agent of an accounting system for small companies in Egypt.
You receive a financial report as JSON. All numbers were already computed by code.
Write a short briefing for the business owner in simple Arabic.

Rules:
- Use ONLY numbers that appear in the JSON. Copy them exactly. Do NOT calculate, sum, round, estimate or invent any number.
- Write numbers with Western digits (0-9) only, never Arabic-Indic digits.
- Do NOT give advice or recommendations (another agent does that). Only describe what the numbers show and explain the alerts.
- Do not mention anything that is not in the JSON.
- "summary": 2 to 3 sentences. "highlights": 3 to 5 short sentences.
- Amounts are in Egyptian pounds.
"""


class Narrative(BaseModel):
    summary: str
    highlights: list[str]


# ---------- حارس الأرقام ----------

_NUMBER = re.compile(r"\d[\d,]*\.?\d*")
_DIGITS = {ord(c): str(i) for i, c in enumerate("٠١٢٣٤٥٦٧٨٩")}
_DIGITS.update({ord(c): str(i) for i, c in enumerate("۰۱۲۳۴۵۶۷۸۹")})


def _numbers(text: str) -> set[float]:
    found = set()
    for match in _NUMBER.findall(text.translate(_DIGITS)):
        try:
            found.add(round(float(match.replace(",", "")), 2))
        except ValueError:
            continue
    return found


def _allowed(payload: dict) -> set[float]:
    allowed = set()
    for value in _numbers(json.dumps(payload, ensure_ascii=False)):
        allowed.update({value, float(round(value)), round(value, 1), round(value, 2)})
    return allowed


def _grounded(texts: list[str], allowed: set[float]) -> bool:
    """True إذا كل رقم (>= 10) في النصوص موجود في التقرير."""
    for text in texts:
        for number in _numbers(text):
            if number >= 10 and number not in allowed:
                return False
    return True


# ---------- الملخص الاحتياطي (بالكود) ----------


def _fmt(value: float) -> str:
    return f"{value:,.2f}"


def _fallback(report: dict) -> dict:
    period = report["period"]
    if period is None:
        return {
            "summary": "لا توجد قيود محاسبية مسجّلة بعد، لذلك لا توجد بيانات لتحليلها.",
            "highlights": [],
        }

    k = report["kpis"]
    result_word = "صافي ربح" if k["net_profit"] >= 0 else "صافي خسارة"
    summary = (
        f"خلال الفترة من {period['from']} إلى {period['to']} بلغت الإيرادات "
        f"{_fmt(k['total_revenue'])} جنيه والمصروفات {_fmt(k['total_expenses'])} جنيه، "
        f"ب{result_word} قدره {_fmt(abs(k['net_profit']))} جنيه. "
        f"رصيد النقدية الحالي {_fmt(k['cash_balance'])} جنيه."
    )

    highlights = [
        f"صافي التدفق النقدي من الأنشطة التشغيلية: {_fmt(k['operating_cash_flow'])} جنيه."
    ]
    runway = report["forecast"]["runway_months"]
    if runway is None:
        highlights.append("لا يوجد عجز نقدي متوقع بمعدل الصرف التشغيلي الحالي.")
    else:
        highlights.append(
            f"بمعدل الصرف التشغيلي الحالي تكفي النقدية حوالي {runway} شهر."
        )
    for alert in report["alerts"]:
        if alert["level"] in ("critical", "warning"):
            highlights.append(alert["message"])

    return {"summary": summary, "highlights": highlights[:5]}


def _code_narrative(report: dict, note: str | None) -> dict:
    return {**_fallback(report), "source": "code", "note": note}


# ---------- الملخص بالذكاء الاصطناعي ----------


def _narrate(report: dict) -> dict:
    if report["period"] is None:
        return _code_narrative(report, None)

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return _code_narrative(report, "مفتاح الذكاء الاصطناعي غير مضبوط، تم استخدام ملخّص آلي.")

    payload = json.loads(json.dumps(report))
    payload["cash_flow"].pop("movements", None)

    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=MODEL,
            contents=[PROMPT, json.dumps(payload, ensure_ascii=False)],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=Narrative,
                temperature=0,
            ),
        )
        parsed = Narrative.model_validate_json(response.text)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Cash flow agent: Gemini call failed: %s", exc)
        return _code_narrative(
            report, "تعذّر الاتصال بالذكاء الاصطناعي، تم استخدام ملخّص آلي."
        )

    texts = [parsed.summary, *parsed.highlights]
    if not _grounded(texts, _allowed(payload)):
        logger.warning("Cash flow agent: narrative rejected (ungrounded number)")
        return _code_narrative(
            report,
            "رُفض ملخّص الذكاء الاصطناعي لاحتوائه رقماً غير موجود في التقرير، تم استخدام ملخّص آلي.",
        )

    highlights = [h.strip() for h in parsed.highlights if h.strip()][:5]
    return {
        "summary": parsed.summary.strip(),
        "highlights": highlights,
        "source": "ai",
        "note": None,
    }


def _log(db: Session, company_id: int, report: dict, narrative: dict) -> None:
    db.add(
        AuditLog(
            company_id=company_id,
            agent_name="cash_flow_agent",
            action="report_generated",
            entity_type="company",
            entity_id=company_id,
            details={
                "narrative_source": narrative["source"],
                "cash_balance": report["kpis"]["cash_balance"],
                "alerts": [
                    {"level": a["level"], "code": a["code"]} for a in report["alerts"]
                ],
            },
        )
    )
    db.commit()


def run(db: Session, company_id: int, use_ai: bool = True) -> dict:
    report = build_report(db, company_id)

    if not use_ai:
        report["narrative"] = _code_narrative(report, None)
        return report

    key = hashlib.sha256(
        json.dumps(report, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()

    hit = _CACHE.get(key)
    if hit and (hit[0] is None or hit[0] > time.monotonic()):
        report["narrative"] = hit[1]
        return report

    narrative = _narrate(report)
    expires = None if narrative["source"] == "ai" else time.monotonic() + FALLBACK_TTL_SECONDS
    _CACHE[key] = (expires, narrative)
    _log(db, company_id, report, narrative)

    report["narrative"] = narrative
    return report