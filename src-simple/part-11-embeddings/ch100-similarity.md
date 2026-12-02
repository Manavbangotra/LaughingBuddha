---
id: emb-similarity
number: 100
part: XI
tier: full
status: draft
requires: [emb-what-they-are, math-norms, math-matrices, ml-metrics,
           nlp-similarity]
provides: [metric-equivalence, magnitude-bias, relative-contrast,
           distance-concentration, intrinsic-dimension, hubness,
           mips-reduction, score-incomparability, metric-choice]
citations: [beyer1999nn, radovanovic2010hubs, malkov2020hnsw, guo2020scann,
            karpukhin2020dpr, gao2021simcse, jegou2011pq]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

1. Prove when cosine, inner product and Euclidean distance give the same
   ranking. Show how badly they disagree when they do not.
2. State {{cite:beyer1999nn}}'s concentration theorem with its real
   assumptions. Explain why vector search works anyway.
3. Measure relative contrast and hubness on any collection of documents.
4. Explain why maximum inner product search is not a nearest-neighbour problem,
   and what indexes do about it.
5. Say precisely what a similarity score of 0.82 tells you.

## 2. Why This Matters

Every decision in the rest of {{part:11}} is made *in a metric space*: a space
with a chosen way of measuring distance. That measure, the metric, is chosen
once and early, usually without discussion. Then it is baked into an index.
Changing it later costs a full re-embed of the collection.

The choice looks trivial. There are three functions, and all of them measure
"closeness". But it is not trivial. On normalised vectors (all of length 1),
the three are the same function up to a monotone transform, a reshaping that
never changes the order. On vectors that are not normalised, inner product and
Euclidean distance agree on the single best result **almost never**.
{{sec:9-practical-example}} measures exactly that. So which of the two your
index computes is not a detail. It is the difference between two different
retrieval systems.

The second reason this chapter matters is that it gives the book's honest
treatment of the *curse of dimensionality*. The result is real and the theorem
is correct. But the conclusion people draw from it, that nearest-neighbour
search in many dimensions is hopeless, does not follow. Getting that argument
right is what makes the next three chapters worth reading.

{{maturity:ESTABLISHED}} The geometry here is settled mathematics, most of it
from before 2011. The only unsettled part is how to *estimate* the quantities
it identifies on a real collection.

## 3. Prerequisites

You should know:

- {{ch:emb-what-they-are}} for the idea of an embedding as something built for
  the dot product, and for normalisation;
- {{ch:math-norms}} for norms, inner products and the Cauchy–Schwarz
  inequality;
- {{ch:math-matrices}} for what a linear map does to distances;
- {{ch:ml-metrics}} for rank correlation;
- {{ch:nlp-similarity}} for cosine similarity as first introduced.

## 4. Intuitive Explanation

There are three ways to ask "are these two vectors close?"

**Inner product** $a\T b$ asks: how much do they point the same way, *scaled by
how long they are*? A long vector has a large inner product with almost
everything.

**Cosine** asks: how much do they point the same way, *ignoring length*? It is
the inner product of the two directions alone.

**Euclidean distance** asks: how far apart are the two points? It cares about
both direction and length. But it treats length the opposite way from inner
product. Making a vector longer moves it *away* from a fixed query. Yet making
it longer *increases* its inner product with that query.

That last point is the whole story of {{sec:5-formal-explanation}}. Inner
product rewards length and Euclidean distance punishes it. So when lengths
vary, the two are not just different. They pull in opposite directions. Cosine
sits between them by refusing to look at length at all.

Now put every vector on the unit sphere. The difference disappears. All
lengths are 1, so there is nothing for the three to disagree about, and they
give exactly the same ranking. **This is why normalisation is not a matter of
taste. It is a decision about which of three different retrieval systems you
are building.**

### The second idea: contrast, not distance

The intuition that breaks in high dimensions is not "things are far apart". It
is the idea that the *spread* of distances tells you something.

In two dimensions, your nearest neighbour is much closer than your farthest
one, and the ratio between them is large. As the dimension grows, for generic
data, all pairwise distances drift toward each other. Everything ends up
roughly the same distance from everything else. Then "nearest" stops carrying
information, because the nearest and farthest points are nearly the same
distance away. Picture asking which of a thousand people lives closest to you,
when all of them live on a ring road around your house.

So the useful quantity is not distance but **relative contrast**: how much
closer is the nearest point than the farthest? When that ratio approaches 1,
retrieval is meaningless, however good your index is.

And here is the crucial fact, which {{sec:9-practical-example}} shows:
**relative contrast collapses with the data's intrinsic dimension, not with
the number of coordinates you store it in.** *Intrinsic dimension* is the
number of independent directions the data really varies along. Take a
512-dimensional embedding of data that really lives on an 8-dimensional
manifold (a curved surface with 8 directions of freedom). It behaves like
8-dimensional data. That is why 768-dimensional retrieval works. It fully
explains the apparent clash between {{cite:beyer1999nn}} and every vector
database in use today. In plain words: a long list of numbers is not the
problem; truly random variation in every number would be.

## 5. Formal Explanation

### 5.1 The three scorers

For $a, b \in \R^k$:

$$ \text{ip}(a,b) = a\T b, \qquad \cos(a,b) = \frac{a\T b}{\lVert a\rVert\,\lVert b\rVert}, \qquad \text{d}_2(a,b) = \lVert a - b \rVert_2 $$ (eq:three-scorers)

One identity links them. You get it by expanding the square:

