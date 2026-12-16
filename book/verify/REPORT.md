# Verification report

Source: `/Users/chriscoon/Library/Mobile Documents/com~apple~CloudDocs/01 Musical Creativity with Perl.pdf`
sha256: `e9847d2754f41650bf5ec595432b70da4f4a273b500346df0faa5b0fc1e95321`
Pages: 28

53 claims were checked: 42 hold, 9 are contradicted by computation, and 2 could not be settled here.

A claim that holds produces no change record and no entry below. The two sections that follow are the findings, and every one of them becomes a record in `findings.json` — the contradicted ones as replacements or queries, the unsettled ones as queries, none of them dropped.

## Contradicted by computation

### code.length-table — page 8

the code that builds the duration table prints the table page 7 states — the book says ['384,192,96,48,24'], the code prints ',,,,'

The book's words: `my %lengths = midi_dump('length');`

Evidence (perl 5.34.1, modules from /Users/chriscoon/.hermes/profiles/book-editor/perl5/lib/perl5): ran 28 lines; exit 0; stdout -> ['| Note Duration | Symbol | Quarter notes | Ticks at 96 PPQ | Ticks at 24 PPQ |', '|---|---|---|---|---|', '| Whole Note    | wn     | 0             | 0               | 0               |', '| Half Note     | hn     | 0             | 0               | 0               |', '| Quarter Note  | qn     | 0             | 0               | 0               |', '| Eighth Note   | en     | 0             | 0               | 0               |', '| Sixteenth Note | sn     | 0             | 0               | 0               |', 'ticks at 96 PPQ: ,,,,']; compared the group matched by '^ticks at 96 PPQ: (.+)$' -> ',,,,'

Note: The code prints a table of zeros where the page-7 table it exists to build says 4, 384, 96 for a whole note. Two faults, and correcting either one alone is not enough. midi_dump('length') returns a hash reference, so assigning it to a hash builds a one-key hash and every lookup comes back undef. And the value the library does return counts quarter notes rather than ticks, so the variable named $ticks_96 holds 4 for a whole note, and the column headed 'Ticks at 96 PPQ' would print 4 while the column headed 'Quarter notes' printed 4/96. Correcting both, with my $lengths = midi_dump('length'); and my $ticks_96 = $lengths->{$symbol} * 96;, reproduces the page-7 table row for row.

### code.a-minor-pitches — page 7

get_scale_MIDI('A', 4, 'minor') returns 57, 59, 60, 62, 64, 65, 67, 69 — the book says ['57 59 60 62 64 65 67 69'], the code prints '69 71 72 74 76 77 79'

The book's words: `# 57, 59, 60, 62, 64, 65, 67, 69`

Evidence (perl 5.34.1, modules from /Users/chriscoon/.hermes/profiles/book-editor/perl5/lib/perl5): ran 16 lines; exit 0; stdout -> ['A Minor scale pitches: 69 71 72 74 76 77 79', 'A Minor scale step intervals (semitones): 2 1 2 2 1 2', 'A Minor scale pitches one octave down: 57 59 60 62 64 65 67']; compared the group matched by '^A Minor scale pitches: (.+)$' -> '69 71 72 74 76 77 79'

Note: Two independent reproductions of this contradiction now exist: this engine ran the code, and the viewer's workstream ran it separately, both getting 69 71 72 74 76 77 79. The comment's eight values are the octave-3 scale, 57 59 60 62 64 65 67, with the octave-4 tonic 69 appended, which the library never returns as one scale. The comment on that line and the call on that line cannot both be right as written: either the comments belong to an octave-3 call, or the call asks for the wrong octave. Which of the two to change is the author's to settle, so this is a query rather than a replacement.

### code.a-minor-intervals — page 7

the A minor step intervals are 2, 1, 2, 2, 1, 2, 2 semitones — the book says ['2 1 2 2 1 2 2'], the code prints '2 1 2 2 1 2'

The book's words: `# 2 1 2 2 1 2 2`

