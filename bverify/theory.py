"""Music theory, computed by a real engine rather than by a model's opinion.

Every verifier here reads its answer out of music21 — an established
computer-aided musicology toolkit (BSD-3-Clause, offline) — or computes it
directly from MIDI-number arithmetic. Nothing in this module asks a language
model anything.

music21 is imported lazily and cached: a checkout without it still runs the
timing and Perl verifiers, and a theory claim it cannot answer becomes
`unverifiable` with the import error as its reason, which is the honest outcome.
"""

from __future__ import annotations

from typing import Any

from .model import Claim, Evidence, Outcome, Verdict, VerifierError

_MUSIC21: Any = None


def music21() -> Any:
    """The music21 module, imported once. Raises VerifierError if unavailable."""
    global _MUSIC21
    if _MUSIC21 is None:
        try:
            import music21 as _module
        except ImportError as exc:  # pragma: no cover - environment dependent
            raise VerifierError(f"music21 is not installed, so theory cannot be computed: {exc}") from exc
        _MUSIC21 = _module
    return _MUSIC21


def _method() -> str:
    return f"music21 {music21().__version__}"


def _compare(claim: Claim, got: Any, detail: str, *, tolerance: float | None = None) -> Outcome:
    """Turn a computed value into a verdict against what the book asserted."""
    expected = claim.expected
    if tolerance is not None and isinstance(got, (int, float)) and isinstance(expected, (int, float)):
        agreed = abs(got - expected) <= tolerance
    else:
        agreed = got == expected
    evidence = Evidence(method=_method(), detail=detail, result=got)
    if agreed:
        return Verdict.VERIFIED, f"{claim.assertion} — holds", evidence
    return (
        Verdict.CONTRADICTED,
        f"{claim.assertion} — the book says {expected!r}, computed {got!r}",
        evidence,
    )


MODE_CLASSES = {
    "ionian": "MajorScale",
    "major": "MajorScale",
    "dorian": "DorianScale",
    "phrygian": "PhrygianScale",
    "lydian": "LydianScale",
    "mixolydian": "MixolydianScale",
    "aeolian": "MinorScale",
    "minor": "MinorScale",
    "natural minor": "MinorScale",
    "locrian": "LocrianScale",
    "harmonic minor": "HarmonicMinorScale",
    "melodic minor": "MelodicMinorScale",
    "whole tone": "WholeToneScale",
    "chromatic": "ChromaticScale",
    "octatonic": "OctatonicScale",
}


def scale_for(mode: str, tonic: str):
    """A music21 scale object for a mode name.

    music21 10.5.2 has no name-to-class lookup, so the mapping is written out
    here. A mode that is not on the list raises rather than silently falling back
    to a major scale, which would turn an unknown mode into a wrong answer.
    """
    key = mode.strip().lower()
    if key not in MODE_CLASSES:
        raise VerifierError(
            f"no music21 scale is mapped for mode {mode!r}; known modes: "
            + ", ".join(sorted(MODE_CLASSES))
        )
    return getattr(music21().scale, MODE_CLASSES[key])(tonic)


def _names(scale_object, tonic: str) -> list[str]:
    """The scale's own note names from the tonic up.

    The count comes from the scale, never from the claim's expectation. Trimming
    the computed value to the length of the expected one would make a claim about
    a scale with the wrong number of notes impossible to contradict, because the
    check would supply exactly as many notes as the claim asked for.
    """
    octave = 4
    pitches = scale_object.getPitches(f"{tonic}{octave}", f"{tonic}{octave + 1}")
    names = [p.name for p in pitches]
    if len(names) > 1 and names[-1] == names[0]:
        names = names[:-1]  # the closing octave repeats the tonic
    return names


def verify_scale_spelling(claim: Claim) -> Outcome:
    """A scale's note names, spelled, from a tonic and a mode."""
    tonic = claim.params["tonic"]
    mode = claim.params["mode"]
    names = _names(scale_for(mode, tonic), tonic)
    detail = f"music21 {mode} scale on {tonic} -> {names} ({len(names)} notes)"
    return _compare(claim, names, detail)


def verify_mode_rotation(claim: Claim) -> Outcome:
    """The modes of a parent scale are that scale starting on each degree.

    The glossary calls a mode "a scale variant ... derived by starting on
    different degrees of a parent scale". That is checkable: every mode of C
    major must contain exactly the notes of C major, and start on its own degree.
    """
    parent = claim.params["parent"]
    degrees = claim.params["degrees"]  # [[mode, tonic], ...]
    parent_pcs = sorted(p.pitchClass for p in scale_for("major", parent).getPitches(f"{parent}4", f"{parent}5"))
    parent_pcs = sorted(set(parent_pcs))
    computed: dict[str, list[int]] = {}
    for mode, tonic in degrees:
        pcs = sorted({p.pitchClass for p in scale_for(mode, tonic).getPitches(f"{tonic}4", f"{tonic}5")})
        computed[f"{mode} on {tonic}"] = pcs
    got = computed
    detail = (
        f"C major pitch classes {parent_pcs}; each mode's own pitch classes: "
        + "; ".join(f"{name} -> {pcs}" for name, pcs in computed.items())
    )
    evidence = Evidence(method=_method(), detail=detail, result=got)
    wrong = {name: pcs for name, pcs in computed.items() if pcs != parent_pcs}
    if wrong:
        return (
            Verdict.CONTRADICTED,
            f"{claim.assertion} — these modes do not hold the parent scale's notes: {sorted(wrong)}",
            evidence,
        )
    return Verdict.VERIFIED, f"{claim.assertion} — holds", evidence


