# Prose style guide · *01 Musical Creativity with Perl*

This guide governs the prose written for and about this book: change reasons,
proposals, editorial notes, the front and back matter of the final draft, and any
sentence of the author's that we propose to change.

It is not the style sheet. The style sheet is the running record of what was
decided for this book (`MIDI` capitalised, the serial comma, heading case), and
it lives at `book/review/stylesheet.json`, owned by the viewer workstream and
described in `docs/change-record-schema.md`. This guide says how prose is
written. The sheet says what was decided.

## 1. What this guide is for

The book was written by Gene Boggs, with help from Claude and Gemini on
twenty-dollar plans, and he was angry enough at what those models produced that he
put the phrase into his own introduction, setting the book against "black-box 'AI
slop'" and for "our critical thinking". So the fear is real and the job is
obvious. What is less obvious is which half of the job we have.

The prose was measured, and the slop is not in it. Across all 28 pages, with code
split out by font before anything was counted, the book carries 2,388 words of
running prose and **no reversal constructions, no "serves as", no hedged asides,
no padding adjectives, no abstraction nouns, no Markdown leakage**. His account
holds up: he did most of the writing, and it does not read as machine work.

That changes what the guide is aimed at. The work is not a rescue. It is a guard
and a lever:

- **The guard.** Slop arrives one passage at a time, drafted later, with a model's
  help, and it will not look like the rest of the book when it lands. §7 is what
  to check a new passage against, and the reason a rule is worth writing down is
  that the manuscript is currently clean and should stay that way.
- **The lever.** The prose runs long. Mean sentence 24.6 words, 26.8% of the
  sentences the scan assembles over thirty words, 7.2% under eight. §6 says how
  much of that tail is real: 11 of the 26 spans are sentences, the rest are the
  extractor joining across code and bullets. The lever is the mean and the short
  end, and §6 is it, with the numbers attached.

Two instruments, and it is worth keeping them apart. A **rate** measures a text: it
says how often a habit occurs and lets the book be compared with a reference. A
**checklist** finds a candidate: it tells a proofreader where to look inside a
sentence, and it is the only instrument a person hunting slop from memory has.
Neither one decides anything, and neither one is a verdict on a sentence. §7b
carries the checklist and the standard that governs it; §11 says which program
measures what.

## 2. Who the book is for

The book states its own audience in the Preamble: "It is written for programmers
who want to delve into music or musicians who want to jump into programming."
That is the aim. The requirements the book actually places on a reader are
narrower, and they are the ones to write for.

- **The reader writes Perl.** The examples assume `use v5.36` or later, the
  standard preamble, signatures, `try`/`catch`, postfix dereference, and the habit
  of reading a module's own documentation before calling it. Nothing here teaches
  the language.
- **The reader installs from CPAN.** Chapters reach for `Music::Scales`,
  `Music::Duration::Partition`, `MIDI::Util`, `MIDI::Drummer::Tiny`,
  `Music::Note::Frequency`, `Data::Dumper::Compact`, and
  `Algorithm::Combinatorics`, and they are expected to be at home there.
- **The reader may know no music theory at all.** The book supplies it from zero:
  pitch classes, semitones, scales, chords, MIDI note numbers. Gene makes the same
  promise in his articles: "There is no perplexing music theory here: just some
  terms to know."
- **The reader reads code for a living.** They will run every example, they notice
  padding immediately, and they can tell when a paragraph is longer than the idea
  inside it.

So the audience is a Perl programmer who wants to make music, with a musician who
programs as the second reader. It is small and specific: the CPAN and Perl
community around the author, and the people who arrive from Perl.com.

### Who the author is

Gene Boggs describes himself on Perl.com as "a musician, software engineer, and
epistemologist-at-large". His public footprint, verified on 2026-12-16:

- **Five articles on Perl.com**, January 2025 to October 2026: "Creating MIDI
  Music with Perl" (Jan 2025), "Enhancing Your MIDI Devices: Round II" (Apr
  2025), "Musical Rhythms with Math in Perl" (Mar 2026), "Making an Asynchronous
  Clocking Drum Machine App in Perl" (Apr 2026), and "Adventures in Real-Time
  MIDI" (Oct 2026).
- **The book grew out of those articles.** The rhythm chapters cover partitions,
  necklaces and Euclidean patterns, which is the March 2026 article; the async
  clocking chapter is the April 2026 one; the real-time material is the October
  2026 one. A reader who found the book from Perl.com has already read them.
- **Music and MIDI modules on CPAN**, and `#perl-music` on `irc.perl.org` as the
  room where this work is discussed.

One claim could not be checked and is recorded as unchecked: a recent conference
talk in Canada. MetaCPAN served a bot challenge to our requests, so his talk
history was not verifiable from here. Do not repeat it as fact until someone
confirms it.

