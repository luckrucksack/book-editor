"""Taking change records from another program.

The verification engine finds things by computing, and its findings arrive as
records. What these tests hold is the door: a record naming words that are on
the page is taken and anchored to them, and a record that points at nothing is
refused and named rather than stored. A record that points at nothing would
draw a box around nothing and put an edit somewhere else.
"""

from __future__ import annotations

import contextlib
import io
import json
import re
import unittest
from pathlib import Path
from unittest import mock

from tests._fixture import ScratchCase, StoreDouble

from viewer import cli
from viewer.intake import read_submission, submit, take
from viewer.model import CATEGORIES, KINDS, ChangeError, ChangeSet
from viewer.pages import Book
from viewer.consistency import StyleSheet
from viewer.server import ReviewApp

PAGE_ONE = [
    "An interval is the pitch distance between two pitches in semitones.",
    "The chord is C E G, and the root moves by five semitones.",
]

REPO = Path(__file__).resolve().parent.parent
SCHEMA_DOC = REPO / "docs" / "change-record-schema.md"


class Surface:
    """The two things intake asks of a surface, over a PDF built in scratch."""

    def __init__(self, pdf: Path, store_dir: Path):
        self.book = Book(pdf, None)
        self.changes = ChangeSet.open(store_dir / "changes.json", None)
        self.store = StoreDouble(store_dir)


def record(**overrides) -> dict:
    fields = dict(
        page=1,
        kind="replace",
        category="claim",
        original="five semitones.",
        replacement="seven semitones",
        reason=(
            "the text says the root moves by five semitones; C to G is seven. "
            "Computed from the pitches on this page: 60 and 67"
        ),
    )
    fields.update(overrides)
    return fields


