"""Every claim the book makes that a computation can settle.

This is the inventory the engine consumes. Each entry names the page, the book's
own words as they sit on that page, and the inputs a verifier needs. The quotes
are written the way a reader would copy them out; `emit.resolve_span` then snaps
each one onto the page's own word boundaries and refuses the record if it cannot,
so a quote here is a claim about the page and never a coordinate.

The claims are grouped by the kind of computation that settles them. Where a
verifier family is listed in `verify.VERIFIERS`, that is the only place the
mapping from name to function lives.
"""

from __future__ import annotations

from .model import Claim, Kind

# --------------------------------------------------------------------------
# The book's own code, as it sits on the page.
#
# The executable lines are copied verbatim and are never tidied: a snippet that
# had been quietly fixed would prove nothing about the book. What is added is
# `print` statements that make the result observable, because a snippet that
# writes a MIDI file prints nothing. No added line changes a value the book's own
# code computes, and where a snippet goes further than the page does — asking the
# library the neighbouring question so the evidence carries both halves of a
# finding — the added line says so in a comment.
# --------------------------------------------------------------------------

P7_SCALE_INTERVALS = """\
use Music::Scales qw(get_scale_MIDI);

# get midi pitch numbers for an a minor scale across an octave
my @pitches = get_scale_MIDI('A', 4, 'minor');

# calculate semitone step intervals between adjacent pitches using map
my @intervals = map { $pitches[$_ + 1] - $pitches[$_] } 0 .. $#pitches - 1;

print "A Minor scale pitches: @pitches\\n";
print "A Minor scale step intervals (semitones): @intervals\\n";

# added by bverify: the same call one octave down. It computes nothing the book
# computes; it asks the library the neighbouring question, so that the record
# carries both halves of the finding rather than asserting the second one.
my @octave_below = get_scale_MIDI('A', 3, 'minor');
print "A Minor scale pitches one octave down: @octave_below\\n";
"""

P8_LENGTH_TABLE = """\
use MIDI::Util qw(midi_dump);

my %lengths = midi_dump('length');

my %names = (
    wn => 'Whole Note',
    hn => 'Half Note',
    qn => 'Quarter Note',
    en => 'Eighth Note',
    sn => 'Sixteenth Note',
);

printf "| %-13s | %-6s | %-13s | %-15s | %-15s |\\n",
    "Note Duration", "Symbol", "Quarter notes", "Ticks at 96 PPQ", "Ticks at 24 PPQ";
print "|---|---|---|---|---|\\n";

my @column;
for my $symbol (qw(wn hn qn en sn)) {
    my $ticks_96 = $lengths{$symbol};
    my $ticks_24 = int($ticks_96 * 24 / 96);
    my $qn_beats = $ticks_96 / 96;
    printf "| %-13s | %-6s | %-13g | %-15d | %-15d |\\n",
        $names{$symbol}, $symbol, $qn_beats, $ticks_96, $ticks_24;
    # added: the page prints this column inside the table above; printing the same
    # value on a line of its own lets the claim read it without the column padding
    push @column, $ticks_96;
}
print "ticks at 96 PPQ: ", join(",", @column), "\\n";
"""

P10_TEST_CHORD_PITCHES = """\
use Test::More;
use Music::Scales qw(get_scale_MIDI);

my @pitches = get_scale_MIDI('C', 4, 'major');

is_deeply [ @pitches[0,2,4] ], [60, 64, 67], 'Root pitch, major 3rd, perfect 5th';

done_testing();
"""

P10_C_MAJOR_VALUES = """\
use Music::Scales qw(get_scale_MIDI);

my @pitches = get_scale_MIDI('C', 4, 'major');
print "@pitches\\n";
"""

P11_SIMPLE_MIDI = """\
use MIDI::Util qw(setup_score set_time_signature);

my $score = setup_score();
set_time_signature($score, '4/4');
$score->patch_change(0, 0);
$score->n('wn', 'C4', 100);
$score->write_score('simple_midi.mid');
"""

P13_C_MAJOR_SCALE = """\
use Music::Scales qw(get_scale_MIDI);
use MIDI::Util qw(setup_score);

my @pitches = get_scale_MIDI('C', 4, 'major');

my $score = setup_score();
$score->n('qn', $_) for @pitches;
$score->write_score('c_major_scale.mid');
"""

P13_C_MINOR_MELODY = """\
use Music::Scales qw(get_scale_MIDI);
use MIDI::Util qw(setup_score);

my @pitches = (
    get_scale_MIDI('C', 4, 'minor'),
    get_scale_MIDI('C', 5, 'minor'),
);

my $score = setup_score();

for (1 .. 32) {
    my $pitch = $pitches[rand @pitches];
    $score->n('en', $pitch);
}

$score->write_score('c_minor_melody.mid');
"""

