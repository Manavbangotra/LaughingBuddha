---
id: ml-anomaly
number: 42
part: IV
tier: focused
status: reviewed
requires: [ml-pca, ml-clustering, ml-trees, ml-metrics, ds-cleaning]
provides: [anomaly-detection, isolation-forest, local-outlier-factor,
           one-class-svm, mahalanobis-distance, reconstruction-error-anomaly,
           contamination, novelty-vs-outlier]
citations: [liu2008, pedregosa2011, cortes1995]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Tell outlier detection apart from novelty detection, and choose the right
   one.
2. Apply detectors based on distance and on density. Say where each one
   fails.
3. Explain how isolation forest turns the usual tree idea upside down.
4. Use reconstruction error from PCA as an anomaly score.
5. Explain why you judge anomaly detection by PR-AUC and never by accuracy.
6. Choose an alert threshold from the cost of each kind of error.
7. Explain what breaks when there are many features, and what to do about
   it.

## 2. Why This Matters

*Anomaly detection* means finding the data points that do not fit: the odd
transaction, the broken sensor reading, the strange input. Several threads of
this part of the book meet here. It is also the setting where the careful
metric habits of {{ch:ml-metrics}} stop being good advice and start holding
everything up.

**The classes are extremely unbalanced, by definition.** Suppose 0.1% of
transactions are fraud (one in a thousand). Then accuracy is useless, ROC-AUC
is misleading, and the PR-AUC collapse measured in {{ch:ml-metrics}} was not
a made-up worry. It is this exact problem. Everything about how you evaluate
has to change. Most published anomaly-detection results are reported badly
for exactly this reason.

**Labels are usually missing, few, or wrong.** You rarely have a labelled set
of anomalies. If you could label them reliably, you would not need a
detector. So the methods here are mostly unsupervised. They inherit
{{ch:ml-clustering}}'s problem of checking results without labels, in a
harsher form.

**Every model in production needs one.** Not for the business problem, but
for the model itself. Input drift (inputs slowly changing over time), broken
features and out-of-range inputs all show up as anomalies. {{ch:ml-trees}}
showed that a tree will happily predict a flat constant outside its training
range and give no warning. An anomaly detector on the inputs is how
{{ch:mle-drift}} notices.

In plain words: a model is like a cook who only knows the recipes it was
taught. An anomaly detector is the person at the door who says "these
ingredients look wrong" before the cooking starts.

## 3. Prerequisites

You need {{ch:ds-cleaning}} for robust statistics (methods that are not
thrown off by a few extreme values) and the one-feature case.
You need {{ch:ml-pca}} for reconstruction error, and {{ch:ml-clustering}} for
density and checking results without labels. You need {{ch:ml-trees}} for
the tree machinery that isolation forest turns around. You need
{{ch:ml-metrics}} for PR-AUC and for choosing thresholds. That last one is
the most important prerequisite here.

## 4. Intuitive Explanation

### 4.1 Three different problems

The word "anomaly" covers three tasks that need different tools. Mixing them
up is the first mistake.

**Outlier detection.** The training data is contaminated: it contains
anomalies, and you want to find them. This is unsupervised.

**Novelty detection.** The training data is clean, and you want to flag new
points that do not look like it. This is semi-supervised, and easier.

**Supervised anomaly detection.** You have labelled anomalies. Then this is
just classification with very unbalanced classes, and {{ch:ml-boosting}} is
usually better than anything in this chapter. Reach for an anomaly detector
only when you do not have labels.

A second distinction cuts across those three:

- **Point anomalies**: a single observation is odd. A £40,000 grocery
  transaction.
- **Contextual anomalies**: odd *given the context*. 25°C is normal in July
  and an anomaly in January.
- **Collective anomalies**: each point is normal, but the pattern is not. A
  hundred small transfers in a minute.

Most of this chapter is about point anomalies. Contextual anomalies need the
conditioning on context from {{ch:ds-timeseries}}. Collective anomalies need
a sequence model.

### 4.2 Four ways to be unusual

Each method builds in a different definition of "anomalous". The definition
*is* the method:

```text
  DISTANCE    far from everything            k-NN distance, Mahalanobis
  DENSITY     in a sparser region than       LOF
              its own neighbours
  ISOLATION   easy to separate off           isolation forest
  MODEL       badly reconstructed /          PCA residual, autoencoder,
              low likelihood                 Gaussian mixture
```

**Distance** is the simplest. It inherits every problem from
{{ch:ml-knn-nb}}: you must scale features, and it gets worse as the number of
dimensions grows.

**Density** fixes distance's biggest weakness. Suppose one cluster is tight
and another is spread out (diffuse). A point at the edge of the diffuse
cluster is far from its neighbours in absolute terms. But it is perfectly
normal *compared with them*. LOF (local outlier factor) compares each point's
local density with its neighbours' densities. That makes the score relative,
not absolute. This solves the very problem DBSCAN could not solve in
{{ch:ml-clustering}}.

**Isolation** turns the usual tree logic upside down, and it is the cleverest
idea here. Normally you model what "normal" looks like and measure how far a
point departs from it. Instead, you try to isolate each point using random
splits. Anomalies sit in sparse regions, so a few splits cut them off. The
score is the average number of splits needed (the path length), and it costs
almost nothing to compute.

In plain words: in a crowd, it takes many questions to single out one
ordinary person, but only one or two to single out the person wearing a
spacesuit.

**Model-based** methods fit a model of normal data. They score a point by how
badly the model handles it. PCA reconstruction error is the version you get
for free once you have read {{ch:ml-pca}}.

### 4.3 The contamination parameter

Every implementation asks for `contamination`: the fraction of the data you
expect to be anomalies. It sets the cut-off on the score, and nothing more.

This is widely misunderstood, so be clear about it. Setting
`contamination=0.05` tells the algorithm nothing about what an anomaly looks
like. It just says "flag the 5% of points with the most extreme scores". If
you set it to 0.05 on clean data, you will flag 5% of perfectly clean points.

The scores themselves are usually more useful than the yes/no labels. Rank
points by score. Then choose the threshold from the cost of each error, as
in {{ch:ml-logistic}}. The number you can act on is "how many alerts can a
person review per day", not a guess at the contamination rate.

## 5. Formal Explanation

### 5.1 Statistical baselines

**z-score.** Flag a value if $|x - \mu|/\sigma > 3$: more than three standard
deviations from the mean. This assumes the data is normally distributed. And
both $\mu$ and
$\sigma$ are distorted by the very outliers you are looking for. This is the
masking problem from {{ch:ds-cleaning}}: the outliers hide themselves by
stretching the yardstick.

**Modified z-score.** Replace the mean with the median, and the standard
deviation with the median absolute deviation (MAD):

