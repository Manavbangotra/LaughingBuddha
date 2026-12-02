---
id: fm-scaling-laws
number: 82
part: IX
tier: full
status: draft
requires: [fm-pretraining, fm-datasets, tf-complexity, math-optimization,
           math-functions, ml-metrics, dl-lr-schedules]
provides: [scaling-law, power-law-fit, compute-optimal, chinchilla-optimal,
           irreducible-loss, inference-aware-scaling, overtraining,
           data-constrained-scaling, budget-allocation, extrapolation-risk]
citations: [kaplan2020scaling, hoffmann2022chinchilla, touvron2023llama,
            brown2020, gunasekar2023, lee2022dedup, wei2022emergent,
            schaeffer2023]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Write down the formula for a *scaling law* and say what each of its three
   terms means. A scaling law is a formula that tells you how a model's error
   (its *loss*) falls as you make the model bigger and train it on more data.
2. Fit a *power law* to measured loss numbers and get its exponents back. A
   power law is a curve where one quantity changes as a fixed power of another.
   The exponents are the numbers that say how fast the loss falls.
3. Work out the best way to split a fixed budget under $C = 6ND$, and get the
   Chinchilla ratio from first principles. (The Chinchilla ratio is the rule of
   thumb of about 20 training tokens for every parameter.)
4. Explain exactly what {{cite:kaplan2020scaling}} got wrong, and why
   {{cite:hoffmann2022chinchilla}} reached a different answer.
5. Work out the *inference-aware correction*. This means counting the cost of
   running the model for users, not just the cost of training it. You will then
   compute the best model size for a given number of expected requests.
6. Say what the scaling laws leave out, and why data quality is the biggest
   thing they leave out.
7. Tell apart what scaling laws predict well from what they do not predict.

## 2. Why This Matters

**This is the chapter that decides how the money is spent.**
{{ch:fm-pretraining}} showed that you must fix the token budget before step one
of training. (A *token* is a small piece of text, roughly a word or part of a
word. The token budget is how many of them the model will read.) You must fix it
early because the learning-rate schedule depends on it. This chapter shows how
that number is chosen. If you choose it wrong, you waste a whole training run.

**It is also the field's best-recorded case of a confident result that everyone
adopted and that turned out to be wrong.** {{cite:kaplan2020scaling}} concluded
that model size should grow much faster than the amount of data. The field
followed that advice for two years. Looking back, the models it built were badly
*undertrained*: they had too many parameters for the amount of data they saw.
{{cite:hoffmann2022chinchilla}} redid the analysis. They found that parameters
and data should grow *equally*. The difference in method between the two papers
is small and specific. It is worth understanding exactly. It is also the third
time this book meets the same pattern, first set out by {{cite:levy2015}} and
{{cite:liu2019roberta}}: a comparison that forgot to hold something fixed.

**The compute-optimal answer is not the answer you want.** Chinchilla finds the
lowest training loss you can get for a given training budget. But once a model is
deployed (put into use), you pay for it on every request, forever. That makes the
right model smaller, and trained for longer, than Chinchilla says. This is the
argument {{cite:touvron2023llama}} acted on. It is also why the open-weight
models (models whose parameters anyone can download) look the way they do.

**And the laws predict loss, not capability.** Loss is a measure of average
error. Capability is whether the model can actually do a task. The gap between
the two fills the whole of {{ch:fm-emergence}}. It is why a scaling law can be
accurate and still not tell you whether the model will do the thing you need.

## 3. Prerequisites

You will need a few ideas from earlier chapters.

{{ch:fm-pretraining}} describes the training run being budgeted here, and shows
$6ND$ in context. {{ch:fm-datasets}} explains what a "token" is worth. The
scaling laws assume that worth is the same for every token. {{ch:tf-complexity}}
gives the $C=6ND$ identity that the whole chapter rests on.
{{ch:math-optimization}} covers *constrained optimisation* with *Lagrange
multipliers*: finding the best value of something while a rule (here, a fixed
budget) must hold. {{ch:math-functions}} covers logarithms and power laws. A
scaling law is a straight line on a *log-log plot* (a chart where both axes use a
logarithmic scale), and the algebra is easier once that feels obvious.
{{ch:ml-metrics}} covers fitting and evaluating models.
{{ch:dl-lr-schedules}} explains why the learning-rate schedule interacts with the
budget. That interaction is exactly where Kaplan's analysis went wrong.

## 4. Intuitive Explanation

Here is the experiment. Train a series of models. Each one is bigger than the
last and is trained on more data. Record the final loss of each. Then plot loss
against *compute* (the total amount of calculation used in training) on log-log
axes. You get a straight line. It stays straight over many *orders of magnitude*
(many factors of ten), with surprisingly little scatter.

**That is the entire factual finding, and it is surprising.** There is no theory
that says a system this complicated should be this predictable. The practical
payoff is huge. You can train small models cheaply, fit the line, and then stretch
it out. That lets you predict the loss of a big model you have not trained yet.
This matters because such a model is so expensive you cannot afford to train it
twice.

A straight line on log-log axes is a power law:

$$
L \approx \frac{A}{C^{\alpha}}
$$

Loss falls as compute rises, but with *diminishing returns*. Each tenfold
increase in compute buys the same fixed drop in loss. Those drops get harder and
harder to notice. In plain words: the first extra money helps a lot, and each
later batch of money helps a little less.

**Now the interesting question.** Compute is roughly $6ND$
({{ch:tf-complexity}}): parameters times tokens, times six. With a fixed budget,
you have a choice. You can spend it on a big model trained briefly. Or you can
spend it on a small model trained for a long time. Which is better?

{{cite:kaplan2020scaling}} said: spend it mostly on parameters. Grow the model
fast and the data slowly.

{{cite:hoffmann2022chinchilla}} said: spend it equally. Double the model, and
double the data.

**They cannot both be right, and the difference is worth a factor of several.**
A 175B model (175 billion parameters) trained on 300B tokens
({{cite:brown2020}}) follows Kaplan's shape. Under Chinchilla's rule, the same
compute buys a ~70B model trained on ~1.4T tokens (about 1.4 trillion). That
model would have been much better. In plain words: the same money could have
bought a smaller model that read about four or five times as much text, and it
would have come out ahead.

The cause of the disagreement is small and specific: **Kaplan used one fixed
learning-rate schedule across runs of different lengths.** (The *learning rate*
is how big a step the model takes each time it updates. A *schedule* changes it
over training, usually lowering it towards the end.)
{{ch:dl-lr-schedules}} says the cosine schedule must reach its minimum exactly at
the end of training. If it does not, the short runs are unfairly punished. That
makes training for longer look worse than it really is. And that makes adding
parameters look like the better investment. Chinchilla tuned the schedule for
each run separately, and the conclusion flipped.

