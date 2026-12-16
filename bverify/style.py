"""The prose scan: the house writing rules, applied to the book's own words.

Chris keeps a set of writing rules in Hermes, and they apply to this book's prose
as much as to a chat reply. The two that matter here are the negative-parallelism
ban — "it's not X, it's Y", in every variant — and the advert register: elevated
verbs, magic adverbs, abstraction nouns, padding adjectives, empty superlatives.
Both are written down in `fleet-rules.md` and in the `ai-writing-tells` skill, and
the mechanical half of the first one is `~/.hermes/bin/prose-lint`.

This module carries its own implementation rather than shelling out to that
script, for two reasons. `prose-lint` is tuned for a chat reply: it gates the
closing aphorism on the reply's last line and treats a bold-label line as a tell,
neither of which means anything in a book with a glossary. And a repo that
depends on a file in someone's `~/.hermes/bin` is not reproducible.

Two deliberate limits, both from the skill's own doctrine. Every rule here is a
rate budget, not a ban: a construction that does real work in a sentence stays.
And the scan reports; it does not score. A machine cannot tell a whole short
sentence from a fragment, so fragments are measured and left to the eye rather
than ruled on.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .book import Book

# The negative-parallelism family, one construction in four shapes. The patterns
# are the ones proven in prose-lint, kept verbatim so the two checkers agree.
REVERSAL = re.compile(
    r"\b(?:is|are|was|were|do|does|did)n'?t\b[^.;:!?]{0,80}?(?:,\s*|\s+[—–]\s+)(?:it|that|this|they)'?s\b"
    r"|\bnot\b[^.;:!?]{0,80}?(?:,\s*|\s+[—–]\s+)(?:it|that|this|they)'?s\b"
    r"|\bnot\s+(?:just|only|merely|simply)\b[^.!?]{0,90}?(?:\bbut\b|;|,\s*(?:it|that|they|this)\b)"
    r"|\bnot\s+(?:because|about|that)\b[^.;:!?]{0,100}?\b(?:but|it'?s|that'?s)\b"
    r"|\bisn'?t\s+about\b[^.;:!?]{0,80}?\bit'?s\s+about\b"
    r"|\bthe\s+(?:point|problem|thing|issue|question|news)\s+(?:isn'?t|is\s+not)\b"
    r"[^;!?]{0,100}?(?:it'?s|that'?s|[—–]|,)",
    re.I,
)
SELLING_COMPARISON = re.compile(r"\b(?:than|unlike)\s+(?:the|what)\s+(?:one|you|we)\b", re.I)

LEXICAL = (
    ("elevated verb", re.compile(
        r"\b(delve|leverage|utilize|utilise|harness|foster|streamline|unlock|embark|spearhead|navigate)\w*\b", re.I),
     "prefer the shortest true word"),
    ("magic adverb", re.compile(
        r"\b(quietly|deeply|fundamentally|remarkably|arguably|seamlessly|effortlessly|truly|simply)\b", re.I),
     "if the sentence means the same without it, cut it"),
    ("hedged aside", re.compile(
        r"\b(it'?s worth noting|it bears mentioning|importantly|interestingly|notably|certainly)\b", re.I),
     "state the point, do not announce it"),
    ("abstraction noun", re.compile(
        r"\b(tapestry|landscape|realm|journey|ecosystem|paradigm|synergy|world of)\b", re.I),
     "name the thing"),
    ("padding adjective", re.compile(
        r"\b(robust|comprehensive|holistic|seamless|powerful|innovative)\b", re.I),
     "the adjective is doing the describing the sentence should do"),
    ("empty superlative", re.compile(
        r"\b(game-changing|cutting-edge|state-of-the-art|revolutionary|best-in-class)\b", re.I),
     "show the thing; let the reader judge"),
    ("serves-as dodge", re.compile(r"\b(serves as|stands as|represents)\b", re.I),
     "say what it does"),
)

# Quoted spans are mentions, not instances: a book that names a tell must not
# trip on its own text.
QUOTED = re.compile(r'"[^"\n]*"|“[^”\n]*”|`[^`\n]*`')
CODE_SHAPES = re.compile(
    r"^\s*(use|my|our|sub|for|if|else|elsif|while|print|printf|return|require|package)\b"
    r"|^\s*[\$\@\%\}]|->|qw\(|=>|\bqw\b"
)
TABLE_ROW = re.compile(r"^[^,]{1,24}(,[^,\s]{1,24}){3,}$")


@dataclass(frozen=True, slots=True)
class Hit:
    page: int
    line: str
    tell: str
    why: str


@dataclass(frozen=True, slots=True)
class SentenceShape:
    """How varied the sentences are, measured rather than judged."""

    sentences: int
    words: int
    mean_words: float
    shortest: int
    longest: int
    stdev: float
    short_share: float  # fraction of sentences of five words or fewer


@dataclass(frozen=True, slots=True)
class StyleReport:
    words: int
    hits: tuple[Hit, ...]
    shape: SentenceShape
    counts: dict[str, int] = field(default_factory=dict)

    def rate(self, tell: str) -> float:
        """Hits of one tell per 1,000 words."""
        return round(1000.0 * self.counts.get(tell, 0) / self.words, 2) if self.words else 0.0

    def by_tell(self) -> list[tuple[str, int, float]]:
        return sorted(
            ((tell, n, self.rate(tell)) for tell, n in self.counts.items()),
            key=lambda row: -row[1],
        )


def is_prose(line: str) -> bool:
    """A line worth scanning: not code, not a table row, not a heading."""
    stripped = line.strip()
    if len(stripped) < 12 or CODE_SHAPES.search(stripped) or TABLE_ROW.match(stripped):
        return False
    if stripped.startswith(("|", "#", "●")):
        return False
    return len(re.findall(r"[A-Za-z]{3,}", stripped)) >= 4


def sentence_shape(text: str) -> SentenceShape:
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
    lengths = [len(re.findall(r"[\w'’-]+", s)) for s in sentences]
    if not lengths:
        return SentenceShape(0, 0, 0.0, 0, 0, 0.0, 0.0)
    mean = sum(lengths) / len(lengths)
    variance = sum((n - mean) ** 2 for n in lengths) / len(lengths)
    short = sum(1 for n in lengths if n <= 5)
    return SentenceShape(
        sentences=len(lengths),
        words=sum(lengths),
        mean_words=round(mean, 1),
        shortest=min(lengths),
        longest=max(lengths),
        stdev=round(variance**0.5, 1),
        short_share=round(short / len(lengths), 3),
    )


def scan(book: Book) -> StyleReport:
    """Scan the book's prose for the house tells, and measure its sentence shape."""
    hits: list[Hit] = []
    prose_lines: list[str] = []
    for page in book.pages:
        for raw in page.text.splitlines():
            if not is_prose(raw):
                continue
            prose_lines.append(raw.strip())
            scrubbed = QUOTED.sub(" ", raw.strip())
            if REVERSAL.search(scrubbed):
                hits.append(Hit(page.number, raw.strip(), "reversal (not X, it's Y)",
                                "say the fact once; describe the thing by its own attributes"))
            if SELLING_COMPARISON.search(scrubbed):
                hits.append(Hit(page.number, raw.strip(), "selling comparison",
                                "state the measurement, not the comparison"))
            for tell, pattern, why in LEXICAL:
                if pattern.search(scrubbed):
                    hits.append(Hit(page.number, raw.strip(), tell, why))

    counts: dict[str, int] = {}
    for hit in hits:
        counts[hit.tell] = counts.get(hit.tell, 0) + 1
    prose = " ".join(prose_lines)
    shape = sentence_shape(prose)
    return StyleReport(words=shape.words, hits=tuple(hits), shape=shape, counts=counts)
