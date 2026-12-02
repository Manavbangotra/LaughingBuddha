---
id: ev-framework
number: 219
part: XXV
tier: full
status: draft
requires: [rework-cost-is-set-by-detection-lateness, format-check-is-the-cheapest-gate,
           most-rag-failures-are-invisible-end-to-end, outcome-evaluation-credits-lucky-trajectories]
provides: [coverage-is-a-union-not-a-sum, optimal-portfolio-is-mostly-reference-free,
           gate-placement-is-set-by-cost-times-escape, a-flaky-gate-has-a-blocking-threshold]
citations: [ribeiro2020checklist, breck2017, card2020power, es2023ragas]
---
## 1. Learning Objectives

By the end of this chapter you will be able to:

- Compute the *coverage* of an evaluation portfolio — the share of failures your set of checks catches — as a union over overlapping instruments, not as a sum.
- Build the portfolio greedily, always adding the check with the best extra coverage per dollar, and read the resulting budget frontier (the curve of coverage against spending).
- Predict that the best portfolio is dominated by reference-free instruments — checks that need no "correct answer" — and explain why.
- Place each gate at the pipeline stage that minimises run cost plus escape cost, and explain why "as early as possible" is wrong for expensive checks.
- Compute the false-positive rate above which a gate should only warn (be *advisory*) rather than block.
- Add up a framework's gate hours and compare them with the period of the delivery loop.

## 2. Why This Matters

Every chapter in this part produced an *instrument* — a way of measuring some kind of failure. This chapter puts them together. And putting them together has its own arithmetic.

**Coverage is a union, not a sum.** Take nine instruments. If you add up how much each one covers on its own, you get **1.827**. Together they actually cover **0.956** ({{eq:coverage-is-a-union-not-a-sum}}). **The overlap is bigger than any single instrument's coverage.** That happens because the cheap instruments all point at the same easy-to-see failures.

If you build the portfolio greedily, it takes a predictable shape. At a budget of **250 per thousand
items**, it reaches **0.776** coverage. And **100% of that budget goes to instruments that
need no reference at all** ({{eq:optimal-portfolio-is-mostly-reference-free}}). The frozen
regression suite and the human spot-check are the two things most teams build first. Yet they do not
make the cut until much later. The last **0.180** of coverage costs **39×** what the
first 0.776 did.

Where you put each check is a separate problem with a different answer. A gate (a check that a change must pass) on every commit runs **140**
times per release. At the pre-deploy stage it runs **4** times. So the same instrument costs **35×** more
if you put it early. Meanwhile, the cost of a defect that slips past a stage — the *escape multiplier* — runs from **1.0** to **17.0**
({{eq:gate-placement-is-set-by-cost-times-escape}}). Cheap gates belong early and
expensive ones late. An instrument that costs 4,100 per run, placed on every commit, costs **574,000** per release.

A gate should block a change only while its false-positive rate (how often it wrongly flags a good change) is below its own threshold. That threshold is
**14.9%** for the judge ensemble, **50.7%** for a schema check and **10.1%** for a human
spot-check ({{eq:a-flaky-gate-has-a-blocking-threshold}}).

Finally, the total. The gates take **322 gate hours per release**, against the 847-hour delivery period from {{ch:ops-lifecycle}}. That is **38%** of the loop.

## 3. Prerequisites

You will lean on a few results from earlier chapters. Here is what each one says.

{{eq:rework-cost-is-set-by-detection-lateness}} from {{ch:ops-lifecycle}} supplies the escape
multipliers: the later you catch a defect, the more it costs to fix. That chapter also added a correction: shorten the return trip, rather than blindly trying to detect everything earlier. {{sec:9-practical-example}}'s placement result reaches the same correction, starting from cost.

{{eq:format-check-is-the-cheapest-gate}} from {{ch:ops-prompt-versioning}} is the first row of
this chapter's greedy build. It reaches the same conclusion by a different route.

{{eq:most-rag-failures-are-invisible-end-to-end}} from {{ch:ev-rag}} and
{{eq:outcome-evaluation-credits-lucky-trajectories}} from {{ch:ev-agents}} are the two
strongest arguments for a portfolio instead of a single score. A single verdict cannot tell apart
failures that need different fixes.

{{cite:breck2017}}'s readiness rubric (a scored checklist for whether a machine-learning system is ready for production) is the closest earlier work to a checklist like this one. {{cite:ribeiro2020checklist}}'s behavioural testing is where the invariant style of check comes from.

## 4. Intuitive Explanation

By this point in the part, you have nine instruments on the table:

- Schema and format checks — is the output shaped correctly?
- Invariant suites — rule checks that need no reference answer.
- Execution and test grading — run the code or the tests and see if they pass.
- Faithfulness judges — does the answer stick to its sources?
- Utilisation probes — did the model actually use the context it was given?
- Judge ensembles run in both orders — several AI judges, with the order of the options swapped to cancel position bias.
- Frozen regression suites — a fixed set of test cases kept from the past.
- Sufficiency annotation — people label whether the retrieved material was enough to answer.
- Human spot-checks — people read a sample of outputs.

The question is: which ones should you build, in what order, and where should you put them?

The first mistake is an arithmetic one. Each instrument covers some share of failures. Add them up and you get 1.827 — more than all the failures that exist. Coverage is a *union*. A failure caught by two instruments is still only caught once.

That would just be pedantic, except that the overlap is huge. The nine together cover 0.956. So **the overlap is bigger than any single instrument's coverage.** And the overlap is not spread out at random. The cheap instruments all point at the same easy failures: malformed output, invalid tool arguments, obvious regressions. The expensive ones point at everything, including those easy failures. So the extra value of adding an instrument depends entirely on what you already have. The order you build in matters more than which ones you pick.

An analogy: hiring a second, third and fourth security guard to watch the same front door adds almost nothing. Hiring one to watch the back door adds a lot.

Build greedily: at each step, add the instrument with the best extra coverage per dollar. The order comes out like this. Schema and format check first, at 363 points of coverage per thousand
dollars. Execution grading second. Faithfulness judge third. Invariant suite fourth.
Utilisation probe fifth. Judge ensemble sixth. Then, far behind: the frozen regression suite,
the human spot-check and sufficiency annotation.

Two things about that order are worth thinking about.

**At any realistic budget, the best portfolio is entirely reference-free.** At 250 per
thousand items, every instrument chosen — schema check, execution grading, faithfulness
judge, invariant suite, utilisation probe, judge ensemble — needs no ground-truth answer, no
reference trajectory and no labelled set of relevant documents. That is not an accident.
{{ch:ev-why-hard}} escaped the reference-sampling problem by stating a predicate (a yes/no rule)
instead of writing out an answer. A predicate is cheap for exactly the same reason it is sound: it
needs nothing from outside.

**And the things teams build first come last.** A frozen regression suite is what evaluation
looks like inside a codebase, so it gets built. A human review process is what quality looks
like inside an organisation, so it gets built. Neither is wrong. But both sit late in the
order. A team that builds them first spends most of its budget before it touches the
instruments with the best returns.

The budget frontier has the same shape in every evaluation programme. At 250 per thousand items,
coverage is 0.776. At 9,000 — thirty-six times the budget — it is 0.956. **The last 0.180 of
coverage costs 39× what the first 0.776 did.** It is worth knowing that before the argument
about evaluation budget starts, not halfway through it. The framework is cheap. The last tenth is
not.

