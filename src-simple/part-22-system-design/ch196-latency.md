---
id: sd-latency
number: 196
part: XXII
tier: full
status: draft
requires: [variance-not-mean-drives-wait, fanout-amplifies-the-tail,
           streaming-capacity-is-set-by-ttft, three-properties-break-the-stack]
provides: [sum-of-tails-overprovisions, absorbable-slack-is-not-budget-share,
           tail-attribution-differs-from-mean, narrowing-competes-with-shrinking]
citations: [pope2022inference, kwon2023pagedattention, leviathan2023speculative]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Explain why adding up each stage's *p99* gives too high a number for the whole system's
  p99. The p99 (99th percentile) is the time that 99 out of 100 requests beat — the
  latency of the slow 1-in-100 request. *Latency* is how long a request takes. You will
  also compute the *over-provisioning factor*: how much extra time that sum asks for,
  for a given pipeline.
- Show why a percentile budget for each stage can report every part as failing while the
  whole system passes easily.
- Measure how much extra latency each stage can really take before the system misses its
  target. You will measure this directly instead of guessing it from the stage's share of
  the budget.
- Tell apart a stage's share of the *mean* (average) latency from its share of the *tail*
  (the slow end). You will say which one a percentile target depends on.
- Rank latency work by how many milliseconds of p99 you gain per *engineering week* (one
  engineer working for one week). You will not rank it by which bar is biggest on the
  *flame graph* — a chart that shows where a program spends its time.

## 2. Why This Matters

This part of the book has spent six chapters showing that systems built on models have a
*variance* problem. Variance is a measure of how spread out the values are. The problem
showed up in the queue ({{ch:sd-async}}), in the fan-out to many services
({{ch:sd-retrieval-agents}}) and in the chain of derived data ({{ch:sd-storage}}). This
chapter asks what that means for the craft of making systems fast. It turns out to break
two habits that almost every team has.

The first habit is the latency budget for each stage. You split a target between the
stages and require each one to meet its share at p99. That assumes the slow ends, the
*tails*, add up. They do not. {{sec:9-practical-example}} measures a pipeline whose
per-stage p99s add to **2314ms**, but the real system p99 is **1827ms**. That is a
**1.27×** over-provisioning factor ({{eq:sum-of-tails-overprovisions}}). In plain words: the
budget asks for 27% more safety margin than the system really needs. Under a 2200ms target
split by p99 share, **every one of six stages misses its allocation**. Yet the whole
pipeline passes with **373ms** to spare.

The second habit is speeding up the biggest number. In the same pipeline, generation (the
model writing its answer) is **72.2%** of the mean but only **40.7%** of the variance.
Retrieval (looking up documents) is **16.7%** of the mean but **58.6%** of the variance
({{eq:tail-attribution-differs-from-mean}}). The obvious target gives you **11.82ms** of
p99 per engineering week. The best target, found by measuring, gives **93.39ms** — for less
work and a bigger total improvement.

## 3. Prerequisites

You need {{eq:variance-not-mean-drives-wait}} from {{ch:sd-async}}. It showed that the
*shape* of a distribution — how the values spread out — matters more to users than its
centre. This chapter applies that idea to a chain of stages instead of a single queue.

{{eq:fanout-amplifies-the-tail}} from {{ch:sd-retrieval-agents}} asks the same question
about stages that run side by side (in parallel) instead of one after another (in
sequence). {{sec:15-advanced-concepts}} links the two.

{{eq:streaming-capacity-is-set-by-ttft}} from {{ch:sd-async}} matters because it decides
*which* latency a budget should be about.

{{eq:three-properties-break-the-stack}} gives the reason any of this is unusual. Ordinary
pipelines have tighter distributions, so the errors described here are smaller there.

You should know what percentiles are and what a *lognormal distribution* is. A lognormal
distribution is a common shape for timings: most values bunch up at the fast end, with a
long tail of slow ones.

## 4. Intuitive Explanation

Here is the mistake. It is so natural that nearly everyone makes it.

You have a 2-second latency target. Each request passes through six stages. You split the
budget: the gateway gets 20ms, retrieval gets 450ms, generation gets 1500ms, and so on.
Each team is told to hit its number at p99. Everyone agrees this is reasonable.

Now ask what you have really demanded. You have demanded that the gateway be fast even on
its worst 1-in-100 request, *and* that retrieval be fast on its worst 1-in-100, *and* that
generation be fast on its worst 1-in-100 — all at once, on the same request.

But that is not what happens. A request with an unlucky retrieval usually has a perfectly
normal generation. The tails do not line up, because the stages are mostly *independent*
(one being slow does not make another slow). The chance that all six are unlucky at the
same time is tiny. Think of rolling six dice. Rolling one six is common. Rolling six sixes
at once almost never happens.

So the sum of the per-stage p99s describes a request that almost never happens. If you
budget against it, you have asked your teams to guard against a coincidence.

The symptom in practice is strange enough to be worth learning to spot: **every component
reports failing its budget while the system comfortably meets its target.** That is not a
measuring error, and it is not a paradox. It is what happens when you add up numbers that
do not add.

The second half of the chapter is about where to spend effort once you have a real target.
The natural move is to look at a flame graph, find the widest bar and make it narrower.
That move is right if you are trying to lower the mean.

But a p99 target is not about the mean. It is about how far the *bad* requests are from
the typical ones, and that is a question about spread. Picture a stage that always takes
exactly 520ms. It adds a lot to your mean and nothing at all to your tail. It slows every
request by the same amount, the fast ones included. Now picture a stage that usually takes
30ms and now and then takes 900ms. It adds little to the mean. Yet it may be the whole
reason your p99 is what it is.

So there are two different questions, with two different answers. *Where does the time
go?* And *where does the tail come from?* Flame graphs answer the first. Percentile
targets ask the second.

To match, there are two kinds of fix. You can make a stage **faster** — shrink its mean.
Or you can make it **steadier** — shrink its spread. Caching a slow path that happens now
and then, capping a length, or putting a limit on retries are all steadying moves. They
often cost less than making the common path faster, because the common path is the one
people have already worked hard on. It is like a bus route: making the usual trip a minute
quicker is hard, but stopping the rare hour-long breakdown may be easy.

Which kind of fix wins is not a general rule. You must ask it stage by stage. The only
honest way to answer it is to try each fix and measure.

## 5. Formal Explanation

Let a request pass through $n$ independent stages with latencies $X_1,\ldots,X_n$. The
total is $S = \sum_i X_i$. Means add exactly:

$$ \mathbb{E}[S] \;=\; \sum_i \mathbb{E}[X_i] $$

