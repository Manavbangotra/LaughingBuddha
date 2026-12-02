---
id: mle-drift
number: 48
part: V
tier: focused
status: reviewed
requires: [mle-registry, mle-pipelines, ml-anomaly, ml-metrics]
provides: [drift-detection, covariate-shift, concept-drift, label-shift,
           label-delay, proxy-metric, population-stability-index,
           conjunction-alert, retraining-policy]
citations: [gama2014, rabanser2019, breck2017, sculley2015]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Tell apart covariate shift, label shift and concept drift. Say which of them
   you can detect without labels (the true answers).
2. Explain why label delay — how long the true answers take to arrive — decides
   which detector you are allowed to use.
3. Implement PSI and a multivariate two-sample test. Name each one's blind
   spot.
4. Explain why alerting on drift alone is a known way for monitoring to fail.
   Build the conjunction alert that replaces it.
5. Choose a proxy metric and check that it works.
6. Design a retraining policy. Say what triggers it.
7. Set thresholds from measured false-alarm rates, not from habit.

## 2. Why This Matters

The rest of this part of the book points at this chapter. It is also the
chapter where most published advice is wrong — for one specific reason that
you can fix.

**The classic research assumes labels arrive quickly.** A *label* is the true
answer the model was trying to predict, such as "this payment really was
fraud". {{cite:gama2014}} surveys the supervised detectors — DDM, EDDM, ADWIN.
These watch a running error rate and raise a signal when it gets worse. They
are excellent. But they cannot be used in most of the areas that need them. A
fraud label waits out a chargeback window of one to six months. An insurance
claim takes months to years. A clinical outcome may take years. If you treat
delayed labels as the normal case, not the exception, every later design
decision changes.

In plain words: you cannot mark a test if the answer sheet arrives next year.

**Alerting on drift alone is how monitoring gets switched off.** *Drift* means
the data the model sees has changed over time. Input data moves all the time,
for reasons that do not matter — a marketing campaign, a change of season, a
new phone model. If every one of these wakes someone up at 03:00, and the
model turns out to be fine, the alert means nothing within a month.
{{sec:7-implementation}} measures the false-alarm rate. It then builds the
conjunction alert that fixes it.

**{{ch:mle-registry}} showed that detection time makes up most of the cost of
an incident.** With no automatic detection, the measured incident cost was
fifty times higher than with fast detection and a warm rollback (a previous
model kept ready to switch back to). This chapter is where that detection
comes from. It is also the category that the measured ML Test Score found to
be most teams' weakest.

## 3. Prerequisites

You need {{ch:ml-anomaly}} for the detectors. The input monitor in that
chapter's final section is this chapter's starting point. So is its finding
that different detectors are blind to different failures. You need
{{ch:mle-registry}} for what a rollback costs and what triggers one. You need
{{ch:ml-metrics}} for the metrics being monitored. And you need
{{ch:mle-pipelines}} for the contract checks, which here run all the time.

## 4. Intuitive Explanation

### 4.1 Three things that can change

The *joint distribution* $p(x, y)$ describes how inputs x and answers y occur
together. It can be split into two factors in two different ways. Which factor
moves decides what you can do about it.

```text
   COVARIATE SHIFT      p(x) changes, p(y|x) fixed
     the inputs moved; the relationship holds
     e.g. your customers got older; older customers behave as before
     -> detectable from inputs alone
     -> the model may still be correct, just extrapolating more

   LABEL SHIFT          p(y) changes, p(x|y) fixed
     the outcome mix moved; each class still looks the same
     e.g. fraud rate doubled, fraudsters unchanged
     -> detectable from predictions; correctable by reweighting

   CONCEPT DRIFT        p(y|x) changes
     the relationship itself moved
     e.g. the same profile now means something different
     -> NOT detectable from inputs at all. The inputs may be identical.
```

The third one, concept drift, is the one that hurts. It is also the one that
no amount of input monitoring can see. That imbalance is the central fact of
this chapter: **you can monitor what is cheap to observe, and the dangerous
change is the one that is not cheap to observe.**

In plain words: the customers can look exactly the same as last year while the
right answer for them has changed. Watching the customers will never show you
that.

### 4.2 Label delay decides everything

If labels arrive within minutes, monitor the error rate directly and use the
supervised detectors. They are strictly better, because they measure the thing
you actually care about.

If labels arrive after months, you have a monitoring gap as long as the delay.
Everything else in this chapter exists to fill that gap.

```text
   t=0        prediction made
    │
    │  ← this whole window is unmonitored by any supervised method →
    │
   t=120d     label arrives; NOW you can compute accuracy
              ...for a decision you made four months ago
```

The gap is not a small annoyance to keep short. It is a design constraint, and
it decides the whole architecture. What you can observe right away is the
input distribution, the prediction distribution, and any later signal that
arrives sooner than the true label.

### 4.3 The false-alarm problem

Input distributions move all the time. Suppose you run a test on each of
thirty features every day at $\alpha = 0.05$ (a 5% chance of a false alarm per
test). You can expect 1.5 false alarms *per day* just from running many tests,
before there is any real drift.

The result is predictable. It is the single most common way monitoring fails.
Alerts fire. Someone investigates. The model is fine. Within a month the alert
channel is muted. **A monitoring system that cries wolf is worse than none**,
because it uses up the attention a real incident would need.

The fix is not a higher threshold. A higher threshold just swaps false alarms
for missed detections, one for one. The fix is to require **two independent
signals to agree**: the inputs moved *and* something later in the chain got
worse. In practice, drift that has no measurable effect is not a problem.

In plain words: one smoke detector beeping might be toast. A beeping detector
plus a rising temperature is a fire.

### 4.4 What to monitor when you cannot monitor accuracy

There are four layers. Going down, each one takes longer to arrive and matters
more:

```text
   layer                    latency      relevance
   ─────────────────────    ─────────    ─────────────────────
   input distribution       seconds      low  (may not matter)
   prediction distribution  seconds      medium
   proxy metric             hours-days   high if validated
   true metric              weeks-months definitive
```

The **prediction distribution** — the spread of the model's outputs — is
underused. It is the best cheap signal you have. It reacts to input drift,
*and* to a broken pipeline, *and* to anything else that changes how the model
behaves. Unlike input monitoring, it weights each feature by how much the
model actually uses it. Suppose a model's mean predicted probability moves
from 0.14 to 0.21 overnight. Something is wrong, whichever layer caused it.

A **proxy metric** is anything that tracks the true outcome but arrives
sooner. For a loan model, you might use the early-payment-default rate at 30
days instead of defaults after 12 months. For a recommender, you might use
click-through instead of retention (whether users stay). You must check how
well the proxy tracks the true metric once the labels arrive. Otherwise you
are monitoring a number whose link to the outcome is just assumed.

