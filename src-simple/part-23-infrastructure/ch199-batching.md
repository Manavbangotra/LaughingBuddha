---
id: inf-batching
number: 199
part: XXIII
tier: full
status: draft
requires: [batch-is-the-mechanism-not-an-optimisation, decode-is-bandwidth-bound,
           batch-times-context-is-the-budget, variance-not-mean-drives-wait]
provides: [static-batching-pays-for-the-longest, continuous-batching-gain-grows,
           prefill-stalls-decode, chunk-size-has-a-cliff]
citations: [kwon2023pagedattention, agrawal2023sarathi, zhong2024distserve,
            patel2023splitwise]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Compute how much *static batching* wastes when the answers in a batch have different lengths.
  Static batching means you start a group of requests together and keep the group fixed until the
  last one is done. You will also show why the waste grows as the batch gets bigger.
- Explain *continuous batching* as a fix for wasted capacity (a *utilisation* fix), not as a
  trick that makes the hardware faster. You will measure its gain from nothing more than the
  spread of answer lengths.
- Describe how a *prefill* stalls every *decode* that shares its step, and put a price on that
  stall in tokens that other users lost. (Prefill is the model reading the whole prompt; decode
  is the model writing the answer one token at a time.)
- Calculate the *chunk size* at which a piece of prefill rides along with a decode step for free,
  and point out the sharp cost jump (the "cliff") just past it.
- Compare *chunked prefill* against *disaggregation* on throughput *per machine*, rather than on
  throughput alone. (Disaggregation means running prefill and decode on separate machines.)

## 2. Why This Matters

{{ch:inf-cpu-gpu}} showed that batching is what makes a GPU worth using for decode. Batching
means running many users' requests through the model in the same step. This chapter is about
two things that stop a batch from delivering what the arithmetic promises. Both are *scheduling*
problems — problems of deciding what runs when — not hardware problems.

The first problem is unequal lengths. A **static** batch holds every slot until the longest
sequence finishes. Suppose generation lengths range from 40 to 4200 tokens. Then
{{sec:9-practical-example}} measures the useful work at batch size 32 as only **13.4%** of
capacity ({{eq:static-batching-pays-for-the-longest}}). Nearly nine tenths of the capacity is
spent computing *padding* — filler for slots whose answer is already done. The GPU is not idle.
It is running at full power and producing nothing.

It gets worse as you batch harder. When you pick more requests, the longest one tends to be
longer, because you have more chances to draw a very long one. So static utilisation falls from
**37.8%** at batch 4 to **10.9%** at batch 64. Over the same range, the advantage of continuous
batching grows from **2.6×** to **9.2×** ({{eq:continuous-batching-gain-grows}}). In plain words:
the bigger the batch, the more static batching wastes, and the more you gain by switching.

The second problem is *phase interference*: two kinds of work getting in each other's way. A
prefill and a decode want different things from the same step. A 3200-token prefill run as its
own step costs **347 tokens** that other users were waiting for ({{eq:prefill-stalls-decode}}).
There are two known fixes, and they are opposites. You can chop the prefill into pieces and slip
them into decode steps. Or you can move prefill onto different machines. {{sec:9-practical-example}}
finds that **neither dominates** — neither one wins in every case.

## 3. Prerequisites

You need two results from {{ch:inf-cpu-gpu}}: {{eq:batch-is-the-mechanism-not-an-optimisation}}
(the batch is what makes the GPU pay off) and {{eq:decode-is-bandwidth-bound}} (decode is limited
by how fast memory can be read, not by arithmetic). That chapter defined the *balance point* —
the number of tokens per step at which arithmetic and memory reading take the same time. The
balance point is what makes chunked prefill work, and the second listing computes directly
against it.

{{eq:batch-times-context-is-the-budget}} from {{ch:inf-gpu-memory}} sets an upper limit on the
batch this chapter wants to fill. In short: batch size times context length must fit in GPU
memory.

{{eq:variance-not-mean-drives-wait}} from {{ch:sd-async}} is the same effect at a different layer
of the system. There, the spread (*variance*) of service times drove queueing delay. Here, the
spread of generation lengths drives batch waste. Both use the same arithmetic of the *expected
maximum* — the average size of the largest item when you draw several at random.

## 4. Intuitive Explanation

Picture thirty-two people boarding a bus. The bus will not leave until it is full. It will not
stop until everyone has reached their destination. Most passengers are going three stops. One is
going to the end of the line.

Everyone rides to the end of the line.

The bus is not idle during this. It is driving, burning fuel and keeping a driver busy. It does
exactly as much work as if all thirty-two passengers really needed the full route. That point
matters. It means the waste is invisible to every utilisation number the operator has. The
vehicle is in service, moving and full.

That is static batching. You form the batch and run it to completion. Every slot stays occupied
until the longest sequence in it finishes. Say one slot's sequence finished forty tokens in. That
slot does not become free. It sits there being computed, producing padding, until the
four-thousand-token outlier is done.

The waste does not simply follow how much the lengths vary. It follows the *expected maximum*:
the typical length of the longest sequence in the batch. And the expected maximum grows with the
number of draws. With a batch of four you are probably not unlucky. With a batch of sixty-four
you almost certainly have someone going to the end of the line.

**So static batching gets worse exactly as you batch harder.** This is the same unpleasant shape
as the KV crossover in {{ch:inf-cpu-gpu}} and the fan-out problem in {{ch:sd-retrieval-agents}}.
The thing you want to increase makes your problem worse.

Continuous batching fixes this with an idea that sounds trivial but is not. When a sequence
finishes, it leaves. A waiting request takes its slot on the very next step. There is no batch
boundary and no waiting for stragglers. Every slot is always doing real work. Building it is
genuinely hard. The model's *tensors* (the big arrays of numbers it works on) must be reshaped
between steps. The *KV cache* — the memory where the model keeps what it has already read for
each sequence — must cope with sequences appearing and disappearing. The paging scheme of
{{cite:kwon2023pagedattention}} is what makes that possible. But the concept is simple: stop
making people ride to the end of the line.

The second half of the chapter is about a different kind of interference, and it is subtler.

Prefill and decode are both "the model doing a forward pass", so it is natural to treat them as
the same kind of work. They are not. Prefill handles a whole prompt at once. That is hundreds of
tokens, it is *compute-bound* (limited by arithmetic speed), and it takes real time. Decode handles
one token per sequence. It is *memory-bound* (limited by how fast the weights can be read), it is
fast, and it spends most of its time waiting for the weights to arrive.

Put a prefill in a step and every decode in that step waits for it. One user submits a long
document, and the next tokens of thirty-two other users are delayed. The victim is never the
person who caused it. It is like one shopper with a full trolley at the only open till, while
everyone with one item waits behind them.