What stays uncovered at a realistic budget is telling. The largest leftover failure class is
retrieval insufficiency — the system fetched material that was not enough to answer. Catching it needs sufficiency annotation at 4,800 per thousand. The next
two are facts that are wrong but well formed, and answers with the wrong level of specificity. Those need a human spot-check at
3,400.

That is the argument for buying a *slice* of the expensive instruments instead of skipping
them. A few hundred annotated queries a quarter blocks nothing. But it measures the blind
spot of everything else. A portfolio without them has an *unmeasured* leftover, not a small
one. The difference between those two situations is the whole reason to keep the table.

That covers what to build. Where to put it is a separate problem with a separate answer.

An instrument at the commit stage runs on every commit — 140 times per release here. The same
instrument at pre-deploy runs four times. So it costs 35× more early. Meanwhile, a defect that
escapes past the commit stage costs the base amount. One that escapes past canary (a small trial release to a few users) costs 7.8× base. One that
reaches production costs 17×. That is the return-trip result of {{ch:ops-lifecycle}}, turned into gate
form.

Gate placement minimises the combination of those two costs, and the answer is not "as early as
possible". A schema check at 0.9 per run costs 126 per release on every commit. That is
obviously worth it. A human spot-check at 4,100 per run costs 574,000 per release on every commit.
That is more than every defect it would ever catch. It belongs at pre-deploy.

**Cheap gates want to be early, and expensive gates want to be late.** This corrects
how "shift left" — the slogan "test earlier" — is usually applied. The principle is right. But the usual implementation —
move every check earlier — is wrong for any check whose cost per run is not tiny.
{{ch:ops-lifecycle}} made the same correction from the other side, and the two arguments meet
here.

Run the full pipeline with each gate at its cheapest stage. It catches 2.906 of 3.1
defects, for 31,990 in run cost and 7,926 in escapes. That is 39,916 per release, against 126,480 with
no gates at all.

Then there is the reason gates get switched off. It is usually not that they fail to catch things.

A gate with false positives blocks good changes. Each block costs an investigation, a
rerun and a delay. The judge ensemble catches 0.300 defects per release at the pull-request stage. That is
worth 10,872 compared with letting those defects reach production. At a 5% false-positive rate, it blocks
1.30 good changes, costing 3,640. Still worth it. At 20%, it blocks 5.20 good changes, costing 14,560, and the net
value turns negative.

The break-even point is 14.9%. Above it, the gate costs more in blocked good changes than it saves
in caught defects. So it should warn (be advisory) rather than block.

That gives a better policy than the usual one. Normally gates block or warn based on their
*category*: tests block, lint (style checks) warns, quality metrics warn. The rule here is the same for every gate, and it is
computed: **a gate blocks if its false-positive rate is below its own threshold.** The
threshold depends on what the gate catches and what a block costs. A schema check may block with a false-positive rate of up
to 50.7%. A human spot-check only up to 10.1%.

Finally, the constraint that overrides both of these, and the one this part ends on.

Add up the gate hours. For each gate, multiply how long it takes by how often it runs at its stage. The total is 322 hours per
release. Compare that with the 847-hour loop period in {{ch:ops-lifecycle}}, of which only 156 hours was actual work.

The evaluation framework takes up 38% of the loop's duration, and almost all of that is waiting. Every gate
in it is justified on its own by the tables above. But the total is a budget decision that nobody
made.

## 5. Formal Explanation

**Coverage as a union.** Suppose there are failure classes $c$ with share $w_c$, and instruments $i$ with
detection probability $d_{ic}$ for each class. The coverage of a set $S$ of instruments is

$$C(S) = \sum_c w_c \left[1 - \prod_{i \in S} (1 - d_{ic})\right].$$

In plain words: for each class, work out the chance that *every* chosen instrument misses it, subtract from one to get the chance that at least one catches it, weight by the class's share, and add up.

This is monotone and submodular in $S$. *Monotone* means adding an instrument never lowers coverage. *Submodular* means adding an instrument to a larger set gains no more
than adding it to a smaller one — diminishing returns. Submodularity is what makes the greedy build near-optimal.
It guarantees the greedy solution gets within $1 - 1/e$ (about 63%) of the best possible subset of the same size.
It is also what makes adding coverages together meaningless.

**The greedy order.** At each step, choose $\arg\max_i [C(S \cup \{i\}) - C(S)] / k_i$ for
cost $k_i$. In plain words: pick the instrument whose extra coverage divided by its cost is largest. The $d_{ic}$ for cheap instruments concentrate on a few classes with high
$d$, while expensive instruments spread a moderate $d$ across many classes. So the greedy order roughly follows
cost — but not exactly. The exceptions are where the interesting choices are.

**Placement.** Take gate $g$ at stage $s$, with cost per run $k_g$, runs per release $n_s$,
detection rate $d_g$ and escape multiplier $m_s$. The cost per release is

$$L(g, s) = k_g n_s + D(1 - d_g)\, \beta\, m_s,$$

where $D$ is the number of defects per release and $\beta$ is the base cost of a defect. Along the pipeline, $n_s$ falls and
$m_s$ rises. So $L$ is the sum of a falling term and a rising term, and it
has a minimum somewhere in the middle. Where that minimum sits depends on $k_g$: a large $k_g$ pushes it
later.

**The blocking threshold.** A gate at stage $s$ that catches $q_g$ defects is worth
$q_g \beta (m_{\text{prod}} - m_s)$ — the cost those defects would have caused in production, minus what they cost here. At false-positive rate $\phi$ over $N$ changes, it costs
$N \phi \gamma$, where $\gamma$ is the cost of one block. Blocking is worth it exactly when

$$\phi < \phi^\star_g = \frac{q_g \beta (m_{\text{prod}} - m_s)}{N \gamma},$$

This is a quantity for each gate, not for each category of gate.

**Loop occupancy.** Total gate hours are $\sum_g \ell_g n_{s(g)}$, where $\ell_g$ is each gate's latency (how long it takes). This
competes with the period from {{ch:ops-lifecycle}}, not with the evaluation budget. It
is the constraint that bites first, and the one with no line in any budget.

## 6. Mathematical Foundation

Coverage as a submodular union:

$$C(S) = \sum_c w_c\left[1 - \prod_{i \in S}(1 - d_{ic})\right] \;\le\; \sum_{i \in S} C(\{i\})$$ (eq:coverage-is-a-union-not-a-sum)

Individual coverages that add up to **1.827** give a union of **0.956**.

What the greedy portfolio is made of:

$$S^\star(B) = \text{greedy}\left(\max_i \frac{\Delta C_i}{k_i}\right), \qquad \frac{\sum_{i \in S^\star} k_i \mathbf{1}[\text{reference-free}]}{\sum_{i \in S^\star} k_i} = 100\% \ \text{at}\ B = 250$$ (eq:optimal-portfolio-is-mostly-reference-free)

with $C(S^\star) = 0.776$, and the remaining $0.180$ costing $39\times$ as much.

Placement as the sum of a rising and a falling term:

$$L(g,s) = k_g n_s + D(1-d_g)\beta m_s, \qquad s^\star(g) = \arg\min_s L(g,s), \qquad \frac{\partial s^\star}{\partial k_g} > 0$$ (eq:gate-placement-is-set-by-cost-times-escape)

At $k_g = 0.9$, the best stage is `every commit`. At $k_g = 4100$, it is `pre-deploy`. There, the same gate on every
commit would cost **574,000**.

And the blocking rule:

$$\phi^\star_g = \frac{q_g \beta (m_{\text{prod}} - m_{s(g)})}{N\gamma}$$ (eq:a-flaky-gate-has-a-blocking-threshold)

The threshold is **50.7%** for a schema check, **14.9%** for a judge ensemble and **10.1%** for a human
spot-check.

## 7. Internal Mechanics

Why do instruments overlap so much? Because people build instruments against failures they have already seen. And the failures everybody has already seen are the same ones. Malformed output is the first failure any system produces, so every instrument's author made sure to catch it. The failures with low coverage — retrieval insufficiency, wrong
specificity, trajectories that are unsound but end up correct — are hard to notice. So nothing was built for them, so they stay hard to notice. **The coverage pattern is a
record of what was easy to observe**, not of what matters.

That is also why the greedy order roughly follows cost, and why the exceptions tell you something. The
utilisation probe is expensive per unit of coverage, yet it comes in fifth. That is because it is the only
instrument that sees its class of failure at all. The frozen regression suite is cheaper, yet it comes in
seventh. That is because execution grading has already caught most of its class. **An instrument's
value is set by what it sees that nothing else sees. You cannot tell that from the instrument's own
documentation.**

The placement result has a mechanism worth stating carefully, because it is easy to state
wrongly. The claim is not that early gates are bad. Early gates are excellent when they are
cheap. The claim is that people usually forget the *run count* multiplier. A team asking
"where should this check go?" thinks about the escape cost, which favours early. It does
not multiply by the number of runs, which favours late. The two terms are about the same size, and
only one of them is obvious.

There is a knock-on effect on the flakiness threshold that explains a common pattern in organisations. A gate's threshold depends on how many defects it catches at its stage. That
depends on what earlier gates have already removed. So **adding an early gate lowers the
blocking threshold of every later gate.** The later gate now catches fewer defects, while
its false positives stay the same. A pipeline that grows over time therefore collects
gates that were justified when they were added and are not any more. Nothing re-checks them.
That is the mechanism behind the familiar CI pipeline (the automated checks run on every change) full of checks nobody
trusts.

Finally, the loop-occupancy result. Gate hours compete with the delivery period, not
with the evaluation budget. And the two are controlled by different people. The budget belongs to
whoever approves spending. The period belongs to whoever complains that shipping is slow. Because no
single decision divides up the period, gates pile up until someone notices the loop is slow
and starts removing them. Usually they remove the newest ones, not the least valuable ones.
The finding of {{ch:ops-lifecycle}} that **waiting is invisible because nobody is doing anything**
applies here with full force. The 322 hours are real. They are on nobody's report. And the
first sign of them is a complaint.

## 8. Implementation

The first listing selects the portfolio.

