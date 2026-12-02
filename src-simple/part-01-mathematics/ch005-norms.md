---
id: math-norms
number: 5
part: I
tier: focused
status: reviewed
requires: [math-vectors]
provides: [norm, cosine-similarity, unit-vector, euclidean-distance,
           manhattan-distance]
citations: [deisenroth2020]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. State the four axioms (basic rules) a norm must satisfy. Check whether a
   proposed function qualifies.
2. Compute the $L_1$, $L_2$ and $L_\infty$ norms of a vector. Describe the unit
   ball of each.
3. Explain why $L_1$ regularisation gives sparse solutions (many weights exactly
   zero) and $L_2$ does not, using the shapes of those unit balls.
4. Turn a norm into a distance. Say when a distance does *not* come from a norm.
5. Compute cosine similarity. Explain exactly what it throws away compared with
   the dot product.
6. Choose between Euclidean distance, cosine similarity and the dot product for
   a search task, and justify the choice.
7. Explain why cosine similarity and Euclidean distance agree on normalised
   vectors, and why vector databases take advantage of this.

## 2. Why This Matters

Once things are vectors, the next question is how to compare them. There is no
single right answer. "How similar are these two documents?" and "how far is this
prediction from the truth?" are both questions about distance. But they call for
different measures. Choose the wrong one and the system gets worse in ways that
are hard to trace back to the cause.

This choice appears all over this book. A loss function is a distance between
the prediction and the target. Whether you pick $L_1$ or $L_2$ changes how the
model treats outliers, the odd extreme values ({{ch:ml-metrics}}).
Regularisation is a penalty on the size of the weights. Whether you pick $L_1$
or $L_2$ decides whether you get a sparse model or just a small one
({{ch:dl-regularization}}). Retrieval, the search step, ranks documents by
similarity. Whether you pick cosine or dot product decides whether long
documents are always favoured ({{ch:emb-similarity}}). Gradient clipping puts a
cap on a norm ({{ch:dl-optimizers}}). Vector databases build their indexes
around one specific measure and cannot switch afterwards ({{ch:emb-vector-db}}).

None of these are random defaults to copy from a tutorial. Each one is a
decision about what "close" should mean. This chapter is where you learn to make
that decision on purpose.

## 3. Prerequisites

You need {{ch:math-vectors}} for vectors, dot products, and
{{eq:dot-geometric}}, which links the dot product to the angle between vectors.
You need {{ch:math-functions}} for absolute value and powers.

## 4. Intuitive Explanation

### 4.1 Size is not one thing

How big is the vector $[3, 4]\T$?

If it is a move on a map, the answer is 5. That is the straight-line distance,
by Pythagoras. If it is a trip through a city laid out on a grid, the answer is
7. You must walk three blocks, then four. If it is a set of measurements and you
care about the worst one, the answer is 4, the largest part.

All three answers are correct. They are the $L_2$, $L_1$ and $L_\infty$
{{term:norm}}s. Each is the right answer to a different question. There is no
single true "size". There is only a choice about what you are measuring.

In plain words: "how far is the shop?" has a different answer for a bird, a
taxi, and someone who only cares about the steepest hill.

### 4.2 The three that matter