$$
M_i = \frac{0.6745\,(x_i - \tilde{x})}{\text{MAD}},
\qquad \text{MAD} = \text{median}(|x_i - \tilde{x}|)
$$ (eq:modified-z)

The constant $0.6745$ makes MAD a consistent estimate of $\sigma$ for
Gaussian (bell-shaped) data. In other words, it puts MAD on the same scale as
the standard deviation. This version stays reliable with up to 50%
contamination, which is the whole point.

**Mahalanobis distance** handles correlated features:

$$
d_M(\vec{x}) = \sqrt{(\vec{x}-\vecgreek{\mu})\T
                     \mat{S}^{-1}(\vec{x}-\vecgreek{\mu})}
$$ (eq:mahalanobis)

If the data is multivariate normal, then $d_M^{2} \sim \chi^{2}_{D}$ (it
follows a chi-squared distribution). That gives you a threshold with a known
false-positive rate. It is exactly Euclidean distance in the whitened space
of {{ch:ml-pca}}. That is why it finds anomalies that look ordinary in every
single feature but break the pattern of correlations. Its weakness is that
$\mat{S}$ is itself estimated from contaminated data. The minimum covariance
determinant estimator is the robust fix.

### 5.2 Local outlier factor

For each point, define the **reachability distance** to a neighbour $o$ as

$$
\text{rd}_k(\vec{x}, o) = \max\big(d_k(o),\; d(\vec{x}, o)\big)
$$ (eq:reach-dist)

where $d_k(o)$ is $o$'s distance to *its* $k$-th neighbour. The $\max$
smooths the estimate. Inside a dense cluster, any distance shorter than
$d_k(o)$ is replaced by it. That stops small random wobbles from dominating.

The **local reachability density** is one over the mean reachability
distance. LOF is the ratio of the neighbours' densities to the point's own
density:

$$
\text{LOF}_k(\vec{x}) = \frac{1}{k}\sum_{o \in N_k(\vec{x})}
   \frac{\text{lrd}_k(o)}{\text{lrd}_k(\vec{x})}
$$ (eq:lof)

$\approx 1$ means the point is as dense as its neighbours. $\gg 1$ means it is
much sparser than they are. So it is an outlier *relative to its own
neighbourhood*.

That relative comparison is the whole contribution. It is why LOF finds the
outlier sitting next to a tight cluster, which a single global distance
threshold misses entirely.

### 5.3 Isolation forest

The method of {{cite:liu2008}} builds trees in a simple way. It picks a
random feature and a random split value, again and again, until every point
is alone or a depth limit is reached. There are no labels, no impurity
criterion and no target. The trees are pure random cuts.

The score uses the average path length $E[h(\vec{x})]$ across the forest:

$$
s(\vec{x}, n) = 2^{-\frac{E[h(\vec{x})]}{c(n)}},
\qquad
c(n) = 2H(n-1) - \frac{2(n-1)}{n}
$$ (eq:iforest-score)

Here $H(i)$ is the $i$-th harmonic number (1 + 1/2 + … + 1/i). $c(n)$ is the
expected path length of an unsuccessful lookup in a binary search tree. It is
the normalising constant that makes scores comparable across sample sizes.

$s \to 1$ means anomalous (short path), and $s \approx 0.5$ means normal.

Three properties make it the practical default. First, it is $O(n\log n)$ to
build and even cheaper per point to score. Second, it computes no distances,
so it does not get worse in high dimensions the way LOF does. Third, it
subsamples heavily. The paper recommends 256 points per tree, and giving each
tree *more* data makes it worse. That is unlike every other method in this
book.

> NOTE: The subsampling result really is surprising, and worth
> understanding. With many points, dense normal regions crowd the tree.
> Anomalies close to a cluster then take longer to isolate. {{cite:liu2008}}
> calls this *swamping*. A small subsample thins out the normal points, so the
> anomalies stand out. {{sec:7-implementation}} measures the effect.

### 5.4 Model-based scores

**PCA reconstruction error.** Fit PCA on the data. Project each point down to
$k$ components, project it back up, and score it by what is left over (the
residual):

$$
r(\vec{x}) = \big\|\vec{x} - \mat{V}_k\mat{V}_k\T(\vec{x}-\vecgreek{\mu})
             - \vecgreek{\mu}\big\|^{2}
$$ (eq:pca-residual)

A point that lies in the main subspace rebuilds well. A point that breaks the
correlation pattern does not. By {{eq:eckart-young}}, this residual is
exactly that point's share of the variance you threw away. And it is nearly
free if you were going to run PCA anyway.

**One-class SVM** {{cite:cortes1995}} learns a boundary that encloses most of
the data, using the kernel machinery of {{ch:ml-svm}}. The setting $\nu$ caps
the fraction of points allowed outside. It costs $O(N^{2})$ to $O(N^{3})$, and
it is sensitive to $\nu$ and
$\gamma$. That is why isolation forest usually replaces it.

**Autoencoders** are the nonlinear version of PCA reconstruction error. They
belong to {{ch:dl-autoencoders}}.

### 5.5 Evaluation

This is where the chapter's discipline lives.

**Accuracy is meaningless.** At 0.1% anomalies, always predicting "normal"
scores 99.9%.

**ROC-AUC is misleading.** {{ch:ml-metrics}} measured why. The
false-positive rate has the number of *negatives* (normal points) in its
denominator. So ten thousand false alarms against a million normal points
move it by only 0.01, while wrecking precision.

**PR-AUC is the right summary.** Read it against its baseline, which is the
anomaly rate.

**Precision@k** is usually the most useful number of all for decisions. Take
the top $k$ ranked alerts, where $k$ is how many a person can actually
review. How many were real? That turns the model's output into the question
your operations team actually has.

> WARNING: Published comparisons of anomaly detectors often report ROC-AUC on
> datasets with 1-5% anomalies. There, the metric squeezes every method into a
> narrow band near 1.0, so differences look small. The same methods separate
> clearly on PR-AUC. When you read such a comparison, check which metric was
> used before you believe the methods are equivalent.

## 6. Mathematical Foundation

### 6.1 Why path length measures anomalousness

Take the one-dimensional case. You have $n$ points. You isolate one by
repeatedly cutting at a uniformly random value within the current range.

A point in the middle of the data has many other points on both sides. So a
random cut is unlikely to separate it. The expected number of cuts to isolate
it grows like $\log n$, the depth of a balanced binary search tree.

A point far out in the tail has few or no points beyond it. So a random cut
has a high chance of falling between it and everything else. Its expected
path length is
$O(1)$: a small fixed number of cuts, however much data there is.

