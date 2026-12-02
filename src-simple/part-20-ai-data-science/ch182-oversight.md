---
id: aids-oversight
number: 182
part: XX
tier: full
status: draft
requires: [check-strong-build-weak, holdout-beats-correction,
           self-judging-measures-correlation, placement-beats-frequency]
provides: [humans-go-where-nothing-else-is, human-and-automated-are-complements,
           divide-by-gradeability, review-beats-sampling,
           the-middle-is-the-frontier]
citations: [testini2025dsautomation, chan2024mlebench, lu2024aiscientist,
            huang2024dacode, li2023bird]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Split a fixed budget of human review time across an analysis pipeline, and
  explain why you put it where you did.
- Explain why the stage with the highest error rate is often the worst place to
  put a person.
- Show that human and automated checks are *complements* (they work together,
  each covering what the other misses), not *substitutes* (one replacing the
  other).
- Decide which half of a task to hand to an agent by asking how *gradeable* it is —
  whether its result can be checked — rather than how hard it is.
- Explain why the two ways of working that research usually measures are the two
  you should use least often.

## 2. Why This Matters

Every chapter in this part has ended by saying a human is needed somewhere. This
chapter puts a budget on that and asks: where exactly?

The inputs are what the part measured.

- {{ch:aids-stack}} found that automated error detection varies ninefold across
  the stages of an analysis. That means the best stage catches nine times as much
  as the worst. It named the weak stages — cleaning, exploration, conclusions. Those
  are both where the time goes and where errors survive.
- {{ch:aids-text-to-sql}} found that *silent failures* dominate: wrong answers that
  raise no error.
- {{ch:aids-agentic-eda}} found that automation multiplies unchecked output.
- {{ch:aids-automl}} found that one kind of error turns the strong verifier (the
  held-out score) upside down.
- {{ch:aids-autonomous}} found that when a system judges itself, it measures
  correlation, not quality.

{{sec:9-practical-example}} places human attention against those findings. The best
single place for a human check is the **conclusion**. It is worth $+9.8$ points of
correct analyses for $0.7$ hours of work. That is more than double the next best
option. The worst place is **cleaning**, even though cleaning has the highest error
rate in the table. Human attention belongs where the automated check is weakest and
where the most errors have built up. It does not belong where errors are made
({{eq:humans-go-where-nothing-else-is}}).

The more important finding is that the question "human or automated?" is the wrong
question. Removing the automated checks costs about $28$ points, wherever you put
the human: **they are complements, not substitutes**
({{eq:human-and-automated-are-complements}}). Automation handles the volume. The
human covers the stages where no automated check exists.

Then comes the part's closing question. It is the second gap named by
{{cite:testini2025dsautomation}}. The field measures two ways of working: *pure
assistance* (a person does the work, with suggestions) and *full autonomy* (the
system does everything). It ignores everything in between.
{{sec:9-practical-example}}'s second listing prices the middle. It finds that
**"human judges, agent executes" beats a human doing everything — higher quality
at $47\%$ of the human hours.** In plain words: better work in less than half the
time. It also finds that every point between the two extremes on the budget
frontier is taken by one of the in-between modes
({{eq:the-middle-is-the-frontier}}).

## 3. Prerequisites

You need {{eq:check-strong-build-weak}} from {{ch:aids-stack}}, along with its
per-stage detection rates. Those rates are this chapter's inputs.

You need {{eq:placement-beats-frequency}} from {{ch:as-long-running}}. This chapter
is the version of that result for analysis pipelines.

You need {{eq:self-judging-measures-correlation}} from {{ch:aids-autonomous}}. It is
why another model cannot replace a human at the stages that cannot be graded.

You need *habituation* from {{ch:ag-termination}}. Habituation means a reviewer
catches less as they see more items, like a guard who stops noticing faces at the
end of a long shift. It limits what any item-by-item human review can do.

## 4. Intuitive Explanation

A team has one analyst-day a week to spend checking automated analyses. Where
should it go?

The obvious answers are wrong, and wrong in a specific way.

**Not where errors are most common.** In {{sec:9-practical-example}}'s table,
cleaning has the highest error rate. Yet it ranks last per hour. Two reasons:
automated checks already cover much of it, and reading a cleaning pipeline is slow.
**Not where the time goes** either, for the same reason.

What matters is two things multiplied together. First, how weak the *automated*
check at that stage is. A human adds little where a compiler or a *schema check*
(a check that data has the right columns and types) already catches most errors.
Second, how much has built up by the time the human looks. A check late in the
pipeline sees every error made anywhere earlier. A check at the start sees only its
own stage's errors.

The conclusion stage scores highest on both. Almost nothing checks whether a
conclusion actually follows from the analysis. And by the time you reach it, every
error made earlier is still waiting to be found. It is the last chance, and the only
chance. Think of a goalkeeper: every shot that got past the defence ends up there.

That gives a rule that goes against how review is usually organised: **read the
conclusion carefully, and stop reading the cleaning code.**

The second finding is more important and easier to state. Automated and human checks
are not two ends of one dial. Removing the automated checks costs about twenty-eight
points, wherever the human is placed. That is because they do different jobs.
Automation handles volume across every stage that has something checkable. The
human covers the stages that have nothing checkable.

A team with good automated checks and no human review misses the ungradeable stages
completely. A team with human review and no automated checks is asking a person to do
a compiler's job, badly and slowly. Neither team is sitting at some middle point on a
trade-off. Each one is missing half of the system.

Then comes the question of how to arrange the work. This is what the whole part has
been building toward.

{{cite:testini2025dsautomation}} found that data science automation is measured at
two points only. One is pure assistance: a person does the work with suggestions.
The other is full autonomy: the system does everything. Almost nothing measures the
space between.

Split a task into two parts. *Judgement* is what to ask, whether the answer follows,
and whether to act. *Execution* is the query, the data transformation, the model
fit. The whole part has turned on this split, because judgement is the half you
cannot grade, and execution is the half you can check.

An agent is nearly as good as a person at execution, and much worse at judgement.
That one imbalance points to the arrangement, and {{sec:9-practical-example}}
confirms it: **the human keeps the judgement and hands off the execution.** This
gives higher quality than the human doing everything, in under half the hours.

Better quality *and* fewer hours is not a trade-off. The reason is worth noticing.
When a person reviews an agent's execution, the work gets two passes: the agent's
and the reviewer's. A person working alone gives it one pass.

