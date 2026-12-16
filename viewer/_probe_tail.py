"""Render the dense tail pages, where a table or chart would be."""
import pathlib

import pymupdf

SRC = "/Users/chriscoon/Library/Mobile Documents/com~apple~CloudDocs/01 Musical Creativity with Perl.pdf"
OUT = pathlib.Path("/Users/chriscoon/.hermes/profiles/book-editor/cache/scratch/w2")
OUT.mkdir(parents=True, exist_ok=True)
doc = pymupdf.open(SRC)
for n in (25, 26, 27, 28, 19, 17):
    page = doc[n - 1]
    page.get_pixmap(dpi=110).save(str(OUT / f"tail{n:03d}.png"))
    print(OUT / f"tail{n:03d}.png")
