---
id: aise-autonomy
number: 188
part: XXI
tier: full
status: draft
requires: [automatability-is-verify-times-reverse, visible-half-is-what-is-reported,
           divide-by-gradeability, scaffold-beats-model-improvement]
provides: [no-mode-dominates, uniform-policy-is-costly,
           human-hours-is-not-total-cost, autonomy-is-an-environment-property,
           containment-is-the-largest-step]
citations: [becker2025devproductivity, chan2024mlebench, wang2025solvedcorrectly,
            testini2025dsautomation, jimenez2023swebench]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Place a software task on the *autonomy spectrum* using two properties: verifiability (can the
  work be checked?) and reversibility (can a mistake be undone?). The autonomy spectrum is the
  range from "a human does everything" to "the agent does everything alone". You place tasks by
  these properties, not by how keen you are on automation.
- Show why every uniform autonomy policy is much worse than choosing per task. Show also why full
  autonomy applied to everything can be worse than doing the work by hand.
- Tell the difference between minimising human hours and minimising cost, and say where the two
  split apart.
- Reconcile the measured evidence on productivity with the model in this chapter, instead of
  picking one and throwing out the other.
- List the things the environment must provide before a given amount of autonomy is safe.

## 2. Why This Matters

This part has measured six things. They combine into one question: **how much of software
engineering should be done without a human in the loop?** ("In the loop" means a human checks or
approves the work along the way.)

{{cite:testini2025dsautomation}} found that the same question in data science had only been
tested at its two extremes: all human, or all machine. Software has the same gap, and a sharper
way to close it. {{ch:aise-cicd}} set out the two properties that decide what an agent can safely
do.

{{sec:9-practical-example}} tries six *operating modes* (ways of splitting work between human and
agent) on four types of task. It finds **no mode winning everywhere** ({{eq:no-mode-dominates}}).
Full autonomy is best on three tasks. On the fourth it is worst, by a margin bigger than all its
wins put together. The single worst cell in the table and three of the four best cells all belong
to the same mode.

That makes the policy question sharp. Organisations adopt a *stance*, one rule for everything, not
a rule per task. And **every uniform policy is much worse than choosing per task**
({{eq:uniform-policy-is-costly}}). The best uniform stance costs $+11.2$ extra hours compared with
choosing per task. **Full autonomy applied to everything costs $+95.2$ extra hours. That is worse
than doing everything by hand.**

There is also a split worth naming. On the task with the biggest consequences, the mode that
minimises *human hours* is not the mode that minimises *total cost*
({{eq:human-hours-is-not-total-cost}}). And they split exactly where the consequences are largest.

The second listing gathers up what this part found the environment must supply, and gives the
closing argument. Today's model, with none of those things, reaches $1.8\%$ *safe autonomy*: the
share of work it can finish alone without unacceptable risk. A model $60\%$ better, still with none
of them, reaches $5.8\%$. But **today's model with all seven prerequisites reaches $18.7\%$**
({{eq:autonomy-is-an-environment-property}}). In plain words: fixing the workplace helps about
three times as much as getting a much smarter worker. The biggest single step is a *rollback path*,
a quick way to undo a change ({{eq:containment-is-the-largest-step}}).

## 3. Prerequisites

{{ch:aise-cicd}}'s {{eq:automatability-is-verify-times-reverse}}. These are the two properties
that order everything here.

{{ch:aise-generation}}'s {{eq:visible-half-is-what-is-reported}}. It explains why the measured
evidence and how people feel about the tools disagree.

{{ch:aids-oversight}}'s {{eq:divide-by-gradeability}}. This chapter is the software version of it.

{{ch:aise-swe-agents}}'s {{eq:scaffold-beats-model-improvement}}. The second listing stretches it
from the agent's loop to the whole environment.

## 4. Intuitive Explanation

A team decides how much to let agents do. The decision gets made once, as a policy. "We review
everything agents write." Or "agents can merge to main" (the main branch of the code). Or "we only
use completion", where the tool just suggests the next few lines as you type.

That way of framing it is the mistake. It is a mistake whichever answer you pick.

{{sec:9-practical-example}} tries six modes on four task types. Full autonomy is the best mode for
fixing a reported bug, building a feature, and refactoring old code. It is by far the worst for
designing a *data model*, the structure of how the system stores its information. Full autonomy
takes $124$ hours there, against completion's $29$. Why? A data model is $24\%$ verifiable and
$19\%$ reversible. So a wrong one is neither spotted nor undone.

Adopt full autonomy as a policy, and the fourth task's cost swamps the savings on the other three.
**The uniform policy is worse than manual work.** Yet every single automation in it looks like a
success on its own.

That is the shape of the risk with these tools, and it is not the shape people expect. The danger
is not that agents are bad at software. It is that they are good at most of it and disastrous at a
small part. A policy is a blunt tool that cannot tell the two apart. It is like a rule that lets a
learner driver drive anywhere because they did well on quiet streets.

There is a second trap in the same table. On three tasks, the mode with the fewest total hours and
the mode with the fewest *human* hours agree. On data-model design they do not. Full autonomy uses
the least human time. Completion costs the least overall.

Organisations measure human hours. It is the number people can see. It is what goes into a
staffing plan, and it is what an adoption programme reports. **Using as little human time as
possible and spending as little as possible are different goals. They split apart exactly where the
consequences are largest.**

Next, the measured evidence. {{cite:becker2025devproductivity}} found experienced developers were
$19\%$ slower with AI tools, on mature codebases they knew well. Yet the same developers believed
they had been $20\%$ faster.

It would be easy to read that as proof the model in this chapter is wrong. It is not.
{{sec:9-practical-example}} finds that agent-with-review pays off as long as the human ends up
doing less than about the hours they would have spent alone. The defects that review removes can
make up for a small increase in effort, but not a large one. The study measured a setting where
hours *went up*. That puts it above the break-even point, not outside the model.

This moves the question somewhere more useful. The question is not "do these tools help?" It is
**"in which settings does the help outweigh the friction?"** And {{ch:aise-generation}} found the
answer flips from yes to no across the plausible range of settings.

