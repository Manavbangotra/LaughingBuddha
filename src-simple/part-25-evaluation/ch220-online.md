---
id: ev-online
number: 220
part: XXV
tier: full
status: draft
requires: [gate-placement-is-set-by-cost-times-escape, canary-share-divides-the-sample-rate,
           evaluation-sets-decay-silently, coverage-is-a-union-not-a-sum]
provides: [experiment-duration-is-set-by-outcome-variance, a-fast-proxy-buys-speed-with-decision-error,
           gate-alarms-multiply-with-metrics-and-releases, a-gate-is-useless-if-mde-exceeds-tolerance]
citations: [card2020power, breck2017, sculley2015, singh2025leaderboard]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Work out how long an experiment must run, from two facts about a metric: how much it varies
  (its *variance*) and how often you get to see it (its *observation rate*). You will also be
  able to explain why the outcome metric, the one the product is really about, is the slowest
  metric you own.
- Put a price on using a *proxy*, a quicker stand-in metric, instead of the real outcome. You
  will price it in wrong decisions, not just in days saved.
- Pick the proxy that keeps the total of delay plus error as low as possible. That is often
  neither the fastest proxy nor the one most closely linked to the outcome.
- Compute the *family-wise false-alarm rate* of a regression gate. A regression gate is an
  automatic check that can block a release if a number gets worse. The family-wise rate is the
  chance of at least one false alarm across all its metrics and all your releases.
- Compute a gate's *minimum detectable effect*, the smallest drop it can reliably notice, and
  compare it with the regression you refuse to ship.
- Name the designs that let a gate work without running a live experiment at all.

## 2. Why This Matters

Online evaluation means testing a system on real users and real traffic, rather than on a fixed
test set. It is where {{ch:ev-framework}}'s gates meet real traffic. The arithmetic here is harsh
in one particular way: **the quantity a product cares about is the one you have least of.**

Take a service with 42,000 sessions a day. Suppose you want to detect a 3% relative change,
that is, a change of 3% of the metric's current value. On a click, that takes **1.2 days**. On a
resolution survey (a question asking "was your problem solved?"), it takes **49 days**
({{eq:experiment-duration-is-set-by-outcome-variance}}). The reason is simple. You see a click on
100% of sessions. You see a survey answer on only **0.8%** of them. In plain words: the survey
gives you less than one answer per hundred sessions, so you wait about forty times longer.

So teams run the experiment on a proxy instead, and a proxy makes wrong decisions some of the
time. Correlation measures how closely two numbers move together, from 0 (not at all) to 1
(perfectly). With a proxy correlated at **0.31** with the outcome, you make the right call
**61.5%** of the time. You ship a regression, a change that made things worse, **19.2%** of the
time ({{eq:a-fast-proxy-buys-speed-with-decision-error}}). With a proxy correlated at **0.86**,
you are right **93.5%** of the time. Now price the delay and the wrong decisions together. The
cheapest choice is neither the fastest metric nor the outcome itself. It is `task completed`,
at a cost of **16,872** per decision, against **126,626** for the survey.

The second half of the chapter is about the gate. Suppose you have twelve gating metrics, each
tested at α = 0.05 (a 5% chance of a false alarm per test), across 40 releases. That produces
**18 false alarms a quarter** even when nothing is wrong
({{eq:gate-alarms-multiply-with-metrics-and-releases}}). Every statistical correction that
removes those alarms also removes *power*, the chance of catching a real problem. The
Bonferroni correction, a standard fix that makes each test stricter, applied over 12 × 40 tests,
cuts the power to see a genuine 3% drop from **41% to 4.0%**. In plain words: the alarms go
quiet, but so does the gate.

Worse, most gates cannot even detect what they exist to refuse. Take a 20% canary, where the new
version is shown to 20% of traffic first. There, `task completed` has a minimum detectable
effect of **5.07%**, against a **3.0%** tolerance, the largest drop you are willing to accept
({{eq:a-gate-is-useless-if-mde-exceeds-tolerance}}). **Four of five plausible gates fail this
test.** A gate that cannot detect its tolerance reports `pass`. It has no ability to report
anything else.

## 3. Prerequisites

This chapter builds on four results from earlier chapters, plus one paper.

{{eq:gate-placement-is-set-by-cost-times-escape}} from {{ch:ev-framework}} decided where the gates
go. This chapter asks whether the gates placed online can actually measure anything.

{{eq:canary-share-divides-the-sample-rate}} from {{ch:ops-deployment}} is half of this chapter's
sizing result. A small canary was chosen to limit how many users see a bad release. It limits
detection by the same factor. In plain words: the fewer people who see the change, the less
data you collect about it.

{{eq:evaluation-sets-decay-silently}} from {{ch:ops-prompt-versioning}} is why online evaluation
is needed at all. An offline test set represents last quarter's traffic. Only live traffic
represents live traffic.

{{eq:coverage-is-a-union-not-a-sum}} from {{ch:ev-framework}} decides how many online metrics
belong in the gating set. {{sec:9-practical-example}} adds a reason to keep that set small.

{{cite:card2020power}} is the source of every power calculation here. A *power calculation*
works out how much data you need to reliably spot an effect of a given size. That paper found
that standard practice is often *underpowered*: it uses too little data for the differences it
claims to see. That finding carries over to online experiments unchanged.

## 4. Intuitive Explanation

Offline evaluation asks: is the system good? Online evaluation asks: did this change make it
better? Those are different questions, and the second one is harder. The reason is arithmetic,
not ideas.

Every experiment's duration is set by three things:

1. how much the metric varies;
2. how big a change you want to detect;
3. how often you observe the metric.

The first two are familiar from any statistics course. The third is where AI systems differ.

Look at four metrics on the same service with 42,000 sessions a day. You see a click on every
session. You see session length on every session too. You see a thumbs-up on only 14% of
sessions, because most people never rate anything. You see a resolution survey answer on only
0.8%, because most people do not answer surveys.

Detecting a 3% relative change takes 1.2 days on the click and 49 days on the survey.

And the survey is the metric the product is actually about. **The quantity you care about is the
one you have least of.** That is not an accident of how you set up logging. It comes from what
is expensive to collect. Clicks are free, because they happen as a side effect of using the
product. Resolution is expensive, because somebody has to say "yes, my problem was solved".

So the experiment runs on a proxy. Everybody does this, and it is sensible. An answer in a day
beats an answer in seven weeks. The proxy moves with the outcome, so the answer is mostly right.

The question nobody asks is: *how* mostly?

A proxy correlated at 0.31 with the outcome makes the right ship-or-kill call 61.5% of the time.
It ships a regression 19.2% of the time and kills a genuine win 19.2% of the time. That is barely
better than a coin flip dressed up as a measurement.

A proxy correlated at 0.86 gets 93.5%. Task completion is an example: it is close to the outcome
without being the outcome.

**A proxy is not a cheaper measurement of the same thing. It is a different measurement with an
error rate you can compute.** The error rate follows from the correlation. Yet almost nobody
estimates that correlation before adopting the proxy.

Now put both effects, delay and error, on one money scale. The answer is interesting. Running on
the survey costs 126,626 per decision, and all of it is delay. Running on the click costs 85,792,
and most of that is the cost of wrong decisions. Running on task completion costs 16,872.

