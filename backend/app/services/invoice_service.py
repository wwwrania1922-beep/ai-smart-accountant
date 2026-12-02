from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AuditLog, Invoice, InvoiceItem
from app.schemas import InvoiceIn

TOLERANCE = Decimal("0.05")  # فرق التقريب المسموح (5 قروش)


def validate_invoice(data: InvoiceIn) -> list[str]:
    """بترجّع قايمة بالمشاكل. قايمة فاضية = الفاتورة سليمة."""
    problems = []

    items_total = sum(i.quantity * i.unit_price for i in data.items)
    if abs(items_total - data.subtotal) > TOLERANCE:
        problems.append(
            f"مجموع البنود ({items_total}) لا يساوي الإجمالي قبل الضريبة ({data.subtotal})"
        )

    if abs(data.subtotal + data.tax_amount - data.total) > TOLERANCE:
        problems.append("الإجمالي قبل الضريبة + الضريبة لا يساوي الإجمالي النهائي")

    expected_tax = sum(
        i.quantity * i.unit_price * i.tax_rate / Decimal("100") for i in data.items
    )
    if abs(expected_tax - data.tax_amount) > TOLERANCE:
        problems.append(
            f"الضريبة المحسوبة ({expected_tax:.2f}) تختلف عن المكتوبة ({data.tax_amount})"
        )

    if data.subtotal <= 0 or data.total <= 0:
        problems.append("المبالغ يجب أن تكون أكبر من صفر")

    if not data.items:
        problems.append("الفاتورة بدون بنود")

    return problems


def is_duplicate(db: Session, company_id: int, data: InvoiceIn) -> bool:
    stmt = select(Invoice.id).where(
        Invoice.company_id == company_id,
        Invoice.supplier_name == data.supplier_name,
        Invoice.invoice_number == data.invoice_number,
    )
    return db.scalars(stmt).first() is not None


def create_invoice(db: Session, company_id: int, data: InvoiceIn) -> tuple[Invoice, list[str]]:
    problems = validate_invoice(data)
    if is_duplicate(db, company_id, data):
        problems.append("فاتورة مكررة (نفس المورد ونفس الرقم)")

    status = "needs_review" if problems else "pending_review"

    invoice = Invoice(
        company_id=company_id,
        invoice_number=data.invoice_number,
        supplier_name=data.supplier_name,
        supplier_tax_id=data.supplier_tax_id,
        issue_date=data.issue_date,
        currency=data.currency,
        subtotal=data.subtotal,
        tax_amount=data.tax_amount,
        total=data.total,
        status=status,
        source_file=data.source_file,
        items=[
            InvoiceItem(
                description=i.description,
                quantity=i.quantity,
                unit_price=i.unit_price,
                tax_rate=i.tax_rate,
                line_total=i.quantity * i.unit_price,
            )
            for i in data.items
        ],
    )
    db.add(invoice)
    db.flush()

    db.add(
        AuditLog(
            company_id=company_id,
            agent_name="invoice_service",
            action="invoice_created",
            entity_type="invoice",
            entity_id=invoice.id,
            details={"status": status, "problems": problems},
        )
    )
    db.commit()
    db.refresh(invoice)
    return invoice, problems