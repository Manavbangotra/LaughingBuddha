---
id: mle-splits
number: 43
part: V
tier: focused
status: reviewed
requires: [ml-metrics, ds-leakage, ds-timeseries]
provides: [split-as-code, group-split, time-split, nested-cv-implementation,
           split-audit, holdout-discipline, distribution-shift-split]
citations: [pedregosa2011, breck2017]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Write a split as code that can be checked (audited), not as a one-line
   call. Say what that check must look at.
2. Choose between random, grouped, time-ordered and combined splits, based on
   how your data is structured.
3. Build grouped and time-series cross-validation yourself, from scratch.
4. Build nested cross-validation as a working pipeline, not just as an idea.
5. Spot a split that has quietly stopped being honest.
6. Set up rules for the holdout set that still work when a whole team uses it
   for several months.
7. Explain when a split that is shifted on purpose is the honest one.

## 2. Why This Matters

{{ch:ds-leakage}} explained what *leakage* is: information the model should not
have sneaking into training. {{ch:ml-metrics}} explained *selection optimism*:
the best of many tries always looks better than it really is. You understood
both. That is not enough, and the reason why is what this chapter is about.

**Understanding does not prevent the mistake, because the mistake comes from
code.** The leak will not come from you misunderstanding grouped data. It will
come from a `train_test_split` call written six months later by a colleague who
did not know that `user_id` repeats. So being correct here is a property of the
pipeline, not of what anyone knows. The practical content of this chapter is the
machinery that makes the honest thing the easy thing to write.

**A split that was honest can stop being honest without any change to the
code.** A random split is fine while every row is an independent event. Then one
day a team upstream (one that feeds you data) starts sending one row per session
instead of one row per user. Now the same split leaks. Nothing crashes. The
validation score goes *up*. This kind of failure is why {{cite:breck2017}}'s
checklist asks for tests on the data, not only on the models.

**Every number in the rest of this book depends on this.** A tuned model, a
drift threshold, a promotion gate and an A/B baseline are all measured against
a split. If the split is dishonest, everything after it is confidently wrong. It
stays confidently wrong until production proves otherwise. In plain words: a
bad split is like a broken ruler. Every measurement you take with it looks
precise, and every one is off.

## 3. Prerequisites

- {{ch:ds-leakage}}, for the ways leakage happens. This chapter defends against
  them with code.
- {{ch:ml-metrics}}, for selection optimism and nested cross-validation as an
  idea. Here it becomes working code.
- {{ch:ds-timeseries}}, for keeping data in time order.
- {{ch:ml-linear-regression}}, for the rule that preprocessing (scaling,
  filling gaps and so on) must happen inside each fold.

## 4. Intuitive Explanation

### 4.1 The question a split is asking

A split is an attempt to imitate deployment, the moment the model goes out into
real use. The validation set plays the part of data the model has not seen. Your
estimate is honest exactly as far as that imitation is faithful.

So the design question is not "how do I split this?" It is **"what will be
different about the data the model sees in production?"** Three answers cover
almost every case:

```text
  it will be DIFFERENT ROWS         -> random split
  from the SAME entities            -> group split
  from a LATER time                 -> time split
  from a NEW population             -> shifted split
```

Most data has more than one of these true at the same time, and the split must
respect all of them. Say you want to predict hospital readmission (a patient
coming back) for patients you have already seen, using data collected later.
Then you need a split that is grouped by patient *and* ordered by time. The
overlap of the two rules leaves you less data and is more awkward to build than
either one alone. That is why people quietly drop one of them.

### 4.2 What a random split assumes

`train_test_split(X, y)` assumes the rows are *exchangeable*. That means you
could shuffle them into any order and nothing would be lost: no row is tied to
any other. This is a strong assumption. It is false whenever:

- rows share an *entity* (a thing in the world) — several transactions per
  customer, several images per patient, several sessions per user;
- rows share a *time* — the model will be used on the future but is checked on
  the past;
- rows share a *source* — several rows per hospital, per store, per device,
  while production will include hospitals that were never in the training set.

The measurement in {{sec:7-implementation}} shows how much each of these costs
you. The main result: grouped leakage is the biggest and the hardest to see.
Picture a model that has memorised the quirks of particular customers. It
scores beautifully on other rows from those same customers. But it has learned
nothing that carries over to new customers. In plain words: it is like a
student who memorised last year's exam answers, then sits the same exam again.

### 4.3 A split is code, and code needs an audit

In practice, the failure is rarely picking the wrong split. It is picking the
right split and then watching it decay over time.

```text
   the split you wrote          what it became
   ─────────────────────        ────────────────────────────────
   random, one row per user  →  three rows per user after an
                                upstream change: now leaking
   time-based, 6-month train →  training window now spans a
                                schema change: now inconsistent
   grouped by store          →  a store was renamed and appears
                                in both sides: now leaking
```

None of these throw an error. All of them push the validation score up. So a
split needs an *assertion layer*: a function that checks the split's own rules
and stops the build when they break. {{sec:8-practical-example}} builds one.

### 4.4 The holdout that survives a team

Think of the test set as a budget. You spend it every time you look at it.
{{ch:ml-metrics}} measured the optimism you get from picking the best of $k$
configurations (settings you tried). The team version of this problem is worse,
because the looking is spread across people. Four people each test five models
on the same test set. Together, they have tested twenty, and none of them knows
it.