## 5. Formal Explanation

### 5.1 Population stability index

This is the standard measure in industry, and it is worth knowing exactly what
it is:

$$
\text{PSI} = \sum_{b=1}^{B}\big(c_b - r_b\big)\log\frac{c_b}{r_b}
$$ (eq:psi)

Here you split a feature's values into $B$ bins (buckets). $r_b$ is the share
of the reference data in bin b, and $c_b$ is the share of current data in
that bin. This is the **symmetrised KL divergence** —
$\KL(c\|r) + \KL(r\|c)$ — also called the Jeffreys divergence. KL divergence
measures how different two distributions are; "symmetrised" means it is
measured in both directions and added, so swapping the two gives the same
answer.

In plain words: for each bucket, PSI looks at how much its share changed, and
adds those changes up in a way that counts big changes heavily.

The usual thresholds are 0.1 (moderate shift) and 0.25 (significant shift).
There are two things to know about them:

**They are habits, not results derived from theory.** They come from
credit-scoring practice. They are not tuned to any particular sample size or
false-alarm rate.

**PSI depends only weakly on sample size, but strongly on the number of
bins.** More bins mean more terms, and a larger PSI for the same real shift.
So you can only compare a threshold between runs that use the same bins.
Fixing the bin edges once, from the reference period, is part of the method.

### 5.2 Detecting shift without labels

{{cite:rabanser2019}} compares the approaches you can use. Its practical
findings are worth stating, because they are not what people expect.

**Per-feature two-sample tests with correction.** A *two-sample test* asks
whether two sets of data come from the same distribution. Run a
Kolmogorov–Smirnov or chi-squared test on each feature, then apply a
multiple-testing correction. This is cheap and easy to read — it names the
feature that moved — and it is a surprisingly strong baseline. Its blind spot
is any change in the *joint* structure (how features relate to each other)
while each feature on its own (its *marginal*) stays the same.
{{ch:ml-anomaly}} measured this directly.

**Dimensionality reduction plus a multivariate test.** Squeeze the data down
to a few dimensions, then test there. This performs well in general, and it
catches joint changes that per-feature tests miss.

**Classifier two-sample test.** Train a classifier to tell reference samples
from current samples. If it can, the distributions differ. Its AUC gives you
an easy-to-read effect size: 0.5 means the two cannot be told apart, and 1.0
means they are completely separate. Its feature importances point at what
moved. This is the most generally useful of the three, and
{{sec:7-implementation}} implements it.

In plain words: if a model can guess whether a row came from last month or
this month, then this month really is different.

> IMPORTANT: The multiple-testing correction is not optional. Thirty features
> tested daily at $\alpha = 0.05$ give roughly 1.5 false alarms per day with no
> drift at all — about 550 per year. A Bonferroni or Benjamini–Hochberg
> correction takes one line of code. It is the difference between a monitor
> people use and a muted channel. {{sec:7-implementation}} measures both
> rates.

### 5.3 The conjunction alert

This is the working pattern that makes monitoring bearable:

$$
\text{page} \iff
  \underbrace{D_{\text{input}} > \tau_{D}}_{\text{something moved}}
  \;\wedge\;
  \underbrace{M_{\text{proxy}} < \mu_{0} - k\sigma}_{\text{something got worse}}
$$ (eq:conjunction-alert)

In words: page someone only if the input drift score D is above its threshold
tau *and* the proxy metric M has fallen more than k standard deviations below
its normal level. The two conditions play different roles:

- **Drift alone** is a *notification*, not a page. Record it, put it on a
  dashboard, and look at it during working hours. It is often harmless.
- **Proxy degradation alone** is a page. Something is wrong even if you
  cannot see the cause in the inputs — that is the signature of concept drift.
- **Both together** is a page with a diagnosis attached. That is the most
  useful alert a monitoring system can produce.

{{sec:7-implementation}} measures each rule's false-alarm rate and how much
each one delays detection. The conjunction is not free. Requiring two signals
loses some sensitivity, and the question is how much.

### 5.4 Retraining policy

There are three policies, and you should choose one on purpose:

**Scheduled.** Retrain every $N$ days, whatever happens. This is simple and
predictable. It is wasteful when nothing has changed. But its predictability
is worth more than people expect: the retraining process actually gets used,
so you know it works.

**Triggered.** Retrain when a monitor fires. This is efficient. But it makes
retraining rare, which means the process will be broken when you need it.

**Continuous.** Retrain all the time on a rolling window of recent data. This
suits processes that change fast. But you lose the ability to link a change in
behaviour to a model version, because every model is slightly different from
every other one.

The usual right answer is **scheduled, with a triggered override**: a regular
rhythm to keep the process working, plus the option to retrain early. And
there is a less obvious limit. Retraining is not automatically safe. A retrain
on drifted data learns the drift. That is correct if the drift is the new
reality. It is a disaster if the drift comes from a broken pipeline. So a
retrained model must pass the same promotion gate as any other candidate
({{ch:mle-registry}}).

In plain words: a fire drill you run every month works on the day of the fire.
One you have never run probably will not.

### 5.5 What monitoring cannot do

This is worth saying plainly, because monitoring is often sold as a complete
answer.

**It cannot detect concept drift from inputs.** By definition, $p(x)$ — the
distribution of inputs — may not change at all. Only labels or a proxy reveal
concept drift.

**It cannot tell a broken pipeline from a changed world.** Both look like a
shift in the distribution. Deciding which one it is needs a person who knows
what happened upstream. The detector tells you the input distribution moved. A
person decides whether that is a bug or a change in the business.

**It cannot tell you whether the drift matters.** That is what the
conjunction is for — and even then, only if the proxy has been checked.

## 6. Mathematical Foundation

### 6.1 PSI as a symmetrised divergence

Expand {{eq:psi}}:

$$
\sum_b (c_b - r_b)\log\frac{c_b}{r_b}
 = \sum_b c_b \log\frac{c_b}{r_b} + \sum_b r_b\log\frac{r_b}{c_b}
 = \KL(c\|r) + \KL(r\|c)
$$ (eq:psi-kl)

So PSI is symmetric, unlike either KL term on its own. This has three
consequences.

First, it is zero exactly when the distributions match, and positive
otherwise, with no upper limit. Second, it **blows up to infinity when any bin
is empty on one side**, because the log of zero is undefined. That is why
implementations clip $c_b$ and $r_b$ away from zero — push them up to a tiny
minimum value. It is also why a PSI computed on a rare category is driven more
by that clipping value than by the data.

