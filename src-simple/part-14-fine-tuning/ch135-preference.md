---
id: ft-preference
number: 135
part: XIV
tier: full
status: draft
requires: [ft-synthetic, ft-datasets, fm-rlhf, fm-dpo]
provides: [annotator-agreement, agreement-caps-measurement, noise-is-a-tax,
           comparison-cancels-the-bar, bar-drift, rubric-as-leverage,
           preference-budget-order]
citations: [ethayarajh2024kto, rafailov2023, ouyang2022, zhou2023lima,
            wang2023selfinstruct]
---
## 1. Learning Objectives

By the end of this chapter you will be able to:

- Explain why *annotator agreement* limits what you can **measure**, even when it
  does not limit what you can **learn**. Annotator agreement is how often two
  people who label the same example give the same answer.
- Recognise the *instrumentation failure* that makes a working reward model look
  broken. An instrumentation failure is a problem with your measuring tool, not
  with the thing you are measuring.
- Choose between binary feedback (thumbs up or down on one answer) and pairwise
  feedback (pick the better of two answers). You will base the choice on a
  property of your own annotators, not on what a paper recommends.
- Explain the exact cancellation that makes comparisons immune to *bar drift*.
  Bar drift means different annotators using different standards for "good".
- Order a preference-data budget so the cheapest fix comes first.

## 2. Why This Matters

{{part:9}} derived Bradley–Terry, RLHF and DPO. These are the training objectives
that turn human preferences into a better model. **This chapter is about the data
those objectives consume.** It is also about two numbers that almost nobody
reports.

**The first number is annotator agreement.** {{sec:9-practical-example}} trains a
*reward model* on preferences from an annotator who is poor at telling answers
apart (a "low-discrimination" annotator). A reward model is a model that learns to
score answers the way people would. In this experiment, two annotators agree
**56.9%** of the time. The reward model is **71.3%** accurate against the *latent
truth*, which means the real, hidden answer to "which is better?". Yet it scores
only **58.9%** against a held-out annotator label.

**So the model is far better than its own evaluation says.** The evaluation is not
badly built. The problem is that the held-out labels come from the same noisy
process as the training labels. Even a *perfect* model would still disagree with
them as often as the annotator makes mistakes.

**That cuts both ways.** A reward-model accuracy of 59% might mean the model is
nearly as good as possible on a task where the right answer is genuinely unclear.
Or it might mean the model is badly broken on a task with clear answers. **The
number alone cannot tell you which, and the agreement rate is almost never
published beside it.**

**The scaling result is not what the first table leads you to expect.** Going from
500 to 32,000 training pairs takes the noisy annotator's model from **0.567 to
0.762** accuracy against the truth. That is close to the clean annotator's
**0.786**. **Unbiased annotator noise is a tax on data efficiency, not a ceiling on
capability.** In plain words: noise makes you pay more, roughly 4× the budget for
the same result, but it does not stop you getting there.

**Put the two facts together and you get the failure that matters.** You *can* buy
your way past noisy labels with more data. But you can *never measure* that you
did. Picture a team watching a reward model that refuses to score above the high
fifties. They decide the approach is not working and stop. Meanwhile the model is
at 71% on what they actually care about.

**The second number is bar drift**, and it decides between binary and pairwise
feedback. With zero drift, binary wins (**0.758** against **0.744**), because it
gets twice as many judgements for the same money. With high drift, binary **falls
off a cliff to 0.636**. Pairwise stays **exactly flat at every drift level**. That
flatness is not just robustness. It comes from an exact cancellation, which you
will see below.

{{maturity:ESTABLISHED}} Preference data collection. {{maturity:MATURE}} Binary
feedback objectives. {{maturity:EMERGING}} Treating agreement and bar spread as the
first things you measure, not afterthoughts.

## 3. Prerequisites

{{ch:fm-rlhf}} and {{ch:fm-dpo}} cover the objectives: Bradley–Terry, the KL
penalty (a cost for drifting too far from the starting model) and the implicit
reward. **This chapter does not repeat them.** You also need {{ch:ft-datasets}}
for provenance (knowing where each example came from) and group splits (keeping
related examples on the same side of the train/test split). Preference pairs need
these in exactly the same way. Finally, {{ch:ft-synthetic}} introduced the
difference between systematic and random errors. Bar drift is one example of a
systematic error.

> **NOTE:** The word *alignment* has several meanings. {{part:9}} uses it to mean
> making a model behave as intended. {{ch:emb-what-they-are}} uses it in a
> geometric sense, about vectors pointing the same way. **This chapter means the
> first one.**

## 4. Intuitive Explanation

### Agreement bounds the ruler, not just the model

Everyone expects noisy labels to limit what a model can learn. The half that
people overlook is that **noisy labels limit what you can measure, by exactly the
same amount.**

Suppose two annotators agree 57% of the time. Now imagine a model that predicts
the *truth* perfectly. It will still disagree with a randomly chosen held-out
label 43% of the time, because the label itself is often wrong. **So the highest
score you can measure is set by the agreement rate, not by 100%.** It is like
marking an exam with an answer key that has mistakes in it: even a perfect student
loses marks.

The gap between "accuracy against truth" and "accuracy against labels" is
**+0.124** when agreement is low. It is only **+0.008** when agreement is high.
Clean labels make the measurement honest. Noisy labels make it pessimistic, by an
amount that nobody usually calculates.

### But noise is a tax, not a wall

Here the measurement went against what you would naturally expect. More data
*does* let the model climb past the annotator's own accuracy. The score goes
**0.567 → 0.762** as the budget grows by 64×, and ends near the clean annotator's
0.786.

**The reason is that this noise is unbiased.** An annotator who is merely
*uncertain* makes mistakes in both directions about equally often. With enough
independent labels, those mistakes average out, just as many coin flips average
out to half heads. Now compare where the two annotators reach the same accuracy.
The clean annotator's model hits **0.773 at 8,000 pairs**. The noisy one has still
not matched that at 32,000. **So you pay more than 4× the budget for the same
result.**

> **The useful lesson comes from combining the two facts. Neither one gives it
> alone.** You can buy your way past noisy preference labels with more data. But
> you can never measure that you did. So the project gets cancelled for a reason
> that is really a flaw in its own measuring tool.

### Binary or pairwise: ask about your annotators

{{cite:ethayarajh2024kto}} makes a strong practical argument for binary feedback.
A product in use produces thumbs-up and thumbs-down clicks for free, in amounts no
paid comparison campaign can match. The counter-argument is that a comparison
carries more information per judgement. That is also true.