Variances also add, as long as the stages are independent:

$$ \operatorname{Var}(S) \;=\; \sum_i \operatorname{Var}(X_i) $$

Percentiles do neither. Write $q_p(\cdot)$ for the $p$-th *quantile* (the value below which
a share p of the results fall; the p99 is one example). Then the general rule is

$$ q_p(S) \;\le\; \sum_i q_p(X_i) $$ (eq:sum-of-tails-overprovisions)

The two sides are equal only in a special, extreme case: stages that are perfectly
*comonotonic*, meaning they are always unlucky together. For independent stages the gap is
large, and it grows with $n$. Adding $n$ upper quantiles assumes all $n$ stages are extreme
at once. That event has probability $(1-p)^n$ rather than $1-p$. In plain words: each extra
stage makes the "everyone unlucky together" case far rarer.

A handy approximation for independent stages comes from the *central limit* behaviour of
sums: add up enough random amounts and the total starts to look like a bell curve. If each
stage has mean $\mu_i$ and variance $\sigma_i^2$, then for a moderate number of stages $n$,

$$ q_p(S) \;\approx\; \sum_i \mu_i \;+\; z_p\sqrt{\sum_i \sigma_i^2} $$

Here the second term is the safety margin: a fixed multiplier times the spread of the
total. Compare this with what per-stage budgeting assumes, $\sum_i (\mu_i + z_p\sigma_i)$.
The ratio of the two safety margins is

$$ \frac{\sum_i \sigma_i}{\sqrt{\sum_i \sigma_i^2}} $$

This is the $\ell_1/\ell_2$ norm ratio of the *standard deviations* (a standard deviation
is the square root of the variance, a typical distance from the mean). The top is a plain
sum. The bottom is a "square, add, then square-root" sum, which is always smaller or equal.
The ratio is never more than
$\sqrt{n}$, and it equals 1 only when one stage dominates all the spread. **The
over-provisioning factor is a property of how evenly variance is spread across stages.**
It approaches $\sqrt{n}$ as the stages become equally noisy.

The second idea is about how much a stage can absorb. Define the *absorbable growth* of
stage $i$ under target $T$ as the largest $\alpha$ with
$q_p(S \mid X_i \to \alpha X_i) \le T$. In words: how many times slower can this one stage
get before the system misses its target? This is not proportional to the stage's share of
the budget:

$$ \alpha_i^\star \;\ne\; f\!\left(\frac{q_p(X_i)}{\sum_j q_p(X_j)}\right) $$ (eq:absorbable-slack-is-not-budget-share)

The reason is that scaling $X_i$ scales both $\mu_i$ and $\sigma_i$. The mean feeds into
$q_p(S)$ directly, as a plain sum. The spread feeds in through the "square, add,
square-root" sum. So the two grow the system p99 in different ways.

## 6. Mathematical Foundation

Which stage matters most for the tail? You find out by taking derivatives of the quantile
approximation — that is, asking how much the system p99 moves for a small change in one
stage. Stage $i$'s effect on the system p99 through its mean is

$$ \frac{\partial q_p(S)}{\partial \mu_i} \;=\; 1 $$

— the same for every stage, whatever its size. Its effect through its standard deviation
is

$$ \frac{\partial q_p(S)}{\partial \sigma_i} \;=\; \frac{z_p\,\sigma_i}{\sqrt{\sum_j \sigma_j^2}} $$ (eq:tail-attribution-differs-from-mean)

which is **proportional to $\sigma_i$**. So cutting one millisecond from any stage's mean
buys the same p99 as cutting it from any other stage's mean. But cutting one millisecond of
standard deviation buys p99 in proportion to how noisy that stage already is.

That difference is the whole result. Cuts to the mean do not care which stage you pick.
Cuts to the variance pay off most on the noisiest stage. And improvements usually come as
proportions, not fixed amounts: you halve a stage, you do not remove exactly 40ms from it.
So the comparison that matters is between halving $\mu_i$, worth $\mu_i/2$, and halving
$\sigma_i$, worth $z_p\sigma_i/(2\sqrt{\sum_j\sigma_j^2}) \cdot \sigma_i$.

Set those equal, and you get the condition under which making a stage steadier (narrowing)
beats making it faster (shrinking):

$$ \frac{\sigma_i^2}{\sum_j \sigma_j^2} \;>\; \frac{\mu_i}{z_p\sqrt{\sum_j \sigma_j^2}} $$ (eq:narrowing-competes-with-shrinking)

**Narrowing wins where a stage's share of total variance is bigger than its mean scaled by
the system's overall spread.** In plain words: steady a stage if it causes a large share of
the wobble; speed it up if it is mostly just slow. This is a test you run per stage, not a
general preference. {{sec:9-practical-example}} finds it going both ways in one pipeline:
narrowing wins clearly for retrieval and loses for generation.

## 7. Internal Mechanics

**Which latency the budget is about.** {{eq:streaming-capacity-is-set-by-ttft}} showed
something about *streaming*, where the answer appears word by word. Below a certain load
(the streaming crossover), the wait the user feels is the *time-to-first-token* (TTFT) —
how long until the first word appears. The length of the answer then costs the user
nothing extra. So a budget written about total latency limits something the user does not
feel. Meanwhile the thing they do feel has no budget at all. Systems that stream should
budget TTFT and total latency separately, with different targets and different owners.

**Where the variance comes from, stage by stage.** Retrieval variance mostly comes from
whether the cache already holds the answer, and from how deep the search has to go through
the *index* (the lookup structure). Generation variance mostly comes from how long the
output is, which {{ch:sd-async}} showed you cannot know when the request arrives. *Prefill*
— the step where the model reads the input before writing — varies mostly with *input*
length ({{cite:pope2022inference}}). Input length grows with the retrieved context. So if
you change how much retrieval fetches, you raise variance in two stages at once. And the
second one is usually not blamed on retrieval.

**The organisational reason budgets get summed.** The arithmetic mistake in
{{eq:sum-of-tails-overprovisions}} survives because it solves a real problem that the
correct method does not. A per-stage p99 share gives each team its own target. The team can
check it and work toward it without coordinating with anyone. Absorbable growth does not
do that. It belongs to the whole pipeline. It changes whenever any other stage changes. And
a team looking only at its own service cannot check it. So the wrong method is easy for
each team to act on, and the right one is not, which is why the wrong one wins. The
practical fix is to compute absorbable growth centrally. Publish it as a number for each
stage, and refresh it on a schedule -- teams still get their own target, and the target
now comes from something true.

