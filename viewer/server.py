"""The local web app: the page as its canvas, the changes on top of it.

Plain `http.server`, no framework and no build step. It serves one page, the
JSON the page needs, the rendered pages of the book, and nothing else. Bound to
the loopback address by default; `--host 0.0.0.0` is what makes it reachable
from the phone over Tailscale, and that is an explicit choice, not a default.
"""

from __future__ import annotations

import json
import mimetypes
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

from bedit.store import BookStore

from . import reader
from .anchor import locate, locate_page
from .consistency import StyleEntry, StyleSheet, from_accepted
from .errors import AnchoringError, ExportError, ViewerError
from .export import build, write
from .model import CATEGORIES, KINDS, STATUSES, Change, ChangeError, ChangeSet, new_id
from .pages import Book

WEB_ROOT = Path(__file__).parent / "web"


class ReviewApp:
    """Everything the surface can do, with no HTTP in it."""

    def __init__(self, book: Book, changes: ChangeSet, sheet: StyleSheet):
        self.book = book
        self._changes = changes
        self._sheet = sheet
        self._changes_stamp = self._stamp(changes.path)
        self._sheet_stamp = self._stamp(sheet.path)

    @staticmethod
    def _stamp(path: Path):
        """What a file looked like when it was last read, or None if it is gone."""
        try:
            stat = path.stat()
        except OSError:
            return None
        return (stat.st_mtime_ns, stat.st_size)

    # The store is re-read when the file on disk has moved on. A producer writes
    # its findings with the load command while this app is running, and a panel
    # still serving the set it read at startup shows a finding that never
    # arrived, which reads as "the load did nothing" rather than as a stale page.
    # Every mutation here is saved in the same breath, so nothing is ever held
    # unsaved and a re-read cannot lose a decision.

    @property
    def changes(self) -> ChangeSet:
        stamp = self._stamp(self._changes.path)
        if stamp != self._changes_stamp:
            self._changes = ChangeSet.open(self._changes.path, self._changes.book)
            self._changes_stamp = stamp
        return self._changes

    @property
    def sheet(self) -> StyleSheet:
        stamp = self._stamp(self._sheet.path)
        if stamp != self._sheet_stamp:
            self._sheet = StyleSheet.open(self._sheet.path)
            self._sheet_stamp = stamp
        return self._sheet

    # -- reading ------------------------------------------------------------

    def book_info(self) -> dict:
        return {
            "source": str(self.book.source),
            "sha256": self.book.digest,
            "pages": self.book.pages,
            "dpi": self.book.dpi,
            "geometry": [self.book.geometry(n).to_dict() for n in range(1, self.book.pages + 1)],
            "counts": self.changes.counts(),
        }

    def page_texts(self) -> dict[int, str]:
        return {n: self.book.text(n) for n in range(1, self.book.pages + 1)}

    def changes_payload(self) -> dict:
        return {
            "counts": self.changes.counts(),
            "categories": list(CATEGORIES),
            "kinds": list(KINDS),
            "statuses": list(STATUSES),
            "changes": [c.to_dict() for c in self.changes.changes],
        }

    def stylesheet_payload(self) -> dict:
        findings = self.sheet.check(self.page_texts())
        return {
            "entries": [e.__dict__ for e in self.sheet.entries],
            "findings": [f.to_dict() for f in findings],
        }

    def reader_page(self, page: int) -> dict:
        """One page for the reader: as printed, and rebuilt from its own lines.

        The left pane is the page image plus the boxes each record was anchored to,
        which is what makes a record visible over the printed page. The right pane
        is the page's own lines with the decided changes written in.
        """
        # The grids are book material and sit under `book/pages/`, which is the book
        # store's root; this surface's own store is `book/review/`. docs/paths.md gives
        # each its own root, so the reader opens the one the grids are under instead of
        # reaching out of its own with `..`.
        book_store = BookStore.open(repo=self.book.store.repo)
        payload = reader.page_payload(page, reader.load_grid(book_store, page),
                                      self.changes.changes)
        payload["image"] = f"/api/pages/{page}.png"
        payload["counts"] = self.changes.counts()
        return payload

    def draft(self):
        return build(self.changes, self.page_texts(), title=self.book.source.stem,
                     source_pages=self.book.pages)

    def draft_payload(self) -> dict:
        draft = self.draft()
        return {
            "final": draft.final,
            "banner": draft.banner,
            "counts": draft.counts,
            "unresolved": [c.to_dict() for c in draft.unresolved],
            "applied": [c.id for c in draft.applied],
            # Two different facts, kept apart: a change the editor declined, and
            # one they accepted that the draft could not contain.
            "skipped": [c.id for c in draft.skipped],
            "missed": [c.id for c in draft.missed],
            "preview": draft.markdown()[:4000],
        }

    # -- writing ------------------------------------------------------------

    def propose(self, payload: dict) -> Change:
        """Anchor a new change to the page and record it.

        The anchor is resolved before the change is stored, so a change that
        cannot be pointed at on the page is refused here rather than sitting in
        the list as a claim the view cannot show.
        """
        page = int(payload["page"])
        kind = payload.get("kind", "replace")
        original = (payload.get("original") or "").strip()
        replacement = (payload.get("replacement") or "").strip()
        occurrence = int(payload.get("occurrence") or 1)
        side = payload.get("side")

        if kind == "query":
            if original:
                anchor = locate(self.book.doc[page - 1], page, original, occurrence, kind="query")
            else:
                anchor = locate_page(self.book.doc[page - 1], page)
        elif kind == "insert":
            neighbour = payload.get("neighbour") or original
            if not neighbour:
                raise ViewerError("an insertion needs the word it goes next to")
            anchor = locate(self.book.doc[page - 1], page, neighbour, occurrence, kind="insert",
                            side=side or "after")
        else:
            anchor = locate(self.book.doc[page - 1], page, original, occurrence, kind=kind)

        change = Change(
            id=new_id(),
            page=page,
            kind=kind,
            category=payload.get("category", "style"),
            original=original,
            replacement=replacement,
            reason=(payload.get("reason") or "").strip(),
            anchor=anchor,
        )
        self.changes.add(change)
        self.changes.save()
        return change

    def resolve(self, change_id: str, status: str) -> Change:
        change = self.changes.resolve(change_id, status)
        self.changes.save()
        if change.resolved_status:
            added = from_accepted(self.changes, self.sheet)
            if added:
                self.sheet.save()
        elif self.sheet.drop_for_change(change.id):
            # The decision behind this entry has been undone, so the entry goes
            # with it. The style sheet is derived from the accepted changes, and a
            # derived record that outlives its source is worse than no record.
            self.sheet.save()
        return change

    def add_style_entry(self, payload: dict) -> StyleEntry:
        entry = StyleEntry(
            term=payload["term"],
            treatment=payload["treatment"],
            rejected=payload["rejected"],
            # The reason is not optional: the style guide refers back to this
            # record, so an entry without one is refused by StyleEntry itself.
            reason=payload["reason"],
            evidence=payload.get("evidence", ""),
            source=payload.get("source", "added by hand in the review surface"),
            change_id=payload.get("change_id"),
        )
        self.sheet.add(entry)
        self.sheet.save()
        return entry

    def sync_style_sheet(self) -> list[StyleEntry]:
        added = from_accepted(self.changes, self.sheet)
        if added:
            self.sheet.save()
        return added

    def write_draft(self, require_final: bool) -> dict:
        draft = self.draft()
        written = write(draft, self.book.store, require_final=require_final)
        return {
            "final": written.final,
            "counts": written.counts,
            "markdown": written.markdown,
            "html": written.html,
            "changelog": written.changelog,
        }


