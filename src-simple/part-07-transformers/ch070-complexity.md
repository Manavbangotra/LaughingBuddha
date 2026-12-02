---
id: tf-complexity
number: 70
part: VII
tier: full
status: reviewed
requires: [tf-masking-kv, tf-ffn-residual, tf-multi-head, dl-forward, dl-backprop]
provides: [transformer-flops, activation-memory-transformer, attention-memory,
           quadratic-cost, roofline-transformer, training-compute,
           chinchilla-accounting, memory-vs-compute]
citations: [vaswani2017, dao2022flash, kaplan2020scaling, hoffmann2022chinchilla]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

1. Count every FLOP in a transformer's forward and backward pass. A *FLOP* is
   one floating-point operation, such as a single multiply or a single add.
2. Derive the $6ND$ rule for training compute, and say what it leaves out.
3. Separate the costs that grow with $T$ (the number of tokens in the context)
   from the costs that grow with $T^2$.
4. Add up the memory that training needs: parameters, gradients, optimiser
   state and activations.
5. Explain why attention's *memory* grows with the square of the context, even
   when attention does only a small share of the arithmetic.
6. Use the roofline model to decide whether an operation is limited by
   arithmetic (compute-bound) or by moving data (memory-bound).
7. Estimate the cost of a training run, or of serving a model to users, from
   first principles. "First principles" means from the basic formulas, without
   needing to run anything.

## 2. Why This Matters

**People often say "attention is quadratic". That is true, and it is often
used wrongly.** "Quadratic" means the cost grows with the square of the context
length: double the context and the cost goes up four times. Attention is
quadratic in *memory* always. It is quadratic in *FLOPs* (arithmetic) only past
$T \approx 6d$, where d is the model's width. Below that threshold, other parts
cost more: the linear projections and the feed-forward block. If you mix up the
two, you end up optimising the wrong thing. {{cite:dao2022flash}} is the clearest
evidence. Its method attacks the memory cost and leaves the arithmetic exactly
as it was.

**The $6ND$ rule lets you cost a training run on the back of an envelope.**
Here N is the number of parameters and D is the number of training tokens. The
rule says training takes six FLOPs per parameter per token. Everything else is
engineering detail. It is the single most useful number in large-scale machine
learning, and it takes only four lines to derive.

**Memory, not compute, is what usually stops you.** A model may have enough
arithmetic power available and still fail. It runs out of room for
activations, for optimiser state, or for the KV cache long before it runs out
of FLOPs. {{sec:6-mathematical-foundation}} adds up all four of these.

**Every optimisation in {{ch:tf-efficient}} targets one line of this
accounting.** Without the accounting, those techniques are just a list to
memorise. With it, each one is an obvious answer to one specific cost. Think of
a household budget: once you know where the money goes, each saving tip makes
sense.

## 3. Prerequisites

You need these earlier chapters:

{{ch:tf-masking-kv}} for the split between prefill and decode, and for the KV
cache.
{{ch:tf-ffn-residual}} for how parameters and FLOPs divide inside a block.
{{ch:tf-multi-head}} for the cost of attention.
{{ch:dl-forward}} for the roofline model and arithmetic intensity. This chapter
is that chapter applied to one architecture.
{{ch:dl-backprop}} for the three-times rule (a backward pass costs about twice
a forward pass, so a whole step costs about three forwards).

## 4. Intuitive Explanation

### 4.1 Four numbers

Everything in this chapter is one of four quantities:

```text
   FLOPs      how much arithmetic
   bytes      how much memory traffic
   capacity   how much memory is occupied
   depth      how long the critical path is
```

In plain words: how many sums the chip must do, how much data it must move,
how much space the data takes up, and how many steps must happen one after
another.

These four fail independently. A model can need few FLOPs and still run out of
memory space (long context). It can need little memory and still be limited by
how fast data moves (decoding one stream of text at a time). Or it can be fine
on all three and still be slow because it is very deep, so the steps must run
one after another.

**Naming which one is the binding limit is most of the skill.** The rest is
arithmetic. It is like a car trip: you might run out of fuel, time, or road,
and you need to know which one will stop you first.

### 4.2 Where the FLOPs are

Here is the arithmetic for one token in one layer:

```text
   attention projections   8d²        (Q, K, V, O)
   attention scores        4Td        (QKᵀ then AV)
   feed-forward           16d²        (two matrices of 4d width)
                         ─────
   total                  24d² + 4Td
```

