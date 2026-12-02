---
id: llm-routing
number: 98
part: X
tier: full
status: draft
requires: [llm-next-token, llm-inference, llm-hallucination, llm-long-context,
           nlp-similarity, ml-metrics, fm-distillation]
provides: [model-routing, cascade, difficulty-estimation, deferral,
           cost-quality-frontier, router-training, escalation-policy,
           routing-overhead]
citations: [kadavath2022, guo2017calibration, sanh2019, touvron2023llama,
            hoffmann2022chinchilla, ji2023survey, liu2023lost, brown2020]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Tell a *cascade* apart from a *router*, and say when to use each. A router
   picks one model before any answer exists. A cascade tries a cheap model first
   and passes the request on if the answer looks weak.
2. Derive the *cost–quality frontier* (the best quality you can get for each
   level of cost) and place a system on it.
3. Compute the break-even accuracy at which sending a request on to a bigger
   model pays for itself.
4. Explain why a cascade's extra cost can be larger than what it saves, and find
   the point where that happens.
5. Build a *difficulty estimator* (something that guesses how hard a request
   is) and judge it with the right metric.
6. Explain why routing signals get worse over time, and what to watch.
7. Choose between routing, *distillation* (training the small model to be
   better), and doing neither.

## 2. Why This Matters

**This is the third time you meet the same design.** Giving the pattern a name
is the main thing this chapter adds. Look at three systems:
{{ch:nlp-similarity}}'s retrieve-then-rerank, {{ch:nlp-extraction}}'s
encoder-then-LLM cascade, and this chapter's small-then-large routing. They all
have the same shape: **a cheap stage that catches almost everything, in front of
an expensive stage that is precise, with the split point set by arithmetic.**
"High recall" means the first stage rarely misses anything that matters. Think
of a hospital: a nurse sees everyone first, and only some patients go on to the
specialist.

**The money usually settles the question.** {{ch:llm-inference}} showed that
inference cost grows with $N$, the number of parameters, and that you pay it on
every request, forever. Imagine a router that sends 70% of traffic to a model
ten times cheaper ("an order of magnitude" means about ten times). That changes
the cost of each unit you sell. And it does so without touching quality on the
30% of requests that really need the big model.

**And the naive version does not work.** Take a cascade that runs the small
model first and *escalates* (passes the request up to the large model) when
confidence is low. On escalated requests it pays for *both* models. So if it
escalates often, it costs more than just using the large model every time. There
is a break-even point, and you can compute it.

**The deciding input is a confidence signal**: a number that says how sure the
model is. {{ch:llm-next-token}} showed what that number is worth after
*alignment* (the training that makes a model helpful and safe). You can use it
as a *rank*, to say which answers are surer than others. You cannot use it as a
true *probability*. That limits how you can set a threshold. It is why this
chapter finds its settings by trying them out on data, rather than working them
out on paper.

## 3. Prerequisites

You need {{ch:llm-next-token}} for *calibration* (whether a model's confidence
matches how often it is right) and for the difference between a rank and a
probability. This chapter leans on it heavily. You need {{ch:llm-inference}} for
the cost model. {{ch:llm-hallucination}} covers *abstention* (the model
declining to answer), which is routing where the destination is "nobody".
{{ch:nlp-similarity}} shows the cascade pattern the first time it appeared.
{{ch:ml-metrics}} covers the frontier. {{ch:fm-distillation}} covers the
alternative: make the cheap model better instead of routing around it.

## 4. Intuitive Explanation

Most requests are easy. "What is 2+2", "summarise this paragraph", "is this
sentiment positive" — a small model answers all three correctly, for a fraction
of the cost. A minority are hard, and those need the expensive model.

**If you could tell them apart in advance, you would save most of your bill.**
That is routing. The whole difficulty is the "in advance" part.

**There are two designs, and they differ in when they decide.**

A **router** decides *before* any answer is written. It looks at the request,
predicts which model can handle it, and sends it there. Only one model runs. It
is cheap, but it makes its guess without seeing any answer.

A **cascade** decides *after*. It runs the small model, looks at its answer and
its confidence, and escalates if the answer is not good enough. The decision is
much better informed, because you have seen an attempt. But on escalation you
have paid for two models. It is like a restaurant where the trainee cook tries
every dish first, and the head chef redoes only the ones that look wrong.

> NOTE: People most often get the cascade's cost wrong. An escalated request
> costs small *plus* large, not just large. If escalation is rare, the extra cost
> is tiny. If it is common, the cascade is *more* expensive than always using the
> large model. `cascade-breakeven` computes exactly where that crossover sits,
> and it is closer than you would guess.

**What signal decides?** For a cascade, it is the small model's own confidence
({{ch:llm-next-token}}). After alignment that confidence still works as a rank.
So you can *find* a good threshold by testing, but you cannot *compute* it from
theory. For a router, the signal is a separate *classifier* (a small model that
sorts inputs into groups), trained on which model got which question right.

**And the router has an awkward catch.** To train it, you need questions
labelled with which model answers them correctly. To get those labels, you must
run both models on a sample. **The router's training data is exactly the
experiment you were trying to avoid.** The good news is that you only need it
once.

**Where abstention fits.** {{ch:llm-hallucination}}'s abstention is routing with
an empty destination. Instead of passing the request up to a bigger model, you
pass it to a human, or you decline. The machinery is the same, and only the
target differs. That is why the *risk–coverage curve* from that chapter comes
back here as a cost–quality frontier.