**Why p99 and not p999.** (The p999 is the 99.9th percentile, the slow 1-in-1000
request.) The choice of percentile changes the answers here, not just their size. Higher
percentiles put more weight on the tail. That raises $z_p$ in
{{eq:narrowing-competes-with-shrinking}} and tips the balance further toward variance work.
It also makes every measurement noisier. To estimate a p999 from a *trace* (a recording of
real requests) with the same confidence, you need roughly ten times as many samples as for
a p99. The what-if simulations in {{sec:9-practical-example}} would need about that many
more trials too. Teams that target p999 without collecting more samples are ranking their
options on noise.

**Batching couples the stages.** {{cite:kwon2023pagedattention}}'s continuous batching
means many requests are processed together. So a request's generation time depends on
what else is in the batch. That breaks the independence assumption in
{{eq:sum-of-tails-overprovisions}}. It breaks it in the direction that *shrinks* the
over-provisioning factor — the stages become partly comonotonic. The correction is small at
normal batch sizes and grows as more requests run at once. That is one more reason to
measure the what-if directly rather than calculate it.

**Speculative decoding is a variance intervention.**
{{cite:leviathan2023speculative}} describes *speculative decoding*: a small, fast model
guesses several words ahead and the big model checks them. It raises throughput without
changing the outputs. Its effect on the latency distribution is to squeeze it. How many
guesses get accepted varies, but the worst case is capped by the big model's own speed.
Under {{eq:narrowing-competes-with-shrinking}}, that makes it worth more against percentile
targets than its headline speed-up on average throughput suggests.

**Why the counterfactual method works.** A *counterfactual* is a "what if" test. You re-run
the pipeline in simulation with one stage's distribution changed. You only need the
per-stage distributions, and tracing already gives you those. It makes no independence
assumption beyond what you build into the simulation. It handles effects that do not
simply add up. And it costs a few seconds of computing. People rarely do it, but not
because it is hard. It is because latency work usually starts from a flame graph, and a
flame graph shows means.

## 8. Implementation

The first listing measures the gap between the summed per-stage tails and a real system
p99. It also computes how much each stage can really absorb.

