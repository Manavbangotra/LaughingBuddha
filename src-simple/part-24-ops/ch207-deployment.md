---
id: ops-deployment
number: 207
part: XXIV
tier: full
status: draft
requires: [detection-time-sets-the-blast-radius, semantic-breaker-is-affordable,
           derived-copies-multiply-contradiction, diagnosis-cost-grows-with-unpinned-artefacts]
provides: [canary-share-divides-the-sample-rate, exposure-is-invariant-to-canary-size,
           rollback-restores-code-not-state, reversibility-is-a-design-property]
citations: [breck2017, paleyes2020deployment, sculley2015, cemri2025mast]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Compute how long a *canary* takes to detect a *semantic* signal. A canary is a small
  share of traffic that gets a new version first. A semantic signal is a change in how
  often answers are *wrong*, as opposed to a crash or an error code. You will show that
  detection time is inversely proportional to the canary share: halve the share, double
  the time.
- Prove that the total *exposure* during detection — how many requests see the bad
  version before you notice — is *invariant* to canary size. It does not change at all.
  Then identify what, as a result, really does decide the right size.
- Explain why subtle regressions need larger canaries, not smaller ones. (A *regression*
  is a change that makes things worse.)
- List what a *rollback* — switching back to the old version — does and does not
  restore. Compute the share of damage that can be recovered.
- Show why a small canary turns damage that could have been recovered into permanent
  damage.

## 2. Why This Matters

The canary is the standard way to limit the damage of a bad *deploy* (a release of a new
version). It gets its name from the canary that miners carried underground: if the bird
got sick, the miners knew the air was bad before it hurt them. The canary share is
usually chosen out of habit — one percent, five percent. That habit grew up around
*availability* signals: is the service up, is it returning errors? Those signals show up
in seconds.

{{sec:9-practical-example}} shows what happens when the same habit meets a semantic
signal. Detecting a doubled error rate takes **2234.6 hours** at a 1% canary. That is more
than three months. The reason is that a canary sees only its share of traffic, and the
sampling arithmetic of {{ch:sd-fault-tolerance}} applies to that share alone
({{eq:canary-share-divides-the-sample-rate}}).

Then comes the result that changes how you should think about the decision: **exposure
during detection is identical at every canary size**. It is 93,855 requests at 1% and
also at 50% ({{eq:exposure-is-invariant-to-canary-size}}). A smaller canary does not
reduce the *blast radius* — how much harm a bad change does. It only slows the rate at
which harm builds up, and it stretches the time window by the same factor. The total is
the same. In plain words: a slow leak for a long time fills the same bucket as a fast
leak for a short time.

The second half of the chapter asks what rollback actually recovers. The answer is
**10%** ({{eq:rollback-restores-code-not-state}}). The rest has already happened: answers
were served, caches were filled, records were written. Worse, the two halves combine. At
a 1% canary, the change stays live so long that **87%** of the damage becomes permanent.
At 50% it is **46%**.

## 3. Prerequisites

You need {{eq:detection-time-sets-the-blast-radius}} and
{{eq:semantic-breaker-is-affordable}} from {{ch:sd-fault-tolerance}}. That chapter worked
out how many answers you must review to notice a change in error rate. Here the same
arithmetic is applied to only a fraction of traffic. Everything in this chapter follows
from that one substitution.

{{eq:derived-copies-multiply-contradiction}} from {{ch:sd-storage}} explains why rollback
recovers so little. The system is full of *derived state* — data built from the model's
outputs, such as caches and indexes — and reverting the code does not touch it.

{{eq:diagnosis-cost-grows-with-unpinned-artefacts}} from {{ch:ops-versioning}} matters too.
A long canary window is also a long *attribution window*: a long stretch of time in which
you have to work out which change caused a problem.

## 4. Intuitive Explanation

The canary argument is one of the most settled ideas in operations. It goes like this.
Do not give a new version to everyone at once. Give it to one percent, watch, and if
something breaks, only one percent of your users were hurt.

That is correct. And the reason it is correct is that it was invented for failures you
can see straight away. A new version that returns errors gives itself away within
seconds. A few dozen *500s* (the HTTP code for "server error") and nobody is in any
doubt. So the canary runs for minutes, one percent of users are affected for minutes, and
the arithmetic works out beautifully.

Now swap in the kind of failure this book has been about. The new version does not
return errors. It returns confident, well-formed, believable answers that are wrong more
often than before. {{ch:sd-architecture}} showed that nothing in the software stack
notices this. {{ch:sd-fault-tolerance}} showed what it takes to notice it: a *sampled
review stream* (a small random share of answers checked by people or a grader), and
enough reviewed samples to tell a real change in error rate apart from random noise.

Here is the problem. Your canary is one percent of traffic. Your review stream samples
half a percent of that. So you are reviewing one answer in twenty thousand. And you need
about a hundred and fifty reviewed answers to be confident. That is not minutes. For the
service in {{sec:9-practical-example}} it is over two thousand hours.

So the canary runs for three months. And during those three months, one percent of your
users are getting worse answers.

Now do the multiplication, because this is the part that surprises people. One percent
of traffic for two thousand hours. If you had used a fifty percent canary, you would have
caught the problem in forty-five hours — fifty times faster. You would have exposed fifty
times as many users per hour, but for a fiftieth as long.

**The same number of requests either way.** Exposure is share multiplied by duration.
Detection time is inversely proportional to share. So the two cancel exactly. Think of
it like this: 1 person drinking from a bad bottle for 50 days, or 50 people drinking from
it for 1 day. The same amount of bad water gets drunk.

A small canary does not limit the blast radius of a semantic regression. It limits the
*rate*, and stretches the duration to match.

Once you see that, the question changes. If the total damage is fixed, what actually
differs between canary sizes? Two things.

- A long canary delays the improvement for everyone outside it. And most deploys are
  improvements. Every hour the canary runs, most users are stuck on the older, usually
  worse, version.
- A large canary exposes more *distinct customers* — more different people — and that
  costs something however long it lasts: support load, notifications, trust that does
  not come back.

Those two pull in opposite directions, so there is a best size somewhere in the middle.
In {{sec:9-practical-example}} it is twenty percent — not one.

The second half of the chapter is about the word "rollback". People use it as though it
undoes things. It undoes the deploy. It does not undo what the deploy did while it was
live: the answers people read, the caches those answers filled, the records that tools
wrote, the conversations that went somewhere they would not otherwise have gone.