The same effect makes the reverse arrangement better than it sounds. In "agent
proposes, human judges", you hand off even the judgement, but you review it. On
judgement-heavy tasks, this ties a human working alone, at a quarter of the hours.
Why? Because the review is an *extra* judgement, not a replacement for one.

## 5. Formal Explanation

**Placing a check.** Number the stages $1..n$. Each stage i has an error rate
$e_i$, an automated detection rate $a_i$, and a human detection rate $h_i$. A human
check there costs $c_i$ hours. Errors also get harder to spot as they travel down
the pipeline. The *propagation decay* $\delta$ is the factor by which detection
shrinks for each stage an error has travelled. A human at stage $j$ works together
with the automated check at that stage. For an error that has travelled l stages,
the chance it gets caught is:

$$p_j(\ell) = 1 - \big(1 - a_j\delta^{\ell}\big)\big(1 - h_j\delta^{\ell}\big)$$

In words: the error escapes only if both the automated check and the human miss it.

The human's *marginal value* — what the human adds beyond automation alone — summed
over all errors still waiting to be caught, is:

$$V_j = \sum_{i \le j} \Pr[\text{error from } i \text{ outstanding}] \cdot \delta^{\,j-i} h_j \big(1 - a_j \delta^{\,j-i}\big)$$ (eq:humans-go-where-nothing-else-is)

There are three factors here. The pile of built-up errors **grows** as $j$ moves later.
The decay $\delta^{j-i}$ **shrinks** as $j$ moves later. And the factor
$(1-a_j\delta^{j-i})$ is the share that the automated check does *not* already
catch. So **the human's added value is proportional to how weak the automated check
is**, not to the error rate.

You want the most value per hour, so you maximise $V_j/c_j$. That favours late
stages with weak automation and cheap inspection. That is exactly the conclusion
stage, and exactly not cleaning.

**Complementarity.** Now remove all the automated checks: set $a_j = 0$ for every
$j$. The human's own marginal value actually goes up a little:

$$V_j\big|_{a=0} - V_j\big|_{a>0} = \sum_{i\le j}\Pr[\cdot]\,\delta^{j-i} h_j a_j \delta^{j-i} > 0$$

But the *system* score falls by far more. The automated checks were catching errors
at every stage the human does not visit:

$$S(\text{human}+\text{auto}) - S(\text{human alone}) \approx \sum_{j \notin H} (\text{caught by } a_j)$$ (eq:human-and-automated-are-complements)

In words: the loss equals everything the automated checks caught at stages outside
the human's set H. **The two cover separate stages.** So the difference is a sum
over the stages the human does not reach. It is not a small overlap.

**Dividing a task.** Say a task has a judgement part with quality $q_J$ and an
execution part with quality $q_E$. Both are needed, so:

$$Q = q_J \cdot q_E$$

Humans beat agents at judgement by a large margin: $q^{H}_J > q^{A}_J$. At execution,
humans are only slightly better or equal: $q^{H}_E \gtrsim q^{A}_E$. If you just give
each half to whoever is better at it, you get:

$$Q^* = q^{H}_J \cdot q^{H}_E$$

But review changes this. A reviewed part gets two independent passes:

$$q^{\text{reviewed}} = 1 - (1 - q^{A})(1 - r)$$ (eq:review-beats-sampling)

Here r is the reviewer's chance of catching what the first pass missed. This can
beat the human's solo quality $q^{H}$ whenever $r$ is big enough. And here it
*does*, for execution. That gives:

$$Q(\text{human judges, agent executes}) > Q(\text{human only})$$ (eq:divide-by-gradeability)

**And it does so at a lower human cost**, because reviewing execution takes less
time than doing it.

Notice what makes review different from *sampling* (spot-checking). A spot-check
looks at only a fraction $\phi$ of the items. It gives
$q = 1 - (1-q^A)(1 - \phi r)$. So its second pass is *weakened by
$\phi$*. It is more like a smaller first pass than a real second one.

**The frontier.** Say you have a human budget of $B$ hours. The best quality you can
reach is:

$$Q^*(B) = \max\{\,Q(m) : c(m) \le B\,\}$$ (eq:the-middle-is-the-frontier)

In words: pick the best mode m whose cost fits the budget. The modes are ordered in
both cost and quality. So the frontier is a staircase, and the middle steps are the
in-between modes. **The two extremes are the best choice only at $B = 0$ and
$B \ge c(\text{most expensive mode})$.** That is, only with no human time at all, or
with enough to pay for the most expensive mode.

## 6. Mathematical Foundation

Three lessons come out of the formulas.

**The human's value is proportional to the automation's weakness.** The factor
$(1 - a_j\delta^{j-i})$ in {{eq:humans-go-where-nothing-else-is}} is the whole rule
for where to put people. It explains why error rate is a poor guide. A stage with
many errors and a strong automated check has already been taken care of.

**Complementarity comes from covering separate stages.** The difference in
{{eq:human-and-automated-are-complements}} is a sum over stages the human does not
visit. So the gap grows as the human covers fewer stages. In other words: **the
tighter the human budget, the more the automated checks matter.**

**Review and sampling differ by a factor of $\phi$.** From
{{eq:review-beats-sampling}}, a full review's second pass has weight $r$. A sample
of fraction $\phi$ has weight $\phi r$. That is why spot-checking is a weak control,
even at generous sampling rates. If you check one item in ten, your second pass has
one tenth of the power. This puts into maths what {{ch:aids-autonomous}} found about
overflow.

## 7. Internal Mechanics

### 7.1 The allocation, drawn

```mermaid {#fig:human-allocation caption="Where a human check earns most. The product of weak automated detection and accumulated upstream error peaks at the end of the pipeline."}
flowchart LR
    A["access<br/>auto 90%<br/>little upstream"] --> B["clean<br/>auto 45%"]
    B --> C["explore<br/>auto 15%"]
    C --> D["feature<br/>auto 35%"]
    D --> E["model<br/>auto 80%"]
    E --> F["conclude<br/>auto 10%<br/>everything upstream"]
    F --> G(["best human check"])
```

Two things add up as you move right. Automated coverage gets weaker at the
ungradeable stages. And every earlier error is still waiting to be caught. The
conclusion stage has both. That is why {{sec:9-practical-example}} ranks it first,
by more than a factor of two.

### 7.2 What a human should actually read

"Review the conclusion" only helps if it says what to look at. Here are four
questions, in order of how much they pay off.

**Does the conclusion follow from the numbers shown?** This is the most common
failure, and no automated check even tries to catch it. A correct table with an
overstated claim on top is the typical output of an automated analysis.

