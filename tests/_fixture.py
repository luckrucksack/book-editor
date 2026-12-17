"""Shared fixtures for the viewer's tests.

Every PDF these tests anchor against is built here, in the scratch directory
that prunes itself, and removed when the test ends. Nothing here reads the real
book, so a failing test is failing about this code and not about a page that
changed underneath it.
"""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

import pymupdf

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))


def scratch_root() -> Path:
    """TMPDIR points at the profile's scratch directory, which prunes itself."""
    root = Path(os.environ.get("TMPDIR") or tempfile.gettempdir()) / "viewer-tests"
    root.mkdir(parents=True, exist_ok=True)
    return root


def make_pdf(lines: list[str], name: str = "page.pdf") -> Path:
    """A one-page PDF holding these lines, one text block per line."""
    path = scratch_root() / name
    doc = pymupdf.open()
    page = doc.new_page(width=612, height=792)
    y = 72.0
    for line in lines:
        page.insert_text((72, y), line, fontsize=11)
        y += 18
    doc.save(path)
    doc.close()
    return path


def open_page(path: Path):
    doc = pymupdf.open(path)
    return doc, doc[0]


class StoreDouble:
    """The three things the viewer asks of a store, and nothing else.

    The real store is W1's, and it refuses only a path outside the repository
    and a path that escapes the store. The tests that only need somewhere for a
    draft to land use this instead, so they run without a checkout.
    """

    def __init__(self, root: Path):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.written: list[str] = []

    def write_text(self, relative, text: str) -> Path:
        target = self.root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        self.written.append(str(relative))
        return target

    def write_bytes(self, relative, data: bytes) -> Path:
        target = self.root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return target

    def read_text(self, relative) -> str:
        return (self.root / relative).read_text(encoding="utf-8")


class ScratchCase(unittest.TestCase):
    """A test case whose files live in scratch and are gone afterwards."""

    def setUp(self) -> None:
        self.dir = Path(tempfile.mkdtemp(prefix=self.__class__.__name__ + "-", dir=scratch_root()))
        self.addCleanup(shutil.rmtree, self.dir, True)

    def pdf(self, lines: list[str], name: str = "page.pdf") -> Path:
        path = self.dir / name
        doc = pymupdf.open()
        page = doc.new_page(width=612, height=792)
        y = 72.0
        for line in lines:
            page.insert_text((72, y), line, fontsize=11)
            y += 18
        doc.save(path)
        doc.close()
        return path

    def store(self) -> StoreDouble:
        return StoreDouble(self.dir / "store")

    def open(self, path):
        """Open a PDF built by this case and hand back the document and page 1."""
        import pymupdf

        doc = pymupdf.open(path)
        self.addCleanup(_close_quietly, doc)
        return doc, doc[0]


def _close_quietly(doc) -> None:
    """Close a document, tolerating a test that already closed it."""
    try:
        doc.close()
    except ValueError as exc:
        print(f"_fixture: doc.close() refused — {exc} (a test already closed it)",
              file=sys.stderr)
