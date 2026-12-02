---
id: rag-advanced-retrieval
number: 112
part: XII
tier: full
status: draft
requires: [rag-chunking, rag-generation, rag-query-understanding, rag-indexing,
           emb-reranking, emb-hybrid]
provides: [parent-child-retrieval, retrieval-generation-decoupling,
           contextual-chunk-augmentation, hierarchical-retrieval,
           sentence-window, orphan-chunks, multi-granularity-index]
citations: [sarthi2024raptor, khattab2020colbert, liu2023lost, gao2023ragsurvey,
            cormack2009rrf, lewis2020rag]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- State the one idea behind every technique in this chapter: **the retrieval unit
  and the generation unit need not be the same object**. The *retrieval unit* is
  the piece of text you search over. The *generation unit* is the piece of text
  you paste into the model's prompt so it can write an answer.
- Derive three techniques from that one idea: parent–child, sentence-window, and
  hierarchical retrieval. Each is explained below.
- Measure a parent–child index against flat chunking. You will test it on both
  query types that {{ch:rag-chunking}} showed have incompatible optima, meaning
  their best chunk sizes are far apart.
- Explain what an orphaned chunk is, and fix it with contextual augmentation.
- Price each technique in three currencies: index size, ingest cost (the work to
  build the index), and latency (how long a query takes).

## 2. Why This Matters

{{ch:rag-chunking}} ended in a real dilemma. Small chunks retrieve precisely but
answer incompletely. Large chunks answer completely but retrieve imprecisely. The
two query types have best sizes that are not close to each other. So the
compromise in {{eq:mixed-workload-optimum}} satisfies nobody. In plain words: a
size that is halfway between the two is a bit bad at both jobs.

That dilemma exists **only because one object was doing two jobs.** A chunk is
the thing that gets embedded and searched. It is also the thing that gets pasted
into the prompt. Nothing says those have to be the same piece of text.

Once you separate them, the dilemma goes away:

> **Retrieve the sentence. Generate from the section.**

You get precision from the small unit and completeness from the large one, with
no compromise between them. {{sec:9-practical-example}} measures this against
both flat baselines. It beats both of them on both query types. That is unusual
enough to be worth checking carefully. It is also why this is the most valuable
chapter in the part for how little complexity it adds.

{{maturity:MATURE}} Parent–child and sentence-window retrieval are standard and
simple, and people use them less than they should. {{maturity:EMERGING}}
Hierarchical summarisation indexes work well. But they carry an ingest cost (the
cost of building them) that papers rarely put a price on.

## 3. Prerequisites

You will lean on several earlier chapters:

- {{ch:rag-chunking}}, for the dilemma this chapter solves, and for
  {{eq:chunk-dilution}} and {{eq:span-containment}}.
- {{ch:rag-generation}}, for the context budget. That is the limited number of
  tokens you can send to the model, and the larger unit spends more of it.
- {{ch:emb-reranking}}, for the single-vector bottleneck: one vector can only
  hold so much about a long text.
- {{ch:rag-indexing}}, for the neighbour pointers that let you expand a small
  chunk into a larger one.
- {{ch:rag-query-understanding}}, for what the query looks like by the time it
  reaches retrieval.

## 4. Intuitive Explanation

### One object, two jobs

The retrieval unit must be **small and specific**. Here is why.
{{eq:chunk-dilution}} says a chunk's embedding is roughly the average of its
content. So a relevant sentence buried in a long passage adds only a little to the
vector. Think of one drop of dye in a bucket of water: the colour is barely
there.

The generation unit must be **large and complete**. A sentence read on its own is
often meaningless. Take *"this improved throughput by 12%"*. What is "this"?
Which throughput? Also, {{eq:span-containment}} says that an answer spread over
several sentences must reach the model whole. Half an answer is not an answer.

**These are opposite needs, and there is no reason to meet both with one piece of
text.** So you index the sentence. When it is retrieved, you look up the
paragraph or section it came from, and you send *that* to the model.

```text
   INDEXED (small)                    SENT TO THE MODEL (large)
   ───────────────────────            ─────────────────────────────
   "throughput improved 12%"    →     [full section: depot consolidation,
                                       the metric definition, the caveat,
                                       and the 12% figure in context]
```

The decision about what to retrieve was made on a precise vector. The model, in
turn, was given enough text to be right. The only new thing you need is a pointer
from each chunk to its parent. {{ch:rag-chunking}} already asked you to store
that.

### Orphaned chunks

This is the second problem the chapter fixes. In practice it is the more common
one.

Picture a chunk that says *"as noted above, this reduced latency substantially"*.
It is **unretrievable and unusable**. It is unretrievable because its embedding
contains no topic: there is nothing for a query to match. It is unusable because a
reader cannot tell what "this" refers to. We call such a chunk an *orphan*: it has
lost the context it came from. Split any document at a fixed size and a large
fraction of chunks look like this.

The fix is to **give the chunk its context before you embed it**. You can put the
heading path in front of it ({{ch:rag-ingestion}}). The heading path is the list
of headings above the chunk, such as "Q3 report > EMEA > Logistics". You can also
put a short summary of the whole document in front, or both. The chunk's vector
then carries the topic, even though the chunk's own text does not.
{{sec:9-practical-example}} measures how much that recovers.

**This is the cheapest technique in the chapter, and the one people skip most
often.** The change is one line of string joining. It does not look like
engineering, so people do not take it seriously.

### The unifying frame

Every technique here is one choice of *what to index* paired with *what to send*:

| Technique | Indexed | Sent |
|---|---|---|
| flat chunking | the chunk | the same chunk |
| sentence-window | a sentence | the sentence ± $n$ neighbours |
| parent–child | a small chunk | its parent section |
| contextual augmentation | chunk + prepended context | the chunk |
| hierarchical | every level | the level that matched |
| late interaction | every token | the document |

Read the last row. {{ch:emb-reranking}}'s ColBERT is the extreme end of the same
scale. It indexes at the finest possible grain (every token) and generates from
the whole document. That is why it costs what it costs. In plain words: all these
methods sit on one slider, from "index big pieces" to "index tiny pieces".