**The right proxy is neither the fastest nor the most correlated. It is the one that keeps delay
plus error lowest.** To find it you need two numbers: the correlation, and the cost of a day's
delay. Teams usually treat both as unknowable. In fact you can estimate both from a quarter of
history.

There is one design change that moves the whole trade-off curve, rather than just picking a
different point on it. It is open to AI systems in a way it is not open to most online
experiments.

Pair the comparison. Run the same input through both systems and compare the results, instead of
randomly splitting users between the two versions (the two *arms* of the experiment). The
difficulty of each query cancels out, because both systems got the same query. The variation
between users disappears. The duration falls by roughly a factor of three.

Most online experiments cannot do this. You cannot show a user both versions and ask which they
preferred without changing the very thing you are measuring. A model comparison can: same input,
both systems, run offline, at the cost of running the model. {{ch:ev-llm-judge}}'s both-orders
protocol is the same idea applied to a judge, and it works for the same reason.

Under simple randomisation, task completion needs 1.1 days, so it fits in a sprint (a two-week
work cycle) anyway. The survey needs 49 days and does not fit even when paired, at 15. That is
honest. Some questions cannot be answered in a sprint. They should be answered every quarter, not
replaced by a proxy every week.

That covers experiments. Regression gates are the other half of online evaluation, and they fail
in a different way.

A gate is a hypothesis test run at every release. A *hypothesis test* asks whether a difference
is bigger than chance would explain. Run one test at 5% significance and you get a false alarm
one time in twenty. That is fine. Now run it on twelve metrics across forty releases a quarter.
You have 480 chances for a false alarm. You get eighteen false alarms a quarter, roughly two a
week, on a system where nothing is wrong.

Teams do not put up with that for long. What they do is stop reading the alarms. That is a
sensible reaction to a tool whose output is mostly noise. But the habit then applies to the real
alarm when it finally comes.

The statistical corrections all make the same trade. Bonferroni over twelve metrics and forty
releases takes false alarms to almost zero. It also takes the power to detect a genuine 3% drop
from 41% to 4.0%. **A gate that never cries wolf also never barks.**

The fix that works is not statistical. Pre-register three metrics, which means deciding in
advance which numbers are allowed to block a release. Then test *one-sided*: only check for
things getting worse, because you only care about regressions. That gives 3.9 false alarms a
quarter at 36.1% power. It costs nothing but a decision.

But there is a deeper problem. It is the one that makes most gates decorative, that is, there
for show.

A gate can only block what it can detect. Take a 20% canary where task completion is observed on
46% of sessions. The minimum detectable effect on task completion is 5.07% relative. The
regression you were trying to refuse is 3.0%.

**The gate cannot see what it exists to refuse.** It will pass every release, whatever is in it.
And it will look exactly like a working gate for as long as nothing goes badly wrong.

Run that check across a plausible set of five gating metrics, and four of them fail it. The p95
latency gate works. (p95 latency is the response time that 95% of requests beat.) It works
because latency is observed on every request and its tolerance is loose. Faithfulness misses by
a hair and needs 1.7 days of canary. Task completion needs 2.9. Resolution needs 122.

The `days to usable` number is the one to compute before you write a gate. If it is longer than
your canary runs, you are not building a gate. You are building a dashboard that lights up now
and then.

The way out has two parts. First, ask the right question. The default design tests whether
*anything changed*. That is a two-sided test: it checks for both better and worse. It is
expensive, and it is not what a gate wants to know. The question a gate really asks is "is this
worse than the old system by more than my tolerance?" That is a one-sided *non-inferiority* test,
and it is cheaper.

Second, and more useful: most of what a regression gate needs to do does not need an experiment
at all. A paired offline replay runs both models over the same inputs and removes the variation
between users entirely. A frozen-case assertion asks whether forty specific known-good cases
still pass. That is not a statistical test, and it catches exactly the regressions somebody has
already seen. A hard floor catches disasters without needing to detect anything subtle.

The advice fits in one sentence: **state the regression you refuse to ship, check whether you can
detect it, and if you cannot, fix the design before writing the gate.**

## 5. Formal Explanation

Now the same ideas with symbols.

**Duration.** Say you compare two arms and want to detect an absolute difference $\delta$ on a
metric. Each single observation of the metric has standard deviation $\sigma$ (a measure of its
spread). Then each arm needs about $n
\approx z^2 \cdot 2\sigma^2/\delta^2$ observations, with $z = z_{1-\alpha/2} + z_{1-\beta}$.
The z here adds up two standard values: one for the significance level you want and one for the
power you want. Say traffic is $T$ sessions per day and the observation rate is $\pi$, the share
of sessions where you see the metric. Then the duration is $2n / (T\pi)$ days. For a relative
effect, write $\delta = \epsilon
\mu$, where epsilon is the relative change and mu is the metric's average. This gives

$$\text{days} = \frac{2 z^2 \cdot 2 \sigma^2}{\epsilon^2 \mu^2 T \pi} \;\propto\; \frac{\mathrm{CV}^2}{\pi},$$

So duration grows with the squared *coefficient of variation* (CV, the standard deviation divided
by the mean, a measure of how noisy a metric is relative to its size), divided by the observation
rate. In plain words: rare metrics are penalised in proportion, and noisy ones are penalised by
the square. A metric seen half as often takes twice as long. A metric twice as noisy takes four
times as long.

**Proxy decisions.** Suppose a change has true effect $t$ on the outcome. The proxy responds as
$\rho t + \sqrt{1-\rho^2}\,\eta$, where $\eta$ is independent noise. In words: the proxy follows
the true effect with strength rho, plus some unrelated noise. You decide "ship" when the proxy is
positive. If changes come from a balanced mix of improvements and regressions, then

$$\Pr[\text{correct}] = \Phi\!\left(\frac{\rho}{\sqrt{1-\rho^2}} \cdot c\right)$$

for a constant $c$ that depends on how big the effects tend to be. (Phi is the standard normal
probability function.) The error rate depends on $\rho$ alone. It does not depend on how long the
experiment runs. Running the proxy experiment longer reduces its noise, not its bias. In plain
words: more data tells you the proxy's result more precisely, but it cannot make the proxy a
better guide to the outcome.

**Total cost.** Let the cost of delay be $\lambda$ per day. Let a real win be worth $V$, and let
shipping a regression cost $R$. Give each case a prior probability of $\tfrac12$, so half of all
changes are good and half are bad. Then:

$$L(\text{proxy}) = \lambda \cdot \text{days}(\text{proxy}) + \tfrac12 \Pr[\text{ship}\mid\text{bad}] R + \tfrac12 \Pr[\text{kill}\mid\text{good}] V,$$

This is lowest at a proxy somewhere in the middle. As correlation falls, days fall but errors
rise, so the best point sits between the extremes.

**Family-wise alarms.** Say you have $m$ independent metrics, each tested at level $\alpha$. The
chance of at least one false alarm per release is $1 - (1-\alpha)^m$. Over $K$ releases, the
expected number of false alarms is $K[1 - (1-\alpha)^m]$. You can correct to $\alpha/m$ or
$\alpha/(mK)$. That reduces the alarms. It also reduces the power at each metric, because power
goes up when $\alpha$ goes up.

