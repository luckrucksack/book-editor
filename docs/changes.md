# The change record: what the ingest guarantees

The change-record schema itself is `docs/change-record-schema.md`, written and
owned by the workstream that built the verification engine. The viewer implements
it in `viewer/model.py`. This file does not restate it, because two documents that
disagree about a format are worse than one.

What belongs here is the part the ingest is responsible for.

## The ingest's guarantee

**Every change record can be resolved to a real span of words on a real page.**

That is the whole contract. The ingest writes, per page, every word with the box it
occupies and the ordinal it holds in reading order, plus the lines the words fall
on. A record names a page and a range of word ordinals; the geometry it needs is
already on disk. `docs/anchors.md` is the format.

## The rule that follows from it

**A change that cannot be anchored to a real span on the page is a failure to
report, not a note to keep.**

Check it, do not assume it:

```
./bin/bedit span --page 9 --words 12-18
```

That resolves the anchor against the stored word grid. If the span runs off the
end of the page, or backwards, it exits non-zero with the reason. A record whose
anchor does not resolve is a defect in the record, and the fix is to re-anchor it
or drop it, never to keep it as prose.

The same check catches a record that has gone stale: resolve the anchor again and
compare the result against the words the record quotes. If they differ, the page it
was written against is not the page in front of you.

## Why the pin matters

`report/ingest.json` and `report/shapes.json` both record the `sha256` of the file
the word ordinals belong to. A word index is meaningless against a different file.
The schema carries the same digest per submission for the same reason: a submission
anchored against one revision of the manuscript and applied to another points at
the wrong words, and it does so silently.

Current book: 28 pages, sha256
`e9847d2754f41650bf5ec595432b70da4f4a273b500346df0faa5b0fc1e95321`.

## The style sheet

A style sheet is the artifact that keeps a long book internally consistent: one
ruling per entry, made once and enforced everywhere, instead of the same decision
being re-made at each encounter. `docs/model.md` describes where it comes from in
the trade. The viewer owns the file and its format (`book/review/stylesheet.json`,
built by `viewer/consistency.py`).

The ingest's part is that a consistency edit is still an edit: it carries a page, a
span, a reason and a category like any other, and it resolves like any other.
