"""Turning resolved changes into a draft.

The draft is built from the PDF's own text, page by page, so a page in the
draft is the page in the book with the accepted changes applied and nothing
else moved. Accepted changes are applied; rejected and proposed ones are left
alone. A draft is only called final when nothing is still proposed, and that
word is refused rather than assumed.
"""

from __future__ import annotations

import html as html_module
import re
from dataclasses import dataclass, field

from .errors import ExportError
from .model import Change, ChangeSet


@dataclass
class Draft:
    """A built draft, before or after it is written out."""

    pages: dict[int, str]
    counts: dict[str, int]
    unresolved: list[Change]
    applied: list[Change]
    skipped: list[Change]
    missed: list[Change]
    final: bool
    source_pages: int
    title: str = "Draft"
    queries: list[Change] = field(default_factory=list)

    @property
    def banner(self) -> str:
        if self.final:
            return (
                f"Final draft — every change resolved: "
                f"{self.counts['accepted']} accepted, {self.counts['rejected']} rejected."
            )
        parts = [f"{len(self.unresolved)} change(s) still proposed"]
        if self.missed:
            parts.append(f"{len(self.missed)} accepted change(s) could not be applied")
        return (
            "NOT FINAL — " + "; ".join(parts) + ". "
            f"{self.counts['accepted']} accepted, {self.counts['rejected']} rejected so far."
        )

    def markdown(self) -> str:
        lines = [f"# {self.title}", "", f"_{self.banner}_", ""]
        for number in sorted(self.pages):
            lines.append(f"<!-- page {number} -->")
            lines.append("")
            lines.append(self.pages[number].rstrip())
            lines.append("")
        return "\n".join(lines)

    def changelog(self) -> str:
        """The editor's report: what was changed, and what was declined."""
        lines = [f"# Change log — {self.title}", "", f"_{self.banner}_", ""]
        if self.applied:
            lines += ["## Applied", ""]
            for change in sorted(self.applied, key=lambda c: (c.page, c.id)):
                lines.append(
                    f"- **page {change.page} · {change.category}** — "
                    f"{_quote(change.original) or '(insertion)'} → "
                    f"{_quote(change.replacement) or '(deletion)'}  \n"
                    f"  {change.reason}  \n  `{change.id}`"
                )
            lines.append("")
        if self.missed:
            lines += [
                "## Accepted, but not applied",
                "",
                "_These were accepted and the draft does not contain them. The page no "
                "longer holds the span they were anchored to, so applying them would have "
                "changed something else. Fix the anchor or reject the change._",
                "",
            ]
            for change in sorted(self.missed, key=lambda c: (c.page, c.id)):
                lines.append(
                    f"- **page {change.page} · {change.category}** — "
                    f"{_quote(change.original) or '(insertion)'} → "
                    f"{_quote(change.replacement) or '(deletion)'}  \n"
                    f"  {change.reason}  \n  `{change.id}`"
                )
            lines.append("")
        if self.skipped:
            lines += ["## Declined", ""]
            for change in sorted(self.skipped, key=lambda c: (c.page, c.id)):
                lines.append(
                    f"- **page {change.page} · {change.category}** — "
                    f"{_quote(change.original) or '(insertion)'}  \n"
                    f"  {change.reason}  \n  `{change.id}`"
                )
            lines.append("")
        if self.unresolved:
            lines += ["## Still proposed", ""]
            for change in sorted(self.unresolved, key=lambda c: (c.page, c.id)):
                if change.kind == "query":
                    continue
                lines.append(
                    f"- **page {change.page} · {change.category}** — "
                    f"{_quote(change.original) or '(insertion)'} → "
                    f"{_quote(change.replacement) or '(deletion)'}  \n  `{change.id}`"
                )
            lines.append("")
        if self.queries:
            lines += ["## Queries raised", ""]
            for change in sorted(self.queries, key=lambda c: (c.page, c.id)):
                what = _quote(change.original) if change.original else "the page as a whole"
                lines.append(
                    f"- **page {change.page} · {change.category} · {change.status}** — "
                    f"on {what}  \n  {change.reason}  \n  `{change.id}`"
                )
            lines.append("")
        return "\n".join(lines)

    def html(self) -> str:
        body = []
        for number in sorted(self.pages):
            body.append(f'<section class="page" id="page-{number}">')
            body.append(f'<h2>Page {number}</h2>')
            body.append(f"<pre>{html_module.escape(self.pages[number].rstrip())}</pre>")
            body.append("</section>")
        return HTML_SHELL.format(
            title=html_module.escape(self.title),
            banner=html_module.escape(self.banner),
            final="final" if self.final else "draft",
            body="\n".join(body),
        )


