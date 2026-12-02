---
id: rag-chunking
number: 108
part: XII
tier: full
status: draft
requires: [rag-ingestion, rag-why, emb-what-they-are, emb-reranking,
           nlp-preprocessing]
provides: [chunking, chunk-size, chunk-overlap, semantic-chunking,
           structure-aware-chunking, boundary-loss, chunk-dilution,
           retrieval-unit]
citations: [sarthi2024raptor, khattab2020colbert, gao2023ragsurvey,
            liu2023lost, lewis2020rag]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Explain what chunking *is*. It is a choice of *retrieval unit* (the piece of
  text you search for), and that choice is forced on you by the single-vector
  bottleneck. Seeing it this way makes the usual questions answerable.
- Show that the best chunk size depends on the **query distribution** (the mix
  of questions people ask), not on the corpus. Show that two common types of
  question have best sizes that cannot both be met.
- Measure what overlap between chunks buys you, and what it costs.
- Choose between fixed, structural, semantic and hierarchical chunking based on
  evidence, not fashion.

## 2. Why This Matters

"What chunk size should I use?" is the most-asked question in RAG, and it gets
the worst answers. Every tutorial gives a number. The numbers disagree. And none
of them say what the number depends on.

{{sec:9-practical-example}} answers it properly. The answer is that **the
question is under-specified**: it is missing information. Chunk size trades two
things against each other, and which side you want depends on what people ask.
Fact-lookup questions want small chunks. Synthesis questions, which combine
several facts, want large ones. And the measured best sizes are far apart. So a
single number cannot be right for a mixed workload. That is why every published
recommendation disagrees with every other, and yet each one can be defended.

There is a deeper reason to spend a whole chapter here. **Chunking is not a small
preprocessing detail. It is where you choose the retrieval unit.** And
{{ch:emb-reranking}} showed that this choice is forced on you. A document that
covers several different meanings cannot be captured by one vector. Chunking is
the cheap answer to that problem. Once you know what problem it answers, the
design decisions follow naturally.

{{maturity:MATURE}} Fixed and structural chunking are stable and used
everywhere. {{maturity:EMERGING}} Hierarchical and contextual approaches are
starting to replace the "one size" question rather than answer it.

## 3. Prerequisites

You will use ideas from these chapters:

- {{ch:rag-ingestion}} for the stream of text and structure markers that this
  chapter takes as input.
- {{ch:emb-what-they-are}} for what the embedding of a chunk means.
- {{ch:emb-reranking}}'s *single-vector bottleneck*, the problem chunking exists
  to work around.
- {{ch:rag-why}} for the context budget.
- {{ch:nlp-preprocessing}} for splitting text into sentences.

## 4. Intuitive Explanation

### What chunking actually is

{{ch:emb-reranking}} showed that one vector cannot represent a document that
covers several unrelated topics. The vector ends up on a *bisector*, a point in
between all the topics and far from each of them. So on every query, that
document loses to more focused documents. In plain words: a recipe book that is
half cakes and half curries matches neither "cake" nor "curry" as well as a book
about just one.

There are two ways out. You can keep many vectors per document. This is *late
interaction*, and it costs 10–100× the storage. Or you can **split the document
so that each piece has one meaning, and give each piece its own vector.**

The second option is chunking. It is the budget version of multi-vector
retrieval. It costs nothing extra in storage, and it works. But it does not make
the problem go away. It turns *"how do I represent a document with many
topics?"* into *"where do I cut?"*. That is a different question, and it has its
own ways of failing.

### The two forces

Every chunking decision comes down to two forces pulling against each other.

**Dilution pushes chunks smaller.** A chunk's embedding is roughly the average of
what is in it. Put one relevant sentence in a chunk of forty sentences, and the
relevant signal is only one fortieth of the vector. The same sentence on its own
completely controls its own vector. **Small chunks retrieve precisely.** In plain
words: one drop of squash in a full jug barely changes the taste, but the same
drop in a thimble is all you taste.

**Context pushes chunks larger.** A chunk must contain enough for the answer to
be *in* it. A sentence saying *"this represents a 12% improvement"* is worthless
without the sentence that says what improved. And an answer spread across three
sentences can only be retrieved if all three are in one chunk. **Large chunks
answer completely.**

Neither force is about the corpus. Both are about **what people ask**. That is
the chapter's central claim: *the best chunk size is a property of your query
distribution.* Take a corpus of research papers. Used for fact-lookup questions,
it wants one chunk size. Used for synthesis questions, the very same corpus wants
a different one. No amount of looking at the corpus tells you which.

### Why overlap exists and what it is not

Suppose an answer *straddles* a boundary, meaning it starts in one chunk and ends
in the next. Then it is lost. No single chunk holds it, and the retriever returns
only a fragment.

*Overlap* guards against this. Each chunk starts a little before the previous one
ended, so text near a boundary appears in two chunks. **It is a hedge, not a
fix.** Its index cost grows in direct proportion to the overlap. It copies
repeated text into the context window. And its benefit is limited by how often
answers really do straddle boundaries. You can measure that rate, and it is
usually smaller than the common default of 10–20% overlap assumes.
{{sec:9-practical-example}} measures both sides.

## 5. Formal Explanation

### 5.1 The retrieval unit

