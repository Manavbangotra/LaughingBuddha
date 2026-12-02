---
id: ml-what-it-is
number: 31
part: IV
tier: focused
status: reviewed
requires: [ds-leakage, math-optimization]
provides: [supervised-learning, unsupervised-learning, self-supervised-learning,
           generalisation, inductive-bias-ml, no-free-lunch]
citations: [breiman2001cultures, pedregosa2011]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Say what machine learning is: estimating a function from examples, instead
   of writing the rules yourself.
2. Tell apart supervised, unsupervised, self-supervised and reinforcement
   learning. Say which one a given problem needs.
3. Explain what a hypothesis space is. Explain why choosing a model means
   choosing which answers you can reach at all.
4. State the no-free-lunch result. Explain what it does and does not mean.
5. Explain why generalisation — doing well on new data — is the only real goal.
   Explain why training error tells you almost nothing about it.
6. Explain the difference between parametric and non-parametric models, and
   what it means for how much data you need.
7. Describe the "two cultures" of statistical modelling and what separates
   them.

## 2. Why This Matters

There are a great many machine learning algorithms. But the idea behind them
is small. It is worth learning that one idea first, instead of memorising a
long list of methods.

The idea: **instead of writing rules, you supply examples and let an
optimisation procedure find a function that fits them.** An *optimisation
procedure* is just a method that keeps adjusting numbers until some score is as
good as it can get. Everything else — trees, boosting, transformers — is a
choice about two things: which kinds of function are allowed, and how the
search for the best one is carried out.

Two consequences of this idea earn a whole chapter before any algorithm.

**Choosing a model family means choosing an assumption.** A linear model can
only draw flat planes. A tree can only draw steps that run along the axes
(*axis-aligned* steps, like the edges of a grid). So before you have seen any
data, that choice has already ruled out most possible answers. If you know what
each family assumes, picking a model becomes reasoning instead of trial and
error. That is also why the no-free-lunch result in
{{sec:6-mathematical-foundation}} deserves to be taken seriously, not treated
as a curiosity.

**Generalisation is the only goal, and you cannot see it directly.**
*Generalisation* means how well the model does on new data it has never seen.
You can measure the error on your training data exactly, but it tells you very
little. Everything about how to design validation in {{ch:ds-leakage}}, and
everything about regularisation in this part, exists for one reason. The number
that matters has to be estimated. You cannot simply compute it.

In plain words: a student who has memorised last year's exam answers scores
perfectly on last year's exam. That tells you nothing about this year's.

## 3. Prerequisites

You need {{ch:math-optimization}} for gradient descent and for the idea of
learning as "make the loss as small as possible". You need {{ch:ds-leakage}}
for validation, and for why getting an honest estimate of generalisation takes
care. {{ch:math-inference}} gives the statistics that the bias-variance
decomposition grew out of.

## 4. Intuitive Explanation

### 4.1 Rules versus examples

In ordinary programming, you write the rule yourself:

```text
  rules  +  data   ──▶  answers          (programming)
  data   +  answers ──▶  rules           (machine learning)
```

Machine learning, the second line, is worth using exactly when the rule is
easier to *show* than to *state*. Nobody can write down the rule that tells a
photo of a cat from a photo of a dog. But anybody can supply ten thousand
labelled examples.

This gives you an honest test for whether a problem needs machine learning:
**if you can write the rule, write the rule.** A learned model has real costs.
It is harder to debug. It is harder to guarantee. It needs monitoring once it
is running ({{ch:mle-drift}}). And it will be wrong in ways a rule would not
be. It earns its place only when the rule is unknown, or too complex to keep up
to date.

In plain words: you would not train a model to decide whether a number is even.
You would write one line of code.

### 4.2 The paradigms

The main kinds of learning differ in what help, or *supervision*, the data
gives you. A *label* is the right answer attached to an example — "spam" or
"not spam", a house price, a diagnosis.

