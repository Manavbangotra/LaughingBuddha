---
id: fm-emergence
number: 83
part: IX
tier: full
status: draft
requires: [fm-scaling-laws, fm-pretraining, ml-metrics, math-probability,
           ds-experiments, fm-what-they-are]
provides: [emergent-ability, discontinuous-metric, metric-artefact,
           capability-forecasting, breakthroughness, grokking,
           per-step-accuracy, capability-versus-loss]
citations: [wei2022emergent, schaeffer2023, brown2020, kaplan2020scaling,
            hoffmann2022chinchilla, bommasani2021, lee2022dedup]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. State the definition of an *emergent ability* and name its two parts (its two
   *clauses*). An emergent ability is a skill that seems to appear suddenly once a
   model gets big enough.
2. Show why *exact-match* scoring over $k$ independent steps turns a smooth
   improvement underneath into a sharp curve. (Exact match gives credit only if
   the whole answer is perfectly right.)
3. Rebuild {{cite:schaeffer2023}}'s argument as a simulation. Explain exactly what
   it proves and what it does not.
4. Tell apart a sudden jump in what a model can do from a sudden jump in how the
   scoring rule *sees* it.
5. Judge any emergence claim by asking the three questions that decide it.
6. Explain why this difference matters for product requirements, even if the
   quantity underneath is smooth.
7. Say honestly what is settled and what is not.

## 2. Why This Matters