def verify_pitch_table(claim: Claim) -> Outcome:
    """The chromatic table: pitch class, MIDI number and frequency per note name."""
    names = claim.params["names"]
    rows = []
    for name in names:
        pitch = music21().pitch.Pitch(f"{name}4")
        rows.append([pitch.pitchClass, pitch.midi, round(pitch.frequency, 2)])
    detail = "; ".join(
        f"{name} -> pc {row[0]}, midi {row[1]}, {row[2]} Hz" for name, row in zip(names, rows)
    )
    return _compare(claim, rows, detail)


def verify_interval_table(claim: Claim) -> Outcome:
    """A list of named intervals and their semitone sizes.

    Returns the semitone counts alone, because the counts are what the book
    states; the interval names go in the evidence so the mapping is visible.
    """
    names = claim.params["names"]
    counts = [music21().interval.Interval(name).semitones for name in names]
    detail = "; ".join(f"{name} -> {count} semitones" for name, count in zip(names, counts))
    return _compare(claim, counts, detail)


def verify_scale_length(claim: Claim) -> Outcome:
    """How many notes a scale holds, from the scale itself."""
    tonic = claim.params["tonic"]
    mode = claim.params["mode"]
    pitches = scale_for(mode, tonic).getPitches(f"{tonic}4", f"{tonic}5")
    got = len(pitches) - 1  # the closing octave repeats the tonic
    detail = f"music21 {mode} scale on {tonic} spans {[p.name for p in pitches]} -> {got} distinct degrees"
    return _compare(claim, got, detail)


def verify_octave_span(claim: Claim) -> Outcome:
    """The MIDI numbers a run of named octaves actually covers.

    Scientific pitch notation puts C4 at 60 and B4 at 71, so octaves 4 and 5 run
    60 to 83 and the number after them, 84, is C6 — the first note of the next
    octave. This computes both ends from the note names rather than repeating the
    range the book prints, so an off-by-one at the boundary shows up.
    """
    first = claim.params["first_octave"]
    last = claim.params["last_octave"]
    low = music21().pitch.Pitch(f"C{first}").midi
    high = music21().pitch.Pitch(f"B{last}").midi
    next_tonic = music21().pitch.Pitch(f"C{last + 1}").midi
    got = [low, high]
    detail = (
        f"octave {first} runs C{first} {low} to B{first} {music21().pitch.Pitch(f'B{first}').midi}; "
        f"octave {last} runs C{last} {music21().pitch.Pitch(f'C{last}').midi} to B{last} {high}; "
        f"the next note up is C{last + 1} {next_tonic}"
    )
    return _compare(claim, got, detail)


def verify_voice_leading_pair(claim: Claim) -> Outcome:
    """Two voicings of the same chord, and whether the second moves the voices less.

    The prose claim is comparative — an inversion is smoother than root position —
    so both distances are computed and the comparison itself is the result. A
    single distance would not settle it.
    """
    a = claim.params["a"]
    root = claim.params["root_position"]
    inversion = claim.params["inversion"]

    def distance(x: list[int], y: list[int]) -> int:
        return sum(abs(i - j) for i, j in zip(x, y))

    root_distance = distance(a, root)
    inversion_distance = distance(a, inversion)
    got = {
        "root_position": root_distance,
        "inversion": inversion_distance,
        "inversion_is_closer": inversion_distance < root_distance,
    }
    detail = (
        f"sum |a[i] - b[i]|: {a} to {root} = "
        + " + ".join(str(abs(i - j)) for i, j in zip(a, root))
        + f" = {root_distance}; {a} to {inversion} = "
        + " + ".join(str(abs(i - j)) for i, j in zip(a, inversion))
        + f" = {inversion_distance}"
    )
    return _compare(claim, got, detail)


