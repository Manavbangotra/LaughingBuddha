---
id: res-scaling
number: 233
part: XXVIII
tier: full
status: draft
requires: [metric-choice-manufactures-the-finding, discontinuity-hides-progress,
           contamination-inflates-and-flattens, headroom-sets-benchmark-lifespan]
provides: [scaling-exponents-set-allocation-not-the-ceiling,
           the-training-optimum-is-not-the-deployment-optimum,
           discontinuity-is-a-property-of-the-metric,
           extrapolation-error-grows-with-the-log-range]
citations: [kaplan2020scaling, hoffmann2022chinchilla, wei2022emergent, schaeffer2023mirage,
            kumar2024precisionscaling, lee2022dedup]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Read a *scaling law* as a rule for how to split a budget, not as a prediction of the future. A
  scaling law is a formula that tells you how a model's error falls as you make it bigger and
  train it longer.
- Work out how a budget should be divided between model size (parameters) and training data
  (tokens), given the two numbers in the law called exponents.
- Show why the part of the error that can never be removed takes up a bigger and bigger share
  of the total as the budget grows. You will also see what that does to a fitted curve.
- Compute the *inference-aware optimum*. This is the best model size once you count the cost of
  running the model for users, not just the cost of training it. You will also compute how much
  you overspend if you ignore this and use the model that is best for training alone.
- Show that a skill which seems to appear suddenly can come from a smooth, steady process. The
  sudden jump comes from a scoring rule that only gives credit above a threshold.
- Put a limit on how wrong you can be when you stretch a fitted curve (a *power law*) far beyond
  the range of data it was fitted on.

## 2. Why This Matters

Training a big AI model can cost millions. A *scaling law* is the only tool the field has for
planning that spending with numbers. It is also often misunderstood. People read it as something
it is not.

First, it is an **allocation rule**. "Allocation" just means how you divide something up. Here,
it means how you split a fixed budget between a bigger model and more training data. Take the
same budget and split it using two different pairs of exponents. (An *exponent pair* is the two
numbers in the law that say how fast the error falls.) You get models that differ by a factor of
**27** in tokens per parameter. One pair gives **325.0** tokens of training data for every
parameter. The other gives **11.9**
({{eq:scaling-exponents-set-allocation-not-the-ceiling}}). In plain words: the same money buys
two very different models, depending only on two fitted numbers.

This really happened. Researchers refitted the exponents using a wider range of experiments. That
changed the recommended model size for a given budget
({{cite:kaplan2020scaling}}, {{cite:hoffmann2022chinchilla}}). Nobody found a new ability. They
just found a new way to divide the same money.

Second, a scaling law is a claim about a **training run**, not about a whole working system. A
real system also has to answer users, and that costs money every time. Suppose you keep the
model's quality fixed and only change how much it gets used. Then the cheapest model shrinks by a
factor of **8**. And if you use the model that is best for training instead, you pay **13.7×** as
much at consumer volume
({{eq:the-training-optimum-is-not-the-deployment-optimum}}). That is like paying for fourteen
meals and eating one.

Third, we measure these models with scoring rules, and the scoring rules create their own shapes.
Take one smooth training run with no sudden jump anywhere in it. Measure how "jumpy" its curve
looks. On loss (the model's average error) it scores **4.2**. On 20-token exact match (credit
only if all 20 words of the answer are right) it scores **1152.9**. That is **277×** more
apparent jumpiness from the same run. The two scores also disagree about *when* the skill showed
up. They name budgets **6 orders of magnitude apart** — that is, a million times apart
({{eq:discontinuity-is-a-property-of-the-metric}}).

Finally, suppose you fit a power law over two *decades* of budget (a decade here means a factor of
ten, so two decades is a 100-fold range). Suppose you also leave out the floor term, the part of
the error that never goes away. Then six decades further out, the curve is **49%** wrong. And it
is always wrong in the hopeful direction: it always promises more than you will get
({{eq:extrapolation-error-grows-with-the-log-range}}).

## 3. Prerequisites

This chapter builds on four results from earlier chapters.

{{eq:metric-choice-manufactures-the-finding}} from {{ch:ev-why-hard}} is the first half of this
chapter's measurement section. Its lesson: the same run, scored with four metrics, tells four
different stories.

{{eq:discontinuity-hides-progress}} from the same chapter names the specific harm. A real
improvement spanning four orders of magnitude (a 10,000-fold range of budgets) can be invisible
under a metric that only says "right" or "wrong".

{{eq:contamination-inflates-and-flattens}} from {{ch:ev-llm-benchmarks}} is the first row of this
chapter's table of things that break extrapolation. *Contamination* means test questions leaked
into the training data. It is the only item in that table that changes the measurement rather
than the model.

{{eq:headroom-sets-benchmark-lifespan}} from the same chapter explains why a scaling study's
benchmark stops being useful before the trend does. The test hits its top score, so it can no
longer show further progress.

## 4. Intuitive Explanation

Research on scaling centres on one formula. It is simple enough to write in one line:

$$L(N, D) = E + \frac{A}{N^a} + \frac{B}{D^b}$$

Here is what each part means. L is the loss, the model's average error. N is the number of
parameters, the adjustable numbers inside the model; more parameters means a bigger model. D is
the number of training tokens, the pieces of text the model learns from. The formula has three
parts:

- E is an *irreducible floor*. It is the part of the error that no model, however big, can ever
  remove.
- The second part shrinks as you add parameters.
- The third part shrinks as you add training tokens.

So there are three constants (E, A, B) and two exponents (a, b). Almost every practical question
about spending a training budget turns out to be a question about this one expression.

Start with what the formula is *for*, because that is the part people misread most often.

Fix a *compute budget* $C \approx 6ND$. Compute is the total amount of calculation you can afford,
counted in FLOPs (floating-point operations — single additions or multiplications). The rule of
thumb is that training costs about 6 times parameters times tokens. Once the budget is fixed, the
formula has only one free choice left: how to split the budget between $N$ and $D$. You can make
the model bigger and train it on less data, or smaller and train it on more. Find the split that
gives the lowest loss, and you have your answer.

If you do the calculus (take the derivative and set it to zero), you get a clean condition. At
the best split, the two shrinking parts of the loss stand in the ratio $b/a$.

That is worth pausing on. **The best split depends on the exponents and on nothing else.** It
does not depend on the constants. It does not depend on the floor. It does not even depend on how
big the budget is.

So try an experiment. Take two exponent pairs. Adjust them so that they agree at one point, which
makes the comparison fair. Then ask what each one recommends. The shallow exponents — 0.076 and
0.095 — recommend **325.0** tokens per parameter, averaged across budgets. The steeper ones —
0.340 and 0.280 — recommend **11.9**.

**That is a factor of 27 in how a fixed budget is spent**, caused by a difference in just two
fitted numbers. Think of two recipes that use the same money. One buys a small pot and a mountain
of ingredients. The other buys a huge pot and only a few ingredients.

That is what happened between the early scaling work and the later refits
({{cite:kaplan2020scaling}}, {{cite:hoffmann2022chinchilla}}). The headline result was that
models should be smaller and trained on far more data, for a given budget. But the reason was not
a discovery about how learning works. It was a better-fitted slope. And the slope *is* the
allocation rule.

Now the part that gets less attention.

Look at what the budget buys as it grows. At $10^{19}$ FLOPs, the best loss you can reach is
3.464. Of that, 1.774 is above the floor — the part you can still reduce. At $10^{27}$ FLOPs,
eight orders of magnitude later (a hundred million times more compute), the best loss is 1.795.
Only **0.105** of that is above the floor.

So the reducible part fell by a factor of 16.9. But the floor did not move at all. The floor's
share of the reported loss rose from 48.8% to **94.2%**.

**The exponents control a shrinking share of the number being reported.** Each extra decade of
compute buys a smaller fraction of the thing you are looking at. This is not because progress
stopped. It is because most of what remains is the *entropy* of the data — the randomness in
text that no one could ever predict. In plain words: by the end, almost all of the loss you see is
the floor, and the floor never moves.

