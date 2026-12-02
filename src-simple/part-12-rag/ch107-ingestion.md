---
id: rag-ingestion
number: 107
part: XII
tier: full
status: draft
requires: [rag-why, nlp-preprocessing, emb-what-they-are, ds-cleaning]
provides: [document-parsing, layout-analysis, reading-order, table-extraction,
           ingestion-loss-rate, ocr-pipeline, document-deduplication,
           ingestion-observability]
citations: [lewis2020rag, gao2023ragsurvey, lee2022dedup, thakur2021beir]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Explain why pulling text out of a PDF is genuinely hard, not just fiddly, and
  predict which documents will break.
- Build and measure *reading-order recovery* for pages laid out in several
  columns. Reading order is the order a human would read the text in.
- Choose how to turn a table into text (*table serialisation*) by measuring what
  survives, not by personal taste.
- Define and track the **ingestion loss rate**: the share of a document's content
  that never makes it into the search index. No retrieval dashboard shows this
  number.
- Design a pipeline whose failures are visible instead of silent.

## 2. Why This Matters

{{ch:rag-why}} listed four stages where a question can be lost. This chapter is
about the first one: *ingestion*, loading documents into the system. It is the
least written about. And in systems with many documents, it loses more answers
than the other three stages put together.

The reason is a basic mismatch. **A PDF does not contain a document. It contains
instructions for drawing one.** It holds *glyphs* (the shapes of characters) at
positions on the page. It has no idea of a paragraph, a column, a table, or the
order to read things in. Each of those has to be *guessed* from the layout, and
every guess is a chance to be wrong. Here is what goes wrong in practice:

- A table becomes a stream of numbers with no link to their headers.
- A two-column page gets mixed up into alternating half-sentences from each
  column.
- A footer that repeats on every page shows up in the middle of every chunk.

None of this shows up in a retrieval metric, because **the content never reached
the index to be retrieved.** Recall@$k$ (the share of questions whose right
document is in the top results) is computed only over what was indexed. So a
document ruined at ingestion is invisible to every dashboard further down the
line. Meanwhile, the team spends its time tuning the retriever. In plain words:
it is like grading a librarian on finding books, when half the books were never
put on the shelves.

{{maturity:MATURE}} The techniques are old and well understood in the research on
document analysis. {{maturity:EMERGING}} *Vision-language models* (models that
read images as well as text) are starting to replace rule-based extraction as
parsers. Their costs are still changing.

## 3. Prerequisites

You will use ideas from these chapters:

- {{ch:rag-why}} for the four stages.
- {{ch:nlp-preprocessing}} for tokenisation (splitting text into tokens) and text
  normalisation (cleaning text into a standard form).
- {{ch:emb-what-they-are}} for what the embedder will do with the text you
  produce.
- {{ch:ds-cleaning}} for the habits of checking data quality, which this chapter
  applies to documents.

## 4. Intuitive Explanation

### What a PDF actually is

This is the most useful fact in the chapter. A PDF is a **page description
language**: a list of operations that place glyphs at positions on a blank page.
It says *"draw the character 'T' at (72, 690) in 11pt Times"*, and it says that
kind of thing several thousand times per page.

It does not say:

- where a paragraph starts or ends;
- that these two blocks are columns and should be read one after the other;
- that this grid of numbers is a table, or which header each cell belongs to;
- that this line at the bottom of every page is a footer and not content;
- what order any of it should be read in.

**The extractor has to guess all of that from the geometry**, the positions on
the page. And every extractor guesses differently. That is why the same document
produces different text from three different libraries. It is also why "PDF
parsing" is a whole research area, not a small helper function.

The word processor that made the PDF knew all of this structure, and threw it
away. That is not a bug in PDF. PDF was designed to make pages *look* identical
everywhere, and it does that perfectly. Extraction means running that process
backwards. In plain words: it is like being handed a photo of a cake and asked
for the recipe.

### The failure that looks like a retrieval problem

Here is the whole chapter in one example.

A financial report contains a table. The rows are quarters, the columns are
business units, and the cells are revenue figures. A naive extractor produces:

```text
Q1 Q2 Q3 Q4 North America 4.2 4.8 5.1 5.6 EMEA 3.1 3.0 3.4 3.9
```

Every number is there. **But the link between each number and its headers is
gone.** No embedding, chunk size or reranker can bring it back, because the
information is simply not in the text. Suppose someone asks "what was EMEA revenue
in Q3?". A perfect retriever returns this chunk. A perfect model then reads `3.4`
— or `3.0`, or `5.1` — and has no way to tell which is right.

The answer is not in the index. The bug sits four stages upstream of where
people will go looking for it.

### Ingestion loss rate

This chapter exists to introduce one metric, because almost nobody computes it:

> **What fraction of the source content reached the index in a usable form?**

For a clean collection of web pages (HTML), it is close to 100%. For scanned
PDFs with tables, it is often much lower. You can find the number in an afternoon
by sampling documents and checking them. **Until you have it, you do not know
whether your RAG system has a retrieval problem or a parsing problem.** Those two
problems have nothing in common, and neither do their fixes.

## 5. Formal Explanation

### 5.1 The pipeline

