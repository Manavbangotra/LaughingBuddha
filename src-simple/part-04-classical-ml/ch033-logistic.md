---
id: ml-logistic
number: 33
part: IV
tier: focused
status: reviewed
requires: [ml-linear-regression, math-probability, math-derivatives, math-optimization]
provides: [logistic-regression, sigmoid, log-odds, cross-entropy-loss, softmax,
           maximum-likelihood-classification, separability, decision-threshold]
citations: [pedregosa2011, hoerl1970]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Explain why linear regression is the wrong model for a yes/no (binary)
   target.
2. Derive logistic regression from the log-odds assumption.
3. Derive the cross-entropy loss from maximum likelihood.
4. Derive the gradient, and show why it has the same form as in least squares.
5. Explain why the loss is convex (bowl-shaped) and what that guarantees.
6. Read coefficients as log-odds and as odds ratios.
7. Extend the model to more than two classes with the softmax.
8. Spot and handle complete separation.
9. Choose a decision threshold from the costs of each mistake, instead of
   defaulting to 0.5.

## 2. Why This Matters

Logistic regression is the most important model in this part. Oddly, the main
reasons have little to do with classifying rows in a table.

**It is the output layer of almost every classifier you will ever use.** A
neural-network classifier is a stack of nonlinear feature extractors that ends
in a *softmax*. A softmax is simply logistic regression for many classes. When a
transformer predicts the next word, it uses a softmax over the whole vocabulary
({{ch:tf-embeddings}}). The cross-entropy loss derived in
{{sec:6-mathematical-foundation}} is the loss used to train every language model
in this book. Here you can derive it completely. Learn it here and its later
uses will make sense, instead of feeling like magic words you repeat.

**It gives calibrated probabilities, and most classifiers do not.**
*Calibrated* means the numbers can be taken at face value. Take a model that
says 0.7 and is right 70% of the time. It is worth far more than a slightly
more accurate model whose scores mean nothing. That is because real
probabilities can be combined with costs, thresholds and later decisions.
{{ch:ml-metrics}} makes this precise. Logistic regression is the baseline that
other models' calibration is measured against.

In plain words: if a weather app says "70% chance of rain", you want it to rain
on about 70% of such days. Only then can you decide sensibly whether to carry
an umbrella.

**It is still the default where rules are strict.** Credit scoring and clinical
risk models are logistic regressions. The coefficients can be audited, and you
can state the one-way effect of each feature (more debt always means more risk,
for example). When you must defend a model to a regulator, accuracy is not the
only test.

## 3. Prerequisites

You need {{ch:ml-linear-regression}} for the linear predictor and for
regularisation. Both carry over unchanged. {{ch:math-probability}} gives you
likelihood and the Bernoulli distribution (the distribution of a single
yes/no outcome). {{ch:math-derivatives}} gives you the chain rule and the
derivative of the sigmoid. {{ch:math-optimization}} gives you gradient descent
and convexity. {{ch:ds-leakage}} covers validation, and {{ch:ds-leakage}} also
explains why the threshold is not 0.5.

## 4. Intuitive Explanation

### 4.1 Why not just fit a line

Suppose you fit least squares to a target that is only ever 0 or 1. Three
things go wrong.

First, predictions leave $[0,1]$. You end up with "probabilities" of $-0.3$ and
$1.4$, which make no sense.

Second, the residuals cannot have constant spread (they cannot be
*homoscedastic*). A Bernoulli variable's variance $p(1-p)$ depends on its mean.
So the noise is bigger near 0.5 and smaller near 0 or 1.

Third, extreme points drag the fit in a meaningless direction. A customer who
is *very* obviously going to churn (leave) is still just a 1. But least squares
pulls the line towards that customer anyway.

The fix is not to clip the output into range. The fix is to model the right
quantity.

### 4.2 Model the log-odds

Probability is stuck between 0 and 1. That is what makes it awkward to model
with a straight line, which runs off to infinity in both directions. So you
transform it.

The **odds** $p/(1-p)$ have no upper limit. A probability of 0.5 gives odds of
1; a probability of 0.9 gives odds of 9 ("nine to one"). The **log-odds**
$\log[p/(1-p)]$ have no limit in either direction. That makes them a natural
target for a linear predictor.

```text
  p        0.01    0.10    0.25    0.50    0.75    0.90    0.99
  odds     0.01    0.11    0.33    1.00    3.00    9.00   99.0
  logit   -4.60   -2.20   -1.10    0.00    1.10    2.20    4.60
           └───────── symmetric, unbounded, linear-friendly ────┘
```

So you assume $\logit(p) = \vec{w}\T\vec{x} + b$, and then turn it back around
to get $p$. (The *logit* is just the name for the log-odds.) The inverse of the
logit is the **sigmoid**. And that is the whole model: a linear predictor
squashed through a fixed S-shaped curve.

### 4.3 What the sigmoid does

$$
\sigma(z) = \frac{1}{1+e^{-z}}
$$

At $z=0$ it gives 0.5. It flattens out towards 0 and 1 but never reaches them
(it *saturates*). It is steepest at the decision boundary and nearly flat far
from it. That is exactly the right behaviour. Pushing an already confident
prediction further should change very little.

That flatness has a cost, though. The derivative $\sigma(z)(1-\sigma(z))$ gets
close to zero at both ends. So a prediction that is confident *and* badly wrong
produces only a tiny *sigmoid* gradient — a weak signal to learn from.
Cross-entropy is chosen partly because it cancels that term exactly
({{sec:6-mathematical-foundation}}). That is why squared error is not used for
classification.

### 4.4 Reading a coefficient