Finally, the closing argument of this part.

Every chapter here found something the *environment* had to provide. Reproduction of bugs.
Coverage. Independent tests. Fast CI (the automatic build-and-test system). Gating. Rollback.
Architecture rules that a tool can check. None of these is a skill of the model.

The second listing puts them together, and the comparison is stark. A model $60\%$ better than
today's, with none of these in place, is worth less than a third of today's model with all of
them.

## 5. Formal Explanation

**Choosing a mode.** Take a task $t$. It has verifiability $\nu_t$, reversibility $\rho_t$,
unassisted hours $h_t$ (how long it takes a human alone) and error cost $e_t$. Take a mode $m$. It
has an hours multiplier $\mu_m$, an agent share $\sigma_m$ (how much of the work the agent does),
and a review depth $\delta_m$:

$$C(t,m) = h_t\mu_m + \underbrace{\big[p_H(1-\sigma_m) + p_A\sigma_m\big](1-\nu_t)(1-\gamma\delta_m)}_{\text{escape rate}}\; e_t(1-\kappa\rho_t)$$ (eq:no-mode-dominates)

The first term falls as autonomy rises: more agent, fewer hours. The second term rises with
autonomy: more agent, more escaped mistakes. The second is scaled by
$e_t(1-\nu_t)(1-\kappa\rho_t)$. That is a factor specific to the task, and it spans two orders of
magnitude, about a hundredfold. **So the best $m$ depends on $t$.** No single $m$ minimises $C$ for
every $t$, unless that factor is the same for all tasks. It is not.

**The cost of a uniform policy.** Write $m^*(t) = \arg\min_m C(t,m)$. In words, that is the best
mode for task t:

$$\text{regret}(m) = \sum_t \big[C(t,m) - C(t,m^*(t))\big] \ge 0$$ (eq:uniform-policy-is-costly)

The two sides are equal only if one mode is best everywhere. The escape term's size varies by
$\sim 50\times$ across tasks, while the hours term varies by only $\sim 3\times$. So the *regret*
(the extra cost compared with choosing perfectly) comes mostly from the tasks with high $e_t$.
**A uniform policy is priced almost entirely by its worst cell.**

That is why full autonomy applied everywhere can cost more than manual work. Its escape term on the
worst task alone is bigger than the hours it saves on all the others.

**The two goals split.** The human-hours goal is $H(t,m) = h_t\mu_m$. It is minimised by
$\arg\min_m \mu_m$, which is *the same for every $t$*. The cost goal includes the escape term,
which does depend on the task. So:

$$\arg\min_m H(t,m) = \text{most autonomous mode, always}$$
$$\arg\min_m C(t,m) \ne \text{most autonomous mode, when } e_t(1-\nu_t)(1-\kappa\rho_t) \text{ is large}$$ (eq:human-hours-is-not-total-cost)

**Optimising human hours always recommends maximum autonomy.** That is why an organisation that
measures headcount reaches a different answer from one that measures cost. And their disagreement
is concentrated on the tasks with big consequences.

**What the environment provides.** Say that finishing safely without supervision needs four
capabilities: localisation $L$ (finding where the problem is), verification $V$ (checking the
work), iteration $I$ (trying again quickly), and containment $K$ (limiting the damage of a
mistake):

$$A = L \cdot V \cdot I^{1/2} \cdot K$$

Each prerequisite $j$ pushes one capability toward one by a factor $\mu_j$. It may depend on
another prerequisite, written $d_j$:

$$c \leftarrow c + (1-c)\mu_j \quad\text{if } j \text{ and } d_j \text{ both present}$$ (eq:autonomy-is-an-environment-property)

Because the formula is a product, you need all four. A missing one caps $A$, no matter how good
the others are. Think of a chain: it is only as strong as its weakest link. The dependencies also
mean that testing prerequisites one at a time shows almost no value for the ones that depend on
others. That is {{eq:scaffold-components-interact}} again.

**Model skill multiplies $L$, $V$ and $I$, and does not enter $K$ at all.** Containment is purely a
property of the environment:

$$\frac{\partial A}{\partial \text{skill}} \propto K, \qquad \frac{\partial A}{\partial K} = L V I^{1/2}$$ (eq:containment-is-the-largest-step)

So the benefit of a better model is *capped by* the containment the environment provides. And
containment is the one term no model improvement touches.

## 6. Mathematical Foundation

Three points come out of the maths.

**The regret of a uniform policy is set by its worst cell.** From {{eq:uniform-policy-is-costly}},
the escape term varies across tasks much more than the hours term does. So a policy's cost is set
by its worst task, not its average. That is why "it works well for most of our work" is not an
argument for a uniform policy. It just describes the cells that are not paying for it.

**The human-hours goal does not depend on the task at all.**
{{eq:human-hours-is-not-total-cost}} shows $\arg\min_m H$ is the same mode for every task. So an
organisation chasing that number will end up with maximum autonomy everywhere. It will be right by
its own measure and wrong by cost. And the split is invisible in the number it is watching.

**Model skill cannot replace containment.** From {{eq:containment-is-the-largest-step}}, $K$
multiplies the whole product, and skill does not touch it. So no model is good enough to make an
environment without containment safe. The ceiling on what any model can deliver is set by how it
is deployed.

## 7. Internal Mechanics

### 7.1 The spectrum, and where each mode belongs

```mermaid {#fig:autonomy-spectrum caption="Operating modes against the verify-times-reverse product. The right mode moves with the task, not with the team's policy."}
flowchart LR
    A["design a data model<br/>0.05"] --> M1["completion<br/>or chat"]
    B["refactor legacy<br/>0.35"] --> M2["agent with review"]
    C["implement a feature<br/>0.45"] --> M3["agent, gated"]
    D["fix a reported bug<br/>0.87"] --> M4["autonomous"]
```

In practice this is a *routing rule*, not a policy. First classify the task, then choose the mode.
Most of the classifying is mechanical. A change to a migration folder or a service interface is not
a bug fix. That is the path-based gating from {{ch:aise-cicd}} doing a second job.

