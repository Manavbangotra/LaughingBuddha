---
id: emb-what-they-are
number: 99
part: XI
tier: full
status: draft
requires: [dl-autoencoders, nlp-contextual, nlp-static-embeddings, nlp-similarity,
           math-norms, dl-losses, tf-embeddings]
provides: [embedding-as-compression, dual-encoder, contrastive-objective,
           infonce, in-batch-negatives, embedding-anisotropy, alignment-uniformity,
           representation-collapse, embedding-as-schema]
citations: [oord2018cpc, gao2021simcse, reimers2019, karpukhin2020dpr,
            mikolov2013distributed, peters2018, devlin2019bert, wang2022e5]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

1. State precisely what an embedding is *for*.
2. Derive the InfoNCE objective, the standard training loss for embeddings.
   Explain why in-batch negatives (using the other examples in a batch as
   wrong answers) make batch size the most important hyperparameter.
3. Tell apart a representation learned as a by-product from one trained to be
   an embedding.
4. Measure and correct anisotropy, the tendency of vectors to crowd into one
   narrow direction.
5. Diagnose representation collapse from the geometry alone.
6. Explain why an embedding model is a versioned schema for an index, not a
   part you can simply swap.

## 2. Why This Matters

{{part:8}} produced embeddings twice. Once they were static
({{ch:nlp-static-embeddings}}): one fixed vector per word. Once they were
contextual ({{ch:nlp-contextual}}): a vector that depends on the surrounding
words. Both times the embedding was a means to some other end. This part turns
that around. **Here the embedding is the product.** It is the thing you store,
index, serve and version. The properties that matter are different ones.

A lot of time in production systems is lost in the gap between those two views.
Here is a common story. A team takes a good language model. They mean-pool its
final hidden states, which means averaging the model's internal vectors for all
the words into one vector. They put the result in a vector index. They get
retrieval that is worse than plain keyword search. Nothing is broken. The model
was simply never trained so that a dot product between two of its hidden states
means anything.

{{maturity:MATURE}} Contrastive dual-encoder training is settled technology.
*Contrastive* means the model learns by comparing matching pairs against
non-matching ones. *Dual-encoder* means queries and documents are each turned
into a vector separately. The method has a decade of research and stable
recipes. The open questions in this chapter are about *evaluation and
geometry*, not about whether the method works.

## 3. Prerequisites

You should know:

- {{ch:dl-autoencoders}} for representation learning and the bottleneck
  argument;
- {{ch:nlp-contextual}} for what a contextual hidden state is;
- {{ch:nlp-similarity}} for cosine similarity and the split between bi-encoders
  and cross-encoders, which this chapter derives again from first principles;
- {{ch:math-norms}} for norms (vector lengths) and the geometry of the unit
  sphere;
- {{ch:dl-losses}} for cross-entropy, of which InfoNCE is a special case;
- {{ch:tf-embeddings}} for the embedding matrix as a lookup table.

## 4. Intuitive Explanation

Start with the operation, not the representation.

You have ten million documents and a query. You want the relevant ones. At that
scale, the only computation you can afford is one a machine can do
mechanically, in bulk, without looking at the documents again. In practice that
means **one arithmetic operation between two fixed-size arrays of numbers.**
That operation is a dot product: multiply the two lists number by number and
add up the results.

So the question an embedding answers is not "how do I represent meaning?" It is
this:

> Given that the only thing I am allowed to compute is a dot product between two
> vectors, what should those vectors be so that a large dot product means
> *relevant*?

That constraint is the whole subject. It explains four things:

- Why embeddings are trained with a contrastive objective. The training goal
  must be *about* the dot product.
- Why the vectors are usually normalised to length 1. Otherwise a vector could
  cheat its way to a big dot product just by being long.
- Why the dimension is a few hundred rather than a few million. The cost of a
  dot product grows in direct proportion to the dimension.
- Why reranking exists. The dot product is not actually good enough, so
  something better runs on a short list afterwards.

**An embedding is a lossy compression of a document. It is chosen so that one
specific cheap operation approximates one specific expensive relation.** Keep
hold of that sentence. The rest of {{part:11}} follows from it. In plain words:
you squash each document down to a short list of numbers, losing detail, but in
a way that makes "multiply and add" a decent stand-in for "is this relevant?".

> **NOTE:** This is why "embedding" and "representation" do not mean the same
> thing in this part. Every embedding is a representation. A representation is
> an embedding only when someone has set things up so that a dot product in it
> means something.

### The by-product and the artefact

Two different things get called embeddings, and they are not the same kind of
object.

**Learned as a by-product.** Word2vec's vectors ({{cite:mikolov2013distributed}})
come out of a model trained to predict nearby words. BERT's hidden states
({{cite:devlin2019bert}}) come out of a model trained to fill in hidden
(masked) words. ELMo's vectors ({{cite:peters2018}}) come out of a language
model. In each case the vectors are *internal state* that turned out to be
useful. Similar things do end up near each other. But that is a lucky side
effect of the training signal. Nobody optimised for it.

**Trained to be an embedding.** SBERT ({{cite:reimers2019}}), DPR
({{cite:karpukhin2020dpr}}), SimCSE ({{cite:gao2021simcse}}) and E5
({{cite:wang2022e5}}) are trained differently. Their objective *takes two
embeddings as inputs, and its value depends on their dot product*. The geometry
is the thing being optimised, not a side effect.

