---
id: mle-registry
number: 47
part: V
tier: focused
status: reviewed
requires: [mle-reproducibility, mle-pipelines, ml-metrics]
provides: [model-registry, promotion-gate, model-card, shadow-deployment,
           canary-release, ml-test-score, deployment-handoff, rollback]
citations: [breck2017, sculley2015]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Say what a registry entry must contain, so that someone who did not train
   the model can deploy it safely. (A *model registry* is the shared catalogue
   where trained models are stored, described and moved towards production.)
2. Build a promotion gate as a program that runs checks, not as a review
   meeting.
3. Explain the ML Test Score. Say why its total is a minimum, not a sum.
4. Tell shadow deployment, canary release and A/B testing apart. Say what each
   one can and cannot prove.
5. Design a rollback that works. Include the cases where rollback cannot work.
6. Write a model card that people actually use, not one written just to tick a
   box.
7. Explain why the artefact you ship is the model *plus its pipeline*.

## 2. Why This Matters

This chapter is about a boundary, not a technique. Boundaries are where
systems break.

**The person who deploys the model is usually not the person who trained
it.** Often it is not even the same person six months later, because people
forget. So everything the deployer needs must be inside the artefact. The
alternative is a conversation that will never happen. A registry is the tool
for writing down tacit knowledge — the things people "just know" — before it
disappears.

In plain words: a registry is the note you leave for whoever takes over your
job, written before you forget what to put in it.

**"Approved" has to mean something you can check.** A review meeting that ends
with "approved" is not a gate. It is an opinion with a date on it.
{{cite:breck2017}} turned production readiness into a scored rubric (a marking
scheme). They did this so the question has an answer that lasts beyond the
meeting. The most useful thing about that rubric is that it is diagnostic: a
low score tells you *which* area has been neglected.

**Rollback is the only safety property you really get.** *Rollback* means
switching back to the previous model. Everything that happens before
deployment lowers the chance of a bad deployment. Rollback limits how long a
bad deployment lasts. A system that cannot roll back within minutes has no
upper limit on what being wrong can cost. And models fail in ways that tests
do not catch.

## 3. Prerequisites

You need {{ch:mle-reproducibility}} for the lineage (the record of how a model
was made) that a registry entry carries. An entry without it is a binary file
with no provenance — nobody can say where it came from. You need
{{ch:mle-pipelines}} for why the pipeline is part of the artefact. You need
{{ch:ml-metrics}} for the thresholds a gate enforces, and for slice-based
evaluation, which means scoring the model separately on each group of data.

## 4. Intuitive Explanation

### 4.1 The handoff problem

```text
   TRAINING SIDE                       SERVING SIDE
   ─────────────────                   ──────────────────
   knows: what it was trained on       knows: latency budget
          which slices are weak               traffic mix
          what the threshold means            rollback procedure
          what it must NOT be used for
                    │
                    ▼
            ┌───────────────┐
            │   REGISTRY    │   everything the serving side needs
            │  entry v7     │   must be written down here
            └───────────────┘
```

The problem is not that people are careless. The training side knows a dozen
things that feel obvious at the time. The threshold was chosen for a
particular cost ratio. The model is weak on new customers. It expects the
feature pipeline at version 12. None of these is obvious to anyone else. None
of them is obvious to the same person a year later, either.

### 4.2 The artefact is not the weights

A serialised model — the model saved to a file — cannot be deployed on its
own. The thing you can actually deploy is:

- the model weights;
- the **exact feature pipeline** that produced its inputs
  ({{ch:mle-pipelines}});
- the input schema, with types and ranges (what each input column is, and
  which values are allowed);
- the output contract — what the output number means, and its calibration
  (whether a "0.7" really means a 70% chance);
- the decision threshold, and the reasoning behind it;
- the lineage ({{ch:mle-reproducibility}});
- the evaluation, broken down by slice;
- the known limitations.

If you ship the weights alone, you have shipped a function with undocumented
inputs. Nobody knows what it is supposed to be fed. The most common production
incident of this kind is a model served with a pipeline one version out of
step. Everything runs. But the inputs mean something slightly different from
what the model was trained on.

In plain words: it is like a recipe written for grams, used by someone who
measures in ounces. Every step works, and the cake is still wrong.

### 4.3 A gate is code

Compare two ways of deciding whether a model may ship:

```text
   A MEETING                          A GATE
   ───────────────────                ─────────────────────────────
   "looks good to me"                 assert auc >= 0.78
   "did we check the new segment?"    assert min(slice_aucs) >= 0.70
   "how fast is it?"                  assert p99_latency_ms <= 50
   "is it better than the old one?"   assert auc >= incumbent_auc - 0.005
                                      assert schema == expected_schema
                                      assert lineage_complete()

   outcome: an opinion                outcome: a record with reasons
```

The gate is not better because it is stricter. It is better because it is
**the same every time**. It runs when nobody is watching. And when it fails,
it says why. A meeting produces a decision. A gate produces evidence.

The thresholds still need human judgement. Someone must decide that 0.78 is
the lowest acceptable score. But that judgement is made once, in the open, and
then applied the same way every time.

### 4.4 Three ways to try a model on real traffic

People mix these three up all the time, and they answer different questions.

**Shadow.** The candidate model scores real traffic, but its output is thrown
away. Nobody acts on it. It answers: does it run, how fast, and how do its
predictions compare with the current model's? It cannot answer: is it better?
Nothing acts on its output, so you never see the results.

**Canary.** The candidate serves a small share of traffic for real. (The name
comes from miners who took a canary underground as an early warning.) It
answers: does it break anything in production? It usually cannot answer: is it
better? The share of traffic is too small to measure a difference in the
metric.

