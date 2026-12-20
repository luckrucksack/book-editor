#!/usr/bin/env python3
"""Build the review sheet: every note in the store, by page, as one file.

Reads `book/review/changes.json` and writes a single self-contained HTML page.
No CDN, no external stylesheet, no script, no image: the file works opened
straight from the filesystem and it works served from GitHub Pages, and it reads
the same either way.

    /usr/local/bin/python3 tools/make_review_sheet.py \
        --store book/review/changes.json --out docs/review.html

Unlike `tools/export_review_pdfs.py` this needs no PyMuPDF — it reads the store
and nothing else, so any Python 3 runs it.

The three review PDFs are built by `tools/export_review_pdfs.py` and live on
Drive. Their links are constants here rather than derived, because the store
does not know where the files were published; `--links` points at a JSON file
with `{"folder": ..., "files": [{"name": ..., "url": ...}]}` to override them.
"""

from __future__ import annotations

import argparse
import html
import json
from collections import Counter
from pathlib import Path

TITLE = "01 Musical Creativity with Perl"
AUTHOR = "Gene Boggs"

# Where the three review PDFs are published. Written by hand because nothing in
# the repository records the Drive ids; regenerating the PDFs does not change
# them, but replacing the folder would.
LINKS = {
    "folder": "https://drive.google.com/drive/folders/1vgDNguEeqHTTBcTrmHOV0WmGp9qMKEPu",
    "files": [
        {
            "name": "original-changes-marked.pdf",
            "url": "https://drive.google.com/open?id=1UJjjHB2fnPRfF7T64vaz9vpF9WLICEMI",
            "what": "the book exactly as printed, with a yellow mark on each place flagged",
        },
        {
            "name": "corrected-corrections-marked.pdf",
            "url": "https://drive.google.com/open?id=1cLsTvVUNRwuYuc5l50EtymOsQKg-XbBa",
            "what": "the corrections written in where the old words sat, each one marked",
        },
        {
            "name": "corrected-clean.pdf",
            "url": "https://drive.google.com/open?id=1YPfebS5NKy4VckyLW-KHhxyQb7iE0QEA",
            "what": "the corrected text with no marks on it",
        },
    ],
}

# The store's vocabulary is the viewer's: a record is a `replace`, `delete`,
# `insert` or `query`. Two of those are the reader's words for the same thing.
KIND_WORDS = {
    "replace": "correction",
    "delete": "correction",
    "insert": "correction",
    "query": "question",
}

# The store files 23 records under one label, "style", and they are not one thing.
# A reader deciding what to accept needs the split, so the split is printed on
# every note.
#
# The split lives on the records. Each one carries the class it was filed in, the
# sentence arguing why it sits in that class, and whether it is being put to the
# author or has been set aside. This file reads those fields and prints them. It
# decides none of them: which of these is a defect and which is our own taste is
# an editor's call about a sentence, and a rule about categories cannot make it.
CLASSES = (
    ("objective", "objective", "claim, fact, consistency, layout"),
    ("defect", "defect, filed as style",
     "they are defects, and they belong with the objective notes"),
    ("grounded", "preference with reasons",
     "the book's own usage elsewhere, the book's own code, or the author's own published writing"),
    ("our_standard", "our preference",
     "counted, but the standard is ours, so throwing this set away changes no fact"),
    ("unclassified", "no class recorded",
     "the store carries no class for this record, so the sheet says so rather than choosing one"),
)
CLASS_LABEL = {key: label for key, label, _ in CLASSES}


def review_of(record: dict) -> tuple[str, str, str | None, str | None]:
    """What the record says about itself.

    The class it was filed in, its standing, its one-line gist, and the sentence
    arguing the class. A record with no `review` block comes back unclassified,
    because an absent class is a fact about the store and a guessed one is not.
    """
    review = record.get("review")
    if not isinstance(review, dict):
        return "unclassified", "offered", None, None
    cls = review.get("class")
    if cls not in CLASS_LABEL:
        return "unclassified", "offered", review.get("gist"), review.get("argument")
    return (
        cls,
        review.get("standing") or "offered",
        review.get("gist"),
        review.get("argument"),
    )


def class_of(record: dict) -> str:
    return review_of(record)[0]