You can put a price on this. Each time you halve the reducible loss, it costs **86×** the compute
of the previous halving. That multiple is set entirely by $a$ and $b$. It is the same whether the
constants are large or small. Think of a staircase where every step down costs 86 times the step
before it. This is why people in the field expect compute to grow tenfold as a normal thing, not
as a big event. It is roughly the price of one more step down the curve.

Now comes something the usual framing leaves out completely. It is also the most useful result in
the chapter.

"Compute-optimal" means *best per training FLOP*. It only counts the cost of training. But once
you deploy a model, it also costs roughly $2N$ FLOPs for every token it produces for users. That
cost grows with the product's success, not with the training run. The more people use it, the
more you pay.

So fix a quality target and change only the serving volume — how many tokens the model produces
for users. At $10^9$ served tokens, which is about what a research artefact (a model used only by
its makers for a study) sees, the cheapest way to hit the target uses **4.13 × 10¹⁰** parameters.
That is about 41 billion. At $10^{16}$ tokens, which is a consumer product used by millions, the
cheapest way uses **5.30 × 10⁹** parameters — about 5.3 billion.

**That is a factor of 8 in model size, caused only by how much the model gets used.**

Now the cost of ignoring this. Suppose you train a compute-optimal model at $6 \times 10^{23}$
FLOPs and then serve it. Compare that with a design that counted serving from the start (an
*inference-aware* design; *inference* means running a trained model to get answers). For a
research artefact you pay **1.1×** as much — barely any waste. For a product feature you pay
**6.8×** as much. For a consumer product you pay **13.7×** as much. And the quality is identical
in every case.

**"Compute-optimal" is a claim about a training run, not about a system.** The two answers drift
apart exactly as a product becomes successful. The industry has reached the same practical lesson
by other routes. Train smaller models for longer than the training-optimal point, on purpose. The
reason: you pay for training tokens once, but you pay for parameters every time someone uses the
model. Think of buying a car. A cheap-to-run car can be worth a higher price up front if you will
drive it every day for years.

That is the allocation half of the chapter. The measurement half holds the chapter's sharpest
result. And it is a result about the measuring tools, not about the models.

Take one training run. Underneath, the model's per-token accuracy (how often it gets each single
word right) improves smoothly as compute grows. It follows a *logistic curve* — an S-shaped curve
that rises gently, then faster, then levels off. There are no thresholds and no jumps anywhere in
the process that produced the data. The loss is a smooth power law with a floor.

Now score that run in four ways.

Loss: 6.069 at $10^{18}$, falling smoothly to 1.866 at $10^{27}$.

Per-token accuracy: from 0.0759 to 0.9579, rising smoothly.

Exact match on a five-token answer, where the answer counts as correct only if every token is
right: from 0.000003 to 0.806545. It spends four orders of magnitude looking the same as zero.

Exact match on a twenty-token answer: **0.00000000** until $10^{22}$, then 0.42316988 by
$10^{27}$.

Nothing changed except the power applied to one smooth curve. Here is why. If each token is right
with chance p, then all 20 tokens are right with chance $p^{20}$ (multiply p by itself 20 times).
If $p$ is smooth, this is still smooth in the strict mathematical sense. But on a chart where the
horizontal axis is log-compute, it looks nothing like smooth. It looks like a cliff. In plain
words: 0.5 to the power 20 is about one in a million, so the score sits at zero until each token
is almost always right.

Let us measure how jumpy each curve looks. Take the largest single step between neighbouring
budgets and divide it by the typical (median) step. Loss scores **4.2**. Per-token accuracy
scores **1.7**. Five-token exact match scores 2.4. Twenty-token exact match scores **1152.9**.

**That is a factor of 277 in apparent jumpiness, from the same run**
({{eq:discontinuity-is-a-property-of-the-metric}}). This is
{{cite:schaeffer2023mirage}}'s argument about the "emergent abilities" described by
{{cite:wei2022emergent}}. (An *emergent ability* is a skill that seems to appear suddenly once a
model gets big enough.) It is also this book's {{eq:metric-choice-manufactures-the-finding}}, at
the largest scale it ever shows up.

The planning consequence shows up in the onset table. ("Onset" means the moment something
starts.) Ask, "At what budget did this skill start to appear?" Loss answers $10^{19}$.
Twenty-token exact match answers $10^{25}$. They are **six orders of magnitude apart** — a factor
of a million — on exactly the same data.

That means a team that measures only exact match sees nothing at all for four orders of
magnitude. It may decide the approach does not work. Yet the per-token signal was improving the
whole time. {{ch:ev-why-hard}} gave a fix: keep a continuous metric (one that can show small
gains) next to the right-or-wrong one. It costs almost nothing. It is worth more here than
anywhere else in this book. The budgets here are enormous, and the decision at stake is whether
to keep spending them.

None of this says that emergence is not real. It says the *shape* you see comes from two things
together: the model and the scoring rule. You cannot blame the shape on the model until you have
checked the rule. It is like a pass/fail exam. A student can improve steadily all year and still
"suddenly" pass in June.

The second measurement failure is *extrapolation* — using a fitted curve to predict far outside
the range of data it was fitted on. It is expensive in a different way.

Fit a pure power law, with no floor term, over $10^{19}$ to $10^{21}$. That is two decades where
the reducible part of the loss is the big part. The fit looks good. The fitted exponent is
−0.0866. Now use it to predict.

At $10^{23}$, two decades out, it is 12.6% wrong. At $10^{25}$, it is 30.6% wrong. At $10^{27}$,
it is **48.9%** wrong. At $10^{29}$, it is 63.9% wrong.

**The error grows with the log-range, and it grows in one direction**
({{eq:extrapolation-error-grows-with-the-log-range}}). "Log-range" means how many decades you
have stretched past your data. A fit without a floor term predicts that loss will approach zero.
But the process is *stochastic* — it has real randomness in it — so a sensible model of it should
never predict zero error. Now fit the same data *with* a floor term. It recovers the true exponent,
−0.1550, exactly. And it tracks the truth across the whole range.

How can you tell which fit to trust? Not with statistics. Both fits look fine inside the window
where you fitted them. The real question is whether your formula includes the irreducible
randomness of the data. A two-decade window where that term is small will not tell you. The only
defence is to put the term in anyway, and let the fit decide it is near zero if it really is.

Finally, there are things that break extrapolation for reasons that have nothing to do with the
formula.

*Benchmark contamination* changes the measured score without changing the model. That is
{{ch:ev-llm-benchmarks}}'s `contamination-inflates-and-flattens`. It is the only item here that
corrupts the measurement rather than the training run. Repeated training data means the
*effective* $D$ — how much genuinely new data the model saw — is below the *nominal* $D$, the
count on paper ({{cite:lee2022dedup}}). Using lower numerical precision (storing numbers with
fewer digits to save memory) acts like a penalty on the number of parameters. In effect, the
model behaves as if it were smaller ({{cite:kumar2024precisionscaling}}). *Distribution shift* at
evaluation means you test on data unlike the training data, so you are on a different loss
surface. And *data exhaustion* means you run out of new text. Then you cannot split the budget the
way the optimum demands, at any price.

Together, those leave **0.230** of loss on the table at $10^{26}$. That is **91%** of the
reducible loss remaining at that budget. In plain words: nearly all the improvement still on
offer is being lost to these practical problems.

Every one of them is a property of the *pipeline* — the whole process of gathering data, training
and testing — rather than of the scaling relationship. And not one of them appears in the fit.

**A scaling law predicts what a clean run would do.** The gap between that and what your run
actually does is the part you control. On these numbers, that gap is most of the remaining room
for improvement.

## 5. Formal Explanation

**The allocation rule.** You want to make the loss as small as possible. So minimise
$L = E + AN^{-a} + BD^{-b}$, subject to the budget limit $C = 6ND$. The budget limit lets you
write the data in terms of the model size: substitute $D = C/(6N)$. Then take the derivative and
set it to zero:

$$-aAN^{-a-1} + bB(6/C)^{b}N^{b-1} = 0 \implies a \cdot AN^{-a} = b \cdot BD^{-b}$$