Now comes the fix that follows from {{ch:inf-cpu-gpu}}, and it is elegant. A decode step is
memory-bound. That means the arithmetic units are mostly idle. Hundreds of tokens' worth of
compute capacity sits unused every single step. So you put a *piece* of the prefill into the
decode step, sized to use exactly that idle capacity. The step takes the same time, because it was
memory-bound before and still is. **The prefill is free.**

It is free right up to the balance point, and expensive immediately after. That makes chunk size
unusual. It is not a knob you tune by trial and error. It is a number you compute.

The other fix is to give up on sharing entirely and put prefill on different machines. That works
perfectly for the decode machines, because they never see a prefill. But it costs a separate
fleet of machines, plus the work of shipping the KV cache from one to the other. Which fix wins is
a real question with a real crossover point. It depends mostly on how long your prompts are.

## 5. Formal Explanation

Now the same ideas with symbols. Let generation lengths be drawn from a distribution with mean
$\bar{L}$ and CDF $F$. (The CDF, or cumulative distribution function, gives the chance that a
length is at most a given value.) Under static batching with batch $m$, every slot is held for
$\mathbb{E}[\max_{i \le m} L_i]$ steps — the expected length of the longest sequence. But the
average sequence only needs $\bar{L}$ steps. So utilisation is

$$ U_{\text{static}}(m) \;=\; \frac{m\bar{L}}{m\,\mathbb{E}[\max_{i\le m} L_i]} \;=\; \frac{\bar{L}}{\mathbb{E}[\max_{i \le m} L_i]} $$ (eq:static-batching-pays-for-the-longest)

with $\mathbb{E}[\max_{i\le m} L_i] = \int_0^\infty (1 - F(t)^m)\,dt$, which increases with
$m$. So **utilisation always goes down as batch size goes up** (it is *monotonically
decreasing*). The useful throughput is $m U_{\text{static}}(m) / \tau$ for a step time $\tau$. In
plain words: you get the batch size, times the fraction that is real work, per step.

Continuous batching keeps $U = 1$ by design, because no slot ever holds a finished sequence. That
gives throughput $m/\tau$. The gain is therefore

$$ G(m) \;=\; \frac{1}{U_{\text{static}}(m)} \;=\; \frac{\mathbb{E}[\max_{i\le m} L_i]}{\bar{L}} $$ (eq:continuous-batching-gain-grows)

**The gain is exactly the ratio of the expected maximum to the mean.** For any distribution
without an upper limit on length (*unbounded support*), it grows without limit in $m$. This is
why the reported benefit of continuous batching varies so much between deployments. It is a
property of the length distribution and the batch size, not of the software that implements it.

For phase interference, {{ch:inf-cpu-gpu}} gives the step time as
$\tau(n) = \max(W/B,\; 2Pn/F)$ for $n$ tokens in the step. In words: the step takes as long as
the slower of two jobs — reading the weights, or doing the arithmetic. A prefill of $n_p$ tokens
run as its own step costs $\tau(n_p)$. During that time, the $m$ decode slots produce nothing:

$$ \text{tokens lost} \;=\; m\,\frac{\tau(n_p)}{\tau(m)} $$ (eq:prefill-stalls-decode)

Chunked prefill adds $k$ prefill tokens to a decode step of $m$ sequences, so the step costs
$\tau(m + k)$. The step time $\tau$ is flat below the balance point $I^\star = F/B$, so

$$ \tau(m + k) = \tau(m) \quad\text{for all}\quad k \le I^\star - m $$ (eq:chunk-size-has-a-cliff)

**and jumps to $2P(m+k)/F$ immediately past it.** The best chunk is
$k^\star = I^\star - m$. You compute it from three hardware constants and the batch size. You do
not search for it.

## 6. Mathematical Foundation

To find where chunking and disaggregation cross over, compare throughput per machine.

Chunked prefill on $M$ machines delivers $M \cdot m/\tau(m+k^\star)$ decode tokens per second.
That holds only if the supply of free chunk space keeps up with demand. Say prefills arrive at
rate $\lambda$, and each prefill needs $\lceil n_p/k^\star \rceil$ chunks (the prompt length
divided by the chunk size, rounded up). Then the constraint is

$$ \lambda \left\lceil \frac{n_p}{k^\star} \right\rceil \;\le\; \frac{M}{\tau(m + k^\star)} $$

Past that point, chunks start to queue. Steps must then carry more than $k^\star$ tokens, which
pushes them past the cliff. **Chunking has a capacity limit proportional to $k^\star/n_p$.** Long
prompts need many chunks, and many chunks use up the free supply.

Disaggregation delivers $M \cdot m/\tau(m)$ on the decode fleet. But it needs
$M_p = \lambda\,\tau(n_p)$ extra machines just for prefill. So the throughput per machine is

$$ \frac{M \cdot m/\tau(m)}{M + \lambda\tau(n_p)} $$

which falls as $n_p$ grows. Both approaches get worse with prompt length, but for different
reasons. Chunking suffers because the chunk supply runs out. Disaggregation suffers because the
prefill fleet grows. The crossover is where the two curves meet.

{{sec:9-practical-example}} finds chunking ahead at 200, 900 and 3200-token prompts, and
disaggregation ahead at 12,000. **The crossover sits inside the range real products work in.**
That is why this is still a live design choice, not a solved one.

One effect that the model leaves out favours disaggregation. {{cite:patel2023splitwise}} showed
that prefill machines and decode machines need not be the same hardware generation. Prefill wants
compute and decode wants memory bandwidth. So a mixed (*heterogeneous*) fleet can buy each phase
exactly what it needs. A comparison that assumes identical machines understates disaggregation
for exactly that reason.

## 7. Internal Mechanics

**What continuous batching needs from the memory system.** Sequences join and leave at any step.
So the KV cache cannot be one solid block of memory per batch (a *contiguous* tensor). The
block-based allocation of {{cite:kwon2023pagedattention}} is what makes continuous batching
buildable. It stores the cache in small fixed-size blocks, like pages in a notebook, that can be
handed out and taken back one at a time. That is why paging and continuous batching arrived
together and are often talked about as one thing. They are separable — paging without continuous
batching still fixes *fragmentation* (wasted gaps in memory). But continuous batching without
paging is impractical.

**Why the step-time floor makes chunking work.** The flatness of $\tau$ (the step time) below the balance point
is not an approximation. It is what "memory-bound" means. The weights are read no matter what. The
arithmetic on 32 tokens and the arithmetic on 295 tokens both finish before the read does. So
chunked prefill is not stealing capacity from decode. It is using capacity that had no other use.

**The chunk cliff in practice.** {{sec:9-practical-example}} shows a 263-token chunk costing
exactly one decode step, and a 512-token chunk costing **1.84×** as much. Some serving stacks set a
default chunk size without looking at the batch size or the hardware. Such a stack will land on
the wrong side of the cliff for some setups. The symptom is decode latency rising when prefill
load rises. That looks like *contention* (too many jobs fighting for the machine), not like a
wrong setting, so it is easy to misdiagnose.

