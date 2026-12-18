"""Read the MIDI files the book's code writes, and assert what is in them.

A MIDI file is a byte format with a published specification, so "what notes are
in this file" is a fact, not an interpretation. The file is parsed with `mido`
(MIT, pure Python, no runtime dependencies), which is independent of the Perl
stack the book uses to write it, so the check does not lean on the same code it
is testing.

Timing is read in the file's own ticks, not in seconds: a claim about when a note
starts is a claim about ticks, and converting to seconds would drag in a tempo
the claim may not mention.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

from .model import Claim, Evidence, Outcome, Verdict, VerifierError
from .perl import run


@dataclass(frozen=True, slots=True)
class Note:
    """One sounded note, as the file records it."""

    channel: int
    number: int
    velocity: int
    start: int  # absolute ticks from the start of the file
    duration: int  # ticks until the matching note-off

    def as_tuple(self) -> tuple[int, int, int, int]:
        return self.channel, self.number, self.velocity, self.start


def read_notes(path: Path) -> list[Note]:
    """Every note in a MIDI file, in the order it starts."""
    try:
        import mido
    except ImportError as exc:  # pragma: no cover - environment dependent
        raise VerifierError(f"mido is not installed, so MIDI cannot be parsed: {exc}") from exc

    midi = mido.MidiFile(str(path))
    notes: list[Note] = []
    open_notes: dict[tuple[int, int], tuple[int, int]] = {}
    for track in midi.tracks:
        absolute = 0
        for message in track:
            absolute += message.time
            if message.type == "note_on" and message.velocity > 0:
                open_notes[(message.channel, message.note)] = (absolute, message.velocity)
            elif message.type in ("note_off", "note_on"):
                key = (message.channel, message.note)
                if key in open_notes:
                    start, velocity = open_notes.pop(key)
                    notes.append(
                        Note(
                            channel=message.channel,
                            number=message.note,
                            velocity=velocity,
                            start=start,
                            duration=absolute - start,
                        )
                    )
    notes.sort(key=lambda n: (n.start, n.channel, n.number))
    return notes


def _run_and_read(claim: Claim) -> tuple[list[Note], str, Path]:
    """Run the book's code, then parse the MIDI file it wrote.

    `params["channel"]` keeps only one channel's notes. The book's files carry a
    four-note count-in that `MIDI::Util::setup_score` writes on channel 9 before
    the music starts, so a claim about the melodic line has to name the channel
    or it would be compared against the click track too.
    """
    run_result = run(claim.params["code"], keep=True)
    try:
        if run_result.returncode != 0:
            raise VerifierError(
                f"the book's code exited {run_result.returncode}: {run_result.stderr.strip()[-300:]}"
            )
        wanted = claim.params.get("file")
        if wanted:
            path = run_result.workdir / wanted
            if not path.exists():
                raise VerifierError(f"the code ran but wrote no {wanted}")
        else:
            found = run_result.files(".mid")
            if not found:
                raise VerifierError("the code ran but wrote no .mid file")
            path = found[0]
        everything = read_notes(path)
        channel = claim.params.get("channel")
        notes = everything if channel is None else [n for n in everything if n.channel == channel]
        detail = (
            f"ran the book's code, parsed {path.name}"
            + (f", channel {channel}" if channel is not None else "")
            + f", {len(notes)} of {len(everything)} notes: "
            + ", ".join(f"n{n.number}@v{n.velocity}@{n.start}t/{n.duration}t" for n in notes)
        )
        return notes, detail, path
    finally:
        import shutil

        shutil.rmtree(run_result.workdir, ignore_errors=True)


def _method() -> str:
    """Which MIDI reader produced this, named by its installed version.

    mido carries no `__version__` attribute, so the version is read from the
    installed distribution metadata rather than guessed at from the module.
    """
    from importlib.metadata import PackageNotFoundError, version

    try:
        return f"mido {version('mido')}"
    except PackageNotFoundError:  # pragma: no cover - environment dependent
        return "mido (version unknown)"


def verify_midi_notes(claim: Claim) -> Outcome:
    """The sequence of note numbers in the MIDI file the book's code writes."""
    notes, detail, _ = _run_and_read(claim)
    got = [n.number for n in notes]
    evidence = Evidence(method=_method(), detail=detail, result=got)
    if got == claim.expected:
        return Verdict.VERIFIED, f"{claim.assertion} — holds", evidence
    return (
        Verdict.CONTRADICTED,
        f"{claim.assertion} — the book says {claim.expected!r}, the file holds {got!r}",
        evidence,
    )