Read the right-hand side. At the optimum, the two reducible terms stand in the ratio $b/a$. The
constants $A$ and $B$ set the overall scale of the loss. The exponents set the split. The floor
$E$ does not appear in the condition at all. This is the exact meaning of the phrase "a scaling
law is an allocation rule". In plain words: the slopes decide how you divide the money, and
nothing else does.

**Cost of a halving.** How much compute does it take to cut the reducible loss in half? To halve
the parameter term $AN^{-a}$ you need $N \to 2^{1/a}N$: multiply the parameters by 2 to the power
1/a. To halve the data term $BD^{-b}$ you need $D \to 2^{1/b}D$. Compute grows with both together,
since $C \propto ND$ ("is proportional to"). So halving the whole reducible loss costs
$C \to 2^{1/a + 1/b}C$. With $a = 0.34$ and $b = 0.28$, that is $2^{6.51} \approx 91$. This
matches the measured **86×**, up to small errors from the program searching in discrete steps
rather than smoothly. In plain words: about 90 times the compute buys you one halving.

**Inference-aware optimum.** Now count serving as well as training. The total cost is
$6ND + 2N T$, where $T$ is the number of tokens served to users. Fix the quality you want:
$L(N,D) = L^\star$, where the star marks your target loss. For each model size, that tells you how
much data you need, $D(N)$. Then minimise over $N$: choose the model size that makes total cost
smallest. The best
size lies somewhere in the middle, and it moves toward smaller $N$ as $T$ grows. As
$T \to \infty$ (serving grows without limit), the serving part $2NT$ swamps everything else. The
best choice then approaches the smallest $N$ for which $D(N)$ is finite. In other words: the
smallest model that can reach the target at all, given any amount of data.

**Thresholded metrics.** A *thresholded* metric gives credit only when the answer clears a bar —
here, when every token is right. Let per-token accuracy $p(x)$ change smoothly with
$x = \log_{10} C$, the number of decades of compute. Then exact match on $k$ tokens is $p(x)^k$.
Its log-derivative (how fast it grows, in relative terms) is $k \, d\log p/dx$. So the
*relative* steepness is multiplied $k$ times. And on an ordinary vertical axis, the curve stays
near zero until $p$ gets close to 1. There is no threshold in $p$. The apparent threshold comes
from $k$, the number of tokens that must all be right.

## 6. Mathematical Foundation

The first result: the optimum depends on the exponents alone.

$$a \cdot \frac{A}{N^a} = b \cdot \frac{B}{D^b}, \qquad \left.\frac{D}{N}\right|_{\text{shallow}} = 325.0, \quad \left.\frac{D}{N}\right|_{\text{steep}} = 11.9$$ (eq:scaling-exponents-set-allocation-not-the-ceiling)

That is a factor of **27** in how the same budget is split. Meanwhile, the floor's share of the
loss rises to **94.2%**.

The second result: serving changes what you are trying to minimise.

$$\min_{N} \left[6ND(N) + 2NT\right] \ \text{s.t.}\ L(N, D) = L^\star$$ (eq:the-training-optimum-is-not-the-deployment-optimum)

Read it as: choose the model size that makes training cost plus serving cost smallest, while still
hitting the target loss ("s.t." means "subject to"). Model size falls by **8×** from research
volume to consumer volume. The overspend from using the training-optimal model reaches
**13.7×**.

The third result: the shape of a metric is not the shape of the model.

$$\text{EM}_k(x) = p(x)^k, \qquad \frac{\text{max step}}{\text{median step}} = 4.2 \ (\text{loss}), \ \ 1152.9 \ (k = 20)$$ (eq:discontinuity-is-a-property-of-the-metric)

EM stands for exact match. The jumpiness score is 4.2 on loss and 1152.9 on 20-token exact match,
from the same run.

The fourth result: the error from extrapolating grows with how far you stretch.

$$\left|\frac{\hat L(C) - L(C)}{L(C)}\right| = 12.6\%, \ 30.6\%, \ 48.9\%, \ 63.9\% \ \text{at } 2, 4, 6, 8 \ \text{decades}$$ (eq:extrapolation-error-grows-with-the-log-range)

The hat on L marks the predicted loss. The formula is the relative error: how far off the
prediction is, as a fraction of the true value.

## 7. Internal Mechanics

Why does the split depend only on the exponents? Because the budget limit is a product (N times
D), while the loss is a sum of power laws. Take logarithms and everything becomes straight lines.
In log space, the budget limit is a line of slope −1. Each loss term is a line of slope $-a$ or
$-b$. The optimum sits where the two pulls balance. And in log space, those pulls (the gradients)
are exactly the exponents. Changing $A$ or $B$ just shifts a term up or down. That moves the
optimum's *value* — how low the loss gets — without moving its *location* — where the best split
is. Think of sliding a whole hill up or down: the peak stays in the same spot on the map.

The floor's growing share has a mechanism that is easy to state and easy to forget. $E$ is the
entropy of the data under the best possible predictor. It is the part of next-word prediction
that is truly unpredictable. If someone writes "I had ___ for breakfast", no model can know for
sure whether they had toast or eggs. Nothing in the model can reduce that, so the reported loss
levels off as the reducible terms fall. The *fraction* of the loss that responds to compute keeps
falling, and never rises again. So imagine a team that reads "loss fell 3% this generation". It is
reading a number whose reducible part may have fallen by half.

The inference-aware result has a mechanism worth making concrete, because it explains a pattern
in how companies behave. You pay training cost once, and it grows as $6ND$. You pay serving cost
for every token, and it grows as $2NT$. The first depends on your training decision. The second
depends on how successful the product becomes. So choosing a model size is really a bet on how
many people will use it. Suppose you guess too optimistically: you expect huge use and build a
small model. That mistake is cheap. Now suppose you guess too pessimistically: you expect little
use and build a big model. That mistake is expensive. That is exactly the reverse of how people usually think about
model size.

The thresholded-metric mechanism is the cleanest in the chapter. Exact match on $k$ tokens needs
$k$ separate things to all go right at once. That is called a *conjunction*. This book has met
conjunctions many times before: in {{ch:ops-versioning}}'s reproducibility, in
{{ch:rai-privacy}}'s deletion, and in {{ch:rai-oversight}}'s preconditions. Each time, the effect
was the same. If you need many things that *mostly* work to *all* work, the result *mostly does
not* work — until each part is very close to perfect. Here the conjunction is over tokens. The
"sudden" appearance is just the moment when $p^k$ climbs out of the region where it rounds to
zero. Think of a chain of 20 links. Even if each link is fairly strong, the chain usually breaks
somewhere.

Finally, why is the extrapolation error always hopeful when you leave out the floor? A pure power
law has no lower limit; it keeps falling towards zero forever. The true curve can never go below
$E$. Your data shows the curve flattening. A fit with no floor has only one way to explain that
flattening: it picks a shallower exponent. But a shallower exponent, stretched far enough, still
reaches zero. So the error has a fixed direction. And it is the direction that makes long-range
plans look affordable. In plain words: leaving out the floor always makes the future look cheaper
than it is.

## 8. Implementation

The first listing treats the law as an allocation rule. It compares two exponent pairs, shows the
floor's growing share, prices each halving, and then adds the cost of serving.

