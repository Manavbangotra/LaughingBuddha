---
id: q-gguf
number: 141
part: XV
tier: full
status: draft
requires: [q-int8-int4, q-theory, tf-complexity]
provides: [decode-is-bandwidth, arithmetic-intensity, memory-bound-crossover,
           dequantization-cost, bit-allocation, weight-only-rationale,
           format-unpacking-tradeoff]
citations: [dettmers2023case4bit, frantar2023gptq, lin2023awq, pope2022inference,
            egiazarian2024aqlm]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Work out *tokens per second* (how fast a model writes text) from two numbers: the
  model's size and the machine's *memory bandwidth* (how many bytes per second the
  memory can deliver).
- Compute the batch size at which quantization stops making things faster. You
  will also see why two people can honestly report opposite results.
- Explain why *dequantization* — unpacking a compressed weight back into a normal
  number — costs nothing on a GPU but decides the speed on a CPU.
- Give different tensors different numbers of bits, based on how sensitive each
  one measures to be, instead of giving every tensor the same.
- Say where that way of splitting bits stops working, and why.

## 2. Why This Matters

The usual explanation for *weight-only quantization* (storing a model's weights in
fewer bits) is that a smaller model fits in less memory. **That is true, and it is
the smaller half of the story.**

Here is the larger half. **To decode one token — to produce one new word-piece — the
model reads every weight exactly once and does almost no arithmetic with each
one.** {{sec:9-practical-example}} computes the *arithmetic intensity* — the number
of calculations done per byte read — at batch 1 and 4 bits. It comes to **4 FLOPs
per byte**. (A FLOP is one floating-point operation, such as one multiply.) A
datacentre GPU needs about **296** FLOPs per byte to keep its arithmetic units busy.

**Decode runs at roughly one per cent of the hardware's balance point.** The
*balance point* is the ratio at which memory and arithmetic are equally busy. In
plain words: the arithmetic units sit idle almost all the time. The only thing that
matters is the *bus* — the road that carries bytes from memory to the chip. So
tokens per second is the model's size in bytes divided by the memory bandwidth.
And bits-per-weight maps almost exactly onto speed.

Here is a measurement. A 7B model on a consumer GPU goes from **71.4 → 285.7**
tokens per second as you go from 16 bits to 4. **Four times fewer bits gives four
times the speed, with identical arithmetic.**

**On a laptop, that is the difference between working and not working.** It runs
at **5.7** tokens per second at 16 bits and **22.9** at 4. Six words a second is too
slow to use. Twenty-three is slow but real. Quantization did not just make local
inference faster — **it made a whole category of deployment exist.**

**Then comes the number worth memorising.** It is the batch size at which decode
stops being *memory-bound* (limited by memory speed). On a datacentre GPU at 4
bits, it is around **74**. Below it, halving the bits nearly halves the time. Above
it, halving the bits does nothing.

> **This settles an argument that keeps coming back.** Someone at batch 1 reports
> 4-bit doubled their throughput. Someone at batch 128 reports it changed nothing.
> **Both measured correctly, on opposite sides of the crossover**, and neither
> result carries over to the other's setting.

**And then the correction that shapes how file formats are designed.**
Dequantization costs a few operations per weight. Whether that matters depends
entirely on the machine. At six operations per weight, the GPUs do not slow down at
all. The laptop falls from **22.9 to 8.9** tokens per second. It loses **61% of the
speed the bandwidth argument promised.**

{{maturity:ESTABLISHED}} Weight-only quantization, GGUF-style formats.
{{maturity:MATURE}} Roofline reasoning for decode.
{{maturity:EMERGING}} Bit allocation by measured sensitivity.

## 3. Prerequisites

You need {{ch:q-int8-int4}} for weight-only quantization and why it avoids the
outlier problem. You need {{ch:q-theory}} for {{eq:group-size-dominates}} and for
the $4^{-b}$ error law: each extra bit cuts the error by a factor of four. This
chapter's rule for splitting bits depends on that law. And you need
{{ch:tf-complexity}} for counting FLOPs.

## 4. Intuitive Explanation

### Decode reads everything and computes almost nothing

A *forward pass* (one run of the model) for one token does about $2P$ FLOPs, where
the model has $P$ parameters: one multiply and one add per weight. So for each byte
of weights read at $b$ bits:

$$ \text{intensity} = \frac{2P}{P\,b/8} = \frac{16}{b} \ \text{FLOPs per byte} $$

**At 4 bits that is 4.** Modern *accelerators* (GPUs and similar chips) need
hundreds. So decode is not just memory-bound. It is memory-bound by two *orders of
magnitude* — a factor of about a hundred. That is why the link between bits and
speed is so close to a straight line.

```text
   hardware                7B model:  16-bit   8-bit   4-bit   3-bit
   ─────────────────────              ──────   ─────   ─────   ─────
   laptop CPU, DDR5                      5.7    11.4    22.9    30.5
   Apple M-series, unified              28.6    57.1   114.3   152.4
   consumer GPU, GDDR6X                 71.4   142.9   285.7   381.0
   datacentre GPU, HBM3                239.3   478.6   957.1  1276.2
```

**Nothing about the model changed** across those columns. It does the same
*multiply-accumulates* (multiply two numbers, add to a running total) against the
same activations. The only change is how many bytes had to cross the bus. In plain
words: it is like a cook who works fast but waits for ingredients from a slow
delivery van. Send smaller boxes, and dinner arrives sooner.

### The crossover, and why people disagree

Arithmetic intensity grows with the *batch* — the number of sequences processed
together. That is because one read of a weight serves every sequence in the batch:

$$ \text{intensity}(B) = \frac{16B}{b} $$

Set that equal to the machine's FLOP-per-byte ratio, and you get the *crossover*
batch size:

```text
   hardware                FLOP/byte    16-bit   8-bit   4-bit
   ─────────────────────   ─────────    ──────   ─────   ─────
   laptop CPU, DDR5                6         6       3       2
   Apple M-series                 18        18       9       4
   consumer GPU                  160       160      80      40
   datacentre GPU                296       296     148      74
```

**Below the crossover, quantization is a speed technique. Above it, it is only a
memory technique.**

Now notice what quantizing does to the crossover itself. **Fewer bits means a
lower crossover**, because the same arithmetic is now spread over fewer bytes.
**Quantizing harder moves you closer to being compute-bound, so the gains from
quantizing shrink as you quantize.** In plain words: each halving of the bits buys
you a little less than the one before.

### Dequantization is free on a GPU and decisive on a CPU

You cannot multiply a quantized weight directly. First you must unpack it from its
*bit-packed* form (several small numbers squeezed into one byte). Then you multiply
it by its group's scale. That costs operations the 16-bit path does not pay.