Roughly ten percent of a bad deploy's damage lies in the future, so it can be reverted.
Ninety percent has already happened.

And that combines with the canary result in the worst possible way. A small canary keeps
the change live for months. That is long enough for effects that would have healed by
themselves to spread into other things built from them. **The small canary turns
recoverable damage into permanent damage.** It is like a small spill you could have wiped
up, left long enough to soak into the carpet.

## 5. Formal Explanation

**Canary detection.** From {{ch:sd-fault-tolerance}}: to tell an error rate $e_1$ apart
from a baseline (the old error rate) $e_0$ at confidence level $z$, you need

$$ n \;=\; \frac{z^2 \cdot 2\bar{e}(1-\bar{e})}{(e_1 - e_0)^2} $$

reviewed samples. In plain words: the smaller the change you want to catch, the more
samples you need — and the need grows with the square of how small it is.

Now let $T$ be traffic in requests per hour, $s$ the canary share, and $\rho$ the review
sampling rate. Reviewed samples arrive at $T s \rho$ per hour, so

$$ t_{\text{detect}}(s) \;=\; \frac{n}{T s \rho} \;=\; \frac{t_{\text{detect}}(1)}{s} $$ (eq:canary-share-divides-the-sample-rate)

**Detection time is inversely proportional to canary share.**

Total exposure during detection is the number of requests going to the canary per hour,
multiplied by how long detection takes:

$$ X(s) \;=\; T s \cdot t_{\text{detect}}(s) \;=\; T s \cdot \frac{n}{Ts\rho} \;=\; \frac{n}{\rho} $$ (eq:exposure-is-invariant-to-canary-size)

**The share cancels.** Exposure depends only on how many samples you need and on the
review rate. It does not depend on canary size at all. So the damage during detection,
$X \cdot (e_1 - e_0) \cdot \lambda$ where $\lambda$ is the cost of one extra error, is
also the same at every size.

What *does* depend on $s$? Two things. First, the delay imposed on traffic outside the
canary. That costs $V(1-s)\,t_{\text{detect}}(s)$, where $V$ is the value per hour of the
improvement. It falls roughly as $1/s$. Second, the distinct-customer exposure $B s$,
where $B$ is the *blast cost* of exposing everyone. That rises in a straight line with
the share. Let $P$ be the probability that a deploy is bad. Then the expected cost is

$$ C(s) \;=\; (1-P)\,V(1-s)\frac{n}{Ts\rho} \;+\; P\left(\frac{n(e_1-e_0)\lambda}{\rho} + Bs\right) $$

The first part is the delay cost when the deploy is good. The second part is the damage
plus the blast cost when it is bad. This total is *convex* — shaped like a bowl — so it
has a lowest point in the middle. If you differentiate it, the damage term drops out,
because it is a constant. So $s^\star$, the best share, is where the falling delay term
balances the rising blast term.

Because $n \propto (e_1-e_0)^{-2}$, **a smaller effect makes the delay term larger** at
every $s$. That pushes $s^\star$, the best share, up. Subtle regressions want bigger canaries. In
plain words: if the problem is hard to see, you need more eyes on it, or you will wait
forever.

**Rollback.** Split a deploy's damage into separate effects. Call each one $f$, with a
share $\phi_f$ of the total damage. Reverting the deploy only restores the effects that
lie in the future:

$$ \text{recovered}_{\text{revert}} \;=\; \sum_{f \text{ future}} \phi_f $$ (eq:rollback-restores-code-not-state)

Some effects persist but fade over time. Give each one a *decay constant* $\delta_f$ —
roughly how many hours it takes to wear off. Within an observation window $W$, such an
effect partly heals itself. How much it heals depends on how long the change was live:

$$ \text{healed}_f(\ell) \;=\; \phi_f \min\!\left(1, \frac{W}{\delta_f + \ell}\right) $$

Here ℓ is the live duration. Now write \(\alpha_d\) for the share of damage that the
*design* of the deploy makes reversible before it even happens. Then the recoverable
share of a deploy's damage is

$$ \text{recoverable} = \alpha_d + (1 - \alpha_d)\left[\sum_{f \text{ future}}\phi_f + \sum_f \text{healed}_f(\ell)\right] $$ (eq:reversibility-is-a-design-property)

**The design term dominates**, because it multiplies everything else. A *shadow
deployment* (where the new version runs but no user sees its output) sets
\(\alpha_d = 1\), so the bracket stops mattering at all. A direct deploy sets it to zero
and leaves only the bracket — which {{sec:9-practical-example}} measures at 10% before
healing.

**Healing falls as live duration rises.** Damage that builds up over a long time has had
longer to spread. And since $\ell = t_{\text{detect}}(s)$, healing also falls as the
canary share falls.

## 6. Mathematical Foundation

Putting the two results together gives the chapter's sharpest claim. It is worth deriving
it step by step, rather than just stating it.

The live duration before rollback is $\ell(s) = t_{\text{detect}}(1)/s$. In words: the
detection time at full traffic, divided by the canary share. Put that into the healing
formula:

$$ \text{healed}_f(s) \;=\; \phi_f\min\!\left(1,\; \frac{W}{\delta_f + t_{\text{detect}}(1)/s}\right) $$

This is **increasing in $s$**: a bigger canary means more healing. So the permanent share

$$ \Phi_{\text{perm}}(s) \;=\; \sum_{f}\phi_f - \text{recovered}_{\text{revert}} - \sum_f \text{healed}_f(s) $$

is **decreasing in $s$**. A larger canary leaves less permanent damage, for the same total
damage.

That is a second, separate argument against a small canary, and it is stronger than the
first. The first said a small canary does not help. This one says it actively hurts: the
same total damage, but more of it permanent. {{sec:9-practical-example}} measures **87%**
permanent at 1%, against **46%** at 50%.

The result rests on one assumption worth naming: that detection is what ends the
exposure. Suppose instead a deploy is rolled back or promoted on a schedule — a fixed
canary window — rather than on a signal. Then $\ell$ is fixed, and this combination
effect does not hold. **A timed canary and a signal-driven canary behave completely
differently.** The timed one is quite a lot safer against this particular failure. But it
is blind: it never tells you whether anything was wrong.

There is also a boundary case. If $t_{\text{detect}}(1)/s$ is longer than any reasonable
deployment window, the canary never reaches a verdict. The change is simply live and
unchecked. That is the real situation for a subtle regression with a small canary. It
means the deployment process has quietly become "deploy and hope", while still looking
careful.