{#tbl:norms caption="The three norms used throughout this book, on the example vector [3, −4]. Each answers a different question about size."}

| Norm | Formula | On $[3, -4]$ | Answers |
|---|---|---|---|
| $L_1$ (Manhattan) | $\sum_i \lvert x_i \rvert$ | $3 + 4 = 7$ | total magnitude across all components |
| $L_2$ (Euclidean) | $\sqrt{\sum_i x_i^{2}}$ | $\sqrt{9+16} = 5$ | straight-line length |
| $L_\infty$ (max) | $\max_i \lvert x_i \rvert$ | $4$ | the single largest component |

It is always true that
$\norm{\vec{x}}_\infty \le \norm{\vec{x}}_2 \le \norm{\vec{x}}_1$. The numbers
above show it: $4 \le 5 \le 7$.

The differences come from how each norm treats size that is *concentrated* in
one place. The vectors $[10, 0]\T$ and $[7.07, 7.07]\T$ have the same $L_2$ norm
of 10. But their $L_1$ norms are 10 and 14.14. So the $L_1$ norm prefers
concentration. It charges less when everything sits in one component. $L_2$ does
not care how the size is spread out. That one observation is the whole reason
$L_1$ regularisation gives sparse models. {{sec:6-mathematical-foundation}}
develops it properly.

In plain words: under the L1 norm, it is cheaper to put all your money in one pocket
than to split it between two.

### 4.3 Unit balls make the difference visible

The clearest way to see how norms differ is to draw every vector whose norm
equals 1. That set is called the **unit ball**.

```mermaid {#fig:unit-balls caption="Unit balls of the three norms in two dimensions. The corners of the L1 diamond lie exactly on the axes, which is where one coordinate is zero — the geometric origin of sparsity."}
graph TB
  subgraph L1["L1 : a diamond"]
    A1["corners at (±1,0) and (0,±1)<br/>— on the axes<br/>— pointed"]
  end
  subgraph L2["L2 : a circle"]
    A2["all directions equal<br/>— rotationally symmetric<br/>— smooth everywhere"]
  end
  subgraph LINF["L-infinity : a square"]
    A3["corners at (±1,±1)<br/>— off the axes<br/>— flat sides"]
  end
```

The $L_2$ ball is a circle. It is perfectly even, with no favourite direction.
The $L_1$ ball is a diamond whose corners sit *on the axes*. A corner on an axis
is a point where one coordinate is exactly zero. The $L_\infty$ ball is a square
whose corners sit *off* the axes, where all the coordinates are equally large.

Those corners are not decoration. Suppose you force a solution to stay inside a
ball, and push it as far as you can in some direction. You tend to end up at a
corner. For $L_1$, corners mean zeros. That is sparsity. It is a fact about
shapes, not about statistics.

### 4.4 Distance and similarity are different questions

A norm gives a distance: $d(\vec{x}, \vec{y}) = \norm{\vec{x} - \vec{y}}$. But
distance is not always what you want.

Take two documents about football. One is a 100-word match report. The other is
a 5000-word tactical analysis. Their embeddings point in nearly the same
direction. But the second document is far longer, so its vector is longer too.
The Euclidean distance between them is large. Yet in any sensible sense, they
are similar.

{{term:cosine-similarity}} answers the other question. It measures the angle
between the vectors and ignores their lengths completely:

$$
\cos\theta = \frac{\vec{x}\T\vec{y}}{\norm{\vec{x}}\,\norm{\vec{y}}}
$$ (eq:cosine-similarity)

The same direction gives 1. At right angles gives 0. Opposite directions give
$-1$. Length is divided out. Whether that helps depends entirely on whether
length carries information you care about. In embeddings it usually does not,
so cosine is usually the right default.

In plain words: cosine asks "are these two arrows pointing the same way?", not
"are they the same length?".

## 5. Formal Explanation

### 5.1 The axioms

A function $\norm{\cdot} : \R^{n} \to \R$ is a **norm** if, for all
$\vec{x}, \vec{y}$ and all scalars (single numbers) $c$:

$$
\norm{\vec{x}} \ge 0 \qquad\text{(non-negativity)}
$$ (eq:norm-nonneg)

$$
\norm{\vec{x}} = 0 \iff \vec{x} = \vec{0} \qquad\text{(definiteness)}
$$ (eq:norm-definite)

$$
\norm{c\vec{x}} = \lvert c \rvert\,\norm{\vec{x}} \qquad\text{(homogeneity)}
$$ (eq:norm-homogeneous)

$$
\norm{\vec{x} + \vec{y}} \le \norm{\vec{x}} + \norm{\vec{y}} \qquad\text{(triangle inequality)}
$$ (eq:norm-triangle)

These are exactly the properties "size" must have to behave sensibly. Sizes are
never negative. Only the zero vector has size zero. Homogeneity says that
doubling a vector doubles its size. The triangle inequality says a detour is
never shorter than going straight there.

> NOTE: A common near-miss is the *squared* $L_2$ norm, $\norm{\vec{x}}_2^{2}$.
> It is not a norm. It breaks homogeneity, because scaling by $c$ multiplies it
> by $c^{2}$. Even so, it is used all the time as a loss and as a penalty. It is
> smooth everywhere (unlike $\norm{\vec{x}}_2$, which has a sharp point at the
> origin), and it avoids a square root. When this book writes "the L2 penalty",
> it almost always means the squared norm. It says so where the difference
> matters.

### 5.2 The $L_p$ family

For $p \ge 1$:

$$
\norm{\vec{x}}_p = \left(\sum_{i=1}^{n} \lvert x_i \rvert^{p}\right)^{1/p}
$$ (eq:lp-norm)

$p = 1$ and $p = 2$ are the ones above. $L_\infty$ is the limit as p grows
without end:

$$
\norm{\vec{x}}_\infty = \lim_{p \to \infty}\norm{\vec{x}}_p = \max_i \lvert x_i \rvert
$$ (eq:linf-norm)

The limit is worth understanding, not just accepting. As $p$ grows, the largest
term takes over the sum so completely that the others hardly count. Taking the
$p$-th root then gives back exactly that largest term.

In plain words: raise a 4 and a 3 to a high power, and the 4 version is so much
bigger that the 3 version is a rounding error.

The $L_2$ norm links directly to {{ch:math-vectors}}:

$$
\norm{\vec{x}}_2 = \sqrt{\vec{x}\T\vec{x}}
$$ (eq:l2-from-dot)

That is why {{eq:dot-positive}}, the fact that a vector dotted with itself is
never negative, was worth stating there.

> WARNING: "$L_0$" is widely used to mean the number of nonzero entries. It is
> **not** a norm. It breaks homogeneity, because scaling a vector does not change
> how many entries are nonzero. It is also not convex (bowl-shaped). That is
> why minimising it is computationally hard, and why $L_1$ is used as a workable
> stand-in.

### 5.3 Matrix norms

Matrices have norms too. Two matter here.

The **Frobenius norm** treats the matrix as one long vector:

$$
\norm{\mat{A}}_F = \sqrt{\sum_{i,j} A_{ij}^{2}} = \sqrt{\tr(\mat{A}\T\mat{A})}
$$ (eq:frobenius)

The **spectral norm** is the largest factor by which the matrix can stretch any
vector:

$$
\norm{\mat{A}}_2 = \max_{\vec{x} \neq \vec{0}} \frac{\norm{\mat{A}\vec{x}}_2}{\norm{\vec{x}}_2}
$$ (eq:spectral-norm)

Weight decay penalises the Frobenius norm. The spectral norm controls how much a
layer can amplify its input. That is why it appears when studying exploding
gradients, training signals that grow out of control ({{ch:dl-initialization}}).
{{ch:math-eigen}} shows that the spectral norm is exactly the largest singular
value.

### 5.4 Distances and metrics

A **metric** is a distance function $d(\vec{x}, \vec{y})$ with four properties.
It is never negative. It is zero only when the two points are the same (called
the identity of indiscernibles: $d = 0$ iff the points coincide). It is
symmetric, so the distance from A to B equals the distance from B to A. And it
satisfies the triangle inequality.

Every norm gives a metric, through $d(\vec{x}, \vec{y}) = \norm{\vec{x} - \vec{y}}$.
The reverse is not true. There are perfectly good metrics that do not come from
any norm.

This matters in practice. **Cosine distance**, defined as $1 - \cos\theta$, is
*not* a metric. It breaks the triangle inequality. Some vector database index
structures rely on metric properties to guarantee correct results. So they
cannot use cosine distance directly. Instead they use the identity in
{{sec:6-mathematical-foundation}} to turn the problem into a Euclidean one
({{ch:emb-ann}}).

### 5.5 Normalisation

A {{term:unit-vector}} has norm 1. You can normalise any nonzero vector:

$$
\hat{\vec{x}} = \frac{\vec{x}}{\norm{\vec{x}}_2}
$$ (eq:normalise)

This throws away the size and keeps the direction. On normalised vectors,
{{eq:cosine-similarity}} becomes a plain dot product, because both lengths on
the bottom of the fraction are 1. This is the single most important practical
fact in this chapter. It is the reason retrieval systems normalise vectors when
they build the index.

## 6. Mathematical Foundation

### 6.1 Cosine and Euclidean distance are the same thing on the unit sphere

Take normalised $\vec{x}$ and $\vec{y}$. Expand the squared Euclidean distance:

$$
\norm{\vec{x} - \vec{y}}_2^{2}
  = (\vec{x} - \vec{y})\T(\vec{x} - \vec{y})
  = \vec{x}\T\vec{x} - 2\vec{x}\T\vec{y} + \vec{y}\T\vec{y}
$$

Both are unit vectors, so $\vec{x}\T\vec{x} = \vec{y}\T\vec{y} = 1$. And
because they are normalised, $\vec{x}\T\vec{y} = \cos\theta$. So:

$$
\norm{\vec{x} - \vec{y}}_2^{2} = 2 - 2\cos\theta
$$ (eq:cosine-euclidean)

Euclidean distance goes strictly down as cosine similarity goes up. **Ranking by
one gives exactly the same order as ranking by the other**, as long as the
vectors are normalised.

In plain words: once every arrow has length 1, "pointing the same way" and
"having tips close together" become the same question.

> IMPORTANT: {{eq:cosine-euclidean}} is why vector databases can offer "cosine
> similarity" while building a Euclidean index inside. They normalise each
> vector when it goes in, and then the two orderings match exactly. It also
> means something else. If your vectors are *not* normalised, choosing "cosine"
> or "L2" in a vector database changes your results, and the change can be
> large. People make this setting casually and then spend a week debugging it
> ({{ch:emb-vector-db}}).

### 6.2 Why $L_1$ gives sparsity

This is the most important argument in the chapter, and it is entirely about
shapes.

Suppose you minimise a loss $\Loss(\vec{w})$ with a budget on the size of
$\vec{w}$. The budget is either $\norm{\vec{w}}_1 \le t$ or
$\norm{\vec{w}}_2 \le t$. The best allowed solution is where the lowest contour
of $\Loss$ you can reach just touches the edge of the allowed region. (A
*contour* is a line joining points with equal loss, like a height line on a
hiking map.)

For $L_2$, that edge is a circle. It is smooth, with no special points. A
contour coming in from a typical direction touches it at a typical point. There,
both coordinates are usually nonzero. The solution is *small*, but not sparse.

For $L_1$, the edge is a diamond, with corners lying exactly on the axes. The
corners stick out. So a contour coming in from a typical direction is far more
likely to touch a corner than anywhere else. And at a corner, one coordinate is
exactly zero.

In plain words: drop a ball onto a diamond-shaped roof and it tends to come to
rest on a point. Drop it on a round dome and it can land anywhere.

To be concrete in two dimensions: the $L_1$ ball has four corners, at
$(\pm t, 0)$ and $(0, \pm t)$. Each one sets one coordinate to zero. In $n$
dimensions the effect gets stronger. The $L_1$ ball has $2n$ corners but $2^{n}$
faces. The low-dimensional faces, the ones where many coordinates are zero,
take up an outsized share of the directions a contour can arrive from.

This argument also explains why the effect needs a *sharp point*. Sparsity comes
from the corner. The corner exists because $\lvert x \rvert$ has a sharp point
at zero, where it cannot be differentiated. Any smooth penalty, including $L_2$,
gives coefficients that shrink towards zero without ever reaching it.

### 6.3 A worked comparison

Take $\vec{x} = [3, 4]\T$ and $\vec{y} = [6, 8]\T$. Note that
$\vec{y} = 2\vec{x}$, so they point in exactly the same direction.

**Norms.** $\norm{\vec{x}}_2 = 5$, $\norm{\vec{y}}_2 = 10$.

**Euclidean distance.** $\norm{\vec{x} - \vec{y}}_2 = \norm{[-3,-4]\T}_2 = 5$.
By this measure they are as far apart as $\vec{x}$ is from the origin.

**Dot product.** $3(6) + 4(8) = 18 + 32 = 50$.

**Cosine similarity.** $50 / (5 \times 10) = 1.0$. That is perfect similarity,
since they are parallel.

Three measures give three completely different verdicts about the same pair.
Suppose these were document embeddings. Euclidean distance would call them
different. The raw dot product would give a high score, but one you cannot
interpret on its own. Cosine would correctly say they are about the same thing,
at different lengths.

### 6.4 What each measure is blind to

{#tbl:similarity-choice caption="Choosing a similarity measure. The question is always what you want the measure to ignore."}

| Measure | Range | Sensitive to | Blind to | Use when |
|---|---|---|---|---|
| Dot product | $(-\infty, \infty)$ | direction and both magnitudes | nothing | magnitude carries real signal, e.g. learned attention scores |
| Cosine | $[-1, 1]$ | direction only | both magnitudes | comparing text embeddings of differing length |
| Euclidean | $[0, \infty)$ | absolute positions | nothing | coordinates are physically meaningful, e.g. clustering |
| Manhattan | $[0, \infty)$ | per-axis differences | interaction between axes | features are independent and equally scaled |

The question that keeps coming back is *what should this measure ignore?*
Cosine ignores size. That is a feature when size reflects document length. It
is a bug when size reflects how confident the model is.

## 7. Implementation

```python {tier=A name=norms-and-distances}
"""Norms, distances, and similarity — with the chapter's claims checked.

Includes the L1-versus-L2 sparsity effect, demonstrated rather than asserted.
"""
import numpy as np

x = np.array([3.0, -4.0])

print(f"{'norm':<14} {'value':>8}")
print(f"{'L1':<14} {np.linalg.norm(x, 1):>8.4f}")
print(f"{'L2':<14} {np.linalg.norm(x, 2):>8.4f}")
print(f"{'L-infinity':<14} {np.linalg.norm(x, np.inf):>8.4f}")
assert np.linalg.norm(x, np.inf) <= np.linalg.norm(x, 2) <= np.linalg.norm(x, 1)

# --- the norm axioms, checked on random vectors (eqs. 5.2-5.5) --------------
rng = np.random.default_rng(0)
for p in (1, 2, np.inf):
    for _ in range(500):
        a, b = rng.normal(size=6), rng.normal(size=6)
        c = rng.normal()
        assert np.linalg.norm(a, p) >= 0
        assert np.isclose(np.linalg.norm(c * a, p),
                          abs(c) * np.linalg.norm(a, p))            # homogeneity
        assert (np.linalg.norm(a + b, p)
                <= np.linalg.norm(a, p) + np.linalg.norm(b, p) + 1e-9)  # triangle
print("\nnorm axioms hold for p = 1, 2, inf on 1500 random cases")

# The squared L2 "norm" is not one: it fails homogeneity.
a = rng.normal(size=6)
print(f"||2a||^2 = {np.sum((2*a)**2):.4f} but 2*||a||^2 = {2*np.sum(a**2):.4f}"
      "  <- squared L2 is not a norm")

# --- concentration: why L1 and L2 disagree ----------------------------------
spread = np.array([7.071, 7.071])
concentrated = np.array([10.0, 0.0])
print(f"\n{'vector':<22} {'L1':>8} {'L2':>8}")
for name, v in (("spread [7.07, 7.07]", spread), ("concentrated [10, 0]", concentrated)):
    print(f"{name:<22} {np.linalg.norm(v,1):>8.3f} {np.linalg.norm(v,2):>8.3f}")
print("Equal L2, different L1: L1 charges less for concentrating magnitude.")

# --- eq. 5.11: cosine and Euclidean coincide on normalised vectors ----------
def cosine(a, b):
    return (a @ b) / (np.linalg.norm(a) * np.linalg.norm(b))


u, v = rng.normal(size=64), rng.normal(size=64)
un, vn = u / np.linalg.norm(u), v / np.linalg.norm(v)
lhs = np.linalg.norm(un - vn) ** 2
rhs = 2 - 2 * cosine(u, v)
print(f"\n||u_hat - v_hat||^2 = {lhs:.10f}")
print(f"2 - 2 cos(theta)    = {rhs:.10f}   <- eq. 5.11")
assert np.isclose(lhs, rhs)

# Consequently, ranking by one equals ranking by the other — but only once
# normalised.
docs = rng.normal(size=(200, 64))
q = rng.normal(size=64)
docs_n = docs / np.linalg.norm(docs, axis=1, keepdims=True)
q_n = q / np.linalg.norm(q)
rank_cos = np.argsort(-(docs_n @ q_n))
rank_l2 = np.argsort(np.linalg.norm(docs_n - q_n, axis=1))
assert np.array_equal(rank_cos, rank_l2)
print("normalised: cosine ranking == Euclidean ranking (identical order)")

rank_cos_raw = np.argsort(-(docs @ q / (np.linalg.norm(docs, axis=1) * np.linalg.norm(q))))
rank_dot_raw = np.argsort(-(docs @ q))
agree = np.mean(rank_cos_raw[:10] == rank_dot_raw[:10])
print(f"UNnormalised: cosine and dot-product top-10 agree on only "
      f"{agree:.0%} of positions")

# --- the three measures disagree about the same pair (section 6.3) ----------
a2, b2 = np.array([3.0, 4.0]), np.array([6.0, 8.0])
print(f"\nx = {a2}, y = {b2}  (y = 2x, so identical direction)")
print(f"  euclidean distance : {np.linalg.norm(a2 - b2):.3f}   <- 'far apart'")
print(f"  dot product        : {a2 @ b2:.3f}  <- large but uninterpretable")
print(f"  cosine similarity  : {cosine(a2, b2):.3f}   <- 'identical'")

# --- section 6.2: L1 produces sparsity, L2 does not -------------------------
# Fit y = Xw with a penalty, by plain gradient descent, and count exact zeros.
n, d = 200, 60
X = rng.normal(size=(n, d))
w_true = np.zeros(d)
w_true[:5] = [3.0, -2.0, 1.5, 4.0, -1.0]     # only 5 of 60 features matter
y = X @ w_true + 0.1 * rng.normal(size=n)


def fit(penalty, lam, steps=4000, lr=2e-3):
    w = np.zeros(d)
    for _ in range(steps):
        grad = X.T @ (X @ w - y) / n
        if penalty == "l2":
            w -= lr * (grad + 2 * lam * w)
        else:
            # Proximal step: gradient on the loss, then soft-threshold. The
            # threshold is what can set a coefficient to EXACTLY zero; a plain
            # subgradient step only ever approaches zero.
            w -= lr * grad
            w = np.sign(w) * np.maximum(np.abs(w) - lr * lam, 0.0)
    return w


for penalty, lam in (("l2", 0.05), ("l1", 0.30)):
    w = fit(penalty, lam)
    exact_zeros = int(np.sum(np.abs(w) == 0.0))
    tiny = int(np.sum(np.abs(w) < 1e-3))
    print(f"\n{penalty.upper()} penalty: {exact_zeros}/{d} coefficients are "
          f"EXACTLY zero, {tiny}/{d} are below 1e-3")
    print(f"  recovered first 5 (true {w_true[:5]}):")
    print(f"  {np.round(w[:5], 3)}")

print("\nL2 shrinks every coefficient toward zero without reaching it;")
print("L1 sets most of them to exactly zero. The difference is the corner")
print("on the L1 ball, and it is why L1 is used for feature selection.")
```

## 8. Practical Example

Choosing a similarity measure for a retrieval system is a real decision with a
result you can measure. The way it fails is subtle. The system still works, but
it keeps preferring the wrong documents.

```python {tier=A name=retrieval-measure-choice}
"""How the choice of similarity measure changes retrieval results.

Documents differ in length, which shows up as embedding magnitude. Cosine
ignores that; the raw dot product does not.
"""
import numpy as np

rng = np.random.default_rng(3)

# Two topics as directions, plus a length factor that scales the magnitude.
topic_a = np.array([1.0, 0.2, 0.0, 0.1]); topic_a /= np.linalg.norm(topic_a)
topic_b = np.array([0.0, 0.1, 1.0, 0.2]); topic_b /= np.linalg.norm(topic_b)

corpus = [
    ("short, exactly on topic A",   topic_a, 1.0),
    ("long, exactly on topic A",    topic_a, 4.0),
    ("short, mostly topic A",       0.85 * topic_a + 0.15 * topic_b, 1.0),
    ("very long, topic B",          topic_b, 6.0),
    ("medium, topic B",             topic_b, 2.5),
]
names = [c[0] for c in corpus]
D = np.stack([length * (v / np.linalg.norm(v)) for _, v, length in corpus])

query = topic_a.copy()

dot = D @ query
cos = dot / (np.linalg.norm(D, axis=1) * np.linalg.norm(query))
euc = np.linalg.norm(D - query, axis=1)

print(f"{'document':<28} {'|d|':>6} {'dot':>7} {'cos':>7} {'euclid':>8}")
for i, name in enumerate(names):
    print(f"{name:<28} {np.linalg.norm(D[i]):>6.2f} {dot[i]:>7.3f} "
          f"{cos[i]:>7.3f} {euc[i]:>8.3f}")

print("\nTop result by each measure:")
print(f"  dot product : {names[int(np.argmax(dot))]}")
print(f"  cosine      : {names[int(np.argmax(cos))]}")
print(f"  euclidean   : {names[int(np.argmin(euc))]}")

print("\nThe dot product ranks the LONG topic-B document above the short")
print("topic-A one purely because it is longer. Cosine gets it right.")
print("Euclidean prefers the short document because the query is short —")
print("it is measuring length agreement as well as topical agreement.")
```

> PRODUCTION TIP: Normalise embeddings once, when you build the index, and store
> the normalised vectors. Then a plain dot product gives you cosine behaviour.
> That is faster than cosine, because the division disappears. And by
> {{eq:cosine-euclidean}}, the Euclidean index gives the same ordering. If you
> decide this after a collection of documents has been indexed, you must
> re-embed everything. So it is worth getting right at the start
> ({{ch:emb-vector-db}}).

## 9. Common Mistakes

**Calling the squared $L_2$ norm a norm.** It fails homogeneity. It is still the
right thing to minimise in most cases, because it is smooth at the origin and
avoids a square root. But the difference matters when you are checking whether a
theorem applies.

**Assuming cosine distance is a metric.** $1 - \cos\theta$ breaks the triangle
inequality. Index structures with metric guarantees cannot use it directly.

**Comparing cosine similarities across differently-scaled feature spaces.** A
cosine of 0.8 in one embedding space cannot be compared with 0.8 in another. The
number has no absolute meaning. Only the ordering within one space does. In
plain words: it is like comparing marks from two different exams.

**Mixing normalised and unnormalised vectors in one index.** The comparison
becomes meaningless, and no error appears. Normalise everything or nothing.

**Using $L_1$ regularisation with a plain subgradient step and expecting
sparsity.** A subgradient step gets close to zero without reaching it. Only a
proximal or soft-thresholding step (one that snaps small values to exactly zero)
gives exact zeros. That is why the code in {{sec:7-implementation}} uses
soft-thresholding. It is also why a naive $L_1$ implementation seems not to
work.

**Using Euclidean distance on high-dimensional embeddings without
normalising.** In many dimensions, distances bunch together
({{ch:math-vectors}}), and the unnormalised sizes take over. Normalise first.

**Forgetting that norms treat every feature's units at face value.** A feature
measured in metres and one measured in millimetres count very differently in any
$L_p$ norm. Standardise (put all features on a common scale) before measuring
distance ({{ch:math-covariance}}).

## 10. Connection to Previous Chapters

{{ch:math-vectors}} defined the dot product and proved {{eq:dot-geometric}}.
This chapter uses both. It defines $\norm{\vec{x}}_2$ from the dot product in
{{eq:l2-from-dot}}, and it builds cosine similarity from the angle formula. The
Cauchy-Schwarz inequality proved there is what guarantees that cosine lies in
$[-1, 1]$. {{ch:math-matrices}} supplied the matrices whose norms
{{sec:5-formal-explanation}} measures.

Looking forward: {{ch:math-eigen}} shows that the spectral norm is the largest
singular value, and that the Frobenius norm is the square root of the sum of the
squares of all of them. {{ch:math-optimization}} uses norms as regularisation
penalties and derives the sparsity result properly. {{ch:math-covariance}}
standardises features so that distances become comparable.

Beyond Part I: {{ch:ml-metrics}} chooses between $L_1$ and $L_2$ losses.
{{ch:dl-regularization}} applies weight decay. {{ch:dl-optimizers}} clips
gradient norms. {{ch:emb-similarity}} and {{ch:emb-vector-db}} are this chapter
applied at large scale. {{ch:emb-ann}} depends on the metric properties
discussed in {{sec:5-formal-explanation}}.

## 11. Exercises

**Beginner**

1. Compute the $L_1$, $L_2$ and $L_\infty$ norms of $[1, -2, 3, -4]\T$.
2. Normalise $[3, 4]\T$ and confirm that the result has norm 1.
3. Compute the cosine similarity between $[1, 0]\T$ and $[1, 1]\T$.
4. Compute the Euclidean and Manhattan distances between $[1, 2, 3]\T$ and
   $[4, 6, 3]\T$.
5. Which of $[5, 0, 0]\T$ and $[3, 3, 3]\T$ has the larger $L_1$ norm? Which
   has the larger $L_2$ norm?

**Intermediate**

6. Check that $\norm{\vec{x}}_\infty \le \norm{\vec{x}}_2 \le \norm{\vec{x}}_1$
   for $[2, -3, 6]\T$. Explain why this ordering always holds.
7. Show that the squared $L_2$ norm breaks {{eq:norm-homogeneous}}.
8. Two embeddings have cosine similarity 0.95 but Euclidean distance 12. What
   does that tell you about their sizes?
9. Check {{eq:cosine-euclidean}} with numbers, on a pair of normalised vectors
   you choose.
10. Explain why "$L_0$" is not a norm, and why $L_1$ is used in its place.

**Advanced**

11. Prove the triangle inequality for $L_1$ directly from the triangle
    inequality for absolute values.
12. Prove {{eq:linf-norm}}: that $\lim_{p\to\infty}\norm{\vec{x}}_p =
    \max_i \lvert x_i \rvert$.
13. Give three vectors that show cosine distance breaking the triangle
    inequality.
14. Show that $\norm{\mat{A}}_F^{2} = \tr(\mat{A}\T\mat{A})$.
15. Explain why the corners of the $L_1$ ball lie on the axes while the corners
    of the $L_\infty$ ball do not. Link this to why $L_\infty$ regularisation
    pushes coefficients towards *equal* sizes rather than towards zeros.

**Implementation**

16. Implement all three norms without `np.linalg.norm`, and check your versions
    against it.
17. Write `similarity_report(a, b)` that returns the dot product, cosine,
    Euclidean and Manhattan values. Use it on pairs where the measures disagree.
18. Repeat the sparsity experiment in {{sec:7-implementation}}. Try a range of
    $\lambda$ for both penalties, and plot the number of exact zeros against
    $\lambda$.
19. Build a toy index of 5,000 documents. Measure how often the top result
    differs between normalised and unnormalised dot-product retrieval. Show how
    this depends on how widely the document lengths vary.

**Reasoning**

20. A recommender uses cosine similarity between users' preference vectors. A
    colleague suggests switching to Euclidean distance. What changes? Who gains
    and who loses?
21. Weight decay penalises $\norm{\vec{w}}_2^{2}$ rather than
    $\norm{\vec{w}}_1$. Sparse models are smaller and faster. So why is $L_2$
    the standard choice in deep learning?

## 12. Chapter Summary

A norm measures the size of a vector. It must satisfy four axioms:
non-negativity, definiteness, homogeneity, and the triangle inequality. The
squared $L_2$ norm fails homogeneity, so it is not a norm. Even so, it is
usually the right thing to optimise.

Three norms do most of the work. $L_1$ adds up absolute values, and it charges
less for packing the size into a few components. $L_2$ is straight-line length.
It is computed from the dot product, and it looks the same in every direction.
$L_\infty$ takes the largest component. They always come in the order
$\norm{\vec{x}}_\infty \le \norm{\vec{x}}_2 \le \norm{\vec{x}}_1$.

The unit balls make the differences visible. The $L_1$ ball is a diamond whose
corners sit on the axes. A corner on an axis is a point with a zero coordinate.
That shape, and in particular the sharp point of $\lvert x \rvert$ at zero, is
why $L_1$ regularisation gives coefficients that are exactly zero, while $L_2$
only shrinks them.

Every norm gives a distance, but not every distance comes from a norm. Cosine
distance is not a metric, and that limits how vector indexes can use it.

Cosine similarity divides out both sizes and measures only the angle. That
makes it the right default for embeddings, where size reflects document length
rather than relevance. On normalised vectors, cosine similarity is just a dot
product, and ranking by cosine gives the same order as ranking by Euclidean
distance. That is why retrieval systems normalise once, when they build the
index, and then use whichever measure is faster.
