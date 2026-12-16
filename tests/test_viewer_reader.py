"""The reader: the same page twice, and both times from the record.

The two panes are only worth having if they are the same page. So these tests hold
the things that would let them drift apart: a line's place in the page's order, the
words in it, whether a record's words are written in or left as printed, and what
happens to a record that cannot be placed at all. A record that vanishes without a
word is the failure this view exists to prevent, so it is a test rather than a
comment.
"""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from tests._fixture import ScratchCase

from viewer.anchor import Anchor
from viewer.errors import ViewerError
from viewer.model import STATUSES, Change
from viewer.reader import grid_path, load_grid, page_payload, word_indices

WEB = Path(__file__).resolve().parent.parent / "viewer" / "web"


def grid() -> dict:
    """Two lines: a code line of three words, then a prose line of three.

    "midi" is written twice on purpose, once inside a code line's quoted string and
    once bare in the prose, so a record anchored to the second one can only be
    placed by its box.
    """
    words = [
        {"index": 0, "text": "printf", "bbox": [36.0, 32.0, 76.0, 44.0], "block": 0, "line": 1},
        {"index": 1, "text": '"midi"', "bbox": [83.0, 32.0, 110.0, 44.0], "block": 0, "line": 1},
        {"index": 2, "text": "and", "bbox": [117.0, 32.0, 140.0, 44.0], "block": 0, "line": 1},
        {"index": 3, "text": "The", "bbox": [36.0, 60.0, 60.0, 72.0], "block": 1, "line": 2},
        {"index": 4, "text": "midi", "bbox": [65.0, 60.0, 90.0, 72.0], "block": 1, "line": 2},
        {"index": 5, "text": "note", "bbox": [95.0, 60.0, 120.0, 72.0], "block": 1, "line": 2},
    ]
    lines = [
        {"block": 0, "line": 1, "first": 0, "last": 2, "bbox": [36.0, 32.0, 140.0, 44.0],
         "text": 'printf "midi" and'},
        {"block": 1, "line": 2, "first": 3, "last": 5, "bbox": [36.0, 60.0, 120.0, 72.0],
         "text": "The midi note"},
    ]
    return {
        "page": 1,
        "size_pt": [612.0, 792.0],
        "words": words,
        "lines": lines,
        # The band behind the code line only; the prose line is below it.
        "code_blocks": [[36.0, 18.0, 576.0, 46.0]],
    }


def anchored(indices: list[int], side: str | None = None, **overrides) -> Change:
    """A record anchored to these grid words, the way the anchor would have made it."""
    words = grid()["words"]
    boxes = [tuple(words[i]["bbox"]) for i in indices]
    rect = (
        min([b[0] for b in boxes], default=0.0),
        min([b[1] for b in boxes], default=0.0),
        max([b[2] for b in boxes], default=0.0),
        max([b[3] for b in boxes], default=0.0),
    )
    fields = dict(
        id="c" + ("".join(str(i) for i in indices) or "page"),
        page=1,
        kind="replace",
        category="spelling",
        original=" ".join(words[i]["text"] for i in indices),
        replacement="MIDI",
        reason="the module's own name is upper case",
        anchor=Anchor(page=1, rect=rect, boxes=boxes, before="", after="",
                      occurrence=1, side=side, page_level=not indices),
    )
    fields.update(overrides)
    return Change(**fields)


def text_of(payload: dict, line: int) -> str:
    """The row the right pane renders for one printed line, as one string."""
    for row in payload["lines"]:
        if row["line"] == line:
            return " ".join(word["text"] for word in row["words"])
    raise AssertionError(f"the payload holds no line {line}")