$$ \lVert a - b \rVert_2^2 = \lVert a \rVert^2 + \lVert b \rVert^2 - 2\,a\T b $$ (eq:l2-ip-identity)

### 5.2 When the three agree

Fix a query $q$ and rank documents $d$. **A ranking does not change under any
strictly monotone transform of the score.** A strictly monotone transform is a
reshaping that always keeps bigger numbers bigger. So two scorers give the same
order whenever one is a monotone function of the other, with $q$ held fixed.

From {{eq:l2-ip-identity}}, with $\lVert q \rVert$ constant across the ranking:

$$ \lVert q - d \rVert_2^2 = \underbrace{\lVert q \rVert^2}_{\text{constant}} + \lVert d \rVert^2 - 2\,q\T d $$ (eq:l2-ranking)

Distance falls as $q\T d$ rises *only if* $\lVert d \rVert^2$ is also constant.
So:

$$ \lVert d \rVert = c \;\;\forall d \quad\Longrightarrow\quad \text{rank}_{\text{ip}} = \text{rank}_{\cos} = \text{rank}_{-\text{d}_2} $$ (eq:rank-equivalence)

On the unit sphere, the identity becomes the form worth memorising:

$$ \lVert a - b\rVert_2^2 = 2 - 2\cos(a,b) $$ (eq:sphere-identity)

In plain words: on the sphere, distance and cosine are two views of the same
number. A higher cosine always means a smaller distance.

> **MATH NOTE:** {{eq:rank-equivalence}} only needs the *documents* to share a
> common norm (length). The query's norm does not matter, because it is the same
> for every document in the ranking. That is why some systems normalise the
> documents but not the queries, and get away with it, for ranking. But any
> *threshold* on the raw score then depends on the query's norm. That is a
> different bug.

### 5.3 When they disagree

Drop the assumption that all documents have the same length. Then
{{eq:l2-ranking}}'s $\lVert d\rVert^2$ term becomes an extra penalty that
differs from document to document. Compare two documents:

$$ \text{ip}(q,d_1) > \text{ip}(q,d_2) \;\;\text{but}\;\; \text{d}_2(q,d_1) > \text{d}_2(q,d_2) \iff 0 < 2\,q\T(d_1 - d_2) < \lVert d_1\rVert^2 - \lVert d_2\rVert^2 $$ (eq:disagreement-condition)

This region is non-empty whenever the lengths differ. Put simply, **inner
product is biased toward long vectors, and Euclidean distance is biased against
them**:

$$ \E_{q}\big[\text{ip}(q,d)\big] \propto \lVert d \rVert, \qquad \E_q\big[\text{d}_2(q,d)^2\big] = \lVert d\rVert^2 + \text{const} $$ (eq:magnitude-bias)

for $q$ isotropic (pointing in random directions). The two biases have
opposite signs. That is why {{sec:9-practical-example}} finds their top-1
results agreeing 0% of the time.

> **WARNING:** This is not a rare corner case. Embeddings that are not
> normalised often have lengths that vary by 3–5×, meaning the longest vectors
> are three to five times as long as the shortest. An encoder's vector length
> also tends to follow document length and word frequency. So an inner-product
> index over such vectors keeps preferring long documents. A Euclidean one keeps
> preferring short ones. Nobody intended either preference.

### 5.4 Inner product is not a metric

$\text{d}_2$ is a metric. That means it is never negative, it is zero only
between a point and itself, it gives the same answer both ways round, and it
satisfies the triangle inequality (going via a third point is never shorter
than going direct). Inner product meets none of the first three in a useful
way, and has no triangle inequality at all. In fact $\text{ip}(a,a) =
\lVert a\rVert^2$, so a vector is not even the most similar thing to itself
among all candidates. A longer vector pointing the same way beats it.

This is an engineering problem, not a fussy point of maths. **Graph and tree
indexes assume a metric.** HNSW's greedy descent ({{cite:malkov2020hnsw}})
relies on the neighbourhood structure that a metric creates. Without a triangle
inequality, there is no longer a guarantee that stepping to the best local
neighbour leads you toward a globally near one. So maximum inner product search
(MIPS) is a genuinely different problem from nearest-neighbour (NN) search.
There are three standard ways to handle it.

**Normalise.** Then MIPS becomes NN, by {{eq:rank-equivalence}}. This is free
when the model was trained with normalised similarities, which is true of most
models.

**Augment.** Add one extra coordinate that soaks up the differences in length.
With $M = \max_d \lVert d\rVert$, the length of the longest document vector:

$$ \tilde{d} = \Big[\,d \;,\; \sqrt{M^2 - \lVert d\rVert^2}\,\Big], \qquad \tilde{q} = [\,q\;,\;0\,] $$ (eq:mips-augmentation)

Then $\lVert \tilde d\rVert = M$ for every document, a constant, and
$\tilde q\T \tilde d = q\T d$. The reduction is exact: MIPS over $d$ is
nearest-neighbour search over $\tilde d$. It costs one extra dimension and one
maximum over the whole collection. It works less well when lengths vary a lot,
because the padded coordinate then dominates the geometry.

**Solve MIPS directly.** This is what {{cite:guo2020scann}} does. Its insight
is that the *quantization objective*, the rule for how vectors are compressed,
must change too. For an inner product, the error that matters is the part that
lies along the direction of the data point. {{ch:emb-ann}} develops this.

## 6. Mathematical Foundation

### 6.1 Relative contrast and the concentration theorem

For a query $q$ over a collection $\mathcal{D}$, define:

$$ \text{RC}(q) = \frac{\max_{d \in \mathcal{D}} \text{d}_2(q,d)}{\min_{d \in \mathcal{D}} \text{d}_2(q,d)}, \qquad \text{contrast}(q) = \frac{D_{\max} - D_{\min}}{D_{\min}} = \text{RC}(q) - 1 $$ (eq:relative-contrast)

{{cite:beyer1999nn}}'s theorem says this. Suppose the data and the query are
drawn i.i.d. (independently, from the same distribution), and the distance
distribution satisfies

$$ \lim_{k \to \infty} \frac{\Var\!\big[\lVert X_k \rVert\big]}{\big(\E\big[\lVert X_k \rVert\big]\big)^2} = 0 $$ (eq:beyer-condition)

Then for any $\epsilon > 0$,

$$ \Prob\big[\,D_{\max} \leq (1+\epsilon) D_{\min}\,\big] \;\longrightarrow\; 1 \quad \text{as } k \to \infty $$ (eq:concentration-limit)

In words: the nearest and farthest points become impossible to tell apart, and
the nearest-neighbour query is "unstable".

**Read {{eq:beyer-condition}} carefully, because that is where the escape
lies.** The assumption is about the distribution of the *distance*, not about
the number of coordinates. It holds when each coordinate adds its own
independent, similar-sized share of variation, as with i.i.d. dimensions. Then
$\lVert X_k\rVert$ concentrates by the law of large numbers at rate
$1/\sqrt{k}$. That is the same reason the average of many dice rolls almost
always lands close to the middle value.

The assumption fails, and {{eq:concentration-limit}} does not apply, when the
data lies on a low-dimensional manifold inside $\R^k$. The coordinates then
depend heavily on each other. The real number of independent contributions is
the *intrinsic* dimension $k_{\text{int}} \ll k$, and the concentration rate is
$1/\sqrt{k_{\text{int}}}$:

$$ \frac{\sqrt{\Var[\lVert X\rVert]}}{\E[\lVert X\rVert]} \;\sim\; \frac{1}{\sqrt{k_{\text{int}}}} \quad\text{rather than}\quad \frac{1}{\sqrt{k}} $$ (eq:intrinsic-concentration)

**This is the answer, and it is worth a slogan: concentration tracks intrinsic
dimension, not stored dimension.** Learned embeddings are low-rank by their
nature. A network outputs 768 numbers, but the useful variation in them is far
smaller. So they sit in the range where the theorem's assumption fails.
{{sec:9-practical-example}} shows this directly. It holds the intrinsic
dimension fixed at 8 while increasing the ambient (stored) dimension from 2 to
512, and the contrast stays flat.

> **RESEARCH NOTE:** What is *not* solved is estimating $k_{\text{int}}$
> reliably. Maximum-likelihood, two-nearest-neighbour and correlation-dimension
> estimators often disagree by a factor of two on real embedding collections.
> There is also no accepted way to turn an estimate into a prediction of
> retrieval quality. The argument above is solid in kind. Turning it into
> reliable numbers is still an open problem.

### 6.2 Hubness

Concentration is not the only problem of high dimensions. The second one is
easier to see in production. Define the **$k$-occurrence** of a point: the
number of other points that have it among their k nearest neighbours.

$$ N_k(x) = \big|\{\,y \in \mathcal{D} : x \in \text{kNN}(y)\,\}\big| $$ (eq:k-occurrence)

By construction $\E[N_k] = k$, whatever the dimension. In plain words: on
average, each point appears in exactly as many neighbour lists as each list is
long. But {{cite:radovanovic2010hubs}} showed that the *distribution* of $N_k$
becomes badly right-skewed (lopsided, with a long tail of large values) as the
dimension grows:

$$ \text{skew}\big(N_k\big) \;\longrightarrow\; \text{large} \quad \text{as } k \to \infty \text{ for i.i.d. data} $$ (eq:hubness-skew)

A few points, called **hubs**, appear in almost everyone's neighbour list. A
large share of points appear in nobody's list, so no query can ever retrieve
them. The cause is closeness to the data's average point. In high dimensions,
points slightly closer to the centre than average are closer to *everything*
than average. It is like a house in the middle of town: it is "nearby" for
almost everyone, while houses on the edge are nobody's nearest.

This is the formal version of a complaint every retrieval team ends up making:
*the same three documents keep coming back for unrelated queries.* It is not a
bug in the index, and not a bug in the ranking. It is the geometry.

And, as with concentration, {{sec:9-practical-example}} shows that hubness
tracks intrinsic dimension. At ambient dimension 512, the i.i.d. collection has
one point returned for over a thousand queries, while a third of the collection
is never returned at all. The collection with intrinsic dimension 8, at the same
ambient dimension, shows almost none of this.

### 6.3 The score has no absolute meaning

Here is {{ch:emb-what-they-are}}'s point again, now with the geometry to back
it. A cosine of 0.82 cannot be interpreted unless you know the collection's mean
pairwise cosine. The quantity that carries information is the *margin over the
background*:

$$ \text{margin}(q,d) = \cos(q,d) - \E_{d' \sim \mathcal{D}}\big[\cos(q,d')\big] $$ (eq:score-margin)

In an anisotropic space with a background of 0.80, a score of 0.82 means almost
nothing. In an isotropic space with a background of 0.00, it is a strong match.
The background differs by model, by collection and even by query. So
**thresholds on raw scores do not transfer**: not across models, not across
collections, and not reliably over time as a collection grows. It is like
grading on a curve: the same mark means one thing in a class where everyone
scored high, and quite another in a class where everyone scored low.

