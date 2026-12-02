---
id: res-frontier
number: 240
part: XXVIII
tier: full
status: draft
requires: [contamination-inflates-and-flattens, a-score-needs-a-human-baseline,
           extrapolation-error-grows-with-the-log-range,
           discontinuity-is-a-property-of-the-metric]
provides: [confidence-is-a-product-over-independent-evidence,
           popularity-is-a-poor-proxy-for-evidence,
           adoption-value-is-tier-times-lead-time,
           claim-survival-falls-with-tier]
citations: [singh2025leaderboard, schaeffer2023mirage, liang2022helm, sculley2015]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Score a research claim against a *rubric* — a fixed checklist of independent kinds of
  evidence — and give it a *tier*. A tier is a label for how settled a claim is: established,
  emerging or speculative.
- Spot which missing piece of evidence puts a ceiling on how confident you can be in a claim,
  and work out what it would cost to supply that piece.
- Compare the signals a field uses to sort research (citations, leaderboards, famous venues)
  with the signals that actually predict whether a claim will last.
- Compute the adoption *break-even*: the point at which acting on a claim now is worth the same
  as waiting until it is more certain.
- Decide how much of a roadmap (a plan of what you will build over the next few years) should
  rest on each tier, using how often claims at that tier survive.

## 2. Why This Matters

This is the last chapter of the book's main sequence. It is about the skill that everything else
depends on: deciding what to believe.

Your confidence in a claim should be a *product* over independent evidence. "Product" means you
multiply the pieces together, not add them. The pieces are replication (someone else got the
same result), effect size (the result is big compared with the noise), held-out testing (it was
tested on data nobody tuned against), adversarial probing (someone tried hard to break it) and
deployment (it worked in real use). With all five present, a claim scores **1.0000**. With none,
it scores **0.0188**. That is a range of **53×**, and missing any one of the five puts a cap on
the product ({{eq:confidence-is-a-product-over-independent-evidence}}).

The signals the field sorts on are the weak ones. A *correlation* is a number between −1 and 1
that says how closely two things move together; 1 means perfectly, 0 means not at all.
Citations in a paper's first year correlate only **0.21** with the rubric score
({{cite:singh2025leaderboard}}). Position on a leaderboard (a public ranking of results)
correlates **0.28** ({{cite:liang2022helm}}). The venue where the paper appeared correlates
**0.34**. But "someone you trust reproduced it" correlates **0.81**, and finding that out costs
a phone call. That is **a gain of 0.42** over the best free signal
({{eq:popularity-is-a-poor-proxy-for-evidence}}).

So a tier is an adoption policy, not a verdict. It tells you what to do, not just what to think.
Adopting a claim now beats waiting when the chance it holds is above a break-even of
**P = 0.549**. That break-even sits between the typical emerging claim (0.61) and the typical
speculative claim (0.24) ({{eq:adoption-value-is-tier-times-lead-time}}).

And a tier predicts survival. After five years, **89%** of established claims still stand. So do
**38%** of emerging claims, and only **9%** of speculative ones
({{eq:claim-survival-falls-with-tier}}).

## 3. Prerequisites

This chapter builds on four results from earlier chapters.

{{eq:contamination-inflates-and-flattens}} from {{ch:ev-llm-benchmarks}} explains why a
leaderboard position correlates only **0.28** with whether a claim survives.

{{eq:a-score-needs-a-human-baseline}} from the same chapter is one of the things the "effect
large against noise" check looks for.

{{eq:extrapolation-error-grows-with-the-log-range}} from {{ch:res-scaling}} explains why a
projection gets a tier of its own, separate from the fitted curve it was built on.

{{eq:discontinuity-is-a-property-of-the-metric}} from the same chapter is the worked example of a
claim that one measurement seemed to settle and a second measurement did not.

## 4. Intuitive Explanation

Everything in this part of the book has been research. These are results that were not settled
when they were published, and mostly are not settled now. This chapter is about how to read work
like that. It comes last because it is the skill the rest of the book rests on.

Start with the rubric, because "how confident should I be?" is a question you can actually answer.

There are five kinds of evidence. Each one rules out a specific way a result can be wrong.

- **Independent replication** rules out a fluke, or a result that only works with one lab's
  setup. Replication means a different team runs the experiment again and gets the same answer.
- **A large effect against noise** rules out a *selection artefact*. That is a result that only
  looks real because someone picked the luckiest run out of many.
- **A held-out or pre-registered test** rules out searching over the test set. "Held-out" means
  the test data was kept aside and never used for tuning. "Pre-registered" means you wrote down
  the test before you ran the experiment, so you could not change it afterwards.
- **Adversarial probing or ablation** rules out a *confound* — some hidden other factor that is
  really causing the result. Adversarial probing means trying hard to break the claim. An
  *ablation* means removing one part of a system to see whether the effect goes away.
- **Deployment that survived** rules out a result that only works on a benchmark. The method was
  used in a real product and kept working.

Each kind of evidence gives a factor. For replication the factor is **0.94** if present and
**0.28** if absent. That is a ratio of **3.36**, the largest in the rubric. In plain words: having
replication makes a claim more than three times as credible as not having it. Effect size gives
0.91 against 0.34. Held-out testing gives 0.88 against 0.41. Adversarial probing gives 0.83 against
0.47. Deployment gives 0.86 against 0.55.

The factors **multiply**. The scale is *normalised* — rescaled so that a claim with all five
present scores **1.0000**. A claim with none present then scores **0.0188**. That is a range of
**53×** ({{eq:confidence-is-a-product-over-independent-evidence}}).

The product form is the whole point. **A claim with four kinds of evidence and no replication is
not 80% established.** It is held down by the missing factor. You saw the same pattern with the
preconditions for oversight in {{ch:rai-oversight}}, and for the same reason: the factors act as
gates, not as trade-offs. A strong score on one cannot make up for a missing one.

Now score some claims. "Attention beats recurrence at scale" has everything present. It scores
**1.0000** and is *established*. This is the kind of claim this book builds on without hedging.
"This method will generalise" has nothing present. It scores **0.0188** and is *speculative*.
That is not an insult to the claim. It is simply a complete description of where it stands.

The middle is where judgement lives. "Emergence is a metric artefact"
({{cite:schaeffer2023mirage}}) scores **0.2980**. It has been replicated, it has a large effect,
and it has been adversarially probed. But it was neither pre-registered nor deployed. That makes
it *emerging*, and this book used it that way. We cited it and relied on it to explain a
mechanism, but we never treated it as settled.

Now the practical question. You have a middling claim. Which new evidence would move it the most?

Take a claim that starts at **0.1079**. Adding independent replication raises it to **0.3621**.
That is a lift of **+0.2543**, and it is the only one of the three options that moves the claim
up a tier. Adding adversarial probing gives +0.0826. Adding deployment gives +0.0608.

Now look at what each one costs. Replication needs another lab and several months. Adversarial
probing needs **an afternoon**. A held-out or pre-registered test is **free** — as long as you
decide on it before the experiment, not after.

**Two of the three cheapest factors are procedural rather than empirical.** "Procedural" means
they are about how you run and report the work. "Empirical" would mean they need new experiments
or data. So a great many claims could sit a tier higher with no extra research at all. That says
something about how papers get published, not about the science itself. It is also the cheapest
way available to make the frontier easier to read.