class Door(ScratchCase):
    def setUp(self) -> None:
        super().setUp()
        page = self.pdf(PAGE_ONE)
        self.surface = Surface(page, self.dir / "store")

    # -- the record that holds ------------------------------------------------

    def test_a_record_naming_words_that_are_on_the_page_is_taken(self):
        result = take([record()], self.surface)
        self.assertTrue(result.ok)
        self.assertEqual(len(result.added), 1)
        self.assertEqual(result.added[0].original, "five semitones.")
        self.assertEqual(result.added[0].category, "claim")

    def test_the_anchor_is_resolved_from_the_page_and_has_real_boxes(self):
        taken = take([record()], self.surface).added[0]
        self.assertFalse(taken.anchor.page_level)
        self.assertTrue(taken.anchor.boxes)
        self.assertEqual(taken.anchor.page, 1)

    def test_a_claim_carries_its_computation_in_the_reason(self):
        # This is the category the verification engine exists to use. The reason
        # is the working, because the editor is being asked to accept a
        # conclusion they did not reach themselves.
        made = record(category="claim")
        taken = take([made], self.surface).added[0]
        self.assertIn("60 and 67", taken.reason)

    def test_a_record_arrives_proposed_and_undecided(self):
        taken = take([record()], self.surface).added[0]
        self.assertEqual(taken.status, "proposed")
        self.assertIsNone(taken.resolved)

    def test_a_query_with_no_span_is_anchored_to_the_whole_page(self):
        made = record(kind="query", original="", replacement="",
                      category="layout", reason="this page holds no text at all")
        result = take([made], self.surface)
        self.assertTrue(result.ok)
        self.assertTrue(result.added[0].anchor.page_level)

    def test_the_same_record_submitted_twice_is_taken_once(self):
        first = take([record()], self.surface)
        second = take([record()], self.surface)
        self.assertEqual(len(first.added), 1)
        self.assertEqual(second.added, [])
        self.assertEqual(second.duplicates, [1])
        self.assertTrue(second.ok)

    # -- the records that do not hold -----------------------------------------

    def test_a_span_that_is_not_on_the_page_is_refused(self):
        result = take([record(original="the quick brown fox")], self.surface)
        self.assertFalse(result.ok)
        self.assertEqual(result.added, [])
        self.assertIn("page 1 does not contain", result.refused[0].why)

    def test_the_refusal_names_the_page_and_how_many_words_were_read(self):
        result = take([record(original="the quick brown fox")], self.surface)
        why = result.refused[0].why
        self.assertIn("page 1", why)
        self.assertIn("words were read", why)
        self.assertIn("the quick brown fox", why)

    def test_a_refused_record_never_reaches_the_store(self):
        before = len(self.surface.changes.changes)
        take([record(original="the quick brown fox")], self.surface)
        self.assertEqual(len(self.surface.changes.changes), before)

    def test_a_refusal_does_not_stop_the_records_that_do_hold(self):
        result = take(
            [record(original="the quick brown fox"), record(original="five semitones.")],
            self.surface,
        )
        self.assertEqual(len(result.added), 1)
        self.assertEqual(len(result.refused), 1)
        self.assertFalse(result.ok)

    def test_each_required_field_is_named_when_it_is_missing(self):
        for field in ("page", "kind", "category", "reason"):
            with self.subTest(field=field):
                made = record()
                del made[field]
                result = take([made], self.surface)
                self.assertFalse(result.ok)
                self.assertIn(field, result.refused[0].why)

    def test_an_unknown_category_is_refused_and_the_list_is_given(self):
        result = take([record(category="vibes")], self.surface)
        self.assertFalse(result.ok)
        self.assertIn("vibes", result.refused[0].why)
        self.assertIn("claim", result.refused[0].why)

    def test_an_unknown_kind_is_refused_and_the_list_is_given(self):
        result = take([record(kind="rewrite")], self.surface)
        self.assertFalse(result.ok)
        self.assertIn("rewrite", result.refused[0].why)

    def test_a_page_that_is_not_in_the_book_is_refused(self):
        result = take([record(page=9)], self.surface)
        self.assertFalse(result.ok)
        self.assertIn("page must be a number from 1 to 1", result.refused[0].why)

    def test_a_replacement_that_changes_nothing_is_refused(self):
        made = record(kind="replace", original="five semitones.", replacement="")
        result = take([made], self.surface)
        self.assertFalse(result.ok)
        self.assertIn("replacement", result.refused[0].why)

    def test_a_query_that_proposes_a_replacement_is_refused(self):
        made = record(kind="query", replacement="seven semitones")
        result = take([made], self.surface)
        self.assertFalse(result.ok)
        self.assertIn("proposes nothing", result.refused[0].why)

    def test_every_refusal_is_counted_and_indexed(self):
        result = take(
            [record(original="not on this page"), record(category="vibes"), record()],
            self.surface,
        )
        self.assertEqual([r.index for r in result.refused], [1, 2])
        self.assertEqual(len(result.added), 1)

    # -- fields the producer must not send ------------------------------------

    def test_geometry_sent_by_a_producer_is_ignored_and_named(self):
        made = record(anchor={"page": 1, "rect": [0, 0, 1, 1]}, rect=[0, 0, 1, 1])
        result = take([made], self.surface)
        self.assertTrue(result.ok)
        self.assertIn("anchor", result.ignored)
        self.assertIn("rect", result.ignored)
        # The anchor is the page's, not the producer's.
        self.assertNotEqual(list(result.added[0].anchor.rect), [0.0, 0.0, 1.0, 1.0])

    def test_an_id_and_a_status_sent_by_a_producer_are_ignored_and_named(self):
        made = record(id="cdeadbeef", status="accepted")
        result = take([made], self.surface)
        self.assertTrue(result.ok)
        self.assertIn("id", result.ignored)
        self.assertIn("status", result.ignored)
        self.assertNotEqual(result.added[0].id, "cdeadbeef")
        self.assertEqual(result.added[0].status, "proposed")

    # -- the file -------------------------------------------------------------

    def write_submission(self, records, **envelope) -> Path:
        body = {"producer": "W3 verification engine", "records": records}
        body.update(envelope)
        path = self.dir / "findings.json"
        path.write_text(json.dumps(body), encoding="utf-8")
        return path

    def test_a_submission_file_is_read_and_its_records_taken(self):
        path = self.write_submission([record()])
        result = submit(path, self.surface)
        self.assertTrue(result.ok)
        self.assertEqual(len(result.added), 1)
        self.assertEqual(result.producer, "W3 verification engine")

    def test_a_submission_that_does_not_name_its_producer_is_refused(self):
        path = self.dir / "findings.json"
        path.write_text(json.dumps({"records": [record()]}), encoding="utf-8")
        with self.assertRaises(ChangeError) as caught:
            read_submission(path)
        self.assertIn("producer", str(caught.exception))

    def test_a_submission_for_a_different_book_is_refused_whole(self):
        # Every span in it was found in another file, so none of it can be
        # trusted here. Refusing record by record would take the ones that
        # happen to match by accident.
        path = self.write_submission(
            [record()], book={"sha256": "0" * 64, "pages": 1}
        )
        with self.assertRaises(ChangeError) as caught:
            submit(path, self.surface)
        self.assertIn("different book", str(caught.exception))

    def test_a_submission_for_this_book_is_taken(self):
        path = self.write_submission(
            [record()],
            book={"sha256": self.surface.book.digest, "pages": self.surface.book.pages},
        )
        self.assertTrue(submit(path, self.surface).ok)

    def test_a_file_that_is_not_json_is_refused_with_the_reason(self):
        path = self.dir / "findings.json"
        path.write_text("not json at all", encoding="utf-8")
        with self.assertRaises(ChangeError) as caught:
            read_submission(path)
        self.assertIn("not readable JSON", str(caught.exception))

    def test_a_submission_must_hold_a_list_of_records(self):
        path = self.dir / "findings.json"
        path.write_text(json.dumps({"producer": "W3", "records": {}}), encoding="utf-8")
        with self.assertRaises(ChangeError) as caught:
            read_submission(path)
        self.assertIn("records", str(caught.exception))