**What would change this conclusion?** This is the *multiverse* question from
{{ch:aids-agentic-eda}} (what if you had made the other reasonable choices?), asked
cheaply. If the answer is "a different way of handling outliers", then the
conclusion is really a cleaning choice.

**Is the effect big enough to act on, apart from whether it is real?** This is a
question about the decision, not the analysis. It is the part no verifier can
reach.

**What is the denominator?** How many comparisons, how many configurations, how many
pipelines did it take? This is the shared question of {{ch:aids-agentic-eda}} and
{{ch:aids-automl}}.

None of these needs you to read the code. That is why the conclusion check costs
less than the cleaning check and gives more.

### 7.3 Framing the question is the other place a human belongs

At moderate budgets, the best plan in {{sec:9-practical-example}} includes the
framing stage — deciding what question to ask. Its ranking even understates framing,
for a reason the model cannot capture.

The listing treats framing as a stage where errors can be *detected*. But its real
value is bigger. A badly framed question wastes the whole analysis, however well it
is carried out. So an error there does not cost one stage's worth. It costs all of
them. A model that charges each error to one stage cannot show that.

More importantly, framing is where the argument of {{ch:aids-stack}} bites hardest.
There is no reference answer for "was this the right question?", and there never
will be. Ask an agent to frame a question, and it will produce a well-formed one.
Whether it fits the real decision, nobody has checked.

**Framing and concluding are the two ends of the same judgement.** They are the two
stages where a human is not just the best available checker but the only one you can
even imagine.

### 7.4 Why not simply use another model as the reviewer

{{ch:aids-autonomous}} answers this. It is worth repeating here, because it is the
obvious way to save money.

A second model reviewing the first has correlated errors: they tend to miss the same
things. {{eq:self-judging-measures-correlation}} showed that the reported acceptance
rate then tracks that correlation rather than quality. At the *gradeable* stages this
matters less. A model checking whether code runs is not using judgement. But at
exactly the ungradeable stages, where a human is most needed, a second model is at
its weakest and most correlated.

So the swap fails exactly where it would be most valuable. A model from a different
family helps somewhat, and it is worth using. It does not replace the human at
framing and concluding.

### 7.5 The habituation bound

The result from {{ch:ag-termination}} puts a cap on everything here. A reviewer's
catch rate falls as volume rises. So a human check is a resource with a fixed total
amount, not a fixed rate. It is like a battery, not a tap.

That has three consequences for this chapter's advice.

**Review fewer things, more carefully.** At realistic budgets, the best plan in
{{sec:9-practical-example}} inspects three to five stages, not seven. And that is
before habituation, which pushes the number lower still.

**Group reviews by decision, not by artefact.** Reviewing the conclusions of ten
analyses in one sitting is a different task from reviewing ten whole pipelines. The
first keeps your attention, because each item is short and matters.

**Do not grow review with output volume.** {{ch:aids-autonomous}} showed volume
overflowing the filter. The right response is to keep volume below what can be
reviewed. Do not review a shrinking slice of a growing pile.

### 7.6 What this part could not measure

There are three honest gaps. They are stated here because otherwise it is easy to
push the part's conclusions too far.

**The redesign effect.** This is the third gap named by
{{cite:testini2025dsautomation}}. Every listing here prices a fixed workload done
better or faster. None can see the value of asking questions that were never worth
asking before. That effect may well be larger than everything measured here. And it
points the opposite way from most of this part's caution.

**Learning.** An analyst who reviews an agent's work learns about the subject. An
analyst who does the work learns more. A setup that gets the most quality per hour
this quarter may produce a team that cannot judge next year's output. Nothing here
models that.

**The parameters are assumptions.** The detection rates, error rates and hour costs
in {{sec:9-practical-example}} are this book's estimates. They were chosen to be
plausible, and they are stated openly so you can challenge them. The *structure* is
solid: human value grows with automated weakness and with built-up error. But the
exact ranking of stages depends on numbers you should measure for your own pipeline.

### 7.7 The question the part keeps arriving at

Six chapters have now reached the same place from six directions. It is worth naming
where they arrived, because that is more useful than any single measurement.

- {{ch:aids-stack}} asked which activities can be graded. It found automation piled
  up in the third of activities that can.
- {{ch:aids-text-to-sql}} found that the hard part left over is *grounding* — knowing
  what the organisation means by its words — not syntax. And grounding has no answer
  key.
- {{ch:aids-agentic-eda}} found that exploration produces more output but no more
  findings, because nothing says when you have explored enough.
- {{ch:aids-automl}} found that the one strong verifier can be turned upside down by
  a kind of error that games it.
- {{ch:aids-autonomous}} found a system judging itself and measuring only its own
  correlation.
- And this chapter finds that the human belongs exactly where no verifier exists.

The common question is: **what would make this checkable?**

That question has a better answer than it seems. It is the same answer that
{{ch:aids-text-to-sql}} reached about *semantic layers* (written definitions of what
business terms mean), and that {{ch:aids-agentic-eda}} reached about cleaning
policy: **write the standard down in advance, in a form something can check
against.**

Here is how that works at each stage. A question can be graded against a stated
decision it is meant to inform. An exploration is good enough against a stated list
of what had to be ruled out. A conclusion follows, or does not, against a stated
threshold for action. A cleaning choice is right or wrong against a stated policy.
None of these is a perfect, God-given answer key. Each is a *specification*, and
specifications are things people can write.

That changes what you think the ungradeable stages are missing. They are not
impossible to measure by nature. They are **unspecified**. They have stayed
unspecified because a human doing the work carries the standard in their head and
never had to write it down.

Automation takes that away. An agent has no unwritten standard. It meets whatever
was written down. If nothing was written down, it meets nothing in particular — while
producing output that looks as if it met something.

So the highest-value work in this part is not better models, better prompts or more
review. **It is writing down the standards that used to live in someone's head.** That
work is unglamorous and it is not machine learning. But it turns a stage from
ungradeable to gradeable. It does so permanently, for every future analysis. And it
lets the automated checks that {{eq:human-and-automated-are-complements}} talks about
cover that stage from then on.

## 8. Implementation

There are two listings. The first splits a human budget across the pipeline. The
second prices the ways of working together that lie between the two that research
usually measures.

