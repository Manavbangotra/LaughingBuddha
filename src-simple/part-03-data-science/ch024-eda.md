---
id: ds-eda
number: 24
part: III
tier: focused
status: reviewed
requires: [ds-cleaning, py-visualization]
provides: [exploratory-data-analysis]
citations: [automind2025]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Say what exploratory analysis is for, and how it differs from reporting.
2. Work through EDA in a fixed, systematic order rather than at random.
3. Read the distribution of a single variable, and spot skew, multiple peaks
   (multimodality) and cut-off edges (truncation).
4. Investigate the relationship between two variables, whatever their types.
5. Explain why aggregates (overall totals and averages) hide structure, and
   show it happening.
6. Detect data problems that got through cleaning.
7. Explain what automated EDA tools do well, and what they consistently miss.

## 2. Why This Matters

Exploratory data analysis (EDA) is the stage where you find out whether the
dataset can support the question you want to ask. It is cheap and fast.
Skipping it is how a project spends three weeks modelling something that was
never going to work.

Here are the specific things EDA catches that nothing later will:

**Broken assumptions.** Maybe the target is bimodal: it has two peaks. Then a
single regression is fitting the empty gap between two different populations.
Maybe the relationship is nonlinear (curved). Then a linear model will be wrong
in a consistent way ({{ch:py-visualization}}).

**Data problems that are still there.** A spike at exactly zero that turns out
to be a sentinel (a placeholder code). A date range that stops suddenly. A
category that only appears after March.

**The structure that aggregates hide.** {{ch:py-visualization}} made this point
with Anscombe's quartet: four datasets with the same summary numbers but very
different shapes. This chapter makes it with real analysis questions. In those,
a pooled correlation can have the opposite sign to the correlation inside
every subgroup ({{ch:ds-causation}}).

There is also a point about discipline. EDA is where confirmation bias does the
most damage. Confirmation bias is the habit of seeing what you already
believe. You look at the data with a hypothesis in mind, and there are a huge
number of possible ways to look. A systematic pass protects you against seeing
only what you came for. That means asking the same questions every time, in
the same order.

## 3. Prerequisites

You need {{ch:ds-cleaning}} for the cleaning that comes before exploration, and
{{ch:py-visualization}} for the plotting. You need {{ch:math-covariance}} for
correlation and its limits. You need {{ch:math-inference}} for one key fact: a
difference between two groups may just be noise.

## 4. Intuitive Explanation

### 4.1 Exploration is not reporting

These two activities have opposite goals, and they produce opposite results.

