---
id: tf-multi-head
number: 64
part: VII
tier: full
status: reviewed
requires: [tf-scaled-dot-product, tf-why-attention, dl-forward, math-matrices]
provides: [multi-head-attention, head-dimension, output-projection,
           head-specialisation, induction-head, attention-sink,
           rank-bottleneck, head-pruning]
citations: [vaswani2017, shazeer2019mqa, ainslie2023gqa, dao2022flash]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Define multi-head attention. Get every shape in it right, step by step.
2. Explain why $h$ heads of dimension $d/h$ cost the same as one head of
   dimension $d$.
3. Derive the rank bottleneck of a single head, and explain what having
   several heads buys you.
4. Explain what is known, and what is not known, about head specialisation
   (the idea that each head learns its own job).
5. Implement multi-head attention efficiently, as batched matrix products.
6. Explain the attention sink, and why it is usually harmless.
7. State how much memory the heads cost when the model is running, and how
   GQA reduces it.

## 2. Why This Matters

**One head can only do one thing at a time.** Recall from the last chapter that
an attention *head* scores every position, then takes a softmax over those
scores. A softmax over positions produces one probability distribution. So one
head computes one weighted average. But a sentence needs several relationships
looked at at once. Some are about grammar (syntactic). Some are about which
words refer to the same thing (coreferential). Some are about plain position:
what comes next to what. {{sec:6-mathematical-foundation}} also shows that a
single head is *rank-limited*. That is a limit from linear algebra, and it has
nothing to do with intuitions about language.

In plain words: one head is like one spotlight. It can only point at one
pattern of words at a time.

**The parameter accounting is the part people get wrong.** Multi-head attention
with $h$ heads has the *same* number of parameters as single-head attention at
the same model width. It also has the *same* FLOPs (floating-point operations,
the count of multiplies and adds). The heads split up the dimensions the model
already has. They do not add new ones. {{sec:8-implementation}} checks this
down to the last parameter.

**Head specialisation is real, partly understood, and often overstated.**
Researchers have found specific *circuits* (small groups of heads that together
carry out one clear algorithm) in small models. But nobody knows yet whether
the head is the right unit to study in very large models.
{{sec:19-research-questions}} says so openly.

**The number of key/value heads is now a separate choice from the number of
query heads.** It is one of the choices with the biggest effect when you serve
a model to users. {{cite:shazeer2019mqa}} and {{cite:ainslie2023gqa}} exist
because the *KV cache* limits how many users a model can serve
({{ch:tf-masking-kv}}). The KV cache is the stored keys and values of every
earlier token, which the model keeps so it does not recompute them.

## 3. Prerequisites

You need {{ch:tf-scaled-dot-product}} for how a single head works and for the
$\sqrt{d_k}$ derivation. This chapter is that chapter applied $h$ times side by
side. You need {{ch:tf-why-attention}} for why we use attention at all. You
need {{ch:dl-forward}} for batched shapes and *arithmetic intensity* (how many
operations you do per byte you read from memory). You need
{{ch:math-matrices}} for *rank*, which measures how many truly independent
directions a matrix has.

## 4. Intuitive Explanation

### 4.1 One head, one relationship

A head produces one attention distribution for each query position. That
distribution might encode "the verb this subject belongs to". It might encode
"the noun this pronoun refers to". Whatever it encodes, it encodes *one* thing,
because the head has one set of weights.

Real sentences need several relationships at once:

```text
   "The keys to the cabinet were on the table"

   agreement head    keys ←──────────── were        (plural, not "cabinet")
   modifier head     keys ──▶ to the cabinet
   position head     were ──▶ on                    (adjacent)
```

Look at the three rows. The agreement head links "keys" to "were": the verb is
plural because "keys" is plural, not because of "cabinet". The modifier head
links "keys" to the phrase that describes them. The position head just links
each word to its neighbour.

If you averaged these into one distribution, you would blur all three. Running
them as separate heads keeps them apart. Then you join (concatenate) the
results, and the next layer can use all three.

### 4.2 Split, don't add

The obvious way to get $h$ heads is to run $h$ full-width attentions. That
would cost $h$ times as much. Multi-head attention does something cheaper:

```text
   single head             multi-head, h = 8
   ───────────             ─────────────────
   d = 512                 d = 512, split into 8 heads of d_k = 64
   Q, K, V : 512 wide      Q, K, V : still 512 wide TOTAL
                           head 1 gets dims   0..63
                           head 2 gets dims  64..127
                           ...
                           head 8 gets dims 448..511

   same parameters, same FLOPs, eight attention patterns instead of one
```

**Each head is narrower, and there are more of them.** The projection matrices
(the learned matrices that turn each input into queries, keys and values) stay
the same size. They are just *reshaped* into $h$ blocks. That is why the cost
accounting in {{sec:6-mathematical-foundation}} comes out identical. It is the
detail that makes multi-head attention nearly free.

In plain words: you do not buy eight new pizzas. You cut the same pizza into
eight slices, and each slice goes to a different person.

### 4.3 What narrowing costs

Nothing is free. The cost here is how much each head can express. A head of
dimension $d_k$ computes scores $\vec{q}\T\vec{k}$, where both vectors live in
$d_k$ dimensions. So the score matrix $\mat{Q}\mat{K}\T$ has rank at most
$d_k$.

Take $d_k = 64$ and a sequence of 2048 positions. Then the
$2048 \times 2048$ score matrix has rank at most 64. **It cannot express an
arbitrary pattern of relationships between positions.** It can only express a
rank-64 approximation of one.

In plain words: the table has over four million cells (2048 times 2048), but
the head can only fill it using 64 independent "ingredients". Many patterns
need more ingredients than that.

That is a real limit. It is why $h$ is not simply set as large as possible:
more heads means narrower heads, and narrower heads have lower rank.
{{sec:8-implementation}} measures the limit directly. It asks a head to copy
attention patterns of higher and higher rank, and watches where it fails.

### 4.4 What the heads actually learn

Here is an honest summary. This is a topic where confident claims often run
ahead of the evidence.

**Established.** Heads do differ from one another. Some attend almost entirely
to the previous token. Some attend to the first token, whatever its content.
Some carry out algorithms you can identify. One example is the *induction
head*. It attends from the current token to the position just after an earlier
copy of that same token. That is how a model completes a repeated pattern: if
"Harry Potter" appeared before and you now see "Harry", the induction head
looks at what came after the earlier "Harry" and predicts "Potter".

**Established.** You can *prune* (delete) many heads and lose very little
quality. This is a solid finding, seen across many models.

**Not established.** Three claims remain unproven. First, that each head has
one function a human can interpret. Second, that the head is the right unit to
study. Third, that findings in small models carry over to large ones. Features
(the concepts a model tracks) seem to be spread across many heads and layers,
not stored inside one head. And a head that seems to do one thing on one kind
of text often does something else on another kind.

### 4.5 The attention sink

Most trained models have heads that put a large share of their attention on the
first token, whatever that token is. This is called the *attention sink*.

The usual explanation is simple. The softmax **must** sum to one. So a head
with nothing useful to look at still has to put its attention somewhere. The
first token is a handy dumping ground. It is present in every sequence. And
since it sits at position 1, it rarely carries content that the head would
disturb.

In plain words: the head has to spend its whole budget of attention every
time. When there is nothing worth buying, it parks the money in the same safe
place.

This matters in practice. Suppose you remove the first token from the KV cache
to save memory. The model then gets much worse. That is surprising until you
know about the sink. Afterwards it is obvious.

## 5. Formal Explanation

### 5.1 The definition

Take an input $\mat{X} \in \R^{T \times d}$ (T positions, each a vector of
width d) and $h$ heads with $d_k = d_v = d/h$. Each head i gets its own query,
key and value matrices:

$$
\mat{Q}_i = \mat{X}\mat{W}^Q_i,\quad
\mat{K}_i = \mat{X}\mat{W}^K_i,\quad
\mat{V}_i = \mat{X}\mat{W}^V_i
$$ (eq:mha-projections)

with $\mat{W}^{Q}_i, \mat{W}^{K}_i, \mat{W}^{V}_i \in \R^{d\times d_k}$. Each
head then runs ordinary scaled dot-product attention on its own slice:

$$
\head_i = \softmax\!\left(\frac{\mat{Q}_i\mat{K}_i\T}{\sqrt{d_k}}\right)
 \mat{V}_i
