# Verification report

Source: `/Users/chriscoon/Library/Mobile Documents/com~apple~CloudDocs/01 Musical Creativity with Perl.pdf`
sha256: `e9847d2754f41650bf5ec595432b70da4f4a273b500346df0faa5b0fc1e95321`
Pages: 28

53 claims were checked: 43 hold, 8 are contradicted by computation, and 2 could not be settled here.

A claim that holds produces no change record and no entry below. The two sections that follow are the findings, and every one of them becomes a record in `findings.json` — the contradicted ones as replacements or queries, the unsettled ones as queries, none of them dropped.

## Contradicted by computation

### code.length-table — page 8

The code that builds the duration table prints the table page 7 states — the book says ['384,192,96,48,24'], the code prints ',,,,'

The book's words: `my %lengths = midi_dump('length');`

Evidence (perl 5.34.1, modules from /Users/chriscoon/.hermes/profiles/book-editor/perl5/lib/perl5): ran 28 lines; exit 0; stdout -> ['| Note Duration | Symbol | Quarter notes | Ticks at 96 PPQ | Ticks at 24 PPQ |', '|---|---|---|---|---|', '| Whole Note    | wn     | 0             | 0               | 0               |', '| Half Note     | hn     | 0             | 0               | 0               |', '| Quarter Note  | qn     | 0             | 0               | 0               |', '| Eighth Note   | en     | 0             | 0               | 0               |', '| Sixteenth Note | sn     | 0             | 0               | 0               |', 'ticks at 96 PPQ: ,,,,']; compared the group matched by '^ticks at 96 PPQ: (.+)$' -> ',,,,'

Note: The code prints a table of zeros where the page-7 table it exists to build says a whole note is 4 quarter notes and 384 ticks. Two faults, and correcting either one alone is not enough. midi_dump('length') returns a hash reference, so assigning it to a hash builds a one-key hash and every lookup comes back undef. And the key is the wrong one: MIDI::Util keeps 'length' and 'ticks' side by side, 'length' counting quarter notes and 'ticks' holding the same values already multiplied by 96, which is the column this table is headed with. The line directly above the call asks for the second of those in as many words, so the page disagrees with itself here. Reading the reference and asking for ticks together, with my $lengths = midi_dump('ticks'); and my $ticks_96 = $lengths->{$symbol};, reproduces the page-7 table row for row: wn 4 384 96, hn 2 192 48, qn 1 96 24, en 0.5 48 12, sn 0.25 24 6.

### code.a-minor-pitches — page 7

get_scale_MIDI('A', 4, 'minor') returns 57, 59, 60, 62, 64, 65, 67, 69 — the book says ['57 59 60 62 64 65 67 69'], the code prints '69 71 72 74 76 77 79'

The book's words: `# 57, 59, 60, 62, 64, 65, 67, 69`

Evidence (perl 5.34.1, modules from /Users/chriscoon/.hermes/profiles/book-editor/perl5/lib/perl5): ran 16 lines; exit 0; stdout -> ['A Minor scale pitches: 69 71 72 74 76 77 79', 'A Minor scale step intervals (semitones): 2 1 2 2 1 2', 'A Minor scale pitches one octave down: 57 59 60 62 64 65 67']; compared the group matched by '^A Minor scale pitches: (.+)$' -> '69 71 72 74 76 77 79'

Note: I ran the code twice, in two separate setups, and it printed 69 71 72 74 76 77 79 both times. The comment's eight values are the octave-3 scale, 57 59 60 62 64 65 67, with the octave-4 tonic 69 appended, which the library never returns as one scale. The comment on that line and the call on that line cannot both be right as written: either the comments belong to an octave-3 call, or the call asks for the wrong octave. Which of the two to change is the author's to settle, so this is a query rather than a replacement.

### code.a-minor-intervals — page 7

The code prints the step intervals its comment shows — the book says ['2 1 2 2 1 2 2'], the code prints '2 1 2 2 1 2'

The book's words: `# 2 1 2 2 1 2 2`