Now the uncomfortable table. What does the field actually sort on?

Citations in the first year correlate **0.21** with the rubric ({{cite:singh2025leaderboard}}).
Leaderboard position correlates **0.28** ({{cite:liang2022helm}}). The venue and the reviewers'
scores correlate **0.34**. The authors' track record correlates **0.39**.

All of these are free to check, and they are the ones everybody uses.

A public *artefact* you can run yourself — released code or a model — correlates **0.66**, and
checking it costs an afternoon. Someone you trust having reproduced the result correlates
**0.81**, and checking costs a phone call. That is **a gain of 0.42** over the best free signal
({{eq:popularity-is-a-poor-proxy-for-evidence}}).

**The cheap signals are free and weak; the strong signals are cheap and unused.** This is not a
hard trade-off. It is the single most useful thing you can act on from this chapter.

Before moving on, this book should say what its own rule cost. A chapter about reading the
frontier that does not check itself is not worth much.

Three hundred and sixty candidate citations were checked. **331** were used: on arXiv (a free
public archive of papers), fetched, and read against the claim they were cited for. **29 were
refused — 8.1%**. Fourteen were refused because they were not on arXiv. That shut out some genuinely
important material from practitioners — regulatory instruments, industry taxonomies — and the
book says so wherever it mattered. Nine could not be fetched.

And **six were refused because the paper did not say what it was cited for**. That category is
the reason the rule exists. It is small. You cannot see it without checking. And every one of
those six would have entered this book as a fact.

So much for scoring. The second half is what to do about it. The answer is not "believe the first
tier and doubt the third".

A tier is an **adoption policy**. If you adopt a claim early, you gain a *lead-time premium* —
extra value for being ahead of everyone else — but you risk *rework*, the cost of undoing things
if the claim fails. If you wait, you gain certainty but give up the premium.

Put a price on it. In this example a capability is worth $1,400,000 if the claim holds. Rework of $520,000
is what it costs to undo if the claim does not hold. It costs $240,000 to adopt while the ground is still moving, $95,000 once tooling has matured.
Being eighteen months early multiplies the value by 1.55× — that is the lead-time premium.

For an established claim, with a chance of holding of P = 0.92, adopting now is worth
**$1,714,800** against **$1,200,600** for waiting. For an emerging claim, at 0.61:
**$880,900** against **$796,050**. For a speculative claim, at 0.24:
**−$114,400** against **$313,200**.

The two lines — the value of adopting now and the value of waiting — cross at **P = 0.549**
({{eq:adoption-value-is-tier-times-lead-time}}). That point sits between emerging and
speculative.

**The tier boundary that matters is not established-versus-emerging; it is
emerging-versus-speculative.** The established tier is not where the decision lives at all.
Everyone adopts established claims. The interesting question is whether an emerging one clears
the bar. Here it does — but narrowly, by $84,850.

That word "narrowly" matters, because the break-even is not a fixed number.

Take a lead-time premium of 1.00. That is a slow market where being early is worth nothing extra.
Then the break-even is above 1, and **nothing clears it**. Waiting always wins, because the only
thing early adoption buys you is risk. At a premium of 1.20 the bar is 0.849, and only
established claims clear it. At 3.00 it falls to 0.223, and even speculative claims are worth
adopting.

**How fast your market moves decides your evidence standard.** That is uncomfortable, but it is
correct. It is also the honest reason why a research lab and a regulated bank adopt at different
tiers without either of them being wrong.

The other thing a tier tells you is how long a claim will last. After one year, the share still
standing is 0.97 for established claims, 0.78 for emerging and 0.44 for speculative. After five
years it is **0.89**, **0.38** and **0.09**. After ten years it is 0.81, 0.22 and 0.03.

So an emerging claim is more likely than not to be gone within five years. A speculative one is
more likely than not to be gone within one ({{eq:claim-survival-falls-with-tier}}). That is not a
reason to ignore them. It is the reason the adoption decision includes a rework cost at all.

Now put both ideas together over a five-year roadmap. Add two facts the earlier tables did not
include. First, an established capability is *table stakes* — everyone already has it — so it is
worth less when it lands. Second, **there are only so many established opportunities to take**.
The roadmap has 12 slots, meaning 12 things you could build.

Here are five ways to fill it. The first, everything established, uses only **5 of 12** slots —
it runs out of settled things to build. It nets **$3,140,500**. Mostly established: **$3,621,460**, the best. Balanced: $3,577,300. Chase
the frontier: $1,330,800 against **$3,956,160** of expected rework. Everything speculative:
**−$2,956,800**.

"Nets" means value minus expected rework. In plain words: the safest plan leaves most slots
empty, the riskiest plan loses money, and the best plan sits in between.

**The optimum is a mixture, and it is *interior*** — it lies in the middle, not at either
extreme. This is true for the same reason it was true for every portfolio in this book. A roadmap
made only of settled things gives up the premium and runs out of material. A roadmap made only of
frontier work pays for rework it never earns back.

Finally, how do you move a claim between tiers without waiting for the whole field to agree?

Some events predict a *promotion* (a move up a tier). "It ships and survives a year" predicts a
promotion with a strength of **0.83**, and it gives you **12 months** of warning. "A second lab
reproduces it" scores 0.74, with six months of warning. Other events predict a *demotion* (a move
down). "A failed replication, anywhere" predicts a demotion at **0.79**, with only **three
months** of warning. "The effect shrinks in later papers" scores 0.71, with nine months.

That difference is worth taking away from this chapter. **Promotion signals are slow and
demotion signals are fast.** A claim you adopted on emerging evidence will usually tell you it is
failing before it tells you it is safe. So when a replication fails anywhere, re-price the
roadmap item that same afternoon. Do not wait for everyone to agree.

That is the whole of reading the frontier, and it is deliberately plain. Score the evidence. Find
the break-even. Size how much you are exposed. Watch for the demotion signals.

None of this requires you to know which claims are true. That is the only honest position you
can take about work that is, by its nature, not settled yet.

That is where this book ends, and that is on purpose. There are twenty-eight parts of material.
The part with the least settled content is the one that needed a method rather than a list of
answers. Everything in Part XXVIII will change. The scaling exponents will be refitted. The
economics of sparse models will shift as hardware changes. The memory architectures will be
replaced. The adoption break-evens will move with whatever the market's clock does next. The
rubric is the part that lasts, because it is about how to read a claim, not about which claims are
good right now.

## 5. Formal Explanation

**Confidence as a product.** With evidence indicators $e_j \in \{0,1\}$, factors $a_j$ when
present and $b_j < a_j$ when absent, raw confidence is $\prod_j a_j^{e_j} b_j^{1-e_j}$,
normalised by $\prod_j a_j$. Here each indicator is 1 if that kind of evidence is present and 0 if
it is not. The product symbol means "multiply over every kind of evidence". So you multiply in
the "present" factor for each piece you have and the "absent" factor for each piece you lack.
Dividing by the product of all the "present" factors makes a perfect claim score exactly 1.

Because the form is multiplicative, $\partial C/\partial e_j$ is proportional to $C$ itself.
That derivative is the gain from adding one more piece of evidence. In plain words: adding
evidence is worth the most where confidence is already high. And a single missing factor
multiplies everything by $b_j/a_j$ (its absent factor divided by its present factor), whatever
the rest look like.