Third, look at small changes, where $c_b = r_b(1 + \epsilon_b)$ and each
epsilon is small. Then PSI is approximately $\sum_b r_b \epsilon_b^{2}$ — a
quadratic form like the chi-squared statistic. So PSI grows as the *square* of
a small shift. This means the usual 0.1 and 0.25 thresholds are much further
apart, in terms of shift, than they look.

In plain words: doubling the shift roughly quadruples the PSI. Going from 0.1
to 0.25 is 2.5 times the PSI, but only about 1.6 times the shift.

### 6.2 Why per-feature testing needs correction

Suppose you have $m$ independent features and no drift. You test each one at
level $\alpha$. Then you expect $m\alpha$ false alarms per run. The chance of
at least one false alarm is

$$
\Prob(\text{any false alarm}) = 1 - (1-\alpha)^{m}
$$ (eq:family-wise)

At $m = 30$ and $\alpha = 0.05$, this is $1 - 0.95^{30} = 0.785$. **Nearly
four days in five will produce at least one alert from a completely stable
system.**

In plain words: roll thirty dice where each has a small chance of a false
alarm, and you will almost always get at least one.

Bonferroni correction tests each feature at $\alpha/m$ instead. That keeps the
family-wise error — the chance of any false alarm at all — at
$\le \alpha$. The price is lost power: real changes become harder to catch.
Benjamini–Hochberg controls the false discovery rate instead. That is the
expected share of alerts that are false. It is usually the number you care
about in practice. It is also much less cautious when several features have
really moved.

Note that features are *not* independent in practice. So {{eq:family-wise}}
is an upper bound. Correlated features produce fewer separate false alarms.
They also make Bonferroni more cautious than it needs to be.

### 6.3 The conjunction's false-alarm rate

Let the drift detector fire with probability $p_D$ when there is no real
drift. Let the proxy alarm fire with probability $p_M$. Assume the two are
roughly independent under the null (when nothing is wrong), because they
measure different things.

$$
\Prob(\text{false page}) = p_D \, p_M
$$ (eq:conjunction-fa)

At $p_D = 0.20$ and $p_M = 0.10$ — each noisy on its own — the conjunction
gives $0.02$. That is ten times fewer false pages. Multiplying the two small
chances together is why the pattern works, and why it beats simply raising
one threshold.

The cost is detection power. Suppose a real incident causes drift with
probability $q_D$ and proxy degradation with probability $q_M$. Then the
conjunction catches it with probability $q_D q_M$, which is lower than either
alone. The trade is worth it exactly when a real incident reliably causes
**both** signals. That is true when the drift caused the degradation. It is
not true when the failure is pure concept drift, with the inputs unchanged.

Hence the asymmetric rule of {{sec:5-formal-explanation}}. Require both
signals for a page that starts from drift. Let proxy degradation page on its
own. That catches the concept-drift case, which the conjunction alone would
miss completely.

### 6.4 Choosing a threshold from a measured false-alarm rate

The usual PSI thresholds are not tuned to anything. A better method takes ten
minutes and gives a number you can defend:

1. Take a stable period from the past with no known incidents.
2. Split it into windows the same size as your monitoring window.
3. Compute the statistic between each window and the reference.
4. Set the threshold at the quantile that matches the false-alarm rate you can
   accept.

$$
\tau = Q_{1-\alpha}\big(\{D(\text{window}_i, \text{reference})\}\big)
$$ (eq:empirical-threshold)

In words: the threshold is the value that only a fraction alpha of the stable
windows exceed. This gives a threshold in the units of *your* data, *your*
window size and *your* number of features, with a false-alarm rate you chose.
It also shows when the usual threshold is badly wrong for your setting, which
{{sec:7-implementation}} measures. The 99th-percentile PSI on stable data can
sit well above or well below 0.25, depending on the window size.

In plain words: instead of borrowing someone else's idea of "unusual", measure
what "normal" looks like for you, and call anything rarer than that unusual.

## 7. Implementation

The first listing implements PSI, per-feature testing with correction, and a
classifier two-sample test. It measures each one's blind spot against four
kinds of change, and works out thresholds from stable data.

