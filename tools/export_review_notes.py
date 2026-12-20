#!/usr/bin/env python3
"""Render one review document: every change beside its reason.

    review-notes.pdf

Gene's complaint about the three PDFs he was sent was that the pages were marked
and nothing said why.  The reasons existed in the store and in docs/review.html;
they were not in the artifact he opened.  This generator fixes that by drawing the
book's own pages and putting each record's reason in a margin column, level with
the words it is about, the way a copy-edited galley reads.

The document is not the place to decide what kind of change something is.  That
judgment lives on the record, in its `review` block: the class it was filed in,
the one-line description that goes in the index, and the sentence that argues why
it sits in that class.  This generator reads all four fields and prints them.  It
computes no class from a category, keeps no list of record ids, and invents
nothing when a record arrives without a `review` block: such a record is shown as
having no class recorded, because an absent class is a fact about the store and a
guessed one is not.

Sections, because the kinds of change have to be separable:

    section 1   objective    claim, fact, consistency, layout
    section 2   preference   the style records that are faults rather than taste
    section 3   preference   the style records whose ground is the book's own
    section 4   preference   the style records that rest on our standard
    section 5   set aside    records weighed and not put to the author

A reader can accept section 1, take or leave sections 2 to 4, and section 5 asks
for nothing: it is there so the decision to leave those records out is visible
rather than silent.

Every reason is drawn as real text, so it extracts.  `--verify` reads the finished
file back and proves it.

The store is read, never written.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import pymupdf

# ---------------------------------------------------------------- geometry ---
PAGE_W, PAGE_H = 612.0, 792.0          # the book's page
MARGIN = 280.0                          # note column, right of the book page
SHEET_W = PAGE_W + MARGIN
COL_X = PAGE_W + 14.0
COL_W = SHEET_W - COL_X - 14.0
GUTTER_TICK = 10.0

NOTE_SIZE = 7.2
NOTE_LEAD = 8.6
HEAD_SIZE = 7.2
HEAD_LEAD = 9.0
NOTE_GAP = 7.0
TOP = 26.0
BOTTOM = 30.0

BADGE_X0, BADGE_X1 = 12.0, 33.0

# ---------------------------------------------------------------- classes ----
# The four classes a record can be filed in, and what each one means.  These are
# definitions of the classes, not verdicts about records: which record is in which
# class is on the record itself.
CLASS = {
    "objective": dict(
        label="OBJECTIVE",
        fill=(1.00, 0.90, 0.25),
        blurb="The book's own code, table or usage contradicts what it says. "
              "Nothing here is a matter of taste.",
    ),
    "defect": dict(
        label="DEFECT, FILED AS STYLE",
        fill=(1.00, 0.78, 0.68),
        blurb="Markup that was not stripped, two sentences joined by a comma, a "
              "definition that defines nothing. The store files all four as "
              "style; they are faults in the sentence or the page, so they are "
              "put with the objective notes.",
    ),
    "grounded": dict(
        label="PREFERENCE WITH REASONS",
        fill=(0.72, 0.92, 0.72),
        blurb="A style change whose reason comes from outside our taste: the "
              "book's own usage elsewhere, the book's own code, or the author's "
              "own published writing.",
    ),
    "our_standard": dict(
        label="OUR PREFERENCE",
        fill=(0.80, 0.86, 0.96),
        blurb="A style change whose reason is counted but whose standard is "
              "ours. Throw all of these away and no fact in the book changes.",
    ),
}

# A record with no `review` block is shown as exactly that.  The alternative --
# reading its category and calling that its class -- is the program deciding a
# question it was not asked, and it would print a confident class over a record
# nobody has filed.
UNCLASSIFIED = dict(
    label="NO CLASS RECORDED",
    fill=(0.88, 0.88, 0.88),
    blurb="The record carries no class, so this document says so rather than "
          "picking one for it.",
)

SECTION_ORDER = ("objective", "defect", "grounded", "our_standard", "unclassified")

SET_ASIDE = "set_aside"


def spec_of(cls: str) -> dict:
    return CLASS.get(cls, UNCLASSIFIED)


def filing(rec: dict) -> tuple[str, str, str | None, str | None]:
    """What the record says about itself.

    Returns the class it was filed in, its standing, its one-line gist and the
    sentence that argues the class.  Anything the record does not carry comes
    back as None or as the honest default, never as a guess.
    """
    review = rec.get("review")
    if not isinstance(review, dict):
        return "unclassified", "offered", None, None
    cls = review.get("class")
    if cls not in CLASS:
        return "unclassified", "offered", review.get("gist"), review.get("argument")
    return (
        cls,
        review.get("standing") or "offered",
        review.get("gist"),
        review.get("argument"),
    )


# PyMuPDF's base-14 fonts cannot encode a curly quote or an em dash, and
# insert_text draws the missing glyph, which a reader sees as a dot. Every
# string that reaches the page goes through this, and `verify` compares against
# the same mapping, so a substituted character fails the check instead of
# printing quietly.
GLYPHS = {
    "\u2014": ",", "\u2013": "-", "\u2212": "-",
    "\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"',
    "\u2026": "...", "\u00a0": " ",
}


def enc(text: str) -> str:
    """The text as the page font can actually draw it."""
    return "".join(GLYPHS.get(ch, ch) for ch in text)


def wrap(text: str, width: float, fontname: str, size: float) -> list[str]:
    """Greedy word wrap measured with the font PyMuPDF will actually draw."""
    lines: list[str] = []
    cur = ""
    for word in enc(text).split():
        trial = f"{cur} {word}".strip()
        if not cur or pymupdf.get_text_length(trial, fontname=fontname, fontsize=size) <= width:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


class Note:
    __slots__ = ("n", "rec", "cls", "anchor_y", "height", "lines", "head")

    def __init__(self, n, rec, cls, anchor_y, lines, head):
        self.n, self.rec, self.cls, self.anchor_y = n, rec, cls, anchor_y
        self.lines, self.head = lines, head
        self.height = HEAD_LEAD + len(self.lines) * NOTE_LEAD + NOTE_GAP


def draw_wrapped(page, x, y, lines, fontname, size, lead, colour=(0, 0, 0)):
    for i, line in enumerate(lines):
        page.insert_text((x, y + i * lead), line, fontname=fontname,
                         fontsize=size, color=colour)
    return y + len(lines) * lead


def build(store_path: Path, source_path: Path, out_path: Path) -> dict:
    store = json.loads(store_path.read_text())
    recs = store["changes"]

    src = pymupdf.open(source_path)
    out = pymupdf.open()

    # Sort each record into the section its own class names, and hold the ones
    # marked set aside for the last section.
    sections: dict[str, list[dict]] = {key: [] for key in SECTION_ORDER}
    aside: list[dict] = []
    for r in recs:
        cls, standing, _, _ = filing(r)
        if standing == SET_ASIDE:
            aside.append(r)
        else:
            sections[cls].append(r)
    for rows in sections.values():
        rows.sort(key=lambda r: (r["anchor"]["page"], r["anchor"]["rect"][1]))
    aside.sort(key=lambda r: (r["anchor"]["page"], r["anchor"]["rect"][1]))

    numbered: list[tuple[int, dict, str]] = []
    counter = 0
    for key in SECTION_ORDER:
        for r in sections[key]:
            counter += 1
            numbered.append((counter, r, key))
    for r in aside:
        counter += 1
        numbered.append((counter, r, "set_aside"))
    by_id = {r["id"]: (n, r, k) for n, r, k in numbered}

    # ---------------------------------------------------------------- cover --
    def text_page(title, blocks, footer=None):
        """Draw blocks onto as many sheets as they need.

        A block that will not fit opens a new sheet rather than running off the
        bottom of this one, so a longer store grows the document instead of
        losing the end of it.
        """
        pg = out.new_page(width=SHEET_W, height=PAGE_H)

        def head(page, cont):
            y = 64.0
            page.insert_text((56, y), title + (" (continued)" if cont else ""),
                             fontname="hebo", fontsize=17)
            y += 12
            page.draw_line(pymupdf.Point(56, y), pymupdf.Point(SHEET_W - 56, y),
                           color=(0.55, 0.55, 0.55), width=0.7)
            return y + 26

        y = head(pg, False)
        for kind, payload in blocks:
            if kind == "h":
                need = 26.0
            elif kind == "p":
                need = len(wrap(payload, SHEET_W - 112, "helv", 9.4)) * 12.4 + 8.0
            elif kind == "big":
                need = 13.0 + len(wrap(payload[2], SHEET_W - 160, "helv", 8.6)) * 11.0 + 10.0
            elif kind == "rule":
                need = 14.0
            elif kind == "idx":
                need = 11.4
            else:
                need = 0.0
            if y + need > PAGE_H - BOTTOM:
                pg = out.new_page(width=SHEET_W, height=PAGE_H)
                y = head(pg, True)
            if kind == "h":
                pg.insert_text((56, y), payload, fontname="hebo", fontsize=10.5)
                y += 26
            elif kind == "p":
                y = draw_wrapped(pg, 56, y, wrap(payload, SHEET_W - 112, "helv", 9.4),
                                 "helv", 9.4, 12.4)
                y += 8
            elif kind == "big":
                num, lab, sub = payload
                pg.insert_text((56, y), num, fontname="hebo", fontsize=22)
                pg.insert_text((104, y - 1), lab, fontname="hebo", fontsize=11)
                y += 13
                y = draw_wrapped(pg, 104, y, wrap(sub, SHEET_W - 160, "helv", 8.6),
                                 "helv", 8.6, 11.0)
                y += 10
            elif kind == "rule":
                pg.draw_line(pymupdf.Point(56, y), pymupdf.Point(SHEET_W - 56, y),
                             color=(0.80, 0.80, 0.80), width=0.5)
                y += 14
            elif kind == "idx":
                n, rec, cls = payload
                c = spec_of(cls)["fill"]
                pg.draw_rect(pymupdf.Rect(56, y - 7.0, 64, y + 1.0), color=None, fill=c)
                pg.draw_rect(pymupdf.Rect(56, y - 7.0, 64, y + 1.0), color=(0.45, 0.45, 0.45), width=0.4)
                pg.insert_text((58.4, y - 0.6), str(n), fontname="hebo", fontsize=5.6)
                pg.insert_text((70, y), f"p{rec['anchor']['page']}", fontname="hebo", fontsize=7.4)
                _, _, gist, _ = filing(rec)
                pg.insert_text((96, y), enc((gist or rec["category"])[:118]), fontname="helv", fontsize=7.4)
                y += 11.4
        if footer:
            pg.insert_text((56, PAGE_H - 30), footer, fontname="helv", fontsize=7,
                           color=(0.42, 0.42, 0.42))
        return pg

    n_obj = len(sections["objective"])
    n_def = len(sections["defect"])
    n_gro = len(sections["grounded"])
    n_our = len(sections["our_standard"])
    n_unc = len(sections["unclassified"])
    n_pref = n_def + n_gro + n_our + n_unc
    n_offered = n_obj + n_pref

    cover = [
        ("p", "Every change recorded against the book, shown on the page it belongs to, "
              "with its reason in the margin beside the words it is about. The reasons "
              "are text in this file, so they copy, search and print."),
        ("rule", None),
        ("h", "What is in here"),
        ("big", (str(n_obj), "objective changes",
                 "A statement the book makes that its own code, table or usage contradicts. "
                 "Claim, fact, consistency, layout. Nothing here is a matter of taste.")),
        ("big", (str(n_pref), "preference changes",
                 "Style. All of them carry the same label in the store, but they are "
                 "different kinds, separated below so they can be answered separately.")),
    ]
    if aside:
        cover += [
            ("big", (str(len(aside)), "set aside",
                     "Changes we weighed and decided not to put to you. They stay in the "
                     "record and they are listed at the end with the reason each was set "
                     "down, so nothing was dropped in silence.")),
        ]
    cover += [
        ("rule", None),
        ("h", "The preference changes, split"),
        ("big", (str(n_def), "defects filed as style",
                 "Markup that was not stripped, two sentences joined by a comma, a "
                 "definition that defines nothing. The store files all four as style; "
                 "they belong with the objective notes.")),
        ("big", (str(n_gro), "preferences with reasons",
                 "The reason comes from outside our taste: the book's own usage "
                 "elsewhere, the book's own code, or the author's own published writing.")),
        ("big", (str(n_our), "our preference",
                 "Counted, but counted against a standard we brought. This is the section "
                 "you can throw away whole: nothing in it changes a fact.")),
    ]
    if n_unc:
        cover += [
            ("big", (str(n_unc), "no class recorded",
                     "A record the store carries no class for. The document says so "
                     "instead of choosing one for it.")),
        ]

    text_page("Review notes \u00b7 01 Musical Creativity with Perl", cover,
              footer="Section 0 of 5 \u00b7 summary")

    text_page(
        "Index of all %d changes" % len(numbered),
        [("p", "Objective first, then the preference changes in three parts, then the "
               "records set aside. The number is the one on the page, and a filled square "
               "in the left column is the class."),
         ("rule", None)]
        + [("idx", row) for row in numbered],
        footer="Section 0 of 5 \u00b7 index",
    )

    # ------------------------------------------------------- section sheets --
    SEC_TITLE = {
        "objective": "1 \u00b7 Objective changes",
        "defect": "2 \u00b7 Preference: defects filed as style",
        "grounded": "2 \u00b7 Preference: with reasons",
        "our_standard": "3 \u00b7 Preference: our preference",
        "unclassified": "4 \u00b7 No class recorded",
        "set_aside": "5 \u00b7 Set aside",
    }
    SEC_INTRO = {
        "objective": (
            "These are the changes the book's own material requires. Each record names "
            "what the book says and what the code, the table or the page actually does, "
            "and the working behind the verdict is in the record. Where the arithmetic "
            "settles the count but not which side should move, the record is a question "
            "rather than a correction."
        ),
        "defect": (
            "Four records the store files as style, and each of them is a fault rather "
            "than a preference: markup that was not stripped, two statements joined by a "
            "comma, a definition that defines nothing. You can take these with the "
            "objective notes."
        ),
        "grounded": (
            "Style changes whose reason rests outside our taste. One hands you your own "
            "sentence back from your perl.com article; others point at the book's own "
            "usage in the same sentence, at material the book introduced earlier, or at "
            "the code printed directly below the words."
        ),
        "our_standard": (
            "Style changes where the reason is a count and the standard is ours. Each "
            "one is real: a 41-word sentence, a parenthesis that splits a sentence in "
            "two, three adjectives doing one adjective's work. The book states no rule "
            "about sentence length, and no editor of yours set one. Take them or leave "
            "them; this is the set to throw away if you want the rest to stand on its "
            "own."
        ),
        "unclassified": (
            "Records the store carries no class for. Nothing here files them on your "
            "behalf."
        ),
        "set_aside": (
            "Changes we weighed and decided not to put to you. Each one stays in the "
            "record with the reason it was set down, so you can see what was considered "
            "and wave any of them back in. None of them is drawn on the pages."
        ),
    }

    for key in SECTION_ORDER:
        rows = sections[key]
        if not rows:
            continue
        text_page(SEC_TITLE[key], [("p", SEC_INTRO[key]), ("rule", None),
                                   ("h", f"{len(rows)} change(s) in this section")],
                  footer=f"{SEC_TITLE[key]} \u00b7 section opener")

        # group by book page
        pages: dict[int, list[dict]] = {}
        for r in rows:
            pages.setdefault(r["anchor"]["page"], []).append(r)

        for pno in sorted(pages):
            recs_here = pages[pno]
            sdoc = src[pno - 1]
            lines = []
            for b in sdoc.get_text("dict")["blocks"]:
                for ln in b.get("lines", []):
                    lines.append(pymupdf.Rect(ln["bbox"]))

            # lay the notes out, pushing each below the previous
            notes: list[Note] = []
            for r in recs_here:
                n, _, k = by_id[r["id"]]
                head = f"{n}  \u00b7  {spec_of(k)['label']}  \u00b7  {r['category']}"
                _, standing, _, argument = filing(r)
                if standing == SET_ASIDE:
                    head += "  \u00b7  set aside"
                body = r.get("reason") or "(no reason recorded)"
                if r.get("kind") == "replace" and r.get("replacement"):
                    body += f"    Proposed: {r['replacement']}"
                elif r.get("kind") == "query":
                    body += "    No replacement proposed. This one is yours to settle."
                if argument:
                    body += f"    Why here: {argument}"
                body_lines = wrap(body, COL_W, "helv", NOTE_SIZE)
                ay = r["anchor"]["rect"][1]
                notes.append(Note(n, r, k, ay, body_lines, head))

            # paginate the notes
            chunks: list[list[Note]] = []
            cur: list[Note] = []
            y = TOP
            for nt in notes:
                want = max(nt.anchor_y, y)
                if want + nt.height > PAGE_H - BOTTOM and cur:
                    chunks.append(cur)
                    cur, y = [], TOP
                    want = TOP
                nt.anchor_y = want
                y = want + nt.height
                cur.append(nt)
            if cur:
                chunks.append(cur)

            for ci, chunk in enumerate(chunks):
                pg = out.new_page(width=SHEET_W, height=PAGE_H)
                if ci == 0:
                    pg.show_pdf_page(pymupdf.Rect(0, 0, PAGE_W, PAGE_H), src, pno - 1)
                else:
                    pg.insert_text((36, 40), f"page {pno}, notes continued",
                                   fontname="hebo", fontsize=10)
                pg.draw_line(pymupdf.Point(PAGE_W + 7, 0),
                             pymupdf.Point(PAGE_W + 7, PAGE_H),
                             color=(0.78, 0.78, 0.78), width=0.6)

                for nt in chunk:
                    fill = spec_of(nt.cls)["fill"]
                    a = nt.rec["anchor"]
                    if ci == 0:
                        if a.get("page_level"):
                            pg.draw_rect(pymupdf.Rect(6, 6, PAGE_W - 6, PAGE_H - 6),
                                         color=None, fill=fill, fill_opacity=0.28)
                        else:
                            u = pymupdf.Rect(a["rect"])
                            for ln in lines:
                                if ln.y1 <= u.y0 + 0.5 or ln.y0 >= u.y1 - 0.5:
                                    continue
                                clip = pymupdf.Rect(max(u.x0, ln.x0), ln.y0,
                                                    min(u.x1, ln.x1), ln.y1)
                                if clip.width > 0.6:
                                    pg.draw_rect(clip, color=None, fill=fill, fill_opacity=0.55)
                        # badge in the book's own left margin
                        by0 = max(8.0, a["rect"][1] - 5.5)
                        by1 = min(PAGE_H - 8.0, max(by0 + 11.0, a["rect"][3] + 5.5))
                        pg.draw_rect(pymupdf.Rect(BADGE_X0, by0, BADGE_X1, by1),
                                     color=(0.30, 0.30, 0.30), fill=fill, width=0.5)
                        pg.insert_text((BADGE_X0 + 4.6, by1 - 3.4), str(nt.n),
                                       fontname="hebo", fontsize=7.2)
                        # A short tick in the gutter only. A leader drawn from the
                        # margin across the page reads as a strikethrough on the
                        # very line it is marking.
                        ty = (by0 + by1) / 2
                        pg.draw_line(pymupdf.Point(PAGE_W + 1, ty),
                                     pymupdf.Point(COL_X - 5, ty),
                                     color=fill, width=1.3)

                    # the note itself
                    pg.insert_text((COL_X, nt.anchor_y), nt.head,
                                   fontname="hebo", fontsize=HEAD_SIZE)
                    draw_wrapped(pg, COL_X, nt.anchor_y + HEAD_LEAD, nt.lines,
                                 "helv", NOTE_SIZE, NOTE_LEAD, colour=(0.06, 0.06, 0.06))
                    ybot = nt.anchor_y + nt.height - NOTE_GAP + 2
                    pg.draw_line(pymupdf.Point(COL_X, ybot),
                                 pymupdf.Point(SHEET_W - 14, ybot),
                                 color=(0.87, 0.87, 0.87), width=0.4)

                pg.insert_text((36, PAGE_H - 18),
                               f"book page {pno}" + ("" if ci == 0 else " (continued)"),
                               fontname="helv", fontsize=6.8, color=(0.45, 0.45, 0.45))

    # ------------------------------------------------------- set aside list --
    if aside:
        blocks: list[tuple[str, object]] = [
            ("p", SEC_INTRO["set_aside"]),
            ("rule", None),
        ]
        for r in aside:
            n, _, _ = by_id[r["id"]]
            _, _, gist, argument = filing(r)
            blocks.append(("h", f"{n}  \u00b7  p{r['anchor']['page']}  \u00b7  {r['category']}"))
            if gist:
                blocks.append(("p", gist))
            blocks.append(("p", r.get("reason") or "(no reason recorded)"))
            if r.get("kind") == "replace" and r.get("replacement"):
                blocks.append(("p", f"Proposed: {r['replacement']}"))
            if argument:
                blocks.append(("p", f"Why here: {argument}"))
            blocks.append(("rule", None))
        text_page(SEC_TITLE["set_aside"], blocks,
                  footer=f"{SEC_TITLE['set_aside']} \u00b7 the changes not put to you")

    out.set_metadata({
        "title": "Review notes \u00b7 01 Musical Creativity with Perl",
        "author": "Book Editor (Hermes)",
        "subject": "Every recorded change with its reason, beside the words it concerns",
    })
    out.save(out_path, deflate=True, garbage=3)
    return {"records": len(recs), "objective": n_obj, "defect": n_def,
            "grounded": n_gro, "our_standard": n_our, "unclassified": n_unc,
            "offered": n_offered, "set_aside": len(aside), "pages": out.page_count}


def verify(store_path: Path, pdf_path: Path) -> int:
    """Read the finished file back and prove every field is in it as text.

    The comparison is made against `enc`, the same mapping the writer applies,
    because the page font cannot draw a curly quote or an em dash. Comparing
    against the raw store text would pass a document that printed a dot where
    the punctuation belonged, and catching exactly that substitution is why
    this check exists.
    """
    import re

    def norm(s: str) -> str:
        return re.sub(r"\s+", " ", enc(s)).strip().lower()

    recs = json.loads(store_path.read_text())["changes"]
    doc = pymupdf.open(pdf_path)
    flat = norm(" ".join(p.get_text() for p in doc))
    bad: list[tuple[str, str, str]] = []
    checked = 0
    for r in recs:
        review = r.get("review") or {}
        for field in ("reason", "gist", "argument", "original", "replacement"):
            value = review.get(field) if field in ("gist", "argument") else r.get(field)
            if not value or len(value.strip()) < 12:
                continue
            checked += 1
            key = norm(value)[:70]
            if key not in flat:
                bad.append((r["id"], field, key[:60]))
    print(f"pages           : {doc.page_count}")
    print(f"fields found    : {checked - len(bad)}/{checked}")
    if bad:
        for rid, field, key in bad[:12]:
            print(f"MISSING         : {rid} {field} {key!r}")
        return 1
    print("VERIFIED        : every field is extractable text in the file")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--store", required=True)
    ap.add_argument("--source", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--expect-sha256")
    ap.add_argument("--verify", action="store_true")
    a = ap.parse_args()

    store_path, source_path = Path(a.store), Path(a.source)
    if a.expect_sha256:
        got = hashlib.sha256(source_path.read_bytes()).hexdigest()
        if got != a.expect_sha256:
            print(f"source sha256 is {got}, expected {a.expect_sha256}", file=sys.stderr)
            return 2

    if a.verify:
        return verify(store_path, Path(a.out))

    out_path = Path(a.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    info = build(store_path, source_path, out_path)
    print(json.dumps(info, indent=2))
    print(f"wrote {out_path} ({out_path.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
