---
id: res-world-models
number: 238
part: XXVIII
tier: full
status: draft
requires: [per-step-error-compounding, reversibility-is-a-design-property,
           collapse-rate-is-set-by-the-real-data-fraction, coverage-is-a-union-not-a-sum]
provides: [planning-horizon-is-set-by-per-step-error,
           model-based-gain-is-bounded-by-the-usable-horizon,
           embodied-data-is-rate-limited-not-cost-limited,
           transfer-discount-sets-the-sim-real-mixture]
citations: [ha2018worldmodels, driess2023palme, tong2022videomae, ravi2024sam2]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Compute the usable *planning horizon* of a learned *dynamics model*. A dynamics model is a
  model that predicts how the world changes after an action. Its planning horizon is how many
  steps ahead you can trust it. You will work it out from the model's per-step error and from
  how much error the task can tolerate.
- Show that model-based planning is only worth something if that horizon covers the task's
  *decision depth*: how far ahead the important decisions in the task really are.
- Rank the techniques that extend the horizon by how much horizon each one buys per unit of cost.
- Explain why data from a physical robot (*embodied* data) is limited by time on the clock, not
  by money.
- Compute how a simulator's *transfer coefficient* sets the size of the robot fleet you need. The
  transfer coefficient is how much one simulated example is worth compared with one real example.

## 2. Why This Matters

A *world model* is a model that predicts what happens next in the world. It earns its keep by
letting a system plan. The system imagines some actions, predicts where they lead, and then
chooses ({{cite:ha2018worldmodels}}). The predictions come from a learned model, and that model
makes small mistakes. Those mistakes *compound*: each one builds on the last.

Here is what that costs. At a per-step error of 0.030, a *rollout* stays inside tolerance for
**9** steps. (A rollout is a chain of predictions, each step fed into the next.) At a per-step
error of 0.003, it lasts **35** steps ({{eq:planning-horizon-is-set-by-per-step-error}}). That
10× cut in error costs roughly **126×** the training data. And it buys only **3.9×** the horizon.
In plain words: you pay for about a hundred and twenty-six times as much data, and you can see
less than four times as far ahead.

Whether that horizon is worth anything depends on the task. Grasping an object needs 3 steps of
lookahead and gets 9. It is **100% covered**, and planning is worth **0.4200**. Cooking a meal
needs 900 steps and gets 4. It is only **0.4% covered**, and planning is worth **0.0095**
({{eq:model-based-gain-is-bounded-by-the-usable-horizon}}). In plain words: planning helps a lot
when you can see to the end of the decision, and almost not at all when you cannot.

And every cheap way to extend the horizon works by *not needing it*. Hierarchical actions buy
**2.57** units of horizon per unit of cost. Closed-loop sensing buys **2.16**. A better model buys
just **0.03**. You will see what each of these means later in the chapter.

The other half of the story is data. Embodied experience is bought with time on the clock, not
with money. A robot produces **140** trajectories a day. (A *trajectory* is one recorded attempt
at a task, from start to end.) So 50 robots need **51 months** to collect a remaining requirement
of 10.8 million trajectories ({{eq:embodied-data-is-rate-limited-not-cost-limited}}). That is
more than four years.

How big that remaining requirement is depends on the simulator's transfer coefficient. At a
transfer of 0.05, the real data you still need is **59%** of the total. At 0.60, it is **14%**
({{eq:transfer-discount-sets-the-sim-real-mixture}}). In plain words: a better simulator means
far fewer real robot hours.

## 3. Prerequisites

This chapter builds on four earlier results. Each one gets a short reminder here.

{{eq:chain-accuracy-compounds}} from {{ch:rsn-cot}} is this chapter's rollout result, but for a
sequence of tokens rather than a sequence of physical states. (A *state space* is the set of all
the situations a system can be in.) In that chapter, small errors piled up along a chain. The
new part here is an *amplification* term. Physical systems do not just pile up errors; they make
them grow, because nearby starting points drift apart.

{{eq:reversibility-is-a-design-property}} from {{ch:ops-deployment}} said that whether a mistake
can be undone is something you design. That stops being true when the thing acting is physical,
like a robot arm. This is what makes the failure-cost table in {{sec:9-practical-example}}
different in kind from anything earlier in the book.

{{eq:collapse-rate-is-set-by-the-real-data-fraction}} from {{ch:res-continual}} has the same
structure as the simulator's *coverage cap*, which you will meet below. The shared idea: a data
source that is not the real world eventually stops telling you anything new about the real
world.

{{eq:coverage-is-a-union-not-a-sum}} from {{ch:ev-framework}} explains why the data sources in
the second listing have caps that do not add up to one. Sources overlap, so their coverage does
not simply sum.

## 4. Intuitive Explanation

A world model is a learned function that answers the question "if I do this, what happens?" Once
a system has one, it can plan. It rolls a candidate sequence of actions forward, looks at where
it ends up, and picks the best sequence ({{cite:ha2018worldmodels}}). Think of a chess player
thinking "if I move here, they move there, then I move here".

The catch is that each prediction is made from the previous prediction. So errors pile up.
Worse, physical systems amplify errors. A small error in estimating where two objects touch
becomes a large error in where the object ends up. Imagine nudging a snooker ball slightly off
line: by the third bounce it is somewhere else entirely. So the error after $h$ steps is not
simply $h\epsilon$, the per-step error times the number of steps. It is $\epsilon$ compounded,
like interest on a debt.

Now set a *tolerance*: the size of state error beyond which a plan is no longer useful to act on.
Count how many steps the rollout stays inside that tolerance, and you get a horizon.

At a per-step error of 0.100, the model stays inside a 0.35 tolerance for **3** steps. At 0.030,
it lasts **9**. At 0.010, **19**. At 0.003, **35**. At 0.001, **53**.

**The usable horizon is not a design choice; it falls out of the per-step error**
({{eq:planning-horizon-is-set-by-per-step-error}}). You do not get to pick it. It is
{{ch:rsn-cot}}'s {{eq:chain-accuracy-compounds}} in a state space, with amplification added.

Now look at the exchange rate. Per-step error is the thing research works to improve, so you need
to know what improving it costs. Model error falls roughly with the square root of the amount of
data. So a 10× reduction in error costs about **126×** the data. And it buys **26 extra steps**,
going from 9 to 35.

The cost of each extra step of horizon rises at every row of the table. It is 1.0 at the first
improvement, then 2.4, 11.3, 90.7, and finally **792.8**. In plain words: the first extra step is
cheap, and the last ones cost hundreds of times more each. **Horizon is the expensive axis.** A
research result that halves per-step error is buying only a handful of steps.

So what is one step worth? That depends entirely on how far ahead the task's decisions actually
are.

Grasping a rigid object needs about 3 steps of lookahead. A model with 0.030 per-step error gives
9. The task is **fully covered**, and planning is worth **0.4200**. Pouring a liquid needs 11 and
gets 6: 54.5% covered, worth 0.2748. Assembling two parts needs 24 and gets 5: 20.8% covered,
worth 0.1401. Loading a dishwasher needs 130 and gets 5: 3.8%, worth 0.0429. Cooking a meal
needs 900 and gets 4: **0.4% covered**, worth **0.0095**
({{eq:model-based-gain-is-bounded-by-the-usable-horizon}}). In plain words: the longer the task,
the smaller the slice of it the model can see, and the less planning is worth.

That is the honest summary of where model-based methods work: **where the horizon covers the
decision.** It also explains a pattern in the research literature that could otherwise look like
fashion. Demonstrations cluster around short-horizon *manipulation* (picking things up, moving
them, fitting them together). Long-horizon tasks are handled by *decomposition* (breaking them
into small sub-tasks) rather than by planning. The reason is simple: planning has nothing to
offer at 0.4% coverage.

