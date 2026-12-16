"""What the prose is made of, measured.

The point of this module is that the obvious version of it lies. A typeset PDF
breaks every sentence across several visual lines and sets section headings as
lines of their own, so a scanner that reads the extracted text as if it were a
text file counts headings as sentences, calls a Perl comment a Markdown heading,
and reports a paragraph length that is really a chapter. Measured against this
book, that naive scanner produced 41 Markdown headings that were code, a triad
rate of 24.6% that was mostly table of contents, and a mean paragraph of 968
words.

So the text is taken apart before anything is counted. Each layout block is
classified by which font carries its characters, its visual lines are joined back
into a paragraph, and headings, bullet items and glossary lines are set aside and
reported rather than counted. Only running prose is measured, every finding
carries the page it came from, and the words that were set aside are printed so
the split can be checked instead of trusted.

What it measures, and why these:

- The lexical tells, from the field guides. A hit is a lead, not a verdict: this
  book says "ensures" about constraints, which is the right verb for it, and it
  says "rather than" to contrast two real things.
- Nominalisation, the shape the style guide's R2 names: an abstract noun doing a
  verb's job, or a claim propped up by a hedge. This is the signature the
  peer-reviewed work points at, rather than the word lists.
- The triadic cadence, split into two kinds that a single count confuses. Three
  concrete things in a row is how a technical book enumerates. Three abstract
  qualities in a row is the machine cadence.
- Rhythm. Machine prose is even; people vary. A low spread against the mean is
  the structural version of the same tell.

Read-only: it opens the PDF, and writes nothing.
"""

from __future__ import annotations

import re
import statistics
from dataclasses import dataclass, field
from pathlib import Path

from .mupdf import pymupdf

MONOSPACED = 8  # PyMuPDF span flag bit for a monospaced font
FONT_HINTS = ("mono", "courier", "menlo", "consol", "andale", "lucid", "dejavu")

WORD = re.compile(r"[A-Za-z][A-Za-z'\-]*")
SENTENCE = re.compile(r"(?<=[.!?])\s+")
BULLET = re.compile(r"^\s*[●•·]")
TERMINAL = re.compile(r"[.!?:;]\s*$")
GLOSSARY = re.compile(r"^[A-Z][\w' \-]{2,40}\s*:\s")

LEXICAL: dict[str, str] = {
    "reversal: not just X but Y": r"\bnot (?:just|only)\b[^.]{0,60}?\bbut\b",
    "reversal: not X, it's Y": r"\bnot\b[^.]{0,30}?,\s*(?:it'?s|it is|this is|they'?re)\b",
    "contrast: rather than": r"\brather than\b",
    "the serves-as dodge": r"\bserves? (?:as|to)\b|\bstands as\b|\brepresents a\b",
    "hedged aside": r"\b(?:it'?s |is )worth (?:noting|mentioning|remembering)\b|\bit'?s important to (?:note|remember)\b",
    "summary adverb opener": r"\b(?:Ultimately|Overall|In conclusion|In summary)\b",
    "elevated filler verb": r"\b(?:delve|leverage|utilize|harness|foster|streamline|embark|spearhead)\b",
    "abstraction noun": r"\b(?:tapestry|realm of|rich landscape|paradigm|synergy|ecosystem)\b",
    "padding adjective": r"\b(?:robust|comprehensive|holistic|seamless|cutting-edge|state-of-the-art)\b",
    "empty superlative": r"\b(?:game-changing|revolutionary|best-in-class|world-class)\b",
    "technical verb, correct here": r"\b(?:ensur\w+|facilitat\w+)\b",
}

NOMINAL: dict[str, str] = {
    "requires/involves + gerund": r"\b(?:requires?|involves?|necessitates?|entails?)\s+\w+ing\b",
    "abstract noun as subject": r"^(?:The|A|An|Your|This|That)\s+\w+(?:tion|ment|ance|ence|ity|ness|ism)\b",
    "the X of the Y": r"\bthe \w+ of the \w+ of\b",
    "is capable of / allows for / plays a role": r"\b(?:is capable of|allows? for|is responsible for|serves to|plays a (?:key |vital |crucial )?role)\b",
    "with respect to / in terms of": r"\b(?:with respect to|in terms of|in the context of|when it comes to|as a means of)\b",
    "hedged predication": r"\bhas the potential to\b|\bcan be (?:seen|thought of) as\b|\bis (?:often|generally|typically) (?:considered|regarded)\b",
}

MARKDOWN: dict[str, str] = {
    "bold markers": r"\*\*[^*\n]+\*\*",
    "heading markers": r"(?m)^#{1,6}\s+\S",
    "bullet markers": r"(?m)^\s*[-*+]\s+\S",
    "inline code backticks": r"`[^`\n]+`",
    "link syntax": r"\[[^\]\n]+\]\([^)\n]+\)",
}

TRIAD = re.compile(
    r"\b([\w' \-]{2,45}),\s+([\w' \-]{2,45}),\s+(?:and|or)\s+([\w' \-]{2,45})", re.IGNORECASE
)