```python {tier=A name=scaling-exponents-set-allocation-not-the-ceiling}
"""A scaling law is an allocation rule, and the allocation changes when you count inference.

The parametric form is `L(N, D) = E + A/N^a + B/D^b` -- an irreducible floor plus a parameter
term plus a data term. Everything interesting follows from three facts about it.

First, the exponents `a` and `b` decide how a fixed training budget splits between parameters
and tokens, and they do not decide where the curve ends
(eq:scaling-exponents-set-allocation-not-the-ceiling). Refitting them on a wider range changed
the recommended allocation by an order of magnitude without changing the shape of the surface
(cite:kaplan2020scaling, cite:hoffmann2022chinchilla), which is why the same budget has been
spent two very different ways within a few years.

Second, the split that minimises training loss per training FLOP is not the split that
minimises cost per served token, and for any real serving volume the two are far apart
(eq:the-training-optimum-is-not-the-deployment-optimum).

Third, `E` is a floor. As the budget grows, the terms the exponents govern shrink and the floor
does not.

The constants below are illustrative and chosen to make the arithmetic legible; the structure
is what transfers.
"""
E_FLOOR = 1.69       # irreducible loss (nats/token), illustrative
N_REF, D_REF = 1e10, 2e11    # anchor point both fits are made to agree on
TERM_REF = 0.30              # each of the two reducible terms, at the anchor


def constants(a, b):
    """Constants that make a given exponent pair agree at the anchor point."""
    return TERM_REF * N_REF ** a, TERM_REF * D_REF ** b


def loss(n, d, a, b):
    an, bd = constants(a, b)
    return E_FLOOR + an / n ** a + bd / d ** b


def optimal_split(c, a, b, steps=4000):
    """Cheapest (N, D) with 6ND = C, by scanning log N."""
    best = None
    lo, hi = 1e6, 1e13
    for k in range(steps):
        n = lo * (hi / lo) ** (k / (steps - 1))
        d = c / (6 * n)
        if d < 1e7:
            continue
        v = loss(n, d, a, b)
        if best is None or v < best[0]:
            best = (v, n, d)
    return best


# exponent pairs, not attributions: the point is that the pair decides the split
REGIMES = [
    ("shallow exponents", 0.076, 0.095),
    ("steeper exponents", 0.340, 0.280),
]
SHALLOW, STEEP = REGIMES[0][0], REGIMES[1][0]

print("The same budget, split two ways.")
print()
print(f"{'training FLOPs':>17}{'exponent pair':>20}{'parameters':>15}{'tokens':>15}"
      f"{'tokens/param':>15}{'loss':>9}")
print("-" * 91)
ratios = {}
for c in (1e19, 1e21, 1e23, 1e25):
    for label, a, b in REGIMES:
        v, n, d = optimal_split(c, a, b)
        ratios.setdefault(label, []).append(d / n)
        print(f"{c:>17.0e}{label:>20}{n:>15.3e}{d:>15.3e}{d / n:>15.1f}{v:>9.3f}")
    print()

mean_shallow = sum(ratios[SHALLOW]) / len(ratios[SHALLOW])
mean_steep = sum(ratios[STEEP]) / len(ratios[STEEP])
SPLIT_FACTOR = mean_shallow / mean_steep
print(f"mean tokens per parameter: {mean_shallow:.1f} under the shallow pair,"
      f" {mean_steep:.1f} under the steeper one")
print(f"a factor of {SPLIT_FACTOR:.0f} in the same budget")

print()
print()
print("Both pairs agree on what the budget buys, and on where it stops.")
print()
A, B = REGIMES[1][1], REGIMES[1][2]
AN, BD = constants(A, B)
print(f"{'training FLOPs':>17}{'best loss':>12}{'above the floor':>18}"
      f"{'floor share of loss':>22}")
print("-" * 69)
gaps = {}
for c in (1e19, 1e21, 1e23, 1e25, 1e27):
    v, n, d = optimal_split(c, A, B)
    gaps[c] = v - E_FLOOR
    print(f"{c:>17.0e}{v:>12.3f}{v - E_FLOOR:>18.3f}{E_FLOOR / v:>22.1%}")

print()
print(f"from 1e19 to 1e27 -- eight orders of magnitude -- the reducible part falls")
print(f"from {gaps[1e19]:.3f} to {gaps[1e27]:.3f}, a factor of {gaps[1e19] / gaps[1e27]:.1f}")
print(f"and the floor's share of the loss rises to"
      f" {E_FLOOR / (E_FLOOR + gaps[1e27]):.1%}")

print()
print()
print("What another halving of the reducible loss costs.")
print()
print(f"{'reducible loss target':>24}{'training FLOPs needed':>24}"
      f"{'multiple of the last':>23}")
print("-" * 71)
prev_c = None
targets = [1.0, 0.5, 0.25, 0.125]
needs = {}
for t in targets:
    c = 1e17
    while optimal_split(c, A, B)[0] - E_FLOOR > t and c < 1e34:
        c *= 1.5
    needs[t] = c
    mult = f"{c / prev_c:>22.0f}x" if prev_c else f"{'--':>23}"
    print(f"{t:>24.3f}{c:>24.2e}{mult}")
    prev_c = c

print()
print("The exponent sets that multiple and nothing sets the floor.")

print()
print()
print("Now count inference, which the training-optimal split does not.")
print()
SERVE = [
    ("a research artefact",      1e9),
    ("an internal tool",         1e12),
    ("a product feature",        1e14),
    ("a consumer product",       1e16),
]
TARGET = 2.10
print(f"{'deployment':>22}{'tokens served':>16}{'best N':>13}{'best D':>13}"
      f"{'train FLOPs':>14}{'serve FLOPs':>14}{'total':>13}")
print("-" * 105)


def cheapest_for_target(tokens_served, target, steps=600):
    """Smallest total FLOPs reaching a loss target, over choices of N."""
    best = None
    for k in range(steps):
        n = 1e7 * (1e13 / 1e7) ** (k / (steps - 1))
        # tokens needed at this N to hit the target
        rem = target - E_FLOOR - AN / n ** A
        if rem <= 0:
            continue
        d = (BD / rem) ** (1 / B)
        total = 6 * n * d + 2 * n * tokens_served
        if best is None or total < best[0]:
            best = (total, n, d, 6 * n * d, 2 * n * tokens_served)
    return best


serve_best = {}
for label, served in SERVE:
    total, n, d, tr, inf = cheapest_for_target(served, TARGET)
    serve_best[label] = (n, d, tr, inf, total)
    print(f"{label:>22}{served:>16.0e}{n:>13.3e}{d:>13.3e}"
          f"{tr:>14.2e}{inf:>14.2e}{total:>13.2e}")

n_small = serve_best["a research artefact"][0]
n_large = serve_best["a consumer product"][0]
print()
print(f"at a loss target of {TARGET:.2f}, the best model shrinks from"
      f" {n_small:.2e} to {n_large:.2e} parameters")
print(f"a factor of {n_small / n_large:.0f}, driven entirely by serving volume")

print()
print()
print("What using the training-optimal model instead costs.")
print()
tr_opt_n, tr_opt_d = None, None
v, tr_opt_n, tr_opt_d = optimal_split(6e23, A, B)
print(f"training-optimal at 6e23 FLOPs: {tr_opt_n:.3e} parameters,"
      f" loss {v:.3f}")
print()
overspend = {}
print(f"{'deployment':>22}{'training-optimal total':>25}{'inference-aware total':>24}"
      f"{'overspend':>13}")
print("-" * 84)
for label, served in SERVE:
    # match the loss target by adding tokens to the training-optimal N
    rem = TARGET - E_FLOOR - AN / tr_opt_n ** A
    d_match = (BD / rem) ** (1 / B) if rem > 0 else float("inf")
    naive = 6 * tr_opt_n * d_match + 2 * tr_opt_n * served
    aware = serve_best[label][4]
    overspend[label] = naive / aware
    print(f"{label:>22}{naive:>25.2e}{aware:>24.2e}{naive / aware:>12.1f}x")

print(f"""
The first table is the result that made scaling laws an engineering subject rather than a
curiosity. The same training budget, split according to two different exponent pairs, produces
models that differ by a factor of **{SPLIT_FACTOR:.0f}** in tokens per parameter --
{mean_shallow:.1f} under the shallow pair against {mean_steep:.1f} under the steeper one.

Both pairs describe a surface of the same shape and both are anchored to agree at one point.
They disagree about the *slope in two directions*, and that is what decides the split: at the
optimum the two reducible terms stand in the ratio `b/a`, so the exponents alone fix how much of
a budget becomes parameters and how much becomes tokens.

**The exponents are an allocation rule**
(eq:scaling-exponents-set-allocation-not-the-ceiling). Refitting them on a wider range is what
changed the industry's recommended model size for a given budget
(cite:kaplan2020scaling, cite:hoffmann2022chinchilla) -- not a new capability, a new division of
the same money.

The second table is the part that gets less attention and matters more over time. From 1e19 to
1e27 training FLOPs -- eight orders of magnitude -- the reducible part of the loss falls from
{gaps[1e19]:.3f} to {gaps[1e27]:.3f}, a factor of {gaps[1e19] / gaps[1e27]:.1f}, and the
irreducible floor's share of the total rises to
{E_FLOOR / (E_FLOOR + gaps[1e27]):.1%}.

**The exponents govern a shrinking share of the number being reported.** A curve fitted where
the reducible term dominates is being extrapolated into a region where it does not, which is the
second listing's problem.

The third table prices the exponent directly. Each halving of the reducible loss costs roughly
{needs[0.25] / needs[0.5]:.0f} times the compute of the previous one. That multiple is set by
`a` and `b` and by nothing else -- it is the same whether the constants are large or small --
and it is why an order-of-magnitude compute increase is a routine expectation rather than a
breakthrough.

The fourth table is the one to act on, and it is not in the original framing at all.

The compute-optimal split minimises training loss per *training* FLOP. A deployed model also
costs about `2N` FLOPs per served token, and that term grows with the product's success rather
than with the training run. Holding the loss target at {TARGET:.2f} and varying serving volume
from {1e9:.0e} to {1e16:.0e} tokens, the cheapest model shrinks from {n_small:.2e} to
{n_large:.2e} parameters -- **a factor of {n_small / n_large:.0f}, driven entirely by how much
the thing is used** (eq:the-training-optimum-is-not-the-deployment-optimum).

The last table prices the mistake. Training a compute-optimal model and then serving it costs
{overspend['a research artefact']:.1f} times an inference-aware design for a research artefact
and **{overspend['a consumer product']:.0f} times** for a consumer product, at identical
quality, and the gap widens with every user.

**"Compute-optimal" is a claim about a training run, not about a system**, and the two answers
diverge in exactly the direction a successful product moves.

There is a corollary worth stating plainly: cite:hoffmann2022chinchilla's result made models
smaller for a given budget, and inference-awareness pushes further in the same direction --
smaller models trained past the training-optimal point, deliberately. The overspend column is
the argument, and it grows monotonically with serving volume.""")
```

