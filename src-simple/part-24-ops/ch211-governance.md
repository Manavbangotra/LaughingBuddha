---
id: ops-governance
number: 211
part: XXIV
tier: full
status: draft
requires: [count-limits-cannot-bound-cost, cost-limits-need-a-reservation,
           rework-cost-is-set-by-detection-lateness, tail-attribution-differs-from-mean]
provides: [budget-overrun-is-set-by-feedback-delay, attribution-precedes-control,
           agent-cost-is-heavy-tailed, per-request-cap-beats-aggregate-budget]
citations: [chen2023frugalgpt, sculley2015, breck2017, paleyes2020deployment]
---

## 1. Learning Objectives

This chapter is about *cost governance*: the rules and controls that stop an AI system from
spending more money than it should. By the end of this chapter you will be able to:

- Compute the *overrun* a cost control allows — the extra money spent before anyone stops it.
  You will compute it from the control's *feedback delay* (how long it takes for the signal to
  reach someone who can act), not from its spending limit.
- Explain why two investments, faster detection of overspending and *spend attribution*
  (knowing which feature, team or customer caused the spending), come one after the other
  rather than competing with each other.
- Show that the cost of a single agent request is *heavy-tailed*: most requests are cheap, but a
  few are very expensive. Show that, because of this, the average (the *mean*) is driven by
  that expensive tail.
- Explain why a total monthly budget moves even when nobody made a decision about cost.
- Put a price on a *per-request cost cap* (a maximum amount one request may spend), measured in
  dollars per successful request you give up.

## 2. Why This Matters

A cost control is a *feedback loop*. Something measures spending, someone sees the
measurement, and someone acts on it. The loop most teams have runs on billing data. Here is
what that means in numbers. At
$1,305 an hour of excess burn, a cloud billing export that lands 26 hours later — plus
three hours to react — permits **$37,845 of overrun, 21% of the monthly budget, inside one
incident** ({{eq:budget-overrun-is-set-by-feedback-delay}}). "Burn" is the rate at which you
spend money. A *billing export* is the file of charges your cloud provider sends you, and it
arrives about a day late. Now compare a self-metered token counter: a running total your own
code keeps of the *tokens* (the small chunks of text a model reads and writes, which you pay
for) each request uses. It closes the same loop in 1.1 hours for **$1,436**. And it is just
arithmetic on numbers the *request handler* (the code that serves each request) has already
worked out. In plain words: the slow report lets about twenty-six times as much money escape.

Then the second problem arrives. Knowing that spending is too high does not tell you what to
slow down. Without attribution, the only control you have is a *global throttle*: slowing or
blocking all traffic at once. That blocks **40,530 healthy requests a day** to remove the 3.5%
that are causing the problem. Fixing detection first takes an incident from $44,127 to $7,718.
But **81% of that remaining cost is now collateral damage rather than spend** — it is the value
of the good requests you blocked, not money you paid out ({{eq:attribution-precedes-control}}).
So the two fixes are not rivals. Once you fix detection, attribution becomes the *binding
constraint*: the one thing now holding you back.

The other half of the chapter explains why the budget itself is aimed at the wrong thing. The
cost of a single agent request is heavy-tailed: **the median request costs
$0.0238 and the mean $0.0650**. The mean sits at the **84th percentile**, meaning it is higher than 84 out of every
100 requests ({{eq:agent-cost-is-heavy-tailed}}). The most expensive 1% of requests account for
29% of all spending. So the mean is really a measure of the tail. Three ordinary events — a
slower dependency, a prompt edit, and a harder group of customers — together move monthly
spending by **51%**, and nobody made a cost decision.

A per-request cost cap set at 8× the mean (eight times the average cost) cuts off **1.95%** of
requests. It removes **24.6%** of spending. And it loses only **0.39%** of successful requests.
Why so few? Because the expensive tail is mostly made of runs that were not going to work anyway
({{eq:per-request-cap-beats-aggregate-budget}}).

## 3. Prerequisites

This chapter builds on four earlier results. Here is a short reminder of each.

{{eq:count-limits-cannot-bound-cost}} from {{ch:sd-apis-auth}} is the result this chapter
extends from the API boundary to the whole organisation. It says that limiting the *number* of
requests does not limit spending when the cost per request varies by two orders of magnitude
(a factor of about a hundred). {{sec:9-practical-example}} shows exactly how much it varies.

{{eq:cost-limits-need-a-reservation}} from the same chapter is the final control here. It is the
only mechanism that acts *before* the money is spent, not after. A *reservation* means setting
aside an estimated cost before the request runs.

{{eq:rework-cost-is-set-by-detection-lateness}} from {{ch:ops-lifecycle}} has the same shape in
a different currency. There, lateness set the cost of fixing defects. Here, lateness sets the
cost in dollars. The arithmetic is identical.

{{eq:tail-attribution-differs-from-mean}} from {{ch:sd-latency}} matters because the
expensive requests and the slow requests turn out to be the same requests. That means one
control can serve both the cost budget and the speed budget.

{{cite:chen2023frugalgpt}} is the background on cutting costs. This chapter is about putting a
*limit* on cost, not reducing it. That is a different problem, and one that gets less
attention.

## 4. Intuitive Explanation

Start with what a budget actually is, as a machine. It has three parts: a number, a
measurement of spending compared with that number, and an action taken when the measurement
goes past it. Usually only the first part is written down.

The measurement is where the trouble is. Most organisations read their AI spending from the
easiest place to read it: the provider's billing dashboard, or the cloud billing export that
lands in a database table overnight. Both are correct, and both are slow. A billing export is
about a day behind.

Now add a *runaway* — a sudden, unplanned jump in spending. It might be a *retry storm* (many
requests failing and retrying over and over), an agent that starts looping, or a prompt change
that made the context three times longer. Spending jumps to six times normal. That is $1,305 an
hour of excess. By the time the billing export shows it, someone reads it, and someone decides
to act, twenty-nine hours have passed and thirty-eight thousand dollars are gone.

Notice what did the damage. It was not the size of the budget. The budget was never even
checked. The overrun is the burn rate multiplied by the delay of the loop, and the limit does
not appear anywhere in that sum. **A limit read from a slow channel does not bound anything; it
describes what happened.** It is like a smoke alarm that rings the day after the fire.

The fix is almost embarrassingly cheap. Your request handler knows how many tokens it sent and
received, because it had to count them to build the prompt and read the response. It knows the
model's price. Multiply, and add to a running total. That gives you a spending total that is
five minutes behind instead of twenty-six hours behind. It takes about an afternoon to build.

So you fix detection. Then the next incident teaches you the second lesson.

You now know within five minutes that spending has jumped to six times normal. What do you do?
The only lever you have is to throttle — to slow or block traffic. But throttle *what*? You know
the total went up. You do not know which feature, team, customer, or piece of code is
responsible. The request handler recorded the cost, but not who caused it.

So you throttle everything. You stop forty-two thousand requests a day to remove the fifteen
hundred that are the problem. That is like closing a whole motorway because one car broke down.