P14_PENTATONIC_BASS = """\
use Music::Scales qw(get_scale_MIDI);
use MIDI::Util qw(setup_score);

my @pitches = get_scale_MIDI('C', 2, 'pminor');

my $score = setup_score();

my @pattern = (0, 1, 2, 3, 4, 3, 2, 1);

for my $i (0 .. 7) {
    my $pitch = $pitches[$pattern[$i % @pattern]];
    $score->n('hn', $pitch);
}

$score->write_score('c_pentatonic_minor_bass.mid');
"""

P16_SWING = """\
use MIDI::Util qw(setup_score TICKS);

my $score = setup_score(channel => 9);

my $base_ticks = TICKS / 2;
my $swing_amount = 12;

for my $beat (0 .. 7) {
    if ($beat % 2 == 0) {
        $score->n('d' . $base_ticks + $swing_amount, 42);
    } else {
        $score->n('d' . $base_ticks - $swing_amount, 42);
    }
}

$score->write_score('drummer_swing.mid');
"""

P16_DRUMMER_SWING = """\
use MIDI::Drummer::Tiny ();

my $d = MIDI::Drummer::Tiny->new(file => 'drummer_swing.mid');

$d->metronome4($d->bars, $d->closed_hh, $d->eighth, 60);

$d->write;
"""

P20_ARTICULATION = """\
use Music::Scales qw(get_scale_MIDI);
use MIDI::Util qw(setup_score);

my @pitches = get_scale_MIDI('C', 4, 'minor');

my $score = setup_score();

# 1. staccato
for (1 .. 4) {
    my $pitch = $pitches[rand @pitches];
    my $velocity = int(rand(40)) + 80;
    $score->n('en', $pitch, $velocity);
    $score->r('en');
}

# 2. legato
for (1 .. 4) {
    my $pitch = $pitches[rand @pitches];
    my $velocity = int(rand(40)) + 80;
    $score->n('qn', $pitch, $velocity);
}

$score->write_score('articulation.mid');
"""

P18_VOICE_LEADING = """\
sub voice_leading_distance {
    my ($chord_a, $chord_b) = @_;
    my $total_distance = 0;
    for my $i (0..$#$chord_a) {
        $total_distance += abs($chord_a->[$i] - $chord_b->[$i]);
    }
    return $total_distance;
}

my $c_maj      = [60, 64, 67];
my $f_maj_root = [53, 57, 60];
my $f_maj_inv  = [60, 65, 69];

print "Distance to root position: ", voice_leading_distance($c_maj, $f_maj_root), "\\n";
print "Distance to inversion: ", voice_leading_distance($c_maj, $f_maj_inv), "\\n";
"""

P22_SONG_STRUCTURE = """\
use MIDI::Util qw(setup_score);

my $score = setup_score();

sub section_a {
    my $s = shift;
    $s->n('qn', 'C4');
    $s->n('qn', 'E4');
    $s->n('hn', 'G4');
}

sub section_b {
    my $s = shift;
    $s->n('qn', 'F4');
    $s->n('qn', 'A4');
    $s->n('hn', 'C5');
}

# Assemble A-B-A Song Structure
section_a($score);
section_b($score);
section_a($score);

$score->write_score('song_structure.mid');
"""

C_MAJOR_TRIAD = [60, 64, 67]
F_MAJOR_ROOT = [53, 57, 60]
F_MAJOR_INVERSION = [60, 65, 69]

# The twelve chromatic names, in the order the book's own table lists them.
CHROMATIC_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

# The book's chromatic table, as [pitch class, MIDI number, Hz].
CHROMATIC_ROWS = [
    [0, 60, 261.63],
    [1, 61, 277.18],
    [2, 62, 293.66],
    [3, 63, 311.13],
    [4, 64, 329.63],
    [5, 65, 349.23],
    [6, 66, 369.99],
    [7, 67, 392.00],
    [8, 68, 415.30],
    [9, 69, 440.00],
    [10, 70, 466.16],
    [11, 71, 493.88],
]

# The seven modes of C major, each starting on its next degree.
C_MAJOR_MODES = [
    ["ionian", "C"],
    ["dorian", "D"],
    ["phrygian", "E"],
    ["lydian", "F"],
    ["mixolydian", "G"],
    ["aeolian", "A"],
    ["locrian", "B"],
]

C_MAJOR_PITCH_CLASSES = [0, 2, 4, 5, 7, 9, 11]

# What MIDI::Util::setup_score writes before the music starts: four quarter notes
# on channel 9, note 42, at the module's own default volume. Every file the book
# produces with setup_score carries them, and the prose never mentions them.
COUNT_IN = {"channel": 9, "note": 42, "count": 4}

# C minor, octaves 4 and 5, as get_scale_MIDI returns it.
C_MINOR_4_5 = [60, 62, 63, 65, 67, 68, 70, 72, 74, 75, 77, 79, 80, 82]

