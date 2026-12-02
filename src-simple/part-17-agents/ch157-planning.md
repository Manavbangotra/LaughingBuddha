---
id: ag-planning
number: 157
part: XVII
tier: full
status: draft
requires: [observation-informativeness, loop-is-not-a-chain, control-location]
provides: [disjoint-losses, drift-versus-quality, checkpoints-cap-the-exponent,
           checkpoint-is-a-classifier, budget-split-coupling,
           plan-as-structure]
citations: [liu2024agentbench, yao2023react, zhou2024webarena, gao2023pal,
            shinn2023reflexion, huang2024selfcorrect, sprague2024tocot]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Split a plan's failure into two *disjoint* losses — two separate losses that do
  not overlap. One is the plan being wrong. The other is the world having changed.
  You will work out which one is bigger for your task.
- Explain why improving plan quality and replanning more often cannot stand in for
  each other.
- State what a *checkpoint* (a point where you verify progress before moving on)
  does to the power that controls success. You will see why that is the biggest
  lever in this part of the book.
- Predict when adding checkpoints will make a system *worse*.
- Explain the reason for planning that survives the measurements. It is not
  accuracy.

## 2. Why This Matters

Planning is the technique people recommend most confidently in agent engineering.
It is also the one with the weakest measurements behind it. This chapter tries to
put a price on it, and gets two answers that point in opposite directions.

The first answer is discouraging. A plan is a prediction about a series of states
the agent has not seen yet. And it is made at the moment the agent knows least.
{{cite:liu2024agentbench}} finds that *long-horizon reasoning* (reasoning over many
steps ahead) is a main obstacle across eight test environments. So planning asks
models to do exactly what they are worst at, and then locks in the answer.
{{sec:9-practical-example}} measures a 12-step task with $90\%$ plan quality. It
completes only $11.4\%$ of the time — about one run in nine. Neither of the obvious
rescues wins outright. Better plans and more frequent replanning fix *disjoint*
losses. So which one is worth more depends entirely on which loss is bigger for
you.

The second answer is the most useful result in {{part:17}}. Cut the task into
segments, with a verified checkpoint between them. The same agent, the same
model, the same $90\%$ per step, goes from $48.7\%$ to $97.5\%$. Nothing about the
reasoning changed. What changed is the *exponent* — the power the per-step success
rate is raised to. An undivided task needs twelve successes in a row. A segmented
one needs two in a row, with retries allowed.

**Splitting the task beat improving the model from $90\%$ to $95\%$ per step**
($88.7\%$ against $78.7\%$). The advantage also grows with task length: from
$+15.5$ points at six steps to $+92.4$ at thirty-two.

Those two findings give the chapter its shape. *Planning as prediction* is a weak
lever, aimed at the hardest part of the problem. *Planning as structure* is the
strongest lever there is. And the structure that matters is not the list of
actions. It is the set of points where you can check where you are, and retry
from there.

There is a failure mode attached, and it is sudden rather than gradual. Give the
agent a step budget of $14$, and split a 12-step task into four segments. It
scores **zero**. The extra cost of the checkpoints does not fit in the budget, so
no run ever finishes. You have to choose the budget and the split together.

## 3. Prerequisites

You need {{ch:ag-what-is-an-agent}}'s observation that task length hurts more than
accuracy per step does. The whole second half of this chapter turns that
observation into a fix.

From {{ch:ag-react}} you need the *observation-informativeness* result: how often
what you learn at a step changes what you should do next. This chapter's "drift"
is the same quantity. The two chapters' listings agree, coming at it from
different directions.

From {{ch:ag-loop}} you need the stopping classifier and its two unequal errors. A
checkpoint is that classifier again. The *false-pass* direction — approving work
that is wrong — is the one that does the damage here too.

You also need {{ch:rsn-tool-assisted}}'s argument for *executable checks*: checks
you can run, such as tests. It shows up in {{sec:7-internal-mechanics}} as a
requirement, not just a suggestion.

## 4. Intuitive Explanation

There are two completely different things called planning. They are justified in
different ways.

The first is **planning as prediction**: work out the list of actions before you
start. Its appeal is obvious. You think once instead of at every step. Its
weakness is just as obvious once you say it. You are predicting a series of
states you have not seen, using the least information you will ever have about
the task. If the world does not match the prediction, the plan is not slightly
wrong. Every step after the mismatch is dealing with a situation that no longer
exists.

Two things can rescue it, and people usually present them as alternatives. Make
the plan better. Or rewrite it more often.

Here is the part worth taking to heart: **those two fix different problems, and
neither can do the other's job.**

Suppose the plan is perfect and the world *drifts* — it changes on its own. Every
step the planner wrote was right when written. The environment moved underneath
it. No amount of planning skill helps, because a better planner would have
written the same plan. Only replanning recovers.

Now suppose the plan is imperfect and the world is completely still. Rewriting the
plan just gives you a fresh attempt from the same flawed planner. It re-syncs with
a world that never moved. Replanning buys nothing. Only a better planner helps.

Think of a satnav. If the map is out of date, recalculating the route every minute
will not fix it; you need a better map. If the map is perfect but a road suddenly
closes, a better map does not help; you need to recalculate.

So the question "should I invest in plan quality or in replanning more often?" has
no general answer. It has an arithmetic answer: work out both losses and attack
the bigger one. {{sec:9-practical-example}} does the arithmetic and finds quality
winning at its settings. That is the opposite of what the outline for this chapter
expected. It is a useful reminder that the advice depends on the numbers, not on a
principle.

The second thing called planning is **planning as structure**. That is where the
real value is.

Think about what a twelve-step task asks of an agent: twelve things in a row, all
correct. At $90\%$ each, that is $0.9^{12}$, about $28\%$. Now put a checkpoint
after every second step. A checkpoint is something you can *verify*. If the pair
of steps went wrong, you retry just that pair, starting from a state you know is
good.

Now the task asks for two things in a row, six times, with retries. The power that
controls success is no longer the task length. It is the segment length. That is
why the measured jump is so large. It has nothing to do with the model getting
smarter about the plan. It is like saving your game after every level: one
mistake costs you a level, not the whole game.

Two costs come with this, and both matter.

A checkpoint has to be *checked*, and checking takes a call. So if you cut the
task too finely, you spend more on checking than the checking saves. There is a
best point. {{sec:9-practical-example}} finds twelve segments doing worse than six.

And a checkpoint is a classifier, with {{ch:ag-loop}}'s two errors. The dangerous
one is passing bad work. The retry mechanism goes back to the last state the
checkpoint *approved*. So an error that slipped through is an error you can never
undo. More segments means more checkpoints, which means more chances to be fooled.
That is why the false-pass penalty grows with the number of segments.

