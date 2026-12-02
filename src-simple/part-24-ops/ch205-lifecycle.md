---
id: ops-lifecycle
number: 205
part: XXIV
tier: full
status: draft
requires: [semantic-failure-has-no-instrument, semantic-breaker-is-affordable,
           detection-time-sets-the-blast-radius, tail-attribution-differs-from-mean]
provides: [lifecycle-period-is-wait-not-work, period-destroys-attribution,
           rework-cost-is-set-by-detection-lateness, shift-to-shorter-return-not-earlier]
citations: [paleyes2020deployment, sculley2015, breck2017, cemri2025mast]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Split the *lifecycle* of an ML system into work and wait, and show which stages use up the
  calendar. The lifecycle is the full round of steps a change goes through, from planning it
  to watching it in production. *Work* is time someone spends actively doing something.
  *Wait* is time that passes while nobody is doing anything.
- Explain why the stages that take up the most elapsed time need almost no effort. You will
  also see why that makes them invisible to time-tracking, which only records effort.
- Work out how many changes are "in flight" at once from the time it takes to go round the
  loop (the *loop period*). You will also say why a long period destroys *attribution* — your
  ability to tell which change caused an effect — and does not just slow delivery down.
- Calculate a stage's true cost as the work it takes once, times the number of times you
  expect to visit it once *rework* is counted. Rework is work you have to redo because a
  problem sent you back.
- State the correction to the advice "shift left". What matters is not how early a check
  fires. What matters is how far back it sends the work.

## 2. Why This Matters

{{part:23}} finished making the system fast. This part is about running it over months. The
first thing to pin down is where the time actually goes. The answer decides what every later
chapter is trying to improve.

{{sec:9-practical-example}} follows one trip round a realistic lifecycle. It keeps effort and
elapsed time apart. It finds a **847-hour period of which 156 hours are work**. So work is
only **18%** of the calendar ({{eq:lifecycle-period-is-wait-not-work}}). In plain words: out
of roughly five weeks, people are busy for less than one. The three stages with the longest
waits are monitoring, canary and approval. Together they make up **89%** of the waiting but
only **12%** of the effort.

**Nobody is working during the stages that consume the calendar.** That is exactly why any
accounting based on where people spend their time cannot see them. It is also why a team told
to "ship faster" goes and improves the 18%.

The second half of the chapter is about rework, and it goes against a piece of standard
advice. Expected effort, once you include rework, is **2.25×** a single clean pass
({{eq:rework-cost-is-set-by-detection-lateness}}). That means you pay for more than two full
trips to get one done. Now suppose you move detection *earlier*, from canary into offline
evaluation. That changes the cost by **nothing**. Both checks send the work back to the same
expensive stage ({{eq:shift-to-shorter-return-not-earlier}}).

## 3. Prerequisites

You need {{eq:semantic-failure-has-no-instrument}} from {{ch:sd-architecture}}. It explains
why the stage `monitor and attribute` takes weeks: the signal it waits for does not exist
unless you build it. A *semantic* failure is one where the system runs fine but gives wrong
or worse answers, and no standard tool measures that by default.

{{eq:semantic-breaker-is-affordable}} from {{ch:sd-fault-tolerance}} put a price on the tool
that would shorten that wait. This chapter gives a second, separate reason to build it.

{{eq:detection-time-sets-the-blast-radius}} is the same quantity seen from the damage side.
Here it shows up from the effort side.

{{eq:tail-attribution-differs-from-mean}} from {{ch:sd-latency}} gives the method you will
use. Rank possible fixes by how much they actually change per unit of work. Do not rank them
by which number looks biggest.

## 4. Intuitive Explanation

Every diagram of the ML lifecycle is drawn as a circle: scope, build, evaluate, deploy,
monitor, then back to scope. Everyone nods. Then everyone thinks about it as if it were a
straight line, because a line is what you can put on a schedule.

The difference matters, and in a specific way. A line has a *length*. A loop has a
*period* — the time it takes to go all the way round once. If you want to ship more often,
you are not shortening a line. You are raising how often the loop turns. And how often a loop
turns is set by how long one full turn takes.

Now comes the part that sends effort in the wrong direction. Ask a team where their time goes
and they will answer honestly: building, iterating, preparing data. That is where they are
sitting. It is real work, and it is skilled work.

It is also only about a fifth of the calendar.

The rest is waiting. You wait for a review from someone whose calendar is full. You wait for
a *canary* — a small first release to a slice of real users — to collect enough traffic to
mean something statistically. You wait for a monitoring signal to move. Because that signal
measures something semantic (whether answers got worse), it takes weeks to move enough to be
believed. Nobody is working during any of this. That is exactly why it does not show up when
you ask people where their time goes.

So the natural fix is to make the work faster. And that natural fix is aimed at the smaller
number. It is like trying to get to school sooner by walking faster, when most of the trip is
spent standing at the bus stop.

A long period has a second effect that matters even more than speed. Say a change takes five
weeks to get round the loop, and your team wants to make three changes a week. Then at any
moment there are about fifteen changes in flight. Some are deployed, some are not yet, some
are in canary, some are being monitored. When a metric moves, which of the fifteen caused it?

**A long loop does not merely slow you down. It destroys your ability to attribute.**
To attribute means to say which change caused which effect. This is a stronger argument for
shortening the loop than speed is. It is also the argument that still holds up when someone
worried about risk joins the conversation.

The second half of the chapter is about what happens when things go wrong, which happens all
the time. A problem found in evaluation sends you back to building. A problem found in canary
sends you back even further. Every return means redoing everything in between. So a stage's
real cost is not what it takes once. It is what it takes once, times how many times you end
up there.

That leads to a surprising piece of accounting. In {{sec:9-practical-example}}, the build
stage uses **43%** of all effort, and its rework probability is *zero*. Nothing goes wrong
there. It is simply the place everything gets sent back to.

This brings us to advice everyone knows: "shift left", meaning find problems earlier in the
process. Here, it does not work. Moving defects from being caught in canary to being caught in
evaluation changes nothing, because evaluation also sends you back to build. You find the
problem sooner, and then you redo the same expensive work anyway.

What helps is finding problems at a stage whose *return trip* is short. The return trip is the
set of stages you must redo after a problem is found. Catching a data problem during data
preparation only costs you data preparation again. That is a different instruction from
"earlier". On a straight line the two mean the same thing. In a loop they come apart.

