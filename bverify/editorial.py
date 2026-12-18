"""Findings that are not computations, and are reported as such.

Two kinds of finding reach the editor that no computation settles.

The first is a citation: the book states a value from a fixed external table —
a MIDI control change number, say — and this package does not carry that table.
Writing the number back out and calling it checked would be an assertion wearing
a verdict's clothes, so it is reported unverifiable, with the authority the
reason names. That is a real outcome and it is worth the editor's time: it says
which parts of the book no one here can confirm.

The second is a question. Something the book says that only the author can
settle — whether a glossary entry should carry a second numbering, whether an
ambiguous range means one thing or another. A question is not a claim and cannot
be verified or contradicted, so it is reported unverifiable too, and the engine
turns it into a query rather than a change.

Neither of these is a pass. Nothing in this module ever returns `verified`.
"""

from __future__ import annotations

import re

from .model import Claim, Evidence, Outcome, Verdict


_CC_NUMBER = re.compile(r"\bCC\d+\b")


def _cited_values(claim: Claim) -> str:
    """The values the claim cites, named the way the page names them.

    Read off the quoted span rather than typed into this function, so the reason
    still says what the page says if the page changes.
    """
    found = _CC_NUMBER.findall(claim.quote or "")
    if not found:
        return "these values"
    if len(found) == 1:
        return found[0]
    return ", ".join(found[:-1]) + " and " + found[-1]


def spec_reference(claim: Claim) -> Outcome:
    """A value fixed by an external specification this package does not carry."""
    table = claim.params.get("table", "an external specification")
    return (
        Verdict.UNVERIFIABLE,
        f"{_cited_values(claim)} are fixed by {table}. Nothing here computes them, "
        f"and there is no offline source to check the values against",
        Evidence(
            method="no authority available",
            detail=f"the claim cites {table}; no bundled copy of it exists in this repo",
            result=None,
        ),
    )


def ask(claim: Claim) -> Outcome:
    """A question for the author, which no computation can settle.

    Returned as unverifiable so the engine emits it as a query. The assertion is
    the question, and it is passed through unchanged rather than dressed up as a
    finding this code reached.
    """
    return (
        Verdict.UNVERIFIABLE,
        "A question rather than a computation: " + claim.assertion,
        None,
    )