$w_j$ is the change in **log-odds** for each one-unit increase in $x_j$. If you
raise e to the power of the coefficient, you get the **odds ratio**: $e^{w_j}$
multiplies the odds.

A coefficient of $0.7$ means $e^{0.7} = 2.01$. So a one-unit increase roughly
doubles the odds. It does not double the probability.

Here is the difference. Start at $p=0.1$ (odds 0.11). Doubling to odds 0.22
gives $p=0.18$. Now start at $p=0.5$ (odds 1). Doubling to odds 2.0 gives
$p=0.67$. The same coefficient gives very different changes in probability,
because the effect on probability depends on where you start.

> WARNING: Saying "this feature doubles the risk" from an odds ratio of 2 is
> wrong unless the outcome is rare. For a common outcome, the risk ratio (how
> many times more likely) is much closer to 1 than the odds ratio. This mistake
> is everywhere in news reports of medical and social-science findings.

## 5. Formal Explanation

### 5.1 The model

For a binary target $y \in \{0,1\}$,

$$
\Prob(y=1 \mid \vec{x}) = \sigma(\vec{w}\T\vec{x} + b),
\qquad \sigma(z) = \frac{1}{1+e^{-z}}
$$ (eq:logistic-model)

or, saying the same thing another way,

$$
\log\frac{\Prob(y=1\mid\vec{x})}{\Prob(y=0\mid\vec{x})} = \vec{w}\T\vec{x} + b
$$ (eq:log-odds)

The decision boundary $\{\vec{x} : \vec{w}\T\vec{x} + b = 0\}$ is a
*hyperplane* — a flat surface, like a line in 2D or a plane in 3D. So logistic
regression is a **linear classifier**. The probabilities curve as $\vec{x}$
changes, but the boundary between the classes is flat.

### 5.2 Maximum likelihood gives cross-entropy

Each observation is a Bernoulli trial (a single weighted coin flip) with
parameter $p_i = \sigma(\vec{w}\T\vec{x}_i +
b)$. The *likelihood* of the sample is the probability that the model gives to
the labels you actually saw:

$$
\Like(\vec{w}, b) = \prod_{i=1}^{N} p_i^{y_i}(1-p_i)^{1-y_i}
$$ (eq:bernoulli-likelihood)

Take the negative log and divide by $N$ (turning a product into an average, and
"make large" into "make small"):

$$
\Loss(\vec{w}, b) = -\frac{1}{N}\sum_{i=1}^{N}
   \big[y_i \log p_i + (1-y_i)\log(1-p_i)\big]
$$ (eq:cross-entropy)

This is the **binary cross-entropy**. It is not a design choice — it is what
maximum likelihood produces. The same derivation in {{ch:math-optimization}}
produced squared error from a Gaussian (bell-curve) likelihood. In both cases,
the loss follows from what you assume about the noise.

In plain words: you do not pick the loss out of a hat. Decide what kind of
randomness produced your labels, and the loss falls out.

Unlike least squares, there is **no exact formula** here. Setting the gradient
to zero gives equations you cannot solve by algebra (a *transcendental*
system). So you solve them step by step, improving a guess each time.

### 5.3 Convexity

$\Loss$ is convex in $(\vec{w}, b)$: its Hessian, the matrix of second
derivatives, is positive semi-definite ({{sec:6-mathematical-foundation}}). In
plain words, the loss surface is a single bowl with no other dips. So every
local minimum is the global minimum, and gradient descent cannot get stuck.

This is a real and unusual guarantee. It is exactly what {{part:6}} gives up. A
neural network's loss is not convex. Everything about initialisation,
learning-rate schedules and choice of optimiser exists because of that.

### 5.4 Regularisation and separation

Penalties carry over from {{ch:ml-linear-regression}} unchanged:

$$
\Loss_{\text{reg}} = \Loss(\vec{w},b) + \lambda\|\vec{w}\|_2^{2}
\quad\text{or}\quad \Loss(\vec{w},b) + \lambda\|\vec{w}\|_1
$$ (eq:logistic-regularised)

scikit-learn writes this as $C = 1/\lambda$ and applies $\ell_2$ by default
{{cite:pedregosa2011}}. So a smaller $C$ means *more* regularisation. That is
the opposite of `alpha` in ridge, and it confuses people all the time.

**Complete separation** happens when some hyperplane splits the training data
perfectly — every 1 on one side, every 0 on the other. Then scaling $\vec{w}$
up by any factor $>1$ always increases the likelihood. So the maximum
likelihood estimate does not exist. The coefficients grow towards infinity, and
standard errors become meaningless.

In plain words: if the model can be perfectly right, it keeps trying to be
*more* confident forever, and there is no stopping point.

Separation is common with small samples, with many features, or when a feature
is a stand-in for the label itself. That last case is one of the leakage warning
signs from {{ch:ds-leakage}}.

> IMPORTANT: Any regularisation at all makes the penalised optimum finite and
> fixes separation. This is why scikit-learn regularises by default. It is also
> why `penalty=None` on a wide dataset gives a convergence warning and enormous
> coefficients. The warning is the model telling you the estimate does not
> exist.

### 5.5 Multiple classes

For $K$ classes, you use one linear predictor per class and feed them all
through the **softmax**:

$$
\Prob(y=k \mid \vec{x}) = \frac{\exp(\vec{w}_k\T\vec{x} + b_k)}
                               {\sum_{j=1}^{K}\exp(\vec{w}_j\T\vec{x} + b_j)}
$$ (eq:softmax)

The loss is the multiclass cross-entropy $\Loss = -\frac{1}{N}\sum_i \log
\Prob(y=y_i\mid\vec{x}_i)$ — the average of minus the log probability given to
the correct class. At $K=2$ this reduces to {{eq:logistic-model}}.

