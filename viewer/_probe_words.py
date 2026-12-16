"""Dump the words of the pages the first change records will anchor to."""
import pymupdf

SRC = "/Users/chriscoon/Library/Mobile Documents/com~apple~CloudDocs/01 Musical Creativity with Perl.pdf"
doc = pymupdf.open(SRC)
for n in (1, 2, 3, 18, 19):
    page = doc[n - 1]
    words = sorted(page.get_text("words"), key=lambda w: (w[5], w[6], w[7]))
    print(f"===== page {n}: {len(words)} words =====")
    print("TEXT:", repr(page.get_text("text"))[:900])
    print("WORDS:", " | ".join(w[4] for w in words[:60]))
    print()
