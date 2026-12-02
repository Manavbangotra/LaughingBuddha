---
id: sd-routing-caching
number: 190
part: XXII
tier: full
status: draft
requires: [three-properties-break-the-stack, semantic-failure-has-no-instrument,
           retry-needs-a-verifier, model-belongs-interleaved]
provides: [cascade-is-a-verifier-bet, cache-threshold-is-an-error-cost-decision,
           tight-cache-is-a-stability-layer, hit-rate-is-not-the-objective]
citations: [chen2023frugalgpt, hu2024routerbench, kwon2023pagedattention]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Explain why a *model cascade* is a bet on a judge, not a bet on a cheap model. (A
  cascade tries a cheap model first and only sends a request to an expensive model
  when a *judge* decides the cheap answer is not good enough.) You will compute the
  judge *recall* — the share of wrong answers the judge catches — at which the bet
  starts to pay.
- Show why a perfect judge gives an answer *better* than the expensive model alone,
  not just a cheaper one.
- Apply the *random-split test*, which catches a cascade that is being justified only
  by how much money it saves.
- Work out a *semantic cache's* similarity threshold from what an error costs on the
  surface it serves, not from its hit rate. (A semantic cache reuses a stored answer
  when a new question is similar enough to an old one.)
- Explain why a tight semantic cache improves accuracy, while a loose one destroys it.

## 2. Why This Matters

{{ch:sd-architecture}} showed that the model call is expensive enough to be a main
design concern, not just something to optimise later. This chapter covers the two
techniques everyone reaches for in response. One is *routing*: send a request to a
cheaper model when you can. The other is *caching*: reuse what you have already
answered. Both turn out to be controlled by something other than the number their
dashboards report.

{{cite:chen2023frugalgpt}} reports matching the best single model with up to 98% cost
reduction by cascading. {{cite:hu2024routerbench}} made the trade-off something you
can measure rather than just claim, with over 405,000 precomputed inference outcomes.
Those are real results. What neither headline mentions is the **precondition**. A
cascade escalates (passes a request up to the expensive model) when something decides
the cheap answer is not good enough. That something is a verifier — a checker of
right and wrong.

{{sec:9-practical-example}} finds that a cascade with a perfect judge is right
**97.5%** of the time. That is better than the expensive model's 91%, at **33%** of
its cost. A cascade with a poor judge is right only **74.2%** of the time. It is even
beaten by splitting traffic at random ({{eq:cascade-is-a-verifier-bet}}). The models
are the same and the prices are the same. The judge is the entire product.

The cache result has the same shape. Take three domains that differ **only** in what a
wrong answer costs. Sweep the cache's similarity threshold in each. The best threshold
moves from 0.82 to 0.94, and the hit rate at the best setting moves from **57%** down
to **15%** ({{eq:cache-threshold-is-an-error-cost-decision}}). So if you ship a single
threshold across a product with all three surfaces, it is wrong on at least two of
them.

## 3. Prerequisites

You need the three properties from {{ch:sd-architecture}}
({{eq:three-properties-break-the-stack}}). In particular you need its finding that
caching survives at 19%. This chapter is about what to do with that 19%.

You need {{eq:semantic-failure-has-no-instrument}}. Both failure modes in this chapter
are examples of it. A cascade dashboard reports cost. A cache dashboard reports hit
rate. Neither reports the thing that decides whether the setup is right.

This chapter generalises {{eq:retry-needs-a-verifier}} from {{ch:ag-recovery}}. There,
a retry without a verifier was just a fresh sample. Here, an escalation without a
verifier is the same thing with a price tag.

{{eq:model-belongs-interleaved}} helps but is not required. Routing works together with
interleaving; it does not replace it.

## 4. Intuitive Explanation

Start with routing, and with the mental picture that makes cascades look obviously
good. Most requests are easy. So send them to a cheap model, and only pay for the
expensive one on the hard ones. Cost falls and quality holds.

That picture skips a step: how do you know which requests are hard? Difficulty is not
written on the request for you to read. What you actually do is run the cheap model,
look at its answer, and decide whether it is good enough. That decision is a judgement
about whether an answer is correct, made without knowing the correct answer. That is
the verifier problem. This book has spent several chapters showing that it is hard.

So a cascade is not "cheap model plus expensive model." It is "cheap model plus
expensive model plus a verifier." The verifier is the part you did not plan for, did
not budget for, and cannot evaluate with the metrics you set up for the other two.

Here is why it is still worth the trouble. Suppose the judge were perfect. You would
keep every cheap answer that happens to be right. You would escalate exactly the ones
that are wrong. That does not just match the expensive model — it is **better**,
because you have combined two models and kept the best of each. A cascade with a good
judge is an *ensemble* (a team of models) that happens to be cheap. A cascade with a
bad judge is an expensive way to be wrong.

Caching has the same structure, with a different name for the threshold. A semantic
cache serves a stored answer when a new question is *similar enough* to an old one.
Tighten the meaning of "enough" and you serve fewer queries from the cache, but the
ones you serve are right. Loosen it and the hit rate climbs, while you more and more
often answer questions nobody asked.

The instinct is to tune this by watching the hit rate. Hit rate is what cache
dashboards show, and it climbs nicely when you loosen the threshold. But hit rate
measures how often you avoided work, not whether avoiding it was correct. The number
that decides the right threshold is **what a wrong answer costs**. That number lives
completely outside the cache. In plain words: a shop that hands out pre-packed bags is
fast, but how close the bag must match the order depends on whether it holds sweets or
medicine.

## 5. Formal Explanation

Here is the cascade in symbols. There is:

- a cheap model with accuracy $a_c$ and cost $\kappa_c$;
- an expensive model with accuracy $a_e > a_c$ and cost $\kappa_e \gg \kappa_c$ (much
  larger);
- a judge described by two rates. $\tau$ is the probability it escalates when the
  cheap answer is wrong — its *recall*. $\phi$ is the probability it escalates when the
  cheap answer is right — its *false positive rate*.

Every request runs the cheap model. The escalation rate is

$$ E \;=\; (1 - a_c)\,\tau \;+\; a_c\,\phi $$

and the cascade's accuracy and cost are

$$ A \;=\; a_c(1 - \phi) \;+\; E\,a_e, \qquad K \;=\; \kappa_c \;+\; E\,\kappa_e $$ (eq:cascade-is-a-verifier-bet)

