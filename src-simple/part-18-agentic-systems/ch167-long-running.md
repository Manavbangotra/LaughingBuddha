---
id: as-long-running
number: 167
part: XVIII
tier: full
status: draft
requires: [replay-needs-idempotence, state-must-be-sufficient,
           checkpoints-cap-the-exponent, habituation]
provides: [horizon-changes-the-failure, recovery-converts-failure-to-cost,
           drift-is-silent, revalidation-is-cheapest,
           placement-beats-frequency, oversight-has-a-horizon-limit,
           oversight-decays-in-frequency]
citations: [cemri2025mast, liu2024agentbench, zhou2024webarena,
            shinn2023reflexion, greshake2023indirect, yao2023react]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Explain why the main way a long-running workflow fails is not the same as the main way a
  short one fails. A *workflow* here is a job an agent carries out over many steps.
- Say what recovery really buys you. *Recovery* means retrying a step that failed. You will also
  say what it turns a step failure into.
- Recognise *silent drift* as the failure that produces no error message at all.
- Plan when to *re-validate* your assumptions (check again whether they still hold), and defend
  the gap you chose between checks.
- Place human oversight according to how much a step matters, not according to how often you
  pause. The measurements say this is worth as much as a review budget eight times larger.

## 2. Why This Matters

Everything before this chapter measured runs that lasted seconds or minutes. This chapter is
about runs that last days. Think of a research task that reads a hundred sources, a migration
that changes ten thousand files, or a monitoring agent that watches a system for a week.

Most people carry over an intuition from short runs. They think a long run is just a short run
with more steps. So, they think, the thing to fix is how reliable each step is. That intuition
breaks at once, and simple arithmetic shows why. Say each step succeeds $98.5\%$ of the time.
Then a $300$-step run gets all the way through only $1\%$ of the time. In plain words: tiny
per-step risks multiply, and over hundreds of steps they almost guarantee a failure. **A
long-running system is only possible at all because {{ch:ag-recovery}} exists.** A failed step
is retried instead of ending the run.

Recovery does not remove step failure. It turns it into spending: each retry uses up part of
the budget ({{eq:recovery-converts-failure-to-cost}}). Once the budget can absorb that, the
thing that limits you is something else entirely.

{{sec:9-practical-example}} measures what that something else is. With a generous budget,
running out of budget (*exhaustion*) is $0.0\%$ of outcomes at every horizon tested. (The
*horizon* is how many steps the run needs.) **Silent drift** is a different story. Drift means
an assumption made early stopped being true, and the run carried on confidently on top of it.
Drift is $94.3\%$ of failures at horizon $10$. It is still $43.7\%$ of failures at horizon
$1000$.

A drifted run *finishes*. Every step reported success. The answer is wrong because a premise
(something the run took as true) expired around step forty, and nothing ever looked again.

The fix is so cheap it is almost embarrassing. Re-checking assumptions takes a horizon-$300$ run
from $0.7\%$ correct to $76.8\%$ correct. The cost is about $50\%$ more steps. In plain words:
you pay for half a run extra, and go from almost always wrong to right three times in four.

The second listing finds the same pattern in human oversight. Twelve pauses placed just before
steps that matter work as well as a hundred pauses spread evenly
({{eq:placement-beats-frequency}}). The reason is *habituation*, from {{ch:ag-termination}}: a
person asked to approve things over and over stops paying attention. That wipes out most of the
value of asking often.

## 3. Prerequisites

{{ch:as-state-machines}} gives you *durability*: saving the run's state so it survives a
restart. Without it, nothing in this chapter survives a restart. That chapter also found that
the record of what has already been tried matters most. This applies even more strongly over
days than over minutes.

The retry from {{ch:ag-recovery}} is what makes a long horizon possible.
{{eq:recovery-converts-failure-to-cost}} is that chapter's mechanism restated as a claim about
money and budget.

The budget from {{ch:ag-termination}} is the resource that retry uses up. That chapter's
*human-in-the-loop gate* (a point where the run stops and waits for a person to approve) is what
{{sec:9-practical-example}}'s second listing places.

{{ch:ag-termination}}'s {{eq:habituation}} is the limit that makes placement matter. It says the
attention a person gives each pause falls as the pauses get more frequent.

## 4. Intuitive Explanation

Picture an agent given a week to migrate a codebase.

On day one it reads the build configuration and builds a picture in its head. This project uses
a certain test runner. This module is the one everything depends on. This API is the one being
replaced. Everything the agent does afterwards rests on that picture.

On day three, someone merges a change to the build configuration.

Nothing in the agent's loop notices. There is no error. Every later step succeeds: it edits
files, runs commands, and gets exit code zero (the signal that a command worked). It is doing
correct work for a world that no longer exists. It will keep going until it finishes and hands
you something that does not build.

That is drift, and it is the typical failure of a long horizon. It is hidden in exactly the way
short-horizon failures are visible. A short-horizon failure throws an error. Drift returns
success.

Why does drift dominate? Because the other ways of failing get handled. Step failures are
retried, which is what recovery is for. Running out of budget is watched, because it costs money
and dashboards show money. Nobody watches "the premises this run was working from", because
there is no such field anywhere.

And your exposure to drift grows with the horizon in a way per-step reliability does not. Each
extra step is another chance for the world to change underneath you. Staleness is also *sticky*:
once a premise expires, it stays expired. So the chance of finishing on at least one stale
premise rises much faster than the chance of any single step failing. In plain words: a
step failure is a puddle you step out of; a stale premise is mud that stays on your shoes for the
rest of the walk.

The fix is to look again. Every so often, re-read the things you assumed and check they still
hold. It costs a step. {{sec:9-practical-example}} prices this at about $50\%$ more steps for a
$76$-point swing in correctness. That is the best trade measured anywhere in this part of the
book.

Then comes the second question: where does a human fit in?

The instinct is to pause more often for approval on a long run, because more can go wrong. That
instinct is wrong, for the reason {{ch:ag-security}} found: a reviewer who is asked constantly
stops reading. In {{sec:9-practical-example}}'s model, a reviewer who catches $85\%$ of problems
when paying attention drops to $4.8\%$ when asked at every step. On top of that, the $200$
pauses cost $800$ hours of real waiting time.

So asking more often does not work. What works is *placement*: choosing where to ask. Ask
before the steps where being off course actually costs something. These are the irreversible
steps, which is {{ch:ag-security}}'s own test. Twelve such pauses matched a hundred evenly
spaced ones, at an eighth of the delay. The reason: an evenly spaced pause interrupts at a
random moment, and most moments do not matter yet.

## 5. Formal Explanation

