"""Find the exact word tokens the first change records will anchor to."""
import pymupdf

SRC = (
    "/Users/chriscoon/Library/Mobile Documents/com~apple~CloudDocs/"
    "01 Musical Creativity with Perl.pdf"
)
doc = pymupdf.open(SRC)

for n in (2, 18, 19):
    page = doc[n - 1]
    words = [w[4] for w in page.get_text("words")]
    print(f"===== page {n} =====")
    if n == 2:
        hits = [w for w in words if "Advanced" in w or "**" in w]
        print("  advanced/**:", hits)
        print("  text line:", repr(page.get_text("text").splitlines()[0]) if page.get_text("text") else "")
    if n == 18:
        text = page.get_text("text")
        for line in text.splitlines():
            if "  " in line:
                print("  double space:", repr(line))
        print("  'harmony' tokens:", [w for w in words if "harmony" in w.lower()])
    if n == 19:
        print("  words:", words)
        print("  text:", repr(page.get_text("text")))
doc.close()
