# Change records, for a program that is not the viewer

The verification engine reads the book and computes. It finds a chord spelled
wrongly, an interval that is not that many semitones, a code block whose real
output disagrees with the prose. Those findings have to reach the editor as
ordinary change records, with Accept and Reject on them, sitting in the same
list as every edit made by hand.

This file is the contract. A producer writes a submission file, the viewer
anchors each record against the real page, and the ones that hold are added to
the store. A record that cannot be anchored is refused at the door and named in
the output, so a finding that points at nothing can never sit in the store
looking like a finding.

## The one rule that matters

**A producer names the page and the words. It never supplies coordinates.**

Geometry is resolved here, from the PDF, by the same code that anchors an edit
made by hand. That is what makes the anchor real: there is one source of truth
for where a record points, and it is the book itself. A producer that sends
`anchor`, `rect`, `boxes`, `before`, `after` or `page_level` has those fields
ignored, and the run says so, because a coordinate that came from somewhere
other than the page is a coordinate the overlay cannot be trusted to draw.

## The file

```json
{
  "producer": "W3 verification engine",
  "book": {
    "source": "/path/to/01 Musical Creativity with Perl.pdf",
    "sha256": "e9847d2754f41650bf5ec595432b70da4f4a273b500346df0faa5b0fc1e95321",
    "pages": 28
  },
  "records": [
    {
      "page": 7,
      "kind": "query",
      "category": "claim",
      "original": "# 57, 59, 60, 62, 64, 65, 67, 69",
      "reason": "the call beside this comment asks for octave 4, so its first pitch is A4, which is 69, and it returns seven pitches where the comment lists eight. The comment's values are the octave-3 scale with 69 appended.",
      "evidence": "get_scale_MIDI('A', 4, 'minor') -> 69 71 72 74 76 77 79 (7 pitches)"
    }
  ]
}
```

`docs/examples/findings.example.json` holds this same record written out in
full, and it is the file to copy. Its reason and evidence are worked through
rather than abbreviated, because that is the depth the `claim` category asks
for, and because a shortened version is what a producer is most likely to
copy.

`producer` is required, at the top and not per record. It is how a finding is
traced back to the program that computed it.

`book` is optional. If you send it, the digest is checked against the book being
edited, and a mismatch refuses the whole submission rather than the records one
at a time: every span in it was found in a different file, so none of it means
anything here. Send it. It costs one line and it catches the failure where the
book is updated and a stale run's findings quietly stop matching.

`records` is the array. `changes` is accepted as an alias.

## Every record

| field | required | what it is |
|---|---|---|
| `page` | yes | 1-based page number, from 1 to the book's page count |
| `kind` | yes | `replace`, `delete`, `insert` or `query` |
| `category` | yes | one of the categories below |
| `reason` | yes | why this is a finding, in the producer's own words |
| `original` | per kind | the exact words on the page, as the page has them |
| `replacement` | per kind | what should stand there instead |
| `occurrence` | no | which instance, 1-based, when the span repeats on the page. Default 1 |
| `side` | for `insert` | `before` or `after` the neighbour named in `original` |
| `evidence` | no | the working: the computation, the inputs, the output |
| `producer` | no | per-record producer, when one file holds findings from several |

### What each kind needs

`replace` needs both `original` and `replacement`. `delete` needs `original`.
`insert` needs `replacement` and an `original` neighbour to anchor to, plus
`side`. `query` proposes nothing: it needs `reason`, and either an `original`
span it is asking about or no `original` at all, in which case it is about the
page as a whole and gets the page-level anchor. A `query` that carries a
`replacement` is refused, because a question with an answer is a `replace`.

### Categories

Every record names one of these, and nothing else. The list is fixed in
`viewer/model.py` as `CATEGORIES`, and a test fails if this file and the code
ever disagree.

    spelling       a misspelling or a typo
    consistency    the book disagrees with itself
    style          house style
    fact           a question of fact that needs the author
    claim          a statement the book makes that a computation contradicts
    figure         a figure, a table or a diagram
    layout         the page itself: a blank page, a stranded block, a break

`claim` is the one the verification engine will use most. Its `reason` carries
the computation, because the verdict is only as good as the working behind it,
and the editor is being asked to accept a conclusion they did not reach. Write
the reason so that a reader who doubts it can check it: the inputs, what was
computed, what came out, and what the book says instead. Put the raw working in
`evidence` and keep `reason` readable.

A `claim` finding that turns out to be a question rather than a correction is a
`query`, not a `claim` with a guessed replacement. Do not invent a replacement
to make a record look like a fix.

## What gets a record refused

The viewer refuses a record rather than storing it, and prints the record's
index, its page and the reason. Nothing is dropped in silence, and a submission
with any refusal exits non-zero.

- a required field missing or empty
- a `kind` or `category` that is not on the lists above
- a `page` that is not a whole number from 1 to the book's page count
- an `original` span that is not on that page, word for word
- an `occurrence` past the last instance of the span on the page
- a kind that does not have the fields it needs, or has fields it must not
- a `book` block whose digest does not match the book being edited

The refusal for an unanchorable span names the page, the number of words read
from it, and the span that was sought:

```
record 4 (page 5): page 5 does not contain 'the quick brown fox'. The page's
words were read (216 of them) and this span is not among them, so the change
would point at nothing.
```

## Getting the words right

`original` is matched against the page's own word list, whitespace-separated,
and it must appear exactly. Two things follow, and both cost a producer a
refused record the first time.

The span must be a run of whole words as the page has them. `159` is not a
token on page 11; `machines 2, 159.` is. If a computation points at a number,
name the words around it.

Punctuation and case belong to the token. `midi` and `MIDI` are different spans,
and `$midi` is a third one. When a span repeats, `occurrence` picks which one,
counting from the top of the page.

## Running it

```
./bin/bedit-view intake findings.json
./bin/bedit-view intake findings.json --dry-run
```

The command prints each record it took with the geometry it resolved, each
record already in the store, any field it ignored, and every refusal. It exits 1
if anything was refused, so a pipeline that runs it can stop on a refusal
instead of carrying on with half a submission.

Records arrive with status `proposed`. Accepting and rejecting them is the
editor's, in the review surface, exactly as for an edit made by hand.

## What the producer must not send

`id`, `status`, `created` and `resolved` belong to the store. A producer that
sends one has it ignored and named in the output. An externally chosen id would
collide with the editor's, and a producer that decided a record was accepted
would be making the editor's decision for them.

## The style sheet is not this

The style guide owns how prose is written. The style sheet is the running record
of what was decided for this book, and it holds each decision together with the
reason it was made, because the guide refers back to those records. A producer
does not write the style sheet; accepting a `consistency` or `style` change
files the decision, and the change's `reason` becomes the entry's reason.
