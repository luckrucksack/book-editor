"""Contact sheet of every page, so the whole book can be seen at once."""
import pathlib

import pymupdf

SRC = "/Users/chriscoon/Library/Mobile Documents/com~apple~CloudDocs/01 Musical Creativity with Perl.pdf"
OUT = pathlib.Path("/Users/chriscoon/.hermes/profiles/book-editor/cache/scratch/w2")
OUT.mkdir(parents=True, exist_ok=True)

doc = pymupdf.open(SRC)
try:
    from PIL import Image, ImageDraw
except ImportError as exc:
    print("PIL not available:", exc)
    raise SystemExit(1)

COLS, ROWS = 7, 4
TW, TH = 200, 259
sheet = Image.new("RGB", (COLS * TW, ROWS * (TH + 14)), "white")
draw = ImageDraw.Draw(sheet)
for i, page in enumerate(doc):
    r, c = divmod(i, COLS)
    pix = page.get_pixmap(matrix=pymupdf.Matrix(TW / page.rect.width, TW / page.rect.width))
    img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    img = img.resize((TW, TH))
    x, y = c * TW, r * (TH + 14)
    sheet.paste(img, (x, y))
    draw.text((x + 4, y + TH + 1), f"p{i+1}", fill="black")
sheet.save(OUT / "contact.png")
print("wrote", OUT / "contact.png", sheet.size)
