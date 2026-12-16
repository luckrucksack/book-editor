"""Locating a change on the page, from the PDF's own word boxes.

A change that cannot be anchored is the failure that would make the whole view
lie: a record would sit in the list with no words on the page to point at. So
nothing here guesses. The span is found by matching the proposed original
against the page's extracted words, and a miss raises `AnchoringError` carrying
what was looked for and what the page actually holds.
"""

from __future__ import annotations

from dataclasses import dataclass

from .errors import AnchoringError

Rect = tuple[float, float, float, float]


@dataclass(frozen=True)
class Word:
    """One word as the PDF draws it, in PDF points."""

    x0: float
    y0: float
    x1: float
    y1: float
    text: str

    @property
    def rect(self) -> Rect:
        return (self.x0, self.y0, self.x1, self.y1)


@dataclass(frozen=True)
class Anchor:
    """Where on the page a change sits, proved against the page's own words."""

    page: int
    rect: Rect
    boxes: list[Rect]
    before: str
    after: str
    occurrence: int = 1
    # For an insertion there are no words to strike through: the anchor is the
    # neighbour the words go next to, and this says which side.
    side: str | None = None
    # A page-level anchor covers the whole page and points at no words. It is
    # what a blank page or a page-wide query can be attached to: there is
    # nothing to match, and inventing a span would be a lie the view would
    # then draw on top of the page.
    page_level: bool = False

    def to_dict(self) -> dict:
        return {
            "page": self.page,
            "rect": list(self.rect),
            "boxes": [list(b) for b in self.boxes],
            "before": self.before,
            "after": self.after,
            "occurrence": self.occurrence,
            "side": self.side,
            "page_level": self.page_level,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Anchor":
        return cls(
            page=data["page"],
            rect=tuple(data["rect"]),
            boxes=[tuple(b) for b in data["boxes"]],
            before=data["before"],
            after=data["after"],
            occurrence=data.get("occurrence", 1),
            side=data.get("side"),
            page_level=data.get("page_level", False),
        )


def page_words(page) -> list[Word]:
    """The page's words in reading order, as the PDF draws them.

    PyMuPDF returns (x0, y0, x1, y1, word, block, line, index). Sorting on
    block/line/index gives reading order even where the drawing order does not.
    """
    raw = page.get_text("words")
    ordered = sorted(raw, key=lambda w: (w[5], w[6], w[7]))
    return [Word(w[0], w[1], w[2], w[3], w[4]) for w in ordered]


def _normalise(text: str) -> str:
    """Whitespace collapses to single spaces; PDFs have no newlines in words."""
    return " ".join(text.split())


def _joined(words: list[Word]) -> tuple[str, list[int]]:
    """The page as one line of text, plus where each word starts in it."""
    starts: list[int] = []
    cursor = 0
    for word in words:
        starts.append(cursor)
        cursor += len(word.text) + 1
    return " ".join(w.text for w in words), starts


def _union(boxes: list[Rect]) -> Rect:
    return (
        min(b[0] for b in boxes),
        min(b[1] for b in boxes),
        max(b[2] for b in boxes),
        max(b[3] for b in boxes),
    )


def locate(page, number: int, text: str, occurrence: int = 1, kind: str = "replace",
           side: str | None = None) -> Anchor:
    """Find `text` on the page and return its geometry.

    `occurrence` picks between repeats of the same words on one page: the
    second "MIDI" is not the first one, and an editor who meant the second must
    be able to say so.
    """
    needle = _normalise(text)
    if not needle:
        raise AnchoringError(
            f"page {number}: nothing to look for — the change names no original text"
        )
    words = page_words(page)
    if not words:
        raise AnchoringError(
            f"page {number} holds no extractable words, so {needle!r} cannot be anchored to it"
        )
    haystack, starts = _joined(words)
    ends = {starts[i] + len(words[i].text): i for i in range(len(words))}

    found: list[tuple[int, int]] = []
    cursor = haystack.find(needle)
    while cursor != -1:
        on_word_start = cursor in starts
        on_word_end = (cursor + len(needle)) in ends or (
            cursor + len(needle) < len(haystack) and haystack[cursor + len(needle)] == " "
        )
        if on_word_start and on_word_end:
            first = starts.index(cursor)
            last = ends[cursor + len(needle)] if (cursor + len(needle)) in ends else first
            found.append((first, last))
        cursor = haystack.find(needle, cursor + 1)

    if not found:
        raise AnchoringError(
            f"page {number} does not contain {needle!r}. The page's words were read "
            f"({len(words)} of them) and this span is not among them, so the change "
            "would point at nothing."
        )
    if occurrence > len(found):
        raise AnchoringError(
            f"page {number} contains {needle!r} {len(found)} time(s), not {occurrence}. "
            "Name an occurrence that exists."
        )

    first, last = found[occurrence - 1]
    boxes = [w.rect for w in words[first : last + 1]]
    before = words[first - 1].text if first > 0 else ""
    after = words[last + 1].text if last + 1 < len(words) else ""
    if kind == "insert":
        if side not in ("before", "after"):
            raise AnchoringError(
                f"an insertion on page {number} must say whether it goes before or after "
                f"{needle!r}; got {side!r}"
            )
    return Anchor(
        page=number,
        rect=_union(boxes),
        boxes=boxes,
        before=before,
        after=after,
        occurrence=occurrence,
        side=side if kind == "insert" else None,
    )


def caret(anchor: Anchor) -> tuple[float, float]:
    """Where the insertion mark goes: the left or right edge of the neighbour."""
    x0, y0, x1, y1 = anchor.rect
    if anchor.side == "before":
        return (x0, y0)
    return (x1, y0)


def locate_page(page, number: int) -> Anchor:
    """Anchor to the page itself, for a record that points at no words.

    A blank page has nothing to match, and a page-wide query ("is this page
    intentional?") belongs to the whole page. Both are real records; neither
    can be given a span without inventing one, so this returns the page's own
    rectangle and says plainly that it is page-level.
    """
    rect = page.rect
    return Anchor(
        page=number,
        rect=(rect.x0, rect.y0, rect.x1, rect.y1),
        boxes=[],
        before="",
        after="",
        occurrence=1,
        side=None,
        page_level=True,
    )