That leads to the design rule the chapter ends on. Make the checkpoint an
executable check wherever one exists. {{ch:rsn-tool-assisted}}'s $q = 1$ — a
check that is always right — is what makes the trade clearly worth it. A
checkpoint that is just the agent's own judgement inherits
{{ch:rsn-self-consistency}}'s correlation problem: its mistakes line up with the
agent's. So it is least reliable exactly where the segment went wrong.

## 5. Formal Explanation

Say a plan has $k$ steps, and each planned step is right with probability $q$
(the plan quality). Say the environment moves away from the plan's assumptions
with probability $\delta$ at each step. Once that happens, the planned steps are
wrong until a replan brings the plan back in line with the world.

If you replan every $r$ steps, success splits into two independent parts:

$$S(q, r) = \underbrace{q^{\,k}}_{\text{plan quality}} \times \underbrace{\big[(1-\delta)^{\,r}\big]^{k/r}}_{\text{drift within segments}}$$ (eq:disjoint-losses)

Look at what each part contains. The first has no $\delta$ and no $r$. The second
has no $q$. **The two losses are disjoint.** That is why they combine, and why
neither can stand in for the other:

$$\frac{\partial S}{\partial q} \text{ is independent of } r, \qquad \frac{\partial S}{\partial r} \text{ is independent of } q$$ (eq:drift-versus-quality)

In plain words: how much a better plan helps does not depend on how often you
replan, and the other way round.

So the practical decision comes from comparing their sizes, not from taste. The
quality loss is $1 - q^k$. The drift loss, when you replan every $r$ steps, is
$1 - (1-\delta)^{r}$ per segment. Attack whichever is larger. And expect the
answer to flip as $q$, $\delta$ or $k$ changes.

Notice also that {{eq:disjoint-losses}}'s drift term is not improved by
$r < 1$'s limit the way your instinct might suggest. At $r = 1$ it becomes
$(1-\delta)^{k}$: one step's worth of exposure to drift on every step. That is the
floor, not zero. **Fully reactive execution does not eliminate drift; it minimises
exposure to it.** Even if you re-check after every single step, the world can
still change during that step.

Now splitting the task up, called *decomposition*. Split $k$ steps into $m$
segments of length $\ell = k/m$, with a checkpoint after each one. A segment
succeeds if all $\ell$ steps succeed. A failed segment is retried from the last
verified state. With enough budget, the chance that a segment eventually passes
gets close to 1. So the whole task's success is controlled by the checkpoint, not
by the steps:

$$S_{\text{seg}} = \prod_{i=1}^{m} \Pr[\text{segment } i \text{ eventually verified correct}]$$ (eq:checkpoints-cap-the-exponent)

Compare this with the undivided case, $S = p^{k}$. **The exponent that governs
success changes from the task length to the segment length.** That happens because
retries make a segment's own failure recoverable.

The checkpoint is not free. Give it a *sensitivity* $\alpha_c$ (how often it
catches bad work) and a *false-pass rate* $\beta_c$ (how often it approves bad
work). Then a segment can be approved while wrong. That error cannot be fixed,
because the retry goes back to an approved state:

$$S_{\text{seg}} \approx \prod_{i=1}^{m} \big(1 - \beta_c \cdot \Pr[\text{segment wrong at approval}]\big)$$ (eq:checkpoint-is-a-classifier)

This shrinks as $m$ grows. **Decomposition trades one exponent for another.** It
removes $k$ from the success exponent and adds $m$. The trade is good exactly as
long as the checkpoint is more reliable than a step.

Finally, budget. Each segment costs $\ell$ steps per attempt plus one checking
call, and a failed segment is tried again. The expected number of steps used is:

$$\mathbb{E}[\text{budget}] \approx m\left(\frac{\ell}{p^{\ell}} + 1\right)$$ (eq:budget-split-coupling)

The $+1$ per segment is the cost of checking. It grows in a straight line with
$m$, while the $\ell/p^{\ell}$ term (the cost of retries) falls. Below a certain
budget, the checking cost does not fit at all. Then the system does not get a bit
worse — it stops completing anything. **Budget and split must be chosen
together.** {{sec:9-practical-example}} measures a four-way split scoring exactly
zero at a budget where a single segment scores $28.4\%$.

## 6. Mathematical Foundation

Three consequences are worth pulling out.

**The best split has a nearly closed-form answer.** Minimise
{{eq:budget-split-coupling}} over $\ell$, with a checkpoint cost $c$. You get a
condition that balances the retry cost $\ell/p^{\ell}$ against the checking cost
$c \cdot k/\ell$. The retry term grows faster than linearly in $\ell$, because
$p^{\ell}$ shrinks geometrically. The checking term falls as $1/\ell$. So the
best point is somewhere in the middle, at short segments: two to four steps, at
the reliabilities real agents have. That matches the best result measured in
{{sec:9-practical-example}}: six segments over twelve steps, so two steps each.

**The decomposition gain grows with $k$.** Undivided success is $p^{k}$.
Segmented success stays roughly the same as $k$ grows, for a fixed $\ell$. So the
gap widens without limit. {{sec:9-practical-example}} measures $+15.5$ points at
$k=6$ and $+92.4$ at $k=32$. This is the exact sense in which
{{cite:liu2024agentbench}}'s long-horizon bottleneck is *structural*. The models
are not so much failing to reason over long horizons. They are being asked to
succeed $k$ times in a row when they could be asked to succeed $\ell$ times in a
row, $m$ times.

**The checkpoint's false-pass rate is the binding constraint at high $m$.** From
{{eq:checkpoint-is-a-classifier}}, the penalty is roughly $m\beta_c$ times the
chance of an error going unnoticed. So it grows in a straight line with the number
of segments, while the benefit levels off. That is a second, separate reason why
the best split is in the middle. It is also why a fine split with a weak
checkpoint is worse than a coarse split with a strong one.

One warning about {{eq:disjoint-losses}}. It treats a replan as a free, perfect
re-sync. A real replan is a fresh long-range prediction, with the same quality
$q$ as the first one. It *also* requires noticing that drift happened, which
{{ch:ag-react}} measured as the hard part. Both make the replanning column in
{{sec:9-practical-example}} too optimistic. And the bias favours the very fix this
chapter is already doubtful about.

## 7. Internal Mechanics

### 7.1 What a plan is made of

```mermaid {#fig:plan-structure caption="Two readings of the same plan. The action sequence is a prediction; the checkpoints are structure. The measurements say the second is worth more."}
flowchart LR
    subgraph pred [as prediction]
        A1[step 1] --> A2[step 2] --> A3[step 3] --> A4[step 4]
    end
    subgraph struct [as structure]
        B1[steps 1-2] --> C1{{verify}}
        C1 --> B2[steps 3-4]
        B2 --> C2{{verify}}
        C1 -. retry .-> B1
        C2 -. retry .-> B2
    end
```