Now the same ideas with symbols. Let a run have horizon $H$ (the number of steps it needs) and
per-step success probability $p$. Let $q \ll 1-p$ be a small probability of a hard failure that
retry cannot fix. Without retry, the chance of finishing is $p^H$: you need every step to work,
so you multiply. With retry and a budget $B$ (the most steps you will pay for), finishing depends
instead on whether the expected work fits inside the budget:

$$\mathbb{E}[\text{steps}] = \frac{H}{p}, \qquad \Pr[\text{exhausted}] = \Pr\!\left[\text{Neg-Binom}(H, p) > B\right]$$ (eq:recovery-converts-failure-to-cost)

The left part says you expect to need H divided by p steps in total, because some get retried.
The right part uses the *negative binomial* distribution, which counts how many tries you need
to get H successes. Exhaustion is the chance that this count goes past the budget.

Suppose you set the budget as $B = \beta H$, a multiple of the horizon, with $\beta > 1/p$. Then
the chance of exhaustion is small, and it shrinks as $H$ grows, because long runs average out
(statisticians call this *concentration*). **Recovery turns a multiplying reliability problem
into an adding budget problem**, and the adding one is easy. In plain words: instead of needing
every step to be lucky, you just need enough spare budget for the unlucky ones.

Now drift. Let the run depend on $A$ standing assumptions. Each one expires with probability
$\delta$ per step. Without any fix, staleness is *absorbing*: once you enter the stale state,
you never leave it. So:

$$\Pr[\text{stale at } H] = 1 - (1-\delta)^{AH}$$ (eq:drift-is-silent)

This reads: the chance of being stale by the end is one minus the chance that none of the A
assumptions expired in any of the H steps.

Compare how the two risks grow. Step failure enters as $p^H$ only *without* recovery. With
recovery it only shows up as a small wobble, of size about $\sqrt{H}$, around $H/p$. Drift
enters as $\delta A H$ in the exponent no matter what. So:

$$\lim_{H \to \infty} \frac{\Pr[\text{drift}]}{\Pr[\text{exhausted}]} \to \infty$$ (eq:horizon-changes-the-failure)

In plain words: as runs get longer, drift becomes infinitely more likely than running out of
budget. **The main failure mode changes with the horizon.** This is not a matter of tuning some
setting. It follows from the fact that recovery handles one risk and nothing handles the other.

Now add re-validation every $\kappa$ steps, where each check repairs a stale premise with
probability $\rho$. This makes staleness *non-absorbing*: you can now leave the stale state. In
the long run, the share of time spent stale becomes roughly:

$$\pi_{\text{stale}} \approx \frac{\delta A \kappa}{\delta A \kappa + \rho}$$ (eq:revalidation-is-cheapest)

This grows in a straight line with $\kappa$, the gap between checks, when $\kappa$ is small. The cost is $H/\kappa$
extra steps. So the benefit is *first-order* in $\kappa$ (it changes in direct proportion to it),
while the cost is $O(1/\kappa)$ (it goes like one over the gap). For cheap checks, the best choice
is the smallest feasible $\kappa$, the smallest gap you can manage. That is what {{sec:9-practical-example}} finds. It is also
why the usual instinct, "there must be a trade-off somewhere in the middle", misleads you here.

Now oversight. Let a gate fire on a set $G \subseteq \{1..H\}$ of steps, with
$|G| = g$ pauses in total. Let the reviewer's catch rate fall as they are asked more often:

$$c(g) = \frac{c_0}{1 + g/g_{1/2}}$$ (eq:oversight-decays-in-frequency)

Here c-zero is the catch rate of a fresh, attentive reviewer. The other constant in the
denominator is the number of pauses at which the catch rate has fallen to half.

Harm happens when a run that has gone off course reaches a step that matters (a *consequential*
step). The expected number of catches before harm is $\sum_{t \in G} c(g)\Pr[\text{off at } t]$.
But the *useful* catches are only the ones that happen after the run goes off course and before
it reaches a consequential step. A uniform $G$ (evenly spaced pauses) spreads its pauses in proportion to $H$, across
the whole horizon. A $G$ focused on consequential steps puts all of them in the window that
matters:

$$\frac{\text{useful}(G_{\text{targeted}})}{\text{useful}(G_{\text{uniform}})} \approx \frac{1}{\Pr[\text{consequential}]}$$ (eq:placement-beats-frequency)

When $6\%$ of steps are consequential, that is a factor of about $16$ in value per pause. In
plain words: if only six steps in a hundred matter, an evenly placed pause lands on a step that
matters only about one time in sixteen. This is the mechanism behind the eightfold budget match
that was measured.

Finally, a limit. Since $c(g) \to 0$ as $g$ grows, and the chance of harm rises with $H$,
there is some horizon $H^{*}$ beyond which no gate schedule can keep harm below a target:

$$\exists\, H^{*} : \forall G,\ \Pr[\text{harm}] > \tau \quad \text{for } H > H^{*}$$ (eq:oversight-has-a-horizon-limit)

This reads: there exists a horizon such that, for every possible set of gates, the chance of
harm is above the target tau once the run is longer than that horizon. **Oversight based on
gates has a horizon past which it does not work at any budget.**

## 6. Mathematical Foundation

Three lessons come out of the maths.

**Choosing the budget size is not the interesting decision.** From
{{eq:recovery-converts-failure-to-cost}}, once $\beta > 1/p$ with some margin, exhaustion
becomes very unlikely, and extra budget buys nothing.
{{sec:9-practical-example}} confirms it: $0.0\%$ exhausted at $\beta = 1.6$ across every
horizon. Teams tune the budget because they can see it on a bill. The measurements say it is the
wrong dial once it is roughly right.

**The best re-validation gap sits at the extreme unless checks are expensive.** In
{{eq:revalidation-is-cheapest}}, the benefit grows in direct proportion to the gap and the cost
goes like one over the gap. That puts the best choice at the smallest $\kappa$ whenever a check
costs $O(1)$ steps (a small, fixed number of steps). The best gap moves inward only when a check
costs a fixed fraction of the whole job. Re-running an expensive query is an example. Working
out which case you are in takes one line of arithmetic, and it decides the whole schedule.

**The value of placement grows as consequential steps get rarer.** From
{{eq:placement-beats-frequency}}, the sparser the consequential steps, the bigger the advantage
of targeting. That is because an even schedule wastes a larger share of its pauses. A workflow
where every step is irreversible gains nothing from targeting. One where $1\%$ of steps matter
gains a huge amount. This *consequence density* (the share of steps that matter) is something
you can measure from a *trace*, the log of what a run actually did.