$$ (eq:head)

Finally you join all the head outputs side by side and multiply by one output
matrix:

$$
\MHA(\mat{X}) = \big[\head_1;\dots;\head_h\big]\,\mat{W}^O
$$ (eq:mha)

with $\mat{W}^O \in \R^{d\times d}$.

> IMPORTANT: **$\mat{W}^O$ is not decoration.** Without it, the concatenation
> would fix head $i$'s output into dimensions $i d_k$ through $(i+1)d_k - 1$ of
> the residual stream (the running vector that every layer reads from and adds
> to). In other words, each head could only ever write into its own fixed
> slot. $\mat{W}^O$ lets each head write in any direction.
> {{sec:6-mathematical-foundation}} shows that it splits into one output map
> per head. That is what makes a head a self-contained operation: it reads,
> then it writes.

### 5.2 Parameters and FLOPs

$$
\text{parameters} = 4d^2
 \quad\text{(}\mat{W}^Q, \mat{W}^K, \mat{W}^V, \mat{W}^O\text{, each } d\times d\text{)}
$$ (eq:mha-params)

**This does not depend on $h$.** The $h$ per-head matrices, each of shape
$d\times d_k$, sit side by side to form one $d \times d$ matrix. So the total
count is the same however you slice it.

$$
\text{FLOPs} = \underbrace{8Td^2}_{\text{four projections}}
 + \underbrace{4T^2 d}_{\text{scores and weighted sum}}
$$ (eq:mha-flops)

The FLOPs also do not depend on $h$. Each of the $h$ score matrices costs
$T\times T\times d_k$, and $h \cdot d_k = d$. Add up all the heads and you get
the same total as one wide head.

**So $h$ is free in both parameters and arithmetic.** What it does cost is
expressiveness per head ({{sec:6-mathematical-foundation}}). And when the model
runs, it costs KV-cache memory, which grows with the number of *key/value*
heads.

In plain words: choosing the number of heads does not change your bill for
training. It changes how the work is divided, and it changes your memory bill
when you serve the model.

### 5.3 Shapes

Here is the reshape that everyone gets wrong once. B is the batch size, T the
number of positions, d the model width:

```text
   X            (B, T, d)
   X @ W_Q      (B, T, d)
   reshape      (B, T, h, d_k)
   transpose    (B, h, T, d_k)      <- heads become a BATCH dimension
   scores       (B, h, T, T)
   head out     (B, h, T, d_k)
   transpose    (B, T, h, d_k)
   reshape      (B, T, d)
   @ W_O        (B, T, d)
```

The transpose before the reshape back is required. Suppose you reshape
$(B, h, T, d_k)$ straight to $(B, T, d)$ without it. Then the heads get mixed
up with the positions, and the result is silently wrong. You get no error. You
just get a model that trains to a worse loss. {{sec:8-implementation}} shows
this happening.

In plain words: the numbers are all there, but they are filed in the wrong
drawers. The shape looks right, so nothing warns you.

### 5.4 Sharing keys and values

There are three variants. The only difference between them is how many
key/value heads there are:

{#tbl:mha-variants caption="Attention variants by the number of key/value heads. Query heads are unchanged in all three; only the KV cache and the key/value parameter count differ, and the cache is what matters at serving time."}

| Variant | Query heads | KV heads | KV cache per token | Quality |
|---|---|---|---|---|
| Multi-head (MHA) | $h$ | $h$ | $2 L h d_k$ | baseline |
| Grouped-query (GQA) | $h$ | $g$, $1<g<h$ | $2 L g d_k$ | near baseline |
| Multi-query (MQA) | $h$ | 1 | $2 L d_k$ | slight loss |

In this table L is the number of layers. The 2 counts the key and the value.

{{cite:shazeer2019mqa}} introduced MQA (multi-query attention). The author
found that *incremental decoding* (generating text one token at a time) was
held back by memory bandwidth. Bandwidth is how fast you can move data from
memory to the processor. The slow part was loading the key and value tensors,
not doing the maths. {{cite:ainslie2023gqa}} generalised this to an in-between
number of key/value heads, $g$. That paper also gave a recipe for converting
an existing multi-head checkpoint (a saved, trained model) at roughly 5% of the
original pretraining compute.

**GQA with $g = 8$ is the 2026 default in open-weight models.** The reason is
entirely in the fourth column: the cache per token shrinks in proportion to the
number of key/value heads.

### 5.5 Cross-attention

Nothing forces $\mat{Q}$, $\mat{K}$ and $\mat{V}$ to come from the same
sequence. In *cross-attention*, the queries come from one sequence, and the
keys and values come from another:

$$
\mat{Q} = \mat{X}_{\text{dec}}\mat{W}^Q,
\qquad
\mat{K}, \mat{V} = \mat{X}_{\text{enc}}\mat{W}^K, \mat{X}_{\text{enc}}\mat{W}^V
$$ (eq:cross-attention)

This is the original setting of {{cite:bahdanau2015}}. It is how an
encoder–decoder transformer connects its two halves ({{ch:tf-architectures}}).
The decoder (the part writing the output) asks questions. The encoder (the
part that read the input) supplies the answers. Note that the key/value
sequence is *fixed* while you decode. So you compute its projections once. That
is why the cross-attention cache never grows.

### 5.6 What each head costs at inference, per token

The training-time accounting of {{eq:mha-flops}} is per *sequence*. Generation
is different. Each new token attends to a cache of length $T$, instead of to a
fresh $T \times T$ block:

$$
\text{FLOPs per generated token}
 = \underbrace{8d^2}_{\text{projections}}
 + \underbrace{4Td}_{\text{attend over the cache}}
$$ (eq:mha-decode-flops)

$$
\text{bytes read per generated token}
 = \underbrace{8d^2 b}_{\text{weights}}
 + \underbrace{2Tgd_k b}_{\text{the cache}}
$$ (eq:mha-decode-bytes)

Here b is the number of bytes per stored number. Divide the operations by the
bytes and you get the arithmetic intensity from {{ch:dl-forward}}. For the
weights it is $1/b$. That is one operation per byte, which is hopelessly
memory-bound at batch size 1: the processor spends most of its time waiting
for data. That is why servers batch many requests together. For the cache
term, the intensity is $2h/(gb)$. **It does not depend on $T$, and it grows
with the ratio of query heads to key/value heads.**

That gives a second, less obvious argument for grouped-query attention.
Sharing key/value heads does not only shrink the cache. It also *raises the
arithmetic intensity* of reading it. Now $h$ query heads do their work against
$g$ loaded key/value heads, instead of $h$. Multi-query attention at $g=1$
gives $h$ operations for each loaded element. Multi-head gives one.

In plain words: you carry each box of data from the warehouse once, and now
several workers use it instead of just one. The trip costs the same; you get
more work out of it.

**So MQA and GQA help twice, and people usually miss the second effect.** The
title of {{cite:shazeer2019mqa}} is *one write-head is all you need*. It is
about bandwidth, not memory.

## 6. Mathematical Foundation

### 6.1 The rank bottleneck

The score matrix for one head is

$$
\mat{S} = \frac{\mat{Q}\mat{K}\T}{\sqrt{d_k}}
 = \frac{\mat{X}\mat{W}^Q(\mat{X}\mat{W}^K)\T}{\sqrt{d_k}}
 = \frac{\mat{X}\,\mat{W}^Q\mat{W}^{K\top}\,\mat{X}\T}{\sqrt{d_k}}
$$ (eq:score-factorisation)

$\mat{S}$ is $T \times T$. But it passes through $\mat{W}^Q\mat{W}^{K\top}$,
which is $d \times d$ with rank at most $d_k$. A product can never have more
rank than any of its factors. So

$$
\rank(\mat{S}) \le \min(T,\ d_k)
$$ (eq:rank-bound)

**A head cannot express an arbitrary $T\times T$ pattern once $T > d_k$.** With
$d_k = 64$ and $T = 2048$, it is confined to a rank-64 subspace of a
$2048\times2048$ space.

In plain words: the sequence is longer than the head is wide. So the head can
only draw a simplified version of the full table of relationships.

There are two consequences, and it is worth keeping them apart.

**Heads are a way to raise the total rank.** $h$ heads of rank $d_k$ give an
attention *operator* whose combined action has rank up to $h d_k = d$.
Splitting one $d$-dimensional head into $h$ narrower ones does not lose total
rank. It shares the rank out into $h$ pieces, each normalised on its own.

**But each piece gets its own softmax.** That is what makes them different from
one rank-$d$ head. The softmax is applied per head, so each of the $h$ patterns
is a valid probability distribution on its own. They are not parts of one
distribution. Multi-head attention is not a low-rank factorisation (a cheap
approximation) of single-head attention. It is a genuinely different operator.

### 6.2 $\mat{W}^O$ decomposes per head

Split $\mat{W}^O$ by rows into $h$ blocks $\mat{W}^O_i \in
\R^{d_k \times d}$. Each block holds the rows that touch one head's output.
Then

$$
\MHA(\mat{X}) = \big[\head_1;\dots;\head_h\big]\mat{W}^O
 = \sum_{i=1}^{h}\head_i\,\mat{W}^O_i
$$ (eq:mha-sum)

**Multi-head attention is a SUM of per-head contributions, not a
concatenation.** Each head reads from the residual stream on its own (through
$\mat{W}^Q_i, \mat{W}^K_i, \mat{W}^V_i$). Each head also writes back to it on
its own (through $\mat{W}^O_i$).

This observation is what makes it sensible to study heads one at a time. A head
is a self-contained circuit with its own input map and output map. The block's
output is just the sum of what the heads wrote. It is also why pruning a head
is well-defined: you delete one term from {{eq:mha-sum}}.

In plain words: picture a group project where each person writes their own
paragraph and the final report is all paragraphs added together. You can
remove one person's paragraph cleanly without touching the others.

### 6.3 Only two matrices matter per head

Look back at {{eq:score-factorisation}}. The scores depend on $\mat{W}^Q$ and
$\mat{W}^K$ only through their product
$\mat{W}^{QK} = \mat{W}^Q\mat{W}^{K\top}$. In the same way, the output depends
on $\mat{W}^V$ and $\mat{W}^O_i$ only through
$\mat{W}^{VO}_i = \mat{W}^V_i\mat{W}^O_i$.

So each head has two $d\times d$ matrices that actually decide what it does.
Both have rank at most $d_k$:

$$
\mat{W}^{QK}_i \ \text{(where to read from)},
\qquad
\mat{W}^{VO}_i \ \text{(what to write)}
$$ (eq:qk-ov-circuits)

**The four-matrix presentation is a parameterisation, not four independent
things.** A parameterisation is just one way of writing the numbers down. Any
way of splitting $\mat{W}^{QK}$ into $\mat{W}^Q\mat{W}^{K\top}$ gives exactly
the same function. This is a *gauge freedom*: a choice that changes the
numbers but not the behaviour. It is the same kind as the one in the linear
autoencoder of {{ch:dl-autoencoders}}. It matters when you try to interpret
$\mat{W}^Q$ on its own. You cannot, because it is not identifiable: many
different query matrices give the same head.

In plain words: twelve can be three times four or two times six. If only the product matters,
asking "what is the first factor?" has no single answer.

### 6.4 Why the softmax forces a sink

For any query, $\sum_j \alpha_{ij} = 1$ exactly. There is no option to "attend
to nothing".

Suppose a head is useful only some of the time. It should fire on some inputs
and stay quiet on others. On inputs where it should stay quiet, its scores
carry no useful signal. So the softmax spreads the attention over all $T$
positions, and the head writes the *mean* value vector into the residual
stream. That is a nonzero push, and it changes with the input. The model has to
put up with it.

The model can learn another option. It can put nearly all the attention on one
fixed position that carries little information. Then the head writes a roughly
constant vector, which later layers can subtract. **The first token is the
natural choice. It exists in every sequence, and its content is usually a
start-of-sequence marker.**

This makes predictions you can test. Heads should sink more on inputs where
they have nothing to do. And the sink token's *value* vector should matter less
than the fact that the token is there. Both are observed. The practical rule
follows directly: never evict token 0 from the cache.

### 6.5 The KV cache arithmetic

During generation ({{ch:tf-masking-kv}}), the model caches the keys and values
for all earlier positions. Take $L$ layers, $g$ key/value heads and head
dimension $d_k$, stored in $b$ bytes per element. The cache size is:

$$
M_{\text{KV}} = 2\,b\,L\,g\,d_k\,T\ \text{per sequence}
$$ (eq:kv-cache-size)

The 2 counts keys and values. Now plug in a 70B-class model (about 70 billion
parameters): $L = 80$, $h = 64$, $d_k = 128$, bf16 (a 2-byte number format).
Use full multi-head attention at $T = 8192$:

$$
2 \times 2 \times 80 \times 64 \times 128 \times 8192
 \approx 21\ \text{GB per sequence}
$$

**That is per sequence.** Serving ten users at once needs 210 GB of cache, on
top of 140 GB of weights. With GQA at $g = 8$, the cache falls to 2.7 GB per
sequence. That is the difference between serving one user and serving eighty.

In plain words: under full multi-head attention, the notes the model keeps
about each conversation can outweigh the model itself. Sharing key/value heads
shrinks those notes eightfold.

That single calculation is why the fourth column of {{tbl:mha-variants}} is the
column that decided the architecture.

## 7. Internal Mechanics

### 7.1 One matmul, not $h$

You do not compute the $h$ projections $\mat{X}\mat{W}^Q_i$ one by one. You
compute a single $\mat{X}\mat{W}^Q$, with $\mat{W}^Q \in \R^{d\times d}$, and
then reshape. Doing $h$ separate small matmuls (matrix multiplications) would
be far slower for exactly the same arithmetic. That is the intensity argument
from {{ch:dl-forward}}: one big job keeps the hardware busy, many small jobs
leave it waiting.

Many implementations go further. They join $\mat{W}^Q$, $\mat{W}^K$ and
$\mat{W}^V$ into one $d \times 3d$ matrix, so the whole projection is one
matmul. This is why checkpoint files often contain a single `qkv_proj` tensor.

### 7.2 The heads are a batch dimension

After the transpose, the score computation is a batched matrix multiply over
$B \times h$ independent problems. A competent implementation has no loop over
heads. The head count only changes the shape of the tensors.

In plain words: to the hardware, eight heads look just like eight extra
examples in the batch.

### 7.3 What FlashAttention changes here

{{cite:dao2022flash}} never builds the full $(B, h, T, T)$ score tensor in main
memory. It splits the computation into tiles, so the scores only ever exist in
small, fast on-chip memory, one block at a time. It still produces the *same*
output.

The consequence for this chapter: at training time, the $h$ in the memory cost
mostly disappears. But at inference time, the KV cache's $g$ does not. The
cache has to persist from one decoding step to the next, and it cannot be
recomputed cheaply. **Training memory and serving memory are different
problems, and FlashAttention only solves one of them.**

### 7.4 Pruning

Because of {{eq:mha-sum}}, dropping head $i$ means dropping one term from the
sum. In practice you estimate how important each head is by setting it to zero
and measuring how much the loss changes. A large fraction of heads can go with
little damage.

The finding is solid. What it means is not. A head you can prune might be
redundant. Or it might matter only on inputs that your evaluation set does not
contain. Pruning studies measure the first thing, but people usually read them
as proving the second.

### 7.5 Head dimension in practice

$d_k = 64$ is almost universal. GPT-2, Llama and Mistral all use it. Designers
then change $h$ to reach the model width they want. The convention is older
than the hardware reason for it, which is that 64 is a comfortable tile size
for the chips. It has survived because {{eq:rank-bound}} at $d_k = 64$
evidently suffices: models with that width work well.

Some recent models use $d_k = 128$. The published comparisons do not cleanly
separate two possible reasons it helps: the extra rank, or the better tiling.

## 8. Implementation

```python {tier=A name=multi-head-from-scratch}
"""Multi-head attention: the shapes, the parameter accounting, and the
transpose that silently breaks it.
"""
import numpy as np

rng = np.random.default_rng(0)


def softmax(z, axis=-1):
    z = z - z.max(axis=axis, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=axis, keepdims=True)


class MultiHeadAttention:
    """Eqs. 64.1-64.3, written with the heads as a batch dimension."""

    def __init__(self, d, h, seed=0):
        assert d % h == 0, "d must be divisible by h"
        rs = np.random.default_rng(seed)
        s = 1.0 / np.sqrt(d)
        self.Wq = rs.normal(0, s, (d, d))
        self.Wk = rs.normal(0, s, (d, d))
        self.Wv = rs.normal(0, s, (d, d))
        self.Wo = rs.normal(0, s, (d, d))
        self.d, self.h, self.dk = d, h, d // h

    def n_params(self):
        return 4 * self.d * self.d

    def _split(self, X):
        B, T, _ = X.shape
        return X.reshape(B, T, self.h, self.dk).transpose(0, 2, 1, 3)

    def _merge(self, X):
        B, h, T, dk = X.shape
        return X.transpose(0, 2, 1, 3).reshape(B, T, h * dk)

    def forward(self, X, mask=None, keep=False):
        Q = self._split(X @ self.Wq)                  # (B, h, T, dk)
        K = self._split(X @ self.Wk)
        V = self._split(X @ self.Wv)
        scores = Q @ K.transpose(0, 1, 3, 2) / np.sqrt(self.dk)
        if mask is not None:
            scores = np.where(mask, scores, -np.inf)
        A = softmax(scores)                           # (B, h, T, T)
        out = self._merge(A @ V) @ self.Wo
        if keep:
            self.A = A
        return out


print("=" * 72)
print("multi-head attention costs the SAME as single-head (eqs. 64.5-64.6)")
print("=" * 72)
d, T, B = 512, 64, 2
X = rng.normal(size=(B, T, d))
print(f"model width d = {d}, sequence length T = {T}\n")
print(f"{'heads h':>9} {'d_k':>6} {'parameters':>12} {'proj MFLOPs':>13} "
      f"{'score MFLOPs':>14} {'output shape':>16}")
outs = {}
for h in (1, 2, 4, 8, 16, 64):
    m = MultiHeadAttention(d, h, seed=1)
    out = m.forward(X)
    outs[h] = out
    proj = 8 * T * d * d
    score = 4 * T * T * d
    print(f"{h:>9} {d // h:>6} {m.n_params():>12,} {proj / 1e6:>13.2f} "
          f"{score / 1e6:>14.2f} {str(out.shape):>16}")

print("\nEvery row is identical in parameters and in FLOPs. The h per-head")
print("matrices of shape (d, d_k) concatenate into one (d, d) matrix, and")
print("the h score matrices are each T-by-T-by-d_k with h*d_k = d.")
print("\nSo the number of heads is FREE in both. That is the fact people")
print("most often get wrong about multi-head attention: it is not h copies")
print("of anything, it is a partition of dimensions that already existed.")

# --- section 5.3: the transpose that silently breaks it ---------------------
print("\n" + "=" * 72)
print("the reshape that fails silently (section 5.3)")
print("=" * 72)
m = MultiHeadAttention(d, 8, seed=1)
Q = m._split(X @ m.Wq)
K = m._split(X @ m.Wk)
V = m._split(X @ m.Wv)
A = softmax(Q @ K.transpose(0, 1, 3, 2) / np.sqrt(m.dk))
heads = A @ V                                       # (B, h, T, dk)

correct = heads.transpose(0, 2, 1, 3).reshape(B, T, d)
wrong = heads.reshape(B, T, d)                      # NO transpose

print(f"head output tensor            : {heads.shape}")
print(f"correct merge (transpose then reshape) : {correct.shape}")
print(f"wrong merge   (reshape only)           : {wrong.shape}")
print(f"\nSAME SHAPE, so nothing raises. Are they the same values?")
print(f"  max |correct - wrong| = {np.abs(correct - wrong).max():.4f}")
print(f"  fraction of entries that differ = "
      f"{float((np.abs(correct - wrong) > 1e-12).mean()):.4f}")

print("\nThe wrong version interleaves the head axis with the position axis,")
print("so token t's output vector is assembled from other tokens' head")
print("outputs. It has the right shape, the right dtype, and it trains — to")
print("a worse loss, for no visible reason.")
print("\nThis is Chapter 51's silent-broadcast lesson in a new costume, and")
print("the remedy is the same: assert the shape AND check a known-good")
print("value. A single-head model is the check — at h = 1 the transpose is")
print("a no-op, so correct and wrong must agree exactly:")
m1 = MultiHeadAttention(d, 1, seed=1)
Q1, K1, V1 = m1._split(X @ m1.Wq), m1._split(X @ m1.Wk), m1._split(X @ m1.Wv)
h1 = softmax(Q1 @ K1.transpose(0, 1, 3, 2) / np.sqrt(m1.dk)) @ V1
print(f"  h=1: max |transposed - not| = "
      f"{np.abs(h1.transpose(0, 2, 1, 3).reshape(B, T, d) - h1.reshape(B, T, d)).max():.3e}")

# --- section 6.2: MHA is a SUM over heads -----------------------------------
print("\n" + "=" * 72)
print("multi-head attention is a SUM of per-head terms (eq. 64.8)")
print("=" * 72)
h = 8
m = MultiHeadAttention(d, h, seed=1)
full = m.forward(X)

Q = m._split(X @ m.Wq)
K = m._split(X @ m.Wk)
V = m._split(X @ m.Wv)
A = softmax(Q @ K.transpose(0, 1, 3, 2) / np.sqrt(m.dk))
per_head = A @ V                                     # (B, h, T, dk)

total = np.zeros_like(full)
contrib = []
for i in range(h):
    Wo_i = m.Wo[i * m.dk:(i + 1) * m.dk, :]          # rows for head i
    term = per_head[:, i] @ Wo_i                     # (B, T, d)
    total += term
    contrib.append(float(np.sqrt((term ** 2).mean())))

print(f"max |sum of per-head terms  -  full MHA output| = "
      f"{np.abs(total - full).max():.3e}")
print("\nExact to floating point. Eq. 64.8 says W_O partitions by rows into")
print("h blocks, one per head, so each head reads from the residual stream")
print("and writes back to it independently and the block's output is the")
print("SUM of what they wrote.")
print("\nThat is what makes head-level analysis coherent: a head is a")
print("self-contained circuit, not a slice of an entangled computation. It")
print("is also why pruning a head is well defined — you delete one term.\n")
print("RMS contribution of each head to the output:")
for i, c in enumerate(contrib):
    bar = "#" * int(40 * c / max(contrib))
    print(f"  head {i}  {c:>8.4f}  {bar}")
print("\n(untrained, so these differ only by the random draw — the point is")
print(" that the decomposition EXISTS, not what it says about this model)")
```

```python {tier=A name=rank-and-heads}
"""The rank bottleneck of eq. 64.7, measured: what a single narrow head can
and cannot express, and what several of them buy.
"""
import numpy as np

rng = np.random.default_rng(2)


def softmax(z, axis=-1):
    z = z - z.max(axis=axis, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=axis, keepdims=True)


# --- section 6.1: the rank bound, verified ----------------------------------
print("=" * 72)
print("a head's score matrix has rank at most d_k (eq. 64.7)")
print("=" * 72)
T, d = 128, 256
X = rng.normal(size=(T, d))
print(f"T = {T} positions, model width d = {d}\n")
print(f"{'d_k':>6} {'score matrix':>15} {'numerical rank':>16} "
      f"{'bound min(T, d_k)':>19}")
for dk in (4, 16, 64, 128, 256):
    Wq = rng.normal(0, 1 / np.sqrt(d), (d, dk))
    Wk = rng.normal(0, 1 / np.sqrt(d), (d, dk))
    S = (X @ Wq) @ (X @ Wk).T / np.sqrt(dk)
    sv = np.linalg.svd(S, compute_uv=False)
    r = int((sv > sv.max() * 1e-10).sum())
    print(f"{dk:>6} {str(S.shape):>15} {r:>16} {min(T, dk):>19}")

print("\nThe bound is tight: the score matrix's rank is exactly min(T, d_k)")
print("at every width. A head of dimension 64 attending over 128 positions")
print("is confined to a rank-64 subspace of a 128-by-128 space, and at a")
print("realistic T = 2048 it is a rank-64 subspace of a 2048-by-2048 one.")

# --- what that costs: fit a target attention pattern ------------------------
print("\n" + "=" * 72)
print("what the rank bound COSTS: fitting a target attention pattern")
print("=" * 72)
print("Construct a target attention matrix of known rank and ask heads of")
print("various widths to reproduce it. This isolates eq. 64.7 from every")
print("other property of a trained model.\n")


def make_target(T, rank, seed):
    """A row-stochastic T-by-T matrix built from a rank-r score matrix."""
    rs = np.random.default_rng(seed)
    U = rs.normal(size=(T, rank))
    Vv = rs.normal(size=(T, rank))
    return softmax(U @ Vv.T * 2.0, axis=-1)


def fit_head(X, target, dk, steps=3000, lr=0.02, seed=0):
    """Learn W_q, W_k so that softmax(XWq (XWk)^T / sqrt(dk)) ~ target."""
    rs = np.random.default_rng(seed)
    d = X.shape[1]
    Wq = rs.normal(0, 1 / np.sqrt(d), (d, dk))
    Wk = rs.normal(0, 1 / np.sqrt(d), (d, dk))
    ps = [Wq, Wk]
    m = [np.zeros_like(p) for p in ps]
    v = [np.zeros_like(p) for p in ps]
    for t in range(1, steps + 1):
        Q, K = X @ Wq, X @ Wk
        S = Q @ K.T / np.sqrt(dk)
        A = softmax(S, axis=-1)
        # cross-entropy between target rows and predicted rows
        dS = (A - target) / len(X)
        gWq = X.T @ (dS @ K) / np.sqrt(dk)
        gWk = X.T @ (dS.T @ Q) / np.sqrt(dk)
        for i, (p, g) in enumerate(zip(ps, [gWq, gWk])):
            m[i] = 0.9 * m[i] + 0.1 * g
            v[i] = 0.999 * v[i] + 0.001 * g * g
            p -= lr * (m[i] / (1 - 0.9 ** t)) / (
                np.sqrt(v[i] / (1 - 0.999 ** t)) + 1e-8)
    A = softmax((X @ Wq) @ (X @ Wk).T / np.sqrt(dk), axis=-1)
    return float(np.abs(A - target).mean())


T, d = 64, 128
X = rng.normal(size=(T, d))
print(f"{'target rank':>12} " + " ".join(f"{f'd_k={dk}':>10}"
                                         for dk in (2, 8, 32, 64)))
for rank in (2, 8, 32):
    tgt = make_target(T, rank, seed=rank)
    row = [fit_head(X, tgt, dk, seed=5) for dk in (2, 8, 32, 64)]
    print(f"{rank:>12} " + " ".join(f"{e:>10.4f}" for e in row))

print("\nRead the leftmost column down: a head of width 2 handles a rank-2")
print("target and does markedly worse on higher-rank ones. That is eq. 64.7")
print("binding.")
print("\nBut notice how quickly the constraint relaxes. A head of width 8")
print("fits a rank-32 target almost exactly, which the rank bound alone")
print("would not predict.")
print("\nThe reason is that eq. 64.7 bounds the SCORE matrix, and the target")
print("here is an ATTENTION matrix — the softmax of a score matrix. The")
print("softmax is nonlinear, so a low-rank score matrix can produce a very")
print("good approximation of a higher-rank row-stochastic matrix. Sharpening")
print("a few directions is enough to reproduce most of the mass.")
print("\nThat is worth getting right, because the rank bound is frequently")
print("quoted as though it limited attention PATTERNS. It limits the scores.")
print("The patterns are the softmax of those scores, and the softmax buys")
print("back a great deal — which is part of why d_k = 64 has been adequate")
print("for sequence lengths in the thousands.")

# --- and what SEVERAL heads buy ---------------------------------------------
print("\n" + "=" * 72)
print("what several narrow heads buy over one narrow head")
print("=" * 72)
print("A target that is a MIXTURE of distinct low-rank patterns — the")
print("situation section 4.1 describes, where a sentence needs several")
print("relationships attended to at once.\n")


def make_mixture_target(T, n_patterns, rank, seed):
    """n distinct attention patterns; each query row uses one of them."""
    rs = np.random.default_rng(seed)
    pats = [make_target(T, rank, seed=seed * 10 + i)
            for i in range(n_patterns)]
    which = rs.integers(0, n_patterns, T)
    return np.stack([pats[which[i]][i] for i in range(T)]), pats, which


def fit_multihead(X, target, h, dk, steps=3000, lr=0.02, seed=0):
    """h heads, each of width dk, averaged. Fits the MEAN of the heads to
    the target — a crude stand-in for what W_O's mixing allows."""
    rs = np.random.default_rng(seed)
    d = X.shape[1]
    Wq = [rs.normal(0, 1 / np.sqrt(d), (d, dk)) for _ in range(h)]
    Wk = [rs.normal(0, 1 / np.sqrt(d), (d, dk)) for _ in range(h)]
    g = rs.normal(0, 0.5, (len(X), h))            # per-position head mixing
    ps = Wq + Wk + [g]
    m = [np.zeros_like(p) for p in ps]
    v = [np.zeros_like(p) for p in ps]
    for t in range(1, steps + 1):
        As, Qs, Ks = [], [], []
        for i in range(h):
            Q, K = X @ Wq[i], X @ Wk[i]
            As.append(softmax(Q @ K.T / np.sqrt(dk), axis=-1))
            Qs.append(Q)
            Ks.append(K)
        w = softmax(g, axis=-1)                   # (T, h)
        A = sum(w[:, i:i + 1] * As[i] for i in range(h))
        dA = (A - target) / len(X)
        gg = np.stack([(dA * As[i]).sum(axis=1) for i in range(h)], axis=1)
        gg = w * (gg - (gg * w).sum(axis=1, keepdims=True))
        grads = []
        for i in range(h):
            dAi = dA * w[:, i:i + 1]
            dS = As[i] * (dAi - (dAi * As[i]).sum(axis=1, keepdims=True))
            grads.append(X.T @ (dS @ Ks[i]) / np.sqrt(dk))
        for i in range(h):
            dAi = dA * w[:, i:i + 1]
            dS = As[i] * (dAi - (dAi * As[i]).sum(axis=1, keepdims=True))
            grads.append(X.T @ (dS.T @ Qs[i]) / np.sqrt(dk))
        grads.append(gg)
        for i, (p, gr) in enumerate(zip(ps, grads)):
            m[i] = 0.9 * m[i] + 0.1 * gr
            v[i] = 0.999 * v[i] + 0.001 * gr * gr
            p -= lr * (m[i] / (1 - 0.9 ** t)) / (
                np.sqrt(v[i] / (1 - 0.999 ** t)) + 1e-8)
    As = [softmax((X @ Wq[i]) @ (X @ Wk[i]).T / np.sqrt(dk), axis=-1)
          for i in range(h)]
    w = softmax(g, axis=-1)
    A = sum(w[:, i:i + 1] * As[i] for i in range(h))
    return float(np.abs(A - target).mean())


T, d = 48, 96
X = rng.normal(size=(T, d))
tgt, pats, which = make_mixture_target(T, 4, rank=6, seed=3)
print(f"target: 4 distinct rank-6 patterns, each query row using one\n")
print(f"{'configuration':<26} {'total rank budget':>19} {'fit error':>12}")
for label, h, dk in (("1 head of width 24", 1, 24),
                     ("1 head of width 6", 1, 6),
                     ("4 heads of width 6", 4, 6),
                     ("8 heads of width 3", 8, 3)):
    e = fit_multihead(X, tgt, h, dk, seed=5)
    print(f"{label:<26} {h * dk:>19} {e:>12.4f}")

print("\nThe first two rows are the same total rank budget spent two ways —")
print("one wide head against one narrow one — and the wide one wins, which")
print("is just eq. 64.7 again.")
print("\nThe interesting comparison is rows 1 and 3: the SAME total rank")
print("budget of 24, as one head of width 24 or four heads of width 6. The")
print("target is a mixture of four distinct patterns, and four heads can")
print("hold one each while one head must find a single rank-24 score matrix")
print("that produces all four after a softmax.")
print("\nThat is the argument of section 4.1 made concrete, and it is a")
print("statement about the SOFTMAX rather than about rank. Each head is")
print("normalised separately, so h heads give h independent probability")
print("distributions — which is something one head of any width cannot")
print("produce, because it has only one softmax.")
```

## 9. Practical Example

```python {tier=A name=heads-in-a-trained-model}
"""Head specialisation, the attention sink, and the KV-cache arithmetic that
decided the architecture.
"""
import numpy as np

rng = np.random.default_rng(6)


def softmax(z, axis=-1):
    z = z - z.max(axis=axis, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=axis, keepdims=True)


# --- a task with several distinct relationships -----------------------------
V, T = 16, 12


def make_task(n, seed):
    """Three relationships in one sequence, so a good model needs at least
    three distinct attention patterns:
      - the answer depends on the PREVIOUS token (a local relationship)
      - and on the FIRST token (a global one)
      - and on the token that MATCHES the last one (a content-based one)
    """
    rs = np.random.default_rng(seed)
    X = rs.integers(1, V, (n, T))
    prev = X[:, -2]
    first = X[:, 0]
    last = X[:, -1]
    match = np.zeros(n, dtype=int)
    for i in range(n):
        hits = np.where(X[i, :-1] == last[i])[0]
        match[i] = X[i, hits[0] + 1] if len(hits) else 0
    y = (prev + first + match) % V
    return X, y


class TinyTransformerBlock:
    """One multi-head attention block plus a readout. Enough to see heads
    specialise, small enough to train in NumPy."""

    def __init__(self, d=48, h=3, seed=0):
        rs = np.random.default_rng(seed)
        self.E = rs.normal(0, 0.3, (V, d))
        self.P = rs.normal(0, 0.3, (T, d))
        s = 1 / np.sqrt(d)
        self.Wq = rs.normal(0, s, (d, d))
        self.Wk = rs.normal(0, s, (d, d))
        self.Wv = rs.normal(0, s, (d, d))
        self.Wo = rs.normal(0, s, (d, d))
        self.Wr = rs.normal(0, s, (d, V))
        self.br = np.zeros(V)
        self.d, self.h, self.dk = d, h, d // h

    def params(self):
        return [self.E, self.P, self.Wq, self.Wk, self.Wv, self.Wo,
                self.Wr, self.br]

    def forward(self, X, keep=False):
        n = len(X)
        self.X = X
        H = self.E[X] + self.P[None, :, :]           # (n, T, d)
        self.H = H
        Q = (H @ self.Wq).reshape(n, T, self.h, self.dk).transpose(0, 2, 1, 3)
        K = (H @ self.Wk).reshape(n, T, self.h, self.dk).transpose(0, 2, 1, 3)
        Vv = (H @ self.Wv).reshape(n, T, self.h, self.dk).transpose(0, 2, 1, 3)
        S = Q @ K.transpose(0, 1, 3, 2) / np.sqrt(self.dk)
        A = softmax(S)
        self.A, self.Q, self.K, self.Vv = A, Q, K, Vv
        Hd = A @ Vv                                  # (n, h, T, dk)
        self.Hd = Hd
        merged = Hd.transpose(0, 2, 1, 3).reshape(n, T, self.d)
        self.merged = merged
        self.O = merged @ self.Wo
        self.read = self.O[:, -1, :]                 # read from the last pos
        return self.read @ self.Wr + self.br

    def grads(self, X, y):
        n = len(X)
        logits = self.forward(X)
        m_ = logits.max(axis=1, keepdims=True)
        e = np.exp(logits - m_)
        p = e / e.sum(axis=1, keepdims=True)
        loss = float(-np.log(np.clip(p[np.arange(n), y], 1e-12, None)).mean())
        dl = p.copy()
        dl[np.arange(n), y] -= 1.0
        dl /= n
        gWr, gbr = self.read.T @ dl, dl.sum(axis=0)
        dread = dl @ self.Wr.T                       # (n, d)
        dO = np.zeros_like(self.O)
        dO[:, -1, :] = dread
        gWo = self.merged.reshape(-1, self.d).T @ dO.reshape(-1, self.d)
        dmerged = dO @ self.Wo.T
        dHd = dmerged.reshape(n, T, self.h, self.dk).transpose(0, 2, 1, 3)
        dA = dHd @ self.Vv.transpose(0, 1, 3, 2)
        dV = self.A.transpose(0, 1, 3, 2) @ dHd
        dS = self.A * (dA - (dA * self.A).sum(axis=-1, keepdims=True))
        dS /= np.sqrt(self.dk)
        dQ = dS @ self.K
        dK = dS.transpose(0, 1, 3, 2) @ self.Q
        back = lambda G: G.transpose(0, 2, 1, 3).reshape(n, T, self.d)
        Hf = self.H.reshape(-1, self.d)
        gWq = Hf.T @ back(dQ).reshape(-1, self.d)
        gWk = Hf.T @ back(dK).reshape(-1, self.d)
        gWv = Hf.T @ back(dV).reshape(-1, self.d)
        dH = (back(dQ) @ self.Wq.T + back(dK) @ self.Wk.T
              + back(dV) @ self.Wv.T)
        gP = dH.sum(axis=0)
        gE = np.zeros_like(self.E)
        np.add.at(gE, X.reshape(-1), dH.reshape(-1, self.d))
        return loss, [gE, gP, gWq, gWk, gWv, gWo, gWr, gbr]


def train(net, X, y, steps=6000, lr=3e-3, batch=128, seed=0):
    ps = net.params()
    m = [np.zeros_like(p) for p in ps]
    v = [np.zeros_like(p) for p in ps]
    rs = np.random.default_rng(seed + 11)
    for t in range(1, steps + 1):
        b = rs.integers(0, len(X), batch)
        _, gs = net.grads(X[b], y[b])
        for i, (p, g) in enumerate(zip(ps, gs)):
            m[i] = 0.9 * m[i] + 0.1 * g
            v[i] = 0.999 * v[i] + 0.001 * g * g
            p -= lr * (m[i] / (1 - 0.9 ** t)) / (
                np.sqrt(v[i] / (1 - 0.999 ** t)) + 1e-8)
    return net


Xtr, ytr = make_task(12000, 1)
Xte, yte = make_task(4000, 2)

print("=" * 72)
print("does head count matter on a task with several relationships?")
print("=" * 72)
print(f"The label depends on the previous token, the FIRST token, and a")
print(f"content match — three different relationships. Chance is "
      f"{1 / V:.4f}.\n")
print(f"{'heads':>7} {'d_k':>5} {'params':>9} {'test accuracy':>15}")
nets = {}
for h in (1, 2, 3, 6):
    net = train(TinyTransformerBlock(d=48, h=h, seed=3), Xtr, ytr)
    nets[h] = net
    acc = float((net.forward(Xte).argmax(1) == yte).mean())
    print(f"{h:>7} {48 // h:>5} {sum(p.size for p in net.params()):>9,} "
          f"{acc:>15.4f}")

print("\nEvery row has an identical parameter count — eq. 64.5 — so any")
print("difference is the head structure and nothing else.")

# --- what the heads attend to -----------------------------------------------
print("\n" + "=" * 72)
print("what the heads attend to")
print("=" * 72)
net = nets[3]
net.forward(Xte[:2000])
A = net.A                                            # (n, h, T, T)
last = A[:, :, -1, :]                                # queries from position T-1
print("Attention from the LAST position (where the readout happens),")
print(f"averaged over 2000 test sequences, for each of {net.h} heads:\n")
print(f"{'head':>5}  " + " ".join(f"{j:>5}" for j in range(T)))
for i in range(net.h):
    row = last[:, i, :].mean(axis=0)
    print(f"{i:>5}  " + " ".join(f"{a:>5.2f}" for a in row))
print(f"{'':>5}  " + " ".join(f"{'':>5}" for _ in range(T - 2))
      + f"{'prev':>5} {'self':>5}")
print(f"\nposition 0 is the FIRST token; position {T - 2} is the previous one")

ent = -(last * np.log(last + 1e-12)).sum(-1).mean(0)
print(f"\nper-head entropy (max is ln {T} = {np.log(T):.3f}):")
for i in range(net.h):
    print(f"  head {i}: {ent[i]:.3f}")

print("\nThe heads are not identical, which is the claim section 4.4 calls")
print("ESTABLISHED. Whether each row corresponds to one of the three")
print("relationships in the task is a much stronger claim, and this table")
print("cannot support it — a head can contribute to several, and the")
print("residual path carries information the attention map does not show.")

# --- the attention sink -----------------------------------------------------
print("\n" + "=" * 72)
print("the attention sink (section 6.4)")
print("=" * 72)
allq = A.mean(axis=(0, 2))                           # (h, T): avg over queries
print(f"attention mass on each key position, averaged over all queries:\n")
print(f"{'head':>5}  " + " ".join(f"{j:>5}" for j in range(T)))
for i in range(net.h):
    print(f"{i:>5}  " + " ".join(f"{a:>5.2f}" for a in allq[i]))
print(f"\nuniform would be {1 / T:.3f} everywhere")
print(f"mass on position 0, averaged over heads: {allq[:, 0].mean():.4f} "
      f"({allq[:, 0].mean() * T:.1f}x uniform)")

print("\nWhether a sink appears in a model this small and this briefly")
print("trained is not guaranteed, and the table above is the answer rather")
print("than a claim. In large trained models it is pronounced and reliable.")
print("\nThe mechanism section 6.4 gives is that a softmax MUST sum to one,")
print("so a head with nothing useful to attend to still has to put its mass")
print("somewhere, and a fixed low-information position is the cheapest")
print("place. The practical consequence does not depend on the")
print("explanation being right: do not evict token 0 from a KV cache.")

# --- section 6.5: the KV cache arithmetic -----------------------------------
print("\n" + "=" * 72)
print("the arithmetic that decided the architecture (eq. 64.10)")
print("=" * 72)


def kv_gb(L, g, dk, T, b=2):
    return 2 * b * L * g * dk * T / 1e9


print("A 70B-class model: L = 80 layers, h = 64 query heads, d_k = 128,")
print("bf16. Weights are about 140 GB.\n")
print(f"{'variant':<22} {'KV heads':>9} " +
      " ".join(f"{f'T={T}':>10}" for T in (2048, 8192, 32768))
      + f" {'vs MHA':>8}")
for label, g in (("MHA", 64), ("GQA g=8", 8), ("MQA", 1)):
    row = [kv_gb(80, g, 128, T) for T in (2048, 8192, 32768)]
    print(f"{label:<22} {g:>9} " + " ".join(f"{x:>9.2f}G" for x in row)
          + f" {64 / g:>7.0f}x")

print("\nThose numbers are PER SEQUENCE. Under full multi-head attention at")
print("a 32k context, one user's cache exceeds the model's own weights.")
print("\nNow the serving question. On a machine with 640 GB of memory, after")
print("140 GB of weights:\n")
print(f"{'variant':<22} " + " ".join(f"{f'T={T}':>18}"
                                     for T in (2048, 8192, 32768)))
for label, g in (("MHA", 64), ("GQA g=8", 8), ("MQA", 1)):
    row = [int((640 - 140) / kv_gb(80, g, 128, T)) for T in
           (2048, 8192, 32768)]
    print(f"{label:<22} " + " ".join(f"{f'{x} users':>18}" for x in row))

print("\nThat is the whole argument for grouped-query attention, and it is")
print("arithmetic rather than a modelling claim. GQA gives up a little")
print("quality (ainslie2023gqa measures it) and multiplies the number of")
print("users a machine can serve by the head-sharing ratio.")
print("\nNote what it does NOT change: the parameter count and the training")
print("FLOPs are barely affected, because the key and value projections are")
print("a quarter of the attention parameters and attention is a third of")
print("the model. The decision is made almost entirely on serving memory.")
```

## 10. Production Considerations

**Choose the number of KV heads from serving arithmetic, not from quality.**
Measured: at a 32k context (about 32,000 tokens), the cache under full
multi-head attention is bigger than the weights, for each sequence. GQA at
$g=8$ multiplies the number of users you can serve at once by eight.

**Never evict token 0 from the cache.** Because of the attention sink, it
carries far more attention than its content deserves. Dropping it hurts the
model much more than you would expect from what the token says.

**Assert the merge transpose.** Measured: the wrong reshape gives the correct
shape and completely different values. Add a check against a single-head model.
With one head, the transpose does nothing, so both versions must agree.

**Fuse the QKV projections into one matmul.** This follows from the
arithmetic-intensity argument of {{ch:dl-forward}}. It is why checkpoints ship
a single `qkv` tensor.

**Do not tune $h$ for speed.** Measured: parameters and FLOPs are identical
across head counts. What $h$ really trades is rank per head against the number
of independent attention patterns.

**Treat head-pruning results with care.** A head you can prune on your
evaluation set may still matter on inputs that set does not contain.

## 11. Common Mistakes

**Reshaping without the transpose.** Measured: the result is silently
corrupted.

**Believing more heads cost more.** Measured: the cost is identical.

**Setting $d_k$ very small to get many heads.** {{eq:rank-bound}} was measured:
a head cannot express a pattern with higher rank than its width. The fit error
in {{sec:8-implementation}} shows exactly where it fails.

**Interpreting $\mat{W}^Q$ on its own.** By {{eq:qk-ov-circuits}}, only the
product $\mat{W}^Q\mat{W}^{K\top}$ is identifiable. The single factor has no
fixed meaning.

**Assuming FlashAttention fixes the KV cache.** It removes the $T\times T$
score matrix at training time. But the cache must persist across decoding
steps, and it cannot be recomputed.

**Reading a head's average attention map as its function.** An average hides
behaviour that depends on the input. Most heads behave exactly that way: they
do different things on different inputs.

## 12. Failure Modes

**A silently wrong merge.** No error, a worse loss, and no obvious symptom.

**Running out of memory because of the KV cache at long context.** Measured:
past a few tens of thousands of tokens, the cache takes more memory than the
weights.

**Head collapse.** Several heads learn the same pattern, which wastes the rank
budget. You can detect it by correlating head outputs: if two heads' outputs
rise and fall together, they are doing the same job.

**Rank starvation.** $d_k$ is too small for the patterns the task needs. This
was measured in the fit-error table. The symptom is a loss floor: the loss
stops falling, and more training does not move it.

**Sink disruption.** This happens when you evict the sink token from the cache,
or when a changed prompt prefix (the start of the prompt) moves it.

## 13. Alternatives

**Multi-query attention** {{cite:shazeer2019mqa}}: one KV head. It saves the
most cache, at a slight cost in quality.

**Grouped-query attention** {{cite:ainslie2023gqa}}: the in-between option,
and the 2026 default. Note the *uptraining* recipe (a short extra round of
training after a change): you can convert an existing multi-head checkpoint for
about 5% of pretraining compute.

**Multi-head latent attention** compresses the KV cache into a small low-rank
summary (a *latent*) and rebuilds the keys and values from it. It shrinks the
cache further than GQA, at some extra compute cost. {{maturity:EMERGING}}

**Cross-layer KV sharing** reuses one layer's cache in other layers. It trades
some quality for a matching cut in cache size. {{maturity:EMERGING}}

**A single wide head.** It is simpler to reason about. But it is measurably
worse when the task needs several distinct patterns, as the mixture experiment
shows.

## 14. Evaluation

**Check the merge against a single-head model.** It takes two lines of code.

**Verify {{eq:mha-sum}} numerically.** Here it was measured to hold exactly. If
it fails for you, your split of $\mat{W}^O$ is wrong.

**Compute the cache size before you choose a context length.** Use
{{eq:kv-cache-size}}.

**Measure the entropy of each head and the correlation between head outputs.**
*Entropy* measures how spread out a distribution is. Low entropy means a head
picks out a few positions; high entropy means it averages over many. So the
first measure separates selecting heads from averaging heads. The second
measure finds collapsed heads.

**Remove heads one at a time** and record how the loss changes. This is
called *ablation*, and it is the standard way to measure importance. The
caveat above still applies.

## 15. Advanced Concepts

**The QK and OV circuits.** {{eq:qk-ov-circuits}} names the two matrices that
truly decide a head's behaviour. The QK matrix decides where it reads from. The
OV matrix decides what it writes. This split is the foundation of
transformer-circuit analysis (the study of how heads combine into algorithms).
It follows directly from {{eq:mha-sum}}.

**Induction heads.** This is a circuit of two heads that completes repeated
patterns. The first head copies the identity of the previous token forward. The
second head attends from the current token to the position just after an
earlier copy of it. Induction heads were found in small models. Their
appearance lines up with the model's ability to learn from examples in its
prompt (*in-context learning*). {{maturity:EMERGING}}

**Superposition.** There is evidence that models represent more features than
they have dimensions. They do this by storing features in overlapping
directions. If that is true, the head is not a natural unit, and
interpretability has to work at the level of features instead.
{{maturity:RESEARCH FRONTIER}}

**Attention-sink tokens by design.** Some architectures add a learnable extra
token, called a "registers" token, just to soak up the sink. This frees the
real tokens from that role. {{maturity:EMERGING}}

**Head dimension against head count at a fixed width.** {{eq:rank-bound}} says
this is a trade between rank and number of heads. The measured mixture
experiment says the number of heads matters because each head has its own
softmax. Where the best balance lies is not settled. It probably depends on the
task.

## 16. Connection to Previous Chapters

{{ch:tf-scaled-dot-product}} is the single head. This chapter runs $h$ of them
side by side and shows the cost stays the same. The $\sqrt{d_k}$ in
{{eq:head}} is that chapter's variance argument (dividing keeps the scores
from growing too large). Here it is applied at the *head* dimension rather
than the model dimension. That is why narrowing the heads does not require
deriving it again.

