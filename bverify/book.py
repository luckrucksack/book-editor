"""Read the book, and nothing but read it.

The PDF is opened read-only and its text layer is pulled page by page. The
source is the copy the book's own README names as canonical — the file in iCloud
Drive — falling back to the committed copy under `book/source/`. The page number
is carried through everything, because a finding is only useful if it points at
the page a reader can turn to.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .model import VerifierError

ICLOUD_SOURCE = (
    Path.home()
    / "Library/Mobile Documents/com~apple~CloudDocs/01 Musical Creativity with Perl.pdf"
)
REPO_SOURCE = Path("book/source/01 Musical Creativity with Perl.pdf")
# The book's own README pins the file by hash; a different file is a different book.
EXPECTED_SHA256 = "e9847d2754f41650bf5ec595432b70da4f4a273b500346df0faa5b0fc1e95321"


@dataclass(frozen=True, slots=True)
class Page:
    number: int  # 1-based, as printed in the book
    text: str


@dataclass(frozen=True, slots=True)
class Book:
    path: Path
    sha256: str
    pages: tuple[Page, ...]

    @property
    def text(self) -> str:
        return "\n".join(f"===== PAGE {p.number} =====\n{p.text}" for p in self.pages)

    def page(self, number: int) -> Page:
        return self.pages[number - 1]


def locate(repo: Path | None = None, given: str | Path | None = None) -> Path:
    """The PDF to read: the one named, else iCloud, else the committed copy."""
    if given:
        path = Path(given).expanduser()
        if not path.exists():
            raise VerifierError(f"no such file: {path}")
        return path
    if ICLOUD_SOURCE.exists():
        return ICLOUD_SOURCE
    repo = repo or Path(__file__).resolve().parent.parent
    candidate = repo / REPO_SOURCE
    if candidate.exists():
        return candidate
    raise VerifierError(
        f"book not found: neither {ICLOUD_SOURCE} nor {candidate} exists. "
        "Pass --source /path/to/book.pdf"
    )


def open_book(path: Path | None = None, *, repo: Path | None = None, check_hash: bool = True) -> Book:
    """Read the PDF's text layer. Read-only; the file is never opened for writing."""
    import hashlib

    import pymupdf

    path = path or locate(repo)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if check_hash and digest != EXPECTED_SHA256:
        raise VerifierError(
            f"{path} is not the book this package was written against.\n"
            f"  expected sha256 {EXPECTED_SHA256}\n"
            f"  found    sha256 {digest}\n"
            "Every claim's page number would be wrong, so nothing is checked."
        )
    doc = pymupdf.open(path)
    try:
        pages = tuple(Page(number=i, text=page.get_text()) for i, page in enumerate(doc, 1))
    finally:
        doc.close()
    return Book(path=path, sha256=digest, pages=pages)
