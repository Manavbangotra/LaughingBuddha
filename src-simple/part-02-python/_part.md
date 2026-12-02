---
id: part-02-intro
status: final
---

## What this part is for

Python is the main language of machine learning. It got there because of
history, not because it is the best tool on technical grounds. It is slow. It
is *dynamically typed*, which means it only checks what kind of value a
variable holds while the program runs, not before. And its support for doing
several things at once (its *concurrency* story) is awkward.

So why did it win? Because other people built great tools for it early.
NumPy {{cite:harris2020}} gave it a fast array, a grid of numbers you can
work on all at once. pandas {{cite:mckinney2010}} gave it a dataframe, a table
with named columns like a spreadsheet. Matplotlib {{cite:hunter2007}} gave it
plots. By the time deep learning arrived, all of these tools were already in
place, and people kept using them.

That history explains how this part is organised. The Python you need for AI
work is not general-purpose Python. It is a special dialect. In it, the
language itself is mostly *glue*: short code that connects things together.
The real work happens inside *compiled libraries*, fast code written in C that
you control from Python. So learning to write fast Python for this field is
mostly learning *not* to write Python. You express the computation as array
operations that run in C. You avoid writing loops that run step by step in the
*interpreter*, the slow program that reads and runs your Python line by line.

There are eight chapters. They are written for a reader who can already
program a little.

## What is here

- **Chapters 13–15** — the language and the environment. You get enough
  Python to be fluent. You learn the parts of its *object model* (how Python
  stores and shares values) that surprise people. And you learn how to set up
  a project that will still install correctly in a year.
- **Chapters 16–18** — the numerical stack. These are NumPy, pandas and
  Matplotlib. You will use these three libraries every day for the rest of the
  book.
- **Chapters 19–20** — getting data in and out of your program. Then the
  engineering habits that turn a one-off script into a reliable system.

```mermaid {#fig:part2-deps caption="Dependencies within Part II. NumPy is the hinge: pandas is built on it, Matplotlib consumes it, and every framework from Part VI onward speaks its array interface."}
graph LR
  C13[13 · Fundamentals] --> C14[14 · Functions & classes]
  C14 --> C15[15 · Environments]
  C13 --> C16[16 · NumPy]
  C16 --> C17[17 · pandas]
  C16 --> C18[18 · Visualization]
  C17 --> C18
  C14 --> C19[19 · Files, APIs, SQL]
  C17 --> C19
  C15 --> C20[20 · Engineering]
  C14 --> C20
  C16 --> C20
```

If you already write Python as your job, still read {{ch:py-numpy}} carefully.
The material on *views versus copies* and on *broadcasting* is where
experienced programmers most often hold wrong ideas with full confidence.
(A view shares memory with another array; a copy does not. Broadcasting is how
NumPy combines arrays of different shapes.) After that, skim the rest. Come
back to {{ch:py-environments}} when you set up your first project.

## What this part deliberately does not cover

Metaclasses, descriptors, the full method resolution order, and most of
Python's deeper object protocol. These are advanced features that control how
classes and attributes work under the hood. They are interesting. But nothing
in the remaining twenty-six parts of the book needs them, so we skip them.

Four competing package managers. A *package manager* is the tool that installs
libraries for you. {{ch:py-environments}} teaches the ideas behind all of them:
*isolation* (keeping each project's libraries separate), *resolution* (finding
versions that work together) and *locking* (writing down the exact versions
used). Then it teaches one modern toolchain in detail. The others are named in
a comparison table.

Python 2. It has been dead since 2020.

Web frameworks, beyond what {{part:22}} needs. FastAPI, a tool for building
web services, appears there, in context. It shows up once there is a system
worth serving to other people.

## A note on how fast this material moves

Part I, the mathematics, is permanent. Part II is not. That difference is
worth saying plainly.

Most Python-for-data books have had several editions. Between the first
edition and today, the recommended way to manage a project has changed at
least three times. The current answer has three pieces. First, a
`pyproject.toml` *manifest*, a file that lists what your project needs.
Second, a *lock file*, which records the exact versions installed. Third, a
single fast *resolver*, the tool that works out which versions fit together.
This answer is better than what came before. It will also be replaced one day.

So this part is written so that the lasting ideas carry the weight. Some
questions have answers that will not change. What is a *virtual environment*
(a private, separate set of installed libraries for one project)? Why is
*dependency resolution* (choosing compatible versions) hard? Why is a lock file
not the same as a list of requirements? What does *vectorisation* (doing a
whole array in one operation instead of a loop) gain you, and why? What does a
view share with the array it came from? None of that will change.

Specific tools are labelled with how mature they are. They are kept inside
clearly marked sections. When the tools change again, you can swap out those
sections without touching anything around them. Think of it like a phone with
a replaceable battery: the phone lasts, the battery gets swapped.

> NOTE: All code in this part was executed on Python 3.12 with NumPy 2.2,
> pandas 2.2 and Matplotlib 3.10, the versions pinned in the repository.
> "Pinned" means those exact versions are fixed in the project's files. The
> current stable Python at the time of writing is 3.14. Nothing here depends on
> a feature newer than 3.10, so the listings run on any supported version.

## What you should be able to do at the end

Read and write natural, idiomatic Python without being surprised by
*mutability* (values that change in place) or *aliasing* (two names for the
same value). Set up a project whose environment someone else can rebuild
exactly. Replace a loop over a million elements with one array expression, and
explain why it is faster. Predict whether an operation returns a view or a copy.
Load, clean, join and summarise a real dataset in pandas without damaging it.
Make a figure that tells the reader something, not one that only decorates.
Read a JSON API (a web service that answers in a simple text format) and a SQL
database safely. Write a test that catches a *regression* (a bug that breaks
something that used to work), a log line that helps at three in the morning,
and a *profile* that shows where the time really went.

The assignment at the end of this part uses all of it at once.