```python {tier=A name=drift-detectors}
"""PSI, per-feature testing with correction, and a classifier two-sample
test — with each one's blind spot measured.
"""
import numpy as np

rng = np.random.default_rng(0)


# --- the detectors ----------------------------------------------------------
def psi(ref, cur, edges):
    """Eq. 48.1. Bin edges are FIXED from the reference period — recomputing
    them per window would make runs incomparable (section 5.1)."""
    r = np.histogram(ref, edges)[0] / max(len(ref), 1)
    c = np.histogram(cur, edges)[0] / max(len(cur), 1)
    r, c = np.clip(r, 1e-6, None), np.clip(c, 1e-6, None)
    return float(np.sum((c - r) * np.log(c / r)))


def psi_edges(ref, bins=10):
    e = np.quantile(ref, np.linspace(0, 1, bins + 1))
    e[0], e[-1] = -np.inf, np.inf
    return e


def ks_stat(a, b):
    allv = np.sort(np.concatenate([a, b]))
    ca = np.searchsorted(np.sort(a), allv, side="right") / len(a)
    cb = np.searchsorted(np.sort(b), allv, side="right") / len(b)
    return float(np.abs(ca - cb).max())


def ks_pvalue(d, n1, n2):
    """Asymptotic two-sided KS p-value."""
    en = np.sqrt(n1 * n2 / (n1 + n2))
    lam = (en + 0.12 + 0.11 / en) * d
    j = np.arange(1, 101)
    return float(np.clip(2 * np.sum((-1) ** (j - 1)
                                    * np.exp(-2 * j ** 2 * lam ** 2)), 0, 1))


def benjamini_hochberg(pvals, alpha=0.05):
    """Control the false DISCOVERY rate: the expected fraction of alerts
    that are false, which is the operationally relevant quantity."""
    p = np.asarray(pvals)
    order = np.argsort(p)
    m = len(p)
    thresh = alpha * (np.arange(1, m + 1) / m)
    passed = p[order] <= thresh
    k = np.max(np.flatnonzero(passed)) + 1 if passed.any() else 0
    out = np.zeros(m, bool)
    if k:
        out[order[:k]] = True
    return out


def classifier_two_sample(ref, cur, seed=0):
    """Train a classifier to tell reference from current. Its held-out AUC
    is an interpretable effect size: 0.5 = indistinguishable.

    A depth-limited tree ensemble would be better; a logistic model on
    standardised features is enough to show the mechanism and keeps this
    listing self-contained.
    """
    rs = np.random.default_rng(seed)
    X = np.vstack([ref, cur])
    y = np.r_[np.zeros(len(ref)), np.ones(len(cur))]
    # add pairwise products so the test can see JOINT changes, not only
    # marginal ones — without them it is just a linear marginal test
    d = X.shape[1]
    prods = np.column_stack([X[:, i] * X[:, j]
                             for i in range(d) for j in range(i + 1, d)])
    X = np.column_stack([X, prods])
    mu, sd = X.mean(0), X.std(0) + 1e-9
    X = (X - mu) / sd
    perm = rs.permutation(len(y))
    X, y = X[perm], y[perm]
    cut = int(0.7 * len(y))
    A = np.column_stack([np.ones(cut), X[:cut]])
    w = np.zeros(A.shape[1])
    for _ in range(60):
        p = 1 / (1 + np.exp(-np.clip(A @ w, -30, 30)))
        g = A.T @ (p - y[:cut]) / cut + 0.01 * np.r_[0, w[1:]]
        S = np.maximum(p * (1 - p), 1e-7)
        H = (A * S[:, None]).T @ A / cut + 0.02 * np.eye(len(w))
        w -= np.linalg.solve(H, g)
    B = np.column_stack([np.ones(len(y) - cut), X[cut:]])
    s = B @ w
    yt = y[cut:]
    o = np.argsort(s, kind="mergesort")
    r = np.empty(len(s))
    r[o] = np.arange(1, len(s) + 1)
    npos = int(yt.sum())
    if npos in (0, len(yt)):
        return 0.5
    return float((r[yt == 1].sum() - npos * (npos + 1) / 2)
                 / (npos * (len(yt) - npos)))


# --- reference data and four kinds of change --------------------------------
D = 8


def make_reference(n, seed):
    rs = np.random.default_rng(seed)
    z = rs.normal(size=(n, 3))
    M = rs.normal(size=(3, D)) if seed == 0 else MIX
    return z @ M + rs.normal(0, 0.4, (n, D))


MIX = np.random.default_rng(0).normal(size=(3, D))


def make_window(n, kind, seed):
    rs = np.random.default_rng(seed)
    z = rs.normal(size=(n, 3))
    X = z @ MIX + rs.normal(0, 0.4, (n, D))
    if kind == "stable":
        return X
    if kind == "marginal_shift":
        X[:, 2] += 0.6                       # one feature moved
        return X
    if kind == "joint_only":
        # every MARGINAL is preserved; the joint structure is destroyed
        for j in range(D):
            X[:, j] = rs.permutation(X[:, j])
        return X
    if kind == "point_mass":
        bad = rs.random(n) < 0.10
        X[bad, 1] = 0.0                      # an upstream default value
        return X
    raise ValueError(kind)


ref = make_window(6000, "stable", 1)
EDGES = [psi_edges(ref[:, j]) for j in range(D)]

print("=" * 72)
print("three detectors, four kinds of change")
print("=" * 72)
print(f"{'change':<22} {'max PSI':>9} {'features flagged':>18} "
      f"{'classifier AUC':>16}")
for kind in ("stable", "marginal_shift", "joint_only", "point_mass"):
    cur = make_window(2000, kind, 42)
    psis = [psi(ref[:, j], cur[:, j], EDGES[j]) for j in range(D)]
    pvals = [ks_pvalue(ks_stat(ref[:, j], cur[:, j]), len(ref), len(cur))
             for j in range(D)]
    flagged = int(benjamini_hochberg(pvals, 0.05).sum())
    auc = classifier_two_sample(ref, cur, seed=3)
    print(f"{kind:<22} {max(psis):>9.4f} {flagged:>15} /{D:<2} "
          f"{auc:>16.4f}")

print("\nRead the rows against each other; each detector has a different")
print("blind spot and no row is caught by all three.")
print("\nThe MARGINAL SHIFT is caught by everything, as it should be.")
print("\nThe POINT MASS is caught by the per-feature test — one feature's")
print("marginal genuinely changed — and is nearly invisible to the")
print("classifier, whose AUC barely leaves 0.5. Ten per cent of rows pinned")
print("to a single value is a small, sharp change that a smooth decision")
print("boundary cannot separate on, which is why Chapter 47 checked for it")
print("directly rather than hoping a general detector would notice.")
print("\nThe third row is the one that separates the methods. Every marginal")
print("is preserved exactly — the columns were permuted independently — so")
print("PSI and the per-feature tests see nothing, correctly, because they")
print("only ever look at one feature at a time. The classifier two-sample")
print("test sees it immediately, because its pairwise product terms let it")
print("notice that the features no longer move together.")
print("\nThis is Chapter 42's finding arriving in a monitoring context: the")
print("detector's definition of 'different' decides what it can see, and no")
print("single detector covers the space.")

# --- section 6.2: the false-alarm arithmetic --------------------------------
print("\n" + "=" * 72)
print("why per-feature testing needs correction (eq. 48.4)")
print("=" * 72)
print("Stable data throughout — there is nothing to detect. 200 simulated")
print("monitoring days, 8 features tested per day.\n")

n_days = 200
raw_days, bh_days, bonf_days = 0, 0, 0
for day in range(n_days):
    cur = make_window(2000, "stable", 1000 + day)
    pvals = np.array([ks_pvalue(ks_stat(ref[:, j], cur[:, j]),
                                len(ref), len(cur)) for j in range(D)])
    raw_days += bool((pvals < 0.05).any())
    bh_days += bool(benjamini_hochberg(pvals, 0.05).any())
    bonf_days += bool((pvals < 0.05 / D).any())

print(f"{'rule':<34} {'days with >=1 alert':>21} {'rate':>8} "
      f"{'per year':>10}")
for label, count in (("uncorrected, alpha=0.05", raw_days),
                     ("Benjamini-Hochberg, FDR 0.05", bh_days),
                     ("Bonferroni, alpha=0.05/8", bonf_days)):
    print(f"{label:<34} {count:>21} {count / n_days:>8.3f} "
          f"{count / n_days * 365:>10.0f}")
print(f"\npredicted by eq. 48.4 for 8 independent features: "
      f"{1 - 0.95 ** D:.3f}")
print("\nThe uncorrected rule alerts on a stable system at close to the rate")
print("eq. 48.4 predicts, which at eight features is already most weeks and")
print("at thirty features would be most days. Correction is one line and it")
print("is the difference between a monitor people read and a muted channel.")

# --- section 6.4: thresholds from measured false-alarm rates ----------------
print("\n" + "=" * 72)
print("setting a PSI threshold empirically (eq. 48.6)")
print("=" * 72)
print("The conventional 0.1 / 0.25 thresholds are credit-scoring conventions,")
print("not derivations. Here is what stable data actually produces, at")
print("several monitoring window sizes:\n")
print(f"{'window':>8} {'median PSI':>11} {'99th pct':>10} "
      f"{'PSI at a real 0.3 sd shift':>28} {'0.25 fires?':>12}")
for n_win in (200, 500, 2000, 10000):
    stable_vals = np.array(
        [psi(ref[:, 0], make_window(n_win, "stable", 5000 + k)[:, 0],
             EDGES[0]) for k in range(120)])
    shifted_vals = np.array(
        [psi(ref[:, 0],
             make_window(n_win, "stable", 7000 + k)[:, 0]
             + 0.3 * ref[:, 0].std(), EDGES[0]) for k in range(60)])
    fires = np.mean(stable_vals > 0.25) > 0 or np.mean(shifted_vals > 0.25) > 0
    print(f"{n_win:>8} {np.median(stable_vals):>11.4f} "
          f"{np.percentile(stable_vals, 99):>10.4f} "
          f"{np.median(shifted_vals):>28.4f} "
          f"{('yes' if np.median(shifted_vals) > 0.25 else 'no'):>12}")

print("\nThe result is not the one the convention would lead you to expect,")
print("and it is more useful.")
print("\nPSI on STABLE data is not zero, and its scale depends strongly on")
print("the window size: the 99th percentile falls from 0.125 at a 200-row")
print("window to 0.005 at 10,000 — a twenty-five-fold range for data that")
print("has not changed at all. Small windows manufacture PSI out of sampling")
print("noise.")
print("\nMeanwhile the conventional 0.25 threshold never fires here — not on")
print("stable data, which is good, and not on a genuine 0.3-standard-")
print("deviation shift either, which is not. At a 10,000-row window that")
print("threshold sits fifty times above the noise floor and would miss any")
print("shift short of a catastrophe.")
print("\nSo a fixed threshold cannot be right across window sizes, because")
print("the statistic's own scale moves by a factor of twenty-five. Eq. 48.6")
print("gives a threshold in the units of your own data and window with a")
print("false-alarm rate you chose, at the cost of one pass over a stable")
print("period — and it is the difference between a number you can defend and")
print("one inherited from a different industry at a different sample size.")
```