## 5. Formal Explanation

**Period.** Let stage $i$ need work $w_i$ (hours of effort) and wait $\tau_i$ (hours that pass
with nobody working). The period of one trip is

$$ P \;=\; \sum_i (w_i + \tau_i), \qquad \text{work share} \;=\; \frac{\sum_i w_i}{P} $$ (eq:lifecycle-period-is-wait-not-work)

In words: the period is all the work plus all the waiting, added up across every stage. The
work share is the fraction of that period that is actual effort.

Because $\tau_i$ is elapsed time with no effort spent, effort-based accounting cannot see it.
**Reducing $w_i$ reduces $P$ by at most the work share.** {{sec:9-practical-example}} measures
that share at 18%. So even if you made all the work vanish, the period would shrink by at most
18%.

You get through $8760/P$ trips per year (8760 is the number of hours in a year). Suppose
changes arrive at a rate $\lambda$, meaning so many new changes per hour. Then the number of
changes in flight is $\lambda P$. Now think about a defect (a bug). Say it is introduced at a
random moment within one period and is only noticed at the end of the next one. On average it
is then $1.5P$ old when you find it:

$$ \text{changes in flight} = \lambda P, \qquad \mathbb{E}[\text{defect age}] = 1.5P $$ (eq:period-destroys-attribution)

In plain words: the number of changes in flight is how fast changes arrive times how long each
one takes to get round. And a bug lives for about one and a half periods before you spot it.

**Attribution difficulty scales with $\lambda P$**, not with $P$ alone. So a fast-moving team
suffers more from a long period than a slow team does. More changes per week means more
suspects for every metric movement.

**Rework.** Model the lifecycle as a *Markov chain* over the stages. A Markov chain is a
process that moves between states, where the next step depends only on where you are now,
not on how you got there. At stage $i$ a problem is found with probability $p_i$. If so, it
sends the process back $b_i$ stages. Otherwise it moves forward. Let $v_i$ be the expected
number of visits to stage $i$ before you complete one clean pass. Total expected effort is

$$ W \;=\; \sum_i v_i w_i \;\ge\; \sum_i w_i $$ (eq:rework-cost-is-set-by-detection-lateness)

The inequality is strict whenever any $p_i > 0$. In words: if any stage can ever send you
back, your total effort is more than one clean pass. The visit counts are the solution of a
set of linear equations fixed by the $(p_i, b_i)$ pairs. The key point is this: $v_i$ depends
on the rework numbers of stages **downstream** of $i$, that is, stages that come after it. So
a stage's cost is set by what happens after it, not by the stage itself.

The expected rework caused by detection at stage $i$ is

$$ R_i \;=\; p_i \sum_{j=i-b_i}^{i} w_j $$

This splits into two parts: a detection rate (how often a problem is found there) and a
**return-trip cost** (the work you redo when it is). Two checks with the same $p_i$ but
different $b_i$ cost different amounts. Two checks with the same $b_i$ that land on different
stages also cost different amounts, because the work being redone adds up differently.

## 6. Mathematical Foundation

The correction to "shift left" follows directly from that split into rate and return-trip cost.

Suppose you move a defect from being detected at stage $i$ to being detected at an earlier
stage $k < i$ (stage k comes before stage i). The expected rework changes from $p\sum_{j=i-b_i}^{i} w_j$ to
$p\sum_{j=k-b_k}^{k} w_j$. The move helps only if

$$ \sum_{j=k-b_k}^{k} w_j \;<\; \sum_{j=i-b_i}^{i} w_j $$ (eq:shift-to-shorter-return-not-earlier)

**This is a statement about return-trip cost, not about position.** In plain words: catching
something earlier helps if, and only if, the earlier check sends you back to something cheaper.
In a lifecycle where several checks all send you back to the same expensive stage, it does not.

{{sec:9-practical-example}} measures exactly that unhelpful case. Offline evaluation sends you
back 2 stages, which costs 72 hours. Canary sends you back 4 stages, which costs 79 hours.
These are nearly the same, because both land on `build and iterate`, which dominates the sum.
Shifting defects between them is worth **nothing** (1.03× and 0.99×, meaning 3% worse and 1%
better — noise).

The stages worth shifting *to* are those with $b_i = 0$. They redo only themselves. Redoing
data preparation costs 36 hours, against the 108 hours of going back to build. Moving defects
to data preparation is worth **23%** of total effort.

There is a second-order effect worth noting. Raising $p_k$ at an early stage raises $v_k$,
the number of visits to that stage. If $w_k$ is large, that partly cancels out the gain. That
is why moving defects into offline evaluation does not help, even before you look at the
return trip: evaluation is already visited many times. **The fix must meet both conditions:
a short return trip and a low cost for the stage itself.**

## 7. Internal Mechanics

**Why `monitor and attribute` waits weeks.** The signal it waits for is a semantic error
rate — how often answers are wrong in meaning. {{ch:sd-fault-tolerance}} showed that the time
to detect a change grows with one over the square of the size of the effect. So a problem
half as big takes four times as long to see. A regression that is not huge takes weeks to
tell apart from random noise at normal sampling rates. **The wait is a statistical property
of the measurement, not a queue.** That is why making it a priority does not speed it up. The
fix is a better measuring tool, not more urgency.

**Why the canary wait cannot be cut, for the same reason.** Getting statistical significance
on a semantic signal needs samples. Samples arrive only as fast as traffic does.
{{ch:sd-fault-tolerance}}'s arithmetic applies unchanged, and {{ch:ops-deployment}} covers how
to size the canary window against the *blast radius* — how many users a bad change can hurt.

**Why approval waits follow the calendar.** They depend on whether a person is free, not on
anything about the work itself. That makes approval the one long wait that responds to a
change of policy rather than a change of engineering. If you pre-approve a class of low-risk
changes, the wait disappears completely for that class. {{sec:9-practical-example}} values
that at 94 hours.

**Where {{cite:sculley2015}}'s debt fits.** *Technical debt* is the extra cost you pay later
for shortcuts taken earlier. Configuration debt, glue code and "pipeline jungles" (tangled
data pipelines) all raise $w_i$ for the build and data stages. Those are the stages with the
most visits. So technical debt is not just a tax on each visit. It is a tax multiplied by the
rework factor, which {{sec:9-practical-example}} puts at **2.25×**. That multiplication is why
debt in a pipeline with lots of rework grows faster than the same debt somewhere else.