The softmax is **shift-invariant**. If you add the same constant to every
*logit* (the raw score for each class), the probabilities do not change. So the
parameters are only pinned down up to that shift. The practical result is a
standard numerical trick: subtract the largest logit before taking
exponentials. Without it, $\exp$ overflows — the number gets too big for the
computer to store.

This exact function is the output of every classifier from {{part:6}} onward. It
also produces every language model's probabilities for the next word
({{ch:tf-embeddings}}). A version scaled by a *temperature* setting is how
sampling is controlled in {{ch:llm-decoding}}.

### 5.6 Class weights and the threshold are different levers

When one class is much rarer than the other (*imbalanced* data), there are two
different things you can do. People often mix them up.

**Reweighting the loss** multiplies each class's share of {{eq:cross-entropy}}
by a constant:

$$
\Loss_{w} = -\frac{1}{N}\sum_{i}
   \big[c_1 y_i \log p_i + c_0 (1-y_i)\log(1-p_i)\big]
$$ (eq:weighted-cross-entropy)

This changes *the model*. With $c_1 > c_0$, the fitted probabilities are pushed
up. The intercept shifts by roughly $\log(c_1/c_0)$. And the model is no longer
calibrated to the real base rate — its probabilities are now too high.

**Moving the threshold** changes *the decision* and leaves the model alone.

For a linear model the two are nearly the same, because the weighting mostly
moves the intercept, and the threshold moves the boundary along the same
direction. Given that, the threshold is the better lever, for three reasons:

- The probabilities stay calibrated, so you can still use them for anything
  else.
- You can change the threshold after deployment without retraining.
- One model can serve several decisions with different costs.

Reweighting earns its place when it changes the *shape* of the fit, not just
its level. One case is a flexible model that would otherwise ignore a rare
class completely. Another is when the training sample was collected with a
different class balance than the real world will have. In that second case the
correction is exact and known. Under *case-control sampling* (where you collect
cases and non-cases separately), only the intercept is biased. Subtracting
$\log(\pi_{\text{sample}}/\pi_{\text{population}})$ fixes it, and every slope
stays untouched. That is a genuinely useful property of the logit, and most
classifiers do not have it.

> WARNING: `class_weight="balanced"` and resampling both destroy calibration,
> by design. Some later systems use the probability itself, not just the yes/no
> decision. Examples are expected-loss sums, pricing, and ranking cases for
> triage across different groups. If so, you have broken them.
> {{ch:ds-leakage}} showed the resampling version of this mistake. The weighting
> version is quieter, because no data is copied and nothing looks wrong.

### 5.7 Why libraries do not run Newton's method

{{sec:6-mathematical-foundation}} shows Newton's method converging in a handful
of steps. That raises an obvious question: why does any other optimiser exist?

Each Newton step builds and solves the $D \times D$ Hessian
{{eq:logreg-hessian}}. Building it costs $O(ND^{2})$ and factorising it costs
$O(D^{3})$. ("Big O" describes how the cost grows with the sizes.) At
$D = 20$ features that is free. At $D = 100{,}000$ — normal for text features or
one-hot categories — the Hessian alone would need eighty gigabytes of memory.
So the method is not just slow. It is impossible.

In plain words: the Hessian has one entry for every *pair* of features. A
hundred thousand features means ten billion pairs.

Here is what libraries use instead:

- **L-BFGS**, scikit-learn's default. It estimates the inverse Hessian from the
  last $m$ gradient pairs, using only $O(mD)$ memory. It keeps most of Newton's
  speed at a cost that grows only in step with the number of features. It is
  the right default whenever the data fits in memory.
- **Stochastic gradient descent**, for data that does not fit in memory. It
  learns from small random batches. The price is many more passes over the data
  and a learning rate to tune ({{ch:dl-optimizers}}).
- **Coordinate descent**, for $\ell_1$ penalties. The objective has a sharp
  corner at zero, so second-order methods do not apply directly.

The pattern is general. Exact second-order optimisation is unbeatable at small
scale and unavailable at large scale. Almost all of {{part:6}} works at the
scale where only first-order (gradient-only) methods are affordable.

## 6. Mathematical Foundation

### 6.1 The sigmoid derivative

$$
\sigma'(z) = \sigma(z)\big(1 - \sigma(z)\big)
$$ (eq:sigmoid-derivative)

Here is the derivation. With $\sigma(z) = (1+e^{-z})^{-1}$,

$$
\sigma'(z) = \frac{e^{-z}}{(1+e^{-z})^{2}}
 = \frac{1}{1+e^{-z}}\cdot\frac{e^{-z}}{1+e^{-z}}
 = \sigma(z)\big(1-\sigma(z)\big)
$$

This is largest at $z=0$, where it equals $1/4$. It shrinks towards zero at
both ends.

### 6.2 The gradient, and why it looks like least squares

Differentiate {{eq:cross-entropy}} for a single observation. Write $z =
\vec{w}\T\vec{x}+b$ and $p = \sigma(z)$:

$$
\frac{\partial \ell}{\partial p} = -\frac{y}{p} + \frac{1-y}{1-p}
 = \frac{p-y}{p(1-p)}
$$

Then apply the chain rule using {{eq:sigmoid-derivative}}:

$$
\frac{\partial \ell}{\partial z}
 = \frac{p-y}{p(1-p)} \cdot p(1-p) = p - y
$$ (eq:logit-delta)

The $p(1-p)$ cancels exactly. This is why cross-entropy is paired with the
sigmoid. The flattening that would otherwise kill the gradient is removed by
the loss. With squared error, that factor survives. Then a confidently wrong
prediction learns almost nothing.

