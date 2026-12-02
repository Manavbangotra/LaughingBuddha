---
id: ev-llm-benchmarks
number: 214
part: XXV
tier: full
status: draft
requires: [metric-choice-manufactures-the-finding, discontinuity-hides-progress,
           evaluation-sets-decay-silently, auc-averages-over-thresholds-you-will-not-use]
provides: [contamination-inflates-and-flattens, headroom-sets-benchmark-lifespan,
           aggregate-hides-which-scenario-moved, a-score-needs-a-human-baseline]
citations: [liang2022helm, rein2023gpqa, singh2025leaderboard, hendrycks2020mmlu,
            card2020power]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Model *benchmark contamination*. A benchmark is a fixed set of test questions used to score
  models. Contamination is when those questions leak into the data a model was trained on. You
  will show that contamination does two things: it pushes every score up, and it squeezes the gap
  between models.
- Compute how many test items you need to detect a given difference between two models. From
  that, you will work out the year a benchmark can no longer track progress from one model
  generation to the next.
- Explain why making a benchmark bigger does not make it last longer.
- Read a raw score against two human reference points, an expert and a non-expert, instead of
  against your gut feeling.
- Break an overall suite score into the part each scenario contributed. (A *suite* is a
  collection of tests, and each *scenario* is one kind of task inside it.)
- Explain why, when models are tested on different subsets of scenarios, a published ranking is
  partly a fact about which tests were run.

## 2. Why This Matters

A benchmark has a lifespan, and the arithmetic of it is harsh. Its test items leak into
*training corpora* — the huge collections of text that models learn from. So a model with true
capability **0.40** reports **0.709** after five years without learning anything. In plain words:
the model looks almost twice as good, only because it has seen the answers.

The part that really matters is the *compression*, meaning the squeezing of the gap. The gap
between a 0.55 model and a 0.70 model falls from **0.300 to 0.145** over the same period
({{eq:contamination-inflates-and-flattens}}). You can correct for score inflation. But **the gap
is the signal** — it is what tells you one model is better than another. And it shrinks by
exactly the fraction of items that are contaminated.

There is a rule from statistics behind the next step. The number of items you need to detect a
difference goes as one over the gap squared. Halve the gap and you need four times the items.
That rule fixes an expiry date. Take a 4,000-item benchmark that tracks one generation of
progress. It needs **2,086** items at release and **24,361** in year eight. So it stops working
in **year 2** ({{eq:headroom-sets-benchmark-lifespan}}).

*Saturation* does the same thing on its own. Saturation means the best models are getting close
to a perfect score, so there is little room left to improve. At a frontier of 0.965, one
generation's progress needs **26×** the items it needed at 0.50. (The *frontier* is the score of
the best model so far.) That is twenty-six times as many test questions to see the same kind of
step forward.

Growing the benchmark does not help. It changes what you have, not what you need.

The second half of the chapter is about what the score means once you can measure it. A
scenario reporting **0.39** has closed **16%** of the distance from a skilled non-expert to a
domain expert. One reporting **0.47** has closed **−23%**. That negative number means it sits
*below* the non-expert baseline ({{eq:a-score-needs-a-human-baseline}}). Without those two human
columns, 0.39 and 0.47 rank the wrong way round. The higher number looks better but describes a
worse situation.

And aggregates hide which scenario moved. An *aggregate* is one number that combines many. Take
two models with tied aggregate gains. Four reasonable ways of summarising them give **three
different answers** ({{eq:aggregate-hides-which-scenario-moved}}). There is also the problem of
*coverage* — whether every model was tested on the same scenarios. On one suite where models
were run on different subsets, {{cite:liang2022helm}} found shared coverage of only **17.9%**
before a deliberate effort to fix it. In this chapter's example, the reported ranking flips when
you look only at the **25%** of scenarios that all models share.

## 3. Prerequisites

Two results from {{ch:ev-why-hard}} matter here: {{eq:metric-choice-manufactures-the-finding}}
and {{eq:discontinuity-hides-progress}}. They describe what a benchmark's *scoring function* —
the rule that turns answers into a score — does to the finding. This chapter takes the scoring
as given. It asks a different question: what happens to the benchmark itself over time?

{{eq:evaluation-sets-decay-silently}} from {{ch:ops-prompt-versioning}} is the private-set
version of the same decay. Back then, your own test set slowly stopped covering what users
actually sent, while the reported number did not move. Here the cause is contamination and
saturation rather than changes in user traffic. The symptom is identical.

{{eq:auc-averages-over-thresholds-you-will-not-use}} from {{ch:ev-classical-metrics}} is this
chapter's aggregation result one level down. Recall the idea: an average over many conditions
can be correct and still tell you nothing about the one condition you are actually in.

{{cite:hendrycks2020mmlu}} is the benchmark this chapter's arithmetic is most often applied to.
{{cite:card2020power}} supplies the *power analysis* — the method for working out how many
samples you need to detect a difference — that every sample-size claim here rests on.

## 4. Intuitive Explanation

Benchmarks feel permanent. A number on a *leaderboard* (a public ranking table of models) looks
like a measurement of a capability. It seems comparable across models and across years. Both
parts of that are wrong, and they are wrong for different reasons.

Start with contamination. A benchmark is published, so its items are on the public internet. So
they end up in training corpora. Nobody does this on purpose. The corpora are *scraped* —
collected automatically from the web — and the benchmark is just another web page. A few percent
of items leak in the first year, and more in the second. After five years, a large share of any
widely used benchmark is somewhere in the training data of the models being tested on it.

The obvious consequence is score inflation, and everybody knows about it. Scores drift up
without capability drifting up. Papers add warnings, and readers mentally knock a bit off.

The less obvious consequence is the one that kills the benchmark. Suppose a model gets a
contaminated item right whatever its real ability. Then that item no longer tells models apart.
Every model gets it right. So the *difference* between two models comes only from the clean,
uncontaminated items that remain. And that difference shrinks in exact proportion to the
contaminated fraction.

Score inflation is a *bias* — a steady push in one direction — and you can subtract it. **Gap
compression is a loss of signal, and there is nothing to subtract.** Think of a school exam where
half the questions were leaked. Everyone's marks go up, which you could adjust for. But on the
leaked half, the strong and weak students now score the same. Only the other half separates
them, and no adjustment brings back the missing information.

Now recall how statistics works. To detect a difference of size $d$ between two proportions,
you need roughly one over $d$ squared items. Halve the gap and you need four times as many. So
contamination does not slowly wear a benchmark down. It wears it down *quadratically* — with the
square of the shrinkage.

Run the arithmetic on a 4,000-item benchmark. At release, telling one model generation from the
next needs about 2,086 items. That is comfortable. By year two it needs 4,450, and the benchmark
only has 4,000. By year eight it needs 24,361.

That gives an honest definition. It is worth having because you can compute it in advance:
**a benchmark is finished when the sample size it would need exceeds the sample size it has.**

Two things about that definition are worth noticing. First, the answer depends on what you are
asking. The same benchmark can still tell a mediocre model from a good one for twenty years. But
it stops being able to tell this generation from the last after two. People quote the durable
version. The fragile version is the one that decides whether a leaderboard means anything.