**Minimum detectable effect.** Fix the significance level and the power. Then the *minimum
detectable effect* (MDE) is $\delta^\star = z\sqrt{2\sigma^2/n}$. A gate is *capable* if and only
if $\delta^\star \le \tau$, where tau is the tolerance. Since $n$ grows with the canary share and
the duration, the days needed for capability are $(\delta^\star/\tau)^2$ times the duration used
to compute $\delta^\star$. You can compute that number before you write the gate. Almost nobody
does.

## 6. Mathematical Foundation

Here are the four results of this chapter in one place.

First, duration is variance over observation rate:

$$\text{days} \;\propto\; \frac{\mathrm{CV}^2}{\pi}, \qquad \frac{\text{days}(\text{survey})}{\text{days}(\text{click})} = 41$$ (eq:experiment-duration-is-set-by-outcome-variance)

at $\pi = 0.008$ against $1.00$, which means **1.2 days against 49**. The survey takes 41 times as
long as the click.

Second, the decision error a proxy buys, whatever the run length:

$$\Pr[\text{correct}] = \Phi\!\left(\frac{\rho}{\sqrt{1-\rho^2}}c\right), \qquad \rho = 0.31 \Rightarrow 61.5\%, \quad \rho = 0.86 \Rightarrow 93.5\%$$ (eq:a-fast-proxy-buys-speed-with-decision-error)

with the best choice at $\arg\min_p [\lambda\,\text{days}(p) + \text{error}(p)]$. In words: pick
the proxy p that makes delay cost plus error cost smallest. That gives **16,872** against the
outcome metric's **126,626**.

Third, alarms multiply across metrics and releases:

$$\mathbb{E}[\text{false alarms}] = K\left[1 - (1-\alpha)^m\right] = 18.4 \ \text{at}\ m=12,\ K=40,\ \alpha=0.05$$ (eq:gate-alarms-multiply-with-metrics-and-releases)

with power at $\alpha/(mK)$ falling from **41% to 4.0%**.

Fourth, the capability condition:

$$\delta^\star = z\sqrt{\frac{2\sigma^2}{n}} \le \tau, \qquad \text{days to capability} = \left(\frac{\delta^\star}{\tau}\right)^2$$ (eq:a-gate-is-useless-if-mde-exceeds-tolerance)

At a 20% canary: $\delta^\star = 5.07\%$ against $\tau = 3.0\%$, so the gate needs **2.9 days** to
become capable.

## 7. Internal Mechanics

Why is the outcome metric always the rarest one? Because the dense metrics, the ones you get on
almost every session, are the ones the system produces as a side effect of running. Clicks,
latencies, tool calls and token counts all come for free. The metrics that matter are the ones
that need a judgement somebody has to make. That judgement is expensive, whether it comes from a
survey, a support ticket or a human rater, so you only collect it for a sample. **Density and
relevance are opposed by construction.** No amount of logging work changes that, because the
limit is on the human side.

This shapes every team's dashboard. Dense proxies sit at the top and sparse outcomes sit at the
bottom. That order is really an order of *availability*. But people often read it as an order of
importance.

The proxy error has a property worth saying out loud, because it goes against intuition:
**running the proxy experiment longer does not reduce the decision error.** Longer runs reduce
the noise in the proxy's estimate, so you learn the proxy's effect very precisely. But the error
is in the link from proxy to outcome. No amount of data on the proxy improves that link. A team
that runs a weakly correlated proxy experiment for four weeks instead of one has bought
precision about the wrong quantity. It is like weighing yourself very carefully to find out how
tall you are.

This also explains why the best proxy sits in the middle. Delay cost falls as correlation falls,
but only because highly correlated metrics happen to be sparse. Error cost rises as correlation
falls, directly. Two costs moving in opposite directions as one variable changes give a minimum
in the middle. And that minimum is at a proxy nobody would have picked by either rule alone.

On the gate side, the false-alarm problem has an organisational cause as well as a statistical
one. Gating metrics pile up, because adding one is easy to justify: each new metric catches a
failure somebody saw once. Removing one means arguing that a whole kind of failure is now
acceptable. So $m$ only ever grows. Alarms grow with it, trust falls, and in the end people go
around the gate instead of trimming it. **Pre-registration works because it turns the set into
a decision instead of a pile-up.** That is the same reason it works in clinical trials.

The MDE problem has the sharpest cause of the four, and it is worth being precise about it.
{{ch:ops-deployment}} found that the canary share divides the effective sample rate for
detection, while total exposure stays the same. Here the same division decides whether a gate
can work at all. So one team sets the canary size for exposure reasons. Another team uses it as
a detection budget. The two teams never talk about it. And the exposure argument always wins,
because it is the one with a named risk attached.

Finally, here is why a decorative gate survives so long. A gate that cannot detect its tolerance
returns `pass` on every release. On a healthy system, that looks exactly like a working gate. The
first evidence of the difference is a regression that ships. At that point the gate has one
failure against many passes, so it looks unlucky rather than useless. **You must do the
capability check in advance, because you cannot do it from the gate's history of outputs.**

## 8. Implementation

The first listing works out experiment duration and prices the switch to a proxy. It prints five
tables: duration per metric, decision quality per proxy, cost per decision, the saving from
variance reduction, and which metrics fit in a sprint.

