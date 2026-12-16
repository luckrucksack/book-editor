"""The figure guard: a diagram that is not there today is caught tomorrow.

This book carries no figures. That was measured, not assumed: every drawing
object in the file is a filled rectangle — the grey bands behind code blocks and
the white page backgrounds — and there is no line, no curve and no placed image.
A chart needs at least one of those.

So there is no diagram reader here. There is a guard instead. It walks every
page, classifies every drawing object and every image, and treats anything that
is not a filled rectangle as a figure and routes it to be read. A later revision
of the manuscript that does carry a chart therefore fails the guard loudly
rather than being silently skipped.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from .model import VerifierError

# PyMuPDF path-item types: 're' is a rectangle, 'l' a line, 'c' a curve, 'qu' a quad.
RECT_ONLY = frozenset({"re"})


@dataclass(frozen=True, slots=True)
class Drawing:
    """One drawing object, reduced to the facts the guard needs."""

    page: int
    kinds: frozenset[str]
    filled: bool
    fill: tuple[float, ...] | None

    @property
    def is_filled_rectangle(self) -> bool:
        return self.filled and self.kinds <= RECT_ONLY

    def describe(self) -> str:
        kinds = ",".join(sorted(self.kinds)) or "empty"
        shade = "filled" if self.filled else "stroked"
        colour = ""
        if self.fill:
            grey = self.fill[0]
            colour = f" grey={grey:.3f}" if len(set(round(c, 3) for c in self.fill)) == 1 else f" rgb={self.fill}"
        return f"p{self.page} {shade} {kinds}{colour}"


@dataclass(frozen=True, slots=True)
class Figure:
    """Something that is not shading: it needs a reader."""

    page: int
    kind: str  # "drawing" or "image"
    detail: str


@dataclass(frozen=True, slots=True)
class Census:
    pages: int
    drawings: tuple[Drawing, ...]
    images: tuple[tuple[int, int], ...]  # (page, xref)
    figures: tuple[Figure, ...] = field(default_factory=tuple)

    def shades(self, *, grey: bool) -> int:
        """Filled rectangles, split by whether their fill is a single grey."""
        count = 0
        for d in self.drawings:
            if not d.is_filled_rectangle or not d.fill:
                continue
            is_grey = len(set(round(c, 3) for c in d.fill)) == 1 and 0.0 < d.fill[0] < 1.0
            if is_grey == grey:
                count += 1
        return count

    def summary(self) -> str:
        return (
            f"{len(self.drawings)} drawing objects across {self.pages} pages: "
            f"{self.shades(grey=True)} grey code-block bands, "
            f"{self.shades(grey=False)} page backgrounds, "
            f"{len(self.images)} embedded images, {len(self.figures)} figures"
        )


def census(path: Path) -> Census:
    """Classify every drawing object and image in the PDF."""
    try:
        import pymupdf
    except ImportError as exc:  # pragma: no cover - environment dependent
        raise VerifierError(f"pymupdf is not installed, so the guard cannot run: {exc}") from exc

    doc = pymupdf.open(path)
    try:
        drawings: list[Drawing] = []
        images: list[tuple[int, int]] = []
        figures: list[Figure] = []
        for page in doc:
            number = page.number + 1
            for raw in page.get_drawings():
                kinds = frozenset(item[0] for item in raw.get("items", []))
                fill = tuple(raw["fill"]) if raw.get("fill") is not None else None
                drawing = Drawing(page=number, kinds=kinds, filled=fill is not None, fill=fill)
                drawings.append(drawing)
                if not drawing.is_filled_rectangle:
                    figures.append(
                        Figure(page=number, kind="drawing", detail=drawing.describe())
                    )
            for image in page.get_images(full=True):
                xref = image[0]
                images.append((number, xref))
                figures.append(
                    Figure(page=number, kind="image", detail=f"p{number} embedded image xref={xref}")
                )
        return Census(
            pages=doc.page_count,
            drawings=tuple(drawings),
            images=tuple(images),
            figures=tuple(figures),
        )
    finally:
        doc.close()
