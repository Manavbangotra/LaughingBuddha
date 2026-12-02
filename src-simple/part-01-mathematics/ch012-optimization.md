---
id: math-optimization
number: 12
part: I
tier: focused
status: reviewed
requires: [math-derivatives, math-norms, math-random-vars, math-eigen]
provides: [convex-function, local-minimum, global-minimum, saddle-point,
           gradient-descent, learning-rate, stochastic-gradient-descent,
           momentum-term, regularisation-term, cross-entropy-term]
citations: [boyd2004, robbins1951, kingma2015, goodfellow2016]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Write an optimisation problem formally. Pick out its objective (what you
   want to make small), its variables (what you can change) and its
   constraints (the rules you must obey).
2. Define convexity. Explain why convex problems have no local minima for you
   to get stuck in.
3. Implement gradient descent and explain what the learning rate does.
4. Derive the largest stable learning rate for a quadratic. Explain what
   happens if you go past it.
5. Explain why the condition number controls how fast you converge, and why
   standardising features helps.
6. Explain why stochastic gradient descent works. State the conditions under
   which it converges.
7. Explain why saddle points, not local minima, are the real obstacle in high
   dimensions.
8. Explain how momentum speeds up descent, and how regularisation matches a
   prior belief about the weights.

## 2. Why This Matters

This chapter is where all of Part I comes together. Training a model is an
*optimisation problem*: a search for the inputs that make some number as small
as possible. You define a loss, compute its gradient, step downhill, and
repeat. Parts VI onward bring in many techniques: Adam, learning-rate
schedules, warmup, weight decay, gradient clipping, and choosing a batch size.
Every one of them is a change to the loop in this chapter. None of them make
sense without it.

Three ideas are worth setting out at the start, because they shape everything
that comes later.

**Neural network training is not convex, and that is fine.** The theory of
convex optimisation gives clean guarantees, but they do not apply here. It is
more useful to understand *why* they do not apply, and why gradient descent
works anyway. That beats both pretending the problem is convex and deciding
that nothing at all can be said.

**The learning rate is the most important hyperparameter, and there is a
reason for that.** A *hyperparameter* is a setting you choose before training,
rather than one the model learns. {{sec:6-mathematical-foundation}} derives the
exact point where training becomes unstable for a quadratic, and that point
depends on the curvature. This explains why the right learning rate can differ
by orders of magnitude (factors of 10, 100, 1,000) between models. It also
explains why schedules exist.

**Stochastic gradient descent is not a rough shortcut people put up with.** It
is faster than full-batch descent in real clock time. *And* its noise seems to
help the model generalise, meaning do well on new data it has not seen. The
reason it works rests on the linearity of expectation from
{{ch:math-random-vars}}. The conditions for it to converge come from a 1951
paper about a completely different problem {{cite:robbins1951}}.

## 3. Prerequisites

You need {{ch:math-derivatives}} for gradients, the chain rule and the Hessian.
This chapter is where that one gets put to use. You need {{ch:math-norms}} for
the penalties in {{sec:5-formal-explanation}}. You need {{ch:math-eigen}} for
eigenvalues and the condition number, which control convergence. You need
{{ch:math-random-vars}} for the argument about expectations that justifies SGD
(stochastic gradient descent).

## 4. Intuitive Explanation

### 4.1 The landscape picture

Imagine the loss as a landscape. The horizontal positions are the parameters.
The height is the loss. Training means finding a low point.

You are standing somewhere in thick fog. All you can feel is the slope beneath
your feet. That slope is the gradient. The strategy is simple: feel which way
is downhill, take a step, and repeat.

The picture is useful. But in one way it actively misleads you. Your mind fills
in a two-dimensional landscape with a few valleys. Real loss surfaces have
millions of dimensions, and geometry in high dimensions is nothing like that
picture ({{ch:math-vectors}}). {{sec:6-mathematical-foundation}} explains what
really changes.

### 4.2 Convexity is the property that makes optimisation easy

A {{term:convex-function}} is shaped like a bowl. Pick any two points on its
graph and draw a straight line between them. The line never dips below the
graph.

This has a decisive consequence. **For a convex function, every local minimum
is a global minimum.** A *local minimum* is a point lower than everything right
around it. A *global minimum* is the lowest point anywhere. In a bowl, those
are the same. There is nowhere to get stuck. Find a point where the gradient is
zero and you are done. That is proven, not just hoped.

Linear regression, logistic regression, and SVMs (support vector machines) all
have convex objectives. That is why they have reliable solvers and give the
same answer every time you run them ({{ch:ml-linear-regression}},
{{ch:ml-logistic}}, {{ch:ml-svm}}).

Neural networks do not. Their loss surfaces have many local minima, huge flat
regions, and far more saddle points. No one can guarantee you have found the
best possible point, and no such guarantee is likely ever to exist.

> IMPORTANT: The practical answer is not despair. In experiments, most local
> minima of large networks turn out to have similar loss values. So finding *a*
> good one is usually enough. The real difficulties lie elsewhere: saddle
> points, poor conditioning (very uneven curvature), and the way learning rate
> and curvature interact. That is why this chapter spends more time on those
> than on local minima.

### 4.3 Gradient descent

The algorithm is one line:

$$
\vec{x}_{t+1} = \vec{x}_t - \eta\,\nabla f(\vec{x}_t)
$$ (eq:gradient-descent)

You compute the gradient, step against it, and repeat. The gradient points
uphill ({{ch:math-derivatives}}), so its negative points downhill. The symbol
$\eta$ is the {{term:learning-rate}}. It controls how far each step goes.

That single number decides whether a model trains or not:

- **Too small:** you make correct progress, but very slowly. You need thousands
  of extra iterations (steps).
- **Too large:** you overshoot the minimum and land higher up the other side.
  Then you overshoot again, worse each time. The loss *diverges*, meaning it
  blows up, until it becomes `nan` (not a number).
- **Just right:** you converge quickly.

Think of pushing a ball into the bottom of a bowl. Push too gently and it
creeps. Push too hard and it flies up the far side and out.

The window between "too small" and "too large" can be narrow. Where it sits
depends on the curvature of the loss, which is exactly what
{{sec:6-mathematical-foundation}} measures.

### 4.4 Stochastic gradient descent

Computing the gradient over a million examples just to take one step is
wasteful. A gradient computed on 32 randomly chosen examples points in roughly
the same direction. And it costs 1/30,000 as much.

That is {{term:stochastic-gradient-descent}}. "Stochastic" means it involves
randomness. The small random group of examples is called a *minibatch*. The
gradient estimate is noisy. But by the linearity of expectation
({{ch:math-random-vars}}) it is **unbiased**, meaning correct on average. And
you can take 30,000 noisy steps in the time one exact step would take. For any
realistic dataset, that trade wins by a huge margin.

In plain words: asking 32 random people for directions is not perfect, but it
is so much faster that you can ask again and again and still arrive sooner.

The noise turns out to be a benefit as well as a cost. It can shake the
optimiser out of sharp minima and narrow valleys. Experiments also keep
finding a link between the noise level and how well the final model
generalises. The noise level is set by the batch size and the learning rate
({{ch:dl-optimizers}}).

## 5. Formal Explanation

### 5.1 The optimisation problem

$$
\min_{\vec{x} \in \R^{n}} f(\vec{x})
\quad\text{subject to}\quad
g_i(\vec{x}) \le 0, \quad h_j(\vec{x}) = 0
$$ (eq:optimisation-problem)

Here $f$ is the objective, the thing you want to minimise. $\vec{x}$ holds the
decision variables, the things you are free to choose. The $g_i$ and $h_j$
are constraints: inequality constraints (must be at most zero) and equality
constraints (must be exactly zero). Most machine learning problems are
**unconstrained**. Instead of hard rules, you add penalties to $f$
({{sec:5-formal-explanation}} below).

A point $\vec{x}^{*}$ is a {{term:local-minimum}} if $f(\vec{x}^{*}) \le
f(\vec{x})$ for all $\vec{x}$ nearby, and a {{term:global-minimum}} if the
inequality holds everywhere. In other words, a local minimum beats its
neighbours. A global minimum beats every point.

At any interior minimum (one not on the edge of the allowed region), the
gradient is zero:

$$
\nabla f(\vec{x}^{*}) = \vec{0}
$$ (eq:first-order-condition)

This condition is *necessary* but not enough on its own. Maxima and saddle
points also have zero gradient. The second-order condition tells them apart.
At a minimum, the Hessian is positive semi-definite. That means all its
eigenvalues are $\ge 0$ ({{ch:math-eigen}}). Each eigenvalue is the curvature
along one direction, so this says the surface does not bend downward in any
direction.