Evidence (perl 5.34.1, modules from /Users/chriscoon/.hermes/profiles/book-editor/perl5/lib/perl5): ran 16 lines; exit 0; stdout -> ['A Minor scale pitches: 69 71 72 74 76 77 79', 'A Minor scale step intervals (semitones): 2 1 2 2 1 2', 'A Minor scale pitches one octave down: 57 59 60 62 64 65 67']; compared the group matched by '^A Minor scale step intervals \\(semitones\\): (.+)$' -> '2 1 2 2 1 2'

Note: Seven pitches make six steps, so the comment's seventh number has no step to describe. The six the code prints are the natural minor scale and match the pitches it returns. This is the same fault as the comment above, on the following line, and the same octave question decides what the right text is.

### code.simple-midi — page 11

the example writes one whole note at C4 with velocity 100, as its comment says — the book says [[60, 100]], the file holds [[48, 120], [100, 120]]

The book's words: `$score->n('wn', 'C4', 100); # duration whole-note, pitch c4, velocity 100`

Evidence (mido 1.3.3): ran the book's code, parsed simple_midi.mid, channel 0, 2 of 6 notes: n48@v120@384t/384t, n100@v120@384t/384t

Note: MIDI::Simple reads each argument to n() by its form, so a bare integer is a note number and volume has to be written 'V100'. The file therefore holds two notes, 48 and 100, at the setup_score default velocity of 120. The note name 'C4' also resolves to 48 rather than 60, because MIDI::Simple numbers its octaves one lower than the book's own convention.

### code.swing-offbeat — page 16

the swing example runs and writes a swung hi-hat part — the example exited 255 on every perl this machine has (5.34.1, 5.44.0): Unknown note/rest option: "-12" at /var/folders/86/v7zcbdl57yn6dqlk4dshvqj40000gn/T/bverify-perl-xrcm_w44/snippet.pl line 12.

The book's words: `$score->n('d' . $base_ticks - $swing_amount, 42);`

Evidence (perl 5.34.1, 5.44.0, modules from /Users/chriscoon/.hermes/profiles/book-editor/perl5/lib/perl5): ran 16 lines on 2 interpreter(s); the default perl (perl 5.34.1) exit 255: Unknown note/rest option: "-12" at /var/folders/86/v7zcbdl57yn6dqlk4dshvqj40000gn/T/bverify-perl-xrcm_w44/snippet.pl line 12.; /opt/homebrew/bin/perl (perl 5.44.0) exit 255: Unknown note/rest option: "-12" at /var/folders/86/v7zcbdl57yn6dqlk4dshvqj40000gn/T/bverify-perl-xqgs2ou8/snippet.pl line 12.

Note: In Perl the concatenation operator sits at the same precedence as + and -, and they associate left, so 'd' . $base_ticks - $swing_amount is ('d48') - 12, which is -12. The downbeat line above it is the same expression with +, so it passes 12 as a tick count and plays a 12-tick note instead of a 60-tick one. Parenthesising the arithmetic fixes both.

### code.articulation-velocity — page 20

each note carries the velocity the code computed, and every pitch is in C minor — the book says {'count': 8, 'channels': [0], 'outside_scale': [], 'outside_velocity': []}, the file holds {'count': 16, 'channels': [0], 'outside_scale': [80, 81, 86, 88, 99, 110, 112, 119], 'outside_velocity': [120]}

The book's words: `$score->n('en', $pitch, $velocity);`

Evidence (mido 1.3.3): ran the book's code, parsed articulation.mid, channel 0, 16 of 20 notes: n68@v120@384t/48t, n81@v120@384t/48t, n63@v120@480t/48t, n86@v120@480t/48t, n67@v120@576t/48t, n112@v120@576t/48t, n68@v120@672t/48t, n119@v120@672t/48t, n65@v120@768t/96t, n99@v120@768t/96t, n63@v120@864t/96t, n110@v120@864t/96t, n67@v120@960t/96t, n88@v120@960t/96t, n62@v120@1056t/96t, n80@v120@1056t/96t

Note: The same argument-form problem as the simple MIDI example. A bare integer in n() is a note number, so every computed velocity between 80 and 119 is played as an extra note and the real notes all sound at setup_score's default 120.

### code.voice-leading-root — page 19

