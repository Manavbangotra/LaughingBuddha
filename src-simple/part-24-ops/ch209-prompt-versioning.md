---
id: ops-prompt-versioning
number: 209
part: XXIV
tier: full
status: draft
requires: [reproducibility-is-a-product-over-artefacts, semantic-failure-has-no-instrument,
           rework-cost-is-set-by-detection-lateness, biased-sampling-distorts-composition]
provides: [prompt-is-ungated-code, format-check-is-the-cheapest-gate,
           evaluation-sets-decay-silently, refresh-beats-growth]
citations: [sculley2015, breck2017, gama2014, paleyes2020deployment]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Compute a *defect escape rate* from the gates a change passes through. (A *gate* is any
  check that can stop a bad change, such as a test or a review. The escape rate is the share
  of bad changes that get past every gate and reach users.) You will also explain why prompts
  escape at 100%.
- Rank possible prompt gates by how many defects each prevents per unit of effort, and find
  the cheapest one.
- Show that an evaluation set's *coverage* (how much of real traffic it still represents)
  shrinks exponentially as traffic drifts. Meanwhile the pass rate it reports does not move.
- Compute the refresh schedule ("cadence") that keeps the total cost lowest.
- Explain why making an evaluation set bigger is no substitute for refreshing it.

## 2. Why This Matters

{{ch:ops-versioning}} argued for putting the prompt under *version control* (a system, such
as Git, that records every change to a file). Its reason was reproducibility: being able to
recreate exactly what ran. This chapter makes the same argument again, this time from
quality. The second argument is blunter.

Application code passes five gates: the compiler, the type checker, unit tests, review and
integration tests. A defective change still escapes **8.3%** of the time. A system prompt
passes **zero** gates and escapes **100%** of the time ({{eq:prompt-is-ungated-code}}).
Prompts and *few-shot examples* (sample question-and-answer pairs placed in the prompt to
show the model what you want) make up **63%** of changes. They cause **88%** of the
defects that escape. And the listing assumes they are *equally likely to contain a mistake*
as code. So the whole gap comes from gating. In plain words: prompts are not written worse.
Nothing checks them.

The fix is cheap. A format check on the assembled prompt removes **38%** of defective changes
for half a unit of effort. That is the best ratio available
({{eq:format-check-is-the-cheapest-gate}}). Yet it exists in almost no system.

The second half of the chapter is about the gate that teams do build: the evaluation set. An
*evaluation set* is a fixed collection of test cases, with known good answers, that you run
every change against. It is a sample of the traffic as it looked on the day you made it. But
traffic drifts. So coverage falls from **100%** to **16%** over a year, while **the reported
pass rate does not move** ({{eq:evaluation-sets-decay-silently}}). And the instinctive fix,
adding more cases, does not work. Quadrupling the set leaves coverage at 16%. A bigger sample
of an old distribution is still old ({{eq:refresh-beats-growth}}).

## 3. Prerequisites

You need {{eq:reproducibility-is-a-product-over-artefacts}} from {{ch:ops-versioning}}. The
prompt appeared there as the artefact with the second-highest payback. (An *artefact* is any
piece the system is built from: code, data, model, prompt.) This chapter gives a separate,
quality-based case for the same work.

{{eq:semantic-failure-has-no-instrument}} from {{ch:sd-architecture}} explains why a decayed
evaluation gate goes unnoticed. It keeps reporting its own pass rate. But the pass rate is
not the thing that changed.

{{eq:rework-cost-is-set-by-detection-lateness}} from {{ch:ops-lifecycle}} puts a price on an
escaped prompt defect. It is found late, and the trip back to fix it is long.

{{cite:gama2014}}'s idea of *concept drift* is the mechanism behind evaluation-set decay.
Here it is applied to the evaluation set rather than to the model.

## 4. Intuitive Explanation

Think about the path a change takes to production. Count the things that could stop it.

Take a line of application code. A compiler rejects it if it does not parse. A type checker
rejects it if the shapes of the data do not fit. A unit test fails if the behaviour changed.
A reviewer might notice a problem. An integration test runs it in context. That is five
independent chances to catch a mistake before a user sees it.

Now take a change to the system prompt. None of those apply. Not a weaker version of them:
none. There is no compiler for English. There is no type checker for "be concise and cite
your sources." Most teams have no test that checks anything about the prompt. There is no
review, because the edit never went through a code repository. And there is no integration
test, because the prompt is not an input to any test that exists.

So the escape rate for a defective prompt change is one hundred percent. Every mistake
reaches production, because nothing in the path can stop one. It is like a building where
every door has a guard, except one side entrance with no lock.

Now put that next to how often prompts change. In {{sec:9-practical-example}}'s numbers they
change twice as often as code. They are the easiest thing to adjust, so they absorb most of
the trial and error. They make up sixty-three percent of changes and eighty-eight percent of
escaped defects.

Notice what that argument does *not* assume. It does not assume prompts are harder to get
right than code. It does not assume the people writing them are less careful. Assume the same
care and the same defect rate at the moment of writing. The gap is still there, because the
gap is entirely about what happens afterwards.

That means it is fixable, and cheaply. You cannot compile a prompt. But you can check things
about the assembled one. Does it contain the sections it should? Are they in the right
order? Is it under the length limit? Was the retrieved context actually inserted? That is a
*format check*. It takes half a day of work, and it catches over a third of defective
changes.

The second half of the chapter is about the gate teams do build in the end: an evaluation
set. It can fail in a way that makes no noise at all.

An evaluation set is a snapshot. You collect a few hundred typical cases, label them with
the right answers, and only let a change through if it scores well. On the day you build it,
those cases are representative by construction.

Then traffic moves. A new feature brings new ways of asking. A new group of customers asks
different questions. The documents change. Every week, a few percent of what your system
handles is something your evaluation set has no case for.

After a year, the set represents about a sixth of your traffic. The gate is now testing one
corner of what the system does. Everything else passes through untested.

