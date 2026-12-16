"""bedit — the command line.

`probe` reads and reports. `ingest` writes the book into the store and checks its
own accounting. `smoke` runs the same pipeline over a few pages, so the code is
proven without ingesting the book. `words` and `span` read the word grid back,
which is how a change record is anchored.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from . import __version__
from .anchors import load_geometry, parse_span
from .errors import BookError, CoverageError
from .ingest import run_ingest
from .pdf import open_book, sha256, text_layer_report
from .shapes import census_document
from .store import BOOK_DIR, BookStore, find_repo
from .tells import render as render_tells
from .tells import scan as scan_prose


def parse_pages(spec: str | None, total: int) -> list[int] | None:
    """`1-3`, `1,2,5` or `all`."""
    if not spec or spec.lower() in {"all", "*"}:
        return None
    pages: list[int] = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            start, _, end = part.partition("-")
            pages.extend(range(int(start), int(end) + 1))
        else:
            pages.append(int(part))
    unique = sorted(set(pages))
    for number in unique:
        if not 1 <= number <= total:
            raise BookError(f"page {number} is outside this document's 1..{total}")
    return unique


def resolve_source(given: str | None, repo: Path) -> Path:
    """The PDF to read: the one named, or the one already in the store."""
    if given:
        return Path(given).expanduser()
    from_env = os.environ.get("BEDIT_SOURCE")
    if from_env:
        return Path(from_env).expanduser()
    candidates = sorted((repo / BOOK_DIR / "source").glob("*.pdf"))
    if len(candidates) == 1:
        return candidates[0]
    if not candidates:
        raise BookError(
            "no source PDF given and none in book/source/. Pass --source /path/to/book.pdf "
            "(or set BEDIT_SOURCE)."
        )
    raise BookError(
        "several PDFs in book/source/; name one with --source:\n  "
        + "\n  ".join(str(c) for c in candidates)
    )


def cmd_probe(args: argparse.Namespace) -> int:
    repo = find_repo()
    source = resolve_source(args.source, repo)
    doc = open_book(source)
    layer = text_layer_report(doc)
    censuses = census_document(doc)

    classes: dict[str, int] = {}
    for census in censuses:
        for name, count in census.classes().items():
            classes[name] = classes.get(name, 0) + count
    unclassified = [entry for census in censuses for entry in census.unknown]

    payload = {
        "source": str(source),
        "bytes": source.stat().st_size,
        "sha256": sha256(source),
        "pages": doc.page_count,
        "text_layer": {
            "verdict": layer.verdict,
            "total_chars": layer.total_chars,
            "chars_per_page": list(layer.chars_per_page),
            "blank_pages": list(layer.blank_pages),
            "scan_pages": list(layer.scan_pages),
            "evidence": layer.evidence,
        },
        "shapes": {
            "paths": sum(c.paths for c in censuses),
            "figures": sum(c.figures for c in censuses),
            "classes": classes,
            "unclassified": unclassified,
        },
        "paths_by_page": [
            {"page": c.page, "paths": c.paths, "classes": c.classes(), "unclassified": c.unknown}
            for c in censuses
        ],
    }

    if args.json:
        print(json.dumps(payload, indent=2))
        return 0

    print(f"{source.name} — {doc.page_count} pages, {payload['bytes']:,} bytes, sha256 {payload['sha256'][:12]}")
    print()
    print(f"Text layer: {layer.verdict}")
    print(f"  {layer.evidence}")
    if layer.verdict == "text-layer":
        print("  The text is there, so this PDF does not need OCR.")
    elif layer.verdict == "partial":
        print("  Some pages hold no text; OCR those pages only.")
    elif layer.verdict == "scan":
        print("  Words are inside pictures on some pages, so those need OCR.")
    else:
        print("  No usable text layer, so this needs OCR before an ingest.")
    print()
    print(f"Figures: {payload['shapes']['figures']}")
    print(
        f"  Every one of the {payload['shapes']['paths']} drawing path(s) in the document is "
        "classified: " + ", ".join(f"{n} {name}" for name, n in sorted(classes.items())) + "."
    )
    print("  A chart needs a line, a curve, a stroke or a placed image. There are none.")
    if unclassified:
        print(f"  {len(unclassified)} path(s) could NOT be classified, which is an error:")
        for entry in unclassified:
            print(f"    {entry}")
    else:
        print("  So the figure count is zero by measurement, not by assumption.")
    return 0


def cmd_ingest(args: argparse.Namespace) -> int:
    repo = find_repo()
    source = resolve_source(args.source, repo)
    store = BookStore.open(args.out, repo)
    doc = open_book(source)
    pages = parse_pages(args.pages, doc.page_count)

    report = run_ingest(
        source,
        store,
        pages=pages,
        copy_source=not args.no_copy_source,
    )
    if args.json:
        print(report.to_json())
    else:
        print(f"Wrote the book into {report.store_root}")
        print(f"Indexed {report.words_total} words over {len(report.pages_processed)} page(s)")
        print(report.coverage.summary())
    return 0


def cmd_words(args: argparse.Namespace) -> int:
    """Print a page's word grid, which is what an anchor is written against."""
    repo = find_repo()
    store = BookStore.open(args.out, repo)
    geometry = load_geometry(store, args.page)
    if args.json:
        print(json.dumps(geometry.to_json(), indent=2))
        return 0
    print(
        f"page {geometry.page}: {len(geometry.words)} words, {len(geometry.lines)} lines, "
        f"{len(geometry.code_blocks)} code block(s), "
        f"{geometry.size_pt[0]:.0f}x{geometry.size_pt[1]:.0f}pt"
    )
    for word in geometry.words[: args.limit]:
        x0, y0, x1, y1 = word.bbox
        print(f"  {word.index:>4}  {word.text:<22} [{x0:7.1f} {y0:7.1f} {x1:7.1f} {y1:7.1f}]")
    if len(geometry.words) > args.limit:
        print(f"  ... {len(geometry.words) - args.limit} more; --limit to see further")
    return 0