## 7. Internal Mechanics

**Why the review rate matters more than the canary share.** Exposure is $n/\rho$. So it
falls when you raise the review sampling rate, and it does not change with canary size.
**Doubling the review rate halves the exposure. Doubling the canary does nothing to it.**
That flips where you should spend effort. A team worried about deploy risk should review
more answers, not shrink the canary. And the two are usually owned by different people.

**Why availability canaries work.** An availability regression needs only a few dozen
samples, and every request counts as a sample (you can see every error). So
$n/\rho \approx 40$. The invariance result holds there too — exposure is 40 requests
whatever the share. But 40 requests is tiny, so nobody notices that the share did not
matter. **The convention is correct, but the reason given for it is wrong.** That is why
it carries over so badly to semantic failures.

**What "already served" means.** {{sec:9-practical-example}} puts 31% of damage in answers
a person has already read. Nothing can fix this, because there is no undo for reading. It
sets the floor on how effective rollback can be. It is also why
{{eq:reversibility-is-a-design-property}} matters more than rollback tooling.

**Why cached answers are the best target for a fix.** They are 19% of the damage. You can
find them — you know which cache entries the bad version wrote. And *invalidating* them
(marking them as no longer usable) is a single operation. {{sec:9-practical-example}}
ranks it best by recovery per unit of effort. It is the one fix most teams could build in
an afternoon.

**Why tool writes are the worst.** To make up for a record the system wrote, you need to
know what it *should* have written. That means re-running the decision under the old
version. And {{ch:ops-versioning}} showed that re-running needs a level of
reproducibility this system probably does not have. Tool writes are 14% of the damage, at
the highest effort. And that effort estimate assumes the *compensation* — the correcting
write — is even possible.

**Why the blast cost is real and hard to estimate.** The distinct-customer term in the
optimisation is the one most likely to be waved away, because it does not appear on any
dashboard. It shows up as support tickets. It shows up as *churn* (customers leaving)
that gets blamed on something else months later. It shows up as a phone call to an
account manager. A team that cannot estimate it will quietly set it to zero. Setting it
to zero pushes the best share up to the largest canary the deployment system allows.
That is a different mistake from the usual one, and just as unexamined. **The honest move
is to estimate it roughly and openly**, rather than precisely and silently.

**The correlated failures in {{cite:cemri2025mast}} make the shares worse.** A bad deploy
that causes one kind of error usually causes several. So the effects are not independent,
and the fixes must be run together. That raises the real effort of any partial fix
programme, in the same way the product in {{ch:ops-versioning}} did.

**What shadow deployment really buys.** You run the new version on real traffic and throw
away its output. That gives you the semantic signal at the full traffic rate. So
$t_{\text{detect}}$ is the full-traffic figure, not the one divided by the canary share.
And exposure is zero. It is the only design in the table that escapes the trade-off rather
than finding the best point inside it. Its cost is running the model twice.

## 8. Implementation

The first listing computes detection time and exposure for each canary share.

