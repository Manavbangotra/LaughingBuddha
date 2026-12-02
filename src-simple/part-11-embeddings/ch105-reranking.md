---
id: emb-reranking
number: 105
part: XI
tier: full
status: draft
requires: [emb-what-they-are, emb-similarity, emb-models, emb-ann, emb-hybrid,
           nlp-similarity, llm-routing]
provides: [cross-encoder-reranking, reranking, late-interaction, maxsim,
           first-stage-recall-ceiling, rerank-depth, multi-vector-retrieval,
           generative-reranking, retrieval-cascade]
citations: [nogueira2019monobert, nogueira2020monot5, khattab2020colbert,
            santhanam2022colbertv2, reimers2019, thakur2021beir,
            karpukhin2020dpr, formal2021splade]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Explain the difference between a *bi-encoder* and a *cross-encoder* as a single
  question: *when does the query meet the document?* From that, derive why a
  cross-encoder cannot be a first stage.
- Work out the *rerank depth* (how many candidates to rescore) from a latency
  budget. Show why first-stage recall@$k$ is a hard ceiling on the whole system.
- Place *late interaction* on the curve of quality against storage, between the
  other two.
- Explain why *generative* reranking works better on new domains without extra
  training (zero-shot) than a classification head does.
- Recognise all this as the same cascade that has already appeared four times.

## 2. Why This Matters

So far, everything in {{part:11}} has been about making one number, a dot
product, carry as much information about relevance as possible. This chapter is
about what happens when you stop insisting on that.

The gain is large. {{sec:9-practical-example}} measures a bi-encoder at nDCG@10
of 0.346. (nDCG@10 is a score between zero and one for how well the top ten results are
ordered.) The same system with a cross-encoder over its top 100 scores 0.712.
That is more than double, for a hundred model calls. **Reranking is usually the
largest single quality improvement available to a retrieval system.** It is larger
than switching embedding models, and far cheaper than training one.