```python {tier=A name=cc1}
"""The sum of per-stage p99s is not the p99 of the sum, and budgeting as if it were
wastes most of the budget.

A latency budget gets divided among stages: the gateway gets 20ms, retrieval gets
150ms, generation gets 600ms. The natural way to do that division is to give each
stage a share of the target and require each to meet it at p99.

That is wrong, and expensively so. Stages do not hit their tails simultaneously, so
requiring every stage to meet a p99 budget provisions for a coincidence that almost
never happens (eq:sum-of-tails-overprovisions).

This listing measures the gap, and shows what to allocate instead.
"""
import math
import random

# Pipeline stages. (name, mean ms, standard deviation ms)
# Lognormal, because latency is non-negative and right-skewed.
STAGES = [
    ("gateway and auth",     8.0,    4.0),
    ("retrieval",          120.0,   95.0),
    ("rerank",              40.0,   22.0),
    ("prompt assembly",     14.0,    6.0),
    ("generation",         520.0,  310.0),
    ("validate and format", 18.0,   11.0),
]
TARGET_P99 = 2200.0
TRIALS = 160000
SEED = 20260829


def lognormal_params(mean, sd):
    var = math.log(1.0 + (sd * sd) / (mean * mean))
    return math.log(mean) - var / 2.0, math.sqrt(var)


PARAMS = [(n,) + lognormal_params(m, s) + (m, s) for n, m, s in STAGES]


def percentile(xs, q):
    xs = sorted(xs)
    i = min(len(xs) - 1, int(q * len(xs)))
    return xs[i]


def simulate():
    rng = random.Random(SEED)
    totals = []
    per_stage = [[] for _ in PARAMS]
    for _ in range(TRIALS):
        t = 0.0
        for i, (_, mu, sig, _, _) in enumerate(PARAMS):
            v = math.exp(rng.gauss(mu, sig))
            per_stage[i].append(v)
            t += v
        totals.append(t)
    return totals, per_stage


totals, per_stage = simulate()

print("A six-stage request path. Each stage's latency is lognormal.")
print()
print(f"{'stage':>22}{'mean':>10}{'p50':>10}{'p99':>10}{'p99/mean':>11}")
print("-" * 63)
stage_p99 = {}
stage_mean = {}
for i, (name, mu, sig, m, s) in enumerate(PARAMS):
    p99 = percentile(per_stage[i], 0.99)
    p50 = percentile(per_stage[i], 0.50)
    stage_p99[name] = p99
    stage_mean[name] = m
    print(f"{name:>22}{m:>9.1f}m{p50:>9.1f}m{p99:>9.1f}m{p99 / m:>11.2f}")

sum_mean = sum(m for _, _, _, m, _ in PARAMS)
sum_p99 = sum(stage_p99.values())
sys_p99 = percentile(totals, 0.99)
sys_p50 = percentile(totals, 0.50)
sys_mean = sum(totals) / len(totals)

print()
print()
print("Three ways to add those up. Only one of them is the system's p99.")
print()
print(f"{'quantity':>34}{'value':>12}{'vs true p99':>14}")
print("-" * 60)
print(f"{'sum of per-stage means':>34}{sum_mean:>11.1f}m{sum_mean / sys_p99:>13.2f}x")
print(f"{'measured system p50':>34}{sys_p50:>11.1f}m{sys_p50 / sys_p99:>13.2f}x")
print(f"{'measured system mean':>34}{sys_mean:>11.1f}m{sys_mean / sys_p99:>13.2f}x")
print(f"{'MEASURED SYSTEM p99':>34}{sys_p99:>11.1f}m{1.0:>13.2f}x")
print(f"{'sum of per-stage p99s':>34}{sum_p99:>11.1f}m{sum_p99 / sys_p99:>13.2f}x")

print()
print()
print("What that does to a budget. A %.0fms target divided by per-stage p99 share"
      % TARGET_P99)
print("asks every stage to fit a coincidence that almost never happens.")
print()
print(f"{'stage':>22}{'actual p99':>13}{'budget share':>15}"
      f"{'allocated':>12}{'slack':>10}")
print("-" * 72)
alloc = {}
for name, mu, sig, m, s in PARAMS:
    share = stage_p99[name] / sum_p99
    a = TARGET_P99 * share
    alloc[name] = a
    print(f"{name:>22}{stage_p99[name]:>12.1f}m{share:>15.1%}"
          f"{a:>11.1f}m{a - stage_p99[name]:>9.1f}m")

print()
print(f"total allocated: {sum(alloc.values()):.0f}ms")
print(f"true p99 of the pipeline as configured: {sys_p99:.0f}ms")
print(f"headroom the budget thinks it needs: {sum_p99 / sys_p99:.2f}x the real p99")

print()
print()
print("How much each stage can actually be allowed to grow before the SYSTEM")
print("misses its p99 target. One stage at a time, everything else held fixed.")
print()
print(f"{'stage':>22}{'current mean':>15}{'max mean':>12}"
      f"{'growth allowed':>17}")
print("-" * 68)


def system_p99_with(idx, scale):
    rng = random.Random(SEED)
    out = []
    for _ in range(TRIALS // 8):
        t = 0.0
        for i, (_, mu, sig, m, s) in enumerate(PARAMS):
            v = math.exp(rng.gauss(mu, sig))
            if i == idx:
                v *= scale
            t += v
        out.append(t)
    return percentile(out, 0.99)


room = {}
for i, (name, mu, sig, m, s) in enumerate(PARAMS):
    lo, hi = 1.0, 60.0
    for _ in range(18):
        mid = (lo + hi) / 2.0
        if system_p99_with(i, mid) <= TARGET_P99:
            lo = mid
        else:
            hi = mid
    room[name] = lo
    print(f"{name:>22}{m:>14.1f}m{m * lo:>11.1f}m{lo:>16.1f}x")

print()
print()
print("The two allocations side by side. One is derived from per-stage tails;")
print("the other from what the system can actually absorb.")
print()
print(f"{'stage':>22}{'p99-share budget':>19}{'absorbable':>13}"
      f"{'ratio':>10}")
print("-" * 66)
for name, mu, sig, m, s in PARAMS:
    ab = m * room[name]
    print(f"{name:>22}{alloc[name]:>18.1f}m{ab:>12.1f}m"
          f"{ab / alloc[name]:>10.2f}x")

print(f"""
The three-ways table is the arithmetic that gets this wrong. Summing per-stage means
gives {sum_mean:.1f}ms, which is {sum_mean / sys_p99:.2f} times the real p99 --
far too low, as everyone expects. Summing per-stage p99s gives {sum_p99:.1f}ms,
which is **{sum_p99 / sys_p99:.2f} times the real p99** and is the number a
per-stage budget is implicitly built on.

The true system p99 is {sys_p99:.1f}ms, and it sits between them
(eq:sum-of-tails-overprovisions). Neither summary statistic composes: means add but
tails do not, because a request that is unlucky in retrieval is usually ordinary in
generation.

The budget table shows the practical consequence, and it is worth reading the slack
column carefully. **Every single stage misses its allocation.** Generation is given
{alloc['generation']:.0f}ms against an actual p99 of
{stage_p99['generation']:.0f}ms; retrieval is given {alloc['retrieval']:.0f}ms
against {stage_p99['retrieval']:.0f}ms; even the gateway, at
{stage_p99['gateway and auth']:.1f}ms, is over its {alloc['gateway and auth']:.1f}ms
share.

Six stages, six failures, and a pipeline whose true p99 is {sys_p99:.0f}ms against a
{TARGET_P99:.0f}ms target -- **passing comfortably, with
{TARGET_P99 - sys_p99:.0f}ms to spare.**

That is the failure mode in one table. A per-stage p99 budget can report every
component out of compliance while the system it describes is meeting its target
easily, because the budget was computed by assuming all six stages hit their tails on
the same request. They do not, and the arithmetic that assumed they would is the
{sum_p99 / sys_p99:.2f}x gap in the row above.

The absorbable table is what the system can really take. Generation's mean can grow
to {room['generation']:.1f} times its current value before the system p99 misses
{TARGET_P99:.0f}ms; retrieval's can grow {room['retrieval']:.1f} times, and the
gateway's {room['gateway and auth']:.0f} times.

**The stages differ enormously in how much slack they have, and per-stage p99 budgets
do not reflect that at all.** The gateway is allocated
{alloc['gateway and auth']:.0f}ms and could absorb
{stage_mean['gateway and auth'] * room['gateway and auth']:.0f}ms; generation is
allocated {alloc['generation']:.0f}ms and could absorb
{stage_mean['generation'] * room['generation']:.0f}ms.

Two conclusions follow, and they point in opposite directions from the usual advice.

The first is that **a per-stage p99 budget over-constrains almost every stage**, and
teams spend engineering effort meeting numbers the system never needed. The
{sum_p99 / sys_p99:.2f}x factor is pure over-provisioning: work done to prevent a
coincidence.

The second is that the slack is not distributed the way the budget assumes. A stage
with a large mean and a tight distribution -- generation, here -- has less headroom
than its budget share suggests, while a small, noisy stage has vastly more. Allocating
by p99 share gets the ORDER right and the MAGNITUDES badly wrong.

The correct procedure is the one the last table performs: hold the system target
fixed, vary one stage, and measure what the system absorbs. It requires a simulation
or a load test rather than arithmetic on a dashboard, which is why it is rarely done
-- and it is the only method that answers the question a budget is supposed to
answer.""")
```

## 9. Practical Example

Here is a six-stage path, with each stage's latency following a lognormal shape:

```
                 stage      mean       p50       p99   p99/mean
---------------------------------------------------------------
      gateway and auth      8.0m      7.2m     21.6m       2.70
             retrieval    120.0m     94.1m    474.9m       3.96
                rerank     40.0m     35.1m    116.2m       2.90
       prompt assembly     14.0m     12.9m     33.3m       2.38
            generation    520.0m    447.3m   1611.0m       3.10
   validate and format     18.0m     15.4m     57.3m       3.18
```

Here are three ways of adding those up:

```
                          quantity       value   vs true p99
------------------------------------------------------------
            sum of per-stage means      720.0m         0.39x
               measured system p50      650.5m         0.36x
              measured system mean      720.2m         0.39x
               MEASURED SYSTEM p99     1827.4m         1.00x
             sum of per-stage p99s     2314.2m         1.27x
```

Adding the means gives **0.39×** the real p99 — too low, as you would expect. Adding the
p99s gives **1.27×** — and that is the number a per-stage budget is quietly built on
({{eq:sum-of-tails-overprovisions}}). In plain words: one method guesses far too low, the
other about a quarter too high.

Now split a 2200ms target by each stage's share of the summed p99:

```
                 stage   actual p99   budget share   allocated     slack
------------------------------------------------------------------------
      gateway and auth        21.6m           0.9%       20.6m     -1.1m
             retrieval       474.9m          20.5%      451.4m    -23.4m
                rerank       116.2m           5.0%      110.4m     -5.7m
       prompt assembly        33.3m           1.4%       31.7m     -1.6m
            generation      1611.0m          69.6%     1531.4m    -79.5m
   validate and format        57.3m           2.5%       54.4m     -2.8m
```

