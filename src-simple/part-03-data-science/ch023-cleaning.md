---
id: ds-cleaning
number: 23
part: III
tier: focused
status: reviewed
requires: [ds-collection, py-pandas]
provides: [outlier, robust-statistic, winsorisation, cardinality]
citations: [wickham2014]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Sort missing data into MCAR, MAR or MNAR. Explain why the type decides what
   is safe to do.
2. Choose an imputation strategy (a way of filling in missing values), give a
   reason for it, and know what it distorts.
3. Tell apart the four reasons a value can be an outlier, and respond to each
   one correctly.
4. Use robust statistics, and explain the breakdown point.
5. Classify feature types correctly, including the cases that look numeric
   but are not.
6. Reshape data into tidy form, and say which tools need it.
7. Build a cleaning pipeline that is reproducible and fitted on training data
   only.

## 2. Why This Matters

Cleaning is the largest single block of effort on a real project
({{ch:ds-what-it-is}}). It is also where the most important silent decisions
get made.

Cleaning is dangerous because its decisions are *invisible in the output*.
Some examples:

- Drop the rows with missing income, and your model is now only about people
  who are willing to tell you their income.
- Fill missing values with the mean, and you have shrunk the variance and
  weakened (attenuated) every correlation ({{ch:math-covariance}}).