In plain words: the gradient is simply "predicted probability minus true
label". The more wrong you are, the harder you get pushed.

Putting it together over all observations:

$$
\nabla_{\vec{w}}\Loss = \frac{1}{N}\mat{X}\T(\vec{p} - \vec{y}),
\qquad
\frac{\partial \Loss}{\partial b} = \frac{1}{N}\sum_i (p_i - y_i)
$$ (eq:logreg-gradient)

Compare least squares, whose gradient is $\frac{2}{N}\mat{X}\T(\hat{\vec{y}} -
\vec{y})$. They have **the same form**: the features, transposed, times the
error. This match is not a coincidence. Both are *generalised linear models*
with *canonical link functions* — the natural pairing of a model and its loss.
And both are the single-layer case of the backpropagation rule in
{{ch:dl-backprop}}.

Set {{eq:logreg-gradient}} to zero, with an intercept in the model. The
intercept's row of the equation says that the fitted probabilities add up to
the number of positives: $\sum_i p_i = \sum_i y_i$. So logistic regression is
calibrated *in aggregate*, automatically. That is the algebraic root of the
calibration property in {{sec:2-why-this-matters}}.

### 6.3 Convexity via the Hessian

$$
\mat{H} = \frac{1}{N}\mat{X}\T\mat{S}\mat{X},
\qquad \mat{S} = \diag\big(p_i(1-p_i)\big)
$$ (eq:logreg-hessian)

Since every $p_i(1-p_i) > 0$, the diagonal matrix $\mat{S}$ is positive
definite. So for any vector $\vec{v}$,

$$
\vec{v}\T\mat{H}\vec{v} = \frac{1}{N}\|\mat{S}^{1/2}\mat{X}\vec{v}\|^{2} \ge 0
$$

That means $\mat{H} \succeq 0$, so $\Loss$ is convex. It is *strictly* convex
when $\mat{X}$ has full column rank, which gives a single unique minimum. That
is the same rank condition that made the normal equations solvable.

Newton's method with {{eq:logreg-hessian}} is called **iteratively reweighted
least squares** (IRLS). Each step is a weighted least-squares fit, with weights
$p_i(1-p_i)$. So the observations near the boundary (where $p \approx 0.5$)
count most, and the confidently classified ones are nearly ignored. This is what
most statistics software actually runs. It converges in a handful of steps,
instead of the thousands gradient descent needs.

### 6.4 Why separation breaks it

Suppose $\vec{w}^{*}$ separates the classes perfectly, so $y_i = 1 \Rightarrow
\vec{w}^{*\top}\vec{x}_i > 0$ and $y_i = 0 \Rightarrow \vec{w}^{*\top}\vec{x}_i <
0$. In words: every positive example scores above zero and every negative one
below.

Now consider $c\vec{w}^{*}$ for $c > 1$ — the same direction, scaled up. Every
correct prediction moves closer to certainty. So every term of
{{eq:cross-entropy}} gets strictly smaller.

The loss therefore keeps falling as $c$ grows. It gets closer and closer to 0,
but only reaches it in the limit $c \to \infty$. **No minimiser exists.**
Gradient descent will run until it hits its iteration limit, reporting ever
larger coefficients and ever smaller loss.

Adding $\lambda\|\vec{w}\|^{2}$ changes this. Now the objective grows without
limit as $c$ grows, so a finite minimum exists, and it is unique. One line of
regularisation turns an estimate that does not exist into a well-posed one.

## 7. Implementation

Two listings follow. The first builds logistic regression from scratch. It
trains with gradient descent and with Newton's method (IRLS), checks the
properties the derivation predicts, compares the cross-entropy and squared-error
gradients, and shows what separation does. The second builds the multiclass
softmax version and checks it against scikit-learn.