That raises the obvious question. How do you get more horizon?

Rank the options by horizon per unit of cost. A 10× better model gives 3.89× the horizon for
128× the cost, which is **0.03 per unit**. Replanning every step gives 2.30× for 4× the cost:
0.57. A coarser state with a looser tolerance gives 1.85× for 1.1×: 1.68. Hierarchical actions
give 3.60× for 1.4×: **2.57**. Closed-loop sensing gives 4.10× for 1.9×: 2.16.

Look at what the winning rows have in common. **Every cheap way to extend the horizon works by
not needing it.** Replanning throws away the tail end of the rollout and never relies on it.
*Hierarchy* (planning in big chunks, like "open the door" instead of every finger movement) makes
the sequence shorter by making each step bigger. *Closed-loop sensing* (checking the real world
with sensors as you go) replaces prediction with measurement. It is like walking with your eyes
open instead of memorising the route and walking blind.

The expensive way costs 0.03 per unit. That is two orders of magnitude (about a hundred times)
worse than the best row. It is the way that makes the model better at predicting, and it is the
one the research literature optimises.

There is one more thing that separates embodiment from every other subject in this book. It is
not about horizons.

A wrong plan in a token sequence costs you a retry. A wrong plan in the physical world costs a
retry 24% of the time. It costs a damaged object **4%** of the time, and a safety incident **1%**
of the time. The expected cost per attempt is 65.9 units. And **99% of it sits in the 5% of
attempts that damage something.** In plain words: almost all the risk comes from the rare bad
outcomes, not the common ones.

That is {{ch:ops-deployment}}'s {{eq:reversibility-is-a-design-property}} and
{{ch:sec-tool-abuse}}'s result about permanent actions, arriving in a field where they are not
design choices. **You cannot make a dropped object recoverable by changing the architecture.** A
broken glass stays broken whatever software you run. That is why the data economics of embodiment
look nothing like the data economics of anything else in this book.

Everything else in this book buys data with money. Physical interaction is bought with time on the
clock.

Compare the sources of experience. A real robot gives 14 trajectories per unit-hour (one robot
running for one hour), at $9.40 each, transfer 1.00.
Simulation: 4,200 per hour, $0.011, transfer **0.24**. Internet video: 90,000 per hour, $0.0004,
transfer **0.06**. Human demonstration video: 30 per hour, $4.20, transfer 0.11. A transfer of
1.00 means a trajectory counts fully. A transfer of 0.24 means one simulated trajectory is worth
about a quarter of a real one.

Now combine price and transfer. Count how many *real-equivalent* trajectories each dollar buys.
Internet video gives 150.0. Simulation gives 21.8. A real robot gives 0.11. Human demonstration
video gives 0.03.

On cost alone the answer looks obvious, and it is wrong. The reason is the coverage cap.

**Every non-real source has a share of the requirement beyond which its remaining gap is
systematic, and more of it adds nothing.** Simulation caps at 55%. Internet video caps at 18%.
Those caps exist because the mismatch between a simulator and the world is not random noise. It
is a set of specific effects the simulator does not model. Drawing more samples from the same
simulator reproduces exactly the same mistakes. Think of a practice exam that always leaves out
the same topic: doing it a thousand times never teaches you that topic. This is
{{ch:res-continual}}'s {{eq:collapse-rate-is-set-by-the-real-data-fraction}} in a different
costume.

So you buy in order of real-equivalent per dollar. Internet video covers 18%. Simulation covers
55%. The remaining **27%** is **10,800,000 trajectories**, and it has to be real. That remaining
share is **99% of the money**.

Note which source never gets used. Human demonstration video *feels* like cheap real-world data.
Yet it is the most expensive source in the table per real-equivalent trajectory: **0.026**,
against a real robot's **0.106**. A video of a human doing a task answers a different question
from a robot trying the task itself. The transfer coefficient charges you for that difference.

Now the limit that actually binds. A robot produces **140** trajectories a day, and no budget
changes that number. Ten robots need **254 months**. Fifty need **51**. Two hundred need **13**.
A thousand need **2.5** months, and they cost $78,000,000 in hardware before a single trajectory
is collected ({{eq:embodied-data-is-rate-limited-not-cost-limited}}).

**This is the only chapter in this book where the binding constraint is wall-clock time.** That
changes what optimising means. In every other area, the answer to "we need more data" is a line
in the budget. Here it is a fleet of robots, a building to put them in, and a year of waiting.

That puts the leverage somewhere unexpected. Sweep the simulator's transfer coefficient from low
to high. At 0.05, the real share you still need is **59%**, and a thousand robots need 5.5
months. At 0.12, it is 44% and 4.2 months. At 0.24, 27% and 2.5. At 0.40 and above, it is
**14%** and 1.3 months. That is **a factor of 4.2 from one coefficient**. The remaining share
bottoms out at 5%, because some experience has to be real however good the simulator is
({{eq:transfer-discount-sets-the-sim-real-mixture}}).

So the highest-leverage work in embodied learning is not the *policy* (the part that decides what
to do) and not the world model. It is whatever raises the fraction of simulated experience that
transfers, **because that fraction divides the fleet size.**

What raises it? *System identification* is the top answer. It means measuring the physical
properties of the real robot and putting them into the simulator. It gives 0.11 of extra transfer
for 1.4× the cost, which is **0.079 per unit**, the best row in the table. And it needs
*measurements* of the real system, not trajectories from it. Measuring friction and *inertia*
(how hard something is to start or stop moving) is cheap in exactly the currency that is scarce.

Contact and friction modelling gives 0.16 for 2.6×. *Domain randomisation* (training in many
randomly varied simulated worlds so the real one looks like just another variation) gives 0.09
for 1.2×. A better renderer (nicer graphics) gives 0.03 for 1.9×. That is the worst row, and it
is the one that looks most like progress.

Then there is the row that is not cheap. Fine-tuning on real data gives 0.14, the second-largest
single gain, at 0.045 per unit. And it uses up exactly the resource you are short of. **The
best-known way to close the reality gap requires the thing the reality gap is preventing you from
getting.** That circle sits at the centre of the field.

Now put it all together, end to end. Going all real with a thousand robots takes 9.4 months and
$454,000,000. Sim-heavy with
two hundred robots takes 12.7 months and $118,176,333. And the same two hundred robots, with
transfer raised to 0.62, take **6.6 months and $68,770,581**. That is half the time of the
same fleet without the work on the gap, and it is the cheapest strategy on the page.

**A better simulator substitutes for a bigger fleet, at a fraction of the cost.** It does this
through a single coefficient that most teams never measure.

## 5. Formal Explanation

**Rollout divergence.** Let the per-step error be $\epsilon$ and the amplification be
$\gamma > 1$ (each step makes an existing error a little bigger). Then the accumulated error after
$h$ steps is
$D(h) = \epsilon\,(\gamma^h - 1)/(\gamma - 1)$. The usable horizon is
$H = \max\{h : D(h) \le \tau\}$: the largest number of steps for which the error stays within the
tolerance. This grows like $\log_\gamma(1 + \tau(\gamma-1)/\epsilon)$. In other words it grows
**logarithmically in $1/\epsilon$**. A logarithm grows very slowly: each tenfold cut in error adds
only a fixed number of steps. That is the formal reason the exchange rate is poor. Big cuts in
error buy small, logarithmic gains in horizon.

**Planning value.** Let the decision depth be $d$ and the usable horizon be $H$. The covered
fraction is $\min(1, H/d)$: the share of the decision the model can see, capped at one. The value
of planning rises with this fraction, but more and more slowly (it is *concave*). So value is
capped by coverage, however good the planner is. A perfect planner over a 4-step horizon on a
900-step task is still planning over just 0.4% of the decision.