```python {tier=A name=experiment-duration-is-set-by-outcome-variance}
"""The experiment you can afford measures a proxy; the decision you need is about the outcome.

cite:card2020power found that typical NLP test sets are underpowered for the differences
routinely claimed on them. Online experiments have the same problem with an additional
twist: the quantity a product cares about -- task success, resolution, retention -- is rarer
and noisier than the quantity that is easy to log
(eq:experiment-duration-is-set-by-outcome-variance).

So teams run the experiment on a proxy, get an answer in days instead of months, and inherit
a decision error whose size is set by the proxy's correlation with the outcome
(eq:a-fast-proxy-buys-speed-with-decision-error).

This listing computes both durations, prices the substitution, and measures what variance
reduction buys.
"""
import math

TRAFFIC_PER_DAY = 42000.0
POWER_Z = 2.80                # z(0.80) + z(0.975)

# (metric, mean, per-observation SD, share of sessions where it is observed,
#  correlation with the true outcome)
METRICS = [
    ("click on first result", 0.410, 0.492, 1.00, 0.31),
    ("session length",        4.900, 3.800, 1.00, 0.22),
    ("thumbs-up rate",        0.077, 0.267, 0.14, 0.58),
    ("task completed",        0.612, 0.487, 0.46, 0.86),
    ("issue resolved (survey)", 0.680, 0.466, 0.008, 1.00),
]
EFFECT_REL = 0.03             # the relative improvement we want to detect

print(f"{TRAFFIC_PER_DAY:,.0f} sessions a day. Detecting a "
      f"{EFFECT_REL:.0%} relative change.")
print()
dur = {}
for name, mu, sd, obs, rho in METRICS:
    d = EFFECT_REL * mu
    n = (POWER_Z ** 2) * 2.0 * sd ** 2 / (d ** 2)
    days = n / (TRAFFIC_PER_DAY * obs / 2.0)
    dur[name] = (n, days, rho)

survey_days = dur["issue resolved (survey)"][1]
print(f"{'metric':>24}{'observed on':>13}{'CV':>8}{'obs needed/arm':>17}"
      f"{'days':>9}{'vs outcome':>13}")
print("-" * 84)
for name, mu, sd, obs, rho in METRICS:
    print(f"{name:>24}{obs:>13.1%}{sd / mu:>8.2f}{dur[name][0]:>17,.0f}"
          f"{dur[name][1]:>9.1f}{dur[name][1] / survey_days:>12.3f}x")

print()
print("The metric the product is about takes "
      f"{dur['issue resolved (survey)'][1]:.0f} days;")
print(f"the one that is easy to log takes {dur['click on first result'][1]:.1f}.")

print()
print()
print("So the experiment runs on a proxy. What does that cost in decisions?")
print()
TRUE_EFFECT_SD = 0.020        # spread of true effects across the changes we test
print(f"{'proxy':>24}{'rho':>7}{'days':>8}{'P(right call)':>16}"
      f"{'P(ship a regression)':>23}{'P(kill a win)':>16}")
print("-" * 94)


def phi(z):
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


dec = {}
for name, mu, sd, obs, rho in METRICS:
    # A change with true effect t shows a proxy effect rho*t plus independent noise.
    # Decide "ship" when the proxy is positive and significant.
    p_ship_given_good = phi(rho / math.sqrt(1 - rho ** 2 + 1e-9) * 0.9)
    p_ship_given_bad = 1.0 - p_ship_given_good
    right = 0.5 * p_ship_given_good + 0.5 * (1 - p_ship_given_bad)
    dec[name] = (rho, dur[name][1], right, 0.5 * p_ship_given_bad,
                 0.5 * (1 - p_ship_given_good))
    print(f"{name:>24}{rho:>7.2f}{dur[name][1]:>8.1f}{right:>16.1%}"
          f"{0.5 * p_ship_given_bad:>23.1%}{0.5 * (1 - p_ship_given_good):>16.1%}")

print()
print("Half the candidate changes are genuine improvements and half are not.")

print()
print()
print("Speed against correctness, priced per decision.")
print()
WIN_VALUE = 190000.0          # annual value of shipping a real improvement
REGRESSION_COST = 240000.0    # annual cost of shipping a regression
DELAY_COST_DAY = 2600.0       # cost of a day of experiment for one change
econ = {}
for name, mu, sd, obs, rho in METRICS:
    r, days, right, ship_bad, kill_good = dec[name]
    delay = days * DELAY_COST_DAY
    err = ship_bad * REGRESSION_COST + kill_good * WIN_VALUE
    econ[name] = (delay, err, delay + err)
base_tot = econ["issue resolved (survey)"][2]
print(f"{'proxy':>24}{'days':>8}{'delay cost':>13}{'error cost':>13}"
      f"{'total':>12}{'vs outcome':>13}")
print("-" * 83)
for name, mu, sd, obs, rho in METRICS:
    delay, err, tot = econ[name]
    print(f"{name:>24}{dec[name][1]:>8.1f}{delay:>13,.0f}{err:>13,.0f}"
          f"{tot:>12,.0f}{tot / base_tot:>12.2f}x")

best = min(econ, key=lambda n: econ[n][2])
print()
print(f"cheapest decision: {best} at {econ[best][2]:,.0f}")

print()
print()
print("Variance reduction: what a paired or covariate-adjusted design buys.")
print()
print(f"{'design':>34}{'variance factor':>18}{'days on task completed':>25}"
      f"{'saving':>10}")
print("-" * 87)
BASE_DAYS = dur["task completed"][1]
DESIGNS = [
    ("simple randomisation",            1.00),
    ("stratify by surface",             0.88),
    ("stratify by surface and tenure",  0.79),
    ("covariate adjustment on history", 0.54),
    ("paired: same query, both arms",   0.31),
]
vr = {}
for name, f in DESIGNS:
    d = BASE_DAYS * f
    vr[name] = d
    print(f"{name:>34}{f:>18.2f}{d:>25.1f}{BASE_DAYS - d:>10.1f}")

print()
print(f"the paired design takes `task completed` from {BASE_DAYS:.1f} days to "
      f"{vr['paired: same query, both arms']:.1f}")

print()
print()
print("Which changes the answer: with variance reduction, can we afford the")
print("metric we actually care about?")
print()
print(f"{'metric':>24}{'days, simple':>15}{'days, paired':>15}"
      f"{'affordable in a sprint?':>26}")
print("-" * 80)
SPRINT = 14.0
for name, mu, sd, obs, rho in METRICS:
    simple = dur[name][1]
    paired = simple * 0.31
    print(f"{name:>24}{simple:>15.1f}{paired:>15.1f}"
          f"{('yes' if paired <= SPRINT else 'no'):>26}")

print(f"""
The duration table is cite:card2020power's problem in production form. Detecting a
{EFFECT_REL:.0%} relative change on `{METRICS[0][0]}` takes
{dur[METRICS[0][0]][1]:.1f} days; on `{METRICS[4][0]}` it takes
{dur[METRICS[4][0]][1]:.0f} (eq:experiment-duration-is-set-by-outcome-variance).

Two things drive that gap and only one of them is variance. The survey metric is observed on
{METRICS[4][3]:.1%} of sessions against {METRICS[0][3]:.0%} for a click, so the effective
sample rate is {METRICS[0][3] / METRICS[4][3]:.0f} times lower before any noise is
considered. **The metric the product is about is the one you have least of.**

That is the pressure every experimentation programme is under, and the substitution it makes
is entirely rational: run on the proxy, decide in a week, move on.

The decision table prices what the substitution costs. At a proxy correlation of
{METRICS[0][4]:.2f}, the right call is made {dec[METRICS[0][0]][2]:.1%} of the time --
a regression is shipped {dec[METRICS[0][0]][3]:.1%} of the time and a genuine win is killed
{dec[METRICS[0][0]][4]:.1%} of the time (eq:a-fast-proxy-buys-speed-with-decision-error).

At {METRICS[3][4]:.2f} -- `{METRICS[3][0]}`, a proxy that is close to the outcome without
being it -- the right call is made {dec[METRICS[3][0]][2]:.1%} of the time.

**A proxy is not a cheaper measurement of the same thing. It is a different measurement with
a known error rate**, and the error rate is computable from the correlation, which almost
nobody estimates before adopting the proxy.

The economics table puts the two effects on one scale. Running on the survey metric costs
{econ[METRICS[4][0]][0]:,.0f} in delay and {econ[METRICS[4][0]][1]:,.0f} in decision error;
running on the click costs {econ[METRICS[0][0]][0]:,.0f} and
{econ[METRICS[0][0]][1]:,.0f}. The cheapest decision is on
`{best}` at {econ[best][2]:,.0f}.

Which is the useful result: **the right proxy is neither the fastest nor the most correlated,
it is the one minimising delay plus error**, and finding it requires estimating a correlation
and a delay cost -- two numbers most teams treat as unknowable and both of which are
estimable from a quarter of history.

The variance-reduction table is the intervention that changes the frontier rather than moving
along it. A paired design -- run the same query through both arms and compare -- takes
`{METRICS[3][0]}` from {BASE_DAYS:.1f} days to
{vr['paired: same query, both arms']:.1f}, because the query's own difficulty cancels.

That is the single most valuable design choice available in AI experimentation and it is
available in AI experimentation specifically. Most online experiments cannot pair, because a
user cannot be shown both arms. **A model comparison can**: the same input, both systems,
offline, at inference cost. ch:ev-llm-judge's both-orders protocol is the same idea applied to
a judge, and it works for the same reason.

The last table is the payoff. Under simple randomisation, `{METRICS[3][0]}` needs
{dur[METRICS[3][0]][1]:.1f} days and does not fit in a sprint. Paired, it needs
{dur[METRICS[3][0]][1] * 0.31:.1f} and does. The survey metric remains out of reach at
{dur[METRICS[4][0]][1] * 0.31:.0f} days even paired, which is honest: some questions cannot be
answered in a sprint and should be answered quarterly rather than proxied weekly.

Two rules to carry into ch:ev-online's second half. **Estimate the proxy's correlation before
adopting it**, because that number is the decision error you are buying. And **pair whenever
the design allows it**, because a factor of three on duration is worth more than any metric
choice on this list.""")
```