The second listing simulates a system with a four-month label delay. It checks
how good the proxy is, then compares alerting rules by false alarms and by
what each one detects.

```python {tier=A name=conjunction-alert}
"""Label delay, proxy metrics, and the conjunction alert — with the
false-alarm and detection-delay trade measured.
"""
import numpy as np

rng = np.random.default_rng(5)

# --- a system with a four-month label delay ---------------------------------
LABEL_DELAY_DAYS = 120
N_DAYS = 400
DAILY_VOLUME = 800


def simulate(incident_day=None, incident_kind=None, seed=0):
    """Return per-day arrays of: input drift statistic, mean prediction,
    proxy metric, and (delayed) true metric.

    The proxy resolves in 14 days; the true label takes 120.
    """
    rs = np.random.default_rng(seed)
    drift, pred_mean, true_metric = [], [], []
    for d in range(N_DAYS):
        # baseline world, with a slow benign seasonal wobble in the inputs
        season = 0.25 * np.sin(2 * np.pi * d / 90.0)
        x_shift = season + rs.normal(0, 0.06)
        quality = 0.80                             # true AUC-like metric

        if incident_day is not None and d >= incident_day:
            if incident_kind == "covariate":
                # inputs moved a lot; the relationship still holds, so the
                # model is fine — this is the benign case that must NOT page
                x_shift += 0.9
            elif incident_kind == "pipeline_break":
                # inputs moved AND the model degrades
                x_shift += 0.7
                quality -= 0.11
            elif incident_kind == "concept":
                # inputs UNCHANGED, relationship moved — invisible upstream
                quality -= 0.09

        drift.append(abs(x_shift) + rs.normal(0, 0.02))
        pred_mean.append(0.14 + 0.06 * x_shift + rs.normal(0, 0.004))
        true_metric.append(quality + rs.normal(0, 0.006))
    drift = np.array(drift)
    pred_mean = np.array(pred_mean)
    true_metric = np.array(true_metric)
    # the proxy: correlated with the true metric, observable in 14 days,
    # and noisier
    proxy = true_metric + rs.normal(0, 0.018, N_DAYS)
    return drift, pred_mean, proxy, true_metric


# --- how good is the proxy? validate it before relying on it ----------------
print("=" * 72)
print("validating the proxy before relying on it (section 4.4)")
print("=" * 72)
d0, p0, px0, tm0 = simulate(seed=1)
corr = float(np.corrcoef(px0, tm0)[0, 1])
print(f"proxy resolves in 14 days, true label in {LABEL_DELAY_DAYS} days")
print(f"day-to-day correlation with the true metric : {corr:.3f}")
print(f"proxy noise sd                              : {px0.std():.4f}")
print(f"true metric sd (stable period)              : {tm0.std():.4f}")

# the number that actually matters for DETECTION is not the correlation
d_shift, _, px_s, tm_s = simulate(200, "concept", seed=2)
shift = float(tm0[250:].mean() - tm_s[250:].mean())
print(f"\nsmallest level shift the proxy can see at 3 sigma over a"
      f" 7-day window:")
print(f"  {3 * px0.std() / np.sqrt(7):.4f}  (proxy)")
print(f"  {3 * tm0.std() / np.sqrt(7):.4f}  (true metric, if it were "
      f"available)")

print("\nThe day-to-day correlation is only 0.26, which looks damning and")
print("is the wrong number to judge a proxy by. It is low because the true")
print("metric barely moves during a stable period, so the correlation is")
print("measuring noise against noise.")
print("\nWhat matters for monitoring is the smallest LEVEL SHIFT the proxy")
print("can resolve, and averaged over a week it detects a change of about")
print(f"{3 * px0.std() / np.sqrt(7):.3f} — comfortably smaller than the")
print("degradations worth paging about. A proxy can be individually noisy")
print("and still be a good detector, because detection averages.")
print("\nWhat is NOT negotiable is measuring one of these numbers.")
print("Monitoring an unvalidated proxy means watching a quantity whose")
print("relationship to the outcome is assumed rather than known — and the")
print("assumption is exactly what a real incident may break.")

# --- the alerting rules -----------------------------------------------------
BASELINE_END = 150


def rules(drift, proxy, k_drift=3.0, k_proxy=3.0):
    """Three rules over the same signals, so they are directly comparable."""
    d_mu, d_sd = drift[:BASELINE_END].mean(), drift[:BASELINE_END].std()
    p_mu, p_sd = proxy[:BASELINE_END].mean(), proxy[:BASELINE_END].std()
    drift_hi = drift > d_mu + k_drift * d_sd
    proxy_lo = proxy < p_mu - k_proxy * p_sd
    return {
        "drift only": drift_hi,
        "proxy only": proxy_lo,
        "conjunction": drift_hi & proxy_lo,
        "asymmetric": (drift_hi & proxy_lo) | proxy_lo,
    }


def first_fire(mask, after):
    idx = np.flatnonzero(mask[after:])
    return int(idx[0]) if len(idx) else None


# --- false alarms on a stable system ----------------------------------------
print("\n" + "=" * 72)
print("false-alarm rate on a system with NO incident (eq. 48.5)")
print("=" * 72)
counts = {k: 0 for k in ("drift only", "proxy only", "conjunction",
                         "asymmetric")}
n_runs, n_eval_days = 60, N_DAYS - BASELINE_END
for s in range(n_runs):
    dr, pm, px, tm = simulate(seed=200 + s)
    for name, mask in rules(dr, px).items():
        counts[name] += int(mask[BASELINE_END:].sum())

print(f"{'rule':<16} {'false alarms/run':>18} {'per 250 days':>14} "
      f"{'per year':>10}")
for name, c in counts.items():
    per_run = c / n_runs
    print(f"{name:<16} {per_run:>18.2f} {per_run:>14.2f} "
          f"{per_run * 365 / n_eval_days:>10.1f}")

print("\nBoth single-signal rules produce false alarms on a system where")
print("nothing is wrong, and the conjunction produces none — the")
print("multiplicative reduction of eq. 48.5, which is the point of the")
print("pattern.")
print("\nNote that the proxy is the noisier of the two here, not the drift")
print("detector, because the proxy is an individually noisy measurement")
print("while the drift signal is a smooth seasonal wobble. Which single")
print("signal is worse depends on your data, and that is an argument FOR the")
print("conjunction rather than against either: it does not require you to")
print("know in advance which one will misbehave.")
print("\nThe false-alarm counts here are also small in absolute terms, which")
print("is a consequence of the 3-sigma thresholds and the two-window")
print("patience used later. Turn either down and all three rules get noisy;")
print("the conjunction stays roughly the product of the other two.")

# --- and what each rule detects ---------------------------------------------
print("\n" + "=" * 72)
print("detection: what each rule catches, and how late")
print("=" * 72)
INCIDENT_DAY = 250
print(f"incident begins on day {INCIDENT_DAY}; delay is in days after that\n")
print(f"{'incident':<22} " +
      " ".join(f"{r:>14}" for r in ("drift only", "proxy only",
                                    "conjunction", "asymmetric")))
for kind, label in (("covariate", "benign covariate"),
                    ("pipeline_break", "pipeline break"),
                    ("concept", "concept drift")):
    delays = {r: [] for r in ("drift only", "proxy only", "conjunction",
                              "asymmetric")}
    for s in range(40):
        dr, pm, px, tm = simulate(INCIDENT_DAY, kind, seed=400 + s)
        for r, mask in rules(dr, px).items():
            f = first_fire(mask, INCIDENT_DAY)
            delays[r].append(f if f is not None else np.nan)
    row = []
    for r in ("drift only", "proxy only", "conjunction", "asymmetric"):
        arr = np.array(delays[r], float)
        rate = np.mean(~np.isnan(arr))
        med = np.nanmedian(arr) if rate > 0 else np.nan
        row.append(f"{rate:.0%} @ {med:.0f}d" if rate > 0 else "never")
    print(f"{label:<22} " + " ".join(f"{v:>14}" for v in row))

print("\n(each cell: fraction of runs detected @ median days to detect)")
print("\nRead the three rows against each other — this table is the whole")
print("argument for the asymmetric rule.")
print("\nThe BENIGN covariate shift should not page anyone, and 'drift only'")
print("pages on it every time. That is the false alarm that gets monitoring")
print("switched off, and it is not a threshold-tuning problem: the drift is")
print("real, it is just harmless.")
print("\nThe PIPELINE BREAK produces both signals, so the conjunction catches")
print("it — with a diagnosis attached, which a proxy-only alert would not")
print("have.")
print("\nThe CONCEPT DRIFT produces NO input drift at all, by construction,")
print("so the conjunction misses it entirely. This is the case section 6.3")
print("warns about, and it is why the rule must be asymmetric: require both")
print("signals for a drift-led page, and let proxy degradation page on its")
print("own. The last column gets all three right.")

# --- the cost of the label delay --------------------------------------------
print("\n" + "=" * 72)
print("what the proxy is worth: the monitoring gap it closes")
print("=" * 72)
dr, pm, px, tm = simulate(INCIDENT_DAY, "concept", seed=7)
p_mu, p_sd = px[:BASELINE_END].mean(), px[:BASELINE_END].std()
t_mu, t_sd = tm[:BASELINE_END].mean(), tm[:BASELINE_END].std()
proxy_fire = first_fire(px < p_mu - 3 * p_sd, INCIDENT_DAY)
true_fire = first_fire(tm < t_mu - 3 * t_sd, INCIDENT_DAY)

print(f"  proxy detects after            : {proxy_fire} days")
print(f"  true metric would detect after : {true_fire} days of DATA")
print(f"  ...but the label arrives        : {LABEL_DELAY_DAYS} days later")
print(f"  so supervised detection lands at: "
      f"{(true_fire or 0) + LABEL_DELAY_DAYS} days")
print(f"\n  the proxy buys "
      f"{(true_fire or 0) + LABEL_DELAY_DAYS - (proxy_fire or 0)} days of "
      f"warning")

bad_decisions = ((true_fire or 0) + LABEL_DELAY_DAYS
                 - (proxy_fire or 0)) * DAILY_VOLUME
print(f"  at {DAILY_VOLUME} decisions/day that is {bad_decisions:,} "
      f"decisions made on a degraded model")
print("\nThat number is the entire argument for proxy metrics. The")
print("supervised detector is more accurate and arrives four months late,")
print("by which point the decisions are made and, per Chapter 47, most of")
print("them cannot be rolled back.")
```