Most ways of writing a plan record only the top row. Recording the bottom row
costs nothing extra when you plan. It is just a decision about where the
boundaries go. And it is what {{eq:checkpoints-cap-the-exponent}} works on.

### 7.2 What makes a good checkpoint

A checkpoint must be a statement about *state*, not about *action*. "Called the
search tool" cannot be checked. "The customer record is loaded and has an address
that is not empty" can. The difference matters because the retry goes back to a
state. A state you cannot describe is a state you cannot go back to.

Roughly from strongest to weakest:

**Executable**: a query returns the expected row, the file parses, the tests pass.
This is {{ch:rsn-tool-assisted}}'s $q=1$ case, and the only one where
{{eq:checkpoint-is-a-classifier}}'s penalty disappears.

**Structural**: a required field is filled in, or an *invariant* (a rule that must
always hold) is true. This is cheap. It covers only what happens to be written in
a fixed, checkable form.

**Judged**: the model reads the state and decides. This is the most general
option. But it suffers from {{ch:rsn-self-consistency}}'s correlation problem. It
is least reliable exactly when the segment went wrong. That is the worst possible
pattern of failure for {{eq:checkpoint-is-a-classifier}}.

### 7.3 Plans as expectation records

{{ch:ag-react}}'s surprise detector needed something to compare each observation
against. A plan that records *expected outcomes* next to its actions supplies that
for free. It turns spotting drift from a judgement into a simple comparison.

Few systems do this, and it costs almost nothing. The planner is already thinking
about what each step will produce. Writing it down turns a private guess into
something you can check. It is also — not by accident — what turns a plan step
into a checkpoint.

### 7.4 Hierarchical plans

A *hierarchical* plan is a rough plan whose steps expand into more detailed plans
when you reach them. It has two effects on the arithmetic. First, it lowers the
effective drift at the top level. Rough steps are less specific, so a changed
detail is less likely to prove them wrong. Second, it gives a natural way to split
the task, because each rough step is a checkpoint boundary.

The risk is that a rough step may not be *checkable*. "Handle the refund" is not a
state. So hierarchy only gives you the benefit of splitting if each level's
boundaries are written as conditions you can verify. Hierarchy without checkable
boundaries is decomposition on paper and $p^{k}$ in practice. In plain words: it
looks split up, but it behaves like one long chain.

### 7.5 Where the budget goes

{{eq:budget-split-coupling}} says the cost of checking grows in a straight line
with the number of segments, while the savings from retries level off. In serving
terms ({{part:15}}), each checkpoint is an extra model call or an extra round trip
to a tool. And it runs on a context that has been growing since the run started.

The practical result is the cliff in {{sec:9-practical-example}}. Adding
checkpoints without raising the budget can take a system from working to
completing nothing. It will look as if the checkpoints broke the agent, when
really they used up the budget.

## 8. Implementation

There are two listings. The first separates the two things that could rescue a
plan, and measures which loss each one fixes. The second measures what checkpoints
do to the exponent, and what they cost.