```text
   extra ops/weight    laptop CPU   Apple M   consumer GPU   datacentre GPU
   ────────────────    ──────────   ───────   ────────────   ──────────────
                  0          22.9     114.3          285.7            957.1
                  6           8.9     114.3          285.7            957.1
                 20           3.2      45.5          285.7            957.1
                 60           1.2      16.1          285.7            957.1
```

**Both GPU columns stay the same.** At batch 1 there is so much idle arithmetic
that even sixty operations per weight is free.

**The laptop loses 61% of its speed at six operations.** Those six are an unpack, a
shift, a mask, a multiply, an add. That is not an exotic scheme. It is roughly what
any 4-bit format costs.

> **So the cost of quantization falls almost entirely on the machines with the
> least compute — which are exactly the machines quantization exists to serve.**

That explains a set of design choices that might otherwise look overly cautious:
fixed group sizes; *byte-aligned* packing (values that never straddle two bytes);
scales stored right next to the weights they scale; integer arithmetic wherever
possible. On a machine with six FLOPs per byte, **the unpacking step competes
directly with the matmul for the same scarce resource.**

**It also gives the honest version of the 4-bit argument.** The case is not that
3-bit is inaccurate — {{ch:q-int8-int4}} showed methods that handle it. **A
format's value is its bits-per-weight minus its unpacking cost, measured in the
local FLOP-per-byte currency.** And on the hardware where bits matter most,
unpacking is most expensive. In plain words: a smaller parcel helps only if you can
open it quickly.

### Not every tensor deserves the same bits

"4-bit quantization" almost always means every tensor gets four bits. **That is a
habit, not a result.**

{{sec:9-practical-example}} measures how sensitive each layer is by quantizing one
layer at a time. It finds a spread of **84.8×** across six layers of one small
network. In plain words: one layer is about eighty-five times as fragile as
another. **And the cause is outlier content, not size or position.** The largest
layer is among the least sensitive.

If you split bits so that each extra bit does the same amount of good everywhere,
you get **1.67×** less error at an average of 4 bits, and **2.34×** at 5. It costs
one forward pass per tensor, once, at quantization time.

**The rule most tools ship does almost nothing.** "Extra bits on the first and last
tensors" gave **0.88665** against uniform's **0.87784** — slightly worse. That is
because here the sensitive layers are in the *middle*. **A rule of thumb that tracks
something merely linked to what you care about works exactly as long as that link
holds. When it breaks, the rule fails silently.**

**And the bit-splitting itself fails at 3 bits.** It comes out **worse** than
uniform. That is because it is built on the $4^{-b}$ error law, which {{ch:q-theory}}
said stops holding below about 3 bits.

## 5. Formal Explanation

### 5.1 The decode roofline

A *roofline* model says a job takes as long as its slowest resource. For one decode
step:

$$ t_{\text{token}} = \max\!\left(\underbrace{\frac{P\,b/8 + M_{\text{kv}}}{\text{BW}}}_{\text{memory}},\ \underbrace{\frac{2PB + F_{\text{attn}}}{C}}_{\text{compute}}\right) $$ (eq:decode-roofline)

The first term is the memory time; the second is the compute time. At $B = 1$ the
first term is about a hundred times larger, so

$$ \text{tokens/s} \;\approx\; \frac{\text{BW}}{P\,b/8} \;\propto\; \frac{1}{b} $$ (eq:decode-is-bandwidth)

**{{eq:decode-is-bandwidth}} is the chapter's central claim.** The measured jump
from 71.4 → 285.7 across a 4× cut in bits is exactly this law at work.

### 5.2 Arithmetic intensity and the crossover

$$ I(B, b) = \frac{2PB}{P\,b/8} = \frac{16B}{b} \quad\text{FLOPs per byte} $$ (eq:arithmetic-intensity)

The machine is balanced at $I^{*} = C/\text{BW}$ — its compute rate divided by its
bandwidth. So decode becomes compute-bound at

$$ B^{*} = \frac{b}{16}\,\frac{C}{\text{BW}} $$ (eq:memory-bound-crossover)

**{{eq:memory-bound-crossover}} is linear in $b$.** This is the part that surprises
people: **quantizing lowers the crossover**. A 4-bit model on a datacentre GPU is
compute-bound above batch 74. The 16-bit model would still be memory-bound up to
batch 296.

### 5.3 Dequantization enters the compute term

$$ t_{\text{compute}} = \frac{2PB + d\,P}{C} $$ (eq:dequantization-cost)

Here $d$ is the number of operations per weight. **The $dP$ term does not depend on
the batch.** So it is pure overhead at batch 1, and it gets spread thin at large
batch. That is the opposite of the usual intuition that overhead matters less when
you are idle.

Quantization is a net win at batch 1 *iff* (if and only if)

$$ \frac{P b/8}{\text{BW}} \;>\; \frac{2P + dP}{C} \quad\Longleftrightarrow\quad \frac{b}{8} \,\frac{C}{\text{BW}} > 2 + d $$ (eq:dequant-viability)

**{{eq:dequant-viability}} is why the laptop row collapses.** Take $C/\text{BW} = 6$
and $b = 4$. The left side is 3, so any $d > 1$ makes the format compute-bound. On
the datacentre GPU the left side is 148, and $d$ would have to go above 146. In
plain words: the laptop can afford barely one extra operation per weight; the big
GPU can afford over a hundred.

### 5.4 Bit allocation

Suppose layer i has error $\varepsilon_i^2 \approx c_i\,4^{-b_i}$ and $n_i$
parameters. Here the constant measures how sensitive the layer is. You want to
minimise $\sum_i c_i 4^{-b_i}$ subject to $\sum_i n_i b_i = B_{\text{tot}}$ — a
fixed total bit budget. The *Lagrangian* (the standard calculus trick for
minimising under a constraint) gives

$$ \frac{c_i\,4^{-b_i}\ln 4}{n_i} = \lambda \quad \forall i \quad\Longrightarrow\quad b_i = \tfrac{1}{2}\log_{4}\frac{c_i}{n_i} + \text{const} $$ (eq:bit-allocation)

**{{eq:bit-allocation}} equalises the damage saved per bit spent.** A layer whose
errors matter 4× more gets exactly one more bit. You can also assign bits greedily,
one at a time, using the ratio $c_i 4^{-b_i}/n_i$. That is exact, because the
objective is *separable* (a sum of separate terms) and *convex* (bowl-shaped, with
one bottom).

> **IMPORTANT:** {{eq:bit-allocation}} inherits the $4^{-b}$ model from
> {{ch:q-theory}}'s {{eq:quantization-noise-variance}}. That model needs many
> quantization levels. **Below about 3 bits the model fails, and so does the
> allocation.** We measured it: at an average of 3 bits, allocation was *worse* than
> uniform. The rule needs a floor.

### 5.5 Why weight-only, and what it gives up