**Why the stall victim is never the cause.** The request whose prompt caused the stall is *waiting
for its own prefill* anyway. To that user, the delay looks like a normal time-to-first-token. The
thirty-two sequences that lost a step see an unexplained pause in their stream of tokens. So the
metric that would reveal the problem — the variation in time between tokens (*inter-token latency
variance*) — shows up on the requests that did nothing wrong. The request that caused it looks
fine.

**Where the scheduler's admission decision sits.** *Admission* is the decision to let a new
request in. Continuous batching makes admission a decision taken every step, rather than once per
batch. That changes what *backpressure* — pushing back on new work when you are full — means.
Under static batching, refusing a request is clean: it simply never entered a batch. Under
continuous batching, a slot always opens within a few steps. So the natural behaviour is to admit
everything and let the batch grow until memory runs out -- and then the failure is the one from
{{eq:batch-times-context-is-the-budget}}, arriving as an error from the memory allocator rather
than as a policy decision. A serving system needs an explicit admission limit, worked out from the
*token-slot budget* (how many tokens of KV cache fit in memory). It needs this precisely because
continuous batching removed the natural limit.

**KV transfer as the cost of disaggregation.** Shipping the cache for a 3200-token prompt means
moving 419 MB. That takes 0.47 ms over a fast interconnect inside a rack, and roughly 6.5 seconds
over a 1 Gb/s network link. The gains reported by {{cite:zhong2024distserve}} assume the fast
case. **Disaggregation is an intra-rack technique** — it works between machines in the same rack.
A design that spans racks must put an explicit price on the transfer.

**Interaction with the length cap.** A *length cap* is a hard limit on how long an answer can be.
Capping generation length raises static-batching utilisation a lot. {{sec:9-practical-example}}
measures a rise from 13.4% to 57.0% with a 280-token cap. That is why deployments without
continuous batching lean on caps. But the cap buys batching efficiency by cutting answers short,
which costs output quality. You should make that trade on purpose, not inherit it from a default.

## 8. Implementation

The first listing measures what static batching wastes on a realistic spread of answer lengths.

```python {tier=A name=cf1}
"""Static batching wastes most of its capacity on a queue of unequal-length jobs.

ch:inf-cpu-gpu established that batching is what makes a GPU worth using. This listing
asks what it costs, and the answer depends entirely on how the batch is formed.

A STATIC batch runs to completion together: every sequence occupies a slot until the
LONGEST one finishes. With generation lengths varying by an order of magnitude, most
slots spend most of their time computing padding
(eq:static-batching-pays-for-the-longest).

CONTINUOUS batching lets a finished sequence leave and a waiting one take its slot
immediately. This listing measures the gap, and finds it is larger than the length
variation alone suggests.
"""
import math

# Generation length distribution: mostly short, occasionally very long.
# (length in tokens, share of requests)
LENGTHS = [
    (40, 0.31),
    (110, 0.27),
    (280, 0.21),
    (700, 0.13),
    (1800, 0.06),
    (4200, 0.02),
]
BATCHES = [1, 4, 8, 16, 32, 64]
STEP_MS = 18.0        # time for one decode step across the batch

mean_len = sum(l * p for l, p in LENGTHS)
print("Generation length distribution.")
print()
print(f"{'length':>10}{'share':>9}{'cumulative':>13}")
print("-" * 34)
c = 0.0
for l, p in LENGTHS:
    c += p
    print(f"{l:>10}{p:>9.0%}{c:>13.0%}")
print()
print(f"mean {mean_len:.0f} tokens, max {LENGTHS[-1][0]} tokens, "
      f"ratio {LENGTHS[-1][0] / LENGTHS[0][0]:.0f}x")


def expected_max(n):
    """E[max of n independent draws] from the length distribution."""
    total = 0.0
    prev = 0.0
    cum = 0.0
    for l, p in LENGTHS:
        cum += p
        total += l * (cum ** n - prev)
        prev = cum ** n
    return total


print()
print()
print("Static batching: every slot is held until the LONGEST sequence in the")
print("batch finishes. Useful work is the sum of lengths; paid work is batch")
print("size times the maximum.")
print()
print(f"{'batch':>8}{'E[max len]':>13}{'useful tokens':>16}"
      f"{'paid slots':>13}{'utilisation':>14}")
print("-" * 66)
static = {}
for b in BATCHES:
    emax = expected_max(b)
    useful = b * mean_len
    paid = b * emax
    static[b] = (emax, useful, paid, useful / paid)
    print(f"{b:>8}{emax:>13.0f}{useful:>16.0f}{paid:>13.0f}"
          f"{useful / paid:>14.1%}")

print()
print()
print("What that does to throughput. A step serves the whole batch, so throughput")
print("is batch size over step time -- but only for slots doing real work.")
print()
print(f"{'batch':>8}{'nominal tok/s':>16}{'effective tok/s':>18}"
      f"{'vs batch 1':>13}")
print("-" * 57)
eff_static = {}
for b in BATCHES:
    nominal = b / (STEP_MS / 1000.0)
    effective = nominal * static[b][3]
    eff_static[b] = (nominal, effective)
    print(f"{b:>8}{nominal:>16.0f}{effective:>18.0f}"
          f"{effective / eff_static[1][1]:>12.1f}x")

print()
print()
print("Continuous batching: a finished sequence leaves and a queued one takes")
print("its slot on the next step. Every slot is always doing real work.")
print()
print(f"{'batch':>8}{'static tok/s':>15}{'continuous tok/s':>19}"
      f"{'gain':>9}{'utilisation':>14}")
print("-" * 66)
cont = {}
for b in BATCHES:
    continuous = b / (STEP_MS / 1000.0)
    cont[b] = continuous
    print(f"{b:>8}{eff_static[b][1]:>15.0f}{continuous:>19.0f}"
          f"{continuous / eff_static[b][1]:>8.1f}x{1.0:>14.1%}")

print()
print()
print("Where the gap comes from: it grows with batch size, because E[max] grows")
print("with the number of draws while the mean does not.")
print()
print(f"{'batch':>8}{'E[max]/mean':>15}{'static util':>14}{'gap':>9}")
print("-" * 48)
for b in BATCHES:
    print(f"{b:>8}{static[b][0] / mean_len:>15.2f}{static[b][3]:>14.1%}"
          f"{cont[b] / eff_static[b][1]:>8.1f}x")

print()
print()
print("The same comparison against a tighter length distribution -- what happens")
print("if you cap generation length.")
print()
print(f"{'cap':>8}{'mean len':>11}{'E[max] at b=32':>17}"
      f"{'static util':>14}{'continuous gain':>18}")
print("-" * 70)
caps = {}
for cap in (4200, 1800, 700, 280):
    sub = [(min(l, cap), p) for l, p in LENGTHS]
    m = sum(l * p for l, p in sub)
    total = 0.0
    prev = 0.0
    cum = 0.0
    for l, p in sub:
        cum += p
        total += l * (cum ** 32 - prev)
        prev = cum ** 32
    util = m / total
    caps[cap] = (m, total, util)
    print(f"{cap:>8}{m:>11.0f}{total:>17.0f}{util:>14.1%}{1.0 / util:>17.1f}x")

print()
print()
print("And the latency side, which is what static batching is usually defending.")
print("A request arriving mid-batch must wait for the batch to finish forming.")
print()
print(f"{'batch':>8}{'static wait ms':>17}{'continuous wait ms':>21}"
      f"{'saved':>10}")
print("-" * 58)
ARRIVAL_RATE = 22.0     # requests per second
wait = {}
for b in BATCHES:
    # Static: wait to fill the batch, then wait for the previous batch to drain.
    fill = (b - 1) / (2.0 * ARRIVAL_RATE) * 1000.0
    drain = static[b][0] * STEP_MS
    sw = fill + drain
    # Continuous: wait only for a slot to free, on average one sequence's length
    # divided by the batch size.
    cw = mean_len * STEP_MS / b
    wait[b] = (sw, cw)
    print(f"{b:>8}{sw:>17.0f}{cw:>21.0f}{sw - cw:>10.0f}")

print(f"""
The length distribution is the whole problem. The mean generation is
{mean_len:.0f} tokens and the longest is {LENGTHS[-1][0]} --
{LENGTHS[-1][0] / mean_len:.0f} times the mean, arriving on {LENGTHS[-1][1]:.0%} of
requests.

Under static batching that {LENGTHS[-1][1]:.0%} sets the cost of the whole batch. At
batch {32} the expected maximum length is {static[32][0]:.0f} tokens against a mean of
{mean_len:.0f}, so every one of {32} slots is held for {static[32][0]:.0f} steps while
the average sequence needs {mean_len:.0f} -- a utilisation of
**{static[32][3]:.1%}** (eq:static-batching-pays-for-the-longest).

**Nearly nine tenths of the capacity is computing padding.** Not idle -- computing,
on real silicon, at full power, producing nothing.

The throughput table converts that into the number that matters. Nominal throughput at
batch {32} is {eff_static[32][0]:.0f} tokens a second; effective is
{eff_static[32][1]:.0f}. The gap is exactly the utilisation, and it is why a
benchmark run on equal-length sequences reports numbers a real deployment never sees.

Continuous batching closes it by construction. When a sequence finishes, its slot goes
to a waiting request on the next step, so utilisation is {1.0:.0%} and throughput is
the nominal figure. At batch {32} that is **{cont[32] / eff_static[32][1]:.1f} times**
static batching, for the same hardware and the same requests.

The gap table shows the shape, and it is the uncomfortable one. E[max]/mean rises with
batch size -- {static[4][0] / mean_len:.2f} at batch {4},
{static[64][0] / mean_len:.2f} at batch {64} -- because the maximum of more draws
reaches further into the tail. So **static batching gets worse exactly as you batch
harder**, which is the same shape ch:inf-cpu-gpu found for KV traffic and
ch:sd-retrieval-agents found for fan-out.

At batch {64} static batching achieves {static[64][3]:.1%} utilisation and continuous
batching is {cont[64] / eff_static[64][1]:.1f} times better. The gain is not a
constant factor; it grows with the thing you want to increase.

The cap table is the other lever, and it is worth pricing because teams reach for it.
Capping generation at {280} tokens raises static utilisation from
{caps[4200][2]:.1%} to {caps[280][2]:.1%} -- most of the way to continuous batching's
{1.0:.0%} -- at the cost of truncating every request that needed more.

**Capping length is a way of buying batching efficiency with output quality**, and the
table says how much of each. It is the right trade for some surfaces and a silent
semantic failure for others, which is ch:sd-architecture's missing instrument
appearing in a serving configuration.

The last table addresses the argument static batching usually gets defended with:
predictable latency. It does not survive. At batch {32}, static batching makes a
request wait {wait[32][0]:.0f}ms -- {31 / (2.0 * ARRIVAL_RATE) * 1000.0:.0f}ms to fill
the batch plus {static[32][0] * STEP_MS:.0f}ms to drain it -- against
{wait[32][1]:.0f}ms for continuous batching, a factor of
{wait[32][0] / wait[32][1]:.0f}.

Static batching is worse on throughput AND worse on latency. **The only thing it is
better at is being simple to implement**, which is a real advantage and the reason it
persists, but it should be chosen knowingly rather than inherited.""")
```

