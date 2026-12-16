"""What each page of the book was asked, and what it was not.

A page that holds nothing to compute against and a page nothing looked at read the
same way in a findings file: neither appears in it, and an editor reads absence as
approval. So every page is named here. A page with no checkable claim is reported
as nothing-to-check with the reason it holds none, and a page that is in the book
but has neither a claim nor a declaration is reported as not-reached. That last
case is the point of the model: an omission by accident shows up as not-reached
instead of passing for a clean page.

`unchecked` is the other half. A page can hold claims that were checked and
content that was not, and the number of entries there is what the page left alone.
Every entry names one of the kinds in `KINDS` and says, for that page, what the
content is and why no computation reached it.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from enum import Enum

from .model import Claim


class Status(str, Enum):
    """What became of a page. There is no fourth answer, and no silence."""

    CHECKED = "checked"
    NOTHING_TO_CHECK = "nothing-to-check"
    NOT_REACHED = "not-reached"


# The kinds of content this engine cannot check, and why the kind is out of reach.
# A page's `unchecked` entries name one of these and add what is on that page.
# A claim whose only authority is an external specification is not one of these: it
# is reached and reported as unverifiable, which is the third verdict doing its job.
KINDS: dict[str, str] = {
    "contents": "a list of titles; nothing on the page asserts a value",
    "blank": "the page carries no text",
    "prose": "a statement about music with no number and no code behind it",
    "illustrative-code": "code whose result the page never states",
    "external-tool": "a command for a program this machine does not have",
}


@dataclass(frozen=True, slots=True)
class Page:
    """One page of the book: what it holds, and what was left alone on it."""

    number: int
    holds: str
    # (kind, what is on this page and why it was not checked)
    unchecked: tuple[tuple[str, str], ...] = ()


PAGES: tuple[Page, ...] = (
    Page(1, "Table of contents", (("contents", "the chapter and section list"),)),
    Page(2, "Table of contents, continued", (("contents", "the list continues from page 1"),)),
    Page(3, "Blank", (("blank", "the page is empty"),)),
    Page(
        4,
        "Preamble: Making Music with Perl",
        (("prose", "the description of what the book covers and who it is for"),),
    ),
    Page(
        5,
        "Real-time MIDI, and the book's structure",
        (
            (
                "prose",
                "an account of live MIDI messages and the book's outline; the bracketed "
                "numbers such as [1, 137, 144] are citation markers into a bibliography, "
                "not data",
            ),
        ),
    ),
    Page(
        6,
        "Sound, pitch, and the properties of a note",
        (("prose", "what sound is, and what a note is described by"),),
    ),
    Page(
        7,
        "Pitch table, interval table, scale code, timing",
        (
            (
                "prose",
                "the sentences introducing intervals and scales; their numbers are "
                "checked by the interval and scale claims on this page",
            ),
        ),
    ),
    Page(8, "The code that builds the duration table"),
    Page(
        9,
        "Managing complexity, and the program lifecycle",
        (("prose", "how to organise music code, and the Set Up, Sync, Write model"),),
    ),
    Page(10, "The test chord and the C major values", ()),
    Page(11, "Channels, patches, and the first MIDI file", ()),
    Page(
        12,
        "Rendering MIDI to audio",
        (
            (
                "external-tool",
                "the timidity, fluidsynth and ffmpeg commands; none of the three is "
                "installed here, and the book names no version to compare against",
            ),
            (
                "illustrative-code",
                "a MIDI::Opus snippet that prints a file's timing resolution; the page "
                "never states what it prints",
            ),
        ),
    ),
    Page(13, "Melodies and basslines", ()),
    Page(14, "Register range constraints", ()),
    Page(15, "Rhythm and percussion", ()),
    Page(16, "Swing", ()),
    Page(
        17,
        "Drummer durations and sizes",
        (
            (
                "illustrative-code",
                "MIDI::Drummer::Tiny durations and sizes; the pitches come from rand "
                "and the page states no value for either",
            ),
        ),
    ),
    Page(18, "Harmony and voice leading", ()),
    Page(19, "Voice-leading distance", ()),
    Page(20, "Expressiveness and humanization", ()),
    Page(
        21,
        "Pan sweep, and pitch bend for vibrato",
        (
            (
                "illustrative-code",
                "both loops compute a definite sequence, but the page asserts only that "
                "the pan moves back and forth across eight beats and that the bend "
                "oscillates about zero; it states no value to check, and checking the "
                "sequence the code emits would test the code against itself",
            ),
        ),
    ),
    Page(22, "Song structure, forms, and transitions", ()),
    Page(
        23,
        "Modulation, segues, automation, and synch",
        (("prose", "arrangement craft, with no code on the page"),),
    ),
    Page(
        24,
        "Synch wrappers, and assembling the arrangement",
        (
            (
                "illustrative-code",
                "the wrapper subroutines call bass_a, drums_a and their b part, which "
                "this page does not define and the book does not supply",
            ),
        ),
    ),
    Page(25, "Appendix A: glossary", ()),
    Page(26, "Glossary, continued", ()),
    Page(27, "Glossary, continued", ()),
    Page(
        28,
        "Glossary, continued",
        (("prose", "definitions only, with no number and no code"),),
    ),
)


@dataclass(frozen=True, slots=True)
class PageReport:
    """One page, with what the corpus holds against it."""

    page: Page
    claims: tuple[str, ...]
    status: Status

    @property
    def number(self) -> int:
        return self.page.number

    @property
    def checked(self) -> int:
        """Claims on the page that a verifier judged."""
        return len(self.claims)

    @property
    def left_alone(self) -> int:
        """Kinds of content on the page that no computation reached."""
        return len(self.page.unchecked)


def build(claims: tuple[Claim, ...] | list[Claim], pages: int) -> list[PageReport]:
    """One row per page of the book, in page order.

    `pages` is how many pages the book has, read from the PDF rather than from the
    declarations, so a page nobody declared is reported as not-reached instead of
    quietly missing.
    """
    declared = {page.number: page for page in PAGES}
    by_page: dict[int, list[str]] = {}
    for claim in claims:
        by_page.setdefault(claim.page, []).append(claim.id)

    rows: list[PageReport] = []
    for number in range(1, pages + 1):
        page = declared.get(number, Page(number, "not declared"))
        ids = tuple(by_page.get(number, ()))
        if ids:
            status = Status.CHECKED
        elif number in declared:
            status = Status.NOTHING_TO_CHECK
        else:
            status = Status.NOT_REACHED
        rows.append(PageReport(page=page, claims=ids, status=status))
    return rows


def skipped_kinds(rows: list[PageReport]) -> list[tuple[str, int, str]]:
    """Each kind of content left alone, how many pages it appears on, and why.

    Sorted by how many pages the kind costs, most first, so the largest hole in the
    book's coverage is the first line of the answer.
    """
    counts: Counter[str] = Counter()
    for row in rows:
        counts.update(kind for kind, _ in row.page.unchecked)
    return sorted(
        ((kind, count, KINDS[kind]) for kind, count in counts.items()),
        key=lambda item: (-item[1], item[0]),
    )


def render(rows: list[PageReport], pages: int) -> str:
    """The coverage record as text, for the editor to read without running anything."""
    checked = sum(1 for row in rows if row.status is Status.CHECKED)
    nothing = sum(1 for row in rows if row.status is Status.NOTHING_TO_CHECK)
    unreached = sum(1 for row in rows if row.status is Status.NOT_REACHED)
    claims = sum(row.checked for row in rows)
    alone = sum(row.left_alone for row in rows)
    kinds = len({kind for row in rows for kind, _ in row.page.unchecked})

    lines = [
        "# Coverage: what each page was asked",
        "",
        "Eight contradictions is a number that means nothing on its own. This is the",
        "denominator: every page of the book, whether it holds a claim that can be",
        "checked, how many were checked, and what was left alone. A page with nothing",
        "to compute against is named here as nothing-to-check rather than left out,",
        "because a page missing from a findings file and a page that holds no findings",
        "look identical to a reader.",
        "",
        f"The book has {pages} pages. {claims} claims were checked across {checked} of them.",
        f"{nothing} pages hold nothing to check. {unreached} pages were not reached at all.",
        f"{alone} items of content were left alone, in {kinds} kinds, listed below.",
        "",
        "## Page by page",
        "",
    ]
    for row in rows:
        head = f"**{row.number}** — {row.page.holds}"
        if row.status is Status.CHECKED:
            tail = f"{row.checked} checked"
        elif row.status is Status.NOTHING_TO_CHECK:
            tail = "nothing to check"
        else:
            tail = "NOT REACHED"
        lines.append(f"{head}. {tail}.")
        if row.claims:
            lines.append(f"    Claims: {', '.join(row.claims)}.")
        for kind, detail in row.page.unchecked:
            lines.append(f"    Left alone ({kind}): {detail}.")
        lines.append("")

    lines += [
        "## Kinds of claim left alone",
        "",
        "These are the kinds of content this engine cannot reach, with how many pages",
        "each kind costs and why it is out of reach.",
        "",
    ]
    for kind, count, why in skipped_kinds(rows):
        pages_with = [str(row.number) for row in rows if kind in {k for k, _ in row.page.unchecked}]
        lines.append(f"**{kind}** — {count} page(s): {', '.join(pages_with)}. {why}.")
        lines.append("")
    lines += [
        "## The third case",
        "",
        "A claim whose only authority is a specification this repo does not carry is a",
        "different case from the kinds above: it was reached, and it is reported as",
        "unverifiable rather than dropped. Those claims appear in `findings.json` as",
        "queries, so the editor can see them without this file counting them twice.",
        "",
        "## What this record does not say",
        "",
        "A checked claim is a claim a computation judged, and the verdicts are in",
        "`findings.json`. This file says nothing about whether a page's prose is good,",
        "and it is not a reading of the book: it is the count of what was read against",
        "what could be.",
        "",
    ]
    return "\n".join(lines)