**Neither argument settles it, because the fair comparison is at equal
*annotation budget*.** A pairwise judgement needs the annotator to read two items.
A binary one needs only one. So **binary starts with twice as many judgements for
the same money.**

What actually decides it is that annotators do not share the same bar. Ask "is
this good?" and each person applies their own threshold. On top of that, **real
annotation is routed**. One person takes the coding questions, another takes the
writing questions. So *which* bar an item has to clear depends on *what the item
is about*.

**A comparison is immune to this.** The annotator's bar appears on both sides of
the comparison and subtracts out. **A rating is not immune.** The label is
"quality minus bar", and nothing in the data tells you what the bar was. Think of
two teachers marking essays: one is strict, one is lenient. If each just says
"pass" or "fail", you cannot tell good essays from lenient marking. If each only
says which of two essays is better, the strictness does not matter.

### And it is a cliff, not a slope

The shape of the result matters as much as its direction:

```text
   bar drift    binary       pairwise
   ─────────    ──────       ────────
        0.0      0.758          0.744     binary wins on volume
        0.3      0.748          0.751     level
        0.6      0.754          0.741     level
        1.0      0.636          0.749     binary collapses
```

**Binary is fine, even better, up to a threshold. After that it is much worse.**
So the question "how much do our annotators disagree about where the bar is?" is
not just nice to know. It is the variable that decides which data to buy, and it
has a **sharp** answer.

**The damage is not limited to the border between topics.** At high drift,
*within*-topic accuracy is **0.636** and across-topic accuracy is **0.624**. These
are barely different. The routed bars spoil the learned score so badly that
ordering fails inside a single topic too. The reason is that one smooth function is
being fitted to labels produced by four different questions, one per annotator's
bar.

### A hypothesis that failed, and why it is worth reporting

The expectation going in was this. If the reward model only sees comparisons
within the same topic, it never learns how the topics compare to each other. It
would rank answers correctly inside each topic, but the *offsets between* topics
would be left unknown, or "unidentified". So some share of comparisons that span
two topics would be load-bearing, meaning the result would depend on them.

**It made no difference.** The score was 0.735 with 30% spanning pairs and 0.734
without, using the same number of samples.

**The reason is more useful than the hypothesis was.** A reward model is a smooth
function of an answer's content. It is not a lookup table with a separate free
number for each topic. Topics overlap in *feature space* (the space of patterns the
model uses to describe an answer). So an ordering learned in one region also
constrains the function in nearby regions. The offsets between topics are then
pinned down *implicitly*, without any direct comparison.

> **This comes with a condition you should check, not assume.** It relies on the
> topics not being truly separate inside the reward model's representation. A
> model with separate specialist heads for each topic, or topics with no shared
> features at all, would bring the original worry back.

## 5. Formal Explanation

### 5.1 The measurement ceiling

Let $y^{*}$ be the latent preference (the true answer) and $\tilde{y}$ an
annotator's label, with $P(\tilde{y} = y^{*}) = p$. In words, the annotator is
right with probability p. For a model $\hat{y}$ with true accuracy
$a = P(\hat{y} = y^{*})$, the *measured* accuracy against a single held-out label
is

$$ \mathcal{A}_{\text{obs}} = a p + (1-a)(1-p) $$ (eq:agreement-caps-measurement)

At $a = 1$ this is $p$. **So the ceiling is the annotator's own accuracy.** Two
annotators agree at rate $\alpha = p^2 + (1-p)^2$: either both are right or both
are wrong. That means you can work out $p$ from a sample where every item is
labelled twice:

$$ p = \tfrac{1}{2}\left(1 + \sqrt{2\alpha - 1}\right) $$ (eq:p-from-agreement)

**{{eq:p-from-agreement}} is the whole reason to double-label.** It turns a score
you cannot interpret into one you can. Turning
{{eq:agreement-caps-measurement}} around gives the true accuracy:

$$ a = \frac{\mathcal{A}_{\text{obs}} + p - 1}{2p - 1} $$ (eq:deconvolved-accuracy)

At $\alpha = 0.569$, $p \approx 0.686$. Then $\mathcal{A}_{\text{obs}} = 0.589$
gives $a \approx 0.735$. That is close to the measured 0.713. In plain words: the
formula recovers the real accuracy from the gloomy measured one, to within about
two percentage points.

### 5.2 Why the noise is a tax rather than a wall

Under Bradley–Terry noise, the label is correct with probability
$\sigma(\beta \Delta q)$. Here the difference in quality between the two answers
goes through a sigmoid, an S-shaped curve that turns any number into a probability.
This noise is **unbiased**: $\mathbb{E}[\tilde{y}] $ is a monotone function of
$\Delta q$. "Monotone" means it always moves in the same direction: the bigger the
quality gap, the more likely the label is right. So the best possible ranking under
the noisy labels is the *true* ranking. Therefore

$$ \lim_{n \to \infty} \hat{a}(n) = a^{*} \quad \text{for any } \beta > 0 $$ (eq:noise-is-a-tax)

The speed of approach is set by the label entropy (how uncertain each label is).
Halving the remaining error costs roughly $4\times$ the data, and the constant in
front is $\beta$.

**{{eq:noise-is-a-tax}} is why "our annotators are unreliable" is a statement about
budget, not about capability.** That holds only if the unreliability is
*uncertainty* rather than *bias*. Uncertainty averages out. Bias does not.

### 5.3 Why comparisons cancel the bar

Take an annotator with bar $b$ rating item $x$:

$$ \tilde{y}_{\text{bin}}(x) = \mathbb{1}\big[q(x) - b + \varepsilon > 0\big] $$

Now compare $x_a$ and $x_b$:

$$ \tilde{y}_{\text{pair}}(x_a, x_b) = \mathbb{1}\big[(q(x_a) - b) - (q(x_b) - b) + \varepsilon > 0\big] = \mathbb{1}\big[q(x_a) - q(x_b) + \varepsilon > 0\big] $$ (eq:comparison-cancels-the-bar)

**{{eq:comparison-cancels-the-bar}} is exact, not approximate.** That is why the
pairwise columns in the table are flat, not merely stable. $b$ does not appear at
all.

### 5.4 Why bar drift is systematic, not noise

If annotators were assigned at random, $b$ would be independent of $x$, and

$$ \mathbb{E}_b\big[\sigma(\beta(q(x) - b))\big] = g(q(x)) $$

This is a **monotone** function of $q$, so ranking survives. Better items still
get higher probabilities of a thumbs-up. Random assignment makes drift harmless.

