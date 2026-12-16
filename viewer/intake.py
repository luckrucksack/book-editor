"""Taking change records from another program.

The verification engine reads the book and computes: a chord spelled wrongly, an
interval that is not that many semitones, a code block whose real output
disagrees with the prose. Those findings have to reach the editor as ordinary
change records, with Accept and Reject on them, sitting beside every edit made
by hand.

The contract is deliberately narrow. A producer names the page and the words it
found, never the coordinates. Geometry is resolved from the PDF here, by the
same code that anchors an edit made by hand, so there is one source of truth for
where a record points. A record whose span is not on the page is refused at the
door, with the page and the words that were read, and never reaches the store.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from .anchor import locate, locate_page
from .errors import AnchoringError
from .model import CATEGORIES, KINDS, Change, ChangeError, new_id

# A producer must supply these for every record.
REQUIRED = ("page", "kind", "category", "reason")

# A producer may supply these, and they are used: `occurrence` picks which
# instance of a repeated span, `side` says which side an insertion goes on, and
# `producer` names the program so a record can be traced back to its finding.
OPTIONAL = ("original", "replacement", "occurrence", "side", "producer", "evidence")

# A producer must NOT supply geometry. If it does, these are ignored and the
# anchor is resolved from the PDF instead; the field is named in the result so
# the producer learns the contract rather than quietly relying on it.
GEOMETRY = ("anchor", "rect", "boxes", "page_level", "before", "after")

# Fields the store owns. A producer that sends one is told it was ignored,
# because an externally chosen id or status would collide with the editor's.
OWNED_BY_STORE = ("id", "status", "created", "resolved")

SUBMISSION_VERSION = 1


@dataclass
class Refusal:
    """A record that was not taken, and the reason, in the producer's words."""

    index: int
    page: object
    why: str

    def line(self) -> str:
        return f"record {self.index} (page {self.page}): {self.why}"


@dataclass
class Intake:
    """What happened to a submission: what was taken, and what was not."""

    added: list[Change] = field(default_factory=list)
    refused: list[Refusal] = field(default_factory=list)
    duplicates: list[int] = field(default_factory=list)
    ignored: list[str] = field(default_factory=list)
    producer: str = ""

    @property
    def ok(self) -> bool:
        return not self.refused

    def summary(self, dry_run: bool = False) -> str:
        """What happened, in one line.

        A dry run counts what would land rather than what was taken. `10 taken`
        over a list of ten records is a receipt for work that has not happened,
        and nothing in that line lets the producer reading it tell.
        """
        count = f"{len(self.added)} would land" if dry_run else f"{len(self.added)} taken"
        parts = [count]
        if self.duplicates:
            parts.append(f"{len(self.duplicates)} already recorded")
        parts.append(f"{len(self.refused)} refused")
        return ", ".join(parts)


def read_submission(path: Path) -> tuple[dict, list[dict]]:
    """Read a submission file and return its envelope and its records.

    A file is a JSON object with a `producer` and a `records` array. It may
    carry a `book` block naming the file the findings were computed against;
    if it does and the digest disagrees with the book being edited, the whole
    submission is refused, because every span in it was found somewhere else.
    """
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ChangeError(f"{path} is not readable JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise ChangeError(f"{path} must hold a JSON object, not a {type(data).__name__}")
    if not data.get("producer"):
        raise ChangeError(f"{path} must name its producer, so a finding can be traced back")
    records = data.get("records")
    if records is None:
        records = data.get("changes")
    if not isinstance(records, list):
        raise ChangeError(f"{path} must hold a 'records' list")
    return data, records


def check_book(envelope: dict, surface) -> None:
    """Refuse the whole submission if it was computed against a different book."""
    stated = envelope.get("book")
    if not stated:
        return
    if stated.get("sha256") and stated["sha256"] != surface.book.digest:
        raise ChangeError(
            "this submission was computed against a different book, so every span in it "
            "was found somewhere else and none of it can be trusted here.\n"
            f"  it names: {stated['sha256']}\n"
            f"  this is : {surface.book.digest}"
        )
    if stated.get("pages") and int(stated["pages"]) != surface.book.pages:
        raise ChangeError(
            f"this submission expects {stated['pages']} pages; this book has "
            f"{surface.book.pages}"
        )


def anchor_for(surface, record: dict):
    """Resolve a record's span against the real page.

    A query with no span is about the page itself, and gets the page-level
    anchor. Everything else must name words that are on the page; `locate`
    raises `AnchoringError` naming the page and the word count it read if they
    are not, and that refusal is what stops an unanchored record existing.
    """
    number = record["page"]
    if record["kind"] == "query" and not record.get("original"):
        return locate_page(surface.book.doc[number - 1], number)
    return locate(
        surface.book.doc[number - 1],
        number,
        record["original"],
        int(record.get("occurrence", 1)),
        kind=record["kind"],
        side=record.get("side"),
    )


def take(records: list[dict], surface) -> Intake:
    """Anchor each record and add the ones that hold. Refuse the rest, loudly."""
    result = Intake()
    seen = {
        (c.page, c.kind, c.original, c.anchor.occurrence): c
        for c in surface.changes.changes
    }

    for index, record in enumerate(records, start=1):
        if not isinstance(record, dict):
            result.refused.append(
                Refusal(index, "?", f"a record must be an object, not a {type(record).__name__}")
            )
            continue
        page = record.get("page", "?")

        missing = [name for name in REQUIRED if not record.get(name)]
        if missing:
            result.refused.append(
                Refusal(index, page, f"missing required field(s): {', '.join(missing)}")
            )
            continue
        if record["kind"] not in KINDS:
            result.refused.append(
                Refusal(index, page, f"kind {record['kind']!r} is not one of {list(KINDS)}")
            )
            continue
        if record["category"] not in CATEGORIES:
            result.refused.append(
                Refusal(
                    index, page,
                    f"category {record['category']!r} is not one of {list(CATEGORIES)}",
                )
            )
            continue
        if not isinstance(page, int) or not 1 <= page <= surface.book.pages:
            result.refused.append(
                Refusal(index, page, f"page must be a number from 1 to {surface.book.pages}")
            )
            continue

        for name in GEOMETRY + OWNED_BY_STORE:
            if name in record and name not in result.ignored:
                result.ignored.append(name)

        original = record.get("original", "")
        key = (page, record["kind"], original, int(record.get("occurrence", 1)))
        if key in seen:
            result.duplicates.append(index)
            continue

        try:
            anchor = anchor_for(surface, record)
        except AnchoringError as exc:
            result.refused.append(Refusal(index, page, str(exc)))
            continue

        try:
            change = Change(
                id=new_id(),
                page=page,
                kind=record["kind"],
                category=record["category"],
                original=original,
                replacement=record.get("replacement", ""),
                reason=record["reason"],
                anchor=anchor,
            )
        except ChangeError as exc:
            result.refused.append(Refusal(index, page, str(exc)))
            continue

        surface.changes.add(change)
        seen[key] = change
        result.added.append(change)

    return result


def submit(path: Path, surface) -> Intake:
    """Read a submission file, check its book, and take the records that hold."""
    envelope, records = read_submission(path)
    check_book(envelope, surface)
    result = take(records, surface)
    result.producer = str(envelope.get("producer", ""))
    return result