```python {tier=A name=coverage-is-a-union-not-a-sum}
"""An evaluation framework is a portfolio of instruments, and coverage is a union.

Every chapter in this part produced an instrument and a failure class it sees. Put them
together and the temptation is to add up coverages, which is wrong twice: instruments
overlap, so the total is a union rather than a sum, and the overlaps are not small because
the cheap instruments all look at the same easy failures
(eq:coverage-is-a-union-not-a-sum).

Selected greedily against cost, the resulting portfolio has a shape worth predicting in
advance: it is dominated by reference-free checks, human evaluation appears as a small
calibration slice, and the benchmark suite -- the thing most teams build first -- does not
make the cut until late (eq:optimal-portfolio-is-mostly-reference-free).
"""
# (failure class, share of production defects)
CLASSES = [
    ("malformed or invalid output",   0.11),
    ("wrong fact, well formed",       0.19),
    ("unsupported claim",             0.14),
    ("retrieval insufficient",        0.13),
    ("wrong tool arguments",          0.09),
    ("unsound but correct outcome",   0.07),
    ("regression on a known case",    0.12),
    ("wrong specificity or length",   0.08),
    ("policy or safety violation",    0.07),
]
shares = dict(CLASSES)

# instrument -> (cost per 1000 items, latency hours, {class: detection prob})
INSTRUMENTS = {
    "schema and format check": (0.4, 0.05, {
        "malformed or invalid output": 0.96, "wrong tool arguments": 0.44}),
    "invariant suite": (31.0, 0.3, {
        "wrong tool arguments": 0.71, "unsound but correct outcome": 0.78,
        "policy or safety violation": 0.42, "malformed or invalid output": 0.35}),
    "execution / test grading": (12.0, 0.6, {
        "wrong fact, well formed": 0.34, "unsound but correct outcome": 0.29,
        "regression on a known case": 0.88}),
    "faithfulness judge": (21.0, 0.4, {
        "unsupported claim": 0.81, "wrong fact, well formed": 0.28}),
    "utilisation probe": (38.0, 0.4, {
        "retrieval insufficient": 0.36, "wrong fact, well formed": 0.22}),
    "judge ensemble, both orders": (114.0, 0.9, {
        "wrong fact, well formed": 0.52, "wrong specificity or length": 0.61,
        "unsupported claim": 0.44, "policy or safety violation": 0.55}),
    "frozen regression suite": (46.0, 0.5, {
        "regression on a known case": 0.94, "wrong fact, well formed": 0.19}),
    "sufficiency annotation": (4800.0, 30.0, {
        "retrieval insufficient": 0.93, "wrong fact, well formed": 0.24}),
    "human spot-check": (3400.0, 26.0, {
        "wrong fact, well formed": 0.78, "wrong specificity or length": 0.83,
        "unsupported claim": 0.71, "policy or safety violation": 0.80,
        "unsound but correct outcome": 0.51, "retrieval insufficient": 0.62}),
}


def coverage(chosen):
    """Weighted share of defects detected by at least one chosen instrument."""
    tot = 0.0
    per = {}
    for cls, sh in CLASSES:
        miss = 1.0
        for name in chosen:
            miss *= (1.0 - INSTRUMENTS[name][2].get(cls, 0.0))
        per[cls] = 1.0 - miss
        tot += sh * (1.0 - miss)
    return tot, per


print("Nine failure classes. What each instrument sees, and what it costs.")
print()
print(f"{'instrument':>30}{'cost/1000':>12}{'latency h':>12}"
      f"{'classes':>10}{'alone covers':>15}")
print("-" * 79)
for name, (c, lat, d) in INSTRUMENTS.items():
    cov, _ = coverage([name])
    print(f"{name:>30}{c:>12,.1f}{lat:>12.2f}{len(d):>10}{cov:>15.3f}")

print()
print(f"sum of individual coverages: "
      f"{sum(coverage([n])[0] for n in INSTRUMENTS):.3f}")
print(f"coverage of all nine together: {coverage(list(INSTRUMENTS))[0]:.3f}")
print("the difference is overlap")

print()
print()
print("Greedy build: add the instrument with the best marginal coverage per")
print("dollar, one at a time.")
print()
print(f"{'add':>30}{'marginal cover':>17}{'cost/1000':>12}"
      f"{'per 1000 dollars':>19}{'total cover':>14}{'total cost':>13}")
print("-" * 105)
chosen = []
spent = 0.0
order = []
while len(chosen) < len(INSTRUMENTS):
    cur, _ = coverage(chosen)
    best, best_ratio, best_gain = None, -1.0, 0.0
    for name in INSTRUMENTS:
        if name in chosen:
            continue
        gain = coverage(chosen + [name])[0] - cur
        ratio = gain / INSTRUMENTS[name][0]
        if ratio > best_ratio:
            best, best_ratio, best_gain = name, ratio, gain
    chosen.append(best)
    spent += INSTRUMENTS[best][0]
    tot, _ = coverage(chosen)
    order.append((best, best_gain, INSTRUMENTS[best][0], best_ratio, tot, spent))
    print(f"{best:>30}{best_gain:>17.4f}{INSTRUMENTS[best][0]:>12,.1f}"
          f"{best_ratio * 1000:>19.2f}{tot:>14.3f}{spent:>13,.1f}")

print()
print()
print("The frontier: coverage available at each budget.")
print()
print(f"{'budget/1000 items':>19}{'instruments':>13}{'coverage':>11}"
      f"{'undetected':>13}{'marginal per 1000':>20}")
print("-" * 76)
front = {}
for b in (1.0, 50.0, 100.0, 250.0, 1000.0, 5000.0, 9000.0):
    sel = []
    s = 0.0
    for name, gain, c, ratio, tot, sp in order:
        if s + c <= b:
            sel.append(name)
            s += c
    cov, _ = coverage(sel)
    front[b] = (len(sel), cov, s)
    prev = front.get(list(front)[max(0, list(front).index(b) - 1)],
                     (0, 0.0, 0.0)) if len(front) > 1 else (0, 0.0, 0.0)
    marg = ((cov - prev[1]) / max(s - prev[2], 1e-9)) * 1000 if s > prev[2] else 0.0
    print(f"{b:>19,.0f}{len(sel):>13}{cov:>11.3f}{1 - cov:>13.3f}"
          f"{marg:>20.4f}")

print()
print()
print("What the portfolio is made of, at a realistic budget.")
print()
BUDGET = 250.0
sel, s = [], 0.0
for name, gain, c, ratio, tot, sp in order:
    if s + c <= BUDGET:
        sel.append(name)
        s += c
cov, per = coverage(sel)
print(f"{'instrument':>30}{'cost/1000':>12}{'share of budget':>18}"
      f"{'needs a reference?':>21}")
print("-" * 81)
NEEDS_REF = {
    "schema and format check": "no", "invariant suite": "no",
    "execution / test grading": "no", "faithfulness judge": "no",
    "utilisation probe": "no", "judge ensemble, both orders": "no",
    "frozen regression suite": "yes", "sufficiency annotation": "yes",
    "human spot-check": "yes",
}
for name in sel:
    print(f"{name:>30}{INSTRUMENTS[name][0]:>12,.1f}"
          f"{INSTRUMENTS[name][0] / s:>18.1%}{NEEDS_REF[name]:>21}")
print("-" * 81)
print(f"{'TOTAL':>30}{s:>12,.1f}{1.0:>18.1%}")
ref_free = sum(INSTRUMENTS[n][0] for n in sel if NEEDS_REF[n] == "no")
print()
print(f"reference-free share of the budget: {ref_free / s:.0%}")
print(f"coverage reached: {cov:.3f}")

print()
print()
print("What is left undetected, by class.")
print()
print(f"{'failure class':>30}{'share':>9}{'detected':>11}"
      f"{'undetected mass':>18}{'what would catch it':>28}")
print("-" * 96)
WOULD = {
    "malformed or invalid output": "already covered",
    "wrong fact, well formed": "human spot-check",
    "unsupported claim": "already covered",
    "retrieval insufficient": "sufficiency annotation",
    "wrong tool arguments": "already covered",
    "unsound but correct outcome": "already covered",
    "regression on a known case": "frozen regression suite",
    "wrong specificity or length": "human spot-check",
    "policy or safety violation": "already covered",
}
resid = sorted(CLASSES, key=lambda c: -(c[1] * (1 - per[c[0]])))
for cls, sh in resid:
    print(f"{cls:>30}{sh:>9.0%}{per[cls]:>11.2f}"
          f"{sh * (1 - per[cls]):>18.4f}{WOULD[cls]:>28}")

print(f"""
The instrument table is the part inventory. Nine instruments, costs spanning four orders of
magnitude from {0.4:.1f} to {4800:,.0f} per thousand items, and each seeing between two and
six of the nine failure classes.

The two lines under it are the arithmetic that matters. Individual coverages sum to
{sum(coverage([n])[0] for n in INSTRUMENTS):.3f}; the nine together cover
{coverage(list(INSTRUMENTS))[0]:.3f} (eq:coverage-is-a-union-not-a-sum). **The overlap is
larger than any single instrument's coverage**, because the cheap instruments all point at
the same visible failures and the expensive ones point at everything.

The greedy build is the design. `{order[0][0]}` goes first at
{order[0][3] * 1000:.2f} points of coverage per thousand dollars; `{order[1][0]}` second;
`{order[2][0]}` third. The last three additions -- the expensive human-referenced ones --
contribute {sum(o[1] for o in order[-3:]):.4f} between them for
{sum(o[2] for o in order[-3:]):,.0f}.

The frontier converts that into a budget decision. At {250:,.0f} per thousand items the
portfolio covers {front[250.0][1]:.3f}; at {9000:,.0f} -- thirty-six times the budget -- it
covers {front[9000.0][1]:.3f}. **The last {front[9000.0][1] - front[250.0][1]:.3f} of
coverage costs {front[9000.0][2] / front[250.0][2]:.0f} times what the first
{front[250.0][1]:.3f} did.**

That is the shape every evaluation budget has, and it is worth knowing before the argument
rather than after: the framework is cheap and the last tenth is not.

The composition table is the prediction to carry into a design review.
**{ref_free / s:.0%} of the optimal budget goes to instruments that need no reference at
all** (eq:optimal-portfolio-is-mostly-reference-free) -- schema checks, invariants,
execution grading, judges. That is not a coincidence: ch:ev-why-hard's escape was to state a
predicate instead of writing an answer, and a predicate is cheap precisely because it needs
nothing external.

Notice which instruments are *absent* at this budget. The frozen regression suite and the
human spot-check both miss the cut, and between them they are what most teams build first --
because a regression suite is what evaluation looks like in a codebase and a human review is
what quality looks like in an organisation. Neither is wrong; both are late in the ordering.

The residual table is the honest closing. `{resid[0][0]}` retains
{resid[0][1] * (1 - per[resid[0][0]]):.4f} of undetected defect mass -- more than the next two
rows combined -- and the instrument that would catch it is `{WOULD[resid[0][0]]}`, which is
the most expensive row in the inventory at {4800:,.0f} per thousand.

The next two residuals both want the human spot-check, at {3400:,.0f}.

Which is the argument for buying a *slice* of the expensive instruments rather than skipping
them. ch:ev-llm-judge's spot-check result applies unchanged: a small human sample gates
nothing and measures the blind spot of everything else, and the same is true of a few hundred
annotated queries a quarter for sufficiency. **A portfolio without them has an unmeasured
residual rather than a small one**, and the difference between those is the whole reason to
own the table.""")
```