```python {tier=A name=humans-go-where-nothing-else-is}
"""Allocating a fixed amount of human attention across an analysis pipeline.

Every chapter in part:20 has ended by saying a human is needed somewhere. This
listing puts a budget on that and asks where.

The inputs are the ones the part measured: each stage has an error rate, a
detection rate for whatever AUTOMATED check exists there, and a detection rate for
a human looking at it. ch:aids-stack found automated detection varying ninefold
across stages. Human detection varies much less -- a person is moderately good at
everything -- which is exactly what makes the allocation non-obvious.

The consequence is that human attention is worth most where it is the ONLY verifier
available, not where the errors are most common (eq:humans-go-where-nothing-else-is).
"""
import numpy as np
import itertools

rng = np.random.default_rng(4877)

M = 40000

# (stage, error rate, automated detection, human detection, human hours per check)
STAGES = [
    ("frame the question", 0.14, 0.02, 0.72, 0.6),
    ("access",             0.09, 0.90, 0.60, 0.3),
    ("clean",              0.20, 0.45, 0.66, 1.1),
    ("explore",            0.13, 0.15, 0.58, 0.9),
    ("feature",            0.15, 0.35, 0.62, 0.8),
    ("model",              0.08, 0.80, 0.55, 0.5),
    ("conclude",           0.13, 0.10, 0.75, 0.7),
]
N = len(STAGES)
DECAY = 0.66            # ch:as-failures: detection falls as an error propagates
FIX = 0.88


def run(human_at, m=M, decay=DECAY, automated=True):
    """`human_at` is the set of stages a human inspects. Automated checks run
    everywhere they exist. Returns (correct, human hours)."""
    err_at = np.full(m, -1, dtype=np.int64)
    hours = 0.0
    for i, (name, p_err, auto, hum, cost) in enumerate(STAGES):
        fresh = (err_at < 0) & (rng.random(m) < p_err)
        err_at[fresh] = i
        live = err_at >= 0
        lag = np.where(live, i - err_at, 0)
        power = 0.0
        if automated:
            power = auto * (decay ** np.clip(lag, 0, None))
        if i in human_at:
            hours += cost
            hp = hum * (decay ** np.clip(lag, 0, None))
            # Two independent-ish checks: the combined miss rate is the product.
            power = 1 - (1 - power) * (1 - hp)
        if np.any(power):
            caught = live & (rng.random(m) < power) & (rng.random(m) < FIX)
            err_at[caught] = -1
    return float((err_at < 0).mean()), hours


print(f"{M:,} analyses. Each stage has an automated check of the strength")
print("ch:aids-stack measured, and a human can additionally inspect any stage.")
print()
print(f"{'stage':>20}{'error':>8}{'automated':>11}{'human':>8}{'hours':>8}"
      f"{'only human?':>13}")
print("-" * 68)
for name, e, a, h, c in STAGES:
    only = "yes" if a < 0.25 else ""
    print(f"{name:>20}{e:>8.0%}{a:>11.0%}{h:>8.0%}{c:>8.1f}{only:>13}")

base_auto = run(set())[0]
base_none = run(set(), automated=False)[0]
print()
print(f"   automated checks only: {base_auto:.1%} correct")
print(f"   no checks at all:      {base_none:.1%} correct")

print()
print()
print("One human inspection, placed at each stage in turn.")
print()
print(f"{'human inspects':>20}{'correct':>10}{'gain':>9}{'hours':>8}"
      f"{'gain/hour':>12}")
print("-" * 59)
single = {}
for i, (name, e, a, h, c) in enumerate(STAGES):
    r = run({i})
    single[name] = (r[0], r[0] - base_auto, (r[0] - base_auto) / c)
    print(f"{name:>20}{r[0]:>10.1%}{r[0] - base_auto:>+9.1%}{c:>8.1f}"
          f"{(r[0] - base_auto) / c:>12.3f}")

print()
print()
print("Ranked by return per hour, against the two variables people allocate by.")
print()
order = sorted(single, key=lambda k: -single[k][2])
lookup = {s[0]: s for s in STAGES}
print(f"{'rank':>6}{'stage':>20}{'gain/hour':>12}{'error rate':>12}"
      f"{'automated detection':>21}")
print("-" * 71)
for r, name in enumerate(order, 1):
    st = lookup[name]
    print(f"{r:>6}{name:>20}{single[name][2]:>12.3f}{st[1]:>12.0%}{st[2]:>21.0%}")

print()
print()
print("The best allocation at each budget, searched exhaustively.")
print()
print(f"{'hours':>8}{'stages':>8}{'best placement':>46}{'correct':>10}")
print("-" * 72)
budgets = {}
for budget in (1.0, 2.0, 3.5, 5.0):
    best, best_v = None, -1.0
    for k in range(1, N + 1):
        for combo in itertools.combinations(range(N), k):
            cost = sum(STAGES[i][4] for i in combo)
            if cost > budget:
                continue
            v = run(set(combo))[0]
            if v > best_v:
                best, best_v = combo, v
    budgets[budget] = (best, best_v)
    short = {"frame the question": "frame", "conclude": "conclude"}
    names = ", ".join(short.get(STAGES[i][0], STAGES[i][0]) for i in best)         if best else "(none)"
    print(f"{budget:>8.1f}{len(best or ()):>8}{names:>46}{best_v:>10.1%}")

print()
print()
print("Against the allocations teams actually use, at a 3.5-hour budget.")
print()
print(f"{'policy':>34}{'correct':>10}{'hours':>8}")
print("-" * 52)
POLICIES = [
    ("review the model and conclusions", {5, 6}),
    ("review the data work", {1, 2}),
    ("review the final report only", {6}),
    ("spread evenly (every other stage)", {0, 2, 4, 6}),
]
pol = {}
for label, ck in POLICIES:
    r = run(ck)
    pol[label] = r
    print(f"{label:>34}{r[0]:>10.1%}{r[1]:>8.1f}")
opt = budgets[3.5]
print(f"{'the optimum at this budget':>34}{opt[1]:>10.1%}"
      f"{sum(STAGES[i][4] for i in opt[0]):>8.1f}")

print()
print()
print("And what happens if the automated checks are removed -- which is the")
print("regime a team without them is in.")
print()
print(f"{'human inspects':>20}{'with automation':>17}{'without':>10}"
      f"{'difference':>13}")
print("-" * 60)
noauto = {}
for i, (name, e, a, h, c) in enumerate(STAGES):
    w = run({i})[0]
    wo = run({i}, automated=False)[0]
    noauto[name] = (w, wo)
    print(f"{name:>20}{w:>17.1%}{wo:>10.1%}{w - wo:>13.1%}")

print(f"""
The single-check table has a clear winner and it is not where errors are made.

A human inspecting the CONCLUSION is worth {single['conclude'][1]:+.1%} for
{0.7:.1f} hours -- {single['conclude'][2]:.3f} per hour, more than double the next
best. A human inspecting the CLEANING, which has the highest error rate in the
table at {0.20:.0%}, is worth {single['clean'][1]:+.1%} for {1.1:.1f} hours, and
ranks last.

The ranking table shows the two variables people actually allocate by failing to
predict it. Error rate does not: cleaning is the highest and ranks
{[i for i, n in enumerate(order, 1) if n == 'clean'][0]}. Nor does time share, which
ch:aids-stack put mostly in the data stages.

What predicts it is **how weak the automated check is, multiplied by how much has
accumulated by the time the human looks**
(eq:humans-go-where-nothing-else-is). The conclusion stage scores highest on both:
automated detection of {0.10:.0%}, and every error made anywhere upstream is still
outstanding when it is reached.

Cleaning loses on the first term -- {0.45:.0%} automated detection already covers
much of it -- and on cost, since reading a cleaning pipeline takes longer than
reading a conclusion.

The budget table is the practical output. At {1.0:.1f} hours the optimum inspects
access and the conclusion; at {3.5:.1f} it adds framing, exploration, features and
the model, and reaches {budgets[3.5][1]:.1%}.

Note what the optimum does at every budget: **it always includes the conclusion,
and it never includes cleaning until the budget is large.** That is the opposite of
how review is usually organised.

The policy comparison makes the cost of the usual organisation concrete. "Review
the model and conclusions" -- the standard practice -- reaches
{pol['review the model and conclusions'][0]:.1%} at {1.2:.1f} hours. Spreading
evenly reaches {pol['spread evenly (every other stage)'][0]:.1%} at {3.2:.1f}. The
optimum at {3.5:.1f} hours reaches {budgets[3.5][1]:.1%}.

The gaps are modest, which is worth saying honestly: the surface is fairly flat and
almost any review is much better than none. The comparison that is not modest is
the last table.

**Removing the automated checks costs about {28:.0f} points at every placement.**
A human inspecting the conclusion reaches {noauto['conclude'][0]:.1%} alongside
automated checks and {noauto['conclude'][1]:.1%} without them.

Human and automated verification are **complements, not substitutes**. The
automated checks do the volume; the human covers the stages where no automated
check exists. A team that has one and not the other is not at some intermediate
point on a trade-off -- it is missing half of a mechanism, and the half it has
cannot do the other's job.

Which is the practical summary of this listing. Build the automated checks
everywhere they are possible; spend the human on the stages where they are not; and
spend it late, where everything upstream is still visible.""")
```