**Why the two listings disagree about the rework factor.** The first listing's period counts
one trip. The second finds expected effort is 2.08 times a clean pass. These fit together and
measure different things. The period is calendar time for one trip that gets all the way
through. The rework factor is effort across all trips, including the ones that send you back.
A team that plans on the period alone will put in too few people, by roughly the rework
factor. A team that plans on effort alone will promise a date the loop cannot hit. **Both
numbers are needed and they answer different questions.** That is why schedules built from
only one of them are reliably wrong, always in the same direction.

**Why the obstacles are spread out.** {{cite:paleyes2020deployment}} surveyed case studies
and found practitioners hitting problems at every stage, not at one. That is the descriptive
version of this chapter's tables. A model of the lifecycle with a single bottleneck points to
the wrong fix, and the evidence has never supported one.

**{{cite:breck2017}}'s rubric as a way to shorten return trips.** That rubric is a checklist of
production-readiness tests. Tests that run early — data schema checks, feature distribution
checks, model staleness checks — are exactly checks with $b_i = 0$ or a small value. Read
through {{eq:shift-to-shorter-return-not-earlier}}, the rubric's value is not that it catches
problems. Its value is *where* it catches them.

## 8. Implementation

The first listing separates work from wait and puts a price on each possible fix.

```python {tier=A name=ea1}
"""The lifecycle is a loop, and the loop's period is what determines throughput.

Diagrams of the ML lifecycle are drawn as a cycle and reasoned about as a line: scope,
build, deploy, monitor, repeat. That framing makes the natural optimisation "make each
stage faster", which is what a team does when it is told to ship more often.

But a loop's throughput is set by its PERIOD -- the time to get all the way round -- and
the period is dominated by whichever stage has the longest wait, not the longest work
(eq:lifecycle-period-is-wait-not-work).

This listing separates work from wait across the lifecycle and finds that the stages
consuming the most calendar time are not the ones consuming the most effort.
"""
# (stage, engineer-hours of work, calendar hours of wait, who waits on whom)
STAGES = [
    ("scope and design",       22.0,    4.0,  "nobody"),
    ("data preparation",       36.0,   12.0,  "access approvals"),
    ("build and iterate",      58.0,    2.0,  "nobody"),
    ("offline evaluation",     14.0,   30.0,  "eval-set labelling"),
    ("review and approval",     3.0,  110.0,  "a person with a calendar"),
    ("deploy to staging",       6.0,    9.0,  "environment queue"),
    ("shadow and canary",       4.0,  168.0,  "statistical significance"),
    ("full rollout",            2.0,   16.0,  "staged ramp"),
    ("monitor and attribute",  11.0,  340.0,  "a signal that takes weeks"),
]

total_work = sum(s[1] for s in STAGES)
total_wait = sum(s[2] for s in STAGES)
period = total_work + total_wait

print("One trip round the lifecycle, separating effort from elapsed time.")
print()
print(f"{'stage':>24}{'work hrs':>11}{'wait hrs':>11}{'elapsed':>10}"
      f"{'work share':>13}{'wait share':>13}")
print("-" * 84)
tab = {}
for name, work, wait, why in STAGES:
    tab[name] = (work, wait, work + wait)
    print(f"{name:>24}{work:>11.0f}{wait:>11.0f}{work + wait:>10.0f}"
          f"{work / total_work:>13.0%}{wait / total_wait:>13.0%}")
print("-" * 84)
print(f"{'TOTAL':>24}{total_work:>11.0f}{total_wait:>11.0f}{period:>10.0f}")
print()
print(f"period: {period:.0f} hours = {period / 24.0:.1f} days")
print(f"work is {total_work / period:.0%} of it")

print()
print()
print("Ranked by calendar time, which is what sets how often you can go round.")
print()
order = sorted(STAGES, key=lambda s: -(s[2]))
print(f"{'rank':>6}{'stage':>24}{'wait hrs':>11}{'share of wait':>16}"
      f"{'waiting on':>28}")
print("-" * 86)
for i, (name, work, wait, why) in enumerate(order, 1):
    print(f"{i:>6}{name:>24}{wait:>11.0f}{wait / total_wait:>16.0%}{why:>28}")

print()
print()
print("What halving each stage's WORK buys, against halving its WAIT.")
print()
print(f"{'stage':>24}{'halve work':>13}{'halve wait':>13}"
      f"{'wait is worth':>16}")
print("-" * 68)
lever = {}
for name, work, wait, why in STAGES:
    w_gain = work / 2.0
    t_gain = wait / 2.0
    lever[name] = (w_gain, t_gain)
    ratio = (t_gain / w_gain) if w_gain > 0 else float("inf")
    print(f"{name:>24}{w_gain:>12.0f}h{t_gain:>12.0f}h"
          f"{ratio:>15.1f}x")

print()
print()
print("The three biggest interventions, priced against each other.")
print()
INTERVENTIONS = [
    ("hire another engineer (work -25%)",      "work", 0.25),
    ("automate the build pipeline (work -40%)", "work", 0.40),
    ("pre-approve low-risk changes",           "approval", 0.85),
    ("shrink the canary window",               "canary", 0.60),
    ("faster attribution signal",              "monitor", 0.70),
]
print(f"{'intervention':>36}{'hours saved':>14}{'new period':>13}"
      f"{'trips per year':>17}")
print("-" * 82)
base_trips = 365.0 * 24.0 / period
res = {}
for label, kind, frac in INTERVENTIONS:
    saved = 0.0
    if kind == "work":
        saved = total_work * frac
    elif kind == "approval":
        saved = tab["review and approval"][1] * frac
    elif kind == "canary":
        saved = tab["shadow and canary"][1] * frac
    elif kind == "monitor":
        saved = tab["monitor and attribute"][1] * frac
    newp = period - saved
    res[label] = (saved, newp, 365.0 * 24.0 / newp)
    print(f"{label:>36}{saved:>14.0f}{newp:>13.0f}{365.0 * 24.0 / newp:>17.1f}")
print()
print(f"baseline: {base_trips:.1f} trips per year")

print()
print()
print("And what the period costs, because a slow loop is not merely slow.")
print("A regression discovered on trip N was introduced on trip N-1.")
print()
print(f"{'period days':>13}{'trips/year':>12}{'mean age of a live bug':>25}"
      f"{'changes in flight':>19}")
print("-" * 72)
CHANGE_RATE = 3.0        # changes a team wants to make per week
age = {}
for p_days in (period / 24.0, 21.0, 14.0, 7.0, 3.0):
    trips = 365.0 / p_days
    mean_age = p_days / 2.0 + p_days     # half a period to introduce, one to detect
    inflight = CHANGE_RATE * p_days / 7.0
    age[round(p_days, 1)] = (trips, mean_age, inflight)
    print(f"{p_days:>13.1f}{trips:>12.1f}{mean_age:>25.1f}{inflight:>19.1f}")

print(f"""
The work-versus-wait split is the first thing to look at, and it is stark. Of a
{period:.0f}-hour lifecycle period, **{total_work:.0f} hours are work and
{total_wait:.0f} hours are waiting** -- work is
{total_work / period:.0%} of the elapsed time
(eq:lifecycle-period-is-wait-not-work).

That number is why the natural optimisation misfires. A team told to ship faster
optimises what it can see itself doing: building, iterating, writing code. Those stages
are real effort and they are {total_work / period:.0%} of the calendar.

The ranked table shows where the calendar actually goes.
`{order[0][0]}` is {order[0][2] / total_wait:.0%} of all waiting,
`{order[1][0]}` is {order[1][2] / total_wait:.0%}, and
`{order[2][0]}` is {order[2][2] / total_wait:.0%}. Together those three are
{(order[0][2] + order[1][2] + order[2][2]) / total_wait:.0%} of the wait and
{(order[0][1] + order[1][1] + order[2][1]) / total_work:.0%} of the work.

**The stages that consume the calendar consume almost none of the effort**, which is
exactly why they are invisible in any accounting based on where people spend their time.
Nobody is working during them. That is the point.

The lever table prices the two kinds of intervention per stage. For
`{order[0][0]}`, halving the wait saves {lever[order[0][0]][1]:.0f} hours against
{lever[order[0][0]][0]:.0f} for halving the work --
{lever[order[0][0]][1] / max(lever[order[0][0]][0], 0.01):.0f} times more.

The intervention table makes the comparison concrete against realistic options. Hiring
an engineer and cutting total work by a quarter saves
{res['hire another engineer (work -25%)'][0]:.0f} hours and takes the loop from
{base_trips:.1f} to {res['hire another engineer (work -25%)'][2]:.1f} trips a year.
Pre-approving low-risk changes saves
{res['pre-approve low-risk changes'][0]:.0f} hours and reaches
{res['pre-approve low-risk changes'][2]:.1f}. A faster attribution signal saves
{res['faster attribution signal'][0]:.0f} and reaches
{res['faster attribution signal'][2]:.1f}.

**The two best interventions are a policy change and a measurement change**, and neither
is engineering capacity. That is an uncomfortable result for a team whose instinct under
schedule pressure is to add people, and it is the practical form of
cite:paleyes2020deployment's finding that the obstacles are distributed across the whole
workflow rather than concentrated in modelling.

The last table is why the period matters beyond throughput. A regression introduced on
one trip is detected on the next, so **the mean age of a live defect is about one and a
half periods** -- {age[round(period / 24.0, 1)][1]:.0f} days at the baseline. And with a
team wanting {CHANGE_RATE:.0f} changes a week, {age[round(period / 24.0, 1)][2]:.0f}
changes are in flight simultaneously at any moment.

That second number is the one that compounds. Changes in flight are changes whose
effects overlap, and ch:sd-routing-caching's attribution problem arrives here: when a
metric moves and eleven changes are outstanding, **the period has destroyed your ability
to attribute** -- not merely slowed you down.

Cutting the period from {period / 24.0:.0f} days to {7.0:.0f} takes changes in flight
from {age[round(period / 24.0, 1)][2]:.0f} to {age[7.0][2]:.0f} and mean defect age from
{age[round(period / 24.0, 1)][1]:.0f} days to {age[7.0][1]:.0f}. **A short loop is a
diagnostic instrument**, and that is the argument for shortening it that survives when
someone asks why shipping faster is worth the risk.""")
```

