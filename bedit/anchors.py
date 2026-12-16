"""The word grid: every word's real position on the page, and how to anchor to it.

An edit in this book is not a note. It is a span of words on a page, and the
only way a viewer can draw it over the page as it actually appears is if the
ingest kept the position of every word. So the ingest does.

The unit is one page, written to `pages/pNNN.json`: the page size in points,
every word with its box, the lines the words fall on, and the rectangles that are
the shading behind code blocks. Coordinates are PDF points with the origin at the
top left, x right and y down, which is PyMuPDF's convention and the convention
used everywhere here. The viewer renders the page itself and maps points to
pixels by multiplying by its own `dpi / 72`.

An anchor is a page and a range of word ordinals:

    {"page": 9, "first": 12, "last": 18}

Word ordinals are the page's reading order, which is what PyMuPDF returns from
`get_text("words")` and is stable for a given PDF. An anchor that names a word
the page does not have is an error, not an empty span: a change that cannot be
anchored to real words on the page cannot be shown, so it is reported.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .errors import BookError
from .mupdf import pymupdf


@dataclass(frozen=True)
class Word:
    """One word, with the box it occupies on the page."""

    index: int
    text: str
    bbox: tuple[float, float, float, float]
    block: int
    line: int


@dataclass(frozen=True)
class Line:
    """The words that share a line, so a span can be read back as it was set."""

    block: int
    line: int
    first: int
    last: int
    bbox: tuple[float, float, float, float]
    text: str


@dataclass
class PageGeometry:
    """Everything a viewer needs to place marks on one page."""

    page: int
    size_pt: tuple[float, float]
    words: list[Word]
    lines: list[Line]
    code_blocks: list[tuple[float, float, float, float]] = field(default_factory=list)

    def to_json(self) -> dict:
        return asdict(self)

    def word(self, index: int) -> Word:
        if not 0 <= index < len(self.words):
            raise BookError(
                f"page {self.page} has {len(self.words)} words, so word {index} cannot be anchored"
            )
        return self.words[index]

    def resolve(self, first: int, last: int) -> dict:
        """The text and the box an anchor covers. Raises when it covers nothing real."""
        if last < first:
            raise BookError(f"anchor {first}..{last} on page {self.page} runs backwards")
        box = pymupdf.Rect(self.word(first).bbox)
        for index in range(first, last + 1):
            box |= pymupdf.Rect(self.word(index).bbox)
        text = " ".join(self.words[i].text for i in range(first, last + 1))
        return {
            "page": self.page,
            "first": first,
            "last": last,
            "text": text,
            "bbox": [box.x0, box.y0, box.x1, box.y1],
        }


def extract_geometry(
    page: pymupdf.Page,
    number: int,
    code_blocks: list[tuple[float, float, float, float]] | None = None,
) -> PageGeometry:
    """Read one page's words and lines straight out of the PDF.

    The words are sorted into reading order by block, then line, then position
    within the line, before they are numbered. PyMuPDF's raw order happens to
    agree with that on all 28 pages of this book, but the viewer sorts
    explicitly, and an index that means one thing here and another there is
    exactly the drift this grid exists to prevent.
    """
    raw = sorted(page.get_text("words"), key=lambda entry: (entry[5], entry[6], entry[7]))
    words = [
        Word(
            index=index,
            text=entry[4],
            bbox=(entry[0], entry[1], entry[2], entry[3]),
            block=entry[5],
            line=entry[6],
        )
        for index, entry in enumerate(raw)
    ]

    grouped: dict[tuple[int, int], list[Word]] = {}
    for word in words:
        grouped.setdefault((word.block, word.line), []).append(word)

    lines = []
    for (block, line), members in grouped.items():
        box = pymupdf.Rect(members[0].bbox)
        for member in members[1:]:
            box |= pymupdf.Rect(member.bbox)
        lines.append(
            Line(
                block=block,
                line=line,
                first=members[0].index,
                last=members[-1].index,
                bbox=(box.x0, box.y0, box.x1, box.y1),
                text=" ".join(m.text for m in members),
            )
        )
    lines.sort(key=lambda entry: (entry.block, entry.line))

    return PageGeometry(
        page=number,
        size_pt=(page.rect.width, page.rect.height),
        words=words,
        lines=lines,
        code_blocks=list(code_blocks or []),
    )


def geometry_path(page: int) -> str:
    return f"pages/p{page:03d}.json"


def write_geometry(store, geometry: PageGeometry) -> Path:
    return store.write_text(geometry_path(geometry.page), json.dumps(geometry.to_json(), indent=1) + "\n")


def load_geometry(store, page: int) -> PageGeometry:
    """Read a page's word grid back from the store, where a viewer will look for it."""
    path = store.root / geometry_path(page)
    if not path.exists():
        raise BookError(
            f"no word grid for page {page} at {store.relative(geometry_path(page))}. "
            "Run `bedit ingest` (or `bedit smoke` for a few pages) first."
        )
    data = json.loads(path.read_text(encoding="utf-8"))
    return PageGeometry(
        page=data["page"],
        size_pt=tuple(data["size_pt"]),
        words=[Word(**word) for word in data["words"]],
        lines=[Line(**line) for line in data["lines"]],
        code_blocks=[tuple(box) for box in data.get("code_blocks", [])],
    )


def parse_span(spec: str) -> tuple[int, int]:
    """`12-18` or `12` for a single word."""
    spec = spec.strip()
    if "-" in spec:
        first, _, last = spec.partition("-")
        return int(first), int(last)
    return int(spec), int(spec)