Evidence (perl 5.34.1, modules from /Users/chriscoon/.hermes/profiles/book-editor/perl5/lib/perl5): ran 16 lines; exit 0; stdout -> ['A Minor scale pitches: 69 71 72 74 76 77 79', 'A Minor scale step intervals (semitones): 2 1 2 2 1 2', 'A Minor scale pitches one octave down: 57 59 60 62 64 65 67']; compared the group matched by '^A Minor scale step intervals \\(semitones\\): (.+)$' -> '2 1 2 2 1 2'

Note: The comment's seven numbers are the natural minor pattern, and they are right as a statement about the scale. The print has six of them because get_scale_MIDI returned seven pitches, so the step from the seventh back up to the octave is never computed. The six printed are the first six steps of the pattern the comment names. Which side to change is the same octave question the comment above raises, so this is a query rather than a replacement.

### code.simple-midi — page 11

The example writes one whole note at C4 with velocity 100, as its comment says — the book says [[48, 100]], the file holds [[48, 120], [100, 120]]

The book's words: `$score->n('wn', 'C4', 100); # duration whole-note, pitch c4, velocity 100`

Evidence (mido 1.3.3): ran the book's code, parsed simple_midi.mid, channel 0, 2 of 6 notes: n48@v120@384t/384t, n100@v120@384t/384t

Note: MIDI::Simple reads each argument to n() by its form: a bare integer is a note number, and volume has to be written with a leading V. So the 100 in the book's line is played as a second note and the C4 sounds at the setup_score default velocity of 120, where the comment says velocity 100. Adding the V is the whole of the fix. The pitch is left as the author wrote it: MIDI::Simple's note names sit an octave below the scientific convention the book uses in its prose, so 'C4' here is MIDI 48 while the book's tables call C4 60. Both are correct inside their own convention, and which one the code should follow is a separate question from this one.

### code.swing-offbeat — page 16

The swing example runs and writes a swung hi-hat part — the example exited 255 on every perl this machine has (5.34.1, 5.44.0) with Unknown note/rest option: "-12".

The book's words: `$score->n('d' . $base_ticks - $swing_amount, 42);`

Evidence (perl 5.34.1, 5.44.0, modules from /Users/chriscoon/.hermes/profiles/book-editor/perl5/lib/perl5): ran 16 lines on 2 interpreter(s); the default perl (perl 5.34.1) exit 255: Unknown note/rest option: "-12" at /var/folders/86/v7zcbdl57yn6dqlk4dshvqj40000gn/T/bverify-perl-gznz38fa/snippet.pl line 12.; /opt/homebrew/bin/perl (perl 5.44.0) exit 255: Unknown note/rest option: "-12" at /var/folders/86/v7zcbdl57yn6dqlk4dshvqj40000gn/T/bverify-perl-004tp9iw/snippet.pl line 12.

Note: In Perl the concatenation operator sits at the same precedence as + and -, and they associate left, so 'd' . $base_ticks - $swing_amount is ('d48') - 12. A string that begins with a letter has no numeric part, so 'd48' counts as 0 and the expression is -12, and n() refuses it for that reason. The downbeat line above it is the same expression with +, and 0 + 12 is 12, so it does not crash: it quietly plays a 12-tick note where the 60 ticks the comment describes belong. Parenthesising the arithmetic fixes both lines, and both perls this machine has refuse the same one at the same place.

### code.articulation-velocity — page 20

Each note carries the velocity the code computed, and every pitch is in C minor — the example writes 16 notes where the page's file holds 8, and the notes the page means sound at velocity 120, outside the 80 to 119 the code computed

The book's words: `$score->n('en', $pitch, $velocity);`

Evidence (mido 1.3.3): ran the book's code, parsed articulation.mid, channel 0, 16 of 20 notes: n65@v120@384t/48t, n82@v120@384t/48t, n70@v120@480t/48t, n100@v120@480t/48t, n60@v120@576t/48t, n117@v120@576t/48t, n68@v120@672t/48t, n85@v120@672t/48t, n65@v120@768t/96t, n102@v120@768t/96t, n63@v120@864t/96t, n100@v120@864t/96t, n65@v120@960t/96t, n103@v120@960t/96t, n68@v120@1056t/96t, n104@v120@1056t/96t