> NOTE: This is {{cite:levy2015}} and {{cite:liu2019roberta}} for the third
> time. A published comparison did not even out a *nuisance variable* (a
> setting nobody meant to study but which still affected the result). The
> conclusion was wrong. The field adopted it for years before anyone redid the
> experiment. The variable is different each time. The mistake is the same.

**And then a third correction.** Chinchilla minimises loss per unit of
*training* compute. But you train a model once and serve it forever. Suppose you
will serve a billion requests. Then a smaller model, trained past the
compute-optimal point, is cheaper overall. This holds even though its training
looked "wasteful". That is why {{cite:touvron2023llama}} trained 7B models on a
trillion tokens. That is a $D/N$ ratio of 140 (140 tokens per parameter), against
Chinchilla's 20.

**The mental model:** a scaling law is a fitted curve, found by experiment, that
predicts loss from compute. It comes with a rule for splitting compute between
model size and data. Here is where it breaks down. The curve is fitted under
certain assumptions: a fixed mix of data, a tuned schedule, and one kind of
architecture. And it says nothing about capability. It only tells you about loss.

## 5. Formal Explanation

### 5.1 The functional form

{{cite:hoffmann2022chinchilla}} fits this formula:

$$
L(N, D) = \underbrace{E}_{\text{irreducible}}
 + \underbrace{\frac{A}{N^{\alpha}}}_{\text{model capacity}}
 + \underbrace{\frac{B}{D^{\beta}}}_{\text{data}}
$$ (eq:chinchilla-form)

Here $N$ is the number of parameters and $D$ is the number of training tokens.
The three terms mean:

- **$E$** is the *entropy* of the text itself. Entropy here means the built-in
  unpredictability of language. This is the *irreducible* term from
  {{eq:pretraining-decomposition}}: the part of the error that no model can
  remove. No model beats it. In plain words: even a perfect reader cannot guess
  the next word of a sentence every time.
- **$A/N^\alpha$** is the cost of limited *capacity*. The model is too small to
  represent all the patterns in the data.
- **$B/D^\beta$** is the cost of limited data. The model has not seen enough
  examples to learn what it could, in principle, represent.

The reported exponents are $\alpha \approx 0.34$ and $\beta \approx 0.28$.
**They are close to each other.** That is exactly why the compute-optimal split
divides compute roughly evenly. That near-equality is the whole result.

### 5.2 Compute-optimal allocation

The budget $C = 6ND$ is fixed. You want to minimise {{eq:chinchilla-form}}.
First, rewrite the data term using
$D = C/(6N)$:

$$
L(N) = E + \frac{A}{N^{\alpha}} + B\left(\frac{6N}{C}\right)^{\beta}
$$ (eq:loss-single-variable)

Now the loss depends on the model size alone. To find the lowest point, set the
slope to zero, $\dd L/\dd N = 0$:

$$
-\frac{\alpha A}{N^{\alpha+1}} + \frac{\beta B\,6^{\beta}N^{\beta-1}}{C^{\beta}} = 0
$$

$$
\implies N^{\alpha+\beta} = \frac{\alpha A\,C^{\beta}}{\beta B\, 6^{\beta}}
\implies N^* \propto C^{\frac{\beta}{\alpha+\beta}}
$$ (eq:n-optimal)

and in the same way, for data,

$$
D^* = \frac{C}{6N^*} \propto C^{\frac{\alpha}{\alpha+\beta}}
$$ (eq:d-optimal)

$\square$

**With $\alpha \approx \beta$, both exponents are $\approx 1/2$.** So parameters
and tokens should each grow as the square root of compute. If you double compute,
you multiply both by $\sqrt{2}$ (about 1.41). That is Chinchilla's headline
finding. In plain words: when your budget grows, grow the model and the data
together, by the same amount.

Using the fitted constants, the ratio found in practice is:

$$
\frac{D^*}{N^*} \approx 20\ \text{tokens per parameter}
$$ (eq:chinchilla-ratio-2)

### 5.3 What Kaplan found instead

{{cite:kaplan2020scaling}} reported $N^* \propto C^{0.73}$ and
$D^* \propto C^{0.27}$. That means parameters grow nearly three times as fast as
data.

The difference comes from the learning-rate schedule. Kaplan used one cosine
schedule length for runs of different durations. So a run that stopped early
stopped at a point where its learning rate had not yet come down. From
{{ch:dl-lr-schedules}}, a model checked in the middle of that decay is clearly
worse than the same model with a schedule tuned to finish right there.

**The effect always pushes the same way.** It punishes runs that use a lot of
data. That makes data look less valuable than it is. And that tilts the split
towards parameters. Chinchilla fitted a separate schedule for each run, each one
ending correctly. The exponents changed from $(0.73, 0.27)$ to roughly
$(0.5, 0.5)$.

An analogy: imagine timing runners, but stopping the long-distance runners before
they get to sprint their final lap. They will look slower than they are. You might
wrongly decide that short races are the better event.

> IMPORTANT: Both papers are careful. Both fit hundreds of models. Both report
> tight confidence intervals. Careful statistics did not protect against a
> *systematic* error in how the experiment was designed — an error that always
> leans the same way. That is why {{sec:14-evaluation}} insists you ask what was
> held fixed *before* you ask how tight the fit is.

### 5.4 The inference-aware correction

Chinchilla optimises the cost of training alone. The total cost over the model's
life also includes *inference*, the cost of running the model to answer users:

$$
C_{\text{total}} = \underbrace{6ND}_{\text{training, once}}
 + \underbrace{2N R}_{\text{inference}}
$$ (eq:lifetime-cost-2)

Here $R$ is the expected number of tokens the model will generate over its whole
life. And $2N$ is the cost of producing one token at inference time
({{ch:tf-complexity}}).

Now minimise {{eq:lifetime-cost-2}} while holding the loss at a target value,
$L(N,D) = L_0$. You get a smaller $N$ and a larger $D$ than {{eq:n-optimal}}
gives. Why? The inference term depends only on $N$, and it grows without limit as
$R$ grows. In plain words: every user request charges you for every parameter, so
the more requests you expect, the more each extra parameter costs you.

**The practical rule:** the more you will serve, the smaller the model should be,
and the longer you should train it. {{sec:8-implementation}} computes where the
balance tips. For realistic serving volumes it lands far past $D/N = 20$. That is
exactly what {{cite:touvron2023llama}} did, at $D/N \approx 140$.

### 5.5 What the laws do not contain

{{eq:chinchilla-form}} has only three kinds of input: $N$, $D$, and the fitted
constants. It does not contain:

- **Data quality.** Every token counts once, whether it is good or bad.
  {{cite:gunasekar2023}} is the direct challenge to this. {{cite:lee2022dedup}}
  shows that duplicated tokens are worth less than unique ones. So even $D$ is not
  well defined until you decide how to *deduplicate* (remove repeated text).
- **Data distribution.** A law fitted on web text does not carry over to a
  different mix of data. The constants belong to one particular mixture.
- **Architecture.** The fit is for one family of models. *Mixture-of-experts*
  models (which only use part of their parameters for each token) break the
  $2N$-per-token identity completely ({{ch:res-moe}}).
- **Capability.** The law predicts loss. Whether a given loss means the model can
  write correct code is a separate and much harder question. That is the subject
  of {{ch:fm-emergence}}.

## 6. Mathematical Foundation

### 6.1 Fitting a power law

A pure power law $L = A C^{-\alpha}$ becomes a straight line when you take logs:

$$
\log L = \log A - \alpha \log C
$$ (eq:log-linear)

So you can run ordinary *least squares* (the standard way to fit a straight line)
on the points $(\log C, \log L)$. The slope you get is $\alpha$.

**The irreducible term breaks this.** With $L = E + AC^{-\alpha}$, the log-log
plot bends towards flat as $L \to E$. Fitting a straight line through the bent
part *underestimates* $\alpha$ (gives a number that is too small). The fix is to
fit all three numbers together using *nonlinear least squares*. Or, if you already
know $E$, you can fit
$\log(L - E)$ against $\log C$, which is a straight line again.

$\square$

**This is the most common practical error in scaling-law work.** It also leans in
a predictable direction. If you include points that are close to the floor in a
straight-line fit, scaling looks worse than it really is. In plain words: near the
floor, progress slows for a reason the straight line does not know about, and the
line blames the slowdown on scaling itself.

### 6.2 The allocation, with a Lagrange multiplier

Minimise {{eq:chinchilla-form}} under the rule $6ND = C$. A *Lagrangian* combines
the thing you minimise with the rule you must obey, using an extra variable
called the Lagrange multiplier. Here it is

$$
\mathcal{J} = E + \frac{A}{N^\alpha} + \frac{B}{D^\beta}
 + \lambda\big(6ND - C\big)
$$ (eq:scaling-lagrangian)

At the best point, the slopes with respect to each variable must be zero
(*stationarity*):

$$
\frac{\partial\mathcal{J}}{\partial N} = -\frac{\alpha A}{N^{\alpha+1}}
 + 6\lambda D = 0,
\qquad
\frac{\partial\mathcal{J}}{\partial D} = -\frac{\beta B}{D^{\beta+1}}
 + 6\lambda N = 0
$$

Divide the first equation by the second. That removes $\lambda$:

$$
\frac{\alpha A / N^{\alpha+1}}{\beta B / D^{\beta+1}} = \frac{D}{N}
\implies
\frac{\alpha A}{N^{\alpha}} = \frac{\beta B}{D^{\beta}}
$$ (eq:balanced-marginals)

$\square$

**At the best point, the two terms are equal once each is weighted by its
exponent.** This is the natural statement in money terms. Keep spending until the
last bit of compute buys the same drop in loss whichever way you spend it, on
parameters or on data. (Economists call this equalising the *marginal* returns.)
With $\alpha\approx\beta$ this reduces to making the two terms themselves equal.
That is why the split comes out balanced.

An analogy: if you have one hour to revise for two exams, you keep moving time to
whichever subject gains you more marks per minute. You stop when both give the
same gain for the next minute.

### 6.3 The inference-aware optimum

Fix a target loss $L_0$. From {{eq:chinchilla-form}}, the $(N,D)$ pairs that
reach it satisfy

$$
\frac{A}{N^{\alpha}} + \frac{B}{D^{\beta}} = L_0 - E \equiv \ell
$$ (eq:iso-loss)

This defines an *iso-loss curve*: every point on it gives the same loss. Now
minimise {{eq:lifetime-cost-2}} along that curve. First solve {{eq:iso-loss}} for
$D$:

$$
D = \left(\frac{B}{\ell - A N^{-\alpha}}\right)^{1/\beta}
$$ (eq:d-of-n)

Then substitute into $C_{\text{total}} = 6ND + 2NR$. That leaves a
minimisation in one variable, $N$. {{sec:8-implementation}} does it with a
computer, because the derivative has no tidy formula.

**The overall result does not depend on the exact constants.** As $R\to\infty$
the $2NR$ term takes over. So the best choice pushes $N$ down to the smallest
value for which {{eq:d-of-n}} still has a solution. That is the point where
$A N^{-\alpha} = \ell$, and no amount of data can reach the target. **There is a
hard floor on model size for a given loss.** The inference-aware optimum sits
just above that floor for models that serve a lot of traffic. In plain words: a
model that is too small can never reach your goal, no matter how much you feed
it, and heavy use pushes you as close to that limit as you can get.

### 6.4 A worked allocation

Take $\alpha = 0.34$, $\beta = 0.28$, and a budget of
$C = 10^{22}$ FLOPs. (A *FLOP* is one floating-point operation, a single
addition or multiplication. This budget is ten thousand billion billion of them.)

From {{eq:n-optimal}}, $N^* \propto C^{\beta/(\alpha+\beta)}
= C^{0.28/0.62} = C^{0.452}$ and $D^*\propto C^{0.548}$.

Now use the Chinchilla ratio directly: $C = 6ND$ with $D = 20N$:

$$
10^{22} = 6N(20N) = 120N^2
\implies N = \sqrt{\frac{10^{22}}{120}} = 9.1\times10^{9}
$$

$$
D = 20N = 1.8\times10^{11}
$$

**The answer: a 9B model trained on 180B tokens.** Compare a Kaplan-style split
at the same budget. It would put roughly three times as much into parameters and
correspondingly less into data. That gives a ~30B model on ~55B tokens.
{{eq:chinchilla-form}} predicts that this model is worse, at exactly the same
cost.

## 7. Internal Mechanics

```mermaid {#fig:scaling-decisions caption="How a compute budget becomes a run plan. The three corrections on the right are applied in order, and each moves the answer toward a smaller model trained on more tokens than the one before it."}
graph TD
  A["compute budget C<br/>(cluster x days)"] --> B["fit L(N,D) on small runs<br/>eq:chinchilla-form"]
  B --> C["compute-optimal split<br/>eq:n-optimal, D/N ~ 20"]
  C --> D["correction 1: inference<br/>expected request volume R"]
  D --> E["correction 2: data<br/>are there enough UNIQUE tokens?"]
  E --> F["correction 3: serving<br/>does N fit the memory budget?"]
  F --> G["final N, D<br/>and the schedule length"]
  style C fill:#fde,stroke:#c69
  style G fill:#dfe,stroke:#5a5
```

