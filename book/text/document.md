Table of Contents

Complete Chapter List

Front Matter

●  Preamble: Making Music with Perl (15:28)

1.  Connecting Musical Creativity and Code
2.  Perl Practices
3.  File-based Composition
4.  Real-Time MIDI Performance
5.  Book Structure Overview

Part 1: Core Mechanics (The tools)

●  Chapter 1: Sound, Pitch, and Timing (15:28)
1.  The Physics and Data of Sound
2.  Mapping Musical Ideas to Numbers
3.  Properties of a Musical Note
4.  Number Systems for Pitch and Frequency
5.  Intervals, Scales, and Keys
6.  Rhythm and Timing Subdivisions

●  Chapter 2: Writing, Debugging, and Testing MIDI Code (16:00)

1.  Managing Complexity in Music Software
2.  Code Architecture and Program Lifecycle
3.  Visual Debugging and Inspection Tools
4.  Testing Things

●  Chapter 3: Deep Dive into MIDI Protocol and Control (16:09)

1.  Understanding the MIDI Protocol
2.  MIDI Messages
3.  MIDI File Structure
4.  Delta Times
5.  Rendering MIDI to Audio
6.  Meta Events and SysEx

Part 2: Single-Voice Generators (Building lines)

●  Chapter 4: Melodies and Basslines (16:25)

1.  Defining Melodies and Basslines
2.  Generating Pitches
3.  Generating Melodies
4.  Register Range Constraints
5.  Bassline Note Durations
6.  Generating Basslines

●  Chapter 5: Rhythm and Percussion (10:04)

1.  Rhythm, Groove, Feel, and Timing
2.  Backbeat Pattern

3.  Common Grooves
4.  Micro-Timing: Rushing, Lagging, and Swing
5.  Counting Beats

Part 3: Multi-Voice Composition (Putting it together)

●  Chapter 6: Harmony and Voice Leading (10:22)

1.  Harmonic Architecture
2.  Chord Construction
3.  Voice Leading

●  Chapter 7: Expressiveness and Humanization (11:09)
1.  Making MIDI Sound Human and Dynamic
2.  Velocity Contouring and Articulation
3.  Continuous Controller Envelopes
4.  Pitch Bend and Vibrato

●  Chapter 8: Song Structure and Arrangement

1.  Structuring Song Sections
2.  Forms
3.  Transitions, Modulation, and Segues
4.  Synchronization

Part 4: Advanced Variation & Real-Time MIDI (Advanced)**

●  Chapter 9: Algorithmic Variation and Transformations

1.  Defining Musical Creativity in Code
2.  Three Atomic Actions of Music Code
3.  Variation Concept and Technique Pairs
4.  Operationalizing Variations: Inversion, Augmentation, Diminution, and Density
5.  Genre-Framed Variation and Template Logic

●  Chapter 10: Mathematical Rhythms and Combinatorics

1.  Combinatorial Rhythms: Partitions and Necklaces
2.  Euclidean Rhythms

●  Chapter 11: Turning Data into Sound

1.  Translating Data into Music
2.  Turning Chaotic Attractors into Sound

●  Chapter 12: Real-Time Performance and Asynchronous Clocking

1.  Real-Time Event Scheduling & Drum Circles
2.  Decoupled Daemon and Worker Architecture
3.  High-Precision UDP Master Clock (clock-daemon.pl) & Worker Process

Back Matter

●  Appendix A: Glossary of Terms

1.  Pitch, Note, and Frequency Terms
2.  Scales, Modes, and Tonal Systems
3.  Chords, Harmony, and Voice Leading
4.  Rhythm, Meter, and Timing
5.  Dynamics, Articulation, and Expression
6.  Melody, Lines, Form, and Variation
7.  MIDI Systems, and Software Terms

Preamble: Making Music with Perl

1. Connecting Musical Creativity and Code

While books exist on music theory and creativity, and books exist on musical computer programming, few
resources directly address creativity itself in code. Music programming tutorials often stop at basic MIDI output
or standard data structures, without showing how to compose with complex variation, structural evolution, and
artistic intent.

This book connects both sides. It shows you how to use the Perl programming language to compose,
experiment with, and perform original music. It is written for programmers who want to delve into music or
musicians who want to jump into programming.

A central rule of musical programming is that thoughtful, intricate, or elaborate logic creates more engaging
music. Simple programs can sound dull or repetitive. Programs with layered rules, creative variation, and smart
constraints generate music that has the potential to excite the listener.

2. Perl Practices

Instead of typing low-level, raw MIDI events or relying on black-box "AI slop", we will use our critical thinking
and an "Audio Legos" approach, snapping together code to build original compositions based on musical
patterns or theories. To accomplish this efficiently, the examples throughout this book rely on high-level
modules (such as Music::Scales and Music::Duration::Partition) to manage details, with modern
Perl syntax (such as try/catch, signatures, "post-deref," etc.) for clean and expressive programming.

Going forward, all code examples will assume either the standard Perl program preamble syntax of the env
'shebang' followed by strict, warnings, and feature imports or a version identifier with a modern Perl,
like use v5.40.

3. File-based Composition

Writing MIDI files to disk relies on a three-step formula: Set Up, Sync, and Write:

1.  Set Up: Initialize program variables, set tempo in beats per minute, define scales, assign synthesizer

patches, and allocate MIDI channels.

2.  Sync: Combine multiple musical parts such as basslines, treble melodies, chord progressions, and

drum patterns into aligned score blocks.

3.  Write: Output the synchronized score to a standard MIDI file, ready for playback, further processing, or

DAW import.

4. Real-Time MIDI Performance

While file-based programs compile and write complete MIDI scores ahead of playback, real-time MIDI
performance generates and streams control messages dynamically using event loops, asynchronous timers,
and live device connections [1, 137].