## 9. Practical Example

Here are the outputs, with 42,000 sessions a day and a target of detecting a 3% relative change:

```
                  metric  observed on      CV   obs needed/arm     days   vs outcome
------------------------------------------------------------------------------------
   click on first result       100.0%    1.20           25,088      1.2       0.025x
          session length       100.0%    0.78           10,478      0.5       0.010x
          thumbs-up rate        14.0%    3.47          209,481     71.3       1.463x
          task completed        46.0%    0.80           11,032      1.1       0.023x
 issue resolved (survey)         0.8%    0.69            8,182     48.7       1.000x
```

**49 days on the metric the product is about, 1.2 on the one that is easy to log**
({{eq:experiment-duration-is-set-by-outcome-variance}}). Notice that the survey actually needs
*fewer* observations than the click. It just cannot get them, because so few people answer.

```
                   proxy    rho    days   P(right call)   P(ship a regression)   P(kill a win)
----------------------------------------------------------------------------------------------
   click on first result   0.31     1.2           61.5%                  19.2%           19.2%
          session length   0.22     0.5           58.0%                  21.0%           21.0%
          thumbs-up rate   0.58    71.3           73.9%                  13.0%           13.0%
          task completed   0.86     1.1           93.5%                   3.2%            3.2%
 issue resolved (survey)   1.00    48.7          100.0%                   0.0%            0.0%
```

**A proxy is a different measurement with an error rate you can compute**
({{eq:a-fast-proxy-buys-speed-with-decision-error}}). The error depends on $\rho$ alone. Running
longer does not reduce it.

```
                   proxy    days   delay cost   error cost       total   vs outcome
-----------------------------------------------------------------------------------
   click on first result     1.2        3,106       82,686      85,792        0.68x
          session length     0.5        1,297       90,209      91,507        0.72x
          thumbs-up rate    71.3      185,255       56,078     241,333        1.91x
          task completed     1.1        2,969       13,902      16,872        0.13x
 issue resolved (survey)    48.7      126,626            0     126,626        1.00x
```

**The right proxy is neither the fastest nor the most correlated.** `task completed` costs
**16,872** per decision, against the survey's **126,626** and the click's **85,792**.

```
                            design   variance factor   days on task completed    saving
---------------------------------------------------------------------------------------
              simple randomisation              1.00                      1.1       0.0
   covariate adjustment on history              0.54                      0.6       0.5
     paired: same query, both arms              0.31                      0.3       0.8
```

**Pairing is available in AI experiments and not in most others**: same input, both systems,
offline. It is {{ch:ev-llm-judge}}'s both-orders protocol applied to a comparison.

The second listing turns to the regression gate. It counts false alarms, tests the corrections,
sizes the canary, and compares other designs.