```python {tier=A name=disjoint-losses}
"""Is a better plan worth more than a more frequent one?

cite:liu2024agentbench identifies long-horizon reasoning as a primary obstacle for
agents across eight environments. A plan is long-horizon reasoning in its purest
form: a prediction, made before any observation, about a sequence of states the
agent has not seen.

So planning asks models to do the thing they are worst at, and then commits to the
answer. This listing separates the two things that could rescue that -- making the
plan better, and rewriting it more often -- and asks which is worth more
(eq:replan-rate-dominates-plan-quality).

The environment drifts: at each step there is some chance the world is not what
the plan assumed. Once that has happened, every subsequent planned step is
addressing a state that no longer exists, until somebody replans.
"""
import numpy as np

rng = np.random.default_rng(2003)

N = 60000
K = 12                  # steps in the task
DRIFT = 0.08            # chance per step that the state departs from the plan


def run(quality, replan_every, k=K, drift=DRIFT):
    """quality: chance a planned step is correct GIVEN the assumed state holds.
    replan_every: rewrite the plan every r steps. r=1 is fully reactive,
    r=k is plan-once-and-execute."""
    ok = np.ones(N, dtype=bool)
    stale = np.zeros(N, dtype=bool)      # the plan no longer matches reality
    calls = np.ones(N)                   # the initial plan
    for i in range(k):
        if i > 0 and i % replan_every == 0:
            stale[:] = False             # a rewrite re-syncs with the world
            calls += 1
        # A step succeeds if the plan is right AND the plan still applies.
        good = (rng.random(N) < quality) & ~stale
        ok &= good
        stale |= rng.random(N) < drift
        calls += 1
    return float(ok.mean()), float(calls.mean())


QUALITIES = [0.90, 0.94, 0.97, 0.99]
RATES = [12, 6, 4, 2, 1]

print(f"A {K}-step task. The world departs from the plan's assumptions")
print(f"{DRIFT:.0%} of the time per step. `replan every r` rewrites the plan")
print("every r steps; r=12 is plan-once, r=1 is fully reactive.")
print()
print(f"{'plan quality':>14}" + "".join(f"{'r=' + str(r):>10}" for r in RATES))
print("-" * 64)
tab = {}
for q in QUALITIES:
    row = {}
    for r in RATES:
        row[r] = run(q, r)
        tab[(q, r)] = row[r]
    print(f"{q:>14.0%}" + "".join(f"{row[r][0]:>10.1%}" for r in RATES))

print()
print()
print("The same grid, in model calls -- replanning is not free.")
print()
print(f"{'plan quality':>14}" + "".join(f"{'r=' + str(r):>10}" for r in RATES))
print("-" * 64)
for q in QUALITIES:
    print(f"{q:>14.0%}" + "".join(f"{tab[(q, r)][1]:>10.1f}" for r in RATES))

print()
print()
print("Two ways to spend, from a common baseline of quality 90%, r=12.")
print()
base_s, base_c = tab[(0.90, 12)]
print(f"{'change':>38}{'success':>11}{'gain':>9}{'calls':>9}")
print("-" * 67)
moves = [("baseline: quality 90%, plan once", (0.90, 12)),
         ("quality 90% -> 99% (plan once)", (0.99, 12)),
         ("keep 90%, replan every 4 steps", (0.90, 4)),
         ("keep 90%, replan every 2 steps", (0.90, 2)),
         ("keep 90%, replan every step", (0.90, 1)),
         ("quality 99% AND replan every 2", (0.99, 2))]
mv = {}
for name, key in moves:
    s, c = tab[key]
    mv[name] = (s, c)
    print(f"{name:>38}{s:>11.1%}{s - base_s:>+9.1%}{c:>9.1f}")

print()
print()
print("How much of the loss is drift, and how much is the plan being wrong?")
print("Hold one at zero and vary the other, at r=12 and r=2.")
print()
print(f"{'condition':>34}{'r=12':>10}{'r=2':>10}")
print("-" * 54)
iso = {}
for name, q, d in [("perfect plan, no drift", 1.0, 0.0),
                   ("perfect plan, drift 8%", 1.0, DRIFT),
                   ("quality 90%, no drift", 0.90, 0.0),
                   ("quality 90%, drift 8%", 0.90, DRIFT)]:
    a = run(q, 12, drift=d)[0]
    b = run(q, 2, drift=d)[0]
    iso[name] = (a, b)
    print(f"{name:>34}{a:>10.1%}{b:>10.1%}")

print()
print()
print("And how the answer moves with how volatile the environment is.")
print()
print(f"{'drift':>8}{'plan once':>12}{'replan /4':>12}{'replan /1':>12}"
      f"{'best':>12}")
print("-" * 56)
dr = {}
for d in (0.0, 0.02, 0.05, 0.10, 0.20):
    a = run(0.94, 12, drift=d)[0]
    b = run(0.94, 4, drift=d)[0]
    c = run(0.94, 1, drift=d)[0]
    dr[d] = (a, b, c)
    best = ["plan once", "replan /4", "replan /1"][int(np.argmax([a, b, c]))]
    print(f"{d:>8.0%}{a:>12.1%}{b:>12.1%}{c:>12.1%}{best:>12}")

print(f"""
The first table is the comparison, and it did not come out the way the chapter
was outlined to expect.

Along the top row -- plan quality {QUALITIES[0]:.0%} -- going from planning once
to replanning every step takes success from {tab[(0.90, 12)][0]:.1%} to
{tab[(0.90, 1)][0]:.1%}, a gain of {tab[(0.90, 1)][0] - tab[(0.90, 12)][0]:.1%}.

Down the left column -- plan once -- going from quality {QUALITIES[0]:.0%} to
{QUALITIES[-1]:.0%} takes it from {tab[(0.90, 12)][0]:.1%} to
{tab[(0.99, 12)][0]:.1%}, a gain of
{tab[(0.99, 12)][0] - tab[(0.90, 12)][0]:.1%}.

**Plan quality moves the number further than replanning does**, at these
parameters, and the intuition that a frequently-rewritten mediocre plan beats a
good one is simply wrong here. The interesting question is why, and the third
table answers it.

The second table prices replanning first, because it is cheap: every {4} steps
costs {tab[(0.90, 4)][1] - tab[(0.90, 12)][1]:.1f} extra calls on a {K}-step
task, every step costs {tab[(0.90, 1)][1] - tab[(0.90, 12)][1]:.1f}. Quality is
free in call terms and expensive in every other sense -- it is a better model, a
better prompt, or a better planner, none of which is a configuration change.

Note the last row: quality {0.99:.0%} AND replanning every {2} steps reaches
{tab[(0.99, 2)][0]:.1%}, against {tab[(0.99, 12)][0]:.1%} for quality alone and
{tab[(0.90, 2)][0]:.1%} for replanning alone. **The two compose**, which is the
first clue that they are not competing.

The third table is the one to take away, because it separates the two losses
instead of comparing them.

With a perfect plan and no drift, success is
{iso['perfect plan, no drift'][0]:.1%}. Introduce {DRIFT:.0%} drift and a perfect
plan falls to {iso['perfect plan, drift 8%'][0]:.1%}, recovering to
{iso['perfect plan, drift 8%'][1]:.1%} when replanned every {2} steps. That is
the DRIFT loss: the plan was correct when written and the world moved. Replanning
addresses it and plan quality cannot -- there is no plan skilful enough to predict
an unobserved change.

Now the other axis. Quality {0.9:.0%} with NO drift scores
{iso['quality 90%, no drift'][0]:.1%} at r={12} and
{iso['quality 90%, no drift'][1]:.1%} at r={2}. Replanning changes nothing,
because a rewrite re-syncs the plan with a world that never moved. That is the
QUALITY loss, and only a better planner touches it.

**The two interventions fix disjoint losses**, which is why they compose in the
second table and why neither dominates in general. Which one is worth more is
decided by which loss is bigger, and that is arithmetic you can do in advance:
the quality loss is $1 - q^{{k}}$ and the drift loss is governed by
$1 - (1-\delta)^{{r}}$ per planning segment. At {0.9:.0%} quality over {K} steps
the first is {1 - 0.9 ** K:.0%}; at {DRIFT:.0%} drift over {12} steps the second
is {1 - (1 - DRIFT) ** 12:.0%}. The quality term is larger, so quality wins --
and at {0.99:.0%} quality it would not be.

That is the chapter's actual finding, and it is more useful than a
recommendation: **compute the two losses before choosing which to attack**, and
expect the answer to flip as either parameter moves.

The fourth table sweeps the drift side to show the flip. At {0:.0%} drift,
planning once scores {dr[0.0][0]:.1%} against reactive's {dr[0.0][2]:.1%} --
identical, and the extra {tab[(0.94, 1)][1] - tab[(0.94, 12)][1]:.0f} calls
bought nothing whatsoever. At {0.2:.0%} drift it is {dr[0.2][0]:.1%} against
{dr[0.2][2]:.1%}.

That agrees with ch:ag-react's informativeness sweep from a different direction,
and the two together are the durable version of this part's architecture advice:
**the volatility of the environment decides how often to replan, and the
capability of the model decides how good the plan is, and neither substitutes for
the other.**

Two honest caveats on what this listing does not show.

It gives replanning a free, perfect re-sync: a rewrite always restores the plan to
match the world. A real replan is a fresh long-horizon prediction with the same
quality {QUALITIES[0]:.0%}--{QUALITIES[-1]:.0%} problem as the first one, and it
also needs to DETECT that drift occurred, which ch:ag-react measured as the hard
part. Both make the replanning column optimistic.

And it treats plan quality as a free parameter. cite:liu2024agentbench identifies
long-horizon reasoning as a primary agent bottleneck, which is precisely the
capability the quality column represents -- so the column that wins here is the
one that is hardest to move. **Planning's problem is not that better plans are not
worth having. It is that a plan is the most long-horizon thing an agent does, made
with the least information it will ever have.**

Which leaves the justification this listing cannot score, and it is not accuracy.
A plan is a STRUCTURE: inspectable before execution, checkable during it, and a
place for a human to intervene. ch:ag-loop needed exactly such a structure for a
completion condition that is not the agent's own judgement, and ch:ag-termination
will need one for a budget. **The plan earns its place as an artefact other
components can use, rather than as a prediction to be followed.**""")
```