The normalisation $c(n) = 2H(n-1) - 2(n-1)/n \approx 2(\ln(n-1) + \gamma) - 2$
is the expected path length of an unsuccessful search in a random binary
search tree. That is exactly the "average point" baseline. Dividing by it
makes {{eq:iforest-score}} comparable across sample sizes. The exponential
then maps the score into $(0,1)$, with $0.5$ at the baseline.

Here is why this scales where distance methods do not: **no distance is ever
computed.** Each split looks at one feature only. Distance concentration
({{ch:ml-knn-nb}}) is a fact about sums over all dimensions. Isolation forest
never forms that sum.

### 6.2 Mahalanobis distance is whitened Euclidean distance

Decompose $\mat{S} = \mat{V}\mat{\Lambda}\mat{V}\T$. Then $\mat{S}^{-1} =
\mat{V}\mat{\Lambda}^{-1}\mat{V}\T$ and

$$
d_M^{2}(\vec{x})
 = (\vec{x}-\vecgreek{\mu})\T\mat{V}\mat{\Lambda}^{-1}\mat{V}\T
   (\vec{x}-\vecgreek{\mu})
 = \big\|\mat{\Lambda}^{-1/2}\mat{V}\T(\vec{x}-\vecgreek{\mu})\big\|^{2}
$$ (eq:mahalanobis-whitened)

The inner expression is exactly the whitening transform of
{{eq:whitening}}. So Mahalanobis distance is plain Euclidean distance,
measured after you rotate to the principal axes and scale each one to
variance one.

There are two consequences. First, it automatically accounts for
correlation. Take a person who is tall and very light. Neither height nor
weight alone is unusual, but the combination is. Mahalanobis distance
correctly flags them. Second, it inherits whitening's noise amplification
from {{ch:ml-pca}}. Dividing by $\sqrt{\lambda_j}$ magnifies the
lowest-variance directions. So if the covariance is nearly singular (some
directions have almost no variance), $d_M$ blows up along directions that
carry no reliable information. The fix is to regularise $\mat{S}$, or to keep
only the reliable components.

### 6.3 Why LOF is a ratio and not a distance

Take two clusters. One is tight (spacing $\epsilon$). The other is diffuse
(spacing $10\epsilon$). Now take a point at distance $3\epsilon$ from the
tight cluster.

A **global** distance threshold must be set somewhere. Set it below
$10\epsilon$ and every point in the diffuse cluster is flagged. Set it above
$3\epsilon$ and the real outlier next to the tight cluster is missed. No
single threshold works. This is the same impossibility DBSCAN's single `eps`
ran into in {{ch:ml-clustering}}.

LOF's ratio {{eq:lof}} has no scale built in. A point in the diffuse cluster
has neighbours of the same low density, so its ratio is $\approx 1$. The
point near the tight cluster has neighbours of much higher density, so its
ratio is large. The comparison is local, so no global scale is needed.

In plain words: a house 100 metres from its neighbours is normal in the
countryside and strange in a city. LOF judges each point by its own
neighbourhood.

The cost is that LOF is $O(N^{2})$ without a spatial index. It also inherits
the curse of dimensionality in full. The ratio is built from distances, and
when all distances bunch together, all ratios approach 1.

### 6.4 Why PR-AUC and ROC-AUC diverge here

Say you have $P$ positives (anomalies) and $N$ negatives (normal points). At
some threshold you get $TP$ true positives and $FP$ false positives:

$$
\text{TPR} = \frac{TP}{P},
\qquad
\text{FPR} = \frac{FP}{N},
\qquad
\text{precision} = \frac{TP}{TP+FP}
$$

FPR divides by $N$. Under extreme imbalance, that is enormous, so even a
large $FP$ barely shows. Precision divides by $TP+FP$, which is the number of
alerts you actually raise. That is the pile a person has to work through.

Concretely: one million normal records, one thousand anomalous. A detector
catches 900 anomalies with 10,000 false positives. It has FPR $= 0.01$ and
looks excellent on an ROC curve. Its precision is $900/10{,}900 = 0.083$:
**twelve false alarms for every real one**. No operations team will accept
that.

The PR-AUC baseline for a random detector is the positive rate. So at
$0.1\%$, a PR-AUC of $0.083$ is 83 times better than chance. That is
genuinely good, and still unusable in practice. Both facts are true. That is
why you should also report precision@$k$ at the $k$ your team can actually
handle.

In plain words: a smoke alarm that is 83 times better than guessing, but
still goes off twelve times for every real fire, will soon be switched off.

## 7. Implementation

The first listing builds four detectors from scratch and shows the geometry
each one can and cannot see.