```python {tier=A name=ec1}
"""A canary sized for availability is far too small for a semantic signal.

A canary trades exposure against detection: send a small share of traffic to the new
version, watch for trouble, and roll back before it reaches everyone. The share is
usually chosen from habit -- one percent, five percent -- and that habit was formed on
availability signals, which move in seconds.

Semantic signals do not. ch:sd-fault-tolerance showed detection time scales with the
inverse square of the effect size, and a canary sees only its share of traffic. So the
detection time at a given canary share is the full-traffic detection time divided by that
share (eq:canary-share-divides-the-sample-rate).

This listing finds the canary size that minimises total damage, and finds it is much
larger than the habitual one.
"""
import math

TRAFFIC_PER_HOUR = 4200.0
BASE_ERR = 0.04
Z = 2.58
ERROR_COST = 24.0
SAMPLE_RATE = 0.005          # ch:sd-fault-tolerance's optimal review sampling
SHARES = [0.01, 0.02, 0.05, 0.10, 0.20, 0.35, 0.50]


def samples_needed(e0, e1):
    ebar = (e0 + e1) / 2.0
    return (Z * Z * 2.0 * ebar * (1.0 - ebar)) / ((e1 - e0) ** 2)


def detect_hours(e1, share):
    """Hours to detect, seeing only `share` of traffic at SAMPLE_RATE review."""
    n = samples_needed(BASE_ERR, e1)
    reviewed_per_hour = TRAFFIC_PER_HOUR * share * SAMPLE_RATE
    return n / reviewed_per_hour if reviewed_per_hour > 0 else float("inf")


def damage(e1, share):
    """Bad answers served during detection, plus the rollback tail."""
    h = detect_hours(e1, share)
    exposed = TRAFFIC_PER_HOUR * share * h
    return exposed * (e1 - BASE_ERR) * ERROR_COST


print("A service at %.0f requests/hour, %.0f%% baseline semantic error rate,"
      % (TRAFFIC_PER_HOUR, BASE_ERR * 100))
print("reviewing %.1f%% of answers. A bad deploy raises the error rate."
      % (SAMPLE_RATE * 100))
print()
print("Detection time by canary share, for a deploy that doubles the error rate.")
print()
E1 = 0.08
print(f"{'canary share':>14}{'reqs/hr in canary':>20}{'reviewed/hr':>14}"
      f"{'detect hrs':>13}{'exposed':>11}")
print("-" * 74)
tab = {}
for sh in SHARES:
    h = detect_hours(E1, sh)
    exposed = TRAFFIC_PER_HOUR * sh * h
    tab[sh] = (h, exposed, damage(E1, sh))
    print(f"{sh:>14.0%}{TRAFFIC_PER_HOUR * sh:>20.0f}"
          f"{TRAFFIC_PER_HOUR * sh * SAMPLE_RATE:>14.1f}{h:>13.1f}"
          f"{exposed:>11.0f}")

print()
print("Note the last column: exposure is share times time, and the two cancel.")

print()
print()
print("Which is the point. Damage during detection is INDEPENDENT of canary size,")
print("because a smaller canary detects proportionally more slowly.")
print()
print(f"{'canary share':>14}{'detect hrs':>13}{'bad answers':>14}"
      f"{'damage':>11}{'vs 1%':>9}")
print("-" * 62)
for sh in SHARES:
    h, exposed, d = tab[sh]
    print(f"{sh:>14.0%}{h:>13.1f}{exposed * (E1 - BASE_ERR):>14.0f}"
          f"{d:>11.0f}{d / tab[0.01][2]:>8.2f}x")

print()
print()
print("What DOES change with canary size: how long the rest of the fleet waits,")
print("and what happens if the deploy is fine.")
print()
ROLLOUT_VALUE_PER_HOUR = 180.0     # value of the improvement, if it is good
P_BAD = 0.14                        # share of deploys that are bad
# Having exposed a share of customers at all costs something independent of
# duration: notification, support load, and the trust that does not come back.
BLAST_COST = 400000.0
print(f"{'canary share':>14}{'detect hrs':>13}{'delay cost':>13}"
      f"{'damage':>11}{'blast':>11}{'expected':>11}")
print("-" * 72)
tot = {}
for sh in SHARES:
    h, exposed, d = tab[sh]
    delay_cost = ROLLOUT_VALUE_PER_HOUR * h * (1.0 - sh)
    blast = BLAST_COST * sh
    exp = (1 - P_BAD) * delay_cost + P_BAD * (d + blast)
    tot[sh] = (h, delay_cost, d, exp, blast)
    print(f"{sh:>14.0%}{h:>13.1f}{delay_cost:>13.0f}"
          f"{d:>11.0f}{blast:>11.0f}{exp:>11.0f}")

best = min(tot, key=lambda k: tot[k][3])
print()
print(f"cheapest canary share: {best:.0%} at expected cost {tot[best][3]:.0f}")

print()
print()
print("How the optimum moves with effect size. A subtle regression needs a")
print("bigger canary to be seen at all.")
print()
print(f"{'new error rate':>16}{'effect':>9}" +
      "".join(f"{('%.0f%%' % (s * 100)):>10}" for s in SHARES) + f"{'best':>8}")
print("-" * 92)
bysize = {}
for e1 in (0.05, 0.06, 0.08, 0.12, 0.20):
    row = {}
    cells = ""
    for sh in SHARES:
        h = detect_hours(e1, sh)
        d = damage(e1, sh)
        delay = ROLLOUT_VALUE_PER_HOUR * h * (1.0 - sh)
        row[sh] = (1 - P_BAD) * delay + P_BAD * (d + BLAST_COST * sh)
        cells += f"{row[sh]:>10.0f}"
    b = min(row, key=lambda k: row[k])
    bysize[e1] = b
    print(f"{e1:>16.0%}{e1 - BASE_ERR:>9.0%}{cells}{b:>7.0%}")

print()
print()
print("And the comparison with an availability signal, which is what the habit")
print("of a 1% canary was formed on.")
print()
AVAIL_SAMPLES = 40.0        # a 500 error is unambiguous; a few dozen suffice
print(f"{'signal':>22}{'samples needed':>17}{'reviewed share':>17}"
      f"{'detect at 1% canary':>22}")
print("-" * 80)
for label, n, rate in (("availability (500s)", AVAIL_SAMPLES, 1.0),
                       ("semantic, 2x error", samples_needed(BASE_ERR, 0.08),
                        SAMPLE_RATE),
                       ("semantic, 1.5x error", samples_needed(BASE_ERR, 0.06),
                        SAMPLE_RATE)):
    per_hour = TRAFFIC_PER_HOUR * 0.01 * rate
    print(f"{label:>22}{n:>17.0f}{rate:>17.1%}{n / per_hour:>21.1f}h")

print(f"""
The first table contains the result that reframes canary sizing, and it is easy to miss
because it looks like a coincidence.

At a {0.01:.0%} canary, detecting a doubled error rate takes {tab[0.01][0]:.1f} hours and
exposes {tab[0.01][1]:.0f} requests. At {0.50:.0%}, it takes {tab[0.5][0]:.1f} hours and
exposes {tab[0.5][1]:.0f} requests.

**The exposure is identical**, and it is identical at every share in between
(eq:canary-share-divides-the-sample-rate). A smaller canary exposes fewer requests per
hour and takes proportionally longer, and the two cancel exactly.

That is worth stating plainly because it demolishes the usual argument. A small canary is
chosen to limit blast radius. **It does not limit blast radius** -- it limits the rate at
which the blast radius accumulates, and stretches the accumulation over a proportionally
longer window. The integral is the same.

So if damage during detection does not depend on canary size, what does? Two things, and
they point in opposite directions.

The first is the delay to everyone else. While the canary runs, the other
{1 - 0.01:.0%} of traffic is on the old version, not getting whatever improvement the
deploy contained. At a {0.01:.0%} canary that delay is {tab[0.01][0]:.1f} hours; at
{0.50:.0%} it is {tab[0.5][0]:.1f}.

The second is that a larger canary exposes more distinct customers, and that carries a
cost independent of how long it lasts -- notification, support load, and trust that does
not come back. That term rises with share while the delay term falls, which is what
produces an interior optimum rather than a corner.

The expected-cost table gives the answer: **{best:.0%}**, at
{tot[best][3]:.0f} against {tot[0.01][3]:.0f} for a {0.01:.0%} canary --
{tot[0.01][3] / tot[best][3]:.1f} times cheaper.

The effect-size table shows the optimum is not a constant. For a subtle regression --
{0.05:.0%} against a {BASE_ERR:.0%} baseline -- the best share is
{bysize[0.05]:.0%}; for an obvious one it is {bysize[0.2]:.0%}.

**Subtle regressions need larger canaries**, which is the opposite of the instinct that
says a risky change deserves a small one. The instinct is right about *availability*
risk and wrong about semantic risk, and the difference is in the last table.

An availability regression needs about {AVAIL_SAMPLES:.0f} samples to establish -- a few
dozen 500s and nobody is in any doubt -- and every request is a sample. So at a
{0.01:.0%} canary it is detected in
{AVAIL_SAMPLES / (TRAFFIC_PER_HOUR * 0.01):.1f} hours.

A semantic regression of the same practical severity needs
{samples_needed(BASE_ERR, 0.08):.0f} *reviewed* answers, and only
{SAMPLE_RATE:.1%} of answers are reviewed. At a {0.01:.0%} canary that is
{samples_needed(BASE_ERR, 0.08) / (TRAFFIC_PER_HOUR * 0.01 * SAMPLE_RATE):.0f} hours.

**Two orders of magnitude between them**, and the one-percent canary is a convention
inherited from the fast case. Applied to the slow case it produces a canary that runs for
days, delays every good deploy for days, and does not reduce the damage from the bad ones
at all.""")
```

