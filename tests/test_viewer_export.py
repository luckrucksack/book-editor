"""Export: the draft is the book with the accepted changes applied, and no
draft is called final while a question is open.

The failure this file exists to prevent is a draft that silently drops a change
it could not apply, or one that calls itself final with something still
proposed.
"""

from __future__ import annotations

import unittest

from tests._fixture import ScratchCase

from viewer.anchor import Anchor, locate
from viewer.export import ExportError, apply_change, build, pattern_for, write
from viewer.model import BookRef, Change, ChangeSet, new_id

PAGE = (
    "the quick brown fox jumps over the lazy dog\n"
    "the lazy dog sleeps\n"
)


def anchor(page: int = 1, occurrence: int = 1, side: str | None = None) -> Anchor:
    return Anchor(page=page, rect=(0.0, 0.0, 10.0, 10.0), boxes=[(0.0, 0.0, 10.0, 10.0)],
                  before="", after="", occurrence=occurrence, side=side)

def change(**overrides) -> Change:
    occurrence = overrides.pop("occurrence", 1)
    side = overrides.pop("side", None)
    fields = dict(
        id=new_id(), page=1, kind="replace", category="style",
        original="quick brown", replacement="swift brown",
        reason="house style", anchor=anchor(occurrence=occurrence, side=side),
    )
    fields.update(overrides)
    return Change(**fields)


class Apply(unittest.TestCase):
    def test_a_replacement_lands_on_the_named_occurrence(self):
        # "the" appears at the start of line 1 and again in "over the lazy dog";
        # occurrence 2 is the second of those, on the first line.
        made = change(original="the", replacement="THE", occurrence=2)
        lines = apply_change(PAGE, made)[0].splitlines()
        self.assertEqual(lines[0], "the quick brown fox jumps over THE lazy dog")
        self.assertEqual(lines[1], "the lazy dog sleeps")

    def test_the_third_occurrence_is_the_one_on_the_second_line(self):
        made = change(original="the", replacement="THE", occurrence=3)
        self.assertEqual(apply_change(PAGE, made)[0].splitlines()[1], "THE lazy dog sleeps")

    def test_a_deletion_removes_the_span(self):
        made = change(kind="delete", original="lazy dog", replacement="")
        self.assertEqual(apply_change(PAGE, made)[0].splitlines()[0],
                         "the quick brown fox jumps over the ")

    def test_an_insertion_lands_after_its_neighbour(self):
        made = change(kind="insert", original="fox", replacement="suddenly", side="after")
        self.assertIn("fox suddenly jumps", apply_change(PAGE, made)[0])

    def test_an_insertion_lands_before_its_neighbour(self):
        made = change(kind="insert", original="jumps", replacement="suddenly", side="before")
        self.assertIn("fox suddenly jumps", apply_change(PAGE, made)[0])

    def test_a_query_never_touches_the_text(self):
        made = change(kind="query", original="lazy dog", replacement="")
        text, hit = apply_change(PAGE, made)
        self.assertEqual(text, PAGE)
        self.assertFalse(hit)

    def test_a_span_that_no_longer_matches_reports_a_miss(self):
        made = change(original="quick red", replacement="swift")
        self.assertFalse(apply_change(PAGE, made)[1])


class AnchorAgreesWithApply(ScratchCase):
    """The anchor and the edit must land on the same run of characters.

    The anchor is measured against the page's word list; the edit runs against
    the page's text. If those two disagree, the view marks one word while the
    draft changes another, and nothing in the record says so. This is the shape
    that bit: the page holds `$midi` and the word `midi` in a comment, and a
    word-boundary match finds the variable first.
    """

    LINE = "my $midi = 60 + $i; # get midi pitch numbers"

    def test_a_span_does_not_match_inside_a_perl_variable(self):
        matches = list(pattern_for("midi").finditer(self.LINE))
        self.assertEqual(len(matches), 1)
        start = matches[0].start()
        self.assertEqual(self.LINE[start : start + 4], "midi")
        self.assertEqual(self.LINE[start - 1], " ")

    def test_the_edit_lands_on_the_word_the_anchor_measured(self):
        doc, page = self.open(self.pdf([self.LINE]))
        anchor = locate(page, 1, "midi", occurrence=1)
        self.assertEqual(anchor.before, "get")
        self.assertEqual(anchor.after, "pitch")

        made = Change(
            id=new_id(), page=1, kind="replace", category="consistency",
            original="midi", replacement="MIDI", reason="capitals", anchor=anchor,
        )
        text, hit = apply_change(self.LINE, made)
        self.assertTrue(hit)
        self.assertEqual(text, "my $midi = 60 + $i; # get MIDI pitch numbers")
        self.assertIn("$midi", text)

    def test_an_anchor_that_is_not_on_the_page_is_refused(self):
        doc, page = self.open(self.pdf([self.LINE]))
        with self.assertRaises(Exception):
            locate(page, 1, "midi", occurrence=2)