Weight-only quantization turns the weights back into floating point and does the
matmul in floating point. So it:

- **avoids the activation outlier problem entirely** ({{ch:q-int8-int4}}),
- **gets the full bandwidth benefit** of {{eq:decode-is-bandwidth}},
- **pays $dP$** in {{eq:dequantization-cost}},
- and **never uses integer tensor cores**, so above $B^{*}$ it has no advantage at
  all over a 16-bit model.

$$ \text{weight-only is right} \iff B \ll B^{*} $$ (eq:weight-only-rationale)

**{{eq:weight-only-rationale}} is the whole split between local and server
setups.** It is a statement about batch size, not about model quality.

## 6. Mathematical Foundation

### 6.1 The intensity gap, worked

At $B=1$, $b=4$: $I = 4$ FLOPs/byte. A datacentre GPU with 990 TFLOP/s and
3.35 TB/s has $I^{*} = 296$. (A TFLOP/s is a trillion operations per second; a TB/s
is a trillion bytes per second.)

$$ \frac{I}{I^{*}} = \frac{4}{296} = 1.4\% $$

**The arithmetic units are idle 98.6% of the time.** That is not a waste you can
tune away. It is built into *autoregressive* decode — producing text one token at a
time, each depending on the last. And it is the spare resource that *speculative
decoding* ({{ch:q-throughput-latency}}) spends.

### 6.2 The KV cache term, deferred

{{eq:decode-roofline}} has $M_{\text{kv}}$ in the memory term. That is the size of
the *KV cache*: the stored keys and values from earlier tokens that attention looks
back at. This chapter has set it to zero. That is fine while
$M_{\text{kv}} \ll P b/8$ — that is, while the context is short compared with the
model.

For a 7B model at 4 bits, $P b/8 = 3.5$ GB. A KV cache reaches that size at roughly
tens of thousands of tokens across the batch. So **for one user running a model
locally with a moderate context, the approximation holds.** For a server, it does
not. {{ch:q-activation-kv}} and {{ch:q-memory-math}} pick that up.

### 6.3 Where the allocation model breaks

{{eq:bit-allocation}}'s $c_i 4^{-b_i}$ needs $\varepsilon \ll$ signal: the error
must be small compared with the value. At $b = 2$, {{ch:q-theory}}'s
{{eq:effective-levels}} gives only one or two usable levels. The error is then about
as big as the value. The $4^{-b}$ curve is no longer even roughly right.

The measured failure sits exactly there. At an average of 3 bits, the allocation
pushed two layers down to 2 bits to pay for the outlier-heavy ones. The result was
**worse than uniform**.

> **MATH NOTE:** This is a general property of Lagrangian allocation, and it is
> worth recognising outside this chapter. The rule optimises a *model* of the goal,
> not the goal itself. So it will happily walk into the region where the model is
> wrong. It even prefers to, because that region looks cheap. **Any allocation built
> on an error law needs a floor at the edge of where that law holds.** That floor is
> not a safety margin. It is part of the derivation.

## 7. Internal Mechanics

The diagram shows the two sides of the roofline — memory and compute — and how
batch size and dequantization push on each.

```mermaid {#fig:decode-roofline caption="Decode at batch 1 sits far to the left of the roofline's knee: arithmetic intensity is about 4 FLOPs per byte against hardware that needs hundreds (eq:arithmetic-intensity). That is why bits map onto speed. Raising the batch moves right along the axis and crosses the knee at eq:memory-bound-crossover, after which quantization is memory-only. Dequantization cost adds a batch-independent term to the compute side (eq:dequantization-cost), which is free where compute is abundant and decisive where it is not."}
flowchart LR
    W["weights: P x b/8 bytes"] -->|"read once per token"| BUS["memory bandwidth"]
    BUS --> T["time per token"]
    A["arithmetic: 2 P B FLOPs"] --> C["compute"]
    DQ["dequantise: d x P ops<br/>batch-INDEPENDENT"] --> C
    C --> T
    T -->|"max of the two"| OUT["tokens/second"]
    B["batch size"] -->|"raises intensity<br/>16B/b"| KNEE{{"crossover<br/>eq:memory-bound-crossover"}}
    KNEE -->|"below: bits buy speed"| BUS
    KNEE -->|"above: bits buy only memory"| C
```

### 7.1 What a GGUF-style format is actually optimising

*GGUF* is the file format used by llama.cpp, a popular program for running models
on ordinary computers. Read its design choices through {{eq:dequant-viability}}:

| Choice | Why |
|---|---|
| fixed group size (32, 64, 256) | unpacking is a shift and mask, not a lookup |
| byte-aligned super-blocks | no cross-byte extraction on the hot path |
| scales adjacent to their weights | one cache line per group, not two streams |
| integer-only dequantisation paths | CPUs have far more integer than float throughput |
| per-tensor bit assignment (k-quants) | {{eq:bit-allocation}}, by heuristic |

**Every row is a way to make $d$ smaller.** On a machine with $C/\text{BW} = 6$,
that is where the speed is. (The *hot path* is the code that runs for every single
weight, so every saving there counts.)

### 7.2 Choosing a quantization level, in order

1. **Which side of {{eq:memory-bound-crossover}} are you on?** If you are above it,
   stop. Quantize for memory only, and pick the highest quality that fits.
2. **What is $d$ for your runtime and format?** {{eq:dequant-viability}} decides
   whether a smaller format is actually faster.
3. **Measure how sensitive each tensor is**, and split bits accordingly
   ({{eq:bit-allocation}}), with a floor at 3 bits.
4. **Check the group size.** {{ch:q-theory}} showed it is worth more than a bit and
   costs only a fraction of one.

### 7.3 Why the mixed formats have the names they do

A file labelled `Q4_K_M` bundles three decisions that this chapter has now pulled
apart. First, a nominal 4-bit width. Second, a *k-quant super-block* structure with
a particular group size. Third, a per-tensor split that gives some tensors more
bits. **The "4" is the least informative character in the name.**

The measured allocation in {{sec:9-practical-example}} is `[4, 6, 3, 3, 6, 4]` at an
average of four. That is what those formats try to approximate with a fixed rule.
**They get part of the way there.** The gap between rule and measurement is the
**0.88665 against 0.52636** in that table.

### 7.4 Prefill is the other half, and it is a different machine

Everything above is about **decode**. But a request has two phases, and they behave
in opposite ways.

**Prefill** processes the whole prompt at once. So every weight read serves as many
token positions as the prompt is long. A 2,000-token prompt has an arithmetic
intensity of $16 \times 2000 / b$. That is tens of thousands of FLOPs per byte, far
past any machine's balance point. **Prefill is compute-bound, always.**

That has three consequences. Keep them separate from the rest of the chapter.

- Quantization does not speed up prefill. With a sizeable $d$ it can even slow it
  down, because the dequantization work now competes for a resource that really is
  fully used.