**Rate limiting.** Suppose a source supplies $r$ trajectories per unit-hour, at cost $c$ each,
with transfer $\tau$ and coverage cap $\kappa$. Sources limited by cost are ranked by $\tau/c$:
transfer per dollar. The *time* to collect $N$ real trajectories with $F$ units is $N/(rFh)$.
Here the budget does not appear, except through $F$, the number of units you can afford. When
$\kappa < 1$ for every cheap source, the leftover must be real. The time to collect it is the
schedule.

**The fleet identity.** Let the remaining real share be $\rho(\tau)$, the target $N$, the fleet
$F$, and the daily rate per robot
$q$. Then $T = N\rho(\tau)/(Fq)$. So at a fixed $T$, $F$ and $\rho$ can stand in for each
other. Since
$\rho$ falls as $\tau$ rises, while each unit of $F$ costs hardware, raising $\tau$ is a direct
substitute for capital. In plain words: a better simulator does the same job as buying more
robots.

## 6. Mathematical Foundation

The horizon falls out of the error:

$$H = \max\left\{h : \epsilon\,\frac{\gamma^h - 1}{\gamma - 1} \le \tau\right\} = 9 \ (\epsilon = 0.030) \ \to \ 35 \ (\epsilon = 0.003)$$ (eq:planning-horizon-is-set-by-per-step-error)

That is a **3.9×** horizon for **126×** the data. Here the largest h for which the accumulated
error stays at or below the tolerance is the horizon.

Planning is worth what the horizon covers:

$$V = v_{\max}\left(\min(1, H/d)\right)^{0.7} = 0.4200 \ (d = 3) \ \to \ 0.0095 \ (d = 900)$$ (eq:model-based-gain-is-bounded-by-the-usable-horizon)

The value of planning is its maximum value times the covered fraction, raised to the power 0.7.
That power makes the value rise steeply at first and then flatten.

Embodied data is bought with time:

$$T = \frac{N\rho}{Fq}, \qquad q = 140 \ \text{trajectories/robot-day} \implies 51 \ \text{months at } F = 50$$ (eq:embodied-data-is-rate-limited-not-cost-limited)

Time equals the real trajectories you still need, divided by how many the fleet makes per day.

And the transfer coefficient sets the remaining real share:

$$\rho(\tau) = \max\left(0.05,\ 1 - \kappa(\tau) - 0.18\right) = 59\% \ (\tau = 0.05) \ \to \ 14\% \ (\tau = 0.60)$$ (eq:transfer-discount-sets-the-sim-real-mixture)

The remaining share is whatever simulation and video (the 0.18) cannot cover, but never below
0.05.

## 7. Internal Mechanics

The logarithmic horizon is the mechanism worth taking to heart, because it explains why the field
looks the way it does. Error compounds *geometrically* (by multiplying, like interest), so horizon
grows only with the *logarithm* of the error reduction. A team that halves per-step error gains a
few steps, even though that is a serious research result. A team that restructures the task so
each step is ten times larger gains an order of magnitude, about ten times the reach. The second
is engineering and the first is science. The arithmetic strongly favours the engineering.

The amplification term is what separates physical rollouts from token rollouts. In a token
sequence, errors pile up but usually do not amplify. A wrong token makes the next token harder,
not exponentially harder. In physics with lots of contact, errors do amplify. A small difference
in state changes *which* contacts happen, for example whether a finger touches the cup or misses
it. A different contact is a sudden jump (a *discontinuity*), not a small nudge. That is why the
horizon numbers here are single or double digits, where {{ch:rsn-cot}}'s were larger.

The data-source cap has its own mechanism, separate from the transfer coefficient beside it.
Transfer says how much one simulated trajectory is worth. The cap says how much simulated
experience *in total* can stand in for real experience. They differ because the simulator's error
is systematic: it gets the same things wrong every time. So beyond some point, extra samples are
re-drawn from a distribution whose difference from reality is fixed. This has the same shape as
{{ch:res-continual}}'s loss of diversity, and as {{eq:coverage-is-a-union-not-a-sum}}: sources
that overlap do not add up.

The rate limit deserves its own statement, because it reverses a habit. In every other chapter,
"more data" is a budget question. The useful reflex there is to ask what one more dollar buys.
Here the useful reflex is to ask what one more *day* buys, and the fleet fixes the answer. Teams
that bring the budget reflex into embodiment keep making the same mistake. They over-invest in
the capacity to collect data. They under-invest in the things that reduce how much collecting is
needed.

Finally, the trade between simulator quality and fleet size is exact enough to be a planning
rule. $T = N\rho(\tau)/(Fq)$. So a transfer improvement that halves $\rho$ has exactly the same
effect as doubling the fleet, at a small fraction of the capital. Why is this not the default
strategy? Because $\tau$ is rarely measured. So the trade is invisible to anyone deciding a
budget.

## 8. Implementation

The first listing puts a price on the horizon. It computes how fast error grows, how long a
rollout stays usable, what planning is worth for six tasks, which fixes buy horizon cheaply, and
what physical failures cost.

