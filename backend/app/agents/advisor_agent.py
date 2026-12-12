"""Agent 4: المستشار المالي.

التوصيات تُستخرج بقواعد بالكود (advisor_service) من تقرير Agent 3.
هذا الـ Agent يصيغ ملخصاً بالعربية بواسطة Gemini، ويرفض أي ملخص يحتوي رقماً
غير موجود في التوصيات.
"""

import hashlib
import json
import logging
import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.agents.cashflow_agent import FALLBACK_TTL_SECONDS, _allowed, _grounded
from app.agents.invoice_parser import MODEL
from app.models import AuditLog
from app.services.advisor_service import recommend
from app.services.cashflow_service import build_report

load_dotenv()

logger = logging.getLogger(__name__)

DISCLAIMER = (
    "هذه اقتراحات مبنية على الأرقام المسجّلة في النظام وقواعد إرشادية عامة، "
    "وليست استشارة مالية أو قانونية. استشيري محاسباً أو مستشاراً مختصاً قبل أي قرار."
)

_CACHE: dict[str, tuple[float | None, dict]] = {}

PROMPT = """You are the Financial Advisor agent of an accounting system for small companies in Egypt.
You receive a JSON with the company's key figures and a list of recommendations that were produced by code rules.
Write a short briefing for the business owner in simple Arabic.

Rules:
- Do NOT add new recommendations. Only summarize and prioritize the recommendations in the JSON.
- Use ONLY numbers that appear in the JSON. Copy them exactly. Do NOT calculate, sum, round, estimate or invent any number.
- Write numbers with Western digits (0-9) only.
- Do NOT recommend specific investment products, do NOT promise returns, and do not give legal advice.
- "summary": 2 to 3 sentences. "top_actions": up to 3 short action sentences, highest priority first.
- Amounts are in Egyptian pounds.
"""


class Narrative(BaseModel):
    summary: str
    top_actions: list[str]


def _fallback(recs: list[dict]) -> dict:
    if not recs:
        return {
            "summary": "لا توجد توصيات حالياً، المؤشرات المسجّلة لا تستدعي إجراءً عاجلاً.",
            "top_actions": [],
        }
    high = sum(1 for r in recs if r["priority"] == "high")
    summary = f"تم استخراج {len(recs)} توصية من الأرقام المسجّلة"
    if high:
        summary += f"، منها {high} عالية الأولوية"
    summary += "."
    return {"summary": summary, "top_actions": [r["title"] for r in recs[:3]]}


def _code_narrative(recs: list[dict], note: str | None) -> dict:
    return {**_fallback(recs), "source": "code", "note": note}


def _narrate(recs: list[dict], kpis: dict) -> dict:
    if not recs:
        return _code_narrative(recs, None)

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return _code_narrative(
            recs, "مفتاح الذكاء الاصطناعي غير مضبوط، تم استخدام ملخّص آلي."
        )

    payload = {
        "kpis": kpis,
        "recommendations": [
            {k: r[k] for k in ("priority", "category", "title", "detail")}
            for r in recs
        ],
    }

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
        logger.warning("Advisor agent: Gemini call failed: %s", exc)
        return _code_narrative(
            recs, "تعذّر الاتصال بالذكاء الاصطناعي، تم استخدام ملخّص آلي."
        )

    texts = [parsed.summary, *parsed.top_actions]
    if not _grounded(texts, _allowed(payload)):
        logger.warning("Advisor agent: narrative rejected (ungrounded number)")
        return _code_narrative(
            recs,
            "رُفض ملخّص الذكاء الاصطناعي لاحتوائه رقماً غير موجود في التوصيات، تم استخدام ملخّص آلي.",
        )

    return {
        "summary": parsed.summary.strip(),
        "top_actions": [a.strip() for a in parsed.top_actions if a.strip()][:3],
        "source": "ai",
        "note": None,
    }


def _log(db: Session, company_id: int, recs: list[dict], narrative: dict) -> None:
    db.add(
        AuditLog(
            company_id=company_id,
            agent_name="financial_advisor_agent",
            action="advice_generated",
            entity_type="company",
            entity_id=company_id,
            details={
                "narrative_source": narrative["source"],
                "recommendations": [
                    {"id": r["id"], "priority": r["priority"]} for r in recs
                ],
            },
        )
    )
    db.commit()


def run(db: Session, company_id: int, use_ai: bool = True) -> dict:
    report = build_report(db, company_id)
    recs = recommend(report)

    result = {
        "company_id": company_id,
        "period": report["period"],
        "recommendations": recs,
        "disclaimer": DISCLAIMER,
    }

    if not use_ai:
        result["narrative"] = _code_narrative(recs, None)
        return result

    key = hashlib.sha256(
        json.dumps(
            {"recs": recs, "kpis": report["kpis"]}, sort_keys=True, ensure_ascii=False
        ).encode("utf-8")
    ).hexdigest()

    hit = _CACHE.get(key)
    if hit and (hit[0] is None or hit[0] > time.monotonic()):
        result["narrative"] = hit[1]
        return result

    narrative = _narrate(recs, report["kpis"])
    expires = (
        None if narrative["source"] == "ai" else time.monotonic() + FALLBACK_TTL_SECONDS
    )
    _CACHE[key] = (expires, narrative)
    _log(db, company_id, recs, narrative)

    result["narrative"] = narrative
    return result