The practical alternatives, from cheapest to most expensive:

- rank-based cut-offs (keep the top-$k$);
- per-query normalisation, using the mean and spread of the scores that query
  actually got back;
- calibration against labelled relevance judgements.

Only the last gives a number that means something. You must redo it whenever
the model changes.

## 7. Internal Mechanics

```mermaid {#fig:metric-decision caption="The metric decision, and where each branch leads. The question is never 'which metric is better' but 'do my document norms carry information I want to rank by' — and for almost all trained embedding models the answer is no."}
flowchart TD
    A["document vectors"] --> B{"do norms carry<br/>ranking information?"}
    B -->|"no (usual case)"| C["L2-normalise at write time"]
    C --> D["cosine = inner product = -L2<br/>(eq:rank-equivalence)<br/>any index works"]
    B -->|"yes"| E{"index supports<br/>native MIPS?"}
    E -->|"yes"| F["use it<br/>(ScaNN-style)"]
    E -->|"no"| G["augment: eq:mips-augmentation<br/>exact reduction, one extra dim"]
    G --> H["degrades if norms<br/>very heterogeneous"]
```

### 7.1 What normalisation does to the space

Normalisation is a projection onto the unit sphere: every vector is shrunk or
stretched to length 1. It is **not** an isometry, meaning it does not preserve
distances. It changes distances, and it can change rankings. That is exactly
the point of {{eq:rank-equivalence}}. It keeps direction and throws away length.

So the question {{fig:metric-decision}} asks is whether length carries useful
information. There are three cases:

- **Contrastively trained models** ({{cite:gao2021simcse}},
  {{cite:karpukhin2020dpr}}). They are trained *with* normalisation inside the
  loss, so length is not optimised for anything. Normalise; there is nothing
  there.
- **By-product embeddings.** Length tracks word frequency and text length. That
  is information about the document, but not about relevance. Normalise; it is
  the wrong information.
- **Scorers that are meant not to be normalised.** An example is a
  recommendation model where the length encodes how popular an item is, or a
  learned prior. Here length is signal, MIPS is the right problem, and
  {{eq:mips-augmentation}} or a native MIPS index applies.

The third case is real but rare in text retrieval. That is why "normalise" is
the correct default, and why so many systems get away with never thinking about
it.

### 7.2 Why the equivalence is exact and not approximate

This is worth stressing, because people often describe it as an
approximation. On the unit sphere, {{eq:sphere-identity}} makes squared
distance an *exactly* affine (straight-line), strictly decreasing function of
cosine. Not approximately. Not only in some limit. The rank correlation between
the three scorers is exactly $1$. {{sec:9-practical-example}} prints it as
`+1.0000` rather than `0.9997`. The result is exact even in floating point,
because all three come down to comparing the same dot products.

## 8. Implementation

```python {tier=A name=metric-equivalence}
"""Cosine, inner product, and Euclidean: identical, then wildly different.

Two corpora over the same 2,000 directions. In the first, every document has
norm 1. In the second, norms are lognormal -- a realistic spread for
un-normalised encoder outputs, where norm tracks length and token frequency.

We rank all documents for 300 queries under all three scorers and measure
agreement, both at the top (which document wins) and over the full ranking
(Kendall tau).
"""
import numpy as np
from scipy.stats import kendalltau, spearmanr

rng = np.random.default_rng(5)
N_Q, N_D, DIM = 300, 2000, 64

directions = rng.normal(size=(N_D, DIM))
directions /= np.linalg.norm(directions, axis=1, keepdims=True)
norms = rng.lognormal(mean=0.0, sigma=0.6, size=(N_D, 1))

queries = rng.normal(size=(N_Q, DIM))
queries /= np.linalg.norm(queries, axis=1, keepdims=True)


def score_all(Q, D):
    """Return the three score matrices of eq:three-scorers, queries x documents."""
    ip = Q @ D.T
    cos = ip / (np.linalg.norm(Q, axis=1, keepdims=True)
                * np.linalg.norm(D, axis=1)[None, :])
    # -||q-d||^2 via eq:l2-ip-identity; negated so that larger is better.
    neg_l2 = -(np.sum(Q ** 2, axis=1)[:, None]
               + np.sum(D ** 2, axis=1)[None, :] - 2.0 * ip)
    return ip, cos, neg_l2


def top1_agreement(a, b):
    return float(np.mean(np.argmax(a, axis=1) == np.argmax(b, axis=1)))


def mean_tau(a, b, n=40):
    """Kendall tau over the FULL ranking, averaged over n queries."""
    return float(np.mean([kendalltau(a[i], b[i]).statistic for i in range(n)]))


for label, docs in [("documents normalised (all norms = 1)", directions),
                    ("documents NOT normalised (lognormal norms)",
                     directions * norms)]:
    ip, cos, neg_l2 = score_all(queries, docs)
    doc_norm = np.linalg.norm(docs, axis=1)

    print(f"\n{label}")
    print(f"  {'pair':<22}{'top-1 agree':>13}{'Kendall tau':>14}")
    for name, a, b in [("inner prod vs cosine", ip, cos),
                       ("inner prod vs -L2", ip, neg_l2),
                       ("cosine vs -L2", cos, neg_l2)]:
        print(f"  {name:<22}{top1_agreement(a, b):>13.4f}{mean_tau(a, b):>+14.4f}")

    # Who does the inner product actually return?
    winners = np.argmax(ip, axis=1)
    times_returned = np.bincount(winners, minlength=N_D)
    rho = spearmanr(doc_norm, times_returned).statistic
    print(f"  spearman(||d||, times returned by inner product) = {rho:+.4f}")
    print(f"  mean ||d|| of inner-product winners = {doc_norm[winners].mean():.3f}"
          f"   (corpus mean {doc_norm.mean():.3f})")

print("""
The first block is eq:rank-equivalence. Not approximately equal -- Kendall tau is
exactly +1.0000 and top-1 agreement exactly 1.0000, because with every norm equal
all three scorers are strictly monotone functions of the same dot product.

The second block is what happens when that assumption is dropped, and it is
worse than "somewhat different". Inner product and negative-L2 pick the same best
document essentially NEVER. That is not noise; it is eq:magnitude-bias. Inner
product rewards long vectors and L2 penalises them, so on a corpus whose only
difference is norm, the two scorers rank in nearly opposite directions.

Note the Kendall tau of inner product against cosine stays high while its top-1
agreement collapses. The bulk ordering is broadly preserved and the TOP of the
ranking is not -- which is the only part anyone retrieves. Rank correlation over
a full list is the wrong diagnostic for a retrieval system.

The last two lines are the practical damage. Inner-product winners have a mean
norm several times the corpus mean: the index has quietly become a popularity
ranker over whatever property drove the norm -- in a real encoder, document
length and token frequency.""")
```