- *Time-to-first-token* (how long before the first word appears) depends on compute
  and prompt length. *Inter-token latency* (the gap between later words) depends on
  bandwidth and model size. **Two different bottlenecks live in one request.**
- A benchmark that reports only "tokens per second" over a whole request averages
  two regimes. So its answer depends on the ratio of prompt to answer in whatever
  it happened to measure.

**That is why a useful benchmark reports time-to-first-token and inter-token latency
separately**, and why a format that wins on one can lose on the other.
{{ch:q-throughput-latency}} takes this apart properly. The point here is only that
{{eq:decode-is-bandwidth}} is a claim about one phase.

## 8. Implementation

The first listing computes the roofline for four kinds of real hardware. It finds
where the straight-line link between bits and speed holds, and the two places it
breaks.

```python {tier=A name=decode-is-bandwidth}
"""Why 4-bit took over local inference, and it is not about memory.

The usual explanation for weight-only quantization is that a smaller model fits
in less memory. That is true and it is the smaller half of the story.

The larger half is that decoding one token reads EVERY weight exactly once and
does almost no arithmetic with each one. That makes decode memory-bound by a wide
margin, so time per token is essentially the model's size in bytes divided by the
memory bandwidth -- and bits-per-weight maps almost linearly onto tokens per
second (eq:decode-is-bandwidth).

This listing works the roofline for real hardware numbers, finds where the
linearity holds, and then finds the two places it breaks.
"""
import numpy as np

# Rough published figures, used as orders of magnitude rather than as claims
# about any particular part.
HW = [
    ("laptop CPU, DDR5",        0.08e12,   0.5e12),
    ("Apple M-series, unified", 0.40e12,   7.0e12),
    ("consumer GPU, GDDR6X",    1.00e12, 160.0e12),
    ("datacentre GPU, HBM3",    3.35e12, 990.0e12),
]

MODELS = [("7B", 7e9), ("13B", 13e9), ("70B", 70e9)]
BITS = (16, 8, 5, 4, 3)


def bytes_per_token(P, bits):
    return P * bits / 8.0


def flops_per_token(P, batch=1):
    return 2.0 * P * batch


def decode_tps(P, bits, bw, comp, batch=1):
    """Roofline: the slower of reading the weights and doing the arithmetic."""
    t_mem = bytes_per_token(P, bits) / bw
    t_cmp = flops_per_token(P, batch) / comp
    return batch / max(t_mem, t_cmp), t_mem, t_cmp


print("Tokens per second at batch 1, from the roofline alone.")
print()
print(f"{'hardware':>26}{'model':>7}" + "".join(f"{str(b) + '-bit':>10}"
                                                for b in BITS))
print("-" * 83)
tps = {}
for hwname, bw, comp in HW:
    for mname, P in MODELS:
        row = [decode_tps(P, b, bw, comp)[0] for b in BITS]
        tps[(hwname, mname)] = row
        print(f"{hwname:>26}{mname:>7}" + "".join(f"{v:>10.1f}" for v in row))
    print()

print("Arithmetic intensity: FLOPs performed per byte of weights read.")
print()
print(f"{'batch':>7}" + "".join(f"{str(b) + '-bit':>10}" for b in BITS)
      + f"{'':>4}{'hardware needs':>16}")
print("-" * 65)
for batch in (1, 4, 16, 64, 256):
    ai = [2.0 * batch / (b / 8.0) for b in BITS]
    need = HW[3][2] / HW[3][1]
    print(f"{batch:>7}" + "".join(f"{v:>10.1f}" for v in ai)
          + f"{'':>4}{need:>16.0f}")

print()
print()
print("Where does decode stop being memory-bound? Crossover batch size.")
print()
print(f"{'hardware':>26}{'FLOP/byte':>11}" + "".join(f"{str(b) + '-bit':>10}"
                                                     for b in BITS))
print("-" * 87)
cross = {}
for hwname, bw, comp in HW:
    ratio = comp / bw
    xs = [ratio * (b / 8.0) / 2.0 for b in BITS]
    cross[hwname] = xs
    print(f"{hwname:>26}{ratio:>11.0f}" + "".join(f"{v:>10.0f}" for v in xs))

print()
print()
print("The correction: dequantization is work. Whether it matters depends")
print("entirely on the hardware. 7B at 4 bits, batch 1, tokens per second.")
print()
print(f"{'extra ops per weight':>22}" + "".join(f"{n.split(',')[0]:>16}"
                                                for n, _, _ in HW))
print(f"{'to unpack and scale':>22}")
print("-" * 86)
P7 = 7e9
dq_rows = {}
for dq in (0, 2, 6, 20, 60):
    vals = []
    for _, bw, comp in HW:
        t_mem = bytes_per_token(P7, 4) / bw
        t_cmp = (flops_per_token(P7) + dq * P7) / comp
        vals.append(1.0 / max(t_mem, t_cmp))
    dq_rows[dq] = vals
    print(f"{dq:>22}" + "".join(f"{v:>16.1f}" for v in vals))

lap = tps[("laptop CPU, DDR5", "7B")]
gpu = tps[("consumer GPU, GDDR6X", "7B")]
dc70 = tps[("datacentre GPU, HBM3", "70B")]
print(f"""
Read the first table across a row and the scaling is almost exactly linear in
the reciprocal of the bit-width. A 7B model on a consumer GPU: {gpu[0]:.1f}
tokens per second at 16 bits, {gpu[3]:.1f} at 4. Four times fewer bits, almost
exactly four times the speed (eq:decode-is-bandwidth).

Nothing about the model changed. The arithmetic is identical -- the same number of
multiply-accumulates against the same activations. What changed is how many bytes
had to cross the memory bus to perform it, and at batch 1 that is the whole cost.

The laptop row is why this became a movement rather than an optimisation.
{lap[0]:.1f} tokens per second at 16 bits is not usable; {lap[3]:.1f} at 4 bits
is slow but real. Quantization did not make local inference faster -- it made a
category of deployment exist.

The second table says why the effect is so clean. Arithmetic intensity at batch 1
and 4 bits is {2.0 * 1 / 0.5:.0f} FLOPs per byte of weights read. The datacentre
GPU in the table needs about {HW[3][2]/HW[3][1]:.0f} FLOPs per byte to keep its
arithmetic units busy. Decode at batch 1 is running at roughly one per cent of
the hardware's balance point, which is another way of saying the arithmetic units
are idle almost all of the time and the only thing that matters is the bus.

The third table turns that into the number worth memorising: the batch size at
which decode stops being memory-bound. On a datacentre GPU at 4 bits it is around
{cross['datacentre GPU, HBM3'][3]:.0f}. Below that batch, halving the bits nearly
halves the time. Above it, halving the bits does nothing at all, because the
weights are no longer what you are waiting for.

That single number explains a persistent disagreement in practice. Someone
running a model locally at batch 1 reports that 4-bit doubled their throughput
against 8-bit. Someone serving the same model at batch 128 reports it changed
nothing. Both measured correctly. They are on opposite sides of the crossover, and
neither result generalises to the other's setting.

Notice also what the crossover column does with bit-width. Fewer bits means a
LOWER crossover, because the same arithmetic is spread over fewer bytes. Quantizing
harder does not only speed up decode -- it moves you closer to being compute-bound,
so the returns to quantizing shrink as you quantize.

The last table is the correction, and it does not say what the folklore says.

A quantized weight cannot be multiplied. It must first be unpacked from its
bit-packed representation and multiplied by its group's scale, and that costs a
few operations per weight -- operations the 16-bit path does not pay.

On the GPU rows that cost is invisible. Both GPU columns read
{dq_rows[0][2]:.1f} and {dq_rows[0][3]:.1f} at zero extra operations and exactly
the same at SIXTY -- an absurdly expensive unpacking scheme, and the number does
not move at all. There is so much idle arithmetic capacity at batch 1 that the
unpacking is genuinely free.

The Apple row is the intermediate case and it is the instructive one:
{dq_rows[0][1]:.1f} tokens per second at zero, unchanged at six, and
{dq_rows[20][1]:.1f} at twenty. It has enough compute headroom to absorb a cheap
unpacking and not enough to absorb an elaborate one, which is exactly the regime
where format design decisions become visible in benchmarks and arguments start.

On the CPU row it is decisive. The laptop goes from {dq_rows[0][0]:.1f} tokens per
second to {dq_rows[6][0]:.1f} at six operations per weight and {dq_rows[60][0]:.1f}
at sixty. Six operations -- an unpack, a shift, a mask, a multiply, an add -- is
not an exotic scheme; it is roughly what any 4-bit format costs. And it has
already taken away {1 - dq_rows[6][0]/dq_rows[0][0]:.0%} of the speed the
bandwidth argument promised.

That is the finding, and it explains a design decision that otherwise looks like
conservatism. The formats that dominate CPU inference -- fixed group sizes,
byte-aligned packing, scales stored adjacent to the weights they scale, integer
arithmetic wherever possible -- are not aesthetic choices. On a machine with six
FLOPs of compute per byte of bandwidth, the unpacking step is competing directly
with the matmul for the same scarce resource, and a format that is elegant on
paper can arrive slower than a cruder one.

It also explains why the same format can be the obvious choice on a laptop and a
pointless one on a datacentre GPU. The bandwidth argument for quantization holds
everywhere below the crossover batch. The dequantization COST of quantization
falls almost entirely on the machines with the least compute -- which are exactly
the machines quantization exists to serve.

So the honest form of the 4-bit argument is not that 3-bit is inaccurate.
ch:q-int8-int4 showed methods that handle 3 bits and below. It is that a format's
value is its bits-per-weight MINUS its unpacking cost measured in the local
FLOP-per-byte currency, and on the hardware where the bits matter most the
unpacking is most expensive. Four bits with trivial unpacking has held its
position against three bits with clever unpacking for that reason rather than for
an accuracy one.""")
```