**A/B test.** Users are randomly assigned to the old or new model, with enough
traffic and time to measure an outcome. It answers: is it better? It costs you
two things. Some real users get the worse version. And it takes time — often
weeks, because the outcome that matters shows up late.

You cannot do these in just any order. Shadow catches crashes and slowness
cheaply. Canary catches integration failures, where the model does not fit
with the systems around it. Only the A/B test measures value. If you skip
straight to the A/B test, you find your integration bug with real traffic
running through it.

## 5. Formal Explanation

### 5.1 The registry entry

$$
\mathcal{E} = \langle
  \text{artefact},\; \text{pipeline},\; \text{schema},\; \mathcal{R},\;
  \text{eval},\; \text{contract},\; \text{stage},\; \text{audit}
\rangle
$$ (eq:registry-entry)

Here $\mathcal{R}$ is the run record of {{eq:run-tuple}}. Two fields need more
explanation, because they are the ones that are usually thin.

**The evaluation must be broken down.** A single overall number hides exactly
the failure that will hurt you. The model is fine overall, and poor on the
group of customers who make the complaints. The entry should carry metrics for
each slice that anyone will later ask about. Deciding that list in advance is
part of the work.

**The contract says what the output means.** Is it a calibrated probability,
or just a score? What threshold do you use, and which cost ratio was it
derived from ({{ch:ml-logistic}})? How many requests per second should the
model expect? And what should the calling program do if the model times out?

### 5.2 Stages and transitions

A registry's states form a small *state machine* — a fixed set of states with
allowed moves between them. The value lies in recording each move, not in the
names of the states.

```text
   registered ──gate──▶ staging ──gate+manual──▶ production ──▶ archived
        │                  │                          │
        └──────────────────┴───── rejected ◀──────────┘
```

Every transition records three things: who or what triggered it, which gate
results justified it, and when. That log is what lets you answer "why is this
model live?" It is also the thing an auditor actually wants to see.

### 5.3 The ML Test Score

{{cite:breck2017}} defines twenty-eight tests in four categories: features and
data, model development, ML infrastructure, and monitoring. Each test scores 0
(not done), 0.5 (written down but done by hand) or 1 (automated and run
repeatedly).

The scoring rule is the interesting part:

$$
\text{score} = \min_{c \in \text{categories}} \sum_{t \in c} s_t
$$ (eq:ml-test-score)

In words: add up the test scores inside each category, then take the
**smallest** of those category totals.

**The minimum across categories, not the sum.** That choice captures the
paper's central claim. A system with perfect model development and no
monitoring is not a well-tested system. It is an untested system with a good
model inside it. Being excellent in one area cannot make up for a missing
area, because the ways each area fails are independent of each other.

In plain words: a chain is only as strong as its weakest link. Polishing the
strong links does not help.

What teams actually see is this. They score highest on model development —
the part that looks like research. They score lowest on monitoring. That is
why the minimum bites there.

### 5.4 The promotion gate

A gate is a predicate — a test that comes out true or false — over the
candidate model, the incumbent (the model currently live) and the entry:

$$
\text{promote} \iff
  \bigwedge_{i} g_i(\text{candidate},\; \text{incumbent},\; \mathcal{E})
$$ (eq:promotion-gate)

The upside-down V symbol means "and": you promote only if every check passes.
These are the checks worth having, and what each one catches:

{#tbl:gate-checks caption="Promotion-gate checks. The first three are about the model being good; the rest are about it being deployable, which is where gates usually find problems."}

| Check | Catches |
|---|---|
| Aggregate metric floor | an outright regression |
| Per-slice metric floors | a model that improved on average and broke a segment |
| Non-inferiority to incumbent | a change that is not an improvement |
| Calibration | a model whose probabilities stopped meaning anything |
| Prediction-distribution shift vs incumbent | a change too large to be a refinement |
| Latency at p99 | a model that cannot be served |
| Schema conformance | a pipeline/model version mismatch |
| Lineage completeness | an artefact that cannot be rebuilt |

> IMPORTANT: **Non-inferiority, not superiority.** Non-inferiority means "not
> worse"; superiority means "better". Requiring a candidate to beat the
> incumbent sounds right, but it blocks sensible changes — a simplification, a
> removed dependency, a retrain on fresher data that gets the same score. The
> useful gate is "not meaningfully worse, on any slice". The margin for
> "meaningfully" comes from the metric's own standard error (its natural
> wobble), not from taste. This is {{ch:mle-reproducibility}}'s run-to-run
> variance finally being put to use.

### 5.5 Rollback

This is the property to design for, because it limits the damage.

**Keep the previous artefact warm** — loaded and ready to serve. Then rollback
is a routing change that takes seconds, not a rebuild that takes minutes.

**Roll back the pipeline together with the model.** They are one unit. If you
revert only the model, you recreate the version mismatch from
{{sec:4-intuitive-explanation}}.

**Know what cannot be rolled back.** People usually miss this part. Suppose
the model's outputs were written somewhere — decisions made, emails sent,
prices set, or a recommendation feedback loop trained on them
({{ch:ds-recsys}}). Then reverting the model does not revert those effects.
For such systems the gate must be stricter, because rollback is not a safety
net.

In plain words: you can take back a bad email template, but not the emails it
already sent.

## 6. Mathematical Foundation

### 6.1 Why the minimum, not the sum

Model a system as one that fails if any one of $k$ independent areas fails.
Area $i$ has failure probability $p_i$, which goes down as its test coverage
$s_i$ goes up:

$$
\Prob(\text{system fails}) = 1 - \prod_{i=1}^{k}(1 - p_i(s_i))
$$ (eq:system-failure)

In words: the chance that the system survives is the chance that every area
survives, multiplied together. Now take logs:
$\log \Prob(\text{no failure}) = \sum_i \log(1 - p_i)$. When each
$p_i$ is small, this is approximately $-\sum_i p_i$. So the system's
reliability is dominated by the **largest** $p_i$ — the least-tested area.