**This is the chapter where scaling laws stop working.**
{{ch:fm-scaling-laws}} predicts *loss* (the model's average error) with
remarkable accuracy. But it says nothing about whether the model can write
correct code. The step from one to the other is the single biggest gap in the
field's ability to plan.

**The disagreement here is still open, and both sides are partly right.** That
makes it unusually good practice for you. {{cite:wei2022emergent}} recorded
abilities that seemed to appear sharply as models grew. {{cite:schaeffer2023}}
argued that the sharpness is created by the choice of *metric* (the scoring
rule). If you read both carefully, you learn something that lasts longer than
either result: **a choice about how you measure can turn a gradual change into
what looks like a sudden, different kind of change.**

**It matters far beyond the technical papers.** Most arguments about AI risk
assume that abilities can jump unpredictably. So do most arguments for testing
models before they are released. If emergence is mostly an *artefact* of the
metric (something the measuring creates, not something real), those arguments
need to be restated. Not dropped, but restated. That is a big conclusion
resting on a habit of measurement. It is exactly the kind of thing worth being
careful about.

**And the practical version survives the debate completely.** Suppose your
product needs valid JSON (a strict text format that programs read). Then the
metric *is* exact match. A sudden jump in exact match is real for you, whatever
the accuracy per token is doing underneath. {{sec:9-practical-example}} makes
that concrete.

## 3. Prerequisites

You will need a few ideas from earlier chapters.

{{ch:fm-scaling-laws}} shows what scaling predicts well, and gives the fitted
curves this chapter compares capability against. {{ch:fm-pretraining}} covers
loss as the signal the model trains on. {{ch:ml-metrics}} covers how to choose a
metric. This chapter is that topic at its highest stakes.
{{ch:math-probability}} covers the independent trials used in
{{sec:6-mathematical-foundation}}. {{ch:ds-experiments}} covers what it takes to
show that an effect is real. {{ch:fm-what-they-are}} built the habit of judging
how good the evidence is. This chapter needs that habit more than any other.

## 4. Intuitive Explanation

Plot the loss of a family of models against their size, and you get a smooth
curve ({{ch:fm-scaling-laws}}). Now plot their accuracy on three-digit
multiplication against size. You may get something different. It is flat at zero,
flat at zero, flat at zero. Then, past some size, it rises steeply.

{{cite:wei2022emergent}} listed dozens of tasks with that shape and gave the
pattern a name. An **emergent ability** is one that is not present in smaller
models, and that you could not predict by extending the trend from them.

The second part is the important one. Nobody disputes that big models do things
small models cannot. The claim with real force is **unpredictability**: that you
could not have seen it coming from the smaller runs.

**Then {{cite:schaeffer2023}} asked an awkward question: what if the model is
improving smoothly, and it is the metric that is not?**

Take three-digit multiplication scored by exact match. To get the answer right,
the model must produce every digit correctly. Suppose accuracy per digit improves
smoothly with size: 0.3, then 0.6, then 0.9. Now say the answer has five digits.
Exact match is then $0.3^5 = 0.002$, $0.6^5 = 0.08$, $0.9^5 = 0.59$. In plain
words: the per-digit skill tripled, but the full-answer score went from almost
never (2 in 1,000) to more than half the time.

**Smooth input, sharp output.** The exponent did it. Nothing in the model changed
suddenly. The scoring rule took a smoothly rising number and raised it to a power.
And a number below 1, raised to a power, stays near zero until the number gets
close to 1.

> NOTE: This is not a subtle statistical point. It is just the fact that
> $x^k$ looks like a step for large $k$, applied to a number that rises smoothly.
> {{sec:8-implementation}} is twenty lines of numpy, and it is more convincing
> than any amount of argument.

**So is emergence real?** Both of these are true:

- Many published emergence curves flatten out when you use a *continuous* metric
  (one that gives partial credit). In those cases the sharpness belongs to the
  scoring, not to the model.
- {{cite:schaeffer2023}} does not show that nothing is ever sudden, and it cannot.
  It shows that one common way of measuring creates sharpness. That is a claim
  about the evidence, not about models.

**And the practical fact is untouched.** Suppose what you need is a program that
compiles, or a JSON object a program can read. Then exact match is not a badly
chosen metric. It *is* the requirement. The jump is real in the only sense that
matters when you deploy the model.

**The mental model:** capability, as measured, is made of two steps chained
together. First, how good the model actually is. Second, how the metric turns that
into a number. A sharp curve tells you the chain as a whole is sharp. It does not
tell you which step is responsible. Here is where this breaks down. To separate
the two, a continuous metric must exist for your task. For some tasks there truly
is no meaningful partial credit. Did the proof check out? Did the code run? Those
are yes-or-no.

An analogy: a light switch that only turns on when you push it past a certain
point. Your hand moves smoothly, but the light is either off or on. Watching only
the light, you would think something sudden happened to your hand.

## 5. Formal Explanation

### 5.1 The definition

{{cite:wei2022emergent}}: an ability is **emergent** if it is

1. not present in smaller models, and
2. not predictable by extending the performance trend of smaller models.

Formally, take a performance measure $P$ that depends on scale (model size)
$s$. Emergence at a size $s^*$ requires two things. First,
$P(s)\approx P_{\text{chance}}$ for $s < s^*$: below that size, the model does no
better than guessing. Second, $P(s) \gg
P_{\text{chance}}$ for $s > s^*$: above it, the model does far better than
guessing. On top of that, the measurements before $s^*$ must give no hint about
the values after $s^*$.

**Clause 2 is the one you can test and possibly prove false** (it is
*falsifiable*). And it is a claim about a *predictor* (a method of forecasting),
not about a model. That is what makes it open to the metric argument. Change the
measure $P$, and how predictable it is changes too.

### 5.2 Why exact match manufactures sharpness

Suppose a task needs $k$ sub-steps. Each one succeeds independently with
probability $p(s)$, which improves smoothly with scale. Exact-match accuracy is

$$
P_{\text{exact}}(s) = p(s)^{k}
$$ (eq:exact-match-composition)

Take the derivative with respect to $p$ (how fast the score changes as the per-step
accuracy changes):

$$
\frac{\dd P_{\text{exact}}}{\dd p} = k\,p^{k-1}
$$ (eq:exact-match-derivative)

At $p = 0.5$ and $k = 10$ this is $10\times0.5^{9} \approx 0.02$. At $p = 0.95$
it is $10\times0.95^9 \approx 6.3$. **How strongly the metric reacts to the
quantity underneath changes by more than two orders of magnitude (a factor of
over 100) across the range.** It is almost flat where $p$ is small, and steep
where $p$ gets close to 1. In plain words: early improvements barely show up in
the score, and late improvements show up hugely.

That is an S-shaped curve (a *sigmoid*) in disguise. It is what produces the
typical emergence plot.

### 5.3 The continuous alternative

Now score the same task by accuracy *per step*:

$$
P_{\text{cont}}(s) = p(s)
$$ (eq:continuous-metric)

Or score it by *edit distance* at the token level (how many small changes would
turn the answer into the right one). Or by the *log-likelihood* of the correct
answer (how much probability the model gave it). Each of these always goes up
when the per-step accuracy goes up (it is *monotone*), but none of them explodes. So each one
follows the smoothness underneath instead of magnifying it.

**{{cite:schaeffer2023}}'s finding from the data** is this. When you rescore the
published emergence tasks in this way, the sharp jumps mostly disappear.

> IMPORTANT: Be precise about what that proves. It shows that the *evidence* for
> unpredictability was weaker than it looked, because the metric was doing work
> that people credited to the model. It does not show that models improve smoothly
> in every way. And it does not show that clause 2 is false in general. Those are
> different claims, and papers often mix them up.

### 5.4 The three questions

For any emergence claim, three questions decide how much to believe it:

1. **What is the metric, and does it jump when the quantity underneath changes
   smoothly?** Exact match, multiple-choice accuracy with a cut-off, and pass@1 on
   programs (whether the first program the model writes passes its tests) all do.
   Log-likelihood and per-step accuracy do not.
2. **How many model sizes were measured, and how far apart are they?** Emergence
   claims often rest on three or four model sizes, each an order of magnitude (ten
   times) apart. A sharp curve through four points is weak evidence for a sharp
   function.
3. **Is the task contaminated?** *Contamination* means the test questions leaked
   into the training data. {{cite:lee2022dedup}}'s overlap between training and
   test data matters a lot here. A large model that memorised the test set will
   show exactly the emergence pattern. Without a contamination audit, you cannot
   tell that pattern apart from real capability.

**Question 3 is the one most often skipped.** It is also the most damaging when
it applies, because contamination grows with scale. Larger models are usually
trained on more data, and more data means more chance of overlap.

### 5.5 What scaling laws can and cannot forecast

{{ch:fm-scaling-laws}}'s laws predict $L(N,D)$ accurately. Capability is some
unknown function $g$ of the loss and the task:

$$
P_{\text{task}} = g\big(L(N,D),\ \text{task}\big)
$$ (eq:capability-from-loss)

**The laws give you the input to $g$, and say nothing about $g$ itself.** If $g$
is smooth and always rising, you can forecast capability from loss. If $g$ has a
threshold, you cannot. And {{eq:exact-match-composition}} shows the *metric* can
supply such a threshold even when the model does not.

That is exactly the sense in which forecasting capability is unsolved. It is why
{{part:25}} treats evaluation as a whole discipline rather than a single step.

## 6. Mathematical Foundation

### 6.1 The sharpness of a power

Let $P = p^k$ with $p\in(0,1)$. We want to know over what range of $p$ the score
$P$ does most of its rising. The values of $p$ that give $P = 0.1$ and $P = 0.9$
are

$$
p_{0.1} = 0.1^{1/k},\qquad p_{0.9} = 0.9^{1/k}
$$ (eq:transition-width)

so the width of the transition, measured in $p$, is

$$
\Delta p = 0.9^{1/k} - 0.1^{1/k}
$$

For $k=1$, $\Delta p = 0.8$, which is the whole range. For $k = 10$,
$\Delta p = 0.9895 - 0.7943 = 0.195$. For $k = 50$,
$\Delta p = 0.99789 - 0.95499 = 0.043$.

$\square$

**The transition narrows roughly as $1/k$.** So a task that needs 50 correct
steps squeezes the whole visible transition into 4% of the range underneath. If
you measure at only four points along the size axis, you will almost certainly see
a step. In plain words: the more steps that all have to go right, the narrower the
window where the score is "in between", and the easier it is to jump right over
that window.

### 6.2 Why the appearance depends on sampling

Suppose $p(s)$ rises in a straight line against $\log s$ across the sizes you
tested. Suppose you measure at $m$ sizes, evenly spaced on a log scale. The
chance that at least one measurement lands inside the transition window is
roughly

$$
\Prob[\text{see the transition}] \approx 1 - \big(1 - \Delta p\big)^{m}
$$ (eq:sampling-transition)

For $k=50$ ($\Delta p = 0.043$) and $m = 4$ model sizes:
$1 - 0.957^4 = 0.16$. **So there is an 84% chance that no model you tested lands
in the transition.** In that case the plot shows a flat line at zero followed by a
jump. That is the emergence pattern, and it comes purely from testing too few
points on a smooth function.

$\square$

An analogy: imagine checking on a pot of water only at 9:00, 9:30, 10:00 and
10:30. The water heats steadily, but if it boils between two checks, your notes
say "cold, cold, cold, boiling".

This is why question 2 in {{sec:5-formal-explanation}} matters. It is also why
{{cite:schaeffer2023}}'s rescoring is convincing. It does not just give a
different number. It gives a metric whose transition is wide enough that your
measurements can land inside it.

### 6.3 A worked case

Take three-digit multiplication and treat each output digit as one step, so
$k = 6$. Suppose accuracy per digit at three model sizes is $0.55$, $0.75$,
$0.92$.

$$
P_{\text{exact}} = 0.55^6 = 0.028,\quad 0.75^6 = 0.178,\quad 0.92^6 = 0.606
$$

On a plot, exact match rises by a factor of 21 across the range. Per-digit
accuracy rises by a factor of only 1.7. **The same three models, the same three
measurements, and two very different stories.** One says a skill suddenly
appeared. The other says the model got steadily better.

Neither number is wrong. They answer different questions. One asks "can it do the
task?" The other asks "how good is it getting?"

## 7. Internal Mechanics

```mermaid {#fig:emergence-mechanism caption="How a smooth capability becomes a sharp curve. The model's underlying competence improves continuously with scale; the scoring function composes that with a power, and the composition is what gets plotted and named."}
graph LR
  A["scale s"] --> B["loss L(N,D)<br/>smooth, ch:fm-scaling-laws"]
  B --> C["per-step competence p(s)<br/>smooth, monotone"]
  C --> D{"scoring<br/>function"}
  D -->|"per-step accuracy<br/>P = p"| E["smooth curve<br/>no emergence"]
  D -->|"exact match<br/>P = p^k"| F["sharp curve<br/>'emergence'"]
  style F fill:#fde,stroke:#c69
  style E fill:#dfe,stroke:#5a5
```

**Why this is easy to miss in practice.** The person plotting the curve did not
pick a jumpy metric in order to create an effect. They picked the metric the task
naturally comes with. Multiplication is scored by whether the answer is right.
Code is scored by whether it runs. The jump comes in through how the task is
defined, not through a choice in the analysis. That is why nobody remarked on it
for so long.

**Where truly sudden behaviour could come from.** The metric argument does not
rule out real *phase transitions* (genuine sudden changes in how the model
works). People have suggested some candidates. One is a *circuit* (a small group
of parts inside the network that work together) forming suddenly during training,
as in *grokking*-like behaviour. Another is a skill that needs a minimum width of
internal representation. A third is *in-context learning* (learning from examples
in the prompt) switching on once a certain structure exists. **None of these has
been shown to produce an unpredictable jump in a continuous metric at scale.**
That is where the evidence stands at the time of writing.

**Contamination as a confound.** A *confound* is a hidden factor that can explain
a result instead of the one you think. A larger model, trained on more data, has
a higher chance of having seen the test items ({{ch:fm-datasets}}). Memorisation
produces a jump from guessing to high accuracy, and it grows with scale. To tell
it apart from capability, you need the contamination audit that most emergence
papers do not report.

## 8. Implementation

This is the chapter's central demonstration, and it is short.

```python {tier=A name=emergence-from-metric}
"""One smoothly improving model family, two metrics, two different stories."""
import numpy as np

# Model scale, log-spaced over four orders of magnitude.
scales = np.logspace(7, 11, 40)          # 10M to 100B parameters

# Per-step competence improves SMOOTHLY and monotonically with log scale.
# Nothing here is discontinuous. This is the ground truth.
p = 1 / (1 + np.exp(-(np.log10(scales) - 9.0) * 1.6))

K = 12                                    # sub-steps the task requires
exact = p ** K                            # equation (eq:exact-match-composition)

print("A single smooth p(s), scored two ways\n")
print(f"{'params':>10} {'per-step p':>12} {'exact match p^12':>18}")
for i in range(0, len(scales), 6):
    print(f"{scales[i]:>10.1e} {p[i]:>12.4f} {exact[i]:>18.6f}")


def sharpness(y, x):
    """Fraction of the total rise that happens in the steepest 10% of x."""
    y = (y - y.min()) / (y.max() - y.min())
    n = max(1, len(x) // 10)
    gains = [y[i + n] - y[i] for i in range(len(y) - n)]
    return max(gains)


print(f"\nlargest rise within any 10% window of log-scale:")
print(f"  per-step accuracy : {sharpness(p, scales):.3f}")
print(f"  exact match       : {sharpness(exact, scales):.3f}")

# Equation (eq:transition-width): how wide is the transition in p?
for k in (1, 6, 12, 50):
    lo, hi = 0.1 ** (1 / k), 0.9 ** (1 / k)
    print(f"k={k:>3}: exact match goes 0.1 -> 0.9 as p goes "
          f"{lo:.4f} -> {hi:.4f}  (width {hi - lo:.4f})")

# Equation (eq:sampling-transition): what a sparse scale sweep sees.
print(f"\nWhat a study with only a few model sizes observes (k={K}):")
lo, hi = 0.1 ** (1 / K), 0.9 ** (1 / K)
width = hi - lo
for m in (3, 4, 6, 10, 40):
    idx = np.linspace(0, len(scales) - 1, m).astype(int)
    in_window = int(((p[idx] > lo) & (p[idx] < hi)).sum())
    prob = 1 - (1 - width) ** m
    print(f"  {m:>3} model sizes: {in_window} land inside the transition "
          f"(predicted chance of >=1: {prob:.0%})")

print("""
Read the last block carefully. With three or four model sizes — which is what
most emergence studies have — it is likely that NO sampled model lands in the
transition window. The plot then shows a flat line at chance followed by a
jump, and the jump is an artefact of sampling a continuous function sparsely
with a metric that compresses its transition into a few per cent of the range.

The model in this listing improves perfectly smoothly. There is no emergence
anywhere in it. Everything sharp on the right-hand plot was put there by the
exponent.""")
```

Now the other half of the argument, which the chapter must treat as equally
important. Here is a truly sudden capability, to show that the test can tell the
two apart.

```python {tier=A name=real-versus-apparent-discontinuity}
"""Can the continuous metric tell a real jump from a metric artefact? Yes."""
import numpy as np

scales = np.logspace(7, 11, 40)
log_s = np.log10(scales)
K = 12

# Case A: smooth competence, discontinuous METRIC (the Schaeffer scenario).
p_smooth = 1 / (1 + np.exp(-(log_s - 9.0) * 1.6))
metric_A = p_smooth ** K

# Case B: genuinely discontinuous competence — the model acquires the ability
# at a threshold — scored with the SAME exact-match metric.
p_step = np.where(log_s < 9.0, 0.05, 0.95)
metric_B = p_step ** K

# Case C: the same genuine discontinuity, scored continuously.
metric_C = p_step


def transition_decades(y, x_log):
    """How many decades of scale the curve needs to go from 10% to 90% of its
    range. Narrow means sharp. This is the right measure: unlike a per-step
    jump, it does not depend on how densely the scale axis was sampled."""
    y = (y - y.min()) / (y.max() - y.min() + 1e-12)
    lo = x_log[np.argmax(y >= 0.1)]
    hi = x_log[np.argmax(y >= 0.9)]
    return float(hi - lo)


print(f"{'case':<44} {'metric':<8} {'10%->90% width (decades)':>26}")
rows = [
    ("A: smooth ability, exact-match metric", "p^12", metric_A),
    ("A: smooth ability, continuous metric", "p", p_smooth),
    ("B: real discontinuity, exact-match metric", "p^12", metric_B),
    ("C: real discontinuity, continuous metric", "p", metric_C),
]
for label, m, y in rows:
    print(f"{label:<44} {m:<8} {transition_decades(y, log_s):>26.3f}")

print("""
Compare row 1 against row 2, then row 3 against row 4.

The exact-match metric more than halves the apparent transition width of a
perfectly smooth ability (2.46 decades -> 1.03). Sample that at four model
sizes an order of magnitude apart and it reads as a step. The sharpness was
added by the exponent.

The real discontinuity measures 0.00 decades under BOTH metrics. No rescoring
smooths a competence that genuinely stepped, which is what makes the continuous
metric a test rather than a way of explaining emergence away: row 2 and row 4
differ by everything, while row 1 and row 3 are both narrow enough to be
mistaken for each other on a sparse sweep.""")

# The exact-match metric compresses the smooth ability's transition...
assert transition_decades(metric_A, log_s) < 0.5 * transition_decades(p_smooth, log_s), \
    "p^k must narrow the transition of a smooth ability"
# ...but a genuine step stays a step however it is scored.
assert transition_decades(metric_C, log_s) < 0.2, \
    "a real discontinuity survives rescoring"
assert transition_decades(p_smooth, log_s) > 1.0, \
    "the smooth ability must remain wide under a continuous metric"
```

And here is the confound that most emergence studies do not control for:

```python {tier=A name=contamination-mimics-emergence}
"""Memorisation produces the emergence signature, and correlates with scale."""
import numpy as np

rng = np.random.default_rng(0)
scales = np.logspace(7, 11, 12)
log_s = np.log10(scales)
N_TEST = 400

# Genuine capability: smooth, and modest even at the largest scale.
true_skill = 0.15 + 0.35 / (1 + np.exp(-(log_s - 10.2) * 2.0))

# Contamination: larger models are trained on more data, so the chance that a
# given test item was seen rises with scale (ch:fm-datasets).
seen_fraction = np.clip((log_s - 8.5) / 3.0, 0, 1) * 0.55

print(f"{'params':>10} {'true skill':>11} {'% test seen':>12} "
      f"{'observed':>10} {'inflation':>10}")
observed = []
for i, s in enumerate(scales):
    seen = rng.random(N_TEST) < seen_fraction[i]
    correct = np.where(seen, rng.random(N_TEST) < 0.97,       # memorised
                       rng.random(N_TEST) < true_skill[i])    # actually solved
    obs = correct.mean()
    observed.append(obs)
    print(f"{s:>10.1e} {true_skill[i]:>11.3f} {seen_fraction[i]:>11.1%} "
          f"{obs:>10.3f} {obs - true_skill[i]:>10.3f}")

observed = np.array(observed)
print(f"\ntrue skill rises   {true_skill[0]:.3f} -> {true_skill[-1]:.3f} "
      f"({true_skill[-1] / true_skill[0]:.1f}x)")
print(f"observed rises     {observed[0]:.3f} -> {observed[-1]:.3f} "
      f"({observed[-1] / observed[0]:.1f}x)")
print(f"largest jump: true {np.max(np.diff(true_skill)):.3f}, "
      f"observed {np.max(np.diff(observed)):.3f}")

print("""
The observed curve rises far faster than the underlying skill, and it does so
because contamination CORRELATES WITH SCALE — a bigger model saw more data, so
it saw more of the test set. This is a third explanation for a sharp curve,
alongside a real jump and a metric artefact, and it is the one least often
audited.

Note that no rescoring detects it. A continuous metric would show the same
inflation, because the model really is producing the right answers. Only a
contamination audit against the training corpus separates this case, and for
frontier models that corpus is not public.""")
```

## 9. Practical Example

A team is deciding whether a product feature is workable. The feature needs the
model to produce a valid JSON object with seven required fields. The system that
receives it rejects anything badly formed. The team has measurements from three
model sizes. They want to know whether the next size up will work.

This is exactly the situation this chapter is about. And the answer is *not*
"emergence is a myth, so just extend the smooth metric".

```python {tier=A name=forecasting-a-threshold-requirement}
"""Forecasting an all-or-nothing product requirement from continuous measurements."""
import numpy as np

FIELDS = 7                       # every one must be correct
SIZES = np.array([1e9, 7e9, 70e9])
NEXT_SIZE = 400e9

# What the team measured: per-field correctness, which is continuous and
# therefore forecastable — this is the metric to instrument.
per_field = np.array([0.72, 0.89, 0.968])
observed_valid = per_field ** FIELDS

print(f"{'params':>9} {'per-field':>11} {'valid JSON':>12} "
      f"{'usable?':>9}")
for s, pf, v in zip(SIZES, per_field, observed_valid):
    print(f"{s:>9.0e} {pf:>11.3f} {v:>12.3f} {str(v > 0.95):>9}")

# Forecast the CONTINUOUS quantity, then compose the metric. Fit in logit
# space, where the smooth improvement is close to linear in log scale.
def logit(x):
    return np.log(x / (1 - x))


slope, intercept = np.polyfit(np.log10(SIZES), logit(per_field), 1)
pred_logit = slope * np.log10(NEXT_SIZE) + intercept
pred_field = 1 / (1 + np.exp(-pred_logit))
pred_valid = pred_field ** FIELDS

print(f"\nforecast at {NEXT_SIZE:.0e} parameters:")
print(f"  per-field correctness : {pred_field:.4f}  (extrapolated)")
print(f"  valid-JSON rate       : {pred_valid:.4f}  (composed)")

# The naive alternative: extrapolate the discontinuous metric directly.
naive_slope, naive_int = np.polyfit(np.log10(SIZES), observed_valid, 1)
naive_pred = naive_slope * np.log10(NEXT_SIZE) + naive_int
print(f"  naive extrapolation of valid-JSON rate: {naive_pred:.4f}")
print(f"  (composing the smooth forecast gives {pred_valid:.4f} — the naive "
      f"line is fitted to a curve that is not straight)")

# How much per-field accuracy does the requirement actually need?
for target in (0.90, 0.95, 0.99):
    needed = target ** (1 / FIELDS)
    print(f"\nto reach {target:.0%} valid JSON, per-field must reach "
          f"{needed:.4f}")
    print(f"  currently {per_field[-1]:.4f} at 70B -> the gap is "
          f"{needed - per_field[-1]:+.4f}")

print("""
Two lessons, and the second is the one teams get wrong.

Forecast the CONTINUOUS quantity and compose the metric afterwards. Per-field
accuracy extrapolates sensibly in logit space; the valid-JSON rate does not
extrapolate at all, because it is a seventh power and fitting a straight line
to it is meaningless.

But the REQUIREMENT is still all-or-nothing. Knowing that the sharpness is a
metric artefact does not soften the product constraint one bit — it just tells
you which number to measure and forecast. The discontinuity is real for the
deployment even though it is not real in the model.""")
```

> PRODUCTION TIP: Measure the continuous quantity even when you only care about
> the threshold. A team tracking only "valid JSON rate" sees 0.12, 0.44, 0.80 and
> cannot forecast. A team tracking accuracy per field sees 0.72, 0.89, 0.968 and
> can. It is the same three experiments, and only one way of measuring them lets
> you predict.

## 10. Production Considerations

**Always report both metrics.** A dashboard that shows only pass/fail cannot tell
apart a model that is nearly right from one that is nowhere near. Those two cases
mean completely different things for whether you should keep investing.

**Emergence claims should not drive your plans.** Saying "the next model will be
able to do X" because of a sharp curve through four points is not a forecast.
Base your plans on continuous metrics you can extend. Treat crossing a threshold
as something you check after the fact, not something you predict.

**Check for contamination before you believe a jump.** For your own evaluations,
check overlap with the training data if you have it. For models hosted by someone
else, prefer tasks created after the model's *training cutoff* (the date its
training data ends). This is the only defence you have. It is the reason to keep
private evaluation sets ({{part:25}}).