Instead of saving audio events to a static file on disk, real-time systems output live MIDI messages (such as
note_on, note_off, control_change, timing clocks, etc.) directly to software synthesizers or hardware
instruments [1, 137, 144]. Rather than pausing execution with blocking delays like sleep(), real-time MIDI
relies on non-blocking asynchronous event loops and high-precision periodic timers to schedule events
dynamically, enabling interactive, generative, and live algorithmic music creation [1, 137].

5. Book Structure Overview

Musical Creativity with Perl is a guide to making music with computer code. This book connects traditional
music theory, digital sound standards like MIDI, and Perl programming. It shows you how to build everything
from single note phrases to full algorithmic pieces.

The book is organized into a progressive learning path, moving from basic concepts to advanced real-time
systems:

●  Part 1: Core Mechanics (The tools): Basic acoustics, MIDI protocol fundamentals, environment setup,

execution lifecycle, testing, and debugging.

●  Part 2: Single-Voice Generators (Building lines): Creating individual single note lines for melodies,

basslines, and rhythms.

●  Part 3: Multi-Voice Composition (Putting it together): Combining multiple tracks into dynamic, full
arrangements with rhythmic grooves, harmony, voice leading, humanization, and song structure.

●  Part 4: Advanced Variation & Real-Time MIDI (Advanced): High-level variation algorithms,

mathematical rhythms, turning data into sound, and asynchronous real-time control.

Chapter 1: Sound, Pitch, and Timing

1. The Physics and Data of Sound

To write creative music code, you start by turning raw sound into data structures. Every sound you hear has
physical properties like frequency, amplitude, and time span. In music software, we translate these properties
into pitch numbers, velocity values, and tick durations.

2. Mapping Musical Ideas to Numbers

To make music with code, we map musical concepts directly onto numerical data structures:

●  12 Pitch Classes : Western music splits an octave into 12 semitones: C, C#, D, D#, E, F, F#, G, G#, A,

A#, B. In Perl, we map these notes to integers 0 through 11.

●  MIDI Pitch Numbers : Middle C is MIDI pitch number 60. Each semitone higher adds 1. Each semitone

lower subtracts 1.

●  Chords : A C Major triad consists of pitches 60 (C4), 64 (E4), and 67 (G4).

3. Properties of a Musical Note

In code, a musical note can be described as a multi-dimensional vector of numeric things like pitch (high or
low), duration (long or short), and velocity (loud or soft):

●  Pitch : How high or low the note sounds, represented by MIDI note numbers (0 to 127), pitch names

like C4, or frequencies like 440 Hz.

●  Duration : How long the note sounds in beats, MIDI clock ticks, named durations like quarter notes or

eighth notes, or milliseconds, etc.

●  Velocity : How hard or loud the note is struck, measured on a MIDI scale from 0 to 127 or the kinetic

energy in Joules.

Of course, there are more numerical dimensions that could be included and used - MIDI channel, program or
control change settings, etc.

4. Number Systems for Pitch and Frequency

Western music divides an octave into 12 semitones:
Note Name,Pitch Class,MIDI Number,Frequency (Hz)
C,0,60,261.63
C# / Db,1,61,277.18
D,2,62,293.66
D# / Eb,3,63,311.13
E,4,64,329.63
F,5,65,349.23
F# / Gb,6,66,369.99
G,7,67,392.00
G# / Ab,8,68,415.30
A,9,69,440.00
A# / Bb,10,70,466.16
B,11,71,493.88
# generate the section table
use Music::Note::Frequency;
use Music::Scales qw(get_scale_notes);

my @pitches = get_scale_notes('C', 'chromatic');
my $octave  = 4;

printf "| %-9s | %-15s | %-28s | %-14s |\n",
    "Note Name", "Pitch Class", "MIDI Number", "Frequency (Hz)";
print "|---|---|---|---|\n";

for my $i (0 .. 11) {
    my $name  = $pitches[$i];
    my $midi  = 60 + $i;
    my $pitch = Music::Note::Frequency->new($name . $octave);
    printf "| %-9s | %-15d | %-28d | %-14.2f |\n",
        $name, $i, $midi, $pitch->frequency;
}

5. Intervals, Scales, and Keys

An interval is the pitch distance between two pitches measured in semitones:

●  Unison : 0 semitones
●  Minor 3rd : 3 semitones
●  Major 3rd : 4 semitones
●  Perfect 4th : 5 semitones
●  Perfect 5th : 7 semitones
●  Octave : 12 semitones

Scales are collections of pitches defined by interval patterns. A Major scale follows the pattern: Whole, Whole,
Half, Whole, Whole, Whole, Half (2, 2, 1, 2, 2, 2, 1 semitones).
# calculate scale intervals
use Music::Scales qw(get_scale_MIDI);

# get midi pitch numbers for an a minor scale across an octave
my @pitches = get_scale_MIDI('A', 4, 'minor'); # 57, 59, 60, 62, 64, 65, 67, 69

# calculate semitone step intervals between adjacent pitches using map
my @intervals = map { $pitches[$_ + 1] - $pitches[$_] } 0 .. $#pitches - 1;

print "A Minor scale pitches: @pitches\n";
print "A Minor scale step intervals (semitones): @intervals\n"; # 2 1 2 2 1 2 2

6. Rhythm and Timing Subdivisions

MIDI timing measures time in ticks per quarter note (PPQ). MIDI files use 96 PPQ. This means a quarter note
contains 96 ticks, an eighth note contains 48 ticks, and a sixteenth note contains 24 ticks.
Note Duration,Symbol,Quarter notes,Ticks at 96 PPQ,Ticks at 24 PPQ
Whole Note,wn,4,384,96
Half Note,hn,2,192,48
Quarter Note,qn,1,96,24
Eighth Note,en,0.5,48,12
Sixteenth Note,sn,0.25,24,6
# generate the section table
use MIDI::Util qw(midi_dump);

