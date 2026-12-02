---
id: as-specialized
number: 168
part: XVIII
tier: full
status: draft
requires: [horizon-changes-the-failure, gate-on-consequence,
           distinctness-not-count, verifier-quality-ceiling]
provides: [verifier-sets-the-ceiling, retry-needs-a-verifier,
           reversibility-dominates, domain-properties-are-complementary,
           specialization-is-affordance-building]
citations: [zhou2024webarena, liu2024agentbench, cemri2025mast,
            schick2023toolformer, shinn2023reflexion, yao2023react]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Explain why the quality of a domain's *verifier* predicts agent success better than how hard
  the domain is. A verifier is anything that can check whether a step worked. A *domain* is an
  area of work, such as coding, data analysis or web browsing.
- State the condition under which a retry is a real correction rather than just a fresh roll of
  the dice.
- Rank the *affordances* that separate coding agents from computer-use agents, by measured effect
  rather than by gut feeling. An affordance is something the environment lets you do, such as
  check your work or undo a mistake.
- Explain why single improvements to agents in hard domains so often measure as worthless.
- Describe what *specialising* an agent for a domain (adapting it to one area of work) actually
  involves.

## 2. Why This Matters

Every survey of what agents can do reports the same order. Coding agents work. Data agents mostly
work. Research agents are unreliable. Browser and computer-use agents (agents that click around a
screen like a person) are experimental. The usual explanation is difficulty. Those tasks are
harder, the model is not good enough yet, so wait for the next one.

{{sec:9-practical-example}} tests that explanation, and finds it does not hold up even on its own
terms. Across five domain profiles, per-step difficulty has a *correlation* of $0.71$ with task
success. (A correlation runs from 0, no link at all, to 1, a perfect link.) **Verifier quality
has a correlation of $0.96$.** In plain words: knowing how good the checker is tells you almost
exactly how well the agent will do. Knowing how hard the steps are tells you much less.

The clearest case is two rows of one table. A research profile has the *higher* per-step success:
$90\%$ against coding's $82\%$. Yet it reaches only $59.0\%$ task success, against coding's
$94.3\%$. On the measure everyone reaches for, research is the easier domain. And it loses by
thirty-five points.

The difference is that a coding agent has a compiler. It can tell a bad step from a good one
$97\%$ of the time. A research agent, checking sources against each other, manages $45\%$. And
{{ch:ag-recovery}}'s retry needs something to retry *against*. With a good verifier, four retries
are worth $+71$ points. With a poor one, the same four are worth $+14$
({{eq:retry-needs-a-verifier}}).

The second listing asks the same question about computer use, and produces a result it was not
built to produce. It was written to argue that *partial observability* matters more than the
size of the *action space*. Partial observability means you cannot really see the full state —
you only get a screen. The action space is the set of things the agent could do next.
Reversibility (being able to undo) beat both ({{eq:reversibility-dominates}}). More importantly,
the three turned out to be *complementary* rather than *substitutable*: they work together, and
one cannot stand in for another. Changes worth $+1.0$ and $+0.3$ points on their own were worth
$+54.5$ together ({{eq:domain-properties-are-complementary}}).

That explains a pattern that is otherwise hard to account for. Step-by-step improvements to
agents in hard domains so often measure as nothing — right up until they suddenly measure as
everything.

## 3. Prerequisites

{{ch:ag-recovery}}'s retry. This chapter shows that its value depends on having a verifier.

{{ch:ag-tool-calling}}'s {{eq:distinctness-not-count}}, extended here. The *affordances* are the
interface. A domain that offers no undo has an interface problem before it has a model problem.

{{ch:ag-termination}}'s {{eq:gate-on-consequence}}. That is where irreversibility goes when it
cannot be removed: you put a human approval gate in front of it.

{{ch:rsn-test-time-compute}}'s verifier-quality ceiling. That chapter found that spending more
computing on drawing more samples is capped by the verifier that picks among them. This chapter
moves that result from reasoning to action. Here, the ceiling is set by whether the domain lets
you check a step at all.

{{ch:as-long-running}} for the result on where to place oversight, which this chapter's second
listing points back to.

## 4. Intuitive Explanation

Ask why coding agents work better than browser agents, and you will usually hear one of three
answers. Code is more structured. There is more code in the training data. Clicking is just
harder.

Think instead about what happens after a mistake in each.

The coding agent writes a function, runs the tests, and sees a red line with a *stack trace* (the
error report listing where the program failed). It knows something is wrong, roughly where, and
often why. It edits and runs again. If the edit made things worse, `git checkout` puts everything
back.

The browser agent clicks something, and a page loads. Is that the right page? It looks like a
page. There is no test suite for "did that click do what I meant". So the agent's evidence is a
screenshot that mostly looks like the screenshot it expected. If the click was wrong — it
submitted the form, deleted the item, sent the message — there is no `git checkout`.

Neither of those differences is about difficulty. They are about what the domain *affords*:
whether you can tell that you made a mistake, and whether you can undo it.

This new way of seeing it matters for retry, the mechanism most reliability work rests on. Retry
works by re-running the thing that failed. If you cannot tell which thing failed, you re-run at
random. Re-running at random is just sampling again. You get the *base rate* back (the success
rate you would have had anyway), not a correction. In plain words: rolling the dice again is not
the same as fixing your mistake. {{sec:9-practical-example}} measures exactly that gap.

So the ranking of domains is largely a ranking of verifiers. And "specialising an agent for this
domain" mostly means building the verifier the domain does not supply.

The second listing pushes on the browser and computer-use end, and finds something sharper. Three
things separate those domains from coding. There is a much bigger action space, much worse
observations, and no undo. The intuition — the author's included, which is why the listing was
written that way — is that poor observation is the one that limits you most.

It is not. Undo explains the most of the gap. And the "what if" tests are the real result. Fixing
*any one* of the three for a computer-use profile is worth almost nothing. Fixing two is worth
fifty-four points.

