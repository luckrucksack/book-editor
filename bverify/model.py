"""The claim record and the verdict it earns.

A claim is what the book asserts, pinned to the page it asserts it on, with the
inputs a verifier needs and the result the book expects. A finding is a claim
plus the verdict a verifier reached and the evidence it reached it from.

The types are frozen so a verifier cannot quietly rewrite the claim it is
judging, and `Verdict` has exactly three members because there are exactly three
outcomes: the computation agreed, the computation disagreed, or no computation
was available. Collapsing the third into either of the others is the failure this
model exists to prevent.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class Kind(str, Enum):
    """What sort of claim this is, which picks the verifier family."""

    PITCH = "pitch"           # a note name and the MIDI number it denotes
    FREQUENCY = "frequency"   # a note and the Hz it sounds at
    INTERVAL = "interval"     # a named interval and its semitone count
    SCALE = "scale"           # a scale's spelling or its MIDI pitches
    CHORD = "chord"           # a chord's pitch classes or voicing
    KEY = "key"               # a key signature's accidentals
    TIMING = "timing"         # beat subdivisions, PPQ, ticks, tempo
    RATIO = "ratio"           # swing, tuplets, polyrhythm
    CONSTANT = "constant"     # a fixed number from the MIDI or GM spec
    CODE = "code"             # what the book's Perl prints or returns
    MIDI = "midi"             # what a MIDI file the book's code wrote contains
    VOICE_LEADING = "voice_leading"  # a distance between two chord voicings


class Verdict(str, Enum):
    VERIFIED = "verified"
    CONTRADICTED = "contradicted"
    UNVERIFIABLE = "unverifiable"


@dataclass(frozen=True, slots=True)
class Claim:
    """One assertion the book makes, and everything needed to judge it.

    `quote` is the book's own words as they sit on the page — an exact run of
    whole words, because that is what the viewer anchors against. `params` are
    the verifier's inputs; `expected` is what the book says the result is. A
    verifier returns a `Finding`; it never sees a model.

    `fix` is a template for the replacement text when the claim is contradicted,
    with `{result}` standing for the computed value rendered comma-separated and
    `{result_space}` for the same rendered space-separated. It is left unset when
    the correction is not mechanical, and a contradicted claim with no `fix`
    becomes a query rather than a guessed replacement.

    `note` is an observation for the editor, kept in a field of its own so that
    the computation and the commentary on it are never mixed.
    """

    id: str
    kind: Kind
    page: int
    quote: str
    assertion: str
    verifier: str
    params: dict[str, Any] = field(default_factory=dict)
    expected: Any = None
    fix: str | None = None
    note: str | None = None
    category: str | None = None


@dataclass(frozen=True, slots=True)
class Evidence:
    """How a verdict was reached, in a form a reader can re-run by hand.

    `method` names the authority (arithmetic, a library and its version, the
    system perl). `detail` is the computation itself — the numbers, the call,
    the output — so a disagreement can be checked without trusting this code.
    """

    method: str
    detail: str
    result: Any


@dataclass(frozen=True, slots=True)
class Finding:
    claim: Claim
    verdict: Verdict
    reason: str
    evidence: Evidence | None = None

    @property
    def id(self) -> str:
        return self.claim.id

    def line(self) -> str:
        mark = {Verdict.VERIFIED: "ok  ", Verdict.CONTRADICTED: "FAIL", Verdict.UNVERIFIABLE: "??  "}[
            self.verdict
        ]
        return f"{mark} {self.claim.id:22s} p{self.claim.page:<2d} {self.reason}"


class ClaimError(Exception):
    """A claim is malformed, or names a verifier that does not exist."""


class VerifierError(Exception):
    """A verifier could not compute: a missing library, a failed process.

    Raised only when the verifier itself cannot run. The engine turns this into
    an `unverifiable` finding carrying the message, so a broken toolchain shows
    up as "cannot check", never as a pass.
    """


# What a verifier returns: a verdict, a one-line reason, and the evidence.
Outcome = tuple[Verdict, str, "Evidence | None"]