# retrieve built-in note duration ticks instead of hardcoding @durations

my %lengths = midi_dump('length');

my %names = (
    wn => 'Whole Note',
    hn => 'Half Note',
    qn => 'Quarter Note',
    en => 'Eighth Note',
    sn => 'Sixteenth Note',
);

printf "| %-13s | %-6s | %-13s | %-15s | %-15s |\n",
    "Note Duration", "Symbol", "Quarter notes", "Ticks at 96 PPQ", "Ticks at 24
PPQ";
print "|---|---|---|---|---|\n";

for my $symbol (qw(wn hn qn en sn)) {
    my $ticks_96 = $lengths{$symbol};
    my $ticks_24 = int($ticks_96 * 24 / 96);
    my $qn_beats = $ticks_96 / 96;
    printf "| %-13s | %-6s | %-13g | %-15d | %-15d |\n",
        $names{$symbol}, $symbol, $qn_beats, $ticks_96, $ticks_24;
}

Chapter 2: Writing, Debugging, and Testing MIDI Code

1. Managing Complexity in Music Software

Writing music software requires managing multi-dimensional state. Your programs must keep track of pitch
choices, duration ticks, and active synth channels all at the same time.
Of course, organizing code into subroutines makes it easier to manage, test, and refine (musical) ideas. Also,
using descriptive variable and subroutine names, such as $beats, bass(), or section_A(), saves you time and
brain cells when revisiting and trying to understand your code, and your future self will thank you.

2. Code Architecture and Program Lifecycle

Building on the conceptual Set Up, Sync, and Write model introduced earlier, the program lifecycle defines how
your code prepares, generates, and outputs sound. A music program moves sequentially through distinct
phases: setting up the environment and variable scoping, executing loops and variation subroutines to build-up
state in memory (often with a musical score object), and handling file I/O to write out MIDI files.
# 3-stage execution formula
use MIDI::Util qw(setup_score set_chan_patch);

# 1. set up
my $score = setup_score(bpm => 120);

# 2. sync
$score->synch(
    sub {
        my ($score) = @_;
        set_chan_patch($score, 0, 35); # bass patch on channel 0
        $score->n('qn', $_) for qw(C3 F3 G3 C4);
    },
    sub {
        my ($score) = @_;
        set_chan_patch($score, 1, 0); # piano patch on channel 1
        for (qw(C4 D4 E4 F4)) {
            $score->n('en', $_);
            $score->r('en');
        }
    },
);

# 3. write
$score->write_score('setup_sync_write_example.mid');

3. Visual Debugging and Inspection Tools

When a program produces unexpected results, inspect your score structures using Data::Dumper (or my
personal favorite, Data::Dumper::Compact):
# inspect a score
use MIDI::Util qw(setup_score set_time_signature);
use Data::Dumper::Compact qw(ddc);

my $score = setup_score();
set_time_signature($score, '3/4');
$score->n('qn', 'C4');
$score->n('qn', 'E4');
$score->n('qn', 'G4');

print ddc [ $score->Score ];

4. Testing Things

Unit testing ensures your generative subroutines return expected pitch ranges and valid note events before
rendering audio. Using Perl's standard Test::More module, you can test pitch outputs, scale lengths, velocity
ranges, etc. Here is a simplistic example:
# testing chord pitches
use Test::More;
use Music::Scales qw(get_scale_MIDI);

my @pitches = get_scale_MIDI('C', 4, 'major'); # (60, 62, 64, 65, 67, 69, 71)

is_deeply [ @pitches[0,2,4] ], [60, 64, 67], 'Root pitch, major 3rd, perfect
5th';

done_testing();

Chapter 3: Deep Dive into MIDI Protocol and Control

1. Understanding the MIDI Protocol

MIDI (Musical Instrument Digital Interface) is a compact protocol for communicating musical performance data
to and from machines 2, 159. MIDI does not transmit actual audio, rather, it sends lightweight data messages
that tell synthesizers which notes to play, how loud to play them, when to turn them off, and how to apply
various dynamic parameters 2, 98.
MIDI transmits data over 16 independent channels (Channels 0 through 15) 159. Channel 9 (10th channel) is
conventionally reserved for percussion instruments.

2. MIDI Messages

MIDI messages fall into a few primary categories 159:

●  Note On : Triggers a note specifying Note Number (0 to 127) and Velocity (1 to 127) 159.
●  Note Off : Turns off a note specifying Note Number (0 to 127) and Release Velocity 159.
●  Control Change (CC) : Adjusts continuous controllers such as Volume (CC7), Pan (CC10), and

Expression (CC11) 98, 159.

●  Program Change : Switches instrument patches (0 to 127) on a target channel 159.
●  Pitch Bend : Shifts pitch up or down across continuous pitch bend values 159.

3. MIDI File Structure

A MIDI file contains organized chunk blocks 159:

1.

2.

The  Header Chunk (  MThd  )  defines file format properties (such as single-track Format 0 vs multi-
track Format 1) and division timing resolution in Pulses Per Quarter Note (PPQ) 97, 159.
Track Chunks (  MTrk  )  hold time-stamped MIDI events separated by delta times 159.

4. Delta Times

Events inside a MIDI track chunk do not use absolute timestamps like minutes or seconds. Instead, each event
is preceded by a  delta time , which is a short count of clock ticks that must elapse since the previous event
before the current event triggers 159.

5. Rendering MIDI to Audio