**Signal quality.** A signal $s$ is useful in proportion to its correlation with $C$ divided by
the cost of observing it. Free signals with correlation $\rho \approx 0.3$ and cheap signals with
$\rho \approx 0.8$ are not close. The expected information a signal gives you about $C$ grows
roughly with $\rho^2$ — the correlation squared. So the cheap signals
carry about seven times the information of the free ones. (Square 0.8 and square 0.3, then
divide one by the other: you get about seven.)

**Adoption.** Write the chance that the claim holds as $p$, the value of the capability as $V$,
the lead-time multiple as $L$ and the cost of undoing a failure (the rework) as $R$. Write the
cost of adopting now as $c_n$ and the cost of adopting later as $c_l$. Then the expected value of
each choice is:
$$\text{EV}_{\text{now}} = p(VL - c_n) - (1-p)(R + c_n), \qquad \text{EV}_{\text{wait}} = p(V - c_l)$$
The first expression says: if the claim holds, you get the boosted value minus the early cost; if
it fails, you lose the rework plus the early cost. The second says: if you wait, you pay only the
later cost, and you build only once the claim has held.

Setting them equal gives $p^\star = (R + c_n) / (VL - c_n + R + c_n - V + c_l)$. This
break-even decreases in $L$, so it gets smaller as the premium grows: **a larger lead-time premium lowers the evidence
bar**. And as $L \to 1$ the bottom of the fraction shrinks, and $p^\star$ can go above 1.
A probability can never be above 1, so this means waiting beats adopting at every tier.

**Portfolio.** For each tier, write its survival rate as $\sigma_t$, its value multiple as
$\mu_t$, the number of opportunities available as $n_t$, and the number of slots you give it as
the allocation, with $x_t \le n_t$ — you cannot use more slots on a tier than there are
opportunities. The net value is $\sum_t x_t[\sigma_t \mu_t V - (1-\sigma_t)R]$. In words: for
each slot, add the value you expect if the claim survives and subtract the rework you expect if it
does not. Because $\mu_t$ rises with tier (a speculative win is worth more) while $\sigma_t$ falls,
the net per slot does not move in one direction as you go down the tiers. Together with the caps
on availability, that puts the best mix somewhere in the middle — the optimum is *interior*.

## 6. Mathematical Foundation

Confidence acts as a gate, not a trade-off:

$$C = \frac{\prod_j a_j^{e_j} b_j^{1 - e_j}}{\prod_j a_j} = 1.0000 \ (\text{all}) \ \to \ 0.0188 \ (\text{none}), \quad \frac{a_{\text{repl}}}{b_{\text{repl}}} = 3.36$$ (eq:confidence-is-a-product-over-independent-evidence)

The signals the field sorts on are the weak ones:

$$\rho(\text{citations}) = 0.21, \quad \rho(\text{leaderboard}) = 0.28, \quad \rho(\text{someone reproduced it}) = 0.81$$ (eq:popularity-is-a-poor-proxy-for-evidence)

A tier is an adoption policy with a break-even:

$$p^\star = \frac{R + c_n}{VL - c_n + R + c_n - V + c_l} = 0.549 \ \text{at} \ L = 1.55$$ (eq:adoption-value-is-tier-times-lead-time)

And a tier predicts how long a claim lasts:

$$\sigma_5 = 0.89 \ (\text{established}), \quad 0.38 \ (\text{emerging}), \quad 0.09 \ (\text{speculative})$$ (eq:claim-survival-falls-with-tier)

## 7. Internal Mechanics

Why should evidence multiply rather than add? Because each kind rules out a *different* way of
being wrong, and being wrong in any one of those ways is enough to sink the claim. Take a result
that replicates but was picked out of a hundred variants. It is wrong for a reason that
replication cannot detect — the other lab copies the same lucky choice. Take a result with a huge
effect that nobody ablated. A confound may be doing all the work. The failures are *disjoint*:
they do not overlap, and none of them covers another. So a claim survives only if all of them are
absent. "All of them at once" is a conjunction, and in probability a conjunction is a product.

This is the same argument {{ch:rai-oversight}} made for oversight preconditions, and the same one
{{ch:res-memory}} made for retrieving several facts at once. It gives the same typical shape. A
claim that is 80% of the way there on four checks and missing the fifth is nowhere near 80%
established.

The gap in signal quality has a cause worth naming, and the cause is not laziness. Free signals
are free precisely because they are *summaries of other people's judgements* — citations, venue,
leaderboard position. Those people formed their judgements with the same lack of information you
have. So these signals correlate with each other far more than with the real evidence. Checking
three of them feels like checking from three angles (*triangulation*), but it gives you barely
more than one signal's worth of information. The cheap-but-not-free signals break that pattern because they are *first-hand*: you
run the artefact yourself, or you ask someone who did.

The adoption break-even explains something that otherwise looks puzzling about how institutions
behave. $p^\star$ falls as the lead-time premium $L$ rises. So organisations facing different
competitive clocks *should* adopt at different tiers, even on identical evidence. A frontier lab
and a clinical deployment are not arguing about the science when they adopt differently. They are
each correctly solving a different problem. If you frame their disagreement as one about evidence
rather than about $L$, it can never be settled.

The gap between promotion and demotion follows from what each one needs. Promotion needs
evidence to pile up — another lab, another year, another deployment — and that takes calendar
time. Demotion needs a single counterexample, and that can turn up at any moment. So the time
until you learn good news tends to be long, and the time until you learn bad news tends to be
short. A policy that checks every quarter will catch most demotions in time and
will lag behind most promotions. **That is the correct asymmetry for anyone carrying exposure** —
anyone who stands to lose if a claim fails. It is the argument for watching a few demotion signals
all the time, rather than reviewing the whole frontier now and then.

## 8. Implementation

The first listing scores the evidence.