The limit is just as sharp, and this chapter exists to fix it in your mind: **a
reranker cannot recover a document the retriever did not return.** First-stage
recall@$k$ (the share of the right answers that appear in the first stage's top k)
is a hard ceiling on everything after it. Teams often spend months improving a
reranker that has already hit that ceiling, set by a retriever nobody measured.

{{maturity:ESTABLISHED}} Cross-encoder reranking has been standard since 2019.
{{maturity:EMERGING}} Rerankers built on LLMs are replacing fine-tuned
cross-encoders, and their costs are still changing.

## 3. Prerequisites

You will use ideas from these chapters:
{{ch:nlp-similarity}} introduced the bi-encoder/cross-encoder split through
experiments; {{ch:emb-what-they-are}} for the structural limit that causes it;
{{ch:emb-models}} for what the first stage is trained to do;
{{ch:emb-ann}} and {{ch:emb-hybrid}} for where the candidates come from;
{{ch:llm-routing}} for the cascade arithmetic this chapter reuses.

## 4. Intuitive Explanation

### One question: when does the query meet the document?

Everything follows from this.

A **bi-encoder** encodes the query and the document separately, then compares the
two results. The document never sees the query. That is what lets you encode the
whole corpus once, ahead of time, and store it in an index. It is also what forces
the document's entire meaning into a single vector, chosen without knowing what
anyone will ask.

A **cross-encoder** feeds the query and document *together* through one model.
Every layer can compare them. Attention can link a query word to its answer, notice
a "not", or work out what a pronoun refers to using the query. Nothing is
compressed away, because nothing was compressed.

The cost is total. There is no document representation you can compute in advance,
because the calculation depends on both inputs. So scoring a corpus of ten million
documents means ten million forward passes through the model. **Per query.**

```text
   BI-ENCODER                         CROSS-ENCODER
   ─────────────────────────          ─────────────────────────
   encode(doc) once, offline          encode(query, doc) per pair
   compare with a dot product         full attention between them
                                      
   10M docs = 10M stored vectors      10M docs = 10M forward passes
   query cost: one ANN search         query cost: 10M x model
   quality: bounded by the vector     quality: bounded by the model
```

So the cross-encoder is strictly better, and strictly unusable as a first stage.
That forces the design: **something cheap produces a short list, and the expensive
model puts it in order.** This is the fifth appearance of that pattern in the book.
It came before as retrieve-then-rerank in {{ch:nlp-similarity}}, encoder-then-LLM
in {{ch:nlp-extraction}}, model routing in {{ch:llm-routing}}, and IVF-PQ-then-exact
in {{ch:emb-ann}}. By now you should recognise it on sight, without deriving it
again.

### The ceiling

Here is the consequence people miss. If the retriever's top 100 does not contain
the best answer, no reranker will find it. The reranker only reorders what it was
given.

So a retrieval system has two separate quality knobs, and you *cannot* swap one for
the other. The first stage sets a ceiling. The second stage decides how close to
that ceiling you get. **Improving a reranker that is already near its ceiling
does nothing at all.** You cannot see this unless you measure first-stage
recall@$k$ on its own. That is why {{sec:14-evaluation}} insists on it. In plain
words: a judge can only pick the best singer from the people who turned up to the
audition.

## 5. Formal Explanation

### 5.1 The two scorers

$$ s_{\text{bi}}(q,d) = f(q)\T g(d), \qquad s_{\text{cross}}(q,d) = h\big([\,q\ ;\ d\,]\big) $$ (eq:bi-vs-cross)

The difference is not a matter of design taste. It is about *factorisability*:
whether the score splits into separate parts.
$s_{\text{bi}}$ splits into a function of $q$ times a function of $d$;
$s_{\text{cross}}$ does not. Splitting is exactly the property that lets you
compute the document side in advance, and so build an index.

$$ \text{precomputable} \iff s(q,d) \text{ factors} \iff \text{the corpus can be an index} $$ (eq:factorisation-constraint)

Every retrieval design in this part of the book is a choice about how much of this
splitting to give up.

### 5.2 The cascade, and its ceiling

Retrieve $k$ candidates, rerank them, and return the top $n$:

$$ \text{quality}(k) \;\leq\; \text{quality}^{*}\big(\mathcal{C}_k(q)\big), \qquad \mathcal{C}_k(q) = \text{top-}k \text{ by the first stage} $$ (eq:rerank-ceiling)

Here $\text{quality}^{*}$ is what a *perfect* reranker would achieve on that set of
candidates. In terms of recall, the statement is exact:

$$ \text{recall@}n \text{ of the pipeline} \;\leq\; \text{recall@}k \text{ of the first stage} $$ (eq:recall-ceiling)

**{{eq:recall-ceiling}} is the most important inequality in the chapter.** It says
three things. The two stages fail in different ways. They must be measured
separately. And the right metric for the first stage is recall@$k$, not recall@10
and not nDCG, because its only job is to supply a set of candidates.

### 5.3 Cost

$$ C_{\text{total}} = \underbrace{C_{\text{retrieve}}(k)}_{\text{ANN, } \sim\log N} + \underbrace{k \cdot C_{\text{cross}}}_{\text{dominant}} $$ (eq:rerank-cost)

The second term grows in a straight line with $k$. And $C_{\text{cross}}$ is
thousands of times $C_{\text{bi}}$. So **$k$ is a latency budget, not a quality
parameter**:

$$ k^{*} = \left\lfloor \frac{L_{\text{budget}} - L_{\text{retrieve}}}{L_{\text{cross}}} \right\rfloor $$ (eq:rerank-depth)

In plain words: take the time you are allowed, subtract the time retrieval takes,
and divide by the time to rerank one document. That is how many you can afford.

Reranking is *embarrassingly parallel*: every candidate can be scored at the same
time, independently. So $L_{\text{cross}}$ is the per-document latency when you run
them in a *batch*, which is usually far lower than the time for a single pair. This
is {{ch:llm-inference}}'s prefill arithmetic. Reranking is prefill-shaped work
(processing a whole input at once): it is limited by raw compute and runs in
parallel. You should run it at the largest batch that fits.

Notice how the shape differs from {{eq:cascade-cost}} in {{ch:llm-routing}}. There,
the expensive stage ran on only a *fraction* of requests. Here it runs on *every*
request, over $k$ documents. Reranking is not a way to save money. It is a way to
spend a limited amount of money for a large quality gain.

### 5.4 Late interaction

{{cite:khattab2020colbert}} (ColBERT) sits in the middle. Keep one vector per
*token*, not one per document. To score, take each query token, find its best
match among the document's tokens, and add up those best matches:

$$ s_{\text{late}}(q,d) = \sum_{i \in q} \max_{j \in d} \; \hat{f}(q)_i\T \hat{g}(d)_j $$ (eq:maxsim)

The document's encoding still does not depend on the query. So
{{eq:factorisation-constraint}} is satisfied, and you can still compute the corpus
in advance. What changes is that a document is no longer summed up as one point.
The $\max$ lets each query word find its own evidence. So a document that is
relevant to two unrelated queries, for two unrelated reasons, can serve both.

The price is storage:

$$ \frac{\text{storage}_{\text{late}}}{\text{storage}_{\text{single}}} = \bar{T} \cdot \frac{d_{\text{late}}}{d_{\text{single}}} $$ (eq:late-interaction-storage)

Here $\bar{T}$ is the average number of tokens per document. ColBERT cuts
$d_{\text{late}}$ to 128, but $\bar{T} \approx 100$ still makes it 10–100× the
storage. {{cite:santhanam2022colbertv2}} cut that by about ten times using *residual
compression*. That is the same idea as {{ch:emb-ann}}'s product quantization,
applied to a different problem.

### 5.5 The single-vector bottleneck, stated precisely

This is why late interaction exists. Suppose a document $d$ is relevant to two
queries $q_1, q_2$, and those queries are very different from each other. Then you
need

$$ \hat{g}(d)\T \hat{f}(q_1) \text{ large} \;\wedge\; \hat{g}(d)\T \hat{f}(q_2) \text{ large}, \qquad \hat{f}(q_1)\T \hat{f}(q_2) \approx 0 $$ (eq:bottleneck)

All vectors here have length one, so they are points on a *unit sphere*. On that
sphere, one point cannot be close to two directions that are nearly at right angles.
The best it can do is sit exactly halfway between them (the normalised bisector).
There it scores
$1/\sqrt{2} \approx 0.707$ with each, while some specialist document scores 1.0
with one of them. **The document is squeezed between its own meanings.** In plain
words: a shop halfway between two towns is never the closest shop for anyone.
{{sec:9-practical-example}} measures the cost.

The practical response is *chunking*: split the document so that each piece has one
meaning. It is worth calling it what it is: **the poor practitioner's
multi-vector retrieval.** It works. But it moves the problem to choosing where chunks
begin and end, rather than removing it ({{part:12}}).

## 6. Mathematical Foundation

### 6.1 Why generative scoring transfers better

{{cite:nogueira2019monobert}} adds a *classification head* (a new output layer, with
random starting weights) to BERT and fine-tunes it. {{cite:nogueira2020monot5}}
instead has the model *generate* the token `true` or `false`, and scores by the
difference between their log-probabilities:

$$ s_{\text{monoT5}}(q,d) = \log P(\texttt{true} \given q, d) - \log P(\texttt{false} \given q, d) $$ (eq:generative-scoring)

This works much better on new domains with no extra training, and the reason is
worth stating because it applies far beyond reranking. A classification head is a
new matrix of parameters with no meaning from pretraining. Everything it knows comes
from the fine-tuning data, so it takes on that data's quirks completely. **The tokens
`true` and `false` already have meaning in the pretrained model.** So
{{eq:generative-scoring}} sends the relevance decision through machinery that
pretraining has already built.

This is the same argument that makes prompting work at all ({{ch:llm-prompting}}).
It is why LLM-based rerankers and LLM-as-judge scoring
({{part:19}}) are the natural next step, not a separate technique.

### 6.2 Choosing the rerank depth

{{eq:recall-ceiling}} gives the ceiling and {{eq:rerank-cost}} gives the price. Now
model first-stage recall as something that levels off:

$$ R(k) = 1 - e^{-\lambda k} \quad\Longrightarrow\quad \frac{dR}{dk} = \lambda e^{-\lambda k} $$ (eq:recall-saturation)

The extra recall from each additional candidate shrinks exponentially in $k$,
while the extra cost per candidate stays the same. So **there is always a $k$ past
which reranking deeper is waste.** It is usually much smaller than the value people
set. The right method is to measure $R(k)$ on your own data and stop where it
flattens, instead of copying a number from a paper. The rate
$\lambda$ depends entirely on how good your first stage is.

### 6.3 Two knobs, and which one to turn

Split the pipeline's quality into two parts:

$$ Q_{\text{pipeline}} = \underbrace{R(k)}_{\text{first stage}} \times \underbrace{P(\text{correct order} \given \text{candidates})}_{\text{reranker}} $$ (eq:two-stage-decomposition)

This is approximate. In plain words: the share of right answers that reach the
reranker, times how well the reranker orders what it gets. The diagnosis follows
at once:

- $R(k)$ low, reranker good → **improve retrieval or raise $k$.** Work on the
  reranker is wasted.
- $R(k)$ high, reranker weak → **improve the reranker.** Work on retrieval is
  wasted.
- Both high → the remaining errors are in the labels or the embedding.

**Measure $R(k)$ before touching anything.** It is one number, and it tells you
which half of the system to work on. {{sec:9-practical-example}} shows the two
halves differing by more than a factor of two in how much quality they can still
gain.

## 7. Internal Mechanics

```mermaid {#fig:rerank-cascade caption="The retrieval cascade in full. Each stage sees fewer documents and scores them more precisely; the query and document meet later and later, until at the final stage they are processed together. The dashed line is the ceiling: nothing after the first stage can recover a document it did not return."}
flowchart LR
    Q["query"] --> A["first stage:<br/>ANN + BM25, fused"]
    A -->|"top k ~ 100"| B["late interaction<br/>(optional, eq:maxsim)"]
    B -->|"top ~ 30"| C["cross-encoder<br/>(eq:bi-vs-cross)"]
    C -->|"top n ~ 10"| D["results"]
    A -.->|"eq:recall-ceiling:<br/>a hard bound on everything right of here"| D
```

### 7.1 The three positions on the curve

| | query meets doc | corpus precomputable | storage/doc | quality |
|---|---|---|---|---|
| bi-encoder | never | yes | 1 vector | baseline |
| late interaction | at scoring | yes | $\bar{T}$ vectors | between |
| cross-encoder | at layer 1 | **no** | n/a | best |

Read the "corpus precomputable" column as the organising idea: **you can compute in
advance exactly as much as your scorer splits apart.** Late interaction splits the
encoding but not the comparison. That is why it keeps the index and pays in storage.

### 7.2 What a reranker actually fixes

It is worth being concrete, because "better relevance" gives you nothing to act on.
Cross-encoders reliably fix these:

- **Negation.** "documents *not* about tax". A bi-encoder embeds this almost
  exactly like "documents about tax", because the topic dominates the vector.
- **Term binding** (which word goes with which). "papers by Smith citing Jones"
  versus "papers by Jones citing Smith". Same set of concepts, different relations.
- **Numbers and units.** "under 50mg" is a comparison, not a topic.
- **Multi-step conditions inside one document**, where relevance depends on two
  facts appearing together.

Each of these is a *relationship* between query and document. That is exactly
what the splitting in {{eq:bi-vs-cross}} destroys. If your query log has few
of these, reranking will help less than the research suggests. If it is full of
them, a reranker is the best-paying change you can make.

### 7.3 Serving a reranker

The reranker is a second model in the path of every request. It behaves differently
from the retriever in three ways worth planning for.

**It is the tail-latency risk.** The biggest term in {{eq:rerank-cost}} is
$k \cdot C_{\text{cross}}$. So anything that slows the model, such as a longer
document, a cold cache or a busy GPU, is multiplied by $k$. The retriever's
latency is roughly constant; the reranker's is not.

**Its batch is fixed and known.** A generative model
({{ch:llm-inference}}) produces one token at a time, each depending on the last. A
reranker's work is exactly $k$ pairs, all available at once, with no such
dependency. That makes it the easiest part of a retrieval stack to keep a GPU fully
busy with. It also makes running one pair at a time the most wasteful choice.

**It is optional at run time.** By {{eq:recall-ceiling}}, the first stage has already
returned a usable order. So you can drop the reranker under heavy load, and the
system gets worse instead of failing. Building that fallback takes a few lines of
code. It turns the reranker from a risk to availability into a quality knob.

### 7.4 Distillation closes the loop

The cross-encoder gives a graded relevance score for any pair you like. So its
scores make excellent training targets for the bi-encoder ({{ch:emb-models}}). This
is *distillation*: a small model learns to copy a big one. It *raises the ceiling*
instead of working underneath it. It also solves, by design, the false-negative
problem that {{ch:emb-models}} identified. A *false negative* is a document treated
as irrelevant in training that is in fact relevant. With distillation, such a
document gets a high target score from the cross-encoder, instead of a wrong
yes/no label.

**The strongest open retrievers are distilled, not trained by contrastive learning
alone**, and this is why.

## 8. Implementation

The first listing builds the rerank cascade and measures its cost and ceiling. The
second shows what one vector per document costs, and what MaxSim recovers.

```python {tier=A name=rerank-cascade}
"""The rerank cascade, its cost, and its ceiling.

Ground truth is a graded relevance label per document. Two scorers see it
through different amounts of noise:

  bi-encoder     -- cheap, noisy; scores the whole corpus
  cross-encoder  -- expensive, precise; scores only what it is given

We sweep the rerank depth k and report three things: the first stage's recall@k
of the true top-10 (which is eq:recall-ceiling), the nDCG@10 a PERFECT reranker
would reach on that candidate set (the hard ceiling), and the nDCG@10 the actual
cross-encoder reaches.
"""
import numpy as np

rng = np.random.default_rng(13)

N_DOC, N_QUERY, N_REL = 20_000, 300, 20
BI_NOISE, CROSS_NOISE, LABEL_NOISE = 1.0, 0.45, 0.25
DEPTHS = [10, 20, 50, 100, 200, 500, 1000]


def ndcg(order, rel, k=10):
    gains = rel[order[:k]]
    discount = np.log2(np.arange(2, k + 2))
    dcg = np.sum((2 ** gains - 1) / discount)
    ideal = np.sort(rel)[::-1][:k]
    idcg = np.sum((2 ** ideal - 1) / discount)
    return dcg / idcg if idcg > 0 else 0.0


def make_query():
    """Graded relevance labels, plus the two noisy views of them."""
    rel = np.zeros(N_DOC)
    rel[rng.choice(N_DOC, N_REL, replace=False)] = rng.integers(1, 4, N_REL)
    latent = rel + rng.normal(scale=LABEL_NOISE, size=N_DOC)
    return (rel,
            latent + rng.normal(scale=BI_NOISE, size=N_DOC),
            latent + rng.normal(scale=CROSS_NOISE, size=N_DOC))


print(f"{'k':>6}{'recall@k of top-10':>21}{'nDCG@10 oracle':>17}"
      f"{'nDCG@10 actual':>17}{'CE calls':>10}")
print("-" * 71)

table = {}
for k in DEPTHS:
    recalls, oracle, actual = [], [], []
    for _ in range(N_QUERY):
        rel, bi, cross = make_query()
        cand = np.argpartition(-bi, k)[:k]
        best10 = set(np.argsort(-rel)[:10].tolist())
        recalls.append(len(best10 & set(cand.tolist())) / 10)
        oracle.append(ndcg(cand[np.argsort(-rel[cand])], rel))    # perfect rerank
        actual.append(ndcg(cand[np.argsort(-cross[cand])], rel))  # real rerank
    table[k] = (np.mean(recalls), np.mean(oracle), np.mean(actual))
    print(f"{k:>6}{table[k][0]:>21.4f}{table[k][1]:>17.4f}"
          f"{table[k][2]:>17.4f}{k:>10}")

bi_only, cross_all = [], []
for _ in range(N_QUERY):
    rel, bi, cross = make_query()
    bi_only.append(ndcg(np.argsort(-bi), rel))
    cross_all.append(ndcg(np.argsort(-cross), rel))
bi_only, cross_all = float(np.mean(bi_only)), float(np.mean(cross_all))

print(f"\n{'bi-encoder alone':<24}nDCG@10 {bi_only:.4f}   (0 CE calls)")
print(f"{'cross-encoder on ALL':<24}nDCG@10 {cross_all:.4f}   ({N_DOC} CE calls)")

r100, o100, a100 = table[100]
print(f"""
Start with the two baselines. The bi-encoder alone reaches {bi_only:.4f}. Running
the cross-encoder over the entire corpus reaches {cross_all:.4f} -- and costs
{N_DOC} forward passes PER QUERY, which is why nobody does it. The whole cascade
exists to capture as much of that gap as {N_DOC // 100}x less compute can buy.

At k=100 it captures a lot: nDCG@10 goes from {bi_only:.4f} to {a100:.4f} for one
hundred cross-encoder calls. That is the single largest quality improvement
available to most retrieval systems, and it requires training nothing.

Now the two ceiling columns, which are the point of the experiment. At k=100 the
first stage returns only {r100:.1%} of the true top-10, so a PERFECT reranker
could reach no more than {o100:.4f} on that candidate set -- and the real
cross-encoder reaches {a100:.4f}, within {100 * (o100 - a100) / o100:.0f}% of it.

Read that as a diagnosis, because it is the one eq:two-stage-decomposition
prescribes. The reranker is nearly saturated against its candidate set. Improving
it can buy at most the gap to the oracle column; improving the FIRST STAGE, or
simply raising k, moves the oracle column itself. A team optimising the reranker
here would be working on the smaller half of the problem, and would have no way
of knowing without this table.""")
```

```python {tier=A name=single-vector-bottleneck}
"""What one vector per document costs, and what MaxSim recovers.

Each document covers several unrelated ASPECTS -- a product page with a
description, a spec table, and a review section; a paper with a method and an
application. Queries target ONE aspect.

  single vector   -- the mean of the aspect vectors (eq:bottleneck)
  late interaction -- one vector per aspect, scored by MaxSim (eq:maxsim)

Both keep the corpus precomputable. Only the storage differs.
"""
import numpy as np

rng = np.random.default_rng(29)

N_DOC, DIM, N_QUERY = 4000, 64, 500


def unit(x):
    return x / np.linalg.norm(x, axis=-1, keepdims=True)


print(f"{'aspects/doc':>12}{'single-vector':>15}{'MaxSim':>10}"
      f"{'storage ratio':>15}{'mean cos(aspects)':>19}")
print("-" * 71)

for n_aspect in [1, 2, 4, 8]:
    # Aspects within a document are unrelated to each other -- that is what
    # makes the document hard to summarise with one point.
    aspects = unit(rng.normal(size=(N_DOC, n_aspect, DIM)))
    pooled = unit(aspects.mean(axis=1))

    # Mean cosine between two aspects of the same document, for reference.
    if n_aspect > 1:
        cos_within = float(np.mean(np.einsum('nd,nd->n',
                                             aspects[:, 0], aspects[:, 1])))
    else:
        cos_within = 1.0

    hits_single, hits_late = [], []
    for _ in range(N_QUERY):
        i = int(rng.integers(0, N_DOC))
        a = int(rng.integers(0, n_aspect))
        # A query about ONE aspect of document i, with a little noise.
        q = unit(aspects[i, a] + rng.normal(scale=0.35, size=DIM))

        single = pooled @ q
        late = np.max(aspects @ q, axis=1)          # MaxSim over aspects

        hits_single.append(float(i in np.argpartition(-single, 10)[:10]))
        hits_late.append(float(i in np.argpartition(-late, 10)[:10]))

    print(f"{n_aspect:>12}{np.mean(hits_single):>15.3f}{np.mean(hits_late):>10.3f}"
          f"{n_aspect:>14}x{cos_within:>19.3f}")

print("""
At one aspect per document the two are identical -- the mean of one vector is
that vector, so there is nothing to lose and MaxSim buys nothing. Every row below
that is the cost of compression.

As documents cover more unrelated aspects, the single-vector recall falls while
MaxSim holds up. The mechanism is eq:bottleneck: averaging near-orthogonal
directions lands the document vector on their bisector, which is far from all of
them. With two orthogonal aspects the best a single point can score against
either is 1/sqrt(2) = 0.707, while a document dedicated to one of them scores
1.0 -- so the generalist loses to specialists on every query, including the ones
it is genuinely relevant to.

MaxSim keeps the aspects separate and lets each query find its own evidence. Note
what it does NOT give up: the document encoding still does not depend on the
query, so eq:factorisation-constraint holds and the corpus is still
precomputable. That is the entire reason late interaction is a retrieval method
and a cross-encoder is not.

What it costs is the storage-ratio column, linear in aspects per document. In
ColBERT the unit is a token rather than an aspect, so the ratio is 10-100x, and
that number -- not quality -- is the argument against multi-vector retrieval.

Chunking is the cheap approximation of this table: split the document so each
piece has one aspect, and you are back on the top row with a single vector per
piece. It works, and it moves the problem to choosing the boundaries.""")
```

## 9. Practical Example

**The cascade.** The bi-encoder alone reaches nDCG@10 of 0.346. A cross-encoder
run over the entire corpus reaches 0.944, but costs 20,000 forward passes per query.
Reranking just the top 100 reaches 0.712. **That is more than double the
bi-encoder, for a two-hundredth of the full cost, and it needs no training.** That
ratio is why reranking is the first thing to add to a retrieval system.

**The ceiling is the real lesson.** At $k=100$ the first stage returns only
49.7% of the true top-10. So even a *perfect* reranker on that set of candidates is
capped at nDCG 0.723. The actual cross-encoder reaches 0.712, within 1.6%
of its own ceiling.

That is a diagnosis, and it is the one {{eq:two-stage-decomposition}} calls for.
**The reranker is almost saturated; the first stage is the bottleneck.**
Improving the reranker can gain at most the remaining 1.6%. The gap between
that ceiling and scoring everything is 23%, fifteen times larger. Raising $k$
moves the ceiling itself: at $k=1000$ recall reaches 0.804 and actual nDCG 0.906.

Notice also that the reranker's own gap *grows* with $k$: 1.6% at $k=100$, and 4.3%
at $k=1000$. **Which stage is the bottleneck is not fixed for a system; it depends
on $k$.** A team without this table would have no way of knowing which half to
work on. They would be wrong at one $k$ and right at another.

> **IMPORTANT:** Report first-stage recall@$k$ and the oracle-rerank ceiling
> next to end-to-end quality. (The *oracle-rerank ceiling* is the score you would
> get if the candidates were sorted perfectly.) These are two numbers, computed from
> data you already have. Together they tell you which component to work on. This is
> the most under-measured quantity in production retrieval.

**The bottleneck.** The second listing isolates why late interaction exists. With
one *aspect* (topic) per document, single-vector and MaxSim are identical at 0.490.
There is nothing to compress. With two aspects, the single vector falls to 0.194
while MaxSim holds 0.436. With eight, it is 0.046 against 0.236. **That is a
fivefold difference from the representation alone**, with the same encoder and the
same queries.

That is {{eq:bottleneck}} exactly. The aspects are nearly at right angles (measured
mean cosine ≈ 0.000). So averaging them puts the document on a halfway point far
from all of them. The generalist document loses to specialists, even on queries it
genuinely answers.

MaxSim keeps the corpus computable in advance, since {{eq:factorisation-constraint}}
still holds. That is what makes it a retrieval method and not just a reranker. It
pays in storage, growing in a straight line with the number of vectors per
document. That number is the whole argument against it.

## 10. Production Considerations

**Set $k$ from the latency budget** ({{eq:rerank-depth}}). Then check where
$R(k)$ flattens ({{eq:recall-saturation}}). If it flattened well below your $k$,
you are paying for nothing.

**Batch the reranker.** It is prefill-shaped, parallel work
({{ch:llm-inference}}). Scoring 100 candidates one at a time wastes the
accelerator (GPU or similar chip) entirely.

**Choose on purpose how much of each document the reranker sees.** Cross-encoder
cost grows with the square of the input length. So the passage you feed it is a
cost decision, and feeding the whole document is usually the wrong one.

**Cache heavily.** The same query-document pairs come up far more often than the
same query strings. So the cache key should be the pair.

**Try an LLM reranker before training a cross-encoder.**
{{eq:generative-scoring}} transfers to new domains so well that a prompted model
often beats a cross-encoder fine-tuned on related data, with no training at all.
Measure both. The costs differ by about ten times, and the quality often does not.

**Distil the reranker into the retriever** ({{sec:7-internal-mechanics}}). This
raises the ceiling instead of working under it.

**Degrade gracefully.** If the reranker times out, return the first stage's order.
That is worse, not broken. A cascade that fails completely when one stage fails
turns a drop in quality into an outage.

**Version the reranker and the retriever together.** You chose the rerank depth $k$
against one particular first stage's $R(k)$ curve
({{eq:recall-saturation}}). So improving the retriever silently makes the old $k$
wrong, usually too large, because better recall levels off sooner. Work out $k$
again whenever either stage changes. Treat the pair as one deployed unit, not two
parts you upgrade separately.

## 11. Common Mistakes

**Improving the reranker without measuring first-stage recall.** This is the
chapter's central error. See {{eq:recall-ceiling}}.

**Measuring the first stage with nDCG@10.** Its job is to supply candidates; the
right metric is recall@$k$.

**Setting $k$ from a paper.** The $\lambda$ in {{eq:recall-saturation}} depends on
your own first stage.

**Reranking one pair at a time in a loop instead of batching.**

**Assuming a reranker fixes retrieval.** It reorders; it cannot retrieve.

**Using a reranker trained on one domain without checking it on yours.**
{{cite:thakur2021beir}} applies to rerankers too, and
{{eq:generative-scoring}} is the reason to prefer generative scoring when you
must do this.

**Feeding whole documents to the cross-encoder** when a passage would do, at a cost
that grows with the square of the length.

## 12. Failure Modes

**Hitting the ceiling.** Improvements to the reranker stop changing end-to-end
quality. You can only diagnose this with the oracle column.

**Latency blowup under load.** {{eq:rerank-cost}} grows in a straight line with
$k$, and the reranker is the biggest term. So a traffic spike hits it hardest,
exactly when you can least afford it.

**Domain shift on the reranker.** Trained on web search, deployed on legal
documents. It fails quietly and looks like a retrieval problem.

**Position bias in listwise LLM rerankers.** A *listwise* reranker sees all the
candidates at once and orders them. If you give it the candidates in first-stage
order, the LLM tends to keep that order. So the reranker seems to agree with the
retriever when it is partly just echoing it. Shuffle the input order.

**Stale cache across model versions.** A score cached from the previous reranker
is served after an upgrade.

**Silent truncation.** The document is longer than the cross-encoder's length limit,
and the relevant passage was past the cut.

## 13. Alternatives

**No reranker.** Right when the first stage is strong and latency is tight.
Measure the oracle gap before deciding. If it is small, there is nothing to win.

**Late interaction as the only stage** ({{cite:khattab2020colbert}}). This removes
the separate rerank step, at 10–100× the storage.

**LLM listwise reranking.** Show the model all the candidates and ask for an
order. Better than scoring each one alone (*pointwise*), more expensive, and
affected by position bias.

**Learned sparse first stage** ({{cite:formal2021splade}}). Raising the ceiling
beats improving the reranker, and this is one way to do it.

**Distillation** ({{sec:7-internal-mechanics}}). The other way to raise it, and
usually the better one.

**More candidates.** Sometimes raising $k$ is simply cheaper than any of the
above. It is always the first thing to try, because it is just a config change.

## 14. Evaluation

**First-stage recall@$k$**, measured on its own, always ({{eq:recall-ceiling}}).

**The oracle-rerank ceiling.** Sort the candidate set by the true relevance labels.
The gap between the oracle and the actual result is how much the reranker can still
gain. The gap between the oracle and a perfect score is how much the retriever can
still gain.

**End-to-end nDCG@$n$**, at the $n$ users actually see.

**Latency at p99 with a realistic $k$**, because that is where {{eq:rerank-cost}}
hurts.

**Per slice**, especially for the relationship-style query types
({{sec:7-internal-mechanics}}) a reranker exists to fix. Overall numbers hide
exactly the queries that justify having one.

**Cost per query**, since reranking is the biggest item in a retrieval pipeline's
bill.

**Agreement with the first stage.** If the reranker's output order closely matches
the input order, it is either adding little or (for listwise LLM rerankers)
echoing the position bias it was given. Measure *Kendall tau* (a score of how
similar two orderings are, where 1 means identical) between the input and output
orders. A value near 1 means the component is not earning its cost. A value near 1
*only* for listwise scoring is the sign of position bias, not real agreement.

## 15. Advanced Concepts

**The factorisation spectrum.** {{eq:factorisation-constraint}} puts every method
in this part in order. Full splitting: the bi-encoder, one vector. Partial
splitting: late interaction, with separate encoding and a joint comparison. None:
the cross-encoder. **Computing in advance and quality sit at opposite ends of one
line**, and every design here is a choice of where to stand on it.

**Listwise beats pointwise, in principle.** Relevance is comparative: whether a
document is good depends on what else is available. A pointwise scorer cannot see
that. Listwise LLM rerankers make use of it, at the cost of position bias and a huge
number of possible outputs (every possible ordering).

**Rerankers as judges.** {{eq:generative-scoring}} has the same structure as
LLM-as-judge scoring ({{part:19}}): a pretrained model asked for a graded verdict
using tokens it already understands. The reranking research on position bias,
calibration and sensitivity to prompts carries over directly. Mostly it gets
rediscovered rather than cited.

**Why the cascade appears everywhere.** This is the fifth time, and the reason is
general. Suppose a precise scorer costs $\alpha$ times as much as a cheap one, and
the cheap one has recall $R(k)$ at $k \ll N$. Then a cascade beats using either one
alone. **The pattern follows from that inequality; it is not a retrieval
technique.** That is why it keeps coming back, in model routing, ANN search and
information extraction alike.

**Reranking cannot fix a bad embedding space.** If the first stage's geometry is
broken ({{ch:emb-similarity}}), recall@$k$ is poor at every $k$, and
{{eq:recall-ceiling}} bites hard. Reranking is an amplifier, and an amplifier
needs a signal to amplify.

## 16. Connection to Previous Chapters

{{ch:nlp-similarity}} introduced the bi-encoder/cross-encoder split. Here it
follows from {{eq:factorisation-constraint}}. The "lossy compression" framing of
{{ch:emb-what-they-are}} is what {{eq:bottleneck}} puts into numbers.
{{ch:emb-similarity}}'s geometry is why averaging aspects that are nearly at right
angles fails. {{ch:emb-models}}'s false-negative problem is solved by design when
you distil from a cross-encoder. {{ch:emb-ann}}'s IVF-PQ-then-exact is
{{fig:rerank-cascade}} with different stages. {{ch:llm-routing}}'s cascade
equation is {{eq:rerank-cost}}, with the expensive stage moved from a fraction of
requests to a fraction of documents. And the conclusion of {{ch:emb-hybrid}}, to
concatenate and rerank rather than fuse, is this chapter's stage doing that job.

## 17. Exercises

1. Prove {{eq:recall-ceiling}}. State the assumption it needs about the
   reranker.
2. Derive the $1/\sqrt{2}$ in {{sec:5-formal-explanation}} for two aspects at right
   angles. Then generalise to $m$ aspects all at right angles to each other.
3. Use {{eq:rerank-depth}} to compute $k$ for a 400 ms budget, 40 ms of retrieval,
   and a reranker at 1.5 ms per document when batched. Then repeat for unbatched,
   at 15 ms.
4. In `rerank-cascade`, raise `BI_NOISE` to 2.0. Which column moves most? What
   does {{eq:two-stage-decomposition}} say to do about it?
5. Lower `CROSS_NOISE` to 0.02 in the same listing. How much does end-to-end
   quality improve at $k=100$? Why is it so little?
9. Raise `CROSS_NOISE` to 0.7. The cascade at $k=1000$ now *beats* the
   cross-encoder run over the whole corpus. Explain why this is correct and not a
   bug. State what it tells you about the first stage's role beyond saving cost.
6. In `single-vector-bottleneck`, make the aspects correlated instead of
   independent. At what within-document cosine does the single vector catch up?
7. Add a chunking baseline to that listing: index each aspect as its own
   document with a single vector. Compare it with MaxSim on both recall and
   storage.
8. Your reranker improved by 4 points offline, and end-to-end quality did not
   move. Write the diagnosis and the next thing you would measure.

## 18. Interview Questions

1. Bi-encoder against cross-encoder: what is the real difference?
2. Why can a cross-encoder not be the first stage?
3. What limits how much a reranker can help?
4. How do you choose the rerank depth?
5. What is late interaction, and what does it cost?
6. Why does monoT5's generative scoring transfer better than a classifier head?
7. Your reranker got better, but end-to-end quality did not. Diagnose it.
8. When would you skip reranking?
9. How would you use a cross-encoder to improve the retriever itself?
10. Which kinds of query does reranking fix, specifically?

## 19. Research Questions

1. Is there a scorer that models relationships like a cross-encoder and splits
   apart like a bi-encoder? Or is {{eq:factorisation-constraint}} a true limit set
   by information theory?
2. Can the storage reduction of {{cite:santhanam2022colbertv2}} be pushed all the
   way down to single-vector size, or is multi-vector storage unavoidable?
3. Can the rerank depth be chosen *for each query* from a cheap signal of how hard
   it is, instead of being fixed for all? This is {{ch:llm-routing}}'s question in a
   new place.
4. Listwise rerankers suffer from position bias. Is there a listwise design that
   gives the same answer for any input order and is also efficient?
5. Distillation from a cross-encoder raises the ceiling. Is there a principled
   stopping point, a way to know when the bi-encoder has learned everything the
   cross-encoder can teach?

## 20. Chapter Summary

The bi-encoder/cross-encoder difference comes down to one question: **when does
the query meet the document?** Everything else follows.
{{eq:factorisation-constraint}} says you can compute a corpus in advance exactly
when the scorer splits apart. That is why a cross-encoder is strictly better and
strictly unusable as a first stage, and why the design must be a cascade. That is
the fifth appearance of this pattern in the book.
{{sec:15-advanced-concepts}} shows it follows from a cost inequality, rather than
being a retrieval technique.

**Reranking is usually the largest quality gain available.** Measured: nDCG@10
went from 0.346 to 0.712 for one hundred cross-encoder calls, against 0.944 for the
impractical version that scores everything.

**And first-stage recall@$k$ is a hard ceiling** ({{eq:recall-ceiling}}). At
$k=100$ the retriever returned 49.7% of the true top-10. That caps a perfect
reranker at 0.723. The real one reached 0.712, within 1.6% of its own
ceiling, against a 23% gap to scoring everything. The diagnosis from
{{eq:two-stage-decomposition}} is then clear: the reranker is saturated and the
retriever is the bottleneck. The balance does shift with
$k$, though, since the reranker's gap grows to 4.3% by $k=1000$. **Report the oracle
ceiling next to end-to-end quality.** It comes from data you already have, and it
tells you which half of the system to work on.

**Late interaction** ({{eq:maxsim}}) sits between the two. It keeps the corpus
computable in advance, while letting each query word find its own evidence. It
exists because of {{eq:bottleneck}}: one point cannot be close to two directions at
nearly right angles. So a document covering unrelated aspects is squeezed between
its own meanings. Measured: single-vector recall falls as the number of aspects
grows, while MaxSim holds up. Late interaction pays in storage, in a straight line,
and chunking is the cheap approximation.

Finally, **distil the reranker into the retriever**. This raises the ceiling
instead of working beneath it. It also solves {{ch:emb-models}}'s false-negative
problem by design, replacing a wrong yes/no label with a graded score.

## 21. Further Reading

{{cite:nogueira2019monobert}} is four pages long and set up the pattern.
{{cite:nogueira2020monot5}} for generative scoring, and the result on transfer
without training behind {{eq:generative-scoring}}.
{{cite:khattab2020colbert}} for late interaction. Section 3.2 has
{{eq:maxsim}} and the pruning that makes it practical to serve.
{{cite:santhanam2022colbertv2}} for the compression that made it deployable.
{{cite:thakur2021beir}} for how rerankers transfer to new domains. That is measured
there too, and usually ignored.