That *collateral* — the good traffic you blocked by accident — is now the biggest part of the
cost. After fixing detection, four-fifths of an incident's cost is healthy traffic you blocked,
not money you spent. This gives the ordering result: **detection and attribution are
sequential, not alternatives.** Fixing detection alone just gives you a faster way to block all
your traffic. After the next incident, the team correctly concludes that its controls are too
blunt. That conclusion is not a new project. It is the second half of the same project.

Now the deeper problem: the budget was aimed at the wrong number.

An agent decides its own length. It keeps running until it thinks it is done. So the number of
steps follows a *stopping-time distribution*: the run length is set by when the agent decides to
stop. Most runs are short, and a few are very long. And cost grows faster than the number of
steps. Step twelve carries eleven earlier steps of context in its prompt, while step one carried
none. You pay for all that repeated context on every step.

The result is a cost distribution with a long right tail. The *median* request (the middle one,
if you sorted them all by cost) costs about two and a half cents. The mean costs six and a half.
The 99.9th percentile — the cost that only one request in a thousand goes above — is nearly three
dollars. That is forty-five times the mean.

The mean sits at the eighty-fourth percentile. Read that again slowly: **the average request is
more expensive than five-sixths of requests.** Every plan, forecast, and capacity model written
in terms of "average cost per request" is a plan about a request that mostly does not happen.
It is like planning a school's lunch budget around the average spending when one pupil spends a
fortune and everyone else spends a little.

And because the mean is set by the tail, it moves for reasons that have nothing to do with cost.
A dependency (another service the agent relies on) gets slower, so retries go up, and more runs
fall into the long, expensive group. Someone adds one example to the prompt. That makes the
context longer and makes "take another step" slightly more attractive to the model. A harder
group of customers signs up. Any one of these moves the monthly bill by fifteen to twenty
percent. All three together move it by half.

None of them was a cost decision. None of them went through any process that could have
predicted an effect on cost. The prompt edit, in particular, passed no check at all.
{{ch:ops-prompt-versioning}} showed that for entirely separate reasons.

That brings the chapter to its actual recommendation. Stop trying to control the total. Control
the unit instead. Put a cap on what a single request may cost.

The numbers here are better than they sound. A cap at eight times the mean stops about two
percent of requests. It removes a quarter of spending, because that two percent is a quarter of
the money. And it costs you four-tenths of a percent of successful requests. That is because the
runs that get cut off are mostly the stuck ones, which were going to fail anyway.

In effect, by *not* capping, you are paying about four dollars for each extra success. That is a
number a design review can argue about. It is far more useful than "the budget feels tight."

And the cap also pays off in a second currency. Steps cost time as well as money. So a cost cap
is also a cap on run length, which is also a cap on *latency* (how long the user waits). The
slow tail that {{ch:sd-latency}} spent a whole chapter attacking is this same tail. One control
serves two budgets, which are usually looked after by two teams with two dashboards.

## 5. Formal Explanation

**The delay result.** Let $b$ be the excess burn rate in dollars per hour during an incident.
Let $\ell$ be the reporting lag of the detection channel, and $r$ the time a person takes to
react. The overrun before any control can act is $b(\ell + r)$. In plain words: extra spending
per hour, times the hours before anyone acts. The budget limit $B$ does not appear. This is a
statement about control loops, not about finance. A loop whose feedback is slower than the
problem it is meant to catch cannot keep that problem in check.

**The attribution result.** Suppose a share $\rho$ of traffic is causing the excess. Suppose
the finest attribution you have splits traffic into groups. The smallest group that contains the
culprit has share $\alpha \geq \rho$ (it is at least as big as the culprit, and usually
bigger). Throttling that group blocks $V(\alpha - \rho)$ healthy requests, where $V$ is total
volume. The total cost of an incident is
$b(\ell + r) + V(\alpha - \rho) \tau v$, with $\tau$ the time the throttle stays on and $v$ the
value of one blocked request. The first part is money spent. The second part is collateral. The
two parts add together and you control them separately. But their *relative* size is not fixed.
If you cut the lag $\ell$, the second part stays the same, so it becomes the bigger one. That is why
attribution is not an alternative to detection. It is the next step after it.

**The distribution result.** Let $N$ be the number of steps a run takes. It is a stopping time:
the agent decides when to stop. Model this as a *mixture* of two kinds of run. With probability
$1 - \pi$ the run is "normal" and continues with probability $q_n$ at each step. With
probability $\pi$ it is "stuck" and continues with a higher probability, $q_s > q_n$. The cost
of each step grows with the step number, because context piles up: step $i$ costs
$c_0(1 + \gamma i)$. So a run of $n$ steps costs $c_0 \sum_{i<n} (1 + \gamma i)$. That is
*quadratic* in $n$ — it grows roughly like the square of the number of steps, so doubling the
length roughly quadruples the cost. A *geometric* tail (where each extra step is a little less
likely, but never impossible) combined with a quadratic cost gives a distribution whose mean is
dominated by its top percentiles.

**The cap result.** Cutting every request off at a cost of $K$ leaves an expected cost of
$\mathbb{E}[\min(C, K)]$. (Read this as: the average of either the real cost or the cap,
whichever is smaller.) The tail is mostly made of stuck runs, and stuck runs are much less
likely to succeed. So the spending you remove is large compared with the successes you lose.
The number to decide on is the *implied price per success forgone*: how much you are paying, by
not capping, for each extra success. You can compare that directly with what a request is worth.

## 6. Mathematical Foundation

Overrun depends on the loop, not on the limit:

$$O = b\,(\ell + r), \qquad \frac{\partial O}{\partial B} = 0$$ (eq:budget-overrun-is-set-by-feedback-delay)

Here O stands for overrun, and the second part says that changing the budget does not change
the overrun at all. With $b = 1{,}305$/hour: a 26-hour export plus 3 hours of reaction gives
$O = 37{,}845$. A 5-minute counter plus 1 hour gives $O = 1{,}436$.

The total cost of an incident, and the shift in its make-up that decides which fix comes first:

$$L(\ell, \alpha) = \underbrace{b(\ell + r)}_{\text{overrun}} + \underbrace{V(\alpha - \rho)\,\tau\,v}_{\text{collateral}}, \qquad \lim_{\ell \to 0} \frac{\text{collateral}}{L} \to 1$$ (eq:attribution-precedes-control)

In plain words: as the lag shrinks towards zero, almost all of the remaining loss is
collateral. At $\ell = 26$ the collateral is 14% of the loss. At $\ell = 0.1$ it is 81%. Same $\alpha$ — the
attribution is the same in both cases. What changes is which problem is holding you back.

The cost distribution of a run that decides for itself when to stop:

$$C(n) = c_0 \sum_{i=0}^{n-1} (1 + \gamma i), \qquad \Pr[N = n] = (1-\pi) q_n^{\,n-1}(1 - q_n) + \pi\, q_s^{\,n-1}(1 - q_s)$$ (eq:agent-cost-is-heavy-tailed)

The first part is the cost of a run of n steps. The second is the chance that a run lasts exactly
n steps, mixing normal and stuck runs. This gives
$\text{median} = \$0.0238$, $\mathbb{E}[C] = \$0.0650$, $F(\mathbb{E}[C]) = 0.84$, and
$C_{99.9} / \mathbb{E}[C] = 45$. So the middle request costs about 2.4 cents, the average costs
6.5 cents, 84% of requests cost less than the average, and the 99.9th percentile is 45 times the
average.