CSS = """
:root { color-scheme: light dark; }
* { box-sizing: border-box; }
body {
  margin: 0; padding: 2.5rem 1.5rem 4rem;
  font: 16px/1.55 ui-sans-serif, -apple-system, "Segoe UI", Roboto, sans-serif;
  color: #14161a; background: #fff;
}
main, header { max-width: 60rem; margin: 0 auto; }
h1 { font-size: 1.6rem; line-height: 1.25; margin: 0 0 .4rem; letter-spacing: -.01em; }
h2 { font-size: 1.05rem; margin: 0; letter-spacing: -.005em; }
.byline { margin: 0 0 1.4rem; color: #5b616e; }
.tally { display: flex; flex-wrap: wrap; gap: .5rem 1.4rem; margin: 0 0 1.8rem;
  padding: 0; list-style: none; font-variant-numeric: tabular-nums; }
.tally b { font-weight: 600; }
.files { border: 1px solid #e2e5ea; border-radius: 10px; padding: 1.1rem 1.2rem; margin: 0 0 2.6rem; }
.files h2 { margin: 0 0 .7rem; }
.files ol { margin: 0; padding-left: 1.3rem; }
.files li { margin: .35rem 0; }
.files .what { color: #5b616e; }
a { color: #0b57d0; text-decoration-thickness: 1px; text-underline-offset: 2px; }
a:focus-visible { outline: 2px solid #0b57d0; outline-offset: 2px; border-radius: 3px; }
.page { border-top: 1px solid #e2e5ea; padding: 1.5rem 0 0; margin: 0 0 1.6rem; }
.page > header { display: flex; align-items: baseline; gap: .7rem; margin: 0 0 1rem; }
.page > header .count { color: #5b616e; font-size: .85rem; }
.note { border-left: 3px solid #d7dbe2; padding: .1rem 0 .1rem 1rem; margin: 0 0 1.4rem; }
.note:last-child { margin-bottom: .4rem; }
.note.q { border-left-color: #c8a24a; }
.note.c { border-left-color: #4a86c8; }
.note-head { display: flex; flex-wrap: wrap; align-items: center; gap: .55rem; margin-bottom: .5rem; }
.kind { font-size: .78rem; font-weight: 600; text-transform: uppercase;
  letter-spacing: .04em; padding: .1rem .45rem; border-radius: 4px; }
.kind.c { background: #e8f0fa; color: #17457a; }
.kind.q { background: #f7efdb; color: #6b5210; }
.cat { font-size: .8rem; color: #5b616e; }
.id { font: .8rem/1 ui-monospace, SFMono-Regular, Menlo, monospace; color: #8a909c; }
dl { display: grid; grid-template-columns: max-content 1fr; gap: .25rem .9rem; margin: 0 0 .6rem; }
dt { color: #5b616e; font-size: .85rem; padding-top: .08rem; }
dd { margin: 0; }
code, .word { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: .92em; }
.word { background: #f1f3f6; border-radius: 3px; padding: .05rem .3rem; }
.none { color: #8a909c; }
.reason { margin: 0; max-width: 52rem; }
.status { font-size: .8rem; color: #5b616e; }
.cls { font-size: .78rem; font-weight: 600; padding: .1rem .45rem; border-radius: 4px; }
.cls.objective { background: #fdf3cd; color: #6b5210; }
.cls.defect { background: #fbe3dd; color: #7d2d18; }
.cls.grounded { background: #ddf0dc; color: #1f5220; }
.cls.our_standard { background: #e3e9f7; color: #2c3f74; }
.cls.unclassified { background: #eceef1; color: #4b515c; }
.note.aside { border-left-color: #b9b3a2; }
.standing { font-size: .78rem; font-weight: 600; padding: .1rem .45rem; border-radius: 4px;
  background: #ece7db; color: #6b5a2e; }
.why { margin: .35rem 0 0; max-width: 52rem; color: #5b616e; }
.classes { border: 1px solid #e2e5ea; border-radius: 10px; padding: 1.1rem 1.2rem; margin: 0 0 2.6rem; }
.classes h2 { margin: 0 0 .7rem; }
.classes ul { margin: 0; padding: 0; list-style: none; }
.classes li { margin: .5rem 0; display: flex; flex-wrap: wrap; align-items: baseline; gap: .55rem; }
.classes .n { font-variant-numeric: tabular-nums; font-weight: 600; min-width: 2ch; }
.classes .what { color: #5b616e; }
footer { max-width: 60rem; margin: 2.5rem auto 0; border-top: 1px solid #e2e5ea;
  padding-top: 1.2rem; color: #5b616e; font-size: .87rem; }
@media (prefers-color-scheme: dark) {
  body { color: #e6e8ec; background: #16181d; }
  .byline, dt, .cat, .status, .page > header .count, .files .what, footer { color: #9aa1ad; }
  .files, .page, footer { border-color: #2b2f37; }
  .note { border-left-color: #333842; }
  .note.c { border-left-color: #4a86c8; }
  .note.q { border-left-color: #c8a24a; }
  .kind.c { background: #1d2b3d; color: #a8c8ee; }
  .kind.q { background: #322b16; color: #e6cd8c; }
  .cls.objective { background: #322b16; color: #e6cd8c; }
  .cls.defect { background: #3d2119; color: #f0b6a4; }
  .cls.grounded { background: #1c2f1d; color: #a9d6a8; }
  .cls.our_standard { background: #1d2333; color: #a9bce8; }
  .cls.unclassified { background: #24272e; color: #b6bcc7; }
  .note.aside { border-left-color: #4a4d43; }
  .standing { background: #2f2a1c; color: #d8c48a; }
  .word { background: #23262d; }
  .id { color: #767d89; }
  a { color: #8ab4f8; }
}
"""