Here d is the model width (the length of each token's vector) and T is the
context length.

**The quadratic term is $4Td$ and the linear terms are $24d^2$.** The first
grows with the context; the second does not. They are equal when $T = 6d$.
So for $d = 4096$, attention's quadratic part only overtakes the rest past
24,000 tokens.

That is the number to remember, because it goes against the usual story. At
ordinary context lengths, most of a transformer's work is multiplying by its
weight matrices, not attention. In plain words: the "expensive" attention part
is the smaller bill until the context gets very long.

### 4.3 Where the memory is

Memory has four main users, and each one dominates at a different time:

```text
   parameters       P · b                     fixed
   gradients        P · b                     training only
   optimiser state  2P · 4                    training only, fp32
   activations      B·T·(stuff) · b           training, scales with batch
   KV cache         2·b·L·g·d_k·T·B           serving only, scales with users
```

Here P is the number of parameters, b is the bytes per number (2 for bf16), B is
the batch size, L the number of layers, g the number of key-value head groups
and d_k the size of each head. *Optimiser state* is the extra numbers the Adam
optimiser keeps for each parameter. *Activations* are the in-between results
saved during the forward pass so the backward pass can use them. The *KV cache*
stores keys and values of earlier tokens while the model writes text.

**During training, activations usually take the most memory.** During serving,
the KV cache does. These are different problems with different fixes. A
technique aimed at one does nothing for the other.

### 4.4 The one genuinely quadratic thing

The $T \times T$ attention matrix. It holds one score for every pair of tokens
in the context.

```text
   per layer, per head:   T² floats
   times h heads, L layers, B sequences:  B·L·h·T²
```

At $B=8$, $L=32$, $h=32$, $T=8192$ in bf16 that is **1.1 terabytes**. Not
gigabytes. A terabyte is a thousand gigabytes, far more than any single chip
holds. This is the term that makes long contexts impossible, and it is why
FlashAttention mattered so much. FlashAttention computes attention without ever
writing this matrix to memory.

Notice what FlashAttention does *not* change. The $4Td$ FLOPs are still
performed. The KV cache is still stored. **It removes one specific term from
the memory accounting and nothing else.**

### 4.5 The 6ND rule

For a model with $N$ parameters trained on $D$ tokens:

$$
C \approx 6ND \ \text{FLOPs}
$$

The forward pass costs two FLOPs per parameter: one multiply and one add. The
backward pass costs four more. This comes from {{ch:dl-backprop}}'s
three-times rule: a full step costs one forward pass's worth plus two more.

**That is the whole derivation.** Take a 70B model (70 billion parameters)
trained on 2 trillion tokens:
$6 \times 7\times10^{10} \times 2\times10^{12} = 8.4\times10^{23}$ FLOPs. At
$10^{15}$ effective FLOP/s per accelerator, that is 27 accelerator-years. In
plain words: one chip would need 27 years. That is why such runs use thousands
of chips at once.

## 5. Formal Explanation

### 5.1 Parameters

Here is the full parameter count, and its usual short form:

$$
N = \underbrace{2Vd}_{\text{embeddings}}
 + \underbrace{L\big(4d^2 + 2d\,d_{\text{ff}}\big)}_{\text{blocks}}
 \approx 12Ld^2 \ \ \text{for } d_{\text{ff}}=4d,\ V \ll 6Ld
$$ (eq:transformer-params)

The short form drops the embeddings (the table that turns tokens into vectors,
and the matching output table). That is safe for large models and wrong for
small ones. {{ch:tf-embeddings}} measured where the switch happens.

### 5.2 Forward FLOPs

The forward pass costs, per token:

$$
F_{\text{fwd}} = \underbrace{2N}_{\text{all matmuls}}
 + \underbrace{4LTd}_{\text{attention scores and values}}
 + \underbrace{2dV}_{\text{unembedding}}
$$ (eq:forward-flops-transformer)

The first term is the key fact: **every parameter takes part in exactly one
multiply-accumulate per token.** A multiply-accumulate is one multiply followed
by one add, so it is 2 FLOPs. That is why $2N$ appears, and why the rule is so
simple.

The second term is the only part that does not belong to a parameter. The
score matrix and the weighted sum use no weights at all. They multiply the
token vectors with each other.

### 5.3 Training compute

The backward pass costs about twice the forward pass ({{ch:dl-backprop}}), so

$$
F_{\text{step}} \approx 3 F_{\text{fwd}} = 6N + 12LTd \ \text{per token}
$$ (eq:training-flops)

$$
C_{\text{total}} \approx 6ND\Big(1 + \frac{2LTd}{N}\Big)
 \approx 6ND\Big(1 + \frac{T}{6d}\Big)
$$ (eq:6nd-with-attention)

using $N \approx 12Ld^2$.

**The correction term is $T/6d$.** It tells you how much extra cost attention
adds on top of the plain rule. At $T = 2048$, $d = 4096$ it is 8%, which you can
safely ignore. At $T = 128000$, $d = 4096$ it is 5.2. So attention then costs
*five times* as much as all the parameters, and the $6ND$ rule is badly wrong.

> IMPORTANT: $6ND$ ignores long context. Quote it with the correction, or
> say which setting you are in. Most published compute figures use plain $6ND$.
> That is fine for the 2k–8k contexts they were computed at, and misleading for
> long-context training.

### 5.4 Activation memory

For each layer and each token, the backward pass needs these stored values:

$$
M_{\text{act}}^{\text{layer}} = b\Big(
 \underbrace{\vphantom{d_{\text{ff}}}\alpha d}_{\text{stream, norms, projections}}
 + \underbrace{d_{\text{ff}}}_{\text{FFN intermediate}}
 + \underbrace{hT}_{\text{attention matrix}}\Big)
$$ (eq:activation-memory-transformer)

Here $\alpha \approx 10$ counts the various in-between results that a simple
implementation keeps.

The total is $M_{\text{act}} = BTL\,M^{\text{layer}}$: the per-layer figure,
times every token in the batch, times every layer. So

$$
M_{\text{act}} = b\,BTL\big(\alpha d + 4d + hT\big)
$$ (eq:total-activation-memory)

**The $hT$ term is the attention matrix, and it is the only quadratic one.**
It becomes the biggest when $hT > (\alpha+4)d$, that is $T > 14d/h$. For
$d=4096$, $h=32$: $T > 1792$ tokens.

**So past a couple of thousand tokens, the attention matrix is the largest
single user of training memory.** That is the term FlashAttention removes.

### 5.5 Total training memory

Now add everything training must keep in memory:

$$
M_{\text{train}} = \underbrace{bN}_{\text{weights}}
 + \underbrace{bN}_{\text{gradients}}
 + \underbrace{8N}_{\text{Adam, fp32}}
 + \underbrace{4N}_{\text{fp32 master}}
 + M_{\text{act}}
$$ (eq:training-memory)

The terms are: the weights; their gradients; Adam's two running averages for
each weight, kept in 32-bit (fp32) numbers; and an fp32 "master" copy of the
weights. *Mixed precision* means you compute in 16-bit numbers but keep these
extra 32-bit copies for accuracy. With $b = 2$: $2N + 2N + 8N + 4N = 16N$ bytes,
before a single activation. **A 7B model needs 112 GB of state to train and
14 GB to serve.** In plain words: training needs eight times the memory that
simply running the model does.

### 5.6 The complexity table

The table below collects every cost in one place.

{#tbl:transformer-complexity caption="Every cost in a transformer, by what it scales with. The last column is the technique that attacks it, and the table is the map for the next chapter."}

| Quantity | Scaling | Dominant when | Attacked by |
|---|---|---|---|
| Parameter FLOPs | $O(NT)$ | always | sparsity, MoE |
| Attention FLOPs | $O(LT^2d)$ | $T > 6d$ | sparse/linear attention |
| Attention memory | $O(BLhT^2)$ | $T > 14d/h$ | FlashAttention |
| Activation memory | $O(BTLd)$ | large batch | checkpointing |
| Optimiser state | $O(N)$ | always, training | sharding, 8-bit Adam |
| KV cache | $O(BLgd_kT)$ | serving | GQA, quantisation |
| Decode bandwidth | $O(N + Lgd_kT)$ | serving | batching, speculation |

The "O( )" notation, called *big-O*, says what a cost grows with, ignoring
fixed multipliers.

### 5.7 Serving cost, per request

Training cost is one number. Serving cost is two numbers, and they grow in
different ways. *Prefill* is the phase where the model reads the whole prompt
at once. *Decode* is the phase where it writes the answer, one token at a time.

$$
C_{\text{req}} \approx \underbrace{2NT + 4LdT^2}_{\text{prefill}}
 + \underbrace{n\big(2N + 4Lgd_k\bar{n}\big)}_{\text{decode}}
$$ (eq:request-flops)

Here $T$ is the prompt length, $n$ is the number of output tokens and
$\bar{n} \approx T + n/2$ is the average context length during decoding.

**Prefill is quadratic in the prompt and decode is linear in the output.** So
each half dominates in a different setting. Take a retrieval-augmented
question: a 32k prompt full of looked-up documents and a 200-token answer. That
is almost all prefill. Now take an agent loop with a 500-token prompt and 4k of
reasoning. That is almost all decode.

The bytes moved tell a different story again, and that story sets the bill:

$$
B_{\text{req}} \approx \underbrace{bN}_{\text{prefill, once}}
 + \underbrace{n\,bN}_{\text{decode, every token}}
$$ (eq:request-bytes)

**Decode reads the entire model once for every output token. Prefill reads it
once in total.** That one difference is why every provider charges several
times more for output tokens than for input tokens. It is arithmetic, not a
business choice about profit. {{ch:tf-masking-kv}} reached the same result
from the other direction. In plain words: reading a whole library once is
cheap; walking back to every shelf for every word you write is not.

## 6. Mathematical Foundation

### 6.1 Why every parameter costs exactly 2 FLOPs per token

Take a weight matrix $\mat{W} \in \R^{m\times n}$ and apply it to a vector. That
takes $mn$ multiply-accumulates, which is $2mn$ FLOPs by the standard way of
counting. And $\mat{W}$ has exactly $mn$ parameters. So the FLOPs are always
twice the parameter count.

So for any network built from matrix multiplications:

$$
F_{\text{fwd}} = 2 \times (\text{number of parameters used per token})
$$ (eq:two-flops-per-param)

$\square$

This is why the first term of {{eq:forward-flops-transformer}} is $2N$ and not
something special to transformers. **It holds for any dense architecture.**
("Dense" means every parameter is used for every token.) It is also the reason
the $6ND$ rule works beyond transformers.

The exceptions are exactly the operations that have no parameters: attention's
scores and weighted sum, the normalisations, and the activation functions. Only
the first of these is large.

### 6.2 The backward factor of three, precisely

From {{ch:dl-backprop}}: a matrix multiply $\vec{y} = \mat{W}\vec{x}$ needs two
matrix multiplies in the backward pass. One is $\bar{\vec{x}} = \mat{W}\T\bar{\vec{y}}$,
the gradient for the input. The other is $\bar{\mat{W}} = \bar{\vec{y}}\vec{x}\T$,
the gradient for the weights. Each is the same size as the forward one.

$$
F_{\text{step}} = F_{\text{fwd}} + 2F_{\text{fwd}} = 3F_{\text{fwd}}
$$ (eq:three-times-rule)

Hence $6N$ per token for the parameters: 2 for forward, 4 for backward.

Two caveats are worth stating, because they are where the rule leaks.

**The first layer does not need $\bar{\vec{x}}$**, because nothing comes before
it. That saves one matmul out of $3L$, which is negligible.

**Gradient checkpointing adds a forward pass.** Gradient checkpointing saves
memory by throwing away some activations and computing them again during the
backward pass. That makes a step cost $4F_{\text{fwd}}$ and turns $6ND$ into
$8ND$. Published compute figures rarely say whether checkpointing was used.
That is a real reason why your numbers may not match someone else's when you
try to reproduce their work.

### 6.3 Where the quadratic term takes over, exactly

Set the attention FLOPs equal to the parameter FLOPs per token:

$$
4LTd = 2N = 24Ld^2
\quad\Longleftrightarrow\quad
T = 6d
$$ (eq:flop-crossover)

And for memory, using {{eq:total-activation-memory}}:

$$
hT = (\alpha + 4)d
\quad\Longleftrightarrow\quad
T = \frac{(\alpha+4)d}{h} \approx \frac{14d}{h}
$$ (eq:memory-crossover)

**The two crossovers differ by a factor of $6h/14 \approx 14$ for $h = 32$.**
In plain words: memory turns quadratic at a context about 14 times shorter than
the one where arithmetic does.

That gap is the whole reason "attention is quadratic" is confusing. For a
typical model, memory goes quadratic at $T \approx 1800$. FLOPs go quadratic
only at $T \approx 24000$. Between those two lengths is where most models
actually work. **There, attention is a memory problem and not a compute
problem.**

{{cite:dao2022flash}} is exactly the response to that observation. That is why
its title talks about *IO-awareness* (awareness of data moving in and out of
memory) and says nothing about arithmetic.

### 6.4 The roofline for each phase

Recall from {{ch:dl-forward}}: an operation's *arithmetic intensity*
$I = W/Q$ is the number of FLOPs it does per byte it moves. Every chip has a
*ridge point* $\pi/\beta$: its peak FLOP rate divided by its memory bandwidth.
If the intensity falls below the ridge point, the operation is memory-bound.
The chip spends its time waiting for data, not computing.

**Training and prefill.** Each layer does $24Td^2 + 4T^2d$ FLOPs and moves
roughly $b(12d^2 + 3Td + hT^2)$ bytes. For $T \gg 1$ and $d \gg 1$ (both large),
this is $O(T d^2)$ FLOPs over $O(bTd)$ bytes, giving

$$
I_{\text{prefill}} \approx \frac{24d}{b} \cdot \frac{1}{1 + \dots}
$$

For $d = 4096$, $b = 2$, this is in the thousands. **Firmly compute-bound.** The
chip is busy doing arithmetic.

**Decode.** From {{ch:tf-masking-kv}}'s {{eq:decode-intensity}}, the intensity is
$2B/b$. That is 1 at batch size 1 in bf16. **Firmly memory-bound**, by three
orders of magnitude (about a thousand times). The chip mostly waits.

**These are the two extremes of the roofline, in the same model, minutes
apart.** No single optimisation helps both. This is why companies more and more
run prefill and decode on different hardware.

### 6.5 Compute-optimal allocation

Say you have a fixed compute budget $C \approx 6ND$. How should you split it
between model size $N$ and number of tokens $D$?

{{cite:kaplan2020scaling}} found that loss falls as a power law in $N$, $D$ and
$C$. (A *power law* is a smooth curve where doubling the input always cuts the
loss by the same fraction.) They advised spending most of any extra budget on
$N$, the model size.
{{cite:hoffmann2022chinchilla}} redid the analysis with a corrected
learning-rate schedule and found the opposite balance:

$$
N_{\text{opt}} \propto C^{0.5},
\qquad
D_{\text{opt}} \propto C^{0.5}
\quad\Longrightarrow\quad
D_{\text{opt}} \approx 20 N_{\text{opt}}
$$ (eq:chinchilla)

**Roughly 20 tokens per parameter.** Models trained before this were badly
undertrained. For example, a 175B model trained on 300B tokens has 1.7 tokens
per parameter, about a twelfth of the best amount. In plain words: it was a big
engine given far too little fuel.

> NOTE: {{eq:chinchilla}} gives the lowest training loss for a fixed *training*
> budget. It says nothing about the cost of using the model afterwards
> (inference). A model that will serve billions of tokens should be *smaller
> and trained longer* than Chinchilla-optimal. The reason is that inference cost
> grows with $N$ and not with $D$. That is why modern open-weight models are
> trained far past 20 tokens per parameter.

### 6.6 The inference-aware correction

Here is the total lifetime cost for a model that serves $D_{\text{inf}}$ tokens:

$$
C_{\text{total}} \approx \underbrace{6ND_{\text{train}}}_{\text{training}}
 + \underbrace{2ND_{\text{inf}}}_{\text{inference}}
$$ (eq:lifetime-cost)

Inference costs $2N$ per token, not $6N$, because there is no backward pass.

Take a model that serves $10^{14}$ tokens over its life. That is plausible for
a popular API. Inference at $2N$ per token costs more than training at
$6ND_{\text{train}}$ once $D_{\text{inf}} > 3D_{\text{train}}$. That is easy to
reach. In plain words: once the model has answered three times as many tokens
as it was trained on, running it has cost more than building it.

**So for a widely used model, most of the lifetime compute is inference.** Then
the best $N$ is smaller than {{eq:chinchilla}}'s. That one observation explains
most of the difference between training practice in 2022 and in 2026.

## 7. Internal Mechanics

### 7.1 What the FLOP count omits

$6ND$ counts matrix multiplies and nothing else. It leaves out:

```text
   normalisations       O(BTLd)     memory-bound, cheap in FLOPs
   activations          O(BTLd_ff)  same
   softmax              O(BLhT²)    same order as the scores
   the optimiser step   O(N)        memory-bound, per step not per token
   dropout, masking     O(...)      elementwise
```

None of these adds much to the FLOP total. But together they can take a large
share of the *time*. They are all bandwidth-bound: limited by how fast data
moves, not by arithmetic. ({{ch:dl-forward}} measured a quarter of a small
model's step going to this kind of elementwise work. *Elementwise* means an
operation done separately on each number, like adding one to every entry.)

**That is why measured MFU stays well below 100%, even for a perfectly built
model.** *MFU*, model FLOPs utilisation, is the share of the chip's peak
arithmetic speed that the model actually uses. Reported figures of 40–55% are
good. The gap is mostly these terms plus communication between chips.

### 7.2 Sequence length in the batch

Memory grows with $B \times T$, the batch size times the sequence length. So you
can spend a fixed number of tokens as many short sequences or a few long ones.
Most training pipelines *pack* sequences (join them end to end) to a fixed
length, so that this number stays constant.

The attention term does *not* stay constant under packing. It costs $hT^2$ per
sequence. So $B$ sequences of length $T$ cost $BhT^2$. But one sequence of
length $BT$ costs $h(BT)^2 = B^2hT^2$. **Packing short sequences together is
quadratically cheaper than one long one.** There is a catch. The attention
mask must stop tokens from looking at other sequences in the same pack. That is
a real implementation detail, and getting it wrong gives wrong results.

### 7.3 Estimating a run

Here is the procedure. It is worth learning by heart:

```text
   1.  N from the architecture           eq. 70.1
   2.  C = 6ND (+ correction if T large) eq. 70.5
   3.  wall-clock = C / (accelerators × peak × MFU)
   4.  memory = 16N + activations        eq. 70.9
   5.  check memory fits BEFORE step 3
```

Step 5 is the one people skip, and it is the one that fails.

### 7.4 Measuring rather than estimating

MFU is the ratio of the FLOPs you achieved to the peak FLOPs:

$$
\text{MFU} = \frac{6ND_{\text{observed}}/t}{\text{peak FLOP/s}}
$$ (eq:mfu)

It is the right headline number for a training run, because you can compare it
across models and hardware. A low MFU points at one of three things:
communication, data loading, or the elementwise terms of
{{sec:7-internal-mechanics}}. You find out which one by profiling (measuring
where the time goes), not by guessing.

### 7.5 Precision changes the accounting

If you halve $b$ (the bytes per number), every memory term and every
bandwidth term halves too. The FLOP count stays the same. But chips run faster
at lower precision, so the FLOPs you can actually get roughly double.

**So quantisation saves memory in direct proportion, and speeds up
memory-bound work in roughly direct proportion. It does not change the
arithmetic.** (*Quantisation* means storing numbers with fewer bits.) That is
why it helps decode hugely and prefill much less ({{part:15}}).

## 8. Implementation

The first listing counts every cost for four model sizes, from GPT-2 small up
to 70B. It checks the parameter formula, then finds where attention's FLOPs
and attention's memory each overtake everything else.

```python {tier=A name=counting-flops-and-memory}
"""Every cost in a transformer, counted (eqs. 70.1-70.9)."""
import numpy as np


class Config:
    def __init__(self, name, V, L, d, h, d_ff=None, g=None, b=2):
        self.name, self.V, self.L, self.d, self.h = name, V, L, d, h
        self.d_ff = d_ff or 4 * d
        self.g = g if g is not None else h
        self.dk = d // h
        self.b = b

    def params(self):
        emb = 2 * self.V * self.d
        blocks = self.L * (4 * self.d ** 2 + 2 * self.d * self.d_ff)
        return emb + blocks, emb, blocks

    def fwd_flops_per_token(self, T):
        """Eq. 70.2."""
        N, emb, blocks = self.params()
        param_flops = 2 * (blocks + self.V * self.d)   # blocks + unembedding
        attn_flops = 4 * self.L * T * self.d
        return param_flops + attn_flops, param_flops, attn_flops

    def act_bytes_per_token(self, T):
        """Eq. 70.6-70.7, alpha = 10."""
        per_layer = self.b * (10 * self.d + self.d_ff + self.h * T)
        return self.L * per_layer

    def kv_bytes_per_token(self):
        return 2 * self.b * self.L * self.g * self.dk


MODELS = [
    Config("GPT-2 small", 50257, 12, 768, 12),
    Config("1.3B", 50257, 24, 2048, 16),
    Config("7B (GQA 8)", 32000, 32, 4096, 32, d_ff=11008, g=8),
    Config("70B (GQA 8)", 128000, 80, 8192, 64, d_ff=28672, g=8),
]

print("=" * 72)
print("parameters (eq. 70.1)")
print("=" * 72)
print(f"{'model':<14} {'total':>12} {'embeddings':>12} {'blocks':>12} "
      f"{'embed %':>9} {'12Ld^2 approx':>15} {'error':>8}")
for c in MODELS:
    N, emb, blk = c.params()
    approx = 12 * c.L * c.d ** 2
    print(f"{c.name:<14} {N / 1e9:>11.2f}B {emb / 1e9:>11.3f}B "
          f"{blk / 1e9:>11.2f}B {emb / N:>9.1%} {approx / 1e9:>14.2f}B "
          f"{abs(approx - N) / N:>7.1%}")

print("\nThe 12Ld^2 approximation is good for large models and poor for")
print("small ones, and the embed-% column says why — it drops the")
print("embeddings, which are a third of GPT-2 small and one per cent of a")
print("70B model. That is Chapter 66's crossover appearing in the FLOP")
print("accounting.")
print("\nNote also that the 7B and 70B rows use a gated feed-forward block,")
print("so d_ff is about 8d/3 across three matrices rather than 4d across")
print("two — the 12Ld^2 shorthand still lands close because eq. 67.6 was")
print("chosen to keep the parameter count matched.")

# --- section 6.3: where the quadratic term takes over -----------------------
print("\n" + "=" * 72)
print("where attention's FLOPs overtake everything else (eq. 70.10)")
print("=" * 72)
print(f"{'model':<14} {'6d (predicted)':>16} " +
      " ".join(f"{f'T={T}':>14}" for T in (2048, 8192, 32768, 131072)))
print(f"{'':<14} {'':>16} " +
      " ".join(f"{'attn % of FLOPs':>14}" for _ in range(4)))
for c in MODELS:
    row = []
    for T in (2048, 8192, 32768, 131072):
        tot, par, att = c.fwd_flops_per_token(T)
        row.append(att / tot)
    print(f"{c.name:<14} {6 * c.d:>16,} " +
          " ".join(f"{x:>14.1%}" for x in row))

print("\nEq. 70.10 says the crossover — where attention is half the FLOPs —")
print("is at T = 6d. The columns confirm it: attention is a minority of the")
print("arithmetic at every context below that and a majority above.")
print("\nFor a 70B model that threshold is about 49,000 tokens. So at any")
print("ordinary context length a transformer is dominated by matrix")
print("multiplications against WEIGHTS, not by attention — which is the")
print("opposite of the usual framing.")

# --- but the memory crossover is much earlier -------------------------------
print("\n" + "=" * 72)
print("...but attention's MEMORY overtakes much earlier (eq. 70.11)")
print("=" * 72)
print(f"{'model':<14} {'14d/h (predicted)':>19} " +
      " ".join(f"{f'T={T}':>14} " for T in (2048, 8192, 32768)))
print(f"{'':<14} {'':>19} " +
      " ".join(f"{'attn % of act':>15}" for _ in range(3)))
for c in MODELS:
    row = []
    for T in (2048, 8192, 32768):
        per_layer_other = c.b * (10 * c.d + c.d_ff)
        per_layer_attn = c.b * c.h * T
        row.append(per_layer_attn / (per_layer_other + per_layer_attn))
    print(f"{c.name:<14} {14 * c.d // c.h:>19,} " +
          " ".join(f"{x:>15.1%}" for x in row))

print("\nEq. 70.11 puts this crossover at 14d/h, which is roughly FOURTEEN")
print("TIMES EARLIER than the FLOP crossover for a typical head count.")
print("\nThat gap is the entire reason 'attention is quadratic' is")
print("confusing. Memory goes quadratic around two thousand tokens; FLOPs")
print("only around fifty thousand. In between — which is where most models")
print("operate — attention is a MEMORY problem and not a compute problem.")
print("\nAnd that is precisely why FlashAttention's title says IO-awareness")
print("and says nothing about arithmetic: it removes the memory term and")
print("performs the same FLOPs.")

# --- the absolute numbers ---------------------------------------------------
print("\n" + "=" * 72)
print("the attention matrix, in absolute terms (section 4.4)")
print("=" * 72)
print(f"{'model':<14} {'batch':>6} " +
      " ".join(f"{f'T={T}':>13}" for T in (2048, 8192, 32768)))
for c in MODELS[2:]:
    for B in (1, 8):
        row = [c.b * B * c.L * c.h * T * T / 1e9
               for T in (2048, 8192, 32768)]
        print(f"{c.name:<14} {B:>6} " +
              " ".join(f"{x:>12,.0f}G" for x in row))

print("\nThose are the attention matrices alone, in gigabytes, if they are")
print("materialised. At a 32k context the numbers are in the hundreds of")
print("terabytes — not a memory-pressure problem, an impossibility.")
print("\nFlashAttention makes them zero by never writing the matrix out.")
print("That is the single largest term in the training-memory accounting")
print("above about two thousand tokens, and removing it is what made long")
print("contexts feasible at all.")
```

The second listing checks the 6ND rule and its correction. It then costs
three training runs, compares real models with the Chinchilla ratio, and shows
why serving changes the best model size. It ends with the memory needed for
training.

```python {tier=A name=the-6nd-rule}
"""The 6ND rule (eqs. 70.4-70.5), its correction term, and estimating a
training run.
"""
import numpy as np


def params(V, L, d, d_ff=None):
    d_ff = d_ff or 4 * d
    return 2 * V * d + L * (4 * d * d + 2 * d * d_ff)


print("=" * 72)
print("the 6ND rule and its correction (eqs. 70.4-70.5)")
print("=" * 72)
print("6ND counts only the parameter matmuls. The attention term adds a")
print("relative correction of T/(6d).\n")
print(f"{'model':<14} {'d':>7} " +
      " ".join(f"{f'T={T // 1024}k':>12}" for T in (2048, 8192, 32768, 131072)))
print(f"{'':<14} {'':>7} " +
      " ".join(f"{'6ND error':>12}" for _ in range(4)))
for name, V, L, d, dff in (("GPT-2 small", 50257, 12, 768, None),
                           ("7B", 32000, 32, 4096, 11008),
                           ("70B", 128000, 80, 8192, 28672)):
    N = params(V, L, d, dff)
    row = []
    for T in (2048, 8192, 32768, 131072):
        exact = 6 * N + 12 * L * T * d
        row.append(exact / (6 * N) - 1)
    print(f"{name:<14} {d:>7,} " + " ".join(f"{x:>11.1%}" for x in row))

print("\nAt the 2k-8k contexts most published compute figures were computed")
print("at, the correction is a few per cent and 6ND is fine. At 128k it is")
print("a factor of several and 6ND is badly wrong.")
print("\nSo quote 6ND with the regime it applies to. A long-context training")
print("run costed with plain 6ND will come in far over budget, and the")
print("error is entirely predictable from eq. 70.5.")

# --- costing a run ----------------------------------------------------------
print("\n" + "=" * 72)
print("costing a training run (section 7.3)")
print("=" * 72)
PEAK = 1e15          # effective FLOP/s per accelerator, bf16
print(f"assuming {PEAK / 1e12:.0f} TFLOP/s peak per accelerator\n")
print(f"{'model':<10} {'N':>8} {'D tokens':>10} {'C (FLOP)':>11} "
      f"{'accel-days @ MFU':>18}")
for name, V, L, d, dff, D in (("1B", 32000, 24, 2048, None, 20e9),
                              ("7B", 32000, 32, 4096, 11008, 2e12),
                              ("70B", 128000, 80, 8192, 28672, 15e12)):
    N = params(V, L, d, dff)
    C = 6 * N * D
    for mfu in (0.45,):
        days = C / (PEAK * mfu) / 86400
        print(f"{name:<10} {N / 1e9:>7.1f}B {D / 1e12:>9.1f}T "
              f"{C:>11.2e} {days:>15.0f} d")

print("\nThose are single-accelerator days; divide by the fleet size. A 70B")
print("run at 15T tokens is about 160 accelerator-years, which on 2048")
print("devices is under a month — and that arithmetic is the whole reason")
print("large-model training is a capital-expenditure question.")

# --- section 6.5: compute-optimal allocation --------------------------------
print("\n" + "=" * 72)
print("compute-optimal allocation (eq. 70.12)")
print("=" * 72)
print("Chinchilla: at a fixed TRAINING budget, N and D should both scale as")
print("sqrt(C), giving about 20 tokens per parameter.\n")
print(f"{'model':<16} {'N':>8} {'D actual':>10} {'tokens/param':>14} "
      f"{'Chinchilla D':>14} {'ratio':>8}")
HIST = [("GPT-3 (2020)", 175e9, 300e9),
        ("Chinchilla (2022)", 70e9, 1.4e12),
        ("Llama-2 7B (2023)", 7e9, 2e12),
        ("modern 8B (2024+)", 8e9, 15e12)]
for name, N, D in HIST:
    print(f"{name:<16} {N / 1e9:>7.0f}B {D / 1e12:>9.2f}T "
          f"{D / N:>14.1f} {20 * N / 1e12:>13.2f}T {D / (20 * N):>8.2f}x")

print("\nGPT-3 is at 1.7 tokens per parameter — about a twelfth of optimal,")
print("which is what Hoffmann et al. established. And modern small models")
print("are at hundreds of tokens per parameter, an order of magnitude PAST")
print("Chinchilla-optimal.")
print("\nBoth of those look like mistakes and only one is. Eq. 70.12")
print("minimises loss for a fixed TRAINING budget and says nothing about")
print("inference, which is the next table.")

# --- section 6.6: the inference-aware correction ----------------------------
print("\n" + "=" * 72)
print("why modern models are 'overtrained' (eq. 70.13)")
print("=" * 72)
print("Lifetime compute is 6*N*D_train + 2*N*D_inference. Inference is 2N")
print("per token because there is no backward pass.\n")
print(f"{'served tokens':>15} " +
      " ".join(f"{f'{n / 1e9:.0f}B model':>16}" for n in (8e9, 70e9)))
print(f"{'':>15} " +
      " ".join(f"{'train / total':>16}" for _ in range(2)))
for Dinf in (1e11, 1e13, 1e15, 1e17):
    row = []
    for N, Dtr in ((8e9, 15e12), (70e9, 15e12)):
        tr = 6 * N * Dtr
        inf = 2 * N * Dinf
        row.append(tr / (tr + inf))
    print(f"{Dinf:>15.0e} " + " ".join(f"{x:>16.1%}" for x in row))

print("\nOnce a model serves more than about three times its training")
print("tokens, inference dominates the lifetime compute — and inference")
print("cost scales with N and not with D.")
print("\nSo for a widely-served model the right move is a SMALLER model")
print("trained on MORE tokens than eq. 70.12 recommends: you pay more")
print("training compute once to pay less inference compute forever. That is")
print("the entire explanation for the shift from GPT-3's ratio to a modern")
print("8B model's, and neither is a mistake — they are optimising different")
print("objectives.")

# --- training memory --------------------------------------------------------
print("\n" + "=" * 72)
print("training memory (eq. 70.9)")
print("=" * 72)
print("Mixed precision: bf16 weights and gradients, fp32 master copy and")
print("two Adam moments. 16 bytes per parameter before any activation.\n")
print(f"{'model':<10} {'N':>8} {'weights':>9} {'grads':>8} {'Adam':>8} "
      f"{'master':>8} {'state total':>12} {'serve bf16':>11}")
for name, V, L, d, dff in (("1B", 32000, 24, 2048, None),
                           ("7B", 32000, 32, 4096, 11008),
                           ("70B", 128000, 80, 8192, 28672)):
    N = params(V, L, d, dff)
    w, g_, a, m = 2 * N, 2 * N, 8 * N, 4 * N
    print(f"{name:<10} {N / 1e9:>7.1f}B {w / 1e9:>8.1f}G {g_ / 1e9:>7.1f}G "
          f"{a / 1e9:>7.1f}G {m / 1e9:>7.1f}G {(w + g_ + a + m) / 1e9:>11.1f}G "
          f"{2 * N / 1e9:>10.1f}G")

print("\nThe last two columns are the ratio that decides infrastructure: a")
print("model needs eight times as much memory to train as to serve, before")
print("a single activation is stored.")
print("\nAnd the Adam column is half the total. That is why optimiser-state")
print("sharding is the first thing any large-scale training framework does,")
print("and why 8-bit Adam is worth the complexity — it removes a quarter of")
print("the state outright.")
```

## 9. Practical Example

This listing applies the roofline to prefill and decode. It shows what each
optimisation changes, times some real operations to show where MFU goes, and
checks whether a 7B model's training fits on one 80 GB chip.

```python {tier=A name=roofline-in-practice}
"""The roofline applied to each phase, and what each optimisation moves."""
import time

import numpy as np

rng = np.random.default_rng(0)

# --- section 6.4: the two phases sit at opposite ends of the roofline -------
print("=" * 72)
print("prefill and decode are opposite ends of the same roofline (6.4)")
print("=" * 72)


def intensity(flops, byts):
    return flops / byts


def phase_intensity(N, L, d, h, g, dk, T, B, phase, b=2):
    if phase == "prefill":
        fl = B * T * (2 * N + 4 * L * T * d)
        by = b * (N + B * T * L * (10 * d + 4 * d) + B * L * h * T * T)
    else:
        fl = B * (2 * N + 4 * L * g * dk * T)
        by = b * (N + 2 * B * L * g * dk * T)
    return intensity(fl, by)


N, L, d, h, g, dk = 7e9, 32, 4096, 32, 8, 128
print("7B model, GQA g=8, bf16. Ridge point is a few hundred ops/byte.\n")
print(f"{'phase':<10} {'batch':>6} " +
      " ".join(f"{f'T={T}':>13}" for T in (512, 4096, 32768)))
for phase in ("prefill", "decode"):
    for B in (1, 32):
        row = [phase_intensity(N, L, d, h, g, dk, T, B, phase)
               for T in (512, 4096, 32768)]
        print(f"{phase:<10} {B:>6} " + " ".join(f"{x:>13.1f}" for x in row))

print("\nPrefill is in the hundreds or thousands: compute-bound, the machine")
print("is doing arithmetic. Decode at batch 1 is around one: memory-bound by")
print("three orders of magnitude, the machine is waiting.")
print("\nThose are the SAME MODEL, minutes apart in the same request. No")
print("single optimisation serves both, which is why prefill and decode are")
print("increasingly scheduled — and sometimes hosted — separately.")

# --- what each optimisation moves -------------------------------------------
print("\n" + "=" * 72)
print("what each optimisation actually changes (table 70.1)")
print("=" * 72)
B, T = 8, 8192
base = {
    "param FLOPs": 2 * N * B * T,
    "attn FLOPs": 4 * L * T * T * d * B,
    "attn memory": 2 * B * L * h * T * T,
    "activation memory": 2 * B * T * L * 14 * d,
    "optimiser state": 12 * N,
    "KV cache (serving)": 2 * 2 * L * g * dk * T * B,
}
print(f"baseline, B={B}, T={T}:\n")
for k, v in base.items():
    unit = "GFLOP" if "FLOP" in k else "GB"
    print(f"  {k:<22} {v / 1e9:>12,.1f} {unit}")

OPTS = {
    "FlashAttention": {"attn memory": 0.0},
    "GQA g=8 (already on)": {"KV cache (serving)": 1.0},
    "gradient checkpointing": {"activation memory": 0.15},
    "8-bit Adam": {"optimiser state": 0.5},
    "sliding window w=1024": {"attn FLOPs": 1024 / T,
                              "attn memory": 1024 / T,
                              "KV cache (serving)": 1024 / T},
    "int8 KV cache": {"KV cache (serving)": 0.5},
}
print(f"\n{'optimisation':<24} " +
      " ".join(f"{k.split()[0][:9]:>11}" for k in base))
for name, effect in OPTS.items():
    row = []
    for k in base:
        f = effect.get(k, 1.0)
        row.append("—" if f == 1.0 else
                   "0" if f == 0.0 else f"{f:.2f}x")
    print(f"{name:<24} " + " ".join(f"{v:>11}" for v in row))

print("\nEvery column is one line of the accounting and every row touches")
print("one or two of them. That is the point of building the table before")
print("the techniques: FlashAttention is not 'making attention faster', it")
print("is zeroing exactly one term, and it leaves the FLOPs and the KV cache")
print("untouched.")
print("\nAnd it explains why the techniques compose: they act on different")
print("terms. Applying all of them is not redundant — each removes a")
print("different bottleneck, and which one is binding depends on B, T and")
print("whether you are training or serving.")

# --- measure the elementwise gap --------------------------------------------
print("\n" + "=" * 72)
print("why measured MFU tops out well below 100% (section 7.1)")
print("=" * 72)
print("6ND counts matmuls. Everything else is cheap in FLOPs and not cheap")
print("in TIME, because it is bandwidth-bound.\n")
dd, TT, BB = 512, 256, 4
X = rng.normal(size=(BB, TT, dd)).astype(np.float32)
W1 = rng.normal(0, 0.02, (dd, 4 * dd)).astype(np.float32)
W2 = rng.normal(0, 0.02, (4 * dd, dd)).astype(np.float32)
Wq = rng.normal(0, 0.02, (dd, dd)).astype(np.float32)


def timeit(fn, reps=20):
    fn()
    t0 = time.perf_counter()
    for _ in range(reps):
        fn()
    return (time.perf_counter() - t0) / reps


t_mm = timeit(lambda: np.maximum(0.0, X @ W1) @ W2)
t_only_mm = timeit(lambda: (X @ W1) @ W2)
t_norm = timeit(lambda: X / np.sqrt((X ** 2).mean(-1, keepdims=True) + 1e-6))
t_proj = timeit(lambda: X @ Wq)

mm_flops = 2 * BB * TT * dd * 4 * dd * 2
print(f"{'operation':<28} {'ms':>9} {'GFLOP':>9} {'GFLOP/s':>10}")
print(f"{'FFN matmuls only':<28} {t_only_mm * 1e3:>9.3f} "
      f"{mm_flops / 1e9:>9.3f} {mm_flops / t_only_mm / 1e9:>10.1f}")
print(f"{'FFN with ReLU':<28} {t_mm * 1e3:>9.3f} "
      f"{mm_flops / 1e9:>9.3f} {mm_flops / t_mm / 1e9:>10.1f}")
print(f"{'RMSNorm alone':<28} {t_norm * 1e3:>9.3f} "
      f"{3 * X.size / 1e9:>9.5f} {3 * X.size / t_norm / 1e9:>10.2f}")
print(f"{'one projection':<28} {t_proj * 1e3:>9.3f} "
      f"{2 * BB * TT * dd * dd / 1e9:>9.3f} "
      f"{2 * BB * TT * dd * dd / t_proj / 1e9:>10.1f}")

print(f"\nReLU alone costs {(t_mm - t_only_mm) * 1e3:.3f} ms and "
      f"{X.size * 4 / 1e9:.4f} GFLOP.")
print(f"RMSNorm reaches {3 * X.size / t_norm / 1e9:.2f} GFLOP/s against the")
print(f"matmuls' {mm_flops / t_only_mm / 1e9:.0f} — two orders of magnitude")
print("apart, on the same hardware, in the same model.")
print("\nThat gap is where MFU goes. The elementwise operations contribute")
print("almost nothing to the 6ND count and a real fraction of the wall")
print("clock, because they are bandwidth-bound and the matmuls are not.")
print("\nSo a reported MFU of 45% is not 55% of the machine sitting idle. It")
print("is mostly this, plus communication, and closing it is a kernel-fusion")
print("problem rather than a scheduling one (Chapter 51).")

# --- putting it together: can this run fit? ---------------------------------
print("\n" + "=" * 72)
print("the check people skip: does it FIT? (section 7.3, step 5)")
print("=" * 72)


def training_memory_gb(N, L, d, h, d_ff, B, T, b=2, flash=True,
                       checkpoint=False):
    state = 16 * N
    act_per_layer = b * B * T * (10 * d + d_ff)
    attn = 0.0 if flash else b * B * L * h * T * T
    act = L * act_per_layer + attn
    if checkpoint:
        act = act * 0.15 + act_per_layer * np.sqrt(L)
    return (state + act) / 1e9


N7, L7, d7, h7, dff7 = 7e9, 32, 4096, 32, 11008
print("7B model on one 80 GB accelerator, mixed precision.\n")
print(f"{'batch':>6} {'T':>7} {'flash':>7} {'ckpt':>6} {'memory':>10} "
      f"{'fits 80G?':>11}")
for B_ in (1, 4, 16):
    for T_ in (2048, 8192):
        for flash in (False, True):
            for ck in (False, True):
                m = training_memory_gb(N7, L7, d7, h7, dff7, B_, T_,
                                       flash=flash, checkpoint=ck)
                print(f"{B_:>6} {T_:>7,} {str(flash):>7} {str(ck):>6} "
                      f"{m:>9.1f}G {('yes' if m < 80 else 'NO'):>11}")

print("\nThe state alone is 112 GB, so a 7B model does not train on one")
print("80 GB device under ANY of these settings — which is the answer step")
print("5 of section 7.3 is supposed to produce before anyone estimates a")
print("wall-clock time.")
print("\nRead the rows against each other anyway: FlashAttention's effect")
print("grows with T squared and checkpointing's is roughly constant, so")
print("which one you need depends entirely on the context length. That is")
print("the accounting doing its job — telling you which term is binding")
print("before you pick a technique.")
```

## 10. Production Considerations

**Check memory before you estimate time.** Measured: a 7B model's optimiser
state alone is bigger than an 80 GB device. So no speed calculation matters
until sharding (splitting the state across several devices) is in the plan.

**Quote $6ND$ with its setting.** Measured: the correction is a few per cent at
2–8k context and a factor of several at 128k.

**Keep the FLOP crossover and the memory crossover separate.** Measured: they
are about fourteen times apart. Attention is a memory problem long before it is
a compute problem.

**Report MFU, and expect 40–55%.** Measured: the elementwise operations run two
orders of magnitude (about a hundred times) slower than the matmuls' rate, and
add almost nothing to the FLOP count.

**Pack short sequences rather than padding to a long one.** Attention memory is
$hT^2$ per sequence, so $B$ short ones are quadratically cheaper. This works
only if the mask stops tokens attending across sequences.

**Cost the model's whole life, not just the training run.** Measured: once the
model has served about three times its training tokens, inference costs more.
Inference cost grows with $N$ alone.

## 11. Common Mistakes

**Saying "attention is quadratic" without saying in what.** Measured: in memory
always, in FLOPs only past $T = 6d$.

**Using $6ND$ at long context.** The correction factor is $T/6d$
({{eq:6nd-with-attention}}). That is 8% at $T=2048$, $d=4096$ and **5.2x** at
$T=128\,000$. So the plain rule under-quotes a long-context run by more than a
factor of five. The error only goes one way, and that is what makes it
dangerous. It never over-estimates, so the budget is always too small, never
too big.

**Sizing a training job by parameter count.** Measured: the state is $16N$,
eight times what serving needs.

**Assuming FlashAttention fixes the KV cache.** It removes one term in the
training accounting and changes nothing at serving time.

**Benchmarking prefill and reporting it as throughput.** Measured: the two
phases differ by three orders of magnitude in arithmetic intensity. Prefill
speed tells you little about how fast the model writes.

**Treating a 45% MFU as 55% waste.** Measured: most of the gap is
bandwidth-bound work that the FLOP count does not see.

**Sizing the KV cache from the model's parameter count.** The cache grows with
$BLgd_kT$ and has no term in $N$ at all ({{tbl:transformer-complexity}}). So
two models of the same size can differ tenfold in how many users they can
serve, purely because of $g$. That is the whole point of grouped-query
attention ({{ch:tf-multi-head}}).

**Comparing MFU across models with different $T$.** MFU is a ratio against
peak FLOPs. The attention term's share of total FLOPs grows with $T$. So a
model at long context can show a lower MFU while doing strictly more useful
work per second. The comparison only makes sense at the same sequence length.

## 12. Failure Modes

**Out-of-memory at a longer context**, with nothing else changed. The $hT^2$
term grows fastest.

**A training run costing several times its estimate.** Usually the cause is
plain $6ND$ used at long context, or gradient checkpointing nobody counted,
which makes it $8ND$.

**Throughput collapsing at a longer sequence**, even when memory fits. Here
attention's FLOPs crossed $T = 6d$.

**Serving capacity failing when many users arrive at once**, while the speed
of a single request looks fine ({{ch:tf-masking-kv}}).

**MFU dropping after a change** that added elementwise work, such as a new
normalisation or an unfused activation, with no change in the FLOP count.
(*Unfused* means the operation runs as its own separate step instead of being
merged into a neighbouring one.)

Each of these has a check that takes minutes, and that check is almost never
run in advance:

- For the memory failures, compute {{eq:total-activation-memory}} and
  {{eq:training-memory}} at the target $T$ *before* launching, and compare with
  the device's memory. An out-of-memory error six hours into a run gives you
  the same information, only far more expensively.
- For the throughput failures, run short tests over a range of $T$ and plot
  tokens per second. The bend in the curve sits near $T = 6d$. Its position
  depends on your architecture, not on the framework.
- For the MFU failures, profile the elementwise share of the time, not the
  FLOP count. The FLOP count is exactly what did not change, so it cannot
  explain the slowdown.

**The pattern across all five is that the accounting predicted them and nobody
did the accounting.** None of these is a subtle systems failure. Each is an
arithmetic result that was available before the job was submitted.

## 13. Alternatives

**Mixture of experts** (MoE) breaks the $2N$-per-token rule. In an MoE model,
each token uses only some of the parameters. The parameter count grows, but the
*active* parameters per token do not. So $6ND$ should use the active count
({{ch:res-moe}}).

**Sparse and linear attention** attack the $4LT^2d$ term directly
({{ch:tf-efficient}}).

**Gradient checkpointing** trades the activation memory for a fourth forward
pass, $6ND \to 8ND$ ({{ch:dl-backprop}}).

**Lower precision** halves every memory and bandwidth term, and roughly doubles
the peak FLOPs you can get ({{part:15}}).

**Distributed training** splits each term across chips in a different way.
Data parallelism copies the state to every chip. Tensor parallelism splits the
state. Pipeline parallelism splits the layers ({{ch:inf-parallelism}}).

**Which of these change the answer and which change only the cost.** Gradient
checkpointing, distributed training, and lower precision (as long as it does
not hurt quality) all compute the same function. They move a cost between
memory, compute and bandwidth, without changing what the model represents.
Sparse and linear attention *approximate* a different function. Mixture of
experts computes a genuinely different one. Keep that line in view. You can
adopt the first group on arithmetic alone. The second group also needs a test
of quality.

## 14. Evaluation

**Compute all four numbers before running anything**: FLOPs, bandwidth,
capacity, depth.

**Measure MFU and compare it with 40–55%.**

**Profile the elementwise share.** Measured to be large, and invisible in the
FLOP count.

**Sweep the context length and find your own crossovers.** They depend on $d$
and $h$, and the formulas here give the right order of size.

**Check the memory estimate against actual peak usage.** A big difference means
something is being kept in memory that should not be ({{ch:dl-forward}}).

As elsewhere in this book, keep two questions apart.

**Is my accounting correct?** Predict peak memory and step time from the
formulas. Then measure both on a short run. If they agree within about 20%,
your model of the system is right and you can trust it for planning. A bigger
gap is itself the finding: a term is missing. The usual causes are activations
that were kept by mistake, an optimiser state you forgot was fp32, or
communication that is not in the arithmetic at all.

**Is the system healthy?** Check MFU against the 40–55% band, the elementwise
share, and the arithmetic intensity against the device's ridge point. These
describe the implementation, not the design. They are the ones that get worse
quietly when someone changes a kernel (a low-level piece of GPU code).

The difference matters because both failures look the same on a throughput
graph, but the fixes are completely different. A wrong estimate is fixed on
paper. A sick system is fixed in code.

## 15. Advanced Concepts

**Scaling laws with inference.** {{eq:lifetime-cost}} is the simplest version.
Richer versions also include quantisation, distillation (training a small model
to copy a big one), and the option of serving a distilled model.

**MFU against HFU.** *Hardware* FLOPs utilisation counts the extra
recomputation from gradient checkpointing. *Model* FLOPs utilisation does not.
A system that reports HFU looks better, but it measures something less useful.

**Communication in the accounting.** At large scale, the bandwidth for
all-reduce (the step where chips share and sum their gradients) becomes a fifth
cost, and often the binding one. That is why {{ch:inf-parallelism}}'s choices
about how to split the work matter more than the arithmetic.

**Arithmetic intensity as a design goal.** You can choose an architecture to
raise it. Grouped-query attention does exactly this ({{ch:tf-multi-head}}).
That is designing for the roofline rather than working around it.

**The critical batch size.** Past a certain batch size, more parallel work stops
making training converge faster ({{ch:dl-lr-schedules}}). That limits how much
compute you can trade for a shorter wall-clock time.

## 16. Connection to Previous Chapters

{{ch:dl-forward}}'s roofline is the whole framework for this chapter, and
{{ch:dl-backprop}}'s three-times rule is where the 6 in $6ND$ comes from.
{{ch:tf-ffn-residual}}'s parameter split gives $24d^2$ per block, and
{{ch:tf-multi-head}}'s attention cost gives $4Td$.
{{ch:tf-masking-kv}}'s analysis of decoding is the second half of
{{sec:6-mathematical-foundation}}'s roofline comparison. Its
{{eq:cache-size-full}} is one row of {{tbl:transformer-complexity}}.

Looking ahead: {{ch:tf-efficient}} attacks the rows of that table one at a
time, and {{ch:fm-scaling-laws}} develops {{eq:chinchilla}} properly.
{{part:23}} builds the systems that make these numbers reachable.

## 17. Exercises

**Beginner**

1. Why does each parameter cost 2 FLOPs per token?
2. Where does the 6 in $6ND$ come from?
3. Which term in a transformer truly grows with the square of $T$?
4. How much memory does Adam need per parameter?
5. Why is decoding memory-bound?

**Intermediate**

6. Derive {{eq:flop-crossover}} and work it out for $d = 2048$.
7. Derive {{eq:memory-crossover}} and work it out for $d=4096$, $h=32$.
8. Use {{eq:6nd-with-attention}} to find the correction at $T=65536$,
   $d=8192$.
9. Compute the training memory for a 13B model at $B=4$, $T=8192$, with and
   without FlashAttention.
10. Explain why packing short sequences beats one long sequence.

**Advanced**

11. Derive {{eq:lifetime-cost}} and find the $N$ that minimises it for
    $D_{\text{inf}} = 10^{15}$.
12. Derive the arithmetic intensity of prefill and show it is compute-bound.
13. Account for gradient checkpointing exactly and derive the $8ND$ figure.
14. Add a communication row for data-parallel training to
    {{tbl:transformer-complexity}}.

**Implementation**

15. Write a FLOP and memory calculator for any configuration. Check it against
    a framework's profiler.
16. Measure MFU on a real training step and explain the gap.
17. Reproduce the crossover tables for your own architecture.
18. Build the memory estimator and compare it with measured peak usage.

**Reasoning**

19. Your run fits at $T=4096$ and fails at $T=8192$ with the same batch size.
    Which term is to blame, and what do you do?
20. A vendor quotes a training cost using $6ND$ for a 200k-context model. By
    how much are they wrong?

## 18. Interview Questions

**"How many FLOPs does it take to train a model?"** Answer $6ND$. Give the
derivation and the warning about long context.

**"Is attention quadratic?"** In memory always, in FLOPs past $T = 6d$. Give
both crossovers and point out that they differ by about ten times or more.

**"How much memory does it take to train a 7B model?"** $16N$ of state plus
activations. Give the number, and point out it is eight times what serving
needs.

**"What does FlashAttention change?"** It removes one term in the memory
accounting. Say what it leaves alone.

**"What is Chinchilla-optimal, and why do modern models ignore it?"** About 20
tokens per parameter gives the lowest loss for a fixed training compute. But
inference cost grows with $N$, so a model that will be served a lot should be
smaller and trained longer.

**"Why is MFU only 45%?"** Bandwidth-bound elementwise work and communication.
The FLOP count sees neither.

## 19. Research Questions

**What is the right scaling law once you include inference?**
{{eq:lifetime-cost}} is a first approximation. How it interacts with
distillation and quantisation is not well understood.
{{maturity:EMERGING}}

**Can an architecture remove the quadratic memory term?** FlashAttention
removes it from the implementation. Whether an architecture that never needs
it can match full attention is {{ch:tf-efficient}}'s open question.
{{maturity:EMERGING}}

**How much of the MFU gap can never be closed?** Fusing operations closes part
of it, and nobody knows yet where the floor is. {{maturity:EMERGING}}

**Do scaling laws hold at long context?** They were fitted at 1–2k contexts, and
{{eq:6nd-with-attention}} says the compute accounting itself changes there.
{{maturity:EMERGING}}

## 20. Chapter Summary

Every cost in a transformer is one of four quantities: FLOPs, memory
bandwidth, memory capacity, and critical-path depth. They fail independently.
Naming which one is the binding limit is most of the skill. The rest is
arithmetic.

The arithmetic starts from one fact: **every parameter takes part in exactly
one multiply-accumulate per token.** So the forward pass costs $2N$, and the
backward pass twice that. That gives $6ND$, derived in four lines, and true for
any dense architecture. Measured, its correction term $T/6d$ is a few per cent
at the 2–8k contexts most published figures used, and a factor of several at
128k. So the rule ignores long context, and you should always quote it with
its setting.

The main confusion this chapter clears up is what "attention is quadratic"
means. Measured, attention's FLOPs match the parameter FLOPs at $T = 6d$. That
is around 49,000 tokens for a 70B model. So at any ordinary context, most of a
transformer's work is multiplying by weights. But attention's *memory* takes
over at $T \approx 14d/h$, about **fourteen times earlier**, roughly two
thousand tokens. In between, which is where most models work, **attention is a
memory problem and not a compute problem.** That gap is exactly why
{{cite:dao2022flash}}'s title says IO-awareness. FlashAttention removes one
memory term and does the identical arithmetic.

The absolute numbers make the point beyond argument. Measured, the attention
matrices for a 70B model at a 32k context, if written out, would need hundreds
of terabytes. That is not memory pressure; it is impossible. FlashAttention
makes them zero.

Training memory is $16N$ bytes of state before any activation: weights,
gradients, an fp32 master copy and two Adam moments (running averages).
Measured, that is eight times what serving needs, and Adam alone is half of it.
That is why sharding the optimiser state is the first thing every large-scale
framework does. Measured on one 80 GB device, a 7B model will not train with
any mix of FlashAttention and checkpointing. That is the check to do *before*
any speed estimate.

The roofline puts the two phases at opposite extremes of the same model.
Measured, prefill's arithmetic intensity is in the hundreds or thousands, and
decode's is about one at batch size 1. They are three orders of magnitude
apart, and only minutes apart within the same request. No single optimisation
helps both.

Finally, {{eq:chinchilla}}'s 20 tokens per parameter gives the lowest loss for
a fixed *training* compute. But measured against {{eq:lifetime-cost}},
inference takes over once a model serves more than about three times its
training tokens. Since inference grows with $N$ and not $D$, a widely used
model should be smaller and trained longer than Chinchilla-optimal. GPT-3, at
1.7 tokens per parameter, and a modern 8B model, at nearly 2,000, are not one
mistake and one fix. **They are optimising different goals.** Knowing which
goal you are optimising is the point of the whole accounting.

## 21. Further Reading

Read {{cite:kaplan2020scaling}} and {{cite:hoffmann2022chinchilla}} as a pair,
in that order. The first showed that loss follows clean power laws in $N$, $D$
and $C$. The second found that the first paper's advice on splitting the budget
was wrong. It traced the error to a learning-rate schedule that was not adjusted
to each run's length. That is an unusually clear case of a small method detail
overturning a headline conclusion. It is worth knowing for reasons beyond
scaling laws.

Read {{cite:dao2022flash}} again, this time for its cost analysis rather than its
algorithm. The paper argues that the field had been counting FLOPs when the
real limit was memory traffic. This chapter is built around that argument, and
section 2 of the paper makes it better than any second-hand source.

{{cite:vaswani2017}}'s table 1 is where the complexity comparison starts. It is
worth going back to now that the numbers mean something concrete.

**On the roofline model** in general: it comes from high-performance computing,
not machine learning, and it is worth reading in that setting. Deep learning is
an unusually clean use of it, because the two regimes are so sharply apart. But
the tool works everywhere.

**Where to go next:** {{ch:tf-efficient}} goes through
{{tbl:transformer-complexity}} row by row. With the accounting in hand, each
technique is an obvious answer to one specific cost, not an item on a list.