**Plan for the threshold being crossed at a size nobody can predict.** If a
feature needs an all-or-nothing skill, an honest plan says what happens if the
next model does not clear it. Options include a fallback, a narrower scope, or a
different design such as *constrained decoding* ({{ch:llm-structured-output}}).
Constrained decoding forces the output to follow the required format. It turns
the threshold into a guarantee instead of a hope.

**What to watch:** accuracy per step or per field, next to the pass rate, and the
gap between them. A widening gap means the model is getting closer without
crossing. That is exactly the information a threshold metric hides.

## 11. Common Mistakes

**Beginners:**

*Reading a sharp curve as a sharp jump in skill.* {{eq:exact-match-composition}}
shows the metric can supply the sharpness. Ask what the metric is before you
interpret the shape.

*Extending the trend of a jumpy metric.* Fitting a line to $p^k$ means fitting a
line to something that is not a line. Forecast $p$ instead, and then raise it to
the power.

*Deciding emergence has been disproved.* {{cite:schaeffer2023}} shows the
evidence was weaker than claimed. It does not show that no sudden jumps exist.

**Experienced practitioners:**

*Comparing models only on threshold metrics.* Two models with a 0% pass rate can
be very far apart in skill, and the metric cannot see it.

*Skipping the contamination audit.* Contamination is the explanation that grows
with scale, copies emergence exactly, and survives rescoring. The
`contamination-mimics-emergence` listing shows a curve that no choice of metric
can explain away.