**Why fitting needs several small runs, not one.** A single model gives you one
point, and one point has no slope. The method is a *sweep*. You train a grid of
model sizes on a grid of token counts. Every run has a schedule that ends
correctly. Then you fit {{eq:chinchilla-form}} to the surface of results. The
sweep costs a few per cent of the final run. It is what makes the final run
predictable.

**Extrapolation risk.** *Extrapolation* means using the fit outside the range of
data it was fitted on. The fit is reliable inside that range and gets worse
outside it. Extrapolating two orders of magnitude (a factor of 100) beyond the
largest fitted point is standard practice. It is also an act of faith. The whole
story in {{sec:5-formal-explanation}} shows what happens when that faith is
misplaced.

**Where data runs out.** {{eq:d-optimal}} says the number of tokens should grow
with compute. {{ch:fm-datasets}} says unique, high-quality tokens are limited. So
at a large enough budget, the compute-optimal $D$ is bigger than the available
collection of text. At that point you must choose. You can repeat data, accept a
smaller $D$, or generate new data. This is the *data-constrained* regime, covered
in {{sec:15-advanced-concepts}}.

## 8. Implementation

The code below fits the law and gets the exponents back. It also confirms that
the split comes *out of* the fit, rather than being assumed going in.

```python {tier=A name=fitting-scaling-laws}
"""Fit L(N,D) = E + A/N^a + B/D^b and recover the compute-optimal allocation."""
import numpy as np
from scipy.optimize import curve_fit, minimize_scalar

rng = np.random.default_rng(0)

# Ground truth we will try to recover from noisy "measurements".
TRUE = dict(E=1.69, A=406.4, alpha=0.34, B=410.7, beta=0.28)


def loss_true(N, D):
    return (TRUE["E"] + TRUE["A"] / N ** TRUE["alpha"]
            + TRUE["B"] / D ** TRUE["beta"])


# A sweep: a grid of model sizes and token counts, as a real fit would use.
Ns = np.array([3e7, 1e8, 3e8, 1e9, 3e9, 1e10])
Ds = np.array([1e9, 3e9, 1e10, 3e10, 1e11, 3e11])
grid_N, grid_D = np.meshgrid(Ns, Ds, indexing="ij")
obs = loss_true(grid_N, grid_D) * (1 + 0.01 * rng.normal(size=grid_N.shape))

print(f"sweep: {len(Ns)} model sizes x {len(Ds)} token counts "
      f"= {obs.size} runs, 1% observation noise\n")


def model(X, E, A, alpha, B, beta):
    N, D = X
    return E + A / N ** alpha + B / D ** beta


popt, _ = curve_fit(
    model, (grid_N.ravel(), grid_D.ravel()), obs.ravel(),
    p0=[1.0, 100.0, 0.3, 100.0, 0.3],
    bounds=([0, 0, 0.05, 0, 0.05], [10, 1e5, 1.0, 1e5, 1.0]), maxfev=200_000)

names = ["E", "A", "alpha", "B", "beta"]
print(f"{'parameter':>10} {'true':>12} {'recovered':>12} {'error':>10}")
for name, fitted in zip(names, popt):
    truth = TRUE[name]
    print(f"{name:>10} {truth:>12.4f} {fitted:>12.4f} "
          f"{abs(fitted - truth) / truth:>9.1%}")

E_f, A_f, a_f, B_f, b_f = popt

# --- the allocation, from the fitted exponents (eq:n-optimal) ---------------
print(f"\nexponent-implied scaling: N* ~ C^{b_f / (a_f + b_f):.3f}, "
      f"D* ~ C^{a_f / (a_f + b_f):.3f}")
print(f"(Chinchilla reports ~0.5 and ~0.5; Kaplan reported 0.73 and 0.27)")


def optimal_split(C):
    """Minimise the fitted loss along the C = 6ND constraint."""
    def nl(log_n):
        N = np.exp(log_n)
        D = C / (6 * N)
        return E_f + A_f / N ** a_f + B_f / D ** b_f
    r = minimize_scalar(nl, bounds=(np.log(1e6), np.log(1e13)), method="bounded")
    N = float(np.exp(r.x))
    return N, C / (6 * N), float(r.fun)


print(f"\n{'budget C':>12} {'N*':>12} {'D*':>14} {'D*/N*':>8} {'loss':>8}")
for C in (1e19, 1e20, 1e21, 1e22, 1e23, 1e24):
    N, D, L = optimal_split(C)
    print(f"{C:>12.0e} {N / 1e9:>11.2f}B {D / 1e9:>13.0f}B {D / N:>8.1f} "
          f"{L:>8.4f}")

print(f"""
Nothing here assumed a ratio: the sweep was fitted and the allocation fell out
of the exponents. Two things to read off.

First, both scaling exponents are near 1/2 ({b_f / (a_f + b_f):.2f} and """
      f"""{a_f / (a_f + b_f):.2f}), which is Chinchilla's headline — parameters
and tokens grow together, not parameters three times faster.

Second, D*/N* is NOT constant. It drifts upward with budget, because alpha and
beta are close but not equal: D*/N* scales as C^{(a_f - b_f) / (a_f + b_f):.3f}.
The famous "20 tokens per parameter" is the value at the scale Chinchilla
itself was trained at, not a law. Quoting it at a budget three orders of
magnitude away is an extrapolation, and this column is what it extrapolates
to.""")

# --- the fitting trap of section 6.1 ---------------------------------------
# Hold D fixed and vary N, so the exponent being recovered is alpha itself.
D_fixed = 3e11
N_sweep = np.array([1e8, 3e8, 1e9, 3e9, 1e10, 3e10, 1e11])
L_sweep = loss_true(N_sweep, D_fixed)

# Wrong: regress log L on log N, ignoring the irreducible floor.
naive_slope, _ = np.polyfit(np.log(N_sweep), np.log(L_sweep), 1)

# Right: subtract the floor first, then the relationship is a true power law.
floor = E_f + B_f / D_fixed ** b_f          # everything not attributable to N
corrected_slope, _ = np.polyfit(np.log(N_sweep), np.log(L_sweep - floor), 1)

print(f"\nrecovering alpha (true value {TRUE['alpha']:.3f}) at fixed D:")
print(f"  naive     log L      vs log N : {-naive_slope:.4f}  "
      f"({-naive_slope / TRUE['alpha'] - 1:+.0%} error)")
print(f"  corrected log(L-floor) vs log N: {-corrected_slope:.4f}  "
      f"({-corrected_slope / TRUE['alpha'] - 1:+.0%} error)")
print("The naive fit is badly biased DOWNWARD, because most of L is a floor "
      "that does not respond to N at all. Subtract the floor first.")
```

