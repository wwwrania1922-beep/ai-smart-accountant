"""اعتماد الفواتير ورفضها (قرار بشري) وتوليد القيد المحاسبي بالكود."""

from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Account, AuditLog, Invoice, JournalEntry, JournalLine

CASH_CODE = "1000"
VAT_INPUT_CODE = "1200"
PAYABLES_CODE = "2000"
ALLOWED_TYPES = ("expense", "asset")
ZERO = Decimal("0")


class ApprovalError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _get_invoice(db: Session, company_id: int, invoice_id: int) -> Invoice:
    invoice = db.scalars(
        select(Invoice).where(
            Invoice.id == invoice_id, Invoice.company_id == company_id
        )
    ).first()
    if invoice is None:
        raise ApprovalError("الفاتورة غير موجودة.", 404)
    return invoice


def approve_invoice(
    db: Session,
    company_id: int,
    invoice_id: int,
    expense_account_id: int,
    acknowledge_problems: bool = False,
) -> Invoice:
    invoice = _get_invoice(db, company_id, invoice_id)

    if invoice.status == "approved":
        raise ApprovalError("الفاتورة معتمدة بالفعل.", 409)
    if invoice.status == "rejected":
        raise ApprovalError("الفاتورة مرفوضة ولا يمكن اعتمادها.", 409)
    if invoice.status == "needs_review" and not acknowledge_problems:
        raise ApprovalError(
            "الفاتورة تحتاج مراجعة بشرية، يجب تأكيد الاطلاع على المشاكل قبل الاعتماد.",
            409,
        )

    existing = db.scalars(
        select(JournalEntry.id).where(JournalEntry.invoice_id == invoice.id)
    ).first()
    if existing is not None:
        raise ApprovalError("يوجد قيد محاسبي لهذه الفاتورة بالفعل.", 409)

    debit_account = db.get(Account, expense_account_id)
    if (
        debit_account is None
        or debit_account.company_id != company_id
        or debit_account.type not in ALLOWED_TYPES
        or debit_account.code in (CASH_CODE, VAT_INPUT_CODE)
    ):
        raise ApprovalError(
            "حساب غير صالح لقيد الفاتورة، اختاري حساب مصروف أو أصل ثابت.", 400
        )

    by_code = {
        a.code: a
        for a in db.scalars(select(Account).where(Account.company_id == company_id))
    }
    vat = by_code.get(VAT_INPUT_CODE)
    payables = by_code.get(PAYABLES_CODE)
    if vat is None or payables is None:
        raise ApprovalError("شجرة الحسابات ناقصة (ضريبة المدخلات أو الموردون).", 500)

    total = Decimal(str(invoice.total))
    tax = Decimal(str(invoice.tax_amount))
    base = total - tax
    if total <= ZERO or tax < ZERO or base <= ZERO:
        raise ApprovalError("مبالغ الفاتورة غير صالحة للقيد.", 400)

    lines = [JournalLine(account_id=debit_account.id, debit=base, credit=ZERO)]
    if tax > ZERO:
        lines.append(JournalLine(account_id=vat.id, debit=tax, credit=ZERO))
    lines.append(JournalLine(account_id=payables.id, debit=ZERO, credit=total))

    if sum(l.debit for l in lines) != sum(l.credit for l in lines):
        raise ApprovalError("القيد غير متوازن، تم إلغاء الاعتماد.", 500)

    db.add(
        JournalEntry(
            company_id=company_id,
            invoice_id=invoice.id,
            entry_date=invoice.issue_date,
            description=f"فاتورة {invoice.invoice_number} - {invoice.supplier_name}",
            lines=lines,
        )
    )
    invoice.status = "approved"
    db.add(
        AuditLog(
            company_id=company_id,
            agent_name="human_review",
            action="invoice_approved",
            entity_type="invoice",
            entity_id=invoice.id,
            details={
                "debit_account": debit_account.code,
                "acknowledged_problems": acknowledge_problems,
                "decided_by": "human",
            },
        )
    )
    db.commit()
    db.refresh(invoice)
    return invoice


def reject_invoice(
    db: Session, company_id: int, invoice_id: int, reason: str | None = None
) -> Invoice:
    invoice = _get_invoice(db, company_id, invoice_id)

    if invoice.status == "approved":
        raise ApprovalError("الفاتورة معتمدة ولا يمكن رفضها.", 409)
    if invoice.status == "rejected":
        raise ApprovalError("الفاتورة مرفوضة بالفعل.", 409)

    invoice.status = "rejected"
    db.add(
        AuditLog(
            company_id=company_id,
            agent_name="human_review",
            action="invoice_rejected",
            entity_type="invoice",
            entity_id=invoice.id,
            details={"reason": reason, "decided_by": "human"},
        )
    )
    db.commit()
    db.refresh(invoice)
    return invoice