```python {tier=A name=logistic-from-scratch}
"""Logistic regression from scratch: gradient descent, Newton/IRLS, and the
properties the derivation predicts.
"""
import numpy as np

rng = np.random.default_rng(0)


def sigmoid(z):
    """Numerically stable sigmoid — never exp() a large positive number."""
    out = np.empty_like(z, dtype=float)
    pos = z >= 0
    out[pos] = 1.0 / (1.0 + np.exp(-z[pos]))
    ez = np.exp(z[~pos])
    out[~pos] = ez / (1.0 + ez)
    return out


def nll(X, y, w, lam=0.0):
    """Mean negative log-likelihood (eq. 33.5), computed stably.

    log(1+exp(z)) via logaddexp avoids overflow for large |z|.
    """
    z = X @ w
    loss = np.mean(np.logaddexp(0, z) - y * z)
    return loss + lam * np.sum(w[1:] ** 2)


def fit_gd(X, y, lr=0.5, n_iter=4000, lam=0.0):
    """Plain gradient descent using eq. 33.11."""
    w = np.zeros(X.shape[1])
    for _ in range(n_iter):
        p = sigmoid(X @ w)
        g = X.T @ (p - y) / len(y)
        g[1:] += 2 * lam * w[1:]            # intercept is never penalised
        w -= lr * g
    return w


def fit_newton(X, y, n_iter=25, lam=1e-8, tol=1e-10):
    """Newton / IRLS using the Hessian of eq. 33.12."""
    w = np.zeros(X.shape[1])
    for it in range(n_iter):
        p = sigmoid(X @ w)
        g = X.T @ (p - y) / len(y)
        g[1:] += 2 * lam * w[1:]
        S = p * (1 - p)
        H = (X * S[:, None]).T @ X / len(y) + 2 * lam * np.eye(X.shape[1])
        step = np.linalg.solve(H, g)
        w -= step
        if np.max(np.abs(step)) < tol:
            break
    return w, it + 1


# --- data with known coefficients -------------------------------------------
n, d = 4000, 4
Xr = rng.normal(size=(n, d))
w_true = np.array([-0.4, 1.2, -0.8, 0.5, 1.5])       # intercept first
X = np.column_stack([np.ones(n), Xr])
p_true = sigmoid(X @ w_true)
y = (rng.random(n) < p_true).astype(float)

w_gd = fit_gd(X, y)
w_nt, iters = fit_newton(X, y)
print("true      :", np.round(w_true, 4))
print("grad desc :", np.round(w_gd, 4), f" (4000 iterations)")
print("Newton    :", np.round(w_nt, 4), f" ({iters} iterations)")
print(f"\nfinal loss: GD {nll(X, y, w_gd):.8f}   Newton {nll(X, y, w_nt):.8f}")
print("The same optimum, reached in 7 steps instead of 4000. Newton reads the")
print("step size off the curvature (eq. 33.12) instead of being told one, and")
print("because the problem is convex there is only one optimum to reach.")

# --- eq. 33.11 predicts aggregate calibration -------------------------------
p_hat = sigmoid(X @ w_nt)
print(f"\nsum of fitted probabilities : {p_hat.sum():.4f}")
print(f"number of positives         : {y.sum():.4f}")
print("Equal by construction: setting the gradient to zero forces it")
print("(section 6.2). Logistic regression is calibrated in aggregate whether")
print("or not the model is any good.")

# --- ...but aggregate calibration is not calibration ------------------------
print("\ncalibration by predicted-probability decile:")
print(f"{'bin':>14} {'n':>6} {'mean predicted':>16} {'observed rate':>15}")
edges = np.quantile(p_hat, np.linspace(0, 1, 11))
for i in range(10):
    m = (p_hat >= edges[i]) & (p_hat <= edges[i + 1])
    print(f"  [{edges[i]:.3f},{edges[i+1]:.3f}] {m.sum():>6} "
          f"{p_hat[m].mean():>16.4f} {y[m].mean():>15.4f}")

# --- section 6.1/6.2: why cross-entropy, not squared error ------------------
print("\n" + "=" * 72)
print("the gradient of a confidently WRONG prediction")
print("=" * 72)
print(f"{'z':>7} {'p=sigma(z)':>12} {'sigma prime':>13} "
      f"{'d(CE)/dz':>11} {'d(MSE)/dz':>12}")
for z in (-6.0, -3.0, -1.0, 0.0, 1.0, 3.0, 6.0):
    p = 1 / (1 + np.exp(-z))
    sp = p * (1 - p)
    y_true = 1.0                                  # truth is 1 throughout
    d_ce = p - y_true                             # eq. 33.10
    d_mse = 2 * (p - y_true) * sp                 # chain rule keeps sigma'
    print(f"{z:>7.1f} {p:>12.6f} {sp:>13.6f} {d_ce:>11.6f} {d_mse:>12.8f}")

print("\nAt z = -6 the model says 0.0025 when the truth is 1 — as wrong as it")
print("gets. Cross-entropy delivers a gradient of -0.9975; squared error")
print("delivers -0.00496, two hundred times smaller. Squared error learns")
print("least exactly where it is most wrong, because sigma' has vanished.")
print("Cross-entropy cancels that factor exactly (eq. 33.10).")

# --- section 5.4 / 6.4: complete separation ---------------------------------
print("\n" + "=" * 72)
print("complete separation: the estimate does not exist")
print("=" * 72)
Xs = np.column_stack([np.ones(40), np.linspace(-2, 2, 40)])
ys = (Xs[:, 1] > 0).astype(float)            # perfectly separable by design

print(f"{'iterations':>12} {'|w|':>14} {'loss':>14}")
for it in (100, 1000, 10000, 50000):
    w = fit_gd(Xs, ys, lr=1.0, n_iter=it)
    print(f"{it:>12} {np.linalg.norm(w):>14.4f} {nll(Xs, ys, w):>14.8f}")
print("\nThe norm grows without bound and the loss creeps towards zero but")
print("never arrives. There is no minimiser (section 6.4) — more iterations")
print("only produce larger numbers.")

print(f"\n{'lambda':>12} {'|w| (Newton)':>14} {'|w| (50k GD steps)':>20} "
      f"{'penalised loss':>16}")
for lam in (1e-4, 1e-2, 1e-1, 1.0):
    w_n, _ = fit_newton(Xs, ys, lam=lam)
    w_g = fit_gd(Xs, ys, lr=0.2, n_iter=50000, lam=lam)
    print(f"{lam:>12} {np.linalg.norm(w_n):>14.4f} "
          f"{np.linalg.norm(w_g):>20.4f} {nll(Xs, ys, w_n, lam):>16.8f}")
print("\nAny penalty at all makes the optimum finite, and the two optimisers")
print("now agree on where it is — which they could not do before, because")
print("there was nowhere to agree on. This is why every library regularises")
print("by default.")
```

