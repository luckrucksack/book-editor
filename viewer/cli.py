"""bedit-view — the review surface's command line.

The browser drives the same code these verbs drive, so anything the app can do
to the book can also be done from a shell and scripted: propose a change, list
them, accept or reject one, file the style sheet, write a draft. `serve` is the
one that puts it on a port.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from bedit.errors import BookError
from bedit.store import BOOK_DIR, BookStore, find_repo

from . import __version__
from .anchor import locate, locate_page
from .consistency import StyleSheet, from_accepted
from .errors import ViewerError
from .export import build, write
from .intake import submit
from .model import CATEGORIES, KINDS, BookRef, Change, ChangeSet, ChangeError, new_id
from .pages import DEFAULT_DPI, Book
from .server import ReviewApp, serve

# Where the review surface keeps its own files inside the book store. The store
# is the only place the book's material is written, and it refuses any path
# outside the repository.
DEFAULT_STORE = f"{BOOK_DIR}/review"


def open_store(root: str | None) -> BookStore:
    """Open the book store, or say exactly why it will not open.

    The store is W1's. It used to refuse any directory git did not ignore; the
    book is commissioned work with no copyright to protect, so that rail is
    gone and the store now only holds writes inside the repository. This does
    not go round whatever the store decides: if it refuses, the caller gets the
    path and the reason.
    """
    try:
        return BookStore.open(root, find_repo())
    except BookError as exc:
        raise ViewerError(
            f"the review surface writes through the book store and it refused: {exc}"
        ) from exc


def resolve_source(given: str | None) -> Path:
    """The PDF to read: the one named, then the environment, then the committed copy.

    `bedit` and `bverify` both fall back to the copy under `book/source/`, so a
    clean checkout runs with no arguments. This one used to refuse, which made
    `bin/bedit-view` the only entry point that could not run from a fresh clone.
    """
    if given:
        return _existing(Path(given).expanduser())
    import os

    from_env = os.environ.get("BEDIT_SOURCE")
    if from_env:
        return _existing(Path(from_env).expanduser())
    candidates = sorted((find_repo() / BOOK_DIR / "source").glob("*.pdf"))
    if len(candidates) == 1:
        return candidates[0]
    if not candidates:
        raise ViewerError(
            "no source PDF given and none in book/source/. Pass --source "
            "/path/to/book.pdf (or set BEDIT_SOURCE)."
        )
    raise ViewerError(
        "several PDFs in book/source/; name one with --source:\n  "
        + "\n  ".join(str(c) for c in candidates)
    )


def _existing(path: Path) -> Path:
    if not path.exists():
        raise ViewerError(f"no such file: {path}")
    return path


class Surface:
    """The book, the changes and the style sheet, opened together."""

    def __init__(self, source: str | None, store_root: str | None, dpi: int = DEFAULT_DPI):
        self.store = open_store(store_root or DEFAULT_STORE)
        self.book = Book(resolve_source(source), self.store, dpi=dpi)
        self.changes = ChangeSet.open(self.store.root / "changes.json",
                                      BookRef(str(self.book.source), self.book.digest, self.book.pages))
        self.sheet = StyleSheet.open(self.store.root / "stylesheet.json")
        self.app = ReviewApp(self.book, self.changes, self.sheet)

    def page_texts(self) -> dict[int, str]:
        return self.app.page_texts()


# ------------------------------------------------------------------ commands


def cmd_serve(args: argparse.Namespace) -> int:
    surface = Surface(args.source, args.store, args.dpi)
    httpd = serve(surface.app, args.host, args.port)
    host, port = httpd.server_address[:2]
    print(f"book editor — {surface.book.source.name}, {surface.book.pages} pages")
    print(f"store      — {surface.store.root}")
    print(f"listening  — http://{host}:{port}/")
    if host == "0.0.0.0":
        print("             (reachable from the phone over Tailscale; local only otherwise)")
    print(f"changes    — {len(surface.changes.changes)} recorded")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")
    return 0


def cmd_propose(args: argparse.Namespace) -> int:
    surface = Surface(args.source, args.store, args.dpi)
    page = surface.book.doc[args.page - 1]
    kind = args.kind
    if kind == "query" and not args.original:
        anchor = locate_page(page, args.page)
    else:
        anchor = locate(page, args.page, args.original, args.occurrence, kind=kind,
                        side=args.side)
    change = Change(
        id=new_id(),
        page=args.page,
        kind=kind,
        category=args.category,
        original=args.original or "",
        replacement=args.replacement or "",
        reason=args.reason,
        anchor=anchor,
    )
    surface.changes.add(change)
    surface.changes.save()
    print(f"recorded {change.id} on page {change.page} ({change.kind}, {change.category})")
    print(f"  anchored at x {anchor.rect[0]:.0f}..{anchor.rect[2]:.0f}, "
          f"y {anchor.rect[1]:.0f}..{anchor.rect[3]:.0f}pt"
          + (" (page-level: this page holds no words)" if anchor.page_level else ""))
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    surface = Surface(args.source, args.store, args.dpi)
    if args.json:
        print(json.dumps(surface.app.changes_payload(), indent=2))
        return 0
    counts = surface.changes.counts()
    print(f"{len(surface.changes.changes)} change(s): "
          f"{counts['proposed']} proposed, {counts['accepted']} accepted, {counts['rejected']} rejected")
    for change in sorted(surface.changes.changes, key=lambda c: (c.page, c.id)):
        target = change.original or "(the page)"
        arrow = f" -> {change.replacement}" if change.replacement else ""
        print(f"  {change.id}  p{change.page:<3} {change.status:<9} {change.kind:<8} "
              f"{change.category:<12} {target!r}{arrow}")
    return 0


def cmd_resolve(args: argparse.Namespace) -> int:
    surface = Surface(args.source, args.store, args.dpi)
    change = surface.app.resolve(args.id, args.status)
    print(f"{change.id} is now {change.status}")
    added = from_accepted(surface.changes, surface.sheet)
    if added:
        surface.sheet.save()
        for entry in added:
            print(f"  style sheet: {entry.term!r} is written {entry.treatment!r}, not {entry.rejected!r}")
    return 0


def cmd_sheet(args: argparse.Namespace) -> int:
    surface = Surface(args.source, args.store, args.dpi)
    payload = surface.app.stylesheet_payload()
    if args.json:
        print(json.dumps(payload, indent=2))
        return 0
    if not payload["entries"]:
        print("no decisions filed yet")
    for entry in payload["entries"]:
        print(f"  {entry['term']!r} -> {entry['treatment']!r} (not {entry['rejected']!r})  {entry['date']}")
    print(f"{len(payload['entries'])} decision(s) filed")
    prose = [f for f in payload["findings"] if not f["identifier"]]
    code = [f for f in payload["findings"] if f["identifier"]]
    print(f"{len(prose)} disagreement(s) with the text")
    for finding in prose:
        print(f"  page {finding['page']}: {finding['rejected']!r} — ...{finding['excerpt']}...")
    if code:
        print(f"{len(code)} match(es) inside Perl identifiers, so not the word:")
        for finding in code:
            print(f"  page {finding['page']}: {finding['excerpt']}")
    return 0


def cmd_draft(args: argparse.Namespace) -> int:
    surface = Surface(args.source, args.store, args.dpi)
    draft = build(surface.changes, surface.page_texts(), title=surface.book.source.stem,
                  source_pages=surface.book.pages)
    print(draft.banner)
    if args.write:
        written = write(draft, surface.store, require_final=args.final)
        print(f"  markdown  {written.markdown}")
        print(f"  html      {written.html}")
        print(f"  change log {written.changelog}")
    return 0


# A dry run writes nothing, so its output must not read like a run that wrote.
# The count is the part that lies: `10 taken` over a list of ten records is a
# receipt for work that has not happened, and nothing else in the output says so.
DRY_RUN_NOTICE = (
    "DRY RUN — nothing was written. These records are not in the store, and running "
    "the same command without --dry-run is what writes them."
)


def cmd_intake(args: argparse.Namespace) -> int:
    """Take change records from another program, anchored against the real pages."""
    surface = Surface(args.source, args.store, args.dpi)
    result = submit(Path(args.file), surface)

    if args.dry_run:
        print(f"{DRY_RUN_NOTICE}\n")
    print(f"{result.producer or 'a producer'}: {result.summary(dry_run=args.dry_run)}")
    for change in result.added:
        anchor = change.anchor
        where = "the page as a whole" if anchor.page_level else (
            f"x {anchor.rect[0]:.0f}..{anchor.rect[2]:.0f}, "
            f"y {anchor.rect[1]:.0f}..{anchor.rect[3]:.0f}pt"
        )
        print(f"  + {change.id}  p{change.page:<3} {change.kind:<8} {change.category:<12} {where}")
    for index in result.duplicates:
        print(f"  = record {index} is already recorded; left alone")
    if result.ignored:
        print(f"  ! ignored, the store owns these: {', '.join(result.ignored)}")
    for refusal in result.refused:
        print(f"  REFUSED  {refusal.line()}")

    if not args.dry_run and result.added:
        surface.changes.save()
        print(f"\n{len(result.added)} record(s) written to {surface.changes.path}")

    if not result.ok:
        print(
            f"\n{len(result.refused)} record(s) were refused and are not in the store. "
            "A record that points at nothing would draw a box around nothing, so it "
            "does not get in.",
            file=sys.stderr,
        )
        return 1
    return 0


# --------------------------------------------------------------------- parser


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="bedit-view",
        description="Read the book as its pages, with the changes on top of them.",
    )
    parser.add_argument("--version", action="version", version=f"bedit-view {__version__}")
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--source", help="the PDF to read")
    common.add_argument("--store", help=f"where the book's files live (default: {DEFAULT_STORE})")
    common.add_argument("--dpi", type=int, default=DEFAULT_DPI, help="page render resolution")

    sub = parser.add_subparsers(dest="command", required=True)

    serve_cmd = sub.add_parser("serve", parents=[common], help="put the review surface on a port")
    serve_cmd.add_argument("--host", default="127.0.0.1",
                           help="127.0.0.1 for this Mac, 0.0.0.0 to also reach it from the phone")
    serve_cmd.add_argument("--port", type=int, default=8790)
    serve_cmd.set_defaults(func=cmd_serve)

    propose = sub.add_parser("propose", parents=[common], help="record one change")
    propose.add_argument("--page", type=int, required=True)
    propose.add_argument("--kind", choices=("replace", "delete", "insert", "query"),
                         default="replace")
    propose.add_argument("--category", default="style")
    propose.add_argument("--original", default="", help="the words on the page (empty for a page-level query)")
    propose.add_argument("--replacement", default="")
    propose.add_argument("--occurrence", type=int, default=1,
                         help="which occurrence on the page, when the words repeat")
    propose.add_argument("--side", choices=("before", "after"), default="after",
                         help="for an insertion: which side of the neighbour")
    propose.add_argument("--reason", required=True)
    propose.set_defaults(func=cmd_propose)

    listing = sub.add_parser("list", parents=[common], help="every recorded change")
    listing.add_argument("--json", action="store_true")
    listing.set_defaults(func=cmd_list)

    resolve = sub.add_parser("resolve", parents=[common], help="accept or reject a change")
    resolve.add_argument("id")
    resolve.add_argument("status", choices=("accepted", "rejected"))
    resolve.set_defaults(func=cmd_resolve)

    sheet = sub.add_parser("sheet", parents=[common], help="the style sheet and its findings")
    sheet.add_argument("--json", action="store_true")
    sheet.set_defaults(func=cmd_sheet)

    draft = sub.add_parser("draft", parents=[common], help="build the draft, and write it")
    draft.add_argument("--write", action="store_true")
    draft.add_argument("--final", action="store_true",
                       help="refuse unless every change is resolved")
    draft.set_defaults(func=cmd_draft)

    intake = sub.add_parser(
        "intake", parents=[common],
        help="take change records from another program, such as the verification engine",
    )
    intake.add_argument("file", help="the submission file the producer wrote")
    intake.add_argument("--dry-run", action="store_true",
                        help="report what would be taken without writing it")
    intake.set_defaults(func=cmd_intake)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except ViewerError as exc:
        print(f"ERROR — {exc}", file=sys.stderr)
        return 1
    except ChangeError as exc:
        print(f"ERROR — {exc}", file=sys.stderr)
        return 1
    except BookError as exc:
        print(f"ERROR — {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("interrupted", file=sys.stderr)
        return 130
