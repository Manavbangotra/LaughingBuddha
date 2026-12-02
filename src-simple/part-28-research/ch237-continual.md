---
id: res-continual
number: 237
part: XXVIII
tier: full
status: draft
requires: [evaluation-sets-decay-silently, rollback-restores-code-not-state,
           test-time-compute-has-a-ceiling-training-does-not,
           reproducibility-is-a-product-over-artefacts]
provides: [plasticity-and-retention-are-one-dial,
           update-cadence-has-an-interior-optimum,
           self-training-improves-only-the-verifiable-fraction,
           collapse-rate-is-set-by-the-real-data-fraction]
citations: [gama2014, kirkpatrick2017ewc, zelikman2022star, wang2023selfinstruct]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Show that *plasticity* and *retention* are one setting, not two separate goals. Plasticity is how
  readily a model learns new things. Retention is how well it keeps what it already knew.
- Compare continual-learning *regularisers* by how much of each they keep. A regulariser is an
  extra rule added to training to stop the model changing in unwanted ways.
- Compute the total cost of an update *cadence* (how often you retrain) from three parts:
  staleness, update cost and regression risk. You will also find the best cadence, which lies in
  the middle rather than at either extreme.
- Derive the ceiling of a *self-improvement loop* from the *verifiable fraction* of the task. That
  is the share of the task where answers can be checked automatically.
- Show that mixing in outside data sets the *rate* at which diversity shrinks, rather than putting
  a floor under it.

## 2. Why This Matters

A deployed model lives in a world that keeps changing ({{cite:gama2014}}). The obvious response is
to keep training it. But that damages what it already knew ({{cite:kirkpatrick2017ewc}}). This
damage is called *forgetting*.

These are not two problems to balance against each other. Look at what happens at different
plasticity settings. At plasticity 0.10, an update *absorbs* (takes in) **0.221** of the new
*distribution*, the new mix of data the model now sees. It loses **0.0028** of its earlier
ability. At 4.00, it absorbs **1.000** and loses **0.4029**. The two columns move together
because they come from the same mechanism
({{eq:plasticity-and-retention-are-one-dial}}). In plain words: you cannot learn faster without
also forgetting faster.

That turns the practical question into a question of cadence: how often should you update? And
the best cadence lies in the middle.
Daily updates cost **$40.7 million** a year, every-60-days costs **$828 thousand**, annual costs
**$1.28 million**.

So the two extremes cost **49×** and **1.5×** as much as the best choice
({{eq:update-cadence-has-an-interior-optimum}}). Updating every day is like servicing your car
every morning: the car is always fresh, but the bills are enormous.

Self-improvement loops have the same shape, with an even firmer ceiling. In such a loop, the model
trains on its own checked answers. Its net capability peaks at **0.5996 at round 3** and falls to
**0.4901** by round 8. The ceiling is set by the verifiable fraction: **0.6400** at $v = 0.20$,
**1.0000** at $v = 1.00$
({{eq:self-training-improves-only-the-verifiable-fraction}}).

Finally, mixing in outside data sets how fast diversity shrinks, not a floor below which it cannot
fall. *Diversity* here means how varied the model's outputs are. With no outside data, diversity
at round 8 is **0.5596**. With 35% outside data, it is **0.6890**. Only fully outside data avoids
*collapse*, the point where the outputs all become alike
({{eq:collapse-rate-is-set-by-the-real-data-fraction}}).

## 3. Prerequisites

This chapter builds on four results from earlier chapters.

{{eq:evaluation-sets-decay-silently}} from {{ch:ops-prompt-versioning}} explains a problem with
the signal most teams watch. That signal is the *frozen evaluation set*, a fixed test set that
never changes. It correlates only **0.34** with the loss that matters. (A *correlation* of 1 means
two things move perfectly together; 0 means no link at all.)

{{eq:rollback-restores-code-not-state}} from {{ch:ops-deployment}} supplies the regression cost in
the cadence model. A *regression* is a release that makes something worse. The point is that a
bad update is not free to undo.

{{eq:test-time-compute-has-a-ceiling-training-does-not}} from {{ch:res-test-time}} is the same
limit set by a *verifier* (the part of a system that checks answers), reached through a different
mechanism. Read the two together.

{{eq:reproducibility-is-a-product-over-artefacts}} from {{ch:ops-versioning}} explains why a
self-improvement loop that has run eight rounds cannot be rewound to round three.

## 4. Intuitive Explanation

Start with the tension that defines the subject. Note that it is usually described wrongly.

The standard framing is "stability versus plasticity". Stability means keeping old knowledge.
Plasticity means taking in new knowledge. The framing presents them as two good properties, in
tension, to be balanced. That suggests some clever mechanism might give you both.

Look at the numbers. Each row below is a 30-day update at a given plasticity:

- At plasticity 0.10, it absorbs **0.221** of the new distribution and loses **0.0028** of earlier
  ability.
- At 0.50: **0.713** absorbed, **0.0243** lost.
- At 1.00: 0.918 and 0.0620.
- At 4.00: **1.000** and **0.4029**.

Both columns rise together, steadily, because **they are the same mechanism**
({{eq:plasticity-and-retention-are-one-dial}}). A model that changes its weights easily toward new
data also changes them easily away from what the old data put there. (The *weights* are the
adjustable numbers inside the model.) No setting is flexible about new information and rigid
about old information, because *the model does not know which is which*. It only sees
*gradients*, the directions in which each weight should move to reduce error on the current data.

Now look at the net value: value gained minus value lost. It is highest in the middle, at
plasticity **0.25**, where it reaches **+0.0044**. The two extremes are bad for opposite reasons.
At 0.10 the net is **+0.0038**, because almost nothing was learned. At 4.00 it is **−0.3730**,
because too much was lost. Think of turning up the volume on a radio with a weak signal. You hear
the music better, but you also hear more static. There is no position where you get only the
music.

The field's regularisers move you along this dial. They do not remove it. Each one keeps some
share of the absorption and blocks some share of the forgetting. Here is the net value of each:

- No regularisation: **−0.0345**.
- *Replay* 5% of old data (mixing some old examples back into each update): **−0.0126**.
- Replay 25%: **+0.0030**.
- An *elastic weight penalty* ({{cite:kirkpatrick2017ewc}}), which resists moving the weights that
  mattered most for old tasks: **+0.0038**.
- *Adapters* with the base frozen. Here the original weights never change, and new learning goes
  into a small add-on: **+0.0128**.

And retraining from scratch: **+0.0275**. It keeps 1.00 of the absorption and 0.00 of the
forgetting, the best possible pair. **The clean answer exists and it is priced out of the loop.**
Retraining from scratch costs so much that you cannot do it every time. That is exactly why the
rest of the table exists.

Notice which row has quietly won in practice: adapters with the base frozen. They keep only 0.05
of the forgetting in exchange for 0.58 of the absorption. Their cost is serving complexity, since
you have to manage the add-ons when answering users. {{ch:res-test-time}} put a price on that, and
found it affordable precisely because adapters are small.

So the model side of the question has an answer. Pick a plasticity, use a regulariser, and accept
the trade-off. The operational question is harder, and it is the one teams actually get wrong.

**How often should you update?**

Two costs move in opposite directions. *Staleness* falls as updates get more frequent. Staleness is
the cost of using a model fitted to data that has since moved on. Frequent updates keep up with a
distribution that is shifting underneath the model. But update cost rises, and so does regression
risk. A more frequent update is fitted to less data. So it carries more of the random variation
that {{ch:ops-deployment}} charges to any release.