If you raise $s$ in an area that is already well tested, you shrink a
$p_i$ that was already small. The total barely moves. A score based on the sum
would reward that effort. The minimum does not. So {{eq:ml-test-score}} is the
scoring rule that matches how systems actually fail. That is a better reason
for it than "it makes people do monitoring".

In plain words: if one of your four tyres is nearly flat, buying a better
engine will not stop the breakdown.

### 6.2 What a canary can and cannot detect

Suppose a canary serves a fraction $f$ of $N$ daily requests. Then it sees
$fN$ outcomes. You want to detect a drop of size $\delta$ in a metric whose
standard deviation per observation is $\sigma$. You want 80% power (an 80%
chance of spotting a real drop) and 5% significance (a 5% chance of a false
alarm). Then {{ch:math-inference}} says you need approximately

$$
fN \ge \frac{2(z_{0.975} + z_{0.80})^{2}\sigma^{2}}{\delta^{2}}
 \approx \frac{15.7\,\sigma^{2}}{\delta^{2}}
$$ (eq:canary-power)

Now plug in real numbers. Take $f = 0.01$ (1% of traffic) and
$N = 10^{6}$ requests per day (a million). Use a conversion metric with
$\sigma \approx 0.3$, and a drop of one percentage point
($\delta = 0.01$). You need about 14,000 observations, but only 10,000 are
available. So a full day of canary is borderline for a one-point effect, and
hopeless for a smaller one.

In plain words: the canary does not see enough customers in a day to notice a
small change in how many of them buy.

Two conclusions follow, and they are the practical point:

**A canary detects breakage, not degradation.** Errors, timeouts and crashes
have huge effect sizes and show up within minutes. A one-percent drop in a
metric does not. The mistake is pretending the canary is checking for it.

**During a canary, monitor a metric with a large effect size** — error rate,
latency (response time), or the spread of predictions. Do not rely on the
business outcome. It arrives late, and at that small share of traffic you do
not have the power (enough data) to see it.

### 6.3 Setting the non-inferiority margin

The margin should come from the metric's own noise, not from a nice round
number. Let the run-to-run standard deviation be $\sigma_{\text{run}}$
({{ch:mle-reproducibility}}). Let the evaluation standard error — the
uncertainty from testing on a finite test set — be $\sigma_{\text{eval}}$. The
total noise is

$$
\sigma_{\text{total}} = \sqrt{\sigma_{\text{run}}^{2}
                            + \sigma_{\text{eval}}^{2}}
$$ (eq:margin-noise)

A margin of $2\sigma_{\text{total}}$ blocks changes that are clearly worse, and
lets through changes that are not.

If you set the margin below $\sigma_{\text{total}}$, the gate fails at random.
That is worse than no gate. Teams learn to re-run it until it passes, and then
the gate no longer tells anyone anything. **A flaky gate does active harm**,
because it trains people to ignore gates.

In plain words: a smoke alarm that goes off every time you make toast soon has
its battery taken out.

## 7. Implementation

The first listing builds a registry entry and a promotion gate, then runs four
candidate models through it.

