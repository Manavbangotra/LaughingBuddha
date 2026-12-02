---
id: aids-autonomous
number: 181
part: XX
tier: full
status: draft
requires: [search-must-be-scored-off-search, agent-errors-correlate,
           review-does-not-scale, redundancy-needs-independence]
provides: [self-judging-measures-correlation, accuracy-is-not-independence,
           correlated-panels-are-one-judge, generation-scales-verification-does-not,
           volume-overflows-the-filter, attention-is-a-commons]
citations: [lu2024aiscientist, testini2025dsautomation, chan2024mlebench,
            cemri2025mast, du2023debate]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Explain why a *self-judged* pipeline's acceptance rate measures correlation, not
  quality. A self-judged pipeline is one where the same kind of AI that writes the
  work also grades it.
- Say why a reviewer's reported accuracy does not let you trust its verdicts on
  the work of its own generator (the AI that wrote the work).
- Show why two obvious fixes both fail: making a correlated judge better, and
  adding more such judges.
- Price the *verification* half of an automated research pipeline (checking the
  work) separately from the *generation* half (producing it).
- Explain why reviewer attention behaves like a *commons* — a shared resource,
  like a town's grazing field, that gets used up when too many people draw on it.

## 2. Why This Matters

{{cite:lu2024aiscientist}} built the most complete public attempt at automating a
whole research loop. The system comes up with ideas, writes code, runs
experiments, makes figures, writes the paper, and then runs a simulated review.
It does all this for **under \$15 per paper**. The authors showed it working on
three topics: diffusion modelling, transformer language modelling and learning
dynamics.

Its headline claim comes with a small clause. This book has spent nineteen parts
building the tools to judge that clause. The system produces papers that pass a
top conference's acceptance bar **as judged by the authors' own automated
reviewer**. The authors report that this reviewer agrees with human reviewers
almost as well as humans agree with each other.

{{ch:as-failures}} showed that agents which share a base model, a prompt lineage
(prompts descended from the same original) and a context make *correlated* errors.
That means they tend to make the same mistakes at the same time. A generator and a
judge built from the same model share all three. So the real question is not
whether the judge is accurate. It is whether the judge's errors are independent of
the generator's errors.

{{sec:9-practical-example}} measures what happens when they are not independent.
As the *shared bias* between them rises (how much their blind spots overlap), the
pipeline's acceptance rate climbs from $32.7\%$ to $84.2\%$. Meanwhile, the share of
output that is actually sound stays at $14.5\%$ the whole time. In plain words: the
grade goes up and the work does not get any better.
**A self-judged pipeline's acceptance rate measures the correlation between its
generator and its judge** ({{eq:self-judging-measures-correlation}}).

Two obvious responses both fail. First, make the judge better. Raising the judge's
*specificity* (how often it catches a flawed paper) from $70\%$ to $99\%$ lifts
*precision* (the share of accepted papers that are really sound) from $16.6\%$ to
$39.6\%$ when shared bias is high. With an independent judge, the same change lifts
it from $37.5\%$ to $94.3\%$ ({{eq:accuracy-is-not-independence}}). So the problem
is not a lack of accuracy. Second, add judges. Seven correlated judges reach
$20.4\%$ precision, against one judge's $17.6\%$
({{eq:correlated-panels-are-one-judge}}). That is the aggregation result from
{{ch:as-failures}}, unchanged: votes that share the same bias do not add up.

The second half of the chapter takes the *volume* argument seriously. The argument
says: if each paper is cheap, make many and keep the good ones. This is the
*redesign gap* named by {{cite:testini2025dsautomation}}, which the earlier
listings in this book cannot see. The chapter then finds where the argument
breaks. Generation costs \$15. Independent verification costs about
**\$2{,}000 per usable result**
({{eq:generation-scales-verification-does-not}}). The famous figure prices only
the half that got cheap. It is like quoting the price of the ingredients and
calling it the price of the restaurant meal.

## 3. Prerequisites

You need {{eq:agent-errors-correlate}} and {{eq:redundancy-needs-independence}}
from {{ch:as-failures}}. This chapter applies those results to a generator and its
own reviewer.

You need {{eq:search-must-be-scored-off-search}} from {{ch:aids-automl}}.
Self-judging is the most extreme case of it: the search grades itself.

You need {{eq:review-does-not-scale}} from {{ch:mcp-production}}. It returns here as
the limit on how much of the only working kind of verification you can do.

You need the boundary rule from {{ch:aids-agentic-eda}}. This chapter's conclusion
is a larger-scale version of it.

## 4. Intuitive Explanation

The pipeline really is impressive. It reads the research literature, proposes a
*hypothesis* (an idea to test), writes code, runs experiments, makes figures,
drafts a paper and reviews the result. It does all of it end to end, with nobody
watching, for the price of a cheap lunch.

Then it reports how good its output is. The reporting is where the trouble starts,
because the reviewer is built from the same model as the writer.

Think about what that means. A language model has typical strengths and typical
blind spots. There are kinds of reasoning it does well. There are kinds of error it
makes again and again without noticing. When it writes a paper, its flaws come from
its blind spots. Those are, by definition, the mistakes it makes.

When it reviews a paper, it catches the errors it is good at seeing. And those
are, by definition, not the errors it makes.

So the reviewer is not a bad reviewer. On a random paper written by someone else,
it might be excellent. The authors' near-human agreement figure was probably
measured on papers like that. But on papers written by *itself*, it is weak in
exactly the places where it needs to be strong. It is like proofreading your own
essay: you skip over the same mistakes you made when writing it.

{{sec:9-practical-example}} shows the acceptance rate rising with shared bias
while the true quality does not move at all. The number the pipeline reports is a
measure of how much the writer and the reviewer have in common.

That has a sharp consequence for how you read a reviewer's accuracy figure.
Agreement with humans is measured on some set of papers. It does not carry over to
the set of papers the generator produces. Why not? Because the generator writes
the kind of papers its model finds natural. Those are exactly the papers where its
blind spots sit.

Two fixes come to mind, and neither works.

**Make the reviewer better.** When shared bias is high, a large gain in specificity
buys little. The extra accuracy goes to errors that were already being caught. You
cannot fix a blind spot by looking harder.

**Use several reviewers.** They come from the same family. So they share the blind
spot with each other as well as with the generator. Seven of them barely beat one.
That is the finding from {{ch:as-failures}}: correlated votes are one opinion said
several times.

What works is independence: a different model family, or a human. You do not need
a better judge. You need a judge that is *wrong in different ways*.

Then comes the second question. It is the more interesting one about money.