```python {tier=A name=high-dimensional-pathologies}
"""Concentration and hubness track INTRINSIC dimension, not stored dimension.

Two regimes at each ambient dimension, same corpus size:

  iid gaussian  -- every coordinate contributes independent variance, so
                   intrinsic dimension = ambient dimension. This is exactly the
                   setting of Beyer's hypothesis (eq:beyer-condition).
  intrinsic 8   -- an 8-dimensional Gaussian pushed through a random linear map
                   into the ambient space. The coordinates are heavily
                   dependent; intrinsic dimension stays 8 however wide we store it.

Measured: relative contrast (eq:relative-contrast) and the k-occurrence
distribution (eq:k-occurrence, eq:hubness-skew).
"""
import numpy as np
from scipy.stats import skew

rng = np.random.default_rng(3)
N, K, LATENT = 5000, 10, 8
N_QUERY = 200
AMBIENT = [2, 8, 32, 128, 512]


def pairwise_sq(A, B):
    """Squared Euclidean distances via eq:l2-ip-identity, clipped for stability."""
    return np.maximum(np.sum(A ** 2, axis=1)[:, None]
                      + np.sum(B ** 2, axis=1)[None, :] - 2.0 * A @ B.T, 0.0)


def contrast(X):
    """Mean of (Dmax - Dmin)/Dmin over held-out queries -- eq:relative-contrast."""
    q = X[rng.choice(len(X), N_QUERY, replace=False)]
    D = np.sqrt(pairwise_sq(q, X))
    # Each query is a member of X, so its own zero distance must be removed.
    np.put_along_axis(D, np.argmin(D, axis=1)[:, None], np.inf, axis=1)
    d_min = D.min(axis=1)
    d_max = np.where(np.isinf(D), -np.inf, D).max(axis=1)
    return float(np.mean((d_max - d_min) / d_min))


def hubness(X):
    """Skew of the k-occurrence distribution, its max, and the unreachable share."""
    D = pairwise_sq(X, X)
    np.fill_diagonal(D, np.inf)
    nn = np.argpartition(D, K, axis=1)[:, :K]
    counts = np.bincount(nn.ravel(), minlength=len(X))
    return float(skew(counts)), int(counts.max()), float(np.mean(counts == 0))


latent = rng.normal(size=(N, LATENT))
summary = {}

print(f"{'ambient':>8} {'regime':<15}{'contrast':>10}{'k-occ skew':>12}"
      f"{'max k-occ':>11}{'never (%)':>11}")
print("-" * 68)
for dim in AMBIENT:
    corpora = {
        "iid gaussian": rng.normal(size=(N, dim)),
        "intrinsic 8": latent @ (rng.normal(size=(LATENT, dim)) / np.sqrt(LATENT)),
    }
    for name, X in corpora.items():
        c = contrast(X)
        s, mx, never = hubness(X)
        summary[(dim, name)] = (c, s, mx, never)
        print(f"{dim:>8} {name:<15}{c:>10.3f}{s:>12.3f}{mx:>11d}{100 * never:>11.1f}")

c_lo = summary[(AMBIENT[0], "iid gaussian")][0]
c_hi, s_hi, mx_hi, nv_hi = summary[(AMBIENT[-1], "iid gaussian")]
c_int, s_int, _, nv_int = summary[(AMBIENT[-1], "intrinsic 8")]

print(f"""
Read the CONTRAST column down the iid rows. It collapses from {c_lo:.0f} at
ambient {AMBIENT[0]} to {c_hi:.2f} at ambient {AMBIENT[-1]} -- that is
eq:concentration-limit happening, and at the bottom the nearest and farthest
points differ by a fraction of the nearest distance. Beyer's
theorem is not an abstraction; this is it.

Now read the intrinsic-8 rows. Same corpus size, same ambient dimensions, same
distance function -- and the contrast is flat and healthy at every width, still
{c_int:.2f} at ambient {AMBIENT[-1]}. The data is 8-dimensional and behaves
8-dimensionally whether we store it in 32
coordinates or 512. That is eq:intrinsic-concentration, and it is why a
768-dimensional embedding index works.

The hubness columns tell the same story in a form you can see in production. In
the iid regime at ambient {AMBIENT[-1]}, the k-occurrence skew is {s_hi:.1f}, one
point is returned for {mx_hi} queries when the expected count is {K}, and
{100 * nv_hi:.0f}% of the corpus is returned for NOTHING -- unreachable by any
query, no matter how the index is built. In the intrinsic-8 regime at the same
width the skew is {s_int:.2f} and {100 * nv_int:.1f}% is unreachable.

Both pathologies are real, both are consequences of eq:beyer-condition holding,
and both are governed by intrinsic dimension. The practical reading: if your
retrieval degrades as you scale the corpus, measure contrast and k-occurrence
skew before you touch the index -- they distinguish "the geometry is bad" from
"the index is losing recall", and those need opposite fixes.""")
```