The second listing leaves what the plan says alone and changes how it is
structured.

```python {tier=A name=checkpoints-cap-the-exponent}
"""Decomposition: why a plan's structure is worth more than its content.

ch:ag-what-is-an-agent found that task LENGTH hurts more than per-step accuracy,
because success is a per-step base raised to k. That suggests an intervention the
previous listing could not measure: do not make the plan better, make the task
shorter -- by cutting it into segments with a checkable boundary between them
(eq:checkpoints-cap-the-exponent).

A checkpoint does one thing. It converts a failure that loses the whole run into
one that loses the current segment, because the segment can be retried from a
state that is known good. The exponent that governs success stops being the task
length and becomes the SEGMENT length.

The cost is that a checkpoint must be verified, which is a call, and the
verification is itself a classifier with the two asymmetric errors ch:ag-loop
measured.
"""
import numpy as np

rng = np.random.default_rng(2087)

N = 40000
K = 12                  # total steps
P_STEP = 0.90           # a step succeeds
BUDGET = 30             # total step budget including retries


def run(segments, p_step=P_STEP, ck_tpr=1.0, ck_fpr=0.0, budget=BUDGET, k=K):
    """Split k steps into `segments` equal parts. After each segment a
    checkpoint verifies it: ck_tpr is the chance a good segment is passed,
    ck_fpr the chance a bad one is passed anyway (and its error carried on)."""
    seg_len = k // segments
    ok = np.ones(N, dtype=bool)
    spent = np.zeros(N, dtype=np.int64)
    alive = np.ones(N, dtype=bool)
    for _ in range(segments):
        seg_done = np.zeros(N, dtype=bool)
        corrupted = np.zeros(N, dtype=bool)
        for _attempt in range(budget):          # retry the segment until pass
            live = alive & ~seg_done & (spent + seg_len <= budget)
            idx = np.flatnonzero(live)
            if not len(idx):
                break
            spent[idx] += seg_len
            good = (rng.random((len(idx), seg_len)) < p_step).all(1)
            u = rng.random(len(idx))
            passed = np.where(good, u < ck_tpr, u < ck_fpr)
            seg_done[idx[passed]] = True
            corrupted[idx[passed & ~good]] = True
            spent[idx] += 1                      # the checkpoint call itself
        alive &= seg_done
        ok &= seg_done & ~corrupted
    return float(ok.mean()), float(spent.mean())


print(f"A {K}-step task, {P_STEP:.0%} per step, budget {BUDGET} steps. Split into")
print("equal segments with a verified checkpoint between them; a failed segment")
print("is retried from the last good state.")
print()
print(f"{'segments':>10}{'steps each':>13}{'completed':>12}{'steps used':>13}")
print("-" * 48)
seg_tab = {}
for m in (1, 2, 3, 4, 6, 12):
    seg_tab[m] = run(m)
    print(f"{m:>10}{K // m:>13}{seg_tab[m][0]:>12.1%}{seg_tab[m][1]:>13.1f}")

print()
print()
print("The same, holding the checkpoint imperfect. A checkpoint that passes bad")
print("work carries the error forward and the task fails anyway.")
print()
print(f"{'segments':>10}{'perfect':>11}{'fpr 5%':>10}{'fpr 15%':>10}"
      f"{'tpr 85%':>11}")
print("-" * 52)
ck_tab = {}
for m in (1, 2, 3, 4, 6):
    a = run(m)[0]
    b = run(m, ck_fpr=0.05)[0]
    c = run(m, ck_fpr=0.15)[0]
    d = run(m, ck_tpr=0.85)[0]
    ck_tab[m] = (a, b, c, d)
    print(f"{m:>10}{a:>11.1%}{b:>10.1%}{c:>10.1%}{d:>11.1%}")

print()
print()
print("Decomposition against a better model, from the same baseline.")
print()
print(f"{'change':>40}{'completed':>12}{'steps':>9}")
print("-" * 61)
mv = {}
for name, args in [("baseline: 1 segment, step 90%", (1, 0.90)),
                   ("step 90% -> 95%, still 1 segment", (1, 0.95)),
                   ("step 90% -> 99%, still 1 segment", (1, 0.99)),
                   ("keep 90%, split into 3 segments", (3, 0.90)),
                   ("keep 90%, split into 4 segments", (4, 0.90)),
                   ("step 95% AND 4 segments", (4, 0.95))]:
    r = run(args[0], p_step=args[1])
    mv[name] = r
    print(f"{name:>40}{r[0]:>12.1%}{r[1]:>9.1f}")

print()
print()
print("Does the best split depend on the budget? Sweep both.")
print()
print(f"{'budget':>8}" + "".join(f"{str(m) + ' seg':>10}" for m in (1, 2, 3, 4, 6))
      + f"{'best':>8}")
print("-" * 66)
bd = {}
for b in (14, 18, 24, 30, 45):
    row = [run(m, budget=b)[0] for m in (1, 2, 3, 4, 6)]
    bd[b] = row
    best = [1, 2, 3, 4, 6][int(np.argmax(row))]
    print(f"{b:>8}" + "".join(f"{v:>10.1%}" for v in row) + f"{best:>8}")

print()
print()
print("And how it moves with task length, at a budget of 2.5x the task.")
print()
print(f"{'steps k':>9}{'1 segment':>12}{'k/4 segments':>15}{'gain':>9}")
print("-" * 45)
kl = {}
for k in (6, 12, 20, 32):
    a = run(1, budget=int(2.5 * k), k=k)[0]
    b = run(max(k // 3, 1), budget=int(2.5 * k), k=k)[0]
    kl[k] = (a, b)
    print(f"{k:>9}{a:>12.1%}{b:>15.1%}{b - a:>+9.1%}")

print(f"""
The first table is the effect, and the size of it is the point.

The same task, the same model, the same {P_STEP:.0%} per step: {seg_tab[1][0]:.1%}
undivided, {seg_tab[6][0]:.1%} split into six segments of two steps. Nothing about
the agent changed. What changed is the exponent -- an undivided task needs
{K} consecutive successes and a segmented one needs {K // 6}, retried
(eq:checkpoints-cap-the-exponent).

Note that it turns over: {seg_tab[12][0]:.1%} at twelve segments, below the
{seg_tab[6][0]:.1%} at six. A checkpoint costs a call, and at one step per segment
the verification overhead is as large as the work -- {seg_tab[12][1]:.1f} steps
against {seg_tab[6][1]:.1f}. **There is an interior optimum in how finely to cut**,
and it is set by the ratio of checkpoint cost to segment length.

The second table is the thing that makes this harder than it looks, and it is the
reason decomposition is not free.

Every checkpoint is a classifier, with ch:ag-loop's two asymmetric errors. A
checkpoint that PASSES BAD WORK carries the error into the next segment, where it
cannot be repaired -- the retry mechanism only restores to the last state the
checkpoint approved. At six segments, a {0.15:.0%} false-pass rate takes
completion from {ck_tab[6][0]:.1%} to {ck_tab[6][2]:.1%}.

And the damage grows with the number of segments, because more segments means more
checkpoints to fool. Compare the {0.15:.0%} column down the rows: the gap from
perfect widens from {ck_tab[1][0] - ck_tab[1][2]:.1%} at one segment to
{ck_tab[6][0] - ck_tab[6][2]:.1%} at six.

**So decomposition trades one exponent for another.** It removes the task length
from the success exponent and adds the checkpoint count. That is a good trade only
while the checkpoint is more reliable than a step, which is exactly why the
checkpoint should be an executable check rather than a judgement --
ch:rsn-tool-assisted's argument arriving as a structural requirement.

The third table prices it against the alternative everyone reaches for first.

Improving the model from {0.90:.0%} to {0.95:.0%} per step takes completion from
{mv['baseline: 1 segment, step 90%'][0]:.1%} to
{mv['step 90% -> 95%, still 1 segment'][0]:.1%}. Keeping the {0.90:.0%} model and
cutting the task into three takes it to
{mv['keep 90%, split into 3 segments'][0]:.1%}.

**Splitting the task beats a five-point model improvement**, and it is a change to
the prompt and the control flow rather than to the model. The two also compose:
{0.95:.0%} steps with four segments reaches
{mv['step 95% AND 4 segments'][0]:.1%}.

The fourth table is the caveat that matters most in production, and it is a
failure mode rather than a diminishing return.

At a budget of {14} steps, splitting into four segments scores
{bd[14][3]:.1%}. Not "less than one segment" -- zero. The checkpoint calls plus
the segment retries do not fit in the budget at all, so no run ever finishes.
**Decomposition consumes budget before it saves any**, and a system that adds
checkpoints without raising the step budget can go from working to completely
broken in one change.

Above the threshold the ordering reverses hard: at budget {30} the best split is
{6} segments at {bd[30][4]:.1%} against one segment's {bd[30][0]:.1%}. So the
budget and the split have to be chosen together, and neither is meaningful alone.

The last table is the reason this is the most important lever in the part. The
gain from decomposition grows with task length: {kl[6][1] - kl[6][0]:+.1%} at
{6} steps, {kl[12][1] - kl[12][0]:+.1%} at {12}, {kl[32][1] - kl[32][0]:+.1%} at
{32}, where an undivided task completes {kl[32][0]:.1%} of the time and a
segmented one {kl[32][1]:.1%}.

That is the direct consequence of what it does to the exponent, and it says
something specific about cite:liu2024agentbench's finding that long-horizon
consistency is the agent bottleneck. **The bottleneck is not that models cannot
reason over long horizons. It is that nothing was checkpointing them**, so a
twenty-step task was being asked to succeed twenty times consecutively rather than
five times consecutively, four times.

Which is the honest resolution of this chapter's two halves. The previous listing
found planning-as-prediction to be a weak lever, working on the capability models
are worst at. This one finds planning-as-STRUCTURE to be the strongest lever
available -- and the structure that matters is not the sequence of actions. It is
the set of points at which you can verify where you are and retry from there.

**A plan whose steps are checkable is worth far more than a plan whose steps are
correct**, and if you have to choose which property to optimise, the arithmetic
above says which one.""")
```