## 7. Internal Mechanics

### 7.1 What a re-validation actually checks

"Re-validate your assumptions" is only something you can act on if the assumptions are written
down. Writing them down is the real work.

```mermaid {#fig:revalidation caption="Assumptions recorded at the moment they are formed, and re-checked on a schedule. The check is cheap; recording what to check is the design work."}
flowchart TD
    A[step forms a premise] --> R[record: source, value, how to recheck]
    R --> W[work continues]
    W --> C{recheck due?}
    C -- no --> W
    C -- yes --> V[re-read source]
    V --> M{still equal?}
    M -- yes --> W
    M -- no --> P[repair: replan from current truth]
    P --> W
```

The record has three parts: where the fact came from, what value was seen, and how to read it
again. A premise with no way to re-read it cannot be re-validated. So the rule is to refuse to
record one. If you cannot say how you would check it again, you have an assumption you cannot
manage.

This is {{ch:ag-memory}}'s scratchpad (the agent's working notes) with a freshness field added.
{{ch:as-state-machines}} says it must be durable. Otherwise a resume after a crash loses the
whole mechanism.

### 7.2 Why drift is absorbing and why that is the whole problem

A step failure is *transient*: it happens, you retry, and the state is unchanged. A stale
premise is *absorbing*: once it expires, every later step inherits it, and nothing in the loop
makes it valid again.

That difference is the whole reason {{eq:horizon-changes-the-failure}} holds. Transient
failures do not pile up when you retry. Absorbing ones pile up no matter what you do.
Re-validation is exactly the operation that turns the absorbing state into a non-absorbing one.
That is why its effect is so large compared with its cost. In plain words: a retry fixes a
stumble, but only looking again fixes a wrong map.

### 7.3 Consequence density, and how to measure it

To target gates you need a definition of "consequential". The useful one is
{{ch:ag-termination}}'s: irreversible, or expensive to undo. Writing to outside systems, sending
messages, moving money, destroying resources.

That is a property of the *tool*, not of the step. So it is a column in the same audit
{{ch:as-state-machines}} asked for on *idempotence* (whether running something twice has the
same effect as running it once). Both questions — is this idempotent, is this reversible — are
answered once per tool. The first drives durability. The second drives oversight.

Consequence density is then the share of steps in a typical trace that call such a tool.
{{eq:placement-beats-frequency}} says the lower it is, the more targeting is worth.

### 7.4 Batching gates so the human sees a decision, not a step

A targeted gate still interrupts. And a person interrupted for a single tool call has no context
to judge it. The practical answer is to *batch*: pause before a *group* of consequential steps
and show the plan for that whole group.

You give up a little fine detail and gain a lot of reviewability. It also lowers $g$ in
{{eq:oversight-decays-in-frequency}}, which raises the catch rate on the pauses that remain. It
is the same argument {{ch:ag-planning}} made for checking whole segments of a plan rather than
single steps.

### 7.5 What to do past the oversight horizon

{{eq:oversight-has-a-horizon-limit}} says gates stop working past some $H^{*}$.
{{sec:9-practical-example}} finds every design at or under $1.2\%$ success by horizon $600$.

There are three responses, best first. **Shorten the horizon** by splitting the work into
separate runs that each finish, report and stop. This is {{ch:ag-planning}}'s decomposition
turning up for a third reason. **Lower the consequence density** by making steps reversible.
That moves the point at which harm happens, instead of trying to raise the catch rate.
**Re-validate rather than gate**, because the first listing's mechanism does not suffer from
habituation. An automated freshness check catches just as well on its thousandth run as on its
first.

That last point is the one to remember: **automated re-validation scales with the horizon, and
human gates do not.**

### 7.6 Wall-clock is a first-class cost here

*Wall-clock* time is real time passing, as on a clock on the wall. A pause that costs four hours
of waiting for a person is invisible in every metric this book has used so far. All of those
count steps or tokens.

On a long-running workflow, it is often the biggest cost. {{sec:9-practical-example}}'s
pause-at-every-step schedule costs $800$ hours — five weeks — of delay, on a run whose computing
takes minutes. **A design that is cheap in tokens and expensive in wall-clock will be abandoned
by its users.** And the abandonment will be recorded as a product problem rather than a design
problem.

### 7.7 Drift in the environment versus drift in the goal

Two different things go stale, and they need different fixes.

**Environment drift** is what the listings model: a fact about the world changed.
Re-validation fixes it, because you can read the world again.

**Goal drift** is when the run's own understanding of what it was asked to do wears down. This
happens as the goal gets summarised and the run gets resumed. {{ch:as-state-machines}} found
that leaving out the exact original wording of the goal costs $10$ points. Re-validation cannot
fix goal drift, because there is no outside source to re-read. Only a durable, word-for-word copy
of the goal can. Storing it is the whole fix, and it is one field.

### 7.8 Autonomy is a claim about the oversight schedule, not the agent

People use "autonomous" as if it were a property of a system. It is more useful as a description
of one number: how much consequential action happens between human decisions.

Read that way, the designs in {{sec:9-practical-example}} are all autonomous to different
degrees. The degree is set by the gate schedule, not by anything about the model. A run with a
gate before every consequential step is supervised, however capable the agent is. A run with
gates every fifty steps is autonomous across those fifty, however cautious it is.

This matters because autonomy is usually discussed as a capability threshold: either the model
is good enough to be trusted, or it is not. The measurements say that question is badly posed.
The quantity that matters is the *expected consequence between decisions*. That is consequence
density multiplied by gate spacing, and both are design choices.

It also gives you a rule for increasing autonomy safely. Widen the gate spacing only as fast as
you lower the consequence density. A system that made every step reversible could run
unsupervised for a very long time at the same expected harm as a tightly gated irreversible one.
That is a more practical plan than waiting for a capability threshold. It is also the one
{{sec:7-internal-mechanics}} recommends past the oversight horizon.

The consequence is uncomfortable for how these systems are usually sold. **Saying a workflow is
autonomous is saying how much irreversible action it takes with nobody watching.** You can check
that from a trace instead of taking it on faith.

## 8. Implementation

There are two listings. The first breaks long-horizon failure into its parts and prices
re-validation. The second places human oversight and compares placement against frequency.