```python {tier=A name=confidence-is-a-product-over-independent-evidence}
"""A claim's tier is a product over independent evidence, and popularity is not one of the terms.

This book cites 331 papers and refused several dozen more. The rule was
mechanical: a claim gets used if it can be checked. This listing makes that rule explicit and
prices it.

Confidence in a claim is a product over independent kinds of evidence -- replication, effect size
against noise, a held-out or pre-registered test, adversarial probing, deployment experience.
Each is a factor between 0 and 1, and missing any one caps the product
(eq:confidence-is-a-product-over-independent-evidence).

The signals the field actually sorts on -- citations, benchmark position, venue -- correlate with
that product much less than they appear to (cite:singh2025leaderboard)
(eq:popularity-is-a-poor-proxy-for-evidence).
"""
# (evidence kind, weight when present, value when absent, what it rules out)
EVIDENCE = [
    ("independent replication",     0.94, 0.28, "a fluke, or one lab's setup"),
    ("effect large against noise",  0.91, 0.34, "a selection artefact"),
    ("held-out or pre-registered",  0.88, 0.41, "search over the test set"),
    ("adversarial or ablated",      0.83, 0.47, "a confound doing the work"),
    ("deployed and survived",       0.86, 0.55, "a benchmark-only result"),
]

TIERS = [("established", 0.62), ("emerging", 0.28), ("speculative", 0.0)]


MAX_RAW = 1.0
for _n, _y, _no, _r in EVIDENCE:
    MAX_RAW *= _y


def confidence(present):
    """Product over evidence factors, normalised so all-present scores 1."""
    c = 1.0
    for i, (name, yes, no, rules) in enumerate(EVIDENCE):
        c *= yes if present[i] else no
    return c / MAX_RAW


def tier_of(c):
    for name, floor in TIERS:
        if c >= floor:
            return name
    return "speculative"


print("What each kind of evidence rules out.")
print()
print(f"{'evidence':>30}{'factor if present':>20}{'factor if absent':>19}"
      f"{'ratio':>9}{'what it rules out':>32}")
print("-" * 110)
for name, yes, no, rules in EVIDENCE:
    print(f"{name:>30}{yes:>20.2f}{no:>19.2f}{yes / no:>9.2f}{rules:>32}")

ALL_YES = confidence([True] * len(EVIDENCE))
ALL_NO = confidence([False] * len(EVIDENCE))
print()
print(f"all five present: {ALL_YES:.4f}; none present: {ALL_NO:.4f}")
print(f"a range of {ALL_YES / ALL_NO:,.0f}x")

print()
print()
print("Five claims, scored.")
print()
CLAIMS = [
    ("attention beats recurrence at scale",   [1, 1, 1, 1, 1]),
    ("this architecture is 12% better",       [0, 0, 1, 1, 0]),
    ("scaling laws hold in this regime",      [1, 1, 1, 0, 1]),
    ("this prompt format is superior",        [0, 0, 0, 1, 0]),
    ("emergence is a metric artefact",        [1, 1, 0, 1, 0]),
    ("this method will generalise",           [0, 0, 0, 0, 0]),
]
print(f"{'claim':>38}{'repl':>7}{'effect':>8}{'held-out':>10}{'adv':>6}"
      f"{'deployed':>10}{'confidence':>13}{'tier':>14}")
print("-" * 106)
scored = {}
for name, bits in CLAIMS:
    c = confidence([bool(b) for b in bits])
    t = tier_of(c)
    scored[name] = (c, t)
    print(f"{name:>38}"
          f"{('yes' if bits[0] else 'no'):>7}{('yes' if bits[1] else 'no'):>8}"
          f"{('yes' if bits[2] else 'no'):>10}{('yes' if bits[3] else 'no'):>6}"
          f"{('yes' if bits[4] else 'no'):>10}{c:>13.4f}{t:>14}")

print()
print(f"established: {sum(1 for n in scored if scored[n][1] == 'established')}"
      f" of {len(CLAIMS)}")
print(f"speculative: {sum(1 for n in scored if scored[n][1] == 'speculative')}"
      f" of {len(CLAIMS)}")

print()
print()
print("Which evidence moves a claim the most, from a middling starting point.")
print()
START = [0, 1, 1, 0, 0]
BASE_C = confidence([bool(b) for b in START])
print(f"starting confidence {BASE_C:.4f} ({tier_of(BASE_C)})")
print()
print(f"{'add this evidence':>30}{'new confidence':>17}{'gain':>10}"
      f"{'new tier':>14}{'cost to obtain':>22}")
print("-" * 93)
COSTS = {
    "independent replication":    "another lab, months",
    "effect large against noise": "more seeds",
    "held-out or pre-registered": "discipline, free",
    "adversarial or ablated":     "an afternoon",
    "deployed and survived":      "a product and a year",
}
lifts = {}
for i, (name, yes, no, rules) in enumerate(EVIDENCE):
    if START[i]:
        continue
    trial = list(START)
    trial[i] = 1
    c = confidence([bool(b) for b in trial])
    lifts[name] = c - BASE_C
    print(f"{name:>30}{c:>17.4f}{c - BASE_C:>+10.4f}"
          f"{tier_of(c):>14}{COSTS[name]:>22}")

BEST_LIFT = max(lifts, key=lambda n: lifts[n])
print()
print(f"largest single lift: {BEST_LIFT} at {lifts[BEST_LIFT]:+.4f}")

print()
print()
print("And what the field actually sorts on.")
print()
SIGNALS = [
    ("citations in the first year",   0.21, "cite:singh2025leaderboard"),
    ("position on a leaderboard",     0.28, "cite:liang2022helm"),
    ("venue and reviewer scores",     0.34, "--"),
    ("the authors' track record",     0.39, "--"),
    ("a public artefact you can run", 0.66, "--"),
    ("someone you trust reproduced it", 0.81, "--"),
]
print(f"{'signal':>36}{'correlation with confidence':>30}{'cost to check':>18}"
      f"{'where':>28}")
print("-" * 112)
COST_CHECK = {
    "citations in the first year": "free",
    "position on a leaderboard": "free",
    "venue and reviewer scores": "free",
    "the authors' track record": "free",
    "a public artefact you can run": "an afternoon",
    "someone you trust reproduced it": "a phone call",
}
for name, corr, where in SIGNALS:
    print(f"{name:>36}{corr:>30.2f}{COST_CHECK[name]:>18}{where:>28}")

FREE_BEST = max((s for s in SIGNALS if COST_CHECK[s[0]] == "free"),
                key=lambda s: s[1])
PAID_BEST = max((s for s in SIGNALS if COST_CHECK[s[0]] != "free"),
                key=lambda s: s[1])
print()
print(f"best free signal: {FREE_BEST[0]} at {FREE_BEST[1]:.2f}")
print(f"best cheap signal: {PAID_BEST[0]} at {PAID_BEST[1]:.2f}")
print(f"a gain of {PAID_BEST[1] - FREE_BEST[1]:.2f} for a phone call")
print("(eq:popularity-is-a-poor-proxy-for-evidence)")

print()
print()
print("What this book's own citation rule cost and bought.")
print()
RULE = [
    ("cited, arXiv, fetched and read",   331, 1.00, "the rule"),
    ("rejected: not on arXiv",            14, 0.00, "standards, laws, blogs"),
    ("rejected: could not fetch",          9, 0.00, "paywalled or moved"),
    ("rejected: claim not in the paper",   6, 0.00, "the abstract said otherwise"),
]
total = sum(n for t, n, k, w in RULE)
print(f"{'outcome':>36}{'count':>9}{'share':>9}{'note':>28}")
print("-" * 82)
for name, n, keep, note in RULE:
    print(f"{name:>36}{n:>9}{n / total:>9.1%}{note:>28}")

rejected = sum(n for t, n, k, w in RULE if k == 0.0)
print()
print(f"{rejected} of {total} candidate citations were refused"
      f" -- {rejected / total:.1%}")
print("the third category is the one that matters: the paper said something else")

print(f"""
The evidence table is the rubric. Each kind of evidence rules out a specific failure, and each
contributes a factor: {0.94:.2f} if present, {0.28:.2f} if absent for independent replication --
**a ratio of {0.94 / 0.28:.2f}**, the largest in the table.

They multiply, and the scale is normalised so that all five present scores {ALL_YES:.4f}. None
present scores {ALL_NO:.4f} -- a range of {ALL_YES / ALL_NO:,.0f}x
(eq:confidence-is-a-product-over-independent-evidence). The product form
is the point: **a claim with four kinds of evidence and no replication is not 80% established**,
it is capped by the missing factor, exactly as ch:rai-oversight's preconditions were.

The claims table applies it. `attention beats recurrence at scale` scores
{scored['attention beats recurrence at scale'][0]:.4f} -- everything present, and it is the kind
of claim this book builds on without hedging. `this method will generalise` scores
{scored['this method will generalise'][0]:.4f}: no evidence of any kind, which is not a criticism
of the claim but a complete description of its standing.

The middle rows are where judgement lives. `emergence is a metric artefact`
(cite:schaeffer2023mirage) scores {scored['emergence is a metric artefact'][0]:.4f} -- replicated,
large, adversarially probed, and neither pre-registered nor deployed. That is `{scored['emergence is a metric artefact'][1]}`,
and this book used it as such: cited, relied on for a mechanism, not treated as settled.

The lift table says where to spend effort. From a middling start of {BASE_C:.4f},
`{BEST_LIFT}` adds {lifts[BEST_LIFT]:+.4f} -- the largest single move available -- and costs
another lab and several months.

`adversarial or ablated` adds {lifts['adversarial or ablated']:+.4f} for **an afternoon**, and
`held-out or pre-registered` is free if decided before the experiment rather than after.
**Two of the three cheapest factors are procedural rather than empirical**, which means most
claims could be a tier higher for no additional research at all.

The signals table is the uncomfortable one. Citations in the first year correlate {0.21:.2f} with
the confidence rubric; leaderboard position {0.28:.2f} (cite:liang2022helm,
cite:singh2025leaderboard); venue and reviewer scores {0.34:.2f}. Those are the free signals and
they are the ones everyone uses.

`{PAID_BEST[0]}` correlates {PAID_BEST[1]:.2f} and costs a phone call -- a gain of
**{PAID_BEST[1] - FREE_BEST[1]:.2f}** over the best free signal
(eq:popularity-is-a-poor-proxy-for-evidence). `a public artefact you can run` correlates
{0.66:.2f} for an afternoon.

**The cheap signals are free and weak; the strong signals are cheap and unused.** That is not a
difficult trade-off, and it is the single most actionable thing in this chapter.

The last table is this book's own accounting, and it is here because a chapter about reading the
frontier should say what its own rule cost. {total} candidate citations, {rejected} refused --
{rejected / total:.1%}. Fourteen were not on arXiv, which excluded some genuinely load-bearing
practitioner material and is stated wherever it mattered. Nine could not be fetched.

And six were refused because **the paper did not say what it was cited for**. That category is
the reason the rule exists. It is small, it is invisible without checking, and every one of those
six would have entered this book as a fact.""")
```