```python {tier=A name=planning-horizon-is-set-by-per-step-error}
"""A learned world model is a rollout budget, and per-step error sets it.

The appeal of a world model is that it lets a system plan: imagine a sequence of actions, predict
where they lead, choose (cite:ha2018worldmodels). The cost is that predictions are made by a
learned model whose errors compound step by step.

So the usable planning horizon is not a design choice. It falls out of the per-step error and the
tolerance the task allows (eq:planning-horizon-is-set-by-per-step-error).

And the value of planning at all is bounded by that horizon: if the decisions that matter lie
beyond it, a better planner buys nothing
(eq:model-based-gain-is-bounded-by-the-usable-horizon).
"""
import math

TOLERANCE = 0.35        # state error beyond which a plan is not actionable
CHAOS = 1.06            # per-step amplification of an existing error


def divergence(eps, steps):
    """Accumulated state error after a rollout, with amplification."""
    if abs(CHAOS - 1.0) < 1e-9:
        return eps * steps
    return eps * (CHAOS ** steps - 1.0) / (CHAOS - 1.0)


def horizon(eps, tol=TOLERANCE, cap=400):
    h = 0
    while h < cap and divergence(eps, h + 1) <= tol:
        h += 1
    return h


print("How far a rollout stays usable.")
print()
print(f"{'per-step error':>17}{'error at 5 steps':>19}{'at 20':>10}{'at 50':>10}"
      f"{'usable horizon':>17}")
print("-" * 73)
hz = {}
for eps in (0.001, 0.003, 0.010, 0.030, 0.060, 0.100):
    h = horizon(eps)
    hz[eps] = h
    print(f"{eps:>17.3f}{divergence(eps, 5):>19.4f}{divergence(eps, 20):>10.3f}"
          f"{divergence(eps, 50):>10.2f}{h:>17}")

print()
print(f"a 10x reduction in per-step error, from {0.030:.3f} to {0.003:.3f},")
print(f"buys {hz[0.003] - hz[0.030]} extra steps -- {hz[0.003] / hz[0.030]:.1f}x the horizon")
print("(eq:planning-horizon-is-set-by-per-step-error)")

print()
print()
print("Which is a poor exchange rate, because error is expensive to reduce.")
print()
print(f"{'per-step error':>17}{'training data needed':>23}{'relative cost':>16}"
      f"{'horizon':>10}{'cost per extra step':>22}")
print("-" * 88)
BASE_EPS, BASE_DATA = 0.100, 1.0
prev_h, prev_c = None, None
for eps in (0.100, 0.060, 0.030, 0.010, 0.003, 0.001):
    data = BASE_DATA * (BASE_EPS / eps) ** 2.1
    h = hz[eps]
    if prev_h is None:
        print(f"{eps:>17.3f}{data:>23.1f}{data:>16.1f}{h:>10}{'--':>22}")
    else:
        per = (data - prev_c) / max(h - prev_h, 1)
        print(f"{eps:>17.3f}{data:>23.1f}{data:>16.1f}{h:>10}{per:>22.1f}")
    prev_h, prev_c = h, data

print()
print("The last column is what a longer horizon costs, and it rises fast.")

print()
print()
print("Now what a horizon is worth: how far ahead the decisions actually are.")
print()
TASKS = [
    ("grasp a rigid object",       3,  0.030),
    ("pour a liquid",             11,  0.045),
    ("assemble two parts",        24,  0.055),
    ("navigate a cluttered room",  40, 0.020),
    ("load a dishwasher",        130,  0.060),
    ("cook a meal",              900,  0.080),
]
print(f"{'task':>28}{'decision depth':>17}{'per-step error':>17}"
      f"{'usable horizon':>17}{'covered?':>11}{'model-based gain':>19}")
print("-" * 109)
gains = {}
for name, depth, eps in TASKS:
    h = horizon(eps)
    frac = min(1.0, h / depth)
    gain = 0.42 * frac ** 0.7
    gains[name] = (h, frac, gain)
    print(f"{name:>28}{depth:>17}{eps:>17.3f}{h:>17}"
          f"{frac:>11.1%}{gain:>19.4f}")

print()
print(f"planning helps most where the horizon covers the decision:")
print(f"`{max(gains, key=lambda n: gains[n][2])}` at {max(g[2] for g in gains.values()):.4f}")
print(f"and least where it does not: `{min(gains, key=lambda n: gains[n][2])}`"
      f" at {min(g[2] for g in gains.values()):.4f}")
print("(eq:model-based-gain-is-bounded-by-the-usable-horizon)")

print()
print()
print("What buys horizon other than a better model.")
print()
FIXES = [
    ("10x less per-step error",       hz[0.003] / hz[0.030], 128.0, "data and compute"),
    ("replan every step",             2.30,                   4.0, "latency budget"),
    ("coarser state, looser tolerance", 1.85,                 1.1, "less precise plans"),
    ("hierarchical actions",          3.60,                   1.4, "an action abstraction"),
    ("closed-loop sensing",           4.10,                   1.9, "sensors and bandwidth"),
]
print(f"{'approach':>34}{'horizon multiple':>19}{'cost multiple':>16}"
      f"{'horizon per unit cost':>24}{'what it needs':>24}")
print("-" * 117)
for name, mult, cost, needs in FIXES:
    print(f"{name:>34}{mult:>19.2f}x{cost:>15.1f}x{mult / cost:>24.2f}{needs:>24}")

best_fix = max(FIXES, key=lambda f: f[1] / f[2])
print()
print(f"best horizon per unit cost: {best_fix[0]} at {best_fix[1] / best_fix[2]:.2f}")
print(f"a better model is {(hz[0.003] / hz[0.030]) / 128.0:.3f} -- the worst row by far")

print()
print()
print("And the asymmetry that makes embodiment different from prediction.")
print()
OUTCOMES = [
    ("the plan was right",                 0.71, 0.0,     "nothing"),
    ("the plan was wrong, recoverable",    0.24, 12.0,    "retry"),
    ("the plan was wrong, object damaged", 0.04, 1_400.0, "replace it"),
    ("the plan was wrong, unsafe",         0.01, 90_000.0, "an incident"),
]
print(f"{'outcome':>38}{'probability':>14}{'cost':>12}{'expected':>13}{'response':>14}")
print("-" * 91)
exp = 0.0
for name, p, cost, resp in OUTCOMES:
    exp += p * cost
    print(f"{name:>38}{p:>14.2f}{cost:>12,.1f}{p * cost:>13,.1f}{resp:>14}")
print("-" * 91)
print(f"{'EXPECTED COST PER ATTEMPT':>38}{'':>14}{'':>12}{exp:>13,.1f}")

tail = sum(p * c for n, p, c, r in OUTCOMES if c >= 1_000)
print()
print(f"{tail / exp:.0%} of the expected cost sits in the"
      f" {sum(p for n, p, c, r in OUTCOMES if c >= 1000):.0%} of attempts")
print("that damage something")

print(f"""
The first table is the constraint that organises the whole subject. A rollout's error accumulates
and amplifies, so a model with per-step error {0.030:.3f} stays inside a {TOLERANCE:.2f}
tolerance for {hz[0.030]} steps and one with {0.003:.3f} lasts {hz[0.003]}.

**The usable horizon is not a design parameter; it falls out of the per-step error**
(eq:planning-horizon-is-set-by-per-step-error). This is ch:rsn-cot's
`per-step-error-compounding` in a state space rather than a token sequence, with an amplification
term because physical systems diverge as well as accumulate.

The exchange-rate table is why this is hard. Reducing per-step error is roughly quadratic in
data, so a 10x reduction costs on the order of {(0.100 / 0.010) ** 2.1:.0f}x the data and buys
{hz[0.003] - hz[0.030]} extra steps. The cost per additional step of horizon rises at every row.

**Horizon is the expensive axis**, and a research result that improves per-step error by a
factor of two is buying a handful of steps.

The task table asks what those steps are worth, and the answer depends entirely on the task's
decision depth (eq:model-based-gain-is-bounded-by-the-usable-horizon). `grasp a rigid object`
needs {3} steps of lookahead and gets {gains['grasp a rigid object'][0]}: fully covered, and
planning delivers {gains['grasp a rigid object'][2]:.4f}. `cook a meal` needs {900} and gets
{gains['cook a meal'][0]}: **{gains['cook a meal'][1]:.1%} covered**, and planning delivers
{gains['cook a meal'][2]:.4f}.

That is the honest summary of where model-based methods work. **They work where the horizon
covers the decision**, and the tasks people find most impressive are exactly the ones where it
does not -- which is why demonstrations cluster at short-horizon manipulation and long-horizon
tasks are done by decomposition rather than by planning.

The fixes table is the practical consequence, and it is unusually clear-cut.
`{best_fix[0]}` buys {best_fix[1]:.2f}x the horizon for {best_fix[2]:.1f}x the cost --
{best_fix[1] / best_fix[2]:.2f} per unit. A better model buys
{hz[0.003] / hz[0.030]:.1f}x for {128.0:.0f}x, which is
{(hz[0.003] / hz[0.030]) / 128.0:.3f} per unit and the worst row in the table by two orders of
magnitude.

**Every cheap way to extend the horizon works by not needing it**: replanning discards the tail
of the rollout, hierarchy shortens the sequence, closed-loop sensing replaces prediction with
measurement. The expensive way is the one that makes the model better at predicting, and it is
the one the research literature optimises.

The last table is what separates embodiment from prediction. A wrong plan in a token sequence
costs a retry. A wrong plan in the physical world costs a retry
{0.24:.0%} of the time, an object {0.04:.0%} of the time, and an incident {0.01:.0%} of the time
-- and **{tail / exp:.0%} of the expected cost sits in the
{sum(p for n, p, c, r in OUTCOMES if c >= 1000):.0%} of attempts that damage something.**

That is ch:ops-deployment's `reversibility-is-a-design-property` and ch:sec-tool-abuse's
permanence result arriving in a domain where they are not design choices at all. **You cannot
make a dropped object recoverable by changing the architecture**, which is why the data
economics of the second listing look nothing like the data economics of anything else in this
book.""")
```

## 9. Practical Example