Here is what makes it dangerous, not just imperfect: **the gate does not report this.** It
runs its cases. They pass at the same rate they always did. The dashboard shows a healthy
test suite. The cases have not become wrong. They have become unrepresentative, and a pass
rate cannot tell the difference. It is like a school exam that still asks last decade's
questions. Students keep passing, but the exam no longer tells you if they can do today's
work.

The natural response is to add more cases. It does not help. Doubling the set doubles your
sample of the traffic *as it was*. It does not add a single case from the traffic that
arrived since. Size fixes *noise* (random error), and age causes *bias* (error in one
direction). You cannot fix a bias by sampling harder from the wrong place.

## 5. Formal Explanation

**Gate stacks.** Let a change have a prior defect probability $\pi$. This is the chance it
contains a mistake before any checking. It passes through gates $g \in G$, where gate $g$
lets a defective change through with probability $\kappa_g$. Assume the gates fail
independently of each other. Then the escape rate is

$$ E(G) \;=\; \prod_{g \in G}\kappa_g, \qquad \text{defects per week} \;=\; \nu\,\pi\,E(G) $$ (eq:prompt-is-ungated-code)

for change rate $\nu$ (how many changes a week). In plain words: a bad change escapes only if
every gate misses it, so you multiply the miss chances. For $G = \emptyset$ (no gates at
all), the product is empty and $E = 1$. **A change with no gates escapes with certainty.**
This is a tautology, something true by definition. It is still worth writing down, because it
is the whole situation for prompts.

The share of escaped defects that comes from artefact $a$ is
$\nu_a\pi E_a / \sum_b \nu_b\pi E_b$. When every artefact has the same $\pi$, this reduces to
$\nu_a E_a / \sum_b \nu_b E_b$. So it is **change rate times escape rate**, not change rate
alone. That is why prompts cause far more than their share of problems without being written
any worse.

Now rank possible gates by defects prevented per unit of effort $e_g$. That gives

$$ \text{rank}(g) \;=\; \frac{\nu\pi(1 - \kappa_g)}{e_g} $$ (eq:format-check-is-the-cheapest-gate)

This favours cheap gates that catch a moderate share over expensive gates that catch a large
share. That is the opposite of how gates are usually proposed.

**Evaluation decay.** Let traffic drift at rate $\delta$ per week. That means each week a
share $\delta$ of the traffic is something no earlier sample represents. A set of age $w$
weeks covers

$$ C(w) \;=\; (1-\delta)^w $$

In plain words: each week, the set keeps covering only a fraction of what it covered the week
before. Suppose the gate catches a defect in covered traffic with probability $\gamma$. Then
its true catch rate is $\gamma C(w)$. Meanwhile, the *reported* pass rate is computed over
the set's own cases, which have not changed. So

$$ \frac{\partial\,\text{reported}}{\partial w} = 0 \quad\text{while}\quad \frac{\partial\,\gamma C(w)}{\partial w} = -\gamma\delta(1-\delta)^w < 0 $$ (eq:evaluation-sets-decay-silently)

**The measurement stays constant while the thing it is supposed to measure decays.**

Refreshing every $T$ weeks gives an average coverage of
$\bar{C}(T) = \frac{1}{T}\sum_{w<T}(1-\delta)^w$. The total yearly cost is the labelling cost
plus the cost of escaped defects:

$$ K(T) \;=\; \frac{52}{T}\,S\rho_\ell \;+\; 52\,\nu_d\bigl(1 - \gamma\bar{C}(T)\bigr)\lambda_d $$

Here the set size is $S$, the cost to label one case is $\rho_\ell$, the defect rate is
$\nu_d$ and the cost of one defect is $\lambda_d$. The cost is *convex* in $T$: it curves
upward on both sides. So it has a minimum somewhere in the middle. Refresh too often and you
pay for labelling. Refresh too rarely and you pay for escapes.

## 6. Mathematical Foundation

The comparison between growing and refreshing follows from one observation. $S$ and $w$
enter the model in different places.

Set size $S$ affects only the *variance* of the estimate, meaning how noisy it is. The catch
probability $\gamma$ on covered traffic gets better with more cases. But the gains shrink as
you add more, and it can never go above one. Set age $w$ affects the *coverage* $C(w)$, which
multiplies $\gamma$.

So the true catch rate is $\gamma(S)\,C(w)$, and

$$ \frac{\partial}{\partial S}\bigl[\gamma(S)C(w)\bigr] = C(w)\gamma'(S), \qquad \frac{\partial}{\partial w}\bigl[\gamma(S)C(w)\bigr] = -\gamma(S)\delta C(w) $$ (eq:refresh-beats-growth)

The gain from adding cases is **multiplied by $C(w)$**. So as the set ages, each new case
buys less. The extra cases are drawn from the same out-of-date distribution. **Growth cannot
make up for age; age shrinks the value of growth.**

{{sec:9-practical-example}} measures this directly. Quadrupling a set from 900 to 3,600 cases
leaves coverage at 16% and the catch rate at 12%. Refreshing 900 cases every quarter reaches
81% coverage and a 60% catch rate, for less total labelling.

The *rolling-refresh* design follows from the same expression. Instead of replacing the
whole set at once, you replace a slice of it regularly. Replacing a fraction $f$ of the set
each month gives a mean case age of $\approx 4/(2f)$ weeks. So coverage is $C(4/(2f))$, while
labelling is $Sf$ per month. Since $C$ is exponential in age, and cost grows in a
straight line with $f$, **refreshing faster gives sharply diminishing returns.**
{{sec:9-practical-example}} finds that replacing 25% each month gets most of the coverage of
a full monthly rebuild, for a quarter of the labelling.

One effect the model leaves out makes refreshing even more valuable than shown. A refreshed
set is drawn from current traffic. Current traffic includes the failure modes that recent
changes introduced. So the refreshed set tests the code most likely to be wrong. A stale set
tests code that has been stable for a year, which is the code least likely to break.

## 7. Internal Mechanics

**Why there is no compiler for a prompt.** A compiler checks a program against a grammar and
a type system. Both are *total*: every program is either well-formed or not. Natural language
has no such structure. And the property a prompt must have, "produces good behaviour from
this model", cannot be decided from the text alone. So the lack of a compiler is real. **What
is not justified is the jump from "no compiler" to "no gates at all".** Yet that is the jump
most systems have made.