## 9. Practical Example

Here is the output of the first listing. First, the same budget split two ways. Each row shows
how a budget of training FLOPs is best divided between parameters and tokens, under each exponent
pair:

```
   training FLOPs       exponent pair     parameters         tokens   tokens/param     loss
-------------------------------------------------------------------------------------------
            1e+19   shallow exponents      5.278e+07      3.158e+10          598.4    2.494
            1e+19   steeper exponents      5.555e+08      3.000e+09            5.4    3.464
            1e+23   shallow exponents      8.820e+09      1.890e+12          214.2    2.235
            1e+23   steeper exponents      3.557e+10      4.685e+11           13.2    2.121
            1e+25   shallow exponents      1.136e+11      1.468e+13          129.2    2.139
            1e+25   steeper exponents      2.847e+11      5.854e+12           20.6    1.903
```

The average tokens per parameter is **325.0** under the shallow pair against **11.9** under the
steep pair — a factor of **27**
({{eq:scaling-exponents-set-allocation-not-the-ceiling}}). Same money, very different models.

Next, what the budget buys as it grows. The last column is the share of the loss that is pure
floor, which no amount of compute can remove:

```
   training FLOPs   best loss   above the floor   floor share of loss
---------------------------------------------------------------------
            1e+19       3.464             1.774                 48.8%
            1e+21       2.565             0.875                 65.9%
            1e+23       2.121             0.431                 79.7%
            1e+25       1.903             0.213                 88.8%
            1e+27       1.795             0.105                 94.2%
```

Eight orders of magnitude of compute shrink the reducible part by **16.9×**. They also push the
floor's share up to **94.2%**. In plain words: at the biggest budget, nearly all of the loss you
see is the part that can never go away.

Next, what each halving of the reducible loss costs:

```
   reducible loss target   training FLOPs needed   multiple of the last
-----------------------------------------------------------------------
                   1.000                4.99e+20                     --
                   0.500                4.31e+22                    86x
                   0.250                3.73e+24                    86x
                   0.125                3.23e+26                    86x
```

Each halving costs **86×** the compute of the one before. The exponents set that number, and
nothing else does.

Next, the cost of serving. The first table shows the cheapest model for each level of use. The
second compares that against simply using the training-optimal model:

```
            deployment   tokens served       best N       best D   train FLOPs   serve FLOPs        total
---------------------------------------------------------------------------------------------------------
   a research artefact           1e+09    4.131e+10    5.607e+11      1.39e+23      8.26e+19     1.39e+23
      an internal tool           1e+12    2.604e+10    9.605e+11      1.50e+23      5.21e+22     2.02e+23
     a product feature           1e+14    8.809e+09    1.137e+13      6.01e+23      1.76e+24     2.36e+24
    a consumer product           1e+16    5.303e+09    3.266e+14      1.04e+25      1.06e+26     1.16e+26

            deployment   training-optimal total   inference-aware total    overspend
------------------------------------------------------------------------------------
   a research artefact                 1.56e+23                1.39e+23         1.1x
      an internal tool                 3.16e+23                2.02e+23         1.6x
     a product feature                 1.62e+25                2.36e+24         6.8x
    a consumer product                 1.60e+27                1.16e+26        13.7x
```

**Model size falls 8× and the overspend reaches 13.7×**
({{eq:the-training-optimum-is-not-the-deployment-optimum}}). Look at the last column. For a
research artefact, ignoring serving costs you only 1.1 times as much. For a consumer product it
costs 13.7 times as much.

The second listing measures the curve. It scores one run in several ways, measures how jumpy each
score looks, finds when each score "starts", and tests what happens when you stretch a fit too
far.