The second listing prices the middle of the range of ways to collaborate.

```python {tier=A name=divide-by-gradeability}
"""The collaboration spectrum, which is the thing nobody evaluates.

cite:testini2025dsautomation's second finding is that data science automation is
evaluated at the extremes -- pure assistance or full autonomy -- and that the
intermediate regimes are neglected. This listing prices them.

Split any task into two parts, because the whole part has turned on the
distinction:

  judgement   what to ask, whether the answer follows, whether to act. No
              reference answer, so ch:aids-stack's ungradeable region.
  execution   the query, the transformation, the fit. Checkable.

Five ways to divide those between a person and an agent, and the right one depends
on which half is the bottleneck (eq:divide-by-gradeability).
"""
import numpy as np

rng = np.random.default_rng(4919)

M = 50000

# Quality on each half, by who does it.
HUMAN_JUDGE, AGENT_JUDGE = 0.86, 0.58
HUMAN_EXEC, AGENT_EXEC = 0.90, 0.83
# Hours each half costs the human when they do it, and when they review it.
H_JUDGE, H_EXEC = 1.1, 2.4
R_JUDGE, R_EXEC = 0.35, 0.55
# A human reviewing an agent's work catches this share of its errors.
REV_JUDGE, REV_EXEC = 0.70, 0.55
SPOT = 0.25             # share of work a spot-check regime actually inspects


def run(mode, m=M, judge_w=1.0, exec_w=1.0):
    """`judge_w` and `exec_w` scale how much each half matters for this task
    type. Returns (quality, human hours)."""
    def q(base, weight):
        return 1.0 - (1.0 - base) * weight

    if mode == "human only":
        j, e = q(HUMAN_JUDGE, judge_w), q(HUMAN_EXEC, exec_w)
        hrs = H_JUDGE + H_EXEC
    elif mode == "human judges, agent executes":
        j = q(HUMAN_JUDGE, judge_w)
        base = q(AGENT_EXEC, exec_w)
        e = 1 - (1 - base) * (1 - REV_EXEC)
        hrs = H_JUDGE + R_EXEC
    elif mode == "agent proposes, human judges":
        base = q(AGENT_JUDGE, judge_w)
        j = 1 - (1 - base) * (1 - REV_JUDGE)
        e = q(AGENT_EXEC, exec_w)
        hrs = R_JUDGE + R_EXEC
    elif mode == "agent does all, human spot-checks":
        bj, be = q(AGENT_JUDGE, judge_w), q(AGENT_EXEC, exec_w)
        j = 1 - (1 - bj) * (1 - SPOT * REV_JUDGE)
        e = 1 - (1 - be) * (1 - SPOT * REV_EXEC)
        hrs = SPOT * (R_JUDGE + R_EXEC)
    elif mode == "fully autonomous":
        j, e = q(AGENT_JUDGE, judge_w), q(AGENT_EXEC, exec_w)
        hrs = 0.0
    else:
        raise ValueError(mode)
    ok = (rng.random(m) < j) & (rng.random(m) < e)
    return float(ok.mean()), hrs


MODES = ["human only", "human judges, agent executes",
         "agent proposes, human judges", "agent does all, human spot-checks",
         "fully autonomous"]

print(f"{M:,} tasks. Judgement is ungradeable and execution is checkable;")
print("an agent is much weaker at the first and nearly as good at the second.")
print()
print(f"{'':>36}{'judgement':>12}{'execution':>12}")
print("-" * 60)
print(f"{'human':>36}{HUMAN_JUDGE:>12.0%}{HUMAN_EXEC:>12.0%}")
print(f"{'agent':>36}{AGENT_JUDGE:>12.0%}{AGENT_EXEC:>12.0%}")

print()
print()
print("The five modes on a balanced task.")
print()
print(f"{'mode':>36}{'quality':>10}{'human hours':>14}{'per hour':>11}")
print("-" * 71)
tab = {}
for mode in MODES:
    r = run(mode)
    tab[mode] = r
    per = r[0] / r[1] if r[1] else float("inf")
    cell = "--" if r[1] == 0 else f"{per:.3f}"
    print(f"{mode:>36}{r[0]:>10.1%}{r[1]:>14.1f}{cell:>11}")

print()
print()
print("Now vary where the difficulty is. `judgement weight` high means the task")
print("turns on deciding what to ask and whether the answer follows.")
print()
print(f"{'mode':>36}" + "".join(f"{lbl:>13}" for lbl in
                                ("exec-heavy", "balanced", "judge-heavy")))
print("-" * 75)
prof = {}
for mode in MODES:
    row = (run(mode, judge_w=0.4, exec_w=1.6)[0],
           run(mode)[0],
           run(mode, judge_w=1.6, exec_w=0.4)[0])
    prof[mode] = row
    print(f"{mode:>36}" + "".join(f"{v:>13.1%}" for v in row))

print()
print()
print("The best mode in each regime, and the best mode per human hour.")
print()
labels = ("exec-heavy", "balanced", "judge-heavy")
print(f"{'task profile':>16}{'best quality':>36}{'best per hour':>36}")
print("-" * 88)
best = {}
for i, lbl in enumerate(labels):
    bq = max(MODES, key=lambda mo: prof[mo][i])
    bp = max([mo for mo in MODES if tab[mo][1] > 0],
             key=lambda mo: prof[mo][i] / tab[mo][1])
    best[lbl] = (bq, bp)
    print(f"{lbl:>16}{bq:>36}{bp:>36}")

print()
print()
print("What each mode costs the human, which is the axis the extremes are")
print("chosen on and the middle is not evaluated on.")
print()
print(f"{'mode':>36}{'hours':>8}{'vs human only':>16}{'quality kept':>15}")
print("-" * 75)
h0, q0 = tab["human only"][1], tab["human only"][0]
for mode in MODES:
    r = tab[mode]
    print(f"{mode:>36}{r[1]:>8.1f}{r[1] / h0:>16.0%}{r[0] / q0:>15.0%}")

print()
print()
print("And the frontier: quality achievable per human hour spent, which is the")
print("comparison cite:testini2025dsautomation says nobody runs.")
print()
print(f"{'human hours':>13}{'best available mode':>36}{'quality':>10}")
print("-" * 61)
fr = {}
for cap in (0.0, 0.3, 1.0, 1.7, 3.5):
    avail = [mo for mo in MODES if tab[mo][1] <= cap + 1e-9]
    if not avail:
        continue
    b = max(avail, key=lambda mo: tab[mo][0])
    fr[cap] = (b, tab[b][0])
    print(f"{cap:>13.1f}{b:>36}{tab[b][0]:>10.1%}")

print(f"""
The first table's second row is the result.

**"Human judges, agent executes" reaches {tab['human judges, agent executes'][0]:.1%}
against a human doing everything at {tab['human only'][0]:.1%} -- higher quality,
at {tab['human judges, agent executes'][1] / tab['human only'][1]:.0%} of the human
hours.** It is not a trade-off. It is better on both axes, because the agent's
execution is nearly as good as a person's and a person reviewing it adds a second
check the solo human never had.

Fully autonomous reaches {tab['fully autonomous'][0]:.1%}, which is
{tab['fully autonomous'][0] / tab['human only'][0]:.0%} of the human-only quality
for none of the hours. Whether that is a good trade depends entirely on what a
wrong answer costs, and it is the only mode in the table where that question has to
be asked.

The profile table shows how the middle modes shift, and contains something the
listing was not built to show.

On a judgement-heavy task, "agent proposes, human judges" reaches
{prof['agent proposes, human judges'][2]:.1%} against a human doing everything at
{prof['human only'][2]:.1%} -- **a tie**, at
{tab['agent proposes, human judges'][1] / tab['human only'][1]:.0%} of the hours.

That is surprising and the mechanism is worth stating: a reviewed agent proposal
gets TWO passes at the judgement -- the agent's and the reviewer's -- where a solo
human gets one. When the task is hard enough that the human's own judgement is
fallible, the second pass compensates for the agent's weakness. **Delegating
judgement and reviewing it is not obviously worse than making the judgement
yourself**, once you account for the review being an additional check rather than a
substituted one.

The cost table is the one that should change how these systems are evaluated. Every
interior mode keeps most of the quality for a fraction of the hours:
{tab['agent proposes, human judges'][0] / tab['human only'][0]:.0%} of quality at
{tab['agent proposes, human judges'][1] / tab['human only'][1]:.0%} of the cost, and
{tab['agent does all, human spot-checks'][0] / tab['human only'][0]:.0%} at
{tab['agent does all, human spot-checks'][1] / tab['human only'][1]:.0%}.

And the frontier table is cite:testini2025dsautomation's point made arithmetic. At
every budget between zero and {1.7:.1f} hours, **the best available mode is an
intermediate one** -- spot-checking at {0.3:.1f} hours, agent-proposes at
{1.0:.1f}, human-judges-agent-executes at {1.7:.1f}. The two modes the literature
evaluates, full autonomy and pure assistance, are the frontier only at the two
extremes of the budget axis.

So the field measures the two points nobody should operate at, and the useful
region is unmeasured (eq:divide-by-gradeability).

One honest caveat on the "best per hour" column, which picks spot-checking
everywhere: a ratio with a near-zero denominator will do that, and it is not a
recommendation. The frontier table is the right way to read this -- pick your
budget, then pick the mode -- and per-hour ratios are only meaningful between modes
of comparable cost.

The rule that falls out is the part's, restated at the level of a working
arrangement. **Give the agent the half with a verifier and keep the half without
one** -- and where you must delegate the ungradeable half, review it rather than
sampling it, because a review is a second judgement and a sample is a smaller
first one.""")
```

