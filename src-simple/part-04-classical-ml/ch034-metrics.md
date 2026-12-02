---
id: ml-metrics
number: 34
part: IV
tier: focused
status: reviewed
requires: [ml-logistic, ml-linear-regression, ds-leakage, math-inference]
provides: [bias-variance-decomposition, confusion-matrix, precision-recall,
           roc-auc, pr-auc, calibration-metrics, learning-curve,
           cross-validation-model-selection, regression-metrics]
citations: [pedregosa2011, breiman2001cultures]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Derive the bias-variance-noise decomposition. Say what each of the three
   terms means.
2. Look at a learning curve and tell whether a model is underfitting or
   overfitting.
3. Pick a classification metric based on what different mistakes cost in your
   problem.
4. Explain when ROC-AUC gives a misleading picture, and why PR-AUC is the better
   choice when one class is rare.
5. Measure calibration. Explain why it is a separate property from
   discrimination (how well a model tells classes apart).
6. Pick a regression metric and say what each one is robust to, meaning which
   kinds of error it shrugs off.
7. Design a way of choosing between models that does not leak information.
8. Explain why you may use the test set exactly once.

## 2. Why This Matters

This chapter is the hinge of Part IV. It is the chapter that makes the rest of
the part easy to follow.

**The bias-variance decomposition is the frame that organises everything.**
Every algorithm after this chapter answers one question. How do you build a
model complex enough to capture the real pattern, but not so complex that it
also captures the noise? Bagging ({{ch:ml-forests}}) attacks variance. Boosting
({{ch:ml-boosting}}) attacks bias. Regularisation trades one for the other.
Pruning ({{ch:ml-trees}}) picks a point on the curve between them. Without the
decomposition these look like nine unrelated tricks. With it, they are four
answers to one question.

**Choosing a metric is choosing what the model aims for.** A metric is not just
a score you write in a report. It picks the hyperparameters (the settings you
choose before training). It decides which model ships. It decides what the
system does in the cases that matter. Here is a sharp example. Suppose only 1%
of your cases are positive. If you optimise accuracy, you get a model that
answers "no" every single time and scores 99%. In plain words: a model that
never finds anything looks almost perfect. The metric is your written
description of what you want. A wrong metric is a wrong description.

**Almost every way of choosing a model leaks.** "Leaking" means information
from the data you test on sneaks into the choices you make. {{ch:ds-leakage}}
covered leakage through features. This chapter covers leakage through *repeated
evaluation*, which is harder to spot and at least as common. If you check a test
set a hundred times and keep tweaking, you have trained on it. A test set looked
at a hundred times is a training set.

## 3. Prerequisites

You need {{ch:ml-logistic}} for probability predictions and thresholds (the
cut-off where a probability becomes a "yes"). You need
{{ch:ml-linear-regression}} for the regularisation path. You need
{{ch:ds-leakage}} for how to design validation. And you need
{{ch:math-inference}} for sampling variability, standard errors, and the
multiple-comparisons problem. Choosing a model turns out to be that same
multiple-comparisons problem in disguise.

## 4. Intuitive Explanation

### 4.1 Three sources of error

Imagine this. You refit your model many times, each time on a different sample
drawn from the same population. Each time, you watch what it predicts for one
particular input.

**Bias** — the average prediction is wrong. The model is too rigid to represent
the truth. If you fit a straight line to a curve, you get the same wrong answer
on every sample. Think of a bathroom scale that always reads two kilos heavy.

**Variance** — the predictions scatter. The model is flexible enough to chase
the noise, so each sample gives a different answer. Their average may be fine,
but any single one is not. Think of a scale that is right on average but jumps
around each time you step on it.

**Noise** — the target is not fully decided by the features. Two people with
identical features can still have different outcomes. No model can remove this.
Any model that seems to have removed it has simply memorised the sample.

```text
       low variance          high variance
      ┌─────────────┐      ┌─────────────┐
 low  │    ◎ ● ●    │      │  ●   ◎   ●  │
 bias │     ●●●     │      │   ●     ●   │      ◎ = truth
      │             │      │      ●      │      ● = prediction
      └─────────────┘      └─────────────┘        from one sample
      ┌─────────────┐      ┌─────────────┐
 high │  ◎          │      │ ◎    ●      │
 bias │      ●●●    │      │     ●   ●   │
      │       ●●    │      │   ●    ●    │
      └─────────────┘      └─────────────┘
       underfitting          overfitting
```

Here is the trade. Making a model more complex pushes bias and variance in
opposite directions: bias goes down, variance goes up. So the total error has a
lowest point somewhere in the middle. Finding that point is what *model
selection* means.

> NOTE: "Trade-off" is not quite the right word for modern deep networks. They
> sit far to the right of the classical lowest point, and they get *better*
> rather than worse as they grow. This is called double descent, and it is
> touched on in {{sec:5-formal-explanation}}. For every model in Part IV,
> though, the classical picture holds and the U-shape is real.

### 4.2 The learning curve tells you which one you have

A *learning curve* is a plot of training error and validation error against the
size of the training set.

```text
 error │╲                          error │╲
       │ ╲___________ validation         │ ╲_________ validation
       │ ╱‾‾‾‾‾‾‾‾‾‾‾ training           │            ← large gap
       │╱                                │  __________ training
       └─────────────── N                └─────────────── N
        HIGH BIAS: curves meet            HIGH VARIANCE: gap persists
        at a high error. More data        More data narrows the gap.
        will not help. Add capacity.      Add data or regularise.
```

This one plot answers the question people most often get wrong: *would more
data help?* If the two curves have come together, the answer is no. The model
has hit the ceiling of what it can represent, and collecting another million
rows is wasted money. If a gap between the curves stays open, the answer is yes.

In plain words: curves that meet high up mean "the model is too simple";
curves with a gap mean "the model needs more examples".

### 4.3 Metrics answer different questions

For a classifier there is no single number that tells the whole story. A
*confusion matrix* has four cells: true positives, false positives, true
negatives and false negatives. Every metric is a different summary of those
four cells, and each one throws away different information.