**What a format check actually checks.** It checks that the assembled prompt contains each
required section. It checks that the sections appear in the intended order. It checks that
the retrieved context was actually inserted, not left as a placeholder. It checks that the
total fits within the *context budget* (the maximum length the model accepts). It checks that
no section is empty. Every one of those is a bug that has shipped in real systems. And every
one can be caught by a simple string check.

**Why golden-output tests work here, when {{ch:sd-architecture}} said they survive at 9%.**
A *golden-output test* compares the output against a saved, known-good copy. That earlier
result was about testing *generated text*, which is *nondeterministic*: the same input can
give a different output each time. Testing the *assembled prompt* is *deterministic*: same
inputs, same string. So golden tests work at full strength. **The prompt is the deterministic
half of a nondeterministic system.** You can test it with exactly the methods that the
nondeterministic half defeats.

**Why prompts are edited outside the repository.** Prompts can usually be edited through a
console or an admin screen. Being able to adjust behaviour without a *deploy* (a release of
new code) is a real operational benefit. That benefit is real, and it is exactly what removes
the gates. The answer is not to take the console away. The answer is to send console edits
through the same checks. A console that runs the format check and records the change keeps
the benefit and closes the gap.

**Coverage decay is not the same as concept drift.** {{cite:gama2014}}'s concept drift means
the relationship between inputs and correct outputs changes. Evaluation-set decay means the
*input distribution* moves away from the sample, while the relationship stays the same. They
need different fixes. Concept drift needs retraining. Coverage decay needs fresh samples. A
team that mistakes one for the other spends a quarter of a year on the wrong fix.

**Why prompt changes are so frequent in the first place.** The change-rate figures are not a
side detail. They come from the same property that removed the gates. A prompt is the
cheapest place to change behaviour. So it absorbs trial and error that would otherwise have
gone into code, retrieval or tools. That is a real benefit. It is why teams can respond to a
complaint the same afternoon. But it means the artefact with no gates is also the artefact
that changes most. The two facts multiply each other, not just sit side by side. **Gating the
prompt does not only lower the escape rate; it also slows the change rate.** That is a cost
worth naming openly. The right response is a gate fast enough that you do not lose the
afternoon.

**Measuring the drift rate.** Everything in the second half depends on $\delta$, and you can
estimate it. *Embed* a week of current traffic and the evaluation set. (Embedding turns each
piece of text into a list of numbers, so that similar texts end up close together.) Then
measure the share of current traffic with no close neighbour in the set. That is an
afternoon's work. It turns the refresh schedule from arithmetic on a guess into a real
decision.

**{{cite:sculley2015}}'s configuration debt, exactly.** *Configuration debt* is the hidden
cost of settings that shape behaviour but get less care than code. A prompt is configuration
that decides behaviour, changes often, and is not held to the discipline applied to code.
{{cite:breck2017}}'s readiness checklist has a whole section on testing configuration. Almost
no team applies it to the prompt.

## 8. Implementation

The first listing measures escape rates for each set of gates.