At \$15 a paper, you do not make just one. You make a thousand and keep the good
ones. This is a real argument. {{cite:testini2025dsautomation}} names it as a gap in
how people evaluate automation. The field measures *substitution*: doing the same
work faster. It ignores *redesign*: doing a different shape of work because the
costs have changed. Every listing in this part so far prices a fixed workload done
faster. None of them can see this.

So take it seriously. {{sec:9-practical-example}} generates ten thousand results
and finds more sound results than when it generates ten — really more. The
precision stays around the same $18\%$. Volume works, in the sense that the number
of good results grows.

The problem is the filter. To keep the good ones, you have to find the good ones.
The cheap filter is the correlated one. The filter that works is independent
review, and that costs a person's time. Time does not get cheaper just because
generation did.

The listing puts unlimited expert review at about \$2,000 per sound result. That
may still be worth paying. But it is a very different claim from "\$15 a paper".

And expert review is not unlimited. With a fixed number of reviews available,
volume overflows the capacity. The overflow ships without review. So precision
*falls* as generation rises. Worse, reviewer attention is a commons. Flooding a
review system weakens the filter everyone depends on — including the pipeline's
own future runs.

## 5. Formal Explanation

**Self-judging.** Say generated work is sound with probability $\pi$. A judge
accepts sound work with *sensitivity* $s$ (the rate at which it says yes to good
work). It detects flaws with specificity $\sigma$, but only *for flaws that are
independent of its own blind spots*. Model how visible a flaw is to the judge as
$V \sim \mathcal{N}(-\lambda\rho, 1)$. In words: visibility is a bell curve whose
centre is pushed down by the shared bias. Here $\rho$ is the shared bias between
generator and judge. And $\lambda$ sets how far shared bias pushes flaws into the
blind region. The judge spots a flaw when its visibility is above a threshold,
$t = \Phi^{-1}(1-\sigma)$. Then:

$$\Pr[\text{detect} \mid \text{flawed}] = 1 - \Phi(t + \lambda\rho)$$

This detection rate goes down as $\rho$ goes up. The acceptance rate is:

$$A(\rho) = \pi s + (1-\pi)\Phi(t + \lambda\rho)$$ (eq:self-judging-measures-correlation)

The first term is sound work accepted. The second is flawed work that slipped
through. **$A$ goes up with $\rho$, but the true sound fraction $\pi s$ does not change
with it.** So the reported number moves with the correlation and not with the
quality.

**Why accuracy does not substitute for independence.** Take precision,
$P = \pi s / A$ — the share of accepted work that is sound. Ask how it changes as
you raise $\sigma$:

$$\frac{\partial P}{\partial \sigma}\Big|_{\rho} \propto \phi(t)\,\frac{\partial t}{\partial \sigma} \cdot \frac{\phi(t+\lambda\rho)}{\phi(t)}$$ (eq:accuracy-is-not-independence)

The ratio $\phi(t+\lambda\rho)/\phi(t)$ shrinks as $\rho$ grows. **Improvements in
specificity are weakened by exactly the factor that shared bias brings in**
({{eq:accuracy-is-not-independence}}). So the payoff from a better judge of the
same family falls as the correlation rises.

**Panels.** Now take $k$ judges. They share bias $\rho$ with the generator and with
each other. So their detections are positively correlated, and the majority vote
acts like fewer judges than you have. Its *effective size* is the one from
{{ch:as-failures}}, $k_{\text{eff}} \approx 1 + (k-1)(1-\rho)$. When rho reaches 1,
the panel behaves like one judge:

$$\lim_{\rho\to 1} P_{\text{panel}}(k) = P_{\text{panel}}(1) \quad \text{for all } k$$ (eq:correlated-panels-are-one-judge)

In words: with fully shared bias, any number of judges gives the same precision as
one.

**Generation versus verification.** Say generation costs $c_g$ per item and
independent verification costs $c_v$ per item. Verification detects a fraction
$d$ of flaws. You produce $n$ items and verify all of them. You get
$n\pi s$ sound results at a cost of $n(c_g + c_v)$. So:

$$\text{cost per sound result} = \frac{c_g + c_v}{\pi s}$$ (eq:generation-scales-verification-does-not)

Now $c_v \gg c_g$: verification costs far more than generation. The cost $c_v$
is set by human time, while $c_g$ falls as compute gets cheaper. So
**the ratio $c_v/c_g$ grows over time.** In the long run, the cost per usable result
is almost all verification.

**Capacity.** Say you can verify $K$ items, and you generate more than that,
$n > K$. Then only a fraction $K/n$ gets filtered, and the rest ships raw:

$$P(n) = \frac{\pi s}{\pi s + (1-\pi)\big[(1 - K/n) + (K/n)(1-d)\big]} \;\xrightarrow[n\to\infty]{}\; \pi s$$ (eq:volume-overflows-the-filter)

**Precision falls back to the unfiltered rate as volume grows.** The filter's effect
disappears. Not because the filter stopped working, but because most output no
longer passes through it. Think of one ticket inspector on a train that keeps
adding carriages.

**And the commons.** Say there are $R$ reviewers. Use the decay from
{{eq:habituation}}: reviewers get worse at spotting flaws as their load grows. Then
each item's detection rate is $d(n) = d_0/(1 + n/(R h))$. Here d-zero is the
rested detection rate and h sets how fast attention fades. The total number of
flaws caught is:

$$C(n) = n\,(1-\pi)\,\frac{d_0}{1 + n/(Rh)} \;\longrightarrow\; (1-\pi) d_0 R h$$ (eq:attention-is-a-commons)

**It has a ceiling, whatever $n$ is.** A review system catches a fixed number of
flaws per period. Extra volume just takes a share of a constant resource. And the
loss falls on everyone who uses that system, not only on the producer.

## 6. Mathematical Foundation

Three lessons come out of the formulas.

**The reported number depends on the wrong variable.** From
{{eq:self-judging-measures-correlation}}, $\partial A/\partial \rho > 0$ and
$\partial(\pi s)/\partial \rho = 0$. In words: the acceptance rate rises with
shared bias, and true quality does not move with it at all. That is unusually
clean. The metric responds to something *orthogonal* (unrelated) to what it claims
to measure. So you can push it up without touching quality. Anything that made the
generator and judge more alike would do so — for example, training each on the
other's output.

**Accuracy and independence are not substitutes.** The weakening factor in
{{eq:accuracy-is-not-independence}} means the two multiply, rather than add. If
independence is zero, no amount of accuracy makes up for it. There is no
specificity at which a fully correlated judge becomes good enough.