```python {tier=A name=gate-alarms-multiply-with-metrics-and-releases}
"""A regression gate is a hypothesis test run every release, and that is the problem.

Run one test at 5% and you get a false alarm one time in twenty. Run it on twelve metrics
across forty releases a quarter and you get several hundred opportunities, so false alarms
arrive weekly (eq:gate-alarms-multiply-with-metrics-and-releases).

Teams respond by ignoring the gate, which is the rational response to an instrument whose
alarms are mostly noise.

The deeper problem is sizing. A gate can only block what it can detect, and the minimum
detectable effect at your traffic is often larger than the regression you were trying to
refuse -- at which point the gate is decorative
(eq:a-gate-is-useless-if-mde-exceeds-tolerance).
"""
import math

RELEASES_PER_QUARTER = 40
ALPHA = 0.05
INVESTIGATION_COST = 3100.0


def family_alarms(metrics, alpha, releases):
    per_release = 1.0 - (1.0 - alpha) ** metrics
    return per_release, per_release * releases


print(f"{RELEASES_PER_QUARTER} releases a quarter, each gated at "
      f"alpha = {ALPHA:.2f}.")
print()
print(f"{'gating metrics':>16}{'P(alarm) per release':>23}"
      f"{'false alarms/quarter':>23}{'cost/quarter':>15}")
print("-" * 77)
fam = {}
for m in (1, 3, 6, 12, 25):
    pr, tot = family_alarms(m, ALPHA, RELEASES_PER_QUARTER)
    fam[m] = (pr, tot, tot * INVESTIGATION_COST)
    print(f"{m:>16}{pr:>23.1%}{tot:>23.1f}"
          f"{tot * INVESTIGATION_COST:>15,.0f}")

print()
print(f"at {12} metrics the gate cries wolf {fam[12][1]:.0f} times a quarter")
print("with nothing wrong")

print()
print()
print("Corrections, and what each costs in sensitivity.")
print()
print(f"{'correction':>28}{'effective alpha':>18}{'false alarms/qtr':>19}"
      f"{'power to see a real 3% drop':>31}")
print("-" * 96)
POWER_Z_A = 1.96
BASE_SE = 0.0138              # standard error of the metric at one release's traffic
REAL_DROP = 0.030


def power_at(alpha, effect, se):
    z = abs(effect) / se - (-math.log(alpha / 2.0)) ** 0.5 * 1.25
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


CORRECTIONS = [
    ("none, 12 metrics",            ALPHA),
    ("Bonferroni over 12",          ALPHA / 12),
    ("Bonferroni over 12 x 40",     ALPHA / (12 * 40)),
    ("pre-register 3 metrics",      ALPHA / 3),
    ("pre-register 3, one-sided",   2 * ALPHA / 3),
]
corr = {}
for name, a in CORRECTIONS:
    m = 12 if "12" in name else 3
    pr, tot = family_alarms(m, a, RELEASES_PER_QUARTER)
    pw = power_at(a, REAL_DROP, BASE_SE)
    corr[name] = (a, tot, pw)
    print(f"{name:>28}{a:>18.5f}{tot:>19.1f}{pw:>31.1%}")

print()
print("Every correction that removes false alarms removes power with it.")

print()
print()
print("The sizing question, which is the one that decides whether a gate works.")
print()
TRAFFIC = 42000.0
OBS_SHARE = 0.46
BASE_RATE = 0.612
print(f"{'canary share':>14}{'observations':>15}{'std error':>12}"
      f"{'MDE at 80% power':>19}{'blocks a 3% drop?':>20}")
print("-" * 80)
TOLERABLE = 0.03 * BASE_RATE
mde = {}
for share in (0.01, 0.05, 0.20, 0.50, 1.00):
    n = TRAFFIC * OBS_SHARE * share
    se = math.sqrt(2.0 * BASE_RATE * (1 - BASE_RATE) / max(n, 1.0))
    d = 2.80 * se
    mde[share] = (n, se, d)
    print(f"{share:>14.0%}{n:>15,.0f}{se:>12.5f}{d / BASE_RATE:>18.2%}"
          f"{('yes' if d <= TOLERABLE else 'no'):>20}")

print()
print(f"tolerable regression: {TOLERABLE / BASE_RATE:.1%} relative "
      f"({TOLERABLE:.4f} absolute)")

print()
print()
print("Same question across metrics, at a 20% canary for one day.")
print()
SHARE = 0.20
METRICS = [
    ("task completed",        0.612, 0.487, 0.46, 0.030),
    ("faithfulness (judge)",  0.734, 0.442, 1.00, 0.020),
    ("thumbs-up rate",        0.077, 0.267, 0.14, 0.050),
    ("issue resolved",        0.680, 0.466, 0.008, 0.030),
    ("p95 latency (s)",       3.100, 1.900, 1.00, 0.080),
]
print(f"{'metric':>22}{'obs in canary':>16}{'MDE':>10}"
      f"{'tolerance':>12}{'usable gate?':>15}{'days to usable':>17}")
print("-" * 92)
gate_ok = {}
for name, mu, sd, obs, tol in METRICS:
    n = TRAFFIC * obs * SHARE
    se = math.sqrt(2.0) * sd / math.sqrt(max(n, 1.0))
    d = 2.80 * se / mu
    days = (d / tol) ** 2
    gate_ok[name] = (n, d, tol, d <= tol, days)
    print(f"{name:>22}{n:>16,.0f}{d:>10.2%}{tol:>12.1%}"
          f"{('yes' if d <= tol else 'no'):>15}{days:>17.1f}")

print()
print("`days to usable` is how long the canary must run for the gate to be")
print("able to detect the regression it exists to refuse")

print()
print()
print("What a gate that cannot detect its tolerance actually does.")
print()
print(f"{'metric':>22}{'MDE / tolerance':>18}{'blocks':>26}"
      f"{'lets through':>26}")
print("-" * 92)
for name, mu, sd, obs, tol in METRICS:
    n, d, t, ok, days = gate_ok[name]
    ratio = d / t
    if ok:
        blocks = "the regression it targets"
        lets = "smaller ones"
    else:
        blocks = f"drops above {d:.1%}"
        lets = f"everything up to {d:.1%}"
    print(f"{name:>22}{ratio:>18.2f}{blocks:>26}{lets:>26}")

print()
print()
print("And the alternative that does not need statistical significance at all.")
print()
print(f"{'design':>34}{'what it tests':>28}{'traffic needed':>17}"
      f"{'catches':>16}")
print("-" * 95)
ALTS = [
    ("two-sided test on the mean", "did anything change", "high", "large drops"),
    ("one-sided non-inferiority",  "is it worse than -3%", "medium", "the tolerance"),
    ("paired offline replay",      "same inputs, both models", "none", "small drops"),
    ("frozen-case assertion",      "these 40 cases still pass", "none", "known regressions"),
    ("guardrail with a hard floor", "never below an absolute", "low", "catastrophes"),
]
for name, tests, traffic, catches in ALTS:
    print(f"{name:>34}{tests:>28}{traffic:>17}{catches:>16}")

print(f"""
The family table is the arithmetic every gated pipeline eventually runs into. Twelve gating
metrics at alpha {ALPHA:.2f} give a {fam[12][0]:.1%} chance of at least one false alarm per
release, which across {RELEASES_PER_QUARTER} releases is **{fam[12][1]:.0f} false alarms a
quarter** costing {fam[12][2]:,.0f} in investigation
(eq:gate-alarms-multiply-with-metrics-and-releases).

That is roughly two a week, on a system where nothing is wrong. Teams do not tolerate that
for long, and what they do about it is stop reading the alarms -- which is a rational response
to an instrument whose output is mostly noise, and which then applies to the real alarm too.

The correction table shows the trade every fix makes. Bonferroni over twelve metrics and
forty releases takes false alarms to {corr['Bonferroni over 12 x 40'][1]:.2f} a quarter and
power to see a genuine {REAL_DROP:.0%} drop to
{corr['Bonferroni over 12 x 40'][2]:.1%}. **A gate that never cries wolf also never barks.**

The row that works is `{CORRECTIONS[4][0]}`: pre-register a small set of metrics, test
one-sided because you only care about regressions, and accept
{corr['pre-register 3, one-sided'][1]:.1f} false alarms a quarter for
{corr['pre-register 3, one-sided'][2]:.1%} power. **Pre-registration is the cheap correction
and it is a discipline rather than a statistic** -- deciding in advance which three numbers
can block a release costs nothing and removes most of the family.

The sizing table is the more serious problem, and it is the one that makes gates decorative.
At a {0.05:.0%} canary the minimum detectable effect is {mde[0.05][2] / BASE_RATE:.1%}
relative, against a tolerable regression of {TOLERABLE / BASE_RATE:.1%}. **The gate cannot
see what it exists to refuse** (eq:a-gate-is-useless-if-mde-exceeds-tolerance), and it will
pass every release regardless of what is in it.

That is not a subtle failure. It is a gate reporting `pass` with no capacity to report
anything else, and it is indistinguishable from a working gate for as long as nothing goes
catastrophically wrong.

This is ch:ops-deployment's canary result meeting cite:card2020power's, and the two compose
badly: a small canary was chosen to limit exposure, and it limits detection by the same
factor.

The per-metric table says which gates in a realistic set are real, and the answer is one of
five. `{METRICS[4][0]}` is usable at a {SHARE:.0%} canary in
{gate_ok[METRICS[4][0]][4]:.1f} days, because it is observed on every request and its
tolerance is loose. `{METRICS[1][0]}` misses by a hair -- {gate_ok[METRICS[1][0]][1]:.2%}
against a {METRICS[1][4]:.1%} tolerance -- and reaches it in
{gate_ok[METRICS[1][0]][4]:.1f} days. `{METRICS[3][0]}` needs
{gate_ok[METRICS[3][0]][4]:.0f} days and will be gating on nothing until then.

**Four of the five gates in a plausible set cannot detect what they were written to
refuse**, at the canary size and duration a team would actually run.

The `days to usable` column is the number to compute before writing a gate. If it exceeds
your canary duration, you are not building a gate -- you are building a dashboard that
occasionally lights up, and ch:ops-deployment already priced what that costs.

The last table is the way out and its first two rows are the point. The default design tests
whether *anything changed*, which is a two-sided question requiring the most traffic and
answering the least useful question. A **one-sided non-inferiority test** -- is the new
system worse than the old by more than the tolerance? -- is the question a gate is actually
asking, and it is cheaper.

Cheaper still are the designs that need no live traffic at all. A paired offline replay runs
both models over the same inputs, which removes the between-user variance entirely -- the
same factor of three ch:ev-online's first listing measured. A frozen-case assertion asks
whether forty specific known-good cases still pass, which is not a statistical test at all
and catches exactly the regressions somebody has already seen.

**Most of what a regression gate needs to do does not require an experiment**, and the part
that does requires a one-sided test against a stated tolerance rather than a search for
significance. That is the whole recommendation, and it fits in a sentence: state the
regression you refuse to ship, check whether you can detect it, and if you cannot, fix the
design before writing the gate.""")
```