The first listing says how many bits to use. The second says where to put them.

```python {tier=A name=bit-allocation}
"""Not every tensor deserves the same number of bits.

"4-bit quantization" almost always means every weight tensor gets four bits. That
is a convention, not a result. Layers differ in how much their errors matter --
by width, by position, by what multiplies them -- and a fixed budget spent
uniformly is a fixed budget spent badly.

The k-quant families in llama.cpp already act on this, giving more bits to some
tensors than others by rule of thumb. This listing does it by MEASUREMENT: derive
each tensor's sensitivity, allocate bits to equalise the marginal damage
(eq:bit-allocation), and compare against uniform at exactly the same average
bits.
"""
import numpy as np

rng = np.random.default_rng(263)

# Layers of deliberately different shapes and scales, as a real network has.
SHAPES = [(64, 256), (256, 256), (256, 512), (512, 256), (256, 256), (256, 64)]
# What actually differs between real weight tensors: outlier content and
# effective rank, not just size. KIND says which structure each layer has.
KIND = ["plain", "outliers", "plain", "lowrank", "outliers", "plain"]
N = 3000


def make_net():
    Ws = []
    for (a, b), kind in zip(SHAPES, KIND):
        W = rng.normal(size=(a, b)) / np.sqrt(a)
        if kind == "outliers":
            cols = rng.choice(b, size=max(1, b // 40), replace=False)
            W[:, cols] *= 20.0
        elif kind == "lowrank":
            r = max(4, min(a, b) // 16)
            U = rng.normal(size=(a, r)); V = rng.normal(size=(r, b))
            W = (U @ V) / np.sqrt(a * r)
        Ws.append(W)
    return Ws


def quantize(W, bits, group=64):
    qmax = 2 ** (bits - 1) - 1
    flat = W.reshape(-1)
    pad = (-flat.size) % group
    f = np.concatenate([flat, np.zeros(pad)]).reshape(-1, group)
    s = np.maximum(np.max(np.abs(f), axis=1, keepdims=True) / qmax, 1e-12)
    q = (np.clip(np.round(f / s), -qmax, qmax) * s).reshape(-1)
    return q[:flat.size].reshape(W.shape)


WS = make_net()
X = rng.normal(size=(N, SHAPES[0][0]))


def forward(Ws):
    h = X
    for i, W in enumerate(Ws):
        h = h @ W
        if i < len(Ws) - 1:
            h = np.tanh(h)
    return h


REF = forward(WS)


def err(Ws):
    return float(np.linalg.norm(forward(Ws) - REF) / np.linalg.norm(REF))


def with_bits(bits_per_layer):
    return [quantize(W, b) for W, b in zip(WS, bits_per_layer)]


SIZES = np.array([a * b for a, b in SHAPES], float)
B_REF = 6

# Sensitivity: quantize ONE layer at the reference width, see what it costs.
sens = []
for i in range(len(WS)):
    Ws = [W.copy() for W in WS]
    Ws[i] = quantize(Ws[i], B_REF)
    sens.append(err(Ws) ** 2)
sens = np.array(sens)

print(f"Per-layer sensitivity, measured by quantizing one layer at {B_REF} bits.")
print()
print(f"{'layer':>7}{'shape':>14}{'params':>10}{'structure':>11}{'error':>12}"
      f"{'relative':>11}")
print("-" * 65)
for i, ((a, b), k) in enumerate(zip(SHAPES, KIND)):
    print(f"{i:>7}{f'{a}x{b}':>14}{int(SIZES[i]):>10,}{k:>11}"
          f"{np.sqrt(sens[i]):>12.5f}{sens[i]/sens.min():>10.1f}x")


def allocate(avg_bits, lo=2, hi=8):
    """Greedy on the marginal return. Raising a layer from b to b+1 cuts its
    error contribution by three quarters and costs SIZES[i] bits, so spend each
    bit where that ratio is largest (eq:bit-allocation). Exact for a separable
    convex objective, which this is."""
    b = np.full(len(WS), float(lo))
    budget = avg_bits * SIZES.sum()
    spent = (b * SIZES).sum()
    while True:
        gain = np.where(b < hi, 0.75 * sens * 4.0 ** (-b) / SIZES, -1.0)
        i = int(np.argmax(gain))
        if gain[i] <= 0 or spent + SIZES[i] > budget:
            break
        b[i] += 1
        spent += SIZES[i]
    return b.astype(int)


def heuristic(avg_bits, lo=2, hi=8):
    """The common rule of thumb: spend extra on the first and last tensors,
    and take it back from the largest ones."""
    b = np.full(len(WS), float(avg_bits))
    b[0] = min(hi, b[0] + 2)
    b[-1] = min(hi, b[-1] + 2)
    budget = avg_bits * SIZES.sum()
    order = np.argsort(-SIZES)
    k = 0
    while (b * SIZES).sum() > budget and k < 10 * len(b):
        i = order[k % len(order)]
        if b[i] > lo:
            b[i] -= 1
        k += 1
    return b.astype(int)


print()
print()
print("Uniform against measured allocation, at exactly the same average bits.")
print()
print(f"{'avg bits':>9}{'uniform':>11}{'heuristic':>12}{'measured':>11}"
      f"{'gain':>8}{'   allocation'}")
print("-" * 78)

for avg in (3, 4, 5, 6):
    bu = np.full(len(WS), avg, int)
    bh = heuristic(avg)
    bm = allocate(avg)
    eu, eh, em = err(with_bits(bu)), err(with_bits(bh)), err(with_bits(bm))
    print(f"{avg:>9}{eu:>11.5f}{eh:>12.5f}{em:>11.5f}{eu/em:>7.2f}x"
          f"   {list(bm)}")

b4 = allocate(4)
e4u, e4m = err(with_bits(np.full(len(WS), 4, int))), err(with_bits(b4))
b3 = allocate(3)
e3u, e3m = err(with_bits(np.full(len(WS), 3, int))), err(with_bits(b3))
b5 = allocate(5)
e5u, e5m = err(with_bits(np.full(len(WS), 5, int))), err(with_bits(b5))
e4h = err(with_bits(heuristic(4)))
print(f"""
The sensitivity table is the first result and the spread is the point. The same
operation -- 6-bit quantization with groups of 64 -- applied to one layer at a
time produces errors differing by a factor of {sens.max()/sens.min():.0f} across
six layers of one small network.

And the reason is legible in the structure column. The two layers with outlier
weights are {sens.max()/sens.min():.0f}x and
{sorted(sens)[-2]/sens.min():.0f}x more sensitive than the least sensitive one.
The low-rank layer is barely above the plain ones. Size hardly matters: the
largest layer here is one of the least sensitive.

That is ch:q-theory's result in a new form. Sensitivity is driven by outlier
content, which sets how coarse the step must be, and not by how big the tensor is
or where it sits. Uniform bit allocation therefore spends the same budget on a
layer whose errors matter eighty times more and one whose errors barely register.

The allocation rule follows from the error model. Quantization error falls like
4^-b, so raising a layer by one bit cuts its contribution by three quarters and
costs its parameter count in storage. Spend each bit where that ratio is largest
and you get the optimum, exactly, because the objective is separable and convex
(eq:bit-allocation).

The comparison table has three things in it and one of them is a failure.

At an average of 4 bits, uniform gives {e4u:.5f} and measured allocation gives
{e4m:.5f} -- a factor of {e4u/e4m:.2f}. At 5 bits, {e5u/e5m:.2f}x. The 4-bit
allocation is {list(b4)}: six bits for each outlier-laden layer, three for the
large plain ones, four for the small plain ones. Not monotone in depth, not
monotone in size, and not something a rule would have produced.

The heuristic column is what actually ships in most quantized model files:
spend extra on the first and last tensors, take it back from the largest. At 4
bits it gives {e4h:.5f} against uniform's {e4u:.5f} -- essentially nothing.

That is worth dwelling on rather than skipping. The rule encodes a positional
correlation: first and last tensors are often smaller and often matter more. Here
the sensitive layers are in the MIDDLE, because sensitivity came from outlier
structure rather than from position, and the rule had no way to know. A heuristic
that tracks a correlate of the thing you care about works exactly as long as the
correlation holds, and fails silently when it does not.

Now the failure row, which is the most useful line in the table. At an average of
3 bits, allocation gives {e3m:.5f} against uniform's {e3u:.5f} -- it is
{e3u/e3m:.2f}x, meaning WORSE. The allocation was {list(b3)}: it took two layers
down to 2 bits to fund the outlier layers, and at 2 bits the error model that
justified the whole procedure has stopped being true.

ch:q-theory flagged this in advance: the 4^-b law comes from treating quantization
error as small uniform noise, and below about 3 bits the error is comparable to
the signal, not uniform, and correlated with the value. The allocation rule is
derived from a model, and it fails precisely where the model does -- which is a
better argument for knowing where a model applies than any amount of warning
about it.

So the practical shape. Bit allocation by measured sensitivity is worth roughly a
factor of two at average widths of four and above, it costs one forward pass per
tensor at quantization time, and it must be floored above the width where the
error model holds. It is a refinement on top of group size and outlier handling
rather than a substitute -- ch:q-theory measured outliers costing 16x at fixed
bit-width, and nothing here approaches that.

And it inherits ch:q-int8-int4's dependency: the sensitivity profile is measured
on data, so a profile from the wrong distribution allocates bits to the layers
that mattered for someone else's workload. The measurement is cheap; using the
right data for it is the part that requires attention.""")
```