## 9. Practical Example

The first listing runs a 12-step task. At each step, the world moves away from the
plan's assumptions $8\%$ of the time.

```
  plan quality      r=12       r=6       r=4       r=2       r=1
----------------------------------------------------------------
           90%     11.4%     12.4%     13.6%     17.1%     28.0%
           94%     19.1%     20.8%     22.6%     28.8%     47.9%
           97%     27.8%     30.2%     32.9%     42.0%     69.2%
           99%     35.0%     38.5%     41.9%     53.6%     88.5%
```

Read across the top row: replanning every step instead of once buys $+16.6$
points. Read down the left column: raising quality $90\% \to 99\%$ buys
$+23.6$. **Plan quality moves the number further than replanning does at these
parameters.** That is the opposite of the outline this chapter started from.

The reason is in the breakdown:

```
                         condition      r=12       r=2
------------------------------------------------------
            perfect plan, no drift    100.0%    100.0%
            perfect plan, drift 8%     39.9%     60.6%
             quality 90%, no drift     28.2%     28.1%
             quality 90%, drift 8%     11.1%     17.2%
```

A perfect plan loses $60.1$ points to drift alone. It recovers to $60.6\%$ when
replanned every two steps. That loss is replanning's to fix, and plan quality
cannot touch it. Quality $90\%$ with *no* drift scores $28.2\%$ at $r=12$ and
$28.1\%$ at $r=2$. Replanning buys nothing, because a rewrite re-syncs with a world
that never moved.

**The two fix disjoint losses** ({{eq:disjoint-losses}}). That is why they combine
— quality $99\%$ *and* replanning every two steps reaches $53.6\%$ — and why
neither wins in general. At $90\%$ over 12 steps the quality loss is $72\%$, and
the drift loss over 12 steps is $63\%$. The larger loss is the one worth fixing.
At $99\%$ quality, it would be the other way round.

Varying how fast the world changes confirms that this agrees with
{{ch:ag-react}}'s informativeness result, from a different direction:

```
   drift   plan once   replan /4   replan /1        best
--------------------------------------------------------
      0%       47.2%       47.4%       47.3%   replan /4
      5%       27.1%       30.3%       47.8%   replan /1
     20%        4.1%        6.4%       47.6%   replan /1
```

When the world does not drift at all, the eleven extra calls bought nothing
whatsoever.

The second listing leaves the plan's content alone and changes its structure. It
is the same task, with the same $90\%$ per step, split into segments with a
verified checkpoint between them:

```
  segments   steps each   completed   steps used
------------------------------------------------
         1           12       48.7%         22.3
         2            6       73.3%         22.2
         4            3       90.9%         21.3
         6            2       97.5%         22.1
        12            1       94.6%         26.5
```

$48.7\% \to 97.5\%$, with no change to the agent. The exponent governing success
went from the task length to the segment length
({{eq:checkpoints-cap-the-exponent}}). The benefit turns down again at twelve
segments, because the checking cost becomes as large as the work itself: $26.5$
steps against $22.1$.

Compare it with the fix most teams reach for first:

```
                                  change   completed    steps
-------------------------------------------------------------
           baseline: 1 segment, step 90%       48.9%     22.3
        step 90% -> 95%, still 1 segment       78.7%     19.0
         keep 90%, split into 3 segments       88.7%     21.8
                 step 95% AND 4 segments       99.0%     18.6
```