Put a price on it, assuming a 90-day *drift half-life*. That means half of the data distribution
changes every 90 days.
Daily updates: mean staleness 0.0006, regression
risk 0.386, total **$40,718,365** a year. Weekly: **$5,210,527**. Every 30 days: **$1,120,586**.
Every 60: **$827,919**. Every 90: $866,315. Every 180: $1,082,262. Annual: **$1,277,519**.

In plain words: daily updates keep the model almost perfectly fresh, but each one risks breaking
something, and you pay that risk 365 times a year.

**The cheapest cadence is every 60 days.** Daily updates cost **49×** as much as that. Annual
updates cost **1.5×** as much ({{eq:update-cadence-has-an-interior-optimum}}).

The two ways of getting it wrong both cost real money, and they look nothing alike. That is why
teams end up on the wrong side of the best point in both directions.

Updating too rarely shows up as a slow, even decline. Nobody links it to any particular cause. No
alert fires. The metrics that would show it are measured on a distribution that no longer exists.

Updating too often shows up as regressions on things that used to work. These are visible and
alarming. They get **blamed on the last change rather than on the cadence.** A team in that state
tightens its release process. That raises the cost of each update and moves the team even further
from the best point.

Now for the part that is genuinely surprising. The best cadence shifts with the drift rate, and
not in the direction intuition says.

At a 365-day drift half-life the best cadence is every 90 days, costing $418,837. At a 90-day
half-life, every 60 days, $827,919. At a 30-day half-life, every 60 days. And at a **14-day**
half-life the best cadence is **every 365 days** at $1,356,000.

Read that last row again. Suppose the world changes much faster than you can retrain. Then
staleness is already at its maximum at every cadence you can afford. Buying more updates buys
nothing, so you should buy fewer of them. **Very fast drift is an argument against frequent
retraining.** The right response is a different design of system, not a shorter schedule. It is
like trying to keep a printed newspaper up to date with live sports scores. Printing more editions
does not help; you need a different medium.

Across the range, a fixed 30-day schedule costs **1.14× to 2.21×** more than the best choice. A
fixed cadence is right for exactly one drift rate.

That raises the question of how you would know your drift rate. Here the news is bad.

The quantity you need is the loss on the *current* distribution. The only signal that measures it
directly is accuracy on a fresh labelled sample, with correlation **0.91**. But it needs new
labels, written by people, and it arrives **14 days** late.

The signal everyone actually watches is the frozen evaluation set, with correlation **0.34**. It
measures accuracy on a distribution that no longer exists. This is
{{ch:ops-prompt-versioning}}'s {{eq:evaluation-sets-decay-silently}} showing up as a failure of
the feedback loop that is supposed to steer updates.

The interesting middle ground needs no labels. *Input feature drift* (a change in what the inputs
look like) correlates at **0.58**. *Output distribution shift* (a change in what the model tends to
answer) correlates at **0.49**. Both are available at once, but neither is enough alone.
User-reported failures correlate at **0.72**, but they arrive 21 days late and come from a biased
sample, since only some users bother to report.

**A continual system needs a drift estimate more than it needs a better update rule.** And the
drift estimate is much the cheaper thing to build.

That covers continual learning from outside data. The other half of this chapter is about what
happens when the data comes from the model itself.

The loop is simple. Generate answers, keep the ones a verifier accepts, train on those, and repeat
({{cite:zelikman2022star}}, {{cite:wang2023selfinstruct}}). It works. But it has two failure modes
built into its structure.

Run it for eight rounds. *Verifiable competence*, the accuracy on the part of the task the
verifier can check, rises steadily: 0.5500, 0.6527, 0.7400, 0.8098, 0.8632, 0.9028, 0.9316,
0.9521, 0.9666. The loop genuinely works on the part the verifier can judge.

Diversity falls steadily, from 1.0000 down to 0.5767. That happens because each round trains on
the previous round's outputs. The model keeps copying itself, and each copy is a little narrower.

Net capability is the product of the two: 0.5500, 0.5824, 0.5985, **0.5996**, 0.5889, 0.5700,
0.5458, 0.5186, **0.4901**.

**It peaks at round 3 and then goes backwards.** The loop gains **+0.0496** and then gives back
**0.1094**. In plain words: it loses more than twice what it gained.

That is the first lesson. **A self-improvement loop is not a process that settles on a final
answer. It is a process with a best number of rounds.** Running it longer is not the safe choice.

Now the ceiling on the rising factor, which is not 1. Competence converges to
$v + (1-v)p_0$. Here v is the verifiable fraction and the p-zero term is the starting competence.
The verifiable part improves. The rest stays exactly where it started, because it gets no signal
at all
({{eq:self-training-improves-only-the-verifiable-fraction}}).

The ceiling at each verifiable fraction:

- At 0.20: **0.6400**.
- At 0.45: 0.7525.
- At 0.72: 0.8740.
- At 0.90: 0.9550.
- At 1.00: 1.0000.

That is the same shape {{ch:res-test-time}} found for sampling, and the two are worth stating
together. **Both ways of using a verifier to improve a model are limited by the verifier, in
different ways.** Sampling is limited by how well the verifier *ranks* answers. Self-training is
limited by how much of the task it can *judge at all*.

The second failure mode is the shrinking of diversity. Its mechanism matters more than its numbers.
Diversity is multiplied each round by $r + (1-r)\kappa$, where $r$ is the fraction of genuinely
outside data and $\kappa < 1$ is the share of diversity that self-generated data keeps. That
multiplier is below 1 for every $r$ short of 100%.

**So the outside-data fraction sets the rate of shrinking, not a floor**
({{eq:collapse-rate-is-set-by-the-real-data-fraction}}). Mixing in real data buys you more rounds
before things go bad. Here is what it buys, as diversity at round 8 and net capability at round
20:

- With no outside data, diversity at round 8 is 0.5596, and net capability at round 20 has fallen
  to **0.2047**.
- With 35%: 0.6890 and 0.3443.
- With 70%: 0.8438 and 0.5715.

Think of photocopying a photocopy. Each copy loses some detail. Mixing in some fresh originals
slows the loss, but as long as some pages are copies of copies, the blur keeps growing.

The 100% row is the control. It is not a self-improvement loop at all. It is ordinary training on
outside data, and it is the only row that keeps improving all the way to round 20, reaching
**0.8737**.

That changes what the technique is for. It turns compute into capability *for a limited number of
rounds* when outside data is scarce. It is not a way to stop needing outside data.

Task by task, the gain on offer varies enormously. For each task below, the three numbers are the
verifiable fraction, the ceiling, and the gain available:

- Arithmetic with a checker: verifiable fraction 0.99, ceiling **0.9955**, gain available
  **0.4455**.
- Code with a test suite: 0.86, 0.9370, 0.3870.
- Factual QA (question answering) with retrieval: 0.71, 0.8695, 0.3195.
- Summarisation: 0.38, 0.7210, 0.1710.
- Open-ended advice: 0.19, 0.6355, 0.0855.
- Creative writing: 0.08, 0.5860, **0.0360**.

**A spread of 12.4× across the same technique.** Self-improvement is a real method for tasks you
can check. For everything else it is a procedure that narrows the distribution. The same code
produces both outcomes.

Finally, the cost of running it.
Round 1 delivers +0.0324 at **$1,909** per 0.001 of gain. Round
2, +0.0160 at $3,861. Round 3, **+0.0011 at $56,445**. Rounds 4 and 5 are negative, at the same
$61,912 a round.

In plain words: each round costs the same, but buys less and less, until it buys a loss.