**Every single stage misses its allocation.** Six stages, six failures — and yet the
pipeline's true p99 is **1827ms** against the 2200ms target. It passes with **373ms** to
spare.

That is the failure in one table. A percentile budget per stage can report every part as
out of line while the system it describes meets its target easily. It is like six
students each being told they failed, when the class as a whole got top marks.

Here is what the system can really absorb:

```
                 stage   current mean    max mean   growth allowed
--------------------------------------------------------------------
      gateway and auth           8.0m      286.5m            35.8x
             retrieval         120.0m      287.3m             2.4x
                rerank          40.0m      300.4m             7.5x
       prompt assembly          14.0m      293.9m            21.0x
            generation         520.0m      627.8m             1.2x
   validate and format          18.0m      276.7m            15.4x
```

The gateway's mean can grow **35.8×**. Generation's can grow only **1.2×**. A p99-share
budget gave the gateway 20.6ms and generation 1531ms. Absorbable growth paints a completely
different picture ({{eq:absorbable-slack-is-not-budget-share}}). The budget gets the
*order* right and the *sizes* badly wrong. In plain words: the gateway has huge room to
spare, and generation has almost none, but the budget hides both facts.

```mermaid {#fig:budget caption="Per-stage p99 budgets provision for a coincidence: all stages hitting their tails on one request. Real slack is measured by varying one stage against a fixed system target."}
flowchart TD
  A["2200ms system target"] --> B["divide by p99 share"]
  A --> C["measure absorbable growth"]
  B --> D["every stage over budget<br/>system passes with 373ms spare"]
  C --> E["gateway 35.8x<br/>generation 1.2x"]
  D --> F["engineering spent<br/>preventing a coincidence"]
  E --> G["engineering spent<br/>where slack is scarce"]
```

The second listing asks which stage you should actually work on.