def verify_midi_notes_velocities(claim: Claim) -> Outcome:
    """The note numbers and their velocities, as (number, velocity) pairs."""
    notes, detail, _ = _run_and_read(claim)
    got = [[n.number, n.velocity] for n in notes]
    evidence = Evidence(method=_method(), detail=detail, result=got)
    if got == claim.expected:
        return Verdict.VERIFIED, f"{claim.assertion} — holds", evidence
    return (
        Verdict.CONTRADICTED,
        f"{claim.assertion} — the book says {claim.expected!r}, the file holds {got!r}",
        evidence,
    )


def _difference(claim: Claim, got: dict) -> str:
    """What the page says against what the file holds.

    A program that draws its notes with `rand` cannot be compared by printing
    the two result dicts. The pitches it lands on differ every run, so a list of
    the ones outside the scale reads as a measurement when it is one sample of
    many, and even its length changes with the draw. What holds on every run is
    how many notes the file holds and which velocities fall outside the range,
    so those are what the comparison names.
    """
    if not claim.params.get("randomised"):
        return f"the book says {claim.expected!r}, the file holds {got!r}"
    low, high = claim.params.get("velocity_range", (None, None))
    said = (
        f"the example writes {got.get('count')} notes where the page's file "
        f"holds {claim.expected.get('count')}"
    )
    stray = list(got.get("outside_velocity") or [])
    if stray and low is not None:
        noun = "velocity" if len(stray) == 1 else "velocities"
        numbers = ", ".join(str(v) for v in stray)
        said += (
            f", and the notes the page means sound at {noun} {numbers}, outside "
            f"the {low} to {high} the code computed"
        )
    return said


def verify_midi_invariants(claim: Claim) -> Outcome:
    """What has to hold in the file even when the program is randomised.

    Some of the book's programs choose pitches with `rand`. Their exact output is
    not reproducible, so an exact note list is not a claim anyone can check. What
    the prose does promise is a set of invariants — every pitch inside the scale,
    every velocity inside a range, the right number of notes — and those are
    checkable on any draw. The result reports every violation rather than a
    yes/no, so a failure says which note broke the rule.
    """
    notes, detail, _ = _run_and_read(claim)
    allowed = claim.params.get("allowed_notes")
    velocity = claim.params.get("velocity_range")
    got = {
        "count": len(notes),
        "channels": sorted({n.channel for n in notes}),
        "outside_scale": sorted({n.number for n in notes if allowed is not None and n.number not in allowed}),
        "outside_velocity": sorted(
            {n.velocity for n in notes if velocity and not velocity[0] <= n.velocity <= velocity[1]}
        ),
    }
    evidence = Evidence(method=_method(), detail=detail, result=got)
    if got == claim.expected:
        return Verdict.VERIFIED, f"{claim.assertion} — holds", evidence
    return (
        Verdict.CONTRADICTED,
        f"{claim.assertion} — {_difference(claim, got)}",
        evidence,
    )


def verify_swing_percentage(claim: Claim) -> Outcome:
    """A swing percentage, checked against the tick split the file actually holds.

    MIDI::Drummer::Tiny takes swing as a percentage of the eighth note. So the
    prediction comes from the percentage and the eighth's length, and the check is
    whether the file's two hi-hat durations are those numbers. The book's word
    "swing" is not compared against anything; the arithmetic behind it is.
    """
    eighth = claim.params["eighth_ticks"]
    percent = claim.expected
    predicted = [math.floor(eighth * percent / 100 + 0.5), 0]
    predicted[1] = eighth - predicted[0]
    notes, detail, _ = _run_and_read(claim)
    observed = sorted({n.duration for n in notes if n.duration < eighth})
    evidence = Evidence(
        method=_method(),
        detail=(
            f"{percent}% of a {eighth}-tick eighth is {eighth * percent / 100} -> {predicted[0]} ticks, "
            f"remainder {predicted[1]}; the file's durations shorter than an eighth -> {observed}; "
            f"{detail}"
        ),
        result=observed,
    )
    if observed == sorted(predicted):
        return Verdict.VERIFIED, f"{claim.assertion} — holds", evidence
    return (
        Verdict.CONTRADICTED,
        f"{claim.assertion} — {percent}% predicts {sorted(predicted)}, the file holds {observed}",
        evidence,
    )


