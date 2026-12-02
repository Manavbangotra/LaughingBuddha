---
id: tf-efficient
number: 71
part: VII
tier: full
status: reviewed
requires: [tf-complexity, tf-masking-kv, tf-multi-head, dl-forward, dl-rnns]
provides: [flash-attention, sparse-attention, sliding-window, linear-attention,
           state-space-model, online-softmax, kv-compression, attention-alternatives]
citations: [dao2022flash, shazeer2019mqa, ainslie2023gqa, press2022alibi,
            vaswani2017]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

1. Derive the *online softmax*, a way to compute a softmax in a single pass,
   and explain how FlashAttention uses it.
2. Explain exactly what FlashAttention changes and what it leaves alone.
3. Compare sparse, sliding-window and linear attention by what each one
   approximates (gives up to save cost).
4. Derive linear attention's recurrent form, and explain what it gives up.
5. Explain the core trick of the state space model: the parallel scan.
6. Choose an efficiency technique from the cost accounting, not from a list.
7. Say honestly which of these techniques are used in real products and which
   are not.

## 2. Why This Matters

**This chapter takes {{tbl:transformer-complexity}} and attacks it row by
row.** That table, from {{ch:tf-complexity}}, lists every cost in a
transformer. With that accounting in hand, each technique is an obvious answer
to one specific cost. Without it, the techniques are just a list to memorise.
They also invite *cargo-culting*: copying a method because others use it,
without knowing what it does.

**FlashAttention is the most important systems result in the field, and its
lesson is not really about attention.** The lesson is this: an *exact*
algorithm that used memory better beat ten years of approximate ones. That
should change how you read any paper that offers to approximate something
expensive. In plain words: before you accept a shortcut that loses quality,
check whether the exact method can simply be done more cleverly.

**Most research on efficient attention is not used.** Dozens of linear and
sparse versions exist, each published with good-looking benchmarks. Yet full
attention with a well-written kernel (low-level GPU code) is still the default.
{{sec:19-research-questions}} explains why. The real story is more interesting
than either "they don't work" or "the field is too cautious".

**The recurrent idea came back, and it is genuinely competitive.** State space
models cost time in proportion to the sequence length, and keep a fixed-size
memory. They can still be trained in parallel. {{ch:dl-rnns}} said a nonlinear
recurrence cannot have that property. For the first time since 2017, it is an
open question whether these models will replace attention.

## 3. Prerequisites

You need these earlier chapters:

{{ch:tf-complexity}} for the cost table this chapter attacks.
{{ch:tf-masking-kv}} for the KV cache. {{ch:tf-multi-head}} for GQA
(grouped-query attention), which is already one of these techniques.
{{ch:dl-forward}} for the roofline model.
{{ch:dl-rnns}} for the recurrence that comes back in
{{sec:5-formal-explanation}}.

## 4. Intuitive Explanation

### 4.1 Four things you can attack

```text
   attention MEMORY   O(B L h T²)   ──▶  FlashAttention        exact
   attention FLOPs    O(L T² d)     ──▶  sparse / windowed     approximate
   KV cache           O(B L g d_k T)──▶  GQA, quantisation     approximate
   the whole thing                  ──▶  linear attn, SSMs     different model
```

The first row is exact: it gives the same answer as before. The other three
each trade something away. **That order is the right order to try them in.**
It is not the order most books present them in.

### 4.2 FlashAttention: never write the matrix

The simple (naive) implementation works like this. It computes
$\mat{S} = \mat{Q}\mat{K}\T$, the score for every pair of tokens. It writes
that to memory. It reads it back for the softmax, writes the result, and reads
it again for $\mat{A}\mat{V}$.

```text
   naive        Q,K ──▶ [write S: T² floats] ──▶ read ──▶ softmax
                    ──▶ [write A: T² floats] ──▶ read ──▶ AV ──▶ O

   flash        process in TILES; S and A never leave on-chip memory
                Q,K,V ──▶ (tile loop, all in SRAM) ──▶ O
```

FlashAttention instead works in small *tiles* (blocks), small enough to stay in
the fast memory on the chip itself (SRAM). The big matrices never go out to the
slower main memory.

The output is *bit-comparable*: the same answer to the last few digits. It is
the same mathematics with the same FLOPs, and far less memory traffic. It is
possible because the softmax can be computed bit by bit, a block at a time.
That is {{sec:6-mathematical-foundation}}'s online softmax.

**The result is a speedup of several times, and the $T^2$ memory term
disappears entirely.** There is no approximation, no setting to tune, and no
question about quality. That is why everyone adopted it at once.

### 4.3 Sparse attention: attend to fewer things

If the $T \times T$ matrix is the problem, compute only part of it.

```text
   sliding window     each position sees the previous w
   dilated            every k-th position, at several scales
   global + local     a few "global" tokens everyone sees, plus a window
   block-sparse       a fixed pattern of T/b × T/b blocks
```

Cost falls from $O(T^2)$ to $O(Tw)$ or $O(T\sqrt{T})$, depending on the pattern.
Here w is the window size. **The price is that some pairs of positions can
never interact directly.** So the path length from {{ch:tf-why-attention}} goes
from 1 to $T/w$. (The *path length* is how many steps information needs to
travel between two positions.) A path length of 1 was the whole reason for
attention in the first place.

Whether that matters depends on whether your task needs those pairs. That is a
question you must test for each task. There is no general answer.

### 4.4 Linear attention: remove the softmax

The softmax is what forces the $T \times T$ matrix to exist. Remove it, and a
basic rule of matrix multiplication changes everything. The rule is
*associativity*: you may choose which multiplication to do first.

```text
   with softmax     softmax(QKᵀ) V     must form QKᵀ first    O(T²d)
   without          (Q Kᵀ) V  =  Q (Kᵀ V)                     O(Td²)
```

$\mat{K}\T\mat{V}$ is $d \times d$, which is **independent of $T$**. Compute it
once, multiply every query by it, and attention costs time in proportion to the
sequence length. In plain words: instead of comparing every word with every
other word, you build one small summary and check each word against it.

Better still, you can build $\mat{K}\T\mat{V}$ up one token at a time. That
makes linear attention a *recurrence*: a loop that carries a $d \times d$ state
from one step to the next. Memory stays constant at inference, and there is no
KV cache at all.

**And the quality is worse.** This holds consistently, across many versions.
The softmax is doing something the field has not managed to replace.
{{sec:6-mathematical-foundation}} gives the best current explanation of what
that is.

### 4.5 State space models

This is the most successful line of work. It reads like the recurrence of
{{ch:dl-rnns}} returning, with its fatal flaw fixed.

A *linear* recurrence $h_t = a_t h_{t-1} + b_t x_t$ is associative. So you can
compute the whole sequence with a *parallel scan*, in $O(\log T)$ depth.
(Depth here is the number of steps that must happen one after another.) That
gives back the transformer's parallelism, while keeping the recurrence's cost,
which grows only in proportion to the sequence length.

```text
   RNN     nonlinear recurrence   O(T) depth      cannot parallelise
   SSM     LINEAR recurrence      O(log T) depth  parallel scan
   attn    no recurrence          O(1) depth      O(T²) work
```

Modern versions let the recurrence's coefficients depend on the input. That
wins back much of what being linear gave up. **Hybrids, which mix a few
attention layers with many SSM layers, are currently the strongest results
among the linear-time methods.** That suggests neither mechanism is enough on
its own.

## 5. Formal Explanation

### 5.1 The online softmax

Computing $\softmax$ of a vector normally needs two passes over it. The first
pass finds the maximum and the sum. The second divides each entry by the sum
(normalises). The online form does both in one pass. It keeps a running
maximum $m$ and a running sum $\ell$:

$$
m^{(j)} = \max\big(m^{(j-1)},\ \max_i s^{(j)}_i\big)
$$ (eq:online-max)

$$
\ell^{(j)} = e^{m^{(j-1)} - m^{(j)}}\ell^{(j-1)}
 + \sum_i e^{s^{(j)}_i - m^{(j)}}