Now the correction that changes the answer in practice:

```python {tier=A name=inference-aware-scaling}
"""Training compute is paid once; inference is paid forever. Where is the optimum?"""
import numpy as np
from scipy.optimize import minimize_scalar

E, A, ALPHA, B, BETA = 1.69, 406.4, 0.34, 410.7, 0.28


def loss(N, D):
    return E + A / N ** ALPHA + B / D ** BETA


def tokens_for_loss(N, target):
    """Invert eq:chinchilla-form for D — equation (eq:d-of-n)."""
    residual = target - E - A / N ** ALPHA
    if residual <= 0:
        return np.inf              # this N cannot reach the target at any D
    return (B / residual) ** (1 / BETA)


TARGET_LOSS = 2.10

# The hard floor from section 6.3: the smallest N that can reach the target.
n_floor = (A / (TARGET_LOSS - E)) ** (1 / ALPHA)
print(f"target loss {TARGET_LOSS}")
print(f"model-size floor (no D suffices below this): {n_floor / 1e9:.2f}B\n")

print(f"{'serving R (tokens)':>20} {'N*':>10} {'D*':>12} {'D*/N*':>8} "
      f"{'train FLOPs':>13} {'infer FLOPs':>13}")
for R in (0, 1e11, 1e12, 1e13, 1e14, 1e15):
    def total_cost(log_n):
        N = np.exp(log_n)
        D = tokens_for_loss(N, TARGET_LOSS)
        if not np.isfinite(D):
            return 1e30
        return 6 * N * D + 2 * N * R

    res = minimize_scalar(total_cost,
                          bounds=(np.log(n_floor * 1.001), np.log(1e12)),
                          method="bounded")
    N = float(np.exp(res.x))
    D = tokens_for_loss(N, TARGET_LOSS)
    print(f"{R:>20.0e} {N / 1e9:>9.2f}B {D / 1e9:>11.0f}B {D / N:>8.0f} "
          f"{6 * N * D:>13.2e} {2 * N * R:>13.2e}")

print("""
At R = 0 the answer is the compute-optimal one: minimise training cost alone.
As serving volume grows the optimum slides toward a SMALLER model trained on
MORE tokens, because the inference term scales with N and not with D. By
R = 10^14 generated tokens the ratio is far past Chinchilla's 20 — which is the
regime real deployments are in, and the argument LLaMA acted on.

Note the floor: no amount of data reaches the target below a certain model
size, so the optimum approaches that floor from above and stops.""")
```

## 9. Practical Example

A team has a fixed cluster of computers for six weeks. They must commit to a
model size. They also know, roughly, that the model will serve about 50 million
requests a month for two years. Those two facts decide the answer together.
Neither one decides it alone.

```python {tier=A name=run-budget-decision}
"""Turning a cluster booking and a traffic forecast into N and D."""
import numpy as np
from scipy.optimize import minimize_scalar

DEVICES, DEVICE_FLOPS, MFU = 512, 1e15, 0.45
WEEKS = 6
REQUESTS_PER_MONTH = 50e6
TOKENS_PER_REQUEST = 600           # prompt + completion
MONTHS_DEPLOYED = 24
UNIQUE_TOKENS = 1.5e12             # from the corpus audit, ch:fm-datasets

E, A, ALPHA, B, BETA = 1.69, 406.4, 0.34, 410.7, 0.28

C_train = DEVICES * DEVICE_FLOPS * MFU * WEEKS * 7 * 86_400
R = REQUESTS_PER_MONTH * TOKENS_PER_REQUEST * MONTHS_DEPLOYED

print(f"training budget : {C_train:.3e} FLOPs ({WEEKS} weeks x {DEVICES} devices)")
print(f"serving forecast: {R:.3e} tokens over {MONTHS_DEPLOYED} months")
print(f"unique tokens   : {UNIQUE_TOKENS:.2e} available\n")


def loss(N, D):
    return E + A / N ** ALPHA + B / D ** BETA


def solve(C, cap_D=None):
    """Best (N, D) on the C = 6ND constraint, optionally capping D."""
    def objective(log_n):
        N = np.exp(log_n)
        D = C / (6 * N)
        if cap_D is not None and D > cap_D:
            return 1e30                      # infeasible: not enough tokens
        return loss(N, D)
    lo = np.log(C / (6 * cap_D)) if cap_D else np.log(1e7)
    r = minimize_scalar(objective, bounds=(lo, np.log(1e12)), method="bounded")
    N = float(np.exp(r.x))
    return N, C / (6 * N)


# --- allocation 1: minimise training loss alone (compute-optimal) -----------
n_co, d_co = solve(C_train)

# --- allocation 2: minimise LIFETIME FLOPs at the loss the first achieves ---
# This is eq:lifetime-cost-2 with a target loss, and it is the honest
# comparison: same quality, different total cost.
target = loss(n_co, d_co)
n_floor = (A / (target - E)) ** (1 / ALPHA)


def tokens_for_loss(N, L0):
    residual = L0 - E - A / N ** ALPHA
    return np.inf if residual <= 0 else (B / residual) ** (1 / BETA)


def lifetime(log_n):
    N = np.exp(log_n)
    D = tokens_for_loss(N, target)
    return 1e30 if not np.isfinite(D) else 6 * N * D + 2 * N * R


r = minimize_scalar(lifetime, bounds=(np.log(n_floor * 1.001), np.log(1e12)),
                    method="bounded")
n_ia = float(np.exp(r.x))
d_ia = tokens_for_loss(n_ia, target)

print(f"both allocations reach loss {target:.4f}; model-size floor for that "
      f"loss is {n_floor / 1e9:.2f}B\n")
print(f"{'allocation':<20} {'N':>9} {'D':>11} {'D/N':>7} "
      f"{'train FLOPs':>12} {'infer FLOPs':>12} {'lifetime':>12}")
for label, N, D in [("compute-optimal", n_co, d_co),
                    ("inference-aware", n_ia, d_ia)]:
    tr, inf = 6 * N * D, 2 * N * R
    print(f"{label:<20} {N / 1e9:>8.2f}B {D / 1e9:>10.0f}B {D / N:>7.0f} "
          f"{tr:>12.2e} {inf:>12.2e} {tr + inf:>12.2e}")

saving = (6 * n_co * d_co + 2 * n_co * R) - (6 * n_ia * d_ia + 2 * n_ia * R)
base = 6 * n_co * d_co + 2 * n_co * R
print(f"\nlifetime saving from the inference-aware choice: {saving:.2e} FLOPs "
      f"({saving / base:.1%})")
print(f"inference is {2 * n_co * R / base:.1%} of lifetime cost at this traffic "
      f"— which is why the correction is small HERE.")

# When does the correction actually matter? Sweep the traffic forecast.
print(f"\n{'requests/month':>16} {'infer share':>12} {'N*':>9} {'D*/N*':>7} "
      f"{'saving':>8}")
for rpm in (5e6, 5e7, 5e8, 5e9, 5e10):
    R_i = rpm * TOKENS_PER_REQUEST * MONTHS_DEPLOYED

    def lifetime_i(log_n):
        N = np.exp(log_n)
        D = tokens_for_loss(N, target)
        return 1e30 if not np.isfinite(D) else 6 * N * D + 2 * N * R_i

    ri = minimize_scalar(lifetime_i, bounds=(np.log(n_floor * 1.001), np.log(1e12)),
                         method="bounded")
    N_i = float(np.exp(ri.x))
    D_i = tokens_for_loss(N_i, target)
    base_i = 6 * n_co * d_co + 2 * n_co * R_i
    save_i = base_i - (6 * N_i * D_i + 2 * N_i * R_i)
    print(f"{rpm:>16.0e} {2 * n_co * R_i / base_i:>11.1%} {N_i / 1e9:>8.1f}B "
          f"{D_i / N_i:>7.0f} {save_i / base_i:>7.1%}")

print("\nThe correction is worth having only once inference is a material "
      "share of lifetime cost. Below that it is a rounding error, and above it "
      "it dominates — which is why LLaMA's regime and a research run's regime "
      "give genuinely different answers.")

# --- correction 2 from fig:scaling-decisions: is there enough unique data? --
print()
for label, D in [("compute-optimal", d_co), ("inference-aware", d_ia)]:
    epochs = D / UNIQUE_TOKENS
    verdict = ("fits in unique data" if epochs <= 1
               else f"needs {epochs:.1f} epochs of repetition")
    print(f"{label:<20} D = {D / 1e12:>6.2f}T -> {verdict}")

n_cap, d_cap = solve(C_train, cap_D=UNIQUE_TOKENS)
print(f"\nre-solved with D capped at the unique-token supply:")
print(f"  N = {n_cap / 1e9:.2f}B, D = {d_cap / 1e12:.2f}T, "
      f"loss = {loss(n_cap, d_cap):.4f} "
      f"(vs {target:.4f} uncapped — a penalty of "
      f"{loss(n_cap, d_cap) - target:+.4f})")

print("""
Three inputs decided this and only one is a fact about machine learning: the
compute budget, the traffic forecast, and the size of the deduplicated corpus.

Note which one actually bound here. At this traffic level the inference-aware
correction moved N by under 10%, while the data cap forced a 2.4x change in
model size and cost real loss. The chapter's headline correction was the least
important of the three for THIS deployment — and the only way to know that was
to compute all three.""")
```