## 3. The author's register, from his own published prose

His Perl.com articles are the only real authority on how he writes. They are from
2025 and 2026, so they are not style exemplars under Chris's pre-2022 rule, which
governs examples of good writing. These are evidence about a person, which is a
different question with a different answer. What they show:

- **First person, and direct address to the reader.** "Since discovering Perl
  real-time MIDI and writing about creating async drums with it, I've dug deeper
  into what's possible." "You too can make MIDI music in real-time!"
- **Dry self-deprecation, and jokes that land in one clause.** "It is maybe 'just
  a hobby.'" "Whew!" "Not terribly exciting, yet." "Hint, hint. ;)"
- **Fragments used as beats.** "And audio examples are at the bottom." "And
  sleeping is not an option." These are deliberate, and they work.
- **Unembarrassed enthusiasm.** Exclamation marks, `:-)`, a code comment reading
  `# naming things is hard!`, another reading `XXX clunky`.
- **Definitions given in a run, one per line, each as short as it can be.** "A
  note is a little vector of a pitch (high or low) and a duration (long or
  short)." That is his sentence, and §10 shows what the book did to it.

A book is tighter than a blog post, and the book's register is more formal than
the article's. The person is the same. §9 is how we keep it that way.

## 4. The register the book aims for

Plain, unhurried technical exposition. The author explains a thing to someone who
does not know it yet, in complete sentences, at whatever length the idea needs.
Variety is the point: a long sentence that carries a chain of reasoning, then a
short one that lands it. Nothing here performs enthusiasm, and nothing addresses
the reader as a customer.

What this register is not, in the terms the machine already uses elsewhere:

- It is not the fleet's chat register. A reply to Chris is a report, and its
  title-line and closing-section rules do not apply to a book paragraph.
- It is not the fiction register. There is no scene, no narrator, no clock line.
- It is not advert copy. No selling comparisons, no "the best of both worlds", no
  `simply` or `just` standing in for an explanation.

The register is also not a licence for ornament. A plain sentence that says the
true thing beats a graceful one that says it approximately.

## 5. What the prose measures today

`./bin/bedit tells`, read-only, over `book/source/01 Musical Creativity with
Perl.pdf`, on 2026-12-16. The tool splits code from prose by font before counting
anything, which matters: a naive scan of the same book reported 41 Markdown
headings that were Perl comments and a mean paragraph of 968 words.

| | value |
|---|---|
| pages | 28 |
| prose words | 2,388 |
| code words | 1,259 (set aside, never counted) |
| prose paragraphs | 47 kept, 95 set aside (headings, bullets, glossary) |
| sentences | 97 |

Lexical tells: four `rather than`, three `ensures` (the right verb for
constraints), one `delve` (p4). Zero of everything else: no `not just X but Y`,
no `not X, it's Y`, no serves-as, no hedged aside, no summary adverb, no
abstraction noun, no padding adjective, no empty superlative. Markdown leakage
into typeset prose: zero, across all five markers.

Nominalisation: two `requires` + gerund (p9, p18), one hedged predication, `has
the potential to` (p4).

Triads: 26 sentences carry three items in a row, and **three of those are all
abstract**. All three are on page 4:

> showing how to compose with complex variation, structural evolution, and
> artistic intent

> of musical programming is that thoughtful, intricate, and elaborate logic
> creates more engaging music

> Programs with layered rules, creative variation, and smart constraints generate
> music that has the potential to excite the listener

The sample is 97 sentences, so treat any single percentage here as a direction
rather than a measurement. What the numbers do say is clear: **the lexical tells
are absent, and the three abstract cadences plus one hedged predication plus one
`delve` all sit in the preamble**, which is where an author reaches for framing
language and where machine help shows. That is the whole of the rescue. It is
about five sentences on page 4, and §10 works through them.

## 6. The lever: the prose runs long

The same measurement, compared with two references. Puckette's *The Theory and
Technique of Electronic Music* (2007) is a comparable technical book on this
book's subject; Gene's own article is what he sounds like when nobody is editing
him.

| | sentences | mean | spread | variety | under 8 words | over 30 words |
|---|---|---|---|---|---|---|
| this book | 97 | 24.6 | 18.2 | 0.74 | 7.2% | 26.8% |
| Puckette 2007 | 3,885 | 22.8 | 16.6 | 0.73 | 9.8% | 22.5% |
| Gene's article | 40 | 14.8 | 10.6 | 0.72 | 20.0% | 5.0% |

The variety figure is the surprise. Machine prose is even, and the usual advice
is to vary your sentences; this book already varies as much as either reference
(0.74 against 0.73 and 0.72), so that advice buys nothing here. What is off is the
centre. The book's sentences are two words longer on average than Puckette's and
ten longer than Gene's, its long tail is heavier than either, and its short end is
the thinnest of the three. One sentence in fourteen lands under eight words.

