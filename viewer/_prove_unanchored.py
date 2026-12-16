"""Prove the load-bearing failure: a change that points at nothing must be loud.

An edit record that looks fine in the list and points at no words on the page
is the failure that makes the whole view lie — the overlay draws a box around
nothing, and the draft either applies the edit somewhere else or drops it in
silence. Two places have to catch it, and this exercises both against the real
book:

  1. when the change is made, anchoring refuses a span that is not on the page
  2. at export, an accepted change whose span has gone is named as missed, the
     draft refuses to call itself final, and writing a final draft refuses too

Reads the book. Writes nothing anywhere.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pymupdf  # noqa: E402

from viewer.anchor import locate, page_words  # noqa: E402
from viewer.errors import ExportError  # noqa: E402
from viewer.export import build, write  # noqa: E402
from viewer.model import BookRef, Change, ChangeSet, new_id  # noqa: E402
from viewer.pages import Book, sha256 as pages_sha256  # noqa: E402

SOURCE = (
    "/Users/chriscoon/Library/Mobile Documents/com~apple~CloudDocs/"
    "01 Musical Creativity with Perl.pdf"
)
PAGE = 5


def rule(title: str) -> None:
    print(f"\n{'=' * 70}\n{title}\n{'=' * 70}")


class NoWrite:
    """A store that fails if anything tries to write. Nothing should."""

    def write_text(self, *args, **kwargs):
        raise AssertionError("something tried to write while proving a refusal")


def main() -> int:
    book = Book(Path(SOURCE), store=None)
    doc = pymupdf.open(SOURCE)
    sheet = doc[PAGE - 1]
    texts = {n: book.text(n) for n in range(1, book.pages + 1)}
    print(f"book: {book.pages} pages; page {PAGE} starts: "
          f"{' '.join(w.text for w in page_words(sheet)[:10])!r}")

    failures = []

    # ------------------------------------------------------------------ 1
    rule("1 · anchoring an edit to words that are not on the page")
    for bogus in ("the quick brown fox", "quantum entanglement", "graph theory"):
        try:
            locate(sheet, PAGE, bogus, kind="replace")
        except Exception as exc:
            print(f"  REFUSED  {bogus!r}")
            print(f"           {type(exc).__name__}: {exc}")
        else:
            failures.append(f"anchoring ACCEPTED {bogus!r}; the guard did not fire")

    words = page_words(sheet)
    print(f"\n  sanity: page {PAGE} has {len(words)} word tokens, the same count "
          f"pymupdf reports ({len(sheet.get_text('words'))}); "
          f"'audio' appears {sum(1 for w in words if w.text.lower() == 'audio')} times")

    # ------------------------------------------------------------------ 2
    rule("2 · an accepted record whose span is not on the page, at export")
    good = Change(
        id=new_id(), page=PAGE, kind="replace", category="spelling",
        original="audio", replacement="AUDIO", reason="a real edit, to prove the good path applies",
        anchor=locate(sheet, PAGE, "audio", kind="replace"),
    )
    ghost = Change(
        id=new_id(), page=PAGE, kind="replace", category="spelling",
        original="a phrase that is not on this page", replacement="x",
        reason="injected: this span does not exist on the page",
        anchor=locate(sheet, PAGE, "audio", kind="replace"),
    )
    for change in (good, ghost):
        change.status = "accepted"

    # A ChangeSet built in memory. Nothing here is written to the review store.
    changeset = ChangeSet(
        Path("/dev/null"), BookRef(SOURCE, pages_sha256(SOURCE), book.pages)
    )
    changeset.changes = [good, ghost]
    draft = build(changeset, texts)

    print(f"  applied : {[c.id for c in draft.applied]}")
    print(f"  missed  : {[(c.id, c.original) for c in draft.missed]}")
    print(f"  skipped : {[c.id for c in draft.skipped]}  (declined only)")
    print(f"  final   : {draft.final}")
    print(f"  banner  : {draft.banner}")

    if ghost.id not in [c.id for c in draft.missed]:
        failures.append("the unanchored accepted record was not named as missed")
    if ghost.id in [c.id for c in draft.skipped]:
        failures.append("the missed record is lumped in with the declined ones")
    if good.id not in [c.id for c in draft.applied]:
        failures.append("the good change did not apply")
    if draft.final:
        failures.append("a draft with a missed change called itself final")
    if "could not be applied" not in draft.banner:
        failures.append("the banner does not mention the change that could not be applied")

    # ------------------------------------------------------------------ 3
    rule("3 · the changelog names it, in its own section")
    log = draft.changelog()
    for line in log.splitlines():
        if line.startswith("##") or ghost.original in line:
            print(f"  {line}")
    if "## Accepted, but not applied" not in log:
        failures.append("the changelog has no section for accepted-but-unapplied changes")

    # ------------------------------------------------------------------ 4
    rule("4 · writing a final draft refuses, and says why")
    try:
        write(draft, NoWrite(), require_final=True)
    except ExportError as exc:
        print(f"  REFUSED  {exc}")
    except AssertionError as exc:
        failures.append(f"the refusal happened after writing began: {exc}")
    else:
        failures.append("writing a final draft with a missed change was allowed")

    book.close()

    rule("verdict")
    if failures:
        for failure in failures:
            print(f"  FAIL  {failure}")
        return 1
    print("  every guard held: nothing unanchored was accepted, dropped, or called final.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