> PRODUCTION TIP: Check the data before you commit. The most common way this
> planning fails is this: you choose a $D$ that your collection of text cannot
> supply, and you find out a week in. Then you either repeat data without
> planning to, or cut the run short. Both break the schedule that
> {{ch:fm-pretraining}} said must be fixed in advance.

## 10. Production Considerations

**Fit your own law before a large run.** The published constants come from
someone else's data mix and architecture. A sweep costing a few per cent of the
final run gives you constants that fit your own setup. The sweep is also the only
way to catch a problem in your pipeline before it becomes expensive.

**End every sweep run's schedule correctly.** This is the exact error that made
{{cite:kaplan2020scaling}} wrong, and it is easy to repeat. If all the runs in a
sweep share one schedule length, the exponents come out biased.

**Write down the data mix next to the law.** A fitted law only holds for the data
mix it was fitted on. If you change the mix, fit again.

**The token budget must pass the data audit.** {{ch:fm-datasets}} shows how to
measure how many usable tokens your data really yields. That measurement decides
whether $D^*$ can be reached with unique tokens. Plan any repeated passes over the
data (*epochs*) on purpose, rather than discovering them by accident.

**Report the extrapolation range.** When you quote a predicted loss, say what
range the fit covers and how far beyond it you are predicting. A prediction two
orders of magnitude out is a different kind of claim from one inside the range
(an *interpolation*).

**What to watch during the run:** the actual loss against the predicted curve. If
they drift apart and stay apart, that tells you something, usually that there is
a data problem. And you learn it early enough to act.

## 11. Common Mistakes

**Beginners:**

*Fitting a straight line through the bend.* As {{sec:6-mathematical-foundation}}
showed, with an irreducible term the log-log plot is not straight. Including
points close to the floor makes the exponent come out too small.

*Using Chinchilla's constants on a different setup.* The exponents roughly carry
over. The constants $A$, $B$, $E$ do not.

*Treating $D/N = 20$ as a law of nature.* It is the compute-optimal ratio for one
fitted setup. It is the wrong target for any model that will be served at high
volume.

**Experienced practitioners:**

*Optimising training cost when inference cost is the bigger one.*
{{eq:lifetime-cost-2}} is the goal you should plan a deployed model against. For
realistic $R$ it moves the answer a long way.

*Sharing one learning-rate schedule across a sweep.* This is the Kaplan error.
Every run needs a schedule that ends correctly at its own length.

*Assuming all tokens are interchangeable.* {{cite:lee2022dedup}} shows that
duplicated tokens contribute less. So a $D$ measured before deduplication makes
the real budget look bigger than it is.

*Predicting capability from loss.* The law predicts loss.
{{ch:fm-emergence}} explains why the step from loss to capability is not simple.
{{cite:schaeffer2023}} explains why that step can look sudden even when it is not.

## 12. Failure Modes

**Biased exponents from a badly designed sweep.** *Symptom:* a split that
disagrees with published ratios by a large factor. *Cause:* usually schedules
that did not end correctly, sometimes a straight line fitted through the bend.
*Detection:* refit a subset using schedules that end correctly, and compare.

**Extrapolation failure.** The fit predicts a loss that the large run does not
reach. *Symptom:* the actual loss pulls away from the prediction and stays away.
*Detection:* plot the prediction and the actual loss on the same chart from step
one.

**Running out of data mid-run.** $D^*$ is bigger than the collection of unique
text, and the pipeline starts repeating data without anyone deciding to.
*Detection:* the sampler position from {{ch:fm-pretraining}} (which records how
far through the data you are), plus an explicit counter of epochs.

**Optimising the wrong goal.** You end up with a compute-optimal model that is too
expensive to serve. *Symptom:* a model that trained beautifully but cannot be
deployed within the speed or cost limits. *This is a planning failure, and
{{eq:lifetime-cost-2}} prevents it completely.*