The following short program creates a simple MIDI file that can be inspected or used for rendering to audio:
# creating a simple midi file
use MIDI::Util qw(setup_score set_time_signature);

my $score = setup_score();
set_time_signature($score, '4/4');
$score->patch_change(0, 0); # channel 0, piano patch 0
$score->n('wn', 'C4', 100); # duration whole-note, pitch c4, velocity 100
$score->write_score('simple_midi.mid');

You can play the MIDI file directly with the command: timidity simple_midi.mid or fluidsynth -i ~/Music/
FluidR3_GM.sf2 simple_midi.mid. The .sf2 file is a "soundfont" file that is used by both Timidity++ and
FluidSynth to produce actual sound from MIDI instructions.
A common command-line workflow pipes TiMidity++ (rendering the MIDI file with a .sf2 SoundFont) into
FFmpeg (encoding the audio stream to MP3):
timidity -c ~/timidity.cfg simple_midi.mid -Ow -o - | ffmpeg -i - -acodec
libmp3lame -ab 64k simple_midi.mp3

To render directly to an uncompressed WAV file:
timidity -c ~/timidity.cfg simple_midi.mid -Ow -o simple_midi.wav

The argument -c ~/timidity.cfg just says to use your own configuration file, if you have one. This specifies things
like where your soundfont files live.

6. Meta Events and SysEx

In addition to note and control messages, MIDI tracks can contain non-note header and hardware messages
17, 159:

●  Meta Events : Provide track metadata such as track titles, copyright notices, time signatures, and

tempo settings 159.

●  System Exclusive (SysEx) : Raw data blocks sent directly to specific hardware synthesizers 17, 159.

# inspecting meta events
use MIDI;
use Data::Dumper::Compact qw(ddc);

my $opus = MIDI::Opus->new({ from_file => 'simple_midi.mid' });

print 'File timing resolution: ', $opus->ticks, "\n";

for my $track ($opus->tracks) {
    print ddc $_ for $track->events->@*;
}

Fortunately, we will not need to touch these low-level details. They are mentioned here for completeness in
describing the MIDI protocol.

Chapter 4: Melodies and Basslines

1. Defining Melodies and Basslines

A  melody  is a linear sequence of single musical notes perceived as a single memorable entity. It acts as the
primary lead voice, or the "figure," moving over the harmonic background.
A  bassline  is a low-register single-note line that anchors the harmonic foundation and drives the rhythmic
momentum of a piece. While upper melodic lines focus on memorable themes and contours, the bassline
connects rhythm with harmony by supporting the chord progression from below.
Harmony  is the vertical sound relationship formed by simultaneous notes that create chords and depth
alongside a melody, but it will be covered in detail later.

2. Generating Pitches

The Music::Scales module provides a set of pitches, which are then added to the score created with MIDI::Util
(which is just a wrapper for a few MIDI::Simple operations).
# generate a C Major scale MIDI file
use Music::Scales qw(get_scale_MIDI);
use MIDI::Util qw(setup_score);

# get C Major scale MIDI pitches for octave 4
my @pitches = get_scale_MIDI('C', 4, 'major'); # 60, 62, 64, 65, 67, 69, 71

# create a new MIDI score and write it to disk
my $score = setup_score();
$score->n('qn', $_) for @pitches; # add each note as a quarter note
$score->write_score('c_major_scale.mid');

3. Generating Melodies

Scale locking (or "quantization") ensures that every generated pitch belongs to the chosen key, scale, or mode.
The Music::Scales module handles this.
# generate a scale-locked random melody
use Music::Scales qw(get_scale_MIDI);
use MIDI::Util qw(setup_score);

my @pitches = (
    get_scale_MIDI('C', 4, 'minor'),
    get_scale_MIDI('C', 5, 'minor'),
); # 2 minor key octaves

my $score = setup_score();

for (1 .. 32) {
    my $pitch = $pitches[rand @pitches];
    $score->n('en', $pitch);
}

$score->write_score('c_minor_melody.mid');

4. Register Range Constraints

Constraining pitch ranges ensures that generated voices sit comfortably within their intended instrumental
registers.
For melodic lines, lead instruments typically operate in middle-to-high octaves (such as octaves 4 and 5,
spanning MIDI pitches 60 to 84). Restricting melodies to these octaves ensures they cut through the mix
without straying into lower registers or piercing extreme highs.
For generative basslines, respecting low-register instrument boundaries keeps your music clear and grounded.
A bass instrument typically operates between MIDI pitches 28 and 55 (the standard bass guitar tuning from E1
to G3). Restricting pitch choices to low octaves prevents basslines from interfering with melodies and chord
voicings.

5. Bassline Note Durations

Using longer note durations (such as half notes or whole notes) for basslines creates a "solid," smooth
foundation while leaving rhythmic space. Sustained bass notes allow upper parts to sound fuller and remain
musically distinct without cluttering the arrangement. Of course, this is a rule to be broken! Basslines can
certainly have contiguous eighth or sixteenth notes. As with other low-register constraints, bass that plays
longer notes is just a suggestion.

6. Generating Basslines

Using a low and constrained scale ranges with short arpeggio movements creates anchored grooves. Again,
the Music::Scales module provides the pitches.
# generate scale-locked basslines with short arpeggio movements
use Music::Scales qw(get_scale_MIDI);
use MIDI::Util qw(setup_score);

my @pitches = get_scale_MIDI('C', 2, 'pminor'); # C2 pentatonic minor scale

my $score = setup_score();

# short arpeggio movement stepping up and down scale degrees
my @pattern = (0, 1, 2, 3, 4, 3, 2, 1);

for my $i (0 .. 7) {
    my $pitch = $pitches[$pattern[$i % @pattern]];
    $score->n('hn', $pitch);
}