A document $d$ is a sequence of *atoms* $a_1 \dots a_n$, the smallest units you
will not split. Usually these are sentences. A chunking is a set of windows over
those atoms:

$$ \mathcal{C}(d) = \big\{\, c_j = (a_{s_j}, \dots, a_{e_j}) \,\big\}, \qquad \bigcup_j [s_j, e_j] = [1, n] $$ (eq:chunking-def)

The chunk size is $L = e_j - s_j + 1$, the number of atoms in a window. The
*stride* is $S = s_{j+1} - s_j$, how far you move forward to start the next
window. Overlap is $L - S$, the atoms shared by neighbouring windows. And the
**index multiplier**, how much bigger the index gets, is

$$ m = \frac{L}{S} = \frac{1}{1 - \text{overlap fraction}} $$ (eq:index-multiplier)

So 50% overlap doubles the index, and 20% overlap adds 25% to it.

### 5.2 Dilution

Treat a chunk's embedding as the average of its atoms' embeddings. That is
exactly true for *mean pooling* (averaging token vectors) and roughly true for
other methods. Now take a query that matches one atom, $a^{*}$:

$$ \hat{f}(c) = \frac{1}{L}\sum_{i \in c} \hat{f}(a_i) \;\Longrightarrow\; \hat{f}(c)\T \hat{f}(q) \approx \frac{1}{L}\,\hat{f}(a^{*})\T\hat{f}(q) + \frac{L-1}{L}\,\bar{s} $$ (eq:chunk-dilution)

Here $\bar{s}$ is the average similarity of the irrelevant atoms to the query.
The signal term shrinks as $1/L$, while the background term grows toward
$\bar{s}$.

**This is {{ch:emb-reranking}}'s {{eq:bottleneck}} with $L$ written out
explicitly.** It gives the exact form of "small chunks retrieve better": the ratio
of signal to background gets worse as $1/L$. In plain words: double the chunk
length, and the useful sentence's share of the vector halves.

### 5.3 Completeness

Now the opposite force. What is the probability that an answer spanning $w$
consecutive atoms fits inside a single chunk? For a random starting position,
with stride $S$ and size $L$:

$$ \Prob[\text{contained}] = \begin{cases} 1 & L \geq w + S - 1 \\ \max\!\left(0,\ \dfrac{L - w + 1}{S}\right) & \text{otherwise} \end{cases} $$ (eq:span-containment)

Two things follow. First, **containment is 1 whenever $L \geq w + S - 1$**. With
no overlap ($S = L$), that means $L \geq w$ is *not* enough. You need roughly
$2w$, about twice the answer's length. Second, overlap only enters through $S$.
Halving the stride at a fixed $L$ doubles the containment probability, in the
*partial regime* (the range where containment is between 0 and 1).

In plain words: if your chunks are exactly as long as the answer, the answer only
fits when it happens to start right at a chunk's start. To catch most answers,
the chunks need room to spare.

### 5.4 The optimisation

Put {{eq:chunk-dilution}} and {{eq:span-containment}} together. For a query that
needs a span of width $w$, the chance of retrieval success is:

$$ \text{success}(L, S \mid w) \;\approx\; \underbrace{\Prob[\text{contained}]}_{\nearrow \text{ in } L} \times \underbrace{\Prob[\text{retrieved} \mid \text{contained}]}_{\searrow \text{ in } L \text{ via eq:chunk-dilution}} $$ (eq:chunk-success)

**Multiply a rising function by a falling one and you get a peak somewhere in
the middle (an *interior maximum*). Where that peak sits depends on $w$.** That
is the whole result. $w$ is a property of the *query*, so the best chunk size is
too.

Now take a mixed workload with several query types $\{(w_t, \pi_t)\}$, where
each type has its own span width and its own share of traffic:

$$ L^{*} = \argmax_L \sum_t \pi_t \cdot \text{success}(L, S \mid w_t) $$ (eq:mixed-workload-optimum)

This gives a weighted compromise that satisfies nobody. It is the honest reason
to look at {{sec:13-alternatives}}'s multi-granularity indexes (indexes that hold
several chunk sizes at once) instead of tuning a single $L$.

## 6. Mathematical Foundation

### 6.1 Where the optima separate

Take two query types: **fact lookup** ($w = 1$) and **synthesis** ($w = 3$).

For $w = 1$, {{eq:span-containment}} equals 1 for every $L \geq 1$. A
one-sentence answer always fits. So containment never limits you, and
{{eq:chunk-success}} reduces to the dilution term alone. That term **always
falls as $L$ grows**. So the best choice is the smallest chunk that still makes
sense as a unit.

For $w = 3$ with no overlap, containment is $\max(0, (L-2)/L)$ — zero at $L \le
2$, and rising toward 1. Multiply that by the falling dilution term, and you get
**a peak in the middle, strictly bigger than $w$**.

$$ L^{*}(w=1) = L_{\min}, \qquad L^{*}(w=3) > 3 $$ (eq:optima-separate)

The two are not just different in degree. **One best size is at the edge of the
range, and the other is in the middle.** So no single number comes close to best
for both. That is why chunk-size advice contradicts itself. Each recommendation is
correct for the workload its author happened to have.

### 6.2 What overlap buys, precisely

Fix $L$ and vary $S$. From {{eq:span-containment}}, in the partial regime,
containment grows as $1/S$. Meanwhile {{eq:index-multiplier}} says cost grows as
$L/S$. So for each unit of index cost, the extra return on overlap is