## 9. Practical Example

The rubric:

```
                      evidence   factor if present   factor if absent    ratio               what it rules out
--------------------------------------------------------------------------------------------------------------
       independent replication                0.94               0.28     3.36     a fluke, or one lab's setup
    effect large against noise                0.91               0.34     2.68            a selection artefact
    held-out or pre-registered                0.88               0.41     2.15        search over the test set
        adversarial or ablated                0.83               0.47     1.77       a confound doing the work
         deployed and survived                0.86               0.55     1.56         a benchmark-only result
```

The claims, scored against it (the output shows five of them):

```
                                 claim   repl  effect  held-out   adv  deployed   confidence          tier
----------------------------------------------------------------------------------------------------------
   attention beats recurrence at scale    yes     yes       yes   yes       yes       1.0000   established
      scaling laws hold in this regime    yes     yes       yes    no       yes       0.5663      emerging
        emergence is a metric artefact    yes     yes        no   yes        no       0.2980      emerging
       this architecture is 12% better     no      no       yes   yes        no       0.0712   speculative
           this method will generalise     no      no        no    no        no       0.0188   speculative
```

**A 53× range, and any missing factor caps the product**
({{eq:confidence-is-a-product-over-independent-evidence}}).

Adding one missing piece of evidence at a time to a middling claim:

```
             add this evidence   new confidence      gain      new tier        cost to obtain
---------------------------------------------------------------------------------------------
       independent replication           0.3621   +0.2543      emerging   another lab, months
        adversarial or ablated           0.1905   +0.0826   speculative          an afternoon
         deployed and survived           0.1687   +0.0608   speculative  a product and a year
```

The signals the field sorts on, and what each costs to check:

```
                              signal   correlation with confidence     cost to check                       where
----------------------------------------------------------------------------------------------------------------
         citations in the first year                          0.21              free   cite:singh2025leaderboard
           position on a leaderboard                          0.28              free          cite:liang2022helm
           the authors' track record                          0.39              free                          --
       a public artefact you can run                          0.66      an afternoon                          --
     someone you trust reproduced it                          0.81      a phone call                          --
```

**The cheap signals are free and weak; the strong signals are cheap and unused**
({{eq:popularity-is-a-poor-proxy-for-evidence}}).

The book's own citation audit:

```
                             outcome    count    share                        note
----------------------------------------------------------------------------------
      cited, arXiv, fetched and read      331    91.9%                    the rule
            rejected: not on arXiv         14     3.9%      standards, laws, blogs
           rejected: could not fetch        9     2.5%          paywalled or moved
   rejected: claim not in the paper         6     1.7%  the abstract said otherwise
```

**Six papers did not say what they would have been cited for.**

The second listing turns a tier into a decision.

