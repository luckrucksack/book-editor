# The book directory

The book's material lives here, and `bedit ingest` writes nothing outside it.

```
source/    the PDF, committed. A byte-identical copy of the file in iCloud Drive.
text/      the extracted text: document.md for the whole book, pages/pNNN.md per page
pages/     pNNN.json — the page's word grid and its code blocks
report/    what the run found and what it checked: pages.json, shapes.json, ingest.json
review/    the change records and the style sheet they are checked against
verify/    the verification engine's findings (see verify/README.md)
prose/     a prose pass's submission, in the change-record form
```

`smoke/` and `proof/` are generated run output and are gitignored. `bedit smoke`
regenerates `smoke/` in a few seconds.

## What is where, and why

`text/pages/pNNN.md` is the text of one page, with a `<!-- bedit: {...} -->`
record line at the top naming the page and the source's hash. `text/document.md`
is the whole book through MarkItDown, which keeps headings and tables as
Markdown; it is for reading, while the per-page files are for anchoring.

`pages/pNNN.json` is the anchor contract. Every word on the page with the box it
occupies, so an edit can be drawn in the right place, plus the rectangles that
are the shading behind code blocks, so the viewer can show where the code sits.
The format is in `../docs/anchors.md`.

There is no page image here. The viewer renders the page from the PDF itself.

## There are no figures in this book

The book was described as carrying graphs and charts. It does not. Every drawing
object in the file is a filled rectangle: 430 grey bands at 0.941 fill, which are
the shading behind code blocks, and 28 white full-page backgrounds. No lines, no
curves, no placed images, no embedded files. A chart needs at least one of those.

`report/shapes.json` carries that census per page. The ingest still counts and
classifies every path, and reports a path it cannot name as an error, so a later
revision of the manuscript that does contain a chart is caught rather than
silently ingested.

## The source

`source/01 Musical Creativity with Perl.pdf`, 28 pages, sha256
`e9847d2754f41650bf5ec595432b70da4f4a273b500346df0faa5b0fc1e95321`. The iCloud
Drive copy is the canonical one and stays where it is.

Replacing this file invalidates every anchor in every change record. If it ever
has to be replaced, the ingest is re-run and the change records are re-anchored
by hand.