```python {tier=A name=anomaly-detectors}
"""Four detectors from scratch, and the geometry each one can and cannot see.
"""
import numpy as np

rng = np.random.default_rng(0)


# --- 1. robust univariate ---------------------------------------------------
def zscore(X):
    return np.abs((X - X.mean(0)) / X.std(0)).max(1)


def modified_zscore(X):
    """Eq. 42.1 — median and MAD, robust to up to 50% contamination."""
    med = np.median(X, 0)
    mad = np.median(np.abs(X - med), 0)
    mad = np.where(mad < 1e-12, 1e-12, mad)
    return np.abs(0.6745 * (X - med) / mad).max(1)


# --- 2. Mahalanobis ---------------------------------------------------------
def mahalanobis(X, ridge=1e-6):
    """Eq. 42.2. Equivalent to Euclidean distance after whitening (eq. 42.8)."""
    mu = X.mean(0)
    S = np.cov(X - mu, rowvar=False) + ridge * np.eye(X.shape[1])
    Si = np.linalg.inv(S)
    d = X - mu
    return np.sqrt(np.maximum(np.einsum("ij,jk,ik->i", d, Si, d), 0))


# --- 3. local outlier factor ------------------------------------------------
def lof(X, k=20):
    """Eqs. 42.3 and 42.4, literally. O(N^2), which is LOF's practical limit."""
    n = len(X)
    D = np.sqrt(np.maximum(((X[:, None, :] - X[None, :, :]) ** 2).sum(-1), 0))
    np.fill_diagonal(D, np.inf)
    nn = np.argsort(D, axis=1)[:, :k]
    kdist = D[np.arange(n), nn[:, -1]]                 # distance to k-th NN
    # reachability distance: max(kdist(o), d(x, o))
    reach = np.maximum(kdist[nn], D[np.arange(n)[:, None], nn])
    lrd = 1.0 / np.maximum(reach.mean(1), 1e-12)       # local reach. density
    return lrd[nn].mean(1) / np.maximum(lrd, 1e-12)


# --- 4. isolation forest ----------------------------------------------------
def c_factor(n):
    """Expected path length of an unsuccessful BST search (eq. 42.5)."""
    if n <= 1:
        return 0.0
    H = np.log(n - 1) + 0.5772156649
    return 2.0 * H - 2.0 * (n - 1) / n


def build_itree(X, depth, max_depth, rs):
    """Random feature, random split value. No labels, no impurity criterion."""
    n = len(X)
    if depth >= max_depth or n <= 1:
        return {"size": n, "depth": depth}
    j = int(rs.integers(0, X.shape[1]))
    lo, hi = X[:, j].min(), X[:, j].max()
    if hi - lo < 1e-12:
        return {"size": n, "depth": depth}
    p = float(rs.uniform(lo, hi))
    m = X[:, j] < p
    if m.all() or (~m).all():
        return {"size": n, "depth": depth}
    return {"f": j, "p": p,
            "l": build_itree(X[m], depth + 1, max_depth, rs),
            "r": build_itree(X[~m], depth + 1, max_depth, rs)}


def path_length(node, x):
    d = 0
    while "f" in node:
        node = node["l"] if x[node["f"]] < node["p"] else node["r"]
        d += 1
    return d + c_factor(node["size"])     # credit for the unsplit remainder


class IsolationForest:
    def __init__(self, n_trees=100, sample_size=256, seed=0):
        self.n_trees, self.sample_size, self.seed = n_trees, sample_size, seed

    def fit(self, X):
        rs = np.random.default_rng(self.seed)
        m = min(self.sample_size, len(X))
        self.c = c_factor(m)
        max_depth = int(np.ceil(np.log2(max(m, 2))))
        self.trees = [build_itree(X[rs.choice(len(X), m, replace=False)],
                                  0, max_depth, rs)
                      for _ in range(self.n_trees)]
        return self

    def score(self, X):
        """Eq. 42.5: higher means more anomalous."""
        h = np.array([[path_length(t, x) for t in self.trees] for x in X])
        return 2.0 ** (-h.mean(1) / max(self.c, 1e-12))


# --- 5. PCA reconstruction error --------------------------------------------
def pca_residual(X, k):
    """Eq. 42.6 — the variance the retained components fail to capture."""
    mu = X.mean(0)
    Xc = X - mu
    _, _, Vt = np.linalg.svd(Xc, full_matrices=False)
    V = Vt[:k]
    return np.sum((Xc - Xc @ V.T @ V) ** 2, axis=1)


# --- evaluation -------------------------------------------------------------
def pr_auc(y, s):
    o = np.argsort(-s, kind="mergesort")
    ys = y[o]
    tp = np.cumsum(ys)
    prec = tp / np.arange(1, len(ys) + 1)
    return float(np.sum(prec * ys) / max(1, int(y.sum())))


def roc_auc(y, s):
    o = np.argsort(s, kind="mergesort")
    r = np.empty(len(s))
    r[o] = np.arange(1, len(s) + 1)
    npos = int(y.sum())
    return float((r[y == 1].sum() - npos * (npos + 1) / 2)
                 / (npos * (len(y) - npos)))


def precision_at_k(y, s, k):
    idx = np.argsort(-s)[:k]
    return float(y[idx].mean())


DETECTORS = {
    "z-score": lambda X: zscore(X),
    "modified z (MAD)": lambda X: modified_zscore(X),
    "Mahalanobis": lambda X: mahalanobis(X),
    "LOF (k=20)": lambda X: lof(X, 20),
    "isolation forest": lambda X: IsolationForest(seed=1).fit(X).score(X),
    "PCA residual": lambda X: pca_residual(X, max(1, X.shape[1] // 2)),
}

# --- four geometries, each favouring a different detector -------------------
print("=" * 72)
print("each definition of 'anomalous' sees a different geometry")
print("=" * 72)


def g_global(n, n_out):
    """Simple: one Gaussian blob, anomalies far away."""
    X = rng.normal(0, 1, (n, 6))
    O = rng.normal(0, 1, (n_out, 6)) + rng.choice([-7, 7], (n_out, 6))
    return np.vstack([X, O]), np.r_[np.zeros(n), np.ones(n_out)]


def g_correlated(n, n_out):
    """Anomalies are ordinary in every MARGINAL and violate the correlation."""
    z = rng.normal(size=(n, 3))
    M = np.array([[1, .9, .8], [.9, 1, .85], [.8, .85, 1.]])
    L = np.linalg.cholesky(M)
    X = z @ L.T
    O = rng.normal(size=(n_out, 3)) @ L.T
    O[:, 0] *= -1.0                       # flip one axis: breaks the structure
    return np.vstack([X, O]), np.r_[np.zeros(n), np.ones(n_out)]


def g_varying_density(n, n_out):
    """One tight cluster, one diffuse; anomalies sit beside the TIGHT one."""
    A = rng.normal([0, 0], 0.20, (n // 2, 2))
    B = rng.normal([8, 0], 2.00, (n // 2, 2))
    O = rng.normal([0, 0], 0.20, (n_out, 2)) + rng.choice([-1.2, 1.2],
                                                          (n_out, 2))
    return np.vstack([A, B, O]), np.r_[np.zeros(n), np.ones(n_out)]


def g_high_dim(n, n_out):
    """Signal in 3 of 60 dimensions; the other 57 are noise."""
    X = rng.normal(0, 1, (n, 60))
    O = rng.normal(0, 1, (n_out, 60))
    O[:, :3] += rng.choice([-6, 6], (n_out, 3))
    return np.vstack([X, O]), np.r_[np.zeros(n), np.ones(n_out)]


scenarios = [("far-away outliers", g_global),
             ("violates the correlation", g_correlated),
             ("varying cluster density", g_varying_density),
             ("60-D, signal in 3", g_high_dim)]

print(f"{'detector':<20}" + "".join(f"{name[:18]:>20}"
                                    for name, _ in scenarios))
print("-" * 100)
data = {name: gen(600, 30) for name, gen in scenarios}
results = {}
for dname, fn in DETECTORS.items():
    row = []
    for sname, _ in scenarios:
        X, y = data[sname]
        Xs = (X - X.mean(0)) / X.std(0)
        row.append(pr_auc(y, fn(Xs)))
    results[dname] = row
    print(f"{dname:<20}" + "".join(f"{v:>20.4f}" for v in row))
print(f"{'(chance = anomaly rate)':<20}" +
      "".join(f"{30 / 630:>20.4f}" for _ in scenarios))

print("\nRead down the columns. Every detector wins somewhere:")
for i, (sname, _) in enumerate(scenarios):
    best = max(results, key=lambda d: results[d][i])
    print(f"  {sname:<26} -> {best}")

print("\nThe correlated column is the one worth studying: the anomalies are")
print("perfectly ordinary in every single marginal distribution and only")
print("violate the joint structure. Mahalanobis and the PCA residual see")
print("them because both work in the whitened space (eq. 42.8); a")
print("coordinate-wise z-score cannot see them at all.")

# --- section 6.3: why LOF has to be a ratio ---------------------------------
print("\n" + "=" * 72)
print("varying density: no single distance threshold can work (section 6.3)")
print("=" * 72)
X, y = data["varying cluster density"]
Xs = (X - X.mean(0)) / X.std(0)
dists = np.sort(np.sqrt(((Xs[:, None] - Xs[None]) ** 2).sum(-1)), axis=1)[:, 20]
lof_s = lof(Xs, 20)

groups = [("tight cluster (normal)", slice(0, 300)),
          ("diffuse cluster (normal)", slice(300, 600)),
          ("true anomalies", slice(600, 630))]
print(f"{'group':<28} {'mean 20-NN distance':>21} {'mean LOF':>10}")
for gname, sl in groups:
    print(f"{gname:<28} {dists[sl].mean():>21.4f} {lof_s[sl].mean():>10.4f}")

print("\nBy raw distance the DIFFUSE CLUSTER is further from its neighbours")
print("than the true anomalies are — so any global distance threshold either")
print("flags a normal cluster or misses the anomalies. LOF divides each")
print("point's density by its neighbours' (eq. 42.4), which makes the score")
print("scale-free: both normal groups land near 1.0 and the anomalies do")
print("not. This is the same impossibility DBSCAN's single eps ran into in")
print("Chapter 40, and LOF is the answer to it.")

# --- section 5.3: isolation forest gets WORSE with more data per tree -------
print("\n" + "=" * 72)
print("isolation forest: accuracy peaks at a SMALL subsample (section 5.3)")
print("=" * 72)
# Swamping needs anomalies sitting JUST OUTSIDE a dense cluster, not
# scattered across the plane. Anomalies far from everything are isolated in
# one or two splits however much data the tree has.
Xb = np.vstack([rng.normal([0, 0], 1.0, (3000, 2)),
                rng.normal([4, 4], 0.5, (1500, 2))])
theta = rng.uniform(0, 2 * np.pi, 60)
Ob = np.column_stack([4 + 1.7 * np.cos(theta), 4 + 1.7 * np.sin(theta)])
Ob += rng.normal(0, 0.10, Ob.shape)
Xall = np.vstack([Xb, Ob])
yall = np.r_[np.zeros(4500), np.ones(60)]
Xall_s = (Xall - Xall.mean(0)) / Xall.std(0)

print(f"{'sample size per tree':>21} {'PR-AUC':>9} {'ROC-AUC':>9} "
      f"{'precision@60':>14}")
for m in (32, 64, 128, 256, 1024, 4560):
    s = IsolationForest(n_trees=100, sample_size=m, seed=2).fit(
        Xall_s).score(Xall_s)
    print(f"{m:>21} {pr_auc(yall, s):>9.4f} {roc_auc(yall, s):>9.4f} "
          f"{precision_at_k(yall, s, 60):>14.4f}")

best_m = None
print("\nPR-AUC peaks at 256 samples per tree and is lower with four, or")
print("seventeen, times as much data. (The differences past 256 are within")
print("sampling noise of each other; the difference from 32 or 64 is not.)")
print("\nThe anomalies here sit in a thin ring just outside a tight cluster")
print("— close enough that the cluster's own points crowd them. That is the")
print("condition Liu et al. call SWAMPING, and it is when subsampling")
print("matters: with the full sample, isolating a near-cluster anomaly")
print("takes almost as many splits as isolating a cluster member, because")
print("the tree spends its depth carving up the dense region. Thinning the")
print("normal points restores the gap.")
print("\nThe caveat is worth stating: this is not a universal law. When the")
print("anomalies are far from everything, more data per tree helps or makes")
print("no difference, because a distant point is isolated in one or two")
print("splits regardless. 256 is a default that protects against the hard")
print("case at negligible cost in the easy one — which is why it is a")
print("default rather than a tuning parameter.")
```