**Splitting the task beats a five-point model improvement.** And it is a change to
the *control flow* — the order and branching of the program — not a change to the
model. The two also stack.

The checkpoint is not free, and the false-pass direction is the dangerous one:

```
  segments    perfect    fpr 5%   fpr 15%    tpr 85%
----------------------------------------------------
         1      48.3%     47.6%     45.5%      42.9%
         3      88.7%     83.7%     74.6%      75.7%
         6      97.4%     91.4%     80.3%      82.8%
```

The gap from perfect grows from $2.8$ points at one segment to $17.1$ at six. More
segments means more checkpoints to fool ({{eq:checkpoint-is-a-classifier}}). A
checkpoint that approves bad work carries the error into a state that the retry
mechanism treats as good.

And here is the failure mode that matters most in production:

```
  budget     1 seg     2 seg     3 seg     4 seg     6 seg    best
------------------------------------------------------------------
      14     28.4%     28.3%     28.1%      0.0%      0.0%       1
      24     28.2%     54.9%     77.7%     79.5%     81.9%       6
      45     62.7%     91.7%     99.0%     99.8%    100.0%       6
```

At a budget of $14$, four segments scores **zero** — not "a bit less than one
segment". The checkpoint calls plus the retries do not fit, so nothing ever
finishes ({{eq:budget-split-coupling}}). **Adding checkpoints without raising the
budget can take a system from working to completing nothing in one change.**

Finally, here is why this is the biggest lever in {{part:17}}:

```
  steps k   1 segment   k/4 segments     gain
---------------------------------------------
        6       78.0%          93.5%   +15.5%
       12       48.9%          90.8%   +41.9%
       32        6.8%          99.2%   +92.4%
```

The gain grows without limit as tasks get longer. That says something specific
about {{cite:liu2024agentbench}}'s long-horizon bottleneck: **the models are not
failing to reason over long horizons so much as being asked to succeed thirty-two
times consecutively when they could be asked to succeed three times
consecutively, eleven times.**

## 10. Production Considerations

Work out both losses before you choose what to fix. The quality loss is
$1 - q^k$. The drift loss depends on how often the world moves away from the plan.
They are disjoint ({{eq:disjoint-losses}}), and the larger one is where the payoff
is.

Split every task longer than about four steps. This is the highest-return change in
{{part:17}}, and it is a control-flow change, not a model change.

Choose the split and the budget together. {{eq:budget-split-coupling}} has a cliff.
If you go over it, you get a system that completes nothing and looks like it has a
checkpoint bug.

Make every checkpoint a statement about *state*, not about the action taken. A
state you cannot describe is a state you cannot go back to.

Prefer executable checkpoints. {{eq:checkpoint-is-a-classifier}}'s penalty grows
with the number of segments, so a fine split needs a strong check. And a
checkpoint judged by the model inherits {{ch:rsn-self-consistency}}'s correlation
problem, exactly where the segment went wrong.

Record expected outcomes in the plan, not just actions. That turns
{{ch:ag-react}}'s drift detection from a judgement into a comparison. It is also
what turns a plan step into a checkpoint.

Track your checkpoints' false-pass rate as a main metric. It is the factor that
limits you when there are many segments. And you cannot see it in overall success
until it is already large.

## 11. Common Mistakes

**Treating plan quality and replanning frequency as substitutes.** They fix
disjoint losses ({{eq:drift-versus-quality}}), and they combine.

**Investing in better plans when drift is the bigger loss.** In
{{sec:9-practical-example}}, a perfect plan lost $60.1$ points to drift alone.

**Replanning often when the environment does not change.** With zero drift, eleven
extra calls bought $+0.1$ points.

**Splitting without raising the budget.** Zero completion at a budget of $14$ with
four segments.

**Splitting too finely.** Twelve segments scored below six, because the checking
cost was bigger than the saving from retries.

**Using the agent's own judgement as the checkpoint.** It is least reliable exactly
where the segment went wrong, and its errors cannot be undone.

**Hierarchy without checkable boundaries.** Rough steps that are not states give
you decomposition on paper and $p^k$ in practice.

## 12. Failure Modes

*Stale-plan execution.* The world drifted, nobody noticed, and the remaining steps
run against a situation that no longer exists. Every step "succeeds".

*Approved corruption.* A checkpoint passes bad work. Now the retry mechanism
treats that state as good, and can never go back past it. This is the failure
in {{eq:checkpoint-is-a-classifier}} that cannot be undone.

*Budget starvation from checkpoints.* The cliff in {{eq:budget-split-coupling}}.
It is sudden, total, and easy to blame on the wrong thing.

*Checkpoint theatre.* Boundaries that are declared but never actually verified.
They cost the call and give none of the retry benefit.

*Plan-quality investment with no measurement.* Effort spent on the hardest part of
the problem for models ({{cite:liu2024agentbench}}), without first checking
whether the quality loss is the one holding you back.

## 13. Alternatives

**Reactive execution.** {{ch:ag-react}}: no plan at all; decide each step from
the current state. This is right when drift is high. But it gives up the structure
that {{sec:9-practical-example}}'s second listing shows is the real prize.

**Replan on surprise.** {{ch:ag-react}}'s hybrid, which beat both pure strategies
there. It works alongside decomposition rather than competing with it.

**Program generation.** {{cite:gao2023pal}}: when the whole task is calculation and
the environment does not change, write one program. This is the far end of the
planning side.

**Externally supplied plans.** A person or a fixed workflow supplies the structure,
and the agent fills in the segments. This removes the quality loss entirely and
keeps the checkpoint benefit. It is what a router with an agent as fallback
({{ch:ag-what-is-an-agent}}) amounts to.

**No decomposition, bigger budget.** {{sec:9-practical-example}} says this works —
$62.7\%$ at budget $45$, undivided — but it costs far more than splitting the task
to reach the same place.

## 14. Evaluation

Measure drift directly. For a sample of traces (logs of agent runs), how often did
an observation break one of the plan's assumptions? That number and $1 - q^k$
decide where to invest.

Measure your checkpoints' sensitivity and false-pass rate separately. {{ch:ag-loop}}
argued the same for the stopping decision, for the same reason: the two errors
cause opposite failures, and the second one cannot be undone.

Report completion against the *pair* (segments, budget), never against either one
alone. The cliff in {{eq:budget-split-coupling}} makes reporting along one axis
misleading.

Test across task lengths. The benefit of decomposition grows with $k$, so testing
only on short tasks understates the most important lever in this part.

And compare a segmented system with an unsegmented one at *equal budget*, not equal
steps. Checkpoints use up part of the budget.

## 15. Advanced Concepts

