"""Tests for the verification engine.

Three things are load-bearing and each has a test that would fail if it broke.

The engine must be able to say no. A claim that is wrong has to come back
contradicted, so a verifier is run twice: once against the book's own value and
once against a deliberately wrong one, and the second must not pass.

A claim that cannot be settled has to come back unverifiable. Not verified, and
not missing.

And every span the emitter produces has to be a run of the page's own words. The
integration tests hand each record to the viewer's own `locate`, the same function
that anchors an edit made by hand, and require it to succeed.
"""

from __future__ import annotations

import dataclasses
import os
import subprocess
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from bverify import coverage, emit, midi, perl, theory, timing  # noqa: E402
from bverify.corpus import CLAIMS  # noqa: E402
from bverify.model import (  # noqa: E402
    Claim,
    ClaimError,
    Evidence,
    Finding,
    Kind,
    Verdict,
    VerifierError,
)
from bverify.verify import VERIFIERS, run_claim, tally  # noqa: E402
from tests._fixture import ScratchCase, make_pdf  # noqa: E402


def claim(**overrides) -> Claim:
    """A minimal valid claim, with whatever the test needs overridden."""
    base = dict(
        id="t",
        kind=Kind.CONSTANT,
        page=1,
        quote="C4 is 60",
        assertion="C4 is MIDI 60",
        verifier="pitch_midi",
        params={"name": "C4"},
        expected=60,
    )
    base.update(overrides)
    return Claim(**base)


class Model(unittest.TestCase):
    def test_exactly_three_verdicts(self) -> None:
        """The third verdict is the point. It must not be an alias of the others."""
        self.assertEqual(len(Verdict), 3)
        self.assertEqual(
            {v.value for v in Verdict}, {"verified", "contradicted", "unverifiable"}
        )

    def test_a_claim_cannot_be_edited_by_its_verifier(self) -> None:
        """Claim records are frozen, so a verifier cannot rewrite what it judges."""
        with self.assertRaises(dataclasses.FrozenInstanceError):
            claim().expected = 61  # type: ignore[misc]


class Reasons(unittest.TestCase):
    """A reason says why the change is proposed, and never what to type.

    The corrected words travel in the record's own `replacement` field, so a
    reason that spells them out is an instruction wearing a reason's clothes.
    One such string reached a note the book's author reads, which is why it is
    refused where the reason is built rather than left for a reader to catch.
    """

    def finding(self, reason: str, note: str | None = None) -> Finding:
        return Finding(
            claim=claim(note=note),
            verdict=Verdict.CONTRADICTED,
            reason=reason,
        )

    def test_a_reason_is_the_finding_reason_and_the_claim_note(self) -> None:
        got = emit.build_reason(self.finding("the value is wrong", note="it prints 62"), "60")
        self.assertEqual(got, "the value is wrong. it prints 62.")

    def test_the_replacement_is_never_written_into_the_reason(self) -> None:
        got = emit.build_reason(self.finding("the value is wrong"), "60")
        self.assertNotIn("60", got)

    def test_a_reason_carrying_an_instruction_is_refused(self) -> None:
        for reason in (
            "the value is wrong, the words here should read: 60",
            "the words here should read: 60",
        ):
            with self.assertRaises(emit.SpanError):
                emit.build_reason(self.finding(reason), "60")


class Differences(unittest.TestCase):
    """A comparison names what holds on every run, never one draw from many."""

    def test_a_fixed_program_is_compared_by_its_values(self) -> None:
        said = midi._difference(claim(expected={"count": 8}, params={}), {"count": 16})
        self.assertEqual(said, "the book says {'count': 8}, the file holds {'count': 16}")

    def test_a_randomised_program_does_not_print_the_pitches_it_drew(self) -> None:
        """The drawn pitches differ every run, so printing them reads as a
        measurement when it is one sample. The count and the velocity hold."""
        c = claim(expected={"count": 8}, params={"randomised": True, "velocity_range": [80, 119]})
        got = {"count": 16, "outside_scale": [82, 91, 93, 96], "outside_velocity": [120]}
        said = midi._difference(c, got)
        for drawn in ("82", "91", "93", "96", "outside_scale"):
            self.assertNotIn(drawn, said)
        self.assertIn("16 notes where the page's file holds 8", said)
        self.assertIn("velocity 120", said)
        self.assertIn("80 to 119", said)