**Routed assignment breaks this.** With $b = b_{t(x)}$ for topic $t(x)$, the bar
now depends on the topic of the item:

$$ \mathbb{E}[\tilde{y} \mid x] = \sigma\big(\beta(q(x) - b_{t(x)})\big) $$ (eq:bar-drift)

This is **not** a monotone function of $q(x)$ alone. **{{eq:bar-drift}} is
{{ch:ft-synthetic}}'s systematic error in a new setting.** It is a consistent bias
tied to the content, and more data confirms it instead of washing it out.

> **IMPORTANT:** This is the sharpest practical lesson in the chapter.
> **Annotators with different bars are safe if they are assigned at random. They
> are not safe if they are routed by topic.** And routing is the default, because
> work naturally gets assigned by expertise.

### 5.5 The budget comparison

Say each item read costs $c$. Then a budget $B$ buys $B/c$ ratings or $B/2c$
comparisons. For the two to give equal quality you need

$$ \mathcal{A}_{\text{bin}}(2N) \;\gtrless\; \mathcal{A}_{\text{pair}}(N) $$ (eq:budget-crossover)

The measurement settles this: **binary wins below the drift threshold and loses
above it.** The crossover lies between drift 0.6 and 1.0 in these units.

## 6. Mathematical Foundation

### 6.1 The deconvolution, worked both ways

*Deconvolution* here means undoing the blur that noisy labels add to the score. At
high discrimination, $\alpha = 0.910 \Rightarrow p = 0.951$. Then
$\mathcal{A}_{\text{obs}} = 0.758$ gives
$a = (0.758 + 0.951 - 1)/(2 \times 0.951 - 1) = 0.786$, against a measured 0.766.

**The correction is worth 0.028 at high agreement and 0.146 at low agreement.**
That imbalance is the point. {{eq:deconvolved-accuracy}} matters most exactly when
the raw number looks worst, and that is when teams give up.

### 6.2 Why the collapse is a cliff

Ranking survives {{eq:bar-drift}} as long as the differences between bars are
small compared with the spread of quality inside each topic:

$$ \max_{t,t'} |b_t - b_{t'}| \lesssim \text{sd}\big(q \mid t\big) \;\Longrightarrow\; \text{ordering mostly preserved} $$ (eq:drift-threshold)

Above that point, cross-topic comparisons flip over all at once instead of getting
gradually worse. **{{eq:drift-threshold}} explains the shape.** Below the
threshold, the distortion is roughly monotone. Once the offsets exceed the signal,
the behaviour changes completely, like ice turning to water at a fixed
temperature.

**It also explains why within-topic accuracy falls too.** A single smooth model
fitted to four labellings, each shifted by a different offset, cannot satisfy all
of them at once. So it compromises everywhere, not just at the borders.

### 6.3 Implicit identification of offsets

Here is the failed hypothesis, stated properly. Let the score be $s_\theta(x)$
with $\theta$ in a smooth class of functions. Comparisons within a topic give
$s(x_a) > s(x_b)$ for $t(x_a) = t(x_b)$. **Suppose the topics overlap.** That is,
$\exists\, x$ with non-negligible density under two topics' feature
neighbourhoods: some answers look like they belong to both topics. Then continuity
of $s_\theta$ (the function has no sudden jumps) carries the ordering across the
border. There is no free per-topic constant left to be unknown.

$$ \text{offsets identified} \iff \text{topics not separated in } \text{supp}(\phi) $$ (eq:implicit-identification)

> **MATH NOTE:** {{eq:implicit-identification}} is why the spanning column made no
> difference here. It is also exactly what to check before you assume it holds
> elsewhere. A *mixture-of-experts* reward model (one built from separate
> sub-models, each handling part of the input), or topics in fully separate
> regions of feature space, breaks the "if" part. Then spanning comparisons *are*
> load-bearing. **The experiment disproves the hypothesis in this setting. It does
> not disprove it in general.**

## 7. Internal Mechanics

```mermaid {#fig:pref-pipeline caption="A preference-data pipeline with the two measurements that should come first, and usually come last. Agreement determines whether any reward-model score is interpretable (eq:agreement-caps-measurement); bar spread determines whether free binary feedback is an asset or a liability (eq:bar-drift). Both are afternoon-sized measurements that change what you buy."}
flowchart TB
    RUB["rubric + worked examples<br/>THE highest-leverage artefact"] --> POOL["annotator pool"]
    POOL --> CAL{{"calibration set,<br/>double-labelled"}}
    CAL -->|"agreement rate"| M1["is any RM score<br/>interpretable?"]
    CAL -->|"bar spread"| M2["binary or pairwise?"]
    M2 -->|"tight"| BIN["binary: free, 2x volume"]
    M2 -->|"wide"| PAIR["pairwise: bar cancels<br/>eq:comparison-cancels-the-bar"]
    BIN --> RM["reward model / DPO"]
    PAIR --> RM
    M1 -->|"deconvolve<br/>eq:deconvolved-accuracy"| REPORT["report BOTH numbers"]
    RM --> REPORT
```

### 7.1 The order to spend in

1. **Write the rubric.** A *rubric* is the written guide that tells annotators
   what "better" means. It changes bar spread, which decides everything after it,
   and it costs less than any amount of labels.
2. **Double-label a calibration set.** A calibration set is a small shared set of
   items that every annotator labels. It gives you agreement (for
   {{eq:deconvolved-accuracy}}) and each annotator's rate of saying "good" (for
   {{eq:bar-drift}}). Both come from the same afternoon of work.
3. **Choose the format** (binary or pairwise) from the bar spread, not from a
   paper.
4. **Then scale up**, expecting the rate given by {{eq:noise-is-a-tax}}.
5. **Report agreement beside every reward-model number.**

### 7.2 If you are stuck with routed binary feedback

You cannot turn thumbs-up clicks from a live product into comparisons after the
fact. There is nothing to compare them with. Here is what you *can* do:

| Remedy | Cost | Removes |
|---|---|---|
| shared calibration set per annotator | one afternoon | most of {{eq:bar-drift}} |
| per-annotator offset correction | trivial once measured | the identifiable part |
| randomise assignment where possible | scheduling friction | **all** of it |
| commission a small pairwise set | real | anchors the scale |

**Randomising assignment is the strongest fix and the least used.**
{{sec:5-formal-explanation}} shows that random assignment turns drift into a
harmless monotone distortion. It does cost you expertise-matching, and that is
often a real loss. But it should be a choice you make on purpose, not an accident.