```python {tier=A name=extrapolation-error-grows-with-the-log-range}
"""One run, three metrics, three stories -- and a fit used outside the range it was fitted on.

The first listing treated the loss curve as given. This one asks what the curve is made of.

Two failures recur. A metric that requires every token of an answer to be right raises a smooth
per-token improvement to a power, and a power of a smooth curve looks like a threshold. The
discontinuity belongs to the metric, not to the model
(cite:wei2022emergent, cite:schaeffer2023mirage; eq:discontinuity-is-a-property-of-the-metric).

And a power law fitted over two decades and used over six is an extrapolation whose error grows
with the log-range, in a direction that is always optimistic when the true curve has a floor
(eq:extrapolation-error-grows-with-the-log-range).
"""
import math

E_FLOOR, A_RED, GAMMA = 1.69, 2.7e3, 0.155


def true_loss(c):
    return E_FLOOR + A_RED * c ** -GAMMA


def token_acc(c):
    """Smooth per-token accuracy: no thresholds anywhere in it."""
    return 1.0 / (1.0 + math.exp(-(math.log10(c) - 22.0) / 1.6))


BUDGETS = [10 ** x for x in range(18, 28)]

print("One run, scored four ways.")
print()
print(f"{'training FLOPs':>17}{'per-token accuracy':>21}{'loss':>10}"
      f"{'exact match, 5 tokens':>24}{'exact match, 20 tokens':>25}")
print("-" * 97)
series = {"per-token accuracy": [], "loss": [], "em5": [], "em20": []}
for c in BUDGETS:
    p = token_acc(c)
    series["per-token accuracy"].append(p)
    series["loss"].append(true_loss(c))
    series["em5"].append(p ** 5)
    series["em20"].append(p ** 20)
    print(f"{c:>17.0e}{p:>21.4f}{true_loss(c):>10.3f}"
          f"{p ** 5:>24.6f}{p ** 20:>25.8f}")

print()
print("Nothing in the generating process has a threshold in it.")

print()
print()
print("How discontinuous each metric looks.")
print()


def jumpiness(vals):
    """Largest single-step gain as a multiple of the median step."""
    steps = [abs(b - a) for a, b in zip(vals, vals[1:])]
    med = sorted(steps)[len(steps) // 2]
    return max(steps) / med if med > 0 else float("inf")


print(f"{'metric':>26}{'largest step / median step':>30}{'reads as':>22}")
print("-" * 78)
jump = {}
for label in ("loss", "per-token accuracy", "em5", "em20"):
    j = jumpiness(series[label])
    jump[label] = j
    reads = "smooth" if j < 3 else ("kinked" if j < 8 else "emergent")
    print(f"{label:>26}{j:>30.1f}{reads:>22}")

print()
print(f"the same run reads as {'smooth':>0} on loss ({jump['loss']:.1f}) and"
      f" as a threshold on 20-token exact match ({jump['em20']:.1f})")
print(f"a factor of {jump['em20'] / jump['loss']:.0f} in apparent discontinuity")

print()
print()
print("And each metric names a different budget as the moment it 'appeared'.")
print()
print(f"{'metric':>26}{'5% of final':>16}{'50% of final':>16}"
      f"{'decades between them':>24}")
print("-" * 82)
onset = {}
for label in ("loss", "per-token accuracy", "em5", "em20"):
    vals = series[label]
    if label == "loss":
        rng = [(vals[0] - v) / (vals[0] - vals[-1]) for v in vals]
    else:
        rng = [v / vals[-1] for v in vals]
    c5 = next(BUDGETS[i] for i, r in enumerate(rng) if r >= 0.05)
    c50 = next(BUDGETS[i] for i, r in enumerate(rng) if r >= 0.50)
    onset[label] = (c5, c50)
    print(f"{label:>26}{c5:>16.0e}{c50:>16.0e}"
          f"{math.log10(c50 / c5):>24.0f}")

print()
print(f"`loss` starts moving at {onset['loss'][0]:.0e};"
      f" `em20` at {onset['em20'][0]:.0e}")
print(f"a difference of {math.log10(onset['em20'][0] / onset['loss'][0]):.0f}"
      f" orders of magnitude, from the same run")

print()
print()
print("Now the second failure: a fit used outside its range.")
print()
FIT_LO, FIT_HI = 1e19, 1e21


def fit_powerlaw(lo, hi, with_floor):
    """Least-squares slope and intercept in log space over [lo, hi]."""
    xs, ys = [], []
    for k in range(24):
        c = lo * (hi / lo) ** (k / 23)
        v = true_loss(c) - (E_FLOOR if with_floor else 0.0)
        xs.append(math.log10(c))
        ys.append(math.log10(v))
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    g = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / \
        sum((x - mx) ** 2 for x in xs)
    return g, my - g * mx


G_NO, I_NO = fit_powerlaw(FIT_LO, FIT_HI, with_floor=False)
G_YES, I_YES = fit_powerlaw(FIT_LO, FIT_HI, with_floor=True)
print(f"fitted over {FIT_LO:.0e} to {FIT_HI:.0e} -- two decades")
print(f"  no floor term: exponent {G_NO:.4f}")
print(f"  floor term:    exponent {G_YES:.4f} (true {-GAMMA:.4f})")

print()
print(f"{'predicted at':>16}{'decades out':>14}{'no-floor fit':>15}"
      f"{'floor fit':>13}{'truth':>10}{'no-floor error':>17}")
print("-" * 85)
err = {}
for c in (1e21, 1e23, 1e25, 1e27, 1e29):
    x = math.log10(c)
    p_no = 10 ** (I_NO + G_NO * x)
    p_yes = E_FLOOR + 10 ** (I_YES + G_YES * x)
    truth = true_loss(c)
    dec = x - math.log10(FIT_HI)
    err[c] = abs(p_no - truth) / truth
    print(f"{c:>16.0e}{dec:>14.0f}{p_no:>15.3f}{p_yes:>13.3f}"
          f"{truth:>10.3f}{err[c]:>16.1%}")

print()
print("A fit that omits the floor predicts loss going to zero, and the error")
print("grows with every decade of extrapolation.")

print()
print()
print("What breaks the extrapolation in practice, beyond the functional form.")
print()
FACTORS = [
    ("benchmark contamination",     "the measured score, not the loss",
     "ch:ev-llm-benchmarks",  0.061, "inflates and flattens"),
    ("repeated training data",      "effective D below nominal D",
     "cite:lee2022dedup", 0.048, "the D term stalls"),
    ("reduced numerical precision", "an effective-parameter penalty",
     "cite:kumar2024precisionscaling", 0.037, "the N term stalls"),
    ("distribution shift at eval",  "a different loss surface",
     "ch:ops-observability", 0.029, "the fit does not apply"),
    ("data exhaustion",             "D cannot be bought at any price",
     "--",                0.055, "the budget stops splitting"),
]
print(f"{'factor':>30}{'what it changes':>36}{'where':>32}{'loss shortfall':>17}")
print("-" * 115)
shortfall = 0.0
for name, what, where, gap, effect in FACTORS:
    shortfall += gap
    print(f"{name:>30}{what:>36}{where:>32}{gap:>17.3f}")
print("-" * 115)
print(f"{'TOTAL':>30}{'':>36}{'':>32}{shortfall:>17.3f}")

PRED = true_loss(1e26)
print()
print(f"a fit predicts {PRED:.3f} at 1e26; these five together leave"
      f" {PRED + shortfall:.3f}")
print(f"which is the loss the curve reaches at {10 ** ((-(PRED + shortfall - E_FLOOR) / A_RED) ** 0 * 0):.0f}"
      if False else
      f"a shortfall of {shortfall / (PRED - E_FLOOR):.1%} of the reducible loss at that budget")

print(f"""
The first table is one training run, scored four ways, with **no threshold anywhere in the
generating process**. Per-token accuracy is a smooth logistic in log-compute; the loss is a
smooth power law with a floor.

Raise that smooth per-token accuracy to the fifth power and you get a curve that spends four
orders of magnitude near zero and then climbs. Raise it to the twentieth -- which is what
"the answer must be exactly right" means for a twenty-token answer -- and it spends six.

The jumpiness table quantifies it. Measured as the largest single step divided by the median
step, `loss` scores {jump['loss']:.1f} and 20-token exact match scores {jump['em20']:.1f} --
**a factor of {jump['em20'] / jump['loss']:.0f} in apparent discontinuity, from the same run**
(eq:discontinuity-is-a-property-of-the-metric).

The onset table is the practical consequence and the reason this matters for planning. Asked
"when did this capability appear", `loss` answers {onset['loss'][0]:.0e} and `em20` answers
{onset['em20'][0]:.0e} -- **{math.log10(onset['em20'][0] / onset['loss'][0]):.0f} orders of
magnitude apart**, on identical data.

That is ch:ev-why-hard' `metric-choice-manufactures-the-finding` and
`discontinuity-hides-progress` arriving in the scaling literature, and it has a specific cost: a
team measuring only exact match sees nothing for four orders of magnitude and concludes the
approach does not work, while the per-token signal was improving throughout. The fix is the
cheap one from that chapter -- keep a continuous metric alongside the binary one -- and it is
worth more here than anywhere else in the book, because the budgets involved are enormous.

The extrapolation section is the second failure and the more expensive one.

Fit a pure power law -- no floor term -- over {FIT_LO:.0e} to {FIT_HI:.0e}, two decades where the
reducible part dominates, and it fits well. Use it at {1e27:.0e}, six decades out, and it is
{err[1e27]:.0%} wrong; at {1e29:.0e}, {err[1e29]:.0%}.

**The error grows with the log-range and it grows in one direction**
(eq:extrapolation-error-grows-with-the-log-range). A fit without a floor term predicts loss
approaching zero, which no model of a stochastic process should predict, and the same fit
*with* a floor term tracks the truth across the whole range.

The distinguishing question is not statistical. It is whether the functional form contains the
irreducible entropy of the data, and a two-decade window where that term is small will not tell
you.

The last table is what breaks the extrapolation for reasons outside the functional form
entirely. Benchmark contamination changes the measured score without changing the model
(ch:ev-llm-benchmarks). Repeated data means effective `D` is below nominal `D`
(cite:lee2022dedup). Reduced precision imposes an effective-parameter penalty
(cite:kumar2024precisionscaling). And data exhaustion means the budget cannot be split the way
the optimum requires, at any price.

Together they leave {shortfall:.3f} of loss on the table at 1e26 -- **{shortfall / (PRED - E_FLOOR):.0%}
of the reducible loss remaining at that budget**. Every one of them is a property of the
pipeline rather than of the scaling relationship, and not one of them appears in the fit.

**A scaling law predicts what a clean run would do**, and the gap between that and what your run
does is the part you control.""")
```