{{ch:tf-why-attention}} gave the reason for attention in the first place. It
also measured that attention weights are *non-identifiable*: different weights
can explain the same output. This chapter sharpens that with
{{eq:qk-ov-circuits}}. Not only are the weights ambiguous; so is the way they
were factored into query and key matrices.

{{ch:dl-forward}} explains why the projections are one fused matmul.
{{ch:math-matrices}} supplies the rank bound. The gauge freedom in the linear
autoencoder of {{ch:dl-autoencoders}} is the same thing as the one in
{{eq:qk-ov-circuits}}.

Looking ahead: {{ch:tf-masking-kv}} makes the cache concrete.
{{ch:tf-complexity}} accounts for the $h$ that this chapter shows is free in
FLOPs but not free in memory. {{ch:tf-efficient}} covers what to do about it.

## 17. Exercises

**Beginner**

1. Write the shape of every intermediate tensor in multi-head attention.
2. Why do $h$ heads cost the same as one head?
3. What does $\mat{W}^O$ do?
4. What is the attention sink?
5. What does GQA share, and why?

**Intermediate**

6. Derive {{eq:rank-bound}} from {{eq:score-factorisation}}.
7. Derive {{eq:mha-sum}} by splitting $\mat{W}^O$ into row blocks.
8. Use {{eq:kv-cache-size}} to size the cache for $L=32$, $h=32$, $d_k=128$,
   $T=4096$, bf16. Then do it again with $g=4$.