## 9. Practical Example

Here is the time to detect a doubled error rate, for each canary share:

```
  canary share   reqs/hr in canary   reviewed/hr   detect hrs    exposed
--------------------------------------------------------------------------
            1%                  42           0.2       2234.6      93855
            2%                  84           0.4       1117.3      93855
            5%                 210           1.1        446.9      93855
           10%                 420           2.1        223.5      93855
           20%                 840           4.2        111.7      93855
           35%                1470           7.4         63.8      93855
           50%                2100          10.5         44.7      93855
```

**The exposure column is constant** ({{eq:exposure-is-invariant-to-canary-size}}). A 1%
canary and a 50% canary expose exactly 93,855 requests. The first does it slowly, the
second quickly.

So a small canary does not limit the blast radius. It limits the *rate* and stretches the
window to make up for it.

Here is what does vary:

```
  canary share   detect hrs   delay cost     damage      blast   expected
------------------------------------------------------------------------
            1%       2234.6       398214      90101       4000     355639
            2%       1117.3       197096      90101       8000     183237
            5%        446.9        76425      90101      20000      81140
           10%        223.5        36201      90101      40000      49347
           20%        111.7        16089      90101      80000      37651
           35%         63.8         7470      90101     140000      38638
           50%         44.7         4022      90101     200000      44073
```

The best share is **20%**, with an expected cost of 37,651, against 355,639 for a 1%
canary. That is **9.4× cheaper** — like paying for one meal instead of more than nine.

```mermaid {#fig:canary caption="Detection time is inversely proportional to canary share, so exposure — the product of the two — is invariant. What varies is the delay imposed on everyone else and the number of distinct customers exposed."}
flowchart LR
  A["canary share s"] --> B["detect time ∝ 1/s"]
  A --> C["requests/hr ∝ s"]
  B --> D["exposure = s × 1/s<br/>INVARIANT"]
  C --> D
  B --> E["delay cost ∝ 1/s<br/>falls with s"]
  A --> F["blast cost ∝ s<br/>rises with s"]
  E --> G["optimum 20%"]
  F --> G
```

And the best share moves with the size of the effect:

```
  new error rate   effect        1%        2%        5%       10%       20%       35%       50%    best
--------------------------------------------------------------------------------------------
              5%       1%   4214157   2106055    842538    423605    218339    136368    108620    50%
              6%       2%   1175499    593387    245463    131728     79061     62489     60901    50%
              8%       4%    355639    183237     81140     49347     37651     38638     44073    20%
             12%       8%    120516     64649     32473     23987     23945     29926     37359    20%
             20%      16%     46540     26860     16396     15148     18724     26256     34309    10%
```

**A subtle regression wants a 50% canary; an obvious one wants 10%.** That is the
opposite of the instinct that a risky change deserves a small canary. The instinct is
right for availability risk and wrong for semantic risk.

Here is the gap between the two kinds of signal:

```
                signal   samples needed   reviewed share   detect at 1% canary
--------------------------------------------------------------------------------
   availability (500s)               40           100.0%                  1.0h
    semantic, 2x error              153             0.5%               2230.0h
  semantic, 1.5x error              590             0.5%               8619.0h
```

**Three orders of magnitude** — about a thousand times. The one-percent convention was
formed on the first row.

The second listing turns to rollback.

