"""The inventory: what the book depends on and what it claims, before any verdict.

Three questions are answered here, all by reading the text rather than by
guessing:

1. Which modules does the book's code load, and which of them are installed?
2. Which lines carry a number a verifier could check?
3. Which note-naming convention does the book use? This has to come first,
   because the same MIDI number names two different notes under the two
   conventions in circulation — middle C is 60 under one and 60 is C3 under the
   other. The convention is read from the book's own sentences, not assumed.
"""

from __future__ import annotations

import re
import subprocess
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .book import Book

# A code line the book presents as runnable starts with a shebang-free `use`.
USE_RE = re.compile(r"^\s*use\s+(?P<module>[A-Za-z_][\w:]*(?:::\w+)*)\s*(?P<args>[^;]*);", re.M)
# Import lists: `use Foo qw(a b c);` or `use Foo ();` (an explicit no-import).
IMPORT_RE = re.compile(r"qw\(\s*(?P<names>[^)]*)\)|\(\s*\)")
# A comment starts at a `#` that no letter precedes, so the note name `C#` is not
# mistaken for one. Both whole-line and trailing comments are captured: the
# book states most of its expected results as a trailing comment on the call.
COMMENT_RE = re.compile(r"(?<![A-Za-z])#\s*(?P<body>\S.*)$", re.M)

# A prose line is a candidate claim when it carries a number next to a music word.
MUSIC_WORD = re.compile(
    r"\b(midi|semitone|semitones|ppq|ppqn|tick|ticks|hz|hertz|octave|interval|"
    r"scale|chord|triad|note|notes|pitch|pitches|velocity|channel|channels|"
    r"cc\d|swing|gate|tempo|bpm|quarte?r|eighth|sixteenth|whole|half|bar|beat|"
    r"measure|degree|root|third|fifth|tritone|step|steps)\b",
    re.I,
)
NUMBER = re.compile(r"\d")

# The book states its convention in a handful of sentences. These patterns pull
# them out so the choice is quoted evidence, not a default.
CONVENTION_PATTERNS = (
    (re.compile(r"Middle C is MIDI pitch number (?P<midi>\d+)", re.I),
     "states middle C's MIDI number"),
    (re.compile(r"Middle C \(C4\) is pitch number (?P<midi>\d+)", re.I),
     "states middle C is C4 at that MIDI number"),
    (re.compile(r"pitches (?P<a>\d+) \((?P<name>[A-G]#?b?\d)\), (?P<b>\d+) \((?P<name2>[A-G]#?b?\d)\), and (?P<c>\d+) \((?P<name3>[A-G]#?b?\d)\)", re.I),
     "spells a triad with note names and numbers"),
    (re.compile(r"concert pitch A4 = (?P<hz>\d+(?:\.\d+)?) Hz", re.I),
     "states A4's frequency"),
)


@dataclass(frozen=True, slots=True)
class Convention:
    """Which note-naming system the book uses, with the quotes that show it."""

    name: str
    middle_c_midi: int
    middle_c_name: str
    a4_hz: float
    evidence: tuple[str, ...]

    def as_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class UseStatement:
    module: str
    imports: tuple[str, ...]
    page: int
    line: str
    installed: bool
    detail: str


@dataclass(frozen=True, slots=True)
class NumericClaim:
    page: int
    line: str
    numbers: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Inventory:
    source: str
    sha256: str
    pages: int
    convention: Convention
    uses: tuple[UseStatement, ...]
    code_comments: tuple[NumericClaim, ...]
    prose_claims: tuple[NumericClaim, ...]
    external_tools: dict[str, int] = field(default_factory=dict)

    def as_dict(self) -> dict:
        return {
            "source": self.source,
            "sha256": self.sha256,
            "pages": self.pages,
            "convention": self.convention.as_dict(),
            "uses": [asdict(u) for u in self.uses],
            "code_comments": [asdict(c) for c in self.code_comments],
            "prose_claims": [asdict(c) for c in self.prose_claims],
            "external_tools": self.external_tools,
        }


def _iter_lines(book: Book):
    for page in book.pages:
        for raw in page.text.splitlines():
            line = raw.strip()
            if line:
                yield page.number, line


def module_installed(module: str) -> tuple[bool, str]:
    """Ask perl whether it can load this module, and what it said.

    The probe runs with the book's own lib on `PERL5LIB`, because that is the
    Perl the examples actually run under here. Probing the bare system perl would
    report every module missing while the code runs perfectly.
    """
    from .perl import perl_env

    proc = subprocess.run(
        ["perl", "-M" + module, "-e", "1"],
        capture_output=True,
        text=True,
        timeout=30,
        env=perl_env(),
    )
    if proc.returncode == 0:
        return True, "loads under perl with the book's module lib"
    first = (proc.stderr.strip().splitlines() or ["failed to load"])[0]
    return False, first


def find_uses(book: Book, *, probe: bool = True) -> tuple[UseStatement, ...]:
    """Every `use` the book's code blocks contain, deduplicated by module."""
    seen: dict[str, UseStatement] = {}
    for page in book.pages:
        for match in USE_RE.finditer(page.text):
            module = match.group("module")
            args = match.group("args").strip()
            names: tuple[str, ...] = ()
            import_match = IMPORT_RE.search(args)
            if import_match and import_match.group("names") is not None:
                names = tuple(import_match.group("names").split())
            installed, detail = module_installed(module) if probe else (False, "not probed")
            statement = UseStatement(
                module=module,
                imports=names,
                page=page.number,
                line=match.group(0).strip(),
                installed=installed,
                detail=detail,
            )
            # Keep the first sighting; note it if a later page imports more.
            if module in seen:
                merged = tuple(sorted(set(seen[module].imports) | set(names)))
                statement = UseStatement(
                    module=module,
                    imports=merged,
                    page=seen[module].page,
                    line=seen[module].line,
                    installed=installed,
                    detail=detail,
                )
            seen[module] = statement
    return tuple(seen.values())