```python {tier=A name=cc2}
"""Optimising the slowest stage is usually the wrong move for p99.

Given a latency problem, the instinct is to find the biggest number and shrink it.
That instinct optimises the MEAN, and the target is almost always the tail.

A stage contributes to the mean through its mean and to the tail through its
variance. Those rankings differ, so the stage worth working on depends on which
statistic you are trying to move (eq:tail-attribution-differs-from-mean).

This listing ranks six stages three ways -- by mean contribution, by tail
contribution, and by tail reduction per unit of engineering effort -- and finds the
three rankings disagree.
"""
import math
import random

# (name, mean ms, std dev ms, engineering weeks to halve its mean,
#  engineering weeks to halve its std dev)
STAGES = [
    ("gateway and auth",     8.0,    4.0,  2.0,  1.0),
    ("retrieval",          120.0,  240.0,  6.0,  3.0),
    ("rerank",              40.0,   22.0,  3.0,  2.0),
    ("prompt assembly",     14.0,    6.0,  1.0,  1.0),
    ("generation",         520.0,  200.0, 14.0, 10.0),
    ("validate and format", 18.0,   11.0,  2.0,  1.0),
]
TRIALS = 120000
SEED = 20260829


def ln(mean, sd):
    var = math.log(1.0 + (sd * sd) / (mean * mean))
    return math.log(mean) - var / 2.0, math.sqrt(var)


def percentile(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(q * len(xs)))]


def run(stages):
    rng = random.Random(SEED)
    par = [ln(m, s) for _, m, s, _, _ in stages]
    out = []
    for _ in range(TRIALS):
        t = 0.0
        for mu, sig in par:
            t += math.exp(rng.gauss(mu, sig))
        out.append(t)
    return out


base = run(STAGES)
base_p99 = percentile(base, 0.99)
base_mean = sum(base) / len(base)
total_mean = sum(m for _, m, _, _, _ in STAGES)
total_var = sum(s * s for _, _, s, _, _ in STAGES)

print("Six stages, with what it would cost to improve each.")
print()
print(f"{'stage':>22}{'mean':>9}{'std dev':>10}{'weeks to':>11}{'weeks to':>11}")
print(f"{'':>22}{'':>9}{'':>10}{'halve mean':>11}{'halve sd':>11}")
print("-" * 63)
for n, m, s, wm, ws in STAGES:
    print(f"{n:>22}{m:>8.1f}m{s:>9.1f}m{wm:>11.1f}{ws:>11.1f}")

print()
print(f"system mean {base_mean:.1f}ms, p99 {base_p99:.1f}ms")

print()
print()
print("Three attributions of the same pipeline.")
print()
print(f"{'stage':>22}{'share of mean':>16}{'share of variance':>20}"
      f"{'rank by mean':>15}{'rank by var':>14}")
print("-" * 87)
by_mean = sorted(STAGES, key=lambda x: -x[1])
by_var = sorted(STAGES, key=lambda x: -(x[2] ** 2))
rm = {x[0]: i + 1 for i, x in enumerate(by_mean)}
rv = {x[0]: i + 1 for i, x in enumerate(by_var)}
for n, m, s, wm, ws in STAGES:
    print(f"{n:>22}{m / total_mean:>16.1%}{s * s / total_var:>20.1%}"
          f"{rm[n]:>15}{rv[n]:>14}")

print()
print()
print("Now measure it instead of inferring it: halve one stage's mean, and see")
print("what happens to the system p99.")
print()
print(f"{'stage halved (mean)':>22}{'new p99':>11}{'p99 saved':>12}"
      f"{'weeks':>8}{'ms per week':>14}")
print("-" * 67)
mean_eff = {}
for i, (n, m, s, wm, ws) in enumerate(STAGES):
    mod = list(STAGES)
    mod[i] = (n, m / 2.0, s, wm, ws)
    p = percentile(run(mod), 0.99)
    saved = base_p99 - p
    mean_eff[n] = (p, saved, saved / wm)
    print(f"{n:>22}{p:>10.1f}m{saved:>11.1f}m{wm:>8.1f}{saved / wm:>14.2f}")

print()
print()
print("And the other lever: halve one stage's standard deviation, leaving its")
print("mean alone.")
print()
print(f"{'stage halved (sd)':>22}{'new p99':>11}{'p99 saved':>12}"
      f"{'weeks':>8}{'ms per week':>14}")
print("-" * 67)
sd_eff = {}
for i, (n, m, s, wm, ws) in enumerate(STAGES):
    mod = list(STAGES)
    mod[i] = (n, m, s / 2.0, wm, ws)
    p = percentile(run(mod), 0.99)
    saved = base_p99 - p
    sd_eff[n] = (p, saved, saved / ws)
    print(f"{n:>22}{p:>10.1f}m{saved:>11.1f}m{ws:>8.1f}{saved / ws:>14.2f}")

print()
print()
print("Every option ranked by p99 milliseconds bought per engineering week.")
print()
opts = []
for n, m, s, wm, ws in STAGES:
    opts.append((n + " (mean)", mean_eff[n][1], wm, mean_eff[n][2]))
    opts.append((n + " (variance)", sd_eff[n][1], ws, sd_eff[n][2]))
opts.sort(key=lambda o: -o[3])
print(f"{'rank':>6}{'intervention':>34}{'p99 saved':>12}{'weeks':>8}"
      f"{'ms per week':>14}")
print("-" * 74)
for i, (label, saved, wk, eff) in enumerate(opts, 1):
    print(f"{i:>6}{label:>34}{saved:>11.1f}m{wk:>8.1f}{eff:>14.2f}")

print()
print()
print("The instinct against the measurement.")
print()
biggest = by_mean[0][0]
best = opts[0]
print(f"{'approach':>34}{'intervention':>26}{'ms per week':>14}")
print("-" * 74)
print(f"{'optimise the slowest stage':>34}{(biggest + ' (mean)'):>26}"
      f"{mean_eff[biggest][2]:>14.2f}")
print(f"{'optimise by measured efficiency':>34}{best[0]:>26}{best[3]:>14.2f}")

print(f"""
The attribution table is the first thing worth reading twice.
`{by_mean[0][0]}` is {by_mean[0][1] / total_mean:.1%} of the mean and only
{by_mean[0][2] ** 2 / total_var:.1%} of the variance. `{by_var[0][0]}` is
{by_var[0][1] / total_mean:.1%} of the mean and {by_var[0][2] ** 2 / total_var:.1%}
of the variance.

**The two rankings swap their top two entries**
(eq:tail-attribution-differs-from-mean). A stage that is large and steady dominates
the mean; a stage that is smaller and erratic dominates the tail. And a p99 target is
a statement about the tail.

The measured tables confirm it and add the part attribution cannot supply: cost.
Halving `{biggest}`'s mean -- the single largest number in the pipeline, and the
target anyone would nominate first -- saves {mean_eff[biggest][1]:.1f}ms of p99 for
{[w for n, m, sd, w, ws in STAGES if n == biggest][0]:.0f} weeks of work, or
{mean_eff[biggest][2]:.2f}ms per week.

Halving `{by_var[0][0]}`'s standard deviation saves {sd_eff[by_var[0][0]][1]:.1f}ms
for {[ws for n, m, sd, w, ws in STAGES if n == by_var[0][0]][0]:.0f} weeks --
**{sd_eff[by_var[0][0]][2]:.2f}ms per week**.

That is {sd_eff[by_var[0][0]][2] / mean_eff[biggest][2]:.1f} times the return, and it
is not a trade-off: the better option is also **more absolute improvement**
({sd_eff[by_var[0][0]][1]:.0f}ms against {mean_eff[biggest][1]:.0f}ms) for **less
work** ({[ws for n, m, sd, w, ws in STAGES if n == by_var[0][0]][0]:.0f} weeks against
{[w for n, m, sd, w, ws in STAGES if n == biggest][0]:.0f}). The instinct does not
merely pick a worse option; it picks one that is worse on every axis at once.

Note that this is not a general claim that variance always beats mean. Look at
`{biggest}` on its own: halving its mean returns
{mean_eff[biggest][2]:.2f}ms per week and halving its variance returns
{sd_eff[biggest][2]:.2f}. For that stage the conventional lever is the better one.
**The variance lever wins where the variance is**, which is a different stage from
where the time is, and that is the whole point.

The bottom of the ranked table is worth a look as well. Several interventions return
under {1.0:.1f}ms per week, and two are indistinguishable from zero -- narrowing
stages so small and so steady that the system p99 does not move at all. None of them
is an obviously foolish choice; they are stages a reasonable person could nominate in
a planning meeting after looking at a flame graph.

The spread from the best option to the worst positive one is
{opts[0][3] / max(min(o[3] for o in opts if o[3] > 0.05), 0.01):.0f} to one. **That
ratio is the cost of choosing by intuition instead of by measurement**, and it is
larger than any efficiency gain the chosen work is likely to deliver.

Three things follow for practice.

**Rank by variance contribution, not by mean.** The mean tells you where the time
goes; the variance tells you where the tail comes from. A percentile target is a
statement about the tail, and the two rankings are not the same list.

**Consider narrowing as well as shrinking.** Caching a slow path, capping a length,
bounding a retry, or removing an occasional expensive branch all attack variance --
and they are frequently cheaper than making the common path faster, because the common
path is the one that has already been optimised. Whether narrowing beats shrinking is
per-stage, and the table answers it per-stage.

**Measure the counterfactual rather than attributing.** Every number in the two
measured tables came from re-running the pipeline with one stage changed. That is a
few lines of simulation over a distribution obtainable from tracing, and it answers
the question directly instead of inferring it from a decomposition that assumes
independence and additivity -- neither of which survives contact with a real system,
as ch:sd-async's queueing coupling and ch:sd-retrieval-agents's correlated fan-out
both showed.""")
```

Here is the same pipeline, with blame shared out two ways:

```
                 stage   share of mean   share of variance   rank by mean   rank by var
---------------------------------------------------------------------------------------
      gateway and auth            1.1%                0.0%              6             6
             retrieval           16.7%               58.6%              2             1
                rerank            5.6%                0.5%              3             3
       prompt assembly            1.9%                0.0%              5             5
            generation           72.2%               40.7%              1             2
   validate and format            2.5%                0.1%              4             4
```

**The two rankings swap their top two entries**
({{eq:tail-attribution-differs-from-mean}}). Generation is **72.2%** of the mean and
**40.7%** of the variance. Retrieval is **16.7%** of the mean and **58.6%** of the
variance. So the stage that takes the most time is not the stage that causes the most
wobble.

Now measure the what-if. First, halve one stage's mean:

```
   stage halved (mean)    new p99   p99 saved   weeks   ms per week
-------------------------------------------------------------------
      gateway and auth    1731.8m        3.4m     2.0          1.71
             retrieval    1523.3m      211.9m     6.0         35.31
                rerank    1715.5m       19.7m     3.0          6.57
       prompt assembly    1727.6m        7.6m     1.0          7.62
            generation    1569.7m      165.5m    14.0         11.82
   validate and format    1726.1m        9.1m     2.0          4.53
```

Next, halve one stage's standard deviation instead:

```
     stage halved (sd)    new p99   p99 saved   weeks   ms per week
-------------------------------------------------------------------
      gateway and auth    1735.6m       -0.4m     1.0         -0.37
             retrieval    1455.0m      280.2m     3.0         93.39
                rerank    1734.4m        0.8m     2.0          0.41
       prompt assembly    1734.5m        0.7m     1.0          0.66
            generation    1634.2m      101.0m    10.0         10.10
   validate and format    1735.8m       -0.6m     1.0         -0.56
```

The obvious target is halving generation's mean, the biggest number in the pipeline. It
gives **11.82ms** of p99 per week of work. Halving retrieval's standard deviation gives
**93.39ms** per week. That is **7.9×** the return, for a **bigger** total improvement
(**280ms** against **166ms**) and **less** work (**3** weeks against **14**). The natural
choice does not just pick a worse option. It picks one that is worse in every way at once.

But note that this is not a blanket rule in favour of variance work. On generation itself,
halving the mean gives **11.82** and halving the variance gives **10.10**. There, the usual
lever is better ({{eq:narrowing-competes-with-shrinking}}). **The variance lever wins where
the variance is**, and that is a different stage from where the time is.

## 10. Production Considerations

Never budget by adding up per-stage percentiles. Budget the system target. Then work out
limits for each stage by measuring absorbable growth against that target.

Publish absorbable growth instead of budget share. It is the number a team needs to know
whether a proposed change is affordable. And right now, nobody has it.

Wherever you stream answers, budget time-to-first-token separately from total latency.
They have different owners and different targets. By
{{eq:streaming-capacity-is-set-by-ttft}} they also have different effects on capacity.

Record each stage's latency *distribution*, not just a few percentiles. Everything in this
chapter needs the full distribution. A p50/p99 pair (the median and the slow 1-in-100) is
not enough to rebuild one.

Rank latency work by p99 milliseconds gained per engineering week, measured. Once you have
the distributions, the ranking takes an afternoon to produce. The gap between the best and
worst option is more than two orders of magnitude (over a hundred times).

Give every stage an owner who knows its absorbable growth. Require that number in any
design review that proposes adding work to that stage. The most common way to lose a
latency target is not a slowdown in an existing stage. It is adding a new stage. The
question "how much can this path absorb?" has an answer, but nobody looks it up, because it
has never been published.

Keep the what-if simulation in the code repository, next to the tests. It is a few dozen
lines and runs in seconds. Its value is that whoever proposes a change can re-run it
themselves, instead of asking the performance team. A model that lives in one person's
notebook gets used once. One that lives in the build gets used every time.

Treat "cap the occasional slow path" as a real latency fix, as important as any other. It
reduces variance, it is usually cheap, and planning driven by flame graphs never brings it
up.

Measure again after every change. The rankings depend on the current distribution, and the
change you just shipped has altered it.

## 11. Common Mistakes

**Adding per-stage p99s to get a system p99.** This over-provisions by the $\ell_1/\ell_2$
norm ratio of the stage standard deviations.

**Reporting stages as failing their budget when the system passes.** The budget is wrong,
not the stages.

**Reading budget share as spare room.** In this example the two differ by more than an
order of magnitude (a factor of ten).

**Optimising the widest bar on the flame graph.** Flame graphs show means. Percentile
targets ask about spread.

**Assuming variance work always beats mean work.** It depends on the stage, and
{{eq:narrowing-competes-with-shrinking}} decides.

**Budgeting total latency on a streaming surface.** This limits something users do not
feel.

## 12. Failure Modes

**Over-engineering driven by the budget.** Teams meet targets the system never needed.
Nobody sees the wasted effort, because everyone hit their number.

**Running out of room in the wrong stage.** A change uses up the little headroom
generation had, while the budget said it had the most. The system p99 gets worse, yet no
stage goes over its allocation.

**Attribution drift.** The variance ranking changes as the corpus, the prompt or the mix of
traffic shifts. Last quarter's speed-up plan now points at the wrong stage.

**Percentile-only telemetry.** *Telemetry* is the data a system reports about itself. If
the distributions are thrown away when the data is collected, every analysis in this
chapter becomes impossible afterwards. This is the most expensive failure on this list,
because you cannot undo it. The data you needed to diagnose the other failures was
discarded months before anyone needed it. Getting it back means waiting through a whole new
collection period.

**New-stage creep.** Each new stage adds its own variance to the sum under the square
root. So a series of additions, each too small to notice, moves the system p99 by an amount
nobody would have accepted in a single change.

**Coupled-stage surprise.** Batching or shared machines make stages comonotonic. The
estimates that assumed independence drift away from reality. Nobody notices, because the
estimates were never checked against measurements.

## 13. Alternatives

**Budget only at the system boundary.** No split between stages at all; teams coordinate
through one shared measurement. This is correct. It fails as an organisation, though, when
teams need their own target to work against.

**Comonotonic budgeting.** Assume the stages are perfectly linked, and budget on the sum of
p99s on purpose, as a safe upper bound. This makes sense for safety-critical paths, where
the rare coincidence must be survivable. Everywhere else it is wasteful.

**Latency targets on the mean.** (A target like this is often called an *SLO*, a service
level objective.) Mean targets are cheap and they add up cleanly. But they measure
something users do not directly feel. They are reasonable as a secondary signal.

**Deadline propagation instead of budgets.** Send the remaining time along with the
request, and let each stage adjust. For example, fetch fewer documents, or cap the length
of the answer. This replaces a fixed split with one that adapts. It handles the variance
problem by design, not by arithmetic.

**Speculative decoding and other throughput work.**
{{cite:leviathan2023speculative}} squeezes the generation distribution. Under
{{eq:narrowing-competes-with-shrinking}}, its value for percentile targets is bigger than
its headline average-throughput gain.

## 14. Evaluation

Report the over-provisioning factor — the sum of per-stage p99s divided by the measured
system p99 — as a standing metric. It tells you how wrong a per-stage budget would be, and
it changes as the pipeline changes.

Measure absorbable growth for each stage every quarter. It is the starting point for every
conversation about capacity and plans for latency.

Check the independence assumption. Compare the measured system p99 with the
"square, add, square-root" estimate. A large gap means the stages are linked. Understand
that link before you trust any of this analysis.

Show the per-week efficiency ranking next to any latency plan. Ask for a reason whenever
the plan does not follow it.

Where you stream, track TTFT and total latency as separate SLOs. Report the crossover
concurrency from {{ch:sd-async}} (the load at which streaming stops hiding the length)
next to them.

## 15. Advanced Concepts