How far a rollout stays usable:

```
   per-step error   error at 5 steps     at 20     at 50   usable horizon
-------------------------------------------------------------------------
            0.001             0.0056     0.037      0.29               53
            0.003             0.0169     0.110      0.87               35
            0.010             0.0564     0.368      2.90               19
            0.030             0.1691     1.104      8.71                9
            0.100             0.5637     3.679     29.03                3
```

Each row is one model. Reading across, the error grows with the number of steps. The last column
is how many steps stay inside the 0.35 tolerance.

**A 10× error reduction buys 3.9× the horizon**
({{eq:planning-horizon-is-set-by-per-step-error}}).

```
   per-step error   training data needed   relative cost   horizon   cost per extra step
----------------------------------------------------------------------------------------
            0.100                    1.0             1.0         3                    --
            0.030                   12.5            12.5         9                   2.4
            0.010                  125.9           125.9        19                  11.3
            0.003                 1577.8          1577.8        35                  90.7
            0.001                15848.9         15848.9        53                 792.8
```

The "cost per extra step" column is the one to watch. It climbs from 2.4 to 792.8 as the model
gets better.

```
                        task   decision depth   per-step error   usable horizon   covered?   model-based gain
-------------------------------------------------------------------------------------------------------------
        grasp a rigid object                3            0.030                9     100.0%             0.4200
               pour a liquid               11            0.045                6      54.5%             0.2748
          assemble two parts               24            0.055                5      20.8%             0.1401
           load a dishwasher              130            0.060                5       3.8%             0.0429
                 cook a meal              900            0.080                4       0.4%             0.0095
```

**Planning is worth what the horizon covers**
({{eq:model-based-gain-is-bounded-by-the-usable-horizon}}). The "covered?" column falls as the
tasks get longer, and the gain falls with it.

```
                          approach   horizon multiple   cost multiple   horizon per unit cost           what it needs
---------------------------------------------------------------------------------------------------------------------
           10x less per-step error               3.89x          128.0x                    0.03        data and compute
                 replan every step               2.30x            4.0x                    0.57          latency budget
   coarser state, looser tolerance               1.85x            1.1x                    1.68      less precise plans
              hierarchical actions               3.60x            1.4x                    2.57   an action abstraction
              closed-loop sensing                4.10x            1.9x                    2.16   sensors and bandwidth
```

**Every cheap way to extend the horizon works by not needing it.** The top row, a better model,
is the worst value by far.

```
                               outcome   probability        cost     expected      response
-------------------------------------------------------------------------------------------
                    the plan was right          0.71         0.0          0.0       nothing
       the plan was wrong, recoverable          0.24        12.0          2.9         retry
   the plan was wrong, object damaged           0.04     1,400.0         56.0    replace it
             the plan was wrong, unsafe         0.01    90,000.0        900.0    an incident
```

**99% of the expected cost sits in the 5% of attempts that damage something.** The rare rows at
the bottom carry almost all the expected cost.

The second listing puts a price on the data. It compares the sources of experience, buys them in
order of value, turns the real remainder into months of robot time, and shows how the transfer
coefficient changes the picture.