$$ \frac{\partial\,\text{containment}}{\partial\,\text{cost}} \;\propto\; \frac{1}{L} \quad\text{— independent of } S $$ (eq:overlap-return)

**Overlap's value for money does not shrink as you add more of it.** That is
surprising. It means the decision is a plain budget question, not a hunt for a
"knee" in a curve where returns start to drop off. It also means overlap is
*worse* value at large $L$. The bigger the chunk, the less a given index
multiplier buys, because containment was already high.

Here is the consequence that practitioners get wrong: **overlap is nearly
worthless when $L \gg w$** (when chunks are much longer than answers), because
{{eq:span-containment}} is already 1. Most systems use large chunks *and* 20%
overlap. They are paying 25% of their index for nothing.

### 6.3 Why semantic chunking helps less than it should

*Semantic chunking* cuts the text wherever two neighbouring sentences become
dissimilar in meaning. The idea is that these points are natural topic
boundaries. In theory it should beat fixed-size chunking every time. In practice
the gains are small. There are two reasons worth stating.

**The atoms already hang together.** In ordinary written prose, neighbouring
sentences are similar almost everywhere. So the similarity signal is weak, and
the boundaries it finds are noisy. The method is hunting for structure the writer
already marked with headings. {{ch:rag-ingestion}} kept those headings, and a
structural chunker uses them directly and reliably.

**It optimises the wrong target.** Semantic chunking makes each chunk as
internally consistent as possible. That only addresses {{eq:chunk-dilution}}'s
term. It says nothing about {{eq:span-containment}}. So it improves precision on
$w=1$ queries. But it can *hurt* on larger $w$, because it cuts exactly at the
topic changes that a synthesis question needs to span.

> **RESEARCH NOTE:** This is a case where a plausible method underperforms for a
> reason visible in the equations. If a technique optimises one factor of
> {{eq:chunk-success}} and ignores the other, expect gains on the query type
> governed by that factor and losses elsewhere — and expect the published
> evaluation to feature the former.

In plain words: if a method only improves one of the two factors, it will look
good on the questions that depend on that factor and bad on the rest. And the
paper introducing it will probably show you only the good part.

## 7. Internal Mechanics

```mermaid {#fig:chunking-strategies caption="Four strategies over the same document. Fixed and semantic produce one granularity and must choose it; structural inherits boundaries the author wrote; hierarchical refuses the choice and indexes several levels, which is why it sidesteps eq:mixed-workload-optimum rather than solving it."}
flowchart TD
    D["document:<br/>headings, paragraphs, sentences"] --> F["fixed size<br/>L tokens, stride S"]
    D --> ST["structural<br/>cut at headings/paragraphs"]
    D --> SE["semantic<br/>cut where similarity drops"]
    D --> H["hierarchical<br/>index every level"]
    F --> FO["simple; boundaries<br/>ignore meaning"]
    ST --> SO["free structure;<br/>sizes vary wildly"]
    SE --> SEO["coherent chunks;<br/>optimises only dilution"]
    H --> HO["no size to choose;<br/>costs a summarisation pass"]
```

### 7.1 The strategies

**Fixed size.** Split every $S$ tokens. It is trivial, and chunk sizes are
predictable. But it cuts through the middle of sentences and tables. It is the
right baseline to start from and a poor place to finish.

**Recursive.** First try to split on paragraph breaks. If a piece is still too
big, split it on sentences, and then on words. Most libraries do this by default,
and it is a good default. It respects structure when it can, and it falls back in
a predictable way when it cannot.

**Structural.** Cut at the boundaries the author wrote: headings, sections, list
items, table rows. **This is the best default when {{ch:rag-ingestion}} kept the
structure.** The boundaries are real rather than guessed, and they cost nothing.
Its problem is that chunk sizes vary a lot. A document with a 20-word section and
a 4,000-word section produces chunks that behave completely differently. You
handle this by splitting oversized sections recursively and merging undersized
ones with their neighbours.

**Semantic.** Embed each sentence, and cut wherever the similarity between
neighbours falls below a threshold. It costs an embedding pass at ingest time.
See {{sec:6-mathematical-foundation}} for why it disappoints.

**Hierarchical.** Index several sizes of chunk at once
({{cite:sarthi2024raptor}}). This avoids {{eq:mixed-workload-optimum}} completely,
because it refuses to choose. The cost is a pass over the corpus in which a
language model writes summaries. {{ch:rag-advanced-retrieval}} develops this.

### 7.2 What must never be split

Whatever strategy you use, some units are *atomic*, meaning they must stay whole.
Splitting them destroys {{ch:rag-ingestion}}'s {{eq:table-recoverability}}:

- **A table row**, and often a whole small table together with its header.
- **A code block.**
- **A list item**, when the lead-in sentence that gives it meaning is just
  before the list.
- **A sentence**, except as a last resort.

The practical rule: **the chunker must use the structure markers that ingestion
produced.** A chunker working on flat text cannot know that a table row is a
table row. That is why {{ch:rag-ingestion}} insisted on keeping structure, and
why the two stages are really one design.

### 7.3 What every chunk needs attached

A chunk is retrieved and read *on its own*. So anything not attached to it is
missing exactly when it matters most:

- **The heading path**, such as *"Q3 Report → EMEA → Logistics"*. This is the
  most valuable metadata in the part ({{ch:rag-ingestion}}). A chunk saying
  "performance improved by 12%" is useless without it.
- **Document identity and position**, for citations ({{ch:rag-generation}}).
- **Pointers to neighbouring chunks**, so that {{ch:rag-advanced-retrieval}}'s
  parent–child expansion can widen the context after retrieval.
- **Access labels and timestamps**, carried over from ingestion.

**Adding the heading path to the front of the chunk text before embedding** is a
one-line change that measurably improves retrieval. It puts the chunk's context
into the vector itself, not just into the metadata.

## 8. Implementation

```python {tier=A name=chunk-size-tradeoff}
"""There is no optimal chunk size. There is an optimal chunk size PER QUERY TYPE.

A corpus of documents built from sentences with topic vectors. Two query types:

  fact      -- the answer is in ONE sentence (span w=1)
  synthesis -- the answer needs THREE consecutive sentences (span w=3)

A chunk's embedding is the mean of its sentences' embeddings, which is
eq:chunk-dilution made literal. Retrieval succeeds when a retrieved chunk
CONTAINS the whole answer span -- so the two forces of section 4 are both active
and measurable.
"""
import numpy as np

rng = np.random.default_rng(5)

N_DOC, SENT_PER_DOC, DIM = 150, 48, 48
N_TOPIC, K_RETRIEVE, N_QUERY = 40, 10, 600
CHUNK_SIZES = [1, 2, 3, 4, 6, 8, 12, 16, 24]

topics = rng.normal(size=(N_TOPIC, DIM))
topics /= np.linalg.norm(topics, axis=1, keepdims=True)


def unit(x):
    return x / np.linalg.norm(x, axis=-1, keepdims=True)


# Each document drifts slowly through topic space. A sentence is a topic
# component (shared with its neighbours, as in real prose) plus a large
# individual component -- which is what makes a single sentence identifiable,
# and therefore what averaging over a chunk destroys.
sent = np.zeros((N_DOC, SENT_PER_DOC, DIM))
for d in range(N_DOC):
    t = rng.integers(0, N_TOPIC)
    for s in range(SENT_PER_DOC):
        if rng.random() < 0.12:                 # occasional topic shift
            t = rng.integers(0, N_TOPIC)
        sent[d, s] = 0.7 * topics[t] + 0.35 * rng.normal(size=DIM)
sent = unit(sent)


def build_index(chunk_size):
    """Non-overlapping chunks; embedding is the mean of member sentences."""
    vecs, spans = [], []
    for d in range(N_DOC):
        for start in range(0, SENT_PER_DOC, chunk_size):
            end = min(start + chunk_size, SENT_PER_DOC)
            vecs.append(sent[d, start:end].mean(axis=0))
            spans.append((d, start, end))
    return unit(np.array(vecs)), spans


def evaluate(chunk_size, width):
    """Success = some retrieved chunk contains the ENTIRE answer span."""
    vecs, spans = build_index(chunk_size)
    hits = 0
    for _ in range(N_QUERY):
        d = int(rng.integers(0, N_DOC))
        s0 = int(rng.integers(0, SENT_PER_DOC - width + 1))
        target = range(s0, s0 + width)
        # The query looks like the answer span -- a noisy version of its mean.
        q = unit(sent[d, s0:s0 + width].mean(axis=0)
                 + rng.normal(scale=0.12, size=DIM))
        top = np.argpartition(-(vecs @ q), K_RETRIEVE)[:K_RETRIEVE]
        for i in top:
            cd, cs, ce = spans[i]
            if cd == d and cs <= target[0] and target[-1] < ce:
                hits += 1
                break
    return hits / N_QUERY


print(f"{'chunk size':>12}{'chunks':>9}{'fact (w=1)':>13}{'synthesis (w=3)':>18}")
print("-" * 54)
results = {}
for L in CHUNK_SIZES:
    n_chunks = len(build_index(L)[1])
    fact = evaluate(L, 1)
    synth = evaluate(L, 3)
    results[L] = (fact, synth)
    print(f"{L:>12}{n_chunks:>9}{fact:>13.3f}{synth:>18.3f}")

best_fact = max(results, key=lambda L: results[L][0])
best_synth = max(results, key=lambda L: results[L][1])
cost_at_synth_opt = results[best_fact][0] - results[best_synth][0]
cost_at_fact_opt = results[best_synth][1] - results[best_fact][1]
print(f"""
Optimal chunk size for FACT queries:      {best_fact} sentences
Optimal chunk size for SYNTHESIS queries: {best_synth} sentences

Cost of using the synthesis optimum for fact queries:      -{cost_at_synth_opt:.3f}
Cost of using the fact optimum for synthesis queries:      -{cost_at_fact_opt:.3f}

These are the two forces of section 4, separated and measured. Fact queries need
one sentence, so eq:span-containment is satisfied at every size and only dilution
matters -- the curve falls monotonically and the optimum sits at the smallest
usable chunk. Synthesis queries need three consecutive sentences, so small chunks
CANNOT contain the answer at all and the containment term dominates until the
chunk is comfortably larger than the span.

That is eq:optima-separate: one optimum is at a boundary and the other is
interior. They are not close, and no single number is near-optimal for both --
read the two cost lines above. Serving fact queries at the synthesis optimum
gives up roughly half of them; serving synthesis queries at the fact optimum
gives up ALL of them, because a one-sentence chunk cannot contain a
three-sentence answer at any retrieval depth.

That asymmetry is worth noticing on its own. Choosing too LARGE degrades
gracefully; choosing too SMALL fails absolutely for any query whose answer is
wider than the chunk. When you must guess, guess large.

This is why every published chunk-size recommendation disagrees with every other
one, and why all of them are defensible. Each is correct for the query
distribution its author had. Asking "what chunk size should I use" without
stating the query mix is asking an under-specified question, and the answer you
get back will be someone else's workload.""")
```