**The mental model:** with routing you pay roughly the cheap model's average
cost, and you get quality only as good as the worst routing decisions. Where it
breaks down: the routing decision is itself a model. It can be wrong. And its
mistakes cluster on exactly the hard cases you built it to catch.

## 5. Formal Explanation

### 5.1 The two architectures

**Router.** A decision function $\rho: x \to \{1,\dots,M\}$ chosen before
generation. In words: for each request x, it picks one of M models.

$$
\E[\text{cost}] = \sum_{m} \Prob[\rho(x)=m]\,c_m,
\qquad
\E[\text{quality}] = \sum_{m} \Prob[\rho(x)=m]\,q_m(x)
$$ (eq:router-cost)

Read this as: the expected cost is the cost of each model, weighted by how often
the router picks it. Expected quality works the same way.

**Cascade.** Run model 1. Escalate when a signal $\kappa$ falls below a
threshold $\tau$:

$$
\E[\text{cost}] = c_1 + \Prob[\kappa < \tau]\,c_2
$$ (eq:cascade-cost)

$\square$

**Note that $c_1$ is paid every time.** That single term is the whole difference
in how the two designs cost. It is why a cascade that escalates a lot is worse
than having no cascade at all.

### 5.2 Where a cascade stops paying

A cascade beats always-large when

$$
c_1 + e\,c_2 < c_2
\iff e < 1 - \frac{c_1}{c_2}
$$ (eq:cascade-breakeven)

for escalation rate $e$ (the share of requests passed up).

$\square$

**With $c_2/c_1 = 10$, escalation must stay below 90%.** That is, if the large
model costs ten times as much, the cascade still wins as long as fewer than nine
requests in ten get passed up. With $c_2/c_1 = 2$ — a small and a medium model —
it must stay below 50%, which is a real limit. **The cheaper the small model is
compared with the large one, the more escalation a cascade can handle.** So you
want a big cost ratio, which means a truly small first stage.

### 5.3 The quality side

Cascade quality is

$$
q = \Prob[\kappa \ge \tau]\,q_1^{+} + \Prob[\kappa < \tau]\,q_2
$$ (eq:cascade-quality)

where $q_1^{+}$ is the small model's accuracy *on the requests it kept*. If
$\kappa$ ranks well, that is higher than its overall accuracy, because the
cascade has passed its hardest requests up.

**The cascade can match the large model's quality** when $q_1^{+} \approx q_2$
on kept requests. That happens exactly when $\kappa$ separates the cases the
small model gets right from the ones it gets wrong. **That is a statement about
the signal, not about either model.**

### 5.4 Break-even for escalation on a single request

Escalating is worth it when the expected gain in quality is worth more than the
cost:

$$
\big(q_2 - q_1(x)\big)\,V > c_2
$$ (eq:escalation-value)

with $V$ the value of a correct answer. Rearranged:

$$
q_1(x) < q_2 - \frac{c_2}{V}
$$ (eq:escalation-threshold)

$\square$

In plain words: pass the request up only if the small model's chance of being
right is low enough that the large model's extra correctness is worth its price.

**The threshold depends on how much a correct answer is worth**, and that is a
product decision. A high-value application escalates a lot. A low-value one
barely escalates at all. And the same system, with the same models, has
different best thresholds for different features. A medical answer and a movie
recommendation should not share one threshold.

### 5.5 Routing overhead

A router is itself a computation. If it costs $c_r$:

$$
\E[\text{cost}] = c_r + \sum_m \Prob[\rho(x)=m]\,c_m
$$ (eq:router-overhead)

> IMPORTANT: A router built as an LLM call often costs as much as the small model
> it routes to. That wipes out the saving. **The router must be cheap.** Good
> options are an embedding model plus a linear classifier
> ({{ch:nlp-similarity}}), or a small fine-tuned encoder ({{ch:nlp-bert}}). This
> is where a great many routing projects fail.

## 6. Mathematical Foundation

### 6.1 The cost–quality frontier

If you slide $\tau$ from one extreme to the other, you trace a curve. At
$\tau = -\infty$: cost $c_1$, quality $q_1$. Nothing is escalated. At
$\tau = +\infty$: cost $c_1 + c_2$, quality $q_2$. Everything is escalated.

The points you can reach form the *convex hull* of these two points plus
everything the signal allows between them. (The convex hull is the shape you get
by stretching a rubber band around the points.) **A useless signal gives a
straight line** between the two ends. You might as well flip a weighted coin.
**A good signal bows the curve upward.** It gives you more quality for each unit
of cost at every point in between.

$$
\text{signal value} = \int_0^1 \big(q_{\text{cascade}}(e) - q_{\text{linear}}(e)\big)\,\dd e
$$ (eq:signal-value)

In plain words: the value of a signal is the area between the curve it produces
and the straight line a coin flip would give.

$\square$

This is {{eq:risk-coverage}} from {{ch:llm-hallucination}} in different units.
**Abstention and routing trace the same curve**, with cost on one axis instead
of coverage.

### 6.2 Why routing errors concentrate on hard cases

The router predicts whether the small model will succeed. It is most accurate
where the answer is obvious: very easy requests and very hard ones. It is least
accurate in the middle, where the small model *might* succeed.

Formally, if the router estimates $\hat{p}(x) \approx \Prob[\text{model 1
correct}]$, its errors are largest where $\hat{p}\approx 0.5$. That is a coin
toss, and it is exactly where the routing decision matters most.

$\square$

**A router is least reliable exactly where you need it most.** That limits how
good routing can get. It argues for cascades wherever the extra information — an
actual attempt — is available. A weather forecaster is right about sunny deserts
and stormy coasts; it is the borderline days that catch them out.

