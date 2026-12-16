"""The command line: `bverify verify`, and the two commands that set it up.

`verify` reads the book, judges every claim, writes the change records the viewer
takes, and writes the report a person reads. It never edits the book and never
writes outside `book/verify/`.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import coverage, emit, figures, inventory, perl, report, style
from .book import open_book
from .model import ClaimError, VerifierError
from .verify import run_all, tally

REPO = Path(__file__).resolve().parent.parent
STORE = REPO / "book"
VERIFY_DIR = STORE / "verify"
FINDINGS = VERIFY_DIR / "findings.json"
REPORT = VERIFY_DIR / "REPORT.md"
INVENTORY = VERIFY_DIR / "inventory.json"
COVERAGE = VERIFY_DIR / "COVERAGE.md"


def _pages_for(claims, book, source: Path):
    """The words of every page a claim points at, keyed by page number.

    Only the pages the claims touch are tokenised. The tokenisation is PyMuPDF's
    own word extraction in reading order, which is what the viewer anchors
    against, so a span this program resolves is a span the viewer will accept.
    """
    import pymupdf

    wanted = sorted({claim.page for claim in claims})
    doc = pymupdf.open(source)
    try:
        if doc.page_count != len(book.pages):
            raise VerifierError(
                f"{source} has {doc.page_count} pages but {len(book.pages)} were read"
            )
        words = {}
        for number in wanted:
            if not 1 <= number <= doc.page_count:
                raise ClaimError(
                    f"a claim names page {number}, and this book has {doc.page_count}"
                )
            words[number] = _words(doc[number - 1])
        return words
    finally:
        doc.close()


def _words(page):
    """PyMuPDF's words for a page, in reading order.

    Mirrors the viewer's own extraction. A test asserts the two agree word for
    word on every page, so this cannot drift into resolving spans the viewer
    would refuse.
    """
    raw = page.get_text("words")
    ordered = sorted(raw, key=lambda w: (w[5], w[6], w[7]))
    from viewer.anchor import Word

    return [Word(w[0], w[1], w[2], w[3], w[4]) for w in ordered]


def _open(args: argparse.Namespace):
    """The book, from `--source` if given and the pinned copy otherwise."""
    from .book import open_book

    given = Path(args.source).expanduser() if args.source else None
    return open_book(given, check_hash=not args.no_hash)


def cmd_verify(args: argparse.Namespace) -> int:
    from .corpus import CLAIMS

    book = _open(args)
    source = book.path
    print(f"book: {source}")
    print(f"sha256: {book.sha256}")
    print(f"pages: {len(book.pages)}")
    print()

    def show(finding) -> None:
        mark = {"verified": "ok  ", "contradicted": "FAIL", "unverifiable": "??  "}[
            finding.verdict.value
        ]
        print(f"{mark} {finding.id:<26} p{finding.claim.page:<3} {finding.reason}")

    findings = run_all(on_result=show)
    counts = tally(findings)
    print()
    print(f"claims {len(findings)}: " + ", ".join(f"{k} {v}" for k, v in counts.items()))

    pages = _pages_for(CLAIMS, book, source)
    submission, refusals = emit.submission(
        findings, pages, source, book.sha256, len(book.pages)
    )
    VERIFY_DIR.mkdir(parents=True, exist_ok=True)
    FINDINGS.write_text(json.dumps(submission, indent=2, ensure_ascii=False) + "\n")
    print(f"\nwrote {FINDINGS} — {len(submission['records'])} record(s)")

    for refusal in refusals:
        print(f"  {refusal.line()}")

    figure_report = figures.census(source)
    style_report = style.scan(book)
    REPORT.write_text(
        report.render(findings, refusals, figure_report, style_report, book, counts)
    )
    print(f"wrote {REPORT}")

    rows = coverage.build(CLAIMS, len(book.pages))
    COVERAGE.write_text(coverage.render(rows, len(book.pages)))
    with_claims = sum(1 for row in rows if row.status is coverage.Status.CHECKED)
    nothing = sum(1 for row in rows if row.status is coverage.Status.NOTHING_TO_CHECK)
    unreached = sum(1 for row in rows if row.status is coverage.Status.NOT_REACHED)
    print(
        f"wrote {COVERAGE} — {len(rows)} pages: {with_claims} hold a claim, "
        f"{nothing} hold nothing to check, {unreached} not reached"
    )
    if unreached:
        print(
            f"  {unreached} page(s) have no claim and no declaration, which is this "
            "program's omission rather than a property of the book",
            file=sys.stderr,
        )

    if args.inventory:
        data = inventory.build_inventory(book)
        INVENTORY.write_text(json.dumps(data.as_dict(), indent=2, ensure_ascii=False) + "\n")
        print(f"wrote {INVENTORY}")

    if counts["contradicted"] and not submission["records"]:
        print(
            "\nevery contradicted claim failed to anchor, which is a defect in this "
            "program rather than a property of the book",
            file=sys.stderr,
        )
        return 1
    return 0


def cmd_inventory(args: argparse.Namespace) -> int:
    book = _open(args)
    data = inventory.build_inventory(book)
    VERIFY_DIR.mkdir(parents=True, exist_ok=True)
    INVENTORY.write_text(json.dumps(data.as_dict(), indent=2, ensure_ascii=False) + "\n")
    print(inventory.summarize(data))
    print(f"\nwrote {INVENTORY}")
    return 0


def cmd_setup_perl(args: argparse.Namespace) -> int:
    """Install the modules the book's code needs, into this profile's own lib."""
    return perl.setup(args.force)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="bverify",
        description="Check the book's claims by computation, and report what holds.",
    )
    parser.add_argument("--version", action="version", version="bverify 0.1.0")
    sub = parser.add_subparsers(dest="command", required=True)

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--source", help="the PDF to read")
    common.add_argument("--no-hash", action="store_true", help="skip the sha256 pin")

    verify_cmd = sub.add_parser("verify", parents=[common], help="judge every claim")
    verify_cmd.add_argument("--inventory", action="store_true", help="rewrite the inventory too")
    verify_cmd.set_defaults(func=cmd_verify)

    inv = sub.add_parser("inventory", parents=[common], help="what the book depends on")
    inv.set_defaults(func=cmd_inventory)

    setup = sub.add_parser("setup-perl", help="install the book's CPAN modules locally")
    setup.add_argument("--force", action="store_true", help="reinstall over an existing lib")
    setup.set_defaults(func=cmd_setup_perl)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (VerifierError, ClaimError) as exc:
        print(f"ERROR — {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("interrupted", file=sys.stderr)
        return 130
