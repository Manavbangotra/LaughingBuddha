---
id: mm-classification
number: 119
part: XIII
tier: full
status: draft
requires: [mm-cv-fundamentals, dl-cnns, dl-normalization, dl-initialization,
           dl-optimizers]
provides: [degradation-problem, identity-embedding, residual-connection-mechanism,
           residual-variance-growth, bottleneck-block, unrolled-ensemble-view,
           recipe-versus-architecture, transfer-learning-baseline]
citations: [he2016resnet, krizhevsky2012, simonyan2015vgg, russakovsky2015ilsvrc,
            liu2022convnext, ioffe2015, dosovitskiy2021vit]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

1. State the **degradation problem** precisely. Say why it is about
   optimisation (the search for good weights), not about capacity or
   overfitting.
2. Write out the identity-embedding argument that makes degradation surprising.
3. Explain the two separate effects of the residual connection. Show, by
   measurement, that the one people usually quote is the smaller one.
4. Derive why the variance of a residual stream grows linearly with depth, and so
   why normalisation is not optional.
5. Say what {{cite:liu2022convnext}} showed about how much of the gap between
   transformers and convnets was really about architecture at all.

## 2. Why This Matters

Classification (sorting an image into one of a fixed set of labels) is the task
nobody deploys and everybody depends on. What you actually use is a
**backbone**. That is a stack of layers trained on classification and then reused
for something else. It might be the feature extractor under a detector, the
encoder under a segmenter, or the vision tower inside a VLM. Its architecture is
the one you inherit.

That architecture looks the way it does because of one experiment that came out
the wrong way. Adding layers to a plain deep network made it **worse on training
error**. Not test error. Worse test error would just be ordinary overfitting. It
got worse on training error, the very score the training process was trying to
push down. {{cite:he2016resnet}} named this *degradation*. The residual
connection was the response.

**This matters beyond history because the response turned out to be general.**
Transformers are residual. Diffusion denoisers (the models behind image
generators) are residual. Almost nothing you use in the rest of this book is
convolutional, yet everything you use is residual. So understanding *why* this
simple wire works is worth more than the architecture it first appeared in.

{{sec:9-practical-example}} reproduces degradation at a scale you can check. Then
it tests the standard explanation. Skip connections do improve gradient flow, but
only by a factor of **1.8** at depth 32. That small factor is being asked to
explain the difference between a network that learned the task and one that
mostly did not. The second listing isolates what else changed. At the start of
training, a plain stack has already destroyed its input. Ask it to learn the
*identity* (the function that returns its input unchanged), which it can represent
exactly. It ends up at **0.7173** relative error. The residual stack reaches
**0.0947**. In plain words: the plain network is about 72% off when asked simply
to copy its input, and the residual one is under 10% off.

{{maturity:ESTABLISHED}} Residual networks. {{maturity:MATURE}}
{{cite:liu2022convnext}}'s finding that much of the apparent gap between
architectures came from the training recipe.

## 3. Prerequisites

You need {{ch:mm-cv-fundamentals}} for the stack this chapter makes deeper, and
for {{eq:resolution-tension}}. You need {{ch:dl-cnns}} for the convolutional block.
You need {{ch:dl-normalization}} for batch normalisation; {{eq:residual-variance}}
shows it is essential, not a side detail. You need {{ch:dl-initialization}} for
why the starting weights are a design decision. And you need {{ch:dl-optimizers}}
for what "the optimiser cannot find it" means.

## 4. Intuitive Explanation

### The experiment that did not behave

For years, depth had been the lever that reliably worked.
{{cite:krizhevsky2012}} had 8 layers. {{cite:simonyan2015vgg}} showed that 16–19
was better. The obvious next step was more layers.

It stopped working. And it stopped working in a way that ruled out the two
comfortable explanations:

> **Not overfitting.** The *training* error was higher. Overfitting means low
> training error and high test error. This was high training error.
>
> **Not capacity.** A deeper network contains a shallower one. Take the 20-layer
> solution and add 36 layers that each just pass their input through unchanged.
> You now have a 56-layer network computing exactly the same function. So the
> set of functions the deeper model can represent *contains* the shallower
> model's solution.

So the deeper network is doing worse at a job it clearly could do. **The solution
exists, it can be reached, and the optimiser does not find it.** That is the
degradation problem. It is interesting because it is about *search*, not about
what the network can represent. Think of a bigger library that contains every
book in the smaller one, yet you keep failing to find the book you need.

### The fix is a wire

$$ \text{plain: } h_{\ell+1} = F(h_\ell) \qquad\longrightarrow\qquad \text{residual: } h_{\ell+1} = h_\ell + F(h_\ell) $$

In plain words: each block's output is its input plus whatever the block adds.
The "wire" carries the input straight past the block. It has no parameters. The
best way to see its effect is to ask what each kind of block must do **in order to
do nothing**:

| To compute the identity | plain block | residual block |
|---|---|---|
| what the weights must be | a specific structured matrix | **zero** |
| where initialisation starts | far from it | near it |
| where weight decay pulls | away from it | **toward it** |

(*Weight decay* is a common training rule that gently pulls all weights towards
zero.)

**In a plain stack, doing nothing is a skill that has to be learned. In a residual
stack, doing nothing is the default.** That changes what depth costs. Extra
residual layers start out harmless. So the optimiser can spend its effort deciding
whether they should do something useful, instead of stopping them from doing
damage.

{{sec:9-practical-example}} tests this directly. It asks both architectures to
learn the identity. The plain stack fails at it **even with only two layers**
(0.3123 relative error), while the residual stack reaches 0.0001.

### The explanation everyone gives, and why it is only half

The usual explanation is *vanishing gradients*. In a deep plain network the
learning signal (the gradient) gets smaller and smaller as it travels back to the
early layers. The skip gives the gradient a shortcut, so the early layers still
get a usable signal.

That is true, and it is not enough. {{sec:9-practical-example}} measures the
gradient at the first layer, with and without skips. The ratio is **1.8 at depth
32**. That is under a factor of two. Yet at that depth, the plain network's
training accuracy has collapsed from 0.751 to 0.553. A modest change in gradient
size is being asked to explain a large change in outcome.