The first term of $A$ is what makes cascades interesting. It counts cheap answers that
were right and were kept. A perfect judge ($\tau = 1$, $\phi = 0$) gives
$A = a_c + (1 - a_c)a_e$. This is **greater than** $a_e$ whenever $a_c > 0$. The
cascade is an ensemble gated by an *oracle* — a judge that always knows the truth.

As $\tau$ falls, wrong cheap answers slip through. As $\phi$ rises, right cheap answers
get escalated for no reason, at full price. Both lower $A$. But only $\phi$ raises $K$
while giving nothing back.

The comparison that keeps a cascade honest is the **random split**. Send a share $p$
of traffic to the expensive model with no judge at all. This gives
$A_{\text{rand}} = (1-p)a_c + p\,a_e$ at cost $(1-p)\kappa_c + p\kappa_e$. Solve for
the $p$ that matches the cascade's accuracy. That gives you the cheapest way to buy
that accuracy without any judge. **A cascade that costs more than its random-split
equivalent is not a cost saving — it is a tax.**

Now the cache. Each query arrives with some similarity $s$ to the nearest stored
entry. These similarities follow a density $f(s)$ (how common each similarity value
is). Let $r(s)$ be the probability that a stored answer at similarity $s$ is correct
for the new query. Serving from the cache above a threshold $\theta$ gives accuracy and
spend

$$ A(\theta) = \int_{\theta}^{1} r(s) f(s)\,ds + a_f \int_{0}^{\theta} f(s)\,ds, \qquad K(\theta) = \kappa_h F(\theta^+) + \kappa_m F(\theta^-) $$

where $a_f$ is the accuracy of a fresh generation. Neither of these is the goal on its
own. The goal is the total cost, including errors:

$$ J(\theta) \;=\; K(\theta) \;+\; \bigl(1 - A(\theta)\bigr)\,\lambda $$ (eq:cache-threshold-is-an-error-cost-decision)

Here $\lambda$ is the cost of one wrong answer. The best threshold $\theta^\star$
makes $J$ as small as possible. And **$\theta^\star$ depends on $\lambda$**. That is a
property of the product surface — where the answer is used — not of the cache.

## 6. Mathematical Foundation

Two structural facts follow from {{eq:cascade-is-a-verifier-bet}}.

**The oracle bonus.** At $\tau = 1, \phi = 0$, accuracy is $a_c + (1-a_c)a_e$. The
gain over the expensive model alone is $a_c(1 - a_e)$. In plain words: it is the cheap
model's right answers on cases where the expensive model would have got it wrong. This
grows with the cheap model's accuracy. So **a better cheap model raises the cascade's
ceiling, even though the expensive model does the hard work.**

**The break-even recall.** Assume false positives are tied to recall by
$\phi = \gamma\tau$. Set $A = a_e$ and solve for $\tau$. That gives the recall at which
the cascade stops losing accuracy. Rearranging,

$$ \tau^\star \;=\; \frac{a_c - a_e}{a_c\gamma(a_e - 1) - (1 - a_c)a_e + a_c\gamma \cdot a_e - a_c\gamma} $$

This is easier to compute with numbers than to read, and {{sec:9-practical-example}}
does so. The point is that $\tau^\star$ is a **number you can compute before building
anything**. It turns "should we cascade?" into a sharper question: "can we build a
judge with recall above $\tau^\star$ on our traffic?"

For the cache, differentiate {{eq:cache-threshold-is-an-error-cost-decision}} at the
threshold — that is, look at what happens right at the threshold. Raise $\theta$ by a tiny
step $d\theta$. That moves $f(\theta)d\theta$ of queries from the cache to fresh
generation. It costs $(\kappa_m - \kappa_h)f(\theta)d\theta$ extra. It buys
$(a_f - r(\theta))f(\theta)d\theta \cdot \lambda$ in errors avoided. At the best
threshold these two are equal:

$$ a_f - r(\theta^\star) \;=\; \frac{\kappa_m - \kappa_h}{\lambda} $$

Two consequences of this condition deserve to be written down as results of their
own, because teams get them wrong.

The first: the accuracy of the cached region is not capped at the accuracy of fresh
generation. Write the average correctness of the cached region as
$\bar{r}(\theta) = \mathbb{E}[r(s) \mid s \ge \theta]$. Then the cache changes accuracy
by

$$ \Delta A(\theta) \;=\; F(\theta^{+})\,\bigl(\bar{r}(\theta) - a_f\bigr) $$ (eq:tight-cache-is-a-stability-layer)

This is **positive whenever $\bar{r}(\theta) > a_f$**. That happens when the threshold
is tight enough that stored answers are more reliable than fresh ones. Since $r$ falls
as $s$ falls and $r(1) \to 1$, such a $\theta$ always exists. A tight enough cache
improves accuracy. It is not a compromise.

The second: what happens if you tune the threshold on hit rate? Hit rate is
$H(\theta) = F(\theta^{+})$. It always goes down as $\theta$ goes up. So maximising
$H$ pushes $\theta$ to its lowest value. But the real goal is $J$, and

$$ \frac{\partial J}{\partial \theta}\bigg|_{\theta \to 0} \;=\; -f(0)\Bigl[(\kappa_m - \kappa_h) - \bigl(a_f - r(0)\bigr)\lambda\Bigr] \;<\; 0 $$ (eq:hit-rate-is-not-the-objective)

whenever $\lambda > (\kappa_m - \kappa_h) / (a_f - r(0))$. **The hit-rate optimum and
the cost optimum are the same only when errors are free.** For any $\lambda$ above
that bound, the threshold that maximises hit rate sits firmly on the wrong side of the
minimum. The gap grows with $\lambda$. {{sec:9-practical-example}} measures it as
1.24, 3.87 and 5.51 times optimal.

**The best threshold is where the stored answer's accuracy shortfall equals the
generation cost divided by the error cost.** As $\lambda \to \infty$, the right-hand
side shrinks to nothing. Then $\theta^\star$ rises until $r(\theta^\star) = a_f$. In
plain words: a high-stakes surface caches only what is nearly certain. As
$\lambda \to 0$, the threshold falls to wherever the cache is cheaper at all — which is
everywhere.

## 7. Internal Mechanics

**What the judge actually sees.** An escalation judge looks at a query and a
generated answer, with no reference answer to compare against. The signals it can use
are:

- the model's self-reported confidence (poorly calibrated — not honest about how sure
  it is);
- properties of the output, such as length, hedging words, or refusal markers;
- consistency across several samples (expensive — it costs extra generations);
- a small verifier model trained on labelled escalation decisions.

Each has a different cost. The judge's cost is part of $\kappa_c$, which the formal
model above quietly folded in. A judge that costs as much as the expensive model is
not a cascade.

**Why $\phi$ hurts twice.** A false positive escalates an answer that was already
right. You pay $\kappa_e$. And because the expensive model is not perfect either, you
sometimes swap a right answer for a wrong one. That is why $\phi$ lowers $A$ as well as
raising $K$. It is also why judges tuned only for recall do worse than expected.

**Calibration is the judge's real problem.** Most of the signals a judge can see rise
and fall with the model's confidence. And a model's confidence is famously
miscalibrated in exactly the direction that hurts here. It is most confident on
fluent, plausible, wrong answers. So a judge that reads confidence has its lowest
recall on exactly the errors that matter most — the ones a user will act on. That is
why $\tau$ measured on a random sample of traffic overstates $\tau$ on the cases where
escalating would have changed the outcome. It is also why you should evaluate a judge
separately for each level of error severity, not all mixed together.

**The judge's cost is neither free nor fixed.** A consistency-based judge that samples
the cheap model $k$ times costs $k\kappa_c$. It buys recall that improves roughly with
$\sqrt{k}$ — so four times the samples gives only about twice the improvement. The
whole idea of a cascade is that $\kappa_c \ll
\kappa_e$, so there is room for $k$ to be several before the economics turn. But the
turn is sharp. A judge at $k = 8$ against a 20x price ratio has used up nearly half the
cascade's margin before a single escalation.

**Building the cache key.** A semantic cache looks entries up using an *embedding* of
the query — a list of numbers that captures its meaning. But the answer usually
depends on more than the query: who the user is, their permissions, the time, the
documents retrieved. An entry that ignores those is not just out of date. It serves one
user's answer to another. In practice the key must be
`embedding(query) + hash(everything the answer depended on)`. The second part is what
turns a semantic cache from a liability into an asset.

**Where the cache sits.** Under {{eq:model-belongs-interleaved}}, the deterministic
stages between model stages can use ordinary caching with exact keys. The model stages
need semantic caching. These are different systems, and the reasons each one is
correct are different. Mixing them up is a common cause of the failures in
{{sec:12-failure-modes}}.

**How the serving layer affects this.** The memory management in
{{cite:kwon2023pagedattention}} decides how many requests a given amount of hardware
can serve at once. That sets $\kappa_e$ in real terms. Routing decisions based on list
prices instead of real *throughput* (requests actually served per second) can be wrong
by a large factor.

## 8. Implementation

The first listing measures a two-model cascade as the judge's quality changes. It also
applies the random-split test.

