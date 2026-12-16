"""The ingest's tests: text layer, shape census, coverage, anchors, the store rail.

They run on the interpreter that has PyMuPDF and use the standard library's
unittest, so there is nothing to install. Every PDF they read is built here, in
a scratch directory that prunes itself, and removed when the test ends. No test
touches the real book.

The census is the part worth reading. The book turned out to have no figures, and
these tests hold that verdict to a measurement rather than to a claim about what
the author described: the figure stage reports zero and carries its evidence, and
a drawing object that is not a filled rectangle is flagged instead of passed
over.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

import pymupdf  # noqa: E402

from bedit.anchors import extract_geometry, load_geometry, parse_span  # noqa: E402
from bedit.cli import parse_pages  # noqa: E402
from bedit.errors import BookError  # noqa: E402
from bedit.ingest import PAGES, SHAPES, check_coverage, run_ingest  # noqa: E402
from bedit.pdf import sha256, text_layer_report  # noqa: E402
from bedit.shapes import CODE_BLOCK, PAGE_BACKGROUND, census_page  # noqa: E402
from bedit.store import BookStore, find_repo  # noqa: E402
from tests._fixture import ScratchCase  # noqa: E402

GREY = (0.941, 0.941, 0.941)


class RepoCase(ScratchCase):
    """A test case with a throwaway git repo and a real store inside it."""

    def repo(self) -> Path:
        root = self.dir / "repo"
        (root / ".git").mkdir(parents=True)
        return root

    def book_store(self, relative: str = "book/run") -> BookStore:
        return BookStore.open(relative, self.repo())


class FigureStageTests(RepoCase):
    """The figure stage is a no-op. These are the promises that keeps."""

    def test_the_figure_stage_reports_zero_and_carries_its_evidence(self):
        if not shutil.which("markitdown"):
            self.skipTest("markitdown is not on the PATH")
        path = self.pdf(["Prose, and a code block.", "my $x = 1;"], "zero.pdf")
        store = self.book_store()

        report = run_ingest(path, store, min_markdown_chars=1, progress=lambda *a: None)

        self.assertEqual(report.shapes["figures"], 0)
        self.assertEqual(report.coverage.figures_found, 0)
        self.assertEqual(report.coverage.figures_described, 0)
        self.assertTrue(report.coverage.ok)
        # The evidence travels with the count, in the report and on disk.
        self.assertIn("line, a curve", report.shapes["method"])
        self.assertIn("zero by measurement", report.shapes["method"])
        written = json.loads((store.root / SHAPES).read_text())
        self.assertEqual(written["figures"], 0)
        self.assertEqual(written["method"], report.shapes["method"])
        self.assertEqual(written["pages"], 1)

    def test_the_census_names_the_code_blocks_it_did_find(self):
        path = self.dir / "code.pdf"
        doc = pymupdf.open()
        page = doc.new_page(width=612, height=792)
        page.draw_rect(page.rect, color=None, fill=(1.0, 1.0, 1.0))
        page.draw_rect(pymupdf.Rect(72, 200, 540, 216), color=None, fill=GREY)
        page.insert_text((72, 240), "my $score = setup_score(bpm => 120);")
        doc.save(path)
        doc.close()

        reopened = pymupdf.open(path)
        census = census_page(reopened[0], 1)
        self.assertEqual(census.figures, 0)
        self.assertEqual(census.classes()[CODE_BLOCK], 1)
        self.assertEqual(census.classes()[PAGE_BACKGROUND], 1)
        self.assertTrue(census.ok)
        self.assertIn("1 code-block", census.line())
        self.assertIn("0 figure(s)", census.line())
        reopened.close()

    def test_a_line_would_be_flagged_rather_than_passed_over(self):
        path = self.dir / "line.pdf"
        doc = pymupdf.open()
        page = doc.new_page(width=612, height=792)
        page.draw_line(pymupdf.Point(72, 300), pymupdf.Point(540, 300), color=(0, 0, 0))
        doc.save(path)
        doc.close()

        reopened = pymupdf.open(path)
        census = census_page(reopened[0], 1)
        self.assertFalse(census.ok)
        self.assertEqual(len(census.unknown), 1)
        self.assertIn("stroked or unfilled", census.unknown[0])
        self.assertIn("NOT CLASSIFIED", census.line())
        reopened.close()

    def test_a_coloured_curve_would_be_flagged_rather_than_passed_over(self):
        path = self.dir / "chart.pdf"
        doc = pymupdf.open()
        page = doc.new_page(width=612, height=792)
        page.draw_circle(pymupdf.Point(300, 400), 40, color=None, fill=(0.2, 0.4, 0.9))
        doc.save(path)
        doc.close()

        reopened = pymupdf.open(path)
        census = census_page(reopened[0], 1)
        self.assertFalse(census.ok)
        self.assertEqual(len(census.unknown), 1)
        reopened.close()

    def test_a_placed_image_would_be_flagged_rather_than_passed_over(self):
        path = self.dir / "image.pdf"
        doc = pymupdf.open()
        page = doc.new_page(width=612, height=792)
        png = pymupdf.open()
        png_page = png.new_page(width=100, height=100)
        png_page.draw_rect(png_page.rect, color=None, fill=(1, 0, 0))
        stream = png_page.get_pixmap(dpi=72).tobytes("png")
        png.close()
        page.insert_image(pymupdf.Rect(72, 300, 300, 500), stream=stream)
        doc.save(path)
        doc.close()

        reopened = pymupdf.open(path)
        census = census_page(reopened[0], 1)
        self.assertFalse(census.ok)
        self.assertTrue(any("placed image" in entry for entry in census.unknown))
        reopened.close()

    def test_a_coloured_bar_would_be_flagged_rather_than_read_as_shading(self):
        """A chart drawn as coloured rectangles is the case this census exists for."""
        path = self.dir / "bars.pdf"
        doc = pymupdf.open()
        page = doc.new_page(width=612, height=792)
        for index, height in enumerate((40, 72, 55)):
            page.draw_rect(
                pymupdf.Rect(100 + index * 60, 400 - height, 140 + index * 60, 400),
                color=None,
                fill=(0.2, 0.4, 0.9),
            )
        doc.save(path)
        doc.close()

        reopened = pymupdf.open(path)
        census = census_page(reopened[0], 1)
        self.assertEqual(census.figures, 0)
        self.assertEqual(len(census.unknown), 3)
        self.assertIn("neither a code block", census.unknown[0])
        self.assertIn("0.2, 0.4, 0.9", census.unknown[0])
        reopened.close()

    def test_a_page_of_prose_has_no_paths_at_all(self):
        path = self.pdf(["A page of prose with no shading on it.", "A second line."], "prose.pdf")
        doc = pymupdf.open(path)
        census = census_page(doc[0], 1)
        self.assertEqual(census.paths, 0)
        self.assertEqual(census.figures, 0)
        self.assertTrue(census.ok)
        doc.close()


class TextLayerTests(RepoCase):
    def test_a_text_pdf_reports_a_text_layer(self):
        doc, _ = self.open(self.pdf(["Real words in a real text layer here.", "And more words."]))
        report = text_layer_report(doc)
        self.assertEqual(report.verdict, "text-layer")
        self.assertGreater(report.total_chars, 20)
        self.assertIn("characters extracted", report.evidence)

    def test_a_page_whose_words_are_inside_a_picture_is_a_scan(self):
        path = self.dir / "scan.pdf"
        doc = pymupdf.open()
        page = doc.new_page(width=612, height=792)
        page.insert_text((72, 200), "scanned words", fontsize=48)
        png = page.get_pixmap(dpi=150).tobytes("png")
        blank = doc.new_page(width=612, height=792)
        blank.insert_image(blank.rect, stream=png)
        doc.save(path)
        doc.close()

        reopened = pymupdf.open(path)
        report = text_layer_report(reopened)
        self.assertEqual(report.blank_pages, (1,))
        self.assertEqual(report.scan_pages, (2,))
        self.assertEqual(report.verdict, "scan")
        reopened.close()


class AnchorTests(RepoCase):
    """The grid a change record is written against."""

    def geometry(self):
        path = self.pdf(
            ["The bass line carries the groove here.", "A second line of words for the anchor."],
            "anchor.pdf",
        )
        doc = pymupdf.open(path)
        geometry = extract_geometry(doc[0], 1, [(72.0, 300.0, 540.0, 320.0)])
        doc.close()
        return geometry

    def test_every_word_keeps_a_box_and_the_lines_are_grouped(self):
        geometry = self.geometry()
        self.assertGreater(len(geometry.words), 8)
        for word in geometry.words:
            x0, y0, x1, y1 = word.bbox
            self.assertLess(x0, x1)
            self.assertLess(y0, y1)
        self.assertEqual(len(geometry.lines), 2)
        self.assertEqual(geometry.lines[0].first, 0)
        self.assertEqual(len(geometry.code_blocks), 1)
        self.assertEqual(geometry.size_pt, (612.0, 792.0))

    def test_indices_are_reading_order(self):
        geometry = self.geometry()
        self.assertEqual([word.index for word in geometry.words], list(range(len(geometry.words))))
        self.assertEqual(geometry.words[0].text, "The")
        self.assertEqual(" ".join(word.text for word in geometry.words[:4]), "The bass line carries")

    def test_a_span_resolves_to_its_text_and_its_box(self):
        resolved = self.geometry().resolve(1, 3)
        self.assertEqual(resolved["text"], "bass line carries")
        x0, y0, x1, y1 = resolved["bbox"]
        self.assertLess(x0, x1)
        self.assertLess(y0, y1)

    def test_a_single_word_is_its_own_span(self):
        self.assertEqual(self.geometry().resolve(2, 2)["text"], "line")

    def test_an_anchor_past_the_last_word_is_an_error(self):
        geometry = self.geometry()
        with self.assertRaises(BookError) as caught:
            geometry.resolve(0, len(geometry.words))
        self.assertIn("cannot be anchored", str(caught.exception))

    def test_an_anchor_that_runs_backwards_is_an_error(self):
        with self.assertRaises(BookError) as caught:
            self.geometry().resolve(5, 2)
        self.assertIn("runs backwards", str(caught.exception))

    def test_parse_span_reads_both_forms(self):
        self.assertEqual(parse_span("12-18"), (12, 18))
        self.assertEqual(parse_span("12"), (12, 12))

    def test_a_missing_word_grid_says_so(self):
        with self.assertRaises(BookError) as caught:
            load_geometry(self.book_store(), 9)
        self.assertIn("no word grid for page 9", str(caught.exception))


class StoreRailTests(RepoCase):
    def test_a_store_outside_the_repository_is_refused(self):
        with self.assertRaises(BookError) as caught:
            BookStore.open(self.dir / "elsewhere", self.repo())
        self.assertIn("outside the repository", str(caught.exception))

    def test_a_write_that_escapes_the_store_is_refused(self):
        store = self.book_store()
        with self.assertRaises(BookError) as caught:
            store.write_text("../escaped.md", "no\n")
        self.assertIn("escapes the book store", str(caught.exception))

    def test_a_write_inside_the_store_is_allowed_and_relative(self):
        store = self.book_store()
        store.write_text("text/pages/p001.md", "words\n")
        self.assertEqual(store.relative("text/pages/p001.md"), "book/run/text/pages/p001.md")
        self.assertTrue((store.root / "text/pages/p001.md").exists())


class CoverageTests(RepoCase):
    """The check reports zero from a measurement, and still fails loud."""

    def write_run(self, words: int = 3, unclassified: list[str] | None = None) -> BookStore:
        store = self.book_store()
        store.write_text(
            SHAPES,
            json.dumps(
                {
                    "figures": 0,
                    "classes": {"code-block": 4, "page-background": 1},
                    "unclassified": unclassified or [],
                }
            ),
        )
        store.write_text(PAGES, json.dumps([{"page": 1, "words": words, "lines": 1}]))
        store.write_text("pages/p001.json", json.dumps({"words": [{"index": i} for i in range(words)]}))
        return store

    def test_a_clean_run_reports_zero_figures_and_passes(self):
        coverage = check_coverage(self.write_run())
        self.assertTrue(coverage.ok)
        self.assertEqual(coverage.figures_found, 0)
        self.assertEqual(coverage.figures_described, 0)
        self.assertEqual(coverage.code_blocks, 4)
        self.assertIn("0 figure(s) found, 0 described", coverage.summary())

    def test_a_page_grid_that_is_missing_fails_the_check(self):
        store = self.write_run()
        (store.root / "pages/p001.json").unlink()
        coverage = check_coverage(store)
        self.assertFalse(coverage.ok)
        self.assertIn("pages/p001.json", coverage.summary())

    def test_a_grid_whose_word_count_disagrees_with_the_inventory_fails(self):
        store = self.write_run(words=3)
        store.write_text("pages/p001.json", json.dumps({"words": [{"index": 0}]}))
        coverage = check_coverage(store)
        self.assertFalse(coverage.ok)
        self.assertIn("the inventory says 3", coverage.summary())

    def test_an_unclassified_path_fails_the_check_and_says_a_figure_may_be_there(self):
        coverage = check_coverage(self.write_run(unclassified=["path 3 contains ['c'] items"]))
        self.assertFalse(coverage.ok)
        self.assertIn("could not name", coverage.summary())
        self.assertIn("a figure may be present", coverage.summary())

    def test_a_census_that_was_never_written_says_the_run_did_not_finish(self):
        with self.assertRaises(BookError) as caught:
            check_coverage(self.book_store())
        self.assertIn("did not finish", str(caught.exception))


class IngestTests(RepoCase):
    """End to end, over one page, with the sha256 pinned."""

    def test_the_run_writes_the_grid_the_census_and_the_pinned_hash(self):
        if not shutil.which("markitdown"):
            self.skipTest("markitdown is not on the PATH")
        path = self.pdf(["A sentence of prose.", "my $x = 1;"], "one.pdf")
        store = self.book_store()

        report = run_ingest(path, store, min_markdown_chars=1, progress=lambda *a: None)

        self.assertEqual(report.source_sha256, sha256(path))
        self.assertTrue(report.coverage.ok)
        self.assertEqual(report.shapes["figures"], 0)
        self.assertEqual(report.words_total, len(load_geometry(store, 1).words))
        self.assertTrue((store.root / "text/document.md").exists())
        self.assertEqual(
            json.loads((store.root / SHAPES).read_text())["sha256"], sha256(path)
        )

    def test_a_page_outside_the_document_is_refused(self):
        path = self.pdf(["Only one page here."], "short.pdf")
        with self.assertRaises(BookError) as caught:
            run_ingest(path, self.book_store(), pages=[4], min_markdown_chars=1, progress=lambda *a: None)
        self.assertIn("outside this document", str(caught.exception))


class CliTests(RepoCase):
    def test_parse_pages_understands_the_three_forms(self):
        self.assertIsNone(parse_pages("all", 28))
        self.assertEqual(parse_pages("1-3", 28), [1, 2, 3])
        self.assertEqual(parse_pages("3,1,2", 28), [1, 2, 3])

    def test_parse_pages_refuses_a_page_the_document_does_not_have(self):
        with self.assertRaises(BookError):
            parse_pages("1-40", 28)

    def test_the_wrapper_finds_an_interpreter_in_a_background_shell(self):
        """A bare PATH is where `python3` stopped resolving to PyMuPDF."""
        result = subprocess.run(
            [str(REPO / "bin/bedit"), "--where"],
            capture_output=True,
            text=True,
            env={"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "")},
            cwd=str(REPO),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("interpreter:", result.stdout)
        self.assertIn("pymupdf", result.stdout)

    def test_the_wrapper_names_what_it_tried_when_no_interpreter_works(self):
        result = subprocess.run(
            [str(REPO / "bin/bedit"), "--where"],
            capture_output=True,
            text=True,
            env={
                "PATH": "/usr/bin:/bin",
                "BEDIT_PYTHON": "/usr/bin/false",
                "HOME": os.environ.get("HOME", ""),
            },
            cwd=str(REPO),
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("no interpreter found", result.stderr)
        self.assertIn("BEDIT_PYTHON", result.stderr)


class ProseTests(RepoCase):
    """The tells scan, on a page built to carry one of each thing it looks for."""

    def scanned(self):
        path = self.dir / "prose.pdf"
        doc = pymupdf.open()
        page = doc.new_page(width=612, height=792)
        page.insert_text((72, 90), "Rhythm Groove Feel and Timing", fontsize=12)
        page.insert_text(
            (72, 130),
            "The cadence shows up in layered rules, creative variation, and smart constraints.",
            fontsize=11,
        )
        page.insert_text((72, 160), "It is not just fast but reliable for the player.", fontsize=11)
        page.insert_text((72, 190), "This sentence carries a **bold** marker in it.", fontsize=11)
        page.insert_text((72, 240), "my $x = 1; my $y = 2; return $x + $y;", fontname="cour", fontsize=10)
        doc.save(path)
        doc.close()
        from bedit.tells import scan

        return scan(path)

    def test_code_is_set_aside_and_never_counted_as_prose(self):
        report = self.scanned()
        self.assertGreater(report.code_words, 4)
        self.assertGreater(report.prose_words, 10)
        self.assertNotIn("return", " ".join(report.sentences))

    def test_a_heading_is_set_aside_rather_than_read_as_a_sentence(self):
        report = self.scanned()
        self.assertTrue(any(why == "heading" for _, why, _ in report.set_aside))
        self.assertFalse(any("Rhythm Groove Feel" in s for s in report.sentences))

    def test_an_abstract_triad_is_found_and_carries_its_page(self):
        report = self.scanned()
        self.assertTrue(report.abstract_triads)
        self.assertTrue(
            any("smart constraints" in third for _, _, _, third in report.abstract_triads)
        )
        self.assertEqual(report.abstract_triads[0][0], 1)

    def test_the_reversal_is_found(self):
        report = self.scanned()
        found = [f for f in report.lexical if f.label == "reversal: not just X but Y"]
        self.assertEqual(found[0].count, 1)

    def test_markdown_that_leaked_into_the_prose_is_found(self):
        report = self.scanned()
        bold = [f for f in report.markdown if f.label == "bold markers"]
        self.assertEqual(bold[0].count, 1)

    def test_every_finding_names_the_page_it_came_from(self):
        report = self.scanned()
        specimens = [s for f in report.lexical if f.count for s in f.specimens]
        self.assertTrue(specimens)
        self.assertTrue(all(s.startswith("p") for s in specimens))

    def test_the_summary_line_reports_the_counts(self):
        self.assertIn("prose words", self.scanned().line())


class RepoDiscoveryTests(RepoCase):
    def test_find_repo_walks_up_to_the_checkout(self):
        root = self.repo()
        deep = root / "book" / "run"
        deep.mkdir(parents=True)
        self.assertEqual(find_repo(deep), root.resolve())


if __name__ == "__main__":
    unittest.main()