**What else changed is the starting function.** At the start of training, a
residual network is roughly the identity plus some noise. A plain network is
roughly just noise. The second listing measures this. It looks at the
*correlation* (how closely two things move together, from 0 for unrelated to 1 for
identical) between an input coordinate and the matching output coordinate. It is
**0.0544** for a 32-layer plain stack and **0.3735** for the residual one. A plain
deep network has thrown its input away before training even begins. Every useful
solution must start by rebuilding a path back to it.

### What the skip costs

Nothing is free, and {{sec:9-practical-example}} shows the price. At depths 2 and
4, the *plain* network wins: 0.6193 training loss against 0.7760 (lower is
better). A residual stream piles up one branch's worth of variance at every
layer. So it must be scaled down or normalised. At shallow depth, that is
insurance you are paying for and do not need. **In the measurement, the crossover
is around depth 8.**

## 5. Formal Explanation

### 5.1 Degradation, stated

Let $\mathcal{H}_d$ be the set of functions a depth-$d$ network of a given width
can represent. Let $\hat{L}_d$ be the *training* loss the optimiser actually
reaches. The identity-embedding argument gives:

$$ \mathcal{H}_{d} \subseteq \mathcal{H}_{d'} \quad \text{for } d' > d $$ (eq:identity-embedding)

You get this by setting the extra layers to the identity. So
$\min_{f \in \mathcal{H}_{d'}} L(f)
\le \min_{f \in \mathcal{H}_{d}} L(f)$. In plain words: the *best possible*
training loss of a deeper network can never be worse than that of a shallower one.

Degradation is the observation that, in practice:

$$ \hat{L}_{d'} > \hat{L}_{d} \quad \text{for } d' > d $$ (eq:degradation)

**{{eq:identity-embedding}} and {{eq:degradation}} together are the whole
puzzle.** The gap between "best possible" and "actually reached" is the
optimiser's failure, and nothing else.

> **One caveat on {{eq:identity-embedding}} that people usually skip.** A ReLU
> layer computes $\max(Wh, 0)$. That equals $h$ at $W = I$ only when $h \ge 0$.
> Inside a network this holds, because activations after the first ReLU are never
> negative. So the argument is sound, but only *under that condition*.
> {{sec:9-practical-example}}'s second listing uses non-negative inputs on
> purpose, so the comparison stays fair.

### 5.2 The residual block

$$ h_{\ell+1} = h_\ell + F_\ell(h_\ell; \theta_\ell) $$ (eq:residual-block)

And here is the property that matters:

$$ \theta_\ell = 0 \;\Longrightarrow\; F_\ell \equiv 0 \;\Longrightarrow\; h_{\ell+1} = h_\ell $$ (eq:identity-is-default)

**{{eq:identity-is-default}} is the mechanism.** The identity is not a point the
optimiser has to search for. It is where the optimiser starts, and where
regularisation (rules like weight decay that discourage large weights) pushes it.

### 5.3 The gradient, and what it does and does not explain

Differentiate {{eq:residual-block}}:

$$ \frac{\partial h_{\ell+1}}{\partial h_\ell} = I + \frac{\partial F_\ell}{\partial h_\ell} \quad\Longrightarrow\quad \frac{\partial h_L}{\partial h_\ell} = \prod_{j=\ell}^{L-1}\left(I + \frac{\partial F_j}{\partial h_j}\right) $$ (eq:residual-gradient)

Multiply out the product, and one of the terms is simply $I$. That is a path from
the loss back to layer $\ell$ that passes through *no* Jacobians. (A *Jacobian*
is the matrix of derivatives of one layer; multiplying many of them together is
what makes gradients shrink or blow up.) For a plain network, the same quantity is
a bare product of Jacobians. It shrinks or explodes geometrically, like repeated
multiplication by 0.9 or by 1.1.

**This is the standard argument, and it is correct.** What
{{sec:9-practical-example}} adds is a size. The measured gradient ratio at the
first layer, at depth 32, is 1.8. So the benefit of {{eq:residual-gradient}} is
real but modest. On its own, it cannot explain the large gap in outcomes.

### 5.4 The unrolled ensemble

Now expand the forward version of {{eq:residual-gradient}} over $L$ blocks. You
get $2^L$ terms, one for each subset of blocks:

$$ h_L = h_0 + \sum_{\ell} F_\ell(\cdot) + \sum_{\ell < m} F_m(F_\ell(\cdot)) + \cdots $$ (eq:unrolled-ensemble)

So a residual network behaves like an **ensemble of exponentially many paths of
different depths**, most of them short. (An *ensemble* is a group of models whose
answers are combined.) This explains an odd fact seen in practice. Delete one
block from a trained ResNet, and its output barely changes. Delete one layer from
a plain network, and it breaks completely. The short paths carry most of the
signal, so no single block is essential. It is like a city with many roads: close
one street and traffic finds another way.

### 5.5 Variance, and why normalisation is not optional

Assume $\operatorname{Var}[F_\ell(h)] \approx \sigma_F^2$, roughly independent
from block to block. Then from {{eq:residual-block}}:

$$ \operatorname{Var}[h_L] \approx \operatorname{Var}[h_0] + L\,\sigma_F^2 \quad\Longrightarrow\quad \|h_L\| \sim \sqrt{L} $$ (eq:residual-variance)

**The residual stream grows without limit as depth grows.** At depth 32 that is a
factor of ~6 in scale. In the first draft of {{sec:9-practical-example}}'s code,
it *overflowed*: the numbers grew too large for the computer to store. The fixes
are the same up to constants. One is normalisation inside the branch
({{cite:ioffe2015}}), which is what a real ResNet does. The other is scaling the
branch by $1/\sqrt{L}$, which is what the listing does in one line.

So the residual connection and normalisation are **not two independent tricks**.
The first creates a problem that the second solves. A residual network without
normalisation is not a simpler version. It is one that blows up.

### 5.6 The bottleneck block

Depth is cheap only if each block is cheap. For width $C$, a $3\times3$ block
costs $9C^2$ per position. The *bottleneck* block splits it into three steps: a
$1\times1$ convolution down to a smaller width, a $3\times3$ at the reduced width
$C/r$, and a $1\times1$ back up:

$$ \text{cost} = \frac{C^2}{r} + \frac{9C^2}{r^2} + \frac{C^2}{r} \;\approx\; C^2\left(\frac{2}{r} + \frac{9}{r^2}\right) $$ (eq:bottleneck-cost)

At $r = 4$: $0.5 + 0.56 = 1.06\,C^2$ against $9C^2$. That is an **8.5× saving**.
It is what made depths of 50, 101, and 152 affordable. In plain words: you squeeze
the data through a narrow pipe for the expensive step, then widen it again.

## 6. Mathematical Foundation

### 6.1 Why the plain stack loses its input

Model each plain layer as a random projection followed by *rectification* (ReLU,
which sets negative values to zero). ReLU zeroes about half its inputs. So at each
layer, the remaining correlation between an input coordinate and its matching
output coordinate gets multiplied by some $\rho < 1$:

$$ \text{corr}_L \approx \rho^{L} \quad\text{(geometric decay)} $$ (eq:signal-decay)

In a residual stack, {{eq:residual-block}} keeps $h_0$ as an explicit added term.
So the correlation cannot fall below the identity path's share of the variance:

$$ \text{corr}^{\text{res}}_L \gtrsim \sqrt{\frac{\operatorname{Var}[h_0]}{\operatorname{Var}[h_0] + L\sigma_F^2}} \sim \frac{1}{\sqrt{L}} $$ (eq:signal-survival)

**Geometric decay against $1/\sqrt{L}$ decay.** Both fall. Only one falls fast
enough to matter. Geometric decay is like halving again and again. The other is a
slow, gentle slide. {{sec:9-practical-example}} measures the plain stack going
0.0870 → 0.0544 over depths 2→32, and the residual stack going 0.7308 → 0.3735. At
depth 32 the residual stack keeps **seven times more** signal.

### 6.2 The identity-learning task, worked

At depth $d$, a plain stack must find $W_\ell \approx I$ at every layer *at the
same time*. To first order, the error of the whole chain is the sum of the errors
of each layer. So a fixed accuracy $\epsilon$ per layer gives a total error of
$\approx d\,\epsilon$. Errors pile up linearly with depth.

A residual stack only has to push $\theta_\ell \to 0$. With the
$1/\sqrt{d}$ scaling on each branch, its total error is:

$$ \left\|\sum_{\ell} \tfrac{1}{\sqrt{d}} F_\ell\right\| \approx \sqrt{d}\cdot\tfrac{1}{\sqrt{d}}\,\|F\| = \|F\| $$ (eq:residual-identity-error)

That does *not depend on depth*, as long as each $\|F_\ell\|$ shrinks equally.
The measurement is not quite that clean. It goes from 0.0001 at depth 2 up to
0.0947 at 32, because a fixed training budget is being spread over more
parameters. But the contrast with the plain stack's 0.3123 → 0.7173 is the one the
theory predicts.

> **MATH NOTE:** {{eq:residual-identity-error}} explains why the residual column
> gets worse *gently* rather than not at all. There, it is the training budget,
> not the architecture, that makes depth 32 worse than depth 2. That is a
> different and much milder failure than the plain stack's. In the plain stack the
> error grows because the problem itself got harder.

### 6.3 Reading {{cite:liu2022convnext}}'s result correctly

When ViTs (vision transformers) beat ResNets, the comparison changed several
things at once: the architecture, the optimiser, the data augmentation, the
regularisation, and the number of epochs (passes over the data).
{{cite:liu2022convnext}} kept the recipe fixed. It then updated a ResNet one
change at a time until it matched Swin Transformers.

$$ \Delta_{\text{observed}} = \Delta_{\text{architecture}} + \Delta_{\text{recipe}} $$ (eq:recipe-versus-architecture)

The step-by-step test assigns much of $\Delta_{\text{observed}}$ to the second
term, the recipe. **The general lesson is about clean experiments**, not about
convolutions. If a comparison changes the training recipe along with the
architecture, it measures the sum of both effects. Then it reports that sum as if
it were all architecture. It is like comparing two cooks while giving one of them
better ingredients.

## 7. Internal Mechanics

```mermaid {#fig:residual-block caption="The block, and the two things the wire changes. The identity path makes doing nothing free (eq:identity-is-default) and gives the gradient a Jacobian-free route back (eq:residual-gradient). It also makes the stream's variance grow with depth (eq:residual-variance), which is why the normalisation inside the branch is structural rather than decorative."}
flowchart LR
    H["h"] --> N1["norm"] --> C1["1x1 conv<br/>C -> C/4"] --> A1["ReLU"]
    A1 --> C2["3x3 conv<br/>C/4"] --> A2["ReLU"] --> C3["1x1 conv<br/>C/4 -> C"]
    C3 --> ADD(("+"))
    H -->|"identity path:<br/>no weights, no Jacobian"| ADD
    ADD --> OUT["h + F(h)"]
    C3 -.->|"branch variance adds<br/>every block"| ADD
```

### 7.1 The stages, and where the backbone is cut

A ResNet has four *stages*. Each stage is a run of blocks at one resolution.
Between stages, the width and height halve and the channels double
({{eq:feature-map-cost}}). What matters for later tasks is **which stage you
tap**, meaning which stage's output you take as features:

| Tap | Resolution | Receptive field | Used by |
|---|---|---|---|
| stage 2 | /8 | small | small-object detection, segmentation detail |
| stage 3 | /16 | medium | the usual detection default |
| stage 4 | /32 | large | classification, global context |
| after pool | 1×1 | whole image | a classifier head only |

(Here "/8" means the feature map is one eighth of the input's width and height.)

**The global pool of {{eq:pooling-invariance}} is where the *where* is thrown
away.** Every task in the rest of this part either taps the network before that
point, or rebuilds what it threw away.

### 7.2 Where the projection shortcut goes

{{eq:residual-block}} needs $h_\ell$ and $F(h_\ell)$ to have the same shape. That
fails at the boundaries between stages, where the channels double and the
resolution halves. The standard fix is a $1\times1$ convolution with stride 2 on
the shortcut. Note that this **breaks {{eq:identity-is-default}} at exactly those
blocks**. The downsampling blocks are the ones that must learn something. All the
others are free to do nothing.

### 7.3 Transfer learning, and the honest version

The whole reason anyone trains on ImageNet is to reuse the result. This is called
*transfer learning*. Two facts about it are usually claimed rather than measured:

- **Early layers transfer almost everywhere.** Edges and textures are not special
  to ImageNet.
- **Late layers transfer only to similar domains.** A stage-4 feature is a summary
  built to tell 1000 classes apart. On X-rays or satellite images, it may be worse
  than starting from random weights, given enough data.

The practical rule follows. **Fine-tune from the top down.** Treat "how many
stages to unfreeze" (allow to keep training) as a hyperparameter. Set it by how far
your domain is from {{cite:russakovsky2015ilsvrc}}'s.

## 8. Implementation

```python {tier=A name=degradation-not-vanishing}
"""The degradation problem, and why "vanishing gradients" is the wrong diagnosis.

cite:he2016resnet's motivating observation is easy to state and easy to
misremember. Adding layers to a plain deep network made it worse -- not on test
error, which would be overfitting, but on TRAINING error, which cannot be.

That rules out capacity. A deeper network can express everything a shallower one
can: set the extra layers to the identity and you have the shallower network
exactly (eq:identity-embedding). So the deeper model's higher training loss is a
statement about OPTIMISATION, not about what the architecture can represent.

This listing reproduces degradation on a task small enough to check, and measures
the gradient at the same time -- because if vanishing gradients were the whole
story, the gradient measurement would show it.
"""
import numpy as np

rng = np.random.default_rng(11)

D_IN, WIDTH, N_CLASS = 24, 32, 4
N_TRAIN = 4000
EPOCHS, BATCH, LR = 40, 64, 0.05


def teacher_data(n):
    """A fixed random two-layer teacher, so the task is definitely learnable by
    a small network and any failure is the optimiser's."""
    g = np.random.default_rng(0)
    A = g.normal(size=(D_IN, 16)) / np.sqrt(D_IN)
    B = g.normal(size=(16, N_CLASS)) / 4
    X = rng.normal(size=(n, D_IN))
    y = (np.maximum(X @ A, 0) @ B).argmax(axis=1)
    return X, y


class Net:
    def __init__(self, depth, residual):
        self.depth, self.residual = depth, residual
        # A residual stream accumulates one branch's variance per layer, so its
        # scale grows like sqrt(depth) and a deep stack overflows
        # (eq:residual-variance). A real ResNet controls this with normalisation
        # inside the branch; scaling the branch by 1/sqrt(depth) does the same
        # job in one line. It is not optional -- without it, depth 32 diverges.
        self.scale = 1.0 / np.sqrt(depth) if residual else 1.0
        self.Win = rng.normal(scale=np.sqrt(2 / D_IN), size=(D_IN, WIDTH))
        self.W = [rng.normal(scale=np.sqrt(2 / WIDTH), size=(WIDTH, WIDTH))
                  for _ in range(depth)]
        self.b = [np.zeros(WIDTH) for _ in range(depth)]
        self.Wout = rng.normal(scale=np.sqrt(2 / WIDTH), size=(WIDTH, N_CLASS))
        self.bout = np.zeros(N_CLASS)

    def forward(self, X):
        self.hs, self.zs = [], []
        h = np.maximum(X @ self.Win, 0)
        self.x = X
        for W, b in zip(self.W, self.b):
            self.hs.append(h)
            z = h @ W + b
            self.zs.append(z)
            a = np.maximum(z, 0)
            # The ONLY difference between the two architectures.
            h = h + self.scale * a if self.residual else a
        self.hlast = h
        return h @ self.Wout + self.bout

    def backward(self, g, lr):
        gWout, gbout = self.hlast.T @ g, g.sum(axis=0)
        gh = g @ self.Wout.T
        first_grad = None
        for i in reversed(range(self.depth)):
            ga = gh * self.scale                # residual: identity path carries gh
            gz = ga * (self.zs[i] > 0)
            gW = self.hs[i].T @ gz
            gb = gz.sum(axis=0)
            gh = gz @ self.W[i].T + (gh if self.residual else 0)
            self.W[i] -= lr * gW
            self.b[i] -= lr * gb
            if i == 0:
                first_grad = float(np.linalg.norm(gW))
        self.Wout -= lr * gWout
        self.bout -= lr * gbout
        return first_grad


def softmax_ce(logits, y):
    z = logits - logits.max(axis=1, keepdims=True)
    p = np.exp(z); p /= p.sum(axis=1, keepdims=True)
    loss = -np.log(p[np.arange(len(y)), y] + 1e-12).mean()
    g = p.copy(); g[np.arange(len(y)), y] -= 1
    return loss, g / len(y)


X, y = teacher_data(N_TRAIN)

print(f"{N_TRAIN} training points, width {WIDTH}, {EPOCHS} epochs. Every number "
      f"below is\nTRAINING performance -- no test set is involved, so nothing "
      f"here is overfitting.\n")
print(f"{'depth':>7}{'plain loss':>13}{'plain acc':>12}{'':>4}"
      f"{'residual loss':>15}{'residual acc':>14}{'':>4}{'grad ratio':>12}")
print("-" * 82)

rows = {}
for depth in (2, 4, 8, 16, 32):
    out = {}
    for residual in (False, True):
        rng2 = np.random.default_rng(11)
        globals()['rng'] = rng2
        net = Net(depth, residual)
        gnorm = []
        for ep in range(EPOCHS):
            order = rng2.permutation(N_TRAIN)
            for s in range(0, N_TRAIN, BATCH):
                b = order[s:s + BATCH]
                logits = net.forward(X[b])
                _, g = softmax_ce(logits, y[b])
                fg = net.backward(g, LR)
                if ep == 0:
                    gnorm.append(fg)
        logits = net.forward(X)
        loss, _ = softmax_ce(logits, y)
        acc = float((logits.argmax(axis=1) == y).mean())
        out[residual] = (loss, acc, float(np.mean(gnorm)))
    rows[depth] = out
    ratio = out[True][2] / max(out[False][2], 1e-12)
    print(f"{depth:>7}{out[False][0]:>13.4f}{out[False][1]:>12.3f}{'':>4}"
          f"{out[True][0]:>15.4f}{out[True][1]:>14.3f}{'':>4}{ratio:>12.1f}")

p2, p32 = rows[2][False], rows[32][False]
r2, r32 = rows[2][True], rows[32][True]
print(f"""
Read the plain columns downward first, and remember these are TRAINING numbers.
Loss falls from {p2[0]:.4f} at depth 2 to {rows[4][False][0]:.4f} at depth 4 --
depth is helping -- and then reverses, rising to {p32[0]:.4f} at depth 32 with
training accuracy down to {p32[1]:.3f}. The deep model is not overfitting. It
never fitted. It is worse at the task it was directly optimised on.

That single observation is what makes degradation interesting, and it is why
"deeper is harder to train" is an incomplete explanation. Consider what the
depth-32 network could do: set twenty-four of its layers to the identity and it
becomes the depth-8 network exactly (eq:identity-embedding). The solution is
inside the hypothesis space, it is reachable, and the optimiser does not find it.
The failure is in the SEARCH, not in the space.

The residual columns are the same task, width, optimiser and epoch count, with
one line different. Loss at depth 32 is {r32[0]:.4f} against the plain network's
{p32[0]:.4f}, and accuracy holds at {r32[1]:.3f} against {p32[1]:.3f}. The
residual column is nearly FLAT in depth, which is the real claim: it is not that
skips make deep networks better, it is that they stop depth from making things
worse.

Now read the top two rows, because they are the part an enthusiastic account
would omit. At depth 2 and depth 4 the plain network WINS -- {rows[4][False][0]:.4f}
against {rows[4][True][0]:.4f}. Residual connections are not free: the branch is
scaled down to keep the stream stable, so at shallow depth the architecture is
paying for insurance it does not need. The crossover here is around depth 8, and
below it the skip is a small cost rather than a benefit.

Finally the gradient ratio column, where the usual explanation gets tested rather
than repeated. It reports how much larger the first layer's gradient is with skips
than without, early in training. It rises with depth, so skips do improve gradient
flow and the vanishing-gradient story is not wrong.

It is just too small to be the whole story. At depth 32 the ratio is only
{rows[32][True][2] / rows[32][False][2]:.1f} -- less than a factor of two -- while
the outcome gap is the difference between a network that learned the task and one
that mostly did not. A modest change in gradient magnitude is being asked to
explain a large change in result, and it cannot.

What the skip also changes is WHICH FUNCTION IS EASY. In a plain layer the
identity is a particular setting of the weights that has to be found. In a
residual block the identity is what you get when the weights are ZERO -- which is
where initialisation starts and where weight decay pulls (eq:identity-is-default).
The optimiser no longer has to discover how to do nothing.

So the residual connection fixes two things at once, and the one usually quoted
is the smaller one.""")
```

The first listing shows *that* the skip helps, and that the usual reason is too
small to explain it. The second isolates *what else* the skip changed.

```python {tier=A name=identity-is-the-default}
"""Why the identity is hard for a plain stack and free for a residual one.

The previous listing showed degradation and showed that gradient magnitude does
not fully explain it. This one isolates the mechanism by giving both
architectures the easiest possible task: reproduce your input.

The identity is the function eq:identity-embedding says a deep network must be
able to express in order for depth to be harmless. Measuring how hard each
architecture finds it separates "can represent" from "can find", which is the
distinction the degradation result turns on.

One detail makes the comparison fair. A ReLU layer computes max(Wh, 0), which
equals h at W = I only when h is non-negative -- so the inputs here are
non-negative, exactly as they would be inside a network after the first
activation. Both architectures can therefore represent the identity EXACTLY, and
any difference in the result is the optimiser's.
"""
import numpy as np

WIDTH = 48
DEPTHS = (2, 4, 8, 16, 32)
N = 384
STEPS, LR = 600, 0.01


def stack_forward(X, Ws, residual, scale):
    h, hs, zs = X, [], []
    for W in Ws:
        hs.append(h)
        z = h @ W
        zs.append(z)
        a = np.maximum(z, 0)
        h = h + scale * a if residual else a
    return h, hs, zs


def init(depth, g):
    return [g.normal(scale=np.sqrt(2 / WIDTH), size=(WIDTH, WIDTH))
            for _ in range(depth)]


def signal_survival(residual, depth, trials=10):
    """At INITIALISATION, how much of the input is still present in the output?

    Mean absolute correlation between an input coordinate and the matching
    output coordinate -- a direct measure of whether the stack has destroyed its
    input before training even starts (eq:signal-decay, eq:signal-survival).
    """
    out = []
    for t in range(trials):
        g = np.random.default_rng(100 + t)
        X = np.abs(g.normal(size=(N, WIDTH)))
        scale = 1.0 / np.sqrt(depth) if residual else 1.0
        Y, _, _ = stack_forward(X, init(depth, g), residual, scale)
        Xc, Yc = X - X.mean(0), Y - Y.mean(0)
        den = np.sqrt((Xc ** 2).sum(0) * (Yc ** 2).sum(0)) + 1e-12
        out.append(float(np.abs((Xc * Yc).sum(0) / den).mean()))
    return float(np.mean(out))


def learn_identity(residual, depth, seed=5):
    """Train the stack to output its input, under an identical budget for both.
    Reported as relative error, so 1.0 means 'no better than predicting zero'.

    Adam rather than plain SGD, deliberately. Gradient magnitudes differ by
    orders of magnitude across these depths, so a single fixed learning rate
    would be testing step-size tuning rather than architecture. An adaptive
    optimiser removes that confound -- and makes the result stronger, since the
    plain stack fails even when the optimiser is choosing its own scale.
    """
    g = np.random.default_rng(seed)
    X = np.abs(g.normal(size=(N, WIDTH)))
    Ws = init(depth, g)
    scale = 1.0 / np.sqrt(depth) if residual else 1.0
    m = [np.zeros_like(W) for W in Ws]
    v = [np.zeros_like(W) for W in Ws]
    b1, b2, eps = 0.9, 0.999, 1e-8
    for t in range(1, STEPS + 1):
        Y, hs, zs = stack_forward(X, Ws, residual, scale)
        gh = 2.0 * (Y - X) / N
        grads = [None] * depth
        for i in reversed(range(depth)):
            ga = gh * scale if residual else gh
            gz = ga * (zs[i] > 0)
            grads[i] = hs[i].T @ gz
            # Backpropagate through the ORIGINAL weights before updating them.
            gh = gz @ Ws[i].T + (gh if residual else 0)
        for i in range(depth):
            m[i] = b1 * m[i] + (1 - b1) * grads[i]
            v[i] = b2 * v[i] + (1 - b2) * grads[i] ** 2
            mh = m[i] / (1 - b1 ** t)
            vh = v[i] / (1 - b2 ** t)
            Ws[i] -= LR * mh / (np.sqrt(vh) + eps)
    Y, _, _ = stack_forward(X, Ws, residual, scale)
    return float(np.linalg.norm(Y - X) / np.linalg.norm(X))


print(f"width {WIDTH}, {STEPS} gradient steps, identical budget for both.")
print("Inputs are non-negative, so BOTH architectures can represent the "
      "identity exactly.\n")
print(f"{'depth':>7}{'signal at init':>28}{'':>4}"
      f"{'identity error after training':>32}")
print(f"{'':>7}{'plain':>14}{'residual':>14}{'':>4}{'plain':>16}{'residual':>16}")
print("-" * 76)

res = {}
for d in DEPTHS:
    sp, sr = signal_survival(False, d), signal_survival(True, d)
    ip, ir = learn_identity(False, d), learn_identity(True, d)
    res[d] = (sp, sr, ip, ir)
    print(f"{d:>7}{sp:>14.4f}{sr:>14.4f}{'':>4}{ip:>16.4f}{ir:>16.4f}")

d0, dN = DEPTHS[0], DEPTHS[-1]
print(f"""
The left pair is measured before a single gradient step, and it is the cleaner of
the two results. In a plain stack the correlation between an input coordinate and
the matching output coordinate decays with depth -- {res[d0][0]:.4f} at depth
{d0} down to {res[dN][0]:.4f} at depth {dN}. Each layer mixes and rectifies, and
after enough layers the output retains almost no coordinate-wise trace of the
input.

The residual stack starts far higher and decays far more slowly:
{res[d0][1]:.4f} at depth {d0}, {res[dN][1]:.4f} at depth {dN}. The reason is
structural rather than statistical -- the identity path is a TERM IN THE SUM, so
whatever the branches compute, the input is still literally present in the
output. A residual network at initialisation is the identity plus noise; a plain
network at initialisation is noise.

That reframes what depth costs. A plain deep network has to LEARN to preserve
information that its own architecture destroyed by construction. Its optimiser
starts from a function that has thrown the input away, and every useful solution
begins by rebuilding a path back to it.

The right pair puts a number on the consequence, and the comparison is a fair one
because the inputs are non-negative: max(Ih, 0) = h, so a plain stack CAN be the
identity, with W = I at every layer. Asked to find it under a fixed budget, the
plain stack sits at {res[dN][2]:.4f} at depth {dN}, having got worse at every
step down the table, while the residual stack reaches {res[dN][3]:.4f} -- a
factor of {res[dN][2] / res[dN][3]:.1f} between them. Note the plain stack's
depth-2 figure, {res[2][2]:.4f}: it does not find the identity even when there
are only two layers to coordinate.

Nothing separates them but where they start. The residual stack reaches the
identity by driving its branch weights toward ZERO, and zero is where
initialisation already is and where weight decay pulls
(eq:identity-is-default). The plain stack has to find a specific, structured
matrix at every one of {dN} layers simultaneously, through {dN} layers of
rectification, with a gradient that has crossed all of them.

So the two architectures are not competing on capacity -- eq:identity-embedding
holds for both here, by construction. They are competing on where they start and
on what the optimiser must undo. That is why the fix is a wire rather than a
layer, why it costs no parameters, and why it turned out to matter for
transformers and diffusion models too, none of which are convolutional and all of
which are residual.""")
```

## 9. Practical Example

**Degradation, reproduced.** The plain network's training loss falls from 0.7441
at depth 2 to **0.6193** at depth 4. So far, depth is helping. Then it reverses.
It reaches **1.0308** at depth 32, and training accuracy drops from 0.751 to
**0.553**.

These are training numbers. **Nothing here is overfitting.** And because of
{{eq:identity-embedding}}, nothing here is about capacity either. The depth-32
network could turn into the depth-4 network by setting twenty-eight layers to the
identity. The solution is in the space, and the optimiser does not find it.

The residual column is nearly **flat**: 0.8186, 0.7760, 0.7363, 0.7352, 0.7563
across depths 2 to 32. That leads to the accurate claim: **skips do not make deep
networks better, they stop depth from making things worse.**

> **IMPORTANT:** The top two rows are what an over-excited account leaves out. At
> depth 4 the *plain* network wins, 0.6193 against 0.7760.
> {{eq:residual-variance}} says the residual stream must be scaled or normalised.
> At shallow depth, that is insurance you pay for and do not need. **The crossover
> is around depth 8.** A residual connection is not always the right choice. It
> is the right choice when you are going deep.

**And the standard explanation is too small.** The gradient ratio is the
first-layer gradient with skips divided by the one without. It rises with depth to
**1.8 at depth 32**. That is real, it points the right way, and it is under a
factor of two. Yet it is being asked to explain the difference between 0.553 and
0.685 training accuracy. {{eq:residual-gradient}} is correct, and not enough.

**What else changed, measured.** At the start, before any training, the
correlation between an input coordinate and its matching output coordinate is
**0.0544** for a 32-layer plain stack. For the residual one it is **0.3735**. That
is seven times more signal kept. It is exactly the contrast between geometric
decay and $1/\sqrt{L}$ decay in {{eq:signal-decay}} and {{eq:signal-survival}}.

**A plain deep network has thrown its input away before training begins.** Every
useful solution must start by rebuilding a path back to it.

Now ask both to learn the identity. The inputs are non-negative, so
{{eq:identity-embedding}} holds exactly for both and the comparison is fair. The
plain stack reaches **0.7173** relative error at depth 32. The residual stack
reaches **0.0947**. That is a factor of **7.6**. And the plain stack scores
**0.3123 at depth two**. It fails to find the identity with only two layers to
coordinate, even using Adam, an optimiser that picks its own step size.

So the two architectures are not competing on capacity. **They are competing on
where they start, and on what the optimiser has to undo.** That is why the fix is
a wire and costs no parameters. It is also why it turned out to matter for
transformers and diffusion models. None of those are convolutional, and all of
them are residual.

## 10. Production Considerations

**Do not train a backbone yourself.** Start from pretrained weights unless your
domain is truly far from natural photos. Even then, measure the pretrained
baseline first.

**Fine-tune from the top down.** Unfreeze stage 4 first, then stage 3. Treat how
deep you go as a hyperparameter, chosen by how far your domain is from the
original one.

**Match the preprocessing exactly** ({{ch:mm-cv-fundamentals}}). Mismatches fail
silently and cost a few points.

**Never use a residual network without normalisation.**
{{eq:residual-variance}} is not a small detail. The listing overflowed at depth
32 before the branch scaling was added.

**Choose the tap point on purpose**, not by habit. Use stage 3 for detection. Add
stage 2 if small objects matter. Never tap after the global pool if you need
position.

**Watch for train/eval batch-norm skew.** Batch normalisation uses statistics from
the current batch during training, and stored running averages during evaluation.
These two drift apart when batches are small or when the data shifts. It shows up
as a puzzling gap between training and test scores that is not overfitting.

**Report the training recipe with every architecture comparison**
({{eq:recipe-versus-architecture}}). Otherwise you are reporting the sum of the
two effects.

## 11. Common Mistakes

**Calling degradation overfitting.** The training error went up, not just the test
error.

**Believing residual connections are only about vanishing gradients.** The
measured ratio is 1.8 at depth 32.

**Adding skips to a shallow network** and expecting a gain. The measurement says
they cost a little at depth 4.

**Removing normalisation from a residual stack** "to simplify".

**Comparing architectures that were trained with different recipes.**

**Fine-tuning every layer on a small dataset.** This destroys the general early
features that were the reason to transfer in the first place.

**Reading ImageNet accuracy as general skill at seeing.**
{{cite:russakovsky2015ilsvrc}} measured one particular collection of images.

## 12. Failure Modes

**Degradation.** Symptom: deeper is worse *on training loss*. Cause: no residual
path, or one broken by projection shortcuts at every block.

**Residual explosion.** Symptom: NaNs ("not a number" errors) after a few steps in
a deep stack. Cause: {{eq:residual-variance}} without normalisation.

**Dead stage.** Symptom: all the branches in one stage collapse to output near
zero. Because of {{eq:identity-is-default}}, the network still works. It has just
become shallower. Detect this by logging the size of each branch's output per
stage.

**Batch-norm distribution skew.** Symptom: excellent training accuracy, poor
evaluation accuracy, and regularisation does not help.

**Transfer failure on distant domains.** Symptom: starting from pretrained weights
is no better than starting from random ones. Diagnose it by comparing *linear
probes* (a simple classifier trained on top of frozen features) against full
fine-tuning.

**Resolution mismatch at fine-tune time.** Symptom: a backbone trained at 224
does worse at 384, or the other way round. The receptive field changed relative to
the size of objects ({{ch:mm-cv-fundamentals}}).

## 13. Alternatives

| Alternative | What it trades | When it wins |
|---|---|---|
| plain deep CNN | trainability past ~20 layers | never, now |
| DenseNet-style concatenation | memory for feature reuse | small-data regimes |
| ConvNeXt ({{cite:liu2022convnext}}) | nothing much — a modernised ResNet | when you want a convnet with transformer-era recipe |
| ViT ({{ch:mm-vit}}) | the convolutional prior | large data or strong pretraining |
| self-supervised backbone | label supervision | dense tasks; see {{ch:mm-clip}} |
| train from scratch | pretraining's head start | domains far from natural images, with enough data |

**The third row is the one to take seriously as a default.**
{{cite:liu2022convnext}} showed that a ResNet trained with a modern recipe is
competitive. So "use a transformer" is a decision about how much data you have,
not about which is correct. {{ch:mm-vit}} makes that precise.

## 14. Evaluation

**Report training loss when you study depth.** Degradation does not show up in
test metrics alone.

**Report the recipe.** See {{eq:recipe-versus-architecture}}.

**Use linear probes on frozen features.** They measure how good the learned
features are, separately from how well the model can be fine-tuned. The two answer
different questions.

**Evaluate on your own data, not ImageNet.** Accuracy on
{{cite:russakovsky2015ilsvrc}} predicts transfer imperfectly, and predicts your
domain even worse.

**Measure accuracy per class and per object size.** The overall top-1 score hides
both the *long tail* (rare classes) and the resolution effects from
{{ch:mm-cv-fundamentals}}.

## 15. Advanced Concepts

**The unrolled-ensemble view.** {{maturity:MATURE}} {{eq:unrolled-ensemble}}
explains why deleting a block from a trained ResNet barely matters, while deleting
a layer from a plain network is fatal. The short paths carry most of the signal.
*Stochastic depth*, which randomly skips blocks during training, makes deliberate
use of exactly this.

**Normalisation and the residual connection are one design.**
{{maturity:ESTABLISHED}} {{eq:residual-variance}} means the first creates the
problem that the second solves. The debate over *pre-norm* versus *post-norm*
(normalising before or after the branch) is the same argument that governs
whether a transformer trains stably. It is this equation with the normalisation
moved.

**Identity is the right default beyond vision.** {{maturity:ESTABLISHED}}
{{eq:identity-is-default}} is why transformers, diffusion U-Nets and state-space
models are all residual. **The wire spread everywhere; the convolution did not.**

**Recipe as a confound.** {{maturity:MATURE}} A *confound* is a hidden factor
that changes along with the one you are studying. {{cite:liu2022convnext}}'s
method, changing one thing at a time and reporting the table, is worth more than
its conclusion. It applies to every architecture comparison in this book.

**Scaling depth versus width.** {{maturity:EMERGING}} {{eq:bottleneck-cost}}
makes depth affordable, but the returns are not equal. Past a certain point, extra
width and resolution buy more than extra depth. The best trade depends on what the
task needs from {{eq:erf-worked}}. In practice it is usually decided by habit, not
by measurement.

## 16. Connection to Previous Chapters

This chapter makes the stack from {{ch:mm-cv-fundamentals}} deep, and
{{eq:erf-worked}} is why depth was wanted in the first place.
{{eq:residual-variance}} shows that the batch norm from {{ch:dl-normalization}} is
required by the structure, not just a training aid. {{ch:dl-initialization}}
supplies the starting point that {{eq:identity-is-default}} takes advantage of.
And {{ch:dl-optimizers}} describes the search whose failure {{eq:degradation}} is
about.

Looking forward: {{ch:mm-detection}} and {{ch:mm-segmentation}} use this backbone
and spend their architectures recovering the position it threw away.
{{ch:mm-vit}} replaces the backbone but keeps the residual wire. And every
transformer in {{part:07}} was already using {{eq:residual-block}} without calling
it that.

## 17. Exercises

1. Prove {{eq:identity-embedding}} for a ReLU network. State the condition on the
   activations that makes it valid.
2. Derive {{eq:residual-gradient}}. Point out the term that is missing in a plain
   network.
3. Derive {{eq:residual-variance}} and compute the stream's scale at depth 100.
   Where should normalisation go to keep it bounded?
4. In `degradation-not-vanishing`, remove the branch scaling. At what depth does
   it blow up? Does that match {{eq:residual-variance}}?
5. In the same listing, try a range of learning rates for the plain depth-32
   network. Can tuning alone remove the degradation?
6. In `identity-is-the-default`, start the plain stack's weights at $I$ instead of
   random values. What does that do to the identity error? What does it tell you
   about {{eq:identity-embedding}}?
7. Check {{eq:bottleneck-cost}} for $r = 2$ and $r = 8$. Why is 4 the usual
   choice?
8. Take a pretrained ResNet. Measure linear-probe accuracy on your own task from
   each of the four stages. Relate the pattern to the transfer discussion in
   {{sec:7-internal-mechanics}}.

## 18. Interview Questions

1. What is the degradation problem, and why is it not overfitting?
2. Why does {{eq:identity-embedding}} make degradation surprising?
3. Explain a residual connection in one sentence. Then explain it as two
   mechanisms.
4. Why is "it fixes vanishing gradients" an incomplete answer?
5. Why do residual networks need normalisation?
6. What is a bottleneck block, and what does it save?
7. Why does deleting one block from a trained ResNet barely change the output?
8. Which stage of a backbone would you tap for small-object detection, and why?
9. A comparison shows a ViT beating a ResNet. What do you ask first?
10. When is a residual connection not worth adding?

## 19. Research Questions

1. {{sec:9-practical-example}} finds a gradient ratio of 1.8 explaining a large gap
   in outcomes. Can the two effects (gradient flow, and starting near the
   identity) be separated by experiment? For example, by starting a plain network
   near the identity?
2. {{eq:residual-identity-error}} predicts an error that does not depend on depth,
   under a fixed budget. How should the budget grow with depth to make the
   residual column exactly flat?
3. {{eq:unrolled-ensemble}} says short paths dominate. Is there a training
   objective that deliberately makes the typical path longer? Does it help?
4. {{cite:liu2022convnext}} put much of the gap down to the recipe. Once the
   recipe is fully controlled, what architectural difference is left? How does it
   change with the amount of data?
5. Transfer gets worse as the domain gets further away. Is there a cheap way to
   predict how many stages to unfreeze, before you fine-tune?

## 20. Chapter Summary

**Degradation is a result about optimisation, not about capacity or
overfitting.** {{eq:identity-embedding}} says a deeper network contains a
shallower one, so its best possible training loss cannot be worse. And
{{eq:degradation}} says the loss it actually reaches is worse. The measurements:
plain training loss goes from 0.6193 at depth 4 up to **1.0308** at depth 32, and
training accuracy falls from 0.751 to **0.553**. The solution is in the space,
and the search does not reach it.

**The residual connection is a wire, and it does two things.** The one people
quote is gradient flow ({{eq:residual-gradient}}). The measurement puts it at
**1.8×** at depth 32. That is real, and too small to carry the explanation. The
other is that {{eq:identity-is-default}} makes *doing nothing* the default. At the
start of training, a residual stack keeps **0.3735** correlation with its input,
against a plain stack's **0.0544**. Asked to learn the identity, it reaches
**0.0947** against **0.7173**, a factor of 7.6. Both architectures can represent
that task exactly.

**A plain deep network destroys its input by design, and must learn to rebuild
it.** That, more than the size of the gradient, is what depth costs.

**The residual column is flat, not high**: 0.8186 to 0.7563 across depths 2 to 32.
Skips do not make deep networks better. They stop depth from making things worse.
And **they cost something**. At depth 4 the plain network wins, because
{{eq:residual-variance}} forces the branch to be scaled, and shallow networks do
not need that protection. The crossover measured here is around depth 8.

**Residual connections and normalisation are one design**, not two tricks.
{{eq:residual-variance}} says the stream grows as $\sqrt{L}$, and the listing
overflowed before the scaling was added.

**And the wire spread where the convolution did not.** Transformers, diffusion
denoisers and state-space models are all residual, and none of them are
convolutional. That is why this chapter is worth reading even if you will never
train a CNN. {{cite:liu2022convnext}} adds a lesson about method. Much of the
apparent gap between architectures was the training recipe
({{eq:recipe-versus-architecture}}). A comparison that changes both measures their
sum, and reports it as if it were the architecture alone.

## 21. Further Reading

{{cite:he2016resnet}} is the original. Read Section 3.1 for the degradation
experiment itself, which is more interesting than the architecture it led to.
{{cite:simonyan2015vgg}} and {{cite:krizhevsky2012}} show what depth had achieved
before it stopped working.
{{cite:ioffe2015}} covers normalisation. {{eq:residual-variance}} shows it is
required by the structure of a residual stack, not merely helpful.
{{cite:liu2022convnext}} is the step-by-step experiment that separates
architecture from recipe. Read it as a model of good method too.
{{cite:dosovitskiy2021vit}} is the architecture that drops the convolutional prior
and keeps the wire. {{ch:mm-vit}} develops it.
{{cite:russakovsky2015ilsvrc}} explains what the benchmark that all of this was
tuned against actually measured.
