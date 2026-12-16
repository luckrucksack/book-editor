"""What a page is made of, counted and named.

The book was described as carrying graphs and charts. It does not, and this
module is how that was measured rather than assumed. Every drawing object in the
file is a filled rectangle: 430 grey bands at 0.941 fill, which are the shading
behind code blocks, and 28 white full-page backgrounds. There are no lines and no
curves, and a chart needs at least one of those.

So this is not a figure detector. It is a census: it counts the paths on a page,
names the class each one belongs to, and reports zero figures as a result of
having classified all of them. A path that belongs to no known class is an
error, not a curiosity — that is what a later revision of the manuscript with a
real chart in it would look like, and an ingest that shrugged at it would report
a clean run over a book it had stopped understanding.

The code-block bands are kept, because a code block is a real structural element
of this book and the viewer needs to know where the code sits.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .mupdf import pymupdf

# The grey of a code block's shading, and how far off it a fill may be and still
# be that band. Measured from the file: 0.941, repeated 430 times.
CODE_BLOCK_FILL = 0.941
FILL_TOLERANCE = 0.02

# A rectangle covering this much of the page is the page's own background.
BACKGROUND_AREA = 0.9

CODE_BLOCK = "code-block"
PAGE_BACKGROUND = "page-background"


@dataclass(frozen=True)
class Block:
    """A rectangle that is part of the page's structure, with its box."""

    kind: str
    bbox: tuple[float, float, float, float]
    fill: float


@dataclass
class Census:
    """One page's paths, counted and classified."""

    page: int
    paths: int = 0
    code_blocks: list[Block] = field(default_factory=list)
    backgrounds: list[Block] = field(default_factory=list)
    unknown: list[str] = field(default_factory=list)

    @property
    def figures(self) -> int:
        """Zero, by measurement: no path in this book is a chart.

        This stays zero only while `unknown` is empty. An unclassified path
        means the census stopped understanding the page, and the count it would
        report is not trustworthy.
        """
        return 0

    @property
    def ok(self) -> bool:
        return not self.unknown

    def classes(self) -> dict[str, int]:
        return {CODE_BLOCK: len(self.code_blocks), PAGE_BACKGROUND: len(self.backgrounds)}

    def line(self) -> str:
        counted = ", ".join(f"{n} {name}" for name, n in sorted(self.classes().items()))
        text = f"{self.paths} path(s): {counted or 'none'}; {self.figures} figure(s)"
        if self.unknown:
            text += f"; {len(self.unknown)} path(s) NOT CLASSIFIED"
        return text


def _fill_value(item: dict) -> float | None:
    """The grey level of a fill, or None when the path is not filled grey."""
    fill = item.get("fill")
    if fill is None:
        return None
    return sum(fill) / len(fill)


def census_page(page: pymupdf.Page, number: int) -> Census:
    """Classify every path on one page, and refuse to guess at any of them."""
    result = Census(page=number)
    page_area = page.rect.get_area()

    for item in page.get_drawings():
        result.paths += 1
        kind = item.get("type", "?")
        items = item.get("items") or []
        fill = _fill_value(item)
        rect = item.get("rect")

        if kind != "f" or fill is None:
            result.unknown.append(
                f"path {result.paths} is a {kind!r} with {'no' if fill is None else 'a'} fill; "
                "a stroked or unfilled path is not a code block or a background"
            )
            continue

        # Every item must be a rectangle. A line or a curve is the beginning of
        # a chart, and it is the whole reason this module exists.
        shapes = {entry[0] for entry in items}
        if shapes - {"re"}:
            result.unknown.append(
                f"path {result.paths} contains {sorted(shapes - {'re'})} items; "
                "lines and curves are not part of this book"
            )
            continue

        box = (rect.x0, rect.y0, rect.x1, rect.y1)
        area = rect.get_area()
        if abs(fill - CODE_BLOCK_FILL) <= FILL_TOLERANCE and area < BACKGROUND_AREA * page_area:
            result.code_blocks.append(Block(CODE_BLOCK, box, fill))
        elif area >= BACKGROUND_AREA * page_area:
            result.backgrounds.append(Block(PAGE_BACKGROUND, box, fill))
        else:
            shown = tuple(round(component, 3) for component in item["fill"])
            result.unknown.append(
                f"path {result.paths} is a filled rectangle with fill {shown} covering "
                f"{area / page_area:.1%} of the page; that is neither a code block "
                f"(grey {CODE_BLOCK_FILL}) nor a background"
            )

    # A placed image is not part of this book either, and it is how a screenshot
    # of a chart would arrive.
    for index, info in enumerate(page.get_image_info(), start=1):
        result.unknown.append(
            f"placed image {index} at {tuple(round(v, 1) for v in info['bbox'])}; "
            "this book has no placed images, so a figure may have been added"
        )

    return result


def census_document(doc: pymupdf.Document) -> list[Census]:
    return [census_page(page, number) for number, page in enumerate(doc, start=1)]