### 6.3 A worked cascade calculation

Take a small model at $c_1 = 1$ with accuracy 0.78, and a large model at
$c_2 = 12$ with accuracy 0.94. The confidence signal has an AUC of 0.82. (AUC
measures how well a signal ranks right answers above wrong ones: 0.5 is pure
guessing and 1.0 is perfect.)

**Always-large:** cost 12, accuracy 0.94.

**Cascade at 30% escalation:** cost $1 + 0.3(12) = 4.6$. The small model keeps
70% of requests. If the signal ranks well, its accuracy on those is about 0.90,
so

$$
q = 0.7(0.90) + 0.3(0.94) = 0.912
$$

**That is 97% of the quality at 38% of the cost.** You give up very little
quality and pay well under half. And {{eq:cascade-breakeven}} says escalation
could rise to $1 - 1/12 = 92\%$ before the cascade loses to always-large. So
there is plenty of room.

**Now try a 2x model.** With $c_1=1$, $c_2=2$, break-even escalation is 50%. At
30% escalation the cost is $1 + 0.6 = 1.6$ against 2. That is a saving of 20%
instead of 62%. **The saving grows with the cost ratio.** That is why you should
route between models of truly different sizes, not neighbouring ones.

## 7. Internal Mechanics

```mermaid {#fig:routing-architectures caption="Router against cascade. The router decides before seeing an answer and runs one model; the cascade decides after and pays for both on escalation. The difference in cost structure is eq:router-cost against eq:cascade-cost."}
graph TD
  A["request"] --> B{"router<br/>predicts difficulty"}
  B -- easy --> C["small model"]
  B -- hard --> D["large model"]
  C --> E["answer"]
  D --> E
  A --> F["CASCADE: small model"]
  F --> G{"confidence<br/>above tau?"}
  G -- yes --> H["answer"]
  G -- no --> I["large model<br/>(small already paid for)"]
  I --> H
  style B fill:#dfe,stroke:#5a5
  style I fill:#fde,stroke:#c69
```

**Signals a cascade can use, from cheapest to most expensive.**

- The small model's *token entropy* ({{eq:token-entropy}}) is free. Entropy
  measures how spread out the model's guesses for the next token are, and it is
  already computed.
- *Self-evaluation* ({{cite:kadavath2022}}) — asking the model whether its own
  answer is right — costs a short second generation.
- *Sampling variance* — asking the same question several times and seeing if the
  answers agree — costs $n$ generations.
- *Agreement between two small models* costs a second small model.

**The free signal is usually good enough.** Yet teams often reach for expensive
signals before checking whether entropy would do.

**Why you must re-tune thresholds every time the model changes.**
{{ch:llm-next-token}} showed that confidence survives alignment as a rank, not as
a probability. So $\tau$ is really a *quantile*, a cut-off point in a
distribution that shifts with each new *checkpoint* (each saved version of the
model). **A threshold that escalated 30% of traffic last month may escalate 60%
today.** That doubles the cost with no code change, and it is the most common
routing incident.

**Routing per request versus routing per feature.** This chapter models a
per-request router. Many real systems route by *feature* instead: this endpoint
uses the small model, that one uses the large. It is cruder. But it has no router
overhead and no router errors, and it captures a large share of the possible
saving. **It should be the baseline any per-request router is compared
against**, and often it is not.