```python {tier=A name=chunk-overlap}
"""What overlap buys, and what it costs.

Overlap hedges against answers that straddle a chunk boundary. eq:span-containment
predicts the benefit and eq:index-multiplier the cost; here both are measured
against each other so the trade is visible rather than assumed.

The result worth watching is the interaction: overlap's value depends almost
entirely on how large the chunk already is relative to the answer span.
"""
import numpy as np

rng = np.random.default_rng(11)

N_TRIALS = 20_000
SENT_PER_DOC = 48
CONFIGS = [(4, 4), (4, 3), (4, 2), (4, 1),
           (8, 8), (8, 6), (8, 4), (8, 2),
           (16, 16), (16, 12), (16, 8)]


def containment_rate(L, S, w, trials=N_TRIALS):
    """Fraction of random w-spans fully inside at least one chunk (L, stride S)."""
    starts = np.arange(0, SENT_PER_DOC, S)
    hits = 0
    for _ in range(trials):
        s0 = int(rng.integers(0, SENT_PER_DOC - w + 1))
        if any(cs <= s0 and s0 + w - 1 < min(cs + L, SENT_PER_DOC) for cs in starts):
            hits += 1
    return hits / trials


print(f"{'chunk L':>9}{'stride S':>10}{'overlap':>9}{'index x':>9}"
      + "".join(f"{'w=' + str(w):>8}" for w in (1, 3, 6)))
print("-" * 61)
rows = {}
for L, S in CONFIGS:
    overlap = 1 - S / L
    mult = L / S
    rates = [containment_rate(L, S, w) for w in (1, 3, 6)]
    rows[(L, S)] = (mult, rates)
    print(f"{L:>9}{S:>10}{overlap:>8.0%}{mult:>8.2f}x"
          + "".join(f"{r:>8.3f}" for r in rates))

r = {(L, S): rows[(L, S)][1] for L, S in CONFIGS}
print(f"""
Read the w=1 column first: every configuration is 1.000. A single-sentence answer
is inside SOME chunk no matter how you cut, so for fact-lookup queries overlap
buys exactly nothing and costs the index multiplier in full. Systems with a
default 20% overlap serving a mostly fact-lookup workload are paying a fifth of
their index for zero benefit -- and that describes a great many systems.

Now the w=6 column at L=4: every entry is 0.000, including the one with 75%
overlap and a 4x index. OVERLAP CANNOT COMPENSATE FOR A CHUNK SMALLER THAN THE
ANSWER SPAN. No stride makes a four-sentence window contain six sentences. If any
material share of your queries needs a span wider than your chunk, they are not
merely retrieved poorly -- they are unanswerable, and no retrieval depth, no
overlap, and no reranker changes that.

Next, chunk size against overlap as substitutes. At w=3 with NO overlap,
L=4 gives {r[(4, 4)][1]:.3f} and L=16 gives {r[(16, 16)][1]:.3f} -- the larger
chunk contains the span far more often at an index multiplier of 1.00x, i.e. for
free. Buying containment with size is strictly cheaper than buying it with
overlap, whenever the dilution cost of the larger chunk is acceptable.

Finally, when is overlap worth its cost? Compare the same 25% overlap applied at
two sizes, at w=3: it adds {r[(4, 3)][1] - r[(4, 4)][1]:+.3f} at L=4 and only
{r[(16, 12)][1] - r[(16, 16)][1]:+.3f} at L=16, because containment at L=16 was
already {r[(16, 16)][1]:.3f} and there was little left to buy. But at w=6 the
same comparison reverses: {r[(8, 6)][2] - r[(8, 8)][2]:+.3f} at L=8 against
{r[(16, 12)][2] - r[(16, 16)][2]:+.3f} at L=16.

So the rule is not about L. It is about L/w: overlap is worth most when
containment is in the partial regime of eq:span-containment and worth nearly
nothing once L is comfortably above w. Which means you cannot choose an overlap
without knowing w -- and a fixed 20% default, applied without measuring the
answer-span width, is as likely to be wasted as well spent.""")
```

## 9. Practical Example

**Chunk size.** The two query types have different best sizes, and they are not
close. For fact queries ($w=1$), success falls steadily as chunks get bigger.
{{eq:span-containment}} is satisfied at every size, so only dilution matters, and
the best chunk is the smallest one that still makes sense. Synthesis queries
($w=3$) cannot be answered at all by chunks too small to hold the answer. So
containment dominates until the chunk is comfortably bigger than the answer. That
gives a peak in the middle.