And the cap, measured in the currency that matters:

$$\text{price per success} = \frac{\mathbb{E}[C] - \mathbb{E}[\min(C, K)]}{\Pr[C > K]\;\mathbb{E}[S \mid C > K]}$$ (eq:per-request-cap-beats-aggregate-budget)

The top line is the spending the cap removes. The bottom line is the successes it loses. Dividing
one by the other gives the price you pay per extra success by not capping.
At $K = 8\,\mathbb{E}[C]$: 24.6% of spend removed, 0.39% of successes lost, **$4.10 per
success forgone**.

## 7. Internal Mechanics

Why is the billing channel the default? Because it is the only channel that is
*authoritative* — the official, final number. The provider's invoice is what you actually pay.
A self-metered counter is an estimate, and it can drift away from the invoice. Cached prompt
tokens are priced differently. Batch discounts apply. A model version changes its price. Teams
reach for the authoritative number because keeping two numbers in agreement is work.

The way out is to see that these are different tools for different jobs. The invoice is for
accounting, and it must be exact. The control loop is for stopping a runaway, and it must be
fast and roughly right. A counter that is 4% off but 26 hours early is a strictly better
control than one that is exact and late. The mistake is using one tool for both jobs. That is
{{cite:sculley2015}}'s *configuration debt* pattern — hidden cost that builds up from how a
system is set up — showing up in the finance department.

Attribution is missing for a related reason. Cost is incurred at the model call. That call
happens deep inside the request handler, several *frames* (layers of function calls) below the
code that knew the feature name and the customer tier. To pass that information down, you must
thread it through every function call, or put it in a *context-local* variable that travels with
the request. Both look like boring plumbing at the moment you write the code. Nobody leaves out
attribution on purpose. It gets left out the same way error details get left out: one function
at a time.

The heavy tail has a mechanical cause worth being precise about, because the cause decides which
fixes work. Two things combine. First, the run length is a stopping time, so its distribution
has a long, geometric-like tail rather than a fixed maximum. Second, the cost per step *rises*
with the step number, because each step's prompt carries the whole transcript so far. Either one
alone gives a manageable distribution. Together they give a quadratic cost on top of a geometric
tail. That is where the 45× ratio comes from.

That combination also explains why a step limit is a weak control. A limit at 60 steps does not
remove the tail. It moves it. Runs that would have gone further are stopped *at* 60. That
creates a *point mass* — a pile-up of many runs at one exact value — of maximum-cost runs right
at the limit. Each of them spent the whole step budget before being cut off. That is why the
99.9th and 99.99th percentiles in {{sec:9-practical-example}} are both 60 steps. The step limit
is a wall, and the tail piles up against it, like water behind a dam.

Finally, here is why a cap's trade-off is so good: the stuck runs and the expensive runs are the
same runs. A run is long because it is not getting closer to an answer. A run that is not
getting closer is unlikely to get there later. So cutting runs off is *selective* in the
direction you want. That is unusual for a blunt limit, and it is why this control is worth more
than it looks.

## 8. Implementation

The first listing measures the feedback loop and the attribution it makes possible.

