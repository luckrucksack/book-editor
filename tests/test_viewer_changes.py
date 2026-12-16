"""The change record: what it refuses, and what it keeps.

A record that is missing its reason, or that proposes a replacement without
saying what it replaces, is not an edit an editor can act on. These tests hold
that line, and check the file survives a round trip.
"""

from __future__ import annotations

import unittest

from tests._fixture import ScratchCase

from viewer.anchor import Anchor
from viewer.model import Change, ChangeSet, ChangeError, new_id


def anchor(page: int = 1, page_level: bool = False, side: str | None = None) -> Anchor:
    return Anchor(
        page=page,
        rect=(72.0, 72.0, 120.0, 84.0),
        boxes=[(72.0, 72.0, 120.0, 84.0)],
        before="the",
        after="fox",
        occurrence=1,
        side=side,
        page_level=page_level,
    )


def change(**overrides) -> Change:
    fields = dict(
        id=new_id(),
        page=1,
        kind="replace",
        category="style",
        original="quick brown",
        replacement="swift brown",
        reason="house style prefers the shorter adjective",
        anchor=anchor(),
    )
    fields.update(overrides)
    return Change(**fields)


class Rules(unittest.TestCase):
    def test_a_replacement_needs_both_halves(self):
        with self.assertRaises(ChangeError):
            change(replacement="")
        with self.assertRaises(ChangeError):
            change(original="")

    def test_a_deletion_needs_the_text_to_delete(self):
        with self.assertRaises(ChangeError):
            change(kind="delete", original="", replacement="")

    def test_an_insertion_needs_the_text_to_insert(self):
        with self.assertRaises(ChangeError):
            change(kind="insert", original="fox", replacement="", anchor=anchor(side="after"))

    def test_every_change_carries_a_reason(self):
        with self.assertRaises(ChangeError) as caught:
            change(reason="   ")
        self.assertIn("reason", str(caught.exception))

    def test_a_query_may_not_propose_a_replacement(self):
        with self.assertRaises(ChangeError) as caught:
            change(kind="query", original="fox", replacement="cat")
        self.assertIn("query proposes nothing", str(caught.exception))

    def test_a_query_on_a_span_must_name_the_span(self):
        with self.assertRaises(ChangeError):
            change(kind="query", original="", replacement="", anchor=anchor())

    def test_a_page_level_query_needs_no_span(self):
        made = change(kind="query", original="", replacement="", anchor=anchor(page_level=True))
        self.assertEqual(made.kind, "query")

    def test_an_unknown_category_is_refused(self):
        with self.assertRaises(ChangeError):
            change(category="vibes")

    def test_an_unknown_kind_is_refused(self):
        with self.assertRaises(ChangeError):
            change(kind="rewrite")


class Set(ScratchCase):
    def test_a_set_survives_a_round_trip_through_its_file(self):
        path = self.dir / "changes.json"
        first = ChangeSet.open(path)
        made = change()
        first.add(made)
        first.resolve(made.id, "accepted")
        first.save()

        again = ChangeSet.open(path)
        self.assertEqual(len(again.changes), 1)
        self.assertEqual(again.changes[0].id, made.id)
        self.assertEqual(again.changes[0].status, "accepted")
        self.assertEqual(again.changes[0].anchor, made.anchor)
        self.assertIsNotNone(again.changes[0].resolved)

    def test_the_same_id_cannot_be_recorded_twice(self):
        changeset = ChangeSet.open(self.dir / "changes.json")
        made = change()
        changeset.add(made)
        with self.assertRaises(ChangeError):
            changeset.add(made)

    def test_resolving_something_that_is_not_there_is_refused(self):
        changeset = ChangeSet.open(self.dir / "changes.json")
        with self.assertRaises(ChangeError):
            changeset.resolve("c-nope", "accepted")

    def test_a_change_resolves_to_accepted_or_rejected_only(self):
        changeset = ChangeSet.open(self.dir / "changes.json")
        made = changeset.add(change())
        with self.assertRaises(ChangeError):
            changeset.resolve(made.id, "maybe")

    def test_the_counts_add_up(self):
        changeset = ChangeSet.open(self.dir / "changes.json")
        a = changeset.add(change())
        b = changeset.add(change())
        changeset.add(change())
        changeset.resolve(a.id, "accepted")
        changeset.resolve(b.id, "rejected")
        self.assertEqual(changeset.counts(), {"proposed": 1, "accepted": 1, "rejected": 1})
        self.assertEqual(len(changeset.unresolved()), 1)


if __name__ == "__main__":
    unittest.main()