**The loop has a stopping rule, and it is not "when it stops improving".** By the time the measured
metric turns down, diversity has already shrunk past the point where the earlier rounds could be
reproduced. This is {{ch:ops-versioning}}'s {{eq:reproducibility-is-a-product-over-artefacts}},
where the artefact (the thing you failed to save) is the data distribution itself. So you have to
choose the stopping round in advance. You choose it from the ceiling and the mixture ratio, and
both can be computed before the first round runs.

## 5. Formal Explanation

**One dial.** Let $\pi$ measure how strongly an update moves the weights. Absorption is
$A(\pi) = 1 - e^{-\pi t/\tau}$. It rises, but more and more slowly (it is *concave*). Forgetting
is $F(\pi) = \phi \pi^{\beta}$ with $\beta > 1$. It rises faster and faster (it is *convex*). So
the net value $S \cdot A(\pi) - F(\pi)$ has exactly one best point in the middle for any
staleness $S > 0$. And both terms depend on the *same* $\pi$. That is the formal meaning of "one
dial".

**Cadence.** The yearly cost is
$C(d) = \bar{S}(d)\,V + \frac{365}{d}\left(u + \rho(d)\,g\right)$. Here d is the number of days
between updates and V turns staleness into a money cost. $\bar S$ is the mean staleness, which rises with
$d$. $u$ is the cost of one update. $\rho(d)$ is the regression risk, which falls as $d$ grows.
$g$ is the cost of a regression. The first term rises with $d$ and the second falls. So
$C$ has a lowest point in the middle, as long as $\bar S$ has not already hit its maximum. When
drift is so fast that $\bar S(d) \approx \bar S_{\max}$ for every $d$ you can afford, the first
term is flat. Then the lowest point moves to the largest $d$. That is the fast-drift row.

**The verifiable fraction.** Split the task into a part you can verify, of size $v$, and the rest.
Self-training gives a learning signal only on the first part. So
$p_\infty = v \cdot p_v^\star + (1-v)p_0$, and $p_v^\star \le 1$ no matter how many rounds run.
The ceiling is therefore at best $v + (1-v)p_0$, whatever schedule the loop follows.

**Contraction.** Diversity follows $c_{t+1} = c_t(r + (1-r)\kappa)$. That is a *geometric
sequence*: each term is the last one times a fixed ratio. The ratio is strictly less than 1 when
$r < 1$ and $\kappa < 1$. Hence $c_t \to 0$ for any $r < 1$. The mixture ratio sets how fast the
decay happens, and only $r = 1$ has a limit above zero.

## 6. Mathematical Foundation

Plasticity and retention share a single parameter:

$$\max_\pi \left[S \cdot A(\pi) - F(\pi)\right], \qquad A(0.10) = 0.221,\ F(0.10) = 0.0028; \quad A(4.00) = 1.000,\ F(4.00) = 0.4029$$ (eq:plasticity-and-retention-are-one-dial)

with the net value highest at $\pi = 0.25$.

Cadence trades staleness against update cost and regression risk:

$$C(d) = \bar S(d)\,V + \frac{365}{d}\left(u + \rho(d)g\right), \qquad d^\star = 60 \ \text{days},\ \$827{,}919$$ (eq:update-cadence-has-an-interior-optimum)

against **$40.7M** daily and **$1.28M** annually.

A self-training loop improves only what can be checked:

$$p_\infty = v + (1-v)p_0 = 0.6400 \ (v = 0.20) \ \to \ 1.0000 \ (v = 1.00)$$ (eq:self-training-improves-only-the-verifiable-fraction)

And diversity shrinks geometrically, by the same factor each round:

$$c_t = c_0\left(r + (1-r)\kappa\right)^t \to 0 \ \text{for all } r < 1$$ (eq:collapse-rate-is-set-by-the-real-data-fraction)

## 7. Internal Mechanics

Why can't a mechanism be flexible about new information and rigid about old? Because "old" and
"new" are not labels the model can read off a gradient. Every regulariser in
{{sec:9-practical-example}} works through a stand-in, a *proxy*:

- Replay puts old examples back in, so the gradient sees both old and new.
- An elastic penalty estimates which weights mattered before, and resists moving them.
- Adapters leave the old weights completely unchanged and put the new information somewhere else.

Each proxy is imperfect in its own way. And the imperfection is exactly the absorption it also
blocks.

The adapters row is worth understanding as the extreme case. It gets forgetting almost to zero by
not touching the base model at all. That means the new information has to fit in the adapter's
*capacity*, the amount it can hold. Hence 0.58 absorption rather than 1.00. Adapters turn a
plasticity problem into a capacity problem. Capacity problems have clean engineering answers.
Plasticity problems do not. It is like adding a shelf rather than rearranging a full bookcase.

The most useful mechanism in the cadence result is the regression-risk term, because it is the one
people leave out. A less frequent update is fitted to more data. More data is less noisy, so the
update regresses less. Teams that model cadence at all usually model only staleness against update
cost. That gives an answer that always points one way, toward "as often as possible". Then they
discover the regression cost by experience, one incident at a time.

The fast-drift reversal has a mechanism worth stating plainly, because it looks like a bug.
Suppose the distribution's half-life is 14 days, and your fastest affordable cadence is a week.
Then the model is always fitted to a distribution of which roughly half has already moved on.
Halving the interval barely changes that. So the staleness term is effectively constant, and only
the update costs vary. And among options with the same staleness, the cheapest cadence is simply
the cheapest one.

The self-training ceiling has the cleanest mechanism in the chapter, and it applies widely. The
loop is a *control system*: a process that steers itself using feedback. Its only feedback is the
verifier's signal. Areas the verifier cannot judge are outside the loop entirely. They are not
poorly served; they are *not served*. That is why the ceiling is a split of the task rather than a
rate: $1 - v$ of the task gets literally zero learning signal from the procedure, however many
rounds run.

Finally, the shrinking and the ceiling interact in a way that makes the peak come earlier than
either would predict alone. Competence rises fastest in the early rounds, when the gains in
*precision* (the share of accepted answers that are actually right) are largest. Diversity falls at
a constant rate. So the product peaks where the extra competence from one more round equals the
constant fractional loss in diversity. Because the competence curve flattens out, that happens
early. **The best number of rounds is small for structural reasons.** And it gets smaller as the
verifiable fraction falls.

## 8. Implementation

The first listing puts prices on continual updating.