$$ \text{source} \xrightarrow{\ \text{extract}\ } \text{spans} \xrightarrow{\ \text{layout}\ } \text{blocks} \xrightarrow{\ \text{order}\ } \text{reading order} \xrightarrow{\ \text{normalise}\ } \text{text} $$ (eq:ingestion-pipeline)

That is four separate guesses, and each can fail on its own. Most libraries roll
them into one function call. That is convenient, but it is also why failures are
hard to pin down to one step.

### 5.2 Reading order

A page is a set of text *spans*, small runs of text, each written
$s_i = (x_i, y_i, w_i, h_i, \text{text}_i)$: its position, width, height and
text. The extractor must produce a *permutation* $\pi$, an ordering of the spans,
that gives the reading order.

The naive rule is: sort by $y$ (top to bottom), then by $x$ (left to right). This
is correct for text in a single column. It is **wrong for every layout with
several columns**, because it mixes the columns together line by line:

$$ \pi_{\text{naive}} = \operatorname{arg\,sort}_i \big(\lfloor y_i / h \rfloor,\; x_i\big) $$ (eq:naive-reading-order)

To handle this correctly, you must *segment first*: find where the columns are,
then order the text within each column. A simple detector that works uses the
*projection profile*. This is a histogram showing how much text covers each
horizontal position along $x$. You cut the page wherever there is a long gap:

$$ g(x) = \sum_i \Ind\big[x \in [x_i, x_i + w_i]\big], \qquad \text{cut where } g(x) = 0 \text{ over a run} > \delta $$ (eq:projection-profile)

In plain words: picture squashing all the text on the page straight down onto
the bottom edge. Where the columns are, the ink piles up. Between columns, there
is a strip with no ink. That empty strip is where you cut. This is a technique
from the 1970s, and it works. {{sec:9-practical-example}} builds it and measures
what it recovers.

### 5.3 Measuring reading order

Since $\pi$ is a permutation, you can compare it with the true order $\pi^{*}$.
*Kendall tau*, a standard measure of how similar two orderings are, is the
obvious choice. It is **the wrong one**, for the reason {{ch:emb-hybrid}} gave
about rank correlation. Its value is dominated by pairs of spans that are far
apart, and nobody cares about those. What matters is whether text that was next
to each other stayed next to each other:

$$ \text{adjacency}(\pi) = \frac{1}{n-1}\big|\{\,i : \pi \text{ places } \pi^{*}_{i+1} \text{ immediately after } \pi^{*}_i\,\}\big| $$ (eq:reading-order-adjacency)

**This is the right metric because chunking depends on it.** A chunk is an
unbroken window of the extracted text stream. So broken neighbours are exactly
what put unrelated text into one chunk.

### 5.4 Ingestion loss, formally

Let $U(d)$ be the *usable* content of document $d$: the facts a human reader
could get from it. Let $\hat{U}(d)$ be the part that survives ingestion:

$$ \text{loss} = 1 - \frac{1}{|D|}\sum_{d \in D} \frac{|\hat{U}(d) \cap U(d)|}{|U(d)|} $$ (eq:ingestion-loss)

You cannot compute this directly, but sampling gives a good estimate. Take 30
documents. Write down the questions each one should answer. Then check whether
the extracted text contains each answer. **Thirty documents is enough to tell 5%
loss apart from 30% loss**, and that is the decision you need to make. In plain
words: you do not need a precise number. You need to know whether you are losing
a little or a lot.

> **PRODUCTION TIP:** Do this before building anything else in the pipeline. It
> takes a morning and it determines whether the next month is spent on parsing or
> on retrieval. Teams that skip it spend the month on retrieval regardless of the
> answer.

### 5.5 Table serialisation

Think of a table as a function. You give it a (row key, column key) pair, and it
gives you back a cell. When you turn the table into text (*serialise* it), you
must keep enough information that this function can still be recovered:

$$ \text{recoverable} \iff \exists \text{ a span of the text from which } (r, c) \mapsto v \text{ can be read} $$ (eq:table-recoverability)

Naive flattening fails this test. These options pass it:

| Serialisation | Preserves | Cost |
|---|---|---|
| flattened text | nothing | smallest |
| markdown / HTML table | full structure | moderate; needs the model to parse it |
| one sentence per cell | full structure, locally | largest, by a lot |
| row-wise records | row-level structure | moderate |

**One sentence per cell**, such as *"For EMEA in Q3, revenue was 3.4."*, is
wordy. But it wins on retrieval. Each cell can be found on its own, and the model
needs no table-reading skill when it writes the answer.
{{sec:9-practical-example}} measures the difference, and it is not small.

## 6. Mathematical Foundation

### 6.1 Why the loss is invisible downstream

Here is the formal argument for tracking ingestion at all. Retrieval recall is
measured over the index:

$$ \text{recall@}k = \Prob\big[\,z^{*} \in \text{top-}k \given z^{*} \in \mathcal{I}\,\big] $$ (eq:conditional-recall)

That number assumes the answer is *in the index* to begin with. The number that
actually matters makes no such assumption:

$$ \Prob[z^{*} \in \text{top-}k] = \underbrace{\Prob[z^{*} \in \mathcal{I}]}_{1 - \text{ingestion loss}} \times \text{recall@}k $$ (eq:true-recall)