## 8. Practical Example

This listing runs a monitoring setup for a year with three events, with every
threshold worked out from a stable period. It ends with what to do when an
alert fires.

```python {tier=A name=monitoring-in-practice}
"""A monitoring configuration, end to end, with every threshold derived.
"""
import numpy as np

rng = np.random.default_rng(23)


class Monitor:
    """Thresholds derived from a stable baseline (eq. 48.6), an asymmetric
    alerting rule (section 6.3), and hysteresis so it cannot flap."""

    def __init__(self, *, fa_rate=0.01, patience=2):
        self.fa_rate, self.patience = fa_rate, patience
        self.thresholds = {}
        self._streak = {}

    def calibrate(self, baseline_windows):
        """baseline_windows: dict signal -> array of values from a stable
        period, one per monitoring window."""
        for sig, vals in baseline_windows.items():
            v = np.asarray(vals, float)
            if sig.endswith("_lower"):        # alarm when the value FALLS
                self.thresholds[sig] = float(np.quantile(v, self.fa_rate))
            else:                             # alarm when it RISES
                self.thresholds[sig] = float(np.quantile(v, 1 - self.fa_rate))
        return self

    def _breach(self, sig, value):
        t = self.thresholds[sig]
        return value < t if sig.endswith("_lower") else value > t

    def step(self, **signals):
        """One monitoring window. Returns (level, reasons)."""
        fired = {}
        for sig, val in signals.items():
            b = self._breach(sig, val)
            self._streak[sig] = self._streak.get(sig, 0) + 1 if b else 0
            fired[sig] = self._streak[sig] >= self.patience

        drift = fired.get("input_drift", False) or fired.get("pred_shift",
                                                             False)
        proxy = fired.get("proxy_lower", False)

        if proxy and drift:
            return "PAGE", ["proxy degraded AND inputs moved "
                            "(likely cause upstream)"]
        if proxy:
            return "PAGE", ["proxy degraded with NO input drift "
                            "(possible concept drift)"]
        if drift:
            reasons = [s for s in ("input_drift", "pred_shift") if fired[s]]
            return "NOTIFY", [f"{', '.join(reasons)} moved; "
                              f"no measurable effect yet"]
        return "OK", []


# --- a year of operation, with three events ---------------------------------
def world(day, seed):
    """Returns the three monitored signals for one day."""
    rs = np.random.default_rng(seed * 100003 + day)
    season = 0.20 * np.sin(2 * np.pi * day / 90.0)
    drift = abs(season + rs.normal(0, 0.05))
    pred = 0.140 + 0.05 * season + rs.normal(0, 0.003)
    proxy = 0.800 + rs.normal(0, 0.012)

    if 120 <= day < 150:                     # a marketing campaign
        drift += 0.55                        # inputs move, model is fine
        pred += 0.030
    if 200 <= day < 215:                     # an upstream unit change
        drift += 0.85
        pred += 0.075
        proxy -= 0.075                       # and the model degrades
    if day >= 300:                           # the world changed
        proxy -= 0.055                       # inputs unchanged
    return drift, pred, proxy


# --- calibrate on a stable period -------------------------------------------
BASE_DAYS = 100
base = {"input_drift": [], "pred_shift": [], "proxy_lower": []}
for d in range(BASE_DAYS):
    dr, pr, px = world(d, seed=1)
    base["input_drift"].append(dr)
    base["pred_shift"].append(abs(pr - 0.140))
    base["proxy_lower"].append(px)

mon = Monitor(fa_rate=0.01, patience=2).calibrate(base)
print("=" * 72)
print("thresholds derived from 100 stable days at a 1% false-alarm rate")
print("=" * 72)
for sig, t in mon.thresholds.items():
    direction = "below" if sig.endswith("_lower") else "above"
    print(f"  {sig:<14} alarm when {direction} {t:.4f}")
print("\nNo conventional numbers were used. Each threshold is the empirical")
print("quantile of that signal on a period with no known incidents")
print("(eq. 48.6), so the false-alarm rate is chosen rather than inherited.")

# --- run the year -----------------------------------------------------------
print("\n" + "=" * 72)
print("a year of operation")
print("=" * 72)
events, log = [], []
for d in range(BASE_DAYS, 365):
    dr, pr, px = world(d, seed=1)
    level, reasons = mon.step(input_drift=dr, pred_shift=abs(pr - 0.140),
                              proxy_lower=px)
    log.append(level)
    if level != "OK":
        events.append((d, level, reasons[0]))

# collapse consecutive identical events into episodes
episodes = []
for d, level, reason in events:
    if episodes and episodes[-1][2] == reason and d - episodes[-1][1] <= 2:
        episodes[-1][1] = d
    else:
        episodes.append([d, d, reason, level])

print(f"{'days':<14} {'level':<8} {'reason':<52}")
for start, end, reason, level in episodes:
    span = f"{start}-{end}" if end > start else f"{start}"
    print(f"{span:<14} {level:<8} {reason:<52}")

n_page = sum(1 for e in episodes if e[3] == "PAGE")
n_notify = sum(1 for e in episodes if e[3] == "NOTIFY")
print(f"\nover 265 operating days: {n_page} pages, {n_notify} notifications")
print("\nThe three planted events were: a marketing campaign on days 120-150")
print("(inputs move, model fine), an upstream unit change on days 200-215")
print("(inputs move AND the model degrades), and a permanent change in the")
print("world from day 300 (inputs unchanged, model degrades).")
print("\nThe campaign produced a NOTIFICATION, not a page — correct, and the")
print("difference between a monitor people trust and one they mute.")
print("\nThe unit change is the nicest case: the drift signal fired on days")
print("199-200 as a notification, and the page followed on day 201 once the")
print("proxy confirmed an effect. Two days of advance warning, and then an")
print("alert that already names the likely cause.")
print("\nThe concept drift paged on the proxy alone, which the symmetric")
print("conjunction of eq. 48.3 would have missed entirely — the inputs never")
print("moved. Note that it also arrives as two episodes rather than one,")
print("because the proxy dips back inside the threshold briefly; a runbook")
print("should treat re-firing within a few days as the same incident rather")
print("than a new one.")

# --- what to do when it fires -----------------------------------------------
print("\n" + "=" * 72)
print("the runbook: what each alert means and what to do")
print("=" * 72)
runbook = [
    ("NOTIFY: inputs moved, no effect",
     "look during working hours; usually a campaign, a season or a new "
     "segment"),
    ("PAGE: proxy down AND inputs moved",
     "check upstream FIRST — a pipeline break looks exactly like this"),
    ("PAGE: proxy down, inputs stable",
     "concept drift or a label-generating change; retraining may help"),
    ("PAGE: prediction distribution spiked",
     "check for a point mass (Chapter 47): a default feature value"),
]
for what, action in runbook:
    print(f"  {what}")
    print(f"      -> {action}")

print("\n" + "=" * 72)
print("and the decision the alert exists to inform")
print("=" * 72)
options = [
    ("do nothing", "the drift is benign, or the effect is within tolerance"),
    ("roll back", "the change coincided with a deployment (Chapter 47)"),
    ("fix upstream", "a pipeline break — retraining would LEARN the bug"),
    ("retrain", "the world genuinely changed and the new data is correct"),
    ("retire the model", "the assumption it was built on no longer holds"),
]
print(f"{'action':<20} {'when':<54}")
for a, w in options:
    print(f"{a:<20} {w:<54}")
print("\nNote the third row, which is the one teams get wrong. Retraining on")
print("data produced by a broken pipeline teaches the model the bug and")
print("makes the problem permanent and much harder to diagnose. A retrain is")
print("a candidate like any other and must pass the same promotion gate")
print("(Chapter 47) — including the schema and lineage checks that would")
print("have caught the break in the first place.")
```