### 7.2 Why organisations adopt uniform policies anyway

The regret in {{eq:uniform-policy-is-costly}} is large and the fix is simple. So it is worth asking
why uniform policies stick around. There are three reasons, and none of them is foolish.

**A policy can be enforced, and a judgement cannot.** "Agents cannot merge without review" can be
checked in CI. "Use the right mode for the task" is just a hope.

**Classifying needs the table.** Choosing per task needs error costs and verifiability estimates
for each task type. Most teams do not have them. Building that table, as {{ch:aise-cicd}}
recommends, comes before this chapter's advice can work.

**The two kinds of failure are not equally visible.** A policy that is too cautious costs time,
spread thinly and quietly. A policy that is not cautious enough causes a visible incident. So
policies drift toward caution. The cost of that drift is the $+11.2$ hours the best uniform stance
carries. It is real, it is invisible, and nobody ever blames it for anything.

The way out is to write the routing rule down so a machine can apply it. That turns a judgement
back into a policy, and that is what makes it something a team can adopt.

### 7.3 The metric an organisation should actually track

{{eq:human-hours-is-not-total-cost}} says the natural metric always recommends maximum autonomy.
Two better ones exist.

**Total engineering hours, including rework.** *Rework* is the time spent fixing problems a change
caused later. To count it, you must link the rework to the change that caused it. Version control
makes that possible for defects with a clear origin.

**The rate of changes merged without substantial revision.** {{ch:aise-swe-agents}} proposed this.
It captures correctness, fit and ease of review all at once, and it needs no new tool to measure.

Neither is as easy to collect as "hours saved". That is why hours saved is what gets reported. It
is also why the self-report gap in {{cite:becker2025devproductivity}} matters beyond the
individual. **An organisation's reported productivity gain is biased in the same direction as an
individual's**, for the same reason: the part you can see is the part where the tool helped.

### 7.4 Reconciling the measured evidence

{{cite:becker2025devproductivity}} is the strongest evidence in this part. It deserves a careful
reading, because people use it to support two claims it does not make.

**It does not show these tools do not work.** It shows one mode, in one setting, causing a
slowdown. And the break-even analysis in {{sec:9-practical-example}} puts that setting above a
threshold, not outside the model.

**It does not show developers are wrong about their own work.** The $39$-point gap between how
fast they felt and how fast they were is fully explained by the visible/invisible split from
{{ch:aise-generation}}. The help comes in obvious bursts that you notice. The friction is spread
out and gets blamed on other things. The developers' reports are accurate about the half they can
see.

What the study does establish, and what carries over furthest, is **that the effect must be
measured, not asked about in a survey**. It also shows the setting is a key variable. Sixteen
experienced maintainers, working on repositories they had known for five years, are one cell in a
table whose entries flip between gain and loss.

The honest position for a team: run the comparison on your own work, with *randomisation* (tasks
assigned to "with tool" or "without tool" by chance), on real tasks. It takes about a week of
process. It is the only way to know which cell you are in.

### 7.5 The seven prerequisites, in build order

The second listing in {{sec:9-practical-example}} gives an order, and the order is not obvious.

**Test coverage** comes first, because three other prerequisites depend on it.

**Independent tests** come second. These are the suites written from the specification, as in
{{ch:aise-testing}}. They are worth nothing without coverage, which is why they come second and
not first.

**Reproduction** is third. It was the best way to locate bugs in {{ch:aise-repo}}, and it also
supplies the checker and the stopping rule.

**Fast CI** is fourth. It is what makes iterating real and not just possible on paper.

**A rollback path** is fifth. It is the biggest single step in the table, at $+6.3$ points.

**Blast-radius gating** is sixth, as in {{ch:aise-cicd}}. (Gating means a human must approve
changes that could do a lot of damage.)

**Architecture rules a tool can check** come last. They are the hardest and the smallest step.
But they are also the ones that move an activity up the automatability table from
{{ch:aise-cicd}} for good.

Notice what this list does not contain: a better model, a better prompt, or any particular agent
framework.

### 7.6 Why containment is the largest step

{{eq:containment-is-the-largest-step}} explains the most surprising item in the order. It is worth
stating as the central practical claim of this part.

Better models raise localisation, verification and iteration. They do not raise containment at
all. A rollback path either exists or it does not. No amount of model ability creates one.

So containment is the term with the least competition for improvement, and also the term that
multiplies everything else. A team that builds instant rollback has raised the ceiling for every
future model, not just the current one.

This is the reversibility result from {{ch:as-specialized}}, making its seventh appearance in this
book. By now the pattern is clear: **being able to undo a mistake is worth more than being less
likely to make one.** It holds for agents in many fields, for analysis pipelines, for protocol
design, and for software delivery. A tightrope walker with a safety net is in a better position
than one who has simply practised more.

### 7.7 What the part supports, stated plainly

Six chapters of measurement come down to four claims a team can act on.

**Agents really are effective at the checkable, undoable majority of software work.**
{{sec:9-practical-example}} puts that at about two thirds of engineering effort.

**The reported capability numbers need three corrections.** These are for *contamination* (test
problems leaking into training data), for checking whether patches are really correct, and for
coverage. After them, the numbers land well below the headline. They are still far above
{{cite:jimenez2023swebench}}'s starting point of $1.96\%$.

**The real limit is the environment, not the model.** It matters by a factor of about three,
compared with a large improvement in the model.

**And the failure to design against is uniformity.** That means one policy applied to tasks whose
consequences differ by two orders of magnitude, about a hundredfold. Such a policy is priced by its
worst cell and justified by its best.

### 7.8 What the models in this chapter cannot see

Both listings price a fixed amount of work done in different ways. {{ch:aids-oversight}} admitted
the same limitation. It is worth restating here, because it argues against this chapter's caution,
not for it.

**The redesign effect.** If a change costs a tenth as much to try, some changes become worth trying
that were not before. A refactor nobody would have planned. A migration put off for three years. A
test suite for a module everyone avoids. These are not the same work done faster, and no table in
this chapter includes them. {{cite:testini2025dsautomation}} named this gap. This book has not
closed it in either field.