**Every retrieval dashboard reports the second factor and calls it recall.**
Take a system with 0.90 measured recall and 30% ingestion loss. Its true recall
is 0.63, which is 0.70 × 0.90. In plain words: the dashboard says nine out of ten
questions find their document, but really only about six out of ten do. No amount
of work on the retriever moves the first factor. {{eq:true-recall}} is the reason
this chapter comes before the retrieval chapters.

### 6.2 The cost of parsing well

There are three tiers of parser. Here is roughly the cost structure that decides
between them:

$$ C_{\text{rule}} \approx 10^{-5}\,\text{\$/page}, \qquad C_{\text{specialist}} \approx 10^{-2}\,\text{\$/page}, \qquad C_{\text{VLM}} \approx 10^{-2}\text{--}10^{-1}\,\text{\$/page} $$ (eq:parsing-cost-tiers)

That is a gap of three to four orders of magnitude: the best tier costs a
thousand to ten thousand times as much as the cheapest. That sounds decisive
until you compare it with the alternative. Parsing is a **one-time cost per
document**. A wrong answer is a cost you pay again on every query. For a corpus of
$N_d$ documents serving $Q$ queries:

$$ \text{worth it} \iff N_d \cdot \Delta C_{\text{parse}} \;<\; Q \cdot \Delta(\text{error rate}) \cdot C_{\text{error}} $$ (eq:parsing-worth-it)

**For any corpus queried more than a few times per document, expensive parsing
wins easily.** That describes essentially every RAG system. The instinct to save
money on ingestion is nearly always wrong, and {{eq:parsing-worth-it}} is why. In
plain words: it is like buying good shoes. You pay once, but you walk in them
every day.

### 6.3 Deduplication

{{cite:lee2022dedup}} showed that duplicate training data harms language models.
In a retrieval corpus, the harm is different and more immediate. Suppose a fact
appears in $m$ almost identical documents. Then they take up $m$ of the $k$
retrieval slots:

$$ \text{effective } k = k - (m - 1) \times \Prob[\text{duplicates co-retrieved}] $$ (eq:duplicate-slot-loss)

Duplicates are also the *most* likely documents to be retrieved together. They
sit right next to each other in embedding space, simply because they say the
same thing. **Duplicates do not just waste context. They push out the varied
evidence a good answer needs.** The effect is worst exactly when a question needs
you to combine two different sources. In plain words: if you ask five friends for
advice and three of them repeat the same rumour, you only really heard three
voices.

The standard, cheap way to find near-duplicates is *MinHash over shingles*:
break each text into short overlapping word sequences (shingles), and compare
compact fingerprints of those sets. The subtle point is choosing the right unit.
In a document corpus, it is often the *section*, not the whole document. That is
because boilerplate text repeats across files that are otherwise different.

## 7. Internal Mechanics

```mermaid {#fig:ingestion-pipeline caption="The four inferences of eq:ingestion-pipeline, each with its characteristic failure. Most libraries expose only the endpoints, which is why these failures are hard to localise — and why instrumenting each stage separately is worth the effort."}
flowchart TD
    S["source file"] --> E["extract glyphs<br/>+ coordinates"]
    E --> L["layout: group spans<br/>into blocks"]
    L --> O["reading order<br/>(eq:projection-profile)"]
    O --> N["normalise:<br/>dehyphenate, strip<br/>headers/footers"]
    N --> T["text + metadata"]
    E -.->|"scanned page:<br/>no glyphs at all"| F1["OCR required"]
    L -.->|"table read as<br/>flowing text"| F2["structure lost"]
    O -.->|"columns interleaved"| F3["sentences spliced"]
    N -.->|"footer kept"| F4["every chunk polluted"]
```

### 7.1 Format by format

| Format | Difficulty | Characteristic failure |
|---|---|---|
| plain text / Markdown | trivial | none worth naming |
| HTML | easy | boilerplate — navigation, cookie banners, footers |
| DOCX | easy | structure is present; most parsers discard it anyway |
| PDF (digital) | **hard** | reading order, tables, headers |
| PDF (scanned) | **very hard** | OCR errors compound with all of the above |
| slides | hard | reading order is genuinely ambiguous |
| spreadsheets | hard | the meaning is in formulas and layout, not values |
| email | moderate | quoted threads duplicate content endlessly |

**DOCX deserves a note.** A DOCX (Word) file is a zip of XML files. Its headings,
lists and tables are all clearly marked. Yet most pipelines first convert it to
PDF or plain text, so they can reuse the PDF path. That destroys the structure
that was already there. If a meaningful share of your corpus is DOCX, reading it
directly in its own format is a big and cheap win.

### 7.2 Headers, footers, and boilerplate

This is the most underrated failure. The odd thing is that it does more damage
the *better* the rest of the pipeline works. A running footer appears on every
page. So after chunking, it appears in every chunk. That adds the same extra
piece to every embedding. {{ch:emb-what-they-are}}'s *anisotropy* argument
explains the result: when every vector shares a common component, they all point
more in the same direction. That squeezes the range of every similarity score in
the corpus. In plain words: if every essay in a class starts with the same long
school motto, the essays all start to look alike, and it gets harder to tell them
apart.

Detecting it is easy and is rarely done: **text that repeats at the same height
on the page across most pages is boilerplate.** You need two passes over the
document and a frequency threshold.

### 7.3 What to keep besides the text

Ingestion is the only stage that can see this information. Anything you do not
capture here is lost for good:

- **Source identity and version.** You need these for citations
  ({{ch:rag-generation}}) and to reproduce what the retriever could have seen.
- **Position**: page and section. Then a citation can point to a place a human
  can check.
- **Section hierarchy**: the path of headings a chunk sits under.
  {{ch:rag-advanced-retrieval}} uses it to give chunks the context they lack on
  their own.
- **Access-control labels**, saying who may see the document. Attach them here
  or they are attached nowhere. Adding them later means ingesting everything
  again.
- **Timestamps**, for filtering by freshness and for {{ch:rag-why}}'s measurement
  of churn (how fast documents change).

**The heading path is the most valuable item and the one most often left out.**
A chunk reading *"performance improved by 12%"* is nearly useless on its own.
The same chunk labelled *"Q3 Report → EMEA → Logistics"* can be found and cited.

## 8. Implementation

```python {tier=A name=reading-order-recovery}
"""Why multi-column PDFs produce spliced sentences, and how to fix it.

A PDF gives you positioned text spans and no reading order. We build a page with
a header, two columns of body text, and a footer -- then compare the naive
extraction rule (sort by y, then x) against a projection-profile column detector
(eq:projection-profile).

The metric is adjacency preservation (eq:reading-order-adjacency): what fraction
of consecutive source sentences remain consecutive after extraction. That is the
quantity chunking depends on.
"""
import numpy as np

rng = np.random.default_rng(3)

PAGE_W, LINE_H = 612.0, 14.0
COL_X = [72.0, 320.0]          # two columns, left edges
COL_W = 220.0
LINES_PER_COL = 24
Y_TOP, Y_TOL = 690.0, 4.0

spans, true_order = [], []
order = 0

# Header and footer: same position on the page, repeated content.
spans.append({"x": 72.0, "y": 730.0, "w": 468.0, "text": "[HEADER] Annual Report"})
header_idx = len(spans) - 1

# Column 1 is read fully before column 2 -- that is the ground truth.
for col, x0 in enumerate(COL_X):
    for line in range(LINES_PER_COL):
        y = Y_TOP - line * LINE_H
        spans.append({"x": x0, "y": y, "w": COL_W,
                      "text": f"c{col}l{line:02d}"})
        true_order.append(len(spans) - 1)

spans.append({"x": 72.0, "y": 40.0, "w": 468.0, "text": "[FOOTER] page 7 of 42"})
footer_idx = len(spans) - 1


def adjacency(extracted, truth):
    """Fraction of consecutive true pairs that remain consecutive (eq:reading-order-adjacency)."""
    pos = {s: i for i, s in enumerate(extracted)}
    good = 0
    for a, b in zip(truth, truth[1:]):
        if a in pos and b in pos and pos[b] == pos[a] + 1:
            good += 1
    return good / (len(truth) - 1)


def naive_order(spans):
    """Sort by line, then x (eq:naive-reading-order). Correct for one column."""
    return sorted(range(len(spans)),
                  key=lambda i: (-round(spans[i]["y"] / Y_TOL), spans[i]["x"]))


def column_order(spans):
    """Detect columns from the projection profile, then read each in turn.

    Full-width spans (headers, footers, figure captions) would bridge every
    vertical gap, so they are excluded from the PROFILE -- but they are still
    content, so they are still emitted, in y order around the columns.
    """
    full = [i for i, s in enumerate(spans) if s["w"] >= 0.6 * PAGE_W]
    body = [i for i, s in enumerate(spans) if s["w"] < 0.6 * PAGE_W]

    # Coverage histogram along x over BODY spans only (eq:projection-profile).
    cover = np.zeros(int(PAGE_W) + 1)
    for i in body:
        s = spans[i]
        cover[int(s["x"]):int(s["x"] + s["w"])] += 1

    gaps, run = [], 0
    for x, c in enumerate(cover):
        if c == 0:
            run += 1
        else:
            if run > 20:                       # a sustained gap is a boundary
                gaps.append((x - run, x))
            run = 0
    boundaries = [0] + [(a + b) // 2 for a, b in gaps] + [int(PAGE_W)]

    above = sorted([i for i in full if spans[i]["y"] > Y_TOP],
                   key=lambda i: -spans[i]["y"])
    below = sorted([i for i in full if spans[i]["y"] <= Y_TOP],
                   key=lambda i: -spans[i]["y"])

    out = list(above)
    for lo, hi in zip(boundaries, boundaries[1:]):
        in_col = [i for i in body if lo <= spans[i]["x"] < hi]
        out += sorted(in_col, key=lambda i: -spans[i]["y"])
    return out + below


def is_boilerplate(spans, i):
    """Full-width text in the header/footer band. In a real corpus the test is
    'repeats at the same y across most pages', which is two passes and a
    frequency threshold."""
    s = spans[i]
    return s["w"] > 0.6 * PAGE_W and (s["y"] > 720 or s["y"] < 60)


def strip_boilerplate(spans, order_fn):
    keep = [i for i in range(len(spans)) if not is_boilerplate(spans, i)]
    sub = [spans[i] for i in keep]
    return [keep[i] for i in order_fn(sub)]


strategies = {
    "naive (y, then x)": naive_order(spans),
    "column-aware": column_order(spans),
    "column-aware + boilerplate strip": strip_boilerplate(spans, column_order),
}

print(f"{'extraction strategy':<36}{'adjacency':>11}{'header/footer kept':>21}")
print("-" * 68)
for name, ext in strategies.items():
    kept = sum(1 for i in ext if i in (header_idx, footer_idx))
    print(f"{name:<36}{adjacency(ext, true_order):>11.3f}{kept:>21d}")

for label in ("naive (y, then x)", "column-aware"):
    seq = [spans[i]["text"] for i in strategies[label]][:6]
    print(f"\nfirst six spans, {label:<18} {' '.join(seq)}")

print("""
Read the naive row's adjacency and then look at the span sequence beneath it.
Sorting by y-then-x alternates between the two columns on every line, so the
extracted stream is column-one-line-one, column-two-line-one, column-one-line-two
-- an interleaving of two unrelated texts. Nearly every consecutive pair in the
source is broken.

That is what produces the spliced half-sentences familiar from any RAG system
built over two-column PDFs, and it happens BEFORE chunking. No chunk size helps:
the stream itself is scrambled, so every contiguous window of it contains
material from both columns.

The column-aware row uses eq:projection-profile -- a coverage histogram along x,
cut at sustained gaps -- which is a technique from the 1970s and takes twenty
lines. Adjacency is restored almost completely.

The last row adds boilerplate removal, and the adjacency number does not move at
ALL -- which is exactly why this failure is neglected. It does not show up in a
reading-order metric, or in any retrieval metric either. Its damage is that the header and footer text lands in every chunk
of the document, adding a constant component to every embedding -- which, by the
anisotropy argument of ch:emb-what-they-are, compresses the dynamic range of
every similarity score in the corpus.""")
```

