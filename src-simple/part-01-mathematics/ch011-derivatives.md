---
id: math-derivatives
number: 11
part: I
tier: focused
status: reviewed
requires: [math-functions, math-vectors]
provides: [derivative, partial-derivative, gradient, directional-derivative,
           chain-rule, jacobian, hessian]
citations: [deisenroth2020, goodfellow2016]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Define the derivative as a limit. Read it in two ways: as a slope, and as a
   rate of change.
2. Differentiate the small set of functions this book really uses, including
   the logistic function.
3. Compute partial derivatives and put them together into a gradient.
4. Explain why the gradient points in the direction of steepest ascent (the
   fastest way uphill), and prove it.
5. Apply the chain rule to compositions (functions fed into other functions),
   including the form for many variables.
6. Build a computational graph and push derivatives backwards through it by
   hand.
7. Build a Jacobian and a Hessian, and say what each one is for.
8. Explain why reverse-mode differentiation is the right choice for machine
   learning, and why forward mode is not.

## 2. Why This Matters

Training a neural network comes down to one loop. You compute a gradient, then
you take a step against it. You do this several million times. Everything else
is machinery built around that loop: the architecture (the shape of the
network), the optimiser (the rule for taking steps), the schedule (how step
sizes change over time), and the initialisation (the starting values).

The gradient is what makes learning possible. A model has millions or billions
of parameters. These are the adjustable numbers inside it. For each one you
want to know: "how should I change this to reduce the loss?" The loss is the
number that measures how wrong the model is. If you had to answer that question
by trial and error, one parameter at a time, it would be hopeless. The gradient
answers it for every parameter at once. And it costs about the same as one
forward pass, which is one run of the model on its input.

In plain words: one cheap calculation tells you which way to nudge every one of
a billion knobs.

That efficiency is not obvious, and it does not come for free. It comes from a
method called reverse-mode differentiation. Understanding why that method is
so efficient is the point of {{sec:6-mathematical-foundation}}.

This chapter is also where backpropagation stops being scary. Backpropagation
is the standard method for computing gradients in a neural network. Once you
have seen the chain rule applied to a computational graph by hand,
{{ch:dl-backprop}} becomes bookkeeping, not a revelation. It is just an
organised way of doing what you will do by hand here.

> IMPORTANT: This chapter and {{ch:math-optimization}} are the two hardest
> chapters in Part I. If you have not seen calculus before, expect to spend real
> time here. The reward is that {{part:6}}, the whole of deep learning, becomes
> mechanical rather than mysterious.

## 3. Prerequisites

You need {{ch:math-functions}} for functions, composition, exponentials and
logarithms. You need {{ch:math-vectors}} for vectors and the dot product. The
gradient is a vector, and the directional derivative is a dot product. You need
{{ch:math-matrices}} for the Jacobian and the Hessian.

You do not need any calculus before you start. This chapter builds it from the
ground up.

## 4. Intuitive Explanation

### 4.1 The derivative is a slope

The {{term:derivative}} of a function at a point answers one question: *if I
nudge the input a tiny bit, how much does the output change, and in which
direction?*

Take $f(x) = x^{2}$ at $x = 3$, where $f(3) = 9$. Now nudge the input by a
small amount $h$. Then work out how much the output moved, divided by how much
the input moved:

{#tbl:derivative-limit caption="Approaching the derivative of x² at x = 3. The difference quotient converges to 6."}

| $h$ | $f(3+h)$ | $\dfrac{f(3+h) - f(3)}{h}$ |
|---|---|---|
| 1 | 16 | 7 |
| 0.1 | 9.61 | 6.1 |
| 0.01 | 9.0601 | 6.01 |
| 0.001 | 9.006001 | 6.001 |
| $\to 0$ | | $\to 6$ |

The last column is called the *difference quotient*: change in output over
change in input. As the nudge gets smaller, it settles on a single value. So
the derivative at $x = 3$ is 6. Near that point, if you increase $x$ by a tiny
amount, $f$ increases by about six times as much.

In plain words: at that point, the output is moving six times faster than the
input.

You can read a derivative in two ways, and you will use both all the time.
**Geometrically**, the derivative is the slope of the tangent line. That is the
straight line that just touches the curve at that point. **Physically**, it is
a rate of change, like speed is the rate of change of distance. In machine
learning the second reading is usually more useful. The quantity
$\partial\Loss/\partial w$ means "how fast the loss changes as this weight
changes". That tells you at once which way to move the weight.

### 4.2 Partial derivatives handle many inputs

Real functions have many inputs. A loss depends on every parameter in the
model. A {{term:partial-derivative}} looks at just one input at a time:

$$
\frac{\partial f}{\partial x_i}
$$

This means "differentiate with respect to $x_i$, and treat every other input as
a constant". That is the whole rule. It makes differentiation with many
variables no harder than with one. You just do the same thing several times,
once per input.

Think of a room's temperature, which depends on both the heater and the open
window. A partial derivative asks: if I turn up only the heater, and leave the
window alone, how fast does the temperature rise?

Here is an example. Take $f(x, y) = x^{2}y + 3y$:

- $\partial f/\partial x = 2xy$. You treat $y$ as a constant. The $3y$ term
  disappears, because it does not involve $x$ at all.
- $\partial f/\partial y = x^{2} + 3$. Here you treat $x$ as a constant.

### 4.3 The gradient assembles them

Collect all the partial derivatives into one vector, and you have the
{{term:gradient}}:

$$
\nabla f = \left[\frac{\partial f}{\partial x_1}, \ldots, \frac{\partial f}{\partial x_n}\right]\T
$$ (eq:gradient-def)

The gradient has the same shape as the input. This is worth fixing in your
mind. If your model has 7 billion parameters, its gradient is a
7-billion-dimensional vector. That is one number per parameter. Each number
says how the loss responds when you change that one parameter.

The gradient also has a property that makes the whole approach work: **it
points in the direction of steepest increase.** So if you move against it, the
function goes down as fast as possible. This is not a definition. It is a
theorem, meaning a statement that is proved. The proof is in
{{sec:6-mathematical-foundation}}. It is the entire reason gradient descent
works. Gradient descent is the method of repeatedly stepping downhill against
the gradient.

In plain words: imagine standing on a hillside in fog. The gradient is the
arrow pointing straight uphill. Walk the opposite way and you go down fastest.

### 4.4 The chain rule is credit assignment

The {{term:chain-rule}} tells you how to differentiate a composition. A
composition is one function fed into another. If $y = f(u)$ and $u = g(x)$:

$$
\frac{\dd y}{\dd x} = \frac{\dd y}{\dd u}\cdot\frac{\dd u}{\dd x}
$$ (eq:chain-rule)

Read it as a calculation about rates. Suppose $y$ changes 3× as fast as $u$,
and $u$ changes 2× as fast as $x$. Then $y$ changes 6× as fast as $x$. Rates
multiply along a chain.

An everyday version: if one euro buys 3 coins, and each coin buys 2 sweets,
then one euro buys 6 sweets. The exchange rates multiply.

This is what makes deep networks trainable. A network is a composition, one
layer feeding into the next ({{ch:math-functions}}). So the derivative of the
loss with respect to an early weight is a product of derivatives, one for each
layer in between. That product does the *credit assignment*. It tells you how
much this particular weight, buried thirty layers back, contributed to the
final error.

The chain rule also explains what goes wrong. Each factor in the product
either amplifies the signal or shrinks it. Suppose you multiply thirty factors
that are each around 0.25. That is what you get from saturated sigmoids,
meaning sigmoid units pushed into their flat region ({{ch:math-functions}}).
The gradient that reaches the first layer is then around $10^{-18}$. That is a
billionth of a billionth, effectively zero. This is called the *vanishing
gradient problem*. Notice that nothing is broken here. The chain rule is doing
exactly what it should.

In plain words: multiply many small numbers together and the result is tiny,
so the early layers barely learn.

## 5. Formal Explanation

### 5.1 The derivative

$$
f'(x) = \lim_{h \to 0}\frac{f(x+h) - f(x)}{h}
$$ (eq:derivative-def)

This holds when the limit exists. A *limit* is the value the expression settles
on as the nudge gets closer and closer to zero. A function is **differentiable** at
$x$ if that limit exists.

Being differentiable implies being continuous (having no jumps). But the
reverse is not true. The function $\lvert x\rvert$ is continuous at 0 but not
differentiable there. Its graph has a sharp corner at 0. The limit you get when
coming from the left is different from the one you get coming from the right.
That very corner is the kind of non-smoothness that makes $L_1$
regularisation produce sparsity, meaning many weights end up exactly zero
({{ch:math-norms}}).

These are the rules this book needs:

{#tbl:derivative-rules caption="Differentiation rules used in this book. The last four are the ones that appear in nearly every gradient derivation."}

| Function | Derivative | Note |
|---|---|---|
| $c$ | $0$ | |
| $x^{n}$ | $nx^{n-1}$ | power rule |
| $e^{x}$ | $e^{x}$ | its own derivative |
| $\log x$ | $1/x$ | for $x > 0$ |
| $\sigma(x)$ | $\sigma(x)(1-\sigma(x))$ | derived in {{ch:math-functions}} |
| $\max(0, x)$ | $0$ or $1$ | undefined at 0; ReLU |
| $f + g$ | $f' + g'$ | sum rule |
| $fg$ | $f'g + fg'$ | product rule |
| $f/g$ | $(f'g - fg')/g^{2}$ | quotient rule |
| $f(g(x))$ | $f'(g(x))\,g'(x)$ | chain rule |

> NOTE: ReLU is not differentiable at exactly 0. That sounds like a problem, but
> it is not. Frameworks such as PyTorch simply define the derivative there as 0
> or 1 by convention. And in floating-point arithmetic, the chance that an input
> lands on exactly 0.0 is zero. A function that is not differentiable at a few
> isolated points causes no trouble in practice. What matters is
> non-differentiability on a *set the optimiser visits often*.

### 5.2 Partial derivatives and the gradient

$$
\frac{\partial f}{\partial x_i}
  = \lim_{h\to 0}\frac{f(x_1,\ldots,x_i+h,\ldots,x_n) - f(\vec{x})}{h}
$$ (eq:partial-def)

The gradient collects these partial derivatives, as in {{eq:gradient-def}}. It
always has the same shape as $\vec{x}$.

The **{{term:directional-derivative}}** measures how fast the function changes
as you move in any chosen direction. You give the direction as a unit vector
$\vec{u}$, meaning a vector of length 1:

$$
D_{\vec{u}}f(\vec{x}) = \nabla f(\vec{x})\T\vec{u}
$$ (eq:directional-derivative)

It is a dot product with the gradient. That one fact is what proves the
steepest-ascent property in {{sec:6-mathematical-foundation}}.

### 5.3 The multivariable chain rule

Sometimes a function depends on $x$ through several in-between variables. In
that case the contributions from each route **add up**:

$$
\frac{\dd f}{\dd x} = \sum_{i}\frac{\partial f}{\partial u_i}\cdot\frac{\dd u_i}{\dd x}
$$ (eq:multivariable-chain)

So you sum over every path from $x$ to $f$, and multiply along each path. This
is the form backpropagation uses. A node whose value is used by several later
nodes collects gradient from all of them. That is why every autograd framework
*accumulates* gradients (adds them up) instead of just assigning them.
*Autograd* means automatic differentiation: software that computes derivatives
for you.

In plain words: if a river splits into two streams that join again later, the
total flow is the sum of both streams.

### 5.4 Jacobian and Hessian

Some functions output a whole vector, not a single number. For such a function
$f: \R^{n} \to \R^{m}$, the {{term:jacobian}} stacks the gradient of each
output, one per row:

$$
\mat{J}_{ij} = \frac{\partial f_i}{\partial x_j}, \qquad \mat{J} \in \R^{m \times n}
$$ (eq:jacobian)

In this setting the chain rule becomes matrix multiplication:

$$
\mat{J}_{f \circ g} = \mat{J}_{f}\,\mat{J}_{g}
$$ (eq:jacobian-chain)

{{eq:jacobian-chain}} is the whole of backpropagation stated in one line. A
network is a composition, so the Jacobian of the whole network is a product of
the Jacobians of its layers. Everything else is about computing that product
efficiently, without ever building the full matrices.

For a function that outputs a single number, the {{term:hessian}} holds the
second derivatives. These are derivatives of derivatives:

$$
\mat{H}_{ij} = \frac{\partial^{2} f}{\partial x_i \partial x_j}
$$ (eq:hessian)

The Hessian is symmetric when $f$ is twice continuously differentiable, which
means its second derivatives exist and have no jumps. It describes
*curvature*: how the slope itself is bending. Its eigenvalues tell you what
kind of flat point you are at (a valley bottom, a hilltop or a saddle). Its
condition number decides how badly gradient descent zigzags. Both topics are
taken up in {{ch:math-optimization}}.

> PRODUCTION TIP: The Hessian of a model with $P$ parameters has $P^{2}$
> entries. For a 7-billion-parameter model that is $4.9 \times 10^{19}$ numbers.
> That is far beyond what any computer can store. This is why second-order
> optimisation methods (methods that use curvature directly) are not used as-is
> in deep learning. The methods that do use curvature, such as Adam and
> quasi-Newton methods, approximate it. They keep only a diagonal or a low-rank
> summary of it, a much smaller sketch of the full matrix ({{ch:dl-optimizers}}).

## 6. Mathematical Foundation

### 6.1 Why the gradient is the steepest direction

This is the theorem the whole field rests on. The proof is three lines long.

Pick a unit direction $\vec{u}$. The rate of change in that direction comes
from {{eq:directional-derivative}}. Combine it with the geometric form of the
dot product ({{ch:math-vectors}}), which links a dot product to the angle
between two vectors:

$$
D_{\vec{u}}f = \nabla f\T\vec{u} = \norm{\nabla f}\,\norm{\vec{u}}\cos\theta
  = \norm{\nabla f}\cos\theta
$$ (eq:steepest-proof)

This works because $\norm{\vec{u}} = 1$. Look at what changes as you choose
different directions. The length of the gradient stays the same. The only part
that varies is $\cos\theta$, and it is largest at $\theta = 0$. That happens
when $\vec{u}$ points along $\nabla f$.

So:

- **Steepest ascent** is along $+\nabla f$, at rate $\norm{\nabla f}$.
- **Steepest descent** is along $-\nabla f$, at rate $-\norm{\nabla f}$.
- Moving **perpendicular** to the gradient ($\theta = 90°$) does not change $f$
  at all. You are walking along a contour line, like a path that stays at the
  same height on a hill.

That is why gradient descent steps against the gradient. It is not a habit or
a convenience. It is provably the fastest way down, at least locally (in the
small area around where you stand).

### 6.2 Backpropagation on a computational graph, by hand

Doing this once by hand is worth more than reading three descriptions of it.

Consider this function:

$$
f(x, y) = (x + y)\cdot\max(0, x)
$$ (eq:graph-example)

You evaluate it at $x = 2$, $y = -5$. First, break it into elementary
operations, the simplest steps a computer would carry out:

$$
a = x + y, \qquad b = \max(0, x), \qquad f = a \cdot b
$$

A *computational graph* draws those steps as boxes joined by arrows. Values
flow forward along the arrows, and gradients will flow backward:

```mermaid {#fig:computational-graph caption="A computational graph. The forward pass evaluates left to right; the backward pass propagates ∂f/∂· right to left, multiplying by each local derivative and summing where paths rejoin."}
graph LR
  X["x = 2"] --> A["a = x + y<br/>= −3"]
  Y["y = −5"] --> A
  X --> B["b = max(0, x)<br/>= 2"]
  A --> F["f = a · b<br/>= −6"]
  B --> F
```

**Forward pass.** You compute each value in order. $a = 2 + (-5) = -3$;
$b = \max(0, 2) = 2$; $f = (-3)(2) = -6$.

**Backward pass.** Start at the output with $\partial f/\partial f = 1$. (The
output changes exactly as fast as itself.) Then work backwards, multiplying by
each *local derivative*, the derivative of one small step on its own.

At the multiplication node, the local derivatives are
$\partial f/\partial a = b = 2$ and $\partial f/\partial b = a = -3$:

$$
\frac{\partial f}{\partial a} = 2, \qquad \frac{\partial f}{\partial b} = -3
$$

At the addition node, $\partial a/\partial x = 1$ and
$\partial a/\partial y = 1$. Addition passes the gradient through unchanged:

$$
\frac{\partial f}{\partial y} = \frac{\partial f}{\partial a}\cdot\frac{\partial a}{\partial y} = 2 \cdot 1 = 2
$$

At the ReLU node, $\partial b/\partial x = 1$, since $x = 2 > 0$ and ReLU lets
positive values through as they are:

$$
\left(\frac{\partial f}{\partial x}\right)_{\text{via } b} = (-3)(1) = -3
$$

Now comes the crucial step. The input $x$ feeds *two* paths: one into $a$ and
one into $b$. So by {{eq:multivariable-chain}} the two contributions **add**:

$$
\frac{\partial f}{\partial x}
  = \underbrace{2 \cdot 1}_{\text{via } a} + \underbrace{(-3) \cdot 1}_{\text{via } b}
  = 2 - 3 = -1
$$ (eq:graph-backward)

So $\nabla f = [-1, 2]\T$. You can check this against the formula written out
directly. For $x > 0$, $f = (x+y)x = x^{2} + xy$. That gives
$\partial f/\partial x = 2x + y = 4 - 5 = -1$ ✓ and
$\partial f/\partial y = x = 2$ ✓. Both match.

Three patterns carry over from this example to any network. They are worth
memorising, because they are what an autograd engine really implements:

- **Addition** passes the gradient on unchanged to both inputs.
- **Multiplication** sends each input the incoming gradient times the *other*
  input's value. So the forward values must be kept for the backward pass. That
  is why training uses far more memory than inference (just running the model).
- **Branching** (one value used twice) adds up the incoming gradients.

### 6.3 Why reverse mode, and not forward

There are two ways to apply the chain rule through a graph. Picking the right
one is the difference between deep learning working and not working.

**Forward mode** computes $\partial(\text{everything})/\partial x_i$ for one
input $x_i$ in a single sweep through the graph. To get the full gradient of a
function with $n$ inputs, you need $n$ sweeps.

**Reverse mode** computes $\partial f/\partial(\text{everything})$ for one
output $f$ in a single sweep. To get the full gradient of a function with a
single-number output, you need **one** sweep.

Neural network training has exactly the shape that reverse mode is good at. It
has billions of inputs (the parameters) and one single-number output (the
loss).

{#tbl:autodiff-modes caption="Cost of computing a full gradient, in units of one forward pass. For neural network training, n is in the billions and m is 1."}

| | $f: \R^{n} \to \R^{m}$ | Neural network ($m = 1$) |
|---|---|---|
| Forward mode | $O(n)$ sweeps | $O(n)$ — hopeless |
| Reverse mode | $O(m)$ sweeps | $O(1)$ — one sweep |

The big-O notation here means "grows in proportion to". Take a
7-billion-parameter model. Forward mode would need 7 billion forward passes
for each gradient. Reverse mode needs roughly two: one forward and one
backward.

In plain words: forward mode is like asking each of 7 billion people one at a
time; reverse mode is like reading one report that covers them all.

The price is memory. Reverse mode must keep the in-between values from the
forward pass, so it can compute the local derivatives on the way back. That is
exactly why training needs several times more memory than inference. It is
also why a trick called *gradient checkpointing* exists. It recomputes those
in-between values instead of storing them. In other words, it spends extra
compute to save memory ({{ch:dl-backprop}}).

### 6.4 A worked gradient: logistic regression

Now you can put all the pieces together on a real loss. Logistic regression is
a simple model that predicts a probability. Take one example with input
$\vec{x}$, label $y \in \{0,1\}$, and weights $\vec{w}$:

$$
z = \vec{w}\T\vec{x}, \qquad
\hat{p} = \sigma(z), \qquad
\ell = -\big[y\log\hat{p} + (1-y)\log(1-\hat{p})\big]
$$ (eq:logreg-forward)

First, differentiate the loss with respect to the prediction $\hat{p}$:

$$
\frac{\partial \ell}{\partial \hat{p}} = -\frac{y}{\hat{p}} + \frac{1-y}{1-\hat{p}}
  = \frac{\hat{p} - y}{\hat{p}(1-\hat{p})}
$$ (eq:dl-dp)

Next, take the derivative of the sigmoid, from {{ch:math-functions}}:

$$
\frac{\partial \hat{p}}{\partial z} = \hat{p}(1-\hat{p})
$$ (eq:dp-dz)

Chain them together, and the denominators cancel exactly:

$$
\frac{\partial \ell}{\partial z}
  = \frac{\hat{p}-y}{\hat{p}(1-\hat{p})}\cdot\hat{p}(1-\hat{p})
  = \hat{p} - y
$$ (eq:dl-dz)

Finally, $\partial z/\partial \vec{w} = \vec{x}$, so:

$$
\nabla_{\vec{w}}\,\ell = (\hat{p} - y)\,\vec{x}
$$ (eq:logreg-gradient)

The gradient is the prediction error times the input. It is hard to imagine a
simpler result. And the simplicity is not luck. It comes from the cancellation
in {{eq:dl-dz}}. That cancellation happens because the logistic function and
cross-entropy (the loss used here) are matched to each other
({{ch:math-functions}}).

In plain words: if you predicted too high, push the weights down in proportion
to the input; if too low, push them up.

The same cancellation happens for softmax with categorical cross-entropy, the
version for many classes. It gives $\hat{\vec{p}} - \vec{y}$
({{ch:ml-logistic}}). Whenever you see a gradient of the form "prediction minus
target", this matching is the reason.

## 7. Implementation

```python {tier=A name=derivatives-and-gradients}
"""Derivatives, gradients, the chain rule, and backpropagation by hand.

Every analytic derivative is checked against a numerical one.
"""
import numpy as np

# --- eq. 11.1: the derivative as a limit ------------------------------------
def f(x):
    return x ** 2


print(f"{'h':>10} {'difference quotient':>22}")
for h in (1.0, 0.1, 0.01, 0.001, 1e-6):
    print(f"{h:>10} {(f(3 + h) - f(3)) / h:>22.9f}")
print("converging to 6 = 2x at x = 3\n")


def numerical_gradient(fn, x, h=1e-6):
    """Central-difference gradient. More accurate than the forward difference:
    its error is O(h^2) rather than O(h)."""
    x = np.asarray(x, dtype=float)
    grad = np.zeros_like(x)
    for i in range(x.size):
        step = np.zeros_like(x)
        step.flat[i] = h
        grad.flat[i] = (fn(x + step) - fn(x - step)) / (2 * h)
    return grad


# --- partial derivatives and the gradient (eq. 11.3) ------------------------
def g(v):
    x, y = v
    return x**2 * y + 3 * y


def g_grad(v):
    x, y = v
    return np.array([2 * x * y, x**2 + 3])


point = np.array([2.0, 5.0])
print(f"analytic  grad g at {point}: {g_grad(point)}")
print(f"numerical grad g at {point}: {np.round(numerical_gradient(g, point), 6)}")
assert np.allclose(g_grad(point), numerical_gradient(g, point), atol=1e-5)

# --- section 6.1: the gradient really is the steepest direction -------------
grad = g_grad(point)
unit_grad = grad / np.linalg.norm(grad)
print(f"\nrate of increase in 2000 random unit directions vs the gradient:")
best_rate, best_dir = -np.inf, None
rng = np.random.default_rng(0)
for _ in range(2000):
    u = rng.normal(size=2)
    u /= np.linalg.norm(u)
    rate = grad @ u                              # eq. 11.5
    if rate > best_rate:
        best_rate, best_dir = rate, u
print(f"  best random direction : rate {best_rate:.6f}")
print(f"  the gradient direction: rate {grad @ unit_grad:.6f}  <- larger")
print(f"  ||grad||              : {np.linalg.norm(grad):.6f}  <- eq. 11.10")
assert grad @ unit_grad >= best_rate - 1e-9

# Perpendicular to the gradient, nothing changes — a contour line.
perp = np.array([-unit_grad[1], unit_grad[0]])
print(f"  perpendicular direction: rate {grad @ perp:+.2e}  <- zero")

# --- section 6.2: backpropagation by hand -----------------------------------
print("\n" + "=" * 62)
print("backpropagation on f(x, y) = (x + y) * max(0, x)  at x=2, y=-5")
print("=" * 62)

x, y = 2.0, -5.0

# forward
a = x + y
b = max(0.0, x)
out = a * b
print(f"forward : a = {a}, b = {b}, f = {out}")

# backward
d_out = 1.0
d_a = d_out * b                  # multiplication: gradient x the OTHER input
d_b = d_out * a
d_x_via_a = d_a * 1.0            # addition passes gradient through
d_y = d_a * 1.0
d_x_via_b = d_b * (1.0 if x > 0 else 0.0)    # relu gates it
d_x = d_x_via_a + d_x_via_b      # eq. 11.13: branching SUMS

print(f"backward: df/da = {d_a}, df/db = {d_b}")
print(f"          df/dx via a = {d_x_via_a}, via b = {d_x_via_b}, "
      f"total = {d_x}")
print(f"          df/dy = {d_y}")


def f_xy(v):
    return (v[0] + v[1]) * max(0.0, v[0])


num = numerical_gradient(f_xy, np.array([x, y]))
print(f"\nhand-computed : [{d_x}, {d_y}]")
print(f"numerical     : {np.round(num, 6)}")
assert np.allclose([d_x, d_y], num, atol=1e-5)

# --- eq. 11.19: the logistic-regression gradient ----------------------------
print("\n" + "=" * 62)
print("logistic regression gradient: prediction error times input")
print("=" * 62)


def sigmoid(z):
    return 1.0 / (1.0 + np.exp(-z))


def loss(w, xi, yi):
    p = sigmoid(w @ xi)
    p = np.clip(p, 1e-12, 1 - 1e-12)
    return -(yi * np.log(p) + (1 - yi) * np.log(1 - p))


rng = np.random.default_rng(1)
w = rng.normal(size=5)
xi = rng.normal(size=5)
yi = 1.0

p_hat = sigmoid(w @ xi)
analytic = (p_hat - yi) * xi                    # eq. 11.19
numeric = numerical_gradient(lambda v: loss(v, xi, yi), w)

print(f"p_hat = {p_hat:.6f}, y = {yi}")
print(f"analytic (p_hat - y) * x : {np.round(analytic, 6)}")
print(f"numerical                : {np.round(numeric, 6)}")
print(f"max abs difference       : {np.abs(analytic - numeric).max():.2e}")
assert np.allclose(analytic, numeric, atol=1e-6)

# --- the chain rule as multiplication, and why gradients vanish -------------
print("\n" + "=" * 62)
print("the chain rule multiplies — which is why depth is dangerous")
print("=" * 62)
print(f"{'depth':>7} {'sigmoid (x0.25)':>18} {'relu (x1.0)':>14} "
      f"{'slightly >1 (x1.1)':>20}")
for depth in (1, 10, 30, 60):
    print(f"{depth:>7} {0.25**depth:>18.3e} {1.0**depth:>14.3e} "
          f"{1.1**depth:>20.3e}")
print("\nBelow 1 the product vanishes; above 1 it explodes. Keeping the")
print("per-layer factor near 1 is the whole job of initialisation and")
print("normalisation (Part VI).")

# --- eq. 11.7: the Jacobian, and eq. 11.8: chain rule as matmul -------------
def h1(v):
    return np.array([v[0] ** 2, v[0] * v[1], np.sin(v[1])])


def jac_h1(v):
    return np.array([[2 * v[0], 0.0],
                     [v[1], v[0]],
                     [0.0, np.cos(v[1])]])


pt = np.array([1.5, 0.7])
J_analytic = jac_h1(pt)
J_numeric = np.stack([numerical_gradient(lambda v: h1(v)[i], pt) for i in range(3)])
print(f"\nJacobian is {J_analytic.shape} for f: R^2 -> R^3")
assert np.allclose(J_analytic, J_numeric, atol=1e-5)
print("analytic and numerical Jacobians agree")

# eq. 11.8: the Jacobian of a composition is the product of the Jacobians.
A = rng.normal(size=(4, 3))
B = rng.normal(size=(3, 2))
composed = lambda v: A @ (B @ v)
v0 = rng.normal(size=2)
J_comp = np.stack([numerical_gradient(lambda v: composed(v)[i], v0)
                   for i in range(4)])
assert np.allclose(J_comp, A @ B, atol=1e-5)
print(f"J_(f o g) == J_f J_g : {np.allclose(J_comp, A @ B, atol=1e-5)}")
```

## 8. Practical Example

The best way to see what PyTorch does is to build a tiny reverse-mode autodiff
engine yourself. It takes about sixty lines. Writing one is the fastest route
to never being confused by autograd again.

```python {tier=A name=micro-autograd}
"""A minimal reverse-mode automatic differentiation engine.

Each Value node stores its data, its parents, and a closure that knows how to
push gradient to those parents. Calling backward() topologically sorts the
graph and runs those closures in reverse — which is exactly what PyTorch does,
minus the tensors, kernels and device management.
"""
import math


class Value:
    def __init__(self, data, parents=(), op=""):
        self.data = float(data)
        self.grad = 0.0
        self._backward = lambda: None
        self._parents = set(parents)
        self._op = op

    def __repr__(self):
        return f"Value({self.data:.4f}, grad={self.grad:.4f})"

    def __add__(self, other):
        other = other if isinstance(other, Value) else Value(other)
        out = Value(self.data + other.data, (self, other), "+")

        def _backward():
            # Addition passes the gradient through unchanged, to BOTH parents.
            # The += is essential: a node used twice must accumulate.
            self.grad += out.grad
            other.grad += out.grad

        out._backward = _backward
        return out

    def __mul__(self, other):
        other = other if isinstance(other, Value) else Value(other)
        out = Value(self.data * other.data, (self, other), "*")

        def _backward():
            # Each parent receives the gradient times the OTHER parent's value,
            # which is why forward values must be retained.
            self.grad += other.data * out.grad
            other.grad += self.data * out.grad

        out._backward = _backward
        return out

    def relu(self):
        out = Value(max(0.0, self.data), (self,), "relu")

        def _backward():
            self.grad += (1.0 if self.data > 0 else 0.0) * out.grad

        out._backward = _backward
        return out

    def sigmoid(self):
        s = 1.0 / (1.0 + math.exp(-self.data))
        out = Value(s, (self,), "sigmoid")

        def _backward():
            self.grad += s * (1.0 - s) * out.grad      # eq. 2.16

        out._backward = _backward
        return out

    def log(self):
        out = Value(math.log(self.data), (self,), "log")

        def _backward():
            self.grad += (1.0 / self.data) * out.grad

        out._backward = _backward
        return out

    def __neg__(self):
        return self * -1.0

    def __sub__(self, other):
        return self + (-other if isinstance(other, Value) else Value(-other))

    def __radd__(self, other):
        return self + other

    def __rmul__(self, other):
        return self * other

    def backward(self):
        """Topologically sort, then run each node's backward closure in reverse."""
        order, visited = [], set()

        def build(node):
            if node not in visited:
                visited.add(node)
                for parent in node._parents:
                    build(parent)
                order.append(node)

        build(self)
        self.grad = 1.0                    # d(self)/d(self) = 1
        for node in reversed(order):
            node._backward()


# --- reproduce the hand computation of section 6.2 --------------------------
x = Value(2.0)
y = Value(-5.0)
f = (x + y) * x.relu()
f.backward()
print("f(x, y) = (x + y) * relu(x)  at x=2, y=-5")
print(f"  f      = {f.data}")
print(f"  df/dx  = {x.grad}   (hand-computed: -1)")
print(f"  df/dy  = {y.grad}   (hand-computed:  2)")
assert x.grad == -1.0 and y.grad == 2.0

# --- a full logistic-regression step, differentiated automatically ----------
print("\nlogistic regression on 3 features, gradient by autodiff:")
w = [Value(0.5), Value(-0.3), Value(0.8)]
xs = [1.2, -0.7, 0.4]
y_true = 1.0

z = w[0] * xs[0] + w[1] * xs[1] + w[2] * xs[2]
p = z.sigmoid()
# Binary cross-entropy for y = 1 reduces to -log(p).
loss = -p.log()
loss.backward()

p_val = p.data
print(f"  z = {z.data:.6f}, p = {p_val:.6f}, loss = {loss.data:.6f}")
print(f"  autodiff gradient : {[round(wi.grad, 6) for wi in w]}")
analytic = [(p_val - y_true) * xi for xi in xs]      # eq. 11.19
print(f"  analytic (p-y)*x  : {[round(a, 6) for a in analytic]}")
for wi, a in zip(w, analytic):
    assert abs(wi.grad - a) < 1e-9
print("  they agree exactly.")

# --- branching: a node used twice accumulates gradient ----------------------
a = Value(3.0)
out = a * a + a          # d/da (a^2 + a) = 2a + 1 = 7
out.backward()
print(f"\nd/da (a*a + a) at a=3 : {a.grad}  (expected 7)")
print("The += in each _backward is what makes this correct — a node with")
print("several consumers must SUM its incoming gradients (eq. 11.6).")
assert a.grad == 7.0
```

## 9. Common Mistakes

**Forgetting the chain rule on a composition.** If you differentiate
$\sin(x^{2})$ as just $\cos(x^{2})$, you leave out the inner factor $2x$.

**Assigning gradient instead of adding it up at a branch.** A value used twice
must add both contributions together. If you write `=` instead of `+=` in an
autodiff engine, you get wrong gradients with no warning. The demonstration at
the end of {{sec:8-practical-example}} would give 6 instead of 7.

**Confusing $\partial f/\partial x$ with $\dd f/\dd x$.** The partial
derivative holds the other variables fixed. The total derivative also counts
how those other variables themselves depend on $x$.

**Getting the gradient's shape wrong.** $\nabla f$ has the same shape as the
input. If it does not, something has been transposed (flipped between rows and
columns).

**Using a step size $h$ that is too small in numerical differentiation.**
Numerical differentiation means estimating a derivative with an actual small
nudge, as in the table in Section 4.1. Below about $10^{-8}$, rounding errors
in floating-point numbers take over, and accuracy gets *worse*, not better.
Central differences (nudging both up and down) at $h \approx 10^{-6}$ are close
to the best you can do in double precision.

**Believing ReLU's kink is a real problem.** In practice it is not. Landing on
exactly zero has probability zero, and frameworks pick a *subgradient* (a
stand-in slope at the corner) by convention.

**Expecting forward-mode differentiation to work for training.** It costs one
sweep per parameter. Reverse mode costs one sweep in total.

**Forgetting that the backward pass needs the forward values.** This is why
training memory is several times inference memory. It is the limit that
gradient checkpointing exists to ease.

## 10. Connection to Previous Chapters

{{ch:math-functions}} gave you composition, which the chain rule
differentiates. It also gave you the derivative of the logistic function that
{{eq:dl-dz}} relies on. {{ch:math-vectors}} gave you the dot product. Without
it, {{eq:steepest-proof}} could not be proved, and the geometric form of the
dot product does the real work in that proof. {{ch:math-matrices}} gave you the
matrix product that {{eq:jacobian-chain}} turns the chain rule into.

Looking ahead: {{ch:math-optimization}} uses the gradient to actually minimise
something. It also uses the Hessian to explain when that goes badly.

Beyond Part I: {{ch:dl-backprop}} is {{sec:6-mathematical-foundation}} applied
step by step to a whole network. The engine in {{sec:8-practical-example}} is a
working miniature of it. {{ch:dl-activations}} chooses activation functions
partly by their derivatives. {{ch:dl-initialization}} chooses starting weights
so that each layer's factor in the chain-rule product stays near 1, so the
product neither vanishes nor explodes. {{ch:tf-scaled-dot-product}} works out
the backward pass through attention using exactly these rules.

## 11. Exercises

**Beginner**

1. Differentiate $f(x) = 3x^{2} + 5x - 2$. Then evaluate it at $x = 2$.
2. Differentiate $f(x) = e^{2x}$ using the chain rule.
3. For $f(x, y) = x^{3}y^{2}$, compute both partial derivatives.
4. Give $\nabla f$ for $f(x,y,z) = x + 2y + 3z$. What does it tell you about
   the function?
5. Use {{eq:derivative-def}} to estimate the derivative of $\log x$ at $x = 2$
   with numbers. Compare your answer with $1/2$.

**Intermediate**

6. Differentiate $f(x) = \log(1 + e^{x})$, which is called the softplus. Show
   that its derivative is the logistic function.
7. Check $\sigma'(x) = \sigma(x)(1-\sigma(x))$ with numbers at $x = 1$.
8. For $f(x,y) = x^{2}y + y^{3}$, compute the gradient at $(1, 2)$. Then
   compute the directional derivative along $[1,1]\T/\sqrt{2}$.
9. Work through the backpropagation example in
   {{sec:6-mathematical-foundation}} again with $x = -1$, $y = 3$. What
   changes, and why?
10. Compute the Jacobian of $f(x,y) = [x + y,\; xy,\; x/y]\T$.
11. Derive {{eq:logreg-gradient}} yourself. Show the cancellation step clearly.

**Advanced**

12. Prove that the gradient points in the direction of steepest ascent. Say
    exactly which property of the dot product you use.
13. Show that the Hessian is symmetric when the second partial derivatives are
    continuous. This is Clairaut's theorem. State the condition precisely.
14. Derive the gradient of softmax cross-entropy. Show it equals
    $\hat{\vec{p}} - \vec{y}$.
15. Explain, by counting the cost, why reverse mode takes $O(1)$ sweeps and
    forward mode takes $O(n)$ for a function with a single-number output. When
    would forward mode be the better choice?
16. Derive the backward pass for $f(\mat{A}, \mat{B}) = \mat{A}\mat{B}$ with
    respect to both matrices. You are given an incoming gradient $\mat{G}$.

**Implementation**

17. Extend the autodiff engine with `tanh`, `exp`, and division. Check each one
    against numerical differentiation.
18. Add a `zero_grad()` method. Use the engine to run 100 steps of gradient
    descent on a quadratic with two parameters.
19. Write a gradient checker. It should compare analytic gradients (from a
    formula) with central-difference gradients (from nudging) for any function.
    Use it to find a bug you plant on purpose in a hand-written gradient.
20. Measure how the error of numerical differentiation depends on $h$. Sweep
    the step size from $10^{-1}$ to $10^{-14}$. Explain why the error curve is U-shaped.

**Reasoning**

21. Training uses several times the memory of inference. Explain why, in terms
    of the backward pass.
22. A network trains for a while, and then the loss becomes `nan` (not a
    number). List three causes from this chapter and {{ch:math-functions}} that
    could do this. Say how you would tell them apart.

## 12. Chapter Summary

A derivative is the limit of difference quotients: change in output over
change in input, as the change shrinks to nothing. You can read it as the slope
of a tangent line or as a rate of change. A partial derivative differentiates
with respect to one input and holds the rest fixed. The gradient collects all
the partial derivatives into a vector with the same shape as the input.

The gradient points in the direction of steepest increase. This is a theorem,
not a definition. The directional derivative is $\nabla f\T\vec{u} =
\norm{\nabla f}\cos\theta$, which is maximised when $\vec{u}$ lines up with the
gradient. In plain words, it is largest then. Moving at right angles to the gradient changes nothing. Gradient
descent steps against the gradient because that is provably the fastest way
down locally.

The chain rule multiplies derivatives along a composition. Where paths split
and join again, it adds them up. A deep network is a composition, so its
gradient is a product of one factor per layer. That is why the chain rule is
both what makes training possible and the cause of vanishing and exploding
gradients.

Backpropagation is the chain rule applied step by step over a computational
graph. Three patterns cover most of it. Addition passes the gradient on
unchanged. Multiplication sends each input the gradient times the other
input's value. A branching node adds up the gradients from everything that
uses it.

Reverse-mode differentiation computes the full gradient of a single-number
function in one backward sweep, however many parameters there are. Forward
mode would need one sweep per parameter. That difference is why training
billion-parameter models is possible at all. Its price is keeping the forward
values for the backward pass. That is why training needs far more memory than
inference.

The Jacobian extends the gradient to functions that output vectors, and the
chain rule becomes matrix multiplication. The Hessian holds second derivatives
and describes curvature. For real models it is far too large to build. That is
why practical optimisers approximate it instead of computing it.