### 7.3 What neither format fixes

Both formats share a deeper problem: **"better" is not a property of a response on
its own.** It depends on who asked and why. A rubric can deal with that. Neither a
training objective nor a data format can. This is why the sections on choosing
annotators in {{cite:ouyang2022}} are the least retold and most useful part of that
paper.

## 8. Implementation

```python {tier=A name=agreement-caps-measurement}
"""Annotator agreement is the ceiling, and it is also the measuring stick.

part:09 derived the Bradley-Terry model and the DPO objective. This listing is
about the data those objectives consume, and about a number that is almost never
reported alongside a reward-model result: how often two annotators labelling the
same pair give the same answer.

That number matters twice, and the second time is the one people miss. It bounds
what the reward model can LEARN, which is expected. It also bounds what any
evaluation can MEASURE, because the held-out labels come from the same noisy
process (eq:agreement-caps-measurement) -- so a perfect reward model scores the
agreement rate, not 100%.
"""
import numpy as np

rng = np.random.default_rng(191)

D, NF = 10, 400
N_ITEMS = 20000

W_Q = rng.normal(size=D)


def quality(X):
    """The latent quality a preference is 'really' about."""
    return np.tanh(X @ W_Q / np.sqrt(D)) + 0.35 * X[:, 0]


W_RF = rng.normal(size=(D, NF)) * 0.9
B_RF = rng.uniform(0, 2 * np.pi, NF)


def feat(X):
    return np.cos(X @ W_RF + B_RF)


def annotate(qa, qb, beta):
    """A noisy annotator. beta is discrimination: high beta means the annotator
    reliably picks the better item, low beta means close calls are coin flips.
    This is the Bradley-Terry likelihood used as a NOISE model rather than as a
    training objective."""
    p = 1.0 / (1.0 + np.exp(-beta * (qa - qb)))
    return (rng.random(len(p)) < p).astype(int)


def train_rm(Xa, Xb, y, steps=500, lr=1.0, lam=1e-3):
    """Fit a scoring function under the Bradley-Terry loss on pair differences."""
    Pa, Pb = feat(Xa), feat(Xb)
    Dm = Pa - Pb
    w = np.zeros(NF)
    for _ in range(steps):
        z = Dm @ w
        p = 1.0 / (1.0 + np.exp(-z))
        g = Dm.T @ (p - y) / len(y) + lam * w
        w -= lr * g
    return w


def make_pairs(n):
    Xa = rng.normal(size=(n, D)); Xb = rng.normal(size=(n, D))
    return Xa, Xb, quality(Xa), quality(Xb)


BETAS = (0.8, 1.5, 3.0, 8.0)
N_TRAIN = 8000

Xta, Xtb, qta, qtb = make_pairs(6000)
truth_te = (qta > qtb).astype(int)

print(f"{N_TRAIN:,} training pairs, {len(truth_te):,} test pairs. The reward "
      f"model never\nsees the latent quality -- only the annotator's choices.\n")
print(f"{'annotator':>10}{'two annotators':>17}{'RM accuracy':>14}"
      f"{'RM accuracy':>14}{'apparent':>11}")
print(f"{'beta':>10}{'agree':>17}{'vs TRUTH':>14}{'vs LABELS':>14}"
      f"{'shortfall':>11}")
print("-" * 66)

rows = {}
for beta in BETAS:
    Xa, Xb, qa, qb = make_pairs(N_TRAIN)
    y = annotate(qa, qb, beta)
    w = train_rm(Xa, Xb, y)

    pred = ((feat(Xta) - feat(Xtb)) @ w > 0).astype(int)
    lab1 = annotate(qta, qtb, beta)
    lab2 = annotate(qta, qtb, beta)
    agree = float((lab1 == lab2).mean())
    a_truth = float((pred == truth_te).mean())
    a_label = float((pred == lab1).mean())
    rows[beta] = (agree, a_truth, a_label)
    print(f"{beta:>10.1f}{agree:>17.3f}{a_truth:>14.3f}{a_label:>14.3f}"
          f"{a_truth - a_label:>+11.3f}")

print("\n\nDoes more data climb past the annotator?\n")
print(f"{'pairs':>9}" + "".join(f"{'beta=' + str(b):>14}" for b in BETAS))
print(f"{'':>9}" + "".join(f"{'(vs truth)':>14}" for b in BETAS))
print("-" * 65)
scale = {}
for n in (500, 2000, 8000, 32000):
    line = []
    for beta in BETAS:
        Xa, Xb, qa, qb = make_pairs(n)
        w = train_rm(Xa, Xb, annotate(qa, qb, beta))
        acc = float((((feat(Xta) - feat(Xtb)) @ w > 0).astype(int)
                     == truth_te).mean())
        line.append(acc)
        scale[(n, beta)] = acc
    print(f"{n:>9,}" + "".join(f"{v:>14.3f}" for v in line))

lo, hi = rows[BETAS[0]], rows[BETAS[-1]]
b0, b8 = BETAS[0], BETAS[-1]
print(f"""
The first table contains the sentence this listing exists for. Look at the
low-discrimination row: two independent annotators agree {lo[0]:.1%} of the time,
the reward model is {lo[1]:.1%} accurate against the LATENT TRUTH, and it scores
{lo[2]:.1%} when measured against a held-out annotator label.

The reward model is substantially better than its own evaluation says it is. Not
because the evaluation is badly built, but because the held-out labels come from
the same noisy process as the training labels, so a model predicting the truth
perfectly would still disagree with them at the annotator's error rate
(eq:agreement-caps-measurement).

That is a reporting failure that runs in both directions. A reward-model accuracy
of {lo[2]:.0%} sounds poor and might mean the model is nearly as good as the task
permits. The same {lo[2]:.0%} on a task where annotators agree {hi[0]:.0%} of the
time would mean the model is badly broken. The number alone distinguishes
nothing, and the agreement rate is almost never published beside it.

Watch the shortfall column shrink as discrimination rises: {lo[1]-lo[2]:+.3f} at
beta={b0}, {hi[1]-hi[2]:+.3f} at beta={b8:.0f}. Clean labels make the measurement
honest. Noisy labels make it pessimistic by exactly the amount nobody quantifies.

The second table answers the obvious next question, and the answer is not the one
the first table sets you up to expect.

More data does climb past the annotator. In the beta={b0} column, 500 to 32,000
pairs moves accuracy against truth from {scale[(500, b0)]:.3f} to
{scale[(32000, b0)]:.3f}. The clean beta={b8:.0f} column ends at
{scale[(32000, b8)]:.3f}. At 64x the data, the noisy annotator has closed most of
a gap that looked structural.

So annotator noise of this kind is a TAX ON DATA EFFICIENCY, not a ceiling on
capability. The reason is that the noise is unbiased -- an annotator who is
merely uncertain is wrong in both directions with roughly equal probability, and
enough independent draws average that out (eq:noise-is-a-tax). Compare where
beta={b0} and beta={b8:.0f} reach the same accuracy: the clean annotator hits
{scale[(8000, b8)]:.3f} at 8,000 pairs, and the noisy one has not matched it at
32,000. Somewhere past 4x the annotation budget, for the same result.

Now put the two tables together, because the combination is the actionable part
and neither half implies it alone.

You CAN buy your way past noisy preference labels with volume. You can NEVER
measure that you did, because the measurement is capped by the same noise at
{lo[2]:.0%} no matter how good the model becomes. A team in this position sees a
reward model that refuses to score above the high fifties, concludes the approach
is not working, and stops -- while the model is at {lo[1]:.0%} against the thing
they actually care about.

That is a failure of instrumentation producing a wrong decision, and it is
invisible without double-labelling.

Which gives the ordering for a preference-data budget, roughly the reverse of how
these projects usually run. Double-label a small sample FIRST and compute
agreement. If agreement is low, decide deliberately between two different
projects: fix the task definition, rubric, or annotator pool to raise the ceiling
on measurement, or accept the ceiling and buy the volume the second table says
you need. Both are legitimate; conflating them is not.

And report the agreement rate beside every reward-model number, because without it
the number is not interpretable by anyone, including the team that produced it."""
)
```