class Reaching(ScratchCase):
    """A producer's file has to reach the panel, not only the store.

    The load command writes records while the review app is running. If the app
    keeps serving the set it read at startup, a finding that arrived is a
    finding nobody sees, and that reads as a load that did nothing.
    """

    def setUp(self) -> None:
        super().setUp()
        page = self.pdf(PAGE_ONE)
        self.surface = Surface(page, self.dir / "store")
        # The app is built first, as it is when the server starts, and the load
        # command then writes to the same store behind its back.
        self.app = ReviewApp(
            self.surface.book,
            self.surface.changes,
            StyleSheet.open(self.dir / "store" / "stylesheet.json"),
        )

    def submission(self, records) -> Path:
        path = self.dir / "findings.json"
        path.write_text(
            json.dumps({"producer": "W3 verification engine", "records": records}),
            encoding="utf-8",
        )
        return path

    def test_a_record_the_load_command_wrote_appears_in_the_panel(self):
        before = len(self.app.changes_payload()["changes"])
        submit(self.submission([record()]), self.surface)
        arrived = self.app.changes_payload()["changes"]
        self.assertEqual(len(arrived), before + 1)
        self.assertEqual(arrived[-1]["category"], "claim")
        self.assertEqual(arrived[-1]["status"], "proposed")

    def test_the_record_arrives_on_the_page_it_names_with_a_resolved_anchor(self):
        submit(self.submission([record()]), self.surface)
        served = self.app.changes_payload()["changes"][-1]
        self.assertEqual(served["page"], 1)
        self.assertFalse(served["anchor"]["page_level"])
        self.assertTrue(served["anchor"]["boxes"])

    def test_the_counts_the_panel_shows_include_it(self):
        submit(self.submission([record()]), self.surface)
        self.assertEqual(self.app.changes_payload()["counts"]["proposed"], 1)

    def test_a_decision_made_in_the_panel_survives_the_next_read(self):
        taken = submit(self.submission([record()]), self.surface).added[0]
        self.app.resolve(taken.id, "accepted")
        served = {c["id"]: c["status"] for c in self.app.changes_payload()["changes"]}
        self.assertEqual(served[taken.id], "accepted")

    def test_a_refused_record_never_appears_in_the_panel(self):
        before = len(self.app.changes_payload()["changes"])
        result = submit(
            self.submission([record(original="the quick brown fox")]), self.surface
        )
        self.assertFalse(result.ok)
        self.assertEqual(len(self.app.changes_payload()["changes"]), before)