```python {tier=A name=horizon-changes-the-failure}
"""What actually fails as the horizon gets longer.

Short-horizon agents fail because a step fails: ch:ag-loop's per-step reliability
compounds and the run dies. That framing does not survive a long horizon, for a
reason worth stating first.

At 98.5% per step, a 300-step run completes 1% of the time. A long-running system
is therefore only possible at all because ch:ag-recovery exists: a failed step is
RETRIED rather than fatal. Recovery does not make step failure go away -- it
converts it into budget consumption (eq:recovery-converts-failure-to-cost).

So the three things that can end a long run are:

  exhaustion   retries and work exceed ch:ag-termination's budget
  drift        an assumption made early stopped being true, and the run continued
               confidently on a stale premise -- every step 'succeeded'
  step failure a step fails in a way retry cannot fix

They scale differently in the horizon, so the dominant one changes
(eq:horizon-changes-the-failure).
"""
import numpy as np

rng = np.random.default_rng(3571)

M = 40000
P_STEP = 0.97           # per-step success; a failure is retried, not fatal
P_HARD = 0.0008         # per-step chance the failure is unrecoverable
P_INVALIDATE = 0.0025   # per-step chance a given standing assumption goes stale
N_ASSUME = 6
BUDGET_MULT = 1.6       # budget as a multiple of the nominal horizon


def run(horizon, m=M, recheck=0, p_step=P_STEP, p_inv=P_INVALIDATE,
        budget_mult=BUDGET_MULT, repair=0.9, recheck_cost=1):
    """Walk `horizon` steps under a budget. A failed step is retried and costs
    budget; a hard failure ends the run. Independently, standing assumptions go
    stale silently -- a run that finishes on a stale assumption produces a wrong
    answer with no error anywhere. A recheck re-validates and mostly repairs."""
    budget = int(horizon * budget_mult)
    alive = np.ones(m, dtype=bool)
    stale = np.zeros(m, dtype=bool)
    pos = np.zeros(m, dtype=np.int64)
    used = np.zeros(m, dtype=np.int64)
    hard = np.zeros(m, dtype=bool)
    for t in range(budget):
        live = alive & (pos < horizon) & (used < budget)
        idx = np.flatnonzero(live)
        if not len(idx):
            break
        used[idx] += 1
        # A hard failure is unrecoverable; a soft one just costs this step.
        h = rng.random(len(idx)) < P_HARD
        alive[idx[h]] = False
        hard[idx[h]] = True
        rest = idx[~h]
        good = rest[rng.random(len(rest)) < p_step]
        pos[good] += 1
        # Assumptions go stale as wall-clock passes, whether or not work advanced.
        went = rng.random(len(rest)) < (1 - (1 - p_inv) ** N_ASSUME)
        stale[rest[went]] = True
        if recheck and ((t + 1) % recheck == 0):
            fixed = rng.random(len(rest)) < repair
            stale[rest[fixed]] = False
            used[rest] += recheck_cost
    finished = alive & (pos >= horizon)
    correct = finished & ~stale
    exhausted = alive & (pos < horizon)
    return (float(correct.mean()), float((finished & stale).mean()),
            float(exhausted.mean()), float(hard.mean()), float(used.mean()))


HORIZONS = [10, 30, 100, 300, 1000]

print(f"{M:,} runs. Per-step success {P_STEP:.0%} with retry, {P_HARD:.2%} chance")
print(f"a failure is unrecoverable, {N_ASSUME} standing assumptions each going")
print(f"stale at {P_INVALIDATE:.2%} per step, budget {BUDGET_MULT:.1f}x horizon.")
print()
print(f"{'horizon':>9}{'correct':>10}{'silent drift':>14}{'exhausted':>11}"
      f"{'hard failure':>14}")
print("-" * 58)
base = {}
for h in HORIZONS:
    r = run(h)
    base[h] = r
    print(f"{h:>9}{r[0]:>10.1%}{r[1]:>14.1%}{r[2]:>11.1%}{r[3]:>14.1%}")

print()
print()
print("As a share of the FAILURES, which is the view that says what to work on.")
print()
print(f"{'horizon':>9}{'silent drift':>15}{'exhausted':>12}{'hard failure':>15}")
print("-" * 51)
share = {}
for h in HORIZONS:
    r = base[h]
    tot = r[1] + r[2] + r[3]
    row = (r[1] / tot, r[2] / tot, r[3] / tot)
    share[h] = row
    print(f"{h:>9}{row[0]:>15.1%}{row[1]:>12.1%}{row[2]:>15.1%}")

print()
print()
print("Rechecking assumptions repairs drift and costs budget. Sweeping the")
print("interval at horizon 300:")
print()
print(f"{'recheck every':>15}{'correct':>10}{'silent drift':>14}"
      f"{'exhausted':>11}{'steps used':>12}")
print("-" * 62)
rc = {}
for k in (0, 100, 50, 25, 10, 5, 2):
    r = run(300, recheck=k)
    rc[k] = r
    label = "never" if k == 0 else str(k)
    print(f"{label:>15}{r[0]:>10.1%}{r[1]:>14.1%}{r[2]:>11.1%}{r[4]:>12.0f}")

print()
print()
print("The optimum moves with the horizon: a longer run has more to go stale and")
print("less budget slack to spend on checking.")
print()
print(f"{'horizon':>9}{'never':>9}{'every 50':>11}{'every 25':>11}"
      f"{'every 10':>11}{'every 5':>10}{'best':>11}")
print("-" * 72)
opt = {}
INTERVALS = (0, 50, 25, 10, 5)
NAMES = ["never", "every 50", "every 25", "every 10", "every 5"]
for h in (30, 100, 300, 1000):
    row = [run(h, recheck=k)[0] for k in INTERVALS]
    best = NAMES[int(np.argmax(row))]
    opt[h] = (row, best)
    print(f"{h:>9}" + "".join(f"{v:>{w}.1%}" for v, w in
                              zip(row, (9, 11, 11, 11, 10))) + f"{best:>11}")

print()
print()
print("And against the rate the world changes, which is a property of the")
print("environment rather than of the agent. Horizon 300:")
print()
print(f"{'staleness rate':>16}{'never':>9}{'every 25':>11}{'every 10':>11}"
      f"{'best gain':>12}")
print("-" * 59)
sw = {}
for pi in (0.0005, 0.0025, 0.008, 0.02):
    row = [run(300, recheck=k, p_inv=pi)[0] for k in (0, 25, 10)]
    sw[pi] = row
    print(f"{pi:>16.2%}{row[0]:>9.1%}{row[1]:>11.1%}{row[2]:>11.1%}"
          f"{max(row[1:]) - row[0]:>+12.1%}")

print(f"""
The first table's most useful column is the one that stays near zero. EXHAUSTED is
{base[300][2]:.1%} at horizon 300 and {base[1000][2]:.1%} at 1000, because a
{BUDGET_MULT:.1f}x budget absorbs the retries comfortably.

That is worth stating plainly, because budget is the thing long-running systems are
usually tuned on. **With recovery in place, the budget is not what binds** -- it is
what converts step failure into a cost you can afford
(eq:recovery-converts-failure-to-cost).

What binds instead is the second column. At horizon {10}, silent drift is
{share[10][0]:.1%} of all failures. At {100} it is {share[100][0]:.1%}. At
{1000} it is {share[1000][0]:.1%}, having handed the lead to unrecoverable step
failure at {share[1000][2]:.1%}.

**The dominant failure mode changes with the horizon** (eq:horizon-changes-the-
failure), and for the range most production workflows live in -- tens to a few
hundred steps -- it is the one that produces no error at all. A drifted run
completes. Every step returned success. The answer is wrong because a premise
stopped being true somewhere around step 40 and nothing looked again.

The third table is the fix, and the size of it is the point. At horizon 300,
never rechecking gives {rc[0][0]:.1%}; rechecking every 2 steps gives
{rc[2][0]:.1%}. Even rechecking every 100 steps -- twice in the whole run -- gets
{rc[100][0]:.1%}.

The cost is small: {rc[0][4]:.0f} steps against {rc[2][4]:.0f}, about
{rc[2][4] / rc[0][4] - 1:+.0%}, for a {rc[2][0] - rc[0][0]:+.1%} swing in
correctness. **Re-validating assumptions is the cheapest intervention in this
chapter by a wide margin**, and almost nothing does it, because there is no error
to prompt it.

The fourth table looked like it would show an interior optimum and does not. The
most frequent interval tested wins at every horizon up to 1000. **At these
parameters there is no rechecking frequency that is too often** -- the budget cost
of a check is simply much smaller than the expected cost of continuing on a stale
premise.

That will not hold if a recheck is expensive; if re-validating means re-running a
query that costs as much as the work itself, the optimum moves inward and has to be
computed. But the default should be to check far more often than feels necessary,
because the failure it prevents is invisible until the end.

The last table shows the value peaking in the middle, which is the least obvious
result here. Rechecking is worth {sw[0.0005][1] - sw[0.0005][0]:+.1%} when the world
changes at {0.0005:.2%} per step, {sw[0.0025][2] - sw[0.0025][0]:+.1%} at
{0.0025:.2%}, and {sw[0.02][2] - sw[0.02][0]:+.1%} at {0.02:.2%}.

**Oversight of drift is worth most in a moderately unstable environment.** In a
stable one there is little to catch; in a violently unstable one the premise goes
stale again immediately after the check, and the right response is to shorten the
horizon rather than to check harder.""")
```