```python {tier=A name=embodied-data-is-rate-limited-not-cost-limited}
"""Embodied data is rate-limited, not cost-limited, and the transfer coefficient sets the fleet.

Everything else in this book buys data with money. Physical interaction is bought with
wall-clock: a robot performs a bounded number of attempts per hour, and no budget changes that
number (eq:embodied-data-is-rate-limited-not-cost-limited).

Simulation and video escape the rate limit and pay a transfer discount instead -- a simulated
trajectory is worth some fraction of a real one, and that fraction has a ceiling because the
residual gap is systematic rather than random.

Which makes the transfer coefficient the parameter that decides how large a robot fleet has to
be (eq:transfer-discount-sets-the-sim-real-mixture).
"""
import math

TARGET = 40_000_000        # real-equivalent trajectories for the capability
HOURS_PER_DAY = 10.0

# (source, trajectories per hour per unit, $ per trajectory, transfer coefficient,
#  share of the requirement it can cover before the residual gap binds)
SOURCES = [
    ("a real robot",             14.0,   9.40,  1.00, 1.00),
    ("teleoperation",            22.0,  31.00,  1.00, 1.00),
    ("simulation",            4_200.0,   0.011, 0.24, 0.55),
    ("internet video",       90_000.0,   0.0004, 0.06, 0.18),
    ("human demonstration video", 30.0,  4.20,  0.11, 0.09),
]

print("What each source of experience actually supplies.")
print()
print(f"{'source':>28}{'traj / unit-hour':>19}{'$ / trajectory':>17}"
      f"{'transfer':>11}{'real-equiv / $':>17}{'coverage cap':>15}")
print("-" * 107)
for name, rate, cost, tau, cap in SOURCES:
    print(f"{name:>28}{rate:>19,.0f}{cost:>17.4f}{tau:>11.2f}"
          f"{tau / cost:>17,.1f}{cap:>15.0%}")

print()
print(f"a simulated trajectory is worth {0.24:.2f} of a real one and costs"
      f" {9.40 / 0.011:,.0f}x less")
print(f"which is {(0.24 / 0.011) / (1.00 / 9.40):,.0f}x the real-equivalent per dollar")

print()
print()
print("So buy real-equivalent experience in order of what it costs.")
print()
print(f"target: {TARGET:,} real-equivalent trajectories")
print()
print(f"{'source':>28}{'real-equiv / $':>17}{'coverage taken':>17}"
      f"{'real-equiv supplied':>22}{'trajectories':>17}{'cost':>16}")
print("-" * 117)
remaining = 1.0
plan, spend = {}, 0.0
for name, rate, cost, tau, cap in sorted(SOURCES, key=lambda s: -s[3] / s[2]):
    take = min(cap, remaining)
    remaining -= take
    re = TARGET * take
    traj = re / tau
    c = traj * cost
    spend += c
    plan[name] = (take, re, traj, c)
    print(f"{name:>28}{tau / cost:>17,.2f}{take:>17.0%}{re:>22,.0f}"
          f"{traj:>17,.0f}{c:>16,.0f}")
print("-" * 117)
print(f"{'TOTAL':>28}{'':>17}{1.0 - remaining:>17.0%}{TARGET * (1.0 - remaining):>22,.0f}"
      f"{'':>17}{spend:>16,.0f}")

REAL_SHARE = plan["a real robot"][0]
REAL_TRAJ = plan["a real robot"][2]
real_cost = plan["a real robot"][3]
print()
print(f"{REAL_SHARE:.0%} of the requirement -- {REAL_TRAJ:,.0f} trajectories -- has to be real")
print(f"and that share is {real_cost / spend:.0%} of the money")
print(f"`human demonstration video` supplies {plan['human demonstration video'][0]:.0%}:"
      f" at {0.11 / 4.20:.3f} real-equivalent per dollar it is dominated")

print()
print()
print("But money is not what those trajectories cost. Wall-clock is.")
print()
PER_ROBOT_DAY = 14.0 * HOURS_PER_DAY
print(f"{'fleet size':>13}{'trajectories / day':>21}{'days to the residual':>23}"
      f"{'months':>10}{'hardware $':>15}")
print("-" * 82)
ROBOT_COST = 78_000.0
fleet_months = {}
for robots in (10, 50, 200, 1_000, 5_000, 20_000):
    per_day = robots * PER_ROBOT_DAY
    days = REAL_TRAJ / per_day
    fleet_months[robots] = days / 30.4
    print(f"{robots:>13,}{per_day:>21,.0f}{days:>23,.0f}"
          f"{days / 30.4:>10,.1f}{robots * ROBOT_COST:>15,.0f}")

print()
print(f"{50:,} robots need {fleet_months[50]:,.0f} months;"
      f" {5_000:,} need {fleet_months[5000]:,.1f}")
print("(eq:embodied-data-is-rate-limited-not-cost-limited)")

print()
print()
print("And the transfer coefficient decides how big that residual is.")
print()
print(f"{'simulation transfer':>21}{'sim coverage cap':>19}{'residual real share':>22}"
      f"{'real trajectories':>20}{'months at 1,000 robots':>25}")
print("-" * 107)
tau_rows = {}
for tau in (0.05, 0.12, 0.24, 0.40, 0.60, 0.80):
    cap = min(0.68, 0.55 * (tau / 0.24) ** 0.55)
    residual = max(0.05, 1.0 - cap - 0.18)
    traj = TARGET * residual
    months = traj / (1_000 * PER_ROBOT_DAY) / 30.4
    tau_rows[tau] = (cap, residual, traj, months)
    print(f"{tau:>21.2f}{cap:>19.0%}{residual:>22.0%}{traj:>20,.0f}"
          f"{months:>25,.1f}")

print()
print(f"transfer {0.12:.2f} needs {tau_rows[0.12][3]:,.0f} months at 1,000 robots;")
print(f"transfer {0.60:.2f} needs {tau_rows[0.60][3]:,.1f}")
print(f"a factor of {tau_rows[0.12][3] / max(tau_rows[0.60][3], 1e-9):,.1f}"
      f" from one coefficient")
print("(eq:transfer-discount-sets-the-sim-real-mixture)")

print()
print()
print("What actually moves the transfer coefficient.")
print()
GAP = [
    ("better renderer",              0.03, 1.9,  "graphics work"),
    ("domain randomisation",         0.09, 1.2,  "more sim compute"),
    ("system identification",        0.11, 1.4,  "real measurements"),
    ("fine-tune on real data",       0.14, 3.1,  "real trajectories"),
    ("contact and friction modelling", 0.16, 2.6, "physics engineering"),
    ("all of them",                  0.38, 10.2, "everything above"),
]
print(f"{'intervention':>34}{'transfer gain':>16}{'cost multiple':>16}"
      f"{'gain per unit cost':>22}{'what it needs':>22}")
print("-" * 110)
for name, gain, cost, needs in GAP:
    print(f"{name:>34}{gain:>16.2f}{cost:>15.1f}x{gain / cost:>22.3f}{needs:>22}")

best_gap = max(GAP[:-1], key=lambda g: g[1] / g[2])
print()
print(f"best gain per unit cost: {best_gap[0]} at {best_gap[1] / best_gap[2]:.3f}")
print(f"note that `fine-tune on real data` needs the thing that is rate-limited")

print()
print()
print("Three strategies, end to end.")
print()
STRATS = [
    ("all real, 1,000 robots",   0.00, 1_000),
    ("sim-heavy, 200 robots",    0.24,   200),
    ("sim-heavy, 1,000 robots",  0.24, 1_000),
    ("gap closed, 200 robots",   0.62,   200),
]
print(f"{'strategy':>28}{'sim transfer':>15}{'robots':>10}"
      f"{'real trajectories':>20}{'months':>10}{'total $':>16}")
print("-" * 99)
for name, tau, robots in STRATS:
    if tau == 0.0:
        residual, sim_cost = 1.0, 0.0
    else:
        cap = min(0.68, 0.55 * (tau / 0.24) ** 0.55)
        residual = max(0.05, 1.0 - cap - 0.18)
        sim_cost = TARGET * cap / tau * 0.011 + TARGET * 0.18 / 0.06 * 0.0004
    traj = TARGET * residual
    months = traj / (robots * PER_ROBOT_DAY) / 30.4
    total = traj * 9.40 + sim_cost + robots * ROBOT_COST
    print(f"{name:>28}{tau:>15.2f}{robots:>10,}{traj:>20,.0f}"
          f"{months:>10,.1f}{total:>16,.0f}")

print(f"""
The source table is the fact that makes embodied learning a different subject. A simulated
trajectory is worth {0.24:.2f} of a real one and costs {9.40 / 0.011:,.0f} times less, which is
{(0.24 / 0.011) / (1.00 / 9.40):,.0f} times the real-equivalent per dollar. On cost alone the
answer is obvious and it is also wrong, because of the last column.

Every non-real source has a **coverage cap**: a share of the requirement beyond which its
residual gap is systematic and more of it adds nothing. Simulation caps at {0.55:.0%}, internet
video at {0.18:.0%}. Those caps exist because the mismatch between a simulator and the world is
not noise -- it is a set of specific unmodelled effects, and drawing more samples from the same
simulator reproduces them exactly.

The plan table buys in order of real-equivalent per dollar and reports what is left.
**{REAL_SHARE:.0%} of the requirement -- {REAL_TRAJ:,.0f} trajectories -- has to be real**, and
that residual is {real_cost / spend:.0%} of the money.

`human demonstration video` is worth a note. It feels like cheap real-world data and it is the
most expensive source in the table per real-equivalent trajectory --
{0.11 / 4.20:.3f} against a real robot's {1.00 / 9.40:.3f} -- because a human demonstration
answers a different question than a robot attempt does, and the transfer coefficient charges for
the difference.

The fleet table is why the residual matters more than the money
(eq:embodied-data-is-rate-limited-not-cost-limited). A robot produces
{PER_ROBOT_DAY:,.0f} trajectories a day and no budget changes that. Fifty robots need
**{fleet_months[50]:,.0f} months**. A thousand need {fleet_months[1000]:,.1f}. Five thousand need
{fleet_months[5000]:,.1f} -- and cost {5_000 * ROBOT_COST:,.0f} in hardware before a single
trajectory is collected.

**This is the only chapter in this book where the binding constraint is wall-clock**, and it
changes what an optimisation looks like. Every other domain's answer to "we need more data" is a
budget line. Here it is a fleet, a building, and a year.

The transfer table is where the leverage is
(eq:transfer-discount-sets-the-sim-real-mixture). At transfer {0.12:.2f} the residual is
{tau_rows[0.12][1]:.0%} and a thousand robots need {tau_rows[0.12][3]:,.0f} months. At
{0.60:.2f} the residual is {tau_rows[0.60][1]:.0%} and the same fleet needs
{tau_rows[0.60][3]:,.1f} -- **a factor of
{tau_rows[0.12][3] / max(tau_rows[0.60][3], 1e-9):,.0f} from one coefficient.**

So the highest-leverage work in embodied learning is not the policy and not the world model. It
is whatever raises the fraction of simulated experience that transfers, because that fraction
divides the fleet size.

The gap table says what does, and the winner is instructive. `{best_gap[0]}` gives
{best_gap[1]:.2f} of transfer for {best_gap[2]:.1f}x the cost -- {best_gap[1] / best_gap[2]:.3f}
per unit, the best row in the table -- and what it needs is *measurements* of the real system
rather than trajectories from it. Measuring a robot's friction and inertia is cheap in exactly
the currency that is scarce here.

Now the row that is not. `fine-tune on real data` is the second-largest single gain at
{0.14:.2f} and one of the worst per unit cost, at {0.14 / 3.1:.3f} -- and it consumes exactly the
resource the whole exercise is short of. **The best-known way to close the reality gap requires
the thing the reality gap is preventing you from getting**, which is the circularity at the
centre of this field.

The strategy table puts it together. `all real, 1,000 robots` needs {TARGET:,} real trajectories
and {TARGET / (1_000 * PER_ROBOT_DAY) / 30.4:,.1f} months at {1_000 * ROBOT_COST + TARGET * 9.40:,.0f}.
`sim-heavy, 200 robots` cuts the real requirement to {REAL_SHARE:.0%} of it and finishes in
{TARGET * REAL_SHARE / (200 * PER_ROBOT_DAY) / 30.4:,.1f} months.

The row to read twice is `gap closed, 200 robots`: the same small fleet with transfer raised to
{0.62:.2f} finishes in {TARGET * 0.14 / (200 * PER_ROBOT_DAY) / 30.4:,.1f} months -- **half the time of the
same fleet without the gap work, and the cheapest strategy on the page.**

The one thing that beats it on time is `sim-heavy, 1,000 robots` at
{TARGET * REAL_SHARE / (1_000 * PER_ROBOT_DAY) / 30.4:,.1f} months, and it costs
{(TARGET * REAL_SHARE * 9.40 + 1_000 * ROBOT_COST) / (TARGET * 0.14 * 9.40 + 200 * ROBOT_COST):.1f}
times as much to get there.

**A better simulator substitutes for a bigger fleet, at a fraction of the cost**, and it does so
through a single coefficient that most teams never measure. That is an unusual conclusion for a
data-hungry field, and it is the practical content of this listing.""")
```