```python {tier=A name=ec2}
"""Rolling back the change does not roll back its effects.

A rollback restores the previous version of whatever you deployed. It does not restore
the state that version produced while it was live -- caches populated with its answers,
records it wrote, conversations it shaped, an index it rebuilt.

So reverting is only a full remedy when the change had no persistent effects, and
ch:sd-storage established that an AI system is full of persistent derived state
(eq:rollback-restores-code-not-state).

This listing measures what share of a change's damage a rollback actually recovers, and
finds the answer is set by how long the change was live -- which ch:ops-deployment's
canary arithmetic says is a long time.
"""
# (effect, share of the damage it accounts for, does rollback undo it?, decay hrs)
EFFECTS = [
    ("answers already served",     0.31, False,   0.0),
    ("answers cached semantically", 0.19, False,  36.0),
    ("records written by tools",   0.14, False,   0.0),
    ("conversation state shaped",  0.11, False,  72.0),
    ("evaluation baselines moved", 0.06, False, 168.0),
    ("index rebuilt with new embeddings", 0.09, False, 8.0),
    ("in-flight requests",         0.04, True,    0.0),
    ("future requests",            0.06, True,    0.0),
]
LIVE_HOURS = [1.0, 6.0, 24.0, 112.0, 336.0]

recoverable = sum(e[1] for e in EFFECTS if e[2])
print("What a bad deploy leaves behind, and whether reverting the deploy undoes it.")
print()
print(f"{'effect':>36}{'share of damage':>18}{'rollback undoes':>18}"
      f"{'self-heals in':>16}")
print("-" * 90)
for name, share, undone, decay in EFFECTS:
    heal = "never" if decay == 0.0 else f"{decay:.0f}h"
    print(f"{name:>36}{share:>18.0%}{('yes' if undone else 'no'):>18}"
          f"{heal:>16}")
print()
print(f"rollback directly undoes {recoverable:.0%} of the damage")

print()
print()
print("What the rest costs, by how long the change was live before rollback.")
print("Some effects decay on their own; most do not.")
print()
print(f"{'live hours':>12}{'undone by rollback':>21}{'self-healed in 7d':>20}"
      f"{'permanent':>12}{'recovered':>12}")
print("-" * 78)
tab = {}
WINDOW = 168.0
for lh in LIVE_HOURS:
    undone = recoverable
    healed = 0.0
    perm = 0.0
    for name, share, u, decay in EFFECTS:
        if u:
            continue
        # A persistent effect accumulated over `lh` hours; the part with a decay
        # constant fades within the observation window.
        if decay > 0:
            healed += share * min(1.0, WINDOW / (decay + lh))
            perm += share * (1.0 - min(1.0, WINDOW / (decay + lh)))
        else:
            perm += share
    tab[lh] = (undone, healed, perm, undone + healed)
    print(f"{lh:>12.0f}{undone:>21.0%}{healed:>20.0%}{perm:>12.0%}"
          f"{undone + healed:>12.0%}")

print()
print()
print("Composing with the canary arithmetic: how long a change is live before")
print("rollback is the detection time, which the canary share determines.")
print()
SHARES = [0.01, 0.05, 0.20, 0.50]
DETECT_AT_FULL = 22.3        # hours to detect at 100% traffic, from ch:sd-fault-tolerance
print(f"{'canary share':>14}{'detect hrs':>13}{'recovered':>12}"
      f"{'permanent':>12}{'permanent share of total':>27}")
print("-" * 80)
comp = {}
for sh in SHARES:
    lh = DETECT_AT_FULL / sh
    undone = recoverable
    healed = 0.0
    perm = 0.0
    for name, share, u, decay in EFFECTS:
        if u:
            continue
        if decay > 0:
            healed += share * min(1.0, WINDOW / (decay + lh))
            perm += share * (1.0 - min(1.0, WINDOW / (decay + lh)))
        else:
            perm += share
    comp[sh] = (lh, undone + healed, perm)
    print(f"{sh:>14.0%}{lh:>13.1f}{undone + healed:>12.0%}{perm:>12.0%}"
          f"{perm:>26.0%}")

print()
print()
print("What each mitigation recovers, and what it costs to have in place.")
print()
MITIGATIONS = [
    ("revert the deploy",              recoverable,  0.0),
    ("+ invalidate the semantic cache", 0.19,        1.0),
    ("+ rebuild the index",             0.09,        4.0),
    ("+ replay affected conversations", 0.11,        9.0),
    ("+ compensating writes for tools", 0.14,       14.0),
    ("+ re-baseline evaluation",        0.06,        3.0),
]
print(f"{'mitigation':>34}{'recovers':>11}{'cumulative':>13}{'effort':>9}"
      f"{'per effort':>13}")
print("-" * 82)
cum = 0.0
eff = 0.0
mit = {}
for label, rec, e in MITIGATIONS:
    cum += rec
    eff += e
    mit[label] = (rec, cum, eff)
    per = f"{rec / e:.3f}" if e > 0 else "free"
    print(f"{label:>34}{rec:>11.0%}{cum:>13.0%}{eff:>9.1f}{per:>13}")

print()
print(f"unrecoverable even with everything: {1.0 - cum:.0%}")

print()
print()
print("And the design that avoids the problem: make the change reversible by")
print("construction rather than recoverable after the fact.")
print()
DESIGNS = [
    ("deploy directly",              0.10, "rollback + mitigations"),
    ("feature flag, instant off",    0.10, "same, but faster"),
    ("shadow first, no user impact", 1.00, "nothing to undo"),
    ("dual-write, cutover on verify", 0.95, "discard the new path"),
    ("append-only, no destructive writes", 0.62, "stop reading the new data"),
]
print(f"{'design':>38}{'damage avoided':>17}{'remedy':>26}")
print("-" * 82)
for label, avoided, remedy in DESIGNS:
    print(f"{label:>38}{avoided:>17.0%}{remedy:>26}")

print(f"""
The effects table is the correction to a word everyone uses loosely. "Rollback" sounds
total and it is partial: reverting the deploy directly undoes **{recoverable:.0%}** of
the damage -- in-flight and future requests -- and nothing else
(eq:rollback-restores-code-not-state).

The remaining {1 - recoverable:.0%} has already happened. Answers were served, caches
were populated, tools wrote records, conversations went in directions they would not
otherwise have gone. **None of that is in the artefact you reverted.**

The live-hours table shows how the recoverable share moves with exposure duration. At
{1.0:.0f} hour live, {tab[1.0][3]:.0%} is recovered within a week -- rollback plus
self-healing caches. At {336.0:.0f} hours, {tab[336.0][3]:.0%}.

The mechanism is that self-healing is a *rate* and accumulated damage is a *stock*. A
cache poisoned for an hour flushes; a cache poisoned for two weeks has propagated into
things that were derived from it, and ch:sd-storage's derivation chain is why.

The composition table is where this chapter's two halves meet, and the result is
uncomfortable. Detection time is inversely proportional to canary share, so a
{0.01:.0%} canary keeps a bad change live for {comp[0.01][0]:.0f} hours before anyone
knows -- during which every persistent effect accumulates.

At {0.01:.0%} the permanent share of damage is {comp[0.01][2]:.0%}; at {0.50:.0%} it is
{comp[0.5][2]:.0%}.

**A small canary does not merely fail to reduce total damage -- it converts recoverable
damage into permanent damage**, by keeping the change live long enough for the
self-healing effects to stop self-healing. That is a second, independent argument
against the habitual one-percent canary, and it points the same way as the first.

The mitigation table prices the alternative to prevention. Invalidating the semantic
cache recovers {0.19:.0%} for {1.0:.0f} unit of effort -- the best ratio available.
Compensating writes for tool actions recover {0.14:.0%} for {14.0:.0f}, the worst.
Everything together recovers {cum:.0%}, leaving **{1 - cum:.0%} unrecoverable by any
means**.

That residue is the answers already served, and there is no mitigation for it because
there is no undo for something a person has read. It is the floor on what rollback
can achieve and it is the argument for the last table.

The design table is the honest conclusion. A deploy that is reversible **by
construction** avoids the problem rather than remediating it. Shadow deployment has
nothing to undo because no user saw the output. Dual-write with verified cutover
discards a path nobody depended on. Append-only writes mean a bad change added rows
rather than replacing them.

**Reversibility is a property of the deployment design, not of the deployment tooling**,
and it is decided before the change is written rather than after it fails. A team with
excellent rollback machinery and destructive writes has bought the ability to restore
{recoverable:.0%} of a problem quickly; a team with shadow deployment has bought the
ability to not have it.""")
```

```
                              effect   share of damage   rollback undoes   self-heals in
------------------------------------------------------------------------------------------
              answers already served               31%                no           never
         answers cached semantically               19%                no             36h
            records written by tools               14%                no           never
           conversation state shaped               11%                no             72h
          evaluation baselines moved                6%                no            168h
   index rebuilt with new embeddings                9%                no              8h
                  in-flight requests                4%               yes           never
                     future requests                6%               yes           never
```

**Reverting the deploy undoes 10%** ({{eq:rollback-restores-code-not-state}}). The other
90% has already happened.

And the two halves combined:

```
  canary share   detect hrs   recovered   permanent   permanent share of total
--------------------------------------------------------------------------------
            1%       2230.0         13%         87%                       87%
            5%        446.0         25%         75%                       75%
           20%        111.5         52%         48%                       48%
           50%         44.6         54%         46%                       46%
```

**A small canary turns recoverable damage into permanent damage.** It is 87% permanent
at 1%, against 46% at 50%, for the same total. The effects that would have healed by
themselves spread instead.

Here are the fixes, ranked:

```
                        mitigation   recovers   cumulative   effort   per effort
----------------------------------------------------------------------------------
                 revert the deploy        10%          10%      0.0         free
   + invalidate the semantic cache        19%          29%      1.0        0.190
               + rebuild the index         9%          38%      5.0        0.022
   + replay affected conversations        11%          49%     14.0        0.012
   + compensating writes for tools        14%          63%     28.0        0.010
          + re-baseline evaluation         6%          69%     31.0        0.020
```

**31% cannot be recovered by any means.** These are the answers people have already read.

That argues for the last table:

```
                                design   damage avoided                    remedy
----------------------------------------------------------------------------------
                       deploy directly              10%    rollback + mitigations
             feature flag, instant off              10%          same, but faster
          shadow first, no user impact             100%           nothing to undo
         dual-write, cutover on verify              95%      discard the new path
    append-only, no destructive writes              62% stop reading the new data
```

**Reversibility is a property of the deployment design, not of the deployment tooling**
({{eq:reversibility-is-a-design-property}}). It is decided before the change is even
written.

## 10. Production Considerations

Size the canary from the arithmetic, not from habit. Compute $t_{\text{detect}}(1)/s$
for your traffic, your review rate, and the smallest effect you want to catch. The answer
will be much larger than 1%.

Raise the review sampling rate instead of shrinking the canary. Exposure is $n/\rho$, so
$\rho$ is the lever that reduces it, and $s$ is not.

Use a larger canary for subtler changes. Instinct says the opposite, and instinct is wrong
for semantic risk.

Decide whether your canary is signal-driven or timed, and say which. A timed canary limits
how long the change is live, but it is blind. A signal-driven one actually detects, but it
may never reach a verdict. Most teams believe they have the second and actually run the
first.

Build cache invalidation into the rollback path. It recovers 19% of damage for the least
effort of any fix, and most teams do not have it.

Prefer shadow deployment for changes whose regression would be semantic. It gives you
full-traffic detection speed at zero exposure. On the numbers in
{{sec:9-practical-example}}, running the model twice is cheaper than the alternative.

Estimate the distinct-customer cost openly, even if roughly. Leaving it out sets it to
zero. That pushes the best share to the largest canary available — a different mistake
from the usual one, and just as unexamined.

Record which version served each request, and keep that record for good. Every fix in the
table needs you to know which outputs to repair. The coverage problem from
{{ch:ops-versioning}} applies here.

## 11. Common Mistakes

**Sizing a canary by habit.** The habit came from availability signals, where detection
takes an hour, not three months. It is off by three orders of magnitude when you carry it
over.

**Believing a small canary limits blast radius.** Exposure does not change with share.

**Shrinking the canary for a risky change.** Right for availability, backwards for
semantic problems.

**Saying "we can roll back" as a way of managing risk.** Rollback recovers 10% of the
damage. Yet the sentence is usually said as though it recovered all of it.

**Assuming effects that heal themselves will heal.** They do if the exposure was short. A
small canary makes the exposure long, and a long exposure is what turns a temporary
effect into a permanent one.

**Running a canary that cannot reach a verdict.** With a small share and a subtle effect,
detection takes longer than anyone will wait. So the process is really "deploy and hope",
dressed up as a canary.

## 12. Failure Modes

**Never-concluding canary.** Detection takes longer than the deployment window. The change
is promoted when a timer runs out, and the canary provided no information at all.

**Cache poisoning outliving the rollback.** The deploy is reverted, but the cache still
serves the bad version's answers. The incident seems to come back after it was declared
fixed.

**Irreversible tool writes.** The system took actions in the world — a message sent, a
record filed, a payment started — that correcting writes cannot undo. So the rollback is
only cosmetic for the part that mattered most.

**Baseline contamination.** The bad version's outputs got into the evaluation set or a
training *corpus* (the body of text a model learns from). So the regression lives on
through later deploys, and it looks like a problem with the model.

**Canary population bias.** The canary share is picked by a rule — new users, one region,
internal traffic — that makes it unrepresentative. So the semantic signal you measure is
not the one production will produce. The canary passes, then the regression appears at
full rollout. That looks like a canary that failed, when really it measured the wrong
population.

**Fixes applied in the wrong order.** Conversations are replayed before the cache is
invalidated. So the replay reads the poisoned answers again, and rebuilds the very damage
it was meant to undo.

## 13. Alternatives

**Shadow deployment.** Run both versions on all traffic, serve one, and compare.
Detection runs at the full-traffic rate, not the canary-divided one. Exposure is zero,
because no user sees the shadow output. It is the only option in the table that escapes
the trade-off rather than finding the best point within it. Its cost is running the model
twice. By the arithmetic in {{ch:inf-cpu-gpu}}, that second run is cheaper than it sounds
if it shares a batch with the first. It is the strongest option here, and the least used.

**Timed canary with a fixed window.** This limits how long the change is live, whether or
not the signal reached a verdict. It is safer against the permanence problem. But it does
not tell you whether anything was wrong.

**Offline replay against recorded traffic.** This is the suggestion from
{{ch:ops-lifecycle}}. You replay saved past requests through the new version, which turns
the statistical wait into computing work. It is limited by how faithfully the recorded
traffic matches live conditions.

**Progressive rollout by segment.** Expose a whole *segment* — a defined group of users —
rather than a random share. Then the damage stays inside a population you can identify,
notify and repair. You give up statistical representativeness in exchange for being able
to fix things. That is a good trade exactly when the unrecoverable share is large.

**Deploy without a canary and monitor at full traffic.** Detection is as fast as it can
be, and exposure is everyone. This is defensible when the change is small, the rollback
really is complete, and the improvement is urgent. But it should be a deliberate choice,
not what happens by default when the canary never reaches a verdict.

## 14. Evaluation

Report the detection time your canary setup actually implies, computed from your review
rate and traffic. Most teams have never computed it, and would be surprised.

Measure whether canaries reach a verdict. The share that were promoted on a timer, rather
than on a signal, is the share that gave you no information.