class Schema(unittest.TestCase):
    """The published schema is what a producer targets, so it cannot drift.

    These hold the document against the code. A category added in one place and
    not the other is a producer writing a record the viewer refuses.
    """

    def setUp(self) -> None:
        self.text = SCHEMA_DOC.read_text(encoding="utf-8")

    def test_the_document_exists_where_producers_are_told_to_look(self):
        self.assertTrue(SCHEMA_DOC.exists())

    def test_the_document_lists_every_category_the_code_accepts(self):
        block = re.search(r"^    (\w+)\s+\S.*(?:\n    \w+\s+\S.*)+", self.text, re.M)
        self.assertIsNotNone(block, "the categories block is not in the document")
        listed = [line.split()[0] for line in block.group(0).splitlines()]
        self.assertEqual(sorted(listed), sorted(CATEGORIES))

    def test_the_document_lists_every_kind_the_code_accepts(self):
        for kind in KINDS:
            with self.subTest(kind=kind):
                self.assertIn(f"`{kind}`", self.text)

    def test_the_document_says_a_producer_sends_no_geometry(self):
        self.assertIn("It never supplies coordinates", self.text)

    def test_the_document_says_what_gets_a_record_refused(self):
        self.assertIn("What gets a record refused", self.text)


class DryRun(ScratchCase):
    """A dry run has to say, in its own output, that it wrote nothing.

    What a producer reads is the output, not the store. A count of records taken
    printed above a list of them is a receipt for work that has not happened, and
    the only thing separating it from a real run was a line that was absent
    rather than a line that said so.
    """

    def setUp(self) -> None:
        super().setUp()
        self.pdf_path = self.pdf(PAGE_ONE)
        self.surface = Surface(self.pdf_path, self.dir / "store")

    def intake(self, *flags) -> tuple[int, str]:
        """Run the real command line over a submission and read what it printed."""
        submission = self.dir / "findings.json"
        submission.write_text(
            json.dumps({"producer": "W3 verification engine", "records": [record()]}),
            encoding="utf-8",
        )
        out = io.StringIO()
        with mock.patch("viewer.cli.Surface", return_value=self.surface):
            with contextlib.redirect_stdout(out):
                code = cli.main(
                    [
                        "intake",
                        str(submission),
                        "--source", str(self.pdf_path),
                        "--store", str(self.dir / "store"),
                        *flags,
                    ]
                )
        return code, out.getvalue()

    def stored(self) -> list[dict]:
        path = self.dir / "store" / "changes.json"
        if not path.exists():
            return []
        return json.loads(path.read_text(encoding="utf-8"))["changes"]

    def test_a_dry_run_says_in_its_own_output_that_nothing_was_written(self):
        code, text = self.intake("--dry-run")
        self.assertEqual(code, 0)
        self.assertIn("nothing was written", text)
        self.assertIn("without --dry-run", text)

    def test_a_dry_run_does_not_count_records_as_taken(self):
        _, text = self.intake("--dry-run")
        self.assertNotIn("taken", text)
        self.assertIn("would land", text)

    def test_a_dry_run_writes_nothing(self):
        self.intake("--dry-run")
        self.assertEqual(self.stored(), [])

    def test_a_dry_run_still_lists_what_it_would_take(self):
        # Seeing what would be taken is the whole point of the flag.
        _, text = self.intake("--dry-run")
        self.assertIn("  + ", text)

    def test_a_real_run_says_what_it_took_and_where_it_went(self):
        code, text = self.intake()
        self.assertEqual(code, 0)
        self.assertIn("1 taken", text)
        self.assertIn("written to", text)
        self.assertNotIn("DRY RUN", text)
        self.assertEqual(len(self.stored()), 1)


if __name__ == "__main__":
    unittest.main()