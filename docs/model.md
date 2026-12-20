# The professional model, and what we keep of it

Chris asked for this to be based on the software professional book editors
actually use. This is what that work looks like, and which parts we are keeping.

## The stages

Editing a book is not one job. The trade splits it, and the split matters because
each stage produces a different kind of mark on the page (Reedsy, "Types of
Editing"):

1. **Editorial assessment**: a report, not marks, a letter about the book's
   strengths, weaknesses and direction.
2. **Developmental editing**: margin edits and comments about plot, structure
   and pacing, plus a summary letter.
3. **Copy editing**: line-level edits for grammar, spelling, punctuation,
   consistency and clarity, with the *Chicago Manual of Style* as the default
   authority.
4. **Proofreading**: the last pass, small errors only, on a typeset proof.
5. **Fact-checking**: for nonfiction, the accuracy of every figure and claim.

We are doing stages 3 and 4 on a technical book, which means a fourth concern
sits alongside Chicago: the code. Perl module names, CPAN distributions, acronyms
like MIDI and UDP, and the difference between `real-time` and `realtime` are all
copyedit decisions here, and they are the ones a technical book is judged on.

## The two artifacts

**Track Changes.** The edit travels *inside* the manuscript as marks over the
real text, each one a proposal with an author and a decision. Nothing is applied
until it is accepted, and the original words stay recoverable at the exact place
they were. Every word processor in the trade works this way, which is why an
editor can be handed a `.docx` and hand it back without a second document to
reconcile.

**The style sheet.** A per-book document the copyeditor builds *while* editing,
recording every ruling so the same decision lands the same way on page 300 as on
page 3 (KN Editorial; Carolina VonKampen). Typical entries are spellings and
hyphenations that have two accepted forms, capitalisation, punctuation choices
(Oxford comma, dash style, quote style), and proper nouns. VonKampen's category
list (Words, Punctuation, Places, People, Timeline, Miscellaneous, plus the
house style manual) is the shape we follow. For this book the Words category
carries the technical vocabulary, which is where consistency is hardest and
matters most.

The style sheet is the reason a long book can be edited at all by someone
reading it once. A ruling is made once and enforced everywhere, instead of
re-decided at each encounter.

## What we keep

- **Anchored proposals.** Every edit names a real span of words on a real page
  and carries the original text at that span. It is never a free-text note. An
  edit that cannot be anchored is a failure to report.
- **A proposal and a decision.** An edit is proposed, then accepted or rejected.
  The original text stays recoverable, so a rejected edit costs nothing.
- **A category and a reason.** The category is what kind of edit it is; the
  reason is one sentence saying why. This is what makes a stack of edits
  reviewable in batches instead of one at a time.
- **A record says what kind of thing it is, and argues it.** The category is what
  the finding is about. The class is what it is worth, and it sits on the record
  with the sentence that argues it. Whether a given line is a defect or our own
  taste is an editor's call about a sentence, so it is written down per record
  rather than decided by a list inside a program. A record we would not put to the
  author keeps its class, its standing and the reason it was set down, because
  demoting a record is a decision and deleting it hides the decision.
- **The page as it appears.** Marks are drawn over the page rendered from the
  PDF, in the book's own type and layout, so what is being reviewed is what the
  reader will see. This is the part Word cannot do for a PDF, and the reason the
  ingest keeps word positions.
- **A style sheet.** Written during the edit, one ruling per entry, and the
  authority an edit cites when it enforces consistency.

## What we leave out

We are editing one book, so we take the simplest form of each thing:

- No authorship and no merge. One editor, one pass at a time.
- No comment threads. A query is a change record with status `queried` and a
  reason; there is no reply tree.
- No track-changes round trip to Word. The change records are the record.
- No developmental-stage markup. The book is written; we copyedit and proof it.
- No house style guide beyond Chicago. The style sheet is the whole authority.

## Sources

- Reedsy, *Types of Editing: A Breakdown for Writers*:
  https://reedsy.com/blog/guide/editing/
- KN Editorial, *What is a style sheet? And why do copyeditors love them so
  much?*: https://kneditorial.com/2024/09/27/what-is-a-style-sheet-and-why-do-copyeditors-love-them-so-much/
- Carolina VonKampen, *Everything Authors Need to Know About a Style Sheet*:
  https://carolinavonkampen.com/style-sheet/
