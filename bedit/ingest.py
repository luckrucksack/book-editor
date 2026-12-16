"""The ingest: the text, the word coordinates, and the code blocks. Nothing else.

Order matters. The shape census runs first and its result is written to disk,
then the text and the word grids, then the coverage check reads the census back
off disk and compares it against what the run says it wrote. A check that
compared in-memory counters would pass on a run whose writes failed.

There is no figure stage, because there are no figures. The author described the
book as carrying graphs and charts; a census of all 458 drawing objects in the
file found 430 grey code-block bands and 28 white page backgrounds, and no lines,
curves or placed images at all. A chart needs at least one of those. So the
figure stage is a no-op that reports zero from that measurement, and the check
that would have compared figures found against figures described stays in place,
because it is what catches a later revision of the manuscript that does carry
figures.

The run ends non-zero when the census contains a path it cannot name, or when
its own accounting disagrees with what is on disk.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .anchors import extract_geometry, geometry_path, write_geometry
from .errors import BookError, CoverageError
from .mupdf import pymupdf
from .pdf import open_book, page_text, sha256, text_layer_report
from .shapes import Census, census_page
from .store import BookStore
from .text import MIN_USEFUL_MARKDOWN, convert_document

PAGE_RECORD = "<!-- bedit: {} -->"
SHAPES = "report/shapes.json"
PAGES = "report/pages.json"
REPORT = "report/ingest.json"


@dataclass
class Coverage:
    """What the run claims, against what is on disk."""

    pages_expected: int = 0
    pages_written: int = 0
    figures_found: int = 0
    figures_described: int = 0
    code_blocks: int = 0
    unclassified: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return (
            not self.unclassified
            and not self.missing
            and self.pages_expected == self.pages_written
            and self.figures_found == self.figures_described
        )

    def summary(self) -> str:
        text = (
            f"{self.pages_written}/{self.pages_expected} page(s) with a word grid; "
            f"{self.figures_found} figure(s) found, {self.figures_described} described; "
            f"{self.code_blocks} code block(s)"
        )
        if self.unclassified:
            text += (
                f"; {len(self.unclassified)} path(s) the census could not name, so a figure "
                "may be present"
            )
        if self.missing:
            text += f"; missing {', '.join(self.missing)}"
        return text


@dataclass
class IngestReport:
    source: str
    source_sha256: str
    pages_total: int
    pages_processed: list[int]
    text_layer: dict
    words_total: int
    shapes: dict
    coverage: Coverage
    document_markdown: str | None
    store_root: str

    def to_json(self) -> str:
        data = asdict(self)
        data["coverage"]["ok"] = self.coverage.ok
        return json.dumps(data, indent=2)


def _census_payload(source: Path, pages_total: int, censuses: list[Census]) -> dict:
    """The census as it is written to disk, and the only source of its counts."""
    classes: dict[str, int] = {}
    for census in censuses:
        for name, count in census.classes().items():
            classes[name] = classes.get(name, 0) + count
    return {
        "source": str(source),
        "sha256": sha256(source),
        "pages": pages_total,
        "paths": sum(c.paths for c in censuses),
        "figures": sum(c.figures for c in censuses),
        "classes": classes,
        "unclassified": [entry for c in censuses for entry in c.unknown],
        "per_page": [
            {
                "page": c.page,
                "paths": c.paths,
                "figures": c.figures,
                "classes": c.classes(),
                "code_blocks": [list(block.bbox) for block in c.code_blocks],
                "unclassified": c.unknown,
            }
            for c in censuses
        ],
        "method": (
            "Every path on every page is classified. A chart needs a line, a curve, a "
            "stroke or a placed image, and this book has none of those, so the figure "
            "count is zero by measurement rather than by assumption. A path that is "
            "none of the named classes is an error."
        ),
    }


def check_coverage(store: BookStore) -> Coverage:
    """Compare what the run wrote to disk against what the run claims."""
    shapes_path = store.root / SHAPES
    if not shapes_path.exists():
        raise BookError(f"no shape census at {store.relative(SHAPES)}; the run did not finish")
    shapes = json.loads(shapes_path.read_text(encoding="utf-8"))

    coverage = Coverage()
    coverage.figures_found = shapes["figures"]
    coverage.unclassified = list(shapes.get("unclassified", []))
    coverage.code_blocks = shapes.get("classes", {}).get("code-block", 0)

    pages_path = store.root / PAGES
    if not pages_path.exists():
        raise BookError(f"no page inventory at {store.relative(PAGES)}; the run did not finish")
    inventory = json.loads(pages_path.read_text(encoding="utf-8"))

    coverage.pages_expected = len(inventory)
    for entry in inventory:
        grid = store.root / geometry_path(entry["page"])
        if not grid.exists() or grid.stat().st_size == 0:
            coverage.missing.append(f"pages/p{entry['page']:03d}.json")
            continue
        stored = json.loads(grid.read_text(encoding="utf-8"))
        if len(stored["words"]) != entry["words"]:
            coverage.missing.append(
                f"pages/p{entry['page']:03d}.json (has {len(stored['words'])} words, "
                f"the inventory says {entry['words']})"
            )
            continue
        coverage.pages_written += 1

    # No descriptions exist, because there are no figures. If a description file
    # ever appears, it has to be matched by a figure in the census.
    figures_dir = store.root / "figures"
    if figures_dir.exists():
        coverage.figures_described = len(list(figures_dir.glob("*.md")))

    return coverage


def run_ingest(
    source: str | Path,
    store: BookStore,
    pages: list[int] | None = None,
    copy_source: bool = True,
    min_markdown_chars: int = MIN_USEFUL_MARKDOWN,
    progress=print,
) -> IngestReport:
    """Extract the text and the coordinates, and check the run's own accounting."""
    source = Path(source).expanduser().resolve()
    doc = open_book(source)
    total = doc.page_count
    wanted = list(pages) if pages else list(range(1, total + 1))
    for number in wanted:
        if not 1 <= number <= total:
            raise BookError(f"page {number} is outside this document's 1..{total}")

    layer = text_layer_report(doc)

    # The census first: it is the measurement everything else is compared
    # against, and it is what reports a figure if one ever appears.
    censuses = [census_page(doc[number - 1], number) for number in wanted]
    payload = _census_payload(source, total, censuses)
    store.write_text(SHAPES, json.dumps(payload, indent=1) + "\n")
    progress(
        f"census: {payload['paths']} path(s), "
        + ", ".join(f"{n} {name}" for name, n in sorted(payload["classes"].items()))
        + f", {payload['figures']} figure(s)"
    )

    # The source, so the store is self-contained and the anchors have a file to
    # belong to.
    if copy_source and len(wanted) == total:
        text_source = store.write_bytes(f"source/{source.name}", source.read_bytes())
    elif copy_source:
        subset = pymupdf.open()
        for number in wanted:
            subset.insert_pdf(doc, from_page=number - 1, to_page=number - 1)
        text_source = store.write_bytes(
            f"source/{source.stem}-pages-{wanted[0]}-{wanted[-1]}.pdf", subset.tobytes()
        )
        subset.close()
    else:
        text_source = source

    # Text: MarkItDown for the document, page by page for the anchor.
    markdown = convert_document(text_source, store.path("text/document.md"), min_chars=min_markdown_chars)
    progress(f"markitdown: {markdown.chars} characters of Markdown from {text_source.name}")

    # Coordinates: every word on every page, plus the code blocks the census found.
    inventory: list[dict] = []
    words_total = 0
    for census in censuses:
        number = census.page
        page = doc[number - 1]
        geometry = extract_geometry(page, number, [block.bbox for block in census.code_blocks])
        write_geometry(store, geometry)
        words_total += len(geometry.words)

        record = {
            "page": number,
            "source": text_source.name,
            "sha256": payload["sha256"],
            "words": len(geometry.words),
            "lines": len(geometry.lines),
            "code_blocks": len(geometry.code_blocks),
        }
        store.write_text(
            f"text/pages/p{number:03d}.md",
            PAGE_RECORD.format(json.dumps(record, sort_keys=True)) + "\n\n" + page_text(page),
        )
        inventory.append(
            {
                "page": number,
                "words": len(geometry.words),
                "lines": len(geometry.lines),
                "code_blocks": len(geometry.code_blocks),
                "figures": census.figures,
                "unclassified": census.unknown,
            }
        )
        progress(
            f"page {number}: {len(geometry.words)} words, {len(geometry.lines)} lines, "
            f"{len(geometry.code_blocks)} code block(s)"
        )

    store.write_text(PAGES, json.dumps(inventory, indent=1) + "\n")

    coverage = check_coverage(store)
    report = IngestReport(
        source=str(source),
        source_sha256=payload["sha256"],
        pages_total=total,
        pages_processed=wanted,
        text_layer={
            "verdict": layer.verdict,
            "pages": layer.pages,
            "total_chars": layer.total_chars,
            "blank_pages": list(layer.blank_pages),
            "scan_pages": list(layer.scan_pages),
            "evidence": layer.evidence,
        },
        words_total=words_total,
        shapes={
            "paths": payload["paths"],
            "figures": payload["figures"],
            "classes": payload["classes"],
            "method": payload["method"],
        },
        coverage=coverage,
        document_markdown=str(markdown.path.relative_to(store.root)),
        store_root=str(store.root),
    )
    store.write_text(REPORT, report.to_json() + "\n")

    if not coverage.ok:
        raise CoverageError(
            "the run's own accounting disagrees with what is on disk — "
            + coverage.summary()
            + f". The run is recorded at {store.relative(REPORT)} and is not a success."
        )
    return report