def note_class(kind: str) -> str:
    return "q" if kind == "query" else "c"


def words(value: str) -> str:
    """A phrase as it appears on the page, or a plain statement that there is none."""
    if value:
        return f'<span class="word">{html.escape(value)}</span>'
    return '<span class="none">—</span>'


def render_note(record: dict) -> str:
    cls, standing, _gist, argument = review_of(record)
    aside = standing == "set_aside"
    kind = record.get("kind", "")
    anchor = record.get("anchor") or {}
    page_level = bool(anchor.get("page_level"))
    original = record.get("original") or ""
    replacement = record.get("replacement") or ""

    if page_level:
        printed = '<span class="word">the whole page</span>'
    else:
        printed = words(original)

    if replacement:
        proposed = words(replacement)
    elif kind == "query":
        proposed = '<span class="none">no rewrite proposed</span>'
    else:
        proposed = '<span class="none">—</span>'

    rows = [
        f"<dt>Printed</dt><dd>{printed}</dd>",
        f"<dt>Proposed</dt><dd>{proposed}</dd>",
    ]

    part = [
        f'<article class="note {note_class(kind)}{" aside" if aside else ""}">',
        '<div class="note-head">',
        f'<span class="kind {note_class(kind)}">{KIND_WORDS.get(kind, kind)}</span>',
        f'<span class="cls {cls}">{html.escape(CLASS_LABEL[cls])}</span>',
        f'<span class="cat">{html.escape(record.get("category", ""))}</span>',
        f'<span class="id">{html.escape(record.get("id", ""))}</span>',
        f'<span class="status">page {record.get("page")} · {html.escape(record.get("status", ""))}</span>',
        '<span class="standing">set aside</span>' if aside else "",
        "</div>",
        "<dl>" + "".join(rows) + "</dl>",
        f'<p class="reason">{html.escape(record.get("reason", ""))}</p>',
        f'<p class="why">Why here: {html.escape(argument)}</p>' if argument else "",
        "</article>",
    ]
    return "\n".join(p for p in part if p)