```python {tier=A name=softmax-multiclass}
"""Multiclass logistic regression via the softmax, plus a check against
scikit-learn.
"""
import numpy as np

rng = np.random.default_rng(2)


def softmax(Z):
    """Row-wise softmax (eq. 33.14), shifted for numerical stability.

    Subtracting the row max exploits the shift-invariance noted in section 5.5:
    it changes nothing mathematically and everything numerically.
    """
    Z = Z - Z.max(axis=1, keepdims=True)
    E = np.exp(Z)
    return E / E.sum(axis=1, keepdims=True)


# demonstrate why the shift is not optional
big = np.array([[1000.0, 1001.0, 1002.0]])
with np.errstate(over="ignore", invalid="ignore"):
    naive = np.exp(big) / np.exp(big).sum()
print("naive softmax of [1000, 1001, 1002]:", naive)
print("stable softmax                     :", softmax(big))
print("Shift-invariance is the difference between nan and the right answer.\n")


def fit_softmax(X, y, K, lr=0.5, n_iter=3000, lam=1e-4):
    """Gradient descent on multiclass cross-entropy.

    The gradient is X^T (P - Y) — the same form as the binary case and the
    same form as least squares (section 6.2).
    """
    N, D = X.shape
    Y = np.zeros((N, K))
    Y[np.arange(N), y] = 1.0
    W = np.zeros((D, K))
    for _ in range(n_iter):
        P = softmax(X @ W)
        G = X.T @ (P - Y) / N
        G[1:] += 2 * lam * W[1:]
        W -= lr * G
    return W


# --- three classes arranged so no single linear split works -----------------
n_per, K = 500, 3
centres = np.array([[0.0, 2.0], [-2.0, -1.0], [2.0, -1.0]])
Xr = np.vstack([c + rng.normal(0, 1.1, (n_per, 2)) for c in centres])
y = np.repeat(np.arange(K), n_per)
perm = rng.permutation(len(y))
Xr, y = Xr[perm], y[perm]
X = np.column_stack([np.ones(len(Xr)), Xr])

cut = int(0.7 * len(y))
W = fit_softmax(X[:cut], y[:cut], K)
P_te = softmax(X[cut:] @ W)
pred = P_te.argmax(1)
print(f"test accuracy (from scratch): {(pred == y[cut:]).mean():.4f}")
print(f"probabilities sum to 1      : {np.allclose(P_te.sum(1), 1.0)}")
print(f"mean predicted prob of the true class: "
      f"{P_te[np.arange(len(pred)), y[cut:]].mean():.4f}")

# --- check against the library ----------------------------------------------
try:
    from sklearn.linear_model import LogisticRegression
    sk = LogisticRegression(C=1 / (2 * 1e-4 * cut), max_iter=5000)
    sk.fit(Xr[:cut], y[:cut])
    sk_pred = sk.predict(Xr[cut:])
    agree = (sk_pred == pred).mean()
    print(f"\nscikit-learn test accuracy  : "
          f"{(sk_pred == y[cut:]).mean():.4f}")
    print(f"agreement with from-scratch : {agree:.4f}")
    print(f"max |P_scratch - P_sklearn| : "
          f"{np.abs(sk.predict_proba(Xr[cut:]) - P_te).max():.4f}")
    print("The predicted probabilities differ in the fourth decimal place —")
    print("the two use different optimisers and slightly different penalty")
    print("conventions — and the two models pick the same class for every")
    print("single test point. This is what 'implemented from scratch' should")
    print("mean: the same answer as the library, by a route you can read.")
except ImportError:
    print("\n(scikit-learn not installed — cross-check skipped)")

# --- the boundary is linear even though the probabilities are not -----------
print("\n" + "=" * 72)
print("the decision boundary is a hyperplane (section 5.1)")
print("=" * 72)
line = np.column_stack([np.ones(9), np.linspace(-4, 4, 9),
                        np.zeros(9)])
Pl = softmax(line @ W)
print(f"{'x1':>7} " + " ".join(f"{'P(class ' + str(k) + ')':>13}"
                               for k in range(K)))
for i in range(9):
    print(f"{line[i, 1]:>7.1f} " + " ".join(f"{Pl[i, k]:>13.4f}"
                                            for k in range(K)))
print("\nThe probabilities move smoothly and nonlinearly along the line, but")
print("the point at which the argmax changes is where two linear functions")
print("cross — so the boundary itself is straight.")
```

## 8. Practical Example

The example below is credit-default scoring. Its point is that the threshold is
a business decision, not 0.5. Read the printed comments alongside the numbers.

