"""The engine: every claim through its verifier, and nothing left unjudged.

The registry is the single place a verifier name becomes a function. A claim
naming a verifier that is not here raises rather than being skipped, because a
claim that quietly goes unchecked is the one failure this whole package exists to
prevent.

A verifier that cannot run — music21 missing, perl absent, a library that will not
import — comes back as `unverifiable` carrying the reason. It never comes back as
a pass, and it never disappears.
"""

from __future__ import annotations

from typing import Callable, Iterable

from . import editorial, midi, perl, theory, timing
from .corpus import CLAIMS
from .model import Claim, ClaimError, Evidence, Finding, Outcome, Verdict, VerifierError

Verifier = Callable[[Claim], Outcome]

def verify_corpus_runs(claim: Claim) -> Outcome:
    """Whether any example in the book needs the perl version the preamble names.

    The preamble asks for a modern perl. Whether that is a requirement or a
    suggestion is settled by the code, and only by the code: if every example runs
    on an older perl, then nothing in the book needs the newer one.

    So every Perl snippet in the corpus is run on every interpreter this machine
    has, rather than comparing version numbers. A version number says what this
    machine happens to have, which is not the question. The run says what the book
    needs, which is.

    A snippet that fails on the old perl and passes on a newer one makes this
    unverifiable, because then the requirement is real and this machine cannot say
    whether the book is right to state it. A snippet that fails everywhere is a
    defect, and defects are what the other records are for.
    """
    minimum = claim.params["minimum"]
    snippets = [
        (other.id, other.params["code"])
        for other in CLAIMS
        if other.verifier in {"perl_runs", "perl_stdout", "perl_constant"}
        and isinstance(other.params.get("code"), str)
    ]
    if not snippets:
        raise VerifierError("the corpus holds no Perl snippets to run")

    interpreters: list[str | None] = [None, *perl.other_perls()]
    versions = [perl.system_perl_version(i or "perl") for i in interpreters]

    results: dict[str, list[tuple[str, int]]] = {sid: [] for sid, _ in snippets}
    for interpreter, version in zip(interpreters, versions):
        for sid, code in snippets:
            results[sid].append((version, perl.run(code, interpreter=interpreter).returncode))

    default_version = versions[0]
    failed_on_default = [sid for sid, runs in results.items() if runs[0][1] != 0]
    dependent = [
        sid
        for sid in failed_on_default
        if any(returncode == 0 for _, returncode in results[sid][1:])
    ]
    failing_everywhere = [sid for sid in failed_on_default if sid not in dependent]

    evidence = Evidence(
        method=f"perl {', '.join(versions)}",
        detail=(
            f"ran {len(snippets)} snippets from the corpus on {len(interpreters)} "
            f"interpreter(s); "
            + (
                "every snippet exited 0 on perl "
                + default_version
                + (
                    f", except {', '.join(failing_everywhere)}, which exited "
                    + ", ".join(
                        f"{results[sid][0][1]} on perl {default_version} and "
                        f"{results[sid][-1][1]} on perl {versions[-1]}"
                        for sid in failing_everywhere
                    )
                    if failing_everywhere
                    else ""
                )
                if not dependent
                else f"version-dependent: {', '.join(dependent)}"
            )
        ),
        result=f"{len(snippets) - len(failed_on_default)} of {len(snippets)} ran on perl {default_version}",
    )

    if dependent:
        return (
            Verdict.UNVERIFIABLE,
            f"{claim.assertion} — {len(dependent)} example(s) run on perl {versions[-1]} and fail "
            f"on perl {default_version} ({', '.join(dependent)}), so the version the preamble names "
            f"is a real requirement and this machine cannot say whether the book is right to ask "
            f"for it",
            evidence,
        )

    reason = (
        f"{claim.assertion} — no example in the book needs it: all {len(snippets)} snippets were "
        f"run on perl {default_version}, which is older than the {minimum} the preamble names"
    )
    if failing_everywhere:
        names = ", ".join(failing_everywhere)
        count = len(failing_everywhere)
        reason += (
            f". {names} {'fails' if count == 1 else 'fail'} on perl {versions[-1]} as well, so "
            f"{'that failure is a defect' if count == 1 else 'those failures are defects'} rather "
            f"than a version requirement"
        )
    return Verdict.CONTRADICTED, reason, evidence