```python {tier=A name=plasticity-and-retention-are-one-dial}
"""Retention and plasticity are one dial, and the update cadence has an interior optimum.

A deployed model faces a moving world (cite:gama2014). The obvious response is to keep training
it on new data. The obvious problem is that training on new data degrades what it knew
(cite:kirkpatrick2017ewc).

Those are not two problems to be balanced. They are one quantity read in two directions: any
mechanism that makes the model absorb new information faster makes it discard old information
faster, and the regularisation that protects the old blocks the new
(eq:plasticity-and-retention-are-one-dial).

Which turns the operational question into a cadence question. Update rarely and the model is
stale; update often and it forgets and oscillates. Both costs are monotone in opposite
directions, so there is an interior optimum
(eq:update-cadence-has-an-interior-optimum).
"""
import math

DRIFT_HALF_LIFE = 90.0     # days for half the distribution to move
BASE_ACC = 0.880


def staleness(days):
    """Accuracy lost to a distribution that has moved since the last update."""
    return 0.145 * (1.0 - 0.5 ** (days / DRIFT_HALF_LIFE))


def absorbed(plasticity, days):
    """Share of the new distribution the update actually takes on."""
    return 1.0 - math.exp(-plasticity * days / 12.0)


def forgotten(plasticity):
    """Share of prior capability lost per update, at a given plasticity."""
    return 0.062 * plasticity ** 1.35


print("The dial: one parameter, two effects.")
print()
print(f"{'plasticity':>13}{'new material absorbed':>24}{'prior capability lost':>24}"
      f"{'net after one update':>23}")
print("-" * 84)
DAYS = 30
dial = {}
for p in (0.10, 0.25, 0.50, 1.00, 2.00, 4.00):
    a = absorbed(p, DAYS)
    f = forgotten(p)
    net = staleness(DAYS) * a - f
    dial[p] = (a, f, net)
    print(f"{p:>13.2f}{a:>24.3f}{f:>24.4f}{net:>23.4f}")

BEST_P = max(dial, key=lambda p: dial[p][2])
print()
print(f"best plasticity at a {DAYS}-day cadence: {BEST_P:.2f}, net {dial[BEST_P][2]:+.4f}")
print(f"the extremes: {dial[0.10][2]:+.4f} at 0.10, {dial[4.00][2]:+.4f} at 4.00")

print()
print()
print("Regularisation moves along the dial; it does not remove it.")
print()
METHODS = [
    ("no regularisation",         1.00, 1.00, "--"),
    ("replay 5% old data",        0.94, 0.62, "storage + a pass"),
    ("replay 25% old data",       0.81, 0.31, "4x the storage"),
    ("elastic weight penalty",    0.77, 0.28, "cite:kirkpatrick2017ewc"),
    ("adapters, base frozen",     0.58, 0.05, "serving complexity"),
    ("retrain from scratch",      1.00, 0.00, "the full training cost"),
]
print(f"{'method':>26}{'absorption kept':>18}{'forgetting kept':>18}"
      f"{'net at plasticity 1.0':>24}{'what it costs':>26}")
print("-" * 112)
meth = {}
BASE_A, BASE_F = absorbed(1.0, DAYS), forgotten(1.0)
for name, keep_a, keep_f, cost in METHODS:
    a, f = BASE_A * keep_a, BASE_F * keep_f
    net = staleness(DAYS) * a - f
    meth[name] = (a, f, net)
    print(f"{name:>26}{keep_a:>18.2f}{keep_f:>18.2f}{net:>24.4f}{cost:>26}")

BEST_M = max(meth, key=lambda n: meth[n][2])
print()
print(f"best net: {BEST_M} at {meth[BEST_M][2]:+.4f}")
print(f"against {meth['no regularisation'][2]:+.4f} unregularised")

print()
print()
print("Now cadence, where the two costs are monotone and opposite.")
print()
UPDATE_COST = 42_000.0
REGRESSION_COST = 180_000.0
ACC_VALUE = 18_000_000.0      # dollars per unit of accuracy per year


def regression_risk(days):
    """Smaller, more frequent updates carry noisier data and more regressions."""
    return 0.35 * math.exp(-days / 25.0) + 0.05


print(f"{'days between updates':>22}{'updates / year':>16}{'mean staleness':>17}"
      f"{'regression risk':>18}{'staleness cost':>17}{'update cost':>14}"
      f"{'total':>14}")
print("-" * 118)
cad = {}
for days in (1, 7, 14, 30, 60, 90, 180, 365):
    n = 365.0 / days
    mean_stale = staleness(days) / 2.0
    risk = regression_risk(days)
    stale_cost = mean_stale * ACC_VALUE
    upd_cost = n * (UPDATE_COST + risk * REGRESSION_COST)
    cad[days] = (mean_stale, risk, stale_cost, upd_cost, stale_cost + upd_cost)
    print(f"{days:>22}{n:>16.1f}{mean_stale:>17.4f}{risk:>18.3f}"
          f"{stale_cost:>17,.0f}{upd_cost:>14,.0f}{stale_cost + upd_cost:>14,.0f}")

BEST_D = min(cad, key=lambda d: cad[d][4])
print()
print(f"cheapest cadence: every {BEST_D} days at {cad[BEST_D][4]:,.0f} per year")
print(f"daily updates cost {cad[1][4] / cad[BEST_D][4]:.1f}x that;"
      f" annual ones {cad[365][4] / cad[BEST_D][4]:.1f}x")
print("(eq:update-cadence-has-an-interior-optimum)")

print()
print()
print("And the optimum moves with how fast the world moves.")
print()
print(f"{'drift half-life (days)':>24}{'best cadence (days)':>22}"
      f"{'annual cost':>16}{'cost at a 30-day cadence':>27}{'penalty':>11}")
print("-" * 100)
CANDIDATES = (1, 3, 7, 14, 30, 60, 90, 180, 365)
for half in (14, 30, 90, 180, 365):
    best, best_c, at30 = None, None, None
    for days in CANDIDATES:
        stale = 0.145 * (1.0 - 0.5 ** (days / half)) / 2.0
        n = 365.0 / days
        total = stale * ACC_VALUE + n * (UPDATE_COST
                                         + regression_risk(days) * REGRESSION_COST)
        if days == 30:
            at30 = total
        if best_c is None or total < best_c:
            best, best_c = days, total
    print(f"{half:>24}{best:>22}{best_c:>16,.0f}{at30:>27,.0f}{at30 / best_c:>10.2f}x")

print()
print("A fixed cadence is right for exactly one drift rate.")

print()
print()
print("What you can actually measure, and what it would tell you.")
print()
SIGNALS = [
    ("accuracy on a fresh labelled sample", 0.91, 14, "labels, delayed"),
    ("accuracy on the frozen eval set",     0.34, 0,  "ch:ops-prompt-versioning"),
    ("input feature drift",                 0.58, 0,  "no labels needed"),
    ("output distribution shift",           0.49, 0,  "no labels needed"),
    ("user-reported failures",              0.72, 21, "biased sample"),
    ("disagreement with a held-out model",  0.66, 1,  "needs a second model"),
]
print(f"{'signal':>38}{'correlation with true loss':>29}{'lag (days)':>13}"
      f"{'catch':>26}")
print("-" * 106)
for name, corr, lag, note in SIGNALS:
    print(f"{name:>38}{corr:>29.2f}{lag:>13}{note:>26}")

best_sig = max(SIGNALS, key=lambda s: s[1] / (1 + s[2] / 30.0))
print()
print(f"best signal per unit of lag: {best_sig[0]}")
print(f"the frozen evaluation set correlates {0.34:.2f} -- it is the one everyone watches")

print(f"""
The dial table is the framing this listing exists for. At plasticity {0.10:.2f} an update absorbs
{dial[0.10][0]:.3f} of the new distribution and loses {dial[0.10][1]:.4f} of prior capability.
At {4.00:.2f} it absorbs {dial[4.00][0]:.3f} and loses {dial[4.00][1]:.4f}.

Both columns move together because they are the same mechanism
(eq:plasticity-and-retention-are-one-dial). A model that changes its weights readily in response
to new data changes them readily away from what the old data put there. There is no setting that
is plastic about the new and rigid about the old, because the model does not know which is which.

The net column has an interior maximum at plasticity {BEST_P:.2f} -- and note that the extremes
are bad for opposite reasons: {dial[0.10][2]:+.4f} because nothing was learned,
{dial[4.00][2]:+.4f} because too much was lost.

The regularisation table is what the field has built to move along that dial. Every row keeps
some absorption and blocks some forgetting, and the ratio is the whole story.
`{BEST_M}` reaches {meth[BEST_M][2]:+.4f} against
{meth['no regularisation'][2]:+.4f} unregularised.

`retrain from scratch` is worth reading carefully: it keeps {1.00:.2f} absorption and
{0.00:.2f} forgetting, which is the best possible pair, and the last column says what that
costs. **The clean answer exists and it is priced out of the loop** -- which is why the rest of
the table exists.

`adapters, base frozen` is the row that has quietly won in practice, keeping
{0.05:.2f} of the forgetting for {0.58:.2f} of the absorption, and its cost is the serving
complexity ch:res-test-time priced.

The cadence table is the operational result (eq:update-cadence-has-an-interior-optimum).
Staleness falls as updates get more frequent; update cost and regression risk both rise, because
a more frequent update is fitted to less data and carries more of the variance
ch:ops-deployment charged to releases.

The cheapest cadence is **every {BEST_D} days at {cad[BEST_D][4]:,.0f} per year**. Daily updates
cost **{cad[1][4] / cad[BEST_D][4]:.0f} times** that and annual updates
{cad[365][4] / cad[BEST_D][4]:.1f} times.

Both failure directions are expensive and they look completely different. Updating too rarely
shows up as a slow, uniform decline that nobody attributes to anything. Updating too often shows
up as capability regressions on things that used to work -- **visible, alarming, and blamed on
the last change rather than on the cadence.**

The drift table says the optimum is not a constant, and it does not move the way intuition
says. A fixed 30-day schedule carries a penalty of between 1.14x and 2.21x depending on the
drift rate, and the best cadence at a {14}-day half-life is *slower* than at a {30}-day one.

That is worth pausing on. When the world moves much faster than you can retrain, staleness is
saturated at every cadence you can afford, so buying updates buys nothing and you should buy
fewer of them. **Very fast drift is an argument against frequent retraining**, not for it -- and
the correct response there is a different architecture, not a shorter schedule.

**Nobody measures their drift half-life**, and it is the parameter that sets the schedule -- and,
per the row above, sometimes tells you the schedule is not the lever.

The signals table is why. The quantity you need is loss on the current distribution, and the
only signal that measures it directly -- {0.91:.2f} correlation -- needs fresh labels and arrives
{14} days late. The signal everyone actually watches is the frozen evaluation set, which
correlates **{0.34:.2f}**, because it measures accuracy on a distribution that stopped existing
(ch:ops-prompt-versioning's `evaluation-sets-decay-silently`).

The label-free signals are the interesting middle: input drift at {0.58:.2f} and output shift at
{0.49:.2f}, both available immediately and neither sufficient alone. **A continual system needs a
drift estimate more than it needs a better update rule**, and the drift estimate is the cheaper
thing to build.""")
```