{#tbl:paradigms caption="Learning paradigms by what supervision is available. Self-supervised learning is the one that changed everything, because it turns unlabelled data into labelled data."}

| Paradigm | Data | Goal | Example |
|---|---|---|---|
| Supervised | inputs with labels | predict the label | churn, price, diagnosis |
| Unsupervised | inputs only | find structure | segmentation, compression |
| Self-supervised | inputs only | predict part from the rest | language modelling |
| Semi-supervised | few labels, many inputs | exploit the unlabelled | rare-label problems |
| Reinforcement | actions and rewards | choose actions | control, game playing |

{{term:self-supervised-learning}} deserves special attention. It is the reason
the last decade of AI happened. Labels are scarce and expensive, because people
have to write them. Raw text and images, on the other hand, are effectively
unlimited. The trick is to hide part of an input and ask the model to predict
it from the rest. For example, hide the next word of a sentence and predict it.
That creates a supervised task out of unlabelled data. The right answer was in
the data all along.

The internal *representations* — the model's learned way of describing its
input — that come out of this task turn out to be useful for other tasks, ones
you *do* have labels for ({{ch:fm-pretraining}}). Everything from {{part:7}}
onward rests on this idea.

### 4.3 The hypothesis space

A model family is a set of functions. This set is called the *hypothesis
space*: every function the model could possibly end up being. Fitting the model
means searching that set for the one function that makes the loss smallest.
(The *loss* is the score that measures how wrong the model is.)

```text
   all possible functions
   ┌──────────────────────────────────────────────┐
   │   ┌─────────────┐                            │
   │   │  linear     │   ┌──────────────────┐     │
   │   │  models     │   │ depth-3 trees    │     │
   │   └─────────────┘   └──────────────────┘     │
   │                                    ★ truth   │
   └──────────────────────────────────────────────┘
```

If the truth lies outside the family, no amount of data will reach it. That is
{{term:underfitting}}. It comes from the choice of family, not from how well you
did the fitting. On the other hand, if the family is big enough to contain
functions that fit the random noise in your data, the search may find one of
them. That is {{term:overfitting}}.

In plain words: if you only own a ruler, you cannot draw a circle, however
carefully you work. If you own every shape stencil ever made, you may pick one
that matches your smudges instead of the real outline.

This is why "which model should I use?" has no general answer. It is really a
question about which assumption is right for your data.

### 4.4 Parametric and non-parametric

A **parametric** model has a fixed number of *parameters* — the adjustable
numbers the model learns — chosen in advance. Linear regression on ten features
has eleven: one weight per feature plus one constant. That stays true whether
you give it a hundred rows or a billion. It cannot represent more complexity
than that budget allows. And it does not need more data to stay stable.

A **{{term:non-parametric}}** model is different: its complexity grows with the
data. k-nearest neighbours keeps the whole training set and looks up the
closest examples. A decision tree grows more leaves as it sees more data. These
models make weaker assumptions. In return, they need more data before those
weak assumptions pay off.

This trade-off is the bias-variance trade-off of {{ch:ml-metrics}} in disguise.
Parametric models are *biased* (they may be systematically wrong) but stable.
Non-parametric models are flexible but *unstable* — their answers can swing a
lot when the data changes a little.

## 5. Formal Explanation

### 5.1 The supervised setup

Here is the same idea written precisely. You are given data
$\Data = \{(\vec{x}_i, y_i)\}_{i=1}^{N}$. Each pair is an input and its label.
The pairs are drawn *i.i.d.* — independently, each from the same source — from
an unknown joint distribution $p(\vec{x}, y)$. (A *distribution* describes how
likely each input-label combination is.) Your job is to find $f$ that minimises
the **expected risk**, the average loss over all the data the world could ever
give you:

$$
R(f) = \E_{(\vec{x}, y) \sim p}\big[\ell(f(\vec{x}), y)\big]
$$ (eq:expected-risk)

You cannot compute {{eq:expected-risk}}, because $p$ is unknown. You never see
the whole world, only your sample. What you *can* compute is the **empirical
risk** — the average loss on the sample you actually have:

$$
\hat{R}(f) = \frac{1}{N}\sum_{i=1}^{N}\ell(f(\vec{x}_i), y_i)
$$ (eq:empirical-risk)

Empirical risk minimisation chooses $\hat{f} = \argmin_{f \in \mathcal{F}}
\hat{R}(f)$ over a hypothesis space $\mathcal{F}$. In plain words: out of all
the functions you allow, pick the one with the smallest average loss on your
data.

The whole subject lives in the gap between {{eq:expected-risk}} and
{{eq:empirical-risk}}:

$$
R(\hat{f}) = \underbrace{\hat{R}(\hat{f})}_{\text{measurable}}
  + \underbrace{\big(R(\hat{f}) - \hat{R}(\hat{f})\big)}_{\text{generalisation gap}}
$$ (eq:risk-decomposition)

This says: the true error equals the error you can measure, plus a gap you
cannot see. Making the first term small without controlling the second is
exactly what overfitting is. Three common tools — limiting the hypothesis
space $\mathcal{F}$, penalising complexity, and stopping training early — are all ways of
keeping the second term small. Each one costs you a little on the first term.

> IMPORTANT: The i.i.d. assumption in {{eq:expected-risk}} carries a huge
> amount of weight, and it often fails. It fails when the data has a time order
> ({{ch:ds-timeseries}}). It fails when the same people or things appear many
> times ({{ch:ds-leakage}}). And it fails when the model's own outputs feed back
> into the data it later sees ({{ch:ds-recsys}}). When it fails, the empirical
> risk on your validation set is no longer an estimate of the expected risk. No
> amount of careful optimisation can repair that.

### 5.2 The three components of a learning algorithm

Every method in this part is defined by three choices. They are usually left
unsaid, so it helps to name them:

**Representation** — the hypothesis space $\mathcal{F}$: which functions are allowed. Linear
functions, axis-aligned partitions, sums of trees, neural networks.

**Evaluation** — the loss $\ell$: how you score a wrong answer. Squared error,
cross-entropy, hinge loss, impurity reduction.

**Optimisation** — how you search the space. Closed form (solve an equation
directly), gradient descent, greedy recursion, quadratic programming.

Two algorithms that differ in only one of the three are closer relatives than
they look. Linear and logistic regression share their representation and
their optimisation. They differ only in the loss.

### 5.3 The no-free-lunch result

**No free lunch.** Average over every possible target function, each one
counted equally. Then every learning algorithm has the same expected error on
points outside its training set.

The argument is about counting. Take a yes/no target over a finite set of
possible inputs. Among "all possible functions", every way of labelling the
unseen points appears equally often. Suppose an algorithm predicts a 1 for
some unseen point. For every function where that is right, there is a matching
function where it is wrong. Averaged over all of them, performance is pure
chance — the same as flipping a coin.

What this does **not** mean is that all algorithms are equally good in
practice. It means that any algorithm's advantage comes from one fact. Real
problems are not drawn evenly from all possible functions. They are smooth, or
sparse (only a few things matter), or hierarchical, or constant within small
regions.

In plain words: no single key opens every lock. A key is useful because the
locks you actually meet are of a certain kind.

> IMPORTANT: The practical lesson is that **an algorithm's assumptions are its
> value**. A method that assumed nothing would be useless. The question is never
> "which algorithm is best?" but "which assumption fits this data?". This whole
> part is a catalogue of assumptions and the situations that suit them.

### 5.4 Two cultures

{{cite:breiman2001cultures}} described two approaches to modelling. The split
still explains most disagreements about machine learning today.

**Data modelling** assumes that some random process of a known form produced
the data — say, a straight-line relationship plus bell-shaped (Gaussian) noise.
You fit the process's parameters and then interpret them. You judge the model by
how well it fits and by whether its assumptions hold. The output is
*understanding*.

**Algorithmic modelling** treats the real mechanism as unknown, and perhaps
unknowable. You use whatever kind of function predicts well, and you judge it
by predictive accuracy alone. The output is a *prediction*.

Neither is right in general. They answer different questions. If you need to
know whether a treatment *causes* an outcome, accuracy is not the test
({{ch:ds-causation}}). If you need to send a support ticket to the right team,
being able to explain the model is nice but not essential. Most confusion about
"explainable AI" comes from the two cultures talking past each other.
{{ch:rai-interpretability}} returns to this.

## 6. Mathematical Foundation

### 6.1 Why training error is nearly uninformative

Picture a model that simply memorises. It stores every training pair. When it
sees an input it has stored, it returns the stored label. Otherwise it guesses.
Its training error is exactly zero. Its expected error on new data is chance.

That is the extreme case of something that happens in general. Suppose your
hypothesis space contains $M$ functions and your training set has $N$ points.
A standard argument (called *uniform convergence*) gives a limit on the
generalisation gap. With probability $1-\delta$ — that is, almost certainly,
when delta is small — the gap is at most:

$$
R(\hat{f}) \le \hat{R}(\hat{f}) + \sqrt{\frac{\log M + \log(1/\delta)}{2N}}
$$ (eq:generalisation-bound)

There are two things to read from this. First, the gap shrinks as
$\sqrt{1/N}$. That is the same rate as every standard error in
{{ch:math-inference}}, and for the same reason: four times the data halves the
gap. Second, the gap grows with $\log M$. A richer hypothesis space costs you in
the bound. That is the formal version of "more capacity needs more data".

> MATH NOTE: {{eq:generalisation-bound}} is far too loose to use for real
> numbers. For realistic model families it gives bounds above 1, which is
> useless for an error rate that cannot exceed 1. Its value is in its *shape*.
> It says the gap depends on capacity and sample size in a specific way, and
> regularisation works by changing that. Modern deep networks break the spirit
> of this bound completely. They have enough capacity to memorise their
> training sets, yet they still generalise. Explaining why is an open problem
> ({{ch:res-scaling}}).

### 6.2 The counting argument behind no free lunch

Let the input space be finite, with $|\mathcal{X}| = n$ points. The algorithm
has seen $m$ of them. The remaining points are unseen. There are $2^{n-m}$
possible ways to label the unseen points, because each one can be 0 or 1. All of
these labellings are equally represented in "all possible functions".

Now take any fixed algorithm $A$ that makes predictions on the unseen points.
Pick any one unseen point. Of those $2^{n-m}$ functions, exactly half agree with
$A$ on that point and half disagree. So, averaged over all target functions,
$A$'s accuracy off the training set is exactly $1/2$. This is true no matter
what $A$ does.

Since this holds for every $A$, all algorithms tie.

The way out is that real problems do not come from an even average over all
functions. Real targets sit almost entirely in the smooth, structured,
compressible corner of the space of functions. Algorithms that assume that
corner do well.

### 6.3 What a bound on capacity buys

You can rearrange {{eq:generalisation-bound}} to answer a practical question:
how many examples do you need for the gap to be at most $\epsilon$?

$$
N \ge \frac{\log M + \log(1/\delta)}{2\epsilon^{2}}
$$ (eq:sample-complexity)

The $1/\epsilon^{2}$ part is familiar from {{ch:math-inference}}. If you want
the gap half as big, you need four times the data. The $\log M$ part says that
doubling the size of the hypothesis space only adds a fixed amount of extra
data. It does not double the data. That is why very large model families are
not automatically hopeless.

In plain words: the logarithm grows very slowly. Going from a thousand
candidate functions to a million only doubles log M, so it does not take
anything like a thousand times more data.

## 7. Implementation

The listing below measures the ideas of this chapter directly. It builds a
memoriser and shows zero training error with chance test accuracy. It fits two
small hypothesis spaces to four target shapes. It checks no free lunch by
listing every possible target function. And it prints the sample sizes that
{{eq:sample-complexity}} predicts.

```python {tier=A name=hypothesis-spaces}
"""Hypothesis spaces, the memorisation baseline, and no free lunch — measured.
"""
import numpy as np

rng = np.random.default_rng(0)

# --- section 6.1: training error is nearly uninformative --------------------
print("=" * 72)
print("a memoriser: zero training error, chance generalisation")
print("=" * 72)


class Memoriser:
    """Stores every training pair; guesses on anything unseen."""

    def fit(self, X, y):
        self.table = {tuple(np.round(row, 6)): label
                      for row, label in zip(X, y)}
        self.default = int(round(y.mean()))
        return self

    def predict(self, X):
        return np.array([self.table.get(tuple(np.round(r, 6)), self.default)
                         for r in X])


n, d = 400, 8
X = rng.normal(size=(n, d))
y = (rng.random(n) < 0.5).astype(int)         # a coin flip: NO signal

split = n // 2
m = Memoriser().fit(X[:split], y[:split])
print(f"training accuracy : {(m.predict(X[:split]) == y[:split]).mean():.4f}")
print(f"test accuracy     : {(m.predict(X[split:]) == y[split:]).mean():.4f}")
print("Perfect on data it has seen, chance on data it has not. Training")
print("error alone cannot distinguish learning from memorising.")

# --- section 4.3: the hypothesis space decides what is reachable ------------
print("\n" + "=" * 72)
print("a model can only find what its hypothesis space contains")
print("=" * 72)

x = np.linspace(-3, 3, 600)
targets = {
    "linear":     2 * x + 1,
    "quadratic":  x ** 2,
    "step":       np.where(x > 0, 3.0, -1.0),
    "sinusoid":   3 * np.sin(2 * x),
}


def fit_poly(x, y, degree):
    A = np.vander(x, degree + 1)
    beta, *_ = np.linalg.lstsq(A, y, rcond=None)
    return A @ beta


def fit_stumps(x, y, n_splits=8):
    """A depth-limited axis-aligned partition — a tiny 'tree' hypothesis space."""
    edges = np.quantile(x, np.linspace(0, 1, n_splits + 1))
    out = np.empty_like(y)
    for i in range(n_splits):
        m_ = (x >= edges[i]) & (x <= edges[i + 1])
        if m_.any():
            out[m_] = y[m_].mean()
    return out


print(f"{'target':<12} {'linear model R2':>17} {'8-region steps R2':>19}")
for name, y_t in targets.items():
    def r2(pred):
        return 1 - np.sum((y_t - pred) ** 2) / np.sum((y_t - y_t.mean()) ** 2)
    print(f"{name:<12} {r2(fit_poly(x, y_t, 1)):>17.4f} "
          f"{r2(fit_stumps(x, y_t)):>19.4f}")

print("\nThe linear space contains the linear target exactly (R2 = 1) and is")
print("worthless on the quadratic (R2 = 0.0000 — a symmetric target has zero")
print("linear component, so the best line is the mean). Note that the line")
print("still scores 0.75 on the step: a wrong hypothesis space is usually not")
print("zero-skill, which is exactly what makes underfitting hard to notice.")

# --- section 6.2: no free lunch, by enumeration -----------------------------
print("\n" + "=" * 72)
print("no free lunch, verified by enumerating every target function")
print("=" * 72)

n_points, n_seen = 12, 6
seen, unseen = np.arange(n_seen), np.arange(n_seen, n_points)

algorithms = {
    "always 0":        lambda tr_y, k: np.zeros(k, dtype=int),
    "always 1":        lambda tr_y, k: np.ones(k, dtype=int),
    "majority of seen": lambda tr_y, k: np.full(k, int(tr_y.mean() >= 0.5)),
    "alternating":     lambda tr_y, k: np.arange(k) % 2,
    "random":          lambda tr_y, k: rng.integers(0, 2, k),
}

n_functions = 2 ** n_points
scores = {name: 0 for name in algorithms}
for code in range(n_functions):
    truth = np.array([(code >> i) & 1 for i in range(n_points)])
    for name, alg in algorithms.items():
        pred = alg(truth[seen], len(unseen))
        scores[name] += (pred == truth[unseen]).mean()

print(f"averaged over all {n_functions:,} possible target functions on "
      f"{n_points} points:\n")
print(f"{'algorithm':<20} {'off-training-set accuracy':>27}")
for name, total in scores.items():
    print(f"{name:<20} {total / n_functions:>27.4f}")
print("\nEvery deterministic algorithm scores exactly 0.5000, including the")
print("sensible ones; the randomised one lands within sampling error of it.")
print("An algorithm's value comes entirely from real problems NOT being")
print("drawn uniformly from this set (section 6.2).")

# --- ...and the same algorithms on a STRUCTURED subset ----------------------
print("\nnow restricted to 'smooth' targets — those with at most 2 label")
print("changes along the ordering, which is what real problems look like:")
smooth = []
for code in range(n_functions):
    truth = np.array([(code >> i) & 1 for i in range(n_points)])
    if np.sum(np.abs(np.diff(truth))) <= 2:
        smooth.append(truth)

scores2 = {name: 0 for name in algorithms}
for truth in smooth:
    for name, alg in algorithms.items():
        pred = alg(truth[seen], len(unseen))
        scores2[name] += (pred == truth[unseen]).mean()

print(f"\n{len(smooth)} smooth functions out of {n_functions:,}\n")
print(f"{'algorithm':<20} {'off-training-set accuracy':>27}")
for name, total in scores2.items():
    print(f"{name:<20} {total / len(smooth):>27.4f}")
print("\nExactly one algorithm rises above chance: the only one that LOOKS AT")
print("the training labels. 'always 0', 'always 1' and 'alternating' ignore")
print("the data, so structure in the target cannot help them. Structure in")
print("the world plus an algorithm that exploits it is what beats chance —")
print("neither alone does (section 6.2).")

# --- sample complexity (section 6.3) ----------------------------------------
print("\n" + "=" * 72)
print("capacity and sample size (section 6.3)")
print("=" * 72)
print(f"{'|F| (hypothesis space)':>24} {'N for gap<=0.05':>17} "
      f"{'N for gap<=0.01':>17}")
for M in (10, 10**3, 10**6, 10**12):
    n05 = (np.log(M) + np.log(1 / 0.05)) / (2 * 0.05 ** 2)
    n01 = (np.log(M) + np.log(1 / 0.05)) / (2 * 0.01 ** 2)
    print(f"{M:>24,} {n05:>17,.0f} {n01:>17,.0f}")
print("\nA million-fold larger hypothesis space costs about 3x the data, not a")
print("million times it — that is the log M. Tightening the gap fivefold")
print("costs 25x, the usual 1/eps^2.")
```

## 8. Practical Example

The practical skill is choosing a paradigm and a model family for a stated
problem. Mostly, that means matching an assumption to the data.

The listing below tests four model families. Each is kept deliberately narrow,
with one clear assumption. They face four datasets with deliberately different
shapes. Each is run at two training-set sizes, against the same held-out test
set. The reason for two sizes: *how much* the assumption matters itself depends
on how much data you have.

```python {tier=A name=matching-assumptions}
"""Four datasets with different structure, four model families.

Each family wins on the data whose structure matches its assumption, and none
wins everywhere — no free lunch, made concrete.
"""
import numpy as np

rng = np.random.default_rng(3)
n = 1200


def make_datasets(n):
    """Four binary problems with deliberately different geometry."""
    out = {}

    # 1. linearly separable
    X = rng.normal(size=(n, 2))
    out["linear boundary"] = (X, (X[:, 0] + X[:, 1] > 0).astype(int))

    # 2. axis-aligned rectangle — natural for trees
    X = rng.uniform(-3, 3, (n, 2))
    out["axis-aligned box"] = (X, ((np.abs(X[:, 0]) < 1.2)
                                   & (np.abs(X[:, 1]) < 1.2)).astype(int))

    # 3. concentric rings — needs a nonlinear boundary
    r = rng.uniform(0, 3, n)
    theta = rng.uniform(0, 2 * np.pi, n)
    X = np.column_stack([r * np.cos(theta), r * np.sin(theta)])
    out["concentric rings"] = (X, (r > 1.6).astype(int))

    # 4. XOR — no single linear split works
    X = rng.normal(size=(n, 2))
    out["XOR"] = (X, ((X[:, 0] > 0) ^ (X[:, 1] > 0)).astype(int))
    return out


# --- four tiny model families, each with one clear assumption ---------------
def fit_linear(Xtr, ytr, Xte):
    """Assumption: the boundary is a straight line."""
    A = np.column_stack([np.ones(len(Xtr)), Xtr])
    w = np.zeros(A.shape[1])
    for _ in range(400):
        p = 1 / (1 + np.exp(-np.clip(A @ w, -30, 30)))
        w -= 0.5 * (A.T @ (p - ytr) / len(ytr))
    B = np.column_stack([np.ones(len(Xte)), Xte])
    return (1 / (1 + np.exp(-np.clip(B @ w, -30, 30))) > 0.5).astype(int)


def fit_stump_grid(Xtr, ytr, Xte, bins=6):
    """Assumption: the boundary is axis-aligned (a coarse tree)."""
    edges = [np.quantile(Xtr[:, j], np.linspace(0, 1, bins + 1)) for j in (0, 1)]
    def cell(X):
        return tuple(np.clip(np.digitize(X[:, j], edges[j][1:-1]), 0, bins - 1)
                     for j in (0, 1))
    ctr = cell(Xtr)
    table = {}
    for i in range(len(Xtr)):
        table.setdefault((ctr[0][i], ctr[1][i]), []).append(ytr[i])
    table = {k: int(np.mean(v) >= 0.5) for k, v in table.items()}
    cte = cell(Xte)
    default = int(ytr.mean() >= 0.5)
    return np.array([table.get((cte[0][i], cte[1][i]), default)
                     for i in range(len(Xte))])


def fit_knn(Xtr, ytr, Xte, k=9):
    """Assumption: nearby points share labels."""
    d = ((Xte[:, None, :] - Xtr[None, :, :]) ** 2).sum(-1)
    nn = np.argpartition(d, k, axis=1)[:, :k]
    return (ytr[nn].mean(axis=1) >= 0.5).astype(int)


def fit_radial(Xtr, ytr, Xte):
    """Assumption: the boundary depends only on distance from the origin."""
    rtr = np.linalg.norm(Xtr, axis=1)[:, None]
    rte = np.linalg.norm(Xte, axis=1)[:, None]
    return fit_linear(rtr, ytr, rte)


models = {"linear": fit_linear, "axis-aligned": fit_stump_grid,
          "kNN": fit_knn, "radial": fit_radial}


N_TEST = 4000          # held out at a fixed size so the two tables compare


def bake_off(n_train, label):
    """Train on n_train rows, always evaluate on the same-size held-out set."""
    datasets = make_datasets(n_train + N_TEST)
    print(f"\n{label}")
    print(f"{'dataset':<20} " + " ".join(f"{m:>13}" for m in models))
    print("-" * 72)
    best_of = {}
    for dname, (X, y) in datasets.items():
        Xtr, ytr, Xte, yte = X[:n_train], y[:n_train], X[n_train:], y[n_train:]
        row, accs = [], {}
        for mname, fn in models.items():
            acc = (fn(Xtr, ytr, Xte) == yte).mean()
            accs[mname] = acc
            row.append(f"{acc:>13.3f}")
        best_of[dname] = (max(accs, key=accs.get), max(accs.values()))
        print(f"{dname:<20} " + " ".join(row))
    for dname, (mname, acc) in best_of.items():
        print(f"  best on {dname:<20} {mname:<14} {acc:.3f}")
    return best_of


big = bake_off(2000, "2000 training rows, 2 features — plenty of data")

print("\nkNN wins or ties nearly everything. That is not an accident and not a")
print("recommendation: in two dimensions with two thousand training points,")
print("'nearby points share labels' is almost always true, so the weakest")
print("assumption is the best one. Assumptions earn their keep when data is")
print("scarce:")

small = bake_off(40, "40 training rows, same four problems, same test set")

print("\nNow they separate, and the ordering changes. With forty points kNN")
print("no longer has neighbours close enough to trust, while the models that")
print("assume a shape need only a handful of points to locate it. A strong")
print("assumption is cheap when it is right and expensive when it is wrong —")
print("that is the whole trade (section 5.3).\n")
for dname in big:
    print(f"  {dname:<20} 2000 rows: {big[dname][0]:<14}"
          f"   40 rows: {small[dname][0]}")

# --- and the assumption is visible in what each one CANNOT do ---------------
print("\n" + "=" * 72)
print("what each assumption rules out")
print("=" * 72)
datasets = make_datasets(n)
X, y = datasets["XOR"]
cut = int(0.7 * n)
lin_acc = (fit_linear(X[:cut], y[:cut], X[cut:]) == y[cut:]).mean()
print(f"linear model on XOR: {lin_acc:.3f}  (chance is "
      f"{max(y[cut:].mean(), 1 - y[cut:].mean()):.3f})")
print("No amount of data fixes this: XOR is not in the linear hypothesis")
print("space at all. It is underfitting caused by the choice, not the fit.")

X2 = np.column_stack([X, X[:, 0] * X[:, 1]])       # add the interaction
lin_acc2 = (fit_linear(X2[:cut], y[:cut], X2[cut:]) == y[cut:]).mean()
print(f"\nlinear model on XOR + an interaction feature: {lin_acc2:.3f}")
print("Feature engineering (Chapter 27) enlarged the hypothesis space to")
print("contain the answer. That is the same lever as changing model family.")
```

The measured result is worth reading carefully, because it shows the shape of
the whole trade-off.

At two thousand rows in two dimensions, k-nearest neighbours wins or ties
almost everything. It is the model with the weakest assumption. With that much
data in so few dimensions, "nearby points share labels" is simply true.

At forty rows, k-nearest neighbours collapses. It fails exactly on the problems
where the labelled region is small compared with the gaps between points:
rings, 0.982 → 0.659; XOR, 0.979 → 0.805. (These are accuracies, so 0.659 means
it got about two in three test points right.) Meanwhile the models that assume
a *shape* barely move: radial on rings goes 0.985 → 0.999.

The general lesson: **a strong assumption is a substitute for data.** It costs
you nothing when it is right. It costs you everything when it is wrong. And it
matters less and less as $N$ grows.

In plain words: if you already know the answer is a circle, you need only a few
points to place it. If you know nothing, you need many points to trace the
outline.

That is why the answer to "which model?" depends on how much data you have. It
is also why the deep learning versus gradient boosting question in
{{ch:ml-boosting}} is about data size, not about which algorithm is cleverer.

## 9. Common Mistakes

**Using machine learning where a rule would do.** It is harder to debug, needs
monitoring, and fails in different ways.

**Judging a model by training error.** A memoriser scores perfectly and knows
nothing.

**Assuming a more flexible model is better.** It has more ways to fit noise.
{{eq:generalisation-bound}} says the gap grows with capacity.

**Treating no free lunch as "all models are equal in practice".** It says the
opposite. Some models beat others in practice only because real problems have
structure.

**Not asking what the model family assumes.** Every failure in
{{sec:8-practical-example}} is a mismatch between assumption and data.

**Ignoring the i.i.d. assumption.** It fails when data has a time order, when
the same entities repeat, and when there is feedback. Then validation stops
estimating anything.

**Mixing up the two cultures.** Accuracy does not answer a question about cause
and effect. And you do not need to explain a model that only routes tickets.

**Reaching for a complex model before a baseline.** A *baseline* is a simple
model to compare against. Without one, you cannot tell whether the extra
complexity bought you anything.

## 10. Connection to Previous Chapters

{{ch:math-optimization}} gave you the "minimise the loss" frame that
{{eq:empirical-risk}} writes out formally. It also derived cross-entropy from
maximum likelihood. {{ch:math-inference}} gave you the $\sqrt{1/N}$ rate that
comes back in {{eq:generalisation-bound}}. It also gave you the selection
effect, which is why you need a test set nobody has touched. {{ch:ds-leakage}}
gave you the validation designs that make empirical risk an honest estimate.
{{ch:ds-feature-eng}} gave you the trick of enlarging the hypothesis space with
new features, shown at the end of {{sec:8-practical-example}}.

Looking ahead: {{ch:ml-linear-regression}} and {{ch:ml-logistic}} cover the two
model families whose search you can describe completely. {{ch:ml-metrics}} makes
the generalisation gap measurable and splits it into parts.

Beyond Part IV: {{ch:fm-pretraining}} is self-supervised learning at very large
scale. {{ch:res-scaling}} returns to why {{eq:generalisation-bound}} fails to
describe modern networks. {{cite:breiman2001cultures}} is the reference for the
two cultures. {{cite:pedregosa2011}} is the reference for the library
conventions this part uses.

## 11. Exercises

**Beginner**

1. Give three problems suited to machine learning, and two that are better
   solved with rules.
2. Label each as supervised, unsupervised or self-supervised: spam filtering,
   customer segmentation, next-word prediction, fraud detection.
3. What is a hypothesis space? Give one that cannot express XOR.
4. Why is training accuracy a poor measure of quality?
5. Explain the difference between parametric and non-parametric. Give an
   example of each.

**Intermediate**

6. State the no-free-lunch result. Explain what it does *not* mean.
7. Use {{eq:sample-complexity}} to work out how much data you need for a 0.02
   gap, with $M = 10^{6}$ and $\delta = 0.05$.
8. Explain why self-supervised learning changed the field.
9. Give a case where the i.i.d. assumption fails. Say what breaks.
10. Which culture does a churn model belong to? A clinical-trial analysis?
11. Explain why adding an interaction feature (the product of two features) let
    the linear model solve XOR.

**Advanced**

12. Reproduce the counting argument of {{sec:6-mathematical-foundation}}. Say
    exactly where the "every target counted equally" assumption is used.
13. Explain why {{eq:generalisation-bound}} says nothing useful (is *vacuous*)
    for modern neural networks. What does that imply about how useful the bound
    is?
14. State precisely the difference between two cases: a hypothesis space that
    cannot contain the truth, and one that contains it but where the optimiser
    does not find it.
15. Argue for and against this claim: all machine learning is self-supervised
    learning with different things hidden.

**Implementation**

16. Extend {{sec:8-practical-example}} with a fifth dataset and a fifth model
    family. Predict which wins before you run it.
17. Redo the no-free-lunch enumeration with a different definition of
    "structured" target. Report how the gap between algorithms changes.
18. Build a learning curve — accuracy against training-set size — for two model
    families on the same data. Explain why the curves have different shapes.
19. Build a memoriser that generalises a little by matching on rounded
    features. Find the rounding level at which it starts to beat chance.

**Reasoning**

20. If no algorithm is best everywhere, how should a team decide what to try
    first on a new problem?
21. Deep learning replaced hand-made features for images and text, but not for
    tabular data. Explain why, using hypothesis spaces and assumptions.

## 12. Chapter Summary

Machine learning estimates a function from examples, instead of having you
write the rules. It is the right choice exactly when the rule is easier to show
than to state. If you can write the rule, write the rule.

The paradigms differ in what supervision the data gives you. Self-supervised
learning matters most historically. Creating a prediction task out of
unlabelled data is what made the last decade possible.

A model family is a hypothesis space — the set of functions it can reach at
all. If the truth lies outside it, no amount of data helps. If the space is big
enough to fit noise, the search may fit the noise. So choosing a model means
choosing an assumption before you see any data.

Learning minimises the empirical risk (the error on your sample) as a stand-in
for the expected risk (the error on all possible data). The whole subject lives
in the gap between the two. Training error tells you almost nothing — a
memoriser gets zero. The gap grows with capacity and shrinks as
$\sqrt{1/N}$.

No free lunch says that, averaged evenly over all target functions, every
algorithm ties at chance. The code checks this by listing every function. In
practice you escape it, because real targets are overwhelmingly structured. So
an algorithm's assumptions are its value, not its weakness.

Breiman's two cultures answer different questions. Data modelling aims at
understanding. Algorithmic modelling aims at prediction. Most arguments about
interpretability are the two talking past each other.