Second, saturation does the whole thing again by itself, with no contamination at all. Suppose
each model generation closes a fixed fraction of the remaining gap to a perfect score. That is
plausible, and roughly what progress looks like. Then as the frontier rises, each generation's
gain in raw points gets smaller. And the items needed grow quadratically. Going from a frontier
of 0.50 to one of 0.965 multiplies the required sample size by twenty-six. The benchmark did not
change. The models got good, and getting good is what breaks it. It is like a ruler marked only
in centimetres: fine for measuring children's growth, useless once the differences you care about
are a millimetre.

The natural fix is to make the benchmark bigger. It is worth being clear that this does not
work. Growing a benchmark from 4,000 items to 16,000 changes what you have. It does not change
what you need, which is set by the gap and the noise. Four times the labelling budget buys you
four years, maybe, against a requirement that grows quadratically.

Here is what does work. You can hold out a *private split* — a set of items you never publish.
That removes contamination outright and is a one-time cost. You can regenerate items from time to
time. That helps less than a private split and costs more, because a set you regenerated last
year has already soaked up a year of leakage. Or you can raise the difficulty so the frontier sits
low again. That is not a repair. It is a new benchmark. And it is why the field keeps building
new ones, each harder than the last by design.

That is the first half. The second half is about what the number means on a day when it is still
valid.

A model scores 39% on a scenario. Is that bad?

You cannot answer that. This is not "you need more context". You *cannot answer it*, because 39%
is a raw count with no units. {{cite:rein2023gpqa}} is the standard example of supplying the
units. On those questions, domain experts reach 65%. Skilled non-experts, with full web access
and half an hour per question, reach 34%. Now 39% has a meaning. It is a little above what a
determined generalist achieves, and well below a specialist.

Do that for a whole suite of scenarios and the ordering changes. In this chapter's example, a
scenario reporting 0.39 has closed 16% of the distance between the non-expert and the expert. A
scenario reporting 0.47 — a higher number — has closed *negative* 23%, because it sits below the
non-expert baseline entirely. The higher number describes the worse situation, and nothing in
the raw report says so.

**A benchmark score is a raw measurement and the human baselines are its units.** A temperature
of "30" means nothing until you know whether it is Celsius or Fahrenheit. A score of 0.47 means
nothing until you know what humans score on the same items.

Then there is aggregation. A suite reports one number over many scenarios. That is convenient,
and it throws away the thing you needed.

Take two models with the same aggregate gain. One improved two scenarios that were far behind.
The other improved five that were already near their ceilings. By the aggregate, they are tied.
By *headroom closed* — how much of the remaining room for improvement they used up — the second
is ahead. That is because points are cheapest, in headroom terms, exactly where headroom is
smallest. By worst remaining gap, the first is ahead. By "scenarios still below the non-expert
baseline", the first leaves zero and the second leaves one.

Four reasonable summaries. Three different answers. Only the first one gets reported.

There is a *Goodhart* consequence hiding in that. Goodhart's law says that when a measure becomes
a target, it stops being a good measure. If a team optimises the aggregate, effort flows to where
points are cheapest, which is where the model is already strong. **The suite rewards
polishing**, and no single decision along the way looks wrong.

Finally, coverage. Published comparisons are usually between models run on different subsets of
scenarios, because each lab reports what it chose to run. {{cite:liang2022helm}} measured this.
Before a deliberate effort to fix it, models were compared on only 17.9% of the same scenarios.
Taking that to 96.0% was not a box-ticking exercise. It was the condition that had to be met for
the comparisons to be real comparisons at all.

The example here makes the failure concrete. There are three models, each run on a different
subset. The reported ranking is one order. On the 25% of scenarios all three share, it is a
different order. The strongest model is reported worst, because it ran on the hardest subset.

{{cite:singh2025leaderboard}} adds the adversarial version — the case where someone gains an
unfair edge. Unequal access to a leaderboard's data lets one participant fit the test
distribution better than another. They estimate 19.2% and 20.4% of arena data went to two labs,
against 29.7% for 83 open-weight models combined. (An *open-weight* model is one whose trained
parameters are published.) The extra data gave relative gains of up to 112%, meaning scores
could more than double. Coverage differences and access differences are the same failure at
different scales: **the score partly measures the conditions under which it was collected.**

## 5. Formal Explanation

**Contamination.** Let $c(t)$ be the fraction of items present in training data at time $t$.
Let $q$ be the model's true capability on uncontaminated items. Assume a contaminated item is
always answered correctly, whatever the model's real ability. Then

$$\hat q(t) = q + (1-q)\,c(t),$$

In words: the observed score is the true score, plus a share of the questions it would have got
wrong that it now gets right because they leaked. For two models, the observed gap is
$\hat q_2 - \hat q_1 = (q_2 - q_1)(1 - c(t))$. The inflation depends on the model, but the
compression does not. The signal you can use to tell models apart is multiplied by $(1 - c)$ for
everyone equally.

**Sample size.** Suppose you compare two proportions. You want *power* $1-\beta$ — the chance of
detecting a real difference — at *significance level* $\alpha$ — the chance of a false alarm you
accept. Then the number of items needed for each model is about
$n \approx z^2 \cdot 2\bar p(1-\bar p)/d^2$ with $z =
z_{1-\alpha/2} + z_{1-\beta}$. Here the bar over p means the
average of the two scores. Put the compressed gap into that formula and you get
$n(t) \propto (1 -
c(t))^{-2}$. In plain words: a benchmark's power to tell models apart falls with the square of
the fraction of items that are still clean.

**Saturation.** Suppose each generation closes a fixed fraction $\gamma$ of the remaining
headroom, so $q_{k+1} = q_k + \gamma(1 - q_k)$. Then the gap $d_k = \gamma(1 - q_k)$ shrinks
geometrically — by the same factor each step. Meanwhile the noise term $\bar p(1-\bar p)$ shrinks
only linearly near the ceiling. The ratio between them grows, so $n$ grows. The two effects do
not cancel out.

**Lifespan.** The benchmark is usable for a question while $n(t) \le N$, where N is the number of
items the benchmark has. Since $n$ keeps rising and $N$ is fixed, there is a clear crossing time
$t^\star$. And since $n$ depends on the question through the gap $d$, the time $t^\star$ depends on
which comparison you are making. It is not a property of the benchmark alone.

**Baselines.** A raw score $s$ has no scale. Suppose you know a non-expert floor $f$ and an
expert ceiling $e$. Then the normalised quantity $(s - f)/(e - f)$ can be compared across
scenarios, and it can be negative. Ranking by the raw $s$ and ranking by the normalised value give
different orderings. Neither is simply better. They answer different questions.

**Aggregation.** Give each scenario a weight $w_i$, and let its change in score be $\delta_i$.
The aggregate gain is $\sum_i w_i \delta_i$. This is a *linear functional* — a rule that turns a
list of numbers into one number by a weighted sum. It has a large *null space*: many different
lists of changes $\delta$ give the same single number. Every other summary — headroom closed,
worst remaining gap, count below the floor — is a different rule applied to the same list. And
those rules produce different orderings.

## 6. Mathematical Foundation

Contamination inflates each score and compresses every gap:

$$\hat q(t) = q + (1-q)c(t), \qquad \hat q_2 - \hat q_1 = (q_2 - q_1)\bigl(1 - c(t)\bigr)$$ (eq:contamination-inflates-and-flattens)

At $c = 51.6\%$ (year 5), a true gap of 0.300 is observed as 0.145. In plain words: when about
half the items have leaked, the visible gap is about half the real one.

