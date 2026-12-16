"""PyMuPDF, imported once, with a failure that names the interpreter and the fix.

PyMuPDF is installed under `/usr/local/bin/python3` on this machine and not
everywhere. `python3` on PATH does not always resolve to that interpreter — under
a background shell it resolved elsewhere and could not import PyMuPDF, which is
how a viewer failed to start on its first attempt. A bare `import pymupdf` in
that situation raises a traceback naming neither the interpreter nor the fix, so
this module names both.
"""

from __future__ import annotations

import sys

try:
    import pymupdf
except ImportError as exc:  # pragma: no cover - depends on the interpreter
    raise ImportError(
        "bedit needs PyMuPDF and this interpreter does not have it.\n"
        f"  interpreter: {sys.executable}\n"
        f"  install it:  {sys.executable} -m pip install pymupdf\n"
        "  or point bedit at one that has it:  BEDIT_PYTHON=/usr/local/bin/python3 bin/bedit ...\n"
        "  (bin/bedit searches for a working interpreter on its own)"
    ) from exc

__all__ = ["pymupdf"]