## 5. Formal Explanation

### 5.1 Decoupling

Let $\text{idx}(\cdot)$ be the text that gets embedded, and $\text{gen}(\cdot)$ the
text sent to the model. Flat chunking says both are just the chunk itself:

$$ \text{idx}(c) = \text{gen}(c) = c $$ (eq:flat-coupling)

Every technique in this chapter relaxes that rule. Now retrieval quality depends
on $\text{idx}$, and answer quality depends on $\text{gen}$:

$$ \Prob[\text{answerable}] = \underbrace{\Prob\big[c \text{ retrieved} \mid \text{idx}(c)\big]}_{\text{wants small}} \times \underbrace{\Prob\big[\text{answer} \subseteq \text{gen}(c)\big]}_{\text{wants large}} $$ (eq:decoupled-success)

In plain words: the chance you can answer is the chance you find the right chunk,
times the chance that what you send contains the whole answer. The first factor
wants a small unit. The second wants a large one.

Compare this with {{eq:chunk-success}}. There, both factors were driven by the
same chunk length $L$, so improving one hurt the other. **Here the two factors are
independent, and you can push each one to its best value separately.** That is
the whole content of the chapter. It is also why the result in
{{sec:9-practical-example}} is not just a better compromise. It is a strict
improvement: better on every count, not a trade.

### 5.2 Parent–child

You index *children* of size $L_c$ and send *parents* of size $L_p \gg L_c$. (The
sign "≫" means "much larger than".) A child is a small piece, such as a sentence.
Its parent is the larger piece it sits inside, such as a section.

$$ \text{recall} \approx R(L_c) \big|_{\text{small}}, \qquad \text{containment} \approx \Prob[\text{span} \subseteq \text{parent}] \big|_{L_p} $$ (eq:parent-child-factors)

In plain words: how often you find the right thing depends on the small child
size. How often the sent text holds the whole answer depends on the large parent
size.

The costs are modest. There are three:

- **Index size** is set by the child size $L_c$. You store more chunks than a flat
  index at $L_p$ (big pieces) would. But you store the same number as a flat index
  at $L_c$ (small pieces).
- **Context tokens** are set by the parent size $L_p$. So if you retrieve $k$
  children, sending them costs up to $k L_p$ tokens rather than $k L_c$. **This is
  the real price.** It eats into {{ch:rag-generation}}'s budget.
- **Deduplication becomes mandatory.** Deduplication means removing repeats.
  Several retrieved children often share one parent. If you send that parent once
  per child, you waste the budget on the same text again and again.

$$ \text{effective context} = \sum_{p \in \text{unique parents}} L_p \;\ll\; k L_p \quad \text{when children cluster} $$ (eq:parent-dedup-saving)

In plain words: you only pay once for each different parent. When many children
come from the same few parents, the real cost is far below the worst case.

Children clustering in one parent is *good news*. If several retrieved children
sit in the same parent, that is evidence the parent is relevant. It also makes the
token cost far lower than the simple upper bound suggests.

### 5.3 Contextual augmentation

Here you embed the chunk with some context stuck on the front. But you send the
chunk alone:

$$ \text{idx}(c) = \text{context}(c) \Vert c, \qquad \text{gen}(c) = c $$ (eq:contextual-augmentation)

(The symbol "‖" means "joined together", one text followed by the other.)

What does this do to the embedding? Use {{eq:chunk-dilution}}'s mean-pooling model,
where the embedding is the average over the text. Let the context have length
$L_x$. Then:

$$ \hat{f}(\text{idx}(c)) \approx \frac{L_c}{L_c + L_x}\hat{f}(c) + \frac{L_x}{L_c + L_x}\hat{f}(\text{context}) $$ (eq:augmentation-mix)

In plain words: the new vector is a blend of the chunk's own vector and the
context's vector. Each gets a share in proportion to its length. If the context is
short, the chunk dominates. If the context is long, the context dominates.

**This cuts both ways, and that trade is the whole design question.** Take an
orphan chunk whose own text carries no topic. The context part supplies one, and
retrieval becomes possible at all. Now take a chunk that was already specific. The
context part *dilutes* it, watering down what made it special. And if every chunk
in a document gets the same text on the front, every chunk in that document moves
toward a common point. That is {{ch:emb-what-they-are}}'s anisotropy (vectors
bunching up in one direction), arriving by choice rather than by accident.

$$ L_x \ll L_c \quad\text{is the design constraint} $$ (eq:context-length-constraint)

In plain words: the context you add must be much shorter than the chunk itself.

A heading path costs a handful of tokens and meets this rule easily. A 200-token
document summary stuck on a 100-token chunk does not: the summary is twice as long
as the chunk. That is a common way to make retrieval worse while believing you
made it better.

### 5.4 Hierarchical retrieval

{{cite:sarthi2024raptor}} takes the idea further. You group similar chunks into
clusters and write a summary of each cluster. Then you cluster the summaries, and
summarise those, and so on up to one top summary. You index **every level**. A
query then matches at whatever grain suits it: a detail matches at the leaves (the
original chunks), and a broad theme matches near the root (the top).

$$ \mathcal{I} = \bigcup_{\ell=0}^{L} \mathcal{I}_\ell, \qquad |\mathcal{I}| \approx |\mathcal{I}_0| \cdot \frac{1}{1 - 1/b} $$ (eq:hierarchical-index-size)

This holds for a branching factor $b$. The branching factor is how many items feed
into each summary. So a tree over the leaves costs about $b/(b-1)$ times the leaf
index alone. For $b = 5$ that is 25% more. In plain words: if each summary covers
five chunks, the extra summaries add only a quarter to the index size.

**The index cost is small. The ingest cost is not.** To build the tree you need
one LLM summarisation call for every internal node (every summary in the tree):

$$ C_{\text{build}} \approx \frac{N_{\text{chunks}}}{b - 1} \times C_{\text{summarise}} $$ (eq:hierarchical-build-cost)

