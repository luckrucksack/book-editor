"""The style sheet: a decision is only checkable when it names what it rejects.

An entry that records the preferred spelling and nothing else cannot be
searched for, so it protects nothing. These tests hold that, and check that an
accepted decision is filed once and only for decisions that are really rules.
"""

from __future__ import annotations

import unittest

from tests._fixture import ScratchCase

from viewer.anchor import Anchor
from viewer.consistency import StyleEntry, StyleSheet, from_accepted
from viewer.model import BookRef, Change, ChangeSet, new_id

PAGES = {
    4: "Set the bpm before you start.",
    9: "The BPM of the piece is fixed at 120.",
    12: "Tempo is measured in BPM.",
}


def anchor() -> Anchor:
    return Anchor(page=4, rect=(0.0, 0.0, 10.0, 10.0), boxes=[(0.0, 0.0, 10.0, 10.0)],
                  before="", after="")


def change(**overrides) -> Change:
    fields = dict(
        id=new_id(), page=4, kind="replace", category="consistency",
        original="bpm", replacement="BPM", reason="the book writes it in capitals",
        anchor=anchor(),
    )
    fields.update(overrides)
    return Change(**fields)


class Entry(unittest.TestCase):
    def test_an_entry_must_name_the_form_it_rejects(self):
        with self.assertRaises(ValueError) as caught:
            StyleEntry(reason="a house rule for this book", term="bpm", treatment="BPM", rejected="  ", evidence="")
        self.assertIn("rejected", str(caught.exception))

    def test_an_entry_that_rejects_what_it_chooses_is_refused(self):
        with self.assertRaises(ValueError) as caught:
            StyleEntry(reason="a house rule for this book", term="bpm", treatment="BPM", rejected="BPM")
        self.assertIn("nothing to look for", str(caught.exception))

    def test_a_decision_about_capitals_is_a_real_decision(self):
        entry = StyleEntry(reason="a house rule for this book", term="bpm", treatment="BPM", rejected="bpm")
        self.assertEqual(entry.rejected, "bpm")

    def test_an_entry_must_say_which_treatment_was_chosen(self):
        with self.assertRaises(ValueError):
            StyleEntry(reason="a house rule for this book", term="bpm", treatment="", rejected="bpm")

    def test_an_entry_must_say_why_the_decision_was_made(self):
        # The style guide refers back to these records. A ruling with no reason
        # cannot be revisited when the guide changes, so the reason is part of
        # the decision and not a note beside it.
        with self.assertRaises(ValueError) as caught:
            StyleEntry(term="bpm", treatment="BPM", rejected="bpm")
        self.assertIn("why the decision was made", str(caught.exception))


class Checking(ScratchCase):
    def test_the_rejected_form_is_found_on_the_other_pages(self):
        sheet = StyleSheet.open(self.dir / "stylesheet.json")
        sheet.add(StyleEntry(reason="a house rule for this book", term="bpm", treatment="BPM", rejected="bpm", evidence="page 4"))
        findings = sheet.check(PAGES)
        self.assertEqual([f.page for f in findings], [4])
        self.assertEqual(findings[0].treatment, "BPM")
        self.assertIn("bpm", findings[0].excerpt)

    def test_the_search_respects_case(self):
        # "tempo" is rejected, and the book only ever writes "Tempo". A
        # case-insensitive hunt would report every correct instance as a
        # disagreement, which is worse than not checking at all.
        sheet = StyleSheet.open(self.dir / "stylesheet.json")
        sheet.add(StyleEntry(reason="a house rule for this book", term="tempo", treatment="Tempo", rejected="tempo", evidence="page 12"))
        self.assertEqual(sheet.check(PAGES), [])

    def test_a_match_inside_a_perl_variable_is_marked_as_an_identifier(self):
        sheet = StyleSheet.open(self.dir / "stylesheet.json")
        sheet.add(StyleEntry(reason="a house rule for this book", term="midi", treatment="MIDI", rejected="midi", evidence="page 7"))
        findings = sheet.check({7: "my $midi = 60 + $i; # midi pitch numbers"})
        self.assertEqual(len(findings), 2)
        self.assertTrue(findings[0].identifier)
        self.assertFalse(findings[1].identifier)

    def test_a_book_that_agrees_with_its_sheet_has_no_findings(self):
        sheet = StyleSheet.open(self.dir / "stylesheet.json")
        sheet.add(StyleEntry(reason="a house rule for this book", term="quarter note", treatment="quarter note",
                             rejected="quarternote", evidence="page 9"))
        self.assertEqual(sheet.check(PAGES), [])

    def test_a_sheet_survives_a_round_trip_through_its_file(self):
        path = self.dir / "stylesheet.json"
        first = StyleSheet.open(path)
        first.add(StyleEntry(reason="a house rule for this book", term="bpm", treatment="BPM", rejected="bpm", evidence="page 4"))
        first.save()
        again = StyleSheet.open(path)
        self.assertEqual(len(again.entries), 1)
        self.assertEqual(again.entries[0].treatment, "BPM")