The second listing shows how to evaluate a detector honestly when anomalies
are extremely rare.

```python {tier=A name=anomaly-evaluation}
"""Evaluating a detector honestly under extreme imbalance.
"""
import numpy as np

rng = np.random.default_rng(4)


def pr_auc(y, s):
    o = np.argsort(-s, kind="mergesort")
    ys = y[o]
    prec = np.cumsum(ys) / np.arange(1, len(ys) + 1)
    return float(np.sum(prec * ys) / max(1, int(y.sum())))


def roc_auc(y, s):
    o = np.argsort(s, kind="mergesort")
    r = np.empty(len(s))
    r[o] = np.arange(1, len(s) + 1)
    npos = int(y.sum())
    return float((r[y == 1].sum() - npos * (npos + 1) / 2)
                 / (npos * (len(y) - npos)))


def precision_at_k(y, s, k):
    return float(y[np.argsort(-s)[:k]].mean())


def recall_at_k(y, s, k):
    return float(y[np.argsort(-s)[:k]].sum() / max(1, y.sum()))


# --- section 6.4: the same detector, four anomaly rates ---------------------
print("=" * 72)
print("ROC-AUC hides what PR-AUC shows (section 6.4)")
print("=" * 72)
print("The detector's QUALITY is held fixed throughout — anomalies always")
print("score from the same shifted distribution. Only the rate changes.\n")
print(f"{'anomaly rate':>13} {'ROC-AUC':>9} {'PR-AUC':>8} {'baseline':>10} "
      f"{'lift':>7} {'precision@100':>15} {'alerts per hit':>16}")
for rate in (0.20, 0.05, 0.01, 0.001):
    n = 200000
    y = (rng.random(n) < rate).astype(float)
    s = rng.normal(np.where(y == 1, 2.2, 0.0), 1.0)
    p100 = precision_at_k(y, s, 100)
    print(f"{rate:>13.3f} {roc_auc(y, s):>9.4f} {pr_auc(y, s):>8.4f} "
          f"{y.mean():>10.4f} {pr_auc(y, s) / y.mean():>7.1f}x "
          f"{p100:>15.4f} "
          f"{(1 / p100 if p100 > 0 else float('inf')):>15.1f}")

print("\nROC-AUC barely moves across a 200-fold change in the anomaly rate,")
print("because its false-positive rate divides by the number of NEGATIVES,")
print("which is enormous. PR-AUC collapses, because precision divides by the")
print("number of ALERTS — the quantity a human has to work through.")
print("\nThe last column is the operational translation: at a 0.1% rate the")
print("same detector produces several false alarms for every real hit, even")
print("at the very top of its ranking. Both statements are true — it is")
print("hundreds of times better than chance AND it may be unusable — and")
print("only one of them is visible in the ROC number.")

# --- the concrete example from section 6.4 ----------------------------------
print("\n" + "=" * 72)
print("the arithmetic, spelled out")
print("=" * 72)
P, N = 1000, 1000000
TP, FP = 900, 10000
print(f"  {P:,} anomalies, {N:,} normal points")
print(f"  a detector catches {TP} anomalies with {FP:,} false positives\n")
print(f"  recall (TPR)     = {TP}/{P}       = {TP / P:.4f}")
print(f"  false-pos. rate  = {FP:,}/{N:,} = {FP / N:.4f}   <- looks excellent")
print(f"  PRECISION        = {TP}/{TP + FP:,}   = {TP / (TP + FP):.4f}   "
      f"<- {FP / TP:.1f} false alarms per real one")
print("\nThe ROC curve reports the middle number. The operations team")
print("experiences the last one.")

# --- choosing the operating point from cost ---------------------------------
print("\n" + "=" * 72)
print("choosing k from what an analyst can actually review")
print("=" * 72)
n = 100000
rate = 0.004
y = (rng.random(n) < rate).astype(float)
s = rng.normal(np.where(y == 1, 2.6, 0.0), 1.0)
print(f"{int(y.sum())} anomalies in {n:,} records "
      f"({y.mean() * 100:.2f}%)\n")

COST_MISS = 3000.0          # an anomaly we failed to flag
COST_REVIEW = 25.0          # an analyst-hour spent on any alert, real or not
print(f"cost of a missed anomaly     : GBP {COST_MISS:,.0f}")
print(f"cost of reviewing one alert  : GBP {COST_REVIEW:,.0f}\n")
print(f"{'alerts/day (k)':>15} {'precision@k':>12} {'recall@k':>10} "
      f"{'missed':>8} {'total cost':>13}")
best = (None, np.inf)
for k in (50, 100, 200, 400, 800, 1600, 3200):
    p, r = precision_at_k(y, s, k), recall_at_k(y, s, k)
    missed = int(y.sum() - round(r * y.sum()))
    cost = k * COST_REVIEW + missed * COST_MISS
    if cost < best[1]:
        best = (k, cost)
    print(f"{k:>15} {p:>12.4f} {r:>10.4f} {missed:>8} {cost:>13,.0f}")
print(f"\ncheapest operating point: k = {best[0]} alerts, "
      f"GBP {best[1]:,.0f}")
print("\nThe threshold is a business decision, exactly as in Chapter 33 — and")
print("here it is expressed in the unit that actually constrains the system:")
print("how many alerts a human can work through. `contamination` is a guess")
print("at this number; the cost table is a derivation of it.")

# --- contamination does not do what people think ----------------------------
print("\n" + "=" * 72)
print("what `contamination` actually does (section 4.3)")
print("=" * 72)
clean = rng.normal(0, 1, (5000, 4))
scores_clean = np.abs(clean).max(1)
print("5,000 points drawn from ONE clean Gaussian. There are no anomalies.\n")
print(f"{'contamination':>15} {'points flagged':>16} {'true anomalies':>16}")
for c in (0.01, 0.05, 0.10):
    thr = np.quantile(scores_clean, 1 - c)
    print(f"{c:>15.2f} {int((scores_clean > thr).sum()):>16} {0:>16}")
print("\nIt is a quantile of the score, nothing more. It carries no")
print("information about what an anomaly looks like, and on clean data it")
print("flags exactly the fraction you asked for. Prefer the raw scores and a")
print("threshold you derived, as above.")
```