```python {tier=A name=budget-overrun-is-set-by-feedback-delay}
"""A budget enforced on billing data is a budget enforced yesterday.

Every cost control is a feedback loop, and every feedback loop has a delay. For AI spend
the delay is unusually long, because the cheapest place to read cost -- the provider's
dashboard or the cloud billing export -- is also the slowest.

So the overrun on a runaway is not set by the limit. It is set by how long the loop takes
to close (eq:budget-overrun-is-set-by-feedback-delay), and a limit read from a daily
export cannot bound a spend that moves hourly.

The second half is the part teams discover later: detecting the excess does not tell you
what to throttle, and the collateral damage of the throttle is set by how finely the
spend is attributed (eq:attribution-precedes-control).
"""
MONTHLY_BUDGET = 180_000.0
NORMAL_BURN_DAY = 5_800.0
INCIDENT_MULTIPLE = 6.4        # a retry storm, a loop, a prompt that tripled context
REQUESTS_DAY = 42_000.0
RUNAWAY_SHARE = 0.035          # share of traffic actually responsible

excess_day = NORMAL_BURN_DAY * (INCIDENT_MULTIPLE - 1.0)
excess_hour = excess_day / 24.0

print(f"Normal burn {NORMAL_BURN_DAY:,.0f} a day against a "
      f"{MONTHLY_BUDGET:,.0f} monthly budget.")
print(f"An incident takes burn to {INCIDENT_MULTIPLE:.1f}x normal: "
      f"{excess_day:,.0f} a day of excess,")
print(f"{excess_hour:,.0f} an hour.")
print()
print("What each detection channel costs, in overrun, before anyone can act.")
print()
CHANNELS = [
    ("cloud billing export",        26.0, 3.0),
    ("provider dashboard",           4.0, 2.0),
    ("nightly usage rollup",        14.0, 3.0),
    ("self-metered token counter",   0.1, 1.0),
    ("in-request accounting",        0.0, 0.5),
]
print(f"{'detection channel':>28}{'lag (h)':>10}{'reaction (h)':>15}"
      f"{'total (h)':>12}{'overrun':>12}{'% of budget':>14}")
print("-" * 91)
chan = {}
for name, lag, react in CHANNELS:
    total = lag + react
    over = excess_hour * total
    chan[name] = (total, over)
    print(f"{name:>28}{lag:>10.1f}{react:>15.1f}{total:>12.1f}"
          f"{over:>12,.0f}{over / MONTHLY_BUDGET:>14.1%}")

print()
print()
print("Detection is only half of it. To stop the excess you have to throttle")
print("something, and what you can throttle is what you can attribute.")
print()
ATTRIB = [
    ("nothing -- global throttle",        1.000, 0.0),
    ("by service",                        0.340, 0.5),
    ("by team",                           0.190, 1.0),
    ("by feature",                        0.080, 2.0),
    ("by feature and customer tier",      0.042, 3.5),
]
print(f"{'attribution granularity':>32}{'traffic throttled':>20}"
      f"{'collateral req/day':>21}{'effort':>9}")
print("-" * 82)
att = {}
for name, share, eff in ATTRIB:
    collateral = REQUESTS_DAY * (share - RUNAWAY_SHARE)
    att[name] = (share, collateral, eff)
    print(f"{name:>32}{share:>20.1%}{collateral:>21,.0f}{eff:>9.1f}")

print()
print("The runaway is %.1f%% of traffic. Everything above that is healthy traffic"
      % (RUNAWAY_SHARE * 100))
print("stopped because nothing could tell it apart.")

print()
print()
print("Pricing both halves together. Collateral is charged at the value of a")
print("blocked request; overrun at face value.")
print()
BLOCK_COST = 0.62              # revenue and goodwill lost per healthy request blocked
HOURS_TO_FIX = 6.0             # how long the throttle stays on
print(f"{'detection':>28}{'attribution':>32}{'overrun':>11}"
      f"{'collateral':>13}{'total':>11}")
print("-" * 95)
grid = {}
for cname, lag, react in CHANNELS:
    for aname, share, eff in ATTRIB:
        over = chan[cname][1]
        coll = att[aname][1] * (HOURS_TO_FIX / 24.0) * BLOCK_COST
        grid[(cname, aname)] = over + coll
for cname in ("cloud billing export", "provider dashboard",
              "self-metered token counter", "in-request accounting"):
    for aname in ("nothing -- global throttle", "by team",
                  "by feature and customer tier"):
        over = chan[cname][1]
        coll = att[aname][1] * (HOURS_TO_FIX / 24.0) * BLOCK_COST
        print(f"{cname:>28}{aname:>32}{over:>11,.0f}"
              f"{coll:>13,.0f}{over + coll:>11,.0f}")

best = min(grid, key=lambda k: grid[k])
worst = max(grid, key=lambda k: grid[k])
print()
print(f"worst pairing: {worst[0]} + {worst[1]} at {grid[worst]:,.0f}")
print(f"best pairing:  {best[0]} + {best[1]} at {grid[best]:,.0f}")
print(f"ratio: {grid[worst] / grid[best]:.0f}x")

print()
print()
print("Which of the two is worth fixing first, at a realistic incident rate.")
print()
INCIDENTS_YEAR = 7.0
BASE = ("cloud billing export", "nothing -- global throttle")
print(f"{'change':>44}{'incident cost':>16}{'annual':>12}{'saved/yr':>12}")
print("-" * 84)
base_cost = grid[BASE]
MOVES = [
    ("baseline: billing export, global throttle", BASE),
    ("fix detection only (token counter)",
     ("self-metered token counter", "nothing -- global throttle")),
    ("fix attribution only (feature + tier)",
     ("cloud billing export", "by feature and customer tier")),
    ("fix both", ("self-metered token counter", "by feature and customer tier")),
    ("in-request accounting, feature + tier",
     ("in-request accounting", "by feature and customer tier")),
]
mv = {}
for label, key in MOVES:
    c = grid[key]
    mv[label] = c
    print(f"{label:>44}{c:>16,.0f}{c * INCIDENTS_YEAR:>12,.0f}"
          f"{(base_cost - c) * INCIDENTS_YEAR:>12,.0f}")

print()
print()
print("And the governance question underneath: what a limit can actually promise.")
print()
print(f"{'control':>34}{'bounds':>26}{'guarantee':>26}")
print("-" * 86)
CONTROLS = [
    ("monthly budget alert",     "nothing",              "you find out"),
    ("daily spend cap",          "one day of excess",    f"{excess_day:,.0f}"),
    ("hourly spend cap",         "one hour of excess",   f"{excess_hour:,.0f}"),
    ("per-request cost cap",     "one request",          "the unit price"),
    ("pre-flight reservation",   "the request, before",  "ch:sd-apis-auth"),
]
for name, bounds, guar in CONTROLS:
    print(f"{name:>34}{bounds:>26}{guar:>26}")

print(f"""
The channel table is the arithmetic that decides everything else. Excess burn of
{excess_hour:,.0f} an hour costs {chan['cloud billing export'][1]:,.0f} before a billing
export even shows it -- **{chan['cloud billing export'][1] / MONTHLY_BUDGET:.0%} of the
monthly budget spent inside one incident**, on a control that was described as a budget
(eq:budget-overrun-is-set-by-feedback-delay).

A self-metered token counter closes the same loop in
{chan['self-metered token counter'][0]:.1f} hours for
{chan['self-metered token counter'][1]:,.0f}, which is
{chan['cloud billing export'][1] / chan['self-metered token counter'][1]:.0f} times less.

The thing to notice is what the fix costs. The token counter is arithmetic on data the
request handler already has -- it counted the tokens to build the prompt. It is not an
observability platform, it is a running total, and it closes the loop in
{chan['self-metered token counter'][0]:.1f} hours against
{chan['cloud billing export'][0]:.0f} for the channel most teams rely on.

The attribution table is the half nobody plans for. Detecting the excess in five minutes
does not tell you *what* to throttle. With no attribution the only available control is a
global throttle, which stops {REQUESTS_DAY:,.0f} requests a day to remove the
{RUNAWAY_SHARE:.1%} that are the problem --
{att['nothing -- global throttle'][1]:,.0f} healthy requests blocked
(eq:attribution-precedes-control).

Attribution by feature and customer tier cuts that to
{att['by feature and customer tier'][1]:,.0f}, for {3.5:.1f} units of effort spent
tagging requests.

**A cost signal you cannot attribute is not a control, it is a notification**, and the
distinction is invisible until the first incident, because until then the two look
identical on a dashboard.

The grid prices the pairing. The worst combination costs {grid[worst]:,.0f} an incident
and the best {grid[best]:,.0f} --
{grid[worst] / grid[best]:.0f} times less, from two changes that are both a
week of work.

The ranking table answers which to do first and the answer is detection, decisively.
Fixing detection alone takes an incident from {base_cost:,.0f} to
{mv['fix detection only (token counter)']:,.0f}. Fixing attribution alone reaches only
{mv['fix attribution only (feature + tier)']:,.0f}, because a precise throttle applied
{chan['cloud billing export'][0]:.0f} hours late is still
{chan['cloud billing export'][0]:.0f} hours late.

But look at what fixing detection does to the composition. Of the
{mv['fix detection only (token counter)']:,.0f} remaining, overrun is
{chan['self-metered token counter'][1]:,.0f} and collateral is
{mv['fix detection only (token counter)'] - chan['self-metered token counter'][1]:,.0f}
-- **{(mv['fix detection only (token counter)'] - chan['self-metered token counter'][1]) / mv['fix detection only (token counter)']:.0%}
of the cost is now the throttle rather than the spend.**

That is the ordering result and it is not obvious in advance. The two terms are not
independent priorities to be traded off; they are sequential, because
**closing the detection loop promotes attribution to the binding constraint**
(eq:attribution-precedes-control). A team that fixes only detection has bought a faster
way to block all of its traffic, and will conclude from the next incident that its cost
controls are too blunt -- which is correct, and is the second half of the same project.

The last table is the governance point stated plainly. A monthly budget alert bounds
nothing; it tells you afterwards. A daily cap bounds a day of excess, which is
{excess_day:,.0f}. An hourly cap bounds {excess_hour:,.0f}. Only a per-request cost cap
bounds a unit small enough to be uninteresting, and only ch:sd-apis-auth's pre-flight
reservation bounds it *before* the money is spent.

Which is why that chapter's result -- eq:cost-limits-need-a-reservation -- is a
governance result and not merely an API design one. Every control above it is a control
over a quantity that has already been consumed.""")
```

## 9. Practical Example

At $1,305 an hour of excess burn, what each detection channel permits:

```
           detection channel   lag (h)   reaction (h)   total (h)     overrun   % of budget
-------------------------------------------------------------------------------------------
        cloud billing export      26.0            3.0        29.0      37,845         21.0%
          provider dashboard       4.0            2.0         6.0       7,830          4.4%
        nightly usage rollup      14.0            3.0        17.0      22,185         12.3%
  self-metered token counter       0.1            1.0         1.1       1,436          0.8%
       in-request accounting       0.0            0.5         0.5         653          0.4%
```

