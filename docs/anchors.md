# The anchor contract

A mark on a page needs to know where the words are. This is the format that
carries that, written by `bedit ingest` and read by the viewer.

## One file per page

```
book/pages/p009.json     the page's geometry: size, every word, every line, every code block
```

There is no page image. The viewer renders the page it needs from the PDF, at
whatever resolution it likes — `viewer/pages.py` does this — so the ingest and the
viewer never have to agree on a dpi.

## `pages/pNNN.json`

```json
{
  "page": 9,
  "size_pt": [612.0, 792.0],
  "words": [
    {"index": 0, "text": "Chapter", "bbox": [72.0, 90.0, 140.4, 104.2], "block": 0, "line": 0}
  ],
  "lines": [
    {"block": 0, "line": 0, "first": 0, "last": 5,
     "bbox": [72.0, 90.0, 302.1, 104.2], "text": "Chapter 1 Sound Pitch"}
  ],
  "code_blocks": [[72.0, 300.0, 540.0, 316.0]]
}
```

`bbox` is `[x0, y0, x1, y1]` in **PDF points**, origin at the top left of the page,
x right and y down. That is PyMuPDF's convention, and it is the convention used
everywhere in this repo.

To place a mark on a rendered page:

```
px = pt * dpi / 72
```

`words[].index` is the word's ordinal on the page in reading order. The words are
sorted by block, then line, then position within the line, and numbered in that
order. PyMuPDF's raw `get_text("words")` order already agreed with that sort on all
28 pages of this book, but both the ingest and the viewer sort explicitly rather
than relying on it: an index that means one thing on one side and another on the
other is exactly the drift this grid exists to prevent.

An index is only valid against the file whose `sha256` the ingest recorded in
`report/ingest.json` and `report/shapes.json`. If the PDF is ever re-exported,
every index can shift.

`lines` groups the words that share a block and line, so a span can be read back
the way it was set, and so a viewer can mark a whole line without re-deriving it.

`code_blocks` is the shading behind code, as boxes. It is the one drawing class
this book has: 430 grey rectangles across pages 6 to 24, counted and classified by
the census. A code block is a real structural element of this book, and this is how
the viewer knows where the code sits.

## An anchor

```json
{"page": 9, "first": 12, "last": 18}
```

`first` and `last` are inclusive word indices. A single word is `first == last`.

Resolving one gives back the text and the box it covers:

```
$ ./bin/bedit span --page 9 --words 12-18
page 9 words 12..18
  "the primary lead voice or the figure"
  box in points: 72.0 210.4 402.8 224.6
```

## The rule

An anchor that names a word the page does not have is an error:

```
$ ./bin/bedit span --page 2 --words 9000-9100
ERROR — page 2 has 244 words, so word 9000 cannot be anchored
```

Exit code 1. The same applies to an anchor whose last index is below its first.

This is deliberate. A change that cannot be anchored to real words on the page
cannot be drawn over the page, so it cannot be reviewed, so it must not be quietly
kept as a note somewhere. Report it.

## The census, per page

`report/shapes.json` carries the shape census: every drawing path on every page,
classified. It is the evidence for the figure count and the guard against a
revision that has figures in it.

```json
{
  "pages": 28, "paths": 458, "figures": 0,
  "classes": {"code-block": 430, "page-background": 28},
  "unclassified": [],
  "per_page": [{"page": 9, "paths": 31, "figures": 0,
                "classes": {"code-block": 30, "page-background": 1},
                "code_blocks": [[72.0, 300.0, 540.0, 316.0]],
                "unclassified": []}]
}
```

A path that is not a filled rectangle, not a grey code-block band and not a
full-page background lands in `unclassified`, which fails the run and says a figure
may be present.

## Page inventory

`report/pages.json` lists what the run found per page: words, lines, code blocks,
figures, and any unclassified path.

## Reading the grid

```
./bin/bedit words --page 9                    # the first 40 words with their boxes
./bin/bedit words --page 9 --json             # the whole page, as stored
./bin/bedit words --page 9 --out book/smoke   # read a smoke run's grid instead
```
