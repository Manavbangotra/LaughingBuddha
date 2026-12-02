---
id: aids-automl
number: 180
part: XX
tier: full
status: draft
requires: [pipeline-fails-at-the-weakest-verifier, holdout-beats-correction,
           more-exploration-finds-only-noise, verifier-argmax-gaming]
provides: [leakage-inverts-the-verifier, guards-cost-the-metric,
           ceiling-is-the-detector, selection-optimism-grows-with-search,
           noise-selects-worse, search-must-be-scored-off-search]
citations: [chan2024mlebench, huang2024dacode, testini2025dsautomation,
            lu2024aiscientist, brown2024monkeys]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Explain why *automated feature engineering* is, by its very design, a search for
  leakage. Feature engineering means building new input columns for a model.
  *Leakage* means a column that secretly contains the answer.
- Say why a *leakage guard* (a check that throws out leaking columns) makes the
  reported score worse and the real model better. You will also see why that
  matters inside an organisation.
- Use a *performance ceiling*, written down before you start, as a leakage
  detector. The ceiling is the best score an honest model could reach.
- Measure how much of an *AutoML* run's apparent gain is *selection optimism*.
  AutoML is software that tries many model settings for you. Selection optimism
  is the part of the winning score that is just luck.
- Explain why a noisier validation estimate picks a *worse* configuration, and
  not just a worse-measured one.
- State the single rule that joins this chapter with the last one.

## 2. Why This Matters

In {{ch:aids-stack}} you saw that the model stage has the strongest *verifier* in
the whole pipeline. A verifier is anything that checks whether work is right.
At the model stage the check is a held-out score, which is a real number you can
trust. So a check there was worth more than a check anywhere else. This chapter
is about the two ways that verifier fails. Both come from the same fact:
automation *searches*. It tries many options and keeps the best-looking one.

The first failure is leakage. Imagine a feature that carries information you will
not have at prediction time. It does not lower the validation score. It raises
it, and the more it leaks, the higher the score goes. Automated feature
engineering ranks candidate features by *validation lift* — how much each one
raises the validation score. **So automated feature engineering is, structurally,
a search for leakage** ({{eq:leakage-inverts-the-verifier}}). Nothing is broken.
The tool is doing exactly what it was asked to do.

{{sec:9-practical-example}} measures what this costs. A *greedy* search (one that
always grabs the best-scoring feature next) picks ten features. It scores $0.999$
on validation and $0.620$ when deployed. That 0.620 is the baseline, the score
you get with no features at all. In plain words: the model learned nothing.
Compare it with picking features at random. The search **wins by $0.063$ on the
reported number and loses by $0.177$ on the deployed one.** It looks better and is
worse.

The fix has a property that explains why it is rare. Installing a leakage guard
raises deployed performance from $0.620$ to $0.822$. But it lowers the *reported*
score from $0.999$ to $0.822$ ({{eq:guards-cost-the-metric}}). **A leakage guard
makes your number worse and your model better.** So the person who installs it
has to explain to everyone why the metric fell.

The second failure is selection optimism. An AutoML run trains $N$ configurations
(different model settings) and reports the best validation score. That best score
is a maximum over $N$ noisy measurements. {{sec:9-practical-example}} finds that
**about $34\%$ of the apparent gain from searching is real**. The rest is the
upward bias of taking a maximum
({{eq:selection-optimism-grows-with-search}}). Here is a sharp example. A careful
team tries twenty configurations. An exhaustive team tries two thousand. Their
reported scores are $0.054$ apart, but their real models differ by only $0.018$.
In plain words: most of the gap between them is luck, not skill.

That is the *denominator problem* from {{ch:aids-agentic-eda}}, now at the model
stage. A score means little unless you know how many tries it took. The solution
is the same too.

## 3. Prerequisites

From {{ch:aids-stack}} you need {{eq:pipeline-fails-at-the-weakest-verifier}}.
This chapter looks at the stage with the strong verifier. It finds that the
strength holds only under certain conditions.

From {{ch:aids-agentic-eda}} you need {{eq:more-exploration-finds-only-noise}} and
{{eq:holdout-beats-correction}}. The second half of this chapter is a direct copy
of that argument, moved to a new stage.

From {{ch:rsn-test-time-compute}} you need the verifier-argmax result. *Argmax*
means "the option with the highest score". That result is this chapter's
mechanism in its original setting: if you pick the top-scoring option under an
imperfect scorer, you tend to pick the scorer's mistakes.

You should already know what cross-validation and hyperparameter search are.
*Cross-validation* means checking a model on several different held-back slices
of the data. *Hyperparameter search* means trying many settings for the model and
keeping the best.

## 4. Intuitive Explanation

Say you train a model to predict whether a customer will *churn* — that is, cancel
their subscription. One of the columns you have is `cancellation_reason`. It gets
filled in when a customer cancels.

The model finds this column immediately. Validation accuracy is $99\%$. You ship
it. It predicts nothing useful. Why? At prediction time, the field is empty for
everyone who has not churned yet. The column only "knew" the answer because it
was written after the answer happened.

That is leakage, and everyone knows about it. What people talk about less is what
happens when you automate the search for features.

An automated feature engineering system invents candidate features. These can be
ratios, totals, *lags* (past values of a column) and *encodings* (ways of turning
categories into numbers). It keeps the ones that improve validation. It has no
idea what will be available at prediction time. It has a scoring function, and it
pushes that score as high as it can. A leaking feature pushes the score higher
than any honest feature can, because a leaking feature contains the answer.

**So the search finds the leaks first.** Not now and then. First, every time, by
design — because leaks rank highest on the very rule the search uses.
{{sec:9-practical-example}} shows a greedy search taking every available leak
before it touches a single honest feature.

The result is a model that validates at $0.999$ and deploys at the baseline. And it
looks like the best model anyone has built.

Now think about the fix. Leakage guards exist. You can check whether a feature's
values exist at the moment you make the prediction. You can check whether a
feature predicts suspiciously well. You can check whether a total covers the same
time period as the thing you are predicting. These checks work.

They also lower your validation score, because they remove the features that were
pumping it up. A team that installs a leakage guard watches its headline number
fall. Then it has to argue that the model got better. **Every incentive in an
organisation that reports validation scores points away from installing the
guard.** It is like a student who stops copying answers: the grades drop, even
though the learning goes up.