The independence assumption carries most of the weight here, and it can fail in both
directions. Batching links the generation times of requests running at the same time. But
it does not link the stages of one request. Shared machines — a full network, a slowed-down
dependency — do link the stages of one request. They push the system toward the
comonotonic case, where adding p99s is actually right. **So the over-provisioning factor
depends on load.** It is largest when the system is healthy. It is smallest during
incidents, exactly when the budget matters most. A budget checked at low load is more wrong
than it looks.

{{eq:fanout-amplifies-the-tail}} from {{ch:sd-retrieval-agents}} asks the same question
for stages that run in parallel, and the two combine badly. A sequential pipeline adds
latencies, so tails tend to average out. A parallel fan-out waits for the *slowest* reply,
so tails grow. A pipeline with a fan-out stage contains a stage whose own distribution is
already "the maximum of several samples". That is heavy-tailed by its nature. It will top
the variance ranking even when its mean looks ordinary. **Fan-out stages are where the tail
lives.** The two chapters reach the same target from opposite sides.

There is a related subtlety about what "halving a stage" means when the stage is really a
*mixture* of two groups. Retrieval in the worked pipeline has high variance because it is
really two populations -- cache hits at a few milliseconds and cache misses at hundreds.
Its lognormal fit is a smooth stand-in for something *bimodal* (having two peaks). Fixes
act on those two groups differently. Raising the hit rate moves requests from the slow
group to the fast one. Speeding up the miss path moves the slow group closer. The first is
a variance cut. The second is closer to a mean cut. A model that treats the stage as one
lognormal cannot tell them apart. Where you know a stage has two peaks, fit the mixture and
work on each group separately. That gives a much better estimate. And the two groups can
usually already be told apart in your traces, by a flag the code sets.

The what-if method assumes a fix scales a distribution by a fixed factor. Real fixes do
not always do that. Adding a cache creates a mixture: a fast group plus the original group.
That is a completely different shape. It is usually better for p99 than squeezing the
whole distribution to get the same cut in the mean. So the measured table undersells
cache-like fixes. Modelling them as mixtures instead of scalings is worth the few extra
lines of code.

## 16. Connection to Previous Chapters

{{eq:variance-not-mean-drives-wait}} from {{ch:sd-async}} said that the *second moment* —
the spread — drives waiting. {{eq:tail-attribution-differs-from-mean}} says it also decides
where to spend engineering effort. That is the same fact turned into a plan of work.

{{eq:fanout-amplifies-the-tail}} from {{ch:sd-retrieval-agents}} points, from the other
side, at the very stages this chapter's ranking puts first.

{{eq:streaming-capacity-is-set-by-ttft}} decides which latency a budget should limit.

{{eq:three-properties-break-the-stack}} is why this part of the book exists. Ordinary
pipelines have tighter distributions, so the errors this chapter describes are small enough
to ignore there. They are not small here.

## 17. Exercises

1. Compute the $\ell_1/\ell_2$ over-provisioning factor for a pipeline of eight stages that
   all have the same standard deviation. Compare it with the listing's 1.27×.

2. Change the first listing so that two stages are positively correlated, with a
   coefficient of 0.7. How does the over-provisioning factor change?

3. Work out the condition in {{eq:narrowing-competes-with-shrinking}} using the $z_p$ for
   p999 instead of p99. Does narrowing become more or less attractive?

4. In the second listing, model a cache as a mixture instead of a scaling. How much does
   the measured payoff of retrieval work change?

5. Take a real trace, fit a distribution to each stage, and produce the per-week
   efficiency ranking for your own system. Does it match your team's current plan?

## 18. Interview Questions

1. Every service in our pipeline reports missing its latency budget, yet the end-to-end
   p99 is fine. Explain.

2. Why does adding up per-stage p99s overstate the system p99, and by roughly how much?

3. Our slowest stage is 72% of the mean latency. Should we optimise it?

4. When does making a stage steadier beat making it faster?

5. You have distributions for every stage and one engineer for a quarter. How do you decide
   what they work on?

6. A team wants to add a seventh stage with a 30ms mean. What do you need to know before
   you approve it, and where would that number come from?

## 19. Research Questions

1. How strongly linked are pipeline stages in real systems? How does the
   over-provisioning factor change with load?

2. Can you estimate absorbable growth live from production traces, without a simulation?
   How large would the error be?

3. What is the right basic unit for budgeting on streaming surfaces, where TTFT and total
   latency have different owners and different crossover behaviour?

4. Does deadline propagation beat fixed budgets on realistic workloads? What does it cost
   in complexity, and in the quality of answers when the system cuts corners?

## 20. Chapter Summary

Percentiles do not add. The sum of per-stage p99s is bigger than the system p99 by the
$\ell_1/\ell_2$ norm ratio of the stage standard deviations
({{eq:sum-of-tails-overprovisions}}). In the worked pipeline that is **1.27×**: the
per-stage p99s add to **2314ms**, against a true **1827ms**.

So budgeting by p99 share prepares for a coincidence. Under a 2200ms target, **all six
stages miss their allocation**, while the pipeline passes with **373ms** to spare. And
budget share is not spare room. The gateway can absorb **35.8×** its mean and generation
only **1.2×**, against allocations of 20.6ms and 1531ms
({{eq:absorbable-slack-is-not-budget-share}}).

A stage adds to the mean through its mean, and to the tail through its variance. Those two
rankings differ. Generation is **72.2%** of the mean and **40.7%** of the variance;
retrieval is **16.7%** and **58.6%** ({{eq:tail-attribution-differs-from-mean}}).

When measured, the obvious target gives **11.82ms** of p99 per engineering week, and the
best option gives **93.39ms** — **7.9×** as much, with a bigger improvement for less work.
But narrowing is not always better than shrinking. On generation itself the mean lever
wins, **11.82** against **10.10** ({{eq:narrowing-competes-with-shrinking}}).

Both results come from the same source, the one this whole part has been circling. A
pipeline built on models has wide per-stage distributions with long slow tails. Almost
every handy latency habit -- adding percentiles, reading a flame graph, budgeting by share
-- is a shortcut. It is accurate when distributions are tight and wrong when they are not.
None of those habits is foolish. They were correct for the systems they grew up on.

Carry forward: **budget the system, not the stages**, and **rank latency work by measured
milliseconds per week, not by the widest bar**.

## 21. Further Reading

- {{cite:pope2022inference}} — prefill versus decode (reading the input versus writing the
  output); why input length drives TTFT variance.
- {{cite:kwon2023pagedattention}} — continuous batching, which links stages together and
  moves the over-provisioning factor.
- {{cite:leviathan2023speculative}} — speculative decoding as a way to cut variance rather
  than just raise throughput.