## 9. Practical Example

One dial, two effects:

```
   plasticity   new material absorbed   prior capability lost   net after one update
------------------------------------------------------------------------------------
         0.10                   0.221                  0.0028                 0.0038
         0.25                   0.465                  0.0095                 0.0044
         0.50                   0.713                  0.0243                -0.0030
         1.00                   0.918                  0.0620                -0.0345
         4.00                   1.000                  0.4029                -0.3730
```

**The net peaks at plasticity 0.25** ({{eq:plasticity-and-retention-are-one-dial}}). Above that,
the extra forgetting outweighs the extra learning.

```
                    method   absorption kept   forgetting kept   net at plasticity 1.0             what it costs
----------------------------------------------------------------------------------------------------------------
         no regularisation              1.00              1.00                 -0.0345                        --
       replay 25% old data              0.81              0.31                  0.0030            4x the storage
    elastic weight penalty              0.77              0.28                  0.0038   cite:kirkpatrick2017ewc
     adapters, base frozen              0.58              0.05                  0.0128        serving complexity
      retrain from scratch              1.00              0.00                  0.0275    the full training cost
```

**The clean answer exists and is priced out of the loop.** Retraining from scratch has the best
pair of numbers, but its cost column is "the full training cost".

```
  days between updates  updates / year   mean staleness   regression risk   staleness cost   update cost         total
----------------------------------------------------------------------------------------------------------------------
                     1           365.0           0.0006             0.386           10,012    40,708,353    40,718,365
                     7            52.1           0.0038             0.315           68,492     5,142,035     5,210,527
                    30            12.2           0.0150             0.155          269,221       851,365     1,120,586
                    60             6.1           0.0268             0.082          482,902       345,018       827,919
                    90             4.1           0.0362             0.060          652,500       213,815       866,315
                   365             1.0           0.0681             0.050        1,226,519        51,000     1,277,519
```

**Every 60 days, at $827,919** — daily is 49× that
({{eq:update-cadence-has-an-interior-optimum}}).

```
  drift half-life (days)   best cadence (days)     annual cost   cost at a 30-day cadence    penalty
----------------------------------------------------------------------------------------------------
                      14                   365       1,356,000                  1,860,873      1.37x
                      30                    60       1,323,768                  1,503,865      1.14x
                      90                    60         827,919                  1,120,586      1.35x
                     365                    90         418,837                    923,634      2.21x

                                signal   correlation with true loss   lag (days)                     catch
----------------------------------------------------------------------------------------------------------
  accuracy on a fresh labelled sample                         0.91           14           labels, delayed
      accuracy on the frozen eval set                         0.34            0  ch:ops-prompt-versioning
                  input feature drift                         0.58            0          no labels needed
            user-reported failures                            0.72           21            biased sample
```

**Very fast drift argues against frequent retraining**, and the signal everyone watches
correlates 0.34. Note the 14-day row: its best cadence is 365 days.

The second listing puts prices on self-improvement.

