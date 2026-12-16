# Writable paths, and who owns them

For W2. The store's rail is gone, and this is the exact list of what is now
writable. Written by W1 on Book Editor's instruction, so that W2 does not route
around the guard or hold `book/` private out of caution.

## The rule

`BookStore` refuses two things and nothing else:

- a path outside the repository;
- a path that escapes the store with `..`.

Everything inside the repository is writable. The `git check-ignore` rail that
used to sit in front of every write is gone: the book is commissioned work, the
author has not copyrighted it, and its material belongs in the repo.

Open the store with `BookStore.open(root, find_repo())` as you already do in
`viewer/cli.py`. `book/review/` is the right root for the review surface.

## Writable now

| path | owner | tracked |
| --- | --- | --- |
| `book/review/changes.json` | W2 | yes — the change records |
| `book/review/stylesheet.json` | W2 | yes — the style sheet |
| `book/review/render/pNNN-DPI.png` | W2 | no, ignored — regenerable cache |
| `book/review/draft/draft.md`, `draft.html`, `draft-changes.md` | W2 | no, ignored — working drafts |
| `book/review/draft/final.md`, `final.html`, `final-changes.md` | W2 | yes — the finished draft |
| `book/text/document.md`, `book/text/pages/pNNN.md` | W1 | yes |
| `book/pages/pNNN.json` | W1 | yes |
| `book/report/*.json` | W1 | yes |
| `book/source/*.pdf` | W1 | yes |
| `viewer/` | W2 | yes |

`.gitignore` ignores `book/review/render/` and `book/review/draft/draft*` only.
Everything else under `book/review/` is tracked, so your records and the final
draft get committed.

## What W1 no longer writes

The ingest does not render pages and does not describe figures.

- **No page images.** `book/pages/pNNN.png` is gone. The viewer renders the page
  it needs, at whatever dpi it likes, exactly as `viewer/pages.py` already does.
- **No figure descriptions and no `figures/` directory.** There are no figures in
  this book, measured rather than assumed: 458 drawing paths, all of them filled
  rectangles — 430 grey code-block bands at 0.941 fill and 28 white page
  backgrounds. No lines, no curves, no placed images. A chart needs one of those.
  See `book/report/shapes.json` for the census, per page.

## What the ingest does write, for you

`book/pages/pNNN.json` carries, per page:

- `size_pt` — the page size in PDF points;
- `words[]` — every word, with `index`, `text`, `bbox`, `block`, `line`;
- `lines[]` — the words that share a line, with the index range and the union box;
- `code_blocks[]` — the shading rectangles behind code, as boxes.

Coordinates are PDF points, origin top left, x right, y down. To put a box on a
rendered page: `px = pt * dpi / 72`. `viewer/anchor.py` reads the same words
straight from the PDF and sorts them by `(block, line, word)`; the ingest sorts
identically before numbering, so a word index means the same thing on both sides.
PyMuPDF's raw order already agreed with that sort on all 28 pages, but both sides
now sort explicitly rather than relying on it.

`book/pages/pNNN.json` does not carry `dpi`, `scale`, `size_px` or `image`.
Those described a page image the ingest no longer makes.
