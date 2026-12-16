"""Verify the figure finding: enumerate every drawing object by type and paint.

A chart drawn as vector artwork is filled paths, strokes and lines, so "no
raster images" does not settle it. This walks every page and classifies every
path, every fill colour, every stroke, every displayed image, and every glyph
that could be drawing a box, then checks the pages carrying many numbers.

Read the original file only; writes nothing.
"""

from __future__ import annotations

import collections
import pymupdf

SRC = (
    "/Users/chriscoon/Library/Mobile Documents/com~apple~CloudDocs/"
    "01 Musical Creativity with Perl.pdf"
)

BOX_GLYPHS = set("─│┌┐└┘├┤┬┴┼╔╗╚╝║═╭╮╯╰▁▔▏▕▲▼◄►↑↓←→■□●○◆◇")

doc = pymupdf.open(SRC)
print(f"pages: {doc.page_count}")

kinds = collections.Counter()
colours = collections.Counter()
strokes = collections.Counter()
per_page_rect = {}
per_page_other = {}
dashes = 0

for index in range(doc.page_count):
    page = doc[index]
    number = index + 1
    rects = others = 0
    for path in page.get_drawings():
        dashes += 1 if path.get("dashes") not in ("[] 0", None, "") else 0
        for item in path["items"]:
            kinds[item[0]] += 1
            if item[0] == "re":
                rects += 1
                for key in ("fill", "color"):
                    value = path.get(key)
                    if value is not None:
                        colours[(key, tuple(round(c, 3) for c in value))] += 1
                if path.get("color") is not None:
                    strokes[tuple(round(c, 3) for c in path["color"])] += 1
            else:
                others += 1
    per_page_rect[number] = rects
    per_page_other[number] = others

print("\n-- path items by type (whole book) --")
for name, count in kinds.most_common():
    print(f"  {name:<6} {count}")

print("\n-- fill / stroke colours --")
for (key, value), count in colours.most_common():
    print(f"  {key:<6} {value} x{count}")
print(f"  stroked paths: {len(strokes)} distinct colours, {sum(strokes.values())} occurrences")
print(f"  dashed paths: {dashes}")

print("\n-- displayed images --")
images = 0
for index in range(doc.page_count):
    page = doc[index]
    for image in page.get_images(full=True):
        images += 1
        print(f"  page {index + 1}: xref {image[0]} {image[2]}x{image[3]}")
print(f"  total displayed images: {images}")

print("\n-- box-drawing / arrow glyphs --")
found = 0
for index in range(doc.page_count):
    text = doc[index].get_text("text")
    hits = [ch for ch in text if ch in BOX_GLYPHS]
    if hits:
        found += len(hits)
        print(f"  page {index + 1}: {collections.Counter(hits)}")
print(f"  total: {found}")

print("\n-- rectangles per page, and what they are --")
total_rect = total_other = 0
bands = 0
for number in range(1, doc.page_count + 1):
    rects = per_page_rect[number]
    others = per_page_other[number]
    total_rect += rects
    total_other += others
    page = doc[number - 1]
    height = page.rect.height
    # A shading band is a single filled rectangle that is wide and short.
    band = 0
    for path in page.get_drawings():
        for item in path["items"]:
            if item[0] != "re":
                continue
            r = item[1]
            if r.height <= 0.08 * height and r.width >= 0.5 * page.rect.width:
                band += 1
    bands += band
    print(f"  p{number:<3} rects {rects:<3} non-rect {others:<3} bands {band:<3}")
print(f"\n  rectangles total {total_rect}, non-rectangle items total {total_other}")
print(f"  shading bands (wide + short) {bands}")

print("\n-- pages carrying many numeric tokens --")
for number in range(1, doc.page_count + 1):
    text = doc[number - 1].get_text("text")
    tokens = [t for t in text.split() if any(ch.isdigit() for ch in t)]
    if len(tokens) >= 12:
        sample = " ".join(tokens[:14])
        print(f"  p{number}: {len(tokens)} tokens — {sample}")

doc.close()