## 9. Practical Example

Nine instruments set against nine failure classes:

```
                    instrument   cost/1000   latency h   classes   alone covers
-------------------------------------------------------------------------------
       schema and format check         0.4        0.05         2          0.145
               invariant suite        31.0        0.30         4          0.186
      execution / test grading        12.0        0.60         3          0.191
            faithfulness judge        21.0        0.40         2          0.167
   judge ensemble, both orders       114.0        0.90         4          0.248
        sufficiency annotation     4,800.0       30.00         2          0.167
              human spot-check     3,400.0       26.00         6          0.486

sum of individual coverages: 1.827
coverage of all nine together: 0.956
```

**The overlap is bigger than any single instrument's coverage**
({{eq:coverage-is-a-union-not-a-sum}}), because the cheap instruments all point at the same
easy-to-see failures.

```
                           add   marginal cover   cost/1000   per 1000 dollars   total cover   total cost
---------------------------------------------------------------------------------------------------------
       schema and format check           0.1452         0.4             363.00         0.145          0.4
      execution / test grading           0.1905        12.0              15.88         0.336         12.4
            faithfulness judge           0.1485        21.0               7.07         0.484         33.4
               invariant suite           0.1055        31.0               3.40         0.590         64.4
             utilisation probe           0.0667        38.0               1.75         0.656        102.4
   judge ensemble, both orders           0.1195       114.0               1.05         0.776        216.4
       frozen regression suite           0.0200        46.0               0.43         0.796        262.4
              human spot-check           0.1296     3,400.0               0.04         0.925      3,662.4
        sufficiency annotation           0.0308     4,800.0               0.01         0.956      8,462.4
```

```
  budget/1000 items  instruments   coverage   undetected   marginal per 1000
----------------------------------------------------------------------------
                  1            1      0.145        0.855            363.0000
                100            4      0.590        0.410              3.4029
                250            6      0.776        0.224              1.2245
              5,000            8      0.925        0.075              0.0381
              9,000            9      0.956        0.044              0.0064
```

**The last 0.180 of coverage costs 39× what the first 0.776 did.**

```
                    instrument   cost/1000   share of budget   needs a reference?
---------------------------------------------------------------------------------
       schema and format check         0.4              0.2%                   no
      execution / test grading        12.0              5.5%                   no
            faithfulness judge        21.0              9.7%                   no
               invariant suite        31.0             14.3%                   no
             utilisation probe        38.0             17.6%                   no
   judge ensemble, both orders       114.0             52.7%                   no
```

**100% of the best budget is reference-free**
({{eq:optimal-portfolio-is-mostly-reference-free}}). The frozen regression suite and the
human spot-check — the two things teams build first — are missing from it.

```
                 failure class    share   detected   undetected mass         what would catch it
------------------------------------------------------------------------------------------------
        retrieval insufficient      13%       0.36            0.0832      sufficiency annotation
       wrong fact, well formed      19%       0.82            0.0338            human spot-check
   wrong specificity or length       8%       0.61            0.0312            human spot-check
   malformed or invalid output      11%       0.97            0.0029             already covered
```

Buy a *slice* of the expensive instruments. They block nothing, but they measure the blind
spot of everything else.

The second listing places the gates.