The gap in retrieval quality between these two groups is not small.
Mean-pooled BERT is a poor retriever. The same encoder after contrastive
fine-tuning is a good one, and the weights hardly had to change. What changed
is that the geometry became the target of training. Think of a student who has
read a lot (the by-product) versus one who has also practised the exact exam
format (the trained embedding).

## 5. Formal Explanation

Let $q$ be a query and $d$ a document, both strings of text. An **embedding
model** is a function $f_\theta$ from strings to $\R^k$, that is, to lists of
k real numbers. A **scorer** is

$$ s(q, d) = f_\theta(q)\T f_\theta(d) $$ (eq:embedding-score)

The design question is this: what must $f_\theta$ satisfy so that
{{eq:embedding-score}} ranks documents by relevance?

Write $R(q)$ for the set of documents relevant to $q$. The requirement is about
order, not about exact values:

$$ s(q, d^+) > s(q, d^-) \quad \forall\, d^+ \in R(q),\; d^- \notin R(q) $$ (eq:ranking-constraint)

In plain words: every relevant document must score higher than every
irrelevant one. Three things follow straight away. Practitioners often get each
of them wrong.

**The score has no absolute meaning.** {{eq:ranking-constraint}} only
constrains *differences* between scores. Nothing in training makes $s = 0.82$
mean anything by itself. Nothing makes scores comparable between two models,
or even between two queries under the same model. So thresholds on raw
similarity are not justified in general. Any system with a fixed
`similarity > 0.75` cut-off relies on a property nobody trained the model to
have.

**Magnitude is a free parameter unless you remove it.** Suppose $f_\theta$ has
no limits on vector length. Then you could raise {{eq:embedding-score}} for
*every* query just by scaling a document's vector up. A document with a large
norm (length) would show up for every query. That is the reason for
normalising:

$$ \hat{f}_\theta(x) = \frac{f_\theta(x)}{\lVert f_\theta(x) \rVert_2} $$ (eq:normalisation)

After this, {{eq:embedding-score}} is cosine similarity, and it lies in
$[-1, 1]$. {{ch:emb-similarity}} works out exactly what this does to the
geometry.

**The relation is not symmetric, but the function is.** $R(q)$ links a
*question* to an *answer*. That is not the same as similarity. A query and the
passage that answers it often look nothing alike. If you use one encoder for
both, you force the model to place unlike strings near each other. That is why
{{cite:karpukhin2020dpr}} uses two towers (two separate encoders). It is also
why {{cite:wang2022e5}} uses one encoder but adds distinct `query:` and
`passage:` prefixes, a cheaper way to get the same asymmetry.

> **IMPORTANT:** The prefix convention is a *contract*, not a formatting detail.
> Suppose you build an index with `passage:` prefixes and then query it without
> them. It is silently broken. It still returns results, they are just worse,
> and no error appears anywhere. This is the most common embedding bug that
> reaches production.

## 6. Mathematical Foundation

### 6.1 InfoNCE

{{eq:ranking-constraint}} is a set of inequalities. You cannot take its
gradient, so you cannot train on it directly. The standard fix
({{cite:oord2018cpc}}) turns it into a classification problem: given one
positive (the right document) and $N-1$ negatives (wrong ones), pick out the
positive.

Take a batch of pairs $\{(q_i, d_i)\}_{i=1}^{N}$. For query $q_i$, treat every
other document in the batch as a negative:

$$ \Loss_{\text{InfoNCE}} = -\frac{1}{N}\sum_{i=1}^{N} \log \frac{\exp(s(q_i,d_i)/\tau)}{\sum_{j=1}^{N} \exp(s(q_i,d_j)/\tau)} $$ (eq:infonce)

This is exactly cross-entropy ({{ch:dl-losses}}) for an $N$-way classification
whose logits (raw scores before the softmax) are similarities. Two things about
it are worth stating carefully.

**$\tau$ is not decoration.** The temperature $\tau$ rescales the logits.
Normalised similarities live in $[-1,1]$, a narrow range. Without $\tau$, the
softmax over them is nearly flat and the gradient nearly vanishes. With
$\tau = 0.05$ the range becomes $[-20, 20]$, which is a usable scale for
logits. **The size of the gradient scales as $1/\tau$.** So the temperature and
the learning rate are tied together. Tuning them separately wastes your search
budget. In plain words: halving the temperature has a similar effect to
doubling the step size, so they are not two independent dials.

**It is a bound on mutual information.** *Mutual information* measures how
much knowing one thing tells you about another. {{cite:oord2018cpc}}'s
derivation gives

$$ I(q; d) \;\geq\; \log N - \Loss_{\text{InfoNCE}} $$ (eq:infonce-mi-bound)

This is the theory behind the method. It is also its most-cited limit: **the
bound is capped at $\log N$.** No amount of training can push the estimate
above the log of the batch size. That is not just a loose bound. It is the
formal reason why batch size dominates.

### 6.2 Why batch size dominates

In {{eq:infonce}} the negatives come from the batch itself, at no extra
encoding cost. Each document is encoded once. It serves as the positive for its
own query and as a negative for $N-1$ others. So you get $N-1$ negatives per
step for free, and

$$ \frac{\text{negatives per step}}{\text{forward passes per step}} = \frac{N-1}{2N} \approx \frac{1}{2} $$ (eq:negative-efficiency)

But the *difficulty* of the task grows with $N$. Picking the positive out of
8,191 alternatives is much harder than picking it out of 31. To solve the
harder task, the model must learn finer distinctions. It is the difference
between finding a friend in a room of 31 people and in a stadium of 8,191.

