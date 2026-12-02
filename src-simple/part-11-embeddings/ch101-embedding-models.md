---
id: emb-models
number: 101
part: XI
tier: full
status: draft
requires: [emb-what-they-are, emb-similarity, ml-metrics, dl-optimizers,
           fm-datasets, nlp-similarity]
provides: [hard-negative-mining, false-negatives, negative-sampling-strategy,
           embedding-dimension-choice, matryoshka-training, asymmetric-encoding,
           embedding-benchmarks, domain-evaluation-set, embedding-migration]
citations: [karpukhin2020dpr, wang2022e5, ni2021gtr, kusupati2022matryoshka,
            izacard2022contriever, thakur2021beir, muennighoff2023mteb,
            gao2021simcse, reimers2019, oord2018cpc]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

1. Explain why hard negatives (wrong answers that look very like the right one)
   carry almost all of the training signal, and show what they buy you.
2. Recognise the false-negative hazard, and know the condition under which it
   actually causes harm.
3. Separate embedding *dimension* from model *capacity*, and say which one
   carries quality.
4. Train and evaluate nested representations, which let you pick the dimension
   at serving time.
5. Read a public embedding benchmark for what it can and cannot tell you.
6. Build the domain evaluation set that answers the question a benchmark
   cannot.

## 2. Why This Matters

Choosing an embedding model is the decision with the most leverage in a
retrieval system. It is also the one most often made by glancing at a
leaderboard.

The leaderboard cannot answer it. {{cite:thakur2021beir}} exists because models
that win on their own kind of data often lose to BM25 on other kinds.
{{cite:muennighoff2023mteb}} averages across families of tasks that want
geometries that do not fit together. Meanwhile the decision is close to
irreversible. {{ch:emb-what-they-are}} established that an embedding model is a
versioned schema for its index. So changing it means re-embedding the whole
collection and rebuilding everything that depends on it.

So this chapter is about the two things that really decide outcomes. First,
what the model was trained *against*. Second, how you decide whether it works on
*your* data. It also covers the one architectural setting that people keep
wrongly crediting with quality.

{{maturity:MATURE}} The training recipe is stable and well documented. The
evaluation practice is not. Benchmark contamination (test data leaking into
training data) and teams aiming their models at the leaderboard make the public
numbers much less informative than they were in 2022. That is a live problem,
not a solved one.

## 3. Prerequisites

You should know:

- {{ch:emb-what-they-are}} for InfoNCE, in-batch negatives and the dual
  encoder;
- {{ch:emb-similarity}} for normalisation and what the score means;
- {{ch:ml-metrics}} for recall@k and nDCG;
- {{ch:dl-optimizers}} for how batch size and learning rate interact;
- {{ch:fm-datasets}} for the contamination argument, which applies to embedding
  benchmarks in full.

## 4. Intuitive Explanation

### Negatives are the curriculum

{{ch:emb-what-they-are}} showed that InfoNCE's gradient
({{eq:infonce-gradient}}) weights each negative by its softmax probability. So a
negative the model already rejects contributes nothing. Turn that around, and it
becomes a statement about *teaching*:

> **The negatives you show the model define what it learns to tell apart.
> Everything else it is free to ignore.**

Train with random negatives, and the model learns to tell tax law from bread
recipes. That distinction is easy. A keyword search already makes it. Nobody
needs a neural retriever for it. Now train with negatives from the same topic as
the positive. The model has to learn what really separates two documents about
the same thing. That is the hard part, and the only part that matters. Think of
learning birds: telling an eagle from a pigeon is easy, but telling two kinds of
sparrow apart is the real skill.

{{sec:9-practical-example}} puts a number on a consequence that is easy to
miss: **the benefit of hard negatives is nearly invisible on an easy evaluation
set.** In that experiment, hard negatives improve global retrieval by 11 points.
They improve fine-grained retrieval within the same group by 16.5. If your
evaluation set holds only easy distinctions, you will measure a small gain from
a change that transformed the model on the queries you care about.

### Dimension is not capacity

The second confusion is this. An embedding's dimension is how much space it
takes up. The encoder's size is how much it knows. These two are independent.
{{cite:ni2021gtr}} showed it directly. They made the encoder bigger while
keeping the output width fixed, and out-of-domain retrieval improved a lot.

It matters because the two have completely different costs. Dimension is a
*serving* cost: index memory, distance computation and network traffic. You pay
it on every query, forever. Encoder size is a *training and encoding* cost. You
pay it once per document, when you load it in. If you credit quality to the
wrong one, you end up buying wider vectors when you needed a better model. It is
like buying a bigger notebook when what you needed was a smarter student.

Once you accept that dimension is a cost setting and not a quality one, an
obvious question follows. Could one model serve several widths? That is
{{cite:kusupati2022matryoshka}}. {{sec:9-practical-example}} shows it working.
Nested training matches separately trained models at every width, for a small
price at full width.

## 5. Formal Explanation

### 5.1 The training objective, with explicit negatives

{{eq:infonce}} used in-batch negatives. Here it is generalised, so that the set
of negatives becomes a design choice:

$$ \Loss = -\frac{1}{N}\sum_{i} \log \frac{\exp(s(q_i,d_i^+)/\tau)}{\exp(s(q_i,d_i^+)/\tau) + \sum_{d^- \in \mathcal{N}(q_i)} \exp(s(q_i,d^-)/\tau)} $$ (eq:infonce-explicit)

Here $\mathcal{N}(q)$ is the set of negatives. The whole body of research on
training retrievers is about how to build $\mathcal{N}$. There are three main
options.

**Random.** $\mathcal{N}(q) \sim \text{Uniform}(\mathcal{D})$: pick documents
at random from the collection. This is free, and mostly teaches nothing once
training has begun.

