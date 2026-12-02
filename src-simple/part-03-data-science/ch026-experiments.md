---
id: ds-experiments
number: 26
part: III
tier: focused
status: reviewed
requires: [ds-causation, math-inference]
provides: [ab-test, randomisation-unit, sample-ratio-mismatch,
           guardrail-metric, novelty-effect, peeking]
citations: [kohavi2009]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Design an A/B test: the hypothesis, the metric, the randomisation unit and
   the duration.
2. Choose the randomisation unit correctly. Explain what goes wrong if you
   choose badly.
3. Compute the sample size you need before you run anything.
4. Run the sanity checks that catch a broken experiment.
5. Explain why peeking raises the false-positive rate, and say by how much.
6. Recognise novelty effects, interference and other threats to a valid result.
7. Interpret a result honestly — including a null result, where nothing
   significant was found.

## 2. Why This Matters

{{ch:ds-causation}} showed that only randomisation reliably supports a claim
about cause. This chapter shows how you do that in practice.

Companies that run many experiments have found something uncomfortable: **most
ideas do not work**. {{cite:kohavi2009}} reports that only a minority of tested
changes improve the metric they aim at. A large share actually make it worse.
That is where the value of experiments lies. They are not mainly for confirming
good ideas. They are a cheap way to catch the majority of ideas that are not
good. In plain words: an experiment is a filter that stops you shipping your
mistakes.

The ways experiments fail are specific and common:

- An experiment randomised at the wrong unit gives confidence intervals that
  are far too narrow ({{ch:ds-collection}}). It looks more certain than it is.
- An experiment stopped the first moment it looked significant has a
  false-positive rate several times higher than the stated level.
- An experiment that measures only the main metric can ship a change that
  raised conversion but broke page speed.

Each of these leads to a confident, wrong decision. Each can be prevented by a
check that takes minutes.

## 3. Prerequisites

You need {{ch:ds-causation}} for randomisation and why it works. You need
{{ch:math-inference}} for hypothesis testing, power, p-values and multiple
comparisons. You need {{ch:ds-collection}} for the *design effect* — how much
grouped data inflates variance. It comes back here as the randomisation-unit
problem.

## 4. Intuitive Explanation

### 4.1 The design, in order

An {{term:ab-test}} compares two versions of something — version A (the
current one, called *control*) and version B (the new one, called
*treatment*). You specify it fully before it runs. The order matters, because
each decision limits the next one:

```text
1. hypothesis        what change, expected to do what, why
2. primary metric    one number, precisely defined
3. guardrails        what must not get worse
4. effect size       the smallest lift worth shipping
5. randomisation unit what gets assigned
6. sample size       computed from 2, 4 and 5
7. duration          from 6 and traffic; at least one full weekly cycle
8. analysis plan     the test, written down, before any data
```

Writing steps 1-8 down before you start is what makes the result mean
something. If you choose your analysis after seeing the data, you are not
testing anymore. You are picking the answer you like ({{ch:math-inference}}).
It is like deciding which shots count after you see where the darts landed.

### 4.2 The randomisation unit

The {{term:randomisation-unit}} is the thing you assign to A or B. It is usually
a user. Choosing something smaller than a user is the most common design error.

**Suppose you randomise by request or session.** Then the same person sees both
versions. That spoils the comparison: how they behave under B is shaped by
having seen A. Worse, the observations are no longer independent. So every
standard error you compute is wrong.

**Suppose you randomise by user.** Then the analysis must also be per user. If
you randomise by user but analyse per event (per click, per order), you hit the
clustering problem from {{ch:ds-collection}}. One user's events are alike, so
they carry less fresh information than they seem to. The design effect inflates
the true variance by $1 + (\bar{m}-1)\rho$. Here m-bar is the average number of
events per user, and rho is how similar one user's events are to each other.
Intervals computed on events are then far too narrow.

> IMPORTANT: The rule: **the unit of randomisation must be the unit of
> analysis.** Randomise by user, analyse per user. If the metric is naturally
> per event, first turn it into one value per user — mean revenue per user, not
> mean revenue per order.

### 4.3 Guardrails

The *primary metric* is what you hope to improve. A {{term:guardrail-metric}}
is what you refuse to damage.

