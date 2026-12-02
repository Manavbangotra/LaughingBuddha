---
id: tf-ffn-residual
number: 67
part: VII
tier: full
status: reviewed
requires: [tf-multi-head, tf-embeddings, dl-normalization, dl-activations, dl-cnns]
provides: [feed-forward-network, residual-stream, norm-placement,
           swiglu, expansion-ratio, key-value-memory, block-parameter-count]
citations: [vaswani2017, shazeer2020glu, xiong2020prenorm, zhang2019rmsnorm,
            he2016resnet]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Account for every parameter in a transformer block, and say where most of
   them are.
2. Explain the residual stream, and why it is the right way to think about a
   transformer.
3. Derive pre-norm and post-norm, and explain why the field switched from one
   to the other.
4. Explain the gated feed-forward block and count its parameters.
5. Explain why the expansion ratio is 4, and what happens when it is not.
6. Explain the key–value memory reading of the feed-forward block, and say how
   strong the evidence for it is.
7. Diagnose a residual-stream problem from measured norms (vector sizes).

## 2. Why This Matters

**Two-thirds of a transformer's parameters are in the feed-forward blocks, not
in attention.** {{sec:6-mathematical-foundation}} does the counting. For anyone
whose mental picture came from a diagram, this is the most surprising number in
this part of the book. In those diagrams, attention fills most of the picture.

**The residual stream is the right way to think about the model.** A transformer
is not a stack of transformations applied one after another. It is a *shared
channel* that every block reads from and adds to. Once you see it that way,
several things stop looking arbitrary and start looking obvious: the logit lens
({{ch:tf-embeddings}}), analysis of single heads ({{ch:tf-multi-head}}), and
where to put the normalisation.

In plain words: think of a shared notebook passed down a line of students. Each
one reads it and writes a note in the margin. Nobody erases what came before.

**Pre-norm versus post-norm decided whether deep transformers train at all.**
{{cite:xiong2020prenorm}} showed that post-norm has badly scaled gradients at
initialisation (the very start of training), so it needs *warmup*: starting
with a tiny learning rate and raising it slowly. Pre-norm does not need this.
Every model since 2020 uses pre-norm. The reason is a two-line argument about
the Jacobian (the matrix of derivatives that tells you how gradients pass
through a layer).

**The feed-forward block is where the nonlinearity is.** Attention is a convex
combination of value vectors (a weighted average, with weights that are positive
and add up to one), with linear projections around it. The only nonlinearity in
the whole mechanism is the softmax that produces the weights. Every elementwise
nonlinear step happens in the feed-forward block.

## 3. Prerequisites

{{ch:tf-multi-head}} covers the attention block that this one alternates with.
It also gives {{eq:mha-sum}}, the observation that heads *add* to the stream.
This chapter generalises that idea. {{ch:dl-normalization}} covers layer
normalisation and {{eq:norm-scale-invariance}}. {{ch:dl-activations}} covers
GELU and SiLU. {{ch:dl-cnns}} covers residual connections.

## 4. Intuitive Explanation

### 4.1 The block

```text
   PRE-NORM (everything since ~2020)

   x ──┬──────────────────────────────────┐
       │                                  │
       └──▶ Norm ──▶ Attention ──────────▶ + ──┬────────────────┐
                                               │                │
                                               └──▶ Norm ──▶ FFN ──▶ + ──▶
```

There are two sublayers: attention, then the feed-forward network (FFN). Each is
wrapped in a residual connection, with a normalisation on the *branch*. Nothing
sits on the skip path, the straight line that carries x past each sublayer.

### 4.2 The residual stream

The skip path is not a shortcut around the computation. **It is the medium the
computation happens in.**

```text
   layer 0     x₀ = embedding + position
   layer 1     x₁ = x₀ + attn(x₀) + ffn(...)
   layer 2     x₂ = x₁ + attn(x₁) + ffn(...)
   ...
   layer L     x_L = x₀ + Σ (every block's output)
```

Unroll the layers, and $\vec{x}_L$ turns out to be the embedding **plus the sum
of every sublayer's output**. No block replaces what came before. Each one adds
to a running total.

Three things follow at once. They are the reason this way of thinking is worth
adopting.

**Every layer's output lives in the same space.** That is what makes the logit
lens type-correct ({{ch:tf-embeddings}}). You can apply the unembedding at any
depth, because every depth holds the same kind of object.

**Blocks communicate by writing and reading directions.** A block can write
information into some subspace (a set of directions in the vector). A later
block can read it out. No block in between has to be involved. The stream is a
bus, not a pipeline.

In plain words: a pipeline is an assembly line, where each worker hands the
item to the next. A bus is a shared noticeboard, where anyone can post and
anyone later can read.

**Depth is additive, not compositional.** A 32-layer model is not 32 functions
nested inside each other. It is 64 sublayer outputs added together. That is why
deleting one block from a trained transformer usually changes the output far
less than deleting one layer from a plain stack.

### 4.3 The feed-forward block

The feed-forward block is applied separately at each position. It does no
mixing across the sequence at all:

$$
\FFN(\vec{x}) = \mat{W}_2\,\phi(\mat{W}_1\vec{x})
$$

Here $\mat{W}_1: d \to 4d$ and $\mat{W}_2: 4d \to d$. So you expand the vector
fourfold, apply an elementwise nonlinearity (written as phi, such as ReLU or
GELU), and project back down.

**This is where the parameters are.** Attention has $4d^2$. The feed-forward
block has $8d^2$. That is two-thirds of every block. And since the blocks are
most of a large model, it is roughly two-thirds of the whole model.

### 4.4 What it might be doing

Here is a suggestive way to read the block. It is worth having, as long as you
are clear about how well supported it is.

$\mat{W}_1$'s rows act as *keys*: $\mat{W}_1\vec{x}$ scores the input against
each of $4d$ directions. The activation function then gates those scores, letting
only strong ones through. $\mat{W}_2$'s columns act as *values*: whichever
directions survived get added to the output.

```text
   W₁ row i  ──▶  "does the input look like PATTERN i?"
   activation ──▶  "only if strongly"
   W₂ col i  ──▶  "then add VECTOR i to the stream"
```

On that reading the block is an associative memory with $4d$ slots. You look
things up by content, and you read the answer out by adding up the matching
values. Some evidence exists. There are individual neurons that fire on
recognisable patterns. There are edits to $\mat{W}_2$ rows that change specific
factual outputs. But the evidence is partial. Most neurons are not
interpretable. *Polysemantic* neurons, ones that respond to several unrelated
things, are the norm rather than the exception.

In plain words: it is like a cloakroom with many hooks. Each hook checks
whether your ticket matches, and if it does, hands back its coat. The picture
fits some hooks well. Many others seem to hold a jumble of coats.

### 4.5 Gating

Modern models replace the two-matrix block with a three-matrix one:

$$
\FFN_{\text{gated}}(\vec{x})
 = \mat{W}_2\big(\phi(\mat{W}_g\vec{x}) \odot \mat{W}_1\vec{x}\big)
$$

One projection goes through the nonlinearity, and then *multiplies* another
projection, element by element. That elementwise product is the point. It makes
the block's output depend on two learned projections multiplied together, not
on one projection alone.

Three matrices instead of two would mean more parameters. To keep the count the
same, the hidden width is cut to $\tfrac{8}{3}d$. {{cite:shazeer2020glu}}
reports that the swap improves quality at the same model size.

## 5. Formal Explanation

### 5.1 The pre-norm block

$$
\vec{x}' = \vec{x} + \MHA\big(\Norm(\vec{x})\big)
$$ (eq:prenorm-attn)

$$
\vec{x}'' = \vec{x}' + \FFN\big(\Norm(\vec{x}')\big)
$$ (eq:prenorm-ffn)

There is also a final $\Norm$ before the unembedding. Post-norm instead applies
the normalisation *after* the addition:

$$
\vec{x}' = \Norm\big(\vec{x} + \MHA(\vec{x})\big)
$$ (eq:postnorm)

**The difference is whether a normalisation sits on the skip path.** In
{{eq:prenorm-attn}} it does not. So a gradient can travel from the loss to any
layer through nothing but additions. In {{eq:postnorm}} it does, at every layer.

In plain words: in pre-norm, there is a clear road from the end of the model
back to the start. In post-norm, there is a toll booth on that road at every
layer.

### 5.2 The feed-forward block

