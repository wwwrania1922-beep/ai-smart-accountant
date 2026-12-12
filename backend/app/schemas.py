from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class InvoiceItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    description: str
    quantity: Decimal
    unit_price: Decimal
    tax_rate: Decimal
    line_total: Decimal


class InvoiceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    invoice_number: str
    supplier_name: str
    supplier_tax_id: str | None
    issue_date: date
    currency: str
    subtotal: Decimal
    tax_amount: Decimal
    total: Decimal
    status: str
    items: list[InvoiceItemOut]


class AccountOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    type: str


class InvoiceItemIn(BaseModel):
    description: str
    quantity: Decimal
    unit_price: Decimal
    tax_rate: Decimal = Decimal("14")


class InvoiceIn(BaseModel):
    invoice_number: str
    supplier_name: str
    supplier_tax_id: str | None = None
    issue_date: date
    currency: str = "EGP"
    subtotal: Decimal
    tax_amount: Decimal
    total: Decimal
    source_file: str | None = None
    items: list[InvoiceItemIn]


class ApproveIn(BaseModel):
    expense_account_id: int
    acknowledge_problems: bool = False


class RejectIn(BaseModel):
    reason: str | None = None