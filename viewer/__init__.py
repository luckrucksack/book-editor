"""The review surface: the book's pages as the canvas, the changes on top.

`Book` reads the PDF and renders pages. `ChangeSet` holds the edit records.
`Anchor` proves a change sits on real words. `Draft` is what comes out at the
end. `serve` puts it on a port so it can be read in a browser.
"""

from __future__ import annotations

__version__ = "0.1.0"

from .anchor import Anchor, locate, page_words  # noqa: F401
from .consistency import StyleEntry, StyleSheet  # noqa: F401
from .errors import AnchoringError, ExportError, ViewerError  # noqa: F401
from .export import Draft, build, write  # noqa: F401
from .model import BookRef, Change, ChangeSet  # noqa: F401
from .pages import Book  # noqa: F401

__all__ = [
    "Anchor",
    "AnchoringError",
    "Book",
    "BookRef",
    "Change",
    "ChangeSet",
    "Draft",
    "ExportError",
    "StyleEntry",
    "StyleSheet",
    "ViewerError",
    "build",
    "locate",
    "page_words",
    "write",
]
