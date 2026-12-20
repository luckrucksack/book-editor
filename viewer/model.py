"""The change record: what an editor proposes, and what happened to it.

A change is never free text. It carries the page it belongs to, the exact words
it replaces, the replacement, why, and whether it was accepted or rejected. The
geometry lives in an `Anchor` (see `anchor.py`) and is resolved from the PDF,
never typed in, so every record on screen points at words that are really there.
"""

from __future__ import annotations

import json
import os
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from .anchor import Anchor

# What kind of editorial act this is. The categories match the way a copyeditor
# files work: mechanics, house style, the author's own consistency, questions of
# fact or of the figures, and the layout of the page itself.
#
# "claim" is for a statement the book makes that a computation contradicts: a
# chord spelled wrongly, an interval that is not that many semitones, a code
# block whose real output disagrees with the prose. Its reason carries the
# computation, because the verdict is only as good as the working behind it.
CATEGORIES = ("spelling", "consistency", "style", "fact", "claim", "figure", "layout")

# Replace one span with another, remove a span, put words in where there are
# none, or ask a question about a span or a page. A query is what a proofreader
# writes in the margin: it proposes nothing, it asks, and the author answers.
# An insertion anchors to its neighbour and says which side it goes on.
KINDS = ("replace", "delete", "insert", "query")

STATUSES = ("proposed", "accepted", "rejected")

CHANGES_FILE = "changes.json"


class ChangeError(Exception):
    """Something about a change is wrong before it can be recorded."""


def now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def new_id() -> str:
    return "c" + uuid.uuid4().hex[:8]


@dataclass
class Change:
    """One proposed edit, anchored to real words on a real page."""

    id: str
    page: int
    kind: str
    category: str
    original: str
    replacement: str
    reason: str
    anchor: Anchor
    status: str = "proposed"
    created: str = field(default_factory=now)
    resolved: str | None = None
    # Written by tools/make_review_sheet.py and read by the note generators.
    # Carried through a save untouched so accepting a change cannot drop the
    # classification; opaque here, because which class a change belongs to is an
    # editor's call and not something this model can check.
    review: dict | None = None

    def __post_init__(self) -> None:
        if self.kind not in KINDS:
            raise ChangeError(f"kind {self.kind!r} is not one of {KINDS}")
        if self.category not in CATEGORIES:
            raise ChangeError(f"category {self.category!r} is not one of {CATEGORIES}")
        if self.status not in STATUSES:
            raise ChangeError(f"status {self.status!r} is not one of {STATUSES}")
        if self.kind == "insert" and not self.replacement:
            raise ChangeError("an insertion needs text to insert")
        if self.kind == "delete" and not self.original:
            raise ChangeError("a deletion needs text to delete")
        if self.kind == "replace" and (not self.original or not self.replacement):
            raise ChangeError("a replacement needs both the original and the replacement")
        if self.kind == "query":
            if self.replacement:
                raise ChangeError(
                    "a query proposes nothing; put the question in the reason. If you "
                    "know the replacement, record a replace instead"
                )
            if not self.anchor.page_level and not self.original:
                raise ChangeError("a query on a span must name the span it is asking about")
        if not self.reason.strip():
            raise ChangeError("every change carries a reason; that is the record's whole point")

    @property
    def resolved_status(self) -> bool:
        return self.status in ("accepted", "rejected")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "page": self.page,
            "kind": self.kind,
            "category": self.category,
            "original": self.original,
            "replacement": self.replacement,
            "reason": self.reason,
            "status": self.status,
            "created": self.created,
            "resolved": self.resolved,
            "anchor": self.anchor.to_dict(),
            **({"review": self.review} if self.review is not None else {}),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Change":
        return cls(
            id=data["id"],
            page=data["page"],
            kind=data["kind"],
            category=data["category"],
            original=data["original"],
            replacement=data["replacement"],
            reason=data["reason"],
            status=data["status"],
            created=data.get("created") or now(),
            resolved=data.get("resolved"),
            anchor=Anchor.from_dict(data["anchor"]),
            review=data.get("review"),
        )


@dataclass
class BookRef:
    """Which bytes of which book this set of changes belongs to."""

    source: str
    sha256: str
    pages: int

    def to_dict(self) -> dict:
        return {"source": self.source, "sha256": self.sha256, "pages": self.pages}


class ChangeSet:
    """Every change for one book, and the file it is kept in."""

    def __init__(self, path: Path, book: BookRef | None = None):
        self.path = path
        self.book = book
        self.changes: list[Change] = []

    # -- loading and saving -------------------------------------------------

    @classmethod
    def open(cls, path: Path, book: BookRef | None = None) -> "ChangeSet":
        changeset = cls(path, book)
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            changeset.book = BookRef(**data["book"]) if data.get("book") else book
            changeset.changes = [Change.from_dict(d) for d in data.get("changes", [])]
        return changeset

    def save(self) -> None:
        """Write the whole set, atomically.

        A half-written change file would lose an editor's decisions, so the new
        text lands in a sibling file and is moved into place in one step.
        """
        payload = {
            "book": self.book.to_dict() if self.book else None,
            "changes": [c.to_dict() for c in self.changes],
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(self.path.suffix + f".{os.getpid()}.tmp")
        tmp.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp, self.path)

    # -- the set ------------------------------------------------------------

    def add(self, change: Change) -> Change:
        if any(c.id == change.id for c in self.changes):
            raise ChangeError(f"a change with id {change.id} is already recorded")
        self.changes.append(change)
        return change

    def get(self, change_id: str) -> Change:
        for change in self.changes:
            if change.id == change_id:
                return change
        raise ChangeError(f"no change with id {change_id}")

    def resolve(self, change_id: str, status: str) -> Change:
        """Decide a change, or put a decided one back among the proposals.

        `proposed` is how a decision is undone: the record goes back to where it
        started and carries no resolution time, because a resolution time on a
        change nothing has decided reads as a decision nobody made. Every status
        the model allows is reachable here, so a caller asking for one of them is
        never refused on the grounds that the store has no word for it.
        """
        if status not in STATUSES:
            raise ChangeError(f"a change is resolved to one of {STATUSES}, not {status!r}")
        change = self.get(change_id)
        change.status = status
        change.resolved = now() if change.resolved_status else None
        return change

    def for_page(self, page: int) -> list[Change]:
        return [c for c in self.changes if c.page == page]

    def accepted(self) -> list[Change]:
        return [c for c in self.changes if c.status == "accepted"]

    def counts(self) -> dict[str, int]:
        tally = {status: 0 for status in STATUSES}
        for change in self.changes:
            tally[change.status] += 1
        return tally

    def unresolved(self) -> list[Change]:
        return [c for c in self.changes if c.status == "proposed"]