Consider a checkout redesign that raises conversion by 2% but adds 400 ms to
page load time. It may be a net loss. Or consider a recommendation change that
raises clicks but shortens sessions. It has probably found a way to be annoying.
Without guardrails, both of these would ship, because the primary metric moved
the right way.

Common guardrails are: latency (speed), error rate, crash rate, unsubscribes,
support contacts, and a revenue-per-user figure if the primary metric is about
engagement.

### 4.4 Peeking

The most common analysis error is to check the result again and again, and stop
as soon as $p < 0.05$.

This is not a small bending of the rules. A fixed-sample test keeps the
false-positive rate at 5% *for one look*. If you check every day for two weeks,
you get fourteen chances. When there is truly no effect, the chance of crossing
the line at *some* point is far above 5%. {{sec:6-mathematical-foundation}}
measures it at around 25-30% for realistic checking schedules. In plain words:
instead of being fooled one time in twenty, you are fooled about one time in
four.

{{term:peeking}} feels harmless because each single test is valid. The problem
is the *stopping rule*. By stopping when the result looks best, you
automatically pick the noisiest, luckiest moment.

## 5. Formal Explanation

### 5.1 Sample size

From {{ch:math-inference}}, for comparing two proportions:

$$
n \approx \frac{2\,(z_{\alpha/2} + z_{\beta})^{2}\,\bar{p}(1-\bar{p})}{\delta^{2}}
$$ (eq:ab-sample-size)

This is the number needed per variant (per arm), with $z_{0.025} = 1.96$ and
$z_{0.20} = 0.84$. Those two values come from a 5% significance level and 80%
power. The p-bar term is the average baseline rate, and delta is the smallest
effect you want to detect.

For a continuous metric (like revenue) with standard deviation $\sigma$:

$$
n \approx \frac{2\,(z_{\alpha/2} + z_{\beta})^{2}\,\sigma^{2}}{\delta^{2}}
$$ (eq:ab-sample-size-continuous)

The $\delta^{2}$ on the bottom is what really limits you. Halve the effect you
want to detect, and the cost goes up four times. Compute this **before** you
run. If the answer is more traffic than you have, the experiment cannot answer
your question. It is far better to learn that now than after three weeks of
waiting.

### 5.2 Sanity checks

Run three checks before you look at the result. If any fails, the experiment is
broken. Throw the result away — do not try to interpret it.

**{{term:sample-ratio-mismatch}} (SRM).** The split you observe should match the
split you intended — for example 50/50. Test it with chi-squared:

$$
\chi^{2} = \sum_{i} \frac{(O_i - E_i)^{2}}{E_i}
$$ (eq:srm-chi-squared)

Here O is the observed count in each arm and E is the expected count. An SRM
p-value below about 0.001 almost always means a bug. Typical causes: a redirect
that loses users, a bot filter applied to only one arm, or a logging failure.
It does not mean you found something interesting.

**Pre-experiment equivalence.** Metrics measured *before* assignment should be
the same in both arms. If they differ, the randomisation did not work.

**A/A test.** Run the experiment with both arms identical. It should "find"
something only about 5% of the time — that is the false-positive rate. If it
finds something more often, your pipeline is broken.

### 5.3 Threats to validity