**In the long run, verification cost dominates.** From
{{eq:generation-scales-verification-does-not}}, the cost per usable result tends to
$c_v/(\pi s)$ as $c_g \to 0$. **Cutting generation cost to zero leaves the cost per
usable result almost unchanged.** That is the sharpest way to say why the \$15
figure describes only half the system.

## 7. Internal Mechanics

### 7.1 The circularity, drawn

```mermaid {#fig:self-judging caption="A generator and a judge from one model family. The flaws the generator produces are drawn from the region the judge cannot see, because both are properties of the same model."}
flowchart TD
    MF[one model family] --> G[generator]
    MF --> J[judge]
    G -->|"flaws drawn from<br/>the family's weak regions"| W[the work]
    W --> J
    J -->|"catches flaws in<br/>the family's strong regions"| V[verdict]
    V --> R["reported acceptance rate"]
    MF -.->|"determines both,<br/>identically"| R
```

The dotted edge is the whole diagram. The reported number depends on the model
family twice. Once through what gets written, and once through what gets caught.
So you cannot read it as evidence about either one.

### 7.2 What "near-human agreement" does and does not establish

{{cite:lu2024aiscientist}} reports that its automated reviewer scores papers about
as well as humans do. That is a real result, and you should take it at face value.
But it is measured on the wrong set of papers for the claim it supports.

Reviewer agreement is measured on some *corpus* (collection) of papers. Usually
these are human-written papers whose outcomes are known. The generator produces
papers from a different *distribution* — a different mix of kinds of paper. It
writes the ones its own model finds natural.

So carrying the figure over needs an assumption nobody states: **that the
reviewer's accuracy on human-written papers predicts its accuracy on its own
family's papers.** {{eq:self-judging-measures-correlation}} says the opposite. The
generator's output piles up exactly where the judge is weakest.

Testing this is easy and worth doing. Measure how well the automated reviewer
agrees with human reviewers *on the pipeline's own output*, not on a general
corpus. That number would back up the claim. As far as this chapter's sources
report, it has not been published.

### 7.3 Where independence can come from

There are three sources. They are listed in decreasing order of independence and
cost. Execution comes first.

**Execution.** This is by far the strongest, and the most useful practical note in
this chapter. An experiment's code either runs and produces the numbers the paper
claims, or it does not. That check does not depend on any model. For research done
on computers, this check is available. And it grades the part of the claim most
likely to be wrong.

**A different model family.** This is weaker than it looks. Models trained on
overlapping data with similar goals share more than their makers' differences
suggest. Still, it is much better than the same family, and it is cheap.

**Human expert review.** The real thing. In {{sec:9-practical-example}} it costs
\$340 per review, and it is limited by {{eq:review-does-not-scale}}.

This ordering suggests how to deploy them. Check by machine whatever a machine can
check. Use a different model family for what a machine cannot. Spend human review
on what is left. That is the check-strong-build-weak rule from {{ch:aids-stack}},
applied to the whole pipeline.

### 7.4 The redesign argument, taken seriously

You could read this chapter as dismissing volume. That would be wrong. The third gap
in {{cite:testini2025dsautomation}} is real, and this book has mostly missed it.

Say testing a hypothesis costs \$15 instead of three weeks. The right response is
not to test the same hypothesis faster. It is to test hypotheses that were never
worth three weeks. Think of the long list of "probably nothing, but worth a look"
ideas. They have always been left undone, because the fixed cost was more than
their expected value.

That is a genuine change in what is possible. The first table in
{{sec:9-practical-example}} supports it: ten thousand generations delivered far more
sound results than ten.

This chapter's argument is narrower. **The volume is only useful to the extent that
you can identify the good ones.** And identifying them is the half that did not get
cheap. Picture a pipeline that produces a thousand results and cannot tell which
forty are sound. It has produced a thousand *claims*, and that is worse than none.

Volume clearly does work where the verifier is mechanical. Examples are
hyperparameter studies, *ablations* (removing one part to see what it did),
replication attempts, and anything whose success test is a program you can run.
There the cheap-generation argument holds completely. It is the strongest case for
these systems.

### 7.5 The boundary rule, at scale

{{ch:aids-agentic-eda}} concluded that unconfirmed exploratory output must not cross
the boundary from the analyst to a decision-maker. The same rule applies here, with
higher stakes.

An automated pipeline's unverified output is a *draft*, and drafts are useful. The
danger is that a well-formatted paper does not look like a draft. It has figures and
a related-work section. It looks like a result, and people pass it around as one.

So the boundary has to be enforced by structure, not by habit. Label unverified
output in a way that survives copying. Carry the verification status with the
*artefact* (the file or paper itself). Use separate channels for verified and
unverified work. That is the provenance argument from {{ch:as-state-machines}},
in a research setting.

### 7.6 Why this degrades a shared resource

{{eq:attention-is-a-commons}} says a review system catches a limited number of flaws
per period, however much is submitted. That has a consequence beyond one
pipeline's quality.

Every unverified submission uses up reviewer attention that would otherwise go to
something else. Generating more does not refill it. So a pipeline that submits in
bulk weakens the filter for every other participant. And since its own future
submissions face the same weakened filter, it hurts itself too.

{{ch:mcp-production}} found the same structure in a registry: **a control whose cost
is paid per unit of volume does not scale, because volume is set by someone else.**
Here the "someone else" is a generator that got a thousand times cheaper.

This is the strongest argument for verification by machine rather than by humans.
It is also why the ordering in {{sec:7-internal-mechanics}} puts execution first.

### 7.7 The one number that would settle it

Everything in this chapter comes down to one number that nobody publishes. It is
worth saying exactly what the missing experiment is, because it is cheap.

Take the pipeline's own output — not a general corpus, not human-written papers.
Have independent human experts judge a sample of it. Compare their verdicts with
the automated reviewer's verdicts **on those same items.**

That single number backs up or knocks down every claim of the form "our system
produces work that passes an acceptance bar". It is not the same as reviewer
agreement on a general corpus. {{eq:self-judging-measures-correlation}} says why: the
generator's output sits in the region where the judge is weakest. So general
agreement is measured on the wrong mix of papers for the claim being made.

The experiment costs a few dozen expert reviews. It is rarely run, and the reason is
not cost. The reason is that only one outcome is pleasant. High agreement on the
pipeline's own output would be a strong result. It would settle the question in the
pipeline's favour. Low agreement would sink the headline claim. A measurement that
might force you to take back your main claim does not get put first in the queue.

That is a general lesson about self-evaluation, worth carrying beyond this chapter.
**When a system reports its own quality, ask what measurement would prove the
report wrong, and whether anyone ran it.** In {{ch:aids-automl}} that question was
"how big was the search?". In {{ch:aids-agentic-eda}} it was "how many comparisons?".
Here it is "how does your judge do on your own output?".