## 9. Practical Example

**Decode is bandwidth.** Arithmetic intensity at batch 1 and 4 bits is **4 FLOPs per
byte**, against a datacentre GPU's **296**. So the arithmetic units are idle
**98.6%** of the time. That is why {{eq:decode-is-bandwidth}} holds tightly. A 7B
model on a consumer GPU runs at **71.4** tokens per second at 16 bits, and at
**285.7** at 4. **Four times fewer bits, four times the speed, identical
arithmetic.**

**On a laptop, 5.7 against 22.9.** That is the difference between unusable and slow
but real. **Quantization made a category of deployment exist.**

**The crossover decides whether any of that applies.**
{{eq:memory-bound-crossover}} puts it at batch **74** on a datacentre GPU at 4 bits,
**40** on a consumer GPU, and **2** on a laptop CPU. Below it, bits buy speed. Above
it, bits buy only memory.

> **IMPORTANT:** This settles the recurring disagreement. Batch-1 users report
> 4-bit doubling throughput; batch-128 users report no change. **Both are correct
> and on opposite sides of {{eq:memory-bound-crossover}}.** And note that the
> crossover is *linear in $b$*: **quantizing harder moves you closer to
> compute-bound**, so the returns shrink as you go.

**Dequantization cost is free on a GPU and decisive on a CPU.** At six extra
operations per weight, both GPU columns are **unchanged** — even at sixty. Meanwhile
the laptop falls **22.9 → 8.9**, losing **61%**. The Apple row is the instructive
middle case: unchanged at six, but **114.3 → 45.5** at twenty.

