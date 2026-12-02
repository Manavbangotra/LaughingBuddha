---
id: inf-gpu-memory
number: 198
part: XXIII
tier: full
status: draft
requires: [decode-is-bandwidth-bound, kv-traffic-overtakes-weights,
           batch-is-the-mechanism-not-an-optimisation, access-shape-decides-the-store]
provides: [roofline-has-multiple-ridges, tier-crossing-has-a-ceiling,
           batch-times-context-is-the-budget, cache-quantisation-is-the-larger-lever]
citations: [dao2022flash, kwon2023pagedattention, pope2022inference,
            rajbhandari2020zero]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Build a multi-tier *roofline*. A roofline is a chart of the fastest speed a device can
  reach for a given amount of maths per byte. You will say which memory tier (layer) an
  operation is really limited by.
- Explain FlashAttention as moving traffic from one memory tier to another, not as cutting
  the arithmetic. You will also state the ceiling that limits any optimisation of this kind.
- Compute the batch-times-context frontier for a device. You will show why maximum batch
  and maximum context are really one setting, not two.
- Separate weight quantisation from KV-cache quantisation, and say which one buys more
  serving capacity. (*Quantisation* means storing numbers in fewer bits.)
- Put a number on what memory fragmentation costs, and so on what paging gets back.

## 2. Why This Matters

{{ch:inf-cpu-gpu}} used a single balance point and got the shape of the problem right.
This chapter corrects two simplifications in it. Both corrections change real decisions.

The first correction: there is not just one roofline. A current datacentre GPU's HBM (its
main, high-bandwidth memory) needs **295** operations per byte to keep its arithmetic units
fed. Its shared memory, a small fast store on the chip, needs only **8**. That is **38×**
less, because shared memory delivers 38× the bandwidth
({{eq:roofline-has-multiple-ridges}}). So an operation can be hopelessly memory-bound
against HBM, yet comfortably compute-bound against shared memory. Arranging exactly that is
what {{cite:dao2022flash}} does. At 8192-token sequences it cuts HBM traffic **65×**, while
computing the identical result.

The second correction: memory *capacity*, not just bandwidth, limits the batching that
{{ch:inf-cpu-gpu}} showed to be essential. Weights take a fixed amount of memory. The KV
cache grows with batch **times** context. So batch and context lie on a single curve, a
hyperbola. On an 80 GB device at bf16 (a 16-bit number format) that curve holds
**476,837 token-slots** ({{eq:batch-times-context-is-the-budget}}). A *token-slot* is room
in memory for one token of one sequence. A system configured with batch and context set
separately is oversubscribed by a factor nobody worked out. In plain words: it has promised
more memory than it owns.

{{sec:9-practical-example}} also finds that quantising the *cache* buys **4.0×** the
serving capacity, while quantising the *weights* buys only **1.2×**
({{eq:cache-quantisation-is-the-larger-lever}}). And the cache is the one people usually
leave alone.

## 3. Prerequisites

You need {{eq:decode-is-bandwidth-bound}} and
{{eq:batch-is-the-mechanism-not-an-optimisation}} from {{ch:inf-cpu-gpu}}. This chapter
refines both of them rather than replacing them.

{{eq:kv-traffic-overtakes-weights}} is the result on the bandwidth side. Its partner on the
capacity side is {{eq:batch-times-context-is-the-budget}}. Holding both in mind at once is
the point of the chapter.

{{eq:access-shape-decides-the-store}} from {{ch:sd-storage}} is the same trade between
bandwidth and capacity, one level up. The parallel is close enough to be worth noticing.

{{ch:q-memory-math}} explains the quantisation formats, and {{ch:tf-masking-kv}} explains
the cache.

## 4. Intuitive Explanation

The single-roofline picture says this. Work out the ratio of operations to bytes. Compare it
with the device's ratio of FLOP/s to bandwidth. Then you know whether you are compute-bound
or memory-bound. That is correct, but it hides something.

It hides the question *which memory*. A GPU has a hierarchy, a ladder of memory types. At
the top are registers. Next is a small, fast scratchpad shared within a group of
processors. Then comes a cache. Then comes the big high-bandwidth memory that everyone means
when they say "GPU memory". Last are the links to other GPUs and to the host computer. Each
tier is roughly an order of magnitude (about ten times) faster and ten times smaller than
the one below it.

Think of a desk, a bookshelf, and a library across town. The desk is tiny but everything on
it is in reach at once. The library holds everything, but each trip is slow.

So there is a balance point for each tier, and they differ hugely. Against HBM you need
about three hundred operations per byte. Against the on-chip scratchpad you need about
eight. **Whether an operation is memory-bound is not a property of the operation. It is a
property of the operation and the tier you read from.**

That changes what an optimisation can be. You usually cannot reduce the arithmetic: the
model does what it does. You cannot make HBM faster. What you *can* do is reorganise the
computation so that its in-between results never reach HBM at all.

That is exactly what FlashAttention does. Naive attention computes an n-by-n matrix of
scores. It writes that matrix to HBM. It reads it back to apply softmax, and writes the
result. Then it reads it again to multiply by V. For a long sequence that matrix is
enormous, and it crosses HBM four times. *Tiled* attention instead works through the
computation in blocks, called *tiles*. Each tile is small enough that its scores stay on
the chip. The full matrix never exists in HBM at all.

The arithmetic is identical. The answer is identical too: exactly, not approximately. The
only thing that changed is which tier the in-between results lived in. And that moves the
operation from memory-bound to compute-bound.

There is a ceiling on this kind of win. It is worth knowing before you go looking for the
next one: **once an operation is compute-bound, further traffic reductions buy nothing.**
You are at peak. The tiled attention in {{sec:9-practical-example}} runs at 100% of peak
arithmetic, and no further cleverness can improve it.

The second half of the chapter is about capacity rather than bandwidth. It contains the
single most common configuration mistake in serving.

Memory holds three things: weights, the KV cache, and working buffers (scratch space the
software needs while it runs). Weights are fixed. A 7B model at bf16 takes 14 GB whether you
serve one user or a thousand. Working buffers are roughly fixed too. Everything left over is
cache. Each sequence uses up cache at a rate of *bytes per token*.

That means what you can serve is limited by a product: batch size times context length.
Not by either one alone. A device that can hold 465 sequences at 1024 tokens can hold only 7
at 65,536 tokens. Those are the same device with the same setting. In plain words: you have
a fixed amount of room, and you can fill it with many short conversations or a few long
ones.