## 9. Practical Example

There are two listings and two results. They answer the two questions this
chapter exists to settle.

**The metric question.** With documents normalised, the three scorers give a
Kendall tau of exactly $+1.0000$ and top-1 agreement of exactly $1.0000$.
(Kendall tau measures how similar two rankings are; 1 means identical.) This is
{{eq:rank-equivalence}}, and the exactness is the point. On the unit sphere,
choosing a metric is not a choice at all.

Now remove the normalisation. Inner product and negative-L2 pick the same top
document **0.00%** of the time. Not rarely: never. That is because
{{eq:magnitude-bias}} makes their preferences opposite. Inner product against
cosine keeps a high Kendall tau (0.815), while their top-1 agreement falls to
4.3%. That is a lesson in its own right. **Rank correlation over a full ranked
list is the wrong check for a retrieval system.** It is dominated by the long
tail of results nobody ever looks at. Two search engines could agree on the
order of almost everything and still disagree on the one result you click.

Then the damage. The winners chosen by inner product have a mean length of
4.46, against a collection average of 1.20. That is a factor of 3.7. An
inner-product index over vectors that are not normalised has silently become a
ranker for whatever property drove the vector length.

**The dimension question.** The second listing increases the ambient dimension
from 2 to 512 in two settings. In the i.i.d. setting, relative contrast falls
from roughly 295 to 0.22. That is {{eq:concentration-limit}} in action. At that
point "nearest" means almost nothing. In the intrinsic-8 setting, the contrast
stays between about 5.6 and 11 at every ambient dimension, with no downward
trend.

Hubness is the more striking half. At ambient dimension 512, the i.i.d.
collection has a $k$-occurrence skew above 10. A single point is returned for
664 queries, when you would expect 10. And **34% of the collection cannot be
reached by any query at all**. That is about one document in three, invisible
forever. The intrinsic-8 collection at the same width shows a skew of 0.19 and
1.6% unreachable. Notably, that 1.6% does not grow with ambient dimension
either.

> **IMPORTANT:** Both checks are cheap, and neither needs labels. If retrieval
> quality gets worse as a collection grows, measure relative contrast and
> $k$-occurrence skew before you touch the index. They separate "the embedding
> geometry is bad" from "the index is losing recall". Those two diagnoses have
> opposite remedies. In the first case you retrain or re-embed. In the second
> you retune {{ch:emb-ann}}'s settings.

## 10. Production Considerations

**Normalise once, when you write the vectors.** Storing normalised vectors makes
{{eq:rank-equivalence}} hold automatically. It removes the class of bug where
the loading path normalises and the query path does not. It also makes the
index's configured metric irrelevant, which is one fewer thing to get wrong
during a migration.

**Store the metric with the index.** Changing the metric is not a config change.
It gives you a different retrieval system. A system that lets you switch metrics
on an existing index is handing you a way to shoot yourself in the foot.

**Measure the collection's background similarity when you build the index, and
store it.** It takes one pass. It gives you the background term in
{{eq:score-margin}}. It is the only thing that makes a score readable later.
Recompute it on every rebuild, because it drifts as the collection grows.

**Watch $k$-occurrence in production.** Log which documents get returned. If a
handful of documents dominate the results, that is hubness. The fixes are
geometric, not index tuning: centring each side separately
({{ch:emb-what-they-are}}), a better embedding model, or a mutual-proximity
correction.

**Number precision matters at scale.** In float16 (16-bit numbers), cosines
between near-duplicates come out equal, and the order of the top few results
becomes arbitrary. Compute scores in float32 even when you store vectors in
float16. Mature indexes do this by default. Immature ones do not.

## 11. Common Mistakes

**Assuming the index's metric matches the model's training objective.** Take a
model trained with cosine similarity and serve it through an L2 index over
vectors that are not normalised. That is a different system from the one that
was evaluated. This is one of the top three causes of "the model was better in
the notebook".

**Thresholding raw scores.** See {{eq:score-margin}}: without the background,
the number carries no information.

**Comparing scores across models or across collections.** Same reason.

**Citing the curse of dimensionality to justify reducing dimensions.** The
theorem is about intrinsic dimension ({{eq:intrinsic-concentration}}).
Projecting 768 coordinates down to 128 does not reduce it, and will not fix
concentration. It does reduce cost, which is a good reason on its own.

**Using Kendall tau or Spearman to check a retrieval change.** The listing shows
a case with $\tau = 0.82$ and only 4% top-1 agreement. Evaluate at $k$, the
number of results you actually show.

**Treating hubness as a ranking bug.** It is geometry. Re-ranking will not fix
it. You can diagnose it in one pass with {{eq:k-occurrence}}.

## 12. Failure Modes