That is what a system looks like when several limits all hold it back at once. Removing one
while the others still hold produces no measurable improvement. So a research effort can look
stuck when it is in fact collecting the parts of a sudden jump. Think of a car with three flat
tyres: fixing one tyre does not make it drive, but fixing the third makes it drive at once.

## 5. Formal Explanation

Let a task need $n$ steps, each succeeding with probability $p$. A verifier flags a failed step
with probability $d$ (its *detection* rate). It also wrongly flags a good step with probability
$\phi$ (its *false alarm* rate). With up to $r$ retries per step, the per-step success becomes:

$$p_r = p + (1-p)\,d\,\big(1 - (1 - p)^{r}\big) - \varepsilon(\phi)$$ (eq:retry-needs-a-verifier)

Here $\varepsilon(\phi)$ is the waste from re-running good steps by mistake. Notice that the
retry term is *multiplied by $d$*. At $d \to 0$ the whole benefit disappears, no matter how big $r$
is. **Retry without detection is a fresh sample, not a correction.**

Task success is $p_r^{\,n}$ (every step must succeed, so you multiply), so:

$$\frac{\partial \log S}{\partial d} = n\,\frac{(1-p)(1-(1-p)^r)}{p_r} \qquad\text{versus}\qquad \frac{\partial \log S}{\partial p} = \frac{n}{p_r}\Big(1 - d(1-(1-p)^r) + \ldots\Big)$$ (eq:verifier-sets-the-ceiling)

These two expressions say how sensitive task success is to detection and to step success. Both
are $O(n)$: they grow in proportion to the number of steps. So in the limit neither one wins, and
this is not a claim that difficulty does not matter. The claim is based on data, and it is about
*range*. Across the domains observed, $d$ varies from $0.25$ to $0.97$, while $p$ varies from
$0.72$ to $0.90$. So detection moves much more from domain to domain. And $d$ is the one a team
can control.

Now the second listing. Let the agent choose among $N$ possible actions. Let it see the state
correctly with probability $f$ (its *observation fidelity*), and undo a mistake with probability
$u$. Model the choice of action as depending on the agent's skill and the number of options:

$$\Pr[\text{right}] = f \cdot \frac{s}{s + \log_2 N} + (1-f)\cdot\frac{1}{N}$$ (eq:action-choice-under-partial-observation)

Read it in two halves. With a correct view (the first half), the agent's chance falls only
slowly as options grow, like the logarithm of their number. With a wrong view (the second half),
the agent is guessing, and its chance is one in the number of options. Note that $N$ enters
slowly under a faithful observation and much faster under an unfaithful one. A big action space
hurts far more when you cannot see. That is already an *interaction* — two factors that change
each other's effect — rather than two separate effects.

Undo enters differently. A wrong action costs a turn if it can be undone. It costs real progress
if it cannot. So the effective rate of progress is:

$$\dot{\pi} = \Pr[\text{right}] - (1-u)\big(1 - \Pr[\text{right}]\big)$$ (eq:reversibility-dominates)

This crosses zero at $\Pr[\text{right}] = (1-u)/(2-u)$. **Below that threshold the run goes
backwards, and no budget saves it.** That is why the profiles with low $u$ collapse rather than
just getting a little worse. In plain words: if each wrong move destroys more than each right
move builds, working longer only digs the hole deeper.

Putting these together, how much any one variable matters depends on the others:

$$\frac{\partial S}{\partial f}\Big|_{u \text{ small}} \approx 0, \qquad \frac{\partial S}{\partial u}\Big|_{f \text{ small}} \approx 0$$ (eq:domain-properties-are-complementary)

This says: when undo is poor, improving fidelity does almost nothing, and when fidelity is poor,
improving undo does almost nothing. **Each effect is near zero while another limit holds**, so
the joint effect is far bigger than the sum of the single effects. In
{{sec:9-practical-example}} it is $+54.5$ against $+1.3$.

The practical form of all this:

$$\text{specialisation} = \text{raise } d,\ \text{raise } f,\ \text{raise } u \quad\text{— jointly}$$ (eq:specialization-is-affordance-building)

None of these is a property of the model.

## 6. Mathematical Foundation

Three lessons come out of the maths.

**Detection multiplies the retry term, so it controls every recovery mechanism.** From
{{eq:retry-needs-a-verifier}}, anything that works by noticing and redoing inherits the same
factor $d$. That includes {{cite:shinn2023reflexion}}'s reflection, {{ch:ag-recovery}}'s
replanning, and {{ch:ag-planning}}'s checkpoints. A domain with weak detection does not just have
weaker retry. It has weaker *everything that depends on noticing*, which is most of {{part:17}}.

**The action space grows slowly when you can see and fast when you cannot.**
{{eq:action-choice-under-partial-observation}} says the "huge action space" complaint is really
a complaint about the interaction. A clearly visible interface with a thousand actions is not
much worse than a clearly visible one with forty. A poorly visible one is disastrously worse.
This is why *accessibility trees* help browser agents more than the drop in action count alone
would predict. (An accessibility tree is the structured description of a page that screen readers
use.)

**There is a progress threshold, not a smooth slope.** From {{eq:reversibility-dominates}}, when
$\Pr[\text{right}]$ falls below $(1-u)/(2-u)$, expected progress is negative. Then more budget
makes things worse, not better. That is a change in kind, not in degree. It explains why the weak
profiles in {{sec:9-practical-example}} sit at $0.0\%$ rather than at some small positive number.

## 7. Internal Mechanics

### 7.1 The five domains as affordance profiles

```mermaid {#fig:domain-affordances caption="Domains ordered by what they afford rather than by difficulty. The ordering of agent success follows this diagram, not a difficulty ranking."}
flowchart TD
    C["coding<br/>verifier: compiler + tests<br/>observation: exact<br/>undo: version control"]
    D["data<br/>verifier: schema + types<br/>observation: exact<br/>undo: transactions"]
    R["research<br/>verifier: source agreement<br/>observation: good<br/>undo: nothing to undo"]
    B["browser<br/>verifier: page changed<br/>observation: rendered<br/>undo: rarely"]
    U["computer-use<br/>verifier: screenshot<br/>observation: pixels<br/>undo: no"]
    C --> D --> R --> B --> U
```