def render(store: dict, links: dict) -> str:
    records = store["changes"]
    counts = Counter(KIND_WORDS.get(r.get("kind", ""), r.get("kind", "")) for r in records)
    pages = sorted({r["page"] for r in records})
    book = store.get("book") or {}

    by_page: dict[int, list[dict]] = {}
    for record in records:
        by_page.setdefault(record["page"], []).append(record)

    files = "\n".join(
        f'<li><a href="{html.escape(f["url"], quote=True)}">{html.escape(f["name"])}</a> '
        f'<span class="what">· {html.escape(f["what"])}</span></li>'
        for f in links["files"]
    )

    tally = Counter(class_of(r) for r in records)
    aside_n = sum(1 for r in records if review_of(r)[1] == "set_aside")
    legend = "\n".join(
        f'<li><span class="n">{tally.get(key, 0)}</span>'
        f'<span class="cls {key}">{html.escape(label)}</span>'
        f'<span class="what">{html.escape(what)}</span></li>'
        for key, label, what in CLASSES
        if tally.get(key)
    )

    sections = []
    for page in pages:
        notes = by_page[page]
        count_label = "1 note" if len(notes) == 1 else f"{len(notes)} notes"
        body = "\n".join(render_note(r) for r in notes)
        sections.append(
            f'<section class="page">\n<header><h2>Page {page}</h2>'
            f'<span class="count">{count_label}</span></header>\n{body}\n</section>'
        )

    n_style = sum(tally.get(k, 0) for k in ("defect", "grounded", "our_standard", "unclassified"))
    divide = (
        f"Every note carries the class it was filed in. {tally.get('objective', 0)} are "
        f"objective, where the book's own code, table or usage settles it. {n_style} are "
        f"style, and they are not one thing: {tally.get('defect', 0)} of them are defects "
        f"rather than preferences, {tally.get('grounded', 0)} rest on something outside our "
        f"taste, and {tally.get('our_standard', 0)} rest on our standard alone. Each note "
        f"below says which kind it is."
    )
    if aside_n:
        divide += (
            f" {aside_n} of the notes are set aside: they stay in the record, with the "
            f"reason each was set down, and they are not being put to you."
        )

    return f"""<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Review sheet · {html.escape(TITLE)}</title>
<style>{CSS}</style>
<header>
<h1>Review sheet · {html.escape(TITLE)}</h1>
<p class="byline">{html.escape(AUTHOR)}, {book.get("pages", "?")} pages. Every note recorded against the book, in page order.</p>
<ul class="tally">
<li><b>{len(records)}</b> notes</li>
<li><b>{counts.get("correction", 0)}</b> corrections</li>
<li><b>{counts.get("question", 0)}</b> questions</li>
<li><b>{len(pages)}</b> pages touched</li>
{f'<li><b>{aside_n}</b> set aside</li>' if aside_n else ''}
</ul>
<section class="classes">
<h2>How the notes divide</h2>
<ul>{legend}</ul>
<p class="what">{divide}</p>
</section>
<section class="files">
<h2>The book, with the notes drawn on it</h2>
<ol>{files}</ol>
<p class="what">All three are in <a href="{html.escape(links["folder"], quote=True)}">one folder</a>.</p>
</section>
</header>
<main>
{"".join(sections)}
</main>
<footer>
<p>A correction pairs the words on the page with the words we suggest instead. A question asks for a decision and proposes no rewrite, which is why the questions appear only in the first PDF — there is nothing to draw.</p>
<p>Generated from <code>book/review/changes.json</code> by <code>tools/make_review_sheet.py</code>. Run it again after any change to the notes.</p>
</footer>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--store", type=Path, default=Path("book/review/changes.json"),
                        help="the change records (default: book/review/changes.json)")
    parser.add_argument("--out", type=Path, default=Path("docs/review.html"),
                        help="the page to write (default: docs/review.html)")
    parser.add_argument("--links", type=Path, default=None,
                        help="a JSON file of Drive links, overriding the built-in ones")
    args = parser.parse_args()

    if not args.store.is_file():
        print(f"make_review_sheet: no such store: {args.store}")
        return 1

    store = json.loads(args.store.read_text())
    if "changes" not in store:
        print(f"make_review_sheet: {args.store} has no 'changes' key")
        return 1

    links = json.loads(args.links.read_text()) if args.links else LINKS
    page = render(store, links)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(page)

    counts = Counter(KIND_WORDS.get(r.get("kind", ""), r.get("kind", "")) for r in store["changes"])
    print(f"wrote {args.out} — {len(store['changes'])} notes, "
          f"{counts.get('correction', 0)} corrections and {counts.get('question', 0)} questions, "
          f"{len({r['page'] for r in store['changes']})} pages, {len(page)} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