{#tbl:validity-threats caption="Threats to an experiment's validity, and the standard mitigation for each."}

| Threat | Mechanism | Mitigation |
|---|---|---|
| {{term:novelty-effect}} | users react to newness, not quality | run longer; compare weeks |
| Primacy | users prefer the familiar; early results understate | same |
| Interference | treated users affect control users | cluster randomisation |
| Selection | assignment correlates with a covariate | check pre-period balance |
| Survivorship | analysis restricted to users who stayed | analyse all assigned |
| Multiple metrics | many tests, one significant | pre-register the primary |
| Seasonality | the period is unrepresentative | full weekly cycles |

**Interference** needs special mention, because it breaks the independence
assumption completely. In a marketplace, showing a discount to the treatment
group uses up stock that the control group would have bought. In a social
network, treated users influence their untreated friends. Standard A/B
randomisation is invalid in both cases. The fix is to randomise whole clusters —
regions, markets, social communities — instead of individuals. That costs a lot
of power, because you now have far fewer independent units.

### 5.4 Analysis

For the difference between two proportions:

$$
\hat{\delta} = \hat{p}_B - \hat{p}_A,
\qquad
\text{SE} = \sqrt{\frac{\hat{p}_A(1-\hat{p}_A)}{n_A}
                 + \frac{\hat{p}_B(1-\hat{p}_B)}{n_B}}
$$ (eq:ab-analysis)

The first part is the estimated effect: B's rate minus A's rate. The second is
its standard error (SE) — how much that estimate would wobble by chance.

Report the estimated effect with its confidence interval, not just a p-value.
"+1.2% [0.3%, 2.1%]" tells you a lot. "p = 0.011" tells you little.

**Report null results as intervals too.** "No significant difference" says
almost nothing. "The effect was +0.1% [−0.9%, +1.1%]" says the experiment ruled
out anything larger than about 1%. That is a real finding. But if the interval
is [−8%, +8%], the experiment was underpowered — too small — and concluded
nothing at all.

### 5.5 Experimenting on people

An A/B test is an experiment on people. They did not agree to a specific
intervention. That limits what you may test.

Mature experimentation teams follow three practices.

**A harm threshold with automatic stopping.** Decide in advance how much damage
stops the experiment at once, and automate that. An experiment that is clearly
harming its treatment arm should not wait for the weekly review meeting.

**Restraint on sensitive manipulations.** Some experiments deliberately affect
mood, exploit known mental biases, or show different prices to similar
customers. These draw fair objections. In several countries they also create
legal risk. "We can measure it" is not the same as "we are allowed to do it."

**Review for anything beyond interface changes.** A layout test needs no
oversight. An experiment that changes what a vulnerable user is shown does. An
experimentation platform should build that distinction into its rules, rather
than leave it to each person's judgement.

There is also a purely practical point. If you run many experiments at once on
overlapping groups of users, they interact. A platform without an assignment
layer that handles this will report effects that are partly caused by the other
experiments running at the same time.

> IMPORTANT: Remember that the control arm is being experimented on too.
> Holding back an improvement you believe in is a deliberate choice, and it has
> a cost. That is why experiments should be sized to finish promptly, not left
> running forever to gain extra precision.

### 5.6 Variance reduction

Cost grows with $\sigma^{2}/\delta^{2}$. So reducing variance works just like
getting more traffic for free.

**CUPED** (Controlled-experiment Using Pre-Experiment Data) is the standard
technique. If $X$ is a measurement of the same metric from before the
experiment, define

$$
Y^{\text{adj}} = Y - \theta\,(X - \bar{X}),
\qquad
\theta = \frac{\Cov(Y, X)}{\Var(X)}
$$ (eq:cuped)

In plain words: you subtract out the part of each user's result that you could
already predict from their past behaviour. What is left is less noisy.

The adjusted metric has the same expected value, because $X$ is pre-treatment (measured before the experiment),
so it cannot be affected by the assignment. Its variance shrinks by a factor of
$1 - \rho^{2}$, where $\rho$ is the correlation between the before and after
measurements.

With $\rho = 0.7$, the variance drops by 49%. The sample size you need roughly
halves. This is the same idea as adjusting for a variable that predicts only the
outcome, from {{ch:ds-causation}}: free precision from a variable that cannot
add bias.

## 6. Mathematical Foundation

### 6.1 Why peeking inflates the false-positive rate

When there is no real effect, the test statistic wanders like a *random walk*
as data comes in — a path that drifts up and down by chance. A fixed-sample test
asks: is it past the threshold at one chosen point? Peeking asks: is it *ever*
past the threshold?

Suppose the statistic were independent at each of $k$ looks. Then the chance of
at least one false alarm (the *familywise error*) would be $1 - (1-\alpha)^{k}$.
That is 40% for $k = 10$. In reality, successive looks are strongly linked,
because each one shares most of its data with the one before. So the true
inflation is smaller than that bound, but still severe.

Now suppose you monitor continuously with a fixed threshold. The false-positive
rate then approaches **1** as the sample grows without limit. A random walk
crosses any fixed line eventually, with probability one. In practice, with daily
checks over two weeks, the rate is usually 20-30% rather than 5%.

{{sec:7-implementation}} measures this by simulation. That is the only truly
convincing way to see it.

The fixes:

- **Fix the sample size in advance** and look once. This is the simplest and
  always correct.
- **Sequential testing** with an alpha-spending function. This raises the bar
  at each look so that the total error stays at $\alpha$. Think of it as a
  budget of false-alarm chances that you spend a little at a time.
- **Always-valid inference**. This gives *confidence sequences* — intervals
  that stay valid at every point in time at once.

### 6.2 The cost of the wrong randomisation unit

If you randomise by user but analyse by event, the design effect from
{{ch:ds-collection}} applies:

$$
\text{DEFF} = 1 + (\bar{m} - 1)\rho
$$

Here $\bar{m}$ is the average number of events per user, and $\rho$ the
intra-user correlation — how alike one user's events are.

The standard error is too small by a factor of $\sqrt{\text{DEFF}}$. So an
interval labelled 95% really covers the truth far less than 95% of the time.
Take 20 events per user and $\rho = 0.25$. Then DEFF is 5.75, and the interval
is 2.4× too narrow. That means a "significant" result at $p = 0.01$ may not be
significant at all.

The right analysis first turns each user's events into one value. This loses
nothing. For an effect measured per user, the per-user mean is the *sufficient
statistic* — it holds all the information the data has about that effect.

### 6.3 Why one weekly cycle is a minimum

Behaviour changes in a regular way across the days of the week. If you run only
Monday to Thursday, you measure weekday behaviour. That estimate applies to a
population that includes weekends only if the treatment works the same on both.
But that is exactly the kind of assumption experiments exist to avoid.

Running a whole number of weeks also removes one more source of difference. If
users join continuously, each arm gets the same mix of days.

Novelty is the other timing issue. If a treatment's effect fades over time,
measuring in week one overstates the lasting effect. To check, compare the effect
in week one with the effect in week two. A large drop suggests novelty — people
reacting to something new — rather than a real improvement.

## 7. Implementation

```python {tier=A name=ab-test-analysis}
"""Designing and analysing an A/B test, with the failure modes measured.
"""
import numpy as np
from scipy import stats

rng = np.random.default_rng(0)

# --- eq. 26.1: sample size before anything else -----------------------------
def sample_size(baseline, mde, alpha=0.05, power=0.80):
    za = stats.norm.ppf(1 - alpha / 2)
    zb = stats.norm.ppf(power)
    p = baseline
    return int(np.ceil(2 * (za + zb) ** 2 * p * (1 - p) / mde ** 2))


print("=" * 72)
print("design: how much traffic does this question need?")
print("=" * 72)
print(f"{'baseline':>9} {'MDE':>7} {'n per arm':>11} {'days at 5k/day':>16}")
for baseline in (0.05, 0.15):
    for mde in (0.005, 0.01, 0.02):
        n = sample_size(baseline, mde)
        print(f"{baseline:>9.0%} {mde:>7.1%} {n:>11,} {2*n/5000:>16.1f}")
print("\nHalving the MDE quadruples the cost (the delta^2 in eq. 26.1).")

# --- sanity check: sample ratio mismatch ------------------------------------
print("\n" + "=" * 72)
print("sanity check 1: sample ratio mismatch (eq. 26.3)")
print("=" * 72)


def srm_check(n_a, n_b, expected=0.5):
    total = n_a + n_b
    exp_a, exp_b = total * expected, total * (1 - expected)
    chi2 = (n_a - exp_a) ** 2 / exp_a + (n_b - exp_b) ** 2 / exp_b
    return chi2, 1 - stats.chi2.cdf(chi2, df=1)


print(f"{'split':<22} {'chi2':>9} {'p-value':>11} {'verdict'}")
for label, (a, b) in {
    "50000 / 50000 (clean)": (50_000, 50_000),
    "50000 / 49800 (noise)": (50_000, 49_800),
    "50000 / 48500 (BUG)":   (50_000, 48_500),
}.items():
    chi2, p = srm_check(a, b)
    verdict = "BROKEN — discard" if p < 0.001 else "fine"
    print(f"{label:<22} {chi2:>9.2f} {p:>11.2e} {verdict}")
print("\nAn SRM is a bug report, not a finding. A 1.5% shortfall in one arm")
print("has a p-value near zero at this scale and means users were lost.")

# --- section 6.1: peeking, measured -----------------------------------------
print("\n" + "=" * 72)
print("peeking: the false-positive rate under a NULL effect")
print("=" * 72)


def run_experiment(n_total, true_lift, peeks, baseline=0.10, alpha=0.05):
    """Return True if the experiment 'wins' under the given peeking schedule."""
    a = rng.random(n_total) < baseline
    b = rng.random(n_total) < baseline + true_lift
    checkpoints = np.linspace(n_total // peeks, n_total, peeks).astype(int)
    for n in checkpoints:
        pa, pb = a[:n].mean(), b[:n].mean()
        se = np.sqrt(pa * (1 - pa) / n + pb * (1 - pb) / n)
        if se > 0 and abs(pb - pa) / se > stats.norm.ppf(1 - alpha / 2):
            return True
    return False


N, TRIALS = 20_000, 1500
print(f"{'peeks':>7} {'false-positive rate':>22} {'inflation vs 5%':>18}")
for peeks in (1, 2, 5, 10, 20):
    hits = sum(run_experiment(N, 0.0, peeks) for _ in range(TRIALS))
    rate = hits / TRIALS
    print(f"{peeks:>7} {rate:>21.1%} {rate/0.05:>17.1f}x")

print("\nThere is no real effect in any of these runs. Checking twenty times")
print("instead of once turns a 5% error rate into something several times")
print("larger — the stopping rule selects for the noisiest moment.")

# --- eq. 26.4: analysis, reported properly ----------------------------------
print("\n" + "=" * 72)
print("analysis: report the interval, not the p-value")
print("=" * 72)


def analyse(conv_a, n_a, conv_b, n_b, alpha=0.05):
    pa, pb = conv_a / n_a, conv_b / n_b
    diff = pb - pa
    se = np.sqrt(pa * (1 - pa) / n_a + pb * (1 - pb) / n_b)
    z = diff / se
    p = 2 * (1 - stats.norm.cdf(abs(z)))
    half = stats.norm.ppf(1 - alpha / 2) * se
    return {"a": pa, "b": pb, "diff": diff, "ci": (diff - half, diff + half),
            "p": p, "rel": diff / pa}


scenarios = {
    "clear win":        (4800, 60_000, 5250, 60_000),
    "no effect, tight": (6000, 80_000, 6030, 80_000),
    "underpowered":     (140,   1_500,  160,   1_500),
}
for label, (ca, na, cb, nb) in scenarios.items():
    r = analyse(ca, na, cb, nb)
    lo, hi = r["ci"]
    sig = "significant" if r["p"] < 0.05 else "not significant"
    print(f"\n{label}:")
    print(f"  A {r['a']:.3%}  B {r['b']:.3%}  "
          f"diff {r['diff']:+.3%} ({r['rel']:+.1%} relative)")
    print(f"  95% CI [{lo:+.3%}, {hi:+.3%}]   p = {r['p']:.4f}  ({sig})")

print("\nThe second and third are both 'not significant' and mean completely")
print("different things. The tight one rules out any effect above ~0.2pp;")
print("the underpowered one rules out nothing and should not be reported as")
print("evidence of no effect.")

# --- eq. 26.6: CUPED variance reduction -------------------------------------
print("\n" + "=" * 72)
print("CUPED: free precision from pre-experiment data (eq. 26.6)")
print("=" * 72)

n = 40_000
for rho in (0.3, 0.5, 0.7, 0.9):
    pre = rng.normal(100, 25, n)
    noise_sd = 25 * np.sqrt(1 / rho ** 2 - 1)
    post = pre + rng.normal(0, noise_sd, n)
    assign = rng.random(n) < 0.5
    post = post + assign * 2.0                       # a true +2.0 effect

    naive = post[assign].mean() - post[~assign].mean()
    naive_se = np.sqrt(post[assign].var(ddof=1) / assign.sum()
                       + post[~assign].var(ddof=1) / (~assign).sum())

    theta = np.cov(post, pre)[0, 1] / pre.var(ddof=1)
    adj = post - theta * (pre - pre.mean())
    cuped = adj[assign].mean() - adj[~assign].mean()
    cuped_se = np.sqrt(adj[assign].var(ddof=1) / assign.sum()
                       + adj[~assign].var(ddof=1) / (~assign).sum())

    actual_rho = np.corrcoef(pre, post)[0, 1]
    print(f"rho={actual_rho:.2f}  naive {naive:+.3f} +/- {1.96*naive_se:.3f}   "
          f"CUPED {cuped:+.3f} +/- {1.96*cuped_se:.3f}   "
          f"variance x{(cuped_se/naive_se)**2:.2f} "
          f"(predicted {1-actual_rho**2:.2f})")

print("\nBoth estimate the same effect. CUPED's variance reduction of")
print("1 - rho^2 means at rho=0.7 you need roughly half the traffic.")
```

## 8. Practical Example

Here is an experiment run from start to finish, including the checks that must
pass before you trust the result.

```python {tier=A name=experiment-end-to-end}
"""A complete experiment: design, sanity checks, analysis, decision.

The randomisation-unit error is demonstrated explicitly, because it is the
most common way an experiment's conclusion is wrong while looking correct.
"""
import numpy as np
from scipy import stats

rng = np.random.default_rng(7)

# --- the design, fixed in advance -------------------------------------------
DESIGN = {
    "hypothesis": "a simplified checkout raises completion",
    "primary": "checkout completion rate per user",
    "guardrails": ["p95 latency", "support contacts per user"],
    "baseline": 0.22,
    "mde": 0.015,
    "alpha": 0.05,
    "power": 0.80,
}
za = stats.norm.ppf(1 - DESIGN["alpha"] / 2)
zb = stats.norm.ppf(DESIGN["power"])
p = DESIGN["baseline"]
n_required = int(np.ceil(2 * (za + zb) ** 2 * p * (1 - p) / DESIGN["mde"] ** 2))

print("PRE-REGISTERED DESIGN")
for k, v in DESIGN.items():
    print(f"  {k:<12} {v}")
print(f"  {'n per arm':<12} {n_required:,}")

# --- simulate the experiment -------------------------------------------------
n_users = n_required
TRUE_LIFT = 0.018                       # a real effect, slightly above the MDE

user_prop = rng.beta(2, 6, n_users * 2)          # per-user baseline propensity
assign = rng.random(n_users * 2) < 0.5
sessions = rng.poisson(6, n_users * 2) + 1       # multiple sessions per user

completed, total_sessions, latency, support = [], [], [], []
for i in range(n_users * 2):
    p_i = np.clip(user_prop[i] + (TRUE_LIFT if assign[i] else 0), 0, 1)
    s = sessions[i]
    c = rng.binomial(s, p_i)
    completed.append(c)
    total_sessions.append(s)
    latency.append(rng.gamma(3, 60) * (1.22 if assign[i] else 1.0))  # slower!
    support.append(rng.poisson(0.05))

completed = np.array(completed); total_sessions = np.array(total_sessions)
latency = np.array(latency); support = np.array(support)

# --- sanity checks before looking at the result -----------------------------
print("\n" + "=" * 72)
print("SANITY CHECKS")
print("=" * 72)
n_a, n_b = int((~assign).sum()), int(assign.sum())
chi2 = ((n_a - (n_a+n_b)/2) ** 2 / ((n_a+n_b)/2)
        + (n_b - (n_a+n_b)/2) ** 2 / ((n_a+n_b)/2))
srm_p = 1 - stats.chi2.cdf(chi2, 1)
print(f"  sample ratio    : {n_a:,} / {n_b:,}  p = {srm_p:.3f}  "
      f"{'OK' if srm_p > 0.001 else 'BROKEN'}")

pre_a, pre_b = user_prop[~assign].mean(), user_prop[assign].mean()
pre_se = np.sqrt(user_prop[~assign].var()/n_a + user_prop[assign].var()/n_b)
pre_z = (pre_b - pre_a) / pre_se
print(f"  pre-period balance: {pre_a:.4f} vs {pre_b:.4f}, z = {pre_z:+.2f}  "
      f"{'OK' if abs(pre_z) < 3 else 'IMBALANCED'}")

# --- the randomisation-unit error -------------------------------------------
print("\n" + "=" * 72)
print("ANALYSIS — and why the unit matters")
print("=" * 72)

# WRONG: analyse per session, when randomisation was per user.
sess_a = completed[~assign].sum() / total_sessions[~assign].sum()
sess_b = completed[assign].sum() / total_sessions[assign].sum()
n_sess_a, n_sess_b = total_sessions[~assign].sum(), total_sessions[assign].sum()
se_sess = np.sqrt(sess_a*(1-sess_a)/n_sess_a + sess_b*(1-sess_b)/n_sess_b)

# RIGHT: aggregate to one value per user first.
rate_a = (completed / total_sessions)[~assign]
rate_b = (completed / total_sessions)[assign]
se_user = np.sqrt(rate_a.var(ddof=1)/len(rate_a) + rate_b.var(ddof=1)/len(rate_b))
diff_user = rate_b.mean() - rate_a.mean()

print(f"{'analysis unit':<18} {'estimate':>10} {'std error':>11} "
      f"{'95% CI':>22} {'z':>7}")
print(f"{'per session (WRONG)':<18} {sess_b-sess_a:>+10.4f} {se_sess:>11.5f} "
      f"{f'[{sess_b-sess_a-1.96*se_sess:+.4f}, {sess_b-sess_a+1.96*se_sess:+.4f}]':>22} "
      f"{(sess_b-sess_a)/se_sess:>7.1f}")
print(f"{'per user (RIGHT)':<18} {diff_user:>+10.4f} {se_user:>11.5f} "
      f"{f'[{diff_user-1.96*se_user:+.4f}, {diff_user+1.96*se_user:+.4f}]':>22} "
      f"{diff_user/se_user:>7.1f}")
print(f"\nThe per-session interval is {se_user/se_sess:.1f}x too narrow. Both")
print("estimate a similar effect; only one reports honest uncertainty.")
print("Randomisation was per user, so analysis must be per user (section 6.2).")

# --- guardrails ---------------------------------------------------------------
print("\n" + "=" * 72)
print("GUARDRAILS")
print("=" * 72)
lat_a, lat_b = np.percentile(latency[~assign], 95), np.percentile(latency[assign], 95)
sup_a, sup_b = support[~assign].mean(), support[assign].mean()
sup_se = np.sqrt(support[~assign].var()/n_a + support[assign].var()/n_b)

print(f"  p95 latency        : {lat_a:.0f} ms -> {lat_b:.0f} ms  "
      f"({(lat_b/lat_a - 1):+.1%})   "
      f"{'BREACH' if lat_b/lat_a - 1 > 0.05 else 'ok'}")
print(f"  support per user   : {sup_a:.4f} -> {sup_b:.4f}  "
      f"(z = {(sup_b-sup_a)/sup_se:+.2f})   ok")

# --- the decision -------------------------------------------------------------
print("\n" + "=" * 72)
print("DECISION")
print("=" * 72)
significant = abs(diff_user / se_user) > 1.96
practical = diff_user > DESIGN["mde"]
guardrail_ok = (lat_b / lat_a - 1) <= 0.05

print(f"  primary metric significant : {significant}")
print(f"  effect exceeds the MDE     : {practical} "
      f"({diff_user:+.4f} vs {DESIGN['mde']:+.4f})")
print(f"  guardrails passed          : {guardrail_ok}")
print(f"\n  -> {'SHIP' if (significant and practical and guardrail_ok) else 'DO NOT SHIP'}")
print("\nThe primary metric moved in the right direction and is statistically")
print("significant. The latency guardrail failed. Without the guardrail this")
print("would have shipped a change that trades checkout completion against")
print("page speed — a trade nobody agreed to make.")
```

## 9. Common Mistakes

**Peeking and stopping early.** This multiplies the false-positive rate several
times over.

**Randomising by session and analysing by user, or the reverse.** The unit of
randomisation must be the unit of analysis.

**Analysing per event after randomising per user.** The intervals come out far
too narrow ({{ch:ds-collection}}).

**No guardrails.** You ship wins that were paid for with costs nobody measured.

**Not computing the sample size first.** Underpowered experiments waste traffic
and produce misleading positives ({{ch:math-inference}}).

**Ignoring an SRM.** It is a bug, not a finding.

**Running for less than a full week.** The mix of weekdays spoils the
comparison.

**Reporting a null result without an interval.** "No difference" and "ruled out
anything above 0.2%" are different claims.

**Testing many metrics and reporting the one that was significant.** Decide and
write down the primary metric in advance (*pre-register* it).

**Ignoring interference.** In marketplaces and social products, standard A/B
randomisation is invalid.

**Shipping on a week-one result.** Novelty effects fade.

## 10. Connection to Previous Chapters

{{ch:ds-causation}} showed why randomisation supports a causal claim. This
chapter puts it into practice. Every sanity check here is verifying that
{{eq:ignorability}} really held. {{ch:math-inference}} supplies the sample size,
the confidence intervals, the power calculation, and the multiple-comparisons
argument that peeking breaks. {{ch:ds-collection}} supplies the design effect.
It comes back as the randomisation-unit error, and is measured in
{{sec:8-practical-example}}.

Looking ahead: {{ch:ds-leakage}} covers the offline version of the same problem —
a validation split that does not look like real deployment.

Beyond Part III: {{ch:ev-online}} extends experiments to deploying models and to
regression gates (checks that block a release if quality drops).
{{ch:sd-fault-tolerance}} covers the mechanics of rolling changes out.
{{cite:kohavi2009}} is the standard reference for practitioners.

## 11. Exercises

**Beginner**

1. List the eight design decisions you should make before an experiment.
2. Compute the sample size for a 12% baseline and a 1pp MDE (minimum detectable
   effect of 1 percentage point).
3. Why must the randomisation unit equal the analysis unit?
4. Give three guardrail metrics for a checkout redesign.
5. What does an SRM tell you, and what should you do about it?

**Intermediate**

6. Explain why peeking raises the false-positive rate. Refer to the stopping
   rule, not the individual tests.
7. An experiment randomised by user is analysed per event. There are 15 events
   per user and $\rho = 0.2$. By what factor is the interval too narrow?
8. A result is "not significant" with a CI of [−9%, +10%]. What can you
   conclude?
9. Use {{eq:cuped}} to compute the variance reduction at $\rho = 0.6$. What
   saving in required traffic does that give?
10. Design an experiment for a two-sided marketplace. What breaks, and what do
    you do instead?
11. Your test ran Monday to Thursday and won. What worries you?

**Advanced**

12. Derive {{eq:ab-sample-size}} from the power requirement.
13. Show that CUPED is unbiased. Explain exactly why $X$ must be measured
    before treatment.
14. Simulate a random walk when there is no effect. Show that the chance of
    crossing the threshold approaches 1 as the time horizon grows.
15. Design a sequential test with an alpha-spending function. Check by
    simulation that it controls the overall error rate.
16. Explain how interference biases a standard A/B estimate in a marketplace,
    and in which direction.

**Implementation**

17. Build an experiment analyser. In one report it should give the estimate,
    CI, p-value, SRM check and pre-period balance check.
18. Implement CUPED. Measure the variance reduction you get and compare it with
    $1 - \rho^{2}$ over a range of $\rho$.
19. Simulate the peeking experiment with a sequential boundary. Confirm the
    false-positive rate goes back to 5%.
20. Write a power calculator. It should take past variance and traffic, and
    return the effect you can detect in a given duration.

**Reasoning**

21. Most tested ideas do not work. What does that mean for how a team should
    split its effort between coming up with ideas and testing them?
22. A stakeholder wants to stop an experiment early because it is "clearly
    winning". Explain the problem in terms they will accept. Propose an
    alternative.

## 12. Chapter Summary

You specify an A/B test fully before it runs: hypothesis, primary metric,
guardrails, minimum detectable effect, randomisation unit, sample size, duration
and analysis plan. If you choose the analysis after seeing the data, the test
becomes a way of picking the answer you like.

The randomisation unit must equal the analysis unit. If you randomise by user
and analyse per event, the design effect applies. It makes the standard error
too small by $\sqrt{1 + (\bar{m}-1)\rho}$. That is often a factor of two or
more — enough to turn a null result into a "significant" one.

Sample size grows with $\sigma^{2}/\delta^{2}$. So halving the effect you want
to detect makes the experiment four times as expensive. Computing it first tells
you whether your traffic can answer the question at all.

Three sanity checks guard the result: sample ratio mismatch, pre-period balance,
and an A/A test. If one fails, the experiment is broken. Throw the result away;
do not interpret it.

Peeking multiplies the false-positive rate several times over, because the
stopping rule picks the noisiest moment. With continuous monitoring and a fixed
threshold, the error rate heads towards one. Fix the sample size, or use a
sequential method built for repeated looks.

Guardrail metrics catch wins that were paid for with unmeasured costs. Report
effects as intervals rather than p-values. Report null results as intervals
too. "No significant difference" mixes up two very different things: ruling out
a small effect, and learning nothing.

CUPED cuts variance by a factor of $1 - \rho^{2}$ using data from before the
experiment. It adds no bias, because a variable measured before treatment cannot
be changed by the assignment. At $\rho = 0.7$ it halves the traffic you need.