Here is its output. One run, scored several ways, then the jumpiness of each score:

```
   training FLOPs   per-token accuracy      loss   exact match, 5 tokens   exact match, 20 tokens
-------------------------------------------------------------------------------------------------
            1e+18               0.0759     6.069                0.000003               0.00000000
            1e+21               0.3486     3.191                0.005151               0.00000000
            1e+23               0.6514     2.425                0.117243               0.00018895
            1e+25               0.8670     2.050                0.489988               0.05764215
            1e+27               0.9579     1.866                0.806545               0.42316988

                    metric    largest step / median step              reads as
------------------------------------------------------------------------------
                      loss                           4.2                kinked
        per-token accuracy                           1.7                smooth
                      em20                        1152.9              emergent
```

**277× more apparent jumpiness, from the same run**
({{eq:discontinuity-is-a-property-of-the-metric}}). Loss reads as "kinked", per-token accuracy
as "smooth", and 20-token exact match as "emergent". Yet nothing in the run changed.

Next, when each metric says the skill appeared. "5% of final" is when the metric has made 5% of
its total progress; "50% of final" is the halfway point:

```
                    metric     5% of final    50% of final    decades between them
----------------------------------------------------------------------------------
                      loss           1e+19           1e+20                       1
        per-token accuracy           1e+18           1e+22                       4
                      em20           1e+25           1e+27                       2
```

The two metrics name budgets **6 orders of magnitude apart** as the onset. That is a factor of a
million in compute, from the same data.

Next, the extrapolation test. A fit made over two decades is used further and further out:

```
    predicted at   decades out   no-floor fit    floor fit     truth   no-floor error
-------------------------------------------------------------------------------------
           1e+23             2          2.120        2.425     2.425           12.6%
           1e+25             4          1.423        2.050     2.050           30.6%
           1e+27             6          0.955        1.866     1.866           48.9%
           1e+29             8          0.641        1.776     1.776           63.9%
```

**48.9% wrong six decades out**, and always too hopeful
({{eq:extrapolation-error-grows-with-the-log-range}}). The no-floor fit predicts a loss lower
than the truth every time. The fit with a floor matches the truth.

Finally, the practical problems that the fit cannot see:

```
                        factor                     what it changes                           where   loss shortfall
-------------------------------------------------------------------------------------------------------------------
       benchmark contamination    the measured score, not the loss                ch:ev-llm-benchmarks            0.061
               data exhaustion     D cannot be bought at any price                              --            0.055
        repeated training data         effective D below nominal D               cite:lee2022dedup            0.048
   reduced numerical precision      an effective-parameter penalty  cite:kumar2024precisionscaling            0.037
-------------------------------------------------------------------------------------------------------------------
                         TOTAL                                                                                0.230
```

**0.230 of loss left on the table — 91% of the reducible loss at that budget.**

## 10. Production Considerations

Read a scaling law as a rule for splitting a budget. Before you trust an exponent pair from a
paper, fit it yourself on your own training runs. The split is what you are really buying, and it
moves by 27× across fits that all look reasonable.

Always include a floor term. It costs you only one extra number in the fit. It recovers the true
exponent. And leaving it out pushes every long-range forecast in the same hopeful direction.

Report reducible loss, not just loss. Reducible loss is the loss minus the floor. A headline
change of 3% could mean the part that responds to compute was cut in half. Or it could mean
nothing at all. The raw number cannot tell you which.

Before you fix the model size, compute the inference-aware optimum. Use a forecast of serving
volume — how much the model will be used — that you are willing to defend. The training-optimal
answer is wrong by 13.7× at consumer scale.

Keep a continuous metric next to every right-or-wrong one, starting from the smallest scale you
run. This is {{ch:ev-why-hard}}'s cheapest advice, and it is worth the most here.

Never say a skill is absent based only on a thresholded metric. In {{sec:9-practical-example}},
six orders of magnitude separated the two onsets.

Budget for the pipeline losses separately. Contamination, repeated data, precision and
distribution shift are worth 91% of the remaining reducible loss. None of them appears in the
fit.

## 11. Common Mistakes

**Treating a scaling law as a forecast.** It is a rule for splitting a budget, and it has a
floor. It does not promise where things will end up.

**Fitting without a floor term.** You get the wrong exponent, and the fit predicts that loss will
reach zero.

**Optimising the training run on its own.** Serving cost grows with the product's success, not
with the training run.

**Reading a thresholded curve as a claim about the model.** The power applied by the metric is
doing the work, not the model.

**Deciding an approach fails because an exact-match curve is flat.** In this chapter's example,
it stayed flat for four orders of magnitude while the signal underneath kept improving.

**Quoting loss without its floor.** At large budgets, the reported number is 94.2% floor.

**Assuming the exponents carry over to your setup.** They were fitted on one range and one
pipeline. They may not hold for yours.

## 12. Failure Modes

These are ways real projects go wrong.

**A project cancelled at $10^{22}$ FLOPs.** Exact match reads zero, so the team gives up. But
per-token accuracy was already at 0.50 — the model got half of each word right.

**A six-decade forecast built on a two-decade fit.** It is 48.9% too hopeful, and someone uses it
to justify a large spending plan.

**A consumer product served by a training-optimal model.** The 13.7× overspend shows up later, as
a shocking bill for running the model.

**Effective $D$ far below nominal $D$.** The training data has many repeats. So the data term
stops improving, even though the budget keeps growing.

**A benchmark that hits its top score before the trend stops.** This is
{{eq:headroom-sets-benchmark-lifespan}}. The scaling study ends where the measuring tool runs out,
not where the progress does.

**A drop in numerical precision that quietly changes the exponent.** This is
{{cite:kumar2024precisionscaling}}'s penalty on effective parameters. The team wrongly blames the
data for it.

## 13. Alternatives

**Fit $L(C)$ directly instead of $L(N, D)$.** That means fitting loss against total compute
only, without separating model size and data. It is cheaper. It is enough if you never need the
split. But the split is exactly what the law is most useful for. So in most cases this saving is
false.

**A ladder of small runs, with a planned allowance for extrapolation error.** Fit on three
decades of budget, predict one decade further, then fit again. The error table gives you an honest
measure of your uncertainty.

**Optimise for a downstream metric instead of loss.** A *downstream metric* is a score on a real
task, like answering exam questions. It is attractive, but much noisier. And the
thresholded-metric result tells you that the shape of that target partly comes from the scoring
rule.

**Make serving more efficient instead of shrinking the model.** *Distillation* (training a small
model to copy a big one), *quantisation* (storing numbers with fewer digits) and *sparsity*
(skipping many of the calculations) all reduce the $2N$ serving cost. They do this without
changing the training decision. They work together with the inference-aware optimum rather than
replacing it.

**Refuse to extrapolate at all.** This is a defensible choice beyond three or four decades. But it
leaves the planning question unanswered, instead of answered badly.

## 14. Evaluation

Here is how to check your own scaling work.

Fit your own exponents on a ladder of small runs. Do it twice: once with a floor term and once
without. Compare the split each fit recommends. The gap between them is your uncertainty about
how to divide the budget.

Compute the reducible loss at each checkpoint, and report it next to the loss. Track how its
share changes from one model generation to the next.

Score every study of a skill with at least one continuous metric and one thresholded metric.
Report the onset each one gives. Where they differ by orders of magnitude, say so clearly.

