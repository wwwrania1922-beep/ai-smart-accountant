from PIL import Image, ImageDraw, ImageFont

W, H = 800, 1000
img = Image.new("RGB", (W, H), "white")
d = ImageDraw.Draw(img)
font = ImageFont.truetype("arial.ttf", 28)

lines = [
    "Al-Amal Supplies Co.",
    "Tax ID: 100-200-400",
    "Invoice No: INV-200",
    "Date: 2026-11-25",
    "",
    "Item            Qty   Price    Total",
    "A4 Paper         10   150.00   1500.00",
    "Pens             20    12.50    250.00",
    "",
    "Subtotal:               1750.00",
    "VAT 14%:                 245.00",
    "Total:                  1995.00",
]
y = 60
for line in lines:
    d.text((50, y), line, fill="black", font=font)
    y += 50

img.save("test_invoice.png")
print("saved test_invoice.png")