This gives contrastive training a property almost nothing else in deep learning
has. **Here batch size is not a speed setting. It is a dial on how much the
objective itself can teach.** {{ch:dl-optimizers}}'s usual advice is to pick
the batch size your hardware likes, then scale the learning rate. That advice
is wrong for this loss.

> **PRODUCTION TIP:** If you can afford only one hyperparameter sweep on an
> embedding model, sweep batch size. Use gradient checkpointing (recomputing
> some values to save memory) or a batch gathered across several devices to
> push it further than memory would normally allow. Everything else matters
> less.

### 6.3 Alignment and uniformity

{{cite:gao2021simcse}} splits what {{eq:infonce}} is really optimising into two
quantities you can measure on the unit sphere. Take positive pairs
$(x, x^+) \sim p_{\text{pos}}$ (two things that should match) and any two points
$x, y \sim p_{\text{data}}$ from the data:

$$ \Loss_{\text{align}} = \E_{(x,x^+)} \lVert \hat f(x) - \hat f(x^+) \rVert^2 $$ (eq:alignment)

$$ \Loss_{\text{uniform}} = \log \E_{x,y} \exp\!\big(\!-2\lVert \hat f(x) - \hat f(y) \rVert^2\big) $$ (eq:uniformity)

Alignment wants positives close together. Uniformity wants everything spread
evenly over the sphere. **The two pull against each other, and that tug-of-war
is the entire design space of embedding training.** If you collapse all points
to one spot, alignment is perfect and uniformity is as bad as it can be. If you
scatter points at random, you get the reverse. In plain words: you want
matching pairs to sit together, but you also want the whole map used, not
everyone crowded into one corner.

This split is useful because you can compute both terms on unlabelled data.
They catch failures that accuracy metrics hide. A model with good alignment and
terrible uniformity returns the same handful of documents for every query. That
looks like a ranking bug, but it is really a geometry problem.

### 6.4 Anisotropy

The specific illness of by-product embeddings has a name: *anisotropy*. It means
the vectors do not point evenly in all directions. To measure it, define the
mean pairwise cosine of a collection of documents (the usual technical word for
such a collection is a *corpus*):

$$ \bar{c} = \E_{x \neq y}\big[\hat f(x)\T \hat f(y)\big] $$ (eq:mean-cosine)

For an isotropic (evenly spread) distribution on the sphere in $k$ dimensions,
$\bar{c} \approx 0$ with spread $O(1/\sqrt{k})$. In plain words: random
directions are, on average, unrelated, and the wobble around zero shrinks as the
dimension grows. For mean-pooled hidden states of a masked language model,
$\bar{c}$ is usually far above zero. The embeddings fill a narrow cone instead
of the whole sphere, like torch beams all pointed at nearly the same spot.

The damage is to *dynamic range*, the spread of scores you get. It is worth
being precise here, because the usual explanation is vague. Anisotropy does not
necessarily change the ranking. What it does is squeeze all scores into a
narrow band. As a result:

- score thresholds become meaningless, since everything scores 0.8–0.95;
- the floating-point differences between the top candidates shrink toward
  numerical noise;
- any later component that treats the score as a confidence is reading a signal
  that has been squeezed flat. Examples are a rule for refusing to answer
  ({{ch:llm-hallucination}}) and a fusion weight ({{ch:emb-hybrid}}).

**Removing the mean vector of the collection before normalising fixes the
anisotropy itself.** It costs one pass over the collection. Whether that helps
*retrieval* is a separate question, and the answer is less comfortable.
{{sec:9-practical-example}} measures both. It finds a case where the geometry
gets better and retrieval gets worse.

## 7. Internal Mechanics

### 7.1 The dual encoder

```mermaid {#fig:dual-encoder caption="A dual encoder. The two towers may share weights; what matters is that the query and document paths never interact before the dot product, which is what makes documents pre-encodable."}
flowchart LR
    Q["query string"] --> QE["encoder<br/>(query tower)"]
    D["document string"] --> DE["encoder<br/>(doc tower)"]
    QE --> QP["pool → R^k"]
    DE --> DP["pool → R^k"]
    QP --> N1["L2 normalise"]
    DP --> N2["L2 normalise"]
    N1 --> S["dot product"]
    N2 --> S
    S --> R["score"]
    DP -.->|"offline, once"| IDX[("vector index")]
```

{{fig:dual-encoder}} shows the rule that defines this family of models: **the
query and the document never meet before the dot product.** That rule is what
allows the dashed path. You encode the whole collection once, offline, and
store the results. A cross encoder ({{ch:emb-reranking}}) drops the rule. It
reads query and document together, which is more accurate. The price is that
you can no longer encode the collection ahead of time.

### 7.2 Pooling

The encoder produces one vector per token (word piece). The index needs one
vector per document. *Pooling* is how you combine the many into one. Here are
the choices, and what is actually known about them:

| Pooling | Definition | When it works |
|---|---|---|
| CLS | take position 0's output | only if trained for it; arbitrary otherwise |
| mean | average over non-pad tokens | robust default, the usual choice |
| max | element-wise max | rarely better, occasionally on keyword-ish tasks |
| last | final non-pad token | for causal encoders, where it is the only position that has seen everything |

The choice between mean and CLS makes little difference *once the model is
trained contrastively*. Before that, it makes a big difference. Untrained, the
CLS position is nearly arbitrary. Untrained mean pooling at least averages away
some noise. This is one more case of the chapter's theme: the pooling choice
matters most exactly when nobody optimised the geometry.