$score->write_score('c_pentatonic_minor_bass.mid');

Chapter 5: Rhythm and Percussion

1. Rhythm, Groove, Feel, and Timing

Rhythm is the fundamental time-based framework of music, structuring sound, silence, and accents. While
basic timing relies on steady subdivisions of the measure (such as quarter notes, eighth notes, or sixteenth
notes),  groove  and  feel  emerge from the subtle interplay of repetition and syncopation.
In MIDI systems, drum and percussion tracks require special handling to separate non-pitched, rhythmic
sounds from melodic instruments. Under the standard General MIDI (GM) protocol,  MIDI channel 10  (zero-
based channel 9) is explicitly reserved for percussion. MIDI note numbers map directly to specific percussion
instruments—such as kick drum (36), snare drum (38/40), and closed hi-hat (42)—rather than musical pitches.

2. Backbeat Pattern

A classic backbeat rhythm alternates kick drum on beats 1 and 3 with snare drum on beats 2 and 4,
accompanied by a steady hi-hat pulse on quarter notes.
# Backbeat pattern
use MIDI::Drummer::Tiny ();

my $d = MIDI::Drummer::Tiny->new(file => 'metronome_backbeat.mid');

# Play closed hi-hat on every quarter note, alternating kick and snare
$d->note(
    $d->quarter,
    $d->closed_hh,
    $_ % 2 ? $d->kick : $d->snare
) for 1 .. $d->beats * $d->bars;

$d->write;

3. Common Grooves

For searching and rendering drum patterns from a predefined database of beats,
MIDI::Drummer::Tiny::Grooves provides methods to select traditional and modern drum grooves by category
and pattern name. This is a limited database, as are all. "Your mileage may vary," as it is said.
use MIDI::Drummer::Tiny::Grooves ();

my $grooves = MIDI::Drummer::Tiny::Grooves->new(
  share_file => '/Users/gene/sandbox/MIDI-Drummer-Tiny/share/drum-pattern-bit-
strings.txt', # author only
);

my $set = $grooves->search({ name => 'rock' });

for my $n (sort keys %$set) {
    my $pattern = $set->{$n};
    print "$pattern->{name}\n";
    $grooves->groove($pattern->{groove}); # naming things is hard!
}

$grooves->drummer->write;

4. Micro-Timing: Rushing, Lagging, and Swing

Human drummers can choose to play perfectly on exact mathematical clock timing boundaries - or not. Adding
subtle timing offsets creates realistic feel:

●  Rushing : Play notes slightly ahead of the beat (-4 to -12 ticks) - i.e. before the beat arrives.
●  Lagging (Behind the Beat) : Play notes slightly behind the beat (+4 to +12 ticks) - after the beat has

passed.

●  Swing : Delay alternate off-beat eighth notes by extending tick durations.

# Applying swing offsets to a closed hihat
use MIDI::Util qw(setup_score TICKS);

my $score = setup_score(channel => 9);

my $base_ticks = TICKS / 2; # 8th note at 96 PPQ
my $swing_amount = 12; # shift 12 ticks

for my $beat (0 .. 7) {
    if ($beat % 2 == 0) {
        # downbeat gets extra duration
        $score->n('d' . $base_ticks + $swing_amount, 42);
    } else {
        # offbeat gets shorter duration
        $score->n('d' . $base_ticks - $swing_amount, 42);
    }
}

$score->write_score('drummer_swing.mid');

Alternatively, the MIDI::Drummer::Tiny metronome*() methods provide a built-in swing parameter to achieve
similar timing:
# 60% swing for 4 bars in 4/4 time
use MIDI::Drummer::Tiny ();

my $d = MIDI::Drummer::Tiny->new(file  => 'drummer_swing.mid');

$d->metronome4($d->bars, $d->closed_hh, $d->eighth, 60);

$d->write;

5. Counting Beats

Keeping track of elapsed beats, ticks, or measures is essential to process musical events in order and maintain
synchronization between rhythmic drum patterns and tonal parts (such as basslines and melodies).
The MIDI::Drummer::Tiny counter attribute tracks elapsed beats as notes are generated, while the MIDI::Util
dura_size function converts the duration names that the MIDI module recognizes, into numeric, rhythmic
duration subdivisions for time calculation and score alignment.
use MIDI::Drummer::Tiny ();
use MIDI::Util qw(dura_size);

my $d = MIDI::Drummer::Tiny->new;

my @durations = ($d->quarter, $d->dotted_eighth, $d->eighth, $d->sixteenth);

for my $i (1 .. $d->bars * $d->beats) {
    my $dura = $durations[rand @durations];
    my $size = dura_size($dura);
    print "$i. Duration: $dura, Size: $size\n";
    $d->counter($d->counter + $size);
}

print "Total duration: ", $d->counter, "\n";

Chapter 6: Harmony and Voice Leading

1. Harmonic Architecture

Harmony adds depth and structure to your musical arrangements. Building harmonic progressions requires
generating chord progressions and managing smooth transitions and voice leading.
At its core,  harmony  is the vertical organization of sound created when two or more distinct pitches sound
simultaneously, producing chords that establish tonal context, tension, and resolution.  Voice leading  is the
horizontal management of individual pitch lines (or "voices") as they transition from one chord to the next,
seeking to minimize wide pitch leaps and produce smooth, natural motion across a musical progression.

2. Chord Construction

Chords are built by stacking intervals above a root note. A traditional triad has three notes and generally these
are the Root, Third, and Fifth degrees of the scale. But anything goes! Tone clusters and open voicings are
valid, too:
# Generate all possible triad combinations
use Algorithm::Combinatorics qw(combinations);
use Music::Scales qw(get_scale_notes);