There is one detector that costs nothing. It needs a judgement made in advance.
Before you run the search, write down the score that would be *too good*. Churn is
not $99\%$ predictable. People cancel for reasons no data can see. So if you see
$99\%$, something is wrong with the pipeline, not right with the model.
{{sec:9-practical-example}} makes this concrete: the leaking model reports a score
that no honest model on that problem could reach.

Then comes the second problem. It has nothing to do with leakage and everything to
do with searching.

An AutoML run trains two thousand configurations and reports the best validation
score. That number is the maximum of two thousand noisy estimates of quality. Part
of the winner's lead is real. Part of it is that the winner got the luckiest
validation split — the slice of data that happened to suit it best.

The more configurations you try, the more the reported number is luck.
{{sec:9-practical-example}} finds this optimism growing from about zero at one
configuration to $+0.078$ at two thousand. And, with everything else held fixed,
only about a third of the apparent improvement from searching harder is real.
In plain words: if the search seems to add three points, it really adds one.

This is exactly what {{ch:aids-agentic-eda}} found about exploring data, in
different clothes. Search more, find more things that are partly noise, report
the best one.

It also has the same denominator problem. Two teams can both say "we achieved
$0.89$ validation". Those words mean different things if one team tried twenty
configurations and the other tried two thousand. AutoML reports rarely say which.

## 5. Formal Explanation

**Leakage.** Suppose a set of candidate features holds two kinds of feature.
*Honest* features have real predictive value. *Leaking* features have value only at
training time. Write $V(\cdot)$ for the validation score and $D(\cdot)$ for the
deployed performance. An honest feature $h$ satisfies
$\Delta V(h) \approx \Delta D(h) > 0$. In words: it raises validation and deployed
performance by about the same amount. A leaking feature $\ell$ satisfies:

$$\Delta V(\ell) \gg 0, \qquad \Delta D(\ell) = 0$$ (eq:leakage-inverts-the-verifier)

In plain words: a leak raises validation a lot and deployed performance not at
all.

A greedy search picks features by $\Delta V$, the rise in validation score. So it
ranks every leak ahead of every honest feature. If it picks a set of size $k$,
that set contains $\min(k, |\mathcal{L}|)$ leaks. Here the symbol L with bars
means the number of leaking features available. The deployed score depends only
on the honest features picked:

$$D(k) = f\big(\max(k - |\mathcal{L}|, 0)\big)$$

This gives *zero improvement* for $k \le |\mathcal{L}|$. **The search's first
$|\mathcal{L}|$ selections do nothing at all.** If there are ten leaks, the first
ten picks are wasted.

**Why the guard is unattractive.** Say a guard rejects a fraction $g$ of the
leaks. Then:

$$\frac{\partial V}{\partial g} < 0, \qquad \frac{\partial D}{\partial g} > 0$$ (eq:guards-cost-the-metric)

The first part says the validation score falls as the guard gets stronger. The
second says the deployed score rises. The two *derivatives* (rates of change)
have opposite signs. So any team that pushes up the reported metric is pushing
down the deployed one. This is a result about incentives, not about technology.
That is why the technical fix is not enough on its own.

**The ceiling detector.** Let $\bar{D}$ be the best performance the problem truly
allows. This is the *irreducible-error bound* — the limit set by the noise in the
world that no model can remove. You always have $D \le \bar{D}$. An honest
validation score is an estimate of $D$. So:

$$V > \bar{D} + \epsilon \;\Longrightarrow\; \text{leakage or contamination}$$ (eq:ceiling-is-the-detector)

Here epsilon is a small safety margin. In words: if validation beats the ceiling
by more than that margin, there is leakage or contamination (test data mixed into
training). **A validation score above the problem's ceiling is a fact about the
pipeline, not the model.** It needs only one thing: someone must state $\bar{D}$
in advance. That is a judgement, not a calculation.

**Selection optimism.** Now suppose you have $N$ configurations. Each has a true
quality $q_i \sim \mathcal{N}(\mu, \tau^2)$. That means the true qualities are
spread around an average mu with spread tau. Each also has a validation estimate
$v_i = q_i + \varepsilon_i$, where $\varepsilon_i \sim \mathcal{N}(0, \sigma^2)$ is
random measurement noise of size sigma. You pick the winner
$i^* = \arg\max_i v_i$ — the one with the highest validation score — and report
$v_{i^*}$. On average, the reported value is about:

$$\mathbb{E}[v_{i^*}] \approx \mu + \sqrt{\tau^2 + \sigma^2}\,\Phi^{-1}\!\Big(1 - \tfrac{1}{N}\Big)$$

The winner's true quality, on average, is about:

$$\mathbb{E}[q_{i^*}] \approx \mu + \frac{\tau^2}{\sqrt{\tau^2+\sigma^2}}\,\Phi^{-1}\!\Big(1 - \tfrac{1}{N}\Big)$$

The two formulas differ only in the number in front. So the optimism (reported
minus true) and the share of the gain that is real are:

$$\text{optimism} \approx \frac{\sigma^2}{\sqrt{\tau^2+\sigma^2}}\Phi^{-1}\!\Big(1-\tfrac1N\Big), \qquad \frac{\text{real}}{\text{apparent}} = \frac{\tau^2}{\tau^2+\sigma^2}$$ (eq:selection-optimism-grows-with-search)

**The real share is $\tau^2/(\tau^2+\sigma^2)$ — independent of $N$.** That is why
{{sec:9-practical-example}} finds it steady at $\approx 34\%$ for every search
size. It is a *signal-to-noise ratio*: how big the real differences are compared
with the measurement noise. It is not a property of the search.

**Noise selects worse, not just measures worse.** Look again at the same
expression. The winner's true quality, $\mathbb{E}[q_{i^*}]$, goes *down* as $\sigma$
goes up:

$$\frac{\partial}{\partial \sigma}\mathbb{E}[q_{i^*}] < 0$$ (eq:noise-selects-worse)

As $\sigma$ grows, the winner is more and more decided by which configuration got
the luckiest split. **A noisier validation estimate produces a worse model.** So
reducing $\sigma$ improves both the model and the honesty of its score. It is the
only intervention in this part of the book with no trade-off.

**The unifying rule.** Both halves of this chapter, plus {{ch:aids-agentic-eda}},
come down to one line:

$$\text{report}(\text{search}) \text{ is unbiased} \iff \text{scored on data the search did not touch}$$ (eq:search-must-be-scored-off-search)

In plain words: the score a search reports is fair only if you measure it on data
the search never saw.