> **WARNING:** Mean pooling must ignore padding tokens (the filler added to make
> all texts in a batch the same length). If you include them in the mean, a
> document's embedding depends on the longest document in its batch. That bug
> survives every unit test that encodes one document at a time.

### 7.3 What the gradient does

Differentiate {{eq:infonce}} with respect to the query embedding. The result is
worth reading, because it explains the whole body of research on negatives:

$$ \frac{\partial \Loss_i}{\partial \hat f(q_i)} = \frac{1}{\tau}\Big[\sum_{j} p_{ij}\,\hat f(d_j) - \hat f(d_i)\Big], \qquad p_{ij} = \softmax_j\!\big(s(q_i,d_j)/\tau\big) $$ (eq:infonce-gradient)

The query is pulled toward its positive. It is pushed away from a
*softmax-weighted average of the negatives*. The weights are the key. A
negative that already scores low contributes almost nothing.

**Random negatives stop teaching almost at once.** Once the model can tell a
query about tax law from a document about baking, those pairs have $p_{ij}
\approx 0$ and drop out of {{eq:infonce-gradient}}. Only negatives that look
plausibly relevant, the *hard* negatives, carry any gradient. That is the
whole argument for mining them ({{cite:karpukhin2020dpr}}), and it is the
subject of {{ch:emb-models}}. In plain words: a practice exam full of
obviously wrong options teaches you nothing once you have learned the basics.
Tricky options are what keep you learning.

## 8. Implementation

```python {tier=A name=contrastive-geometry}
"""Contrastive training on a toy corpus: what InfoNCE does to geometry.

Each ITEM has a latent vector. It is observed twice -- once as a "query" view
and once as a "document" view -- through a shared random projection, plus:

  * a large constant OFFSET shared by everything, which is what makes raw
    observations anisotropic, exactly as a language model's hidden states are;
  * a constant Q_SHIFT applied to queries only, which is the query/document
    asymmetry of eq:ranking-constraint in its simplest possible form.

Retrieval task: given a query view, find its own document view among 1,200
candidates. We compare four encoders on identical data and report anisotropy
(eq:mean-cosine), the scale-free positive margin, alignment (eq:alignment),
uniformity (eq:uniformity), and accuracy@1.
"""
import numpy as np

rng = np.random.default_rng(11)

D_LAT, D_OBS, D_EMB = 12, 64, 16
N_TRAIN, N_TEST = 6000, 1200
TAU = 0.07

proj = rng.normal(size=(D_LAT, D_OBS)) / np.sqrt(D_LAT)
offset = rng.normal(size=D_OBS) * 3.0          # shared by queries AND documents
q_shift = rng.normal(size=D_OBS) * 0.8         # queries only


def sample(n):
    z = rng.normal(size=(n, D_LAT))
    base = z @ proj + offset
    q = base + q_shift + rng.normal(scale=0.55, size=(n, D_OBS))
    d = base + rng.normal(scale=0.55, size=(n, D_OBS))
    return q, d


def unit(x):
    return x / np.linalg.norm(x, axis=1, keepdims=True)


Q_tr, D_tr = sample(N_TRAIN)
Q_te, D_te = sample(N_TEST)
mu_all = np.concatenate([Q_tr, D_tr]).mean(axis=0)     # one mean for everything
mu_q, mu_d = Q_tr.mean(axis=0), D_tr.mean(axis=0)      # one mean per side


def mean_cosine(emb, n=800):
    """Mean pairwise cosine of the corpus (eq:mean-cosine)."""
    i, j = rng.choice(len(emb), n), rng.choice(len(emb), n)
    k = i != j
    return float(np.mean(np.sum(emb[i[k]] * emb[j[k]], axis=1)))


def margin(qe, de):
    """Mean positive cosine minus mean random cosine: scale-free dynamic range."""
    return float(np.mean(np.sum(qe * de, axis=1))) - mean_cosine(de)


def alignment(qe, de):
    """E||f(q) - f(d+)||^2 over true pairs (eq:alignment)."""
    return float(np.mean(np.sum((qe - de) ** 2, axis=1)))


def uniformity(emb, n=800):
    """log E exp(-2||f(x) - f(y)||^2) over random pairs (eq:uniformity)."""
    i, j = rng.choice(len(emb), n), rng.choice(len(emb), n)
    k = i != j
    d2 = np.sum((emb[i[k]] - emb[j[k]]) ** 2, axis=1)
    return float(np.log(np.mean(np.exp(-2.0 * d2))))


def accuracy(qe, de):
    """Is a query's nearest document its own partner, out of all N_TEST?"""
    return float(np.mean(np.argmax(qe @ de.T, axis=1) == np.arange(len(qe))))


# ---- The trained encoder: a linear map fitted with InfoNCE (eq:infonce) ------
W = rng.normal(scale=0.05, size=(D_OBS, D_EMB))


def infonce_step(W, batch_q, batch_d, lr):
    """One InfoNCE step with in-batch negatives; explicit gradient, no autograd."""
    Zq_raw, Zd_raw = batch_q @ W, batch_d @ W
    nq = np.linalg.norm(Zq_raw, axis=1, keepdims=True)
    nd = np.linalg.norm(Zd_raw, axis=1, keepdims=True)
    Zq, Zd = Zq_raw / nq, Zd_raw / nd

    logits = Zq @ Zd.T / TAU
    logits -= logits.max(axis=1, keepdims=True)
    P = np.exp(logits)
    P /= P.sum(axis=1, keepdims=True)
    loss = -np.mean(np.log(np.clip(np.diag(P), 1e-12, None)))

    G = P.copy()                                   # dL/dlogits (eq:infonce-gradient)
    G[np.arange(len(G)), np.arange(len(G))] -= 1.0
    G /= len(G) * TAU
    dZq, dZd = G @ Zd, G.T @ Zq

    def through_norm(dZ, Z, n):                    # backprop through L2 normalise
        return (dZ - Z * np.sum(dZ * Z, axis=1, keepdims=True)) / n

    dW = (batch_q.T @ through_norm(dZq, Zq, nq)
          + batch_d.T @ through_norm(dZd, Zd, nd))
    return W - lr * dW, loss


BATCH, STEPS, LR = 256, 3000, 0.5
for step in range(STEPS + 1):
    idx = rng.choice(N_TRAIN, BATCH, replace=False)
    W, loss = infonce_step(W, Q_tr[idx], D_tr[idx], LR)
    if step % 1000 == 0:
        print(f"  step {step:4d}  InfoNCE loss {loss:.4f}"
              f"   (chance = log {BATCH} = {np.log(BATCH):.3f})")

encoders = {
    "raw (by-product)":     (unit(Q_te),        unit(D_te)),
    "centred (global mean)": (unit(Q_te - mu_all), unit(D_te - mu_all)),
    "centred (per side)":   (unit(Q_te - mu_q), unit(D_te - mu_d)),
    "trained (InfoNCE)":    (unit(Q_te @ W),    unit(D_te @ W)),
}

print(f"\n{'encoder':<22}{'mean cos':>10}{'margin':>9}{'align':>8}"
      f"{'uniform':>9}{'acc@1':>8}")
print("-" * 66)
for name, (qe, de) in encoders.items():
    print(f"{name:<22}{mean_cosine(de):>10.4f}{margin(qe, de):>9.4f}"
          f"{alignment(qe, de):>8.4f}{uniformity(de):>9.4f}{accuracy(qe, de):>8.4f}")

print("""
Read the ALIGN column last, and read it sceptically. The raw embeddings have the
BEST alignment of the four -- and the worst retrieval but one. That is not a
paradox, it is the point: alignment is an absolute squared distance, and raw
vectors are crammed into a narrow cone (mean cosine 0.90) where EVERY pair is
close, positives included. Alignment measured on its own rewards collapse.

The MARGIN column is the scale-free version and it ranks the encoders correctly.
It is the gap eq:ranking-constraint actually cares about: how much closer a true
pair is than a random one.

Now compare the two centrings, which is the result worth taking away. Removing
one global mean fixes the anisotropy -- and makes retrieval WORSE than doing
nothing. Removing a mean per side fixes it and improves retrieval substantially.
The difference is Q_SHIFT: queries and documents have different distributions,
the global mean centres neither of them, and once the large shared offset is
gone that asymmetry is a much larger fraction of what remains. Anisotropy was
masking it.

So the cheap geometric fix is real but conditional. It requires knowing that
queries and documents are different populations -- which is the same fact that
motivates two towers and query/passage prefixes in section 5. And only the
TRAINED encoder closes the gap, because only it was told which pairs go
together.""")
```

