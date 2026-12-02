# Plain-language edition — style guide

This folder holds the plain-language edition of *Machines That Learn and Act*.
Each file here replaces the file with the same path under `src/` when the book
is built with `EDITION=simple` (`make html-simple`, `make check-simple`). Files
not rewritten yet fall back to the original, so the edition always builds whole.

The goal: **the same book, the same depth, in words an 18-year-old can follow.**
We simplify the *language*, never the *content*. Nothing is cut; the hard ideas
stay, they just get explained better.

## The reader

An 18-year-old who has finished school maths (algebra, a little calculus
notation, basic probability) and has written a little Python. Smart and willing,
but has never studied machine learning, never read a research paper, and does
not know the field's shorthand.

## How to write

1. **Short sentences.** Aim for an average of 15–20 words. One idea per
   sentence. If a sentence has a semicolon, a dash-clause and a parenthesis,
   split it.
2. **Plain words first.** Prefer *use* to *utilise*, *show* to *demonstrate*,
   *so* to *therefore*, *about* to *on the order of*, *split* to *allocation*
   (when the meaning is the same). Avoid academic filler: *routinely*,
   *deliberately*, *instrument*, *manufacture*, *notwithstanding*, *a fortiori*.
3. **Talk to the reader.** Use "you" and active voice. "You multiply the
   matrix by the vector", not "the matrix is multiplied by the vector".
4. **Explain every term the first time it appears in a chapter.** Keep the real
   technical word — the reader will meet it everywhere — but follow it with a
   plain explanation: "the *irreducible loss* — the part of the error no model,
   however big, can ever remove".
5. **Unpack dense claims.** After a sentence packed with numbers or jargon, add
   an "In plain words: …" sentence, or an everyday analogy (money, cooking,
   sport, school, phones). Say what a number *means*: not just "13.7×" but
   "13.7 times as expensive — like paying for fourteen meals and eating one".
6. **Build up, don't jump.** If a paragraph relies on an idea from earlier,
   remind the reader of it in half a sentence.
7. **Keep the tone warm and direct**, not childish. No slang, no emoji, no
   "super easy!". The reader is an adult who is new to the subject.
8. **Learning objectives, summaries and exercises** get the same treatment:
   short, concrete, one task per line.

## What must never change

These are checked by the build (`make check-simple`, `make numbers-simple`) and
by the invariant check below. Copy them **byte for byte**:

- The YAML frontmatter block (`id`, `requires`, `provides`, `citations`, …).
- Every `##` and `###` heading, its number, and the order of sections.
- All maths: `$…$` inline and `$$…$$` display blocks.
- All fenced blocks: code listings (including `{tier=A …}` tags), program output
  blocks, Mermaid diagrams. Not one character inside a fence changes.
- All macros: `{{ch:…}}`, `{{eq:…}}`, `{{cite:…}}`, `{{term:…}}`, `{{fig:…}}`
  and any other `{{…}}`. Each must appear at least as many times as in the
  original (you may repeat one, never drop one).
- Every number quoted in prose. You may *explain* a number; never round it,
  restate it differently, or drop it.
- Tables keep their rows, columns and values. You may reword header text or
  the plain-English cells.

## Length

Never go below the tier floor (focused chapters 2,600 words, full chapters
4,200 words — `gate_depth` in `tools/check.py`). Plain language usually adds
words, because it explains more. That is fine. Aim for roughly 100–130% of the
original prose length.

## Before / after

> **Original:** A scaling law is the only quantitative planning instrument
> this field has for spending very large amounts of money, and it is routinely
> read as something it is not.
>
> **Plain:** Training a big AI model can cost millions. A *scaling law* is the
> only tool the field has for planning that spending with numbers. It is also
> often misunderstood. People read it as something it is not.
