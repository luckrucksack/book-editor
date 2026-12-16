"""Measure the book's figures independently of W1's detector.

Read-only. Reports embedded raster images, vector drawings and text density
per page so a chart the detector skipped shows up as a number here.
"""
import sys

import pymupdf

SRC = "/Users/chriscoon/Library/Mobile Documents/com~apple~CloudDocs/01 Musical Creativity with Perl.pdf"

doc = pymupdf.open(SRC)
print("pages:", doc.page_count)
print(f"{'pg':>3} {'imgs':>5} {'draw':>5} {'chars':>6} {'words':>6}  images(px)")
total = 0
for i, page in enumerate(doc, start=1):
    imgs = page.get_images(full=True)
    draws = page.get_drawings()
    chars = len(page.get_text("text").strip())
    words = len(page.get_text("words"))
    total += len(imgs)
    detail = ", ".join(f"{im[2]}x{im[3]}" for im in imgs[:4])
    print(f"{i:>3} {len(imgs):>5} {len(draws):>5} {chars:>6} {words:>6}  {detail}")
print("total embedded raster images:", total)

# Are the drawings on any page big enough to be a chart? Measure the bounding
# box of all vector paths per page as a fraction of the page.
print("\nvector ink coverage per page (bbox of all paths / page area):")
for i, page in enumerate(doc, start=1):
    paths = page.get_drawings()
    if not paths:
        continue
    x0 = min(p["rect"].x0 for p in paths)
    y0 = min(p["rect"].y0 for p in paths)
    x1 = max(p["rect"].x1 for p in paths)
    y1 = max(p["rect"].y1 for p in paths)
    box = pymupdf.Rect(x0, y0, x1, y1)
    frac = box.get_area() / page.rect.get_area()
    if frac > 0.05:
        print(f"  page {i:>3}: {len(paths):>4} paths, box {box.width:.0f}x{box.height:.0f}pt, {frac*100:.0f}% of page")