```python {tier=A name=registry-and-gate}
"""A registry with stages, and a promotion gate that is executable policy.
"""
import json
import time

import numpy as np

rng = np.random.default_rng(0)


# --- the entry (eq. 47.1) ---------------------------------------------------
class RegistryEntry:
    def __init__(self, name, version):
        self.e = {
            "name": name, "version": version, "stage": "registered",
            "artefact": None, "pipeline_version": None, "schema": None,
            "lineage": {}, "eval": {}, "contract": {}, "audit": [],
        }

    def set(self, **kw):
        self.e.update(kw)
        return self

    def log(self, action, actor, detail):
        self.e["audit"].append({"action": action, "actor": actor,
                                "detail": detail, "seq": len(self.e["audit"])})
        return self


# --- the gate (eq. 47.4) ----------------------------------------------------
def gate(candidate, incumbent, *, margin, floors, latency_budget_ms,
         max_dist_shift=0.15):
    """Each check returns (name, passed, reason). The gate returns all of
    them, not just the first failure — a gate that stops at the first
    problem makes people fix issues one deploy at a time."""
    results = []
    ce, ie = candidate.e, (incumbent.e if incumbent else None)

    # 1. aggregate floor
    auc = ce["eval"].get("auc")
    results.append(("aggregate_auc_floor", auc is not None
                    and auc >= floors["auc"],
                    f"auc={auc} floor={floors['auc']}"))

    # 2. per-slice floors — the check that catches 'improved on average'
    slices = ce["eval"].get("slices", {})
    worst = min(slices.items(), key=lambda kv: kv[1]) if slices else None
    results.append(("slice_auc_floor",
                    bool(slices) and worst[1] >= floors["slice_auc"],
                    f"worst slice {worst[0]}={worst[1]:.4f} "
                    f"floor={floors['slice_auc']}" if worst else "no slices"))

    # 3. non-inferiority, NOT superiority (section 5.4)
    if ie:
        delta = auc - ie["eval"]["auc"]
        results.append(("non_inferior_to_incumbent", delta >= -margin,
                        f"delta={delta:+.4f} margin=-{margin:.4f}"))
    else:
        results.append(("non_inferior_to_incumbent", True, "no incumbent"))

    # 4. calibration
    ece = ce["eval"].get("ece")
    results.append(("calibration", ece is not None and ece <= floors["ece"],
                    f"ece={ece} max={floors['ece']}"))

    # 5. prediction-distribution shift vs incumbent
    if ie and "pred_mean" in ce["eval"] and "pred_mean" in ie["eval"]:
        shift = abs(ce["eval"]["pred_mean"] - ie["eval"]["pred_mean"])
        rel = shift / max(ie["eval"]["pred_mean"], 1e-9)
        results.append(("prediction_distribution", rel <= max_dist_shift,
                        f"mean prediction moved {rel:.1%} "
                        f"(max {max_dist_shift:.0%})"))
    else:
        results.append(("prediction_distribution", True, "not comparable"))

    # 6. latency
    p99 = ce["eval"].get("p99_latency_ms")
    results.append(("latency_p99", p99 is not None and p99 <= latency_budget_ms,
                    f"p99={p99}ms budget={latency_budget_ms}ms"))

    # 7. schema conformance — catches a pipeline/model version mismatch
    ok_schema = (ce["schema"] is not None
                 and (ie is None or ce["schema"] == ie["schema"]
                      or ce.get("schema_change_approved")))
    results.append(("schema_conformance", ok_schema,
                    "schema matches incumbent or change is approved"))

    # 8. lineage completeness
    need = {"commit", "data_hash", "environment", "seeds", "pipeline_version"}
    have = set(ce["lineage"]) | ({"pipeline_version"}
                                 if ce["pipeline_version"] else set())
    missing = need - have
    results.append(("lineage_complete", not missing,
                    f"missing: {sorted(missing)}" if missing else "complete"))

    return results


def report(results, label):
    passed = all(r[1] for r in results)
    print(f"\n{label}: {'PROMOTE' if passed else 'BLOCKED'}")
    for name, ok, reason in results:
        print(f"    {'PASS' if ok else 'FAIL'}  {name:<28} {reason}")
    return passed


# --- an incumbent and four candidates, each with one realistic problem ------
FLOORS = {"auc": 0.78, "slice_auc": 0.70, "ece": 0.05}
BUDGET_MS = 50.0

incumbent = (RegistryEntry("churn", 6).set(
    stage="production", pipeline_version=12, schema=["a", "b", "c", "d"],
    lineage={"commit": "aa11", "data_hash": "d1", "environment": "e1",
             "seeds": {"split": 7}},
    eval={"auc": 0.8120, "ece": 0.021, "pred_mean": 0.140,
          "p99_latency_ms": 31.0,
          "slices": {"new_customer": 0.744, "tenured": 0.828,
                     "high_value": 0.791}}))

candidates = {
    "v7  clean improvement": RegistryEntry("churn", 7).set(
        pipeline_version=12, schema=["a", "b", "c", "d"],
        lineage={"commit": "bb22", "data_hash": "d2", "environment": "e1",
                 "seeds": {"split": 7}},
        eval={"auc": 0.8240, "ece": 0.024, "pred_mean": 0.146,
              "p99_latency_ms": 33.0,
              "slices": {"new_customer": 0.762, "tenured": 0.839,
                         "high_value": 0.804}}),

    "v8  better overall, broke a slice": RegistryEntry("churn", 8).set(
        pipeline_version=12, schema=["a", "b", "c", "d"],
        lineage={"commit": "cc33", "data_hash": "d3", "environment": "e1",
                 "seeds": {"split": 7}},
        eval={"auc": 0.8310, "ece": 0.027, "pred_mean": 0.151,
              "p99_latency_ms": 35.0,
              "slices": {"new_customer": 0.661, "tenured": 0.858,
                         "high_value": 0.842}}),

    "v9  accurate but uncalibrated and slow": RegistryEntry("churn", 9).set(
        pipeline_version=12, schema=["a", "b", "c", "d"],
        lineage={"commit": "dd44", "data_hash": "d4", "environment": "e1",
                 "seeds": {"split": 7}},
        eval={"auc": 0.8390, "ece": 0.118, "pred_mean": 0.262,
              "p99_latency_ms": 96.0,
              "slices": {"new_customer": 0.771, "tenured": 0.851,
                         "high_value": 0.826}}),

    "v10 retrain on fresh data, same score": RegistryEntry("churn", 10).set(
        pipeline_version=13, schema=["a", "b", "c", "d", "e"],
        lineage={"commit": "ee55", "data_hash": "d5", "environment": "e1"},
        eval={"auc": 0.8102, "ece": 0.020, "pred_mean": 0.139,
              "p99_latency_ms": 30.0,
              "slices": {"new_customer": 0.741, "tenured": 0.826,
                         "high_value": 0.788}}),
}

# the margin comes from the metric's own noise (eq. 47.6), not from taste
SIGMA_RUN, SIGMA_EVAL = 0.0021, 0.0043
MARGIN = 2 * float(np.sqrt(SIGMA_RUN ** 2 + SIGMA_EVAL ** 2))

print("=" * 72)
print("the promotion gate, against four realistic candidates")
print("=" * 72)
print(f"non-inferiority margin = 2 * sqrt(sigma_run^2 + sigma_eval^2)")
print(f"                       = 2 * sqrt({SIGMA_RUN}^2 + {SIGMA_EVAL}^2) "
      f"= {MARGIN:.4f}")
print("  -> derived from measured noise (eq. 47.6), not chosen as a round")
print("     number. A margin below the noise makes the gate flaky, which is")
print("     worse than having no gate at all.")

for label, cand in candidates.items():
    res = gate(cand, incumbent, margin=MARGIN, floors=FLOORS,
               latency_budget_ms=BUDGET_MS)
    report(res, label)

print("\n" + "=" * 72)
print("what each candidate teaches")
print("=" * 72)
lessons = [
    ("v7", "passes everything. This is the boring case, and most releases "
           "should look like it."),
    ("v8", "AUC improved by 1.9 points and the new-customer slice fell 8.3. "
           "An aggregate-only gate would have shipped it."),
    ("v9", "the most accurate candidate of the four, and unshippable: its "
           "probabilities are meaningless and it misses the latency budget."),
    ("v10", "no better than the incumbent, and that is FINE — it is a "
            "retrain on fresher data. It is blocked for a different reason: "
            "the pipeline and schema changed without approval, and its "
            "lineage is incomplete."),
]
for v, why in lessons:
    print(f"  {v:<5} {why}")

print("\nNote which checks did the work. The metric floors caught nothing")
print("that a human would not have caught; the SLICE floor, the calibration")
print("check, the latency budget and the schema check caught things a review")
print("meeting reliably misses, because they require looking at numbers")
print("nobody thinks to ask for.")
```