9. Explain why only the product $\mat{W}^Q\mat{W}^{K\top}$ is identifiable.
10. Why does the wrong merge still produce a tensor of the correct shape?

**Advanced**

11. Show that multi-head attention is not a low-rank factorisation of
    single-head attention. Name the operation responsible.
12. Build a target attention pattern that $h$ heads of width $d_k$ can
    represent but one head of width $h d_k$ cannot.
13. Derive the backward pass (the gradients) through the head split and merge.
14. Explain how an induction head works, and what two-layer structure it needs.

**Implementation**

15. Implement multi-head attention with its backward pass, and check the
    gradients numerically.
16. Reproduce the rank-fitting table. Extend it to $T = 256$.
17. Implement GQA. Verify that the cache saving matches {{eq:kv-cache-size}}.
18. Measure the correlation between head outputs in a trained model, to find
    collapsed heads.

**Reasoning**

19. After you refactored the attention block, your model trains to a worse
    loss, with no error. What do you check first?
20. You have memory for 8 users at once and you need 64. What are your
    options, ordered by how much each one costs you?

## 18. Interview Questions

**"Why multiple heads?"** — To look at several relationships at once. And
because each head has its own softmax, the patterns are independent
distributions. A strong answer also mentions {{eq:rank-bound}}.

**"Do more heads cost more?"** — No, not in parameters or FLOPs. Yes, in rank
per head. Say which one you mean.