```
                      source   traj / unit-hour   $ / trajectory   transfer   real-equiv / $   coverage cap
-----------------------------------------------------------------------------------------------------------
                a real robot                 14           9.4000       1.00              0.1           100%
                  simulation              4,200           0.0110       0.24             21.8            55%
              internet video             90,000           0.0004       0.06            150.0            18%
   human demonstration video                 30           4.2000       0.11              0.0             9%

                      source   real-equiv / $   coverage taken   real-equiv supplied     trajectories            cost
---------------------------------------------------------------------------------------------------------------------
              internet video           150.00              18%             7,200,000      120,000,000          48,000
                  simulation            21.82              55%            22,000,000       91,666,667       1,008,333
                a real robot             0.11              27%            10,800,000       10,800,000     101,520,000
```

**27% has to be real, and that remaining share is 99% of the money.**

```
   fleet size   trajectories / day   days to the residual    months     hardware $
----------------------------------------------------------------------------------
           10                1,400                  7,714     253.8        780,000
           50                7,000                  1,543      50.8      3,900,000
          200               28,000                    386      12.7     15,600,000
        1,000              140,000                     77       2.5     78,000,000
        5,000              700,000                     15       0.5    390,000,000
```

**Wall-clock, not budget** ({{eq:embodied-data-is-rate-limited-not-cost-limited}}). More robots
shorten the wait, but each one costs hardware.

```
  simulation transfer   sim coverage cap   residual real share   real trajectories   months at 1,000 robots
-----------------------------------------------------------------------------------------------------------
                 0.05                23%                   59%          23,515,896                      5.5
                 0.12                38%                   44%          17,773,557                      4.2
                 0.24                55%                   27%          10,800,000                      2.5
                 0.60                68%                   14%           5,600,000                      1.3

                      intervention   transfer gain   cost multiple    gain per unit cost         what it needs
--------------------------------------------------------------------------------------------------------------
                   better renderer            0.03            1.9x                 0.016         graphics work
             system identification            0.11            1.4x                 0.079     real measurements
            fine-tune on real data            0.14            3.1x                 0.045     real trajectories
    contact and friction modelling            0.16            2.6x                 0.062   physics engineering

                    strategy   sim transfer    robots   real trajectories    months         total $
---------------------------------------------------------------------------------------------------
      all real, 1,000 robots           0.00     1,000          40,000,000       9.4     454,000,000
       sim-heavy, 200 robots           0.24       200          10,800,000      12.7     118,176,333
     sim-heavy, 1,000 robots           0.24     1,000          10,800,000       2.5     180,576,333
      gap closed, 200 robots           0.62       200           5,600,000       6.6      68,770,581
```

**A better simulator substitutes for a bigger fleet**
({{eq:transfer-discount-sets-the-sim-real-mixture}}). Compare the last row with the second: the
same 200 robots finish in about half the time, for less money.

## 10. Production Considerations

Measure your per-step error and your task's decision depth. Compute coverage before you choose a
model-based approach. Below about 20% coverage, planning buys little.

Extend the horizon by not needing it. Hierarchy at 2.57 and closed-loop sensing at 2.16 beat a
better model at 0.03 by two orders of magnitude, roughly a hundred times.

Replan every step wherever *latency* (the delay before the system responds) allows. Replanning
throws away the part of the rollout that is wrong.

Measure your simulator's transfer coefficient. It divides your fleet size, and almost nobody has
the number.

Spend on system identification before better rendering. It gives 0.079 per unit against 0.016,
and it needs measurements rather than trajectories.

Plan embodied data collection in months, not dollars. The fleet sets the schedule, and the
schedule is the project plan.

Price the damage tail explicitly. (The *tail* is the rare, extreme outcomes.) 99% of the expected
cost per attempt is in 5% of attempts. So a *safety envelope*, a set of limits that keeps the
robot out of dangerous situations, is worth more than an accuracy improvement.

Do not buy human demonstration video expecting cheap real-world data. It is the most expensive
source per real-equivalent trajectory in the table.

## 11. Common Mistakes

**Treating the planning horizon as a hyperparameter.** (A *hyperparameter* is a setting you
choose before training.) The horizon is not yours to choose. It falls out of the per-step error.

**Improving the dynamics model to get more horizon.** That gives 0.03 horizon per unit cost, the
worst option available.

**Applying model-based planning to long-horizon tasks.** You get 0.4% coverage on a 900-step
task.

**Comparing data sources on cost per trajectory.** The transfer coefficient and the coverage cap
both matter more than the price tag.

**Budgeting embodied data in dollars.** The real limit is robot-days.

**Assuming more simulation always helps.** It caps at 55%, because the gap is systematic.

**Treating a physical failure like a retry.** 5% of attempts hold 99% of the expected cost.

## 12. Failure Modes

These are ways real projects go wrong.

**A planner that works in a demo and fails on the real task.** The decision depth is 24 and the
horizon is 5.

**A research programme that halves per-step error.** It buys two extra steps, at 4× the data.

**A fleet sized from a budget.** The team buys fifty robots and discovers a 51-month schedule
afterwards.

**A simulator improved by rendering quality.** It gains 0.03 of transfer for 1.9× the cost, and
the contact model stays unchanged.

**A sim-to-real programme with no measured transfer coefficient.** This is the one number that
divides the fleet, and nobody is measuring it.

**An unsafe outcome at 1%.** It contributes 900 of the 65.9 expected units. It is the row nobody
prices until it happens.

## 13. Alternatives

**Model-free control with closed-loop sensing.** *Model-free* means the system acts on what it
senses without predicting ahead. It skips the rollout entirely. This is the 2.16 row, and it is
the right answer whenever sensing is cheaper than prediction.

**Hierarchical decomposition.** It gives 2.57 horizon per unit cost. It is the reason long-horizon
tasks are done by breaking them up rather than by planning.

**Teleoperation for the remaining real data.** *Teleoperation* means a human controls the robot
remotely. It has transfer 1.00 at 22 trajectories per hour. It swaps robot-hours for human-hours,
and it is the only swap that beats the rate limit, at $31.00 each.

**Vision-language-action models trained on passive data**
({{cite:driess2023palme}}, {{cite:tong2022videomae}}). These are models that take in images and
language and output actions. *Passive* data is data recorded without the robot acting, such as
video. These models escape the rate limit and pay the transfer discount instead. This is the 18%
coverage row, and it is genuinely free compared with everything else.

**Better perception rather than better dynamics** ({{cite:ravi2024sam2}}). *Perception* is how
the system sees the current state. Better perception reduces the state error that feeds the
rollout. That error multiplies through the horizon rather than adding to it, so reducing it pays
off at every step.