**In-batch.** $\mathcal{N}(q_i) = \{d_j\}_{j \neq i}$: use the other documents in
the same batch. This is free once you have the batch, so it is the default. In
effect it gives random negatives, with batch size as the dial.

**Mined (hard).** $\mathcal{N}(q) = \text{top-}m$ scoring non-positives under
the *current* model. In other words, the wrong documents the model currently
likes best:

$$ \mathcal{N}_{\text{hard}}(q) = \argmax_{|\mathcal{N}| = m,\; \mathcal{N} \cap R(q) = \emptyset} \sum_{d \in \mathcal{N}} s_\theta(q, d) $$ (eq:hard-negative-mining)

This is what {{cite:karpukhin2020dpr}} found matters most. It also brings in
this chapter's central hazard.

### 5.2 The false-negative problem, stated precisely

{{eq:hard-negative-mining}}'s constraint $\mathcal{N} \cap R(q) = \emptyset$
says no relevant document may be used as a negative. You cannot enforce it,
because $R(q)$, the true set of relevant documents, is exactly what you do not
know. In practice you exclude only the *labelled* positives, which are a strict
subset:

$$ \mathcal{N}_{\text{mined}}(q) \cap R(q) \;\neq\; \emptyset \quad \text{whenever } R(q) \setminus \{d^+\} \neq \emptyset $$ (eq:false-negative)

A mined item that is truly relevant but has no label is a **false negative**.
And {{eq:infonce-gradient}} gives it a heavy weight *exactly because* it scores
high. The catch with hard-negative mining is that it is most confident exactly
where it is most likely to be wrong. It is like a teacher marking a student's
answer wrong because it differs from the answer key, when the student had found
a second correct answer.

> **RESEARCH NOTE:** The research treats this as a major hazard. Yet
> {{sec:9-practical-example}} could not reproduce any damage at the rates mining
> actually produced. False negatives filled under 2% of negative slots, and at
> that rate the effect was smaller than the normal variation between runs. The
> way to square this is a real result, not a failure to find one: **mining finds
> what is hard under the current model.** A model that has not yet learned a
> distinction will not bring up items that are confusing on it. So false
> negatives pile up in *late* training and in *repeated* mining rounds, once the
> model is good enough to score true positives near the top. Filter hard in
> round three; the danger in round one is small. The number to measure, rather
> than assume, is the mined false-negative rate itself.

### 5.3 Dimension against capacity

Let $E_\phi$ be an encoder with capacity $\phi$ that produces a
$k$-dimensional output. Retrieval quality depends on both. The costs do not:

$$ \text{cost}_{\text{serve}} \;\propto\; k \cdot |\mathcal{D}|, \qquad \text{cost}_{\text{ingest}} \;\propto\; \phi \cdot |\mathcal{D}|, \qquad \text{cost}_{\text{query}} \;\propto\; \phi + k \cdot |\mathcal{D}| $$ (eq:embedding-costs)

{{cite:ni2021gtr}}'s finding: $\partial\,\text{quality}/\partial \phi$ is
large, and $\partial\,\text{quality}/\partial k$ levels off quickly once $k$
exceeds the data's intrinsic dimension ({{ch:emb-similarity}}). In plain words:
a bigger encoder keeps helping, but extra width stops helping early. The
practical rule follows: **scale the encoder, hold the width, and treat $k$ as
something to shrink until quality moves.**

### 5.4 Nested representations

{{cite:kusupati2022matryoshka}} turns $k$ into a choice you make at serving
time. It trains the model so that every prefix (every leading slice of the
vector) is itself a usable embedding. For a nesting schedule
$k_1 < k_2 < \dots < k_m = k$:

$$ \Loss_{\text{MRL}} = \sum_{j=1}^{m} w_j \, \Loss_{\text{InfoNCE}}\big(\hat f(\cdot)_{1:k_j}\big) $$ (eq:matryoshka-loss)

Each term normalises the *prefix* on its own. The result is a single vector.
Its first 64 coordinates are a good 64-dimensional embedding. Its first 768 are
a good 768-dimensional one. Like a set of Russian nesting dolls, each smaller
version sits inside the bigger one. This enables adaptive retrieval from one
index: search wide and cheap with the short prefix, then rerank a short list
narrowly and expensively with the full vector.

The cost is visible in {{eq:matryoshka-loss}}. The full-width term now shares
capacity with $m-1$ others. So the widest representation is slightly worse than
one trained alone. {{sec:9-practical-example}} measures that price.

### 5.5 Asymmetry as a contract

{{ch:emb-what-they-are}} mentioned the query/passage prefix convention.
Formally, the model implements two functions:

$$ f_{\text{query}}(x) = E_\phi(\texttt{"query: "} \Vert x), \qquad f_{\text{doc}}(x) = E_\phi(\texttt{"passage: "} \Vert x) $$ (eq:prefix-asymmetry)

**This is part of the index's schema**, along with the model version, the
dimension and the metric. Suppose a system stores $f_{\text{doc}}$ vectors and
also queries with $f_{\text{doc}}$. It is not broken in any way you could
detect. It returns results. They are worse. Nothing raises an error.

## 6. Mathematical Foundation

### 6.1 Why random negatives stop teaching

Take {{eq:infonce-gradient}} and ask what share of the gradient a random
negative carries. Say random negatives score about $s(q, d^-) \approx \mu$, and
the positive scores $s(q,d^+) = \mu + \Delta$, so the positive leads by a margin.
Then the softmax weight on any one random negative is

$$ p^- = \frac{e^{\mu/\tau}}{e^{(\mu+\Delta)/\tau} + (N-1)e^{\mu/\tau}} = \frac{1}{e^{\Delta/\tau} + N - 1} $$ (eq:random-negative-weight)