```python {tier=A name=ee1}
"""A prompt is code, and it is the only code with no tests, no review, and no types.

Every other artefact that determines behaviour passes through gates: a compiler, a type
checker, a test suite, a reviewer. A prompt passes through none of them. It is a string,
it is edited by people who are not committing, and the first thing that evaluates it is
production.

So the defect escape rate for a prompt change is the escape rate for an ungated change,
and this listing measures what that is against the gated alternatives
(eq:prompt-is-ungated-code).

The finding is that the gap is not explained by prompts being harder to test. It is
explained by nobody testing them.
"""
# (artefact, changes per week, gates it passes, P(a defective change escapes each gate)
CHANGES = [
    ("application code",   3.0,
     [("compiler", 0.55), ("type check", 0.70), ("unit tests", 0.55),
      ("code review", 0.60), ("integration tests", 0.65)]),
    ("configuration",      2.0,
     [("schema validation", 0.70), ("code review", 0.60)]),
    ("tool schema",        0.7,
     [("schema validation", 0.65), ("code review", 0.60)]),
    ("system prompt",      6.0, []),
    ("few-shot examples",  4.0, []),
]
P_DEFECTIVE = 0.22        # share of changes that contain a defect, before gates


def escape(gates):
    p = 1.0
    for name, keep in gates:
        p *= keep
    return p


print("How each artefact is gated before it reaches production.")
print()
print(f"{'artefact':>22}{'changes/week':>15}{'gates':>8}"
      f"{'escape rate':>14}{'defects/week':>15}")
print("-" * 76)
tab = {}
for name, rate, gates in CHANGES:
    e = escape(gates)
    d = rate * P_DEFECTIVE * e
    tab[name] = (rate, len(gates), e, d)
    print(f"{name:>22}{rate:>15.1f}{len(gates):>8}{e:>14.1%}{d:>15.2f}")
print("-" * 76)
total = sum(tab[n][3] for n, r, g in CHANGES)
print(f"{'TOTAL':>22}{sum(r for n, r, g in CHANGES):>15.1f}{'':>8}"
      f"{'':>14}{total:>15.2f}")

print()
print()
print("Share of escaped defects by artefact -- which is not the share of changes.")
print()
print(f"{'artefact':>22}{'share of changes':>19}{'share of escapes':>19}"
      f"{'ratio':>9}")
print("-" * 70)
tot_changes = sum(r for n, r, g in CHANGES)
share = {}
for name, rate, gates in CHANGES:
    sc = rate / tot_changes
    se = tab[name][3] / total
    share[name] = (sc, se, se / sc)
    print(f"{name:>22}{sc:>19.0%}{se:>19.0%}{se / sc:>9.1f}x")

print()
print()
print("What each gate would remove, applied to prompts.")
print()
GATES = [
    ("schema / format check",   0.62, 0.5),
    ("golden-output test",      0.71, 3.0),
    ("peer review",             0.45, 1.0),
    ("evaluation-set gate",     0.38, 6.0),
    ("shadow comparison",       0.30, 9.0),
]
print(f"{'gate for prompts':>26}{'keeps':>9}{'escape after':>15}"
      f"{'defects/week':>15}{'effort':>9}")
print("-" * 76)
cur = 1.0
eff = 0.0
prompt_rate = tab["system prompt"][0] + tab["few-shot examples"][0]
base_prompt = prompt_rate * P_DEFECTIVE
path = []
for label, keep, e in GATES:
    cur *= keep
    eff += e
    path.append((label, cur, prompt_rate * P_DEFECTIVE * cur, eff))
    print(f"{label:>26}{keep:>9.0%}{cur:>15.1%}"
          f"{prompt_rate * P_DEFECTIVE * cur:>15.2f}{eff:>9.1f}")

print()
print(f"prompt defects per week, ungated: {base_prompt:.2f}")
print(f"after all five gates:             {path[-1][2]:.2f}")

print()
print()
print("Cost per defect prevented, which is how a gate should be chosen.")
print()
order = sorted(GATES, key=lambda g: -((1 - g[1]) / g[2]))
print(f"{'rank':>6}{'gate':>26}{'removes':>10}{'effort':>9}"
      f"{'defects/wk prevented':>23}{'per effort':>13}")
print("-" * 88)
for i, (label, keep, e) in enumerate(order, 1):
    prevented = base_prompt * (1 - keep)
    print(f"{i:>6}{label:>26}{1 - keep:>10.0%}{e:>9.1f}"
          f"{prevented:>23.2f}{prevented / e:>13.3f}")

print()
print()
print("And the comparison that makes the case: apply the SAME gate coverage that")
print("application code already has.")
print()
code_escape = tab["application code"][2]
print(f"{'artefact':>22}{'escape rate':>14}{'defects/week':>15}"
      f"{'vs code':>11}")
print("-" * 64)
for name, rate, gates in CHANGES:
    print(f"{name:>22}{tab[name][2]:>14.1%}{tab[name][3]:>15.2f}"
          f"{tab[name][2] / code_escape:>10.1f}x")
print(f"{'prompt at code gating':>22}{code_escape:>14.1%}"
      f"{prompt_rate * P_DEFECTIVE * code_escape:>15.2f}{1.0:>10.1f}x")

print(f"""
The gating table is the whole argument and it needs almost no commentary. Application
code passes {tab['application code'][1]} gates and escapes at
{tab['application code'][2]:.1%}. A system prompt passes **zero** and escapes at
{tab['system prompt'][2]:.0%} (eq:prompt-is-ungated-code).

Every defective prompt change reaches production. Not most of them --
**all of them**, because there is nothing in the path that could stop one.

The share table converts that into where the defects come from. Prompts and few-shot
examples are {share['system prompt'][0] + share['few-shot examples'][0]:.0%} of changes
and {share['system prompt'][1] + share['few-shot examples'][1]:.0%} of escaped defects.
Application code is {share['application code'][0]:.0%} of changes and
{share['application code'][1]:.0%} of escapes.

**Prompts produce {share['system prompt'][1] / share['system prompt'][0]:.1f} times their
share of defects and code produces {share['application code'][1] / share['application code'][0]:.2f}
times its share** -- and the difference is entirely gating, since the defect rate before
gates was assumed identical.

That last point is worth being explicit about. This listing assumes prompts and code are
equally likely to contain a mistake when written. **The escape gap is not because prompts
are harder to get right. It is because nothing checks them.**

The gate table shows the ungated state is a choice rather than a necessity. A format
check removes {1 - 0.62:.0%} of defective prompt changes for {0.5:.1f} units of effort.
A golden-output test -- which ch:sd-architecture said survives at only 9% for model
outputs -- still removes {1 - 0.71:.0%} when applied to *prompt structure* rather than to
generated text, because it is checking that the assembled prompt looks right rather than
that the answer is right.

All five gates take prompt defects from {base_prompt:.2f} to {path[-1][2]:.2f} a week.

The ranking is where a plan comes from. `{order[0][0]}` removes {1 - order[0][1]:.0%} for
{order[0][2]:.1f} effort -- {base_prompt * (1 - order[0][1]) / order[0][2]:.3f} defects
prevented per unit. `{order[-1][0]}` removes {1 - order[-1][1]:.0%} for
{order[-1][2]:.1f}, which is {base_prompt * (1 - order[-1][1]) / order[-1][2]:.3f}.

**The cheapest gate is a format check and it does not exist in most systems.** Not
because it is hard -- it is asserting that the assembled prompt contains the sections it
should, in the order it should, within the length it should -- but because a prompt does
not feel like something you assert about.

The final table is the comparison to put in a design document. Applying application
code's existing gate coverage to prompts would take them from
{tab['system prompt'][3] + tab['few-shot examples'][3]:.2f} escaped defects a week to
{prompt_rate * P_DEFECTIVE * code_escape:.2f} --
{(tab['system prompt'][3] + tab['few-shot examples'][3]) / (prompt_rate * P_DEFECTIVE * code_escape):.0f}
times fewer.

**Nothing about that requires new technology.** It requires deciding that the string is
code, which is a policy decision that ch:ops-versioning already argued for on
reproducibility grounds and this listing argues for again on quality grounds. Two
independent arguments, one afternoon of work, and it is still the most commonly skipped
item in this part.""")
```

## 9. Practical Example

Here is how each artefact is gated:

```
              artefact   changes/week   gates   escape rate   defects/week
----------------------------------------------------------------------------
      application code            3.0       5          8.3%           0.05
         configuration            2.0       2         42.0%           0.18
           tool schema            0.7       2         39.0%           0.06
         system prompt            6.0       0        100.0%           1.32
     few-shot examples            4.0       0        100.0%           0.88
----------------------------------------------------------------------------
                 TOTAL           15.7                                 2.50
```

**Zero gates, 100% escape** ({{eq:prompt-is-ungated-code}}). Every defective prompt change
reaches production, because nothing in the path could stop one.