This is {{eq:optima-separate}}, measured: **one best size at the edge, one in the
middle.** Fact retrieval falls steadily from 1.000 at one sentence to 0.317 at
twenty-four sentences. Synthesis scores **0.000** below three sentences, peaks at
0.588 at around six, and then falls slowly. In plain words: for single facts,
smaller is always better. For three-sentence answers, tiny chunks fail every
time, and about six sentences works best.

Notice how differently the compromise fails in each direction. Serve fact queries
at the synthesis best size, and you lose about half of them. Serve synthesis
queries at the fact best size, and you lose **all** of them. A one-sentence chunk
cannot hold a three-sentence answer, however deep you search. So no value of $k$
rescues it. **Too large degrades gently; too small fails completely.** When you
have to guess, guess large.

**That is the answer to "what chunk size should I use": the question is
under-specified.** Every published recommendation is correct for the query
distribution its author had. That is why they disagree, and why all of them can
be defended. If you take one thing from this chapter, take this habit: look at
what $w$ is in your query log before you choose $L$.

**Overlap.** There are four findings, and three of them go against standard
practice.

First, at $w=1$, every configuration achieves perfect containment. So **overlap
buys literally nothing for fact-lookup queries**, while still costing the full
index multiplier.

Second, **overlap cannot make up for a chunk that is smaller than the answer.**
At $L=4$ and $w=6$, every configuration scores 0.000. That includes 75% overlap,
which makes the index 4× bigger. Those queries are not retrieved badly. They are
*unanswerable*, and no overlap, retrieval depth or reranker changes that. This is
the sharpest form of the imbalance: making chunks too small is not a gradual
decline. It is a wall.

Third, **a bigger chunk size can replace overlap, and it is free.** At $w=3$ with
no overlap, $L=4$ contains the answer 0.527 of the time, and $L=16$ contains it
0.913 of the time. That is a big gain, at an index multiplier of 1.00× (no extra
index cost at all).

Fourth, **overlap's value depends on $L/w$, not on $L$ alone.** For $w=3$, the
same 25% overlap adds +0.144 at $L=4$ but only +0.087 at $L=16$. That is because
containment at $L=16$ was already 0.913. But at $w=6$ the comparison flips: it
adds +0.096 at $L=8$ and +0.159 at $L=16$. Overlap is worth most in
{{eq:span-containment}}'s partial regime. It is worth almost nothing once $L$ is
comfortably larger than $w$.

**So you cannot choose an overlap without knowing $w$.** A fixed 20% default,
applied without measuring how wide answers are, is as likely to be wasted as well
spent.

> **PRODUCTION TIP:** Before setting overlap, estimate $w$ — the number of
> consecutive sentences a typical answer needs — from twenty real questions. If
> $w$ is 1 for most of them, set overlap to zero and spend the index budget on
> {{ch:rag-advanced-retrieval}}'s parent–child expansion instead, which achieves
> the same thing at retrieval time rather than index time.

## 10. Production Considerations

**Measure $w$ before choosing $L$.** Take twenty real questions, and count how
many consecutive sentences each answer needs. Both equations depend on this
number, and almost nobody has it.

**Add the heading path to the front of the chunk text before embedding.** It is
one line of code, it gives a measurable improvement, and it fixes the "12%
improvement" problem at its source.

**Never split a table row, code block or list item.** This requires the chunker
to use {{ch:rag-ingestion}}'s structure markers.

**Handle uneven sizes in structural chunking.** Split oversized sections
recursively, and merge undersized ones into their neighbours. A 15-token chunk
and a 4,000-token chunk in one index behave completely differently under
{{eq:chunk-dilution}}.

**Store where each chunk came from (its *provenance*)**: the document, the
character positions, and the neighbours. Positions let a citation point to a
passage a human can check. Neighbours are what {{ch:rag-advanced-retrieval}}
expands into.

**Re-chunking makes every embedding useless.** Treat your chunk settings as part
of the index's definition, alongside the embedding model
({{ch:emb-what-they-are}}). Give them version numbers in the same way.

**Log the spread of chunk sizes and statistics about boundaries**, not just a
count. The extremes are where the failures are.

**Set the chunk size from the widest answer you must serve, not the typical
one.** {{sec:9-practical-example}}'s imbalance makes this the right default.
Going too large costs some precision, gently. Going too small makes a whole class
of questions unanswerable at any retrieval depth. Suppose 10% of questions need
four sentences and 90% need one. Sizing for the 90% does not make the 10% worse;
it deletes them. Size for the wide case. Then win back precision with
{{ch:rag-advanced-retrieval}}'s parent–child retrieval, which gives you both
without the compromise.

**Chunk mixed corpora in mixed ways.** Nothing says one index needs one
configuration. You can chunk a codebase by function, a policy manual by section,
and a ticket archive not at all, and they can all share one index perfectly well.
{{eq:mixed-workload-optimum}}'s compromise loss is completely avoidable when the
sub-collections have different natural units. Teams apply one splitter to
everything because the library makes that easy, not because it is right.

## 11. Common Mistakes

**Copying a chunk size from a tutorial.** By {{eq:mixed-workload-optimum}}, that
number reflects someone else's mix of questions.

**Adding overlap by default without measuring $w$.** {{sec:9-practical-example}}
shows it often buys nothing.

**Splitting on character count without respecting sentences.** This produces
chunks that start in the middle of a word. That damages both the embedding and
readability.

**Chunking flat text when structure was available.** {{ch:rag-ingestion}} kept
the structure, so use it.