**{{eq:dequant-viability}} explains it exactly.** At $C/\text{BW} = 6$ and 4 bits the
budget is $d < 1$. At $C/\text{BW} = 296$ it is $d < 146$. **The cost of
quantization falls on the machines quantization exists to serve.** That is why
GGUF-style formats are designed around cheap unpacking rather than around the
fewest possible bits.

**Then bit allocation.** Per-layer sensitivity varies **84.8×** across six layers.
**The cause is outlier content.** The two outlier-heavy layers are 84.8× and 60.8×
as sensitive as the least sensitive one. Meanwhile the largest layer is among the
least sensitive, and the low-rank one is only slightly raised. (A *low-rank* layer
is one whose weight matrix is built from just a few underlying patterns.)

**Measured allocation beats uniform by 1.67× at 4 bits and 2.34× at 5.** The 4-bit
allocation comes out as `[4, 6, 3, 3, 6, 4]`. It does not simply rise with depth,
and it does not simply follow size.

**The rule that ships does almost nothing.** Bonus bits on the first and last
tensors gave **0.88665** against uniform's **0.87784**. That is because here
sensitivity came from outlier structure, not position. **A rule of thumb that tracks
a stand-in works only until the stand-in stops matching.**

**And the allocation fails at 3 bits.** It gives **1.14539** against uniform's
**1.01485**. It paid for the outlier layers by pushing two layers down to 2 bits,
where {{ch:q-theory}}'s $4^{-b}$ law no longer holds. **The rule walks into the
region where its own model is wrong, because that region looks cheap.**

## 10. Production Considerations

**First, find out which side of {{eq:memory-bound-crossover}} you are on.** It
decides whether this chapter applies at all.

**Measure $d$ for your runtime**, not for the format in the abstract. The same file
can be fast in one program and slow in another.

**Benchmark on the kind of hardware you will deploy on.** A format comparison on a
GPU tells you nothing about a laptop, as {{eq:dequant-viability}} shows.

**Report tokens per second together with the batch size.** Without the batch size,
the number cannot be interpreted.

**Split bits by measured sensitivity** where your tools allow, with a floor at 3
bits.

**Read format names as three decisions**, not one: width, group structure, and
per-tensor allocation.

**Do not forget the KV cache term** once the context grows. {{ch:q-memory-math}}
makes it explicit.

## 11. Common Mistakes

**Explaining weight-only quantization as a memory technique.** It is mainly a
bandwidth technique.

**Applying a batch-1 benchmark to a serving deployment**, or the reverse.

**Assuming a smaller format is always faster.** See
{{eq:dequant-viability}}.

**Comparing formats on the wrong kind of hardware.**

**Giving every tensor the same bits** just because the file format's name has one
number in it.

**Pushing an allocation below 3 bits** because the arithmetic said to.

**Forgetting that quantizing lowers the crossover**, so the second halving is worth
less than the first.

## 12. Failure Modes

**A 3-bit model is slower than a 4-bit one.** Cause:
{{eq:dequant-viability}}. The unpacking cost was bigger than the bandwidth saving.

**Quantization gave no speedup on the server.** Cause: you are above
{{eq:memory-bound-crossover}}. This is expected.

**Speed differs by 3× between two runtimes on the same file.** Cause: a different
$d$. The format is not the implementation.

**Allocation made quality worse.** Cause: a layer fell below the range where the
error model holds.

**A local benchmark does not match a published one.** Cause: different bandwidth,
different $d$, or a different batch size — usually all three.

**Long contexts eat away the speedup.** Cause: $M_{\text{kv}}$ growing into the
memory term of {{eq:decode-roofline}}.

## 13. Alternatives

| Alternative | Trades | When |
|---|---|---|
| 16-bit weights | bandwidth | above the crossover; quality-critical |
| 8-bit weight-only | half the saving | when 4-bit quality is marginal |
| 4-bit + group scales | unpacking cost | local inference; the default |
| sub-3-bit ({{cite:egiazarian2024aqlm}}) | decode speed | memory-bound above all else |
| W8A8 integer | calibration | above the crossover, on integer hardware |
| a smaller model at 8 bits | capability | {{cite:dettmers2023case4bit}} settled this |
| speculative decoding | a draft model | spends the idle 98.6% instead |

**The last row is the most interesting alternative**, and it is not really an
alternative. It attacks the same idleness from the other side. Instead of using less
bandwidth, it uses the spare arithmetic to check several tokens at once. (A small
*draft model* guesses ahead, and the big model checks the guesses together.)
{{ch:q-throughput-latency}} develops it, and **the two combine.**

## 14. Evaluation

**Report the batch size with every throughput number.**

**Report the hardware's bandwidth and FLOP rate**, or the result does not transfer
to other machines.

**Report the runtime and its version**, since $d$ depends on the implementation.

**Report the group size and the per-tensor allocation**, not just the nominal
width.

**Report the context length**, because $M_{\text{kv}}$ enters
{{eq:decode-roofline}}.

## 15. Advanced Concepts

**The idle arithmetic is a budget you can spend.** {{maturity:MATURE}}
{{sec:6-mathematical-foundation}}'s 98.6% idleness is what speculative decoding,
Medusa-style multi-token heads, and batched verification all spend. (*Multi-token
heads* are extra outputs that guess several future tokens at once.) **Seeing decode's
idleness as a budget rather than as waste changes how you think about every
optimisation.**

**Formats are designed together with kernels.** {{maturity:ESTABLISHED}}
{{eq:dequant-viability}} means you cannot judge a format apart from the code that
unpacks it. **A published bits-per-weight figure is half a specification.** This is
exactly what {{ch:q-theory}}'s group-size argument found for quality.

**Splitting bits by sensitivity has poor tool support.** {{maturity:EMERGING}}
{{eq:bit-allocation}} is simple and needs one forward pass per tensor. Yet almost no
quantization pipeline offers it. The k-quant rules of thumb are a position-based
stand-in for it. {{sec:9-practical-example}} shows they can capture almost nothing.

**Lagrangian allocation walks into the region where its own model fails.**
{{maturity:MATURE}} This is a general lesson. An optimiser working on a modelled
goal prefers the region where the model guesses the cost too low. **The floor is
part of the derivation, not a safety margin.**