## 9. Practical Example

Here is one trip round the lifecycle:

```
                   stage   work hrs   wait hrs   elapsed   work share   wait share
------------------------------------------------------------------------------------
        scope and design         22          4        26          14%           1%
        data preparation         36         12        48          23%           2%
       build and iterate         58          2        60          37%           0%
      offline evaluation         14         30        44           9%           4%
     review and approval          3        110       113           2%          16%
       deploy to staging          6          9        15           4%           1%
       shadow and canary          4        168       172           3%          24%
            full rollout          2         16        18           1%           2%
   monitor and attribute         11        340       351           7%          49%
------------------------------------------------------------------------------------
                   TOTAL        156        691       847
```

**A 847-hour period of which work is 18%**
({{eq:lifecycle-period-is-wait-not-work}}). 847 hours is about 35 days. Here are the stages
ranked by wait:

```
  rank                   stage   wait hrs   share of wait                  waiting on
--------------------------------------------------------------------------------------
     1   monitor and attribute        340             49%   a signal that takes weeks
     2       shadow and canary        168             24%    statistical significance
     3     review and approval        110             16%    a person with a calendar
```

Those three are **89%** of the waiting and **12%** of the effort. Nobody is working
during them.

Here are the possible fixes, each with a price:

```
                        intervention   hours saved   new period   trips per year
----------------------------------------------------------------------------------
   hire another engineer (work -25%)            39          808             10.8
automate the build pipeline (work -40%)            62          785             11.2
        pre-approve low-risk changes            94          754             11.6
            shrink the canary window           101          746             11.7
           faster attribution signal           238          609             14.4
```

**A faster attribution signal beats hiring an engineer by six times.** It saves 238 hours
against 39. The two best fixes are a policy change and a measurement change, not more
engineering staff.

```mermaid {#fig:period caption="The lifecycle is a loop whose period is dominated by waiting. Effort-based accounting sees only the work, which is 18% of the calendar, so the natural optimisation is aimed at the smaller term."}
flowchart LR
  A["work: 156h<br/>18% of period"] --> C["period 847h"]
  B["wait: 691h<br/>82% of period"] --> C
  B --> D["monitor 340h<br/>canary 168h<br/>approval 110h"]
  C --> E["10.3 trips/year"]
  C --> F["15 changes in flight"]
```

And here is what the period costs beyond speed:

```
  period days  trips/year   mean age of a live bug  changes in flight
------------------------------------------------------------------------
         35.3        10.3                     52.9               15.1
         21.0        17.4                     31.5                9.0
         14.0        26.1                     21.0                6.0
          7.0        52.1                     10.5                3.0
          3.0       121.7                      4.5                1.3
```

At the baseline, **15 changes are in flight at the same time**, and a live defect is
**53 days old** on average ({{eq:period-destroys-attribution}}). When a metric moves,
fifteen candidates moved with it. Think of fifteen people in a room when a vase breaks.
Finding who did it is far harder than with one. **A short loop is a diagnostic instrument:**
it helps you find causes, not only ship faster.

The second listing turns to rework.

```python {tier=A name=ea2}
"""Rework is where the effort goes, and it is priced by how late you find things.

The previous listing counted one trip round the lifecycle. Real projects do not make one
trip: a problem found in evaluation sends you back to building, a problem found in
canary sends you back further, and each return re-does everything in between.

So a stage's true cost is its per-visit cost times how many times it is VISITED, and
the visit count is driven by the rework probabilities of every stage downstream of it
(eq:rework-cost-is-set-by-detection-lateness).

This listing computes the expected visits and finds that the cheapest change to make is
not doing less work -- it is finding problems earlier.
"""
# (stage, work hours per visit, P(a problem is found here), how far back it sends you)
STAGES = [
    ("scope and design",       22.0, 0.00, 0),
    ("data preparation",       36.0, 0.10, 0),
    ("build and iterate",      58.0, 0.00, 0),
    ("offline evaluation",     14.0, 0.34, 1),   # back to build
    ("review and approval",     3.0, 0.12, 2),   # back to build
    ("shadow and canary",       4.0, 0.22, 3),   # back to build
    ("full rollout",            2.0, 0.05, 6),   # back to scope
    ("monitor and attribute",  11.0, 0.18, 7),   # back to scope
]
N = len(STAGES)
NAMES = [s[0] for s in STAGES]


def expected_visits(stages, trials=200000, seed=20260829):
    """Simulate trips until one completes without rework; count stage visits."""
    import random
    rng = random.Random(seed)
    visits = [0.0] * N
    completed = 0
    runs = 0
    while completed < trials:
        i = 0
        guard = 0
        while i < N and guard < 500:
            visits[i] += 1
            name, work, p_fail, back = stages[i]
            if p_fail > 0 and rng.random() < p_fail:
                i = max(0, i - back)
            else:
                i += 1
            guard += 1
        completed += 1
        runs += 1
    return [v / runs for v in visits]


vis = expected_visits(STAGES)
print("Expected visits to each stage before one clean pass, and what that")
print("does to effort.")
print()
print(f"{'stage':>24}{'work/visit':>12}{'P(rework)':>12}{'visits':>9}"
      f"{'total work':>13}{'share':>9}")
print("-" * 80)
tot = sum(vis[i] * STAGES[i][1] for i in range(N))
naive = sum(s[1] for s in STAGES)
tab = {}
for i, (name, work, p, back) in enumerate(STAGES):
    tw = vis[i] * work
    tab[name] = (work, p, vis[i], tw)
    print(f"{name:>24}{work:>12.0f}{p:>12.0%}{vis[i]:>9.2f}"
          f"{tw:>13.0f}{tw / tot:>9.0%}")
print("-" * 80)
print(f"{'TOTAL':>24}{naive:>12.0f}{'':>12}{'':>9}{tot:>13.0f}")
print()
print(f"one clean pass would be {naive:.0f} hours; expected is {tot:.0f} "
      f"({tot / naive:.2f}x)")

print()
print()
print("Where the rework comes FROM, as opposed to where it is paid.")
print("A stage that detects a problem sends the work back; the cost lands upstream.")
print()
print(f"{'detected at':>24}{'P':>7}{'sends back':>12}{'stages re-done':>17}"
      f"{'hours re-done':>16}")
print("-" * 78)
cause = {}
for i, (name, work, p, back) in enumerate(STAGES):
    if p == 0:
        continue
    start = max(0, i - back)
    redone = sum(STAGES[j][1] for j in range(start, i + 1))
    cause[name] = (p, back, i - start + 1, redone, p * redone)
    print(f"{name:>24}{p:>7.0%}{back:>12}{i - start + 1:>17}{redone:>16.0f}")

print()
print()
print("Expected rework cost per trip, by where the problem is detected.")
print("This is P(detected here) times what has to be re-done.")
print()
order = sorted(cause, key=lambda k: -cause[k][4])
print(f"{'rank':>6}{'detected at':>24}{'expected rework hrs':>22}"
      f"{'share of rework':>18}")
print("-" * 72)
tot_rework = sum(cause[k][4] for k in cause)
for i, k in enumerate(order, 1):
    print(f"{i:>6}{k:>24}{cause[k][4]:>22.1f}{cause[k][4] / tot_rework:>18.0%}")

print()
print()
print("What moving detection EARLIER buys. Same total defect rate, discovered")
print("sooner -- so the same problems cost less because less is re-done.")
print()
SHIFTS = [
    ("as built",                                 {}),
    ("canary defects moved to eval",             {"shadow and canary": 0.11,
                                                  "offline evaluation": 0.45}),
    ("monitor defects moved to canary",          {"monitor and attribute": 0.09,
                                                  "shadow and canary": 0.31}),
    ("eval defects moved to data preparation",   {"offline evaluation": 0.19,
                                                  "data preparation": 0.25}),
    ("all defects moved to data preparation",    {"offline evaluation": 0.10,
                                                  "shadow and canary": 0.06,
                                                  "monitor and attribute": 0.05,
                                                  "data preparation": 0.53}),
]
print(f"{'scenario':>42}{'sends back':>12}{'expected hrs':>14}"
      f"{'vs as-built':>14}")
print("-" * 82)
shifted = {}
for label, changes in SHIFTS:
    st = []
    for name, work, p, back in STAGES:
        st.append((name, work, changes.get(name, p), back))
    v = expected_visits(st, trials=60000)
    t = sum(v[i] * st[i][1] for i in range(N))
    shifted[label] = t
    moved_to = ("-" if not changes else
                max(changes, key=lambda k: changes[k] -
                    dict((n, p) for n, w, p, b in STAGES)[k]))
    back_of = dict((n, b) for n, w, p, b in STAGES)
    print(f"{label:>42}{(str(back_of[moved_to]) if moved_to != '-' else '-'):>12}"
          f"{t:>14.0f}{t / shifted['as built']:>13.2f}x")

print()
print()
print("And what reducing the defect rate buys instead, for comparison.")
print()
print(f"{'defect rates scaled by':>26}{'expected hrs':>15}{'vs as-built':>14}")
print("-" * 56)
scaled = {}
for f in (1.0, 0.8, 0.6, 0.4, 0.2):
    st = [(n, w, p * f, b) for n, w, p, b in STAGES]
    v = expected_visits(st, trials=60000)
    t = sum(v[i] * st[i][1] for i in range(N))
    scaled[f] = t
    print(f"{f:>26.1f}{t:>15.0f}{t / scaled[1.0]:>13.2f}x")

print(f"""
The visits table is the correction to any plan built on a single pass. One clean trip
through this lifecycle is {naive:.0f} hours of work. The expected cost, accounting for
rework, is **{tot:.0f} hours -- {tot / naive:.2f} times more**
(eq:rework-cost-is-set-by-detection-lateness).

Look at where that lands. `build and iterate` costs {tab['build and iterate'][0]:.0f}
hours per visit and is visited {tab['build and iterate'][2]:.2f} times, so it consumes
{tab['build and iterate'][3]:.0f} hours -- {tab['build and iterate'][3] / tot:.0%} of
total effort.

**And it has a rework probability of zero.** Nothing goes wrong in the build stage; it is
simply where everything gets sent back to. A stage's cost is determined by what happens
*downstream* of it, which means the team spending most of its time there is not the team
causing the expense.

The cause table separates the two. `{order[0]}` detects
{cause[order[0]][0]:.0%} of problems and sends work back {cause[order[0]][1]} stages,
re-doing {cause[order[0]][3]:.0f} hours each time.
`{order[1]}` detects {cause[order[1]][0]:.0%} and re-does
{cause[order[1]][3]:.0f}.

Ranked by expected rework, `{order[0]}` is {cause[order[0]][4] / tot_rework:.0%} of it
and `{order[1]}` is {cause[order[1]][4] / tot_rework:.0%}.

**The expensive detector is not the one that finds the most problems.** It is the one
that finds them furthest from where they were introduced, and the two rank differently.

The shift table is where the standard advice fails, and the failure is instructive.

"Shift left" says find problems earlier. Moving half the canary-detected defects into
offline evaluation does exactly that -- same problems, found three stages sooner -- and
expected effort goes from {shifted['as built']:.0f} hours to
{shifted['canary defects moved to eval']:.0f}. **It got slightly worse.**

Moving monitor-detected defects into canary reaches
{shifted['monitor defects moved to canary']:.0f}, essentially unchanged.

The reason is in the middle column. Offline evaluation sends work back
{1} stage and canary sends it back {3}, but both land on `build and iterate` -- so both
re-do the expensive thing. **Detecting earlier did not shorten the return trip**, and
the return trip is the cost.

Now look at the rows that do work. Moving evaluation-detected defects into data
preparation reaches {shifted['eval defects moved to data preparation']:.0f} hours, and
moving as many as possible there reaches
{shifted['all defects moved to data preparation']:.0f} --
{shifted['all defects moved to data preparation'] / shifted['as built']:.2f} times
as-built.

Data preparation sends work back **{0}** stages. It re-does only itself.

**So the rule is not "detect earlier". It is "detect at a stage that sends work back
less far"** (eq:rework-cost-is-set-by-detection-lateness), and those are different
instructions that happen to coincide in a linear process and come apart in a looping
one.

Practically, that redirects the effort. Building a better offline evaluation set catches
problems sooner and still sends you back to rebuild the model. Building better data
validation catches a different class of problem at a stage that costs
{[w for n, w, p, b in STAGES if n == 'data preparation'][0]:.0f} hours to redo rather
than {sum(w for n, w, p, b in STAGES[1:4]):.0f}. The second is worth more per defect
caught, and it is a smaller piece of work.

The comparison table prices the alternative of simply making fewer mistakes. Cutting
every defect rate to {0.6:.0%} of current reaches {scaled[0.6]:.0f} hours and
{0.4:.0%} reaches {scaled[0.4]:.0f}.

So a substantial across-the-board quality improvement is worth
{1 - scaled[0.6] / scaled[1.0]:.0%}, and relocating detection to a zero-return-trip
stage is worth {1 - shifted['all defects moved to data preparation'] / shifted['as built']:.0%}.
**They are comparable**, and only one of them is a bounded engineering task.

This composes with the previous listing in a way worth stating. There, the period was
dominated by waiting, and the longest wait was `monitor and attribute`. Here that same
stage re-does {cause['monitor and attribute'][3]:.0f} hours per defect --
the most of any detector -- because it is furthest from the cause.

**Late detection costs calendar time and effort simultaneously**, and
ch:sd-fault-tolerance already priced the instrument that moves it: a sampled semantic
monitor at {0.005:.1%} of traffic, detecting in hours rather than weeks. This listing
is the second argument for it. The monitor is cheaper than the damage it prevents, and
it is also cheaper than the rework -- and the rework case is easier to make to a team
that has not yet had the incident.""")
```

