"""The web layer holds its side of the model's contracts.

The panel is where a change is seen. A kind or a category the model accepts but
the page has no way to draw is a change that arrives invisible: the sidebar card
is there, Accept and Reject work, and the words it points at look untouched. So
every kind the model accepts must have a rule that draws it.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

from viewer.model import KINDS

WEB = Path(__file__).resolve().parent.parent / "viewer" / "web"
CSS = WEB / "style.css"
APP = WEB / "app.js"


class Marks(unittest.TestCase):
    def setUp(self) -> None:
        self.css = CSS.read_text(encoding="utf-8")

    def test_every_kind_the_model_accepts_has_a_mark_that_draws_it(self):
        for kind in KINDS:
            with self.subTest(kind=kind):
                self.assertRegex(
                    self.css,
                    rf"\.mark\.{kind}\b[^{{]*\{{",
                    f"no rule draws a {kind} mark, so a {kind} arrives invisible",
                )

    def test_the_marks_are_drawn_by_kind_and_by_status(self):
        # drawMarks builds the class list as `mark <kind> <status>`.
        self.assertIn("`mark ${change.kind} ${change.status}`",
                      APP.read_text(encoding="utf-8"))

    def test_a_query_does_not_take_the_colour_of_a_replacement(self):
        rule = re.search(r"\.mark\.query\s*\{([^}]*)\}", self.css)
        self.assertIsNotNone(rule, "there is no rule for a query mark")
        self.assertNotIn("--del", rule.group(1))


if __name__ == "__main__":
    unittest.main()