```python {tier=A name=self-training-improves-only-the-verifiable-fraction}
"""A self-improvement loop improves the part it can check, and shrinks the part it can see.

Generate answers, keep the ones a verifier accepts, train on those, repeat (cite:zelikman2022star,
cite:wang2023selfinstruct). It works, and both of its failure modes are structural rather than
incidental.

The first: only the verifiable fraction of the task improves. Whatever the verifier cannot
adjudicate receives no signal at all and stays exactly where it started, so the loop's ceiling is
set by verifiability rather than by the number of rounds
(eq:self-training-improves-only-the-verifiable-fraction).

The second: each round trains on the previous round's outputs, so the training distribution
drifts toward the model's own. Diversity contracts geometrically, at a rate set by the fraction
of genuinely external data mixed back in
(eq:collapse-rate-is-set-by-the-real-data-fraction).
"""
V_FRACTION = 0.72        # share of the task a verifier can adjudicate
P0 = 0.550               # starting competence
SENS, SPEC, RHO = 0.95, 0.90, 0.35    # verifier sensitivity, specificity, shared-error rate
LAMBDA = 0.55            # how much of the accepted-set precision a round absorbs
KAPPA = 0.93             # diversity retained when training on own outputs
ROUNDS = 8


def precision(p):
    """Share of the accepted set that is actually correct."""
    accept_wrong = RHO + (1.0 - RHO) * (1.0 - SPEC)
    return SENS * p / (SENS * p + accept_wrong * (1.0 - p))


def run(real_fraction, rounds=ROUNDS, v=V_FRACTION):
    pv, cov = P0, 1.0
    out = []
    for r in range(rounds + 1):
        p = v * pv + (1.0 - v) * P0
        out.append((r, pv, p, cov, p * cov))
        pv = pv + LAMBDA * (precision(pv) - pv)
        cov = cov * (real_fraction + (1.0 - real_fraction) * KAPPA)
    return out


print("Eight rounds of a self-improvement loop.")
print()
REAL = 0.05
print(f"verifiable fraction {V_FRACTION:.2f}, real data mixed back in {REAL:.0%}")
print()
print(f"{'round':>8}{'verifiable competence':>24}{'overall competence':>21}"
      f"{'diversity retained':>21}{'net capability':>17}")
print("-" * 91)
base = run(REAL)
for r, pv, p, cov, net in base:
    print(f"{r:>8}{pv:>24.4f}{p:>21.4f}{cov:>21.4f}{net:>17.4f}")

PEAK = max(base, key=lambda x: x[4])
print()
print(f"peak net capability at round {PEAK[0]}: {PEAK[4]:.4f}")
print(f"round 0: {base[0][4]:.4f}; round {ROUNDS}: {base[-1][4]:.4f}")
print(f"the loop gains {PEAK[4] - base[0][4]:+.4f}, then gives back"
      f" {PEAK[4] - base[-1][4]:.4f}")

print()
print()
print("The ceiling is verifiability, and no number of rounds moves it.")
print()
print(f"{'verifiable fraction':>21}{'competence ceiling':>21}{'peak net':>12}"
      f"{'peak round':>13}{'gain over round 0':>21}")
print("-" * 88)
ceil = {}
for v in (0.20, 0.45, 0.72, 0.90, 1.00):
    series = run(REAL, rounds=40, v=v)
    top = max(series, key=lambda x: x[4])
    limit = v * 1.0 + (1.0 - v) * P0
    ceil[v] = (limit, top[4], top[0])
    print(f"{v:>21.2f}{limit:>21.4f}{top[4]:>12.4f}{top[0]:>13}"
          f"{top[4] - series[0][4]:>21.4f}")

print()
print(f"at verifiable fraction {0.20:.2f} the ceiling is {ceil[0.20][0]:.4f};"
      f" at {1.00:.2f} it is {ceil[1.00][0]:.4f}")
print("(eq:self-training-improves-only-the-verifiable-fraction)")

print()
print()
print("And diversity contracts at a rate set by the external data fraction.")
print()
print(f"{'real data mixed in':>21}{'diversity at round 8':>23}{'peak net':>12}"
      f"{'peak round':>13}{'net at round 20':>19}")
print("-" * 88)
mix = {}
for r_frac in (0.00, 0.05, 0.15, 0.35, 0.70, 1.00):
    series = run(r_frac, rounds=20)
    top = max(series, key=lambda x: x[4])
    mix[r_frac] = (series[8][3], top[4], top[0], series[20][4])
    print(f"{r_frac:>21.0%}{series[8][3]:>23.4f}{top[4]:>12.4f}{top[0]:>13}"
          f"{series[20][4]:>19.4f}")

print()
print(f"with no external data, diversity at round 8 is {mix[0.00][0]:.4f}"
      f" and net at round 20 is {mix[0.00][3]:.4f}")
print(f"with {0.35:.0%} external data: {mix[0.35][0]:.4f} and {mix[0.35][3]:.4f}")
print("(eq:collapse-rate-is-set-by-the-real-data-fraction)")

print()
print()
print("What that means task by task.")
print()
TASKS = [
    ("arithmetic with a checker",         0.99, "an exact answer"),
    ("code with a test suite",            0.86, "tests are partial"),
    ("factual QA with retrieval",         0.71, "sources may disagree"),
    ("summarisation",                     0.38, "no reference exists"),
    ("open-ended advice",                 0.19, "the criterion is contested"),
    ("creative writing",                  0.08, "quality is a preference"),
]
print(f"{'task':>32}{'verifiable fraction':>22}{'loop ceiling':>15}"
      f"{'gain available':>17}{'why':>30}")
print("-" * 116)
for name, v, why in TASKS:
    limit = v + (1.0 - v) * P0
    print(f"{name:>32}{v:>22.2f}{limit:>15.4f}{limit - P0:>17.4f}{why:>30}")

print()
print(f"the spread of available gain across these tasks is"
      f" {(0.99 + 0.01 * P0 - P0) / (0.08 + 0.92 * P0 - P0):.1f}x")

print()
print()
print("And what the loop costs to run at each round.")
print()
GEN_COST, TRAIN_COST = 0.00038, 61_000.0
ITEMS = 400_000
print(f"{'round':>8}{'items generated':>18}{'accepted':>12}{'generation $':>15}"
      f"{'training $':>14}{'net gain':>12}{'$ per 0.001 gain':>19}")
print("-" * 98)
prev_net = None
total = 0.0
for r, pv, p, cov, net in base[:6]:
    kept = ITEMS * (SENS * pv + (RHO + (1 - RHO) * (1 - SPEC)) * (1 - pv))
    gen = ITEMS * 6 * GEN_COST
    cost = gen + TRAIN_COST
    total += cost
    if prev_net is None:
        print(f"{r:>8}{'--':>18}{'--':>12}{'--':>15}{'--':>14}"
              f"{'--':>12}{'--':>19}")
    else:
        d = net - prev_net
        per = cost / (d / 0.001) if d > 0 else float("inf")
        ps = f"{per:>19,.0f}" if d > 0 else f"{'negative':>19}"
        print(f"{r:>8}{ITEMS:>18,}{kept:>12,.0f}{gen:>15,.0f}"
              f"{TRAIN_COST:>14,.0f}{d:>+12.4f}{ps}")
    prev_net = net

print()
print(f"total for {5} rounds: {total:,.0f}")

print(f"""
The first table is a self-improvement loop behaving exactly as advertised, and then not. Net
capability rises from {base[0][4]:.4f} to a peak of **{PEAK[4]:.4f} at round {PEAK[0]}**, then
falls to {base[-1][4]:.4f} by round {ROUNDS}.

Two separate things are happening in those columns and they are worth reading apart. Verifiable
competence rises monotonically -- the loop genuinely works on the part the verifier can judge.
Diversity falls monotonically, because each round trains on the last round's outputs. The net is
their product, and a rising bounded factor times a falling one has a peak.

**A self-improvement loop is not a process that converges. It is a process with an optimal number
of rounds**, and running it longer is not conservative.

The ceiling table says how high the rising factor can go, and the answer is not "1". Competence
converges to `v + (1-v)p0` -- the verifiable fraction improves, the rest stays exactly where it
started (eq:self-training-improves-only-the-verifiable-fraction). At a verifiable fraction of
{0.20:.2f} the ceiling is {ceil[0.20][0]:.4f}; at {0.90:.2f} it is {ceil[0.90][0]:.4f}.

That is the same structure ch:res-test-time found for sampling and it is worth stating together:
**both ways of using a verifier to improve a model are bounded by the verifier, in different
ways.** Sampling is bounded by how well the verifier ranks; self-training is bounded by how much
of the task it can adjudicate at all.

The mixture table is the second failure mode
(eq:collapse-rate-is-set-by-the-real-data-fraction). With no external data, diversity at round 8
is {mix[0.00][0]:.4f} and net capability at round 20 has fallen to {mix[0.00][3]:.4f}. With
{0.35:.0%} external data, {mix[0.35][0]:.4f} and {mix[0.35][3]:.4f}.

Read the mechanism rather than the rows. Diversity is multiplied each round by
`r + (1-r)*kappa`, which is below 1 for every `r` short of {1.00:.0%}. **The external-data
fraction sets the rate of contraction, not a floor** -- mixing in real data buys rounds, and only
data that is entirely external avoids collapse in the limit
(eq:collapse-rate-is-set-by-the-real-data-fraction).

The {1.00:.0%} row is the control, and it is not a self-improvement loop at all: it is ordinary
training on external data, and it is the only row that improves monotonically to round 20.

That reframes what the technique is for. It is a way to convert compute into capability *for a
bounded number of rounds* when external data is scarce -- not a way to escape needing it. The
right quantity to control is the mixture ratio and the right thing to monitor is diversity
itself, and neither appears on a standard training dashboard.

The task table converts this into a decision. `arithmetic with a checker` has a verifiable
fraction of {0.99:.2f} and a ceiling of {0.99 + 0.01 * P0:.4f}. `creative writing` has
{0.08:.2f} and {0.08 + 0.92 * P0:.4f}. The available gain differs by
**{(0.99 + 0.01 * P0 - P0) / (0.08 + 0.92 * P0 - P0):.1f}x** across the same technique.

**Self-improvement is a technique for verifiable tasks and a distribution-narrowing procedure
for everything else**, and the same code produces both outcomes.

The cost table is the last practical point. The gain per round falls sharply while the cost per
round is constant, so the dollars per unit of improvement rise every round -- and eventually the
gain turns negative while the bill does not.

**The loop has a stopping rule and it is not "when it stops improving"**, because by the time the
measured metric turns over, diversity has already contracted past the point where the earlier
rounds could be reproduced. The stopping rule has to be set in advance from the ceiling and the
mixture ratio, which are both computable before the first round runs.""")
```