*Treating four model sizes as a curve.* {{eq:sampling-transition}} says a sparse
sweep is likely to miss the transition completely. And a missed transition looks
like a step.

*Assuming a continuous metric exists.* For "did the proof check out" there may be
no meaningful partial credit. Then the metric argument does not apply, and the
threshold is the only measurement you have.

## 12. Failure Modes

**Emergence created by the metric.** A sharp curve is credited to the model.
*Detection:* rescore with a continuous metric, as in
`real-versus-apparent-discontinuity`. *Consequence:* forecasts and risk
arguments built on something the measuring created.

**Emergence created by contamination.** Memorisation rises with scale.
*Detection:* $n$-gram overlap with the training data ({{ch:fm-datasets}}), where
an *n-gram* is a run of a few words in a row; or testing on data from after the
cutoff. *This is the failure that survives rescoring, so it is the most
dangerous.*

**The sparse-sampling illusion.** Too few model sizes to see the transition.
*Detection:* count the model sizes and compute {{eq:sampling-transition}}.

**Planning on a threshold nobody has checked.** A plan assumes the next model
will clear a bar. *Symptom:* a feature that cannot ship and has no fallback.
*Fix:* the fallback requirement from {{sec:10-production-considerations}}.

**Picking tasks after seeing the results.** With enough tasks and enough metrics,
some will show sharp curves by chance. *Detection:* was the task chosen before or
after anyone saw the curve? Emergence papers that survey many tasks and report the
striking ones have a *multiple-comparisons* problem: test enough things and some
look special by luck. This problem is rarely measured.

