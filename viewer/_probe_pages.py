"""Render the low-text pages so a chart can be seen rather than inferred."""
import pymupdf

SRC = "/Users/chriscoon/Library/Mobile Documents/com~apple~CloudDocs/01 Musical Creativity with Perl.pdf"
OUT = "/Users/chriscoon/.hermes/profiles/book-editor/cache/scratch/w2"
import pathlib
pathlib.Path(OUT).mkdir(parents=True, exist_ok=True)

doc = pymupdf.open(SRC)
for n in (8, 10, 17, 19, 21, 24, 6, 12):
    page = doc[n - 1]
    pix = page.get_pixmap(dpi=110)
    p = f"{OUT}/page{n:03d}.png"
    pix.save(p)
    print(p, pix.width, "x", pix.height)