# An abstract item: its head word is a nominalisation, or a vague quality is doing
# the describing. Three of these in a row is the machine cadence.
NOMINALISING = re.compile(r"\w+(?:tion|ment|ance|ence|ity|ness|ism|ing)\b", re.IGNORECASE)
QUALITY = re.compile(
    r"\b(?:smart|creative|artistic|dynamic|expressive|intricate|elaborate|thoughtful|engaging|"
    r"powerful|robust|seamless|rich|deep|meaningful|layered|complex|subtle|nuanced)\b",
    re.IGNORECASE,
)


def _is_monospaced(span: dict) -> bool:
    if span.get("flags", 0) & MONOSPACED:
        return True
    return any(hint in span.get("font", "").lower() for hint in FONT_HINTS)


@dataclass
class Finding:
    label: str
    count: int
    per_1000: float
    specimens: list[str] = field(default_factory=list)


@dataclass
class ProseReport:
    source: Path
    pages: int
    prose_words: int
    code_words: int
    paragraphs_kept: int
    blocks_set_aside: int
    sentences: list[str]
    lexical: list[Finding]
    nominal: list[Finding]
    markdown: list[Finding]
    triads: list[tuple[int, str, str, str]]
    abstract_triads: list[tuple[int, str, str, str]]
    set_aside: list[tuple[int, str, str]]
    sentence_pages: list[int] = field(default_factory=list)

    @property
    def mean_sentence(self) -> float:
        lengths = [len(WORD.findall(s)) for s in self.sentences]
        return statistics.fmean(lengths) if lengths else 0.0

    @property
    def spread(self) -> float:
        lengths = [len(WORD.findall(s)) for s in self.sentences]
        return statistics.pstdev(lengths) if len(lengths) > 1 else 0.0

    @property
    def variety(self) -> float:
        """Spread over mean. Under 0.50 is even enough to read as a machine."""
        return self.spread / self.mean_sentence if self.mean_sentence else 0.0

    def lexical_total(self) -> int:
        return sum(f.count for f in self.lexical if "correct here" not in f.label)

    def long_sentences(self, over: int) -> list[tuple[int, int, str]]:
        """Sentences longer than `over` words, longest first, each with its page.

        The book's rhythm problem is a long tail rather than an even beat, so the
        useful half of the measurement is which sentences are carrying the tail.
        """
        out: list[tuple[int, int, str]] = []
        for index, sentence in enumerate(self.sentences):
            length = len(WORD.findall(sentence))
            if length <= over:
                continue
            page = self.sentence_pages[index] if index < len(self.sentence_pages) else 0
            out.append((page, length, sentence))
        return sorted(out, key=lambda row: -row[1])

    def line(self) -> str:
        return (
            f"{self.prose_words} prose words, {len(self.sentences)} sentences, "
            f"{self.lexical_total()} lexical tell(s), "
            f"{len(self.abstract_triads)} abstract triad(s)"
        )


def blocks(doc) -> tuple[list[tuple[int, str]], list[tuple[int, str]]]:
    """Prose and code, as paragraphs: each layout block's lines joined back up."""
    prose: list[tuple[int, str]] = []
    code: list[tuple[int, str]] = []
    for number, page in enumerate(doc, start=1):
        for block in page.get_text("dict")["blocks"]:
            if block.get("type") != 0:
                continue
            lines: list[str] = []
            mono = total = 0
            for line in block.get("lines", []):
                spans = [s for s in line.get("spans", []) if s.get("text", "").strip()]
                if not spans:
                    continue
                lines.append("".join(s["text"] for s in spans))
                for span in spans:
                    total += len(span["text"])
                    if _is_monospaced(span):
                        mono += len(span["text"])
            joined = re.sub(r"\s+", " ", " ".join(part.strip() for part in lines)).strip()
            if not joined:
                continue
            (code if total and mono / total > 0.6 else prose).append((number, joined))
    return prose, code


def _keep(block: str) -> tuple[bool, str]:
    count = len(WORD.findall(block))
    if count < 5:
        return False, "too short"
    if BULLET.match(block) or GLOSSARY.match(block):
        return False, "bullet or glossary"
    if count <= 14 and not TERMINAL.search(block):
        return False, "heading"
    return True, ""


def _abstract(item: str) -> bool:
    return bool(NOMINALISING.search(item) or QUALITY.search(item))