```python {tier=A name=table-serialisation}
"""What survives when a table becomes text.

A table is a function from (row, column) to a value. Once it is text, that
function is recoverable or it is not (eq:table-recoverability) -- and no
embedding model, chunk size, or reranker can restore what serialisation destroyed.

We serialise the same table four ways, chunk each, and ask a cell-level question:
does a chunk exist from which the correct (row, column) value can be read?
"""
import numpy as np

rng = np.random.default_rng(8)

REGIONS = ["North America", "EMEA", "APAC", "LATAM"]
QUARTERS = ["Q1", "Q2", "Q3", "Q4"]
values = np.round(rng.uniform(2.0, 9.0, size=(len(REGIONS), len(QUARTERS))), 1)


def flattened():
    """What a naive PDF extractor produces: cells in reading order, no structure."""
    out = list(QUARTERS)
    for r, region in enumerate(REGIONS):
        out.append(region)
        out += [f"{v}" for v in values[r]]
    return [" ".join(out)]                       # one undifferentiated blob


def markdown():
    rows = ["| Region | " + " | ".join(QUARTERS) + " |",
            "|---" * (len(QUARTERS) + 1) + "|"]
    for r, region in enumerate(REGIONS):
        rows.append("| " + region + " | "
                    + " | ".join(f"{v}" for v in values[r]) + " |")
    return ["\n".join(rows)]                     # one chunk, structure intact


def row_records():
    return [f"{region}: " + ", ".join(f"{q} {v}" for q, v in zip(QUARTERS, values[r]))
            for r, region in enumerate(REGIONS)]


def cell_sentences():
    return [f"For {region} in {q}, revenue was {values[r][c]} million."
            for r, region in enumerate(REGIONS)
            for c, q in enumerate(QUARTERS)]


def cell_recoverable(chunks, region, quarter, value):
    """Is there a chunk in which this cell's value is UNAMBIGUOUSLY attached to
    both its row key and its column key? That is eq:table-recoverability."""
    val = f"{value}"
    for ch in chunks:
        if region not in ch or val not in ch:
            continue
        if quarter not in ch:
            continue
        # The value must not be ambiguous within the chunk: if the chunk contains
        # several quarters AND several values, position is doing the work, and
        # position is what a flat serialisation destroys.
        n_quarters = sum(1 for q in QUARTERS if q in ch)
        n_values = sum(1 for v in np.ravel(values) if f"{v}" in ch)
        if n_quarters > 1 and n_values > 1 and "|" not in ch and ":" not in ch:
            continue                              # flat blob: not recoverable
        return True
    return False


schemes = {"flattened (naive extractor)": flattened(),
           "markdown table": markdown(),
           "one record per row": row_records(),
           "one sentence per cell": cell_sentences()}

print(f"{'serialisation':<30}{'chunks':>8}{'tokens':>8}{'vs flat':>9}"
      f"{'cells recoverable':>20}")
print("-" * 75)
flat_tokens = sum(len(ch.split()) for ch in schemes["flattened (naive extractor)"])
for name, chunks in schemes.items():
    ok = sum(cell_recoverable(chunks, REGIONS[r], QUARTERS[c], values[r][c])
             for r in range(len(REGIONS)) for c in range(len(QUARTERS)))
    total = values.size
    tokens = sum(len(ch.split()) for ch in chunks)
    print(f"{name:<30}{len(chunks):>8}{tokens:>8}{tokens / flat_tokens:>8.1f}x"
          f"{f'{ok}/{total}':>12}  ({ok / total:>4.0%})")

print(f"""
The flattened row is what a naive PDF extractor produces, and every number is
present in it. The association between a number and its two headers is not,
because in the original that association was carried by POSITION on the page --
and position is exactly what flattening discards. Asked for EMEA in Q3, a perfect
retriever returns this chunk and a perfect model reads some number. There is no
way for it to read the right one.

This is the clearest case in the whole part of a failure that CANNOT be fixed
downstream. No embedding model, no chunk size, no reranker, and no larger
generator recovers information that is not in the text.

The three structured serialisations all preserve it, and they trade differently.
Markdown keeps the whole table in one chunk, which is compact but means the model
must parse a grid at generation time and means one cell cannot be retrieved
without the other {values.size - 1}. One sentence per cell costs about five times
the flattened token count -- read the 'vs flat' column -- and makes every cell
independently retrievable with no structural parsing at all.

For retrieval specifically, verbosity is the right trade far more often than
teams expect: tokens at ingestion are paid once, and ch:rag-why showed the
recurring cost is k chunks per query, not corpus size.""")
```