## 9. Practical Example

Take a generation length distribution that spans 40 to 4200 tokens, with a mean of 384:

```
   batch   E[max len]   useful tokens   paid slots   utilisation
------------------------------------------------------------------
       1          384             384          384        100.0%
       4         1015            1536         4059         37.8%
       8         1528            3071        12222         25.1%
      16         2163            6142        34615         17.7%
      32         2866           12285        91717         13.4%
      64         3536           24570       226305         10.9%
```

At batch 32 the expected maximum is **2866** tokens, against a mean of **384**. So utilisation is
**13.4%** ({{eq:static-batching-pays-for-the-longest}}). In plain words: every slot is held for
the length of the longest answer, but the typical answer needs only about a seventh of that.
**Nearly nine tenths of the capacity is computing padding.**

```
   batch   static tok/s   continuous tok/s     gain   utilisation
------------------------------------------------------------------
       1             56                 56     1.0x        100.0%
       4             84                222     2.6x        100.0%
       8            112                444     4.0x        100.0%
      16            158                889     5.6x        100.0%
      32            238               1778     7.5x        100.0%
      64            386               3556     9.2x        100.0%
```

Continuous batching does **7.5×** as much useful work as static batching at batch 32, and **9.2×**
at batch 64. **The gain grows with the thing you want to increase**
({{eq:continuous-batching-gain-grows}}). That is because E[max]/mean — the length of the longest
answer divided by the average — rises from 2.64 at batch 4 to 9.21 at batch 64.

Capping length is the other lever you can pull:

```
     cap   mean len   E[max] at b=32   static util   continuous gain
----------------------------------------------------------------------
    4200        384             2866         13.4%              7.5x
    1800        336             1723         19.5%              5.1x
     700        248              700         35.4%              2.8x
     280        160              280         57.0%              1.8x
```

A 280-token cap takes static utilisation from **13.4%** to **57.0%**. That is most of the way to
continuous batching. But it gets there by cutting off every request that needed more than 280
tokens. **Capping buys batching efficiency with output quality.**

People sometimes defend static batching on latency. That defence does not survive either. At
batch 32, static batching makes a request wait **52,295 ms**: 705 ms to fill the batch plus
51,591 ms to drain it. Continuous batching makes it wait **216 ms**. That is a factor of **242**
— roughly fifty-two seconds against a fifth of a second. Static batching is worse on throughput
*and* worse on latency. Its only advantage is that it is simpler to build.