class Arithmetic(unittest.TestCase):
    def test_half_a_tick_rounds_up(self) -> None:
        """Python's round() would give 12 here; a sequencer rounds up."""
        self.assertEqual(timing.ticks(0.5, 96), 48)
        self.assertEqual(timing.ticks(0.5, 25), 13)
        self.assertEqual(timing.ticks(0.25, 96), 24)

    def test_pan_centre_is_computed_not_quoted(self) -> None:
        verdict, reason, evidence = timing.verify_midpoint(
            claim(verifier="midpoint", params={"low": 0, "high": 127}, expected=64)
        )
        self.assertIs(verdict, Verdict.VERIFIED)
        self.assertIn("63.5", evidence.detail)

    def test_a_wrong_pan_centre_is_contradicted(self) -> None:
        verdict, _, _ = timing.verify_midpoint(
            claim(verifier="midpoint", params={"low": 0, "high": 127}, expected=63)
        )
        self.assertIs(verdict, Verdict.CONTRADICTED)

    def test_seven_bits_hold_128_values(self) -> None:
        verdict, _, _ = timing.verify_bit_range(
            claim(verifier="bit_range", params={"bits": 7, "count": True}, expected=128)
        )
        self.assertIs(verdict, Verdict.VERIFIED)

    def test_a_four_bit_field_is_16_channels(self) -> None:
        verdict, _, _ = timing.verify_bit_range(
            claim(verifier="bit_range", params={"bits": 4}, expected=[0, 15])
        )
        self.assertIs(verdict, Verdict.VERIFIED)