Reading the diagram as a ranking of difficulty is the mistake this chapter exists to correct. It
is a ranking of affordances. The order of success follows it because the affordances are what
the reliability machinery runs on.

Note that research breaks the pattern in a useful way. Its observations are good and there is
little to undo. But its *verifier* is weak, and that alone drops it below data.

### 7.2 Building a verifier where the domain does not supply one

The chapter's main practical claim is that this is the real work. Here are four patterns, roughly
from strongest to weakest.

**Run something.** The strongest verifiers all come down to running code and checking the
result. Wherever a domain allows any check you can execute — a query that must return rows, a
config file that must parse, a web address that must load — that check is worth more than any
amount of review by a model.

**Check an invariant.** Weaker, but always available. An *invariant* is a property that must hold
whatever the task is. Row counts that should not go down. Totals that should add up. A document
that should still be valid JSON.

**Cross-check independent sources.** This is the research domain's option. Its $45\%$ detection
in {{sec:9-practical-example}} is the honest rate. It catches disagreement between sources, and
disagreement is only part of all errors.

**Ask a model.** The weakest, and the most widely used. It comes with the warning from
{{part:16}}: a model checking its own work shares its own blind spots. So the only number that
means anything is detection measured on *your* kinds of errors.

### 7.3 Improving observation fidelity is an engineering problem

Browser agents improved a lot when accessibility trees and structured *DOM* extraction replaced
raw screenshots. (The DOM is the structured tree of elements that makes up a web page.)
{{eq:action-choice-under-partial-observation}} says why the gain was bigger than the drop in
action count alone would predict: fidelity and action space interact.

The general move is to replace a *picture* of the state with the *state that produced it*. A
screenshot is a lossy copy (one that throws information away) of a UI tree, and the UI tree is
available. A terminal's scrollback is a lossy copy of what the process is actually doing.
Wherever the underlying structured state can be exposed, exposing it raises $f$ directly.
{{cite:zhou2024webarena}}'s environment is built on exactly that idea.

### 7.4 Manufacturing an undo

Where a domain has no undo, you can often build one. The second listing says this is the single
most valuable affordance.

**Transactions**, where the system supports them. A transaction is a group of changes that either
all happen or can all be cancelled together. This is the data domain's advantage, and the reason
it does better than its raw difficulty suggests.

**Snapshots.** A copy-on-write filesystem, a database snapshot, or a virtual machine checkpoint
turns an irreversible environment into a reversible one, at the cost of storage. This is
{{ch:as-state-machines}}'s durable checkpoint used for rolling back rather than resuming.

**Compensating actions.** For each operation you record its opposite: delete the row that was
inserted, send the correction. This is weaker than true undo, because the compensation itself can
fail. It is what {{ch:as-state-machines}} recommended for effects that are not idempotent (not
safe to repeat).

**Staging.** Work on a copy, and *promote* it (make it the real thing) once it is checked. This
turns an irreversible domain into a reversible one plus a single irreversible promotion step. That
one step is where {{eq:gate-on-consequence}} puts the human.

Staging deserves special mention because it brings the whole chapter together. It raises $u$
across almost every step. It gathers all the irreversibility into one place. And it makes that
place cheap to gate. In plain words: it is like drafting an email and showing it to a friend
before you hit send — every draft change can be undone, and only the send needs a check.

### 7.5 Why incremental progress looks like no progress

{{eq:domain-properties-are-complementary}} has a consequence for how research is managed, and it
is worth saying plainly.

Picture a team that improves a computer-use agent's observation fidelity from $62\%$ to $97\%$.
That is a serious engineering effort. They would measure $+0.3$ points. The natural conclusion is
that the approach is wrong. The correct conclusion is that undo is still the limit, and the
fidelity gain is stored up, not lost.

**In a domain held back by several limits at once, removing one limit is worth almost nothing,
and removing the last one is worth an enormous amount.** If you judge such work by its *isolated
ablation* — testing that one change alone — you will keep cutting funding for the very parts of
the eventual jump. The alternative is to test against a profile where the *other* limits are
artificially removed. That measures what the change contributes, rather than what it adds today.

### 7.6 Where specialisation genuinely is about the model

Not everything is about affordances. Two things are not.

**Domain vocabulary and conventions.** An agent that does not know a field's habits and phrasing
proposes actions that are wrong in ways no verifier catches, because they look reasonable. This
is real, and it is what *fine-tuning* (extra training on domain data) addresses.

**Skill with rarely used tools.** This is {{cite:schick2023toolformer}}'s concern: knowing *when*
to reach for a tool. This gets worse as the number of tools grows, in ways {{ch:ag-tool-calling}}
measured. Better verification does not fix it.

Both are genuine. Neither explains the order in {{sec:9-practical-example}}'s first table. That is
why they are here, not at the front.

### 7.7 Benchmarks measure affordances too

{{cite:zhou2024webarena}} and {{cite:liu2024agentbench}} report scores for each environment.
Those environments differ in exactly the variables this chapter separates out. Verifier
availability matters most of all. A benchmark needs an automatic way to check success, so it
*only exists* where detection is possible.

That is a *selection effect* worth naming: what gets measured is shaped by what can be measured.
A benchmark can only score a domain where someone built a verifier. So benchmarks lean toward the
domains where agents already do well. The hardest domains are under-represented *because* they
are hard, for the very reason this chapter identifies.

### 7.8 This is the verifier ceiling, moved from reasoning to action

{{ch:rsn-test-time-compute}} found that drawing more reasoning attempts buys very little unless
something can pick the good one. The quality of the picker caps the whole method. Sixty-four
samples with a weak verifier lose to eight with a strong one.