class Lines(unittest.TestCase):
    def test_the_lines_keep_the_pages_order_and_its_words(self):
        payload = page_payload(1, grid(), [])
        self.assertEqual([row["line"] for row in payload["lines"]], [1, 2])
        self.assertEqual(
            [[word["text"] for word in row["words"]] for row in payload["lines"]],
            [["printf", '"midi"', "and"], ["The", "midi", "note"]],
        )

    def test_a_line_inside_a_code_block_is_code_and_the_prose_line_is_not(self):
        payload = page_payload(1, grid(), [])
        self.assertEqual([row["code"] for row in payload["lines"]], [True, False])

    def test_a_page_with_no_records_marks_nothing(self):
        payload = page_payload(1, grid(), [])
        self.assertEqual(payload["records"], [])
        self.assertEqual(payload["unplaced"], [])
        self.assertEqual(payload["crossing"], [])
        self.assertTrue(all(not word["changes"]
                            for row in payload["lines"] for word in row["words"]))

    def test_the_page_reports_the_size_the_boxes_are_measured_against(self):
        payload = page_payload(1, grid(), [])
        self.assertEqual(payload["size_pt"], [612.0, 792.0])


class Marks(unittest.TestCase):
    def test_the_boxes_are_matched_and_not_the_words_text(self):
        # "midi" is on the page twice. A record anchored to the prose one must land
        # on the prose one, which only its box can say.
        record = anchored([4])
        self.assertEqual(word_indices(record, grid()["words"]), [4])

    def test_a_word_under_a_record_carries_that_record(self):
        record = anchored([4])
        payload = page_payload(1, grid(), [record])
        marked = [word for row in payload["lines"] for word in row["words"] if word["changes"]]
        self.assertEqual(len(marked), 1)
        self.assertEqual(marked[0]["text"], "midi")
        self.assertEqual(marked[0]["changes"], [record.id])

    def test_a_proposed_record_leaves_the_words_as_the_page_printed_them(self):
        record = anchored([4], status="proposed")
        payload = page_payload(1, grid(), [record])
        self.assertEqual(text_of(payload, 2), "The midi note")
        self.assertFalse(any(word["applied"]
                             for row in payload["lines"] for word in row["words"]))

    def test_an_accepted_replacement_writes_its_own_words_in(self):
        record = anchored([4], status="accepted", replacement="MIDI")
        payload = page_payload(1, grid(), [record])
        self.assertEqual(text_of(payload, 2), "The MIDI note")
        applied = [word for row in payload["lines"] for word in row["words"] if word["applied"]]
        self.assertEqual([word["text"] for word in applied], ["MIDI"])
        self.assertEqual(applied[0]["changes"], [record.id])

    def test_an_accepted_replacement_over_a_span_writes_one_run(self):
        record = anchored([4, 5], status="accepted", replacement="MIDI event")
        payload = page_payload(1, grid(), [record])
        self.assertEqual(text_of(payload, 2), "The MIDI event")

    def test_an_accepted_deletion_keeps_the_words_and_marks_them(self):
        # A hole would leave the reader unable to see what is being cut, so the
        # words stay and the pane strikes them through.
        record = anchored([4], kind="delete", status="accepted", replacement="")
        payload = page_payload(1, grid(), [record])
        self.assertEqual(text_of(payload, 2), "The midi note")
        self.assertFalse(any(word["applied"]
                             for row in payload["lines"] for word in row["words"]))
        marked = [word for row in payload["lines"] for word in row["words"] if word["changes"]]
        self.assertEqual(marked[0]["changes"], [record.id])

    def test_an_accepted_insertion_lands_on_the_side_it_named(self):
        after = anchored([4], side="after", kind="insert", status="accepted", replacement="raw")
        before = anchored([4], side="before", kind="insert", status="accepted", replacement="raw")
        self.assertEqual(text_of(page_payload(1, grid(), [after]), 2), "The midi raw note")
        self.assertEqual(text_of(page_payload(1, grid(), [before]), 2), "The raw midi note")

    def test_a_record_on_another_page_is_not_drawn_here(self):
        record = anchored([4], page=2)
        payload = page_payload(1, grid(), [record])
        self.assertEqual(payload["records"], [])
        self.assertFalse(any(word["changes"]
                             for row in payload["lines"] for word in row["words"]))

    def test_a_record_that_is_still_proposed_is_not_written_into_the_corrected_page(self):
        # The corrected page is the page after the decisions, not after the
        # suggestions, so a proposal marks the words and changes nothing.
        record = anchored([3, 4, 5], status="proposed", replacement="A MIDI event")
        payload = page_payload(1, grid(), [record])
        self.assertEqual(text_of(payload, 2), "The midi note")