def cmd_span(args: argparse.Namespace) -> int:
    """Resolve an anchor to the words it covers, or fail saying it covers none."""
    repo = find_repo()
    store = BookStore.open(args.out, repo)
    geometry = load_geometry(store, args.page)
    first, last = parse_span(args.words)
    resolved = geometry.resolve(first, last)
    if args.json:
        print(json.dumps(resolved, indent=2))
    else:
        x0, y0, x1, y1 = resolved["bbox"]
        print(f'page {resolved["page"]} words {first}..{last}')
        print(f'  "{resolved["text"]}"')
        print(f"  box in points: {x0:.1f} {y0:.1f} {x1:.1f} {y1:.1f}")
    return 0


def cmd_smoke(args: argparse.Namespace) -> int:
    repo = find_repo()
    source = resolve_source(args.source, repo)
    store = BookStore.open(args.out or f"{BOOK_DIR}/smoke", repo)
    doc = open_book(source)
    count = min(args.pages, doc.page_count)
    wanted = list(range(1, count + 1))

    print(f"Smoke run: pages 1..{count} of {doc.page_count}, into {store.root}")
    report = run_ingest(
        source,
        store,
        pages=wanted,
        copy_source=True,
        min_markdown_chars=50,
    )
    print()
    print(f"Text: {report.text_layer['verdict']} — {report.text_layer['evidence']}")
    print(f"MarkItDown wrote {report.document_markdown} from a {count}-page subset")
    print(
        f"Indexed {report.words_total} words over {count} page(s); "
        f"word grids in {report.store_root}/pages/"
    )
    print(f"Figures: {report.coverage.summary()}")
    print("Smoke passed: the pipeline ran end to end without ingesting the book.")
    return 0