{#tbl:metric-choice caption="Which classification metric answers which question. Choose from the cost structure, not from convention."}

| Question | Metric |
|---|---|
| Of those I flagged, how many were right? | precision |
| Of those that exist, how many did I find? | recall |
| One number balancing both? | $F_1$ |
| How well do I rank, at any threshold? | ROC-AUC |
| …when positives are rare? | PR-AUC |
| Do my probabilities mean anything? | calibration, Brier score |
| What will this cost? | expected cost |

The last row is usually the honest one. It is also the one nobody computes.

## 5. Formal Explanation

### 5.1 The decomposition

Take squared error at one fixed input $\vec{x}_0$. Write the true target as
noise added to a true function, with $y = f(\vec{x}_0) +
\epsilon$, $\E[\epsilon] = 0$, $\Var[\epsilon] = \sigma^{2}$, and $\hat{f}$
fitted on a random training set. In words: the noise averages to zero, it has a
fixed spread, and the model is whatever you get from one random training set.
Then:

$$
\E\big[(y - \hat{f}(\vec{x}_0))^{2}\big]
 = \underbrace{\big(\E[\hat{f}(\vec{x}_0)] - f(\vec{x}_0)\big)^{2}}_{\text{bias}^{2}}
 + \underbrace{\Var\big[\hat{f}(\vec{x}_0)\big]}_{\text{variance}}
 + \underbrace{\sigma^{2}}_{\text{noise}}
$$ (eq:bias-variance)

The expectation (the average) here is taken over many possible training sets,
not over test points. That is why you cannot compute the decomposition from a
single fit. You have to estimate it by resampling — fitting again and again on
fresh samples ({{sec:7-implementation}}).

The noise term is *irreducible*: nothing can remove it. It sets a floor on how
good any model can be. If your validation error comes out below that floor, you
have leakage, not skill.

> IMPORTANT: {{eq:bias-variance}} is exact for squared error. It does *not*
> split so cleanly for 0-1 loss (counting right or wrong) or for cross-entropy.
> Similar decompositions exist, but there bias and variance can interact instead
> of simply adding up. With 0-1 loss, variance can even *reduce* error. This
> happens when the average prediction is on the wrong side of the decision
> boundary, so a bit of scatter sometimes lands on the right side. The intuition
> carries over; the algebra does not.

### 5.2 Classification metrics

From the confusion matrix:

$$
\text{precision} = \frac{TP}{TP+FP}, \qquad
\text{recall} = \frac{TP}{TP+FN}, \qquad
F_1 = \frac{2 \cdot \text{prec} \cdot \text{rec}}{\text{prec}+\text{rec}}
$$ (eq:precision-recall)

Precision and recall pull against each other as you move the threshold.
Reporting one without the other means nothing, because you can push either one
to 1 with a silly threshold. Flag everything and recall is perfect. Flag only
the single most certain case and precision is likely perfect.

**ROC-AUC** is the area under the curve of true-positive rate plotted against
false-positive rate. It has an exact meaning in terms of probability. It is the
chance that a randomly picked positive gets a higher score than a randomly
picked negative. It does not depend on any threshold. It is also **unaffected
by class balance** — how many positives there are compared with negatives. That
is its strength when you compare rankers, and its weakness on imbalanced
problems.

$$
\text{FPR} = \frac{FP}{FP+TN}
$$ (eq:fpr)

The bottom of this fraction is the number of negatives. When the data is
imbalanced, that number is huge. Picture ten thousand false positives against a
million negatives. That moves FPR by only 0.01, which you cannot see on an ROC
curve. Yet if there are only a thousand positives, those ten thousand false
alarms destroy precision: for every real case you flag, you also flag about ten
wrong ones. **PR-AUC** uses precision instead of FPR, so those same ten thousand
false positives show up clearly. When one class is very rare, report PR-AUC.

A random classifier does not score 0.5 on PR-AUC. Its baseline is the positive
rate. So a PR-AUC of 0.4 is excellent when the base rate is 1%, and terrible
when it is 45%. Always report PR-AUC next to its baseline.

### 5.3 Calibration is not discrimination

*Discrimination* means ranking: putting positives above negatives.
*Calibration* means the probabilities are honest: when the model says 30%,
about 30% of those cases really are positive. A model can rank perfectly and
still have meaningless probabilities. Multiply every predicted probability by
0.5. ROC-AUC stays exactly the same, because the order has not changed. But
every probability is now wrong. The two properties are independent, and both
matter.

**Brier score** is the mean squared error of the probabilities:

$$
\text{BS} = \frac{1}{N}\sum_i (p_i - y_i)^{2}
$$ (eq:brier)

It is a **proper scoring rule**. That means you get the best possible score
only by reporting what you truly believe. Log loss {{eq:cross-entropy}} is a
proper scoring rule too. Accuracy is not: you can sometimes raise it by lying
about how confident you are. This is exactly why models are trained on log loss
but reported on accuracy. It is also why the two sometimes disagree about which
model is better.

**Expected calibration error** (ECE) sorts predictions into bins and averages
the gap between predicted and observed rates:

$$
\text{ECE} = \sum_{b=1}^{B}\frac{n_b}{N}
   \big|\,\overline{y}_b - \overline{p}_b\,\big|
$$ (eq:ece)

ECE changes depending on how you choose the bins. It also has no built-in sense
of how big a gap could come from chance alone. So read it next to a
*reliability diagram* (a plot of predicted against observed rate) and the
standard errors of {{ch:math-inference}}. The calibration table in
{{ch:ml-logistic}} showed a bin that looked broken but turned out to be pure
sampling noise.

### 5.4 Regression metrics

$$
\text{RMSE} = \sqrt{\tfrac{1}{N}\textstyle\sum(y_i-\hat{y}_i)^{2}}, \quad
\text{MAE} = \tfrac{1}{N}\textstyle\sum|y_i-\hat{y}_i|, \quad
R^{2} = 1 - \frac{\sum(y_i-\hat{y}_i)^{2}}{\sum(y_i-\bar{y})^{2}}
$$ (eq:regression-metrics)

RMSE (root mean squared error) punishes large errors much harder, because it
squares them. The best single prediction under RMSE is the conditional *mean*,
the average outcome for that input. MAE (mean absolute error) punishes errors in
proportion to their size. The best prediction under MAE is the conditional
*median*, the middle outcome. That is the real difference. The two metrics ask
for different predictions. So switching metric changes which model is best; it
does not just rescore the same model.

Choose RMSE when big errors cost far more than small ones. Choose MAE when they
do not. But notice one thing: MAE's robustness to outliers is the same property
that makes it ignore the tail — the rare extreme cases you may actually care
about.

$R^{2}$ has no units, so you can compare it across problems. But it only
compares your model against one baseline, predicting the mean, and only on the
data where you computed it. It goes negative when your model is worse than just
predicting the mean. That can happen on a test set. When it does, report it
rather than hiding it.

**MAPE** (mean absolute percentage error) is popular and dangerous. It is
undefined when the true value is zero. It blows up without limit when the true
value is small. And it is lopsided: it punishes predicting too high more than
predicting too low. So if you optimise it, your forecasts drift low. If you
really need a percentage error, use an error on a log scale or a symmetric
version, and say which one you used.

### 5.5 Model selection without leaking

When you pick a model because it did best on the validation set, that score
becomes too optimistic about the model you *picked*. This is the selection
effect from {{ch:math-inference}}. It is the reason data is split three ways:

```text
   train ──▶ fit parameters
   validation ──▶ choose hyperparameters, compare models   (used many times)
   test ──▶ estimate performance of the final choice       (used ONCE)
```

**Nested cross-validation** is the standard fix when you do not have enough
data to hold out a separate test set. It has two loops. The inner loop picks the
hyperparameters. The outer loop scores the whole picking procedure. That way no
score is ever computed on data that helped choose the model. The price: it needs
$k_{\text{outer}} \times
k_{\text{inner}}$ times as many fits as a single search.

People often call nested CV unbiased. It is not, quite, and it is worth knowing
which way it is off. Each outer fold chooses and fits on only $(k-1)/k$ of the
data. So nested CV measures how the procedure does on a *smaller* dataset than
the one you will finally train on. That makes it slightly **pessimistic** —
it guesses a little low. You can see this in {{sec:8-practical-example}}, where
nested CV errs low while the naive score errs high. Being cautious is usually
the right way to be wrong. But calling the number exact is not right.

The deeper lesson: every honest estimate costs something. A held-out test set
costs data. Nested CV costs computing time and a slightly cautious bias. A naive
CV score costs you the truth.

> WARNING: Suppose you evaluate 100 models on the same validation set. The best
> score is the highest of 100 noisy draws, so it is pushed upward by roughly the
> standard error times $\sqrt{2\log 100} \approx 3$. If the validation standard
> error is 1%, that is a 3% illusion. That is larger than most improvements
> people report. The test set exists to soak up this effect, and it can only do
> that if nobody has touched it.

## 6. Mathematical Foundation

### 6.1 Deriving the decomposition

To keep things short, write $\hat{f} = \hat{f}(\vec{x}_0)$, $f = f(\vec{x}_0)$, $\bar{f} = \E[\hat{f}]$.
The last one is the average prediction over all training sets. Since
$\epsilon$ does not depend on the training data,

$$
\E\big[(y-\hat{f})^{2}\big] = \E\big[(f + \epsilon - \hat{f})^{2}\big]
 = \E\big[(f-\hat{f})^{2}\big] + \sigma^{2}
$$

This works because the cross-term $2\E[\epsilon(f-\hat{f})] = 2\E[\epsilon]\E[f-\hat{f}] =
0$. Now add and subtract $\bar{f}$ inside the remaining term:

$$
\E\big[(f-\hat{f})^{2}\big]
 = \E\big[(f - \bar{f} + \bar{f} - \hat{f})^{2}\big]
 = (f-\bar{f})^{2} + \E\big[(\bar{f}-\hat{f})^{2}\big]
$$

Again the cross-term vanishes: $2(f-\bar{f})\E[\bar{f}-\hat{f}] = 0$, simply
because of how $\bar{f}$ is defined. The first term is squared bias and the
second is variance. Together with the noise, that gives {{eq:bias-variance}}.

Both cancellations depend on some average being zero. The noise has zero
average. And the gap between one prediction and the average prediction has
zero average, by construction. That is the whole proof.

### 6.2 Why AUC equals a ranking probability

Let $S^{+}$ and $S^{-}$ be the scores of a random positive and a random
negative. The ROC curve at threshold $t$ is the point $(\Prob(S^{-} > t), \Prob(S^{+} > t))$.
The area under it is

$$
\text{AUC} = \int_0^1 \text{TPR}\,\dd(\text{FPR})
 = \Prob(S^{+} > S^{-}) + \tfrac{1}{2}\Prob(S^{+} = S^{-})
$$ (eq:auc-probability)

Change variables so that $u = \Prob(S^{-} > t)$, then integrate over the scores
of the negatives. The area turns into exactly that probability. Several
consequences follow straight away:

- AUC does not change under any strictly increasing transformation of the
  scores (squash them, stretch them, take logs). So it says nothing about
  calibration.
- It is 0.5 for random ranking.
- It depends only on the *order* of the scores. So you can estimate it by
  counting pairs that are in the right order. This is the Mann–Whitney $U$
  statistic in another form.

### 6.3 Decomposing the Brier score

The Brier score splits into parts you can interpret. Sort predictions into $B$
groups. Each group has a mean prediction $\overline{p}_b$ and an observed rate
$\overline{y}_b$. Let
$\bar{y}$ be the overall rate. Then

$$
\text{BS} = \underbrace{\sum_b \tfrac{n_b}{N}(\overline{p}_b-\overline{y}_b)^{2}}_{\text{calibration}}
 - \underbrace{\sum_b \tfrac{n_b}{N}(\overline{y}_b-\bar{y})^{2}}_{\text{resolution}}
 + \underbrace{\bar{y}(1-\bar{y})}_{\text{uncertainty}}
$$ (eq:brier-decomposition)

**Calibration** (lower is better) measures how far the predicted probabilities
are from the rates you actually observe. **Resolution** (higher is better)
measures how well the predictions separate groups with different outcome rates.
**Uncertainty** is the variance of the base rate. It is a property of the
problem itself, and no model can change it.

This is the partner of {{eq:bias-variance}} for probability predictions. It
makes formal the claim that the two failure modes are independent. A model can
be perfectly calibrated with zero resolution: always predict the base rate. Or
it can have high resolution and terrible calibration: a good ranker with
meaningless numbers. The first is useless but honest. The second is useful but
dangerous.

### 6.4 The optimism of selecting a maximum

Suppose $k$ models all have the same true score $\mu$, and each measured score
has independent noise $\sigma_v$. The expected best observed score is about

$$
\E\big[\max_i \hat{s}_i\big] \approx \mu + \sigma_v\sqrt{2\log k}
$$ (eq:max-optimism)

This bias grows with the number of models you try, but only as
$\sqrt{\log k}$. That is slow, but not slow enough to ignore. At $k = 1000$ the
factor is 3.7. In plain words: try a thousand models and the winner looks
about 3.7 standard errors better than it really is. The chosen model is not
better than the others. It just got the luckiest validation fold, and the gap
shows up again in production.

All the fixes are versions of one idea:

- Try fewer candidates, each with a good reason behind it.
- Use repeated or nested cross-validation to shrink $\sigma_v$.
- Prefer the simplest model whose score is within one standard error of the
  best, rather than the single top scorer (the argmax).
- Keep a test set that nobody has ever looked at.

## 7. Implementation

```python {tier=A name=bias-variance-measured}
"""The bias-variance decomposition, measured by resampling (eq. 34.1).
"""
import numpy as np

rng = np.random.default_rng(0)

TRUE_SIGMA = 0.30


def true_f(x):
    return np.sin(1.6 * x) + 0.35 * x


def sample(n):
    x = rng.uniform(-3, 3, n)
    return x, true_f(x) + rng.normal(0, TRUE_SIGMA, n)


def fit_poly(x, y, degree):
    A = np.vander(x, degree + 1)
    beta, *_ = np.linalg.lstsq(A, y, rcond=None)
    return beta


def predict_poly(beta, x):
    return np.vander(x, len(beta)) @ beta


# a fixed grid of test points at which we measure bias and variance
x_test = np.linspace(-2.6, 2.6, 60)
f_test = true_f(x_test)

N_TRAIN, N_REPS = 40, 400

print(f"true noise variance sigma^2 = {TRUE_SIGMA ** 2:.4f}")
print(f"{N_REPS} independent training sets of {N_TRAIN} points each\n")
print(f"{'degree':>7} {'bias^2':>10} {'variance':>10} {'noise':>9} "
      f"{'total':>10} {'measured MSE':>14}")

results = {}
for degree in (0, 1, 2, 3, 5, 9, 15):
    preds = np.empty((N_REPS, len(x_test)))
    for r in range(N_REPS):
        xt, yt = sample(N_TRAIN)
        preds[r] = predict_poly(fit_poly(xt, yt, degree), x_test)

    mean_pred = preds.mean(axis=0)
    bias2 = np.mean((mean_pred - f_test) ** 2)
    var = np.mean(preds.var(axis=0))
    total = bias2 + var + TRUE_SIGMA ** 2

    # measure the same thing directly: fresh noisy targets at the test points
    y_fresh = f_test[None, :] + rng.normal(0, TRUE_SIGMA, preds.shape)
    mse = np.mean((preds - y_fresh) ** 2)

    results[degree] = (bias2, var, total, mse)
    print(f"{degree:>7} {bias2:>10.4f} {var:>10.4f} "
          f"{TRUE_SIGMA ** 2:>9.4f} {total:>10.4f} {mse:>14.4f}")

best = min(results, key=lambda d: results[d][2])
print(f"\nbias^2 + variance + noise reproduces the measured MSE to within")
print(f"sampling error at every degree — eq. 34.1 is an identity, not an")
print(f"analogy. The total is minimised at degree {best}.")
print("\nTwo details worth not glossing over. Bias barely improves from")
print("degree 1 to 2 (0.475 -> 0.467): the target sin(1.6x) + 0.35x is an")
print("ODD function, so an added x^2 term buys almost nothing and the added")
print("x^3 term at degree 3 buys a great deal. Complexity helps only when it")
print("is the right kind. And at degree 15 — 16 parameters for 40 points —")
print("variance is 900x the noise floor and bias^2 has RISEN, because wild")
print("fits distort the average prediction too. Past the point of collapse")
print("the neat monotone story stops holding.")

print("\nthe irreducible floor:")
print(f"  no model can beat MSE = {TRUE_SIGMA ** 2:.4f} on this problem.")
print("  A validation score below the noise floor is leakage, not skill.")

# --- more data moves the variance term, not the bias term -------------------
print("\n" + "=" * 72)
print("what more data does to each term")
print("=" * 72)
print(f"{'N':>6} " + " ".join(f"{'deg ' + str(d) + ' bias2':>14}"
                              for d in (1, 9)) +
      " " + " ".join(f"{'deg ' + str(d) + ' var':>13}" for d in (1, 9)))
for n_train in (20, 40, 100, 400, 2000):
    row = {}
    for degree in (1, 9):
        preds = np.empty((150, len(x_test)))
        for r in range(150):
            xt, yt = sample(n_train)
            preds[r] = predict_poly(fit_poly(xt, yt, degree), x_test)
        row[degree] = (np.mean((preds.mean(0) - f_test) ** 2),
                       np.mean(preds.var(0)))
    print(f"{n_train:>6} " +
          " ".join(f"{row[d][0]:>14.4f}" for d in (1, 9)) + " " +
          " ".join(f"{row[d][1]:>13.4f}" for d in (1, 9)))

print("\nVariance falls roughly as 1/N for both degrees: a hundredfold more")
print("data cuts it about a hundredfold. Degree 1's bias does not move at")
print("all — 0.470 at N=20 and 0.480 at N=2000 — because bias is a property")
print("of the hypothesis space (Chapter 31), not of the sample.")
print("\nDegree 9's bias column needs a caveat: it reads 3.43 at N=20 and")
print("~0 thereafter. That is not bias falling with data. With 10 parameters")
print("and 20 points the fits are so unstable that the AVERAGE prediction is")
print("itself garbage, and measured bias absorbs it. Once there is enough")
print("data to fit the model at all, degree 9's bias is ~0 and stays there.")
print("\nThe usable conclusion is unchanged: more data buys down variance and")
print("never buys down bias, which is why it fixes overfitting and never")
print("fixes underfitting — and why the learning curve below can tell you")
print("which one you have before you spend the money.")

# --- the learning curve, which is the practical form of the above -----------
print("\n" + "=" * 72)
print("learning curves: would more data help?")
print("=" * 72)
x_big, y_big = sample(4000)
x_val, y_val = sample(4000)

for degree, label in ((1, "degree 1 (too rigid)"), (9, "degree 9 (flexible)")):
    print(f"\n{label}")
    print(f"{'N':>6} {'train RMSE':>12} {'val RMSE':>10} {'gap':>8}")
    for n_train in (10, 20, 50, 200, 1000, 4000):
        beta = fit_poly(x_big[:n_train], y_big[:n_train], degree)
        tr = np.sqrt(np.mean((predict_poly(beta, x_big[:n_train])
                              - y_big[:n_train]) ** 2))
        va = np.sqrt(np.mean((predict_poly(beta, x_val) - y_val) ** 2))
        print(f"{n_train:>6} {tr:>12.4f} {va:>10.4f} {va - tr:>8.4f}")

print(f"\nnoise floor RMSE = {TRUE_SIGMA:.4f}")
print("Degree 1 converges quickly to a validation RMSE well ABOVE the noise")
print("floor and the gap closes: high bias, and more data is wasted money.")
print("Degree 9 starts with a large gap that keeps closing towards the floor:")
print("high variance, and more data is exactly what it needs.")
```

```python {tier=A name=classification-metrics}
"""Classification metrics: where each one misleads, measured.
"""
import numpy as np

rng = np.random.default_rng(4)


def confusion(y, pred):
    tp = int(np.sum((pred == 1) & (y == 1)))
    fp = int(np.sum((pred == 1) & (y == 0)))
    fn = int(np.sum((pred == 0) & (y == 1)))
    tn = int(np.sum((pred == 0) & (y == 0)))
    return tp, fp, fn, tn


def prf(y, pred):
    tp, fp, fn, _ = confusion(y, pred)
    prec = tp / max(1, tp + fp)
    rec = tp / max(1, tp + fn)
    f1 = 0.0 if prec + rec == 0 else 2 * prec * rec / (prec + rec)
    return prec, rec, f1


def roc_auc(y, score):
    """AUC as the probability a positive outranks a negative (eq. 34.9).

    Computed via ranks, which handles ties correctly and is O(n log n).
    """
    order = np.argsort(score, kind="mergesort")
    ranks = np.empty(len(score), dtype=float)
    s_sorted = score[order]
    i = 0
    while i < len(s_sorted):
        j = i
        while j + 1 < len(s_sorted) and s_sorted[j + 1] == s_sorted[i]:
            j += 1
        ranks[order[i:j + 1]] = 0.5 * (i + j) + 1.0     # average rank for ties
        i = j + 1
    n_pos, n_neg = int(y.sum()), int((1 - y).sum())
    if n_pos == 0 or n_neg == 0:
        return float("nan")
    return (ranks[y == 1].sum() - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg)


def pr_auc(y, score):
    """Average precision: the step-wise area under the PR curve."""
    order = np.argsort(-score, kind="mergesort")
    y_s = y[order]
    tp = np.cumsum(y_s)
    prec = tp / np.arange(1, len(y_s) + 1)
    n_pos = max(1, int(y.sum()))
    return float(np.sum(prec * y_s) / n_pos)


# --- the AUC identity, checked by brute force -------------------------------
y_small = np.array([1, 0, 1, 1, 0, 0, 1, 0.])
s_small = np.array([0.9, 0.8, 0.7, 0.4, 0.4, 0.3, 0.2, 0.1])
pos, neg = s_small[y_small == 1], s_small[y_small == 0]
pairs = [(1.0 if p > n else 0.5 if p == n else 0.0) for p in pos for n in neg]
print(f"AUC by rank formula   : {roc_auc(y_small, s_small):.6f}")
print(f"AUC by pair counting  : {np.mean(pairs):.6f}")
print("Identical — AUC IS the probability that a positive outranks a")
print("negative, ties counting a half (eq. 34.9).\n")

# --- ROC-AUC's blind spot under imbalance -----------------------------------
print("=" * 72)
print("the same ranker, four different base rates")
print("=" * 72)
print(f"{'positive rate':>14} {'ROC-AUC':>9} {'PR-AUC':>8} "
      f"{'PR baseline':>12} {'lift over baseline':>19}")

for rate in (0.50, 0.10, 0.01, 0.001):
    n = 200000
    y = (rng.random(n) < rate).astype(float)
    # score quality held FIXED: same two Gaussians regardless of base rate
    score = rng.normal(np.where(y == 1, 1.4, 0.0), 1.0)
    print(f"{rate:>14.3f} {roc_auc(y, score):>9.4f} {pr_auc(y, score):>8.4f} "
          f"{y.mean():>12.4f} {pr_auc(y, score) / y.mean():>19.1f}x")

print("\nROC-AUC is essentially constant: it is a property of the ranker and")
print("is invariant to class balance. PR-AUC collapses, because precision")
print("depends on how many negatives are competing for the top of the list.")
print("At a 0.1% base rate the ranker is unchanged and the product built on")
print("it is unusable. Report PR-AUC against its baseline under imbalance.")

# --- accuracy under imbalance -----------------------------------------------
print("\n" + "=" * 72)
print("accuracy is uninformative under imbalance")
print("=" * 72)
n = 20000
y = (rng.random(n) < 0.01).astype(float)
score = rng.normal(np.where(y == 1, 1.6, 0.0), 1.0)
print(f"{'model':<26} {'accuracy':>9} {'precision':>10} {'recall':>8} "
      f"{'F1':>7} {'ROC-AUC':>9}")
always0 = np.zeros(n)
p, r, f = prf(y, always0)
print(f"{'always predict negative':<26} {(always0 == y).mean():>9.4f} "
      f"{p:>10.4f} {r:>8.4f} {f:>7.4f} {0.5:>9.4f}")
for t in (0.5, 1.0, 2.0):
    pred = (score >= t).astype(float)
    p, r, f = prf(y, pred)
    print(f"{'threshold ' + str(t):<26} {(pred == y).mean():>9.4f} "
          f"{p:>10.4f} {r:>8.4f} {f:>7.4f} {roc_auc(y, score):>9.4f}")
print("\nThe useless model wins on accuracy and scores zero on everything")
print("that measures whether it found anything.")

# --- calibration and discrimination are independent -------------------------
print("\n" + "=" * 72)
print("calibration and discrimination are independent (section 5.3)")
print("=" * 72)


def brier(y, p):
    return float(np.mean((p - y) ** 2))


def ece(y, p, n_bins=10):
    """Expected calibration error (eq. 34.7), equal-count bins."""
    edges = np.quantile(p, np.linspace(0, 1, n_bins + 1))
    total = 0.0
    for i in range(n_bins):
        m = (p >= edges[i]) & (p <= edges[i + 1])
        if m.sum():
            total += m.sum() / len(p) * abs(y[m].mean() - p[m].mean())
    return total


n = 40000
z = rng.normal(0, 1.5, n)
p_true = 1 / (1 + np.exp(-z))
y = (rng.random(n) < p_true).astype(float)

variants = {
    "perfectly calibrated": p_true,
    "halved (same ranking)": p_true * 0.5,
    "over-confident": np.clip(1 / (1 + np.exp(-2.5 * z)), 1e-6, 1 - 1e-6),
    "always the base rate": np.full(n, y.mean()),
}
print(f"{'model':<24} {'ROC-AUC':>9} {'Brier':>9} {'ECE':>8} {'log loss':>10}")
for name, p in variants.items():
    ll = -np.mean(y * np.log(np.clip(p, 1e-12, 1))
                  + (1 - y) * np.log(np.clip(1 - p, 1e-12, 1)))
    print(f"{name:<24} {roc_auc(y, p):>9.4f} {brier(y, p):>9.4f} "
          f"{ece(y, p):>8.4f} {ll:>10.4f}")

print("\nThe first three have IDENTICAL ROC-AUC — halving or sharpening every")
print("probability preserves the order — while Brier, ECE and log loss")
print("separate them completely. The last has perfect calibration and zero")
print("resolution (eq. 34.10): honest and useless. No single number covers")
print("both failure modes, which is why you report at least two.")
```

## 8. Practical Example

```python {tier=A name=model-selection}
"""Model selection that does not lie: nested CV, one-SE rule, and a
measurement of the optimism from evaluating too many candidates.
"""
import numpy as np

rng = np.random.default_rng(21)


def make_data(n):
    X = rng.normal(size=(n, 12))
    z = 1.4 * X[:, 0] - 1.1 * X[:, 1] + 0.8 * X[:, 2] * X[:, 3] - 0.4
    y = (rng.random(n) < 1 / (1 + np.exp(-z))).astype(float)
    return X, y


def sigmoid(z):
    out = np.empty_like(z, dtype=float)
    pos = z >= 0
    out[pos] = 1 / (1 + np.exp(-z[pos]))
    e = np.exp(z[~pos])
    out[~pos] = e / (1 + e)
    return out


def fit_logistic(X, y, lam, n_iter=60):
    """Newton with an L2 penalty; ridge-stabilised so it never fails."""
    A = np.column_stack([np.ones(len(X)), X])
    w = np.zeros(A.shape[1])
    for _ in range(n_iter):
        p = sigmoid(A @ w)
        g = A.T @ (p - y) / len(y)
        g[1:] += 2 * lam * w[1:]
        S = np.maximum(p * (1 - p), 1e-9)
        H = (A * S[:, None]).T @ A / len(y) + (2 * lam + 1e-8) * np.eye(len(w))
        step = np.linalg.solve(H, g)
        w -= step
        if np.max(np.abs(step)) < 1e-10:
            break
    return w


def score_logistic(w, X, y):
    p = sigmoid(np.column_stack([np.ones(len(X)), X]) @ w)
    return float(np.mean((p >= 0.5) == (y == 1)))


def kfold(n, k, seed):
    idx = np.random.default_rng(seed).permutation(n)
    return [(np.concatenate([idx[:i * n // k], idx[(i + 1) * n // k:]]),
             idx[i * n // k:(i + 1) * n // k]) for i in range(k)]


GRID = np.logspace(-4, 1, 12)      # log grid, per section 5.6 of Chapter 32

# --- 1. plain CV, and the optimism it hides ---------------------------------
X, y = make_data(600)
print("=" * 72)
print("1. cross-validation on a grid of 12 lambdas")
print("=" * 72)
folds = kfold(len(y), 5, 1)
means, ses = [], []
for lam in GRID:
    accs = [score_logistic(fit_logistic(X[tr], y[tr], lam), X[va], y[va])
            for tr, va in folds]
    means.append(np.mean(accs))
    ses.append(np.std(accs, ddof=1) / np.sqrt(len(accs)))
means, ses = np.array(means), np.array(ses)

best_i = int(means.argmax())
print(f"{'lambda':>10} {'CV accuracy':>13} {'SE':>8}")
for i, lam in enumerate(GRID):
    mark = "  <-- best" if i == best_i else ""
    print(f"{lam:>10.5f} {means[i]:>13.4f} {ses[i]:>8.4f}{mark}")

# the one-standard-error rule: simplest model within 1 SE of the best
threshold = means[best_i] - ses[best_i]
one_se_i = int(np.max(np.where(means >= threshold)[0]))   # largest lambda
print(f"\nbest lambda      : {GRID[best_i]:.5f}  (CV {means[best_i]:.4f})")
print(f"one-SE rule picks: {GRID[one_se_i]:.5f}  (CV {means[one_se_i]:.4f})")
print("The one-SE rule takes the strongest regularisation whose score is")
print("statistically indistinguishable from the best, on the grounds that")
print("the argmax of a noisy grid is itself a noisy quantity.")

# --- 2. the CV score of the SELECTED model is biased ------------------------
print("\n" + "=" * 72)
print("2. how optimistic is that CV score? (eq. 34.11)")
print("=" * 72)
Xh, yh = make_data(20000)          # a large fresh sample as ground truth
true_best = score_logistic(fit_logistic(X, y, GRID[best_i]), Xh, yh)
true_1se = score_logistic(fit_logistic(X, y, GRID[one_se_i]), Xh, yh)
print(f"CV score of the chosen model     : {means[best_i]:.4f}")
print(f"its accuracy on 20,000 fresh rows: {true_best:.4f}")
print(f"optimism                         : {means[best_i] - true_best:+.4f}")
print(f"\none-SE choice, fresh accuracy    : {true_1se:.4f}")

# --- 3. optimism grows with the number of candidates ------------------------
print("\n" + "=" * 72)
print("3. optimism grows with how many models you try")
print("=" * 72)
print("Candidates are RANDOM SEEDS for the same model on the same data, so")
print("every genuine difference between them is exactly zero. Any apparent")
print("winner is noise by construction.")
print("\nOne run of this experiment says nothing — the whole point is that a")
print("single maximum is a lucky draw. So it is repeated on 25 independent")
print("datasets and the optimism averaged.\n")

N_REPS_SEL, K_MAX = 25, 64
Xh2, yh2 = make_data(20000)
ks = (1, 2, 4, 8, 16, 32, 64)
opt_by_k = {k: [] for k in ks}
se_samples = []

for rep in range(N_REPS_SEL):
    X2, y2 = make_data(300)
    folds2 = kfold(len(y2), 5, 5000 + rep)
    scored = []
    for c in range(K_MAX):
        # identical model, different bootstrap of the training folds: the
        # candidates are interchangeable, so all differences are sampling noise
        g = np.random.default_rng(90000 + 1000 * rep + c)
        accs = []
        for tr, va in folds2:
            boot = g.choice(len(tr), len(tr), replace=True)
            w = fit_logistic(X2[tr][boot], y2[tr][boot], 0.01)
            accs.append(score_logistic(w, X2[va], y2[va]))
        scored.append((float(np.mean(accs)), boot, w))
        se_samples.append(np.std(accs, ddof=1) / np.sqrt(5))
    for k in ks:
        cv_best, _, w_best = max(scored[:k], key=lambda t: t[0])
        opt_by_k[k].append(cv_best - score_logistic(w_best, Xh2, yh2))

se_typical = float(np.mean(se_samples))
print(f"typical fold-to-fold SE of one candidate: {se_typical:.4f}\n")
base = float(np.mean(opt_by_k[1]))
print(f"{'candidates':>11} {'mean optimism':>15} {'rise over k=1':>15} "
      f"{'SE x sqrt(2 log k)':>20}")
for k in ks:
    predicted = se_typical * np.sqrt(2 * np.log(k)) if k > 1 else 0.0
    print(f"{k:>11} {np.mean(opt_by_k[k]):>15.4f} "
          f"{np.mean(opt_by_k[k]) - base:>15.4f} {predicted:>20.4f}")

print("\nRead the third column, not the second. The absolute level starts")
print("negative because each candidate is fitted on a bootstrap of its")
print("training folds and is therefore slightly worse than a full fit — a")
print("constant offset that says nothing about selection. What matters is")
print("that the winner's optimism RISES monotonically with the number of")
print("candidates it beat, by 0.038 accuracy points from k=1 to k=64, while")
print("not one of these models is genuinely better than another.")
print("\nThe last column over-predicts by about a factor of two, and the")
print("reason is instructive: eq. 34.11 assumes k INDEPENDENT candidates.")
print("These share a dataset and a model, so their scores are strongly")
print("correlated and the effective number of independent draws is far")
print("below 64. The formula is an upper bound in practice, and the")
print("qualitative claim — sqrt(log k) growth, never zero — survives.")
print("\nThis is why the test set is touched once, and why 'we tried 300")
print("configurations' should make you trust a reported improvement LESS.")

# --- 4. nested CV: the honest estimate of the whole procedure ---------------
print("\n" + "=" * 72)
print("4. nested cross-validation")
print("=" * 72)
print("The selection space is now realistic: 6 lambdas x 8 feature subsets")
print("= 48 candidates, on 300 rows. Every subset keeps the four informative")
print("features and adds three of the eight noise features, so the")
print("candidates are genuinely interchangeable — as in section 3, any")
print("winner is a winner by luck. Section 3 says a search this wide will")
print("produce a visibly optimistic score.\n")

Xs, ys = make_data(300)
LAM_GRID = np.logspace(-3, 0, 6)
SUBSETS = [np.concatenate([[0, 1, 2, 3],
                           np.random.default_rng(7000 + s).choice(
                               np.arange(4, 12), 3, replace=False)])
           for s in range(8)]
CANDIDATES = [(lam, cols) for lam in LAM_GRID for cols in SUBSETS]


def select(Xsel, ysel, k_inner, seed):
    """Run the search. Returns the winner, its CV score, and the per-fold
    models that produced that score — keeping them lets us re-score exactly
    those fits on fresh data, with no difference in training-set size to
    confound the comparison."""
    inner = kfold(len(ysel), k_inner, seed)
    best, best_score, best_models = None, -np.inf, None
    for lam, cols in CANDIDATES:
        models = [fit_logistic(Xsel[itr][:, cols], ysel[itr], lam)
                  for itr, _ in inner]
        a = [score_logistic(m, Xsel[iva][:, cols], ysel[iva])
             for m, (_, iva) in zip(models, inner)]
        if np.mean(a) > best_score:
            best, best_score, best_models = (lam, cols), float(np.mean(a)), models
    return best, best_score, best_models


def nested_cv(Xn, yn, k_outer, seed):
    """Inner loop selects, outer loop scores what the inner loop chose."""
    scores = []
    for oi, (tr, te) in enumerate(kfold(len(yn), k_outer, seed)):
        (lam_i, cols_i), _, _ = select(Xn[tr], yn[tr], 4, seed + 1 + oi)
        scores.append(score_logistic(
            fit_logistic(Xn[tr][:, cols_i], yn[tr], lam_i),
            Xn[te][:, cols_i], yn[te]))
    return float(np.mean(scores))


# All three estimators, on the same 12 independent datasets, so they are
# directly comparable. The honest figure re-scores the winner's OWN per-fold
# fits on 20,000 fresh rows — same models, same training-set size, so the only
# difference is whether the scoring data was also used to choose them.
naive_scores, honest_scores, nested_scores = [], [], []
for rep in range(12):
    Xr_, yr_ = make_data(300)
    (lam_r, cols_r), inner_r, models_r = select(Xr_, yr_, 5, 6000 + rep)
    naive_scores.append(inner_r)
    honest_scores.append(np.mean([score_logistic(m, Xh[:, cols_r], yh)
                                  for m in models_r]))
    nested_scores.append(nested_cv(Xr_, yr_, 5, 8000 + 20 * rep))
    print(f"  run {rep + 1:>2}: naive {inner_r:.4f}   "
          f"nested {nested_scores[-1]:.4f}   honest {honest_scores[-1]:.4f}")


def se(v):
    return float(np.std(v, ddof=1) / np.sqrt(len(v)))


naive_bias = np.array(naive_scores) - np.array(honest_scores)
nested_bias = np.array(nested_scores) - np.array(honest_scores)

print(f"\naveraged over 12 independent runs of the 48-candidate search:")
print(f"{'estimator':<42} {'value':>8} {'bias':>9} {'SE of bias':>11}")
print(f"{'naive: winner CV score (what gets quoted)':<42} "
      f"{np.mean(naive_scores):>8.4f} {np.mean(naive_bias):>+9.4f} "
      f"{se(naive_bias):>11.4f}")
print(f"{'nested CV':<42} "
      f"{np.mean(nested_scores):>8.4f} {np.mean(nested_bias):>+9.4f} "
      f"{se(nested_bias):>11.4f}")
print(f"{'honest: same fits on 20,000 fresh rows':<42} "
      f"{np.mean(honest_scores):>8.4f} {0.0:>+9.4f} {'-':>11}")

print("\nRead this carefully, because it does not say what the slogan says.")
print("\nThe naive score is biased UPWARD, as predicted: same models, same")
print("training-set size, same everything — the only difference is that the")
print("data used to score them also chose them.")
print("\nNested CV is biased DOWNWARD, and by more. That is not a bug and it")
print("is well known: each outer fold selects and fits on 4/5 of the data,")
print("so nested CV estimates the quality of the procedure applied to a")
print("SMALLER dataset than the one you will actually train on. It is a")
print("conservative estimator, not an unbiased one — and 'conservative' is")
print("usually the direction you want to be wrong in.")
print("\nBoth biases here are a fraction of a point, and comparable to their")
print("own standard errors, because the 48 candidates were deliberately")
print("interchangeable and 300 rows is not tiny. With a genuinely wide")
print("search over scarce data the naive bias grows (section 3) while the")
print("nested penalty does not, which is when nested CV earns its 20x cost.")
print("\nThe durable lesson is not 'always use nested CV'. It is that a score")
print("computed on data that participated in choosing the model is not a")
print("measurement, and that every honest alternative costs something —")
print("compute, data, or a conservative bias. Pick which one you can afford.")
```

## 9. Common Mistakes

**Reporting accuracy on imbalanced data.** The model that always says "no"
wins, and it is useless.

**Using ROC-AUC when one class is very rare.** ROC-AUC ignores the base rate;
PR-AUC does not. The difference is measured in {{sec:7-implementation}}.

**Reporting PR-AUC without its baseline.** A score of 0.4 is excellent at 1%
positives and terrible at 45%.

**Assuming a good ranker has good probabilities.** Halving every probability
leaves AUC untouched and wrecks calibration.

**Tuning a threshold on the test set.** That is fitting. Use the validation set
instead.

**Reusing the test set.** Once it has been used to choose anything, it is a
validation set.

**Reading a single CV number without its standard error.** Differences of 0.3%
between folds, when the standard error is 1%, are just noise.

**Reporting the inner CV score of a tuned model.** That score is the best of a
noisy grid, so it is too high. Nested CV gives the honest number.

**Using MAPE.** It is undefined at zero, lopsided, and pushes forecasts low.

**Ignoring the noise floor.** A score better than the irreducible error means
leakage, not skill.

## 10. Connection to Previous Chapters

{{ch:math-inference}} gave you the sampling variability behind every standard
error in this chapter. It also gave you the selection effect that
{{eq:max-optimism}} puts a number on. Choosing a model is multiple comparisons
wearing a different hat. {{ch:ds-leakage}} gave you the validation designs.
This chapter adds leakage through repeated evaluation, which no check of your
features will catch. {{ch:ml-linear-regression}} gave you the ridge path, where
the penalty $\lambda$ traces out the bias-variance curve of
{{eq:bias-variance}} exactly. {{ch:ml-logistic}} gave you the calibrated
probabilities that {{eq:brier-decomposition}} splits apart. It also gave you the
cost-based threshold that {{tbl:metric-choice}} calls expected cost.

Looking ahead: every remaining chapter in this part sits somewhere on the
bias-variance curve. {{ch:ml-knn-nb}} is a method dominated by variance, with a
complexity knob ($k$) that moves it along the curve directly. {{ch:ml-trees}}
has high variance and low bias until you prune it. {{ch:ml-forests}} lowers
variance by averaging many models. {{ch:ml-boosting}} lowers bias by adding
models one after another. {{ch:dl-regularization}} comes back to the same
trade-off in the setting where the classical U-shape of {{eq:bias-variance}} no
longer describes what happens.

## 11. Exercises

**Beginner**

1. Define bias, variance and noise in one sentence each.
2. A model scores 0.99 accuracy on data where 1% of cases are positive. What do
   you actually know about it?
3. Compute precision, recall and $F_1$ for $TP=20$, $FP=30$, $FN=10$.
4. What does ROC-AUC = 0.5 mean? What does 0.3 mean?
5. Why is $R^{2}$ sometimes negative on a test set?

**Intermediate**

6. A learning curve shows a large gap that does not close. What do you do?
7. Explain why ROC-AUC is unaffected by class balance and PR-AUC is not.
8. Why is accuracy not a proper scoring rule? Give a case where lying about
   confidence raises it.
9. Explain the difference between calibration and resolution in
   {{eq:brier-decomposition}}.
10. When would you prefer MAE to RMSE? What does that choice say about the
    prediction you are asking for?
11. Why does the one-standard-error rule prefer a simpler model?

**Advanced**

12. Derive {{eq:bias-variance}}. Say exactly where you use the fact that the
    noise is independent.
13. Prove {{eq:auc-probability}} and derive the correction for ties.
14. Derive {{eq:brier-decomposition}} and check it numerically.
15. Explain why {{eq:bias-variance}} does not split cleanly for 0-1 loss. Give
    a case where variance *reduces* 0-1 error.
16. Design an evaluation for a model whose errors have lopsided, non-linear
    costs. Say why no standard metric is enough.

**Implementation**

17. Extend {{sec:7-implementation}} to measure the decomposition along a ridge
    path. Confirm that bias rises and variance falls as $\lambda$ grows.
18. Implement bootstrap confidence intervals for AUC. Report how wide they are
    at several sample sizes.
19. Build a reliability diagram with binomial error bars. Calibrate a model by
    Platt scaling and by isotonic regression, and compare the two.
20. Reproduce the optimism experiment for a realistic hyperparameter search.
    Report the gap.

**Reasoning**

21. A team reports a 2% improvement after trying 400 configurations on one
    validation split. The fold standard error is 1.2%. What do you make of it?
22. When is a model with a worse score the right one to ship?

## 12. Chapter Summary

For squared loss, prediction error splits exactly into three parts: squared
bias, variance and irreducible noise. The measurement in
{{sec:7-implementation}} reproduces this identity across polynomial degrees.
It shows bias falling and variance rising as complexity grows. It also shows
that more data reduces variance but leaves bias untouched. That last fact is why
more data fixes overfitting and never fixes underfitting.

The learning curve is the practical version of the same check. If the curves
meet at a high error, the problem is bias, and no amount of data will help. If
a gap stays open, the problem is variance, and more data will help.

No single classification metric is enough. Accuracy tells you nothing when the
classes are imbalanced. ROC-AUC measures ranking and ignores the base rate. That
makes it blind to the false positives that ruin a product built to catch rare
events. PR-AUC is not blind to them, but you must read it against its baseline.
Calibration and discrimination are independent. Halving every probability
leaves AUC unchanged and ruins the probabilities. So report at least one metric
of each kind.

Brier score and log loss are proper scoring rules: you get the best score only
by reporting honestly. Accuracy is not one. The Brier decomposition separates
calibration, resolution and irreducible uncertainty. It makes the two failure
modes formal.

RMSE and MAE ask for different predictions — the conditional mean and the
conditional median. So switching between them changes which model is best; it
does not just rescore it. Avoid MAPE.

Choosing a model is a multiple-comparisons problem. The best of $k$ noisy
validation scores is too optimistic by roughly $\sigma_v\sqrt{2\log k}$. The
experiment confirms that this grows with the number of candidates. It also shows
the formula overestimating by about twofold. The reason is that real candidates
share data, so their scores are correlated rather than independent. Nested
cross-validation scores the whole procedure, not the winner. It is slightly
*pessimistic* rather than unbiased, because each outer fold trains on less data
than the final model will. The one-standard-error rule guards against the noise
in picking the single top score. And the test set may be used exactly once.
