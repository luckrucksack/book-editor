#!/usr/bin/env python3
"""Render one review document: every change beside its reason.

    review-notes.pdf

Gene's complaint about the three PDFs he was sent was that the pages were marked
and nothing said why.  The reasons existed in the store and in docs/review.html;
they were not in the artifact he opened.  This generator fixes that by drawing the
book's own pages and putting each record's reason in a margin column, level with
the words it is about, the way a copy-edited galley reads.

Three sections, because the two kinds of change have to be separable:

    section 1   objective    claim, fact, consistency, layout
    section 2   preference   the style records that rest on grounds
    section 3   preference   the style records that rest on our standard alone

A reader can accept section 1, take or leave section 2, and discard section 3
whole: nothing in section 3 changes a fact.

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
# Every record lands in exactly one class.  The classes are what the document is
# for, so they are computed here and stated in the text rather than inferred by a
# reader from a category label.
CLASS = {
    "objective": dict(
        label="OBJECTIVE",
        fill=(1.00, 0.90, 0.25),
        blurb="A statement the book makes that its own code, table or usage "
              "contradicts. Nothing here is a matter of taste.",
    ),
    "defect": dict(
        label="DEFECT, NOT A PREFERENCE",
        fill=(1.00, 0.78, 0.68),
        blurb="Markup that was not stripped, two sentences joined by a comma, a "
              "definition that defines nothing. These four are filed as style, "
              "but they are defects rather than preferences: they belong with "
              "the objective notes.",
    ),
    "grounded": dict(
        label="PREFERENCE, WITH GROUNDS",
        fill=(0.72, 0.92, 0.72),
        blurb="A style change whose reason rests on something outside our taste: "
              "the book's own usage elsewhere, the book's own code, or a named "
              "authority.",
    ),
    "our_standard": dict(
        label="OUR STANDARD, NOT THE BOOK'S",
        fill=(0.80, 0.86, 0.96),
        blurb="A style change whose reason is measured but whose standard is ours. "
              "Drop every one of these and no fact in the book changes.",
    ),
}

# Measured here, not taken on trust.
DEFECT_IDS = {
    "cc05e44c6",   # p2  Markdown bold markers left in the table of contents
    "c4c2fd654",   # p18 doubled spaces left where the bold markup was stripped
    "cc53e4d6a",   # p11 two independent clauses joined by a comma
    "c3e923bbc",   # p18 "requires generating progressions"
}
GROUNDED_IDS = {
    "ceb6bbfca",   # p4  repeats "complex variation" two sentences earlier
    "c016c372b",   # p4  the same sentence's second half says "jump into"
    "c455514a7",   # p6  the author's own perl.com article says it in one line
    "c2a951b7e",   # p15 quarter/eighth/sixteenth notes arrive on page 7
    "c1a9dd2b5",   # p21 the code on the next line already uses sin()
}
# ceb89232c is style and stays in section 3: its stated ground does not hold up.
# It claims the section uses "move" rather than "transition"; the section says
# "creates a smooth, musical transition" on page 18.  The plainer-verb argument is
# real but it is ours, so the record is marked as ours.

OBJECTIVE_CATS = ("claim", "fact", "consistency", "layout")

# One-line gists for the index, written from the records.
GIST = {
    "cc05e44c6": "Markdown bold markers left in the table of contents",
    "c4c2fd654": "doubled spaces left where the bold markup was stripped",
    "cc53e4d6a": "two sentences joined by a comma",
    "c3e923bbc": "building progressions \u201crequires generating progressions\u201d",
    "ceb6bbfca": "\u201ccreative variation\u201d repeats \u201ccomplex variation\u201d two sentences earlier",
    "c016c372b": "the sentence's own second half says \u201cjump into\u201d",
    "c455514a7": "the author's own perl.com article says it in one line",
    "c2a951b7e": "quarter, eighth and sixteenth notes arrive on page 7",
    "c1a9dd2b5": "the code on the next line already uses sin() to do this",
    "c4417df59": "the opening sentence says \u201cbooks exist on\u201d twice",
    "c6b9d2567": "32 words ending on three matching abstract words",
    "c4ea3e60d": "three adjectives before \u201clogic\u201d, two doing the same job",
    "ca1cfd183": "\u201ceither\u201d held open across 25 words",
    "c3c966b26": "two ideas and two interruptions in 33 words",
    "c8711b187": "a four-item list in brackets, ending on \u201cetc.\u201d",
    "cc4911fe3": "33 words doing three jobs, then a fourth hung off the end",
    "c4956a028": "two sentences saying one thing",
    "cb847f802": "41 words, the longest real prose sentence in the book",
    "c96681920": "opens on \u201cAlso,\u201d and says its own point twice",
    "c262fbc43": "two modules in one 40-word sentence joined by \u201cwhile\u201d",
    "cd240a062": "two purposes loaded onto one verb, with a bracket inside",
    "c82c5ba70": "a 28-word definition that trails off at the end",
    "ceb89232c": "definition and aim run together, with a parenthetical inside",
    "c040b0821": "page 3 is blank \u2014 front matter, or a missing page?",
    "ca02b2311": "the comment says midi; the book writes MIDI 112 times and midi 4",
    "c3fa0b223": "stray numerals in the running text \u2014 \u201cmachines 2, 159.\u201d",
    "cffd0eb25": "the step-interval comment shows seven numbers, the code prints six",
    "c24d16bea": "the comment gives the octave-3 scale; the call returns 69 71 72 74 76 77 79",
    "c35f03f05": "the duration table prints \u201c,,,,\u201d where page 7 says 384,192,96,48,24",
    "c8a094a63": "velocity 100 is played as a second note; the line needs V100",
    "c2e6dff7f": "the two octaves are said to reach 84; they end at 83",
    "c365b1c09": "the swing line exits 255 on every perl on this machine",
    "cdfb128df": "the comment says 15 semitones, the code prints 21",
    "cee4c7849": "computed velocities play as extra notes: 16 notes where the page says 8",
    "c39853fde": "CC numbers fixed by the MIDI 1.0 spec, which this package does not carry",
    "cfc5463f4": "the glossary counts the percussion channel from one, the code comments from zero",
    "cf13bb909": "two print statements stranded at the top of an otherwise empty page",
}


def wrap(text: str, width: float, fontname: str, size: float) -> list[str]:
    """Greedy word wrap measured with the font PyMuPDF will actually draw."""
    lines: list[str] = []
    cur = ""
    for word in text.split():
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
        self.height = HEAD_LEAD + len(lines) * NOTE_LEAD + NOTE_GAP


def classify(rec: dict) -> str:
    if rec["category"] in OBJECTIVE_CATS:
        return "objective"
    if rec["id"] in DEFECT_IDS:
        return "defect"
    if rec["id"] in GROUNDED_IDS:
        return "grounded"
    return "our_standard"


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

    # Assign section, order, and a running number.
    sections = {
        "objective": [], "defect": [], "grounded": [], "our_standard": [],
    }
    for r in recs:
        sections[classify(r)].append(r)
    for k in sections:
        sections[k].sort(key=lambda r: (r["anchor"]["page"], r["anchor"]["rect"][1]))

    numbered: list[tuple[int, dict, str]] = []
    counter = 0
    for key in ("objective", "defect", "grounded", "our_standard"):
        for r in sections[key]:
            counter += 1
            numbered.append((counter, r, key))
    by_id = {r["id"]: (n, r, k) for n, r, k in numbered}

    # ---------------------------------------------------------------- cover --
    def text_page(title, blocks, footer=None):
        pg = out.new_page(width=SHEET_W, height=PAGE_H)
        y = 64.0
        pg.insert_text((56, y), title, fontname="hebo", fontsize=17)
        y += 12
        pg.draw_line(pymupdf.Point(56, y), pymupdf.Point(SHEET_W - 56, y),
                     color=(0.55, 0.55, 0.55), width=0.7)
        y += 26
        for kind, payload in blocks:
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
                c = CLASS[cls]["fill"]
                pg.draw_rect(pymupdf.Rect(56, y - 7.0, 64, y + 1.0), color=None, fill=c)
                pg.draw_rect(pymupdf.Rect(56, y - 7.0, 64, y + 1.0), color=(0.45, 0.45, 0.45), width=0.4)
                pg.insert_text((58.4, y - 0.6), str(n), fontname="hebo", fontsize=5.6)
                pg.insert_text((70, y), f"p{rec['anchor']['page']}", fontname="hebo", fontsize=7.4)
                g = GIST.get(rec["id"], rec["category"])
                pg.insert_text((96, y), g[:118], fontname="helv", fontsize=7.4)
                y += 11.4
        if footer:
            pg.insert_text((56, PAGE_H - 30), footer, fontname="helv", fontsize=7,
                           color=(0.42, 0.42, 0.42))
        return pg

    n_obj = len(sections["objective"])
    n_def = len(sections["defect"])
    n_gro = len(sections["grounded"])
    n_our = len(sections["our_standard"])
    n_pref = n_def + n_gro + n_our

    text_page(
        "Review notes \u2014 01 Musical Creativity with Perl",
        [
            ("p", "Every change recorded against the book, shown on the page it belongs to, "
                  "with its reason in the margin beside the words it is about. The reasons "
                  "are text in this file, so they copy, search and print."),
            ("rule", None),
            ("h", "What is in here"),
            ("big", (str(n_obj), "objective changes",
                     "A statement the book makes that its own code, table or usage contradicts. "
                     "Claim, fact, consistency, layout. Nothing here is a matter of taste.")),
            ("big", (str(n_pref), "preference changes",
                     "Style. All 23 carry the same label, but they are three different kinds, "
                     "separated below so they can be answered separately.")),
            ("rule", None),
            ("h", "The 23 preference changes, split"),
            ("big", (str(n_def), "defects, not preferences",
                     "Markup that was not stripped, two sentences joined by a comma, a "
                     "definition that defines nothing. Filed as style, but they belong with "
                     "the objective notes.")),
            ("big", (str(n_gro), "preferences with grounds",
                     "The reason rests on something outside our taste: the book's own usage "
                     "elsewhere, the book's own code, or the author's own published writing.")),
            ("big", (str(n_our), "our standard, not the book's",
                     "Measured, but measured against a standard we brought. This is the section "
                     "you can discard in one motion: nothing in it changes a fact.")),
        ],
        footer="Section 0 of 3 \u00b7 summary",
    )

    text_page(
        "Index of all 37 changes",
        [("p", "Objective first, then the preference changes in two parts. The number is the "
               "one on the page. A filled square in the left column is the class."),
         ("rule", None)]
        + [("idx", (n, r, k)) for n, r, k in numbered[:24]],
        footer="Index, continued overleaf",
    )
    text_page(
        "Index, continued",
        [("rule", None)] + [("idx", (n, r, k)) for n, r, k in numbered[24:]],
        footer="Section 0 of 3 \u00b7 index",
    )

    # ------------------------------------------------------- section sheets --
    SEC_TITLE = {
        "objective": "1 \u00b7 Objective changes",
        "defect": "2 \u00b7 Preference: the defects",
        "grounded": "2 \u00b7 Preference: with grounds",
        "our_standard": "3 \u00b7 Preference: our standard, not the book's",
    }
    SEC_INTRO = {
        "objective": (
            "These are the changes the book's own material requires. Each one names what the "
            "book says, what the code or the page actually does, and how that was measured. "
            "The nine claim records were reproduced by running the examples; the page 16 swing "
            "line exits 255 on every perl on this machine. The two layout records are questions "
            "with a definite answer \u2014 whether page 3 is blank on purpose, and whether page 19 "
            "is missing text."
        ),
        "defect": (
            "Four records filed as style, but they are defects. Two are production: the "
            "Markdown was not stripped, so bold markers print as asterisks in the table of "
            "contents and as doubled spaces in a paragraph on page 18. One is grammar: two "
            "sentences joined by a comma. One is a definition that defines nothing: "
            "\u201cbuilding harmonic progressions requires generating chord progressions\u201d. "
            "You can take these with the objective notes."
        ),
        "grounded": (
            "Five style changes whose reason rests outside our taste. Record 16 hands you your "
            "own sentence back: your perl.com article \u201cAdventures in Real-Time MIDI\u201d says "
            "\u201ca note is a little vector of a pitch (high or low) and a duration (long or short)\u201d, "
            "and the book inflates it. Two records point at the book's own usage in the same "
            "paragraph or the same sentence. Two point at the book's own material elsewhere: the "
            "duration names were introduced on page 7, and the code on the next line already uses "
            "sin()."
        ),
        "our_standard": (
            "Fourteen style changes where the reason is a measurement and the standard is ours. "
            "Each one is real: a 41-word sentence, a parenthesis that splits the sentence "
            "in two, three adjectives doing one adjective's work. What is not real is the "
            "authority. The book does not state a rule about sentence length, and no editor of "
            "yours set one. Take them or leave them; this is the set to throw away if you want "
            "the rest to stand on its own."
        ),
    }

    for key in ("objective", "defect", "grounded", "our_standard"):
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
                head = f"{n}  \u00b7  {CLASS[k]['label']}  \u00b7  {r['category']}"
                body = r.get("reason") or "(no reason recorded)"
                if r.get("kind") == "replace" and r.get("replacement"):
                    body += f"    Proposed: {r['replacement']}"
                elif r.get("kind") == "query":
                    body += "    No replacement proposed \u2014 this one is yours to settle."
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
                    fill = CLASS[nt.cls]["fill"]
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

    out.set_metadata({
        "title": "Review notes \u2014 01 Musical Creativity with Perl",
        "author": "Book Editor (Hermes)",
        "subject": "Every recorded change with its reason, beside the words it concerns",
    })
    out.save(out_path, deflate=True, garbage=3)
    return {"records": len(recs), "objective": n_obj, "defect": n_def,
            "grounded": n_gro, "our_standard": n_our, "pages": out.page_count}


def verify(store_path: Path, pdf_path: Path) -> int:
    """Read the finished file back and prove every reason is in it as text."""
    import re
    import unicodedata

    def norm(s: str) -> str:
        s = unicodedata.normalize("NFKD", s)
        s = s.replace("\u2019", "'").replace("\u2018", "'")
        s = s.replace("\u201c", '"').replace("\u201d", '"')
        s = s.replace("\u2014", "-").replace("\u2013", "-")
        return re.sub(r"\s+", " ", s).strip().lower()

    recs = json.loads(store_path.read_text())["changes"]
    doc = pymupdf.open(pdf_path)
    flat = norm(" ".join(p.get_text() for p in doc))
    bad = []
    for r in recs:
        # the reason's first 70 characters must appear; a wrapped line may break
        # at any space, so compare on a whitespace-free key too
        key = norm(r["reason"])[:70]
        if key not in flat:
            squeeze = re.sub(r"\W", "", key)
            if squeeze not in re.sub(r"\W", "", flat):
                bad.append(r["id"])
    print(f"pages           : {doc.page_count}")
    print(f"reasons found   : {len(recs) - len(bad)}/{len(recs)}")
    if bad:
        print("MISSING         :", bad)
        return 1
    print("VERIFIED        : every reason is extractable text in the file")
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
