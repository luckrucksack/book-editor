"""The viewer against docs/paths.md, the written contract for what it may write.

W1's store no longer has a `git check-ignore` rail in front of every write. It
refuses a path outside the repository and a path that escapes with `..`, and
nothing else, so a stray path is no longer caught by anything on the way out.
What stops the viewer writing somewhere the document does not declare is this
test and the code review behind it.

So the document's table is read as data and every file the viewer actually
creates is checked against it. A new write to an undeclared path fails here,
which is cheaper than finding it in a commit.
"""

from __future__ import annotations

import fnmatch
import re
import unittest
from pathlib import Path

from tests._fixture import REPO, ScratchCase, StoreDouble

from viewer.export import Draft, write
from viewer.model import BookRef, ChangeSet
from viewer.pages import Book
from viewer.consistency import StyleSheet

DOC = REPO / "docs" / "paths.md"
PAGE = ["An interval is the pitch distance between two pitches in semitones."]


def declared_paths(text: str, owner: str = "W2") -> list[str]:
    """Every path the document's table gives this owner.

    The table abbreviates a repeated directory: `draft.md`, `draft.html` after a
    full `book/review/draft/...` path mean the same directory. A bare name
    inherits the directory of the path above it.
    """
    found: list[str] = []
    for line in text.splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 3 or cells[1] != owner:
            continue
        for name in re.findall(r"`([^`]+)`", cells[0]):
            if "/" in name:
                found.append(name)
            elif found:
                found.append(f"{found[-1].rsplit('/', 1)[0]}/{name}")
    return found


def as_pattern(declared: str) -> re.Pattern:
    """A declared path as a regex, where NNN and DPI stand for the numbers."""
    pattern = re.escape(declared).replace("NNN", r"\d+").replace("DPI", r"\d+")
    return re.compile(pattern)


def ignore_patterns(text: str) -> list[str]:
    """The patterns in a .gitignore, with its comments and blank lines dropped.

    The file explains itself in prose, and that prose names the paths that are
    tracked, so a substring test over the whole file answers the wrong
    question.
    """
    return [
        line.strip()
        for line in text.splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]


def is_ignored(path: str, patterns: list[str]) -> bool:
    """Whether git would ignore this path, close enough for the shapes here."""
    for pattern in patterns:
        if pattern.endswith("/") and path.startswith(pattern):
            return True
        if fnmatch.fnmatch(path, pattern):
            return True
        if "/" not in pattern and fnmatch.fnmatch(path.rsplit("/", 1)[-1], pattern):
            return True
    return False


class Contract(ScratchCase):
    def setUp(self) -> None:
        super().setUp()
        self.declared = declared_paths(DOC.read_text(encoding="utf-8"))
        # The document's table is what this test is about, so an unreadable
        # table has to fail rather than quietly declare nothing.
        self.assertTrue(self.declared, f"no W2 paths in the table in {DOC}")
        self.repo = self.dir / "repo"
        self.store = StoreDouble(self.repo / "book" / "review")

    def created(self) -> list[str]:
        """Every file under the store, as a path relative to the repository."""
        return sorted(
            str(p.relative_to(self.repo))
            for p in self.store.root.rglob("*")
            if p.is_file()
        )

    def test_every_file_the_viewer_writes_is_one_the_document_declares(self):
        page = self.pdf(PAGE)
        book = Book(page, self.store)
        changes = ChangeSet.open(
            self.store.root / "changes.json",
            BookRef(str(page), book.digest, book.pages),
        )
        sheet = StyleSheet.open(self.store.root / "stylesheet.json")

        book.image(1)
        changes.save()
        sheet.save()
        for final in (False, True):
            write(
                Draft(
                    pages={1: PAGE[0]},
                    counts={"accepted": 0, "rejected": 0},
                    unresolved=[],
                    applied=[],
                    skipped=[],
                    missed=[],
                    final=final,
                    source_pages=1,
                ),
                self.store,
            )

        written = self.created()
        # If the driver above stops exercising a writer, this test would pass
        # while checking less than it claims to.
        self.assertIn("book/review/changes.json", written)
        self.assertIn("book/review/stylesheet.json", written)
        self.assertTrue(any(w.startswith("book/review/render/") for w in written))
        self.assertTrue(any(w.startswith("book/review/draft/draft") for w in written))
        self.assertTrue(any(w.startswith("book/review/draft/final") for w in written))

        patterns = [as_pattern(d) for d in self.declared]
        for path in written:
            with self.subTest(path=path):
                self.assertTrue(
                    any(p.fullmatch(path) for p in patterns),
                    f"the viewer wrote {path}, which docs/paths.md does not give W2",
                )

    def test_the_renders_and_the_working_draft_are_the_ignored_ones(self):
        """The document says which of W2's paths .gitignore covers, so check it."""
        patterns = ignore_patterns((REPO / ".gitignore").read_text(encoding="utf-8"))
        for path in (
            "book/review/render/p007-150.png",
            "book/review/draft/draft.md",
            "book/review/draft/draft-changes.md",
        ):
            with self.subTest(path=path):
                self.assertTrue(is_ignored(path, patterns), f"{path} should be ignored")
        # The records and the final draft are the work product and are tracked.
        for path in (
            "book/review/changes.json",
            "book/review/stylesheet.json",
            "book/review/draft/final.md",
            "book/review/draft/final-changes.md",
        ):
            with self.subTest(path=path):
                self.assertFalse(is_ignored(path, patterns), f"{path} should be tracked")


if __name__ == "__main__":
    unittest.main()