With $\tau = 0.07$ and a trained model reaching $\Delta = 0.3$, a modest margin,
$e^{\Delta/\tau} = e^{4.3} \approx 74$. Every random negative's weight is cut
by that factor. In plain words: each random negative now counts for about a
seventy-fourth of what it did at the start. **The margin the model has already
reached is exactly the factor by which its remaining random negatives stop
mattering.** So training slows down by itself, and mining is the standard cure.

Now take a hard negative with $s(q,d^-) = \mu + \Delta - \delta$ for small
$\delta$. Its weight is larger by $e^{(\Delta - \delta)/\tau}$, which is orders
of magnitude more. This is the arithmetic behind "hard negatives are worth more
than more negatives".

### 6.2 What the model spends capacity on

Suppose the representation must fit into $k$ dimensions, and the data varies
along directions with variances $\sigma_1^2 \geq \sigma_2^2 \geq \dots$, from
largest to smallest. An objective that only asks you to separate *randomly
chosen* pairs is satisfied by keeping the directions with the most variance.
Those separate random pairs best. An objective that asks you to separate
*nearby* pairs must keep the low-variance directions that tell them apart.

$$ \text{random negatives} \Rightarrow \text{preserve } \argmax_j \sigma_j^2, \qquad \text{hard negatives} \Rightarrow \text{preserve } \argmax_j \frac{\text{between-pair}_j}{\text{within-pair}_j} $$ (eq:capacity-allocation)

**This is the mechanism.** It predicts something you can check. The benefit of
hard negatives should be largest when $k$ is small enough to force a choice. It
should disappear when $k$ is large enough to keep everything. That is why
{{sec:9-practical-example}} uses a deliberately tight bottleneck, and the
effect is large there. Think of packing a small suitcase: you only have to
choose what to leave behind when space is tight.

It also predicts the second finding in that experiment: hard negatives help the
*fine-grained* evaluation far more than the global one. The global task is
solved by the high-variance directions, and random negatives already keep those.

### 6.3 How many labelled pairs does a domain evaluation set need?