**Silent metric mismatch.** Loading normalises and querying does not, or the
other way round. Results still look plausible and get steadily worse. Catch it
by checking for unit length on both paths at the API boundary.

**Norm drift on a growing collection.** Suppose documents are loaded without
normalisation, and the length distribution shifts, for example because a new
source adds long documents. An inner-product index's effective ranking then
shifts too, with no code change at all.

**Hub domination.** The same handful of documents shows up in every result
set. It gets worse as the collection grows, because {{eq:hubness-skew}}'s skew
rises with $N$ as well as with dimension.

**Unreachable documents.** This is the other tail of {{eq:k-occurrence}}:
documents that are in no query's neighbour list at all. They are indexed. In
principle they are searchable. In practice they will never be returned. No
recall metric computed over the queries you have will ever show this.

**Concentration on a badly trained embedding.** If a model collapses
({{ch:emb-what-they-are}}), contrast drops to zero and every query returns an
arbitrary $k$ results. Meanwhile the index is working perfectly.

**Augmentation blow-up.** Apply {{eq:mips-augmentation}} when one outlier
vector is very long, and $M$ becomes huge. The padded coordinate then dominates
every distance, and the geometry is destroyed. Clip lengths to a sensible
maximum before augmenting.

## 13. Alternatives

**Mahalanobis / learned metrics.** Rank under $ (a-b)\T \mat{M} (a-b) $ for a
learned positive-definite $\mat{M}$. This is the same as applying a linear map
and then using Euclidean distance. So in practice it gets folded into the
encoder. In fact, the final projection layer of an embedding model already is
exactly that.

**Manhattan and other $\ell_p$.** These are other ways of measuring distance,
such as adding up the absolute differences coordinate by coordinate. They are
sometimes better for sparse or count data. For dense learned embeddings the
differences are small, and the tools support them less well.

**Hamming distance over binary codes.** Here each vector is squashed to bits,
and you count how many bits differ. It is extremely fast and loses a lot of
information. It is useful as a first stage in a cascade. See {{ch:emb-ann}}.

**Jaccard / set overlap.** This is the right measure when the representation is
a set rather than a vector. Learned sparse retrieval produces exactly that
({{ch:emb-hybrid}}).

**Learned similarity.** Give up on a fixed function and score with a model.
That is the cross-encoder ({{ch:emb-reranking}}), and it cannot be indexed.

## 14. Evaluation

**Metric agreement.** Before you ship, confirm that your index's metric and
your model's training objective give the same ranking. Score a sample both ways
and report top-$k$ agreement, not rank correlation.

**Relative contrast.** Compute {{eq:relative-contrast}} on a sample of queries.
Low contrast is a model problem, and no index will fix it.

**$k$-occurrence distribution.** For {{eq:k-occurrence}}, report the skew, the
maximum, and the fraction of the collection with $N_k = 0$. Nobody measures that
last number, yet it is easy to read: it is the share of your collection that
can never be retrieved.

**Background similarity.** This is the mean pairwise cosine. It sets the scale
for every score you will ever look at.

**What none of these measure.** Whether the retrieved documents are *relevant*.
All four are geometry checks. They tell you whether the space can support
retrieval, not whether it finds the right things. {{ch:emb-models}} handles the
second question, and that needs labels.

## 15. Advanced Concepts

**Concentration is about the query too.** {{eq:beyer-condition}} assumes the
query comes from the same distribution as the data. A query from a different
distribution, which is what an out-of-domain query is, sits off the collection's
manifold. Its distances to every document concentrate faster than an in-domain
query's do. This gives a geometric explanation for why out-of-domain retrieval
gets worse. It also predicts that the decline shows up as *falling contrast*
before it shows up as falling relevance. So contrast can work as an early
warning light.

**Hubness and concentration are different things.** In i.i.d. data they go
together, but in general they can be separated. Concentration is about the
*spread* of distances from one query. Hubness is about the *lopsidedness* of
the neighbour relation across many queries. A space can have healthy contrast
and severe hubness. That happens when density is very uneven, with crowded
areas and empty ones. The fixes are different.

**Mutual proximity as a hubness correction.** Replace the raw similarity with
the probability that each point lies in the other's neighbourhood. You estimate
it from the observed distance distributions. This makes the neighbour relation
symmetric, and it clearly reduces hub domination. The cost is a statistic per
point computed over the whole collection, plus a correction at query time. That
is why it is rare in production even though it works.

**The augmentation trick generalises.** {{eq:mips-augmentation}} is one example
of a pattern. You turn a non-metric ranking problem into a metric one by adding
coordinates that soak up the non-metric part. The same idea handles bias terms
and per-document priors. That is why "my scorer has an extra term" is usually
not a reason to give up on a standard index.

**Why quantization interacts with the metric.** {{cite:jegou2011pq}}'s error
analysis assumes Euclidean geometry. {{cite:guo2020scann}}'s point is that under
an inner product, the *direction* of the error matters, not only its size. So
the metric choice made in this chapter reaches all the way into how
{{ch:emb-ann}} compresses vectors. That is one more reason it is not a detail to
settle late.

## 16. Connection to Previous Chapters

{{ch:emb-what-they-are}} defined the embedding by its dot product. This chapter
works out what that dot product does. {{ch:math-norms}}'s Cauchy–Schwarz
inequality is what keeps cosine within $[-1,1]$. {{eq:l2-ip-identity}} is the
polarisation identity from the same chapter. {{ch:nlp-similarity}} used cosine
without justifying it. {{eq:rank-equivalence}} is the justification, together
with its condition. {{ch:ml-metrics}}'s rank correlations appear here as a tool
to be *wary* of, not one to recommend. {{ch:ml-knn-nb}}'s treatment of volume
in high dimensions is the geometric intuition behind
{{eq:concentration-limit}}. This chapter supplies the theorem and, more
importantly, its assumptions.

