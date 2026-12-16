"""The reader: the printed page beside the same page rebuilt from its own lines.

Two panes, one page index. The left pane is the page as it was printed, with each
record's own word boxes drawn over it. The right pane is the page rebuilt from the
word grid the ingest wrote, one row per printed line, in the page's own order, so a
line on the left is a line on the right and neither pane reflows into the other.

The grid is the right pane's source because it carries the page's line structure in
one place. It is not a second opinion about the page: the ingest and
`anchor.page_words` sort words by the same `(block, line, word)` key, so a word's
position in the grid and its box in a record's anchor are the same word. `_word_under`
matches on the boxes rather than on the words' text, because matching text would put
a mark on the wrong occurrence of a word the page repeats.

A record whose boxes match no word on the page is reported in `unplaced` instead of
being dropped. A mark that silently fails to appear is the one failure this view
exists to prevent, and a record that vanishes without a word is indistinguishable
from a record that was never there.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

from .errors import ViewerError
from .model import Change

# A word's box in the grid and the same word's box in an anchor come from the same
# extraction, so they agree to well under a point. The tolerance is here so that a
# last-digit difference is not read as "this record points at no word", which would
# put a record in the report that is really on the page.
TOLERANCE = 0.05


def grid_path(page: int) -> str:
    """Where the ingest keeps one page's word grid, relative to the store."""
    return f"pages/p{page:03d}.json"


def load_grid(store, page: int) -> dict:
    """The stored word grid for one page.

    The right pane is built from this file, so a page without one cannot be shown
    beside the printed page. That is said here rather than drawn as an empty pane,
    because an empty pane reads as a page with no words on it.
    """
    relative = grid_path(page)
    try:
        raw = store.read_text(relative)
    except OSError as exc:
        raise ViewerError(
            f"page {page} has no word grid at {relative} ({exc}); the reader builds its "
            f"right pane from the grid, so this page has nothing to put there"
        ) from exc
    grid = json.loads(raw)
    missing = [key for key in ("size_pt", "words", "lines") if key not in grid]
    if missing:
        raise ViewerError(
            f"the grid for page {page} ({relative}) is missing {', '.join(missing)}; "
            "it was not written by this ingest, so the reader will not guess at it"
        )
    return grid


def _word_under(box, words: list[dict]) -> int | None:
    """The grid word a record's box was drawn from, or None."""
    for index, word in enumerate(words):
        x0, y0, x1, y1 = word["bbox"]
        if (abs(box[0] - x0) <= TOLERANCE and abs(box[1] - y0) <= TOLERANCE
                and abs(box[2] - x1) <= TOLERANCE and abs(box[3] - y1) <= TOLERANCE):
            return index
    return None


def word_indices(change: Change, words: list[dict]) -> list[int]:
    """The grid words a record's anchor boxes cover, in the order it covers them."""
    found: list[int] = []
    for box in change.anchor.boxes:
        index = _word_under(box, words)
        if index is not None and index not in found:
            found.append(index)
    return found


def _line_holding(index: int, lines: list[dict]) -> int | None:
    """Where in `lines` the line holding this word sits, or None if none does."""
    for position, line in enumerate(lines):
        if line["first"] <= index <= line["last"]:
            return position
    return None


def _is_code(bbox, code_blocks: list[list[float]]) -> bool:
    """Whether a line sits inside one of the page's code-block rectangles.

    The ingest records a grey band behind each code line. A line inside a band is
    code, and the right pane sets it in a monospace face, so the page's two kinds of
    line stay tellable apart without reading them.
    """
    x0, y0, x1, y1 = bbox
    return any(
        band[0] - 1 <= x0 and band[1] - 1 <= y0 and x1 <= band[2] + 1 and y1 <= band[3] + 1
        for band in code_blocks
    )


@dataclass(frozen=True)
class _Placed:
    """One record, and where its words sit in the page's lines."""

    change: Change
    indices: list[int]
    row: int
    within_one_line: bool