## 9. Practical Example

**Reading order.** The naive $y$-then-$x$ rule scores near zero on adjacency for
a two-column page. The sequence of spans shows why. It jumps between the columns
on every line, weaving two unrelated texts together. **This happens before
chunking, so no chunk size can help.** The stream of text itself is scrambled,
and every unbroken window of it contains material from both columns. Those
spliced half-sentences are the tell-tale failure of RAG over two-column PDFs.

The projection-profile detector ({{eq:projection-profile}}) restores adjacency
almost completely. It takes about twenty lines of code, using a technique older
than PDF itself.

The boilerplate row is the one to learn from. **Removing headers and footers
barely changes the adjacency score at all.** That is exactly why this failure is
neglected: the reading-order measurement cannot see it. The damage happens
elsewhere. The footer lands in every chunk of the document and adds the same
component to every embedding. By {{ch:emb-what-they-are}}'s anisotropy argument,
that squeezes the range of similarity scores across the whole corpus.

**Table serialisation.** The flattened row contains every number but recovers no
cells. The link between a value and its two headers was carried by its
*position on the page*, and flattening throws position away.

This is the clearest example in the part of **a failure that cannot be fixed
later in the pipeline.** Not "hard to fix" but impossible, because the
information is not in the text. A perfect retriever returns the chunk. A perfect
model reads a number. Nothing tells it which number is the right one.

All three structured serialisations keep the table recoverable, but they trade
off differently. Markdown is compact, about twice the token count of the flattened version. But it ties every
cell to every other cell, and the model must read the grid when it writes the
answer. One sentence per cell costs roughly five times the flattened count. In
return, each cell can be found on its own, with no grid reading at all.
**Wordiness is the right trade more often than teams expect.** The reason is that
ingestion tokens are paid once. {{ch:rag-why}} showed that the cost you pay
again and again is $k$ chunks per query, whatever the size of the corpus.

## 10. Production Considerations

**Measure ingestion loss before anything else** ({{eq:ingestion-loss}}). It takes
thirty documents and a morning. It decides whether the next month goes on
parsing or on retrieval.

**Track each stage of {{eq:ingestion-pipeline}} separately.** Count spans
extracted, blocks found, columns detected, boilerplate removed and characters
produced. A single "documents ingested" counter cannot tell you where anything
went wrong.

**Alert on the number of characters each document produces.** Suppose a document
produced 200 characters when similar documents produce 20,000. It is a scanned
page, a parse failure, or an encoding problem. This one check catches most
disastrous ingestion failures, and it costs nothing.

**Keep the raw source, and make ingestion repeatable.** You will change the
parser, and then you need to ingest again without downloading everything again.
Store the original bytes together with a *content hash*, a short fingerprint of
the file's contents.

**Spend money on parsing.** {{eq:parsing-worth-it}}: parsing is a one-time cost
per document, set against an error rate you pay on every query. At any realistic
number of queries, the expensive parser wins by a wide margin.

**Read DOCX, HTML and Markdown in their own formats** instead of converting them
to PDF. The structure is already there, and converting destroys it.

**Attach metadata at ingestion or never.** That means source, version, page,
heading path, access labels and timestamp. Adding them later means ingesting the
whole corpus again.

**Remove duplicates at the section level**, not the document level
({{eq:duplicate-slot-loss}}). Boilerplate repeats across files that are otherwise
different.

**Make ingestion *incremental* and *idempotent*.** Incremental means it only
processes what changed. Idempotent means running it twice on the same input gives
the same result. A corpus of any size will be ingested again many times: for a
parser upgrade, a new metadata field, a bug fix. A pipeline that can only run
over the whole corpus turns that from an afternoon's job into a scheduling
problem. Label each document by its content hash, so an unchanged document is
skipped. And make sure that running the pipeline again on the same input produces
exactly the same bytes. That second property lets you compare two parser versions
and see exactly which documents changed. For a corpus too large to read, that is
the only practical way to review a parser upgrade.

**Quarantine failures instead of dropping them.** A document that fails to parse
should land in a queue that someone looks at, not in a line of a log file.
Failures come in clusters: one scanner setting, one template, one export tool.
So a quarantine of a hundred documents usually comes down to three fixable
causes. A hundred log lines come down to nothing.

## 11. Common Mistakes

**Treating extraction as solved because a library returns a string.** It returns
*a* string, not necessarily the right one.