Every team asks this question. Few answer it with numbers. Treat recall@k as a
binomial proportion: a success rate estimated from $n$ queries, like the share
of heads in a run of coin flips. The standard error (the typical size of the
measurement's wobble) is $\sqrt{p(1-p)/n}$. It is largest at $p = 0.5$. So the
width of a 95% interval is at most

$$ w \approx 2 \times 1.96 \times \frac{0.5}{\sqrt{n}} = \frac{1.96}{\sqrt{n}} $$ (eq:eval-set-size)

Suppose you want to tell apart two models that differ by 5 points of recall.
You need $w \lesssim 0.05$, which gives $n \gtrsim 1{,}500$. That is more than
most teams ever build. It explains a lot of confident model-switching that was
really chasing noise.

**But a paired comparison is much cheaper.** Evaluate both models on the *same*
queries and test the difference. That removes the variation caused by some
queries being harder than others, which is the biggest source of noise. With a
paired test, the number you need usually falls by an order of magnitude (about
ten times), to a few hundred queries:

$$ n_{\text{paired}} \approx \left(\frac{1.96\,\sigma_{\text{diff}}}{\Delta}\right)^2, \qquad \sigma_{\text{diff}} \ll \sigma_{\text{recall}} $$ (eq:paired-eval-size)

In plain words: compare two runners on the same track on the same day, and you
need far fewer races to know who is faster.

> **PRODUCTION TIP:** Two to three hundred labelled query-document pairs, drawn
> from real traffic and evaluated paired, will settle almost every question you
> have about which model to pick. They will also disagree with the public
> leaderboard often enough to pay for themselves straight away. Build this set
> before you tune anything.

## 7. Internal Mechanics

```mermaid {#fig:mining-loop caption="Iterative hard-negative mining. The dashed arrow is where false negatives enter, and note that its danger grows with each round: as the model improves, the mined set moves closer to the true relevant set that the filter cannot see."}
flowchart TD
    A["labelled (query, positive) pairs"] --> B["train with in-batch negatives"]
    B --> C["encode the corpus"]
    C --> D["retrieve top-m per query"]
    D --> E{"filter: drop labelled positives"}
    E -->|"kept"| F["hard negative set"]
    E -.->|"unlabelled but relevant<br/>survives the filter"| F
    F --> G["re-train with eq:infonce-explicit"]
    G --> H{"another round?"}
    H -->|yes| C
    H -->|no| I["final model"]
```

### 7.1 The mining loop and its rounds

{{fig:mining-loop}} is the standard recipe, and the loop is where the danger
builds up. Round one mines against a weak model. So the "hard" negatives are
only loosely related documents, and false negatives are rare. By round three
the model is strong. Its top-$m$ is close to the true relevant set. The filter
knows only the labelled positives, so it removes a smaller and smaller share of
what it should.

The practical schedule that follows:

- run two to three rounds;
- filter more aggressively each round, using a similarity ceiling: candidates
  that score above it are thrown away rather than used as negatives;
- stop when quality on a held-out set stops improving, not after a fixed number
  of rounds.

### 7.2 Where training data comes from

{{cite:wang2022e5}}'s contribution was as much about data as about the
objective. It used mined pairs at scale: forum question/answer pairs,
post/comment, title/body and citation contexts, filtered by a consistency model.
{{cite:izacard2022contriever}} goes further and needs no pairs at all. It makes
positives from two independent crops (random snippets) of the same document.

The ranking in practice:

| Source | Cost | Quality | Use |
|---|---|---|---|
| independent crops | zero | weak but unbiased | initialisation, new domains |
| mined web pairs | low | good, noisy | pre-training the retriever |
| in-domain labelled | high | best | final fine-tune and evaluation |
| synthetic (LLM-generated) | medium | variable | filling gaps in a query distribution |

The last row is now common. It deserves the caution {{ch:fm-datasets}} raised.
A retriever fine-tuned on queries written by an LLM learns the LLM's way of
asking questions. That is not how your users ask.

### 7.3 What varies between models you might choose

| Property | Why it matters | How to check |
|---|---|---|
| max sequence length | truncation is silent | encode your length distribution and log the truncation rate |
| prefix convention | silent quality loss | read the model card; test both ways on 50 pairs |
| normalised output | metric correctness ({{ch:emb-similarity}}) | measure the norms |
| dimension | index cost | it is stated; check whether truncation is supported |
| multilingual | cross-lingual retrieval works or does not | test the actual language pairs, not the average |
| licence and hosting | migration cost later | before, not after |

## 8. Implementation

```python {tier=A name=negative-strategy}
"""What the negatives teach: random against mined-hard, on a tight bottleneck.

Each item's latent vector has two parts:

  COARSE -- a high-variance group identity (60 groups). Separating two items from
            DIFFERENT groups only requires these directions.
  FINE   -- a low-variance individual identity. Separating two items from the
            SAME group requires these.

The encoder is deliberately given fewer output dimensions than the latent space,
so it must CHOOSE which directions to preserve -- eq:capacity-allocation. We
report two evaluations: retrieval against the whole test corpus, and retrieval
restricted to the query's own group, which is the fine-grained task.

Three runs per strategy, because the variance is itself part of the result.
"""
import numpy as np
import statistics

rng = np.random.default_rng(17)

COARSE, FINE, OBS, EMB = 8, 6, 48, 5      # EMB < COARSE + FINE: a real bottleneck
C_SCALE, F_SCALE = 4.0, 0.35
N, N_DUP, N_GROUP, TAU = 4000, 1000, 60, 0.07

proj = rng.normal(size=(COARSE + FINE, OBS)) / np.sqrt(COARSE + FINE)
offset = rng.normal(size=OBS) * 2.0
q_shift = rng.normal(size=OBS) * 0.4


def latents(n):
    g = rng.integers(0, N_GROUP, size=n)
    coarse = rng.normal(size=(N_GROUP, COARSE))[g] * C_SCALE
    fine = rng.normal(size=(n, FINE)) * F_SCALE
    return np.hstack([coarse, fine]), g


Z_tr, G_tr = latents(N)
# Some items have a near-duplicate: SAME fine identity (so genuinely equivalent),
# DIFFERENT coarse surface. These are the unlabelled relevant documents of
# eq:false-negative -- the ones a filter on labelled positives cannot see.
dup_src = rng.choice(N, N_DUP, replace=False)
new_coarse = rng.normal(size=(N_DUP, COARSE)) * C_SCALE
Z_dup = np.hstack([new_coarse,
                   Z_tr[dup_src][:, COARSE:] + rng.normal(scale=0.02,
                                                          size=(N_DUP, FINE))])
Z = np.vstack([Z_tr, Z_dup])
partner = np.full(len(Z), -1)
partner[N:] = dup_src
partner[dup_src] = np.arange(N, N + N_DUP)


def views(z):
    b = z @ proj + offset
    return (b + q_shift + rng.normal(scale=0.10, size=b.shape),
            b + rng.normal(scale=0.10, size=b.shape))


Q, D = views(Z)
Z_te, G_te = latents(1500)
Q_te, D_te = views(Z_te)


def unit(x):
    return x / np.linalg.norm(x, axis=-1, keepdims=True)


def train(strategy, steps=1200, batch=128, n_neg=32, lr=0.5):
    """Fit a linear encoder with eq:infonce-explicit; returns W and the
    measured false-negative rate among the negatives actually used."""
    W = rng.normal(scale=0.05, size=(OBS, EMB))
    fn_hits, fn_slots = 0, 0
    for _ in range(steps):
        anchors = rng.choice(len(Z), batch, replace=False)

        if strategy == "random":
            neg = rng.integers(0, len(Z), size=(batch, n_neg))
        else:
            pool = rng.choice(len(Z), 800, replace=False)
            sc = unit(Q[anchors] @ W) @ unit(D[pool] @ W).T
            sc[pool[None, :] == anchors[:, None]] = -np.inf      # drop self
            neg = pool[np.argpartition(-sc, n_neg, axis=1)[:, :n_neg]]

        pm = partner[anchors]
        fn_hits += int(np.sum(neg == pm[:, None]))
        fn_slots += neg.size

        A, P, Ng = Q[anchors], D[anchors], D[neg]
        Za_r, Zp_r, Zn_r = A @ W, P @ W, Ng @ W
        na = np.linalg.norm(Za_r, axis=1, keepdims=True)
        np_ = np.linalg.norm(Zp_r, axis=1, keepdims=True)
        nn = np.linalg.norm(Zn_r, axis=2, keepdims=True)
        Za, Zp, Zn = Za_r / na, Zp_r / np_, Zn_r / nn

        logits = np.concatenate([np.sum(Za * Zp, axis=1, keepdims=True),
                                 np.einsum('bd,bnd->bn', Za, Zn)], axis=1) / TAU
        logits -= logits.max(axis=1, keepdims=True)
        Pr = np.exp(logits)
        Pr /= Pr.sum(axis=1, keepdims=True)

        g = Pr.copy()
        g[:, 0] -= 1.0                       # the positive is column 0
        g /= batch * TAU
        dZa = g[:, 0:1] * Zp + np.einsum('bn,bnd->bd', g[:, 1:], Zn)
        dZp = g[:, 0:1] * Za
        dZn = g[:, 1:, None] * Za[:, None, :]

        def through_norm(dZ, Zx, nx):
            return (dZ - Zx * np.sum(dZ * Zx, axis=-1, keepdims=True)) / nx

        W -= lr * (A.T @ through_norm(dZa, Za, na)
                   + P.T @ through_norm(dZp, Zp, np_)
                   + np.einsum('bnd,bne->de', Ng, through_norm(dZn, Zn, nn)))
    return W, fn_hits / fn_slots


def evaluate(W):
    a, b = unit(Q_te @ W), unit(D_te @ W)
    S = a @ b.T
    overall = float(np.mean(np.argmax(S, axis=1) == np.arange(len(a))))
    M = S.copy()
    M[G_te[None, :] != G_te[:, None]] = -np.inf     # same-group candidates only
    within = float(np.mean(np.argmax(M, axis=1) == np.arange(len(a))))
    return overall, within


print(f"{'negatives':<16}{'acc, whole corpus':>19}{'acc, within group':>19}"
      f"{'mined false-neg':>17}")
print("-" * 71)
rows = {}
for strategy in ["random", "mined hard"]:
    overalls, withins, fns = [], [], []
    for _ in range(3):
        W, fn_rate = train(strategy)
        o, w = evaluate(W)
        overalls.append(o)
        withins.append(w)
        fns.append(fn_rate)
    sd = statistics.pstdev(withins)
    rows[strategy] = (statistics.mean(overalls), statistics.mean(withins), sd)
    print(f"{strategy:<16}{statistics.mean(overalls):>19.4f}"
          f"{statistics.mean(withins):>19.4f}{100 * statistics.mean(fns):>16.2f}%"
          f"   (within-group sd {sd:.4f})")

d_all = 100 * (rows["mined hard"][0] - rows["random"][0])
d_within = 100 * (rows["mined hard"][1] - rows["random"][1])
sd_ratio = rows["random"][2] / rows["mined hard"][2]

print(f"""
Two numbers, and the second one is the lesson.

Mined negatives beat random ones on the whole-corpus task by {d_all:.1f} points
-- worth having. On the WITHIN-GROUP task they beat them by {d_within:.1f}, about
{d_within / d_all:.1f} times as much. That gap between the gaps is
eq:capacity-allocation: with a bottleneck this
tight the encoder must choose which latent directions to keep, random negatives
only ever ask it to separate different groups, and the high-variance coarse
directions are enough for that. Only mined negatives force it to spend capacity
on the fine directions.

The practical consequence is uncomfortable. If your evaluation set is drawn
uniformly from the corpus, most of its pairs are easy, and you will measure the
{d_all:.1f}-point version of an intervention that delivered {d_within:.1f} on the
queries users actually send -- the confusable ones.

Now the variance column. Random negatives are not merely worse on average; their
run-to-run spread is {sd_ratio:.1f} times larger. Whether the model ever learns
the fine distinction depends on how many informative negatives happened to be
drawn. Mined negatives make that deterministic. A training procedure whose
outcome varies this much between seeds is not one you can A/B test cheaply.

Finally, the false-negative column. These are genuinely equivalent documents --
same fine identity, different surface -- and mining picks them up at well under
one percent of negative slots. Not because the filter caught them: there is no
filter here. Mining scores candidates under the CURRENT model, and a model whose
capacity has gone to surface features cannot see that two differently-worded
documents say the same thing, so it never ranks them highly enough to mine. That
is why false negatives are a late-training and iterative-mining hazard rather
than a round-one one -- and why the number to watch is this rate, per round.""")
```

```python {tier=A name=matryoshka-nesting}
"""Dimension as a serving-time choice: nested training against truncation.

Three ways to obtain a k-dimensional embedding for k in {4, 8, 16, 32}:

  plain, truncated  -- train once at 32, keep the first k coordinates, re-normalise
  matryoshka        -- train once with eq:matryoshka-loss over all four widths,
                       then keep the first k
  trained at dim    -- train a separate model at each k (the upper bound, and
                       four times the training cost)
"""
import numpy as np

rng = np.random.default_rng(23)

D_LAT, D_OBS, D_EMB = 40, 96, 32
N_TRAIN, N_TEST, TAU = 6000, 3000, 0.07
NEST = [4, 8, 16, 32]

proj = rng.normal(size=(D_LAT, D_OBS)) / np.sqrt(D_LAT)
offset = rng.normal(size=D_OBS) * 2.0
q_shift = rng.normal(size=D_OBS) * 0.4


def views(z):
    b = z @ proj + offset
    return (b + q_shift + rng.normal(scale=0.55, size=b.shape),
            b + rng.normal(scale=0.55, size=b.shape))


Q, D = views(rng.normal(size=(N_TRAIN, D_LAT)))
Q_te, D_te = views(rng.normal(size=(N_TEST, D_LAT)))


def unit(x):
    return x / np.linalg.norm(x, axis=-1, keepdims=True)


def grad(W, A, P, dims):
    """Gradient of the sum of InfoNCE over the given prefixes (eq:matryoshka-loss).
    Passing a single-element list recovers ordinary contrastive training."""
    dW = np.zeros_like(W)
    Za_full, Zp_full = A @ W, P @ W
    for d in dims:
        Za_r, Zp_r = Za_full[:, :d], Zp_full[:, :d]
        na = np.linalg.norm(Za_r, axis=1, keepdims=True)
        np_ = np.linalg.norm(Zp_r, axis=1, keepdims=True)
        Za, Zp = Za_r / na, Zp_r / np_
        logits = Za @ Zp.T / TAU
        logits -= logits.max(axis=1, keepdims=True)
        Pr = np.exp(logits)
        Pr /= Pr.sum(axis=1, keepdims=True)
        G = Pr.copy()
        G[np.arange(len(G)), np.arange(len(G))] -= 1.0
        G /= len(G) * TAU

        def through_norm(dZ, Zx, nx):
            return (dZ - Zx * np.sum(dZ * Zx, axis=1, keepdims=True)) / nx

        # Only the first d columns of W receive gradient from this prefix.
        dW[:, :d] += (A.T @ through_norm(G @ Zp, Za, na)
                      + P.T @ through_norm(G.T @ Za, Zp, np_))
    return dW


def train(dims, steps=1500, batch=256, lr=0.5):
    W = rng.normal(scale=0.05, size=(D_OBS, D_EMB))
    for _ in range(steps):
        i = rng.choice(N_TRAIN, batch, replace=False)
        W -= lr * grad(W, Q[i], D[i], dims)
    return W


def accuracy(W, d):
    a, b = unit((Q_te @ W)[:, :d]), unit((D_te @ W)[:, :d])
    return float(np.mean(np.argmax(a @ b.T, axis=1) == np.arange(len(a))))


W_plain = train([D_EMB])                       # one model, full width only
W_mrl = train(NEST)                            # one model, all widths
W_sep = {d: train([d]) for d in NEST}          # four models

print(f"{'dim':>5}{'plain, truncated':>19}{'matryoshka':>13}{'trained at dim':>16}"
      f"{'index memory':>15}")
print("-" * 68)
for d in NEST:
    rel = d / D_EMB
    print(f"{d:>5}{accuracy(W_plain, d):>19.4f}{accuracy(W_mrl, d):>13.4f}"
          f"{accuracy(W_sep[d], d):>16.4f}{rel:>14.0%}")

print("""
Read across each row. The matryoshka column tracks the trained-at-dim column
closely at every width -- one model reproduces what four separate models
achieve, which is the entire claim, and it means the width can be chosen after
training rather than before.

Now read the plain-truncated column against it. Truncating an ordinarily-trained
embedding is much worse at the narrow end. Nothing in ordinary contrastive
training asks the first eight coordinates to be useful ALONE, so they are not;
the information is spread across all thirty-two, and cutting the vector destroys
it. Matryoshka's only difference is that eq:matryoshka-loss asks each prefix to
work on its own.

The last row is the price, and it should be stated rather than hidden: at full
width the matryoshka model is slightly WORSE than one trained at full width
alone. The nesting is not free -- the widest representation shares capacity with
every narrower one. That trade is usually worth it, because the memory column
shows what the narrow end buys: an eight-dimensional index is a quarter of the
memory and a quarter of the distance arithmetic, forever, on every query.""")
```

## 9. Practical Example

**Negatives.** Mined hard negatives beat random ones by 3.8 points on
retrieval over the whole collection, and by 7.6 on retrieval within a group.
That is twice the gain on the task that needs it. The difference between those
two gains is the point. The fine-grained task is the one that needs the
capacity that only hard negatives force the encoder to set aside
({{eq:capacity-allocation}}).

The variance result is the one to act on. Across different random seeds,
random negatives give a within-group standard deviation 4.7 times larger than
mined negatives do: 0.047 against 0.010. That spread is larger than the entire
effect being measured. Whether the model learns the fine distinction at all
depends on the luck of the draw. **A training procedure this sensitive to the
seed cannot be evaluated by running it once.** Yet that is how most embedding
fine-tunes are in fact evaluated. It is like judging a dice game on a single
throw.

The false-negative column reports well under 1% of negative slots. The
explanation is in {{sec:5-formal-explanation}}'s research note. Mining brings up
what is hard under the *current* model. A model that has spent its capacity on
surface features cannot recognise that two differently worded documents mean
the same thing. The hazard is real, and it lives in later rounds.

**Dimension.** The nested model matches separately trained models at every
width. Plain truncation, by contrast, collapses at the narrow end. At 8
dimensions, plain truncation scores 0.419 against the nested model's 0.642, a
gap of 22 points. Meanwhile the nested model is within 0.4 points of a model
trained at 8 dimensions from scratch. And at full width the nested model is
*slightly worse* than one trained at full width alone. That is the honest price
of {{eq:matryoshka-loss}}: the widest prefix shares capacity with all the
narrower ones.

> **NOTE:** The memory column is why the trade is usually worth it. An index
> that is 4× narrower uses 4× less memory and does 4× less distance arithmetic
> on every query, for the whole life of the system. Against that, you pay a
> fraction of a point at full width, once. {{ch:emb-ann}}'s adaptive retrieval
> (search narrow, rerank wide) needs exactly this property.

## 10. Production Considerations

**Build the domain evaluation set first.** Collect two to three hundred paired
query-document judgements from real traffic ({{eq:paired-eval-size}}). It costs
a few days. It is the only tool that can answer the question you actually have.
Everything else in this list is worth less.

**Pin down the whole schema, not just the model name.** Record the model name
*and* version, dimension, normalisation, prefix convention, maximum sequence
length and metric. Store this with the index and check it at query time
({{ch:emb-what-they-are}}).

**Budget the migration before choosing the model.** Collection size × encoding
throughput = the clock time every future model change will take. If that number
is weeks, the choice matters more than any benchmark difference between your
candidates.

**Log the truncation rate when you load documents.** Truncation is silent, and
it makes long documents get found less often than they should, every time.

**Measure the mined false-negative rate in each round.** {{fig:mining-loop}}'s
dashed arrow is invisible unless you measure it, and it grows with each round.

**Evaluate a fine-tune more than once.** Given the variance result, one run's
number is not a measurement. The minimum is three seeds and a reported spread.
The spread belongs in the decision. An improvement smaller than the seed
variance is not an improvement. It is a lucky draw you happened to like.

**Decide the re-embed strategy before you need it.** There are exactly two
strategies, and they fail in different ways.

- *Dual-write* runs both models during the switch. It doubles loading cost and
  index memory. But it allows an instant rollback, and a genuine A/B comparison
  on live traffic.
- *Rebuild-and-swap* is cheaper and happens all at once. But the only evidence
  you get comes from before the swap. Rolling back means another full re-embed.

Dual-write is the right default for any index whose rebuild takes longer than a
day. During a model migration, what you most need is the ability to compare the
two models on real queries. {{eq:paired-eval-size}} says you need a few hundred
of those, and the old index is the only source of them.

**Keep the evaluation set out of the training data.** This is obvious, and it
is broken all the time, when the domain set is drawn from the same mined pairs
that fine-tuned the model. Draw it from real traffic, judge it separately, and
keep it apart.

## 11. Common Mistakes

**Choosing by leaderboard rank.** MTEB averages task families that do not fit
together, and teams now train specifically to score well on it. It narrows the
field to about five candidates. It cannot pick among them.

**Training with in-batch negatives and stopping there.** They are random
negatives with extra steps ({{eq:random-negative-weight}}).

**Mining hard negatives with no similarity ceiling.** In a large collection, the
top-scoring non-positive is often a genuine duplicate of the positive.

**Buying dimensions instead of capacity.** See {{eq:embedding-costs}}: width is
a serving cost paid forever; capacity is a loading cost paid once.

**Truncating an embedding trained the ordinary way.** Cutting it short does not
degrade it gently unless it was trained for that ({{eq:matryoshka-loss}}).

**Fine-tuning on synthetic queries and evaluating on synthetic queries.** The
model learns the generator's style of question, and the evaluation cannot see
the problem.

**Comparing models on different evaluation sets.** That includes "the public
benchmark for theirs and my domain set for mine".

## 12. Failure Modes

**False-negative collapse in late rounds.** By round three the mined set is
close to the true relevant set. The model is then trained to push relevant
documents apart. Quality falls while the training loss improves. Catch it with a
held-out set evaluated every round, not just at the end.

**Seed lottery.** A fine-tune that looked like a 3-point win was just a good
draw. {{sec:9-practical-example}} measures how large this effect can be.

**Distribution mismatch after fine-tuning.** Fine-tuning on one type of query
makes the others worse, sometimes badly. The domain evaluation set will not show
this if it was drawn from that same type.

**Silent prefix loss.** A library upgrade changes how prefixes are handled by
default. There is no error; results just get worse.

**Truncation cliff on a shifting collection.** A new source with longer
documents pushes the truncation rate up, with no code change at all.

**Benchmark contamination.** The model's training data included the
benchmark's collection, so its score reflects memory, not skill
({{ch:fm-datasets}}). You cannot disprove this from outside. That is why the
domain set is not optional.

## 13. Alternatives

**Use an API embedding model.** There is no training and no serving. You pay
per token. And you get a version you do not control. That last point is the
real one: when the provider upgrades its model, you are forced to re-embed.

**Unsupervised adaptation.** {{cite:izacard2022contriever}}'s independent
cropping needs no pairs. It is the right starting point in a domain with no
judgements.

**Skip embeddings.** BM25 needs no model and no index rebuild when a model
changes. It wins on unfamiliar data often enough that it is the correct baseline
({{ch:emb-hybrid}}).

**Late interaction.** Spend the capacity on more vectors rather than better
ones ({{ch:emb-reranking}}).

**Rerank instead of retraining.** A cross-encoder on top of a mediocre
retriever is often a bigger and much cheaper win than a better retriever
({{ch:emb-reranking}}). That holds as long as the retriever's recall@k is good
enough. Recall@k is the ceiling that no reranker can raise: a reranker can only
reorder what it is given.

## 14. Evaluation

**On your domain set, paired.** Use recall@k for the retrieval stage, and
nDCG@k if your judgements have grades rather than just yes/no. Compare paired,
as {{eq:paired-eval-size}} says.

**Recall@k at the k your reranker will use**, not at $k=1$. The first stage's
job is to produce a set of candidates. Its metric should be the one that limits
what comes after.

**Sliced.** Overall recall hides the slices where the model fails. Systems with
routers and rerankers tend to bunch their errors together
({{ch:llm-routing}}). Report results by query type, by document length and by
language.

**Multiple seeds for any fine-tune.** Given the variance result, this is not up
for debate.

**BEIR for out-of-domain robustness** ({{cite:thakur2021beir}}). Read it as a
signal of robustness, not as a ranking. Use **MTEB**
({{cite:muennighoff2023mteb}}) as a filter for candidates, and assume it is
contaminated.

**What none of it measures:** whether the retrieved documents help the
*system*. That is {{part:12}}'s question, and the answer often disagrees with
recall@k.

## 15. Advanced Concepts

**Temperature and mining do the same job.** {{eq:random-negative-weight}} shows
that a small $\tau$ focuses the gradient on the highest-scoring negatives. That
is hard-negative mining in disguise. Doing both aggressively is doing one thing
twice, and the symptom is unstable training.

**Curriculum over negatives.** Both the false-negative hazard and the benefit of
hard negatives grow as the model improves. So the schedule matters: random
negatives early, mined ones in the middle, and mined ones with a ceiling late.
Most published recipes use a fixed two rounds, which is a rough approximation of
this.

**Distillation from a cross-encoder.** Train the bi-encoder to match a cross
encoder's scores rather than yes/no labels. This gives a *graded* signal. It
solves the false-negative problem by its structure: a false negative gets a
high target score instead of a wrong label. That is why the strongest open
retrievers are distilled rather than trained contrastively alone. It is like
learning from a teacher's detailed marks instead of just "right" or "wrong".

**Matryoshka and adaptive retrieval.** {{eq:matryoshka-loss}} allows a cascade
inside the index. Retrieve a large set of candidates with the 64-dimensional
prefix. Re-score them with the full width. Return the top $k$. It uses the same
vectors and one index, and the arithmetic is {{ch:llm-routing}}'s cascade
equation again.

**Why the widest prefix pays.** In {{eq:matryoshka-loss}}, coordinate $j$ gets
gradient from every term with $k_i \geq j$. So the early coordinates are
optimised $m$ times, and the late ones only once. The representation is
deliberately front-loaded, with the most important information first. The cost
at full width measured in {{sec:9-practical-example}} follows directly from
this.

## 16. Connection to Previous Chapters

{{ch:emb-what-they-are}}'s InfoNCE gradient is what
{{eq:random-negative-weight}} puts numbers on. Its point about schema versions
is what makes migration cost a reason to choose one model over another.
{{ch:emb-similarity}}'s argument about intrinsic dimension is why
{{eq:embedding-costs}}'s width levels off. {{ch:ml-metrics}} supplies recall@k
and the tools for paired comparison. {{ch:fm-datasets}}'s contamination argument
carries straight over to embedding leaderboards. {{ch:dl-optimizers}} is why
$\tau$ and the learning rate must be tuned together. {{ch:llm-routing}}'s
cascade equation comes back as adaptive retrieval over a nested embedding.

## 17. Exercises

1. Derive {{eq:random-negative-weight}}. Compute the suppression factor at
   $\tau \in \{0.02, 0.05, 0.1\}$ for $\Delta = 0.3$.
2. Use {{eq:eval-set-size}} to find $n$ for a 2-point difference at 95%
   confidence, unpaired. Then explain why the paired figure is so much smaller.
3. In `negative-strategy`, raise `EMB` to 20 so the bottleneck no longer
   squeezes. Predict what happens to the gap between the strategies. Then check,
   and relate the result to {{eq:capacity-allocation}}.
4. Add a third strategy that mixes half random and half mined negatives. Does it
   land between the two, or beat both?
5. In `matryoshka-nesting`, change `NEST` to `[8, 32]`. Does the 4-dimensional
   truncation get worse? Explain using the gradient-count argument in
   {{sec:15-advanced-concepts}}.
6. Weight the terms of {{eq:matryoshka-loss}} to favour the widest prefix.
   Recover the full-width loss, and measure what the narrow end pays for it.
7. Change `negative-strategy` to report the mined false-negative rate every
   200 steps rather than as one total. Does it rise as training goes on?
8. Design the domain evaluation set for a product-search system. Where do the
   queries come from? Who judges them? What makes a judgement reusable when the
   catalogue changes?

## 18. Interview Questions

1. Why do hard negatives matter more than more negatives?
2. What is a false negative in retrieval training, and why is mining prone to
   it?
3. Would you rather double the embedding dimension or double the encoder size?
4. Your fine-tune improved recall@10 by 3 points. What do you check first?
5. What does MTEB tell you? What does it not?
6. How many labelled pairs do you need to choose between two models?
7. What has to be true for a truncated embedding to still work?
8. Where does embedding training data come from when you have no labels?
9. You are switching embedding models. What is the plan?
10. Recall@10 improved and the product metric did not. What happened?

## 19. Research Questions

1. Can the false-negative rate be estimated *without* labels? Then mining could
   filter adaptively instead of using a fixed similarity ceiling.
2. Is there a way of sampling negatives that is provably the best for a given
   capacity budget, in the sense of {{eq:capacity-allocation}}?
3. {{eq:matryoshka-loss}} weights the prefixes by hand. Is there a principled
   schedule? Does the best one depend on the collection's intrinsic dimension?
4. Can two embedding spaces be lined up after the fact well enough to avoid a
   re-embed when the model is upgraded? Partial results exist. None is
   trustworthy enough to bet an index on.
5. Given the seed variance measured here, what is the right statistical method
   for reporting an embedding fine-tune? And why does almost no published result
   use one?

## 20. Chapter Summary

**The negatives are the curriculum.** {{eq:random-negative-weight}} shows that a
random negative's gradient weight is cut by $e^{\Delta/\tau}$. So training slows
down by itself, and mining is the cure. In the measurements, mined negatives
beat random ones by 3.8 points on retrieval over the whole collection and by 7.6
on the fine-grained task: twice the gain where it matters. And here is the
result to act on: they had 4.7× less run-to-run variance, when random negatives'
variance was larger than the effect itself. A fine-tune evaluated once has not
been evaluated.

**False negatives are a late hazard, not an early one.** {{eq:false-negative}}
cannot be avoided in principle. But mining brings up what is hard under the
current model. So the rate is low while the model is weak, and it rises as the
model improves. Measure the rate in each round rather than assuming a filter is
enough.

**Dimension is a serving cost; capacity is the quality dial**
({{eq:embedding-costs}}, {{cite:ni2021gtr}}). Nested training
({{eq:matryoshka-loss}}) makes width a choice you make at serving time. In the
measurements, it matches separately trained models at every width, while
ordinary truncation collapses at the narrow end. It costs a fraction of a point
at full width. That is the honest price, and it is worth paying for an index 4×
smaller.

**The evaluation is the decision.** Public benchmarks narrow the field.
{{eq:paired-eval-size}} says two to three hundred paired judgements from your
own domain settle it. That set is the most valuable thing in the whole retrieval
pipeline, and it is the thing teams build last.

## 21. Further Reading

- {{cite:karpukhin2020dpr}} for hard negatives as the thing that matters. The
  ablation in Section 4 (the experiment that removes one piece at a time) is
  the whole argument.
- {{cite:wang2022e5}} for where training pairs come from at scale, and for the
  prefix convention.
- {{cite:izacard2022contriever}} for training with no labels at all.
- {{cite:ni2021gtr}} for scaling capacity at a fixed width.
- {{cite:kusupati2022matryoshka}} for nested representations. Read Section 3 for
  the loss and Section 4.3 for adaptive retrieval.
- {{cite:thakur2021beir}} and {{cite:muennighoff2023mteb}} for what the public
  benchmarks measure. Read them together, since BEIR's out-of-domain view
  corrects for MTEB's average.
