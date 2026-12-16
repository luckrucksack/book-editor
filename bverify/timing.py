"""Timing and ratio claims, settled by arithmetic.

A tick count, a swing split, a tempo conversion and a polyrhythm ratio are all
exact arithmetic. There is no engine to consult and nothing to interpret, so
these verifiers compute the number and show the working.

The one judgement they make is rounding. A tick count is an integer, and
`round()` is Python's banker's rounding, which would turn 0.5 into 0. Ticks are
computed with `floor(x + 0.5)` instead, so a half-tick rounds up the way a
sequencer does.
"""

from __future__ import annotations

import math

from .model import Claim, Evidence, Outcome, Verdict


def _method() -> str:
    return "arithmetic"


def _compare(claim: Claim, got, detail: str) -> Outcome:
    evidence = Evidence(method=_method(), detail=detail, result=got)
    if got == claim.expected:
        return Verdict.VERIFIED, f"{claim.assertion} — holds", evidence
    return (
        Verdict.CONTRADICTED,
        f"{claim.assertion} — the book says {claim.expected!r}, computed {got!r}",
        evidence,
    )


def ticks(quarter_notes: float, ppq: int) -> int:
    """Ticks for a duration expressed in quarter notes, at a given resolution."""
    return math.floor(quarter_notes * ppq + 0.5)


def verify_ticks(claim: Claim) -> Outcome:
    """A duration in quarter notes, at a resolution, is this many ticks."""
    qn = claim.params["quarter_notes"]
    ppq = claim.params["ppq"]
    got = ticks(qn, ppq)
    detail = f"{qn} quarter notes x {ppq} PPQ = {qn * ppq} ticks -> {got}"
    return _compare(claim, got, detail)


def verify_duration_table(claim: Claim) -> Outcome:
    """Every row of a note-duration table: quarter notes, and ticks at each PPQ.

    `expected` is the book's table as `{symbol: [quarter_notes, ticks96, ticks24]}`.
    """
    rows = claim.params["rows"]  # symbol -> quarter_notes
    ppqs = claim.params["ppqs"]  # symbol -> resolution column order, e.g. [96, 24]
    computed = {
        symbol: [qn] + [ticks(qn, ppq) for ppq in ppqs] for symbol, qn in rows.items()
    }
    detail = "; ".join(
        f"{sym}: {qn} qn -> " + ", ".join(f"{ticks(qn, p)} ticks @{p} PPQ" for p in ppqs)
        for sym, qn in rows.items()
    )
    return _compare(claim, computed, detail)


def verify_swing_split(claim: Claim) -> Outcome:
    """A swing pair: the long beat and the short beat, in ticks.

    The book splits an eighth note into a downbeat and an offbeat, giving the
    downbeat `swing_amount` extra ticks and taking them from the offbeat, so the
    pair must still sum to the unsplit eighth.
    """
    base = claim.params["base_ticks"]
    swing = claim.params["swing_amount"]
    got = [base + swing, base - swing]
    detail = (
        f"eighth = {base} ticks; downbeat {base} + {swing} = {got[0]}, "
        f"offbeat {base} - {swing} = {got[1]}; pair sums to {sum(got)} (unsplit eighth {2 * base})"
    )
    return _compare(claim, got, detail)


def verify_ratio(claim: Claim) -> Outcome:
    """A ratio written as a fraction in lowest terms, e.g. 60:36 -> 5:3."""
    a = claim.params["a"]
    b = claim.params["b"]
    divisor = math.gcd(a, b)
    got = [a // divisor, b // divisor]
    detail = f"gcd({a}, {b}) = {divisor} -> {a} : {b} reduces to {got[0]} : {got[1]}"
    return _compare(claim, got, detail)


def verify_polyrhythm(claim: Claim) -> Outcome:
    """Two metres laid over each other coincide at the least common multiple."""
    a = claim.params["a"]
    b = claim.params["b"]
    lcm = a * b // math.gcd(a, b)
    detail = f"lcm({a}, {b}) = {lcm}: {a} against {b} realigns every {lcm} subdivisions"
    return _compare(claim, lcm, detail)


def verify_bit_range(claim: Claim) -> Outcome:
    """A MIDI field's range, from the width of the field in bits.

    MIDI carries note numbers, velocities and program numbers in 7-bit fields and
    the channel in a 4-bit one, so the ranges follow from the field width and
    nothing else. That is arithmetic, and it is the whole content of the claim.
    """
    bits = claim.params["bits"]
    low = claim.params.get("low", 0)
    top = 2**bits - 1
    if claim.params.get("count"):
        got = 2**bits
        detail = f"a {bits}-bit field holds 2**{bits} = {got} distinct values"
    else:
        got = [low, top]
        detail = f"{bits}-bit field: {low} to 2**{bits} - 1 = {top}"
    return _compare(claim, got, detail)


def verify_gate(claim: Claim) -> Outcome:
    """How much of a note sounds at a given gate ratio, and how much is silence."""
    gate = claim.params["gate"]
    duration = claim.params["duration_ticks"]
    sounded = math.floor(gate * duration + 0.5)
    got = [sounded, duration - sounded]
    detail = (
        f"gate {gate} of a {duration}-tick note: sounded {gate} x {duration} = {gate * duration} "
        f"-> {sounded} ticks, rest {duration - sounded} ticks"
    )
    return _compare(claim, got, detail)


def verify_midpoint(claim: Claim) -> Outcome:
    """The centre value of a MIDI field, rounded up to the first whole number.

    Pan is a 7-bit field, so its centre is 63.5 and the value devices accept as
    centre is 64. This computes it rather than repeating the book's number.
    """
    low = claim.params["low"]
    high = claim.params["high"]
    exact = (low + high) / 2
    got = math.ceil(exact)
    detail = f"centre of {low}..{high} is {low} + {high} over 2 = {exact}, so the first whole value is {got}"
    return _compare(claim, got, detail)


def verify_ordinal(claim: Claim) -> Outcome:
    """A zero-based index and the ordinal the book names it by."""
    index = claim.params["index"]
    got = index + 1
    detail = f"zero-based channel {index} is the {got}th channel"
    return _compare(claim, got, detail)


def verify_range_contains(claim: Claim) -> Outcome:
    """A claimed numeric range, checked against the values the book cites.

    Used for a claim like "rushing is -4 to -12 ticks": the assertion is the
    range, and the values are what the range must hold.
    """
    low, high = sorted((claim.params["low"], claim.params["high"]))
    values = claim.params["values"]
    inside = [v for v in values if low <= v <= high]
    got = [low, high]
    evidence = Evidence(
        method=_method(),
        detail=f"range [{low}, {high}] contains {inside} of {values}",
        result=got,
    )
    if got == claim.expected and len(inside) == len(values):
        return Verdict.VERIFIED, f"{claim.assertion} — holds", evidence
    return (
        Verdict.CONTRADICTED,
        f"{claim.assertion} — the book says {claim.expected!r}, computed {got!r}",
        evidence,
    )