The second listing scores teams against the ML Test Score. It shows why the
minimum, not the sum, finds the team that will fail.

```python {tier=A name=ml-test-score}
"""The ML Test Score (eq. 47.3), and why the aggregate is a minimum.
"""
import numpy as np

# --- the rubric, abbreviated to the checks that carry the most weight -------
RUBRIC = {
    "data": [
        "feature expectations are captured in a schema",
        "all features are beneficial (tested, not assumed)",
        "no feature costs more than it is worth",
        "features comply with policy and privacy requirements",
        "the data pipeline has appropriate privacy controls",
        "new features can be added quickly",
        "all input feature code is tested",
    ],
    "model": [
        "model specs are reviewed and version-controlled",
        "offline and online metrics correlate",
        "all hyperparameters have been tuned",
        "the impact of model staleness is known",
        "a simpler model is not better",
        "model quality is sufficient on all important data slices",
        "the model has been tested for inclusion (fairness)",
    ],
    "infrastructure": [
        "training is reproducible",
        "model specs are unit tested",
        "the full ML pipeline is integration tested",
        "model quality is validated before serving",
        "the model allows debugging by observing a single example",
        "models are canaried before serving",
        "serving models can be rolled back",
    ],
    "monitoring": [
        "dependency changes result in notification",
        "data invariants hold in training and serving",
        "training and serving features compute the same values",
        "models are not too stale",
        "the model is numerically stable",
        "compute performance has not regressed",
        "prediction quality has not regressed",
    ],
}


def score(answers):
    """0 = not done, 0.5 = documented but manual, 1 = automated (eq. 47.3)."""
    per_cat = {c: sum(answers[c]) for c in RUBRIC}
    return per_cat, min(per_cat.values())


def band(total):
    if total < 1:
        return "more of a research project than a product"
    if total < 3:
        return "not enough testing"
    if total < 5:
        return "reasonable, but investment warranted"
    if total < 7:
        return "strong levels of automated testing"
    return "exceptional"


# --- three teams, all of whom believe they test well ------------------------
teams = {
    "the research-strong team": {
        "data": [1, 0.5, 0, 0.5, 0.5, 1, 0.5],
        "model": [1, 0.5, 1, 0.5, 1, 1, 0.5],
        "infrastructure": [1, 0.5, 0.5, 0.5, 0.5, 0, 0.5],
        "monitoring": [0, 0.5, 0, 0, 0, 0.5, 0],
    },
    "the platform-strong team": {
        "data": [1, 0, 0, 1, 1, 1, 1],
        "model": [0.5, 0, 0.5, 0, 0, 0, 0],
        "infrastructure": [1, 1, 1, 1, 0.5, 1, 1],
        "monitoring": [1, 1, 0.5, 1, 0.5, 1, 0.5],
    },
    "the balanced team": {
        "data": [1, 0.5, 0.5, 1, 1, 0.5, 1],
        "model": [1, 0.5, 1, 0.5, 0.5, 1, 0.5],
        "infrastructure": [1, 0.5, 1, 1, 0.5, 1, 1],
        "monitoring": [0.5, 1, 1, 0.5, 0.5, 1, 0.5],
    },
}

print("=" * 72)
print("the ML Test Score: minimum across categories, not sum (eq. 47.3)")
print("=" * 72)
print(f"{'team':<28} " + " ".join(f"{c[:6]:>7}" for c in RUBRIC) +
      f" {'SUM':>6} {'SCORE':>7}")
for name, ans in teams.items():
    per_cat, total = score(ans)
    print(f"{name:<28} " + " ".join(f"{per_cat[c]:>7.1f}" for c in RUBRIC) +
          f" {sum(per_cat.values()):>6.1f} {total:>7.1f}")

print(f"\n{'team':<28} {'verdict':<44}")
for name, ans in teams.items():
    _, total = score(ans)
    print(f"{name:<28} {band(total):<44}")

print("\nThe first two teams differ by four points of SUM — 14 against 18,")
print("a 29% gap that a sum-based rubric would treat as meaningful — and")
print("score IDENTICALLY at 1.0. The score is right and the sum is not:")
print("both have one nearly-empty category, and it makes no difference to")
print("their reliability which category it is.")
print("\nThe research-strong team has excellent model development and")
print("almost no monitoring, so it will fail silently. The platform-strong")
print("team has excellent infrastructure and almost no model validation, so")
print("it will deploy a bad model quickly and reliably. Neither is a")
print("well-tested system, and only the minimum says so.")
print("\nSection 6.1 is why the minimum is the right rule rather than a")
print("rhetorical one: if a system fails when ANY area fails, total")
print("reliability is dominated by the weakest area, and improving an")
print("already-strong one barely moves it.")

# --- and the arithmetic behind that (section 6.1) ---------------------------
print("\n" + "=" * 72)
print("why the minimum, quantified (eq. 47.5)")
print("=" * 72)
print("Model each category's failure probability as falling with its score:")
print("  p_i = 0.30 * exp(-0.45 * s_i)\n")


def p_fail(s):
    return 0.30 * np.exp(-0.45 * s)


print(f"{'team':<28} " + " ".join(f"{'p(' + c[:4] + ')':>9}" for c in RUBRIC)
      + f" {'p(system)':>11}")
for name, ans in teams.items():
    per_cat, _ = score(ans)
    ps = [p_fail(per_cat[c]) for c in RUBRIC]
    p_sys = 1 - np.prod([1 - p for p in ps])
    print(f"{name:<28} " + " ".join(f"{p:>9.3f}" for p in ps) +
          f" {p_sys:>11.3f}")

print("\nNow the counterfactual that makes the point. Take the")
print("research-strong team and give it one more point of testing, spent in")
print("two different places:\n")
base = teams["the research-strong team"]
per_cat, _ = score(base)
p_sys_base = 1 - np.prod([1 - p_fail(per_cat[c]) for c in RUBRIC])
print(f"{'where the point is spent':<34} {'p(system fails)':>17} "
      f"{'improvement':>13}")
print(f"{'nowhere (baseline)':<34} {p_sys_base:>17.4f} {'-':>13}")
for target in ("model", "monitoring"):
    pc = dict(per_cat)
    pc[target] += 1.0
    p_sys = 1 - np.prod([1 - p_fail(pc[c]) for c in RUBRIC])
    print(f"{'into ' + target + ' (already ' + f'{per_cat[target]:.1f}' + ')':<34} "
          f"{p_sys:>17.4f} {p_sys_base - p_sys:>13.4f}")

print("\nThe same unit of effort buys several times more reliability when")
print("spent on the weakest category. A sum-based score is indifferent")
print("between the two; the minimum directs the effort where eq. 47.5 says")
print("it pays. That is the whole argument, and it is why the rubric's most")
print("useful output is not the number but WHICH category produced it.")
```