def verify_gm_percussion(claim: Claim) -> Outcome:
    """MIDI note numbers the book calls percussion, against the GM percussion map.

    music21's percussion map is coarser than the General MIDI specification: it
    folds 35 and 36 both into "Bass Drum" and 42, 44 and 46 all into "Hi-Hat
    Cymbal". So this checks that each number is a mapped percussion note and
    reports the name music21 gives, and the book's own instrument word is left to
    the reason rather than compared as a string that would fail on a synonym.
    """
    from music21.midi import percussion

    mapper = percussion.PercussionMapper()
    numbers = claim.params["numbers"]
    found: dict[int, str] = {}
    missing: list[int] = []
    for number in numbers:
        try:
            found[number] = str(mapper.midiPitchToInstrument(number))
        except Exception:
            missing.append(number)
    detail = f"music21 GM percussion map: " + "; ".join(f"{n} -> {name}" for n, name in found.items())
    evidence = Evidence(method=_method(), detail=detail, result=found)
    if missing:
        return (
            Verdict.CONTRADICTED,
            f"{claim.assertion} — {missing} are not percussion notes in the GM map",
            evidence,
        )
    return Verdict.VERIFIED, f"{claim.assertion} — holds", evidence


def verify_pitch_midi(claim: Claim) -> Outcome:
    """A note name and the MIDI number it denotes, under the book's convention."""
    name = claim.params["name"]
    pitch = music21().pitch.Pitch(name)
    detail = f"music21.pitch.Pitch({name!r}).midi -> {pitch.midi} (nameWithOctave {pitch.nameWithOctave})"
    return _compare(claim, pitch.midi, detail)


def verify_pitch_class(claim: Claim) -> Outcome:
    """A note name and its pitch class, 0..11."""
    name = claim.params["name"]
    pitch = music21().pitch.Pitch(name)
    detail = f"music21.pitch.Pitch({name!r}).pitchClass -> {pitch.pitchClass}"
    return _compare(claim, pitch.pitchClass, detail)


def verify_frequency(claim: Claim) -> Outcome:
    """A note name and the frequency it sounds at, in Hz."""
    name = claim.params["name"]
    pitch = music21().pitch.Pitch(name)
    hz = round(pitch.frequency, 2)
    detail = f"music21.pitch.Pitch({name!r}).frequency -> {pitch.frequency:.4f} Hz, rounded to {hz}"
    return _compare(claim, hz, detail, tolerance=claim.params.get("tolerance", 0.01))


def verify_interval(claim: Claim) -> Outcome:
    """A named interval and its size in semitones."""
    name = claim.params["name"]
    interval = music21().interval.Interval(name)
    detail = f"music21.interval.Interval({name!r}).semitones -> {interval.semitones} ({interval.niceName})"
    return _compare(claim, interval.semitones, detail)


def verify_key_signature(claim: Claim) -> Outcome:
    """A key and the accidentals its signature carries."""
    tonic = claim.params["tonic"]
    key = music21().key.Key(tonic)
    altered = [str(p) for p in key.alteredPitches]
    detail = f"music21.key.Key({tonic!r}).sharps -> {key.sharps}; alteredPitches -> {altered}"
    return _compare(claim, key.sharps, detail)


def verify_chord_pitch_classes(claim: Claim) -> Outcome:
    """A chord's pitch classes, and optionally the quality music21 names it."""
    notes = claim.params["notes"]
    chord = music21().chord.Chord(notes)
    pcs = sorted(p.pitchClass for p in chord.pitches)
    detail = (
        f"music21.chord.Chord({notes}).pitches -> {[p.nameWithOctave for p in chord.pitches]}; "
        f"pitch classes {pcs}; commonName {chord.commonName!r}"
    )
    outcome = _compare(claim, pcs, detail)
    if outcome[0] is Verdict.VERIFIED and "quality" in claim.params:
        if chord.quality != claim.params["quality"]:
            return (
                Verdict.CONTRADICTED,
                f"pitch classes match but music21 names the quality {chord.quality!r}, "
                f"not {claim.params['quality']!r}",
                outcome[2],
            )
    return outcome


def verify_voice_leading(claim: Claim) -> Outcome:
    """The summed semitone motion between two chord voicings, voice by voice.

    This is the book's own `voice_leading_distance` arithmetic, re-done here from
    the numbers in the claim rather than by running the book's subroutine, so the
    check does not depend on the code it is checking.
    """
    a = claim.params["a"]
    b = claim.params["b"]
    if len(a) != len(b):
        raise VerifierError(f"voicings differ in length: {len(a)} and {len(b)}")
    steps = [abs(x - y) for x, y in zip(a, b)]
    total = sum(steps)
    detail = (
        f"sum |a-b| over {a} vs {b} -> "
        + " + ".join(str(s) for s in steps)
        + f" = {total} semitones"
    )
    return _compare(claim, total, detail)


def verify_major_scale_pattern(claim: Claim) -> Outcome:
    """The whole/half step pattern of a major scale, in semitones."""
    pattern = claim.params.get("pattern", [2, 2, 1, 2, 2, 2, 1])
    steps = music21().scale.MajorScale("C").getPitches("C4", "C5")
    got = [b.midi - a.midi for a, b in zip(steps, steps[1:])]
    detail = f"successive semitone steps of a major scale -> {got}"
    return _compare(claim, got, detail)