```
   round   verifiable competence   overall competence   diversity retained   net capability
-------------------------------------------------------------------------------------------
       0                  0.5500               0.5500               1.0000           0.5500
       2                  0.7400               0.6868               0.8714           0.5985
       3                  0.8098               0.7370               0.8135           0.5996
       5                  0.9028               0.8040               0.7089           0.5700
       8                  0.9666               0.8500               0.5767           0.4901
```

**Peaks at round 3 and goes backwards.** It gains +0.0496, then gives back 0.1094.

```
  verifiable fraction   competence ceiling    peak net   peak round    gain over round 0
----------------------------------------------------------------------------------------
                 0.20               0.6400      0.5500            0               0.0000
                 0.45               0.7525      0.5566            1               0.0066
                 0.72               0.8740      0.5996            3               0.0496
                 0.90               0.9550      0.6376            3               0.0876
                 1.00               1.0000      0.6587            3               0.1087
```

({{eq:self-training-improves-only-the-verifiable-fraction}}) The lower the verifiable fraction,
the lower the ceiling. At 0.20 the loop gains nothing at all.

```
   real data mixed in   diversity at round 8    peak net   peak round    net at round 20
----------------------------------------------------------------------------------------
                   0%                 0.5596      0.5940            2             0.2047
                  15%                 0.6122      0.6132            3             0.2562
                  35%                 0.6890      0.6437            4             0.3443
                  70%                 0.8438      0.7261            6             0.5715
                 100%                 1.0000      0.8737           20             0.8737
```

**External data sets the rate, not a floor**
({{eq:collapse-rate-is-set-by-the-real-data-fraction}}). Every row below 100% peaks and then falls.

```
                            task   verifiable fraction   loop ceiling   gain available                           why
--------------------------------------------------------------------------------------------------------------------
       arithmetic with a checker                  0.99         0.9955           0.4455               an exact answer
          code with a test suite                  0.86         0.9370           0.3870             tests are partial
                   summarisation                  0.38         0.7210           0.1710           no reference exists
                creative writing                  0.08         0.5860           0.0360       quality is a preference

   round   items generated    accepted   generation $    training $    net gain   $ per 0.001 gain
--------------------------------------------------------------------------------------------------
       1           400,000     305,674            912        61,000     +0.0324              1,909
       2           400,000     324,353            912        61,000     +0.0160              3,861
       3           400,000     339,295            912        61,000     +0.0011             56,445
       4           400,000     350,730            912        61,000     -0.0107           negative
```

**A 12.4× spread in available gain**, and the cost per unit of gain rises 30× in three rounds.

## 10. Production Considerations

Measure your drift half-life before you choose a cadence. It is the number that sets the schedule.
Sometimes it tells you that the schedule is not the thing to change.

Build a drift signal that needs no labels. For steering updates, input drift at 0.58 correlation
and zero delay beats a frozen evaluation set at 0.34.

Include regression risk in the cadence decision. Leaving it out gives an answer that always points
to "as often as possible". Here, that costs 49× the best choice.

Prefer adapters with a frozen base where your serving system allows it. You keep 0.05 of the
forgetting for 0.58 of the absorption. The serving cost is affordable when adapters are small.

Choose a self-improvement loop's number of rounds in advance, from the verifiable fraction and the
mixture ratio. By the time the metric turns down, you cannot go back.

Measure the verifiable fraction of your task before running the loop. Below about 0.45 there is
almost nothing to gain.

Monitor diversity, not just quality, in every self-training round. Quality peaks three rounds
before the composite does.

Keep a snapshot of every round's data mixture. {{eq:reproducibility-is-a-product-over-artefacts}}
applies to distributions too, and round 3 cannot be recovered from round 8.

## 11. Common Mistakes

**Treating stability and plasticity as two knobs.** They are one.

**Choosing a cadence from staleness and update cost alone.** Leaving out regression risk points you
to daily updates.

**Reading fast drift as a reason to update more.** At a 14-day half-life the best cadence is
annual.

**Watching a frozen evaluation set for drift.** It correlates only 0.34 with the loss that matters.

**Running a self-improvement loop until it stops improving.** It peaks at round 3, and you cannot
see the peak until after you have passed it.

**Applying self-training to tasks you cannot check.** The ceiling is 0.5860 for creative writing,
against 0.9955 for checked arithmetic.

**Mixing in real data and assuming collapse is solved.** The mix only sets the rate; every
$r < 1$ still goes to zero.

## 12. Failure Modes

**A model that quietly decays over a year.** No alert, no incident, and the evaluation set says
everything is fine.

**A weekly retrain that keeps breaking things.** The regression risk is 0.315 per update, and each
break is blamed on the last change.

**A self-improvement loop at round 12.** Verifiable competence is 0.97, diversity is 0.42, and
users notice that the outputs all sound the same.

**A loop applied to summarisation.** Only 0.1710 of gain is available, for the same compute bill
as arithmetic's 0.4455.

**A self-trained model that cannot be rolled back to a good round.** The data distribution was
never put under version control.

**A cadence chosen once and never revisited.** As drift changes, it costs 1.14× to 2.21× more than
the best choice.

## 13. Alternatives

**Retrain from scratch on a schedule.** It has the best absorption-and-forgetting pair in the
table, at +0.0275, and it is too expensive for most teams. But it is the right answer whenever the
training cost is small compared with the regression cost that builds up.

**Use adapters with a frozen base.** You get +0.0128 with almost no forgetting. The serving
complexity is the one {{ch:res-test-time}} showed is affordable for small adapters.

**Use retrieval instead of retraining.** *Retrieval* means looking up relevant documents and giving
them to the model with the question. The weights stay fixed and you update an *index* (a
searchable store of documents) instead. That avoids the dial entirely. It is
{{ch:res-memory}}'s conclusion, showing up here as a continual-learning strategy.

**Get more outside data rather than run more rounds.** The 100% row keeps rising to 0.8737, while
every self-training row peaks and falls.

**Widen the verifier rather than run more rounds.** Moving $v$ from 0.45 to 0.90 moves the
ceiling from 0.7525 to 0.9550. No change of schedule does that.

## 14. Evaluation

Estimate your drift half-life from past accuracy on freshly labelled samples. It is one number, and
it sets the cadence.

