---
id: ds-recsys
number: 30
part: III
tier: focused
status: reviewed
requires: [ds-timeseries, math-eigen]
provides: [collaborative-filtering, matrix-factorisation, cold-start,
           implicit-feedback, feedback-loop]
citations: [koren2009]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Explain what the recommendation problem is. Say why it is not ordinary
   supervised learning (learning from examples that come with the right answer).
2. Tell content-based methods apart from collaborative methods. Name the way
   each one fails.
3. Implement matrix factorisation, and connect it to the SVD.
4. Explain why you cannot apply the SVD directly to a ratings matrix that is
   mostly empty.
5. Handle implicit feedback (clicks and plays instead of star ratings). Explain
   why a missing click does not tell you much.
6. Deal with the cold-start problem: what to do when you have no data yet.
7. Explain feedback loops. Say why testing on old data (offline evaluation)
   keeps pointing you the wrong way.
8. Pick ranking metrics that fit a recommendation task.

## 2. Why This Matters

Recommendation is where several threads of this book meet. It is the last
chapter of Part III for a reason. It breaks the assumptions of every chapter
before it, and the way it breaks them teaches you a lot.

**It is not standard supervised learning.** In supervised learning you learn a
fixed mapping from inputs to outputs. Here there is no such mapping. Instead
you have a *sparse* matrix of interactions: a table where 99%+ of the entries —
more than 99 in every 100 — are missing. And the gaps are not random. You only see a user's
reaction to the things that were shown to that user.

In plain words: the blanks in the table are not a fair sample. They follow
whatever the system chose to put on screen.

**It is where representation learning starts.** *Representation learning*
means letting the model invent its own useful description of the data, instead
of a human designing one. {{cite:koren2009}} showed a simple idea that works
very well. You describe each user and each item as a short list of numbers (a
vector). Users and items share the same small space. To predict how a user
will react to an item, you take the inner product (the dot product) of their
two vectors. This beat hand-built measures of similarity.

That "vector plus inner product" recipe is the direct ancestor of the
*two-tower retrieval* models of {{part:11}}. In a sense it is also the
ancestor of how attention computes its scores ({{ch:tf-scaled-dot-product}}).

**It has a feedback loop.** The model decides what users see. What users see
decides the next batch of training data. So the system learns from its own past
behaviour, not from what people really prefer. This means *offline
evaluation* — testing a model on logged, historical data — is biased. The bias
always flatters the *incumbent* model, the one that is already running and that
produced the logs.

That last point reaches far beyond recommenders. Any deployed model whose
outputs shape its future data has this problem. By {{part:17}}, that includes
most agentic systems (AI systems that take actions in the world).

## 3. Prerequisites

You need {{ch:math-eigen}} for the SVD and low-rank approximation. This chapter
is mostly an application of that one. You need {{ch:ds-timeseries}} for the
theme of data that breaks the i.i.d. assumption (the assumption that every data
point is independent and drawn from the same distribution). You need
{{ch:ds-collection}} for *selection bias* — when the data you collect is not a
fair sample. A feedback loop produces exactly that.

## 4. Intuitive Explanation

### 4.1 The problem shape

You have a matrix with one row per user and one column per item. Most of it is
empty:

```text
              item1  item2  item3  item4  item5
    user1       5      ?      3      ?      ?
    user2       ?      4      ?      ?      2
    user3       4      ?      ?      5      ?
    user4       ?      ?      2      ?      ?
```

Each number is a rating a user gave an item. Each `?` is a blank. The task is
to fill in the blanks. Or, more usefully, to rank the blanks for each user, so
you know which unseen items to show them first.

How empty the matrix is — its *density* — is the striking part. A large
platform might have $10^{8}$ users (100 million) and $10^{6}$ items (one
million). That makes $10^{14}$ cells. Of those, perhaps $10^{10}$ cells are
observed. That is 0.01% of the table.

In plain words: for every 10,000 cells, you know about one. Almost everything
is missing.

### 4.2 Two families

There are two main ways to make recommendations.

**Content-based** methods use item attributes — facts about the item itself,
such as its genre. If you liked action films, here are other action films. This
handles new items well. It needs no other users at all. But it is limited to
what the attributes capture. It will never discover that people who like one
particular obscure film also like a documentary from a different genre.

**{{term:collaborative-filtering}}** uses only the patterns of who interacted
with what. The idea: people who agreed with you before will agree with you
again. It needs no item attributes at all. It finds relationships that no
attribute describes. But it fails completely for new users and new items,
because they have no interactions yet.

The interesting finding from {{cite:koren2009}} is that collaborative filtering
works *better*, even though it knows nothing about the items. The reason is
that the interaction matrix holds millions of human judgements about what is
similar to what. No set of attributes you could realistically write down would
capture all of those.