class WhatTheReaderCannotPlace(unittest.TestCase):
    def test_a_record_that_points_at_no_word_is_reported_and_not_drawn(self):
        stray = anchored([4])
        stray.anchor = Anchor(page=1, rect=(0.0, 0.0, 1.0, 1.0), boxes=[(0.0, 0.0, 1.0, 1.0)],
                              before="", after="", occurrence=1, side=None, page_level=False)
        payload = page_payload(1, grid(), [stray])
        self.assertEqual(payload["unplaced"], [stray.id])
        self.assertNotIn(stray.id, [record["id"] for record in payload["records"]])
        self.assertFalse(any(word["changes"]
                             for row in payload["lines"] for word in row["words"]))

    def test_an_accepted_replacement_across_two_lines_is_reported_and_not_written_in(self):
        # Its text would have to cross a line break the page printed, which is the
        # reflow the right pane exists to avoid. Marked, reported, not applied.
        record = anchored([2, 3], status="accepted", replacement="AND The")
        payload = page_payload(1, grid(), [record])
        self.assertEqual(payload["crossing"], [record.id])
        self.assertEqual(text_of(payload, 1), 'printf "midi" and')
        self.assertEqual(text_of(payload, 2), "The midi note")
        marked = {word["text"] for row in payload["lines"] for word in row["words"]
                  if word["changes"]}
        self.assertEqual(marked, {"and", "The"})

    def test_a_page_level_record_carries_the_page_and_names_no_words(self):
        record = anchored([], kind="query", replacement="", original="")
        payload = page_payload(1, grid(), [record])
        self.assertEqual([r["id"] for r in payload["records"]], [record.id])
        self.assertTrue(payload["records"][0]["page_level"])
        self.assertEqual(payload["records"][0]["boxes"], [])
        self.assertEqual(payload["unplaced"], [])


class TheGrid(ScratchCase):
    def test_a_missing_grid_says_so_rather_than_drawing_an_empty_pane(self):
        with self.assertRaises(ViewerError) as caught:
            load_grid(self.store(), 9)
        self.assertIn(grid_path(9), str(caught.exception))

    def test_a_grid_this_ingest_did_not_write_is_refused(self):
        store = self.store()
        store.write_text(grid_path(9), json.dumps({"page": 9}))
        with self.assertRaises(ViewerError) as caught:
            load_grid(store, 9)
        self.assertIn("missing", str(caught.exception))

    def test_the_grid_is_read_through_the_store(self):
        store = self.store()
        store.write_text(grid_path(9), json.dumps(grid()))
        self.assertEqual(load_grid(store, 9)["words"], grid()["words"])


class TheWeb(unittest.TestCase):
    """Every state a record can be in has to draw something, in both panes."""

    def setUp(self) -> None:
        self.css = (WEB / "reader.css").read_text(encoding="utf-8")

    def test_every_status_has_a_mark_that_draws_it_on_the_page(self):
        for status in STATUSES:
            with self.subTest(status=status):
                self.assertRegex(self.css, rf"\.mark\.{status}\b[^{{]*\{{",
                                 f"no rule draws a {status} mark over the page")

    def test_every_status_has_a_mark_that_draws_it_in_the_text(self):
        for status in STATUSES:
            with self.subTest(status=status):
                self.assertRegex(self.css, rf"\.w\.st-{status}\b[^{{]*\{{",
                                 f"no rule draws a {status} mark in the rebuilt page")

    def test_the_two_panes_and_their_files_are_there(self):
        html = (WEB / "reader.html").read_text(encoding="utf-8")
        for name in ("pane-left", "pane-right", "page-img", "overlay", "text"):
            with self.subTest(element=name):
                self.assertIn(f'id="{name}"', html)
        for name in ("reader.css", "reader.js"):
            with self.subTest(asset=name):
                self.assertTrue((WEB / name).is_file(), f"{name} is not there")


if __name__ == "__main__":
    unittest.main()
