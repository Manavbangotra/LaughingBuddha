---
id: ds-collection
number: 22
part: III
tier: focused
status: reviewed
requires: [ds-what-it-is, py-io-apis-sql]
provides: [selection-bias, survivorship-bias, provenance, schema-drift,
           data-contract]
citations: [sculley2015]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Work out how a sample was selected, and what that rules out.
2. Recognise survivorship bias, and describe the population that is missing.
3. Choose a sampling scheme, and say what each one gives you.
4. Explain what provenance is. Record enough of it to trace a number back to
   its source.
5. Detect schema drift before it corrupts the numbers further down the line.
6. Write a data contract with constraints that code can enforce.
7. Choose between batch and streaming ingestion. Design loads that are
   idempotent (safe to run twice).

## 2. Why This Matters

Every conclusion you draw is a conclusion about whoever ended up in the
dataset. Suppose that group differs in a consistent way from the group you
care about. Then no amount of modelling can fix it. The model will be an
accurate description of the wrong population.

In plain words: if you survey only people at a gym, you will learn a lot about
gym-goers. You will not learn much about everyone else.

This failure is not rare, and it is not obvious. Some examples:

- A dataset of customers leaves out everyone who did not become a customer.
- A dataset of loan repayments leaves out everyone who was refused a loan.
- A survey of app users leaves out everyone who uninstalled the app.

In each case, the missing group is exactly the one the question was about.
And the data contains no trace of them.

The second theme is that data sources change without telling you.
{{cite:sculley2015}} calls undeclared data dependencies a distinct kind of
technical debt (a hidden cost you will pay later) for exactly this reason.
Another team, upstream of you, renames a column, changes a unit, or starts
filling in a field differently. Your numbers move, but your code stays exactly
the same. Nothing raises an error. The only defence is to write down what you
expect the data to look like, and check it at the boundary where the data
enters your system.

## 3. Prerequisites

You need {{ch:ds-what-it-is}} for the data-generating process (how the data
came to exist). You need {{ch:py-io-apis-sql}} for reading files, APIs and
databases. That chapter also covers idempotency, which
{{sec:5-formal-explanation}} builds on.

## 4. Intuitive Explanation

### 4.1 The sample is not the population

{{term:selection-bias}} happens whenever the chance of being in your data
depends on something related to what you are studying.

It is worth being precise about how this works. It is easy to nod along and
then make the mistake anyway:

```text
population you care about   ████████████████████████████████
                                    │ selection process
sample you actually have    ░░░░████████░░░░░░░░████░░░░░░░░
                                 ▲                ▲
                        who got in, and why?  who did not?
```

If selection has nothing to do with the outcome, the sample is representative
and everything works. If it does, every estimate is biased (pushed in one
direction). And that bias does not shrink with more data. A million biased
observations are just as wrong as a thousand.

> IMPORTANT: This is the sharpest difference between a small-sample problem
> and a biased-sample problem. A small sample gives wide confidence intervals
> (a wide range of plausible answers). More data fixes that. A biased sample
> gives narrow confidence intervals around the wrong number. More data makes
> that *worse*, because it makes you more confident in the wrong answer.

### 4.2 Survivorship bias

The most famous example is Abraham Wald's wartime study of aircraft returning
from missions. Engineers suggested adding armour to the areas with the most
bullet holes. Wald pointed out a problem. The data only included planes that
*came back*. So the holes showed where a plane could be hit and still survive.
The armour belonged where the returning planes showed no damage. Planes hit in
those places did not come back.

{{term:survivorship-bias}} is a selection bias where the filter is survival.
It is everywhere:

- Studying successful companies to find what causes success, while ignoring
  the failed companies that behaved in exactly the same way.
- Backtesting (testing on past data) an investment strategy using only stocks
  that are listed today. This leaves out the companies that were delisted,
  often because they failed.
- Studying users who completed onboarding (the first-time setup) to learn what
  makes onboarding work.
- Evaluating a model only on the requests it did not reject.

The question to ask is always the same: **what had to happen for a row to be
in this table?**

### 4.3 Provenance

{{term:provenance}} is the recorded history of a dataset. It says where each
field came from, what transformed it, and when. Without it, you cannot answer
the questions that decide whether a number can be trusted.

