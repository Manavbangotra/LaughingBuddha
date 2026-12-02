---
id: fm-how-to-read
status: final
---

## Who this book is for

The book is written with one reader in mind. You have some basic programming
experience. You have little or no formal training in machine learning. And you
want to reach the level of a professional AI engineer, and then be able to read
research papers. The book assumes you are willing to learn Python. It also
assumes you will work through the mathematics rather than around it.

Several other kinds of reader will find the book useful too. They should not
all read it the same way. The table below shows where each kind of reader
should start.

{#tbl:reader-paths caption="Reading paths by starting point. Every path ends in the same place; they differ in where they begin and what they skim."}

| If you are | Start at | Skim | Do not skip |
|---|---|---|---|
| New to the field entirely | Part I | Nothing yet | Parts I–VI in order |
| Comfortable with Python and statistics, new to ML | Part IV | Parts I–III as reference | Part VI, then Part VII |
| An ML engineer new to language models | Part VII | Parts I–V | Parts VII–X in order |
| Already building with LLM APIs | Part VII | Parts I–VI | Parts VII, X, XII, XVII, XXV |
| Building RAG or agent systems in production | Part XI | Parts I–VI | Parts XI–XII, XVII–XIX, XXII–XXVI |
| Preparing for interviews | Part IV | — | The Interview Questions section of every chapter |
| Moving toward research | Part VII | Parts II–III | Parts IX, XVI, XXVIII and the bibliography |

In plain words: every path ends in the same place. The paths differ only in
where you begin and which parts you can read quickly.

One instruction applies to everyone: do not skip Part VII. Almost everything
after it builds on the material in those ten chapters. It is either a variation
on that material, an extension of it, or a reaction to it.

## Chapter structure

Every chapter follows a fixed template, a set list of sections in a set order.
This lets the book work both as a course you read from start to finish and as a
reference you dip into. Once you know the template, you know where to look.

Chapters in Parts I–V use a **focused** template with twelve sections. Chapters
in Parts VI–XXVIII use a **full** template with twenty-one sections. The full
template adds sections on:

- how the thing works inside (internal mechanics);
- what matters when you run it for real users (production considerations);
- how it goes wrong (failure modes);
- other approaches you could use instead (alternatives);
- how to measure whether it works (evaluation);
- where current research is taking it (research-level extensions);
- interview questions and research questions.

The order of the sections is chosen on purpose. *Intuitive Explanation* comes
before *Formal Explanation*. That is because a rough picture you can later make
exact is more useful than a definition you cannot picture at all. *Failure
Modes* comes after *Production Considerations*. That is because you cannot spot
a way things go wrong until you have a picture of how they normally run.
*Connection to Previous Chapters* exists because the most common way to
misunderstand this field is to learn its parts separately, without seeing how
they fit together.

For your first few chapters, read every section of the template. After that,
read what you need. But always read *Common Mistakes* and *Failure Modes*, even
when you are in a hurry. Those sections hold exactly what the tutorials leave
out.

## Callouts

Callouts are short boxes set apart from the main text. Each kind has a label
that tells you what it is for:

> NOTE: Extra detail, background, or a link between ideas worth spelling out.
> Safe to skim the first time you read a chapter.

> IMPORTANT: A point that is easy to get wrong, and costly when you do. Do not
> skim these.

> WARNING: A real danger. This could be a security problem, a bug that quietly
> damages your data without any error, a way to run up a large bill, or a
> result that does not mean what it seems to mean.

> PRODUCTION TIP: Something you only notice once a system is serving real
> users.

> RESEARCH NOTE: Where current research stands, including places where
> researchers disagree with each other.

> MATH NOTE: A step in a derivation, a subtle point about notation, or an
> intuition about why an equation looks the way it does.

> HISTORY: How an idea came about. Knowing that is often the fastest way to see
> why the idea looks the way it does.

## Maturity labels

Any claim tied to a specific technology carries a label. The label tells you
how much you can trust it:

- {{maturity:ESTABLISHED}} — independent groups have reproduced it over years.
  You can safely build on it.
- {{maturity:MATURE}} — widely used in real systems and well understood. Its
  limits are known.
- {{maturity:EMERGING}} — real and working, but the standard way of doing it is
  still changing.
- {{maturity:EXPERIMENTAL}} — promising results, but few independent groups
  have repeated them.
- {{maturity:RESEARCH FRONTIER}} — an open problem. Treat any claim as
  temporary.

These labels are judgements, and they will go out of date. If a section's label
disagrees with your own experience, trust your experience and check when the
section was written.

## Code

Every code listing carries a verification tier. The tier tells you how
thoroughly the code was checked.

**Tier A** listings were actually run. They run on an ordinary CPU, using the
software packages listed in the repository. The build runs them again each
time. If a listing stops working, the build fails.

**Tier B** listings need something an ordinary laptop does not have: a GPU, an
API key, network access, or model weights (the learned numbers inside a model)
too large to run locally. These listings are checked for correct syntax and
for imports that can be found. A person also reviews them by hand. The text
marks them as *not executed locally*. This is an honest limit, not a mistake.
The book would rather tell you which code was run than suggest that all of it
was.

**Tier C** listings are short fragments, a few lines that make a point in
context. They are marked as not standalone, meaning they will not run on their
own.

Important algorithms are built from scratch before any library is used. The
from-scratch version is not a toy for its own sake. It is the version you can
open up and put a print statement inside, so you can watch what it does.

## Mathematics

The mathematics is not decoration, and you cannot skip it. But the book does
not assume you already know it either. Part I teaches exactly the mathematics
the rest of the book uses, starting from the notation.

Every equation explains its symbols. The notation appendix lists every symbol
in the book with its fixed meaning. Those meanings stay the same from one part
to the next. Research papers often use a different convention. A common example
is whether each token (a piece of text) is stored as a row or as a column of a
matrix. When a paper does this, the chapter says so clearly. It never switches
convention without telling you.

If a derivation beats you, keep reading and come back to it later. Almost every
derivation in the book is used later in a concrete example. That example often
makes the derivation seem obvious when you look back.

## Exercises, and the honest way to use them

Each chapter ends with exercises. They range from beginner level up to
implementation level, where you write working code. There are also interview
questions and research questions. Each part ends with a knowledge check, a
practical assignment, and an advanced challenge.

The implementation exercises are the ones that matter most. Take
backpropagation, the method a network uses to work out how to improve itself.
Reading about it gives you a comfortable feeling that you understand it. That
feeling lasts until you try to write the code. Then you find out which parts
you really understood. Finding that out is the whole point.

## Pace

Suppose you study two chapters a week. That is a realistic pace if you are
doing this alongside a job. At that pace the book takes about two years. If you
study one part a month, it takes a little over two years, including the
projects.

Do not treat either number as a target. The projects are worth more than the
chapters. Imagine one reader spends three weeks building the RAG system (a
system that looks up documents and then answers using them) properly. Another
reads six chapters in the same three weeks. The first reader has learned more.