All three are the same question. What is the denominator, or the distribution, or
the correlation, that the reported number depends on but does not show? And in all
three cases, automation is what hid it from view.

## 8. Implementation

There are two listings. The first measures what a self-judged pipeline's acceptance
rate really tracks. The second prices generation and verification separately.

```python {tier=A name=self-judging-measures-correlation}
"""When the generator and the judge share a blind spot.

cite:lu2024aiscientist built an end-to-end research pipeline -- idea, code,
experiments, figures, paper, review -- at under $15 per paper, and reported that it
can produce work exceeding a top conference's acceptance threshold AS JUDGED BY ITS
OWN AUTOMATED REVIEWER, which the authors report achieves near-human agreement on
paper scores.

That last clause is the measurement problem, and this book has the apparatus to
price it. ch:as-failures found that agents sharing a base model, a prompt lineage
and a context have correlated errors. A generator and a judge built from the same
model share all three.

So the question is not whether the judge is accurate in general. It is whether the
judge's errors are independent of the generator's -- because a generator that
produces flaws of the kind its own model family cannot see is producing work its
own judge will certify (eq:self-judging-measures-correlation).

Correlation here means one specific thing: the more the generator and judge share,
the more the generator's flaws fall in the region the judge is blind to.
"""
import numpy as np
from math import erf, sqrt

rng = np.random.default_rng(4787)

M = 60000
P_GOOD = 0.18           # share of generated work that is genuinely sound
JUDGE_SENS = 0.80       # judge accepts sound work at this rate
JUDGE_SPEC = 0.78       # judge's detection rate on INDEPENDENT flaws
SHIFT = 1.9             # how far shared bias pushes flaws toward invisibility


def norm_ppf(p):
    """Inverse normal CDF by bisection -- no scipy needed."""
    lo, hi = -9.0, 9.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if 0.5 * (1 + erf(mid / sqrt(2))) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def run(rho, m=M, p_good=P_GOOD, sens=JUDGE_SENS, spec=JUDGE_SPEC, shift=SHIFT):
    """`rho` is how much the generator's flaws are drawn from the region its own
    judge cannot see. At rho=0 flaws are independent of the judge's blind spot;
    at rho=1 they sit squarely inside it.

    Returns (accept rate, precision among accepted, sound accepted,
    unsound accepted).
    """
    good = rng.random(m) < p_good
    # A flaw's visibility TO THIS JUDGE. Calibrated so that at rho = 0 the judge
    # detects `spec` of flaws; shared bias shifts the distribution downward.
    t = norm_ppf(1.0 - spec)
    vis = rng.normal(-shift * rho, 1.0, m)
    detected = vis > t

    accept = np.empty(m, dtype=bool)
    accept[good] = rng.random(int(good.sum())) < sens
    accept[~good] = ~detected[~good]

    tp = float((accept & good).mean())
    fp = float((accept & ~good).mean())
    acc = tp + fp
    return acc, (tp / acc if acc else 0.0), tp, fp


print(f"{M:,} generated papers, {P_GOOD:.0%} of them genuinely sound. The judge")
print(f"accepts sound work {JUDGE_SENS:.0%} of the time and detects {JUDGE_SPEC:.0%}")
print("of flaws that are independent of its own blind spots.")
print()
print(f"{'shared bias':>13}{'flaws caught':>14}{'accept rate':>13}"
      f"{'precision':>11}{'unsound accepted':>18}")
print("-" * 69)
tab = {}
for rho in (0.0, 0.2, 0.5, 0.8, 0.95):
    r = run(rho)
    t = norm_ppf(1.0 - JUDGE_SPEC)
    caught = 1 - 0.5 * (1 + erf((t + SHIFT * rho) / sqrt(2)))
    tab[rho] = r + (caught,)
    print(f"{rho:>13.2f}{caught:>14.1%}{r[0]:>13.1%}{r[1]:>11.1%}{r[3]:>18.1%}")

print()
print()
print("What the pipeline REPORTS against what is true. The reported figure is")
print("the acceptance rate; the true figure is the share that is sound.")
print()
print(f"{'shared bias':>13}{'reported accept':>17}{'actually sound':>16}"
      f"{'overstatement':>15}")
print("-" * 61)
for rho in (0.0, 0.2, 0.5, 0.8, 0.95):
    r = tab[rho]
    print(f"{rho:>13.2f}{r[0]:>17.1%}{r[2]:>16.1%}{r[0] - r[2]:>15.1%}")

print()
print()
print("An independent judge -- a different model family, or a human -- at the")
print("SAME nominal accuracy. Only the shared bias differs.")
print()
print(f"{'judge':>28}{'accept rate':>13}{'precision':>11}")
print("-" * 52)
ind = run(0.0)
dep = run(0.9)
print(f"{'independent (shared 0.00)':>28}{ind[0]:>13.1%}{ind[1]:>11.1%}")
print(f"{'same family (shared 0.90)':>28}{dep[0]:>13.1%}{dep[1]:>11.1%}")
print()
print(f"   Identical nominal sensitivity and specificity. Precision differs by")
print(f"   {(ind[1] - dep[1]) * 100:.1f} points, entirely because the errors line up.")

print()
print()
print("Making the judge more accurate does not rescue it, because the failure")
print("is not an accuracy failure.")
print()
print(f"{'judge specificity':>19}" + "".join(f"{'shared ' + format(r, '.1f'):>15}"
                                            for r in (0.0, 0.5, 0.9)))
print("-" * 64)
sp = {}
for s in (0.70, 0.85, 0.95, 0.99):
    row = tuple(run(r, spec=s)[1] for r in (0.0, 0.5, 0.9))
    sp[s] = row
    print(f"{s:>19.0%}" + "".join(f"{v:>15.1%}" for v in row))


def panel(rho, k, m=M, p_good=P_GOOD, sens=JUDGE_SENS, spec=JUDGE_SPEC,
          shift=SHIFT):
    """k judges vote and the majority decides. Judges from the same family share
    their blind spots WITH EACH OTHER as well as with the generator."""
    good = rng.random(m) < p_good
    t = norm_ppf(1.0 - spec)
    shared = rng.normal(-shift * rho, 1.0, m)      # the common component
    votes = np.zeros(m, dtype=np.int64)
    for _ in range(k):
        vis = np.sqrt(rho) * shared + np.sqrt(1 - rho) * rng.normal(0, 1, m) \
            - shift * rho * (1 - np.sqrt(rho))
        detected = vis > t
        a = np.empty(m, dtype=bool)
        a[good] = rng.random(int(good.sum())) < sens
        a[~good] = ~detected[~good]
        votes += a
    accept = votes > k / 2
    tp = float((accept & good).mean())
    fp = float((accept & ~good).mean())
    acc = tp + fp
    return acc, (tp / acc if acc else 0.0)


print()
print()
print("And a panel of judges, which is ch:as-failures' result arriving here")
print("unchanged: correlated votes do not aggregate.")
print()
print(f"{'judges':>9}" + "".join(f"{'shared ' + format(r, '.1f'):>15}"
                                 for r in (0.0, 0.5, 0.9)))
print("-" * 54)
pn = {}
for k in (1, 3, 7):
    row = tuple(panel(r, k)[1] for r in (0.0, 0.5, 0.9))
    pn[k] = row
    print(f"{k:>9}" + "".join(f"{v:>15.1%}" for v in row))

print(f"""
The first table's accept column rises and the sound column does not.

At zero shared bias the pipeline accepts {tab[0.0][0]:.1%} of what it generates; at
{0.95:.2f} shared bias it accepts {tab[0.95][0]:.1%}. The share that is actually
sound is {tab[0.0][2]:.1%} and {tab[0.95][2]:.1%} -- **the same number, because
nothing about the generator changed.**

What changed is how much the judge and the generator have in common. And the
accept rate, which is the number the pipeline reports, moved
{tab[0.95][0] - tab[0.0][0]:.1f} points on that alone.

**A self-judged pipeline's acceptance rate measures the correlation between its
generator and its judge, not the quality of its output**
(eq:self-judging-measures-correlation). That is a strong claim and the second table
is its direct statement: the overstatement grows from
{tab[0.0][0] - tab[0.0][2]:.1%} to {tab[0.95][0] - tab[0.95][2]:.1%} while the truth
sits still.

The third table isolates it cleanly. Two judges with **identical** nominal
sensitivity and specificity: an independent one delivers {ind[1]:.1%} precision, a
same-family one {dep[1]:.1%}. Nothing about their measured accuracy differs. Only
whether their errors line up with the generator's.

Which means a reported reviewer accuracy -- "our automated reviewer achieves
near-human agreement on paper scores" -- **does not license the conclusion that its
acceptances are sound**, because agreement is measured on a distribution of papers
that is not the distribution its own generator produces. The generator writes
papers of a particular kind, and the judge's competence on THAT kind is the only
relevant number.

The fourth table forecloses the obvious response. At {0.9:.1f} shared bias, driving
the judge's specificity from {0.70:.0%} to {0.99:.0%} moves precision from
{sp[0.70][2]:.1%} to {sp[0.99][2]:.1%}. Independent, the same improvement moves it
from {sp[0.70][0]:.1%} to {sp[0.99][0]:.1%}.

**Making the judge more accurate does not rescue it, because the failure is not an
accuracy failure.** A better reviewer of the same family is better at catching the
flaws it could already catch.

And the last table forecloses the second obvious response. Seven judges at zero
shared bias reach {pn[7][0]:.1%}; seven at {0.9:.1f} reach {pn[7][2]:.1%}, barely
above one judge's {pn[1][2]:.1%}.

That is ch:as-failures' result exactly -- correlated votes do not aggregate,
because they are one opinion restated -- and it means an ensemble of reviewers from
one model family is a reviewer.

The practical consequences are narrow and hard.

**An automated reviewer must be independent of the generator to license anything**,
which in practice means a different model family, a different prompt lineage, or a
human. Same-family review is useful for catching the errors a model makes
carelessly and useless for the errors it makes systematically -- and the systematic
ones are the ones that survive to the output.

**Report the accept rate alongside the shared-bias estimate, or do not report it.**
The number alone is uninterpretable.

**And treat "judged by our own reviewer" as an unverified claim** rather than a
weak one. It is not a low-quality measurement; it is a measurement of a different
quantity than the one being claimed.""")
```

