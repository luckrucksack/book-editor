#!/usr/bin/env python3
"""Render the review state of the book as three PDFs.

    original-changes-marked.pdf        the book as printed, every anchored change in yellow
    corrected-corrections-marked.pdf   every replacement applied in place, in yellow
    corrected-clean.pdf                the same corrections, no highlights and no annotations

The anchors in book/review/changes.json are word rectangles taken from the source
PDF itself, so all three files are drawn onto the original pages. A correction is
written where the words it replaces sit, in the same font and size, so page breaks,
code blocks, tables and figures stay exactly as the author set them.

Two shapes of change, two ways of drawing them:

* an anchor inside one printed line (a word, a phrase, a line of code) is written
  straight over the words it replaces, keeping any leading indent;
* an anchor running across several printed lines takes its whole paragraph with it:
  the paragraph's lines are laid out again at the same left edge, the same baselines
  and the same font, with every anchored sentence swapped for its replacement.
  Records that share lines are laid out together, so two rewritten sentences in one
  paragraph cannot land on top of each other. A paragraph that grows may use the
  spacing below it; the font is never shrunk.

Records of kind "query" are questions about the text, not edits. They are marked in
the first PDF and change nothing in the corrected ones.
"""
from __future__ import annotations

import argparse
import collections
import json
from dataclasses import dataclass, field
from pathlib import Path

import pymupdf

HIGHLIGHT = (1.0, 0.9, 0.0)
LINE_TOLERANCE = 4.0
# The text column of the book: 612pt page, 36pt margins.
COL_LEFT = 36.0
COL_RIGHT = 578.0
DEFAULT_SIZE = 11.0
DEFAULT_PITCH = 14.55
PARAGRAPH_GAP = 24.0

# The book is set in Arial and Courier New. PyMuPDF can draw the metrically
# equivalent base-14 faces without embedding anything.
FACE = {
    "ArialMT": "helv",
    "Arial-BoldMT": "hebo",
    "Arial-ItalicMT": "heit",
    "Arial-BoldItalicMT": "hebi",
    "CourierNew": "cour",
    "CourierNew-Bold": "cobo",
    "CourierNewPSMT": "cour",
    "CourierNewPS-BoldMT": "cobo",
}
DEFAULT_FACE = "helv"


@dataclass
class Line:
    """One printed line of the source page."""
    y0: float
    x0: float
    x1: float
    text: str
    font: str
    size: float
    ascender: float
    words: list[tuple[float, float, str]] = field(default_factory=list)

    @property
    def baseline(self) -> float:
        return self.y0 + self.ascender * self.size


@dataclass
class Written:
    """One line of text to draw, at an explicit baseline."""
    text: str
    font: str
    size: float
    x: float
    baseline: float
    width: float


@dataclass
class Plan:
    """What to redact and what to write for one record or paragraph."""
    redactions: list[pymupdf.Rect]
    written: list[Written]
    mark: pymupdf.Rect | None
    mode: str = ""


def rect_of(boxes: list[list[float]]) -> pymupdf.Rect:
    return pymupdf.Rect(
        min(b[0] for b in boxes),
        min(b[1] for b in boxes),
        max(b[2] for b in boxes),
        max(b[3] for b in boxes),
    )


def anchor_lines(boxes: list[list[float]]) -> list[list[list[float]]]:
    """Group an anchor's word rectangles into the printed lines they sit on."""
    lines: list[list[list[float]]] = []
    for box in sorted(boxes, key=lambda b: (round(b[1], 1), b[0])):
        if lines:
            previous = lines[-1][-1]
            if abs((box[1] + box[3]) / 2 - (previous[1] + previous[3]) / 2) <= LINE_TOLERANCE:
                lines[-1].append(box)
                continue
        lines.append([box])
    return lines


