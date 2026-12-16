"""Anchoring: a change points at words that are really on the page, or it is refused.

The failure this file exists to prevent is a change record that looks fine in
the list and points at nothing on the page. Every test here is either "the
geometry is the words' own geometry" or "this was refused and said why".
"""

from __future__ import annotations

import unittest

from tests._fixture import ScratchCase

from viewer.anchor import locate, locate_page, page_words


class Locate(ScratchCase):
    def test_finds_a_span_and_gives_it_the_words_own_geometry(self):
        doc, page = self.open(self.pdf(["the quick brown fox jumps"]))
        anchor = locate(page, 1, "brown fox")
        words = page_words(page)
        brown = next(w for w in words if w.text == "brown")
        fox = next(w for w in words if w.text == "fox")
        self.assertEqual(len(anchor.boxes), 2)
        self.assertAlmostEqual(anchor.rect[0], brown.x0, places=3)
        self.assertAlmostEqual(anchor.rect[2], fox.x1, places=3)
        self.assertEqual(anchor.before, "quick")
        self.assertEqual(anchor.after, "jumps")
        doc.close()

    def test_finds_a_span_that_straddles_a_line_break(self):
        doc, page = self.open(self.pdf(["the quick brown fox", "jumps over the lazy dog"]))
        anchor = locate(page, 1, "fox jumps")
        self.assertEqual(len(anchor.boxes), 2)
        self.assertLess(anchor.rect[1], anchor.rect[3])
        doc.close()

    def test_a_span_that_is_not_on_the_page_is_refused(self):
        doc, page = self.open(self.pdf(["the quick brown fox"]))
        with self.assertRaises(Exception) as caught:
            locate(page, 1, "elephant")
        self.assertIn("elephant", str(caught.exception))
        self.assertIn("page 1", str(caught.exception))
        doc.close()

    def test_a_span_inside_a_longer_word_is_not_matched(self):
        doc, page = self.open(self.pdf(["MIDIFile is one token here"]))
        with self.assertRaises(Exception):
            locate(page, 1, "MIDI")
        doc.close()

    def test_the_second_occurrence_is_the_second_one_on_the_page(self):
        doc, page = self.open(self.pdf(["alpha beta", "alpha gamma"]))
        first = locate(page, 1, "alpha", occurrence=1)
        second = locate(page, 1, "alpha", occurrence=2)
        self.assertLess(first.rect[1], second.rect[1])
        doc.close()

    def test_an_occurrence_that_does_not_exist_is_refused(self):
        doc, page = self.open(self.pdf(["alpha beta"]))
        with self.assertRaises(Exception) as caught:
            locate(page, 1, "alpha", occurrence=3)
        self.assertIn("1 time(s)", str(caught.exception))
        doc.close()

    def test_an_empty_span_is_refused(self):
        doc, page = self.open(self.pdf(["alpha beta"]))
        with self.assertRaises(Exception):
            locate(page, 1, "   ")
        doc.close()

    def test_an_insertion_must_say_which_side_it_goes_on(self):
        doc, page = self.open(self.pdf(["alpha beta"]))
        with self.assertRaises(Exception) as caught:
            locate(page, 1, "beta", kind="insert", side=None)
        self.assertIn("before or after", str(caught.exception))
        anchor = locate(page, 1, "beta", kind="insert", side="before")
        self.assertEqual(anchor.side, "before")
        doc.close()

    def test_a_page_with_no_words_refuses_a_span(self):
        doc, page = self.open(self.pdf([]))
        with self.assertRaises(Exception) as caught:
            locate(page, 1, "anything")
        self.assertIn("no extractable words", str(caught.exception))
        doc.close()

    def test_a_page_level_anchor_covers_the_page_and_points_at_no_words(self):
        doc, page = self.open(self.pdf([]))
        anchor = locate_page(page, 1)
        self.assertTrue(anchor.page_level)
        self.assertEqual(anchor.boxes, [])
        self.assertAlmostEqual(anchor.rect[2], page.rect.x1, places=3)
        self.assertAlmostEqual(anchor.rect[3], page.rect.y1, places=3)
        doc.close()

    def test_an_anchor_survives_a_round_trip_through_json(self):
        doc, page = self.open(self.pdf(["alpha beta gamma"]))
        anchor = locate(page, 1, "beta")
        again = type(anchor).from_dict(anchor.to_dict())
        self.assertEqual(again, anchor)
        doc.close()


if __name__ == "__main__":
    unittest.main()