Lifespan is the point where a growing requirement crosses a fixed supply:

$$n(t) \approx \frac{z^2 \cdot 2\bar p(1-\bar p)}{\bigl[d\,(1 - c(t))\bigr]^2}, \qquad t^\star = \min\{t : n(t) > N\}$$ (eq:headroom-sets-benchmark-lifespan)

At $N = 4000$: $t^\star = 2$ for tracking generational progress, and $t^\star > 18$ for sorting
coarse tiers. Notice that $\partial t^\star/\partial N$ is logarithmic, while $\partial n/\partial d$
is quadratic. In plain words: adding items buys you time only slowly, while a shrinking gap raises
the need fast. That is why growing the benchmark loses the race.

A score's units are its human baselines:

$$\tilde s = \frac{s - f}{e - f}, \qquad \tilde s \in (-\infty, 1], \qquad \operatorname{rank}(s) \neq \operatorname{rank}(\tilde s)$$ (eq:a-score-needs-a-human-baseline)

At $s = 0.39$, $f = 0.34$, $e = 0.65$: $\tilde s = 16\%$. At $s = 0.47$, $f = 0.55$,
$e = 0.90$: $\tilde s = -23\%$. The second raw score is higher, yet its normalised score is lower,
so the two rankings disagree.

And the aggregate's null space:

$$G(\boldsymbol\delta) = \sum_i w_i \delta_i, \qquad \dim \ker G = |S| - 1$$ (eq:aggregate-hides-which-scenario-moved)

Here "ker" is the set of changes the aggregate cannot see. Its size is one less than the number
of scenarios $|S|$. So tied aggregates carry no information about which of the scenarios moved.
Three other rules applied to the same list of changes $\boldsymbol\delta$ give three different
verdicts.

## 7. Internal Mechanics

Why does contamination happen even though everyone knows about it? Because the forces that make
a benchmark good and the forces that keep it clean point in opposite directions. A benchmark is
useful in proportion to how widely it is used. It gets used by being public. And being public is
exactly what puts it in the *crawl* — the automatic sweep of the web that builds training data.
**The property that makes a benchmark valuable is the property that destroys it.** This happens
over a few years, and no amount of care by the benchmark's authors changes it.

*Decontamination checks* help less than they seem to. These checks search training corpora for
benchmark text. They find exact matches. They miss paraphrases, translations, forum posts
discussing the items, and exercises built from them. They also need access to the training
corpus, and the person most eager to run the check usually does not have it.

The saturation mechanism has a subtlety. It explains why benchmarks feel fine and then suddenly
do not. Near the ceiling, the noise term $\bar p(1-\bar p)$ *is* falling, which helps. But it
falls linearly in $(1 - \bar p)$. The gap also falls linearly, and then it gets squared. So the
net requirement grows like $1/(1-\bar p)$ — slowly at first, then very fast. A benchmark at 78%
feels usable. At 93% it feels marginal. At 98.5% it needs 63 times the items it needed at 50%.
The change from "fine" to "useless" takes only about two generations.

The baseline problem comes from how organisations work, not from technology. Measuring an expert
baseline means paying experts to sit the benchmark. That is expensive and produces no headline.
Measuring a non-expert baseline means paying non-experts to try hard. That is cheaper, but it
produces a number that makes the benchmark look easier. Neither is rewarded, so neither is done,
and scores get published without units. {{cite:rein2023gpqa}} is cited so often partly because
doing this is unusual.

The coverage problem is built into the system in the same way. Running every model on every
scenario is expensive and needs a lot of coordination. Running your own model on the scenarios
where it does well is free and makes a nicer chart. There is no central authority. So the stable
outcome is partial coverage, and partial coverage means published rankings reflect which subsets
were chosen. {{cite:liang2022helm}}'s contribution was largely to pay for the coordination. Its
17.9% figure measures what the system had produced on its own.

Finally, notice how these interact. A saturating benchmark is one where models are close
together. That is exactly when subset choice and small coverage differences flip rankings. So the
two halves of this chapter make each other worse: **an old benchmark is both less able to detect
a difference and more sensitive to which items were run**, and the two failures arrive at the same
time.

## 8. Implementation

The first listing computes a benchmark's expiry date. It models leakage as a steady yearly rate,
works out the reported scores and the gap, and then finds the year when the items needed exceed
the items available.