- Remove outliers using a fixed z-score cut-off (a rule like "more than three
  standard deviations from the mean"), and you may have deleted exactly the
  fraud cases you were trying to find.

None of these raise an error. All of them change the answer.

The second danger is that cleaning is where leakage most often gets in.
Leakage means information from the test set sneaks into training. Suppose you
fit an imputer, a scaler or an encoder on the full dataset before you split
it into training and test sets. Then test-set information leaks into training.
The validation score you get is too optimistic, by an amount you cannot
estimate ({{ch:ds-leakage}}).

So this chapter does not teach a set of recipes. It teaches one discipline:
**for every cleaning decision, state why, and make it a fitted transformation
rather than an edit.**

In plain words: do not just change the data by hand. Write a step that learns
what to do from the training data, and then applies the same rule everywhere.

## 3. Prerequisites

You need {{ch:ds-collection}} for provenance (where data came from) and data
contracts. You need {{ch:py-pandas}} for how missing data and dtypes (column
data types) work in pandas. You need {{ch:math-covariance}} for what
imputation does to variance and correlation.

## 4. Intuitive Explanation

### 4.1 Missingness has a mechanism

The key question about a missing value is never *how many* are missing. It is
*why* they are missing. There are three standard types, and each needs a
different response.

**MCAR — missing completely at random.** The chance of a value being missing
has nothing to do with anything. For example, a sensor dropped data packets at
random. If you drop those rows, you lose some precision, but you add no bias.

**MAR — missing at random.** Whether a value is missing depends on *other
variables you can see*. For example, older users skip the income question more
often, and you know their age. If you take the observed variables into account,
the missingness can be handled. So filling in values with a model works.

**MNAR — missing not at random.** Whether a value is missing depends on *the
missing value itself*. For example, high earners decline to state their income.
This is the hard case. No method that fills in values from the observed data
can recover it, because the information is missing in a consistent, one-sided
way.

```text
MCAR   missingness ⊥ everything          drop is unbiased
MAR    missingness ← observed vars       impute conditionally
MNAR   missingness ← the missing value   cannot be fixed from the data
```

> IMPORTANT: You cannot tell MAR from MNAR using the data alone. The
> information that would tell them apart is, by definition, the part you do
> not see. It is a claim about the data-generating process
> ({{ch:ds-what-it-is}}). If you cannot rule out MNAR, the honest response is
> an indicator column plus a warning in your report. A cleverer imputation
> method is not the answer.

### 4.2 Missingness is often the signal

Often a better response than filling in the value is to keep the fact that it
was missing:

```python {tier=C name=missingness-indicator}
df["income_missing"] = df["income"].isna().astype(int)
df["income"] = df["income"].fillna(df["income"].median())
```

Now you have two columns instead of one. The model can learn from the value,
and also from whether it was absent. If missingness carries information (and
under MAR and MNAR it does), that information is kept rather than destroyed.

In plain words: "this customer refused to give their income" can itself be a
useful fact.

This costs one extra column, and it is almost always worth it.

### 4.3 Four kinds of outlier

An {{term:outlier}} is a value far away from the rest. What you should do
depends entirely on which of four things it is. And statistics alone cannot
tell you which:

{#tbl:outlier-kinds caption="The four reasons a value is extreme. Only the first two justify removal, and telling them apart requires knowing the domain."}

| Kind | Example | Response |
|---|---|---|
| Data error | age = 999, a sentinel | fix or remove |
| Unit error | height 1.8 vs 180 | convert |
| Rare genuine event | a £2m order | **keep** — often the point |
| Different population | a bot in human traffic | segment, or exclude explicitly |

A sentinel is a special code used to mean "unknown", such as 999 for age. A
unit error is, for example, a height of 1.8 (metres) mixed in with heights of
180 (centimetres).

The third row is where automatic outlier removal does the most damage. In
fraud detection, anomaly detection and risk modelling, the extreme values *are
the signal*. A pipeline that clips everything beyond three standard deviations
deletes the very cases the project exists to find.

### 4.4 Feature types

If you get the type wrong, things go wrong silently:

- **Numeric continuous**: height, revenue. Arithmetic makes sense.
- **Numeric discrete**: counts. Arithmetic makes sense, and the values are
  whole numbers.
- **Ordinal**: small/medium/large. The order matters, but the spacing does
  not.
- **Nominal**: country, colour. There is no order at all.
- **Numeric-looking but nominal**: postcodes, user IDs, phone numbers.

The last group is the trap. Store a postcode as an integer, and any model that
receives it will average it, scale it and split on it. Every one of those
operations is meaningless. What is the average of two postcodes? The same goes
for a category encoded as 1, 2, 3. That encoding invents an order and a
spacing that do not exist.

Ordinals need care in the other direction. Encoding small/medium/large as
0/1/2 claims that the gap from small to medium equals the gap from medium to
large. That may be false. But it is often a reasonable approximation. And it is
better than throwing the order away completely with one-hot encoding (one
separate yes/no column per category).

## 5. Formal Explanation

### 5.1 Imputation strategies

{#tbl:imputation caption="Imputation strategies, what each assumes, and what each distorts."}

| Strategy | Assumes | Distorts |
|---|---|---|
| Drop rows | MCAR | sample size; bias if not MCAR |
| Drop column | mostly missing | discards any signal it held |
| Mean / median | MCAR or MAR | **shrinks variance, attenuates correlation** |
| Mode (categorical) | MCAR | inflates the majority category |
| Constant sentinel | absence is meaningful | invents a value; needs a model that can use it |
| Forward fill | value persists over time | **leaks the future if applied before sorting** |
| Model-based (kNN, iterative) | MAR | understates uncertainty; can leak |
| Indicator + simple fill | anything | one extra column |

The last row is the sensible default. It works whatever the mechanism is,
because it does not try to guess the missing value. It just records that the
value was absent, and lets the model decide what that means.

### 5.2 What mean imputation does

Suppose you fill in missing values with the mean of the observed values. The
mean stays the same, but the variance (the spread) shrinks. Say a fraction $f$
of the values are missing and you replace them with the observed mean. The
variance of the completed variable is

$$
\Var_{\text{imputed}} = (1 - f)\,\Var_{\text{observed}}
$$ (eq:imputation-variance)

This is because the filled-in values sit exactly at the mean. They add zero to
the spread.

The effect on correlation follows from this. Recall that
$\rho = \Cov(X,Y)/(\sigma_X\sigma_Y)$ ({{ch:math-covariance}}). The filled-in
rows add nothing to the covariance either. So the correlation is weakened by
about

$$
\rho_{\text{imputed}} \approx \rho_{\text{true}}\sqrt{1 - f}
$$ (eq:correlation-attenuation)

At 20% missing, correlations shrink by about 11%. At 50% missing, they shrink by
29%. The model then sees a weaker relationship than really exists. Every
coefficient it learns further down the line is biased toward zero.
{{sec:7-implementation}} measures both effects.

In plain words: filling gaps with the average makes the data look calmer and
less connected than it really is.

### 5.3 Robust statistics

A {{term:robust-statistic}} is one that resists contamination by bad values.
You measure this with the **breakdown point**. That is the fraction of
observations that can be wildly wrong before the statistic can be dragged to
any value at all.

{#tbl:breakdown caption="Breakdown points. One bad value is enough to destroy the mean; half the data must be corrupted to destroy the median."}

| Statistic | Breakdown point |
|---|---|
| Mean | 0% — one point moves it arbitrarily |
| Standard deviation | 0% |
| Median | 50% |
| Interquartile range | 25% |
| Median absolute deviation | 50% |
| Trimmed mean (10%) | 10% |

In plain words: one billionaire walking into a café changes the average
income of the customers enormously. The median income barely moves.

This matters directly for finding outliers. The z-score rule uses the mean and
the standard deviation. But the outliers themselves have already corrupted
both of those. This effect is called **masking**. The robust alternative uses
the median and the median absolute deviation (MAD, the typical distance from
the median):

$$
\text{MAD} = \operatorname{median}\big(\lvert x_i - \operatorname{median}(x) \rvert\big)
$$ (eq:mad)

$$
z_{\text{robust}} = \frac{0.6745\,(x_i - \operatorname{median}(x))}{\text{MAD}}
$$ (eq:robust-z)

The constant $0.6745$ is a scaling factor. It makes the MAD match the standard
deviation when the data is normally distributed. So you can read the robust
score on the same scale as an ordinary z-score.

### 5.4 Tidy data

{{cite:wickham2014}} defines a target shape for tables of data:

1. Each variable is a column.
2. Each observation is a row.
3. Each type of observational unit is a table.

{{term:tidy-data}} matters because most tools assume it. Plotting libraries,
statistical models and `groupby` all expect one row per observation. Here are
common violations and their fixes:

- **Column headers are values** (`2023`, `2024` as columns) → `melt`. Melting
  turns those columns into rows.
- **Several variables in one column** (`"height_cm"`, `"weight_kg"` stacked) →
  split, then `pivot`.
- **Variables in both rows and columns** → separate them, then `pivot`.
- **Several observational units in one table** → split into several tables.

### 5.5 Cleaning as a fitted transformation

This is the most important structural point in the chapter.

Many cleaning steps compute something from the data. Examples are a mean used
for filling gaps, a median used for outlier bounds, the set of known
categories, or a scaler's statistics. Each of these is a **parameter learned
from the data**. So you must fit it on the training set only, and then apply it
to the validation and test sets, exactly like a model.

```python {tier=C name=fit-transform-discipline}
# WRONG: statistics computed over everything, then split
df["income"] = df["income"].fillna(df["income"].median())
train, test = split(df)

# RIGHT: split first, fit on train, apply to both
train, test = split(df)
median = train["income"].median()          # a fitted parameter
train["income"] = train["income"].fillna(median)
test["income"] = test["income"].fillna(median)
```

The first version leaks the test set's distribution into training. For a
median, the effect is usually small. For quantities computed from the target,
it can be large ({{ch:ds-feature-eng}}). But your discipline should not depend
on estimating how much you got away with.

## 6. Mathematical Foundation

### 6.1 Deriving the variance shrinkage

Take $n$ values. Over the $m = (1-f)n$ observed entries, the mean is $\mu$ and
the variance is $\sigma^{2}$. Replace the $fn$ missing entries with $\mu$.

The completed mean does not change, because the added values equal the mean.
The completed variance is

$$
\Var_{\text{imp}} = \frac{1}{n}\left[\sum_{\text{observed}}(x_i - \mu)^{2}
  + \sum_{\text{imputed}}(\mu - \mu)^{2}\right]
= \frac{m\sigma^{2}}{n} = (1-f)\sigma^{2}
$$ (eq:variance-shrinkage-derivation)

The filled-in terms add exactly zero. Every filled-in point sits exactly at
the mean, which is the one place that adds nothing to the spread. But they still
count in the denominator. So the same total spread is divided among more
points, and the variance shrinks.

The same argument works for the covariance. The filled-in rows have zero
deviation in the filled-in variable. So they add nothing to $\Cov(X, Y)$, but
they still count in $n$. With missing values in $X$ only:

$$
\Cov_{\text{imp}} = (1 - f)\Cov_{\text{true}},
\qquad
\sigma_{X,\text{imp}} = \sqrt{1-f}\,\sigma_{X}
$$

so

$$
\rho_{\text{imp}} = \frac{(1-f)\Cov}{\sqrt{1-f}\,\sigma_X \sigma_Y}
  = \sqrt{1-f}\;\rho_{\text{true}}
$$ (eq:attenuation-derivation)

which is {{eq:correlation-attenuation}}.

### 6.2 Why the z-score rule fails on the outliers it is looking for

Take nine values near 10, and one value of 1000.

The mean is $(9 \times 10 + 1000)/10 = 109$. The standard deviation is about
297. The z-score of the 1000 is $(1000 - 109)/297 \approx 3.0$. That is right at
the usual cut-off, so it may not be flagged at all.

It gets worse. The nine normal values now have z-scores around
$(10-109)/297 = -0.33$. So nothing looks unusual anywhere.

In plain words: the outlier is so big that it stretches the ruler you are
using to measure it. Measured with a stretched ruler, it no longer looks far
away.

Now the robust version. The median is 10. The MAD is the median of
$\{0,0,0,0,0,1,1,1,1,990\}$-style deviations. For nine values at exactly 10 and
one at 1000, the deviations are nine zeros and one 990, so the MAD is 0. When
the MAD is zero, the scaled score is undefined (you would divide by zero). So
implementations fall back to a tiny number, called epsilon. That gives a huge
robust score for the outlier, and zero for everything else.

If the normal values are a bit noisier, the MAD is small but not zero. The
robust z-score of the outlier is then in the hundreds. {{sec:7-implementation}}
shows both cases.

> MATH NOTE: This is **masking**. Outliers inflate the very statistics used to
> detect them, which hides both themselves and each other. It is worse with
> several outliers than with one. And that is exactly the situation where
> detecting them matters most.

### 6.3 The bounds used in practice

Two standard rules:

$$
\text{Tukey}: \quad [Q_1 - 1.5\,\text{IQR},\; Q_3 + 1.5\,\text{IQR}]
$$ (eq:tukey-fences)

$$
\text{Robust z}: \quad \lvert z_{\text{robust}} \rvert > 3.5
$$ (eq:robust-z-threshold)

The first is Tukey's fences, based on the quartiles. The second is the robust
z-score rule. For normally distributed data, Tukey's fences flag about 0.7% of
points, and the robust-z rule flags about 0.05%. Neither constant comes from
anything deep. Both are conventions, chosen so that few points get flagged when
the data is normal.

That has an important consequence: **on skewed data, Tukey's fences flag a
large share of the upper tail even when nothing is wrong.** Skewed data has a
long tail on one side. Income, revenue, session length and file size are all
right-skewed: most values are modest, and a few are very large. Apply the rule
unchanged, and it marks legitimate large values as outliers. Take a logarithm
first, or use quantile-based {{term:winsorisation}} instead. Winsorisation
caps extreme values at a chosen percentile rather than deleting them.

## 7. Implementation

The code below measures what mean imputation does to variance and
correlation, and compares the z-score and robust rules on data with outliers.

```python {tier=A name=missingness-and-outliers}
"""Missingness mechanisms, imputation distortion, and robust outlier detection.
"""
import numpy as np
import pandas as pd

rng = np.random.default_rng(0)

# --- eq. 23.1 / 23.2: what mean imputation costs ----------------------------
print("=" * 70)
print("mean imputation shrinks variance and attenuates correlation")
print("=" * 70)

n = 200_000
x = rng.normal(50, 10, n)
y = 0.7 * x + rng.normal(0, 7.14, n)          # correlation ~0.7
true_rho = np.corrcoef(x, y)[0, 1]
true_var = x.var()

print(f"complete data: var(x) = {true_var:.2f}, corr = {true_rho:.4f}\n")
print(f"{'missing':>8} {'var after':>11} {'predicted':>11} "
      f"{'corr after':>12} {'predicted':>11}")
for f in (0.1, 0.2, 0.4, 0.6):
    xm = x.copy()
    mask = rng.random(n) < f                   # MCAR
    xm[mask] = np.nan
    filled = np.where(np.isnan(xm), np.nanmean(xm), xm)
    obs_f = mask.mean()
    print(f"{obs_f:>8.1%} {filled.var():>11.2f} {(1-obs_f)*true_var:>11.2f} "
          f"{np.corrcoef(filled, y)[0,1]:>12.4f} "
          f"{true_rho*np.sqrt(1-obs_f):>11.4f}")

print("\nBoth match eqs. 23.1 and 23.2. Every coefficient fitted on imputed")
print("data is biased toward zero by a factor you can compute in advance.")

# --- the three mechanisms behave differently --------------------------------
print("\n" + "=" * 70)
print("MCAR / MAR / MNAR: dropping rows is only safe for one of them")
print("=" * 70)

income = rng.lognormal(10.5, 0.6, n)
age = rng.uniform(18, 80, n)
true_mean = income.mean()

mcar = rng.random(n) < 0.3                                     # unrelated
mar = rng.random(n) < (age - 18) / 62 * 0.6                    # depends on age
mnar = rng.random(n) < 1 / (1 + np.exp(-(income - 60_000) / 20_000))

print(f"true mean income: £{true_mean:,.0f}\n")
print(f"{'mechanism':<8} {'% missing':>10} {'mean after dropping':>21} "
      f"{'bias':>10}")
for name, mask in (("MCAR", mcar), ("MAR", mar), ("MNAR", mnar)):
    kept = income[~mask].mean()
    print(f"{name:<8} {mask.mean():>10.1%} £{kept:>19,.0f} "
          f"{kept - true_mean:>+10,.0f}")

print("\nMCAR: unbiased. MAR: biased here because age correlates with income,")
print("and conditioning on age would fix it. MNAR: badly biased and NOT")
print("fixable from the observed data — the high earners are simply absent.")

# --- masking: outliers hide from the z-score rule ---------------------------
print("\n" + "=" * 70)
print("masking: the z-score rule fails on the outliers it looks for")
print("=" * 70)


def zscore_flags(v, thresh=3.0):
    z = (v - v.mean()) / v.std(ddof=0)
    return np.abs(z) > thresh


def robust_flags(v, thresh=3.5):
    med = np.median(v)
    mad = np.median(np.abs(v - med))
    if mad == 0:
        mad = 1e-9
    z = 0.6745 * (v - med) / mad               # eq. 23.5
    return np.abs(z) > thresh


base = rng.normal(10, 1, 40)
for n_out, label in ((1, "one outlier"), (5, "five outliers")):
    data = np.concatenate([base, np.full(n_out, 1000.0)])
    zf, rf = zscore_flags(data), robust_flags(data)
    z_of_outlier = ((data - data.mean()) / data.std(ddof=0))[-1]
    med, mad = np.median(data), np.median(np.abs(data - np.median(data)))
    r_of_outlier = 0.6745 * (1000 - med) / max(mad, 1e-9)
    print(f"\n{label} of 1000 among 40 values near 10:")
    print(f"  mean {data.mean():>8.1f}, sd {data.std(ddof=0):>8.1f}  "
          f"-> z-score of the outlier {z_of_outlier:>6.2f}")
    print(f"  median {med:>6.1f}, MAD {mad:>7.2f}  "
          f"-> robust z {r_of_outlier:>10.1f}")
    print(f"  z-score rule flags {zf.sum()}/{n_out}, "
          f"robust rule flags {rf.sum()}/{n_out}")

print("\nWith five outliers the z-score rule finds NONE of them: they have")
print("inflated the standard deviation enough to hide themselves. The robust")
print("rule is unaffected because the median and MAD ignore them.")

# --- eq. 23.6: Tukey fences on skewed data ----------------------------------
print("\n" + "=" * 70)
print("Tukey's fences assume symmetry")
print("=" * 70)


def tukey_flags(v):
    q1, q3 = np.percentile(v, [25, 75])
    iqr = q3 - q1
    return (v < q1 - 1.5 * iqr) | (v > q3 + 1.5 * iqr)


normal_data = rng.normal(0, 1, 100_000)
skewed = rng.lognormal(0, 1, 100_000)          # legitimately right-skewed
logged = np.log(skewed)

print(f"{'data':<28} {'% flagged by Tukey':>20}")
print(f"{'normal':<28} {tukey_flags(normal_data).mean():>19.2%}")
print(f"{'lognormal (raw)':<28} {tukey_flags(skewed).mean():>19.2%}")
print(f"{'lognormal (log-transformed)':<28} {tukey_flags(logged).mean():>19.2%}")
print("\nOn skewed data the rule flags 4% of perfectly legitimate values.")
print("Log-transform first, or use quantile clipping instead.")

# --- winsorisation keeps the row and limits its influence -------------------
print("\n" + "=" * 70)
print("winsorising vs dropping")
print("=" * 70)
revenue = np.concatenate([rng.gamma(2, 100, 5000), [250_000, 310_000]])
lo, hi = np.percentile(revenue, [1, 99])
wins = np.clip(revenue, lo, hi)
dropped = revenue[(revenue >= lo) & (revenue <= hi)]

print(f"{'treatment':<16} {'n':>7} {'mean':>10} {'sd':>10} {'total':>12}")
for label, v in (("raw", revenue), ("winsorised", wins), ("dropped", dropped)):
    print(f"{label:<16} {len(v):>7,} {v.mean():>10.1f} {v.std():>10.1f} "
          f"{v.sum():>12,.0f}")
lost_rows = len(revenue) - len(dropped)
lost_value = revenue.sum() - dropped.sum()
print(f"\nDropping removes {lost_rows} rows and £{lost_value:,.0f} of recorded")
print("revenue. Winsorising keeps every customer and caps their leverage,")
print(f"costing £{revenue.sum() - wins.sum():,.0f} of recorded value instead.")
print("Which is right depends entirely on whether those two orders were real.")
```

## 8. Practical Example

The goal of this chapter is a cleaning pipeline that is fitted, not just
applied. It must give identical results on new data, and it must never see the
test set.

```python {tier=A name=fitted-cleaning-pipeline}
"""A cleaning pipeline as a fitted transformation.

Every learned quantity — medians, categories, bounds — is a parameter fitted on
training data and applied unchanged to anything else. That is what makes the
validation score honest and the production behaviour predictable.
"""
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

rng = np.random.default_rng(5)


@dataclass
class Cleaner:
    """Fit on train only; transform anything."""

    numeric: list[str]
    categorical: list[str]
    clip_quantiles: tuple[float, float] = (0.01, 0.99)

    medians_: dict = field(default_factory=dict)
    bounds_: dict = field(default_factory=dict)
    categories_: dict = field(default_factory=dict)
    fitted_: bool = False

    def fit(self, df: pd.DataFrame) -> "Cleaner":
        for c in self.numeric:
            s = pd.to_numeric(df[c], errors="coerce")
            self.medians_[c] = float(s.median())
            self.bounds_[c] = tuple(
                float(v) for v in s.quantile(self.clip_quantiles))
        for c in self.categorical:
            norm = df[c].astype("string").str.strip().str.lower()
            self.categories_[c] = sorted(norm.dropna().unique())
        self.fitted_ = True
        return self

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        if not self.fitted_:
            raise RuntimeError("transform called before fit")
        out = df.copy()
        for c in self.numeric:
            s = pd.to_numeric(out[c], errors="coerce")
            out[f"{c}_missing"] = s.isna().astype("int8")   # keep the signal
            lo, hi = self.bounds_[c]
            out[c] = s.fillna(self.medians_[c]).clip(lo, hi)
        for c in self.categorical:
            norm = out[c].astype("string").str.strip().str.lower()
            known = set(self.categories_[c])
            out[f"{c}_unseen"] = (~norm.isin(known) & norm.notna()).astype("int8")
            out[c] = norm.where(norm.isin(known), "__other__").fillna("__missing__")
        return out


# --- a messy dataset with realistic defects ---------------------------------
def make_data(n, seed, shift=False):
    r = np.random.default_rng(seed)
    income = r.lognormal(10.4 + (0.2 if shift else 0), 0.6, n)
    income[r.random(n) < 0.18] = np.nan                     # missing
    return pd.DataFrame({
        "income": income,
        "age": np.where(r.random(n) < 0.05, 999, r.integers(18, 85, n)),
        "city": r.choice(["London", " london", "LEEDS", "Bristol", None], n,
                         p=[.3, .1, .3, .25, .05]),
        "target": (r.random(n) < 0.3).astype(int),
    })


train = make_data(6000, seed=1)
test = make_data(2000, seed=2, shift=True)      # deliberately shifted

print("BEFORE cleaning:")
print(f"  income nulls   : {train['income'].isna().mean():.1%}")
print(f"  age == 999     : {(train['age'] == 999).sum()} sentinel values")
print(f"  city variants  : {sorted(train['city'].dropna().unique())}")

# The sentinel must be handled before anything statistical touches it.
for d in (train, test):
    d.loc[d["age"] == 999, "age"] = np.nan

cleaner = Cleaner(numeric=["income", "age"], categorical=["city"]).fit(train)

print(f"\nfitted parameters (learned from TRAIN only):")
print(f"  income median  : £{cleaner.medians_['income']:,.0f}")
print(f"  income bounds  : £{cleaner.bounds_['income'][0]:,.0f} – "
      f"£{cleaner.bounds_['income'][1]:,.0f}")
print(f"  known cities   : {cleaner.categories_['city']}")

train_c = cleaner.transform(train)
test_c = cleaner.transform(test)

print(f"\nAFTER cleaning:")
print(f"  nulls remaining     : {int(train_c.isna().sum().sum())}")
print(f"  city variants       : {sorted(train_c['city'].unique())}")
print(f"  indicator columns   : "
      f"{[c for c in train_c.columns if c.endswith(('_missing', '_unseen'))]}")

# --- the test set is transformed with TRAIN parameters ----------------------
print(f"\nthe test set is shifted upward, and is clipped using the TRAIN")
print(f"bounds — which is exactly what will happen in production:")
raw_test_income = pd.to_numeric(test["income"], errors="coerce")
print(f"  test raw max      : £{raw_test_income.max():,.0f}")
print(f"  test after clip   : £{test_c['income'].max():,.0f}  "
      f"(train's 99th percentile)")
print(f"  fraction clipped  : "
      f"{(raw_test_income > cleaner.bounds_['income'][1]).mean():.1%}")

# --- leakage: what fitting on everything would have cost --------------------
print("\n" + "=" * 70)
print("why the fit/transform split matters")
print("=" * 70)
combined = pd.concat([train, test], ignore_index=True)
leaky = Cleaner(numeric=["income", "age"], categorical=["city"]).fit(combined)
print(f"median fitted on train only : £{cleaner.medians_['income']:,.0f}")
print(f"median fitted on everything : £{leaky.medians_['income']:,.0f}")
print(f"difference                  : "
      f"£{leaky.medians_['income'] - cleaner.medians_['income']:,.0f}")
print("\nSmall here, and it is the wrong thing to measure. The leaky version")
print("used information from the test set, so its validation score no longer")
print("estimates production performance — by an amount you cannot know.")
print("The discipline should not depend on how much you got away with.")

# --- transform is deterministic and idempotent ------------------------------
again = cleaner.transform(test)
assert again.equals(test_c)
print(f"\ntransform is deterministic: repeated application is identical.")
```

## 9. Common Mistakes

**Filling in values without asking why they are missing.** The mechanism
decides what is valid.

**Mean-imputing and then reporting correlations.** They are weakened by
$\sqrt{1-f}$ ({{eq:correlation-attenuation}}).

**Dropping every row with any missing value.** On wide data (many columns),
this can throw away most of the dataset. And it is only unbiased under MCAR.

**Removing outliers automatically.** In fraud, anomaly and risk work, the
outliers are the target.

**Using the z-score rule to find outliers.** Masking: the outliers corrupt the
statistics used to detect them.

**Applying Tukey's fences to skewed data.** It flags a large part of a
perfectly legitimate tail. Transform the data first.

**Treating numeric-looking identifiers as numbers.** Postcodes and user IDs get
averaged and scaled, which means nothing.

**Encoding nominal categories as integers.** This invents a false order and
spacing.

**Cleaning before splitting.** This causes leakage ({{ch:ds-leakage}}).

**Cleaning by hand edits rather than a fitted transformation.** Hand edits
cannot be applied the same way to new data, and cannot be reproduced.

**Silently dropping unseen categories at prediction time.** Decide clearly what
should happen, and record that it happened.

## 10. Connection to Previous Chapters

{{ch:ds-collection}} supplied the data contracts that catch many of these
defects at ingestion. It also supplied the provenance you need to answer why a
value is missing. {{ch:math-covariance}} supplied the variance and correlation
that {{sec:6-mathematical-foundation}} shows imputation distorts. The
discussion of robust statistics here extends what that chapter said about the
mean. {{ch:py-pandas}} supplied the `NaN` mechanics and the fit/transform
discipline that {{sec:5-formal-explanation}} makes formal.
{{cite:wickham2014}} defines the tidy target shape.

Looking forward:

- {{ch:ds-eda}} looks at the cleaned data, and often sends you back here.
- {{ch:ds-feature-eng}} builds on the cleaned columns.
- {{ch:ds-leakage}} explains formally why fitting before splitting is a
  mistake.

Beyond Part III: {{ch:mle-pipelines}} turns the `Cleaner` of
{{sec:8-practical-example}} into a full pipeline stage. {{ch:ml-knn-nb}} shows
how your choice of model interacts with imputation.

## 11. Exercises

**Beginner**

1. Classify each case as MCAR, MAR or MNAR: a sensor dropping random readings;
   older users skipping a question; high earners declining to state their
   income.
2. Give the two-line pattern that keeps missingness as a signal.
3. Name the four kinds of outlier, and the right response to each.
4. Which of these are genuinely numeric: postcode, age, satisfaction rating
   (1-5), user ID?
5. State the three rules of tidy data.

**Intermediate**

6. Use {{eq:correlation-attenuation}} to predict the observed correlation
   when the true value is 0.6 and 35% of one variable is filled in with its
   mean.
7. Build some data where the z-score rule fails to flag an obvious outlier.
   Show that the robust rule succeeds.
8. Explain why Tukey's fences flag ~4% of lognormal data but ~0.7% of normal
   data.
9. Give a case where dropping rows with missing values changes which
   population the model describes.
10. Why must a category encoder be fitted on training data only? What should
    happen to a category it has never seen, at prediction time?
11. Convert a wide table with one column per year into tidy form, and back
    again.

**Advanced**

12. Derive {{eq:variance-shrinkage-derivation}}. Then extend it to the case
    where you fill in with the median instead of the mean.
13. Explain masking formally. Show how $k$ outliers inflate the sample
    standard deviation. Derive the point at which they become undetectable.
14. Multiple imputation creates several completed datasets. Explain what it
    fixes that single imputation does not.
15. You cannot tell MAR from MNAR using the data. What outside evidence would
    let you argue for one of them? What would you report if you cannot?

**Implementation**

16. Extend the `Cleaner` to support ordinal columns with a given order. Also
    make it save its fitted parameters to JSON.
17. Implement Tukey and robust-z detectors. Compare how often each one flags
    points on normal, lognormal and contaminated data.
18. Write a test proving three things: the cleaner is deterministic (same
    input, same output), it never changes its input, and it raises an error if
    `transform` is called before `fit`.
19. Check {{eq:correlation-attenuation}} by experiment, for missing fractions
    from 0 to 0.8. Plot predicted against observed.

**Reasoning**

20. Automatic cleaning tools apply default strategies. Given this chapter,
    what is the risk? When is it acceptable?
21. An agent proposes dropping every row with any missing value, which leaves
    40% of the data. What questions do you ask before you accept?

## 12. Chapter Summary

Cleaning is the largest block of effort. It is also where the most important
invisible decisions get made. Every decision should have a stated reason, and
should be a fitted transformation rather than a hand edit.

Missing data has a mechanism. Under MCAR, you can drop rows without bias. Under
MAR, the missingness can be handled once you account for the observed
variables. Under MNAR, the observed data cannot repair it. You cannot tell the
three apart from the data alone, because the information that would separate
them is, by definition, not observed. That makes an indicator column plus a
simple fill the safe default.

Mean imputation shrinks variance by exactly $(1-f)$ and weakens correlations by
$\sqrt{1-f}$. So every coefficient fitted on imputed data is pulled toward zero
by an amount you can calculate.

Outliers come in four kinds, and only two justify removal. Automatic removal
does real harm in fraud, anomaly and risk work, where the extreme values are
the signal.

The z-score rule fails at exactly the job it is used for. Outliers inflate the
mean and standard deviation used to detect them, so they hide themselves and
each other. The median and the MAD have 50% breakdown points and are not
affected. Tukey's fences assume the data is symmetric. They flag a large part
of any legitimate right-skewed tail, so transform the data before using them.

Feature types must be classified correctly. Identifiers that look like numbers,
and nominal categories encoded as integers, both invite arithmetic that means
nothing.

Every cleaning step that computes a statistic is a fitted parameter. Fit it on
the training data, and apply it everywhere else. The alternative leaks
information, and your discipline should not depend on guessing how much.