```python {tier=A name=gate-placement-is-set-by-cost-times-escape}
"""Where a gate goes is a cost decision, and "as early as possible" is the wrong rule.

An instrument that runs on every commit runs a hundred times more often than one that runs
per release, so its cost is multiplied by a hundred. A defect that escapes to production
costs ch:ops-lifecycle's full return trip. Gate placement is the product of those two terms
(eq:gate-placement-is-set-by-cost-times-escape), and the optimum puts cheap fast checks
early and expensive slow ones late -- which is not what "shift left" is usually taken to
mean.

The second half is the reason gates get disabled. A gate with a false-positive rate blocks
good changes, and above a computable threshold the blocking costs more than the catching
(eq:a-flaky-gate-has-a-blocking-threshold).
"""
# (stage, runs per release, cost multiplier of a defect escaping past this stage)
STAGES = [
    ("every commit",   140.0,  1.0),
    ("pull request",    32.0,  1.9),
    ("pre-merge",       32.0,  2.4),
    ("pre-deploy",       4.0,  4.1),
    ("canary",           4.0,  7.8),
    ("production",       1.0, 17.0),
]
# (instrument, cost per run, detection probability, latency hours)
GATES = [
    ("schema and format check",       0.9, 0.31, 0.05),
    ("execution / test grading",     14.0, 0.34, 0.60),
    ("faithfulness judge",           26.0, 0.29, 0.40),
    ("invariant suite",              38.0, 0.27, 0.30),
    ("judge ensemble, both orders", 142.0, 0.41, 0.90),
    ("human spot-check",           4100.0, 0.55, 26.0),
]
DEFECTS_PER_RELEASE = 3.1
BASE_DEFECT_COST = 2400.0

print("Six stages, each running a gate a different number of times per release,")
print("each letting a surviving defect cost more.")
print()
print(f"{'stage':>16}{'runs/release':>15}{'escape multiplier':>20}"
      f"{'cost of one escape':>21}")
print("-" * 72)
for name, runs, mult in STAGES:
    print(f"{name:>16}{runs:>15.0f}{mult:>20.1f}"
          f"{BASE_DEFECT_COST * mult:>21,.0f}")

print()
print()
print("Placing one gate: total cost per release at each stage.")
print()


def place(gate, stage):
    gname, gcost, gdet, glat = gate
    sname, runs, mult = stage
    run_cost = gcost * runs
    escaped = DEFECTS_PER_RELEASE * (1.0 - gdet)
    escape_cost = escaped * BASE_DEFECT_COST * mult
    return run_cost, escape_cost, run_cost + escape_cost


print(f"{'gate':>30}", end="")
for sname, runs, mult in STAGES:
    print(f"{sname:>15}", end="")
print()
print("-" * 120)
best_stage = {}
for g in GATES:
    print(f"{g[0]:>30}", end="")
    totals = {}
    for s in STAGES:
        rc, ec, tot = place(g, s)
        totals[s[0]] = tot
        print(f"{tot:>15,.0f}", end="")
    print()
    best_stage[g[0]] = min(totals, key=lambda k: totals[k])

print()
print(f"{'gate':>30}{'cheapest stage':>18}{'run cost there':>17}"
      f"{'escape cost there':>20}")
print("-" * 85)
for g in GATES:
    s = [x for x in STAGES if x[0] == best_stage[g[0]]][0]
    rc, ec, tot = place(g, s)
    print(f"{g[0]:>30}{best_stage[g[0]]:>18}{rc:>17,.0f}{ec:>20,.0f}")

print()
print("Cheap gates want to be early because their run cost is small even at")
print("140 runs; expensive gates want to be late because it is not.")

print()
print()
print("A pipeline: each gate at its cheapest stage, applied in sequence.")
print()
print(f"{'stage':>16}{'gate':>30}{'defects entering':>19}"
      f"{'caught':>9}{'run cost':>11}{'escape cost':>14}")
print("-" * 99)
remaining = DEFECTS_PER_RELEASE
total_run = 0.0
pipeline = []
for sname, runs, mult in STAGES:
    for g in GATES:
        if best_stage[g[0]] != sname:
            continue
        caught = remaining * g[1 + 1]
        rc = g[1] * runs
        total_run += rc
        entering = remaining
        remaining -= caught
        pipeline.append((sname, g[0], entering, caught, rc, remaining))
        print(f"{sname:>16}{g[0]:>30}{entering:>19.3f}"
              f"{caught:>9.3f}{rc:>11,.0f}"
              f"{remaining * BASE_DEFECT_COST * mult:>14,.0f}")

final_escape = remaining * BASE_DEFECT_COST * STAGES[-1][2]
print("-" * 99)
print(f"{'TOTAL':>16}{'':>30}{'':>19}"
      f"{DEFECTS_PER_RELEASE - remaining:>9.3f}{total_run:>11,.0f}"
      f"{final_escape:>14,.0f}")
print()
print(f"total per release: {total_run + final_escape:,.0f}")
print(f"with no gates at all: "
      f"{DEFECTS_PER_RELEASE * BASE_DEFECT_COST * STAGES[-1][2]:,.0f}")

print()
print()
print("Now the reason gates get turned off: false positives block good changes.")
print()
CHANGES_PER_RELEASE = 26.0
BLOCK_COST = 2800.0       # a blocked good change: investigation, rerun, delay
print(f"{'false-positive rate':>21}{'good changes blocked':>23}"
      f"{'blocking cost':>16}{'catching value':>17}{'net':>12}")
print("-" * 89)
caught_at = {gname: (sname, caught)
             for sname, gname, ent, caught, rc, rem in pipeline}
mult_of = {sname: mult for sname, runs, mult in STAGES}
PROD_MULT = STAGES[-1][2]


def gate_value(gname):
    """Defects this gate catches, valued at what reaching production would cost."""
    sname, caught = caught_at[gname]
    return caught * BASE_DEFECT_COST * (PROD_MULT - mult_of[sname])


GATE = GATES[4]
caught_value = gate_value(GATE[0])
flake = {}
for fp in (0.005, 0.02, 0.05, 0.10, 0.20, 0.35):
    blocked = CHANGES_PER_RELEASE * fp
    bcost = blocked * BLOCK_COST
    flake[fp] = (blocked, bcost, caught_value - bcost)
    print(f"{fp:>21.1%}{blocked:>23.2f}{bcost:>16,.0f}"
          f"{caught_value:>17,.0f}{caught_value - bcost:>12,.0f}")

threshold = caught_value / (CHANGES_PER_RELEASE * BLOCK_COST)
print()
print(f"break-even false-positive rate: {threshold:.1%}")
print("above that, the gate should be advisory rather than blocking")

print()
print()
print("The same threshold for each gate, which is where the policy comes from.")
print()
print(f"{'gate':>30}{'catches':>10}{'value caught':>15}"
      f"{'max FP rate to block':>23}")
print("-" * 78)
thr = {}
for g in GATES:
    val = gate_value(g[0])
    tt = val / (CHANGES_PER_RELEASE * BLOCK_COST)
    thr[g[0]] = tt
    print(f"{g[0]:>30}{caught_at[g[0]][1]:>10.3f}{val:>15,.0f}"
          f"{min(tt, 1.0):>23.1%}")

print()
print()
print("And what latency does, independent of cost: how long a gate holds the")
print("loop open.")
print()
runs_of = {sname: runs for sname, runs, mult in STAGES}
print(f"{'gate':>30}{'latency h':>12}{'fits in':>18}"
      f"{'gate hours per release':>25}")
print("-" * 85)
hours = {}
for g in GATES:
    lat = g[3]
    fits = ("a commit hook" if lat < 0.1 else
            "CI" if lat < 1.0 else
            "a nightly run" if lat < 12.0 else
            "a release cycle")
    h = lat * runs_of[best_stage[g[0]]]
    hours[g[0]] = h
    print(f"{g[0]:>30}{lat:>12.2f}{fits:>18}{h:>25.1f}")
print("-" * 85)
print(f"{'TOTAL':>30}{'':>12}{'':>18}{sum(hours.values()):>25.1f}")

print(f"""
The stage table is the two multipliers that decide everything. A gate at `every commit` runs
{STAGES[0][1]:.0f} times a release and a gate at `pre-deploy` runs {STAGES[3][1]:.0f} times,
so the same instrument costs {STAGES[0][1] / STAGES[3][1]:.0f} times more in the first
position. And a defect escaping past `every commit` costs
{STAGES[0][2]:.1f}x base while one escaping past `canary` costs {STAGES[4][2]:.1f}x, which is
ch:ops-lifecycle's return-trip result in gate form.

The placement grid multiplies them out. The `{GATES[0][0]}` is cheapest at
`{best_stage[GATES[0][0]]}`; the `{GATES[5][0]}` is cheapest at
`{best_stage[GATES[5][0]]}` (eq:gate-placement-is-set-by-cost-times-escape).

**Cheap gates want to be early and expensive gates want to be late**, and the reason is
arithmetic rather than philosophy: at {STAGES[0][1]:.0f} runs a release, a
{GATES[5][1]:,.0f}-per-run instrument costs {GATES[5][1] * STAGES[0][1]:,.0f} to sit on every
commit, which is more than every defect it would ever catch.

That is a correction to how "shift left" is usually applied. The principle is right and the
implementation -- move every check earlier -- is wrong for any check whose per-run cost is
not negligible. ch:ops-lifecycle made the same correction from the other side: **shorten the
return trip, do not blindly move detection earlier.**

The pipeline table puts each gate at its cheapest stage and runs them in sequence. Total
{total_run + final_escape:,.0f} per release, against
{DEFECTS_PER_RELEASE * BASE_DEFECT_COST * STAGES[-1][2]:,.0f} with no gates --
{(DEFECTS_PER_RELEASE * BASE_DEFECT_COST * STAGES[-1][2]) / (total_run + final_escape):.1f}
times cheaper -- with {DEFECTS_PER_RELEASE - remaining:.3f} of {DEFECTS_PER_RELEASE:.1f}
defects caught.

Note where the run cost concentrates. The gates at `every commit` are running
{STAGES[0][1]:.0f} times and cost {sum(g[1] * STAGES[0][1] for g in GATES if best_stage[g[0]] == 'every commit'):,.0f}
between them, which is a real line item and is still small against the escapes it prevents.

The flake table is the failure mode that kills gates in practice. The
`{GATE[0]}` catches {caught_at[GATE[0]][1]:.3f} defects a release at its stage, worth
{caught_value:,.0f} against letting them reach production. At a {0.05:.0%} false-positive rate it blocks
{flake[0.05][0]:.2f} good changes for {flake[0.05][1]:,.0f}; at {0.35:.0%} it blocks
{flake[0.35][0]:.2f} for {flake[0.35][1]:,.0f}, and the net is
{flake[0.35][2]:,.0f} (eq:a-flaky-gate-has-a-blocking-threshold).

The break-even is **{threshold:.1%}** -- above that, the gate costs more in blocked good
changes than it saves in caught defects, and it should be advisory rather than blocking.

The per-gate threshold table is the policy this produces, and it is a better policy than the
usual one. Gates are normally blocking or advisory by *category* -- tests block, lint warns,
quality metrics warn. Here the rule is uniform and computed: **a gate blocks if its
false-positive rate is below its own threshold**, which depends on what it catches and what a
block costs. The `{GATES[0][0]}` may block at up to {min(thr[GATES[0][0]], 1.0):.0%}; the
`{GATES[5][0]}` at up to {min(thr[GATES[5][0]], 1.0):.0%}.

The latency table is the constraint that overrides both, and its last column is the number
to check before agreeing to any of this. A gate taking {GATES[5][3]:.0f} hours cannot sit in
CI whatever its economics say. And summed across the pipeline the gates occupy
{sum(hours.values()):.0f} hours per release -- against ch:ops-lifecycle's
{847:.0f}-hour period, of which {156:.0f} was work.

**The evaluation framework is now
{sum(hours.values()) / 847.0:.0%} of the loop's total duration**, and most of it is
waiting rather than working, which is exactly the category that chapter found dominates and
nobody measures. Every gate is individually justified by the table above it and the sum is a
budget decision nobody made.

Which is the last thing to carry out of this part. An evaluation framework is not free even
when every instrument in it is cheap, and the cost that binds is not the one on the invoice.
Run the hours column before the dollars column.""")
```