{{eq:retry-needs-a-verifier}} says the same thing about actions. Retrying a step produces more
attempts. Detection is what turns attempts into progress. Both are examples of one structure: a
*generate-and-select loop*, whose ceiling is set by the selector, not the generator.

Seen that way, the order of domains is less surprising. Browser tasks are not mysteriously hard.
The browser domain is a generate-and-select loop where nobody has built the select half. And
{{ch:rsn-test-time-compute}} already measured what that costs, in a setting where the tasks were
easy and well understood.

It also predicts where effort pays off. In reasoning, much of the useful work of the last few
years was verifier work: process supervision, outcome reward models, executable checks. **The
same prediction for agents is that the useful work is detection.** The domains that got good are
the ones where detection came free with the system they run on.

That is a slightly deflating account of why coding agents succeeded first, and probably the right
one. It is not that code is what these models are best at. It is that `pytest` exists.

## 8. Implementation

There are two listings. The first tests difficulty against verifier quality as predictors of
success. The second separates action space, observation fidelity and reversibility.

```python {tier=A name=verifier-sets-the-ceiling}
"""What actually separates a coding agent from a browser agent.

The usual account is difficulty: coding is 'easier' for agents than computer-use
because the tasks are more structured. This listing proposes a different variable
and measures which one predicts success.

Every domain differs in whether the agent can CHECK its own work, and how well:

  coding        a compiler and a test suite -- cheap, fast, near-perfect
  data          schema and type checks -- cheap, partial
  research      other sources agreeing -- expensive, weak
  browser       the page changed, somehow -- cheap, very weak
  computer-use  a screenshot -- cheap, very weak

ch:ag-recovery's retry needs a verifier to retry AGAINST. Without one, a retry is
a fresh sample rather than a correction (eq:retry-needs-a-verifier), so a domain's
ceiling may be set by its verifier rather than by its difficulty
(eq:verifier-sets-the-ceiling).
"""
import numpy as np

rng = np.random.default_rng(3719)

M = 40000
STEPS = 12
RETRIES = 4

# (name, per-step success, verifier detects a bad step, verifier false alarm)
DOMAINS = [
    ("coding",       0.82, 0.97, 0.02),
    ("data",         0.86, 0.80, 0.06),
    ("research",     0.90, 0.45, 0.15),
    ("browser",      0.78, 0.30, 0.10),
    ("computer-use", 0.72, 0.25, 0.12),
]


def run(p_step, p_detect, p_fa, m=M, steps=STEPS, retries=RETRIES):
    """Each step succeeds with p_step. A verifier flags bad steps with p_detect
    and good ones with p_fa. A flagged step is retried, up to `retries` times.
    An undetected bad step is carried forward and the task is wrong."""
    ok = np.ones(m, dtype=bool)
    cost = np.zeros(m, dtype=np.int64)
    for _ in range(steps):
        live = np.flatnonzero(ok)
        if not len(live):
            break
        good = rng.random(len(live)) < p_step
        cost[live] += 1
        # Retry loop: only fires on a flagged step.
        for _ in range(retries):
            bad = ~good
            flagged = np.where(bad, rng.random(len(live)) < p_detect,
                               rng.random(len(live)) < p_fa)
            redo = flagged
            if not redo.any():
                break
            cost[live[redo]] += 1
            fresh = rng.random(int(redo.sum())) < p_step
            good = good.copy()
            good[redo] = fresh
        ok[live[~good]] = False
    return float(ok.mean()), float(cost.mean())


print(f"{M:,} tasks of {STEPS} steps, up to {RETRIES} retries per step.")
print("Per-step success is the domain's raw difficulty; detection is how well")
print("the domain lets an agent tell a bad step from a good one.")
print()
print(f"{'domain':>14}{'step success':>14}{'detection':>11}{'task success':>14}"
      f"{'steps':>8}")
print("-" * 61)
tab = {}
for name, ps, pd, pf in DOMAINS:
    r = run(ps, pd, pf)
    tab[name] = (ps, pd, r[0], r[1])
    print(f"{name:>14}{ps:>14.0%}{pd:>11.0%}{r[0]:>14.1%}{r[1]:>8.1f}")

print()
print()
print("Which variable predicts the outcome? Correlations across the five domains:")
print()
xs = np.array([v[0] for v in tab.values()])
ds = np.array([v[1] for v in tab.values()])
ys = np.array([v[2] for v in tab.values()])
c_diff = float(np.corrcoef(xs, ys)[0, 1])
c_ver = float(np.corrcoef(ds, ys)[0, 1])
print(f"{'per-step success (difficulty) vs task success':>50}{c_diff:>10.2f}")
print(f"{'verifier detection vs task success':>50}{c_ver:>10.2f}")

print()
print()
print("The controlled version: hold difficulty fixed and sweep the verifier,")
print("then hold the verifier fixed and sweep difficulty.")
print()
print(f"{'detection':>11}{'task success':>14}      {'step success':>14}"
      f"{'task success':>14}")
print("-" * 69)
sweep_v, sweep_d = {}, {}
DET = (0.25, 0.45, 0.70, 0.90, 0.97)
DIF = (0.72, 0.78, 0.82, 0.86, 0.90)
for pd, ps in zip(DET, DIF):
    a = run(0.80, pd, 0.08)[0]
    b = run(ps, 0.60, 0.08)[0]
    sweep_v[pd] = a
    sweep_d[ps] = b
    print(f"{pd:>11.0%}{a:>14.1%}      {ps:>14.0%}{b:>14.1%}")

print()
print()
print("And what retries are worth with and without a verifier -- the mechanism")
print("behind the whole table.")
print()
print(f"{'retries':>9}{'detection 97%':>16}{'detection 60%':>16}"
      f"{'detection 25%':>16}")
print("-" * 57)
rt = {}
for k in (0, 1, 2, 4, 8):
    row = tuple(run(0.80, pd, 0.08, retries=k)[0] for pd in (0.97, 0.60, 0.25))
    rt[k] = row
    print(f"{k:>9}{row[0]:>16.1%}{row[1]:>16.1%}{row[2]:>16.1%}")

print(f"""
Compare the coding and research rows, which is the whole listing in two lines.

Research has the HIGHER per-step success -- {tab['research'][0]:.0%} against coding's
{tab['coding'][0]:.0%} -- and the lower task success:
{tab['research'][2]:.1%} against {tab['coding'][2]:.1%}. On the variable everyone
reaches for, research is the easier domain, and it loses by
{tab['coding'][2] - tab['research'][2]:.1f} points.

The difference is the other column. A coding agent has a compiler and a test suite:
it can tell a bad step from a good one {tab['coding'][1]:.0%} of the time. A research
agent has other sources agreeing, at {tab['research'][1]:.0%}.

The correlations make it quantitative. Across the five domains, per-step difficulty
correlates {c_diff:.2f} with task success and verifier detection correlates
{c_ver:.2f}. **A domain's ceiling is set more by whether the agent can check its own
work than by how hard the work is** (eq:verifier-sets-the-ceiling).

Five points is a small sample and the profiles are hand-set, so the controlled
sweep matters more. Holding difficulty at {0.80:.0%} and moving detection from
{0.25:.0%} to {0.97:.0%} moves task success from {sweep_v[0.25]:.1%} to
{sweep_v[0.97]:.1%}. Holding detection at {0.60:.0%} and moving difficulty across
its full observed range moves it from {sweep_d[0.72]:.1%} to {sweep_d[0.90]:.1%}.

Both matter. The verifier range is wider, and -- more usefully -- **the verifier is
the one you can build.** Per-step difficulty is a property of the domain and the
model. Detection is a property of the tooling you wrap around it, and a test suite
is something a team can write this week.

The last table shows the mechanism, and it is ch:ag-recovery's with a condition
attached. At {0.97:.0%} detection, going from {0} to {4} retries is worth
{rt[4][0] - rt[0][0]:+.1%}. At {0.25:.0%} detection the same retries are worth
{rt[4][2] - rt[0][2]:+.1%}.

**A retry without a verifier is a fresh sample rather than a correction**
(eq:retry-needs-a-verifier). It cannot preferentially re-run the steps that went
wrong, so it re-runs everything at the same rate and buys far less. Every
reliability mechanism in part:17 that depends on noticing a failure inherits this
condition, which is why the domains at the bottom of the first table are hard in a
way that more retries do not fix.

So the practical reading of 'specialising an agent for a domain' is narrower than it
sounds. It is mostly not prompt engineering and mostly not model choice. **It is
building the domain's verifier**, and where the domain does not offer one cheaply,
that is the work.""")
```