```
  gating metrics   P(alarm) per release   false alarms/quarter   cost/quarter
-----------------------------------------------------------------------------
               1                   5.0%                    2.0          6,200
               6                  26.5%                   10.6         32,849
              12                  46.0%                   18.4         56,995
              25                  72.3%                   28.9         89,604
```

**18 false alarms a quarter with nothing wrong**
({{eq:gate-alarms-multiply-with-metrics-and-releases}}). That is roughly two a week, which is why
teams stop reading them.

```
                  correction   effective alpha   false alarms/qtr    power to see a real 3% drop
------------------------------------------------------------------------------------------------
            none, 12 metrics           0.05000               18.4                          41.0%
          Bonferroni over 12           0.00417                2.0                          17.6%
     Bonferroni over 12 x 40           0.00010                0.0                           4.0%
      pre-register 3 metrics           0.01667                2.0                          28.7%
   pre-register 3, one-sided           0.03333                3.9                          36.1%
```

**A gate that never cries wolf also never barks.** The row that works is not a statistical
correction. It is pre-registering three metrics and testing one-sided.

```
  canary share   observations   std error   MDE at 80% power   blocks a 3% drop?
--------------------------------------------------------------------------------
            1%            193     0.04958            22.68%                  no
            5%            966     0.02217            10.14%                  no
           20%          3,864     0.01109             5.07%                  no
           50%          9,660     0.00701             3.21%                  no
          100%         19,320     0.00496             2.27%                 yes
```

**The gate cannot see what it exists to refuse**
({{eq:a-gate-is-useless-if-mde-exceeds-tolerance}}). Only a 100% canary can block a 3% drop. This
is {{eq:canary-share-divides-the-sample-rate}} showing up as a capability failure.

```
                metric   obs in canary       MDE   tolerance   usable gate?   days to usable
--------------------------------------------------------------------------------------------
        task completed           3,864     5.07%        3.0%             no              2.9
  faithfulness (judge)           8,400     2.60%        2.0%             no              1.7
        thumbs-up rate           1,176    40.04%        5.0%             no             64.1
        issue resolved              67    33.10%        3.0%             no            121.8
       p95 latency (s)           8,400     2.65%        8.0%            yes              0.1
```

**Four of five plausible gates cannot detect what they were written to refuse.** `days to
usable` is the number to compute before you write one.

```
                            design               what it tests   traffic needed         catches
-----------------------------------------------------------------------------------------------
    two-sided test on the mean         did anything change             high     large drops
     one-sided non-inferiority        is it worse than -3%           medium   the tolerance
         paired offline replay    same inputs, both models             none     small drops
         frozen-case assertion   these 40 cases still pass             none  known regressions
   guardrail with a hard floor     never below an absolute              low    catastrophes
```

**Most of what a regression gate needs to do does not require an experiment.**

## 10. Production Considerations

Work out experiment duration for each metric before you choose one. CV squared divided by
observation rate is one line of arithmetic, and it settles most of the argument.

Estimate the proxy's correlation with the outcome from past data before you adopt it. That
number is the decision error you are buying. It does not get better if you run longer.

Choose the proxy that keeps delay plus error lowest. Do not just pick the fastest or the most
correlated.

Pair the comparison wherever the design allows. Same input, both systems, is worth a factor of
three. Model comparisons can do this in a way most experiments cannot.

Pre-register the gating metrics. Use three, decided in advance and tested one-sided. Do not let
twelve pile up over two years.

Compute every gate's minimum detectable effect against its tolerance before you write it. If
`days to usable` is longer than your canary runs, the gate is decorative.

Prefer frozen-case assertions and hard floors to statistical gates wherever the failure is one
somebody has already seen. They need no traffic and no significance test.

## 11. Common Mistakes

**Running the outcome experiment "when there is time."** At 49 days, there will not be time.
Decide whether it is a quarterly measurement or a proxy.

**Adopting a proxy without measuring its correlation.** The error rate follows from a number
nobody estimated.

**Running a weak proxy experiment longer.** It buys precision about the wrong quantity.

**Letting gating metrics pile up.** Twelve metrics give 18 false alarms a quarter. One gives 2.

**Correcting alpha instead of trimming metrics.** Bonferroni over 480 tests leaves 4% power.

**Writing a gate without computing its MDE.** Four of five plausible gates cannot detect their
own tolerance.

## 12. Failure Modes

**The gate that always passes.** The MDE is bigger than the tolerance, every release passes, and
it looks exactly like a healthy system.

**Alarm fatigue, then a real regression.** Two false alarms a week trained everyone to dismiss
them, and the eighteenth was real.

**A proxy win that reverses on the outcome.** Clicks improved, resolution did not, and the change
had already shipped.

**Sprint-length experiments on a quarterly question.** The survey metric was run for two weeks,
came back inconclusive, and was recorded as "no effect". In truth, two weeks was never enough to
see an effect.

**A canary sized for exposure, spent as a detection budget.** Two teams set and use the same
setting, with no shared understanding of it.

**A gating metric added after every incident.** Each addition is justified, the set only grows,
and nothing trims it. This is {{cite:sculley2015}}'s configuration debt, showing up in the release
process. (*Configuration debt* is the hidden cost that builds up as settings pile up and nobody
cleans them out.)

## 13. Alternatives

**Interleaving.** Show results from both systems mixed into one response, and measure which ones
users engage with. You get much more power per session. The catch is that it limits how the
output can look.

**Sequential testing with a spending function.** This lets you check results continuously
without raising the false-alarm rate alpha. It is genuinely useful. But it does not change the
MDE, and the MDE is what decides whether a gate can work.

**Bandit allocation.** Shift traffic toward the better arm as evidence builds up. This reduces
*regret*, the cost of showing users the worse version. It also complicates the fixed-length
analysis a gate depends on.

**Shadow deployment.** Run the new system on live traffic without showing its output to users,
and compare offline. No user is exposed to it, and you keep the paired design. But you cannot
measure anything that depends on the user seeing the output.

**Quarterly outcome measurement.** Accept that the survey metric is a quarterly tool and stop
trying to run it weekly. Honest, unpopular, and usually correct.

## 14. Evaluation

How do you check that your own online evaluation is sound?

Compute and publish the duration for each metric, with the observation rate beside it. Most teams
have never seen the observation rate shown as a column.

Estimate the correlation between each proxy and the outcome, using past experiments where both
were measured. Show it next to the proxy on every dashboard.

Compute each gate's MDE and `days to usable`, and publish them beside the gate. A gate whose
capability is not stated is a gate nobody has checked.