class Draft(ScratchCase):
    def make_set(self, *changes: Change) -> ChangeSet:
        changeset = ChangeSet.open(self.dir / "changes.json",
                                   BookRef("test.pdf", "0" * 64, 1))
        for made in changes:
            changeset.add(made)
        return changeset

    def test_a_draft_with_a_proposed_change_is_not_final(self):
        changeset = self.make_set(change())
        draft = build(changeset, {1: PAGE})
        self.assertFalse(draft.final)
        self.assertIn("NOT FINAL", draft.banner)
        self.assertIn("1 change(s) still proposed", draft.banner)

    def test_a_draft_with_everything_resolved_is_final(self):
        made = change()
        changeset = self.make_set(made)
        changeset.resolve(made.id, "accepted")
        draft = build(changeset, {1: PAGE})
        self.assertTrue(draft.final)
        self.assertIn("swift brown", draft.pages[1])

    def test_a_rejected_change_is_left_out_of_the_draft(self):
        made = change()
        changeset = self.make_set(made)
        changeset.resolve(made.id, "rejected")
        draft = build(changeset, {1: PAGE})
        self.assertEqual(draft.pages[1], PAGE)
        self.assertTrue(draft.final)

    def test_an_accepted_change_that_cannot_be_applied_blocks_final(self):
        made = change(original="quick red", replacement="swift")
        changeset = self.make_set(made)
        changeset.resolve(made.id, "accepted")
        draft = build(changeset, {1: PAGE})
        self.assertFalse(draft.final)
        self.assertEqual(draft.pages[1], PAGE)
        # It belongs in `missed`, not in `skipped`: the editor accepted this one
        # and it did not land, which is a different fact from a declined change.
        self.assertIn(made.id, [c.id for c in draft.missed])
        self.assertNotIn(made.id, [c.id for c in draft.skipped])

    def test_writing_a_final_draft_is_refused_while_a_change_is_open(self):
        changeset = self.make_set(change())
        draft = build(changeset, {1: PAGE})
        with self.assertRaises(ExportError) as caught:
            write(draft, self.store(), require_final=True)
        self.assertIn("still proposed", str(caught.exception))

    def test_a_draft_that_is_not_final_still_writes(self):
        changeset = self.make_set(change())
        draft = build(changeset, {1: PAGE})
        written = write(draft, self.store())
        self.assertFalse(written.final)
        self.assertTrue(str(written.markdown).endswith("draft.md"))
        self.assertTrue(str(written.html).endswith("draft.html"))

    def test_a_final_draft_writes_under_its_own_name(self):
        made = change()
        changeset = self.make_set(made)
        changeset.resolve(made.id, "accepted")
        written = write(build(changeset, {1: PAGE}), self.store())
        self.assertTrue(written.final)
        self.assertTrue(str(written.markdown).endswith("final.md"))

    def test_queries_are_listed_in_the_change_log_and_change_nothing(self):
        made = change(kind="query", original="lazy dog", replacement="")
        changeset = self.make_set(made)
        changeset.resolve(made.id, "accepted")
        draft = build(changeset, {1: PAGE})
        self.assertEqual(draft.pages[1], PAGE)
        self.assertIn("Queries raised", draft.changelog())
        self.assertIn(made.reason, draft.changelog())

    def test_the_banner_reports_every_status(self):
        a, b, c = change(), change(), change()
        changeset = self.make_set(a, b, c)
        changeset.resolve(a.id, "accepted")
        changeset.resolve(b.id, "rejected")
        draft = build(changeset, {1: PAGE})
        self.assertIn("1 accepted, 1 rejected", draft.banner)


class Unanchored(ScratchCase):
    """A change that cannot be applied must be named, never dropped in silence.

    This is the load-bearing failure. An accepted change whose span has gone
    from the page is the one case where a draft can look finished while
    containing none of an edit the editor approved.
    """

    def build_with(self, *changes: Change):
        changeset = ChangeSet.open(self.dir / "changes.json",
                                   book=BookRef("book.pdf", "0" * 64, 1))
        changeset.changes = list(changes)
        return changeset, build(changeset, {1: PAGE})

    def test_an_accepted_change_that_cannot_be_applied_is_missed(self):
        made = change(original="a span that is not on the page")
        made.status = "accepted"
        changeset, draft = self.build_with(made)
        self.assertEqual([c.id for c in draft.missed], [made.id])
        self.assertEqual(draft.applied, [])

    def test_a_missed_change_is_not_lumped_in_with_the_declined_ones(self):
        missed = change(original="a span that is not on the page")
        missed.status = "accepted"
        declined = change(original="lazy dog")
        declined.status = "rejected"
        changeset, draft = self.build_with(missed, declined)
        self.assertEqual([c.id for c in draft.missed], [missed.id])
        self.assertEqual([c.id for c in draft.skipped], [declined.id])

    def test_a_draft_with_a_missed_change_is_not_final(self):
        made = change(original="a span that is not on the page")
        made.status = "accepted"
        changeset, draft = self.build_with(made)
        self.assertFalse(draft.final)
        self.assertIn("could not be applied", draft.banner)

    def test_the_change_log_gives_the_missed_change_its_own_section(self):
        made = change(original="a span that is not on the page")
        made.status = "accepted"
        changeset, draft = self.build_with(made)
        log = draft.changelog()
        self.assertIn("## Accepted, but not applied", log)
        self.assertIn(made.original, log)

    def test_writing_a_final_draft_refuses_and_names_the_missed_change(self):
        made = change(original="a span that is not on the page")
        made.status = "accepted"
        changeset, draft = self.build_with(made)
        with self.assertRaises(ExportError) as caught:
            write(draft, self.store(), require_final=True)
        message = str(caught.exception)
        self.assertIn(made.id, message)
        self.assertIn("could not be applied", message)
        self.assertNotIn("still proposed", message)

    def test_a_clean_draft_is_final_and_writes(self):
        made = change()
        made.status = "accepted"
        changeset, draft = self.build_with(made)
        self.assertTrue(draft.final)
        self.assertEqual(draft.missed, [])
        written = write(draft, self.store(), require_final=True)
        self.assertTrue(written.final)


if __name__ == "__main__":
    unittest.main()