```python {tier=A name=bv1}
"""A cascade is a bet on a judge, not a bet on a cheap model.

Cascade routing sends every request to a cheap model first, and escalates to an
expensive one only when the cheap answer looks insufficient. cite:chen2023frugalgpt
reports large savings from this. But the escalation decision is made by something,
and that something is a verifier -- so the cascade inherits every property of the
verifier problem from ch:ag-recovery.

This listing measures what the judge's quality does to the cascade's economics
(eq:cascade-is-a-verifier-bet). The question is not "does a cascade save money" but
"how good does the judge have to be before it saves anything at all".
"""
# Cheap model: right on the easy majority, wrong on the hard tail.
# Expensive model: better everywhere, at 20x the price.
A_CHEAP = 0.72
A_EXP = 0.91
C_CHEAP = 1.0
C_EXP = 20.0


def cascade(judge_tpr, judge_fpr):
    """Every request goes to the cheap model. The judge inspects the cheap answer
    and escalates when it thinks the answer is wrong.

    judge_tpr: P(escalate | cheap answer IS wrong)   -- catching real errors
    judge_fpr: P(escalate | cheap answer is RIGHT)   -- escalating needlessly

    Returns (accuracy, cost, escalation rate).
    """
    wrong = 1 - A_CHEAP
    right = A_CHEAP

    # Four outcomes, by whether the cheap answer was right and whether we escalate.
    esc_from_wrong = wrong * judge_tpr
    esc_from_right = right * judge_fpr
    keep_wrong = wrong * (1 - judge_tpr)
    keep_right = right * (1 - judge_fpr)

    escalated = esc_from_wrong + esc_from_right
    # An escalated request is answered by the expensive model at its own accuracy.
    acc = keep_right + escalated * A_EXP
    cost = C_CHEAP + escalated * C_EXP
    return acc, cost, escalated


print("A two-model cascade. The cheap model is right %.0f%% of the time and costs"
      % (A_CHEAP * 100))
print("%.0f; the expensive model is right %.0f%% and costs %.0f."
      % (C_CHEAP, A_EXP * 100, C_EXP))
print()
print("Baselines, with no cascade at all:")
print()
print(f"{'policy':>22}{'accuracy':>11}{'cost':>9}")
print("-" * 42)
print(f"{'always cheap':>22}{A_CHEAP:>11.1%}{C_CHEAP:>9.2f}")
print(f"{'always expensive':>22}{A_EXP:>11.1%}{C_EXP:>9.2f}")

print()
print()
print("Now the cascade, as the judge gets better at spotting a wrong cheap answer.")
print("A perfect judge escalates every error and nothing else.")
print()
print(f"{'judge recall':>14}{'judge FPR':>12}{'accuracy':>11}{'cost':>9}"
      f"{'escalated':>12}{'vs always-exp':>15}")
print("-" * 73)
rows = {}
for tpr, fpr in ((1.00, 0.00), (0.90, 0.05), (0.75, 0.10),
                 (0.60, 0.20), (0.40, 0.30), (0.20, 0.45)):
    acc, cost, esc = cascade(tpr, fpr)
    rows[tpr] = (acc, cost, esc)
    # Positive means the cascade is cheaper AND at least as accurate.
    verdict = ("saves %.0f%%" % ((1 - cost / C_EXP) * 100)
               if acc >= A_EXP - 0.005 else "loses %.1f pts" % ((A_EXP - acc) * 100))
    print(f"{tpr:>14.0%}{fpr:>12.0%}{acc:>11.1%}{cost:>9.2f}{esc:>12.1%}"
          f"{verdict:>15}")

print()
print()
print("The accuracy the cascade gives up, and the money it saves, side by side.")
print("A cascade is only worth it if the first column is small enough to buy the")
print("second.")
print()
print(f"{'judge recall':>14}{'accuracy given up':>19}{'cost saved':>12}"
      f"{'pts per 1x saved':>18}")
print("-" * 63)
eff = {}
for tpr in sorted(rows, reverse=True):
    acc, cost, esc = rows[tpr]
    lost = A_EXP - acc
    saved = C_EXP - cost
    eff[tpr] = lost / saved if saved > 0 else float("inf")
    print(f"{tpr:>14.0%}{lost:>19.1%}{saved:>12.2f}{lost / saved:>18.4f}")

print()
print()
print("The threshold. Below some judge recall, the cascade is dominated: you could")
print("buy the same accuracy more cheaply by sending a random SHARE of traffic to")
print("the expensive model and skipping the judge entirely.")
print()
print(f"{'judge recall':>14}{'cascade acc':>13}{'cascade cost':>14}"
      f"{'random-split cost':>19}{'verdict':>14}")
print("-" * 74)


def random_split_cost(target_acc):
    """Cheapest way to hit an accuracy with no judge: send share p to expensive."""
    # acc = (1-p)*A_CHEAP + p*A_EXP  ->  p = (acc - A_CHEAP) / (A_EXP - A_CHEAP)
    p = (target_acc - A_CHEAP) / (A_EXP - A_CHEAP)
    p = max(0.0, min(1.0, p))
    return (1 - p) * C_CHEAP + p * C_EXP


beat = {}
for tpr in sorted(rows, reverse=True):
    acc, cost, esc = rows[tpr]
    rc = random_split_cost(acc)
    beat[tpr] = cost < rc
    print(f"{tpr:>14.0%}{acc:>13.1%}{cost:>14.2f}{rc:>19.2f}"
          f"{('cascade wins' if cost < rc else 'random wins'):>14}")

worst_win = min([t for t in beat if beat[t]], default=None)

print()
print()
print("The break-even: the judge recall at which the cascade first matches the")
print("expensive model's accuracy. Below it the cascade is a cost decision that")
print("costs accuracy; above it the cascade dominates on both axes.")
print()
print(f"{'judge recall':>14}{'judge FPR':>12}{'accuracy':>11}{'cost':>9}"
      f"{'vs always-exp':>16}")
print("-" * 62)
be = None
for i in range(101):
    tpr = i / 100.0
    fpr = tpr * 0.10          # a judge that catches more also over-escalates more
    acc, cost, esc = cascade(tpr, fpr)
    if be is None and acc >= A_EXP:
        be = (tpr, fpr, acc, cost)
for tpr in (0.50, 0.65, 0.80, 0.95):
    acc, cost, esc = cascade(tpr, tpr * 0.10)
    print(f"{tpr:>14.0%}{tpr * 0.10:>12.0%}{acc:>11.1%}{cost:>9.2f}"
          f"{(acc - A_EXP):>+16.1%}")
print()
print(f"break-even judge recall: {be[0]:.0%} (FPR {be[1]:.0%}), "
      f"accuracy {be[2]:.1%} at cost {be[3]:.2f}")
print(f"at break-even the cascade costs {be[3] / C_EXP:.0%} of always-expensive")

print(f"""
The two baselines set the range. Always-cheap costs {C_CHEAP:.2f} and is right
{A_CHEAP:.0%} of the time; always-expensive costs {C_EXP:.0f} and is right
{A_EXP:.0%}. Twenty times the money buys {(A_EXP - A_CHEAP) * 100:.0f} points.

Now the finding, which is not the one the cost-saving literature leads with. With a
**perfect** judge the cascade is right {rows[1.0][0]:.1%} of the time -- better than
the expensive model alone -- at a cost of {rows[1.0][1]:.2f}, which is
{rows[1.0][1] / C_EXP:.0%} of always-expensive.

That is not a cheaper way to get the expensive model's answer. It is a **better**
answer for a third of the price, because a perfect judge turns the pair into an
oracle: keep the cheap model's correct answers, escalate exactly its errors.
cite:chen2023frugalgpt's "+4% accuracy at the same cost" is this effect.

But the accuracy column collapses as the judge degrades. At {0.75:.0%} recall the
cascade is {rows[0.75][0]:.1%} -- it has given back the entire oracle bonus and is
now {(A_EXP - rows[0.75][0]) * 100:.1f} points BELOW always-expensive. At {0.40:.0%} recall
it is {rows[0.4][0]:.1%}, and at {0.20:.0%} recall it is {rows[0.2][0]:.1%} --
barely above the cheap model it started from, at {rows[0.2][1]:.2f} times the
cheap model's cost.

**The cascade's entire value lives in the judge** (eq:cascade-is-a-verifier-bet).
The cheap model's accuracy sets the ceiling; the judge decides how much of the gap
to the expensive model you actually capture, and it can capture more than all of it
or almost none.

The break-even table makes the operating requirement explicit. Coupling the false
positive rate to recall at a tenth -- a judge that catches more errors also
escalates more good answers -- the cascade first matches always-expensive at
**{be[0]:.0%} recall**, where it costs {be[3]:.2f}, or {be[3] / C_EXP:.0%} of the
expensive baseline.

So the deployment question has a number attached: **can you build an escalation
judge with better than {be[0]:.0%} recall on your own traffic?** If yes, the cascade
is close to free money. If no, you are paying for a judge to make you worse.

The last table is the check that stops a bad cascade from looking good. A cascade
that loses accuracy can always be compared against the trivial policy of sending a
random share of traffic to the expensive model -- no judge, no infrastructure. The
cascade beats that policy down to {0.40:.0%} recall, and loses at {0.20:.0%}, where
random-split buys the same {rows[0.2][0]:.1%} accuracy for {random_split_cost(rows[0.2][0]):.2f}
against the cascade's {rows[0.2][1]:.2f}.

**A cascade whose judge is worse than a coin flip is beaten by a coin flip**, and it
is beaten while costing more to build and more to run. That comparison belongs in
every routing design review, because it is cheap to compute and it is the one thing
that catches a cascade being justified by its cost column alone.""")
```

## 9. Practical Example