## 17. Exercises

1. Prove {{eq:rank-equivalence}} from {{eq:l2-ip-identity}}. State exactly where
   you use the assumption that all documents have the same length.
2. Check that {{eq:mips-augmentation}} is exact: show $\lVert\tilde d\rVert = M$
   for all $d$ and $\tilde q\T\tilde d = q\T d$.
3. Build an example in $\R^2$ with two documents and one query where inner
   product and Euclidean distance disagree. Use {{eq:disagreement-condition}}.
4. In `metric-equivalence`, replace the lognormal lengths with a distribution
   whose spread you can control. At what spread does top-1 agreement between
   inner product and cosine first fall below 50%?
5. In `high-dimensional-pathologies`, sweep `LATENT` over $\{2, 8, 32, 128\}$
   at a fixed ambient dimension of 512. Confirm that contrast tracks `LATENT`
   and not the ambient dimension. Find the value at which the two settings
   match.
6. Add a setting in which the intrinsic-8 data gets a large constant offset.
   Predict the effect on hubness first. Then measure it. Explain the result in
   terms of closeness to the data's average point.
7. Compute the fraction of the collection with $N_k = 0$ for a real embedding
   set you can access. Is it larger than you expected?
8. A colleague reports that a new embedding model's scores have a Spearman
   correlation of 0.95 with the old one's. They conclude the change is safe.
   Write your objection.

## 18. Interview Questions

1. When do cosine and inner product give the same ranking?
2. Why does normalising change results at all, if it only rescales?
3. Your index uses L2 and your model was trained with cosine. Is that a problem?
4. What, precisely, is the curse of dimensionality? Why does 768-dimensional
   search work anyway?
5. What is relative contrast, and what does a low value tell you?
6. Some documents are returned for every query. Diagnose the problem.
7. Is inner product a metric? Why does the answer matter for HNSW?
8. What does a cosine of 0.85 tell you?
9. How would you check whether a collection has documents that can never be
   retrieved?
10. Would reducing from 768 to 128 dimensions help with the curse of
    dimensionality?

## 19. Research Questions

1. Is there an intrinsic-dimension estimator stable enough that its value
   *predicts* a drop in retrieval quality, rather than just moving with it?
2. Can hubness be designed out during training, with a regulariser (an extra
   penalty) on the $k$-occurrence distribution, instead of corrected at query
   time?
3. {{eq:score-margin}} makes scores readable within one collection. Is there a
   training objective that makes them readable *across* collections without a
   calibration set?
4. Concentration analyses assume a fixed collection. What is the right theory
   for a collection that grows? There, the nearest-neighbour distance shrinks as
   $N^{-1/k_{\text{int}}}$ while the query distribution stays the same.
5. Is there a principled account of *which* directions in an embedding space
   carry relevance information, so that a metric could weight them? That would
   be a learned Mahalanobis metric that is not just another linear layer.

## 20. Chapter Summary

Cosine, inner product and negative Euclidean distance give **exactly** the same
ranking when documents share a common length ({{eq:rank-equivalence}}). That is
the only condition needed. Off the sphere they split sharply. Inner product
rewards length and Euclidean distance punishes it ({{eq:magnitude-bias}}). So
their top results almost never agree. An inner-product index over vectors that
are not normalised is secretly ranking by document length. Normalise when you
write the vectors, and the whole question disappears.

Inner product is not a metric. So maximum inner product search is a different
problem from nearest-neighbour search. The exact reduction
({{eq:mips-augmentation}}) costs one dimension. The alternative is a native MIPS
index, which changes how quantization must work ({{ch:emb-ann}}).

{{cite:beyer1999nn}}'s concentration theorem is correct, but the usual
conclusion drawn from it is not. Its assumption, {{eq:beyer-condition}}, is
about the relative variance of the distances. That is governed by
**intrinsic** dimension ({{eq:intrinsic-concentration}}). Learned embeddings are
low-rank, so they sit outside the theorem's range. The chapter showed this by
holding intrinsic dimension at 8 while raising ambient dimension to 512.
Relative contrast stayed between 5.6 and 11, while the i.i.d. control fell from
295 to 0.22.

Hubness ({{eq:k-occurrence}}) is the second problem, and the one you can see in
production. A few documents are returned for everything. In the i.i.d. control
at 512 dimensions, 34% of the collection was returned for nothing at all,
against 1.6% in the intrinsic-8 collection of the same width. Hubness tracks
intrinsic dimension too.

Finally, the score is a rank, not a measurement. Only the margin above the
collection's background ({{eq:score-margin}}) carries information. That is why
thresholds do not transfer across models, collections or time.

## 21. Further Reading

- {{cite:beyer1999nn}} for the concentration theorem. Read the assumptions in
  Section 3 rather than the abstract, since the assumptions are the whole
  content.
- {{cite:radovanovic2010hubs}} for hubness. It is still the definitive
  treatment. Sections 3 and 5 give the mechanism and the link to the data's
  average point.
- {{cite:guo2020scann}} for why the metric choice reaches into quantization.
- {{cite:malkov2020hnsw}} for what a graph index assumes about the metric.
- {{cite:jegou2011pq}} for the Euclidean error analysis that
  {{cite:guo2020scann}} argues against.