**Optimal segmentation from measured reliabilities.** Given $p$, $c$ and $k$,
{{eq:budget-split-coupling}} has a minimum somewhere in the middle, and you can
solve for it numerically. Almost nobody does this. It is a two-line calculation
using numbers most teams already log.

**Non-uniform segments.** Steps are not all equally reliable, so equal-length
segments are not the best choice. Putting checkpoints after the *least* reliable
steps puts retry capacity where the failures happen. Finding the best placement is
a simple *dynamic program* (a standard method that solves a problem by building up
from smaller pieces). {{maturity:EMERGING}}.

**Checkpoints as a training signal.** A verified segment boundary is exactly
{{ch:rsn-supervision}}'s *process label*: a mark saying whether an intermediate
step was right. The execution system produces it for free. An agent that uses
checkpoints is producing step-by-step training labels as a by-product. That is the
cheapest route to a *process reward model* (a model that scores each step, not
just the final answer) this book has described.

**Recoverability as a plan property.** {{eq:checkpoint-is-a-classifier}}'s
unfixable failure exists because the state cannot be rolled back past an approval.
Systems with real rollback — transactions, snapshots, undo — change the arithmetic
completely. Working out which agent domains allow it is
{{maturity:RESEARCH FRONTIER}}.

## 16. Connection to Previous Chapters

{{ch:ag-what-is-an-agent}} observed that length hurts more than accuracy.
{{eq:checkpoints-cap-the-exponent}} takes advantage of that, and this chapter is
the payoff for that section.

{{ch:ag-react}}'s informativeness and this chapter's drift are the same quantity,
measured two ways. The two listings agree. That is worth noting, because they were
built separately.

{{ch:ag-loop}}'s stopping classifier has the same structure as the checkpoint,
including the imbalance: the false-pass direction cannot be undone in either.

{{ch:rsn-tool-assisted}}'s executable check is what makes
{{eq:checkpoint-is-a-classifier}}'s penalty disappear. That is why it appears here
as a requirement rather than a preference.

Coming up: {{ch:ag-memory}} covers what a plan and its checkpoints should record.
{{ch:ag-recovery}} generalises the retry mechanism. And {{ch:ag-termination}} uses
the plan as the frame that its budget and its human check hang from.

## 17. Exercises

1. Derive the best segment length from {{eq:budget-split-coupling}} for
   $p = 0.9$, checkpoint cost $1$, and $k = 12$. Compare it with the measured best.

2. Make the replan in the first listing imperfect: a fresh plan with the same
   quality $q$. Measure again. How much of replanning's advantage survives?

3. Give the steps in the second listing different reliabilities. Place
   checkpoints greedily after the weakest steps. How much better is that than
   equal splits?

4. Find the budget threshold below which four segments beats one. Show it matches
   {{eq:budget-split-coupling}}'s prediction.

5. Model rollback: let the retry go back past a state that was approved but
   corrupt. How much of {{eq:checkpoint-is-a-classifier}}'s penalty disappears?

6. Take a task your agent performs. Write down its checkpoints as statements about
   *state*. How many of your plan's steps produce a state you can check?

## 18. Interview Questions

1. Your agent's plans are often wrong. Should you improve the planner or replan
   more often? What decides it?

2. Why does replanning buy nothing in an environment that does not change?

3. A 12-step task at 90% per step succeeds 28% of the time. How do you get to 90%
   without changing the model?

4. Why can adding checkpoints make an agent complete *fewer* tasks?

5. What is the difference between a plan step and a checkpoint?

6. Why is a checkpoint that wrongly approves worse than one that wrongly rejects?

## 19. Research Questions

1. Can drift be estimated from traces without knowing what could have been known
   in advance? Does the estimate carry over between families of tasks?

2. Given estimates of each step's reliability, what is the best uneven placement
   of checkpoints? How much does it beat equal splits in practice?

3. Do checkpoint verdicts produced while running make usable process labels
   ({{ch:rsn-supervision}})? How does their bias compare with step labels written
   by people?

4. Which agent domains allow real rollback? How much of
   {{eq:checkpoint-is-a-classifier}}'s unfixable penalty does it remove?

5. Is there a way of writing plans in which drift breaks only the steps that
   depend on it, rather than every later step? What does that do to
   {{eq:disjoint-losses}}?

## 20. Chapter Summary

Planning fails in two disjoint ways: the plan is wrong, or the world moved
({{eq:disjoint-losses}}). Plan quality fixes the first and cannot touch the
second. Replanning fixes the second and cannot touch the first. In
{{sec:9-practical-example}}, a perfect plan still lost $60.1$ points to drift. A
$90\%$-quality plan in a world that never changed gained $-0.1$ points from
replanning every two steps instead of never — in other words, nothing. **They
combine, and neither wins in general.** Quality won at the listing's settings,
which is the opposite of what the chapter was outlined to find. What carries over
to your own system is the arithmetic, not the recommendation.

The second half is where the value is. Cutting a 12-step task into six verified
segments took the same agent from $48.7\%$ to $97.5\%$. The reason is that the
exponent governing success changes from the task length to the segment length
({{eq:checkpoints-cap-the-exponent}}). That **beat improving the model from $90\%$
to $95\%$ per step**, and the advantage grows with task length: $+15.5$ points at
$k=6$, and $+92.4$ at $k=32$.

There are two costs. First, a checkpoint is a classifier. One that approves bad
work creates an error that cannot be undone, because the retry goes back to an
approved state. The penalty grows with the number of segments
({{eq:checkpoint-is-a-classifier}}), which is why fine splits need executable
checks. Second, checkpoints use up budget in a straight line, so
{{eq:budget-split-coupling}} has a cliff. Four segments at a budget of $14$
completed **zero** tasks, where one segment completed $28.4\%$.

So the reason for planning that survives the measurements is not accuracy. **A
plan whose steps are checkable is worth far more than a plan whose steps are
correct.** The structure it supplies — points to verify, points to go back to, and
a place for a person to step in — is what {{ch:ag-loop}}, {{ch:ag-recovery}} and
{{ch:ag-termination}} all need and cannot build for themselves.

## 21. Further Reading

{{cite:liu2024agentbench}} for the long-horizon bottleneck. It is worth re-reading
after this chapter. The finding reads differently once you notice that nothing in
those environments was using checkpoints.

{{cite:yao2023react}} and {{ch:ag-react}} for the reactive end of the scale. Their
informativeness measurement agrees with this chapter's drift experiment, from a
different direction.

{{cite:zhou2024webarena}} for what long tasks with real changing state actually
look like. That is the setting where {{eq:checkpoints-cap-the-exponent}} matters
most.

{{cite:shinn2023reflexion}} for the retry mechanism that this chapter's
checkpoints make possible. {{ch:ag-recovery}} covers it properly.