```python {tier=A name=contamination-inflates-and-flattens}
"""A public benchmark has a lifespan, and it is shorter than anyone plans for.

Two things happen to a benchmark after publication. Its items leak into training corpora,
so reported scores rise faster than capability does. And the frontier moves toward the
ceiling, so the difference between the models anyone cares about gets smaller.

Both effects push the same way: **the gap between two models shrinks while the noise stays
put** (eq:contamination-inflates-and-flattens), so the number of items needed to tell them
apart grows until it exceeds the number of items the benchmark has
(eq:headroom-sets-benchmark-lifespan).

This listing computes that crossing point, which is the honest definition of when a
benchmark is finished.
"""
import math

N_ITEMS = 4000
LEAK_RATE = 0.145             # per year; contamination = 1 - exp(-rate * years)
POWER_Z = 2.80                # z(0.80 power) + z(0.05 two-sided), roughly


def contamination(years):
    return 1.0 - math.exp(-LEAK_RATE * years)


def reported(true_q, years):
    """Contaminated items are answered correctly whether or not the model can."""
    c = contamination(years)
    return true_q + (1.0 - true_q) * c


print(f"A {N_ITEMS}-item benchmark. Items leak into training corpora over time.")
print()
print(f"{'years':>7}{'contaminated':>15}", end="")
for q in (0.40, 0.55, 0.70):
    print(f"{('true ' + format(q, '.2f')):>13}", end="")
print(f"{'A vs C gap':>13}")
print("-" * 74)
tab = {}
for y in (0, 1, 2, 3, 5, 8):
    c = contamination(y)
    row = [reported(q, y) for q in (0.40, 0.55, 0.70)]
    tab[y] = (c, row, row[2] - row[0])
    print(f"{y:>7}{c:>15.1%}", end="")
    for v in row:
        print(f"{v:>13.3f}", end="")
    print(f"{row[2] - row[0]:>13.3f}")

print()
print("Every model looks better every year without improving, and the space")
print("between them closes.")

print()
print()
print("What that does to the sample size needed to separate two models.")
print()


def n_needed(p1, p2):
    """Two-proportion comparison, 80% power, alpha 0.05."""
    d = abs(p2 - p1)
    if d < 1e-9:
        return float("inf")
    p = (p1 + p2) / 2.0
    return (POWER_Z ** 2) * 2.0 * p * (1 - p) / (d ** 2)


print(f"{'years':>7}{'reported gap':>15}{'items needed':>15}"
      f"{'benchmark has':>16}{'usable?':>10}")
print("-" * 63)
life = {}
for y in (0, 1, 2, 3, 5, 8, 12, 18):
    c = contamination(y)
    a, b = reported(0.55, y), reported(0.70, y)
    n = n_needed(a, b)
    life[y] = (b - a, n)
    print(f"{y:>7}{b - a:>15.3f}{n:>15.0f}{N_ITEMS:>16}"
          f"{('yes' if n <= N_ITEMS else 'no'):>10}")

dead = min((y for y in (0, 1, 2, 3, 5, 8, 12, 18) if life[y][1] > N_ITEMS),
           default=None)
print()
print("for a gap this coarse the benchmark survives "
      + (f"until year {dead}" if dead else "past year 18"))

print()
print()
print("Saturation does the same thing independently, with no contamination at all.")
print()
print(f"{'frontier score':>16}{'next model':>13}{'true gap':>11}"
      f"{'items needed':>15}{'vs at 0.50':>13}")
print("-" * 68)
STEP = 0.045
sat = {}
base = None
for f in (0.50, 0.65, 0.78, 0.87, 0.93, 0.965, 0.985):
    nxt = min(0.999, f + STEP * (1 - f) / 0.5)
    n = n_needed(f, nxt)
    if base is None:
        base = n
    sat[f] = (nxt, nxt - f, n)
    print(f"{f:>16.3f}{nxt:>13.3f}{nxt - f:>11.4f}{n:>15.0f}{n / base:>12.1f}x")

print()
print("A fixed fraction of remaining headroom is a shrinking absolute gain,")
print("and sample size goes as one over the gap squared.")

print()
print()
print("Both effects together: benchmark lifespan against the frontier it tracks.")
print()
print(f"{'year':>6}{'contamination':>16}{'frontier':>11}{'true step':>12}"
      f"{'observed step':>16}{'items needed':>15}{'usable?':>10}")
print("-" * 86)
front = 0.52
both = {}
for y in range(0, 9):
    c = contamination(y)
    nxt = front + STEP * (1 - front) / 0.5
    obs_a, obs_b = reported(front, y), reported(min(nxt, 0.999), y)
    n = n_needed(obs_a, obs_b)
    both[y] = (c, front, nxt - front, obs_b - obs_a, n)
    print(f"{y:>6}{c:>16.1%}{front:>11.3f}{nxt - front:>12.4f}"
          f"{obs_b - obs_a:>16.4f}{n:>15.0f}"
          f"{('yes' if n <= N_ITEMS else 'no'):>10}")
    front = nxt
dead_gen = min((y for y in both if both[y][4] > N_ITEMS), default=None)
print()
print(f"for one generation of progress it survives until year {dead_gen}")

print()
print()
print("What each remedy buys, at year 5.")
print()
Y = 5
c5 = contamination(Y)
f5 = both[Y][1]
n5 = both[Y][4]
print(f"{'remedy':>32}{'items needed':>15}{'vs nothing':>13}{'cost':>22}")
print("-" * 82)
REMEDIES = [
    ("nothing", n5, "zero"),
    ("grow the benchmark 4x", n5, "4x labelling"),
    ("hold out a private split", n_needed(f5, f5 + both[Y][2]), "one-time"),
    ("regenerate items annually",
     n_needed(reported(f5, 1), reported(f5 + both[Y][2], 1)), "annual labelling"),
    ("raise difficulty (reset headroom)",
     n_needed(0.39, 0.39 + STEP * (1 - 0.39) / 0.5), "a new benchmark"),
]
rem = {}
for name, n, cost in REMEDIES:
    rem[name] = n
    print(f"{name:>32}{n:>15.0f}{n5 / n:>12.1f}x{cost:>22}")

print()
print(f"note: growing the benchmark changes what {N_ITEMS} means, not what is needed.")

print(f"""
The contamination table is the mechanism and the last column is the finding. A model with
true capability {0.40:.2f} reports {tab[5][1][0]:.3f} after five years without having
learned anything, and one at {0.70:.2f} reports {tab[5][1][2]:.3f}. The gap between them
falls from {tab[0][2]:.3f} to {tab[5][2]:.3f}.

That compression is the part that matters. Score inflation on its own is annoying and
correctable -- everyone knows the numbers are optimistic. **The gap shrinking is not
correctable**, because it is the signal (eq:contamination-inflates-and-flattens), and it
shrinks by exactly the contaminated fraction.

The sample-size table converts that into a date. Separating a {0.55:.2f} model from a
{0.70:.2f} model needs {life[0][1]:.0f} items at release and {life[18][1]:.0f} in year 18,
because the required count goes as one over the gap squared. For a gap that coarse, a
{N_ITEMS}-item benchmark survives past year 18.

That is the reassuring version, and it is why benchmarks feel durable. It is also the wrong
question, because nobody is choosing between a {0.55:.2f} model and a {0.70:.2f} one -- the
comparisons that matter are between this generation and the last.

The saturation table shows the same failure arriving without any contamination at all.
Suppose each model generation closes a fixed fraction of the remaining headroom -- a
reasonable model of progress. At a frontier of {0.50:.2f} that is a
{sat[0.50][1]:.4f} gain needing {sat[0.50][2]:.0f} items; at {0.965:.3f} it is
{sat[0.965][1]:.4f} needing {sat[0.965][2]:.0f} --
**{sat[0.965][2] / sat[0.50][2]:.0f} times as many** (eq:headroom-sets-benchmark-lifespan).

The two mechanisms are independent and they compound. The combined table walks a frontier
from {0.52:.2f} upward while contamination accumulates, and the items needed to detect one
generation's progress goes from {both[0][4]:.0f} in year 0 to {both[8][4]:.0f} in year 8.

Against {N_ITEMS} items, the benchmark can do it in years 0 and 1 and cannot from
**year {dead_gen}** onward.

So the useful definition is conditional on the question: **a benchmark is finished when the
sample size it would need exceeds the sample size it has**, and the year that happens is
{dead_gen} for tracking progress and past 18 for sorting coarse tiers. Both numbers are
computable in advance from a leak-rate estimate; the second is the one that gets quoted and
the first is the one that governs whether a leaderboard means anything.

The remedies table is where this becomes a decision rather than an observation, and the
first two rows are the important ones. **Growing the benchmark does not help.** Quadrupling
the item count leaves the required count exactly where it was -- it changes what you have,
not what you need, and it is the intervention teams reach for because it is the one that
feels like effort.

A private held-out split removes contamination entirely and takes the requirement to
{rem['hold out a private split']:.0f} items -- a
{n5 / rem['hold out a private split']:.1f}x improvement for a one-time cost, and the best
return per unit of effort on the list. Annual regeneration reaches only
{rem['regenerate items annually']:.0f} for a *recurring* cost, because a set regenerated
last year has already absorbed a year of leakage.

And the last row is the honest one. Raising difficulty so the frontier sits back at
{0.39:.2f} needs {rem['raise difficulty (reset headroom)']:.0f} items --
{n5 / rem['raise difficulty (reset headroom)']:.0f} times better than anything else -- and
it is not a repair. It is a new benchmark, which is why the field keeps building them, and
why each new one is harder than the last by construction rather than by ambition.

Two cautions. The leak rate here is a parameter and nobody publishes theirs, so the dates
above are arithmetic on an estimate; the *shape* is robust and the year is not. And this
listing measures only whether two models can be *separated*, which is a lower bar than
whether the separation means anything -- ch:ev-llm-benchmarks' second listing takes up what
the score is measuring in the first place.""")
```

## 9. Practical Example

Here is a 4,000-item benchmark leaking into training corpora:

```
  years   contaminated    true 0.40    true 0.55    true 0.70   A vs C gap
--------------------------------------------------------------------------
      0           0.0%        0.400        0.550        0.700        0.300
      2          25.2%        0.551        0.663        0.776        0.224
      3          35.3%        0.612        0.709        0.806        0.194
      5          51.6%        0.709        0.782        0.855        0.145
      8          68.7%        0.812        0.859        0.906        0.094
```

Every model looks better every year without improving. Meanwhile **the gap closes from 0.300 to
0.094** ({{eq:contamination-inflates-and-flattens}}). Inflation is a bias you can subtract. The gap
is the signal, and that is what you lose.

```
  years   reported gap   items needed   benchmark has   usable?
---------------------------------------------------------------
      0          0.150            163            4000       yes
      5          0.073            442            4000       yes
     12          0.026           1391            4000       yes
     18          0.011           3456            4000       yes
```

For a gap that large, the benchmark survives past year 18. That is the reassuring version, and it
answers the wrong question. Nobody is choosing between a 0.55 model and a 0.70 model. The real
choices are between models much closer together.

```
  frontier score   next model   true gap   items needed   vs at 0.50
--------------------------------------------------------------------
           0.500        0.545     0.0450           1932         1.0x
           0.780        0.800     0.0198           6638         3.4x
           0.930        0.936     0.0063          24644        12.8x
           0.985        0.986     0.0013         121481        62.9x
```

This is saturation alone, with no contamination: **26× the items at a 0.965 frontier, 63× at
0.985** ({{eq:headroom-sets-benchmark-lifespan}}). In plain words: once the best models are near
perfect, you need dozens of times more questions to see the next small step.

```
  year   contamination   frontier   true step   observed step   items needed   usable?
--------------------------------------------------------------------------------------
     0            0.0%      0.520      0.0432          0.0432           2086       yes
     1           13.5%      0.563      0.0393          0.0340           3127       yes
     2           25.2%      0.603      0.0358          0.0268           4450        no
     5           51.6%      0.700      0.0270          0.0131          10978        no
     8           68.7%      0.774      0.0203          0.0064          24361        no
```

Here both effects compound. **The benchmark stops tracking generational progress in year 2**,
even though it survives past year 18 for coarse tiers. The lifespan is a property of the
question, not of the benchmark.

```
                          remedy   items needed   vs nothing                  cost
----------------------------------------------------------------------------------
                         nothing          10978         1.0x                  zero
           grow the benchmark 4x          10978         1.0x          4x labelling
        hold out a private split           4406         2.5x              one-time
       regenerate items annually           5369         2.0x      annual labelling
raise difficulty (reset headroom)           1265         8.7x       a new benchmark
```

**Growing the benchmark buys nothing.** It changes what you have, not what you need. A private
held-out split gives 2.5× for a one-time cost. And the 8.7× row is not a repair. It is a new
benchmark, which is why the field keeps building them.

The second listing asks what the number means while it is still valid. It adds expert and
non-expert baselines to each scenario, compares two models with the same aggregate gain, and
shows how unequal coverage changes a ranking.