## 9. Practical Example

The first listing gives each stage an error rate, an automated detection rate taken
from {{ch:aids-stack}}, and a human detection rate:

```
               stage   error  automated   human   hours  only human?
--------------------------------------------------------------------
  frame the question     14%         2%     72%     0.6          yes
               clean     20%        45%     66%     1.1
             explore     13%        15%     58%     0.9          yes
               model      8%        80%     55%     0.5
            conclude     13%        10%     75%     0.7          yes

   automated checks only: 68.2% correct
   no checks at all:      37.3% correct
```

Note the two bottom lines. Automated checks alone get 68.2% of analyses right. With
no checks at all, only 37.3% are right.

One human inspection, placed at each stage in turn:

```
      human inspects   correct     gain   hours   gain/hour
-----------------------------------------------------------
  frame the question     70.4%    +2.2%     0.6       0.037
               clean     71.5%    +3.3%     1.1       0.030
             explore     72.4%    +4.2%     0.9       0.047
               model     71.5%    +3.3%     0.5       0.065
            conclude     78.0%    +9.8%     0.7       0.139
```

**The conclusion is worth more than double the next best per hour, and cleaning —
the highest error rate in the table — ranks last** ({{eq:humans-go-where-nothing-else-is}}).
Neither error rate nor share of time predicts the ranking. What predicts it is weak
automated detection multiplied by the errors built up from earlier stages.

