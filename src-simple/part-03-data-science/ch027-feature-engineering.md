---
id: ds-feature-eng
number: 27
part: III
tier: focused
status: reviewed
requires: [ds-eda, py-pandas]
provides: [one-hot-encoding, target-encoding, feature-engineering,
           feature-selection, feature-store]
citations: [automind2025]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Explain what feature engineering gives you, and when it stops mattering.
2. Encode categorical variables in the right way for how many distinct values
   they have.
3. Apply target encoding without leaking, by computing it out-of-fold.
4. Build aggregate, ratio, temporal and interaction features.
5. Transform skewed variables. Explain what each transform assumes.
6. Select features by filter, wrapper and embedded methods. Know how each one
   can fail.
7. Explain training-serving skew, and what a feature store solves.

## 2. Why This Matters

A *feature* is one input column the model learns from. *Feature engineering* is
building better input columns from the raw data. For tabular data (data in rows
and columns, like a spreadsheet), feature engineering is usually worth more than
your choice of model. Compare a simple linear model on well-built features with
gradient boosting (a strong tree-based model) on the raw columns. The linear
model often wins. And two different model types given the same good features
usually perform about the same ({{ch:ml-boosting}}).

Why? Because a feature carries knowledge the model cannot work out for itself.
A model sees `signup_date` and `last_login` as two separate numbers. It does
not know that their difference is *tenure* — how long the customer has been
with you — or that tenure predicts almost everything. A model can learn a
cut-off point on each number. It cannot invent the subtraction. When you supply
that subtraction, you are handing the model domain knowledge in a form it can
use. In plain words: you do the thinking the model cannot do.

Two warnings shape this chapter.

**Deep learning changed where this applies.** For text, images and audio,
features that a neural network learns on its own clearly beat hand-built ones.
Part VI onwards is largely about that. But for tabular data with tens of columns
and thousands of rows — which describes most business data — hand-built
features are still competitive and often better.

**Feature engineering is where leakage gets in.** *Leakage* means the model
sees information during training that it will not have when making real
predictions. Target encoding, aggregates computed over the full dataset, and any
feature that uses information from after the moment of prediction all leak. And
all of them look perfectly reasonable. That is why {{ch:ds-leakage}} is the very
next chapter.

## 3. Prerequisites

You need {{ch:ds-eda}} for what exploring the data tells you about which
features to build. You need {{ch:py-pandas}} for `groupby`/`transform`. And you
need {{ch:ds-cleaning}} for the rule "fit on the training data only". This
chapter depends on that rule completely.

## 4. Intuitive Explanation

### 4.1 A feature encodes knowledge

Say you want to predict *churn* — whether a customer will leave. The raw table
has `signup_date`, `last_login`, `total_spend`, `n_orders`.

A model can use those columns directly. What it cannot do is build these:

- **tenure** = today − signup_date
- **recency** = today − last_login
- **average order value** = total_spend / n_orders
- **order frequency** = n_orders / tenure
- **recency relative to their own norm** = recency / median gap between orders

Each one is simple arithmetic. Each one captures something a person knows about
how customers behave. The last one is the most valuable, and the least likely
for a model to discover on its own. It compares a user with *their own usual
pattern*, not with everyone else. A customer who normally orders every day and
has been silent for a week is worrying. A customer who orders once a month and
has been silent for a week is fine. The raw recency is the same; the meaning is
not.

Tree models can roughly copy a ratio by splitting many times. But they need far
more data to do it, and the result is a staircase rather than a smooth curve.
Linear models cannot represent a ratio at all.

### 4.2 The four families

Most useful features fall into four groups.

**Aggregates.** Statistics over a group: mean order value per customer, number
of transactions per merchant per day, standard deviation of a sensor reading per
hour. You compute them with `groupby`/`transform` ({{ch:py-pandas}}).

**Ratios and differences.** Rates, proportions, values per unit, and the gap
between a value and some reference point. The reference might be a group mean, a
previous value, or an expected value.

**Temporal.** Time since an event, time until a deadline, day of week, hour of
day, rolling statistics over a time window. These are almost always very
valuable. They are also almost always where leakage comes from.

**Interactions.** Products or combinations of features — for example, "is a new
customer AND ordered at night". Trees find these on their own if they are deep
enough. Linear models need you to supply them.

### 4.3 Encoding categories