```python {tier=A name=a-score-needs-a-human-baseline}
"""A benchmark score has no scale until somebody measures a human on the same items.

39% sounds bad. 72% sounds good. Neither statement is meaningful without knowing what a
domain expert scores on the same questions -- and cite:rein2023gpqa is the standard example
of supplying that: experts reach 65%, skilled non-experts with unrestricted web access
reach 34% (eq:a-score-needs-a-human-baseline).

The second problem is aggregation. A suite reports one number over many scenarios, and two
models with the same aggregate gain can have improved on completely different things
(eq:aggregate-hides-which-scenario-moved).

And underneath both, cite:liang2022helm's coverage result: before a deliberate effort,
models were compared on 17.9% of the same scenarios, which means most published comparisons
were between different measurements.
"""
# (scenario, weight, base model score, non-expert baseline, expert baseline)
SCENARIOS = [
    ("factual recall",       0.14, 0.81, 0.42, 0.94),
    ("multi-step reasoning", 0.16, 0.54, 0.31, 0.88),
    ("code generation",      0.13, 0.63, 0.22, 0.91),
    ("summarisation",        0.11, 0.77, 0.61, 0.86),
    ("graduate science",     0.09, 0.39, 0.34, 0.65),
    ("legal reasoning",      0.10, 0.58, 0.36, 0.83),
    ("tool use",             0.14, 0.47, 0.55, 0.90),
    ("long-context recall",  0.13, 0.71, 0.48, 0.92),
]

base = {n: s for n, w, s, ne, ex in SCENARIOS}
weight = {n: w for n, w, s, ne, ex in SCENARIOS}
nonexp = {n: ne for n, w, s, ne, ex in SCENARIOS}
expert = {n: ex for n, w, s, ne, ex in SCENARIOS}
agg = sum(weight[n] * base[n] for n in base)

print(f"An eight-scenario suite. Aggregate score: {agg:.4f}")
print()
print(f"{'scenario':>22}{'weight':>9}{'score':>8}{'non-expert':>13}"
      f"{'expert':>9}{'headroom':>11}{'% closed':>11}")
print("-" * 83)
for n, w, s, ne, ex in SCENARIOS:
    head = ex - s
    closed = (s - ne) / (ex - ne) if ex > ne else 1.0
    print(f"{n:>22}{w:>9.2f}{s:>8.3f}{ne:>13.3f}{ex:>9.3f}"
          f"{head:>11.3f}{closed:>11.0%}")

print()
print("The raw-score ranking and the headroom-closed ranking are different")
print("orderings of the same table.")
print()
by_raw = sorted(base, key=lambda n: -base[n])
by_closed = sorted(base, key=lambda n:
                   -((base[n] - nonexp[n]) / (expert[n] - nonexp[n])))
print(f"{'rank':>6}{'by raw score':>24}{'by headroom closed':>26}")
print("-" * 56)
for i in range(len(SCENARIOS)):
    print(f"{i + 1:>6}{by_raw[i]:>24}{by_closed[i]:>26}")

print()
print()
print("Two models with the same aggregate gain, improving different things.")
print()
MODEL_A = {"tool use": 0.14, "multi-step reasoning": 0.11}
MODEL_B = {"factual recall": 0.10, "summarisation": 0.08,
           "long-context recall": 0.07, "code generation": 0.02,
           "legal reasoning": 0.02}


def gain(deltas):
    return sum(weight[n] * d for n, d in deltas.items())


print(f"{'model':>9}{'scenarios improved':>21}{'aggregate gain':>17}"
      f"{'new aggregate':>16}")
print("-" * 63)
for name, d in (("A", MODEL_A), ("B", MODEL_B)):
    g = gain(d)
    print(f"{name:>9}{len(d):>21}{g:>17.4f}{agg + g:>16.4f}")

print()
print("Same headline movement. Four defensible summaries of the same pair.")
print()


def closed(n, d=0.0):
    s = min(0.999, base[n] + d)
    return (s - nonexp[n]) / (expert[n] - nonexp[n])


print(f"{'summary':>36}{'model A':>12}{'model B':>12}{'says':>10}")
print("-" * 70)
summ = {}
for label, f in (
        ("aggregate gain",
         lambda d: gain(d)),
        ("weighted headroom closed",
         lambda d: sum(weight[n] * (closed(n, d.get(n, 0.0)) - closed(n))
                       for n in base)),
        ("worst remaining gap to expert",
         lambda d: max(expert[n] - min(0.999, base[n] + d.get(n, 0.0))
                       for n in base)),
        ("scenarios below non-expert",
         lambda d: float(sum(1 for n in base
                             if base[n] + d.get(n, 0.0) < nonexp[n]))),
):
    a, b = f(MODEL_A), f(MODEL_B)
    summ[label] = (a, b)
    if abs(a - b) < 1e-3:
        verdict = "tie"
    elif label == "worst remaining gap to expert":
        verdict = "A" if a < b else "B"
    elif label == "scenarios below non-expert":
        verdict = "A" if a < b else "B"
    else:
        verdict = "A" if a > b else "B"
    print(f"{label:>36}{a:>12.4f}{b:>12.4f}{verdict:>10}")

print()
print("Three different answers from four summaries, and only the first is")
print("ever reported.")

print()
print()
print("Where each model's aggregate gain actually came from.")
print()
print(f"{'scenario':>22}{'A contributes':>16}{'share of A':>13}"
      f"{'B contributes':>16}{'share of B':>13}")
print("-" * 80)
ga, gb = gain(MODEL_A), gain(MODEL_B)
for n, w, s, ne, ex in SCENARIOS:
    ca = weight[n] * MODEL_A.get(n, 0.0)
    cb = weight[n] * MODEL_B.get(n, 0.0)
    print(f"{n:>22}{ca:>16.4f}{ca / ga:>13.0%}{cb:>16.4f}{cb / gb:>13.0%}")

top_a = max(MODEL_A, key=lambda n: weight[n] * MODEL_A[n])
top_b = max(MODEL_B, key=lambda n: weight[n] * MODEL_B[n])
sh_a = weight[top_a] * MODEL_A[top_a] / ga
sh_b = weight[top_b] * MODEL_B[top_b] / gb
print()
print(f"largest single contributor: A {sh_a:.0%} ({top_a}), "
      f"B {sh_b:.0%} ({top_b})")

print()
print()
print("And the coverage problem: three models evaluated on different subsets.")
print()
COVER = {
    "model P": ["factual recall", "summarisation", "long-context recall",
                "code generation", "tool use"],
    "model Q": ["multi-step reasoning", "graduate science", "legal reasoning",
                "tool use", "code generation"],
    "model R": ["factual recall", "summarisation", "code generation",
                "multi-step reasoning", "tool use"],
}
SKILL = {"model P": 0.00, "model Q": 0.09, "model R": 0.05}
print(f"{'model':>10}{'true skill offset':>20}{'reported mean':>16}"
      f"{'reported rank':>16}{'scenarios':>12}")
print("-" * 74)
rep = {}
for m, sc in COVER.items():
    uniq = sorted(set(sc))
    rep[m] = sum(min(0.999, base[n] + SKILL[m]) for n in uniq) / len(uniq)
order = sorted(rep, key=lambda m: -rep[m])
for m in COVER:
    print(f"{m:>10}{SKILL[m]:>20.2f}{rep[m]:>16.4f}"
          f"{order.index(m) + 1:>16}{len(set(COVER[m])):>12}")

common = set.intersection(*[set(v) for v in COVER.values()])
print()
print(f"common scenarios across all three: {len(common)} of {len(SCENARIOS)} "
      f"({len(common) / len(SCENARIOS):.1%})")
print()
fair = {m: sum(min(0.999, base[n] + SKILL[m]) for n in common) / len(common)
        for m in COVER}
forder = sorted(fair, key=lambda m: -fair[m])
print(f"{'model':>10}{'on common set':>16}{'fair rank':>12}"
      f"{'reported rank':>16}{'moved':>8}")
print("-" * 62)
for m in COVER:
    print(f"{m:>10}{fair[m]:>16.4f}{forder.index(m) + 1:>12}"
          f"{order.index(m) + 1:>16}"
          f"{order.index(m) - forder.index(m):>8}")

print(f"""
The scenario table is where the chapter's first point lives, in the last two columns.
`graduate science` reports {base['graduate science']:.3f}, which reads as a failure. Against
a non-expert baseline of {nonexp['graduate science']:.3f} and an expert ceiling of
{expert['graduate science']:.3f} it has closed
{(base['graduate science'] - nonexp['graduate science']) / (expert['graduate science'] - nonexp['graduate science']):.0%}
of the available distance (eq:a-score-needs-a-human-baseline).

`tool use` reports {base['tool use']:.3f} -- higher -- and has closed
{(base['tool use'] - nonexp['tool use']) / (expert['tool use'] - nonexp['tool use']):.0%},
because it is *below the non-expert baseline*. A number that looks better is describing a
system that is worse than an untrained human at the task.

Without the two human columns those two rows are 0.39 and 0.47 and the ordering is obvious
and wrong. **A benchmark score is a raw measurement and the baselines are its units**, which
is why cite:rein2023gpqa's decision to measure experts and non-experts under the same
conditions matters more than its headline difficulty.

The two rankings confirm it. Sorting by raw score and sorting by headroom closed produce
different orders of the same eight rows, and a roadmap built from the first is aimed at the
scenarios where the model is already doing well relative to what is achievable.

The model-comparison table is the aggregation problem. Model A improves
{len(MODEL_A)} scenarios and model B improves {len(MODEL_B)}, and the aggregate moves by
{ga:.4f} and {gb:.4f} -- **indistinguishable in the headline**
(eq:aggregate-hides-which-scenario-moved).

The four-summary table is the uncomfortable part. By the aggregate the two models are
tied -- {summ['aggregate gain'][0]:.4f} against {summ['aggregate gain'][1]:.4f}.

Measured as *headroom closed*, B is ahead
({summ['weighted headroom closed'][1]:.4f} against
{summ['weighted headroom closed'][0]:.4f}), because points are cheapest in headroom terms
exactly where headroom is smallest: improving a scenario already near its ceiling closes a
larger *fraction* of what remained.

Measured by the worst remaining gap to expert, A is ahead
({summ['worst remaining gap to expert'][0]:.2f} against
{summ['worst remaining gap to expert'][1]:.2f}), because A attacked what was furthest
behind. And by scenarios still below the non-expert baseline, A leaves
{summ['scenarios below non-expert'][0]:.0f} and B leaves
{summ['scenarios below non-expert'][1]:.0f} -- B never touched `tool use`, so it ships a
suite containing a task the model does worse than an untrained human.

**Four defensible summaries, three different answers, and only the first one is ever
reported.** That is worth sitting with, because the usual reaction to a hidden aggregate is
"report a better aggregate," and this table says there is no better aggregate -- there are
questions, and each summary answers one.

There is a Goodhart consequence hiding in the headroom row that is worth naming. If a team
optimises the aggregate, points are cheapest where the model is already strong, so the
optimisation pushes effort toward scenarios that are nearly finished and away from the ones
that are far behind. **The suite rewards polishing**, and no individual decision inside that
process looks wrong.

The contribution table says something further that the aggregate cannot. Model A's gain is
{sh_a:.0%} concentrated in `{top_a}` and model B's is {sh_b:.0%} in `{top_b}`, spread across
{len(MODEL_B)} scenarios. Report the aggregate alone and a reader assumes broad improvement
in both cases; one of them is broad and the other is two scenarios, and those are different
claims about what the model can now do.

**The decomposition costs nothing** -- it is the same numbers, not summed -- and almost no
report includes it.

The coverage table is the third failure and it is cite:liang2022helm's contribution.
Three models are evaluated on overlapping but different scenario subsets, which is how
public comparison actually works when each lab reports what it chose to run. The reported
ranking is {' > '.join(order)}.

On the {len(common)} scenarios all three actually share -- {len(common) / len(SCENARIOS):.0%}
of the suite -- the ranking is {' > '.join(forder)}.

Model Q reports worst and is best on the shared items; it is the strongest model in the
table and it ran on the hardest subset. The reported ordering is partly a fact about which
scenarios each model was run on. That is
the whole of cite:liang2022helm's coverage argument: taking coverage from
{0.179:.1%} to {0.960:.1%} was not a completeness exercise, it was **the precondition for the
comparisons to be comparisons at all.**

And cite:singh2025leaderboard's audit adds the adversarial version of the same point.
Unequal access to a leaderboard's data lets one participant fit the evaluation distribution
better than another, with relative gains reported up to {1.12:.0%} on the arena
distribution. Coverage differences and access differences are the same failure at different
scales: **the score partly measures the conditions under which it was collected.**

One thing to keep hold of. None of this says benchmarks are useless -- it says a benchmark
number is a measurement that has not yet been given units, a decomposition, or a matched
comparison set. All three are cheap. Two of them are free.""")
```