The billing export permits **$37,845 — 21% of the monthly budget — inside one incident**. The
limit appears nowhere in that number
({{eq:budget-overrun-is-set-by-feedback-delay}}). A token counter closes the loop in **1.1
hours against 29**. In plain words: the counter catches the problem about twenty-six times
sooner, so the damage is about twenty-six times smaller.

```
         attribution granularity   traffic throttled   collateral req/day   effort
----------------------------------------------------------------------------------
      nothing -- global throttle              100.0%               40,530      0.0
                      by service               34.0%               12,810      0.5
                         by team               19.0%                6,510      1.0
                      by feature                8.0%                1,890      2.0
    by feature and customer tier                4.2%                  294      3.5
```

The runaway is 3.5% of traffic. With no attribution, **40,530 healthy requests a day are
blocked** to remove it. Tagging by feature and customer tier brings that down to 294, for 3.5
units of effort.

```
                   detection                     attribution    overrun   collateral      total
-----------------------------------------------------------------------------------------------
        cloud billing export      nothing -- global throttle     37,845        6,282     44,127
        cloud billing export    by feature and customer tier     37,845           46     37,891
  self-metered token counter      nothing -- global throttle      1,436        6,282      7,718
  self-metered token counter    by feature and customer tier      1,436           46      1,481
       in-request accounting    by feature and customer tier        653           46        698
```

Worst pairing **$44,127**, best **$698** — **63×**, from two changes of a week each. In plain
words: the best setup costs about one sixty-third as much per incident as the worst.

```
                                      change   incident cost      annual    saved/yr
------------------------------------------------------------------------------------
   baseline: billing export, global throttle          44,127     308,890           0
          fix detection only (token counter)           7,718      54,024     254,867
       fix attribution only (feature + tier)          37,891     265,234      43,656
                                    fix both           1,481      10,367     298,523
```

Fix detection first — this wins decisively. A precise throttle that arrives 29 hours late is
still 29 hours late. But after you fix detection, of the $7,718 remaining, **$6,282 (81%) is collateral
rather than spend** ({{eq:attribution-precedes-control}}). The fix promotes attribution to
the binding constraint: it is now the thing to fix next.

The second listing measures the distribution the budget was aimed at.