$$ (eq:online-sum)

The factor $e^{m^{(j-1)}-m^{(j)}}$ *rescales* the sum so far whenever a new,
larger maximum appears. That correction is the whole trick, and
{{sec:6-mathematical-foundation}} proves it is exact. In plain words: if you
were keeping a total in one currency and switched to another, you would
convert the old total once, then keep adding.

### 5.2 FlashAttention

Cut $\mat{Q}$ into blocks of $B_r$ rows, and $\mat{K}, \mat{V}$ into blocks of
$B_c$ rows. Size them so a tile fits in the on-chip memory. For each query
block, loop over the key blocks. Keep a running output and the online softmax
numbers as you go:

$$
\mat{O}^{(j)} = \diag\!\big(e^{m^{(j-1)}-m^{(j)}}\big)\mat{O}^{(j-1)}
 + e^{\mat{S}^{(j)}-m^{(j)}}\mat{V}^{(j)}
$$ (eq:flash-update)

At the end, divide by $\ell$.

$$
\text{HBM accesses}: \ O(T^2d) \ \longrightarrow\ O\!\left(\frac{T^2d^2}{M}\right)
$$ (eq:flash-io)

Here $M$ is the size of the on-chip memory, and HBM is the chip's large, slower
main memory. **That is a factor of $M/d$ fewer memory accesses.** For realistic
$M$ and $d$, that is one to two orders of magnitude: ten to a hundred times
fewer.

The FLOPs stay the same. The backward pass recomputes $\mat{S}$ from $\mat{Q}$
and $\mat{K}$ instead of storing it. It trades a small amount of arithmetic for
removing the entire $T^2$ storage.

> IMPORTANT: **FlashAttention is exact.** Not "almost exact", and not "exact
> apart from reordering". The online softmax gives the identical result. Any
> difference comes only from the order in which floating-point numbers are
> added ({{ch:mle-reproducibility}}). This is what set it apart from every
> earlier efficiency technique.

### 5.3 Sparse patterns

A sparse pattern sets most attention weights to zero:

$$
\mat{A}_{ij} = 0 \ \text{ for } (i,j) \notin \mathcal{P}
$$ (eq:sparse-pattern)

Here the pattern P is the set of allowed pairs, with
$|\mathcal{P}| \ll T^2$ (far fewer than all pairs). The patterns and their
costs:

{#tbl:sparse-patterns caption="Sparse attention patterns. The last column is the one that matters and is usually omitted: what the path length between two arbitrary positions becomes, since a path length of 1 was attention's whole point."}

| Pattern | Cost | Max path length |
|---|---|---|
| Full | $O(T^2 d)$ | 1 |
| Sliding window $w$ | $O(Twd)$ | $T/w$ |
| Window + $g$ global | $O(T(w+g)d)$ | 2 |
| Dilated, $\log T$ scales | $O(Td\log T)$ | $\log T$ |
| Block-sparse, block $b$ | depends | pattern-dependent |

**The window-plus-global row is the interesting one.** Pick a handful of
"global" tokens. Every position attends to them, and they attend to
everything. That brings the path length back down to 2, at a cost that still
grows only linearly. In plain words: it works like a hub airport. Any two
cities connect in two flights, through the hub. Several long-context models
use this design, and it is a much better trade than a plain window.

### 5.4 Linear attention

Replace $\softmax(\vec{q}\T\vec{k})$ with a *kernel*
$\phi(\vec{q})\T\phi(\vec{k})$, for some *feature map* $\phi$. A feature map is
a fixed function that turns a vector into another vector:

$$
\vec{o}_i = \frac{\sum_j \phi(\vec{q}_i)\T\phi(\vec{k}_j)\,\vec{v}_j}
 {\sum_j \phi(\vec{q}_i)\T\phi(\vec{k}_j)}
 = \frac{\phi(\vec{q}_i)\T\sum_j \phi(\vec{k}_j)\vec{v}_j\T}
 {\phi(\vec{q}_i)\T\sum_j\phi(\vec{k}_j)}
$$ (eq:linear-attention)

The sums do not depend on $i$, so you compute them once:
$\mat{S} = \sum_j \phi(\vec{k}_j)\vec{v}_j\T \in \R^{d\times d}$ and
$\vec{z} = \sum_j \phi(\vec{k}_j)$.

**Causally (each token sees only earlier ones), they become a recurrence:**

$$
\mat{S}_i = \mat{S}_{i-1} + \phi(\vec{k}_i)\vec{v}_i\T,
\qquad
\vec{z}_i = \vec{z}_{i-1} + \phi(\vec{k}_i)
$$ (eq:linear-attention-recurrence)

$$
\vec{o}_i = \frac{\phi(\vec{q}_i)\T\mat{S}_i}{\phi(\vec{q}_i)\T\vec{z}_i}
$$ (eq:linear-attention-output)

**Constant memory per step, no cache, and $O(Td^2)$ total.** This is exactly
the recurrence of {{ch:dl-rnns}}, recovered from attention by deleting one
nonlinear step.

### 5.5 State space models

A state space model (SSM) keeps a hidden state and updates it each step:

$$
\vec{h}_t = \mat{A}\vec{h}_{t-1} + \mat{B}\vec{x}_t,
\qquad
\vec{y}_t = \mat{C}\vec{h}_t
$$ (eq:ssm)

This is linear in $\vec{h}$. So doing two steps in a row is again a simple
"multiply and add" map (an *affine* map). That makes the recurrence
**associative**, so a parallel scan can compute it:

$$
\text{depth } O(\log T),
\qquad
\text{work } O(T)
$$ (eq:scan-cost)

*Selective* versions make $\mat{A}, \mat{B}, \mat{C}$ depend on $\vec{x}_t$.
That brings back behaviour that depends on the content of the input, at the
cost of a more complicated scan.

### 5.6 What to use

{#tbl:efficiency-decision caption="Which technique for which problem. The first row is unconditional; the rest are trades and the last column names what is being traded."}

| Problem | Technique | Cost |
|---|---|---|
| Training memory, any $T$ | FlashAttention | none — use it always |
| KV cache too large | GQA, then quantisation | small quality loss |
| $T$ beyond ~32k, training | Window + global tokens | some long-range pairs |
| Serving throughput | Batching, then speculation | latency |
| Constant-memory inference | SSM or linear attention | quality, currently |
| Very long context, quality matters | Full attention + retrieval | complexity |

**The last row is the one people skip.** Often you can fetch (retrieve) the
relevant 4k tokens and attend over them fully. That is often better than
attending over 128k, and always cheaper ({{part:12}}). In plain words: instead
of reading the whole library, look up the right chapter first.

### 5.7 What each technique does to the decode step

{{ch:tf-masking-kv}} showed that decoding is limited by reading the weights.
For a grouped-query model at realistic contexts, the cache is a minor term.
That changes which techniques help.

$$
t_{\text{decode}} \approx \frac{bP + 2bLgd_kn}{\beta}
$$ (eq:decode-time)

Here $\beta$ is the memory bandwidth. Read the terms one at a time. The first
term is the weights; the second is the KV cache.

**FlashAttention does nothing here.** It removes a term that only exists during
prefill and training. Giving it credit for faster decoding is the single most
common mistake of this kind in the field.

**GQA cuts the second term by $h/g$.** As {{ch:tf-multi-head}} noted, it also
raises that term's arithmetic intensity, so it helps twice.

**Cache quantisation halves the second term** for each halving of the bits.

**Nothing here touches the first term, except quantising the *weights*.** That
is why {{part:15}} matters for speed, not only for memory.

**Speculative decoding attacks the whole expression in a different way.** It
does not cut the bytes. It spreads them over $k$ accepted tokens, so the
effective time per token becomes $t_{\text{decode}}/k_{\text{accepted}}$. That
is why it combines with everything else here: it works on a different axis.

**The order follows directly.** First quantise the weights (the largest term).
Then batch (share the largest term across users). Then speculate (share it
along the sequence). Then compress the cache (the second term). Reaching for a
sparse attention pattern to speed up decoding aims at a term that was already
small.

## 6. Mathematical Foundation

### 6.1 The online softmax is exact

Split the vector $\vec{s}$ into blocks $\vec{s}^{(1)},\dots,\vec{s}^{(J)}$.
Define $m^{(j)}$ and $\ell^{(j)}$ by {{eq:online-max}} and {{eq:online-sum}},
starting from $m^{(0)} = -\infty$, $\ell^{(0)} = 0$.

**Claim.** $\ell^{(j)} = \sum_{k\le j}\sum_i e^{s^{(k)}_i - m^{(j)}}$. In plain
words: after j blocks, the running sum is exactly the true sum so far, measured
against the current maximum.

*Proof by induction.* (Show it holds for the first block, then show that if it
holds for one block it holds for the next.) It is true at $j=1$. Assume it for
$j-1$. Then

$$
e^{m^{(j-1)}-m^{(j)}}\ell^{(j-1)}
 = e^{m^{(j-1)}-m^{(j)}}\sum_{k<j}\sum_i e^{s^{(k)}_i-m^{(j-1)}}
 = \sum_{k<j}\sum_i e^{s^{(k)}_i-m^{(j)}}
$$

because exponents add when you multiply. Adding the new block's term gives the
claim.
$\square$

So $\ell^{(J)}$ is the exact denominator. The same rescaling, applied to the
running output in {{eq:flash-update}}, gives the exact numerator.

**The whole of FlashAttention rests on that one line: $e^{a-c} = e^{a-b}e^{b-c}$.**
That is why it is exact rather than approximate. It is worth noticing how
little mathematics the most important systems result in the field needed.

### 6.2 The IO analysis

"IO" means input and output: data moving in and out of memory. Naive attention
writes and reads $\mat{S}$ and $\mat{A}$, each of size $T^2$:

$$
Q_{\text{naive}} = \Theta\big(T^2 + Td\big) \ \text{accesses}
$$ (eq:naive-io)

FlashAttention with on-chip memory $M$ uses tiles of $B_c = \Theta(M/d)$ keys.
For each of the $T/B_c$ key blocks, it reads all of $\mat{Q}$ ($Td$ elements):

$$
Q_{\text{flash}} = \Theta\!\left(\frac{T}{B_c}\cdot Td\right)
 = \Theta\!\left(\frac{T^2d^2}{M}\right)
$$ (eq:flash-io-derived)

The ratio is $M/d^2 \cdot T^2/T^2 \cdot$… more usefully, the *reduction* is
$\Theta(M/d)$ compared with the $T^2$ term. For $M = 100$KB and $d = 64$ in
fp16, that is a factor of several hundred.

**This is an argument about the memory hierarchy, not about the algorithm.**
(The *memory hierarchy* is the ladder from small, fast on-chip memory to large,
slow main memory.) The FLOP count is unchanged. What changed is where the
in-between values live. {{ch:dl-forward}}'s roofline is the framework here, and
FlashAttention is the clearest possible proof that it is the right one.

### 6.3 What the softmax is doing that a kernel is not

From {{eq:linear-attention}}, linear attention's output is a weighted average.
Its weights are $\phi(\vec{q})\T\phi(\vec{k}_j)$, normalised to add up to one.
Compare the softmax's weights, $e^{\vec{q}\T\vec{k}_j}$.

The difference is **selectivity**: the power to pick out one item strongly. The
exponential curves upward and has no ceiling. So a score gap of $\Delta$ gives
a weight ratio of $e^{\Delta}$, which can grow without limit. A kernel
$\phi(\vec{q})\T\phi(\vec{k})$ with a finite-dimensional $\phi$ gives a ratio
that is bounded. In plain words: the softmax can shout one answer and whisper
the rest; linear attention can only speak a bit louder.

Formally, the softmax weight matrix can get close to a *permutation matrix*:
one position selected in each row, all others zero. Linear attention's cannot,
because

$$
\rank\big(\phi(\mat{Q})\phi(\mat{K})\T\big) \le d_\phi
$$ (eq:linear-attention-rank)

and a permutation matrix of size $T$ has rank $T$. (The *rank* of a matrix is
how many independent directions it can represent.) **So a linear-attention
head cannot exactly retrieve one position out of $T > d_\phi$.** Exact
retrieval is exactly what induction heads and copying circuits do
({{ch:tf-multi-head}}).

That is the best current explanation of the quality gap.
{{sec:8-implementation}} measures it directly on a retrieval task.

### 6.4 Why a linear recurrence can be parallelised

Define the step as a function, $f_t(h) = a_t h + b_t$. Doing two steps in a
row (composition) gives:

$$
(f_t \circ f_{t-1})(h) = a_t(a_{t-1}h + b_{t-1}) + b_t
 = (a_ta_{t-1})h + (a_tb_{t-1} + b_t)
$$ (eq:affine-composition)

That is again affine, with coefficients $(a_ta_{t-1},\ a_tb_{t-1}+b_t)$.
Composition of affine maps is **associative**, so

$$
f_T \circ \dots \circ f_1
$$

can be worked out by a balanced binary tree of pairwise compositions:
$O(\log T)$ depth, $O(T)$ work. In plain words: like a knockout tournament,
you combine pairs, then pairs of pairs, so a thousand steps need only about
ten rounds.

$\square$

**A nonlinear recurrence has no such structure.** The step $f_t(h) =
\tanh(a_th + b_t)$ does not combine into a form with a fixed number of
parameters. That is exactly the property {{ch:dl-rnns}} said was missing. It is
the whole reason state space models can be trained at large scale and LSTMs
cannot.

### 6.5 What sparsity costs, precisely

Take a sliding window of width $w$. Then positions $i$ and $j$ can affect each
other only through a chain of positions in between. That needs at least
$\lceil |i-j|/w\rceil$ layers.

So a model with $L$ layers and window $w$ has a **maximum effective context**
of $Lw$. Beyond that, no path exists at all.

$$
T_{\text{eff}} = L \cdot w
$$ (eq:window-effective-context)

For $L = 32$ and $w = 4096$: 131,072 tokens. Plenty. For $L = 32$ and
$w = 512$: 16,384. So a 32k context with a 512 window has positions that
provably cannot interact.

**That is a hard limit built into the architecture, and you can check it before
training.** Adding a few global tokens removes the limit entirely, at almost no
cost. That is why window-plus-global beats a plain window.

## 7. Internal Mechanics

### 7.1 FlashAttention's tile sizes

The tiles are sized so that a query tile, a key tile, a value tile and the
running numbers all fit in on-chip memory at the same time. Typical values are
$B_r = B_c = 64$ or 128. The best size depends on the head size and on the
exact hardware.

FlashAttention-2 split the work better between groups of GPU threads, and cut
down the operations that are not matrix multiplies. FlashAttention-3 added
tricks that let the hardware do several things at once. **The algorithm has not
changed since the original; only the implementations have.**

### 7.2 The backward pass

Storing $\mat{S}$ for the backward pass would bring back the $T^2$ memory.
Instead, the backward pass recomputes it from $\mat{Q}$ and $\mat{K}$ inside
the tile loop.

This is gradient checkpointing ({{ch:dl-backprop}}) applied to one operation:
compute again instead of storing. The extra arithmetic is small, because
attention does only a minority of the FLOPs ({{ch:tf-complexity}}). Recomputing
a small part of the work to remove most of the memory is an easy trade.

### 7.3 Sliding window in practice

The window applies *per layer*, so the effective context is
{{eq:window-effective-context}}'s $Lw$. Several production models mix layer
types: most layers windowed, and every fourth layer full.

That pattern gets linear cost for three-quarters of the layers, and a path
length of 1 through the remaining quarter. It is arguably the best compromise
available, and {{tbl:sparse-patterns}}'s framing makes it obvious.

### 7.4 Why linear attention needs a decay

{{eq:linear-attention-recurrence}} keeps adding to $\mat{S}$ without limit.
Every key–value pair is added, and nothing is ever removed. Over a long
sequence, the state fills up (saturates) and recent information is drowned
out. In plain words: it is like a notebook you only write in and never erase;
eventually every page is scribbled over.

Every working version adds a *decay*, a factor that slowly fades old content:

$$
\mat{S}_i = \gamma\mat{S}_{i-1} + \phi(\vec{k}_i)\vec{v}_i\T
$$ (eq:decayed-linear-attention)

This is {{ch:dl-rnns}}'s forget gate, invented again, with the same trade. A
smaller $\gamma$ forgets faster and holds less. **Linear attention with a decay
is an LSTM cell whose state is a matrix.** Seeing that is more useful than
keeping track of all the variant names.

### 7.5 Which of these are actually deployed

Here is an honest count, because in this area the papers and the practice
differ sharply:

```text
   FlashAttention        universal
   GQA                   universal in models since 2023
   KV quantisation       common
   sliding window        used, usually interleaved with full layers
   SSM / hybrid          shipped in a few models; growing
   linear attention      essentially not used alone
   learned sparsity      not used
```

**The gap between how little the second half of that list is used and how
much is published about it is the most interesting fact in this chapter.**
{{sec:19-research-questions}} takes it seriously instead of brushing it aside.

## 8. Implementation

The first listing proves the online softmax is exact, then builds tiled
attention and checks it against the naive version. It also counts memory
traffic and the cost of recomputing in the backward pass.

```python {tier=A name=flash-attention}
"""FlashAttention: the online softmax, the tiled algorithm, and the proof
that it is exact (eqs. 71.1-71.3).
"""
import numpy as np

rng = np.random.default_rng(0)


def softmax(z, axis=-1):
    z = z - z.max(axis=axis, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=axis, keepdims=True)


# --- section 6.1: the online softmax ----------------------------------------
def online_softmax_sum(s, block=8):
    """Eqs. 71.1-71.2: running max and running sum, in one pass."""
    m, ell = -np.inf, 0.0
    for j in range(0, len(s), block):
        blk = s[j:j + block]
        m_new = max(m, float(blk.max()))
        ell = np.exp(m - m_new) * ell + float(np.exp(blk - m_new).sum())
        m = m_new
    return m, ell


print("=" * 72)
print("the online softmax is exact (section 6.1)")
print("=" * 72)
print("The whole of FlashAttention rests on exp(a-c) = exp(a-b)exp(b-c).\n")
print(f"{'scale of scores':>17} {'block':>7} {'two-pass sum':>16} "
      f"{'online sum':>14} {'relative error':>16}")
for scale in (1.0, 10.0, 100.0):
    s = rng.normal(0, scale, 512)
    m_true = float(s.max())
    ell_true = float(np.exp(s - m_true).sum())
    for block in (8, 64):
        m, ell = online_softmax_sum(s, block)
        print(f"{scale:>17.0f} {block:>7} {ell_true:>16.8f} "
              f"{ell:>14.8f} {abs(ell - ell_true) / ell_true:>16.2e}")

print("\nExact to floating point at every block size and every score scale,")
print("including scores of magnitude 100 where a naive one-pass sum would")
print("overflow. The rescaling factor exp(m_old - m_new) corrects the")
print("accumulated sum whenever a larger maximum appears, and section 6.1")
print("proves by induction that the correction is exact.")

# --- the tiled attention ----------------------------------------------------
def attention_naive(Q, K, V):
    """Materialises the T-by-T matrix."""
    dk = Q.shape[-1]
    S = Q @ K.T / np.sqrt(dk)
    return softmax(S) @ V, S.nbytes


def attention_flash(Q, K, V, Br=32, Bc=32):
    """Eq. 71.3, tiled. S and A never exist at full size."""
    T, dk = Q.shape
    O = np.zeros((T, dk))
    peak_tile = 0
    for i in range(0, T, Br):
        q = Q[i:i + Br]
        o = np.zeros((len(q), dk))
        m = np.full(len(q), -np.inf)
        ell = np.zeros(len(q))
        for j in range(0, T, Bc):
            k, v = K[j:j + Bc], V[j:j + Bc]
            s = q @ k.T / np.sqrt(dk)                    # the only T-sized
            peak_tile = max(peak_tile, s.nbytes)          # object that exists
            m_new = np.maximum(m, s.max(axis=1))
            p = np.exp(s - m_new[:, None])
            corr = np.exp(m - m_new)
            ell = corr * ell + p.sum(axis=1)
            o = corr[:, None] * o + p @ v                 # eq. 71.3
            m = m_new
        O[i:i + Br] = o / ell[:, None]
    return O, peak_tile


print("\n" + "=" * 72)
print("tiled attention gives the IDENTICAL result (eq. 71.3)")
print("=" * 72)
print(f"{'T':>6} {'d_k':>5} {'max |naive - flash|':>22} "
      f"{'naive S bytes':>15} {'flash tile bytes':>18} {'ratio':>9}")
for T in (64, 256, 1024):
    dk = 64
    Q = rng.normal(size=(T, dk))
    K = rng.normal(size=(T, dk))
    V = rng.normal(size=(T, dk))
    o1, b1 = attention_naive(Q, K, V)
    o2, b2 = attention_flash(Q, K, V)
    print(f"{T:>6} {dk:>5} {np.abs(o1 - o2).max():>22.3e} "
          f"{b1 / 1e3:>14.1f}K {b2 / 1e3:>17.1f}K {b1 / b2:>9.0f}x")

print("\nIdentical to floating-point round-off, and the largest object that")
print("ever exists is one tile rather than the whole T-by-T matrix. The")
print("saving grows as T squared while the tile stays fixed.")
print("\nThat is what makes FlashAttention different from every efficiency")
print("technique that came before it: there is no approximation, no")
print("hyperparameter, and no quality question to evaluate. It computes the")
print("same function with better memory behaviour.")

# --- section 6.2: the IO analysis -------------------------------------------
print("\n" + "=" * 72)
print("the memory traffic (eqs. 71.4, 71.11-71.12)")
print("=" * 72)
print("HBM accesses, counting elements read or written.\n")
print(f"{'T':>7} {'d':>5} {'naive':>14} {'flash (M=100KB)':>18} "
      f"{'reduction':>11}")
M = 100_000 / 2                                  # elements of fp16 on-chip
for T in (1024, 4096, 16384, 65536):
    d = 64
    naive = 2 * T * T + 4 * T * d                # write+read S, plus Q,K,V,O
    Bc = max(1, int(M / (4 * d)))
    flash = (T / Bc) * (2 * T * d) + 2 * T * d
    print(f"{T:>7} {d:>5} {naive / 1e6:>13.1f}M {flash / 1e6:>17.1f}M "
          f"{naive / flash:>10.1f}x")

print("\nThe reduction grows with T, because the naive term is quadratic and")
print("the tiled one is quadratic with a much smaller constant — a factor")
print("of about M/d fewer accesses, per eq. 71.12.")
print("\nNote what is NOT reduced: the FLOPs are identical, and the KV cache")
print("at serving time is untouched because the cache must persist across")
print("decode steps and cannot be recomputed. FlashAttention zeroes exactly")
print("one row of Chapter 70's table.")

# --- what it costs: recomputation in the backward pass ----------------------
print("\n" + "=" * 72)
print("the backward pass recomputes rather than stores (section 7.2)")
print("=" * 72)
print("Storing S for the backward pass would reintroduce the T^2 memory, so")
print("it is recomputed inside the tile loop instead.\n")
print(f"{'T':>7} {'d':>5} {'attn FLOPs':>13} {'total block FLOPs':>19} "
      f"{'recompute cost':>16}")
for T in (1024, 4096, 16384):
    d = 4096
    attn = 4 * T * T * d
    total = T * (24 * d * d) + attn
    print(f"{T:>7} {d:>5} {attn / 1e12:>12.2f}T {total / 1e12:>18.2f}T "
          f"{attn / (3 * total):>15.1%}")

print("\nThe last column is the extra arithmetic as a fraction of the")
print("training step: recomputing attention's forward pass during the")
print("backward pass. Because attention's FLOPs are a minority at these")
print("lengths (Chapter 70), it is a small price for removing the largest")
print("memory term entirely.")
print("\nThat is gradient checkpointing applied to one operation, and it is")
print("an unusually favourable instance of it.")
```

The second listing measures what sparse and linear attention give up. It
checks which positions a window can connect, shows linear attention's rank
limit, runs a small retrieval test, shows the parallel scan, and shows why
linear attention needs a decay.

```python {tier=A name=sparse-and-linear}
"""Sparse attention's path-length cost and linear attention's rank limit
(eqs. 71.10, 71.14).
"""
import numpy as np

rng = np.random.default_rng(1)


def softmax(z, axis=-1):
    z = z - z.max(axis=axis, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=axis, keepdims=True)


# --- section 6.5: the effective context of a window -------------------------
def window_mask(T, w, global_tokens=0):
    i = np.arange(T)[:, None]
    j = np.arange(T)[None, :]
    m = (j <= i) & (j > i - w)
    if global_tokens:
        m[:, :global_tokens] = True
        m[:global_tokens, :] = np.tril(np.ones((global_tokens, T),
                                               dtype=bool))[:, :T]
    return m


def reachability(mask, layers):
    """Which pairs can influence each other within `layers` layers?"""
    R = mask.copy()
    for _ in range(layers - 1):
        R = (R.astype(np.int8) @ mask.astype(np.int8)) > 0
    return R


print("=" * 72)
print("what a sliding window costs: reachability (eq. 71.10)")
print("=" * 72)
T = 128
print(f"T = {T} positions, causal.\n")
print(f"{'pattern':<26} {'cost / full':>12} " +
      " ".join(f"{f'L={L}':>10}" for L in (1, 2, 4, 8)))
print(f"{'':<26} {'':>12} " +
      " ".join(f"{'reachable':>10}" for _ in range(4)))
full = np.tril(np.ones((T, T), dtype=bool))
n_full = full.sum()
for label, w, g in (("full", T, 0), ("window w=8", 8, 0),
                    ("window w=32", 32, 0), ("window w=8 + 4 global", 8, 4)):
    m = window_mask(T, w, g)
    row = []
    for L in (1, 2, 4, 8):
        R = reachability(m, L)
        row.append(R.sum() / n_full)
    print(f"{label:<26} {m.sum() / n_full:>12.3f} " +
          " ".join(f"{x:>10.3f}" for x in row))

print("\nThe 'cost' column is the fraction of the full attention matrix")
print("computed; the rest is the fraction of causal pairs that can")
print("influence each other after L layers.")
print("\nA plain window of 8 needs many layers to connect distant positions,")
print("and eq. 71.10 says the effective context is capped at L*w whatever")
print("happens. Adding four global tokens — a two per cent cost increase —")
print("changes the picture at L = 2, because any pair can route through a")
print("global token in two hops.")
print("\nThat is why window-plus-global dominates plain windowing, and it is")
print("the row of table 71.1 that is usually omitted from comparisons.")

# --- eq. 71.10 as a hard limit ----------------------------------------------
print("\n" + "=" * 72)
print("the effective-context ceiling (eq. 71.10)")
print("=" * 72)
print(f"{'layers L':>9} " + " ".join(f"{f'w={w}':>12}" for w in
                                     (256, 1024, 4096))
      + f"   {'target context':>15}")
for L in (8, 16, 32, 80):
    row = [L * w for w in (256, 1024, 4096)]
    print(f"{L:>9} " + " ".join(f"{x:>12,}" for x in row))

print("\nAny (L, w) pair whose product is below your target context has")
print("positions that PROVABLY cannot interact. That is checkable before")
print("training, in one line, and it is the first thing to verify when")
print("choosing a window.")

# --- section 6.3: linear attention's rank limit -----------------------------
print("\n" + "=" * 72)
print("why linear attention cannot retrieve (eqs. 71.8, 71.14)")
print("=" * 72)
print("The softmax can approach a permutation matrix — one position")
print("selected, all others zero. A kernel of feature dimension d_phi")
print("cannot: its weight matrix has rank at most d_phi.\n")


def softmax_attn(Q, K):
    return softmax(Q @ K.T / np.sqrt(Q.shape[1]))


def linear_attn(Q, K, eps=1e-6):
    """elu(x)+1 feature map, the standard choice."""
    phi = lambda x: np.where(x > 0, x + 1, np.exp(np.clip(x, -60, 0)))
    Qp, Kp = phi(Q), phi(K)
    num = Qp @ Kp.T
    return num / (num.sum(-1, keepdims=True) + eps)


T, dk = 64, 16
print(f"T = {T}, d_k = {dk}. Target: attend to exactly one position.\n")
print(f"{'temperature':>13} {'softmax: max weight':>21} "
      f"{'softmax rank':>14} {'linear: max weight':>20} {'linear rank':>13}")
Kb = rng.normal(size=(T, dk))
for temp in (1.0, 4.0, 16.0, 64.0):
    Qb = Kb * temp                                  # queries aligned to keys
    As = softmax_attn(Qb, Kb)
    Al = linear_attn(Qb, Kb)
    rs_ = int((np.linalg.svd(As, compute_uv=False) > 1e-9).sum())
    rl_ = int((np.linalg.svd(Al, compute_uv=False) > 1e-9).sum())
    print(f"{temp:>13.0f} {As.max(1).mean():>21.4f} {rs_:>14} "
          f"{Al.max(1).mean():>20.4f} {rl_:>13}")

print("\nAs the scores are sharpened, the softmax's maximum weight per row")
print("approaches 1 — it is selecting one position — and its rank rises")
print("toward T. Linear attention's maximum weight is bounded well below 1")
print("however sharp the scores, because eq. 71.14 caps its rank.")
print("\nThat is the best available account of the quality gap: exact")
print("retrieval of one position out of T requires a rank-T weight matrix,")
print("and a kernel with a finite feature dimension cannot produce one.")
print("Induction heads and copying circuits (Chapter 64) do exactly this,")
print("which is why they are what linear attention loses first.")

# --- measured on a retrieval task -------------------------------------------
print("\n" + "=" * 72)
print("the same, as a task: retrieve a value by its key")
print("=" * 72)
print("A sequence of (key, value) pairs then a query key. The answer is the")
print("matching value — pure retrieval, which section 6.3 says is exactly")
print("what a rank limit forbids.\n")


def retrieval_task(n, T, dk, seed):
    rs = np.random.default_rng(seed)
    keys = rs.normal(size=(n, T, dk))
    keys /= np.linalg.norm(keys, axis=-1, keepdims=True)
    vals = rs.normal(size=(n, T, dk))
    which = rs.integers(0, T, n)
    q = keys[np.arange(n), which] * 8.0             # sharp query
    target = vals[np.arange(n), which]
    return keys, vals, q, target


print(f"{'T':>6} {'d_k':>5} {'softmax error':>15} {'linear error':>14} "
      f"{'ratio':>8}")
for T in (16, 64, 256):
    dk = 32
    K, V, q, tgt = retrieval_task(500, T, dk, 3)
    # softmax
    s = np.einsum('nd,ntd->nt', q, K) / np.sqrt(dk)
    o_soft = np.einsum('nt,ntd->nd', softmax(s), V)
    # linear
    phi = lambda x: np.where(x > 0, x + 1, np.exp(np.clip(x, -60, 0)))
    qp, kp = phi(q), phi(K)
    num = np.einsum('nd,ntd->nt', qp, kp)
    o_lin = np.einsum('nt,ntd->nd', num / (num.sum(-1, keepdims=True) + 1e-6),
                      V)
    e_s = float(np.linalg.norm(o_soft - tgt, axis=1).mean())
    e_l = float(np.linalg.norm(o_lin - tgt, axis=1).mean())
    print(f"{T:>6} {dk:>5} {e_s:>15.4f} {e_l:>14.4f} {e_l / e_s:>8.1f}x")

print("\nThe softmax retrieves the right value with small error and the gap")
print("widens with T, because retrieving one item out of more of them is")
print("exactly the operation the rank bound forbids.")
print("\nThis is a hand-constructed probe with no training, so it isolates")
print("the mechanism rather than measuring what a trained model would do.")
print("What it establishes is that the limitation is structural: no amount")
print("of training changes eq. 71.14.")

# --- section 6.4: the parallel scan -----------------------------------------
print("\n" + "=" * 72)
print("why a LINEAR recurrence can be parallelised (eq. 71.15)")
print("=" * 72)
print("Composition of affine maps is associative, so a linear recurrence")
print("can be evaluated by a balanced tree in O(log T) depth.\n")


def scan_sequential(a, b):
    h = 0.0
    out = []
    for t in range(len(a)):
        h = a[t] * h + b[t]
        out.append(h)
    return np.array(out)


def scan_parallel(a, b):
    """Blelloch-style scan over affine maps (eq. 71.14)."""
    a, b = a.copy(), b.copy()
    n = len(a)
    step = 1
    while step < n:
        a_new, b_new = a.copy(), b.copy()
        idx = np.arange(step, n)
        a_new[idx] = a[idx] * a[idx - step]
        b_new[idx] = a[idx] * b[idx - step] + b[idx]
        a, b = a_new, b_new
        step *= 2
    return b


T = 1024
a = rng.uniform(0.9, 0.99, T)
b = rng.normal(size=T)
seq = scan_sequential(a, b)
par = scan_parallel(a, b)
print(f"sequence length {T}")
print(f"  max |sequential - parallel| = {np.abs(seq - par).max():.3e}")
print(f"  sequential depth            = {T}")
print(f"  parallel depth              = {int(np.ceil(np.log2(T)))}")
print(f"  depth reduction             = {T / np.ceil(np.log2(T)):.0f}x")

print("\nIdentical results, and the parallel version has logarithmic depth")
print("where the sequential one has linear. That is eq. 71.15, and it is")
print("the property Chapter 60 said a NONLINEAR recurrence cannot have —")
print("tanh(a*h + b) does not compose into an affine map, so there is no")
print("associative operator to scan over.")
print("\nThat single fact is why state space models are trainable at scale")
print("and LSTMs are not. It is not a better architecture in any modelling")
print("sense; it is the same idea with a computational property that")
print("modern hardware requires.")

# --- and what the decay is doing --------------------------------------------
print("\n" + "=" * 72)
print("linear attention needs a decay, and it is a forget gate (7.4)")
print("=" * 72)
print("Eq. 71.9 accumulates every key-value pair and removes none, so the")
print("state saturates. A decay factor fixes it — and it is Chapter 60's")
print("forget gate under another name.\n")
dk = 16
n_pairs = 2000
K = rng.normal(size=(n_pairs, dk))
V = rng.normal(size=(n_pairs, dk))
probe = K[10]                                   # retrieve an EARLY item
print(f"{'decay':>8} " + " ".join(f"{f'after {t}':>12}" for t in
                                  (50, 200, 1000, 2000))
      + f"   {'effective memory':>18}")
for gamma in (1.0, 0.999, 0.99, 0.9):
    S = np.zeros((dk, dk))
    row = []
    for t in range(n_pairs):
        S = gamma * S + np.outer(K[t], V[t])
        if t + 1 in (50, 200, 1000, 2000):
            out = probe @ S
            row.append(float(out @ V[10] / (np.linalg.norm(out)
                                            * np.linalg.norm(V[10]) + 1e-12)))
    eff = "unbounded" if gamma == 1.0 else f"{1 / (1 - gamma):.0f} steps"
    print(f"{gamma:>8.3f} " + " ".join(f"{x:>12.4f}" for x in row)
          + f"   {eff:>18}")

print("\nThe numbers are the cosine between what the probe retrieves and the")
print("value it should retrieve — 1.0 would be perfect recall of item 10.")
print("\nWith no decay the state accumulates 2000 outer products and the")
print("early item is swamped. With a decay it is retained for about")
print("1/(1-gamma) steps and then forgotten, which is exactly the trade")
print("Chapter 60's forget-gate table showed.")
print("\nSo linear attention with a decay is an LSTM cell with a")
print("matrix-valued state. Recognising that is more useful than tracking")
print("the variant names, and it says immediately what the failure mode")
print("will be.")
```

## 9. Practical Example

This listing uses the cost accounting to choose a technique. It finds which
cost is the binding one, shows what a sliding window buys and costs, compares
retrieval with long attention, and lists what is actually deployed.

```python {tier=A name=choosing-an-efficiency-technique}
"""Choosing from the cost accounting rather than from a list."""
import numpy as np


class Model:
    def __init__(self, name, N, L, d, h, g, dk, dff):
        self.name, self.N, self.L, self.d = name, N, L, d
        self.h, self.g, self.dk, self.dff = h, g, dk, dff


M7 = Model("7B", 7e9, 32, 4096, 32, 8, 128, 11008)
M70 = Model("70B", 7e10, 80, 8192, 64, 8, 128, 28672)


def costs(m, B, T, b=2, flash=True, window=None):
    """Every row of table 70.1, for one configuration."""
    Teff = min(window, T) if window else T
    return {
        "param FLOPs": 2 * m.N * B * T,
        "attn FLOPs": 4 * m.L * T * Teff * m.d * B,
        "attn memory GB": (0.0 if flash
                           else b * B * m.L * m.h * T * Teff / 1e9),
        "act memory GB": b * B * T * m.L * (10 * m.d + m.dff) / 1e9,
        "opt state GB": 16 * m.N / 1e9,
        "KV cache GB": 2 * b * m.L * m.g * m.dk * Teff * B / 1e9,
    }


print("=" * 72)
print("which term is binding? (table 70.1, instantiated)")
print("=" * 72)
for m in (M7, M70):
    print(f"\n{m.name}, training, B=4, bf16:")
    print(f"  {'T':>7} {'attn mem (no flash)':>21} {'attn mem (flash)':>18} "
          f"{'act mem':>10} {'opt state':>11} {'BINDING':>18}")
    for T in (2048, 8192, 32768):
        c_no = costs(m, 4, T, flash=False)
        c_fl = costs(m, 4, T, flash=True)
        tot = {k: v for k, v in c_fl.items() if "GB" in k}
        binding = max(tot, key=tot.get)
        print(f"  {T:>7} {c_no['attn memory GB']:>20,.0f}G "
              f"{c_fl['attn memory GB']:>17,.0f}G "
              f"{c_fl['act memory GB']:>9,.0f}G "
              f"{c_fl['opt state GB']:>10,.0f}G {binding:>18}")

print("\nWithout FlashAttention the attention matrix dominates everything at")
print("every length past a couple of thousand tokens — by orders of")
print("magnitude, into the terabytes. With it, that term is zero and the")
print("binding constraint becomes something else entirely.")
print("\nThat is why the decision table in section 5.6 has FlashAttention as")
print("an unconditional first row: until it is applied, no other")
print("optimisation is addressing the actual bottleneck.")

# --- what a window buys, and costs ------------------------------------------
print("\n" + "=" * 72)
print("what a sliding window buys, with FlashAttention already applied")
print("=" * 72)
for m in (M70,):
    print(f"{m.name}, serving, B=32, bf16:\n")
    print(f"  {'T':>7} {'window':>9} {'attn TFLOPs':>13} {'KV cache':>11} "
          f"{'effective context (Lw)':>24}")
    for T in (32768, 131072):
        for w in (None, 4096, 1024):
            c = costs(m, 32, T, window=w)
            eff = "unbounded" if w is None else f"{m.L * w:,}"
            flag = "" if w is None or m.L * w >= T else "  << T!"
            print(f"  {T:>7,} {str(w or 'full'):>9} "
                  f"{c['attn FLOPs'] / 1e12:>12,.0f}T "
                  f"{c['KV cache GB']:>10,.0f}G {eff:>24}{flag}")

print("\nThe last column is eq. 71.10 and it is the check people skip. A")
print("1024-token window on an 80-layer model caps the effective context at")
print("81,920 tokens — fine at 32k and NOT fine at 131k, where positions")
print("provably cannot interact.")
print("\nThat is decidable before training, from two integers, and it should")
print("be the first thing computed when a window is proposed.")

# --- the alternative people forget ------------------------------------------
print("\n" + "=" * 72)
print("the option that is usually skipped: retrieve instead")
print("=" * 72)
print("Attending over 128k tokens against retrieving the relevant 4k and")
print("attending over those fully.\n")
m = M70
print(f"{'approach':<32} {'prefill TFLOPs':>16} {'KV cache/user':>15} "
      f"{'path length':>13}")
for label, T, w in (("full attention, 128k", 131072, None),
                    ("window 4k, 128k context", 131072, 4096),
                    ("retrieve 4k, full attention", 4096, None)):
    c = costs(m, 1, T, window=w)
    pl = "1" if w is None else f"{int(np.ceil(T / w))}"
    print(f"{label:<32} "
          f"{(c['param FLOPs'] + c['attn FLOPs']) / 1e12:>15,.0f}T "
          f"{c['KV cache GB']:>14,.1f}G {pl:>13}")

print("\nRetrieval is cheaper than either attention variant by a wide")
print("margin, and it keeps a path length of 1 over the tokens it does")
print("attend to. What it costs is a retrieval system and the risk of")
print("retrieving the wrong 4k (Part XII).")
print("\nThat trade is an engineering decision rather than an architectural")
print("one, which is exactly why it gets left out of architecture papers —")
print("and why it is frequently the right answer anyway.")

# --- honest accounting of what is deployed ----------------------------------
print("\n" + "=" * 72)
print("what is actually deployed (section 7.5)")
print("=" * 72)
TECHNIQUES = [
    ("FlashAttention", "exact", "attn memory", "universal"),
    ("GQA", "small quality cost", "KV cache", "universal since 2023"),
    ("KV quantisation", "small quality cost", "KV cache", "common"),
    ("Sliding window", "long-range pairs", "attn FLOPs + cache",
     "used, interleaved"),
    ("SSM / hybrid", "quality, currently", "everything", "a few models"),
    ("Linear attention", "retrieval ability", "everything", "not alone"),
    ("Learned sparsity", "complexity", "attn FLOPs", "not used"),
]
print(f"{'technique':<20} {'trades':<22} {'attacks':<20} {'deployed':<22}")
for t, tr, at, dep in TECHNIQUES:
    print(f"{t:<20} {tr:<22} {at:<20} {dep:<22}")

print("\nRead the first column against the last. The techniques that are")
print("universally deployed are the ones near the top — the ones that trade")
print("nothing or almost nothing — and the ones with the largest published")
print("literature are near the bottom.")
print("\nThat is not conservatism. FlashAttention removed most of the")
print("PRESSURE that the approximate methods were built to relieve: once")
print("exact attention became cheap enough in practice, an approximation")
print("has to justify its quality cost against a much better baseline than")
print("the one it was benchmarked against.")
print("\nThe general lesson is worth more than the specific table. When an")
print("expensive operation gets a better implementation, every approximation")
print("of it has to be re-evaluated — and most of them do not survive.")
```

## 10. Production Considerations

**Always use FlashAttention.** Measured: without it, past a couple of thousand
tokens the attention matrix is larger than every other memory term by orders of
magnitude. Until you apply it, no other optimisation touches the real
bottleneck.

**Check $Lw$ against your target context before choosing a window.** Measured:
an 80-layer model with a 1024 window caps the effective context at about 82k
tokens. Positions further apart than that provably cannot interact.

**Add global tokens if you use a window.** Measured: four global tokens bring
back two-hop reachability for about a 2% increase in cost.

**Consider retrieval before a long context.** Measured: cheaper than either
attention variant, with a path length of 1 over what it does attend to.

**Do not deploy linear attention where exact retrieval matters.** Measured: the
limit is structural. No amount of training changes
{{eq:linear-attention-rank}}.

**Re-check approximations whenever the exact method gets a better
implementation.** This is the general lesson, and it is the idea from this
chapter you can carry furthest.

## 11. Common Mistakes

**Thinking FlashAttention is an approximation.** Measured: identical apart from
floating-point round-off.

**Thinking it helps the KV cache.** It removes one term in the *training*
accounting. The cache must stay in memory across decode steps, so it cannot be
recomputed.

**Choosing a window without checking $Lw$.** Measured: a hard limit.

**Using a plain window when window-plus-global costs almost the same.**

**Testing linear attention only on tasks that need no retrieval**, and
concluding that it matches full attention.

**Reaching for an architecture change when batching or retrieval would do.**

## 12. Failure Modes

**Out-of-memory from the attention matrix** without FlashAttention. Measured:
terabytes at realistic settings.

**A windowed model failing on long-range tasks** with no error message and
normal-looking training curves. Measured cause: pairs of positions that cannot
reach each other.

**Linear attention getting worse specifically on copying and induction
tasks.** Measured: the error grows with $T$, because retrieving one item from
more items is what the rank limit forbids.

**State saturation in a linear recurrence with no decay.** Measured: early
items drowned out after a few hundred steps.

**A hybrid model getting the worst of both** if its attention layers are too
few to supply the retrieval the SSM layers lack.

## 13. Alternatives

**Do nothing.** Full attention with FlashAttention at 8–32k is fine, and most
deployments sit here.

**Retrieval.** Measured: the cheapest. {{part:12}}.

**More hardware.** Unexciting and often right. Attention's work can run in
parallel, so it spreads across more devices in a way a step-by-step
bottleneck would not.

**Shorter contexts.** Summarise, split into chunks, or restructure the task.
This is often the biggest win available, and people rarely even consider it.

**Distillation into a smaller model** ({{ch:fm-distillation}}). You train a
small model to copy a large one, which cuts every term at once.

## 14. Evaluation

**Check exactness** when you adopt FlashAttention. The output must match a
reference implementation to round-off.

**Compute $Lw$** before training with a window.

**Test long-range retrieval directly.** A needle-in-a-haystack task hides one
fact in a long text and asks for it. It shows what sparsity and linear attention
lose. A perplexity benchmark (a measure of average prediction quality) does
not.

**Profile before optimising.** Measured: which term is binding depends on $B$,
$T$ and whether you are training or serving. The answer changes.

**Compare against retrieval as a baseline.** It is usually the cheapest option,
and it is usually left out of the comparison.

## 15. Advanced Concepts

**FlashAttention-2 and -3** split the work better and use hardware features
that let parts run at the same time. **The algorithm is unchanged since the
original.** What improved is the implementation. Know this before you read them
as new methods.

**Ring attention** spreads the sequence across several devices. Keys and values
are passed around a ring, so each device attends over the whole sequence
without holding all of it. Combined with FlashAttention, it allows contexts of
millions of tokens ({{ch:inf-parallelism}}).

**Multi-head latent attention** squeezes the KV cache into a small, low-rank
form and rebuilds it when needed. That shrinks the cache well below GQA, at
some cost in compute. {{maturity:EMERGING}}

**Selective state spaces.** These make the recurrence's coefficients depend on
the input. That brings back behaviour based on content, at the cost of a harder
scan. This is the change that made SSMs competitive.

**The retrieval–capacity view.** A model with a fixed-size state can hold
$O(d^2)$ bits. Attention holds $O(Td)$, which grows with the context. Every
linear-time method is subject to {{ch:tf-why-attention}}'s bottleneck argument.
Hybrids exist exactly because a few full-attention layers bring back a path
with no capacity limit.

## 16. Connection to Previous Chapters

{{ch:tf-complexity}}'s table is what this chapter attacks, row by row. The
measured "which term is binding" table is that table filled in with real
numbers.

{{ch:dl-forward}}'s roofline is the whole justification for FlashAttention.
{{eq:flash-io-derived}} is an argument about arithmetic intensity and nothing
else. {{ch:dl-backprop}}'s gradient checkpointing is what the backward pass
does. {{ch:tf-multi-head}}'s GQA is already one of these techniques, and its
induction heads are what {{eq:linear-attention-rank}} says linear attention
loses. {{ch:dl-rnns}} is where the recurrence came from, and
{{eq:affine-composition}} fixes the property that chapter called fatal.
{{ch:tf-why-attention}}'s bottleneck argument applies unchanged to every
fixed-state method here.

Looking ahead: {{ch:inf-serving-stacks}} and {{ch:inf-batching}} build the
systems. {{ch:llm-long-context}} covers long context from start to finish.
{{ch:res-moe}} attacks the parameter term instead.

## 17. Exercises

**Beginner**

1. What does FlashAttention change, and what does it leave alone?
2. Why is it exact?
3. What does a sliding window cost, in path length?
4. Why can linear attention be written as a recurrence?
5. Why can a linear recurrence be run in parallel when a nonlinear one cannot?

**Intermediate**

6. Prove {{eq:online-sum}} correct by induction.
7. Derive {{eq:flash-io-derived}} and work out the reduction for
   $M = 200$KB, $d = 128$.
8. Use {{eq:window-effective-context}} to find the smallest window for a
   48-layer model at a 200k context.
9. Derive {{eq:linear-attention-recurrence}} from
   {{eq:linear-attention}}.
10. Explain why linear attention needs a decay.

**Advanced**

11. Prove {{eq:affine-composition}} and build the parallel scan.
12. Derive {{eq:linear-attention-rank}} and explain why it rules out exact
    retrieval.
13. Analyse the FlashAttention backward pass and derive the cost of its
    recomputation.
14. Design a sparse pattern with $O(T\sqrt{T})$ cost and path length 2, and
    prove the path length.

**Implementation**

15. Implement tiled attention and check that it is exact against a reference.
16. Implement a parallel scan and check it against the sequential version.
17. Implement linear attention with a decay, and measure recall as the decay
    rate changes.
18. Measure reachability for a proposed sparse pattern before training with it.

**Reasoning**

19. Your model runs out of memory at 32k context. Give the steps you would
    take, in order.
20. A linear-attention model matches full attention on perplexity but fails on
    a retrieval benchmark. Explain why.

## 18. Interview Questions

**"What does FlashAttention do?"** Tiling plus the online softmax, so the
$T\times T$ matrix never reaches main memory. Say that it is exact, and say what
it does not fix.

**"Why is it exact?"** $e^{a-c} = e^{a-b}e^{b-c}$. One line.

**"What does sparse attention cost?"** Path length, and the $Lw$ ceiling.

**"Why is linear attention worse?"** {{eq:linear-attention-rank}}: the limited
rank rules out exact retrieval.

**"Why can SSMs be trained at scale when RNNs cannot?"** Linear recurrences are
associative, so you can scan them in logarithmic depth.

**"How would you serve a 128k context?"** FlashAttention, GQA, a quantised
cache. And first ask whether retrieval would do the job.

## 19. Research Questions

**Why has efficient attention not replaced full attention?** The honest answer
is that FlashAttention took away the pressure. An approximation must now beat a
much cheaper exact baseline than the one it was first tested against.
{{maturity:EMERGING}}

**Can a model with a fixed-size state match attention?** Hybrids give the
strongest results, which suggests not on its own. {{ch:tf-why-attention}}'s
capacity argument says a fixed state must lose information at some point.
Nobody knows yet where that boundary sits. {{maturity:EMERGING}}

**What exactly does the softmax provide?** The rank argument here is the best
explanation so far, but it is not complete. It explains retrieval, but not
everything else that gets worse. {{maturity:RESEARCH FRONTIER}}

**How far can the KV cache be compressed?** Latent attention, quantisation and
eviction (throwing old entries out) all work. Nobody knows the limit.
{{maturity:EMERGING}}

## 20. Chapter Summary

This chapter attacked {{tbl:transformer-complexity}} row by row, and the order
matters. The first technique is exact, and every other one trades something
away.

FlashAttention rests on one line of algebra. The online softmax keeps a
running maximum and a running sum. Whenever the maximum rises, it rescales the
sum so far by $e^{m_{\text{old}} -
m_{\text{new}}}$. Because $e^{a-c} =
e^{a-b}e^{b-c}$, that correction is exact. Measured, the tiled version matched
the naive one to floating-point round-off at every sequence length. The largest
object it ever held was one tile, instead of the full $T\times T$ matrix. **No
approximation, no setting to tune, no quality question.** Memory traffic fell by
a measured factor that grows with the on-chip memory. What it does *not*
change: the FLOPs are identical, and the KV cache is untouched, because the
cache must stay in memory across decode steps.

Sparse attention trades away path length, and the measured reachability table
makes that trade concrete. A plain window of $w$ needs many layers to connect
distant positions. {{eq:window-effective-context}} caps the effective context
at $Lw$. Measured: an 80-layer model with a 1024 window cannot connect positions
more than about 82k apart, whatever you train it on. **Four global tokens, at
about a 2% cost increase, bring back two-hop reachability.** That is why
window-plus-global beats a plain window, and why the path-length column belongs
in every comparison.

Linear attention removes the softmax, so that $(\mat{Q}\mat{K}\T)\mat{V}$ can be
regrouped as $\mat{Q}(\mat{K}\T\mat{V})$. That gives linear cost, a recurrent
form and a fixed-size state. It is {{ch:dl-rnns}}'s recurrence, recovered from
attention by deleting one nonlinear step. What it loses is measured directly.
{{eq:linear-attention-rank}} limits the rank of the weight matrix to the feature
size, and a permutation matrix has rank $T$. So **a linear-attention head cannot
pick out one position from many.** The measured retrieval error grows with $T$,
while the softmax's does not. Induction and copying circuits need exactly what
this rules out. The measured decay experiment also shows the state filling up
without a decay. So linear attention with a decay is an LSTM cell with a matrix
for a state, with the same trade-off in how fast it forgets.

State space models are the successful line, and the reason is
{{eq:affine-composition}}. Composing affine maps is associative, so a *linear*
recurrence can be worked out by a balanced tree in $O(\log T)$ depth. Measured,
the parallel scan matched the sequential one exactly, with a depth two orders
of magnitude (about a hundred times) smaller. That is exactly the property
{{ch:dl-rnns}} found missing from a nonlinear recurrence. It is why SSMs train
at scale and LSTMs do not. They are not a better model; they are the same idea
with a computing property that modern hardware needs.

Finally, the honest count. The techniques used everywhere trade nothing or
almost nothing. The ones with the most published papers are mostly not used.
**That is not caution. FlashAttention removed most of the pressure the
approximate methods were built to relieve.** So an approximation must now
justify its quality cost against a far better exact baseline than the one it
was first tested against. The lesson reaches beyond attention. When an
expensive operation gets a better implementation, every approximation of it
must be checked again, and most do not survive.

## 21. Further Reading

{{cite:dao2022flash}} is the most important paper in this part, and you should
read all of it. Its section 2 argues that the field had been counting FLOPs
when the real limit was memory traffic. That is the argument, and the
algorithm follows from it almost automatically. The online softmax in section
3.1 takes half a page.

**On the sparse and linear papers**, the single papers matter less than the
pattern. Read two or three. Notice that each one reports good results on
benchmarks chosen together with the method. Then ask why none of them is
deployed. The answer in {{sec:19-research-questions}} is more useful than any
of the methods.

{{cite:press2022alibi}} matters here as the cheapest possible efficiency
technique: a fixed penalty for distance, with no parameters. It also reminds
you that the simplest idea in the area is sometimes competitive.

**On state space models**, the research moves so fast that any specific
citation goes out of date quickly. The lasting content is
{{eq:affine-composition}} and the parallel scan. The scan is a classic
algorithm from the 1980s applied to a new problem. Knowing that history tells
you the design space has been explored more than recent papers suggest.

**Where to go next:** this is the last chapter of {{part:7}}. The part
assessment asks you to build a transformer from these parts.
{{part:8}} begins the applications, starting with the language tasks this
architecture was built for.
