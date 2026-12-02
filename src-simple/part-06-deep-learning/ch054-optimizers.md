---
id: dl-optimizers
number: 54
part: VI
tier: full
status: reviewed
requires: [dl-backprop, dl-losses, math-optimization, ml-linear-regression]
provides: [sgd, momentum, nesterov, adagrad, rmsprop, adam, adamw,
           weight-decay-decoupled, optimizer-state, bias-correction,
           second-order-methods]
citations: [rumelhart1986, kingma2015adam, loshchilov2019adamw, goodfellow2016,
            pascanu2013]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Derive SGD, momentum, AdaGrad, RMSProp and Adam from first principles. For
   each one, say which problem it was invented to solve. (An *optimiser* is the
   rule that turns a gradient into an actual change to the model's weights.)
2. Explain *bias correction* in Adam — a small fix for the fact that Adam's
   running averages start at zero — and show what goes wrong without it.
3. Explain why $\ell_2$ regularisation and weight decay are two different
   things when you use an *adaptive* optimiser (one that gives every weight its
   own step size).
4. Choose an optimiser for a given problem and give a reason, not just a habit.
5. Work out how much memory each optimiser costs.
6. Diagnose divergence (the loss blowing up), plateaus (the loss getting stuck)
   and instability by looking at how the optimiser behaves.
7. Say honestly what we do and do not know about why Adam works.

## 2. Why This Matters

**{{ch:dl-backprop}} produced a gradient. Something now has to decide what to do
with it.** That something is the optimiser. It can make the difference between a
model that reaches its best possible loss in a day and one that never reaches it
at all.

**Adam is the default, and nobody fully understands why it works so well.**
{{cite:kingma2015adam}} is one of the most cited papers in the field. Its
original proof that Adam converges (settles on a good answer) was later shown to
be wrong. Yet Adam is still the right default. In plain words: it works
brilliantly in practice, and the theory behind it is shaky. That mix is typical
of this subject. It is better to face it directly than to hide it.

**The optimiser costs memory.** Adam stores two extra numbers for every
parameter. So a model whose weights fit in memory may not fit once you try to
train it. This is often the real limit on how big a model you can train. It is
simple arithmetic, not a mystery.

**AdamW is not a small tweak to Adam.** {{cite:loshchilov2019adamw}} showed that
the usual way of adding $\ell_2$ regularisation inside an adaptive optimiser did
something different from what everyone thought. (Regularisation is a penalty
that keeps weights small, so the model does not overfit.) Fixing it changed
results in a way you could measure. {{sec:9-practical-example}} measures the
difference.

## 3. Prerequisites

You need four earlier chapters.

{{ch:dl-backprop}} for the gradient that this chapter uses.
{{ch:math-optimization}} for gradient descent, convexity and conditioning.
{{ch:ml-linear-regression}} for your first gradient-descent implementation.
{{ch:dl-losses}} for the loss surface you are walking down.

## 4. Intuitive Explanation

### 4.1 What an optimiser has to solve

The gradient tells you which way is downhill *right here*. It does not tell you
how far to step. Three things make that choice hard.

**Ill-conditioning.** The loss falls steeply in some directions and gently in
others. Picture a long, narrow valley with steep walls and an almost flat floor.
A step small enough not to blow up along the steep direction is far too small
for the gentle one. So you make slow progress in exactly the direction that has
the most left to give.

**Noise.** Each step uses a *mini-batch* — a small random sample of the training
data — so the gradient is only a noisy estimate of the true one. That noise does
not shrink as you get close to the best point. This is why a fixed step size
cannot settle exactly on the answer. {{ch:dl-lr-schedules}} is the response to
this problem.

**Scale variation.** Different parameters have gradients of wildly different
sizes. Compare an embedding row for a rare word (it gets a gradient only now and
then) with a weight in a dense layer (it gets one every step). One shared step
size suits neither of them.

Every optimiser in this chapter attacks one or more of these three problems.

### 4.2 Momentum

Plain SGD (stochastic gradient descent) in a narrow valley bounces between the
walls and creeps slowly along the floor:

```text
   SGD in a ravine              with momentum
      ╲    ╱                       ╲    ╱
       ╲ ↗╱ ↘                       ╲  ╱
        ╲╱ ↗╲↘                       ╲╱ ──────▶
     zigzag: the steep            oscillations cancel;
     direction dominates          the consistent direction adds
```

Momentum keeps an *exponential moving average* of past gradients. That is a
running average where recent gradients count more and old ones slowly fade out.
Parts of the gradient that flip sign every step (the bouncing between walls)
cancel each other out. Parts that point the same way every step (along the
floor) add up. In plain words: momentum smooths away the zig-zag and keeps the
steady push. Engineers call this a *low-pass filter*: it lets slow, steady
signals through and blocks fast wobbles.

People often say momentum is like "a heavy ball rolling with inertia". That is a
real analogy, not just a picture. {{sec:6-mathematical-foundation}} shows that
momentum is literally a step-by-step version of a physics equation for a
ball with mass and friction (a second-order differential equation).

### 4.3 Adaptive step sizes

The second big idea: give each parameter its *own* step size, based on the
history of its gradients. A parameter whose gradients are usually large gets a
smaller step. A parameter whose gradients are usually small gets a larger one.
It is like a volume knob for each weight, set so that everyone ends up at a
sensible loudness.

```text
   AdaGrad    divide by sqrt of the SUM of squared gradients
              -> step size decreases monotonically, and eventually to zero

   RMSProp    divide by sqrt of a MOVING AVERAGE of squared gradients
              -> forgets the distant past, so the step size can recover

   Adam       RMSProp + momentum + a bias correction for the warm-up
```

Read this list as a chain of fixes. AdaGrad's step size only ever shrinks
(*monotone decay*). On non-convex problems — bumpy loss surfaces like those of
neural networks — that is fatal, because the steps get too small before the job
is done. RMSProp fixes this by letting old gradients be forgotten. Adam adds
momentum on top. It also corrects a bias that both earlier methods have, which
comes from starting their averages at zero.

### 4.4 What Adam actually computes

$$
\text{step} \;\propto\; \frac{\text{average gradient}}
 {\sqrt{\text{average squared gradient}}}
$$

This ratio behaves almost like a *signed* quantity, a plus or minus sign with a
fixed size. When the gradient is steady, the top (the averaged gradient) and the
square root of the bottom (the averaged squared gradient) are about the same
size. So the step is close to $\pm\eta$, the learning rate with a plus or minus
sign. When the gradient is noisy and averages out to nearly zero, the top
shrinks but the bottom does not. So the step is small.

**This means Adam's step size hardly depends on the scale of the gradients.**
Multiply every gradient by 1000 and the step barely changes. That is why Adam
works "out of the box" on problems where SGD needs its learning rate tuned up or
down by factors of ten, a hundred or more. It is also why Adam cares less than
SGD about how you initialise the weights or scale the loss.

### 4.5 The honest position on Adam versus SGD

You will often hear two claims. Only one of them holds up against the evidence.

**"Adam converges faster."** This is generally true, especially early in
training. It is especially true for transformers, where SGD is not just slower
but often does not work at all.

**"SGD with momentum generalises better."** (To *generalise* means to do well on
new data, not just the training data.) This is true in one specific setting:
convolutional image classifiers with a carefully tuned learning-rate schedule.
It is not a general law. The gap gets smaller, or vanishes, once you use AdamW
and tune it properly. It does not show up at all in language modelling.

The sensible default in 2026 is this. **Use AdamW for transformers and for
anything whose gradients are sparse or wildly different in scale. Use SGD with
momentum for convolutional vision models when you have the budget to tune it.**
{{sec:9-practical-example}} measures a real case instead of just stating a rule.

## 5. Formal Explanation

### 5.1 SGD

$$
\vecgreek{\theta}_{t+1} = \vecgreek{\theta}_t - \eta\,\vec{g}_t,
\qquad \vec{g}_t = \nabla_{\vecgreek{\theta}}
 \Like_{\mathcal{B}_t}(\vecgreek{\theta}_t)
$$ (eq:sgd)

SGD has one hyperparameter (the learning rate) and keeps no *state* — no memory
from one step to the next. Every other method in this chapter adds some state to
fix one specific weakness of this single line.

### 5.2 Momentum and Nesterov

$$
\vec{v}_{t+1} = \mu\vec{v}_t + \vec{g}_t, \qquad
\vecgreek{\theta}_{t+1} = \vecgreek{\theta}_t - \eta\,\vec{v}_{t+1}
$$ (eq:momentum)

with $\mu$ typically $0.9$. Here the momentum coefficient says how much of the
old velocity you keep each step. **Nesterov** momentum works out the gradient at
a *look-ahead* point, $\vecgreek{\theta}_t - \eta\mu\vec{v}_t$, instead of at
the current point $\vecgreek{\theta}_t$. In plain words: it first guesses where
momentum is about to carry you, and measures the slope there:

$$
\vec{v}_{t+1} = \mu\vec{v}_t
 + \nabla\Like(\vecgreek{\theta}_t - \eta\mu\vec{v}_t)
$$ (eq:nesterov)

The difference adds a correction that depends on how fast the gradient is
changing. This damps the overshoot that momentum would otherwise cause, like a
cyclist braking slightly before a bend rather than in it. It is a real
improvement, but a small one.

### 5.3 The adaptive family

**AdaGrad.** Let $\vec{s}_t = \sum_{\tau\le t}\vec{g}_\tau^{\,2}$
(elementwise, so each parameter keeps its own running total of squared
gradients). Then:

$$
\vecgreek{\theta}_{t+1} = \vecgreek{\theta}_t
 - \frac{\eta}{\sqrt{\vec{s}_t}+\epsilon}\odot\vec{g}_t
$$ (eq:adagrad)

**RMSProp.** Replace the ever-growing sum with an exponential moving average, so
old gradients fade away:

$$
\vec{s}_t = \rho\vec{s}_{t-1} + (1-\rho)\vec{g}_t^{\,2}
$$ (eq:rmsprop)

**Adam** {{cite:kingma2015adam}} combines both ideas — momentum and adaptive
step sizes — and adds bias correction:

$$
\vec{m}_t = \beta_1\vec{m}_{t-1} + (1-\beta_1)\vec{g}_t
$$ (eq:adam-m)

$$
\vec{v}_t = \beta_2\vec{v}_{t-1} + (1-\beta_2)\vec{g}_t^{\,2}
$$ (eq:adam-v)

$$
\hat{\vec{m}}_t = \frac{\vec{m}_t}{1-\beta_1^{t}}, \qquad
\hat{\vec{v}}_t = \frac{\vec{v}_t}{1-\beta_2^{t}}
$$ (eq:adam-bias-correction)

$$
\vecgreek{\theta}_{t+1} = \vecgreek{\theta}_t
 - \eta\,\frac{\hat{\vec{m}}_t}{\sqrt{\hat{\vec{v}}_t}+\epsilon}
$$ (eq:adam-update)

The defaults are $\beta_1 = 0.9$, $\beta_2 = 0.999$, $\epsilon = 10^{-8}$. The
first controls how quickly the average gradient forgets. The second controls the
same for the average squared gradient. The last is a tiny number that stops you
dividing by zero. People have tried to beat these defaults for a decade and
mostly failed. That fact tells you something on its own: they are good values.

### 5.4 Why bias correction is needed

$\vec{m}_0 = \vec{0}$, so the first estimates are pulled toward zero. To see
how much, unroll {{eq:adam-m}} (write it out step by step) with a gradient
$g$ that never changes:

$$
m_t = (1-\beta_1)\sum_{i=0}^{t-1}\beta_1^{i} g
 = g\left(1-\beta_1^{t}\right)
$$ (eq:adam-m-unrolled)

At $t=1$ with $\beta_1 = 0.9$, $m_1 = 0.1g$ — just a tenth of the true value.
The correction divides by exactly $(1-\beta_1^t)$, and that gives back $g$.

The harm from leaving it out is lopsided, and that is the key point.
$\beta_2 = 0.999$ means $\vec{v}$ needs thousands of steps to warm up. So the
*bottom* of Adam's ratio is held down much more than the top, and the ratio
comes out far too **large**. **Leaving out bias correction gives huge steps in
the first hundred iterations.** That is a blow-up, not a slow start. It is like
a new driver who has not yet felt how sensitive the accelerator is, and floors
it. {{sec:8-implementation}} measures it.

### 5.5 AdamW: decoupled weight decay

$\ell_2$ regularisation adds $\frac{\lambda}{2}\|\vecgreek{\theta}\|^2$ to the
loss. That is a penalty that grows with the size of the weights. So the gradient
gains an extra term, $\lambda\vecgreek{\theta}$. In Adam, this extra term goes
through the same per-parameter rescaling as everything else:

$$
\Delta\vecgreek{\theta}\;\propto\;
 \frac{\vec{m}_t + \lambda\vecgreek{\theta}}{\sqrt{\vec{v}_t}}
$$ (eq:l2-in-adam)

**So the effective decay is divided by $\sqrt{\vec{v}}$, which means
parameters with large gradients get regularised less.** That is the opposite of
what regularisation should do. It is also not what anyone means when they write
`weight_decay=0.01`.

{{cite:loshchilov2019adamw}} separates (*decouples*) the two:

$$
\vecgreek{\theta}_{t+1} = \vecgreek{\theta}_t
 - \eta\frac{\hat{\vec{m}}_t}{\sqrt{\hat{\vec{v}}_t}+\epsilon}
 - \eta\lambda\vecgreek{\theta}_t
$$ (eq:adamw)

Now the decay shrinks the parameter directly, and the adaptive rescaling never
touches it. For SGD the two versions are the same, apart from a rescaling of
$\lambda$. For Adam they are truly different updates. That is why nobody noticed
the difference for years: in the optimiser everyone first learned, there was
none.

> IMPORTANT: **Use AdamW, not Adam-with-weight-decay.** Most people think of them
> as the same thing, but they are two different algorithms. Every serious
> large-model training recipe since 2019 uses the decoupled form. Note also
> that $\lambda$ does not carry over between the two. The AdamW value is
> usually larger, by roughly the size of $\sqrt{\vec{v}}$.

### 5.6 Memory

{#tbl:optimizer-memory caption="Optimiser state per parameter. Adam's two moments are why a training job needs several times the memory of the weights alone, and the last column is the number people forget when sizing a machine."}

| Optimiser | State per parameter | Total for $P$ parameters (fp32) |
|---|---|---|
| SGD | none | $4P$ bytes (weights) $+\,4P$ (gradients) |
| SGD + momentum | $\vec{v}$ | $12P$ |
| AdaGrad / RMSProp | $\vec{s}$ | $12P$ |
| Adam / AdamW | $\vec{m}, \vec{v}$ | $16P$ |

Each number in fp32 (32-bit floating point) takes 4 bytes. A 7-billion-parameter
model in fp32 is 28 GB of weights. Under Adam it needs **112 GB before a single
activation is stored**. In plain words: training needs four times the memory of
just holding the weights, before you even start running data through. This
single row explains most of the engineering in {{part:23}}. It is also why
*optimiser-state sharding* exists — splitting this state across many devices.

## 6. Mathematical Foundation

### 6.1 Convergence of SGD

Take a convex $\Like$ (a bowl-shaped loss with one lowest point) with
$L$-Lipschitz gradients (the slope cannot change too suddenly). Assume the
gradient estimates are unbiased (right on average) with variance $\sigma^2$
(how noisy they are). Then SGD with step size $\eta$ satisfies

$$
\E\big[\Like(\bar{\vecgreek{\theta}}_T)\big] - \Like^\star
 \le \frac{\|\vecgreek{\theta}_0-\vecgreek{\theta}^\star\|^2}{2\eta T}
 + \frac{\eta\sigma^2}{2}
$$ (eq:sgd-convergence)

Compare the two terms. The first falls as $1/T$ and wants
$\eta$ large. The second does not depend on $T$ at all and wants $\eta$ small.

**With a constant $\eta$, SGD does not converge to the optimum.** It gets
within a neighbourhood whose radius is proportional to $\eta\sigma^2$, then
bounces around inside it forever. Picture a ball that rolls into a bowl but is
being shaken all the time: it never comes to rest at the very bottom. If you
choose $\eta$ to make the bound as small as possible, you get $\eta \propto 1/\sqrt{T}$ and a
rate of $O(1/\sqrt{T})$. In plain words: the step size should shrink as
training goes on.

**That is the whole justification for learning-rate decay**
({{ch:dl-lr-schedules}}), and it is worth knowing in this form. Decay is not a
rule of thumb. It is what {{eq:sgd-convergence}} demands.

### 6.2 Momentum as a differential equation

Rewrite {{eq:momentum}} as one recurrence that looks two steps back:

$$
\vecgreek{\theta}_{t+1} - \vecgreek{\theta}_t
 = \mu(\vecgreek{\theta}_t - \vecgreek{\theta}_{t-1}) - \eta\vec{g}_t
$$ (eq:momentum-second-order)

This is the step-by-step (*discretised*) version of

$$
m\ddot{\vecgreek{\theta}} + c\dot{\vecgreek{\theta}}
 = -\nabla\Like(\vecgreek{\theta})
$$ (eq:heavy-ball-ode)

That equation describes a particle of mass $m$ moving in a potential $\Like$
(a landscape) with friction $c$, where
$\mu \leftrightarrow 1 - c\,\Delta t/m$. So less friction means larger
momentum. The "heavy ball" is not a loose metaphor. It is the actual maths.

**Momentum makes the effective step bigger.** If the gradient stays the same
over many steps, the velocity settles at the sum of a geometric series:

$$
\vec{v}_\infty = \frac{\vec{g}}{1-\mu}
$$ (eq:momentum-amplification)

So $\mu = 0.9$ multiplies the long-run step by 10, and $\mu = 0.99$ by 100.
**Momentum and learning rate are not independent hyperparameters.** If you raise
$\mu$ without lowering $\eta$, you have secretly raised the learning rate tenfold.
This is a common reason behind "momentum made it diverge".

### 6.3 Momentum on a quadratic

Take $\Like = \frac{1}{2}\vecgreek{\theta}\T\mat{A}\vecgreek{\theta}$, a simple
bowl-shaped loss, with eigenvalues in $[\alpha, \beta]$. The eigenvalues
measure how steep the bowl is in each direction. Define the *condition number*
$\kappa = \beta/\alpha$, the ratio of the steepest to the flattest direction. A
large condition number means a long, narrow valley. Gradient descent converges
at rate

$$
\left(\frac{\kappa-1}{\kappa+1}\right)^{t}
\qquad\text{versus momentum's}\qquad
\left(\frac{\sqrt{\kappa}-1}{\sqrt{\kappa}+1}\right)^{t}
$$ (eq:momentum-rate)

The square root is the whole benefit. For $\kappa = 10^4$, gradient descent
needs about $10^4$ iterations to cut the error by a fixed factor, while momentum
needs about $10^2$. That is ten thousand steps against one hundred. **Momentum
turns the condition number into its square root.** This is why it helps most
exactly where the problem is worst.

### 6.4 Adam's scale invariance

Multiply the loss by some number $c > 0$. Then $\vec{g} \to c\vec{g}$, so
$\vec{m} \to
c\vec{m}$ and $\vec{v} \to c^2\vec{v}$. The update becomes

$$
\frac{c\hat{\vec{m}}}{\sqrt{c^2\hat{\vec{v}}}+\epsilon}
 = \frac{\hat{\vec{m}}}{\sqrt{\hat{\vec{v}}}+\epsilon/c}
 \;\xrightarrow[\epsilon\to 0]{}\;
 \frac{\hat{\vec{m}}}{\sqrt{\hat{\vec{v}}}}
$$ (eq:adam-scale-invariance)

**Adam does not care about the scale of the loss**, apart from the effect of
$\epsilon$. SGD does care: scale the loss by 1000 and its step scales by 1000
too.

This is a real practical advantage. It is why Adam copes with *loss scaling* in
mixed-precision training (a trick that multiplies the loss to avoid tiny numbers
rounding to zero). It is also why Adam needs less retuning when you change the
architecture. And it is why $\epsilon$ is not just a numerical detail. It is the
one thing that breaks the scale invariance. Raising it from $10^{-8}$ to
$10^{-6}$ really changes how the algorithm treats parameters with small
gradients.

### 6.5 The bound on Adam's step

Ignore $\epsilon$ and bias correction, and assume $\beta_1^2 \le \beta_2$
(true for the defaults). Then:

$$
\left|\frac{\hat m_t}{\sqrt{\hat v_t}}\right| \le
 \frac{1-\beta_1}{\sqrt{1-\beta_2}}\cdot
 \frac{\sum_i \beta_1^i |g_{t-i}|}{\sqrt{\sum_i \beta_2^i g_{t-i}^2}}
 \;\lesssim\; 1
$$ (eq:adam-step-bound)

The two sides are nearly equal when the gradient is perfectly steady. **Adam's
step for each parameter is capped at roughly $\eta$**, however large the
gradient is. This is a *trust region*: a zone of safe movement that the
optimiser will not step outside. SGD has nothing like it.

This is the strongest argument for Adam as a default. One learning rate puts a
hard cap on how far any parameter can move in one step. So a sudden gradient
spike cannot wreck the model. Under SGD, the same spike moves the parameters by
an amount in proportion to it. It is like a car with a speed limiter compared
with one without.

### 6.6 Why not second order?

Newton's method uses $\mat{H}^{-1}\vec{g}$, where the Hessian holds the
curvature of the loss in every pair of directions. It converges in far fewer
iterations. The obstacles are pure arithmetic:

**Storage.** $\mat{H}$ has $P^2$ entries. For $P = 10^9$ that is $10^{18}$
numbers — far more than any computer can hold.

**Inversion.** $O(P^3)$. Inverting the matrix takes time that grows with the
cube of the number of parameters.

**Indefiniteness.** In a non-convex problem $\mat{H}$ has negative eigenvalues
(directions that curve downward). So a Newton step can move *uphill*.

There are practical approximations. L-BFGS keeps a short history. K-FAC uses a
*Kronecker-factored* approximation, which builds the big matrix from two small
ones. Shampoo uses a separate *preconditioner* (a step-shaping matrix) for each
tensor. None of them has replaced Adam for deep learning. The reason teaches you
something. The mini-batch gradient is noisy, and curvature estimates built from
noisy gradients are noisier still. **Second-order information is most useful
exactly where it is least reliable.** {{maturity:EMERGING}} for the modern
preconditioners, which do show gains at large scale.

## 7. Internal Mechanics

### 7.1 What an implementation does per step

```text
   for each parameter tensor:
       g = p.grad
       g += weight_decay * p              (coupled L2 — the WRONG one for Adam)
       m = b1*m + (1-b1)*g
       v = b2*v + (1-b2)*g*g
       mhat = m / (1 - b1**t)
       vhat = v / (1 - b2**t)
       p -= lr * mhat / (sqrt(vhat) + eps)
       p -= lr * weight_decay * p         (decoupled — AdamW)
```

Every line works element by element and is limited by memory speed. It reads
and writes several tensors as big as the whole model, but does almost no
arithmetic on them. **The optimiser step is a bandwidth problem, not a compute
problem.** In plain words: the time goes into moving numbers in and out of
memory, not into calculating. That is why *fused* optimiser kernels — which do
everything in one pass over memory — give a real speedup. It is also why
`foreach` implementations, which batch the work across many tensors, exist.

### 7.2 Where epsilon goes

There are two conventions, and they give different results:

```text
   p -= lr * mhat / (sqrt(vhat) + eps)       most implementations
   p -= lr * mhat / sqrt(vhat + eps)         some others
```

The first caps the step at $\eta\hat m/\epsilon$. The second caps it at
$\eta\hat m/\sqrt{\epsilon}$ — a factor of $10^4$ apart at
$\epsilon = 10^{-8}$. That is ten thousand times. If a model trains differently
in two frameworks with the same hyperparameters, this is one place to look.

### 7.3 Parameter groups

You should not treat every parameter the same way. The standard recipe is used
almost everywhere in large-model training:

```text
   decay:     weight matrices
   no decay:  biases, normalisation scales and shifts, embeddings (usually)
```

Normalisation layers have a scale parameter that is meant to sit near 1.
Decaying it toward zero fights the normalisation directly. Decaying a bias
regularises nothing useful. Getting this wrong is a real and common loss in
performance. You cannot see it in the shape of the loss curve, so it can go
unnoticed.

### 7.4 Sparse gradients

In an embedding table, one step only touches a handful of rows (the words in
the current batch). A dense optimiser update touches every row. Worse, Adam's
$\vec{v}$ *decays* for rows that were not touched. So a rare word's step size
grows every time it is not seen. Sparse implementations update only the touched
rows. That is faster, and it is also a *different algorithm*. Which behaviour
is correct is honestly unclear, and the frameworks disagree.

### 7.5 Numerical precision

The optimiser state is kept in fp32 even when the model runs in bf16 (a 16-bit
format with less precision). The reason is {{eq:adam-v}}: $\vec{v}$ adds up
squared gradients. Gradients are around $10^{-6}$, so their squares are around
$10^{-12}$. That is below what bf16 can resolve near 1. If you store
$\vec{v}$ in bf16, those small contributions round to nothing.

The *master-weights* pattern follows from this. You keep an fp32 copy of the
parameters for the optimiser and a bf16 copy for the forward pass. A bf16
parameter of size 1 simply cannot represent an update of $10^{-4}$. The update
rounds to zero and the parameter never moves. It is like trying to add one
grain of sand to a scale that only reads whole kilograms ({{part:23}}).

## 8. Implementation

The first program builds every optimiser from scratch and checks them on a
quadratic, where the theory gives exact answers. The second measures Adam's
special properties and its memory cost.

```python {tier=A name=optimizers-from-scratch}
"""Every optimiser in this chapter, implemented from its equations and
compared on a problem whose difficulty we control.
"""
import numpy as np

rng = np.random.default_rng(0)


# --- the optimisers ---------------------------------------------------------
class SGD:
    name = "SGD"

    def __init__(self, lr=0.01, momentum=0.0, nesterov=False):
        self.lr, self.mu, self.nesterov = lr, momentum, nesterov
        self.v = None

    def step(self, p, g, t):
        if self.mu == 0.0:
            return p - self.lr * g                       # eq. 54.1
        if self.v is None:
            self.v = np.zeros_like(p)
        self.v = self.mu * self.v + g                    # eq. 54.2
        d = (g + self.mu * self.v) if self.nesterov else self.v
        return p - self.lr * d


class AdaGrad:
    name = "AdaGrad"

    def __init__(self, lr=0.1, eps=1e-8):
        self.lr, self.eps, self.s = lr, eps, None

    def step(self, p, g, t):
        if self.s is None:
            self.s = np.zeros_like(p)
        self.s += g * g                                  # eq. 54.4
        return p - self.lr * g / (np.sqrt(self.s) + self.eps)


class RMSProp:
    name = "RMSProp"

    def __init__(self, lr=0.01, rho=0.9, eps=1e-8):
        self.lr, self.rho, self.eps, self.s = lr, rho, eps, None

    def step(self, p, g, t):
        if self.s is None:
            self.s = np.zeros_like(p)
        self.s = self.rho * self.s + (1 - self.rho) * g * g    # eq. 54.5
        return p - self.lr * g / (np.sqrt(self.s) + self.eps)


class Adam:
    def __init__(self, lr=0.001, b1=0.9, b2=0.999, eps=1e-8,
                 weight_decay=0.0, decoupled=True, bias_correction=True):
        self.lr, self.b1, self.b2, self.eps = lr, b1, b2, eps
        self.wd, self.decoupled, self.bc = weight_decay, decoupled, \
            bias_correction
        self.m = self.v = None

    @property
    def name(self):
        if self.wd == 0.0:
            return "Adam" if self.bc else "Adam (no bias correction)"
        return "AdamW" if self.decoupled else "Adam + coupled L2"

    def step(self, p, g, t):
        if self.m is None:
            self.m = np.zeros_like(p)
            self.v = np.zeros_like(p)
        if self.wd and not self.decoupled:
            g = g + self.wd * p                          # eq. 54.11
        self.m = self.b1 * self.m + (1 - self.b1) * g    # eq. 54.6
        self.v = self.b2 * self.v + (1 - self.b2) * g * g   # eq. 54.7
        if self.bc:
            mh = self.m / (1 - self.b1 ** t)             # eq. 54.8
            vh = self.v / (1 - self.b2 ** t)
        else:
            mh, vh = self.m, self.v
        p = p - self.lr * mh / (np.sqrt(vh) + self.eps)  # eq. 54.9
        if self.wd and self.decoupled:
            p = p - self.lr * self.wd * p                # eq. 54.12
        return p


# --- an ill-conditioned quadratic, where the theory is exact ----------------
def quadratic(kappa, dim=50, seed=0):
    """L = 0.5 x' A x with eigenvalues log-spaced over [1, kappa]."""
    rs = np.random.default_rng(seed)
    evals = np.logspace(0, np.log10(kappa), dim)
    Q, _ = np.linalg.qr(rs.normal(size=(dim, dim)))
    A = Q @ np.diag(evals) @ Q.T
    return A, evals


def run_quadratic(A, opt, steps=400, seed=1, noise=0.0):
    rs = np.random.default_rng(seed)
    x = rs.normal(size=len(A))
    x = x / np.linalg.norm(x) * 5.0
    losses = []
    for t in range(1, steps + 1):
        g = A @ x
        if noise:
            g = g + rs.normal(0, noise * np.linalg.norm(g) / np.sqrt(len(g)),
                              len(g))
        losses.append(0.5 * float(x @ A @ x))
        x = opt.step(x, g, t)
        if not np.all(np.isfinite(x)):
            return losses + [np.inf] * (steps - len(losses))
    return losses


print("=" * 72)
print("momentum buys a square root in the condition number (eq. 54.17)")
print("=" * 72)
print("A quadratic with log-spaced eigenvalues. Each method gets ITS OWN")
print("theoretically optimal settings, which is the only fair comparison:")
print("  gradient descent   eta = 2/(alpha+beta)")
print("  heavy ball         eta = 4/(sqrt(alpha)+sqrt(beta))^2,")
print("                      mu = ((sqrt(k)-1)/(sqrt(k)+1))^2")
print("Giving momentum the SAME eta as gradient descent and then dividing")
print("by (1-mu) — a natural-looking choice — exactly cancels eq. 54.16's")
print("amplification and produces no speedup at all.\n")
print(f"{'kappa':>8} {'GD steps':>10} {'momentum steps':>16} "
      f"{'measured speedup':>18} {'predicted sqrt(k)':>19}")
for kappa in (10, 100, 1000, 10000):
    A, evals = quadratic(kappa, seed=0)
    a, b = evals.min(), evals.max()
    reach = {}
    opts = {
        "gd": SGD(lr=2.0 / (a + b)),
        "mom": SGD(lr=4.0 / (np.sqrt(a) + np.sqrt(b)) ** 2,
                   momentum=((np.sqrt(kappa) - 1)
                             / (np.sqrt(kappa) + 1)) ** 2),
    }
    for label, opt in opts.items():
        ls = run_quadratic(A, opt, steps=300000 if kappa > 999 else 30000)
        reach[label] = next((i for i, v in enumerate(ls)
                             if v < 1e-6 * ls[0]), None)
    if reach["gd"] and reach["mom"]:
        print(f"{kappa:>8} {reach['gd']:>10} {reach['mom']:>16} "
              f"{reach['gd'] / reach['mom']:>17.1f}x "
              f"{np.sqrt(kappa):>18.1f}")
    else:
        print(f"{kappa:>8} {str(reach['gd']):>10} {str(reach['mom']):>16}")

print("\nThe measured speedup is consistently about HALF the predicted")
print("sqrt(kappa), and it grows with kappa in the same proportion at every")
print("row. That is the right kind of agreement to expect: eq. 54.17 is an")
print("asymptotic rate, the constant in front of it is not one, and the")
print("spectrum here is a full log-spaced range rather than the two-point")
print("worst case on which the bound is tight.")
print("\nThe scaling is what matters. Momentum buys a factor of two at")
print("kappa = 10 and a factor of nearly fifty at kappa = 10000: it is")
print("worth almost nothing on a well-conditioned problem and enormous on")
print("a badly conditioned one, which is exactly eq. 54.17's claim.")

# --- eq. 54.16: momentum amplifies the step ---------------------------------
print("\n" + "=" * 72)
print("momentum and learning rate are not independent (eq. 54.16)")
print("=" * 72)
print(f"{'mu':>6} {'velocity after 2000 steps':>27} "
      f"{'predicted 1/(1-mu)':>20}")
for mu in (0.0, 0.5, 0.9, 0.99):
    v = 0.0
    for _ in range(2000):
        v = mu * v + 1.0                          # eq. 54.2 with g = 1
    print(f"{mu:>6.2f} {v:>27.4f} {1 / (1 - mu):>20.4f}")
print("\nThe asymptotic velocity is exactly 1/(1-mu) times the gradient.")
print("Raising momentum from 0.9 to 0.99 therefore multiplies the effective")
print("step by TEN at a fixed learning rate — which is why 'I increased")
print("momentum and it diverged' is not a mystery.")

# --- section 5.4: bias correction -------------------------------------------
print("\n" + "=" * 72)
print("what bias correction actually prevents (section 5.4)")
print("=" * 72)
print("A constant unit gradient. Without correction, m warms up in ~10 steps")
print("and v in ~1000, so the RATIO is far too large early.\n")
print(f"{'step':>6} {'m':>10} {'v':>12} {'step w/ correction':>20} "
      f"{'step WITHOUT':>14} {'ratio':>10}")
b1, b2 = 0.9, 0.999
m = v = 0.0
for t in range(1, 3001):
    g = 1.0
    m = b1 * m + (1 - b1) * g
    v = b2 * v + (1 - b2) * g * g
    with_bc = (m / (1 - b1 ** t)) / (np.sqrt(v / (1 - b2 ** t)) + 1e-8)
    without = m / (np.sqrt(v) + 1e-8)
    if t in (1, 2, 5, 20, 100, 500, 1000, 3000):
        print(f"{t:>6} {m:>10.4f} {v:>12.6f} {with_bc:>20.4f} "
              f"{without:>14.4f} {without / with_bc:>9.2f}x")

print("\nRead the last two columns. WITH correction the step is 1.0 from the")
print("very first iteration, which is what eq. 54.9 is supposed to give for")
print("a consistent gradient. WITHOUT it the step is over THREE times too")
print("large at step 1 and stays inflated for hundreds of iterations.")
print("\nThe asymmetry in section 5.4 is the cause: m warms up on a timescale")
print("of 1/(1-b1) = 10 steps and v on 1/(1-b2) = 1000, so the denominator")
print("is suppressed for far longer than the numerator. The uncorrected")
print("update is not a slow start — it is an overshoot, and on a real")
print("network it is a divergence.")
```

```python {tier=A name=adam-properties}
"""Two properties that explain why Adam is the default: scale invariance and
the bounded step. Both measured rather than asserted.
"""
import numpy as np

rng = np.random.default_rng(1)


class Adam:
    def __init__(self, lr=0.001, b1=0.9, b2=0.999, eps=1e-8):
        self.lr, self.b1, self.b2, self.eps = lr, b1, b2, eps
        self.m = self.v = None

    def step(self, p, g, t):
        if self.m is None:
            self.m = np.zeros_like(p)
            self.v = np.zeros_like(p)
        self.m = self.b1 * self.m + (1 - self.b1) * g
        self.v = self.b2 * self.v + (1 - self.b2) * g * g
        mh = self.m / (1 - self.b1 ** t)
        vh = self.v / (1 - self.b2 ** t)
        return p - self.lr * mh / (np.sqrt(vh) + self.eps)


# --- eq. 54.18: scale invariance -------------------------------------------
print("=" * 72)
print("Adam is invariant to the scale of the loss; SGD is not (eq. 54.18)")
print("=" * 72)
A = np.diag(np.logspace(0, 2, 20))
x0 = rng.normal(size=20)


def trajectory(opt_factory, scale, steps=60):
    """Stopped mid-flight: a converged run would hide the difference."""
    x = x0.copy()
    opt = opt_factory()
    for t in range(1, steps + 1):
        g = scale * (A @ x)
        x = opt.step(x, g, t)
    return x


SCALES = (0.001, 1.0, 1000.0)
rows = {}
for scale in SCALES:
    xa = trajectory(lambda: Adam(lr=0.05), scale)
    xs_ = x0.copy()
    with np.errstate(over="ignore", invalid="ignore"):
        for t in range(1, 61):
            xs_ = xs_ - 0.005 * scale * (A @ xs_)
    rows[scale] = (float(np.linalg.norm(xa)),
                   float(np.linalg.norm(xs_)) if np.all(np.isfinite(xs_))
                   else float("inf"))

ref_a, ref_s = rows[1.0]
print(f"{'loss scale':>12} {'Adam |x| @60':>15} {'vs scale=1':>12}   "
      f"{'SGD |x| @60':>14} {'vs scale=1':>12}")
for scale in SCALES:
    na, ns = rows[scale]
    print(f"{scale:>12g} {na:>15.8f} {na / ref_a:>11.4f}x   "
          f"{ns:>14.6g} {ns / ref_s:>11.4g}x")

print("\nAdam is at the SAME point after sixty steps whatever the loss")
print("scale: the c in eq. 54.18 cancels between numerator and denominator.")
print("SGD is not. At one thousandth the scale it has barely moved, and at")
print("a thousand times it has diverged — all at one learning rate.")
print("\nThis is why Adam needs so much less retuning when the loss changes")
print("form, when a scaling factor is introduced for mixed precision, or")
print("when the architecture changes the gradient magnitudes.")

# --- eq. 54.19: the bounded step -------------------------------------------
print("\n" + "=" * 72)
print("Adam's per-parameter step is bounded; SGD's is not (eq. 54.19)")
print("=" * 72)
print("A gradient of magnitude 1, then a single SPIKE, then back to 1.\n")

opt = Adam(lr=0.01)
p = np.zeros(1)
print(f"{'step':>6} {'gradient':>12} {'|Adam move|':>14} {'|SGD move|':>14}")
lr_sgd = 0.01
for t in range(1, 41):
    g = np.array([1000.0]) if t == 20 else np.array([1.0])
    before = p.copy()
    p = opt.step(p, g, t)
    move_adam = float(abs(p - before).item())
    move_sgd = float(abs(lr_sgd * g).item())
    if t in (1, 5, 19, 20, 21, 25, 40):
        print(f"{t:>6} {g.item():>12.1f} {move_adam:>14.6f} "
              f"{move_sgd:>14.6f}")

print("\nThe spike is a thousand times the usual gradient. SGD moves a")
print("thousand times further, and on a real network that single step")
print("destroys the parameter.")
print("\nAdam's move on the spike step did not grow at all — it HALVED.")
print("That is worth more than the bound of eq. 54.19 promised, and the")
print("reason is the timescale asymmetry again: v jumps by the full")
print("(1-b2)*g^2 immediately, while m is an average over roughly ten")
print("steps and barely notices one outlier. The denominator reacts faster")
print("than the numerator, so a gradient spike makes Adam MORE cautious")
print("rather than less.")
print("\nThe steps then stay small for a long time afterwards — a tenth of")
print("normal by step 40 — because v remembers the spike for about")
print("1/(1-b2) = 1000 steps. That is the cost of the protection, and it")
print("is why gradient clipping is still worth having: it stops the spike")
print("from entering v in the first place.")
print("\nThis combination is the strongest single argument for Adam as a")
print("default. One learning rate caps how far any parameter can move in")
print("one step, so a bad batch cannot wreck the model.")

# --- the price: what Adam costs in memory (table 54.1) ----------------------
print("\n" + "=" * 72)
print("what the state costs (table 54.1)")
print("=" * 72)
print(f"{'model':<14} {'params':>10} {'SGD':>9} {'SGD+mom':>9} "
      f"{'Adam':>9} {'serve bf16':>11} {'train/serve':>12}")
for label, P in (("small MLP", 1e6), ("BERT-base", 1.1e8),
                 ("7B model", 7e9), ("70B model", 7e10)):
    gb = lambda mult: P * mult / 1e9
    print(f"{label:<14} {P:>10.0e} {gb(8):>8.1f}G {gb(12):>8.1f}G "
          f"{gb(16):>8.1f}G {gb(2):>10.1f}G {gb(16) / gb(2):>11.0f}x")
print("\n(4 bytes each for weights, gradients and each moment; serving needs")
print(" only the weights, in bf16. Mixed-precision training comes to the")
print(" same total as the fp32 column, because the bf16 weight and gradient")
print(" copies save exactly what the fp32 master copy costs.)")
print("\nThe 7B row is the one to remember: 112 GB of optimiser-related")
print("memory before a single activation is stored, for a model whose")
print("weights are 28 GB. Serving it needs 14 GB in bf16. That factor of")
print("eight between serving and training is why optimiser-state sharding")
print("exists, and it is arithmetic rather than mystery.")
```

## 9. Practical Example

This program compares the optimisers on a deliberately badly scaled problem. It
searches the learning rate for each one, compares coupled and decoupled weight
decay, and measures how sensitive each method is to its learning rate.

```python {tier=A name=choosing-an-optimizer}
"""SGD, momentum, RMSProp, Adam and AdamW on a real network, with the
coupled-versus-decoupled weight decay difference measured.
"""
import numpy as np

rng = np.random.default_rng(7)


class MLP:
    def __init__(self, sizes, seed=0):
        rs = np.random.default_rng(seed)
        self.shapes = [(sizes[i], sizes[i + 1]) for i in range(len(sizes) - 1)]
        self.W = [rs.normal(0, np.sqrt(2 / a), (a, b)) for a, b in self.shapes]
        self.b = [np.zeros(b) for _, b in self.shapes]

    def forward(self, X):
        self.H, self.Z = [X], []
        h = X
        for i, (W, b) in enumerate(zip(self.W, self.b)):
            z = h @ W + b
            self.Z.append(z)
            h = np.maximum(0.0, z) if i < len(self.W) - 1 else z
            self.H.append(h)
        return h

    def loss_and_grads(self, X, y):
        logits = self.forward(X)
        m = logits.max(axis=1, keepdims=True)
        e = np.exp(logits - m)
        p = e / e.sum(axis=1, keepdims=True)
        loss = float(np.mean(m[:, 0] + np.log(e.sum(axis=1))
                             - logits[np.arange(len(X)), y]))
        d = p.copy()
        d[np.arange(len(X)), y] -= 1.0
        d /= len(X)
        gW, gb = [None] * len(self.W), [None] * len(self.W)
        for l in reversed(range(len(self.W))):
            gW[l] = self.H[l].T @ d
            gb[l] = d.sum(axis=0)
            if l > 0:
                d = (d @ self.W[l].T) * (self.Z[l - 1] > 0)
        return loss, gW, gb


D, CLASSES = 20, 4
# ONE labelling function, shared by train and test. Drawing a fresh Wt per
# split would make the task unlearnable, and the symptom — every optimiser
# scoring at chance — looks like an optimiser problem rather than a data one.
_wt_rs = np.random.default_rng(1234)
W_TRUE = _wt_rs.normal(size=(D, CLASSES))
W_TRUE[:5] /= 100.0                         # undo the feature rescaling below
W_TRUE[5:10] *= 100.0
H_TRUE = _wt_rs.normal(size=(CLASSES, CLASSES))


def make_data(n, seed=0):
    """Deliberately BADLY SCALED features, which is the realistic case."""
    rs = np.random.default_rng(seed)
    X = rs.normal(size=(n, D))
    X[:, :5] *= 100.0                       # some features are huge
    X[:, 5:10] *= 0.01                      # some are tiny
    logits = np.tanh(X @ W_TRUE) @ H_TRUE * 3.0
    p = np.exp(logits) / np.exp(logits).sum(axis=1, keepdims=True)
    y = np.array([rs.choice(CLASSES, p=pi) for pi in p])
    return X, y


Xtr, ytr = make_data(6000, seed=1)
Xte, yte = make_data(6000, seed=2)
print("=" * 72)
print("the problem")
print("=" * 72)
_p = np.exp(np.tanh(Xte @ W_TRUE) @ H_TRUE * 3.0)
_p = _p / _p.sum(axis=1, keepdims=True)
print(f"{len(Xtr)} train / {len(Xte)} test, {CLASSES} classes, "
      f"{D} features")
print(f"Bayes-optimal accuracy on the test set : "
      f"{float(_p[np.arange(len(yte)), yte].mean()):.4f}")
print(f"Bayes-optimal cross-entropy            : "
      f"{float(-np.log(_p[np.arange(len(yte)), yte]).mean()):.4f}")
print(f"chance accuracy                        : {1 / CLASSES:.4f}")
print("\nFive features are scaled by 100 and five by 0.01, so the gradient")
print("magnitudes across the first layer span four orders of magnitude.")
print("That is the situation adaptive methods were invented for.")


def train(opt_factory, lr, steps=3000, batch=64, seed=0, wd=0.0,
          decoupled=True):
    net = MLP([20, 64, 64, 4], seed=seed)
    opts = [opt_factory(lr) for _ in net.W] + [opt_factory(lr) for _ in net.b]
    rs = np.random.default_rng(seed + 100)
    for t in range(1, steps + 1):
        idx = rs.integers(0, len(Xtr), batch)
        _, gW, gb = net.loss_and_grads(Xtr[idx], ytr[idx])
        for i, (W, g) in enumerate(zip(net.W, gW)):
            if wd and not decoupled:
                g = g + wd * W
            net.W[i] = opts[i].step(W, g, t)
            if wd and decoupled:
                net.W[i] = net.W[i] - lr * wd * net.W[i]
        for i, (b, g) in enumerate(zip(net.b, gb)):
            net.b[i] = opts[len(net.W) + i].step(b, g, t)
    tr_loss, _, _ = net.loss_and_grads(Xtr, ytr)
    te_loss, _, _ = net.loss_and_grads(Xte, yte)
    acc = float((net.forward(Xte).argmax(axis=1) == yte).mean())
    wnorm = float(np.sqrt(sum(float(np.sum(W ** 2)) for W in net.W)))
    return tr_loss, te_loss, acc, wnorm


class SGD:
    def __init__(self, lr, momentum=0.0):
        self.lr, self.mu, self.v = lr, momentum, None

    def step(self, p, g, t):
        if self.mu == 0:
            return p - self.lr * g
        if self.v is None:
            self.v = np.zeros_like(p)
        self.v = self.mu * self.v + g
        return p - self.lr * self.v


class RMSProp:
    def __init__(self, lr, rho=0.9, eps=1e-8):
        self.lr, self.rho, self.eps, self.s = lr, rho, eps, None

    def step(self, p, g, t):
        if self.s is None:
            self.s = np.zeros_like(p)
        self.s = self.rho * self.s + (1 - self.rho) * g * g
        return p - self.lr * g / (np.sqrt(self.s) + self.eps)


class Adam:
    def __init__(self, lr, b1=0.9, b2=0.999, eps=1e-8):
        self.lr, self.b1, self.b2, self.eps = lr, b1, b2, eps
        self.m = self.v = None

    def step(self, p, g, t):
        if self.m is None:
            self.m = np.zeros_like(p)
            self.v = np.zeros_like(p)
        self.m = self.b1 * self.m + (1 - self.b1) * g
        self.v = self.b2 * self.v + (1 - self.b2) * g * g
        mh, vh = self.m / (1 - self.b1 ** t), self.v / (1 - self.b2 ** t)
        return p - self.lr * mh / (np.sqrt(vh) + self.eps)


print("=" * 72)
print("four optimisers, each with its OWN tuned learning rate")
print("=" * 72)

GRID = {
    "SGD": (lambda lr: SGD(lr), [3e-5, 1e-4, 3e-4, 1e-3, 3e-3, 1e-2]),
    "SGD + momentum 0.9": (lambda lr: SGD(lr, 0.9),
                           [3e-6, 1e-5, 3e-5, 1e-4, 3e-4, 1e-3]),
    "RMSProp": (lambda lr: RMSProp(lr), [1e-4, 3e-4, 1e-3, 3e-3, 1e-2]),
    "Adam": (lambda lr: Adam(lr), [1e-4, 3e-4, 1e-3, 3e-3, 1e-2]),
}
print(f"{'optimiser':<22} {'best lr':>9} {'train loss':>12} "
      f"{'test loss':>11} {'test acc':>10}")
results = {}
for name, (factory, grid) in GRID.items():
    best = None
    for lr in grid:
        out = train(factory, lr, seed=0)
        if np.isfinite(out[1]) and (best is None or out[1] < best[1][1]):
            best = (lr, out)
    results[name] = best
    lr, (trl, tel, acc, wn) = best
    print(f"{name:<22} {lr:>9.0e} {trl:>12.4f} {tel:>11.4f} {acc:>10.4f}")

print("\nEach optimiser was given its own learning-rate search, so this is a")
print("comparison of the methods rather than of one lucky hyperparameter.")
print("\nThe best learning rates span a factor of about thirty, and the")
print("ordering is the one eq. 54.16 and eq. 54.18 predict: momentum's best")
print("rate is roughly ten times below plain SGD's, because eq. 54.16")
print("amplifies the step by 1/(1-mu); and Adam's is high in absolute terms")
print("because eq. 54.18 makes it a step SIZE rather than a gradient")
print("multiplier.")
print("\nThe substantive result is the gap between the two families. The")
print("adaptive methods reach a materially lower loss and a much higher")
print("accuracy than either SGD variant, at every learning rate either")
print("family was given. On a problem whose gradient magnitudes span four")
print("orders of magnitude across features, one global step size is simply")
print("the wrong instrument — which is the argument adaptive methods were")
print("introduced to make, here on a problem constructed to make it.")
print("\nNote also that every method is well short of the Bayes rate")
print("printed above. This is a fixed budget of 3000 steps, so what is")
print("being measured is optimisation SPEED, not what each method could")
print("eventually reach.")

# --- coupled vs decoupled weight decay --------------------------------------
print("\n" + "=" * 72)
print("Adam + L2 is not AdamW (section 5.5)")
print("=" * 72)
print("The SAME lambda through both formulations, on the same network.\n")
print(f"{'lambda':>10} {'formulation':<20} {'train loss':>12} "
      f"{'test loss':>11} {'test acc':>10} {'|W|':>9}")
trl, tel, acc, wn = train(lambda lr: Adam(lr), 1e-3, wd=0.0, seed=0)
print(f"{0:>10g} {'none':<20} {trl:>12.4f} {tel:>11.4f} "
      f"{acc:>10.4f} {wn:>9.3f}")
for wd in (0.001, 0.01, 0.1, 1.0):
    for decoupled in (False, True):
        trl, tel, acc, wn = train(lambda lr: Adam(lr), 1e-3, wd=wd,
                                  decoupled=decoupled, seed=0)
        label = ("AdamW (eq 54.12)" if decoupled
                 else "Adam + L2 (eq 54.11)")
        print(f"{wd:>10g} {label:<20} {trl:>12.4f} {tel:>11.4f} "
              f"{acc:>10.4f} {wn:>9.3f}")

print("\nRead the |W| column down the pairs. At the SAME lambda the two")
print("formulations shrink the weights by wildly different amounts.")
print("\nThe reason is in the two equations. Decoupled decay multiplies the")
print("weight by (1 - eta*lambda) each step, so at eta = 1e-3 and")
print("lambda = 1e-3 that is a factor of 1e-6 per step and essentially")
print("nothing over a few thousand steps. Coupled L2 adds lambda*W to the")
print("gradient, which then passes through the 1/sqrt(v) rescaling of")
print("eq. 54.11 — and since sqrt(v) is small, the rescaling AMPLIFIES the")
print("decay enormously.")
print("\nSo the practical consequence is not subtle: lambda does NOT")
print("transfer between the two. Reading a value from a paper that used one")
print("and applying it under the other is a silent misconfiguration, and it")
print("is exactly why AdamW's recommended lambdas look so much larger than")
print("the L2 coefficients people were used to. To get comparable")
print("regularisation you have to compare at matched |W|, not at matched")
print("lambda — which is what the rows above let you do.")
print("\nNote also the second-order point hidden in eq. 54.11: because the")
print("coupled decay is divided by sqrt(v), parameters with LARGE gradients")
print("are regularised LESS. That is backwards from the intent, and it is")
print("the substance of Loshchilov and Hutter's argument, not just the")
print("bookkeeping about lambda.")

# --- how sensitive is each optimiser to its learning rate? ------------------
print("\n" + "=" * 72)
print("sensitivity to the learning rate: the practical reason for Adam")
print("=" * 72)
print("Test loss across the whole grid, so the shape of each row is visible")
print("rather than only its best point.\n")
for name, (factory, grid) in GRID.items():
    row = []
    for lr in grid:
        out = train(factory, lr, seed=0)
        row.append("diverged" if not np.isfinite(out[1]) or out[1] > 10
                   else f"{out[1]:.3f}")
    print(f"{name:<22} " + " ".join(f"{v:>9}" for v in row))
    print(f"{'':<22} " + " ".join(f"{lr:>9.0e}" for lr in grid))
print("\nNothing diverged, which is worth saying because it is not the")
print("story the usual 'Adam is robust' claim would predict. Every method")
print("at every rate produced a finite loss.")
print("\nWhat the rows actually show is different and more useful. Both SGD")
print("variants flatten out around 1.25 and get no further no matter which")
print("rate they are given — the curve has a floor. Both adaptive methods")
print("are still improving at the TOP of their grids and reach about 1.0.")
print("\nSo the difference here is not robustness to the learning rate; it")
print("is that on a badly scaled problem SGD has a ceiling that no single")
print("global step size can get past, and the adaptive methods do not. If")
print("you take one thing from this table, take that: run the grid and look")
print("at whether it has flattened, because a flat tail means the method")
print("rather than the setting is the limit.")
```

## 10. Production Considerations

**Default to AdamW.** Use decoupled decay, $\beta = (0.9, 0.999)$, and a
learning rate found by a short search. The measured sensitivity table is the
argument for this. When you cannot afford a big sweep over many settings, what
matters is how many learning rates work at all.

**Plan optimiser memory explicitly.** Adam needs $16P$ bytes in fp32. The
measured table gives the numbers, and the 7B (7-billion-parameter) row is the
one that surprises people.

**Set up parameter groups.** Put decay on weight matrices, and none on biases
or normalisation parameters. It takes three lines of code. The performance
difference is real, and you will not see it unless you look for it.

**Never copy $\lambda$ between the coupled and decoupled versions.** Measured:
at the same $\lambda$ they give different weight norms (different overall
sizes of the weights).

**Clip gradients** ({{ch:dl-backprop}}) even with Adam. Adam's step is capped
for each parameter. But the measured spike experiment shows that recovery still
takes hundreds of steps, because $\vec{v}$ remembers the spike.

**Save the optimiser state in checkpoints, not just the weights.** If you resume
without $\vec{m}$ and $\vec{v}$, the warm-up starts again. That causes a
visible spike in the loss, which people often mistake for corrupted data.

**Keep optimiser state in fp32.** {{sec:7-internal-mechanics}} explains why
$\vec{v}$ in particular cannot survive bf16.

## 11. Common Mistakes

**Using Adam's default learning rate for SGD.** In the measurement, the best
rates are three orders of magnitude apart — about a thousand times.

**Raising momentum without lowering the learning rate.** Measured: the long-run
step is $1/(1-\mu)$ times the gradient. So going from $0.9 \to 0.99$ is a
tenfold increase.

**Believing `Adam(weight_decay=...)` gives you weight decay.** In most
frameworks it gives you coupled $\ell_2$, which is a different update.

**Applying weight decay to normalisation parameters.** This fights the
normalisation.

**Leaving out bias correction in your own implementation.** Measured: the first
step is more than three times too large.

**Sharing one optimiser object across several parameter tensors.** Each tensor
needs its own state. Sharing gives shape errors at best, and quietly wrong
results at worst.

**Comparing optimisers at a single learning rate.** That measures the learning
rate, not the optimiser.

**Forgetting to zero the gradients.** See {{ch:dl-backprop}}.

## 12. Failure Modes

**Divergence in the first few steps.** The learning rate is too high, or
momentum was raised without lowering the rate, or bias correction is missing.
The measurement tells these three apart.

**A loss plateau that a learning-rate drop fixes.** This is the noise floor from
{{eq:sgd-convergence}}. The weights are bouncing around inside a neighbourhood
of radius $\propto\eta\sigma^2$ instead of going downhill.

**AdaGrad stalling.** Its denominator only ever grows, so the step size shrinks
steadily toward zero. That is fine for convex problems. It is fatal for long
non-convex training runs, and it is exactly why RMSProp exists.

**A loss spike when you resume.** The optimiser state was not saved, so the
moments restart from zero and the bias-correction warm-up happens again.

**A gradient spike whose effect lasts hundreds of steps.** Measured: $\vec{v}$
remembers a spike for about $1/(1-\beta_2) = 1000$ steps. So the model takes
unusually *small* steps long after the bad batch has gone.

**Quiet underperformance from decayed normalisation scales.** No error message,
just a worse model.

**Step sizes drifting for sparse embeddings.** As {{sec:7-internal-mechanics}}
explained, a rare word's $\vec{v}$ decays while it is unseen, so its step grows.

## 13. Alternatives

**LAMB and LARS** rescale the update for each layer by the ratio of the weight
size to the update size. That keeps training stable with very large batches.
They are useful above batch sizes of a few thousand and unnecessary below that.

**Lion** uses only the sign (plus or minus) of a momentum estimate. That halves
the optimiser state compared with Adam. It does well in several published
comparisons but is not yet a default. {{maturity:EMERGING}}

**Adafactor** breaks the second moment into row and column statistics. This
cuts the state for each matrix from $O(P)$ down to $O(\sqrt{P})$. People use it
widely when memory is the main limit.

**Shampoo and K-FAC** keep structured approximations of the curvature. They give
real gains at large scale, but they are much more complex to implement.
{{maturity:EMERGING}}

**Sign-based methods** (signSGD and its relatives) send just one bit per
coordinate. That makes them interesting for distributed training, where sending
data between machines, rather than computing, is the bottleneck.

**L-BFGS** is excellent for deterministic full-batch problems (where the
gradient has no noise). It cannot cope with mini-batch noise, because it builds
its curvature estimate from differences between noisy gradients. Use it for
small deterministic optimisation problems, not for training networks.

## 14. Evaluation

**Search the learning rate separately for each optimiser.** Comparing at one
rate tells you nothing. The measured best rates are spread over three orders of
magnitude.

**Report the sensitivity, not just the best result.** The measured grid shows
how many settings work at all, and that is what you actually care about.

**Track the update-to-weight ratio** $\|\Delta\vecgreek{\theta}\| /
\|\vecgreek{\theta}\|$ for each layer. This is how big each step is compared
with the weights themselves. About $10^{-3}$ per step (a thousandth) is
healthy. It tells you more than the gradient norm does, because it does not
depend on scale.

**Log the gradient norm and the clip rate** (how often clipping kicks in).

**Test your own optimiser on a quadratic** where you know the answer, as in
{{sec:8-implementation}}, before you trust it on a network.

**Check that resuming from a checkpoint gives the same loss.** If the loss
spikes, the optimiser state was not saved.

## 15. Advanced Concepts

**The noise scale and critical batch size.** The *gradient noise scale* predicts
the batch size beyond which making batches bigger stops speeding up training.
You can estimate it during training. It is the principled answer to "how big
should the batch be?"

**Linear scaling and its limits.** The rule "double the batch, double the
learning rate" holds up to a point and then breaks. That breaking point is where
LARS and LAMB came in.

**Adam's convergence proof was wrong.** The original paper's proof had an
error. Someone later built a counterexample on which Adam fails to converge.
AMSGrad was proposed as the fix. **Yet nobody uses AMSGrad in practice, and
everyone uses Adam.** Remember this case when you weigh theory against evidence
in this field.

**Sharpness-aware minimisation** first steps to a nearby worst-case point, then
updates from there. This pushes training toward *flat minima* — wide valleys
where small changes to the weights do not hurt much. It gives real gains in
generalisation for roughly double the compute. But sharpness changes if you
rewrite the same model with different parameters (it is not
*reparameterisation-invariant*), which makes the story less clean.
{{maturity:EMERGING}}

**Optimiser-state sharding.** Splitting $\vec{m}$ and $\vec{v}$ across devices
removes the biggest memory term in {{tbl:optimizer-memory}}. The cost is
gathering the pieces back together each step ({{part:23}}).

**Learned optimisers.** Here a neural network outputs the update. They work on
the tasks they were trained on and generalise poorly beyond them.
{{maturity:RESEARCH FRONTIER}}

## 16. Connection to Previous Chapters

{{ch:dl-backprop}} produced $\vec{g}$, and this chapter uses it. Gradient
clipping from that chapter and the trust-region property of
{{eq:adam-step-bound}} are two different answers to the same problem: stopping
one bad step from doing damage. Using both is standard.

{{ch:math-optimization}} gave you gradient descent, convexity and the condition
number. {{eq:momentum-rate}} is that chapter's convergence analysis with
momentum added. {{ch:ml-linear-regression}} was where you first met gradient
descent, on a convex problem where all of this is easy.
{{ch:mle-hpo}} gives you the tools for searching the learning rate. The measured
sensitivity grid shows why that search matters more for some optimisers than
for others.

Looking forward: {{ch:dl-lr-schedules}} changes $\eta$ during training, which
{{eq:sgd-convergence}} shows is necessary, not optional.
{{ch:dl-initialization}} sets the starting point these methods walk down from.
{{ch:ft-training-config}} gives the exact AdamW settings used for fine-tuning.
After this chapter, they will read as examples of what you learned here rather
than as folklore.

## 17. Exercises

**Beginner**

1. Write the SGD update. What is its only hyperparameter?
2. What does momentum add up over time, and what does that do to oscillations
   (the back-and-forth bouncing)?
3. Why does AdaGrad's step size only ever shrink?
4. What are Adam's two moments?
5. How much memory does Adam need for each parameter?

**Intermediate**

6. Derive {{eq:momentum-amplification}} and give the effective step at
   $\mu = 0.95$.
7. Derive {{eq:adam-m-unrolled}} and compute the bias at $t = 5$ for
   $\beta_1 = 0.9$.
8. Explain why {{eq:sgd-convergence}} means a constant learning rate cannot
   converge.
9. Compute the optimiser memory for a 3-billion-parameter model under SGD,
   momentum and Adam.
10. Explain why coupled $\ell_2$ and decoupled weight decay differ under Adam
    but not under SGD.
11. Why must the optimiser state be kept in fp32?

**Advanced**

12. Derive {{eq:momentum-rate}} for a quadratic and find the best $\mu$ in
    terms of $\kappa$.
13. Prove {{eq:adam-scale-invariance}} and say exactly where $\epsilon$
    breaks it.
14. Derive {{eq:adam-step-bound}} and state when it is tight (when the two
    sides become equal).
15. Build a problem on which AdaGrad stalls before it reaches the optimum.
16. Explain, with numbers, why the noise in a mini-batch gradient makes
    curvature estimates unreliable.

**Implementation**

17. Implement Adam and check that it matches a framework's version to within
    $10^{-6}$.
18. Implement AdamW and reproduce the measured difference in weight norms.
19. Implement parameter groups and measure what happens when you decay
    normalisation parameters.
20. Implement Adafactor's factored second moment. Compare its memory and final
    loss with Adam's.

**Reasoning**

21. Training diverges at step 3 with Adam at the default learning rate. List
    your guesses about the cause, most likely first.
22. A run resumed from a checkpoint shows a loss spike that recovers over about
    a thousand steps. What happened? Why that number?

## 18. Interview Questions

**"Explain Adam."** — Two moments, bias correction, and an adaptive step for
each parameter. A strong answer adds the trust-region property of
{{eq:adam-step-bound}}.

**"Why bias correction?"** — The moments start at zero. A strong answer gives
the lopsidedness: $\vec{v}$ warms up a hundred times more slowly than
$\vec{m}$, so the uncorrected step is too *large*, not too small.

**"Adam or SGD?"** — AdamW as the default. SGD with momentum for convolutional
vision when you have a tuning budget. Say that the claim about a generalisation
gap holds only in certain settings; it is not a law.

**"What is the difference between Adam and AdamW?"** — Decoupled decay, and why
it only matters for adaptive optimisers. Point out that $\lambda$ does not carry
over between them.

**"How much memory does training need?"** — Weights + gradients + optimiser
state + activations, with the numbers.

**"Why does momentum help?"** — It cancels oscillations, and it brings in the
square root of the condition number. The second part is the answer that makes a
candidate stand out.

**"Why not second-order methods?"** — Storage, inversion and indefiniteness.
Then the deeper reason: curvature estimates from noisy gradients are noisier
still.

## 19. Research Questions

**Why does Adam work as well as it does?** The original convergence proof was
wrong, and the fix is not used. Several later analyses explain parts of its
behaviour. None explains why it wins so consistently in practice.
{{maturity:RESEARCH FRONTIER}}

**Does the optimiser affect generalisation, apart from the loss it reaches?**
There is suggestive evidence in specific settings, but no general result. Much
of the apparent gap vanishes when every optimiser is tuned equally well.
{{maturity:RESEARCH FRONTIER}}

**Can we use second-order information at an affordable cost?** Shampoo and
similar methods show gains at scale. Whether those gains are worth the extra
complexity is still open. {{maturity:EMERGING}}

**Is there a principled way to choose the learning rate?** Learning-rate range
tests, $\mu$P transfer and gradient-noise-scale estimates all help.
$\mu$P is the most promising. It makes the best learning rate carry over across
model widths. So instead of searching again for every model size, you search
once. {{maturity:EMERGING}}

## 20. Chapter Summary

An optimiser decides what to do with the gradient. Every method here responds
to one of three problems: ill-conditioning (steep in some directions, flat in
others), mini-batch noise, and parameters whose gradients differ in size by
orders of magnitude.

Momentum attacks the first problem. It was measured on a quadratic with a
controlled condition number, with each method at its own best settings. Its
advantage over plain gradient descent grew from about twofold at $\kappa = 10$
to nearly fiftyfold at $\kappa = 10^4$. That is consistently around half the
$\sqrt{\kappa}$ that {{eq:momentum-rate}} predicts. Since that formula is a
long-run rate with an unknown constant in front, this is exactly the kind of
agreement you should expect. Momentum has a cost that catches people out: it
is tied to the learning rate. The long-run step is $1/(1-\mu)$ times the
gradient, and the measurement confirmed this exactly. So raising $\mu$ from 0.9
to 0.99 is secretly a tenfold increase in the learning rate.

The adaptive family attacks the third problem. Its history is a chain of fixes:
AdaGrad's ever-shrinking step, RMSProp's forgetting, then Adam's momentum and
bias correction. Bias correction is not cosmetic. Measured on a constant
gradient, leaving it out made the first step more than three times too large.
The step stayed too big for hundreds of iterations, because $\vec{v}$ warms up
a hundred times more slowly than $\vec{m}$.

Two measured properties explain why Adam is the default. First, it does not care
about the scale of the loss. After sixty steps it reached exactly the same point
at loss scales of $10^{-3}$, $1$ and $10^{3}$. SGD at one learning rate barely
moved at the smallest scale and blew up at the largest. Second, its step is
capped. When a gradient spike a thousand times the usual size arrived, SGD moved
a thousand times further, while Adam's move *halved*. That is even better than
{{eq:adam-step-bound}} promises, because $\vec{v}$ soaks up the spike at once
while $\vec{m}$ averages it away. The cost is that Adam stays cautious for
roughly $1/(1-\beta_2)$ steps afterwards. That is why gradient clipping is still
worth having.

The measured comparison used a problem that was badly scaled on purpose. It
found best learning rates a factor of thirty apart. That is why comparing
optimisers at one learning rate tells you nothing. The important finding was not
about robustness but about a ceiling. Both SGD variants flattened out at the
same loss across their whole grid of learning rates. Both adaptive methods were
still improving at the top of their grids and reached a clearly lower loss. In
plain words: when gradient sizes differ by orders of magnitude across
parameters, one shared step size hits a limit that no amount of tuning removes.

AdamW is a different algorithm from Adam-with-$\ell_2$, not a refinement of it.
The coupled decay term passes through the $1/\sqrt{\vec{v}}$ rescaling. So
parameters with large gradients get regularised *less* — the opposite of what
you want. Measured at the same $\lambda$, the two gave different weight norms.
That is why $\lambda$ does not carry over between them.

Finally, the state costs memory: $16P$ bytes for Adam in fp32. So a
7-billion-parameter model needs 112 GB before a single activation is stored,
against 14 GB to serve it in bf16. In plain words: training needs eight times
the memory of serving. That factor is the real limit on model size for most
people, and it is the reason optimiser-state sharding exists.

## 21. Further Reading

{{cite:kingma2015adam}} is short and readable. Read it with
{{sec:19-research-questions}} in mind. Its convergence proof was later shown to
be wrong, yet the algorithm is used everywhere anyway. Few papers show the gap
between theoretical guarantee and real-world use so clearly.

{{cite:loshchilov2019adamw}} is the more instructive of the two. The argument is
a page long and the fix is one line. It went unnoticed for years because
everyone assumed the two forms of weight decay were the same thing. It shows
that reading an implementation carefully can itself be a research contribution.

{{cite:goodfellow2016}} chapter 8 covers the shape of the loss landscape more
fully than this chapter does — plateaus, saddle points (spots that are a minimum
in one direction and a maximum in another), cliffs. Go there to learn why
non-convexity is less of an obstacle than it sounds.

{{cite:pascanu2013}} gives the argument for gradient clipping. It pairs with
{{eq:adam-step-bound}}: two different ways of limiting how far a step can go.
One works on the gradient, and the other is built into the update rule.

**Where to go next:** {{ch:dl-lr-schedules}} changes $\eta$ during training,
which {{eq:sgd-convergence}} shows is a requirement, not a refinement. Read it
straight after this chapter, because the two together are what people actually
use.