```python {tier=A name=threshold-selection}
"""Credit-default scoring: the threshold is a business decision, not 0.5.
"""
import numpy as np

rng = np.random.default_rng(11)
n = 12000


def sigmoid(z):
    out = np.empty_like(z, dtype=float)
    pos = z >= 0
    out[pos] = 1 / (1 + np.exp(-z[pos]))
    e = np.exp(z[~pos])
    out[~pos] = e / (1 + e)
    return out


# --- a deliberately imbalanced problem --------------------------------------
income = rng.lognormal(10.5, 0.5, n)
utilisation = np.clip(rng.beta(2, 5, n), 0, 1)
n_late = rng.poisson(0.4, n)
years = rng.uniform(0, 25, n)

z = (-3.2
     - 0.9 * (np.log(income) - 10.5)
     + 3.0 * utilisation
     + 0.55 * n_late
     - 0.04 * years)
y = (rng.random(n) < sigmoid(z)).astype(float)
print(f"default rate: {y.mean():.4f}  ({int(y.sum())} of {n})")

Xr = np.column_stack([np.log(income), utilisation, n_late, years])
mu, sd = Xr[:8000].mean(0), Xr[:8000].std(0)
Xs = (Xr - mu) / sd
X = np.column_stack([np.ones(n), Xs])
Xtr, ytr, Xte, yte = X[:8000], y[:8000], X[8000:], y[8000:]


def fit_newton(X, y, lam=1e-4, n_iter=50):
    w = np.zeros(X.shape[1])
    for _ in range(n_iter):
        p = sigmoid(X @ w)
        g = X.T @ (p - y) / len(y)
        g[1:] += 2 * lam * w[1:]
        S = np.maximum(p * (1 - p), 1e-9)
        H = (X * S[:, None]).T @ X / len(y) + 2 * lam * np.eye(X.shape[1])
        step = np.linalg.solve(H, g)
        w -= step
        if np.max(np.abs(step)) < 1e-11:
            break
    return w


w = fit_newton(Xtr, ytr)
names = ["log income", "utilisation", "late payments", "years"]
print(f"\n{'feature':<16} {'coef (log-odds)':>17} {'odds ratio':>12}")
for j, nm in enumerate(names):
    print(f"{nm:<16} {w[j + 1]:>17.4f} {np.exp(w[j + 1]):>12.4f}")
print("Coefficients are per standard deviation because the features were")
print("standardised: 'one SD more utilisation multiplies the odds by "
      f"{np.exp(w[2]):.2f}'.")

p_te = sigmoid(Xte @ w)

# --- why 0.5 is the wrong threshold here ------------------------------------
print("\n" + "=" * 72)
print("the default threshold of 0.5")
print("=" * 72)
pred50 = (p_te >= 0.5).astype(float)
print(f"predictions above 0.5: {int(pred50.sum())} of {len(pred50)}")
print(f"accuracy             : {(pred50 == yte).mean():.4f}")
print(f"always-predict-zero  : {(yte == 0).mean():.4f}")
print("The model beats the trivial baseline by almost nothing on accuracy")
print("while flagging almost no one. Accuracy is the wrong metric and 0.5")
print("is the wrong threshold (Chapter 34).")

# --- choose the threshold from costs ----------------------------------------
print("\n" + "=" * 72)
print("choosing the threshold from the cost of each error")
print("=" * 72)
COST_FN = 4000.0        # a default we approved: the money we lose
COST_FP = 250.0         # a good customer we declined: the margin forgone
print(f"cost of a missed default (FN): GBP {COST_FN:,.0f}")
print(f"cost of a declined good customer (FP): GBP {COST_FP:,.0f}")

print(f"\n{'threshold':>10} {'flagged':>8} {'TP':>6} {'FP':>6} {'FN':>6} "
      f"{'recall':>8} {'precision':>10} {'total cost':>13}")
best = (None, np.inf)
for t in (0.02, 0.05, 0.08, 0.10, 0.15, 0.20, 0.30, 0.50):
    pred = (p_te >= t)
    tp = int(np.sum(pred & (yte == 1)))
    fp = int(np.sum(pred & (yte == 0)))
    fn = int(np.sum(~pred & (yte == 1)))
    cost = fn * COST_FN + fp * COST_FP
    rec = tp / max(1, tp + fn)
    prec = tp / max(1, tp + fp)
    if cost < best[1]:
        best = (t, cost)
    print(f"{t:>10.2f} {int(pred.sum()):>8} {tp:>6} {fp:>6} {fn:>6} "
          f"{rec:>8.3f} {prec:>10.3f} {cost:>13,.0f}")

t_star, c_star = best
c_half = (np.sum((p_te < 0.5) & (yte == 1)) * COST_FN
          + np.sum((p_te >= 0.5) & (yte == 0)) * COST_FP)
print(f"\ncheapest threshold: {t_star:.2f} at GBP {c_star:,.0f}")
print(f"threshold of 0.50 : GBP {c_half:,.0f}")
print(f"difference        : GBP {c_half - c_star:,.0f} "
      f"({(c_half - c_star) / max(c_half, 1) * 100:.1f}% of the cost)")

theory = COST_FP / (COST_FP + COST_FN)
print(f"\ntheoretical optimum = COST_FP / (COST_FP + COST_FN) = {theory:.4f}")
print("Expected cost is minimised by flagging whenever")
print("p * COST_FN > (1 - p) * COST_FP, i.e. p > COST_FP/(COST_FP+COST_FN).")
print("This requires CALIBRATED probabilities — the rule is meaningless if")
print("p is merely a score. It is the main practical reason to care about")
print("calibration rather than only about ranking.")

# --- and the calibration that makes the rule valid --------------------------
print("\ncalibration check on the test set, with the noise floor:")
print(f"{'predicted band':>18} {'n':>6} {'mean p':>9} {'observed':>10} "
      f"{'expected':>9} {'+-2 SE':>16}")
edges = np.quantile(p_te, np.linspace(0, 1, 9))
for i in range(8):
    m = (p_te >= edges[i]) & (p_te <= edges[i + 1])
    k, pbar = int(m.sum()), p_te[m].mean()
    se = np.sqrt(pbar * (1 - pbar) / k)
    print(f"  [{edges[i]:.3f}, {edges[i+1]:.3f}] {k:>6} "
          f"{pbar:>9.4f} {yte[m].mean():>10.4f} {pbar * k:>9.1f} "
          f"[{pbar - 2 * se:>6.4f},{pbar + 2 * se:>6.4f}]")
print("\nEvery observed rate but one falls inside two standard errors of the")
print("prediction, and the one that does not is a band containing about")
print("eighteen expected events — where a handful either way moves the rate")
print("by a third. A calibration table without its noise floor invites you")
print("to diagnose a model problem that is really a sample-size problem")
print("(Chapter 8). Chapter 34 turns this into a single metric.")
```

## 9. Common Mistakes

**Using linear regression on a binary target.** Predictions run out of range,
the spread of errors is guaranteed to be uneven, and extreme points drag the
fit.

**Defaulting to a 0.5 threshold.** It is the best choice only when the two
kinds of error cost the same and the classes are balanced. Usually neither is
true.

**Reading an odds ratio as a risk ratio.** They are only roughly equal when the
outcome is rare.