{#tbl:stationary-points caption="Classifying a stationary point by the eigenvalues of the Hessian. In high dimensions the last row is overwhelmingly the most common."}

| Hessian eigenvalues | Point type |
|---|---|
| all positive | local minimum |
| all negative | local maximum |
| mixed signs | {{term:saddle-point}} |
| some zero | degenerate; higher-order test needed |

A *stationary point* is any point where the gradient is zero. A saddle point
is shaped like a horse's saddle or a mountain pass: uphill in one direction,
downhill in another.

### 5.2 Convexity

$f$ is convex if for all $\vec{x}, \vec{y}$ and $\lambda \in [0,1]$:

$$
f(\lambda\vec{x} + (1-\lambda)\vec{y}) \le \lambda f(\vec{x}) + (1-\lambda)f(\vec{y})
$$ (eq:convexity)

In plain words: the function's value at any point between two others is never
above the straight line joining them. That is the bowl shape written as a
formula.

If $f$ can be differentiated twice, this is the same as saying the Hessian is
positive semi-definite everywhere. The surface curves upward, or stays flat,
in every direction at every point.

Two properties are what matter:

1. Every local minimum is global.
2. The first-order condition {{eq:first-order-condition}} is enough on its
   own, not just necessary. Zero gradient means you have found the minimum.

Some useful operations keep a function convex. A sum of convex functions with
non-negative weights is convex. So is a convex function composed with an
*affine map* (a linear map plus a shift). So is the pointwise maximum of convex
functions (taking the largest value at each point). This is how you spot
convexity in practice. You recognise how the function was built, rather than
checking {{eq:convexity}} directly. Squared error fed a linear model is convex.
The same loss fed a two-layer network is not. That is because composing two
convex functions does not always give a convex function.

{{cite:boyd2004}} is the standard reference. It draws a line between problems
that can be solved efficiently and problems that cannot. That line is why the
convex/non-convex distinction is worth learning.

### 5.3 Gradient descent and its convergence

The update is {{eq:gradient-descent}}. Suppose $f$ is convex with an
**$L$-Lipschitz gradient**. That means
$\norm{\nabla f(\vec{x}) - \nabla f(\vec{y})} \le L\norm{\vec{x} - \vec{y}}$.
It puts a limit on how fast the gradient can change as you move. Then gradient
descent with $\eta \le 1/L$ converges. For convex $f$ it does so at rate
$O(1/t)$: after t steps, the error shrinks roughly like one over t. For
*strongly* convex $f$ (a bowl with curvature bounded away from zero) it
converges geometrically. That means the error is cut by a fixed fraction at
every step, which is much faster.

For a quadratic, $L$ is the largest eigenvalue of the Hessian. The convergence
rate depends on the condition number
$\kappa = \lambda_{\max}/\lambda_{\min}$ ({{ch:math-eigen}}). The condition
number is the ratio of the steepest curvature to the shallowest:

$$
\text{iterations to a given accuracy} \sim O(\kappa)
$$ (eq:convergence-conditioning)

A poorly conditioned problem is slow. No single learning rate can fix it. The
step size that is stable in the steepest direction is far too small for the
shallowest. {{sec:6-mathematical-foundation}} shows why.

In plain words: one step size must suit both a cliff and a gentle slope. Safe
for the cliff means painfully slow on the slope.

### 5.4 Stochastic gradient descent

$$
\vec{x}_{t+1} = \vec{x}_t - \eta_t\,\nabla f_{B_t}(\vec{x}_t)
$$ (eq:sgd)

Here $f_{B_t}$ is the loss on a random minibatch $B_t$. The batch is chosen at
random, and expectation is linear. So:

$$
\E[\nabla f_{B}(\vec{x})] = \nabla f(\vec{x})
$$ (eq:sgd-unbiased)

The estimate is unbiased: on average it equals the true gradient. Its variance
(how much it scatters) falls as $1/\lvert B\rvert$. So larger batches give less
noisy gradients. But each step costs more, in the same proportion.

{{cite:robbins1951}} set out the conditions for convergence, decades before
anyone used them on neural networks. For a step size $\eta_t$ that shrinks
over time:

$$
\sum_{t=1}^{\infty}\eta_t = \infty
\qquad\text{and}\qquad
\sum_{t=1}^{\infty}\eta_t^{2} < \infty
$$ (eq:robbins-monro)

The first condition says the steps must not shrink so fast that you run out of
distance. You must still be able to reach the minimum from anywhere. The second
says they must shrink fast enough for the noise to average out in the end. A
schedule like $\eta_t = \eta_0/t$ meets both. A constant learning rate meets
the first but not the second. That is why SGD with a constant rate ends up in
a *neighbourhood* of the best point, jittering around it, rather than at it.
It is also why learning rates are lowered at the end of training
({{ch:dl-lr-schedules}}).

In plain words: take big strides to cover ground, then smaller and smaller
steps so the random wobble settles down.

### 5.5 Momentum

{{term:momentum-term}} keeps a running average of recent gradients:

$$
\vec{v}_{t+1} = \beta\vec{v}_t + \nabla f(\vec{x}_t), \qquad
\vec{x}_{t+1} = \vec{x}_t - \eta\,\vec{v}_{t+1}
$$ (eq:momentum)

The value of $\beta$ is usually 0.9. Gradients that keep pointing the same way
build up. Gradients that flip back and forth cancel out. Picture a narrow
valley, which is the poorly conditioned case. Plain descent bounces from wall
to wall. Momentum cancels the bouncing and speeds up along the valley floor.

It works like a heavy ball rolling downhill. It keeps going in the direction
it has been going, and small side-to-side bumps barely move it.

Along a direction that is steadily downhill, the effective step size grows by
about $1/(1-\beta)$. So $\beta = 0.9$ gives about a tenfold speed-up along such
directions, because one divided by 0.1 is ten.

### 5.6 Regularisation is a prior

You add a penalty to the objective:

$$
\Loss_{\text{reg}}(\vec{w}) = \Loss(\vec{w}) + \lambda R(\vec{w})
$$ (eq:regularisation)

Here $R = \norm{\vec{w}}_2^{2}$ gives {{term:regularisation-term}} of the $L_2$
kind (the sum of squared weights). Or $\norm{\vec{w}}_1$ gives $L_1$ (the sum
of absolute weights) ({{ch:math-norms}}). Either way, large weights cost
extra, so the model prefers small ones.

This has an exact reading in Bayesian terms. In Bayesian statistics, a *prior*
is what you believe before seeing data, and the *posterior* is what you believe
after. Maximising the posterior ({{ch:math-probability}}) means maximising the
likelihood times the prior. Taking logs turns that product into a sum:

$$
\argmax_{\vec{w}} \big[\log p(\Data \given \vec{w}) + \log p(\vec{w})\big]
$$ (eq:map)

Flip the sign to turn it into a minimisation. Then the first term is the loss
and the second is the penalty. A Gaussian prior
$p(\vec{w}) \propto \exp(-\norm{\vec{w}}^{2}/2\tau^{2})$
gives $\log p(\vec{w}) = -\norm{\vec{w}}^{2}/2\tau^{2}$ plus a constant. That
is exactly an $L_2$ penalty. A Laplace prior gives $L_1$.

> MATH NOTE: This is not an analogy. $L_2$ regularisation *is* maximum a
> posteriori estimation (picking the single most believable weights) with a
> zero-mean Gaussian prior on the weights, with $\lambda = 1/(2\tau^{2})$.
> Stronger regularisation means a narrower prior: a firmer belief that the
> weights should be small. It also connects to {{eq:mse-decomposition}} from
> {{ch:math-inference}}. Regularisation adds bias on purpose to reduce
> variance. It is worth doing whenever the drop in variance is larger than the
> bias you add.

## 6. Mathematical Foundation

### 6.1 The maximum stable learning rate

Take the simplest case that is still interesting: $f(x) = \frac{1}{2}ax^{2}$
with $a > 0$. Then $f'(x) = ax$, and the update is:

$$
x_{t+1} = x_t - \eta a x_t = (1 - \eta a)\,x_t
$$ (eq:quadratic-update)

This is a geometric sequence: $x_t = (1 - \eta a)^{t}x_0$. Each step multiplies
x by the same factor. It shrinks to zero exactly when that factor has size less
than 1:

$$
\lvert 1 - \eta a \rvert < 1
\quad\Longleftrightarrow\quad
0 < \eta < \frac{2}{a}
$$ (eq:stability-threshold)

Four regimes (kinds of behaviour) all show up in this one formula:

{#tbl:learning-rate-regimes caption="Behaviour of gradient descent on f(x) = ax²/2 as the learning rate varies. The optimal rate lands exactly on the minimum in one step."}

| Learning rate | $1 - \eta a$ | Behaviour |
|---|---|---|
| $\eta < 1/a$ | in $(0, 1)$ | monotone convergence |
| $\eta = 1/a$ | $0$ | converges in a single step |
| $1/a < \eta < 2/a$ | in $(-1, 0)$ | oscillating convergence |
| $\eta = 2/a$ | $-1$ | oscillates forever, never converges |
| $\eta > 2/a$ | $< -1$ | divergence |

"Monotone convergence" means you approach the minimum steadily from one side.
"Oscillating convergence" means you jump from side to side but still close in.

The threshold is $2/a$, where $a$ is the curvature. In several dimensions, $a$
becomes the largest eigenvalue of the Hessian. So the stability limit is
$\eta < 2/\lambda_{\max}$.

In plain words: the sharper the bend in the loss, the smaller your steps must
be.

**This is why the learning rate depends on the model.** It is not a random
knob. Its safe range is set by the sharpest curvature in the loss surface. That
curvature differs by orders of magnitude between architectures. It also changes
while training runs.

### 6.2 Why conditioning determines speed

Now take two dimensions with different curvatures:

$$
f(x, y) = \tfrac{1}{2}\big(\lambda_1 x^{2} + \lambda_2 y^{2}\big),
\qquad \lambda_1 \gg \lambda_2
$$ (eq:anisotropic-quadratic)

Gradient descent updates each coordinate on its own:

$$
x_{t+1} = (1 - \eta\lambda_1)x_t, \qquad y_{t+1} = (1 - \eta\lambda_2)y_t
$$

Stability needs $\eta < 2/\lambda_1$. That limit is set by the *steep*
direction. But progress along $y$ is controlled by $1 - \eta\lambda_2$, and
with $\eta \approx 1/\lambda_1$ that factor is $1 - \lambda_2/\lambda_1 = 1 - 1/\kappa$,
which is very close to 1 when $\kappa$ is large. A factor close to 1 means
each step barely changes anything. So the shallow direction hardly moves.

The result is the classic zigzag. You bounce rapidly across the narrow valley
and crawl slowly along it. The number of iterations you need grows with
$\kappa$, exactly as {{eq:convergence-conditioning}} says.

This is the mathematical reason behind three separate practices:

- **Feature standardisation** ({{ch:math-covariance}}) rescales the inputs so
  the curvatures are more alike. That lowers $\kappa$.
- **Momentum** cancels the bouncing and speeds up the shallow direction.
- **Adaptive methods** such as Adam {{cite:kingma2015}} give each parameter
  its own effective step size. They try to remove the *anisotropy* (the
  unevenness between directions) altogether.

### 6.3 Saddle points, not local minima

In two dimensions, a stationary point is a minimum if the surface curves up in
both directions. With $n$ dimensions, it must curve up in all $n$.

Here is a rough model. Suppose that at a random stationary point, each
direction is equally likely to curve up or down, independently of the others.
Then a minimum needs all $n$ coin flips to come up the same way. The chance of
that is $2^{-n}$.

For $n = 1{,}000{,}000$ that is $2^{-1{,}000{,}000}$, which is effectively
zero. It is like flipping a coin a million times and getting heads every
single time. So almost every stationary point in a high-dimensional loss
surface is a **saddle**: a point that curves up in some directions and down in
others.

> IMPORTANT: This turns the naive picture upside down. The problem is not that
> optimisation gets trapped in bad local minima. Those are vanishingly rare. The
> problem is that it *slows down* near saddle points. There, the gradient is
> small in every direction, but the surface is not actually a minimum. This is
> why momentum and adaptive methods help so much. They carry the optimiser
> through flat regions that plain gradient descent would crawl across.

The independence assumption is crude. Real loss surfaces have structure; they
are not random. But the overall conclusion holds up: in high dimensions,
saddles far outnumber minima. It is one of the more useful ways maths corrects
the intuition you built in two dimensions.

### 6.4 Deriving cross-entropy from maximum likelihood

Part I ends by deriving the loss function that most of the rest of the book
minimises.

Suppose a model with parameters $\theta$ gives probability
$p_{\theta}(y \given \vec{x})$ to label $y$. *Maximum likelihood* chooses
$\theta$ to make the observed data as probable as possible. If you assume the
examples are independent, their joint probability is a product:

$$
L(\theta) = \prod_{i=1}^{N} p_{\theta}(y_i \given \vec{x}_i)
$$ (eq:likelihood-product)

Now take logs. This is allowed because $\log$ is monotonic: it always goes up
when its input goes up ({{ch:math-functions}}). So the best parameters do not
change. Logs turn the product into a sum:

$$
\log L(\theta) = \sum_{i=1}^{N}\log p_{\theta}(y_i \given \vec{x}_i)
$$ (eq:log-likelihood)

Flip the sign to make it a minimisation. Then divide by $N$, the number of
examples, so the scale does not depend on dataset size:

$$
\Loss(\theta) = -\frac{1}{N}\sum_{i=1}^{N}\log p_{\theta}(y_i \given \vec{x}_i)
$$ (eq:cross-entropy-derived)

This is {{term:cross-entropy-term}} loss. It is the same {{eq:nll}} that
{{ch:math-notation}} used as an unexplained example in the very first chapter
of this book. Now it is derived: **minimising cross-entropy is maximum
likelihood estimation.** It is not a rule of thumb. It is not a handy
stand-in chosen because it is easy to differentiate. It follows directly from
asking which parameters make the observed data most probable.

In plain words: when you train with cross-entropy, you are tuning the model so
that the answers you actually saw look as likely as possible.

Add a prior, as in {{eq:map}}, and you get regularised cross-entropy. Part I
ends where it began.

## 7. Implementation

```python {tier=A name=gradient-descent}
"""Gradient descent: the learning-rate threshold, conditioning, momentum, and
SGD — each claim in the chapter verified numerically.
"""
import numpy as np

rng = np.random.default_rng(0)

# --- eq. 12.10: the stability threshold is exactly 2/a ----------------------
a = 4.0            # f(x) = a x^2 / 2, so f'(x) = a x, curvature a


def run_1d(eta, steps=60, x0=1.0):
    x, traj = x0, [x0]
    for _ in range(steps):
        x = x - eta * (a * x)
        traj.append(x)
        if abs(x) > 1e12:
            break
    return np.array(traj)


print(f"f(x) = {a}x^2/2, so the predicted stability threshold is "
      f"2/a = {2/a}\n")
print(f"{'eta':>8} {'1 - eta*a':>11} {'final |x|':>14} {'behaviour':<26}")
for eta in (0.1, 0.25, 0.4, 0.49, 0.5, 0.55):
    traj = run_1d(eta)
    factor = 1 - eta * a
    final = abs(traj[-1])
    if final > 1e10:
        behaviour = "DIVERGED"
    elif abs(factor) < 1e-12:
        behaviour = "converged in one step"
    elif factor > 0:
        behaviour = "monotone convergence"
    elif abs(factor) < 1:
        behaviour = "oscillating convergence"
    else:
        behaviour = "oscillates forever"
    print(f"{eta:>8.2f} {factor:>11.3f} {final:>14.3e} {behaviour:<26}")
print(f"\nEverything below eta = {2/a} converges; everything above diverges.")

# --- section 6.2: conditioning determines how many steps you need -----------
print("\n" + "=" * 64)
print("condition number vs iterations to converge")
print("=" * 64)


def run_2d(lam1, lam2, steps=200_000, tol=1e-6, beta=0.0):
    """Gradient descent on (lam1 x^2 + lam2 y^2)/2, at the stable learning rate."""
    eta = 1.0 / lam1                      # near-optimal for the steep direction
    v = np.zeros(2)
    p = np.array([1.0, 1.0])
    lams = np.array([lam1, lam2])
    for i in range(steps):
        g = lams * p
        v = beta * v + g
        p = p - eta * v
        if np.linalg.norm(p) < tol:
            return i + 1
    return steps


print(f"{'kappa':>8} {'plain GD steps':>16} {'with momentum':>15} "
      f"{'speed-up':>10}")
for kappa in (1, 10, 100, 1000):
    plain = run_2d(1.0, 1.0 / kappa)
    withmom = run_2d(1.0, 1.0 / kappa, beta=0.9)
    print(f"{kappa:>8} {plain:>16,} {withmom:>15,} "
          f"{plain/max(withmom,1):>9.1f}x")
print("\nIterations scale roughly with kappa (eq. 12.6). Momentum cancels the")
print("oscillation across the valley and accelerates along it.")

# --- standardisation improves conditioning ----------------------------------
n = 2000
raw = np.column_stack([rng.normal(0, 1, n), rng.normal(0, 100, n)])
w_true = np.array([2.0, 0.05])
y = raw @ w_true + rng.normal(0, 0.1, n)

H_raw = raw.T @ raw / n                            # Hessian of the squared loss
std = (raw - raw.mean(0)) / raw.std(0)
H_std = std.T @ std / n
print(f"\ncondition number of the Hessian, raw features        : "
      f"{np.linalg.cond(H_raw):>12,.0f}")
print(f"condition number after standardisation               : "
      f"{np.linalg.cond(H_std):>12,.2f}")
print("Standardising the features is a change to the OPTIMISATION problem,")
print("not to the model. It is why unscaled features train so slowly.")

# --- eq. 12.8: the minibatch gradient is unbiased ---------------------------
print("\n" + "=" * 64)
print("stochastic gradient descent")
print("=" * 64)

N, d = 20_000, 10
X = rng.normal(size=(N, d))
w_star = rng.normal(size=d)
Y = X @ w_star + rng.normal(0, 0.5, N)


def full_gradient(w):
    return X.T @ (X @ w - Y) / N


def batch_gradient(w, size):
    idx = rng.choice(N, size=size, replace=False)
    Xb, Yb = X[idx], Y[idx]
    return Xb.T @ (Xb @ w - Yb) / size


w0 = rng.normal(size=d)
exact = full_gradient(w0)
print(f"{'batch size':>11} {'bias (norm)':>13} {'noise (norm sd)':>17} "
      f"{'cos to exact':>13}")
for bs in (1, 8, 32, 256, 2048):
    grads = np.stack([batch_gradient(w0, bs) for _ in range(600)])
    bias = np.linalg.norm(grads.mean(0) - exact)
    noise = np.linalg.norm(grads - exact, axis=1).std()
    cos = np.mean([g @ exact / (np.linalg.norm(g) * np.linalg.norm(exact))
                   for g in grads])
    print(f"{bs:>11} {bias:>13.5f} {noise:>17.4f} {cos:>13.4f}")
print("\nBias stays near zero at every batch size (eq. 12.8) while the noise")
print("falls as 1/sqrt(batch). Noisy, but never systematically wrong.")

# --- wall-clock: many cheap steps beat few exact ones -----------------------
def train(batch_size, epochs=6, eta=0.05):
    w = np.zeros(d)
    grads_computed = 0
    for _ in range(epochs):
        order = rng.permutation(N)
        for start in range(0, N, batch_size):
            idx = order[start:start + batch_size]
            Xb, Yb = X[idx], Y[idx]
            w = w - eta * (Xb.T @ (Xb @ w - Yb) / len(idx))
            grads_computed += len(idx)
    return np.linalg.norm(w - w_star), grads_computed


print(f"\n{'batch size':>11} {'steps taken':>13} {'gradient evals':>16} "
      f"{'final error':>13}")
for bs in (32, 512, N):
    err, evals = train(bs)
    print(f"{bs:>11} {6*N//bs:>13,} {evals:>16,} {err:>13.5f}")
print("Identical gradient budget; small batches take far more STEPS and get")
print("much closer. This is the whole argument for SGD.")

# --- eq. 12.9: the Robbins-Monro conditions ---------------------------------
print("\n" + "=" * 64)
print("Robbins-Monro step-size conditions (eq. 12.9)")
print("=" * 64)
T = 100_000
t = np.arange(1, T + 1)
schedules = {
    "constant  eta=0.1": np.full(T, 0.1),
    "1/t":               1.0 / t,
    "1/sqrt(t)":         1.0 / np.sqrt(t),
    "1/t^2":             1.0 / t**2,
}
print(f"{'schedule':<20} {'sum eta':>12} {'sum eta^2':>12} "
      f"{'converges?':>12}")
for name, sched in schedules.items():
    s1, s2 = sched.sum(), (sched**2).sum()
    # Condition 1 needs sum eta -> infinity; condition 2 needs sum eta^2 finite.
    ok = s1 > 50 and s2 < 100
    print(f"{name:<20} {s1:>12.2f} {s2:>12.4f} {str(ok):>12}")
print("\n1/t satisfies both. A constant rate fails the second, so it converges")
print("only to a NEIGHBOURHOOD — which is why schedules decay at the end.")

# --- section 6.4: cross-entropy IS maximum likelihood -----------------------
print("\n" + "=" * 64)
print("minimising cross-entropy == maximising likelihood (eq. 12.16)")
print("=" * 64)
probs = np.array([0.9, 0.6, 0.2, 0.75])       # model's p(true label)
likelihood = np.prod(probs)
ce = -np.mean(np.log(probs))
print(f"likelihood  (product)      : {likelihood:.6f}")
print(f"log-likelihood (sum)       : {np.sum(np.log(probs)):.6f}")
print(f"cross-entropy (-mean log)  : {ce:.6f}")
print(f"check: -N * CE == log-lik  : {-len(probs)*ce:.6f}")
assert np.isclose(-len(probs) * ce, np.sum(np.log(probs)))
print("\nThe two are the same objective up to sign and a positive constant,")
print("so they have the same minimiser. This is eq. 1.1 from Chapter 1,")
print("now derived rather than merely read.")
```

## 8. Practical Example

Training a logistic regression from scratch ties Part I together. It uses the
gradient from {{ch:math-derivatives}}, the standardisation from
{{ch:math-covariance}}, the penalties from {{ch:math-norms}}, and the loss
derived in {{sec:6-mathematical-foundation}}.

```python {tier=A name=train-logistic-regression}
"""Logistic regression trained by gradient descent, from first principles.

No scikit-learn. Every component comes from Part I.
"""
import numpy as np

rng = np.random.default_rng(3)

# --- data, deliberately on very different scales ----------------------------
n = 4000
age = rng.uniform(18, 80, n)
income = rng.uniform(15_000, 200_000, n)
logit_true = -6.0 + 0.06 * age + 0.00004 * income
y = (rng.random(n) < 1 / (1 + np.exp(-logit_true))).astype(float)

X_raw = np.column_stack([age, income])
mu, sd = X_raw.mean(0), X_raw.std(0)
X_std = (X_raw - mu) / sd                       # eq. 9.18

print(f"positive class rate: {y.mean():.3f}")
print(f"raw feature scales : {np.round(sd, 1)}")


def sigmoid(z):
    out = np.empty_like(z)
    pos, neg = z >= 0, z < 0
    out[pos] = 1 / (1 + np.exp(-z[pos]))
    ez = np.exp(z[neg])
    out[neg] = ez / (1 + ez)
    return out


def add_bias(X):
    return np.column_stack([np.ones(len(X)), X])


def loss_and_grad(w, X, y, lam=0.0):
    """Cross-entropy (eq. 12.16) with an optional L2 penalty (eq. 12.11)."""
    z = X @ w
    p = np.clip(sigmoid(z), 1e-12, 1 - 1e-12)
    ce = -np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))
    # eq. 11.19 generalised to a batch: X^T (p - y) / n
    grad = X.T @ (p - y) / len(y)
    if lam:
        penalty_w = w.copy()
        penalty_w[0] = 0.0                      # never regularise the bias
        ce += lam * np.sum(penalty_w ** 2)
        grad += 2 * lam * penalty_w
    return ce, grad


def train(X, y, eta, steps=3000, lam=0.0, beta=0.0):
    w = np.zeros(X.shape[1])
    v = np.zeros_like(w)
    history = []
    for _ in range(steps):
        l, g = loss_and_grad(w, X, y, lam)
        v = beta * v + g                        # eq. 12.10
        w = w - eta * v
        history.append(l)
    return w, np.array(history)


# --- standardised vs raw: the same model, a different optimisation problem --
Xs, Xr = add_bias(X_std), add_bias(X_raw)
print(f"\n{'features':<16} {'eta':>8} {'loss @100':>11} {'loss @3000':>12} "
      f"{'status':<12}")
for name, Xd, eta in (("standardised", Xs, 0.5),
                      ("raw", Xr, 0.5),
                      ("raw", Xr, 1e-9)):
    with np.errstate(over="ignore", invalid="ignore"):
        w, hist = train(Xd, y, eta)
    status = "diverged" if not np.isfinite(hist[-1]) else "ok"
    h100 = hist[100] if np.isfinite(hist[100]) else float("nan")
    print(f"{name:<16} {eta:>8.0e} {h100:>11.4f} {hist[-1]:>12.4f} "
          f"{status:<12}")
print("Raw features diverge at a sensible learning rate and crawl at a safe")
print("one. Standardisation fixes the conditioning (section 6.2).")

# --- momentum ----------------------------------------------------------------
print(f"\n{'optimiser':<22} {'loss after 300 steps':>22}")
for name, beta in (("plain gradient descent", 0.0), ("momentum beta=0.9", 0.9)):
    _, hist = train(Xs, y, eta=0.3, steps=300, beta=beta)
    print(f"{name:<22} {hist[-1]:>22.6f}")

# --- regularisation, and the bias-variance trade ----------------------------
split = 3000
Xtr, ytr, Xte, yte = Xs[:split], y[:split], Xs[split:], y[split:]
print(f"\n{'lambda':>10} {'train loss':>12} {'test loss':>11} "
      f"{'||w||':>8} {'test acc':>10}")
for lam in (0.0, 0.001, 0.01, 0.1, 1.0):
    w, _ = train(Xtr, ytr, eta=0.5, steps=3000, lam=lam)
    tr, _ = loss_and_grad(w, Xtr, ytr)
    te, _ = loss_and_grad(w, Xte, yte)
    acc = np.mean((sigmoid(Xte @ w) > 0.5) == yte)
    print(f"{lam:>10.3f} {tr:>12.4f} {te:>11.4f} "
          f"{np.linalg.norm(w[1:]):>8.3f} {acc:>10.4f}")
print("Stronger regularisation shrinks ||w|| and raises training loss — it is")
print("buying variance reduction with bias (eq. 10.5).")

# --- recover the true coefficients -------------------------------------------
w_final, _ = train(Xs, y, eta=0.5, steps=8000)
# Undo the standardisation to compare against the generating coefficients.
coef = w_final[1:] / sd
intercept = w_final[0] - np.sum(w_final[1:] * mu / sd)
print(f"\nrecovered  : intercept {intercept:+.4f}, coefficients "
      f"{np.array2string(coef, precision=6)}")
print(f"true       : intercept {-6.0:+.4f}, coefficients [0.06     0.00004 ]")
```

## 9. Common Mistakes

**Picking a learning rate without thinking about curvature.** The stable range
is $\eta < 2/\lambda_{\max}$. And $\lambda_{\max}$ differs by orders of
magnitude between problems and changes during training. Always sweep the
learning rate on a log scale, trying values like 0.1, 0.01, 0.001
({{ch:math-functions}}).

**Not standardising features.** This changes the conditioning of the
optimisation problem. It is not a cosmetic step. The demonstration in
{{sec:8-practical-example}} shows raw features diverging at a learning rate
that works perfectly once the features are standardised.

**Regularising the bias term.** The bias should be free to capture the base
rate (how common each class is overall). Penalising it pushes predictions
toward 0.5 for no benefit.

**Assuming that a training loss which stops falling means a local minimum.**
In high dimensions it is far more likely to be a saddle or a flat region
({{sec:6-mathematical-foundation}}).

**Comparing losses across different batch sizes or regularisation strengths.**
They are different objectives, so their numbers are not comparable. Compare a
validation metric instead (a score on held-out data).

**Expecting convergence guarantees to apply to neural networks.** They were
proved for convex problems. Knowing they do not carry over is more useful than
assuming they do, or deciding that nothing can be said.

**Lowering the learning rate too early.** The first condition of
{{eq:robbins-monro}} needs the steps to add up to infinity. If you shrink them
too aggressively, you never reach the minimum from where you started.

**Treating momentum as free.** It changes the effective learning rate by about
$1/(1-\beta)$. So adding $\beta = 0.9$ to a learning rate you already tuned can
make training diverge. Retune the learning rate after you change momentum.

## 10. Connection to Previous Chapters

This chapter uses nearly all of Part I. {{ch:math-derivatives}} gave you the
gradient and the proof that it is the steepest direction. That proof is the
reason {{eq:gradient-descent}} works. {{ch:math-eigen}} gave you the
eigenvalues that set the stability threshold, and the condition number that
controls speed. {{ch:math-norms}} gave you the penalties in
{{eq:regularisation}}. {{ch:math-random-vars}} gave you the linearity of
expectation that makes {{eq:sgd-unbiased}} true. {{ch:math-covariance}} gave
you standardisation, and now you know why it helps instead of just being told.
{{ch:math-probability}} gave you the prior that {{eq:map}} links to
regularisation. {{ch:math-inference}} gave you the bias-variance decomposition
that makes that trade worth it. And the opening equation of
{{ch:math-notation}} is derived in {{sec:6-mathematical-foundation}}.

Beyond Part I: {{ch:ml-linear-regression}} and {{ch:ml-logistic}} solve convex
versions of this problem. {{ch:dl-backprop}} computes the gradients for a whole
network. {{ch:dl-optimizers}} develops Adam {{cite:kingma2015}} and its
relatives as answers to the conditioning problem of
{{sec:6-mathematical-foundation}}. {{ch:dl-lr-schedules}} puts
{{eq:robbins-monro}} into practice. {{ch:dl-regularization}} extends
{{eq:regularisation}}. {{cite:goodfellow2016}} covers optimisation for deep
learning in more depth, and {{cite:boyd2004}} is the reference for the convex
theory.

## 11. Exercises

**Beginner**

1. For $f(x) = x^{2} - 4x + 7$, find the minimum by hand. Set the derivative
   to zero and solve.
2. Do three steps of gradient descent on $f(x) = x^{2}$ from $x_0 = 4$ with
   $\eta = 0.1$.
3. Is $f(x) = x^{4}$ convex? Is $f(x) = x^{3}$? Give a reason for each.
4. For $f(x) = 3x^{2}$, what is the largest stable learning rate?
5. State the two Robbins-Monro conditions. Say what each one guarantees.

**Intermediate**

6. Derive {{eq:stability-threshold}} from {{eq:quadratic-update}}.
7. For $f(x,y) = 10x^{2} + 0.1y^{2}$, give the condition number and the
   largest stable learning rate. Roughly how many iterations does it take to
   cut the error tenfold?
8. Show that the sum of two convex functions is convex, working directly from
   {{eq:convexity}}.
9. Explain why a constant learning rate only gets you to a neighbourhood of
   the optimum.
10. Show that an $L_2$ penalty with strength $\lambda$ matches a Gaussian
    prior. Give the relationship between $\lambda$ and the prior variance.
11. A model has 1 million parameters. Using the rough independence model of
    {{sec:6-mathematical-foundation}}, what fraction of stationary points are
    minima?

**Advanced**

12. Prove that for a convex function, every local minimum is global.
13. Derive the factor of $1/(1-\beta)$ by which momentum boosts the effective
    step size when the gradient is constant.
14. Derive the convergence rate of gradient descent for a strongly convex
    quadratic. Show that it depends on $\kappa$.
15. Derive {{eq:cross-entropy-derived}} from maximum likelihood. Say clearly
    where you use independence and where you use monotonicity.
16. Show, with a counterexample, that composing two convex functions need not
    give a convex function. Then state a condition under which it does.

**Implementation**

17. Implement gradient descent on $f(x,y) = x^{2} + 10y^{2}$. Plot the path it
    takes for several learning rates. Find the zigzag.
18. Add momentum to the above. Measure how many fewer iterations you need
    across $\beta \in \{0, 0.5, 0.9, 0.99\}$.
19. Implement a learning-rate finder. Sweep $\eta$ upward exponentially over a
    few hundred steps and plot loss against $\eta$. Identify the usable range.
20. Train the logistic regression of {{sec:8-practical-example}} with SGD at
    batch sizes 1, 32 and full. Compare final loss against the number of
    gradient evaluations, not against the number of steps.
21. Find the stability threshold for a random quadratic by experiment. Compare
    it with $2/\lambda_{\max}$.

**Reasoning**

22. Your loss plateaus (stops going down). Give three different explanations
    from this chapter. Describe how you would tell them apart.
23. Large-batch training often generalises slightly worse than small-batch
    training for the same number of epochs (full passes through the data).
    Propose an explanation based on gradient noise. Describe an experiment that
    would test it.

## 12. Chapter Summary

Optimisation means minimising an objective by choosing decision variables. At
an interior minimum the gradient is zero. But that condition is necessary, not
enough on its own. Maxima and saddle points also have zero gradient, and the
Hessian's eigenvalues tell them apart.

Convex functions are shaped like bowls, and for them every local minimum is
global. Linear and logistic regression are convex. Neural networks are not,
and no guarantee of finding the global best exists for them.

Gradient descent steps against the gradient. For a quadratic with curvature
$a$, convergence needs $\eta < 2/a$. In several dimensions the limit is
$2/\lambda_{\max}$. That is why the safe learning rate depends on the problem
and can differ by orders of magnitude.

The condition number controls speed. When curvatures differ a lot, the step
size is limited by the steepest direction, while progress is limited by the
shallowest. This produces the familiar zigzag, and the number of iterations
grows with $\kappa$. Feature standardisation, momentum, and adaptive
optimisers are three different answers to this one problem.

In high dimensions, saddle points far outnumber local minima. So the real
obstacle is slowing down in flat regions, not getting trapped in bad minima.

Stochastic gradient descent replaces the exact gradient with an estimate from
a minibatch. The estimate is unbiased, thanks to linearity of expectation, and
its variance falls as $1/\lvert B\rvert$. For any realistic dataset, many noisy
steps beat a few exact ones. The Robbins-Monro conditions say the steps must
add up to infinity, while the squared steps add up to something finite. They
are why learning rates are lowered over time instead of held constant.

Regularisation adds a penalty on the size of the parameters. This is exactly
maximum a posteriori estimation with a prior: $L_2$ matches a Gaussian prior,
and $L_1$ matches a Laplace one. It buys lower variance at the cost of some
bias.

Finally, cross-entropy loss is not a rule of thumb. Minimising it is maximum
likelihood estimation. It comes straight from asking which parameters make the
observed data most probable. And that closes the loop on the equation this
book opened with in {{ch:math-notation}}.