Note: The same argument-form problem as the simple MIDI example. A bare integer in n() is a note number, so every computed velocity between 80 and 119 is played as an extra note and the real notes all sound at setup_score's default 120. The page's own text settles which side to change: it says velocity controls note volume and timbre, and the point of the example is varying velocities over time, so the computed number is meant as the volume and has to be written as such for n() to read it that way.

### code.voice-leading-root — page 19

The distance from C major to F major in root position is 15 semitones — the book says ['15'], the code prints '21'

The book's words: `# 15 semitones`

Evidence (perl 5.34.1, modules from /Users/chriscoon/.hermes/profiles/book-editor/perl5/lib/perl5): ran 15 lines; exit 0; stdout -> ['Distance to root position: 21', 'Distance to inversion: 3']; compared the group matched by 'root position: (\\d+)' -> '21'

Note: The chords the code defines are 7 semitones apart in all three voices, so the total is 21. Fifteen is the distance to F major voiced an octave higher, at 65, 69 and 72, so the comment was written against a voicing the code does not use. Changing the comment to 21 and changing the chord to that higher voicing both make the page agree with itself, and the arithmetic does not choose between them. No replacement is proposed.

### range.melody-span — page 14

Octaves 4 and 5 span MIDI pitches 60 to 84 — the book says [60, 84], computed [60, 83]

The book's words: `spanning MIDI pitches 60 to 84`

Evidence (music21 10.5.2): octave 4 runs C4 60 to B4 71; octave 5 runs C5 72 to B5 83; the next note up is C6 84

Note: 84 is C6, the first note of the octave above, so the range as written reaches one note past the two octaves it names; those two octaves alone end at 83, which is B5. The phrase can also be read as running to the boundary note that opens the next octave, which is where 84 comes from. Whether the range is meant to stop at B5 or to include the C above it is the author's to settle, and it is a question about the prose rather than about the code.

## Not settled by computation

These are reported rather than passed. Nothing here says the book is wrong; it says this program could not settle the question, and why.

### spec.control-change-numbers — page 27

CC7, CC10, CC11 and CC64 are fixed by the MIDI 1.0 specification. Nothing here computes them, and there is no offline source to check the values against

The book's words: `CC7 Volume, CC10 Pan, CC11 Expression, CC64 Sustain`

Evidence (no authority available): the claim cites the MIDI 1.0 specification; no bundled copy of it exists in this repo

### glossary.channel-frame — page 27

A question rather than a computation: the glossary names the percussion channel in the one-based numbering the specification uses, while every code comment in the book names it zero-based

The book's words: `Channel 10 percussion sounds`

Note: Page 15 is the only place that gives both forms, so the book is not wrong. A reader who takes the glossary entry to an API that counts from zero will be one channel off.

## Records that could not be anchored

None. Every finding's words were found on the page it names.


## Figures

458 drawing objects across 28 pages: 430 grey code-block bands, 28 page backgrounds, 0 embedded images, 0 figures

Every drawing object is a filled rectangle, which is code-block shading or a page background, and there are no embedded images. A chart would show up here and fail the guard rather than being skipped.

## Prose

3262 words of prose were scanned. The shapes below come from lists of ours, and a line where one of them appears is a candidate for a reader rather than a finding about the book, so the counts are here to show scale: how often each shape turns up per thousand words. Every line that matched is listed underneath, with the words that tripped it.

- elevated verb: 1 (0.31 per 1,000 words)
- hedged aside: 1 (0.31 per 1,000 words)
- magic adverb: 1 (0.31 per 1,000 words)

Sentences: 201, mean 16.2 words, shortest 1, longest 76, standard deviation 13.1, 14.4% of them five words or fewer.

### Candidate lines

- p4 [elevated verb] matched 'delve': experiment with, and perform original music. It is written for programmers who want to delve into music or
- p14 [hedged aside] matched 'certainly': certainly have contiguous eighth or sixteenth notes. As with other low-register constraints, bass that plays
- p23 [magic adverb] matched 'seamlessly': or A Minor) uses transposition logic or common-tone anchoring to seamlessly bridge key changes 29,