The baselines set the range. A cheap model that is right **72%** of the time costs
1.00. An expensive model that is right **91%** of the time costs 20.00. Twenty times
the money buys 19 points of accuracy.

Now watch the cascade as the judge gets worse:

```
  judge recall   judge FPR   accuracy     cost   escalated  vs always-exp
-------------------------------------------------------------------------
          100%          0%      97.5%     6.60       28.0%      saves 67%
           90%          5%      94.6%     6.76       28.8%      saves 66%
           75%         10%      90.5%     6.64       28.2%  loses 0.5 pts
           60%         20%      86.0%     7.24       31.2%  loses 5.0 pts
           40%         30%      80.2%     7.56       32.8% loses 10.8 pts
           20%         45%      74.2%     8.60       38.0% loses 16.8 pts
```

With a perfect judge the cascade is right **97.5%** of the time — **better than the
expensive model alone** — at a cost of **6.60**, or 33% of always using the expensive
model. That is the oracle bonus: keep the cheap model's right answers and escalate
exactly its errors. The "+4% accuracy at the same cost" in {{cite:chen2023frugalgpt}}
is this effect.

Then the accuracy column collapses. At 75% recall the cascade is right **90.5%** of
the time — the whole oracle bonus is gone. At 20% recall it is **74.2%**, barely above
the cheap model it started from. Yet it costs 8.6 times as much as the cheap model.

**The cascade's entire value lives in the judge** ({{eq:cascade-is-a-verifier-bet}}).
Tie false positives to recall at one tenth. Then the cascade first matches the
always-expensive option at **77% recall**, costing 6.42. That is **32%** of the
expensive baseline. Now the design question is one you can actually work on: *can you
build an escalation judge above 77% recall on your own traffic?*

The random-split test catches the failure case:

```
  judge recall  cascade acc  cascade cost  random-split cost       verdict
--------------------------------------------------------------------------
          100%        97.5%          6.60              20.00  cascade wins
           90%        94.6%          6.76              20.00  cascade wins
           75%        90.5%          6.64              19.46  cascade wins
           60%        86.0%          7.24              14.99  cascade wins
           40%        80.2%          7.56               9.25  cascade wins
           20%        74.2%          8.60               3.18   random wins
```

At 20% recall, splitting traffic at random buys the same **74.2%** accuracy for
**3.18**, against the cascade's **8.60**. A cascade whose judge is worse than a coin
flip is beaten by a coin flip. And it costs more to build and more to run.

The second listing turns to caching.