## 9. Practical Example

The listing above is the practical example, and its output table is the
argument. Read the columns in this order.

**Mean cosine — the anisotropy.** The raw embeddings have a mean pairwise
cosine of around 0.90. Every document points in nearly the same direction,
because the constant `offset` dominates each vector. This is a deliberately
exaggerated version of what a masked language model's pooled hidden states do.
It is why the cosine between two unrelated BERT sentences is often 0.85 rather
than near zero.

**Margin — what anisotropy costs.** The raw encoder's positive margin is about
0.05. That is how much higher the right document scores than the wrong ones.
All of its useful signal is squeezed into the last two decimal places of a
number near 0.9. Nothing is *wrong* with the ranking that results. It still
retrieves correctly 72% of the time. But every later user of the score is
reading a flattened signal. That is the practical damage that
{{sec:6-mathematical-foundation}} described.

**Alignment — the trap.** The raw encoder has the *best* alignment of the four
and nearly the worst retrieval. Take a moment with this, because people often
quote {{eq:alignment}} as a quality measure on its own.

Alignment is an absolute squared distance between normalised vectors. When all
points sit in a narrow cone, every pair is close, positives included. So
alignment looks excellent for the same reason retrieval is mediocre.
**Alignment measured alone rewards collapse.** That is exactly why
{{cite:gao2021simcse}} introduced it *paired* with uniformity. Neither number
means anything without the other. The margin, which does not depend on scale, is
the honest single-number summary.

**The two centrings — the result to take away.** Removing one global mean fixes
the anisotropy completely. Yet it makes retrieval **worse than doing nothing at
all**: about 64% against 72%. Removing a separate mean for queries and for
documents fixes the anisotropy and improves retrieval a lot, to about 85%.

The mechanism is `q_shift`. Queries and documents come from different
distributions, so their averages differ. A single global mean centres neither
of them. That error was always there. But while the large shared `offset`
dominated the vectors, it was a small part of each one. Remove the offset, and
the same absolute error becomes a large part of what is left. **The anisotropy
was hiding the asymmetry.** It is like a loud fan in a room. Turn it off, and a
faint buzz you never noticed suddenly becomes the main sound.