A *categorical* variable takes values from a set of labels, such as cities or
product types. Models need numbers, so you must *encode* the labels. The right
encoding depends on {{term:cardinality}} — the number of distinct values:

{#tbl:encoding-choice caption="Encoding categorical variables by cardinality. The high-cardinality row is where leakage enters."}

| Cardinality | Encoding | Note |
|---|---|---|
| 2 | binary 0/1 | trivial |
| 3-15 | {{term:one-hot-encoding}} | safe, interpretable |
| 15-50 | one-hot, or grouping rare levels | width becomes a concern |
| 50-1000 | {{term:target-encoding}}, frequency encoding | **leakage risk** |
| >1000 | target encoding, hashing, or learned embeddings | ({{part:11}}) |

One-hot encoding makes one 0/1 column per category. *Ordinal* variables are the
exception to the table. These have a natural order, like small, medium, large.
Encode them as ordered integers, so you keep the order that one-hot would throw
away.

> WARNING: Never encode a *nominal* category (one with no natural order) as an
> arbitrary integer for a linear model or a distance-based model. Setting
> London=1, Leeds=2, Bristol=3 claims that Leeds sits between the other two,
> at the same distance from both. That is nonsense. Tree models put up with it,
> because they only split on cut-off points. But even there it forces arbitrary
> groupings.

### 4.4 Target encoding, and why it is dangerous

*Target encoding* replaces each category with the average target value for that
category. (The *target* is the thing you are predicting.) For example, each city
is replaced by the churn rate in that city. For columns with many categories, it
is compact and powerful.

It is also the easiest way of all to leak. Suppose a user ID appears only once,
and you encode it with that row's own target. Then the feature *is* the target.
Validation accuracy will look almost perfect. In production, performance will
fall to baseline — no better than guessing. It is like a student who marks their
own exam with the answer key in hand.

The fix has two parts, and you need both:

**Out-of-fold computation.** Split the data into folds (chunks). Compute each
row's encoding from the *other* folds, never from its own row.

**Smoothing toward the global mean.** A category seen only three times should
not get its raw mean, because that mean is mostly noise. Pull it toward the
overall average.

## 5. Formal Explanation

### 5.1 Smoothed target encoding

Take category $c$, with $n_c$ observations and mean target $\bar{y}_c$. The
global mean over all data is $\bar{y}$. The smoothed encoding is:

$$
\text{enc}(c) = \frac{n_c\,\bar{y}_c + m\,\bar{y}}{n_c + m}
$$ (eq:target-encoding)

The smoothing parameter $m$ is a *pseudo-count*. It acts like $m$ extra,
imaginary observations sitting at the global mean. Categories with $n_c \gg m$
(much more data than m) keep roughly their own mean. Categories with $n_c \ll m$
(much less data) get pulled toward the global mean.

This is exactly a Bayesian *posterior mean* — your best estimate after combining
a prior belief with data. The prior is centred on $\bar{y}$ and has strength
$m$. It is the shrinkage idea from {{ch:math-probability}}, applied to a rate per
category. In plain words: trust each category's own average only as much as its
data deserves.

How do you choose $m$? It is the category size at which you trust the category's
own mean exactly as much as the global mean — a half-and-half blend. Values of
10-50 are typical. Tune it by cross-validation, like any hyperparameter.

### 5.2 Out-of-fold encoding

$$
\text{enc}_i(c) = f\big(\{y_j : \text{cat}_j = c,\; j \notin \text{fold}(i)\}\big)
$$ (eq:out-of-fold-encoding)

Row $i$'s encoding uses only rows outside its own fold. At prediction time, you
compute the encoding from the *entire* training set, because test rows were never
part of it.

> IMPORTANT: This difference between training and prediction is deliberate and
> correct. During training, each row must be encoded without seeing its own
> target, or the feature leaks. At prediction time there is no such limit,
> because the new row added nothing to the statistics. The standard mistake is to
> get this backwards: using out-of-fold encoding at prediction time, or
> full-data encoding during training.

### 5.3 Transformations for skew

A *skewed* variable has a long tail on one side — a few very large values and
many small ones. Transforms reshape it.

{#tbl:transforms caption="Transformations for skewed variables, and what each requires."}

| Transform | Formula | Requires | Use for |
|---|---|---|---|
| log | $\log(x)$ | $x > 0$ | multiplicative, right-skewed |
| log1p | $\log(1+x)$ | $x \ge 0$ | counts with zeros |
| square root | $\sqrt{x}$ | $x \ge 0$ | mild skew, Poisson-like |
| Box-Cox | $(x^{\lambda}-1)/\lambda$ | $x > 0$ | fitted $\lambda$ |
| Yeo-Johnson | piecewise | any real | handles negatives |
| rank / quantile | to uniform or normal | any | robust; discards magnitude |

The log transform does most of the work, because so many quantities are
*multiplicative* — they grow by percentages, not by fixed amounts. Revenue,
income, session length, file size and city population are all roughly
*lognormal*. Taking the $\log$ makes them roughly normal (bell-shaped)
({{ch:math-functions}}).

A transform also changes what a linear model's coefficients mean. If you regress
$\log y$ on $x$, you are modelling *proportional* change. A coefficient of 0.05
means a 5% increase in $y$ for each unit of $x$ — not an increase of 0.05.

### 5.4 Feature selection

*Feature selection* means choosing which features to keep. There are three
families, each with its own costs and ways to fail.

**Filter.** Score each feature on its own and keep the top $k$. This is fast.
But it is blind to interactions and to repeats. A feature that is useless alone
but valuable in combination gets thrown out. Two identical features both score
highly and are both kept.

**Wrapper.** Try out subsets of features, training a model on each. Examples are
forward selection, backward elimination and recursive feature elimination. This
does find interactions. But it is expensive. And when there are many possible
subsets, it tends to overfit the selection score — it finds the subset that got
lucky.

**Embedded.** Selection happens while the model is being fitted. $L_1$
regularisation ({{ch:math-norms}}) pushes some coefficients to exactly zero,
which removes those features. Tree ensembles produce importance scores. This is
usually the best default: it costs nothing extra and handles repeated features.

> WARNING: Feature selection is a fitted step. It must happen **inside**
> cross-validation. If you select features on the full dataset and then
> cross-validate, your scores will be too optimistic, because the selection
> already saw the validation folds. {{ch:ds-leakage}} measures how big this
> effect can be. With enough noise features, it can create apparent signal out of
> pure noise.

### 5.5 Training-serving skew and feature stores

Suppose a feature is computed one way in a training notebook and another way in
production. Then the model was checked on inputs it will never actually receive.
This is {{term:training-serving-skew}}, and it is one of the most common ways
models fail in production.

Typical causes:

- a training aggregate computed over all history, while production computes it
  over 30 days;
- a timezone difference;
- a missing value (null) handled differently;
- a category cleaned up in one path and not the other.

A {{term:feature-store}} solves this. It defines each feature once and serves it
the same way to both training and production. The key property is the **single
definition**, not the infrastructure. For a small project, one shared library
function does the same job.

### 5.6 What automation has changed

Automated feature engineering — generating aggregates and combinations
systematically — is now mature. Agent frameworks (AI systems that take actions
on their own) can now propose features from a description of the problem
{{cite:automind2025}}.
{{maturity:EMERGING}}

These tools are good at listing every mechanical combination from the families
in {{sec:4-intuitive-explanation}}. What they do not know is why
`recency relative to that user's own median gap` matters — that comes from how
subscriptions work. They do not know which ratio the business actually cares
about. And they do not know when a proposed feature will not exist at prediction
time. The first two need domain knowledge. The last needs knowledge of how the
production system works. That last failure is the subject of {{ch:ds-leakage}}.
Automated generation makes it *more* likely, because it produces many
plausible-looking candidates very quickly.

## 6. Mathematical Foundation

### 6.1 Why smoothing is a posterior mean

Model the target for category $c$ as *Bernoulli* (a yes/no outcome) with rate
$\theta_c$. Put a *Beta* prior on that rate — a probability distribution over
rates between 0 and 1. Centre it on the global rate $\bar{y}$ with strength $m$:

$$
\theta_c \sim \text{Beta}\big(m\bar{y},\; m(1-\bar{y})\big)
$$

Now you observe $k$ successes in $n_c$ trials. The Beta and the Binomial fit
together neatly (*conjugacy*), so the posterior mean has a simple form:

$$
\E[\theta_c \mid \text{data}] = \frac{k + m\bar{y}}{n_c + m}
  = \frac{n_c\bar{y}_c + m\bar{y}}{n_c + m}
$$ (eq:posterior-mean-encoding)

This is exactly {{eq:target-encoding}}. The smoothing parameter is the prior's
strength, counted in imaginary observations. So the formula is not a rule of
thumb. It is the correct Bayesian answer.

The behaviour follows directly. As $n_c \to \infty$, the estimate approaches
$\bar{y}_c$ — with lots of data, trust the data. With $n_c = 0$ it is exactly
$\bar{y}$ — with no data, use the overall average. A category seen three times is
pulled hard toward the global mean. That is right, because three observations
carry little information.

### 6.2 How much a leaking encoding inflates the score

Suppose a categorical column has a different value on every row — a user ID, for
example. Encode it with the row's own target, and the feature equals the target
exactly.

A more realistic case: each category has $n_c$ rows and there is no smoothing.
The row's own target then makes up $1/n_c$ of its encoding. The correlation
between the encoding and the target is then about

$$
\rho \approx \sqrt{\frac{1}{n_c}}
$$ (eq:leak-correlation)

for a category that carries no real signal. At $n_c = 4$ that is a correlation of
0.5 with the target — created entirely by the leak. The model finds it.
Validation accuracy goes up. Production accuracy does not.

{{sec:7-implementation}} shows this on pure noise. A target-encoded column of
random IDs scores high accuracy on the training data, and chance-level accuracy
on held-out data.

### 6.3 What a log transform does to a relationship

If $y = a x^{b}$, then

$$
\log y = \log a + b \log x
$$ (eq:log-log)

A multiplicative *power* relationship becomes a straight line when you take logs
of both sides. This is why log transforms so often "fix" a curved scatter plot.
The real relationship was multiplicative, not additive.

Now take the log of only one side. Regressing $\log y$ on $x$ gives

$$
\log y = \alpha + \beta x
\quad\Longrightarrow\quad
\frac{\dd y / y}{\dd x} = \beta
$$ (eq:semi-log-interpretation)

So $\beta$ is a proportional change per unit of $x$. For small $\beta$ that is
about $100\beta$ percent. For example, 0.03 means about 3% per unit. Reporting
such a coefficient as an absolute effect is a common misreading.

## 7. Implementation

```python {tier=A name=feature-engineering}
"""Encodings, aggregates, transforms — and the leak that target encoding
creates when computed in-fold.
"""
import numpy as np
import pandas as pd

rng = np.random.default_rng(0)

# --- the four families, on a realistic table --------------------------------
n = 30_000
today = pd.Timestamp("2026-08-13")
df = pd.DataFrame({
    "user_id": rng.integers(1, 6000, n),
    "signup": today - pd.to_timedelta(rng.integers(30, 900, n), "D"),
    "last_order": today - pd.to_timedelta(rng.integers(0, 200, n), "D"),
    "n_orders": rng.poisson(8, n) + 1,
    "total_spend": rng.gamma(3, 90, n).round(2),
    "city": rng.choice([f"city_{i}" for i in range(120)], n),
})

feat = pd.DataFrame(index=df.index)
# temporal
feat["tenure_days"] = (today - df["signup"]).dt.days
feat["recency_days"] = (today - df["last_order"]).dt.days
feat["signup_dow"] = df["signup"].dt.dayofweek
# ratios
feat["avg_order_value"] = df["total_spend"] / df["n_orders"]
feat["orders_per_month"] = df["n_orders"] / (feat["tenure_days"] / 30.44)
# aggregates and self-relative features
feat["city_mean_spend"] = df.groupby("city")["total_spend"].transform("mean")
feat["spend_vs_city"] = df["total_spend"] / feat["city_mean_spend"]
feat["expected_gap"] = feat["tenure_days"] / df["n_orders"]
feat["recency_vs_own_gap"] = feat["recency_days"] / feat["expected_gap"]

print("engineered features:")
print(feat.describe().T[["mean", "std", "min", "max"]].round(2).to_string())
print("\nrecency_vs_own_gap compares each user against their OWN rhythm —")
print("the kind of feature a model cannot construct and a human can.")

# --- eq. 27.1: smoothed target encoding as a posterior mean -----------------
print("\n" + "=" * 72)
print("target encoding: smoothing is a Bayesian posterior mean (eq. 27.5)")
print("=" * 72)

target = (rng.random(n) < 0.25).astype(int)
global_mean = target.mean()

tmp = pd.DataFrame({"city": df["city"], "y": target})
stats_ = tmp.groupby("city")["y"].agg(["count", "mean"])

print(f"global mean = {global_mean:.4f}\n")
print(f"{'m':>5} " + " ".join(f"{f'n={k}':>9}" for k in (2, 5, 20, 100, 500)))
for m in (0, 5, 20, 100):
    row = []
    for nc in (2, 5, 20, 100, 500):
        raw = 0.60                                  # a category with a high raw mean
        enc = (nc * raw + m * global_mean) / (nc + m)
        row.append(f"{enc:>9.3f}")
    print(f"{m:>5} " + " ".join(row))
print("\nRows: smoothing strength m. Columns: category size. A category seen")
print("twice with a raw mean of 0.60 is pulled almost to the global mean at")
print("m=20; one seen 500 times keeps its own estimate. m is a pseudo-count.")

# --- eq. 27.4: in-fold target encoding leaks --------------------------------
print("\n" + "=" * 72)
print("target encoding computed IN-FOLD leaks — demonstrated on pure noise")
print("=" * 72)

m_rows = 8000
noise_id = rng.integers(0, m_rows // 4, m_rows)     # ~4 rows per category
y = (rng.random(m_rows) < 0.5).astype(int)          # NO relationship at all

frame = pd.DataFrame({"cat": noise_id, "y": y})
split = m_rows // 2
train, test = frame.iloc[:split].copy(), frame.iloc[split:].copy()

# WRONG: encode using the row's own target.
means = train.groupby("cat")["y"].mean()
train["enc_leaky"] = train["cat"].map(means)
test["enc_leaky"] = test["cat"].map(means).fillna(train["y"].mean())

# RIGHT: out-of-fold encoding (eq. 27.2).
K = 5
fold = rng.integers(0, K, len(train))
train["enc_oof"] = np.nan
for k in range(K):
    other = train[fold != k]
    fold_means = other.groupby("cat")["y"].mean()
    train.loc[fold == k, "enc_oof"] = (
        train.loc[fold == k, "cat"].map(fold_means).fillna(other["y"].mean()).values)
test["enc_oof"] = test["cat"].map(means).fillna(train["y"].mean())


def auc(scores, labels):
    order = np.argsort(scores)
    ranks = np.empty_like(order, dtype=float)
    ranks[order] = np.arange(1, len(scores) + 1)
    pos, neg = labels.sum(), (1 - labels).sum()
    return (ranks[labels == 1].sum() - pos * (pos + 1) / 2) / (pos * neg)


print(f"the target is a coin flip; the category is a random ID.\n")
print(f"{'encoding':<22} {'train AUC':>11} {'test AUC':>10} {'verdict'}")
for name, col in (("in-fold (leaky)", "enc_leaky"), ("out-of-fold", "enc_oof")):
    tr = auc(train[col].to_numpy(), train["y"].to_numpy())
    te = auc(test[col].to_numpy(), test["y"].to_numpy())
    verdict = "LEAK" if tr - te > 0.1 else "honest"
    print(f"{name:<22} {tr:>11.3f} {te:>10.3f} {verdict}")

print(f"\ncorr(leaky encoding, target) on train : "
      f"{np.corrcoef(train['enc_leaky'], train['y'])[0,1]:.3f}")
print(f"eq. 27.6 predicts about 1/sqrt(n_c) = "
      f"{1/np.sqrt(4):.3f} for ~4 rows per category")
print("\nThe in-fold encoding shows strong training signal on data with NO")
print("relationship whatsoever. Out-of-fold encoding shows chance on both.")

# --- eq. 27.7: log transforms linearise multiplicative relationships --------
print("\n" + "=" * 72)
print("log transforms")
print("=" * 72)
x = rng.uniform(1, 100, 20_000)
y_mult = 3.0 * x ** 1.7 * np.exp(rng.normal(0, 0.2, 20_000))

print(f"corr(x, y)             : {np.corrcoef(x, y_mult)[0,1]:.4f}")
print(f"corr(log x, log y)     : "
      f"{np.corrcoef(np.log(x), np.log(y_mult))[0,1]:.4f}   <- eq. 27.7")
slope, intercept = np.polyfit(np.log(x), np.log(y_mult), 1)
print(f"fitted exponent b      : {slope:.3f}  (true 1.700)")
print(f"fitted coefficient a   : {np.exp(intercept):.3f}  (true 3.000)")
print("\nThe relationship is exactly linear in log-log space, and the fitted")
print("parameters recover the generating process.")

# Separately: on a genuinely lognormal variable, log restores symmetry.
print("\non a lognormal variable (revenue, session length, file size):")
revenue = rng.lognormal(4.0, 1.1, 50_000)
for label, v in (("raw", revenue), ("log", np.log(revenue))):
    z = (v - v.mean()) / v.std()
    print(f"  {label:>4}: skew {float((z**3).mean()):+6.2f}, "
          f"mean/median {v.mean()/np.median(v):.2f}")
print("Log removes the skew because the variable IS multiplicative.")
print("\nNote it does not always help: log(y) above inherits the skew of")
print("log(x), because x was uniform rather than lognormal. A transform")
print("fixes skew when the generating process is multiplicative, not by fiat.")
```

## 8. Practical Example

Here is a feature pipeline that is fitted properly, does not leak, and computes
features the same way in training and in serving.

```python {tier=A name=feature-pipeline}
"""A feature pipeline with a single definition used by both paths.

The same function computes features for training and for a single serving
request, which is what eliminates training-serving skew (section 5.5).
"""
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

rng = np.random.default_rng(11)


@dataclass
class FeaturePipeline:
    """One definition, fitted on train, applied identically everywhere."""

    smoothing: float = 20.0
    n_folds: int = 5

    global_mean_: float = 0.0
    city_stats_: pd.DataFrame = field(default_factory=pd.DataFrame)
    fitted_: bool = False

    # ---- the single shared definition of the deterministic features -------
    @staticmethod
    def _base_features(df: pd.DataFrame, as_of: pd.Timestamp) -> pd.DataFrame:
        f = pd.DataFrame(index=df.index)
        f["tenure_days"] = (as_of - df["signup"]).dt.days
        f["recency_days"] = (as_of - df["last_order"]).dt.days
        f["avg_order_value"] = df["total_spend"] / df["n_orders"]
        f["orders_per_month"] = df["n_orders"] / np.maximum(
            f["tenure_days"] / 30.44, 0.1)
        f["expected_gap"] = f["tenure_days"] / df["n_orders"]
        f["recency_vs_own_gap"] = f["recency_days"] / np.maximum(
            f["expected_gap"], 1.0)
        f["log_spend"] = np.log1p(df["total_spend"])
        return f

    def fit(self, df: pd.DataFrame, y: np.ndarray,
            as_of: pd.Timestamp) -> "FeaturePipeline":
        self.global_mean_ = float(y.mean())
        tmp = pd.DataFrame({"city": df["city"].to_numpy(), "y": y})
        agg = tmp.groupby("city")["y"].agg(["count", "mean"])
        # eq. 27.1, computed on the full training set for use at serving time
        agg["enc"] = ((agg["count"] * agg["mean"]
                       + self.smoothing * self.global_mean_)
                      / (agg["count"] + self.smoothing))
        self.city_stats_ = agg
        self.fitted_ = True
        return self

    def transform_train(self, df, y, as_of) -> pd.DataFrame:
        """Training features: the city encoding is computed OUT OF FOLD."""
        if not self.fitted_:
            raise RuntimeError("fit first")
        f = self._base_features(df, as_of)
        fold = rng.integers(0, self.n_folds, len(df))
        enc = np.empty(len(df))
        for k in range(self.n_folds):
            mask = fold == k
            other = pd.DataFrame({"city": df["city"].to_numpy()[~mask],
                                  "y": y[~mask]})
            a = other.groupby("city")["y"].agg(["count", "mean"])
            gm = other["y"].mean()
            a["enc"] = (a["count"] * a["mean"] + self.smoothing * gm) / \
                       (a["count"] + self.smoothing)
            enc[mask] = pd.Series(df["city"].to_numpy()[mask]).map(
                a["enc"]).fillna(gm).to_numpy()
        f["city_target_enc"] = enc
        return f

    def transform_serve(self, df, as_of) -> pd.DataFrame:
        """Serving features: the encoding uses the FULL training statistics.

        This asymmetry is correct — a serving row contributed nothing to those
        statistics, so there is nothing to leak (section 5.2)."""
        if not self.fitted_:
            raise RuntimeError("fit first")
        f = self._base_features(df, as_of)
        f["city_target_enc"] = (df["city"].map(self.city_stats_["enc"])
                                .fillna(self.global_mean_).to_numpy())
        return f


# --- data ---------------------------------------------------------------------
def make(n, seed):
    r = np.random.default_rng(seed)
    as_of = pd.Timestamp("2026-08-13")
    d = pd.DataFrame({
        "signup": as_of - pd.to_timedelta(r.integers(40, 900, n), "D"),
        "last_order": as_of - pd.to_timedelta(r.integers(0, 250, n), "D"),
        "n_orders": r.poisson(7, n) + 1,
        "total_spend": r.gamma(3, 90, n).round(2),
        "city": r.choice([f"city_{i}" for i in range(60)], n),
    })
    tenure = (as_of - d["signup"]).dt.days
    recency = (as_of - d["last_order"]).dt.days
    p = 1 / (1 + np.exp(-(recency / np.maximum(tenure / d["n_orders"], 1) - 1.2)))
    return d, (r.random(n) < p).astype(int), as_of


train_df, y_train, as_of = make(12_000, 1)
serve_df, y_serve, _ = make(4_000, 2)

pipe = FeaturePipeline().fit(train_df, y_train, as_of)
F_train = pipe.transform_train(train_df, y_train, as_of)
F_serve = pipe.transform_serve(serve_df, as_of)

print("feature columns:", list(F_train.columns))
print(f"\ntrain shape {F_train.shape}, serve shape {F_serve.shape}")
print(f"same columns, same order: "
      f"{list(F_train.columns) == list(F_serve.columns)}")

# --- the point: one definition means no skew --------------------------------
print("\n" + "=" * 72)
print("no training-serving skew: the deterministic features are computed by")
print("the SAME function in both paths")
print("=" * 72)
single_row = serve_df.iloc[[0]]
batch_version = pipe.transform_serve(serve_df, as_of).iloc[[0]]
single_version = pipe.transform_serve(single_row, as_of)
matching = np.allclose(batch_version.to_numpy(), single_version.to_numpy())
print(f"batch and single-row serving produce identical features: {matching}")
assert matching

print(f"\n{'feature':<22} {'train mean':>12} {'serve mean':>12} {'ratio':>8}")
for c in F_train.columns:
    tr, se = F_train[c].mean(), F_serve[c].mean()
    print(f"{c:<22} {tr:>12.3f} {se:>12.3f} {se/tr:>8.3f}")
print("\nRatios near 1 indicate the two paths agree. A ratio far from 1 in")
print("production is the signature of training-serving skew, and monitoring")
print("it is cheap (Chapter 48).")

# --- unseen categories are handled explicitly -------------------------------
novel = serve_df.iloc[[0]].copy()
novel["city"] = "city_never_seen"
out = pipe.transform_serve(novel, as_of)
print(f"\nunseen city -> encoding falls back to the global mean "
      f"{out['city_target_enc'].iloc[0]:.4f} "
      f"(global {pipe.global_mean_:.4f})")
print("An explicit, tested fallback — not a silent NaN that fails downstream.")
```

## 9. Common Mistakes

**Target encoding in-fold.** This creates signal out of noise, as
{{sec:7-implementation}} shows.

**Target encoding without smoothing.** Small categories get pure noise as their
value.

**Selecting features on the full dataset before cross-validating.** The
selection already saw the validation folds, so the scores are too optimistic.

**One-hot encoding a column with very many categories.** You get thousands of
almost-empty columns.

**Integer-encoding nominal categories for a linear or distance-based model.**
This invents an order that does not exist.

**Computing aggregates over the whole dataset, including the future.** This is
temporal leakage ({{ch:ds-leakage}}).

**Using a feature that will not exist at prediction time.** This is the most
common production failure.

**Computing features differently in training and serving.** Use one definition
for both.

**Ignoring unseen categories at serving time.** New categories will turn up.
Decide on a fallback, implement it and test it.

**Log-transforming without checking for zeros or negatives.** The log of zero is
undefined. Use `log1p`, or Yeo-Johnson.

**Reporting a log-model coefficient as an absolute effect.** It is a
proportional effect ({{eq:semi-log-interpretation}}).

## 10. Connection to Previous Chapters

{{ch:ds-eda}} shows which features are worth building and which relationships
need a transform. {{ch:py-pandas}} supplies `groupby`/`transform`, which is how
you compute every aggregate and every feature relative to a group.
{{ch:ds-cleaning}} supplies the "fit on training data only" rule, which
{{sec:5-formal-explanation}} extends to encodings. {{ch:math-probability}}
supplies the Bayesian shrinkage that {{sec:6-mathematical-foundation}} shows
target smoothing really is. {{ch:math-norms}} supplies the $L_1$ penalty behind
embedded selection, and {{ch:math-functions}} the log transform.

Looking ahead: {{ch:ds-leakage}} follows directly, because the two most powerful
techniques here are also the two most common sources of leakage.
{{ch:ds-timeseries}} covers temporal features properly.

Beyond Part III: {{ch:ml-boosting}} discusses when feature engineering stops
paying off. {{part:6}} onward replaces it with learned representations for
unstructured data such as text and images. {{ch:mle-pipelines}} formalises the
pipeline from {{sec:8-practical-example}}.

## 11. Exercises

**Beginner**

1. Given `signup_date` and `order_date`, list five features you could build.
2. Which encoding would you use for a column with 4 categories? With 4,000?
3. Why does integer-encoding a nominal category hurt a linear model?
4. Compute the smoothed encoding for a category with 5 observations and mean
   0.8. The global mean is 0.3 and $m = 20$.
5. When would you use `log1p` instead of `log`?

**Intermediate**

6. Explain out-of-fold target encoding. Explain why prediction time is
   different.
7. Use {{eq:leak-correlation}} to predict the leaked correlation for categories
   that average 10 rows. Then check it.
8. Give a feature that is valuable in combination but useless alone. Which
   selection method finds it?
9. Explain training-serving skew with a concrete example. What symptom would
   you see?
10. Regressing $\log(\text{revenue})$ on `tenure` gives a coefficient of 0.02.
    What does it mean?
11. Why must feature selection happen inside cross-validation?

**Advanced**

12. Derive {{eq:posterior-mean-encoding}} from the Beta-Binomial posterior.
13. Derive {{eq:leak-correlation}} for a category of size $n_c$ with no real
    signal.
14. Compare filter, wrapper and embedded selection on cost, handling of
    interactions, and risk of overfitting. Say when each is the right choice.
15. Design a monitoring scheme for features that would catch training-serving
    skew in production. Say what you compare and how often.

**Implementation**

16. Implement smoothed out-of-fold target encoding as a class with `fit` and
    `transform`. Check that it does not leak on a pure-noise target.
17. Build automatic generation of aggregates over chosen group keys. Measure how
    many of the generated features survive an embedded selection.
18. Implement forward selection with cross-validation. Compare it with $L_1$ on
    the same data, for cost and for result.
19. Show the selection-leakage effect. On data with many noise features, select
    features on the full dataset and then inside CV. Report both scores.

**Reasoning**

20. Agents can generate hundreds of candidate features quickly. Does that make
    feature engineering easier, or more dangerous? Be specific.
21. Deep learning replaced feature engineering for text and images, but not for
    tabular data. Why?

## 12. Chapter Summary

A feature carries knowledge the model cannot work out for itself. For tabular
data this is often worth more than the choice of model. The most valuable
features compare something with its own usual pattern, not with the whole
population.

Four families cover most features: aggregates, ratios and differences, temporal
features, and interactions. Temporal features are the most valuable and the most
likely to leak.

Encoding depends on cardinality. Use one-hot for a handful of values, and target
encoding when there are many. Target encoding must be computed out-of-fold during
training and smoothed toward the global mean. The smoothing formula is exactly a
Bayesian posterior mean, with the smoothing parameter acting as a pseudo-count.
Target encoding computed in-fold creates signal out of pure noise. The fake
correlation is roughly $1/\sqrt{n_c}$ for a category of size $n_c$.

Training and serving deliberately differ. Training rows must be encoded without
seeing their own target. Serving rows may use the full training statistics,
because they added nothing to them.

Log transforms turn multiplicative relationships into straight lines. That is
why they so often straighten a curved scatter plot. They also change what a
coefficient means: from an absolute change to a proportional one.

Feature selection comes in filter, wrapper and embedded forms. Embedded is the
usual default. All of them must run inside cross-validation. Selection is a
fitted step, and selecting on the full dataset gives scores that are too
optimistic.

Training-serving skew — the same feature computed differently in the two paths —
is a common production failure. The fix is one shared definition, not any
particular piece of infrastructure.
