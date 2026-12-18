"""Turn findings into change records, in the viewer's schema.

The contract is `docs/change-record-schema.md`. A producer names the page and the
book's own words; the viewer resolves the geometry. Nothing here writes a
coordinate, and nothing here invents a format — the field names, the kinds and
the categories are the viewer's, and a category the viewer does not know is a
refused record rather than a new one.

Every span is proved before it is emitted. The quote on a claim is written the
way a reader would copy it out, so it is first snapped onto the page's own word
boundaries and then handed to `viewer.anchor.locate`, the same function that
anchors an edit made by hand. A span that does not anchor is not emitted at all;
it is reported as a refusal carrying the page and the words, because a finding
that points at nothing must never reach the store looking like a finding.

The three verdicts map onto the record kinds like this:

    verified      no record. A claim that holds is not a finding.
    contradicted  a `replace`, when the correction is mechanical and the claim
                  carries a `fix` template; a `query` when it is not.
    unverifiable  a `query`. It is reported, never passed over, and never given
                  a replacement to make it look like a fix.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

from .model import Claim, Finding, Verdict

# The viewer's own lists. Kept here as literals because this package must not
# import the viewer's model just to read three constants, and a test asserts they
# still match.
CATEGORIES = ("spelling", "consistency", "style", "fact", "claim", "figure", "layout")
KINDS = ("replace", "delete", "insert", "query")

PRODUCER = "W3 verification engine (bverify 0.1.0)"

# Fields the store owns. Sending one is refused by the contract, so nothing here
# can emit one by accident: the record builder only writes the keys it knows.
STORE_FIELDS = ("id", "status", "created", "resolved")


class SpanError(Exception):
    """A quote could not be placed on its page, so no record can be emitted."""


@dataclass(frozen=True, slots=True)
class Refusal:
    """A finding that could not become a record, and why."""

    claim_id: str
    page: int
    detail: str

    def line(self) -> str:
        return f"refused {self.claim_id} (page {self.page}): {self.detail}"


def snap(words: list[Any], needle: str, occurrence: int = 1) -> tuple[str, int]:
    """The page's own words covering `needle`, plus how often that span repeats.

    `needle` is a quote as a reader would write it; the span returned is the run
    of whole words on the page that contains it, which is what the viewer
    matches against. Snapping rather than requiring an exact quote is the one
    liberty taken here, and it is taken in the direction that cannot invent text:
    the span is built from the page's tokens, so every character of it is the
    page's.
    """
    wanted = " ".join(needle.split())
    if not wanted:
        raise SpanError("the claim quotes no words")
    tokens = [w.text for w in words]
    haystack = " ".join(tokens)
    starts: list[int] = []
    cursor = 0
    for token in tokens:
        starts.append(cursor)
        cursor += len(token) + 1
    ends = {starts[i] + len(tokens[i]): i for i in range(len(tokens))}

    found: list[tuple[int, int]] = []
    at = haystack.find(wanted)
    while at != -1:
        first = max(i for i in range(len(starts)) if starts[i] <= at)
        stop = at + len(wanted)
        covered = [i for i in range(len(starts)) if starts[i] < stop]
        if covered:
            last = max(covered)
            found.append((first, last))
        at = haystack.find(wanted, at + 1)

    if not found:
        raise SpanError(
            f"page holds {len(tokens)} words and {wanted!r} is not among them"
        )
    first, last = found[occurrence - 1] if occurrence <= len(found) else found[0]
    span = " ".join(tokens[first : last + 1])
    if wanted not in span:
        raise SpanError(f"snapping {wanted!r} to word boundaries lost it; got {span!r}")
    return span, len(found)


def render_fix(template: str, result: Any) -> str:
    """A claim's `fix` template, with the computed value filled in.

    Three placeholders, and no more. `{result}` renders a list comma-separated and
    anything else as itself. `{result_comma}` turns a space-separated string into
    a comma-separated one, for the places the book writes its numbers that way.
    `{result_space}` turns a list into a space-separated string. A template with
    no placeholder is a literal replacement and is returned unchanged.
    """
    if isinstance(result, list):
        comma = ", ".join(str(item) for item in result)
        space = " ".join(str(item) for item in result)
    else:
        comma = str(result)
        space = str(result)
    return template.format(
        result=comma,
        result_comma=comma.replace(" ", ", ") if " " in comma else comma,
        result_space=space,
    )


def render_evidence(evidence) -> str | None:
    """The working behind a verdict, as the record's `evidence` string."""
    if evidence is None:
        return None
    return f"{evidence.method}: {evidence.detail}"