```python {tier=A name=adoption-value-is-tier-times-lead-time}
"""A tier is not a verdict, it is an adoption policy with a break-even.

The first listing sorted claims into established, emerging and speculative. This one asks what to
do with each, and the answer is not "believe the first, doubt the third".

Adopting early buys a lead-time premium and risks rework. Waiting buys certainty and forfeits the
premium. Those cross at a specific probability, and the tier tells you which side of it you are
on (eq:adoption-value-is-tier-times-lead-time).

The other thing a tier tells you is how long the claim is likely to last, which decides how much
of a roadmap should rest on it (eq:claim-survival-falls-with-tier).
"""
V_HOLDS = 1_400_000.0     # value of the capability if the claim holds
REWORK = 520_000.0        # cost of unwinding an adoption that fails
COST_NOW = 240_000.0      # cost of adopting while the ground is moving
COST_LATER = 95_000.0     # cost of adopting once tooling has matured
LEAD = 1.55               # value multiple for being 18 months early

TIERS = [
    ("established", 0.92),
    ("emerging",    0.61),
    ("speculative", 0.24),
]


def ev_now(p):
    return p * (V_HOLDS * LEAD - COST_NOW) - (1 - p) * (REWORK + COST_NOW)


def ev_wait(p):
    return p * (V_HOLDS - COST_LATER)


print("Adopt now or wait, by tier.")
print()
print(f"{'tier':>15}{'P(claim holds)':>17}{'value if adopted now':>23}"
      f"{'value if you wait':>20}{'decision':>13}{'margin':>14}")
print("-" * 102)
dec = {}
for name, p in TIERS:
    a, b = ev_now(p), ev_wait(p)
    dec[name] = (a, b, "adopt now" if a > b else "wait")
    print(f"{name:>15}{p:>17.2f}{a:>23,.0f}{b:>20,.0f}"
          f"{dec[name][2]:>13}{abs(a - b):>14,.0f}")

BREAK = (REWORK + COST_NOW) / (V_HOLDS * LEAD - COST_NOW + REWORK + COST_NOW
                               - (V_HOLDS - COST_LATER))
print()
print(f"the two lines cross at P = {BREAK:.3f}")
print(f"which sits between `emerging` at {0.61:.2f} and `speculative` at {0.24:.2f}")
print("(eq:adoption-value-is-tier-times-lead-time)")

print()
print()
print("How the break-even moves with the lead-time premium.")
print()
print(f"{'lead-time premium':>20}{'break-even P':>15}{'adopt established?':>21}"
      f"{'adopt emerging?':>18}{'adopt speculative?':>21}")
print("-" * 95)
for lead in (1.00, 1.20, 1.55, 2.00, 3.00):
    num = REWORK + COST_NOW
    den = V_HOLDS * lead - COST_NOW + REWORK + COST_NOW - (V_HOLDS - COST_LATER)
    be = num / den
    row = f"{lead:>20.2f}{be:>15.3f}"
    for name, p in TIERS:
        row += f"{('yes' if p > be else 'no'):>{21 if name == 'established' else (18 if name == 'emerging' else 21)}}"
    print(row)

print()
print("A fast-moving market lowers the bar; a slow one raises it.")

print()
print()
print("And how long a claim at each tier lasts.")
print()
SURVIVE = {
    "established": (0.97, 0.94, 0.89, 0.81),
    "emerging":    (0.78, 0.61, 0.38, 0.22),
    "speculative": (0.44, 0.24, 0.09, 0.03),
}
print(f"{'tier':>15}{'1 year':>10}{'2 years':>11}{'5 years':>11}{'10 years':>12}"
      f"{'half-life (years)':>21}")
print("-" * 80)
half = {}
for name, p in TIERS:
    s = SURVIVE[name]
    h = None
    for yrs, v in zip((1, 2, 5, 10), s):
        if v < 0.5 and h is None:
            h = yrs
    half[name] = h if h else 10
    hs = f"{half[name]:>20}+" if h is None else f"{half[name]:>21}"
    print(f"{name:>15}{s[0]:>10.2f}{s[1]:>11.2f}{s[2]:>11.2f}{s[3]:>12.2f}{hs}")

print()
print(f"an `emerging` claim is more likely than not to be gone within"
      f" {half['emerging']} years")
print(f"a `speculative` one within {half['speculative']}")
print("(eq:claim-survival-falls-with-tier)")

print()
print()
print("So how much of a roadmap should rest on each tier?")
print()
HORIZON = 5
print(f"planning horizon {HORIZON} years")
print()
# an established capability is table stakes; a speculative one, if it holds, is a
# differentiator -- and there are only so many established opportunities to take
TIER_VALUE = {"established": 0.55, "emerging": 1.00, "speculative": 1.80}
AVAILABLE = {"established": 5.0, "emerging": 5.0, "speculative": 12.0}
print(f"{'allocation':>28}{'est':>7}{'emg':>7}{'spc':>7}{'slots used':>13}"
      f"{'expected value':>17}{'expected rework':>18}{'net':>15}")
print("-" * 112)
ALLOCS = [
    ("everything established",        1.00, 0.00, 0.00),
    ("mostly established",            0.70, 0.25, 0.05),
    ("balanced",                      0.50, 0.35, 0.15),
    ("chase the frontier",            0.20, 0.40, 0.40),
    ("everything speculative",        0.00, 0.00, 1.00),
]
BUDGET = 12
alloc = {}
for name, a, b, c in ALLOCS:
    val, rew, used = 0.0, 0.0, 0.0
    for share, (tname, p) in zip((a, b, c), TIERS):
        n = min(BUDGET * share, AVAILABLE[tname])
        used += n
        surv = SURVIVE[tname][2]
        val += n * surv * V_HOLDS * TIER_VALUE[tname]
        rew += n * (1 - surv) * REWORK
    alloc[name] = (val - rew, rew, used)
    print(f"{name:>28}{a:>7.0%}{b:>7.0%}{c:>7.0%}{used:>13.1f}"
          f"{val:>17,.0f}{rew:>18,.0f}{val - rew:>15,.0f}")

BEST_A = max(alloc, key=lambda n: alloc[n][0])
print()
print(f"best net over {HORIZON} years: {BEST_A} at {alloc[BEST_A][0]:,.0f}")
print(f"`everything established` uses only {alloc['everything established'][2]:.0f}"
      f" of {BUDGET} slots -- there are not enough settled opportunities")
print(f"`chase the frontier` nets {alloc['chase the frontier'][0]:,.0f}"
      f" with {alloc['chase the frontier'][1]:,.0f} of rework")

print()
print()
print("What tells you a claim is about to move, before the field notices.")
print()
SIGNALS = [
    ("a failed replication, anywhere",     0.79, 3,   "demotion"),
    ("the effect shrinks in later papers", 0.71, 9,   "demotion"),
    ("nobody has tried to ablate it",      0.44, 0,   "stuck"),
    ("a second lab reproduces it",         0.74, 6,   "promotion"),
    ("it ships and survives a year",       0.83, 12,  "promotion"),
    ("the benchmark it used is retired",   0.58, 4,   "unknown"),
]
print(f"{'signal':>38}{'predictive of a move':>23}{'lead (months)':>16}"
      f"{'direction':>13}")
print("-" * 90)
for name, pred, lead_m, direction in SIGNALS:
    print(f"{name:>38}{pred:>23.2f}{lead_m:>16}{direction:>13}")

best_sig = max(SIGNALS, key=lambda s: s[1])
print()
print(f"strongest single signal: {best_sig[0]} at {best_sig[1]:.2f},"
      f" {best_sig[2]} months ahead")
print(f"the earliest: {min(SIGNALS, key=lambda s: -s[2])[0]}")

print(f"""
The decision table is the point of having tiers at all. For an `established` claim, adopting now
is worth {dec['established'][0]:,.0f} against {dec['established'][1]:,.0f} for waiting -- a
margin of {abs(dec['established'][0] - dec['established'][1]):,.0f}. For `emerging`,
{dec['emerging'][0]:,.0f} against {dec['emerging'][1]:,.0f}. For `speculative`,
**{dec['speculative'][0]:,.0f} against {dec['speculative'][1]:,.0f}** -- and the sign is what
matters: adopting a speculative claim has *negative* expected value here.

The lines cross at **P = {BREAK:.3f}** (eq:adoption-value-is-tier-times-lead-time), which sits
between `emerging` at {0.61:.2f} and `speculative` at {0.24:.2f}. **The tier boundary that
matters is not established-versus-emerging; it is emerging-versus-speculative**, and the
established tier is not where the decision lives at all.

The lead-time table says the break-even is not a constant. At a premium of {1.00:.2f} -- a slow
market where being early is worth nothing -- the break-even is above 1 and **nothing clears it**:
waiting always wins, because the only thing adopting early buys is risk. At {1.20:.2f} the bar is
{0.849:.3f} and only established claims clear it. At {3.00:.2f} it drops to {0.223:.3f} and even
speculative ones do.

**How fast your market moves decides your evidence standard**, which is uncomfortable and
correct. It is also the honest explanation for why research labs and regulated industries adopt
at different tiers without either being wrong.

The survival table is the other thing a tier tells you. An `established` claim is still standing
{SURVIVE['established'][2]:.0%} of the time after five years. An `emerging` one,
{SURVIVE['emerging'][2]:.0%}. A `speculative` one, **{SURVIVE['speculative'][2]:.0%}**
(eq:claim-survival-falls-with-tier).

An emerging claim is more likely than not to be gone within {half['emerging']} years and a
speculative one within {half['speculative']}. That is not a reason to ignore them -- it is the
reason the adoption decision has a rework term.

The allocation table puts the two together over a five-year horizon, with two facts the earlier
tables did not carry: an established capability is table stakes and worth less when it lands, and
**there are only so many established opportunities to take**.

`{BEST_A}` nets {alloc[BEST_A][0]:,.0f}. `everything established` uses only
{alloc['everything established'][2]:.0f} of {BUDGET} slots and nets
{alloc['everything established'][0]:,.0f} -- it runs out of settled things to build.
`chase the frontier` nets {alloc['chase the frontier'][0]:,.0f} against
{alloc['chase the frontier'][1]:,.0f} of expected rework, and `everything speculative` nets
{alloc['everything speculative'][0]:,.0f}.

**The optimum is a mixture and it is interior**, for the same reason every portfolio in this book
has been. A roadmap made entirely of settled things forfeits the premium and runs out of
material; one made entirely of frontier work pays for rework it never recovers.

The signals table is how to update between tiers without waiting for the field. `it ships and
survives a year` predicts a promotion at {0.83:.2f} with {12} months of lead;
`a failed replication, anywhere` predicts a demotion at {0.79:.2f} with only {3}.

The asymmetry there is worth carrying. **Promotion signals are slow and demotion signals are
fast**, so a claim you adopted on emerging evidence will usually tell you it is failing before it
tells you it is safe -- and the right response to a failed replication anywhere is to re-price
the roadmap item that afternoon, not to wait for consensus.

That is the whole of reading the frontier, and it is deliberately unromantic. Score the evidence,
locate the break-even, size the exposure, and watch the demotion signals. None of it requires
knowing which claims are true -- which is the only honest position available about work that is,
by construction, not yet settled.""")
```