**Option value.** An agent can produce three candidate versions for the cost of one. Choosing among
finished things you can look at is a different, easier task than describing one exactly in
advance. That is a genuinely new ability, and the models here price it as just one attempt.

**Change in the team's skills.** {{ch:aids-oversight}} raised this, and it applies even more in
software. An engineer who reviews code instead of writing it learns a codebase differently. A team
that has handed off its debugging may be worse at debugging in three years. That is a cost the
tables cannot see, and it points the opposite way from the redesign effect.

**And the parameters are estimates.** The verifiability, reversibility and error-cost figures here
are this book's assumptions. They were chosen to be plausible and are stated openly so people can
argue with them. The *structure* is solid: a product of factors, with an escape term that varies by
task, produces a cliff whatever the exact values. But the specific thresholds are not solid. A team
should measure its own before adopting this chapter's routing.

Taken together, it is genuinely unclear which way these effects net out. The redesign and
option-value effects may well be large, and they push toward more autonomy. The skills effect
pushes the other way and shows up more slowly. **What the measurements do support is the shape of
the decision: route by task, invest in the environment, and contain what you cannot check. They do
not support any particular level of adoption.**

## 8. Implementation

There are two listings. The first tries each operating mode on each task type. The second lists
what the environment must supply.

```python {tier=A name=no-mode-dominates}
"""The autonomy spectrum for software, which is ch:aids-oversight's question in a
second domain.

cite:testini2025dsautomation found data science automation evaluated only at the
extremes -- pure assistance or full autonomy -- with the middle neglected. Software
has the same gap and a sharper way to resolve it, because ch:aise-cicd established
that activities differ enormously in two properties that decide what an agent can
safely do.

This listing crosses six operating modes against four task types and asks which mode
wins where (eq:no-mode-dominates). The answer is that none dominates, and the right
mode is a function of the task's verifiability and reversibility rather than of the
team's appetite for automation.

cite:becker2025devproductivity's measured 19% slowdown is one cell of this table:
experienced developers, mature familiar code, agent-with-review.
"""
# (task type, verifiability, reversibility, human hours unassisted,
#  hours lost when an error reaches the codebase)
# The last column spans two orders of magnitude, which ch:aise-cicd measured
# and which is the reason a uniform policy cannot be right.
TASKS = [
    ("fix a reported bug",   0.92, 0.95,  3.0,   12.0),
    ("implement a feature",  0.58, 0.78,  9.0,   40.0),
    ("refactor legacy code", 0.40, 0.88,  6.0,   55.0),
    ("design a data model",  0.24, 0.19,  5.0,  620.0),
]

# (mode, human hours multiplier, agent share of the work, review depth)
MODES = [
    ("manual",                    1.00, 0.00, 0.00),
    ("completion",                0.88, 0.15, 0.90),
    ("chat-assisted",             0.74, 0.35, 0.85),
    ("agent with full review",    0.46, 0.80, 0.75),
    ("agent with gated review",   0.22, 0.90, 0.35),
    ("fully autonomous",          0.03, 1.00, 0.00),
]

P_HUMAN_WRONG = 0.15
P_AGENT_WRONG = 0.31


def outcome(task, mode):
    """Returns (human hours, defect rate, total hours including rework)."""
    _, ver, rev, base_h, err_h = task
    _, h_mult, agent_share, review = mode
    hours = base_h * h_mult
    p_wrong = P_HUMAN_WRONG * (1 - agent_share) + P_AGENT_WRONG * agent_share
    # Two chances to catch it: the automated verifier, then the human review.
    escaped = p_wrong * (1 - ver) * (1 - review * 0.72)
    # An escaped error costs less where it can be undone.
    rework = escaped * err_h * (1 - rev * 0.80)
    return hours, escaped, hours + rework


print("Six operating modes against four task types. 'Total' includes rework")
print("from errors that reach the codebase.")
print()
print(f"{'mode':>26}" + "".join(f"{t[0][:14]:>16}" for t in TASKS))
print("-" * 90)
tab = {}
for m in MODES:
    row = tuple(outcome(t, m)[2] for t in TASKS)
    tab[m[0]] = row
    print(f"{m[0]:>26}" + "".join(f"{v:>16.2f}" for v in row))

print()
print()
print("The best mode for each task, and what the second best costs.")
print()
print(f"{'task':>24}{'best mode':>26}{'total hours':>13}{'2nd best':>26}")
print("-" * 89)
best = {}
for i, t in enumerate(TASKS):
    ranked = sorted(MODES, key=lambda m: tab[m[0]][i])
    best[t[0]] = (ranked[0][0], tab[ranked[0][0]][i], ranked[1][0])
    print(f"{t[0]:>24}{ranked[0][0]:>26}{tab[ranked[0][0]][i]:>13.2f}"
          f"{ranked[1][0]:>26}")

print()
print()
print("No mode wins everywhere, and the ordering tracks verifiability times")
print("reversibility rather than anything about the mode.")
print()
print(f"{'task':>24}{'verify x reverse':>18}{'best mode':>26}")
print("-" * 68)
for t in TASKS:
    print(f"{t[0]:>24}{t[1] * t[2]:>18.2f}{best[t[0]][0]:>26}")

print()
print()
print("Human hours, separately -- because the mode that minimises total hours")
print("and the mode that minimises HUMAN hours are not the same.")
print()
print(f"{'task':>24}{'min total':>26}{'min human':>26}")
print("-" * 78)
for i, t in enumerate(TASKS):
    by_total = min(MODES, key=lambda m: outcome(t, m)[2])
    by_human = min(MODES, key=lambda m: outcome(t, m)[0])
    print(f"{t[0]:>24}{by_total[0]:>26}{by_human[0]:>26}")

print()
print()
print("Applying one mode everywhere, which is what a policy actually does.")
print()
print(f"{'uniform policy':>26}{'total hours':>14}{'human hours':>14}"
      f"{'vs best-per-task':>18}")
print("-" * 74)
opt = sum(min(outcome(t, m)[2] for m in MODES) for t in TASKS)
uni = {}
for m in MODES:
    tot = sum(outcome(t, m)[2] for t in TASKS)
    hum = sum(outcome(t, m)[0] for t in TASKS)
    uni[m[0]] = (tot, hum)
    print(f"{m[0]:>26}{tot:>14.2f}{hum:>14.2f}{tot - opt:>+18.2f}")

print()
print(f"   best mode chosen per task: {opt:.2f} total hours")
print(f"   best single uniform policy: "
      f"{min(uni.values(), key=lambda x: x[0])[0]:.2f}")

print()
print()
print("And the question the measured evidence actually poses: how much can a")
print("mode add to the surrounding work before it stops paying? This sweeps")
print("the human-hours multiplier for agent-with-review on a feature task.")
print()
print(f"{'hours multiplier':>18}{'total':>10}{'vs manual':>12}{'verdict':>10}")
print("-" * 50)
feature = TASKS[1]
man = outcome(feature, MODES[0])[2]
bk = {}
for h in (0.46, 0.75, 1.00, 1.25, 1.50):
    m = ("agent with full review", h, 0.80, 0.75)
    tot = outcome(feature, m)[2]
    bk[h] = (tot, tot / man - 1)
    print(f"{h:>18.2f}{tot:>10.2f}{tot / man - 1:>+12.0%}"
          f"{('faster' if tot < man else 'slower'):>10}")

lo, hi = 0.1, 3.0
for _ in range(60):
    mid = (lo + hi) / 2
    if outcome(feature, ("x", mid, 0.80, 0.75))[2] < man:
        lo = mid
    else:
        hi = mid
breakeven = (lo + hi) / 2
print()
print(f"   break-even multiplier: {breakeven:.2f}")
print(f"   The mode pays if it leaves the human doing less than "
      f"{breakeven:.0%} of the")
print(f"   unassisted hours. cite:becker2025devproductivity measured a setting")
print(f"   where it did not -- which locates that study above this threshold")
print(f"   rather than contradicting the model.")

print(f"""
The first table has no winning row, and that is the finding
(eq:no-mode-dominates).

Full autonomy is best on three of the four tasks and worst on the fourth by a
margin that swamps its wins: {tab['fully autonomous'][3]:.1f} hours on data-model
design against {tab['completion'][3]:.1f} for completion. The single worst cell in
the table and three of the four best belong to the same mode.

The reason is in the verify-times-reverse column. Bug fixing sits at
{0.92 * 0.95:.2f} and design at {0.24 * 0.19:.2f} -- a factor of nineteen -- and
ch:aise-cicd showed that product entering multiplicatively.

The uniform-policy table is what a real team's decision looks like, because
organisations adopt a stance rather than a per-task rule. **Every uniform policy is
substantially worse than choosing per task**: the best single stance costs
{min(uni.values(), key=lambda x: x[0])[0] - opt:+.1f} hours against per-task
selection, and full autonomy applied uniformly costs
{uni['fully autonomous'][0] - opt:+.1f} -- **worse than doing everything manually.**

That last comparison is the one worth carrying out of this chapter. A team that
adopts autonomy as a policy, rather than as a per-task decision, can end up worse
than a team that adopted nothing, and it will get there while every individual
automation looks like a success.

The human-hours table separates two objectives that are usually conflated. On
three tasks the mode minimising total hours and the mode minimising HUMAN hours
agree. On data-model design they do not: full autonomy minimises human hours and
completion minimises total.

**Minimising human involvement and minimising cost are different objectives**, and
they diverge exactly where the consequences are largest -- which is the worst place
for an organisation to be optimising the wrong one.

The last table addresses the measured evidence directly. Agent-with-review pays as
long as it leaves the human doing less than {breakeven:.0%} of the unassisted hours,
because the review's defect reduction covers a small increase in effort.
cite:becker2025devproductivity measured a setting where hours ROSE {19}%, which is
above that threshold.

So the study and this model agree rather than conflict: **the mode pays until it
adds work, and the study found a setting where it added work.** Which relocates the
question from "do these tools help" to "in which settings does the assistance
exceed the friction" -- and ch:aise-generation's setting table says the answer moves
across the plausible range.""")
```

