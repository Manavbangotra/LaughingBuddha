---
id: ds-what-it-is
number: 21
part: III
tier: focused
status: reviewed
requires: [py-pandas, math-inference]
provides: [data-generating-process, data-drift-term, concept-drift-term]
citations: [sculley2015, automind2025]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Say what makes data science different from statistics, analytics and
   machine learning engineering. Explain why the borders between them are
   blurry.
2. Describe the real lifecycle of a data-science project, and where the
   effort actually goes.
3. Explain why understanding the data-generating process (how the data came
   to exist) matters more than choosing a model.
4. Recognise the ways projects fail that have nothing to do with modelling.
5. Tell data drift apart from concept drift. Explain why both make a deployed
   model get worse over time.
6. Say honestly what AI agents have automated in this work, and what they have
   not.
7. Turn a business question into a data question you can actually answer.
   Spot when that cannot be done.

## 2. Why This Matters

Most introductions to data science are a list of techniques. That is a poor
guide to the real work. The techniques are the easy part, and more and more
they are done for you.

Two facts shape everything in this part.

**The modelling is a small fraction of the effort.** {{cite:sculley2015}} made
this point in a memorable way about machine learning (ML) systems running in
the real world. They drew the model code as a small box in the middle of a
large diagram of everything else. The same is true of analysis. On any real
project, most of the time goes on three things: understanding where the data
came from, getting it into a usable state, and deciding whether the answer can
be trusted.

**Most failures are not modelling failures.** Projects fail for reasons like
these:

- the question could not be answered from the data you had;
- the training data did not look like production data (the data the model
  meets in real use);
- a correlation was read as a cause;
- the metric you optimised was not the one anyone cared about.

A better model fixes none of these.

In plain words: a fancier engine does not help if you are driving to the wrong
town.

This chapter sets up the rest of the part by naming these failure modes
clearly. The chapters that follow then deal with them one at a time.

## 3. Prerequisites

You need {{ch:py-pandas}} for dataframes (tables in Python). You need
{{ch:math-inference}} for one key idea: every measured number carries
uncertainty. Nothing else.

## 4. Intuitive Explanation

### 4.1 What the job actually is

Data science is the practice of answering questions with data, under
uncertainty, in a way that holds up when someone checks it carefully.

Notice that this definition is about *answering questions*, not *building
models*. That is on purpose. A model is one way of answering some questions.
Many valuable analyses use no model at all. And many models answer a question
nobody asked.

The neighbouring fields overlap a lot:

{#tbl:adjacent-fields caption="How the adjacent disciplines differ in emphasis. The boundaries are institutional rather than principled, and any real role spans several columns."}

| Discipline | Primary output | Emphasis |
|---|---|---|
| Statistics | an inference with quantified uncertainty | correctness, assumptions |
| Analytics | a description of what happened | clarity, timeliness |
| Data science | a decision-supporting answer | judgement across the whole chain |
| ML engineering | a system that serves predictions | reliability, latency, scale |
| Research | a new method | novelty, generality |

What makes data science, as people actually do it, different is **span**. One
person is expected to do the whole chain:

- question the source of the data;
- clean it;
- analyse it;
- model it;
- evaluate it;
- explain the result to someone who will act on it.

Errors leak from one stage into the next. A mistake in cleaning shows up as a
strange result in modelling. That is why owning the whole chain matters.

### 4.2 Where the effort goes

People often repeat the claim that data scientists spend 80% of their time on
data preparation. The exact number is folklore: nobody really measured it. But
the shape is right. Here is a realistic breakdown of a project that makes it
all the way to production:

```text
question framing      ▓▓▓                      what are we actually asking?
data understanding    ▓▓▓▓▓▓▓                  where did this come from?
cleaning & joining    ▓▓▓▓▓▓▓▓▓▓▓▓             the bulk of it
exploration           ▓▓▓▓▓▓
feature engineering   ▓▓▓▓▓▓▓
modelling             ▓▓▓                      the part tutorials cover
evaluation            ▓▓▓▓▓
communication         ▓▓▓▓
deployment & monitor  ▓▓▓▓▓▓▓
```

The two largest blocks are the two that no tutorial teaches. That is not an
accident. They are the parts that depend on your specific dataset. You cannot
show them with a generic example.

### 4.3 The data-generating process

The single most valuable thing to know about a dataset is not stored in it.

The {{term:data-generating-process}} is the real-world mechanism that produced
your rows. It covers who was measured, when, with what instrument, under what
conditions, and, most importantly, who was left out. Here are questions worth
asking before any analysis:

- **Who is in this data, and who is missing?** A dataset of customers leaves
  out everyone who did not become a customer. Often those are exactly the
  people you care about.
- **When was each field filled in?** A field written after the event you are
  predicting cannot be used to predict it ({{ch:ds-leakage}}). It would be
  like using tomorrow's newspaper to "predict" today's weather.
- **What does a missing value mean here?** It could mean "not measured", "does
  not apply", or "the real value is zero" ({{ch:ds-cleaning}}).
- **Has the definition changed?** Columns get redefined and backfilled (filled
  in later with values computed a new way). Nothing in the table records that
  this happened.
- **What decisions were made using this data before?** Suppose a model already
  acts on these users, for example by choosing what they see. Then the data
  shows the model's behaviour, not the users' real preferences
  ({{ch:ds-recsys}}).

> IMPORTANT: You cannot get this information by staring at the data harder.
> You have to ask the people who produced it, read the ingestion code (the code
> that loads the data in), or examine the source system. An analyst who will
> not do that is guessing, however clever the model is.

### 4.4 Why deployed models decay

A model is a statement about a relationship that held in the past. The world
does not stand still. It moves in two distinct ways.

**{{term:data-drift-term}}**: the inputs change. Your users get younger, a new
market opens, or a sensor is recalibrated. $p(x)$, the distribution of inputs,
moves away from what it was in the training data.

**{{term:concept-drift-term}}**: the *relationship* changes. The same input
now leads to a different outcome. For example, a price point that used to
signal a premium customer now signals a bargain hunter. $p(y \mid x)$, the
chance of each outcome given the input, moves.

The second kind is harder to catch, because the inputs may look completely
normal. Monitoring the inputs catches data drift. Only monitoring the outcomes
catches concept drift. And outcomes often arrive late ({{ch:mle-drift}}). For
example, you only learn whether a loan defaulted months after you approved it.

## 5. Formal Explanation

### 5.1 The lifecycle

```mermaid {#fig:ds-lifecycle caption="The data-science lifecycle. The loops are the point: almost every stage sends you back to an earlier one, and a project that proceeds linearly has usually skipped the checking."}
graph TD
  Q[frame the question] --> D[understand the source]
  D --> C[clean and join]
  C --> E[explore]
  E --> D
  E --> F[engineer features]
  F --> M[model]
  M --> V[evaluate]
  V --> F
  V --> Q
  V --> S[ship]
  S --> MON[monitor]
  MON --> C
  MON --> Q
```

The backward arrows carry most of the value. Exploring the data often shows
that the cleaning was wrong. Evaluating the model often shows that the
question was framed badly. Monitoring often shows that the world has moved.

### 5.2 Framing a question

Business questions can rarely be answered exactly as they are asked. Turning
them into answerable questions follows a standard pattern.

{#tbl:question-framing caption="Translating business questions into answerable ones. The right-hand column is what you can actually compute; the gap between the two columns is where most disagreement lives."}

| As asked | As answerable |
|---|---|
| "Why are sales down?" | "Which segments declined, by how much, relative to what baseline?" |
| "Will this customer churn?" | "What is P(no activity in 30 days \| features as of today)?" |
| "Is the new design better?" | "Does variant B raise conversion by ≥1pp at 80% power?" |
| "Can we predict demand?" | "What is next week's units sold, and what error is acceptable?" |

In plain words: the left column is what people say. The right column is
something you can compute. "1pp" means one percentage point, for example from
5% to 6%.

Three things must be fixed before any work starts.

**The decision.** What will be done differently depending on the answer? If
nothing will change, the analysis is not worth doing.

**The metric.** It must be defined precisely, including the population (who
counts) and the window (over what period). "Churn" means nothing until you say
"inactive for how long, measured from when".

**The threshold.** How big an effect actually matters? This sets the sample
size you need ({{ch:math-inference}}). You should agree on it before you look
at the data.

> WARNING: If you agree the threshold *after* seeing the result, the analysis
> turns into a negotiation. It is the same selection problem as the multiple
> comparisons in {{ch:math-inference}}. There, testing many hypotheses lets you
> find one that "works" by chance. Here, trying many acceptance criteria lets
> you pick the one that makes the result look good.

### 5.3 How projects fail

{#tbl:failure-modes caption="How data-science projects fail, and where each is addressed. Only one row is a modelling problem."}

| Failure | Where addressed |
|---|---|
| The question was not answerable from this data | this chapter |
| The sample does not represent the population | {{ch:ds-collection}} |
| Missing values were handled without knowing why they were missing | {{ch:ds-cleaning}} |
| A correlation was interpreted causally | {{ch:ds-causation}} |
| The experiment was underpowered or peeked at | {{ch:ds-experiments}} |
| A feature will not exist at prediction time | {{ch:ds-leakage}} |
| The validation split leaked | {{ch:ds-leakage}} |
| The metric optimised was not the one that mattered | {{ch:ml-metrics}} |
| The model was fine and the world changed | {{ch:mle-drift}} |
| Nobody acted on the result | this chapter |

Take the last row as seriously as the others. An analysis nobody uses is worth
exactly as much as a wrong one. The usual causes are simple. Nobody worked out
what decision the analysis was for. Or the result arrived after the decision
had already been made.

### 5.4 What agents have automated

The mechanical stages are now largely automated. It is worth being specific
about which ones.

**Largely automated.**

- Writing SQL queries from a plain description.
- Producing a first-pass exploratory analysis.
- Suggesting feature transformations.
- Trying many model families and hyperparameters (settings you choose before
  training).
- Making plots.
- Writing the routine code around all of this.

Frameworks now attempt whole workflows from start to finish
{{cite:automind2025}}. {{maturity:EMERGING}}

**Not automated.**

- Knowing which question is worth asking.
- Knowing how the data was generated, and what that rules out.
- Recognising confounding, where a hidden third factor drives both things you
  are comparing.
- Noticing that a join changed the number of rows.
- Judging whether an effect is big enough to act on.
- Deciding what to do when the answer is inconvenient.

The pattern is this: **generation is cheap and verification is not**. The tasks
that became free had two things in common. Their output could be checked, and
they did not require knowing anything outside the dataset. What is left
requires context that the data does not contain.

> RESEARCH NOTE: The practical result is surprising. A plausible-looking
> analysis can now be produced in seconds. So the failure modes in
> {{tbl:failure-modes}} matter *more* than before, not less. An agent will
> produce a confounded comparison as easily as a human, and much faster. The
> skill that has gone up in value is recognising that an answer is wrong.
> {{part:20}} develops this further, once agents have been covered properly.

## 6. Mathematical Foundation

### 6.1 What a model is claiming

A supervised model (one trained on examples with known answers) estimates a
conditional distribution. That is, it estimates how likely each outcome is,
given the inputs:

$$
\hat{p}(y \mid \vec{x}) \approx p(y \mid \vec{x})
$$ (eq:model-claim)

Read it as: "the model's guess at the probability of y given x is close to the
true probability of y given x". Two assumptions are hidden inside that
"approximately equal" sign. Both often fail.

**The training data comes from the same distribution as deployment.**
Formally, the training pairs and the future pairs share one joint distribution
$p(\vec{x}, y)$. Drift is exactly what happens when this fails.

**The observations are independent.** Every standard error in
{{ch:math-inference}} depends on this. It fails in several common cases:

- the same user appears in many rows;
- the observations are ordered in time ({{ch:ds-timeseries}});
- the system's own output affected the data ({{ch:ds-recsys}}).

You cannot check either assumption from the data alone. Both are claims about
the data-generating process.

### 6.2 Decomposing drift

You can write the joint distribution in two ways:

$$
p(\vec{x}, y) = p(y \mid \vec{x})\,p(\vec{x}) = p(\vec{x} \mid y)\,p(y)
$$ (eq:joint-factorisations)

In plain words: "how likely is this input together with this outcome" equals
"how likely is the outcome given the input, times how likely is the input". It
also equals the same thing with the roles swapped.

Drift is a change in this joint distribution between training time and
deployment. Each way of splitting it up names a kind of drift:

- **Covariate shift**: $p(\vec{x})$ changes, $p(y \mid \vec{x})$ does not. The
  relationship still holds; you are just seeing different inputs. You can
  often fix this by reweighting, giving more weight to training examples that
  look like the new inputs.
- **Concept drift**: $p(y \mid \vec{x})$ changes. The relationship itself is
  different. You need to retrain on new labels (new known outcomes).
- **Label shift**: $p(y)$ changes, $p(\vec{x} \mid y)$ does not. This is common
  in fraud and in how widespread a disease is. You can correct it if you can
  estimate the new base rate (how common each outcome is now). That
  correction is the Bayes' theorem argument from {{ch:math-probability}}.

The practical difference is what you can detect, and when. You can detect
input drift straight away, from the features alone. You can only detect
concept drift once the labels arrive, which may be weeks later
({{ch:mle-drift}}).

### 6.3 Why sample size and effect size determine feasibility

Before a project even starts, {{eq:sample-size}} from {{ch:math-inference}}
tells you whether the question can be answered with the data you have.

Suppose you want to detect a difference $\delta$ in a proportion that is near
$\bar{p}$. You use 5% significance (a 5% chance of a false alarm) and 80% power
(an 80% chance of catching a real effect). The number of people you need in
each group is:

$$
n \approx \frac{2(1.96 + 0.84)^{2}\,\bar{p}(1-\bar{p})}{\delta^{2}}
$$

Now take a conversion rate near 5%. You want to detect a 0.5 percentage-point
absolute improvement, say from 5% to 5.5%:

$$
n \approx \frac{2(7.84)(0.05)(0.95)}{0.005^{2}} = \frac{0.745}{0.000025} \approx 29{,}800
$$

That is the number needed per variant, meaning per version of the page. If the
site gets 2,000 visitors a week, that is fifteen weeks of traffic.

In plain words: a small improvement on a small rate needs a lot of visitors
before you can tell it apart from luck.

That calculation takes two minutes. It can stop an impossible project before
anyone builds anything. That is one of the most valuable things a data
scientist does. {{sec:7-implementation}} works it out for a range of cases.

## 7. Implementation

The code below does three things. It computes the sample size and duration
for several scenarios, so you can see which projects are feasible. It shows
how much mess a raw dataset contains. And it simulates the two kinds of drift.

```python {tier=A name=project-feasibility}
"""Framing and feasibility: the arithmetic that should precede a project.

Nothing here is modelling. All of it decides whether modelling is worth doing.
"""
import numpy as np
import pandas as pd

# --- eq. 21.4: is the question answerable with the traffic available? -------
def required_n(delta, p_bar, alpha_z=1.96, beta_z=0.84):
    """Per-variant sample size to detect an absolute difference delta."""
    return 2 * (alpha_z + beta_z) ** 2 * p_bar * (1 - p_bar) / delta ** 2


print("Feasibility before any modelling: how long must an experiment run?\n")
weekly_traffic = 2000
print(f"{'baseline':>9} {'target lift':>12} {'n per arm':>11} "
      f"{'weeks at 2k/wk':>16}")
for p_bar in (0.05, 0.20):
    for delta in (0.005, 0.01, 0.02, 0.05):
        n = required_n(delta, p_bar)
        weeks = 2 * n / weekly_traffic          # two arms
        flag = "  <- infeasible" if weeks > 12 else ""
        print(f"{p_bar:>9.1%} {delta:>12.1%} {n:>11,.0f} "
              f"{weeks:>16.1f}{flag}")

print("\nDetecting a 0.5pp lift on a 5% baseline needs ~30k per arm — thirty")
print("weeks of traffic here. That answer costs two minutes and can stop an")
print("infeasible project before anyone writes a model.")

# --- the effort distribution, measured on a real-ish pipeline ---------------
print("\n" + "=" * 68)
print("where the effort actually goes")
print("=" * 68)

rng = np.random.default_rng(0)
n = 40_000

# A deliberately messy source, of the kind that actually arrives.
raw = pd.DataFrame({
    "user_id": rng.integers(1, 9000, n),
    "signup": pd.to_datetime("2025-01-01") + pd.to_timedelta(
        rng.integers(0, 500, n), "D"),
    "channel": rng.choice(["web", "Web", "app", " app", None], n,
                          p=[0.35, 0.1, 0.3, 0.1, 0.15]),
    "revenue": np.where(rng.random(n) < 0.12, np.nan,
                        rng.gamma(2, 30, n)),
    "country": rng.choice(["GB", "gb", "US", "FR", ""], n,
                          p=[0.3, 0.1, 0.3, 0.2, 0.1]),
})

issues = {
    "rows": len(raw),
    "duplicate user_ids": int(raw["user_id"].duplicated().sum()),
    "missing revenue": int(raw["revenue"].isna().sum()),
    "missing channel": int(raw["channel"].isna().sum()),
    "channel variants": raw["channel"].dropna().nunique(),
    "country variants": raw["country"].nunique(),
    "empty-string countries": int((raw["country"] == "").sum()),
}
print("what an unexamined dataset contains:")
for k, v in issues.items():
    print(f"  {k:<26} {v:>8,}")

cleaned = raw.assign(
    channel=raw["channel"].str.strip().str.lower(),
    country=raw["country"].str.upper().replace("", np.nan),
)
print(f"\nafter two lines of normalisation:")
print(f"  channel variants           {cleaned['channel'].dropna().nunique():>8}"
      f"   (was {issues['channel variants']})")
print(f"  country variants           {cleaned['country'].dropna().nunique():>8}"
      f"   (was {issues['country variants']})")
print("Those variants would have become separate categories in a one-hot")
print("encoding, splitting the same signal across duplicate columns.")

# --- eq. 21.2/21.3: simulating the two kinds of drift -----------------------
print("\n" + "=" * 68)
print("data drift vs concept drift")
print("=" * 68)

def fit_threshold(x, y):
    """A trivial model: the threshold on x that best separates the classes."""
    candidates = np.quantile(x, np.linspace(0.05, 0.95, 60))
    accs = [((x > t) == y).mean() for t in candidates]
    return candidates[int(np.argmax(accs))]


# Training world: y = 1 when x is large.
x_train = rng.normal(50, 10, 20_000)
y_train = (x_train + rng.normal(0, 3, 20_000)) > 55
thr = fit_threshold(x_train, y_train)
base_acc = ((x_train > thr) == y_train).mean()
print(f"trained threshold {thr:.2f}, training accuracy {base_acc:.3f}")

# Covariate shift: inputs move, the RELATIONSHIP is unchanged.
x_cov = rng.normal(62, 10, 20_000)                       # p(x) moved
y_cov = (x_cov + rng.normal(0, 3, 20_000)) > 55          # p(y|x) same
acc_cov = ((x_cov > thr) == y_cov).mean()

# Concept drift: inputs look identical, the relationship inverted.
x_con = rng.normal(50, 10, 20_000)                       # p(x) unchanged
y_con = (x_con + rng.normal(0, 3, 20_000)) < 45          # p(y|x) CHANGED
acc_con = ((x_con > thr) == y_con).mean()

print(f"\n{'scenario':<22} {'mean(x)':>9} {'accuracy':>10} "
      f"{'detectable from x alone?':>26}")
print(f"{'training':<22} {x_train.mean():>9.2f} {base_acc:>10.3f} "
      f"{'—':>26}")
print(f"{'covariate shift':<22} {x_cov.mean():>9.2f} {acc_cov:>10.3f} "
      f"{'yes: the mean moved':>26}")
print(f"{'concept drift':<22} {x_con.mean():>9.2f} {acc_con:>10.3f} "
      f"{'NO: inputs look normal':>26}")

print("\nMonitoring the input distribution catches the first and is blind to")
print("the second — which is the more damaging of the two, and only shows up")
print("once labels arrive (Chapter 48).")

# --- the cost of not identifying the decision -------------------------------
print("\n" + "=" * 68)
print("framing: does the answer change a decision?")
print("=" * 68)
questions = [
    ("Which segment has the highest churn?",
     "yes — determines where retention spend goes"),
    ("What is our average session length?",
     "no decision attached — a number for a slide"),
    ("Will this user churn in 30 days?",
     "yes — triggers an intervention, if one exists"),
    ("How accurate could a churn model be?",
     "only if the accuracy threshold for acting is agreed first"),
]
for q, verdict in questions:
    print(f"  {q:<42} {verdict}")
print("\nAn analysis with no decision attached has the same value as a wrong")
print("one, and costs the same to produce.")
```

## 8. Practical Example

The real habit this chapter teaches is questioning a dataset before you
analyse it. Below is a reusable audit. It asks the questions from
{{sec:4-intuitive-explanation}} automatically, as far as code can.

```python {tier=A name=dataset-audit}
"""A provenance and sanity audit, run before any analysis.

Most of what this finds is invisible in a .head() and fatal downstream.
"""
import numpy as np
import pandas as pd

rng = np.random.default_rng(11)

# A dataset with several realistic, individually-plausible defects.
n = 30_000
start = pd.to_datetime("2025-06-01")
df = pd.DataFrame({
    "user_id": rng.integers(1, 12_000, n),
    "event_time": start + pd.to_timedelta(rng.integers(0, 300, n), "D"),
    "plan": rng.choice(["free", "pro", "enterprise"], n, p=[.7, .25, .05]),
    "spend": rng.gamma(2, 40, n).round(2),
    "region": rng.choice(["EU", "NA", "APAC"], n, p=[.4, .45, .15]),
})
# Defect 1: a column that was only backfilled from a certain date.
df["nps_score"] = np.where(df["event_time"] < "2025-09-01", np.nan,
                           rng.integers(0, 11, n))
# Defect 2: a field populated only AFTER the outcome — target leakage.
df["churned"] = rng.random(n) < 0.18
df["cancellation_reason"] = np.where(df["churned"],
                                     rng.choice(["price", "bug", "moved"], n),
                                     None)
# Defect 3: a duplicated batch, from an ingestion retry.
df = pd.concat([df, df.iloc[:900]], ignore_index=True)


def audit(df, time_col=None, id_col=None, target=None):
    """Ask the questions of section 4.3 mechanically."""
    print(f"rows {len(df):,}  columns {df.shape[1]}\n")

    print(f"{'column':<22} {'dtype':<12} {'null%':>7} {'nunique':>9} "
          f"{'sample':<20}")
    for c in df.columns:
        s = df[c]
        sample = str(s.dropna().iloc[0])[:18] if s.notna().any() else "—"
        print(f"{c:<22} {str(s.dtype):<12} {s.isna().mean():>6.1%} "
              f"{s.nunique():>9,} {sample:<20}")

    print(f"\nexact duplicate rows: {df.duplicated().sum():,}")
    if id_col:
        dup_ids = df[id_col].duplicated().sum()
        print(f"repeated {id_col}: {dup_ids:,} "
              f"({dup_ids/len(df):.1%}) — is one row per {id_col} expected?")

    # Missingness that varies over time almost always means a schema change.
    if time_col:
        print(f"\nmissingness over time (a jump means the column changed):")
        monthly = df.set_index(time_col).resample("MS").apply(
            lambda g: g.isna().mean())
        for c in df.columns:
            if df[c].isna().any():
                series = monthly[c].dropna()
                if len(series) > 1 and series.max() - series.min() > 0.4:
                    first_full = series[series < 0.5].index.min()
                    print(f"  {c}: {series.min():.0%}–{series.max():.0%} "
                          f"across months; only populated from "
                          f"{first_full.date()}")

    # A column almost perfectly determined by the target is a leak.
    if target:
        print(f"\ncolumns suspiciously related to '{target}':")
        for c in df.columns:
            if c == target:
                continue
            present = df[c].notna()
            if present.nunique() < 2:
                continue
            agreement = max((present == df[target]).mean(),
                            (present != df[target]).mean())
            if agreement > 0.95:
                print(f"  {c}: presence agrees with {target} "
                      f"{agreement:.1%} of the time  <- likely target leakage")


audit(df, time_col="event_time", id_col="user_id", target="churned")

print("\n" + "=" * 68)
print("what the audit found, and what each means")
print("=" * 68)
print("1. 900 duplicate rows — an ingestion retry. Every sum and count is")
print("   inflated by 3% until they are removed.")
print("2. nps_score is entirely missing before 2025-09-01 — the column was")
print("   added mid-stream. Training on the full history teaches the model")
print("   that 'missing NPS' means 'earlier period', which is a date proxy.")
print("3. cancellation_reason is populated exactly when churned is true. It")
print("   is a consequence of the target, not a predictor of it. Including it")
print("   gives a model that appears near-perfect and is useless.")
print("\nNone of these are visible in df.head(), and all three would have")
print("produced a confident, wrong result. Chapters 23 and 28 handle them.")
```

## 9. Common Mistakes

**Starting with the model.** The model is the least uncertain part of the
project. The risk lives elsewhere.

**Not identifying the decision.** If no action depends on the answer, the
analysis has no value.

**Accepting a metric definition without fixing the window and the
population.** "Churn" and "active user" mean nothing until someone spells them
out.

**Not asking where the data came from.** Provenance (the history of the data)
is not stored in the data. Yet it decides which conclusions you are allowed to
draw.

**Assuming the sample represents the population.** It represents whoever got
into the dataset ({{ch:ds-collection}}).

**Treating missing values as a nuisance rather than a signal.** Why a value is
missing often tells you something useful ({{ch:ds-cleaning}}).

**Agreeing the success threshold after seeing results.** This is the
multiple-comparisons problem again, applied to the acceptance criterion.

**Ignoring drift after deployment.** A model is a claim about the past.

**Assuming an agent's output is correct because it reads well.** Generation is
cheap. Verification is the real work.

**Delivering after the decision was made.** A correct answer that arrives late
is not a correct answer to anything.

## 10. Connection to Previous Chapters

{{ch:math-inference}} supplies two things. First, the sample-size arithmetic of
{{sec:6-mathematical-foundation}}, which lets you judge feasibility before a
project starts. Second, the multiple-comparisons argument, which explains why
thresholds must be set in advance. {{ch:math-probability}} supplies the
base-rate reasoning behind label shift. {{ch:py-pandas}} supplies the tools the
audit in {{sec:8-practical-example}} is built from.

Looking forward: the failure modes in {{tbl:failure-modes}} are the syllabus
for the rest of this part.

- {{ch:ds-collection}} takes up provenance and sampling.
- {{ch:ds-cleaning}} takes up missing values.
- {{ch:ds-causation}} takes up the causal error.
- {{ch:ds-leakage}} takes up the two defects the audit found.

Beyond Part III: {{ch:mle-drift}} monitors for the kinds of drift split apart
in {{eq:joint-factorisations}}. {{ch:ml-metrics}} covers choosing the right
metric. {{part:20}} returns to what agents can and cannot do, once the agent
material of {{part:17}} is available. {{cite:sculley2015}} is the reference for
why the model is the small box.

## 11. Exercises

**Beginner**

1. Give three questions that data can answer and two that it cannot. Say what
   makes them different.
2. Take the question "are our users happy?". Write an answerable version with
   a metric, a population and a window.
3. Explain the difference between data drift and concept drift. Give an
   example of each.
4. Name four things about a dataset's provenance that are not stored in the
   dataset.
5. Why is "we should build a model" a poor way to start a project?

**Intermediate**

6. Use {{eq:sample-size}} to compute the traffic needed to detect a 1pp lift
   on a 10% baseline. How long does that take at 5,000 visitors a week?
7. A dataset of loan defaults contains only approved applicants. What can you
   conclude from it, and what can you not?
8. Give one case where covariate shift is harmless, and one where it is fatal.
9. Explain why concept drift is harder to detect than data drift. Use
   {{eq:joint-factorisations}} in your answer.
10. A stakeholder asks for "a churn model". List the five questions you would
    ask before writing any code.
11. A column is 100% missing before a certain date. Give two different
    explanations, and say how you would tell them apart.

**Advanced**

12. Write down formally the independence assumption behind {{eq:model-claim}}.
    Give three realistic situations in which it fails.
13. Label shift can be corrected if you can estimate the new base rate. Derive
    the correction using Bayes' theorem ({{ch:math-probability}}).
14. Argue for and against this claim: data science is becoming a discipline of
    checking work rather than producing it.
15. Design a monitoring scheme that detects both kinds of drift. For each
    signal, say what it can and cannot catch, and how long it takes to fire.

**Implementation**

16. Extend the audit in {{sec:8-practical-example}} to flag columns whose
    cardinality (number of distinct values) is close to the row count. Explain
    why that matters.
17. Write a function that takes a dataframe and a time column. It should report
    every column whose null rate changes by more than 30 percentage points
    from one month to the next.
18. Build a feasibility calculator. It takes the baseline rate, the minimum
    detectable effect and the weekly traffic. It returns the required duration,
    and warns if that is above twelve weeks.
19. Simulate covariate shift and concept drift. Show that a monitor watching
    only the input distribution detects only the first.

**Reasoning**

20. Agents can produce an analysis in seconds. Does that make the failure
    modes in this chapter more important or less? Argue carefully.
21. The effort breakdown in {{sec:4-intuitive-explanation}} shows modelling as
    a small slice. Why do courses and tutorials focus on it anyway?

## 12. Chapter Summary

Data science is answering questions with data, under uncertainty, in a way
that holds up when checked. What makes it different in practice is span. One
person owns the whole chain from data source to decision, because errors leak
from one stage into the next.

Modelling is a small part of the effort, and a small part of the risk. Most
failures are not modelling failures. The question could not be answered, the
sample did not represent the population, a correlation was read as a cause, a
feature would not exist at prediction time, or nobody acted on the result.

The most valuable thing to know about a dataset is not in it. The
data-generating process decides which conclusions you can draw. It means who
was measured, when, with what, and who was left out. To recover it, you must
ask people or read the ingestion code. Looking harder at the table will not
help.

Framing a question means fixing three things in advance: the decision the
answer will change; the metric, with its population and window; and the effect
size that matters. Put that effect size into the sample-size formula, and in
about two minutes you know whether the project is feasible at all.

Deployed models decay in two distinct ways. Data drift moves $p(x)$. You can
detect it from the inputs alone. Concept drift moves $p(y \mid x)$. The inputs
still look normal, and you can only detect it once the labels arrive. That
makes concept drift both more damaging and slower to catch.

AI has automated the doing of data science much faster than the judging.
Writing queries, producing exploratory analyses, suggesting features and
trying many models are largely solved. Knowing which question matters, how the
data was made, and whether an answer is confounded are not. Producing a
plausible analysis is now nearly free. So recognising a wrong one has become
the rarer and more valuable skill.