```python {tier=A name=agent-cost-is-heavy-tailed}
"""The mean cost of an agent request is a tail statistic, so budgeting on it is unstable.

An agent runs until it decides to stop. That makes step count a stopping-time
distribution with a long right tail, and cost grows faster than steps because the context
carried into step i grows with i.

The result is a per-request cost distribution where the mean sits far above the median and
is dominated by a small share of runs (eq:agent-cost-is-heavy-tailed).

This listing computes that distribution exactly, shows why an aggregate budget built on
the mean moves when nobody changed anything, and finds the control that does bound it
(eq:per-request-cap-beats-aggregate-budget).
"""
MAX_STEPS = 60
P_STUCK = 0.08                # share of runs that enter a non-terminating pattern
CONT_NORMAL = 0.70            # P(take another step | normal)
CONT_STUCK = 0.94             # P(take another step | stuck)
COST_STEP_0 = 0.0065          # dollars for the first step
CTX_GROWTH = 0.22             # each step carries more context than the last
SUCC_NORMAL = 0.94
SUCC_STUCK = 0.19
REQUESTS_MONTH = 1_260_000.0
LAT_STEP_S = 2.35


def cum_cost(n):
    """Cost of a run that took n steps, with context growing each step."""
    return COST_STEP_0 * sum(1.0 + CTX_GROWTH * i for i in range(n))


def pmf(cont):
    """P(run takes exactly n steps), truncated at MAX_STEPS."""
    out = {}
    for n in range(1, MAX_STEPS + 1):
        p = (cont ** (n - 1)) * (1.0 - cont)
        out[n] = p
    tail = 1.0 - sum(out.values())
    out[MAX_STEPS] += tail       # anything longer is stopped by the framework
    return out


norm, stuck = pmf(CONT_NORMAL), pmf(CONT_STUCK)
JOINT = []
for n in range(1, MAX_STEPS + 1):
    JOINT.append((n, (1 - P_STUCK) * norm[n], SUCC_NORMAL))
    JOINT.append((n, P_STUCK * stuck[n], SUCC_STUCK))

rows = sorted(((cum_cost(n), p, n, s) for n, p, s in JOINT if p > 0))
mean_cost = sum(c * p for c, p, n, s in rows)
mean_steps = sum(n * p for c, p, n, s in rows)

print(f"Agent runs stop when they decide to. Mean {mean_steps:.1f} steps,")
print(f"mean cost ${mean_cost:.4f} a request, {REQUESTS_MONTH:,.0f} requests a month.")
print()
print("The per-request cost distribution.")
print()
print(f"{'percentile':>12}{'steps':>9}{'cost':>11}{'x mean':>10}{'x median':>11}")
print("-" * 53)


def at(q):
    acc = 0.0
    for c, p, n, s in rows:
        acc += p
        if acc >= q:
            return c, n
    return rows[-1][0], rows[-1][2]


median = at(0.50)[0]
pct = {}
for q in (0.50, 0.75, 0.90, 0.99, 0.999, 0.9999):
    c, n = at(q)
    pct[q] = (c, n)
    print(f"{q:>12.2%}{n:>9}{c:>11.4f}{c / mean_cost:>10.1f}{c / median:>11.1f}")

print()
print(f"mean ${mean_cost:.4f} sits at the {sum(p for c, p, n, s in rows if c <= mean_cost):.0%} "
      f"percentile -- above most requests.")

print()
print()
print("Where the money goes: share of spend by share of requests.")
print()
print(f"{'top share of requests':>23}{'share of spend':>17}{'concentration':>16}")
print("-" * 56)
desc = sorted(rows, key=lambda r: -r[0])
conc = {}
for frac in (0.001, 0.01, 0.05, 0.10, 0.25):
    acc_p, acc_c = 0.0, 0.0
    for c, p, n, s in desc:
        take = min(p, frac - acc_p)
        if take <= 0:
            break
        acc_c += c * take
        acc_p += take
    conc[frac] = acc_c / mean_cost
    print(f"{frac:>23.1%}{acc_c / mean_cost:>17.1%}{(acc_c / mean_cost) / frac:>15.1f}x")

print()
print()
print("Why an aggregate budget built on this mean is unstable: the mean is set")
print("by the tail, and the tail moves for reasons nobody is watching.")
print()
print(f"{'change':>38}{'stuck rate':>13}{'cont|stuck':>13}"
      f"{'mean cost':>12}{'monthly':>13}{'vs base':>10}")
print("-" * 99)


def mean_for(p_stuck, cont_stuck, cont_norm=CONT_NORMAL):
    st, nm = pmf(cont_stuck), pmf(cont_norm)
    m = 0.0
    for n in range(1, MAX_STEPS + 1):
        m += cum_cost(n) * ((1 - p_stuck) * nm[n] + p_stuck * st[n])
    return m


SHIFTS = [
    ("baseline",                          P_STUCK, CONT_STUCK, CONT_NORMAL),
    ("a tool gets slower, more retries",  0.11,    CONT_STUCK, CONT_NORMAL),
    ("a prompt change adds one example",  P_STUCK, 0.95,       CONT_NORMAL),
    ("a harder customer segment",         P_STUCK, CONT_STUCK, 0.74),
    ("all three",                         0.11,    0.95,       0.74),
]
shift = {}
for label, ps, cs, cn in SHIFTS:
    m = mean_for(ps, cs, cn)
    shift[label] = (m, m * REQUESTS_MONTH)
    print(f"{label:>38}{ps:>13.0%}{cs:>13.2f}{m:>12.4f}"
          f"{m * REQUESTS_MONTH:>13,.0f}{m / mean_cost:>9.2f}x")

print()
print()
print("The control that does bound it: a cost cap on the individual request.")
print()
print(f"{'cap':>16}{'cap $':>10}{'requests capped':>18}{'spend removed':>16}"
      f"{'successes lost':>17}{'success cost':>15}")
print("-" * 92)
base_succ = sum(p * s for c, p, n, s in rows)
caps = {}
for k in (30, 20, 12, 8, 5, 3):
    cap_c = k * mean_cost
    capped_p = sum(p for c, p, n, s in rows if c > cap_c)
    spend_after = sum(min(c, cap_c) * p for c, p, n, s in rows)
    succ_lost = sum(p * s for c, p, n, s in rows if c > cap_c)
    caps[k] = (cap_c, capped_p, 1 - spend_after / mean_cost, succ_lost)
    per_succ = ((mean_cost - spend_after) * REQUESTS_MONTH) / max(
        succ_lost * REQUESTS_MONTH, 1e-9)
    print(f"{k:>14}x{cap_c:>10.4f}{capped_p:>18.3%}"
          f"{1 - spend_after / mean_cost:>16.1%}{succ_lost:>17.3%}"
          f"{per_succ:>15,.0f}")

print()
print(f"baseline success rate: {base_succ:.1%}")

print()
print()
print("The same cap is a latency control, because steps cost time as well as")
print(f"money ({LAT_STEP_S:.2f}s a step).")
print()
print(f"{'cap':>16}{'max steps':>12}{'max latency':>14}{'p99.9 after':>14}")
print("-" * 56)
for k in (30, 20, 12, 8, 5, 3):
    cap_c = k * mean_cost
    max_n = max((n for c, p, n, s in rows if c <= cap_c), default=1)
    p999_n = min(pct[0.999][1], max_n)
    print(f"{k:>14}x{max_n:>12}{max_n * LAT_STEP_S:>13.0f}s"
          f"{p999_n * LAT_STEP_S:>13.0f}s")

print()
print()
print("Aggregate budget against per-request cap, as controls.")
print()
print(f"{'control':>26}{'bounds the mean?':>19}{'bounds a request?':>20}"
      f"{'acts before spend?':>21}")
print("-" * 86)
for name, a, b, c in (
        ("monthly budget",        "no -- reports it", "no",  "no"),
        ("daily spend cap",       "no",               "no",  "no"),
        ("step limit",            "partly",           "yes", "yes"),
        ("per-request cost cap",  "yes",              "yes", "yes"),
):
    print(f"{name:>26}{a:>19}{b:>20}{c:>21}")

print(f"""
The distribution table is the shape everything else follows from. The median request
costs ${median:.4f} and the mean is ${mean_cost:.4f} --
**{mean_cost / median:.1f} times the median** -- while the 99.9th percentile is
${pct[0.999][0]:.4f}, or {pct[0.999][0] / mean_cost:.0f} times the mean
(eq:agent-cost-is-heavy-tailed).

The mean sits at the {sum(p for c, p, n, s in rows if c <= mean_cost):.0%} percentile, which
is the compact statement of the problem: **the average request is more expensive than most
requests**, so any plan phrased in averages is a plan about a request that rarely happens.

The concentration table says where the money is. The most expensive
{0.01:.0%} of requests are {conc[0.01]:.0%} of spend --
{conc[0.01] / 0.01:.0f} times their share -- and the top {0.10:.0%} are
{conc[0.10]:.0%}.

That is not an anomaly to be cleaned up. It is what a stopping-time distribution looks
like when cost grows with the step index, and it will be true of any agent that decides
its own length.

The stability table is the part that makes aggregate budgeting fail in practice rather
than merely in principle. Nobody has to do anything wrong for the monthly bill to move.
A tool that gets slower and triggers more retries takes the stuck rate from
{P_STUCK:.0%} to {0.11:.0%} and the monthly spend from
{shift['baseline'][1]:,.0f} to {shift['a tool gets slower, more retries'][1]:,.0f}. A
prompt change that adds one example -- which lengthens context and makes continuation
marginally more attractive -- takes it to
{shift['a prompt change adds one example'][1]:,.0f}. All three together,
{shift['all three'][1]:,.0f}, or {shift['all three'][0] / mean_cost:.2f} times baseline.

**None of the three was a cost change.** One was a dependency's latency, one was a prompt
edit -- and ch:ops-prompt-versioning established that a prompt edit passes no gate at all
-- and one was who showed up. The budget moved
{shift['all three'][0] / mean_cost - 1:.0%} and nothing in the cost control system has an
opinion about any of these events, because none of them is filed as a cost event.

The cap table is the control that does work, and its numbers are better than they have
any right to be. A cap at {8}x the mean -- ${8 * mean_cost:.4f} -- truncates
{caps[8][1]:.2%} of requests, removes {caps[8][2]:.1%} of spend, and loses
{caps[8][3]:.2%} of successful requests
(eq:per-request-cap-beats-aggregate-budget).

The reason the trade is so favourable is in the model rather than in the arithmetic: the
expensive tail is disproportionately the stuck mode, which succeeds
{SUCC_STUCK:.0%} of the time against {SUCC_NORMAL:.0%} for normal runs. **The requests you
truncate are mostly the ones that were not going to work**, which is why capping is not
the blunt instrument it sounds like.

Note also what the {0.999:.1%} and {0.9999:.2%} percentiles have in common: both are
{pct[0.999][1]} steps, the framework's own step limit. The limit does not remove the tail,
it **piles it up at the boundary** -- a point mass of maximum-cost runs, every one of
which spent the full budget before being stopped.

The implied price is the number to put in a design review: at an {8}x cap you are paying
${((mean_cost - sum(min(c, 8 * mean_cost) * p for c, p, n, s in rows)) * REQUESTS_MONTH) / max(caps[8][3] * REQUESTS_MONTH, 1e-9):,.2f}
per additional success by *not* capping -- against the
$0.62 a blocked request was worth in the previous listing. Somebody should have to say
both numbers out loud before deciding the cap is too aggressive.

The latency table is the free consequence. The same cap bounds run length, so it bounds
the tail latency that ch:sd-latency spent a chapter attacking -- an
{8}x cost cap holds the run to {max((n for c, p, n, s in rows if c <= 8 * mean_cost), default=1)} steps and
{max((n for c, p, n, s in rows if c <= 8 * mean_cost), default=1) * LAT_STEP_S:.0f} seconds.

One control, two budgets, and they were being managed by separate teams with separate
dashboards.

The last table is the summary a governance document should contain. A monthly budget
bounds nothing and reports afterwards. A step limit bounds a request but only partly
bounds the mean, because ch:sd-apis-auth's result applies -- a count is not a cost. Only a
per-request cost cap bounds both, acts before the money is spent, and needs nothing that
the request handler does not already know.""")
```