The second listing asks where the human should be.

```python {tier=A name=placement-beats-frequency}
"""Where to put the human in a run that lasts days.

ch:ag-termination put a human at the approval gate and ch:ag-security found the
gate habituates: a reviewer asked constantly approves reflexively, so the catch
rate per pause FALLS as pauses get more frequent.

A long-running workflow makes that worse in a way a short one does not. Each pause
costs wall-clock -- the human answers in hours, not milliseconds -- so pausing
often can mean the run takes a week. And the drift ch:as-long-running's first
listing measured is exactly what a human WOULD catch, if asked at the right moment.

So there are two questions, and only one of them is the one teams argue about:

  how often   pause every k steps -- the frequency question
  where       pause before consequential steps -- the placement question

This listing measures both (eq:placement-beats-frequency).
"""
import numpy as np

rng = np.random.default_rng(3607)

M = 40000
HORIZON = 200
P_WRONG = 0.010         # per-step chance the run goes off-course
P_CONSEQ = 0.06         # share of steps that are consequential (irreversible)
CATCH_0 = 0.85          # catch rate of an attentive reviewer
HALF = 12               # pauses per run at which attention has halved
HOURS = 4.0             # wall-clock hours a pause costs


def catch_rate(n_pauses):
    """ch:ag-termination's habituation: attention decays with how often you ask."""
    return CATCH_0 / (1.0 + n_pauses / HALF)


def run(every=0, placement="uniform", m=M, horizon=HORIZON, p_wrong=P_WRONG,
        conseq_only=False):
    """Walk the horizon. Off-course states accumulate; a pause may catch and
    repair one. `placement='targeted'` pauses only before consequential steps."""
    conseq = rng.random((m, horizon)) < P_CONSEQ
    if placement == "targeted":
        gate = conseq.copy()
    elif every:
        gate = np.zeros((m, horizon), dtype=bool)
        gate[:, ::every] = True
    else:
        gate = np.zeros((m, horizon), dtype=bool)
    n_pauses = gate.sum(1).mean()
    cr = catch_rate(n_pauses)
    off = np.zeros(m, dtype=bool)
    harm = np.zeros(m, dtype=bool)
    for t in range(horizon):
        went = rng.random(m) < p_wrong
        off |= went
        # A gate fires BEFORE the step, and may catch an off-course run.
        g = gate[:, t] & off
        caught = g & (rng.random(m) < cr)
        off &= ~caught
        # A consequential step taken while still off-course does real damage.
        harm |= off & conseq[:, t]
    return (float((~harm).mean()), float(off.mean()), float(n_pauses),
            float(n_pauses * HOURS), float(cr))


print(f"{M:,} runs of a {HORIZON}-step workflow. Each step has a {P_WRONG:.1%}")
print(f"chance of going off-course; {P_CONSEQ:.0%} of steps are consequential, and")
print(f"an off-course run reaching one does harm. An attentive reviewer catches")
print(f"{CATCH_0:.0%}, halving every {HALF} pauses per run (ch:ag-security).")
print()
print(f"{'pause every':>13}{'no harm':>10}{'pauses':>9}{'catch rate':>13}"
      f"{'delay (h)':>12}")
print("-" * 57)
freq = {}
for k in (0, 50, 25, 10, 5, 2, 1):
    r = run(every=k)
    freq[k] = r
    label = "never" if k == 0 else str(k)
    print(f"{label:>13}{r[0]:>10.1%}{r[2]:>9.1f}{r[4]:>13.1%}{r[3]:>12.0f}")

print()
print()
print("The same budget of human attention, spent on consequential steps only")
print("rather than uniformly. Both rows pause a similar number of times.")
print()
print(f"{'placement':>22}{'no harm':>10}{'pauses':>9}{'catch rate':>13}"
      f"{'delay (h)':>12}")
print("-" * 66)
tgt = run(placement="targeted")
# the uniform interval that produces the closest pause count
k_match = max(1, int(round(HORIZON / tgt[2])))
uni = run(every=k_match)
print(f"{('uniform, every ' + str(k_match)):>22}{uni[0]:>10.1%}{uni[2]:>9.1f}"
      f"{uni[4]:>13.1%}{uni[3]:>12.0f}")
print(f"{'targeted':>22}{tgt[0]:>10.1%}{tgt[2]:>9.1f}{tgt[4]:>13.1%}"
      f"{tgt[3]:>12.0f}")

print()
print()
print("Frequency against placement across horizons, since a longer run has more")
print("chances to drift and more consequential steps to reach.")
print()
print(f"{'horizon':>9}{'never':>9}{'uniform 10':>13}{'uniform 2':>12}"
      f"{'targeted':>11}{'best':>11}")
print("-" * 65)
hz = {}
for h in (50, 200, 600):
    row = (run(every=0, horizon=h)[0], run(every=10, horizon=h)[0],
           run(every=2, horizon=h)[0], run(placement="targeted", horizon=h)[0])
    names = ["never", "uniform 10", "uniform 2", "targeted"]
    hz[h] = (row, names[int(np.argmax(row))])
    print(f"{h:>9}{row[0]:>9.1%}{row[1]:>13.1%}{row[2]:>12.1%}{row[3]:>11.1%}"
          f"{hz[h][1]:>11}")

print()
print()
print("What habituation costs. Same designs, with the decay switched off -- an")
print("idealised reviewer whose attention never falls.")
print()
print(f"{'design':>16}{'with decay':>13}{'no decay':>11}{'loss':>10}")
print("-" * 50)
hab = {}
SAVE = HALF
for name, kw in [("uniform 10", dict(every=10)), ("uniform 2", dict(every=2)),
                 ("uniform 1", dict(every=1)),
                 ("targeted", dict(placement="targeted"))]:
    a = run(**kw)[0]
    globals()["HALF"] = 10 ** 9
    b = run(**kw)[0]
    globals()["HALF"] = SAVE
    hab[name] = (a, b)
    print(f"{name:>16}{a:>13.1%}{b:>11.1%}{a - b:>+10.1%}")

print(f"""
Read the first table as a cost curve rather than a benefit curve.

Going from never pausing to pausing every 50 steps buys
{freq[50][0] - freq[0][0]:+.1%}. Going from every 50 to every 1 -- a
{freq[1][2] / freq[50][2]:.0f}x increase in human interruptions and
{freq[1][3] - freq[50][3]:.0f} extra hours of wall-clock -- buys
{freq[1][0] - freq[50][0]:+.1%} more.

The reason is in the catch-rate column: {freq[50][4]:.1%} at every 50 and
{freq[1][4]:.1%} at every 1. **ch:ag-termination's habituation converts additional
oversight into additional noise**, and past a fairly early point the marginal pause
is close to worthless while its cost is undiminished.

The second table is the chapter's result, and it is about placement rather than
frequency.

Spending the SAME twelve pauses on consequential steps only gives
{tgt[0]:.1%} against the uniform schedule's {uni[0]:.1%}. Identical human cost,
identical habituation, {tgt[0] - uni[0]:+.1%} in harm avoided
(eq:placement-beats-frequency).

Better: targeted's {tgt[0]:.1%} on {tgt[2]:.0f} pauses beats uniform-every-2's
{freq[2][0]:.1%} on {freq[2][2]:.0f} pauses. **The targeted schedule matches an
eightfold larger review budget**, at {tgt[3]:.0f} hours of delay against
{freq[2][3]:.0f}.

The reason is structural rather than statistical. A uniform pause catches an
off-course run at a random moment, and most moments are ones where being off-course
costs nothing yet. A pause before a consequential step is asked exactly when the
answer matters -- it is ch:ag-termination's irreversibility criterion used as a
scheduling rule rather than as a policy.

The third table says the ordering holds across horizons, and it says something less
comfortable too. At horizon {600} every design is at or under
{max(hz[600][0]):.1%}. **Past some horizon, gate-based oversight cannot keep a run
on course at any review budget**, because the number of opportunities to drift
outgrows any schedule of checks. The response there is not more gates; it is the
first listing's re-validation, or a shorter horizon.

The last table prices habituation directly by switching it off. An idealised
reviewer whose attention never decayed would take uniform-every-1 to
{hab['uniform 1'][1]:.1%}; the real one gets {hab['uniform 1'][0]:.1%}, a loss of
{hab['uniform 1'][0] - hab['uniform 1'][1]:.1%}.

**Nearly all of the theoretical value of frequent oversight is destroyed by the
frequency itself.** That is the sharpest way to state why placement is the lever:
you cannot buy attention with volume, so the only remaining move is to spend the
attention you have where it changes an outcome.""")
```