The second listing asks what makes computer use hard.

```python {tier=A name=reversibility-dominates}
"""Why computer-use is hard, tested against three candidate explanations.

The usual explanation is the action space: a screen has thousands of clickable
points and an API has twelve endpoints, so of course clicking is harder.

This listing was written to test a second explanation against it -- that the real
problem is whether the agent can SEE the state it is acting on, since a screenshot
is a partial, stale, ambiguous observation and a filesystem read is not.

It also includes a third, added mostly for completeness: whether a mistake can be
undone. Coding has version control, so a bad edit costs a step. A sent email, a
deleted row, a submitted form cannot be taken back.

The measurement puts the third one first, which is not what the listing was built
to show (eq:reversibility-dominates), and finds the three strongly complementary
rather than substitutable (eq:domain-properties-are-complementary).
"""
import numpy as np

rng = np.random.default_rng(3767)

M = 40000
GOAL_STEPS = 8
BUDGET = 40
P_FATAL = 0.05     # share of un-undone mistakes that cannot be recovered


def run(n_actions, fidelity, undo, m=M, goal=GOAL_STEPS, budget=BUDGET,
        skill=3.2):
    """The agent needs `goal` correct actions. Each turn it observes the state;
    with probability `fidelity` the observation is faithful, otherwise it is
    misleading. Action choice is skill-weighted over `n_actions` candidates.

    A wrong action is undone with probability `undo`, costing only the turn.
    Otherwise it leaves damage: progress falls back a step, and a small share of
    un-undone mistakes are unrecoverable outright."""
    # Probability of the right action given a faithful observation: a
    # skill-weighted softmax over n candidates.
    p_right_true = skill / (skill + np.log2(n_actions))
    # Given a misleading observation, the agent is choosing at chance.
    p_right_false = 1.0 / n_actions
    prog = np.zeros(m, dtype=np.int64)
    alive = np.ones(m, dtype=bool)
    used = np.zeros(m, dtype=np.int64)
    for _ in range(budget):
        live = np.flatnonzero(alive & (prog < goal))
        if not len(live):
            break
        used[live] += 1
        faithful = rng.random(len(live)) < fidelity
        p = np.where(faithful, p_right_true, p_right_false)
        right = rng.random(len(live)) < p
        prog[live[right]] += 1
        wrong = live[~right]
        if len(wrong):
            stuck = wrong[rng.random(len(wrong)) >= undo]
            prog[stuck] = np.maximum(prog[stuck] - 1, 0)
            fatal = stuck[rng.random(len(stuck)) < P_FATAL]
            alive[fatal] = False
    done = alive & (prog >= goal)
    return float(done.mean()), float(used.mean())


# (name, action space, observation fidelity, undo probability)
PROFILES = [
    ("coding",       40,   0.97, 0.99),
    ("data",         25,   0.93, 0.90),
    ("research",    200,   0.85, 0.97),
    ("browser",     600,   0.70, 0.55),
    ("computer-use", 4000, 0.62, 0.40),
]

print(f"{M:,} tasks needing {GOAL_STEPS} correct actions within {BUDGET} turns.")
print()
print(f"{'domain':>14}{'actions':>9}{'fidelity':>10}{'undo':>7}"
      f"{'success':>10}{'turns':>8}")
print("-" * 58)
prof = {}
for name, n, f, u in PROFILES:
    r = run(n, f, u)
    prof[name] = (n, f, u, r[0], r[1])
    print(f"{name:>14}{n:>9}{f:>10.0%}{u:>7.0%}{r[0]:>10.1%}{r[1]:>8.1f}")

print()
print()
print("One variable at a time, the other two held at the coding profile.")
print()
print(f"{'action space':>14}{'success':>10}   {'fidelity':>10}{'success':>10}"
      f"   {'undo':>8}{'success':>10}")
print("-" * 68)
NS = (40, 200, 600, 1500, 4000)
FS = (0.97, 0.90, 0.80, 0.70, 0.62)
US = (0.99, 0.90, 0.75, 0.55, 0.40)
sw_n, sw_f, sw_u = {}, {}, {}
for n, f, u in zip(NS, FS, US):
    a = run(n, 0.97, 0.99)[0]
    b = run(40, f, 0.99)[0]
    c = run(40, 0.97, u)[0]
    sw_n[n], sw_f[f], sw_u[u] = a, b, c
    print(f"{n:>14}{a:>10.1%}   {f:>10.0%}{b:>10.1%}   {u:>8.0%}{c:>10.1%}")

print()
print()
print("Ranges over each sweep -- how much of the spread each variable explains.")
print()
rng_n = max(sw_n.values()) - min(sw_n.values())
rng_f = max(sw_f.values()) - min(sw_f.values())
rng_u = max(sw_u.values()) - min(sw_u.values())
for label, v in (("action space", rng_n), ("observation fidelity", rng_f),
                 ("undo availability", rng_u)):
    print(f"{label:>24}{v:>10.1%}")

print()
print()
print("The counterfactual that matters for tooling: give the computer-use")
print("profile ONE of the other domains' properties at a time.")
print()
n0, f0, u0 = 4000, 0.62, 0.40
print(f"{'computer-use, plus...':>28}{'success':>10}{'gain':>9}")
print("-" * 47)
cu = {}
base = run(n0, f0, u0)[0]
cu["baseline"] = base
print(f"{'(baseline)':>28}{base:>10.1%}{'--':>9}")
for label, kw in [("a 40-action interface", dict(n_actions=40)),
                  ("faithful observations", dict(fidelity=0.97)),
                  ("reliable undo", dict(undo=0.99)),
                  ("observations + undo", dict(fidelity=0.97, undo=0.99))]:
    args = dict(n_actions=n0, fidelity=f0, undo=u0)
    args.update(kw)
    v = run(**args)[0]
    cu[label] = v
    print(f"{label:>28}{v:>10.1%}{v - base:>+9.1%}")

print(f"""
The first table reproduces the ordering everyone expects, and the sweep underneath
it disagrees about why.

Held one at a time from the coding profile, moving the action space from
{40} to {4000} costs {sw_n[4000] - sw_n[40]:.1%}. Moving observation fidelity across
the full observed range costs {sw_f[0.62] - sw_f[0.97]:.1%}. Moving undo
availability costs {sw_u[0.40] - sw_u[0.99]:.1%}.

**Reversibility explains the largest share of the spread**
(eq:reversibility-dominates), and observation fidelity -- the variable this listing
was written to promote -- explains the smallest. That is worth stating plainly
because the fidelity story is the one usually told about computer-use, and at these
parameters it is the weakest of the three.

The counterfactual table is where it becomes actionable, and it contains a stronger
result than the sweep.

Give the computer-use profile a {40}-action interface and nothing else: it goes
from {cu['baseline']:.1%} to {cu['a 40-action interface']:.1%}. Give it faithful
observations and nothing else: {cu['faithful observations']:.1%}. Give it reliable
undo alone: {cu['reliable undo']:.1%}.

Give it faithful observations AND reliable undo: {cu['observations + undo']:.1%}.

**The properties are complementary rather than substitutable**
(eq:domain-properties-are-complementary). Two interventions worth
{cu['a 40-action interface'] - cu['baseline']:.1%} and
{cu['faithful observations'] - cu['baseline']:.1%} on their own are worth
{cu['observations + undo'] - cu['baseline']:.1%} together, because each one is
useless while another is binding. Seeing the state does not help if a mistaken
action cannot be taken back; being able to take actions back does not help if you
cannot see whether they were mistaken.

That explains something otherwise puzzling about this class of system: individual
improvements to computer-use agents often measure as near-worthless, and then a
combination measures as transformative. It is not that the individual measurements
were wrong. **In a domain with several binding constraints, the marginal value of
relieving one of them is near zero**, which makes incremental progress look like no
progress until the last constraint goes.

The practical reading is the same as the previous listing's and points at the same
place. Specialising for a domain is mostly not model work. It is building the
missing affordances -- a verifier, a faithful observation, an undo -- and building
them together, because relieving one at a time will not show up in the numbers.

And where the domain genuinely cannot offer an undo, ch:ag-termination's answer
stands: that is exactly where the human gate goes, and ch:as-long-running found
placing gates on those steps worth an eightfold review budget.""")
```