```
  percentile    steps       cost    x mean   x median
-----------------------------------------------------
      50.00%        3     0.0238       0.4        1.0
      75.00%        5     0.0468       0.7        2.0
      90.00%        9     0.1100       1.7        4.6
      99.00%       34     1.0232      15.7       43.0
      99.90%       60     2.9211      45.0      122.8
      99.99%       60     2.9211      45.0      122.8
```

Median **$0.0238**, mean **$0.0650**, p99.9 **45× the mean**
({{eq:agent-cost-is-heavy-tailed}}). ("p99.9" is short for the 99.9th percentile.) The mean
sits at the **84th percentile** — the average request is more expensive than five-sixths of
requests. Both top percentiles are 60 steps, which is the framework's own limit: **the limit
relocates the tail rather than removing it**.

```
  top share of requests   share of spend   concentration
--------------------------------------------------------
                   0.1%             4.5%           45.0x
                   1.0%            29.4%           29.4x
                   5.0%            54.2%           10.8x
                  10.0%            64.6%            6.5x
                  25.0%            80.0%            3.2x
```

This table shows where the money goes. The top 1.0% of requests take 29.4% of spending, and the
top 25.0% take 80.0%. "Concentration" says how many times their fair share they take.

```
                                change   stuck rate   cont|stuck   mean cost      monthly   vs base
---------------------------------------------------------------------------------------------------
                              baseline           8%         0.94      0.0650       81,862     1.00x
      a tool gets slower, more retries          11%         0.94      0.0770       97,067     1.19x
      a prompt change adds one example           8%         0.95      0.0752       94,792     1.16x
             a harder customer segment           8%         0.94      0.0722       90,979     1.11x
                             all three          11%         0.95      0.0981      123,665     1.51x
```

**None of the three was a cost decision** — one was a dependency's latency, one was a prompt
edit, and one was who signed up. Together they move monthly spending by **51%**.

```
             cap     cap $   requests capped   spend removed   successes lost   success cost
--------------------------------------------------------------------------------------------
            30x    1.9491            0.410%            4.4%           0.078%              4
            20x    1.2994            0.762%           10.0%           0.145%              4
            12x    0.7796            1.333%           18.1%           0.255%              5
             8x    0.5198            1.953%           24.6%           0.390%              4
             5x    0.3248            3.008%           31.9%           0.732%              3
             3x    0.1949            5.081%           39.2%           1.920%              1
```

An 8× cap truncates **1.95%** of requests, removes **24.6%** of spend, and loses **0.39%**
of successes — **$4.10 per success forgone**
({{eq:per-request-cap-beats-aggregate-budget}}), against the $0.62 a blocked request was
worth above. In plain words: not capping means paying about four dollars for each extra
success, when a request is only worth about sixty cents.

```
             cap   max steps   max latency   p99.9 after
--------------------------------------------------------
            30x          48          113s          113s
            12x          29           68s           68s
             8x          23           54s           54s
             3x          12           28s           28s
```

The same cap limits run length, so it limits tail latency too: **54 seconds at 8×**. One
control serves two budgets, which are usually run by two teams.

## 10. Production Considerations

Count tokens in the request handler and keep a running total. It is a running sum of numbers
you have already worked out, and it is 26 times faster than the channel most teams use.

Keep the meter and the invoice as separate tools. One is for control and must be fast. The
other is for accounting and must be exact. Checking them against each other once a month is
enough.

Tag every model call with its feature and customer tier before you need to. Attribution is
plumbing that is cheap to add when you write the code and expensive to add during an incident.

Set a per-request cost cap, and set it in dollars, not steps. A step limit just moves the tail
to the limit. A cost cap limits the thing you actually care about. That is
{{eq:count-limits-cannot-bound-cost}} said again.

Publish the implied price per success forgone whenever people argue about the cap. It turns a
vague argument about "being too aggressive" into a simple comparison with what a request is
worth.

Report the median and p99 cost per request, not the mean. The mean sits at the 84th percentile
and moves for reasons that have nothing to do with any decision.

Raise alarms on the *stuck rate* — the share of runs that get stuck — rather than on total
spending. It comes earlier in the chain of cause and effect, it moves first, and you can trace
it to a cause in a way you cannot with a total.

## 11. Common Mistakes

**Treating a budget as a control.** A budget is a number with nothing attached that acts on
it. The real control is the loop delay.

**Using the official billing channel for the control loop.** To stop a runaway, fast and
roughly right beats exact and late.

**Fixing detection and stopping there.** Eighty-one percent of what is left is collateral.

**Planning capacity on the mean cost per request.** The mean is set by the tail, and it sits
above five-sixths of traffic.

**Using a step limit as a cost control.** It creates a pile-up of maximum-cost runs at the
limit.

**Judging a cap by how many requests it cuts off.** Judge it by the successes you give up
instead. Here the two differ by 5×.

## 12. Failure Modes

**Silent budget drift.** Monthly spending rises 20% over a quarter from three unrelated
changes. Every investigation afterwards finds no cost decision to blame, because there was
none.

**A global throttle during an incident.** Spending is stopped in minutes, and so is the day's
traffic. The incident review then records this as a successful cost response.

**A cap set from the mean of a truncated sample.** The cap is tuned on data that already leaves
out the tail. So it is set too high to ever take effect.

**Attribution tags that stop at the service boundary.** Every call is tagged with the service
that made it. That is the one label that does not tell the runaway apart from normal traffic.

**A meter that misses cached tokens.** The running total drifts away from the invoice. Someone
notices, and the meter is thrown out as unreliable instead of being fixed.

**A cost cap with no visible outcome for the user.** The request is cut off and returns a
partial answer that looks just like a complete one. So the cap's true cost never shows up in
any quality measure.

## 13. Alternatives

**Spending limits set with the provider.** These are hard caps you configure with the model
provider. They really do bound spending, but they are crude: they stop everything. That is the
global throttle with extra steps.

**Pre-flight cost reservation.** This is {{ch:sd-apis-auth}}'s design: estimate the cost and
set it aside before running the request. It is the strongest control available. But it needs a
cost estimate that the caller may not have.

**Model cascade.** This is {{cite:chen2023frugalgpt}}'s approach: try cheap models first and
only move to expensive ones when needed. It cuts the mean a lot. It does nothing about the tail,
and the tail is where governance matters.

**Chargeback to teams.** Send each team the bill for what it uses. This lines up incentives. It
needs the same attribution this chapter argues for anyway, and it takes a quarter of a year to
agree.

**A quota for each tenant.** Limit spending per customer (*tenant*) rather than per request.
This is right for platforms that serve many customers. But it does not stop one customer's
runaway from using up that customer's whole quota in an hour.

## 14. Evaluation

Measure your own detection lag. Cause a known spending spike on purpose, and time how long the
first channel takes to show it. Most teams have never done this, and they are surprised.

Compute your cost distribution — median, mean, p99, p99.9 — from a month of requests. The ratio
of the mean to the median is the single number that tells you whether budgeting on totals can
work for you.

Count how many of your model calls carry a feature tag. The answer is usually zero.

Simulate a cap against past traffic. Report requests cut off, spending removed, and successes
lost. You can compute all three from logs you already have.