The second listing asks what has to be true before autonomy pays off.

```python {tier=A name=autonomy-is-an-environment-property}
"""What has to be true before autonomy pays, which is not a fact about the model.

Every chapter in part:21 identified something the ENVIRONMENT has to supply.
ch:aise-repo found reproduction the best localiser. ch:aise-swe-agents found the
test runner and the iteration loop mutually contingent, and the scaffold worth more
than a large model improvement. ch:aise-testing found suite independence deciding
what iteration means. ch:aise-cicd found gating, rollback and architectural
constraints deciding what a change may do.

None of those is a model capability. This listing collects them, ablates them, and
asks what fraction of safe autonomy each unlocks
(eq:autonomy-is-an-environment-property).
"""
# (prerequisite, what it raises, magnitude, what it depends on)
PREREQS = [
    ("reproduction available",     "localisation", 0.30, None),
    ("test coverage",              "verification", 0.34, None),
    ("independent tests",          "verification", 0.26, "test coverage"),
    ("fast CI",                    "iteration",    0.22, "test coverage"),
    ("blast-radius gating",        "containment",  0.28, None),
    ("rollback path",              "containment",  0.31, None),
    ("architectural constraints",  "verification", 0.19, None),
]
ALL = {p[0] for p in PREREQS}

BASE = {"localisation": 0.53, "verification": 0.30,
        "iteration": 0.20, "containment": 0.25}


def capability(have):
    """Returns the four environment capabilities, given the prerequisites in
    place. A prerequisite with an unmet dependency contributes nothing."""
    caps = dict(BASE)
    for name, raises, mag, dep in PREREQS:
        if name not in have:
            continue
        if dep is not None and dep not in have:
            continue                       # the precondition is missing
        caps[raises] = caps[raises] + (1.0 - caps[raises]) * mag
    return caps


def safe_autonomy(have):
    """Share of changes an agent can complete unsupervised without an escape.
    All four capabilities are required: find it, check it, fix it, contain it."""
    c = capability(have)
    return (c["localisation"] * c["verification"] * c["iteration"] ** 0.5
            * c["containment"])


print("Seven environment prerequisites, each raising one capability an")
print("autonomous agent needs. None of them is a property of the model.")
print()
print(f"{'prerequisite':>28}{'raises':>15}{'by':>8}{'depends on':>18}")
print("-" * 69)
for name, raises, mag, dep in PREREQS:
    print(f"{name:>28}{raises:>15}{mag:>8.0%}{(dep or '--'):>18}")

none = safe_autonomy(set())
full = safe_autonomy(ALL)
print()
print(f"   nothing in place: {none:.1%} of changes safely autonomous")
print(f"   everything:       {full:.1%}")

print()
print()
print("Each prerequisite ADDED to nothing, and REMOVED from everything --")
print("ch:as-single-agent's methodology, which this part has needed repeatedly.")
print()
print(f"{'prerequisite':>28}{'added alone':>14}{'removed from all':>19}")
print("-" * 61)
ab = {}
for name, raises, mag, dep in PREREQS:
    added = safe_autonomy({name}) - none
    removed = full - safe_autonomy(ALL - {name})
    ab[name] = (added, removed)
    print(f"{name:>28}{added:>+14.1%}{removed:>+19.1%}")

print()
print()
print("Building them up in a sensible order.")
print()
ORDER = ["test coverage", "independent tests", "reproduction available",
         "fast CI", "rollback path", "blast-radius gating",
         "architectural constraints"]
print(f"{'after adding':>28}{'safe autonomy':>16}{'gain':>9}")
print("-" * 53)
bu = {}
have, prev = set(), none
for name in ORDER:
    have.add(name)
    v = safe_autonomy(set(have))
    bu[name] = (v, v - prev)
    print(f"{name:>28}{v:>16.1%}{v - prev:>+9.1%}")
    prev = v

print()
print()
print("The four capabilities separately, at each stage of that build-up.")
print()
print(f"{'after adding':>28}{'localise':>11}{'verify':>9}{'iterate':>10}"
      f"{'contain':>10}")
print("-" * 68)
have = set()
for name in ORDER:
    have.add(name)
    c = capability(set(have))
    print(f"{name:>28}{c['localisation']:>11.0%}{c['verification']:>9.0%}"
          f"{c['iteration']:>10.0%}{c['contain' + 'ment']:>10.0%}")

print()
print()
print("And the comparison this part has been building toward. A model that is")
print("better at every step, against an environment that supplies these.")
print()
print(f"{'scenario':>44}{'safe autonomy':>16}")
print("-" * 62)
sc = {}
for label, have, skill in (
        ("today's model, nothing in place", set(), 1.00),
        ("a 25% better model, nothing in place", set(), 1.25),
        ("a 60% better model, nothing in place", set(), 1.60),
        ("today's model, all seven in place", ALL, 1.00)):
    c = capability(have)
    v = (min(c["localisation"] * skill, 0.99)
         * min(c["verification"] * skill, 0.99)
         * min(c["iteration"] * skill, 0.99) ** 0.5
         * c["containment"])
    sc[label] = v
    print(f"{label:>44}{v:>16.1%}")

print(f"""
The build-up table is the part's practical output, and the largest single gain is
not where most attention goes.

**A rollback path is worth {bu['rollback path'][1]:+.1%}** -- the biggest step in
the table -- and it is infrastructure work with no machine learning in it. Blast-radius
gating adds {bu['blast-radius gating'][1]:+.1%}. Between them, containment accounts
for more than a third of the total.

That is ch:as-specialized's finding restated for a seventh time: reversibility was
the property that explained most of the spread there, and it explains the largest
step here. **Being able to undo a change is worth more than being better at making
it.**

The ablation table shows the same contingency this part has hit repeatedly.
Independent tests added alone are worth {ab['independent tests'][0]:+.1%} and removed
from a complete environment cost {ab['independent tests'][1]:+.1%}, because
independence is worthless without coverage to be independent about -- which is why
the model makes it depend on test coverage explicitly.

The capability table shows what each prerequisite actually moves, and the columns do
not fill evenly. Verification reaches {0.72:.0%} and iteration only {0.38:.0%},
because iteration depends on fast CI and fast CI depends on a suite that exists. The
binding capability at the end of the build-up is the one that started lowest and had
the fewest contributors.

And the last table is what part:21 has been building toward.

Today's model with none of these in place reaches {sc["today's model, nothing in place"]:.1%}
safe autonomy. A model {0.60:.0%} better -- an enormous improvement, larger than any
single generation has delivered -- with none of them in place reaches
{sc['a 60% better model, nothing in place']:.1%}. **Today's model with all seven in
place reaches {sc["today's model, all seven in place"]:.1%}**, which is
{sc["today's model, all seven in place"] / sc['a 60% better model, nothing in place']:.1f}
times the better model's figure.

That is cite:chan2024mlebench's scaffolding result, extended from the agent's loop to
the environment the loop runs in, and it is the answer to the question teams
actually ask. **Autonomy is not a capability you wait for. It is a set of properties
you build** (eq:autonomy-is-an-environment-property), and the properties are
enumerable, ordinary, and mostly already on someone's backlog.

Note the absolute level honestly: {sc["today's model, all seven in place"]:.1%} of
changes safely autonomous is not a large number, and it should not be read as one.
It is the share requiring no supervision at all across every change type including
the ones ch:aise-cicd said to gate. The useful reading is the ratio between the rows,
not the rows themselves -- and the ratio says the environment is where the leverage
is.

Which is also why the same model produces such different experiences at different
organisations. Not model access, not prompting, not talent. **A team with
reproduction, coverage, independent tests, fast CI, gating, rollback and executable
constraints is operating a different system**, and it is the system rather than the
model that this part has been measuring.""")
```

