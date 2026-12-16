"""bedit — prepare a book for editing, and keep the book itself out of git.

The package reads a PDF, measures whether it has a real text layer, finds the
figures, describes them with a vision model, and writes all of that into a
private directory that git is proven to ignore. Nothing here writes into
tracked paths.
"""

__version__ = "0.1.0"