**Latency is a second axis.** {{eq:cascade-cost}} counts money. A cascade also
adds the small model's *latency* (waiting time) to every request, and escalated
requests wait for both models. For an interactive product, a cascade can be the
right choice for cost and the wrong one for latency. You must judge the two
separately ({{ch:llm-inference}}'s TTFT, time to first token).

**Length interacts with routing.** {{ch:llm-long-context}} showed accuracy
dropping as the context gets longer, and it drops faster for smaller models.
**A router should treat input length as a feature.** A request that a small
model handles at 2k tokens may be too much for it at 32k. That makes length one
of the cheapest and most useful routing features you have.

**Escalation is not the only answer to low confidence.** The same signal can
trigger retrieval ({{part:12}}), a second sample for *self-consistency*
(checking whether two answers agree, {{ch:llm-prompting}}), abstention
({{ch:llm-hallucination}}), or a hand-off to a human. **These are different
destinations for one mechanism.** Choosing among them is a cost question with
the same shape as {{eq:escalation-threshold}}: each option has a price and an
expected gain in quality, and the cheapest one that is good enough wins. Teams
that build a cascade and then, separately, build an abstention policy have
usually built the same decision twice.

**The cascade's first stage does two jobs.** On escalation, its answer is thrown
away. That feels wasteful, but it is not. The small model's *attempt* is what
made the routing decision well informed. So {{eq:cascade-cost}}'s always-paid
$c_1$ is buying that information, not a wasted answer. Seeing it as the price of
a good decision, rather than a discarded answer, makes the break-even arithmetic
easier to read. It is like paying for a test drive: you did not buy the car, but
you learned whether to.

**Warm-up and cold-start effects distort early measurements.** A newly launched
cascade has no traffic history. So a threshold set from a sample is fitted to
whatever traffic happened to arrive first. **Escalation rates measured in the
first hours of a launch are not typical.** Setting a threshold from them is a
common way to get a rate that drifts straight away. That then looks like
{{sec:12-failure-modes}}'s threshold drift, but it is really a sampling error.

## 8. Implementation

Here is the cost–quality frontier, traced.

```python {tier=A name=cascade-frontier}
"""The cost-quality frontier of a cascade. Equations (eq:cascade-cost) onward."""
import math

import numpy as np

rng = np.random.default_rng(0)
N = 20_000

SMALL = dict(cost=1.0, accuracy=0.78)
LARGE = dict(cost=12.0, accuracy=0.94)


def _probit(p):
    lo, hi = -6.0, 6.0
    for _ in range(80):
        mid = (lo + hi) / 2
        cdf = 0.5 * (1 + math.erf(mid / math.sqrt(2)))
        lo, hi = (mid, hi) if cdf < p else (lo, mid)
    return (lo + hi) / 2


def make_population(auc):
    """Requests, whether the small model gets each right, and a confidence
    signal whose ranking quality is `auc`."""
    small_ok = rng.random(N) < SMALL["accuracy"]
    large_ok = rng.random(N) < LARGE["accuracy"]
    sep = math.sqrt(2) * _probit(auc)
    conf = rng.normal(np.where(small_ok, sep, 0.0), 1.0)
    return small_ok, large_ok, conf


def cascade(small_ok, large_ok, conf, escalation_rate):
    """Escalate the least-confident `escalation_rate` fraction."""
    k = int(escalation_rate * N)
    order = np.argsort(conf)          # least confident first
    escalated = np.zeros(N, dtype=bool)
    escalated[order[:k]] = True
    correct = np.where(escalated, large_ok, small_ok)
    cost = SMALL["cost"] + escalated.mean() * LARGE["cost"]  # eq:cascade-cost
    return float(correct.mean()), float(cost)


small_ok, large_ok, conf = make_population(0.82)
print(f"small: cost {SMALL['cost']:.0f}, accuracy {SMALL['accuracy']:.2f}")
print(f"large: cost {LARGE['cost']:.0f}, accuracy {LARGE['accuracy']:.2f}")
print(f"confidence signal AUC 0.82\n")

print(f"{'escalated':>10} {'accuracy':>10} {'cost':>8} {'vs always-large':>17} "
      f"{'quality kept':>14}")
for e in (0.0, 0.1, 0.2, 0.3, 0.5, 0.7, 1.0):
    acc, cost = cascade(small_ok, large_ok, conf, e)
    print(f"{e:>10.0%} {acc:>10.4f} {cost:>8.2f} "
          f"{cost / LARGE['cost']:>16.0%} {acc / LARGE['accuracy']:>14.1%}")

# Equation (eq:cascade-breakeven): where does the cascade stop paying?
breakeven = 1 - SMALL["cost"] / LARGE["cost"]
print(f"\nbreak-even escalation (eq:cascade-breakeven): {breakeven:.0%}")
print(f"above that, the cascade costs more than always using the large model")

# The signal's value: eq:signal-value, as the gap from the linear baseline.
print(f"\n{'AUC':>6} " + " ".join(f"{'e=' + f'{e:.0%}':>9}"
                                   for e in (0.1, 0.3, 0.5)))
for auc in (0.5, 0.7, 0.82, 0.9, 0.99):
    so, lo, cf = make_population(auc)
    row = " ".join(f"{cascade(so, lo, cf, e)[0]:>9.4f}"
                   for e in (0.1, 0.3, 0.5))
    print(f"{auc:>6.2f} {row}")

print("""
At AUC 0.5 the accuracy barely moves with escalation — a useless signal
escalates a random 30%, which is as likely to include requests the small model
would have got right as ones it would not. The rows above it bow upward, and
that bowing IS the signal's value (eq:signal-value).

Note what this says about where to invest: the models are identical in every
row. Only the routing signal changed.""")
```

Next, the comparison that decides whether to build one at all:

```python {tier=A name=routing-options}
"""Router, cascade, feature-level routing, or nothing. All four costed."""
import numpy as np

rng = np.random.default_rng(1)
N = 20_000
SMALL_COST, LARGE_COST = 1.0, 12.0
LARGE_ACC = 0.94
ROUTER_COST = 0.15                 # an embedding + linear classifier

# Ground truth: each request has a latent difficulty, and the small model
# succeeds on the easy ones. Its overall accuracy is therefore an OUTCOME of
# the difficulty distribution rather than a parameter — which is the point,
# since routing exists precisely because that accuracy is not uniform.
difficulty = rng.random(N)
small_ok = rng.random(N) > difficulty
large_ok = rng.random(N) < LARGE_ACC


def router_prediction(quality):
    """A router that estimates difficulty with a given correlation to truth."""
    noise = rng.normal(0, 1.0, N)
    return quality * difficulty + (1 - quality) * rng.random(N) + 0.15 * noise


STRATEGIES = {}

STRATEGIES["always small"] = (float(small_ok.mean()), SMALL_COST)
STRATEGIES["always large"] = (float(large_ok.mean()), LARGE_COST)

# Feature-level routing: a fixed 60/40 split with no per-request decision.
split = rng.random(N) < 0.6
acc = float(np.where(split, small_ok, large_ok).mean())
cost = float(np.where(split, SMALL_COST, LARGE_COST).mean())
STRATEGIES["feature-level (60/40)"] = (acc, cost)

# Per-request router, at two prediction qualities.
for quality, label in [(0.55, "router (weak)"), (0.85, "router (good)")]:
    pred = router_prediction(quality)
    to_large = pred > np.quantile(pred, 0.6)      # send hardest 40% to large
    acc = float(np.where(to_large, large_ok, small_ok).mean())
    cost = ROUTER_COST + float(np.where(to_large, LARGE_COST, SMALL_COST).mean())
    STRATEGIES[label] = (acc, cost)

# Cascade at a 30% escalation rate, with the small model's confidence.
sep = 1.2
conf = rng.normal(np.where(small_ok, sep, 0.0), 1.0)
k = int(0.3 * N)
esc = np.zeros(N, dtype=bool)
esc[np.argsort(conf)[:k]] = True
acc = float(np.where(esc, large_ok, small_ok).mean())
cost = SMALL_COST + float(esc.mean()) * LARGE_COST
STRATEGIES["cascade (30% escalation)"] = (acc, cost)

print(f"{'strategy':<28} {'accuracy':>10} {'cost':>8} {'quality/cost':>14} "
      f"{'vs always-large':>17}")
for name, (a, c) in sorted(STRATEGIES.items(), key=lambda kv: kv[1][1]):
    print(f"{name:<28} {a:>10.4f} {c:>8.2f} {a / c:>14.4f} "
          f"{f'{a / LARGE_ACC:.0%} qual, {c / LARGE_COST:.0%} cost':>17}")

print("""
Read the quality/cost column. The CASCADE wins it, and by a clear margin — which
is what section 6.2 predicted: the cascade decides after seeing an attempt,
while the router must predict difficulty blind, and its errors concentrate
exactly where the decision matters.

Note also how little separates the weak and good routers on cost: both pay
router overhead and both send 40% of traffic to the large model by construction,
so the prediction quality shows up almost entirely in accuracy. A weak router is
not cheap-and-bad; it is the SAME price as a good one and worse.

Feature-level routing is the baseline worth taking seriously. It has no
overhead, no router errors, and it exploits a real fact — different product
features genuinely have different difficulty distributions. It loses here
because a fixed 60/40 split cannot adapt per request, and it should still be the
first thing tried, because it is a configuration change rather than a system.""")
```

And the failure that turns routing into an operations problem:

```python {tier=A name=threshold-drift}
"""A threshold is a quantile of a distribution that moves. Costs move with it."""
import numpy as np

rng = np.random.default_rng(4)
N = 20_000
SMALL_COST, LARGE_COST = 1.0, 12.0

# Month 1: confidence distribution under the current checkpoint.
conf_v1 = rng.normal(0.0, 1.0, N)
TARGET_ESCALATION = 0.30
tau = float(np.quantile(conf_v1, TARGET_ESCALATION))
print(f"threshold set for {TARGET_ESCALATION:.0%} escalation: tau = {tau:.3f}\n")

# Month 2: the provider updates the model. ch:llm-next-token — alignment shifts
# the confidence distribution, and the threshold is a fixed number.
SHIFTS = {
    "no change":                    (0.00, 1.00),
    "slightly more confident":      (0.30, 1.00),
    "much more confident":          (0.80, 1.00),
    "less confident":              (-0.40, 1.00),
    "more spread (less certain)":   (0.00, 1.40),
}

print(f"{'checkpoint':<30} {'escalation':>12} {'cost/request':>14} "
      f"{'vs planned':>12}")
planned_cost = SMALL_COST + TARGET_ESCALATION * LARGE_COST
for name, (shift, scale) in SHIFTS.items():
    conf = rng.normal(shift, scale, N)
    e = float((conf < tau).mean())
    cost = SMALL_COST + e * LARGE_COST
    print(f"{name:<30} {e:>12.1%} {cost:>14.2f} {cost / planned_cost:>11.0%}")

print(f"""
The threshold is a fixed number; the distribution it was fitted to is not. A
model that becomes more confident escalates LESS and quietly loses quality; one
that becomes less confident escalates more and quietly costs more. Neither
change is visible in any code diff.

'Much more confident' here escalates almost nothing — the cascade silently
degenerates into always-small, which is the dangerous direction because the cost
metric IMPROVES while quality falls.

The fix is mechanical: store the threshold as a target escalation RATE and
re-derive tau from a recent traffic sample, rather than storing tau. That makes
the invariant the thing you care about — how much traffic escalates — instead of
an implementation detail of a checkpoint that will change.""")
```

## 9. Practical Example

A team serves 2 million requests a day through one large model. They want to
cut cost without a drop in quality that they cannot detect. The questions are:
which strategy, and does the saving survive the overhead?

```python {tier=A name=routing-business-case}
"""Sizing a routing project: saving, risk, and what has to be built."""

REQUESTS_PER_DAY = 2_000_000
TOKENS_PER_REQUEST = 800

MODELS = {
    "large (current)": dict(params=70e9, accuracy=0.94),
    "small":           dict(params=8e9,  accuracy=0.81),
}
GPU_HOUR, DEVICE_FLOPS, MFU = 2.50, 1e15, 0.45


def daily_cost(params, fraction=1.0):
    flops = 2 * params * REQUESTS_PER_DAY * fraction * TOKENS_PER_REQUEST
    hours = flops / (DEVICE_FLOPS * MFU) / 3600
    return hours * GPU_HOUR


large_only = daily_cost(MODELS["large (current)"]["params"])
small_only = daily_cost(MODELS["small"]["params"])
print(f"{REQUESTS_PER_DAY:,} requests/day at {TOKENS_PER_REQUEST} tokens\n")
print(f"{'baseline':<24} {'$/day':>10} {'$/year':>12} {'accuracy':>10}")
print(f"{'always large':<24} {large_only:>10,.0f} {large_only * 365:>12,.0f} "
      f"{MODELS['large (current)']['accuracy']:>10.2f}")
print(f"{'always small':<24} {small_only:>10,.0f} {small_only * 365:>12,.0f} "
      f"{MODELS['small']['accuracy']:>10.2f}")

ratio = MODELS["large (current)"]["params"] / MODELS["small"]["params"]
print(f"\ncost ratio: {ratio:.1f}x")
print(f"break-even escalation (eq:cascade-breakeven): {1 - 1 / ratio:.0%}")

print(f"\n{'escalation':>11} {'$/day':>10} {'$/year saved':>14} "
      f"{'est. accuracy':>14}")
for e in (0.15, 0.25, 0.40, 0.60):
    cost = small_only + e * large_only
    # Quality: the small model keeps the requests it is confident about, so its
    # accuracy on kept traffic exceeds its overall accuracy.
    kept_acc = min(0.81 + 0.10 * (1 - e), 0.93)
    acc = (1 - e) * kept_acc + e * 0.94
    print(f"{e:>11.0%} {cost:>10,.0f} {(large_only - cost) * 365:>14,.0f} "
          f"{acc:>14.4f}")

# What has to be built, and what it costs to be wrong.
print(f"\n{'requirement':<40} {'note'}")
REQUIREMENTS = [
    ("a confidence signal on the small model", "free if entropy suffices"),
    ("a labelled sample from both models", "one-off; a few thousand requests"),
    ("threshold stored as a RATE, not a value", "threshold-drift"),
    ("escalation-rate monitoring + alert", "the primary operational metric"),
    ("a fixed quality probe set", "detects silent degeneration"),
]
for req, note in REQUIREMENTS:
    print(f"{req:<40} {note}")

at_25 = small_only + 0.25 * large_only
print(f"""
At 25% escalation the saving is ${(large_only - at_25) * 365:,.0f}/year for an
estimated accuracy of about 0.93 against the large model's 0.94.

Whether one point of accuracy is worth that depends entirely on what the
requests are for — equation (eq:escalation-threshold) makes the value of a
correct answer an explicit input, and it is a product number rather than a
modelling one.

The operational requirements matter as much as the arithmetic. Without
escalation-rate monitoring the cascade drifts silently (threshold-drift), and
without a fixed probe set the drift is invisible until users complain — because
the direction that saves money is the same direction that loses quality.""")
```

> PRODUCTION TIP: Store the escalation *rate* you want, and re-derive the
> threshold from recent traffic. Do not store a fixed threshold value. That way
> the thing you care about stays fixed. It also survives model updates that
> would otherwise silently double or halve your escalation.

## 10. Production Considerations

**Compare against feature-level routing first.** `routing-options` shows it
holding its own against a per-request router, with no overhead and no router
errors.

**Store the escalation rate, not the threshold.** `threshold-drift` shows a
fixed $\tau$ silently changing behaviour when the model changes.

**Alert on escalation rate.** It is the early warning for both cost and quality,
and it moves before either one does.

**Keep a fixed quality probe set** (a fixed list of test requests with known
answers). Sliding into always-small makes the cost metric look *better*, so
watching cost alone cannot catch it.

**Make the router cheap.** See {{eq:router-overhead}}. An LLM-based router often
costs as much as the model it routes to.

**Include input length as a routing feature.** Small models get worse faster as
context grows ({{ch:llm-long-context}}), so length is cheap and useful.

**Judge latency separately from cost.** A cascade adds the small model's latency
to every request, including escalated ones.

**What to monitor:** escalation rate, cost per request, probe-set accuracy, the
spread of router decisions, and the shape of the confidence distribution. That
last one is what warns you of drift before it happens.

## 11. Common Mistakes

**Beginners:**

*Forgetting the small model's cost on escalation.* See {{eq:cascade-cost}}:
$c_1$ is always paid.

*Assuming a cascade always saves money.* {{eq:cascade-breakeven}} gives the
limit, and at a 2x ratio it is only 50%.

*Using an LLM as the router.* See {{eq:router-overhead}}.

**Experienced practitioners:**

*Storing a threshold value.* It is a cut-off in a distribution that moves.

*Not comparing against feature-level routing.* It is the honest baseline.

*Watching cost but not quality.* Sliding into always-small looks like a cost
win.

*Setting a threshold from a target error rate on an aligned model.* Confidence
survives alignment as a rank, not a probability ({{ch:llm-next-token}}). You
must trace the curve on data.

*Ignoring that router errors cluster on hard cases.*
See {{sec:6-mathematical-foundation}}: the router is least reliable where the
decision matters most.

## 12. Failure Modes

**Threshold drift.** *Symptom:* the escalation rate moves with no code change.
*Cause:* a model update shifted the confidence distribution. *Fix:* store a
rate.

**Silent slide into always-small.** *Symptom:* cost improves while quality
falls. *Detection:* the probe set. Note that the cost metric moves the *wrong*
way, so it gives you false comfort.

**Router overhead eating the saving.** *Detection:* do the arithmetic before
you build.

**Escalation storm.** A shift in incoming traffic makes many requests look hard.
Most traffic escalates and cost multiplies. *Fix:* a hard cap on the escalation
rate. Requests over the cap go to the small model or are refused.

**Quality drop on a slice.** The router keeps mishandling one type of request.
*Detection:* check accuracy per slice (per type of request), not just overall.

**Latency regression.** A cascade adds the small model's time to every request.
*Detection:* p99 TTFT — the time to first token for the slowest 1% of requests —
tracked separately from cost.

## 13. Alternatives

{#tbl:cost-reduction-strategies caption="Ways to reduce inference cost. Routing is one of several and rarely the first to try — the rows above it lose nothing, which is a strong argument for exhausting them first."}

| Strategy | Quality cost | Engineering | Where treated |
|---|---|---|---|
| Batching, caching | none | low | {{ch:llm-inference}} |
| Prefix caching | none | low | {{ch:llm-inference}} |
| Shorter prompts / fewer passages | can improve it | low | {{ch:llm-long-context}} |
| Quantisation | small | moderate | {{part:15}} |
| Feature-level routing | targeted | low | this chapter |
| Cascade | small, tunable | moderate | this chapter |
| Per-request router | small, tunable | high | this chapter |
| Distillation | rare knowledge | high | {{ch:fm-distillation}} |

**What really differs.** The first three give exactly the same output, so you
should use them up before anything else. *Quantisation* (storing the weights
with fewer bits) and distillation change the model. Routing changes *which*
model. **Distillation is routing's main rival.** Instead of routing around a
weak small model, you make the small model better. It costs a training project,
and it removes the routing decision entirely. {{ch:fm-distillation}}'s numbers
show it paying for itself in days at this volume. That makes it a serious
alternative, not a footnote.

## 14. Evaluation

**Is routing working?**

1. **Check the frontier**, not a single point. Slide $\tau$ and plot cost
   against quality. A single operating point cannot show whether the signal is
   any good.
2. **Compare against feature-level routing**, the honest baseline.
3. **Check quality per slice**, since router errors cluster.
4. **Measure latency separately from cost.**

**Is the signal any good?** Use {{eq:signal-value}}: the area between the curve
you get and the straight line a useless signal would give. `cascade-frontier`
shows the AUC-0.5 row as flat, which is what "no signal" looks like.

**And the operational question.** A routing system is only as good as its
monitoring. The failure that matters is drift. It does not show up in cost
metrics, and the probe set is the only tool that sees it.

**The measurement most teams skip is the counterfactual** — what *would* have
happened under the other choice. A running router reports the quality of the
requests it sent to each model. But that number cannot answer the question you
are asking. What you need is the quality the *other* model would have reached on
those same requests, and routing, by design, never produces it. **Set aside a
small holdout — one to five percent of traffic — that skips the router and goes
to one fixed model, and a second holdout that goes to the other one.** Without
those two streams you cannot estimate the router's value at all. Every apparent
improvement is tangled up with the router's own choices about what to send
where. It is like judging a doctor only by the patients they chose to treat.

> **PRODUCTION TIP:** Log the routing *decision and its inputs*, not just where
> the request went. Six months later someone will ask: "would the current router
> have decided differently on last quarter's traffic?" To answer that you must
> replay the features. A log of destinations cannot be replayed against a new
> router. A log of features can.

**Report the escalation rate as a distribution, not an average.** A cascade
running at 30% overall may run at 4% on one part of the product and 71% on
another. The average hides exactly the slice where the small model is no longer
good enough. {{eq:cascade-breakeven}} applies to each slice separately. A slice
above its own break-even is paying cascade overhead only to end up at
always-large. The right move there is to send that part of the product straight
to the large model, and drop the router cost for it entirely.

## 15. Advanced Concepts

**Learned routers.** {{maturity:EMERGING}} You train a classifier on
(request, which-model-succeeded) pairs. This needs both models run on a sample.
So the router's training set is the experiment you were avoiding, though you
only run it once.

**Multi-tier cascades.** {{maturity:ESTABLISHED}} Three or more stages.
{{eq:cascade-cost}} extends naturally, and each extra stage adds another cost
that is always paid. So extra tiers pay off only when each stage is much cheaper
than the next.

**Speculative decoding as hidden routing.** {{maturity:ESTABLISHED}} A small
model drafts tokens and a large one checks them ({{ch:llm-inference}}). That is
a cascade at the level of single *tokens*. And unlike this chapter's cascades, it
provably gives the same output distribution as the large model, so it costs
nothing in quality.

**Routing on predicted length.** {{maturity:EMERGING}} Output length drives a
lot of the cost ({{ch:llm-inference}}), and you can partly predict it from the
request. So routing on expected output length, instead of on difficulty, aims
straight at cost.

**Abstention as a routing target.** {{maturity:ESTABLISHED}}
{{ch:llm-hallucination}}'s abstention is this same machinery with a human as the
escalation target, and the risk–coverage curve is
{{eq:signal-value}} in other units.

## 16. Connection to Previous Chapters

**Backwards.** {{ch:llm-next-token}}'s finding — confidence is a rank, not a
probability — is why you trace thresholds on data instead of computing them, and
its entropy is the free signal. {{ch:llm-inference}} supplies the cost model and
speculative decoding. {{ch:llm-hallucination}}'s risk–coverage curve is
{{eq:signal-value}} in other units. {{ch:llm-long-context}} supplies input
length as a feature. {{ch:nlp-similarity}}'s retrieve-then-rerank and
{{ch:nlp-extraction}}'s encoder-then-LLM cascade are earlier appearances of this
pattern. {{ch:fm-distillation}} is the alternative.

**Forwards.** {{part:22}} designs systems where routing is one part among many.
{{part:23}} builds it into the serving layer. {{part:24}} builds the monitoring
this chapter insists on, and {{part:25}} the evaluation that lets you detect a
drop in quality.

## 17. Exercises

**Beginner**

1. Why does a cascade pay the small model's cost even when it escalates?
2. With $c_1=1$, $c_2=8$, what escalation rate is break-even?
3. What is the difference between a router and a cascade?

**Intermediate**

4. Use {{eq:cascade-cost}} to compute the cost at 40% escalation for
   $c_1=1$, $c_2=15$.
5. Use {{eq:escalation-threshold}} to find the threshold for $q_2=0.95$,
   $c_2=10$, $V=500$.
6. Explain why a fixed $\tau$ is unsafe across model versions.

**Advanced**

7. Derive {{eq:cascade-breakeven}} and explain the role of the cost ratio.
8. Explain why router errors cluster where $\hat{p}\approx 0.5$, and what that
   means for how good routing can get.
9. Extend {{eq:cascade-cost}} to three tiers, and say when a third tier pays
   off.

**Implementation**

10. Extend `cascade-frontier` to three tiers. Find the best escalation rates for
    a given cost budget.
11. Build a learned router on synthetic (request, success) data. Compare it with
    the confidence cascade at the same cost.
12. Build the rate-based threshold from `threshold-drift`. Show that it keeps
    escalation steady across simulated shifts in the distribution.
13. Add input length as a routing feature. Measure how much it improves on
    confidence alone.

**Reasoning**

14. Your cascade's cost fell 20% last month and nobody changed anything. What
    happened, and is it good news?
15. Argue when distillation beats routing. Be specific about request volume and
    how far behind the small model is.

## 18. Interview Questions

**Beginner**

1. What is model routing, and why do it?
2. Why can a cascade cost more than always using the large model?
3. What signal decides escalation?

**Intermediate**

4. Derive the break-even escalation rate.
5. Why must you re-tune thresholds when the model changes?
6. What baseline should a per-request router beat?

**Senior**

7. Size a routing project for 2M requests/day. What do you build first?
8. Your costs went down and users are complaining. Diagnose it.
9. Routing or distillation? What decides?

**Systems**

10. Design monitoring for a cascade. What alerts would you set, and on what?
11. How would you prevent an escalation storm?

## 19. Research Questions

**How much better can a router be than a cascade?** The cascade sees an attempt
and the router does not, so the cascade should always be better informed.
Measure the gap at the same cost. If it is small, routers are worth their extra
complexity. If it is large, cascades should be the default.

**Can you predict difficulty without running anything?**
{{sec:6-mathematical-foundation}} says router errors cluster at
$\hat{p}\approx 0.5$. Work out how much of that error can never be removed. Some
requests may truly be impossible to judge until someone tries them.

**Does routing interact with quality drift?** Both the router and the models it
routes to change over time, and the router was trained against one checkpoint.
Measure how fast a learned router gets worse after a model update. That decides
how often you must retrain it, and nobody publishes it.

**Is the free signal good enough?** Entropy costs nothing, and self-evaluation
costs a generation. Measure the AUC gap between them on real traffic. If it is
small, a great deal of routing engineering is unnecessary.

## 20. Chapter Summary

Routing is the third appearance of one design: **a cheap stage that catches
almost everything, in front of an expensive precise one.** It follows
{{ch:nlp-similarity}}'s retrieve-then-rerank and {{ch:nlp-extraction}}'s
encoder-then-LLM cascade. Naming the pattern is worth more than any one example
of it.

**A router decides before any answer is written, and a cascade decides after.**
The cascade is better informed, because it has seen an attempt. But it pays
$c_1$ every time {{eq:cascade-cost}}. So it beats always-large only while
escalation stays below $1 - c_1/c_2$ {{eq:cascade-breakeven}}. **At a 10x cost
ratio that is 90%, and at 2x it is 50%.** So the saving grows with the ratio,
and routing between neighbouring model sizes is rarely worth the effort.

**The deciding input is the confidence signal, and its quality is what
varies.** `cascade-frontier` keeps both models fixed and changes only the
signal. At AUC 0.5, accuracy barely responds to escalation. At higher AUC, the
frontier bows upward. {{eq:signal-value}} is the area between them. It is the
same curve as {{ch:llm-hallucination}}'s risk–coverage curve in different units:
**abstention and routing are one mechanism with different escalation targets.**

**Two things often sink routing projects.** First,
{{eq:router-overhead}}: an LLM-based router costs about as much as the model it
routes to, which wipes out the saving. Second, feature-level routing — this
endpoint small, that one large — has no overhead and no router errors, and
captures much of the possible saving. It is the baseline a per-request router
must beat, and people often forget to compare against it.

**Design for the operational failure.** A threshold is a cut-off in a
distribution that moves with every model update. So `threshold-drift` shows
escalation silently doubling or collapsing with no code change. Storing the
*rate* and re-deriving $\tau$ from recent traffic keeps the thing you care about
fixed. And the dangerous direction is the one that saves money: sliding into
always-small **makes the cost metric look better while quality falls.** That is
why a fixed probe set is not optional.

## 21. Further Reading

There is less to read here than the topic deserves, and that is worth noticing.
Routing is mostly engineering practice. It is published as vendor documentation
and framework code, not as research. The arithmetic in this chapter is simple.
It is worth writing down because people so often skip it.

Read {{cite:kadavath2022}} for self-evaluation as a routing signal. It is the
one part that has been properly researched.

Read {{cite:guo2017calibration}}, because routing depends entirely on a
confidence signal, and the quality of that signal is first of all a question of
calibration.

Read {{cite:sanh2019}} and {{ch:fm-distillation}} for the alternative: making
the small model better instead of routing around it. At high volume, that is
often the stronger move.

**Where to go next:** this is the last chapter of {{part:10}}. The part
assessment builds a serving path from start to finish and measures it. Then
{{part:11}} takes up embeddings and vector search, where the retrieve-then-rerank
cascade that this chapter generalised was first built.
