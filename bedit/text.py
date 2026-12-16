"""Turning the PDF into text, twice, for two different jobs.

MarkItDown converts the whole document into Markdown: it keeps headings, lists
and table layout, and it is the text an editor reads. It has no idea what a page
is, so it cannot say where on a page anything sits.

PyMuPDF reads the same text layer one page at a time. That is what anchors a
sentence to a page, and it is what the word grid is built from.

Both read the text layer of the same file, so the two outputs agree about the
words. Neither invents any: if the PDF has no text layer, MarkItDown returns
nothing and this module says so instead of writing an empty chapter.
"""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from .errors import BookError

MARKITDOWN = "markitdown"

# Below this, a MarkItDown result on a PDF means there was nothing to convert.
MIN_USEFUL_MARKDOWN = 200


@dataclass(frozen=True)
class MarkdownResult:
    path: Path
    chars: int


def find_markitdown() -> str:
    found = shutil.which(MARKITDOWN)
    if not found:
        raise BookError(
            f"{MARKITDOWN} is not on the PATH. Install it outside the Hermes python "
            "(uv tool install markitdown) — Hermes updates rebuild that environment and would drop it."
        )
    return found


def convert_document(source: Path, destination: Path, min_chars: int = MIN_USEFUL_MARKDOWN) -> MarkdownResult:
    """Convert the whole PDF to Markdown with MarkItDown."""
    tool = find_markitdown()
    destination.parent.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(
        [tool, str(source), "-o", str(destination)],
        capture_output=True,
        text=True,
        timeout=900,
    )
    if result.returncode != 0:
        raise BookError(
            f"markitdown failed on {source} (exit {result.returncode}): "
            f"{(result.stderr or result.stdout).strip()[:500]}"
        )
    if not destination.exists():
        raise BookError(f"markitdown reported success but wrote nothing to {destination}")

    text = destination.read_text(encoding="utf-8", errors="replace")
    if len(text.strip()) < min_chars:
        raise BookError(
            f"markitdown extracted only {len(text.strip())} characters from {source}, "
            f"under the floor of {min_chars}. That means the PDF has no usable text layer "
            "and needs OCR (see the ocr-and-documents skill) rather than an ingest."
        )
    return MarkdownResult(destination, len(text))


def page_markdown(page, number: int) -> str:
    """One page as a Markdown file, with the page number kept in the file."""
    body = page_text(page).strip()
    if not body:
        body = "_(no text layer on this page)_"
    return f"<!-- page {number} -->\n\n# Page {number}\n\n{body}\n"
