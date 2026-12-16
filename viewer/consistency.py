"""The style sheet: the decisions, kept, and checked against the rest of the book.

Copyediting has two artifacts. The first is the edits. The second is the style
sheet, a per-book record of how each recurring term is treated — which spelling,
which capitalisation, one word or two. Professional tools (PerfectIt, Editor's
Toolkit) exist mostly to maintain it and to hunt for places where the book
disagrees with it.

An entry is only useful if it names both the treatment chosen and the form
rejected, because that is what a later search looks for. An entry that records
only the preferred spelling cannot be checked against anything.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path

STYLESHEET_FILE = "stylesheet.json"

# Perl's sigils. A match right after one of these is a variable name, not the
# word the style sheet rules on.
SIGILS = "$@%&"


def today() -> str:
    return datetime.now(timezone.utc).date().isoformat()


@dataclass
class StyleEntry:
    """One decision: this term is written this way, not that way, because.

    This is the record of a decision, not the rule itself. The style guide owns
    how prose is written; this sheet owns what was decided for this book and the
    reasoning behind it, so a later reader sees why and not only what. A ruling
    with no reason cannot be revisited when the guide changes.
    """

    term: str
    treatment: str
    rejected: str
    reason: str = ""
    evidence: str = ""
    source: str = ""
    change_id: str | None = None
    date: str = field(default_factory=today)

    def __post_init__(self) -> None:
        if not self.term.strip():
            raise ValueError("a style entry needs a term")
        if not self.treatment.strip():
            raise ValueError(f"style entry {self.term!r} does not say which treatment was chosen")
        if not self.rejected.strip():
            raise ValueError(
                f"style entry {self.term!r} does not name the form rejected, so nothing "
                "can be checked against it later"
            )
        if self.rejected.strip() == self.treatment.strip():
            raise ValueError(
                f"style entry {self.term!r} rejects exactly what it chooses; there is "
                "nothing to look for"
            )
        if not self.reason.strip():
            raise ValueError(
                f"style entry {self.term!r} does not say why the decision was made. The "
                "style guide refers back to this record, so the reason is part of it"
            )


@dataclass
class Finding:
    """A place where the book disagrees with its own style sheet.

    `identifier` marks a match that is part of a Perl variable rather than
    prose. A sheet entry for "midi" is a decision about how the word is
    written, and `$midi` is not the word — reporting the two as the same thing
    would teach the editor to ignore the list.
    """

    page: int
    term: str
    rejected: str
    treatment: str
    excerpt: str
    identifier: bool = False

    def to_dict(self) -> dict:
        return asdict(self)


class StyleSheet:
    """The entries, and the file they live in."""

    def __init__(self, path: Path):
        self.path = path
        self.entries: list[StyleEntry] = []

    @classmethod
    def open(cls, path: Path) -> "StyleSheet":
        sheet = cls(path)
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            sheet.entries = [StyleEntry(**e) for e in data.get("entries", [])]
        return sheet

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(self.path.suffix + f".{os.getpid()}.tmp")
        tmp.write_text(
            json.dumps({"entries": [asdict(e) for e in self.entries]}, indent=2) + "\n",
            encoding="utf-8",
        )
        os.replace(tmp, self.path)

    def add(self, entry: StyleEntry) -> StyleEntry:
        self.entries.append(entry)
        return entry

    def drop_for_change(self, change_id: str) -> list[StyleEntry]:
        """Remove the entries a change filed, once it is no longer accepted.

        An entry names the change it came from, so when the decision behind it is
        undone the entry goes with it. Leaving it would leave the sheet asserting a
        ruling the store no longer holds, which is the one thing a sheet kept for
        later reference must not do.
        """
        dropped = [entry for entry in self.entries if entry.change_id == change_id]
        if dropped:
            self.entries = [entry for entry in self.entries if entry.change_id != change_id]
        return dropped

    def for_term(self, term: str) -> StyleEntry | None:
        wanted = term.strip().lower()
        for entry in self.entries:
            if entry.term.strip().lower() == wanted:
                return entry
        return None

    def check(self, page_texts: dict[int, str]) -> list[Finding]:
        """Look for the rejected form of every entry, across every page.

        The search is case-sensitive and deliberate. A decision about
        capitalisation — "BPM, not bpm" — is exactly the kind of entry a style
        sheet holds, and a case-insensitive hunt would report every correct
        instance of it as a disagreement.

        A match that carries a Perl sigil is reported, but marked as an
        identifier, because the sheet rules on prose and `$midi` is a variable.
        Nothing is dropped: the editor sees it and can tell which it is.
        """
        findings: list[Finding] = []
        for entry in self.entries:
            pattern = re.compile(r"(?<!\w)" + re.escape(entry.rejected) + r"(?!\w)")
            for number in sorted(page_texts):
                text = page_texts[number]
                for match in pattern.finditer(text):
                    start = max(0, match.start() - 40)
                    end = min(len(text), match.end() + 40)
                    excerpt = " ".join(text[start:end].split())
                    before = text[match.start() - 1] if match.start() else ""
                    findings.append(
                        Finding(
                            page=number,
                            term=entry.term,
                            rejected=entry.rejected,
                            treatment=entry.treatment,
                            excerpt=excerpt,
                            identifier=before in SIGILS,
                        )
                    )
        return findings


# Which change categories produce a style decision worth keeping. A one-off
# typo is not a house rule; a term the book uses repeatedly is.
STYLE_CATEGORIES = ("consistency", "style")


def from_accepted(changeset, sheet: StyleSheet) -> list[StyleEntry]:
    """File every accepted consistency or style change as a style entry.

    Spelling changes are deliberately left out: correcting "recieve" once does
    not make a rule, and a style sheet full of one-off typos is noise an editor
    has to read past.
    """
    added: list[StyleEntry] = []
    for change in changeset.accepted():
        if change.category not in STYLE_CATEGORIES:
            continue
        if not change.original.strip() or not change.replacement.strip():
            continue
        if sheet.for_term(change.original):
            continue
        entry = StyleEntry(
            term=change.original,
            treatment=change.replacement,
            rejected=change.original,
            reason=change.reason,
            evidence=f"page {change.page}: {change.original!r} appears as {change.replacement!r}",
            source=f"change {change.id} on page {change.page}",
            change_id=change.id,
        )
        sheet.add(entry)
        added.append(entry)
    return added
