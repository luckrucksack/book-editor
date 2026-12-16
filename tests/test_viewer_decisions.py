"""Deciding a change, and taking a decision back.

A decision is the one act on this surface that is awkward to undo, so these tests
hold both directions: a change can be accepted, rejected, and put back among the
proposals, and each of those is a real answer over a real socket.

The failure they exist for: the review panel's Reopen button posted
`{"status": "proposed"}`, the model had no word for it and refused, and the refusal
escaped the request handler. The browser got no reply at all — an empty reply, not
even an error — while the store stayed untouched. A button that dies silently is
the hardest kind of breakage to see from a log, so the refusal is a test.
"""

from __future__ import annotations

import json
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from tests._fixture import ScratchCase, StoreDouble

from viewer.consistency import StyleEntry, StyleSheet
from viewer.intake import submit
from viewer.model import STATUSES, ChangeError, ChangeSet
from viewer.pages import Book
from viewer.server import ReviewApp, serve

PAGE_ONE = [
    "An interval is the pitch distance between two pitches in semitones.",
    "The chord is C E G, and the root moves by five semitones.",
]

WEB = Path(__file__).resolve().parent.parent / "viewer" / "web"


class Surface:
    """The two things the surface asks of a book and a store, over a scratch PDF."""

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
        reason="the text says the root moves by five semitones; C to G is seven.",
    )
    fields.update(overrides)
    return fields


class Deciding(ScratchCase):
    """The store takes every status the model allows, and says so when it cannot."""

    def setUp(self) -> None:
        super().setUp()
        self.surface = Surface(self.pdf(PAGE_ONE), self.dir / "store")
        self.sheet = StyleSheet.open(self.dir / "store" / "stylesheet.json")
        self.app = ReviewApp(self.surface.book, self.surface.changes, self.sheet)
        findings = self.dir / "findings.json"
        findings.write_text(
            json.dumps({"producer": "the decisions test", "records": [record()]}),
            encoding="utf-8",
        )
        self.change = submit(findings, self.surface).added[0]

    def filed(self) -> list[StyleEntry]:
        return [entry for entry in self.sheet.entries if entry.change_id == self.change.id]

    def test_every_status_the_model_allows_can_be_set(self):
        for status in STATUSES:
            with self.subTest(status=status):
                self.assertEqual(self.app.resolve(self.change.id, status).status, status)

    def test_a_reopened_change_carries_no_resolution_time(self):
        # A resolution time on a change nothing has decided reads as a decision
        # nobody made, so reopening clears it rather than leaving it standing.
        self.app.resolve(self.change.id, "accepted")
        self.assertIsNotNone(self.surface.changes.get(self.change.id).resolved)
        self.assertIsNone(self.app.resolve(self.change.id, "proposed").resolved)

    def test_a_status_the_model_has_no_word_for_is_refused(self):
        with self.assertRaises(ChangeError):
            self.app.resolve(self.change.id, "maybe")

    def test_a_change_that_is_not_there_is_refused(self):
        with self.assertRaises(ChangeError):
            self.app.resolve("c000000000", "accepted")

    def test_reopening_leaves_no_style_entry_naming_the_change(self):
        # The style sheet is derived from the accepted changes. An entry that
        # outlives the decision behind it asserts a ruling the store no longer
        # holds, which is the one thing a sheet kept for later must not do.
        self.app.resolve(self.change.id, "accepted")
        self.app.resolve(self.change.id, "proposed")
        self.assertEqual(self.filed(), [])

    def test_rejecting_takes_the_entry_back_too(self):
        self.app.resolve(self.change.id, "accepted")
        self.app.resolve(self.change.id, "rejected")
        self.assertEqual(self.filed(), [])

    def test_accepting_again_files_it_once_more(self):
        self.app.resolve(self.change.id, "accepted")
        once = len(self.filed())
        self.app.resolve(self.change.id, "proposed")
        self.app.resolve(self.change.id, "accepted")
        self.assertEqual(len(self.filed()), once)


def entry(term: str, treatment: str, change_id: str) -> StyleEntry:
    return StyleEntry(term=term, treatment=treatment, rejected=term,
                      reason=f"the book writes it {treatment!r}", change_id=change_id)


class TheSheet(unittest.TestCase):
    def test_dropping_a_change_takes_only_its_own_entries(self):
        sheet = StyleSheet(Path("/nonexistent/stylesheet.json"))
        mine = sheet.add(entry("midi", "MIDI", "c1"))
        theirs = sheet.add(entry("machine", "machines", "c2"))
        self.assertEqual(sheet.drop_for_change("c1"), [mine])
        self.assertEqual(sheet.entries, [theirs])

    def test_dropping_a_change_that_filed_nothing_changes_nothing(self):
        sheet = StyleSheet(Path("/nonexistent/stylesheet.json"))
        sheet.add(entry("midi", "MIDI", "c1"))
        self.assertEqual(sheet.drop_for_change("c9"), [])
        self.assertEqual(len(sheet.entries), 1)