def _place(change: Change, words: list[dict], lines: list[dict]) -> _Placed | None:
    """Where this record sits in the page's lines, or None if it sits nowhere."""
    indices = word_indices(change, words)
    if not indices:
        return None
    row = _line_holding(indices[0], lines)
    if row is None:
        return None
    return _Placed(change, indices, row, indices[-1] <= lines[row]["last"])


def _record(change: Change) -> dict:
    """A record as the panes need it: what it says, and the boxes to draw it in."""
    return {
        "id": change.id,
        "kind": change.kind,
        "status": change.status,
        "category": change.category,
        "original": change.original,
        "replacement": change.replacement,
        "reason": change.reason,
        "boxes": [list(box) for box in change.anchor.boxes],
        "page_level": change.anchor.page_level,
        "side": change.anchor.side,
    }


def _decided(placed: _Placed) -> bool:
    """Whether a record's own words are written into the right pane.

    Only a decided replacement or insertion whose span sits inside one printed line
    is written in. A deletion is not: its words stay, struck through inside their
    mark, because a hole would leave the reader unable to see what is being cut. A
    record still under proposal is not written in either, because the corrected page
    is the page after the decisions and not the page after the suggestions.
    """
    change = placed.change
    return (
        change.status == "accepted"
        and change.kind in ("replace", "insert")
        and bool(change.replacement)
        and placed.within_one_line
    )


def _token(text: str, changes: list[str], applied: bool) -> dict:
    """One run of text on a line, and the records that touch it."""
    return {"text": text, "changes": changes, "applied": applied}


def page_payload(page: int, grid: dict, changes: list[Change]) -> dict:
    """One page, both ways: as printed, and rebuilt from its own lines."""
    words = grid["words"]
    lines = grid["lines"]
    code_blocks = grid.get("code_blocks") or []

    records: list[dict] = []
    unplaced: list[str] = []
    crossing: list[str] = []
    marks: dict[int, list[str]] = {}
    replaces: dict[int, _Placed] = {}
    inserted_before: dict[int, _Placed] = {}
    inserted_after: dict[int, _Placed] = {}

    for change in sorted(changes, key=lambda c: c.id):
        if change.page != page:
            continue
        if change.anchor.page_level:
            records.append(_record(change))
            continue
        placed = _place(change, words, lines)
        if placed is None:
            unplaced.append(change.id)
            continue
        records.append(_record(change))
        for index in placed.indices:
            marks.setdefault(index, []).append(change.id)
        if _decided(placed):
            if change.kind == "replace":
                replaces[placed.indices[0]] = placed
            elif change.anchor.side == "before":
                inserted_before[placed.indices[0]] = placed
            else:
                inserted_after[placed.indices[-1]] = placed
        elif change.status == "accepted" and change.kind in ("replace", "insert") and change.replacement:
            # Decided, but its span runs past the end of the line it starts on.
            # Writing the replacement in would push its text across a line break the
            # page printed, which is the reflow this pane exists to avoid. So the
            # words are marked and the record is reported, rather than quietly not
            # applied where a reader would take the silence for agreement.
            crossing.append(change.id)

    rows: list[list[dict]] = []
    for line in lines:
        tokens: list[dict] = []
        index = line["first"]
        while index <= line["last"]:
            insert = inserted_before.get(index)
            if insert is not None:
                tokens.append(_token(insert.change.replacement, [insert.change.id], True))
            replace = replaces.get(index)
            if replace is not None:
                tokens.append(_token(replace.change.replacement, [replace.change.id], True))
                index = replace.indices[-1] + 1
                continue
            tokens.append(_token(words[index]["text"], marks.get(index, []), False))
            insert = inserted_after.get(index)
            if insert is not None:
                tokens.append(_token(insert.change.replacement, [insert.change.id], True))
            index += 1
        rows.append(tokens)

    return {
        "page": page,
        "size_pt": list(grid["size_pt"]),
        "grid": grid_path(page),
        "lines": [
            {
                "line": line["line"],
                "block": line["block"],
                "code": _is_code(line["bbox"], code_blocks),
                "words": tokens,
            }
            for line, tokens in zip(lines, rows)
        ],
        "records": records,
        "unplaced": unplaced,
        "crossing": crossing,
    }