This is the number papers leave out. It is also the number that decides whether
the technique is affordable for your corpus. And it is a **recurring** cost, not a
one-off. When a document is edited, every summary above it becomes out of date and
must be rebuilt.

## 6. Mathematical Foundation

### 6.1 Why parent–child beats both flat baselines

This is not obvious, so it is worth working through. Flat chunking at size $L$
gets {{eq:chunk-success}}'s product, with both factors tied to the same $L$:

$$ S_{\text{flat}}(L) = R(L) \cdot C(L), \qquad R \searrow L,\; C \nearrow L $$ (eq:flat-tradeoff)

The arrows say: retrieval quality R goes down as the chunk grows, and containment
C goes up. So $\max_L S_{\text{flat}}$, the best flat score, is a compromise
somewhere in the middle. Parent–child instead achieves

$$ S_{\text{pc}} = R(L_c) \cdot C(L_p) $$ (eq:parent-child-product)

where $L_c$ and $L_p$ are chosen independently. Since $R$ is best at a small $L$
and $C$ is best at a large $L$, you get:

$$ S_{\text{pc}} = \max_{L_c} R(L_c) \cdot \max_{L_p} C(L_p) \;\geq\; \max_L \big[R(L) C(L)\big] = S_{\text{flat}} $$ (eq:pc-dominance)

**The product of the best values is at least the best value of the product.** In
plain words: if you can pick the best R and the best C separately, you do at least
as well as when you are forced to pick one size for both. The two sides are equal
only if R and C are both best at the same $L$. {{ch:rag-chunking}} measured this
and found they are not.

An analogy: you need shoes for running and shoes for a wedding. One pair that
does both is a compromise. Two pairs, each the best at its job, beat it.