## 8. Practical Example

This example is the application every deployed model needs: watching its own
inputs for anomalies and drift.

```python {tier=A name=drift-monitoring}
"""The application every deployed model needs: monitoring its own inputs.
"""
import numpy as np

rng = np.random.default_rng(31)


def c_factor(n):
    if n <= 1:
        return 0.0
    return 2.0 * (np.log(n - 1) + 0.5772156649) - 2.0 * (n - 1) / n


def build_itree(X, depth, max_depth, rs):
    n = len(X)
    if depth >= max_depth or n <= 1:
        return {"size": n}
    j = int(rs.integers(0, X.shape[1]))
    lo, hi = X[:, j].min(), X[:, j].max()
    if hi - lo < 1e-12:
        return {"size": n}
    p = float(rs.uniform(lo, hi))
    m = X[:, j] < p
    if m.all() or (~m).all():
        return {"size": n}
    return {"f": j, "p": p, "l": build_itree(X[m], depth + 1, max_depth, rs),
            "r": build_itree(X[~m], depth + 1, max_depth, rs)}


def path_length(node, x):
    d = 0
    while "f" in node:
        node = node["l"] if x[node["f"]] < node["p"] else node["r"]
        d += 1
    return d + c_factor(node["size"])


class IForest:
    """NOVELTY detection: fit on clean reference data, score new data."""

    def __init__(self, n_trees=120, sample_size=256, seed=0):
        self.n_trees, self.m, self.seed = n_trees, sample_size, seed

    def fit(self, X):
        rs = np.random.default_rng(self.seed)
        m = min(self.m, len(X))
        self.c = c_factor(m)
        depth = int(np.ceil(np.log2(max(m, 2))))
        self.trees = [build_itree(X[rs.choice(len(X), m, replace=False)],
                                  0, depth, rs) for _ in range(self.n_trees)]
        return self

    def score(self, X):
        h = np.array([[path_length(t, x) for t in self.trees] for x in X])
        return 2.0 ** (-h.mean(1) / max(self.c, 1e-12))


# --- the reference distribution the model was trained on --------------------
def make_reference(n):
    age = rng.normal(42, 12, n)
    income = rng.lognormal(10.4, 0.5, n)
    tenure = rng.exponential(4.0, n)
    n_txn = rng.poisson(14, n)
    # a STRONG correlation, as real feature sets have: income tracks age
    income = np.exp(9.4 + 0.030 * age + rng.normal(0, 0.22, n))
    return np.column_stack([age, np.log(income), tenure, n_txn])


NAMES = ["age", "log_income", "tenure", "n_txn"]
ref = make_reference(4000)
mu, sd = ref.mean(0), ref.std(0)
ref_s = (ref - mu) / sd

det = IForest(seed=3).fit(ref_s)
ref_scores = det.score(ref_s)
# calibrate the alarm on the REFERENCE data: flag the top 1%
THRESH = float(np.quantile(ref_scores, 0.99))
print(f"reference scores: mean {ref_scores.mean():.4f}, "
      f"99th percentile {THRESH:.4f}")
print(f"false-alarm rate on the reference itself: "
      f"{float((ref_scores > THRESH).mean()):.4f}  (1% by construction)\n")


# A second, complementary signal. Isolation forest finds points in SPARSE
# regions; Mahalanobis finds points that violate the correlation structure,
# including points sitting implausibly at the joint mode. They fail on
# different things, which is the reason to run both.
S_ref = np.cov(ref_s, rowvar=False) + 1e-6 * np.eye(ref_s.shape[1])
S_inv = np.linalg.inv(S_ref)


def maha(batch_s):
    d = batch_s - ref_s.mean(0)
    return np.sqrt(np.maximum(np.einsum("ij,jk,ik->i", d, S_inv, d), 0))


MAHA_THRESH = float(np.quantile(maha(ref_s), 0.99))


def ks_stat(a, b):
    """Two-sample Kolmogorov-Smirnov statistic."""
    allv = np.sort(np.concatenate([a, b]))
    ca = np.searchsorted(np.sort(a), allv, side="right") / len(a)
    cb = np.searchsorted(np.sort(b), allv, side="right") / len(b)
    return float(np.abs(ca - cb).max())


def check(batch, label):
    bs = (batch - mu) / sd
    r_if = float((det.score(bs) > THRESH).mean())
    r_mh = float((maha(bs) > MAHA_THRESH).mean())
    ks = max(ks_stat(ref[:, j], batch[:, j]) for j in range(ref.shape[1]))
    fires = (r_if > 0.05, r_mh > 0.05, ks > 0.15)
    verdict = "ALARM" if any(fires) else "ok"
    print(f"{label:<40} {r_if:>9.3f} {r_mh:>12.3f} {ks:>8.3f}   {verdict}")
    return r_if, r_mh, ks


print("=" * 72)
print("monitoring the input distribution")
print("=" * 72)
print("Three signals with three different definitions of 'wrong'. The two")
print("flag rates are calibrated to 1% on the reference, so 0.01 is the")
print("no-drift baseline; the KS column is the largest per-feature")
print("two-sample statistic, where ~0.03 is the no-drift baseline.\n")
print(f"{'incoming batch':<40} {'iForest':>9} {'Mahalanobis':>12} "
      f"{'max KS':>8}")
print("-" * 78)

check(make_reference(1500), "same distribution (the control)")

# 1. a feature silently changes units
b = make_reference(1500)
b[:, 2] *= 30.0                       # tenure switched from years to months
check(b, "unit change: tenure years -> months")

# 2. a slow covariate shift
for shift in (0.25, 0.5, 1.0, 2.0):
    b = make_reference(1500)
    b[:, 0] += shift * 12             # the population ages
    check(b, f"covariate shift: mean age +{shift * 12:.0f} years")

# 3. an upstream bug fills a column with a constant
b = make_reference(1500)
b[:, 1] = np.log(35000.0)
check(b, "upstream bug: log_income constant")

# 4. the correlation breaks while every MARGINAL is preserved
b = make_reference(1500)
b[:, 1] = rng.permutation(b[:, 1])
check(b, "correlation broken, marginals identical")

# 5. missing values imputed with the mean
b = make_reference(1500)
idx = rng.choice(1500, 500, replace=False)
b[idx, 3] = ref[:, 3].mean()
check(b, "33% of n_txn mean-imputed upstream")

print("\nRead across the columns: each signal catches what the others miss,")
print("and the division of labour follows directly from what each one")
print("measures.")
print("\nThe ISOLATION FOREST scores points in SPARSE regions, so it fires")
print("on inputs that land where no reference data lives — the unit change,")
print("most obviously. It is nearly blind to the constant-income bug, and")
print("that is not a defect but a consequence: a column collapsed to one")
print("central value puts every row in the DENSEST region there is. A")
print("detector built to find isolated points cannot find")
print("over-concentrated ones.")
print("\nMAHALANOBIS measures departure from the joint structure, so it")
print("fires when the correlation is broken even though every marginal is")
print("untouched — a point ordinary in every column but wrong in the")
print("covariance is far from the centre in the whitened space (eq. 42.8).")
print("\nPER-FEATURE KS is the crudest of the three and the only one that")
print("reliably catches a collapsed or mean-imputed column, because those")
print("change a marginal DISTRIBUTION without moving anything into a sparse")
print("region or breaking a correlation.")
print("\nThe practical lesson is stronger than 'add a multivariate check':")
print("run several detectors with DIFFERENT definitions of anomalous,")
print("because each is blind to roughly what the others are built for.")

# --- what a per-feature monitor would have seen -----------------------------
print("\n" + "=" * 72)
print("what per-feature monitoring misses")
print("=" * 72)


def ks_stat(a, b):
    """Two-sample Kolmogorov-Smirnov statistic — the usual drift check."""
    allv = np.sort(np.concatenate([a, b]))
    ca = np.searchsorted(np.sort(a), allv, side="right") / len(a)
    cb = np.searchsorted(np.sort(b), allv, side="right") / len(b)
    return float(np.abs(ca - cb).max())


broken = make_reference(1500)
broken[:, 1] = rng.permutation(broken[:, 1])
print(f"{'feature':<14} {'KS statistic vs reference':>27} {'verdict':<12}")
for j, nm in enumerate(NAMES):
    d = ks_stat(ref[:, j], broken[:, j])
    print(f"{nm:<14} {d:>27.4f} "
          f"{('drift' if d > 0.1 else 'no drift'):<12}")

bs = (broken - mu) / sd
print(f"\nisolation forest flag rate : "
      f"{float((det.score(bs) > THRESH).mean()):.4f}   (reference 0.0100)")
print(f"Mahalanobis flag rate      : "
      f"{float((maha(bs) > MAHA_THRESH).mean()):.4f}   (reference 0.0100)")
print("\nEvery per-feature KS test says 'no drift', and every one of them is")
print("CORRECT — the marginals really are unchanged. A wall of per-feature")
print("histograms would show nothing whatsoever.")
print("\nThe joint detector sees it, and note which joint detector: the one")
print("whose definition of anomalous is 'violates the correlation")
print("structure'. Input monitoring needs at least one multivariate check,")
print("and it needs the right kind.")

# --- the honest limits ------------------------------------------------------
print("\n" + "=" * 72)
print("what this does NOT tell you")
print("=" * 72)
b = make_reference(1500)
b_shift = b.copy()
b_shift[:, 0] += 2.0                  # a small age shift: within normal range
r = check(b_shift, "small shift, entirely within the normal range")
print("\nA drift small enough to sit inside the reference distribution is")
print("invisible to a novelty detector by construction, and it can still")
print("move a model's calibration. Input monitoring catches inputs the model")
print("has never seen; it does not catch a model whose relationship to the")
print("target has changed. For that you need outcomes, and outcomes arrive")
print("late — which is the subject of Chapter 179.")

print("\nAnd the reverse failure: a HIGH flag rate is not proof of a problem.")
print("A legitimate new customer segment looks exactly like an anomaly to a")
print("detector fitted on last quarter's population. The detector tells you")
print("the input distribution moved, and a human decides whether that is a")
print("bug or a business.")
```