In plain words: a crowd's choices know more about "what goes with what" than
any label list a person could build.

### 4.3 Latent factors

The core idea is this. You explain a large, mostly empty matrix with a small
number of hidden dimensions. These hidden dimensions are called *latent
factors* ("latent" means hidden, not directly observed).

Suppose a handful of unseen factors drive the ratings. For a film these might
be: how much it leans toward action, how recent it is, how demanding it is to
watch. Each item has a position on each factor. Each user has a preference
weight on each factor. The predicted rating is the inner product of the two —
multiply the matching numbers and add them up:

$$
\hat{r}_{ui} = \vec{p}_u \cdot \vec{q}_i
$$ (eq:mf-basic)

Here the hat on r means "predicted rating", u is the user and i is the item.
The user's vector holds their tastes. The item's vector holds its traits.

Two vectors of length $k \approx 50$ replace a whole row and a whole column.
Take $10^{6}$ users and $10^{5}$ items. Storing a vector for each needs
$5.5 \times 10^{7}$ parameters, about 55 million numbers. The full table would
have $10^{11}$ cells, 100 billion. So the vectors are roughly 1,800 times
smaller.

Even more important, this approach *generalises* — it makes good guesses about
cells it has never seen. That works because a user's vector is estimated from
all of their ratings together, not one at a time.

Nobody labels the factors. They come out of the fitting process on their own.
They are usually only loosely interpretable: you may spot "this one is roughly
about action", but often you cannot name them. This is the first time in this
book that *learned* representations replace ones that a human engineered.

### 4.4 Why you cannot just use the SVD

{{ch:math-eigen}} showed that the truncated SVD (keeping only the top few
singular values) gives the best possible low-rank approximation of a matrix.
That is proved, not just observed. So it is natural to reach for it here. It
does not work.

The SVD is defined for a **complete** matrix, one with every cell filled. A
ratings matrix is 99% missing. There are two obvious repairs, and both fail:

- **Fill missing cells with zero.** That claims every unseen item was rated
  zero. This is a strong claim, and it is false. The factorisation then spends
  its effort reproducing those fake zeros.
- **Fill with the mean** (the average rating). This is better. But it still
  pulls every prediction toward the average. It also destroys the sparsity —
  the emptiness — that made the computation cheap enough to run.

The correct approach is to fit only the observed entries. You minimise the
reconstruction error (how far your predictions are from the real ratings) over
the cells you actually have, and you ignore the rest. That is no longer an
eigenvalue problem with a ready-made formula for the answer. It becomes an
optimisation problem. You solve it step by step, with gradient descent or with
alternating least squares ({{ch:math-optimization}}).

## 5. Formal Explanation

### 5.1 Matrix factorisation with biases

The model that {{cite:koren2009}} describes adds *bias terms*. These matter more
than they look:

$$
\hat{r}_{ui} = \mu + b_u + b_i + \vec{p}_u \cdot \vec{q}_i
$$ (eq:mf-with-bias)

with $\mu$ the global mean (the average of all ratings), $b_u$ a per-user bias
(some users rate everything highly), and $b_i$ a per-item bias (some items are
simply better).

The biases soak up the large, boring part of the variation. "This user is
generous" and "this film is great" are true, but they are not about the match
between a user and an item. Once the biases handle that, the factors are free to
model the real interaction: *how much this user likes this kind of item*.

A bias-only model (no factors at all) is a strong *baseline*, a simple
reference to beat. It often captures most of the accuracy you can get.

In plain words: before you work out personal taste, first account for "some
people are easy markers" and "some films are just good". That alone gets you a
long way.

Here is the objective — the quantity you minimise — fitted over observed
entries only:

$$
\min_{p, q, b} \sum_{(u,i) \in \mathcal{K}}
  \big(r_{ui} - \hat{r}_{ui}\big)^{2}
  + \lambda\big(\|\vec{p}_u\|^{2} + \|\vec{q}_i\|^{2} + b_u^{2} + b_i^{2}\big)
$$ (eq:mf-objective)

where $\mathcal{K}$ is the set of observed (user, item) pairs. The first part
adds up the squared errors. The second part, with lambda in front, is
*regularisation*: a penalty for large numbers in the vectors and biases.

The regularisation is essential. Without it, a user with three ratings would
get a factor vector fitted exactly to those three points. It would match them
perfectly and predict everything else badly. The penalty keeps such vectors
small and modest until there is enough data to justify them.

### 5.2 Implicit feedback

Explicit ratings, like five stars, are rare. Most systems instead see clicks,
plays and purchases. This is called {{term:implicit-feedback}}: you infer what
people like from what they do, not from what they tell you.

Two properties change everything.