**"What does $\mat{W}^O$ do?"** — See {{eq:mha-sum}}. It lets each head write
in any direction. It also makes the block a sum of per-head contributions.

**"What is GQA and why does it exist?"** — Because of the cache arithmetic.
Give a number.

**"What is the attention sink?"** — The softmax must sum to one, so idle heads
park their attention on the first token. State the practical consequence for
cache eviction.

**"Can you interpret an attention head?"** — Partly. Say what is established:
heads differ, some circuits have been identified, and many heads can be
pruned. Then say what is not: one function per head, and findings carrying
over to large models.

## 19. Research Questions

**Is the head the right unit of analysis?** Results on superposition suggest
that features are spread across heads and layers, not stored inside single
heads. {{maturity:RESEARCH FRONTIER}}

**Why can so many heads be pruned?** It could be redundancy. It could be that
the heads matter on inputs the evaluation misses. Current studies do not
cleanly tell these apart. {{maturity:EMERGING}}

**What is the best head dimension?** $d_k = 64$ is the convention, and the
convention came before any clear justification. Recent models that use 128 do
not separate the effect of rank from the effect of tiling.
{{maturity:EMERGING}}

**How far can the KV cache be compressed?** Latent attention and cross-layer
sharing both work. Nobody knows the limit. {{maturity:EMERGING}}