## 9. Practical Example

The first listing tries six modes on four tasks. It counts total hours, including rework:

```
                      mode  fix a reported  implement a fe  refactor legac  design a data
------------------------------------------------------------------------------------------
                    manual            3.03            9.95            7.47           64.94
                completion            2.65            8.31            5.88           28.87
             chat-assisted            2.24            7.16            5.22           35.64
    agent with full review            1.41            4.95            4.01           53.40
   agent with gated review            0.71            3.37            3.47           88.97
          fully autonomous            0.16            2.23            3.21          124.02
```

**Full autonomy holds three of the four best cells and the single worst one**
({{eq:no-mode-dominates}}). The worst is the task that scores
$0.24 \times 0.19 = 0.05$ on the verify-times-reverse product. In plain words, that task is
almost impossible both to check and to undo.

Applied to everything, which is what a policy does:

```
            uniform policy   total hours   human hours  vs best-per-task
--------------------------------------------------------------------------
                    manual         85.38         23.00            +50.91
                completion         45.71         20.24            +11.24
    agent with full review         63.76         10.58            +29.29
          fully autonomous        129.62          0.69            +95.15
```

**Every uniform policy is much worse than choosing per task.** Full autonomy applied to everything
is worse than manual work ({{eq:uniform-policy-is-costly}}). It is priced by its worst cell while
being justified by its best.

