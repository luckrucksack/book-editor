"""The two failures this tool must never swallow."""

from __future__ import annotations


class BookError(Exception):
    """The book could not be read. Carries the reason and, where one exists, the fix."""


class CoverageError(BookError):
    """Figures found and figures described disagree, so the run is not a success."""