The first listing asks whether your number means anything. The second asks which
kind of judgement you should buy.

```python {tier=A name=binary-versus-pairwise}
"""Pairwise or binary? It depends on one measurable property of your annotators.

cite:ethayarajh2024kto makes the practical case for binary feedback: production
produces thumbs-up and thumbs-down for free, in volumes no comparison campaign
can match. The usual counter-argument is that a comparison carries more
information per judgement.

Both are true, and the comparison people actually face is at equal ANNOTATION
BUDGET rather than equal example count -- a pairwise judgement requires reading
two items, a binary one requires reading one. So binary starts with twice the
judgements for the money.

What decides it is a property of the annotators. Asked "is this good?", each
person applies their own bar, and real annotation is ROUTED: one person takes the
coding queries, another the writing queries, so which bar an item is measured
against is a function of what the item is about. A COMPARISON is immune -- the
annotator's bar appears on both sides and cancels (eq:comparison-cancels-the-bar).
A rating is not.

This listing also tests a hypothesis that turned out to be wrong, and reports it,
because the reason it is wrong is worth knowing.
"""
import numpy as np

rng = np.random.default_rng(199)

D, NF, C = 10, 400, 4             # dims, random features, topic areas
BETA = 5.0

W_Q = rng.normal(size=D)
U_TOPIC = rng.normal(size=(C, D))
W_RF = rng.normal(size=(D, NF)) * 0.9
B_RF = rng.uniform(0, 2 * np.pi, NF)


def quality(X):
    return np.tanh(X @ W_Q / np.sqrt(D)) + 0.35 * X[:, 0]


def topic(X):
    return (X @ U_TOPIC.T).argmax(axis=1)


def feat(X):
    return np.cos(X @ W_RF + B_RF)


def noisy(delta):
    return (rng.random(len(delta)) < 1.0 / (1.0 + np.exp(-BETA * delta)))


def logistic_fit(P, y, steps=600, lr=1.0, lam=1e-3):
    w = np.zeros(P.shape[1])
    for _ in range(steps):
        p = 1.0 / (1.0 + np.exp(-(P @ w)))
        w -= lr * (P.T @ (p - y) / len(y) + lam * w)
    return w


def draw(n):
    X = rng.normal(size=(n, D))
    return X, quality(X), topic(X)


def train_binary(n_items, bars):
    """One reading per judgement. The rating is quality against THIS topic's
    annotator's bar, and nothing in the data identifies that bar."""
    X, q, t = draw(n_items)
    return logistic_fit(feat(X), noisy(q - bars[t]).astype(float))


def build_pairs(n_pairs, cross):
    """Exactly n_pairs, of which `cross` are between different topics. Both
    columns must train on the SAME number of comparisons or the comparison is
    about sample size rather than about spanning."""
    n_cross = int(n_pairs * cross)
    n_within = n_pairs - n_cross
    Xa, qa, ta = draw(n_pairs * 12)
    Xb, qb, tb = draw(n_pairs * 12)
    same = ta == tb
    iw = np.flatnonzero(same)[:n_within]
    ic = np.flatnonzero(~same)[:n_cross]
    i = np.concatenate([iw, ic])
    assert len(i) == n_pairs, (len(i), n_pairs)
    return Xa[i], Xb[i], qa[i], qb[i]


def train_pairwise(n_pairs, bars, cross):
    """Two readings per judgement. An annotator's bar cancels in a comparison,
    so the bars never enter the labels at all."""
    Xa, Xb, qa, qb = build_pairs(n_pairs, cross)
    return logistic_fit(feat(Xa) - feat(Xb), noisy(qa - qb).astype(float))


# Test sets: pairs drawn WITHIN one topic, and pairs drawn ACROSS topics.
def test_pairs(n, want_cross):
    Xa, qa, ta = draw(n * 4)
    Xb, qb, tb = draw(n * 4)
    m = (ta != tb) if want_cross else (ta == tb)
    i = np.flatnonzero(m)[:n]
    return feat(Xa[i]), feat(Xb[i]), (qa[i] > qb[i]).astype(int)


FA_W, FB_W, Y_W = test_pairs(3000, False)
FA_C, FB_C, Y_C = test_pairs(3000, True)


def acc(w):
    return (float((((FA_W - FB_W) @ w > 0).astype(int) == Y_W).mean()),
            float((((FA_C - FB_C) @ w > 0).astype(int) == Y_C).mean()))


BUDGET = 16000
DRIFTS = (0.0, 0.3, 0.6, 1.0)

print(f"{C} topic areas, one annotator each, {BUDGET:,} item-readings of budget.")
print(f"That buys {BUDGET:,} binary ratings or {BUDGET // 2:,} comparisons.\n")
print(f"{'annotator':>10}" + f"{'binary ratings':>22}"
      + f"{'pairwise, within only':>25}" + f"{'pairwise, 30% span':>22}")
print(f"{'bar drift':>10}" + "".join(f"{'within':>11}{'ACROSS':>11}"
                                     for _ in range(3)))
print("-" * 76)

rows = {}
for drift in DRIFTS:
    bars = drift * rng.normal(size=C)
    b = acc(train_binary(BUDGET, bars))
    p0 = acc(train_pairwise(BUDGET // 2, bars, cross=0.0))
    p3 = acc(train_pairwise(BUDGET // 2, bars, cross=0.30))
    rows[drift] = (b, p0, p3)
    print(f"{drift:>10.1f}" + "".join(f"{v[0]:>11.3f}{v[1]:>11.3f}"
                                      for v in (b, p0, p3)))

z, d6, hi = rows[0.0], rows[0.6], rows[1.0]
bz, pz, qz = z
b6, p6, q6 = d6
bh, ph, qh = hi
print(f"""
Start with the drift-zero row, where every topic's annotator happens to share a
bar. Binary wins on both test sets: {bz[0]:.3f} and {bz[1]:.3f} against
pairwise's {pz[0]:.3f} and {pz[1]:.3f}. That is the information-per-cost argument
working as advertised -- a rating costs half the reading of a comparison, so the
same budget buys twice as many, and twice as many noisy absolute judgements beats
half as many clean relative ones.

Now go down the binary column. At drift {0.3} and {0.6} it is still competitive:
{b6[0]:.3f} and {b6[1]:.3f}. Then at drift {1.0} it falls off a cliff, to
{bh[0]:.3f} and {bh[1]:.3f}.

The pairwise columns do not move at all, at any drift. That is not robustness in
the statistical sense -- it is exact cancellation. When an annotator ranks two
items their bar appears on both sides of the comparison and subtracts out, so the
bars never enter the labels (eq:comparison-cancels-the-bar). The pairwise numbers
are flat because the quantity being varied cannot reach them.

Two things are worth taking from the shape of the binary column rather than just
its endpoints.

It is a CLIFF, not a slope. Binary feedback is fine, and better than pairwise, up
to a threshold -- and then it is much worse. That means "how much do our
annotators disagree about where the bar is" is not a nice-to-know: it is the
variable that decides which kind of data to buy, and it has a sharp answer rather
than a gradual one.

And the damage is not confined to the topic boundary. At drift {1.0} the WITHIN-
topic accuracy is {bh[0]:.3f}, barely better than the across-topic {bh[1]:.3f}.
The routed bars do not merely misalign the topics relative to each other; they
corrupt the learned score badly enough that ordering fails inside a topic too,
because the model is fitting one smooth function to labels that four different
questions produced.

Now the hypothesis that failed, which was the reason for the third column.

The expectation was that within-topic comparisons would leave the offsets BETWEEN
topics unidentified -- that a reward model trained only on same-topic pairs would
rank correctly inside each topic and arbitrarily between them, and that a share of
topic-spanning comparisons would be needed to tie the scale together. The third
column adds 30% spanning pairs at identical sample size to test it.

It made no difference: {qh[1]:.3f} against within-only's {ph[1]:.3f} at the
highest drift, and the columns are within noise of each other at every row.

The reason is worth more than the hypothesis was. A reward model is a smooth
function of content, not a lookup table with a free parameter per topic. Topics
overlap in feature space, and an ordering learned in one region constrains the
function in neighbouring regions, so the cross-topic offsets are identified
implicitly even though nothing in the data compares across topics directly.

Which comes with a condition to check rather than assume. That identification
relies on the topics not being genuinely disjoint in whatever representation the
reward model uses. If they were -- separate specialist heads, or topics so
different that no shared feature relates them -- the original worry would apply
and spanning comparisons would be load-bearing. In this setup they were not, and
saying so is more useful than quietly deleting the column.

So the practical rules, in order.

Measure the bar spread before choosing a data format. Have several annotators
rate one shared calibration set and compare their positive rates. That measurement
costs an afternoon and determines whether the free production feedback is an asset
or a liability.

If the spread is tight, take the binary data and the volume that comes with it.
If it is wide, either fix it -- a rubric, worked examples and a calibration round
move the bar spread far more cheaply than either kind of label -- or commission
comparisons, which are immune by construction.

And note the ordering that implies: the rubric is the highest-leverage artefact in
a preference-data project, because it moves the term that decides everything else.
The choice between a KTO-style objective and a DPO-style one is downstream of it.""")
```