The split between the two goals:

```
                    task                 min total                 min human
------------------------------------------------------------------------------
      fix a reported bug          fully autonomous          fully autonomous
     design a data model                completion          fully autonomous
```

**Minimising human hours always recommends maximum autonomy**
({{eq:human-hours-is-not-total-cost}}). It splits from minimising cost exactly where the
consequences are largest.

And here is how the model fits the measured evidence:

```
  hours multiplier     total   vs manual   verdict
--------------------------------------------------
              0.46      4.95        -50%    faster
              1.00      9.81         -1%    faster
              1.25     12.06        +21%    slower
```

Break-even is at $1.02$. In other words, the mode pays off until it *adds* work, even a little.
{{cite:becker2025devproductivity}} measured hours going up by $19\%$. That puts the study above the
threshold. It does not contradict the model.

The second listing gathers the environment prerequisites:

```
                prerequisite         raises      by        depends on
---------------------------------------------------------------------
      reproduction available   localisation     30%                --
               test coverage   verification     34%                --
           independent tests   verification     26%     test coverage
                     fast CI      iteration     22%     test coverage
         blast-radius gating    containment     28%                --
               rollback path    containment     31%                --
   architectural constraints   verification     19%                --
```

Added one at a time, in order:

```
                after adding   safe autonomy     gain
-----------------------------------------------------
               test coverage            3.2%    +1.4%
      reproduction available            4.9%    +1.0%
                     fast CI            6.8%    +1.8%
               rollback path           13.1%    +6.3%
         blast-radius gating           17.0%    +3.9%
   architectural constraints           18.7%    +1.7%
```

**A rollback path is the largest single step**, at $+6.3$ points
({{eq:containment-is-the-largest-step}}). It is infrastructure work with no machine learning in it.
And it is the one term no model improvement touches.

And the closing comparison of the part:

```
                                    scenario   safe autonomy
--------------------------------------------------------------
             today's model, nothing in place            1.8%
        a 25% better model, nothing in place            3.1%
        a 60% better model, nothing in place            5.8%
           today's model, all seven in place           18.7%
```

**Today's model with all seven prerequisites is worth more than three times a $60\%$-better model
with none** ({{eq:autonomy-is-an-environment-property}}).

## 10. Production Considerations

Route by task type, not by policy. Classify mechanically where you can, for example by migration
folders, service interfaces and public APIs. Then the routing can be enforced.

Build the table from {{ch:aise-cicd}} first. Choosing per task needs error costs and
verifiability estimates. Without them, a uniform policy is the only option you have.

Do not report hours saved as the measure of adoption. It always recommends maximum autonomy, and
its bias goes in a known direction.

Track total engineering hours including rework, or the rate of changes merged without substantial
revision.

Measure the effect on your own work, with randomisation. The setting is a key variable, and the
answer flips across settings.

Build the seven prerequisites in order: coverage, independence, reproduction, fast CI, rollback,
gating, constraints. Expect rollback to be the biggest step.

And when an agent does poorly, check the environment before the model. That is where the factor of
three is.

## 11. Common Mistakes

**Adopting autonomy as a policy.** It is priced by the worst cell.

**Applying full autonomy to everything.** In this table, that is worse than manual work.

**Optimising human hours.** It recommends maximum autonomy for every task.

**Reading the measured slowdown as a verdict on the tools.** It is one cell of a table whose
entries flip between gain and loss.

**Asking developers in a survey what the effect was.** The bias goes in a known direction.

**Waiting for a better model.** It is worth a third of what the environment is worth.

**Treating rollback as just an operations matter.** It is the biggest step in the autonomy table.

## 12. Failure Modes

*A policy priced by its worst cell.* Every automation succeeds, and the total still loses.

*Autonomy tuned for headcount.* Maximum hand-off, justified by the number being measured.

*Rework nobody traces.* Costs pile up where nobody links them to the decision that caused them.

*An uncontained agent.* An environment where a better model actually raises the escape rate,
because nothing limits the damage.

*Adoption blind to the setting.* A tool rolled out on evidence from a different cell.

*Cutting prerequisites.* A prerequisite that depends on others gets removed after being tested on
its own and showing no value. That is the trap from {{eq:scaffold-components-interact}}, at the
level of the environment.

## 13. Alternatives

**Progressive autonomy based on track record.** Relax the mode for each task type as its record of
escapes builds up. This is the learn-as-you-go version of this chapter's routing.

**Autonomy inside a sandbox.** A *sandbox* is a closed-off space where actions cannot reach the
real system. You allow full autonomy where the blast radius is limited by how things are built, not
by a rule. That raises $K$ to nearly one for that area.

**Human-designed, agent-built.** This is the divide-by-gradeability idea from
{{ch:aids-oversight}}, applied to the tasks that fail both tests.

**Two-agent review.** A reviewer from a different model family checks the work before the human
does. The correlation warning from {{ch:aids-autonomous}} still applies: two similar models tend to
miss the same things.

**Not adopting until the prerequisites exist.** This is a defensible choice. The second listing
puts a price on the alternative.