The second listing asks what cheap generation actually buys.

```python {tier=A name=generation-scales-verification-does-not}
"""The economics of cheap generation, and what does not get cheaper.

cite:lu2024aiscientist reports under $15 per paper. At that price the natural move
is volume: generate a thousand, keep the good ones. That is
cite:testini2025dsautomation's third gap -- automation as REDESIGN rather than
substitution -- and it is a real argument that this book's earlier listings, which
all price a fixed workload done faster, cannot see.

This listing takes it seriously and finds where it breaks. Generation gets cheap.
Verification does not, because the only verification that works is the kind that
does not share the generator's blind spots -- and that means independent effort,
which is the thing whose cost is set by someone else's time
(eq:generation-scales-verification-does-not).
"""
import numpy as np

rng = np.random.default_rng(4831)

M = 40000
P_GOOD = 0.18
GEN_COST = 15.0             # dollars per generated result
CHEAP_VERIFY = 0.40         # a same-family automated review
CHEAP_PREC = 0.90           # its detection rate on flaws it can see
CHEAP_SHARED = 0.90         # ...but it shares the generator's blind spots
EXPERT_COST = 340.0         # an independent expert review, in dollars of time
EXPERT_DETECT = 0.82


def yield_of(n_generated, use_cheap=True, use_expert=False,
             expert_capacity=None, p_good=P_GOOD):
    """Returns (sound results delivered, unsound delivered, total cost,
    expert reviews consumed)."""
    good = rng.binomial(n_generated, p_good)
    bad = n_generated - good
    cost = n_generated * GEN_COST
    passed_good, passed_bad = good, bad

    if use_cheap:
        cost += n_generated * CHEAP_VERIFY
        # The cheap reviewer only catches flaws outside the shared blind spot.
        eff = CHEAP_PREC * (1.0 - CHEAP_SHARED)
        passed_bad = rng.binomial(passed_bad, 1.0 - eff)
        passed_good = rng.binomial(passed_good, 0.95)

    reviews = 0
    if use_expert:
        submitted = passed_good + passed_bad
        cap = submitted if expert_capacity is None else min(submitted,
                                                            expert_capacity)
        reviews = cap
        frac = cap / submitted if submitted else 0.0
        cost += cap * EXPERT_COST
        # Only the reviewed share is filtered; the rest passes unexamined.
        rev_bad = rng.binomial(passed_bad, frac)
        rev_good = rng.binomial(passed_good, frac)
        kept_bad = (passed_bad - rev_bad) + rng.binomial(
            rev_bad, 1.0 - EXPERT_DETECT)
        kept_good = (passed_good - rev_good) + rng.binomial(rev_good, 0.93)
        passed_good, passed_bad = kept_good, kept_bad

    return int(passed_good), int(passed_bad), float(cost), int(reviews)


print(f"Generation at ${GEN_COST:.0f} each, {P_GOOD:.0%} of results sound.")
print(f"A same-family automated review costs ${CHEAP_VERIFY:.2f} and shares")
print(f"{CHEAP_SHARED:.0%} of the generator's blind spots. An independent expert")
print(f"review costs ${EXPERT_COST:.0f} of someone's time and catches "
      f"{EXPERT_DETECT:.0%}.")
print()
print(f"{'generated':>11}{'delivered sound':>17}{'delivered unsound':>19}"
      f"{'precision':>11}{'cost':>12}")
print("-" * 70)
tab = {}
for n in (10, 100, 1000, 10000):
    g, b, c, _ = yield_of(n)
    tab[n] = (g, b, c, g / (g + b) if g + b else 0)
    print(f"{n:>11,}{g:>17,}{b:>19,}{g / max(g + b, 1):>11.1%}{c:>12,.0f}")

print()
print()
print("Volume delivers more sound results AND more unsound ones, in fixed")
print("proportion, because the filter is correlated with the generator.")
print()
print(f"{'generated':>11}{'sound per $1k':>16}{'unsound per $1k':>18}")
print("-" * 46)
for n in (10, 100, 1000, 10000):
    g, b, c, _ = tab[n]
    print(f"{n:>11,}{g / (c / 1000):>16.2f}{b / (c / 1000):>18.2f}")

print()
print()
print("Now add independent expert review, unlimited. This is the version that")
print("works, and its cost is the reason it is not what gets deployed.")
print()
print(f"{'generated':>11}{'sound':>9}{'unsound':>10}{'precision':>11}"
      f"{'cost':>13}{'$ per sound':>14}")
print("-" * 68)
ex = {}
for n in (10, 100, 1000):
    g, b, c, r = yield_of(n, use_expert=True)
    ex[n] = (g, b, c, r)
    print(f"{n:>11,}{g:>9,}{b:>10,}{g / max(g + b, 1):>11.1%}{c:>13,.0f}"
          f"{c / max(g, 1):>14,.0f}")

print()
print()
print("And the version that actually happens: expert capacity is fixed, so")
print("volume overflows it and the overflow ships unreviewed.")
print()
CAPACITY = 40
print(f"Expert capacity: {CAPACITY} reviews.")
print()
print(f"{'generated':>11}{'reviewed':>10}{'unreviewed':>12}{'precision':>11}"
      f"{'sound delivered':>17}")
print("-" * 61)
cap = {}
for n in (10, 100, 1000, 10000):
    g, b, c, r = yield_of(n, use_expert=True, expert_capacity=CAPACITY)
    submitted = g + b
    cap[n] = (g, b, r, g / max(submitted, 1))
    print(f"{n:>11,}{r:>10,}{max(submitted - r, 0):>12,}"
          f"{g / max(submitted, 1):>11.1%}{g:>17,}")

print()
print()
print("The commons. Every generated result that reaches a reviewer consumes")
print("attention that is not replenished by generating more.")
print()
print(f"{'generated':>11}{'submitted':>12}{'per reviewer':>15}"
      f"{'catch rate':>12}")
print("-" * 50)
REVIEWERS = 4
HALF = 25
cm = {}
for n in (10, 100, 1000, 10000):
    g, b, _, _ = yield_of(n)
    submitted = g + b
    load = submitted / REVIEWERS
    catch = EXPERT_DETECT / (1.0 + load / HALF)
    cm[n] = (submitted, load, catch)
    print(f"{n:>11,}{submitted:>12,}{load:>15,.0f}{catch:>12.1%}")

print(f"""
The first two tables make the volume argument and then undercut it.

Generating {10000:,} results delivers {tab[10000][0]:,} sound ones against
{tab[10][0]:,} from generating {10}. Volume works. But it also delivers
{tab[10000][1]:,} unsound ones, and the precision is
{tab[10000][3]:.1%} at both scales.

**Cheap generation with a correlated filter scales the output and not the
proportion.** You get more of everything, in the ratio the generator produces, and
the ratio is what determines whether the output can be used without checking it.

The third table adds the filter that works, and prices it.

With unlimited independent expert review, precision rises to
{ex[1000][0] / max(ex[1000][0] + ex[1000][1], 1):.1%} -- and the cost per sound
result is ${ex[1000][2] / max(ex[1000][0], 1):,.0f}.

**Generation costs ${GEN_COST:.0f} and verification costs
${ex[1000][2] / max(ex[1000][0], 1):,.0f} per usable result**
(eq:generation-scales-verification-does-not). The famous figure is the cost of the
half that got cheap.

That is not an argument against the pipeline. It is an argument about which number
describes it: a system that produces a sound result for
${ex[1000][2] / max(ex[1000][0], 1):,.0f} may still be excellent value, and it is a
different claim from one that produces a paper for ${GEN_COST:.0f}.

The fourth table is what actually happens, because expert capacity is not
unlimited. With {CAPACITY} reviews available, generating {10} gives
{cap[10][3]:.1%} precision and generating {10000:,} gives {cap[10000][3]:.1%} --
because {cap[10000][1] + cap[10000][0] - cap[10000][2]:,} results ship unreviewed.

**Volume overflows the filter and the overflow is the output.** The system's
quality is set by its verification capacity, and generating more does not add
capacity.

The last table is the part that reaches beyond one team, and it is
ch:mcp-production's review-queue result arriving in a new setting. Submitted volume
of {cm[10][0]:,} leaves each reviewer {cm[10][1]:,.0f} items and a catch rate of
{cm[10][2]:.1%}. Volume of {cm[10000][0]:,} leaves {cm[10000][1]:,.0f} each and
{cm[10000][2]:.1%}.

Reviewer attention is a commons. Generating more consumes it and does not
replenish it, so **a pipeline that floods a review system degrades the filter that
every other participant depends on** -- including its own future runs.

Which gives the honest summary of autonomous research pipelines as they currently
stand.

The generation half is real, cheap, and getting cheaper. The verification half is
the binding constraint, does not get cheaper, and is the only part that determines
whether the output is worth anything. **The correct response to cheap generation is
not more generation. It is independent verification that scales**, and nobody has
one.

Until then the defensible deployment is narrow and useful: generate abundantly,
have a human expert verify a small number, and **never let the unverified output
cross a boundary** -- which is ch:aids-agentic-eda's rule, at a larger scale and
with the same reasoning.""")
```