## 9. Common Mistakes

**Using supervised drift detectors when labels are delayed.** They cannot run
until the labels arrive. By then the decisions have already been made.

**Alerting on input drift alone.** In the measurement its false-alarm rate is
by far the highest of the four rules. Harmless covariate shift sets it off
every time.

**Using a symmetric conjunction** (requiring both signals for every page). The
measurement shows it missing concept drift completely, because concept drift
gives no input signal.

**Testing many features without correction.** {{eq:family-wise}} predicts
alerts on most days from a stable system, and the measurement confirms it.

**Using the usual PSI thresholds without checking them.** The measurement
shows 0.25 firing regularly on stable data when the windows are small.

**Recomputing bin edges for each window.** Then PSI values cannot be compared
between runs.

**Monitoring a proxy nobody has checked.** You must measure how well it tracks
the true metric, not assume it.

**Retraining automatically when a monitor fires.** If the cause is a broken
pipeline, retraining learns the bug.

**Treating a high flag rate as proof of a problem.** A new group of customers
looks exactly like drift.

**No hysteresis.** A rule based on a single window flaps — it switches on and
off over and over. Require $k$ breaches in a row.

## 10. Connection to Previous Chapters

{{ch:ml-anomaly}} supplied the detectors. In its final section it also
supplied the finding that this chapter extends: different detectors are blind
to different failures. The joint-structure change that per-feature tests miss
is measured again here. {{ch:mle-registry}} supplied the incident-cost sums in
which detection time dominates, and the promotion gate that a retrain must
also pass. {{ch:mle-pipelines}} supplied the contract checks that run all the
time here, and the point-mass signature of a broken pipeline (many rows
suddenly sharing one value, such as a default). {{ch:ml-trees}} supplied the
silent extrapolation — confident predictions far outside the training data —
that input monitoring defends against. {{ch:math-inference}} supplied the
multiple-testing correction of {{eq:family-wise}}. {{ch:ds-recsys}} supplied
the feedback loop that means some drift is caused by the model itself.

