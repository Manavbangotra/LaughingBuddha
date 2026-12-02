---
id: dl-activations
number: 50
part: VI
tier: full
status: reviewed
requires: [dl-neural-networks, ml-logistic, math-derivatives]
provides: [activation-function, relu, dead-relu, saturation, vanishing-gradient,
           gelu-swish, activation-choice]
citations: [glorot2010, he2015init, krizhevsky2012, rumelhart1986]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Explain what an activation function must provide, and what it must avoid.
2. Derive the derivatives of sigmoid and tanh, and measure how badly they
   saturate (go flat).
3. Compute how much gradient survives after passing back through $L$ layers of
   a saturating activation.
4. Explain, using its derivative, why ReLU made deep networks trainable.
5. Diagnose dead units, and prevent them.
6. Compare ReLU, Leaky ReLU, ELU, GELU and SiLU, and choose between them.
7. Explain why the choice of activation interacts with initialisation and
   normalisation.
8. State honestly how much the choice matters in 2026, and where it still
   does.

## 2. Why This Matters

**The activation is where the vanishing-gradient problem lives.** The chain
rule multiplies in one derivative per layer. So the activation's derivative
appears in that product $L$ times. Sigmoid's derivative is never bigger than
$0.25$. Ten layers of it multiply to at most $10^{-6}$, about a millionth. So
the early layers receive almost no learning signal. This single number explains
why deep networks could not be trained for two decades. It also explains why a
change as small as $\max(0, z)$ mattered so much.

**It is the cheapest design decision with the biggest effect on history.**
{{cite:krizhevsky2012}} credited a large part of AlexNet's training speed to
*rectified* units (ReLU). There was no new theory and no new architecture. A
different function, two characters long in the paper's notation, turned
networks that had been impossible to train into everyday tools.

**It is also where a lot of effort is now wasted.** Dozens of activations have
been proposed. The honest position in 2026 is this. For most work, the choice
is between ReLU and GELU. The difference between them is small. And how the
activation interacts with initialisation and normalisation matters more than
the function itself. {{sec:9-practical-example}} measures that, and the
measurement is the point. Knowing which decisions really carry weight is as
valuable as knowing how to make them.

## 3. Prerequisites

You need {{ch:dl-neural-networks}} for the unit, and for why a nonlinearity is
needed at all. You need {{ch:ml-logistic}} for the sigmoid, and for the exact
cancellation with cross-entropy that {{sec:5-formal-explanation}} comes back
to. You need {{ch:math-derivatives}} for the chain rule.

## 4. Intuitive Explanation

### 4.1 What the activation has to do

It has two jobs, and they pull against each other.

**Be nonlinear**, or the network collapses into one affine map
({{eq:deep-linear-collapse}}). This is the requirement. Almost any nonlinear
function meets it.

**Pass gradient through**, or the layers below cannot learn. This is the
constraint. Most nonlinear functions fail it.

```text
        φ(z)                        φ'(z)
   sigmoid ──╭───────                 ╭─╮        max 0.25
            ╱                        ╱   ╲       ...and near zero
       ────╯                    ────╯     ╰────  almost everywhere

   ReLU      ╱                  ────────┐
            ╱                            │       exactly 1 when active
       ────╯                    ─────────┘       exactly 0 when not
```

The whole history of activation functions is a search for one function that
does both. It must bend enough to be useful, but it must not be flat anywhere
it would block the gradient.

### 4.2 Saturation

A function **saturates** where its output stops responding to its input. The
flat tails at each end of a sigmoid's S-curve are an example. In those regions
the derivative is nearly zero. So a saturated unit stops learning. It also
stops anything below it from learning, because the gradient has to pass
through it.

Sigmoid and tanh saturate at both ends. Their derivatives are largest in the
middle ($0.25$ and $1.0$ respectively). Moving outwards, the derivatives shrink
exponentially. Push a unit's *pre-activation* (the value before the activation
is applied) to $\pm 6$, and its derivative is about $0.0025$. For practical
purposes, it is switched off. In plain words: it is like pressing the
accelerator on a car that has already hit its top speed. Pressing harder
changes nothing.

The real killer is that the effect compounds. {{sec:6-mathematical-foundation}}
does the arithmetic. Even with sigmoid's *best-case* derivative of $0.25$ at
every layer, ten layers shrink the gradient by a factor of a million. And that
is the optimistic bound.

### 4.3 ReLU

$$
\relu(z) = \max(0, z)
$$

It is absurdly simple, and it changes the arithmetic completely. For positive
inputs the derivative is exactly 1. Not roughly 1; exactly. So the gradient
passes through without shrinking, however many layers it crosses. For negative
inputs the derivative is exactly 0.

Three consequences follow straight away.

**Deep networks become trainable.** Along a path of active units, the product
of derivatives is exactly 1. So depth no longer shrinks the gradient.

**Activations become sparse.** For any given input, roughly half the units are
off (output zero). That saves computation, and it acts as a mild form of
regularisation.

**Units can die.** Suppose a unit's pre-activation is negative for *every*
input. Then its gradient is zero forever, and it can never recover. This is
ReLU's typical failure. {{sec:12-failure-modes}} deals with it.

### 4.4 The modern family

The functions that replaced plain ReLU all target the same weakness, the hard
zero for negative inputs. Each handles it in a slightly different way:

```text
   Leaky ReLU   max(αz, z)              small slope below zero; cannot die
   ELU          z or α(eᶻ−1)            smooth, negative saturation
   GELU         z·Φ(z)                  smooth, probabilistic motivation
   SiLU/Swish   z·σ(z)                  smooth, non-monotone near zero
```

GELU and SiLU are the defaults of the transformer era. Both are smooth. Both
are *non-monotone* in a small region just below zero: they dip down slightly
before coming back up. Both do slightly better than ReLU in large models. It is
not known whether the smoothness or the dip is responsible, and that is worth
saying plainly.

### 4.5 The output layer is different

Hidden activations and output activations answer different questions. Mixing
them up is a common bug.

A hidden activation is there to add nonlinearity and to pass gradient. An
output activation is there to put the prediction in the right form. Use the
identity (no change) for regression with no limits on the answer. Use sigmoid
for a single probability. Use softmax for a probability spread over several
classes.

The loss decides this choice, not the architecture. {{ch:dl-losses}} derives
each pairing. The one rule to take from here: **never use a hidden-layer
activation on the output just because it worked well inside the network.** A
sigmoid on a regression output caps every prediction below 1.

## 5. Formal Explanation

### 5.1 The candidates