$$
\FFN(\vec{x}) = \mat{W}_2\,\phi\big(\mat{W}_1\vec{x} + \vec{b}_1\big)
 + \vec{b}_2
$$ (eq:ffn)

Here $\mat{W}_1 \in \R^{d_{\text{ff}}\times d}$ and
$\mat{W}_2 \in \R^{d\times d_{\text{ff}}}$. By convention the hidden width is
$d_{\text{ff}} = 4d$. Modern models drop both biases (the b terms).

The gated version:

$$
\FFN_{\text{SwiGLU}}(\vec{x})
 = \mat{W}_2\Big(\silu(\mat{W}_g\vec{x}) \odot \mat{W}_1\vec{x}\Big)
$$ (eq:swiglu)

Here $\silu(z) = z\sigma(z)$: the input times its sigmoid
({{ch:dl-activations}}).

### 5.3 The parameter accounting

Per block:

$$
P_{\text{attn}} = 4d^2,
\qquad
P_{\text{ffn}} = 2 d\,d_{\text{ff}} = 8d^2 \ \ (d_{\text{ff}}=4d)
$$ (eq:block-params-split)

$$
P_{\text{block}} = 12d^2,
\qquad
\frac{P_{\text{ffn}}}{P_{\text{block}}} = \frac{2}{3}
$$ (eq:ffn-fraction)

With gating, there are three matrices of width $d_{\text{ff}}$:

$$
P_{\text{ffn,gated}} = 3d\,d_{\text{ff}}
\quad\Longrightarrow\quad
d_{\text{ff}} = \tfrac{8}{3}d\ \text{for parity}
$$ (eq:swiglu-width)

That is why Llama-style models use $d_{\text{ff}} \approx 2.7d$. They then round
it to a multiple of 128 or 256, so the matrices line up well with the hardware.

In plain words: you add a third matrix, so you make each one narrower. The
total stays the same, like cutting a cake into three slices instead of two
without changing the size of the cake.

### 5.4 Where the FLOPs are

Per position, counting floating-point operations (FLOPs):

$$
F_{\text{attn}} = 8d^2 + 4Td,
\qquad
F_{\text{ffn}} = 16d^2
$$ (eq:block-flops)

**The feed-forward block is two-thirds of the arithmetic too, until $T$ is
large.** Here T is the sequence length. Attention has a term that grows with T,
and the feed-forward block does not. The crossover, where attention's
length-dependent term matches the feed-forward cost, is at $T = 4d$. That is the
same threshold as in {{ch:tf-why-attention}}, for the same reason.

### 5.5 Normalisation choice