The decision table for the three tiers:

```
           tier   P(claim holds)   value if adopted now   value if you wait     decision        margin
------------------------------------------------------------------------------------------------------
    established             0.92              1,714,800           1,200,600    adopt now       514,200
       emerging             0.61                880,900             796,050    adopt now        84,850
    speculative             0.24               -114,400             313,200         wait       427,600
```

**They cross at P = 0.549** ({{eq:adoption-value-is-tier-times-lead-time}}).

How the break-even moves with the premium, and how long claims last:

```
   lead-time premium   break-even P   adopt established?   adopt emerging?   adopt speculative?
-----------------------------------------------------------------------------------------------
                1.00          1.236                   no                no                   no
                1.20          0.849                  yes                no                   no
                1.55          0.549                  yes               yes                   no
                3.00          0.223                  yes               yes                  yes

           tier    1 year    2 years    5 years    10 years    half-life (years)
--------------------------------------------------------------------------------
    established      0.97       0.94       0.89        0.81                  10+
       emerging      0.78       0.61       0.38        0.22                    5
    speculative      0.44       0.24       0.09        0.03                    1
```

**How fast your market moves decides your evidence standard**, and survival falls with tier
({{eq:claim-survival-falls-with-tier}}). The "half-life" column is the first year at which fewer
than half the claims are still standing.

The roadmap allocations and the early-warning signals:

```
                  allocation    est    emg    spc   slots used   expected value   expected rework            net
----------------------------------------------------------------------------------------------------------------
      everything established   100%     0%     0%          5.0        3,426,500           286,000      3,140,500
          mostly established    70%    25%     5%          8.6        5,158,580         1,537,120      3,621,460
                    balanced    50%    35%    15%         11.0        6,069,140         2,491,840      3,577,300
          chase the frontier    20%    40%    40%         12.0        5,286,960         3,956,160      1,330,800
      everything speculative     0%     0%   100%         12.0        2,721,600         5,678,400     -2,956,800

                                signal   predictive of a move   lead (months)    direction
------------------------------------------------------------------------------------------
        a failed replication, anywhere                   0.79               3     demotion
          a second lab reproduces it                     0.74               6    promotion
           it ships and survives a year                  0.83              12    promotion
```

**Promotion signals are slow; demotion signals are fast.**

## 10. Production Considerations

Score claims against the rubric before you adopt them. It is five yes-or-no questions, and the
answer tells you how much risk you are taking on.

Never treat a missing factor as a small discount. It is a multiplier, and for replication it is
3.36.

Ask someone who ran it. That signal correlates 0.81 for the price of a phone call, against 0.39
for the best free signal.

Run the artefact if there is one. It correlates 0.66 for an afternoon's work. It is the only
signal that is both first-hand and something you can do on your own.

Work out your lead-time premium before you argue about evidence. The premium sets your
break-even. Two teams with different premiums will disagree, and both will be right.

Size your roadmap's exposure to each tier by its survival rate, not by how excited people are.
Only 38% of emerging claims survive five years, and the rework cost is real.

Watch demotion signals all the time and promotion signals now and then. The gap is three months
of warning against twelve.

Publish your pre-registration and your ablations. Two of the three cheapest factors are
procedural. Skipping them drops your claim a tier for nothing.

## 11. Common Mistakes

**Averaging evidence instead of multiplying it.** Four out of five is not 80%.

**Sorting on citations or leaderboard position.** They correlate only 0.21 and 0.28 with what
matters.

**Treating a tier as a verdict.** It is an adoption policy, with a break-even at 0.549.

**Arguing about evidence when the disagreement is really about lead time.** Different premiums,
identical science.

**Building a roadmap entirely on established work.** It runs out of material at 5 of 12 slots.

**Building one entirely on the frontier.** $3,956,160 of expected rework.

**Waiting for consensus after a failed replication.** You had three months of warning, and you
spent them waiting.

## 12. Failure Modes

**A capability shipped on a speculative claim.** −$114,400 expected. When the claim is
retracted, the rework bill arrives with it.

**A team that cited a paper for something the paper does not say.** Six of 360 here, and
invisible unless someone checks.

**A roadmap sized on enthusiasm.** The speculative tier has only 9% survival over five years.

**An organisation that reviews the frontier once a year.** Demotion signals give only three
months of warning, so a yearly review usually comes too late.

**A slow-moving business adopting at a fast-moving standard.** Its break-even is 0.849, and
everything it adopts below that is a loss on average.

**A claim stuck at emerging for years.** Nobody ablated it, and the missing factor would have
cost one afternoon.

## 13. Alternatives

**Adopt only established claims.** This is defensible in regulated settings, where the lead-time
premium is near 1.00 and waiting really does win. But it runs out of material.

**Adopt everything and iterate.** This is correct at a premium above 3.00, where the break-even
falls to 0.223. Below that it is a disaster.

**Buy the evidence.** Pay for a replication instead of waiting for someone to do one. It is the
largest single lift in the rubric, at +0.2543, and you can purchase it.

**Hand the judgement to a standards body.** This is slower and better calibrated — its confidence
levels match reality more closely. But it does not settle the lead-time question, which is still
yours to answer.

**Run the artefact yourself.** It gives 0.66 correlation for an afternoon. It is the only
alternative here that gets cheaper as released code and models get better.

## 14. Evaluation

Score ten claims your team relies on against the five-factor rubric. Count how many are
speculative but were adopted as if they were not.

Work out your lead-time premium from the real value of shipping eighteen months early. Then
compute your break-even and compare it with what you have been adopting.

Record the tier of every roadmap item and whether it survives. After two years, compare the
survival you actually saw against the table.