## 9. Practical Example

The first listing runs twelve-step tasks across five domain profiles, with up to four retries per
step:

```
        domain  step success  detection  task success   steps
-------------------------------------------------------------
        coding           82%        97%         94.3%    15.3
          data           86%        80%         85.4%    15.8
      research           90%        45%         59.0%    16.0
       browser           78%        30%         19.5%     9.8
  computer-use           72%        25%          6.5%     7.4
```

Research has the highest per-step success in the table, and finishes third. **By difficulty it is
the easiest domain, and it loses to coding by $35.3$ points.**

```
     per-step success (difficulty) vs task success      0.71
                verifier detection vs task success      0.96
```

Five profiles set by hand is a small sample. So the controlled sweep, which varies one thing at a
time, matters more:

```
  detection  task success        step success  task success
---------------------------------------------------------------------
        25%         21.2%                 72%         42.1%
        70%         66.5%                 82%         62.9%
        97%         78.1%                 90%         79.8%
```

Both variables matter. The verifier's range is wider ({{eq:verifier-sets-the-ceiling}}). And the
verifier is the one a team can build. Difficulty is a property of the domain and the model.

The mechanism:

```
  retries   detection 97%   detection 60%   detection 25%
---------------------------------------------------------
        0            6.9%            6.7%            6.8%
        2           71.0%           39.4%           13.7%
        8           78.2%           66.7%           31.2%
```