The second listing turns to phase interference.

```python {tier=A name=cf2}
"""Prefill and decode interfere, and there are two opposite fixes.

Continuous batching solves the unequal-length problem. It does not solve a second one:
a prefill and a decode want completely different things from the same step.

Prefill is compute-bound and long; decode is memory-bound and short. Put a whole
prefill in a step and every decode sharing that step waits for it, so one large prompt
stalls every sequence in flight (eq:prefill-stalls-decode).

There are two known fixes and they are opposites. cite:agrawal2023sarathi CHUNKS the
prefill so each step carries a small piece alongside the decodes -- exploiting the fact
that a decode step has idle compute, which ch:inf-cpu-gpu measured. cite:zhong2024distserve
and cite:patel2023splitwise SEPARATE the phases onto different machines entirely.

This listing measures both against the same workload and finds neither dominates.
"""
import math

# From ch:inf-cpu-gpu: a step is max(weight traffic / bandwidth, FLOPs / peak).
WEIGHT_BYTES = 14.0e9
BANDWIDTH = 3.35e12
PEAK = 9.89e14
PARAMS = 7.0e9
BALANCE = PEAK / BANDWIDTH        # tokens per step to become compute-bound

PROMPTS = [200, 900, 3200, 12000]
BATCH = 32
PREFILL_RATE = 8.0                # prefills arriving per second
DECODE_MACHINES = 8.0


def step_ms(tokens):
    """Milliseconds for one step carrying `tokens` tokens of work."""
    t_mem = WEIGHT_BYTES / BANDWIDTH
    t_flop = 2.0 * PARAMS * tokens / PEAK
    return max(t_mem, t_flop) * 1000.0


DECODE_MS = step_ms(BATCH)
print("A step costs max(weight traffic / bandwidth, FLOPs / peak).")
print("Weights fix the floor at %.1f ms; compute overtakes it past %.0f tokens."
      % (WEIGHT_BYTES / BANDWIDTH * 1000.0, BALANCE))
print()
print(f"{'tokens in step':>16}{'step ms':>10}{'bound by':>12}"
      f"{'headroom to balance':>22}")
print("-" * 62)
for t in (32, 96, 200, 295, 400, 900):
    b = "memory" if t < BALANCE else "compute"
    print(f"{t:>16}{step_ms(t):>10.2f}{b:>12}"
          f"{max(0, BALANCE - t):>22.0f}")

print()
print("A decode step at batch %d carries %d tokens and is memory-bound, so"
      % (BATCH, BATCH))
print("%.0f tokens of compute headroom sit idle every step." % (BALANCE - BATCH))

print()
print()
print("Colocated and unchunked: a prefill runs as its own step.")
print()
print(f"{'prompt tokens':>15}{'prefill ms':>13}{'decode steps lost':>20}"
      f"{'tokens lost':>14}")
print("-" * 64)
stall = {}
for p in PROMPTS:
    ms = step_ms(p)
    steps = ms / DECODE_MS
    stall[p] = (ms, steps, steps * BATCH)
    print(f"{p:>15}{ms:>13.1f}{steps:>20.1f}{steps * BATCH:>14.0f}")

print()
print()
print("Sustained decode throughput at %.1f prefills per second." % PREFILL_RATE)
print()
ideal = BATCH / (DECODE_MS / 1000.0)
print(f"{'prompt tokens':>15}{'prefill duty':>15}{'decode tok/s':>15}"
      f"{'vs ideal':>11}")
print("-" * 58)
colocated = {}
for p in PROMPTS:
    duty = min(0.99, step_ms(p) / 1000.0 * PREFILL_RATE)
    tp = ideal * (1.0 - duty)
    colocated[p] = (duty, tp)
    print(f"{p:>15}{duty:>15.1%}{tp:>15.0f}{tp / ideal:>11.1%}")

print()
print()
print("Chunked prefill: put a chunk of prefill INTO a decode step, using the")
print("idle compute. A step of batch+chunk tokens costs the same as a step of")
print("batch tokens, as long as the total stays under the balance point.")
print()
print(f"{'chunk':>8}{'tokens/step':>14}{'step ms':>10}{'vs decode-only':>17}"
      f"{'prefill tok/step':>19}")
print("-" * 70)
CHUNKS = [64, 128, 256, 263, 512, 1024]
chunkcost = {}
for k in CHUNKS:
    ms = step_ms(BATCH + k)
    chunkcost[k] = ms
    print(f"{k:>8}{BATCH + k:>14}{ms:>10.2f}{ms / DECODE_MS:>16.2f}x"
          f"{k:>19}")

print()
print()
print("Choosing the chunk at the balance point, so prefill is free.")
print()
FREE_CHUNK = int(BALANCE - BATCH)
print(f"free chunk size: {FREE_CHUNK} tokens (batch {BATCH} + chunk = "
      f"{BATCH + FREE_CHUNK} tokens, balance {BALANCE:.0f})")
print()
print(f"{'prompt tokens':>15}{'chunks needed':>16}{'steps to prefill':>19}"
      f"{'decode tok/s':>15}{'vs ideal':>11}")
print("-" * 78)
chunked = {}
for p in PROMPTS:
    n_chunks = int(math.ceil(p / float(FREE_CHUNK)))
    # Each chunk rides a step that was happening anyway, at no extra step time.
    # The only cost is that prefill capacity is bounded by steps per second.
    steps_per_sec = 1000.0 / step_ms(BATCH + FREE_CHUNK)
    chunks_needed_per_sec = PREFILL_RATE * n_chunks
    if chunks_needed_per_sec <= steps_per_sec:
        eff = step_ms(BATCH + FREE_CHUNK)
    else:
        # Demand exceeds what free chunks can carry; the excess costs real time.
        excess = chunks_needed_per_sec - steps_per_sec
        eff = step_ms(BATCH + FREE_CHUNK) * (1.0 + excess / steps_per_sec)
    tp = BATCH / (eff / 1000.0)
    chunked[p] = (n_chunks, eff, tp)
    print(f"{p:>15}{n_chunks:>16}{n_chunks:>19}{tp:>15.0f}{tp / ideal:>11.1%}")

print()
print()
print("Disaggregated: prefill runs on separate machines. Decode machines never")
print("see a prefill, but the KV cache must be shipped between them.")
print()
KV_PER_TOKEN_MB = 0.131
LINK_GB_S = 900.0
print(f"KV per prompt token: {KV_PER_TOKEN_MB:.3f} MB, link {LINK_GB_S:.0f} GB/s")
print()
print(f"{'prompt tokens':>15}{'KV to ship MB':>16}{'ship ms':>10}"
      f"{'decode tok/s':>15}{'vs ideal':>11}")
print("-" * 68)
disagg = {}
for p in PROMPTS:
    kv_mb = p * KV_PER_TOKEN_MB
    ship_ms = kv_mb / (LINK_GB_S * 1000.0) * 1000.0
    disagg[p] = (kv_mb, ship_ms, ideal)
    print(f"{p:>15}{kv_mb:>16.1f}{ship_ms:>10.2f}{ideal:>15.0f}"
          f"{1.0:>11.1%}")

print()
print()
print("Machines required, since disaggregation buys its throughput with hardware.")
print()
print(f"{'prompt tokens':>15}{'prefill machines':>19}{'total machines':>17}"
      f"{'vs colocated':>15}")
print("-" * 68)
fleet = {}
for p in PROMPTS:
    load = step_ms(p) / 1000.0 * PREFILL_RATE
    fleet[p] = load
    print(f"{p:>15}{load:>19.2f}{DECODE_MACHINES + load:>17.2f}"
          f"{(DECODE_MACHINES + load) / DECODE_MACHINES:>14.2f}x")

print()
print()
print("Throughput per machine -- the comparison that decides it.")
print()
print(f"{'prompt tokens':>15}{'colocated':>12}{'chunked':>11}"
      f"{'disaggregated':>16}{'best':>16}")
print("-" * 72)
winner = {}
for p in PROMPTS:
    co = colocated[p][1] / DECODE_MACHINES
    ch = chunked[p][2] / DECODE_MACHINES
    di = disagg[p][2] / (DECODE_MACHINES + fleet[p])
    opts = {"colocated": co, "chunked": ch, "disaggregated": di}
    best = max(opts, key=lambda k: opts[k])
    winner[p] = (co, ch, di, best)
    print(f"{p:>15}{co:>12.0f}{ch:>11.0f}{di:>16.0f}{best:>16}")

print(f"""
The headroom table is the mechanism, and it comes straight from ch:inf-cpu-gpu. A step
is bound by weights until it carries {BALANCE:.0f} tokens. A decode step at batch
{BATCH} carries {BATCH} -- so **{BALANCE - BATCH:.0f} tokens of compute capacity sit
idle in every decode step the system runs.**

That idle capacity is what cite:agrawal2023sarathi spends. A step carrying
{BATCH} decodes plus a {FREE_CHUNK}-token prefill chunk takes
{chunkcost[263] if 263 in chunkcost else step_ms(BATCH + FREE_CHUNK):.2f}ms against a
decode-only step's {DECODE_MS:.2f}ms -- **the same time**, because both are still
memory-bound. The prefill is genuinely free until the balance point, and expensive
immediately after: a {512}-token chunk costs
{chunkcost[512] / DECODE_MS:.2f} times a decode step.

**Chunk size is not a tuning parameter with a smooth curve. It has a cliff at the
balance point**, and the correct value is {FREE_CHUNK} tokens for this batch --
computed, not searched.

The stall table shows what happens without that. A {PROMPTS[2]}-token prompt runs as
its own step costing {stall[PROMPTS[2]][0]:.1f}ms, which is
{stall[PROMPTS[2]][1]:.1f} decode steps during which every one of {BATCH} sequences
produces nothing. **One prompt costs {stall[PROMPTS[2]][2]:.0f} tokens other users were
waiting for** (eq:prefill-stalls-decode), and the victim is never the request that
caused it.

The duty table turns that into sustained throughput: at {PROMPTS[2]}-token prompts,
prefill occupies {colocated[PROMPTS[2]][0]:.1%} of step time and decode falls to
{colocated[PROMPTS[2]][1] / ideal:.1%} of ideal. At {PROMPTS[3]} tokens the device is
{colocated[PROMPTS[3]][0]:.0%} prefill. **A colocated server with long prompts is a
prefill server that occasionally decodes.**

Chunking recovers most of it: {chunked[PROMPTS[2]][2] / ideal:.1%} of ideal at
{PROMPTS[2]} tokens against colocated's {colocated[PROMPTS[2]][1] / ideal:.1%}, and
{chunked[PROMPTS[3]][2] / ideal:.1%} at {PROMPTS[3]} tokens against
{colocated[PROMPTS[3]][1] / ideal:.1%}.

Disaggregation recovers all of it -- decode machines run at {1.0:.0%} by construction --
at the cost of shipping {disagg[PROMPTS[2]][0]:.1f} MB per {PROMPTS[2]}-token prompt,
taking {disagg[PROMPTS[2]][1]:.2f}ms over a fast link. That is cheap, and it is cheap
**only over a fast link**; the same design across a datacentre network is a different
calculation entirely.

The per-machine table is the honest comparison, because disaggregation buys its
{1.0:.0%} by adding hardware. At {PROMPTS[0]} tokens the winner is
{winner[PROMPTS[0]][3]}; at {PROMPTS[3]} tokens it is {winner[PROMPTS[3]][3]}.

**Neither approach dominates**, and the crossover sits inside the range real products
operate in. The choice turns on three things these tables make explicit: prompt length,
interconnect speed, and whether the fleet can be heterogeneous at all --
cite:patel2023splitwise's contribution being precisely that prefill and decode machines
need not be the same generation, which this listing's uniform-machine model cannot
express and which moves the comparison in disaggregation's favour.

A design review that presents either as settled has skipped the measurement.""")
```