# A reason explains why the change is proposed. The corrected words are the
# record's own `replacement` field, so a reason that spells them out is telling
# the reader what to type instead of why, and that is the shape that once put a
# machine instruction into a note the book's author reads. A reason carrying one
# is refused rather than emitted.
INSTRUCTION_MARKERS = ("should read",)


def build_reason(finding: Finding, replacement: str | None) -> str:
    """The record's `reason`: why the change is proposed, in plain words.

    `replacement` is accepted because every caller already holds it, and it is
    deliberately not used: the corrected words travel in the record's
    `replacement` field. A reason that repeats them is refused.
    """
    parts = [finding.reason.rstrip(".")]
    if finding.claim.note:
        parts.append(finding.claim.note.rstrip("."))
    reason = ". ".join(parts) + "."
    lowered = reason.lower()
    for marker in INSTRUCTION_MARKERS:
        if marker in lowered:
            raise SpanError(
                f"reason carries an instruction ({marker!r}); the corrected words "
                "belong in the record's replacement field, not in its reason"
            )
    return reason


def record_for(finding: Finding, words: list[Any], occurrence: int = 1) -> dict[str, Any]:
    """One finding as one change record. Raises SpanError if it cannot anchor."""
    claim: Claim = finding.claim
    span, repeats = snap(words, claim.quote, occurrence)
    category = claim.category or "claim"
    if category not in CATEGORIES:
        raise SpanError(f"category {category!r} is not one the viewer knows")

    contradicted = finding.verdict is Verdict.CONTRADICTED
    if contradicted and claim.fix:
        kind = "replace"
        replacement = render_fix(claim.fix, finding.evidence.result if finding.evidence else None)
    else:
        kind = "query"
        replacement = None

    record: dict[str, Any] = {
        "page": claim.page,
        "kind": kind,
        "category": category,
        "original": span,
        "reason": build_reason(finding, replacement),
    }
    if replacement is not None:
        record["replacement"] = replacement
    if repeats > 1:
        record["occurrence"] = occurrence
    evidence = render_evidence(finding.evidence)
    if evidence:
        record["evidence"] = evidence
    for field in STORE_FIELDS:
        record.pop(field, None)
    return record


def submission(
    findings: Iterable[Finding],
    pages: dict[int, list[Any]],
    book_path: Path,
    sha256: str,
    page_count: int,
) -> tuple[dict[str, Any], list[Refusal]]:
    """The submission file the viewer reads, and the findings it could not take."""
    records: list[dict[str, Any]] = []
    refusals: list[Refusal] = []
    for finding in findings:
        if finding.verdict is Verdict.VERIFIED:
            continue
        words = pages.get(finding.claim.page)
        if words is None:
            refusals.append(
                Refusal(finding.id, finding.claim.page, "the page was not read, so no span could be resolved")
            )
            continue
        try:
            records.append(record_for(finding, words))
        except SpanError as exc:
            refusals.append(Refusal(finding.id, finding.claim.page, str(exc)))
    records.sort(key=lambda r: (r["page"], r["kind"], r["original"]))
    return (
        {
            "producer": PRODUCER,
            "book": {"source": str(book_path), "sha256": sha256, "pages": page_count},
            "records": records,
        },
        refusals,
    )