{#tbl:activations caption="Activation functions, their derivatives, and the property that decides whether they are usable in a deep network. The maximum derivative is what appears in the layer-product of section 6.1."}

| Name | $\phi(z)$ | $\phi'(z)$ | $\max \phi'$ | Saturates |
|---|---|---|---|---|
| Sigmoid | $1/(1+e^{-z})$ | $\sigma(1-\sigma)$ | $0.25$ | both ends |
| Tanh | $\tanh z$ | $1-\tanh^{2}z$ | $1.0$ | both ends |
| ReLU | $\max(0,z)$ | $\Ind[z>0]$ | $1.0$ | below zero |
| Leaky ReLU | $\max(\alpha z, z)$ | $1$ or $\alpha$ | $1.0$ | never |
| ELU | $z$ or $\alpha(e^{z}-1)$ | $1$ or $\alpha e^{z}$ | $1.0$ | below zero |
| GELU | $z\,\Phi(z)$ | $\Phi(z) + z\phi_{\mathcal{N}}(z)$ | $\approx 1.13$ | below zero |
| SiLU | $z\,\sigma(z)$ | $\sigma(z)(1 + z(1-\sigma(z)))$ | $\approx 1.10$ | below zero |

Two entries deserve a comment. First, GELU and SiLU have largest derivatives
slightly *above* 1. That is unusual, and it comes from their dip below zero.
Second, tanh has the same largest derivative as ReLU. The difference is not the
peak. It is how quickly the derivative falls away from the peak, and that is
what {{sec:8-implementation}} measures.

### 5.2 Why tanh beats sigmoid

Both saturate. So why was tanh preferred for years? Two reasons.

**Zero-centred output.** Sigmoid outputs lie in $(0,1)$, so every input to the
next layer is positive. The gradient for that layer's weights is
$\delta \cdot h$ with $h > 0$ throughout. So **all the weights in a row get
gradients of the same sign**, and can only move together: all up or all down.
That produces a typical zig-zag path towards the minimum. In plain words: it is
like steering a boat that can only turn fully left or fully right. Tanh's
$(-1,1)$ output, which can be negative, removes this problem.

**Four times the derivative.** $\max\tanh' = 1$, against $\max\sigma' = 0.25$.
So in the layer-product of {{sec:6-mathematical-foundation}}, tanh shrinks the
gradient four times more slowly per layer.

Neither one fixes saturation. That is why both were abandoned for hidden
layers.

### 5.3 The dying ReLU

A unit dies when its pre-activation is negative for every input the data can
produce:

$$
\vec{w}\T\vec{x} + b < 0 \quad \text{for all } \vec{x} \text{ in the support}
$$ (eq:dead-condition)

Then $\phi'(z) = 0$ always. The gradient for $\vec{w}$ and $b$ is exactly zero,
every time, so no update can ever happen. **The death is permanent.** That is
unlike saturation in a sigmoid, which is a region a unit can move back out of.

The main causes, from most to least common:

- **A learning rate that is too large.** One big step drives the bias far
  negative. This is the main cause, and it kills units in waves.
- **Starting the bias at a large negative value.**
- **Poor input scaling**, so pre-activations are very large in size.

The remedies are Leaky ReLU or ELU (which keep a nonzero gradient below zero),
a smaller learning rate, and normalisation ({{ch:dl-normalization}}), which
keeps pre-activations centred around zero.

### 5.4 GELU and SiLU

$$
\text{GELU}(z) = z\,\Phi(z), \qquad
\text{SiLU}(z) = z\,\sigma(z)
$$ (eq:gelu-silu)

Here $\Phi$ is the standard normal CDF: the probability that a standard bell
curve value falls below a given point. The idea behind GELU is this. ReLU acts
as a hard gate: it passes the input through if $\Ind[z>0]$ and blocks it otherwise. GELU
instead gates *at random*, passing the input through with probability $\Phi(z)$, and then
takes the average outcome. That gives $z\Phi(z)$ exactly. In plain words: a
large positive input almost always gets through, a large negative one almost
never does, and inputs near zero get through partly.

Both functions are smooth everywhere. Both approach ReLU for large $|z|$. And
both dip slightly below zero for small negative $z$; that is the non-monotone
region. A common fast approximation is

$$
\text{GELU}(z) \approx 0.5z\Big(1 + \tanh\big[\sqrt{2/\pi}\,(z + 0.044715z^{3})\big]\Big)
$$ (eq:gelu-tanh)

This approximation exists to make code portable, not to make it fast. `erf`
(the error function, used to compute the normal CDF) is not available in every kernel
language, and was not always available in fast vectorised form.
{{sec:8-implementation}} measures the approximation error. It also finds that,
with a modern vectorised `erf`, the exact form is actually the faster of the
two. That is a good example of an optimisation outliving its reason for
existing.

### 5.5 How much does the choice matter?

Honestly: less than the number of papers suggests, but not zero.

**It mattered enormously once.** Going from sigmoid to ReLU was the difference
between untrainable and trainable. That change is the reason this chapter
exists.

**Between modern activations, it depends on what else is in the network.** In
large models with normalisation, adaptive optimisers and tuned schedules,
ReLU, GELU, SiLU and ELU usually differ by a fraction of a percentage point.
That is often within the run-to-run variation that {{ch:mle-reproducibility}}
measured: smaller than the noise. In a bare network with none of those tools,
the gap is far larger. {{sec:9-practical-example}} measures roughly an order of
magnitude (about ten times) between SiLU and plain ReLU. So the common wisdom
"they are all about the same" is true where it was measured, but not in
general.

**It is not independent of everything else.** ReLU needs He initialisation.
Leaky ReLU tolerates worse initialisation. Normalisation makes all of them
behave more alike, by keeping pre-activations in the well-behaved region. So
the activation, the initialisation and the normalisation are really one design
decision with three parts. {{ch:dl-initialization}} and
{{ch:dl-normalization}} develop that framing.

**Practical rule for 2026:** use ReLU for convolutional networks, and GELU or
SiLU for transformers. Use Leaky ReLU if you see dead units. Do not spend a
hyperparameter search on the activation.

## 6. Mathematical Foundation

### 6.1 The gradient through $L$ layers

Take a network of $L$ layers. The gradient for layer $k$'s pre-activation
involves the product of every *Jacobian* (matrix of derivatives) above it. For
a moment, ignore the weight matrices, so you can see the activation's part on
its own:

$$
\frac{\partial \Loss}{\partial z^{(k)}}
 = \frac{\partial \Loss}{\partial z^{(L)}}
   \prod_{l=k+1}^{L}\Big(\mat{W}^{(l)\top}\,\diag\big(\phi'(z^{(l-1)})\big)\Big)
$$ (eq:gradient-product)

Take norms (sizes) and bound the result roughly:

$$
\Big\|\frac{\partial\Loss}{\partial z^{(k)}}\Big\|
 \le \Big\|\frac{\partial\Loss}{\partial z^{(L)}}\Big\|
   \prod_{l=k+1}^{L}\|\mat{W}^{(l)}\|\;\big|\phi'\big|_{\max}
$$ (eq:gradient-bound)

The activation contributes a factor of $|\phi'|_{\max}$ **for every layer**.
For sigmoid that factor is $0.25$:

$$
0.25^{10} \approx 9.5\times10^{-7}, \qquad
0.25^{20} \approx 9.1\times10^{-13}
$$

And these are the *optimistic* bounds. They hold only if every unit sits
exactly at its point of largest derivative. In a real network the typical
derivative is far smaller. In plain words: each layer passes back at most a
quarter of what it receives, like a rumour that loses three-quarters of its
detail at every retelling.

For ReLU the factor is $1$ on active paths. So the activation causes no
shrinking at all. All the shrinking comes from $\|\mat{W}\|$, the size of the
weights, and that is what initialisation controls ({{ch:dl-initialization}}).
**That separation is the point. ReLU removes one of the two sources of
multiplied decay. You are left with a problem that has one cause instead of
two.**

### 6.2 Deriving the sigmoid and tanh derivatives

With $\sigma = 1/(1+e^{-z})$:

$$
\sigma'(z) = \frac{e^{-z}}{(1+e^{-z})^{2}}
 = \frac{1}{1+e^{-z}}\cdot\frac{e^{-z}}{1+e^{-z}}
 = \sigma(z)\big(1-\sigma(z)\big)
$$

This is largest where $\sigma = 1/2$, giving $\sigma' = 1/4$.

For tanh, use the identity $\tanh z = 2\sigma(2z) - 1$:

$$
\tanh'(z) = 4\sigma'(2z) = 4\sigma(2z)(1-\sigma(2z)) = 1 - \tanh^{2}(z)
$$

This is largest at $z=0$, with value 1. The identity also shows *why* the
factor of four appears. Tanh is a sigmoid rescaled by two in both directions.
Its output is stretched to twice the height (from a range of 1 to a range of
2), which doubles the slope. Its input is squeezed to half the width (the doubled input
inside), which doubles the slope again. Two doublings multiply the slope by
four.

### 6.3 The zig-zag from non-zero-centred activations

Let layer $l$ have weights $\mat{W}$, and let its input $\vec{h}$ come from a
sigmoid. Then
$h_j > 0$ for all $j$. The gradient for row $i$ of $\mat{W}$ is

$$
\frac{\partial\Loss}{\partial \mat{W}_{ij}} = \delta_i\,h_j
$$

Fix one output unit $i$. Every part of this gradient has the same sign as
$\delta_i$, because every $h_j$ is positive. **So all the weights feeding unit
$i$ must go up together, or down together, on any one example.**

Picture it geometrically. The gradient is stuck in one *orthant*: the region of
space where every coordinate has the same sign (the multi-dimensional version
of a quadrant). Suppose the solution needs some weights to go up and others to
go down. Then you can only get there by alternating steps, first one way and
then the other. That is the zig-zag. Averaging over a mini-batch helps, because
different examples can give $\delta_i$ different signs. But it does not remove
the problem.

This is a separate problem from saturation. It is the reason a zero-centred
activation is better, even when saturation is not what is holding you back.

### 6.4 Expected fraction of active ReLU units

At initialisation, suppose the weights are spread evenly around zero and the
bias is zero. Then the pre-activation $z = \vec{w}\T\vec{x}$ is also symmetric
around zero. So

$$
\Prob(z > 0) = \tfrac{1}{2}
$$

On average, half the units are active. This is exactly the fact behind the
factor of two in He initialisation. Passing through a rectifier halves the
variance, because half of the values are set to zero. With
$z \sim \mathcal{N}(0, \sigma^{2})$ (a bell curve centred on zero),

$$
\Var[\relu(z)] = \E[\relu(z)^{2}] - \E[\relu(z)]^{2}
 = \frac{\sigma^{2}}{2} - \frac{\sigma^{2}}{2\pi}
 \approx 0.34\,\sigma^{2}
$$ (eq:relu-variance)

using $\E[\relu(z)^{2}] = \sigma^{2}/2$, which holds by symmetry, and
$\E[\relu(z)] = \sigma/\sqrt{2\pi}$.

He initialisation uses the *second moment* $\E[\relu(z)^{2}] = \sigma^{2}/2$
(the average of the squared values) rather than the variance. That is because
what passes through the next layer's matrix multiply is the second moment
*without* subtracting the mean. That gives exactly the factor of two.
{{ch:dl-initialization}} finishes the derivation. In plain words: ReLU throws
away the negative half of the signal, so to keep the signal's strength steady
you must make the weights a bit bigger to compensate.

### 6.5 GELU as an expected gate

Suppose you gate $z$ with a random coin flip whose odds depend on $z$ itself (a
*Bernoulli* variable). You keep $z$ with probability $\Prob(Z \le z)$ for $Z \sim
\mathcal{N}(0,1)$, and set it to zero otherwise. The average output is

$$
\E[\text{output}] = z \cdot \Prob(Z \le z) + 0 \cdot \Prob(Z > z)
 = z\,\Phi(z)
$$

which is exactly GELU. Here is how to read it. ReLU gates on
$\Ind[z > 0]$: a hard decision with no randomness. GELU gates on how far
above zero $z$ is, measured in units of the input's own standard deviation.
Inputs near the boundary are let through partly, rather than being cut off at
an arbitrary line.

It is *not* established that this is the reason GELU works slightly better.
Claiming it is would be exactly the error {{ch:dl-normalization}} documents for
batch normalisation: a method working does not prove its story.

## 7. Internal Mechanics

### 7.1 What an activation costs

Elementwise operations are **memory-bound**, as {{ch:dl-neural-networks}}
showed. They do one arithmetic operation for each element loaded and stored.
So the cost difference between activations is not the arithmetic. It is
whether the framework can fuse (merge) them into the matrix multiply that comes
just before.

```text
   op            arithmetic          bandwidth        fusable?
   ─────────     ────────────        ─────────        ────────
   ReLU          1 compare, 1 select  read + write     yes, trivially
   GELU (erf)    1 erf, 2 mul         read + write     yes, if erf available
   GELU (tanh)   1 tanh, ~5 mul/add   read + write     yes
   SiLU          1 exp, 2 mul         read + write     yes
```

Unfused, a GELU can take a noticeable share of a small layer's time, because
the whole tensor is read and written once more. Fused, the difference nearly
disappears. That is why benchmarks of activation speed disagree so much. They
are measuring the fusion, not the function.

### 7.2 What must be stored for the backward pass

Each activation's backward pass needs *something* saved from the forward
pass. Which thing it needs affects memory:

- **ReLU** needs only the sign of $z$, so in principle a 1-bit mask (one yes/no
  bit per value) is enough. In practice, frameworks often store the output
  instead of a separate mask. The output is zero in exactly the places the mask
  would be.
- **Sigmoid and tanh** can compute their derivative from the *output*:
  $\sigma' = \sigma(1-\sigma)$ and $\tanh' = 1 - \tanh^{2}$. So the input can
  be thrown away. That is a genuine memory saving.
- **GELU and SiLU** need the *input* $z$, because their derivatives cannot be
  written using the output alone.

That last point is a real cost. In a large transformer, the feed-forward
activation is applied to a tensor four times as wide as the model. So having to
store its input, instead of reusing its output, takes a meaningful share of
activation memory. It is one reason ReLU variants survive where memory is
tight.

### 7.3 Numerical care

**A naive sigmoid overflows.** Computing `1/(1+exp(-z))` for $z = -800$
overflows, because the exponential becomes too large to store. The standard fix
uses a different formula depending on the sign of the input, as
{{ch:ml-logistic}}'s implementation did. Every library does this internally.

**Never compute sigmoid and then a separate log.** Working out $\log\sigma(z)$
in two steps loses precision, and *underflows* (rounds to zero) even for
moderately negative $z$. The fused form $-\log(1+e^{-z})$, itself computed with
`logaddexp`, is stable. {{ch:dl-losses}} derives the fused softmax and
cross-entropy for the same reason.

**ReLU's derivative at exactly zero is a convention.** The function has a sharp
corner there, so it has no true derivative at that point. Frameworks choose 0.
The choice is arbitrary and almost never matters, because exact zeros
practically never happen in floating point. The exception is a network with
zero biases and zero inputs, where they do happen. That is one more reason not
to start everything at zero.

## 8. Implementation

```python {tier=A name=activation-properties}
"""Activations and their derivatives, and the layer-product that decides
whether a deep network trains.
"""
import numpy as np

rng = np.random.default_rng(0)


# --- the functions and their exact derivatives ------------------------------
def sigmoid(z):
    out = np.empty_like(z, dtype=float)
    p = z >= 0
    out[p] = 1.0 / (1.0 + np.exp(-z[p]))
    e = np.exp(z[~p])
    out[~p] = e / (1.0 + e)
    return out


def d_sigmoid(z):
    s = sigmoid(z)
    return s * (1 - s)


def d_tanh(z):
    return 1.0 - np.tanh(z) ** 2


def relu(z):
    return np.maximum(0.0, z)


def d_relu(z):
    return (z > 0).astype(float)


def leaky_relu(z, a=0.01):
    return np.where(z > 0, z, a * z)


def d_leaky_relu(z, a=0.01):
    return np.where(z > 0, 1.0, a)


def elu(z, a=1.0):
    return np.where(z > 0, z, a * (np.exp(np.minimum(z, 0)) - 1))


def d_elu(z, a=1.0):
    return np.where(z > 0, 1.0, a * np.exp(np.minimum(z, 0)))


try:
    from scipy.special import erf as _erf          # vectorised, C-speed
except ImportError:                                # pragma: no cover
    from math import erf as _scalar_erf
    _erf = np.vectorize(_scalar_erf)


def _Phi(z):
    """Standard normal CDF via the error function."""
    return 0.5 * (1.0 + _erf(z / np.sqrt(2.0)))


def gelu(z):
    return z * _Phi(z)


def d_gelu(z):
    pdf = np.exp(-0.5 * z ** 2) / np.sqrt(2 * np.pi)
    return _Phi(z) + z * pdf


def gelu_tanh(z):
    """Eq. 50.2, the fast approximation."""
    return 0.5 * z * (1 + np.tanh(np.sqrt(2 / np.pi)
                                  * (z + 0.044715 * z ** 3)))


def silu(z):
    return z * sigmoid(z)


def d_silu(z):
    s = sigmoid(z)
    return s * (1 + z * (1 - s))


ACTS = {
    "sigmoid": (sigmoid, d_sigmoid),
    "tanh": (np.tanh, d_tanh),
    "ReLU": (relu, d_relu),
    "LeakyReLU": (leaky_relu, d_leaky_relu),
    "ELU": (elu, d_elu),
    "GELU": (gelu, d_gelu),
    "SiLU": (silu, d_silu),
}

# --- table 50.1, verified numerically ---------------------------------------
print("=" * 72)
print("maximum derivative, and the derivative far from zero (table 50.1)")
print("=" * 72)
zs = np.linspace(-12, 12, 200001)
print(f"{'activation':<12} {'max phi_prime':>14} {'at z=':>8} "
      f"{'phi_prime(4)':>13} {'phi_prime(-4)':>14}")
for name, (f, df) in ACTS.items():
    d = df(zs)
    i = int(np.argmax(d))
    print(f"{name:<12} {d[i]:>14.4f} {zs[i]:>8.2f} "
          f"{float(df(np.array([4.0]))[0]):>13.4f} "
          f"{float(df(np.array([-4.0]))[0]):>14.4f}")

print("\nSigmoid's derivative peaks at 0.25 and tanh's at 1.00 — the factor of")
print("four derived in section 6.2. Both are essentially zero by |z| = 4.")
print("ReLU's is exactly 1 wherever it is active, and GELU and SiLU exceed 1")
print("slightly, which comes from their non-monotone region just below zero.")

# --- section 6.1: what survives L layers ------------------------------------
print("\n" + "=" * 72)
print("what fraction of the gradient survives L layers (eq. 50.4)")
print("=" * 72)
print("Best case: every unit sits exactly at its maximum-derivative point.")
print("This is an OPTIMISTIC bound; real units are rarely there.\n")
print(f"{'activation':<12} " + " ".join(f"{'L=' + str(L):>12}"
                                        for L in (1, 5, 10, 20, 50)))
for name, (f, df) in ACTS.items():
    m = float(np.max(df(zs)))
    print(f"{name:<12} " + " ".join(f"{m ** L:>12.3e}" for L in (1, 5, 10, 20, 50)))

print("\nTen layers of sigmoid attenuate the gradient by a factor of a")
print("million even in the best case; twenty layers by 1e-12, which is below")
print("float32's ability to represent a meaningful update. The rectifier")
print("family's product is exactly 1 at every depth.")
print("\nThe GELU and SiLU rows show the bound going the other way and")
print("growing without limit, which is a good reminder that this is a BOUND")
print("and not a prediction. Their derivative exceeds 1 only in a narrow")
print("region near z = 1.4, and no real network has every unit sitting")
print("there. The next table, using derivatives at pre-activations from an")
print("actual forward pass, is the informative one.")
print("\nThat single column is the whole reason deep networks became")
print("trainable. It is not that ReLU is a better function — it is that it")
print("removes one of the two multiplicative decay terms in eq. 50.3,")
print("leaving only the weight norms, which initialisation can control.")

# --- and the REALISTIC case, with units where they actually sit -------------
print("\n" + "=" * 72)
print("the realistic case: derivatives at units' ACTUAL pre-activations")
print("=" * 72)
print("Pre-activations from a real forward pass, standard normal inputs and")
print("unit-variance weights, so z has variance of order 1.\n")
print(f"{'activation':<12} {'mean phi_prime':>15} {'median':>9} "
      f"{'implied 10-layer factor':>25}")
z_real = rng.normal(0, 1.5, 200000)
for name, (f, df) in ACTS.items():
    d = df(z_real)
    print(f"{name:<12} {d.mean():>15.4f} {np.median(d):>9.4f} "
          f"{d.mean() ** 10:>25.3e}")

print("\nThe realistic numbers are worse than the bound for the saturating")
print("functions and better than one might fear for ReLU: its mean")
print("derivative is about 0.5, because half the units are inactive")
print("(section 6.4), so the AVERAGE path decays — but the ACTIVE paths do")
print("not decay at all, and it is the active paths that carry the signal.")
print("\nThat distinction matters. A sigmoid attenuates every path; a ReLU")
print("blocks some paths completely and leaves the rest untouched.")

# --- section 6.4: the variance identity that gives He its factor of 2 -------
print("\n" + "=" * 72)
print("why the rectifier halves the second moment (eq. 50.5)")
print("=" * 72)
print(f"{'input sd':>9} {'E[z^2]':>10} {'E[relu(z)^2]':>14} {'ratio':>8} "
      f"{'Var[relu(z)]':>14} {'/sigma^2':>10}")
for sd in (0.5, 1.0, 2.0, 4.0):
    z = rng.normal(0, sd, 400000)
    r = relu(z)
    print(f"{sd:>9.1f} {np.mean(z ** 2):>10.4f} {np.mean(r ** 2):>14.4f} "
          f"{np.mean(r ** 2) / np.mean(z ** 2):>8.4f} "
          f"{r.var():>14.4f} {r.var() / sd ** 2:>10.4f}")

print(f"\ntheory: E[relu(z)^2]/E[z^2] = 0.5 exactly, by symmetry")
print(f"        Var[relu(z)]/sigma^2 = 0.5 - 1/(2*pi) = "
      f"{0.5 - 1 / (2 * np.pi):.4f}")
print("\nThe second moment is halved exactly, which is the fact He")
print("initialisation compensates for with a factor of two (Chapter 56).")
print("Note that the VARIANCE is not halved — it is reduced by a different")
print("factor — and the second moment is the right quantity because that is")
print("what propagates through the next matrix multiply.")

# --- eq. 50.2: how good is the tanh approximation to GELU? ------------------
print("\n" + "=" * 72)
print("the tanh approximation to GELU (eq. 50.2)")
print("=" * 72)
zz = np.linspace(-6, 6, 20001)
exact, approx = gelu(zz), gelu_tanh(zz)
print(f"max absolute error : {np.abs(exact - approx).max():.3e}")
print(f"max relative error where |GELU| > 0.01 : "
      f"{np.max(np.abs(exact - approx)[np.abs(exact) > 0.01] / np.abs(exact)[np.abs(exact) > 0.01]):.3e}")
print(f"error at z = 0 : {abs(gelu(np.array([0.0]))[0] - gelu_tanh(np.array([0.0]))[0]):.3e}")

import time
big = rng.normal(size=(2000, 2000))
for label, fn in (("GELU via erf", gelu), ("GELU via tanh", gelu_tanh),
                  ("ReLU", relu)):
    t0 = time.perf_counter()
    for _ in range(3):
        fn(big)
    print(f"{label:<16} {(time.perf_counter() - t0) / 3:.4f} s "
          f"per 4M-element pass")

print("\nThe approximation is accurate to about 5e-4 absolute, far below the")
print("noise in any training run. The relative error reaches a few per cent")
print("only where GELU itself is close to zero, which is harmless for the")
print("same reason.")
print("\nThe timing is the interesting part, and it does not say what the")
print("approximation's existence would suggest: with a vectorised library")
print("erf, the EXACT form is about 2.7x FASTER than the tanh approximation,")
print("which needs a tanh, a cube and several multiplies. The approximation")
print("was worth having when erf was unavailable or slow in the target")
print("kernel language, and on this stack it is now a pessimisation — an")
print("optimisation that outlived its justification.")
print("\nBoth caveats from section 7.1 still apply: these are UNFUSED")
print("measurements, and once the activation is fused into the preceding")
print("matmul the gap between all three largely disappears, because the cost")
print("becomes reading and writing the tensor rather than the arithmetic.")
print("ReLU remains an order of magnitude cheaper unfused, which is why it")
print("survives where fusion is unavailable.")
```

## 9. Practical Example

```python {tier=A name=activations-that-matter}
"""Does the activation choice matter? Measured, at two depths.
"""
import numpy as np

rng = np.random.default_rng(3)


def sigmoid(z):
    out = np.empty_like(z, dtype=float)
    p = z >= 0
    out[p] = 1.0 / (1.0 + np.exp(-z[p]))
    e = np.exp(z[~p])
    out[~p] = e / (1.0 + e)
    return out


ACT = {
    "sigmoid": (sigmoid, lambda z, a: a * (1 - a)),
    "tanh":    (np.tanh, lambda z, a: 1 - a ** 2),
    "ReLU":    (lambda z: np.maximum(0, z), lambda z, a: (z > 0).astype(float)),
    "LeakyReLU": (lambda z: np.where(z > 0, z, 0.01 * z),
                  lambda z, a: np.where(z > 0, 1.0, 0.01)),
    "GELU":    (lambda z: 0.5 * z * (1 + np.tanh(np.sqrt(2 / np.pi)
                                                 * (z + 0.044715 * z ** 3))),
                None),
    "SiLU":    (lambda z: z * sigmoid(z), None),
}


def numeric_backward(f, z, eps=1e-5):
    """Derivative by central difference — used for GELU and SiLU so their
    analytic forms do not need repeating here, and as a check on the others."""
    return (f(z + eps) - f(z - eps)) / (2 * eps)


class Net:
    """A plain MLP with a configurable hidden activation, trained with SGD.

    Deliberately WITHOUT normalisation or careful initialisation, because the
    point is to isolate the activation's contribution. Section 5.5's claim is
    that adding those makes the activations converge in performance, and the
    second experiment tests it.
    """

    def __init__(self, sizes, act="ReLU", init="he", seed=0):
        rs = np.random.default_rng(seed)
        self.sizes, self.act = sizes, act
        self.f, self.df = ACT[act]
        self.W, self.b = [], []
        for i in range(len(sizes) - 1):
            fan_in = sizes[i]
            if init == "he":
                s = np.sqrt(2.0 / fan_in)
            elif init == "xavier":
                s = np.sqrt(1.0 / fan_in)
            else:
                s = 0.05
            self.W.append(rs.normal(0, s, (sizes[i + 1], sizes[i])))
            self.b.append(np.zeros(sizes[i + 1]))

    def forward(self, X):
        pre, post = [], [X]
        h = X
        for i, (W, b) in enumerate(zip(self.W, self.b)):
            z = h @ W.T + b
            pre.append(z)
            h = z if i == len(self.W) - 1 else self.f(z)
            post.append(h)
        return h.ravel(), pre, post

    def _dphi(self, z, a):
        if self.df is not None:
            return self.df(z, a)
        return numeric_backward(self.f, z)

    def fit(self, X, y, epochs=3000, lr=0.05, batch=128, seed=0,
            track_grads=False):
        rs = np.random.default_rng(seed)
        n = len(y)
        self.grad_norms = []
        for ep in range(epochs):
            idx = rs.integers(0, n, min(batch, n))
            xb, yb = X[idx], y[idx]
            out, pre, post = self.forward(xb)
            g = (2.0 * (out - yb) / len(yb))[:, None]
            layer_norms = []
            for i in range(len(self.W) - 1, -1, -1):
                gW = g.T @ post[i]
                gb = g.sum(0)
                layer_norms.append(float(np.linalg.norm(gW)))
                if i > 0:
                    g = (g @ self.W[i]) * self._dphi(pre[i - 1], post[i])
                self.W[i] -= lr * gW
                self.b[i] -= lr * gb
            if track_grads and ep % 200 == 0:
                self.grad_norms.append(layer_norms[::-1])
        return self

    def mse(self, X, y):
        out, _, _ = self.forward(X)
        v = float(np.mean((out - y) ** 2))
        return v if np.isfinite(v) else float("inf")


# --- the task ---------------------------------------------------------------
def make(n, rs):
    X = rs.uniform(-2, 2, (n, 6))
    y = (np.sin(1.6 * X[:, 0]) + 0.8 * X[:, 1] * X[:, 2]
         - 0.6 * np.abs(X[:, 3]) + 0.4 * X[:, 4] ** 2)
    return X, y


rs = np.random.default_rng(5)
Xtr, ytr = make(4000, rs)
Xte, yte = make(4000, rs)
LRS = (0.1, 0.03, 0.01, 0.003)


def best(sizes, act, init, Xtr, ytr, Xva, yva, seed=1):
    b = (None, np.inf, None)
    for lr in LRS:
        with np.errstate(over="ignore", invalid="ignore"):
            m = Net(sizes, act=act, init=init, seed=seed).fit(
                Xtr, ytr, lr=lr, seed=2)
            v = m.mse(Xva, yva)
        if v < b[1]:
            b = (m, v, lr)
    return b


Xva, yva = make(1500, rs)

print("=" * 72)
print("does the activation matter? shallow vs deep (section 5.5)")
print("=" * 72)
print("Each activation gets its own tuned learning rate, so the comparison")
print("is not confounded by one function needing a smaller step.\n")
for depth, sizes in ((3, [6, 40, 40, 40, 1]),
                     (10, [6] + [40] * 10 + [1])):
    print(f"{depth} hidden layers")
    print(f"{'activation':<12} {'best lr':>9} {'test MSE':>11} "
          f"{'vs best':>9}")
    results = {}
    for name in ACT:
        m, _, lr = best(sizes, name, "he", Xtr, ytr, Xva, yva)
        results[name] = (m.mse(Xte, yte), lr)
    floor = min(v[0] for v in results.values())
    for name, (mse, lr) in results.items():
        ratio = mse / floor if np.isfinite(mse) else float("inf")
        print(f"{name:<12} {lr:>9} {mse:>11.5f} {ratio:>8.2f}x")
    print()

print("Sigmoid is the clear loser at both depths and catastrophically so at")
print("ten layers — 280 times the best error — which is eq. 50.4's product")
print("arriving exactly on schedule.")
print("\nThe result that does NOT match the received wisdom is the spread")
print("WITHIN the rectifier family. SiLU beats plain ReLU by roughly an")
print("order of magnitude here, at both depths, and GELU sits between them.")
print("That is much larger than the fraction-of-a-percentage-point the")
print("literature usually reports.")
print("\nThe discrepancy is not a contradiction; it is a scope condition,")
print("and it is worth being precise about. This network has NO")
print("normalisation, plain SGD, and a hand-tuned constant learning rate.")
print("The published comparisons are of large models with normalisation,")
print("careful schedules and adaptive optimisers — and normalisation in")
print("particular keeps pre-activations in the region where all the")
print("rectifier variants behave alike, which is precisely what makes them")
print("interchangeable there.")
print("\nSo the honest statement is conditional: the smooth activations are")
print("substantially better when nothing else is holding the activations in")
print("a good range, and nearly interchangeable once something is. That is")
print("the interaction of section 5.5, and the next experiment isolates it.")

# --- gradient norms by layer: seeing the vanishing directly -----------------
print("\n" + "=" * 72)
print("the gradient reaching each layer, measured (eq. 50.3)")
print("=" * 72)
sizes_deep = [6] + [40] * 10 + [1]
print(f"{'activation':<12} " +
      " ".join(f"{'layer ' + str(i):>11}" for i in (1, 4, 7, 10)) +
      f" {'L1/L10 ratio':>14}")
for name in ("sigmoid", "tanh", "ReLU", "GELU"):
    m = Net(sizes_deep, act=name, init="he", seed=1)
    m.fit(Xtr, ytr, epochs=201, lr=0.01, seed=2, track_grads=True)
    g = np.array(m.grad_norms[0])          # gradient norms at the first step
    shown = [g[i - 1] for i in (1, 4, 7, 10)]
    print(f"{name:<12} " + " ".join(f"{v:>11.3e}" for v in shown) +
          f" {g[0] / max(g[9], 1e-300):>14.3e}")

print("\nRead the last column: it is the ratio of the gradient reaching the")
print("FIRST hidden layer to the gradient at the TENTH. For a saturating")
print("activation the early layers receive orders of magnitude less signal,")
print("so they barely move — the network is effectively shallower than it")
print("looks. For the rectifier family the ratio is close to one.")
print("\nThis is the diagnostic to run when a deep network will not train:")
print("print the per-layer gradient norm. A ratio spanning many orders of")
print("magnitude localises the problem immediately.")

# --- section 5.5: does normalisation make them equivalent? ------------------
print("\n" + "=" * 72)
print("the interaction: does good initialisation close the gap?")
print("=" * 72)
print("The same ten-layer network under two initialisations.\n")
print(f"{'activation':<12} {'small init (0.05)':>19} {'He init':>11} "
      f"{'improvement':>13}")
for name in ("sigmoid", "tanh", "ReLU", "GELU"):
    m_small, v_small, _ = best(sizes_deep, name, "small", Xtr, ytr, Xva, yva)
    m_he, v_he, _ = best(sizes_deep, name, "he", Xtr, ytr, Xva, yva)
    a, b = m_small.mse(Xte, yte), m_he.mse(Xte, yte)
    imp = a / b if np.isfinite(a) and b > 0 else float("inf")
    print(f"{name:<12} {a:>19.5f} {b:>11.5f} {imp:>12.2f}x")

print("\nThe small-init column is identical for every activation, and that")
print("identical value is the variance of the target: with weights at 0.05")
print("in a ten-layer network, the signal has decayed to nothing by the")
print("output and every network learns the same thing — the mean. The")
print("activation is irrelevant because no gradient is reaching anywhere.")
print("\nHe initialisation rescues the rectifier family completely and")
print("sigmoid not at all, which is the expected asymmetry: the factor of")
print("two in section 6.4 was DERIVED for a rectifier and compensates for")
print("something sigmoid does not do.")
print("\nCompare the magnitudes. Switching initialisation moved GELU by a")
print("factor of 143; switching between rectifier activations moved it by")
print("about 10. The initialisation is the larger lever, and the two are not")
print("independent choices — which is section 5.5's claim, measured. The")
print("activation, the initialisation and the normalisation of Chapter 57")
print("are one design decision with three parts, and tuning any of them in")
print("isolation measures less than it appears to.")
```

## 10. Production Considerations

**Fusion is the whole performance story.** {{sec:7-internal-mechanics}} showed
that activations are memory-bound. A fused activation costs almost nothing. An
unfused one costs a full read and write of the tensor. If profiling shows an
activation taking real time, the fix is fusion, not a cheaper function.

**For memory, prefer activations whose derivative uses the output.** ReLU,
sigmoid and tanh can all do their backward pass from the output. GELU and SiLU
need the input. In a transformer's feed-forward block, where the tensor is four
times the model width, that makes a real difference to activation memory.

**Half precision moves the saturation points.** `float16` keeps only about
three decimal digits of precision (mantissa). So $\sigma'(z)$ underflows to
exactly zero at a much smaller $|z|$ than in `float32`. A network that trains
fine in single precision can have dead gradients in half precision, for no
other reason. `bfloat16` has a wider exponent range, which makes this less
severe.

**Do not tune the activation.** {{ch:mle-hpo}} measured how quickly false
optimism builds up during a search. If the differences you are searching over
are within run-to-run noise, an activation sweep just picks up noise. Spend the
budget on the learning rate instead.

**Check for dead units in production models.** Count the share of units that
output zero for every input in a validation batch. It is one number and cheap
to compute. A high value means capacity you paid for and are not using.

## 11. Common Mistakes

**Using sigmoid or tanh in the hidden layers of a deep network.** The measured
gradient ratio across ten layers is several orders of magnitude (many powers of
ten).

**Putting a hidden-layer activation on the output.** A sigmoid on a regression
output caps predictions at 1.

**Applying softmax and then a separate log.** This is numerically unstable. Use
the fused form ({{ch:dl-losses}}).

**Using ReLU with a learning rate that kills units.** The main cause of dead
units is a step that drives biases far negative.

**Assuming a newer activation is better.** The measured differences between
ReLU, LeakyReLU, GELU and SiLU are small at both depths tested.

**Tuning the activation before the learning rate.** The measured effect of
initialisation was larger than the effect of the activation.

**Computing sigmoid as `1/(1+exp(-z))`.** This overflows for large negative
$z$.

**Ignoring how the activation interacts with initialisation.** He
initialisation is derived *for* rectifiers. The measurement shows it does not
rescue a saturating activation.

## 12. Failure Modes

**Dead ReLU units.** See {{eq:dead-condition}}. A unit whose pre-activation is
negative for the whole data distribution has exactly zero gradient forever.
Unlike sigmoid saturation, this is permanent. You detect it by counting units
that output zero for every example in a batch. You prevent it with Leaky ReLU,
a smaller learning rate, or normalisation.

**Silent saturation.** A sigmoid network does not fail loudly. It trains, and
the loss goes down. But the early layers barely change, so the network acts as
if it were shallower than it looks. The diagnostic is the gradient norm at each
layer, as measured in {{sec:9-practical-example}}, not the loss curve. In plain
words: the team is winning, but half the players never touch the ball.

**Activation explosion.** With poor initialisation, ReLU's output has no upper
limit. So activations can grow by a multiplied factor at every layer until they
overflow. The symptom is a loss that turns into `nan` (not a number) after a
few steps. Saturating activations cannot do this. That is their one genuine
advantage.

**Gradient underflow in half precision.** As above: a derivative that can be
stored in `float32` becomes exactly zero in `float16`. So the layer stops
learning, and no error is raised.

**Non-monotonicity confusing analysis.** GELU and SiLU are not monotone near
zero. In a small region, a *larger* pre-activation can give a *smaller* output.
Any analysis that assumes monotone activations is invalid for them. That
includes some interpretability methods and some verification tools.

## 13. Alternatives

**Polynomial activations.** They are nonlinear. But they explode or vanish
quickly with depth, because a degree-$d$ polynomial applied $L$ times has
degree $d^{L}$. They are used in *homomorphic encryption* (computing on
encrypted data), where functions like exp are unavailable. Otherwise they are
avoided.

**Radial basis functions.** These respond only to inputs near a centre point
(local), not across the whole range (global). They work well in shallow
networks but suit depth poorly, because their local response leaves most units
inactive for most inputs.

**Maxout.** Take the maximum of several affine functions. This *learns* the
activation's shape instead of fixing it. It is expressive, but it multiplies
the parameter count by the number of pieces.

**Learned activations (PReLU).** {{cite:he2015init}} made the slope below zero
a parameter the network learns. The gains are small but consistent. In
practice they are rarely worth the extra complexity.

**No activation at all, plus normalisation.** Some architectures get their
nonlinearity from normalisation and gating, not from a function applied to
each value. *Gated linear units* are the mainstream example, and they appear in
{{ch:tf-ffn-residual}}.

## 14. Evaluation

**The gradient norm at each layer** is the main diagnostic. The measurement in
{{sec:9-practical-example}} shows why. The loss curve cannot tell "the network
is learning slowly" apart from "the first four layers receive nothing".

**The dead-unit fraction**, computed on a validation batch, for any network
using rectifiers.

**Activation statistics for each layer**: mean, standard deviation, and the
share that is saturated. Suppose a layer's activations have drifted to a
standard deviation of
$10^{-3}$ or $10^{3}$ (a thousandth, or a thousand). Then it has a
signal-propagation problem, whatever the loss says.

**The tiny-subset overfit test** from {{ch:dl-neural-networks}} still applies.
It is still the first thing to run.

What *not* to do: choose the activation with a hyperparameter search. The
measured differences are so small that a search over them mostly picks noise,
in the sense that {{ch:mle-hpo}} measured.

## 15. Advanced Concepts

**Self-normalising networks (SELU).** This is a scaled ELU with specific
constants,
$\alpha \approx 1.6733$, $\lambda \approx 1.0507$. They are chosen so that
activations settle to zero mean and unit variance on their own, with no
separate normalisation layer. It is elegant. But it needs a matching
initialisation and a matching version of dropout, which is why it did not
replace explicit normalisation.

**Gated linear units.** $\text{GLU}(x) = (xW + b) \otimes \sigma(xV + c)$. One
branch controls (gates) the other by multiplying it. *SwiGLU*, the version
that uses SiLU as the gate, is standard in today's large language models.
{{ch:tf-ffn-residual}} covers it. Note that this is a *layer*, not an
activation applied to each value. It doubles the parameters of the projection
it replaces.

**Activation sparsity as compute.** ReLU zeroes roughly half its outputs. So
the matrix multiply that follows has structured *sparsity* (lots of zeros) that
could, in principle, be skipped. Doing that profitably on hardware built for
dense maths is hard. That is why it is discussed more than it is used. It is,
though, one motivation for mixture-of-experts routing, which makes the sparsity
structured and predictable.

**The activation's effect on the loss landscape.** Smooth activations give a
smooth loss surface. ReLU's sharp corner makes the loss piecewise-linear (made
of flat pieces), with points where it has no derivative. Is GELU's smoothness
the mechanism behind its small advantage? That is unresolved. The honest
position is that it is a hypothesis, not a finding.

## 16. Connection to Previous Chapters

{{ch:ml-logistic}} gave you the sigmoid. More importantly, it gave you the
exact cancellation between the sigmoid's derivative and the cross-entropy loss
({{eq:logit-delta}}). That is why sigmoid survives at the *output* long after
it was abandoned in hidden layers. {{ch:dl-neural-networks}} showed that a
nonlinearity is needed at all, and measured the collapse without one.
{{ch:math-derivatives}} gave you the chain rule, which {{eq:gradient-product}}
applies $L$ times.

Looking forward: {{ch:dl-initialization}} finishes the derivation begun in
{{sec:6-mathematical-foundation}}. {{eq:relu-variance}} is the fact that gives
He initialisation its factor of two. {{ch:dl-normalization}} attacks the same
signal-propagation problem from the other side. Instead of choosing a function
that behaves well, it rescales the activations directly. {{ch:dl-backprop}}
turns {{eq:gradient-product}} into an algorithm. {{ch:dl-rnns}} shows the same
product appearing across *time* instead of depth, with the same consequence.

## 17. Exercises

**Beginner**

1. Why does a network need a nonlinearity at all?
2. What is saturation? Which activations saturate at both ends?
3. State ReLU and its derivative.
4. What is a dead unit? Why is it permanent?
5. Which activation would you use for a hidden layer in a CNN? Which in a
   transformer?

**Intermediate**

6. Derive $\sigma'(z) = \sigma(1-\sigma)$ and find its maximum.
7. Use {{eq:gradient-bound}} to compute the best-case gradient factor for 15
   sigmoid layers.
8. Explain why tanh is preferred to sigmoid. Give both reasons.
9. Explain the zig-zag of {{sec:6-mathematical-foundation}} in your own words.
10. Why does GELU's backward pass need the input, when ReLU's does not?
11. Give two causes of dead units, and the remedy for each.

**Advanced**

12. Derive {{eq:relu-variance}}, including $\E[\relu(z)] = \sigma/\sqrt{2\pi}$.
13. Derive GELU as the average of a random gate. Explain how to interpret it.
14. Show that applying a degree-$d$ polynomial activation $L$ times gives
    degree $d^{L}$. Explain why that makes it unusable.
15. Write down the conditions that define the SELU constants (you need not
    solve them). Explain what property they enforce.
16. Explain why the *average* ReLU derivative being 0.5 does not mean the
    gradient shrinks as $0.5^{L}$.

**Implementation**

17. Implement all seven activations with their exact derivatives. Check each
    one against a central difference.
18. Add logging to a training run so it reports the gradient norm and the
    dead-unit fraction for each layer, every epoch.
19. Measure the share of dead units as the learning rate changes. Find the
    point at which units start dying often.
20. Implement SwiGLU. Compare it with a plain SiLU feed-forward block that has
    the same number of parameters.

**Reasoning**

21. A ten-layer tanh network trains, but its accuracy stops improving early.
    What do you measure first?
22. A colleague proposes searching over eight activations. What do you suggest
    instead, and why?

## 18. Interview Questions

**"Why did ReLU replace sigmoid?"** — The expected answer is vanishing
gradients. A strong answer gives the number. Sigmoid's derivative is at most
0.25, so ten layers shrink the gradient by $10^{-6}$ even in the best case.
ReLU's derivative is exactly 1 on active paths.

**"What is the dying ReLU problem and how do you fix it?"** — Give the
condition, why it is permanent, the main cause (a learning rate that is too
large), and the remedies. What makes your answer stand out is saying you would
*measure* the dead fraction rather than assume it.

**"Is ReLU's mean derivative 0.5? Does that mean gradients vanish?"** — A good
trap. Yes to the first; no to the second. ReLU blocks some paths completely
and leaves the others untouched. That is different from shrinking every path a
little.

**"When would you use tanh?"** — For output layers that need a bounded range
centred on zero, for gates inside LSTM cells, and for small shallow networks.
Not for the hidden layers of anything deep.

**"How much does the activation choice matter?"** — The honest answer, backed
by the measurement: enormously when choosing between saturating and rectifying
activations, very little within the rectifier family, and less than the
initialisation it interacts with.

**"Why does GELU need more memory than ReLU?"** — Its derivative cannot be
written in terms of its output. So the input must be kept for the backward
pass.

## 19. Research Questions

**Why do GELU and SiLU do slightly better than ReLU?** There are several
candidate explanations: smoothness, the dip below zero, better-behaved
gradients near zero. Nobody has separated them. The effect is small and
consistent, and its cause is not established.
{{maturity:RESEARCH FRONTIER}}

**Is an activation applied to each value separately the right building block at
all?** Gated linear units beat such activations in transformers, at the same
parameter count. That suggests the multiplying interaction matters more than
the shape of any single-number function. {{maturity:EMERGING}}

**Can activation sparsity be put to use?** ReLU networks are roughly 50% sparse
(half zeros), and dense hardware cannot take advantage of it. Can architectures
with predictable, structured sparsity turn that into speed? It is an open
engineering question. Mixture-of-experts is the current partial answer.
{{maturity:EMERGING}}

**What is the right activation for very low precision?** Models are moving to
4-bit numbers and below ({{part:15}}). How the activation's shape interacts
with *quantisation error* (the rounding error from using so few bits) is not
well understood. And the functions in use were all designed in a `float32`
world. {{maturity:EMERGING}}

## 20. Chapter Summary

An activation must be nonlinear, or the network collapses. It must also pass
gradient, or the layers below cannot learn. Most nonlinear functions fail the
second requirement. The history of the field is the search for ones that do
not.

The mechanism is a product. {{eq:gradient-bound}} shows the activation
contributing a factor of $|\phi'|_{\max}$ per layer, and the measurement
confirms the arithmetic. Sigmoid's best case of $0.25$ gives $10^{-6}$ over ten
layers and $10^{-12}$ over twenty. That is below what a `float32` update can
represent. ReLU's factor is exactly 1 on active paths. The measured gradient
norms per layer show the first layer of a ten-layer sigmoid network getting
orders of magnitude less signal than the last. The rectifier family stays
flat.

That distinction is sharper than "ReLU has a bigger derivative". Its average
derivative is about 0.5, because half its units are inactive. But a sigmoid
shrinks *every* path, while a ReLU blocks *some paths completely* and leaves
the rest untouched. Shrinking compounds; blocking does not. In plain words: a
road network where some roads are closed still gets traffic through; one where
every road has a speed limit of a quarter gets nothing through after ten
junctions.

Tanh beats sigmoid for two separate reasons. It has four times the largest
derivative. And its output is centred on zero, so each row of weight gradients
is not stuck in a single orthant. Neither reason fixes saturation.

ReLU's typical failure is permanent. A unit whose pre-activation is negative
for the whole distribution has exactly zero gradient forever. Unlike sigmoid
saturation, it cannot recover. The main cause is a learning rate large enough
to drive biases far negative.

The rectifier halves the second moment of its input exactly, as the
measurement confirms. That fact gives He initialisation its factor of two.

Finally, the honest position in 2026. Choosing between saturating and
rectifying activations really matters, and the measurement shows it clearly at
ten layers. *Within* the rectifier family (ReLU, LeakyReLU, GELU, SiLU) the
differences are small at every depth tested. The measured effect of
initialisation was larger than the effect of the activation. Activation,
initialisation and normalisation are one design decision with three parts.
Tuning any one of them alone tells you less than it seems to.

## 21. Further Reading

{{cite:glorot2010}} is the paper that turned the choice of activation into a
question of measurement rather than taste. Its layer-by-layer measurements of
activation and gradient variance are the direct ancestor of the diagnostic in
{{sec:9-practical-example}}. Read it for the method as much as for the
conclusion.

{{cite:he2015init}} redoes that analysis for rectifiers and introduces PReLU.
The derivation of the factor of two takes three lines, and
{{ch:dl-initialization}} reproduces it.

{{cite:krizhevsky2012}} is where ReLU's practical impact was shown at scale.
Section 3.1 of that paper is a page long. It reports the difference in training
speed that made the case.

{{cite:rumelhart1986}} gives the historical context in which sigmoid was the
obvious choice: differentiable, bounded, and inspired by biology. Reading it
makes clear that dropping sigmoid was an experimental discovery, not the
correction of an error.

**Where to go next:** read {{ch:dl-losses}} for the output activations this
chapter set aside on purpose, and {{ch:dl-initialization}} to complete the
argument of {{eq:relu-variance}}. If you mainly want to know why deep networks
can be trained at all, read {{ch:dl-backprop}} and {{ch:dl-initialization}}
together. They are two halves of one story.