## 6. Mathematical Foundation

Three lessons come out of the formulas.

**The real-gain share is a signal-to-noise ratio, not an effect of search size.**
In {{eq:selection-optimism-grows-with-search}}, the share
$\tau^2/(\tau^2+\sigma^2)$ contains no $N$. That is why the listing's $34\%$ holds
from five configurations up to two thousand. It is also why "we searched less, so
our number is more honest" is wrong. A smaller search has less optimism in
absolute terms. But exactly the same fraction of its gain is real.

**Noise enters twice, both times in the bad direction.** It inflates the report
*and* it worsens the choice ({{eq:noise-selects-worse}}). Most quantities in this
book trade one thing against another. A better validation estimate does not. It
only helps.

**The guard's sign flip is a result about incentives.**
{{eq:guards-cost-the-metric}} is obviously true, and it decides what happens inside
organisations. It predicts that teams who measure deployed performance will
install leakage guards, and teams who measure validation will not. You can test
that prediction, and it matches what practitioners report.

## 7. Internal Mechanics

### 7.1 Why the search finds the leaks first

```mermaid {#fig:leak-search caption="A greedy feature search ranked by validation lift. Leaking features rank highest by construction, so they are selected before any honest feature."}
flowchart TD
    P[candidate feature pool] --> R[rank by validation lift]
    R --> L1["leak: cancellation_reason"]
    R --> L2["leak: post-outcome aggregate"]
    R --> L3["leak: row id correlated with label"]
    R --> H1["honest: tenure"]
    R --> H2["honest: usage trend"]
    L1 --> S[selected set]
    L2 --> S
    L3 --> S
    H1 -.->|only if k exceeds the leak count| S
```

The dotted edge is the key point. Suppose the number of features you pick is
smaller than the number of available leaks. Then **no honest feature is selected
at all.** {{sec:9-practical-example}} finds that the gap between validation and
deployment actually *narrows* as you add more features. The reason is simple: the
leaks run out.

That turns the usual intuition upside down. A leakage problem looks worst when the
feature count is small. Picture a team that sees a suspiciously good small model
and responds by adding features. They will see the gap close and decide the
problem is solved. It is not. The leaks are all still there.

### 7.2 Leakage guards that actually work

Here are four guards, from most reliable to least.

**Temporal availability checks.** For every feature, check that you could compute
its value from data you had at the moment of prediction. This is the strongest
guard. It needs the data to carry timestamps. That is a job for data engineering,
before any modelling starts.

**Point-in-time joins.** Build the training set by asking "what did we know at
each prediction moment?" Do not just join today's tables. This makes time-based
leakage impossible by design, rather than something you have to catch. It is the
containment argument from {{ch:ag-security}}, applied in a *feature store* (a shared
database of ready-made features).

**Suspicious-predictiveness flags.** Flag any single feature that shares an
unbelievably large amount of information with the target. (*Mutual information*
is the technical measure of this shared information.) Such a feature is a likely
leak. This guard is weak, because "unbelievable" needs the ceiling judgement. But
it is cheap.

**Train-test provenance separation.** *Provenance* means where data came from. Any
total or average computed over the full dataset leaks the test set into training.
The fix is to compute every such total inside the training fold only. It is
mechanical, and people often skip it.

### 7.3 Declaring the ceiling in advance

{{eq:ceiling-is-the-detector}} needs $\bar{D}$. The useful part of this advice is
that stating the ceiling is a *forecast*. You make it before you know the result.

Good sources for a ceiling:

- how well a human does the same task;
- how well the existing production system does;
- the theoretical limit set by known unavoidable randomness;
- or simply the number above which you would be surprised.

Any of these is better than nothing. The failure this catches is a model that
validates far above what the problem allows. Without a ceiling, that model gets
celebrated. **Writing down what would be too good, before running the search,
costs one sentence and turns the pipeline's worst failure into an announced
one.**

This has the same shape as the premise recording in {{ch:as-long-running}}. There,
too, a statement made in advance turns a silent outcome into one you can check.

### 7.4 The three-way split, and why two is not enough

Standard practice splits data into training and validation. You search on
validation and report the validation score.
{{eq:selection-optimism-grows-with-search}} says that report is biased upward.

The fix is a third split that you touch only once. Search on validation as
before. Then score the winning configuration on a *test set* the search never saw.
Report that score.

Three properties are worth stating exactly.

**It does not improve the model.** The same configuration wins either way. The
holdout fixes the number, and the number is what was wrong.

**It needs no denominator.** A statistical correction would need to know how many
configurations you tried. The holdout does not. It works whether you tried twenty
configurations or twenty thousand. This is the decisive argument from
{{ch:aids-agentic-eda}}, arriving unchanged.

**It is used up by reuse.** Score twice on the test set and pick the better one,
and the test set has become a validation set again. This is the rule that fails in
practice. And it fails without anyone noticing.

### 7.5 Reducing validation noise is the free lunch

{{eq:noise-selects-worse}} says $\sigma$ hurts you twice. That makes reducing it
very attractive. Here are the ways to do it.

**More folds.** $k$-fold cross-validation splits the data into k parts and tests
on each in turn. It shrinks $\sigma$ roughly as $1/\sqrt{k}$, at $k$ times the compute.
For example, four folds roughly halve the noise. It is a direct trade, and usually
affordable.

**Repeated splits.** Make several random partitions and average the results. This
also shows you how much the score moves from split to split, which is a useful
diagnostic.

**Stratification and grouping.** Make sure each fold respects the structure that
matters — time order, customer identity, site. This often reduces $\sigma$ more than
adding folds does. It also blocks a type of leakage at the same time.

**Larger validation sets.** Cheap when you have plenty of data. The usual limit
when you do not.

The practical takeaway: **an AutoML budget spent on a bigger search buys about a
third of what it appears to. The same budget spent on a less noisy validation
estimate buys a better model and an honest number.**

### 7.6 What {{cite:chan2024mlebench}} actually showed

This chapter's results help you read the best public measurement of how well
agents can build models.

{{cite:chan2024mlebench}} ran seventy-five Kaggle competitions. (Kaggle is a site
that hosts data-science contests.) It compared agents with human scores from the
real public leaderboards. Its best setup won a medal in $16.9\%$ of them. Two
design choices make it unusually trustworthy here.

**Kaggle grades on a held-out set the competitor never sees.** That is exactly
{{eq:search-must-be-scored-off-search}}. So the $16.9\%$ is not a
selection-optimistic number. You can compare it directly with what humans
achieved under the same rule.

