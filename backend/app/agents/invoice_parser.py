import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel

from app.schemas import InvoiceIn

load_dotenv()

MODEL = "gemini-3.5-flash-lite"

MIME_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".pdf": "application/pdf",
}

PROMPT = """You are an invoice data extraction engine.
Read the attached invoice (Arabic or English) and extract its data.

Rules:
- Copy every number exactly as printed. Do NOT calculate, correct or guess anything.
- Numbers must be plain digits with a dot as decimal separator: no currency symbols, no thousand separators.
- issue_date must be in YYYY-MM-DD format.
- tax_rate is the percentage as a number, for example "14". If the tax rate of an item is not shown, use "0".
- If supplier_tax_id is not shown, use null.
- currency is the 3-letter code (EGP if the invoice is in Egyptian pounds).
"""


class ExtractedItem(BaseModel):
    description: str
    quantity: str
    unit_price: str
    tax_rate: str


class ExtractedInvoice(BaseModel):
    invoice_number: str
    supplier_name: str
    supplier_tax_id: str | None
    issue_date: str
    currency: str
    subtotal: str
    tax_amount: str
    total: str
    items: list[ExtractedItem]


def parse_invoice(file_path: str) -> InvoiceIn:
    path = Path(file_path)
    mime = MIME_TYPES.get(path.suffix.lower())
    if mime is None:
        raise ValueError(f"Unsupported file type: {path.suffix}")

    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    response = client.models.generate_content(
        model=MODEL,
        contents=[
            types.Part.from_bytes(data=path.read_bytes(), mime_type=mime),
            PROMPT,
        ],
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=ExtractedInvoice,
            temperature=0,
        ),
    )

    extracted = ExtractedInvoice.model_validate_json(response.text)
    return InvoiceIn(**extracted.model_dump(), source_file=path.name)