This is the chapter's main structural point arriving as a number rather than a
claim. Queries and documents are different populations
({{sec:5-formal-explanation}}). The same fact justifies two towers
({{cite:karpukhin2020dpr}}) and the `query:`/`passage:` prefix convention
({{cite:wang2022e5}}). A fix that ignores it can cost more than it gains.

**Trained.** Mean cosine is near zero. The margin is about 0.93, an order of
magnitude (roughly ten times) above the raw encoder's. Accuracy is 96%. Only the
trained encoder saw which pairs belong together. No after-the-fact processing
can replace that information.

> **NOTE:** Centring is still the cheapest useful fix available in this part.
> People often overlook it because it trains nothing. But compute it separately
> for each side. Measure retrieval before and after, rather than trusting the
> geometry diagnostics. In this experiment, all the diagnostics improved and the
> metric that mattered went down.

## 10. Production Considerations

**The embedding model is a schema version for the index.** Vectors from two
model versions cannot be compared. They are not just worse together; they are
*meaningless* together, because the two spaces have no relation to one another.
There is no step-by-step migration path and no partial upgrade. In practice:

- store the model name and version *with the index*, not in a config file
  somewhere else;
- treat a model upgrade as a full re-embed of the collection plus an index
  rebuild. Budget for it as such, and plan to run two indexes during the
  switch-over;
- refuse queries whose embedding model version does not match the index's, and
  do it loudly, at the API boundary. A version mismatch produces
  plausible-looking results and no error. That is the worst kind of failure
  there is, because nobody notices it.

**Batch the encoding.** Encoding a collection one document at a time wastes
most of the accelerator (the GPU or similar chip). The reasons are the ones
{{ch:llm-inference}} gave about arithmetic intensity. Encoding a collection is
prefill-shaped work: limited by computation and easy to run in parallel. So run
it at the largest batch that fits.

**Truncation is silent data loss.** Encoders have a maximum sequence length.
Most libraries drop whatever goes past it without a warning. Take a 4,000-word
document encoded by a 512-token model. You get an embedding of its first few
paragraphs. That is a very different thing from an embedding of the whole
document. Log the truncation rate. If it is not near zero, chunking (splitting
documents into pieces) is not optional.

**Normalise once, when you write the vectors.** If you store normalised vectors,
the index's dot product is a cosine by construction. That removes a whole class
of bug where one code path normalises and another does not.

## 11. Common Mistakes

**Treating similarity scores as calibrated.** Calibrated would mean you could read a
score directly as a probability of relevance. They are not calibrated, as
{{eq:ranking-constraint}} shows. A threshold tuned on one model is wrong for the
next one. It is often wrong for the same model after the collection changes.

**Comparing scores across models.** A score of 0.82 from one model and 0.82
from another are unrelated numbers. To compare two models, re-rank one shared
set of candidates with both. Do not compare the raw numbers.

**Forgetting the query/passage prefix.** The damage is silent, large and very
common ({{cite:wang2022e5}}).

**Averaging embeddings to represent a set.** The mean of a document's chunk
embeddings is not the document's embedding. It lands in the middle of the
chunks and may be close to none of them. Think of averaging the locations of
several shops in a city: you get a point that may be in a park with no shop at all.
This is the single-vector bottleneck ({{ch:emb-reranking}}) in miniature.

**Centring queries and documents by the same mean.** They are different
populations with different averages ({{sec:9-practical-example}}). One global
mean centres neither. This is the case where a fix that improves every geometry
diagnostic makes retrieval worse.

**Using an embedding model as a general text encoder.** Contrastive training
optimises specifically for the *retrieval* geometry. So embeddings from a
retrieval model are often worse for classification than the underlying
language model's hidden states. The push for uniformity destroys structure
that a linear classifier would have used.

**Assuming more dimensions is better.** {{ch:emb-models}} takes this apart
properly, using {{cite:ni2021gtr}}. Here it is enough to say this: the dimension
is a cost setting, and the real capacity lives in the encoder.

## 12. Failure Modes

**Representation collapse.** The model maps everything to nearly one point.
Alignment is excellent, uniformity is a disaster, and retrieval is random.
Diagnose it with {{eq:uniformity}}. The loss curve will not show it, because
{{eq:infonce}} can look healthy while the batch is easy to separate for
meaningless reasons. Usual causes: $\tau$ set too large, a learning rate too
high early in training, or positives that are near-duplicates of each other.

**Anisotropic drift.** The collection's mean vector shifts as you add
documents. So a centring step computed when you built the index slowly stops
centring. Recompute it on a schedule. Or store the mean with the index and
work it out again at each rebuild.

**Hard-negative poisoning.** Sometimes a mined "negative" is actually relevant.
It then teaches the model to push apart things that belong together. And
{{eq:infonce-gradient}} gives it a *heavy* weight exactly because it scores
high. The catch with hard-negative mining is that it works best on exactly the
examples where it is most likely to be wrong.

**Asymmetry mismatch.** The index was built with the document prefix, but
queries are sent without it. Or a symmetric model is used for an asymmetric
task. Either way you get results that look plausible and are always mediocre.
There is no error message.

**Truncation cliff.** Suppose some documents in your collection are longer than
the encoder's limit. Then long documents are found less often than they should
be, every time. They are represented only by their opening paragraphs.

## 13. Alternatives

**Cross-encoders.** Score $(q,d)$ together and skip the vector entirely. They
are better by a wide margin. But you cannot use them as a first stage, because
the collection cannot be encoded ahead of time. See {{ch:emb-reranking}}.