**It reported contamination checks and resource scaling.** Most agent benchmarks
leave these out.

Its most useful finding is arguably not the medal rate or the model comparison.
It is that **scaffolding mattered as much as the model**. *Scaffolding* is the
code and tooling wrapped around the model. This matches the components result in
{{ch:as-single-agent}}. It also fits this chapter's claim that these failures
belong to the pipeline, not to the model's abilities.

### 7.7 Both failures are one failure

It is worth folding this chapter's two halves together. They look like separate
problems. They are really the same problem seen at two scales.

Leakage: a search ranks candidates by a scorer, and the scorer is wrong in one
particular direction. It gives credit for information that will not exist later.
The search finds the scorer's blind spot, because that is where the scores are
highest.

Selection optimism: a search ranks candidates by a scorer, and the scorer is wrong
in a random direction. It carries noise. The search finds the most extreme noise,
because that is where the scores are highest.

**Both are "the argmax of an imperfect scorer selects for the scorer's errors".**
That is the result from {{ch:rsn-test-time-compute}}. {{ch:aids-agentic-eda}} met
it as exploration picking out whatever was most surprising. The only difference
between the two halves is the kind of error. In leakage it is *systematic* (always
in the same direction). In selection optimism it is *stochastic* (random). And
that difference decides the fix.

A systematic error is not fixed by a fresh sample. If the holdout was built the
same way, the leak leaks on the holdout too. You have to remove the error at its
source. Use point-in-time construction, so the information is not there to be
found.

A random error is fixed exactly by a fresh sample. The noise on new data has
nothing to do with the noise that drove the choice. That is why a final holdout
fixes selection optimism completely and does nothing at all for leakage.

This is the practical distinction the whole chapter turns on, and it is easy to
get wrong. Teams that install a three-way split often believe they have dealt with
leakage too. They have not. **The holdout fixes the number; only the construction
fixes the model.**

## 8. Implementation

There are two listings. The first measures which features a search picks when it
tries to maximise validation. The second measures how much of a search's reported
gain is real.