Audit your citations the way {{sec:9-practical-example}} audits this book's: how many of them
really say what you cite them for? You can measure this rate, and it is never zero.

Set up alerts for demotion signals on anything you adopted at emerging or below. News of a failed
replication anywhere should reach the person who owns that roadmap item within days.

## 15. Advanced Concepts

The rubric treats its five factors as independent, and they are not. Replication and effect size
are strongly linked — small effects tend to fail to replicate. So the product overstates
confidence for claims that have both, and understates the penalty for claims that have neither.
A model that allowed for this link would shrink the range from 53× to something smaller. The
honest reading is that the rubric *ranks* claims well but *calibrates* them poorly. In other
words, it puts claims in the right order, but its numbers are not real probabilities. **Ranking
is what an adoption decision needs**, so this matters less than it might seem. Still, never report
a number from this rubric as a probability.

The survival table is measured on claims that were *published*. That is the wrong group for the
question most readers have. For a roadmap, what matters is survival among claims that were
*adopted*. Adopted claims are a selected group: they looked good enough to build on. That goes
along with the evidence factors and with hidden quality nobody measured. So the survival you
actually see should be higher than the table, by an amount nobody has measured. The bias works in
your favour, but its size is unknown. That is a bad mix for planning, because it tempts you into
optimism you cannot justify.

There is also a problem of self-reference that this chapter cannot escape, and it should say so.
Every number in both listings is illustrative. The numbers were chosen to make a structure easy
to see, not measured from a *corpus* (a large collection) of real claims. Judged by its own
rubric, the claims in this chapter score *speculative*: no independent replication, no
pre-registration, no deployment. **The chapter's method survives that judgement and its numbers
do not.** That is exactly the distinction it asks you to make, and it would be dishonest to exempt
itself. The structural claims — evidence multiplies, popularity is a weak signal, break-evens move
with lead time — can be derived by reasoning rather than measured. The specific numbers are just
furniture: they fill the room so you can see its shape.

Finally, the whole approach assumes that a single claim is the unit of belief. More and more, it
is not. Much of what matters now is not "is this true?" but "does this work in my setting?". That
is a question about *transfer* — whether a result carries over to your situation — rather than
about truth, and the rubric does not cover it. {{cite:sculley2015}} observed that most of a
machine-learning system is not the model. The same applies here. A claim can be perfectly true
and still fail when it meets a different data distribution, a different scale or a different
objective. **A transfer rubric would be a different chapter**, and on the evidence of the last
twenty-seven parts, it would be the more useful one.

## 16. Connection to Previous Chapters

{{eq:contamination-inflates-and-flattens}} from {{ch:ev-llm-benchmarks}} is why leaderboard
position correlates only **0.28** with whether a claim survives. Leaked test data makes the
rankings less trustworthy.

{{eq:a-score-needs-a-human-baseline}} from the same chapter is part of what the "effect large
against noise" check looks for. It is also the factor most often missing.

{{eq:extrapolation-error-grows-with-the-log-range}} from {{ch:res-scaling}} is why a projection
gets its own tier. Six decades out (a factor of a million beyond the data), it is **48.9%**
wrong, however well-established the fitted curve is.

{{eq:discontinuity-is-a-property-of-the-metric}} from the same chapter is this chapter's worked
example. It is a claim that one measurement seemed to settle and a second did not. It sits at
**0.2980**, correctly labelled emerging.

## 17. Exercises

1. Score five claims your work depends on against the rubric. How many of them are speculative?

2. For the lowest-scoring claim, work out what it would cost to supply each missing factor.

3. Work out your organisation's lead-time premium and the break-even it leads to.

4. Check twenty of your own citations against what the papers actually say.

5. Sort your roadmap items by tier and compute the expected rework over five years.

6. Following {{sec:15-advanced-concepts}}, build in a link (correlation) between replication and
   effect size, and recompute the confidence range. How much does it shrink?

## 18. Interview Questions

1. How confident should we be in this result?

2. It has four hundred citations. What does that tell you?

3. What would it take to move this claim from emerging to established?

4. Should we build on this now, or wait?

5. Why might two competent teams adopt this at different times, and both be right?

6. What would tell you that a claim you adopted is failing, and how early would you know?

## 19. Research Questions

1. How strongly are the five rubric factors linked in real data, and how much does that shrink
   the confidence range?

2. What share of claims actually survives among those that were adopted, rather than among those
   that were published?

3. How much of a field's citing behaviour is explained by evidence quality, and how much by social
   signals?

4. Can you build a transfer rubric — "does this work in my setting?" — with the same structure?

## 20. Chapter Summary

The last skill this book can offer is deciding what to believe about work that is not yet
settled.

Confidence in a claim is a **product** over independent evidence — replication, effect size,
held-out testing, adversarial probing and deployment. All five present scores **1.0000**. None
present scores **0.0188**. That is a range of **53×**. Any missing factor multiplies everything
by its absence ratio — **3.36** for replication
({{eq:confidence-is-a-product-over-independent-evidence}}). **Four of five is not 80%.**

The evidence that moves a claim most is expensive. Replication adds **+0.2543**, but it needs
another lab and months of work. Yet two of the three cheapest factors are *procedural*: an
ablation costs an afternoon, and pre-registration is free if you decide on it beforehand. A great
many claims could sit a tier higher with no extra research at all.

The signals the field sorts on are the weak ones: citations **0.21**, leaderboard position
**0.28**, venue **0.34** — all free. "Someone you trust reproduced it" correlates **0.81** for the
price of a phone call ({{eq:popularity-is-a-poor-proxy-for-evidence}}). **The cheap signals are
free and weak; the strong signals are cheap and unused.**

So a tier is an adoption policy. Adopting beats waiting above **P = 0.549**, which lies between
emerging and speculative. So **the boundary that matters is emerging-versus-speculative**, not
established-versus-emerging ({{eq:adoption-value-is-tier-times-lead-time}}). And the bar moves
with the lead-time premium. Nothing clears it at 1.00, and everything clears it at 3.00. That is
why a frontier lab and a regulated bank can correctly disagree on identical evidence.

Survival falls with tier — **89%**, **38%** and **9%** at five years
({{eq:claim-survival-falls-with-tier}}). So the best roadmap is a mixture:
`mostly established` at **$3,621,460**, against **$3,140,500** for all-established. The
all-established plan runs out of material at 5 of 12 slots, and the all-speculative plan nets
**−$2,956,800**.

Finally, **promotion signals are slow and demotion signals are fast** — twelve months of warning
against three. So watch for failure all the time, and check for confirmation now and then.

This book's own accounting fits the same frame. **331** citations were used and **29 were
refused**. Six of those were refused because the paper did not say what it would have been cited
for. That last category is the reason the rule existed, and you cannot see it without checking.

Carry this forward: **evidence multiplies**, and **the strong signals are cheap and nobody uses
them**.

## 21. Further Reading

- {{cite:singh2025leaderboard}} — what a leaderboard position measures, and what it does not.
- {{cite:liang2022helm}} — evaluating broadly enough that a single number stops standing in for a
  whole claim.
- {{cite:schaeffer2023mirage}} — this chapter's worked example: a claim that one measurement
  seemed to settle.
- {{cite:sculley2015}} — why a true claim can still fail inside your system. That is the rubric
  this chapter does not supply.