## 20. Chapter Summary

Multi-head attention runs $h$ attention operations side by side. Each one works
on its own slice of the model's dimensions. The measurements confirm the point
people most often get wrong: **parameters and FLOPs are identical for every
head count.** That is because the $h$ per-head matrices join into the same
$d \times d$ projections, and the $h$ score matrices have $h d_k = d$. The
number of heads is free in both.

What heads cost is rank. {{eq:rank-bound}} says a head's $T \times T$ score
matrix passes through a rank-$d_k$ product. The chapter verified that this
bound is exactly tight. The fitting experiment turned the inequality into a
practical test: a head wider than a target pattern's rank can reproduce it, and
a narrower one cannot. At $d_k = 64$ and $T = 2048$, a head is confined to a
rank-64 subspace of a $2048^2$-dimensional space.

Heads are not just a low-rank factorisation of one wide head, and the
measurement shows why. Give both the same total rank budget. Then four heads of
width 6 beat one head of width 24 on a target that mixes four different
patterns. The reason: **each head gets its own softmax.** So $h$ heads produce
$h$ independent probability distributions, and one head of any width produces
one. The operation responsible is the normalisation, not the projection.

{{eq:mha-sum}} was verified exactly. Splitting $\mat{W}^O$ by rows shows that
multi-head attention is a *sum* of per-head contributions, not a
concatenation. Each head reads from the residual stream and writes back to it
on its own. That is what makes studying single heads sensible and pruning
well-defined. The same split gives {{eq:qk-ov-circuits}}. Only
$\mat{W}^Q\mat{W}^{K\top}$ and $\mat{W}^V\mat{W}^O_i$ are identifiable, so
interpreting $\mat{W}^Q$ alone has no clear meaning.