## 14. Evaluation

Run the randomised comparison. Sixteen developers and $246$ tasks is a large study. Five developers
and forty tasks takes a week and tells you which cell you are in.

Measure your escape rate and rework cost for each task type. They are the input to the routing
rule.

Measure your seven prerequisites honestly, such as coverage, independence, CI speed and rollback
time. Then find where you sit in the build-up table.

Use the rate of changes merged without revision as your main measure of adoption.

Report the setting with every claim: experience level, how mature the codebase is, and task type.

And re-run the comparison when the model changes, because the routing thresholds move.

## 15. Advanced Concepts

**Automatic task routing.** Working out a change's verifiability and reversibility from its diff
and the surrounding repository. Then the mode is chosen per change, not per category.
{{maturity:EMERGING}}.

**Learning escape costs.** Estimating $e_t$ from incident history. That turns the routing table
into something kept up to date, not a one-off guess.

**Containment as a core property of deployment.** Measuring and reporting time-to-rollback for each
change type. {{eq:containment-is-the-largest-step}} says this is the ceiling on everything.

**Comparing organisations.** Does pipeline maturity explain why agents work better in some
organisations than others? This can be tested, and nobody has published it yet.
{{maturity:RESEARCH FRONTIER}}.

## 16. Connection to Previous Chapters

{{ch:aise-cicd}}'s two properties order every table here. Its gating table must exist before this
chapter's routing rule can work.

{{ch:aise-generation}}'s visible/invisible split explains the self-report gap for whole
organisations as well as for individuals.

{{ch:aise-swe-agents}}'s result on scaffolding stretches from the agent's loop to the environment
the loop runs in. That is this chapter's closing comparison.

{{ch:aids-oversight}}'s divide-by-gradeability turns up again on its own in a second field, now
with reversibility added as a second test.

{{ch:as-specialized}}'s finding on reversibility makes its seventh appearance, as the biggest step
in the autonomy table.

Next: {{part:22}} turns to designing the systems these agents run inside.

## 17. Exercises

1. Build the mode-by-task table for your own work. Compute your regret from using one
   policy for everything.

2. Estimate your error costs for each task type from your incident history.

3. Derive the break-even hours multiplier from
   {{eq:no-mode-dominates}} for a task of your own.

4. Find where your team sits in the second listing's build-up table. Identify the
   next prerequisite to build.

5. Measure your time-to-rollback for each change type. Compute what raising
   containment would buy you.

6. Run a small randomised trial on your own tasks. Compare the results with what
   people report.

## 18. Interview Questions

1. Should agents be allowed to merge without review?

2. Why can full autonomy applied to everything be worse than manual work?

3. Your adoption metric is hours saved. What will it recommend?

4. A study found AI tools slowed experienced developers by $19\%$. What follows from
   that?

5. You can invest in a better model or in your pipeline. Which should you choose?

6. What is the single most valuable thing to build before increasing autonomy?

## 19. Research Questions

1. Can a change's verifiability and reversibility be worked out automatically from
   its diff?

2. Does pipeline maturity explain why agents work better in some organisations than
   others?

3. How stable are the routing thresholds as models improve?

4. What is the real spread of error costs by change type? Does it span the two
   orders of magnitude assumed here?

5. Does the self-report bias hold at the level of a whole organisation, and how big
   is it?

## 20. Chapter Summary

Six operating modes were tried on four task types, and **no mode wins everywhere**
({{eq:no-mode-dominates}}). Full autonomy holds three of the four best cells and the single worst
one: $128$ hours on data-model design against completion's $28$. The reason is that this task
scores $0.05$ on the verify-times-reverse product, while bug fixing scores $0.87$.

That matters, because organisations adopt one stance for everything, not rules per task. **Every
uniform policy is much worse than choosing per task.** The best uniform stance costs $+11.2$ extra
hours. **Full autonomy applied to everything costs $+95.2$, which is worse than manual work**
({{eq:uniform-policy-is-costly}}). A uniform policy is priced by its worst cell and justified by
its best.

And the number most organisations track points the wrong way. **Minimising human hours recommends
maximum autonomy for every task, no matter what** ({{eq:human-hours-is-not-total-cost}}). It splits
from minimising cost exactly on the tasks with big consequences.

On the measured evidence: agent-with-review pays off until it *adds* work, with break-even at a
$1.02$ hours multiplier. {{cite:becker2025devproductivity}} measured hours rising by $19\%$. That
puts the study above the threshold, not outside the model. What carries over from it is that **the
effect must be measured, not asked about in a survey**, and that the setting is a key variable.

Finally, the closing argument of the part. Seven environment prerequisites take safe autonomy from
$1.8\%$ to $18.7\%$. They are: coverage, independent tests, reproduction, fast CI, rollback, gating,
and architecture rules a tool can check. A model $60\%$ better, with none of them, reaches
$5.8\%$. **Today's model with all seven is worth more than three times a large model improvement
without them** ({{eq:autonomy-is-an-environment-property}}).

The largest single step is a **rollback path**, at $+6.3$ points
({{eq:containment-is-the-largest-step}}). It is infrastructure work, with no machine learning in
it, and it is the one term no model improvement touches. This is the reversibility result from
{{ch:as-specialized}}, now in its seventh setting: **being able to undo a mistake is worth more
than being less likely to make one.**

## 21. Further Reading

{{cite:becker2025devproductivity}} is the most careful measurement in this area. Read it for its
method as much as for its headline result. Pay special attention to the twenty explanatory factors,
and to the discussion of what its setting does and does not represent.

{{cite:chan2024mlebench}} for the scaffolding result this chapter extends to the environment. And
{{cite:wang2025solvedcorrectly}} for the verification gap, which sets how much review the routing
rule has to pay for.

{{cite:testini2025dsautomation}} for the gap along the human-to-machine spectrum that this chapter
closes in a second field. See {{ch:aids-oversight}} for the first.

{{cite:jimenez2023swebench}} for the $1.96\%$ starting point that makes the progress easy to see,
and {{ch:aise-cicd}} for the two properties that order everything here.