Teams set these as two separate numbers, because the configuration file has two fields. You
set batch to 64 because 64 sounds reasonable. You set max context to 16,384 because that is
what the model supports. You have now asked for 137 GB of cache on a device that has 62 GB.
It will pass every test, because tests never send 64 maximum-length requests at the same
time. It will fail in production with an out-of-memory error, under a load the configuration
explicitly allowed.

## 5. Formal Explanation

Let a device have peak arithmetic $F$. It has a hierarchy of memory tiers, numbered by $j$,
with bandwidths $B_j$ and capacities $C_j$. They are ordered so that $B_1 > B_2 > \cdots$
and $C_1 < C_2 < \cdots$: the faster the tier, the smaller it is. Each tier has its own
balance point

$$ I_j^\star \;=\; \frac{F}{B_j} $$ (eq:roofline-has-multiple-ridges)

Suppose an operation does $\Phi$ operations while moving $M_j$ bytes through tier $j$. It
takes time

$$ T \;=\; \max\!\left(\frac{\Phi}{F},\; \max_j \frac{M_j}{B_j}\right) $$

So the operation is limited by **whichever tier it is worst against**. An optimisation that
reduces $M_j$ for the limiting tier becomes worthless once some other term is bigger.

That means the speedup you can get by moving traffic out of tier $j$ into a faster tier has
a limit:

$$ \frac{T_{\text{before}}}{T_{\text{after}}} \;\le\; \frac{M_j / B_j}{\Phi / F} \;=\; \frac{I_j^\star}{I_j} $$ (eq:tier-crossing-has-a-ceiling)

**The ceiling is the ratio by which the operation missed the balance point.** Once you reach
it, the operation is at peak, and no further reorganising helps. In plain words: if you were
five times below the line, the best you can ever get is five times faster.

Now capacity. Let $W$ be the bytes of weights, $A$ the fixed bytes of working buffers, and
$\kappa$ the KV bytes per token per sequence. A device with capacity $C$ must satisfy

$$ W + A + m\,c\,\kappa \;\le\; C \quad\Longrightarrow\quad m\,c \;\le\; \frac{C - W - A}{\kappa} $$ (eq:batch-times-context-is-the-budget)

The right-hand side is the **conserved quantity**: token-slots. It is a fixed budget. Batch
and context can trade against each other freely along the hyperbola
$mc = \text{const}$. Neither one means anything on its own.

Now look at the two quantisation choices: $b_w$ bytes per weight and $b_k$ bytes per cache
element. Writing them into the budget gives

$$ mc \;=\; \frac{C - Pb_w - A}{2Lh_{kv}d_h b_k} $$

Comparing how sensitive the budget is to each choice gives the result:

$$ \frac{\partial \log(mc)}{\partial \log b_k} = -1, \qquad \frac{\partial \log(mc)}{\partial \log b_w} = -\frac{Pb_w}{C - Pb_w - A} $$ (eq:cache-quantisation-is-the-larger-lever)

Token-slots scale as \(1/b_k\) exactly. This is a *unit elasticity*: halve the cache bytes
and you exactly double the slots. Their sensitivity to weight precision is much weaker. It
equals the weights' share of the *remaining* capacity, and for a small model on a large
device that is well under one. **The cache lever is multiplicative and the weight lever is
additive.** Shrinking the cache multiplies your slots; shrinking the weights only adds a
little room. {{sec:9-practical-example}} measures the gap at a factor of three.

## 6. Mathematical Foundation

The fragmentation result comes from the need for *contiguous* memory, one unbroken block per
sequence. Without paging, each sequence must reserve $c_{\max}$ tokens of room, even if it
only uses $\bar{c}$ on average. So the batch you can reach is
$m_{\text{naive}} = (C - W - A)/(c_{\max}\kappa)$. With paging it is
$m_{\text{paged}} = (C - W - A)/(\bar{c}\kappa)$. The ratio is

$$ \frac{m_{\text{paged}}}{m_{\text{naive}}} \;=\; \frac{c_{\max}}{\bar{c}} \;=\; \frac{1}{u} $$

where $u$ is *length utilisation*: how much of its allowed context a request really uses.
**Paging's gain is exactly the inverse of the utilisation it replaces.** A deployment whose
requests use a tenth of their allowed context gets ten times the batch. One whose requests
use all of it gets nothing. {{sec:9-practical-example}} measures **45.7×** at 2.2%
utilisation and **1.0×** at 100%.

It is worth saying this precisely, because it puts a limit on the claim.
{{cite:kwon2023pagedattention}} reports large throughput gains. The gain is real. But it
depends on *your length distribution*, not on the technique. A deployment where every
request really uses the full context window gains nothing from paging. One with a long tail
of short requests gains enormously. It is like a car park: if most cars are small but every
space is sized for a lorry, repainting the lines frees up a lot of room.

Now combine this with the bandwidth result from {{ch:inf-cpu-gpu}} to get the complete
picture. Capacity allows $mc \le S$ token-slots. Bandwidth efficiency is
$E = (1+\rho)/(1+m\rho)$ with $\rho = K(c)/W$. To get the most throughput within the
capacity limit, you choose $m$ and $c$ on the frontier. $E$ falls as $m$ grows, but capacity
does not care how the product is split. So **the throughput optimum is at the largest $m$
the latency target permits and the smallest $c$ the task permits**. That is a statement
about product design as much as about configuration.

## 7. Internal Mechanics

**Why the fast tier is small.** Bandwidth and capacity trade against each other for physical
reasons. SRAM (fast on-chip memory) next to the arithmetic units is fast because it is close
and small. HBM is large because it sits off the main chip die. No tier is both fast and
large. Every optimisation in this chapter is a way of making the *working set* of a busy
loop, the data it touches over and over, fit in a tier that can be read quickly. The tile
table in {{sec:9-practical-example}} shows that limit in numbers. Each processor group has
228 KB of shared memory, which caps the tile size, and a 512-row tile does not fit.