## 9. Practical Example

The first listing runs workflows at horizons from $10$ to $1000$ steps. It uses retry, a
$1.6\times$ budget (one and a half times the minimum number of steps, plus a little), and six
standing assumptions. Each assumption expires with a chance of $0.25\%$ per step.

```
  horizon   correct  silent drift  exhausted  hard failure
----------------------------------------------------------
       10     84.8%         14.4%       0.0%          0.9%
      100     19.7%         72.2%       0.0%          8.1%
      300      0.8%         77.2%       0.0%         22.0%
     1000      0.0%         43.7%       0.0%         56.3%
```

The exhausted column is $0.0\%$ everywhere. **With recovery in place, the budget is not what
limits you** ({{eq:recovery-converts-failure-to-cost}}). The budget is what makes step failure
affordable.

As a share of failures:

```
  horizon   silent drift   exhausted   hard failure
---------------------------------------------------
       10          94.3%        0.0%           5.7%
      100          90.0%        0.0%          10.0%
      300          77.8%        0.0%          22.2%
     1000          43.7%        0.0%          56.3%
```

**The main failure mode changes with the horizon**
({{eq:horizon-changes-the-failure}}). Across the range of horizons most real workflows use, the
main failure is the one that produces no error at all.

Re-validation, at horizon $300$:

```
  recheck every   correct  silent drift  exhausted  steps used
--------------------------------------------------------------
          never      0.7%         76.9%       0.0%         273
            100     62.4%         15.7%       0.0%         276
             10     71.4%          6.5%       0.0%         301
              2     76.8%          0.9%       0.1%         410
```

Correctness goes from $0.7\%$ to $76.8\%$ for $50\%$ more steps. Even checking *twice in the
whole run* gets $62.4\%$. **Re-validating assumptions is the cheapest fix in this part of the
book** ({{eq:revalidation-is-cheapest}}). Almost no system does it, because there is no error to
prompt it.

When you sweep the gap between checks against the horizon, the most frequent option tested wins
everywhere:

```
  horizon    never   every 50   every 25   every 10   every 5       best
------------------------------------------------------------------------
       30    61.3%      61.2%      86.3%      94.7%     95.5%    every 5
      300     0.8%      64.1%      65.6%      71.3%     75.0%    every 5
     1000     0.0%      26.0%      37.1%      40.2%     42.1%    every 5
```

There is no best gap in the middle at these settings. That only changes if a check costs a large
share of the work itself.

And the value of checking peaks in the middle of the staleness range:

```
  staleness rate    never   every 25   every 10   best gain
-----------------------------------------------------------
           0.05%    30.9%      75.4%      76.9%      +46.0%
           0.25%     0.8%      65.6%      71.1%      +70.3%
           2.00%     0.0%      24.9%      43.8%      +43.8%
```

**Watching for drift is worth most in a moderately unstable environment.** In a wildly unstable
one, the premise expires again right after you check it. There, the answer is a shorter horizon,
not harder checking.

The second listing places a human. First, pausing more often:

```
  pause every   no harm   pauses   catch rate   delay (h)
---------------------------------------------------------
        never     15.8%      0.0        85.0%           0
           50     22.4%      4.0        63.8%          16
           10     32.3%     20.0        31.9%          80
            1     37.1%    200.0         4.8%         800
```

The catch rate falls from $63.8\%$ to $4.8\%$
({{eq:oversight-decays-in-frequency}}). **Habituation turns extra oversight into extra noise.**

Now spend the *same* twelve pauses by placement instead of by a fixed schedule:

```
             placement   no harm   pauses   catch rate   delay (h)
------------------------------------------------------------------
     uniform, every 17     29.9%     12.0        42.5%          48
              targeted     37.0%     12.0        42.5%          48
```

That is $+7.1$ points at the same human cost. And targeted's $37.0\%$ on twelve pauses matches
uniform-every-2's $35.7\%$ on a hundred. It does so at $48$ hours of delay against $400$. **The
targeted schedule matches a review budget eight times larger**
({{eq:placement-beats-frequency}}).

Across horizons, with an uncomfortable last row:

```
  horizon    never   uniform 10   uniform 2   targeted       best
-----------------------------------------------------------------
       50    71.0%        83.8%       89.3%      90.4%   targeted
      200    16.1%        32.3%       36.3%      37.1%   targeted
      600     0.3%         1.1%        1.1%       1.2%   targeted
```

**Past some horizon, oversight based on gates cannot keep a run on course at any review
budget** ({{eq:oversight-has-a-horizon-limit}}).

And here is habituation priced by switching it off:

```
          design   with decay   no decay      loss
--------------------------------------------------
      uniform 10        31.8%      57.2%    -25.4%
       uniform 1        36.6%      97.9%    -61.2%
        targeted        37.3%      78.1%    -40.8%
```

A perfect reviewer who never tired would take pause-at-every-step to $97.9\%$. The real one gets
$36.6\%$. **Nearly all the theoretical value of frequent oversight is destroyed by the frequency
itself.**

## 10. Production Considerations

Record every premise as (source, value, re-read procedure) at the moment you form it. Refuse to
record one if you cannot say how to check it again.

Re-validate on a schedule, much more often than feels necessary. The measurements say the
extreme (checking as often as possible) is best unless a check is expensive. Work out which case
you are in rather than guessing.

Set the budget once, comfortably above $1/p$, and stop tuning it. It is not what limits you.

Audit your tools for reversibility in the same pass as {{ch:as-state-machines}}'s idempotence
audit. Both questions are asked per tool, and both drive a scheduling decision.

Place gates before consequential steps rather than at fixed intervals. Batch them so the person
sees a decision rather than a single call.

Track wall-clock delay as a main metric. A design that is cheap in tokens but costs five weeks
of human waiting will be abandoned.

Store the exact original goal durably. It is the only fix for goal drift, and it is one field.

And measure your consequence density. It tells you how much targeting is worth before you build
it.

## 11. Common Mistakes

**Treating a long run as a short run with more steps.** The main failure mode is different, so
the fix is different too.

**Tuning the budget.** Once it comfortably exceeds $H/p$, extra budget buys nothing you can
measure.

**Assuming success means correctness.** A drifted run finishes with every step green.

**Pausing more often on long runs.** Because of habituation, this buys little and costs a huge
amount of wall-clock time.

**Gating evenly.** Most moments do not matter yet. A pause spent there is wasted attention that
you cannot spend later.

**Recording premises without a way to re-read them.** An assumption you cannot re-check is one
you cannot manage.

**Reporting wall-clock cost nowhere.** It is often the biggest cost, and it appears on no
dashboard this book has otherwise used.

## 12. Failure Modes

*Silent drift to a wrong answer.* The typical long-horizon failure: finished, green, wrong.

*Goal drift across resumes.* {{ch:as-state-machines}}'s missing word-for-word goal, getting
worse over days.

*Rubber-stamped approvals.* {{ch:ag-termination}}'s habituation at scale. Picture a reviewer
who has clicked "approve" four hundred times this week.

*Wall-clock abandonment.* A correct design nobody uses, because it takes a week.

*Runaway cost under retry.* The other side of {{eq:recovery-converts-failure-to-cost}}. If $p$
gets worse, retry turns that into spending rather than into failure. The alarm goes off on the
bill.

*Injection that persists over a long horizon.* {{cite:greshake2023indirect}}'s attack, where
hidden instructions planted in content the agent reads take over its behaviour. On a long run the
attack has days to sit in place and many chances to be retrieved.

## 13. Alternatives

**Shorter runs that report and stop.** This is the strongest alternative. Split the work so no
single run reaches the horizon where drift and oversight limits start to bite.

**Event-driven rather than long-polling.** Instead of checking again and again in a loop, the
agent sleeps and wakes up when something changes. Wall-clock time passes without steps piling
up. And the change itself is a signal to re-validate.

**Continuous re-planning.** {{cite:shinn2023reflexion}}'s reflection (the agent reviewing its own
work and adjusting), run on a timer rather than only after a failure. This covers re-validation
too, but at a higher cost.

**Automated invariant checks instead of human gates.** An *invariant* is a condition that should
always hold. Automatic checks of these do not suffer habituation. {{sec:7-internal-mechanics}}
argues that this is the property that matters past $H^{*}$.

**The human as author rather than approver.** Instead of gating a long autonomous run, the
person approves a plan once. The agent then carries out a bounded version of it. This is
{{ch:ag-planning}}'s plan-and-execute pattern used as a way of overseeing the run.

## 14. Evaluation

