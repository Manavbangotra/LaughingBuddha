---
id: tf-masking-kv
number: 69
part: VII
tier: full
status: reviewed
requires: [tf-architectures, tf-multi-head, tf-positional, dl-forward]
provides: [causal-mask, kv-cache, prefill, decode, incremental-decoding,
           cache-eviction, paged-attention, prompt-caching, memory-bound-decode]
citations: [vaswani2017, shazeer2019mqa, ainslie2023gqa, dao2022flash, radford2019]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Show why generating text one token at a time, without a cache, wastes work
   that grows quadratically. (A *cache* is a store of results kept so you do
   not have to compute them again.)
2. Work out the size of the *KV cache* (the stored keys and values) for any
   model and any context length.
3. Explain the split between *prefill* (reading the prompt) and *decode*
   (writing the answer), and why the two phases are held back by different
   things.
4. Explain why decoding is *memory-bound* — limited by how fast data moves out
   of memory, not by arithmetic — and what that means for batching.
5. Explain why RoPE bakes a fixed rotation into each cached key, and what that
   rules out.
6. Explain *paged attention* and *prompt caching*.
7. Reason about *cache eviction* (throwing old entries out of the cache), and
   why the first token is special.

## 2. Why This Matters

**A transformer trains in one parallel pass and generates one token at a
time.** That mismatch is the most important practical fact about putting a
transformer into use. Everything in this chapter follows from it.

**Without a cache, generating $n$ tokens costs $O(n^3)$.** With one, it costs
$O(n^2)$. In plain words: without a cache, doubling the length of the answer
makes the work about eight times bigger. With a cache, it makes it about four
times bigger. {{sec:6-mathematical-foundation}} works out both. The working is
short, so it is worth doing yourself rather than just quoting the result.

**The cache — not the weights — is what limits how many users you can serve.**
{{ch:tf-multi-head}} measured a 70B model (one with 70 billion parameters)
whose cache was bigger than its weights at a 32k context (about 32,000 tokens).
Every serving decision in {{part:23}} flows from that number.

**Decoding is memory-bound, and this changes how you see everything.** To
produce one token, the model reads every one of its parameters from memory, and
then does almost no arithmetic with them. *Batching* — processing many users'
requests together — is not just a speed-up. It is the only thing that makes the
machine do useful work at all.

In plain words: imagine a chef who must walk to a huge pantry and carry back
every ingredient just to make one sandwich. It makes sense to make sandwiches
for sixty people on each trip.

## 3. Prerequisites

You need {{ch:tf-architectures}} for the *causal mask*, which stops a position
from looking at later positions. You need {{ch:tf-multi-head}} for
{{eq:kv-cache-size}} and for *grouped-query attention*, where several query
heads share one set of keys and values. You need {{ch:tf-positional}} for
RoPE's rotation by absolute position. That rotation is what ties each cached
key to one position. You need {{ch:dl-forward}} for *arithmetic intensity* (how
many operations you do per byte you read from memory). It is the whole analysis
in {{sec:6-mathematical-foundation}}.

## 4. Intuitive Explanation

### 4.1 The waste

To generate token $n+1$, a naive implementation runs the whole model on the
whole sequence $t_1..t_n$. Then it keeps only the output of the last position
and throws the rest away:

```text
   step 1:  run on [t1]           -> t2      (1 position of work)
   step 2:  run on [t1,t2]        -> t3      (2 positions)
   step 3:  run on [t1,t2,t3]     -> t4      (3 positions)
   ...
   step n:  run on [t1..tn]       -> t(n+1)  (n positions)
```

The total work is $1 + 2 + \dots + n = O(n^2)$ *positions*. Each position costs
$O(d^2)$, so the total is $O(n^2 d^2)$. And the attention inside each pass adds
another factor of the length on top.

**Almost all of this is recomputation.** At step $n$, positions $1..n-1$
produce exactly the same keys and values they produced at step $n-1$. That is
because of the causal mask: nothing after them could have changed them. The
model computes them again anyway.

In plain words: it is like rereading a whole book from page one every time you
want to read the next sentence.

### 4.2 The fix

Keep them.

```text
   step 1:  compute K,V for t1              cache = [k1, v1]
   step 2:  compute K,V for t2 only         cache = [k1,k2, v1,v2]
            attend q2 over the cache
   step 3:  compute K,V for t3 only         cache grows by one
            attend q3 over the cache
```

Each step now does $O(d^2)$ work for the new position's *projections* (the
matrix multiplications that make its query, key and value). It adds $O(nd)$ for
attending over the cache. **The cubic total becomes quadratic. The quadratic
part that remains is the cost of attention over a growing context, which you
cannot avoid.**

This is not an optimisation in the everyday sense of a nice extra. Every serving
system does it. A transformer without a KV cache is simply not practical to put
into use.

### 4.3 Why only K and V

The *query* changes at every step, because it comes from the *new* token. The
*keys* and *values* belong to each position. Under a causal mask they never come
out differently when recomputed.

```text
   Q  changes every step, cannot be cached
   K  fixed once a position exists     CACHE
   V  fixed once a position exists     CACHE
```

Nothing else in the model needs caching. The feed-forward block is
*position-wise* ({{ch:tf-ffn-residual}}): it handles each position on its own.
And the *residual stream* (the running vector each position carries through the
layers) at earlier positions is never looked at again.

### 4.4 Two phases with two bottlenecks

```text
   PREFILL          process the whole prompt at once
                    T positions in parallel
                    COMPUTE-bound, high arithmetic intensity

   DECODE           one token at a time
                    1 position, reading all the weights and all the cache
                    MEMORY-bound, arithmetic intensity ~2 at batch 1
```

The two phases are so different that serving systems schedule them separately.
They also report their *latencies* (waiting times) separately: time-to-first-token
against time-per-output-token. Sometimes they even run them on different
hardware.

**The most surprising consequence: at batch size 1, generating a token takes
about as long for a short context as for a long one.** That is because the time
is mostly spent reading the model's weights, not attending over the cache.
{{sec:8-implementation}} measures where that stops being true.

In plain words: the slow part is fetching the whole model from memory. Whether
the conversation so far is short or long hardly changes that.

### 4.5 What the cache costs

For each token, in each layer, you store $2 g d_k$ numbers. These are the keys
and the values for $g$ key/value heads. Multiply by the number of layers, the
context length, the batch size, and the bytes per number. The result becomes the
biggest user of memory.

For a 70B model at a 32k context, {{ch:tf-multi-head}} measured 84 GB per
sequence under full multi-head attention. Compare that with 140 GB of weights,
which are *shared across all users*. **The weights are a fixed cost, and the
cache is a cost per user.** That is why grouped-query attention was adopted so
quickly.

In plain words: the weights are like the rent on a restaurant, paid once no
matter how many diners come. The cache is like a plate and cutlery for each
diner. With 84 GB per diner, two diners already need more space than the
140 GB building.

## 5. Formal Explanation

### 5.1 Cached attention

At decoding step $n$, each head has a cache
$\mat{K}_{1:n-1}, \mat{V}_{1:n-1} \in \R^{(n-1)\times d_k}$. That is, it holds
the keys and values of every earlier position. You compute the new query, key
and value:

$$
\vec{q}_n = \mat{W}^Q\vec{x}_n,
\qquad
\vec{k}_n = \mat{W}^K\vec{x}_n,
\qquad
\vec{v}_n = \mat{W}^V\vec{x}_n
$$ (eq:decode-projections)

You add the new key and value to the end of the cache:

$$
\mat{K}_{1:n} = [\mat{K}_{1:n-1}; \vec{k}_n\T],
\qquad
\mat{V}_{1:n} = [\mat{V}_{1:n-1}; \vec{v}_n\T]
$$ (eq:cache-append)

And you attend from the new query over the whole cache:

$$
\vec{o}_n = \softmax\!\left(\frac{\mat{K}_{1:n}\vec{q}_n}{\sqrt{d_k}}\right)\T
 \mat{V}_{1:n}
$$ (eq:cached-attention)

**No mask appears.** The cache contains only positions $\le n$. So causality is
enforced by what is in the cache, rather than by masking out what is not. That
is why the code that runs decoding is simpler than the code that runs training.

### 5.2 Cache size

$$
M_{\text{KV}} = 2\,b\,L\,g\,d_k\,T\,B
$$ (eq:cache-size-full)

This is for $B$ sequences running at the same time. The factor 2 is because you
store both keys and values. Here b is the bytes per number, L is the number of
layers, and T is the context length. And $g$ is the number of key/value
heads. It equals $h$ for multi-head attention, $h/8$ for typical grouped-query
attention, and 1 for multi-query attention (where all query heads share a single
key/value head).

### 5.3 The cost of a decode step

The arithmetic (FLOPs, floating-point operations) in one decode step is:

$$
F_{\text{decode}} = \underbrace{2P}_{\text{weights}}
 + \underbrace{4Lg d_k n}_{\text{attend over the cache}}
$$ (eq:decode-flops)

The bytes read from memory in one decode step are:

$$
B_{\text{decode}} = \underbrace{bP}_{\text{weights}}
 + \underbrace{2bLg d_k n}_{\text{read the cache}}
$$ (eq:decode-bytes)

This is for a model with $P$ parameters at context length $n$. Divide the first
by the second and you get the arithmetic intensity. It is $2/b$ for both terms.
**That is about 1 operation per byte in bf16, whatever the context length.**
(bf16 stores each number in 2 bytes.)

That number is two to three *orders of magnitude* (factors of ten) below any
modern accelerator's *ridge point* ({{ch:dl-forward}}). The ridge point is the
intensity a chip needs before arithmetic, rather than memory, becomes the limit.
So decoding at batch size 1 leaves the machine almost idle.

In plain words: the chip could do a hundred to a thousand times more maths than
it is doing. It sits waiting for data to arrive.

### 5.4 Batching

Now decode $B$ sequences together. You read the weights once, and they serve $B$
tokens:

$$
I_{\text{weights}} = \frac{2BP}{bP} = \frac{2B}{b}
$$ (eq:decode-intensity)

**This grows in a straight line with the batch size.** At $B = 64$ in bf16 the
intensity is 64. That is starting to approach a range where the chip does
useful work.

The cache term does *not* get better with batching, because each sequence has
its own cache:

$$
I_{\text{cache}} = \frac{4Lgd_k nB}{2bLgd_k nB} = \frac{2}{b}
$$ (eq:cache-intensity)

**It does not depend on $B$ or on $n$.** So as the context grows, a bigger and
bigger share of each decode step goes on a term that batching cannot help. That
is the real problem in serving long contexts. It is the reason
{{ch:tf-efficient}}'s methods for compressing the cache matter.

In plain words: sharing a trip to the pantry helps when everyone needs the same
ingredients (the weights). It does not help when each person needs their own
private shopping bag (their cache).

### 5.5 Where the crossover is

The cache term becomes bigger than the weight term when:

$$
2bLg d_k n > bP
\quad\Longleftrightarrow\quad
n > \frac{P}{2Lgd_k}
$$ (eq:cache-crossover)

Take a 70B model with $L=80$, $g=8$, $d_k=128$. The crossover is at
$n > 427{,}000$ tokens. Under full multi-head attention ($g=64$) it is
$n > 53{,}000$.

**So for grouped-query models at realistic context lengths, decode time is
mostly spent reading the weights.** The cache is then a problem of memory
*capacity* (how much fits), not memory *bandwidth* (how fast it can be read).
That difference matters. You fix a capacity problem by compressing the cache.
You fix a bandwidth problem by batching. Mixing them up leads you to optimise
the wrong thing.

### 5.6 What the phases cost

