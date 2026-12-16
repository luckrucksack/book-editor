"""The errors the review surface raises.

Each one names what was being attempted and what stopped it. `AnchoringError`
is the one that matters most: it is raised instead of recording a change that
would point at words the page does not have.
"""

from __future__ import annotations


class ViewerError(Exception):
    """Something the review surface cannot do, with the reason."""


class AnchoringError(ViewerError):
    """A change could not be located on its page."""


class ExportError(ViewerError):
    """A draft was asked for while something about it was unresolved."""