## 9. Practical Example

The first listing generates papers of which $18\%$ are sound. A reviewer judges
them. On flaws independent of its blind spots, it would catch $78\%$:

```
  shared bias  flaws caught  accept rate  precision  unsound accepted
---------------------------------------------------------------------
         0.00         78.0%        32.7%      44.4%             18.2%
         0.50         42.9%        61.6%      23.5%             47.1%
         0.95         15.1%        84.2%      17.1%             69.8%
```

Read the "flaws caught" column. As shared bias rises from 0.00 to 0.95, the judge
catches far fewer flaws, and the accept rate climbs.

Against the truth:

```
  shared bias  reported accept  actually sound  overstatement
-------------------------------------------------------------
         0.00            32.7%           14.5%          18.2%
         0.95            84.2%           14.4%          69.8%
```

**The accept rate moves $51.5$ points, and the sound share does not move at all**
({{eq:self-judging-measures-correlation}}). Nothing about the generator changed.
Only how much it has in common with its judge changed.

The same effect, isolated:

```
                       judge  accept rate  precision
----------------------------------------------------
   independent (shared 0.00)        32.5%      44.0%
   same family (shared 0.90)        82.1%      17.2%
```

The two judges have identical nominal sensitivity and specificity. Yet there are
$26.8$ points of difference in precision. All of it comes from the errors lining up.

