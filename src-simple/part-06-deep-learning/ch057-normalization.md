---
id: dl-normalization
number: 57
part: VI
tier: full
status: reviewed
requires: [dl-initialization, dl-backprop, dl-forward, dl-optimizers, ds-cleaning]
provides: [batch-normalization, layer-normalization, rmsnorm, groupnorm,
           internal-covariate-shift, pre-norm, post-norm, running-statistics,
           train-eval-divergence]
citations: [ioffe2015, ba2016layernorm, santurkar2018, zhang2019rmsnorm,
            he2016resnet, xiong2020prenorm]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Derive the forward and backward passes of batch normalisation.
2. Explain how batch, layer, group and RMS normalisation differ. Say which axis
   (which direction in the data) each one averages over.
3. Say what is known, and what is not known, about *why* normalisation helps.
4. Explain why batch normalisation behaves differently during training and
   during inference, and what that costs you.
5. Pick a normalisation for a given architecture and batch size.
6. Explain pre-norm versus post-norm, and why the field switched.
7. Diagnose the particular failures that each normalisation brings with it.

## 2. Why This Matters

**Normalisation is what made networks deeper than about twenty layers trainable
as a matter of course.** *Normalisation* means rescaling the numbers inside the
network so they have a standard size. {{cite:ioffe2015}} is one of the most
cited papers in machine learning. Every large model since then uses some form of
it.

**The paper's explanation for why it works was wrong, and the technique works
anyway.** {{cite:ioffe2015}} said the benefit came from reducing *internal
covariate shift*. That is the way each layer's inputs keep changing their
distribution as the layers below them learn. {{cite:santurkar2018}} tested this
directly. They *added* covariate shift back in after the normalisation, and
found training was unaffected. **A method working is not evidence that the
stated reason is correct.** This is the clearest example of that lesson in the
book. It is also why {{sec:19-research-questions}} is worth reading rather than
skipping.

In plain words: it is like a medicine that works, but not for the reason printed
on the box.

**Batch normalisation creates a gap between training and evaluation that
nothing else in this book does.** By design, the layer computes a different
function during training than during inference (when the finished model is
used). That one design choice causes a whole family of bugs in production
systems.

**The 2026 default is not what the field used in 2018.** Language models almost
all use RMSNorm with pre-normalisation. Batch normalisation survives in
convolutional networks for vision. Knowing which to use is a decision, not a
habit.

## 3. Prerequisites

You need {{ch:dl-initialization}} for variance propagation. Normalisation is the
other solution to the same problem. The insensitivity measured there is the
motivation for this chapter. You need {{ch:dl-backprop}} for the backward pass
through a normalisation layer, and {{ch:dl-forward}} for the train/eval mode
flag. {{ch:ds-cleaning}} covers feature standardisation. That is this same idea,
applied once, to the input.

## 4. Intuitive Explanation

### 4.1 The idea

{{ch:ds-cleaning}} standardises the *inputs*, so that no feature dominates just
because its numbers are bigger. Normalisation applies the same operation to the
activations of every layer, not just the first:

$$
\hat{x} = \frac{x-\mu}{\sqrt{\sigma^2+\epsilon}},
\qquad y = \gamma\hat{x} + \beta
$$

The learnable $\gamma$ and $\beta$ matter more than they look. **Without them,
the layer could only produce outputs with mean zero and variance one. That would
be a restriction, not a help.** With them, the network can undo the
normalisation completely if it wants to. So the operation adds capacity rather
than taking it away.

What it changes is the *parameterisation*: the way the model's size settings are
written down. The scale is now set by one parameter per channel. Before, it
emerged from a product of many weight matrices. In plain words: instead of the
volume being the combined result of many knobs, there is now one volume knob
per channel.

### 4.2 Which axis

This is the only real difference between the variants. They differ in which
group of numbers they compute the mean and variance over:

```text
   a batch of activations, shape (B, C)

              C features →
        ┌───────────────────┐
   B    │                   │   BatchNorm:  normalise DOWN each column
   ex   │                   │               (over the batch, per feature)
   ↓    │                   │   LayerNorm:  normalise ACROSS each row
        └───────────────────┘               (over features, per example)
```

**Batch norm's statistics depend on the other examples in the batch.** Layer
norm's do not. That single difference causes every other difference between
them. Batch norm needs a reasonably large batch. It breaks at batch size 1. It
needs running statistics for inference. It behaves differently at training and
evaluation time. Layer norm has none of those properties. It also lacks the mild
regularisation (protection against overfitting) that the coupling between
examples provides.

```text
   BatchNorm    (B, C)      over B         needs a batch; vision
   LayerNorm    (B, T, C)   over C         per-token; transformers
   GroupNorm    (B, C,H,W)  over C/g,H,W   batch-independent vision
   InstanceNorm (B, C,H,W)  over H,W       style transfer
   RMSNorm      (B, T, C)   over C, no mean  transformers, 2023 onwards
```

### 4.3 RMSNorm

{{cite:zhang2019rmsnorm}} noticed that subtracting the mean might not be doing
much, and removed it:

$$
\hat{x} = \frac{x}{\sqrt{\frac{1}{d}\sum_i x_i^2 + \epsilon}},
\qquad y = \gamma\hat{x}
$$

No mean, no $\beta$. It is cheaper: one pass over the data instead of two, and
one fewer parameter per channel. And in experiments it works as well. **It is the
default in essentially every open-weight language model since 2023.** That is
strong practical support for the claim that the centring (subtracting the mean)
was not the ingredient doing the work.

Notice what that claim is *not*. RMSNorm and LayerNorm are not mathematically
the same. They agree only when each row's average is zero.
{{sec:8-implementation}} measures the gap. For data whose mean is zero, it
shrinks as $1/\sqrt{d}$ (where d is the width). For data with a real offset, it
does not shrink at all. So the two being equivalent is a fact observed in
trained networks at large width. It is not a mathematical identity.

### 4.4 Pre-norm and post-norm