# Get note names for C major scale
my @pitches = get_scale_notes('C', 'major'); # C, D, E, F, G, A, B

# Generate all 3-note triad combinations from the scale
my $iter = combinations(\@pitches, 3);

while (my $triad = $iter->next) {
    print "Triad combination: @$triad\n";
}

3. Voice Leading

Voice leading minimizes pitch jumps between consecutive chords. When moving from C Major (60, 64, 67) to F
Major (60, 65, 69), keeping C4 (60) stationary in the bass voice creates a smooth, musical transition.
# Voice leading distance calculation
sub voice_leading_distance {
    my ($chord_a, $chord_b) = @_;
    my $total_distance = 0;
    for my $i (0..$#$chord_a) {
        $total_distance += abs($chord_a->[$i] - $chord_b->[$i]);
    }
    return $total_distance;
}

my $c_maj      = [60, 64, 67]; # C E G
my $f_maj_root = [53, 57, 60]; # F A C
my $f_maj_inv  = [60, 65, 69]; # C F A

print "Distance to root position: ", voice_leading_distance($c_maj,
$f_maj_root), "\n"; # 15 semitones
print "Distance to inversion: ", voice_leading_distance($c_maj, $f_maj_inv),
"\n";     # 3 semitones

Chapter 7: Expressiveness and Humanization

1. Making MIDI Sound Human and Dynamic

Static MIDI notes played at a fixed velocity sound robotic and mechanical. Expressive music uses changes in
dynamics such as volume and articulation to create natural movement and feeling.
In code, you automate these nuances by generating continuous controller curves and varying note velocities
over time.

2. Velocity Contouring and Articulation

Velocity controls note volume and timbre (0 to 127). Articulation controls how much of a note's duration is
actually sounded versus rested:

●  Staccato : Gate ratio of 0.5 (note plays for half its duration, rests for half).
●  Normal (Portato) : Gate ratio of 0.8.
●  Legato : Gate ratio of 1.0 (note plays smoothly into the next event).

# Articulation gates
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

3. Continuous Controller Envelopes

Use Control Change events to shape expression:

●  CC7 (Volume) : Sets main channel volume.
●  CC10 (Pan) : Moves sound across the stereo field (0 = Left, 64 = Center, 127 = Right).
●  CC11 (Expression) : Provides fine volume control for crescendos and swells.

# Panning automations with CC10
use MIDI::Util qw(setup_score);

my $score = setup_score();

# Pan back and forth across 8 beats
for my $step (0..7) {
    my $pan = int(64 + 50 * sin($step * 0.785));
    $score->control_change(10, $pan);
    $score->n('en', 'G4');
}

4. Pitch Bend and Vibrato

Automated pitch bend introduces continuous pitch fluctuations over time, making sustained notes sound warm
and expressive rather than static and unchanging.
By oscillating pitch bend values slightly above and below the center at 0 (for instance, using a sine wave
function), you can create natural vibrato on sustained notes:
# Vibrato using automated pitch bend
use MIDI::Util qw(setup_score);

my $score = setup_score();

# Generate vibrato oscillations on a sustained note
for my $step (0 .. 15) {
    my $bend = int(300 * sin($step * 0.785));
    $score->pitch_wheel_change($bend);
    $score->n('st', 'C5');
}

$score->write_score('vibrato.mid');

Chapter 8: Song Structure and Arrangement

1. Structuring Song Sections

Creating short note loops is easy, but assembling them into a complete song requires section planning 72, 162.
Full arrangements alternate between contrasting variations across formal units like Intro, Verse, Chorus,
Bridge, and Outro 162.

2. Forms

Song arrangements combine repeating and contrasting sections 162:

●  Binary Form (  $A/B$  ) : Alternates between a primary theme ( $A$ ) and a secondary theme ( $B$ )

162.

●  Ternary Form (  $A/B/A$  ) : Introduces Theme  $A$ , moves to contrasting Theme  $B$ , and returns

to Theme  $A$  162.

Of course any arrangement of sections works, too - "ABBA," "AABC," etc. Do what feels right!
# Song structure and arrangement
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

3. Transitions, Modulation, and Segues

A smooth segue between song sections relies on harmonic modulation and both tonal and rhythmic
"turnarounds" rather than abrupt structural jumps 29, 86, 162. Drum breaks also work for section transitions.
Here are some suggestions for achieving this:

●  Parameter Contrast : Transitions stand out by contrasting note density (sparse to dense), dynamics
(soft to loud via crescendo/decrescendo), articulation (staccato to legato), and octave register 86, 92.

●  Harmonic Modulation : Shifting keys between sections (such as modulating from C Major to F Major
or A Minor) uses transposition logic or common-tone anchoring to seamlessly bridge key changes 29,
162.

●  Rhythmic Segues & Drum Fills : Toggling between groove parts (e.g., Part A and Part B) every four
measures is smoothed by inserting a segue drum fill, such as descending tom-kit fills or cymbal
substitutions at measure boundaries 110, 144, 145.

●  Automation Control : Automated parameter ramps, like controller sweeps, make great transitions

between code sections, too 162.

4. Synchronization

To play multiple tonal and rhythmic voices simultaneously, MIDI::Util provides the $score->synch(...) method
10. synch accepts subroutine references representing individual parts (such as bass, melody, and drums) and
aligns their MIDI events in parallel along the score's timeline 10, 12:
# Synchronizing simultaneous tonal and rhythmic parts
use MIDI::Util qw(setup_score set_chan_patch);

my $score = setup_score(bpm => 120);

# Sync tonal and rhythmic parts to play simultaneously
$score->synch(
    sub { bass($score) },
    sub { melody($score) },
    sub { drums($score) },
);

$score->write_score('synced_arrangement.mid');