```
              artefact   share of changes   share of escapes    ratio
----------------------------------------------------------------------
      application code                19%                 2%      0.1x
         configuration                13%                 7%      0.6x
           tool schema                 4%                 2%      0.5x
         system prompt                38%                53%      1.4x
     few-shot examples                25%                35%      1.4x
```

Prompts and examples are **63%** of changes and **88%** of escaped defects. **The listing
assumed the same defect rate for every artefact at the moment of writing.** So the whole gap
is gating.

Here are the candidate gates, ranked by defects prevented per unit of effort:

```
  rank                      gate   removes   effort   defects/wk prevented   per effort
----------------------------------------------------------------------------------------
     1     schema / format check       38%      0.5                   0.84        1.672
     2               peer review       55%      1.0                   1.21        1.210
     3       evaluation-set gate       62%      6.0                   1.36        0.227
     4        golden-output test       29%      3.0                   0.64        0.213
     5         shadow comparison       70%      9.0                   1.54        0.171
```

**The format check comes first, at 1.672**
({{eq:format-check-is-the-cheapest-gate}}). It costs half a unit of effort, and most systems
do not have it. In plain words: for each unit of effort, it prevents more defects than a
full peer review does.

```mermaid {#fig:gates caption="Code passes five gates and escapes at 8.3%; a prompt passes none and escapes at 100%. The defect rate at the moment of writing is assumed identical — the entire gap is what happens afterwards."}
flowchart LR
  A["code change"] --> B["compiler → types → tests<br/>→ review → integration"]
  B --> C["8.3% escape"]
  D["prompt change"] --> E["nothing"]
  E --> F["100% escape"]
  D -.->|"format check<br/>0.5 effort"| G["62% escape"]
```

And here is the comparison for a design document:

```
              artefact   escape rate   defects/week    vs code
----------------------------------------------------------------
      application code          8.3%           0.05       1.0x
         system prompt        100.0%           1.32      12.1x
     few-shot examples        100.0%           0.88      12.1x
 prompt at code gating          8.3%           0.18       1.0x
```

Give prompts the same gates code already has, and escaped defects fall from **2.20** to
**0.18** a week. That is **12× fewer**, with no new technology.

The second listing turns to the gate teams do build.