def load_lines(page: pymupdf.Page) -> list[Line]:
    """Every printed line of the page, top to bottom, with its words."""
    words = [(w[0], w[1], w[2], w[3], w[4]) for w in page.get_text("words")]
    lines: list[Line] = []
    for block in page.get_text("dict")["blocks"]:
        for raw in block.get("lines", []):
            spans = raw["spans"]
            text = "".join(s["text"] for s in spans)
            if not text.strip():
                continue
            vote: collections.Counter[str] = collections.Counter()
            for s in spans:
                vote[s["font"]] += len(s["text"].strip())
            line = Line(
                y0=raw["bbox"][1], x0=raw["bbox"][0], x1=raw["bbox"][2], text=text,
                font=vote.most_common(1)[0][0],
                size=round(sorted(s["size"] for s in spans)[len(spans) // 2], 2),
                ascender=spans[0]["ascender"],
            )
            line.words = sorted((wx0, wx1, wt) for wx0, wy0, wx1, _wy1, wt in words
                                if abs(wy0 - line.y0) < 3)
            lines.append(line)
    lines.sort(key=lambda ln: ln.y0)
    return lines


def face_size_ascender(lines: list[Line], rect: pymupdf.Rect) -> tuple[str, float, float]:
    """The font, size and ascender used where the anchor sits."""
    vote: collections.Counter[str] = collections.Counter()
    sizes = []
    ascender = 0.905
    for line in lines:
        if pymupdf.Rect(line.x0, line.y0, line.x1, line.y0 + line.size * 1.2).intersects(rect):
            vote[line.font] += len(line.text.strip())
            sizes.append(line.size)
            ascender = line.ascender
    name = vote.most_common(1)[0][0] if vote else ""
    size = round(sorted(sizes)[len(sizes) // 2], 2) if sizes else DEFAULT_SIZE
    return FACE.get(name, DEFAULT_FACE), size, ascender


def wrap(text: str, font: pymupdf.Font, size: float, width: float) -> list[str]:
    lines: list[str] = []
    current = ""
    for word in text.split(" "):
        candidate = word if not current else current + " " + word
        if current and font.text_length(candidate, size) > width:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current or not lines:
        lines.append(current)
    return lines


def line_rect(line: Line) -> pymupdf.Rect:
    return pymupdf.Rect(line.x0, line.y0, line.x1, line.y0 + line.size * 1.2)


def plan_inline(lines: list[Line], change: dict) -> Plan:
    """An anchor inside one printed line: write over the words it replaces."""
    boxes = change["anchor"]["boxes"]
    rect = rect_of(boxes)
    face, size, ascender = face_size_ascender(lines, rect)
    font = pymupdf.Font(face)
    text = change["replacement"]
    indent = text[: len(text) - len(text.lstrip(" "))]
    x = max(COL_LEFT, rect.x0 - font.text_length(indent, size))
    baseline = rect.y0 + ascender * size
    written = [Written(text, face, size, x, baseline, font.text_length(text, size))]
    return Plan([pymupdf.Rect(b) for b in boxes], written, rect, mode="inline")


def plan_paragraph(lines: list[Line], group: list[Line], records: list[dict]) -> Plan:
    """An anchor across lines: lay the paragraph out again with it swapped."""
    text = ""
    starts: dict[tuple[float, float], tuple[int, str]] = {}
    for line in group:
        if text:
            text += " "
        body = line.text.rstrip()
        position = 0
        for wx0, _wx1, word in line.words:
            index = body.find(word, position)
            if index < 0:
                continue
            starts[(round(line.y0, 1), round(wx0, 1))] = (len(text) + index, word)
            position = index + len(word)
        text += body

    def locate(box: list[float]) -> tuple[int, str] | None:
        for (y0, x0), value in starts.items():
            if abs(y0 - box[1]) < 2.0 and abs(x0 - box[0]) < 2.0:
                return value
        return None

    edits = []
    for change in records:
        boxes = change["anchor"]["boxes"]
        first, last = locate(boxes[0]), locate(boxes[-1])
        if first is None or last is None:
            raise ValueError(f"{change['id']}: anchor words not found on the page")
        edits.append((first[0], last[0] + len(last[1]), change["replacement"], change["id"]))
    edits.sort(key=lambda e: (e[0], -e[1]))

    # An anchor nested inside another (a spacing fix inside a rewritten sentence)
    # is already carried by the outer replacement, so the outer edit stands alone.
    outer: list[tuple[int, int, str, str]] = []
    for start, end, replacement, cid in edits:
        if outer and start >= outer[-1][0] and end <= outer[-1][1]:
            if replacement not in outer[-1][2]:
                raise ValueError(f"{cid}: nested anchor not carried by {outer[-1][3]}")
            continue
        outer.append((start, end, replacement, cid))

    spliced = ""
    previous = 0
    for start, end, replacement, _cid in outer:
        spliced += text[previous:start] + replacement
        previous = end
    spliced += text[previous:]

    head = group[0]
    face, size, ascender = face_size_ascender(lines, line_rect(head))
    font = pymupdf.Font(face)
    pitch = DEFAULT_PITCH
    if len(group) > 1:
        pitch = (group[-1].y0 - group[0].y0) / (len(group) - 1)

    written = []
    for i, line_text in enumerate(wrap(spliced, font, size, COL_RIGHT - head.x0)):
        baseline = head.baseline + i * pitch
        written.append(Written(line_text, face, size, head.x0, baseline,
                               font.text_length(line_text, size)))

    redactions = [pymupdf.Rect(head.x0, ln.y0, COL_RIGHT, ln.y0 + ln.size * 1.2) for ln in group]
    mark = pymupdf.Rect(
        head.x0,
        min(w.baseline for w in written) - ascender * size,
        max(w.x + w.width for w in written),
        max(w.baseline for w in written) + (1 - ascender) * size,
    )
    return Plan(redactions, written, mark, mode=f"paragraph ({len(group)} lines in, {len(written)} out)")


def plan_page(page: pymupdf.Page, records: list[dict]) -> list[Plan]:
    """Work out the redactions and the text for every replacement on one page."""
    lines = load_lines(page)

    def index_of(y0: float) -> int:
        return min(range(len(lines)), key=lambda i: abs(lines[i].y0 - y0))

    touched: dict[int, list[dict]] = collections.defaultdict(list)
    record_indices: dict[str, list[int]] = {}
    for change in records:
        idxs = sorted({index_of(round(b[1], 1)) for b in change["anchor"]["boxes"]})
        record_indices[change["id"]] = idxs
        for i in idxs:
            touched[i].append(change)

    # Records on the same printed line, or on lines that touch, form one group.
    groups: list[list[int]] = []
    for i in sorted(touched):
        if groups and lines[i].y0 - lines[groups[-1][-1]].y0 <= PARAGRAPH_GAP:
            groups[-1].append(i)
        else:
            groups.append([i])

    group_of = {i: gi for gi, group in enumerate(groups) for i in group}
    for cid, idxs in record_indices.items():
        if len({group_of[i] for i in idxs}) != 1:
            raise ValueError(f"{cid}: anchor lines fall in separate paragraphs")

    plans: list[Plan] = []
    for group in groups:
        group_records: list[dict] = []
        for i in group:
            for change in touched[i]:
                if change not in group_records:
                    group_records.append(change)
        group_lines = [lines[i] for i in group]
        single = len(group_lines) == 1 and all(
            len(anchor_lines(c["anchor"]["boxes"])) == 1 for c in group_records
        )
        if single:
            for change in group_records:
                plans.append(plan_inline(lines, change))
        else:
            plans.append(plan_paragraph(lines, group_lines, group_records))
    return plans


def highlight(page: pymupdf.Page, rect: pymupdf.Rect) -> None:
    annot = page.add_highlight_annot(rect)
    annot.set_colors(stroke=HIGHLIGHT)
    annot.set_info(title="book-editor")
    annot.update()


def merge_boxes(boxes: list[list[float]]) -> list[pymupdf.Rect]:
    """One rectangle per printed line, so a marked phrase reads as one span.

    The anchors are per-word rectangles; drawn as they come they leave the
    spaces between words unmarked, which on a monospaced line reads as a row of
    loose blocks. Merging the boxes that share a line marks the phrase instead.
    """
    groups: list[list[list[float]]] = []
    for box in sorted(boxes, key=lambda b: (round(b[1], 1), b[0])):
        if groups and abs(box[1] - groups[-1][0][1]) <= LINE_TOLERANCE:
            groups[-1].append(box)
        else:
            groups.append([box])
    return [
        pymupdf.Rect(min(b[0] for b in g), min(b[1] for b in g),
                     max(b[2] for b in g), max(b[3] for b in g))
        for g in groups
    ]


def build_corrected(source: Path, records: list[dict], with_marks: bool) -> tuple[pymupdf.Document, list[tuple]]:
    """The book with every replacement applied, optionally with the corrections marked."""
    pristine = pymupdf.open(source)
    doc = pymupdf.open(source)
    by_page: dict[int, list[dict]] = collections.defaultdict(list)
    for change in records:
        if change["kind"] == "replace" and change.get("replacement") and change["anchor"]["boxes"]:
            by_page[change["page"] - 1].append(change)

    problems: list[tuple] = []
    for page_no, page_records in by_page.items():
        try:
            plans = plan_page(pristine[page_no], page_records)
        except ValueError as exc:
            problems.append((page_records[0]["id"], page_no + 1, str(exc)))
            continue
        for plan in plans:
            for w in plan.written:
                if w.x + w.width > COL_RIGHT + 1.0:
                    problems.append((page_records[0]["id"], page_no + 1,
                                     f"runs {w.x + w.width - COL_RIGHT:.1f}pt past the column"))
        page = doc[page_no]
        for plan in plans:
            for rect in plan.redactions:
                page.add_redact_annot(rect)
        page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE)
        for plan in plans:
            for w in plan.written:
                page.insert_text((w.x, w.baseline), w.text, fontname=w.font,
                                 fontsize=w.size, color=(0, 0, 0))
            if with_marks and plan.mark is not None:
                highlight(page, plan.mark)
    return doc, problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--store", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    args = parser.parse_args()

    records = json.loads(args.store.read_text())["changes"]
    args.out_dir.mkdir(parents=True, exist_ok=True)

    marked = 0
    unmarked = []
    original = pymupdf.open(args.source)
    for change in records:
        boxes = change["anchor"]["boxes"]
        if not boxes:
            unmarked.append((change["id"], change.get("reason", "")[:70]))
            continue
        page = original[change["page"] - 1]
        for box in merge_boxes(boxes):
            highlight(page, box)
        marked += 1

    corrected, problems = build_corrected(args.source, records, with_marks=True)
    clean, _ = build_corrected(args.source, records, with_marks=False)

    outputs = {
        "original-changes-marked.pdf": original,
        "corrected-corrections-marked.pdf": corrected,
        "corrected-clean.pdf": clean,
    }
    for name, doc in outputs.items():
        path = args.out_dir / name
        doc.save(path, garbage=3, deflate=True)
        annots = sum(1 for page in doc for _ in (page.annots() or []))
        print(f"{path}  {path.stat().st_size:,} bytes  {doc.page_count} pages  {annots} annotations")

    print(f"\nmarked in the original: {marked} of {len(records)} records")
    if unmarked:
        print(f"\nrecords with nothing to point at on the page ({len(unmarked)}):")
        for cid, reason in unmarked:
            print(f"  {cid}  {reason}")
    if problems:
        print(f"\nreplacements that did not sit cleanly ({len(problems)}):")
        for cid, page, problem in problems:
            print(f"  {cid}  page {page}  {problem}")
    else:
        print("\nno fit problems")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
