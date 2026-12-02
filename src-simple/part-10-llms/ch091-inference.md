---
id: llm-inference
number: 91
part: X
tier: full
status: draft
requires: [llm-anatomy, llm-decoding, tf-masking-kv, tf-complexity, tf-multi-head,
           tf-positional, dl-forward]
provides: [serving-phases, decode-phase, prefill-decode-asymmetry, cache-memory-growth,
           time-to-first-token, inter-token-latency, batching-tradeoff,
           context-limit-behaviour, arithmetic-intensity-serving, throughput-latency-frontier]
citations: [vaswani2017, shazeer2019mqa, ainslie2023gqa, dao2022flash,
            touvron2023llama, brown2020, liu2023lost, hoffmann2022chinchilla]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Tell *prefill* from *decode*. Prefill is the step where the model reads your
   prompt. Decode is the step where it writes the answer, one token at a time.
   You will be able to say which one is limited by compute (how fast the chip
   can do arithmetic) and which is limited by memory (how fast it can read data).
2. Work out why output tokens are priced several times higher than input tokens.
3. Compute how much *KV-cache* memory a model needs for a given model, context
   and batch. Then find the limit this puts on how many users you can serve at
   once (the *concurrency limit*).
4. Explain why batching (serving many users together) helps decode enormously
   and prefill barely.
5. Explain *time-to-first-token* and *inter-token latency* using the two phases,
   and say what changes each one.
6. Describe what happens at the context limit, and why every option is bad.
7. Read a serving configuration and predict how its throughput and latency will
   behave.

## 2. Why This Matters

**This chapter explains your bill.** Every provider charges more for output
tokens than for input tokens. Usually it is three to five times more. That ratio
is not a business choice about profit. It is arithmetic, and you will derive it
here in half a page. Once you understand it, you can predict your costs instead
of being surprised by them.

**It explains your latency, which is two numbers rather than one.** *Latency*
means waiting time. *Time-to-first-token* is how long you wait before the first
word appears. *Inter-token latency* is the gap between one word and the next.
These two have different causes. They respond to different fixes. And improving
one often makes the other worse. A team trying to improve "latency" as a single
number is chasing a number that does not exist.

**And it explains why the number of users a server can hold is limited by
memory, not by compute.** The *KV cache* is a store of saved working that the
model keeps for each request (you met it in an earlier chapter). It grows with
every token the model generates, separately for every request. At long context
and realistic batch sizes it becomes bigger than the model's weights. That — not
FLOPs (the count of arithmetic operations) — is what caps how many users a
server can hold.

**{{ch:tf-masking-kv}} and {{ch:tf-complexity}} derived all of this
architecturally.** That is, they worked it out from how the transformer is
built. This chapter spends those results, and that is the point. The transformer
part of the book earned these results, and this is where they buy something
useful.

## 3. Prerequisites

You need {{ch:tf-masking-kv}} for the KV cache and why it exists. This chapter
assumes you know that derivation. You need {{ch:tf-complexity}} for the cost of
$2N$ operations per token, the memory terms, and the *roofline* (a chart that
shows whether a job is limited by compute or by memory). {{ch:llm-anatomy}}
shows that generating text repeats the forward pass over and over.
{{ch:llm-decoding}} covers the sampling loop that drives that repetition.
{{ch:tf-multi-head}} explains grouped-query attention. {{ch:tf-positional}}
explains what limits context length. {{ch:dl-forward}} explains arithmetic
intensity.

## 4. Intuitive Explanation

Generating a response is really two different computations that share one name.

**Prefill.** You send a 2,000-token prompt. The model processes all 2,000
positions at once. It can do this because every token of the prompt is already
known, so no token has to wait for another. This is one big matrix
multiplication per layer. That is the hardware's favourite operation, and it
keeps the accelerator (the GPU or similar chip) fully busy.

**Decode.** Now the model generates token 2,001. To do that it needs the
attention keys and values for all 2,000 earlier positions. It worked these out
during prefill and *cached* them — saved them for reuse. Recomputing them at
every step would be a huge, quadratic waste of effort. So decode processes
exactly **one** position. But to do that, it still has to read all of the
model's weights and the whole cache.

> NOTE: That asymmetry is the whole chapter. Prefill does $T$ positions' work in
> one pass and is limited by arithmetic. Decode does one position's work per pass
> and is limited by how fast the hardware can *read* — the weights and the cache
> both have to come off memory, and almost no arithmetic is done with them.
>
> In plain words: prefill is like a chef cooking 2,000 meals from one trip to
> the pantry. Decode is like walking to the pantry, fetching everything, and
> cooking just one meal — then doing the whole trip again for the next.

**Why output tokens cost more.** Prefill reads the model's weights once and uses
them on 2,000 positions. Decode reads the same weights once per *token*. A
200-token response reads the whole model 200 times. That is the entire reason
for the price difference. It comes from arithmetic, not from company policy.

**Why batching changes everything for decode and little for prefill.** Decode
reads 14 GB of weights just to produce one token for one user. That is extremely
wasteful. Now serve 32 users at once. You read the same 14 GB *once* and produce
32 tokens. The cost of reading the weights is *amortised* — shared out — across
the batch. So throughput (tokens produced per second) rises almost in step with
the batch size, until some other limit kicks in. Prefill was already keeping the
hardware fully busy, so batching adds little there.

**And the cache is what stops you.** Each request's cache grows as its
conversation grows. Thirty-two users at 8,000 tokens each can easily need more
memory for the cache than for the model itself. **Concurrency is a memory
question**, and the memory in question is not the weights. (*Concurrency* means
how many users you serve at the same time.)

**The mental model:** prefill is a matrix multiply, and decode is a memory scan
dressed up to look like one. Where this picture breaks down: at very long
contexts, prefill's quadratic attention cost comes back and starts to matter
({{ch:tf-complexity}}). Then the clean story splits into two regimes.

## 5. Formal Explanation

### 5.1 The two phases

Take a prompt of $T$ tokens that generates $n$ output tokens, with a model of
$N$ parameters. The compute cost of each phase is:

$$
C_{\text{prefill}} = \underbrace{2NT}_{\text{parameters}}
 + \underbrace{4LT^2 d}_{\text{attention}}
$$ (eq:prefill-flops)