the distance from C major to F major in root position is 15 semitones — the book says ['15'], the code prints '21'

The book's words: `# 15 semitones`

Evidence (perl 5.34.1, modules from /Users/chriscoon/.hermes/profiles/book-editor/perl5/lib/perl5): ran 15 lines; exit 0; stdout -> ['Distance to root position: 21', 'Distance to inversion: 3']; compared the group matched by 'root position: (\\d+)' -> '21'

Note: The chords the code defines are 7 semitones apart in all three voices, so the total is 21. Fifteen is the distance to F major voiced an octave higher, at 65, 69 and 72, which suggests the comment was written against the wrong octave.

### range.melody-span — page 14

the melody's two octaves span MIDI 60 to 84 — the book says [60, 84], computed [60, 83]

The book's words: `spanning MIDI pitches 60 to 84`

Evidence (music21 10.5.2): octave 4 runs C4 60 to B4 71; octave 5 runs C5 72 to B5 83; the next note up is C6 84

Note: 84 is C6, the first note of the next octave up, so the range as written includes a note outside the two octaves it names. Whether the intent is C4 to C6 inclusive or C4 to B5 is the author's to settle.

### env.perl-recommendation — page 4

the version the preamble names is the version the examples need — no example in the book needs it: all 10 snippets were run on perl 5.34.1, which is older than the 5.40 the preamble names. code.swing-offbeat fails on perl 5.44.0 as well, so that failure is a defect rather than a version requirement

The book's words: `a version identifier with a modern Perl, like use v5.40`

Evidence (perl 5.34.1, 5.44.0): ran 10 snippets from the corpus on 2 interpreter(s); every snippet exited 0 on perl 5.34.1, except code.swing-offbeat, which exited 255 on perl 5.34.1 and 255 on perl 5.44.0

Note: Every snippet in this corpus runs on the perl that ships with macOS, which is older than the version the preamble names. The preamble says 'like', so this may be a suggestion rather than a requirement; a reader who takes it as one will find that the first line of every example fails. Whether the book needs the newer perl is settled by running the examples on both rather than by reading either version number, so a perl at the named version is installed alongside the system one and every snippet runs on each.

## Not settled by computation

These are reported rather than passed. Nothing here says the book is wrong; it says this program could not settle the question, and why.

### spec.control-change-numbers — page 27

fixed by MIDI 1.0 control change assignments, which this package does not carry, so there is nothing here to compute and no offline authority to check it against

The book's words: `CC7 Volume, CC10 Pan, CC11 Expression, CC64 Sustain`

Evidence (no authority available): the claim cites MIDI 1.0 control change assignments; no bundled copy of it exists in this repo

### glossary.channel-frame — page 27

a question rather than a computation: the glossary names the percussion channel in the one-based numbering the specification uses, while every code comment in the book names it zero-based

The book's words: `Channel 10 percussion sounds`

Note: Page 15 is the only place that gives both forms, so the book is not wrong. A reader who takes the glossary entry to an API that counts from zero will be one channel off.

## Records that could not be anchored

None. Every finding's words were found on the page it names.


## Figures

458 drawing objects across 28 pages: 430 grey code-block bands, 28 page backgrounds, 0 embedded images, 0 figures

Every drawing object is a filled rectangle, which is code-block shading or a page background, and there are no embedded images. A chart would show up here and fail the guard rather than being skipped.

## Prose

3262 words of prose were scanned. The house rules are rate budgets, not bans, so what matters is the rate per thousand words.

- elevated verb: 1 (0.31 per 1,000 words)
- hedged aside: 1 (0.31 per 1,000 words)
- magic adverb: 1 (0.31 per 1,000 words)

Sentences: 201, mean 16.2 words, shortest 1, longest 76, standard deviation 13.1, 14.4% of them five words or fewer.

### Matched lines

- p4 [elevated verb] experiment with, and perform original music. It is written for programmers who want to delve into music or
- p14 [hedged aside] certainly have contiguous eighth or sixteenth notes. As with other low-register constraints, bass that plays
- p23 [magic adverb] or A Minor) uses transposition logic or common-tone anchoring to seamlessly bridge key changes 29,