## 13. Alternatives

{#tbl:emergence-explanations caption="Explanations for a sharp capability curve, and how to distinguish them. Only the last is a claim about the model; the first three are claims about the measurement, and they must be excluded before the last is considered."}

| Explanation | Mechanism | Test | Survives rescoring |
|---|---|---|---|
| Metric composition | $P = p^k$ amplifies a smooth $p$ | rescore continuously | no |
| Sparse sampling | transition falls between scale points | add scale points | no |
| Contamination | memorisation rising with data volume | overlap audit, post-cutoff data | **yes** |
| Real discontinuity | competence genuinely steps | continuous metric still jumps | **yes** |

**What is truly different, and what only looks different.** The first two rows
are artefacts of measurement. They vanish when you measure better. The third is a
real effect on the *observed* number, but it is caused by something other than
capability. Only the fourth is emergence in the sense {{cite:wei2022emergent}}
meant. And it is the one with the thinnest evidence. That is exactly because the
first three must be ruled out first, and usually they are not.

**A related pattern is grokking.** In grokking, a model's test accuracy jumps up
long after its training loss has settled. This is truly sudden *over training
time*, and it is well recorded at small scale on algorithm-style tasks. Whether it
is the same thing as emergence *with scale* is unresolved. People often mix the
two up, because both produce a step.

## 14. Evaluation

**Judging a capability claim.** Ask the three questions of
{{sec:5-formal-explanation}}, in order. What is the metric? How many model sizes?
Is it contaminated? A claim that does not answer all three cannot be judged. Most
published claims answer one at most.

**Judging your own model's progress.**

1. **Track a continuous metric**, even when the requirement is a threshold.
2. **Report the pass rate next to it**, and the gap between them.
3. **Keep back data from after the cutoff**, so contamination cannot explain any
   improvement.
4. **Use enough model sizes** if you claim anything about scaling.
   {{eq:sampling-transition}} is the calculation for how many.

**On the question this book keeps asking.** *What was held fixed?* For
emergence, the usual answer is this. The metric was held fixed at whatever the
task came with, and nobody asked what that choice was doing. The pattern is
{{cite:levy2015}} and {{cite:kaplan2020scaling}} again: a nuisance variable (a
setting nobody meant to study) carrying a conclusion.

## 15. Advanced Concepts

**Grokking.** {{maturity:EMERGING}} Sudden *generalisation* (doing well on new
examples) long after training loss stops improving, on algorithm-style tasks at
small scale. It is truly sudden in training time. How it relates to emergence
with scale is unresolved.

**Capability you can predict from loss.** {{maturity:EMERGING}} Some benchmarks
track pretraining loss closely enough to be forecast from it. Where that holds,
the $g$ in {{eq:capability-from-loss}} is in effect smooth, and forecasting works.
Working out which tasks these are is useful, and not studied enough.

**Breakthroughness metrics.** {{maturity:RESEARCH FRONTIER}} These put a number
on how much of a curve's sharpness comes from the metric. Then emergence claims
could be compared, rather than just asserted.

**Phase transitions in representation.** {{maturity:RESEARCH FRONTIER}} The
question is whether specific circuits form suddenly during training. If so, that
would be a mechanical basis for truly sudden jumps. *Interpretability* work
(studying what is going on inside a network) at small scale hints at this, but it
does not yet work at large scale.

**Inverse scaling.** {{maturity:ESTABLISHED}} These are tasks where larger models
do *worse*. They are a useful correction. They show that scale does not help
everywhere, and that the link between loss and capability does not always go the
same direction for every task.

## 16. Connection to Previous Chapters

**Looking back.** {{ch:fm-scaling-laws}} predicts loss precisely. This chapter
is about the gap between that and capability. {{eq:capability-from-loss}} is the
formal statement of the gap. {{ch:ml-metrics}} showed that the unit you evaluate
is a modelling decision. {{ch:nlp-extraction}} showed that choice making the
difference between 0.86 and 0.67 on the same predictions. This chapter shows the
same kind of choice creating what looks like a whole new phenomenon.
{{ch:fm-datasets}}'s contamination is the confound that survives every rescoring.
{{ch:ds-experiments}} gives the standard for showing an effect is real.

**Looking ahead.** {{part:25}} builds evaluation into a discipline, with this
chapter's three questions as part of its base.
{{ch:llm-structured-output}} turns the JSON threshold of
{{sec:9-practical-example}} from a hope into a guarantee using constrained
decoding. That is the engineering answer to an all-or-nothing requirement.
{{ch:res-scaling}} returns to what scaling does and does not predict, using the
latest evidence from the research frontier.

## 17. Exercises

**Beginner**

1. A task needs 8 independent correct steps. Accuracy per step goes from 0.6 to
   0.9. What happens to exact-match accuracy?
2. State the two clauses of the emergence definition. Say which one is
   falsifiable.
3. Why can a sharp curve alone not tell a real jump apart from a metric artefact?

**Intermediate**

4. Using {{eq:transition-width}}, compute the transition width for $k = 20$ and
   $k = 100$.
5. With $k = 20$ and 5 model sizes spaced evenly on a log scale, use
   {{eq:sampling-transition}} to estimate the chance of seeing the transition.
6. Explain why contamination grows with scale, and why that matters here.

**Advanced**

7. Derive {{eq:transition-width}}. Show that the width shrinks roughly as
   $1/k$ for large $k$.
8. Build a task and a metric where a truly smooth capability gives a sharp curve
   that rescoring cannot fix. What property does your metric have?
9. Design a study that would prove a truly sudden jump. Address all three
   questions of {{sec:5-formal-explanation}}.

**Implementation**

10. Extend `emergence-from-metric` with a third metric, token-level edit
    distance. Show that it also follows the smooth curve underneath.
11. Implement a "breakthroughness" score that measures how much of a curve's
    sharpness comes from the metric. Apply it to both cases in
    `real-versus-apparent-discontinuity`.
12. Extend `contamination-mimics-emergence` with an $n$-gram audit that finds the
    contaminated items. Show the corrected curve.
13. Reproduce the sparse-sampling illusion. Sample the smooth curve at 3, 4, 6
    and 20 points, and show how the apparent sharpness changes from sampling
    alone.

**Reasoning**

14. Many AI-risk arguments assume emergence. If emergence is mostly a metric
    artefact, which of those arguments survive and which need restating? Be
    specific.
15. A product needs 99% valid JSON. Explain why the metric debate changes how you
    measure, but not what you require.

## 18. Interview Questions

**Beginner**

1. What is an emergent ability?
2. Why does exact-match scoring produce sharp curves?
3. What does a scaling law predict, and what does it not?

**Intermediate**

4. Explain {{cite:schaeffer2023}}'s argument, and what it does not prove.
5. How would you judge a claim that a skill emerged at some size?
6. Why is contamination especially dangerous for emergence claims?

**Senior**

7. Your product needs an all-or-nothing skill. How do you forecast whether the
   next model will have it?
8. A colleague shows you a sharp capability curve across four model sizes. What
   do you ask?
9. How should emergence affect a technical plan? How should it not?

**Systems**

10. Design an evaluation setup that metric-created emergence cannot fool.
11. How would you keep evaluation sets free of contamination as models improve?

## 19. Research Questions

**How much published emergence survives all three tests?**
{{cite:schaeffer2023}} applied the metric test. Nobody has applied the sampling
and contamination tests to the same set of tasks in a systematic way. The share of
claims that survives all three is the number the debate really needs. Nobody
knows it.

**Which tasks can be forecast from loss?** The $g$ in
{{eq:capability-from-loss}} is smooth for some tasks and not for others. Working
out which, based on the structure of the task rather than one case at a time,
would turn forecasting capability from an art into a method.

**Is grokking the same thing?** Both produce steps, one over training time and
one over model size. You could find out at small scale whether they share a
cause, or only a shape. That would settle a confusion that keeps coming back.

**Can breakthroughness be measured in advance?** Given a task and a metric,
predict how sharp the observed curve will be. Use $k$, how densely you sample,
and how fast the quantity underneath improves. If this works, emergence claims
become arithmetic you can check, rather than plots you have to trust.

## 20. Chapter Summary

An emergent ability is defined as one that is not present in smaller models and
not predictable from them. The second clause is the falsifiable one. It is a claim
about a *predictor*, not about a model. That is what makes it open to the choice
of measure.

**A metric can create a sudden jump out of a smooth improvement.** Suppose a task
needs $k$ correct sub-steps and is scored by exact match. Then the observed score
is $p^k$ {{eq:exact-match-composition}}. How strongly it reacts to $p$ changes by
orders of magnitude across the range. The transition squeezes into a window of
width $0.9^{1/k} - 0.1^{1/k}$ {{eq:transition-width}}, which is about 4% of the
range at $k = 50$. A typical study has three or four model sizes. With so few,
{{eq:sampling-transition}} says the transition will probably fall completely
between the measured points. You get a flat line and a jump from a perfectly
smooth function. `emergence-from-metric` shows exactly this, with no sudden change
anywhere in the model.

**What that proves, precisely:** the evidence for unpredictability was weaker than
it looked, because work credited to the model was really being done by the
scoring. It does not prove that nothing is ever sudden.
`real-versus-apparent-discontinuity` shows the test that separates the two. Under
a continuous metric a real step still steps, while an artefact flattens out.

**And there is a third explanation that survives every rescoring.**
Contamination grows with scale, because larger models are trained on more data,
and more data means more overlap with the test. Memorisation produces the
emergence pattern exactly, and no choice of metric detects it. Only an audit
against the training data can, and for frontier models that data is not public.

**The practical requirement is untouched by the debate.** If a product needs
valid JSON with seven fields, exact match is not a poor choice of metric. It is
the requirement. The threshold is real for the deployment, however smooth the
model's skill is underneath. The right response is not to drop the threshold. It
is to *measure the continuous quantity and then combine*: accuracy per field can
be extended forward, and its seventh power cannot.

## 21. Further Reading

Read {{cite:wei2022emergent}} for its definition in §2 and for its figures. The
figures are the evidence. They are worth studying with
{{eq:exact-match-composition}} in mind. For each panel, ask what the metric is and
how many sub-steps the task needs.

{{cite:schaeffer2023}} is short, and its §3 holds the argument. Read it right
after Wei et al. Be careful to separate what it shows about the evidence from what
people often say it shows about models.

{{cite:hoffmann2022chinchilla}} matters here as the contrast. Loss is
predictable. That is why it is surprising, not expected, that capability is not.

Read {{cite:lee2022dedup}} once more, for how contamination happens. It is not an
emergence paper. But it supplies the explanation that neither emergence paper
controls for.

**Where to go next:** {{ch:fm-instruction-tuning}} moves on from what the *base
model* (the model straight out of pretraining) can do. It takes up the first stage
of correcting it: teaching a model that only continues text that a request should
be answered.
