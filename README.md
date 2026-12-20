# book-editor

Tooling for editing *01 Musical Creativity with Perl*, a book by an author Chris is
employed by. The repository holds the book's own material and the tools that prepare
it for editing. It is built for this one book and does not try to be general.

## What this is for

An edit to a book is not a note in a margin. It is a span of words on a page, with a
proposal, a category, a reason and a status, the model Word's Track Changes and a
copyeditor's style sheet have used for decades. To draw those marks in the right place
on a page, something has to know where every word sits. That is the job of
`bedit ingest`.

`docs/model.md` describes the professional model this simplifies. `docs/anchors.md` is
the word-grid contract. `docs/change-record-schema.md` is the change-record contract,
and `docs/paths.md` says which paths the code may write.

## The review so far

37 notes are recorded, spread over 17 of the 28 pages: 27 corrections and 10 questions.

A correction gives the words as printed and the words that should replace them. A
question gives the words and asks for a decision, and proposes no rewrite, which is
why the questions appear only in the first of the three PDFs: there is nothing to draw
on the page.

One question is about a whole page and had no words to point at, so the marked PDF
marks 36 places rather than 37. Page 3 holds no text at all, and the note asks whether
that is deliberate front matter or a page missing from the PDF.

### The three PDFs

All three are in [one folder](https://drive.google.com/drive/folders/1vgDNguEeqHTTBcTrmHOV0WmGp9qMKEPu).

- [`original-changes-marked.pdf`](https://drive.google.com/open?id=1UJjjHB2fnPRfF7T64vaz9vpF9WLICEMI)
  holds the book exactly as printed, with a yellow mark on each of the 36 places flagged.
  28 pages, 69 marks.
- [`corrected-corrections-marked.pdf`](https://drive.google.com/open?id=1cLsTvVUNRwuYuc5l50EtymOsQKg-XbBa)
  holds the 27 corrections written in where the old words sat, each one marked. 28 pages,
  19 marks.
- [`corrected-clean.pdf`](https://drive.google.com/open?id=1YPfebS5NKy4VckyLW-KHhxyQb7iE0QEA)
  holds the corrected text with no marks on it. 28 pages, no annotations at all.

The corrections are drawn on copies. Nothing in the manuscript has been changed.

### The review sheet

[`docs/review.html`](docs/review.html) lists every note in page order (the words as printed, the words proposed, and the
reason), with those three links at the top, so it
reads on its own for someone who has only the repository open. It is served at
<https://luckrucksack.github.io/book-editor/review.html>, and it is generated rather
than written by hand:

```
/usr/local/bin/python3 tools/make_review_sheet.py
```

It reads the store and writes one file, with no external asset of any kind, so it works
opened straight from disk. Any Python 3 runs it; it needs no PDF library.

## The pieces

`bedit/` is the ingest. It measures the PDF (pages, text layer, word coordinates, code blocks, and what each
page is made of), and everything else anchors against what it wrote.

`bverify/` is the verification engine. It reads the book's technical claims and judges
them by running them, then records what holds, what is contradicted, and what cannot be
checked at all. Its findings are `book/verify/`.

`viewer/` is the review surface: a local app that puts the printed page beside the page
rebuilt from its own lines, and the shell verbs that drive the same code.

`book/review/` is the store: `changes.json`, the notes, and `stylesheet.json`, the
style sheet they are checked against. It is written only through the review surface.

`tools/` holds the two generators that draw the review state for reading: the three
PDFs, and the HTML sheet.

## Layout

```
bedit/          the ingest: text, word coordinates, the shape census
bverify/        the verification engine
viewer/         the review surface: the page, the records, the draft
book/review/    the store: the notes, and the style sheet they are checked against
book/source/    the book's PDF, committed
book/text/      the ingest's output: the text and the word coordinates
book/pages/     the ingest's output: one report per page
book/report/    the ingest's output: the shape census and the coverage check
book/verify/    the verification engine's findings (see book/verify/README.md)
tools/          the two generators
bin/            the entry points: bedit, bedit-view, bverify
docs/           the model, the anchor contract, the change-record schema, writable paths
tests/          the suite; builds its own PDFs, touches no real book
```

`book/smoke/`, `book/proof/`, `book/review/render/`, `book/review/draft/draft*` and
`export/` are generated and gitignored. Everything else under `book/` is tracked.

## Reproducing each piece

```
./bin/bedit probe                    # what is on the source, writing nothing
./bin/bedit ingest                   # the whole book: text, word coordinates, code blocks
./bin/bverify verify                 # the technical claims, judged by running them
./bin/bedit-view serve               # the review surface on http://127.0.0.1:8790
./bin/bedit-view list                # the notes, from a shell

/usr/local/bin/python3 tools/export_review_pdfs.py \
    --source "book/source/01 Musical Creativity with Perl.pdf" \
    --store book/review/changes.json --out-dir export

/usr/local/bin/python3 tools/make_review_sheet.py
```

`bedit`, `bverify` and `bedit-view` find the committed copy under `book/source/` on
their own, so none of them needs `--source` in a clean checkout. The two generators take
their paths explicitly, so a run is reproducible from the command line. `export/` is
gitignored: the PDFs are regenerable and do not belong in history.

A rebuild produces the three PDFs at the same sizes, the same 28 pages each and the same
extracted text, and it is not byte-identical. PyMuPDF writes a fresh document id into
the trailer on every save, and that id is the only difference: 31 bytes of the last kilobyte.

The review surface's verbs drive the same code the browser drives, so anything the app
can do to the book can be scripted: `propose`, `list`, `resolve`, `sheet`, `draft` and
`intake`. `./bin/bedit-view draft --write` builds the draft and writes it.

## Install

Nothing to install. `bedit` finds an interpreter that has PyMuPDF:

```
./bin/bedit --where      # which interpreter it picked, and which PyMuPDF
```

PyMuPDF lives under `/usr/local/bin/python3` on this machine and not everywhere, and
`python3` on PATH does not always resolve there: under a background shell it resolved
to `/usr/bin/python3`, which cannot import it. So the wrapper asks each candidate whether
it can import PyMuPDF and uses the first that can. Name one explicitly with
`BEDIT_PYTHON=/path/to/python3`, or when none works it prints the interpreters it tried
and how to install PyMuPDF into one.

`bverify verify` runs the book's own Perl, so it needs the modules the book imports:

```
./bin/bverify setup-perl
```

MarkItDown is a `uv` tool at `~/.local/bin/markitdown`, deliberately outside this
interpreter: a Hermes update rebuilds its Python environment and would drop a package
installed inside it.

## There are no figures in this book

The book was described as carrying graphs and charts. It does not, and that was
measured rather than assumed: **458 drawing paths, every one of them a filled
rectangle**: 430 grey bands at 0.941 fill, which are the shading behind code blocks,
and 28 white page backgrounds. Zero lines, zero curves, zero stroked paths, zero placed
images, zero embedded files, and only those two fill colours in the whole document. A
chart needs a line, a curve, a stroke or an image.

So there is no figure pipeline: no page rendering, no vision pass, no per-figure
storage, no figure index. The stage is a no-op that reports zero from that measurement,
and it carries the evidence in `book/report/shapes.json`. The census classifies every
path and reports one it cannot name as an error, so a later revision of the manuscript
that does contain a chart is caught rather than silently ingested. The coverage check
stays for the same reason.

The 430 shading rectangles are kept as a named, counted, boxed class, because a code
block is a real structural element of this book and the viewer needs to know where the
code sits.

## Provenance

The book is commissioned work. Chris is employed by the author in the creation of this
book, and the author has not copyrighted it, so its material belongs here and the source
PDF is committed at `book/source/01 Musical Creativity with Perl.pdf`. The copy in
iCloud Drive stays where it is; the committed file is a byte-identical copy of it,
sha256 `e9847d2754f41650bf5ec595432b70da4f4a273b500346df0faa5b0fc1e95321`.

## Tests

```
/usr/local/bin/python3 -m unittest discover -s tests -t .
```

253 tests, no network, no real book. Every PDF they read is built in a scratch directory
that removes itself. 39 cover the ingest, 55 the verification engine, and 159 the review
surface and its generators.

## License

MIT. See `LICENSE`.