```
              scenario   weight   score   non-expert   expert   headroom   % closed
-----------------------------------------------------------------------------------
        factual recall     0.14   0.810        0.420    0.940      0.130        75%
  multi-step reasoning     0.16   0.540        0.310    0.880      0.340        40%
      graduate science     0.09   0.390        0.340    0.650      0.260        16%
              tool use     0.14   0.470        0.550    0.900      0.430       -23%
   long-context recall     0.13   0.710        0.480    0.920      0.210        52%
```

`graduate science` at **0.390** has closed **16%** of the distance to the expert. `tool use` at
**0.470** — a higher number — has closed **−23%**, because it is below the non-expert baseline
({{eq:a-score-needs-a-human-baseline}}). **The higher number describes the worse situation**, and
nothing in the raw report says so.

```
    model   scenarios improved   aggregate gain   new aggregate
---------------------------------------------------------------
        A                    2           0.0372          0.6548
        B                    5           0.0365          0.6541

                             summary     model A     model B      says
----------------------------------------------------------------------
                      aggregate gain      0.0372      0.0365       tie
            weighted headroom closed      0.0869      0.0908         B
       worst remaining gap to expert      0.2900      0.4300         A
          scenarios below non-expert      0.0000      1.0000         A
```

**Four reasonable summaries, three different answers**
({{eq:aggregate-hides-which-scenario-moved}}), and only the first is ever reported. Note the
Goodhart consequence in row two. Points are cheapest in headroom terms where headroom is smallest.
So **optimising the aggregate rewards polishing** what is already strong.

```
     model   true skill offset   reported mean   reported rank   scenarios
--------------------------------------------------------------------------
   model P                0.00          0.6780               2           5
   model Q                0.09          0.6120               3           5
   model R                0.05          0.6940               1           5

common scenarios across all three: 2 of 8 (25.0%)

     model   on common set   fair rank   reported rank   moved
--------------------------------------------------------------
   model P          0.5500           3               2      -1
   model Q          0.6400           1               3       2
   model R          0.6000           2               1      -1
```

The strongest model reports worst, because it ran on the hardest subset. This is
{{cite:liang2022helm}}'s coverage argument: **going from 17.9% → 96.0% was the precondition for the
comparisons to be comparisons**. {{cite:singh2025leaderboard}}'s **112%** is the adversarial
version of the same point.

## 10. Production Considerations

Estimate your benchmark's expiry date before you adopt it. Multiply out the leak rate and the gap
size and you get a year. That year usually comes sooner than the benchmark's current age.

Hold out a private split from day one. It is the cheapest remedy on the list. You must create it
before publication, not after you start to suspect contamination.

Stop growing benchmarks to extend their life. Four times the labelling buys a fraction of a year
against a requirement that grows quadratically.

Measure expert and non-expert baselines on your own evaluation scenarios. Two afternoons of human
time give every score in your report the units it currently lacks.

Publish the per-scenario breakdown next to every aggregate. It is the same numbers, just not
summed. It is what tells a broad improvement apart from a change in two scenarios.

Report at least two summaries — one aggregate and one worst-case. They will disagree, and the
disagreement is information.

Compare models only on the scenarios all of them ran. If that set is small, say how small.
Otherwise the reported ranking is partly a ranking of which subsets were chosen.

## 11. Common Mistakes

**Treating contamination as inflation only.** You can subtract the inflation. You cannot undo the
gap compression.

**Growing the benchmark to keep it alive.** That changes the supply, not the requirement, and the
requirement grows quadratically.

**Quoting a score without a human baseline.** Without one, 39% and 47% rank the wrong way round.

**Reading a tied aggregate as a tie.** Here, four summaries of the same pair of models give three
different answers.

**Comparing across incomplete coverage.** In the example, the reported ordering flips on the
shared 25%.

**Assuming a benchmark's lifespan belongs to the benchmark.** It belongs to the comparison: 18+
years for coarse tiers, 2 years for generational progress.

## 12. Failure Modes

**A leaderboard that stops moving.** Every frontier model scores within a point of every other.
That looks like the models have converged. In fact the benchmark has run out of resolution, like a
scale that can no longer tell two weights apart.

**A roadmap aimed at the raw-score ranking.** Effort goes to the scenarios with the highest scores.
Those are the ones nearest their ceilings, where there is least left to gain.

**A capability below the non-expert floor shipped as good enough.** The scenario reported 0.47,
and nobody measured what an untrained human scores.

**An aggregate improvement that is really one scenario.** The report says the model got better.
The truth is that one scenario moved, and the reader cannot tell.

**A ranking that flips on a fair subset.** Two labs each ran the scenarios that suited them, and
the published comparison records their choices.

**A decontamination check that finds nothing.** An exact-match search over a corpus you do not
control, reported as proof that the data is clean.

## 13. Alternatives

**Private held-out evaluation.** Contamination cannot happen if the items were never published.
This is the strongest remedy. Its cost is that outsiders cannot repeat your evaluation.

**Continuously regenerated items.** You create fresh items each cycle, from a generator or a live
stream of new material. This removes contamination. But it raises a new question: are this
cycle's items comparable to last cycle's?

**Execution-graded tasks.** This is {{ch:ev-why-hard}}'s escape route, used at benchmark scale.
You grade the model by running its output — for example on real code repositories with real test
suites — so the answer cannot be memorised as a string. Contamination still helps the model, but
it helps less.

**Pairwise preference arenas.** You rank models by which one humans prefer in head-to-head
comparisons, rather than by a fixed set of items. There is no saturation ceiling. But, as
{{cite:singh2025leaderboard}} shows, there is a different set of distortions caused by unequal
access to data.

**Capability-specific test suites.** You use many small, targeted evaluations instead of one
score. They are harder to game and harder to summarise. They are also the only form that fully
survives the aggregation criticism above.

## 14. Evaluation

Estimate your leak rate. One way is to give a model the first part of a benchmark item and see
whether it completes the rest. This is imperfect, but it gives a number, which beats assuming
zero.

Compute how many items you need to detect your expected gain from one generation to the next.
Compare that with your benchmark's size. If the need is bigger, the benchmark is already retired,
and nobody has said so.