sub bass {
    my $s = shift;
    set_chan_patch($s, 0, 35); # Channel 0, Picked Bass
    for my $note (qw(C3 F3 G3 C3)) {
        $s->n('qn', $note, 'v127');
    }
}

sub melody {
    my $s = shift;
    set_chan_patch($s, 1, 0);  # Channel 1, Acoustic Grand Piano
    for my $note (qw(C4 E4 G4 C5)) {
        $s->n('en', $note, 'v110');
        $s->r('en');
    }
}

sub drums {
    my $s = shift;
    set_chan_patch($s, 9, 0);  # Channel 9, Percussion
    for (1 .. 4) {
        $s->n('en', 36);        # Kick Drum
        $s->n('en', 42);        # Closed Hi-Hat
    }

}

When structuring whole arrangements, multi-part sections can be encapsulated inside subroutines and
chained sequentially, ensuring that tonal and rhythmic layers remain tightly synchronized throughout each
section:
# Synchronizing multi-part sections across a song arrangement
sub section_a {
    my $s = shift;
    $s->synch(
        sub { bass_a($s) },
        sub { drums_a($s) },
    );
}

sub section_b {
    my $s = shift;
    $s->synch(
        sub { bass_b($s) },
        sub { drums_b($s) },
    );
}

# Assemble arrangement sequentially
section_a($score);
section_b($score);
section_a($score);

Appendix A: Glossary of Terms

1. Pitch, Note, and Frequency Terms

●  Note : A fundamental unit of musical sound consisting of a specific pitch (frequency) and a duration

(length of time).