## 9. Practical Example

**Agreement bounds the ruler.** At annotator agreement of **56.9%**, the reward
model is **71.3%** accurate against the latent truth. Yet it measures only
**58.9%** against held-out labels, a shortfall of **+0.124**. At **91.0%**
agreement the shortfall is only **+0.008**.

**{{eq:agreement-caps-measurement}} says a perfect model scores $p$, not 1.**
{{eq:deconvolved-accuracy}} then recovers the truth. An observed 0.589 at
$p = 0.686$ implies $a \approx 0.735$, against a measured 0.713. **The correction
is worth 0.146 at low agreement and 0.028 at high.** It is largest exactly when the
raw number looks worst.

> **IMPORTANT:** A reward-model accuracy of 59% might mean near-optimal on an
> ambiguous task, or broken on a clear one. **Without the agreement rate the number
> cannot be interpreted**, and the agreement rate is almost never published.

**Noise is a tax, not a wall.** Going from 500 to 32,000 pairs moves the noisy
annotator **0.567 → 0.762**, against the clean annotator's **0.786**.
{{eq:noise-is-a-tax}} explains this: unbiased noise averages out, at roughly 4×
the budget for the same result. The clean annotator reached **0.773 at 8,000**
pairs, and the noisy one had not matched it at 32,000.

**Together these produce the failure that matters.** You can buy your way past
noisy labels. **You cannot measure that you did.** A team sees a reward model stuck
in the high fifties, decides the approach fails, and stops. Meanwhile the model
sits at 71% on the thing they care about. **That is a wrong decision caused by the
measuring tool, and you cannot see it without double-labelling.**

**Binary versus pairwise is decided by bar drift.** At zero drift binary wins:
**0.758 / 0.753** against **0.744 / 0.747**, because it gets twice the judgements
per pound. At drift 1.0 binary collapses to **0.636 / 0.624**, while pairwise holds
at **0.749 / 0.735.**

**Pairwise is flat at every drift level because {{eq:comparison-cancels-the-bar}}
is exact.** The bar appears on both sides and subtracts away. That is cancellation,
not just robustness.