**Multi-vector / late interaction.** Keep one vector per token
({{cite:khattab2020colbert}}). This recovers much of the cross-encoder's
quality, at 10–100× the storage. In plain words: ten to a hundred times as much
disk and memory. See {{ch:emb-reranking}}.

**Learned sparse.** Represent documents as sparse vectors over the vocabulary,
with one slot per word and most slots zero. Serve them with an inverted index.
This keeps the exact-match behaviour that dense embeddings destroy. See
{{ch:emb-hybrid}}.

**Lexical retrieval.** BM25 uses no learning at all. It is still competitive on
data unlike any training data. See {{ch:emb-hybrid}}.

**Fine-tuned classifiers.** Sometimes the task is really sorting into a fixed
set of labels, not searching an open collection. Then an embedding is a detour.
Train a classifier instead ({{ch:nlp-extraction}}).

## 14. Evaluation

**Intrinsic geometry** can be computed on unlabelled data. It works as a quick
smoke test. Measure the mean pairwise cosine ({{eq:mean-cosine}}), alignment
({{eq:alignment}}) and uniformity ({{eq:uniformity}}). These catch collapse and
anisotropy before you run any retrieval metric, and they cost nothing.

**Read them together, never one at a time.** {{sec:9-practical-example}} shows
an encoder with the best alignment in its group and nearly the worst retrieval.
That happens because collapse alone minimises alignment. If you want one
number, use the positive margin: the mean cosine of positive pairs minus the
mean cosine of random pairs. It does not depend on scale, so you can compare it
across encoders whose scores are spread differently.

**And treat all of them as necessary, not sufficient.** The same section shows
a change that improved every intrinsic measure while retrieval fell. Intrinsic
geometry can prove an embedding is broken. It cannot prove one is good. Like a
car's dashboard lights: a red light means trouble, but no lights does not
promise a smooth trip.

**Extrinsic retrieval quality** is what actually matters. Measure recall@k and
nDCG@k against human relevance judgements on *your* collection. recall@k asks
how many relevant documents made the top k. nDCG@k also rewards putting them
near the top. {{ch:emb-models}} covers this properly.

**The distinction people blur.** It comes up again and again in this part.
*Index* recall asks: did the ANN structure return the true nearest neighbours?
*Retrieval* quality asks: were the nearest neighbours the relevant documents?
These are different. A perfect index over a bad embedding finds the wrong
documents perfectly. {{ch:emb-ann}} measures the first. This chapter and
{{ch:emb-models}} are about the second.

**What not to evaluate on.** Obviously not the training positives. But also not
any benchmark whose data plausibly overlaps your model's training set. For a
modern embedding model, that is most public benchmarks. {{ch:fm-datasets}}'s
argument about contamination (test data leaking into training data) applies
here in full.

## 15. Advanced Concepts

**The bound is the batch.** {{eq:infonce-mi-bound}} caps the mutual
information you can estimate at $\log N$. That is a real theoretical limit, not
a side effect of optimisation. It explains why the field's answer to "how do I
get more negatives?" has been mechanical rather than a new algorithm: memory
banks, momentum queues ({{cite:izacard2022contriever}}) and gathering across
devices.

**Temperature as a hardness knob.** A small $\tau$ focuses
{{eq:infonce-gradient}}'s weight on the hardest negatives. In effect it does
hard-negative mining on its own. That is why $\tau$ interacts with negative
mining. Doing both aggressively is doing the same thing twice. The usual
symptom is unstable training.

**Whitening as the general form of centring.** Subtracting the mean removes the
first moment (the average). Whitening also removes the second moment. It
decorrelates the dimensions and rescales them by the covariance's inverse
square root, so every direction has the same spread. It helps more than
centring. But it can blow up noise directions with small eigenvalues (directions
where the data barely varies). So it is normally applied with a shrinkage term
that holds it back.

**Why uniformity is the right second term.** {{eq:uniformity}} is the log of a
Gaussian-kernel energy. The uniform distribution on the sphere minimises it.
The choice is not arbitrary. It is the only pairwise potential whose minimum is
uniform in every dimension. That is what lets you compare it across models of
different widths.

**Embeddings as an interface, not a representation.** This is the deepest way
to see it, and {{part:12}} depends on it. An embedding is the *interface*
between a model and a database. It has a version. It has a contract: dimension,
normalisation, prefix convention and metric. It has a migration cost. Teams
that treat it as a component rather than an interface discover the contract
only when it breaks.

## 16. Connection to Previous Chapters

{{ch:dl-autoencoders}} asked for a bottleneck that keeps enough to rebuild the
input. This chapter asks for one that keeps a *relation*. That difference is
why an autoencoder's latent space is a poor space for retrieval.
{{ch:nlp-static-embeddings}} and {{ch:nlp-contextual}} produced the by-product
embeddings this chapter compares against. {{ch:nlp-similarity}} introduced the
bi-encoder/cross-encoder split from experiments. Here it follows from
{{fig:dual-encoder}}'s structural rule. {{ch:dl-losses}}'s cross-entropy is
{{eq:infonce}} with similarities as logits. {{ch:llm-inference}}'s
argument about arithmetic intensity is why encoding a collection must be
batched. {{ch:fm-datasets}}'s warning about contamination applies directly to
embedding benchmarks.

## 17. Exercises