```python {tier=A name=leakage-inverts-the-verifier}
"""Leakage, which is the one error a strong verifier rewards.

ch:aids-stack found the model stage to have the pipeline's best verifier: a
held-out score is a real number, and a check there was worth more than a check
anywhere else. This listing is about the error class that turns that verifier
around.

A leaking feature carries information about the target that will not exist at
prediction time -- a field populated after the outcome, an identifier correlated
with how rows were collected, an aggregate computed over the full dataset
including the future. It does not make the validation score worse. It makes it
BETTER, and the more it leaks the better it gets (eq:leakage-inverts-the-verifier).

Automated feature engineering searches feature space for whatever raises validation
score. So it is, structurally, a search for leakage.
"""
import numpy as np

rng = np.random.default_rng(4691)

M = 4000                # experiments
N_HONEST = 40           # candidate features with genuine signal available
N_LEAKY = 12            # candidate features that leak
BASE = 0.62             # score with no features
CEILING = 0.88          # the best an honest model can do on this problem
HONEST_DECAY = 0.86     # diminishing returns on honest features
LEAK_DECAY = 0.55       # leaks close the gap to a perfect score fast


def build(n_selected, leak_available=N_LEAKY, m=M, honest=N_HONEST,
          base=BASE, ceiling=CEILING, guard=0.0, greedy=True):
    """Select `n_selected` features and return (validation, deployed, leaks used).

    Honest features move the score toward `ceiling` with diminishing returns --
    that ceiling is what the problem actually permits. Leaking features move the
    VALIDATION score toward a perfect 1.0 and contribute nothing on deployment,
    which is what makes them attractive to a search and useless in production.

    A greedy search ranks candidates by validation lift, so it takes every
    available leak before any honest feature. `guard` is the share of leaking
    features a leakage check rejects before selection.
    """
    surviving_leaks = rng.binomial(leak_available, 1.0 - guard, m)
    if greedy:
        n_leak = np.minimum(surviving_leaks, n_selected)
    else:
        frac = leak_available / (leak_available + honest)
        n_leak = np.minimum(rng.binomial(n_selected, frac, m), surviving_leaks)
    n_honest = np.minimum(n_selected - n_leak, honest)

    deploy = ceiling - (ceiling - base) * (HONEST_DECAY ** n_honest)
    val = deploy + (1.0 - deploy) * (1.0 - LEAK_DECAY ** n_leak)
    return (float(val.mean()), float(deploy.mean()), float(n_leak.mean()))


print(f"{N_HONEST} honest candidate features that move the score toward the")
print(f"problem's real ceiling of {CEILING:.2f}, and {N_LEAKY} leaking ones that")
print("move VALIDATION toward 1.00 and deployment not at all. A greedy search")
print("ranks by validation lift, so it takes the leaks first.")
print()
print(f"{'features selected':>19}{'validation':>12}{'deployed':>11}"
      f"{'gap':>8}{'leaks used':>12}")
print("-" * 62)
tab = {}
for n in (2, 5, 10, 20, 40):
    r = build(n)
    tab[n] = r
    print(f"{n:>19}{r[0]:>12.3f}{r[1]:>11.3f}{r[0] - r[1]:>8.3f}{r[2]:>12.1f}")

print()
print()
print("The same selection made at random rather than greedily -- which is what")
print("a human picking features they can explain does.")
print()
print(f"{'features selected':>19}{'greedy val':>12}{'greedy dep':>12}"
      f"{'random val':>12}{'random dep':>12}")
print("-" * 67)
cmp = {}
for n in (5, 10, 20, 40):
    g = build(n)
    r = build(n, greedy=False)
    cmp[n] = (g, r)
    print(f"{n:>19}{g[0]:>12.3f}{g[1]:>12.3f}{r[0]:>12.3f}{r[1]:>12.3f}")

print()
print()
print("The uncomfortable comparison: greedy search wins on the number that is")
print("reported and loses on the one that matters.")
print()
n = 10
g, r = cmp[n]
print(f"{'at 10 features':>26}{'validation':>13}{'deployed':>11}")
print("-" * 50)
print(f"{'greedy (by val lift)':>26}{g[0]:>13.3f}{g[1]:>11.3f}")
print(f"{'random selection':>26}{r[0]:>13.3f}{r[1]:>11.3f}")
print(f"{'difference':>26}{g[0] - r[0]:>+13.3f}{g[1] - r[1]:>+11.3f}")

print()
print()
print("What a leakage guard buys. `guard` is the share of leaking features a")
print("check rejects before selection.")
print()
print(f"{'guard strength':>16}{'validation':>12}{'deployed':>11}{'gap':>8}"
      f"{'leaks used':>12}")
print("-" * 59)
gd = {}
for g_ in (0.0, 0.5, 0.8, 0.95, 1.0):
    r = build(10, guard=g_)
    gd[g_] = r
    print(f"{g_:>16.0%}{r[0]:>12.3f}{r[1]:>11.3f}{r[0] - r[1]:>8.3f}"
          f"{r[2]:>12.1f}")

print()
print()
print("And the detection problem: validation score alone cannot distinguish a")
print("good model from a leaking one. Two systems, same reported number:")
print()
target = build(10)[0]
# Find the honest-only feature count that matches the leaky model's validation.
best_n, best_d = None, None
for n_ in range(1, N_HONEST + 1):
    v, d, _ = build(n_, guard=1.0)
    if best_n is None or abs(v - target) < abs(best_d - target):
        best_n, best_d = n_, v
clean_v, clean_d, _ = build(best_n, guard=1.0)
leak_v, leak_d, leak_n = build(10)
print(f"{'system':>34}{'validation':>13}{'deployed':>11}")
print("-" * 58)
print(f"{f'{best_n} honest features, no leaks':>34}{clean_v:>13.3f}"
      f"{clean_d:>11.3f}")
print(f"{f'10 features, {leak_n:.0f} of them leaking':>34}{leak_v:>13.3f}"
      f"{leak_d:>11.3f}")
print()
print(f"   Reported validation differs by {abs(clean_v - leak_v):.3f}.")
print(f"   Deployed performance differs by {abs(clean_d - leak_d):.3f}.")

print(f"""
The first table's gap column is the whole problem. At {10} features the model
reports {tab[10][0]:.3f} and deploys at {tab[10][1]:.3f} -- which is the baseline.
It learned nothing and validated perfectly.

Note that the gap NARROWS as more features are selected: {tab[10][0] - tab[10][1]:.3f}
at ten and {tab[40][0] - tab[40][1]:.3f} at forty. That is not the search getting
wiser. It is the leaks running out -- there are only {N_LEAKY} of them, so once
they are all taken the search has to fall back on honest features.

**A leakage problem therefore looks WORSE at small feature counts**, which is the
opposite of the usual intuition that a bigger model is riskier.

The greedy-versus-random comparison is the finding to carry.

At {10} features, ranking by validation lift scores {cmp[10][0][0]:.3f} against
random selection's {cmp[10][1][0]:.3f} -- **the search wins by
{cmp[10][0][0] - cmp[10][1][0]:+.3f} on the number that gets reported.** On
deployed performance it loses by {cmp[10][0][1] - cmp[10][1][1]:+.3f}.

Automated feature engineering ranks candidates by validation lift. Leaking features
have the highest validation lift. **So automated feature engineering is,
structurally, a search for leakage** (eq:leakage-inverts-the-verifier) -- not
because it is badly built, but because it is doing exactly what it was asked.

The guard table is the one that explains why nobody implements the fix. Going from
no leakage guard to a perfect one takes deployed performance from
{gd[0.0][1]:.3f} to {gd[1.0][1]:.3f} -- a real gain of
{gd[1.0][1] - gd[0.0][1]:+.3f} -- and takes the REPORTED score from
{gd[0.0][0]:.3f} to {gd[1.0][0]:.3f}, a loss of {gd[1.0][0] - gd[0.0][0]:+.3f}.

**A leakage guard makes your number worse and your model better.** Every incentive
in a team that reports validation scores points away from installing one, and the
person who installs it has to explain why the metric went down.

The last table gives the one signal available for free. The leaking model reports
{leak_v:.3f}; the best honest model this problem permits reports {clean_v:.3f},
because the problem's ceiling is {CEILING:.2f} and nothing honest exceeds it.

**A validation score above what the problem plausibly permits is itself the
leakage detector.** That requires knowing the ceiling, which requires someone to
have thought about how predictable the outcome actually is -- a judgement, made in
advance, of the kind ch:aids-stack said the ungradeable stages need.

The practical form: before running the search, write down the score that would be
too good. Then treat exceeding it as a finding about the pipeline rather than
about the model.""")
```

The second listing asks what the reported best score really means.