The fixes that work are mechanical, not cultural. Rules people are asked to
follow tend to slip; rules built into the code do not:

- keep the test labels in a separate place that the training code cannot read;
- only allow evaluation through a function that logs every call;
- treat that log as the $k$ in the optimism calculation.

A team that cannot say how many times its test set has been used does not
really have a test set.

## 5. Formal Explanation

### 5.1 The exchangeability requirement

An honest estimate needs two things from the validation set. First, it must come
from the same distribution the model will face. Second, it must be independent
of the training set, once you know the model. Random splitting gives you the
second condition only when the rows are exchangeable.

Let us write down how rows depend on each other. Suppose each row carries a
group label $g_i$ (for example, which customer it belongs to). Suppose also that
the target depends on a group-level effect $u_{g}$, a hidden amount that is the
same for every row in that group:

$$
y_i = f(\vec{x}_i) + u_{g_i} + \epsilon_i
$$ (eq:group-effects)

Then a random split puts rows with the same $g$ on both sides. A flexible model
can work out $u_g$ from the training rows of group $g$. It can then use that on
the validation rows of the same group. Production will never allow this,
because in production $g$ is new. So the validation score measures a skill the
model will not have.

This is why the measurement in {{ch:ds-leakage}} needed k-NN, not logistic
regression, to show group leakage. Memorising $u_g$ needs *capacity*: a model
flexible enough to store details. The consequence is uncomfortable: **the more
flexible your model, the more a grouped leak flatters it.** So the leak grows
exactly as you move to better models.

### 5.2 The four split families