## 8. Practical Example

This listing walks through shadow, canary and rollback. It measures what each
can detect and what a rollback actually saves.

```python {tier=A name=shadow-canary-rollback}
"""Shadow, canary and rollback — what each one can actually detect.
"""
import numpy as np

rng = np.random.default_rng(11)

N_DAILY = 1_000_000


# --- section 6.2: what a canary is powered to detect ------------------------
def required_n(delta, sigma, power_z=0.84, alpha_z=1.96):
    """Eq. 47.5: observations needed per arm to detect `delta`."""
    return 2 * (alpha_z + power_z) ** 2 * sigma ** 2 / delta ** 2


print("=" * 72)
print("what a canary can detect, and what it cannot (eq. 47.5)")
print("=" * 72)
print(f"traffic {N_DAILY:,}/day; the canary serves a fraction f of it\n")
print(f"{'signal':<26} {'delta':>8} {'sigma':>7} {'n needed':>12} "
      f"{'f=1%: hours':>13} {'f=5%: hours':>13}")
signals = [
    ("error rate 0.1% -> 2%", 0.019, 0.14),
    ("p99 latency +30ms", 30.0, 45.0),
    ("mean prediction +0.05", 0.05, 0.30),
    ("conversion -1 point", 0.010, 0.30),
    ("conversion -0.2 points", 0.002, 0.30),
]
for name, delta, sigma in signals:
    n = required_n(delta, sigma)
    h1 = n / (0.01 * N_DAILY / 24)
    h5 = n / (0.05 * N_DAILY / 24)
    print(f"{name:<26} {delta:>8.3f} {sigma:>7.2f} {n:>12,.0f} "
          f"{h1:>13.1f} {h5:>13.1f}")

print("\nThe split is stark and it is the practical content of this section.")
print("Breakage — errors, latency, a prediction distribution that moved —")
print("has a large effect size relative to its noise and is detectable in")
print("MINUTES at 1% of traffic. A one-point conversion regression needs a")
print("day and a half at 1%; a fifth of a point needs five weeks.")
print("\nSo a canary detects BREAKAGE, not DEGRADATION. Watching a business")
print("metric on a 1% canary and concluding 'no regression' after an hour is")
print("not evidence of anything — the experiment had no power to see one.")

# --- shadow: what running without acting can tell you -----------------------
print("\n" + "=" * 72)
print("shadow deployment: comparing distributions without acting")
print("=" * 72)


def score_batch(model_kind, n, rs):
    """Simulate a scoring pass; returns (predictions, latencies_ms)."""
    if model_kind == "incumbent":
        p = rs.beta(2.0, 12.0, n)
        lat = rs.gamma(4.0, 3.0, n)
    elif model_kind == "candidate_ok":
        p = rs.beta(2.1, 12.0, n)
        lat = rs.gamma(4.2, 3.1, n)
    elif model_kind == "candidate_shifted":
        p = rs.beta(3.4, 9.0, n)            # scores much higher on average
        lat = rs.gamma(4.1, 3.0, n)
    else:                                    # a pipeline-version mismatch
        p = rs.beta(2.0, 12.0, n)
        bad = rs.random(n) < 0.08            # 8% get a default feature value
        p[bad] = 0.5                         # ...so they all score identically
        lat = rs.gamma(4.0, 3.0, n)
    return p, lat


def point_mass(p, tol=1e-9):
    """Largest fraction of predictions taking a single identical value.

    A distribution summary like PSI can miss this entirely — a spike inside
    an existing bin barely moves the bin's mass — and it is the signature of
    a pipeline mismatch, where some rows fall back to a default feature and
    therefore all score the same. Worth checking on its own.
    """
    vals, counts = np.unique(np.round(p / tol) * tol, return_counts=True)
    return float(counts.max() / len(p)), float(vals[counts.argmax()])


def psi(ref, cur, bins=10):
    """Population stability index between two prediction distributions."""
    edges = np.quantile(ref, np.linspace(0, 1, bins + 1))
    edges[0], edges[-1] = -np.inf, np.inf
    r = np.histogram(ref, edges)[0] / len(ref)
    c = np.histogram(cur, edges)[0] / len(cur)
    r, c = np.clip(r, 1e-6, None), np.clip(c, 1e-6, None)
    return float(np.sum((c - r) * np.log(c / r)))


rs = np.random.default_rng(5)
n_shadow = 20_000
p_inc, lat_inc = score_batch("incumbent", n_shadow, rs)

print(f"shadow run over {n_shadow:,} real requests, outputs discarded\n")
pm_inc, _ = point_mass(p_inc)
print(f"{'candidate':<26} {'mean pred':>10} {'PSI':>8} {'point mass':>11} "
      f"{'p99 ms':>8} {'verdict':<26}")
print(f"{'incumbent (reference)':<26} {p_inc.mean():>10.4f} {0.0:>8.4f} "
      f"{pm_inc:>11.4f} {np.percentile(lat_inc, 99):>8.1f} {'-':<26}")
for kind, label in (("candidate_ok", "v7  refinement"),
                    ("candidate_shifted", "v8  large shift"),
                    ("candidate_broken", "v9  pipeline mismatch")):
    p_c, lat_c = score_batch(kind, n_shadow, rs)
    ps = psi(p_inc, p_c)
    pm, pm_val = point_mass(p_c)
    p99 = float(np.percentile(lat_c, 99))
    if pm > 10 * max(pm_inc, 1e-4):
        verdict = f"point mass at {pm_val:.2f}"
    elif ps >= 0.25:
        verdict = "distribution moved too far"
    elif ps >= 0.1:
        verdict = "investigate"
    else:
        verdict = "looks like a refinement"
    print(f"{label:<26} {p_c.mean():>10.4f} {ps:>8.4f} {pm:>11.4f} "
          f"{p99:>8.1f} {verdict:<26}")
print("\nNo user was affected by any of this, and two of the three candidates")
print("are already disqualified.")
print("\nNote that they were caught by DIFFERENT checks, and that the second")
print("one needed a check PSI does not provide. v8's whole distribution")
print("moved, which PSI reports loudly. v9's did not: 92% of its predictions")
print("are perfectly normal and 8% are pinned to exactly 0.50 because those")
print("rows fell back to a default feature. That spike sits inside an")
print("existing bin, so PSI barely registers it — 0.04, comfortably in")
print("'looks like a refinement' territory.")
print("\nA point-mass check finds it immediately, because 8% of predictions")
print("taking one identical value is not something a working model does. The")
print("general lesson: a distributional summary can be blind to a")
print("degenerate mode, and the pipeline-mismatch failure of section 4.2")
print("produces exactly that shape. Check for spikes as well as for shift.")
print("\nWhat shadow mode cannot tell you is whether the candidate is")
print("BETTER. Nothing acted on its predictions, so there are no outcomes to")
print("compare.")

# --- rollback: bounding the damage ------------------------------------------
print("\n" + "=" * 72)
print("rollback: the only property that bounds the cost")
print("=" * 72)


def incident_cost(detect_min, rollback_min, rate_per_min, cost_per_bad):
    return (detect_min + rollback_min) * rate_per_min * cost_per_bad


RATE = N_DAILY / (24 * 60)
COST_PER_BAD = 0.40
print(f"traffic {RATE:,.0f} requests/min; each bad decision costs "
      f"GBP {COST_PER_BAD:.2f}\n")
print(f"{'setup':<38} {'detect':>8} {'rollback':>9} {'incident cost':>15}")
setups = [
    ("previous artefact kept warm", 4, 1),
    ("rebuild and redeploy from CI", 4, 25),
    ("rebuild, plus pipeline revert", 4, 40),
    ("no automated detection", 240, 25),
]
for label, det, rb in setups:
    print(f"{label:<38} {det:>6} m {rb:>7} m "
          f"{incident_cost(det, rb, RATE, COST_PER_BAD):>13,.0f}")

print("\nEverything upstream of this chapter reduces the PROBABILITY of a bad")
print("deploy. Rollback bounds its DURATION, and duration is what the cost")
print("is proportional to. Keeping the previous artefact warm turns a")
print("half-hour incident into a five-minute one for the price of some idle")
print("memory.")
print("\nThe last row is the one to notice: with no automated detection, the")
print("rollback speed barely matters. Detection time dominates, which is")
print("why Chapter 48 exists and why the ML Test Score puts monitoring in")
print("its own category.")

# --- what cannot be rolled back ---------------------------------------------
print("\n" + "=" * 72)
print("what rollback does NOT undo (section 5.5)")
print("=" * 72)
cases = [
    ("a ranking shown to users", "reverted on the next request", "yes"),
    ("a fraud score used to decline", "the decline already happened", "no"),
    ("an email that was sent", "irreversible", "no"),
    ("a price that was quoted", "may be contractually binding", "no"),
    ("a recommendation logged as training data",
     "poisons the next model too", "no, and it compounds"),
]
print(f"{'effect of a prediction':<38} {'after rollback':<34} "
      f"{'undone?':<18}")
for what, after, undone in cases:
    print(f"{what:<38} {after:<34} {undone:<18}")

print("\nWhere the answer is 'no', rollback is not a safety net and the gate")
print("has to carry the weight instead. The last row is the worst: a model")
print("whose outputs become training data for its successor has a feedback")
print("loop (Chapter 30), so a bad deployment contaminates future models")
print("even after it has been reverted.")
```

