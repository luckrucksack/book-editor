"""Reading the PDF: opening it and measuring its text layer.

Everything here reads. Nothing in this module writes a file, so the only way a
book byte can leave is through the store.

Pages are not rendered here. The viewer renders the page it needs from the PDF,
at whatever resolution it wants; the ingest keeps coordinates in PDF points, so
the two never have to agree on a dpi.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

from .errors import BookError
from .mupdf import pymupdf

# A page holding fewer than this many characters of extractable text is not
# carrying prose, whatever the document claims.
EMPTY_PAGE_CHARS = 20


@dataclass(frozen=True)
class TextLayerReport:
    """The measured answer to "does this PDF have a text layer?"."""

    pages: int
    total_chars: int
    chars_per_page: tuple[int, ...]
    blank_pages: tuple[int, ...]
    scan_pages: tuple[int, ...]
    verdict: str  # "text-layer" | "partial" | "no-text-layer" | "scan"
    evidence: str

    @property
    def mean_chars(self) -> float:
        return self.total_chars / self.pages if self.pages else 0.0


# A page with no text and an image covering this much of it is a scan, not a
# blank page: the words are in the picture and only OCR will get them out.
SCAN_IMAGE_AREA = 0.5


def open_book(path: str | Path) -> pymupdf.Document:
    """Open the PDF, naming the fix when the file is not really here.

    An iCloud or Dropbox placeholder looks like a normal file to `ls` and
    refuses to open: it reports the size it will have and holds no blocks on
    disk. That reads as a corrupt PDF from inside a PDF library, so it is
    caught here and named.
    """
    p = Path(path).expanduser()
    if not p.exists():
        raise BookError(f"no such file: {p}")
    stat = p.stat()
    if stat.st_size == 0:
        raise BookError(f"{p} is empty (0 bytes)")
    if stat.st_blocks == 0:
        raise BookError(
            f"{p} is a cloud placeholder: {stat.st_size} bytes reported, 0 blocks on disk. "
            f"Materialise it first, e.g.  brctl download {shlex_quote(p)}"
        )
    try:
        return pymupdf.open(p)
    except pymupdf.FileDataError as exc:
        raise BookError(f"cannot read {p} as a PDF: {exc}") from exc


def shlex_quote(path: Path) -> str:
    import shlex

    return shlex.quote(str(path))


def sha256(path: str | Path) -> str:
    """The digest that identifies exactly which bytes were ingested."""
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def page_text(page: pymupdf.Page) -> str:
    """The page's text layer, as it extracts."""
    return page.get_text("text")


def text_layer_report(doc: pymupdf.Document) -> TextLayerReport:
    """Measure the text layer rather than trusting the file extension.

    A page with no text is not automatically a scan. A blank page and a scanned
    page look the same to a text extractor and need opposite responses, so the
    page's pictures are measured too: no text and a large image is a scan, no
    text and no image is a blank page.
    """
    counts = tuple(len(page_text(p).strip()) for p in doc)
    total = sum(counts)
    thin = [i for i, n in enumerate(counts) if n < EMPTY_PAGE_CHARS]

    blank, scanned = [], []
    for i in thin:
        page = doc[i]
        page_area = page.rect.get_area()
        covered = 0.0
        for info in page.get_image_info():
            rect = pymupdf.Rect(info["bbox"])
            covered += min(rect.get_area(), page_area)
        (scanned if page_area and covered >= SCAN_IMAGE_AREA * page_area else blank).append(i + 1)

    with_text = len(counts) - len(thin)
    if not counts or with_text == 0:
        verdict = "scan" if scanned else "no-text-layer"
    elif scanned:
        verdict = "scan"
    elif len(thin) == 0 or with_text >= 0.9 * len(counts):
        verdict = "text-layer"
    elif with_text >= len(counts) / 2:
        verdict = "partial"
    else:
        verdict = "no-text-layer"

    evidence = (
        f"{total} characters extracted over {len(counts)} pages "
        f"({total / len(counts):.0f} per page on average); "
        f"{len(thin)} page(s) below {EMPTY_PAGE_CHARS} characters"
    )
    if blank:
        evidence += f", of which {len(blank)} blank (page {', '.join(str(n) for n in blank)})"
    if scanned:
        evidence += (
            f", of which {len(scanned)} carrying a large image and no text "
            f"(page {', '.join(str(n) for n in scanned)}), which need OCR"
        )
    return TextLayerReport(len(counts), total, counts, tuple(blank), tuple(scanned), verdict, evidence)