What the 26.8% counts is not 26.8% of the book's sentences, and this matters
before anyone quotes it. The scan assembles sentences from the prose text it
extracts, and it joins across whatever it dropped. Of the 26 spans it reports over
thirty words, 11 are single sentences on the page. The other 15 are artifacts of
extraction: nine do not exist as a run of the page's own words at all, because a
bullet lead-in ran into the bullet's own text or a code block ran into the next
paragraph, and six contain code that was counted as prose. So the book has 11
prose sentences over thirty words, not 26, and the rate against the scan's own
sentence count is nearer 13% than 26.8%.

The two reference columns carry the same risk and were not re-measured, so the
table compares three numbers of uncertain comparability. What survives is the
direction, and it is enough to work from: the mean is longer than Puckette's, the
short end is thinner than either reference's, and the eleven real long sentences
are few enough to take one at a time. Until the extractor stops joining across
code and bullets, read the sentence list rather than the rate.

A book with no short sentences does not breathe. Every sentence asks the reader to
hold a subordinate clause while the next one starts, and after a page of that the
prose reads as effortful even when every sentence is correct. The repair is not
"add variety". The variety is there. It is to move the centre down and give the
reader sentences to land on.

**R0 · Give the reader short sentences to land on, and split the long ones.** This
is the book's first-order prose problem and the one rule that changes how it
reads. What to weigh is where the centre of the prose sits and how often a reader
gets a sentence to land on. The measurements below say where it sits today, and
they are here so the judgment has something to stand on rather than a number to
bring up.

- The mean is 24.6 words, against Puckette's 22.8 and Gene's 14.8. A mean that
  high is felt before it is counted: the reader meets the next clause while the one
  they are in is still open.
- One sentence in fourteen lands under eight words, against 9.8% and 20.0%. The
  short sentence is where a reader rests, and this book gives them few.
- Eleven sentences really do run past thirty words, once the extraction artifacts
  are taken out of the scan's 26. That is few enough to take one at a time and read
  each one, which is what §10 does.

Puckette's book sits inside that band and it is not a model of brevity. Gene's
article is well outside it on the short side, and a book is denser than a blog
post, so the company worth keeping is Puckette's rather than his.

Two habits produce the long tail, and both have a rule already: a list of three
nominalised items welded into one sentence (R3, R4), and a parenthetical aside
inserted mid-clause (R6). When a sentence runs past thirty words, look for those
two before reaching for the knife.

`./bin/bedit tells --long` lists the offenders, longest first, each with its page.
It is a lead and not a verdict: a few entries are code the font splitter read as
prose, so read before editing.

## 7. Rules for keeping machine writing out

The field guide is Wikipedia's *Signs of AI writing*, which as of December 2026
reports that the commonest signs have moved from words to structure: Markdown that
leaked into prose, edit-summary voice, hedged disclaimers about sources, and vague
claims of connection. It names the rule of three and negative parallelism as the
structural tells that replaced the easy lexical ones. That matches what Chris has
been saying for months, and it is why the rules in this section are rates and
shapes: a rate is what a measurement can decide. §7b then adds the checklist a
proofreader needs in order to find a candidate at all, with the standard that
governs it.

This is the section to run a newly drafted passage against. The book is clean
today; these are the ways a passage drafted with help stops matching it.

**S1 · Look at the shape before the words.** Ask what the paragraph is doing
before asking whether any word in it is objectionable. The book's own preamble
contains a paragraph that is a template and no word in it is wrong. §10 takes it
apart.

**S2 · Markdown that leaked into prose.** Zero in this book, and it is the
commonest sign in the field guide, so it is the first thing to check in anything
drafted outside the book: `**bold**`, `##` headings, bullet markers, backticks,
`[link](url)` syntax, and pipe tables. A drafted passage pasted from a chat window
arrives with all of them.

**S3 · Edit-summary voice.** "In this section we will explore…", "This chapter
covers…". The book states what it does and moves. Prose that narrates its own
structure is the voice of a summary written about a document rather than the
document.

**S4 · Hedged disclaimers about sources.** "It's worth noting", "it should be
noted", "arguably". Zero here, one hedged predication on p4. A hedge about a
source is a tell; a hedge about a fact is a different problem, and the
verification engine owns that one.

**S5 · Vague claims of connection.** "underscores", "highlights the importance
of", "sheds light on", "plays a crucial role". Zero here. Say what the connection
is or drop the sentence.

**S6 · Negative parallelism is judged by rate and by reason.** Measured: Puckette
runs 0.15 instances per 1,000 words, Gene's article 0.00, this book 0.00. The band
is 0.5 per 1,000. One instance in a book is fine, and forty is a diagnosis. An
instance that is there for a good reason stands, and the reason is the test: a
contrast earns its place when it names the thing the reader would otherwise
assume, and it spends from the budget honestly when it does. The book's own
example is on page 20, and §10 keeps it.