## 9. Common Mistakes

**Shipping the weights without the pipeline.** They are one deployable unit. A
version mismatch runs without errors and means something different.

**Requiring superiority instead of non-inferiority.** It blocks sensible
retrains and simplifications.

**Setting a margin below the measured noise.** The gate becomes flaky, and a
flaky gate trains people to ignore gates.

**Gating only on the overall metric.** The measured `v8` candidate improved by
1.9 points overall and lost 8.3 points on one slice.

**Treating a canary as a metric test.** The power calculation shows that a
one-point drop in conversion needs most of a day at 1% of traffic.

**Holding a review meeting instead of using a gate.** A meeting produces an
opinion, not evidence, and it does not decide the same way twice.

**Not keeping the previous artefact warm.** In the measurement, when a problem
is spotted fast, most of the incident's cost comes from the time it takes to
roll back.

**Assuming rollback undoes the damage.** Declined applications, sent emails,
set prices and logged training data are not reverted.

**Improving the ML Test Score category you are already good at.** The
measured "what if" shows the same effort buying several times more
reliability when spent on the weakest category.

## 10. Connection to Previous Chapters

{{ch:mle-reproducibility}} supplied the lineage that {{eq:registry-entry}}
carries. It also supplied the run-to-run variance that {{eq:margin-noise}}
turns into a non-inferiority margin, so that measurement finally has a
practical use here. {{ch:mle-pipelines}} showed that the pipeline is part of
the artefact, and the schema check enforces this. {{ch:ml-metrics}} supplied
the slice-based evaluation and the calibration check that caught the measured
`v9`. {{ch:ml-logistic}} supplied the threshold derived from costs, which the
contract must state. {{ch:math-inference}} supplied the power calculation in
{{eq:canary-power}}.