```python {tier=A name=ee2}
"""An evaluation set is a gate that decays, and nothing announces when it has.

A fixed evaluation set is a sample of the traffic distribution at the moment it was
built. Traffic moves -- new features, new users, new phrasings, new documents -- so the
set represents less of production every week.

The gate does not fail loudly when this happens. It keeps passing, at the same rate,
having stopped testing most of what the system now does
(eq:evaluation-sets-decay-silently).

This listing measures the decay, finds the refresh cadence that holds coverage, and shows
why the obvious alternative -- keep adding cases -- does not fix it.
"""
DRIFT_PER_WEEK = 0.035        # share of traffic distribution that is new each week
SET_SIZE = 900
WEEKS = [0, 4, 12, 26, 52, 104]
GATE_CATCH_ON_COVERED = 0.74  # P(the gate catches a defect in covered traffic)


def coverage(weeks_old):
    """Share of current traffic the set still represents."""
    return (1.0 - DRIFT_PER_WEEK) ** weeks_old


def gate_power(weeks_old):
    return coverage(weeks_old) * GATE_CATCH_ON_COVERED


print("Traffic distribution drifts %.1f%% a week. An evaluation set built once"
      % (DRIFT_PER_WEEK * 100))
print("covers less of it every week, and nothing in the gate reports this.")
print()
print(f"{'set age (weeks)':>17}{'coverage':>11}{'gate catches':>15}"
       f"{'escapes':>10}{'vs new set':>13}")
print("-" * 68)
tab = {}
for w in WEEKS:
    c = coverage(w)
    g = gate_power(w)
    tab[w] = (c, g, 1 - g)
    print(f"{w:>17}{c:>11.0%}{g:>15.0%}{1 - g:>10.0%}"
          f"{(1 - g) / (1 - gate_power(0)):>12.2f}x")

print()
print()
print("What the gate REPORTS while that happens: the pass rate on its own cases,")
print("which is unaffected by drift because those cases have not changed.")
print()
print(f"{'set age (weeks)':>17}{'pass rate reported':>21}{'true catch rate':>18}"
       f"{'gap':>9}")
print("-" * 68)
for w in WEEKS:
    reported = 0.93           # the suite keeps passing at its usual rate
    print(f"{w:>17}{reported:>21.0%}{tab[w][1]:>18.0%}"
          f"{reported - tab[w][1]:>9.0%}")

print()
print("The reported number does not move. That is the failure mode.")

print()
print()
print("Refresh cadence: how often the set must be regenerated to hold coverage.")
print()
print(f"{'refresh every':>16}{'coverage at worst':>20}{'mean coverage':>16}"
       f"{'regenerations/yr':>19}")
print("-" * 74)
cad = {}
for weeks in (2, 4, 8, 13, 26, 52):
    worst = coverage(weeks)
    mean = sum(coverage(w) for w in range(weeks)) / weeks
    cad[weeks] = (worst, mean, 52.0 / weeks)
    print(f"{weeks:>14}w{worst:>20.0%}{mean:>16.0%}{52.0 / weeks:>19.1f}")

print()
print()
print("The cost of each cadence, against what it prevents.")
print()
LABEL_COST_PER_CASE = 4.10
DEFECTS_PER_WEEK = 1.7
DEFECT_COST = 2400.0
print(f"{'refresh every':>16}{'labelling/yr':>15}{'escapes/yr':>13}"
       f"{'escape cost/yr':>17}{'total/yr':>12}")
print("-" * 76)
tot = {}
for weeks in (2, 4, 8, 13, 26, 52):
    label = SET_SIZE * LABEL_COST_PER_CASE * (52.0 / weeks)
    esc = DEFECTS_PER_WEEK * 52.0 * (1 - cad[weeks][1] * GATE_CATCH_ON_COVERED)
    tot[weeks] = (label, esc, esc * DEFECT_COST, label + esc * DEFECT_COST)
    print(f"{weeks:>14}w{label:>15,.0f}{esc:>13.1f}"
          f"{esc * DEFECT_COST:>17,.0f}{label + esc * DEFECT_COST:>12,.0f}")

best = min(tot, key=lambda k: tot[k][3])
print()
print(f"cheapest cadence: every {best} weeks at {tot[best][3]:,.0f} a year")

print()
print()
print("Why growing the set does not substitute for refreshing it.")
print()
print(f"{'strategy':>34}{'cases':>9}{'coverage':>11}{'catches':>10}"
       f"{'labelling/yr':>15}")
print("-" * 80)
STRATS = [
    ("900 cases, never refreshed",       900,  coverage(52), 0),
    ("1800 cases, never refreshed",     1800,  coverage(52), 900),
    ("3600 cases, never refreshed",     3600,  coverage(52), 2700),
    ("900 cases, refreshed quarterly",   900,  cad[13][1],   900 * 4),
    ("900 cases, refreshed monthly",     900,  cad[4][1],    900 * 13),
]
for label, n, cov, new_cases in STRATS:
    print(f"{label:>34}{n:>9}{cov:>11.0%}"
          f"{cov * GATE_CATCH_ON_COVERED:>10.0%}"
          f"{new_cases * LABEL_COST_PER_CASE:>15,.0f}")

print()
print()
print("And the sampling design that keeps a set current for less: replace the")
print("oldest slice each period rather than regenerating the whole set.")
print()
print(f"{'replace per month':>19}{'mean age (weeks)':>19}{'coverage':>11}"
       f"{'labelling/yr':>15}")
print("-" * 66)
roll = {}
for frac in (1.00, 0.50, 0.25, 0.10, 0.05):
    mean_age = 4.0 / (2.0 * frac) if frac > 0 else 999.0
    c = coverage(mean_age)
    cases = SET_SIZE * frac * 13.0
    roll[frac] = (mean_age, c, cases * LABEL_COST_PER_CASE)
    print(f"{frac:>19.0%}{mean_age:>19.1f}{c:>11.0%}"
          f"{cases * LABEL_COST_PER_CASE:>15,.0f}")

print(f"""
The decay table is the mechanism. A set built today covers {coverage(0):.0%} of traffic;
at {26} weeks it covers {tab[26][0]:.0%} and at {104} it covers {tab[104][0]:.0%}
(eq:evaluation-sets-decay-silently).

The gate's catch rate falls with it -- from {tab[0][1]:.0%} to {tab[104][1]:.0%} -- so
after two years a suite that was catching three quarters of defects catches under a
fifth.

The second table is why nobody notices. **The gate keeps reporting the same pass rate**,
because it is running the same cases against a system that still handles those cases.
Its own measurement is unaffected by the drift. The reported number stays at
{0.93:.0%} while the true catch rate falls to {tab[104][1]:.0%} -- a gap of
{0.93 - tab[104][1]:.0%}, with nothing to indicate it.

That is ch:sd-architecture's pattern once more, and this instance is particularly clean:
**the instrument is measuring exactly what it was built to measure, and what it was built
to measure stopped being the question.**

The cadence table gives the fix and its price. Refreshing every {4} weeks holds mean
coverage at {cad[4][1]:.0%}; every {26} weeks holds {cad[26][1]:.0%}; annually,
{cad[52][1]:.0%}.

The cost table finds the optimum at **every {best} weeks**, at {tot[best][3]:,.0f} a
year against {tot[52][3]:,.0f} for annual refresh -- driven by escape cost rather than
labelling cost, since labelling {SET_SIZE} cases is
{SET_SIZE * LABEL_COST_PER_CASE:,.0f} a time and one escaped defect is
{DEFECT_COST:,.0f}.

The growth table is the intervention teams reach for instead, and it does not work.
Quadrupling the set to {3600} cases without refreshing leaves coverage at
{coverage(52):.0%} and the catch rate at {coverage(52) * GATE_CATCH_ON_COVERED:.0%},
because **a bigger sample of an old distribution is still a sample of an old
distribution**. Refreshing {900} cases quarterly reaches
{cad[13][1] * GATE_CATCH_ON_COVERED:.0%} for less labelling than the quadrupling cost.

Size answers a variance question and age answers a bias question, and adding cases
addresses the wrong one.

The rolling table is the design that gets the coverage cheaply. Replacing
{0.25:.0%} of the set each month keeps mean case age at {roll[0.25][0]:.1f} weeks and
coverage at {roll[0.25][1]:.0%}, for {roll[0.25][2]:,.0f} a year of labelling --
against {roll[1.0][2]:,.0f} for full monthly regeneration.

**A rolling refresh gets most of a full regeneration's coverage for a quarter of the
labelling**, and it has a second advantage the table does not show: it produces a steady
small labelling workload rather than a periodic large one, which is the difference
between a process that survives and one that gets skipped when a quarter is busy.

One caution about all of this. The drift rate is the parameter everything depends on and
it is the one nobody measures. It is estimable -- compare the embedding distribution of
this month's traffic against the evaluation set's -- and until it is measured, the
cadence above is arithmetic on a guess.""")
```

```
  set age (weeks)   coverage   gate catches   escapes   vs new set
--------------------------------------------------------------------
                0       100%            74%       26%        1.00x
                4        87%            64%       36%        1.38x
               12        65%            48%       52%        1.99x
               26        40%            29%       71%        2.72x
               52        16%            12%       88%        3.40x
              104         2%             2%       98%        3.78x
```

At 3.5% weekly drift, a one-year-old set covers **16%** of traffic and catches **12%** of
defects. In plain words: after a year, the gate lets almost nine in ten defects through.

And here is the reason nobody notices:

```
  set age (weeks)   pass rate reported   true catch rate      gap
--------------------------------------------------------------------
                0                  93%               74%      19%
               26                  93%               29%      64%
               52                  93%               12%      81%
              104                  93%                2%      91%
```

**The reported number does not move**
({{eq:evaluation-sets-decay-silently}}). The suite runs the same cases against a system that
still handles them. Its own measurement is untouched by the drift.

Here is the refresh cadence and its cost:

```
   refresh every   coverage at worst   mean coverage   regenerations/yr
--------------------------------------------------------------------------
             2w                 93%             98%               26.0
             4w                 87%             95%               13.0
             8w                 75%             89%                6.5
            13w                 63%             81%                4.0
            26w                 40%             66%                2.0
            52w                 16%             46%                1.0
```

And here is why adding cases is no substitute:

```
                          strategy    cases   coverage   catches   labelling/yr
--------------------------------------------------------------------------------
        900 cases, never refreshed      900        16%       12%               0
       1800 cases, never refreshed     1800        16%       12%           3,690
       3600 cases, never refreshed     3600        16%       12%          11,070
    900 cases, refreshed quarterly      900        81%       60%          14,760
      900 cases, refreshed monthly      900        95%       70%          47,970
```

**Quadrupling the set leaves coverage at 16%** ({{eq:refresh-beats-growth}}). A bigger
sample of an old distribution is still old. Size answers a question about variance (noise).
Age answers a question about bias (being off in one direction).

Rolling replacement gets the coverage cheaply:

```
  replace per month   mean age (weeks)   coverage   labelling/yr
------------------------------------------------------------------
               100%                2.0        93%         47,970
                50%                4.0        87%         23,985
                25%                8.0        75%         11,993
                10%               20.0        49%          4,797
                 5%               40.0        24%          2,398
```

**Replacing 25% each month holds 75% coverage for 11,993 a year**, against 47,970 for a full
monthly rebuild. It also creates a steady, small workload instead of a large one every so
often. That is the difference between a process that survives and one that gets skipped in a
busy quarter. Think of washing dishes after every meal instead of once a week.

## 10. Production Considerations

Add a format check on the assembled prompt this week. It is the gate with the best ratio. It
is just string checks. And most systems do not have it.

Send prompt edits made in the console through the same checks as edits committed to the
repository. The console's benefit is real. Losing the gates is not a necessary price for it.

Apply golden-output tests to the assembled prompt, not to the generated text. The prompt is
deterministic. So the method {{ch:sd-architecture}} found broken for outputs works at full
strength here.

Measure your drift rate before choosing a refresh schedule. Embed a week of traffic, compare
it with the evaluation set, and count the share with no match. Without that number, the
schedule is arithmetic on a guess.

Refresh on a rolling basis instead of rebuilding the whole set. You get most of the coverage
for a quarter of the labelling, and a workload that survives busy quarters.

Report evaluation-set *coverage* next to the pass rate, permanently. The pass rate cannot
decay, but coverage can. A dashboard that shows only the pass rate shows the half that cannot
go wrong.

Stop treating set size as the lever for quality. Size deals with variance. The problem is
bias, and one cannot stand in for the other.

## 11. Common Mistakes

**Deciding prompts cannot be gated because they cannot be compiled.** The jump from "no
compiler" to "no gates" is the error.

**Assuming prompt defects come from carelessness.** With the same care and the same defect
rate, the escape rate still differs by 12×.

**Choosing gates by how much they catch.** Rank by catch per unit of effort; the cheapest
gate wins.

**Reading a steady pass rate as a sign of a healthy gate.** It cannot move, and that is the
problem.

**Growing the evaluation set instead of refreshing it.** Size fixes variance, and the
problem is age.

**Mistaking coverage decay for concept drift.** Different mechanism, different fix, one
wasted quarter.

## 12. Failure Modes

**Silent gate death.** The evaluation suite passes at its usual rate for two years while
catching almost nothing. Meanwhile the team trusts it more the older it gets.

**Prompt edited to pass the gate.** Someone tweaks a prompt until the evaluation set scores
well. That is *overfitting*: tuning to the test rather than the real task. And the test is a
sample of traffic that has already moved on. You get the worst of both problems.

**A format check that checks the template.** The *template* is the prompt before the real
content is filled in. Checking the template instead of the assembled prompt misses exactly
the kind of bug the check exists for.

**A refresh that resamples from stored traffic.** Rebuilding the set from a saved old
collection, instead of from live traffic, reproduces the old distribution. Coverage does not
move.

**A console change with no record.** The prompt is edited and the behaviour shifts.
{{ch:ops-versioning}}'s candidate space grows by an artefact nobody knows changed. So the
eventual investigation is searching a space without knowing how big it is.

## 13. Alternatives

**Prompt as code, no console.** This removes the gap entirely by removing the ungated path.
It costs the flexibility that made the console attractive.

**Continuous evaluation on live traffic.** Score a sample of real production answers
instead of keeping a fixed set. This cannot decay, by construction. But it needs
{{ch:sd-fault-tolerance}}'s judge (an automatic grader of answers), and it gives no gate
before deployment.

**A held-out slice of recent traffic.** Use a rolling window of recent traffic as the
evaluation set, and label it continuously. This is the rolling-refresh design taken to its
limit. It is probably the right answer for most teams.

**Synthetic case generation.** Generate evaluation cases from a written specification
instead of sampling traffic. It is cheap to refresh. But it tests the specification, not
reality. That is a different and narrower guarantee.

**Accept the decay and rebuild after an incident.** Rebuild the set whenever an escaped
defect reveals a gap. This is reactive and cheap. It also means the set is always one
incident behind.

## 14. Evaluation

Report gate coverage per artefact: which gates each kind of change passes through. Anyone
can produce this table in an hour. Most teams have never drawn it.

Measure the real escape rate for each artefact from your incident history. The numbers here
are an illustration. Yours can be counted.

Publish evaluation-set coverage as a main metric, next to the pass rate. Set an alert for
when it falls below a threshold.

Track the spread of case ages, not just the set size. A set with a healthy average age but
a stale tail of old cases behaves differently from one refreshed evenly.

Test the format check against real prompt defects from the past. If it would not have
caught the last three, it is checking the wrong things.

## 15. Advanced Concepts

The assumption that gates fail independently is optimistic, in a familiar way. A reviewer
and a test suite often miss the same defect. Both look for what the author was thinking
about, not for what the author forgot. So $\prod\kappa_g$ underestimates the true escape
rate. This correction matters most for well-gated artefacts, because more gates means more
chances for shared blind spots. It also means the code-versus-prompt gap in
{{sec:9-practical-example}} is somewhat overstated. The main conclusion does not change: zero
gates escape at one hundred percent, however the gates are correlated.