```python {tier=A name=selection-optimism-grows-with-search}
"""Model selection is a search, and the winner's score is a maximum.

ch:aids-agentic-eda found that exploring more comparisons finds more spurious
patterns, and that every correction needs a count the automation does not report.
This listing is that finding at the model stage, where it has a different name and
the same structure.

An AutoML run trains N configurations and reports the best validation score. That
number is a MAXIMUM over N draws, so it is biased upward by an amount that grows
with N (eq:selection-optimism-grows-with-search). The winner is partly good and
partly lucky, and the reported score cannot separate the two.

The parallel to ch:aids-agentic-eda is exact: same denominator problem, same fix.
"""
import numpy as np

rng = np.random.default_rng(4733)

M = 5000                # AutoML runs simulated
TRUE_SPREAD = 0.020     # genuine quality differences among configurations
VAL_NOISE = 0.028       # noise on a validation estimate
BASE = 0.780


def automl(n_configs, m=M, true_spread=TRUE_SPREAD, noise=VAL_NOISE,
           base=BASE, final_holdout=False, holdout_noise=None):
    """Train n_configs, pick the best by validation, and report.

    Returns (reported score, the winner's TRUE quality, optimism, the true
    quality of the best available configuration).
    """
    true = base + rng.normal(0, true_spread, (m, n_configs))
    val = true + rng.normal(0, noise, (m, n_configs))
    pick = val.argmax(1)
    rows = np.arange(m)
    reported = val[rows, pick]
    winner_true = true[rows, pick]
    best_true = true.max(1)
    if final_holdout:
        hn = noise if holdout_noise is None else holdout_noise
        reported = winner_true + rng.normal(0, hn, m)
    return (float(reported.mean()), float(winner_true.mean()),
            float((reported - winner_true).mean()), float(best_true.mean()))


print(f"{M:,} AutoML runs. Configurations differ genuinely by about")
print(f"{TRUE_SPREAD:.3f}; a validation estimate carries {VAL_NOISE:.3f} of noise.")
print("The best validation score is reported.")
print()
print(f"{'configs tried':>15}{'reported':>11}{'winner true':>14}"
      f"{'optimism':>11}{'best available':>16}")
print("-" * 67)
tab = {}
for n in (1, 5, 25, 100, 500, 2000):
    r = automl(n)
    tab[n] = r
    print(f"{n:>15}{r[0]:>11.4f}{r[1]:>14.4f}{r[2]:>11.4f}{r[3]:>16.4f}")

print()
print()
print("What the search actually buys, separated from what it appears to buy.")
print()
print(f"{'configs tried':>15}{'apparent gain':>15}{'real gain':>12}"
      f"{'share real':>13}")
print("-" * 55)
sp = {}
for n in (5, 25, 100, 500, 2000):
    apparent = tab[n][0] - tab[1][0]
    real = tab[n][1] - tab[1][1]
    sp[n] = (apparent, real, real / apparent if apparent else 0)
    print(f"{n:>15}{apparent:>+15.4f}{real:>+12.4f}"
          f"{real / apparent if apparent else 0:>13.1%}")

print()
print()
print("Noise is what converts search into optimism. Holding the search at 100")
print("configurations and varying how noisy the validation estimate is:")
print()
print(f"{'validation noise':>18}{'reported':>11}{'winner true':>14}"
      f"{'optimism':>11}")
print("-" * 54)
nz = {}
for s in (0.004, 0.012, 0.028, 0.060):
    r = automl(100, noise=s)
    nz[s] = r
    print(f"{s:>18.3f}{r[0]:>11.4f}{r[1]:>14.4f}{r[2]:>11.4f}")

print()
print()
print("A final holdout the search never touched. It does not improve the model")
print("-- the same configuration wins -- it corrects the NUMBER.")
print()
print(f"{'configs tried':>15}{'reported, no holdout':>22}"
      f"{'reported, with holdout':>24}{'truth':>9}")
print("-" * 70)
ho = {}
for n in (25, 100, 500, 2000):
    a = automl(n)
    b = automl(n, final_holdout=True)
    ho[n] = (a[0], b[0], a[1])
    print(f"{n:>15}{a[0]:>22.4f}{b[0]:>24.4f}{a[1]:>9.4f}")

print()
print()
print("And the denominator problem, which is ch:aids-agentic-eda's exactly. Two")
print("teams report the same number and did different amounts of searching:")
print()
print(f"{'team':>28}{'configs':>10}{'reported':>11}{'actually':>11}")
print("-" * 60)
for label, n in (("careful, 20 configs", 20), ("exhaustive, 2000 configs", 2000)):
    r = automl(n)
    print(f"{label:>28}{n:>10}{r[0]:>11.4f}{r[1]:>11.4f}")
print()
a20, a2000 = automl(20), automl(2000)
print(f"   Reported scores differ by {a2000[0] - a20[0]:+.4f}.")
print(f"   True quality differs by  {a2000[1] - a20[1]:+.4f}.")
print(f"   Without the config count, the two reports are not comparable.")

print(f"""
The optimism column is the tax on searching, and it grows without bound: 
{tab[1][2]:+.4f} at one configuration and {tab[2000][2]:+.4f} at {2000}
(eq:selection-optimism-grows-with-search).

The second table separates what search buys from what it appears to buy, and the
regularity is striking. Across every search size, **about
{sp[100][2]:.0%} of the apparent gain is real** and the rest is the maximum's
upward bias. Going from one configuration to two thousand appears to buy
{sp[2000][0]:+.4f} and actually buys {sp[2000][1]:+.4f}.

That two-thirds figure is not a universal constant -- it follows from the ratio of
validation noise to genuine configuration spread -- but the SHAPE is general.
Searching harder always buys something, and always reports more than it bought.

The noise table shows what controls the ratio, and contains a second finding worth
separating out. As validation noise rises from {0.004:.3f} to {0.060:.3f}, optimism
goes from {nz[0.004][2]:+.4f} to {nz[0.060][2]:+.4f} -- expected. But the
winner-true column FALLS, from {nz[0.004][1]:.4f} to {nz[0.060][1]:.4f}.

**A noisy validation estimate does not merely inflate the reported score; it
selects a worse configuration**, because the argmax is increasingly driven by which
config got the luckiest split rather than which is best. So the cheapest
improvement to an AutoML pipeline is usually not a bigger search -- it is a less
noisy validation estimate, which improves the model AND the honesty of its score at
the same time.

That is a rare thing in this part: an intervention with no trade-off.

The holdout table is the fix and it is worth being precise about what it does. At
{2000} configurations the search reports {ho[2000][0]:.4f}; a final holdout the
search never touched reports {ho[2000][1]:.4f} against a truth of
{ho[2000][2]:.4f}.

**The holdout does not improve the model.** The same configuration wins either way.
It corrects the number, which is what was wrong.

And the last table is ch:aids-agentic-eda's denominator problem, arriving at the
model stage in a suit. A careful team trying {20} configurations reports
{a20[0]:.4f}; an exhaustive team trying {2000} reports {a2000[0]:.4f}. The reported
gap is {a2000[0] - a20[0]:+.4f} and the true gap is {a2000[1] - a20[1]:+.4f}.

**Without the configuration count, two validation scores are not comparable** --
and an AutoML report gives you the score and rarely the count. That is the same
sentence as the previous chapter's, about a different search, with the same
resolution: a holdout the search never saw needs no denominator.

Which gives this chapter and the last one a single rule.

**Any process that searches and reports its best result must be scored on data the
search did not touch.** Exploration, feature engineering and model selection are
three instances; each one currently reports a maximum and calls it an estimate.""")
```

## 9. Practical Example

The first listing offers forty honest features. They move the score toward the
problem's real ceiling of $0.88$. It also offers twelve leaking features. They
move validation toward $1.00$ and deployment not at all:

```
  features selected  validation   deployed     gap  leaks used
--------------------------------------------------------------
                  2       0.885      0.620   0.265         2.0
                 10       0.999      0.620   0.379        10.0
                 20       1.000      0.802   0.198        12.0
                 40       1.000      0.876   0.124        12.0
```

At ten features the model reports $0.999$ and deploys at the baseline — **it
learned nothing and validated perfectly.** Notice that the gap *narrows* as you add
features, from 0.379 at ten to 0.124 at forty. That is because the leaks run out.
A leakage problem looks worst when the feature count is small.