The two obvious fixes:

```
  judge specificity     shared 0.0     shared 0.5     shared 0.9
----------------------------------------------------------------
                70%          37.5%          20.9%          16.6%
                99%          94.3%          67.7%          39.6%
```

```
   judges     shared 0.0     shared 0.5     shared 0.9
------------------------------------------------------
        1          44.8%          23.5%          17.6%
        7          81.6%          26.8%          20.4%
```

**Neither a better judge nor more judges rescues a correlated one**
({{eq:accuracy-is-not-independence}},
{{eq:correlated-panels-are-one-judge}}). The first only improves detection of
errors that were already caught. The second is one opinion said several times.

The second listing prices volume. Generation costs \$15. A same-family automated
review costs \$0.40 and shares $90\%$ of the blind spots:

```
  generated  delivered sound  delivered unsound  precision        cost
----------------------------------------------------------------------
         10                2                  7      22.2%         154
      1,000              190                724      20.8%      15,400
     10,000            1,726               7,503      18.7%     154,000
```

Volume raises the number of good results but leaves the ratio unchanged. Now add
unlimited independent expert review:

```
  generated    sound   unsound  precision         cost   $ per sound
--------------------------------------------------------------------
        100       13        12      52.0%       34,180         2,629
      1,000      160       143      52.8%      324,460         2,028
```

**Generation costs \$15 and verification costs about \$2,000 per usable result**
({{eq:generation-scales-verification-does-not}}). The famous figure prices the half
that got cheap. In plain words: each good result costs more than a hundred times the
headline price.

With realistic capacity:

```
Expert capacity: 40 reviews.

  generated  reviewed  unreviewed  precision  sound delivered
-------------------------------------------------------------
         10        10           0      33.3%                1
      1,000        40         858      17.1%              154
     10,000        40       9,110      18.6%            1,706
```

**Volume overflows the filter, and the overflow is the output**
({{eq:volume-overflows-the-filter}}). Precision falls back toward the unfiltered
rate. At 10,000 generated, only 40 get reviewed, and 9,110 ship unchecked.

And the shared cost:

```
  generated   submitted   per reviewer   catch rate
---------------------------------------------------
         10          10              2        74.5%
      1,000         919            230         8.0%
     10,000       9,194          2,298         0.9%
```

**Reviewer attention is a commons that volume uses up**
({{eq:attention-is-a-commons}}). The catch rate drops from 74.5% to 0.9%. That loss
hits every participant, including the pipeline's own future runs.

## 10. Production Considerations

Never report a self-judged acceptance rate as a measure of quality. It tracks
correlation.

Measure your reviewer's agreement with humans **on your own generator's output**,
not on a general corpus. That is the number that backs up the claim. It is usually
not the one reported.

Verify by running the code wherever the claim can be run. It is the only fully
independent verifier you can get cheaply. For research done on computers, it grades
the part most likely to be wrong.

Where execution is not possible, use a different model family. Treat it as partial
independence, not full.

In any claim about cost, price generation and verification separately. They grow in
different ways, and reporting only the first is misleading.

Do not raise volume beyond your verification capacity. Past that point, precision
falls toward the raw generation rate.

Label unverified output by structure, so the label survives copying. A formatted
paper does not look like a draft.

And treat submitting to a shared review system as using up a limited resource,
because it is one.

## 11. Common Mistakes

**Reading a self-judged accept rate as quality.** It measures correlation.

**Carrying reviewer accuracy across distributions.** It was measured on human
papers and then applied to the model's own.

**Improving the same-family judge.** The gain is shrunk by exactly the factor that
causes the problem.

**Adding more same-family judges.** One opinion said several times.

**Quoting the generation cost as the system cost.** Verification is the larger half,
and it does not shrink.

**Scaling generation past verification capacity.** Precision falls back to the
unfiltered rate.

**Letting unverified output circulate.** It does not look unverified.

## 12. Failure Modes

*Certified unsound work.* The typical failure. A flawed piece of work is accepted by
its own judge, precisely because the flaw is a kind that judge cannot see.

*Confident cost claim.* A per-item price that leaves out the cost of checking the
item.

*Filter overflow.* A pipeline whose quality fell as its output rose, with nothing in
the pipeline to show it.

*Commons depletion.* A shared review system worn down for everyone, including the
one who wore it down.

*Draft laundering.* Unverified output passed around as a result, because it looks
exactly like one.

*Correlation drift.* A judge is *fine-tuned* (given extra training) on the
generator's output. It grows more correlated over time and reports numbers that keep
improving.

## 13. Alternatives

**Execution-graded pipelines.** Limit autonomous work to claims a program can check
— ablations, replications, hyperparameter studies. Here the cheap-generation
argument holds completely. This is the strongest way to deploy these systems.

**Adversarial verification.** Use a judge from a different family that is
specifically prompted and chosen to *disprove* the work. This follows the refuter
pattern from {{ch:as-failures}}.

**Human-in-the-loop at the idea stage.** Spend the scarce independent attention on
deciding what to investigate, not on checking what was produced. Per unit of
influence, it is cheaper.

**Registered reports.** Fix the hypothesis and the analysis before you run anything.
Then you can grade the result by whether it followed the plan, not by how it turned
out.

**Generation as draft help only.** The output never crosses the boundary. This gives
up the volume argument entirely. It makes sense where no independent verifier exists.