```
                   stage  work/visit   P(rework)   visits   total work    share
--------------------------------------------------------------------------------
        scope and design          22          0%     1.22           27       8%
        data preparation          36         10%     2.75           99      29%
       build and iterate          58          0%     2.48          144      43%
      offline evaluation          14         34%     2.84           40      12%
     review and approval           3         12%     1.87            6       2%
       shadow and canary           4         22%     1.65            7       2%
            full rollout           2          5%     1.28            3       1%
   monitor and attribute          11         18%     1.22           13       4%
```

One clean pass is 150 hours. The expected total is **312 — 2.08×**
({{eq:rework-cost-is-set-by-detection-lateness}}). In plain words: on average you do the
whole job about twice to get it done once. `build and iterate` is **43%** of effort with a
rework probability of **zero**. Nothing goes wrong there. It is where everything is sent back
to.

```
             detected at      P  sends back   stages re-done   hours re-done
------------------------------------------------------------------------------
        data preparation    10%           0                1              36
      offline evaluation    34%           1                2              72
     review and approval    12%           2                3              75
       shadow and canary    22%           3                4              79
            full rollout     5%           6                7             139
   monitor and attribute    18%           7                8             150
```

Look at the middle rows. Evaluation sends back 72 hours of work, and canary sends back 79.
They are **nearly identical**, because both land on the same expensive stage.