{#tbl:eda-vs-reporting caption="Exploratory analysis and reporting are different activities with different standards. Confusing them produces either unreadable reports or unexplored data."}

| | Exploration | Reporting |
|---|---|---|
| Audience | you | someone else |
| Goal | find out what is there | communicate one thing |
| Number of views | dozens | one or two |
| Polish | none | high |
| Bias risk | confirmation | oversimplification |
| Output | a list of findings and concerns | a decision-supporting figure |

One common failure is doing report-quality work while exploring. You polish
the third plot when you should have made thirty rough ones. Another failure
goes the other way. You publish an exploratory plot, with unlabelled axes and
default colours, to an audience who will misread it.

### 4.2 A systematic pass

Exploring at random finds what you expected. Following a fixed sequence finds
what is actually there. This order works:

```text
1. shape        rows, columns, types, memory
2. quality      nulls, duplicates, constants, cardinality
3. univariate   one variable at a time: distribution, range, outliers
4. target       the outcome's distribution; class balance
5. bivariate    each feature against the target
6. interactions features against each other; redundancy
7. temporal     does anything change over time?
8. segments     does the story hold within subgroups?
```

Step 8 is the one people skip most often. It is also the one that most often
changes the conclusion ({{ch:ds-causation}}).

### 4.3 What a distribution tells you

If you read a single histogram carefully, it answers several questions at
once:

- **Skew.** A long tail to the right means the mean is bigger than the median.
  Any method that assumes the data is symmetric will misbehave. Revenue,
  session length and file size are all right-skewed.
- **Multimodality.** Two humps almost always mean two populations mixed
  together. One model fitted to both fits neither of them well.
- **Spikes.** A spike at a round number is usually a default value, a
  sentinel, or a cap (a maximum someone imposed). A spike at zero may be a
  real zero, or a missing value that was filled in with zero.
- **Truncation.** A hard edge means someone applied a filter earlier in the
  pipeline. You are looking at a selected sample, not the whole population
  ({{ch:ds-collection}}).
- **Granularity.** If values only appear at multiples of 5, they were rounded.
  Any precision finer than that is an illusion.

### 4.4 Aggregates hide structure

The single most useful habit in EDA is to **disaggregate before believing an
aggregate**. That means: break the overall number into its parts before you
trust it.

Some examples:

- An overall conversion rate of 4% might really be 8% on desktop and 1% on
  mobile.
- An overall flat trend might be two segments moving in opposite directions
  and cancelling out.
- An overall correlation of zero might hide a strong positive correlation in
  every subgroup, with the groups shifted relative to each other.

The last case is not just a curiosity. It is Simpson's paradox
({{ch:ds-causation}}). It means an aggregate can point in the opposite
direction to every part of the data it summarises.

In plain words: the whole can tell the opposite story to every one of its
pieces.

## 5. Formal Explanation

### 5.1 Univariate summaries and what they miss

The five-number summary is the minimum, $Q_1$ (the first quartile, below which
a quarter of values fall), the median, $Q_3$ (the third quartile), and the
maximum. Add the mean and standard deviation, and you have a compact
description of a distribution. But it is an incomplete one.

Two useful extra quantities are skewness and kurtosis:

$$
\text{skewness} = \E\!\left[\left(\frac{X-\mu}{\sigma}\right)^{3}\right],
\qquad
\text{excess kurtosis} = \E\!\left[\left(\frac{X-\mu}{\sigma}\right)^{4}\right] - 3
$$ (eq:skew-kurtosis)

Positive skew means a longer right tail. Positive excess kurtosis means heavier
tails than a normal distribution, so extreme values are more common. Here is a
quick check that costs nothing:

$$
\frac{\text{mean} - \text{median}}{\sigma}
$$ (eq:skew-heuristic)

If this is clearly positive, the data is right-skewed. If the mean and median
differ noticeably, reporting the mean on its own is misleading.

> IMPORTANT: No set of moments (summary numbers like the mean, variance and
> skew) fully determines a distribution. Anscombe's quartet
> ({{ch:py-visualization}}) has four very different datasets that share two
> moments and a correlation. You can build datasets that agree on many more.
> Summaries add to looking at the data. They do not replace it.

### 5.2 Choosing a bivariate view

"Bivariate" means looking at two variables together. The right picture depends
on their types:

{#tbl:bivariate-views caption="How to look at a relationship, by the types involved."}

| Feature | Target | View |
|---|---|---|
| numeric | numeric | scatter (+ smoother); correlation |
| numeric | categorical | box or violin per class; histogram overlay |
| categorical | numeric | box per category; mean with intervals |
| categorical | categorical | contingency table; mosaic; rate per cell |
| numeric | binary | rate by decile of the feature |

The last row is the most useful for classification work, and people do not
use it enough. Split the feature into deciles (ten groups of equal size, from
lowest to highest). Then plot the positive rate in each group. One picture
shows you whether the relationship always goes one way (monotonicity), whether
it curves, and whether there is a threshold. And it works however skewed the
feature is.

### 5.3 Redundancy and multicollinearity

Sometimes two features carry the same information. This makes linear models
unstable ({{ch:math-eigen}}). In tree models, it splits the importance between
the two features in an arbitrary way.

To detect it, use a correlation matrix for simple linear redundancy. For the
general case, use the condition number of the covariance matrix of the
standardised features:

$$
\kappa(\hat{\mat{\Sigma}}) = \frac{\lambda_{\max}}{\lambda_{\min}}
$$ (eq:feature-condition-number)

The condition number is the ratio of the largest to the smallest eigenvalue.
A condition number above roughly $10^{3}$ signals near-collinearity: some
features are almost copies or combinations of others. Coefficient estimates
then become unstable, in a way that {{ch:math-eigen}} measures exactly.

Correlation only catches redundancy between *pairs* of features. A feature
that is a linear combination of three others may correlate only weakly with
each one. Yet it can be predicted perfectly from all three together. That is
why it is worth computing the condition number as well.

### 5.4 Is this difference real?

EDA throws up differences all the time, and most of them are noise. Two habits
stop you chasing them for nothing.

**Attach an interval to every group comparison.** {{ch:math-inference}} gives
you the arithmetic. If the difference is smaller than the intervals, it is not
a finding.

**Count how many comparisons you have made.** Make twenty group comparisons at
the 5% level, and you get at least one false "significant" result 64% of the
time ({{eq:familywise-error}}). Exploring is, by its nature, making many
comparisons. The right response is not to adjust the p-values. It is to treat
every EDA finding as a *hypothesis to be tested on fresh data*, not as a
result.

In plain words: if you flip a coin in twenty different rooms, one room will
probably show a "suspicious" streak. That does not mean the room is special.

> IMPORTANT: This is the honest reason to set aside a test set before you
> explore. Anything you found while exploring was picked out because it caught
> your eye. So its size is biased upward, by the same selection effect
> measured in {{ch:math-inference}}.

### 5.5 Recording what you find

Exploration produces dozens of small observations, and you forget most of
them. The lost ones get rediscovered later at great cost. Usually that happens
when someone reads a wrong number in a report.

A findings log costs almost nothing. For each item it should record: what you
observed, which column, how serious it is, whether it is resolved, and what was
decided. It is worth separating three categories.

**Blockers**: the analysis cannot continue until these are resolved. Examples:
a target that is mostly missing; a join key that is not unique; a date range
that does not cover the question.

**Caveats**: the analysis continues, but the finding limits the conclusion.
Examples: a segment that is under-represented; a column that is only reliable
after a certain date; a metric whose definition changed partway through.

**Follow-ups**: worth investigating, but not now.

The caveats matter most, because they must travel with the result. If you
report a conclusion without them, someone will apply it to cases it does not
cover. And that person will not know they are doing it.

> PRODUCTION TIP: Write the caveats into the same document as the numbers, not
> into a separate one. In practice, a caveat in a different file has already
> been lost.

### 5.6 Automated EDA

Some tools generate a full profile of a dataset: every distribution, every
correlation, every pattern of missing values. They are genuinely useful. They
now largely cover step 1 to step 3 of {{sec:4-intuitive-explanation}}. Agent
frameworks go further and propose and run the whole analysis
{{cite:automind2025}}. {{maturity:EMERGING}}

What they do well: they cover everything without getting tired, they format
results consistently, and they never forget a mechanical check.

What they consistently miss:

- **That a column should not exist**, because it is filled in after the outcome
  happens ({{ch:ds-leakage}}).
- **That a spike at 1970-01-01 is an epoch default**, not a real date. Many
  systems store "no date" as zero, which displays as 1 January 1970.
- **That two categories are the same thing spelled differently**, in a way
  that only domain knowledge would reveal.
- **Which of forty findings matters.** A profile reports everything with equal
  weight. Deciding what matters most is the actual work.
- **What is absent.** No tool reports the segment that should be in the data
  but is not.

This is the same split as in {{ch:ds-what-it-is}}. Mechanical coverage is
automated. Judging what the coverage means is not.

## 6. Mathematical Foundation

### 6.1 Why the mean and median diverge

For a right-skewed distribution, the mean is bigger than the median, and the
gap measures the skew. Take the lognormal distribution. It is a good model for
revenue, income and session length. A variable is lognormal if its logarithm
follows a normal distribution with parameters $\mu$ and $\sigma$. Then:

$$
\text{median} = e^{\mu},
\qquad
\text{mean} = e^{\mu + \sigma^{2}/2}
$$ (eq:lognormal-moments)

so the ratio is

$$
\frac{\text{mean}}{\text{median}} = e^{\sigma^{2}/2}
$$ (eq:mean-median-ratio)

At $\sigma = 1$ the mean is $1.65\times$ the median. At $\sigma = 1.5$ it is
$3.08\times$. So "average revenue per user" on such a distribution describes a
customer who does not exist. A small number of large accounts decide the
figure.

In plain words: if a billionaire joins a group of ten ordinary people, the
"average" member is suddenly a multi-millionaire. Nobody in the room actually
looks like that.

This is why revenue is reported as a median or as a full distribution. And it
is why "average" is the wrong summary for almost any quantity that cannot go
below zero but has no upper limit.

### 6.2 How much a histogram's bin width matters

A histogram is an estimate of the density, the shape of the distribution. The
bin width is a bias-variance trade-off ({{ch:math-inference}}). Make the bins
too narrow and you see noise. Make them too wide and you smooth away real
structure, such as two peaks.

Two standard rules:

$$
\text{Sturges}: \quad k = \lceil \log_2 n \rceil + 1
$$ (eq:sturges)

$$
\text{Freedman-Diaconis}: \quad h = 2\,\frac{\text{IQR}}{n^{1/3}}
$$ (eq:freedman-diaconis)

Freedman-Diaconis is better in practice. It uses the IQR (interquartile range,
the spread of the middle half of the data), so it is robust to outliers
({{ch:ds-cleaning}}). Sturges assumes the data is roughly normal, and it gives
too few bins when $n$ is large.

The practical advice is simple: try several. Suppose a feature looks like it
has one peak with 10 bins, but two peaks with 50. That is telling you
something. And the data cannot tell you by itself which view is "correct".

### 6.3 Correlation is not the only dependence

{{ch:math-covariance}} showed that $Y = X^{2}$ has zero correlation, even though
Y depends completely on X. Two measures catch what correlation misses.

**Spearman's rank correlation** applies Pearson's formula to the ranks of the
values rather than the values themselves. So it detects any *monotonic*
relationship (one that always goes up, or always goes down), whether it is a
straight line or not. It is also robust to outliers. A single extreme value can
change its own rank by at most $n-1$ positions. In contrast, it can move the
mean without limit.

**Mutual information** detects any dependence at all:

$$
I(X; Y) = \sum_{x,y} p(x,y)\log\frac{p(x,y)}{p(x)p(y)}
$$ (eq:mutual-information)

$I(X;Y) = 0$ if and only if $X$ and $Y$ are independent. That is exactly the
property correlation lacks. In plain words: mutual information measures how
much knowing one variable tells you about the other. The price is that you
must estimate it, usually by putting values into bins. That adds its own bias
and needs more data.

A practical screening strategy is to compute all three:

- large Pearson means the relationship is linear;
- large Spearman with small Pearson means it is monotonic but curved;
- large mutual information with both of them small means it is
  non-monotonic, for example U-shaped.

That last case is the one a correlation-based screen throws away completely
({{ch:ds-feature-eng}}).

## 7. Implementation

The code below runs the systematic pass on a made-up dataset with several
problems planted in it. It ends by breaking down an aggregate, and by
comparing correlation, rank correlation and mutual information.

```python {tier=A name=systematic-eda}
"""A systematic EDA pass, and the structure aggregates hide.
"""
import numpy as np
import pandas as pd

rng = np.random.default_rng(0)
pd.set_option("display.width", 110)

# --- a dataset with several things worth finding ----------------------------
n = 20_000
device = rng.choice(["desktop", "mobile"], n, p=[0.35, 0.65])
# Two populations with genuinely different behaviour.
session = np.where(device == "desktop",
                   rng.lognormal(5.6, 0.5, n),
                   rng.lognormal(4.2, 0.6, n))
spend = np.where(device == "desktop",
                 rng.gamma(3, 40, n), rng.gamma(2, 12, n))
# A sentinel that survived cleaning, and a capped column.
age = rng.integers(18, 80, n).astype(float)
age[rng.random(n) < 0.03] = 0                       # 0 used as "unknown"
rating = np.clip(rng.normal(3.9, 1.1, n).round(), 1, 5)

df = pd.DataFrame({"device": device, "session_s": session.round(1),
                   "spend": spend.round(2), "age": age, "rating": rating})
df["converted"] = (rng.random(n) <
                   np.where(device == "desktop", 0.08, 0.01)).astype(int)

# --- step 1-2: shape and quality --------------------------------------------
print("=" * 72)
print("1-2. shape and quality")
print("=" * 72)
print(f"rows {len(df):,}  columns {df.shape[1]}  "
      f"memory {df.memory_usage(deep=True).sum()/1e6:.1f} MB")
print(f"\n{'column':<12} {'dtype':<10} {'null%':>7} {'nunique':>9} "
      f"{'constant?':>10}")
for c in df.columns:
    s = df[c]
    print(f"{c:<12} {str(s.dtype):<10} {s.isna().mean():>6.1%} "
          f"{s.nunique():>9,} {str(s.nunique() <= 1):>10}")

# --- step 3: univariate, with the diagnostics of section 6 ------------------
print("\n" + "=" * 72)
print("3. univariate: skew, spikes, granularity")
print("=" * 72)
print(f"{'column':<12} {'mean':>10} {'median':>10} {'mean/med':>9} "
      f"{'skew':>8} {'top value share':>17}")
for c in ["session_s", "spend", "age", "rating"]:
    s = df[c]
    z = (s - s.mean()) / s.std()
    skew = (z ** 3).mean()
    top = s.value_counts(normalize=True).iloc[0]
    top_val = s.value_counts().index[0]
    print(f"{c:<12} {s.mean():>10.2f} {s.median():>10.2f} "
          f"{s.mean()/s.median():>9.2f} {skew:>8.2f} "
          f"{top:>10.1%} at {top_val:g}")

print("\nfindings:")
print("  session_s and spend are right-skewed (mean/median > 1): report")
print("    medians, and expect the mean to be driven by a few large values.")
print(f"  age has {(df['age'] == 0).mean():.1%} of values at exactly 0 —")
print("    impossible for an age, and a sentinel that survived cleaning.")
print("  rating takes only integer values 1-5: it is ordinal, not continuous.")

# eq. 24.4: how far the mean/median ratio goes on lognormal data
print(f"\n{'sigma':>7} {'mean/median (eq. 24.4)':>24} {'simulated':>11}")
for sigma in (0.5, 1.0, 1.5, 2.0):
    sample = rng.lognormal(0, sigma, 400_000)
    print(f"{sigma:>7.1f} {np.exp(sigma**2/2):>24.2f} "
          f"{sample.mean()/np.median(sample):>11.2f}")

# --- step 5-6: bivariate, and the decile view --------------------------------
print("\n" + "=" * 72)
print("5. numeric feature vs binary target: the decile view")
print("=" * 72)
df["spend_decile"] = pd.qcut(df["spend"], 10, labels=False, duplicates="drop")
by_decile = df.groupby("spend_decile").agg(
    n=("converted", "size"), rate=("converted", "mean"),
    spend_lo=("spend", "min"), spend_hi=("spend", "max"))
by_decile["se"] = np.sqrt(by_decile["rate"] * (1 - by_decile["rate"])
                          / by_decile["n"])
print(f"{'decile':>7} {'spend range':>20} {'n':>7} {'conv rate':>11} "
      f"{'95% CI':>18}")
for i, r in by_decile.iterrows():
    lo, hi = r["rate"] - 1.96*r["se"], r["rate"] + 1.96*r["se"]
    print(f"{i:>7} {f'{r.spend_lo:>7.0f}-{r.spend_hi:<7.0f}':>20} "
          f"{int(r.n):>7,} {r['rate']:>10.2%} "
          f"{f'[{lo:.2%}, {hi:.2%}]':>18}")
print("\nThe rate rises with spend — but the intervals overlap heavily between")
print("adjacent deciles, so only the overall trend is supported, not any")
print("individual step (Chapter 10).")

# --- step 8: disaggregate before believing the aggregate --------------------
print("\n" + "=" * 72)
print("8. segments: the aggregate hides the mechanism")
print("=" * 72)
overall = np.corrcoef(df["session_s"], df["converted"])[0, 1]
print(f"overall corr(session_s, converted) = {overall:+.4f}")
print(f"\n{'device':<10} {'n':>8} {'mean session':>14} {'conv rate':>11} "
      f"{'within-group corr':>19}")
for dev, g in df.groupby("device"):
    r = np.corrcoef(g["session_s"], g["converted"])[0, 1]
    print(f"{dev:<10} {len(g):>8,} {g['session_s'].mean():>14.1f} "
          f"{g['converted'].mean():>10.2%} {r:>19.4f}")

print("\nThe overall correlation is driven almost entirely by device: desktop")
print("users have both longer sessions and higher conversion. Within each")
print("device the association is far weaker. Concluding 'longer sessions")
print("cause conversion' from the pooled number would be wrong (Chapter 25).")

# --- eq. 24.7: correlation vs rank correlation vs mutual information --------
print("\n" + "=" * 72)
print("what correlation misses")
print("=" * 72)

m = 20_000
x = rng.uniform(-3, 3, m)
relationships = {
    "linear":        3 * x + rng.normal(0, 1, m),
    "monotonic":     x ** 11 + rng.normal(0, 1, m),   # strictly increasing
    "quadratic (U)": x ** 2 + rng.normal(0, 1, m),
    "independent":   rng.normal(0, 1, m),
}


def spearman(a, b):
    ra = pd.Series(a).rank().to_numpy()
    rb = pd.Series(b).rank().to_numpy()
    return np.corrcoef(ra, rb)[0, 1]


def mutual_info(a, b, bins=24):
    joint, _, _ = np.histogram2d(a, b, bins=bins)
    p = joint / joint.sum()
    px, py = p.sum(1, keepdims=True), p.sum(0, keepdims=True)
    nz = p > 0
    return float((p[nz] * np.log(p[nz] / (px @ py)[nz])).sum())


# The diagnostic is the RELATIONSHIP between the three numbers, not any
# absolute threshold: Spearman exceeding Pearson means monotonic-but-curved,
# and mutual information without either means non-monotonic dependence.
print(f"{'relationship':<16} {'Pearson':>9} {'Spearman':>10} "
      f"{'MI':>7} {'S-P gap':>9}  {'verdict'}")
for name, y in relationships.items():
    pe, sp, mi = np.corrcoef(x, y)[0, 1], spearman(x, y), mutual_info(x, y)
    gap = abs(sp) - abs(pe)
    if mi < 0.05:
        verdict = "genuinely independent"
    elif abs(pe) < 0.15 and abs(sp) < 0.15:
        verdict = "dependent but NON-MONOTONIC — both correlations blind"
    elif gap > 0.08:
        verdict = "monotonic but curved — Spearman beats Pearson"
    else:
        verdict = "linear — Pearson is adequate"
    print(f"{name:<16} {pe:>+9.3f} {sp:>+10.3f} {mi:>7.3f} {gap:>+9.3f}  "
          f"{verdict}")

print("\nThe quadratic row is the one that matters: Pearson and Spearman both")
print("report near zero, and mutual information detects it. A correlation")
print("screen would discard this feature entirely (Chapter 27).")
```

## 8. Practical Example

The reusable tool from this chapter is a profiling function. It runs the
systematic pass, and then, crucially, *ranks* what it finds. Ranking is the
step that automated profilers leave out.

```python {tier=A name=eda-profile}
"""An EDA profiler that prioritises its findings.

Generating every statistic is easy and is what automated tools do. Deciding
which of forty observations deserves attention is the part that is still
manual, so this profiler assigns a severity and sorts.
"""
import numpy as np
import pandas as pd

rng = np.random.default_rng(7)


def profile(df: pd.DataFrame, target: str | None = None,
            time_col: str | None = None) -> pd.DataFrame:
    """Return findings ordered by severity rather than by column."""
    findings = []

    def add(severity, column, finding, action):
        findings.append({"severity": severity, "column": column,
                         "finding": finding, "suggested action": action})

    n = len(df)
    if df.duplicated().sum():
        add(3, "—", f"{df.duplicated().sum():,} exact duplicate rows",
            "deduplicate; check ingestion idempotency")

    for c in df.columns:
        s = df[c]
        nunique, null_frac = s.nunique(dropna=True), s.isna().mean()

        if nunique <= 1:
            add(2, c, "constant column", "drop — carries no information")
            continue
        if null_frac > 0.5:
            add(2, c, f"{null_frac:.0%} missing",
                "consider dropping; check why it is absent")
        elif null_frac > 0:
            add(1, c, f"{null_frac:.1%} missing", "impute + indicator column")

        if pd.api.types.is_numeric_dtype(s):
            v = s.dropna()
            if len(v) < 10:
                continue
            # Impossible or sentinel-looking values.
            top_share = v.value_counts(normalize=True).iloc[0]
            top_val = v.value_counts().index[0]
            if top_share > 0.02 and top_val in (0, -1, -999, 999, 9999):
                add(3, c, f"{top_share:.1%} of values equal {top_val:g}",
                    "likely a sentinel — verify before treating as numeric")
            if v.median() != 0 and v.mean() / max(v.median(), 1e-9) > 1.5:
                add(1, c, f"right-skewed (mean/median "
                          f"{v.mean()/v.median():.1f})",
                    "report median; consider a log transform")
            if nunique < 15 and pd.api.types.is_integer_dtype(s):
                add(1, c, f"only {nunique} distinct integer values",
                    "probably ordinal or categorical, not continuous")
        else:
            if nunique > 0.5 * n:
                add(2, c, f"cardinality {nunique:,} of {n:,} rows",
                    "identifier-like — exclude, or use target encoding")
            # Categories that differ only by case or whitespace.
            norm = s.astype("string").str.strip().str.lower()
            if norm.nunique() < nunique:
                add(3, c, f"{nunique - norm.nunique()} categories collapse "
                          f"after trim/lowercase",
                    "normalise before encoding — these are the same value")

        if target and c != target and pd.api.types.is_numeric_dtype(s):
            paired = df[[c, target]].dropna()
            if len(paired) > 30 and paired[c].nunique() > 1:
                r = np.corrcoef(paired[c], paired[target])[0, 1]
                if abs(r) > 0.95:
                    add(3, c, f"correlation {r:+.3f} with the target",
                        "suspiciously high — check for leakage (Chapter 28)")

        if time_col and c != time_col and df[c].isna().any():
            monthly = df.set_index(time_col)[c].resample("MS").apply(
                lambda g: g.isna().mean()).dropna()
            if len(monthly) > 1 and monthly.max() - monthly.min() > 0.4:
                add(3, c, "null rate changes sharply over time",
                    "schema change or backfill — check provenance")

    out = pd.DataFrame(findings).sort_values(
        ["severity", "column"], ascending=[False, True])
    return out.reset_index(drop=True)


# --- a dataset with a planted problem of each severity ----------------------
n = 12_000
frame = pd.DataFrame({
    "ts": pd.to_datetime("2026-01-01") + pd.to_timedelta(
        rng.integers(0, 210, n), "D"),
    "user_id": rng.integers(1, 40_000, n),
    "country": rng.choice(["GB", "gb ", "US", "FR"], n, p=[.4, .1, .3, .2]),
    "revenue": rng.lognormal(3.2, 1.1, n).round(2),
    "age": np.where(rng.random(n) < 0.04, -999,
                    rng.integers(18, 80, n)).astype(float),
    "rating": rng.integers(1, 6, n),
    "region": "EMEA",                                     # constant
    "target": rng.integers(0, 2, n),
})
frame["score"] = frame["target"] * 100 + rng.normal(0, 1, n)   # leak
frame["nps"] = np.where(frame["ts"] < "2026-04-01", np.nan,
                        rng.integers(0, 11, n))                # backfilled
frame = pd.concat([frame, frame.iloc[:150]], ignore_index=True)  # duplicates

report = profile(frame, target="target", time_col="ts")

labels = {3: "HIGH", 2: "MEDIUM", 1: "LOW"}
print(f"{'sev':<7} {'column':<10} {'finding':<46} {'action'}")
print("-" * 118)
for _, r in report.iterrows():
    print(f"{labels[r.severity]:<7} {r['column']:<10} {r['finding']:<46} "
          f"{r['suggested action']}")

print(f"\n{len(report)} findings, {(report.severity == 3).sum()} high severity.")
print("\nThe ranking is the contribution. An automated profiler would report")
print("all of these with equal weight, plus fifty more distributions. Knowing")
print("that 'score correlates 0.999 with the target' outranks 'revenue is")
print("skewed' is judgement, and it is what decides whether the next hour is")
print("well spent.")
```

## 9. Common Mistakes

**Skipping EDA to get to modelling.** It is the cheapest stage, and the one
that prevents the most wasted work.

**Only looking at aggregates.** Break them down before you believe anything.

**Reporting a mean for skewed data.** By {{eq:mean-median-ratio}}, at
$\sigma = 1.5$ the mean is triple the median and describes nobody.

**Using one bin width.** Structure appears and disappears as you change the
bins.

**Screening features by Pearson correlation.** It cannot see non-monotonic
relationships, as {{sec:7-implementation}} shows.

**Treating every difference as real.** Attach intervals. Count your
comparisons.

**Exploring the test set.** Anything you find there stops it from being an
honest estimate.

**Confusing exploration with reporting.** They have different standards and
produce different things.

**Trusting an automated profile as a finished analysis.** It covers the
mechanical checks. It cannot decide what matters most, or notice what is
missing.

**Not writing findings down as you go.** Exploration produces dozens of small
observations. The ones you fail to record are the ones you rediscover, at
great cost, later.

## 10. Connection to Previous Chapters

{{ch:ds-cleaning}} comes before this chapter, and you will often go back to it
from here. EDA is where you find the sentinels and wrongly typed columns that
survived cleaning. {{ch:py-visualization}} supplies the plots, and the
Anscombe argument for why you must look at the data at all.
{{ch:math-covariance}} supplies correlation and the $Y = X^2$ counterexample.
{{sec:6-mathematical-foundation}} extends that with Spearman and mutual
information. {{ch:math-inference}} supplies the intervals, and the
multiple-comparisons warning that makes EDA findings hypotheses rather than
results.

Looking forward:

- {{ch:ds-causation}} takes the disaggregation lesson of
  {{sec:4-intuitive-explanation}} to its conclusion.
- {{ch:ds-feature-eng}} builds features from what EDA reveals.
- {{ch:ds-leakage}} explains formally why a suspiciously high correlation is
  a warning sign.

Beyond Part III: {{part:20}} returns to automated analysis, once agent
capabilities have been covered.

## 11. Exercises

**Beginner**

1. List the eight steps of a systematic EDA pass.
2. What does it mean if the mean is much larger than the median?
3. What might a spike at exactly zero mean? Give three possibilities.
4. Which view would you use for a categorical feature against a numeric
   target?
5. Why is a column with only one value worth flagging?

**Intermediate**

6. Use {{eq:mean-median-ratio}} to compute the mean/median ratio for a
   lognormal with $\sigma = 1.2$. Say what that means for reporting.
7. A feature has a Pearson correlation of 0.02 with the target, and a mutual
   information of 0.4. What does that mean, and what should you do?
8. Explain why exploring the test set ruins it. Use the idea of selection.
9. Plot one variable with 10, 30 and 100 bins. Describe what changes, and how
   you would choose.
10. An overall conversion rate is 4%. What is the first thing you check?
11. Compute the condition number of a feature covariance matrix, and interpret
    it.

**Advanced**

12. Derive {{eq:mean-median-ratio}} from the lognormal moments.
13. Explain why Freedman-Diaconis is more robust than Sturges. Use the
    breakdown point ({{ch:ds-cleaning}}).
14. Show that mutual information is zero if and only if the variables are
    independent. Explain why correlation does not have this property.
15. Design an EDA protocol that protects against confirmation bias. What would
    you fix in advance?

**Implementation**

16. Extend the profiler to detect a numeric column whose values are all
    multiples of some constant. Explain why that matters.
17. Add a check for pairs of columns with correlation above 0.98, and report
    them as redundant.
18. Write the decile view as a reusable function that returns rates with
    confidence intervals. Use it on a dataset of your own.
19. Compare your profiler's output with an off-the-shelf profiling library on
    the same data. What does each find that the other does not?

**Reasoning**

20. Automated tools now produce complete profiles in seconds. What,
    specifically, is the remaining human contribution?
21. EDA is by nature a multiple-comparisons exercise. Does that make its
    findings worthless? How much should you trust them, and why?

## 12. Chapter Summary

Exploratory analysis decides whether the data supports the question. It is the
cheapest stage at which you can stop or redirect a project. It is a different
activity from reporting: many rough views for yourself, rather than one
polished view for someone else.

A systematic pass finds what is there: shape, quality, single variables,
target, pairs of variables, interactions, time, and segments. A random pass
finds what you expected. The segment step is skipped most often, and it is the
most likely to change the conclusion.

A single distribution can reveal skew, multiple peaks, sentinel spikes,
truncation and rounding. For right-skewed data, the mean is bigger than the
median by a factor of $e^{\sigma^{2}/2}$. At $\sigma = 1.5$ that is more than
triple. So reporting an average describes a customer who does not exist.

Aggregates hide structure. Breaking an aggregate down before you believe it is
the most valuable habit here. A pooled number can point the opposite way to
every subgroup inside it.

Correlation only detects straight-line association. Spearman extends this to
monotonic relationships and resists outliers. Mutual information detects any
dependence at all, and is zero exactly when the variables are independent. A
correlation-based screen silently throws away every non-monotonic feature.

Every difference EDA turns up is a hypothesis, not a result. Exploration
makes many comparisons by its very nature. So findings must be confirmed on
data that was not explored.

Automated profiling now handles the mechanical checks well. But it cannot
decide what matters most. It cannot recognise a column that should not exist.
And it cannot notice what is missing from the data entirely.