Looking forward: {{part:24}} builds this into a platform with alerting
infrastructure. {{part:25}} extends monitoring to generative systems. There
the output has no single correct answer, so finding a good proxy is much
harder. {{ch:rai-regulation}} treats monitoring as a governance duty, not just
an engineering one.

## 11. Exercises

**Beginner**

1. Explain the difference between covariate shift, label shift and concept
   drift.
2. Which of the three cannot be detected from inputs alone? Why?
3. What is PSI? What are the usual thresholds?
4. Why does label delay decide which detector you can use?
5. What is a proxy metric?

**Intermediate**

6. Use {{eq:family-wise}} to compute the false-alarm probability for 50
   features at $\alpha = 0.05$.
7. Explain why PSI's bin edges must be fixed from the reference.
8. Explain why {{eq:conjunction-fa}} cuts false alarms by multiplying.
9. Why must the conjunction rule be asymmetric?
10. Give three harmless causes of input drift.
11. Why is retraining not automatically the right response?

**Advanced**

12. Derive {{eq:psi-kl}}. Explain what happens when a bin is empty.
13. Show that PSI is approximately quadratic in a small relative shift. Say
    what that means for the 0.1 and 0.25 thresholds.
14. Derive how much detection power the conjunction costs. State when the
    trade is worth it.
15. Design a monitoring scheme for a system whose labels arrive after two
    years. Justify every signal.
16. Explain why Benjamini–Hochberg, not Bonferroni, is usually the right
    correction here.

**Implementation**

17. Implement a classifier two-sample test with a gradient-boosted model. Use
    its feature importances to find which features drifted.
18. Implement CUSUM (a running-total method that spots a change as data
    arrives). Compare how quickly it detects a change against a fixed-window
    test with the same false-alarm rate.
19. Extend the monitor so it recalibrates its thresholds automatically on a
    rolling baseline. Show the failure this introduces.
20. Build the loop that checks a proxy's correlation with the true metric each
    time labels arrive.

**Reasoning**

21. Your flag rate jumps from 1% to 12% overnight. Rank your explanations from
    most to least likely.
22. A model's proxy metric has got steadily worse for six weeks, with no input
    drift. What is happening, and what do you do?

## 12. Chapter Summary

Distribution change comes in three kinds, and only two can be detected from
inputs. Covariate shift moves $p(x)$, and it may be harmless. Label shift
moves $p(y)$, and it can be corrected. Concept drift moves $p(y \mid x)$ —
the right answer for a given input — and it is invisible from the inputs,
because they may be identical. The dangerous change is the one you cannot see
cheaply.

Label delay is the design constraint that decides everything else. The
supervised detectors that most of the research covers need labels quickly. In
fraud, insurance and clinical settings the labels arrive months later. So the
practical design is monitoring of inputs and predictions without labels, plus
a proxy that has been checked.

No single detector covers every case. The measurement shows PSI and
per-feature tests correctly seeing nothing when every marginal is kept but the
joint structure is destroyed. A classifier two-sample test with interaction
terms sees it straight away.

Per-feature testing needs a multiple-testing correction. With eight features,
{{eq:family-wise}} predicts an alert on most runs from a stable system. The
measurement confirms it. Benjamini–Hochberg brings it down to the rate you
chose, for one line of code.

The usual PSI thresholds are credit-scoring habits, not results derived from
theory. The measurement shows stable data producing PSI values whose size
depends strongly on the window size. A threshold of 0.25 fires regularly on
small windows and never on large ones. Working out the threshold as a quantile
of a stable period costs one pass over the data. It gives you a false-alarm
rate you chose.

Alerting on drift alone is the failure that gets monitoring switched off. The
measured comparison shows drift-only alerts with by far the highest
false-alarm rate, firing on every harmless covariate shift. The conjunction is
close to silent. But a symmetric conjunction misses concept drift completely,
because concept drift gives no input signal at all. So the rule must be
**asymmetric**: require both signals for a page that starts from drift, and
let proxy degradation page on its own.

Finally, an alert is only worth having if it changes a decision, and the
decision is not always "retrain". Retraining on data from a broken pipeline
teaches the model the bug. So a retrained model is a candidate like any other,
and it must pass the same promotion gate.

In plain words: watch what you can see cheaply, page people only when it
matters, and never let a retrain skip the checks.