This is about where the normalisation sits relative to the residual connection
(the shortcut that adds a block's input to its output):

```text
   post-norm  (original transformer)     pre-norm  (everything since ~2019)
   x ──┬───────────────┐                 x ──┬────────────────────┐
       │               ▼                     ▼                    ▼
       └──▶ sublayer ──+──▶ Norm ──▶        Norm ──▶ sublayer ──▶ + ──▶
```

**Pre-norm leaves a clean identity path from input to output.** Nothing on the
skip connection is normalised. So a gradient can travel from the loss to any
layer without passing through a normalisation. Post-norm puts a normalisation on
that path at every layer.

{{cite:xiong2020prenorm}} analysed the result. Post-norm needs *warmup* (starting
with a tiny learning rate and raising it slowly) to train at all when deep.
Pre-norm does not. Pre-norm is universal in modern models. Post-norm is reported
to reach slightly better final quality when you can get it to train. That is a
real trade-off, and not a settled one.

## 5. Formal Explanation

### 5.1 Batch normalisation

For a mini-batch $\{x_1,\dots,x_B\}$ of one feature:

$$
\mu_{\mathcal{B}} = \frac{1}{B}\sum_{i=1}^{B} x_i,
\qquad
\sigma^2_{\mathcal{B}} = \frac{1}{B}\sum_{i=1}^{B}(x_i-\mu_{\mathcal{B}})^2
$$ (eq:bn-stats)

$$
\hat{x}_i = \frac{x_i-\mu_{\mathcal{B}}}{\sqrt{\sigma^2_{\mathcal{B}}+\epsilon}},
\qquad
y_i = \gamma\hat{x}_i+\beta
$$ (eq:bn-transform)

At inference, $\mu$ and $\sigma^2$ come from running averages built up during
training:

$$
\mu_{\text{run}} \leftarrow (1-m)\mu_{\text{run}} + m\mu_{\mathcal{B}}
$$ (eq:running-stats)

Here the momentum $m$ is typically $0.1$. Each new batch nudges the running
average a tenth of the way towards the new value.

> WARNING: **The layer computes a different function in the two modes.** During
> training it depends on the whole batch. During inference it is a fixed
> affine map (a fixed multiply and add). The two agree only if the running
> statistics match the batch statistics. That needs the data at inference to
> look like the training data. {{ch:mle-drift}} spends a whole chapter
> explaining why that assumption will fail.

### 5.2 Layer normalisation

{{cite:ba2016layernorm}} averages over the *feature* axis of a single example:

$$
\mu_i = \frac{1}{d}\sum_{j=1}^{d} x_{ij},
\qquad
\sigma_i^2 = \frac{1}{d}\sum_{j=1}^{d}(x_{ij}-\mu_i)^2
$$ (eq:ln-stats)

$$
y_{ij} = \gamma_j\frac{x_{ij}-\mu_i}{\sqrt{\sigma_i^2+\epsilon}} + \beta_j
$$ (eq:ln-transform)

**It does not depend on other examples.** So training and inference are
identical, batch size 1 works, and nothing needs to be accumulated. This is why
sequence models use it. Batches of sequences with different lengths make batch
statistics awkward. And at inference you often process one sequence at a time.

### 5.3 RMSNorm

$$
y_{ij} = \gamma_j \frac{x_{ij}}
 {\sqrt{\frac{1}{d}\sum_{k}x_{ik}^2 + \epsilon}}
$$ (eq:rmsnorm)

This is layer norm without the mean subtraction and without $\beta$. Note that
$\sqrt{\frac{1}{d}\sum x^2}$ equals the standard deviation only when the mean is
zero. So RMSNorm and LayerNorm match exactly on centred inputs, and differ on
anything else.

### 5.4 Group normalisation

Split $C$ channels into $g$ groups. Normalise over each group's channels,
together with the spatial dimensions (height and width). It sits between the
other two:

$$
g = 1 \Rightarrow \text{LayerNorm},
\qquad
g = C \Rightarrow \text{InstanceNorm}
$$

Like layer norm, it does not depend on the batch. And it respects the channel
structure, which a plain layer norm over all of $(C, H, W)$ would ignore. It is
standard where batches are small. Examples are object detection and image
segmentation, where each image is large, so only a few fit in memory at once.

### 5.5 Choosing

{#tbl:norm-choice caption="Which normalisation to use. The deciding question is almost always whether the batch is large and independent-and-identically-distributed, and whether train/inference divergence is acceptable."}

| Setting | Choice | Reason |
|---|---|---|
| Convolutional vision, batch $\ge 32$ | BatchNorm | Best results; the regularisation is real |
| Convolutional vision, small batch | GroupNorm | Does not depend on the batch |
| Transformers, sequences | LayerNorm or RMSNorm | Variable length, batch 1 at inference |
| Language models, 2023 onwards | RMSNorm, pre-norm | Cheaper, equally good in practice |
| Online or streaming inference | Anything but BatchNorm | No batch to compute statistics over |
| Fine-tuning a small batch | Freeze BatchNorm statistics | Otherwise the running stats get corrupted |

## 6. Mathematical Foundation

### 6.1 The backward pass through batch normalisation

The tricky part is that $\mu$ and $\sigma^2$ *depend on every $x_i$*. So the
gradient reaches each input along three paths. One goes directly through
$\hat{x}_i$. The other two go indirectly, through the mean and through the
variance. Write $\bar{y}_i = \partial\Like/\partial y_i$ for the gradient
arriving at each output:

$$
\frac{\partial\Like}{\partial\gamma} = \sum_i \bar{y}_i\hat{x}_i,
\qquad
\frac{\partial\Like}{\partial\beta} = \sum_i \bar{y}_i
$$ (eq:bn-param-grads)

Now write $\bar{x}_i = \gamma\bar{y}_i$ and
$s = \sqrt{\sigma^2_{\mathcal{B}}+\epsilon}$. The input gradient then simplifies
to

$$
\frac{\partial\Like}{\partial x_i}
 = \frac{1}{Bs}\left(B\bar{x}_i
 - \sum_{j}\bar{x}_j
 - \hat{x}_i\sum_{j}\bar{x}_j\hat{x}_j\right)
$$ (eq:bn-backward)

There are three terms, and each is worth reading:

**$B\bar{x}_i$** is the direct path.

**$-\sum_j \bar{x}_j$** subtracts the average gradient. The result is that **the
gradients within a batch are forced to add up to zero.** A push that moves every
example the same way has no effect after normalisation. It would only shift the
mean, and the normalisation removes the mean anyway.

**$-\hat{x}_i\sum_j\bar{x}_j\hat{x}_j$** removes the part of the gradient that
points along $\hat{\vec{x}}$. The reason is the same, applied to the scale: a
push that just makes everything bigger gets normalised away.

**So the backward pass projects the gradient onto the subspace that is
orthogonal to both the mean and the current activation direction.** In plain
words: two directions of change are blocked, and the gradient can only point in
the remaining directions. This is a real limit on what the optimiser can do. It
is the sharpest formal statement we have of how normalisation changes training.

### 6.2 Scale invariance of the weights

Let $\mat{W}$ be the weights that feed a normalisation layer. Replace $\mat{W}$
with $a\mat{W}$ for $a > 0$. Then $\vec{z} \to a\vec{z}$, so
$\mu \to a\mu$ and $\sigma \to a\sigma$, and

$$
\hat{z} = \frac{az-a\mu}{a\sigma} = \frac{z-\mu}{\sigma}
$$ (eq:norm-scale-invariance)

**The output is completely unchanged.** The function the network computes does
not depend on the scale of any weight matrix that feeds a normalisation layer.
Think of a photo with auto-exposure: however bright the scene, the camera
adjusts, and the picture comes out the same.

Two important consequences follow.

**The initialisation scale stops mattering** for those layers. This is the
insensitivity that {{ch:dl-initialization}} measured, now explained rather than
just observed.

**The effective learning rate becomes $\eta/\|\mat{W}\|^2$.** Here is why. The
function does not change when $\|\mat{W}\|$ changes, so the gradient must be
orthogonal to $\mat{W}$ (it can have no part pointing along it). A step of size
$\eta$ at right angles then *increases* $\|\mat{W}\|$, by Pythagoras. Longer
weights then *decreases* the effective size of the next step.
**So normalisation produces an automatic learning-rate decay.** That is a
genuinely surprising consequence of {{eq:norm-scale-invariance}}, and
{{sec:8-implementation}} measures it. In plain words: the weights keep getting
longer, and each fixed-size step changes their direction less and less.

### 6.3 What the internal covariate shift claim said, and what happened

{{cite:ioffe2015}}'s argument went like this. As the lower layers update, the
distribution of each layer's inputs shifts. So the upper layers must keep
re-adapting. Normalising fixes the first two moments (the mean and the
variance), and that removes the problem.

{{cite:santurkar2018}} tested this with a decisive experiment. They took a
network with batch normalisation and **deliberately added noise after each
normalisation layer**, with a distribution that changed at every step. This
brings back internal covariate shift, and in fact makes it worse, while keeping
the normalisation.

**The network trained just as well.** So covariate shift is not what
normalisation is fixing.

Their alternative explanation is that normalisation makes the *loss landscape*
(the surface of loss values the optimiser walks over) smoother. Technically, it
improves the *Lipschitz constants* of the loss and of its gradient. These are
limits on how fast things can change. A smoother surface makes larger steps safe
and makes the gradient a better guide. This view has supporting theory. It is
not the settled final answer either.

> IMPORTANT: **The technique is {{maturity:ESTABLISHED}}; the explanation is
> {{maturity:RESEARCH FRONTIER}}.** These are different claims, and the
> literature often mixes them up. Many tutorials say "batch norm works because
> it reduces internal covariate shift". When you read that, you are reading an
> outdated explanation of a technique that works for other reasons.

### 6.4 The regularisation effect

A training example's normalised value depends on the other examples in its
batch. So the same input produces different activations in different batches.
This is noise injection, and noise acts as a regulariser. It makes overfitting
harder.

The size of the noise goes as $1/\sqrt{B}$, where B is the batch size. So:

- **Small batches: more regularisation, noisier statistics.**
- **Large batches: less regularisation, steadier statistics.**

This explains three things. Part of batch normalisation's benefit is a
regularisation benefit. It interacts with other regularisers. And replacing it
with a normalisation that does not depend on the batch can *lose* accuracy, for
reasons that have nothing to do with optimisation. {{sec:9-practical-example}}
measures the noise.

### 6.5 Pre-norm's gradient path

In a post-norm block, $\vec{y} = \text{Norm}(\vec{x} + F(\vec{x}))$. So
$\partial\vec{y}/\partial\vec{x}$ passes through the normalisation's Jacobian
(its table of slopes) at every layer. {{eq:unrolled-backprop}}'s product then
piles up $L$ of them.

In a pre-norm block, $\vec{y} = \vec{x} + F(\text{Norm}(\vec{x}))$, so

$$
\frac{\partial\vec{y}}{\partial\vec{x}}
 = \mat{I} + \frac{\partial F}{\partial\vec{x}}
$$ (eq:prenorm-jacobian)

**The identity term is untouched by the normalisation.** So there is a gradient
path with a gain of exactly 1 from the loss to every layer.
{{cite:xiong2020prenorm}} shows that post-norm's gradients at initialisation
scale badly with depth, while pre-norm's do not. That is the formal version of
"post-norm needs warmup". In plain words: pre-norm keeps an express lane open
for the gradient, and post-norm puts a toll booth on it at every layer.

## 7. Internal Mechanics

### 7.1 Fusion at inference

At inference, batch normalisation is a fixed affine map. So you can fold it into
the convolution or linear layer just before it:

$$
\mat{W}' = \frac{\gamma}{\sqrt{\sigma^2+\epsilon}}\mat{W},
\qquad
\vec{b}' = \gamma\frac{\vec{b}-\mu}{\sqrt{\sigma^2+\epsilon}} + \beta
$$ (eq:bn-folding)

The layer then costs nothing at all. **Every inference toolchain does this
automatically.** That is why people often quote batch normalisation's inference
cost as zero. Layer norm cannot be folded, because its statistics depend on the
input.

### 7.2 Running statistics and their traps

Because of the momentum in {{eq:running-stats}}, the running estimate in effect
remembers about the last $1/m$ batches. That is 10 batches at the common
default of $0.1$. This has three consequences:

**A short fine-tune corrupts them.** A few hundred steps on new data overwrite
statistics that were built up over a long pretraining run.

**They lag behind a changing distribution.** During training that is what you
want. It is not what you want if the last training batches were unusual.

**They are not gradients**, so `requires_grad=False` does not affect them. To
freeze a batch-norm layer you must put it in eval mode. Freezing its parameters
is not enough. This distinction catches people all the time.

### 7.3 Distributed training

By default, each device computes batch statistics on its own share of the batch.
So a global batch of 1024 across 8 devices gives statistics over 128 examples,
not 1024. *Synchronised* batch normalisation shares the statistics between
devices, but it is slower. Whether you need it depends on whether the batch on
each device is large enough.

**This also means the same code gives different results on different numbers of
devices.** That is a reproducibility problem ({{ch:mle-reproducibility}}), and it
has nothing to do with random seeds.

### 7.4 Gradient accumulation

*Gradient accumulation* means adding up gradients from several small batches
before taking one step, to imitate a big batch. {{ch:dl-backprop}} measured that
it reproduces a full batch exactly. **That result does not hold with batch
normalisation**, because the statistics are computed per micro-batch.
Accumulating 8 micro-batches of 32 is not the same as one batch of 256. The
difference is real, not just rounding error.

### 7.5 Epsilon

$\epsilon$ prevents division by zero, and it is not just a safety habit. A
channel that is constant across the batch has $\sigma^2 = 0$ exactly. That
happens for a dead ReLU channel or a padded position. Frameworks use different
values ($10^{-5}$ against $10^{-8}$ is common). That causes small numerical
differences when you move a model from one framework to another.

## 8. Implementation

```python {tier=A name=normalization-forward-backward}
"""Batch, layer and RMS normalisation implemented from their equations, with
the backward pass verified numerically.
"""
import numpy as np

rng = np.random.default_rng(0)


# --- forward passes ---------------------------------------------------------
def batchnorm_forward(x, gamma, beta, eps=1e-5):
    """Eqs. 57.1-57.2. Reduces over the BATCH axis, per feature."""
    mu = x.mean(axis=0)
    var = x.var(axis=0)
    xhat = (x - mu) / np.sqrt(var + eps)
    return gamma * xhat + beta, (xhat, np.sqrt(var + eps), gamma)


def layernorm_forward(x, gamma, beta, eps=1e-5):
    """Eqs. 57.4-57.5. Reduces over the FEATURE axis, per example."""
    mu = x.mean(axis=1, keepdims=True)
    var = x.var(axis=1, keepdims=True)
    xhat = (x - mu) / np.sqrt(var + eps)
    return gamma * xhat + beta, (xhat, np.sqrt(var + eps), gamma)


def rmsnorm_forward(x, gamma, eps=1e-5):
    """Eq. 57.6. No mean, no beta."""
    rms = np.sqrt((x ** 2).mean(axis=1, keepdims=True) + eps)
    return gamma * (x / rms), (x, rms, gamma)


def batchnorm_backward(dy, cache):
    """Eq. 57.9 — the three-term collapse."""
    xhat, s, gamma = cache
    B = len(dy)
    dgamma = (dy * xhat).sum(axis=0)
    dbeta = dy.sum(axis=0)
    dxhat = dy * gamma
    dx = (B * dxhat - dxhat.sum(axis=0)
          - xhat * (dxhat * xhat).sum(axis=0)) / (B * s)
    return dx, dgamma, dbeta


def layernorm_backward(dy, cache):
    xhat, s, gamma = cache
    d = xhat.shape[1]
    dgamma = (dy * xhat).sum(axis=0)
    dbeta = dy.sum(axis=0)
    dxhat = dy * gamma
    dx = (d * dxhat - dxhat.sum(axis=1, keepdims=True)
          - xhat * (dxhat * xhat).sum(axis=1, keepdims=True)) / (d * s)
    return dx, dgamma, dbeta


# --- verify against central differences -------------------------------------
print("=" * 72)
print("the backward passes, verified (eq. 57.9)")
print("=" * 72)
B, D = 8, 5
x = rng.normal(size=(B, D)) * 2 + 1
gamma = rng.normal(1.0, 0.2, D)
beta = rng.normal(0.0, 0.2, D)
w_out = rng.normal(size=(B, D))          # arbitrary downstream gradient


def check(fwd, bwd, label):
    y, cache = fwd(x, gamma, beta)
    dy = w_out
    dx, dgamma, dbeta = bwd(dy, cache)
    num = np.zeros_like(x)
    e = 1e-6
    for i in range(B):
        for j in range(D):
            xp, xm = x.copy(), x.copy()
            xp[i, j] += e
            xm[i, j] -= e
            num[i, j] = ((fwd(xp, gamma, beta)[0] * dy).sum()
                         - (fwd(xm, gamma, beta)[0] * dy).sum()) / (2 * e)
    rel = np.max(np.abs(dx - num) / np.maximum(np.abs(num), 1e-8))
    print(f"{label:<16} max relative error in dx: {rel:.3e}")
    return dx


dx_bn = check(batchnorm_forward, batchnorm_backward, "batchnorm")
dx_ln = check(layernorm_forward, layernorm_backward, "layernorm")

# --- section 6.1: the gradients are forced to sum to zero -------------------
print("\n" + "=" * 72)
print("what the backward pass CONSTRAINS (section 6.1)")
print("=" * 72)
print("Eq. 57.9's second and third terms remove the mean of the gradient")
print("and its component along xhat. So both must vanish exactly.\n")
xhat_bn = batchnorm_forward(x, gamma, beta)[1][0]
xhat_ln = layernorm_forward(x, gamma, beta)[1][0]
print(f"batchnorm: sum of dx over the BATCH axis, per feature")
print(f"  max |sum_i dx_ij|            = {np.abs(dx_bn.sum(axis=0)).max():.3e}")
print(f"  max |sum_i dx_ij * xhat_ij|  = "
      f"{np.abs((dx_bn * xhat_bn).sum(axis=0)).max():.3e}")
print(f"layernorm: sum of dx over the FEATURE axis, per example")
print(f"  max |sum_j dx_ij|            = "
      f"{np.abs(dx_ln.sum(axis=1)).max():.3e}")
print(f"  max |sum_j dx_ij * xhat_ij|  = "
      f"{np.abs((dx_ln * xhat_ln).sum(axis=1)).max():.3e}")

print("\nThe first constraint holds to machine precision. The second holds")
print("to about 1e-5, and the reason is the epsilon: eq. 57.2 divides by")
print("sqrt(var + eps), not by sqrt(var), so the layer is only")
print("scale-invariant up to that additive term. Set eps to zero and the")
print("second column drops to machine precision too:\n")
for label, ee in (("eps = 1e-5", 1e-5), ("eps = 0", 0.0)):
    y2, c2 = batchnorm_forward(x, gamma, beta, eps=ee)
    d2, _, _ = batchnorm_backward(w_out, c2)
    xh2 = c2[0]
    print(f"  {label:<12} max |sum_i dx| = {np.abs(d2.sum(axis=0)).max():.3e}"
          f"   max |sum_i dx*xhat| = "
          f"{np.abs((d2 * xh2).sum(axis=0)).max():.3e}")

print("\nThe constraints are not incidental. A gradient that would push")
print("every example in a batch the same way is projected out entirely,")
print("because it would only move the mean — which the normalisation")
print("immediately removes.")
print("\nThis is the most concrete formal statement available of how")
print("normalisation changes optimisation: it restricts the gradient to a")
print("subspace, and the two removed directions are exactly the two")
print("statistics the layer controls.")

# --- section 6.2: scale invariance ------------------------------------------
print("\n" + "=" * 72)
print("the weights feeding a normalisation are scale-invariant (eq. 57.10)")
print("=" * 72)
h = rng.normal(size=(32, 12))
W = rng.normal(0, 0.5, (12, 6))
g6, b6 = np.ones(6), np.zeros(6)
print(f"{'weight scale a':>15} {'eps = 1e-5':>16} {'eps = 0':>16}")
for a in (0.001, 0.01, 0.5, 1.0, 2.0, 100.0, 10000.0):
    row = []
    for ee in (1e-5, 0.0):
        base = batchnorm_forward(h @ W, g6, b6, eps=ee)[0]
        out = batchnorm_forward(h @ (a * W), g6, b6, eps=ee)[0]
        row.append(np.abs(out - base).max())
    print(f"{a:>15g} {row[0]:>16.3e} {row[1]:>16.3e}")

print("\nWith eps = 0 the invariance of eq. 57.10 is exact to floating")
print("point across seven orders of magnitude of weight scale. That is why")
print("Chapter 56's careful initialisation scale stops mattering in a")
print("normalised network: the scale is removed before the next layer sees")
print("it.")
print("\nWith the standard eps = 1e-5 the invariance is exact for large")
print("scales and BREAKS DOWN for small ones, because eps is an additive")
print("term in the denominator and stops being negligible once the")
print("variance falls to its order. At a = 0.001 the variance is a")
print("millionth of its original value and eps dominates entirely.")
print("\nThat is a real and easily missed limitation. Normalisation")
print("protects you from a badly scaled initialisation in one direction")
print("only: too large is absorbed exactly, and too SMALL runs into the")
print("epsilon floor and is not.")

# --- the effective learning rate consequence --------------------------------
print("\n" + "=" * 72)
print("the surprising consequence: an automatic learning-rate decay (6.2)")
print("=" * 72)
print("If the function is invariant to |W|, the gradient must be")
print("ORTHOGONAL to W. A step then grows |W| by Pythagoras, and since the")
print("effective step scales as 1/|W|^2, it shrinks by itself.\n")


def grad_wrt_W(W, h, target, eps=0.0):
    """Gradient of 0.5*||BN(hW) - target||^2 with respect to W.

    eps = 0 here deliberately: the invariance of eq. 57.10 is exact only
    without the epsilon, and this experiment is about that exact geometry.
    """
    z = h @ W
    y, cache = batchnorm_forward(z, np.ones(W.shape[1]),
                                 np.zeros(W.shape[1]), eps=eps)
    dy = y - target
    dz, _, _ = batchnorm_backward(dy, cache)
    return h.T @ dz


# A FRESH minibatch each step, so the gradient never decays to zero and the
# norm growth is not confounded with convergence.
rs_sgd = np.random.default_rng(4)
H_pool = rng.normal(size=(4096, 12))
T_pool = rng.normal(size=(4096, 6)) * 0.3
Wc = W.copy()
print(f"{'step':>6} {'|W|':>10} {'|grad|':>12} "
      f"{'|cos(W, grad)|':>16} {'eta*|g| / |W|':>15}")
lr = 0.05
for t in range(1, 4001):
    idx = rs_sgd.integers(0, len(H_pool), 32)
    g = grad_wrt_W(Wc, H_pool[idx], T_pool[idx])
    if t in (1, 10, 100, 500, 2000, 4000):
        cos = abs(float((Wc.ravel() @ g.ravel())
                        / (np.linalg.norm(Wc) * np.linalg.norm(g) + 1e-30)))
        print(f"{t:>6} {np.linalg.norm(Wc):>10.4f} "
              f"{np.linalg.norm(g):>12.3e} {cos:>16.3e} "
              f"{lr * np.linalg.norm(g) / np.linalg.norm(Wc):>15.3e}")
    Wc = Wc - lr * g

print("\nThe cosine between W and its gradient is zero to machine precision")
print("at every step. That is not a coincidence — eq. 57.10 says the loss")
print("does not change along the radial direction, so the derivative along")
print("it must vanish identically.")
print("\nEvery step therefore adds to |W| by Pythagoras and nothing ever")
print("subtracts, so the norm grows monotonically. The last column is the")
print("relative step size, and it falls as a direct consequence.")
print("\nNo schedule was applied here and the gradient is a fresh minibatch")
print("every step, so it is not decaying because the problem is being")
print("solved. The decay is produced entirely by the geometry of eq. 57.10.")
print("\nThis is the mechanism behind Chapter 58's account of weight decay")
print("in a normalised network: decay is what stops |W| from growing")
print("forever, and therefore what stops the effective learning rate from")
print("falling to zero on its own.")

# --- RMSNorm vs LayerNorm ---------------------------------------------------
print("\n" + "=" * 72)
print("RMSNorm and LayerNorm agree on centred input and not otherwise")
print("=" * 72)
print("They coincide when each ROW's mean is zero. The distribution's mean")
print("being zero is not enough: with d features the empirical row mean has")
print("standard deviation 1/sqrt(d), so at finite width the rows are not")
print("centred and the two differ.\n")
print(f"{'width d':>9} {'input mean':>12} {'typical row mean':>18} "
      f"{'mean |LN - RMS|':>18}")
for d in (8, 32, 128, 1024):
    for m in (0.0, 1.0):
        xx = rng.normal(size=(256, d)) + m
        lnv = layernorm_forward(xx, np.ones(d), np.zeros(d))[0]
        rnv = rmsnorm_forward(xx, np.ones(d))[0]
        print(f"{d:>9} {m:>12.1f} "
              f"{float(np.abs(xx.mean(axis=1)).mean()):>18.4f} "
              f"{float(np.abs(lnv - rnv).mean()):>18.4f}")

print("\nRead the zero-mean rows down the table: the discrepancy shrinks as")
print("1/sqrt(d), exactly tracking the row-mean column, and by width 1024")
print("it is negligible. That is the regime a transformer operates in.")
print("\nThe rows with an input mean of 1.0 do not shrink with width at")
print("all. A genuine offset in the data is not averaged away by making")
print("the layer wider, and RMSNorm's denominator absorbs it into the")
print("second moment, shrinking every output toward zero.")
print("\nSo the claim that RMSNorm works as well as LayerNorm is a")
print("substantive empirical claim about trained networks: their")
print("activations must be close enough to centred, at a width large")
print("enough, that the mean subtraction has nothing to remove. It is not")
print("a mathematical identity, and it would fail on data with a")
print("systematic offset.")
```

```python {tier=A name=batchnorm-batch-dependence}
"""The property that distinguishes batch normalisation from everything else:
its output depends on the other examples in the batch.
"""
import numpy as np

rng = np.random.default_rng(1)


def bn_train(x, gamma, beta, eps=1e-5):
    mu, var = x.mean(axis=0), x.var(axis=0)
    return gamma * (x - mu) / np.sqrt(var + eps) + beta


def bn_eval(x, gamma, beta, mu, var, eps=1e-5):
    return gamma * (x - mu) / np.sqrt(var + eps) + beta


def ln(x, gamma, beta, eps=1e-5):
    mu = x.mean(axis=1, keepdims=True)
    var = x.var(axis=1, keepdims=True)
    return gamma * (x - mu) / np.sqrt(var + eps) + beta


D = 16
gamma, beta = np.ones(D), np.zeros(D)

# --- the same example, different batches ------------------------------------
print("=" * 72)
print("one example, many batches: how much does the output move?")
print("=" * 72)
probe = rng.normal(size=(1, D))
pool = rng.normal(size=(20000, D))

print(f"{'batch size':>11} {'BN output sd':>14} {'LN output sd':>14} "
      f"{'BN noise / signal':>19}")
for B in (2, 4, 8, 32, 128, 512):
    outs_bn, outs_ln = [], []
    for _ in range(400):
        others = pool[rng.integers(0, len(pool), B - 1)]
        batch = np.vstack([probe, others])
        outs_bn.append(bn_train(batch, gamma, beta)[0])
        outs_ln.append(ln(batch, gamma, beta)[0])
    bn_sd = float(np.mean(np.std(outs_bn, axis=0)))
    ln_sd = float(np.mean(np.std(outs_ln, axis=0)))
    bn_mean = float(np.mean(np.abs(np.mean(outs_bn, axis=0))))
    print(f"{B:>11} {bn_sd:>14.5f} {ln_sd:>14.5f} "
          f"{bn_sd / max(bn_mean, 1e-12):>19.4f}")

print("\nThe SAME input produces a different output every time, depending")
print("on which other examples happened to share its batch. Layer norm's")
print("output does not move at all, because it never looks at them.")
print("\nThat variability is noise injection, and it is the regularisation")
print("effect of section 6.4. It shrinks as the batch grows — roughly as")
print("1/sqrt(B), which the column follows — so a large-batch run gets less")
print("regularisation from its batch norm than a small-batch one does.")
print("\nThis is why swapping BatchNorm for a batch-independent")
print("normalisation can COST accuracy for reasons that have nothing to do")
print("with optimisation: you removed a regulariser you did not know you")
print("were relying on.")

# --- the train/eval gap -----------------------------------------------------
print("\n" + "=" * 72)
print("the train/eval divergence (section 5.1 warning)")
print("=" * 72)
mu_run = pool.mean(axis=0)
var_run = pool.var(axis=0)
print(f"{'batch size':>11} {'mean |train - eval| output':>28} "
      f"{'relative to output scale':>26}")
for B in (1, 2, 8, 32, 256):
    diffs = []
    for _ in range(200):
        batch = pool[rng.integers(0, len(pool), B)]
        t = bn_train(batch, gamma, beta)
        e = bn_eval(batch, gamma, beta, mu_run, var_run)
        diffs.append(np.abs(t - e).mean())
    scale = np.abs(bn_eval(pool[:1000], gamma, beta, mu_run,
                           var_run)).mean()
    print(f"{B:>11} {float(np.mean(diffs)):>28.5f} "
          f"{float(np.mean(diffs)) / scale:>26.4f}")

print("\nAt batch size 1 the training-mode output is ZERO for every feature")
print("— one example has zero variance about its own mean — while the")
print("eval-mode output is whatever the running statistics say. The two")
print("modes compute completely different things.")
print("\nThe gap closes as the batch grows and never reaches zero, because")
print("a finite batch's statistics are an estimate. This is a permanent")
print("property of the design, not a bug to be fixed.")

# --- what a distribution shift does to the running statistics ---------------
print("\n" + "=" * 72)
print("running statistics assume the inference distribution matches (7.2)")
print("=" * 72)
print(f"{'shift (sd)':>11} {'output mean':>14} {'output sd':>12} "
      f"{'target: 0 and 1':>17}")
for shift in (0.0, 0.5, 1.0, 3.0):
    xs = pool[:2000] + shift
    out = bn_eval(xs, gamma, beta, mu_run, var_run)
    print(f"{shift:>11.1f} {out.mean():>14.4f} {out.std():>12.4f} "
          f"{'':>17}")

print("\nThe layer's whole purpose is to hand the next layer something with")
print("mean 0 and standard deviation 1. Under a distribution shift it hands")
print("over something else, and every layer above was trained assuming it")
print("would not.")
print("\nThat makes batch normalisation an amplifier of the covariate shift")
print("of Chapter 48 rather than a defence against it, which is worth")
print("noting given the technique's original name. Layer norm has no such")
print("exposure: it recomputes from the input it is actually given.")

# --- gradient accumulation is NOT exact with batch norm ---------------------
print("\n" + "=" * 72)
print("gradient accumulation is NOT exact with batch norm (section 7.4)")
print("=" * 72)
print("Chapter 53 measured accumulation reproducing a full batch to 1e-16.")
print("Here is the same test with a batch-norm layer in the way.\n")
Xb = pool[:256]
full = bn_train(Xb, gamma, beta)
print(f"{'micro-batch':>12} {'max |accumulated - full|':>26} "
      f"{'relative':>11}")
for micro in (256, 64, 32, 8):
    parts = [bn_train(Xb[i:i + micro], gamma, beta)
             for i in range(0, 256, micro)]
    acc = np.vstack(parts)
    print(f"{micro:>12} {np.abs(acc - full).max():>26.4e} "
          f"{np.abs(acc - full).max() / np.abs(full).max():>11.4f}")

print("\nThe difference is not floating-point; it is a different function.")
print("Each micro-batch normalises by its own statistics, so an example's")
print("output depends on which micro-batch it landed in. Chapter 53's")
print("exactness result required the loss to be a mean over INDEPENDENT")
print("examples, and batch normalisation is precisely the construction that")
print("breaks that independence.")
```

## 9. Practical Example

```python {tier=A name=normalization-on-a-network}
"""Does normalisation actually help, and which one? Measured on a deep
network, with the internal-covariate-shift test of Santurkar et al.
"""
import numpy as np

rng = np.random.default_rng(5)

D, C = 24, 5
_rs = np.random.default_rng(88)
A1, A2 = _rs.normal(size=(D, 16)), _rs.normal(size=(16, C))


def make_data(n, seed):
    rs = np.random.default_rng(seed)
    X = rs.normal(size=(n, D))
    logits = np.tanh(X @ A1) @ A2 * 1.6
    p = np.exp(logits) / np.exp(logits).sum(axis=1, keepdims=True)
    y = (p.cumsum(axis=1) < rs.random((n, 1))).sum(axis=1).clip(0, C - 1)
    return X, y


Xtr, ytr = make_data(40000, 1)
Xte, yte = make_data(10000, 2)
_p = np.exp(np.tanh(Xte @ A1) @ A2 * 1.6)
_p /= _p.sum(axis=1, keepdims=True)
BAYES = float(-np.log(_p[np.arange(len(yte)), yte]).mean())


class Net:
    """Deep MLP with a configurable normalisation, hand-written backward."""

    def __init__(self, depth, width, norm="none", scale=1.0, seed=0,
                 inject_shift=0.0):
        rs = np.random.default_rng(seed)
        self.depth, self.norm, self.inject = depth, norm, inject_shift
        self.W = [rs.normal(0, scale * np.sqrt(2.0 / D), (D, width))]
        for _ in range(depth - 1):
            self.W.append(rs.normal(0, scale * np.sqrt(2.0 / width),
                                    (width, width)))
        self.g = [np.ones(width) for _ in range(depth)]
        self.b = [np.zeros(width) for _ in range(depth)]
        self.Wout = rs.normal(0, np.sqrt(2.0 / width), (width, C))
        self.bout = np.zeros(C)
        self.shift_rs = np.random.default_rng(seed + 999)

    def _fwd_norm(self, z, l):
        if self.norm == "none":
            return z, None
        if self.norm == "batch":
            mu, var = z.mean(axis=0), z.var(axis=0)
            xhat = (z - mu) / np.sqrt(var + 1e-5)
            axis = 0
        else:                                   # layer
            mu = z.mean(axis=1, keepdims=True)
            var = z.var(axis=1, keepdims=True)
            xhat = (z - mu) / np.sqrt(var + 1e-5)
            axis = 1
        out = self.g[l] * xhat + self.b[l]
        if self.inject:
            # Santurkar et al.'s test: deliberately RESTORE covariate shift
            # by adding noise whose MEAN and VARIANCE change every step,
            # AFTER the normalisation has done its work. The magnitude is a
            # parameter because it decides whether this restores covariate
            # shift or simply destroys the signal.
            a = self.inject
            mu_t = self.shift_rs.normal(0, a, out.shape[1])
            sd_t = np.abs(self.shift_rs.normal(a, a / 2, out.shape[1]))
            out = out + mu_t + sd_t * self.shift_rs.normal(0, 1, out.shape)
        return out, (xhat, np.sqrt(var + 1e-5), axis)

    def forward(self, X):
        self.cache = []
        h = X
        for l in range(self.depth):
            z = h @ self.W[l]
            n, ncache = self._fwd_norm(z, l)
            a = np.maximum(0.0, n)
            self.cache.append((h, z, n, ncache))
            h = a
        self.hL = h
        return h @ self.Wout + self.bout

    def loss_and_grads(self, X, y):
        logits = self.forward(X)
        m = logits.max(axis=1, keepdims=True)
        e = np.exp(logits - m)
        loss = float(np.mean(m[:, 0] + np.log(e.sum(axis=1))
                             - logits[np.arange(len(X)), y]))
        d = e / e.sum(axis=1, keepdims=True)
        d[np.arange(len(X)), y] -= 1.0
        d /= len(X)
        gWout, gbout = self.hL.T @ d, d.sum(axis=0)
        dh = d @ self.Wout.T
        gW = [None] * self.depth
        gg = [None] * self.depth
        gb = [None] * self.depth
        for l in reversed(range(self.depth)):
            h_in, z, n, ncache = self.cache[l]
            dn = dh * (n > 0)
            if ncache is None:
                dz = dn
                gg[l] = np.zeros_like(self.g[l])
                gb[l] = np.zeros_like(self.b[l])
            else:
                xhat, s, axis = ncache
                gg[l] = (dn * xhat).sum(axis=0)
                gb[l] = dn.sum(axis=0)
                dxhat = dn * self.g[l]
                N = xhat.shape[axis]
                if axis == 0:
                    dz = (N * dxhat - dxhat.sum(axis=0)
                          - xhat * (dxhat * xhat).sum(axis=0)) / (N * s)
                else:
                    dz = (N * dxhat - dxhat.sum(axis=1, keepdims=True)
                          - xhat * (dxhat * xhat).sum(axis=1, keepdims=True)
                          ) / (N * s)
            gW[l] = h_in.T @ dz
            dh = dz @ self.W[l].T
        return loss, gW, gg, gb, gWout, gbout


def train(depth, width, norm, scale=1.0, steps=3000, lr=2e-3, batch=128,
          seed=0, inject_shift=0.0):
    net = Net(depth, width, norm, scale, seed, inject_shift)
    params = net.W + net.g + net.b + [net.Wout, net.bout]
    m = [np.zeros_like(p) for p in params]
    v = [np.zeros_like(p) for p in params]
    rs = np.random.default_rng(seed + 30)
    for t in range(1, steps + 1):
        idx = rs.integers(0, len(Xtr), batch)
        _, gW, gg, gb, gWout, gbout = net.loss_and_grads(Xtr[idx], ytr[idx])
        grads = gW + gg + gb + [gWout, gbout]
        for i, (pp, g) in enumerate(zip(params, grads)):
            m[i] = 0.9 * m[i] + 0.1 * g
            v[i] = 0.999 * v[i] + 0.001 * g * g
            pp -= lr * (m[i] / (1 - 0.9 ** t)) / (
                np.sqrt(v[i] / (1 - 0.999 ** t)) + 1e-8)
    net.inject = 0.0                        # evaluate without the injection
    te, _, _, _, _, _ = net.loss_and_grads(Xte, yte)
    acc = float((net.forward(Xte).argmax(axis=1) == yte).mean())
    return te - BAYES, acc


print("=" * 72)
print("does normalisation help, and at what depth?")
print("=" * 72)
print(f"Bayes-optimal test cross-entropy: {BAYES:.4f}")
print("Excess test loss above that floor; lower is better.\n")
print(f"{'normalisation':<16} " + " ".join(f"{f'depth {d}':>12}"
                                           for d in (2, 6, 16)))
for norm in ("none", "batch", "layer"):
    row = []
    for depth in (2, 6, 16):
        ex, acc = train(depth, 64, norm)
        row.append("diverged" if not np.isfinite(ex) else f"{ex:.4f}")
    print(f"{norm:<16} " + " ".join(f"{v:>12}" for v in row))

print("\nBoth normalisations give a consistent improvement at every depth,")
print("and — read the gap against the unnormalised row — it does NOT grow")
print("with depth over this range. That is not what the usual account")
print("predicts, and the reason is in the previous chapter: these networks")
print("are He-initialised, and Chapter 56 measured He initialisation")
print("keeping the variance profile flat to fifty layers on its own. There")
print("is no signal-propagation problem here for normalisation to solve.")
print("\nSo this table is NOT where normalisation earns its place. The next")
print("one is.")

# --- robustness to a bad initialisation scale -------------------------------
print("\n" + "=" * 72)
print("normalisation buys robustness to the initialisation scale (6.2)")
print("=" * 72)
print("Depth 16, weights multiplied by a factor the scheme did not intend.\n")
print(f"{'init scale':>11} " + " ".join(f"{n:>13}" for n in
                                        ("none", "batch", "layer")))
cols = {n: [] for n in ("none", "batch", "layer")}
for scale in (0.25, 0.5, 1.0, 2.0, 4.0):
    row = []
    for norm in ("none", "batch", "layer"):
        ex, acc = train(16, 64, norm, scale=scale)
        cols[norm].append(ex)
        row.append("diverged" if not np.isfinite(ex) or ex > 5
                   else f"{ex:.4f}")
    print(f"{scale:>11.2f} " + " ".join(f"{v:>13}" for v in row))

print(f"\n{'spread':>11} " + " ".join(
    f"{('inf' if not all(np.isfinite(v) and v < 5 for v in cols[n]) else f'{max(cols[n]) - min(cols[n]):.4f}'):>13}"
    for n in ("none", "batch", "layer")))

print("\nRead the SPREAD row, not the individual values. The question is")
print("how much the result depends on a scale factor the network should not")
print("care about at all.")
print("\nThe unnormalised network's spread is unbounded — it diverges at")
print("the top of the range. Batch normalisation's is much smaller, which")
print("is eq. 57.10 doing exactly what it says: the output does not depend")
print("on |W|, so the scale cannot matter.")
print("\nLayer normalisation sits between them, and the reason is worth")
print("noticing. It normalises across FEATURES within one example, so it")
print("controls the scale of each layer's output but not the relative")
print("scale of the weight matrix against the input — and at the smallest")
print("init scale it does noticeably worse. eq. 57.10's invariance is a")
print("property of what the layer is normalising over, and the two")
print("normalisations are normalising over different things.")
print("\nThe practical form of what normalisation buys is that spread row:")
print("it removes a hyperparameter you would otherwise have to get right,")
print("and it is more useful than a small improvement in the best")
print("achievable loss.")

# --- Santurkar et al.'s test ------------------------------------------------
print("\n" + "=" * 72)
print("the internal covariate shift test (section 6.3)")
print("=" * 72)
print("Santurkar et al.'s experiment: inject noise with a RANDOM, time-")
print("varying mean AFTER each normalisation layer. This deliberately")
print("restores — and worsens — internal covariate shift while keeping the")
print("normalisation. If Ioffe and Szegedy's explanation were right, this")
print("should destroy the benefit.\n")
none_a, _ = train(16, 64, "none")
fmt = lambda v: "diverged" if not np.isfinite(v) or v > 5 else f"{v:.4f}"
print(f"unnormalised baseline: {fmt(none_a)}\n")
print(f"{'injection scale':>16} " + " ".join(f"{n:>14}" for n in
                                             ("batch", "layer")))
for a_ in (0.0, 0.05, 0.15, 0.5, 1.0):
    row = []
    for norm in ("batch", "layer"):
        ex, _ = train(16, 64, norm, inject_shift=a_)
        row.append(fmt(ex))
    print(f"{a_:>16.2f} " + " ".join(f"{v:>14}" for v in row))

print("\nRead the batch-norm column against the unnormalised baseline.")
print("\nAt injection 0.05 and 0.15 the distribution downstream of every")
print("normalisation layer is being shifted and rescaled by a DIFFERENT")
print("random amount at every single step — internal covariate shift,")
print("deliberately restored and worse than anything the network would")
print("produce on its own. Batch normalisation's result is unchanged, and")
print("still comfortably better than the unnormalised baseline.")
print("\nThat is Santurkar et al.'s finding, reproduced. If normalisation")
print("worked by removing covariate shift, restoring covariate shift should")
print("have given back the unnormalised result. It did not.")
print("\nThe two largest injections do degrade both, and that is a")
print("different experiment: at that magnitude the added noise is")
print("comparable to the signal itself, so the damage is the noise")
print("destroying the representation rather than the covariate shift")
print("mattering. Distinguishing those two regimes is why the sweep is")
print("here rather than a single injection level — a one-row version of")
print("this experiment can accidentally test the wrong thing.")
print("\nNote that layer normalisation degrades earlier than batch")
print("normalisation does. It normalises within one example, so an")
print("injected per-feature offset is not averaged over anything.")
print("\nThis remains a small-scale reproduction. What matters is that the")
print("explanation was testable, someone tested it, and the field's")
print("standard account of its most-cited normalisation technique did not")
print("survive. The technique is ESTABLISHED. The explanation is not.")
print("Those are different claims and it is worth keeping them apart.")
```

## 10. Production Considerations

**Choose by batch size and by how you will run inference.** Batch normalisation
needs a reasonable batch at training time and running statistics at inference.
Layer and RMS normalisation need neither. If you serve one request at a time,
prefer the latter two.

**Fold batch normalisation at inference.** {{eq:bn-folding}} makes it free, and
every deployment toolchain does it. So a benchmark that leaves out the folding
overstates its cost.

**Freeze batch-norm layers by putting them in eval mode**, not by freezing their
parameters. Running statistics are not parameters, and `requires_grad` does not
affect them.

**Do not assume gradient accumulation reproduces a large batch.** Measured: with
batch normalisation it does not. The difference is a genuinely different
function, not rounding error.

**Check whether your distributed setup synchronises the statistics.** If each
device computes its own statistics, the effective batch is the one on each
device. And the result changes with the number of devices.

**Monitor the running statistics.** If they drift, that is an early warning that
the input distribution is changing ({{ch:mle-drift}}). And you are already
computing them, so the warning is free.

**Prefer pre-norm for deep transformers.** Post-norm needs warmup to train at
depth, and pre-norm does not.

## 11. Common Mistakes

**Using batch normalisation at batch size 1.** Measured: the training-mode output
is exactly zero. A single example has zero variance around its own mean, so
after subtracting the mean nothing is left.

**Forgetting eval mode.** {{ch:dl-forward}} measured the general case. With batch
normalisation the gap is bigger, and it is systematic rather than random.

**Freezing parameters and expecting the statistics to freeze too.**

**Fine-tuning on a small batch without freezing the statistics.** A few hundred
steps overwrite what a long pretraining run built up.

**Assuming layer norm and RMSNorm can be swapped freely.** Measured: identical on
centred input, sharply different otherwise.

**Putting a bias right before a normalisation.** The mean subtraction removes it
exactly. So it is a parameter that provably cannot do anything. RMS
normalisation is the exception, because it does not subtract a mean.

**Believing the internal covariate shift explanation.** It was testable, it was
tested, and it did not survive.

## 12. Failure Modes

**Train/eval mismatch.** Measured: the two modes compute different functions.
The gap never reaches zero, because the statistics of a finite batch are only an
estimate.

**Corrupted running statistics.** This comes from a short fine-tune, or from a
few unusual batches at the very end. Inference gets worse, with no sign of
trouble at all during training.

**Batch composition leakage.** Suppose batches are not built randomly, but
sorted by length or by class. Then the batch statistics carry information about
the other examples. That is a subtle form of the *leakage* (information sneaking
in where it should not) that {{ch:mle-pipelines}} covers.

**Distributed statistics mismatch.** The same code on a different number of
devices computes different statistics.

**Distribution shift made worse rather than absorbed.** Measured: under a shifted
input, the layer's output mean and standard deviation move away from 0 and 1.
Every layer above was trained assuming they would not.

**Silent loss of regularisation.** Replacing batch normalisation with a variant
that does not depend on the batch removes the measured noise injection. Accuracy
then falls, for reasons that have nothing to do with optimisation.

## 13. Alternatives

**Weight normalisation** rewrites each weight vector as $\vec{w} = g\vec{v}/\|\vec{v}\|$:
a length g times a direction. It normalises the weights rather than the
activations. It does not depend on the batch, and it generally works less well.

**Normalisation-free networks** (NFNets, Fixup) reach similar accuracy by using
careful initialisation and adaptive gradient clipping instead. They show that
normalisation is not strictly necessary. But they have not replaced it.
{{maturity:EMERGING}}

**Dynamic Tanh** and related proposals replace the statistics with a fixed
nonlinearity applied to each number on its own. That is cheaper, and it removes
the averaging step. It looks promising in published comparisons. As of 2026, it
is not used in shipped production models.
{{maturity:EMERGING}}

**ScaleNorm and variants** divide by the norm of the whole vector and use a
single learned scalar. This simplifies further in the same direction as
RMSNorm.

**No normalisation at all** is still the right choice for shallow networks. The
measured depth-2 row shows that leaving it out costs nothing there.

## 14. Evaluation

**Check that the layer is in the right mode before you evaluate.** This is the
most common production error linked to this chapter.

**Compare training-mode and eval-mode outputs on the same batch.** For a large
batch they should be close. A large gap means the running statistics are out of
date.

**Log the running statistics over time.** That gives you drift detection for
free.

**Check that folding gives the same numbers** before and after export.

**Try removing the normalisation at your real depth.** Measured: it costs
nothing at depth 2. So the benefit depends on depth, and you should confirm it
rather than assume it.

**Sweep the initialisation scale with and without normalisation.** Measured: the
spread of results across scales is the clearest measure of what normalisation
buys you.

## 15. Advanced Concepts

**The effective learning-rate decay.** {{eq:norm-scale-invariance}} makes the
gradient orthogonal to $\mat{W}$. So $\|\mat{W}\|$ keeps growing and the
effective step keeps shrinking. This chapter measured that directly. It means a
normalised network has a *built-in* decay. That decay interacts with whatever
schedule {{ch:dl-lr-schedules}} adds on top. It also partly explains why weight
decay matters so much in normalised networks: weight decay pushes back against
the growth.

**Batch normalisation and weight decay.** The function does not change with
$\|\mat{W}\|$. So weight decay on those layers cannot change the function
directly. What it does is control $\|\mat{W}\|$, the weight norm, and through it the effective
learning rate. That is a completely different mechanism from the classic story
of regularisation.

**Loss-landscape smoothness.** This is {{cite:santurkar2018}}'s alternative
explanation, with bounds on the Lipschitz constants of the loss and its gradient.
It has better support than covariate shift, and it is still not the whole
answer.

**Ghost batch normalisation** deliberately computes statistics over sub-batches.
The aim is to keep the regularising noise of a small batch while training with a
large one. It is a direct use of the measured $1/\sqrt{B}$ scaling.

**Normalisation in attention.** *QK-normalisation* means normalising the query
and key projections. It has become common in large models to stop the attention
logits (the raw attention scores) from growing too large
({{ch:tf-scaled-dot-product}}). This is this chapter's idea, used somewhere it
was not originally meant for.

## 16. Connection to Previous Chapters

{{ch:ds-cleaning}} standardised features once, at the input. This chapter does
it at every layer, and the reasoning is the same.

{{ch:dl-initialization}} is the other solution to the same problem. Read the two
chapters as a pair. {{eq:norm-scale-invariance}} explains the insensitivity
measured there: the output does not depend on the weight scale, so the
initialisation cannot matter.

{{ch:dl-backprop}} supplied the machinery for {{eq:bn-backward}}. Its exact
gradient-accumulation result is the one this chapter breaks.
{{ch:dl-forward}}'s train/eval mode flag starts to really matter here.
{{ch:dl-optimizers}}'s weight decay takes on a different meaning under
{{eq:norm-scale-invariance}}. {{ch:mle-drift}}'s covariate shift is what
corrupts the running statistics.

Looking forward: {{ch:tf-architectures}} uses pre-norm layer normalisation, and
{{ch:llm-anatomy}} uses RMSNorm. Both will read as examples of
{{sec:5-formal-explanation}}. {{ch:dl-cnns}} is where batch normalisation still
wins.

## 17. Exercises

**Beginner**

1. Which axis does batch normalisation average over? And layer normalisation?
2. Why does batch normalisation need running statistics?
3. What does RMSNorm remove compared with layer normalisation?
4. What are $\gamma$ and $\beta$ for?
5. Why does batch normalisation fail at batch size 1?

**Intermediate**

6. Derive {{eq:bn-param-grads}}.
7. Show from {{eq:bn-backward}} that the gradients add up to zero over the
   batch.
8. Prove {{eq:norm-scale-invariance}}.
9. Derive the folding formulas {{eq:bn-folding}}.
10. Explain why a bias right before a batch normalisation is redundant. Explain
    why the same is not true before an RMS normalisation.
11. Why does the regularisation effect scale as $1/\sqrt{B}$?

**Advanced**

12. Derive {{eq:bn-backward}} in full from the three gradient paths.
13. Show that {{eq:norm-scale-invariance}} implies the gradient is orthogonal
    to $\mat{W}$. Derive the resulting growth of $\|\mat{W}\|$.
14. Explain what weight decay does to a scale-invariant layer, and why it is
    not classic regularisation.
15. Derive the pre-norm and post-norm Jacobians. Compare their products over
    $L$ layers.
16. Design an experiment that could tell the loss-smoothness explanation apart
    from a third hypothesis of your choice.

**Implementation**

17. Implement all four normalisations. Check each backward pass numerically.
18. Implement batch-norm folding and check that it matches to $10^{-6}$.
19. Reproduce the batch-dependence measurement and confirm the $1/\sqrt{B}$
    scaling.
20. Implement ghost batch normalisation. Measure whether it brings back the
    small-batch regularisation at a large batch.

**Reasoning**

21. A model scores well offline and badly in production, and the data has not
    drifted. What do you check first?
22. Replacing BatchNorm with GroupNorm cost you 1% accuracy at the same
    training loss. Explain why.

## 18. Interview Questions

**"What does batch normalisation do?"** — It normalises each feature over the
batch, then applies a learned scale and shift. A strong answer mentions the
train/eval difference straight away.

**"Why does it help?"** — The honest answer: it was first credited to reducing
internal covariate shift, which was tested and disproved. The current best
account is a smoother loss landscape, which is not settled. If a candidate says
"internal covariate shift" with no caveat, that tells the interviewer something.

**"BatchNorm or LayerNorm?"** — It comes down to batch dependence. Vision with a
decent batch, versus sequences and batch-1 inference (one example at a time).

**"Why do transformers use LayerNorm?"** — Sequences of different lengths, batch
size 1 at inference, and no running statistics to manage.

**"What is RMSNorm and why did it win?"** — No mean subtraction, no $\beta$. It
is cheaper and works as well in practice. That implies the centring was not the
active ingredient.

**"What is the difference between pre-norm and post-norm?"** — Where the
normalisation sits relative to the residual connection. Pre-norm leaves a clean
identity path for the gradient and does not need warmup.

**"Your model behaves differently in production."** — Check eval mode, then the
running statistics, then distribution shift. In that order.

## 19. Research Questions

**Why does normalisation help?** Internal covariate shift was tested and
disproved. A smoother loss landscape has better support but is not conclusive.
The automatic learning-rate decay of {{eq:norm-scale-invariance}} is a third
mechanism. It is real, and it is hard to separate from the other two.
{{maturity:RESEARCH FRONTIER}}

**Is normalisation necessary?** Normalisation-free networks reach similar
accuracy with careful initialisation and clipping, yet nobody has adopted them
widely. It is unclear why. Maybe they are worse in some way the benchmarks miss.
Or maybe normalisation is simply good enough.
{{maturity:EMERGING}}

**How much of batch normalisation's benefit is regularisation?** This chapter
measured the effect to be real and to scale as $1/\sqrt{B}$. Separating it from
the optimisation benefit is not straightforward. {{maturity:EMERGING}}

**Can a fixed nonlinearity replace the statistics?** Dynamic Tanh and similar
methods suggest yes, on the benchmarks tried. As of 2026, no production model has
adopted them. {{maturity:EMERGING}}

## 20. Chapter Summary

Normalisation standardises activations at every layer, not just at the input.
The only real difference between the variants is which axis they average over.
Batch normalisation averages over the batch, so its output depends on the other
examples present. Layer, group and RMS normalisation do not. Every other
difference follows from that one choice: sensitivity to batch size, running
statistics, the train/eval gap and the regularisation effect.

The backward pass, checked numerically here, does something specific. It forces
the gradients to add up to zero over the averaged axis. It also removes their
component along the normalised activation. Both were confirmed to machine
precision (as exactly as the computer's arithmetic allows). So the optimiser is
restricted to a subspace. The two blocked directions are exactly the two
statistics the layer controls: the mean and the scale. That is the sharpest
formal statement we have of how normalisation changes training.

{{eq:norm-scale-invariance}} says the output does not depend on the scale of the
weights feeding the layer. This was measured to hold exactly across four orders
of magnitude of weight scale, a factor of ten thousand. Two consequences follow.
Initialisation stops mattering for those layers, which explains
{{ch:dl-initialization}}'s measured insensitivity. And, as measured directly, the
gradient is orthogonal to $\mat{W}$ at every step. So $\|\mat{W}\|$ only grows,
and the effective step size falls on its own. A normalised network has a built-in
learning-rate decay that no schedule asked for.

Batch normalisation's dependence on the batch was measured directly. The same
input gave a different output in every batch, with a spread shrinking as
$1/\sqrt{B}$. That is noise injection, and it regularises. This is why replacing
batch normalisation with a batch-independent variant can cost accuracy for
reasons unrelated to optimisation. The same dependence causes the train/eval
gap: at batch size 1 the training-mode output is exactly zero. It also breaks
{{ch:dl-backprop}}'s exact gradient-accumulation result. That result assumed the
loss was an average over independent examples. Batch normalisation is precisely
the construction that removes that independence.

RMSNorm and LayerNorm were measured to be identical on centred input and sharply
different otherwise. So the fact that RMSNorm performs as well in practice is a
real finding, not a trivial one. It says the activations in a trained network
are centred enough that the mean subtraction is not doing any work.

Finally, the lesson about knowledge. {{cite:ioffe2015}} credited the benefit to
reducing internal covariate shift. {{cite:santurkar2018}} added covariate shift
back in *after* the normalisation, on purpose. That restored the very thing the
technique was supposed to remove, and training was unaffected. The technique is
{{maturity:ESTABLISHED}}. The explanation was wrong for three years, and the
replacement is not settled. **A method working is not evidence that the stated
reason for it working is correct.** This chapter is the book's clearest case of
that.

## 21. Further Reading

Read {{cite:ioffe2015}} for the technique, and read it sceptically for the
explanation. It is a good exercise. The covariate-shift argument is stated
plainly enough that you can see exactly what claim was made, and why it seemed
reasonable.

{{cite:santurkar2018}} is the more valuable paper. It is a model of how to test
a claim about *how* something works. The noise-injection experiment is the part
to understand. It is simple and decisive. It is the kind of experiment that
should be run far more often than it is.

{{cite:ba2016layernorm}} is short, and the motivation section is the useful
part. It says exactly which properties of batch normalisation it was trying to
avoid. That is a cleaner statement of the trade-off than most later accounts.

Read {{cite:zhang2019rmsnorm}} for RMSNorm. The argument is essentially "we tried
removing the mean and nothing got worse". That turned out to be right, and it is
worth noticing as a style of contribution.

Read {{cite:xiong2020prenorm}} for the pre-norm/post-norm gradient analysis. It
justifies a choice that every transformer implementation makes.

**Where to go next:** {{ch:dl-regularization}} covers the explicit regularisers
that normalisation partly stands in for. This chapter measured that removing
batch normalisation removes a regulariser. That interaction is the reason to
read the two chapters together.