Measure absorption and forgetting separately after each update. That means accuracy on the new
distribution and how much old ability is kept. Most teams measure only one of them.

Track the regression rate against how often you update. That curve is the missing term in every
cadence model this book has seen.

Measure your task's verifiable fraction directly. What share of items can your verifier judge at
all? That is the loop's ceiling, known before any round runs.

Measure diversity in every self-training round, and plot it beside quality. Useful measures are
*output entropy* (how unpredictable the outputs are), *n-gram coverage* (how many different short
word sequences appear) and *embedding spread* (how far apart the outputs sit when turned into
vectors). The gap between the two peaks is the finding.

## 15. Advanced Concepts

The one-dial result assumes plasticity is a single number. The interesting research direction is
that it need not be. Suppose you could identify which weights store which abilities. Then you
could be flexible in one part of the model and rigid in another. That is what an elastic weight
penalty tries to do, and what adapters achieve by simply declaring it so. Taken to its limit, the
idea is a model whose abilities are explicitly split into parts, with each update sent to the part
it concerns. That is the same structural idea as the experts in {{ch:res-moe}}, except the routing
is done by *topic of update* rather than by token. Nothing here tests that idea. It is the most
promising direction the chapter touches.

The diversity model treats shrinking as a single multiplier. That hides a specific and important
imbalance. Self-generated data does not lose diversity evenly. It loses the *tails* first, the rare
and unusual cases. Those are exactly the cases a sampler produces rarely and a verifier judges
least reliably. So the collapse falls mostly on rare cases. And rare cases are, out of proportion,
the ones that matter for safety, fairness and the satisfaction of unusual users. **An average
metric will look healthy for several rounds after the tail has gone.** The measurements that would
show it are the broken-down, group-by-group ones that {{ch:rai-bias}} argued for, on entirely
different grounds.

There is an interaction between the two halves of this chapter that neither listing models.
Imagine a continual system trained partly on its own deployed outputs. It is running a
self-improvement loop whether or not anyone designed one. User interactions include model outputs.
Logged data includes behaviour the model influenced. So the "external" data fraction is lower than
the pipeline believes. Estimating the *true* $r$ in a production feedback loop is genuinely hard.
And on these numbers, it is the parameter that decides whether the system degrades. It deserves a
measurement, and it usually does not get one.

Finally, both halves share an assumption worth pointing out: that capability is a single number you
can gain and lose. It is not, and the average hides what it is made of. A model can improve on
average while losing one ability entirely. The best cadence and best round count computed here
would look different if you tracked each ability separately. Almost certainly, they would
recommend slower updating and fewer rounds. That is because the average is the most forgiving
possible view of what an update does.

## 16. Connection to Previous Chapters

{{eq:evaluation-sets-decay-silently}} from {{ch:ops-prompt-versioning}} explains why the frozen
evaluation set correlates only **0.34** with the loss a continual system needs to control.

{{eq:rollback-restores-code-not-state}} from {{ch:ops-deployment}} is the regression cost. It is
what puts the best cadence in the middle, rather than at "as often as possible".

{{eq:test-time-compute-has-a-ceiling-training-does-not}} from {{ch:res-test-time}} is the same
verifier limit through a different mechanism. Sampling is limited by how well the verifier ranks.
Self-training is limited by how much it can judge.

{{eq:reproducibility-is-a-product-over-artefacts}} from {{ch:ops-versioning}} explains why round 3
cannot be recovered from round 8. The artefact that was not saved is the data distribution.

## 17. Exercises

1. Measure absorption and forgetting at three plasticity settings on your own update pipeline.
   Where is your best net value?

2. Estimate your drift half-life and compute the best cadence. How far is it from your current
   schedule?

3. Add a regression-risk term to your cadence model, using your past incident data. How much does
   the best cadence move?

4. Compute your task's verifiable fraction and the self-training ceiling it implies.

5. Run a self-improvement loop for six rounds, tracking quality and diversity separately. Where
   does each one peak?

6. Estimate the *true* outside-data fraction in your production feedback loop, as described in
   {{sec:15-advanced-concepts}}. Is it what your pipeline assumes?

## 18. Interview Questions

1. Why does training on new data make the model worse at old tasks?

2. How often should we retrain?

3. Our data distribution changes every week. Should we retrain every week?

4. How do we know the model has drifted?

5. We ran a self-improvement loop for twelve rounds. What would you check?

6. Which tasks is self-training a good idea for, and why?

## 19. Research Questions

1. Can plasticity be made to apply only to chosen parts of the model, in a way that beats adapters
   on the trade-off between absorption and forgetting?

2. Under self-training, does the loss of diversity fall mostly on the rare cases at the tails of
   the distribution, and by how much?

3. What is the true outside-data fraction in production feedback loops, and how can you estimate
   it?

4. If you track each ability separately, do the best cadence and best round count move, and in
   which direction?

## 20. Chapter Summary

Continual learning is usually described as balancing two goals. It is really one setting.

At plasticity 0.10 an update absorbs **0.221** and loses **0.0028**. At 4.00 it absorbs **1.000**
and loses **0.4029** ({{eq:plasticity-and-retention-are-one-dial}}). The net value peaks at
**0.25**. Every regulariser moves you along the dial rather than removing it: replay 25% at
**+0.0030**, elastic penalty **+0.0038**, adapters **+0.0128**, and retraining from scratch
**+0.0275**. That last one is the best pair available, and it is too expensive to use in the loop.

Cadence has a best point in the middle for the same reason. Staleness falls as you update more
often, while update cost and regression risk rise.
**Every 60 days at $827,919**, against **$40.7 million** daily and
**$1.28 million** annually ({{eq:update-cadence-has-an-interior-optimum}}).

And the best point moves with drift in a direction intuition gets wrong. At a **14-day** half-life
the best cadence is **annual**, because staleness is already at its maximum at every schedule you
can afford.

Self-improvement loops share the shape and have a firmer ceiling. Net capability peaks at **0.5996
at round 3** and falls to **0.4901** by round 8. That is a gain of +0.0496 followed by a loss of
0.1094. The ceiling is set by the verifiable fraction: **0.6400** at $v = 0.20$, **1.0000** at
$v = 1.00$ ({{eq:self-training-improves-only-the-verifiable-fraction}}). That gives a **12.4×**
spread in available gain, from checked arithmetic to creative writing. And outside data sets the
*rate* at which diversity shrinks, not a floor
({{eq:collapse-rate-is-set-by-the-real-data-fraction}}). Every mixture short of fully outside data
goes to zero in the end.

One idea runs through the whole chapter. Both procedures are feedback loops whose feedback is
partial, and in both cases the gap is built into the structure, so it cannot simply be fixed. A
continual learner gets its signal from a distribution it can only see after a delay. A
self-improvement loop gets its signal from a verifier that covers only part of the task. In each
case the system improves what it can see and quietly gives up what it cannot. And the metric that
would reveal this is the one nobody tracks: drift for the first, diversity for the second.

Carry forward: **plasticity and retention are one dial**, and **choose the round count before
running the loop**.

## 21. Further Reading

- {{cite:gama2014}} — concept drift, the forms it takes, and what adapting to it requires.
- {{cite:kirkpatrick2017ewc}} — the elastic weight penalty, and the idea of treating forgetting as
  a question of which parameters matter most.
- {{cite:zelikman2022star}} — bootstrapping a model on its own outputs, filtered by a verifier.
- {{cite:wang2023selfinstruct}} — generating instruction data from the model itself, and what
  that does to the distribution.
