"""The prose scan: where the house writing shapes appear in the book's own words.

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

What this module does, and what it leaves alone. It finds the lines where a shape
from one of our lists appears and hands them over with the words that matched. A
match is a candidate, not a finding: the lists are ours, the book is the author's,
and whether a given line reads better without its "deeply" is a question about a
sentence rather than about a pattern. So the scan produces no verdict, no score
and no threshold. It counts, because a rate per thousand words is a fact, and it
leaves the reading to whoever opens the list.

The one thing it does decide is what counts as prose. A line of Perl, a table row
and a heading are not sentences, and a quoted phrase is a mention rather than an
instance — a book that names a tell must not trip on its own text.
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

# (name, what the pattern matches, pattern). The name is the handle this shares
# with prose-lint and the ai-writing-tells skill; the middle field says what the
# list holds, so a reader who disagrees with the list can say so about a line
# rather than about a black box.
SHAPES = (
    ("reversal (not X, it's Y)",
     "a sentence that says what something is not and then says what it is",
     REVERSAL),
    ("selling comparison",
     "a sentence that measures one thing against another",
     SELLING_COMPARISON),
    ("elevated verb",
     "a verb from a fixed list, each with a shorter English counterpart",
     re.compile(r"\b(delve|leverage|utilize|utilise|harness|foster|streamline|unlock|embark|spearhead|navigate)\w*\b", re.I)),
    ("magic adverb",
     "an adverb from a fixed list, each intensifying rather than informing",
     re.compile(r"\b(quietly|deeply|fundamentally|remarkably|arguably|seamlessly|effortlessly|truly|simply)\b", re.I)),
    ("hedged aside",
     "a phrase from a fixed list that announces a point before making it",
     re.compile(r"\b(it'?s worth noting|it bears mentioning|importantly|interestingly|notably|certainly)\b", re.I)),
    ("abstraction noun",
     "a noun from a fixed list that names a feeling about a field rather than a thing in it",
     re.compile(r"\b(tapestry|landscape|realm|journey|ecosystem|paradigm|synergy|world of)\b", re.I)),
    ("padding adjective",
     "an adjective from a fixed list, each praising rather than describing",
     re.compile(r"\b(robust|comprehensive|holistic|seamless|powerful|innovative)\b", re.I)),
    ("empty superlative",
     "a superlative from a fixed list, none of which carries a measurement",
     re.compile(r"\b(game-changing|cutting-edge|state-of-the-art|revolutionary|best-in-class)\b", re.I)),
    ("serves-as dodge",
     "a phrase from a fixed list that puts a distance between a thing and what it does",
     re.compile(r"\b(serves as|stands as|represents)\b", re.I)),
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
class Candidate:
    """A line where one of our shapes appears, with the words that matched.

    It carries no verdict. `matched` is there so a reader can see what tripped
    the pattern and disagree with it on the evidence.
    """

    page: int
    line: str
    shape: str
    matched: str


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
    candidates: tuple[Candidate, ...]
    shape: SentenceShape
    counts: dict[str, int] = field(default_factory=dict)

    def rate(self, shape: str) -> float:
        """Lines carrying this shape per 1,000 words of prose."""
        return round(1000.0 * self.counts.get(shape, 0) / self.words, 2) if self.words else 0.0

    def by_shape(self) -> list[tuple[str, int, float]]:
        return sorted(
            ((shape, n, self.rate(shape)) for shape, n in self.counts.items()),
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
    """List the lines where one of our shapes appears, and measure sentence shape.

    The list is a reading aid. Nothing here decides that a line should change.
    """
    candidates: list[Candidate] = []
    prose_lines: list[str] = []
    for page in book.pages:
        for raw in page.text.splitlines():
            if not is_prose(raw):
                continue
            line = raw.strip()
            prose_lines.append(line)
            scrubbed = QUOTED.sub(" ", line)
            for shape, _what, pattern in SHAPES:
                found = pattern.search(scrubbed)
                if found:
                    candidates.append(Candidate(page.number, line, shape, found.group(0)))

    counts: dict[str, int] = {}
    for c in candidates:
        counts[c.shape] = counts.get(c.shape, 0) + 1
    prose = " ".join(prose_lines)
    shape = sentence_shape(prose)
    return StyleReport(words=shape.words, candidates=tuple(candidates), shape=shape, counts=counts)