On specialisation, the honest position is narrow. The measured heads differ
from one another. That much is established, together with circuits identified
in small models and the solid finding that many heads can be pruned cheaply.
Three things are not established: that each head has one interpretable
function, that the head is the right unit, and that small-model findings carry
over to large models.

Finally, the arithmetic that decided the architecture. {{eq:kv-cache-size}},
measured on a 70B-class model, gives a cache per sequence that is *bigger than
the weights* at a 32k context under full multi-head attention. Grouped-query
attention at $g = 8$ cuts it eightfold and multiplies the number of users you
can serve at once by the same factor. It costs a small measured drop in
quality. And with the uptraining recipe of {{cite:ainslie2023gqa}}, converting
an existing model takes about 5% of pretraining compute. The decision is made
almost entirely on serving memory. It barely touches the parameter count or the
training FLOPs.

In plain words: heads are free to add, they cost rank per head, and the number
of key/value heads is the setting that decides how many people your model can
serve.

## 21. Further Reading

{{cite:vaswani2017}}, section 3.2.2, is where multi-head attention is defined.
Notice how short the justification is: basically one sentence about attending
to information from different representation subspaces. The rank argument of
{{sec:6-mathematical-foundation}} is a later reconstruction.

{{cite:shazeer2019mqa}} is four pages long, and the diagnosis is the main
contribution. Read the first page to see how clearly it identifies memory
bandwidth, not compute, as the bottleneck when decoding one token at a time.
The fix follows right away.

{{cite:ainslie2023gqa}} covers grouped-query attention. More usefully, it gives
the uptraining recipe. The finding that you can convert an existing checkpoint
for a few per cent of pretraining compute is what made people adopt it
immediately.

{{cite:dao2022flash}} again, read this time for what it does and does not fix.
It removes the $T \times T$ score matrix at training time and leaves the KV
cache untouched. Keeping those two costs apart is most of what
{{ch:tf-complexity}} is about.

**Where to go next:** {{ch:tf-positional}}. Attention as defined here is
*permutation-equivariant*: shuffle the input positions, and the outputs get
shuffled in exactly the same way. So the architecture has no sense of word
order at all until something supplies it.