def scan(path: Path) -> ProseReport:
    doc = pymupdf.open(path)
    pages = doc.page_count
    prose_blocks, code_blocks = blocks(doc)
    doc.close()

    kept: list[tuple[int, str]] = []
    set_aside: list[tuple[int, str, str]] = []
    for number, block in prose_blocks:
        ok, why = _keep(block)
        if ok:
            kept.append((number, block))
        else:
            set_aside.append((number, why, block))

    # Join the kept paragraphs into one text, and remember which page every
    # character came from, so a finding can name the page it is on.
    text = ""
    page_of_char: list[int] = []
    for number, block in kept:
        if text:
            text += " "
            page_of_char.append(number)
        text += block
        page_of_char.extend([number] * len(block))

    def page_at(offset: int) -> int:
        return page_of_char[offset] if 0 <= offset < len(page_of_char) else 0

    prose_words = len(WORD.findall(text))
    code_words = sum(len(WORD.findall(b)) for _, b in code_blocks)
    per_1000 = prose_words / 1000.0 or 1.0

    sentences: list[str] = []
    sentence_pages: list[int] = []
    cursor = 0
    for chunk in SENTENCE.split(text):
        start = text.find(chunk, cursor)
        cursor = max(cursor, start + len(chunk))
        chunk = chunk.strip()
        if len(WORD.findall(chunk)) >= 3:
            sentences.append(chunk)
            sentence_pages.append(page_at(max(start, 0)))

    triads: list[tuple[int, str, str, str]] = []
    for match in TRIAD.finditer(text):
        first, second, third = (part.strip() for part in match.groups())
        triads.append((page_at(match.start()), first, second, third))
    abstract = [t for t in triads if all(_abstract(item) for item in t[1:])]

    def findings(table: dict[str, str]) -> list[Finding]:
        out: list[Finding] = []
        for label, pattern in table.items():
            specimens: list[str] = []
            count = 0
            for match in re.finditer(pattern, text, re.IGNORECASE):
                count += 1
                if len(specimens) < 3:
                    shown = " ".join(match.group(0).split())[:90]
                    specimens.append(f"p{page_at(match.start())} · {shown}")
            out.append(Finding(label, count, count / per_1000, specimens))
        return out

    return ProseReport(
        source=path,
        pages=pages,
        prose_words=prose_words,
        code_words=code_words,
        paragraphs_kept=len(kept),
        blocks_set_aside=len(set_aside),
        sentences=sentences,
        lexical=findings(LEXICAL),
        nominal=findings(NOMINAL),
        markdown=findings(MARKDOWN),
        triads=triads,
        abstract_triads=abstract,
        set_aside=set_aside,
        sentence_pages=sentence_pages,
    )


def render(report: ProseReport, verbose: bool = False, long_over: int | None = None) -> str:
    out: list[str] = []
    out.append(f"source              {report.source}")
    out.append(f"pages               {report.pages}")
    out.append(f"prose words         {report.prose_words}")
    out.append(f"code words          {report.code_words}   (set aside, never counted)")
    out.append(
        f"prose paragraphs    {report.paragraphs_kept} kept, {report.blocks_set_aside} set aside"
    )

    for title, table in (
        ("lexical tells, per 1,000 prose words", report.lexical),
        ("nominalisation, per 1,000 prose words", report.nominal),
    ):
        out.append("")
        out.append(title)
        for finding in sorted(table, key=lambda f: -f.count):
            out.append(f"  {finding.count:5d}  {finding.per_1000:6.2f}   {finding.label}")
            for specimen in finding.specimens:
                out.append(f"          {specimen}")

    out.append("")
    out.append("markdown that leaked into typeset prose")
    for finding in report.markdown:
        out.append(f"  {finding.count:5d}  {finding.per_1000:6.2f}   {finding.label}")

    lengths = [len(WORD.findall(s)) for s in report.sentences]
    out.append("")
    out.append("rhythm")
    out.append(f"  sentences           {len(report.sentences)}")
    out.append(f"  mean sentence       {report.mean_sentence:.1f} words")
    out.append(f"  spread              {report.spread:.1f} words")
    out.append(f"  variety             {report.variety:.2f}   (spread/mean; under 0.50 is even)")
    if lengths:
        out.append(f"  under 8 words       {sum(1 for n in lengths if n < 8) / len(lengths):.1%}")
        out.append(f"  over 30 words       {sum(1 for n in lengths if n > 30) / len(lengths):.1%}")

    out.append("")
    out.append("triads")
    out.append(f"  three items in a row      {len(report.triads)}")
    out.append(f"  of those, all abstract    {len(report.abstract_triads)}   (the machine cadence)")
    for page, first, second, third in report.abstract_triads[:8]:
        out.append(f"    · p{page}  {first}, {second}, and {third}")

    if long_over is not None:
        long = report.long_sentences(long_over)
        share = len(long) / len(report.sentences) if report.sentences else 0.0
        mean = statistics.fmean([row[1] for row in long]) if long else 0.0
        out.append("")
        out.append(f"long sentences, over {long_over} words")
        out.append(
            f"  {len(long)} of {len(report.sentences)} sentences, {share:.1%}, "
            f"mean {mean:.1f} words   (the rhythm problem is here)"
        )
        for page, length, sentence in long[:20]:
            out.append(f"    · p{page:<3d} {length:3d}w  {' '.join(sentence.split())[:108]}")

    if verbose:
        out.append("")
        out.append("set aside, so the split can be checked")
        for number, why, block in report.set_aside[:25]:
            out.append(f"  p{number:<3d} [{why}] {' '.join(block.split())[:90]}")

    return "\n".join(out)