From the arithmetic in {{ch:inf-cpu-gpu}}, a step's time stays flat until the balance point:

```
  tokens in step   step ms    bound by   headroom to balance
--------------------------------------------------------------
              32      4.18      memory                   263
              96      4.18      memory                   199
             200      4.18      memory                    95
             295      4.18      memory                     0
             400      5.66     compute                     0
             900     12.74     compute                     0
```

**A decode step at batch 32 leaves 263 tokens of compute capacity idle, every step.** The
hardware could process 295 tokens in the time it spends reading the weights, but only 32 are
being decoded.

Without chunking, a prefill runs as its own step:

```
  prompt tokens   prefill ms   decode steps lost   tokens lost
----------------------------------------------------------------
            200          4.2                 1.0            32
            900         12.7                 3.0            98
           3200         45.3                10.8           347
          12000        169.9                40.6          1301
```

A 3200-token prompt costs **347 tokens** that other users were waiting for
({{eq:prefill-stalls-decode}}). A 12,000-token prompt costs **1301**.

At 8 prefills per second, decode throughput falls to **63.8%** of the ideal with 3200-token
prompts, and to **1.0%** with 12,000-token prompts. In plain words: **a colocated server with long
prompts is a prefill server that occasionally decodes.** (*Colocated* means prefill and decode
share the same machines.)

Here is the chunk cliff:

```
   chunk   tokens/step   step ms   vs decode-only   prefill tok/step
----------------------------------------------------------------------
      64            96      4.18            1.00x                 64
     128           160      4.18            1.00x                128
     256           288      4.18            1.00x                256
     263           295      4.18            1.00x                263
     512           544      7.70            1.84x                512
    1024          1056     14.95            3.58x               1024
```

