"""bverify — check a music book's claims by computation, never by opinion.

The book teaches music theory through Perl. Its claims are of a few kinds: an
interval is so many semitones, this scale spells these notes, this code prints
that, this MIDI file carries these note numbers. Each of those is decidable by a
computation or a library lookup, and that is the whole point of this package.

A claim is a record. A verdict comes from a verifier that computes or looks the
answer up, and every verdict carries the computation that produced it. A claim
whose truth cannot be computed here is reported as unverifiable with the reason,
never as fine.

Nothing in this package writes to the book. It reads the PDF, runs the book's
own Perl in a scratch directory, and prints findings.
"""

__version__ = "0.1.0"