**S7 · The em dash is a rate signal.** Wikipedia moved it to the historical list
in December 2026, covering 2022 to September of that year. This book contains two
em dashes, both typographically correct, which is 0.41 per 1,000 words. A rate
that low says nothing, and there is no case for banning a character.

**S8 · "Serves as" standing in for "is" or "are"** is a documented habit of GPT
and Gemini output. Write "is". Zero here, and the check stays in place so it
cannot creep in.

**S9 · Three items when there are three.** The rule of three is the structural
tell and it is measurable. This book carries 26 triads and three of them are all
abstract, which is the machine cadence; Puckette's rate is 0.42 per 1,000 words
and Gene's is 1.78. A list of three is a problem when the third item exists to
complete a shape, and "thoughtful, intricate, and elaborate" is three adjectives
where one would do.

**S10 · No model-version lists.** The tells are properties of a text, not of a
model. A rule that says "Gemini does this" stops being true and stops being
useful.

**S11 · A lead carries less weight than a measurement.** *The Atlantic* reported
readers noticing "matters", "load-bearing" and "it's worth mentioning" as Claude
tells. That is one writer's impression rather than a measurement, so it is
recorded as a lead with its provenance: worth a second look at a passage, not
worth a change on its own. Weight it below everything measured in this section.

## 7b. The checklist

Every entry below is a signal to look hard at a sentence, and none of them is an
automatic edit. A checklist is a finding instrument: it produces candidates, and a
candidate is something to read twice and decide about. The standard is Chris's and
it governs every row: **one instance is fine and forty is a diagnosis, and an
instance that is there for a good reason can stand.** The reason is the test, not
the count. A proofreader working from memory has no instrument at all, which is
what this list is for.

The middle column says what the book already contains, so a hit can be read
against the baseline rather than against a feeling. It is produced by one command:

```
./bin/bedit tells
```

That prints every tell the scan measures with the page it found it on, and the
column above was read from its output on 2026-12-16. The column goes stale the
first time a sentence changes, so refresh it by running the command again rather
than by trusting the numbers here.

What the scan reads is the prose body: text set in the book's body font. Front
matter, the table of contents, tables and code are outside it, so a row that says
zero means zero in the prose, and a leak can still be sitting in a part of the
page the scan never looks at. One was: the table of contents on page 2 carries
`(Advanced)**`, a pair of Markdown bold markers that survived into print.

### Leaked formatting and voice

From the field guide (Wikipedia, *Signs of AI writing*, December 2026) and the
research file Chris supplied:

| tell | in this book | what to do |
|---|---|---|
| `**bold**`, `##`, bullet markers, backticks, `[link](url)`, pipe tables inside a sentence | 0 in the prose body; one in the table of contents, p2 | Delete the markers and set the text as prose. |
| "In this section we will explore…", "This chapter covers…" | not measured | Cut the frame and state the thing. |
| "It's worth noting", "it should be noted", "arguably" | 0; one hedged predication on p4 | Delete the hedge, keep the fact, or drop the sentence if the fact is not needed. |
| "studies show", "experts agree", with no name attached | not measured | Name the source, or cut the claim. |
| A heading's Title Case inside a sentence | not measured | Lowercase it. |
| "In conclusion", "Ultimately", "At the end of the day" | not measured | Delete. The last real sentence is the closer. |

### Verbs that hide the action

| tell | in this book | what to do |
|---|---|---|
| "serves as" where "is" or "are" belongs | 0 | Write "is". |
| "underscores", "highlights the importance of", "sheds light on", "plays a crucial role", "is a testament to" | not measured | Say what the connection is, or drop the sentence. |
| "requires managing", "involves generating" | 2 (p9, p18) | Name the actor and the act: "the program manages…" |
| "is capable of", "allows for", "plays a role" | 0 | State what it does. |
| "delve into", "dive into", "leverage", "utilize", "embark on", "navigate the complexities of" | 1 (delve, p4) | Use the plain verb: dig into, use, start. |
| "with respect to", "in terms of" | 0 | Delete, or name the relation. |
| "has the potential to", "can help to" | 1 (p4) | Say what it does. |

### Adverbs and adjectives that add nothing

| tell | in this book | what to do |
|---|---|---|
| "ultimately", "essentially", "notably", "importantly", "crucially" opening a sentence | 0 | Delete. If the sentence matters, the reader will see it. |
| "robust", "comprehensive", "seamless", "intricate", "nuanced", "powerful", "cutting-edge" | 0 | Cut it, or replace it with the measurement. |
| "rich", "vibrant", "vital", "pivotal", "crucial" in front of a noun | 0 | Cut. |
| "the best of both worlds", "a game-changer", "unlock", "empower", "supercharge" | 0 | Advert copy. State the benefit, or delete. |