That is why shifting left does nothing here:

```
                                  scenario  sends back  expected hrs   vs as-built
----------------------------------------------------------------------------------
                                  as built           -           312         1.00x
              canary defects moved to eval           1           320         1.03x
           monitor defects moved to canary           3           308         0.99x
    eval defects moved to data preparation           0           285         0.91x
     all defects moved to data preparation           0           239         0.77x
```

**Detecting three stages earlier is worth nothing. Detecting at a stage that sends you back
zero stages is worth 23%** ({{eq:shift-to-shorter-return-not-earlier}}). The rule is not
"earlier". It is "shorter return trip". On a straight line the two are the same. In a loop
they come apart.

For comparison, here is a general quality improvement across the board:

```
    defect rates scaled by   expected hrs   vs as-built
--------------------------------------------------------
                       0.6            224         0.72x
                       0.4            194         0.62x
```

Cutting every defect rate to 60% of its value is worth **28%**. Moving where detection
happens is worth **23%**. **The two are comparable, and only one of them is a bounded
engineering task.** "Make everything 40% less buggy" has no clear finish line. "Add these
checks at data preparation" does.

## 10. Production Considerations

Measure wait separately from work. Most time-tracking records only effort. Effort is 18% of
the calendar, and it is the part least worth improving.

Rank fixes by hours removed from the *period*, not by effort saved. The two rankings differ.
The period ranking puts a measurement change and a policy change above hiring.

Count changes in flight and publish the number. It is $\lambda P$. It predicts how hard
attribution will be. It also makes the case for shortening the loop in terms that a cautious,
risk-focused reviewer will accept.

Group your checks by return-trip cost, not by how early they run. A check that sends you back
to an expensive stage is expensive, wherever it sits.

Invest in checks with a zero return trip: data validation, schema checks, *contract tests*
(tests that confirm two parts of a system still agree on the shape of the data they swap).
{{cite:breck2017}}'s rubric is mostly a list of these. Its value is where it catches things,
not that it catches them.

Pre-approve a class of low-risk changes. Approval is the only long wait that responds to
policy rather than engineering. It is worth 94 hours in the worked example.

Build the semantic monitor. It is the biggest single fix for the period, and
{{ch:sd-fault-tolerance}} showed it is affordable. This chapter is the second, separate
argument for it.

## 11. Common Mistakes

**Improving the work.** It is 18% of the calendar. It is also the only part anyone can see
themselves doing, which is why it grabs all the attention.

**Adding people to shorten a loop that is mostly waiting.** New people shorten the smaller
term.

**Reading "shift left" as "detect earlier".** Read it as "shorten the return trip". The two
are different.

**Costing a stage by what it takes once.** Multiply by the expected number of visits.

**Blaming the stage that uses the most effort.** Its cost is caused downstream, by the checks
that keep sending work back to it.

**Treating a statistical wait as a queue.** Making something a priority does not shorten a
significance test. Escalating it produces frustration, not samples. The only levers are a
higher sample rate, a bigger effect to detect, or a different statistic.

## 12. Failure Modes

**Attribution collapse.** So many changes are in flight that no metric movement can be
pinned on one. Every regression turns into a *bisect* — a slow search, halving the
candidates each time — over weeks of history.

**Rework spiral.** A stage with lots of rework raises the visit count on an expensive stage
before it. That raises the cost of every later defect and makes the period even longer.

**Invisible approval debt.** The approval wait grows as the organisation grows. It never
shows up in any engineering metric. So the period gets longer and nobody can say why.

**Shift-left theatre.** Effort goes into moving detection earlier with no change in the return
trip. The process looks better on paper and costs exactly the same.

**Monitoring that never concludes.** The semantic signal is too weak to ever reach
significance. So `monitor and attribute` never finishes. Changes pile up without end, and the
loop turns into a queue nobody empties.

**Serial-wait creep.** A stage that used to run alongside others becomes a blocker after a
reorganisation. The team's pace collapses, even though no stage got longer on its own.

## 13. Alternatives

**Ship less often, on purpose.** This cuts the number of changes in flight per unit of time.
It is sometimes the right call, especially where the return trip is long and attribution
matters more than pace. It is the honest response to a period that cannot be shortened. And
it is strictly better than shipping fast into a loop that cannot tell you what happened.

**Batch changes into releases.** You give up fine-grained attribution in exchange for fewer
trips. This is the opposite of what this chapter recommends. It can still be defended when
the period truly cannot be shortened. Fewer, larger trips at least make the set of suspects
clear, instead of a constant stream.

**Feature flags to separate deploy from release.** A *feature flag* is a switch in the code
that turns a feature on or off without a new deploy. It shortens the deploy part of the
period without touching the monitoring part, so it attacks the smaller term. Its real value
here is different. A flag makes rollback instant. That shortens the return trip for defects
caught after release — and by {{eq:shift-to-shorter-return-not-earlier}}, that is the
direction that matters.

**Offline replay against recorded traffic.** This turns part of the canary wait into compute
time. It is the only fix that attacks a statistical wait head-on. Instead of waiting for new
traffic to build up, you replay traffic you already have. The cost is building a replay
harness, plus the gap in realism between recorded and live conditions.
{{ch:ops-deployment}} looks at how big that gap is.

**Accept the period and invest in bisection.** If attribution is the real problem and the
period truly cannot move, tools that narrow fifteen suspects down to one are a fair
substitute for shortening the loop. They treat the symptom, not the cause. Sometimes treating
the symptom is the right engineering choice, when the cause lies outside the team's control.

## 14. Evaluation

Report the period and its work/wait split as a standing metric. Both change over time, and
only the split explains why a fix did or did not help.

Track the expected visits per stage from your own project history. The rework factor can be
measured from how tickets move between states, and almost nobody measures it.

Separate *serial* waits (ones that block everything) from *parallel* ones (ones that block only
their own change) before you try to improve either. A wait that blocks only its own change
costs your pace very differently from one that blocks the whole pipeline. The same number of
hours in the two places calls for different fixes.

Report the return-trip cost for each check. It is the number that ranks checks correctly, and
you can work it out from the same history.

Measure changes in flight directly, rather than guessing it. It is the attribution difficulty,
and it is what a conversation about risk should be about.

Re-measure after each fix. The make-up of the period shifts, and the next best fix changes
with it. {{ch:sd-latency}}'s method applies.

## 15. Advanced Concepts