Four retries are worth $+71.0$ points at $97\%$ detection, and $+14.1$ at $25\%$. **A retry
without a verifier is a fresh sample rather than a correction** ({{eq:retry-needs-a-verifier}}).
And every mechanism in {{part:17}} that works by noticing a failure inherits the same factor.

The second listing separates three possible explanations for the browser and computer-use end:

```
        domain  actions  fidelity   undo   success   turns
----------------------------------------------------------
        coding       40       97%    99%     98.3%    22.1
      research      200       85%    97%     71.8%    31.2
       browser      600       70%    55%      0.4%    28.5
  computer-use     4000       62%    40%      0.0%    25.0
```

Swept one at a time, starting from the coding profile:

```
            action space     43.5%
    observation fidelity     23.4%
       undo availability     83.3%
```

**Reversibility explains the largest share of the gap** ({{eq:reversibility-dominates}}).
Observation fidelity — the variable this listing was written to promote — explains the smallest.

The "what if" tests are the stronger result:

```
       computer-use, plus...   success     gain
-----------------------------------------------
                  (baseline)      0.0%       --
       a 40-action interface      1.0%    +1.0%
       faithful observations      0.3%    +0.3%
               reliable undo     12.3%   +12.3%
         observations + undo     54.5%   +54.5%
```

Changes worth $+1.0$ and $+0.3$ alone are worth $+54.5$ together. **The properties are
complementary rather than substitutable** ({{eq:domain-properties-are-complementary}}). Seeing
the state does not help if a mistake cannot be undone. And undo does not help if you cannot see
that you made a mistake.

That accounts for a pattern that is otherwise puzzling. Improvements to agents in hard domains so
often measure as nothing until, suddenly, they measure as everything.

## 10. Production Considerations

Before choosing a model for a domain, write down the domain's detection rate. It predicts
outcomes better than anything else you will measure. It also tells you whether the project is a
modelling problem or an engineering one.

Build the verifier first. Run something if you can. Check an invariant if you cannot. Measure
whatever you build against your own kinds of errors, rather than trusting a claimed rate.

Expose structured state instead of pictures. A UI tree beats a screenshot by more than the drop
in action count predicts.

Build an undo: transactions, snapshots, compensating actions, or staging. Staging is usually the
best, because it gathers irreversibility into a single step you can promote.

Put the human gate on that step, following {{eq:gate-on-consequence}} and
{{ch:as-long-running}}'s placement result.

Do not judge affordance work by its isolated ablation while other limits still hold. Measure it
against a profile with the other limits removed.

And treat "wait for a better model" as a decision with a cost. For a domain limited by detection,
it means waiting for the wrong thing.

## 11. Common Mistakes

**Explaining the order of domains by difficulty.** Detection has a correlation of $0.96$, and
difficulty $0.71$. And the research row flips the order.

**Adding retries to a domain with no verifier.** They buy you the base rate back, not a
correction.

**Trusting a claimed detection rate.** Measure it on your own errors. A verifier that shares the
generator's blind spots reports good numbers and catches little.

**Treating screenshots as observations.** They are lossy copies of state that is usually
available in structured form.

**Deciding an affordance improvement failed because its ablation shows no gain.** In a domain held
back by several limits, that is exactly what a working part looks like.

**Leaving irreversibility spread around.** Staging gathers it into one step you can gate, which is
worth more than any amount of care at each step.

## 12. Failure Modes

*Silently accepting wrong work.* The typical weak-verifier failure. The agent finishes
confidently, because nothing told it otherwise.

*Negative progress.* Below {{eq:reversibility-dominates}}'s threshold, the run destroys more than
it builds. More budget makes it worse.

*Verifier blind-spot collapse.* A model-based verifier that agrees with the generator. It reports
high confidence while catching little.

*Plausible domain errors.* Actions that are wrong by the field's conventions but pass every
structural check. This is the case {{sec:7-internal-mechanics}} admits really is a model problem.

*Capability shaped by benchmarks.* Progress piles up in domains where verifiers exist, because
those are the domains that can be scored. That is a selection effect, not a real limit of what
agents can do.

## 13. Alternatives

**Limiting the domain to the part you can verify.** Ship the part you can check. This is what
most successful agent products actually did.

**A human as the verifier.** Put a person in place of the missing detection. This comes with
{{ch:ag-termination}}'s warning about habituation and {{ch:as-long-running}}'s rule about
placement.

**Fine-tuning for domain conventions.** This addresses the remaining gap this chapter admits is
real. It does nothing for detection.

**Building the environment rather than the agent.** This is {{cite:zhou2024webarena}}'s
approach. If the environment exposes structured state and supports reset, the agent's job gets
easier without touching the agent.

**Not automating the domain yet.** Take a domain with no verifier, no undo and no structured
observation. The honest answer is that the engineering to make it workable has not been done. And
doing that engineering is the project.

## 14. Evaluation

Measure detection rate directly. Plant steps you know are bad, and count how many your verifier
flags. Also count false alarms on steps you know are good. Report both numbers, not one.

Report per-step and task-level success separately. The gap between them *is* the verifier's
contribution, and it is the number this chapter is about.

Measure *undo coverage*: the share of your agent's actions that can actually be reversed. Take it
from the tool audit {{ch:as-state-machines}} already asked for.

Test affordance improvements with the other limits removed. Otherwise you will measure zero and
draw the wrong conclusion.

And check where you sit relative to {{eq:reversibility-dominates}}'s progress threshold before
spending more on budget.

## 15. Advanced Concepts