**Forgetting the heading path.** It is the most common omission and the cheapest
fix.

**One chunk size for a mixed corpus.** A codebase and a policy manual need
different treatment, and nothing forces you to use one configuration.

**Assuming semantic chunking is always better.**
{{sec:6-mathematical-foundation}} explains why it is not.

**Treating re-chunking as a small settings change.** It means embedding
everything again.

## 12. Failure Modes

**Straddled answers.** The answer crosses a boundary, and no chunk contains all
of it. Symptom: the retriever keeps returning a chunk right next to the answer.
Diagnostic: check whether the *neighbour* of the gold sentence (the sentence
that truly holds the answer) was retrieved.

**Dilution misses.** The relevant sentence is buried in a big chunk and never
scores highly. Symptom: recall improves a lot when you make chunks smaller. That
improvement is the test.

**Orphaned chunks.** A chunk that means nothing on its own, such as "as shown
above, this confirms the hypothesis". These are everywhere when heading paths are
missing. It is a {{ch:rag-generation}} failure that looks like a retrieval
failure.

**Table row splitting.** {{ch:rag-ingestion}}'s failure, turning up one stage
later.

**Size explosion in structural chunking.** One document with no headings becomes
a single 40,000-token chunk. It gets retrieved for everything and fits in no
context window.

**Duplicate crowding from overlap.** With high overlap, the top-$k$ results can
be five overlapping windows of the same passage. That is
{{eq:duplicate-slot-loss}} again, but this time you caused it yourself. Remove
overlapping duplicates from the results before building the context.

**Silent re-chunk drift.** A library upgrade changes the default splitter. Chunk
boundaries move, and stored citation positions quietly become wrong.

## 13. Alternatives

**Hierarchical indexing** ({{cite:sarthi2024raptor}}). Index several chunk sizes
and let retrieval choose. **This is the principled answer to
{{eq:mixed-workload-optimum}}.** It refuses the compromise instead of tuning it.
The cost is a summarisation pass over the corpus. See
{{ch:rag-advanced-retrieval}}.

**Parent–child.** Retrieve small chunks for precision. Then, before generation,
expand each to its parent (the larger section it came from) for context. **This
gets both sides of {{eq:chunk-success}} without choosing.** For how simple it is,
it is the most valuable technique in this part.

**Late interaction** ({{cite:khattab2020colbert}}). Skip chunking and keep one
vector per token. This removes the problem, at 10–100× the storage.

**No chunking.** For short documents (support tickets, product entries, emails),
one document is one chunk, and this whole chapter is unnecessary.

**Propositional indexing.** At ingest time, have a language model break the text
into small facts that each stand on their own. It is excellent for $w=1$
retrieval. But it is expensive, and it loses the connections between ideas that
synthesis needs.

**Contextual augmentation.** Before embedding, add a short summary of the whole
document, written by a language model, to the front of each chunk. It is a
cheaper cousin of hierarchical indexing; see {{ch:rag-advanced-retrieval}}.

## 14. Evaluation

**Retrieval success for each query type**, never as one overall number. An
overall number hides {{eq:optima-separate}} completely. It is the average of two
curves with different peaks, and it is a good match for neither.

**Answer-span width $w$**, as a distribution over your query log. It is the key
number of the whole chapter.

**Boundary-straddle rate**: how often the gold answer crosses a chunk boundary.
This directly measures what overlap could buy.

**The spread of chunk sizes**, including the extremes.

**Orphan rate**: the share of chunks that cannot be understood on their own.
Sample fifty and read them. It is the same hour {{ch:rag-ingestion}} asked for,
and it pays off twice.

**Index multiplier** ({{eq:index-multiplier}}), reported next to the benefit it
buys. Then overlap becomes a decision, not a default.

## 15. Advanced Concepts

**The retrieval unit and the generation unit do not have to be the same.**
Separating them dissolves this chapter's central tension. Retrieve a sentence for
precision, then generate from its whole section for context. Parent–child is the
simple form, and hierarchical indexing is the general one. Once you see this, the
search for a single best $L$ looks like a limit you placed on yourself.

**Chunking is a lossy compression of document structure**, just as an embedding
is a lossy compression of meaning. "Lossy" means some information is thrown away.
The same lesson applies: what you throw away decides what becomes unanswerable,
and nothing later in the pipeline can recover it.

**{{eq:chunk-dilution}} is the mean-pooling assumption.** With late interaction
there is no averaging, so dilution disappears. That is exactly why
{{cite:khattab2020colbert}} makes chunk size irrelevant, and exactly why it costs
so much storage.

**Choosing chunks per query is possible, and rarely done.** Nothing forces one
chunking. An index could hold several, and send each query to the right one based
on its predicted $w$. This is {{ch:llm-routing}}'s argument once more, and it has
barely been explored.

**The atom matters more than the size.** Sentences are the usual atom, because
they are the smallest self-contained unit of prose. For code, the atom is a
function. For a table, it is a row. For a chat log, it is one turn. **Choosing
the wrong atom cannot be fixed by choosing a good size.** Yet most discussions of
chunking argue about size while taking the atom for granted.

## 16. Connection to Previous Chapters