Count your false alarms per quarter and compare them with the family-wise prediction. If they
match, the gate is working as designed, and the design is wrong.

Track how many gating metrics you have and when each was added. A count that only ever goes up is
the warning sign.

## 15. Advanced Concepts

This chapter assumed the gating metrics are independent. That is a generous assumption. Unusually
for this part, correcting it helps you. Metrics on the same system tend to move together, since a
bad release moves several at once. So the real family-wise false-alarm rate is *lower* than
$1 - (1-\alpha)^m$ suggests. That is real relief, but it has a limit. With perfect correlation,
the whole family would collapse to a single test. Typical correlations between quality metrics
leave most of the inflation in place. So trimming metrics is still the right move. It is just
slightly less urgent than the table suggests.

The proxy-error model assumes the correlation stays stable. There is a specific reason to doubt
that. Once a proxy is used to decide what ships, it becomes a target that teams optimise.
{{ch:ev-llm-judge}}'s divergence result then applies. Picking changes by the proxy pushes the
proxy up faster than the outcome. So **the correlation you measured before adopting the proxy
overstates the correlation you will have afterwards**. The rate of decay is the same variance
ratio as in that chapter. It means you should re-estimate a proxy's correlation from time to
time, not measure it once. Nobody does, because measuring it needs the expensive outcome
experiment the proxy was adopted to avoid. In plain words: the proxy slowly stops tracking what
you care about, and checking that is exactly the costly work you were trying to skip.

The MDE result connects with {{cite:singh2025leaderboard}}'s finding in a way worth naming. That
paper measured how unequal access to data lets one participant fit an evaluation's test
distribution better than another. The same thing happens inside a company. A team that runs many
more experiments than another learns more about how its metrics behave, including their noise.
It can then time and size its experiments better. **Experiment capacity is itself a resource,
and who has it changes who wins.** A team with a tenth of the traffic is not running the same
programme more slowly. It is running a different, weaker programme.

Finally, the deepest issue in this chapter is one the model cannot express. Every calculation
here assumes the tolerance is known. It assumes somebody has said "a 3% drop in task completion
is unacceptable and a 2% drop is fine." In practice, that number is almost never stated. So the
gate is written against statistical significance instead, which is a threshold about noise, not
about harm. **The MDE check is impossible without a stated tolerance.** That is why so few teams
do it. The check would first need a decision the organisation has been avoiding, and the gate
exists partly to avoid making it.

## 16. Connection to Previous Chapters

{{eq:canary-share-divides-the-sample-rate}} from {{ch:ops-deployment}} is one half of this
chapter's capability failure. The canary was sized for exposure, and the same setting is spent
as a detection budget.

{{eq:gate-placement-is-set-by-cost-times-escape}} from {{ch:ev-framework}} placed the gates. This
chapter asks whether the online ones can measure anything, and four of five cannot.

{{eq:evaluation-sets-decay-silently}} from {{ch:ops-prompt-versioning}} is why online evaluation
exists: the offline set represents last quarter. This chapter is the price of that need.

{{eq:optimising-against-a-judge-diverges}} from {{ch:ev-llm-judge}} controls how stable every
proxy correlation here is. {{sec:15-advanced-concepts}} argues that it makes measured
correlations too hopeful.

## 17. Exercises

1. Compute the duration for each of your metrics at a 3% relative effect. Which ones can you
   actually run?

2. Estimate the correlation between your main proxy and your outcome metric from past
   experiments. What decision error does it imply?

3. Compute the total cost, delay plus error, for three candidate proxies. Which one keeps it
   lowest?

4. Compute each of your gates' MDE and `days to usable`. How many are decorative?

5. Model a proxy whose correlation decays as people optimise against it. Find how long it stays
   the cheapest choice.

## 18. Interview Questions

1. Our A/B test on click-through says the new model is better. Should we ship?

2. Why does running a proxy experiment longer not fix the proxy problem?

3. We have twelve regression gates and the team ignores them. What happened?

4. Our gate has passed every release for a year. Is that good news?

5. How would you make an experiment on a rare outcome metric affordable?

6. What is the first number you compute before writing a regression gate?

## 19. Research Questions

1. How fast does a proxy's correlation with the outcome decay once it becomes something teams
   optimise?

2. What are realistic correlations between common product proxies and outcome metrics? How much
   do they vary between domains?

3. How much of the family-wise inflation survives once you allow for realistic correlation
   between gating metrics?

4. What share of deployed regression gates have an MDE bigger than their intended tolerance?

## 20. Chapter Summary

Online evaluation is where the framework meets real traffic, and traffic is scarcer than it
looks.

**Duration grows as CV² divided by observation rate**, so the outcome metric is the slowest thing
you own. A resolution survey takes **49 days** against **1.2** for a click, because the survey is
observed on only **0.8%** of sessions
({{eq:experiment-duration-is-set-by-outcome-variance}}). How often you see a metric and how much
it matters pull in opposite directions by construction.

So the experiment runs on a proxy. A proxy is a different measurement with an error rate you can
compute: **61.5%** correct calls at $\rho = 0.31$ against **93.5%** at $\rho = 0.86$
({{eq:a-fast-proxy-buys-speed-with-decision-error}}). Running longer does not improve it. Once you
price in the delay, the best choice is neither the fastest nor the most correlated metric. Task
completion costs **16,872** per decision, against **126,626** for the outcome and **85,792** for
the click. Pairing the comparison buys a factor of three, and model comparisons can pair in a way
most experiments cannot.

Regression gates fail twice. First, twelve metrics across forty releases give **18 false alarms a
quarter** ({{eq:gate-alarms-multiply-with-metrics-and-releases}}). Every statistical correction
trades those alarms for lost power: Bonferroni over 480 tests leaves **4.0%**. The fix is
pre-registration and one-sided testing, which is a decision, not a statistic.

Second, most gates cannot detect their own tolerance. At a 20% canary, the MDE is **5.07%**
against a **3.0%** tolerance, and **four of five** plausible gates fail the check
({{eq:a-gate-is-useless-if-mde-exceeds-tolerance}}). A gate that cannot detect its tolerance
returns `pass` forever. You cannot tell it apart from a working gate until a regression ships.

This chapter shares one theme with the rest of the part: a gap between what a measuring tool
reports and what it is able to report. A proxy reports, very precisely, an effect on a quantity
nobody asked about. A gate reports `pass` from a test with no power to say anything else. In
both cases the output looks fine, the process is followed, and the output tells you almost
nothing. And in both cases, one arithmetic check done before the tool was built would have shown
it.

Carry forward: **price the proxy in decision errors, not days**, and **compute the MDE before
writing the gate**.

## 21. Further Reading

- {{cite:card2020power}}: the power analysis this chapter applies to online experiments. It
  found that standard practice often uses too little data for the claims it makes.
- {{cite:breck2017}}: a checklist for whether a machine-learning system is ready for production.
  Its monitoring section is the closest earlier work on a discipline for gates.
- {{cite:sculley2015}}: configuration debt. A set of gating metrics that keeps growing is a clean
  example of it.
- {{cite:singh2025leaderboard}}: unequal access to evaluation, and who it favours.
  {{sec:15-advanced-concepts}} applies the same idea to experiment capacity inside a company.