The practical minimum for any dataset you build from other data:

- the source system, and when the data was extracted
- the query or code that produced it, with its version
- the transformation steps applied
- the number of rows at each stage
- who to ask when something looks wrong

That last item is not a joke. Most provenance questions get answered by finding
the person who wrote the ingestion code. And most datasets do not record who
that was.

### 4.4 Schema drift

The schema of a dataset is its structure: the columns, their types and their
meaning. {{term:schema-drift}} is a change to that structure or meaning that
nobody announced. The dangerous cases are not the ones that break things:

{#tbl:schema-drift-kinds caption="Kinds of schema drift, by how they fail. Only the top row is safe, because it is the only one that stops the pipeline."}

| Change | Symptom |
|---|---|
| column removed | pipeline errors — **loud, therefore safe** |
| column renamed | pipeline errors, or silently becomes all-null |
| type changed (int → string) | silent coercion, or comparisons stop matching |
| **units changed** (dollars → cents) | **silent, every downstream number ×100** |
| **encoding changed** (`"Y"` → `true`) | **silent, filters stop matching** |
| new category appears | one-hot encoding shape changes, or the row is dropped |
| **backfill applied** | **history rewritten; yesterday's report no longer reproduces** |

The rows in bold are the expensive ones. They produce numbers that look
believable but are wrong. That is strictly worse than a crash, because a crash
at least tells you something is broken.

In plain words: if prices switch from dollars to cents, every total becomes
×100 too large. No error appears. A report just shows revenue that is a
hundred times too high, and someone may believe it.

## 5. Formal Explanation

### 5.1 Sampling schemes

{#tbl:sampling-schemes caption="Sampling schemes and what each buys. The scheme determines which estimates are unbiased and what the standard error actually is."}

| Scheme | Method | Use when |
|---|---|---|
| Simple random | each unit equally likely | the population is homogeneous and enumerable |
| Stratified | sample within each stratum | subgroups differ and you need all of them represented |
| Cluster | sample whole groups | units are expensive to reach individually |
| Systematic | every $k$-th unit | a convenient ordered frame exists |
| Convenience | whoever is available | **never, for inference** |

**Stratified sampling** is the one worth knowing well. A stratum is a subgroup,
such as an age band or a region. You sample separately within each stratum.
This guarantees that every subgroup appears. It also *reduces* the variance
(how much the estimate jumps around) compared with simple random sampling,
when the strata differ from each other:

$$
\Var(\bar{x}_{\text{strat}}) = \sum_h w_h^{2}\frac{\sigma_h^{2}}{n_h}
\;\le\;
\Var(\bar{x}_{\text{srs}})
$$ (eq:stratified-variance)

Here $w_h$ is each stratum's share of the population. The gain comes from
removing the differences *between* strata from the estimate entirely. You no
longer depend on luck in how many of each group happened to be drawn.

**Cluster sampling** has the opposite effect, and it is the one people use by
accident. Here you sample whole groups at once, such as whole schools or all
the events from one user. Observations inside a cluster are correlated: they
tend to be similar. That *inflates* the variance by a factor called the
**design effect**:

$$
\text{DEFF} = 1 + (\bar{m} - 1)\,\rho
$$ (eq:design-effect)

Here $\bar{m}$ is the cluster size and $\rho$ is the intra-cluster correlation
(how similar observations in the same cluster are). The effective sample size,
the number of truly independent observations your data is worth, is
$n / \text{DEFF}$.

> WARNING: {{eq:design-effect}} is why "we have ten million rows" does not
> mean ten million independent observations. Take ten million events from
> 50,000 users, with modest correlation within each user. The effective sample
> size can be in the tens of thousands. Every confidence interval computed with
> $n = 10^{7}$ is then far too narrow. {{sec:7-implementation}} measures how
> far.

In plain words: asking one person the same question a thousand times does not
tell you what a thousand people think.

### 5.2 Data contracts

A {{term:data-contract}} writes your expectations down and makes code enforce
them at the boundary. At a minimum it says, for each field: the type, whether
it may be null (empty), the allowed range or set of values, and whether it must
be unique. For each table it says: the expected range of row counts, how fresh
the data must be, and what counts as a breaking change.

```python {tier=C name=contract-sketch}
CONTRACT = {
    "user_id":   {"type": "int64",   "nullable": False, "unique": True},
    "signup_at": {"type": "datetime","nullable": False,
                  "min": "2020-01-01", "max": "now"},
    "plan":      {"type": "category","allowed": {"free", "pro", "enterprise"}},
    "spend_gbp": {"type": "float64", "min": 0, "max": 100_000},
}
```

The point is to **fail at ingestion**, when the data arrives. The alternative
is discovering the problem in a report three weeks later. A contract violation
should stop the pipeline. The error message should name the field and the exact
expectation that failed.

> PRODUCTION TIP: Include an expected row-count *range*, not just a minimum. A
> load that produces ten times the usual number of rows is as suspicious as
> one that produces none. It usually means a join fanned out, multiplying rows
> ({{ch:py-pandas}}), or a batch was loaded twice.

### 5.3 What you are permitted to collect

A chapter on collection that ignores permission would be incomplete. These
limits are practical, not only ethical.

**Purpose limitation.** Data collected for one stated purpose often cannot
legally be used for another. A dataset gathered to deliver a service might not
be usable to train a model. It depends on what people were told. Settle this
question before you build, not after.

**Retention.** Many jurisdictions (legal regions) require data to be deleted
after a set period, or when the person asks. Suppose you build a training set
from records that must later be erased. You have created a duty you may not be
able to meet, because a trained model cannot easily forget one row.

**Minimisation.** Collecting fields "in case they are useful later" increases
your exposure to risk without a matching benefit. And the fields that might be
"useful later" are often the sensitive ones.

**Special categories.** Health, biometric, political and similar data face
stricter rules almost everywhere. Even *inferring* that someone belongs to
such a category can trigger those rules. For example, a model that predicts
pregnancy from purchase history is processing health data, even if none of the
input columns look medical.

> PRODUCTION TIP: Record the lawful basis (the legal reason you are allowed to
> use the data) and the stated purpose next to the provenance information from
> {{sec:4-intuitive-explanation}}. It costs one field at ingestion. It is very
> expensive to work out later, when someone asks whether a particular model
> was allowed to be trained on a particular table.

{{ch:rai-privacy}} covers this properly. The point here is that it belongs at
collection time, because that is the only moment when the answer is cheap.

### 5.4 Batch and streaming

{#tbl:batch-vs-streaming caption="Batch and streaming ingestion. The right choice follows from how fresh the data must be, not from which is more modern."}

| | Batch | Streaming |
|---|---|---|
| Latency | minutes to hours | seconds |
| Reprocessing | easy — rerun the job | hard — replay a log |
| Failure handling | rerun the window | checkpoints and offsets |
| Complexity | low | substantially higher |
| Right when | daily reporting, training data | fraud, personalisation, monitoring |

Batch means loading data in chunks on a schedule, for example once a night.
Streaming means processing each record as it arrives. Your default should be
batch. Streaming adds a lot of operational complexity. And people often claim
they need fresh data without actually justifying it.

### 5.5 Idempotent loading

Your ingestion job will be run twice at some point. The network will drop, a
scheduler will retry, or an engineer will rerun a window that failed. If
running it twice creates duplicate rows, every number further down is silently
wrong. That is exactly the defect the audit in {{ch:ds-what-it-is}} found.

There are three standard approaches:

**Upsert on a natural key.** `INSERT ... ON CONFLICT UPDATE`. "Upsert" means
insert the row, or update it if it already exists. This needs a key that is
genuinely unique.

**Partition overwrite.** Write each time window to its own partition (a
separate slice of storage) and replace the whole partition each time. This is
simple and robust, and it is the usual choice for batch.

**Deduplicate on read.** Keep everything. Remove duplicates by key and
timestamp when you query. This costs storage and makes queries more complex,
but it keeps the full history.

This is {{term:idempotency}} from {{ch:py-io-apis-sql}}, applied to loads
instead of requests. An idempotent operation gives the same result whether you
run it once or many times, like pressing a lift button twice.

## 6. Mathematical Foundation

### 6.1 Selection bias, quantified

Let $S = 1$ mean "this unit is included in the sample". What you can estimate
is $\E[Y \mid S = 1]$, the average outcome among the people you have. What you
want is $\E[Y]$, the average outcome in the whole population.

By the law of total expectation (the overall average is a weighted mix of the
group averages):

$$
\E[Y] = \E[Y \mid S=1]\,\Prob(S=1) + \E[Y \mid S=0]\,\Prob(S=0)
$$ (eq:selection-decomposition)

So the bias is

$$
\E[Y \mid S=1] - \E[Y] = \Prob(S=0)\,\big(\E[Y \mid S=1] - \E[Y \mid S=0]\big)
$$ (eq:selection-bias-magnitude)

In plain words: the bias equals the share of people you left out, times how
different they are from the people you kept.

Two things follow straight away.

The bias is zero exactly when $\E[Y \mid S=1] = \E[Y \mid S=0]$. That is, when
the included and excluded groups have the same average outcome. This is
precisely the assumption that selection has nothing to do with the outcome.

**The bias does not depend on $n$.** Nothing in
{{eq:selection-bias-magnitude}} involves the sample size. Collecting more
biased data leaves the bias unchanged, but shrinks the standard error. So
your interval tightens around the wrong value.

### 6.2 Survivorship bias worked

Suppose you evaluate an investment strategy using only funds that still exist.
Say 60% of funds survive a decade. The survivors return 8% on average. The
funds that closed had returned $-3\%$ before closing.

The average you observe is 8%. The true average, from
{{eq:selection-decomposition}}, is:

$$
\E[Y] = (0.08)(0.6) + (-0.03)(0.4) = 0.048 - 0.012 = 0.036
$$

So the truth is 3.6%, not 8%. The bias is 4.4 percentage points. That is
bigger than most effects anyone is trying to detect. Check it with
{{eq:selection-bias-magnitude}}: $0.4 \times (0.08 - (-0.03)) = 0.044$ ✓.

In plain words: by looking only at the winners, you more than doubled the
apparent return.

Notice that the bias grows with two things: how many units drop out, and how
different the dropouts are. In survivorship situations both are usually
large. Whatever caused units to drop out is usually linked to the outcome.
Funds close *because* they performed badly.

### 6.3 The design effect, worked

A dataset has 2,000,000 events from 40,000 users. So $\bar{m} = 50$ events per
user. The correlation within each user, on the metric you care about, is
$\rho = 0.3$.

$$
\text{DEFF} = 1 + (50 - 1)(0.3) = 1 + 14.7 = 15.7
$$

$$
n_{\text{eff}} = \frac{2{,}000{,}000}{15.7} \approx 127{,}000
$$

The effective sample is 127,000, not 2,000,000. The standard error scales as
$1/\sqrt{n}$ ({{ch:math-inference}}). So if you treat the events as
independent, you understate the standard error by $\sqrt{15.7} \approx 4.0\times$.
A stated 95% confidence interval is then about a quarter of its correct width.
Its real coverage (how often it contains the true value) is far below 95%.

> IMPORTANT: This is the most common way confidence intervals in industry
> analyses go wrong. And you cannot see it. The arithmetic is correct, the code
> runs, and the interval is simply four times too narrow. The fix is to
> aggregate to the independent unit, one row per user, or to use a method that
> accounts for clustering. {{ch:ds-experiments}} returns to this, because
> choosing the randomisation unit is the same question.

## 7. Implementation

The code below simulates selection bias, survivorship bias, stratified
sampling and the design effect. It measures how wrong the naive numbers are.

```python {tier=A name=sampling-and-bias}
"""Selection bias, the design effect, and why more data does not help.
"""
import numpy as np
import pandas as pd

rng = np.random.default_rng(0)

# --- eq. 22.3: bias does not shrink with n ----------------------------------
print("=" * 70)
print("selection bias is not a small-sample problem")
print("=" * 70)

TRUE_MEAN = 50.0


def biased_sample(n):
    """Users are sampled with probability increasing in their value —
    a convenience sample of the engaged."""
    pop = rng.normal(TRUE_MEAN, 15, n * 6)
    p_include = 1 / (1 + np.exp(-(pop - 50) / 8))      # value-dependent
    keep = rng.random(len(pop)) < p_include
    return pop[keep][:n], pop


print(f"{'n':>10} {'sample mean':>13} {'95% CI half-width':>19} "
      f"{'covers 50?':>12}")
for n in (100, 1_000, 10_000, 100_000):
    sample, _ = biased_sample(n)
    m = sample.mean()
    hw = 1.96 * sample.std(ddof=1) / np.sqrt(len(sample))
    covers = abs(m - TRUE_MEAN) < hw
    print(f"{n:>10,} {m:>13.3f} {hw:>19.3f} {str(covers):>12}")

print("\nThe interval narrows and the estimate does not approach 50. More")
print("data makes the wrong answer more confident (eq. 22.3).")

# --- eq. 22.4: survivorship bias, worked ------------------------------------
print("\n" + "=" * 70)
print("survivorship bias")
print("=" * 70)
n_funds = 20_000
true_return = rng.normal(0.036, 0.12, n_funds)
# Funds with poor returns are more likely to close.
p_survive = 1 / (1 + np.exp(-(true_return - 0.0) / 0.06))
survived = rng.random(n_funds) < p_survive

print(f"all funds        : mean return {true_return.mean():>7.3%}  "
      f"n={n_funds:,}")
print(f"survivors only   : mean return {true_return[survived].mean():>7.3%}  "
      f"n={survived.sum():,}")
print(f"closed funds     : mean return {true_return[~survived].mean():>7.3%}  "
      f"n={(~survived).sum():,}")

# Verify eq. 22.3 numerically.
p_out = (~survived).mean()
predicted_bias = p_out * (true_return[survived].mean()
                          - true_return[~survived].mean())
actual_bias = true_return[survived].mean() - true_return.mean()
print(f"\nbias predicted by eq. 22.3 : {predicted_bias:>7.4f}")
print(f"bias measured              : {actual_bias:>7.4f}")
assert abs(predicted_bias - actual_bias) < 1e-9
print("Analysing only survivors overstates returns by "
      f"{actual_bias*100:.1f} percentage points.")

# --- eq. 22.1: stratification reduces variance ------------------------------
print("\n" + "=" * 70)
print("stratified vs simple random sampling")
print("=" * 70)

# Three strata with very different means — the case where stratifying helps.
strata = {"small": (0.60, 20.0, 5.0), "medium": (0.30, 60.0, 8.0),
          "large": (0.10, 150.0, 20.0)}
population = np.concatenate([
    rng.normal(mu, sd, int(400_000 * w)) for w, mu, sd in strata.values()])
labels = np.concatenate([
    np.full(int(400_000 * w), name) for name, (w, _, _) in strata.items()])
true_mean = population.mean()

n_sample = 600
srs_means, strat_means = [], []
for _ in range(2000):
    idx = rng.choice(len(population), n_sample, replace=False)
    srs_means.append(population[idx].mean())

    total = 0.0
    for name, (w, _, _) in strata.items():
        pool = population[labels == name]
        take = max(2, int(n_sample * w))
        total += w * rng.choice(pool, take, replace=False).mean()
    strat_means.append(total)

print(f"true population mean        : {true_mean:.3f}")
print(f"{'scheme':<22} {'mean of estimates':>18} {'sd of estimates':>17}")
print(f"{'simple random':<22} {np.mean(srs_means):>18.3f} "
      f"{np.std(srs_means):>17.3f}")
print(f"{'stratified':<22} {np.mean(strat_means):>18.3f} "
      f"{np.std(strat_means):>17.3f}")
print(f"\nvariance reduction: {np.var(srs_means)/np.var(strat_means):.1f}x "
      f"for the same sample size (eq. 22.1)")
print("Both are unbiased; stratifying removes the luck of the draw across")
print("strata, which is where most of the variance was.")

# --- eq. 22.2: the design effect --------------------------------------------
print("\n" + "=" * 70)
print("clustered data: 'we have millions of rows' is not millions of samples")
print("=" * 70)

n_users, per_user = 40_000, 50
user_effect = rng.normal(0, 6.0, n_users)          # persistent per-user level
noise = rng.normal(0, 9.2, (n_users, per_user))
events = user_effect[:, None] + noise
flat = events.ravel()

# Intra-cluster correlation: share of variance that is between-user.
var_between = user_effect.var()
var_within = noise.var()
rho = var_between / (var_between + var_within)
deff = 1 + (per_user - 1) * rho

naive_se = flat.std(ddof=1) / np.sqrt(len(flat))
user_means = events.mean(axis=1)
correct_se = user_means.std(ddof=1) / np.sqrt(n_users)

print(f"{len(flat):,} events from {n_users:,} users ({per_user} each)")
print(f"intra-cluster correlation rho : {rho:.3f}")
print(f"design effect (eq. 22.2)      : {deff:.1f}")
print(f"effective sample size         : {len(flat)/deff:,.0f}")
print(f"\nnaive SE (events independent) : {naive_se:.5f}")
print(f"correct SE (user-level)       : {correct_se:.5f}")
print(f"understatement factor         : {correct_se/naive_se:.1f}x "
      f"(sqrt(DEFF) = {np.sqrt(deff):.1f})")
print("\nA 95% interval computed the naive way is about a quarter of its")
print("correct width. The arithmetic is right; the independence assumption")
print("is not.")
```

## 8. Practical Example

Enforcing a data contract at the boundary is the single most valuable habit in
ingestion. Below is a small validator and the drift it catches.

```python {tier=A name=data-contract-validation}
"""A data contract enforced at ingestion, catching drift before it spreads.

Each violation is a change that produces plausible wrong numbers rather than
an error, which is why it must be checked explicitly.
"""
import numpy as np
import pandas as pd

rng = np.random.default_rng(3)


class ContractViolation(Exception):
    pass


CONTRACT = {
    "fields": {
        "user_id":   {"dtype": "int64",    "nullable": False, "unique": True},
        "signup_at": {"dtype": "datetime", "nullable": False},
        "plan":      {"dtype": "object",   "allowed": {"free", "pro",
                                                       "enterprise"}},
        "spend_gbp": {"dtype": "float",    "min": 0.0, "max": 50_000.0,
                      "max_null_frac": 0.20},
    },
    "rows": {"min": 800, "max": 5_000},
}


def validate(df: pd.DataFrame, contract: dict, name: str = "batch") -> None:
    problems = []

    n = len(df)
    lo, hi = contract["rows"]["min"], contract["rows"]["max"]
    if not lo <= n <= hi:
        problems.append(f"row count {n:,} outside expected [{lo:,}, {hi:,}]")

    for field, rules in contract["fields"].items():
        if field not in df.columns:
            problems.append(f"{field}: missing entirely")
            continue
        s = df[field]

        if rules["dtype"] == "datetime" and not pd.api.types.is_datetime64_any_dtype(s):
            problems.append(f"{field}: expected datetime, got {s.dtype}")
        elif rules["dtype"] == "int64" and not pd.api.types.is_integer_dtype(s):
            problems.append(f"{field}: expected integer, got {s.dtype}")
        elif rules["dtype"] == "float" and not pd.api.types.is_float_dtype(s):
            problems.append(f"{field}: expected float, got {s.dtype}")

        if not rules.get("nullable", True) and s.isna().any():
            problems.append(f"{field}: {s.isna().sum():,} nulls, none allowed")
        if "max_null_frac" in rules and s.isna().mean() > rules["max_null_frac"]:
            problems.append(f"{field}: null fraction {s.isna().mean():.1%} "
                            f"exceeds {rules['max_null_frac']:.0%}")
        if rules.get("unique") and s.duplicated().any():
            problems.append(f"{field}: {s.duplicated().sum():,} duplicates, "
                            f"must be unique")
        if "allowed" in rules:
            unexpected = set(s.dropna().unique()) - rules["allowed"]
            if unexpected:
                problems.append(f"{field}: unexpected values {sorted(unexpected)}")
        if "min" in rules and s.dropna().lt(rules["min"]).any():
            problems.append(f"{field}: values below {rules['min']}")
        if "max" in rules and s.dropna().gt(rules["max"]).any():
            worst = s.max()
            problems.append(f"{field}: max {worst:,.0f} exceeds {rules['max']:,.0f}")

    if problems:
        raise ContractViolation(
            f"{name}: {len(problems)} violation(s)\n  - "
            + "\n  - ".join(problems))
    print(f"{name}: passed ({n:,} rows)")


def make_batch(n=2000, **defects):
    df = pd.DataFrame({
        "user_id": np.arange(1, n + 1),
        "signup_at": pd.to_datetime("2026-01-01")
                     + pd.to_timedelta(rng.integers(0, 200, n), "D"),
        "plan": rng.choice(["free", "pro", "enterprise"], n, p=[.7, .25, .05]),
        "spend_gbp": np.where(rng.random(n) < 0.08, np.nan,
                              rng.gamma(2, 60, n).round(2)),
    })
    if defects.get("units_changed"):        # pounds became pence
        df["spend_gbp"] *= 100
    if defects.get("new_category"):
        df.loc[df.index[:40], "plan"] = "team"
    if defects.get("duplicated_batch"):
        df = pd.concat([df, df.iloc[:300]], ignore_index=True)
    if defects.get("more_nulls"):
        mask = rng.random(len(df)) < 0.35
        df.loc[mask, "spend_gbp"] = np.nan
    return df


print("a clean batch:")
validate(make_batch(), CONTRACT, "2026-08-13")

print("\nnow the four drifts from table 22.1 that do NOT raise an error on")
print("their own — each would silently corrupt downstream numbers:\n")

for label, defect in [
    ("units changed (GBP -> pence)", {"units_changed": True}),
    ("new category appeared", {"new_category": True}),
    ("batch loaded twice", {"duplicated_batch": True}),
    ("upstream started dropping values", {"more_nulls": True}),
]:
    try:
        validate(make_batch(**defect), CONTRACT, label)
    except ContractViolation as exc:
        first = str(exc).splitlines()[1].strip()
        print(f"  {label:<34} CAUGHT: {first[2:]}")

print("\nWithout the contract:")
bad = make_batch(units_changed=True)
clean = make_batch()
print(f"  mean spend, clean batch  : £{clean['spend_gbp'].mean():>12,.2f}")
print(f"  mean spend, units changed: £{bad['spend_gbp'].mean():>12,.2f}")
print("  Both are plausible-looking numbers. Only one is in pounds.")

# --- idempotent loading ------------------------------------------------------
print("\n" + "=" * 70)
print("idempotent loading: the job WILL run twice")
print("=" * 70)

warehouse = pd.DataFrame(columns=["user_id", "day", "spend"])
batch = pd.DataFrame({"user_id": [1, 2, 3], "day": "2026-08-13",
                      "spend": [10.0, 20.0, 30.0]})


def naive_append(wh, b):
    return pd.concat([wh, b], ignore_index=True)


def partition_overwrite(wh, b, day):
    kept = wh[wh["day"] != day]
    return pd.concat([kept, b], ignore_index=True)


naive = warehouse.copy()
idem = warehouse.copy()
for attempt in range(1, 4):
    naive = naive_append(naive, batch)
    idem = partition_overwrite(idem, batch, "2026-08-13")
    print(f"  after run {attempt}: naive total £{naive['spend'].sum():>6.0f}, "
          f"idempotent total £{idem['spend'].sum():>6.0f}")

print("\nThe naive load triples revenue after two retries. The partition")
print("overwrite is unchanged — which is what makes a rerun safe.")
```

## 9. Common Mistakes

**Assuming the sample represents the population.** Ask what had to happen for
a row to exist.

**Believing more data fixes bias.** It does not. It narrows the interval around
the wrong value ({{eq:selection-bias-magnitude}}).

**Analysing only survivors.** The group that was left out is usually the one
that tells you the most.

**Treating clustered observations as independent.** The design effect can be
15× or more. Your intervals are then far too narrow.

**Using convenience samples for inference.** They are fine for exploring. They
are invalid for estimating a quantity about a whole population.

**Not recording provenance.** A number you cannot trace is a number you cannot
defend.

**No data contract.** Silent schema drift produces believable wrong numbers.

**Checking only a minimum row count.** Ten times the expected rows is as
suspicious as none.

**Loads that are not idempotent.** The job will be rerun, and duplicates
inflate everything.

**Choosing streaming by default.** It has a big operational cost. And people
often claim they need fresh data without justifying it.

## 10. Connection to Previous Chapters

{{ch:ds-what-it-is}} introduced the data-generating process. This chapter
covers the part of it you can actually control and record.
{{ch:math-inference}} supplied the standard error that {{eq:design-effect}}
corrects. It also supplied the independence assumption; the design effect
measures what happens when that assumption fails. {{ch:py-io-apis-sql}}
supplied idempotency, used here for loads. It also covered the file-format
choices that decide whether column types survive ingestion.

Looking forward:

- {{ch:ds-cleaning}} handles the defects a contract catches.
- {{ch:ds-experiments}} meets the clustering question again, as the choice of
  randomisation unit. The mathematics is the same.
- {{ch:ds-leakage}} shows what happens when the selection process is related
  to the target.

Beyond Part III: {{ch:mle-pipelines}} formalises checked ingestion, and
{{ch:ops-versioning}} extends provenance to full data lineage (the complete
family tree of every dataset). {{cite:sculley2015}} is the reference for
undeclared data dependencies as technical debt.

## 11. Exercises

**Beginner**

1. Take a dataset of completed purchases. Name three populations it leaves
   out.
2. Give an example of survivorship bias from a field you know.
3. When is stratified sampling better than simple random sampling?
4. List five things a minimal provenance record should contain.
5. Which kinds of schema drift are safe, and why?

**Intermediate**

6. Use {{eq:selection-bias-magnitude}} to compute the bias when 30% are left
   out, the included mean is 70, and the excluded mean is 40.
7. Compute the design effect for 20 observations per cluster with
   $\rho = 0.15$. Then compute the effective sample size for 500,000 rows.
8. Write a data contract for a table you have worked with. Include a
   row-count range.
9. Explain why a load must be idempotent. Give a concrete failure.
10. A dataset has one row per event, and you analyse it per event. When is
    that valid?
11. Give a schema change that raises no error but changes every number
    downstream.

**Advanced**

12. Derive {{eq:selection-bias-magnitude}} from
    {{eq:selection-decomposition}}.
13. Derive the design effect {{eq:design-effect}} for clusters of equal size
    where every pair inside a cluster has the same correlation $\rho$
    (exchangeable correlation).
14. Under what conditions can you correct selection bias by reweighting? What
    must you know to do it?
15. Design an ingestion system that detects all seven drift types in
    {{tbl:schema-drift-kinds}}. Say which ones need a comparison with past
    data.

**Implementation**

16. Extend the validator to check freshness. Also make it compare a batch's
    distribution against a stored reference.
17. Implement stratified sampling for a dataframe. Check by experiment that it
    gives the variance reduction of {{eq:stratified-variance}}.
18. Write a function that estimates the intra-cluster correlation and the
    effective sample size from a clustered dataset.
19. Implement all three idempotent load strategies. Show that each one is
    unaffected by running twice.

**Reasoning**

20. Your team has 50 million rows and wants tighter confidence intervals. What
    do you ask before you agree that the sample is large?
21. Data contracts add friction between teams. Argue both sides, and say where
    you would draw the boundary.

## 12. Chapter Summary

Every conclusion is about whoever ended up in the dataset. Selection bias
happens when being included depends on something linked to the outcome. Its
size is $\Prob(S=0)$, the share left out, times the difference in averages
between the included and excluded groups. That quantity does not involve the
sample size. More biased data does not help. It only narrows the interval
around the wrong value.

Survivorship bias is selection on survival, and it is everywhere: successful
companies, funds still listed, users who finished onboarding. The question to
ask is always: what had to happen for a row to exist?

The sampling scheme decides which estimates are unbiased and what the standard
error is. Stratifying reduces variance when the strata differ, because it
removes the luck of how many of each group you drew. Clustering increases
variance by the design effect $1 + (\bar{m}-1)\rho$. That factor is often ten
times or more, and it is the most common reason industry confidence intervals
are too narrow.

Provenance makes a number defensible. It means the source, the extraction
time, the code version, the transformations, the row counts, and who to ask.
You cannot recover it after the fact.

Schema drift changes an input without announcing it. The dangerous cases are
the silent ones: changed units, changed encodings, and backfills. All of them
produce believable numbers that are wrong. A data contract turns these into
failures at ingestion time. It states types, whether nulls are allowed,
ranges, allowed values, and an expected row-count *range*.

Ingestion jobs get rerun. So loads must be idempotent, using upsert, partition
overwrite, or deduplication on read. Otherwise a single retry silently
multiplies every total.