Measure expert and non-expert baselines for your top three scenarios. Then republish every past
score with those units.

Publish the per-scenario breakdown for every aggregate you report. Also publish the ordering
under at least one other summary.

For any outside comparison you rely on, find the subset of scenarios all models share. Then
recompute the ranking on that subset.

## 15. Advanced Concepts

The contamination model here assumes a leaked item is answered correctly with probability one.
That overstates the effect for hard items and understates it for easy ones. Real *memorisation*
is partial. It depends on how many times the item appeared, in what form, and how distinctive it
is. Correcting for this shrinks the inflation term. Importantly, it leaves the *compression*
result nearly intact. Compression depends on leaked items becoming uninformative, not on them
being answered perfectly. An item that every model gets right 85% of the time tells models apart
almost as poorly as one every model always gets right. **The result that matters survives the
assumption that looks most doubtful.** That is worth checking before you dismiss the model.

There is an *identification problem* under the whole chapter — a case where the data cannot tell
two or more causes apart — and no amount of care solves it. Rising scores fit with rising
capability, rising contamination, and rising tuning to that specific benchmark. A single
benchmark cannot separate the three. Only two clean separations are available. One is a private
held-out split tested at the same time, which isolates contamination. The other is a *transfer
task* — a task the model was not tuned for — which isolates benchmark-specific fitting. Both are
cheap. Neither is standard. Their absence is why the field argues about whether progress is real
instead of measuring it.

The aggregation result connects to {{ch:ev-classical-metrics}} more tightly than the two chapters
suggest. There, a metric implied a cost ratio nobody had chosen. Here, a set of weights implies a
*scenario* importance ranking nobody has chosen. Suite weights are almost always set by item
counts or by round numbers. So the aggregate carries a judgement about importance that arrived by
accident. The remedy is the same in both cases: state the weights as a decision and defend them.
And it gets skipped for the same reason: it makes visible a judgement that was more comfortable
left hidden.

Finally, the way saturation and coverage interact deserves more attention than it gets. As a
benchmark saturates, models bunch together. Bunched-up models are exactly where a small coverage
difference flips a ranking. So the two failures are not separate risks you can manage one at a
time. **An old benchmark is at the same time less able to detect a difference and more sensitive
to which items were run.** Any leaderboard that has been running for years suffers from both at
once, and you should read its rankings with that in mind.

## 16. Connection to Previous Chapters

{{eq:evaluation-sets-decay-silently}} from {{ch:ops-prompt-versioning}} is the private-set
counterpart of this chapter's contamination result. Coverage falls, the reported number does not
move, and nothing warns you.

{{eq:auc-averages-over-thresholds-you-will-not-use}} from {{ch:ev-classical-metrics}} comes back
here as {{eq:aggregate-hides-which-scenario-moved}}. Both are averages over conditions that are
correct, yet silent about the condition you are actually in.

{{eq:metric-choice-manufactures-the-finding}} from {{ch:ev-why-hard}} is about the scoring
function. This chapter is about the item set and how it decays. The two failures stack on top of
each other.

{{cite:hendrycks2020mmlu}}'s *calibration* finding — about whether a model's confidence matches
how often it is right — is still the most durable result attached to the benchmark most exposed
to this chapter's arithmetic. That coincidence is worth noticing: the part that ages best is the
part nobody quotes.

## 17. Exercises

1. Estimate the leak rate for a benchmark you use. Then compute its expiry date for the gain you
   expect from one generation to the next.

2. Compute the items needed to detect a 2-point difference at your current frontier score.
   How does that change at a frontier 10 points higher?

3. Measure a non-expert baseline on ten items from one of your evaluation scenarios. How many of
   your reported scores change meaning?

4. Break your last aggregate improvement down by scenario. What share came from the largest
   single contributor?

5. Model partial memorisation, where a leaked item is answered correctly with probability
   $m < 1$. Show how much of {{sec:15-advanced-concepts}}'s compression result survives.

## 18. Interview Questions

1. Our model scores 72% on this benchmark. Is that good?

2. Why does contamination hurt more than the score inflation suggests?

3. We are doubling our benchmark to keep it useful. Will that work?

4. Two models tie on the aggregate. What do you ask next?

5. Why can two labs' published scores not be compared directly?

6. When should a benchmark be retired, and how would you compute the date?

## 19. Research Questions

1. What are the real leak rates for widely used benchmarks? How do they vary with where the
   benchmark was published and what format its items take?

2. On aging benchmarks, how much of the gap compression comes from contamination and how much
   from saturation? Can you separate the two just by observing results?

3. Can you fit a partial-memorisation model from the pattern of a model's answers, without access
   to its training corpus?

4. How sensitive are published leaderboard rankings to the shared-scenario subset, measured
   across the major public leaderboards?

## 20. Chapter Summary

Benchmarks expire, and you can compute the expiry date in advance.

Contamination inflates every score. More importantly, it compresses every gap by exactly the
contaminated fraction. A true gap of **0.300** reads as **0.145** after five years
({{eq:contamination-inflates-and-flattens}}). The items you need go as one over the gap squared.
So a 4,000-item benchmark that needs **2,086** items at release needs **24,361** by year eight.
It **stops tracking generational progress in year 2**, while staying fine for coarse comparisons
past year 18 ({{eq:headroom-sets-benchmark-lifespan}}). Saturation does the same on its own:
**26×** the items at a 0.965 frontier. **Growing the benchmark buys nothing.** A private held-out
split gives 2.5× for a one-time cost.

What the score means is a separate problem. A scenario at **0.390** has closed **16%** of the
distance from non-expert to expert. One at **0.470** has closed **−23%**, because it is below the
non-expert floor ({{eq:a-score-needs-a-human-baseline}}). The higher number is the worse
situation. Aggregates hide which scenario moved. Four reasonable summaries of two tied models give
**three different answers** ({{eq:aggregate-hides-which-scenario-moved}}). And optimising the
aggregate rewards polishing what is already strong.

Rankings also partly measure coverage. {{cite:liang2022helm}} found only **17.9%** shared coverage
before a deliberate effort. In this chapter's example, the reported ranking flips on the **25%**
of scenarios all three models share. The strongest model is reported worst because it ran the
hardest subset.

The uncomfortable conclusion is that these failures arrive together. An old benchmark is at the
same time less able to detect a difference and more sensitive to which items were run. So the
leaderboards that have run longest — and so earn the most trust — are the ones whose rankings mean
least. Trust in a benchmark builds up on exactly the same schedule as its information decays.

Carry forward two rules: **compute the expiry date**, and remember that **a score without a human
baseline has no units**.

## 21. Further Reading

- {{cite:liang2022helm}} — the coverage argument, and the measurement of what partial coverage
  had produced.
- {{cite:rein2023gpqa}} — expert and non-expert baselines measured under the same conditions,
  which is what gives a score its units.
- {{cite:singh2025leaderboard}} — the adversarial version of the coverage problem, with the data
  shares and the gains that extra data can buy.
- {{cite:hendrycks2020mmlu}} — the benchmark this chapter's arithmetic is most often applied to,
  and a calibration result that has outlasted its accuracy figure.
- {{cite:card2020power}} — the power analysis every sample-size claim here rests on, applied to
  standard practice in language-processing evaluation.