The best allocations at different budgets:

```
   hours  stages                                best placement   correct
------------------------------------------------------------------------
     1.0       2                              access, conclude     79.1%
     2.0       3                      feature, model, conclude     84.7%
     3.5       5    frame, explore, feature, model, conclude       88.8%
```

The conclusion is in every best plan. Cleaning only comes in at large budgets.

Compared with what teams really do:

```
                            policy   correct   hours
----------------------------------------------------
  review the model and conclusions     80.9%     1.2
              review the data work     72.5%     1.4
      review the final report only     78.2%     0.7
        the optimum at this budget     88.8%     3.5
```

Reviewing "the data work", which is what many teams do, gives 72.5% for 1.4 hours.
Reviewing only the final report gives 78.2% for just 0.7 hours. In plain words: less
time, spent in the right place, beats more time spent in the wrong one.

And the comparison that matters most:

```
      human inspects  with automation   without   difference
------------------------------------------------------------
  frame the question            69.9%     40.9%        28.9%
            conclude            78.1%     49.5%        28.6%
```

**Removing the automated checks costs about $28$ points at every placement**
({{eq:human-and-automated-are-complements}}). They are complements that cover
separate stages, not substitutes on a dial.

The second listing prices five ways of working together:

```
                                mode   quality   human hours   per hour
-----------------------------------------------------------------------
                          human only     77.2%           3.5      0.221
        human judges, agent executes     79.4%           1.7      0.481
        agent proposes, human judges     72.4%           0.9      0.804
   agent does all, human spot-checks     55.8%           0.2      2.480
                    fully autonomous     48.7%           0.0         --
```

**"Human judges, agent executes" beats a human doing everything — $79.4\%$ against
$77.2\%$ — at $47\%$ of the hours** ({{eq:divide-by-gradeability}}). That is not a
trade-off. It is better on both counts, because reviewing execution gives the work
two passes, where doing it alone gives one.

On tasks heavy in judgement:

```
                                mode   exec-heavy     balanced  judge-heavy
---------------------------------------------------------------------------
                          human only        79.2%        77.3%        74.4%
        human judges, agent executes        83.1%        79.1%        75.3%
        agent proposes, human judges        69.1%        72.3%        74.4%
                    fully autonomous        60.4%        48.3%        30.7%
```

"Agent proposes, human judges" **ties** a human working alone on judgement-heavy
tasks: both reach 74.4%. And it does so at a quarter of the hours. The reason is that
a reviewed proposal gets two judgements, while a solo human gives one
({{eq:review-beats-sampling}}).

And the frontier:

```
  human hours                 best available mode   quality
-------------------------------------------------------------
          0.0                    fully autonomous     48.7%
          0.3   agent does all, human spot-checks     55.8%
          1.0        agent proposes, human judges     72.4%
          1.7        human judges, agent executes     79.4%
```

**Every budget between the extremes is best served by an in-between mode**
({{eq:the-middle-is-the-frontier}}). The two modes that research usually measures are
the best choice only at the very ends of the budget range. That is the gap named by
{{cite:testini2025dsautomation}}, turned into arithmetic.

## 10. Production Considerations

Put the human on the conclusion first. It is the best single placement by more than
a factor of two, and it does not require reading code.

Ask four questions of a conclusion. Does it follow? What would change it? Is the
effect worth acting on? What was the denominator?

Put the human on the framing too. Give it more weight than any per-stage model
suggests, because a badly framed question wastes every stage.

Stop reviewing cleaning code. It has a high error rate, partial automated coverage,
and it is slow to read.

Build the automated checks whatever your human budget is. They cover the stages the
human will never reach. And the tighter the human budget, the more they matter.

Keep the judgement and hand off the execution. It gives better quality, and costs
fewer hours, than doing both yourself.

Where you must hand off judgement, **review it rather than sampling it.** A review is
a second judgement. A sample is just a smaller first one.

Keep output volume below what you can review. Do not review a shrinking slice of a
growing pile.

And measure your own detection rates before you adopt this chapter's ranking.

## 11. Common Mistakes

**Placing review by error rate.** The stage with the most errors ranked last.

**Treating human and automated checks as alternatives.** They cover separate
stages.

**Reviewing pipelines instead of conclusions.** More expensive, and tells you less.

**Using a second model at the ungradeable stages.** It is correlated exactly where
you need independence.

**Spot-checking instead of reviewing.** The second pass is weakened by the sampling
rate.

**Growing review with output volume.** The share reviewed falls and the filter stops
working.

**Working at the extremes.** The middle of the frontier is all in-between modes.

## 12. Failure Modes

*Correct analysis, wrong conclusion.* The failure the conclusion check exists for.
Nothing automated even tries to catch it.

*Well-framed wrong question.* An analysis that is flawless and answers something
nobody needed.

*Review theatre.* A review step that produces an *audit trail* (a record that review
happened) but, because of habituation, catches little.

*Automation-only pipeline.* Strong checks at the gradeable stages, nothing at the
others, and a dashboard that looks clean.

*Human-only pipeline.* A person slowly doing a compiler's job, with the high-volume
stages left uncovered.

*Capability erosion.* A team that reviews instead of doing slowly loses, over years,
the judgement the whole arrangement depends on.

## 13. Alternatives

**Automate the verifier, not the work.** {{eq:check-strong-build-weak}} from
{{ch:aids-stack}} says the biggest return is a new verifier at a weak stage. That
turns human review into automated coverage, for good.

**Consequence-gated review.** This is the placement result from
{{ch:as-long-running}}. Review only analyses whose decisions are large or cannot be
undone. That is a different axis from stage placement, and the two combine.

**Post-hoc outcome tracking.** Grade analyses by whether the decisions made from them
turned out well. It is a slow, noisy verifier for stages that have none. It is also
the only one that reaches the framing question.

**Paired working.** A human and an agent work on the same analysis at the same time,
rather than one after the other. The listing does not model this, but practitioners
report good results.