●  Pitch : The perceived highness or lowness of a musical sound, governed by its acoustic frequency.
●  Pitch Class : Integers 0 through 11 representing chromatic pitch classes (C=0, C#/Db=1, ... B=11)

regardless of octave assignment.

●  MIDI Note Number : Integer values from 0 to 127 representing chromatic pitches across octaves,

where Middle C (C4) is pitch number 60.

●  Frequency (Hz) : Sound wave cycles per second measured in Hertz (e.g., concert pitch A4 = 440 Hz).
●  Semitone (Half Step) : The smallest musical interval commonly used in Western music, equal to a

distance of 1 pitch class.

●  Whole Step : A musical interval equal to two semitones (e.g., C to D).
●
Interval : The distance in pitch between two notes, measured in semitones or scale steps.
●  Tonic : The fundamental pitch or key center upon which a scale, key, or chord hierarchy is built.
●  Octave : The musical interval between one note frequency and another at twice or half its value

(spanning 12 semitones).

2. Scales, Modes, and Tonal Systems

●  Scale : An ordered set of musical pitches within an octave that defines the allowable note pool for a key

or composition.

●  Mode : A scale variant (e.g., Ionian, Dorian, Phrygian, Lydian, Mixolydian, Aeolian, Locrian) derived by

starting on different degrees of a parent scale.

●  Chromatic Scale : A 12-note scale containing every semitone within an octave.
●  Diatonic Scale : A seven-note scale constructed from a sequence of five whole steps and two half

steps (such as the Major or Natural Minor scale).

●  Pentatonic Scale : A five-note scale (omitting semitones) frequently used in melodic generation and

basslines to prevent harsh harmonic clashes.

●  Scale-Locking : The algorithmic technique of constraining generated pitch values strictly to notes

belonging to a designated scale.

3. Chords, Harmony, and Voice Leading

●  Chord : A combination of three or more distinct musical notes played simultaneously to form a single

vertical harmonic unit.

●  Harmony : The vertical sound relationship formed by simultaneous notes, creating chords, tension, and

resolution underneath or alongside a melody.

●  Triad : A fundamental three-note chord consisting of a Root, Third, and Fifth (e.g., Major, Minor,

Diminished, Augmented).

●  Tone Cluster : A chord composed of adjacent musical notes (typically semitones or whole steps)

sounded simultaneously, producing a dense, dissonant harmonic texture.

●  Open Voicing : A chord arrangement where individual notes are spread out across wider intervals or

octaves, creating a spacious, resonant harmonic sound.

●  Chord Progression : A sequential movement of chords over time that establishes the harmonic

foundation and tonal arc of a piece.

●  Arpeggio : Playing the individual notes of a chord sequentially in a rising, falling, or pattern order rather

than simultaneously.

●  Voice Leading : The principle of smoothly connecting individual musical voices across chord transitions

●

by minimizing step intervals and avoiding parallel motion.
Inversion (Harmonic) : Rearranging the vertical order of notes in a chord so that a note other than the
root (such as the third or fifth) occupies the lowest voice.

●  Cadence : A sequence of two or more chords that concludes a musical phrase or section, providing a

sense of temporary rest or final resolution.

●  Tritone : A 6-semitone interval (augmented 4th / diminished 5th) dividing the octave in half, historically

characterized by its strong harmonic dissonance and instability.

●  Consonance and Dissonance : Consonance describes stable, harmonious intervals; dissonance

describes unstable intervals creating tension that seeks resolution.

●  Vertical Arrangement : Structuring simultaneous notes, chord voicings, and multi-track parts across

pitch registers at a single point in time.

●  Neo-Riemannian Transformations : Mathematical operations (such as Parallel, Relative, and

Leading-Tone exchange) that transform triads into adjacent chords by shifting individual notes while
preserving pitch class overlaps.

4. Rhythm, Meter, and Timing

●  Rhythm : The organization of musical sound and silence in time through varying note durations and

stress patterns.

●  Beat : The basic, steady pulse underlying a piece of music.
●  Measure (Bar) : A recurring segment of musical time defined by a specific number of beats according

to the time signature.

●  Meter / Time Signature : The formal organization of beats into regular measure units (e.g., 4/4, 3/4,

5/4, 7/8).

●  Tempo (BPM) : The speed of the musical pulse measured in Beats Per Minute.
●  PPQ / PPQN (Pulses/Ticks Per Quarter Note) : The timing resolution of a MIDI file or clock generator

(e.g., 24, 96, 480 PPQ).

●  Rest : A silent interval in a musical score matching a specific rhythmic duration (e.g., quarter rest, half

rest).

●  Subdivision : Dividing a beat into equal fractional parts (e.g., eighth notes, sixteenth notes, triplets).
●  Quantization : The process of aligning musical values to discrete steps. This comes in two flavors:

tonal quantization (scale-locking pitches to a key) and rhythmic quantization (snapping note onset
timing to a grid subdivision).

●  Syncopation : Deliberately shifting rhythmic accents onto weak beats or off-beats to create rhythmic

interest and drive.

●  Swing : Systematically delaying alternate off-beat notes to introduce a relaxed, humanized bounce to a

rhythm.

●  Euclidean Rhythm : An algorithmic method of distributing  $E$  pulses across  $N$  total steps as

evenly as possible using Euclid's algorithm.

●  Polyrhythm : The simultaneous layering of two or more independent, conflicting rhythmic meters (e.g.,

3 beats against 4 beats).

●  Rhythmic Partitioning : Decomposing a total measure length (such as 4 beats) into a set of additive

duration combinations.

●  Motif (Rhythmic / Melodic) : A short, distinctive musical phrase or rhythmic unit reused and

transformed as a core compositional building block.

5. Dynamics, Articulation, and Expression

●  Velocity : A MIDI parameter (0–127) specifying the strike intensity, volume, and attack characteristics

of a note trigger.

●  Articulation : The manner in which individual notes are performed, shaped, and separated.

●  Staccato : An articulation style where notes are played short, crisp, and detached.
●  Legato : An articulation style where notes are played smoothly and continuously without gaps.
●  Control Change (CC) : Continuous MIDI parameter control messages (e.g., CC7 Volume, CC10 Pan,

CC11 Expression, CC64 Sustain) used to shape expression over time.

●  Ornamentation : Decorative melodic embellishments added to primary notes (such as trills, turns, and

grace notes).

6. Melody, Lines, Form, and Variation

●  Melody : A linear sequence of single musical notes perceived as a single memorable entity (the "figure"

moving over the harmonic "ground").

●  Bassline : A low-register single-note line that anchors the harmonic foundation and drives the rhythmic

momentum of a piece.

●  Counterpoint : The compositional art of combining two or more independent melodic lines that sound

harmonious together.

●  Musical Form : The overarching structural plan or architecture of a piece of music (e.g., Intro, Verse,

Chorus, Bridge, Outro).

●  Binary Form (  $A/B$  ) : A two-part compositional structure consisting of two contrasting sections

( $A$  and  $B$ ).

●  Ternary Form (  $A/B/A$  ) : A three-part compositional structure featuring a primary section ( $A$ ), a

contrasting section ( $B$ ), and a return to the primary section ( $A$ ).

●  Segue : A smooth, uninterrupted transition connecting two musical sections, parts, or movements

without silence or break.

●  Transposition : Shifting a pitch set, chord progression, or melody up or down by a constant musical

●

interval.
Inversion (Melodic) : Flipping a melodic line upside down by reversing the direction of every interval
while maintaining interval distance.

●  Retrograde : Reversing the chronological order of a melodic sequence so it plays backward from end

to start.

●  Augmentation and Diminution : Augmentation lengthens rhythmic durations (stretching a motif);

diminution shortens rhythmic durations (compressing a motif).

7. MIDI Systems, and Software Terms

●  MIDI (Musical Instrument Digital Interface) : A standardized technical protocol and file format for
encoding and transmitting digital performance data (note-on/off, velocity, pitch bend, clock, CCs)
between electronic instruments and computers.

●  DAW (Digital Audio Workstation) : A software application (such as Logic Pro, Ableton, Reaper, or
GarageBand) used for recording, editing, sequencing, mixing, and arranging digital audio and MIDI
tracks.

●  SoundFont (.sf2) : A file format containing digitized audio samples mapped to MIDI patch numbers for

playback via software synthesizers (e.g., FluidR3_GM).

●  TiMidity++ : An open-source MIDI synthesizer and renderer that converts MIDI files into PCM audio

data (such as WAV or MP3) using SoundFonts.

●  FluidSynth : A real-time software synthesizer based on SoundFont 2 specifications used to render and

play MIDI files with high-quality audio.

●  Synthesizer / Patch : A hardware device or software plugin that generates audio signals; a Patch is a

specific saved instrument sound or preset within a synth.

●  General MIDI (GM) : A standardized specification establishing a consistent mapping of 128 instrument

patch names and Channel 10 percussion sounds across devices.

●  Turning Data into Sound : Programmatically mapping non-musical datasets (such as chaos

equations, prime numbers, or astrophysics data) to musical parameters like pitch, velocity, and
duration.

●  Lorenz Attractor : A set of non-linear differential equations exhibiting chaotic flow, used in algorithmic

composition to map 3D spatial trajectories to musical notes.

●  Event Loop & Async Clocking : A non-blocking, event-driven timing framework (e.g., IO::Async::Loop,
IO::Async::Timer::Periodic) that maintains precise real-world timing for live MIDI clocking without drift or
blocking delays.

●  Master Clock Daemon : A background service that acts as a central timekeeper, broadcasting MIDI

clock synchronization ticks over network protocols.

●  UDP (User Datagram Protocol) : A lightweight, connectionless network protocol used to broadcast

real-time timing and control messages between decoupled software components with minimal latency.