**Never looking at the extracted text.** Read fifty chunks by hand. It takes an
hour, and it is the most informative hour in the whole project.

**Flattening tables.** See {{eq:table-recoverability}}. This cannot be fixed
later.

**Keeping headers and footers.** Reading-order metrics cannot see them, but they
quietly damage the embeddings.

**Converting DOCX to PDF first.** This throws away structure that was already
there.

**Ignoring scanned pages.** A PDF with no extractable text gives an empty
document. In most pipelines, it also gives no error.

**Removing duplicates only by exact hash.** Near-duplicates are the real problem.
Exact duplicates are rare.

**Assuming one parser works for all formats.** {{sec:7-internal-mechanics}}'s
table exists because each format fails in its own way.

## 12. Failure Modes

**Silent empty extraction.** A scanned or password-protected PDF gives no text.
The pipeline records a successful ingest of an empty document. You catch this
with the character-count check.

**Column interleaving.** Spliced sentences everywhere. Symptom: chunks that read
like two documents shuffled together.

**Table flattening.** The numbers are present, but the links to headers are gone.
Symptom: confident but wrong answers about numbers, even though the retriever
returns the right chunk.

**Boilerplate contamination.** Every chunk carries the footer. Symptom: a
squeezed range of similarity scores, and queries matching the wrong document
because they matched its footer.

**Encoding mojibake.** *Mojibake* is garbled text from a wrong character
encoding. Ligatures (joined letters like "fi") and curly quotes turn into
replacement characters. That breaks tokenisation and exact-match retrieval.

**Hyphenation across line breaks.** `perfor-\nmance` becomes two tokens, and
neither one matches "performance".

**Duplicate crowding.** See {{eq:duplicate-slot-loss}}. Retrieval returns $k$
copies of the same document. This is worst when the question needs two sources.

**Version drift.** You ingest the corpus again with a new parser, and half the
chunks change. That silently breaks every cached embedding and every stored
citation position.

## 13. Alternatives

**Vision-language model parsers.** You send an image of the page to a
*multimodal* model (one that reads images and text) and ask for structured
Markdown. It handles layout, tables and scans in one step. It costs
{{eq:parsing-cost-tiers}}'s top tier, and by {{eq:parsing-worth-it}} it is often
worth it. But it brings a new and important failure: **the model can silently
make up a plausible-looking table.**

**Commercial document AI services.** These are tools built for extraction, with
models made for tables and forms. They are the middle tier, and the practical
default for corpora full of PDFs.

**OCR pipelines.** *OCR* (optical character recognition) turns images of text
into text. You need it for scans. But you still need layout analysis afterwards.
So OCR is a first step, not a full solution.

**Ask for better source data.** The corpus often exists as HTML, Markdown or a
database export, and someone turned it into PDF to share it. **Finding the
source from before the PDF is the single most powerful move in this chapter. It
is a conversation, not an engineering task.**

**Manual curation.** For a few hundred high-value documents, structure them by
hand. It is unfashionable, and it is often the correct answer for a small but
critical corpus.

## 14. Evaluation

**Ingestion loss rate** ({{eq:ingestion-loss}}) on a sampled set. Compute it
again whenever the parser changes.

**Reading-order adjacency** ({{eq:reading-order-adjacency}}) on documents whose
structure you know.

**Table cell recoverability** ({{eq:table-recoverability}}): the share of cells
that can be answered from some chunk.

**Characters produced per document**, looked at as a distribution. The documents
in the low tail are your list of failures.

**Boilerplate rate**: the share of chunk tokens that are repeated page furniture
such as headers and footers.

**Duplicate rate** at the section level.

**Agreement between two parsers.** Run a second extractor over a sample and see
where the two disagree. You will not know which one is right. But disagreement
pinpoints the hard documents precisely. The documents two parsers disagree about
are, almost without exception, the ones worth reading by hand.

**And a human reading of fifty random chunks.** No metric in this list replaces
it. The failures are varied, and most of them are obvious the moment you look.

## 15. Advanced Concepts

**Layout analysis is solved as a research problem but not as an engineering
one.** Research on document analysis has decades of work on segmentation and
reading order. Almost none of it reaches RAG pipelines, which usually call a
single library function. The gap is in getting the knowledge used, not in the
knowledge itself.

**VLM parsing changes how failures look rather than removing them.** Rule-based
extraction fails *loudly*: garbled text looks garbled. A VLM (vision-language
model) fails *quietly*. It produces a clean, plausible, wrong table. **Loud
failures are much cheaper**, because you notice them. So a VLM parser needs a
check that a rule-based one does not. Take a sample, compare it with the source,
and check the numbers.

**Chunking begins at ingestion.** {{ch:rag-chunking}} assumes a clean stream of
text with markers for its structure. Every structural boundary the parser keeps
(heading, section, table, list) is a boundary the chunker can use. **The two
stages are really one design.** A parser that produces flat text has already
forced the chunker to guess.

**Ingestion is where access control is decided.** Labels attached here flow
through to everything after. Labels added later do not exist for documents
already ingested. So a security property is set by a data-engineering choice.
That is exactly the kind of hidden link that causes incidents.

**The corpus is a product, not an input.** This is {{ch:rag-why}}'s point, now
with real force. The biggest quality win available is often writing the twenty
missing documents, not improving any component. Ingestion is where this becomes
visible, because it is the stage that shows what the corpus really contains.