> **MATH NOTE:** {{eq:pc-dominance}} assumes $R$ and $C$ are *separable*. That
> means the child size affects only retrieval, and the parent size affects only
> containment. That assumption has a limit, and {{sec:9-practical-example}} finds
> it. $R(L_c)$ does not always get worse as the child grows, for every query. A
> query about a six-sentence span is itself a *broad* object. A two-sentence child
> is a poor key for it, because a small piece does not look like a wide question.
> **The child must be large enough to be a good key at the query's grain.** That
> is a link between the two sizes which {{eq:pc-dominance}} does not model. It is
> also the argument for indexing at several child sizes rather than one
> ({{sec:5-formal-explanation}}'s hierarchical case).

### 6.2 The token cost, honestly

{{eq:pc-dominance}} is an argument about quality. It ignores the budget.
Parent–child spends more context on each retrieved item. So at a fixed budget B,
it retrieves fewer items:

$$ k_{\text{pc}} = \frac{B}{\bar{L}_p} \;<\; \frac{B}{L_c} = k_{\text{flat}} $$ (eq:parent-child-budget)

Here $\bar{L}_p$ is the *deduplicated* parent cost from
{{eq:parent-dedup-saving}}: the average cost per parent after repeats are removed.
So the comparison is only fair at an equal budget. {{sec:9-practical-example}}
runs it that way. A technique that wins by spending more tokens has not been
shown to win. It has only been shown to spend more.

The good news comes from {{ch:rag-generation}}'s {{eq:marginal-chunk-value}}.
Marginal value means the extra value of one more chunk. The value of the
$k$-th chunk is small, and past some point it is negative: it adds noise. So
swapping several mediocre chunks for one complete one usually wins **on both
counts**, quality and cost.

### 6.3 When augmentation helps and when it hurts

Start from {{eq:augmentation-mix}}. Adding context improves retrieval of chunk $c$
when the context's pull toward the query is bigger than what it pushes out:

$$ \frac{L_x}{L_c + L_x}\big[s(q, \text{context}) - s(q, c)\big] > 0 \iff s(q, \text{context}) > s(q, c) $$ (eq:augmentation-condition)

Here s(q, x) means the similarity between the query and the text x.

**So augmentation helps exactly the chunks whose own text is less on-topic than
their document is.** Those are orphans, continuations, tables of numbers, and code
fragments. And it *hurts* chunks that are more specific than their document.
Those are exactly the most informative ones.

You do not have to choose one or the other. Notice that $L_x$, the context length,
scales the effect, compared with the chunk length $L_c$. Keep $L_x \ll L_c$ and the harm stays small, while the benefit
to orphans is still large. Why? For an orphan, $s(q, c) \approx 0$: its own text
matches nothing. So any positive context term is pure gain. That is
{{eq:context-length-constraint}}, now derived rather than just stated.

## 7. Internal Mechanics

```mermaid {#fig:decoupled-retrieval caption="The one idea, drawn. Everything indexed is small and specific; everything sent is large and complete; a pointer connects them. The dashed path is deduplication, which is not optional once several children can share a parent."}
flowchart LR
    D["document"] --> P["parents:<br/>sections / paragraphs"]
    P --> C["children:<br/>sentences / small chunks"]
    C -->|"embed the CHILD"| I[("index")]
    Q["query"] --> I
    I -->|"top-k children"| L["look up parents<br/>via pointer"]
    L -.->|"dedupe: children<br/>often share a parent<br/>(eq:parent-dedup-saving)"| L
    L -->|"send the PARENT"| G["generation"]
    P -.->|"stored, not indexed"| L
```

### 7.1 Sentence-window: the cheapest version

You index each sentence. When a sentence is retrieved, you send it plus $n$
neighbouring sentences on each side. This needs no parent structure at all. You
only need the position pointers {{ch:rag-chunking}} already asked for. It is the
right first thing to try, because it is roughly ten lines of code.

The window size $n$ is {{eq:span-containment}}'s $w$ made explicit. Set it from
the answer-span width you measured: how many sentences a typical answer covers. A
**symmetric** window, with the same number of sentences before and after, is the
right default. Answers can run in either direction from the sentence that
matched.

### 7.2 Parent selection

Which parent to send is a real choice, and each option has its own cost:

| Parent | Typical size | When |
|---|---|---|
| the paragraph | 100–200 tokens | dense corpora, tight budgets |
| the section | 300–800 tokens | the usual default |
| the document | unbounded | only for short documents |

**Sending the whole document is the failure to watch for.** It works in testing,
on short documents. Then it blows the budget on the first long one. The symptom is
a truncation ({{ch:rag-generation}}), where the end of the text is silently cut
off, rather than a visible error.

A useful refinement is a **size-capped parent**. You start from the child and
expand outward until you hit a token limit, while respecting section boundaries.
This puts a ceiling on the cost without forcing every parent to be the same size.
That is what makes it work on corpora where documents vary a lot in shape.

### 7.3 What to prepend, in order of value

For {{eq:contextual-augmentation}}, here are the options, ranked by benefit per
token:

1. **The heading path.** It costs a handful of tokens. You already have it from
   {{ch:rag-ingestion}}. It fixes most orphans. Always do this.
2. **The document title.**
3. **A one-sentence document summary.** This needs one LLM call per *document*,
   not per chunk, so the cost is modest.
4. **An LLM-written context sentence for each chunk.** For example: "This section
   of the Q3 EMEA report discusses depot consolidation." This gives the best
   quality. But it costs one call per *chunk*, which makes it the expensive tier.

**Stop at the level your measurements justify.** The first item is nearly free
and captures most of the benefit. The fourth is a large ingest bill. Adopt it only
after you have shown the cheaper tiers are not enough.

## 8. Implementation

The first listing builds a toy corpus and compares flat chunking with
parent–child at the same context budget. Read its docstring and printed notes
for what it shows.

```python {tier=A name=parent-child-retrieval}
"""Decoupling the retrieval unit from the generation unit.

ch:rag-chunking found that fact-lookup and synthesis queries have incompatible
optimal chunk sizes, so a single flat size is a compromise. Parent-child breaks
the tie: embed SMALL children for precision, send their LARGE parent for
completeness (eq:decoupled-success).

eq:pc-dominance predicts this dominates flat chunking rather than trading against
it. The comparison is run at an EQUAL CONTEXT BUDGET, because a technique that
wins by spending more tokens has not been shown to win.
"""
import numpy as np

rng = np.random.default_rng(5)

N_DOC, SENT_PER_DOC, DIM = 150, 48, 48
N_TOPIC, N_QUERY = 40, 600
BUDGET = 24                     # sentences of context, identical for all strategies

topics = rng.normal(size=(N_TOPIC, DIM))
topics /= np.linalg.norm(topics, axis=1, keepdims=True)


def unit(x):
    return x / np.linalg.norm(x, axis=-1, keepdims=True)


sent = np.zeros((N_DOC, SENT_PER_DOC, DIM))
for d in range(N_DOC):
    t = rng.integers(0, N_TOPIC)
    for s in range(SENT_PER_DOC):
        if rng.random() < 0.12:
            t = rng.integers(0, N_TOPIC)
        sent[d, s] = 0.7 * topics[t] + 0.35 * rng.normal(size=DIM)
sent = unit(sent)


def build(chunk_size):
    vecs, spans = [], []
    for d in range(N_DOC):
        for start in range(0, SENT_PER_DOC, chunk_size):
            end = min(start + chunk_size, SENT_PER_DOC)
            vecs.append(sent[d, start:end].mean(axis=0))
            spans.append((d, start, end))
    return unit(np.array(vecs)), spans


INDEXES = {L: build(L) for L in (1, 2, 6, 12)}


def evaluate(strategy, width):
    """Success = the CONTEXT SENT to the model contains the whole answer span,
    within a fixed budget of BUDGET sentences."""
    hits = 0
    for _ in range(N_QUERY):
        d = int(rng.integers(0, N_DOC))
        s0 = int(rng.integers(0, SENT_PER_DOC - width + 1))
        target = (s0, s0 + width)
        q = unit(sent[d, s0:s0 + width].mean(axis=0)
                 + rng.normal(scale=0.12, size=DIM))
        sent_spans = strategy(q)
        for (cd, cs, ce) in sent_spans:
            if cd == d and cs <= target[0] and target[1] <= ce:
                hits += 1
                break
    return hits / N_QUERY


def flat(chunk_size):
    """Retrieve top-k chunks of a single size, k set by the budget."""
    vecs, spans = INDEXES[chunk_size]
    k = max(1, BUDGET // chunk_size)

    def go(q):
        top = np.argpartition(-(vecs @ q), min(k, len(vecs) - 1))[:k]
        return [spans[i] for i in top]
    return go


def parent_child(child_size, parent_size):
    """Embed children; return their PARENTS, deduplicated (eq:parent-dedup-saving),
    taking as many as the budget allows."""
    vecs, spans = INDEXES[child_size]

    def go(q):
        order = np.argsort(-(vecs @ q))
        out, seen, spent = [], set(), 0
        for i in order:
            d, cs, _ = spans[i]
            p_start = (cs // parent_size) * parent_size
            key = (d, p_start)
            if key in seen:
                continue                      # dedupe: children share parents
            if spent + parent_size > BUDGET:
                break
            seen.add(key)
            out.append((d, p_start, min(p_start + parent_size, SENT_PER_DOC)))
            spent += parent_size
        return out
    return go


STRATEGIES = {
    "flat, L=1":              flat(1),
    "flat, L=2":              flat(2),
    "flat, L=6":              flat(6),
    "flat, L=12":             flat(12),
    "parent-child, 1 -> 6":   parent_child(1, 6),
    "parent-child, 1 -> 12":  parent_child(1, 12),
    "parent-child, 2 -> 12":  parent_child(2, 12),
}

print(f"context budget: {BUDGET} sentences for every strategy\n")
print(f"{'strategy':<26}{'fact (w=1)':>13}{'synth (w=3)':>14}"
      f"{'synth (w=6)':>14}{'mean':>8}")
print("-" * 76)
rows = {}
for name, strat in STRATEGIES.items():
    r = [evaluate(strat, w) for w in (1, 3, 6)]
    rows[name] = r
    print(f"{name:<26}{r[0]:>13.3f}{r[1]:>14.3f}{r[2]:>14.3f}"
          f"{np.mean(r):>8.3f}")

best_flat = max((n for n in rows if n.startswith("flat")),
                key=lambda n: np.mean(rows[n]))
best_pc = max((n for n in rows if n.startswith("parent")),
              key=lambda n: np.mean(rows[n]))
print(f"""
best flat:          {best_flat}  (mean {np.mean(rows[best_flat]):.3f})
best parent-child:  {best_pc}  (mean {np.mean(rows[best_pc]):.3f})

Look at the flat rows first and you can see ch:rag-chunking's dilemma laid out:
L=1 is unbeatable on fact queries and scores ZERO on w=6, because a one-sentence
chunk cannot contain a six-sentence answer. L=12 is the reverse. Every flat row
is good at one end of the table and bad at the other, and the best flat
compromise is mediocre everywhere.

The parent-child rows win the mean decisively, and they do it in the way
eq:pc-dominance predicts: they hold the fact column at 1.000 -- which only the
tiny flat chunks manage -- while scoring on synthesis queries, which those tiny
chunks cannot do at all. Two jobs, two units, no compromise between them.

Note that this is at an EQUAL CONTEXT BUDGET. Parent-child sends larger units, so
it sends fewer of them (eq:parent-child-budget), and it still wins. It affords
that through deduplication: when several retrieved children fall in one parent,
that parent is sent once -- and child clustering is itself evidence the parent is
relevant, so the discount arrives exactly when the technique is most likely to be
right.

But read the w=6 column before concluding the technique dominates everywhere,
because it does not. Flat L=12 beats every parent-child configuration there, and
the reason is a coupling eq:pc-dominance does not model. That equation treats
R(L_c) as maximised at the smallest child, which is true for a NARROW query and
false for a wide one: a question whose answer spans six sentences is itself a
broad object, and a two-sentence child is a poor key for it. Retrieval ranks
children by similarity, and a small child simply does not look like a wide query.

So the honest statement is narrower than the clean one. Decoupling removes the
containment constraint entirely -- that part is unconditional, and it is why the
fact and w=3 columns are so strong. It does NOT remove the requirement that the
indexed unit be a good key at the query's granularity, and when queries vary
widely in span, one child size cannot serve all of them.

Which is an argument for indexing at SEVERAL child sizes rather than one, and
that is exactly what hierarchical indexing does (eq:hierarchical-index-size).
This listing is the motivation for the next technique rather than a refutation of
this one: parent-child fixes the completeness half of ch:rag-chunking's dilemma
outright and leaves a residue of the retrieval half, which multi-granularity
indexing addresses at a cost eq:hierarchical-build-cost prices.""")
```

The second listing tests contextual augmentation. It checks what happens to
orphan chunks and to specific chunks as you add more and more context.

```python {tier=A name=contextual-augmentation}
"""Orphan chunks, and the one-line fix.

Split a document at a fixed size and many chunks are ORPHANS: their text alone
carries no topic -- "as noted above, this reduced latency substantially". They are
unretrievable, because their embedding contains nothing to match, and unusable,
because a reader cannot resolve the reference.

Prepending context before embedding (eq:contextual-augmentation) supplies the
missing topic. eq:augmentation-condition predicts this helps orphans and HURTS
already-specific chunks, and eq:context-length-constraint predicts the harm is
bounded by keeping the prepended text short. We test all three claims.
"""
import numpy as np

rng = np.random.default_rng(29)

N_DOC, CHUNK_PER_DOC, DIM = 400, 12, 48
N_QUERY, K = 800, 10
ORPHAN_RATE = 0.35              # chunks whose own text carries no topic

topics = unit_doc = rng.normal(size=(N_DOC, DIM))
doc_topic = unit_doc / np.linalg.norm(unit_doc, axis=1, keepdims=True)


def unit(x):
    return x / np.linalg.norm(x, axis=-1, keepdims=True)


# A chunk's OWN content: specific chunks carry the document topic plus their own
# detail; orphans carry detail only -- no topic at all.
is_orphan = rng.random((N_DOC, CHUNK_PER_DOC)) < ORPHAN_RATE
detail = unit(rng.normal(size=(N_DOC, CHUNK_PER_DOC, DIM)))
own = np.where(is_orphan[..., None],
               detail,
               unit(0.75 * doc_topic[:, None, :] + 0.45 * detail))
own = unit(own)


def augmented(context_weight):
    """eq:augmentation-mix: mix the chunk's own vector with its document's.
    context_weight is L_x / (L_c + L_x) -- the share of the embedded text that
    is prepended context."""
    return unit((1 - context_weight) * own
                + context_weight * doc_topic[:, None, :])


def evaluate(vecs):
    """Retrieve for queries aimed at a specific chunk; report separately for
    orphan and specific targets."""
    flat = vecs.reshape(-1, DIM)
    hits = {"orphan": [0, 0], "specific": [0, 0]}
    for _ in range(N_QUERY):
        d = int(rng.integers(0, N_DOC))
        c = int(rng.integers(0, CHUNK_PER_DOC))
        # The query knows the topic and the detail -- it is a real question about
        # this chunk's content, phrased by someone who knows the document.
        q = unit(0.7 * doc_topic[d] + 0.7 * detail[d, c]
                 + rng.normal(scale=0.20, size=DIM))
        top = np.argpartition(-(flat @ q), K)[:K]
        kind = "orphan" if is_orphan[d, c] else "specific"
        hits[kind][0] += int(d * CHUNK_PER_DOC + c in top)
        hits[kind][1] += 1
    return {k: v[0] / v[1] for k, v in hits.items()}


print(f"{ORPHAN_RATE:.0%} of chunks are orphans (own text carries no topic)\n")
print(f"{'prepended context share':>24}{'orphan chunks':>16}"
      f"{'specific chunks':>18}{'overall':>10}")
print("-" * 70)
for w in [0.0, 0.10, 0.20, 0.35, 0.50, 0.70]:
    r = evaluate(augmented(w))
    overall = ORPHAN_RATE * r["orphan"] + (1 - ORPHAN_RATE) * r["specific"]
    print(f"{w:>24.2f}{r['orphan']:>16.3f}{r['specific']:>18.3f}{overall:>10.3f}")

print("""
The top row is unaugmented chunking, and the orphan column is why this chapter
has a second listing. Those chunks are in the index, they are perfectly good
text, and they are close to unretrievable -- their embedding contains no topic to
match, so a query about their document lands anywhere else.

Adding context rescues them, steeply at first. That is eq:augmentation-condition
in the regime where s(q, context) >> s(q, chunk): for an orphan the chunk's own
similarity is near zero, so any positive context term is a gain.

Now read the specific column, which is the cost nobody prices. It declines
monotonically, because the same mixing that supplies a missing topic DILUTES one
that was already there -- and worse, every chunk in a document is being pulled
toward the same point, which is ch:emb-what-they-are's anisotropy arriving by
choice rather than by accident. At high context share the chunks of a document
become nearly indistinguishable from each other, and retrieval can find the right
document while being unable to find the right chunk within it.

The overall column has an interior optimum, and it sits at a SMALL context share.
That is eq:context-length-constraint derived rather than asserted: a heading path
of a few tokens prepended to a hundred-token chunk lands near the left of this
table, captures most of the orphan gain, and costs the specific chunks almost
nothing. A two-hundred-token document summary prepended to the same chunk lands
on the right, and is a common way to make retrieval worse while believing you
improved it.""")
```

## 9. Practical Example

**Parent–child.** The flat rows lay out {{ch:rag-chunking}}'s dilemma plainly.
$L=1$ (one-sentence chunks) is unbeatable on fact queries. But it scores **zero**
on $w=6$, the queries whose answer spans six sentences. A one-sentence chunk
cannot contain a six-sentence answer. $L=12$ is the reverse. And the best flat
compromise is mediocre at both ends.

The parent–child rows win the mean (the average over query types) clearly: 0.534
against the best flat setting's 0.336. In plain words, parent–child gets the whole
answer into the prompt on just over half of queries. The best flat setting does it
on about a third. They win the way {{eq:pc-dominance}} predicts. They hold the
fact column at **1.000**, a perfect score, which only the one-sentence chunks
manage. And they still score on synthesis queries, which those tiny chunks cannot
answer *at all*. Two jobs, two units, no compromise between them.

The comparison runs at an **equal context budget**. Parent–child sends larger
units, so it sends fewer of them ({{eq:parent-child-budget}}). It still wins. It
can afford that because of deduplication. When several retrieved children fall in
one parent, that parent is sent once. And **children clustering together is
itself evidence the parent is relevant**. So the discount shows up exactly when
the technique is most likely to be right.

**But the $w=6$ column is where the clean claim breaks, and that is the more useful
finding.** Flat $L=12$ scores 0.280 there, against 0.177 for the best parent–child
setting. The reason is a link between the sizes that {{eq:pc-dominance}} does not
model. It treats $R(L_c)$ as best at the smallest child. That holds for a narrow
query and fails for a wide one. **A question whose answer spans six sentences is
itself a broad object, and a two-sentence child is a poor key for it.** Retrieval
ranks children by similarity, and a small child does not look like a wide query.
It is like looking for a whole chapter by searching for one sentence of it.

So the honest claim is narrower than the tidy one. **Decoupling removes the
containment constraint completely.** That part holds with no conditions, which is
why the fact column and the $w=3$ column are so strong. It does *not* remove the
need for the indexed unit to be a good key at the query's grain. And one child
size cannot serve queries whose spans vary widely.

> **IMPORTANT:** That leftover problem is the argument for indexing at *several*
> child sizes. That is what hierarchical indexing does
> ({{eq:hierarchical-index-size}}), at a cost {{eq:hierarchical-build-cost}}
> prices. Read this listing as the reason for that technique, not as a
> disproof of this one. Parent–child fixes the completeness half of
> {{ch:rag-chunking}}'s dilemma outright. It leaves a smaller remainder of the
> retrieval half.

**Contextual augmentation.** The row without any added context shows why orphans
deserve attention. Those chunks are in the index. They are perfectly good text. Yet
they are close to unretrievable, because their embedding contains no topic for a
query to match.

Adding context rescues them steeply. This is {{eq:augmentation-condition}} in the
case where the chunk's own similarity is near zero. Any positive context term is
then a gain.

The specific-chunk column is **the cost nobody prices.** It falls from 0.936 to
0.737 across the sweep. That is a drop of about a fifth. The same mixing that
supplies a missing topic waters down a topic that was already there. Every chunk
in a document gets pulled toward one point. That is {{ch:emb-what-they-are}}'s
anisotropy arriving *by choice*.

**The clearest evidence for that cause is the last row, where the orphan column
falls too** (0.912, down from 0.973). Augmentation stops helping even the chunks
it exists to help. Once every chunk in a document embeds near the document's
centre point, an orphan cannot be told apart from its sibling chunks either. So
the problem is not just "specific chunks pay for orphans". Beyond a point, ranking
within a document gets worse for everything.

The best overall setting is **broad and sits in the middle** of the sweep, not at
either end. This corrected what I expected to write. Where it sits depends on the
orphan rate: the share of chunks that are orphans. That is a property of your
corpus and your chunker, not a constant. At 35% orphans, a substantial context
share pays off. At 5% it would not. **That is why
{{sec:10-production-considerations}} asks you to measure the orphan rate before
choosing.**

What holds up in every case is the *shape*: a steep gain, then a broad flat top,
then a decline at the far end where both columns suffer. A heading path of a few
tokens lands safely on the rising part, for almost no cost. That is the
recommendation {{eq:context-length-constraint}} supports. Small is not always the
best setting. But small is cheap and safe, and it captures the steepest part of
the curve.

## 10. Production Considerations

**Store parent pointers at chunk time.** Adding them later means chunking
everything again. They cost only a few bytes ({{ch:rag-indexing}}).

**Deduplicate parents before you assemble the prompt.** This is not optional
({{eq:parent-dedup-saving}}). It is where parent–child's budget advantage comes
from.

**Cap parent size and expand outward from the child.** Fixed-size parents fail
when documents vary a lot. A size-capped expansion that respects section
boundaries does not.

**Prepend the heading path, and stop there until you have measured.** It is the
first tier of {{sec:7-internal-mechanics}}'s list. It is nearly free and captures
most of the benefit.

**Keep prepended context short** ({{eq:context-length-constraint}}). Measure the
specific-chunk column, not just the orphan one. The technique has a cost, and you
will not see it if you only look at what it fixes.

**Price the hierarchical build before you adopt it**
({{eq:hierarchical-build-cost}}). Include the *recurring* cost, because a
document edit makes every summary above it out of date.

**Measure the orphan rate.** Take a sample of fifty chunks and count how many make
sense on their own. That tells you whether augmentation is worth anything for your
corpus. It is the same fifty-chunk read {{ch:rag-ingestion}} asked for.

## 11. Common Mistakes

**Tying the retrieval and generation units together by default.**
{{eq:flat-coupling}} is a choice nobody made on purpose. It just happened.

**Sending whole documents as parents.** This works in testing and truncates in
production.

**Not deduplicating parents.** This wastes the budget on repeated text and throws
away the technique's cost advantage.

**Prepending too much context.** {{eq:augmentation-condition}}'s harm term hits
your best chunks.

**Adopting hierarchical indexing without pricing the ingest.** See
{{eq:hierarchical-build-cost}}.

**Comparing at unequal budgets.** A technique that wins by spending more tokens
has not been shown to win.

**Assuming augmentation helps everything.** It helps orphans and hurts specific
chunks. The net result depends on your orphan rate.

## 12. Failure Modes

**Parent explosion.** A retrieved child sits in a 6,000-token section. That one
result uses up the whole budget. Cap the parent size.

**Context window overflow after expansion.** The retrieved children fit in the
window, but the expanded parents do not. The truncation happens silently
({{ch:rag-generation}}).

**Augmentation-induced document collapse.** Every chunk in a document embeds near
the document's centre point, so ranking within the document becomes noise. The
symptom: you keep getting the right document and the wrong chunk inside it.

**Stale hierarchical summaries.** A document is edited, but the summaries above it
are not rebuilt. Retrieval then matches a summary describing content that no
longer exists. This is {{ch:rag-indexing}}'s {{eq:deletion-asymmetry}} with an
extra level.

**Pointer drift after re-chunking.** Parent references point at the wrong span, so
expansion returns unrelated text. It looks like a retrieval failure, but it is
not one.

**Orphan rate underestimated**, because nobody actually read the chunks.

## 13. Alternatives

**Late interaction** ({{cite:khattab2020colbert}}). This is the extreme end of the
same scale: index every token, generate from the document. It removes the
question of grain entirely, at 10–100× the storage. In plain words: ten to a
hundred times as much disk.

**Hierarchical indexing** ({{cite:sarthi2024raptor}}). Index every level, not just
two. It is better for questions about the whole corpus, and its price is given by
{{eq:hierarchical-build-cost}}.

**Bigger chunks and a reranker.** Retrieve large pieces, then rerank them with a
cross-encoder ({{ch:emb-reranking}}) to get the precision back. A cross-encoder is
a model that reads the query and a chunk together and scores how well they match.
This is a different route to the same place. You pay at query time rather than at
index time.

**Query decomposition** ({{ch:rag-query-understanding}}), for answers that need
several documents. No chunking scheme reaches those.

**Just fix the documents.** Many orphans exist because the source text leans
heavily on words like "this" and "above". For a corpus you control, editing each
passage so it stands on its own is dull work, but it fixes the problem for good.

## 14. Evaluation

**Measure by query type**, as {{ch:rag-chunking}} insisted. The whole claim is
about doing well on query types that pull in opposite directions at the same time.
A single average cannot show that.

**Compare at an equal context budget.** Otherwise the comparison means nothing.

**Measure orphan-chunk retrieval separately from specific-chunk retrieval.**
{{eq:augmentation-condition}} says they move in opposite directions. A single
number hides the trade.

**Track the parent-size distribution and the deduplication rate.** Together they
decide the actual token cost.

**Measure answer completeness given retrieval.** Did the text you sent contain
the whole answer? This is what parent–child is buying, and recall does not measure
it. (Recall only asks whether you found the right chunk.)

**Report ingest cost and rebuild time** for hierarchical approaches as main
numbers, not footnotes.

## 15. Advanced Concepts

**The grain of indexing is one design space.** Flat chunking, sentence-window,
parent–child, hierarchical, and late interaction differ only in what is indexed
and what is sent. See them as points on one scale, not as rival techniques. Then
the choice becomes a budget question: index size against ingest cost against
context tokens. And a budget question has an answer.

**Decoupling works beyond text.** Index a function signature and send the whole
function. Index a table row and send the table with its header
({{ch:rag-structured}}). Index a caption and send the figure ({{part:13}}). The
pattern is the same. The payoff is larger where the piece you search on and the
piece you need differ more sharply.

**{{eq:pc-dominance}} is why this chapter has few warnings.** Techniques usually
trade one thing for another. This one comes out ahead outright, because it removes
a constraint instead of working inside it. The general lesson reaches well beyond
retrieval: look for the artificial link between two things before you tune the
compromise between them.

**Contextual augmentation is anisotropy by choice.** {{ch:emb-what-they-are}}
measured that a component shared across a whole corpus squeezes the range of
similarity scores. Augmentation deliberately adds a shared component *per
document*. In small doses this is a feature: chunks from the same document
*should* look related. In large doses it is the same disease, with the same cure.

**The hierarchical build cost is a recurring cost**, and most comparisons miss
this. {{eq:hierarchical-build-cost}} is paid at build time, and paid again on
every real edit. So the technique's economics depend on how often your corpus
changes, its churn ({{ch:rag-why}}), more than on how big it is.

## 16. Connection to Previous Chapters

{{ch:rag-chunking}}'s incompatible best sizes are the problem, and
{{eq:pc-dominance}} is the solution. The tension existed only because
{{eq:flat-coupling}} tied both factors to one setting.
{{ch:emb-what-they-are}}'s arguments about dilution and anisotropy govern
{{eq:augmentation-mix}} in both directions. {{ch:rag-generation}}'s budget and
{{eq:marginal-chunk-value}} explain why swapping several mediocre chunks for one
complete one is a good trade. {{ch:emb-reranking}}'s late interaction is the
extreme end of this chapter's scale. And {{ch:rag-indexing}}'s neighbour pointers
are the mechanism that makes any of it possible.

## 17. Exercises

1. Prove {{eq:pc-dominance}}. State the condition under which parent–child and
   flat chunking give the same result.
2. Derive {{eq:augmentation-condition}} from {{eq:augmentation-mix}}.
3. In `parent-child-retrieval`, lower `BUDGET` to 12. Does parent–child still
   come out ahead? Which setting wins?
4. Add a strategy that retrieves with $L=1$ and sends a symmetric ±2 sentence
   window. Compare it with parent–child at an equal budget.
5. In `contextual-augmentation`, raise `ORPHAN_RATE` to 0.7. Where does the
   best overall setting move, and why?
6. Change the same listing so the prepended context is specific to each chunk
   rather than shared across the document. Does the penalty on specific chunks
   go away?
7. Use {{eq:hierarchical-build-cost}} to price a RAPTOR index over 500,000 chunks
   at $b=5$. Then price the monthly rebuild if 10% of documents change each
   month.
8. Design the orphan-rate measurement. What exactly do you show a human, and what
   do you ask them?

## 18. Interview Questions

1. What is the one idea behind parent–child retrieval?
2. Why does it beat flat chunking instead of trading against it?
3. What does parent–child cost, and how do you keep that cost down?
4. What is an orphan chunk, and how do you fix it?
5. Why can prepending context make retrieval worse?
6. How much context should you prepend?
7. When is hierarchical indexing worth its ingest cost?
8. Your system retrieves the right document but the wrong chunk. Diagnose it.
9. How would you compare two retrieval designs fairly?
10. Where else does the split between retrieval unit and generation unit apply?

## 19. Research Questions

1. Today the parent size is fixed, or capped by a rule of thumb. Can the
   expansion be *learned*, so a model predicts from the child and the query how
   far to expand?
2. {{eq:augmentation-condition}} implies you should decide on augmentation chunk
   by chunk, not apply it to all. Is there a cheap way to predict which chunks are
   orphans?
3. Is there a principled way to choose the number of levels and the branching
   factor in {{eq:hierarchical-index-size}}, given the kinds of queries you
   expect?
4. Hierarchical summaries go out of date when a document is edited. Is there an
   incremental update that avoids re-summarising the whole path up to the root?
5. People have tried many points on the grain scale, but nobody has described it
   in theory. What is the best indexed/sent pair, as a function of how answer
   spans are distributed?

## 20. Chapter Summary

{{ch:rag-chunking}}'s dilemma existed only because **one object was doing two
jobs**. A chunk is both what gets embedded and what gets sent.
{{eq:flat-coupling}} is a choice nobody made on purpose. Relax it, and the
retrieval factor and the completeness factor become independent
({{eq:decoupled-success}}). You can then make each one as good as possible
separately.

**So parent–child beats the compromise rather than tuning it.** The reason is
{{eq:pc-dominance}}: the product of the best values is at least the best value of
the product. Measured at an *equal context budget*, parent–child scores 0.534
against the best flat setting's 0.336. It holds fact retrieval at a perfect 1.000,
while also answering synthesis queries that one-sentence chunks cannot answer at
all. It can afford the larger units thanks to deduplication. And children
clustering in one parent is itself evidence that the parent is relevant.

**There is one measured limit.** {{eq:pc-dominance}} assumes the child size
affects only retrieval. That assumption fails for wide queries. A six-sentence
answer is a broad object, and a two-sentence child is a poor key for it, so flat
$L=12$ wins that column. Decoupling removes the *containment* constraint
completely. It does not remove the need for the indexed unit to match the query's
grain. That is the argument for indexing several child sizes, with a price given
by {{eq:hierarchical-build-cost}}.

**Contextual augmentation fixes orphans, and it has a price.** Chunks whose own
text carries no topic are nearly impossible to retrieve. Adding context in front
rescues them steeply ({{eq:augmentation-condition}}). But the same mixing waters
down chunks that were already specific. It pulls every chunk in a document toward
one point, which is {{ch:emb-what-they-are}}'s anisotropy by choice. Push it far
enough and retrieval finds the right document but the wrong chunk. At the far end
of the sweep even the orphan column falls, because ranking within the document has
got worse for everything. The best overall setting is **broad and moderate**.
Where it sits depends on the orphan rate, not on any constant, so measuring that
rate comes first. What holds up is the shape, and the recommendation
{{eq:context-length-constraint}} supports: **prepend a heading path, not a
summary**. A few tokens land on the steepest part of the curve for almost no
cost.

The general lesson is worth more than either technique. **Look for the artificial
link before you tune the compromise.** The dilemma in {{ch:rag-chunking}} was not
a fact about retrieval. It came from treating two things as one, a choice nobody
had questioned.

## 21. Further Reading

{{cite:sarthi2024raptor}} for hierarchical indexing. Read Sections 3 and 4, and
notice what the paper does not put a price on.
{{cite:khattab2020colbert}} for the extreme end of the grain scale.
{{cite:liu2023lost}} for why the *order* of the expanded context matters once
parents are large ({{ch:rag-generation}}).
{{cite:gao2023ragsurvey}} for the standard names. Its "advanced RAG" covers most
of this chapter, but it sorts the ideas by technique rather than by the scale they
share.
{{cite:lewis2020rag}} for the flat 100-word passages that this chapter's design
moves away from.
