# Coverage: what each page was asked

Eight contradictions is a number that means nothing on its own. This is the
denominator: every page of the book, whether it holds a claim that can be
checked, how many were checked, and what was left alone. A page with nothing
to compute against is named here as nothing-to-check rather than left out,
because a page missing from a findings file and a page that holds no findings
look identical to a reader.

The book has 28 pages. 53 claims were checked across 17 of them.
11 pages hold nothing to check. 0 pages were not reached at all.
15 items of content were left alone, in 5 kinds, listed below.

## Page by page

**1** — Table of contents. nothing to check.
    Left alone (contents): the chapter and section list.

**2** — Table of contents, continued. nothing to check.
    Left alone (contents): the list continues from page 1.

**3** — Blank. nothing to check.
    Left alone (blank): the page is empty.

**4** — Preamble: Making Music with Perl. 1 checked.
    Claims: env.perl-recommendation.
    Left alone (prose): the description of what the book covers and who it is for.

**5** — Real-time MIDI, and the book's structure. nothing to check.
    Left alone (prose): an account of live MIDI messages and the book's outline; the bracketed numbers such as [1, 137, 144] are citation markers into a bibliography, not data.

**6** — Sound, pitch, and the properties of a note. 6 checked.
    Claims: conv.middle-c, table.chromatic, table.chromatic-row, chord.c-major-triad, midi.note-number-range, midi.velocity-range.
    Left alone (prose): what sound is, and what a note is described by.

**7** — Pitch table, interval table, scale code, timing. 7 checked.
    Claims: interval.table, scale.major-pattern, timing.ppq-96, timing.subdivisions, timing.duration-table, code.a-minor-pitches, code.a-minor-intervals.
    Left alone (prose): the sentences introducing intervals and scales; their numbers are checked by the interval and scale claims on this page.

**8** — The code that builds the duration table. 1 checked.
    Claims: code.length-table.

**9** — Managing complexity, and the program lifecycle. nothing to check.
    Left alone (prose): how to organise music code, and the Set Up, Sync, Write model.

**10** — The test chord and the C major values. 2 checked.
    Claims: code.test-chord-pitches, code.c-major-values.

**11** — Channels, patches, and the first MIDI file. 4 checked.
    Claims: midi.channel-count, midi.channel-9-ordinal, midi.program-range, code.simple-midi.

**12** — Rendering MIDI to audio. nothing to check.
    Left alone (external-tool): the timidity, fluidsynth and ffmpeg commands; none of the three is installed here, and the book names no version to compare against.
    Left alone (illustrative-code): a MIDI::Opus snippet that prints a file's timing resolution; the page never states what it prints.

**13** — Melodies and basslines. 2 checked.
    Claims: code.c-major-comment, code.c-minor-melody.

**14** — Register range constraints. 4 checked.
    Claims: code.pentatonic-bass, range.bass-low, range.bass-high, range.melody-span.

**15** — Rhythm and percussion. 1 checked.
    Claims: midi.gm-percussion.

**16** — Swing. 5 checked.
    Claims: timing.rushing-range, timing.lagging-range, code.swing-offbeat, code.swing-intent, code.drummer-swing-60.

**17** — Drummer durations and sizes. nothing to check.
    Left alone (illustrative-code): MIDI::Drummer::Tiny durations and sizes; the pitches come from rand and the page states no value for either.

**18** — Harmony and voice leading. 2 checked.
    Claims: scale.c-major-spelling, prose.voice-leading-smoother.

**19** — Voice-leading distance. 2 checked.
    Claims: code.voice-leading-root, code.voice-leading-inversion.

**20** — Expressiveness and humanization. 3 checked.
    Claims: midi.pan-centre, timing.gate-staccato, code.articulation-velocity.

**21** — Pan sweep, and pitch bend for vibrato. nothing to check.
    Left alone (illustrative-code): both loops compute a definite sequence, but the page asserts only that the pan moves back and forth across eight beats and that the bend oscillates about zero; it states no value to check, and checking the sequence the code emits would test the code against itself.

**22** — Song structure, forms, and transitions. 1 checked.
    Claims: code.song-structure.

**23** — Modulation, segues, automation, and synch. nothing to check.
    Left alone (prose): arrangement craft, with no code on the page.

**24** — Synch wrappers, and assembling the arrangement. nothing to check.
    Left alone (illustrative-code): the wrapper subroutines call bass_a, drums_a and their b part, which this page does not define and the book does not supply.

**25** — Appendix A: glossary. 7 checked.
    Claims: conv.middle-c-glossary, conv.a4-hz, conv.octave-semitones, conv.whole-step, scale.diatonic-seven, scale.chromatic-twelve, scale.modes-of-parent.

**26** — Glossary, continued. 2 checked.
    Claims: interval.tritone, timing.polyrhythm.

**27** — Glossary, continued. 3 checked.
    Claims: midi.gm-patch-count, spec.control-change-numbers, glossary.channel-frame.

**28** — Glossary, continued. nothing to check.
    Left alone (prose): definitions only, with no number and no code.

## Kinds of claim left alone

These are the kinds of content this engine cannot reach, with how many pages
each kind costs and why it is out of reach.

**prose** — 7 page(s): 4, 5, 6, 7, 9, 23, 28. a statement about music with no number and no code behind it.

**illustrative-code** — 4 page(s): 12, 17, 21, 24. code whose result the page never states.

**contents** — 2 page(s): 1, 2. a list of titles; nothing on the page asserts a value.

**blank** — 1 page(s): 3. the page carries no text.

**external-tool** — 1 page(s): 12. a command for a program this machine does not have.

## The third case

A claim whose only authority is a specification this repo does not carry is a
different case from the kinds above: it was reached, and it is reported as
unverifiable rather than dropped. Those claims appear in `findings.json` as
queries, so the editor can see them without this file counting them twice.

## What this record does not say

A checked claim is a claim a computation judged, and the verdicts are in
`findings.json`. This file says nothing about whether a page's prose is good,
and it is not a reading of the book: it is the count of what was read against
what could be.