**There are no negatives.** A user not clicking an item may mean they dislike
it. Or it may mean they never saw it. A missing click mixes up preference with
*exposure* (whether the item was shown at all).

**Values are confidence, not preference.** Playing a song fifty times is
stronger evidence than playing it once. But it does not mean the song is
"fifty times better".

The standard treatment splits each value into two parts. One is a binary
preference: 1 if the user interacted at all, 0 otherwise. The other is a
confidence weight that grows with the count (alpha controls how fast):

$$
p_{ui} = \begin{cases} 1 & r_{ui} > 0 \\ 0 & \text{otherwise}\end{cases},
\qquad
c_{ui} = 1 + \alpha r_{ui}
$$ (eq:implicit-confidence)

Then you minimise a *confidence-weighted* error over **all** pairs, including
the unobserved ones. The unobserved pairs are treated as weak negatives, with
confidence 1:

$$
\min \sum_{u, i} c_{ui}\big(p_{ui} - \vec{p}_u\cdot\vec{q}_i\big)^{2}
  + \lambda(\cdots)
$$ (eq:implicit-objective)

In plain words: "never clicked" counts as a mild "probably not", and "played
fifty times" counts as a loud "yes".

Summing over every pair, rather than only the observed ones, is what makes this
different. With millions of users and items, that sum is enormous. It is only
feasible because of an algebraic trick. The trick exploits the structure of the
all-pairs term, so you never have to loop over every cell.

### 5.3 Cold start

{{term:cold-start}} means having no interaction data yet. There are three cases,
each with its own answer:

{#tbl:cold-start caption="Cold-start cases and the standard responses. Every production recommender needs an explicit answer for each."}

| Case | Response |
|---|---|
| New user | popularity, onboarding questions, contextual signals, demographics |
| New item | content-based on attributes; deliberate exploration |
| New system | content-based or rules until interactions accumulate |

The general answer is a **hybrid**. Use content-based methods when there is no
interaction data. Use collaborative methods once there is. Blend the two in
between.

A purely collaborative system has nothing to say about a new item. And new
items are not a temporary phase that passes. They arrive every day, forever. So
cold start is a permanent condition.

### 5.4 Feedback loops

This is the structural problem — built into how the system works — and it is
more serious than the others.

```mermaid {#fig:feedback-loop caption="The recommender feedback loop. The model determines exposure, exposure determines the interactions logged, and those interactions train the next model. The data is not a sample of preferences; it is a sample of what the previous model chose to show."}
graph LR
  M[model] --> R[recommendations]
  R --> E[what users are exposed to]
  E --> I[observed interactions]
  I --> M
  style E fill:#fde68a,stroke:#ca8a04
```

Three consequences follow.

**Popularity amplification.** Popular items get recommended. So they get seen.
So people interact with them. So they become more popular. The rich get richer,
for reasons that have nothing to do with quality.

**Offline evaluation is biased.** The logged interactions only cover items the
old model showed. Suppose a new model recommends something the old one never
showed. It gets no credit, because there is no logged interaction to check it
against. So offline metrics keep favouring models that resemble the incumbent.

**The data is not a preference sample.** It is a sample of *what was shown*,
then filtered by what users chose. That is selection bias
({{ch:ds-collection}}). The difference is that your own system did the
selecting.

In plain words: it is like judging which dishes a restaurant's customers love,
when they could only order from the specials board you wrote yourself.

> IMPORTANT: In practice, offline metrics and online results often disagree.
> When they do, the online result is right. You must evaluate recommenders with
> an A/B test ({{ch:ds-experiments}}): show real users the two versions and
> compare. Offline evaluation is useful for throwing out clearly bad candidates.
> It is not good for choosing between good ones. One partial fix is to log the
> *propensity* — the probability the old model had of showing each item. With
> it, you can build importance-weighted offline estimates. These give extra
> weight to the rare cases the old model seldom showed, which partly corrects
> the bias.

### 5.5 Ranking metrics

Recommendation is a ranking task, not a rating-prediction task. So RMSE (root
mean squared error, the typical size of a prediction error) on held-out ratings
is the wrong measure. What matters is the quality of the top few items in the
list, because those are the ones users see.

{#tbl:ranking-metrics caption="Ranking metrics for recommendation. Position-aware metrics matter because users see only the top of the list."}

| Metric | Measures |
|---|---|
| Precision@k | fraction of the top $k$ that are relevant |
| Recall@k | fraction of relevant items appearing in the top $k$ |
| MAP@k | precision averaged over relevant positions |
| NDCG@k | gain discounted by position; rewards ranking relevant items higher |
| MRR | reciprocal rank of the first relevant item |
| Coverage | fraction of the catalogue ever recommended |
| Diversity | dissimilarity within a recommendation list |

The "@k" means "looking only at the top k items of the list". *Relevant* means
an item the user actually wants.

The last two rows, coverage and diversity, are not accuracy metrics. Yet they
are often the ones that matter most. A recommender that only chases accuracy
ends up recommending the same popular items to everyone. That is accurate and
useless. And no accuracy metric will ever detect the failure.

In plain words: a shop assistant who tells every customer to buy the
bestseller is often "right", and almost never helpful.

## 6. Mathematical Foundation

### 6.1 Why fitting only observed entries changes the problem

The SVD solves this problem:

$$
\min_{\rank(\mat{B}) \le k} \|\mat{A} - \mat{B}\|_{F}^{2}
$$

That is: find the matrix B of rank at most k that is closest to A, measured
over *all* entries. {{ch:math-eigen}} gave the exact, closed-form answer to this
through the Eckart-Young theorem.

Matrix factorisation solves the *masked* version, where only the observed cells
count:

$$
\min_{\mat{P}, \mat{Q}} \sum_{(u,i) \in \mathcal{K}}
  \big(A_{ui} - \vec{p}_u\cdot\vec{q}_i\big)^{2}
$$ (eq:masked-objective)

The mask destroys the structure the SVD relies on. The problem is
**non-convex** in $(\mat{P}, \mat{Q})$ jointly, because the prediction is a
product of two unknowns. A *convex* problem has one valley, so any downhill path
reaches the bottom. A non-convex one can have many valleys. So there is no
closed-form answer, and no guarantee that you find the best possible solution
(the global optimum).

It is, however, convex in each factor *if you hold the other one fixed*. That
is what makes *alternating least squares* (ALS) work. Fix $\mat{Q}$ and solve
for $\mat{P}$ exactly. Then swap: fix P and solve for Q. Repeat. Each step is
a ridge regression (least squares with a penalty on large weights). Each step
strictly lowers the objective.

In plain words: two unknowns multiplied together make a hard problem. But if
you freeze one, the other is easy. So you take turns.

### 6.2 The gradient updates

You can also use stochastic gradient descent (SGD): go through the ratings one
at a time and nudge the vectors to reduce the error. For SGD on
{{eq:mf-objective}}, write the error as $e_{ui} = r_{ui} - \hat{r}_{ui}$, the
real rating minus the predicted one. The updates are:

$$
\vec{p}_u \leftarrow \vec{p}_u + \eta\big(e_{ui}\,\vec{q}_i - \lambda\vec{p}_u\big)
$$ (eq:mf-update-p)

$$
\vec{q}_i \leftarrow \vec{q}_i + \eta\big(e_{ui}\,\vec{p}_u - \lambda\vec{q}_i\big)
$$ (eq:mf-update-q)

Here eta is the *learning rate*, the size of each step. You update the biases
in the same way.

Each factor vector moves toward the other one, scaled by the error. If the
prediction was too low, the user's vector moves a little toward the item's
vector, and the item's toward the user's. The two updates mirror each other,
just as the inner product treats both vectors the same way.

The regularisation term (lambda times the vector) shrinks both vectors toward
zero. This is the Gaussian prior from {{ch:math-optimization}}, applied to each
user and each item. A *prior* is a belief you hold before seeing data; here the
belief is "vectors are probably small". It is what stops a user with three
ratings from getting a confident factor vector.

### 6.3 Why popularity amplification is self-reinforcing

Let $s_i(t)$ be item $i$'s share of all exposures at time $t$. Suppose the
probability that someone interacts with it, once shown, is $q_i$. Think of
this probability as the item's true quality. Interactions then pile up in proportion to
$s_i q_i$. Now suppose the next round's exposure share is proportional to the
interactions collected so far:

$$
s_i(t+1) \propto s_i(t)\,q_i
$$ (eq:popularity-dynamics)

This is *multiplicative* growth, like compound interest. Repeat it many times
and you get $s_i(t) \propto s_i(0)\,q_i^{t}$. So the share of the item with the
largest $q_i$ heads toward 1 (the whole audience), and it does so
exponentially fast.

Also, the starting point $s_i(0)$ matters forever. An item that was never shown
early never collects the interactions that would get it shown later.

In plain words: it is like two equally good bands. One gets a radio slot in
its first week. The other never does. Years later, one is famous and the other
is unknown, and quality had little to do with it.

So **an item's long-run exposure depends on its first exposure, not only on its
quality**. The standard fix is deliberate *exploration*: showing items the
model does not favour, at some cost in short-term accuracy. This is the same
explore-exploit trade-off you will meet again in {{ch:ag-planning}}: try new
things to learn about them, or stick with what already works.

### 6.4 NDCG

*Discounted cumulative gain* at $k$ (DCG) adds up the value of the top k items,
with lower positions counting for less:

$$
\text{DCG@}k = \sum_{i=1}^{k}\frac{2^{\text{rel}_i} - 1}{\log_2(i+1)}
$$ (eq:dcg)

Here rel is the relevance score of the item at position i. You then normalise
it by the score of the ideal ordering, the best possible ranking of the same
items:

$$
\text{NDCG@}k = \frac{\text{DCG@}k}{\text{IDCG@}k}
$$ (eq:ndcg)

This makes NDCG a number between 0 and 1, where 1 means a perfect ordering.

Two design choices are worth noting.

The **exponential gain** $2^{\text{rel}}-1$ makes a highly relevant item worth
far more than a slightly relevant one. Relevance 3 gives a gain of 7, while
relevance 1 gives a gain of only 1.

The **logarithmic discount** means position 1 is worth about 1.6 times
position 3. That reflects the fact that users pay attention to the top of a
list. But it is a reasonable model of attention, not a law that was derived. Someone
chose it because it seemed sensible.

## 7. Implementation

The program below builds a fake ratings matrix with known hidden structure. It
then compares simple baselines, matrix factorisation at different sizes, and
the "fill the gaps and take the SVD" approach.

```python {tier=A name=matrix-factorisation}
"""Matrix factorisation from scratch, and why the SVD cannot be used directly.
"""
import numpy as np

rng = np.random.default_rng(0)

# --- a synthetic ratings matrix with known latent structure -----------------
n_users, n_items, k_true = 800, 400, 6
P_true = rng.normal(0, 0.7, (n_users, k_true))
Q_true = rng.normal(0, 0.7, (n_items, k_true))
bu_true = rng.normal(0, 0.4, n_users)
bi_true = rng.normal(0, 0.5, n_items)
MU = 3.6
full = MU + bu_true[:, None] + bi_true[None, :] + P_true @ Q_true.T
full = np.clip(full + rng.normal(0, 0.25, full.shape), 1, 5)

# Observe only ~4% of cells, as a real system would.
density = 0.04
mask = rng.random(full.shape) < density
rows, cols = np.where(mask)
ratings = full[rows, cols]
print(f"matrix {n_users}x{n_items} = {full.size:,} cells")
print(f"observed: {mask.sum():,} ({mask.mean():.1%})")

# hold out 20% of the OBSERVED entries
perm = rng.permutation(len(ratings))
cut = int(0.8 * len(ratings))
tr, te = perm[:cut], perm[cut:]


def rmse(a, b):
    return float(np.sqrt(np.mean((a - b) ** 2)))


# --- baselines ---------------------------------------------------------------
print("\n" + "=" * 72)
print("baselines first")
print("=" * 72)
mu = ratings[tr].mean()
print(f"global mean only          RMSE {rmse(mu, ratings[te]):.4f}")

# bias-only model, fitted by alternating averages
bu = np.zeros(n_users)
bi = np.zeros(n_items)
for _ in range(15):
    resid = ratings[tr] - mu - bi[cols[tr]]
    for u in range(n_users):
        m = rows[tr] == u
        bu[u] = resid[m].sum() / (m.sum() + 8) if m.any() else 0.0
    resid = ratings[tr] - mu - bu[rows[tr]]
    for i in range(n_items):
        m = cols[tr] == i
        bi[i] = resid[m].sum() / (m.sum() + 8) if m.any() else 0.0
bias_pred = np.clip(mu + bu[rows[te]] + bi[cols[te]], 1, 5)
print(f"biases only (eq. 30.2)    RMSE {rmse(bias_pred, ratings[te]):.4f}")

# --- eq. 30.5/30.6: matrix factorisation by SGD -----------------------------
print("\n" + "=" * 72)
print("matrix factorisation (eqs. 30.5-30.6)")
print("=" * 72)


def fit_mf(k=10, epochs=40, lr=0.012, lam=0.06):
    P = rng.normal(0, 0.05, (n_users, k))
    Q = rng.normal(0, 0.05, (n_items, k))
    bu_ = np.zeros(n_users)
    bi_ = np.zeros(n_items)
    order = tr.copy()
    for ep in range(epochs):
        rng.shuffle(order)
        for idx in order:
            u, i, r = rows[idx], cols[idx], ratings[idx]
            pred = mu + bu_[u] + bi_[i] + P[u] @ Q[i]
            e = r - pred
            bu_[u] += lr * (e - lam * bu_[u])
            bi_[i] += lr * (e - lam * bi_[i])
            pu = P[u].copy()
            P[u] += lr * (e * Q[i] - lam * P[u])
            Q[i] += lr * (e * pu - lam * Q[i])
    return P, Q, bu_, bi_


print(f"{'k':>4} {'train RMSE':>12} {'test RMSE':>11}")
for k in (2, 6, 12, 30):
    P, Q, bu_, bi_ = fit_mf(k=k)
    def predict(idx):
        return np.clip(mu + bu_[rows[idx]] + bi_[cols[idx]]
                       + np.sum(P[rows[idx]] * Q[cols[idx]], axis=1), 1, 5)
    print(f"{k:>4} {rmse(predict(tr), ratings[tr]):>12.4f} "
          f"{rmse(predict(te), ratings[te]):>11.4f}")
print(f"\ntrue latent dimension is {k_true}. Beyond it, train error keeps")
print("falling and test error does not — the regularisation of eq. 30.3 is")
print("what stops it diverging entirely.")

# --- section 4.4: why the SVD cannot be used directly -----------------------
print("\n" + "=" * 72)
print("why not just take the SVD? (section 4.4)")
print("=" * 72)

k = 6
filled_zero = np.zeros_like(full)
filled_zero[rows[tr], cols[tr]] = ratings[tr]
filled_mean = np.full_like(full, mu)
filled_mean[rows[tr], cols[tr]] = ratings[tr]

for label, M in (("fill missing with 0", filled_zero),
                 ("fill missing with the mean", filled_mean)):
    U, s, Vt = np.linalg.svd(M, full_matrices=False)
    approx = (U[:, :k] * s[:k]) @ Vt[:k]
    pred = np.clip(approx[rows[te], cols[te]], 1, 5)
    print(f"  {label:<28} test RMSE {rmse(pred, ratings[te]):.4f}")

P, Q, bu_, bi_ = fit_mf(k=6)
mf_pred = np.clip(mu + bu_[rows[te]] + bi_[cols[te]]
                  + np.sum(P[rows[te]] * Q[cols[te]], axis=1), 1, 5)
print(f"  {'MF on observed entries only':<28} test RMSE "
      f"{rmse(mf_pred, ratings[te]):.4f}")
print("\nFilling makes the SVD applicable and wrong: it spends its capacity")
print("reproducing invented values. Fitting the observed cells only is a")
print("different, non-convex problem (eq. 30.7) with no closed form.")
```

## 8. Practical Example

This example covers two things that make offline recommender numbers hard to
trust: how you score a ranking, and the feedback loop.

The program first compares ranking metrics on small lists. Then it simulates
the popularity feedback loop with different amounts of exploration. Finally it
shows how offline evaluation on logs favours the model that produced the logs.

```python {tier=A name=ranking-and-feedback}
"""Ranking metrics, and a simulation of the popularity feedback loop.
"""
import numpy as np

rng = np.random.default_rng(3)

# --- ranking metrics ---------------------------------------------------------
def dcg_at_k(rels, k):
    rels = np.asarray(rels)[:k]
    return float(np.sum((2 ** rels - 1) / np.log2(np.arange(2, len(rels) + 2))))


def ndcg_at_k(rels, k):
    ideal = dcg_at_k(sorted(rels, reverse=True), k)
    return dcg_at_k(rels, k) / ideal if ideal > 0 else 0.0


def precision_at_k(rels, k):
    return float(np.mean(np.asarray(rels)[:k] > 0))


print("=" * 72)
print("ranking metrics: position matters (eqs. 30.10-30.11)")
print("=" * 72)
lists = {
    "relevant first":  [3, 2, 1, 0, 0],
    "relevant last":   [0, 0, 1, 2, 3],
    "one great at #1": [3, 0, 0, 0, 0],
    "three mediocre":  [1, 1, 1, 0, 0],
}
print(f"{'ranking':<20} {'P@5':>7} {'DCG@5':>9} {'NDCG@5':>9}")
for label, rels in lists.items():
    print(f"{label:<20} {precision_at_k(rels,5):>7.2f} "
          f"{dcg_at_k(rels,5):>9.3f} {ndcg_at_k(rels,5):>9.3f}")
print("\nThe first two lists contain identical items and have identical")
print("precision. NDCG separates them, because users read from the top.")

# --- eq. 30.9: the popularity feedback loop ---------------------------------
print("\n" + "=" * 72)
print("the feedback loop: exposure determines the next training set")
print("=" * 72)

n_items = 200
true_quality = rng.beta(2, 5, n_items)          # intrinsic click propensity
true_quality /= true_quality.sum()


def simulate(rounds=40, users_per_round=2000, explore=0.0, seed=1):
    r = np.random.default_rng(seed)
    interactions = np.ones(n_items)             # weak uniform prior
    exposure_history = []
    for _ in range(rounds):
        popularity = interactions / interactions.sum()
        # epsilon-greedy: mostly recommend by popularity, sometimes explore
        probs = (1 - explore) * popularity + explore / n_items
        shown = r.choice(n_items, size=users_per_round, p=probs)
        clicked = r.random(users_per_round) < true_quality[shown] * 8
        np.add.at(interactions, shown[clicked], 1)
        exposure_history.append(np.bincount(shown, minlength=n_items))
    return interactions, np.array(exposure_history)


print(f"{'exploration':>12} {'top-10 exposure share':>23} "
      f"{'items never shown':>19} {'quality-exposure corr':>23}")
for explore in (0.0, 0.05, 0.20):
    inter, hist = simulate(explore=explore)
    final = hist[-1] / hist[-1].sum()
    top10 = np.sort(final)[-10:].sum()
    never = int((hist.sum(axis=0) == 0).sum())
    corr = np.corrcoef(true_quality, final)[0, 1]
    print(f"{explore:>12.0%} {top10:>23.1%} {never:>19} {corr:>23.3f}")

print("\nWith no exploration, ten items out of 200 take most of the exposure")
print("and many are never shown at all — so their quality is never learned.")
print("Exploration costs short-term clicks and buys a catalogue the system")
print("actually knows something about (eq. 30.9).")

# --- offline evaluation is biased toward the incumbent ----------------------
print("\n" + "=" * 72)
print("why offline evaluation flatters the model that generated the logs")
print("=" * 72)

# The logging policy favours the first 50 items; the "new" model favours others.
logging_pref = np.zeros(n_items)
logging_pref[:50] = 1.0
logging_probs = (logging_pref + 0.05) / (logging_pref + 0.05).sum()

n_log = 40_000
shown = rng.choice(n_items, size=n_log, p=logging_probs)
clicked = rng.random(n_log) < true_quality[shown] * 8
logged = {"item": shown, "click": clicked}

# Two candidate models: one mimics the logging policy, one ranks by true quality.
incumbent_scores = logging_probs
challenger_scores = true_quality

def offline_ctr(scores, top_n=40):
    """Estimate CTR from logs by restricting to this model's top items —
    the standard naive offline evaluation."""
    top = set(np.argsort(-scores)[:top_n].tolist())
    m = np.isin(logged["item"], list(top))
    return logged["click"][m].mean() if m.sum() > 30 else float("nan"), int(m.sum())


inc_ctr, inc_n = offline_ctr(incumbent_scores)
cha_ctr, cha_n = offline_ctr(challenger_scores)

# The truth: expected CTR if each model's top items were actually shown.
inc_true = true_quality[np.argsort(-incumbent_scores)[:40]].mean() * 8
cha_true = true_quality[np.argsort(-challenger_scores)[:40]].mean() * 8

print(f"{'model':<14} {'offline CTR':>13} {'logged rows':>13} "
      f"{'true CTR if deployed':>22}")
print(f"{'incumbent':<14} {inc_ctr:>13.4f} {inc_n:>13,} {inc_true:>22.4f}")
print(f"{'challenger':<14} {cha_ctr:>13.4f} {cha_n:>13,} {cha_true:>22.4f}")

print(f"\nThe challenger is genuinely better ({cha_true:.3f} vs {inc_true:.3f}")
print(f"true CTR) but is evaluated on only {cha_n:,} logged rows — the few")
print("times its preferred items happened to be shown. Offline evaluation")
print("has far less evidence about the model that differs from the logger,")
print("which is exactly the model you are trying to assess.")
print("\nThis is why recommenders are decided by A/B test (Chapter 26), and")
print("why logging the propensity of each impression is worth the effort.")
```

## 9. Common Mistakes

**Applying the SVD to a filled-in ratings matrix.** Filling the gaps invents
data. Fit the observed entries only.

**Leaving out bias terms.** They capture most of the variance (most of the
spread in ratings) and cost almost nothing.

**No regularisation.** Users with few ratings get confident, wrong factor
vectors.

**Treating unobserved as negative when you have explicit ratings.** A missing
rating is not a dislike.

**Ignoring exposure in implicit feedback.** Not clicking may simply mean never
seeing the item.

**No cold-start plan.** New items keep arriving. They are a permanent
condition.

**Optimising RMSE for a ranking task.** Users see the top of a list, not your
average error.

**Trusting offline metrics to choose between good models.** Offline metrics
favour the incumbent. Use an A/B test.

**Not measuring coverage or diversity.** A recommender that shows everyone the
same ten items may score well on accuracy. It is still a failure, and no
accuracy metric will notice.

**Never exploring.** Exposure share feeds on itself. The system never learns
the quality of most of the catalogue.

## 10. Connection to Previous Chapters

{{ch:math-eigen}} gave you the SVD and low-rank approximation. In
{{sec:4-intuitive-explanation}} you adapted that idea, and
{{sec:6-mathematical-foundation}} explained why it cannot be used directly.
{{ch:math-optimization}} gave you gradient descent, and the argument that
regularisation acts like a prior, which sits behind {{eq:mf-objective}}.
{{ch:ds-collection}} gave you selection bias, which the feedback loop creates
from the inside. {{ch:ds-experiments}} gave you the A/B test, which offline
evaluation cannot replace. {{ch:ds-timeseries}} began the theme of data that
breaks the i.i.d. assumption. This chapter completes it.

Beyond Part III, {{part:11}} grows {{eq:mf-basic}} into learned embeddings and
two-tower retrieval. There, the inner product of a user vector and an item
vector becomes the inner product of a query vector and a document vector. In
structure, that is also how attention scores a query against a key
({{ch:tf-scaled-dot-product}}). {{ch:rai-bias}} takes up the fairness side of
the popularity amplification in {{eq:popularity-dynamics}}: who gets seen and
who does not. {{cite:koren2009}} is the reference account of this chapter's
methods.

## 11. Exercises

**Beginner**

1. Why is a ratings matrix mostly empty? What does that rule out?
2. Explain the difference between content-based and collaborative filtering.
   Give one failure mode for each.
3. What do the bias terms in {{eq:mf-with-bias}} capture?
4. Name the three cold-start cases. Give one response to each.
5. Why is RMSE the wrong metric for a recommender?

**Intermediate**

6. Explain why the SVD cannot be applied directly. Explain why filling the gaps
   with the mean does not fix it.
7. In implicit feedback, why is a non-click ambiguous? Give two possible
   meanings.
8. Compute NDCG@3 for the relevance lists $[3,1,0]$ and $[0,1,3]$.
9. Explain the feedback loop. Explain why it biases offline evaluation.
10. Why can a recommender that maximises accuracy still fail as a business?
11. Use {{eq:popularity-dynamics}} to explain why an item's first exposure has a
    permanent effect.

**Advanced**

12. Show that {{eq:masked-objective}} is non-convex in both factors together,
    but convex in each factor on its own. Explain why that justifies ALS.
13. Derive the SGD updates {{eq:mf-update-p}} and {{eq:mf-update-q}} from
    {{eq:mf-objective}}.
14. Explain why {{eq:implicit-objective}} sums over all pairs. What makes that
    sum cheap enough to compute?
15. Design an offline evaluation that uses logged propensities to partly
    correct for exposure bias. State the assumption it needs.
16. Relate {{eq:mf-basic}} to the two-tower retrieval architecture and to the
    query-key inner product in attention. What is the same, and what differs?

**Implementation**

17. Implement ALS. Compare how fast it converges against SGD on the same data.
18. Add implicit-feedback confidence weighting. Evaluate with ranking metrics
    instead of RMSE.
19. Implement NDCG@k, MAP@k and coverage. Evaluate a popularity baseline
    against your factorisation on all three.
20. Extend the feedback simulation with a bandit exploration policy (a rule
    that balances trying new items against showing known good ones). Measure
    the trade-off between short-term clicks and long-run catalogue coverage.

**Reasoning**

21. Exploration costs short-term engagement. How would you justify it to
    someone who is judged on this quarter's numbers?
22. Offline and online results disagree. Why is the online result right? What
    is offline evaluation still good for?

## 12. Chapter Summary

Recommendation is a problem of completing a sparse matrix and ranking the
results. It is not standard supervised learning. Over 99% of the entries are
missing. And which entries are missing is decided by what the system chose to
show.

Collaborative filtering uses only the patterns of interactions. It beats
content-based methods even though it knows nothing about the items. That is
because the interaction matrix holds judgements of similarity that no
realistic set of attributes could capture. Its weakness is cold start, and cold
start is permanent, not temporary, because new items never stop arriving.

Matrix factorisation describes users and items as vectors in a shared space
with few dimensions. It predicts an interaction as the inner product of the two
vectors. Bias terms soak up the large, uninteresting variation, such as
generous users and popular items. This is the book's first example of learned
representations replacing hand-built features. It is the direct ancestor of
two-tower retrieval.

You cannot apply the SVD directly. It needs a complete matrix, and filling the
gaps invents values nobody observed. Fitting only the observed entries gives a
non-convex problem with no closed-form answer. You solve it with gradient
descent, or with alternating least squares. ALS works because the objective is
convex in each factor when the other is held fixed.

Implicit feedback has no true negatives, and its values measure confidence, not
preference. The standard treatment splits a binary preference from a
confidence weight. It then sums over all pairs, treating unobserved pairs as
weak negatives.

The feedback loop is the structural problem. The model decides exposure.
Exposure decides which interactions get logged. Those logs train the next
model. This grows popularity multiplicatively. It makes an item's first
exposure matter forever. And it biases offline evaluation toward the
incumbent. That is why you must decide between recommenders with an online
experiment, and why deliberate exploration is worth its short-term cost.