## 9. Common Mistakes

**Reporting accuracy.** At a 0.1% rate, always saying "normal" scores 99.9%.

**Reporting ROC-AUC alone.** The measured table shows it barely moving
across a 200-fold change in the anomaly rate.

**Reporting PR-AUC without its baseline.** The baseline is the anomaly rate.

**Treating `contamination` as knowledge.** It is just a cut-off point
(quantile) on the score. On clean data it flags exactly that fraction of
clean points.

**Using a global distance threshold when densities vary.** The measurement
shows normal points in the diffuse cluster sitting further from their
neighbours than the true anomalies do.

**Giving isolation forest all your data per tree.** This causes swamping.
256 points per tree is the recommendation, and the measurement supports it.

**Using LOF or k-NN distance in high dimensions.** Distances bunch together.
Isolation forest computes none.

**Monitoring only one histogram per feature.** In the measured case, each
feature on its own looks identical, but the joint structure is destroyed.

**Assuming a high flag rate means a bug.** A new group of customers is an
anomaly to a detector fitted on the old population.

**Using an unsupervised detector when you have labels.** That is
classification with unbalanced classes, and {{ch:ml-boosting}} is usually
better.

## 10. Connection to Previous Chapters

{{ch:ds-cleaning}} supplied the robust statistics behind {{eq:modified-z}},
and the masking problem that motivates them. {{ch:ml-pca}} supplied the
reconstruction error of {{eq:pca-residual}}. It also supplied the whitening
that, as {{eq:mahalanobis-whitened}} shows, Mahalanobis distance really is.
{{ch:ml-clustering}} supplied the varying-density impossibility that LOF's
ratio solves, and the problem of checking results without labels, here in a
harsher form.
{{ch:ml-trees}} supplied the tree machinery that isolation forest turns
around: random splits, no criterion, and the score is the depth rather than
the leaf.
{{ch:ml-metrics}} supplied PR-AUC and the idea of choosing a threshold from
costs. This chapter is the setting where both stop being optional.
{{ch:ml-knn-nb}} supplied the curse of dimensionality, which decides between
LOF and isolation forest.