**Bandwidth is the scaling axis nobody plans for.**
{{maturity:RESEARCH FRONTIER}} Compute has grown far faster than memory bandwidth.
So $C/\text{BW}$ rises with every hardware generation. That raises
{{eq:memory-bound-crossover}} and makes decode *more* memory-bound over time.
**Quantization is becoming more valuable for structural reasons, quite apart from
any new algorithm.**

## 16. Connection to Previous Chapters

{{ch:q-int8-int4}} explains why weight-only quantization avoids outliers. That is
the quality half of the argument. This chapter adds the speed half.
{{ch:q-theory}}'s $4^{-b}$ law is what {{eq:bit-allocation}} optimises. The edge of
where that law holds is what the allocation runs into at 3 bits. Its group-size
result and this chapter's format-design result are the same claim in two
currencies: **the number people quote is not the number that matters.**
{{ch:tf-complexity}} supplies the FLOP counts.
Looking forward: {{ch:q-activation-kv}} adds $M_{\text{kv}}$ to
{{eq:decode-roofline}}. {{ch:q-memory-math}} makes the whole memory budget explicit.
{{ch:q-runtimes}} is about which programs implement $d$ well. And
{{ch:q-throughput-latency}} spends the idleness this chapter measured.

## 17. Exercises

1. Derive {{eq:arithmetic-intensity}}. Compute it for batch 8 at 4 bits.
2. Use {{eq:memory-bound-crossover}} to find the crossover batch for a machine with
   2 TB/s and 400 TFLOP/s, at 4 and at 8 bits.
3. Use {{eq:dequant-viability}} to find the largest $d$ that keeps a 4-bit format
   memory-bound at batch 1 on the Apple row.
4. Derive {{eq:bit-allocation}} from the Lagrangian. Show that a 4× sensitivity ratio
   corresponds to exactly one bit.
5. In `decode-is-bandwidth`, add a KV-cache term for a 32k context and recompute the
   7B rows. When does the cache outweigh the weights?
6. In `bit-allocation`, raise the floor from 2 bits to 3 and re-run the average-3
   row. Does the failure go away?
7. Explain why {{eq:memory-bound-crossover}} being linear in $b$ means the second
   halving of bit-width is worth less than the first.
8. For your own machine: measure the bandwidth, compute the crossover, and check it
   against a benchmark at two batch sizes.

## 18. Interview Questions

1. Why does 4-bit quantization roughly quadruple decode speed?
2. What is the arithmetic intensity of decode at batch 1, and why does it matter?
3. At what batch size does quantization stop helping speed?
4. Two engineers disagree about whether 4-bit is faster. How do you settle it?
5. Why is dequantization free on a GPU but not on a CPU?
6. Why is a 3-bit format sometimes slower than a 4-bit one?
7. Why do GGUF-style formats use fixed group sizes and byte alignment?
8. How would you decide how many bits each tensor gets?
9. Why does that allocation fail at very low average bit-widths?
10. Why is decode getting *more* memory-bound with each hardware generation?

## 19. Research Questions

1. {{eq:dequant-viability}} makes a format's value depend on the hardware. Is there
   a family of formats that is *Pareto-optimal* (cannot be beaten on every count at
   once) across the whole $C/\text{BW}$ range? Or is a split into many formats
   unavoidable?
2. {{eq:bit-allocation}} needs a floor. Is there an error model that is valid below
   3 bits and still supports allocation, given that codebook methods change the
   representation entirely?
3. How much of the k-quant rules' benefit comes from position, and how much would
   measurement add on real models?
4. Decode's 98.6% idleness is spent by speculation. What is the most that could in
   theory be recovered, and how close do current methods get?
5. If $C/\text{BW}$ keeps rising, at what bit-width will the unpacking cost and the
   bandwidth saving cross for a laptop-class machine in five years?

## 20. Chapter Summary

**Weight-only quantization is a bandwidth technique, not a memory one.** Decode
reads every weight once and does **4 FLOPs per byte** at 4 bits. The hardware needs
**296**. So the arithmetic units are idle **98.6%** of the time, and
{{eq:decode-is-bandwidth}} maps bits onto speed almost exactly: **71.4 → 285.7**
tokens per second across a 4× cut in bits, with identical arithmetic. **On a laptop,
5.7 → 22.9 — the difference between unusable and real.**

**The crossover decides whether that applies at all.**
{{eq:memory-bound-crossover}} puts it at **batch 74** on a datacentre GPU at 4 bits,
**40** on a consumer GPU, and **2** on a laptop. **Batch-1 and batch-128 reports of
the same change are both correct, and neither transfers.** And because the crossover
is linear in $b$, **quantizing harder shrinks the gains from quantizing.**

**Dequantization cost is free where compute is plentiful and decisive where it is
not.** Six operations per weight leave both GPU columns **unchanged**, and cost the
laptop **61%** of its speed ({{eq:dequant-viability}}). **The cost falls almost
entirely on the machines quantization exists to serve.** That is why GGUF-style
formats optimise unpacking rather than bits, and why the honest 4-bit argument is
about $d$, not about accuracy.

**And not every tensor deserves the same bits.** Sensitivity varied **84.8×** across
six layers, driven by **outlier content rather than size or position**. Measured
allocation beat uniform by **1.67×** at 4 bits and **2.34×** at 5, for one forward
pass per tensor. **The rule that ships — extra bits at the ends — captured almost
nothing here (0.88665 against 0.87784)**, because the sensitive layers were in the
middle.

**And the allocation broke at 3 bits**, coming out worse than uniform. That is
because {{eq:bit-allocation}} optimises {{ch:q-theory}}'s $4^{-b}$ law, and it walks
straight into the region where that law fails. **A floor at the edge of the model's
valid range is part of the derivation.**

That leaves the sentence this chapter shares with {{ch:q-theory}}: **the number
people quote is not the number that matters.** There it was group size against
bit-width. Here it is unpacking cost and per-tensor allocation against the "4" in a
filename.

## 21. Further Reading

{{cite:dettmers2023case4bit}} for why 4 bits is the default. Read it alongside
{{eq:dequant-viability}}: the paper settles the accuracy question, and this chapter
supplies the speed constraint that keeps 4 bits there.
{{cite:pope2022inference}} for the roofline framing, which
{{ch:q-throughput-latency}} develops properly. This chapter uses only its batch-1
corner.
{{cite:frantar2023gptq}} and {{cite:lin2023awq}} for the methods that produce the
weights this chapter serves. Both target exactly the weight-only setup
{{eq:weight-only-rationale}} describes.
{{cite:egiazarian2024aqlm}} for sub-3-bit formats, read against
{{eq:dequant-viability}}. The memory win is real, and the decode cost is the binding
constraint. That is the trade this chapter prices.