$$
C_{\text{decode}} = n\Big(\underbrace{2N}_{\text{parameters}}
 + \underbrace{4Lg\,d_k\,\bar{n}}_{\text{attention over the cache}}\Big)
$$ (eq:decode-flops)

Here $g$ is the number of KV heads, and $\bar{n}\approx T + n/2$ is the average
cache length during decode. (On average the cache holds the prompt plus about
half of the answer.)

**Prefill is quadratic in the prompt; decode is linear in the output.** In plain
words: double the prompt and prefill's attention cost goes up about four times.
Double the answer and decode's cost only doubles. Each half dominates in a
different situation. This is {{ch:tf-complexity}}'s {{eq:request-flops}},
restated for serving.

### 5.2 The bytes, which are what actually matter

Now count bytes read from memory instead of arithmetic. Here b is the number
of bytes per number stored:

$$
B_{\text{prefill}} \approx bN, \qquad B_{\text{decode}} \approx n\,bN
$$ (eq:phase-bytes)

**Prefill reads the weights once in total; decode reads them once per token.**
That single line is the whole price difference.

*Arithmetic intensity* is the number of FLOPs you do for each byte you read
({{ch:dl-forward}}). It follows directly:

$$
I_{\text{prefill}} \approx \frac{2NT}{bN} = \frac{2T}{b},
\qquad
I_{\text{decode}} \approx \frac{2NB}{bN} = \frac{2B}{b}
$$ (eq:arithmetic-intensity-phases)

This holds for batch size $B$. Take $b = 2$ bytes. Then prefill with
$T = 2000$ gives an intensity of 2,000. Decode at $B=1$ gives **1**. Modern
accelerators have *ridge points* around 200–400 FLOPs/byte. The ridge point is
the intensity a chip needs to keep its arithmetic units busy. Below it, the chip
is waiting on memory. Above it, the chip is limited by compute.

$\square$

**Decode at batch 1 is two to three orders of magnitude below the ridge.** That
means 100 to 1,000 times too little arithmetic per byte. So the accelerator sits
idle, waiting for memory. Prefill is far above the ridge and is limited by
compute. They are different computations running on the same hardware.

### 5.3 KV cache size

From {{ch:tf-masking-kv}}, the cache needs this much memory:

$$
M_{\text{cache}} = 2 \cdot L \cdot g \cdot d_k \cdot T_{\text{total}} \cdot b \cdot B
$$ (eq:kv-cache-serving)

Reading the terms left to right: a factor of 2 because you store both keys and
values; $L$ layers; $g$ KV heads, each of dimension $d_k$; the total sequence
length; the bytes per element; and the batch size.

**No term in $N$.** The parameter count does not appear at all. Two models with
exactly the same number of parameters can differ by an order of magnitude (ten
times) in cache size. *Grouped-query attention* (GQA) uses exactly this
({{cite:ainslie2023gqa}}, {{cite:shazeer2019mqa}}). GQA lets several attention
heads share one set of keys and values. Reduce $g$ and the cache shrinks in
proportion, while the parameter count barely moves.

### 5.4 The two latencies

Time-to-first-token (TTFT) is prefill time plus any time spent waiting in a
queue:

$$
\text{TTFT} = \frac{C_{\text{prefill}}}{\text{throughput}} + \text{queue}
$$ (eq:ttft)

Inter-token latency (ITL) is the time for one decode step. That step is limited
by whichever is slower — doing the arithmetic or reading the bytes:

$$
\text{ITL} = \frac{\max\big(C_{\text{decode}}^{\text{step}} / \text{FLOPS},\
 B_{\text{decode}}^{\text{step}} / \text{bandwidth}\big)}{1}
$$ (eq:itl)

**TTFT grows with prompt length; ITL does not.** ITL is dominated by the
bandwidth term (how fast memory can be read), and it stays nearly constant per
token. That is why streaming feels smooth once it starts. It is also why a long
prompt delays the start rather than slowing down the flow of words.

> IMPORTANT: These respond to different interventions. TTFT improves with
> prompt shortening, prefix caching, and faster prefill kernels. ITL improves
> with batching, quantisation, and speculative decoding. **A change that helps
> one frequently hurts the other** — larger batches raise throughput and ITL
> while lengthening queueing and therefore TTFT.
>
> In plain words: making the kitchen serve more diners per batch gets more food
> out per hour, but each new diner waits longer before their first plate.

### 5.5 At the context limit

The *context limit* is the maximum number of tokens a model can handle at once.
When $T_{\text{total}}$ reaches the model's maximum, you have four options, and
all of them are bad:

{#tbl:context-limit-options caption="What can be done at the context limit. Every row loses information, moves cost, or degrades quality — there is no option that simply extends the window."}

| Option | What is lost | Cost |
|---|---|---|
| Truncate the start | earliest context, often the system prompt | free |
| Truncate the middle | whatever was there | free |
| Sliding window | anything older than the window | free, breaks long dependencies |
| Summarise and restart | fidelity, irreversibly | an extra generation |
| Extend positions | quality, via extrapolation | fine-tuning ({{ch:tf-positional}}) |

**The default in most software stacks is to cut off the start.** That silently
removes the system prompt — the instructions at the top of the conversation.
It is the single most damaging thing to drop, and the hardest to notice.

## 6. Mathematical Foundation

### 6.1 The price ratio, derived

Work out the cost per token in each phase, using whichever resource is the
bottleneck. For decode at batch $B$, the weights are read once per step, and
that cost is shared across $B$ tokens:

$$
\text{cost}^{\text{decode}}_{\text{per token}} \propto \frac{bN}{B}
$$

For prefill, the weights are read once, and that cost is shared across $T$
positions:

$$
\text{cost}^{\text{prefill}}_{\text{per token}} \propto \frac{bN}{T}
$$

Divide one by the other to get the ratio:

$$
\frac{\text{cost}^{\text{decode}}}{\text{cost}^{\text{prefill}}}
 = \frac{T}{B}
$$ (eq:price-ratio)

$\square$

**With a typical prompt of $T \approx 1000$ and a decode batch of $B\approx 200$,
the ratio is about 5.** That is close to the input/output price ratio every
provider charges. In plain words: the pricing simply is the arithmetic. A
provider has two levers to change it — the batch size they manage to run, and
the prompt lengths their customers send.

### 6.2 Why batching is nearly free for decode

Each decode step costs whichever is larger:
$\max(\text{compute}, \text{memory})$. At batch $B$:

$$
\text{compute} = 2NB,\qquad \text{memory} = bN + (\text{cache reads})
$$

The biggest part of the memory term, $bN$, **does not depend on $B$**. The same
weights serve every sequence in the batch. So the time per step is:

$$
\text{time per step} \approx \max\left(\frac{2NB}{\text{FLOPS}},\
 \frac{bN}{\text{bandwidth}}\right)
$$ (eq:decode-step-time)

While the second term (memory) is the larger one, **step time stays constant as
$B$ grows, and throughput rises in a straight line with it**. The switch-over
point, where compute catches up with memory, is at

$$
B^* = \frac{b\cdot \text{FLOPS}}{2\cdot\text{bandwidth}}
$$ (eq:batch-crossover)

$\square$

Take a device that does $10^{15}$ FLOPS (a thousand trillion operations a
second) with 3 TB/s of memory bandwidth, and $b=2$. Then
$B^* = 2\times10^{15}/(2\times 3\times10^{12}) \approx 333$.

**Below batch ~333 you get throughput for free.** Every extra user in the batch
costs no extra time per step. Above it, decode becomes limited by compute, and
further batching costs latency without buying more throughput. Real systems
rarely reach this point, because the *cache* runs out of memory first.

### 6.3 The concurrency limit

The memory you have, $M$, is split between weights and cache. So the most
requests you can hold at once is:

$$
B_{\max} = \frac{M - bN}{2Lg\,d_k\,T_{\text{total}}\,b}
$$ (eq:max-concurrency)

$\square$

This is the number that matters day to day, and it falls in a straight line as
context length grows. A server that holds 60 concurrent 2k-token conversations
holds only 15 at 8k. You cannot see the change coming. The failure is not a
gradual slowdown. It is sudden rejection: new requests are simply turned away.

### 6.4 A worked serving calculation

Take a 7B model (7 billion parameters), stored in bf16 (2 bytes per number), on
an 80 GB device. $L = 32$, $h = 32$, $g = 8$ (GQA), $d_k = 128$.

**Weights:** $2\times 7\times10^9 = 14$ GB.

**Cache per token:**

$$
2 \times 32 \times 8 \times 128 \times 2 = 131{,}072\ \text{bytes} = 128\ \text{KB}
$$

**At 4,096 tokens per conversation:** $128\text{ KB}\times 4096 = 0.54$ GB per
request.

**Concurrency:** $(80 - 14)/0.54 \approx 122$ requests. That is the free memory
after the weights, divided by the cache each request needs.

Now take the same model without GQA ($g = 32$). The cache per token is $512$ KB,
the cache per request is $2.15$ GB, and concurrency drops to **30**.

> NOTE: `kv-cache-and-concurrency` computes this table for four
> configurations, and one row is worth pausing on: a 70B model's weights are
> 140 GB, so it does not fit on an 80 GB device at all and its concurrency is
> zero before any cache is allocated. Serving a large model is a multi-device
> problem before it is a throughput problem, which is {{part:23}}'s subject.

**Grouped-query attention quadrupled the number of users a server can hold**,
and it cost well under one per cent more parameters. That makes it the single
most powerful design choice for serving. Yet you would never see it from the
parameter count.

## 7. Internal Mechanics

```mermaid {#fig:prefill-decode caption="The two phases. Prefill processes every prompt position in one compute-bound pass and fills the cache; decode then produces one token per pass, reading all the weights and the whole cache each time. The loop on the right is where the time and the money go."}
graph TD
  A["prompt, T tokens"] --> B["PREFILL<br/>all T positions at once"]
  B --> C["KV cache filled<br/>2·L·g·d_k·T·b bytes"]
  B --> D["logits for position T"]
  D --> E["sample one token<br/>ch:llm-decoding"]
  E --> F["DECODE step<br/>ONE position"]
  C --> F
  F --> G["append K,V to cache"]
  G --> H["logits"]
  H --> I{"stop?"}
  I -- no --> E
  I -- yes --> J["done"]
  style B fill:#dfe,stroke:#5a5
  style F fill:#fde,stroke:#c69
```

**Continuous batching.** Simple batching waits for every sequence in a batch to
finish before starting a new batch. So one long answer holds up thirty short
ones. *Continuous batching* removes finished sequences and lets new ones in at
every single step, so the batch stays full. It is the biggest single throughput
gain in modern serving. And it is a change to scheduling, not to the model.

**Paged attention.** A request's cache grows by an amount you cannot predict.
If you reserve one solid block of memory big enough for the maximum length, most
of it is wasted. *Paged* allocation instead hands out small fixed-size blocks,
with a lookup table that records where each block lives. This is exactly how
virtual memory works in an operating system. It cuts the waste dramatically. It
is what lets you actually get close to the concurrency that
{{eq:max-concurrency}} predicts, rather than just computing it on paper.

**Prefix caching.** Many requests start with the same text: the same system
prompt, the same few-shot examples, the same retrieved document. You can compute
the cache for that shared start (the *prefix*) once and reuse it. That turns
that part of prefill into a simple memory read. **For a system with a long fixed
system prompt, this is the biggest TTFT win available.** It only needs the
prefix to be byte-identical — exactly the same, down to every character. That is
another reason the prompt template must stay stable ({{ch:fm-instruction-tuning}}).

**Where FlashAttention helps and where it does not.** {{cite:dao2022flash}}
removes attention's $O(T^2)$ *memory* traffic during prefill. That is a large
win there. During decode, though, there is no big score matrix to build —
attention is just one query checked against the cache. So FlashAttention does
nothing for decode. **FlashAttention is a prefill optimisation.** Expecting it
to speed up generation is a common mistake about where the speed-up comes from.

**Speculative decoding**, by contrast, is a decode optimisation. A small, fast
model guesses several tokens ahead. The large model then checks all of them in
one pass. This turns several memory-bound steps into one. It is proven to keep
the output distribution exactly the same ({{ch:llm-decoding}}), so it costs
nothing in quality.

**Why it works is exactly {{eq:arithmetic-intensity-phases}}.** Checking $k$
draft tokens costs one forward pass — the same weight read as checking one.
That is because all the drafted positions are known, so they can be processed in
parallel, just like prefill. So speculative decoding turns $k$ memory-bound
steps into one step that does $k$ times more arithmetic per byte. **It buys back
the arithmetic intensity that decode threw away.** That is why its speed-up is
limited by how often the draft guesses are accepted. It is also why it helps
most exactly where decode is furthest below the ridge point: at small batches.

That last point has a surprising consequence worth stating. Speculative
decoding and batching are *substitutes*, not complements. In plain words, they
compete for the same gain rather than adding up. Both work by raising arithmetic
intensity. A system already batching at 256 has much less to gain from
speculation than a single-user deployment does. Teams often adopt both and are
surprised when the gains do not stack.

## 8. Implementation

The first listing computes the cache arithmetic and the concurrency limit it
implies.

```python {tier=A name=kv-cache-and-concurrency}
"""KV cache memory, concurrency, and what GQA buys. Equation (eq:kv-cache-serving)."""

BYTES = 2                       # bf16


def cache_bytes_per_token(layers, kv_heads, head_dim, bytes_per=BYTES):
    """Equation (eq:kv-cache-serving), per token per sequence."""
    return 2 * layers * kv_heads * head_dim * bytes_per


MODELS = {
    "7B, MHA (g=32)":  dict(params=7e9,  layers=32, kv_heads=32, head_dim=128),
    "7B, GQA (g=8)":   dict(params=7e9,  layers=32, kv_heads=8,  head_dim=128),
    "7B, MQA (g=1)":   dict(params=7e9,  layers=32, kv_heads=1,  head_dim=128),
    "70B, GQA (g=8)":  dict(params=70e9, layers=80, kv_heads=8,  head_dim=128),
}
DEVICE_GB = 80

print(f"device {DEVICE_GB} GB, bf16\n")
print(f"{'model':<18} {'weights':>9} {'KV/token':>10} {'KV @4k':>10} "
      f"{'concurrency @4k':>17} {'@32k':>7}")
for name, m in MODELS.items():
    w = m["params"] * BYTES / 1e9
    per_tok = cache_bytes_per_token(m["layers"], m["kv_heads"], m["head_dim"])
    at_4k = per_tok * 4096 / 1e9
    at_32k = per_tok * 32768 / 1e9
    free = DEVICE_GB - w
    c4 = int(free / at_4k) if free > 0 else 0
    c32 = int(free / at_32k) if free > 0 else 0
    print(f"{name:<18} {w:>8.1f}G {per_tok / 1024:>9.0f}K {at_4k:>9.2f}G "
          f"{c4:>17} {c32:>7}")

mha = cache_bytes_per_token(32, 32, 128)
gqa = cache_bytes_per_token(32, 8, 128)
print(f"\nGQA (g=8) against MHA (g=32): cache per token "
      f"{mha / 1024:.0f}K -> {gqa / 1024:.0f}K, a {mha / gqa:.0f}x reduction")
print("Parameter count is essentially unchanged — the K and V projections "
      "shrink, and they are a small share of the block (ch:tf-ffn-residual).")

# Equation (eq:max-concurrency): concurrency falls linearly with context.
m = MODELS["7B, GQA (g=8)"]
per_tok = cache_bytes_per_token(m["layers"], m["kv_heads"], m["head_dim"])
free_gb = DEVICE_GB - m["params"] * BYTES / 1e9
print(f"\n{'context':>9} {'cache/request':>15} {'max concurrency':>17}")
for ctx in (1024, 4096, 16384, 65536, 131072):
    per_req = per_tok * ctx / 1e9
    print(f"{ctx:>9,} {per_req:>14.2f}G {int(free_gb / per_req):>17}")

print("""
Concurrency falls linearly with context length, and the failure mode is not
gradual: a server sized for 4k conversations holds 128 of them and 8 at 64k. It
does not slow down as it approaches the limit — it rejects requests.

Note also that at 128k context a single request needs more than 16 GB of cache
for a 7B model whose weights are 14 GB. THE CACHE IS LARGER THAN THE MODEL, for
one user. Every long-context serving decision follows from that inversion.""")
```

Next comes the asymmetry that explains the pricing:

```python {tier=A name=prefill-decode-asymmetry}
"""Why output tokens cost more than input tokens. Equation (eq:price-ratio)."""

N = 7e9
BYTES = 2
DEVICE_FLOPS = 1e15
BANDWIDTH = 3e12                # bytes/second
MFU = 0.45

PROMPT, OUTPUT = 1000, 200


def prefill_time(T, batch=1):
    flops = 2 * N * T * batch
    bytes_read = BYTES * N                       # weights, once
    return max(flops / (DEVICE_FLOPS * MFU), bytes_read / BANDWIDTH)


def decode_step_time(batch):
    """Equation (eq:decode-step-time)."""
    flops = 2 * N * batch
    bytes_read = BYTES * N                       # weights, once per STEP
    return max(flops / (DEVICE_FLOPS * MFU), bytes_read / BANDWIDTH)


print(f"{N / 1e9:.0f}B model, prompt {PROMPT}, output {OUTPUT} tokens\n")

# Arithmetic intensity, equation (eq:arithmetic-intensity-phases).
ridge = DEVICE_FLOPS / BANDWIDTH
print(f"device ridge point: {ridge:.0f} FLOPs/byte")
print(f"{'phase':<22} {'FLOPs/byte':>12} {'bound by':>12}")
print(f"{'prefill (T=' + str(PROMPT) + ')':<22} {2 * PROMPT / BYTES:>12.0f} "
      f"{'compute':>12}")
for B in (1, 32, 256):
    ai = 2 * B / BYTES
    print(f"{'decode (batch ' + str(B) + ')':<22} {ai:>12.0f} "
          f"{('memory' if ai < ridge else 'compute'):>12}")

pf = prefill_time(PROMPT)
ds = decode_step_time(1)
print(f"\nprefill {PROMPT} tokens : {pf * 1000:>8.1f} ms  "
      f"({PROMPT / pf:>10,.0f} tokens/s)")
print(f"decode  1 token       : {ds * 1000:>8.1f} ms  "
      f"({1 / ds:>10,.0f} tokens/s)")
print(f"per-token ratio       : {(ds) / (pf / PROMPT):>8.0f}x more expensive "
      f"to generate than to read")

# Equation (eq:price-ratio) against real pricing.
print(f"\n{'decode batch':>13} {'predicted price ratio (T/B)':>30}")
for B in (50, 100, 200, 400):
    print(f"{B:>13} {PROMPT / B:>30.1f}")
print("Providers charge 3-5x for output tokens. The arithmetic gives the same "
      "range at realistic batch sizes — the pricing is eq:price-ratio.")

# Batching: free throughput until the crossover of eq:batch-crossover.
crossover = BYTES * DEVICE_FLOPS * MFU / (2 * BANDWIDTH)
print(f"\nbatch crossover (eq:batch-crossover): B* = {crossover:.0f}")
print(f"{'batch':>7} {'step ms':>9} {'tokens/s':>11} {'per-token ms':>14}")
for B in (1, 8, 32, 128, 256, 512, 1024):
    st = decode_step_time(B)
    print(f"{B:>7} {st * 1000:>9.2f} {B / st:>11,.0f} {st * 1000 / B:>14.4f}")

print("""
Step time is FLAT up to the crossover — the same weights serve every sequence in
the batch, so batch 128 costs the same wall-clock per step as batch 1 and
produces 128 times the tokens. That is the largest free win in LLM serving.

Past the crossover decode becomes compute-bound and step time rises linearly, so
further batching buys throughput only at proportional latency cost. Most systems
never get there, because equation (eq:max-concurrency) runs out of cache memory
first.""")
```

And finally the two latencies, which are what users actually feel:

```python {tier=A name=ttft-and-itl}
"""Time-to-first-token and inter-token latency respond to different things."""

N, BYTES, DEVICE_FLOPS, BANDWIDTH, MFU = 7e9, 2, 1e15, 3e12, 0.45


def ttft_ms(prompt_tokens, batch, cached_prefix=0):
    """Equation (eq:ttft). Cached prefix tokens skip prefill compute."""
    new = max(prompt_tokens - cached_prefix, 1)
    flops = 2 * N * new * batch
    t = max(flops / (DEVICE_FLOPS * MFU), BYTES * N / BANDWIDTH)
    return t * 1000


def itl_ms(batch):
    """Equation (eq:itl) — nearly constant in prompt length."""
    t = max(2 * N * batch / (DEVICE_FLOPS * MFU), BYTES * N / BANDWIDTH)
    return t * 1000


print(f"{'prompt':>9} {'TTFT (b=1)':>12} {'ITL (b=1)':>11} "
      f"{'TTFT (b=64)':>13} {'ITL (b=64)':>12}")
for p in (100, 1000, 4000, 16000, 64000):
    print(f"{p:>9,} {ttft_ms(p, 1):>11.1f}m {itl_ms(1):>10.1f}m "
          f"{ttft_ms(p, 64):>12.1f}m {itl_ms(64):>11.1f}m")

print("""
TTFT scales with prompt length and ITL does not. That is why a long prompt
delays the START of streaming rather than slowing it down, and why users
describe long-context requests as "slow to begin" rather than "slow".""")

# The tradeoff: batching improves throughput and ITL, and hurts TTFT via queueing.
print(f"\n{'batch':>7} {'ITL ms':>9} {'tokens/s':>11} {'queue wait ms':>15} "
      f"{'effective TTFT':>16}")
ARRIVAL_RATE = 40                # requests/second
for B in (1, 8, 32, 128, 256):
    itl = itl_ms(B)
    tput = B / (itl / 1000)
    # A larger batch means waiting for it to fill.
    queue = (B / ARRIVAL_RATE) * 1000 / 2
    print(f"{B:>7} {itl:>9.2f} {tput:>11,.0f} {queue:>15.1f} "
          f"{ttft_ms(1000, B) + queue:>15.1f}m")

print("""
The two metrics move in opposite directions. Larger batches raise throughput and
leave ITL unchanged until the crossover, and they lengthen the wait to assemble
a batch — so effective TTFT rises. A system tuned for throughput feels
unresponsive to start and fast once started.

This is why 'latency' is not one number. Decide which one your product is
sensitive to: a chat interface lives on TTFT, a batch summarisation job lives on
throughput, and they want opposite configurations.""")

# Prefix caching, the largest TTFT win for a fixed system prompt.
SYSTEM_PROMPT = 800
print(f"\nprefix caching with an {SYSTEM_PROMPT}-token system prompt:")
print(f"{'user text':>11} {'TTFT uncached':>15} {'TTFT cached':>13} "
      f"{'saving':>9}")
for user in (50, 200, 1000):
    total = SYSTEM_PROMPT + user
    un, ca = ttft_ms(total, 1), ttft_ms(total, 1, cached_prefix=SYSTEM_PROMPT)
    print(f"{user:>11,} {un:>14.1f}m {ca:>12.1f}m "
          f"{(1 - ca / un):>8.0%}")
print("The saving is largest exactly where the system prompt dominates the "
      "request — which is the common case for an assistant with detailed "
      "instructions.")
```

## 9. Practical Example

A team runs a document-analysis assistant. Each prompt is 12,000 tokens (a
retrieved document plus instructions). Each answer is 400 tokens. They want to
serve 200 users at the same time. They have 8 × 80 GB devices. They want to
know whether that is enough, and what will break first.

```python {tier=A name=capacity-planning}
"""Sizing a deployment: what binds, and at what point."""

MODEL = dict(params=7e9, layers=32, kv_heads=8, head_dim=128)
BYTES = 2
DEVICES, DEVICE_GB = 8, 80
DEVICE_FLOPS, BANDWIDTH, MFU = 1e15, 3e12, 0.45

PROMPT, OUTPUT, TARGET_USERS = 12_000, 400, 200

weights_gb = MODEL["params"] * BYTES / 1e9
per_token = 2 * MODEL["layers"] * MODEL["kv_heads"] * MODEL["head_dim"] * BYTES
per_request_gb = per_token * (PROMPT + OUTPUT) / 1e9

print(f"weights            : {weights_gb:.1f} GB")
print(f"cache per request  : {per_request_gb:.2f} GB "
      f"({PROMPT + OUTPUT:,} tokens x {per_token / 1024:.0f} KB)")
print(f"cache for {TARGET_USERS} users: "
      f"{per_request_gb * TARGET_USERS:.0f} GB\n")

total_gb = DEVICES * DEVICE_GB
usable = total_gb - weights_gb * DEVICES     # weights replicated per device
max_users_mem = int(usable / per_request_gb)
print(f"{'total device memory':<28} {total_gb:>8.0f} GB")
print(f"{'weights (replicated x' + str(DEVICES) + ')':<28} "
      f"{weights_gb * DEVICES:>8.0f} GB")
print(f"{'available for cache':<28} {usable:>8.0f} GB")
print(f"{'-> max concurrent users':<28} {max_users_mem:>8}")
print(f"{'target':<28} {TARGET_USERS:>8}")
print(f"{'verdict':<28} "
      f"{('FITS' if max_users_mem >= TARGET_USERS else 'DOES NOT FIT'):>8}\n")

# What binds: memory or compute?
prefill_flops = 2 * MODEL["params"] * PROMPT
decode_flops = 2 * MODEL["params"] * OUTPUT
per_request_flops = prefill_flops + decode_flops
cluster_flops = DEVICES * DEVICE_FLOPS * MFU

print(f"{'per-request FLOPs':<28} {per_request_flops:>10.2e}")
print(f"{'cluster FLOPs/s':<28} {cluster_flops:>10.2e}")
print(f"{'-> requests/second (compute)':<28} "
      f"{cluster_flops / per_request_flops:>10.1f}")

# And the split: how much of the work is prefill?
print(f"\n{'phase':<12} {'FLOPs':>12} {'share':>8}")
for name, f in [("prefill", prefill_flops), ("decode", decode_flops)]:
    print(f"{name:<12} {f:>12.2e} {f / per_request_flops:>7.0%}")

print(f"""
This workload is {prefill_flops / per_request_flops:.0%} PREFILL, which inverts
the usual advice. With a 12,000-token prompt and a 400-token answer, most of the
compute is reading the document, not writing the answer — so batching (which
helps decode) buys much less than it would for a chat workload, and prefill
throughput is what to optimise.

And the binding constraint is memory, not compute: the cluster could serve
{cluster_flops / per_request_flops:.0f} requests/second on arithmetic alone,
while cache memory caps concurrency at {max_users_mem}.""")

# The intervention that actually helps here.
print(f"\n{'intervention':<32} {'cache/request':>15} {'max users':>11}")
options = [
    ("as-is", per_request_gb, ""),
    ("KV cache in fp8", per_request_gb / 2, "halves cache, small quality cost"),
    ("halve the prompt (rerank first)", per_request_gb *
     (PROMPT / 2 + OUTPUT) / (PROMPT + OUTPUT), "ch:emb-reranking"),
    ("both", per_request_gb / 2 *
     (PROMPT / 2 + OUTPUT) / (PROMPT + OUTPUT), ""),
]
for label, cache, note in options:
    print(f"{label:<32} {cache:>14.2f}G {int(usable / cache):>11}")

print("""
Shortening the prompt helps twice over: less cache per request AND less prefill
compute, which is the phase this workload is dominated by. Retrieving fewer,
better passages is therefore not only a quality decision — it is the single
largest lever on both cost and capacity here, which is a good reason to read
Part XI before buying more hardware.""")
```

> PRODUCTION TIP: Compute {{eq:max-concurrency}} at your *maximum* context, not
> your median. Concurrency limits bind suddenly, and a service sized on median
> conversation length rejects requests the first time usage shifts long.
>
> In plain words: plan for your longest conversations, not your typical ones.
> The day users start sending longer chats, a server planned for the typical
> case starts turning people away.

## 10. Production Considerations

**Report TTFT and ITL separately.** They have different causes and different
fixes. A single "latency" number hides which one is failing.

**Size for maximum context.** {{eq:max-concurrency}} falls in a straight line
as context grows, and the failure is rejection, not slowdown.

**Turn on continuous batching and paged attention.** Both are changes to
scheduling and memory allocation, not to the model. Together they make the
difference between the concurrency {{eq:max-concurrency}} predicts and what a
naive system actually achieves. Without paged allocation, any request that
*might* reach the context limit reserves memory for that maximum from the very
start. So a server sized using {{eq:max-concurrency}} reaches only a small
fraction of it. In plain words: the equation tells you the ceiling, and the
memory allocator decides how close you get to it.

**Use prefix caching for any fixed system prompt.** It needs byte-identical
prefixes, which is another reason the chat template must stay stable.

**Quantise the KV cache before you quantise the weights** when you are
memory-bound at long context. *Quantising* means storing numbers with fewer
bytes. The cache is where the memory is going, so shrink it first
({{part:15}}).

**What to monitor:** TTFT and ITL at p50 and p99 (the median, and the slowest 1
in 100 requests). Also watch cache use as a fraction of capacity, the batch size
you actually achieve, the request rejection rate, and the spread of context
lengths. The last one predicts all the others.

## 11. Common Mistakes

**Beginners:**

*Treating latency as one number.* TTFT and ITL respond to opposite fixes.

*Assuming batching helps everything.* It transforms decode and barely touches
prefill.

*Ignoring cache memory when sizing.* At long context the cache is bigger than
the weights.

**Experienced practitioners:**

*Expecting FlashAttention to speed up generation.* It is a prefill optimisation.
Decode has no score matrix to split into tiles ({{sec:7-internal-mechanics}}).

*Sizing on median context.* {{eq:max-concurrency}} is a hard limit at the
maximum context, not the median.

*Cutting from the start at the context limit.* It silently removes the system
prompt. That is the most damaging thing to lose, and the hardest to notice.

*Comparing models by parameter count for serving.* {{eq:kv-cache-serving}} has
no $N$ term. GQA changes concurrency fourfold at the same model size.

*Assuming speculative decoding and batching add up.* Both work by raising
arithmetic intensity, so they are substitutes. A system that already batches
well has little left for speculation to win back
({{sec:7-internal-mechanics}}).

## 12. Failure Modes

**Cache exhaustion.** *Symptom:* requests are suddenly rejected once you reach
a certain number of users, with no gradual slowdown first. *Detection:* track
cache use as a monitored fraction of capacity. *Cause:* {{eq:max-concurrency}}.

**TTFT collapse under long prompts.** *Symptom:* users say the system "hangs"
before it responds. *Cause:* prefill grows in a straight line with $T$, and
grows quadratically once $T > 6d$ ({{ch:tf-complexity}}).

**Head-of-line blocking.** One very long generation holds a batch slot while
short requests wait in the queue behind it — like one shopper with a full
trolley holding up a line of people buying one item each. *Fix:* continuous
batching.

**Silent context truncation.** The prompt was longer than the window, and the
start was dropped. *Symptom:* the model ignores its instructions now and then,
and this happens more with longer inputs. *Detection:* log how often truncation
happens. This is {{ch:nlp-preprocessing}}'s warning, showing up at a different
layer.

**Quality degradation at long context.** This is not a capacity failure. It is
{{cite:liu2023lost}}'s position effect — models pay less attention to the
middle of long inputs — treated in {{ch:llm-long-context}}. It is worth naming
here because people often mistake it for a serving problem. The symptom (long
requests get worse answers) looks exactly like a truncation bug. The only way
to tell them apart is to check whether the input actually fit.

**Throughput tuning that ruins interactivity.** Large batches raise throughput
and make the queue longer. *Detection:* watch p99 TTFT, which is where the
problem shows first.

## 13. Alternatives

{#tbl:serving-optimisations caption="Serving optimisations by which phase they help. The last column is the one to check before adopting anything: several widely-recommended techniques help only one phase, and workloads differ in which phase dominates."}

| Technique | Helps | Cost | Changes output? |
|---|---|---|---|
| Continuous batching | decode throughput | scheduler complexity | no |
| Paged attention | concurrency | allocator complexity | no |
| Prefix caching | TTFT | cache storage | no |
| FlashAttention | prefill | none | no |
| Speculative decoding | ITL | a draft model | **no** — provably |
| KV cache quantisation | concurrency | small quality cost | slightly |
| Weight quantisation | weights memory, ITL | quality cost | slightly |
| GQA / MQA | concurrency | architectural, at training time | yes |

**What really differs.** The first five keep the output distribution exactly
the same. They are systems work. The last three change the function the model
computes, so they are quality decisions, not just engineering ones.
**Speculative decoding is the one people assume is approximate, and it is
not.** Its acceptance test is built so that the final distribution is identical
to the target model's.

## 14. Evaluation

**Is the serving configuration right?**

1. **TTFT and ITL at p50 and p99**, measured on a realistic spread of prompt
   lengths, not on one fixed benchmark prompt.
2. **Achieved batch size** compared with {{eq:batch-crossover}}. If it is far
   below, something other than compute is the limit — and it is usually the
   cache.
3. **Cache use** and the rejection rate.
4. **Cost per request**, split by phase using {{eq:price-ratio}}.

**Is the workload what you think it is?** Compute the split between prefill and
decode, as `capacity-planning` does. A workload that is 97% prefill needs
completely different tuning from one that is 20% prefill. Teams often apply
advice meant for chat workloads to document-analysis workloads.

## 15. Advanced Concepts

**Disaggregated serving.** {{maturity:EMERGING}} This means running prefill and
decode on *separate* pools of hardware, since one is compute-bound and the other
memory-bound. Each pool can then be built for its real bottleneck. The cost is
that you must transfer the cache from one pool to the other.

**Chunked prefill.** {{maturity:ESTABLISHED}} This splits a long prefill into
pieces and slots them in between decode steps. That way a long prompt does not
freeze everyone else's generation. It trades one request's TTFT for everyone
else's, which is a fairness decision rather than a performance one. Note that it
only makes sense because the two phases have *different* bottlenecks. Mixing a
compute-bound chunk with memory-bound decode steps uses both resources at once.
Without it, you would swing between maxing out one resource and leaving it idle.

**Cache compression and eviction.** {{maturity:EMERGING}} This drops or
compresses cache entries for positions the model is unlikely to look at. It
attacks {{eq:max-concurrency}} directly. It also interacts with
{{cite:liu2023lost}}'s position effects in ways that are not yet fully
understood.

**Speculative decoding variants.** {{maturity:ESTABLISHED}} These include draft
models, $n$-gram lookup, and self-speculation using the model's own early
layers. All of them keep the target distribution exactly. They differ in how
good the draft is and what it costs.

**Attention alternatives at serving time.** {{maturity:EMERGING}} *State-space
models* ({{ch:tf-efficient}}) keep a fixed-size state instead of a growing
cache. This removes {{eq:max-concurrency}}'s dependence on context length
completely. That is their strongest practical argument, and it is an argument
about serving rather than about quality.

## 16. Connection to Previous Chapters

**Backwards.** {{ch:tf-masking-kv}} derived the cache, and this chapter sizes
it. {{ch:tf-complexity}}'s {{eq:request-flops}} and {{eq:request-bytes}} become
{{eq:prefill-flops}} and {{eq:phase-bytes}} here, restated for serving. Its
roofline gives {{eq:arithmetic-intensity-phases}}. {{ch:tf-multi-head}}'s
grouped-query attention is the most powerful lever in {{eq:kv-cache-serving}}.
{{ch:llm-decoding}}'s sampling loop is what drives the decode phase.
{{ch:llm-anatomy}} noted that turning every position back into token scores
(unembedding) is wasteful. Skipping that is a prefill optimisation.

**Forwards.** {{ch:llm-prompt-lifecycle}} places these phases in the full path a
request takes. {{ch:llm-long-context}} deals with quality at long context, which
is a different problem from capacity. {{part:15}} quantises both weights and
cache. {{part:23}} builds the serving systems that this chapter's arithmetic
specifies. {{ch:emb-reranking}} is the lever that `capacity-planning` picks out
as the largest.

## 17. Exercises

**Beginner**

1. Why does prefill process all prompt tokens at once, but decode only one?
2. Compute the KV cache per token for $L=40$, $g=8$, $d_k=128$, bf16.
3. Why are output tokens more expensive than input tokens?

**Intermediate**

4. Using {{eq:max-concurrency}}, find the concurrency for a 13B model on 80 GB
   at 16k context, with $L=40$, $g=8$, $d_k=128$.
5. Compute {{eq:batch-crossover}} for a device at $2\times10^{15}$ FLOPS and
   4 TB/s.
6. A workload has 500-token prompts and 2,000-token outputs. What fraction of
   the work is prefill? What should you optimise?

**Advanced**

7. Derive {{eq:price-ratio}}. Explain what a provider can change to move it.
8. Show that decode step time stays constant as batch size grows, below the
   crossover. Say what that means for pricing when the server is lightly used.
9. Explain why FlashAttention helps prefill but not decode. Use what is built
   in memory (materialised) in each phase.

**Implementation**

10. Extend `kv-cache-and-concurrency` with a paged allocator. Measure the
    wasted memory (fragmentation) against contiguous allocation at different
    sequence lengths.
11. Simulate continuous batching. Use a stream of requests with different
    generation lengths. Compare naive and continuous batching on throughput and
    p99 TTFT.
12. Model chunked prefill. Find the chunk size that gives the lowest p99 TTFT
    for a mixed workload of short and long prompts.
13. Add speculative decoding to `prefill-decode-asymmetry`, with the draft
    acceptance rate as a setting. Find the rate at which it stops paying off.

**Reasoning**

14. Your service is memory-bound at long context. Rank these three fixes, with
    reasons: quantising the weights, quantising the cache, and switching to a
    GQA model.
15. Explain why a chat product and a batch summarisation product want opposite
    serving configurations.

## 18. Interview Questions

**Beginner**

1. What is the difference between prefill and decode?
2. What is the KV cache, and why does it exist?
3. Why do providers charge more for output tokens?

**Intermediate**

4. Why does batching help decode so much more than prefill?
5. What limits concurrency on an LLM server?
6. What is TTFT, and what changes it?

**Senior**

7. Size a deployment for 200 concurrent users at 12k context. What is the
   limiting factor?
8. Your p99 TTFT got worse after a throughput optimisation. Explain why.
9. When would you choose to separate prefill and decode onto different
   hardware (disaggregated serving)?

**Systems**

10. Design the scheduler for an LLM server. What does it optimise, and what
    does it give up?
11. How would you detect cache exhaustion before it causes rejections?

## 19. Research Questions

**How much cache can you evict without a measurable loss in quality?**
{{eq:max-concurrency}} makes the cache the limiting factor, and eviction attacks
it directly. Measure quality against the eviction policy and rate. Check how it
interacts with {{cite:liu2023lost}}'s position effects. Evicting the middle may
be nearly free precisely because the model was not using it anyway.

**Is the price ratio stable?** {{eq:price-ratio}} gives $T/B$, so it depends on
the mix of workloads a provider sees. You can check from public price lists
whether real pricing follows it, across providers and over time. That would be
a good test of whether this chapter's model is right.

**Where is the disaggregation crossover?** Splitting prefill and decode onto
separate hardware helps when the two phases use resources differently enough to
outweigh the cost of moving the cache. Map out that boundary as a function of
prompt length, output length and interconnect bandwidth (how fast the devices
can talk to each other).

**Do constant-state architectures actually win at serving?** SSMs (state-space
models) remove the cache's dependence on context length completely. Compare
end-to-end throughput and quality at matched parameters and long context. The
serving argument is strong. But a fair quality comparison at a matched budget is
rarely made.

## 20. Chapter Summary

Generation is two computations. **Prefill** processes all $T$ prompt positions
in one pass. It is compute-bound, and it fills the KV cache. **Decode** produces
one token per pass. To do that it reads the entire model and the entire cache,
and it is memory-bound by two to three orders of magnitude (100 to 1,000 times)
{{eq:arithmetic-intensity-phases}}.

**That asymmetry is the price of an output token.** Prefill reads the weights
once and shares that cost across $T$ positions. Decode reads them once per
token. {{eq:price-ratio}} gives the ratio as $T/B$. That is about 5 for a
1,000-token prompt and a decode batch of 200 — the range every provider charges.

**Batching is free for decode and nearly useless for prefill.** Below the
crossover {{eq:batch-crossover}}, step time is *constant* as batch size grows,
because the same weights serve every sequence. So throughput grows in a straight
line, and latency does not change. Most systems never reach the crossover,
because {{eq:max-concurrency}} runs out of cache memory first.

**Concurrency is a memory question, and the memory is not the weights.**
{{eq:kv-cache-serving}} has no term in $N$ at all. The cache grows with layers,
KV heads, head dimension and sequence length. Grouped-query attention uses
exactly this. It cuts the cache fourfold at almost no cost in parameters. It is
the single most powerful serving decision, and you cannot see it in a model's
advertised size. And at 128k context, a 7B model's cache for **one** user is
bigger than its weights.

**The two latencies move in opposite directions.** TTFT grows with prompt
length; ITL does not. That is why long prompts feel slow to *start* rather than
slow overall. Larger batches raise throughput and lengthen the queue. So a
system tuned for throughput feels slow to begin and fast once going.

Finally, know your workload. `capacity-planning`'s document-analysis case is 97%
prefill. That flips the standard advice upside down. Batching buys little, and
the biggest lever on both cost and capacity is retrieving fewer, better
passages. Applying chat-workload advice to a long-prompt workload tunes the
wrong phase.

## 21. Further Reading

{{cite:dao2022flash}} for FlashAttention. Read it with the two-phase split in
mind. Its whole argument is about memory traffic during a pass that builds a
$T\times T$ score matrix — and that pass is prefill. Read that way, it becomes
obvious why it does nothing for decode.

{{cite:ainslie2023gqa}} and {{cite:shazeer2019mqa}} for grouped-query and
multi-query attention. They are short. Their motivation is exactly
{{eq:kv-cache-serving}}. Read them as serving papers rather than architecture
papers, which is how they were meant.

{{cite:touvron2023llama}}'s configuration tables are worth keeping open while
you compute {{eq:max-concurrency}} for a real model. They give the $L$, $g$
and $d_k$ the equation needs.

**Where to go next:** {{ch:llm-prompt-lifecycle}} puts together everything from
{{ch:llm-anatomy}} onward into the complete path a request takes — template,
tokenizer, batch, prefill, sampling loop, stop conditions, detokenizer, stream.
It shows where each millisecond goes.