A 263-token chunk is **free**. A 512-token chunk costs **1.84×** a decode step
({{eq:chunk-size-has-a-cliff}}). **Chunk size is computed, not searched:**
$k^\star = 295 - 32 = 263$. That is the balance point minus the batch size.

```mermaid {#fig:chunkcliff caption="Step time is flat below the balance point, so a prefill chunk sized to the idle headroom rides a decode step at no cost. Past the balance point every additional token is paid in full."}
flowchart LR
  A["decode step<br/>32 tokens, 4.18ms"] --> B["add 263 prefill tokens"]
  B --> C["295 tokens, 4.18ms<br/>still memory-bound"]
  C --> D["prefill is FREE"]
  A --> E["add 512 prefill tokens"]
  E --> F["544 tokens, 7.70ms<br/>compute-bound"]
  F --> G["1.84x a decode step"]
```

And here is the comparison that decides it — throughput **per machine**:

```
  prompt tokens   colocated    chunked   disaggregated            best
------------------------------------------------------------------------
            200         925        957             953         chunked
            900         860        957             945         chunked
           3200         610        957             916         chunked
          12000          10        622             818   disaggregated
```

**Neither dominates.** Chunking wins up to 3200 tokens. Disaggregation wins at 12,000, where the
chunk supply runs out: 46 chunks per prefill at 8 prefills a second needs more chunk space than
the steps can offer. The crossover sits inside the range real products work in. The
mixed-hardware result of {{cite:patel2023splitwise}} — which this model, with identical machines,
cannot express — moves it further in disaggregation's favour.

## 10. Production Considerations

Use continuous batching. The gain is **7.5×** at batch 32 on this length distribution, and it
grows with batch size. There is no setup in which static batching is the better choice on merit.

Compute the chunk size rather than tuning it: $k^\star = F/B - m$. That is peak compute divided by
memory bandwidth, minus the batch size. Recompute it whenever the hardware or the usual batch size
changes, because it depends on both.

Measure your own generation length distribution. Publish E[max]/mean at your batch size. That
ratio predicts the benefit of continuous batching exactly. It is also the number that explains
why a vendor's reported gain does or does not show up for you.

Monitor inter-token latency variance on requests that are *not* in prefill. That is where prefill
stalls show up. No metric on the request that caused the stall will reveal them.

Choose between chunking and disaggregation by comparing per machine, at your own prompt length
distribution, not by comparing throughput. Raw throughput always favours disaggregation, because
disaggregation buys throughput by adding machines.

Price the KV transfer on the interconnect you actually have. At 419 MB per 3200-token prompt,
disaggregation is an intra-rack technique. Across a slow link, the arithmetic reverses.

Work out the admission limit from the token-slot budget and enforce it explicitly. Continuous
batching removes the natural backpressure that batch boundaries used to give. Without a
replacement, the system keeps admitting requests until it runs out of memory.

Treat generation length caps as a quality decision that happens to have a throughput reason.
Record which product surfaces they apply to. Under continuous batching the throughput reason
mostly disappears, so caps left over from the static-batching era should be looked at again.

## 11. Common Mistakes

**Benchmarking on equal-length sequences.** This reports a headline throughput that a real
deployment never sees. The gap is exactly the utilisation loss the benchmark assumed away.

**Tuning chunk size by search.** The cost has a cliff, not a smooth curve. Compute the value.

**Comparing chunking and disaggregation on throughput.** Disaggregation buys throughput by adding
machines. Compare per machine.

**Blaming prefill stalls on contention.** Stalls come from a scheduling decision. The metric that
reveals them sits on the wrong requests — the innocent ones.

**Keeping a length cap after moving to continuous batching.** The cap's throughput reason was
static batching's utilisation problem, which is now gone.

**Assuming a vendor's continuous-batching gain carries over.** That gain is E[max]/mean for
*their* distribution at *their* batch size, not yours.

## 12. Failure Modes

**Crossing the chunk cliff after a batch increase.** Raising the batch size lowers $k^\star$. A
fixed chunk setting then silently crosses the cliff, and decode latency rises.

**Running out of chunk supply with long prompts.** Many chunks per prefill, at a high arrival
rate, need more than the free space the steps offer. Chunking then slides back toward colocated
behaviour, without anyone changing a setting.

**Head-of-line blocking from a path that skips chunking.** *Head-of-line blocking* is when one
slow item at the front holds up everything behind it. Suppose one code path bypasses chunking —
a priority request, an admin endpoint, or a batch job using a different client. It brings back the
full stall for every sequence in flight. It happens just rarely enough to be blamed on load.

**KV transfer over the wrong link.** Disaggregation deployed across racks pays seconds instead of
milliseconds. Users see it as an unexplained slow time-to-first-token.

**Starvation under continuous batching.** A steady stream of short sequences can push long ones
back again and again, forever. A throughput win becomes a fairness failure — the *liveness*
problem (some work never getting done) that {{ch:sd-async}} flagged.

**Unlimited admission.** With no batch boundary to push back, the scheduler admits requests until
the token-slot budget is used up. The failure then shows up as a memory-allocator error, not as
the capacity decision it really is.

## 13. Alternatives

**Static batching with tight length bucketing.** Group sequences by predicted length, so each
batch holds similar lengths. This gets back much of the lost utilisation without the building
cost of continuous batching. It only works if the length prediction is good.

**Priority-aware continuous batching.** Reserve some slots for traffic where speed matters, so
long generations cannot fill the whole batch. This deals with the starvation failure at the cost
of some utilisation. The reservation is the same kind of per-surface decision that
{{ch:sd-routing-caching}} made about cache thresholds.

**Prefill-only and decode-only pools without full disaggregation.** Send requests to different
groups by phase within one fleet, rather than across two separate fleets. This captures some of
the benefit without the KV transfer.

**Speculative decoding.** This raises the number of tokens produced per step. By
{{eq:chunk-size-has-a-cliff}}, it uses the same spare compute that chunking uses. So the two
compete for one resource and should be tuned together.

**Do nothing, at low load.** At batch 1, static and continuous batching are identical. A lightly
loaded deployment gains nothing from either. The extra complexity is only worth it where the
batch is real. A team serving a handful of users at once is better served by a smaller model or
a cheaper device than by a clever scheduler.

## 14. Evaluation

Report utilisation, not just throughput. Headline throughput times utilisation is what users
actually get. Only that product is meaningful.

Benchmark on your own length distribution and report E[max]/mean next to the result. A throughput
number without the distribution it was measured on cannot be compared to anything.

Measure inter-token latency percentiles, not just time-to-first-token and total time. Prefill
stalls live entirely in the gaps between tokens.

Test the chunk setting at the batch size you really run, and test again after any batch change.
The cliff moves when the batch does.

For disaggregation, measure the KV transfer time on the real interconnect, with real concurrent
traffic. Do not work it out from the link's rated bandwidth.

## 15. Advanced Concepts