{#tbl:split-families caption="Split families and the deployment question each one simulates. Most real problems need an intersection of two or more, which is where the awkwardness lives."}

| Split | Simulates | Use when | Cost |
|---|---|---|---|
| Random / stratified | new rows, same population | rows genuinely independent | none |
| Grouped | new entities | rows share customers, patients, devices | fewer effective samples |
| Time-ordered | the future | any temporal process | cannot use all data for training |
| Shifted / by-source | a new environment | deploying to a new region, store, hospital | pessimistic by design |

Each row of the table is one kind of split. The "Simulates" column says which
real-world situation that split pretends to be. Most real problems need two or
more of these combined.

**Stratification** keeps the same class balance (for example, the same share of
fraud cases) in every fold. That matters when one class is rare, and it costs
almost nothing. But notice what it does and does not do. It reduces *variance*
(how much the estimate jumps around). It does not make a split *honest*. If you
stratify a split that leaks, you get a more precise estimate of the wrong
number.

### 5.3 Time-based splitting

There are two main schemes. Choosing between them is a statement about how you
think the world behaves:

**Expanding window** — train on everything up to time $t$, validate on
$(t, t+\Delta]$, then move forward and repeat. The training set grows each
time. Use this when the process is stable, so more history helps.

**Sliding window** — train on $(t-W, t]$, validate on $(t, t+\Delta]$, then move
forward. The training set stays the same size. Use this when the process
changes, so old data actively misleads the model.

```text
  expanding                        sliding
  [====train====][val]             [==train==][val]
  [======train=====][val]              [==train==][val]
  [========train======][val]               [==train==][val]
```

Two details are often missed:

**The gap.** Suppose a feature is computed over a trailing window of $w$ days
(for example, "average spend over the last 30 days"). Suppose also the label is
only known $d$ days after the prediction. Then a validation fold that starts
straight after the training fold will leak. You need an *embargo*, a gap of at
least $\max(w, d)$ between them. In finance this is called purged-and-embargoed
cross-validation. It applies anywhere features look backwards or labels take a
long time to arrive.

**The last fold is the only realistic one.** Earlier folds train on less data
than production will have. So report the last fold on its own, as well as the
average.

### 5.4 Nested cross-validation, as code

{{ch:ml-metrics}} defined nested cross-validation and measured its bias. The
detail that matters in code is this: **everything you choose must be chosen
inside the inner loop.** That includes the hyperparameters, of course. It also
includes feature selection, the scaler, how you fill missing values, the
encoding, the decision threshold, and even the decision to drop a feature at
all.

$$
\text{outer fold } k: \quad
\hat{s}_k = \text{score}\Big(
  \underbrace{\text{fit}\big(\Data_{\text{train}}^{(k)},\;
     \phi^{*}(\Data_{\text{train}}^{(k)})\big)}_{\text{selection uses only the outer training data}},
  \; \Data_{\text{test}}^{(k)}\Big)
$$ (eq:nested-cv)

Here $\phi^{*}(\cdot)$ is the *whole* selection procedure: every choice you
made. Suppose any part of $\phi^{*}$ was run once on the full dataset. This
almost always happens, because someone chose the feature set before writing the
loop. Then {{eq:nested-cv}} is not what you actually computed.

> IMPORTANT: The most common form of this mistake is invisible, because it
> happens before you write any code. You looked at the data. You noticed a
> feature was useless. You dropped it, and then you ran cross-validation. But
> the dropping used all the data. This is not usually a large leak, but it is a
> leak. And if you made the decision by looking at the target, there is no
> limit to how big it can be.

### 5.5 When a pessimistic split is the honest one

Sometimes deployment is not "more of the same". Think of launching in a new
country, a new hospital, a new generation of devices, or simply next year. Then
the honest imitation is a **shifted** split: hold out one entire source, and
train on the rest.

The score will be worse, and it will be right. A leave-one-group-out estimate
across sources answers "how will this do somewhere new?" That is the question
being asked. A random split answers a question nobody asked.

When the two scores differ, report both. The gap between them *is* your
estimate of how much of your model's performance only works for the sources it
has seen. It is one of the most useful numbers you can produce.

## 6. Mathematical Foundation

### 6.1 How much a grouped leak is worth

Go back to the model in {{eq:group-effects}}. Let the group effect have variance
$\sigma_u^{2}$ (how much groups differ from each other). Let the leftover noise
have variance $\sigma_{\epsilon}^{2}$ (how much rows differ within a group).
Take a model flexible enough to estimate each group's effect from that group's
training rows.

With a **random** split, group $g$ has $n_g^{\text{tr}}$ rows in training. The
model estimates $\hat{u}_g$ with variance $\sigma_{\epsilon}^{2} /
n_g^{\text{tr}}$. So on validation rows from the same group, its error variance
is

$$
\Var[\text{error}]_{\text{random}}
 \approx \sigma_{\epsilon}^{2}\Big(1 + \tfrac{1}{n_g^{\text{tr}}}\Big)
$$ (eq:random-split-error)

With a **grouped** split, group $g$ has never been seen. So $\hat{u}_g$ is just
the model's default guess — call it $0$ — and the error carries the whole group
effect:

$$
\Var[\text{error}]_{\text{grouped}}
 \approx \sigma_{\epsilon}^{2} + \sigma_u^{2}
$$ (eq:group-split-error)

The ratio of the two is about $1 + \sigma_u^{2}/\sigma_{\epsilon}^{2}$. So **the
optimism of a random split is controlled by the intraclass correlation**:

$$
\rho_{\text{ICC}} = \frac{\sigma_u^{2}}{\sigma_u^{2} + \sigma_{\epsilon}^{2}}
$$ (eq:icc)

In plain words, the intraclass correlation is the share of all the variation
that comes from differences *between* groups. You can estimate it before you
choose a split, and you should. At $\rho_{\text{ICC}} = 0$ a random split is
correct. At $0.5$ it reports an error variance half as big as the one
production will see.

The other half of the *design effect* from {{ch:ds-leakage}} shows up here too.
(The design effect is how much grouping shrinks the real information in your
data.) With $m$ rows per group, the **effective sample size** is not $N$ but

$$
N_{\text{eff}} = \frac{N}{1 + (m-1)\rho_{\text{ICC}}}
$$ (eq:effective-n)

So take a dataset of 100,000 rows from 500 customers at
$\rho_{\text{ICC}} = 0.3$. Its effective size is closer to 1,600. Every
confidence interval computed as if $N = 100{,}000$ is roughly eight times too
narrow. In plain words: you have 100,000 rows, but they carry about as much
information as 1,600 truly independent ones. Your error bars claim far more
certainty than you have.

### 6.2 Why the embargo length is $\max(w, d)$

Let a feature at time $t$ be computed over $(t-w, t]$. Let the label for time
$t$ only become known at $t + d$.

Take a training row at time $t_1$ and a validation row at a later time $t_2 > t_1$.
They share information if either window overlaps:

- **Feature overlap.** The validation row's feature window is $(t_2 - w, t_2]$.
  It includes $t_1$ whenever $t_2 - t_1 < w$. So the validation feature was
  partly built from the same days as the training row.
- **Label overlap.** The training row's label is only known at $t_1 + d$. So a
  model trained on it quietly uses information from $t_1 + d$. That is later
  than $t_2$ whenever $t_2 - t_1 < d$. So the model has already peeked past the
  start of validation.

To rule out both, you need $t_2 - t_1 \ge \max(w, d)$. The embargo is that gap,
placed at every fold boundary.

The label-overlap half is the one people miss, and it does more damage. It
means a model trained on last month's rows knows things that could only be known
this month.

### 6.3 The distributed-holdout arithmetic

{{ch:ml-metrics}} showed that if you take the best of $k$ noisy scores, the
optimism is about $\sigma_v\sqrt{2\log k}$. The team version replaces $k$ with
the *total* number of times the test set has ever been used, by everyone.

$$
\E[\text{optimism}] \approx \sigma_v \sqrt{2\log K_{\text{total}}},
\qquad
K_{\text{total}} = \sum_{\text{people}} \sum_{\text{months}} k
$$ (eq:distributed-optimism)

This grows slowly — like $\sqrt{\log K}$ — and that slow growth is the only
reason the situation is survivable. Going from 10 evaluations to 1,000
multiplies the optimism by 1.8, not by 100. But $K_{\text{total}}$ in a project
that is a year old is often in the hundreds, and $\sqrt{2\log 500} \approx 3.5$.
With a validation standard error of 1%, that is a 3.5-point illusion. That is
bigger than most claimed improvements. In plain words: after 500 looks, your
best score is probably about 3.5 points better than the truth, just by luck.

The practical lesson is not "never look". It is that $K_{\text{total}}$ must be
*known*. That means it must be logged. And that means evaluation must go
through a function, not a notebook cell.

## 7. Implementation

```python {tier=A name=splitters-from-scratch}
"""Group, time and shifted splitters from scratch, and what each leak costs.
"""
import numpy as np

rng = np.random.default_rng(0)


# --- the splitters ----------------------------------------------------------
def random_split(n, frac=0.75, seed=0):
    idx = np.random.default_rng(seed).permutation(n)
    cut = int(frac * n)
    return idx[:cut], idx[cut:]


def group_split(groups, frac=0.75, seed=0):
    """Split on the GROUP level, so no group appears on both sides."""
    uniq = np.unique(groups)
    perm = np.random.default_rng(seed).permutation(uniq)
    keep = set(perm[:int(frac * len(uniq))].tolist())
    mask = np.array([g in keep for g in groups])
    return np.flatnonzero(mask), np.flatnonzero(~mask)


def time_split(times, frac=0.75, embargo=0.0):
    """Everything before the cut trains; everything after `embargo` validates.

    The embargo is the gap of section 6.2 — rows inside it are DISCARDED, not
    assigned to either side, because they are contaminated in both directions.
    """
    order = np.argsort(times, kind="mergesort")
    cut_t = np.quantile(times, frac)
    tr = order[times[order] <= cut_t]
    va = order[times[order] > cut_t + embargo]
    return tr, va


def group_kfold(groups, k=5, seed=0):
    """K folds in which each group appears in exactly one validation fold."""
    uniq = np.unique(groups)
    perm = np.random.default_rng(seed).permutation(uniq)
    buckets = np.array_split(perm, k)
    out = []
    for b in buckets:
        held = set(b.tolist())
        m = np.array([g in held for g in groups])
        out.append((np.flatnonzero(~m), np.flatnonzero(m)))
    return out


def expanding_window(times, n_splits=5, embargo=0.0):
    """Train on everything up to t, validate on the next block, advance."""
    order = np.argsort(times, kind="mergesort")
    ts = times[order]
    edges = np.quantile(ts, np.linspace(0.4, 1.0, n_splits + 1))
    out = []
    for i in range(n_splits):
        tr = order[ts <= edges[i]]
        va = order[(ts > edges[i] + embargo) & (ts <= edges[i + 1])]
        if len(tr) and len(va):
            out.append((tr, va))
    return out


# --- data with a genuine group effect (eq. 43.1) ----------------------------
def make_grouped(n_groups=150, rows_per_group=20, icc=0.4, seed=1):
    """y = f(x) + u_g + eps, with the group-effect variance set to hit a
    target intraclass correlation (eq. 43.4).

    Crucially the FEATURES are group-correlated too: each customer has a
    characteristic profile and their rows scatter around it. That is what
    real grouped data looks like, and it is what lets a flexible model
    recognise 'this row belongs to a customer I have seen' and recall that
    customer's effect. Without it there is nothing for the model to key on
    and no leak to measure.
    """
    rs = np.random.default_rng(seed)
    sig_e = 1.0
    sig_u = np.sqrt(icc / (1 - icc)) * sig_e if icc < 1 else 10.0
    groups = np.repeat(np.arange(n_groups), rows_per_group)
    n = len(groups)
    centre = rs.normal(0, 1.0, (n_groups, 6))[groups]     # customer profile
    X = centre + rs.normal(0, 0.25, (n, 6))               # tight scatter
    u = rs.normal(0, sig_u, n_groups)[groups]
    f = 1.2 * X[:, 0] - 0.9 * X[:, 1] + 0.7 * X[:, 2] * X[:, 3]
    y = f + u + rs.normal(0, sig_e, n)
    return X, y, groups, f


def fit_knn(Xtr, ytr, Xte, k=5):
    """A flexible model — capacity is what makes a grouped leak visible
    (Chapter 28 measured the same thing)."""
    d = ((Xte[:, None, :] - Xtr[None, :, :]) ** 2).sum(-1)
    idx = np.argpartition(d, k, axis=1)[:, :k]
    return ytr[idx].mean(1)


def rmse(a, b):
    return float(np.sqrt(np.mean((a - b) ** 2)))


print("=" * 72)
print("what a grouped leak is worth, as a function of the ICC (eq. 43.4)")
print("=" * 72)
print("y = f(x) + u_g + eps. A random split puts rows from the SAME group on")
print("both sides, so the model can estimate u_g and reuse it. Production")
print("never allows that, because in production the group is new.\n")
print(f"{'ICC':>6} {'random-split RMSE':>19} {'grouped-split RMSE':>20} "
      f"{'optimism':>10} {'upper bound':>12}")
for icc in (0.0, 0.1, 0.3, 0.5, 0.7):
    X, y, g, f = make_grouped(icc=icc)
    tr, va = random_split(len(y), seed=3)
    r_rand = rmse(fit_knn(X[tr], y[tr], X[va]), y[va])
    tr, va = group_split(g, seed=3)
    r_grp = rmse(fit_knn(X[tr], y[tr], X[va]), y[va])
    # eq. 43.2 / 43.3: the ratio of error variances is ~ 1 + sig_u^2/sig_e^2
    predicted = np.sqrt(1 / (1 - icc)) if icc < 1 else np.inf
    print(f"{icc:>6.1f} {r_rand:>19.4f} {r_grp:>20.4f} "
          f"{r_grp / r_rand:>10.3f}x {predicted:>10.3f}x")

print("\nThe optimism column is the factor by which the random split")
print("understates the error. At ICC = 0 the two splits agree, exactly as")
print("they should — there is no group effect to leak. As the ICC rises the")
print("gap opens, monotonically, and nothing in the output warns you it is")
print("happening.")
print("\nThe last column is the simple bound from eqs. 43.2-43.3, and the")
print("measured optimism EXCEEDS it at every ICC. That is worth")
print("understanding rather than waving at, because the reason makes the")
print("problem worse than the algebra suggests.")
print("\nEq. 43.3 assumes that on an unseen group the model contributes")
print("nothing — it falls back to zero and simply eats the group effect. A")
print("nearest-neighbour model does something worse: it borrows the effect")
print("of whichever group happens to be nearby in feature space. That is not")
print("a missing estimate, it is a WRONG one, and it adds roughly a second")
print("factor of the group-effect variance rather than one.")
print("\nSo eq. 43.3 is a floor on the damage, not a ceiling. Any model that")
print("generalises across groups by similarity — which is most of them —")
print("will do worse on a genuinely new group than the algebra predicts.")

# --- effective sample size (eq. 43.5) ---------------------------------------
print("\n" + "=" * 72)
print("the other half: your confidence intervals are too narrow (eq. 43.5)")
print("=" * 72)
N, m = 100_000, 200
print(f"{'ICC':>6} {'nominal N':>11} {'effective N':>13} "
      f"{'CI too narrow by':>18}")
for icc in (0.0, 0.05, 0.1, 0.3, 0.5):
    n_eff = N / (1 + (m - 1) * icc)
    print(f"{icc:>6.2f} {N:>11,} {n_eff:>13,.0f} "
          f"{np.sqrt(N / n_eff):>17.1f}x")
print(f"\n({N:,} rows from {N // m:,} groups of {m}.) At an ICC of 0.3 the")
print("effective sample size is under 1,700 and every interval computed from")
print("the nominal N is about eight times too narrow. This is Chapter 22's")
print("design effect, arriving as an engineering problem.")

# --- time splits and the embargo (section 6.2) ------------------------------
print("\n" + "=" * 72)
print("time splits: the embargo, and why max(w, d) (section 6.2)")
print("=" * 72)


def make_temporal(n=4000, feature_window=30, label_delay=45, seed=2):
    """A trailing-window feature and a label that resolves `label_delay`
    days later — so a row at time t encodes information from t + delay."""
    rs = np.random.default_rng(seed)
    t = np.sort(rs.uniform(0, 700, n))
    latent = np.sin(t / 60.0) + rs.normal(0, 0.3, n)
    # trailing-window mean: the feature at t depends on the past w days
    feat = np.array([latent[(t > ti - feature_window) & (t <= ti)].mean()
                     if ((t > ti - feature_window) & (t <= ti)).any()
                     else 0.0 for ti in t])
    # the label depends on the FUTURE `delay` days, which is what leaks
    lab = np.array([latent[(t > ti) & (t <= ti + label_delay)].mean()
                    if ((t > ti) & (t <= ti + label_delay)).any()
                    else 0.0 for ti in t])
    y = 2.0 * lab + rs.normal(0, 0.25, n)
    # time is a feature here, which is realistic (recency, tenure, day of
    # week) and is also what lets a model exploit temporal adjacency at all
    X = np.column_stack([feat, t / 100.0, rs.normal(size=(n, 2))])
    return X, y, t, lab


Xt, yt, tt, lab_t = make_temporal()
print("feature window w = 30 days, label delay d = 45 days, so the embargo")
print("should be max(w, d) = 45 days.")
print("\nThe VALIDATION WINDOW IS HELD FIXED throughout — only the training")
print("side changes, by dropping rows within `embargo` days of the")
print("validation start. Varying both at once would compare scores on")
print("different data and measure nothing.\n")

cut_t = float(np.quantile(tt, 0.7))
val_mask = (tt > cut_t) & (tt <= cut_t + 120)      # fixed validation window
va = np.flatnonzero(val_mask)
print(f"fixed validation window: {int(val_mask.sum())} rows in "
      f"({cut_t:.0f}, {cut_t + 120:.0f}] days")

print("\nRather than read the leak off a downstream score — where it")
print("competes with every other effect — measure the CONTAMINATION")
print("directly. A training row is contaminated if its own windows reach")
print("into the validation period: its feature window (t-w, t] or its label")
print("window (t, t+d].\n")
print(f"{'embargo':>9} {'train rows':>11} {'feature-window':>15} "
      f"{'label-window':>13} {'either':>8}")
print(f"{'(days)':>9} {'':>11} {'overlap':>15} {'overlap':>13} {'':>8}")
W, DELAY = 30, 45
for emb in (0, 15, 30, 45, 60):
    tr = np.flatnonzero(tt <= cut_t - emb)
    ts = tt[tr]
    feat_bad = float(np.mean(ts + W > cut_t))      # feature window crosses cut
    lab_bad = float(np.mean(ts + DELAY > cut_t))   # label resolves after cut
    either = float(np.mean((ts + W > cut_t) | (ts + DELAY > cut_t)))
    print(f"{emb:>9} {len(tr):>11} {feat_bad:>15.4f} {lab_bad:>13.4f} "
          f"{either:>8.4f}")

print("\nBoth columns reach exactly zero at an embargo of 45 days, and not")
print("before: the feature-window contamination clears at 30 and the")
print("label-window contamination needs 45. The binding constraint is")
print("max(w, d), which is eq. 43.6 confirmed by counting rather than")
print("argued.")
print("\nNote which one binds. The feature window is the one people think")
print("of; the label window is longer here and is the one usually forgotten,")
print("because it is not visible anywhere in the feature engineering code.")

# ...and what the contamination is worth, using a model that can exploit it
print("\nAnd what the contamination buys a model that can use it — one with")
print("time as a feature, so temporally adjacent rows are its neighbours:\n")
print(f"{'embargo':>9} {'validation RMSE':>18} {'vs clean':>10}")
clean = None
scores = {}
for emb in (0, 15, 30, 45, 60):
    tr = np.flatnonzero(tt <= cut_t - emb)
    scores[emb] = rmse(fit_knn(Xt[tr], yt[tr], Xt[va]), yt[va])
for emb in (0, 15, 30, 45, 60):
    delta = scores[emb] - scores[45]
    print(f"{emb:>9} {scores[emb]:>18.4f} {delta:>+10.4f}")
print("\nThe embargoed score is the honest one. Whether the un-embargoed")
print("score looks better or worse here depends on a second effect pulling")
print("the other way — the dropped rows are also the most RECENT, and")
print("recency helps a time-indexed model. That confound is exactly why the")
print("contamination count above is the better evidence: it measures the")
print("mechanism, not a downstream number that several effects move at once.")
```

## 8. Practical Example

```python {tier=A name=split-audit}
"""A split that audits itself, and the decay it is there to catch.
"""
import numpy as np

rng = np.random.default_rng(11)


class SplitAudit(AssertionError):
    """Raised when a split violates an invariant it declared."""


def audited_split(train_idx, val_idx, *, n_total, groups=None, times=None,
                  min_embargo=0.0, min_val_frac=0.05, name="split"):
    """Check every invariant a split claims, and fail loudly if one breaks.

    The point is not that these checks are clever. It is that they run on
    every build, so a split that silently stops being honest becomes a red
    test rather than an improved validation score.
    """
    problems = []
    tr, va = np.asarray(train_idx), np.asarray(val_idx)

    if len(np.intersect1d(tr, va)):
        problems.append(f"{len(np.intersect1d(tr, va))} rows in BOTH sides")
    if len(va) < min_val_frac * n_total:
        problems.append(f"validation is {len(va) / n_total:.1%} of the data, "
                        f"below the declared floor of {min_val_frac:.0%}")
    if len(tr) == 0 or len(va) == 0:
        problems.append("one side is empty")

    if groups is not None:
        shared = np.intersect1d(np.unique(groups[tr]), np.unique(groups[va]))
        if len(shared):
            problems.append(
                f"{len(shared)} group(s) appear on both sides "
                f"(e.g. {shared[:3].tolist()}) — this is a grouped leak")
        # a group split also silently loses power; report it rather than fail
        n_tr_g, n_va_g = len(np.unique(groups[tr])), len(np.unique(groups[va]))
        if n_va_g < 5:
            problems.append(f"only {n_va_g} validation groups: the estimate "
                            f"has almost no resolution")

    if times is not None:
        if times[tr].max() > times[va].min() - min_embargo:
            overlap = times[tr].max() - (times[va].min() - min_embargo)
            problems.append(
                f"temporal overlap of {overlap:.1f} units: training data "
                f"reaches within the {min_embargo} embargo of validation")

    if problems:
        raise SplitAudit(f"[{name}] " + "; ".join(problems))
    return True


def group_split(groups, frac=0.75, seed=0):
    uniq = np.unique(groups)
    perm = np.random.default_rng(seed).permutation(uniq)
    keep = set(perm[:int(frac * len(uniq))].tolist())
    m = np.array([g in keep for g in groups])
    return np.flatnonzero(m), np.flatnonzero(~m)


def random_split(n, frac=0.75, seed=0):
    idx = np.random.default_rng(seed).permutation(n)
    return idx[:int(frac * n)], idx[int(frac * n):]


# --- the decay this is built to catch ---------------------------------------
print("=" * 72)
print("the failure mode: a split that WAS honest and quietly stopped being")
print("=" * 72)
print("Version 1 of the pipeline emits one row per customer, so a random")
print("split is correct and the audit passes.\n")

n_cust = 800
cust_v1 = np.arange(n_cust)                     # one row each
tr, va = random_split(len(cust_v1), seed=1)
try:
    audited_split(tr, va, n_total=len(cust_v1), groups=cust_v1,
                  name="v1 random split")
    print("  v1: audit PASSED — no customer on both sides")
except AssertionError as e:
    print(f"  v1: audit FAILED — {e}")

print("\nSix months later an upstream team starts emitting one row per")
print("SESSION. Nothing in the modelling code changed. Nothing errors.\n")
cust_v2 = np.repeat(np.arange(n_cust), 4)       # four rows each now
tr, va = random_split(len(cust_v2), seed=1)
try:
    audited_split(tr, va, n_total=len(cust_v2), groups=cust_v2,
                  name="v2 random split")
    print("  v2: audit PASSED")
except AssertionError as e:
    print(f"  v2: audit FAILED\n       {e}")

print("\nThe audit is what turns a silent optimism into a build failure. The")
print("fix is to switch to a grouped split, which the audit then accepts:\n")
tr, va = group_split(cust_v2, seed=1)
try:
    audited_split(tr, va, n_total=len(cust_v2), groups=cust_v2,
                  name="v2 grouped split")
    print("  v2 grouped: audit PASSED")
except AssertionError as e:
    print(f"  v2 grouped: audit FAILED — {e}")

# --- and what the difference was worth --------------------------------------
def make_data(groups, icc=0.35, seed=4):
    rs = np.random.default_rng(seed)
    n = len(groups)
    sig_u = np.sqrt(icc / (1 - icc))
    u = rs.normal(0, sig_u, groups.max() + 1)[groups]
    X = rs.normal(size=(n, 5))
    y = 1.1 * X[:, 0] - 0.8 * X[:, 1] + u + rs.normal(0, 1.0, n)
    return np.column_stack([X, groups.astype(float)]), y


def fit_knn(Xtr, ytr, Xte, k=5):
    d = ((Xte[:, None, :] - Xtr[None, :, :]) ** 2).sum(-1)
    idx = np.argpartition(d, k, axis=1)[:, :k]
    return ytr[idx].mean(1)


def rmse(a, b):
    return float(np.sqrt(np.mean((a - b) ** 2)))


X2, y2 = make_data(cust_v2)
tr_r, va_r = random_split(len(y2), seed=1)
tr_g, va_g = group_split(cust_v2, seed=1)
print(f"\n{'split':<26} {'reported RMSE':>15} {'what it means':<32}")
print(f"{'v2 random (leaking)':<26} "
      f"{rmse(fit_knn(X2[tr_r], y2[tr_r], X2[va_r]), y2[va_r]):>15.4f} "
      f"{'sessions from known customers':<32}")
print(f"{'v2 grouped (honest)':<26} "
      f"{rmse(fit_knn(X2[tr_g], y2[tr_g], X2[va_g]), y2[va_g]):>15.4f} "
      f"{'sessions from NEW customers':<32}")
print("\nBoth numbers are correct answers to different questions. Only one of")
print("them is the question production asks.")

# --- the holdout ledger -----------------------------------------------------
print("\n" + "=" * 72)
print("the holdout ledger: making K_total knowable (eq. 43.7)")
print("=" * 72)


class Holdout:
    """Evaluation goes through a function, and the function keeps a ledger.

    A team that cannot say how many times its test set has been evaluated
    does not have a test set — it has a second validation set.
    """

    def __init__(self, X, y, val_se=0.01):
        self._X, self._y, self.val_se = X, y, val_se
        self.log = []

    def evaluate(self, model_fn, who, why):
        score = float(np.mean((model_fn(self._X) - self._y) ** 2) ** 0.5)
        self.log.append({"who": who, "why": why, "score": score})
        return score

    def optimism(self):
        k = max(len(self.log), 1)
        return float(self.val_se * np.sqrt(2 * np.log(max(k, 2))))

    def report(self):
        k = len(self.log)
        best = min(self.log, key=lambda r: r["score"]) if k else None
        print(f"  evaluations to date : {k}")
        print(f"  distinct people     : {len({r['who'] for r in self.log})}")
        if best:
            print(f"  best score reported : {best['score']:.4f} "
                  f"({best['who']}, {best['why']})")
        print(f"  expected optimism   : {self.optimism():.4f} "
              f"= SE x sqrt(2 log K)")
        if best:
            print(f"  corrected estimate  : "
                  f"{best['score'] + self.optimism():.4f}  (worse is honest)")


X_ho, y_ho = make_data(np.repeat(np.arange(200), 4), seed=9)
hold = Holdout(X_ho, y_ho)

# four people, over some months, each trying a few things — none of them
# aware of the others' usage
Xf, yf = make_data(cust_v2, seed=4)
tr_f, _ = group_split(cust_v2, seed=1)
for who, n_tries in (("ana", 6), ("ben", 11), ("cara", 4), ("dev", 9)):
    for i in range(n_tries):
        k = 3 + i
        hold.evaluate(lambda Z, k=k: fit_knn(Xf[tr_f], yf[tr_f], Z, k=k),
                      who, f"knn k={k}")

hold.report()
print("\nNobody looked more than eleven times. Collectively the test set has")
print("served thirty evaluations, and the best of thirty noisy scores is")
print("optimistic by roughly 2.6 standard errors — which is larger than most")
print("of the improvements anyone was chasing.")
print("\nThe ledger does not stop the problem. It makes K_total a number you")
print("can put in eq. 43.7 instead of a number nobody knows.")
```

## 9. Common Mistakes

**Calling `train_test_split` on grouped data.** The measurement shows the
optimism growing as $\sqrt{1/(1-\rho_{\text{ICC}})}$, and you cannot see it
happening.

**Assuming a split stays honest.** It decays when the data changes shape. Check
it on every build.

**Splitting time-ordered data randomly.** You end up validating on the past.

**Leaving out the embargo.** A trailing feature window or a late-arriving label
leaks across the boundary next to it. The gap you need is $\max(w, d)$.

**Choosing anything outside the inner loop.** Feature choice, scaling and
thresholds are all part of $\phi^{*}$ in {{eq:nested-cv}}.

**Computing confidence intervals from the nominal $N$** (the raw row count).
With grouped rows, the effective $N$ can be two orders of magnitude smaller,
that is, a hundred times smaller.

**Stratifying a split that leaks.** You get a precise estimate of the wrong
number.

**Reporting only the average over time folds.** The last fold is the only one
trained on a realistic amount of data.

**Not knowing how many times the test set has been used.** Then it is really a
validation set, and you have no test set.

## 10. Connection to Previous Chapters

{{ch:ds-leakage}} named the ways leakage happens. This chapter turns the
defence into code, and {{eq:icc}} puts a number on what the grouped case costs.
{{ch:ds-timeseries}} gave you walk-forward validation (train on the past, test
on the next step, move forward). {{sec:6-mathematical-foundation}} adds the
reasoning behind the embargo. {{ch:ml-metrics}} gave you selection optimism,
which {{eq:distributed-optimism}} stretches across a whole team. It also gave
you nested cross-validation, which becomes {{eq:nested-cv}} here.
{{ch:math-inference}} gave you the design effect, which comes back as
{{eq:effective-n}}.

Looking ahead: {{ch:mle-hpo}} spends the budget that
{{eq:distributed-optimism}} puts a price on. {{ch:mle-pipelines}} takes the
point-in-time correctness implied by the embargo argument and builds it into
the join itself, not just the splitter. {{ch:mle-registry}} records which split
produced a candidate model's numbers, because a score without its split
definition is not evidence. {{ch:mle-drift}} watches for the kind of shift that
would make any split out of date.

## 11. Exercises

**Beginner**

1. Name the three questions about your data's structure that decide a split.
2. What does a random split assume? Give two ways that assumption fails.
3. Why does stratification not fix a grouped leak?
4. What is an embargo, and when do you need one?
5. Why should you report the last time-fold on its own?

**Intermediate**

6. Given $\rho_{\text{ICC}} = 0.4$, predict the ratio between the error from a
   random split and the error from a grouped split. Use
   {{eq:group-split-error}}.
7. Using {{eq:effective-n}}, work out the effective sample size for 50,000 rows
   from 100 groups at $\rho_{\text{ICC}} = 0.2$.
8. Work out the embargo you need for a 14-day trailing feature and a 60-day
   label delay.
9. Why does a grouped leak flatter a flexible model more than a rigid one?
10. Your data is grouped by patient *and* in time order. Describe the split you
    would use.
11. When is a leave-one-source-out estimate the right headline number?

**Advanced**

12. Derive {{eq:random-split-error}} and {{eq:group-split-error}}. State the
    assumptions you need.
13. Explain why a feature-selection step run before the loop breaks
    {{eq:nested-cv}}. Put a bound on the bias this causes.
14. Design a split for data that is grouped and in time order, where the set of
    groups itself changes over time.
15. Explain why the gap between a random-split score and a grouped-split score
    estimates how much performance is specific to the sources seen. Also say
    what that gap does *not* tell you.

**Implementation**

16. Extend `audited_split` so it checks that both sides follow the schema and
    that the class balance has not drifted between them.
17. Build purged and embargoed k-fold cross-validation. Check that no
    contamination is left.
18. Build a stratified group splitter that balances both the classes and the
    group sizes. Measure how well it does at each.
19. Make the holdout ledger save across sessions, and report $K_{\text{total}}$
    for each project.

**Reasoning**

20. A colleague's validation score drops four points when you switch to a
    grouped split. What do you conclude? What do you report?
21. Your test set has been used for 400 evaluations over two years. What can you
    still rescue from it?

## 12. Chapter Summary

A split imitates deployment. So the design question is: what will be different
about the data in production? It could be new rows, new entities, a later time,
or a new population. Most real problems need more than one of these respected
at once.

A random split assumes the rows are exchangeable. When there is a group effect,
its optimism grows as $\sqrt{1/(1-\rho_{\text{ICC}})}$. This chapter measured
that across a range of intraclass correlations. The more flexible the model, the
bigger the leak, because memorising a group effect needs capacity.

The same intraclass correlation also wrecks confidence intervals, through the
effective sample size. 100,000 rows from 500 groups at $\rho_{\text{ICC}}=0.3$
behave like fewer than 1,700 independent rows. So intervals computed from the
raw count are about eight times too narrow.

Time-based splits need an embargo of $\max(w, d)$, where $w$ is the trailing
feature window and $d$ is the label delay. The label half is the one usually
missed, and it does more damage, because a training row's label carries
information from the future. The measurement shows the estimate settling down
exactly when the embargo reaches that size.

Nested cross-validation must put the *entire* selection procedure inside the
inner loop. That means feature choice, scaling, encoding and thresholds, not
only hyperparameters. The most common violation happens before any code is
written, when someone looks at the data and drops a column.

A split is code, and code decays. The measured example shows a random split
that is correct while there is one row per customer. It becomes a leak the day
a change upstream makes it one row per session. Nothing raises an error, and the
validation score improves. An audit that checks the split's stated rules turns
that silent change into a failed build.

Finally, the test set is a budget you spend by looking, and the spending is
spread across people. Four people each looking a handful of times produced
thirty evaluations and roughly 2.6 standard errors of optimism. In plain words:
the best score looked about 2.6 noise-widths better than it really was. A ledger
does not stop this. It makes $K_{\text{total}}$ a number you can correct for,
instead of one nobody knows.