### Openers and closers

| tell | in this book | what to do |
|---|---|---|
| "In today's fast-paced world", "When it comes to X", "It's no secret that" | not measured | Start with the sentence. |
| "Let's dive in", "Here's the thing", "But here's the catch" | not measured | Delete. |
| A closing line that generalises into wisdom | not measured | Delete it, or move the lesson into the body where it does work. |
| "Whether you're a … or a …" | not measured | Name the actual reader. |

### Structure and cadence

| tell | in this book | what to do |
|---|---|---|
| Three items where the third exists to complete a shape | 26 triads, 3 of them all abstract (all on p4) | Keep three when they are three different things; cut the one filling the shape. |
| "It's not just X, it's Y"; "not X, but Y" | 0 | S6 governs: rate and reason, and a good reason stands. |
| Every sentence the same length, or every paragraph the same shape | variety 0.74, healthy | Break the pattern where the idea breaks. |
| A bold label in front of every line | 0 | Write the sentence the label was standing in for. |
| A dash or a colon holding two long clauses apart | not measured | Split it, unless the second half is the reveal and the reveal is the point. |
| A paragraph whose last sentence restates its first | not measured | Delete the restatement. |

### Leads recorded but not yet measured

| tell | in this book | what to do |
|---|---|---|
| "matters", "load-bearing", "it's worth mentioning" (*The Atlantic*, on Claude) | not measured | One writer's impression, recorded with its provenance. Worth a second look; not on its own a reason to change a sentence. |

What the checklist cannot do: it cannot say whether a description is finished,
whether a contrast carries information, whether a sentence is the author's or a
model's, or whether a code comment agrees with its code. Every hit is a reason to
read the sentence twice, and the second reading is where the decision happens.

## 8. Rules for sentences and terms

Each rule names what it asks for and where it comes from. Rules about the author's
own sentences are proposals, not rewrites: we anchor a span, propose the
replacement, and give the reason.

### Sentence

### R1 · Lead with the claim; put a negation where it carries information.
A sentence that opens with what a thing is *not* makes the reader hold a hole open
until the claim arrives. State the claim first. The prohibition Chris named (the
`it's not A, it's B` family and its relatives: `not just A but B`, `X isn't
merely Y`, and the cross-sentence form that holds the claim back until after a
full stop) is this rule's most common violation, and it is the same quality S6
measures.
*Strunk 1918, rule 11 ("Put statements in positive form"); Williams 2014,
principle 8; Chris's standing prohibition, enforced in `~/.hermes/bin/prose-lint`
and the `ai-writing-tells` skill.*

### R2 · Put characters in the subject and actions in the verb.
"Writing music software requires managing multi-dimensional state" hides two actors
(you, the program) behind two abstract nouns. Recast it so the actors are the
subjects and the actions are the verbs. The two `requires` + gerund hits on pages
9 and 18 are this rule.
*Williams 2014, principles 2 and 3.*

### R3 · Use definite, specific, concrete language.
Prefer the concrete word to the abstract one, the number to the adjective, the
example to the generalisation, and words with one clear meaning. A triad of
abstract qualities is this rule failing three times in one sentence.
*Strunk 1918, rule 12; Microsoft 2021, "choose words that have one clear
meaning".*

### R4 · Omit needless words.
Every word that serves no function, every qualifier that dilutes, every phrase that
can be a word. The discipline is Zinsser's: strip each sentence to its cleanest
components.
*Strunk 1918, rule 13; Zinsser 1976/2006; Microsoft 2021, "prune every excess
word".*

### R5 · Vary sentence length and structure.
A run of sentences built the same way reads as a drone, and a run of very short
ones reads as a machine. This book's variety is already healthy at 0.74; the work
is R0's, which moves the centre rather than the spread.
*Strunk 1918, rule 14; Zinsser 1976/2006; Google 2021, "choppy or long-winded
sentences", "starting all sentences with the same phrase".*

### R6 · Keep related words together, and put the emphatic word last.
Do not let a long clause come between the subject and its verb. The end of a
sentence is the position of emphasis; put there the word the sentence is about. A
parenthetical inserted mid-clause is the commonest way this book stretches a
sentence past thirty words.
*Strunk 1918, rules 16 and 18; Williams 2014, principle 5.*

### R7 · Use the active voice, except where the passive is the better choice.
The active voice names who does what. The passive is right when the object matters
more than the actor, when the actor is unknown or irrelevant, or when the sentence
needs the object in the emphatic final position. Do not turn every passive into an
active; the passive is a tool.
*Strunk 1918, rule 10; Google 2021, "Active voice" and its exceptions; Pinker
2014, on the copy editor who blue-pencils every passive.*

### Terms and facts