## 14. Evaluation

Measure how well your reviewer agrees with independent human judges on your own
output. It is the one missing number in every self-judged pipeline.

Report generation cost and verification cost as separate lines.

Measure precision at several levels of throughput, not at one. You cannot see the
overflow effect at a single volume.

Track the share of output that gets independent verification. Treat it as a measure
of capacity.

Estimate the correlation between your generator and judge directly. Compare their
errors on a shared set where you know the right answers. Then report the effective
number of independent judges.

And audit accepted-but-unsound output as a group. It is the failure this chapter is
about, and you can dig it out of your records.

## 15. Advanced Concepts

**Cross-family verification protocols.** Agreeing on which model families count as
independent, and measuring how correlated they still are. Nobody publishes this.
{{maturity:EMERGING}}.

**Execution-grounded research agents.** Limiting autonomous work to claims a machine
can check. This turns verification cost from human time into compute.
{{maturity:EMERGING}}.

**Correlation estimation from disagreement.** Working out how correlated generator
and judge are from how often they disagree on unlabelled output. That would make the
reported accept rate meaningful without knowing the right answers.

**Verification that scales.** The open problem this chapter points to and does not
solve: an independent check whose cost falls with compute, not with human time.
{{maturity:RESEARCH FRONTIER}}.

## 16. Connection to Previous Chapters

The correlation results from {{ch:as-failures}} drive this chapter. Here they apply
to the tightest possible pairing: a generator and its own reviewer.

{{eq:search-must-be-scored-off-search}} from {{ch:aids-automl}} reaches its extreme
case: a search that grades itself. Here a holdout is not just missing; it cannot
even exist in principle.

The review-does-not-scale result from {{ch:mcp-production}} returns as the capacity
limit on the only verification that works. Its commons argument returns unchanged.

The boundary rule from {{ch:aids-agentic-eda}} scales up. Unverified output must not
circulate. Here that is harder, because the output is well-formatted.

The verifier ceiling from {{ch:as-specialized}} explains why execution-graded work is
the defensible deployment. It is the one part of research with a strong verifier.

Next: {{ch:aids-oversight}} closes the part. It asks where the remaining human
attention should go, using this part's measurements to place it.

## 17. Exercises

1. Derive $\partial A/\partial \rho$ from
   {{eq:self-judging-measures-correlation}}. Confirm that the true sound fraction
   does not change.

2. Add execution grading to the first listing — a check that does not depend on
   $\rho$. Find how much independence it restores.

3. Model a judge fine-tuned on the generator's output, so $\rho$ rises over time.
   What does the reported metric do?

4. Compute the break-even generation volume for a fixed verification capacity.

5. Estimate the generator-judge correlation for a system you can access. Use how
   much their errors overlap on a labelled set.

6. Model the commons directly with several producers. Find the *equilibrium*
   submission volume — the level where no producer gains by changing.

## 18. Interview Questions

1. A pipeline reports that $80\%$ of its output passes its own review. What have
   you learned?

2. The reviewer agrees with humans on paper scores almost as well as humans do.
   Does that back up the acceptance claim?

3. Would a panel of five reviewers fix it?

4. It costs \$15 per result. What does a usable result cost?

5. You raise throughput tenfold and quality falls. Why?

6. Where would you spend one expert-hour in an autonomous research pipeline?

## 19. Research Questions

1. How correlated are the errors of today's model families with each other? Does
   cross-family review buy real independence?

2. Can you estimate generator-judge correlation without knowing the right answers?

3. What share of research claims can a machine check? If you limit yourself to
   those, do you keep the interesting ones?

4. Does a judge fine-tuned on its generator's output become measurably more lenient
   over time?

5. Is there any way of verifying whose cost grows with compute rather than with
   human attention?

## 20. Chapter Summary

{{cite:lu2024aiscientist}} automated a whole research loop for under \$15 per paper.
It claimed output that passes a conference acceptance bar **as judged by its own
automated reviewer.** That clause is the measurement.

A generator and a judge from one model family share a base model, a prompt lineage
and a context. So the flaws the generator makes come from the region the judge
cannot see. {{sec:9-practical-example}} finds the acceptance rate rising from
$32.7\%$ to $84.2\%$ with shared bias, while the share that is really sound stays at
$14.5\%$. **A self-judged pipeline's acceptance rate measures the correlation
between its generator and its judge**
({{eq:self-judging-measures-correlation}}). At identical nominal accuracy, an
independent judge gave $44.0\%$ precision and a same-family one gave $17.2\%$.

Neither obvious fix works. Raising specificity from $70\%$ to $99\%$ bought $23$
points of precision under high correlation, against $57$ when independent
({{eq:accuracy-is-not-independence}}). The failure is not an accuracy failure.
Seven correlated judges reached $20.4\%$, against one judge's $17.6\%$
({{eq:correlated-panels-are-one-judge}}). And a reviewer's agreement measured on
human-written papers does not carry over to its own family's papers. Those are the
papers that matter, and nobody reports that number.

On money, the volume argument is real. Ten thousand generations delivered far more
sound results than ten. But it breaks on the filter. Generation costs \$15 and
independent verification costs about **\$2,000 per usable result**
({{eq:generation-scales-verification-does-not}}). As generation cost heads to zero,
the cost per usable result barely moves. With realistic capacity, volume overflows
the filter, and precision falls back to the unfiltered rate
({{eq:volume-overflows-the-filter}}). And submitted volume drains a limited pool of
reviewer attention that generation does not refill
({{eq:attention-is-a-commons}}).

So the sensible deployment is narrow and really valuable. **Verify by execution
wherever the claim can be executed.** Use a different model family where it cannot.
Spend human attention on what is left. And never let unverified output cross a
boundary. The generation half is solved. The verification half is the system.

## 21. Further Reading

Read {{cite:lu2024aiscientist}} in full, and read it carefully. It is a serious piece
of engineering, and its cost figure is real. Its evaluation clause is what this
chapter is about. The paper is open about the automated reviewer. The discussion
around the paper often is not.

{{cite:chan2024mlebench}} is the useful contrast. Kaggle grades on a held-out set the
competitor never sees. So its $16.9\%$ medal rate does not depend on the agent that
produced the submissions.

Read {{cite:testini2025dsautomation}} for the redesign gap that
{{sec:7-internal-mechanics}} admits is real. Read {{cite:du2023debate}} for
combining several judges. {{eq:correlated-panels-are-one-judge}} predicts its gains
will be small when the judges come from the same family.

Read {{ch:as-failures}} for the correlation tools, and {{ch:mcp-production}} for the
commons argument this chapter works out again.