Greedy selection compared with random selection:

```
            at 10 features   validation   deployed
--------------------------------------------------
      greedy (by val lift)        0.999      0.620
          random selection        0.936      0.797
                difference       +0.063     -0.177
```

**The search wins on the number that is reported and loses on the one that
matters** ({{eq:leakage-inverts-the-verifier}}). The reason: leaking features have
the highest validation lift, and ranking by validation lift is all the search
does.

The guard:

```
  guard strength  validation   deployed     gap  leaks used
-----------------------------------------------------------
              0%       0.999      0.620   0.379        10.0
             80%       0.938      0.795   0.143         2.4
            100%       0.822      0.822   0.000         0.0
```

**A leakage guard makes your number worse and your model better**
({{eq:guards-cost-the-metric}}). Deployed performance changes by $+0.202$. The
reported score changes by $-0.177$. Every incentive in a team judged on
validation points away from installing it.

And the free detector:

```
                            system   validation   deployed
----------------------------------------------------------
      40 honest features, no leaks        0.879      0.879
   10 features, 10 of them leaking        0.999      0.620
```

The leaking model reports a score that no honest model on this problem can reach.
**A validation score above the problem's ceiling is a fact about the pipeline**
({{eq:ceiling-is-the-detector}}). Catching it costs one sentence written in
advance.

The second listing runs AutoML searches:

```
  configs tried   reported   winner true   optimism  best available
-------------------------------------------------------------------
              1     0.7796        0.7801    -0.0006          0.7801
            100     0.8664        0.8094     0.0570          0.8302
           2000     0.8982        0.8202     0.0780          0.8487
```

Read the last row. The search reports 0.8982, but the winner is truly worth only
0.8202. The gap, 0.0780, is pure optimism.

Splitting apparent gain from real gain:

```
  configs tried  apparent gain   real gain   share real
-------------------------------------------------------
              5        +0.0405     +0.0135        33.3%
            100        +0.0868     +0.0292        33.7%
           2000        +0.1186     +0.0400        33.7%
```

**About a third of the apparent gain from searching is real**, and that holds at
every search size ({{eq:selection-optimism-grows-with-search}}). The reason is
that the share is $\tau^2/(\tau^2+\sigma^2)$, a signal-to-noise ratio with no
$N$ in it.

Noise:

```
  validation noise   reported   winner true   optimism
------------------------------------------------------
             0.004     0.8311        0.8291     0.0019
             0.060     0.9385        0.7963     0.1423
```

Look at the winner-true column: it *falls*, from 0.8291 to 0.7963. **A noisier
validation estimate selects a worse configuration**
({{eq:noise-selects-worse}}), not just a worse-measured one. So reducing noise
improves the model and the honesty of its score at the same time.

The fix:

```
  configs tried  reported, no holdout  reported, with holdout    truth
----------------------------------------------------------------------
            100                0.8662                  0.8097   0.8089
           2000                0.8982                  0.8193   0.8194
```

With the holdout, the reported score sits almost on top of the truth. **The
holdout does not improve the model — it corrects the number.**

And the denominator:

```
                        team   configs   reported   actually
------------------------------------------------------------
         careful, 20 configs        20     0.8441     0.8017
    exhaustive, 2000 configs      2000     0.8985     0.8196
```

The reported scores differ by $+0.054$. The true quality differs by $+0.018$. In
plain words: two thirds of the difference between the teams is luck.
**Without the configuration count, two validation scores are not comparable.** And
an AutoML report gives you the score and rarely the count.

## 10. Production Considerations

Write down the score that would be too good, before you run the search. It takes
one sentence and it catches the pipeline's worst failure.

Where your data allows it, use point-in-time joins rather than leakage detection.
They make time-based leakage impossible, not just detectable.

Compute every total and average inside the training fold only. It is mechanical,
and people often skip it.

Make deployed performance, not validation, the team's headline metric.
{{eq:guards-cost-the-metric}} says that any team judged on validation is being
judged against the quality of its own model.

Split the data three ways and touch the test set once. Look twice and it is a
validation set again.

Report the number of configurations tried next to the score. Without it, the
score cannot be compared to anything.

Spend extra compute on better validation before a bigger search — more folds,
grouped splits, larger validation sets. It is the only intervention here with no
trade-off.

And treat a suspiciously good result as a pipeline problem to investigate, not a
modelling success to announce.

## 11. Common Mistakes

**Trusting automated feature selection.** It ranks features by the very measure
that leaks push highest.

**Judging the team on validation score.** This is guaranteed to work against
leakage guards.

**Adding features when a small model looks too good.** The gap closes, but the
problem stays.

**Reporting the best-of-$N$ validation score.** It is a maximum, not an estimate.

**Comparing scores across teams without the search size.** They are not
comparable.

**Reusing the test set.** It becomes a validation set the second time you look.

**Buying a bigger search instead of a better estimate.** You get a third of the
apparent return, when another option has no trade-off at all.

**Having no stated ceiling.** The free detector, left unused.

## 12. Failure Modes

*Leaking model in production.* It validates almost perfectly, predicts nothing,
and was the top-scoring candidate at every review.

*Guard rejected on metrics grounds.* A correct fix is refused because it lowered
the number the team is judged on.

*Optimistic launch estimate.* A model is promised at its searched score and
delivers its true score. People then blame the difference on *distribution shift*
(the world changing after launch).

*Noise-selected configuration.* The luckiest split wins, in a pipeline where
nobody ever made validation less noisy.

*Exhausted holdout.* A test set is checked again and again during a project until
it carries no information.

*Incomparable benchmarks.* Two systems are ranked on numbers that came from
searches of different sizes.

## 13. Alternatives

**Manual feature engineering.** It is slower. It picks features a person can
explain, which is an imperfect but real leakage filter. In
{{sec:9-practical-example}}, random selection deployed better than the greedy
search.

**Feature stores with point-in-time correctness.** The structural answer: leakage
becomes impossible rather than something you detect.

**Nested cross-validation.** This runs one cross-validation inside another. It
gives an unbiased estimate without a separate test set. It costs a lot of compute,
and it is the right choice when data is scarce.

**Bounded search.** Fix the number of configurations before you start. Then the
denominator is known and can be reported. This is the pre-registration idea from
{{ch:aids-agentic-eda}}, in this setting.

**Deployment-shadow evaluation.** Score candidates on live traffic without acting
on their predictions. It is expensive and slow. But by definition it is the only
estimate free of both failures.