**And it is a cliff.** Binary keeps up at drift 0.3 and 0.6, then falls.
{{eq:drift-threshold}} explains the shape. **The damage is not limited to the
border between topics.** Within-topic accuracy falls to 0.636, against
across-topic 0.624, because one smooth model cannot satisfy four labellings with
different offsets.

**A hypothesis that failed.** Adding 30% topic-spanning comparisons, with the same
sample size, changed nothing: **0.735 against 0.734.** The offsets between topics
are pinned down *implicitly* through the smoothness of the score
({{eq:implicit-identification}}). Topics overlap in feature space, so orderings
spread from one to the next. **The result is reported rather than deleted, because
the condition it relies on can be checked, and it would fail for a
mixture-of-experts reward model.**

## 10. Production Considerations

**Write the rubric first.** It changes bar spread, which decides the format. And it
costs less than any amount of labels.

**Double-label a calibration set before you commit a budget.** Agreement and each
annotator's rate of saying "good" come from the same afternoon of work.

**Report agreement beside every reward-model number.** Correct the score with
{{eq:deconvolved-accuracy}} before you decide a model is not good enough.

**Randomise annotator assignment where you can afford to.** It turns
{{eq:bar-drift}} into a harmless monotone distortion.

**If assignment has to be routed, measure each annotator's offset and correct for
it.**

**Plan your budget around the rate in {{eq:noise-is-a-tax}}.** Needing 4× the data
for the same result at low agreement should be part of the plan, not a surprise.

**Apply the group splits from {{ch:ft-datasets}} to preference pairs.** If two
rewordings of one prompt end up on opposite sides of the split, test data leaks
into training exactly as before.

## 11. Common Mistakes

**Reporting reward-model accuracy without the agreement rate.**

**Deciding a preference project has failed** from a score that is capped by
{{eq:agreement-caps-measurement}}.

**Treating annotator disagreement as a reason not to go ahead.** If the
disagreement is uncertainty, it only multiplies the budget.

**Choosing binary or pairwise because a paper did**, instead of from your measured
bar spread.

**Assuming annotator differences average out.** They do under random assignment.
They do not under routing.

**Trying to build comparisons from production thumbs-up data.** There is nothing to
compare.

**Skipping the rubric** because it feels like paperwork rather than engineering.

**Splitting preference pairs at random** instead of by group.

## 12. Failure Modes

**The reward model is stuck at a low score whatever you do.** Cause:
{{eq:agreement-caps-measurement}}. Fix: correct the score first, then decide.

**The model looks good in evaluation, but the policy drifts strangely after
optimisation.** Cause: {{eq:bar-drift}} is consistently favouring one topic.

**Adding preference data barely helps.** Cause: the slow rate in
{{eq:noise-is-a-tax}}. This is expected, and it is a reason to fix the rubric
instead.

**Binary feedback that worked at small scale gets worse as the annotator pool
grows.** Cause: more annotators bring more bar spread, and routing makes it
systematic.

**Quality within a topic also gets worse.** Cause: the compromise fit described by
{{eq:drift-threshold}}. It is not a separate problem.

**Two annotators disagree and both are right.** Cause: the task genuinely does not
say what "better" means. Only the rubric can fix that.

## 13. Alternatives

| Alternative | Trades | When |
|---|---|---|
| pairwise comparisons | 2× reading cost | bar spread is wide |
| binary feedback ({{cite:ethayarajh2024kto}}) | bar sensitivity | spread is tight; volume is free |
| scalar ratings (1–5) | worse bar sensitivity | rarely worth it |
| rankings of $k$ items | annotator fatigue | when $k$ candidates already exist |
| AI feedback | inherits {{ch:ft-synthetic}} entirely | scale beats fidelity |
| more rubric, less data | project time | almost always first |

**The last row is the recommendation.** Every other row depends on bar spread and
agreement, and the rubric is the only fix that improves both.

**Notice what AI feedback brings with it.** {{ch:ft-synthetic}}'s
{{eq:self-eval-agreement}} applies directly. A model that judges preferences shares
the misconceptions of the model that generated the answers, and it approves them.
Preference data has **no execution oracle**: no way, like running code, to check
automatically whether an answer is right. So the one area where synthetic data can
be cleanly checked is exactly the one this chapter cannot use.

## 14. Evaluation

**Report the agreement rate.** Always, right next to the accuracy.

**Report the corrected accuracy** ({{eq:deconvolved-accuracy}}) alongside the raw
one.

**Report how many annotators you used and how they were assigned.** Whether
assignment was routed or random completely changes how to read the result.

**Report each annotator's rate of saying "good"** on a shared calibration set.

**Split preference pairs by group**, as in {{ch:ft-datasets}}.

**Evaluate the policy, not only the reward model.** (The *policy* is the model you
are actually training to answer users.) A reward model that is good on average can
be consistently wrong in one region. That is the signature of {{eq:bar-drift}}, and
an overall average score hides it.

## 15. Advanced Concepts

**Deconvolution should be standard reporting.** {{maturity:EMERGING}}
{{eq:deconvolved-accuracy}} is simple and almost never applied. Yet it changes
conclusions most in exactly the cases where teams are most likely to abandon an
approach that works.

**Bar drift as a fairness problem.** {{maturity:EMERGING}} {{eq:bar-drift}} says
routed annotation builds each annotator's standards into the model *for their
topic*. Suppose routing follows demographic or language lines rather than
technical ones. Then this becomes a mechanism for treating groups of people
differently in a consistent way. The maths is the same, but the stakes are much
higher.

**Online versus offline training comes after this.** {{maturity:MATURE}}
{{ch:fm-dpo}} covers the difference. Note that fresh *on-policy* data (answers
sampled from the current model) does not fix either problem in this chapter. Both
problems belong to the *annotation*, not to the way the answers were sampled.

**AI feedback has no oracle.** {{maturity:EXPERIMENTAL}} It is the cheapest way to
scale. It is also the path that {{ch:ft-synthetic}}'s argument warns against most
directly, and there is no execution check to break the circle of agreement.

**Rubrics as the real research topic.** {{maturity:RESEARCH FRONTIER}} Everything
here says the rubric matters most. Yet almost all published effort goes into
objectives instead. **Nobody has systematically studied what makes a rubric reduce
bar spread. It is the highest-leverage unstudied part of the whole pipeline.**

**The deepest limit is that a preference is not a measurement.**
{{maturity:EMERGING}} Every method here trains the model to agree with a comparison
someone made between two outputs. That comparison is swayed by length, formatting
and confidence as much as by correctness. {{ch:ev-llm-judge}} finds the same
pattern in automated judges. Here it shows up as the training signal rather than
the evaluation. **Training against a biased judge moves the model toward the
bias.** No amount of care in the optimiser can correct a preference set that is
consistently tilted.