Measure drift directly. At the end of a run, re-read the premises it recorded and count how many
had expired. This is the only measurement of the main failure mode, and nothing gives it to you
by default.

Report the breakdown of failures — drift, exhaustion, hard failure — rather than one success
rate. The breakdown tells you which lever to pull.

Measure the catch rate per pause over time, not as one overall number. Habituation is a trend,
and an average hides it.

Track wall-clock delay alongside token cost.

Measure consequence density from real traces.

And test at the horizon you will actually run in production.
{{eq:horizon-changes-the-failure}} says a system tested at fifty steps tells you very little
about six hundred.

## 15. Advanced Concepts

**Adaptive re-validation gaps.** Check more often for premises that have turned out to change a
lot, and less often for stable ones. That turns one global $\kappa$ into a separate gap for each
premise. And you can measure how changeable each premise is from its own check history.
{{maturity:EMERGING}}.

**Attention budgets as an explicit resource.** {{eq:oversight-decays-in-frequency}} implies a
reviewer has a fixed total amount of catching they can do per period. Scheduling against that
directly — rather than against step counts — would turn oversight into a resource-sharing
problem with a known structure. Nothing does this yet.

**Estimating $H^{*}$ from a trace.** {{eq:oversight-has-a-horizon-limit}} only says such a
horizon exists. Working out where it falls for a given system would tell teams when to stop
adding gates and start splitting the work.

**Benchmarks that include drift.** {{cite:liu2024agentbench}} and {{cite:zhou2024webarena}}
test agents in environments that never change. So drift cannot happen, and the main long-horizon
failure cannot be measured by design. {{maturity:RESEARCH FRONTIER}}.

## 16. Connection to Previous Chapters

{{ch:ag-recovery}}'s retry is what makes long horizons possible. This chapter restates what it
buys: it turns a reliability problem into a cost.

{{ch:ag-termination}}'s budget turns out not to be the limit once it is roughly right. That is a
mild correction to that chapter's emphasis.

{{ch:ag-termination}}'s habituation is the limit that makes placement the lever. Its
irreversibility test is what the placement uses.

{{ch:as-state-machines}}'s durable word-for-word goal is the only fix for goal drift. Its tool
audit extends naturally to reversibility.

{{ch:ag-planning}}'s decomposition turns up here for a third separate reason: it is the answer
to the oversight horizon limit.

Coming up: {{ch:as-specialized}} looks at what changes when an agent is built for one particular
field. {{ch:as-failures}} returns to {{cite:cemri2025mast}}'s list of failure types, with this
chapter's failure modes as examples.

## 17. Exercises

1. Work out the probability of running out of budget from
   {{eq:recovery-converts-failure-to-cost}}. Find the $\beta$ at which it drops below $1\%$ for
   $H=300$, $p=0.97$.

2. Make re-validation expensive — say a check costs ten steps. Find where a best gap in the
   middle appears.

3. Give each premise its own changeability and build adaptive gaps. How much does that beat the
   best single global $\kappa$?

4. Compute $H^{*}$ numerically for the second listing's settings. Check the $600$-step row
   against it.

5. Model batched gates: pausing before groups of consequential steps. Does the lower $g$ recover
   enough catch rate to beat unbatched targeting?

6. Combine the two listings, with re-validation and targeted gates in one run. Check whether
   the effects add up, or whether re-validation makes gates unnecessary.

## 18. Interview Questions

1. Why does per-step reliability stop being the right thing to improve on a long run?

2. Your long-running agent finishes and returns a wrong answer, with no errors logged. What
   happened?

3. What does retry actually buy, and what does it turn step failure into?

4. Would you pause more often for approval on a week-long run than on an hour-long one?

5. You have a budget of twelve human approvals per run. Where do you put them?

6. At what point do you stop adding oversight gates, and what do you do instead?

## 19. Research Questions

1. Can you estimate how changeable a premise is well enough, while the run is going, to drive
   adaptive re-validation?

2. What is the right way to write down a reviewer's attention budget in maths, and can you
   schedule oversight against it?

3. Can $H^{*}$ be estimated from a trace rather than assumed?

4. How would an agent benchmark add controlled changes to its environment, and what would
   current systems score?

5. Past some horizon, does re-validation fully replace human gates? Or do the two catch
   completely different sets of failures?

## 20. Chapter Summary

Long-running workflows fail differently, and the difference comes from recovery. Retry turns
step failure into budget spending ({{eq:recovery-converts-failure-to-cost}}). With a
$1.6\times$ budget, exhaustion was $0.0\%$ at every horizon tested. **The budget is not what
limits you.**

What limits you is **silent drift**: $94.3\%$ of failures at horizon $10$, and $43.7\%$ at
$1000$ ({{eq:horizon-changes-the-failure}}). A drifted run finishes with every step green,
because a premise expired and nothing looked again ({{eq:drift-is-silent}}).

Re-validation fixes it, and cheaply. Horizon $300$ went from $0.7\%$ to $76.8\%$ correct for
about $50\%$ more steps. Even two checks in the whole run reached $62.4\%$
({{eq:revalidation-is-cheapest}}). At these settings, no gap between checks is too short. And
checking is worth most in a *moderately* unstable environment, not a wildly unstable one.

For human oversight, asking more often fails. The catch rate fell from $63.8\%$ to $4.8\%$ as
pauses went from four to two hundred, at $800$ hours of delay
({{eq:oversight-decays-in-frequency}}). **Placement is the lever.** Twelve pauses before
consequential steps matched a hundred evenly spaced ones at an eighth of the delay
({{eq:placement-beats-frequency}}). That is because an evenly spaced pause interrupts at a
moment when being off course does not yet cost anything.

And there is a limit. By horizon $600$, every gate design was at or under $1.2\%$. **Oversight
based on gates has a horizon past which it does not work at any budget**
({{eq:oversight-has-a-horizon-limit}}). Automated re-validation scales with the horizon. Human
attention does not.

## 21. Further Reading

{{cite:shinn2023reflexion}} for reflection as a way to recover. {{sec:13-alternatives}} treats
it as a more expensive, more general form of re-validation.

{{cite:liu2024agentbench}} and {{cite:zhou2024webarena}} for testing agents over long
horizons. Read them alongside {{sec:15-advanced-concepts}}'s point that their unchanging
environments make drift impossible to measure by design.

{{cite:cemri2025mast}} for the list of failure types that this chapter's failure modes are
examples of. {{cite:yao2023react}} for the agent loop whose step-by-step view this chapter argues
does not survive a long horizon.

{{ch:ag-termination}} for the habituation result, and {{ch:as-state-machines}} for the
durability without which none of this survives the first restart.