class Filing(ScratchCase):
    def make_set(self, *changes: Change) -> ChangeSet:
        changeset = ChangeSet.open(self.dir / "changes.json", BookRef("t.pdf", "0" * 64, 1))
        for made in changes:
            changeset.add(made)
        return changeset

    def test_an_accepted_consistency_change_files_one_entry(self):
        made = change()
        changeset = self.make_set(made)
        changeset.resolve(made.id, "accepted")
        sheet = StyleSheet.open(self.dir / "stylesheet.json")
        added = from_accepted(changeset, sheet)
        self.assertEqual(len(added), 1)
        self.assertEqual(added[0].treatment, "BPM")
        self.assertEqual(added[0].change_id, made.id)

    def test_a_spelling_fix_does_not_become_a_house_rule(self):
        made = change(category="spelling", original="recieve", replacement="receive")
        changeset = self.make_set(made)
        changeset.resolve(made.id, "accepted")
        sheet = StyleSheet.open(self.dir / "stylesheet.json")
        self.assertEqual(from_accepted(changeset, sheet), [])
        self.assertEqual(sheet.entries, [])

    def test_the_same_decision_is_not_filed_twice(self):
        made = change()
        changeset = self.make_set(made)
        changeset.resolve(made.id, "accepted")
        sheet = StyleSheet.open(self.dir / "stylesheet.json")
        from_accepted(changeset, sheet)
        from_accepted(changeset, sheet)
        self.assertEqual(len(sheet.entries), 1)

    def test_a_rejected_change_files_nothing(self):
        made = change()
        changeset = self.make_set(made)
        changeset.resolve(made.id, "rejected")
        sheet = StyleSheet.open(self.dir / "stylesheet.json")
        self.assertEqual(from_accepted(changeset, sheet), [])

    def test_a_query_files_nothing(self):
        made = change(kind="query", original="bpm", replacement="", category="style")
        changeset = self.make_set(made)
        changeset.resolve(made.id, "accepted")
        sheet = StyleSheet.open(self.dir / "stylesheet.json")
        self.assertEqual(from_accepted(changeset, sheet), [])

    def test_the_filed_decision_carries_its_reason_and_where_it_came_from(self):
        made = change(reason="the book writes MIDI in capitals 112 times and in lower case 4")
        changeset = self.make_set(made)
        changeset.resolve(made.id, "accepted")
        sheet = StyleSheet.open(self.dir / "stylesheet.json")
        entry = from_accepted(changeset, sheet)[0]
        self.assertEqual(entry.reason, made.reason)
        self.assertIn(made.id, entry.source)
        self.assertIn("page 4", entry.source)

    def test_the_reason_survives_a_round_trip_through_the_file(self):
        made = change(reason="the book writes it in capitals")
        changeset = self.make_set(made)
        changeset.resolve(made.id, "accepted")
        path = self.dir / "stylesheet.json"
        sheet = StyleSheet.open(path)
        from_accepted(changeset, sheet)
        sheet.save()
        again = StyleSheet.open(path)
        self.assertEqual(again.entries[0].reason, "the book writes it in capitals")
        self.assertEqual(again.entries[0].source, f"change {made.id} on page 4")


if __name__ == "__main__":
    unittest.main()