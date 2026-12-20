"""The report a person reads, as distinct from the file the viewer reads.

Two audiences, two artifacts, one run. `book/verify/findings.json` is the
submission the viewer takes; this is the account of what was checked and what
came back, including the claims that could not be settled and the ones whose
records could not be anchored. A finding that reached neither the store nor this
report would be the silent failure the whole package is built to avoid.
"""

from __future__ import annotations

from typing import Iterable

from .model import Finding, Verdict

HEADINGS = {
    Verdict.CONTRADICTED: "Contradicted by computation",
    Verdict.UNVERIFIABLE: "Not settled by computation",
}


def _finding_block(finding: Finding) -> list[str]:
    claim = finding.claim
    lines = [
        f"### {claim.id} — page {claim.page}",
        "",
        f"{finding.reason}",
        "",
    ]
    if claim.quote:
        lines += [f"The book's words: `{claim.quote}`", ""]
    if finding.evidence is not None:
        lines += [f"Evidence ({finding.evidence.method}): {finding.evidence.detail}", ""]
    if claim.note:
        lines += [f"Note: {claim.note}", ""]
    return lines


def render(
    findings: Iterable[Finding],
    refusals,
    figure_report,
    style_report,
    book,
    counts: dict[str, int],
) -> str:
    findings = list(findings)
    total = len(findings)
    lines = [
        "# Verification report",
        "",
        f"Source: `{book.path}`",
        f"sha256: `{book.sha256}`",
        f"Pages: {len(book.pages)}",
        "",
        f"{total} claims were checked: {counts['verified']} hold, "
        f"{counts['contradicted']} are contradicted by computation, and "
        f"{counts['unverifiable']} could not be settled here.",
        "",
        "A claim that holds produces no change record and no entry below. The two "
        "sections that follow are the findings, and every one of them becomes a "
        "record in `findings.json` — the contradicted ones as replacements or "
        "queries, the unsettled ones as queries, none of them dropped.",
        "",
    ]

    for verdict in (Verdict.CONTRADICTED, Verdict.UNVERIFIABLE):
        group = [f for f in findings if f.verdict is verdict]
        if not group:
            continue
        lines += [f"## {HEADINGS[verdict]}", ""]
        if verdict is Verdict.UNVERIFIABLE:
            lines += [
                "These are reported rather than passed. Nothing here says the book is "
                "wrong; it says this program could not settle the question, and why.",
                "",
            ]
        for finding in group:
            lines += _finding_block(finding)

    lines += ["## Records that could not be anchored", ""]
    if refusals:
        lines += [
            "Each of these is a finding that could not be placed on its page, so no "
            "record was written for it. The viewer refuses such a record anyway; this "
            "list exists so the finding is visible rather than silently absent.",
            "",
        ]
        lines += [f"- {refusal.line()}" for refusal in refusals]
    else:
        lines += ["None. Every finding's words were found on the page it names.", ""]

    lines += [
        "",
        "## Figures",
        "",
        figure_report.summary(),
        "",
    ]
    if figure_report.figures:
        lines += [
            "This is a change from the manuscript this guard was written against, and "
            "each item below needs a reader rather than a check:",
            "",
        ]
        lines += [f"- p{f.page} {f.kind}: {f.detail}" for f in figure_report.figures]
    else:
        lines += [
            "Every drawing object is a filled rectangle, which is code-block shading "
            "or a page background, and there are no embedded images. A chart would "
            "show up here and fail the guard rather than being skipped.",
            "",
        ]

    lines += [
        "## Prose",
        "",
        f"{style_report.words} words of prose were scanned. The shapes below come from "
        "lists of ours, and a line where one of them appears is a candidate for a "
        "reader rather than a finding about the book, so the counts are here to show "
        "scale: how often each shape turns up per thousand words. Every line that "
        "matched is listed underneath, with the words that tripped it.",
        "",
    ]
    if style_report.counts:
        lines += [
            f"- {shape}: {n} ({style_report.rate(shape)} per 1,000 words)"
            for shape, n, _ in style_report.by_shape()
        ]
    else:
        lines += ["- none of the shapes on our lists appears in the prose"]
    shape = style_report.shape
    lines += [
        "",
        f"Sentences: {shape.sentences}, mean {shape.mean_words} words, shortest "
        f"{shape.shortest}, longest {shape.longest}, standard deviation {shape.stdev}, "
        f"{shape.short_share:.1%} of them five words or fewer.",
        "",
    ]
    if style_report.candidates:
        lines += ["### Candidate lines", ""]
        lines += [
            f"- p{c.page} [{c.shape}] matched {c.matched!r}: {c.line}"
            for c in style_report.candidates
        ]
        lines += [""]

    return "\n".join(lines) + "\n"