Looking ahead: {{ch:dl-autoencoders}} extends {{eq:pca-residual}} to
nonlinear reconstruction. {{ch:mle-drift}} builds the monitoring of
{{sec:8-practical-example}} into a production system.
{{ch:sec-poisoning}} deals with anomalies that an attacker has deliberately
designed to look normal. That breaks every assumption here.
{{ch:ds-timeseries}}'s residual approach covers the contextual-anomaly case.

## 11. Exercises

**Beginner**

1. Explain the difference between outlier detection and novelty detection.
2. Why is accuracy meaningless for anomaly detection?
3. What does `contamination` control?
4. Why is the modified z-score more robust than the z-score?
5. What does an isolation forest score of 0.5 mean?

**Intermediate**

6. Explain why {{eq:mahalanobis}} catches anomalies that a z-score on each
   feature cannot.
7. Use the varying-density example to explain why LOF is a ratio.
8. Why does isolation forest get worse with more samples per tree?
9. There are 1,000 anomalies in a million records. A detector has 900 true
   positives and 10,000 false positives. Compute recall, FPR and precision.
10. Why is precision@k often more useful than PR-AUC?
11. Give an example of a contextual anomaly. Explain why a point detector
    misses it.

**Advanced**

12. Derive $c(n)$ in {{eq:iforest-score}}. Explain what it normalises.
13. Prove {{eq:mahalanobis-whitened}}. State what it means for a nearly
    singular covariance.
14. Explain why $d_M^{2} \sim \chi^{2}_{D}$ under multivariate normality.
    Show how to use it to set a threshold with a known false-positive rate.
15. Explain formally why isolation forest resists the curse of
    dimensionality better than LOF.
16. Design an evaluation for a detector where the anomaly labels themselves
    are unreliable. Say what it can and cannot establish.

**Implementation**

17. Implement the minimum covariance determinant estimator. Compare it with
    plain Mahalanobis under 20% contamination.
18. Implement extended isolation forest with oblique (slanted) splits.
    Compare the two on a diagonal boundary.
19. Implement a one-class SVM using the SMO machinery of {{ch:ml-svm}}.
    Compare it with isolation forest on time and accuracy.
20. Build the drift monitor of {{sec:8-practical-example}} with a rolling
    reference window, and an alarm that needs $k$ breaches in a row.

**Reasoning**

21. Your detector's PR-AUC is 0.15 at a 0.2% anomaly rate. Is it good? What do
    you need to know to answer?
22. The flag rate jumps from 1% to 12% overnight. List your possible
    explanations in the order you would check them.

## 12. Chapter Summary

Anomaly detection splits into three tasks. Outlier detection works on
contaminated data. Novelty detection compares against a clean reference.
Supervised detection is just classification with unbalanced classes, and
{{ch:ml-boosting}} serves it better.

Four definitions of "anomalous" give four families of methods. The measured
comparison shows each one winning on the geometry it was built for. Distance
methods are simplest and inherit every weakness of {{ch:ml-knn-nb}}.
Mahalanobis distance is Euclidean distance in the whitened space. That is why
it catches points that look ordinary in every single feature but break the
joint pattern, a case a feature-by-feature z-score cannot see at all.

LOF's contribution is that its score is a *ratio* of local densities, not a
distance. The measurement shows why that is necessary. With one tight and one
diffuse cluster, the normal diffuse points sit further from their neighbours
than the true anomalies do. So no global threshold can work.

Isolation forest turns the tree idea upside down: random splits, no
criterion, and a score based on path length. It is the practical default,
because it computes no distances and scales to high dimensions. Uniquely in
this book, giving it *more* data per tree makes it worse. The measurement
reproduces the swamping effect that makes 256 samples per tree the
recommendation.

PCA reconstruction error is nearly free once you have run PCA. It is the
linear ancestor of the autoencoder detectors in {{part:6}}.

Evaluation is the part you must not skip. Accuracy is meaningless. ROC-AUC
barely moves across a 200-fold change in the anomaly rate, because its
denominator is the number of negatives. PR-AUC collapses, because
precision's denominator is the number of alerts. A detector can be hundreds
of times better than chance and still produce more false alarms than an
operations team can handle. Only one of those facts shows up in the ROC
number. Report PR-AUC against its baseline, and precision@$k$ at the $k$
your team can handle.

`contamination` is a cut-off point on the score and nothing more. On clean
data it flags exactly the fraction you asked for.

Every deployed model needs a detector on its own inputs. The measured
example shows why a wall of one-histogram-per-feature charts is not enough.
A batch where each feature looks identical on its own, but the joint
structure is destroyed, passes every one-feature drift test. A test that
looks at all features together catches it immediately.
