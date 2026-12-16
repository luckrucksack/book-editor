# book-editor

Tooling for editing *01 Musical Creativity with Perl*, a book by an author Chris
is employed by. The repo holds the book's own material and the tools that prepare
it for editing.

## What this is for

An edit to a book is not a note in a margin. It is a span of words on a page,
with a proposal, a category, a reason and a status — the model Word's Track
Changes and a copyeditor's style sheet have used for decades. To draw those marks
in the right place on a page, something has to know where every word sits. That is
the job of `bedit ingest`.

`docs/model.md` describes the professional model this simplifies. `docs/anchors.md`
is the word-grid contract. `docs/change-record-schema.md` is the change-record
contract, and `docs/paths.md` says which paths each workstream may write.

## Provenance

The book is commissioned work. Chris is employed by the author in the creation of
this book, and the author has not copyrighted it, so its material belongs here and
the source PDF is committed at `book/source/01 Musical Creativity with Perl.pdf`.
The copy in iCloud Drive stays where it is; the committed file is a byte-identical
copy of it, sha256 `e9847d2754f41650bf5ec595432b70da4f4a273b500346df0faa5b0fc1e95321`.

## Install

Nothing to install. `bedit` finds an interpreter that has PyMuPDF:

```
./bin/bedit --where      # which interpreter it picked, and which PyMuPDF
```

PyMuPDF lives under `/usr/local/bin/python3` on this machine and not everywhere,
and `python3` on PATH does not always resolve there — under a background shell it
resolved to `/usr/bin/python3`, which cannot import it. So the wrapper asks each
candidate whether it can import PyMuPDF and uses the first that can. Name one
explicitly with `BEDIT_PYTHON=/path/to/python3`, or when none works it prints the
interpreters it tried and how to install PyMuPDF into one.

MarkItDown is a `uv` tool at `~/.local/bin/markitdown`, deliberately outside this
interpreter: a Hermes update rebuilds its Python environment and would drop a
package installed inside it.

## The verbs

```
./bin/bedit probe                     # measure: pages, text layer, and what the pages are made of
./bin/bedit ingest                    # the whole book: text, word coordinates, code blocks
./bin/bedit smoke                     # the same pipeline over 3 pages
./bin/bedit words --page 9            # a page's word grid, every word with its box
./bin/bedit span  --page 9 --words 12-18   # resolve an anchor to text and a box
```

`probe` reports and writes nothing. `smoke` proves the pipeline end to end without
ingesting the book. `ingest` does the book, and has not been run yet.

## There are no figures in this book

The book was described as carrying graphs and charts. It does not, and that was
measured rather than assumed: **458 drawing paths, every one of them a filled
rectangle** — 430 grey bands at 0.941 fill, which are the shading behind code
blocks, and 28 white page backgrounds. Zero lines, zero curves, zero stroked
paths, zero placed images, zero embedded files, and only those two fill colours in
the whole document. A chart needs a line, a curve, a stroke or an image.

So there is no figure pipeline: no page rendering, no vision pass, no per-figure
storage, no figure index. The stage is a no-op that reports zero from that
measurement, and it carries the evidence in `book/report/shapes.json`. The census
classifies every path and reports one it cannot name as an error, so a later
revision of the manuscript that does contain a chart is caught rather than
silently ingested. The coverage check stays for the same reason.

The 430 shading rectangles are kept as a named, counted, boxed class, because a
code block is a real structural element of this book and the viewer needs to know
where the code sits.

## Layout

```
bedit/          the ingest: text, word coordinates, the shape census
bin/bedit       the ingest's entry point
bin/bedit-view  the viewer's entry point
viewer/         W2's: the page-faithful review surface, change records, the draft
bverify/        W3's: the independent verification engine (in progress, not yet committed)
docs/           the model, the anchor contract, the change-record schema, writable paths
book/           the book's material (see book/README.md)
tests/          the suite; builds its own PDFs, touches no real book
```

`book/smoke/`, `book/proof/`, `book/review/render/` and `book/review/draft/draft*`
are generated and gitignored. Everything else under `book/` is tracked.

## Tests

```
/usr/local/bin/python3 -m unittest discover -s tests -t .
```

129 tests, no network, no real book. Every PDF they read is built in a scratch
directory that removes itself. 32 of them cover the ingest; the rest are the
viewer's.

## License

MIT. See `LICENSE`.