```python {tier=A name=bv2}
"""A semantic cache threshold is an error-cost decision, not a hit-rate decision.

ch:sd-architecture found caching survives at 19% under the three properties. What
survives is the utility; what breaks is the guarantee. A semantic cache restores
some of the utility by serving a stored answer when a NEW query is similar enough
to an old one -- and "similar enough" is a threshold somebody has to pick.

Loosening the threshold raises the hit rate and raises the rate of serving an answer
that was right for a different question. This listing finds where the optimum sits,
and what moves it (eq:cache-threshold-is-an-error-cost-decision).
"""
# Query stream: a similarity distribution against the cache, and the probability
# that a stored answer is still CORRECT for the new query at that similarity.
# (similarity band, share of queries, P(stored answer is right for this query))
BANDS = [
    (0.98, 0.06, 0.99),   # near-duplicate
    (0.94, 0.09, 0.96),
    (0.90, 0.12, 0.88),
    (0.86, 0.14, 0.74),
    (0.82, 0.16, 0.55),
    (0.78, 0.17, 0.34),
    (0.74, 0.26, 0.12),   # merely topical
]
C_MISS = 1.00      # cost of generating a fresh answer
C_HIT = 0.02       # cost of serving from cache
A_FRESH = 0.91     # a freshly generated answer is right this often


def evaluate(threshold, error_cost):
    """Serve from cache when similarity >= threshold. Returns
    (hit rate, mean cost, accuracy, total cost including errors)."""
    hits = 0.0
    right = 0.0
    spend = 0.0
    for sim, share, p_right in BANDS:
        if sim >= threshold:
            hits += share
            right += share * p_right
            spend += share * C_HIT
        else:
            right += share * A_FRESH
            spend += share * C_MISS
    total = spend + (1 - right) * error_cost
    return hits, spend, right, total


print("A semantic cache over a query stream. Loosening the similarity threshold")
print("buys hit rate and sells accuracy.")
print()
print(f"{'similarity band':>17}{'share of queries':>18}"
      f"{'stored answer right':>21}")
print("-" * 56)
for sim, share, p in BANDS:
    print(f"{sim:>17.2f}{share:>18.0%}{p:>21.0%}")

print()
print()
print("Sweeping the threshold. A miss costs %.2f and is right %.0f%% of the time;"
      % (C_MISS, A_FRESH * 100))
print("a hit costs %.2f and is right as often as the band allows." % C_HIT)
print()
print(f"{'threshold':>11}{'hit rate':>11}{'spend':>9}{'accuracy':>11}"
      f"{'vs no cache':>14}")
print("-" * 56)
sweep = {}
for t in (1.01, 0.98, 0.94, 0.90, 0.86, 0.82, 0.78, 0.74):
    hits, spend, acc, _ = evaluate(t, 0.0)
    sweep[t] = (hits, spend, acc)
    label = "no cache" if t > 1.0 else "%.2f" % t
    print(f"{label:>11}{hits:>11.0%}{spend:>9.3f}{acc:>11.1%}"
          f"{acc - A_FRESH:>+14.1%}")

print()
print()
print("Now price the errors. The optimum threshold is wherever total cost --")
print("generation plus the cost of a wrong answer -- is lowest. Three domains,")
print("differing ONLY in what a wrong answer costs.")
print()
DOMAINS = [
    ("suggesting a tag",       2.0),
    ("answering a support Q", 20.0),
    ("quoting a price",      200.0),
]
THRESHOLDS = [1.01, 0.98, 0.94, 0.90, 0.86, 0.82, 0.78, 0.74]
print(f"{'domain':>22}{'error cost':>12}" + "".join(f"{t:>8.2f}" if t <= 1.0
                                                    else f"{'none':>8}"
                                                    for t in THRESHOLDS))
print("-" * 98)
best = {}
for name, ec in DOMAINS:
    totals = {}
    for t in THRESHOLDS:
        totals[t] = evaluate(t, ec)[3]
    b = min(totals, key=lambda k: totals[k])
    best[name] = (b, totals[b], sweep[b][0])
    cells = "".join(f"{totals[t]:>8.2f}" for t in THRESHOLDS)
    print(f"{name:>22}{ec:>12.0f}{cells}")

print()
print(f"{'domain':>22}{'best threshold':>16}{'hit rate there':>16}"
      f"{'total cost':>12}")
print("-" * 66)
for name, ec in DOMAINS:
    b, tot, hr = best[name]
    label = "no cache" if b > 1.0 else "%.2f" % b
    print(f"{name:>22}{label:>16}{hr:>16.0%}{tot:>12.2f}")

print()
print()
print("What the hit-rate-maximising choice costs in each domain -- the mistake of")
print("tuning a cache on its own dashboard.")
print()
LOOSE = 0.74
print(f"{'domain':>22}{'best total':>12}{'loose total':>13}{'penalty':>10}"
      f"{'as multiple':>13}")
print("-" * 70)
pen = {}
for name, ec in DOMAINS:
    b, tot, hr = best[name]
    loose = evaluate(LOOSE, ec)[3]
    pen[name] = (loose - tot, loose / tot)
    print(f"{name:>22}{tot:>12.2f}{loose:>13.2f}{loose - tot:>10.2f}"
          f"{loose / tot:>13.2f}x")

print(f"""
The sweep table is the trade with no error pricing at all, and it looks like an
easy win: at threshold {0.74:.2f} the cache serves {sweep[0.74][0]:.0%} of queries
and spend falls from {sweep[1.01][1]:.3f} to {sweep[0.74][1]:.3f} -- a
{(1 - sweep[0.74][1] / sweep[1.01][1]):.0%} reduction. Any cost dashboard would
call that a success.

The accuracy column is what the cost dashboard does not show. At that same
threshold accuracy is {sweep[0.74][2]:.1%}, against {A_FRESH:.1%} with no cache --
a loss of {(A_FRESH - sweep[0.74][2]) * 100:.1f} points. This is
ch:sd-architecture's semantic failure arriving through the cache: every one of
those is a 200 response containing an answer to a question the user did not ask.

There is a second thing in that column worth pausing on, because it runs the other
way. At threshold {0.94:.2f} accuracy is {sweep[0.94][2]:.1%} -- **above** the
{A_FRESH:.1%} of generating every answer fresh. A near-duplicate's stored answer is
right {0.96:.0%} to {0.99:.0%} of the time, which is better than a fresh sample.

So a tight semantic cache is not a quality compromise made for cost reasons. It is
a quality **improvement** that also happens to cost less, and the mechanism is
ch:sd-architecture's nondeterminism turned around: when the same question is asked
twice, re-sampling is a fresh chance to be wrong, and serving the vetted stored
answer avoids it. The cache is acting as a stability layer.

That only holds while the threshold is tight. It is the interior of the curve that
matters, and both ends are worse than the middle.

Pricing the errors is what makes the decision well-posed, and the result is the
finding. **The optimal threshold is not a property of the cache. It is a property of
what a wrong answer costs** (eq:cache-threshold-is-an-error-cost-decision).

Across three domains that differ in nothing but error cost, the optimum moves from
`{best['suggesting a tag'][0] if best['suggesting a tag'][0] <= 1 else 'no cache'}`
to `{best['quoting a price'][0] if best['quoting a price'][0] <= 1 else 'no cache'}`:

  - suggesting a tag (error costs {2.0:.0f}): best threshold
    {best['suggesting a tag'][0]:.2f}, hit rate {best['suggesting a tag'][2]:.0%}
  - answering a support question (error costs {20.0:.0f}): best threshold
    {best['answering a support Q'][0]:.2f}, hit rate
    {best['answering a support Q'][2]:.0%}
  - quoting a price (error costs {200.0:.0f}): best threshold
    {best['quoting a price'][0]:.2f}, hit rate {best['quoting a price'][2]:.0%}

The same cache, the same query stream, the same similarity model -- and hit rates
{best['suggesting a tag'][2]:.0%}, {best['answering a support Q'][2]:.0%} and
{best['quoting a price'][2]:.0%}. A team that ships one threshold across a product
with all three surfaces has it wrong on at least two of them.

The last table prices that mistake. Tuning for hit rate -- taking the loosest
threshold, which any cache dashboard rewards -- costs
{pen['suggesting a tag'][1]:.2f} times optimal in the cheap-error domain,
{pen['answering a support Q'][1]:.2f} times in the middle one, and
{pen['quoting a price'][1]:.2f} times when a wrong answer costs {200.0:.0f}.

**The penalty for over-caching grows with the thing the cache dashboard cannot
see.** That is the same structural failure as ch:sd-architecture's availability
graph, one layer down: an instrument that is accurate about its own quantity and
silent about the one that decides whether the choice was right.

The practical rule this gives is short. Set the threshold per surface, from the
error cost of that surface, and hold the cache team accountable for total cost
rather than hit rate. A cache reporting {sweep[0.74][0]:.0%} hits is not reporting
good news until someone has priced the {(A_FRESH - sweep[0.74][2]) * 100:.1f} points
it gave up to get there.""")
```

If you sweep the similarity threshold without pricing errors, it looks like an easy
win:

```
  threshold   hit rate    spend   accuracy   vs no cache
--------------------------------------------------------
   no cache         0%    1.000      91.0%         +0.0%
       0.98         6%    0.941      91.5%         +0.5%
       0.94        15%    0.853      91.9%         +0.9%
       0.90        27%    0.735      91.6%         +0.6%
       0.86        41%    0.598      89.2%         -1.8%
       0.82        57%    0.441      83.4%         -7.6%
       0.78        74%    0.275      73.7%        -17.3%
       0.74       100%    0.020      53.2%        -37.8%
```

At threshold 0.74 the cache serves **100%** of queries and spending falls **98%**. Any
cost dashboard calls that a success. But accuracy there is **53.2%**, against 91.0%.
That is a loss of **37.8 points**. Every one of those lost points is a 200 "OK"
response answering a question the user did not ask.