VERIFIERS: dict[str, Verifier] = {
    # music21, offline, and the arithmetic that does not need it
    "pitch_midi": theory.verify_pitch_midi,
    "pitch_class": theory.verify_pitch_class,
    "frequency": theory.verify_frequency,
    "interval": theory.verify_interval,
    "interval_table": theory.verify_interval_table,
    "key_signature": theory.verify_key_signature,
    "scale_spelling": theory.verify_scale_spelling,
    "scale_length": theory.verify_scale_length,
    "mode_rotation": theory.verify_mode_rotation,
    "major_scale_pattern": theory.verify_major_scale_pattern,
    "chord_pitch_classes": theory.verify_chord_pitch_classes,
    "pitch_table": theory.verify_pitch_table,
    "voice_leading": theory.verify_voice_leading,
    "voice_leading_pair": theory.verify_voice_leading_pair,
    "gm_percussion": theory.verify_gm_percussion,
    "octave_span": theory.verify_octave_span,
    # arithmetic
    "ticks": timing.verify_ticks,
    "duration_table": timing.verify_duration_table,
    "swing_split": timing.verify_swing_split,
    "ratio": timing.verify_ratio,
    "polyrhythm": timing.verify_polyrhythm,
    "bit_range": timing.verify_bit_range,
    "ordinal": timing.verify_ordinal,
    "range_contains": timing.verify_range_contains,
    "gate": timing.verify_gate,
    "midpoint": timing.verify_midpoint,
    # the book's own perl, run
    "perl_stdout": perl.verify_perl_stdout,
    "perl_runs": perl.verify_perl_runs,
    "perl_constant": perl.verify_perl_constant,
    "perl_version": perl.verify_perl_version,
    # the files the book's code writes
    "midi_notes": midi.verify_midi_notes,
    "midi_notes_velocities": midi.verify_midi_notes_velocities,
    "midi_timing": midi.verify_midi_timing,
    "midi_invariants": midi.verify_midi_invariants,
    "swing_percentage": midi.verify_swing_percentage,
    # findings that are not computations
    "spec_reference": editorial.spec_reference,
    "ask": editorial.ask,
    # the whole corpus at once
    "corpus_runs": verify_corpus_runs,
}


def run_claim(claim: Claim) -> Finding:
    """Judge one claim, whatever happens."""
    verifier = VERIFIERS.get(claim.verifier)
    if verifier is None:
        raise ClaimError(
            f"claim {claim.id} names verifier {claim.verifier!r}, which does not exist. "
            f"Known verifiers: {', '.join(sorted(VERIFIERS))}"
        )
    try:
        verdict, reason, evidence = verifier(claim)
    except VerifierError as exc:
        # The toolchain could not answer. That is the third verdict, and it is
        # reported as itself: a broken toolchain is not a pass.
        return Finding(claim=claim, verdict=Verdict.UNVERIFIABLE, reason=str(exc), evidence=None)
    except Exception as exc:  # noqa: BLE001 - one defect must not hide the other claims
        # An exception that is not a VerifierError is a bug in this package, not a
        # property of the book. It is still reported as unverifiable rather than
        # allowed to end the run, but the reason says plainly that the defect is
        # ours, so it can never be mistaken for a verdict about the manuscript.
        return Finding(
            claim=claim,
            verdict=Verdict.UNVERIFIABLE,
            reason=f"bverify defect: {type(exc).__name__} in verifier {claim.verifier!r}: {exc}",
            evidence=None,
        )
    return Finding(claim=claim, verdict=verdict, reason=reason, evidence=evidence)


def run_all(
    claims: Iterable[Claim] = CLAIMS,
    on_result: Callable[[Finding], None] | None = None,
) -> list[Finding]:
    """Judge every claim in order, reporting each as it lands."""
    findings: list[Finding] = []
    for claim in claims:
        finding = run_claim(claim)
        findings.append(finding)
        if on_result is not None:
            on_result(finding)
    return findings


def tally(findings: Iterable[Finding]) -> dict[str, int]:
    """How many findings reached each verdict."""
    counts = {verdict.value: 0 for verdict in Verdict}
    for finding in findings:
        counts[finding.verdict.value] += 1
    return counts