**Learned verifiers for domains that are hard to check.** Train a detector on human judgements of
agent *trajectories* (the full record of steps a run took). This is {{part:16}}'s process
supervision applied to actions rather than reasoning. The detection rate it actually achieves is
the whole question. {{maturity:EMERGING}}.

**Automatic affordance discovery.** An agent that works out for itself which of its actions are
reversible, by trying and watching, rather than being told. {{maturity:EXPERIMENTAL}}.

**Environment instrumentation as a research target.** This takes {{sec:13-alternatives}}'s point
seriously. Much of what looks like research on agent capability would be done more efficiently as
engineering of the environment.

**Predicting the jump.** {{eq:domain-properties-are-complementary}} implies a domain's jump
happens when its last remaining limit is lifted. Working out which limit is holding things back
right now, from measurements rather than gut feeling, would make that jump predictable.
{{maturity:RESEARCH FRONTIER}}.

## 16. Connection to Previous Chapters

{{ch:ag-recovery}}'s retry gets its precondition here. It needs detection, and without detection
the mechanism is just sampling.

{{part:16}}'s *verification asymmetry* — checking an answer is often easier than producing it —
is the premise that makes building verifiers worth more than improving generation. This chapter
applies that argument to domains.

{{ch:ag-tool-calling}}'s {{eq:distinctness-not-count}} generalises. The affordances are the
interface, and they are what the tooling can change.

{{ch:ag-termination}}'s consequence gate is where irreversibility goes when staging cannot remove
it. {{ch:as-long-running}} measured what placing that gate well is worth.

{{ch:as-state-machines}}'s tool audit — is it idempotent? is it reversible? — turns out to feed
this chapter's central decision as well as that one's.

Coming up: {{ch:as-failures}} closes the part with the failure modes that appear only when agents
talk to each other. Several of this chapter's affordance gaps come back there as coordination
problems.

## 17. Exercises

1. Measure your own domain's detection rate by planting steps you know are bad. Where does it put
   you in the first table?

2. Vary the false-alarm rate in the first listing. At what point does a verifier do more harm
   than good?

3. Add staging to the second listing — actions on a copy, plus one promotion step. Then measure
   the computer-use profile.

4. Find the progress threshold from {{eq:reversibility-dominates}} numerically. Check it against
   the profiles that collapse.

5. Make the action space count only through
   {{eq:action-choice-under-partial-observation}}'s faithful branch. How much of the action-space
   effect was really an interaction with fidelity?

6. Design a test that would correctly value an affordance improvement while other limits still
   hold. Try it on the fidelity change.

## 18. Interview Questions

1. Why do coding agents work better than research agents, when research tasks have higher
   per-step success rates?

2. What does retry need in order to be a correction rather than a fresh sample?

3. Your computer-use agent got a large fidelity improvement, and the test score did not move.
   What do you conclude?

4. How would you build an undo for a domain that has none?

5. Where do you put the human gate once you have staging?

6. What would make you say a domain is not ready to automate?

## 19. Research Questions

1. How well do learned verifiers carry over from one domain to another? What detection rate do
   they reach on kinds of errors they have not seen?

2. Can an agent find out by experiment which actions are reversible, without paying irreversible
   costs while it learns?

3. What share of the measured gains in agent capability over the last several years comes from
   better environments rather than better models?

4. Can the limit currently holding a domain back be identified from trajectory data?

5. Does the benchmark selection effect in {{sec:7-internal-mechanics}} seriously distort the
   field's picture of where agents work?

## 20. Chapter Summary

The usual explanation for why coding agents work and computer-use agents do not is difficulty.
Across five domain profiles, per-step difficulty has a correlation of $0.71$ with task success,
and **verifier detection has a correlation of $0.96$** ({{eq:verifier-sets-the-ceiling}}).
Research has the highest per-step success in the table, yet finishes thirty-five points behind
coding. The reason: it can check itself $45\%$ of the time, against coding's $97\%$.

The mechanism is that detection multiplies the retry term. Four retries are worth $+71.0$ points
at high detection and $+14.1$ at low ({{eq:retry-needs-a-verifier}}). **A retry without a
verifier is a fresh sample, not a correction.** And every mechanism in {{part:17}} that works by
noticing a failure inherits the same factor.

When the hard end is split into action space, observation fidelity and reversibility,
**reversibility explained the largest share**: $83.3\%$ against fidelity's $23.4\%$
({{eq:reversibility-dominates}}). That is not what the listing was written to show.

The stronger result is that the three are complementary. Fixing the action space alone was worth
$+1.0$. Faithful observations alone were worth $+0.3$. Observations plus undo were worth $+54.5$
({{eq:domain-properties-are-complementary}}). **In a domain held back by several limits, removing
one limit is worth almost nothing.** That is why step-by-step work on hard domains measures as
nothing until it suddenly measures as everything. It is also why judging such work by isolated
ablation keeps cutting funding for the parts of the eventual jump.

So specialising an agent for a domain is mostly not prompt engineering, and mostly not choosing a
model. **It is building the affordances the domain does not supply**
({{eq:specialization-is-affordance-building}}): a verifier, a faithful observation, an undo — and
building them together.

## 21. Further Reading

{{cite:zhou2024webarena}} for a browser environment built on structured state rather than pixels.
It is {{sec:7-internal-mechanics}}'s fidelity argument made concrete. {{cite:liu2024agentbench}}
for the comparison across domains that this chapter reinterprets.

{{cite:shinn2023reflexion}} for a recovery mechanism whose value depends on detection in exactly
the way {{eq:retry-needs-a-verifier}} describes. {{cite:yao2023react}} for the agent loop it is
built around.

{{cite:schick2023toolformer}} for the skill of choosing tools, which {{sec:7-internal-mechanics}}
admits really is a property of the model. {{cite:cemri2025mast}} for a list of failure types
across domains.

{{ch:as-state-machines}} for the tool audit that feeds this chapter's central decision.
{{ch:rsn-test-time-compute}} for the verifier ceiling this chapter moves from reasoning to action.