**What the allocator reserves.** The "working buffers" term is not small, and it is not well
documented. It includes the CUDA context (the GPU driver's own setup), the framework's
caching allocator reserve, the in-between activations for the largest layer, and
communication buffers if you split the model across devices. Several gigabytes is typical.
Teams usually discover the number by trial, after the first out-of-memory error, rather than
planning for it.

**Prefix sharing.** Paging from {{cite:kwon2023pagedattention}} makes another trick possible.
Two sequences that start with the same text, such as a shared system prompt or a shared
retrieved document, can share the cache pages for that common start (the *prefix*). This is
the one mechanism that truly makes KV traffic *shared*, rather than just packed more neatly.
It is why a deployment with a long fixed system prompt gains far more than the fragmentation
arithmetic alone predicts.

**Why cache quantisation is harder than weight quantisation.** Weights are quantised once,
offline. You can see their full distribution and you have time to calibrate. Cache entries
are produced while serving, one token at a time. *Outliers*, unusually large values in the
keys and values, show up without warning. {{ch:q-activation-kv}} has the detail. The
consequence here is that the bigger capacity lever is also the harder one to pull. That
explains why deployments reach for the smaller one first.

**Why the frontier is a hyperbola and not a box.** Configuration tools show batch and
context as two independent maximums. That is the easiest way to write a validator: check
each field against its own limit. Expressing the real constraint needs a check that looks at
two fields together. Most configuration schemas cannot express that, and most operators
would not expect it. So the invalid settings are not just unguarded. They cannot even be
described in the language operators use for the system. That is why this failure keeps
happening, even in deployments that are otherwise well run.

**Host offload is a different tier, not more memory.** Moving weights or cache to the host
computer's memory over PCIe means reading them at **64 GB/s**, against HBM's **3350 GB/s**.
That is a 52× penalty. The offload techniques from {{cite:rajbhandari2020zero}} work for
*training*. There, each byte moved is shared across a large batch of gradient computation.
For decode, a byte of weight buys only two operations. So offload turns a memory-bound
workload into an almost unusable one.

## 8. Implementation

The first listing builds the multi-tier roofline. It then measures attention before and
after tiling.

```python {tier=A name=ce1}
"""One roofline is not enough: an operation can be starved at one memory tier while
having ample headroom at another.

ch:inf-cpu-gpu used a single balance point -- peak FLOP/s over HBM bandwidth. Real
devices have a hierarchy, and each level has its own bandwidth and its own balance
point. An operation is bound by whichever tier it is worst against
(eq:roofline-has-multiple-ridges).

That matters because the standard fix for one tier is useless for another, and
because the biggest single optimisation in transformer serving -- cite:dao2022flash --
is precisely a move of traffic from one tier to the next one down.

This listing builds the multi-tier roofline and measures where attention sits before
and after tiling.
"""
# Memory tiers on a current datacentre GPU.
# (tier, bandwidth bytes/s, capacity bytes)
TIERS = [
    ("registers",     2.20e14,  2.6e8),
    ("shared / L1",   1.28e14,  2.3e8),
    ("L2 cache",      1.10e13,  5.0e7),
    ("HBM",           3.35e12,  8.0e10),
    ("NVLink peer",   9.00e11,  0.0),
    ("PCIe host",     6.40e10,  0.0),
]
PEAK = 9.89e14           # dense bf16 FLOP/s

print("Memory tiers, each with its own balance point: the arithmetic intensity")
print("needed to keep the arithmetic units fed FROM THAT TIER.")
print()
print(f"{'tier':>16}{'bandwidth GB/s':>18}{'balance point':>16}"
      f"{'easier than HBM':>18}")
print("-" * 62)
bal = {}
hbm = None
for name, bw, cap in TIERS:
    b = PEAK / bw
    bal[name] = b
    if name == "HBM":
        hbm = b
for name, bw, cap in TIERS:
    print(f"{name:>16}{bw / 1e9:>18.0f}{bal[name]:>13.0f} F/B"
          f"{bal['HBM'] / bal[name]:>17.1f}x")

print()
print("A tier with more bandwidth needs LESS intensity to saturate. So an operation")
print("that is memory-bound against HBM may be compute-bound against shared memory,")
print("if you can arrange for it to read from there.")

print()
print()
print("Attention during prefill, the operation cite:dao2022flash addresses.")
print("Sequence length n, head dimension d.")
print()
D_HEAD = 128
BYTES = 2.0
SEQS = [512, 2048, 8192, 32768]


def naive_attention(n, d):
    """Traffic if the n-by-n score matrix is materialised in HBM.

    Write S = QK^T, read it back for softmax, write P, read it back for PV.
    """
    qkv = 3.0 * n * d * BYTES
    scores = 4.0 * n * n * BYTES          # two writes and two reads of n-by-n
    out = n * d * BYTES
    return qkv + scores + out


def tiled_attention(n, d):
    """Traffic if scores never leave on-chip memory (cite:dao2022flash).

    Q, K, V are read from HBM; the n-by-n intermediate lives in SRAM.
    """
    return 3.0 * n * d * BYTES + n * d * BYTES


def attention_flops(n, d):
    """QK^T then PV: two n-by-n-by-d matmuls."""
    return 2.0 * 2.0 * n * n * d


print(f"{'seq len':>10}{'naive HBM MB':>15}{'tiled HBM MB':>15}"
      f"{'reduction':>12}{'GFLOP':>10}")
print("-" * 62)
att = {}
for n in SEQS:
    nv = naive_attention(n, D_HEAD)
    tl = tiled_attention(n, D_HEAD)
    fl = attention_flops(n, D_HEAD)
    att[n] = (nv, tl, fl)
    print(f"{n:>10}{nv / 1e6:>15.1f}{tl / 1e6:>15.1f}{nv / tl:>11.1f}x"
          f"{fl / 1e9:>10.1f}")

print()
print()
print("Arithmetic intensity against HBM, before and after tiling, with the")
print("HBM balance point of %.0f for reference." % bal["HBM"])
print()
print(f"{'seq len':>10}{'naive I':>12}{'tiled I':>12}{'naive bound':>14}"
      f"{'tiled bound':>14}")
print("-" * 62)
inten = {}
for n in SEQS:
    nv, tl, fl = att[n]
    i_nv = fl / nv
    i_tl = fl / tl
    inten[n] = (i_nv, i_tl)
    print(f"{n:>10}{i_nv:>12.1f}{i_tl:>12.1f}"
          f"{('memory' if i_nv < bal['HBM'] else 'compute'):>14}"
          f"{('memory' if i_tl < bal['HBM'] else 'compute'):>14}")

print()
print()
print("What that does to time. A memory-bound op takes traffic/bandwidth; a")
print("compute-bound one takes FLOPs/peak.")
print()
print(f"{'seq len':>10}{'naive ms':>12}{'tiled ms':>12}{'speedup':>11}"
      f"{'tiled % of peak':>18}")
print("-" * 63)
times = {}
for n in SEQS:
    nv, tl, fl = att[n]
    t_nv = max(nv / TIERS[3][1], fl / PEAK)
    t_tl = max(tl / TIERS[3][1], fl / PEAK)
    times[n] = (t_nv, t_tl)
    print(f"{n:>10}{t_nv * 1000:>12.3f}{t_tl * 1000:>12.3f}"
          f"{t_nv / t_tl:>10.1f}x{fl / t_tl / PEAK:>18.1%}")

print()
print()
print("But tiling only works if a tile fits on-chip. Shared memory per streaming")
print("multiprocessor bounds the tile, which bounds how much can stay resident.")
print()
SMEM = 228.0 * 1024      # bytes of shared memory per SM
print(f"shared memory per SM: {SMEM / 1024:.0f} KB")
print()
print(f"{'tile rows':>11}{'tile bytes':>13}{'fits':>8}{'HBM passes over K,V':>22}")
print("-" * 56)
fits = {}
for br in (16, 32, 64, 128, 256, 512):
    # A tile holds Q rows, K rows, V rows and the score block.
    tile = (3.0 * br * D_HEAD + br * br) * BYTES
    ok = tile <= SMEM
    fits[br] = (tile, ok)
    passes = 1 if ok else 0
    print(f"{br:>11}{tile / 1024:>11.1f}K{('yes' if ok else 'no'):>8}"
          f"{(str(1) if ok else 'spills'):>22}")

print()
print()
print("And the tier that is easy to forget. Moving a model's weights across each")
print("link, for a 14 GB model:")
print()
WEIGHTS = 14.0e9
print(f"{'link':>16}{'bandwidth GB/s':>18}{'time to move 14 GB':>22}")
print("-" * 58)
move = {}
for name, bw, cap in TIERS:
    if name in ("registers", "shared / L1", "L2 cache"):
        continue
    t = WEIGHTS / bw
    move[name] = t
    print(f"{name:>16}{bw / 1e9:>18.0f}{t:>20.2f}s")

print(f"""
The tier table is the correction to ch:inf-cpu-gpu's single ridge. HBM needs
{bal['HBM']:.0f} operations per byte to keep the arithmetic units fed. Shared memory
needs {bal['shared / L1']:.0f} -- {bal['HBM'] / bal['shared / L1']:.0f} times less --
because it delivers {TIERS[1][1] / TIERS[3][1]:.0f} times the bandwidth
(eq:roofline-has-multiple-ridges).

**An operation that is hopelessly memory-bound against HBM can be comfortably
compute-bound against shared memory**, and the entire engineering question is whether
its working set can be arranged to live there.

The attention tables are that question answered for the operation where it matters
most. Naive attention at sequence length {SEQS[2]} moves
{att[SEQS[2]][0] / 1e6:.1f} MB through HBM, of which almost all is the
{SEQS[2]}-by-{SEQS[2]} score matrix written out and read back twice. Tiled attention
moves {att[SEQS[2]][1] / 1e6:.1f} MB -- a reduction of
{att[SEQS[2]][0] / att[SEQS[2]][1]:.0f} times -- because the score matrix never leaves
the chip.

Note what did NOT change: the FLOPs. Both do {att[SEQS[2]][2] / 1e9:.1f} GFLOP, and
cite:dao2022flash computes the same exact result. **The speedup is entirely a change
in which tier the traffic goes to**, which is why it required no accuracy trade-off
and why adoption was immediate.

The intensity table shows the regime change. Naive attention at {SEQS[2]} has HBM
intensity {inten[SEQS[2]][0]:.1f}, which is below the HBM balance point of
{bal['HBM']:.0f} -- memory-bound. Tiled has {inten[SEQS[2]][1]:.1f}, far above it --
compute-bound, running at {att[SEQS[2]][2] / times[SEQS[2]][1] / PEAK:.1%} of peak
arithmetic.

**That is what "moving an operation across the ridge" means in practice**, and it is
worth {times[SEQS[2]][0] / times[SEQS[2]][1]:.1f}x here.

Notice that the speedup does NOT keep growing: it is
{times[SEQS[1]][0] / times[SEQS[1]][1]:.1f}x at {SEQS[1]} and
{times[SEQS[-1]][0] / times[SEQS[-1]][1]:.1f}x at {SEQS[-1]}, essentially flat. That
is because tiling has already done everything it can -- the tiled column reaches
{att[SEQS[-1]][2] / times[SEQS[-1]][1] / PEAK:.0%} of peak arithmetic, and there is
nowhere left to go.

**A tier-crossing optimisation has a hard ceiling: peak.** Once an operation is
compute-bound, further reductions in memory traffic buy exactly nothing, which is
worth knowing before spending a quarter on the next one. The remaining lever at that
point is arithmetic -- fewer FLOPs, or cheaper ones -- and that is a different
project entirely.

The tile table is the constraint that makes this an engineering problem rather than a
free win. Shared memory is {SMEM / 1024:.0f} KB per streaming multiprocessor, so a
tile of {[b for b in fits if fits[b][1]][-1]} rows fits and
{[b for b in fits if not fits[b][1]][0]} rows does not. **The tier with the good
balance point is the tier with almost no capacity**, and that trade -- bandwidth
against capacity -- is what the whole hierarchy is.

The last table is the tier people forget until it ruins a design. Moving
{WEIGHTS / 1e9:.0f} GB of weights takes {move['HBM']:.2f}s from HBM,
{move['NVLink peer']:.2f}s across NVLink, and {move['PCIe host']:.2f}s across PCIe.

That last figure is why **model loading, host offload, and cross-node weight movement
are architectural decisions rather than implementation details**. A design that swaps
models per request pays {move['PCIe host']:.2f} seconds every time, which is
{move['PCIe host'] / (14.0e9 / TIERS[3][1]):.0f} times the cost of simply reading the
weights it already has resident -- and ch:inf-kubernetes has to plan capacity around
it.""")
```

## 9. Practical Example

Every tier has its own balance point:

```
            tier    bandwidth GB/s   balance point   easier than HBM
--------------------------------------------------------------------
       registers            220000            4 F/B             65.7x
     shared / L1            128000            8 F/B             38.2x
        L2 cache             11000           90 F/B              3.3x
             HBM              3350          295 F/B              1.0x
     NVLink peer               900         1099 F/B              0.3x
       PCIe host                64        15453 F/B              0.0x
```

Shared memory needs **8** operations per byte, against HBM's **295**
({{eq:roofline-has-multiple-ridges}}). PCIe needs **15,453**. That is why host offload is
not a way to extend memory. It is a much slower tier.

Here is attention, before and after tiling:

```
   seq len   naive HBM MB   tiled HBM MB   reduction     GFLOP
--------------------------------------------------------------
       512            2.6            0.5        5.0x       0.1
      2048           35.7            2.1       17.0x       2.1
      8192          545.3            8.4       65.0x      34.4
     32768         8623.5           33.6      257.0x     549.8
```

At 8192 tokens, tiling cuts HBM traffic **65×**. **The FLOPs did not change.** Both
versions compute 34.4 GFLOP, and {{cite:dao2022flash}} returns exactly the same result. The
whole speedup comes from a change of tier.

```
   seq len     naive I     tiled I   naive bound   tiled bound
--------------------------------------------------------------
       512        51.2       256.0        memory        memory
      2048        60.2      1024.0        memory       compute
      8192        63.0      4096.0        memory       compute
     32768        63.8     16384.0        memory       compute
```

Naive attention sits at an intensity of ~63, whatever the length. So it is always
memory-bound. Tiled attention crosses the ridge (the balance point) at 2048 tokens.

```
   seq len    naive ms    tiled ms    speedup   tiled % of peak
---------------------------------------------------------------
       512       0.001       0.000       5.0x             86.7%
      2048       0.011       0.002       4.9x            100.0%
      8192       0.163       0.035       4.7x            100.0%
     32768       2.574       0.556       4.6x            100.0%
```

The speedup is **essentially flat** at ~4.7×. It does not grow with length. Tiled attention
reaches **100% of peak arithmetic**, and there is nowhere left to go
({{eq:tier-crossing-has-a-ceiling}}). **A tier-crossing optimisation has a hard ceiling:
peak.** It is worth knowing that before you pay for the next one. In plain words: once the
maths units are fully busy, feeding them faster does not help.

```mermaid {#fig:tiers caption="An operation is bound by whichever tier it is worst against. Restructuring to keep intermediates in a faster tier moves it across that tier's ridge — but the gain stops at peak arithmetic."}
flowchart LR
  A["naive attention<br/>I = 63 vs HBM ridge 295"] --> B["memory-bound<br/>4.7x slower than peak"]
  C["tiled attention<br/>scores stay in SRAM"] --> D["I = 4096<br/>compute-bound"]
  D --> E["100% of peak<br/>ceiling reached"]
```

The second listing turns to capacity.

```python {tier=A name=ce2}
"""What actually fits, and why the answer is a frontier rather than a number.

ch:inf-cpu-gpu found batch size to be the lever that makes a GPU worth using. This
listing asks what bounds it, and the answer is memory capacity: weights are fixed, KV
cache scales with batch TIMES context, and the two trade against each other along a
hyperbola (eq:batch-times-context-is-the-budget).

The practical consequence is that "maximum batch size" and "maximum context length"
are not two configuration values. They are one curve, and a system configured with
both set independently will either waste memory or fail under a load it was told it
could handle.

This listing also measures what fragmentation costs, which is the gap
cite:kwon2023pagedattention closes.
"""
HBM = 80.0e9
LAYERS = 32
D_MODEL = 4096
N_KV_HEADS = 8            # grouped-query
HEAD_DIM = 128
PARAMS = 7.0e9

CONTEXTS = [1024, 4096, 16384, 65536, 262144]
QUANTS = [("bf16", 2.0), ("fp8", 1.0), ("int4", 0.5)]


def kv_per_token(bytes_per=2.0):
    return 2.0 * LAYERS * N_KV_HEADS * HEAD_DIM * bytes_per


def weights(bytes_per):
    return PARAMS * bytes_per


def activation_overhead():
    """Working buffers, CUDA context, allocator reserve. Roughly fixed."""
    return 3.5e9


print("An 80 GB device. Fixed costs first.")
print()
print(f"{'weight format':>16}{'weights GB':>13}{'overhead GB':>14}"
      f"{'left for KV GB':>17}")
print("-" * 60)
free = {}
for name, b in QUANTS:
    w = weights(b)
    f = HBM - w - activation_overhead()
    free[name] = f
    print(f"{name:>16}{w / 1e9:>13.1f}{activation_overhead() / 1e9:>14.1f}"
          f"{f / 1e9:>17.1f}")

print()
print("KV cache per token, bf16 cache, %d KV heads: %.3f MB"
      % (N_KV_HEADS, kv_per_token() / 1e6))

print()
print()
print("The frontier: maximum batch size by context length, for each weight format.")
print("This is batch times context held to a constant.")
print()
print(f"{'context':>10}" + "".join(f"{n:>14}" for n, _ in QUANTS))
print("-" * 52)
front = {}
for c in CONTEXTS:
    row = []
    for name, b in QUANTS:
        m = int(free[name] / (c * kv_per_token()))
        row.append(m)
    front[c] = row
    print(f"{c:>10}" + "".join(f"{v:>14}" for v in row))
print()
print("(maximum concurrent sequences)")

print()
print()
print("The same as a product, which is the quantity actually conserved.")
print()
print(f"{'weight format':>16}{'batch x context':>18}{'vs bf16':>10}")
print("-" * 46)
prod = {}
for name, b in QUANTS:
    p = free[name] / kv_per_token()
    prod[name] = p
    print(f"{name:>16}{p:>18.0f}{p / prod['bf16']:>9.1f}x")

print()
print("Any (batch, context) pair whose product is under that number fits.")

print()
print()
print("Quantising the CACHE as well, which is a separate decision from quantising")
print("the weights.")
print()
print(f"{'weights':>10}{'KV cache':>11}{'KV MB/token':>14}"
      f"{'batch x context':>18}{'vs bf16/bf16':>15}")
print("-" * 70)
base = None
combo = {}
for wn, wb in QUANTS:
    for kn, kb in QUANTS:
        f = HBM - weights(wb) - activation_overhead()
        per = kv_per_token(kb)
        p = f / per
        if base is None:
            base = p
        combo[(wn, kn)] = p
        print(f"{wn:>10}{kn:>11}{per / 1e6:>14.3f}{p:>18.0f}{p / base:>14.1f}x")

print()
print()
print("What fragmentation costs. Without paging, a sequence reserves its MAXIMUM")
print("possible length up front, because the allocation must be contiguous.")
print()
MAXLEN = 8192
print(f"reserved length per sequence: {MAXLEN}")
print()
print(f"{'actual mean length':>20}{'utilisation':>14}{'effective batch':>18}"
      f"{'paged batch':>14}{'gain':>9}")
print("-" * 76)
frag = {}
for actual in (180, 640, 2100, 5400, 8192):
    naive_batch = int(free["bf16"] / (MAXLEN * kv_per_token()))
    paged_batch = int(free["bf16"] / (actual * kv_per_token()))
    util = actual / float(MAXLEN)
    frag[actual] = (util, naive_batch, paged_batch)
    print(f"{actual:>20}{util:>14.1%}{naive_batch:>18}{paged_batch:>14}"
          f"{paged_batch / float(naive_batch):>8.1f}x")

print()
print()
print("And the cost of getting the frontier wrong: configuring a batch and a")
print("context independently, then meeting a request mix that uses both.")
print()
CFG_BATCH = 64
CFG_CTX = 16384
need = CFG_BATCH * CFG_CTX * kv_per_token()
print(f"configured: batch {CFG_BATCH}, context {CFG_CTX}")
print(f"KV needed if both are used at once: {need / 1e9:.1f} GB")
print(f"available at bf16 weights:          {free['bf16'] / 1e9:.1f} GB")
print(f"shortfall:                          {(need - free['bf16']) / 1e9:.1f} GB")
print()
print(f"{'weight format':>16}{'KV available GB':>18}{'KV needed GB':>15}"
      f"{'fits':>8}")
print("-" * 58)
for name, b in QUANTS:
    print(f"{name:>16}{free[name] / 1e9:>18.1f}{need / 1e9:>15.1f}"
          f"{('yes' if free[name] >= need else 'no'):>8}")

print(f"""
The fixed-cost table sets up everything else. At bf16 weights, a
{HBM / 1e9:.0f} GB device has {free['bf16'] / 1e9:.1f} GB left for KV cache after
weights and working buffers. At int4 it has {free['int4'] / 1e9:.1f} GB --
{free['int4'] / free['bf16']:.1f} times more.

That ratio is the first thing worth noticing, because it is much smaller than the
weight saving suggests. Shrinking a {weights(2.0) / 1e9:.0f} GB model to
{weights(0.5) / 1e9:.1f} GB is a {weights(2.0) / weights(0.5):.0f}-fold reduction in
weights and only a {free['int4'] / free['bf16']:.1f}-fold gain in serving capacity,
because the weights were never the thing consuming most of the device.

**On an {HBM / 1e9:.0f} GB card, a {PARAMS / 1e9:.0f}B model's weights are
{weights(2.0) / HBM:.0%} of memory and the cache is most of the rest.** Quantising
weights is therefore a way to fit a model that did not fit, and only marginally a way
to serve more of one that did -- a distinction the memory-footprint framing loses, and
one the cache-quantisation table below makes sharp.

The frontier table is the chapter's main point. At {CONTEXTS[0]} tokens of context a
bf16 deployment serves {front[CONTEXTS[0]][0]} concurrent sequences; at
{CONTEXTS[3]} tokens it serves {front[CONTEXTS[3]][0]}
(eq:batch-times-context-is-the-budget).

**These are not two settings. They are one curve**, and the conserved quantity is the
product: {prod['bf16']:.0f} token-slots at bf16, {prod['int4']:.0f} at int4. Any
(batch, context) pair whose product is under that number fits, and any pair over it
does not, regardless of how the two numbers were arrived at.

The cache-quantisation table separates a decision that is usually made once for both.
Quantising weights to int4 while leaving the cache at bf16 gives
{combo[('int4', 'bf16')] / base:.1f}x the token-slots. Quantising the cache to int4
while leaving weights at bf16 gives {combo[('bf16', 'int4')] / base:.1f}x. Doing both
gives {combo[('int4', 'int4')] / base:.1f}x.

**The cache is the larger lever**, and it is the one usually left alone -- partly
because cache quantisation has a quality cost that is harder to measure than weight
quantisation's, and partly because the tooling makes weights the obvious knob.
ch:q-activation-kv has the quality side; the capacity side is this table.

The fragmentation table is what cite:kwon2023pagedattention addresses. Without
paging, a sequence must reserve its maximum possible length contiguously, so a
deployment allowing {MAXLEN}-token contexts reserves {MAXLEN} tokens for every
sequence -- even the ones that turn out to be {180} tokens long.

At a mean actual length of {640}, that is {frag[640][0]:.1%} utilisation and an
effective batch of {frag[640][1]} against a paged batch of {frag[640][2]} --
**{frag[640][2] / float(frag[640][1]):.1f} times the concurrency for the same
memory**.

The gain is exactly the inverse of the utilisation, which makes it predictable: a
deployment whose requests use a tenth of their allowed context gets roughly ten times
the batch from paging. **Paging does not make memory bigger; it stops a length
distribution from being charged at its maximum.**

The last table is the failure this all exists to prevent. Configuring batch
{CFG_BATCH} and context {CFG_CTX} independently looks reasonable -- each is a
defensible number -- and together they require {need / 1e9:.1f} GB of cache against
{free['bf16'] / 1e9:.1f} GB available. The configuration is
{need / free['bf16']:.1f} times oversubscribed.

It will also work perfectly in testing, because tests rarely produce {CFG_BATCH}
simultaneous {CFG_CTX}-token requests. **The failure arrives as an
out-of-memory error under a load the configuration explicitly permitted**, which is
the most confusing shape an incident can have: nothing exceeded a limit, and the
system still ran out.

The fix is to configure the product and derive the pair, which is one line of
arithmetic and almost never done.""")
```

Here are the fixed costs on an 80 GB device:

```
   weight format   weights GB   overhead GB   left for KV GB
------------------------------------------------------------
            bf16         14.0           3.5             62.5
             fp8          7.0           3.5             69.5
            int4          3.5           3.5             73.0
```

A 7B model's weights take only **18%** of the device. Quantising them 4× gains only
**1.2×** serving capacity. The weights were never what was using up the memory.

Here is the frontier:

```
   context          bf16           fp8          int4
----------------------------------------------------
      1024           465           517           543
      4096           116           129           135
     16384            29            32            33
     65536             7             8             8
    262144             1             2             2
```

**These are not two settings; they are one curve.** Read down any column: each batch times
its context gives roughly the same total. That conserved quantity is **476,837**
token-slots at bf16 ({{eq:batch-times-context-is-the-budget}}).

Now separate the two quantisation decisions:

```
   weights   KV cache   KV MB/token   batch x context   vs bf16/bf16
----------------------------------------------------------------------
      bf16       bf16         0.131            476837           1.0x
      bf16       int4         0.033           1907349           4.0x
      int4       bf16         0.131            556946           1.2x
      int4       int4         0.033           2227783           4.7x
```

Quantising the cache alone buys **4.0×**. Quantising the weights alone buys **1.2×**
({{eq:cache-quantisation-is-the-larger-lever}}). **The cache is the larger lever, and it is
the one usually left alone.**

Here is what fragmentation costs:

```
  actual mean length   utilisation   effective batch   paged batch     gain
----------------------------------------------------------------------------
                 180          2.2%                58          2649    45.7x
                 640          7.8%                58           745    12.8x
                2100         25.6%                58           227     3.9x
                5400         65.9%                58            88     1.5x
                8192        100.0%                58            58     1.0x
```

Paging's gain is exactly the inverse of the utilisation it replaces: **45.7×** at 2.2%,
and **1.0×** at 100%. Paging does not make memory bigger. It stops you paying for every
request as if it were the longest possible one.

And here is the configuration mistake that all this exists to prevent. Batch 64 with
context 16,384 needs **137.4 GB** of cache, against **62.5 GB** available. That is **2.2×
oversubscribed**: more than twice what fits. Yet neither number is unreasonable, and no
single limit is exceeded.

## 10. Production Considerations

Configure the *product* of batch and context, and derive the pair from it. It takes one line
of arithmetic. It prevents the failure where nothing went over a limit and the system still
ran out of memory.

Measure the working-buffer reserve on your real software stack instead of assuming it. It is
several gigabytes. It changes with the framework version and with how you split the model
across devices. And it is taken out before anything else.

If your goal is serving capacity, quantise the cache before the weights. If your goal is
fitting the model on the device at all, reverse that order. They are different problems
with different answers.

Measure your length utilisation before you credit paging with a gain. The benefit is
$1/u$, so a deployment with high utilisation should not expect one.

Use prefix sharing wherever a system prompt or a common retrieved document is shared. It is
the only mechanism here that makes the cache truly shared. Its benefit grows in proportion
to the length of the shared prefix.

Do not treat host memory as extra device memory for decode. The 52× penalty turns a
memory-bound workload into an unusable one. Offload belongs to training.

Record the token-slot budget where an operator will see it, in the same units as the
configuration. The arithmetic is trivial. The failure it prevents is one where nothing
went over a limit. Imagine a line printed at startup: "this configuration permits 1,048,576
token-slots and the device holds 476,837". That one line would end this whole class of
incident.

Test at the frontier, not at typical load. Only one test exercises the oversubscription: a
synthetic load that fills the configured batch *at* the configured context. It takes
minutes to write. Most load tests use realistic mixes of requests, and that is exactly why
they miss it.

Alert on token-slot utilisation, not on batch or context separately. It is the conserved
quantity, and it is the only one whose running out predicts failure.

## 11. Common Mistakes

**Reasoning from one roofline.** The limiting tier depends on the operation. An
optimisation aimed at the wrong tier changes nothing you can measure.

**Expecting tier-crossing gains to stack up.** They stop at peak.

**Configuring batch and context separately.** They form one hyperbola. The invalid region is
the one no validator checks, because it spans two fields.

**Quantising weights to gain serving capacity.** It buys 1.2×, where the cache buys 4.0×.

**Giving paging the credit instead of your length distribution.** The gain is $1/u$.

**Treating host offload as more memory.** It is a tier that is 52× slower.

## 12. Failure Modes

**Configuration oversubscription.** Batch and context are each reasonable alone, but
impossible together. The setup fails in production and passes every test.

**Silent growth of the reserve.** A framework upgrade raises the allocator reserve. The batch
you can reach drops, with no change to the configuration.

**Fragmentation regression from a shift in request lengths.** A product change makes
requests longer. Length utilisation rises, and paging's benefit disappears. It shows up as
a drop in throughput with no deploy to blame.

**Quality drift from cache quantisation.** Outlier keys or values hurt accuracy on some
requests. Every capacity metric misses it, and so does availability monitoring
({{eq:semantic-failure-has-no-instrument}}).

**Tile spill.** A kernel set up for a tile that does not fit in shared memory falls back to
a slower path. It loses the tier-crossing gain without saying so. The symptom is a slowdown
after a change of tensor shape, with no error and no warning.

**Offload as a capacity fix.** Under memory pressure, switching on host offload seems to
solve the problem. In fact it turns a bandwidth-bound workload into one running at 1/52nd of
the bandwidth. The configuration change is small and the effect is disastrous. The metric
that would reveal it is achieved bandwidth, not anything about memory.

## 13. Alternatives

**Smaller models.** These free weight memory. With fewer layers and heads, they also use
less cache per token. This is usually the largest single lever, and the one with the
clearest cost in quality. It is the only option on this list that improves both the
bandwidth side and the capacity side at once, instead of trading one for the other.

**Fewer KV heads.** {{ch:inf-cpu-gpu}} showed grouped-query attention moving the bandwidth
crossover. Here it moves the capacity frontier too. It is fixed during pre-training.

**Cache eviction or compression.** Throw away or compress old cache entries. This trades
quality on long-range dependencies (links between distant parts of the text) for capacity.
How good the trade is depends so much on the task that you must measure it for each
deployment.

**More devices.** {{ch:inf-parallelism}} takes this up. Note that splitting (*sharding*)
weights across devices frees capacity faster than linearly: each device holds only a
fraction of $W$, while total $C$ grows linearly with the number of devices.

**Accept a smaller context window.** This is often the right answer and rarely considered.
People treat the model's maximum supported context as a requirement, when it is really a
choice.

## 14. Evaluation

Report token-slots, not maximum batch or maximum context. Token-slots are the conserved
quantity, and the number that adds up correctly across settings.

Measure the fraction of peak arithmetic you achieve for each kernel, not for the model as a
whole. A model at 40% of peak may contain one kernel at 95% and another at 5%. Only the
second is worth working on.

Track length utilisation as a permanent metric. It decides paging's value, it changes when
the product changes, and nothing else reports it.

Check the memory model against a real out-of-memory boundary at least once. Suppose the
device fails at a token-slot count clearly below the one you computed. Then the
working-buffer term is bigger than you assumed, and every capacity plan built on it is
wrong.

Evaluate cache quantisation on long-context tasks specifically. It fails by doing worse on
long-range dependencies, and short-context evaluations cannot see that.

## 15. Advanced Concepts

The tier model treats each bandwidth as fixed. But the bandwidth you actually get depends on
the *access pattern*. Coalesced sequential reads, which fetch neighbouring bytes in order,
get close to peak. Scattered reads can get only a small fraction of it. A paged KV cache is
scattered by design, because pages are placed wherever there is room. So paging trades a
capacity gain for a bandwidth loss. {{cite:kwon2023pagedattention}} keeps that loss small by
choosing block sizes carefully. But the trade exists, and it grows as fragmentation grows.
**Paging's benefit is therefore not purely additive with the bandwidth analysis of
{{ch:inf-cpu-gpu}}.** A deployment with very high fragmentation can lose more in bandwidth
than it gains in capacity.

{{eq:tier-crossing-has-a-ceiling}} assumes a single limiting tier. Sometimes several tiers
are busy at once, for example when an operation reads weights from HBM while spilling
in-between results to L2. If those transfers happen one after another, the ceiling is set
by the *sum* of the tier times. If they overlap, it is set by the largest one. Which case
applies depends on whether the kernel is written to overlap them. That is why hand-tuned
kernels can beat the model's prediction: they turn a sum into a maximum.

There is also a question about what "peak" means in {{eq:tier-crossing-has-a-ceiling}}. The
peak used here is dense bf16 arithmetic. But modern devices have several peaks. Sparse
formats, lower precisions, and specialised units each have their own maximum. An operation
at 100% of dense bf16 peak is at roughly 50% of fp8 peak, and an even smaller fraction of
sparse peak. So the ceiling is not absolute. It is the ceiling *for the number format you
chose*, and switching format raises it. That is a genuinely different lever from tiling,
and it works together with it. That is why the same teams develop quantised kernels and
tiled kernels and ship them together.

The capacity frontier assumes the cache is the only part that grows. That stops being true
for very large batches, where the activation memory for the largest layer also grows with
batch. At the batch sizes where the bandwidth argument of {{ch:inf-cpu-gpu}} wants to
operate, that term is usually minor. For prefill with large chunk sizes it is not, and
{{ch:inf-batching}} takes it up.

## 16. Connection to Previous Chapters

This chapter refines {{eq:decode-is-bandwidth-bound}} from {{ch:inf-cpu-gpu}}. Decode is
bandwidth-bound *against HBM*. Could any other tier serve it better? No, because the weights
really do not fit in SRAM.

{{eq:kv-traffic-overtakes-weights}} and {{eq:batch-times-context-is-the-budget}} are the
bandwidth face and the capacity face of the same quantity. The first says that past a
certain context, batching stops helping. The second says that past a certain point,
batching stops being *possible*.

{{eq:batch-is-the-mechanism-not-an-optimisation}} needs
{{eq:batch-times-context-is-the-budget}} before you can act on it. Knowing you need a large
batch is useless without knowing what limits it.

{{eq:access-shape-decides-the-store}} from {{ch:sd-storage}} priced storage by operations
per byte. This chapter is the same trade, inside a single device.

## 17. Exercises

1. Compute the balance point for each tier of a device with 400 TFLOP/s, 1.6 TB/s HBM,
   and 90 TB/s shared memory. Which operations move from one class to the other?

2. Derive {{eq:tier-crossing-has-a-ceiling}}. Use it to find the best possible speedup from
   an imagined optimisation that removes *all* HBM traffic for decode.

3. Take a 70B model at fp8, with 80 layers, 8 KV heads, and head dimension 128, on a 141 GB
   device. Give the token-slot budget, and the maximum batch at 32k context.

4. Extend the second listing so that activation memory grows with batch. At what batch does
   it become the limiting term?

5. Measure length utilisation for a workload you can access. What would paging buy? Does
   that match what your software stack reports?

## 18. Interview Questions

1. FlashAttention gives a 4× speedup and computes the same result. Where did the speedup
   come from?

2. Why does that speedup stop growing as sequences get longer?

3. We set max batch 64 and max context 16k. What did we actually configure?

4. To serve more users at once, should we quantise the weights or the KV cache? Justify
   your answer with arithmetic.

5. Our vendor says paging gives 20× throughput. What do you need to know before you believe
   it?

6. A kernel was running at 100% of peak, and someone proposes another round of memory
   optimisation on it. What do you say, and what would you propose instead?

## 19. Research Questions

1. How much bandwidth does a paged cache lose to scattered reads at realistic levels of
   fragmentation? At what point does that cancel the capacity gain?

2. Can the KV cache be compressed with a quality cost that is cheap enough to measure that
   you could tune it for each deployment?

3. Is there a better way to place decode weights across tiers, such as keeping part of them
   resident or streaming them in ahead of time? Could it beat reading all of HBM every
   step, given real access patterns?

4. How much of the working-buffer reserve is truly needed? How much is the allocator being
   overly cautious, which could be recovered?

## 20. Chapter Summary

There is a roofline for each memory tier. An operation is limited by whichever tier it is
worst against ({{eq:roofline-has-multiple-ridges}}). HBM needs **295** operations per byte.
Shared memory needs **8**. PCIe needs **15,453**.

{{cite:dao2022flash}} exploits that. At 8192 tokens, tiling cuts HBM traffic **65×** while
computing the identical result. It moves attention from intensity 63 to 4096, across the
ridge. The speedup is **~4.7×** and **flat**. That is because tiled attention runs at
**100% of peak**, and a tier-crossing optimisation cannot go past peak
({{eq:tier-crossing-has-a-ceiling}}).

Capacity limits the batching that {{ch:inf-cpu-gpu}} showed to be essential. Weights are
fixed, and the cache grows with batch times context. So the conserved quantity is
**476,837 token-slots** on an 80 GB device
({{eq:batch-times-context-is-the-budget}}). That could be 465 sequences at 1024 tokens or 7
at 65,536, from one setting rather than two.

Quantising the cache buys **4.0×** those slots. Quantising the weights buys **1.2×**
({{eq:cache-quantisation-is-the-larger-lever}}), because a 7B model's weights are only
**18%** of an 80 GB device.

Paging recovers exactly the inverse of length utilisation: **45.7×** at 2.2%, **1.0×** at
100%. So its benefit is a property of your length distribution, not of the technique.

Both halves of this chapter correct a simplification that was useful before it became
wrong. One roofline is the right first model. It stops being right the moment you try to
explain why a particular optimisation worked. One memory number is the right first model
too. It stops being right the moment two configuration fields multiply together. In each
case the refinement does not overturn the original result. It shows which term the original
was hiding, and that hidden term is where the real engineering happens.

Carry these forward: **configure the product, not the pair**, and **the cache is where the
capacity is**.

## 21. Further Reading

- {{cite:dao2022flash}}: the classic tier-crossing optimisation, and why giving exactly the
  same answer mattered for its adoption.
- {{cite:kwon2023pagedattention}}: paging, prefix sharing, and the fragmentation this
  chapter puts a price on.
- {{cite:pope2022inference}}: the memory arithmetic underneath both halves of this chapter.
- {{cite:rajbhandari2020zero}}: splitting state across devices instead of copying it to
  each one; the training-side answer to the same capacity question.