## 14. Evaluation

For every model you ship, measure the gap between validation and deployed
performance. That gap directly measures both failures. Most organisations have the
data and never compute it.

Plant known leaks on purpose and measure what fraction your guards catch.

Report the search size with every score. Refuse comparisons that lack it.

Measure your validation noise directly: repeat the split and look at how much the
score moves. That number decides what your search is worth.

Track how many times each project has looked at its test set.

And audit, as a group, every model whose validation score beat the stated ceiling.

## 15. Advanced Concepts

**Automated point-in-time correctness verification.** Checking by machine that a
feature pipeline only uses data from the right time, instead of trusting the
author. {{maturity:EMERGING}}.

**Optimism-corrected reporting.** Estimating the selection bias with maths and
subtracting it from a search's reported score, so you do not need a held-out set.
{{maturity:EXPERIMENTAL}}.

**Search under a declared budget.** Making the configuration count a standard,
reported number. That would make systems comparable again.

**Ceiling estimation.** {{eq:ceiling-is-the-detector}} needs $\bar{D}$. Estimating
the unavoidable error from data, instead of from judgement, is an old problem with
no general solution. {{maturity:RESEARCH FRONTIER}}.

## 16. Connection to Previous Chapters

The denominator problem from {{ch:aids-agentic-eda}} is exactly this chapter's
second half. A search reports its maximum, the count goes unreported, and the
holdout is the only method that does not need the count.

The verifier-argmax finding from {{ch:rsn-test-time-compute}} is the mechanism
underneath. Picking the top option under an imperfect scorer picks the scorer's
errors. Leakage and selection optimism are both that.

The strongest verifier from {{ch:aids-stack}} turns out to be strong only under
conditions. It is strong against most errors, and one class of error turns it
upside down.

The containment argument from {{ch:ag-security}} comes back as point-in-time
joins: make the failure impossible rather than detectable.

The components result from {{ch:as-single-agent}} is echoed by
{{cite:chan2024mlebench}}'s finding that scaffolding mattered as much as the model.

Next: {{ch:aids-autonomous}} pushes these failures to their limit. It looks at
systems that run the whole loop and judge their own output.

## 17. Exercises

1. Derive the real-gain share from
   {{eq:selection-optimism-grows-with-search}}. Confirm it does not depend on
   $N$.

2. Build a temporal availability check for a feature pipeline you have. Count
   what it rejects.

3. Add a class of partial leaks — features that leak only some information. Find
   the point where the greedy search stops preferring them.

4. At a fixed budget, compare extra compute spent on more folds with extra compute
   spent on more configurations.

5. Model test-set reuse: score $k$ times and pick the best. How many looks before
   the holdout is used up?

6. Estimate a ceiling for a problem you work on. Check your past models against
   it.

## 18. Interview Questions

1. Why is automated feature engineering a search for leakage?

2. You install a leakage guard and validation drops four points. What do you tell
   your manager?

3. Your churn model validates at $99\%$. What do you do first?

4. AutoML tried two thousand configurations and reports $0.90$. What is the model
   really worth?

5. You have budget for either a larger search or more cross-validation folds.
   Which do you choose, and why?

6. Two teams both report $0.89$. What do you need to know to compare them?

## 19. Research Questions

1. Can point-in-time correctness be checked automatically for any feature
   pipeline?

2. Can selection optimism be corrected with maths well enough to replace a
   holdout?

3. If reporting search size became normal practice, would it change how people
   behave?

4. Can unavoidable error be estimated well enough to make the ceiling detector
   automatic?

5. How much of the reported year-on-year progress in applied modelling is really
   selection optimism from ever-bigger search budgets?

## 20. Chapter Summary

The model stage has the pipeline's strongest verifier. It fails in two ways, and
both come from the fact that automation searches.

**Leakage turns the verifier upside down.** A leaking feature raises validation and
adds nothing once deployed. So a search that ranks by validation lift takes every
leak before any honest feature ({{eq:leakage-inverts-the-verifier}}). At ten
features the greedy search scored $0.999$ on validation and $0.620$ deployed — the
baseline. Against random selection it won by $0.063$ on the reported number and
lost by $0.177$ on the real one.

The fix is unattractive by its nature. A leakage guard moved deployed performance
by $+0.202$ and the reported score by $-0.177$ ({{eq:guards-cost-the-metric}}).
**A guard makes your number worse and your model better.** So any team judged on
validation is judged against the quality of its own model. The free detector is a
ceiling stated in advance. A score above what the problem allows is a fact about
the pipeline ({{eq:ceiling-is-the-detector}}).

**Selection optimism inflates the verifier.** The best-of-$N$ validation score is a
maximum over noisy measurements. **About $34\%$ of the apparent gain from
searching is real.** That share stays the same from five configurations to two
thousand, because it equals $\tau^2/(\tau^2+\sigma^2)$, which has no $N$ in it
({{eq:selection-optimism-grows-with-search}}).

Noise hurts twice, in the same direction. It inflates the report *and* worsens the
choice. As validation noise rose, the winner's true quality fell from $0.829$ to
$0.796$ ({{eq:noise-selects-worse}}). So **spending compute on a less noisy
validation estimate beats spending it on a bigger search.** It is the only
intervention in this part with no trade-off.

A final holdout corrects the number without changing the model. It does not need
to know the search size. That joins this chapter and the last into one rule:
**any process that searches and reports its best result must be scored on data
the search did not touch** ({{eq:search-must-be-scored-off-search}}). Exploring
data, engineering features and selecting models are three examples. Each one
today reports a maximum and calls it an estimate.

## 21. Further Reading

{{cite:chan2024mlebench}} is the best public measurement here, and its design is
the reason. Kaggle grades on a held-out set the competitor never sees. So its
$16.9\%$ medal rate is free of selection optimism and can be compared directly
with human performance under the same rule. Its finding about scaffolding is the
result that carries over most widely.

Read {{cite:brown2024monkeys}} for what repeated sampling buys, and for what
chooses among the samples. It has the same argmax structure this chapter finds
when choosing configurations.

Read {{cite:huang2024dacode}} for modelling as one stage of an agent task, and
{{cite:testini2025dsautomation}} for why this stage is the best-evaluated one.

Read {{ch:rsn-test-time-compute}} for the verifier-argmax mechanism underneath
both failures, and {{ch:aids-agentic-eda}} for the denominator problem this
chapter inherits.