The expected-maximum model treats generation lengths as independent of each other. They are not.
Requests arrive in related bursts. For example, a document-summary feature produces several long
generations together. Correlated lengths make static batching *worse* than the independent model
predicts. A batch is then more likely to be all-long or all-short than in the independent case,
and the all-long batches are the expensive ones.

The chunk cliff analysis assumes the balance point is a sharp threshold. Real *kernels* (the
low-level GPU programs that do the maths) have a transition zone. As the token count nears the
balance point, the achieved bandwidth and the achieved FLOP/s both fall short of their peaks. How
much depends on details such as *tiling* and *occupancy* — how the work is cut up and how fully
the GPU's cores are kept busy. The practical result: the $k^\star$ you compute from datasheet
numbers is an upper bound. A small safety margin — chunking at 80% of $k^\star$ — costs little and
keeps you off the cliff even if your measurements are a bit wrong.

The disaggregation model also assumes you can size prefill machines and decode machines
separately. That only holds if the ratio between prefill load and decode load is stable. It is
not. A product whose users switch from short questions to document uploads changes the ratio
within a day. A fleet split 8:1 for one mix is wrong for the other. Chunking has no such exposure
-- the same machines serve whatever mix arrives -- and that is a real operational advantage that
does not show up in any throughput comparison. **Disaggregation trades flexibility for peak
efficiency.** That trade is worth naming, because you can measure the efficiency in a benchmark,
but you only measure the flexibility during an incident.

There is an unexplored way to combine chunking with continuous batching's slot management. The
spare compute a chunk uses depends on how full the batch is *right now*. Under continuous
batching, that changes every step. So $k^\star$ is not constant while the system runs. It is
$I^\star - m_t$, where $m_t$ is the batch size at that instant. A scheduler that sized chunks on
the fly, against the current batch, would get more free prefill than a fixed chunk size. As far as
the author knows, no published system does this.

## 16. Connection to Previous Chapters

{{eq:batch-is-the-mechanism-not-an-optimisation}} from {{ch:inf-cpu-gpu}} said the batch is what
makes the hardware worth using. This chapter says what stops the batch from being full. Both
answers are about scheduling.

{{eq:decode-is-bandwidth-bound}} is what makes {{eq:chunk-size-has-a-cliff}} work. The idle compute
that chunking spends exists precisely because decode is memory-bound.

{{eq:variance-not-mean-drives-wait}} from {{ch:sd-async}} and
{{eq:static-batching-pays-for-the-longest}} use the same expected-maximum arithmetic — one in a
queue, the other in a batch.

{{eq:batch-times-context-is-the-budget}} from {{ch:inf-gpu-memory}} sets the upper limit on the
batch. This chapter works out how much of that limit you can actually use.

## 17. Exercises

1. Pick a length distribution. Compute E[max]/mean at batch 8, 32 and 128. What
   continuous-batching gain does that predict?

2. Work out $k^\star$ for a device with 400 TFLOP/s of compute and 1.6 TB/s of memory bandwidth,
   at batch 48. How much does it change if the batch doubles?

3. Extend the first listing so that lengths are correlated within a batch. How much worse does
   static batching get?

4. Find the prompt length at which the chunk supply runs out, for a given arrival rate and
   $k^\star$. Compare it with the crossover in the listing.

5. Model chunk sizes that change with the current batch occupancy. How much extra free prefill
   does that capture?

## 18. Interview Questions

1. Our GPU shows 100% utilisation, yet our throughput is a seventh of the vendor's benchmark.
   Explain.

2. Why does static batching get worse as you increase the batch size?

3. A user reports their token stream pausing for half a second. What would you look at?

4. What chunk size should we use for prefill, and how did you get it?

5. Should we chunk or disaggregate? What do you need to know to answer?

6. We switched to continuous batching, and now we get occasional out-of-memory errors under load
   we used to handle. What changed, and what is missing?

## 19. Research Questions

1. How much extra free prefill do you get by sizing chunks against the current batch occupancy,
   and is the added scheduling complexity worth it?

2. How correlated are generation lengths within a burst of arrivals, and what does that do to the
   expected-maximum model?

3. What fairness policy for continuous batching limits the starvation of long generations without
   costing much utilisation?

4. Where exactly is the crossover between chunking and disaggregation on mixed-hardware fleets,
   where the result of {{cite:patel2023splitwise}} applies?

## 20. Chapter Summary

Static batching holds every slot until the longest sequence finishes. So utilisation is
$\bar{L}/\mathbb{E}[\max]$ ({{eq:static-batching-pays-for-the-longest}}) — the average length
divided by the expected longest. That is **13.4%** at batch 32 on a distribution spanning 40 to
4200 tokens. Nearly nine tenths of the capacity computes padding.

It gets worse as you batch harder: from **37.8%** at batch 4 down to **10.9%** at batch 64. So the
gain from continuous batching *grows*, from **2.6×** to **9.2×**
({{eq:continuous-batching-gain-grows}}). Static batching is also worse on latency: **52,295 ms**
against **216 ms** at batch 32.

Prefill and decode interfere. A 3200-token prefill run as its own step costs **347 tokens** that
other users were waiting for. At 8 prefills a second, decode falls to **63.8%** of the ideal
({{eq:prefill-stalls-decode}}).

Because a decode step is memory-bound, **263 tokens of compute headroom sit idle every step**. A
chunk of that size rides along for free. A 512-token chunk costs **1.84×** a step
({{eq:chunk-size-has-a-cliff}}). You compute chunk size as $F/B - m$; you do not search for it.

Chunking and disaggregation are opposite fixes, and **neither dominates**. Per machine, chunking
wins at 200, 900 and 3200-token prompts, and disaggregation wins at 12,000.

Both halves of this chapter describe capacity that already exists but is not being used. One is
slots held by finished sequences. The other is arithmetic units sitting idle during a memory-bound
step. You do not get either back by buying anything. You get them back by scheduling — deciding
what fills a slot and what rides along in a step. That is why the biggest serving gains of the
last few years came from systems work, not from new chips.

It is also why the gains vary so much between deployments. A system that already runs short,
similar-length generations at a low batch size has little idle capacity to recover. It will
measure almost nothing from either technique. The published numbers are real, but they are
properties of a workload. The first question to ask about any of them is: what distribution were
they measured on?

Carry forward: **the batch's problem is scheduling, not hardware**, and **compute the chunk size —
it has a cliff, not a curve**.

## 21. Further Reading

- {{cite:kwon2023pagedattention}} — the paging that makes continuous batching possible to build.
- {{cite:agrawal2023sarathi}} — chunked prefill: mixing the two phases.
- {{cite:zhong2024distserve}} — disaggregation: separating the two phases, measured as *goodput*
  (useful throughput) under two latency limits.
- {{cite:patel2023splitwise}} — mixed-hardware fleets, the effect this chapter's model cannot
  express.