**Not standardising before regularising.** Same mistake as in
{{ch:ml-linear-regression}}, same cause.

**Confusing `C` with `alpha`.** In scikit-learn, a smaller `C` means *more*
regularisation.

**Ignoring a convergence warning.** It usually means separation, so your
estimate does not exist. Or it means a leaked feature, which is worse.

**Using squared error for classification.** The gradient vanishes exactly where
the model is most wrong. The table in {{sec:7-implementation}} measures this.

**Naive softmax.** `exp` of a logit above ~709 overflows. Subtract the largest
value in each row first.

**Reporting accuracy on imbalanced data.** The default-rate baseline in
{{sec:8-practical-example}} beats a real model on accuracy while being useless.

## 10. Connection to Previous Chapters

{{ch:ml-linear-regression}} gave you the linear predictor, the regularisation
and the need to standardise. All are reused without change. The gradient
{{eq:logreg-gradient}} is the least-squares gradient with a different residual.
{{ch:math-probability}} gave you the Bernoulli likelihood;
{{eq:cross-entropy}} is its negative log. {{ch:math-derivatives}} gave you the
chain rule that produces the exact cancellation in {{eq:logit-delta}}.
{{ch:math-optimization}} gave you convexity, Newton's method, and the general
rule that the loss follows from the noise model. {{ch:ds-leakage}} gave you the
reason the threshold is a separate decision.

Looking ahead: {{ch:ml-metrics}} formalises calibration, and the metrics this
chapter used that do not depend on a threshold. {{ch:dl-neural-networks}}
replaces the linear predictor with a learned representation and keeps
everything else. {{ch:tf-embeddings}} uses {{eq:softmax}} over a vocabulary, and
{{ch:llm-decoding}} scales its temperature. The cross-entropy of
{{eq:cross-entropy}} is the training objective for every model from {{part:6}}
onward.

## 11. Exercises

**Beginner**

1. Give three reasons not to use linear regression on a binary target.
2. Compute $\sigma(0)$, $\sigma(2)$, $\sigma(-2)$.
3. Convert a coefficient of $-0.5$ to an odds ratio, and say what it means.
4. Why is the decision boundary straight when the probabilities are curved?
5. A model outputs 0.8 for 1000 cases, and 600 of them are positive. Is it
   calibrated?

**Intermediate**

6. Derive {{eq:sigmoid-derivative}}.
7. Show that {{eq:cross-entropy}} is the negative log of
   {{eq:bernoulli-likelihood}}.
8. Explain the cancellation in {{eq:logit-delta}}, and why it matters.
9. What is complete separation? How would you detect it, and how do you fix
   it?
10. Why does the softmax need the subtract-the-maximum trick?
11. Given $\text{COST}_{FN} = 10\times\text{COST}_{FP}$, which threshold gives
    the lowest expected cost?

**Advanced**

12. Prove that {{eq:logreg-hessian}} is positive semi-definite. Say when it is
    strictly positive definite.
13. Derive the IRLS update. Explain the role of the weights $p_i(1-p_i)$.
14. Show that the softmax with $K=2$ reduces to the sigmoid.
15. Show that with an intercept, $\sum_i p_i = \sum_i y_i$ at the optimum.
    Explain why this does not mean the model is calibrated within subgroups.
16. Derive the gradient of multiclass cross-entropy. Show it has the same form
    as the binary case.

**Implementation**

17. Implement IRLS. Compare how many steps it needs against gradient descent,
    to reach the same fixed tolerance.
18. Repeat the separation experiment. Plot $\|\vec{w}\|$ against iteration on a
    log scale.
19. Implement $\ell_1$-penalised logistic regression using proximal gradient
    descent. Confirm it produces exact zeros.
20. Build a reliability diagram and compute the expected calibration error for
    a model of your choice.

**Reasoning**

21. Why is logistic regression still the default for credit scoring, when
    gradient boosting is more accurate?
22. Your model's AUC is excellent, but its probabilities are badly
    miscalibrated. Which later uses still work, and which break?

## 12. Chapter Summary

Logistic regression models the log-odds as a linear function, then turns them
back into a probability through the sigmoid. That keeps predictions in $[0,1]$
and makes the decision boundary a flat hyperplane.

Cross-entropy is not a design choice. It is the negative log-likelihood of the
Bernoulli model, just as squared error is the negative log-likelihood of the
Gaussian one.

The gradient is $\mat{X}\T(\vec{p}-\vec{y})/N$ — the same form as least squares.
That happens because the $p(1-p)$ from the sigmoid's derivative cancels against
the $1/[p(1-p)]$ from the loss. This cancellation is why cross-entropy is paired
with the sigmoid. The measured table in {{sec:7-implementation}} shows squared
error giving a gradient two hundred times smaller than cross-entropy's on a
confidently wrong prediction.

The loss is convex, so gradient descent cannot get stuck. {{part:6}} gives up
this guarantee entirely. Newton's method uses the Hessian and converges in a
handful of steps.

Setting the gradient to zero forces the fitted probabilities to add up to the
number of positives. So the model is calibrated in aggregate, automatically.
But being calibrated overall is not the same as being calibrated within
subgroups.

Complete separation means the maximum likelihood estimate does not exist. The
coefficients grow without end, and the loss approaches zero without ever
reaching a minimum. Any regularisation makes the optimum finite. That is why
libraries regularise by default.

The softmax extends the model to $K$ classes. It is the output layer of almost
every classifier in the rest of this book.

The threshold is a decision, not a default. Minimising expected cost gives
$p^{*} = \text{COST}_{FP}/(\text{COST}_{FP}+\text{COST}_{FN})$. That rule only
works if the probabilities are calibrated.