def find_code_comments(book: Book) -> tuple[NumericClaim, ...]:
    """Code comments carrying a number: the book's stated results for its code."""
    found: list[NumericClaim] = []
    for page in book.pages:
        for match in COMMENT_RE.finditer(page.text):
            body = match.group("body").strip()
            if not NUMBER.search(body):
                continue
            found.append(
                NumericClaim(page=page.number, line=body, numbers=tuple(re.findall(r"-?\d+(?:\.\d+)?", body)))
            )
    return tuple(found)


# Contents lines, headings and the running head are structure, not claims. They
# carry numbers next to music words and would otherwise dominate the candidate
# list with entries like "● Chapter 1: Sound, Pitch, and Timing (15:28)".
STRUCTURE_RE = re.compile(
    r"^\s*(●|[•·]\s*)?(chapter|part|appendix|contents|glossary|preamble)\b"
    r"|\(\d{1,2}:\d{2}\)\s*$"
    r"|^\s*[A-Z][A-Za-z ,'&-]{0,60}\s+\d{1,2}\s*$",
    re.I,
)


def find_prose_claims(book: Book) -> tuple[NumericClaim, ...]:
    """Prose lines that put a number next to a music word.

    This is a lead list, not the claim corpus: it shows every sentence worth a
    human's look, and the claims that get verified are written out by hand in
    `corpus.py` with the inputs a verifier needs.
    """
    found: list[NumericClaim] = []
    for page_number, line in _iter_lines(book):
        if line.startswith(("#", "use ", "my ", "sub ", "$", "@", "%", "}", "{")):
            continue
        if STRUCTURE_RE.search(line):
            continue
        if not (NUMBER.search(line) and MUSIC_WORD.search(line)):
            continue
        found.append(
            NumericClaim(page=page_number, line=line, numbers=tuple(re.findall(r"-?\d+(?:\.\d+)?", line)))
        )
    return tuple(found)


def detect_convention(book: Book) -> Convention:
    """Read the book's note-naming convention out of its own sentences."""
    evidence: list[str] = []
    middle_c_midi: int | None = None
    middle_c_name = "C4"
    a4_hz: float | None = None
    name_hits: list[str] = []

    for page in book.pages:
        for pattern, note in CONVENTION_PATTERNS:
            for match in pattern.finditer(page.text):
                quote = match.group(0).strip()
                if quote not in evidence:
                    evidence.append(quote)
                groups = match.groupdict()
                if groups.get("midi"):
                    middle_c_midi = int(groups["midi"])
                if groups.get("hz"):
                    a4_hz = float(groups["hz"])
                for key in ("name", "name2", "name3"):
                    if groups.get(key):
                        name_hits.append(groups[key])

    if middle_c_midi is None:
        raise ValueError(
            "the book never states middle C's MIDI number; the convention cannot be read from it"
        )
    if a4_hz is None:
        a4_hz = 440.0

    # The note names attached to the triad, if present, are the second witness.
    octave_witness = ""
    if name_hits:
        octave_witness = " note names " + "/".join(name_hits)
    c_name = next((n for n in name_hits if n.upper().startswith("C")), "C4")
    middle_c_name = c_name

    name = (
        f"scientific pitch notation: middle C = {middle_c_name} = MIDI {middle_c_midi}, "
        f"A4 = {a4_hz:g} Hz"
    )
    return Convention(
        name=name,
        middle_c_midi=middle_c_midi,
        middle_c_name=middle_c_name,
        a4_hz=a4_hz,
        evidence=tuple(evidence),
    )


TOOL_WORDS = ("timidity", "fluidsynth", "ffmpeg", "libmp3lame", "sf2", "fluidr3_gm")


def count_tools(book: Book) -> dict[str, int]:
    text = book.text.lower()
    return {tool: text.count(tool) for tool in TOOL_WORDS if text.count(tool)}


def build_inventory(book: Book, *, probe: bool = True) -> Inventory:
    return Inventory(
        source=str(book.path),
        sha256=book.sha256,
        pages=len(book.pages),
        convention=detect_convention(book),
        uses=find_uses(book, probe=probe),
        code_comments=find_code_comments(book),
        prose_claims=find_prose_claims(book),
        external_tools=count_tools(book),
    )


def missing_modules(inventory: Inventory) -> tuple[UseStatement, ...]:
    return tuple(u for u in inventory.uses if not u.installed)


def repo_root() -> Path:
    return Path(__file__).resolve().parent.parent


def summarize(data: Inventory) -> str:
    """The inventory as the lines a person reads, not the file that gets written."""
    missing = missing_modules(data)
    lines = [
        f"book: {data.source}",
        f"sha256: {data.sha256}",
        f"pages: {data.pages}",
        "",
        f"convention: {data.convention.name} — middle C is {data.convention.middle_c_name} "
        f"= MIDI {data.convention.middle_c_midi}, A4 = {data.convention.a4_hz:g} Hz",
    ]
    lines += [f"  evidence: {quote}" for quote in data.convention.evidence]
    lines += ["", f"modules: {len(data.uses) - len(missing)} of {len(data.uses)} load"]
    lines += [
        f"  {u.module} [{', '.join(u.imports) or 'no imports'}] — {u.detail}" for u in data.uses
    ]
    lines += [
        "",
        f"numeric code comments: {len(data.code_comments)}",
        f"prose candidates: {len(data.prose_claims)}",
        "external tools named: "
        + ", ".join(f"{tool} x{n}" for tool, n in sorted(data.external_tools.items())),
    ]
    return "\n".join(lines)