## 16. Connection to Previous Chapters

This chapter is {{ch:rag-why}}'s stage one. {{eq:true-recall}} is why it must be
measured before the retrieval chapters. {{ch:emb-what-they-are}}'s anisotropy
argument is what makes boilerplate expensive rather than merely untidy.
{{ch:emb-hybrid}}'s warning about tokenisation applies directly. An extractor
that mangles identifiers destroys exactly what the keyword index was kept for.
{{ch:nlp-preprocessing}}'s normalisation choices happen here.
{{ch:ds-cleaning}}'s habit (measure the loss, do not assume it) is this whole
chapter in one sentence.

## 17. Exercises

1. Derive {{eq:true-recall}}. Compute the true recall for a system that reports
   0.92 with 25% ingestion loss.
2. Use {{eq:parsing-worth-it}} to find the query volume at which a $0.05/page
   parser beats a free one, given it reduces the error rate by 8 points and an
   error costs $0.10.
3. In `reading-order-recovery`, add a third column. Does the projection-profile
   detector still work? What about a column of a different width?
4. Add a figure caption that runs across both columns. Predict what the detector
   does. Then check, and suggest a fix.
5. In `table-serialisation`, add a table with merged header cells that span two
   columns. Which serialisations still keep the table recoverable?
6. Compute the token cost of one sentence per cell for a corpus of 10,000
   tables with 40 cells each. Using {{ch:rag-why}}'s cost model, does that cost
   matter?
7. Design the character-count alert. What threshold would you use, how would you
   compute it, and how does it handle a corpus that really does contain short
   documents?
8. Take ten real PDFs from your own work. Extract them with any library, and
   compute {{eq:ingestion-loss}} by hand. Report the number honestly.

## 18. Interview Questions

1. Why is pulling text out of a PDF hard?
2. What is the ingestion loss rate, and why does no retrieval dashboard show it?
3. A two-column paper produces spliced sentences. Where is the bug, and what
   fixes it?
4. How do you get a table into a RAG system?
5. Why do headers and footers matter more than they seem to?
6. When is a vision model worth it for parsing, and what new risk does it bring?
7. What metadata must be captured at ingestion, and why can't it be added later?
8. Your RAG system is wrong about numbers in particular. Diagnose it.
9. How would you detect that a document failed to ingest?
10. Would you remove duplicates from a retrieval corpus? At what level?

## 19. Research Questions

1. Is there a reliable *automatic* measure of ingestion loss? One that does not
   need a human to write down what each document should answer?
2. Can a VLM parser be made to fail loudly? It could flag regions where it is
   unsure, instead of producing a confident wrong table.
3. What is the best way to serialise a table for retrieval, depending on the mix
   of queries? {{sec:9-practical-example}} shows the trade-off, but nobody has
   worked out the best point.
4. Reading order in slides and forms is genuinely unclear, even for humans. Is
   there a principled way to define it, or does it always depend on the task?
5. Ingestion and chunking are treated as separate stages, but they are one
   design. What would a combined approach look like, and would it beat the
   pipeline?

## 20. Chapter Summary

**A PDF does not contain a document; it contains instructions for drawing one.**
Paragraphs, columns, tables, headers and reading order are all *guessed* from
positions on the page. Each guess in {{eq:ingestion-pipeline}} can fail on its
own.

The failures cannot be seen further down the line, and {{eq:true-recall}} says
why. Every retrieval dashboard reports recall *assuming the answer is in the
index*. So a system at 0.90 measured recall with 30% ingestion loss has a true
recall of 0.63. No work on the retriever moves the first factor. **Measure
ingestion loss before touching retrieval.**

Two failures were measured directly. First, the naive $y$-then-$x$ ordering mixes
columns line by line. It breaks nearly every pair of neighbouring spans before
chunking even starts. A projection-profile detector from the 1970s fixes it in
twenty lines. Second, flattened tables contain every number but recover **no**
cells. The link between a value and its headers was carried by position, and
flattening throws position away. **This is the clearest case in this part of a
failure that no embedding, chunk size, reranker or model can fix later.**

The structured serialisations trade off differently. Markdown is compact but ties
cells together. One sentence per cell is wordy, but makes each cell findable on
its own. Wordiness usually wins, because ingestion tokens are paid once and the
repeating cost is $k$ chunks per query.

Finally, {{eq:parsing-worth-it}}: parsing is a one-time cost per document, set
against an error rate paid on every query. So **the instinct to save money on
ingestion is nearly always wrong.** And the most powerful move in the chapter is
not technical. It is finding the HTML or database export that existed before
someone made the PDF.

## 21. Further Reading

The research on document analysis is the right source here, and it is decades
older than RAG. Projection profiles, XY-cut segmentation and reading-order
recovery are all standard there, and missing from RAG practice.
{{cite:gao2023ragsurvey}} covers ingestion in a single paragraph. That is typical
of how much attention the field gives it, which is the point
{{sec:2-why-this-matters}} makes.
{{cite:lee2022dedup}} explains why duplicates matter in training. The retrieval
consequence in {{eq:duplicate-slot-loss}} is different and sharper.
{{cite:lewis2020rag}} assumes clean Wikipedia passages throughout. Notice how much
of the field's evaluation inherits that assumption.