Now look at the top of the column. At threshold 0.94, accuracy is **91.9%** — *above*
the 91.0% you get by generating everything fresh. The stored answer for a near-duplicate
question is right 96% to 99% of the time, better than a fresh sample. **A tight
semantic cache improves quality and also costs less.** It is the nondeterminism from
{{ch:sd-architecture}} turned around: the cache acts as a stability layer
({{eq:tight-cache-is-a-stability-layer}}). In plain words: once you have a checked,
good answer, handing it out again is safer than rolling the dice a second time.

Pricing errors turns this into a well-posed decision. Here are three domains that
differ in **nothing but error cost**:

```
                domain  best threshold  hit rate there  total cost
------------------------------------------------------------------
      suggesting a tag            0.82             57%        0.77
 answering a support Q            0.90             27%        2.42
       quoting a price            0.94             15%       16.99
```

Same cache, same stream of queries, same similarity model. Yet the best hit rates are
**57%**, **27%** and **15%** ({{eq:cache-threshold-is-an-error-cost-decision}}).

```mermaid {#fig:threshold caption="Total cost is a U in the threshold. The minimum moves right as the cost of a wrong answer rises, so each product surface has its own optimum and hit rate is not the objective on any of them."}
flowchart TD
  A["loose threshold<br/>high hit rate"] --> B["spend falls"]
  A --> C["wrong answers rise"]
  D["tight threshold<br/>low hit rate"] --> E["spend rises"]
  D --> F["wrong answers fall"]
  B --> G["total cost"]
  C --> G
  E --> G
  F --> G
  G --> H["minimum moves right<br/>as error cost rises"]
```

Tuning for hit rate — which every cache dashboard rewards — costs **1.24 times** the
optimum in the cheap-error domain. It costs **3.87 times** in the middle domain. It
costs **5.51 times** when a wrong answer costs 200
({{eq:hit-rate-is-not-the-objective}}). The penalty for over-caching grows with
exactly the number the cache dashboard cannot see.

## 10. Production Considerations

Compute $\tau^\star$ before you build a cascade. It is simple arithmetic on four
numbers you either know or can measure cheaply. It tells you whether the judge you can
actually build clears the bar. Teams often build the cascade first and only discover
the bar afterwards.

Measure the judge on its own, using labelled escalation decisions. Report recall and
false positive rate as main metrics, next to cost. If the judge is not measured
separately, the cascade's accuracy is not monitored at all. And
{{eq:semantic-failure-has-no-instrument}} says nothing else will catch the problem.

Run the random-split comparison in every routing review. It is a few lines of
arithmetic. It is the only check that reliably catches a cascade justified by its cost
column alone.

Set cache thresholds per surface, not per system. In most companies the three domains
in {{sec:9-practical-example}} are one product: a tagging feature, a support answer,
and a price quote. Their correct thresholds differ by 12 points of similarity and 42
points of hit rate.

Put everything the answer depended on into the cache key. Permissions and the identity
of retrieved documents matter most. A semantic cache that ignores them is a data leak
that happens to be fast.

Version the cache together with the prompt and the model. A prompt change shifts which
answers are correct. That invalidates stored entries in a way no *TTL* (a fixed
"time to live" before expiry) can express. Entries made under an old prompt are not
stale; they are wrong. The cheapest correct policy is to put a fingerprint of the
prompt and model into the key. Then each deploy naturally splits the cache into a new
section, instead of quietly reusing old answers.

Watch the escalation rate as an operational signal in its own right. It is the one
number that moves when either the traffic or the judge changes. Because it sits right
before spending, it is usually already measured. If the escalation rate rises while
traffic is flat, the cheap model is being asked harder questions. If it falls while
traffic is flat, the judge has usually got worse. That is the more dangerous
direction, and nobody sets an alert for it.

Hold the owners of the cache and of routing responsible for **total cost including
errors**, not for hit rate or spending. This is a control on the organisation, not on
the technology. It decides whether the rest of this chapter gets used at all.

## 11. Common Mistakes

**Treating the cascade as a two-model decision.** It is a system with three parts, and
the third one decides the outcome.

**Tuning the judge for recall alone.** False positives cost money *and* accuracy,
because the expensive model sometimes replaces a right answer with a wrong one.

**Reporting cascade savings without the accuracy column.** Every cascade saves money.
Only some are worth it.

**Tuning a cache on hit rate.** Hit rate measures work avoided, not work done right.

**Shipping one similarity threshold across a whole product.** It is correct on at most
one surface.

**Assuming a cache can only hurt quality.** A tight cache improves quality. Teams that
believe otherwise miss out on the stability benefit.

## 12. Failure Modes

**Judge drift.** As traffic changes, the escalation judge's recall falls, and no error
shows up. The cascade quietly turns into a cheap-model deployment charged at cascade
prices.

**Cache poisoning from incomplete keys.** An entry keyed only on the query embedding
is served across permission boundaries, or after the underlying documents changed.
This gets worse as hit rate rises.

**Threshold drift by dashboard.** The threshold is loosened again and again, each time
justified by a better hit rate. Step by step it walks down the wrong side of the U
shape in {{fig:threshold}}.

**Cascade collapse driven by cost.** Under budget pressure, someone caps the escalation
rate. That has the same effect as lowering $\tau$. Accuracy falls, and nobody recorded
any configuration change.

**The oracle-bonus illusion in evaluation.** Suppose you test a cascade with a judge
that could see the correct labels during evaluation. You reproduce the 97.5% row. Then
you ship a system that performs like the 75% row.

## 13. Alternatives

**A single, smaller model.** No judge, no extra infrastructure, and the accuracy is
what it is. This is the right choice whenever $\tau^\star$ is out of reach.

**Random split.** The judge-free baseline from {{sec:9-practical-example}}. It is what
makes the cascade's value measurable. Sometimes it is also the right answer.

**Predicting difficulty from the input.** Route before generating anything, using
features of the query instead of inspecting an answer. This is cheaper than a judge,
because no cheap-model call is wasted. But it always knows less: it cannot see the
answer, which is where the evidence of difficulty really is.
{{cite:hu2024routerbench}} evaluates this family.

**Exact-match caching only.** You give up the semantic hit rate and every risk that
comes with it. This is reasonable for surfaces with a very high $\lambda$, where
{{sec:6-mathematical-foundation}} shows $\theta^\star \to 1$ anyway.

**Speculative decoding.** The cheap model drafts and the expensive model checks, but
token by token rather than request by request. The key difference is that the check is
**exact** rather than a judgement. So the oracle bonus is guaranteed rather than
bought. It is a different mechanism with the same intuition.