1. Derive {{eq:infonce-gradient}} from {{eq:infonce}}. Confirm that a negative
   with $p_{ij} = 0$ contributes nothing.
2. Show that on normalised vectors, three rankings give the same order: by
   cosine, by inner product, and by *decreasing* Euclidean distance. Then show
   that at least one of the three disagrees when vectors are not normalised.
3. Set `q_shift` to zero in `contrastive-geometry`. Before running it, predict
   what happens to the gap between the two centring rows. Then check.
4. Add a fifth encoder that whitens each side rather than centring each side.
   Does it beat per-side centring here? Does it still win when you reduce
   `N_TRAIN` to 200? What does that tell you about when to whiten?
5. Sweep `TAU` over $\{0.01, 0.05, 0.2, 1.0\}$ at a fixed learning rate. Explain
   the two ways it fails, using {{eq:infonce-gradient}}.
6. Sweep `BATCH` over $\{16, 64, 256\}$ at a fixed total number of steps. Relate
   the result to {{eq:infonce-mi-bound}}.
7. Build positives that are near-duplicates (observation noise 0.01). Show
   representation collapse using {{eq:uniformity}} while the loss looks
   healthy. Explain why alignment does not reveal it either.
9. Raise `D_LAT` to 40 while keeping `D_EMB` at 16. Explain the drop in accuracy
   for every encoder, in terms of what a 16-dimensional bottleneck can keep.
8. A colleague proposes treating any cosine above 0.75 as relevant. Write the
   argument against it in three sentences, using {{eq:ranking-constraint}}.

## 18. Interview Questions

1. What is an embedding *for*? (Your answer should mention the dot product.)
2. Why is mean-pooled BERT a poor retriever when BERT is a good language model?
3. Why does batch size matter unusually much for contrastive training?
4. What does the temperature in InfoNCE do, and what does it interact with?
5. A similarity score of 0.9: what does it tell you? (Nothing absolute.)
6. Your embedding model was upgraded. What must happen to the index?
7. How would you detect representation collapse without labelled data?
8. Why are hard negatives both essential and dangerous?
9. Queries and documents use the same encoder. When is that wrong?
10. A document is 5,000 words and your encoder takes 512 tokens. What gets
    stored, and what will go wrong?

## 19. Research Questions

1. Is there a training objective whose scores are *calibrated*, where 0.8 means
   the same thing across queries and models, without a separate calibration
   step? Nothing in {{eq:ranking-constraint}} forbids it, and nothing provides
   it.
2. Can an objective escape the $\log N$ ceiling in {{eq:infonce-mi-bound}}
   without being a contrastive classification, and still keep negatives free?
3. Is there a principled way to estimate in advance the dimension a collection
   needs, from properties of the collection you can measure?
4. Can two embedding spaces from different models be lined up after the fact
   well enough to avoid a full re-embed on upgrade? Procrustes alignment (a
   best-fit rotation from one space to the other) works partly. Nobody has made
   it good enough to trust an index to it.
5. Uniformity is defined against the uniform distribution on the sphere. Is that
   the right target when relevance has a hierarchy rather than being flat?

## 20. Chapter Summary

An embedding is a lossy compression of a document. It is chosen so that a dot
product between two of them approximates relevance. That definition, and not
"a vector representation of meaning", drives every design decision in
{{part:11}}.

Three consequences matter most.

- **The score is ordinal** ({{eq:ranking-constraint}}). It only tells you
  order. It has no absolute meaning, you cannot compare it across models, and
  thresholds on it are not justified.
- **The geometry must be the training target.** Representations learned as a
  by-product of some other goal are anisotropic ({{eq:mean-cosine}}) and poorly
  aligned. That is why contrastive training with InfoNCE ({{eq:infonce}})
  exists, and why centring alone recovers part of the gap.
- **Batch size controls capacity, not speed.** In-batch negatives make the task
  harder as $N$ grows, and {{eq:infonce-mi-bound}} caps the objective at
  $\log N$.

Alignment and uniformity ({{eq:alignment}}, {{eq:uniformity}}) make the
training readable. You can compute them without labels. They pull against each
other. They reveal collapse and anisotropy that a loss curve hides. You must
read them together. {{sec:9-practical-example}} shows an encoder with the best
alignment in its group and nearly the worst retrieval, because collapse alone
minimises alignment. And they are necessary rather than sufficient. The same
experiment improves every intrinsic measure with a change that makes retrieval
worse.

In day-to-day operation, the fact to carry forward is this: **an embedding
model is a versioned schema for an index**, with no step-by-step migration
path. The rest of this part builds on the geometry. {{ch:emb-similarity}} works
out what the dot product does in high dimensions. {{ch:emb-models}} covers how
to train and choose a model. {{ch:emb-vector-db}} through {{ch:emb-reranking}}
cover how to search the result.

## 21. Further Reading

- {{cite:oord2018cpc}} for InfoNCE and the mutual-information bound. Read
  Section 2.3 for the derivation of {{eq:infonce-mi-bound}}.
- {{cite:gao2021simcse}} for alignment and uniformity, and for the trick of
  using dropout as data augmentation. Its analysis of anisotropy is the clearest
  short treatment available.
- {{cite:reimers2019}} for the original argument that BERT needs contrastive
  fine-tuning to work as a sentence encoder.
- {{cite:karpukhin2020dpr}} for the dual encoder as a retrieval component, and
  for hard negatives.
- {{cite:wang2022e5}} for the asymmetric-prefix convention, and for where
  training pairs come from at scale.