Looking forward: {{ch:mle-drift}} covers monitoring. That is the category the
measured ML Test Score shows to be most teams' weakest. Monitoring also sets
the detection time, which is a large part of the measured incident cost.
{{ch:ds-recsys}}'s feedback loop is why some deployments cannot be rolled
back. {{part:24}} covers the serving platform. {{ch:rai-regulation}} comes back
to model cards and documentation as a legal and governance duty, not just an
engineering one.

## 11. Exercises

**Beginner**

1. Name six things a registry entry must contain besides the weights.
2. Why is the deployable unit the model plus its pipeline?
3. Explain shadow, canary and A/B testing in one sentence each, so the
   difference is clear.
4. Why non-inferiority rather than superiority?
5. What does a model card tell a reader that a metric does not?

**Intermediate**

6. Explain why {{eq:ml-test-score}} takes a minimum rather than a sum.
7. Use {{eq:canary-power}} to compute how many observations you need to detect
   a 0.5-point change in conversion with $\sigma = 0.3$.
8. Why does a margin below $\sigma_{\text{total}}$ make a gate harmful?
9. Give three cases where rollback does not undo the damage.
10. Which gate checks would have caught the measured `v9` candidate?
11. Why should a gate report every failure, not just the first one?

**Advanced**

12. Show from {{eq:system-failure}} that the weakest category dominates. Say
    where the independence assumption breaks down.
13. Derive {{eq:canary-power}} from the two-sample test of
    {{ch:math-inference}}.
14. Design a promotion gate for a model whose outputs become training data,
    knowing that rollback will not work.
15. Propose a better scoring rule than {{eq:ml-test-score}} for a system whose
    categories are *not* independent. Justify it.

**Implementation**

16. Add a fairness check across protected slices (groups such as age or sex)
    to the gate. Decide what should happen when it fails.
17. Implement automatic rollback, triggered by a monitored error rate. Add
    hysteresis — a gap between the "roll back" and "restore" levels — so it
    cannot flip back and forth.
18. Build a registry that refuses an entry whose lineage cannot be looked up.
    Use {{ch:mle-reproducibility}}'s verifier.
19. Score your own project against the twenty-eight tests. Find the binding
    category — the weakest one, which sets your score.

**Reasoning**

20. A candidate is 3 points better overall and 6 points worse on a slice that
    makes up 4% of traffic. What do you do, and what do you need to know?
21. Your gate has failed for no real reason three times this month. What is
    the problem, and what do you change?

## 12. Chapter Summary

A registry exists because the person who deploys a model is not the person
who trained it. The entry must carry the artefact, the exact pipeline, the
schema, the lineage, an evaluation broken down by slice, the output contract,
the stage, and an audit trail of transitions. The deployable unit is the model
*plus its pipeline*. If you ship the weights alone, you ship a function whose
inputs nobody has described.

A promotion gate is a policy written as a program. Its value is that it is the
same every time and produces evidence instead of an opinion. The measured
example shows which checks earn their place. The overall metric floors caught
nothing a human would have missed. The per-slice floor caught a candidate that
improved 1.9 points overall and lost 8.3 on new customers. The calibration and
latency checks ruled out the most accurate of the four candidates. And the
schema check caught a pipeline mismatch.

The margin for non-inferiority should come from measured noise —
$2\sqrt{\sigma_{\text{run}}^{2} + \sigma_{\text{eval}}^{2}}$ — not from a
round number. A margin below the noise makes the gate flaky. A flaky gate is
worse than none, because it teaches people to ignore gates.

The ML Test Score combines four categories by taking the **minimum**, and
{{eq:system-failure}} explains why. If a system fails when any area fails, its
reliability is set by the weakest area. The measured "what if" makes this
concrete. The same unit of testing effort buys several times more reliability
when spent on the weakest category than on the strongest. Among the measured
teams, the one strong on research has the second-highest sum but the lowest
score. The minimum correctly flags it as a system that will fail silently.

Shadow, canary and A/B tests answer different questions. The power
calculation is the key result. Breakage has a large effect size, so you can
spot it within minutes at 1% of traffic. A one-point drop in conversion needs
most of a day, and a fifth of a point needs weeks. **A canary detects
breakage, not degradation.** Watching a business metric on a small canary for
an hour is not evidence.

Rollback is the only property that limits what being wrong costs, because the
cost grows with how long the problem lasts. Keeping the previous artefact warm
turns a half-hour incident into a five-minute one. But where the model's
outputs have already had effects — a declined application, an email, a price,
or a logged row that becomes training data — rollback does not undo them.
There, the gate must carry the weight instead.

In plain words: check carefully before you ship, make it fast to undo, and
know which mistakes cannot be undone.