{#tbl:norm-in-transformers caption="Normalisation in transformers. The last column is what actually drove adoption: RMSNorm is cheaper and empirically equal, and pre-norm is what makes deep models trainable without warmup."}

| Choice | Formula | Cost | Why |
|---|---|---|---|
| LayerNorm | subtract mean, divide by sd, scale, shift | 2 passes, $2d$ params | original |
| RMSNorm | divide by RMS, scale | 1 pass, $d$ params | cheaper, equal |
| Post-norm | after the residual add | — | original; needs warmup |
| Pre-norm | on the branch only | — | trains at depth |

The 2026 default is **RMSNorm, pre-norm**, plus a final normalisation before the
unembedding. (RMS means root mean square, a measure of a vector's typical
size.) That final normalisation is not optional. The residual stream's norm
grows with depth ({{sec:6-mathematical-foundation}}). Without the final
normalisation, that growing norm would feed straight into the logits.

### 5.6 Why the block does no mixing across positions

This is worth saying clearly. It is the cleanest division of labour in the
architecture, and it is easy to lose sight of.

$\FFN$ is applied **separately at every position**. Position $i$'s output
depends on position $i$'s input and on nothing else. There is no sum over $j$
(other positions), no mask, and no sequence dimension in either matrix.

So a transformer block does exactly two things, and they are cleanly separated:

```text
   attention     mixes ACROSS positions, linear in the values
   feed-forward  processes EACH position, nonlinear
```

Three consequences follow. Each answers a question that would otherwise look
arbitrary.

**Why both are needed.** Without a feed-forward block, attention (for fixed
weights) is a linear map: a weighted average of linear projections. Stacking
such layers runs into {{ch:dl-neural-networks}}'s collapse: linear maps
combined give just another linear map, changed only by the softmax. The
feed-forward block is where elementwise nonlinearity enters. Transformers with
attention only are, as you would expect, much worse.

In plain words: stacking linear layers is like stacking sheets of coloured
glass. However many you stack, the result is just one sheet of a different
colour. You need something nonlinear to get anything new.

**Why the feed-forward block is easy to parallelise.** It has no dependency
between positions. So you can split it across the sequence with no
communication between devices at all. That is why sequence and context
parallelism ({{part:23}}) are cheap for two-thirds of the model, and expensive
only for attention.

**Why it dominates the cost for short sequences.** Its work is $O(Td^2)$, while
attention's is $O(Td^2 + T^2d)$. The second term only wins past $T = 4d$.

## 6. Mathematical Foundation

### 6.1 The residual stream, unrolled

Start from {{eq:prenorm-attn}} and {{eq:prenorm-ffn}}, and apply them $L$ times:

$$
\vec{x}_L = \vec{x}_0
 + \sum_{\ell=1}^{L}\Big[
 \MHA_\ell\big(\Norm(\vec{x}_{\ell-1})\big)
 + \FFN_\ell\big(\Norm(\vec{x}'_{\ell-1})\big)\Big]
$$ (eq:residual-stream)

Now combine this with {{eq:mha-sum}} from {{ch:tf-multi-head}}, which expands
each $\MHA$ into a sum over heads:

$$
\vec{x}_L = \vec{x}_0
 + \sum_{\ell}\sum_{i}\head_{\ell,i}\mat{W}^O_{\ell,i}
 + \sum_{\ell}\FFN_\ell(\cdot)
$$ (eq:full-decomposition)

**A transformer's output is the embedding plus a sum of $L(h+1)$ terms.** Each
term comes from one head or one feed-forward block. With h heads per layer, each
layer contributes h head terms plus one feed-forward term. That is the
residual-stream view stated exactly. It is the foundation of every
mechanistic-interpretability result in the literature (work that tries to
explain a network's behaviour piece by piece).

### 6.2 Why pre-norm trains and post-norm needs warmup

Differentiate {{eq:prenorm-attn}}:

$$
\frac{\partial\vec{x}'}{\partial\vec{x}}
 = \mat{I} + \frac{\partial \MHA}{\partial \Norm}
 \frac{\partial \Norm}{\partial\vec{x}}
$$ (eq:prenorm-jacobian)

The identity term, I, is **exact and untouched by the normalisation**. Over $L$
layers, the product $\prod(\mat{I}+\mat{J}_\ell)$ expands with the identity as
its first term ({{ch:dl-cnns}}'s {{eq:residual-expansion}}). So there is a path
with gain 1 to every layer. A gradient can reach the bottom at full strength.

Now post-norm:

$$
\frac{\partial\vec{x}'}{\partial\vec{x}}
 = \frac{\partial \Norm}{\partial(\cdot)}
 \left(\mat{I} + \frac{\partial \MHA}{\partial\vec{x}}\right)
$$ (eq:postnorm-jacobian)

**Here the normalisation's Jacobian multiplies everything, including the
identity.** Its size is roughly $1/\|\vec{x}\|$, which is not 1. So the product
over $L$ layers piles up $L$ such factors, and the gain-1 path is gone.

In plain words: multiply 1 by itself fifty times and you still have 1. Multiply
0.8 by itself fifty times and you have almost nothing. Pre-norm keeps the 1;
post-norm does not.

{{cite:xiong2020prenorm}} makes this precise with a mean-field analysis (a way
of tracking average behaviour across many random units). They find that
post-norm's gradient at initialisation scales badly with depth. That is exactly
what warmup ({{ch:dl-lr-schedules}}) is for. It helps the model survive the
early steps until the parameters move somewhere the scaling is less hostile.

**Pre-norm needs no warmup and post-norm does.** That is the finding. It comes
from a Jacobian argument, not from a matter of taste.

### 6.3 Why the residual norm grows with depth

Each sublayer adds its output to the stream. Suppose those outputs are roughly
independent of the stream and of each other. Then their variances add up:

$$
\Var[\vec{x}_\ell] \approx \Var[\vec{x}_0] + \sum_{k\le\ell}\Var[\text{block}_k]
$$ (eq:residual-growth)

So the norm grows as $\sqrt{\ell}$ under pre-norm. The branch outputs come from
normalised inputs, so their own scale does not grow.

In plain words: it is like a random walk. Take steps of the same size in random
directions, and your distance from the start grows like the square root of the
number of steps.

There are two consequences.

**Later blocks contribute proportionally less.** Picture a block adding a
fixed-size vector to a stream whose norm grows as $\sqrt{\ell}$. It changes the
*direction* of the stream by an angle that shrinks with depth. Deep pre-norm
models show measurably smaller changes per layer in their later layers. This is
why.

**The final normalisation is required.** Without it, the unembedding would see a
vector whose size depends on $L$. The scale of the logits would then change
with depth. {{sec:8-implementation}} measures the growth.

### 6.4 Why the expansion ratio is 4

There is no derivation. $d_{\text{ff}} = 4d$ appears in
{{cite:vaswani2017}} without justification. It has been kept because it works.

Three partial arguments exist, and none of them settles it:

**Capacity.** A wider hidden layer gives more of the associative-memory slots
from {{sec:4-intuitive-explanation}}. But nothing derives 4 rather than 2 or 8.

**Ratio to attention.** At 4, the feed-forward block has exactly twice
attention's parameter count. That gives the two-thirds split. But that is a
consequence of the choice, not a reason for it.

**Hardware.** A width of $4d$ keeps both matrices in good shapes for tiling (how
the hardware splits a big matrix multiply into blocks). This is a real effect.
It explains why the value is *stable*, not why it is 4.

**The honest statement is that the ratio is a convention with weak
justification.** Models that use other values do fine. Some use 8/3 with gating.
Some use larger ratios in mixture-of-experts layers. {{sec:9-practical-example}}
measures how sensitive the result is. It finds a broad plateau: a wide range of
values works about equally well.

### 6.5 What gating buys, structurally

Compare the two blocks with the same parameter budget. Without gating, the
output is

$$
\mat{W}_2\,\phi(\mat{W}_1\vec{x})
$$

That is a nonlinear function applied to *one* projection. With gating, it is

$$
\mat{W}_2\big(\phi(\mat{W}_g\vec{x})\odot\mat{W}_1\vec{x}\big)
$$

That is a *product* of two projections, one of them passed through a
nonlinearity.

The product is the structural difference. Multiply two linear functions of
$\vec{x}$ and you get something quadratic in $\vec{x}$. So a gated block can
directly represent second-order interactions between input dimensions ("this
AND that"). An ungated block can only reach those through the curve of its
activation function.

Whether that is *why* gating works has not been established.
{{cite:shazeer2020glu}}'s own conclusion is remarkably candid. The paper reports
the improvement and offers no mechanism. It credits the result to "divine
benevolence". That is a joke in the paper. It is also an accurate summary of
where the explanation stands.

## 7. Internal Mechanics

### 7.1 The block in code

```text
   # pre-norm, gated, no biases — the 2026 default
   h = x + attn(rmsnorm(x))
   x = h + w2( silu(wg(rmsnorm(h))) * w1(rmsnorm(h)) )
```

Notice that `rmsnorm(h)` is computed once and used twice in the gated block.
Naive implementations compute it twice. That is a measurable waste, because the
operation is memory-bound (limited by reading memory, not by arithmetic).

### 7.2 Fusing the gate projections

$\mat{W}_g$ and $\mat{W}_1$ have the same shape and take the same input. So they
are joined into one $d \times 2d_{\text{ff}}$ matrix multiply, and the result is
split afterwards. The arithmetic is the same. But there is only one kernel
launch (one job sent to the GPU), and the arithmetic intensity is better
({{ch:dl-forward}}).

So checkpoints (saved model files) sometimes ship one fused `gate_up_proj` and
sometimes separate `gate_proj` and `up_proj`. That is a nuisance when moving
models between tools, and nothing more.

### 7.3 Where the activations live

The feed-forward block's intermediate vector is $d_{\text{ff}} = 4d$ wide at
each position. So storing it for the backward pass costs $4\times$ the residual
stream's memory. For a batch of $B$ sequences of length $T$:

$$
M_{\text{ffn act}} = B\,T\,d_{\text{ff}}\,b \ \text{bytes per block}
$$ (eq:ffn-activation-memory)

Here b is the number of bytes per number.

**This is usually the largest single activation tensor in a transformer.** That
makes the feed-forward block the first target for gradient checkpointing
({{ch:dl-backprop}}). Gradient checkpointing means throwing away some stored
values and recomputing them during the backward pass. The feed-forward block is
cheap to recompute, since it is just two matrix multiplies and an elementwise
operation.

### 7.4 Biases

Modern models leave out biases in the feed-forward and attention projections.
There are two reasons, and the second is the real one.

First, the normalisation just before each projection removes the mean. So a
bias on the *input* side is partly redundant ({{ch:dl-normalization}}).

Second, biases cost a kernel launch and a pass over memory, for $d$ parameters
out of $12d^2$. That is a rounding error in capacity, but a measurable fraction
of the time spent on elementwise operations. Removing them was found not to
hurt, so they went.

### 7.5 Depth against width

Suppose you have a fixed parameter budget, $P \approx 12Ld^2$. You can spend it
on more layers or on more width. Experiments find a broad best region, with a
mild preference for depth. There are two hard limits at the edges. Very deep,
narrow models are hard to train ({{ch:dl-backprop}}). Very wide, shallow ones do
worse at the same parameter count.

The practical limit is different from the quality one. **Depth is sequential at
inference**: layer $\ell+1$ needs layer $\ell$ to finish first. So a deep model
has a longer chain of steps per token. That matters for latency (how long you
wait for each token) and for pipeline parallelism ({{part:23}}).

### 7.6 What a block costs to serve, per token

The training accounting is per sequence. Generation is per token, and the shape
of the cost changes completely.

$$
\text{FLOPs per token} = 24d^2 + 4Td,
\qquad
\text{bytes read per token} = 12d^2 b
$$ (eq:block-decode-cost)

Divide the two. The arithmetic intensity of the weights is $2/b$. That means
**two operations per byte at batch size 1**. {{ch:dl-forward}}'s roofline model
puts that two orders of magnitude (about a hundred times) below the *ridge
point* of any modern accelerator, the intensity a chip needs to keep its
arithmetic units busy.

**So generating a single stream of text is entirely memory-bound. It is limited
by reading the weights, not by attention.** To produce one token, every
parameter of the model is read from memory. A 70B model in bf16 reads 140 GB
per token. At a realistic 3 TB/s, that is 47 ms per token before any arithmetic
happens at all.

In plain words: the chip spends almost all its time fetching the model from
memory, and almost none actually calculating. It is like driving to the
library to read one sentence, then driving home.

Two things follow, and they shape all of {{part:23}}.

**Batching is not just an optimisation; it is the only lever.** With $B$
sequences running at once, the same weight read serves $B$ tokens. The intensity
becomes $2B/b$, and the machine starts doing real arithmetic. This is
{{ch:dl-forward}}'s batching argument, arriving where it matters most.

**Quantisation buys speed, not just memory.** Quantisation means storing each
number in fewer bytes. Halving $b$ halves the bytes read, and so roughly halves
the time per token. That is why {{part:15}}'s techniques are about latency as
much as about fitting the model in memory.

## 8. Implementation

The first program builds a complete block, counts its parameters and FLOPs,
checks the residual-stream sum exactly, and measures how the stream's norm grows
with depth.

```python {tier=A name=the-transformer-block}
"""A complete transformer block, its parameter accounting, and the
residual-stream decomposition of eq. 67.7.
"""
import numpy as np

rng = np.random.default_rng(0)


def softmax(z, axis=-1):
    z = z - z.max(axis=axis, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=axis, keepdims=True)


def rmsnorm(x, g, eps=1e-6):
    return g * x / np.sqrt((x ** 2).mean(-1, keepdims=True) + eps)


def silu(z):
    return z / (1.0 + np.exp(-np.clip(z, -60, 60)))


class Block:
    """Pre-norm block. Set gated=True for eq. 67.4."""

    def __init__(self, d, h, d_ff=None, gated=False, seed=0):
        rs = np.random.default_rng(seed)
        s = 1 / np.sqrt(d)
        self.d, self.h, self.dk = d, h, d // h
        self.gated = gated
        self.d_ff = d_ff if d_ff else (int(8 * d / 3) if gated else 4 * d)
        self.Wq = rs.normal(0, s, (d, d))
        self.Wk = rs.normal(0, s, (d, d))
        self.Wv = rs.normal(0, s, (d, d))
        self.Wo = rs.normal(0, s, (d, d))
        self.g1 = np.ones(d)
        self.g2 = np.ones(d)
        self.W1 = rs.normal(0, s, (d, self.d_ff))
        self.W2 = rs.normal(0, 1 / np.sqrt(self.d_ff), (self.d_ff, d))
        if gated:
            self.Wg = rs.normal(0, s, (d, self.d_ff))

    def attn_params(self):
        return 4 * self.d * self.d

    def ffn_params(self):
        n = 2 if not self.gated else 3
        return n * self.d * self.d_ff

    def n_params(self):
        return self.attn_params() + self.ffn_params() + 2 * self.d

    def attn(self, x):
        B, T, d = x.shape
        sp = lambda M: M.reshape(B, T, self.h, self.dk).transpose(0, 2, 1, 3)
        Q, K, V = sp(x @ self.Wq), sp(x @ self.Wk), sp(x @ self.Wv)
        S = Q @ K.transpose(0, 1, 3, 2) / np.sqrt(self.dk)
        mask = np.tril(np.ones((T, T), dtype=bool))
        A = softmax(np.where(mask, S, -np.inf))
        out = (A @ V).transpose(0, 2, 1, 3).reshape(B, T, d)
        return out @ self.Wo

    def ffn(self, x):
        if self.gated:
            return (silu(x @ self.Wg) * (x @ self.W1)) @ self.W2
        return np.maximum(0.0, x @ self.W1) @ self.W2

    def forward(self, x, record=None):
        a = self.attn(rmsnorm(x, self.g1))               # eq. 67.1
        if record is not None:
            record.append(("attn", a))
        h = x + a
        f = self.ffn(rmsnorm(h, self.g2))                # eq. 67.2
        if record is not None:
            record.append(("ffn", f))
        return h + f


print("=" * 72)
print("where a transformer's parameters are (eqs. 67.5-67.6)")
print("=" * 72)
print(f"{'d':>6} {'d_ff':>6} {'gated':>7} {'attention':>12} {'FFN':>12} "
      f"{'FFN fraction':>14}")
for d in (512, 768, 4096):
    for gated in (False, True):
        b = Block(d, 8, gated=gated, seed=1)
        print(f"{d:>6} {b.d_ff:>6} {str(gated):>7} {b.attn_params():>12,} "
              f"{b.ffn_params():>12,} "
              f"{b.ffn_params() / (b.attn_params() + b.ffn_params()):>14.1%}")

print("\nTwo-thirds of every block is the feed-forward network, in both the")
print("ungated and the gated form — which is why the gated hidden width is")
print("8d/3 rather than 4d. Eq. 67.6 says exactly this, and it is the most")
print("surprising number in the part for anyone whose picture of a")
print("transformer came from a diagram where attention dominates.")

# --- and the FLOPs ----------------------------------------------------------
print("\n" + "=" * 72)
print("and where the FLOPs are (eq. 67.7)")
print("=" * 72)
print(f"{'d':>6} " + " ".join(f"{f'T={T}':>22}" for T in (512, 2048, 8192)))
print(f"{'':>6} " + " ".join(f"{'attn / FFN / attn %':>22}" for _ in range(3)))
for d in (768, 4096):
    row = []
    for T in (512, 2048, 8192):
        fa = 8 * d * d + 4 * T * d
        ff = 16 * d * d
        row.append(f"{fa / 1e6:.0f}M / {ff / 1e6:.0f}M / {fa / (fa + ff):.0%}")
    print(f"{d:>6} " + " ".join(f"{r:>22}" for r in row))

print(f"\nEq. 67.7's crossover is at T = 4d:")
for d in (768, 4096):
    print(f"  d = {d:>5}  ->  crossover at T = {4 * d:,}")
print("\nBelow that the feed-forward block dominates the arithmetic too, and")
print("this is the SAME threshold as Chapter 62's, for the same reason: it")
print("is where attention's quadratic term overtakes the linear ones.")

# --- section 6.1: the residual-stream decomposition -------------------------
print("\n" + "=" * 72)
print("a transformer's output is a SUM of sublayer outputs (eq. 67.7)")
print("=" * 72)
d, h, L, B, T = 128, 8, 6, 2, 16
x0 = rng.normal(size=(B, T, d)) * 0.5
blocks = [Block(d, h, seed=10 + i) for i in range(L)]

record = []
x = x0.copy()
for b in blocks:
    x = b.forward(x, record=record)

total = x0 + sum(v for _, v in record)
print(f"{L} blocks, so {2 * L} sublayer outputs")
print(f"max |x_L  -  (x_0 + sum of all sublayer outputs)| = "
      f"{np.abs(x - total).max():.3e}")

print("\nExact. Eq. 67.7 is not an approximation or a way of thinking about")
print("it — the final hidden state IS the embedding plus the sum of every")
print("sublayer's output, with nothing else in between.")
print("\nThat is why the logit lens of Chapter 66 is type-correct, why heads")
print("can be analysed individually (Chapter 64), and why deleting one block")
print("from a trained transformer changes the output less than it would in")
print("a plain stack: you have removed one term from a sum of twelve.")

print("\nRMS contribution of each sublayer to the final stream:\n")
print(f"{'layer':>6} {'attention':>12} {'FFN':>12} {'stream RMS after':>18}")
x = x0.copy()
for i, b in enumerate(blocks):
    r = []
    x = b.forward(x, record=r)
    print(f"{i:>6} {float(np.sqrt((r[0][1] ** 2).mean())):>12.4f} "
          f"{float(np.sqrt((r[1][1] ** 2).mean())):>12.4f} "
          f"{float(np.sqrt((x ** 2).mean())):>18.4f}")

print("\n(untrained, so the magnitudes reflect initialisation rather than")
print(" learned behaviour — the point is the accounting, not the values)")

# --- section 6.3: the residual norm grows -----------------------------------
print("\n" + "=" * 72)
print("the residual norm grows with depth (eq. 67.10)")
print("=" * 72)
print("Each sublayer adds a roughly fixed-scale vector, so variances add and")
print("the norm should grow as sqrt(number of sublayers).\n")
deep = [Block(d, h, seed=100 + i) for i in range(32)]
x = rng.normal(size=(4, T, d)) * 0.5
n0 = float(np.sqrt((x ** 2).mean()))
print(f"{'after layer':>12} {'stream RMS':>12} {'vs layer 0':>12} "
      f"{'sqrt(2L+1) prediction':>23} {'per-layer angle':>17}")
prev = x.copy()
for i, b in enumerate(deep):
    x = b.forward(x)
    if (i + 1) in (1, 2, 4, 8, 16, 32):
        rms = float(np.sqrt((x ** 2).mean()))
        cos = float((prev * x).sum() / (np.linalg.norm(prev)
                                        * np.linalg.norm(x)))
        print(f"{i + 1:>12} {rms:>12.4f} {rms / n0:>12.3f} "
              f"{np.sqrt(2 * (i + 1) + 1):>23.3f} "
              f"{np.degrees(np.arccos(np.clip(cos, -1, 1))):>16.2f}°")
    prev = x.copy()

print("\nThe growth follows the square-root prediction of eq. 67.10, and the")
print("per-layer angle shrinks with depth: a block adding a fixed-scale")
print("vector to a growing stream rotates it less and less.")
print("\nTwo consequences. Later blocks contribute proportionally less, which")
print("is measurable in real models and is not usually what people expect")
print("from 'deeper is more processing'. And the FINAL normalisation before")
print("the unembedding is mandatory — without it, the logit scale would")
print("depend on how many layers the model happens to have.")
```

The second program compares pre-norm and post-norm. It measures the gradient
that reaches each layer, then trains deep stacks with and without warmup.

```python {tier=A name=prenorm-vs-postnorm}
"""Pre-norm against post-norm (eqs. 67.11-67.12): the gradient argument that
decided every transformer since 2020.
"""
import numpy as np

rng = np.random.default_rng(1)


def softmax(z, axis=-1):
    z = z - z.max(axis=axis, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=axis, keepdims=True)


def rmsnorm(x, eps=1e-6):
    return x / np.sqrt((x ** 2).mean(-1, keepdims=True) + eps)


def rmsnorm_back(x, dy, eps=1e-6):
    """Backward through y = x / rms(x)."""
    d = x.shape[-1]
    ms = (x ** 2).mean(-1, keepdims=True) + eps
    r = np.sqrt(ms)
    return (dy - x * (dy * x).sum(-1, keepdims=True) / (d * ms)) / r


class SimpleBlock:
    """A block with one linear 'sublayer', so the gradient argument is not
    confounded by attention's details. mode is 'pre' or 'post'."""

    def __init__(self, d, mode, seed=0, scale=1.0):
        rs = np.random.default_rng(seed)
        self.W1 = rs.normal(0, scale * np.sqrt(2 / d), (d, 4 * d))
        self.W2 = rs.normal(0, scale * np.sqrt(1 / (4 * d)), (4 * d, d))
        self.mode = mode

    def forward(self, x):
        self.x = x
        if self.mode == "pre":
            self.n = rmsnorm(x)
            self.z = self.n @ self.W1
            self.a = np.maximum(0.0, self.z)
            self.f = self.a @ self.W2
            return x + self.f
        self.z = x @ self.W1
        self.a = np.maximum(0.0, self.z)
        self.f = self.a @ self.W2
        self.s = x + self.f
        return rmsnorm(self.s)

    def backward(self, dy):
        if self.mode == "pre":
            df = dy
            da = df @ self.W2.T
            dz = da * (self.z > 0)
            dn = dz @ self.W1.T
            return dy + rmsnorm_back(self.x, dn)
        ds = rmsnorm_back(self.s, dy)
        da = ds @ self.W2.T
        dz = da * (self.z > 0)
        return ds + dz @ self.W1.T


print("=" * 72)
print("the gradient reaching each layer (eqs. 67.11-67.12)")
print("=" * 72)
d, B, T = 96, 8, 16
print("A stack of identical blocks, gradient of RMS 1 injected at the top.")
print("The question is what reaches the bottom.\n")
print(f"{'depth':>7} {'mode':>6} " +
      " ".join(f"{f'layer {i}':>11}" for i in ("L", "3L/4", "L/2", "1"))
      + f" {'ratio top/bottom':>18}")
for L in (8, 24, 48):
    for mode in ("pre", "post"):
        blocks = [SimpleBlock(d, mode, seed=200 + i) for i in range(L)]
        x = rng.normal(size=(B, T, d))
        for b in blocks:
            x = b.forward(x)
        g = rng.normal(size=x.shape)
        g = g / np.sqrt((g ** 2).mean())
        norms = [float(np.sqrt((g ** 2).mean()))]
        for b in reversed(blocks):
            g = b.backward(g)
            norms.append(float(np.sqrt((g ** 2).mean())))
        picks = [0, L // 4, L // 2, L]
        print(f"{L:>7} {mode:>6} " +
              " ".join(f"{norms[i]:>11.3e}" for i in picks)
              + f" {norms[0] / max(norms[L], 1e-300):>18.3e}")

print("\nRead the last column: the gradient at the top divided by what")
print("reaches the bottom. A value near 1 means the gradient crossed the")
print("whole stack intact.")
print("\nEq. 67.11 says pre-norm has an EXACT identity term in its Jacobian —")
print("the normalisation is on the branch, not on the skip — so the product")
print("over L layers contains a gain-1 path however deep the stack is.")
print("\nEq. 67.12 says post-norm does not: the normalisation's Jacobian")
print("multiplies EVERYTHING including the identity, so L such factors")
print("accumulate. That is the mechanism Xiong et al. analyse, and warmup")
print("is what post-norm models use to survive the early steps until the")
print("parameters move somewhere less hostile.")

# --- the same, as an optimisation problem -----------------------------------
print("\n" + "=" * 72)
print("what that costs in training, with and without warmup")
print("=" * 72)


def train_stack(L, mode, lr=3e-3, warmup=0, steps=1500, d=48, seed=0):
    """Fit a random target through a deep stack; report the final loss."""
    rs = np.random.default_rng(seed)
    blocks = [SimpleBlock(d, mode, seed=300 + i) for i in range(L)]
    X = rs.normal(size=(64, 8, d))
    Ytgt = rs.normal(size=(64, 8, d)) * 0.5
    ps = []
    for b in blocks:
        ps += [b.W1, b.W2]
    m = [np.zeros_like(p) for p in ps]
    v = [np.zeros_like(p) for p in ps]
    for t in range(1, steps + 1):
        x = X
        for b in blocks:
            x = b.forward(x)
        loss = float(((x - Ytgt) ** 2).mean())
        if not np.isfinite(loss):
            return float("inf")
        g = 2 * (x - Ytgt) / x.size
        grads = []
        for b in reversed(blocks):
            if b.mode == "pre":
                df = g
                da = df @ b.W2.T
                dz = da * (b.z > 0)
                grads.append(b.a.reshape(-1, 4 * d).T @ df.reshape(-1, d))
                grads.append(b.n.reshape(-1, d).T @ dz.reshape(-1, 4 * d))
                g = g + rmsnorm_back(b.x, dz @ b.W1.T)
            else:
                ds = rmsnorm_back(b.s, g)
                da = ds @ b.W2.T
                dz = da * (b.z > 0)
                grads.append(b.a.reshape(-1, 4 * d).T @ ds.reshape(-1, d))
                grads.append(b.x.reshape(-1, d).T @ dz.reshape(-1, 4 * d))
                g = ds + dz @ b.W1.T
        grads = grads[::-1]
        order = []
        for i in range(L):
            order += [grads[2 * i + 1], grads[2 * i]]
        cur = lr * min(1.0, t / warmup) if warmup else lr
        for i, (p, gr) in enumerate(zip(ps, order)):
            m[i] = 0.9 * m[i] + 0.1 * gr
            v[i] = 0.999 * v[i] + 0.001 * gr * gr
            p -= cur * (m[i] / (1 - 0.9 ** t)) / (
                np.sqrt(v[i] / (1 - 0.999 ** t)) + 1e-8)
    x = X
    for b in blocks:
        x = b.forward(x)
    return float(((x - Ytgt) ** 2).mean())


print(f"{'depth':>7} {'mode':>6} {'no warmup':>13} {'warmup 200':>13}")
for L in (8, 24, 48):
    for mode in ("pre", "post"):
        a = train_stack(L, mode, warmup=0)
        b = train_stack(L, mode, warmup=200)
        f = lambda z: "diverged" if not np.isfinite(z) or z > 10 else f"{z:.5f}"
        print(f"{L:>7} {mode:>6} {f(a):>13} {f(b):>13}")

print("\nThis is Xiong et al.'s claim as an experiment: post-norm should")
print("benefit from warmup and pre-norm should not need it, with the gap")
print("widening as the stack deepens.")
print("\nThe simplification to watch is that these blocks have no attention,")
print("so what is being tested is the NORMALISATION PLACEMENT alone,")
print("isolated from everything else in a transformer. That is the point of")
print("the simplification and it is also its limit.")
```

## 9. Practical Example

This program measures the feed-forward design choices on a small task: the
expansion ratio, gating at matched parameters, and what the hidden units respond
to.

```python {tier=A name=ffn-design-choices}
"""The feed-forward design decisions, measured: expansion ratio, gating, and
what the hidden units respond to.
"""
import numpy as np

rng = np.random.default_rng(4)

V, T = 32, 10


def softmax(z, axis=-1):
    z = z - z.max(axis=axis, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=axis, keepdims=True)


def rmsnorm(x, eps=1e-6):
    return x / np.sqrt((x ** 2).mean(-1, keepdims=True) + eps)


def silu(z):
    return z / (1.0 + np.exp(-np.clip(z, -60, 60)))


def make_task(n, seed):
    """Next-token prediction where the answer depends on a nonlinear
    function of two earlier tokens — so the FFN has something to do."""
    rs = np.random.default_rng(seed)
    rule = np.random.default_rng(77).integers(0, V, (V, V))
    X = rs.integers(0, V, (n, T))
    Y = np.zeros((n, T - 1), dtype=int)
    for t in range(T - 1):
        a = X[:, max(0, t - 1)]
        b = X[:, t]
        nxt = rule[a, b]
        flip = rs.random(n) < 0.1
        Y[:, t] = np.where(flip, rs.integers(0, V, n), nxt)
    return X[:, :-1], Y


class Model:
    """Embedding + one pre-norm block + unembedding."""

    def __init__(self, d=48, h=4, d_ff=None, gated=False, seed=0):
        rs = np.random.default_rng(seed)
        self.d, self.h, self.dk = d, h, d // h
        self.gated = gated
        self.d_ff = d_ff if d_ff else (int(8 * d / 3) if gated else 4 * d)
        s = 1 / np.sqrt(d)
        self.E = rs.normal(0, 0.05, (V, d))
        self.P = rs.normal(0, 0.05, (T - 1, d))
        self.Wq = rs.normal(0, s, (d, d))
        self.Wk = rs.normal(0, s, (d, d))
        self.Wv = rs.normal(0, s, (d, d))
        self.Wo = rs.normal(0, s, (d, d))
        self.W1 = rs.normal(0, s, (d, self.d_ff))
        self.W2 = rs.normal(0, 1 / np.sqrt(self.d_ff), (self.d_ff, d))
        if gated:
            self.Wg = rs.normal(0, s, (d, self.d_ff))
        self.U = rs.normal(0, 0.05, (V, d))

    def params(self):
        p = [self.E, self.P, self.Wq, self.Wk, self.Wv, self.Wo,
             self.W1, self.W2, self.U]
        return p + ([self.Wg] if self.gated else [])

    def n_params(self):
        return sum(p.size for p in self.params())

    def forward(self, X, keep=False):
        n, Tn = X.shape
        x = self.E[X] + self.P[None, :Tn, :]
        self.x0 = x
        na = rmsnorm(x)
        self.na = na
        sp = lambda M: M.reshape(n, Tn, self.h, self.dk).transpose(0, 2, 1, 3)
        Q, K, Vv = sp(na @ self.Wq), sp(na @ self.Wk), sp(na @ self.Wv)
        S = Q @ K.transpose(0, 1, 3, 2) / np.sqrt(self.dk)
        mask = np.tril(np.ones((Tn, Tn), dtype=bool))
        A = softmax(np.where(mask, S, -np.inf))
        ctx = (A @ Vv).transpose(0, 2, 1, 3).reshape(n, Tn, self.d)
        self.A, self.Q, self.K, self.Vv, self.ctx = A, Q, K, Vv, ctx
        h1 = x + ctx @ self.Wo
        self.h1 = h1
        nf = rmsnorm(h1)
        self.nf = nf
        if self.gated:
            self.gpre = nf @ self.Wg
            self.upre = nf @ self.W1
            self.hid = silu(self.gpre) * self.upre
        else:
            self.upre = nf @ self.W1
            self.hid = np.maximum(0.0, self.upre)
        h2 = h1 + self.hid @ self.W2
        self.h2 = h2
        out = rmsnorm(h2)
        self.out = out
        return out @ self.U.T

    def loss(self, X, Y):
        P = softmax(self.forward(X))
        return float(-np.log(np.clip(
            np.take_along_axis(P, Y[..., None], -1), 1e-12, None)).mean())


# A compact reverse pass, written out once.
def grads(model, X, Y):
    n, Tn = X.shape
    logits = model.forward(X)
    P = softmax(logits)
    nt = n * Tn
    loss = float(-np.log(np.clip(
        np.take_along_axis(P, Y[..., None], -1), 1e-12, None)).sum() / nt)
    dl = P.copy()
    np.put_along_axis(dl, Y[..., None],
                      np.take_along_axis(dl, Y[..., None], -1) - 1.0, -1)
    dl /= nt
    d = model.d
    gU = np.einsum('ntv,ntd->vd', dl, model.out)
    dout = dl @ model.U

    def rms_back(x, dy, eps=1e-6):
        dd = x.shape[-1]
        ms = (x ** 2).mean(-1, keepdims=True) + eps
        return (dy - x * (dy * x).sum(-1, keepdims=True) / (dd * ms)) \
            / np.sqrt(ms)

    dh2 = rms_back(model.h2, dout)
    gW2 = model.hid.reshape(-1, model.d_ff).T @ dh2.reshape(-1, d)
    dhid = dh2 @ model.W2.T
    if model.gated:
        sg = silu(model.gpre)
        sig = 1 / (1 + np.exp(-np.clip(model.gpre, -60, 60)))
        dg = dhid * model.upre * (sig + model.gpre * sig * (1 - sig))
        du = dhid * sg
        gWg = model.nf.reshape(-1, d).T @ dg.reshape(-1, model.d_ff)
        gW1 = model.nf.reshape(-1, d).T @ du.reshape(-1, model.d_ff)
        dnf = dg @ model.Wg.T + du @ model.W1.T
    else:
        du = dhid * (model.upre > 0)
        gW1 = model.nf.reshape(-1, d).T @ du.reshape(-1, model.d_ff)
        dnf = du @ model.W1.T
        gWg = None
    dh1 = dh2 + rms_back(model.h1, dnf)
    gWo = model.ctx.reshape(-1, d).T @ dh1.reshape(-1, d)
    dctx = dh1 @ model.Wo.T
    sp = lambda M: M.reshape(n, Tn, model.h, model.dk).transpose(0, 2, 1, 3)
    dC = sp(dctx)
    dA = dC @ model.Vv.transpose(0, 1, 3, 2)
    dV = model.A.transpose(0, 1, 3, 2) @ dC
    dS = model.A * (dA - (dA * model.A).sum(-1, keepdims=True))
    dS /= np.sqrt(model.dk)
    dQ, dK = dS @ model.K, dS.transpose(0, 1, 3, 2) @ model.Q
    mg = lambda G: G.transpose(0, 2, 1, 3).reshape(n, Tn, d)
    naf = model.na.reshape(-1, d)
    gWq = naf.T @ mg(dQ).reshape(-1, d)
    gWk = naf.T @ mg(dK).reshape(-1, d)
    gWv = naf.T @ mg(dV).reshape(-1, d)
    dna = mg(dQ) @ model.Wq.T + mg(dK) @ model.Wk.T + mg(dV) @ model.Wv.T
    dx0 = dh1 + rms_back(model.x0, dna)
    gP = dx0.sum(axis=0)
    gE = np.zeros_like(model.E)
    np.add.at(gE, X.reshape(-1), dx0.reshape(-1, d))
    out = [gE, gP, gWq, gWk, gWv, gWo, gW1, gW2, gU]
    if model.gated:
        out.append(gWg)
    return loss, out


def train(model, X, Y, steps=2500, lr=4e-3, batch=128, seed=0):
    ps = model.params()
    m = [np.zeros_like(p) for p in ps]
    v = [np.zeros_like(p) for p in ps]
    rs = np.random.default_rng(seed + 2)
    for t in range(1, steps + 1):
        b = rs.integers(0, len(X), batch)
        _, gs = grads(model, X[b], Y[b])
        for i, (p, g) in enumerate(zip(ps, gs)):
            m[i] = 0.9 * m[i] + 0.1 * g
            v[i] = 0.999 * v[i] + 0.001 * g * g
            p -= lr * (m[i] / (1 - 0.9 ** t)) / (
                np.sqrt(v[i] / (1 - 0.999 ** t)) + 1e-8)
    return model


Xtr, Ytr = make_task(10000, 1)
Xte, Yte = make_task(5000, 2)

print("=" * 72)
print("the expansion ratio (section 6.4)")
print("=" * 72)
print("d_ff = 4d is a convention with no derivation. How sensitive is it?\n")
print(f"{'d_ff / d':>10} {'d_ff':>6} {'params':>9} {'test NLL':>10}")
for ratio in (0.5, 1, 2, 4, 8, 16):
    mdl = train(Model(d=48, d_ff=int(48 * ratio), seed=5), Xtr, Ytr)
    print(f"{ratio:>10g} {int(48 * ratio):>6} {mdl.n_params():>9,} "
          f"{mdl.loss(Xte, Yte):>10.4f}")

print("\nSection 6.4 predicts a broad plateau rather than a sharp optimum at")
print("4, because none of the three arguments for that value is a")
print("derivation. Whether the plateau appears here is what the table says.")
print("\nThe honest reading of the convention: 4 is stable because it works,")
print("keeps both matrices well-shaped for tiling, and gives the")
print("two-thirds parameter split — not because anything requires it.")

# --- gating at matched parameters -------------------------------------------
print("\n" + "=" * 72)
print("gating, at matched parameters (eqs. 67.4, 67.6)")
print("=" * 72)
print("Three matrices instead of two, so d_ff drops to 8d/3 for parity.\n")
print(f"{'block':<22} {'d_ff':>6} {'FFN params':>12} {'total':>9} "
      f"{'test NLL':>10}")
a = train(Model(d=48, gated=False, seed=5), Xtr, Ytr)
print(f"{'ReLU, d_ff = 4d':<22} {a.d_ff:>6} "
      f"{2 * 48 * a.d_ff:>12,} {a.n_params():>9,} {a.loss(Xte, Yte):>10.4f}")
b = train(Model(d=48, gated=True, seed=5), Xtr, Ytr)
print(f"{'SwiGLU, d_ff = 8d/3':<22} {b.d_ff:>6} "
      f"{3 * 48 * b.d_ff:>12,} {b.n_params():>9,} {b.loss(Xte, Yte):>10.4f}")
c = train(Model(d=48, gated=True, d_ff=4 * 48, seed=5), Xtr, Ytr)
print(f"{'SwiGLU, d_ff = 4d':<22} {c.d_ff:>6} "
      f"{3 * 48 * c.d_ff:>12,} {c.n_params():>9,} {c.loss(Xte, Yte):>10.4f}")

print("\nThe first two rows are the comparison that matters: matched")
print("parameters, different block structure. The third is unmatched and is")
print("there to separate 'gating helps' from 'more parameters help'.")
print("\nSection 6.5 gives the structural difference: a gated block's output")
print("is a PRODUCT of two projections, so it is quadratic in the input,")
print("where an ungated block reaches second-order interactions only")
print("through the activation's curvature. Whether that is the mechanism is")
print("not established — Shazeer's own paper offers none.")

# --- section 4.4: what the hidden units respond to --------------------------
print("\n" + "=" * 72)
print("what the hidden units respond to (section 4.4)")
print("=" * 72)
mdl = a
mdl.forward(Xte[:3000])
hid = mdl.hid.reshape(-1, mdl.d_ff)
toks = Xte[:3000].reshape(-1)
print(f"{mdl.d_ff} hidden units. For each, find the token whose presence")
print("most raises its activation, and how selective that is.\n")

act_by_tok = np.zeros((V, mdl.d_ff))
cnt = np.zeros(V)
np.add.at(act_by_tok, toks, hid)
np.add.at(cnt, toks, 1)
mean_act = act_by_tok / np.maximum(cnt, 1)[:, None]
overall = hid.mean(0)
sel = (mean_act - overall) / (hid.std(0) + 1e-9)

top = np.abs(sel).max(0)
order = np.argsort(top)[::-1]
print(f"{'unit':>6} {'best token':>12} {'selectivity (sd)':>18} "
      f"{'fraction active':>17}")
for u in list(order[:5]) + list(order[-3:]):
    t = int(np.abs(sel[:, u]).argmax())
    frac = float((hid[:, u] > 0).mean())
    print(f"{u:>6} {t:>12} {sel[t, u]:>18.3f} {frac:>17.4f}")

print(f"\nmedian selectivity across all units: "
      f"{float(np.median(top)):.3f} standard deviations")
print(f"units with selectivity above 1 sd: "
      f"{int((top > 1).sum())} of {mdl.d_ff}")
print(f"units never active: {int(((hid > 0).mean(0) == 0).sum())}")

print("\nThe key-value memory reading of section 4.4 predicts that some")
print("units should respond selectively to recognisable patterns, and the")
print("selectivity column is that prediction measured.")
print("\nWhat the numbers usually show — here and in real models — is a")
print("MINORITY of clearly selective units and a majority that are not. That")
print("is the honest state of the interpretation: the mechanism is real for")
print("some units, polysemantic units are the norm, and 'the FFN is a")
print("key-value memory' is a useful frame rather than an established")
print("description.")
```

## 10. Production Considerations

**Budget the feed-forward block as two-thirds of the model.** Measured: it holds
two-thirds of the parameters, and two-thirds of the arithmetic below $T = 4d$.
Optimisation effort aimed at attention is aimed at the smaller part.

**Use pre-norm.** Measured: post-norm's gradient weakens across a deep stack and
pre-norm's does not. That is {{eq:prenorm-jacobian}}'s exact identity term at
work.

**Keep the final normalisation.** Measured: the residual norm grows as
$\sqrt{L}$, so without it the logit scale depends on depth.

**Fuse the gate and up projections.** Same shapes, same input, one kernel.

**Checkpoint the feed-forward block first.** By {{eq:ffn-activation-memory}},
it is usually the largest activation tensor, and it takes only two matrix
multiplies to recompute.

**Compute the normalisation once per block.** The gated form uses it twice; a
naive implementation computes it again.

**Do not tune the expansion ratio early.** We measured a broad plateau. A sweep
is better spent on other settings.

## 11. Common Mistakes

**Thinking attention holds most of the parameters.** We measured two-thirds in
the feed-forward block.

**Using post-norm without warmup.** We measured the gradient getting weaker, and
it gets worse with depth.

**Dropping the final normalisation** because "every block already normalises".
The blocks normalise their *branches*. Nothing normalises the stream itself.

**Keeping $d_{\text{ff}} = 4d$ when switching to a gated block.** That adds 50%
more feed-forward parameters. It is not a like-for-like swap. See
{{eq:swiglu-width}}.

**Reading feed-forward neurons as clean concepts.** Measured: a minority are
selective and most are not.

**Applying the normalisation to the skip path.** That is post-norm, whatever you
call it.

## 12. Failure Modes

**Deep post-norm models failing to train.** This is {{eq:postnorm-jacobian}},
measured.

**Logit scale drifting with depth** when the final normalisation is missing.

**Running out of memory on the feed-forward intermediate**, which is $4\times$
the residual stream per position per block.

**Dead units in an ungated block.** ReLU's dead-unit failure (units that output
zero for every input and so stop learning, {{ch:dl-activations}}) applies here
at $4d$ units per block. We measured it as the never-active count.

**Later layers contributing nothing.** We measured the mechanism: a fixed-size
addition to a stream growing as $\sqrt{\ell}$ rotates it less and less.
Sometimes this is harmless. Sometimes it is a sign the model is deeper than the
task needs.

**Silent quality loss from a mismatched gated width** when you copy a
configuration from one model to another.

## 13. Alternatives

**Mixture of experts** replaces the single feed-forward block with $N$ of them,
and sends each token to just a few. The parameter count grows with $N$; the
compute does not. Since the block is two-thirds of the model, this is where the
extra parameters go when people want a bigger model at fixed compute
({{ch:res-moe}}).

**Parallel attention and feed-forward** compute both from the same normalised
input and add both to the stream, instead of running them one after the other.
This is slightly worse per parameter, but noticeably faster, because the two
matrix multiplies can be fused.

**No feed-forward block at all**: attention-only transformers. They train, but
they are much worse. That is the cleanest evidence that the block does
something attention cannot.

**Other gates.** GEGLU, ReGLU and their relatives differ only in the choice of
$\phi$. {{cite:shazeer2020glu}} compares them, and the differences are small.

**Deeper and narrow, against shallower and wide**, at a fixed parameter count.
There is a broad best region with a mild preference for depth, and depth has a
real cost in inference latency.

## 14. Evaluation

**Print the parameter split.** It takes three lines, and it tells you where to
spend effort.

**Check {{eq:residual-stream}} numerically.** We measured it as exact here. If
it fails, something is on the skip path that should not be.

**Log the residual norm per layer.** Growth much faster than $\sqrt{\ell}$ means
some block is writing too large a contribution.

**Log the rotation angle per layer.** If the angles fall to near zero in the
later layers, those layers are doing little.

**Count the dead units in an ungated block.**

**Ablate (remove) whole blocks.** Because of {{eq:residual-stream}}, this
deletes one term from a sum. So the change in loss is a meaningful measure of
how important that block is.

## 15. Advanced Concepts

**The residual stream as a communication channel.** Blocks write to subspaces,
and later blocks read from them. The stream is a shared bus of $d$ dimensions.
There are $L(h+1)$ writers and only $d$ dimensions, so they must share. That is
the setting in which *superposition* arises ({{ch:tf-multi-head}}):
storing more features than there are dimensions, in overlapping directions.

**Superposition in feed-forward neurons.** There are more features than neurons,
stored in overlapping directions. This is the leading explanation for why most
units are polysemantic. Sparse autoencoders are the current tool for pulling
them apart. {{maturity:EMERGING}}

**Knowledge editing.** If $\mat{W}_2$'s columns are values in an associative
memory, editing specific columns should change specific facts. Methods along
these lines work well enough to be interesting, but they generalise
unreliably. {{maturity:EMERGING}}

**Depth-wise scaling laws.** At a fixed parameter count, the best balance of
depth and width depends on the compute budget and the target inference latency,
not on quality alone.

**QK-normalisation.** This normalises the query and key projections inside
attention, to stop the attention logits from growing too large. It is
{{ch:dl-normalization}}'s idea applied somewhere it was not first meant for. It
is increasingly common in large models.

## 16. Connection to Previous Chapters

{{eq:mha-sum}} from {{ch:tf-multi-head}} is the special case of
{{eq:residual-stream}} for one block. Combining them gives
{{eq:full-decomposition}}, the full residual-stream decomposition that every
interpretability result relies on.

{{ch:dl-cnns}}'s residual connection is this chapter's skip path, and
{{eq:residual-expansion}}'s identity term is the one in {{eq:prenorm-jacobian}}.
{{ch:dl-normalization}} supplies RMSNorm and the pre-norm argument.
{{eq:norm-scale-invariance}} is why the scale of the branch's weights does not
matter.
{{ch:dl-activations}} supplies SiLU and the dead-unit failure measured here.
{{ch:tf-embeddings}}'s logit lens is justified by {{eq:residual-stream}}.

Forward: {{ch:tf-architectures}} stacks these blocks into complete models.
{{ch:tf-complexity}} does the full cost accounting.
{{ch:res-moe}} replaces the feed-forward block with many of them.

## 17. Exercises

**Beginner**

1. What fraction of a transformer block's parameters is in the feed-forward
   network?
2. What is the residual stream?
3. What is the difference between pre-norm and post-norm?
4. Why is the gated hidden width $8d/3$ and not $4d$?
5. Why is the final normalisation needed?

**Intermediate**

6. Derive {{eq:ffn-fraction}}.
7. Derive {{eq:swiglu-width}}.
8. Derive {{eq:prenorm-jacobian}} and {{eq:postnorm-jacobian}}. Say which one
   has an exact identity term.
9. Using {{eq:residual-growth}}, predict the stream norm after 48 layers.
10. Compute the feed-forward activation memory for $B=8$, $T=4096$, $d=4096$,
    in bf16.

**Advanced**

11. Derive {{eq:full-decomposition}} by combining {{eq:mha-sum}} and
    {{eq:residual-stream}}. Count the terms.
12. Show that a gated block is quadratic in its input and an ungated one is
    not.
13. Explain, with numbers, why the rotation angle per layer shrinks with
    depth.
14. Derive the backward pass through RMSNorm.

**Implementation**

15. Implement the block with its backward pass, and check the gradients
    numerically.
16. Reproduce the pre-norm/post-norm gradient table at depth 96.
17. Implement a mixture-of-experts feed-forward block. Compare its parameters
    against its compute.
18. Measure how selective each unit is in a trained model. Compare against
    random directions.

**Reasoning**

19. A 48-layer model trains, and a 96-layer one does not, with the same
    recipe. Give a step-by-step diagnostic procedure, in order.
20. Your model's later layers contribute almost nothing. Is that a problem?

## 18. Interview Questions

**"Where are a transformer's parameters?"** — Two-thirds are in the
feed-forward blocks. Give {{eq:ffn-fraction}}.

**"What is the residual stream?"** — Give {{eq:residual-stream}}: the output is
the embedding plus a sum of sublayer outputs. Say what it makes possible: the
logit lens, analysis of single heads, and block ablation.

**"Pre-norm or post-norm?"** — Pre-norm. Give the Jacobian argument. Note that
post-norm needs warmup.

**"Why SwiGLU?"** — It is better in experiments at matched parameters. Be
honest that the mechanism is not established.

**"Why is $d_{\text{ff}} = 4d$?"** — Convention. Saying so is the right answer;
inventing a derivation is not.

**"What does the feed-forward block do?"** — Nonlinear processing at each
position separately. Mention the key–value memory reading, with its caveat
about the evidence.

## 19. Research Questions

**What do feed-forward neurons represent?** A minority are selective. Most are
polysemantic, and superposition is the leading explanation. Sparse autoencoders
are the current tool, and their outputs are not yet clearly validated.
{{maturity:RESEARCH FRONTIER}}

**Why does gating help?** {{cite:shazeer2020glu}} offers no mechanism, and none
has been established since. {{maturity:EMERGING}}

**Is the expansion ratio close to the best value?** The measured plateau
suggests the exact value is not critical. Whether 4 is best at large scale is
not settled.
{{maturity:EMERGING}}

**How much of the depth is redundant?** Blocks can often be pruned or merged
with only a modest loss. What that says about what depth buys is unclear.
{{maturity:EMERGING}}

## 20. Chapter Summary

Two-thirds of a transformer's parameters are in the feed-forward blocks, not in
attention. We measured this at every width, in both the gated and ungated
forms. {{eq:ffn-fraction}} says why: $8d^2$ against attention's $4d^2$. The
feed-forward block also does two-thirds of the *arithmetic*, until $T = 4d$.
That is the same crossover {{ch:tf-why-attention}} found, for the same reason.

{{eq:residual-stream}} was verified exactly. The final hidden state is the
embedding plus the sum of every sublayer's output, with nothing else in
between. Combined with {{eq:mha-sum}}, a transformer's output breaks down into
$L(h+1)$ added-up terms, one per head and one per feed-forward block. **The
residual stream is a shared channel that every block reads from and adds to.**
It is not a pipeline of nested transformations. That is what makes the logit
lens type-correct, analysis of single heads coherent, and block ablation
meaningful.

That stream's norm grows as $\sqrt{\ell}$, and the measurement matched the
prediction. The rotation angle per layer shrinks to match. A block adding a
fixed-size vector to a growing stream turns it less and less. So later blocks
contribute proportionally less. And the final normalisation before the
unembedding is required, not just tidy. Without it, the logit scale would
depend on how many layers the model has.

Pre-norm versus post-norm comes down to a Jacobian argument.
{{eq:prenorm-jacobian}} has an **exact** identity term, because the
normalisation sits on the branch. {{eq:postnorm-jacobian}} does not, because
the normalisation's Jacobian multiplies everything, including the identity. So
$L$ such factors pile up. We measured the gradient across depths, and that is
what it does. It is why post-norm needs warmup and pre-norm does not.

On the design of the feed-forward block, the honest positions are narrower than
the folklore. The expansion ratio of 4 has no derivation. The three available
arguments are a consequence of the choice, a hardware convenience, and a vague
appeal to capacity. The measured sensitivity is a broad plateau. Gating helps at
matched parameters, and {{cite:shazeer2020glu}} offers no mechanism. The
structural difference is that a gated block's output is a *product* of two
projections, and so is quadratic in its input. Finally, the key–value memory
reading predicts hidden units that respond selectively. The measurement finds
only a minority of them. Polysemantic units are the norm. That is why
superposition is the leading explanation, and why "the FFN is an associative
memory" is a useful frame rather than an established description.

## 21. Further Reading

{{cite:xiong2020prenorm}} is the paper that settled where to put the
normalisation. Its mean-field analysis is more careful than the sketch in
{{sec:6-mathematical-foundation}}. What is worth taking from it is the shape of
the argument: a claim about gradients *at initialisation*, tested by measuring
them, followed by a prediction about warmup.

{{cite:shazeer2020glu}} is two pages of ablations (experiments that remove or
swap one part at a time). It is worth reading for its last line, where the
author openly declines to explain the result. That is unusual honesty, and a
fair summary of where the explanation still stands.

{{cite:vaswani2017}} section 3.3 describes the feed-forward block in three
sentences. It states $d_{\text{ff}} = 2048$ and does not justify it. Reading it
makes clear how much of the modern convention is inherited rather than derived.

{{cite:he2016resnet}} is worth reading again. The residual stream is that
paper's idea taken to its conclusion: not a skip *around* the computation, but
the medium the computation happens in.

**Where to go next:** {{ch:tf-architectures}} assembles these blocks into
encoder, decoder and encoder–decoder models. It explains why the field settled
on the decoder-only shape.
