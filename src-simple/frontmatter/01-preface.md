---
id: fm-preface
status: final
---

## Why this book exists

There is plenty of material about artificial intelligence. There is very little
that explains how it actually works.

The two most common kinds of material both let you down if you want to build
things. The first is the tutorial. It says: here is a library, here are twelve
lines of code that call it, here is a result. That turns you into someone who
can put systems together from parts you cannot reason about. The moment a part
behaves in a way you did not expect, you are stuck. In this field, parts behave
unexpectedly all the time.

The second kind is the research paper. Papers are careful and correct. But they
are written for people who already know the last twenty years of work around
the topic. If you do not have that background, a paper gives you almost
nothing.

This book tries to fill the gap between the two. It aims to be careful enough
that you can read research papers afterwards. It aims to be practical enough
that you can build and ship real systems. And it aims to be complete enough
that you do not need a third source to fill in what the other two leave out.

## What "understanding" means here

This field is full of what you might call *plausible explanations*. A plausible
explanation is easy to remember and roughly right in outline. But it is useless
the moment you need to predict what a system will actually do.

Here is an example: "Attention lets the model focus on relevant parts of the
input." That sentence is not wrong. But it will not tell you several things you
will need to know:

- why the scores are divided by the square root of the key dimension (the
  length of one of the vectors involved);
- why long inputs make the model worse in the particular way they do;
- why the KV cache (the memory a model keeps of what it has already read) is
  the thing that limits how cheaply you can run it for users;
- what to change when your search system finds the right documents and the
  model still gives the wrong answer.

So this book holds itself to one test. After you read a chapter, you should be
able to predict how the thing behaves in a situation the chapter did not
describe. To do that you need three things: how it works, the mathematics
behind how it works, and what both mean for engineering. Where a derivation
(a step-by-step working out) is needed, you will find it here. Where the honest
answer is that nobody in the field knows yet, the book says so. It does not
make up a satisfying story instead.

## What is permanent and what is not

Most of what is exciting about AI right now will be out of date within a few
years. Almost none of what is *fundamental* will be.

Some things go out of date fast: the names of specific models, the details of
how a software framework is called, benchmark rankings, how much text a model
can read at once, and which company's product is best. Other things last:
attention, optimisation (how models are improved step by step), learning good
representations of data, retrieval (finding the right information), how to
measure whether a system works, running models across many machines, and how
to design systems that act on their own. This book is built so that the lasting
material does the heavy lifting. Anything tied to a particular moment is kept
apart in clearly marked sections. Those sections can be swapped out later
without breaking the argument around them.

That is also why you will see maturity labels throughout the book. Some
techniques have been tested and repeated by independent groups for ten years.
Others come from a draft paper published a few months ago. Both are worth
knowing about. But it would be dishonest to describe them with the same
confidence, so the labels tell you which is which.

## What this book will not do

It will not tell you that AI is changing everything. It will tell you what
changed, why it changed, how the change works, and what that means for the
people building systems.

It will not pretend the field is more settled than it is. Several areas in this
book are genuinely unsolved. These include making agents reliable, measuring
the quality of open-ended writing, mechanistic interpretability (working out
what is happening inside a model), and getting systems to work on their own
over long stretches of time. Chapters on these subjects explain where the
debate currently stands. They do not invent a conclusion that does not exist.

It will not treat frameworks as the main subject. Frameworks do appear, because
you will use them, and pretending otherwise would be silly. But every important
algorithm is first built from scratch, before any library is called. The reason
is simple: you cannot fix a tool that hides its workings if you have never seen
what is inside it.

## How the book was built

The book is written in Markdown, a simple text format. An automated set of
tests checks it. A build pipeline in the repository then turns it into HTML web
pages and a PDF.

The checks exist for a reason. A book this long, written over many months, will
slowly drift into mistakes unless something stops it. Here is what the checks
do:

- Every chapter lists the ideas it needs and the ideas it teaches. The build
  stops if a chapter depends on an idea that only comes later. It also stops if
  the chain of dependencies loops back on itself.
- Every label for an equation, figure and table is checked across the whole
  book. So a broken cross-reference stops the build. It never reaches you.
- Every glossary term has exactly one definition, and the glossary at the back
  is generated from those definitions.
- Every citation is checked against the bibliography. Every bibliography entry
  records the original source it was checked against, and the date of that
  check. If a citation has not been checked, it is printed as **UNVERIFIED** in
  the text. It is not quietly trusted.
- Code listings are pulled out into real files and run, wherever the hardware
  allows.

None of this makes the book correct. What it does is rule out one particular
set of errors that would otherwise be very likely.