CLAIMS: tuple[Claim, ...] = (
    # ------------------------------------------------------------------
    # The convention: what a note name means. Read from the book's own
    # sentences, so every later verdict is stated in the book's frame.
    # ------------------------------------------------------------------
    Claim(
        id="conv.middle-c",
        kind=Kind.PITCH,
        page=6,
        quote="Middle C is MIDI pitch number 60.",
        assertion="middle C is MIDI pitch number 60",
        verifier="pitch_midi",
        params={"name": "C4"},
        expected=60,
    ),
    Claim(
        id="conv.middle-c-glossary",
        kind=Kind.PITCH,
        page=25,
        quote="where Middle C (C4) is pitch number 60",
        assertion="the book's Middle C is spelled C4 and is MIDI 60",
        verifier="pitch_midi",
        params={"name": "C4"},
        expected=60,
    ),
    Claim(
        id="conv.a4-hz",
        kind=Kind.FREQUENCY,
        page=25,
        quote="concert pitch A4 = 440 Hz",
        assertion="A4 sounds at 440 Hz",
        verifier="frequency",
        params={"name": "A4"},
        expected=440.0,
    ),
    Claim(
        id="conv.octave-semitones",
        kind=Kind.INTERVAL,
        page=25,
        quote="spanning 12 semitones",
        assertion="an octave spans 12 semitones",
        verifier="interval",
        params={"name": "P8"},
        expected=12,
    ),
    Claim(
        id="conv.whole-step",
        kind=Kind.INTERVAL,
        page=25,
        quote="A musical interval equal to two semitones (e.g., C to D)",
        assertion="a whole step is two semitones",
        verifier="interval",
        params={"name": "M2"},
        expected=2,
    ),

    # ------------------------------------------------------------------
    # The chromatic table: pitch class, MIDI number and frequency, all
    # three numeric columns at once.
    # ------------------------------------------------------------------
    Claim(
        id="table.chromatic",
        kind=Kind.PITCH,
        page=6,
        quote="Note Name,Pitch Class,MIDI Number,Frequency (Hz)",
        assertion="the chromatic table's pitch classes, MIDI numbers and frequencies are right",
        verifier="pitch_table",
        params={"names": CHROMATIC_NAMES},
        expected=CHROMATIC_ROWS,
    ),
    Claim(
        id="table.chromatic-row",
        kind=Kind.FREQUENCY,
        page=6,
        quote="G# / Ab,8,68,415.30",
        assertion="the table's row for G#/Ab gives pitch class 8, MIDI 68 and 415.30 Hz",
        verifier="pitch_table",
        params={"names": CHROMATIC_NAMES},
        expected=CHROMATIC_ROWS,
    ),

    # ------------------------------------------------------------------
    # The C major triad, spelled and numbered.
    # ------------------------------------------------------------------
    Claim(
        id="chord.c-major-triad",
        kind=Kind.CHORD,
        page=6,
        quote="A C Major triad consists of pitches 60 (C4), 64 (E4), and 67 (G4).",
        assertion="a C major triad is C4, E4 and G4, which are MIDI 60, 64 and 67",
        verifier="chord_pitch_classes",
        params={"notes": ["C4", "E4", "G4"]},
        expected=[0, 4, 7],
    ),

    # ------------------------------------------------------------------
    # MIDI protocol ranges. These follow from the width of the field, which
    # is arithmetic, not a value copied out of the book.
    # ------------------------------------------------------------------
    Claim(
        id="midi.note-number-range",
        kind=Kind.CONSTANT,
        page=6,
        quote="represented by MIDI note numbers (0 to 127)",
        assertion="a MIDI note number runs from 0 to 127",
        verifier="bit_range",
        params={"bits": 7},
        expected=[0, 127],
    ),
    Claim(
        id="midi.velocity-range",
        kind=Kind.CONSTANT,
        page=6,
        quote="measured on a MIDI scale from 0 to 127",
        assertion="velocity runs from 0 to 127",
        verifier="bit_range",
        params={"bits": 7},
        expected=[0, 127],
    ),
    Claim(
        id="midi.channel-count",
        kind=Kind.CONSTANT,
        page=11,
        quote="MIDI transmits data over 16 independent channels (Channels 0 through 15)",
        assertion="MIDI has 16 channels numbered 0 through 15",
        verifier="bit_range",
        params={"bits": 4},
        expected=[0, 15],
    ),
    Claim(
        id="midi.channel-9-ordinal",
        kind=Kind.CONSTANT,
        page=11,
        quote="Channel 9 (10th channel) is conventionally reserved for percussion",
        assertion="zero-based channel 9 is the tenth channel",
        verifier="ordinal",
        params={"index": 9},
        expected=10,
    ),
    Claim(
        id="midi.program-range",
        kind=Kind.CONSTANT,
        page=11,
        quote="Switches instrument patches (0 to 127) on a target channel",
        assertion="a program change runs from 0 to 127",
        verifier="bit_range",
        params={"bits": 7},
        expected=[0, 127],
    ),
    Claim(
        id="midi.gm-patch-count",
        kind=Kind.CONSTANT,
        page=27,
        quote="128 instrument patch names and Channel 10 percussion sounds",
        assertion="General MIDI defines 128 instrument patches",
        verifier="bit_range",
        params={"bits": 7, "count": True},
        expected=128,
    ),
    Claim(
        id="midi.gm-percussion",
        kind=Kind.CONSTANT,
        page=15,
        quote="kick drum (36), snare drum (38/40), and closed hi-hat (42)",
        assertion="36, 38, 40 and 42 are General MIDI percussion notes",
        verifier="gm_percussion",
        params={"numbers": [36, 38, 40, 42]},
        expected=None,
    ),
    Claim(
        id="midi.pan-centre",
        kind=Kind.CONSTANT,
        page=20,
        quote="Moves sound across the stereo field (0 = Left, 64 = Center, 127 = Right)",
        assertion="the centre of the pan field is 64",
        verifier="midpoint",
        params={"low": 0, "high": 127},
        expected=64,
    ),

    # ------------------------------------------------------------------
    # Intervals, in the order the book lists them.
    # ------------------------------------------------------------------
    Claim(
        id="interval.table",
        kind=Kind.INTERVAL,
        page=7,
        quote="Unison : 0 semitones",
        assertion="the book's interval sizes are 0, 3, 4, 5, 7 and 12 semitones",
        verifier="interval_table",
        params={"names": ["P1", "m3", "M3", "P4", "P5", "P8"]},
        expected=[0, 3, 4, 5, 7, 12],
    ),
    Claim(
        id="interval.tritone",
        kind=Kind.INTERVAL,
        page=26,
        quote="A 6-semitone interval (augmented 4th / diminished 5th)",
        assertion="a tritone is 6 semitones, spelled either as an augmented 4th or a diminished 5th",
        verifier="interval_table",
        params={"names": ["A4", "d5"]},
        expected=[6, 6],
    ),

    # ------------------------------------------------------------------
    # Scales and modes.
    # ------------------------------------------------------------------
    Claim(
        id="scale.major-pattern",
        kind=Kind.SCALE,
        page=7,
        quote="A Major scale follows the pattern: Whole, Whole, Half, Whole, Whole, Whole, Half",
        assertion="the major scale's step pattern is 2, 2, 1, 2, 2, 2, 1 semitones",
        verifier="major_scale_pattern",
        params={},
        expected=[2, 2, 1, 2, 2, 2, 1],
    ),
    Claim(
        id="scale.c-major-spelling",
        kind=Kind.SCALE,
        page=18,
        quote="# C, D, E, F, G, A, B",
        assertion="the C major scale is spelled C, D, E, F, G, A, B",
        verifier="scale_spelling",
        params={"tonic": "C", "mode": "major"},
        expected=["C", "D", "E", "F", "G", "A", "B"],
    ),
    Claim(
        id="scale.diatonic-seven",
        kind=Kind.SCALE,
        page=25,
        quote="A seven-note scale constructed from a sequence of five whole steps and two half steps",
        assertion="the diatonic scale has seven notes",
        verifier="scale_length",
        params={"tonic": "C", "mode": "major"},
        expected=7,
    ),
    Claim(
        id="scale.chromatic-twelve",
        kind=Kind.SCALE,
        page=25,
        quote="A 12-note scale containing every semitone within an octave",
        assertion="the chromatic scale has twelve notes",
        verifier="scale_length",
        params={"tonic": "C", "mode": "chromatic"},
        expected=12,
    ),
    Claim(
        id="scale.modes-of-parent",
        kind=Kind.SCALE,
        page=25,
        quote="derived by starting on different degrees of a parent scale",
        assertion="each mode of C major holds exactly the notes of C major",
        verifier="mode_rotation",
        params={"parent": "C", "degrees": C_MAJOR_MODES},
        expected=[C_MAJOR_PITCH_CLASSES],
    ),

    # ------------------------------------------------------------------
    # Timing and rhythm, by arithmetic.
    # ------------------------------------------------------------------
    Claim(
        id="timing.ppq-96",
        kind=Kind.TIMING,
        page=7,
        quote="MIDI files use 96 PPQ.",
        assertion="the resolution the book's library uses is 96 ticks per quarter note",
        verifier="perl_constant",
        params={"code": "use MIDI::Util qw(TICKS); print TICKS;"},
        expected="96",
    ),
    Claim(
        id="timing.subdivisions",
        kind=Kind.TIMING,
        page=7,
        quote="a quarter note contains 96 ticks, an eighth note contains 48 ticks, and a sixteenth note contains 24 ticks",
        assertion="at 96 PPQ a quarter is 96 ticks, an eighth 48 and a sixteenth 24",
        verifier="duration_table",
        params={"rows": {"qn": 1, "en": 0.5, "sn": 0.25}, "ppqs": [96]},
        expected={"qn": [1, 96], "en": [0.5, 48], "sn": [0.25, 24]},
    ),
    Claim(
        id="timing.duration-table",
        kind=Kind.TIMING,
        page=7,
        quote="Note Duration,Symbol,Quarter notes,Ticks at 96 PPQ,Ticks at 24 PPQ",
        assertion="every row of the duration table is right at both resolutions",
        verifier="duration_table",
        params={
            "rows": {"wn": 4, "hn": 2, "qn": 1, "en": 0.5, "sn": 0.25},
            "ppqs": [96, 24],
        },
        expected={
            "wn": [4, 384, 96],
            "hn": [2, 192, 48],
            "qn": [1, 96, 24],
            "en": [0.5, 48, 12],
            "sn": [0.25, 24, 6],
        },
    ),
    Claim(
        id="code.length-table",
        kind=Kind.CODE,
        page=8,
        quote="my %lengths = midi_dump('length');",
        assertion="The code that builds the duration table prints the table page 7 states",
        verifier="perl_stdout",
        params={"code": P8_LENGTH_TABLE, "extract": r"^ticks at 96 PPQ: (.+)$"},
        expected="384,192,96,48,24",
        note=(
            "The code prints a table of zeros where the page-7 table it exists to build "
            "says a whole note is 4 quarter notes and 384 ticks. Two faults, and correcting "
            "either one alone is not enough. midi_dump('length') returns a hash reference, "
            "so assigning it to a hash builds a one-key hash and every lookup comes back "
            "undef. And the key is the wrong one: MIDI::Util keeps 'length' and 'ticks' side "
            "by side, 'length' counting quarter notes and 'ticks' holding the same values "
            "already multiplied by 96, which is the column this table is headed with. The "
            "line directly above the call asks for the second of those in as many words, so "
            "the page disagrees with itself here. Reading the reference and asking for ticks "
            "together, with my $lengths = midi_dump('ticks'); and "
            "my $ticks_96 = $lengths->{$symbol};, reproduces the page-7 table row for row: "
            "wn 4 384 96, hn 2 192 48, qn 1 96 24, en 0.5 48 12, sn 0.25 24 6."
        ),
    ),
    Claim(
        id="timing.rushing-range",
        kind=Kind.TIMING,
        page=16,
        quote="Play notes slightly ahead of the beat (-4 to -12 ticks)",
        assertion="rushing is a range of 4 to 12 ticks ahead of the beat",
        verifier="range_contains",
        params={"low": -4, "high": -12, "values": [-4, -8, -12]},
        expected=[-12, -4],
    ),
    Claim(
        id="timing.lagging-range",
        kind=Kind.TIMING,
        page=16,
        quote="Play notes slightly behind the beat (+4 to +12 ticks)",
        assertion="lagging is a range of 4 to 12 ticks behind the beat",
        verifier="range_contains",
        params={"low": 4, "high": 12, "values": [4, 8, 12]},
        expected=[4, 12],
    ),
    Claim(
        id="timing.polyrhythm",
        kind=Kind.RATIO,
        page=26,
        quote="3 beats against 4 beats",
        assertion="three against four realigns every twelve subdivisions",
        verifier="polyrhythm",
        params={"a": 3, "b": 4},
        expected=12,
    ),
    Claim(
        id="timing.gate-staccato",
        kind=Kind.RATIO,
        page=20,
        quote="Gate ratio of 0.5 (note plays for half its duration, rests for half)",
        assertion="a gate ratio of 0.5 sounds for half the note and rests for half",
        verifier="gate",
        params={"gate": 0.5, "duration_ticks": 96},
        expected=[48, 48],
    ),

    # ------------------------------------------------------------------
    # The book's own code, run. Every snippet is the page's, verbatim.
    # ------------------------------------------------------------------
    Claim(
        id="code.a-minor-pitches",
        kind=Kind.CODE,
        page=7,
        quote="# 57, 59, 60, 62, 64, 65, 67, 69",
        assertion="get_scale_MIDI('A', 4, 'minor') returns 57, 59, 60, 62, 64, 65, 67, 69",
        verifier="perl_stdout",
        params={"code": P7_SCALE_INTERVALS, "extract": r"^A Minor scale pitches: (.+)$"},
        expected="57 59 60 62 64 65 67 69",
        note=(
            "I ran the code twice, in two separate setups, and it printed 69 71 72 74 "
            "76 77 79 both times. The comment's eight values are the octave-3 scale, "
            "57 59 60 62 64 65 67, with the octave-4 tonic 69 appended, which the library "
            "never returns as one scale. The comment on that line and the call on that line "
            "cannot both be right as written: either the comments belong to an octave-3 "
            "call, or the call asks for the wrong octave. Which of the two to change is the "
            "author's to settle, so this is a query rather than a replacement."
        ),
    ),
    Claim(
        id="code.a-minor-intervals",
        kind=Kind.CODE,
        page=7,
        quote="# 2 1 2 2 1 2 2",
        assertion="The code prints the step intervals its comment shows",
        verifier="perl_stdout",
        params={
            "code": P7_SCALE_INTERVALS,
            "extract": r"^A Minor scale step intervals \(semitones\): (.+)$",
        },
        expected="2 1 2 2 1 2 2",
        note=(
            "The comment's seven numbers are the natural minor pattern, and they are right "
            "as a statement about the scale. The print has six of them because "
            "get_scale_MIDI returned seven pitches, so the step from the seventh back up to "
            "the octave is never computed. The six printed are the first six steps of the "
            "pattern the comment names. Which side to change is the same octave question the "
            "comment above raises, so this is a query rather than a replacement."
        ),
    ),
    Claim(
        id="code.test-chord-pitches",
        kind=Kind.CODE,
        page=10,
        quote="'Root pitch, major 3rd, perfect 5th';",
        assertion="the book's own Test::More assertion about the C major triad passes",
        verifier="perl_stdout",
        params={"code": P10_TEST_CHORD_PITCHES, "extract": r"(ok 1 .*)"},
        expected="ok 1 - Root pitch, major 3rd, perfect 5th",
    ),
    Claim(
        id="code.c-major-values",
        kind=Kind.CODE,
        page=10,
        quote="# (60, 62, 64, 65, 67, 69, 71)",
        assertion="get_scale_MIDI('C', 4, 'major') returns 60, 62, 64, 65, 67, 69, 71",
        verifier="perl_stdout",
        params={"code": P10_C_MAJOR_VALUES, "extract": r"^(\d[\d ]*)$"},
        expected="60 62 64 65 67 69 71",
    ),
    Claim(
        id="code.c-major-comment",
        kind=Kind.CODE,
        page=13,
        quote="# 60, 62, 64, 65, 67, 69, 71",
        assertion="the C major scale is MIDI 60, 62, 64, 65, 67, 69, 71",
        verifier="perl_stdout",
        params={"code": P10_C_MAJOR_VALUES, "extract": r"^(\d[\d ]*)$"},
        expected="60 62 64 65 67 69 71",
    ),
    Claim(
        id="code.simple-midi",
        kind=Kind.CODE,
        page=11,
        quote="$score->n('wn', 'C4', 100); # duration whole-note, pitch c4, velocity 100",
        assertion=(
            "The example writes one whole note at C4 with velocity 100, as its comment says"
        ),
        verifier="midi_notes_velocities",
        params={"code": P11_SIMPLE_MIDI, "file": "simple_midi.mid", "channel": 0},
        expected=[[48, 100]],
        fix="$score->n('wn', 'C4', 'V100'); # duration whole-note, pitch c4, velocity 100",
        note=(
            "MIDI::Simple reads each argument to n() by its form: a bare integer is a note "
            "number, and volume has to be written with a leading V. So the 100 in the book's "
            "line is played as a second note and the C4 sounds at the setup_score default "
            "velocity of 120, where the comment says velocity 100. Adding the V is the whole "
            "of the fix. The pitch is left as the author wrote it: MIDI::Simple's note names "
            "sit an octave below the scientific convention the book uses in its prose, so "
            "'C4' here is MIDI 48 while the book's tables call C4 60. Both are correct inside "
            "their own convention, and which one the code should follow is a separate "
            "question from this one."
        ),
    ),
    Claim(
        id="code.c-minor-melody",
        kind=Kind.MIDI,
        page=13,
        quote="# 2 minor key octaves",
        assertion="the melody stays inside the two octaves of C minor the code collects",
        verifier="midi_invariants",
        params={
            "code": P13_C_MINOR_MELODY,
            "file": "c_minor_melody.mid",
            "channel": 0,
            "allowed_notes": C_MINOR_4_5,
            "velocity_range": [1, 127],
        },
        expected={"count": 32, "channels": [0], "outside_scale": [], "outside_velocity": []},
    ),
    Claim(
        id="code.pentatonic-bass",
        kind=Kind.CODE,
        page=14,
        quote="# C2 pentatonic minor scale",
        assertion="get_scale_MIDI('C', 2, 'pminor') is a C2 pentatonic minor scale",
        verifier="midi_notes",
        params={"code": P14_PENTATONIC_BASS, "file": "c_pentatonic_minor_bass.mid", "channel": 0},
        expected=[36, 39, 41, 43, 46, 43, 41, 39],
    ),
    Claim(
        id="code.song-structure",
        kind=Kind.CODE,
        page=22,
        quote="# Assemble A-B-A Song Structure",
        assertion="the arrangement plays section A, then B, then A",
        verifier="midi_notes",
        params={"code": P22_SONG_STRUCTURE, "file": "song_structure.mid", "channel": 0},
        expected=[48, 52, 55, 53, 57, 60, 48, 52, 55],
        note=(
            "The pitches sit an octave below the numbers the book gives the same note "
            "names, because MIDI::Simple numbers octaves one lower than the book's own "
            "convention: the book calls middle C 60, and the code's 'C4' is written as "
            "48. The page's claim is about the order of the sections, and the file holds "
            "A, then B, then A."
        ),
    ),
    Claim(
        id="code.swing-offbeat",
        kind=Kind.CODE,
        page=16,
        quote="$score->n('d' . $base_ticks - $swing_amount, 42);",
        assertion="The swing example runs and writes a swung hi-hat part",
        verifier="perl_runs",
        params={"code": P16_SWING},
        expected="exit 0",
        fix="$score->n('d' . ($base_ticks - $swing_amount), 42);",
        note=(
            "In Perl the concatenation operator sits at the same precedence as + and -, and "
            "they associate left, so 'd' . $base_ticks - $swing_amount is ('d48') - 12. A "
            "string that begins with a letter has no numeric part, so 'd48' counts as 0 and "
            "the expression is -12, and n() refuses it for that reason. "
            "The downbeat line above it is the same expression with +, and 0 + 12 is 12, so "
            "it does not crash: it quietly plays a 12-tick note where the 60 ticks the "
            "comment describes belong. Parenthesising the arithmetic fixes both lines, and "
            "both perls this machine has refuse the same one at the same place."
        ),
    ),
    Claim(
        id="code.swing-intent",
        kind=Kind.RATIO,
        page=16,
        quote="# shift 12 ticks",
        assertion="the intended swing pair is a 60-tick downbeat and a 36-tick offbeat",
        verifier="swing_split",
        params={"base_ticks": 48, "swing_amount": 12},
        expected=[60, 36],
        note=(
            "The arithmetic the comment describes is sound; it is the expression that "
            "carries it into the call that does not survive Perl's precedence rules."
        ),
    ),
    Claim(
        id="code.drummer-swing-60",
        kind=Kind.MIDI,
        page=16,
        quote="# 60% swing for 4 bars in 4/4 time",
        assertion="a swing of 60 gives the downbeat 60 per cent of the eighth and the offbeat 40 per cent",
        verifier="swing_percentage",
        params={
            "code": P16_DRUMMER_SWING,
            "file": "drummer_swing.mid",
            "channel": 9,
            "eighth_ticks": 48,
        },
        expected=60,
        note=(
            "MIDI::Drummer::Tiny splits the eighth note by the percentage, so 48 ticks at "
            "60 per cent is 28.8, written as 29, and the remainder as 19. The claim is "
            "checked against those two numbers rather than against the word 'swing'."
        ),
    ),
    Claim(
        id="code.articulation-velocity",
        kind=Kind.MIDI,
        page=20,
        quote="$score->n('en', $pitch, $velocity);",
        assertion=(
            "Each note carries the velocity the code computed, and every pitch is in C minor"
        ),
        verifier="midi_invariants",
        params={
            "code": P20_ARTICULATION,
            "file": "articulation.mid",
            "channel": 0,
            "allowed_notes": [60, 62, 63, 65, 67, 68, 70],
            "velocity_range": [80, 119],
            # the program picks its pitches with rand, so which ones fall outside
            # the scale is one draw; the reason names the count and the velocities
            "randomised": True,
        },
        expected={"count": 8, "channels": [0], "outside_scale": [], "outside_velocity": []},
        fix="$score->n('en', $pitch, 'V' . $velocity);",
        note=(
            "The same argument-form problem as the simple MIDI example. A bare integer in "
            "n() is a note number, so every computed velocity between 80 and 119 is played "
            "as an extra note and the real notes all sound at setup_score's default 120. The "
            "page's own text settles which side to change: it says velocity controls note "
            "volume and timbre, and the point of the example is varying velocities over "
            "time, so the computed number is meant as the volume and has to be written as "
            "such for n() to read it that way."
        ),
    ),
    Claim(
        id="code.voice-leading-root",
        kind=Kind.VOICE_LEADING,
        page=19,
        quote="# 15 semitones",
        assertion="The distance from C major to F major in root position is 15 semitones",
        verifier="perl_stdout",
        params={"code": P18_VOICE_LEADING, "extract": r"root position: (\d+)"},
        expected="15",
        note=(
            "The chords the code defines are 7 semitones apart in all three voices, so the "
            "total is 21. Fifteen is the distance to F major voiced an octave higher, at 65, "
            "69 and 72, so the comment was written against a voicing the code does not use. "
            "Changing the comment to 21 and changing the chord to that higher voicing both "
            "make the page agree with itself, and the arithmetic does not choose between "
            "them. No replacement is proposed."
        ),
    ),
    Claim(
        id="code.voice-leading-inversion",
        kind=Kind.VOICE_LEADING,
        page=19,
        quote="# 3 semitones",
        assertion="the distance from C major to the F major inversion is 3 semitones",
        verifier="perl_stdout",
        params={"code": P18_VOICE_LEADING, "extract": r"inversion: (\d+)"},
        expected="3",
    ),
    Claim(
        id="prose.voice-leading-smoother",
        kind=Kind.VOICE_LEADING,
        page=18,
        quote="keeping C4 (60) stationary in the bass voice creates a smooth, musical transition",
        assertion="the inversion moves the voices less than root position does",
        verifier="voice_leading_pair",
        params={"a": C_MAJOR_TRIAD, "root_position": F_MAJOR_ROOT, "inversion": F_MAJOR_INVERSION},
        expected={"root_position": 21, "inversion": 3, "inversion_is_closer": True},
    ),

    # ------------------------------------------------------------------
    # Register ranges. These are stated in scientific pitch notation, so the
    # boundary is computable and the claim can be wrong at the boundary.
    # ------------------------------------------------------------------
    Claim(
        id="range.bass-low",
        kind=Kind.PITCH,
        page=14,
        quote="between MIDI pitches 28 and 55",
        assertion="E1 is MIDI 28",
        verifier="pitch_midi",
        params={"name": "E1"},
        expected=28,
    ),
    Claim(
        id="range.bass-high",
        kind=Kind.PITCH,
        page=14,
        quote="the standard bass guitar tuning from E1 to G3",
        assertion="G3 is MIDI 55",
        verifier="pitch_midi",
        params={"name": "G3"},
        expected=55,
    ),
    Claim(
        id="range.melody-span",
        kind=Kind.PITCH,
        page=14,
        quote="spanning MIDI pitches 60 to 84",
        assertion="Octaves 4 and 5 span MIDI pitches 60 to 84",
        verifier="octave_span",
        params={"first_octave": 4, "last_octave": 5},
        expected=[60, 84],
        note=(
            "84 is C6, the first note of the octave above, so the range as written reaches "
            "one note past the two octaves it names; those two octaves alone end at 83, which "
            "is B5. The phrase can also be read as running to the boundary note that opens "
            "the next octave, which is where 84 comes from. Whether the range is meant to "
            "stop at B5 or to include the C above it is the author's to settle, and it is a "
            "question about the prose rather than about the code."
        ),
    ),

    # ------------------------------------------------------------------
    # Findings that are not computations. A citation of a fixed table this
    # package does not carry, and a question only the author can answer.
    # ------------------------------------------------------------------
    Claim(
        id="spec.control-change-numbers",
        kind=Kind.CONSTANT,
        page=27,
        quote="CC7 Volume, CC10 Pan, CC11 Expression, CC64 Sustain",
        assertion="these are the control change numbers for volume, pan, expression and sustain",
        verifier="spec_reference",
        params={"table": "the MIDI 1.0 specification"},
        expected=None,
    ),
    Claim(
        id="env.example-perl",
        kind=Kind.CODE,
        page=4,
        quote="a version identifier with a modern Perl, like use v5.40",
        assertion="no example in the book needs a perl newer than the one this machine has",
        verifier="corpus_runs",
        params={"minimum": "5.40"},
        expected=None,
        category="fact",
        note=(
            "The preamble gives 'use v5.40' as an example of a version identifier, so the "
            "sentence describes how the book's examples are written rather than setting a "
            "floor under them. What a reader actually needs is settled by running them: every "
            "snippet in the book runs on perl 5.34.1, which is older than the version named, "
            "so nothing here needs the newer one. The snippets that fail on 5.34.1 fail on "
            "5.44.0 as well, so those failures are defects in the examples rather than version "
            "requirements, and each has its own record."
        ),
    ),
    Claim(
        id="glossary.channel-frame",
        kind=Kind.CONSTANT,
        page=27,
        quote="Channel 10 percussion sounds",
        assertion=(
            "the glossary names the percussion channel in the one-based numbering the "
            "specification uses, while every code comment in the book names it zero-based"
        ),
        verifier="ask",
        params={},
        expected=None,
        category="consistency",
        note=(
            "Page 15 is the only place that gives both forms, so the book is not wrong. A "
            "reader who takes the glossary entry to an API that counts from zero will be "
            "one channel off."
        ),
    ),
)