The Markov model assumes the chance of rework does not depend on history. That understates the
cost. In practice, a change that failed canary once is more likely to fail again, because
whatever made it hard is still there. So visit counts are more *heavy-tailed* than the simple
(geometric) model predicts: a few changes get bounced around far more than average. That
makes the rework factor worse than **2.08×** for hard changes and better for easy ones. It
also means an average is a poor number to plan with. The practical answer is to model rework
per class of change rather than per stage.

There is also an interaction between the two listings that neither one models. Shortening the
period reduces the number of changes in flight. That lowers the chance that two changes
interact with each other. Such interactions are a source of defects, but the per-stage rework
probabilities treat them as coming from outside. So shortening the period lowers $p_i$ as well
as $P$. The benefit builds on itself in a way the linear model misses.
{{cite:cemri2025mast}} found that failures tend to happen together, which suggests the effect
is not small.

The wait figures also hide a difference that matters for which fix applies. Some waits are
*serial* -- the canary must finish before rollout, and nothing else can move. Others are
*parallel* -- a review can happen while other work goes on, so its wait adds to the period
only for the change being reviewed. The model here treats all waiting as serial. That is
right for a single change and wrong for a team with several changes in flight. For a team,
the number that limits you is the throughput of the narrowest stage, not the sum of all
waits. That is a queueing question, not simple arithmetic. **The single-change period and the
team's sustainable pace are different numbers.** A team that has run its pipeline well in
parallel can have a long period and a short pace at the same time — like a bakery where each
loaf takes hours to rise, but a fresh one comes out every few minutes.

The return-trip idea also points to a design rule the chapter does not develop. You can
**restructure** a lifecycle so that expensive stages come later. If `build and iterate` ran
after the checks that most often send work back to it, those checks would send work back to
something cheap. That is what a specification-first or test-first process tries to do. It is a
stronger argument for those practices than the usual one, because it changes $b_i$ rather than
$p_i$.

## 16. Connection to Previous Chapters

{{eq:semantic-failure-has-no-instrument}} from {{ch:sd-architecture}} explains the largest
wait in the lifecycle. The monitoring signal does not exist by default, and when it does, it
takes weeks to build up.

{{eq:semantic-breaker-is-affordable}} from {{ch:sd-fault-tolerance}} priced the fix at 0.5%
sampling — checking one request in two hundred. This chapter shows it is also the largest
single cut to the period.

{{eq:detection-time-sets-the-blast-radius}} measured late detection in damage. This chapter
measures it in effort and in calendar time. Same lateness, three costs.

{{eq:tail-attribution-differs-from-mean}} from {{ch:sd-latency}} supplied the method: rank by
measured effect per unit of work, not by which number looks largest.

## 17. Exercises

1. For your own team, estimate work and wait for each stage. What is your work share? Which
   three stages make up most of the wait?

2. Work out the number of changes in flight from your period and your rate of changes. How
   many suspects does a metric movement have?

3. Derive the condition under which moving a check earlier reduces expected rework. Then test
   it on two checks in your own process.

4. Extend the second listing so the chance of rework depends on how many times a change has
   already failed. How much worse does the tail get?

5. Design a check with a zero return trip for a type of defect your team currently catches in
   canary. What would it cost to build?

## 18. Interview Questions

1. Our team wants to ship weekly and actually ships monthly. Where would you look first?

2. Why does hiring an engineer barely change the release pace here?

3. A metric moved and fifteen changes are outstanding. What went wrong before the metric
   moved?

4. "We should shift testing left." When is that wrong?

5. Which stage uses the most effort in the worked example, and what is its rework
   probability? Explain why that seems contradictory and why it is not.

6. Our period is five weeks and our pace is weekly. Can both be true? What would have to hold
   for both to be true?

## 19. Research Questions

1. How heavy-tailed are real rework distributions? What does that do to plans built on
   averages?

2. How much does shortening the period cut defect rates through fewer interacting changes,
   apart from catching defects faster?

3. Can return-trip cost be measured automatically from how issues move in an issue tracker,
   accurately enough to rank checks?

4. Does restructuring a lifecycle so expensive stages come later really reduce total effort?
   Or does it just move the cost somewhere else?

## 20. Chapter Summary

The lifecycle is a loop, and its period is mostly waiting. Across a realistic trip there are
**847 hours**, of which **156 are work**. So work is **18%** of the calendar
({{eq:lifecycle-period-is-wait-not-work}}). The three longest waits are **89%** of the waiting
and **12%** of the effort, and nobody is working during them.

Ranked by their effect on the period, a **faster attribution signal saves 238 hours**, while
hiring an engineer saves **39**. The two best fixes are a measurement change and a policy
change, not more staff.

A long period costs more than speed. At the baseline, **15 changes are in flight** and a live
defect is **53 days old** ({{eq:period-destroys-attribution}}). When a metric moves there are
fifteen suspects. **A short loop is a diagnostic instrument.**

Rework makes expected effort **2.08×** a clean pass. It lands on `build and iterate`, which is
**43%** of all effort with a rework probability of **zero**, because it is where everything
returns to ({{eq:rework-cost-is-set-by-detection-lateness}}).

And the correction to standard advice: moving detection from canary to evaluation is worth
**nothing** (1.03×), because both send you back to the same expensive stage. Moving it to a
stage with no return trip is worth **23%** ({{eq:shift-to-shorter-return-not-earlier}}).
**The rule is shorter return trip, not earlier detection.**

Both findings have the same shape as much of this book. The quantity that is easy to measure
is not the quantity that limits you. Effort is measurable because people record it. Waiting is
not, because nobody is doing anything. When detection happens is visible on a process diagram.
Return-trip cost is not, because the diagram draws every arrow the same length. In both cases,
fixing things means writing down a number your existing tools do not produce. That is the
theme that runs through Parts XXII to XXIV.

Carry forward: **optimise the wait, not the work**, and **classify detectors by where
they send you back to**.

## 21. Further Reading

- {{cite:paleyes2020deployment}} — problems spread across every stage of the workflow. This is
  this chapter's tables, told in words rather than numbers.
- {{cite:sculley2015}} — the technical debt that raises the cost per visit on the stages that
  get visited most.
- {{cite:breck2017}} — a checklist that is mostly a list of checks with a zero return trip.
- {{cite:cemri2025mast}} — failures that happen together, which suggests the interaction
  effect between changes in flight is not small.