class OverHTTP(ScratchCase):
    """A refused decision comes back as an answer, never as a dead connection."""

    def setUp(self) -> None:
        super().setUp()
        self.surface = Surface(self.pdf(PAGE_ONE), self.dir / "store")
        self.app = ReviewApp(
            self.surface.book,
            self.surface.changes,
            StyleSheet.open(self.dir / "store" / "stylesheet.json"),
        )
        findings = self.dir / "findings.json"
        findings.write_text(
            json.dumps({"producer": "the decisions test", "records": [record()]}),
            encoding="utf-8",
        )
        self.change = submit(findings, self.surface).added[0]

        self.server = serve(self.app, "127.0.0.1", 0)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.thread.join, 5)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def post(self, body: dict, change_id: str | None = None) -> tuple[int, dict]:
        url = f"http://127.0.0.1:{self.port}/api/changes/{change_id or self.change.id}/status"
        request = urllib.request.Request(
            url,
            data=json.dumps(body).encode("utf-8"),
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(request, timeout=10) as response:
                return response.status, json.loads(response.read())
        except urllib.error.HTTPError as error:
            return error.code, json.loads(error.read())

    def test_reopening_answers_with_the_change_as_a_proposal(self):
        self.post({"status": "accepted"})
        status, body = self.post({"status": "proposed"})
        self.assertEqual(status, 200)
        self.assertEqual(body["change"]["status"], "proposed")
        self.assertEqual(body["change"]["id"], self.change.id)

    def test_the_answer_carries_the_counts_the_panel_shows(self):
        status, body = self.post({"status": "accepted"})
        self.assertEqual(status, 200)
        self.assertEqual(body["counts"]["accepted"], 1)

    def test_a_status_the_model_has_no_word_for_is_an_answer_with_a_reason(self):
        status, body = self.post({"status": "maybe"})
        self.assertEqual(status, 422)
        self.assertEqual(body["error"], "change")
        self.assertIn("maybe", body["message"])
        for known in STATUSES:
            with self.subTest(status=known):
                self.assertIn(known, body["message"])

    def test_a_change_that_is_not_there_is_an_answer_with_a_reason(self):
        status, body = self.post({"status": "accepted"}, change_id="c000000000")
        self.assertEqual(status, 422)
        self.assertEqual(body["error"], "change")
        self.assertTrue(body["message"].strip())

    def test_the_round_trip_leaves_the_store_holding_the_last_decision(self):
        self.post({"status": "accepted"})
        self.post({"status": "rejected"})
        self.post({"status": "proposed"})
        served = {c["id"]: c["status"] for c in self.app.changes_payload()["changes"]}
        self.assertEqual(served[self.change.id], "proposed")


class TheReadersSide(unittest.TestCase):
    """The decision has to be reachable from the view Chris actually reads on."""

    def setUp(self) -> None:
        self.html = (WEB / "reader.html").read_text(encoding="utf-8")
        self.js = (WEB / "reader.js").read_text(encoding="utf-8")
        self.css = (WEB / "reader.css").read_text(encoding="utf-8")

    def test_the_reader_has_one_place_where_the_decisions_live(self):
        self.assertIn('id="decisions-body"', self.html)
        self.assertIn('id="decisions-head"', self.html)
        self.assertIn('id="decisions-count"', self.html)

    def test_all_three_acts_are_offered_on_every_record(self):
        for status in STATUSES:
            with self.subTest(status=status):
                self.assertRegex(
                    self.js, rf'\["{status}", "[A-Z][a-z]+"\]',
                    f"no button offers the {status} status",
                )

    def test_every_act_goes_through_the_status_endpoint(self):
        self.assertIn("/api/changes/${id}/status", self.js)

    def test_every_status_has_a_badge_that_draws_it(self):
        for status in STATUSES:
            with self.subTest(status=status):
                self.assertRegex(self.css, rf"\.badge\.{status}\b[^{{]*\{{",
                                 f"no rule draws a {status} badge")

    def test_a_decision_is_followed_by_a_fresh_read_of_the_page(self):
        # Accepting a replacement rewrites the right pane, so the page is re-read
        # from the store rather than patched in the browser.
        self.assertIn("await setPage(state.page);", self.js)

    def test_a_refused_decision_is_shown_rather_than_swallowed(self):
        self.assertIn("showToast(error.message);", self.js)


if __name__ == "__main__":
    unittest.main()
