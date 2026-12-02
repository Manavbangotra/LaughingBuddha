---
id: llm-next-token
number: 89
part: X
tier: full
status: draft
requires: [llm-anatomy, fm-pretraining, dl-losses, ml-metrics, math-probability,
           math-random-vars]
provides: [logit-semantics, calibration, reliability-diagram, expected-calibration-error,
           confidence-versus-accuracy, entropy-as-uncertainty, perplexity-revisited,
           token-probability, sequence-probability]
citations: [radford2019, brown2020, hoffmann2022chinchilla, ji2023survey,
            ouyang2022, holtzman2020, guo2017calibration, kadavath2022]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Say what a logit is (a raw score the model gives each token) and what its
   softmax means. Be precise enough to also say what it does *not* mean.
2. Define *calibration* — whether a model's stated confidence matches how often
   it is right — and compute expected calibration error from scratch.
3. Build a reliability diagram and read off it whether a model is over-confident
   or under-confident.
4. Explain why cross-entropy training pushes a model towards calibration, and
   why alignment makes calibration worse.
5. Compute the probability of a whole sequence, and explain why it favours
   short sequences.
6. Tell *aleatoric* uncertainty (randomness built into the task) apart from
   *epistemic* uncertainty (the model's own lack of knowledge) in a language
   model's output. Say which of the two the softmax can express.
7. Use entropy as a live signal of uncertainty while the model runs, and state
   where it stops working.

## 2. Why This Matters

**Every number this part works with comes from here.** Temperature rescales the
logits. Top-p cuts off the tail of the distribution. Hallucination detection
sets a threshold on confidence. Routing decides how hard a question is. All four
assume that the probabilities mean something. This chapter asks whether they
really do.

**The answer is: partly, and less after alignment.** A pretrained model's
next-token probabilities are fairly well calibrated. A token predicted at 0.7
shows up about 70% of the time. That is exactly what minimising cross-entropy
(the training loss) aims for. **RLHF steadily makes this worse.** RLHF
(reinforcement learning from human feedback) is the alignment step that tunes a
model towards answers people prefer. {{eq:rlhf-objective}} rewards preferred
outputs, not accurate probabilities. So the most useful model is the least
calibrated one. That is an uncomfortable fact, and a lot rests on it.

**Confidence is the only uncertainty signal you have at inference.** The model
has no separate "am I sure?" output. Maybe you want to know whether to trust an
answer, whether to pass the question to a bigger model, or whether to refuse to
answer. In every case, the probabilities are all you have. How much they are
worth decides how much machinery you should build on top of them.

**It also sets up hallucination properly.** {{ch:llm-hallucination}} is much
easier to think about once you can tell two cases apart. In one, the model is
confidently wrong. In the other, it is unsure and just unlucky. Those have
different causes and different fixes, and you can measure the difference here.

## 3. Prerequisites

You need {{ch:llm-anatomy}} for the logit vector and
{{eq:next-token-distribution}}. You need {{ch:fm-pretraining}} for
cross-entropy training and perplexity. {{ch:dl-losses}} covers cross-entropy as
a *proper scoring rule* (defined below). {{ch:ml-metrics}} covers the general
skill of interpreting what a model outputs. {{ch:math-probability}} and
{{ch:math-random-vars}} cover expectation (the average value) and entropy.

## 4. Intuitive Explanation

The model hands you 128,000 numbers. Put them through a softmax and they add up
to one. It is tempting to read the result as what the model believes. Doing
that without care is mostly wrong.

**What the number actually is.** During training, the model was penalised by
$-\log P(\text{actual next token})$ ({{ch:fm-pretraining}}). In plain words: the
lower the probability it gave the real next token, the bigger the penalty. To
make that penalty as small as possible over a whole corpus (body of training
text), the best strategy is to output how often each token really follows a
given context. So when a well-trained model says 0.7, it means: *in contexts
like this one, this token came next about 70% of the time in the training data.*

That is a claim about the training text, not about the world. A great deal of
trouble lives in the gap between the two. If the internet often repeats a myth,
the model will rate the myth as likely.

**Calibration is the version you can test.** Collect every token the model
predicted with about 0.7 confidence. Check how often it was right. If the answer
is 70%, the model is calibrated in that *bin* (that confidence range). Do this
for every bin and you get a *reliability diagram*. It is the single most
informative plot about a model's probabilities.

> NOTE: Calibration is not accuracy. A model that outputs 0.5 for everything and
> is right half the time is perfectly calibrated — and useless. A model that is
> right 95% of the time but always says 0.99 is very accurate and badly
> calibrated. **These are two separate measures, and both matter**, for
> different decisions. Think of a weather forecaster: "always 50% rain" can be
> honest but unhelpful, while a forecaster who is usually right but always
> claims total certainty misleads you on the days they are wrong.

**There are two kinds of uncertainty, and the softmax shows only one.** Sometimes
the next token is truly unpredictable — for example, the word after "My
favourite colour is". That uncertainty is *aleatoric*: it is built into the task.
A spread-out, high-entropy distribution is the correct answer there. Other times
the model simply does not know something — say, the birth year of an obscure
person. That uncertainty is *epistemic*. The right answer is "I don't know", and
that is not a token. **The softmax cannot tell these two apart.** Whenever the
training text contained confident guesses, the model will show its ignorance as
a confident guess.

**Alignment makes it worse, in a predictable way.** RLHF tunes the model towards
what humans prefer, and humans prefer confident answers. Nothing in
{{eq:rlhf-objective}} rewards saying 0.6 when you mean 0.6. The result is a
model that is more useful, and less honest about its uncertainty, than the base
model it came from.

**The mental model:** the probability is a well-calibrated estimate of how often
something appeared in the training text. Alignment then degrades it, and it
mixes up two kinds of uncertainty. Where this picture breaks down: for anything
you would call a *fact*, the training-text frequency and the truth can differ by
any amount. And the model has no way to tell you which of the two it is
reporting.

## 5. Formal Explanation

### 5.1 What the softmax optimises toward

Training minimises {{eq:clm-loss}}. Fix one context $c$. Let the true
distribution of next tokens be $p^*(\cdot\given c)$. Then the expected loss over
that true distribution is

$$
\E_{x\sim p^*}\big[-\log q(x)\big]
 = H\big(p^*\big) + \KL\big(p^*\,\|\,q\big)
$$ (eq:cross-entropy-decomposition)

and this is smallest at exactly one point, $q = p^*$.

$\square$

The first term is the entropy of the truth: randomness no model can remove. The
second term, the *KL divergence*, measures how far the model's guess is from the
truth. It is zero only when the two match.

**Cross-entropy is a strictly proper scoring rule.** That means the prediction
with the lowest loss is the true probability — not a sharper, more confident
version, and not a more cautious one either. This is the formal reason to expect
calibration. It is why a *pretrained* model is roughly calibrated without anyone
asking it to be.

### 5.2 Calibration

A model is **perfectly calibrated** if, for every confidence level $p$,

$$
\Prob\big[\hat{y}\ \text{correct} \,\big|\, \hat{p} = p\big] = p
$$ (eq:perfect-calibration)

In plain words: among all the times the model says "I am p sure", it is right a
fraction p of the time.

To measure this, split the predictions into $M$ bins by confidence. Let $B_m$ be
the set of predictions that land in bin $m$:

$$
\text{acc}(B_m) = \frac{1}{|B_m|}\sum_{i\in B_m}\Ind[\hat{y}_i = y_i],
\qquad
\text{conf}(B_m) = \frac{1}{|B_m|}\sum_{i\in B_m}\hat{p}_i
$$ (eq:bin-accuracy)

The first quantity is the bin's accuracy (the share it got right). The second is
its average confidence.

**Expected calibration error** (ECE) is the weighted average gap between the
two:

$$
\text{ECE} = \sum_{m=1}^{M}\frac{|B_m|}{n}
 \Big|\text{acc}(B_m) - \text{conf}(B_m)\Big|
$$ (eq:ece)

Each bin's gap is weighted by how many predictions it holds, out of n in total.

> WARNING: ECE depends on how you choose the bins. Too few bins hide
> miscalibration. Too many leave bins with too little data to estimate accuracy.
> Always report the bin count with the number. And prefer the reliability
> diagram, which shows the *shape* of the miscalibration. A single ECE number
> cannot tell steady overconfidence apart from random noise.

### 5.3 Sequence probability

The probability of a generated sequence breaks into a product, one factor per
token ({{eq:autoregressive-factorisation}}):

$$
P(\vec{y}\given x) = \prod_{t=1}^{n} P(y_t\given x, y_{<t})
$$ (eq:sequence-probability)

Taking logs turns the product into a sum:

$$
\log P(\vec{y}\given x) = \sum_{t=1}^{n}\log P(y_t\given x, y_{<t})
$$ (eq:log-sequence-probability)

**Every term is negative, so longer sequences are always less probable.** Each
log-probability is below zero, so each extra token pulls the total down. A
20-token answer cannot be more probable than a good 5-token one, however much
better it is. This is the *length bias*. It makes beam search prefer short
outputs ({{ch:llm-decoding}}), and it makes raw sequence probability a poor
measure of quality.

The usual correction is *length normalisation*:

$$
s(\vec{y}) = \frac{1}{n^{\alpha}}\log P(\vec{y}\given x)
$$ (eq:length-normalised-score)

Setting $\alpha \approx 1$ gives the average log-probability per token. This is
a rule of thumb with no solid theory behind it, and $\alpha$ is tuned by hand.

### 5.4 Entropy as an uncertainty signal

$$
H\big(P(\cdot\given x)\big) = -\sum_{v\in V} P(v\given x)\log P(v\given x)
$$ (eq:token-entropy)

Entropy measures how spread out the distribution is. It is at most $\log|V|$
(every token equally likely) and at least 0 (one token certain). Entropy is a
property of the *whole distribution*. Confidence is a property of the *top
token* only. The two can differ. Take a distribution with 0.5 on one token and
0.5 on another. It has the same top confidence as one with 0.5 on one token and
0.001 on each of five hundred others. But their entropies are very different.

**Entropy is the better live signal**, because it takes the whole distribution
into account. It is what {{ch:llm-routing}} sets its thresholds on.

### 5.5 Why alignment degrades calibration

Pretraining optimises {{eq:cross-entropy-decomposition}}, and its best possible
result is the true distribution. Alignment optimises {{eq:rlhf-objective}}, and
its best result is {{eq:rlhf-optimal-policy}}. That is the reference model's
distribution, reweighted by the exponential of the reward:

$$
\pi^*(y\given x) \propto \pi_{\text{ref}}(y\given x)\,e^{r(x,y)/\beta}
$$

**Nothing in this formula keeps calibration intact.** The reweighting sharpens
the distribution towards high-reward outputs. Human raters prefer confident,
decisive answers. So the reward model rewards exactly the outputs whose
probabilities overstate how reliable they are. Aligned models are measurably more
overconfident than their base models. This follows from the training goal itself,
not from any bug in how it was built.

## 6. Mathematical Foundation

### 6.1 Why cross-entropy is a proper scoring rule

Suppose the model reports $q$ while the truth is $p^*$. The expected loss is:

$$
L(q) = -\sum_v p^*(v)\log q(v)
$$

Minimise this, subject to $\sum_v q(v) = 1$ (the probabilities must add to
one), using a Lagrange multiplier $\lambda$ — an extra variable that enforces
the constraint:

$$
\frac{\partial}{\partial q(v)}\Big[L(q) + \lambda\big(\textstyle\sum_v q(v)-1\big)\Big]
 = -\frac{p^*(v)}{q(v)} + \lambda = 0
\implies q(v) = \frac{p^*(v)}{\lambda}
$$

Normalisation forces $\lambda = 1$, so $q = p^*$.

$\square$

**Reporting anything other than your true belief costs you.** A model that made
its outputs sharper to look confident would get a *higher* loss. That is why
calibration appears from pretraining without being a goal anyone set.

### 6.2 Why the softmax cannot express epistemic uncertainty

The distribution lives on the *simplex* over $V$ — the set of all ways to share
out probability 1 across the vocabulary. Every point on it makes a claim about
*tokens*. No point on it means "I have no information". The closest candidate is
the uniform distribution, but that claims every token is equally likely. That is
a strong claim, and usually a false one.

Formally, the model has one output channel and two things to say:

$$
\text{aleatoric: } H\big(p^*(\cdot\given c)\big),
\qquad
\text{epistemic: } \KL\big(p^*(\cdot\given c)\,\|\,q(\cdot\given c)\big)
$$ (eq:two-uncertainties)

The first is the randomness in the task. The second is how far the model is
from the truth. From {{eq:cross-entropy-decomposition}}, the loss is their sum,
and **the model sees only the sum.** It cannot report the second term because it
has no access to it. Knowing $\KL(p^*\|q)$ would require knowing $p^*$, and that
is exactly what the model lacks. It is like a student who can see their total
exam score but not which marks were lost to hard questions and which to their
own mistakes.

$\square$

This is not a weakness of the softmax in particular. It is a weakness of having
only one distribution and nothing held back to compare it with. Every method
that estimates epistemic uncertainty for these models works by creating a second
opinion to compare against. Examples are ensembling (several models),
sampling variance (several answers), and asking the model directly
({{cite:kadavath2022}}).

### 6.3 A worked calibration calculation

Here are ten predictions, with their confidences and whether each was right:

| conf | 0.95 | 0.92 | 0.88 | 0.71 | 0.68 | 0.65 | 0.42 | 0.38 | 0.35 | 0.31 |
|---|---|---|---|---|---|---|---|---|---|---|
| correct | ✓ | ✓ | ✗ | ✓ | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ |

Use three bins.

**Bin [0.8, 1.0]:** confidences 0.95, 0.92, 0.88; two correct.
$\text{conf} = 0.917$, $\text{acc} = 0.667$, gap $0.250$, weight $3/10$.

**Bin [0.6, 0.8):** 0.71, 0.68, 0.65; two correct.
$\text{conf} = 0.680$, $\text{acc} = 0.667$, gap $0.013$, weight $3/10$.

**Bin [0.0, 0.6):** 0.42, 0.38, 0.35, 0.31; one correct.
$\text{conf} = 0.365$, $\text{acc} = 0.250$, gap $0.115$, weight $4/10$.

$$
\text{ECE} = 0.3(0.250) + 0.3(0.013) + 0.4(0.115) = 0.125
$$

So on average the stated confidence is off by 0.125, about twelve and a half
percentage points.

**Every gap points the same way: confidence is higher than accuracy in all three
bins.** That steady direction is overconfidence. And it is exactly what the
single ECE number hides. Another model could reach the same ECE with gaps that
switch between too high and too low. That model would be noisy, not biased. The
two need different fixes.

## 7. Internal Mechanics

```mermaid {#fig:calibration-pipeline caption="Where calibration is created and destroyed. Pretraining's objective has calibration as its optimum; every stage after it optimises something else, and each degrades the probabilities in a predictable direction."}
graph LR
  A["pretraining<br/>cross-entropy"] -->|"optimum IS<br/>the true distribution"| B["base model<br/>roughly calibrated"]
  B --> C["instruction tuning<br/>ch:fm-instruction-tuning"]
  C -->|"narrows the<br/>output distribution"| D["sharper"]
  D --> E["RLHF / DPO<br/>eq:rlhf-optimal-policy"]
  E -->|"rewards confident<br/>answers"| F["overconfident"]
  F --> G["temperature at serving<br/>ch:llm-decoding"]
  G -->|"rescales again"| H["what the user sees"]
  style B fill:#dfe,stroke:#5a5
  style F fill:#fde,stroke:#c69
```

**Temperature scaling as an after-the-fact fix.** This is the method of
{{cite:guo2017calibration}}. You fit one number, $T$, on a held-out set (data
kept aside from training), choosing the value that minimises negative log
likelihood. Then at inference you divide the logits by it. It is one parameter
and needs no retraining, and it greatly reduces ECE for classifiers. But it
cannot fix miscalibration that changes with the input. One number applies the
same correction everywhere.

**Where confidence is read from.** For a single token, you use the top softmax
probability. For a *sequence*, nobody agrees on one definition. People use the
mean token probability, the minimum token probability, and the length-normalised
sequence probability, and these disagree. The minimum is most useful for
spotting one specific shaky step. The mean is the most stable.

**Why entropy and top-token confidence disagree, and when it matters.** Take two
distributions over a 50,000-token vocabulary. One puts 0.4 on a single token and
spreads 0.6 over three others. The other puts 0.4 on a single token and spreads
0.6 over five thousand. Top-token confidence is 0.4 for both. Their entropies
differ by more than a factor of three, and so does what you should do about
them. The first is a real choice between a handful of continuations. The second
is a model with no idea. **Any system that sets a threshold on top-token
confidence treats these two cases the same.** That is the practical argument for
using {{eq:token-entropy}} rather than the top probability as a live signal.

**Verbalised confidence.** You can ask the model to state its confidence in
words. The number you get is a *generation* — more output text — not a reading
of {{eq:next-token-distribution}}. It is subject to all the same pressures as
any other output, including alignment's preference for sounding confident. It
does correlate with being correct: {{cite:kadavath2022}} shows large models have
some access to how reliable they are. But it is not the same measurement as the
softmax probability, and you should not mix the two up.

**Why the base model is the better-calibrated artefact.** This has a practical
consequence that surprises people. If you need calibrated probabilities — for
routing, for abstention (choosing not to answer), or for active learning
(choosing which examples to label next) — the aligned chat model is the wrong
tool. The base model's logits are better. So access to base-model logits is a
real requirement, not just a nice-to-have for researchers.

**What a hosted API actually gives you.** Most hosted endpoints return either no
probabilities at all, or the top-$k$ log-probabilities for some small $k$. That
is enough for top-token confidence. It is *not* enough for {{eq:token-entropy}},
which sums over the whole vocabulary. The usual workaround is to compute entropy
over the returned top-$k$ and rescale those to sum to one. That always
**underestimates** entropy, because the dropped tail is exactly the probability
that would have raised it. The error is largest in the very high-uncertainty
cases the signal exists to catch. So the shortcut fails where it matters most.
The only way around it is to host the model yourself, or to use an endpoint that
returns the full distribution.

**The sampling temperature at serving time changes the numbers you read back.**
Some endpoints apply temperature before returning log-probabilities. Then the
values are $\log\softmax(\vec{z}/T)$ rather than $\log\softmax(\vec{z})$, and
by {{eq:scale-is-temperature}} that is a different distribution altogether. Any
calibration you fit on those numbers is fitted to the serving settings as well
as the model. It will quietly become wrong when someone changes a default. Read
the API documentation on this exact point. Providers behave differently, and the
detail is rarely easy to find.

## 8. Implementation

Here is calibration measured from scratch. The reliability diagram is computed as
numbers rather than drawn.

```python {tier=A name=calibration-measurement}
"""Expected calibration error and a reliability diagram, from scratch."""
import numpy as np

rng = np.random.default_rng(0)
N, N_CLASSES = 6000, 20


# Draw the ground truth ONCE. Every row below is the same data and the same
# outcomes, differing only in how sharply the model reports its beliefs — which
# is what makes the accuracy column a controlled comparison rather than four
# independent experiments.
TRUE_LOGITS = rng.normal(size=(N, N_CLASSES))
_p = np.exp(TRUE_LOGITS - TRUE_LOGITS.max(1, keepdims=True))
P_TRUE = _p / _p.sum(1, keepdims=True)
Y = np.array([rng.choice(N_CLASSES, p=row) for row in P_TRUE])


def make_predictions(sharpening):
    """The same model, reporting its beliefs at a given sharpness.

    sharpening = 1.0 -> calibrated; > 1 -> overconfident; < 1 -> underconfident.
    """
    z = TRUE_LOGITS * sharpening
    rep = np.exp(z - z.max(1, keepdims=True))
    rep /= rep.sum(1, keepdims=True)
    return rep, Y


def ece_and_bins(probs, y, n_bins=10):
    """Equations (eq:bin-accuracy) and (eq:ece)."""
    conf = probs.max(1)
    pred = probs.argmax(1)
    correct = (pred == y).astype(float)
    edges = np.linspace(0, 1, n_bins + 1)
    rows, ece = [], 0.0
    for i in range(n_bins):
        lo, hi = edges[i], edges[i + 1]
        m = (conf > lo) & (conf <= hi) if i > 0 else (conf >= lo) & (conf <= hi)
        if m.sum() == 0:
            continue
        acc, cf, w = correct[m].mean(), conf[m].mean(), m.sum() / len(conf)
        ece += w * abs(acc - cf)
        rows.append((lo, hi, int(m.sum()), cf, acc, acc - cf))
    return ece, rows


print("Reliability diagram for a CALIBRATED model\n")
probs, y = make_predictions(1.0)
ece, rows = ece_and_bins(probs, y)
print(f"{'bin':>12} {'n':>6} {'confidence':>12} {'accuracy':>10} {'gap':>8}")
for lo, hi, n, cf, acc, gap in rows:
    bar = "#" * int(abs(gap) * 100)
    print(f"[{lo:.1f},{hi:.1f}] {n:>6} {cf:>12.3f} {acc:>10.3f} {gap:>+8.3f} {bar}")
print(f"\nECE = {ece:.4f}  (overall accuracy {(probs.argmax(1) == y).mean():.3f})")

# Calibration and accuracy are independent axes.
print(f"\n{'model':<26} {'accuracy':>10} {'mean conf':>11} {'ECE':>8} "
      f"{'verdict':<18}")
for label, sharp in [("underconfident", 0.6), ("calibrated", 1.0),
                     ("overconfident", 1.6), ("very overconfident", 2.5)]:
    p, yy = make_predictions(sharp)
    e, _ = ece_and_bins(p, yy)
    acc = float((p.argmax(1) == yy).mean())
    mc = float(p.max(1).mean())
    verdict = ("well calibrated" if e < 0.03
               else ("overconfident" if mc > acc else "underconfident"))
    print(f"{label:<26} {acc:>10.3f} {mc:>11.3f} {e:>8.4f} {verdict:<18}")

print("""
ACCURACY IS IDENTICAL IN ALL FOUR ROWS, to the last digit. Sharpening a
distribution is a monotone transformation of the logits, so it cannot change
which token is the argmax — only how confident the model claims to be about it.

That is equation (eq:perfect-calibration)'s point made concretely: calibration
and accuracy are independent axes. A model can be made to look confident
without being made to be right, and the four rows here are literally the same
model on the same data.""")

# The binning sensitivity of the warning in section 5.2, at two sample sizes.
p_full, y_full = make_predictions(1.6)
print(f"\n{'bins':>6} {'ECE (n=' + str(N) + ')':>18} {'ECE (n=200)':>14} "
      f"{'empty bins at n=200':>21}")
for nb in (5, 10, 20, 50, 100):
    e_full, _ = ece_and_bins(p_full, y_full, n_bins=nb)
    e_small, rows_small = ece_and_bins(p_full[:200], y_full[:200], n_bins=nb)
    print(f"{nb:>6} {e_full:>18.4f} {e_small:>14.4f} "
          f"{nb - len(rows_small):>21}")

print("""
With 6,000 samples the estimate is stable across bin counts — which is worth
knowing, because it means the usual warning is conditional rather than general.
With 200 samples it is not: bins empty out, the surviving ones are estimated
from a handful of points, and the number wanders.

So report the bin count AND the sample size, and prefer the reliability diagram,
which shows whether the gaps share a sign — systematic overconfidence — or
alternate, which is noise. The scalar cannot distinguish those and the shape
can.""")
```

Next, the after-the-fact fix, and where it stops working:

```python {tier=A name=temperature-scaling}
"""Temperature scaling: one parameter, fitted on held-out data."""
import numpy as np

rng = np.random.default_rng(1)
N, K = 8000, 20

# A model that is systematically overconfident by a constant factor — the
# situation temperature scaling is designed for.
true_logits = rng.normal(size=(N, K))
p_true = np.exp(true_logits - true_logits.max(1, keepdims=True))
p_true /= p_true.sum(1, keepdims=True)
y = np.array([rng.choice(K, p=row) for row in p_true])
model_logits = true_logits * 1.8            # the miscalibration


def softmax_T(z, T):
    s = z / T
    s = s - s.max(1, keepdims=True)
    e = np.exp(s)
    return e / e.sum(1, keepdims=True)


def nll(z, y, T):
    p = softmax_T(z, T)
    return float(-np.log(p[np.arange(len(y)), y] + 1e-12).mean())


def ece(z, y, T, n_bins=15):
    p = softmax_T(z, T)
    conf, pred = p.max(1), p.argmax(1)
    correct = (pred == y).astype(float)
    edges = np.linspace(0, 1, n_bins + 1)
    tot = 0.0
    for i in range(n_bins):
        m = (conf > edges[i]) & (conf <= edges[i + 1])
        if m.sum():
            tot += m.mean() * abs(correct[m].mean() - conf[m].mean())
    return tot


split = N // 2
val_z, val_y = model_logits[:split], y[:split]
test_z, test_y = model_logits[split:], y[split:]

# Fit T on the validation half by minimising NLL — one scalar parameter.
grid = np.linspace(0.5, 4.0, 200)
losses = [nll(val_z, val_y, T) for T in grid]
T_hat = float(grid[int(np.argmin(losses))])

print(f"fitted temperature: {T_hat:.3f}  (the miscalibration was a 1.8x "
      f"logit scale, so the correct T is 1.8)")
print(f"\n{'':<22} {'NLL':>9} {'ECE':>9} {'accuracy':>10}")
for label, T in [("uncorrected (T=1)", 1.0), (f"scaled (T={T_hat:.2f})", T_hat)]:
    print(f"{label:<22} {nll(test_z, test_y, T):>9.4f} "
          f"{ece(test_z, test_y, T):>9.4f} "
          f"{(softmax_T(test_z, T).argmax(1) == test_y).mean():>10.4f}")

print("\nAccuracy is unchanged — dividing every logit by a constant cannot "
      "reorder them. Only the probabilities moved.")

# Where a single scalar cannot help: input-dependent miscalibration.
easy = rng.normal(size=(N // 2, K))
hard = rng.normal(size=(N // 2, K)) * 0.4          # genuinely more uncertain
mixed_true = np.vstack([easy, hard])
p_m = np.exp(mixed_true - mixed_true.max(1, keepdims=True))
p_m /= p_m.sum(1, keepdims=True)
y_m = np.array([rng.choice(K, p=row) for row in p_m])
# Overconfident on the hard half only.
mixed_logits = np.vstack([easy, hard * 3.0])

grid_losses = [nll(mixed_logits, y_m, T) for T in grid]
T_mixed = float(grid[int(np.argmin(grid_losses))])
print(f"\ninput-dependent miscalibration: best single T = {T_mixed:.3f}")
print(f"{'subset':<14} {'ECE at T=1':>12} {'ECE at fitted T':>17}")
for name, sl in [("easy half", slice(0, N // 2)), ("hard half", slice(N // 2, N))]:
    print(f"{name:<14} {ece(mixed_logits[sl], y_m[sl], 1.0):>12.4f} "
          f"{ece(mixed_logits[sl], y_m[sl], T_mixed):>17.4f}")

print("""
One scalar applies the same correction everywhere. When the miscalibration
differs across inputs, fitting T trades one subset's calibration against the
other's — the fitted value is a compromise that is wrong for both. That is the
limit of the method, and it is why calibration should be reported per slice
rather than in aggregate.""")
```

And the length effect that makes raw sequence probability a poor score:

```python {tier=A name=sequence-probability-length-bias}
"""Why longer sequences are always less probable, and what to do about it."""
import numpy as np

rng = np.random.default_rng(2)

# Per-token probabilities for two candidate answers: a short mediocre one and
# a long good one.
short = np.array([0.55, 0.48, 0.60, 0.51])                       # 4 tokens
long_good = np.array([0.82, 0.79, 0.85, 0.88, 0.81, 0.86,
                      0.83, 0.90, 0.84, 0.87, 0.85, 0.88])       # 12 tokens

print(f"{'candidate':<16} {'tokens':>7} {'mean p':>9} {'log P':>10} "
      f"{'P':>12}")
for name, p in [("short, mediocre", short), ("long, good", long_good)]:
    lp = float(np.log(p).sum())
    print(f"{name:<16} {len(p):>7} {p.mean():>9.3f} {lp:>10.3f} "
          f"{np.exp(lp):>12.3e}")

print(f"\nThe long answer has better tokens at every position and is "
      f"{np.exp(np.log(short).sum()) / np.exp(np.log(long_good).sum()):.0f}x "
      f"MORE probable in the short one's favour.")
print("Equation (eq:log-sequence-probability): every term is negative, so "
      "length is a penalty regardless of quality.\n")

# Length normalisation, equation (eq:length-normalised-score).
print(f"{'alpha':>7} {'short score':>13} {'long score':>12} {'winner':>16}")
for alpha in (0.0, 0.5, 0.7, 1.0):
    s = np.log(short).sum() / (len(short) ** alpha)
    l = np.log(long_good).sum() / (len(long_good) ** alpha)
    print(f"{alpha:>7.1f} {s:>13.4f} {l:>12.4f} "
          f"{('long' if l > s else 'short'):>16}")

# How strong is the bias in general?
print(f"\n{'length':>8} {'log P at mean p=0.8':>22} {'P':>12}")
for n in (1, 5, 10, 50, 200):
    lp = n * np.log(0.8)
    print(f"{n:>8} {lp:>22.2f} {np.exp(lp):>12.2e}")

print("""
A 200-token answer in which the model is 80% confident at every single step has
a sequence probability of about 1e-19. That number is not a quality judgement
and cannot be compared against a 5-token answer's.

Length normalisation with alpha near 1 — mean token log-probability — makes the
comparison sane, and it is a heuristic with no principled basis. There is no
correct alpha, which is worth knowing before building a ranking on it.""")
```

## 9. Practical Example

A team wants to *route* questions: send easy ones to a small model and hard ones
to a large one ({{ch:llm-routing}}). The obvious signal is the small model's
confidence — pass the question on when the small model is unsure. Whether that
works depends entirely on calibration. And the aligned model the team is using
is not calibrated.

```python {tier=A name=confidence-as-a-routing-signal}
"""Can confidence decide when to escalate? Only if it is calibrated."""
import numpy as np

rng = np.random.default_rng(4)
N, K = 5000, 20

# Ground truth difficulty: some questions the small model can answer, some not.
difficulty = rng.random(N)
small_correct = rng.random(N) > difficulty          # harder -> less likely right
LARGE_ACC = 0.93
large_correct = rng.random(N) < LARGE_ACC

COST_SMALL, COST_LARGE = 1.0, 12.0


def confidence(sharpening):
    """The small model's reported confidence, at a given miscalibration."""
    # True confidence tracks difficulty; sharpening distorts the reported value.
    true_conf = np.clip(1 - difficulty + rng.normal(0, 0.08, N), 0.02, 0.98)
    logit = np.log(true_conf / (1 - true_conf))
    return 1 / (1 + np.exp(-logit * sharpening))


def evaluate(conf, threshold):
    escalate = conf < threshold
    correct = np.where(escalate, large_correct, small_correct)
    cost = np.where(escalate, COST_SMALL + COST_LARGE, COST_SMALL)
    return float(correct.mean()), float(cost.mean()), float(escalate.mean())


print(f"small model alone : accuracy {small_correct.mean():.3f}, "
      f"cost {COST_SMALL:.1f}")
print(f"large model alone : accuracy {large_correct.mean():.3f}, "
      f"cost {COST_LARGE:.1f}\n")

for label, sharp in [("calibrated", 1.0), ("overconfident (aligned)", 2.6)]:
    conf = confidence(sharp)
    print(f"--- {label} confidence ---")
    print(f"{'threshold':>10} {'escalated':>11} {'accuracy':>10} {'cost':>8} "
          f"{'acc per cost':>13}")
    best = None
    for thr in (0.0, 0.3, 0.5, 0.7, 0.85, 1.0):
        acc, cost, esc = evaluate(conf, thr)
        eff = acc / cost
        if best is None or eff > best[1]:
            best = (thr, eff, acc, cost, esc)
        print(f"{thr:>10.2f} {esc:>11.1%} {acc:>10.3f} {cost:>8.2f} "
              f"{eff:>13.4f}")
    print(f"  best efficiency at threshold {best[0]:.2f}: "
          f"accuracy {best[2]:.3f} at cost {best[3]:.2f}\n")

# The measurement that decides whether the signal is usable at all.
for label, sharp in [("calibrated", 1.0), ("overconfident", 2.6)]:
    conf = confidence(sharp)
    # Does confidence actually separate correct from incorrect?
    auc = float(np.mean([
        (conf[i] > conf[j]) for i in rng.choice(np.flatnonzero(small_correct), 2000)
        for j in rng.choice(np.flatnonzero(~small_correct), 1)]))
    print(f"{label:<16} mean conf when right {conf[small_correct].mean():.3f}, "
          f"when wrong {conf[~small_correct].mean():.3f}, "
          f"separation AUC {auc:.3f}")

print("""
The separation AUC is the number that matters and it barely moves: sharpening a
distribution is monotone, so it preserves the ORDERING of confidences and
therefore the ranking quality of the signal.

What miscalibration destroys is the meaning of the THRESHOLD. On the calibrated
model, 0.7 means roughly 70% and a threshold can be chosen from a target error
rate. On the overconfident model, 0.7 means something else entirely, and the
threshold has to be found empirically and refitted whenever the model changes.

So confidence remains usable for routing after alignment — as a rank, not as a
probability. Anything that needs the number to mean what it says (abstention at
a stated error rate, expected-value calculations, cost-sensitive decisions)
needs calibration first.""")
```

> PRODUCTION TIP: If you need probabilities that mean what they say, fit
> temperature scaling on a held-out slice of your own traffic. Fit it again
> whenever the model version changes. It is one parameter, it takes minutes, and
> almost nobody does it.

## 10. Production Considerations

**Report calibration per slice.** A *slice* is one subgroup of your traffic,
such as one topic or one customer type. `temperature-scaling` shows that one
number cannot fix miscalibration that depends on the input. An overall ECE
hides exactly the case that matters: a model that is well calibrated on common
inputs and badly calibrated on rare ones.

**Re-fit the temperature when the model changes.** It is fitted to one specific
checkpoint's logit scale, and that scale moves with every fine-tune.

**Prefer entropy to top-token confidence as a live signal.**
{{eq:token-entropy}} uses the whole distribution. Top-token confidence throws
most of it away.

**Use base-model logits where calibration matters.** The aligned model is the
more useful generator and the worse probability estimator. Both facts follow
from {{eq:rlhf-optimal-policy}}.

**Never compare raw sequence probabilities across different lengths.**
{{eq:log-sequence-probability}} turns length into a penalty. Normalise, and
record the $\alpha$ you used.

**What to monitor:** ECE on a labelled sample, average top-token confidence,
average entropy, and the shape of the confidence distribution. If the confidence
distribution drifts towards 1.0 over time, either the model has drifted or
someone changed the serving temperature. You can see this long before accuracy
moves.

## 11. Common Mistakes

**Beginners:**

*Reading the softmax as the probability that something is true.* It estimates
how often something appeared in the training data, and that can differ from
fact by any amount.

*Confusing calibration with accuracy.* `calibration-measurement` shows four
models with the same accuracy and wildly different ECE.

*Comparing probabilities of sequences with different lengths.* This always
favours the shorter one.

**Experienced practitioners:**

*Reporting ECE without the bin count.* ECE depends on the binning, and the
diagram carries the information the single number loses.

*Assuming an aligned model is calibrated.* It is steadily less calibrated than
its base model, because of {{eq:rlhf-optimal-policy}}.

*Treating verbalised confidence as a reading of the probabilities.* It is a
generation, under the same pressures as any other output.

*Pooling calibration across very different kinds of traffic.* The compromise
temperature is wrong for every subgroup. `temperature-scaling` shows the fitted
value making the easy half's calibration seven times worse while improving the
hard half's. Nobody chose that trade.

*Fitting calibration against an endpoint that applies temperature.* You are then
calibrating the model and the serving settings together. The result quietly
breaks when a default changes.

## 12. Failure Modes

**Confident fabrication.** High probability, wrong answer: epistemic
uncertainty shown as certainty. *Detection:* you cannot catch it from the
softmax alone. You need an outside check or a second opinion you create. *This
is the mechanism behind most of {{ch:llm-hallucination}}.*

**Threshold drift after a model update.** A confidence threshold tuned on one
checkpoint quietly means something else on the next. *Detection:* monitor the
confidence distribution, not just accuracy.

**Length bias in ranking.** Best-of-$n$ (generate several answers and keep the
best) or beam search picks short outputs. *Detection:* compare the length of
the chosen output with the lengths of all the candidates.

**Overall calibration hiding a bad slice.** *Detection:* ECE per slice.

**Temperature applied twice.** The server applies temperature, and an earlier
component has already scaled the logits. *Symptom:* sampling that does not
match the configured temperature. *Cause:* {{eq:scale-is-temperature}} —
anything that scales the logits is a change of temperature.

## 13. Alternatives

{#tbl:uncertainty-methods caption="Ways to estimate uncertainty from a language model. Only the first is free; the rest manufacture a second opinion, which is what equation (eq:two-uncertainties) says is necessary to separate the two kinds."}

| Method | Cost | Captures | Limitation |
|---|---|---|---|
| Top-token probability | free | aleatoric | conflates the two |
| Entropy of the distribution | free | aleatoric, better | same conflation |
| Temperature scaling | one held-out fit | fixes global bias | not input-dependent |
| Sampling variance | $n$ generations | some epistemic | expensive, sampler-dependent |
| Ensembles | $n$ models | epistemic | $n$ times everything |
| Verbalised confidence | one generation | correlates | a generation, not a readout |
| External verification | a retrieval or tool call | factuality | only where checkable |

**What really differs between them.** The first two read the distribution you
already have, so they cannot separate the two terms of
{{eq:two-uncertainties}}. Everything below them builds a comparison — a second
sample, a second model, a second channel. That is the only way to estimate the
second term, because it needs information the single distribution does not
contain.

## 14. Evaluation

**Is the model calibrated?** Look at the reliability diagram first and ECE
second, and always break it down per slice. Report the bin count.

**Can you use confidence as a signal?** That is really two different questions:

1. **As a rank** — does higher confidence go with being correct? You measure
   this with AUC (how well the score separates right from wrong answers). It
   survives miscalibration as long as the distortion keeps the order the same,
   as `confidence-as-a-routing-signal` shows.
2. **As a probability** — does 0.7 mean 70%? That needs calibration. It is what
   abstention and expected-value decisions rely on.

**A model can pass the first test and fail the second.** That is the usual case
after alignment. Knowing which one your system depends on tells you whether you
need to do anything about it.

## 15. Advanced Concepts

**Temperature scaling and its relatives.** {{maturity:ESTABLISHED}}
{{cite:guo2017calibration}}'s one-parameter fit, plus *vector* and *matrix*
scaling, which add more parameters for more flexibility at the cost of needing
more held-out data.

**Self-evaluation.** {{maturity:EMERGING}} {{cite:kadavath2022}} finds that
large models have real access to whether their own answers are correct, when
asked in a specific format. This is a second channel, so the impossibility in
{{eq:two-uncertainties}} does not apply to it.

**Semantic entropy.** {{maturity:EMERGING}} You draw several samples, group them
by meaning, and compute entropy over the groups rather than over exact token
sequences. This separates "the model is unsure what words to use" from "the
model is unsure what is true".

**Conformal prediction.** {{maturity:EMERGING}} This produces *prediction sets*
— a set of possible answers — with a coverage guarantee that does not depend on
the shape of the distribution. It avoids calibration altogether by aiming at
coverage instead of accurate probabilities. The trade is worth spelling out. You
give up a probability for each item. In exchange you get a set that provably
contains the right answer at the rate you chose. No amount of temperature
fitting gives you that guarantee. The cost is that the set is sometimes so large
it is useless. For a system that must abstain at a stated error rate, that is
often the better deal. It is also the one method in {{tbl:uncertainty-methods}}
whose guarantee survives distribution shift by its construction, not by an
assumption.

**Calibration under distribution shift.** {{maturity:RESEARCH FRONTIER}}
*Distribution shift* means the live data differs from the data you tested on. A
temperature fitted on one distribution does not carry over to another, and
production traffic drifts. Whether calibration can be kept up without labelling
new data all the time is an open question.

## 16. Connection to Previous Chapters

**Looking back.** {{ch:llm-anatomy}}'s {{eq:next-token-distribution}} is what
this chapter interprets. {{eq:scale-is-temperature}} is why anything that
changes the size of the logits is also a change in calibration. The
cross-entropy of {{ch:fm-pretraining}} is why base models are calibrated at all
({{eq:cross-entropy-decomposition}}). {{ch:fm-rlhf}}'s
{{eq:rlhf-optimal-policy}} is why aligned models are not. {{ch:ml-metrics}}
separated "is it correct?" from "is it well behaved?", and that is this
chapter's accuracy/calibration distinction.

**Looking ahead.** {{ch:llm-decoding}} changes the distribution this chapter
interprets. {{ch:llm-hallucination}} depends on telling confident errors apart
from unlucky sampling. {{ch:llm-routing}} sets thresholds on the signal studied
here. {{part:25}} builds calibration into evaluation practice, and
{{ch:rag-failures}} uses groundedness as the outside check described in the last
row of {{tbl:uncertainty-methods}}.

## 17. Exercises

**Beginner**

1. A model predicts a token at 0.9 and is wrong. Is it miscalibrated? Explain.
2. Compute the entropy of $(0.7, 0.2, 0.1)$ and of $(0.7, 0.15, 0.15)$.
3. Why is a 30-token answer always less probable than a 5-token one?

**Intermediate**

4. Compute ECE for confidences $(0.9, 0.8, 0.7, 0.6)$ with outcomes
   $(✓,✗,✓,✓)$, using two bins.
5. Explain why sharpening a distribution leaves accuracy unchanged.
6. Using {{eq:length-normalised-score}}, find the $\alpha$ at which a 6-token
   answer with mean $p=0.5$ ties with a 3-token answer with mean $p=0.7$.

**Advanced**

7. Prove that cross-entropy is a strictly proper scoring rule.
8. Derive {{eq:two-uncertainties}}. Explain why a single distribution cannot
   report the second term.
9. Explain why {{eq:rlhf-optimal-policy}} makes calibration worse. Predict the
   direction of the change and which inputs are hit hardest.

**Implementation**

10. Extend `calibration-measurement` with adaptive binning (bins with equal
    counts rather than equal widths). Compare the ECE estimates.
11. Implement vector scaling — a separate temperature per class — and compare it
    with a single temperature on the input-dependent case.
12. Implement semantic entropy: sample $n$ generations, group them by exact
    match, and compute entropy over the groups. Compare it with token entropy.
13. Repeat the routing analysis with a signal that is truly uncalibrated, and
    find the threshold by experiment. Show the threshold moving when the
    sharpening changes.

**Reasoning**

14. Your system abstains when confidence < 0.8. Among the questions it does
    answer, the error rate is 12%, not the 20% you expected. What happened?
15. Explain why the base model is the better tool for routing and the worse
    tool for answering.

## 18. Interview Questions

**Beginner**

1. What does a token probability of 0.7 mean?
2. What is calibration, and how is it different from accuracy?
3. Why can't you compare the probabilities of sequences with different lengths?

**Intermediate**

4. How would you measure calibration? What are ECE's weak points?
5. Why are base models better calibrated than aligned ones?
6. What is the difference between aleatoric and epistemic uncertainty here?

**Senior**

7. You want to abstain so that the error rate is 5%. Walk through what you need.
8. Routing by confidence stopped working after a model upgrade. Diagnose it.
9. When is verbalised confidence useful, and when is it misleading?

**Systems**

10. Design calibration monitoring for a production LLM service.
11. How would you keep a confidence threshold valid across model versions?

## 19. Research Questions

**How much calibration does alignment really cost?** The direction follows from
{{eq:rlhf-optimal-policy}}. The size of the effect has not been measured
carefully. Compare base and aligned checkpoints of the same models on the same
calibration sets, as a function of $\beta$ (the setting that controls how far
alignment may move the model).

**Can calibration be kept during alignment?** The obvious attempt is to add a
calibration term to the alignment objective. What does that cost in preference
win-rate (how often people prefer its answers)? Is the trade worth it?

**Does self-evaluation survive alignment?** {{cite:kadavath2022}} measured how
much a second channel knows about correctness. Alignment puts pressure on that
channel too, because raters prefer confident self-assessments. Measure whether it
degrades in the same direction as the softmax.

**Is there a free, usable signal of epistemic uncertainty?** Everything in
{{tbl:uncertainty-methods}} below the first two rows costs extra compute. Maybe
some quantity inside a single forward pass carries epistemic information —
attention entropy, the size of the residual stream, or disagreement between
layers. You could test this, and it is largely untested.

## 20. Chapter Summary

Put a logit vector through a softmax and you get a distribution over the next
token. What it estimates is **how often that token followed this kind of context
in the training data**. That is a claim about a body of text, not about the
world.

**Pretraining gives you calibration for free.** Cross-entropy is a strictly
proper scoring rule {{eq:cross-entropy-decomposition}}: the report with the
lowest loss is the true probability, and sharpening to look confident is
punished. **Alignment destroys it, also for free.**
{{eq:rlhf-optimal-policy}} reweights towards high-reward outputs, and human
raters prefer confident answers. So the most useful model is reliably the least
calibrated one.

**Calibration and accuracy are separate measures.**
`calibration-measurement` shows four models with the same accuracy and ECE
ranging over an order of magnitude (a factor of ten). Sharpening a distribution
keeps the order of the tokens, so it cannot change which token is on top. That
has a practical consequence: **miscalibrated confidence can still be used as a
rank, but not as a probability.** Routing by confidence survives alignment.
Abstaining at a stated error rate does not.

**The softmax cannot express epistemic uncertainty.**
{{eq:two-uncertainties}} splits the loss into the randomness built into the task
and the model's own error. The model sees only their sum. Knowing the second term
would require knowing the true distribution, which is exactly what the model
lacks. Every method that estimates it works by creating a second opinion:
another sample, another model, or another channel.

**Sequence probability is not a quality score.** Every term of
{{eq:log-sequence-probability}} is negative. So a longer answer is always less
probable, however much better it is. A 200-token answer at 80% per-token
confidence scores $10^{-19}$ — a number so small it would look like a terrible
answer, even if it is a good one. Length normalisation makes the comparison
sensible. But it is a rule of thumb without solid theory, with a hand-tuned
exponent.

What you should do in practice: fit temperature scaling per slice on your own
traffic. Fit it again on every model change. Prefer entropy to top-token
confidence. Use base-model logits when the number needs to mean something. And
never compare raw sequence probabilities across different lengths.

## 21. Further Reading

{{cite:guo2017calibration}} is the reference for the problem and for temperature
scaling. It came before LLMs and is about image classifiers. That is actually
useful: it shows the effect is a property of modern neural networks trained with
cross-entropy, not something special to language.

Read {{cite:kadavath2022}} for self-evaluation, and for the idea that a model's
knowledge of its own reliability is a separate channel from its output
distribution. Read §3 and §4.

{{cite:holtzman2020}} belongs to the next chapter, but its central point is about
calibration. The highest-probability sequence is not the best one. That means
likelihood and quality separate in a specific way you can measure.

Read {{cite:ji2023survey}} for where this chapter leads. Its split between
intrinsic and extrinsic hallucination lines up with {{eq:two-uncertainties}} more
closely than either body of research usually admits.

**Where to go next:** {{ch:llm-decoding}} takes the distribution this chapter
interpreted and turns it into text. That is where temperature, top-k and top-p
live. It is also where {{cite:holtzman2020}} shows that maximising likelihood
produces text nobody wants.