The drift model treats coverage as a single number. But drift is not even across the
traffic. Some regions stay stable for years, such as the core use case and the common ways of
asking. Others turn over every month. So a fixed evaluation set keeps full coverage of the
stable core and loses the edges entirely. The true picture is not even decay, but **a set
that more and more tests only what was already working.** That is worse than the
single-number model suggests. The edges are where new features and new failure modes live.

The cost model also treats every escaped defect as equally expensive.
{{ch:sd-routing-caching}} already showed this is false. A wrong answer on a low-stakes screen
and a wrong answer in a price quote can differ in cost by orders of magnitude (factors of
ten, a hundred, or more). You can split the evaluation set by surface (the part of the
product a case comes from). So the refresh schedule should be split too. Refresh the
high-stakes slice monthly and the low-stakes slice yearly, instead of picking one schedule
for a set that mixes them. That is a strictly better use of the same labelling budget. It
does require knowing which surface each case belongs to, and most evaluation sets do not
record that.

There is a link to {{ch:ops-observability}}'s sampling result that neither chapter develops.
An evaluation set built by sampling production traffic inherits whatever bias the sampling
had. A set built from a biased trace sample has the detector's recall profile baked in. (Its
recall profile is how well it catches each kind of failure.) So it will keep under-testing
the failure modes the detector cannot see. **Building the evaluation set from the uniform
stratum is therefore not a detail but a requirement.** (The uniform stratum is the part of
the sample kept at random, with no bias.) That is one more reason to keep that stratum.

## 16. Connection to Previous Chapters

{{eq:reproducibility-is-a-product-over-artefacts}} from {{ch:ops-versioning}} ranked the
prompt second by payback for reproducibility. This chapter reaches the same conclusion from
quality. That makes two independent arguments for the same afternoon of work.

{{eq:semantic-failure-has-no-instrument}} from {{ch:sd-architecture}} explains why the
decayed gate is silent. This is a very clean example: the instrument is measuring exactly
what it was built to measure.

{{eq:rework-cost-is-set-by-detection-lateness}} from {{ch:ops-lifecycle}} puts a price on an
escaped prompt defect. It is found late, and late means a long trip back.

{{eq:biased-sampling-distorts-composition}} from {{ch:ops-observability}} affects how the
evaluation set is built. {{sec:15-advanced-concepts}} draws the link.

## 17. Exercises

1. Count the gates each artefact in your system passes. What is the escape rate for each?
   What share of your incidents does each produce?

2. Write the format check for your own assembled prompt. How many checks does it need? Would
   it have caught your last three prompt defects?

3. Derive the refresh schedule that keeps total cost lowest for your set size, labelling cost
   and defect cost.

4. Estimate your drift rate by embedding a week of traffic and comparing it with your
   evaluation set. What schedule does it imply?

5. Model uneven drift, with a stable core and fast-changing edges. How much worse is
   coverage of the edges than the single-number model suggests?

## 18. Interview Questions

1. Why do prompt changes cause far more than their share of incidents, assuming equal care?

2. What is the cheapest gate you could add to a prompt, and what does it check?

3. Our evaluation suite has passed at 93% for two years. Is that reassuring?

4. We doubled our evaluation set and defects still escape. Why?

5. How would you measure whether your evaluation set still represents production?

6. Gating prompts would slow down how fast we can respond to complaints. How would you
   design a gate that keeps the response time?

## 19. Research Questions

1. How correlated are gate failures in practice? How much of the code-versus-prompt gap does
   that close?

2. What is the real drift rate for production AI traffic? How much does it vary by surface?

3. How much of an evaluation set's decay is concentrated at the edges? Does a split refresh
   beat an even one?

4. Can you predict prompt defects from the *diff* (the list of changed lines)? Could such a
   "static analysis for prompts" be good enough to gate on?

## 20. Chapter Summary

Application code passes five gates and escapes at **8.3%**. A prompt passes zero and escapes
at **100%** ({{eq:prompt-is-ungated-code}}). Every defective change reaches production.
Prompts and few-shot examples are **63%** of changes and **88%** of escaped defects, even
with the same assumed defect rate at the moment of writing.

The cheapest fix is a format check on the assembled prompt. It removes **38%** of defective
changes for half a unit of effort, the best ratio available
({{eq:format-check-is-the-cheapest-gate}}). Giving prompts code's full set of gates takes
prompt defects from **2.20** to **0.18** a week. That is **12× fewer**, with no new
technology.

An evaluation set decays. At 3.5% weekly drift, coverage falls from **100%** to **16%** over
a year, and the catch rate from **74%** to **12%**. Meanwhile **the reported pass rate stays
at 93%** ({{eq:evaluation-sets-decay-silently}}), because the cases have not changed.

And growth is no substitute for refresh. Quadrupling to 3,600 cases leaves coverage at
**16%**, while refreshing 900 each quarter reaches **81%** for less labelling
({{eq:refresh-beats-growth}}). Rolling replacement of **25%** each month holds **75%**
coverage for a quarter of the cost of a full rebuild.

Both halves describe a control that is missing, not broken. There is no failing prompt gate
to fix, because there is no prompt gate. There is no alarm on evaluation coverage, because
coverage is not measured. A missing control is harder to notice than one that performs
badly. That is why both problems survive in otherwise careful teams: nothing is red, and
nothing was ever green either.

Carry forward: **the prompt is code and it has no gates**, and **report evaluation
coverage, not just pass rate**.

## 21. Further Reading

- {{cite:sculley2015}}: configuration debt. The ungated prompt is its sharpest modern case.
- {{cite:breck2017}}: a readiness checklist with a section on testing configuration that
  almost nobody applies to prompts.
- {{cite:gama2014}}: concept drift. Its mechanism differs from coverage decay, and the two
  are often confused.
- {{cite:paleyes2020deployment}}: obstacles at every stage of deployment. Many of them are
  gates that were never built.