### R8 · One term for one concept, everywhere.
If the book calls it a *pitch class* in chapter 1, it is a pitch class in the
glossary. Where two spellings or two words compete, the style sheet carries the
ruling and every later use cites it.
*Microsoft 2021, "use one term consistently to represent one concept"; the style
sheet, `book/review/stylesheet.json`.*

### R9 · Define a term at first use, with its unit, and cross-reference forward.
Give the physical picture before the formalism, then the formal definition. Name
the unit the moment the quantity appears (frequency in hertz, amplitude in
decibels), and when a term is defined properly in a later section, point at it
rather than interrupting the paragraph.
*Loy 2006: "Frequency is measured as cycles per second. The unit of one cycle per
second is hertz (Hz) (see section 4.3.1)."*

### R10 · Separate the theory from the implementation.
A chapter's idea should be statable without reference to a software package. The
technique comes first; the package that demonstrates it comes after, clearly
marked as one way to do it.
*Puckette 2007: "each chapter starts with theory (avoiding any reference to
implementation) and ends with a series of examples realized in a currently
available software package."*

### R11 · Say what the book is and what it is not, and name the reader's required
background.
Scope stated early saves the reader from guessing, and an explicit "this is not a
how-to manual" is information rather than a hedge. Where the reader needs prior
knowledge, say so plainly and say how much.
*Roads 2015 preface; Puckette 2007 preface ("you must understand mathematics
through intermediate algebra and trigonometry"); Pinker 2014 on the curse of
knowledge.*

### Code in the prose

### R12 · Code is prose too: write it clearly, name things for what they are, make
every comment count, and keep comment and code in agreement.
The code blocks are read as closely as the paragraphs, and they are 1,259 of this
book's words. A name that says what the variable holds, a comment that adds
something the code does not already say, and a claim in the surrounding prose that
the code actually produces. These are R3 and R4 applied to a different medium.
*Kernighan & Plauger 1974/78: "Write clearly — don't be too clever"; "Say what you
mean, simply and directly"; "Use variable names that mean something"; "Don't just
echo the code with comments — make every comment count"; "Make sure comments and
code agree"; "Don't over-comment".*

### The book's own apparatus

### R13 · A code correction is proposed only after the code has been proved wrong.

The author is an expert programmer, and a wrong correction from us costs more than
a missed one. Before proposing any change to code, read it from more than one
angle and check that it is not right in a way that is not obvious on the first
pass: the module may document the behaviour, the surrounding lines may supply what
this line appears to be missing, a newer Perl may have made the idiom legal, or
the construction may be deliberate. Then prove the defect instead of arguing it:
run the code under the interpreter the book names and record the input, the
output and the exit status in the `claim` reason. Where the code cannot be run,
say so and record the change as a query rather than a defect. The verification
engine owns the proof; this rule owns the restraint.

*Chris's standing instruction, 2026-12-16; the proof itself belongs to the
verification engine's records.*

### R14 · Every change record is written to be checked.

A `reason` names what is wrong and why, in one sentence, and it adds information
the reader of the record does not already have. A `claim` reason carries the
working: the inputs, what was computed, what came out, and what the book says
instead. "Changed the comma" is not a reason.

*`docs/change-record-schema.md`; this is R1 applied to the record itself.*

## 9. Proposing a change without sanding his voice

The book is his. Our job is to find what is wrong, not to replace his register
with ours.

- Keep his contractions. `don't`, `we'll`, `it's` are his voice, and expanding
  them is not a change we make.
- Keep his rhythm. Three short sentences in a row for effect is a choice. We do
  not merge them because a paragraph "should" have variety, and R0's measurements
  are a direction for a passage that runs long, and not a quota applied to a passage
  that already lands.
- Keep his idiom. `snapping together code`, `Audio Legos`, `"Your mileage may
  vary," as it is said` are his. A tidier synonym is a worse sentence.
- Keep his emphasis and his asides. "Of course, this is a rule to be broken!" is
  the author talking to his reader, and it stays. The aside to cut is the one that
  interrupts a clause, not the one that ends a sentence.
- Change what is actually wrong. A misspelling, a broken anchor, a number that
  contradicts the code, a term used two ways, a sentence that cannot be parsed, a
  claim the verification engine has disproved, a sentence that reads as a model's
  rather than his. Those are the changes we propose, and each carries a reason.

The test is whether the sentence is *wrong*, not whether we would have written it
differently. When the only argument is taste, drop the change.

## 10. Worked rewrites

Each original is the author's, from the typeset book, with its page. Each rewrite
keeps his vocabulary, his lists and his rhythm, and changes only what the rule
names.

### Rewrite 1: the abstract triad, and the hedged predication (S9, R3, R4)

Page 4, Preamble:

> A central rule of musical programming is that thoughtful, intricate, or
> elaborate logic creates more engaging music. Simple programs can sound dull or
> repetitive. Programs with layered rules, creative variation, and smart
> constraints generate music that has the potential to excite the listener.

Three adjectives that mean nearly the same thing, then a triad of nominalised
qualities, then a claim propped up on `has the potential to`. The idea is worth
keeping and it is simpler than the prose makes it look:

> Music rewards detail. A program that varies its rules, its rhythms and its
> dynamics holds a listener longer than one that repeats a bar forever.

Two sentences where there were three, no adjective does another's job, and the
claim is stated rather than hedged.

### Rewrite 2: the template paragraph (S1, S3)

Page 4, Preamble. This is the paragraph a reader meets first, and every sentence
in it is a frame:

> While books exist on music theory and creativity, and books exist on musical
> computer programming, few resources directly address creativity itself in code.
> Music programming tutorials often stop at basic MIDI output or standard data
> structures, without showing how to compose with complex variation, structural
> evolution, and artistic intent.

`While X and Y exist, few Z`, with `books exist` twice. Then `tutorials stop at X,
without showing Y`, carrying the third abstract triad. No word here is banned and
no sentence is ungrammatical; the paragraph is still assembled rather than written.

> Books on music theory and books on musical programming rarely meet, and the
> reader who wants to write music in code is left to join them alone. A tutorial
> will show you how to emit a MIDI note and then stop. This book takes the next
> steps: writing music with variation, letting a piece evolve, and knowing why you
> made the choices you made.

The claim leads, both frames are gone, and the list now says four different
things.

### Rewrite 3: split the sentence, and let the list be a list (R0, R6)

Page 9, Chapter 2, 41 words:

> A music program moves sequentially through distinct phases: setting up the
> environment and variable scoping, executing loops and variation subroutines to
> build-up state in memory (often with a musical score object), and handling file
> I/O to write out MIDI files.

One sentence carries the claim and a three-item list, and the middle item carries
a parenthetical. The list is the book's own material and it is the right shape;
what it needs is to arrive as a list.

> A music program moves through three phases. First it sets up the environment and
> its variables. Then it runs loops and variation subroutines, building up state in
> memory, usually a score object. Finally it writes that score out as a MIDI file.

Mean sentence length in the paragraph drops from 41 to 11, the reader gets four
places to stop, and nothing is lost.

### Rewrite 4: restore his own sentence (R2, R3, R4)

Page 6:

> In code, a musical note can be described as a multi-dimensional vector of
> numeric things like pitch (high or low), duration (long or short), and velocity
> (loud or soft)

Gene already wrote this sentence, in "Adventures in Real-Time MIDI" (October
2026), and he is the authority on how he says it:

> A note is a little vector of a pitch (high or low) and a duration (long or
> short).

The draft kept his word `vector` and inflated it: `multi-dimensional`, `of numeric
things like`, and a third item appended to his two. The repair is to put his
sentence back:

> A note is a little vector: a pitch (high or low) and a duration (long or short).
> Velocity (loud or soft) is the third number MIDI adds.

His words, his rhythm, and the third dimension gets its own sentence because it is
a separate fact.

### When the contrast stays

R1 and S6 are about reflex, not about words. On page 20 the author writes that
automated pitch bend keeps a sustained note "warm and expressive rather than
static and unchanging". The contrast is the information: a fixed pitch is exactly
what the reader's program will produce if they do nothing, so naming it is the
explanation. Keep it. A checker firing on the phrase "rather than" would have
flagged a sentence doing its job, which is why the rules here describe qualities
and the checks count rates.

## 11. The mechanical half

Two programs, both read-only, and neither one is the guide.

**`./bin/bedit tells`** measures this book and is the mechanical half of every
rule above. It splits code from prose by font before counting anything, attributes
every finding to a page, and prints what it set aside so the split can be checked
instead of trusted. Use it before and after a pass over a chapter. `--long` lists
the sentences over a word count, longest first, which is R0's instrument;
`--verbose` shows the blocks it set aside and why; `--json` gives the numbers to
another program.

**`~/.hermes/bin/prose-lint`** reads prose that is not in the book yet: a proposed
replacement, a change reason, an editorial note. It reads a file or standard input,
names the line and the tell, and rewrites nothing. It reports four shapes: a
hook-style title line, the reversal family including the cross-sentence form, a
selling comparison, and a bold label doing a sentence's work. Those four are rows in
the §7b checklist, and they are the part of that list a program can find on its own.
It reports and exits 0, so it reads as a nudge; `--strict` exits 1 where a hook wants
a gate. It ignores quoted spans, so a rule quoted inside prose does not trip it.

**What neither can decide:** whether a description is finished, whether a sentence
is clear, whether a term is consistent, whether a contrast carries information,
whether a paragraph breathes, whether a code comment agrees with its code, whether
a sentence is the author's or a model's. Both tools count; the rules are decided by
reading. A clean run is not a pass.

## 12. When a rule can be broken

Strunk said it first: the best writers sometimes disregard the rules of rhetoric,
and when they do, the reader usually finds in the sentence some compensating
merit. Unless you are certain of doing as well, follow the rule.

So a rule here is a default with a named exception, and the exception has to earn
itself in the sentence. Gene's three short sentences in a row earn themselves. Our
draft of a change reason does not. R0's percentages are a direction for a chapter
that runs long, and a passage that already lands does not get shortened to hit
them.

## 13. Sources

Two lists, because they answer two different questions. Chris's instruction was to
take prose exemplars from before 2022, when the generative models arrived and
changed what ordinary prose looks like. That rule governs the first list. The
second list is evidence about machine writing, which is not an exemplar of
anything, so the date cap does not apply to it.

### A. Style exemplars, pre-2022

| source | date | what was taken |
|---|---|---|
| William Strunk Jr., *The Elements of Style* | 1918 | Rules 5, 8–16, 18, from the Project Gutenberg text (eBook #37134) |
| Strunk & White, *The Elements of Style* | 1959 | "Write with nouns and verbs", quoted in Pinker 2014 |
| Joseph M. Williams (rev. Joseph Bizup), *Style: Lessons in Clarity and Grace*, 11th ed. | 2014 (1st ed. 1981) | The Ten Principles for Writing Clearly, verbatim, with page references |
| William Zinsser, *On Writing Well* | 1976, 30th anniv. ed. 2006 | Clutter and the cleanest components; pruning qualifiers; active verbs; contractions; unity; rewriting |
| Steven Pinker, *The Sense of Style* | 2014 | Classic style as a window onto the world; the curse of knowledge; usage rules as folklore; the passive is not a fault |
| Francis-Noël Thomas & Mark Turner, *Clear and Simple as the Truth* | 1994, 2nd ed. 2011 | Classic style as presentation; the reader competent to recognise the truth |
| Brian W. Kernighan & P. J. Plauger, *The Elements of Programming Style* | 1974, 2nd ed. 1978 | The rule summary from the appendix |
| Google developer documentation style guide | archived 2021-01-16 | Voice and tone; active voice and its exceptions; sentence structure |
| Microsoft Writing Style Guide | archived 2021-01-10, 2021-01-03 | Top 10 tips; simple words and concise sentences; one term per concept |
| Curtis Roads, *Composing Electronic Music* | 2015 | Stating scope and non-scope; precise vocabulary as a goal |
| Gareth Loy, *Musimathics*, vol. 1 | 2006 | Definition with its unit at first use; forward cross-reference |
| Miller Puckette, *The Theory and Technique of Electronic Music* | 2007 | Theory separated from implementation; the reader's background named; and the sentence-length baseline in §6 |

Two notes on provenance, so nothing here is taken on faith. *The Computer Music
Tutorial* (Roads, 1996) was the source asked for on this book's own subject; its
text is not obtainable online, so the music-technology rules come from Roads'
later preface, from Loy and from Puckette, all read directly. The Zinsser extracts
were read from a published study summary of the book rather than the book's own
pages, and are marked here so a reader can check them against the 1976 text.

### B. Evidence about machine-written prose, post-2022

| source | date | weight, and what was taken |
|---|---|---|
| Wikipedia, *Signs of AI writing* | read 2026-12-16 | **High.** The field guide. Structural signs first: leaked Markdown, edit-summary voice, hedged disclaimers about sources, vague claims of connection. Names the rule of three and negative parallelism as the tells that replaced the lexical ones, and moves the em dash to the historical list covering 2022 to September 2026. |
| The research file Chris supplied on current AI-writing tells | 2026-12-15 | **High** for the structural material above and for "serves as". Its model-by-model section is dropped: it covers models that no longer exist, and S10 rules out model-version lists. |
| *The Atlantic*, on Claude's verbal tics | 2026 | **Low, recorded as a lead.** "matters", "load-bearing", "it's worth mentioning" as tells. One writer's impression, not a measurement. Worth a second look at a passage; not a reason to change a sentence. |
| Pangram and arXiv studies of negative parallelism frequency | 2026 | **Context only.** Roughly 3x frequency in model prose, and the finding that shallow token bans act as output regularisers rather than removing the habit. Justifies a rate rule; supplies no rule of its own. |
| Gene Boggs, five articles on Perl.com | Jan 2025 – Oct 2026 | **Authority on his voice**, which is a different question from style. Used in §3 and in Rewrite 4. Not an exemplar under the pre-2022 rule. |

The rules the machine already carries (the fleet's prose rules, the
`ai-writing-tells` skill, the chat register) are inventoried separately in the
companion skill, which is what loads when we sit down to edit.