Track recoverable versus permanent damage for each incident. That number justifies
spending on reversibility, and nobody collects it.

Test the whole rollback path, including its fixes — not just the revert. A revert that
works plus a cache that keeps serving bad answers is a rollback that did not work. And you
will not see the difference until an incident. Rehearse the whole sequence, in the order
the dependencies require.

Check that the canary population is representative of production. A biased canary
measures a different error rate from the one it is supposed to protect against.

## 15. Advanced Concepts

The invariance result assumes the review rate is the same inside and outside the canary.
That is a choice, not a law. **Reviewing the canary at a much higher rate breaks the
invariance.** Exposure becomes $n/\rho_{\text{canary}}$, which falls as you review more
of the canary. That is the cleanest fix available. Its review cost grows with canary
size, not with total traffic. For example, a 1% canary reviewed at 20% costs the same
review budget as full traffic at 0.2%, and detects far faster. As far as the author
knows, this is not standard practice. It should be: it is the one change that makes a
small canary truly safe.

The damage breakdown treats effects as separate, but they interact. A cached bad answer
shapes a conversation. The conversation produces a tool write. The tool write ends up in
an evaluation baseline. The derivation chain in {{eq:derived-copies-multiply-contradiction}}
means a single bad output can show up in several rows of the table. So the shares add up
to more than the truly independent damage. And the fixes must be applied in dependency
order: invalidate the cache *before* replaying conversations, or the replay reads the
poison again.

There is one question the chapter does not settle: what is the canary *for*? This analysis
assumes it exists to detect regressions in answer quality. But it also exists to catch
*operational* failures — memory leaks, clashes between software dependencies,
configuration errors. Those show up fast, and for them the usual small canary is right.
**A single canary setup is being asked to serve two signals whose detection times are
three orders of magnitude apart.** The right answer is probably two phases: a short, small
canary for operational failures, followed by a large one for semantic ones. Neither this
chapter nor common practice does this.

## 16. Connection to Previous Chapters

{{eq:detection-time-sets-the-blast-radius}} from {{ch:sd-fault-tolerance}} is applied here
to a fraction of traffic. {{eq:canary-share-divides-the-sample-rate}} is the single
substitution that produces everything else.

{{eq:semantic-breaker-is-affordable}} priced the review stream at 0.5%. This chapter shows
that the same rate also sets deploy exposure. That is a second reason to raise it.

{{eq:derived-copies-multiply-contradiction}} from {{ch:sd-storage}} explains why rollback
recovers only 10%. The system's state lives in derived copies that a revert does not
touch.

{{eq:diagnosis-cost-grows-with-unpinned-artefacts}} from {{ch:ops-versioning}} gets worse
with a long canary. A change that is live for months sits inside a much larger set of
possible causes when something eventually goes wrong.

## 17. Exercises

1. Compute $t_{\text{detect}}(1)$ for your own traffic, your review rate, and a 50% rise
   in error rate. What canary share gives detection in one day?

2. Prove that exposure does not depend on canary share. Identify the assumption that makes
   this true.

3. Find the canary review rate at which a 1% canary detects as fast as a 20% canary at the
   base review rate. What does it cost?

4. List the persistent effects of a deploy in a system you know. What share does a revert
   actually recover?

5. Design the two-phase canary from {{sec:15-advanced-concepts}}. How long is each phase,
   and what ends each one?

## 18. Interview Questions

1. Why is a 1% canary the wrong size for a semantic regression?

2. Show that a smaller canary does not reduce the number of users exposed.

3. Our canary has been running for three weeks and has not reached a verdict. What is
   going on?

4. "We can always roll back." What does that actually recover?

5. Would you use a larger or a smaller canary for a change you think is risky? Why does
   the answer depend on the kind of risk?

6. We reverted the deploy and the incident came back two hours later. What did we
   probably miss, and what is the cheapest thing that would have prevented it?

## 19. Research Questions

1. How much does reviewing the canary at a higher rate cost in practice? Does it make
   small canaries truly safe?

2. What is the right two-phase canary design for signals whose detection times are three
   orders of magnitude apart?

3. How correlated are the different kinds of persistent effect? Does that change the
   order in which fixes should be applied?

4. How unrepresentative are typical canary populations? How much does that skew the
   measured semantic error rate?

## 20. Chapter Summary

A canary's detection time for a semantic signal is inversely proportional to its share.
That is because the canary sees only its fraction of traffic, and the review rate applies
to that fraction ({{eq:canary-share-divides-the-sample-rate}}). The result is **2234.6
hours at 1%**.

And the exposure does not change: **93,855 requests at every canary size**
({{eq:exposure-is-invariant-to-canary-size}}), because share and duration cancel. **A
small canary does not limit blast radius.** What varies is the delay imposed on everyone
else, and the number of distinct customers exposed. Balancing those gives a best share of
**20%**, which is **9.4×** cheaper than 1%. Subtle regressions want **50%**; obvious ones
want **10%**.

Rollback recovers **10%** of a bad deploy's damage
({{eq:rollback-restores-code-not-state}}). The rest is answers served, caches filled and
records written. Applying every fix reaches **69%**, which leaves **31%** that cannot be
recovered, because there is no undo for something a person has read.

And the two results combine badly. A 1% canary leaves **87%** of the damage permanent,
against **46%** at 50%. The effects that would have healed by themselves had time to
spread instead.

Both results come from taking a habit that works and asking what it was measured on. The
canary share was tuned on failures that show themselves in seconds. Rollback got its name
in a world where reverting the *artefact* (the thing you shipped) also reverted its
effects. Neither habit is wrong about the case it came from. But both carry over badly to
a system whose failures are quiet and whose state is derived from its outputs. That is
the same pattern as Part XXII's dashboards and Part XXIII's benchmarks, now showing up in
the deployment process.

Carry forward: **compute the canary share, do not inherit it**, and **reversibility is
designed in, not rolled back to**
({{eq:reversibility-is-a-design-property}}).

## 21. Further Reading

- {{cite:breck2017}} — a checklist for production readiness. Its tests assume you can
  already detect what this chapter measures.
- {{cite:paleyes2020deployment}} — the obstacles to deployment at every stage. Canary
  sizing is one of them.
- {{cite:sculley2015}} — the tangled dependencies that make rollback only partial.
- {{cite:cemri2025mast}} — correlated failures, which mean the damage categories are not
  independent.
