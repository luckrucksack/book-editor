"""Seed the review surface with the first change records.

These are not test data. Each one is a finding from reading the book: the blank
page, the orphaned code fragment, the leftover Markdown marker in the table of
contents, the doubled space where bold markup was stripped, and the one place
the book writes MIDI in lower case. Run once against the real store.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from viewer.anchor import locate, locate_page  # noqa: E402
from viewer.cli import Surface  # noqa: E402
from viewer.consistency import from_accepted  # noqa: E402
from viewer.model import Change, new_id  # noqa: E402

SOURCE = (
    "/Users/chriscoon/Library/Mobile Documents/com~apple~CloudDocs/"
    "01 Musical Creativity with Perl.pdf"
)

RECORDS = [
    dict(
        page=2,
        kind="replace",
        category="style",
        original="(Advanced)**",
        replacement="(Advanced)",
        reason=(
            "the source's Markdown bold markers were not stripped here, so the table "
            "of contents prints two asterisks after the parenthetical. The other three "
            "part titles carry no asterisks"
        ),
    ),
    dict(
        page=3,
        kind="query",
        category="layout",
        original="",
        reason=(
            "this page holds no text at all: no heading, no prose, no code, no page "
            "number, and no shading band. If it is deliberate front matter (a blank "
            "verso or a part divider) it needs no change. If it is not deliberate, a "
            "page is missing from the PDF. Confirm which"
        ),
    ),
    dict(
        page=7,
        kind="replace",
        category="consistency",
        original="midi",
        replacement="MIDI",
        occurrence=1,
        reason=(
            "the book writes MIDI in capitals 112 times and in lower case 4 times; "
            "this is a code comment, so it is text and not a Perl identifier"
        ),
    ),
    dict(
        page=11,
        kind="query",
        category="fact",
        original="machines 2, 159.",
        reason=(
            "stray numerals sit in the running text of this chapter — 'to and from "
            "machines 2, 159.', 'categories 159:', 'chunk blocks 159:', 'delta times "
            "159.' They read as reference markers left behind by the drafting tool "
            "rather than as part of the sentence. Confirm they should be removed, and "
            "whether other chapters carry the same"
        ),
    ),
    dict(
        page=18,
        kind="replace",
        category="style",
        original="core,  harmony  is",
        replacement="core, harmony is",
        reason=(
            "doubled spaces were left behind where the source's bold markup was "
            "stripped; they print as a visible gap either side of the word"
        ),
    ),
    dict(
        page=19,
        kind="query",
        category="layout",
        original='print "Distance to root',
        occurrence=1,
        reason=(
            "the code block that begins on page 18 ends there at 'my $f_maj_inv = "
            "[60, 65, 69]; # C F A' and these two print statements are stranded alone "
            "at the top of page 19, with the rest of the page empty. Either the block "
            "should not break here, or text that belonged on this page is missing. "
            "Confirm which"
        ),
    ),
]


def main() -> int:
    surface = Surface(SOURCE, None)
    print(f"store: {surface.store.root}")
    print(f"book:  {surface.book.pages} pages, {surface.book.digest[:12]}")

    known = {(c.page, c.kind, c.original, c.occurrence) for c in surface.changes.changes}
    for record in RECORDS:
        key = (record["page"], record["kind"], record.get("original", ""),
               record.get("occurrence", 1))
        if key in known:
            print(f"  already recorded: page {record['page']} {record['kind']}")
            continue

        page = surface.book.doc[record["page"] - 1]
        if record["kind"] == "query" and not record["original"]:
            anchor = locate_page(page, record["page"])
        else:
            anchor = locate(
                page,
                record["page"],
                record["original"],
                record.get("occurrence", 1),
                kind=record["kind"],
            )
        change = Change(
            id=new_id(),
            page=record["page"],
            kind=record["kind"],
            category=record["category"],
            original=record["original"],
            replacement=record.get("replacement", ""),
            reason=record["reason"],
            anchor=anchor,
        )
        surface.changes.add(change)
        where = "page-level" if anchor.page_level else (
            f"x {anchor.rect[0]:.0f}..{anchor.rect[2]:.0f}pt, y {anchor.rect[1]:.0f}..{anchor.rect[3]:.0f}pt"
        )
        print(f"  + {change.id}  p{change.page:<3} {change.kind:<8} {change.category:<12} {where}")

    surface.changes.save()

    # The MIDI decision is a house rule, so it is accepted and filed.
    rule = next(
        (c for c in surface.changes.changes
         if c.page == 7 and c.category == "consistency" and c.original == "midi"),
        None,
    )
    if rule and rule.status == "proposed":
        surface.changes.resolve(rule.id, "accepted")
        surface.changes.save()
        added = from_accepted(surface.changes, surface.sheet)
        if added:
            surface.sheet.save()
            for entry in added:
                print(f"  style sheet: {entry.term!r} is written {entry.treatment!r}, "
                      f"not {entry.rejected!r}")

    counts = surface.changes.counts()
    print(f"\n{len(surface.changes.changes)} change(s): {counts}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