HTML_SHELL = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
  :root {{ color-scheme: light dark; }}
  body {{ margin: 0 auto; max-width: 46rem; padding: 2rem 1.25rem 6rem;
         font: 16px/1.55 -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; }}
  .banner {{ padding: .75rem 1rem; border-left: 4px solid #9a6700; background: #fff8c5;
             color: #3d2c00; margin: 1rem 0 2rem; border-radius: 3px; }}
  .banner.final {{ border-color: #1a7f37; background: #dafbe1; color: #0a2b13; }}
  section.page {{ border-top: 1px solid #d0d7de; padding-top: .5rem; margin-top: 2.5rem; }}
  h2 {{ font-size: .85rem; letter-spacing: .06em; text-transform: uppercase; color: #57606a; }}
  pre {{ white-space: pre-wrap; font: inherit; margin: 0; }}
</style>
</head>
<body>
<h1>{title}</h1>
<div class="banner {final}">{banner}</div>
{body}
</body>
</html>
"""


def _quote(text: str) -> str:
    return f"\u201c{text}\u201d" if text else ""


def pattern_for(original: str) -> re.Pattern:
    """A pattern that finds the span as the page has it, whitespace aside.

    The PDF breaks lines wherever the type fits, so the words of a span are
    separated by whatever whitespace the page used. Matching word by word with
    `\\s+` between them finds the span without caring which break it straddles.

    The guards are whitespace, not word boundaries, and that matters. A page's
    words are whitespace-separated runs of characters, and the anchor was
    measured against exactly those runs. A word-boundary guard would let the
    span `midi` match inside `$midi`, which is one token on the page and a
    different thing in the book: the anchor points at the comment, the edit
    lands in the variable, and the view shows one while the draft does the
    other. Requiring whitespace on both sides makes the edit land on the same
    run of characters the anchor measured.
    """
    tokens = original.split()
    if not tokens:
        raise ExportError("a change with no original text has nothing to match")
    body = r"\s+".join(re.escape(token) for token in tokens)
    return re.compile(r"(?<!\S)" + body + r"(?!\S)")


def apply_change(text: str, change: Change) -> tuple[str, bool]:
    """Apply one change to one page's text. Returns the text and whether it hit."""
    if change.kind == "query":
        # A query asks; it never edits. Answering it is a decision the author
        # makes, and until then the page stands as it is.
        return text, False

    if change.kind == "insert":
        # An insertion sits beside the neighbour named in `original`; the
        # anchor says which side of it the words go.
        anchor_text = change.original
        if not anchor_text:
            return text, False
        match = pattern_for(anchor_text).search(text)
        if not match:
            return text, False
        if change.anchor.side == "before":
            return text[: match.start()] + change.replacement + " " + text[match.start() :], True
        return text[: match.end()] + " " + change.replacement + text[match.end() :], True

    pattern = pattern_for(change.original)
    matches = list(pattern.finditer(text))
    index = change.anchor.occurrence - 1
    if index >= len(matches):
        return text, False
    match = matches[index]
    replacement = "" if change.kind == "delete" else change.replacement
    return text[: match.start()] + replacement + text[match.end() :], True


def build(changeset: ChangeSet, page_texts: dict[int, str], title: str = "Draft",
          source_pages: int | None = None) -> Draft:
    """Apply the accepted changes and report on the rest."""
    pages = dict(page_texts)
    applied: list[Change] = []
    missed: list[Change] = []

    for change in sorted(changeset.accepted(), key=lambda c: (c.page, c.id)):
        if change.kind == "query":
            continue
        text = pages.get(change.page)
        if text is None:
            missed.append(change)
            continue
        new_text, hit = apply_change(text, change)
        if not hit:
            missed.append(change)
            continue
        pages[change.page] = new_text
        applied.append(change)

    rejected = [c for c in changeset.changes if c.status == "rejected"]
    queries = [c for c in changeset.changes if c.kind == "query"]
    unresolved = changeset.unresolved()
    counts = changeset.counts()
    return Draft(
        pages=pages,
        counts=counts,
        unresolved=unresolved,
        applied=applied,
        skipped=rejected,
        missed=missed,
        final=not unresolved and not missed,
        source_pages=source_pages if source_pages is not None else len(page_texts),
        title=title,
        queries=queries,
    )


@dataclass
class Written:
    """Where a draft's files landed."""

    markdown: str
    html: str
    changelog: str
    final: bool = False
    counts: dict[str, int] = field(default_factory=dict)


def write(draft: Draft, store, require_final: bool = False) -> Written:
    """Write the draft's three files into the store."""
    if require_final and not draft.final:
        reasons = []
        if draft.unresolved:
            reasons.append(f"{len(draft.unresolved)} change(s) are still proposed")
        if draft.missed:
            reasons.append(
                f"{len(draft.missed)} accepted change(s) could not be applied: "
                + ", ".join(f"{c.id} on page {c.page} ({c.original!r})" for c in draft.missed)
            )
        raise ExportError(
            "refusing to write a final draft: "
            + "; ".join(reasons or ["the draft is not final"])
            + ". Accept or reject the proposed changes, or ask for a draft rather than a final one."
        )
    stem = "draft/final" if draft.final else "draft/draft"
    markdown = store.write_text(f"{stem}.md", draft.markdown())
    page = store.write_text(f"{stem}.html", draft.html())
    log = store.write_text(f"{stem}-changes.md", draft.changelog())
    return Written(
        markdown=str(markdown),
        html=str(page),
        changelog=str(log),
        final=draft.final,
        counts=draft.counts,
    )