**Doing fewer analyses.** The unfashionable option. It is the right one when review
capacity is the limit.

## 14. Evaluation

Measure your automated detection rate at each stage by planting known errors. Every
recommendation here depends on those rates, and almost nobody has them.

Measure your human detection rates the same way. Expect them to vary less across
stages than the automated ones. That flatness is what makes the right allocation
hard to guess.

For analyses later found to be wrong, record which stage the error started in. That
is the ground truth, and you can recover it from your records.

Report human hours per analysis next to quality, so the frontier becomes visible.

Measure catch rate against review volume, to find your own habituation curve.

And run the comparison that this chapter's second listing models: the same analyses
done in two ways of working together. {{cite:testini2025dsautomation}} says almost
nobody has done this.

## 15. Advanced Concepts

**Verifiers for framing.** The part's largest open problem: a checkable test of
whether a question fits the decision it serves. {{maturity:RESEARCH FRONTIER}}.

**Outcome-linked analysis grading.** Linking each analysis to the decisions it
informed and to how those decisions turned out. That would give a delayed verifier
for every ungradeable stage. {{maturity:EMERGING}}.

**Adaptive review allocation.** Placing the human check based on features of the
analysis itself, rather than a fixed policy. It is cheap to build once you have
per-stage error estimates, and nobody does it.

**Modelling capability erosion.** This is the gap admitted in
{{sec:7-internal-mechanics}}: what a review-only setup does to a team's judgement
over years. No evaluation in this field currently looks that far ahead.

## 16. Connection to Previous Chapters

The per-stage detection rates from {{ch:aids-stack}} are this chapter's inputs. Its
check-strong-build-weak rule comes back as the strongest option in
{{sec:13-alternatives}}: build the verifier, rather than staffing the gap forever.

{{ch:aids-agentic-eda}} and {{ch:aids-automl}} supply the denominator question. In
{{sec:7-internal-mechanics}} it becomes one of the four things to ask of a
conclusion.

The correlation result from {{ch:aids-autonomous}} is why a second model cannot take
the human's place at the ungradeable stages.

The placement-beats-frequency result from {{ch:as-long-running}} is this chapter at
a different scale. Its consequence gate combines with this chapter's stage placement.

Habituation from {{ch:ag-termination}} limits every recommendation here.

Next: {{part:21}} leaves analysis behind and turns to the systems that serve models
to users.

## 17. Exercises

1. Put your own detection rates into the first listing and work out the best
   allocation again. Does the conclusion still win?

2. Add a cost multiplier for framing errors, since they waste every later stage. See
   how far up the ranking framing moves.

3. Model habituation directly in the first listing. Find the review volume at which
   the best plan changes.

4. Add a paired-working mode to the second listing. Price it against
   human-judges-agent-executes.

5. Model capability erosion: reviewer detection rates that fall with each year spent
   reviewing instead of doing. After how many years does the arrangement stop paying?

6. Combine consequence gating with stage placement. Check whether the two effects
   simply add up.

## 18. Interview Questions

1. You have one analyst-day a week to review automated analyses. Where does it go?

2. Your cleaning stage has the highest error rate. Should you review it?

3. Is human review a substitute for automated checks?

4. Which half of an analysis would you hand to an agent, and why that half?

5. Why is reviewing an agent's judgement not obviously worse than making the
   judgement yourself?

6. Why should you not use a second model as your reviewer at the framing stage?

## 19. Research Questions

1. Can anyone build a checkable test of whether a question fits its decision?

2. Would grading analyses by their outcomes give a usable verifier for the
   ungradeable stages? How long would you wait for the verdict?

3. How much do per-stage detection rates really vary between organisations?

4. What does a review-only setup do to analytical judgement over several years?

5. Is the redesign effect — questions asked because they became cheap — bigger than
   the speed-up effect this part measured?

## 20. Chapter Summary

With a fixed human review budget, the best single place to check an analysis
pipeline is the **conclusion**. It gives $+9.8$ points for $0.7$ hours, more than
double the next best. The worst place is **cleaning**, even though it has the highest
error rate in the table. Neither error rate nor share of time predicts the ranking.
Human value grows with **how weak the automated check is, multiplied by how much
error has built up** ({{eq:humans-go-where-nothing-else-is}}), and both peak at the
end.

Removing the automated checks costs about $28$ points wherever the human is placed.
**Human and automated checks are complements that cover separate stages**
({{eq:human-and-automated-are-complements}}). So the tighter the human budget, the
more the automated checks matter. A team with only one of the two is missing half
the system, not sitting at a point on a trade-off.

On how to arrange the work, {{cite:testini2025dsautomation}} found the field
measuring pure assistance and full autonomy and ignoring the middle. Split a task
into ungradeable judgement and checkable execution. Then **"human judges, agent
executes" reached $79.4\%$, against $77.2\%$ for a human doing everything, using
$47\%$ of the hours** ({{eq:divide-by-gradeability}}). It is better on both counts,
because reviewing gives the work two passes, where doing it alone gives one.

The same effect makes handing off judgement better than it sounds. "Agent proposes,
human judges" **tied** a solo human on judgement-heavy tasks, at a quarter of the
cost. A review is an extra judgement, not a replacement. That is also why **review
beats sampling**: a sample's second pass is weakened by the sampling rate
({{eq:review-beats-sampling}}).

And on the budget frontier, every point in the middle is best served by an
in-between mode ({{eq:the-middle-is-the-frontier}}). **The two modes that research
usually measures are the best choice only at the extremes.** So the region nobody
measures is the one worth working in.

Three things this part could not measure are worth taking away. One is the redesign
effect of questions that became cheap enough to ask. Another is what a review-only
setup does to a team's judgement over years. The last is the parameters themselves.
They are this book's estimates, and you should measure them for your own pipeline
before adopting the ranking.

## 21. Further Reading

{{cite:testini2025dsautomation}} is the paper this chapter answers. Its second and
third gaps — the range of ways to collaborate, and substitution versus redesign — are
the two most useful open problems in the area.

Read {{cite:chan2024mlebench}} for a careful human baseline. Almost every claim in
this part needs such a comparison, and almost none has one.

Read {{cite:huang2024dacode}} and {{cite:li2023bird}} for the end-to-end and
component-level numbers that set this part's expectations. Read
{{cite:lu2024aiscientist}} for the case where the oversight question stops being
about money and becomes about whether the output can be trusted at all.

Read {{ch:aids-stack}} for the verifier map this chapter allocates against, and
{{ch:as-long-running}} for the placement result this chapter works out again at a
different scale.