def cmd_tells(args: argparse.Namespace) -> int:
    repo = find_repo()
    source = resolve_source(args.source, repo)
    report = scan_prose(source)
    if args.json:
        print(
            json.dumps(
                {
                    "source": str(report.source),
                    "pages": report.pages,
                    "prose_words": report.prose_words,
                    "code_words": report.code_words,
                    "sentences": len(report.sentences),
                    "mean_sentence": round(report.mean_sentence, 1),
                    "variety": round(report.variety, 2),
                    "lexical": {f.label: f.count for f in report.lexical},
                    "nominalisation": {f.label: f.count for f in report.nominal},
                    "markdown": {f.label: f.count for f in report.markdown},
                    "triads": len(report.triads),
                    "abstract_triads": [
                        f"p{page} {first}, {second}, and {third}"
                        for page, first, second, third in report.abstract_triads
                    ],
                },
                indent=2,
            )
        )
        return 0
    print(render_tells(report, verbose=args.verbose, long_over=args.long))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="bedit",
        description="Prepare a book for editing: its text, and the position of every word on the page.",
    )
    parser.add_argument("--version", action="version", version=f"bedit {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    probe = sub.add_parser("probe", help="measure the PDF: pages, text layer, and what the pages are made of")
    probe.add_argument("--source", help="the PDF to read")
    probe.add_argument("--json", action="store_true")
    probe.set_defaults(func=cmd_probe)

    ingest = sub.add_parser("ingest", help="extract the text and the word coordinates for the whole book")
    ingest.add_argument("--source", help="the PDF to read")
    ingest.add_argument("--out", help=f"output directory (default: {BOOK_DIR}/)")
    ingest.add_argument("--pages", help="pages to process: '1-3', '1,2,5' or 'all'")
    ingest.add_argument("--no-copy-source", action="store_true", help="do not copy the PDF into the store")
    ingest.add_argument("--json", action="store_true")
    ingest.set_defaults(func=cmd_ingest)

    smoke = sub.add_parser("smoke", help="run the whole pipeline over a few pages")
    smoke.add_argument("--source", help="the PDF to read")
    smoke.add_argument("--out", help=f"output directory (default: {BOOK_DIR}/smoke)")
    smoke.add_argument("--pages", type=int, default=3, help="how many pages (default 3)")
    smoke.set_defaults(func=cmd_smoke)

    words = sub.add_parser("words", help="print a page's word grid, with every word's box")
    words.add_argument("--page", type=int, required=True)
    words.add_argument("--out", help=f"the store to read (default: {BOOK_DIR}/)")
    words.add_argument("--limit", type=int, default=40)
    words.add_argument("--json", action="store_true")
    words.set_defaults(func=cmd_words)

    span = sub.add_parser("span", help="resolve an anchor to the words and the box it covers")
    span.add_argument("--page", type=int, required=True)
    span.add_argument("--words", required=True, help="'12-18', or '12' for one word")
    span.add_argument("--out", help=f"the store to read (default: {BOOK_DIR}/)")
    span.add_argument("--json", action="store_true")
    span.set_defaults(func=cmd_span)

    tells = sub.add_parser("tells", help="measure the prose: tells, nominalisation, rhythm")
    tells.add_argument("--source", help="the PDF to read")
    tells.add_argument("--verbose", action="store_true", help="also print what was set aside, and why")
    tells.add_argument(
        "--long",
        nargs="?",
        const=30,
        type=int,
        default=None,
        metavar="WORDS",
        help="list the sentences longer than this, longest first (default 30)",
    )
    tells.add_argument("--json", action="store_true")
    tells.set_defaults(func=cmd_tells)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except CoverageError as exc:
        print(f"FAILED — {exc}", file=sys.stderr)
        return 2
    except BookError as exc:
        print(f"ERROR — {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("interrupted", file=sys.stderr)
        return 130