class Theory(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        try:
            import music21  # noqa: F401
        except ImportError as exc:  # pragma: no cover - environment dependent
            raise unittest.SkipTest(f"music21 is not installed: {exc}")

    def test_an_unknown_mode_raises_rather_than_guessing(self) -> None:
        """A silent fall back to major would turn an unknown mode into a wrong answer."""
        with self.assertRaises(VerifierError):
            theory.scale_for("hungarian minor", "C")

    def test_a_wrong_scale_spelling_is_contradicted(self) -> None:
        good = claim(
            verifier="scale_spelling",
            params={"tonic": "C", "mode": "major"},
            expected=["C", "D", "E", "F", "G", "A", "B"],
        )
        wrong_names = dataclasses.replace(good, expected=["C", "D", "E", "F", "G", "A", "A"])
        self.assertIs(run_claim(good).verdict, Verdict.VERIFIED)
        self.assertIs(run_claim(wrong_names).verdict, Verdict.CONTRADICTED)

    def test_a_scale_claim_with_the_wrong_number_of_notes_is_contradicted(self) -> None:
        """The computed count must come from the scale, not from the claim.

        A verifier that trims its own answer to the length of the claim's
        expectation can never contradict a claim that names too many notes,
        because it supplies exactly that many.
        """
        good = claim(
            verifier="scale_spelling",
            params={"tonic": "C", "mode": "major"},
            expected=["C", "D", "E", "F", "G", "A", "B"],
        )
        too_many = dataclasses.replace(
            good, expected=["C", "D", "E", "F", "G", "A", "B", "C"]
        )
        finding = run_claim(too_many)
        self.assertIs(finding.verdict, Verdict.CONTRADICTED)
        self.assertEqual(len(finding.evidence.result), 7)

    def test_a_broken_note_name_is_unverifiable_not_verified(self) -> None:
        """A toolchain that cannot answer reports that, and never a pass."""
        finding = run_claim(
            claim(verifier="pitch_midi", params={"name": "not a note"}, expected=60)
        )
        self.assertIs(finding.verdict, Verdict.UNVERIFIABLE)
        self.assertIsNone(finding.evidence)


class DeliberateErrors(ScratchCase):
    """The engine has to be able to say no, on claims it cannot fudge."""

    def test_a_wrong_pitch_is_contradicted(self) -> None:
        wrong = claim(expected=61)
        finding = run_claim(wrong)
        self.assertIs(finding.verdict, Verdict.CONTRADICTED)
        self.assertIn("61", finding.reason)
        self.assertEqual(finding.evidence.result, 60)

    def test_a_wrong_interval_is_contradicted(self) -> None:
        wrong = claim(
            verifier="interval", params={"name": "M3"}, expected=3, assertion="a major 3rd is 3"
        )
        self.assertIs(run_claim(wrong).verdict, Verdict.CONTRADICTED)

    def test_a_wrong_tick_count_is_contradicted(self) -> None:
        wrong = claim(
            verifier="duration_table",
            params={"rows": {"qn": 1}, "ppqs": [96]},
            expected={"qn": [1, 100]},
            assertion="a quarter note is 100 ticks",
        )
        self.assertIs(run_claim(wrong).verdict, Verdict.CONTRADICTED)

    def test_a_claim_naming_a_verifier_that_does_not_exist_raises(self) -> None:
        """Skipping it would be the silent pass this package exists to prevent."""
        with self.assertRaises(ClaimError):
            run_claim(claim(verifier="no_such_verifier"))


class PerlVersions(unittest.TestCase):
    """A snippet that will not run has two causes, and only one is the book's fault.

    The book is wrong, or this machine's perl is older than the book requires.
    Reporting the second as the first sends the author looking in the wrong place,
    so the verdicts have to differ.
    """

    def test_failing_on_every_perl_is_contradicted(self) -> None:
        broken = claim(
            verifier="perl_runs",
            params={"code": "exit 3;"},
            expected="exit 0",
            assertion="the example runs",
        )
        finding = run_claim(broken)
        self.assertIs(finding.verdict, Verdict.CONTRADICTED)
        self.assertEqual(finding.evidence.result, [3] * (1 + len(perl.other_perls())))
        self.assertIn("every perl this machine has", finding.reason)

    def test_a_snippet_that_runs_on_every_perl_is_verified(self) -> None:
        fine = claim(
            verifier="perl_runs",
            params={"code": 'print "ok\\n";'},
            expected="exit 0",
            assertion="the example runs",
        )
        self.assertIs(run_claim(fine).verdict, Verdict.VERIFIED)

    @unittest.skipUnless(
        perl.other_perls(), "needs a second perl at or above the version the book names"
    )
    def test_failing_only_on_the_older_perl_is_version_dependent(self) -> None:
        """The case the rule exists for: not a book error, so not reported as one."""
        newer_only = claim(
            verifier="perl_runs",
            params={"code": 'use v5.40; print "ok\\n";'},
            expected="exit 0",
            assertion="the example runs",
        )
        finding = run_claim(newer_only)
        self.assertIs(finding.verdict, Verdict.UNVERIFIABLE)
        self.assertIn("version difference", finding.reason)
        self.assertIn(0, finding.evidence.result)
        self.assertIn(255, finding.evidence.result)


class TheVersionQuestion(unittest.TestCase):
    """A defect in an example is not a statement about the version the book asks for.

    The preamble names a modern perl and gives "use v5.40" as an example of a
    version identifier, so the sentence says how the examples are written rather
    than setting a floor. A reader who takes the name as a floor installs a perl
    they do not need. Running the examples settles it, and the answer is a fact
    about the book rather than a fault in it: nothing here needs the newer perl,
    so the claim holds. A snippet that fails on both perls is a defect in that
    snippet, it is named here, and it has its own record.
    """

    def _question(self) -> Claim:
        return next(c for c in CLAIMS if c.verifier == "corpus_runs")

    def test_nothing_needing_a_newer_perl_is_a_verified_claim(self) -> None:
        finding = run_claim(self._question())
        self.assertIs(finding.verdict, Verdict.VERIFIED)
        self.assertIn("older than", finding.reason)

    def test_a_defect_is_named_as_a_defect_rather_than_a_version_requirement(self) -> None:
        reason = run_claim(self._question()).reason
        if "as well" in reason:
            self.assertIn("defect rather than a version requirement", reason)


class Corpus(unittest.TestCase):
    def test_ids_are_unique(self) -> None:
        ids = [c.id for c in CLAIMS]
        self.assertEqual(len(ids), len(set(ids)))

    def test_every_claim_names_a_real_verifier(self) -> None:
        unknown = {c.verifier for c in CLAIMS} - set(VERIFIERS)
        self.assertEqual(unknown, set())

    def test_every_claim_quotes_words_and_names_a_page(self) -> None:
        for c in CLAIMS:
            self.assertTrue(c.quote.strip(), f"{c.id} quotes nothing")
            self.assertGreaterEqual(c.page, 1, f"{c.id} names no page")

    def test_the_three_outcomes_are_all_exercised(self) -> None:
        counts = tally(run_claim(c) for c in CLAIMS)
        for verdict in Verdict:
            self.assertGreater(counts[verdict.value], 0, f"no claim reaches {verdict.value}")


class Snapping(ScratchCase):
    """A quote becomes a run of the page's own words, or it becomes nothing."""

    def setUp(self) -> None:
        super().setUp()
        path = make_pdf(
            ["Musical Creativity with Perl", "Middle C is MIDI pitch number 60."],
            name="snap.pdf",
        )
        import pymupdf

        self.doc = pymupdf.open(path)
        self.addCleanup(self.doc.close)
        from viewer.anchor import page_words

        self.words = page_words(self.doc[0])

    def test_a_whole_word_quote_comes_back_as_itself(self) -> None:
        span, repeats = emit.snap(self.words, "Creativity")
        self.assertEqual(span, "Creativity")
        self.assertEqual(repeats, 1)

    def test_a_fragment_inside_a_word_snaps_out_to_the_whole_word(self) -> None:
        """Snapping can only widen, so it can never invent text the page lacks."""
        span, _ = emit.snap(self.words, "reativit")
        self.assertEqual(span, "Creativity")

    def test_a_fragment_straddling_two_words_snaps_out_to_both(self) -> None:
        span, _ = emit.snap(self.words, "l Creativi")
        self.assertEqual(span, "Musical Creativity")

    def test_a_quote_spanning_a_line_break_resolves(self) -> None:
        span, _ = emit.snap(self.words, "pitch number 60")
        self.assertEqual(span, "pitch number 60.")

    def test_words_not_on_the_page_raise(self) -> None:
        with self.assertRaises(emit.SpanError):
            emit.snap(self.words, "a sentence that is not on this page")

    def test_an_empty_quote_raises(self) -> None:
        with self.assertRaises(emit.SpanError):
            emit.snap(self.words, "   ")


class Records(ScratchCase):
    """The record shape is the viewer's, not this package's."""

    def setUp(self) -> None:
        super().setUp()
        path = make_pdf(["A C Major triad consists of pitches 60 (C4), 64 (E4), and 67 (G4)."],
                        name="rec.pdf")
        import pymupdf

        self.doc = pymupdf.open(path)
        self.addCleanup(self.doc.close)
        from viewer.anchor import page_words

        self.words = page_words(self.doc[0])

    def _finding(self, verdict: Verdict, **overrides) -> Finding:
        base = dict(
            id="r",
            kind=Kind.CHORD,
            page=1,
            quote="pitches 60 (C4), 64 (E4), and 67 (G4)",
            assertion="a C major triad is 60, 64 and 67",
            verifier="chord_pitch_classes",
            params={"notes": ["C4", "E4", "G4"]},
            expected=[0, 4, 7],
        )
        base.update(overrides)
        return Finding(
            claim=Claim(**base),
            verdict=verdict,
            reason="the computed value is 60, 64 and 67",
            evidence=Evidence(method="music21 10.5.2", detail="chord pitch classes [0, 4, 7]", result=[0, 4, 7]),
        )

    def test_a_verified_finding_produces_no_record(self) -> None:
        submission, refusals = emit.submission(
            [self._finding(Verdict.VERIFIED)], {1: self.words}, Path("x.pdf"), "0" * 64, 1
        )
        self.assertEqual(submission["records"], [])
        self.assertEqual(refusals, [])

    def test_a_contradicted_claim_with_a_fix_becomes_a_replace(self) -> None:
        record = emit.record_for(
            self._finding(Verdict.CONTRADICTED, fix="# {result}"), self.words
        )
        self.assertEqual(record["kind"], "replace")
        self.assertEqual(record["replacement"], "# 0, 4, 7")

    def test_a_contradicted_claim_with_no_fix_becomes_a_query(self) -> None:
        record = emit.record_for(self._finding(Verdict.CONTRADICTED), self.words)
        self.assertEqual(record["kind"], "query")
        self.assertNotIn("replacement", record)

    def test_an_unverifiable_claim_is_reported_as_a_query(self) -> None:
        record = emit.record_for(self._finding(Verdict.UNVERIFIABLE), self.words)
        self.assertEqual(record["kind"], "query")
        self.assertNotIn("replacement", record)

    def test_the_store_owns_these_fields_and_none_of_them_is_sent(self) -> None:
        record = emit.record_for(self._finding(Verdict.CONTRADICTED), self.words)
        for field in emit.STORE_FIELDS:
            self.assertNotIn(field, record)

    def test_the_categories_and_kinds_are_the_viewers_own(self) -> None:
        from viewer.model import CATEGORIES, KINDS

        self.assertEqual(emit.CATEGORIES, CATEGORIES)
        self.assertEqual(emit.KINDS, KINDS)

    def test_a_category_the_viewer_does_not_know_is_refused(self) -> None:
        with self.assertRaises(emit.SpanError):
            emit.record_for(self._finding(Verdict.CONTRADICTED, category="vibes"), self.words)

    def test_a_quote_that_is_not_on_the_page_becomes_a_refusal_not_a_record(self) -> None:
        finding = self._finding(Verdict.CONTRADICTED, quote="words that are not on this page")
        submission, refusals = emit.submission(
            [finding], {1: self.words}, Path("x.pdf"), "0" * 64, 1
        )
        self.assertEqual(submission["records"], [])
        self.assertEqual(len(refusals), 1)
        self.assertIn("not among them", refusals[0].detail)


class FixTemplates(unittest.TestCase):
    def test_a_list_renders_comma_separated(self) -> None:
        self.assertEqual(emit.render_fix("# {result}", [60, 64, 67]), "# 60, 64, 67")

    def test_a_space_separated_result_renders_comma_separated(self) -> None:
        self.assertEqual(emit.render_fix("# {result_comma}", "60 64 67"), "# 60, 64, 67")

    def test_a_list_renders_space_separated(self) -> None:
        self.assertEqual(emit.render_fix("{result_space}", [60, 64, 67]), "60 64 67")

    def test_a_template_with_no_placeholder_is_a_literal(self) -> None:
        literal = "$score->n('wn', 60, 'V100');"
        self.assertEqual(emit.render_fix(literal, [1, 2]), literal)


@unittest.skipUnless(
    os.environ.get("BVERIFY_SKIP_BOOK") != "1",
    "the real book is needed for the anchoring integration tests",
)
class AgainstTheRealBook(unittest.TestCase):
    """The end-to-end proof: every span anchors through the viewer's own locator.

    These read the book the README pins by hash. If the file is not on this
    machine they skip rather than fail, because their absence is not a defect in
    the code under test.
    """

    @classmethod
    def setUpClass(cls) -> None:
        import pymupdf

        from bverify.book import locate

        try:
            cls.source = locate()
        except VerifierError as exc:
            raise unittest.SkipTest(str(exc))
        try:
            cls.doc = pymupdf.open(cls.source)
        except Exception:
            # iCloud evicts the source to a dataless placeholder, and a
            # placeholder opens as a corrupt PDF rather than as a missing file.
            # Ask for the bytes once, then report that the check could not look
            # instead of failing as though the engine were wrong.
            subprocess.run(["brctl", "download", str(cls.source)], capture_output=True)
            try:
                cls.doc = pymupdf.open(cls.source)
            except Exception as exc:
                raise unittest.SkipTest(f"the source cannot be read here: {exc}")

    @classmethod
    def tearDownClass(cls) -> None:
        if hasattr(cls, "doc"):
            cls.doc.close()

    def test_the_word_extraction_matches_the_viewers_own(self) -> None:
        """If these two ever disagree, a span could resolve here and be refused there."""
        from bverify.cli import _words
        from viewer.anchor import page_words

        for index, page in enumerate(self.doc, 1):
            mine = [(w.text, w.rect) for w in _words(page)]
            theirs = [(w.text, w.rect) for w in page_words(page)]
            self.assertEqual(mine, theirs, f"page {index} tokenises differently")

    def test_every_record_anchors_through_the_viewers_locator(self) -> None:
        """The contract, checked with the viewer's code rather than a copy of it."""
        from viewer.anchor import locate
        from viewer.errors import AnchoringError

        findings = [run_claim(c) for c in CLAIMS]
        pages = {}
        for finding in findings:
            number = finding.claim.page
            if number not in pages:
                pages[number] = _words_for(self.doc, number)
        submission, refusals = emit.submission(
            findings, pages, self.source, "0" * 64, self.doc.page_count
        )
        self.assertEqual(refusals, [], "a finding could not be anchored")
        self.assertGreater(len(submission["records"]), 0)
        for record in submission["records"]:
            try:
                anchor = locate(
                    self.doc[record["page"] - 1],
                    record["page"],
                    record["original"],
                    record.get("occurrence", 1),
                    record["kind"],
                    record.get("side"),
                )
            except AnchoringError as exc:  # pragma: no cover - the failure path
                self.fail(f"{record['original']!r} on page {record['page']}: {exc}")
            self.assertGreater(anchor.rect[2], anchor.rect[0])
            self.assertGreater(anchor.rect[3], anchor.rect[1])

    def test_the_claims_pages_exist(self) -> None:
        for c in CLAIMS:
            self.assertLessEqual(c.page, self.doc.page_count, f"{c.id} names a page past the end")


class CoverageOfTheBook(unittest.TestCase):
    """A page nothing looked at and a page that holds nothing read the same.

    They must not. Every page of the book is named, a page with nothing to compute
    against is named as nothing-to-check, and a page nobody declared is named as
    not-reached rather than dropped from the record.
    """

    def test_the_declarations_run_from_the_first_page_without_a_gap(self) -> None:
        numbers = [page.number for page in coverage.PAGES]
        self.assertEqual(numbers, list(range(1, len(numbers) + 1)))

    def test_every_page_of_the_book_is_named(self) -> None:
        rows = coverage.build(CLAIMS, 28)
        self.assertEqual([row.number for row in rows], list(range(1, 29)))
        self.assertEqual(
            [row.number for row in rows if row.status is coverage.Status.NOT_REACHED], []
        )

    def test_a_page_with_no_claim_and_no_declaration_is_not_reached(self) -> None:
        """The mechanism has to be able to say it, or an omission is invisible."""
        declared = len(coverage.PAGES)
        rows = coverage.build([], declared + 3)
        self.assertEqual(
            [row.number for row in rows if row.status is coverage.Status.NOT_REACHED],
            [declared + 1, declared + 2, declared + 3],
        )

    def test_a_declared_page_with_no_claim_is_nothing_to_check(self) -> None:
        rows = coverage.build([], 1)
        self.assertIs(rows[0].status, coverage.Status.NOTHING_TO_CHECK)

    def test_a_page_holding_a_claim_is_checked_and_counts_it(self) -> None:
        one = dataclasses.replace(CLAIMS[0], page=1)
        rows = coverage.build([one], 1)
        self.assertIs(rows[0].status, coverage.Status.CHECKED)
        self.assertEqual(rows[0].checked, 1)
        self.assertEqual(rows[0].claims, (CLAIMS[0].id,))

    def test_a_page_that_holds_a_claim_can_still_have_left_something_alone(self) -> None:
        """Checked and left-alone are different counts, and a page can have both."""
        rows = coverage.build(CLAIMS, 28)
        both = [row for row in rows if row.checked and row.left_alone]
        self.assertTrue(both, "no page both holds a claim and leaves content alone")

    def test_every_kind_left_alone_is_declared_and_gives_a_reason(self) -> None:
        for page in coverage.PAGES:
            for kind, detail in page.unchecked:
                self.assertIn(kind, coverage.KINDS)
                self.assertTrue(detail.strip(), f"page {page.number} gives no reason")

    def test_the_kinds_are_counted_and_the_largest_hole_comes_first(self) -> None:
        rows = coverage.build(CLAIMS, 28)
        kinds = coverage.skipped_kinds(rows)
        self.assertEqual(sum(count for _, count, _ in kinds), sum(r.left_alone for r in rows))
        counts = [count for _, count, _ in kinds]
        self.assertEqual(counts, sorted(counts, reverse=True))

    def test_the_record_names_every_page(self) -> None:
        rows = coverage.build(CLAIMS, 28)
        text = coverage.render(rows, 28)
        for number in range(1, 29):
            self.assertIn(f"**{number}**", text)

    def test_no_verifier_is_registered_without_a_claim_using_it(self) -> None:
        """Dead scaffolding: a verifier nothing calls is a check nobody made."""
        used = {claim.verifier for claim in CLAIMS}
        self.assertEqual(sorted(set(VERIFIERS) - used), [])


def _words_for(doc, number: int):
    from bverify.cli import _words

    return _words(doc[number - 1])


if __name__ == "__main__":
    unittest.main()
