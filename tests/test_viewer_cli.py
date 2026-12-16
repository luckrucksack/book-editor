"""Which PDF the review surface reads when no `--source` is given.

`bedit` and `bverify` both fall back to the committed copy under `book/source/`,
so a clean checkout runs with no arguments. The viewer was the one entry point
that refused, which made the review surface the only part of the repo that could
not be started from a fresh clone. These tests hold all three to one rule.

Resolving a source reads no PDF: it globs a directory and checks that a named
path exists. Nothing here opens the book.
"""

from __future__ import annotations

import os
import unittest

from tests._fixture import REPO, ScratchCase

from bedit.store import BOOK_DIR
from viewer.cli import resolve_source
from viewer.errors import ViewerError


class SourceTest(ScratchCase):
    """The order is: the name given, then the environment, then the checkout."""

    def setUp(self) -> None:
        super().setUp()
        self.ambient = os.environ.pop("BEDIT_SOURCE", None)
        self.addCleanup(self._restore_environment)

    def _restore_environment(self) -> None:
        if self.ambient is None:
            os.environ.pop("BEDIT_SOURCE", None)
        else:
            os.environ["BEDIT_SOURCE"] = self.ambient

    def test_the_committed_copy_is_found_with_no_argument(self) -> None:
        committed = sorted((REPO / BOOK_DIR / "source").glob("*.pdf"))
        self.assertEqual(
            len(committed), 1, "the checkout must carry exactly one source PDF"
        )
        self.assertEqual(resolve_source(None), committed[0])

    def test_a_named_file_wins_over_the_committed_one(self) -> None:
        path = self.pdf(["An interval is the pitch distance between two pitches."])
        self.assertEqual(resolve_source(str(path)), path)

    def test_the_environment_is_honoured(self) -> None:
        path = self.pdf(["An interval is the pitch distance between two pitches."],
                        name="from-env.pdf")
        os.environ["BEDIT_SOURCE"] = str(path)
        self.assertEqual(resolve_source(None), path)

    def test_a_named_file_that_is_not_there_says_so(self) -> None:
        with self.assertRaises(ViewerError) as caught:
            resolve_source(str(self.dir / "not-here.pdf"))
        self.assertIn("no such file", str(caught.exception))

    def test_an_environment_that_points_nowhere_says_so(self) -> None:
        os.environ["BEDIT_SOURCE"] = str(self.dir / "not-here.pdf")
        with self.assertRaises(ViewerError) as caught:
            resolve_source(None)
        self.assertIn("no such file", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