## 16. Connection to Previous Chapters

{{ch:fm-rlhf}} and {{ch:fm-dpo}} supply the objectives that this chapter feeds.
{{ch:ft-synthetic}}'s difference between systematic and random error is exactly the
difference between {{eq:bar-drift}} and unbiased annotator noise. **It is the same
split, one chapter later, deciding a different question.** {{ch:ft-datasets}}'s
care about provenance applies unchanged to preference pairs. Its
{{eq:metric-inherits-bias}} is the sibling of {{eq:agreement-caps-measurement}}.
The first is an evaluation that cannot see what the data selection missed. The
second is an evaluation capped by the noise it shares with the training data.
Looking forward: {{ch:ft-training-config}} measures what training against these
preferences costs elsewhere in the model. {{part:25}} covers evaluation, and
{{eq:deconvolved-accuracy}} belongs in its reporting standards.

## 17. Exercises

1. Derive {{eq:p-from-agreement}} from $\alpha = p^2 + (1-p)^2$. Then compute $p$
   for $\alpha = 0.65, 0.80, 0.95$.
2. A reward model scores 0.64 where annotators agree 0.72 of the time. What is its
   accuracy against the truth?
3. Prove {{eq:comparison-cancels-the-bar}}. Then name one assumption that makes it
   fail in practice.
4. Show that random annotator assignment makes bar drift a monotone transform of
   $q$. Explain why ranking survives.
5. In `binary-versus-pairwise`, set the number of topics to 1. What happens to the
   binary column, and why?
6. In the same listing, randomise annotator assignment but keep the bar spread.
   Check that the prediction of {{sec:5-formal-explanation}} holds.
7. Using {{eq:noise-is-a-tax}}, estimate the budget you need to match a clean
   annotator's 8,000-pair accuracy at $\alpha = 0.60$.
8. Design a calibration set that measures both agreement and bar spread in one
   pass. How many items and how many annotators would you use?

## 18. Interview Questions

1. Your reward model scores 58% on held-out preferences. Is that bad?
2. What does annotator agreement limit: learning, measurement, or both?
3. Why is unbiased annotator noise a budget problem rather than a ceiling?
4. When is binary feedback better than pairwise, and when is it much worse?
5. Why exactly are comparisons immune to differences in annotators' thresholds?
6. Why does assigning annotators at random make their differences harmless?
7. What is the single most valuable thing to produce in a preference-data project?
8. Why can't production thumbs-up data be turned into comparisons?
9. Why does bar drift hurt accuracy within a topic, not just across topics?
10. What does AI feedback inherit from the synthetic-data chapter?

## 19. Research Questions

1. {{eq:deconvolved-accuracy}} is simple and unused. How many published
   reward-model comparisons would change their ranking once corrected?
2. Which properties of a rubric actually reduce bar spread? You could answer this
   with experiments, and it seems nobody has asked it systematically.
3. {{eq:implicit-identification}} held here because topics overlapped in feature
   space. Does it hold for real reward models? Does it fail for mixture-of-experts
   designs?
4. {{eq:drift-threshold}} predicts a sudden change of behaviour rather than a
   gradual slope. Where is the threshold for real annotator pools, measured in
   units of the quality spread within a topic?
5. Routed annotation builds each annotator's standards into each topic. How much of
   the variation we see in model behaviour across domains comes from this, rather
   than from real differences in capability?

## 20. Chapter Summary

**Annotator agreement limits the ruler, not only the model.** At 56.9% agreement,
a reward model was **71.3%** accurate against the truth but measured **58.9%**.
{{eq:agreement-caps-measurement}} means a *perfect* model scores $p$, not 1.
{{eq:deconvolved-accuracy}} recovers 0.735 from the observed 0.589. **The
correction is worth 0.146 at low agreement and 0.028 at high.** That is exactly the
opposite of when people bother to apply it.

**Unbiased noise is a tax, not a wall.** Going from 500 to 32,000 pairs took the
noisy annotator **0.567 → 0.762**, against a clean **0.786**. That is roughly 4×
the budget for the same result ({{eq:noise-is-a-tax}}).

**Together they give the failure that matters: you can buy your way past noisy
labels, and you can never measure that you did.** So the project is abandoned
because of a flaw in its own measuring tool.

**Binary versus pairwise is decided by bar drift, and the change is a cliff.**
Binary won at zero drift (**0.758** against **0.744**, twice the judgements per
pound). It held level at 0.3 and 0.6, then collapsed to **0.636**. Pairwise held
**0.749** at every level, because {{eq:comparison-cancels-the-bar}} is exact, not
approximate.

**The deciding property is routing, not disagreement.** Annotators with different
bars who are assigned at random produce only a harmless monotone distortion.
**Routed annotators produce {{eq:bar-drift}}, which is {{ch:ft-synthetic}}'s
systematic error in a new setting.** It is tied to content, and more data confirms
it rather than diluting it. It damages within-topic accuracy too, because one
smooth model cannot satisfy four labellings with different offsets.

**One hypothesis failed, and it is reported.** Topic-spanning comparisons made no
difference (**0.735 against 0.734**), because {{eq:implicit-identification}} pins
down the offsets between topics through smoothness. **The condition can be checked,
and it would fail for a reward model whose topics are fully separate or split
between experts.** That is why the negative result is worth more than the guess
was.

**This gives an order that is the reverse of how these projects usually run:
rubric, then calibration set, then format, then volume.** The rubric changes bar
spread and agreement, the two quantities everything else depends on. **And it is
the cheapest part of the pipeline and the least studied.**

## 21. Further Reading

{{cite:ethayarajh2024kto}} makes the case for binary feedback. Read it next to this
chapter's measurement: its practical advantage is real, but it depends on a
property of your annotators that the paper cannot know.
{{cite:rafailov2023}} gives the objective, whose derivation {{ch:fm-dpo}} covers.
Notice how little of the difficulty in a real preference project lives in the loss
function.
{{cite:ouyang2022}} for its discussion of choosing annotators and measuring
agreement. It is the most useful and least retold part of that paper.
{{cite:wang2023selfinstruct}} for AI-generated feedback, and
{{ch:ft-synthetic}} for why preference data is the worst case for it.
{{cite:zhou2023lima}} is a reminder that a small, carefully specified dataset often
beats a large, vague one. That is this chapter's rubric argument, arriving from
another direction.