```
           stage   runs/release   escape multiplier   cost of one escape
------------------------------------------------------------------------
    every commit            140                 1.0                2,400
      pre-deploy              4                 4.1                9,840
          canary              4                 7.8               18,720
      production              1                17.0               40,800

                          gate    cheapest stage   run cost there   escape cost there
-------------------------------------------------------------------------------------
       schema and format check      every commit              126               5,134
   judge ensemble, both orders      pull request            4,544               8,340
              human spot-check        pre-deploy           16,400              13,727
```

**Cheap gates want to be early, and expensive gates want to be late**
({{eq:gate-placement-is-set-by-cost-times-escape}}). A gate costing 4,100 per run, placed on every commit,
costs **574,000** per release — more than every defect it would catch.

```
           stage                          gate   defects entering   caught   run cost   escape cost
---------------------------------------------------------------------------------------------------
    every commit       schema and format check              3.100    0.961        126         5,134
    every commit      execution / test grading              2.139    0.727      1,960         3,388
    pull request   judge ensemble, both orders              0.732    0.300      4,544         1,969
      pre-deploy              human spot-check              0.432    0.237     16,400         1,912
---------------------------------------------------------------------------------------------------
           TOTAL                                                     2.906     31,990         7,926
```

**39,916 per release against 126,480 with no gates.** That is 3.2× cheaper, while catching 2.906 of 3.1
defects.

```
  false-positive rate   good changes blocked   blocking cost   catching value         net
-----------------------------------------------------------------------------------------
                 5.0%                   1.30           3,640           10,872       7,232
                10.0%                   2.60           7,280           10,872       3,592
                20.0%                   5.20          14,560           10,872      -3,688

                          gate   catches   value caught   max FP rate to block
------------------------------------------------------------------------------
       schema and format check     0.961         36,902                  50.7%
            faithfulness judge     0.409         15,721                  21.6%
   judge ensemble, both orders     0.300         10,872                  14.9%
              human spot-check     0.237          7,351                  10.1%
```

**A gate blocks if its false-positive rate is below its own threshold**
({{eq:a-flaky-gate-has-a-blocking-threshold}}). That is a rule computed for each gate, not a habit set by
category.

```
                          gate   latency h           fits in   gate hours per release
-------------------------------------------------------------------------------------
       schema and format check        0.05     a commit hook                      7.0
      execution / test grading        0.60                CI                     84.0
   judge ensemble, both orders        0.90                CI                     28.8
              human spot-check       26.00   a release cycle                    104.0
-------------------------------------------------------------------------------------
                         TOTAL                                                  322.0
```

**322 gate hours per release against an 847-hour loop period — 38%.** Almost all of it is
waiting, and it appears on nobody's report.

## 10. Production Considerations

**Compute coverage as a union before you agree any evaluation roadmap.** Adding coverages together
overstates the total by more than the largest instrument contributes.

**Build in greedy order, not in the order the instruments were invented.** The schema check and
execution grading come before anything that needs a reference.

**Buy a sampled slice of the expensive instruments instead of skipping them.** They block nothing,
and they are the only measurement of what everything else misses.

**Place each gate by run count times escape multiplier.** The run count is the part teams forget,
and it is the part that favours late placement.

**Compute each gate's blocking threshold from what it catches at its stage.** Blocking by
category is a habit. Blocking by threshold is a calculation.

**Recompute every gate's threshold when an earlier gate is added.** Adding an early gate lowers
every later gate's threshold, and nothing recomputes it automatically.

**Add up the gate hours against your loop period before adding anything.** It is the constraint
that bites first, and it has no line in the budget.

## 11. Common Mistakes

**Adding coverages together.** Nine instruments that sum to 1.827 actually cover 0.956.

**Building the regression suite first.** It comes seventh of nine in the greedy order.

**Skipping the expensive instruments entirely.** What they would catch becomes unmeasured, not
small.

**Placing every gate as early as possible.** The run count multiplies the cost by up to 35×.

**Blocking by category.** Thresholds range from 10.1% to 50.7% across gates in the same
pipeline.

**Ignoring gate hours.** They are 38% of the loop period and appear in no budget.

## 12. Failure Modes

**A portfolio with an unmeasured leftover.** Every cheap instrument shows green, and the largest
failure class has no instrument pointed at it.

**A pipeline of gates nobody trusts.** Early gates were added over time. The later gates' thresholds
fell below their false-positive rates, and nobody recomputed them.

**An expensive gate on every commit.** A cost of 4,100 per run at 140 runs, justified by an
escape multiplier that nobody actually multiplied out.

**A loop slowed down by evaluation.** Shipping is slow, so the newest gate is removed — and the gate
removed is not the least valuable one.

**Instruments chosen from their documentation.** An instrument's value is what it alone sees,
and its own documentation cannot tell you that.

**Coverage reported without a breakdown by class.** A figure of 0.776 hides that one class is at 0.36 and
another at 0.97.

## 13. Alternatives

**One end-to-end score.** Simple and easy to gate on. But it cannot tell apart the failure classes
that need different fixes — {{eq:most-rag-failures-are-invisible-end-to-end}}.

**Readiness rubric.** The checklist approach of {{cite:breck2017}}: score the *process* rather
than the outputs. It complements a portfolio, but it does not detect any defect itself.

**Behavioural test suites.** The capability matrix of {{cite:ribeiro2020checklist}} — a grid of abilities and the kinds of test for each. This is the
invariant style made general, and it is the best-understood member of the portfolio.

**Continuous online evaluation only.** Skip the pre-deploy gates and measure in production instead.
This removes the cost of occupying the loop, and accepts every escape at the 17× multiplier.

**Buy an evaluation platform.** Quick to start. But the instruments it ships with are the ones with
the biggest overlap, so the coverage gain is smaller than the number of instruments suggests.

## 14. Evaluation

Draw your own matrix of instruments against failure classes, and compute the union. Most teams have never seen
their coverage as a number.