Hold back one decade of compute when you fit. Predict into that decade, and record how wrong you
were. That number tells you how far your forecasts can be trusted. Almost nobody measures it.

Measure effective $D$ against nominal $D$. Do this by removing duplicates and counting again. The
gap feeds straight into the fit.

## 15. Advanced Concepts

The formula treats $N$ and $D$ as if they told you everything that matters about a model and a
dataset. In statistics terms, it treats them as *sufficient statistics*. Neither one really is.
Two models with the same number of parameters but different designs sit on different curves. The
same is true of two datasets with the same number of tokens but different contents. The formula
works well across a wide range. That tells you these effects are small in the cases studied. It
does not tell you they are absent. The honest reading is this: a scaling law is fitted to a
*family* — one design, one pipeline, one mix of data — and it only carries over within that family.
{{cite:kumar2024precisionscaling}}'s result shows this most clearly. Change the numerical
precision, and $N$ stops being the right thing to count.

The inference-aware optimum in {{sec:9-practical-example}} assumes you know the serving volume in
advance. You do not. The correct approach treats it as a decision under uncertainty. You choose $N$
to minimise the *expected* (average) total cost over all the ways adoption might turn out. The
serving cost grows in a straight line with $T$, while the training cost does not. For a fixed $T$,
the total cost is *convex* in $N$ — shaped like a bowl, with one lowest point. Taking the average
over outcomes pulls the best choice toward the smaller models that suit the high-$T$ cases, where
the product is a big hit. **A model sized for the middle outcome is too large.** That is a
stronger statement than the chapter's table makes, and it follows directly from it. In plain
words: when you are unsure how popular the product will be, lean toward a smaller model.

There is a subtle point in the thresholded-metric argument that is worth stating, because people
often push the conclusion too far. Showing that a smooth process *can* produce a jumpy-looking
metric does not show that every jump you see is fake. It shows that the jump is not *evidence* of
a jump inside the model. That is a weaker claim, and a more useful one. To tell the two apart,
you need a continuous metric on the same runs. Where people have done this, the smooth reading
has usually won. But "usually" matters in that sentence. A system whose *internal* behaviour
really does change in kind at some scale would produce exactly the same picture.

Finally, the extrapolation result says something about how these forecasts should be reported.
The error is not balanced and not random. Its direction is known, and it grows with range in a
known way. So a forecast should be reported as a one-sided limit — "no better than this" — rather
than as a single number with equal error bars on both sides. And the span of the fitted range
should be printed next to every extrapolated number. Neither practice is standard today. Both
cost nothing.

## 16. Connection to Previous Chapters

{{eq:metric-choice-manufactures-the-finding}} from {{ch:ev-why-hard}} is the whole jumpiness
result: one run, four metrics, and a **277×** spread in how sudden the change looks.

{{eq:discontinuity-hides-progress}} from the same chapter is the cost. Four orders of magnitude of
real improvement stayed invisible under 20-token exact match.

{{eq:contamination-inflates-and-flattens}} from {{ch:ev-llm-benchmarks}} is the largest single
pipeline loss here, at **0.061**. It is also the only one that corrupts the measurement rather
than the model.

{{eq:headroom-sets-benchmark-lifespan}} from the same chapter explains why the test used to watch
a scaling trend usually maxes out before the trend itself stops.

## 17. Exercises

1. Derive the condition for the best split. Show that it does not depend on $A$, $B$ or $E$.

2. Pick an exponent pair. Compute the cost of one halving of the reducible loss. Check your answer
   against $2^{1/a + 1/b}$.

3. Generate a curve with a known floor. Fit a power law to a two-decade window of it, once with a
   floor term and once without. How far out does the no-floor fit stay within 10% of the truth?

4. Make your own forecast of serving volume. Compute the inference-aware optimum for it. Then
   compute how much you would overspend by using the training-optimal model.

5. Take a skill curve that you believe jumps suddenly. Score it again with a continuous metric.
   What happens to the onset?

6. Extend the uncertainty argument from {{sec:15-advanced-concepts}}. Suppose your adoption
   forecast follows a log-normal distribution (a spread where most outcomes are modest but a few
   are huge). How much smaller is the model that minimises expected cost than the model that is
   best for the middle outcome?

## 18. Interview Questions

1. What does a scaling law actually tell you how to do?

2. Why did the recommended model size for a given budget change, even though nobody found a new
   ability?

3. Our loss improved 3% this generation. Is that a lot?

4. We are deploying to fifty million users. Does that change the model size?

5. This skill appeared suddenly at a certain scale. How would you check that claim?

6. We fitted over two decades and projected six. How wrong are we likely to be, and in which
   direction?

## 19. Research Questions

1. How much of a fitted exponent pair carries over between different families of model design?
   What can you measure in advance that predicts whether it will carry over?

2. Can you predict effective $D$ under repetition from how much duplication a dataset contains,
   without actually running the training?

3. What fraction of reported emergent abilities survive when you score the same runs again with a
   continuous metric?

4. Across published scaling studies, how does extrapolation error actually grow with the
   log-range?

## 20. Chapter Summary

A scaling law is a rule for splitting a budget, but people read it as a forecast. And it is
measured with scoring rules that create their own shapes.

As an allocation rule, it is decisive but narrow. The best split depends on the exponents and
nothing else. Two reasonable exponent pairs differ by **27×** in tokens per parameter —
**325.0** against **11.9** ({{eq:scaling-exponents-set-allocation-not-the-ceiling}}). Refitting
the slope is what changed the industry's recommended model size. It was not a discovery about
learning. Each halving of the reducible loss costs **86×** the compute of the last, and the
exponents alone set that number. Across eight orders of magnitude, the floor's share of the
reported loss rises to **94.2%**. So the exponents control a shrinking fraction of the number
people quote.

It is also a claim about a training run, not about a whole system. Add the $2NT$ serving cost,
and the best model shrinks by **8×** from research volume to consumer volume. Using the
training-optimal model instead costs **13.7×** at consumer scale
({{eq:the-training-optimum-is-not-the-deployment-optimum}}). That is the argument for training
smaller models past the training-optimal point, on purpose.

The measurement half is sharper. One run with no threshold anywhere in it scores **4.2** for
jumpiness on loss and **1152.9** on 20-token exact match. That is **277×** more apparent
jumpiness. The two metrics place the onset **6 orders of magnitude apart**
({{eq:discontinuity-is-a-property-of-the-metric}}). A team watching only the right-or-wrong metric
sees nothing for four decades, while the real signal improves the whole time.

A two-decade fit without a floor term is **12.6%**, **30.6%**, **48.9%** and **63.9%** wrong at
two, four, six and eight decades out. It is always wrong in the hopeful direction
({{eq:extrapolation-error-grows-with-the-log-range}}). The same data fitted with a floor term
recovers the true exponent exactly.

Then there are the losses that are not in the fit at all: contamination, data exhaustion,
repetition, precision and distribution shift. Together they are worth **0.230** of loss at
$10^{26}$. That is **91%** of the reducible loss remaining there.

One idea runs through the whole chapter. **The law describes a clean run, on a fitted family, over
a fitted range.** Every practical question depends on something the law does not contain: how to
split the budget, how big to make the model, whether a skill has appeared, how far to project.
That is not a criticism of scaling laws. It is what makes them usable. They are precise about the
one thing they model, and the rest is up to you.

Carry these forward: **the exponents allocate, the floor limits**, and **check the metric before
believing the shape**.

## 21. Further Reading

- {{cite:kaplan2020scaling}} — the study that turned "how should I spend my compute?" into a
  question you answer by fitting a curve.
- {{cite:hoffmann2022chinchilla}} — the refit that changed the recommended split for a fixed
  budget.
- {{cite:wei2022emergent}} — describes skills that seem to appear suddenly as models grow.
- {{cite:schaeffer2023mirage}} — argues that the sudden shape belongs partly to the metric, not
  the model.
- {{cite:kumar2024precisionscaling}} — shows numerical precision acting as a term in the scaling
  relationship.
- {{cite:lee2022dedup}} — on duplicated data, and the gap between the data you count and the data
  that really helps.