{{ch:emb-reranking}}'s single-vector bottleneck is the problem chunking exists to
work around. {{eq:chunk-dilution}} is {{eq:bottleneck}} with the chunk length
written out. {{ch:rag-ingestion}}'s structure markers are what a good chunker
takes in, so the two stages are one design. {{ch:emb-what-they-are}}'s point
about versioning the index definition applies to chunk settings, since
re-chunking means embedding everything again. {{ch:rag-why}}'s context budget is
what chunk size and $k$ spend between them. And {{ch:emb-vector-db}}'s
duplicate-crowding equation comes back as self-inflicted damage when overlap is
high.

## 17. Exercises

1. Derive {{eq:span-containment}} for the case with no overlap. Confirm that
   $L \geq w$ is not enough.
2. From {{eq:chunk-dilution}}, at what $L$ does the signal term fall below the
   background term, for $\bar{s} = 0.3$ and a gold similarity of 0.8?
3. In `chunk-size-tradeoff`, add a $w=6$ query type. Predict where its best size
   lies compared with $w=3$. Then check.
4. Change the same listing to use overlapping chunks. Confirm that
   {{eq:span-containment}} depends on the stride.
5. Weight the two query types 80/20 and compute {{eq:mixed-workload-optimum}}.
   How much worse is the compromise than each type's own best size?
6. In `chunk-overlap`, find the configuration that gives the most $w=3$
   containment per unit of index multiplier. Is it the one with the most overlap?
7. Build structural chunking over a Markdown document and report the spread of
   sizes. What do you do about the extremes?
8. Design a way to measure the boundary-straddle rate for a live system. You
   have query logs and gold answers, but no labels at the level of sentences.

## 18. Interview Questions

1. What chunk size should I use? (The correct answer is a question.)
2. Why do small chunks retrieve better?
3. Why do large chunks answer better?
4. What does overlap buy, and when does it buy nothing?
5. Why is semantic chunking less of a win than it sounds?
6. What must never be split, and why?
7. What metadata belongs on a chunk?
8. Your retriever returns chunks right next to the answer. Diagnose the problem.
9. How would you avoid having to choose a chunk size at all?
10. You change the chunk size. What else has to happen?

## 19. Research Questions

1. Can $w$ be estimated automatically from a query log, without gold answer
   spans? Everything in this chapter depends on it, and nobody measures it.
2. Is there a chunking method that optimises {{eq:chunk-success}} directly,
   instead of just one of its factors as semantic chunking does?
3. Choosing chunks per query from an index with several sizes: how much of
   {{eq:mixed-workload-optimum}}'s compromise loss does it win back? Can you
   predict the right size before retrieval?
4. Propositional indexing is excellent for $w=1$ but loses the narrative
   structure. Is there a way of breaking text up that keeps both?
5. Chunking and ingestion are one design split into two stages. What would a
   combined approach look like, and would it beat the pipeline?

## 20. Chapter Summary

Chunking is **the choice of retrieval unit**, and the single-vector bottleneck
forces it on you. A document with several meanings cannot be one vector. So you
either keep many vectors (expensive) or cut the document up (free). Chunking is
the second option. It turns "how do I represent this document?" into "where do I
cut?".

Two forces set the size. **Dilution** ({{eq:chunk-dilution}}) weakens the signal
as $1/L$ and pushes chunks smaller. **Containment** ({{eq:span-containment}})
needs $L \gtrsim 2w$ for an answer spanning $w$ atoms, and pushes chunks larger.
Their product ({{eq:chunk-success}}) has a peak in the middle, and where that peak
sits depends on $w$. **And $w$ is a property of the query, not the corpus.**

Measured, the best sizes for fact-lookup and synthesis questions are not close.
One sits at the smallest chunk that makes sense, the other in the middle
({{eq:optima-separate}}). **So "what chunk size should I use?" is
under-specified.** Every published recommendation is right for its author's
workload. The useful habit is to measure $w$ from twenty real questions before
you choose $L$.

Overlap is a hedge, and its value has been overstated. It buys **nothing** at
$w=1$, while costing the full index multiplier. It buys nothing at all when
$L < w$, where containment is 0.000 at any stride. A bigger chunk size can stand
in for it for free. And its value depends on $L/w$ rather than $L$: it is largest
in {{eq:span-containment}}'s partial regime and tiny once $L$ is comfortably above
$w$. **A fixed 20% default chosen without measuring $w$ is as likely to be wasted
as well spent.**

The way out is to stop choosing. Parent–child retrieval and hierarchical indexing
({{cite:sarthi2024raptor}}) separate the retrieval unit from the generation unit.
They refuse {{eq:mixed-workload-optimum}}'s compromise instead of tuning it. That
is the subject of {{ch:rag-advanced-retrieval}}, and it is the best answer this
part has.

## 21. Further Reading

{{cite:sarthi2024raptor}} for hierarchical indexing, the principled response to
this chapter's central trade-off. Read Sections 3 and 4.
{{cite:khattab2020colbert}} for the alternative that removes chunking entirely,
and for the storage cost of doing so.
{{cite:gao2023ragsurvey}} for the standard map of chunking strategies. It is a
good map, but it does not address the size question.
{{cite:liu2023lost}} matters here indirectly. Chunk size decides how many chunks
fill the context, and that decides where in the context the good one sits.
{{cite:lewis2020rag}} used 100-word passages throughout. A surprising amount of
the field's default sizing traces back to that one choice, not to any
measurement.