**A data-mix change that breaks the law.** Someone improves the text collection
halfway through the project, and the fitted constants no longer apply.
*Symptom:* after the data change, predictions are off in one direction every
time.

**Believing a tight confidence interval means a correct answer.** Kaplan and
Chinchilla both reported tight intervals, and they reached different conclusions.
The interval measures how much the points scatter around the fit. It does not
measure whether the experiment was designed correctly. In plain words: a tight
grouping of arrows tells you the archer is steady, not that they are aiming at
the right target.

## 13. Alternatives

{#tbl:scaling-approaches caption="Ways to decide model size and token count. The first is what most teams actually do; the last two are what the chapter argues for, in that order."}

| Method | Inputs | Cost | Fails when |
|---|---|---|---|
| Copy a published config | none | free | your mixture or goal differs |
| Published exponents + your budget | $C$ | free | constants do not transfer |
| Fit your own law on a sweep | sweep runs | ~2–5% of the run | extrapolating too far |
| Fit + inference-aware objective | sweep, traffic forecast | same sweep | the forecast is wrong |
| Empirical search at target scale | many large runs | prohibitive | always, at frontier scale |

**What differs, and what is cheaper.** The first four methods all estimate the
same underlying surface, each more accurately than the last. The last method
actually measures that surface, and nobody can afford it. That is why the whole
field runs on extrapolation. It is worth pausing on this. It means the main
planning tool of an industry worth many billions of dollars is a fitted curve,
used outside the range it was fitted on.

**Mixture-of-experts changes the question rather than answering it.** Scaling
laws for mixture-of-experts models have different exponents and a different cost
formula. That is because the *active* parameters (those used for each token) and
the *total* parameters are no longer the same number ({{ch:res-moe}}).

## 14. Evaluation

**Is the fit sound?**

1. **Held-out runs.** Fit on some of the sweep, predict the rest, and report the
   error. A fit that has never been tested on data it did not see is a
   description, not a prediction.
2. **Residual structure.** The *residuals* are the gaps between the fit and the
   real points. They should look random. If they curve in a pattern against
   $\log C$, the formula is wrong for your range.
3. **Schedule audit.** Check that every sweep run's schedule ended at the end of
   that run. This is the Kaplan check.
4. **Sensitivity.** Refit with the largest points removed, and see whether the
   exponents move. If they do, the extrapolation is fragile.

**Is the split right?** It is right for a chosen goal, and the goal is a choice.
Compute-optimal is right if training is the only cost. For any model that will be
served, {{eq:lifetime-cost-2}} is the goal, and the traffic forecast is an input.
So the evaluation question becomes "can the forecast be defended?" That is a
product question, not a machine-learning one.

**And the question to always ask.** Before you believe any scaling comparison,
ask: what was held fixed? For Kaplan versus Chinchilla the answer was the
learning-rate schedule, and it flipped the conclusion.

## 15. Advanced Concepts

**Data-constrained scaling.** {{maturity:EMERGING}} Sometimes unique tokens run
out before compute does. Then repeating data hurts only a little for a few epochs,
and then hurts sharply. This links directly to {{ch:fm-datasets}}'s result on
deduplication. More and more large runs now sit in this regime.

**Scaling laws for downstream tasks.** {{maturity:RESEARCH FRONTIER}} This means
predicting scores on *benchmarks* (standard test sets of tasks) rather than loss.
It is much less reliable. The debate between {{cite:wei2022emergent}} and
{{cite:schaeffer2023}} is partly about whether it is possible at all.

**Mixture-of-experts scaling.** {{maturity:EMERGING}} Total and active parameters
grow differently. So both the loss surface and the $6ND$ identity change shape
({{ch:res-moe}}).

**Learning-rate and batch-size scaling.** {{maturity:ESTABLISHED}} The best
learning rate and *batch size* (how many examples the model sees per update)
themselves depend on scale. Getting them wrong biases a sweep. That is exactly how
the Kaplan/Chinchilla disagreement came about.

**Quality-adjusted token counts.** {{maturity:RESEARCH FRONTIER}} The idea is to
define an *effective* $D$ that weights each token by its quality or novelty. That
would give {{eq:chinchilla-form}} the term it is missing. Nobody yet has a
definition that both works and can be measured before training.

## 16. Connection to Previous Chapters

**Looking back.** {{ch:tf-complexity}}'s $C = 6ND$ is the rule that every
optimisation in this chapter must obey. Its $2N$-per-token inference cost is the
second term of {{eq:lifetime-cost-2}}. {{ch:fm-pretraining}} insisted that the
token budget be fixed in advance, which is what makes this chapter necessary. Its
warning about ending the schedule correctly describes the very error that made
{{cite:kaplan2020scaling}} wrong. {{ch:fm-datasets}} decides whether $D^*$ can be
reached, and shows that tokens are not interchangeable.
{{ch:math-optimization}} supplies the Lagrangian in
{{eq:scaling-lagrangian}}. {{eq:pretraining-decomposition}} from
{{ch:fm-what-they-are}} is the irreducible term $E$.

**Looking ahead.** {{ch:fm-emergence}} asks what the loss predicted here means in
terms of capability. That is where the laws stop being useful.
{{ch:res-scaling}} returns to scaling with the research frontier's current
questions. {{part:15}} shrinks the inference term of {{eq:lifetime-cost-2}} using
*quantisation* (storing numbers with fewer bits), which moves the optimum again.
{{part:23}} builds the serving systems whose cost this chapter's second term
estimates.

## 17. Exercises

**Beginner**

1. A model has loss 2.5 and the irreducible term is 1.7. What fraction of the
   remaining loss could, in principle, be removed?
2. Using $C = 6ND$ and $D = 20N$, find $N$ for $C = 10^{23}$.
3. Why does a scaling law show up as a straight line on log-log axes?

**Intermediate**

4. Derive {{eq:n-optimal}} from {{eq:loss-single-variable}}. Show every step.
5. With $\alpha = 0.34$, $\beta = 0.28$, compute the exponents in
   {{eq:n-optimal}} and {{eq:d-optimal}}. Compare them with Kaplan's
   $(0.73, 0.27)$.
6. Explain why sharing one learning-rate schedule across a sweep tilts the split
   towards parameters rather than data.

**Advanced**

7. Derive {{eq:balanced-marginals}}. Give its meaning in money terms in one
   sentence.
8. Show that as $R\to\infty$ in {{eq:lifetime-cost-2}}, the best $N$ approaches
   the floor $(A/\ell)^{1/\alpha}$. Explain what that floor means.
9. {{eq:chinchilla-form}} has no data-quality term. Propose one. Say how you
   would measure it before training, and explain why that is hard.

**Implementation**

10. Extend `fitting-scaling-laws` with a held-out test: fit on the four smallest
    model sizes and predict the largest. Report the prediction error and comment
    on the risk of extrapolation.
11. Reproduce the Kaplan bias. Simulate a sweep where all runs share one schedule
    length, and punish the runs whose learning rate had not fully decayed. Refit,
    and show the exponents move towards Kaplan's.
12. Add the data limit to `run-budget-decision`. Cap $D$ at the number of unique
    tokens and optimise again. Report how much loss the cap costs you.
13. Implement quality-weighted tokens: an effective $D$ that discounts duplicates
    by the factor from {{eq:duplication-reweighting}}. Show how the best split
    shifts.

**Reasoning**

14. Kaplan and Chinchilla both reported tight confidence intervals, yet reached
    different conclusions. Explain how. Say what this means for how you read
    error bars.
15. A colleague suggests copying a frontier lab's published model setup. Give the
    strongest argument for it and the strongest against it.

## 18. Interview Questions

**Beginner**

1. What is a scaling law, and what does it predict?
2. What is the Chinchilla ratio?
3. Why does loss have a part that can never be removed?

**Intermediate**

4. Derive the compute-optimal split from $C = 6ND$.
5. What did Chinchilla change compared with Kaplan, and why did the answer change?
6. Why do production models often train past the compute-optimal point?

**Senior**

7. You have a cluster for six weeks. Walk through how you would choose $N$ and $D$.
8. When would you fit your own scaling law instead of using published exponents?
9. What do scaling laws not tell you, and what do you do about that?

**Systems**

10. Design the sweep that would let you plan a large run. How many runs, at what
    sizes? What would you check before trusting the fit?
11. How do you track a long run against its predicted loss curve? What would make
    you stop it?

## 19. Research Questions

**What is the right data-quality term?** {{eq:chinchilla-form}} treats every
token as equal. {{cite:lee2022dedup}} shows duplicates are worth less.
{{cite:gunasekar2023}} suggests careful selection of data (*curation*) is worth a
great deal. Propose a definition of an "effective token", fit the law with it,
and see whether the constants carry over better between data mixes. That would be
the test that it is the right term.

**How far can a fit be trusted?** Every frontier run extrapolates far beyond its
sweep. Put numbers on it. Fit on one range, predict beyond it, and describe how
the prediction error grows with the distance you extrapolate. You can measure
this at small scale. It would put a number on what is now an act of faith.

**Exactly where does repeated data stop helping?** The data-constrained regime is
becoming the normal one. Measure the loss penalty as a function of the number of
epochs. Do it separately for high-quality and low-quality sources, and connect it
to {{eq:duplication-reweighting}}.

**Do the best splits for loss and for capability match?** The laws optimise loss.
Suppose a different $(N, D)$ split, at the same compute, gave the same loss but
better ability on real tasks. Then the whole planning framework would be
optimising the wrong thing. Nobody has looked at this carefully.

## 20. Chapter Summary

Scaling laws describe loss as a function of parameters and tokens
{{eq:chinchilla-form}}. The formula has three parts: an irreducible term $E$
equal to the entropy of the text (the unpredictability no model can remove),
plus a capacity term $A/N^\alpha$ and a data term $B/D^\beta$. The key finding
is that this fit works remarkably well over many orders of magnitude. That lets
you predict the result of a big run from cheap small runs.

**The split follows from the exponents.** Minimising
{{eq:chinchilla-form}} under the rule $C = 6ND$ gives
$N^*\propto C^{\beta/(\alpha+\beta)}$ and $D^*\propto C^{\alpha/(\alpha+\beta)}$
{{eq:n-optimal}}. Because $\alpha\approx\beta$, both exponents are near
$1/2$. So parameters and tokens grow together, at roughly 20 tokens per
parameter.

**The field got this wrong for two years, and the cause was one nuisance
variable.** {{cite:kaplan2020scaling}} shared a learning-rate schedule across
runs of different lengths. That punished the runs with lots of data and tilted
the split towards parameters, giving $(0.73, 0.27)$ instead of
$(0.5, 0.5)$. Both papers fitted hundreds of models and reported tight
intervals. **Careful statistics did not protect against a design error.** This is
the third time this book has met that pattern.

**Compute-optimal is not deployment-optimal.** {{eq:lifetime-cost-2}} adds the
inference term $2NR$. It depends only on $N$ and grows with how much the model is
used. Minimising it pushes the best choice towards smaller models trained on more
tokens. It approaches a hard floor $(A/\ell)^{1/\alpha}$: below that size, no
amount of data reaches the target loss. For realistic volumes the best point sits
far past $D/N = 20$. That is what {{cite:touvron2023llama}} acted on at $D/N \approx
140$. And the deciding input is a forecast of traffic, not a fact about machine
learning.

**The laws leave out data quality completely.** Every token counts once in
{{eq:chinchilla-form}}. Yet {{cite:lee2022dedup}} shows duplicates are worth
less, and {{cite:gunasekar2023}} suggests that careful curation can beat the
curve at a fixed size. And the laws predict *loss*, not capability. The step from
one to the other is the subject of {{ch:fm-emergence}}. It is much less settled
than the smoothness of these curves suggests.

## 21. Further Reading

{{cite:hoffmann2022chinchilla}} is the paper to read, and §3 holds the argument.
It uses three different ways of estimating the answer, and all three agree. That
is what makes it convincing. A single method could be set up wrongly. Three that
agree are much harder to dismiss. Read the IsoFLOP analysis in §3.1 carefully. (An
*IsoFLOP* curve compares models that all used the same compute.) It is the
clearest presentation of the splitting problem anywhere in the literature.

Read {{cite:kaplan2020scaling}} *after* Chinchilla, as a case study. It is
careful, thorough, and wrong in a way you cannot see unless you know where to
look. Read §3 asking what was held fixed across the runs. Notice how little in
the paper's presentation would warn a reader about the problem.

{{cite:touvron2023llama}}'s §1 states the inference-aware argument in one
paragraph. It is the clearest short version of what {{eq:lifetime-cost-2}} means
in practice.

Read {{cite:gunasekar2023}} for the missing data-quality term. It is the most
direct published challenge to the idea that {{eq:chinchilla-form}} is complete.
Read it with its *contamination* caveats in mind (the worry that test questions
leaked into the training data), not as a settled result.

**Where to go next:** {{ch:fm-emergence}} takes the loss these laws predict so
well and asks the question they cannot answer: what can the model actually
*do*, and does that ability arrive smoothly or suddenly?