Compute the greedy order using your own costs. Compare it with the order you actually built
things in.

Report coverage for each class, not just the total. The total hides which class has nothing
pointed at it.

Measure each gate's false-positive rate and compare it with its computed threshold. Switch the
ones above their threshold to advisory.

Add up your gate hours per release and put that number next to your loop period. Do it before
the complaints start, not after.

## 15. Advanced Concepts

The model assumes that the instruments' detections are independent of each other. That is its weakest point, and it
fails in the direction that makes the portfolio look better than it is. Two instruments that
both read the output text will miss the same subtle failures for the same reasons. So
$\prod(1 - d_{ic})$ understates the chance that they all miss together. The correction is largest exactly
where the portfolio looks strongest — the classes with several instruments pointed at them —
and smallest where it looks weakest. **The realistic coverage curve is flatter than the
greedy build suggests.** That strengthens the case for buying a slice of an instrument
that works in a genuinely different way. It weakens the case for adding a fourth
judge that reads the same text.

The greedy build is near-optimal only because coverage is submodular. That property breaks
if instruments *interact*. For example, a judge might be more accurate on outputs that have
already passed a schema check, because the malformed cases were confusing it. Positive
interactions like that are common. They make the true best portfolio better than greedy, not
worse — a rare case of a modelling assumption failing in your favour. They also suggest an
ordering rule the model does not capture: **put first the instruments that clean up the input for
other instruments**, whatever their own coverage.

The placement result assumes the escape multipliers are fixed from outside. {{ch:ops-deployment}}
showed they are not. The multiplier at canary depends on the canary's size and how long it runs, and both
are design choices. So gate placement and canary design are really one optimisation, not
two. Solving them separately leaves value on the table. A larger canary raises the escape
multiplier there, which pulls gates earlier. A longer bake (the time the canary runs before a full release) lowers it, which pushes them later.
Usually neither team knows the other is setting a number in their own problem.

Finally, the loop-occupancy result reaches beyond evaluation, and it is the right note for this
part to end on. Every quality mechanism in this book — gates, reviews, canaries, spot-checks,
annotation programmes — uses up the delivery loop's time. And that time is exactly what
{{ch:ops-lifecycle}} found nobody measures, because nobody is working during it. So quality
mechanisms are approved against a money budget, but paid for out of a resource that has no budget.
**The real limit on an evaluation framework is not money, and never was.** A team
that works out the hours column first will build a different and better framework than one that
works out the dollars column first.

## 16. Connection to Previous Chapters

{{eq:rework-cost-is-set-by-detection-lateness}} from {{ch:ops-lifecycle}} supplies the escape
multipliers. It also supplies the correction to "shift left" that this chapter's placement result works out
on its own.

{{eq:format-check-is-the-cheapest-gate}} from {{ch:ops-prompt-versioning}} is the first row of
the greedy build. That chapter reached it from prompt gating; this one reaches it from building a portfolio.

{{eq:most-rag-failures-are-invisible-end-to-end}} from {{ch:ev-rag}} and
{{eq:outcome-evaluation-credits-lucky-trajectories}} from {{ch:ev-agents}} are why a portfolio
is required, not just preferred: one verdict cannot tell apart failures that need different
fixes.

{{eq:exposure-is-invariant-to-canary-size}} from {{ch:ops-deployment}} sets the escape
multipliers that this chapter takes as given. {{sec:15-advanced-concepts}} argues the two
should be optimised together.

## 17. Exercises

1. Build your own matrix of instruments against failure classes and compute the union coverage. How far
   is it from the sum?

2. Run the greedy build using your own costs. How does the order compare with what you actually built?

3. For each existing gate, compute its run cost at its current stage and at every other stage.
   How many are in the wrong place?

4. Measure each gate's false-positive rate and compute its threshold. Which gates should be
   advisory?

5. Model instruments that interact positively — for example, a judge that is more accurate after a schema
   check. How much does the greedy order change?

## 18. Interview Questions

1. Our three evaluations cover 40%, 35% and 30%. What is our coverage?

2. Where would you put an expensive, slow check, and why?

3. Should a quality gate block or warn?

4. We built a regression suite first. Was that right?

5. Our CI has fourteen checks and the team ignores half of them. What happened?

6. What limits how much evaluation we can afford?

## 19. Research Questions

1. In practice, how correlated are detections across instruments? How much flatter is the true
   coverage curve than the independent model predicts?

2. Do instruments interact positively? Does cleaning up the input to a judge improve its
   accuracy enough to change the greedy order?

3. What are realistic false-positive rates for each type of instrument? How many deployed
   gates are above their own threshold?

4. Across organisations, what share of the delivery-loop period do quality mechanisms use up? Is it
   measured anywhere?

## 20. Chapter Summary

An evaluation framework is a portfolio, and portfolios have their own arithmetic.

**Coverage is a union.** Nine instruments whose coverages add up to **1.827** actually cover **0.956**
({{eq:coverage-is-a-union-not-a-sum}}). The overlap is bigger than any single instrument's
contribution, because the cheap ones all point at the same easy-to-see failures.

Built greedily, the portfolio reaches **0.776** at **250 per thousand items**, and
**100% of that budget is reference-free** ({{eq:optimal-portfolio-is-mostly-reference-free}}).
Schema checks, execution grading, judges and invariants — none of them needs a ground-truth answer.
The frozen regression suite and the human spot-check, which most teams build first, come in
seventh and eighth. The last **0.180** of coverage costs **39×** the first 0.776. So buy a
*slice* of the expensive instruments. They block nothing, and they are the only measurement of
what the rest misses.

Placement is a different problem. Run counts fall from **140** to **4** along the pipeline,
while escape multipliers rise from **1.0** to **17.0**. So cheap gates belong early and
expensive ones late ({{eq:gate-placement-is-set-by-cost-times-escape}}). A gate costing 4,100 per run,
on every commit, costs **574,000** per release. The assembled pipeline costs **39,916**, against
**126,480** with no gates.

And a gate should block only below its own false-positive threshold: **50.7%** for a schema
check, **14.9%** for a judge ensemble, **10.1%** for a human spot-check
({{eq:a-flaky-gate-has-a-blocking-threshold}}). That is a computed rule, not a habit set by category.
It must be recomputed whenever an earlier gate is added.

The number this chapter ends on is not a coverage or a cost. It is **322 gate hours per
release against an 847-hour loop period**. The framework takes up 38% of the delivery loop,
almost all of it waiting, and it appears in no budget. Every gate is justified on its own,
and nobody ever decided the total. That is the honest story of how evaluation frameworks come
to exist — and the reason to work out the hours column before the dollars one.

Carry this forward: **coverage is a union**, and **the limit is the loop, not the budget**.

## 21. Further Reading

- {{cite:breck2017}} — the closest earlier work on a production-readiness checklist. It scores the
  process rather than the outputs.
- {{cite:ribeiro2020checklist}} — behavioural testing. This is the invariant style made
  general, and the best-understood member of this portfolio.
- {{cite:card2020power}} — the sizing arithmetic that decides whether any of these
  instruments can actually detect what it is looking for.
- {{cite:es2023ragas}} — designing metrics that need no reference, the property that turns out to
  dominate the best portfolio.