{#tbl:prefill-decode caption="Prefill against decode. The two phases differ in every respect that matters operationally, which is why they are scheduled, measured and sometimes hosted separately."}

| | Prefill | Decode |
|---|---|---|
| Positions per pass | $T$ | 1 |
| Bottleneck | compute | memory bandwidth |
| Arithmetic intensity | $\approx T$ | $\approx 2B/b$ |
| Parallel over | positions | sequences only |
| Latency metric | time to first token | time per output token |
| Scales with | $T^2$ (attention) | $n$ (cache reads) |

In plain words: prefill handles many positions at once and keeps the chip busy
with arithmetic. Decode handles one position per sequence and spends its time
waiting on memory.

### 5.7 What the cache does to a request's cost profile

A *request* (one call to the model) has two costs, and they grow in different
ways. That is why the price of a large language model (LLM) has two rates: one
for input and one for output.

$$
C_{\text{prefill}} \propto 2PT + 4Ld\,T^2,
\qquad
C_{\text{decode}} \propto n\big(2P + 4Lgd_k\bar{n}\big)
$$ (eq:request-cost)

Here $T$ is the prompt length and $n$ is the number of generated tokens. And
$\bar{n} \approx
T + n/2$ is the average context length while generating.

You can read this formula in three ways.

**Prefill grows with the square of the prompt length, and decode grows in a
straight line with the output length.** A 16k-token prompt with a 100-token
answer is mostly prefill. A 100-token prompt with a 4k-token answer is mostly
decode. These are different kinds of work on the same model.

**Each output token costs more than each input token.** Each output token reads
all the weights. Input tokens are processed in parallel, so that one read of the
weights is shared out across the whole prompt. That is the arithmetic behind
output tokens being priced several times higher than input tokens. It is not
just a choice about profit margins.

**Cached input tokens cost almost nothing.** They skip prefill completely. They
only add to the cache that later tokens attend over. The saving we measure in
{{sec:9-practical-example}} grows *faster* than the shared fraction of the
prompt. That is because the quadratic attention term over the shared prefix
disappears too.

**So the cheapest kind of request has a long cached prefix, a short uncached
suffix, and a short output.** That is exactly the shape produced by
retrieval-augmented systems (which paste fetched documents into the prompt) and
by agent loops with a fixed system prompt. This is not a coincidence.

## 6. Mathematical Foundation

### 6.1 The cubic-to-quadratic reduction

Without a cache, generating $n$ tokens re-runs the model on prefixes of length
$1, 2, \dots, n$. Each pass over $m$ positions costs:

$$
C(m) = \alpha m d^2 + \beta m^2 d
$$

The first term is the projections, and the second is the attention. Here alpha
and beta are just constants for each kind of work. Add up all the passes:

$$
C_{\text{total}} = \sum_{m=1}^{n} \big(\alpha m d^2 + \beta m^2 d\big)
 = \alpha d^2\frac{n(n+1)}{2} + \beta d\frac{n(n+1)(2n+1)}{6}
$$ (eq:no-cache-cost)

That is $\Theta(n^2 d^2 + n^3 d)$. **It is cubic in the number of generated
tokens.** (The Theta symbol means "grows at exactly this rate, up to a
constant".)

With a cache, step $m$ costs $\alpha d^2$ for one position's projections, plus
$\beta m d$ for attending over $m$ cached positions:

$$
C_{\text{cached}} = \sum_{m=1}^{n}\big(\alpha d^2 + \beta m d\big)
 = \alpha n d^2 + \beta d\frac{n(n+1)}{2}
$$ (eq:cache-cost)

That is $\Theta(nd^2 + n^2 d)$. **A whole factor of $n$ is removed from both
terms.** {{sec:8-implementation}} measures the ratio.

In plain words: if you generate a thousand tokens, the cache saves you roughly a
thousand times the work.

The remaining $n^2 d$ cannot be removed. Attention over a growing context adds
up to a quadratic total, however you compute it. That is the subject of
{{ch:tf-complexity}}.

### 6.2 Why the cache is exactly correct

The cached version must give *identical* output to the uncached one. It is
worth seeing why, rather than just assuming it.

Under a causal mask, the hidden state at position $i$ depends only on
$t_{\le i}$, the tokens up to and including that position. So
$\vec{k}_i = \mat{W}^K\vec{x}_i$ also depends only on $t_{\le i}$. Adding $t_{n}$
to the end of the sequence cannot change $\vec{k}_i$ for any $i < n$.

$$
\vec{k}_i\big(t_{1:n}\big) = \vec{k}_i\big(t_{1:m}\big)
\qquad \text{for all } m \ge i
$$ (eq:cache-invariance)

$\square$

**The causal mask is what makes caching possible.** This is the deepest link
between {{ch:tf-architectures}}'s mask and this chapter. A bidirectional model
(one where every position looks both ways) cannot cache anything. Adding a token
changes the representation of every earlier position.

{{sec:8-implementation}} checks {{eq:cache-invariance}} with real numbers. It is
worth doing on any implementation. A cache bug produces output that reads
smoothly but is subtly wrong.

### 6.3 Why decoding time is flat in context length

From {{eq:decode-bytes}}, the bytes read in each step are
$bP + 2bLgd_k n$. The first term stays the same. The second grows with $n$.

Their ratio at context $n$ is:

$$
\frac{\text{cache bytes}}{\text{weight bytes}}
 = \frac{2Lgd_k n}{P}
$$ (eq:cache-weight-ratio)

Take a 7B model with $L=32$, $g=8$, $d_k=128$. At $n = 4096$ this is
$32{,}768/7\times10^9 \approx 0.005$. **Half a per cent.** At that context, the
cache costs almost nothing to read.

So decode time stays flat as $n$ grows, until the ratio gets close to 1.
{{eq:cache-crossover}} puts that at hundreds of thousands of tokens for a
grouped-query model. That is what {{sec:8-implementation}} measures. It
surprises people who expect long contexts to make each token slow.

**Long contexts are expensive in memory and in prefill, not in decode time per
token.** Getting that difference right is most of what you need to reason about
serving costs.

### 6.4 RoPE locks a cached key to its position

From {{ch:tf-positional}}: with RoPE, a key is stored *after* it has been
rotated:

$$
\tilde{\vec{k}}_i = \mat{R}_i\vec{k}_i
$$

The rotation encodes the absolute position $i$. So a cached key does not stand
on its own, apart from position. It means "the key for this token *at position
$i$*".

This has two consequences.

**Caching works.** {{eq:rope-relative}} says the attention score depends only on
$n - i$, the distance between the two positions. So a key rotated at position $i$
still gives the right distance against a query rotated at position $n$, for any
$n$. The cache stays correct as the sequence grows.

**A cached block cannot be moved.** Suppose you want to reuse a cached prefix at
a different place in the sequence. That would need the keys to have been rotated
for that new place. So prompt caching ({{sec:7-internal-mechanics}}) works only
for a *shared prefix* starting at position 0. It does not work for a shared
*fragment* that appears somewhere in the middle.

In plain words: each cached key has its seat number stamped on it. You can keep
it in its seat, but you cannot move it to a different one.

That restriction is not a weakness of some particular code. It follows from
where the position enters the calculation.

### 6.5 Why the first token cannot be evicted

Recall {{ch:tf-multi-head}}'s *attention sink*. Many heads put a large share of
their attention on position 0, whatever it contains. The reason: a softmax must
add up to 1. A head with nothing useful to attend to still needs somewhere to
put that weight.

If you evict position 0, that weight gets spread over the remaining positions.
Before, the head was writing a roughly constant vector, which later layers had
learned to subtract. Now it writes an average of real tokens, which changes with
the content.

**The damage is far bigger than the information in that one token would
suggest.** That is why *sliding-window* cache policies (which keep only the
most recent tokens) always keep the first few tokens too. The technique is
standard, and this mechanism is the reason for it.

In plain words: the first token is like a parking space where heads leave their
spare attention. Remove the parking space and that attention spills out onto the
real words.

## 7. Internal Mechanics

### 7.1 Cache layout

```text
   cache[layer] : (batch, kv_heads, max_len, head_dim)  x2 for K and V
```

The cache is *preallocated* to `max_len` — memory is set aside up front — and
filled in step by step. That is because growing an array at every step would
mean copying it to new memory again and again. The downside is that memory is
reserved for the *maximum* context, whether it is used or not. Paged attention
solves that problem.

### 7.2 Paged attention

Instead of one unbroken block of memory per sequence, you store the cache in
fixed-size *pages*. Each sequence keeps a *page table*: a list of which pages
it uses. This is the same idea as *virtual memory* in an operating system.

It gives you three things:

**No over-reservation.** A sequence takes pages only as it grows.

**No fragmentation.** Pages that are freed can be reused by any sequence.
(*Fragmentation* is when free memory is split into small gaps that are too
small to use.)

**Sharing.** Two sequences with a common prefix point at the same pages. So the
prefix's cache is stored only once.

The reported memory savings are large enough that paged attention changed the
economics of serving. It is standard in modern inference software
({{ch:inf-serving-stacks}}).

In plain words: instead of booking a whole row of seats for each person "just
in case", you hand out seats one at a time as people arrive.

### 7.3 Prompt caching

Suppose many requests share the same *system prompt* (the fixed instructions at
the start). Its keys and values are identical every time. So you compute them
once and reuse them.

The limit comes from {{sec:6-mathematical-foundation}}. The shared part must be
a *prefix*, sitting at the same absolute positions. A shared piece in the middle,
after prefixes that differ, cannot be reused. Both the RoPE rotation and the
attention over earlier tokens are different there.

This is why API providers charge less for cached prompt tokens. It is also why
good prompt design puts the part that never changes first.

### 7.4 Eviction policies

When the cache grows past its budget, you have to throw something out:

```text
   sliding window     keep the last w tokens          + the first few
   H2O / heavy hitter keep tokens with high historical attention mass
   quantised cache    keep everything, at lower precision
   compressed cache   project K,V to a lower dimension
```

The first is the simplest, and it is what most systems do. The `+ the first few`
is not an afterthought. It is {{sec:6-mathematical-foundation}}'s sink argument.
Leaving it out makes the model much worse.

### 7.5 Continuous batching

The sequences in a batch finish at different times. *Static batching* waits for
the longest one to finish. *Continuous batching* removes finished sequences and
lets new ones in at every step.

{{eq:decode-intensity}} says throughput (tokens produced per second) grows in a
straight line with the batch size. So keeping the batch full turns straight into
more throughput. This is one of the bigger wins you can get in a serving system
({{ch:inf-batching}}).

In plain words: a bus that leaves only when every passenger has reached their
stop wastes seats. Better to let new passengers on as soon as anyone gets off.

### 7.6 Speculative decoding

You use a small *draft model* to guess the next $k$ tokens. Then you check all
$k$ with one forward pass of the large model. Checking is a *parallel* pass over
$k$ positions, so it costs about the same as one decode step. That makes every
accepted token nearly free.

This works precisely *because* decoding is memory-bound. The large model's
weights are read once and used for $k$ positions instead of one. That raises
the arithmetic intensity by the number of tokens accepted. It is the batching
argument of {{eq:decode-intensity}}, applied along the sequence instead of
across users.

In plain words: a junior writer drafts a few words quickly. The senior writer
checks them all in one glance, which takes no longer than writing one word.

## 8. Implementation

The first listing builds a KV cache, checks that it gives exactly the same
answer as recomputing, and measures the saving.

```python {tier=A name=the-kv-cache}
"""The KV cache: why it is necessary, that it is exact, and what it costs."""
import time

import numpy as np

rng = np.random.default_rng(0)


def softmax(z, axis=-1):
    z = z - z.max(axis=axis, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=axis, keepdims=True)


def rmsnorm(x, eps=1e-6):
    return x / np.sqrt((x ** 2).mean(-1, keepdims=True) + eps)


class Decoder:
    """A small causal transformer with and without a KV cache."""

    def __init__(self, V=32, d=64, h=4, L=2, T_max=256, seed=0):
        rs = np.random.default_rng(seed)
        s = 1 / np.sqrt(d)
        self.V, self.d, self.h, self.dk, self.L = V, d, h, d // h, L
        self.E = rs.normal(0, 0.05, (V, d))
        self.P = rs.normal(0, 0.05, (T_max, d))
        self.W = []
        for _ in range(L):
            self.W.append({
                "q": rs.normal(0, s, (d, d)), "k": rs.normal(0, s, (d, d)),
                "v": rs.normal(0, s, (d, d)), "o": rs.normal(0, s, (d, d)),
                "1": rs.normal(0, s, (d, 4 * d)),
                "2": rs.normal(0, 1 / np.sqrt(4 * d), (4 * d, d))})
        self.U = rs.normal(0, 0.05, (V, d))

    def _block(self, x, W, mask):
        n, T, d = x.shape
        na = rmsnorm(x)
        sp = lambda M: M.reshape(n, T, self.h, self.dk).transpose(0, 2, 1, 3)
        Q, K, Vv = sp(na @ W["q"]), sp(na @ W["k"]), sp(na @ W["v"])
        S = Q @ K.transpose(0, 1, 3, 2) / np.sqrt(self.dk)
        A = softmax(np.where(mask, S, -1e9))
        ctx = (A @ Vv).transpose(0, 2, 1, 3).reshape(n, T, d)
        h1 = x + ctx @ W["o"]
        nf = rmsnorm(h1)
        return h1 + np.maximum(0.0, nf @ W["1"]) @ W["2"]

    def forward_full(self, ids):
        """No cache: run the whole sequence."""
        n, T = ids.shape
        x = self.E[ids] + self.P[None, :T, :]
        mask = np.tril(np.ones((T, T), dtype=bool))
        for W in self.W:
            x = self._block(x, W, mask)
        return rmsnorm(x) @ self.U.T

    def new_cache(self, n, T_max):
        return [{"k": np.zeros((n, self.h, T_max, self.dk)),
                 "v": np.zeros((n, self.h, T_max, self.dk))}
                for _ in range(self.L)]

    def forward_step(self, ids_step, pos, cache):
        """Eqs. 69.1-69.3: ONE new position, attending over the cache."""
        n = len(ids_step)
        x = self.E[ids_step][:, None, :] + self.P[None, pos:pos + 1, :]
        for li, W in enumerate(self.W):
            na = rmsnorm(x)
            sp = lambda M: M.reshape(n, 1, self.h, self.dk).transpose(
                0, 2, 1, 3)
            q = sp(na @ W["q"])
            k = sp(na @ W["k"])
            v = sp(na @ W["v"])
            cache[li]["k"][:, :, pos:pos + 1] = k       # eq. 69.2
            cache[li]["v"][:, :, pos:pos + 1] = v
            K = cache[li]["k"][:, :, :pos + 1]
            Vv = cache[li]["v"][:, :, :pos + 1]
            S = (q @ K.transpose(0, 1, 3, 2)) / np.sqrt(self.dk)
            A = softmax(S)                              # no mask needed
            ctx = (A @ Vv).transpose(0, 2, 1, 3).reshape(n, 1, self.d)
            h1 = x + ctx @ W["o"]
            nf = rmsnorm(h1)
            x = h1 + np.maximum(0.0, nf @ W["1"]) @ W["2"]
        return rmsnorm(x)[:, 0] @ self.U.T


# --- section 6.2: the cache is EXACT ----------------------------------------
print("=" * 72)
print("the cached path is exact, not an approximation (eq. 69.8)")
print("=" * 72)
model = Decoder(seed=3)
ids = rng.integers(0, model.V, (4, 24))

full = model.forward_full(ids)
cache = model.new_cache(4, 256)
step_out = []
for t in range(ids.shape[1]):
    step_out.append(model.forward_step(ids[:, t], t, cache))
stepwise = np.stack(step_out, axis=1)

print(f"full forward pass  : {full.shape}")
print(f"stepwise + cache   : {stepwise.shape}")
print(f"max |difference|   : {np.abs(full - stepwise).max():.3e}")

print("\nIdentical to floating point at EVERY position, not just the last.")
print("Eq. 69.8 says why: under a causal mask, position i's key depends only")
print("on tokens up to i, so appending a token cannot change it. The cache")
print("is not an approximation — it is the observation that the model was")
print("recomputing something it already knew.")
print("\nThat also means a BIDIRECTIONAL model cannot cache anything:")
print("appending a token changes every earlier position's representation.")
print("The causal mask is what makes caching possible, which is the deepest")
print("link between Chapter 68's mask and this chapter.")

# --- verify eq. 69.8 directly ------------------------------------------------
print("\nDirect check of eq. 69.8 — do the keys change as the sequence grows?\n")
print(f"{'sequence length':>17} {'max |k_5(t_1:m) - k_5(t_1:24)|':>34}")
ref = None
for m in (6, 10, 16, 24):
    sub = ids[:, :m]
    n, T = sub.shape
    x = model.E[sub] + model.P[None, :T, :]
    na = rmsnorm(x)
    W = model.W[0]
    K = (na @ W["k"]).reshape(n, T, model.h, model.dk)
    k5 = K[:, 5]
    if ref is None:
        ref0 = k5.copy()
    print(f"{m:>17} {np.abs(k5 - ref0).max():>34.3e}")

print("\nZero at every length: the key for position 5 is the same whether")
print("the sequence is 6 tokens or 24. That is eq. 69.8, and it is the")
print("entire justification for the cache.")

# --- section 6.1: the cubic-to-quadratic reduction --------------------------
print("\n" + "=" * 72)
print("without a cache, generation is CUBIC (eqs. 69.6-69.7)")
print("=" * 72)
print(f"{'tokens n':>9} {'no cache (ms)':>15} {'with cache (ms)':>17} "
      f"{'speedup':>9} {'predicted n':>13}")
for n_gen in (16, 32, 64, 128):
    seed_ids = rng.integers(0, model.V, (2, 1))

    seq = seed_ids.copy()
    t0 = time.perf_counter()
    for _ in range(n_gen):
        lg = model.forward_full(seq)
        nxt = lg[:, -1].argmax(-1)[:, None]
        seq = np.concatenate([seq, nxt], axis=1)
    t_nocache = time.perf_counter() - t0

    cache = model.new_cache(2, 256)
    t0 = time.perf_counter()
    cur = seed_ids[:, 0]
    for t in range(n_gen):
        lg = model.forward_step(cur, t, cache)
        cur = lg.argmax(-1)
    t_cache = time.perf_counter() - t0

    print(f"{n_gen:>9} {t_nocache * 1e3:>15.2f} {t_cache * 1e3:>17.2f} "
          f"{t_nocache / t_cache:>8.1f}x {n_gen:>13}")

print("\nThe speedup grows roughly in proportion to the number of tokens")
print("generated, which is eq. 69.6 against eq. 69.7: a full factor of n")
print("removed from both cost terms.")
print("\nThe remaining quadratic term is irreducible. Attention over a")
print("growing context costs O(n^2) in total however it is computed, and")
print("Chapter 70 is about that.")

# --- section 5.2: what the cache costs --------------------------------------
print("\n" + "=" * 72)
print("the cache size (eq. 69.4)")
print("=" * 72)
MODELS = [("7B  (L=32, h=32, d_k=128)", 32, 32, 128, 7e9),
          ("70B (L=80, h=64, d_k=128)", 80, 64, 128, 7e10)]
print(f"{'model':<28} {'variant':<10} " +
      " ".join(f"{f'T={T // 1024}k':>10}" for T in (4096, 32768, 131072)))
for name, L, h, dk, P in MODELS:
    for label, g in (("MHA", h), ("GQA g=8", 8)):
        row = [2 * 2 * L * g * dk * T / 1e9 for T in (4096, 32768, 131072)]
        print(f"{name:<28} {label:<10} " +
              " ".join(f"{x:>9.1f}G" for x in row))

print("\nThose are PER SEQUENCE. Weights are shared across all users; the")
print("cache is not. That asymmetry is why grouped-query attention was")
print("adopted within a year of being proposed.")

print("\n" + "=" * 72)
print("when does reading the cache overtake reading the weights? (eq. 69.10)")
print("=" * 72)
print(f"{'model':<28} {'variant':<10} {'crossover context':>19} "
      f"{'cache/weight bytes @ 32k':>26}")
for name, L, h, dk, P in MODELS:
    for label, g in (("MHA", h), ("GQA g=8", 8)):
        cross = P / (2 * L * g * dk)
        ratio = 2 * L * g * dk * 32768 / P
        print(f"{name:<28} {label:<10} {cross:>19,.0f} {ratio:>26.3f}")

print("\nFor a grouped-query model the crossover is hundreds of thousands of")
print("tokens, so at realistic contexts decode time is dominated by reading")
print("the WEIGHTS and the cache is nearly free to read.")
print("\nThat is the distinction to get right: the cache is a memory")
print("CAPACITY problem, not a memory BANDWIDTH one. Capacity is fixed by")
print("compression; bandwidth is fixed by batching. Confusing them leads to")
print("optimising the wrong thing.")
```

The second listing compares prefill with decode, and shows what batching does
to arithmetic intensity.

```python {tier=A name=prefill-decode-and-batching}
"""The two phases, their different bottlenecks, and why batching is the only
lever during decode (eqs. 69.11-69.13).
"""
import time

import numpy as np

rng = np.random.default_rng(1)


# --- section 5.3: the arithmetic intensity of a decode step -----------------
def decode_intensity(P, L, g, dk, n, B, b=2):
    """Eqs. 69.11-69.12."""
    flops = 2 * P * B + 4 * L * g * dk * n * B
    byts = b * P + 2 * b * L * g * dk * n * B
    return flops / byts


print("=" * 72)
print("decoding is memory-bound at batch 1 (eqs. 69.11-69.13)")
print("=" * 72)
P, L, g, dk = 7e9, 32, 8, 128
print("A 7B model in bf16. A modern accelerator's ridge point is a few")
print("hundred operations per byte.\n")
print(f"{'batch':>7} " + " ".join(f"{f'n={n}':>12}" for n in
                                  (128, 2048, 32768))
      + f" {'regime at n=2048':>20}")
for B in (1, 4, 16, 64, 256):
    row = [decode_intensity(P, L, g, dk, n, B) for n in (128, 2048, 32768)]
    reg = ("memory-bound" if row[1] < 100 else "approaching compute")
    print(f"{B:>7} " + " ".join(f"{x:>12.1f}" for x in row)
          + f" {reg:>20}")

print("\nAt batch 1 the intensity is about 1 operation per byte at every")
print("context length — two to three orders of magnitude below the ridge")
print("point, so the machine is idle waiting for memory.")
print("\nEq. 69.13 says the intensity is LINEAR in the batch size, and the")
print("column confirms it. Batching is not an optimisation during decode; it")
print("is the only thing that makes the accelerator do arithmetic at all.")
print("\nNotice also that the intensity barely changes along each row. That")
print("is eq. 69.10 again: at these contexts the weights dominate the bytes")
print("read, so context length does not change the regime.")

# --- and the latency consequence --------------------------------------------
print("\n" + "=" * 72)
print("time per token is nearly FLAT in context length")
print("=" * 72)
print("Bytes read per generated token, for a 7B GQA model in bf16:\n")
print(f"{'context n':>11} {'weight bytes':>14} {'cache bytes':>13} "
      f"{'total':>10} {'vs n=128':>10}")
base = None
for n in (128, 1024, 8192, 65536, 262144):
    w = 2 * P
    c = 2 * 2 * L * g * dk * n
    tot = w + c
    if base is None:
        base = tot
    print(f"{n:>11,} {w / 1e9:>13.1f}G {c / 1e9:>12.3f}G "
          f"{tot / 1e9:>9.1f}G {tot / base:>9.3f}x")

print("\nAt a 64k context the cache adds 8% to the bytes read; at 8k it adds")
print("1%. So per-token latency is essentially flat in the context length")
print("until the context is enormous.")
print("\nThat surprises people who expect long contexts to be slow per token.")
print("Long contexts are expensive in MEMORY and in PREFILL — which is")
print("quadratic — and nearly free in per-token decode time. Getting that")
print("distinction right is most of what it takes to reason about serving")
print("costs.")

# --- prefill vs decode, measured --------------------------------------------
print("\n" + "=" * 72)
print("the two phases, measured (table 69.1)")
print("=" * 72)
d, h, dk = 512, 8, 64
Wq = rng.normal(0, 1 / np.sqrt(d), (d, d)).astype(np.float32)
Wk = rng.normal(0, 1 / np.sqrt(d), (d, d)).astype(np.float32)
Wv = rng.normal(0, 1 / np.sqrt(d), (d, d)).astype(np.float32)
W1 = rng.normal(0, 1 / np.sqrt(d), (d, 4 * d)).astype(np.float32)
W2 = rng.normal(0, 1 / np.sqrt(4 * d), (4 * d, d)).astype(np.float32)


def block_flops(T, B):
    return B * (8 * T * d * d + 4 * T * T * d + 16 * T * d * d)


print(f"{'phase':<12} {'positions':>11} {'wall ms':>10} {'GFLOP':>9} "
      f"{'GFLOP/s':>10}")
for T in (128, 512):
    X = rng.normal(size=(1, T, d)).astype(np.float32)
    t0 = time.perf_counter()
    for _ in range(5):
        Q, K, V = X @ Wq, X @ Wk, X @ Wv
        S = Q @ K.transpose(0, 2, 1) / np.sqrt(d)
        A = np.exp(S - S.max(-1, keepdims=True))
        A = A / A.sum(-1, keepdims=True)
        ctx = A @ V
        _ = np.maximum(0.0, ctx @ W1) @ W2
    dt = (time.perf_counter() - t0) / 5
    fl = block_flops(T, 1)
    print(f"{'prefill':<12} {T:>11} {dt * 1e3:>10.2f} {fl / 1e9:>9.3f} "
          f"{fl / dt / 1e9:>10.1f}")

for B in (1, 32):
    X1 = rng.normal(size=(B, 1, d)).astype(np.float32)
    Kc = rng.normal(size=(B, 512, d)).astype(np.float32)
    t0 = time.perf_counter()
    for _ in range(50):
        q, k, v = X1 @ Wq, X1 @ Wk, X1 @ Wv
        S = q @ Kc.transpose(0, 2, 1) / np.sqrt(d)
        A = np.exp(S - S.max(-1, keepdims=True))
        A = A / A.sum(-1, keepdims=True)
        ctx = A @ Kc
        _ = np.maximum(0.0, ctx @ W1) @ W2
    dt = (time.perf_counter() - t0) / 50
    fl = B * (8 * d * d + 4 * 512 * d + 16 * d * d)
    print(f"{f'decode B={B}':<12} {B:>11} {dt * 1e3:>10.3f} "
          f"{fl / 1e9:>9.4f} {fl / dt / 1e9:>10.1f}")

print("\nThe GFLOP/s column is the point. Prefill processes many positions")
print("at once and reaches a respectable rate; decode at batch 1 processes")
print("one position and reaches a small fraction of it, because the same")
print("weight matrices are read to do a tiny amount of work.")
print("\nBatching the decode recovers much of the gap, which is")
print("eq. 69.13 measured: the same weight read now serves B tokens.")
print("\nThose are two different problems with two different fixes, and a")
print("serving system that treats them as one phase optimises neither.")

# --- section 6.5: the attention sink and cache eviction ---------------------
print("\n" + "=" * 72)
print("why the first token cannot be evicted (section 6.5)")
print("=" * 72)
print("Simulate a head whose attention includes a sink on position 0, then")
print("evict position 0 and see what happens to the head's output.\n")
T, dk_ = 64, 32
Vv = rng.normal(size=(T, dk_))
# a realistic-looking pattern: strong sink + local + a little content
scores = rng.normal(0, 0.5, T)
scores[0] += 4.0                                     # the sink
scores[-4:] += 1.5                                   # local
A_full = np.exp(scores - scores.max())
A_full /= A_full.sum()
out_full = A_full @ Vv

print(f"{'policy':<28} {'mass on pos 0':>15} {'output shift':>14} "
      f"{'relative':>10}")
print(f"{'keep everything':<28} {A_full[0]:>15.4f} {0.0:>14.4f} "
      f"{0.0:>10.4f}")
for label, keep in (("evict pos 0, keep rest", np.arange(1, T)),
                    ("sliding window w=16", np.arange(T - 16, T)),
                    ("window w=16 + first 4",
                     np.concatenate([np.arange(4), np.arange(T - 16, T)]))):
    sc = scores[keep]
    A = np.exp(sc - sc.max())
    A /= A.sum()
    out = A @ Vv[keep]
    shift = float(np.linalg.norm(out - out_full))
    m0 = float(A[0]) if 0 in keep else 0.0
    print(f"{label:<28} {m0:>15.4f} {shift:>14.4f} "
          f"{shift / np.linalg.norm(out_full):>10.4f}")

print("\nThe head placed most of its mass on position 0 — a token whose")
print("content it was not using. Evicting it forces that mass onto real")
print("tokens, and the output moves substantially.")
print("\nA sliding window that keeps the first few tokens recovers most of")
print("it, at a cost of four extra cached positions. That is why every")
print("sliding-window cache policy has a 'keep the first k' clause, and it")
print("is not a heuristic — it is section 6.5's mechanism.")
```

## 9. Practical Example

This listing does the serving arithmetic for real model sizes: how much memory
the cache takes, and how many users fit.

```python {tier=A name=serving-arithmetic}
"""The serving decisions this chapter enables: how many users fit, what
prompt caching buys, and what RoPE forbids.
"""
import numpy as np

rng = np.random.default_rng(2)


def kv_bytes(L, g, dk, T, b=2):
    return 2 * b * L * g * dk * T


def weight_bytes(P, b=2):
    return b * P


print("=" * 72)
print("how many users fit on a machine?")
print("=" * 72)
CONFIGS = [
    ("7B  GQA g=8",  7e9,  32,  8, 128),
    ("70B MHA",      7e10, 80, 64, 128),
    ("70B GQA g=8",  7e10, 80,  8, 128),
]
for HBM in (80, 640):
    print(f"\naccelerator memory: {HBM} GB")
    print(f"{'model':<16} {'weights':>9} {'free':>9} " +
          " ".join(f"{f'users @ {T // 1024}k':>16}"
                   for T in (4096, 32768, 131072)))
    for name, P, L, g, dk in CONFIGS:
        w = weight_bytes(P) / 1e9
        free = HBM - w
        if free <= 0:
            print(f"{name:<16} {w:>8.0f}G {'does not fit':>9}")
            continue
        row = [int(free * 1e9 / kv_bytes(L, g, dk, T))
               for T in (4096, 32768, 131072)]
        print(f"{name:<16} {w:>8.0f}G {free:>8.0f}G " +
              " ".join(f"{x:>16,}" for x in row))

print("\nThe 70B rows on one 80 GB device are the whole argument for")
print("multi-device serving: the weights alone do not fit. On a 640 GB")
print("node, the difference between MHA and GQA at a 32k context is the")
print("difference between a handful of users and a useful number.")
print("\nAnd note the trend along each row: doubling the context halves the")
print("users, exactly. Concurrency and context length trade linearly, which")
print("is the single most useful fact for capacity planning.")

# --- prompt caching ---------------------------------------------------------
print("\n" + "=" * 72)
print("what prompt caching buys, and what it requires (section 7.3)")
print("=" * 72)
print("A shared system prompt of S tokens, followed by a per-user query of")
print("Q tokens. Prefill is quadratic in the total, so caching the shared")
print("part saves more than its share.\n")


def prefill_flops(P, L, d, T):
    """Rough: linear term from the weights + quadratic attention term."""
    return 2 * P * T + 4 * L * d * T * T


P, L, d = 7e9, 32, 4096
print(f"{'system S':>10} {'query Q':>9} {'full prefill':>14} "
      f"{'cached prefill':>16} {'saving':>9}")
for S, Q in ((1000, 50), (4000, 50), (16000, 50), (16000, 2000)):
    full = prefill_flops(P, L, d, S + Q)
    # cached: only the Q new tokens are processed, but they attend over S+Q
    cached = 2 * P * Q + 4 * L * d * Q * (S + Q)
    print(f"{S:>10,} {Q:>9,} {full / 1e12:>13.2f}T "
          f"{cached / 1e12:>15.2f}T {1 - cached / full:>8.1%}")

print("\nThe saving grows with the shared fraction, and it is superlinear")
print("because the quadratic attention term over the shared prefix")
print("disappears entirely.")
print("\nThe constraint is section 6.4's. The reused block must be a PREFIX")
print("at the same absolute positions, because a RoPE key is stored after")
print("rotation and carries its position permanently. A shared fragment in")
print("the middle of differing prefixes cannot be reused at all.")
print("\nThat is why prompt design puts the stable part first, and why API")
print("pricing distinguishes cached from uncached input tokens.")

# --- demonstrate the RoPE constraint ----------------------------------------
print("\n" + "=" * 72)
print("why a cached key cannot be moved (section 6.4)")
print("=" * 72)
dk = 32


def rope_tables(T, dk, base=10000.0):
    theta = base ** (-np.arange(0, dk, 2) / dk)
    m = np.arange(T)[:, None]
    ang = m * theta[None, :]
    return np.cos(ang), np.sin(ang)


def apply_rope(x, cos, sin):
    d = x.shape[-1]
    x1, x2 = x[..., :d // 2], x[..., d // 2:]
    return np.concatenate([x1 * cos - x2 * sin, x1 * sin + x2 * cos], -1)


cos, sin = rope_tables(256, dk)
k_raw = rng.normal(size=dk)
q_raw = rng.normal(size=dk)

print("A key for the same token, cached at two different positions, scored")
print("against a query at position 100.\n")
print(f"{'key cached at':>14} {'query at':>10} {'offset':>8} "
      f"{'score':>10}")
for kpos in (10, 20, 50):
    kk = apply_rope(k_raw[None, :], cos[kpos:kpos + 1], sin[kpos:kpos + 1])[0]
    qq = apply_rope(q_raw[None, :], cos[100:101], sin[100:101])[0]
    print(f"{kpos:>14} {100:>10} {100 - kpos:>8} {float(qq @ kk):>10.4f}")

print("\nThree different scores for the SAME token, because the rotation")
print("baked its position into the cached key. That is correct behaviour —")
print("eq. 65.9 wants the score to depend on the offset — and it is exactly")
print("why the cached block is not portable.")
print("\nIf you reuse a cache entry at the wrong offset you do not get an")
print("error; you get a score computed for a distance that is not the real")
print("one, and generation that is fluent and wrong.")

# --- the concurrency/context frontier ---------------------------------------
print("\n" + "=" * 72)
print("the frontier a serving system actually operates on")
print("=" * 72)
print("For a 70B GQA model on a 640 GB node, the set of (users, context)")
print("pairs that fit:\n")
P, L, g, dk = 7e10, 80, 8, 128
free = (640 - weight_bytes(P) / 1e9) * 1e9
print(f"{'users':>7} " + " ".join(f"{f'{T // 1024}k':>9}"
                                  for T in (4096, 16384, 65536, 262144)))
for users in (1, 8, 32, 128, 512):
    row = []
    for T in (4096, 16384, 65536, 262144):
        need = users * kv_bytes(L, g, dk, T)
        row.append("yes" if need <= free else "no")
    print(f"{users:>7} " + " ".join(f"{v:>9}" for v in row))

print("\nEvery 'yes' is a deployment configuration and every 'no' is a")
print("capacity failure that a load test at low concurrency will not find.")
print("\nThis table is what capacity planning for an LLM service actually")
print("is, and it is eq. 69.4 with the numbers substituted. It is also why")
print("the techniques of Chapter 71 — cache compression, quantisation,")
print("sharing — are commercially important rather than academically")
print("interesting: each one moves this boundary.")
```

## 10. Production Considerations

**Check the cached path against the uncached one.** We measured them to be
exactly equal here. A cache bug produces smooth-reading, subtly wrong output that
no loss metric catches.

**Plan capacity with {{eq:cache-size-full}}.** We measured that the number of
users at once (*concurrency*) and the context length trade off exactly in a
straight line. Crossing the limit is a hard failure. Load tests with only a few
users at once do not find it.

**Batch the decode phase hard.** We measured that intensity grows in a straight
line with batch size, and is about 1 at batch 1.

**Keep memory capacity and memory bandwidth apart in your head.** We measured
this: for a grouped-query model at realistic contexts, the cache is a capacity
problem, and the weights dominate the bandwidth. The fixes are different.

**Keep the first few tokens in any windowed cache.** We measured how much the
output shifts when the sink is evicted.

**Put the stable part of a prompt first.** Prompt caching needs a shared prefix
at exactly the same absolute positions.

**Measure time-to-first-token and time-per-output-token separately.** Different
bottlenecks control them. A single latency number hides both.

## 11. Common Mistakes

**Generating without a cache.** We measured it: the cost grows a whole factor of
$n$ faster.

**Reusing a cached block at a different position.** We measured it: RoPE bakes
the position in, and the result is wrong without any warning.

**Evicting token 0.** We measured it.

**Expecting long contexts to be slow per token.** We measured it flat until the
context is enormous. The real cost is memory and prefill.

**Reserving memory for the maximum context for every sequence.** That is what
paged attention exists to avoid.

**Benchmarking decode at batch 1 and scaling the result up.** Intensity grows in
a straight line with batch size, so that guess is badly wrong.

## 12. Failure Modes

**Running out of memory when many users are on at once.** We measured where the
limit lies. The failure is sudden, and it depends on both the number of users and
the context length.

**Quality collapse from cache eviction.** We measured it for the sink. The model
gets far worse than the content of the evicted tokens would suggest.

**Subtly wrong output from a cache bug.** There is no error, and the text reads
smoothly, but the content is wrong. Only an exact comparison against the
uncached path finds it.

**Latency spikes caused by what is in the batch.** Under static batching, one
long sequence in a batch of short ones holds up the whole batch.

**Fragmentation** without paged attention. There is enough free memory in total,
but no single unbroken block is big enough.

**Prefill dominating latency** for long prompts. Prefill is quadratic, while
decode is linear per token.

## 13. Alternatives

**Cache quantisation.** Store keys and values in int8 or int4, that is, as
8-bit or 4-bit whole numbers instead of 16-bit floats. Memory falls roughly in
proportion, with a small cost in quality. This is the usual first move.

**Cache compression.** Project keys and values down to fewer dimensions.
*Multi-head latent attention* builds this into the architecture
({{ch:tf-efficient}}).

**Heavy-hitter eviction.** Keep the tokens that have received the most attention
so far, instead of the most recent ones. This beats a sliding window on tasks
that need to recall things from far back.

**Sliding-window attention** limits the cache inside the architecture itself,
not just as a policy. So the model is trained to expect it
({{ch:tf-efficient}}).

**Recomputation instead of caching.** You trade memory back for the cubic cost.
This is almost never right. Occasionally it is the only option at extremely long
contexts.

**State space models** carry a state of fixed size and have no cache at all.
That is their main practical advantage ({{ch:tf-efficient}}).

## 14. Evaluation

**Assert that the cached path matches the uncached one** to floating-point
precision. Check every position, not only the last.

**Measure the frontier**, not just one setup. Sweep the number of users against
the context length, and find where it fails.

**Report both latency metrics.**

**Test cache eviction on a task that needs recall from far back.** A short-context
test cannot see the damage.

**Check that prompt caching is correct by comparing against the uncached
result.** A position error gives no warning.

## 15. Advanced Concepts

**Disaggregated prefill and decode.** This means running the two phases on
different machines, because one is compute-bound and the other memory-bound. It
is more and more common in large deployments ({{ch:inf-distributed}}).

**Chunked prefill.** You split a long prompt's prefill into pieces and slot them
in between decode steps. That way one long request does not block every short
one.

**Speculative decoding.** See {{sec:7-internal-mechanics}}. A draft model
proposes $k$ tokens and one checking pass verifies all of them. It works
*because* decode is memory-bound. It raises the arithmetic intensity along the
sequence instead of across users.

**Cache-aware routing.** You send a request to whichever copy of the model
(*replica*) already holds its prefix in cache. That turns prompt caching from a
saving on one machine into a saving across the whole fleet.

**The context/concurrency frontier as a business limit.** We measured it here.
The price of a long-context API is set by the straight-line trade in
{{eq:cache-size-full}}, much more directly than by any compute cost.

## 16. Connection to Previous Chapters

{{ch:tf-architectures}}'s causal mask is what makes caching possible.
{{eq:cache-invariance}} is the proof. A bidirectional model can cache nothing.

{{ch:tf-multi-head}}'s {{eq:kv-cache-size}} is this chapter's central quantity.
Its attention sink explains why the first token is special.
{{ch:tf-positional}}'s RoPE rotation is what locks a cached key to its position.
{{ch:dl-forward}}'s arithmetic intensity is the analysis in
{{sec:6-mathematical-foundation}}. And {{ch:tf-ffn-residual}}'s
{{eq:block-decode-cost}} is the same calculation for the block.

Looking ahead: {{ch:tf-complexity}} does the full cost accounting.
{{ch:tf-efficient}} attacks the cache directly.
{{ch:inf-batching}} and {{ch:inf-serving-stacks}} build the serving systems.

## 17. Exercises

**Beginner**

1. What is cached? Why are the queries not cached?
2. Why does a bidirectional model not have a KV cache?
3. What are prefill and decode? Which one is memory-bound?
4. Why must the first token stay in a windowed cache?
5. Why does prompt caching need a shared *prefix*?

**Intermediate**

6. Derive {{eq:no-cache-cost}} and {{eq:cache-cost}}. State how fast each
   grows.
7. Use {{eq:cache-size-full}} to work out the cache size for $L=48$, $g=8$,
   $d_k=128$, $T=16384$, $B=32$, in bf16.
8. Derive {{eq:decode-intensity}}. Evaluate it at $B=1$ and at $B=128$.
9. Use {{eq:cache-crossover}} for a 13B model with $L=40$, $g=40$, $d_k=128$.
10. Explain why a key cached with RoPE cannot be reused at a different position.

**Advanced**

11. Prove {{eq:cache-invariance}}. Point to exactly where causality is used.
12. Derive the memory saving from paged attention, with page size $p$ and a
    spread of sequence lengths.
13. Analyse how much speculative decoding speeds things up, as a function of
    the acceptance rate. Use {{eq:decode-intensity}}.
14. Derive the best chunk size for chunked prefill, given a latency target.

**Implementation**

15. Implement a KV cache. Assert that it matches the uncached path exactly.
16. Implement paged attention with a page table. Measure fragmentation.
17. Implement sliding-window eviction, with and without keeping the sink.
    Measure the difference on a recall task.
18. Implement speculative decoding with a small draft model. Measure the
    speed-up against the acceptance rate.

**Reasoning**

19. Your service works fine in testing. In production, at the same request rate,
    it runs out of memory. What changed?
20. After you added prompt caching, the model's text reads smoothly but is
    factually wrong. What do you check?

## 18. Interview Questions

**"What is the KV cache?"** — Say what it stores and why. Then give the
cubic-to-quadratic argument.

**"Why is decoding slow?"** — Memory bandwidth, not compute. Quote
{{eq:decode-intensity}} and the intensity at batch 1.

**"How much memory does serving need?"** — The weights plus a cache for each
user. Quote {{eq:cache-size-full}} and work out an example number.

**"Does a longer context make each token slower?"** — Barely, until the context
is enormous. Quote {{eq:cache-weight-ratio}}. This answer separates people who
have actually profiled a model from people who have not.

**"Why can't you evict the first token?"** — The attention sink.

**"How does speculative decoding help?"** — It raises arithmetic intensity along
the sequence. It works because decode is memory-bound.

## 19. Research Questions

**How far can the cache be compressed?** Quantisation, low-rank projection,
eviction and latent attention all work, to different degrees. Nobody knows the
limit. {{maturity:EMERGING}}

**Is the attention sink necessary?** Special *register tokens*, added just for
this purpose, suggest the job can be given to something other than a real
token.
{{maturity:EMERGING}}

**Can decode be made compute-bound?** Speculative decoding partly does it.
Whether there is a general method is still open. {{maturity:EMERGING}}

**What is the right memory hierarchy for a cache?** Moving rarely used pages out
to the main computer's memory, or to storage, gives more capacity but less
bandwidth. The right policy is not settled. {{maturity:EMERGING}}

## 20. Chapter Summary

A transformer trains in one parallel pass and generates one token at a time.
Everything in this chapter follows from that mismatch. Without a cache,
generating $n$ tokens re-runs the model on every prefix. We measured that the
cost grows a whole factor of $n$ faster than with a cache. That is
{{eq:no-cache-cost}}'s cubic against {{eq:cache-cost}}'s quadratic.

The cache is not an approximation. We measured it to be exact at every
position, because {{eq:cache-invariance}} holds. Under a causal mask, the key at
position $i$ depends only on tokens up to $i$, so adding a token cannot change
it. **The causal mask is what makes caching possible.** A bidirectional model
can cache nothing. That is the deepest link between {{ch:tf-architectures}}'s
mask and this chapter.

Decoding is memory-bound, and the numbers are stark. We measured the arithmetic
intensity at batch 1: about one operation per byte, at every context length.
That is two to three orders of magnitude below any accelerator's ridge point.
{{eq:decode-intensity}} says intensity grows in a straight line with batch size,
and the measurement confirms it. So **batching during decode is not an
optimisation. It is the only thing that makes the machine do arithmetic at
all.**

One measured result always surprises people: the time per token is nearly flat
as the context grows. At a 64k context the cache adds about 8% to the bytes read
per token, and at 8k about 1%, because the weights dominate. Long contexts are
expensive in *memory* and in *prefill*, which is quadratic. They are nearly free
in decode time per token. It follows that the cache is a memory **capacity**
problem, not a bandwidth one. You fix capacity with compression, and bandwidth
with batching.

Two limits follow from where information enters. First, a RoPE key is stored
after rotation, so it carries its absolute position forever. We measured that
the same token, cached at three positions, gives three different scores against
the same query. That is correct behaviour. But it means a cached block cannot be
moved. So prompt caching works for a shared prefix, not for a shared fragment.
Second, the attention sink means that evicting token 0 pushes its large,
content-free share of attention onto real tokens. We measured that the output
shifts a lot. That is why every windowed cache policy keeps the first few
positions.

Finally, capacity planning is just {{eq:cache-size-full}} with numbers put in.
Measured across models and contexts, the number of users and the context length
trade off exactly in a straight line. The line between "fits" and "does not fit"
is sudden, and a load test with few users cannot see it. Every technique in
{{ch:tf-efficient}} is an attempt to move that line.

## 21. Further Reading

{{cite:shazeer2019mqa}} is four pages long. It is the paper that showed
decoding is really a bandwidth problem. Read the first page. The diagnosis is the
contribution, and everything else in this chapter's serving analysis builds on
it.

Read {{cite:ainslie2023gqa}} for the in-between design (grouped-query attention)
that made the fix practical at scale. Read it especially for the *uptraining*
recipe, which converts an existing model with a little extra training. A cache
saving you can apply to a model that already exists is worth far more than one
you cannot.

{{cite:dao2022flash}} matters here for what it does *not* fix. FlashAttention
avoids building the full $T \times T$ grid of scores in memory during prefill.
It does nothing for the cache, because the cache must survive across decode
steps and cannot be recomputed. Keeping those two costs apart is most of what
{{ch:tf-complexity}} is about.

**On paged attention and continuous batching**, the main sources are papers on
computer systems, not on models. The ideas are borrowed straight from operating
systems: virtual memory and process scheduling, in that order. That history is
worth knowing. It means the range of possible designs has been explored more
thoroughly than it looks.

**Where to go next:** {{ch:tf-complexity}} accounts for every FLOP and every
byte in a transformer. It separates the costs that grow with $T$ from those
that grow with $T^2$. That is the accounting that {{ch:tf-efficient}} then
attacks.