## 14. Evaluation

Always report cascade accuracy and cost together. Either one alone misleads you, in a
predictable direction.

Evaluate the judge on held-out labelled escalations (examples it was not tuned on).
Report $\tau$ and $\phi$ separately. A single "judge accuracy" number hides the
imbalance that drives the economics.

Compare every cascade against its random-split equivalent and publish the comparison.
If the cascade does not beat it, that finding is the result you deliver.

For caches, report total cost including a priced error term, and state the $\lambda$
you used. A cache evaluation without a stated $\lambda$ has not evaluated anything.
{{eq:cache-threshold-is-an-error-cost-decision}} says the answer is undefined until
$\lambda$ is fixed.

Track $r(s)$ — how often stored answers are correct in each similarity band — using
sampled review. The whole cache decision rests on it, and it is the parameter people
most often assume instead of measuring.

## 15. Advanced Concepts

The two-model cascade extends to $n$ tiers with a judge between each pair. The
economics compound in both directions. Each tier's oracle bonus adds up. Each judge's
error rate multiplies. With independent judges of recall $\tau$, the chance that an
error survives $k$ tiers is $(1-\tau)^k$. That argues for more tiers. But the cost of
false positives grows in a straight line with the number of escalations, which argues
for fewer. The best number is usually two or three.

Assuming judge errors and model errors are independent is too hopeful. A judge built
from the same family as the cheap model tends to be confident exactly where the cheap
model is confidently wrong. So $\tau$ measured on *adversarial* cases (hard cases
chosen to trip the system up) is well below $\tau$ measured on average traffic. This is
the correlation from {{eq:agent-errors-correlate}} showing up in the routing layer.

The cache and the cascade affect each other. A cache hit is a request the cascade never
sees. So caching changes how hard the requests reaching the cheap model are — usually
making them *harder*, since the cache absorbs the easy repeated queries. A cascade
tuned before the cache was deployed will have its judge working on unfamiliar traffic
afterwards. Then $\tau^\star$ needs recomputing.

## 16. Connection to Previous Chapters

{{eq:retry-needs-a-verifier}} from {{ch:ag-recovery}} is the backbone of this chapter.
Escalation is a retry with a price tag, and the same verifier requirement controls it.

{{eq:three-properties-break-the-stack}} from {{ch:sd-architecture}} said caching
survives at 19%. {{eq:cache-threshold-is-an-error-cost-decision}} shows what that 19%
looks like when you engineer it properly. {{eq:tight-cache-is-a-stability-layer}}
recovers more than the 19% suggested.

{{eq:semantic-failure-has-no-instrument}} explains why both failure modes here are
silent. Cost dashboards and hit-rate dashboards are accurate and beside the point.

{{eq:model-belongs-interleaved}} decides where each kind of cache goes: ordinary
caching in the deterministic gaps, and semantic caching on the model stages.

## 17. Exercises

1. Compute $\tau^\star$ for $a_c = 0.85$, $a_e = 0.93$, $\gamma = 0.1$. Is a cascade
   easier or harder to justify when the cheap model is already good?

2. Extend the first listing to a three-tier cascade. At what judge recall does the
   third tier stop paying for itself?

3. Work out the $\lambda$ at which the best cache threshold for the listing's bands
   reaches 0.98. What kind of product surface has that error cost?

4. Change the second listing so cache entries expire, making $r(s)$ fall with age. How
   does $\theta^\star$ move?

5. Build the random-split comparison for a routing system you can access. Does it
   clear the bar?

## 18. Interview Questions

1. A team reports that their cascade cut inference cost by 70%. What is the first
   question you ask?

2. Why can a cascade with a perfect judge beat the expensive model on accuracy?

3. Your semantic cache has a 60% hit rate and the team is proud of it. When is that
   bad news?

4. Two product surfaces share a cache. One quotes prices; one suggests tags. What is
   wrong with that architecture?

5. How does putting a cache in front of a cascade change how you should tune the
   cascade?

## 19. Research Questions

1. How good can escalation judges be when built from signals that cost nothing extra
   (*logits* — the model's raw scores — and output structure)? How do they compare with
   signals that cost a second generation?

2. Is there a judge design whose errors are not correlated with the cheap model's
   errors? What does removing that correlation buy in $\tau$ on adversarial traffic?

3. Can $r(s)$ — stored-answer correctness by similarity — be predicted from properties
   of the queries and the corpus, instead of being measured for every deployment?

4. Does the two-or-three-tier optimum still hold when tier costs grow geometrically
   (each tier a multiple of the last) rather than linearly, as they do across current
   model families?

## 20. Chapter Summary

Routing and caching are the two obvious responses to an expensive model. Both are
controlled by a number their dashboards do not show.

A cascade is a bet on a judge ({{eq:cascade-is-a-verifier-bet}}). With a perfect
judge it is right **97.5%** of the time against the expensive model's **91%**, at
**33%** of the cost. It is an ensemble gated by an oracle, not just a cheaper route to
the same answer. At 75% judge recall the whole bonus is gone. At 20% the cascade is
beaten by splitting traffic at random: **8.60** against **3.18** for the same
accuracy. The break-even is **77% recall**, and you can compute it before you build
anything.

A semantic cache's threshold is a decision about error cost
({{eq:cache-threshold-is-an-error-cost-decision}}). Across three domains that differ
only in what a wrong answer costs, the best hit rates are **57%**, **27%** and
**15%**. Tuning for hit rate instead costs **1.24×**, **3.87×** and **5.51×** the
optimum ({{eq:hit-rate-is-not-the-objective}}).

And the surprising one: a **tight** cache raises accuracy to **91.9%**, above fresh
generation's **91.0%**. Serving a checked stored answer avoids a fresh chance to be
wrong ({{eq:tight-cache-is-a-stability-layer}}).

Carry forward: **compute the break-even before building the cascade**, and **set the
cache threshold from the surface's error cost, never from its hit rate**.

## 21. Further Reading

- {{cite:chen2023frugalgpt}} — the cascade result, and the source of the oracle-bonus
  effect measured here.
- {{cite:hu2024routerbench}} — 405,000+ precomputed outcomes; the benchmark that made
  routing policies comparable offline.
- {{cite:kwon2023pagedattention}} — memory management at the serving layer, which sets
  the real cost ratio the routing arithmetic depends on.