class Handler(BaseHTTPRequestHandler):
    app: ReviewApp
    server_version = "bedit-view"

    # -- plumbing -----------------------------------------------------------

    def log_message(self, fmt: str, *args) -> None:  # quieter, and to stderr
        import sys

        sys.stderr.write("view %s - %s\n" % (self.address_string(), fmt % args))

    def _send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status: int, payload: dict) -> None:
        self._send(status, json.dumps(payload).encode("utf-8"), "application/json")

    def _error(self, status: int, message: str, kind: str = "error") -> None:
        self._json(status, {"error": kind, "message": message})

    def _body(self) -> dict:
        length = int(self.headers.get("Content-Length") or 0)
        if not length:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    # -- routes -------------------------------------------------------------

    def do_GET(self) -> None:  # noqa: N802 (http.server's naming)
        path = unquote(urlparse(self.path).path)
        try:
            if path in ("/", "/index.html"):
                return self._static("index.html")
            if path in ("/reader", "/reader/"):
                return self._static("reader.html")
            if path.startswith("/api/"):
                return self._api_get(path)
            return self._static(path.lstrip("/"))
        except ViewerError as exc:
            self._error(HTTPStatus.UNPROCESSABLE_ENTITY, str(exc), "viewer")
        except FileNotFoundError:
            self._error(HTTPStatus.NOT_FOUND, f"no such path: {path}", "not-found")
        except ValueError as exc:
            self._error(HTTPStatus.UNPROCESSABLE_ENTITY, f"{type(exc).__name__}: {exc}")

    def do_POST(self) -> None:  # noqa: N802
        path = unquote(urlparse(self.path).path)
        try:
            return self._api_post(path, self._body())
        except AnchoringError as exc:
            self._error(HTTPStatus.CONFLICT, str(exc), "unanchored")
        except ExportError as exc:
            self._error(HTTPStatus.CONFLICT, str(exc), "unresolved")
        except ChangeError as exc:
            self._error(HTTPStatus.UNPROCESSABLE_ENTITY, str(exc), "change")
        except (ViewerError, KeyError, ValueError, TypeError) as exc:
            self._error(HTTPStatus.UNPROCESSABLE_ENTITY, f"{type(exc).__name__}: {exc}")

    def _static(self, name: str) -> None:
        target = (WEB_ROOT / name).resolve()
        if not target.is_relative_to(WEB_ROOT.resolve()):
            return self._error(HTTPStatus.FORBIDDEN, "that path is outside the app")
        if not target.is_file():
            raise FileNotFoundError(name)
        kind = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        self._send(HTTPStatus.OK, target.read_bytes(), kind)

    def _api_get(self, path: str) -> None:
        parts = path.strip("/").split("/")  # api, ...
        if parts == ["api", "book"]:
            return self._json(HTTPStatus.OK, self.app.book_info())
        if parts == ["api", "changes"]:
            return self._json(HTTPStatus.OK, self.app.changes_payload())
        if parts == ["api", "stylesheet"]:
            return self._json(HTTPStatus.OK, self.app.stylesheet_payload())
        if parts == ["api", "draft"]:
            return self._json(HTTPStatus.OK, self.app.draft_payload())
        if len(parts) == 3 and parts[1] == "reader":
            return self._json(HTTPStatus.OK, self.app.reader_page(int(parts[2])))
        if len(parts) == 4 and parts[1] == "pages" and parts[3] == "words":
            number = int(parts[2])
            return self._json(
                HTTPStatus.OK,
                {"page": number, "geometry": self.app.book.geometry(number).to_dict(),
                 "words": self.app.book.words(number)},
            )
        if len(parts) == 3 and parts[1] == "pages" and parts[2].endswith(".png"):
            number = int(parts[2].removesuffix(".png"))
            return self._send(HTTPStatus.OK, self.app.book.image(number), "image/png")
        return self._error(HTTPStatus.NOT_FOUND, f"no such endpoint: {path}")

    def _api_post(self, path: str, payload: dict) -> None:
        parts = path.strip("/").split("/")
        if parts == ["api", "changes"]:
            change = self.app.propose(payload)
            return self._json(HTTPStatus.CREATED, {"change": change.to_dict()})
        if len(parts) == 4 and parts[1] == "changes" and parts[3] == "status":
            change = self.app.resolve(parts[2], payload["status"])
            return self._json(HTTPStatus.OK, {"change": change.to_dict(),
                                              "counts": self.app.changes.counts()})
        if parts == ["api", "stylesheet"]:
            entry = self.app.add_style_entry(payload)
            return self._json(HTTPStatus.CREATED, {"entry": entry.__dict__})
        if parts == ["api", "stylesheet", "sync"]:
            added = self.app.sync_style_sheet()
            return self._json(HTTPStatus.OK, {"added": [e.__dict__ for e in added]})
        if parts == ["api", "draft"]:
            written = self.app.write_draft(bool(payload.get("final")))
            return self._json(HTTPStatus.OK, written)
        return self._error(HTTPStatus.NOT_FOUND, f"no such endpoint: {path}")


def serve(app: ReviewApp, host: str = "127.0.0.1", port: int = 8790) -> ThreadingHTTPServer:
    handler = type("BoundHandler", (Handler,), {"app": app})
    return ThreadingHTTPServer((host, port), handler)