Track the stuck rate over time. Compare it with dependency latency and with prompt deployments.
When they move together, that is your early warning.

## 15. Advanced Concepts

The success model in {{sec:9-practical-example}} assumes that the chance of success belongs to
the kind of run (normal or stuck), not to the point where the run is cut off. That assumption is
generous to capping. A run cut off at step 23 might have been one step from succeeding, and the
model counts it as a stuck-run failure. Correcting this pushes the price per success forgone
upward. How far depends on the *hazard rate of success* late in a run — the chance that a run
which has lasted this long succeeds on the very next step. You can measure that from completed
runs. As far as I know, it has not been published for any production agent. The bias works
against the chapter's recommendation, and that is worth saying plainly: **capping looks
better in this model than it will in your data**. Even so, the 5× gap between requests
cut off and successes lost leaves a lot of room.

The two-group mixture is also a simplification of something more interesting. Runs are not born
stuck. They become stuck, usually at a moment you can point to. A tool returns something the
agent cannot use, and the agent starts retrying small variations. That means the stuck state is
*detectable mid-run*. The signs are repeated, similar tool calls, no progress in the state, and
context growing without new information. A detector that watches for those signs is a better
cap than a cost limit, because it fires earlier and gives a reason. This links directly to
{{ch:ops-agent-tracing}}'s list of fields to record. The same recorded state that lets you find
a failure afterwards also lets you spot the stuck mode while it is happening.

There is a governance point under the arithmetic that the tables do not show. Every control in
this chapter moves the decision earlier: from the invoice, to the dashboard, to the meter, to the
request itself. The value of each move is the burn rate multiplied by the time saved. That is the
same shape as {{ch:ops-lifecycle}}'s rework result and {{ch:sd-fault-tolerance}}'s
detection-time result. It is worth reading the three as one claim in three currencies: **the
cost of a control is set by its position in time, not by its strength.**

Finally, one interaction with {{cite:chen2023frugalgpt}} is worth stating. Cascades cut the
mean cost by sending easy requests to cheap models. That improves the top half of every ratio in
this chapter. But cascades act on the *easy* requests, and the governance problem lives in the
hard ones. A cascade that halves the mean cost leaves the tail almost exactly where it was. So
it improves the bill but not the limit. A team that deploys one may reasonably believe it has
solved cost governance, when it has only reduced cost.

## 16. Connection to Previous Chapters

{{eq:count-limits-cannot-bound-cost}} from {{ch:sd-apis-auth}} is confirmed at the scale of the
whole organisation. A step limit is a count limit, and it moves the tail rather than bounding
spending.

{{eq:cost-limits-need-a-reservation}} from the same chapter is where this chapter ends. It is the
only control that acts before the money is spent.

{{eq:rework-cost-is-set-by-detection-lateness}} from {{ch:ops-lifecycle}} has exactly the same
structure, counted in defects instead of dollars. {{sec:15-advanced-concepts}} argues that the two
are really one result.

{{eq:tail-attribution-differs-from-mean}} from {{ch:sd-latency}} explains why a cost cap is
also a latency control. The expensive requests and the slow requests are the same requests, so
the two budgets share one *actuator* — one lever that acts on both.

## 17. Exercises

1. Cause a known spending spike on purpose and measure your real detection lag on each channel.
   At your burn rate, what overrun does your current loop allow?

2. Compute the ratio of mean to median for your per-request cost. At what ratio does budgeting
   on totals stop being usable?

3. Simulate an 8× cap against a month of your traffic. How many requests are cut off, how much
   spending is removed, and how many successes are lost?

4. Model the chance of success late in a run and recompute the price per success forgone. How
   much does {{sec:15-advanced-concepts}}'s correction move it?

5. Design a detector that spots stuck runs mid-run, using {{ch:ops-agent-tracing}}'s recorded
   fields. What would it fire on, and how much earlier than a cost cap?

## 18. Interview Questions

1. We went over our monthly AI budget by 30%. What is the first question you ask?

2. Why is a fast, approximate spending meter better than an exact one for cost control?

3. We can detect a spending spike in five minutes. Are we done?

4. Our mean cost per request is 2.7× the median. What does that tell you about our budget?

5. Why is a step limit a weak cost control?

6. How would you put a price on a per-request cost cap for a design review?

## 19. Research Questions

1. What is the chance of success late in an agent run, and how much does it change the
   economics of cutting runs off?

2. Can stuck runs be detected mid-run reliably enough to replace a cost cap, and how much
   earlier would such a detector fire?

3. How does the concentration of per-request cost vary across agent designs? Is the tail a
   property of the task or of the framework?

4. How long does it really take different organisations to detect AI spending problems, and
   what explains the differences?

## 20. Chapter Summary

A cost control is a feedback loop. Its overrun is the burn rate times the loop delay, and the
limit appears nowhere in that sum.
At $1,305 an hour of excess, a billing export permits **$37,845
— 21% of the monthly budget — in one incident**. A self-metered token counter permits
**$1,436** ({{eq:budget-overrun-is-set-by-feedback-delay}}).

Detection is only half the loop. Without attribution, the only *actuator* (lever you can pull)
is a global throttle. It blocks **40,530 healthy requests a day** to remove 3.5%. After you fix
detection, **81% of the remaining loss is collateral rather than spend**. Closing the detection
loop makes attribution the binding constraint ({{eq:attribution-precedes-control}}). So the two
are investments you make one after the other, not alternatives.

The budget is also aimed at the wrong number. Agent cost per request is heavy-tailed:
median **$0.0238**, mean **$0.0650**, p99.9 at **45× the mean**, and the mean sitting at the
**84th percentile** ({{eq:agent-cost-is-heavy-tailed}}). The top 1% of requests are **29%** of
spending. So the mean moves when nobody decided anything. A slower dependency, a prompt edit, and
a harder group of customers together move monthly spending by **51%**.

The control that actually works is per request. An 8× cap truncates **1.95%** of requests,
removes **24.6%** of spending, and loses **0.39%** of successes. That is **$4.10 per
success forgone** ({{eq:per-request-cap-beats-aggregate-budget}}). As a free bonus, it also
limits tail latency to **54 seconds**.

What links all of this is position in time. Every improvement in this chapter moves the decision
earlier: from the invoice to the dashboard, from the dashboard to the meter, from the meter to
the request itself. Nothing gets stronger. Things get earlier, and earlier is what the
arithmetic rewards. That is also why the recommendations are cheap. An earlier control usually
needs less machinery than a later one, because it acts on a smaller amount.

Carry forward: **overrun is set by the loop delay, not the limit**, and **govern the request,
not the budget**.

## 21. Further Reading

- {{cite:chen2023frugalgpt}} — cutting cost with a cascade of models. It improves the bill, and
  leaves the tail, where governance matters, untouched.
- {{cite:sculley2015}} — configuration debt. A model call with no attribution tag is a clear
  example of it.
- {{cite:breck2017}} — a checklist for production readiness. Its monitoring section was written
  before per-request cost became a main concern.
- {{cite:paleyes2020deployment}} — the obstacles teams meet when deploying machine learning,
  across its whole life. Several of them are cost controls that came too late in the loop.
