"""The book as pages: rendered, measured, and readable one page at a time.

Every write goes through the store, which refuses a path outside the repository
and a path that escapes the store with `..`, and nothing else (docs/paths.md).
The rendered page images are a cache rather than book material: they are made
again from the PDF whenever they are asked for, so they live under `render/`,
which is ignored.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pymupdf

from bedit.pdf import open_book, page_text, sha256

# The resolution the proof is read at. 150 dpi keeps a letter page under 1,300
# pixels wide, which is legible on a laptop and on a phone without shipping a
# 4 MB image per page.
DEFAULT_DPI = 150


@dataclass(frozen=True)
class PageGeometry:
    """A page's size in PDF points, which is the coordinate system overlays use."""

    page: int
    width: float
    height: float

    def to_dict(self) -> dict:
        return {"page": self.page, "width": self.width, "height": self.height}


class Book:
    """An open PDF, plus the store its renders are cached in."""

    def __init__(self, source: Path, store, dpi: int = DEFAULT_DPI):
        self.source = Path(source)
        self.store = store
        self.dpi = dpi
        self.doc = open_book(self.source)
        self.digest = sha256(self.source)

    @property
    def pages(self) -> int:
        return self.doc.page_count

    def geometry(self, number: int) -> PageGeometry:
        rect = self._page(number).rect
        return PageGeometry(number, rect.width, rect.height)

    def text(self, number: int) -> str:
        return page_text(self._page(number))

    def words(self, number: int) -> list[dict]:
        from .anchor import page_words

        return [
            {"x0": w.x0, "y0": w.y0, "x1": w.x1, "y1": w.y1, "text": w.text}
            for w in page_words(self._page(number))
        ]

    def image(self, number: int) -> bytes:
        """The page as PNG, rendered once and kept."""
        cached = self.store.root / "render" / f"p{number:03d}-{self.dpi}.png"
        if cached.exists() and cached.stat().st_size:
            return cached.read_bytes()
        png = self._page(number).get_pixmap(dpi=self.dpi).tobytes("png")
        self.store.write_bytes(f"render/p{number:03d}-{self.dpi}.png", png)
        return png

    def _page(self, number: int) -> pymupdf.Page:
        if not 1 <= number <= self.pages:
            from .errors import ViewerError

            raise ViewerError(f"page {number} is outside this book's 1..{self.pages}")
        return self.doc[number - 1]

    def close(self) -> None:
        self.doc.close()