## 14. Evaluation

Measure the per-step prediction error on *held-out* rollouts (ones the model never trained on) at
several horizons, and fit the amplification term. You need both numbers, and most teams report
only the first.

Measure your task's decision depth by counting the steps between a choice and its consequence.
Then compute coverage.

Run an A/B test: compare planning against a *reactive baseline* (a system that just responds to
what it sees) on the same task. If coverage is under 20%, expect no difference. If you do see
one, something else is going on.

Measure the transfer coefficient directly. Train on simulation only and evaluate on the real
robot. Compare that against a control trained only on real data, with the same number of
trajectories.

Record the full spread of outcomes of physical attempts, including the damage tail. The expected
cost is dominated by rows rare enough to be missing from a small sample. In plain words: if you
only try a few times, you may never see the rare disaster that dominates the cost.

## 15. Advanced Concepts

The rollout model treats per-step error as a constant, and it is not. Error is much larger near
contacts and sudden changes than in free motion through the air. So the effective horizon is not
one number. It is a spread of values across trajectories. The statistic that matters for planning
is something like the horizon at the 10th *percentile* (the value that only the worst 10% of
trajectories fall below), not the mean. **A planner that uses the mean horizon will be
over-confident exactly on the trajectories that involve contact**, and those are the ones the
task is about. Nothing here models that. It probably makes the {{sec:9-practical-example}}
coverage figures too optimistic.

The transfer coefficient is treated as a single number belonging to a simulator. Really it
belongs to a combination of three things: the simulator, the task and the policy. A simulator
that transfers well for reaching may transfer badly for *insertion* (fitting one part into
another). More awkwardly, transfer gets worse as the policy improves. A better policy works
closer to the edges where the simulator is wrong. That predicts $\tau$ falling over the course of
a project. It would make the fleet-size estimate in {{sec:9-practical-example}} optimistic, in
the same direction as everything else here.

There is an interaction between the two halves of this chapter that neither listing models. A
world model is itself trained on trajectories. So its per-step error depends on the same
rate-limited data that the second listing budgets for. And simulated trajectories train the world
model with the same transfer discount they carry everywhere else. **The horizon and the fleet
size are coupled through the data budget.** A joint optimisation would split trajectories between
two uses: reducing per-step error and training the policy. Nobody does that explicitly.

Finally, the damage tail interacts with data collection in a way that has no match elsewhere in
this book. *Exploration* (trying new things to learn from the results) is how a system learns. In
the physical world, exploration is exactly what produces the 5% of attempts that carry 99% of the
cost. **A safety envelope that prevents damage also prevents the data collection that would make
damage less likely.** That is a genuine trade-off, not a problem you can solve. It is the reason so
much of this field happens in simulation, despite the transfer discount.

## 16. Connection to Previous Chapters

{{eq:chain-accuracy-compounds}} from {{ch:rsn-cot}} is the same build-up of error, here in a
state space. The amplification term makes physical horizons shorter than token ones.

{{eq:reversibility-is-a-design-property}} from {{ch:ops-deployment}} is not a design property
here. 99% of the expected cost is in outcomes no architecture can undo.

{{eq:collapse-rate-is-set-by-the-real-data-fraction}} from {{ch:res-continual}} is the
simulator's coverage cap. A source that is not the world stops supplying information about it.

{{eq:coverage-is-a-union-not-a-sum}} from {{ch:ev-framework}} is why the data sources' caps do
not add up to one, and why the remaining share has to be real.

## 17. Exercises

1. Measure per-step error and amplification on your dynamics model. Compute the usable horizon at
   your tolerance.

2. Count the decision depth for three tasks in your area. Compute coverage for each.

3. Rank the ways of extending the horizon by horizon per unit cost for your system. Where does a
   better model rank?

4. Measure your simulator's transfer coefficient against a control trained on real data.

5. Compute the fleet size and schedule implied by the real data you still need.

6. Model per-step error as changing along each trajectory, as in {{sec:15-advanced-concepts}}.
   Recompute coverage at the 10th percentile rather than the mean.

## 18. Interview Questions

1. How far ahead can this world model usefully plan, and how do you know?

2. Our dynamics model got twice as accurate. What did that buy?

3. Why do long-horizon robot tasks get broken into pieces rather than planned?

4. We have budget for more data. How much faster does that make us?

5. What is your simulator's transfer coefficient, and what does it cost you?

6. Why is a dropped object a different kind of error from a wrong token?

## 19. Research Questions

1. How does per-step error vary along a trajectory? What is the right horizon statistic for
   planning?

2. Does the sim-to-real transfer coefficient get worse as policies improve, and by how much?

3. What is the best joint split between collecting data for the world model and for the policy?

4. Can you design safety envelopes that keep the learning value of risky attempts?

## 20. Chapter Summary

A world model gives you a budget of rollout steps, and the per-step error sets that budget.

At a per-step error of 0.030, a rollout stays usable for **9** steps. At 0.003, it lasts **35**.
So a 10× error reduction costs **126×** the data and buys **3.9×** the horizon
({{eq:planning-horizon-is-set-by-per-step-error}}). The cost of each extra step rises to
**792.8** at the far end. Horizon is the expensive axis.

What the horizon is worth depends on the task's decision depth. Grasping needs 3 and gets 9: it
is **100% covered**, and planning is worth **0.4200**. Cooking needs 900 and gets 4: **0.4%**,
worth **0.0095** ({{eq:model-based-gain-is-bounded-by-the-usable-horizon}}). And every cheap way
to extend the horizon works by not needing it. Hierarchical actions give **2.57** per unit cost,
closed-loop sensing **2.16**, and a better model **0.03**.

Then comes the data, where embodiment stops looking like anything else in this book. A robot
produces **140** trajectories a day, and no budget changes that. 50 robots need **51 months**. A
thousand need **2.5** months and $78,000,000 of hardware
({{eq:embodied-data-is-rate-limited-not-cost-limited}}). Simulation escapes the rate limit and
pays a transfer discount instead: **0.24**, capped at **55%** coverage. After the cheap sources
are used up, **27%** of the requirement must be real, and that is **99%** of the money.

That makes the transfer coefficient the lever. The remaining real share is **59%** at 0.05,
against **14%** at 0.60 ({{eq:transfer-discount-sets-the-sim-real-mixture}}). **System
identification** raises it at **0.079** per unit cost. It is the best row available, and it
needs measurements rather than trajectories. Two hundred robots with the gap closed finish in
**6.6 months for $68,770,581**,
against $454,000,000 for an all-real programme.

And under all of it lies the imbalance that makes the field cautious. **99% of the expected cost
per attempt sits in the 5% of attempts that damage something**, and no architecture makes a
dropped object recoverable.

What runs through the chapter is that both halves reward not needing the expensive thing. You
extend the horizon by shortening the sequence, not by predicting better. You shrink the fleet by
measuring the robot, not by running it. In each case the direct approach (a better model, more
robots) is available and expensive. It is roughly two orders of magnitude, about a hundred times,
worse per unit than the indirect one.

Carry this forward: **coverage decides whether planning helps**, and **the transfer coefficient
divides the fleet**.

## 21. Further Reading

- {{cite:ha2018worldmodels}} — learning a compact dynamics model and planning inside it.
- {{cite:driess2023palme}} — connecting a language model to what a robot sees and does.
- {{cite:tong2022videomae}} — learning from passive video, the source with the best
  real-equivalent per dollar and the lowest transfer.
- {{cite:ravi2024sam2}} — *segmentation* (outlining objects in an image) and tracking, which
  reduce the state error that feeds every rollout.
