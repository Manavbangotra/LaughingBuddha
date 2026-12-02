---
id: inf-cpu-gpu
number: 197
part: XXIII
tier: full
status: draft
requires: [three-properties-break-the-stack, variance-not-mean-drives-wait,
           streaming-capacity-is-set-by-ttft, access-shape-decides-the-store]
provides: [decode-is-bandwidth-bound, batch-is-the-mechanism-not-an-optimisation,
           kv-traffic-overtakes-weights, phases-want-different-hardware]
citations: [pope2022inference, kwon2023pagedattention, dao2022flash,
            patel2023splitwise]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Compute the *arithmetic intensity* of a forward pass. This is the number of operations
  the model does for each byte it reads from memory. You will place it against a device's
  *balance point*, the intensity at which that device's maths and memory are evenly matched.
- Explain why decode (writing the answer) is limited by memory bandwidth, while prefill
  (reading the prompt) is limited by compute. This happens *in the same request on the same
  hardware*. You will also see what that means for how you design a system.
- Explain why batching is the mechanism that makes a GPU worth using for decode at all. It is
  not an optimisation you add at the end.
- Compute the context length at which reading the KV cache costs more than reading the
  weights. You will show why a bigger batch moves that crossover *closer*.
- Explain why running a model on a CPU is worse by a factor that depends on batch size. It
  is not worse by the ratio of the FLOP figures printed on the datasheets.

## 2. Why This Matters

{{part:22}} treated the model as a sealed component. It had a price and a spread of
response times, and that was enough. This part opens the box. The first thing inside is a
fact that changes how you should think about everything built on top of it.

**A GPU is a machine for doing arithmetic, and decode barely does any.** To generate one
token, the GPU must read every weight in the model. It then does two operations per weight:
a multiply and an add. That is an arithmetic intensity of about **1 operation per byte**. A
current datacentre GPU needs **295** operations per byte before its arithmetic units become
the thing that limits speed ({{eq:decode-is-bandwidth-bound}}). In plain words: the GPU's
maths units can work almost three hundred times faster than memory can feed them.

{{sec:9-practical-example}} measures what this costs. At batch 1 (one request at a time),
that GPU runs decode at **0.3% of its peak arithmetic**. Over ninety-nine percent of the
silicon sits idle, waiting for weights to arrive from memory.

Batching is what fixes it. *Batching* means handling many requests together in one step.
Calling it an "optimisation" undersells it. Going from batch 1 to batch 256 lifts
utilisation from **0.3%** to **86.7%**. It lifts throughput from **239** to **61,257**
tokens per second ({{eq:batch-is-the-mechanism-not-an-optimisation}}). That is about 256
times as much work from the same chip.

But the second listing in this chapter finds the limit. The *KV cache* is the stored memory
of each conversation so far. Traffic to the KV cache grows with the batch, while traffic to
the weights does not. So **every increase in batch size moves the crossover closer**. The
crossover is the context length where reading the cache starts to cost more than reading the
weights. At batch 1 the cache overtakes the weights at 24,704 tokens of context. At batch
128 it overtakes them at just **193** ({{eq:kv-traffic-overtakes-weights}}).

## 3. Prerequisites

You need the expense property from {{ch:sd-architecture}}
({{eq:three-properties-break-the-stack}}): model calls are expensive. This chapter explains
where that expense physically comes from.

Two results from {{ch:sd-async}} come back here: {{eq:variance-not-mean-drives-wait}}
and {{eq:streaming-capacity-is-set-by-ttft}}. Those chapters planned around how much the
service time varies. That variation starts in the mechanisms you will see here.

{{eq:access-shape-decides-the-store}} from {{ch:sd-storage}} used the same "reads per
byte" reasoning, one level further up the stack. Keep that parallel in mind.

{{ch:tf-masking-kv}} explains the KV cache, and {{ch:q-memory-math}} explains the memory
arithmetic. This chapter does not derive either of them again.

## 4. Intuitive Explanation

Here is the thing that surprises people who come from ordinary systems engineering.

You buy a GPU because it does an enormous number of multiply-adds per second. The
datasheet says a current datacentre part does roughly a quadrillion of them (a million
billion). That number is real. But for the main phase of serving a language model, it
hardly matters at all.

The reason is that arithmetic units are useless without *operands*, the numbers they work
on. Operands come from memory. So what really matters is a ratio: **how many operations do
you perform for each byte you fetch?** Call it *arithmetic intensity*. Every device has a
*balance point*. That is the intensity at which its arithmetic units and its memory system
are exactly matched. Below it, you are waiting on memory, and the FLOP number is
decoration. Above it, you are busy doing arithmetic, and the bandwidth number is
decoration.

Think of a kitchen with a very fast chef and a slow delivery van. If each ingredient needs
only one quick chop, the chef spends most of the day waiting for the van. The chef's speed
is irrelevant. Only the van's speed matters.

Now ask what generating one token involves. The token's internal representation flows
through every layer, multiplying against every weight matrix. That means reading the entire
model: fourteen gigabytes for a 7-billion-parameter model stored in 16-bit numbers. And it
does about two operations per weight.

Two operations per two bytes. **An arithmetic intensity of one.** Against a balance point
of nearly three hundred.

This is not a problem with how the code is written. No clever *kernel* (a program that runs
on the GPU) can fix it. Every weight genuinely takes part, and each one is genuinely used
only once. You are running a machine built for arithmetic on a job made almost entirely of
moving data around.

This is where batching comes in, and it is worth being precise about what it does. Batching
does not make each request faster. It makes the *weight read shared*. Suppose sixty-four
sequences each need their next token. One pass over the weights serves all sixty-four. The
bytes read stay the same, and the operations multiply by sixty-four. So the intensity
multiplies by sixty-four. In the kitchen picture: one delivery now feeds sixty-four dishes,
so the chef finally has enough to do.

That is why batching is not a tuning knob you turn at the end. **It is the mechanism by
which a GPU becomes worth using for decode at all.** A serving system that cannot batch is
running expensive hardware at a fraction of a percent of what it can do.

Now comes the complication. It is the one that shapes the rest of this part.

Attention does not read weights. It reads the *keys and values of every previous token*.
That stored data, the KV cache, belongs to one sequence only. Sequence A's history is no use
to sequence B. So when you batch sixty-four sequences, you share one weight read, but you
still do sixty-four separate cache reads.

At short context nobody notices. The cache is tiny next to fourteen gigabytes of weights. At
long context the cache becomes the whole cost, and batching is now sharing a part of the
cost that no longer matters. **The harder you batch, the sooner you reach that point.**
That is an unpleasant shape. It means the two things you want, large batches and long
context, fight each other.

## 5. Formal Explanation

Let a model have $P$ parameters stored at $b$ bytes each. A forward pass over $n$
tokens does about $2Pn$ floating-point operations. That is two per parameter per token,
counting one multiply and one add. The pass reads $Pb$ bytes of weights, **once,
regardless of $n$**. In plain words: the number of tokens changes the maths, but not the
reading.

Arithmetic intensity is operations per byte:

$$ I(n) \;=\; \frac{2Pn}{Pb} \;=\; \frac{2n}{b} $$ (eq:decode-is-bandwidth-bound)

The model size cancels out. So intensity is **independent of model size**, and it grows in
a straight line with the number of tokens in the pass. At $b = 2$ bytes, $I(n) = n$. One
token gives intensity 1, and $n$ tokens give intensity $n$.

Write $n_p$ for the prompt length and $m$ for the decode batch size. Then the two phases
of one request have these intensities:

$$ I_{\text{prefill}} = \frac{2n_p}{b}, \qquad I_{\text{decode}} = \frac{2m}{b}, \qquad \frac{I_{\text{prefill}}}{I_{\text{decode}}} = \frac{n_p}{m} $$ (eq:phases-want-different-hardware)

A prompt is usually hundreds of tokens long. A batch you can actually reach during decode is
usually tens of sequences. So that ratio is well above one in realistic serving. **The two
phases of a single request differ in arithmetic intensity by an order of magnitude** (about
ten times). That is why no single device setup is right for both.

Take a device with peak throughput $F$ operations per second and memory bandwidth $B$ bytes
per second. Its balance point is $I^\star = F/B$. The time for one pass is

$$ T(n) \;=\; \max\!\left(\frac{Pb}{B},\; \frac{2Pn}{F}\right) $$

The first term is the time to read the weights. The second is the time to do the maths.
Whichever is bigger wins. The pass is memory-bound when $I(n) < I^\star$, and compute-bound
otherwise. Below the balance point, $T$ is *constant in $n$*. Processing four tokens
together takes the same wall-clock time as processing one. That single fact is the whole
economic argument for batching.

The fraction of peak arithmetic you actually get is

$$ U(n) \;=\; \frac{2Pn}{T(n)\,F} \;=\; \min\!\left(\frac{I(n)}{I^\star},\; 1\right) $$ (eq:batch-is-the-mechanism-not-an-optimisation)

So utilisation is simply your intensity divided by the balance point, capped at one.

Now add the cache. Suppose you attend over $c$ earlier tokens. The model has $L$ layers,
$h_{kv}$ key-value heads, and head dimension $d_h$. Then each sequence reads

$$ K(c) \;=\; 2\,L\,c\,h_{kv}\,d_h\,b $$

bytes. (The 2 is there because you store both a key and a value.) For a batch of $m$
sequences, the total traffic is $Pb + mK(c)$. You read the weights once and the cache $m$
times. The crossover context $c^\star$ is the context where cache traffic equals weight
traffic. It satisfies

$$ c^\star(m) \;=\; \frac{Pb}{m \cdot 2Lh_{kv}d_h b} \;=\; \frac{c^\star(1)}{m} $$ (eq:kv-traffic-overtakes-weights)

**The crossover is inversely proportional to batch size.** Doubling the batch halves the
context at which batching stops helping.

## 6. Mathematical Foundation

*Batching efficiency* compares two things. The first is the throughput you get at batch
$m$. The second is $m$ times the throughput at batch 1, which is what perfect batching would
give. It follows directly from the traffic model:

$$ E(m, c) \;=\; \frac{m\,\bigl(Pb + K(c)\bigr)}{m\,Pb + m\,K(c)} \cdot \frac{1}{1} \;=\; \frac{Pb + K(c)}{Pb/m + K(c)} \cdot \frac{1}{m} \cdot m $$

which simplifies to

$$ E(m, c) \;=\; \frac{Pb + K(c)}{\dfrac{Pb}{m} + K(c)} \cdot \frac{1}{m} \cdot m \;=\; \frac{m\bigl(Pb + K(c)\bigr)}{Pb + mK(c)} \cdot \frac{1}{m} $$

To write it cleanly, let $\rho = K(c)/Pb$ be the cache-to-weight ratio. That is how many
bytes of cache one sequence reads for every byte of weights. Then:

$$ E(m, \rho) \;=\; \frac{1 + \rho}{1 + m\rho} $$

Two limits make this concrete. As $\rho \to 0$, which means short context, $E \to 1$ and
batching is free. As $\rho \to \infty$, which means long context, $E \to 1/m$. Then batch
$m$ delivers only the throughput of a single sequence. The traffic of the other $m-1$
sequences is pure overhead. In plain words: at very long context, a batch of a hundred does
the work of one.

The half-efficiency point, $E = 1/2$, sits at $\rho = 1/(m-2)$. So for large $m$, the
context you can use shrinks like $1/m$. This is the formal meaning of "the harder you batch,
the sooner batching stops helping." It is also why {{eq:kv-traffic-overtakes-weights}} is a
limit built into the architecture, not an observation you can tune away.

The lever that moves it is $h_{kv}$, the number of key-value heads. Since $K \propto h_{kv}$,
cutting the key-value heads by a factor $g$ scales $\rho$ by $1/g$ and moves $c^\star$ by
$g$. **Grouped-query attention is a serving-throughput decision made at training time.**
(*Grouped-query attention* lets several query heads share one key-value head, so there are
fewer key-value heads to store.) {{sec:9-practical-example}} measures it lifting batch-32
efficiency at 32k context from **5.4%** to **44.8%** at the multi-query limit, where all
query heads share a single key-value head.

## 7. Internal Mechanics

**Why prefill is different.** A prompt of $n_p$ tokens goes through the model all
together. By {{eq:decode-is-bandwidth-bound}}, that gives intensity $n_p$. A 900-token
prompt has intensity 900, which is above every balance point in the table in
{{sec:9-practical-example}}. So **prefill is compute-bound on the same hardware where
decode is memory-bound**. It happens in the same request, seconds apart
({{eq:phases-want-different-hardware}}). {{cite:pope2022inference}} sets out this split
formally, and {{cite:patel2023splitwise}} builds a system on it.

**Where FlashAttention fits.** {{cite:dao2022flash}} goes after a third source of traffic:
the $n \times n$ matrix of attention scores. During *prefill*, that matrix would otherwise be
written to and read back from high-bandwidth memory (HBM, the GPU's main memory).
FlashAttention helps prefill more than decode. At decode, the scores form a vector of length
$c$, not a full matrix. That is why FlashAttention's headline speedups come from training
and long-prompt workloads.

**What paging buys and what it cannot.** {{cite:kwon2023pagedattention}} introduced a
*paged* cache. It removes *fragmentation*, the wasted gaps in memory. Sequences of different
lengths can share memory without each reserving a worst-case block. *Continuous batching*
lets sequences join and leave a running batch at any step. Both raise the batch size $m$
you can *actually reach*, by a lot. But neither makes $K(c)$ shared. Different sequences
really do have different histories. So both improve the constant and leave the shape of
{{eq:kv-traffic-overtakes-weights}} unchanged.

**Why CPU inference is not simply worse.** A server CPU has roughly 100× less compute than
a previous-generation datacentre GPU. It has only roughly 5× less bandwidth. For a job that
is limited by bandwidth, the gap that matters is the *bandwidth* ratio.
{{sec:9-practical-example}} finds that batch-1 decode costs **4.3×** more on CPU, not the
**309×** that the FLOP datasheets suggest. The ratio widens as the batch grows, because
batching shifts the work toward compute, which is exactly where the CPU is weakest.

**Why the balance point is rising.** Each new hardware generation has grown peak arithmetic
faster than memory bandwidth. In the table in {{sec:9-practical-example}}, the current
datacentre part has 3.2x the compute of the previous one but only 1.6x the bandwidth. That
moves the balance point from 153 to 295. The trend has held for a decade, and there is no
sign of it reversing. Adding arithmetic units is a matter of chip area. Adding bandwidth is
a matter of pins and power, which are much harder to grow.

The consequence for this chapter is uncomfortable. **The batch size needed to keep a
device fully busy grows with every generation.** So the same workload that used the
previous part well leaves the current one idle. A team that upgrades its hardware without
raising batch size can see a *regression*: cost per token goes up, not down.
{{sec:12-failure-modes}} lists this for that reason.

**Quantisation as a bandwidth intervention.** *Quantisation* stores each weight in fewer
bits. Halving $b$ halves weight traffic. By {{eq:decode-is-bandwidth-bound}}, it also
doubles intensity. When you are memory-bound, that is a straight doubling of decode
throughput. So quantisation pays off more at serving time than its compute savings alone
would suggest. {{ch:q-memory-math}} has the detail. The point here is *which* term it acts
on: the bytes, not the operations.

## 8. Implementation

The first listing computes the arithmetic intensity of both phases. It then places them
against the balance points of real hardware.

```python {tier=A name=cd1}
"""Decode does almost no arithmetic, which is why a GPU barely helps it.

A GPU is a machine for doing many multiply-adds per byte fetched from memory. Whether
it helps depends entirely on the ARITHMETIC INTENSITY of the work: operations
performed per byte of memory traffic.

Prefill has high intensity -- a whole prompt of tokens multiplies against each weight
matrix, so each weight byte is reused many times. Decode has almost none: one token
multiplies against every weight in the model, so each weight byte is used ONCE
(eq:decode-is-bandwidth-bound).

This listing computes the intensity of both phases and places them against real
hardware, and finds that the two phases of one request belong on opposite sides of
the machine's balance point.
"""
# A 7-billion-parameter model in 16-bit weights.
PARAMS = 7.0e9
BYTES_PER_PARAM = 2.0
WEIGHT_BYTES = PARAMS * BYTES_PER_PARAM

# (device, peak dense FLOP/s at bf16, memory bandwidth bytes/s, price per hour)
DEVICES = [
    ("server CPU, 64 core",   3.2e12,  4.10e11,  2.60),
    ("consumer GPU",          1.65e14, 1.01e12,  0.55),
    ("datacentre GPU, prev",  3.12e14, 2.04e12,  2.20),
    ("datacentre GPU, cur",   9.89e14, 3.35e12,  4.90),
]
BATCHES = [1, 4, 16, 64, 256]
PROMPT = 900


def flops_per_token(n_tokens):
    """Forward-pass FLOPs: about 2 multiply-adds per parameter per token."""
    return 2.0 * PARAMS * n_tokens


def intensity(n_tokens):
    """Arithmetic intensity: FLOPs per byte of weight traffic.

    The weights are read once per forward pass regardless of how many tokens
    are in flight, so intensity rises linearly with tokens processed together.
    """
    return flops_per_token(n_tokens) / WEIGHT_BYTES


print("A %.0fB-parameter model at %.0f bytes per weight: %.1f GB of weights to read"
      % (PARAMS / 1e9, BYTES_PER_PARAM, WEIGHT_BYTES / 1e9))
print("for every forward pass, no matter how many tokens are in it.")
print()
print("Hardware, and the arithmetic intensity each needs to reach peak.")
print()
print(f"{'device':>24}{'TFLOP/s':>11}{'GB/s':>9}{'balance point':>16}{'$/hr':>8}")
print("-" * 68)
balance = {}
for name, fl, bw, price in DEVICES:
    b = fl / bw
    balance[name] = b
    print(f"{name:>24}{fl / 1e12:>11.1f}{bw / 1e9:>9.0f}{b:>13.0f} F/B{price:>8.2f}")

print()
print("The balance point is FLOP/s divided by bytes/s: the arithmetic intensity")
print("at which a device stops being memory-bound and starts being compute-bound.")

print()
print()
print("Arithmetic intensity of each phase, by how many tokens go through together.")
print()
print(f"{'work':>34}{'tokens in pass':>17}{'intensity':>13}")
print("-" * 64)
work = [
    ("decode, batch 1", 1),
    ("decode, batch 4", 4),
    ("decode, batch 16", 16),
    ("decode, batch 64", 64),
    ("decode, batch 256", 256),
    ("prefill, one %d-token prompt" % PROMPT, PROMPT),
]
inten = {}
for label, n in work:
    i = intensity(n)
    inten[label] = i
    print(f"{label:>34}{n:>17}{i:>11.1f} F/B")

print()
print()
print("Placing those against each device. 'memory' means the device is waiting on")
print("memory and its arithmetic units are mostly idle.")
print()
print(f"{'work':>30}" + "".join(f"{d[0][:13]:>15}" for d in DEVICES))
print("-" * 90)
placement = {}
for label, n in work:
    i = intensity(n)
    cells = ""
    row = {}
    for name, fl, bw, price in DEVICES:
        bound = "memory" if i < balance[name] else "compute"
        row[name] = bound
        cells += f"{bound:>15}"
    placement[label] = row
    print(f"{label:>30}{cells}")

print()
print()
print("What that costs in achieved throughput. A memory-bound pass takes")
print("weight-bytes / bandwidth; a compute-bound one takes FLOPs / peak.")
print()


def pass_seconds(name, fl, bw, n_tokens):
    t_mem = WEIGHT_BYTES / bw
    t_flop = flops_per_token(n_tokens) / fl
    return max(t_mem, t_flop)


print(f"{'device':>24}" + "".join(f"{('b=%d' % b):>12}" for b in BATCHES))
print("-" * 84)
tok_s = {}
for name, fl, bw, price in DEVICES:
    row = []
    for b in BATCHES:
        t = pass_seconds(name, fl, bw, b)
        row.append(b / t)
    tok_s[name] = row
    print(f"{name:>24}" + "".join(f"{v:>12.0f}" for v in row))
print()
print("(decode tokens per second, all sequences together)")

print()
print()
print("The utilisation the same table implies: share of peak arithmetic actually")
print("used during decode.")
print()
print(f"{'device':>24}" + "".join(f"{('b=%d' % b):>12}" for b in BATCHES))
print("-" * 84)
util = {}
for name, fl, bw, price in DEVICES:
    row = []
    for b in BATCHES:
        t = pass_seconds(name, fl, bw, b)
        row.append(flops_per_token(b) / t / fl)
    util[name] = row
    print(f"{name:>24}" + "".join(f"{v:>11.1%}" for v in row))

print()
print()
print("And cost per million decoded tokens, which is what the choice comes down to.")
print()
print(f"{'device':>24}" + "".join(f"{('b=%d' % b):>12}" for b in BATCHES))
print("-" * 84)
cost = {}
for name, fl, bw, price in DEVICES:
    row = []
    for i, b in enumerate(BATCHES):
        per_sec = tok_s[name][i]
        row.append(price / 3600.0 / per_sec * 1e6)
    cost[name] = row
    print(f"{name:>24}" + "".join(f"{v:>12.2f}" for v in row))

print(f"""
The balance-point column is the number that explains this part. A current datacentre
GPU needs **{balance['datacentre GPU, cur']:.0f} operations for every byte** it reads
before its arithmetic units are the constraint. Below that it is waiting on memory,
and the FLOP/s figure on the datasheet is irrelevant.

Decode at batch 1 has an arithmetic intensity of **{inten['decode, batch 1']:.1f}**
(eq:decode-is-bandwidth-bound). That is not slightly below the balance point; it is
{balance['datacentre GPU, cur'] / inten['decode, batch 1']:.0f} times below it.

The reason is structural rather than an implementation defect. Generating one token
requires reading **every weight in the model** -- {WEIGHT_BYTES / 1e9:.0f} GB here --
and performing two operations per weight. One token, one pass over the weights, two
operations per byte read. There is no arrangement of the computation that changes
that, because the weights genuinely all participate.

The utilisation table is the same fact stated as waste. At batch 1 a current
datacentre GPU runs decode at **{util['datacentre GPU, cur'][0]:.1%} of its peak
arithmetic**. Over ninety-nine percent of the silicon you are paying for is idle,
waiting for weights to arrive.

Batching is the only lever that changes the ratio, and the table shows exactly how
much. Going from batch 1 to batch {BATCHES[-1]} raises intensity from
{inten['decode, batch 1']:.1f} to {inten['decode, batch 256']:.1f} and utilisation
from {util['datacentre GPU, cur'][0]:.1%} to
{util['datacentre GPU, cur'][-1]:.1%}, and throughput from
{tok_s['datacentre GPU, cur'][0]:.0f} to {tok_s['datacentre GPU, cur'][-1]:.0f}
tokens a second.

**The batch is not an optimisation. It is the mechanism by which a GPU becomes
worth using for decode at all.** ch:inf-batching takes up what it costs in latency.

Prefill sits on the other side. A single {PROMPT}-token prompt has intensity
{inten['prefill, one %d-token prompt' % PROMPT]:.1f}, which is above every device's
balance point in the table -- so prefill is **compute-bound on the same hardware
where decode is memory-bound**, in the same request, seconds apart.

That is the fact ch:inf-distributed is built on. The two phases want different
machines, and cite:patel2023splitwise measured what happens when you give them
different machines.

The cost table has the practical consequence, and it is not the one the FLOP/s
column suggests. The CPU has {DEVICES[2][1] / DEVICES[0][1]:.0f} times less compute
than a previous-generation datacentre GPU but only
{DEVICES[2][2] / DEVICES[0][2]:.0f} times less bandwidth -- so for batch-1 decode,
which is bandwidth-bound, the gap is the bandwidth ratio and not the FLOP ratio.

At batch 1 the CPU costs {cost['server CPU, 64 core'][0]:.2f} per million tokens
against {cost['datacentre GPU, cur'][0]:.2f} for a current datacentre GPU. At batch
{BATCHES[-1]} it costs {cost['server CPU, 64 core'][-1]:.2f} against
{cost['datacentre GPU, cur'][-1]:.2f}.

**CPU inference is not simply worse; it is worse by a factor that depends entirely on
batch size**, and at batch 1 the factor is
{cost['server CPU, 64 core'][0] / cost['datacentre GPU, cur'][0]:.1f}x rather than
the {DEVICES[3][1] / DEVICES[0][1]:.0f}x the datasheets imply. That is the honest
case for local and CPU deployment, and ch:inf-edge takes it up.""")
```

## 9. Practical Example

Here are four devices and the intensity each one needs to reach its peak:

```
                  device    TFLOP/s     GB/s   balance point    $/hr
--------------------------------------------------------------------
     server CPU, 64 core        3.2      410            8 F/B    2.60
            consumer GPU      165.0     1010          163 F/B    0.55
    datacentre GPU, prev      312.0     2040          153 F/B    2.20
     datacentre GPU, cur      989.0     3350          295 F/B    4.90
```

The balance point column is simply the compute figure divided by the bandwidth figure. The
CPU needs only 8 operations per byte to be fully busy. The current datacentre GPU needs 295.

And here is the intensity of the work itself:

```
                              work   tokens in pass    intensity
----------------------------------------------------------------
                   decode, batch 1                1        1.0 F/B
                   decode, batch 4                4        4.0 F/B
                  decode, batch 16               16       16.0 F/B
                  decode, batch 64               64       64.0 F/B
                 decode, batch 256              256      256.0 F/B
     prefill, one 900-token prompt              900      900.0 F/B
```

Decode at batch 1 has intensity **1.0**, against a balance point of **295**. It is not
slightly below the balance point. It is **295×** below ({{eq:decode-is-bandwidth-bound}}).
Prefill at 900 tokens sits above every balance point in the table.

**The two phases of one request sit on opposite sides of the machine's ridge**
({{eq:phases-want-different-hardware}}). The *ridge* is the balance point: the line between
memory-bound and compute-bound.

Here is the utilisation this implies:

```
                  device         b=1         b=4        b=16        b=64       b=256
------------------------------------------------------------------------------------
     server CPU, 64 core      12.8%      51.2%     100.0%     100.0%     100.0%
            consumer GPU       0.6%       2.4%       9.8%      39.2%     100.0%
    datacentre GPU, prev       0.7%       2.6%      10.5%      41.8%     100.0%
     datacentre GPU, cur       0.3%       1.4%       5.4%      21.7%      86.7%
```

At batch 1, the current datacentre GPU runs decode at **0.3%** of peak. Batching to 256
reaches **86.7%** ({{eq:batch-is-the-mechanism-not-an-optimisation}}).

Look at the CPU row. It reaches full utilisation at batch 16, because its balance point is
only **8**. A weaker device is *easier* to keep fully busy. That is the whole reason the
cost comparison does not match the datasheet comparison. Here is the cost per million
tokens:

```
                  device         b=1         b=4        b=16        b=64       b=256
------------------------------------------------------------------------------------
     server CPU, 64 core       24.66        6.17        3.16        3.16        3.16
            consumer GPU        2.12        0.53        0.13        0.03        0.01
    datacentre GPU, prev        4.19        1.05        0.26        0.07        0.03
     datacentre GPU, cur        5.69        1.42        0.36        0.09        0.02
```

At batch 1, the CPU costs **24.66** per million tokens against **5.69** for the current
GPU. That is a factor of **4.3**, not the **309** the FLOP figures suggest. At batch 256 it
is **3.16** against **0.02**, a factor of 158. **CPU inference is worse by an amount that
depends entirely on batch size.** In plain words: for one user at a time, a CPU is only a
few times worse. For a busy service, it is more than a hundred times worse.

The second listing looks inside the forward pass.

```python {tier=A name=cd2}
"""Where the time goes inside a forward pass, and why the answer changes with context.

The previous listing treated a forward pass as one lump of arithmetic against one
lump of weight traffic. Inside it, the work divides into operations whose cost scales
with parameters and operations whose cost scales with SEQUENCE LENGTH, and those two
groups behave completely differently as context grows.

Attention over the KV cache reads state proportional to the tokens already generated.
So at short context it is a rounding error and at long context it dominates, and the
crossover is a property of the model shape rather than the hardware
(eq:kv-traffic-overtakes-weights).

This listing finds the crossover, and shows why the standard optimisations stop
working past it.
"""
# A 7B-class decoder. Shapes chosen so parameter count lands near 7e9.
LAYERS = 32
D_MODEL = 4096
D_FF = 11008
N_HEADS = 32
N_KV_HEADS = 32          # multi-head; grouped-query changes this
HEAD_DIM = D_MODEL // N_HEADS
BYTES = 2.0

CONTEXTS = [128, 512, 2048, 8192, 32768, 131072]
BANDWIDTH = 3.35e12      # bytes/s, current datacentre GPU


def weight_bytes():
    """Bytes of weights read per forward pass, per layer times layers."""
    attn = 4.0 * D_MODEL * D_MODEL           # q, k, v, o projections
    ffn = 3.0 * D_MODEL * D_FF               # gated MLP: up, gate, down
    return LAYERS * (attn + ffn) * BYTES


def kv_bytes(ctx, kv_heads=N_KV_HEADS):
    """Bytes of KV cache read to attend over `ctx` prior tokens, one sequence."""
    per_token_per_layer = 2.0 * kv_heads * HEAD_DIM * BYTES   # K and V
    return LAYERS * ctx * per_token_per_layer


W = weight_bytes()
print("A %d-layer model, d_model %d, d_ff %d, %d heads." % (LAYERS, D_MODEL, D_FF,
                                                            N_HEADS))
print("Weights read per forward pass: %.2f GB" % (W / 1e9))
print("KV cache per token: %.2f MB" % (kv_bytes(1) / 1e6))
print()
print()
print("Memory traffic for one decode step, by context length. Batch 1.")
print()
print(f"{'context':>10}{'weight GB':>12}{'KV GB':>10}{'KV share':>11}"
      f"{'total GB':>11}{'step ms':>10}")
print("-" * 64)
tab = {}
for c in CONTEXTS:
    k = kv_bytes(c)
    tot = W + k
    tab[c] = (k, tot, k / tot, tot / BANDWIDTH * 1000.0)
    print(f"{c:>10}{W / 1e9:>12.2f}{k / 1e9:>10.2f}{k / tot:>11.1%}"
          f"{tot / 1e9:>11.2f}{tot / BANDWIDTH * 1000.0:>10.2f}")

print()
print()
print("The same at batch 32. Weights are read ONCE for the whole batch; KV cache")
print("is per sequence, so it scales with the batch and the weights do not.")
print()
B = 32
print(f"{'context':>10}{'weight GB':>12}{'KV GB':>10}{'KV share':>11}"
      f"{'total GB':>11}{'tokens/s':>11}")
print("-" * 65)
batched = {}
for c in CONTEXTS:
    k = kv_bytes(c) * B
    tot = W + k
    t = tot / BANDWIDTH
    batched[c] = (k, tot, k / tot, B / t)
    print(f"{c:>10}{W / 1e9:>12.2f}{k / 1e9:>10.2f}{k / tot:>11.1%}"
          f"{tot / 1e9:>11.2f}{B / t:>11.0f}")

print()
print()
print("Where the crossover sits: the context at which KV traffic equals weight")
print("traffic, by batch size.")
print()
print(f"{'batch':>8}{'crossover context':>20}{'KV GB there':>14}")
print("-" * 42)
cross = {}
for b in (1, 4, 16, 32, 64, 128):
    # W == b * kv_bytes(c)  ->  c = W / (b * kv_bytes(1))
    c = W / (b * kv_bytes(1))
    cross[b] = c
    print(f"{b:>8}{c:>20.0f}{W / 1e9:>14.2f}")

print()
print()
print("What batching buys, by context. This is the number that decides whether")
print("the previous listing's advice still applies.")
print()
print(f"{'context':>10}" + "".join(f"{('b=%d' % b):>12}" for b in (1, 8, 32, 128)))
print("-" * 58)
gain = {}
for c in CONTEXTS:
    row = []
    for b in (1, 8, 32, 128):
        tot = W + kv_bytes(c) * b
        row.append(b / (tot / BANDWIDTH))
    gain[c] = row
    print(f"{c:>10}" + "".join(f"{v:>12.0f}" for v in row))
print()
print("(decode tokens per second across the whole batch)")

print()
print()
print("Batching efficiency: throughput at batch b divided by b times throughput")
print("at batch 1. Perfect batching is 100%.")
print()
print(f"{'context':>10}" + "".join(f"{('b=%d' % b):>12}" for b in (8, 32, 128)))
print("-" * 46)
eff = {}
for c in CONTEXTS:
    base = 1.0 / ((W + kv_bytes(c)) / BANDWIDTH)
    row = []
    for i, b in enumerate((8, 32, 128)):
        tot = W + kv_bytes(c) * b
        row.append((b / (tot / BANDWIDTH)) / (b * base))
    eff[c] = row
    print(f"{c:>10}" + "".join(f"{v:>11.1%}" for v in row))

print()
print()
print("And what grouped-query attention does to it: fewer KV heads means less")
print("cache to read, which moves the crossover.")
print()
print(f"{'KV heads':>10}{'KV MB/token':>14}{'crossover at b=32':>20}"
      f"{'b=32 eff at 32k':>18}")
print("-" * 62)
gqa = {}
for kvh in (32, 8, 4, 1):
    per_tok = kv_bytes(1, kvh)
    c = W / (32 * per_tok)
    tot = W + kv_bytes(32768, kvh) * 32
    base = 1.0 / ((W + kv_bytes(32768, kvh)) / BANDWIDTH)
    e = (32 / (tot / BANDWIDTH)) / (32 * base)
    gqa[kvh] = (per_tok, c, e)
    print(f"{kvh:>10}{per_tok / 1e6:>14.3f}{c:>20.0f}{e:>18.1%}")

print(f"""
The first table is the shape of the problem. At {CONTEXTS[0]} tokens of context the
KV cache is {tab[CONTEXTS[0]][2]:.1%} of memory traffic and the weights are
everything. At {CONTEXTS[-1]} tokens the KV cache is {tab[CONTEXTS[-1]][2]:.1%} and
the weights are the rounding error (eq:kv-traffic-overtakes-weights).

The step time goes from {tab[CONTEXTS[0]][3]:.2f}ms to
{tab[CONTEXTS[-1]][3]:.2f}ms -- a factor of
{tab[CONTEXTS[-1]][3] / tab[CONTEXTS[0]][3]:.0f} -- for the same model on the same
hardware generating the same single token. **Context length is a latency parameter,
not merely a capability one.**

The batched table is where it turns into an architectural constraint. Weights are
read once per pass no matter how large the batch; **KV cache is read per sequence**,
so it scales with the batch. That means the thing batching amortises is exactly the
part that stops mattering as context grows.

The crossover table gives the boundary directly. At batch 1 the KV cache overtakes
the weights at {cross[1]:.0f} tokens of context. At batch {32} it overtakes at
{cross[32]:.0f} tokens. At batch {128}, {cross[128]:.0f} tokens.

**Every increase in batch size moves the crossover closer**, which is the opposite of
convenient: the harder you batch, the sooner batching stops helping.

The efficiency table prices that. At {CONTEXTS[0]} tokens of context, batch {8}
achieves {eff[CONTEXTS[0]][0]:.1%} of ideal batching -- close to free throughput, and
the regime ch:inf-cpu-gpu's first listing was implicitly describing, since it ignored
the cache entirely.

Hold the batch at {8} and grow the context: {eff[CONTEXTS[2]][0]:.1%} at
{CONTEXTS[2]} tokens, {eff[CONTEXTS[4]][0]:.1%} at {CONTEXTS[4]}. Push to batch
{128} at {CONTEXTS[4]} tokens and it is {eff[CONTEXTS[4]][2]:.1%} -- a hundred and
twenty-eight sequences of memory traffic buying
{gain[CONTEXTS[4]][3] / gain[CONTEXTS[4]][0]:.1f} times the throughput of one.

So the standard advice -- batch harder -- has a domain of validity, and the domain is
**short context**. Past the crossover, adding sequences to a batch adds proportional
memory traffic and buys almost nothing, because each sequence brings its own cache
and no work is shared.

This is the honest form of a claim the serving literature sometimes makes loosely.
cite:kwon2023pagedattention's paged cache and continuous batching raise achievable
batch size by removing fragmentation and letting sequences join and leave freely, and
that is a large real gain. What it cannot do is make KV traffic shared, because it
genuinely is not.

The last table is the intervention that does address it. Grouped-query attention
reduces the number of distinct key-value heads, and the cache shrinks in proportion:
{gqa[32][0] / 1e6:.3f} MB per token at {32} KV heads against
{gqa[4][0] / 1e6:.3f} MB at {4}. That moves the batch-32 crossover from
{gqa[32][1]:.0f} to {gqa[4][1]:.0f} tokens, and lifts batch-32 efficiency at
{32768} tokens of context from {gqa[32][2]:.1%} to {gqa[4][2]:.1%}.

**Grouped-query attention is a serving-throughput decision made at training time**,
and the table is why every model shipped for long context has adopted it. The
quality cost is small and paid once; the traffic saving is paid on every token of
every request forever.""")
```

Here is the memory traffic for one decode step at batch 1:

```
   context   weight GB     KV GB   KV share   total GB   step ms
----------------------------------------------------------------
       128       12.95      0.07       0.5%      13.02      3.89
       512       12.95      0.27       2.0%      13.22      3.95
      2048       12.95      1.07       7.7%      14.03      4.19
      8192       12.95      4.29      24.9%      17.25      5.15
     32768       12.95     17.18      57.0%      30.13      8.99
    131072       12.95     68.72      84.1%      81.67     24.38
```

Step time rises **6×** for the same model, on the same hardware, generating the same
single token. Only the context changed. **Context length is a latency parameter, not merely
a capability one.** A longer context does not just let the model see more. It also makes
every token slower to produce.

Weights are read once per pass, but the cache is read once per sequence. So the crossover
moves with the batch:

```
   batch   crossover context   KV GB there
------------------------------------------
       1               24704         12.95
       4                6176         12.95
      16                1544         12.95
      32                 772         12.95
      64                 386         12.95
     128                 193         12.95
```

At batch 128, the cache overtakes the weights at just **193 tokens** of context
({{eq:kv-traffic-overtakes-weights}}). That is shorter than most single chat messages.

```mermaid {#fig:crossover caption="Weight traffic is paid once per pass and amortises across the batch; KV traffic is paid per sequence and does not. So the context at which batching stops helping moves inversely with batch size."}
flowchart TD
  A["forward pass traffic"] --> B["weights: P x b bytes<br/>read ONCE per pass"]
  A --> C["KV cache: K(c) bytes<br/>read PER SEQUENCE"]
  B --> D["amortises across batch"]
  C --> E["scales with batch"]
  D --> F["crossover c* = c*(1) / m"]
  E --> F
```

Batching efficiency makes the consequence plain:

```
   context         b=8        b=32       b=128
----------------------------------------------
       128      96.5%      86.2%      60.4%
       512      87.6%      61.4%      27.9%
      2048      65.1%      29.6%       9.3%
      8192      36.5%      11.5%       3.1%
     32768      20.0%       5.4%       1.4%
    131072      14.5%       3.7%       0.9%
```

At 32,768 tokens, batch 128 achieves only **1.4%** of ideal batching. You pay for 128
sequences' worth of memory traffic and get **1.7×** the throughput of one sequence. It is
like hiring 128 workers and getting the output of fewer than two.

Grouped-query attention is what moves this:

```
  KV heads   KV MB/token   crossover at b=32   b=32 eff at 32k
--------------------------------------------------------------
        32         0.524                 772              5.4%
         8         0.131                3088             11.5%
         4         0.066                6176             18.5%
         1         0.016               24704             44.8%
```

Using four KV heads instead of 32 moves the batch-32 crossover from **772** to **6176**
tokens. It lifts efficiency at 32k context from **5.4%** to **18.5%**. This is **a
serving-throughput decision made at training time**. It is also the reason every
long-context model has adopted it.

## 10. Production Considerations

Compute your workload's arithmetic intensity before choosing hardware. It takes one
division. It tells you whether the FLOP column on the sales quote matters at all.

Report GPU utilisation as a fraction of *peak arithmetic*. Do not use the occupancy figure
the driver reports, which only says whether something is running. A device can be 100%
"busy" while running at 0.3% of peak. The second number is the one that tells you whether
you are wasting money.

Measure your whole context distribution, not just its average. By
{{eq:kv-traffic-overtakes-weights}}, the context decides which batching regime you are in.
A *bimodal* distribution has two humps, for example short chats and long documents. Such a
workload is in two regimes at once, and it should probably be served by two separate pools
of machines.

Choose the batch size for your real context length, not for a benchmark run at 512 tokens.
The efficiency table falls by an order of magnitude (about ten times) across the range that
real deployments cover.

Treat quantisation as a bandwidth fix first and a memory-saving fix second. When you are
memory-bound, halving the bytes per weight doubles decode throughput.

For long-context serving, prefer models with grouped-query or multi-query attention. Note
that this is not something fine-tuning can change. It is fixed during pre-training and
cannot be added afterwards.

Keep prefill capacity and decode capacity separate in your capacity model, even if they run
on the same machines. They grow with different things. Prefill grows with prompt tokens per
second. Decode grows with the number of sequences running at once. A single "requests per
second" figure cannot describe a fleet that is prefill-bound in the morning and
decode-bound in the evening. The two numbers are easy to collect, and almost nobody
collects them.

Watch the batch size your scheduler actually achieves. It is usually well below the one you
configured. The configured batch size is a ceiling. The achieved batch depends on how fast
requests arrive. A system with a maximum batch of 64 that serves eight users at once is
running at batch 8, with all the poor efficiency that implies. The gap between configured
and achieved batch is often the single biggest fixable waste in a deployment. And nobody
sees it unless someone logs it.

Price CPU and consumer hardware honestly for your batch size. At batch 1 the gap is small.
The mistake is to quote either the datasheet ratio or the batch-256 ratio for a workload
that runs at neither.

## 11. Common Mistakes

**Choosing hardware on FLOP/s.** That figure is irrelevant below the balance point, and
decode lives below the balance point.

**Treating batching as an optimisation.** It is the mechanism that makes the hardware worth
using. Without it you are at fractions of a percent of peak.

**Benchmarking at short context and deploying at long.** The batching efficiency differs by
an order of magnitude between the two.

**Assuming paged attention makes KV traffic shared.** Paging removes wasted gaps in memory.
The histories of different sequences are still genuinely different.

**Reading driver "GPU utilisation" as real utilisation.** It measures whether kernels are
loaded and running, not whether useful arithmetic is happening.

**Quoting the FLOP ratio for CPU inference.** The ratio that matters is bandwidth, and it is
twenty times smaller.

## 12. Failure Modes

**Silent regime change as context grows.** A change to retrieval makes prompts longer. The
deployment crosses the boundary from {{eq:kv-traffic-overtakes-weights}}. Throughput falls,
even though nobody changed any setting.

**Batch-size cargo culting.** *Cargo culting* means copying something without knowing why
it worked. A batch size tuned on one context distribution is reused on another. It delivers
only a fraction of the benefit it showed before.

**Memory running out from batch times context.** The KV cache grows with the product of
batch and context. So raising both at once runs out of memory at a combination that neither
change would reach alone.

**Prefill starvation.** A scheduler that always puts decode first leaves prompts waiting in
the queue. That inflates time-to-first-token, the quantity that
{{eq:streaming-capacity-is-set-by-ttft}} showed sets streaming capacity.

**Cost model drift after a hardware upgrade.** A newer device with a higher balance point
can be *worse* per token at low batch. The intensity did not change, and bandwidth grew less
than compute. The upgrade looks like a regression, and the cause is not in any code that
changed.

**Achieved batch below configured batch.** The scheduler's maximum is not where you actually
operate. When requests arrive slowly, the achieved batch collapses toward one, and the
efficiency collapses with it. Meanwhile every configuration file still says 64.

## 13. Alternatives

**Speculative decoding.** This raises the number of tokens produced per pass without
changing the outputs. (A small, fast model guesses several tokens, and the big model checks
them all in one pass.) By {{eq:decode-is-bandwidth-bound}}, more tokens per pass means
higher intensity. It is the cleanest attack on the batch-1 problem. It is also the one that
works when batching is not possible because there is not enough traffic.

**Quantisation.** This halves $b$, which halves weight traffic. It adds to the benefit of
batching rather than competing with it.

**Sparse models.** Reading only the active experts cuts the effective $P$ per token.
{{ch:inf-parallelism}} takes this up.

**CPU or consumer hardware at low batch.** This is defensible, because the penalty is
**4.3×** rather than **309×**. It makes most sense where the workload really is a single
stream.

**Accept low utilisation.** Sometimes this is the right call. Take a low-traffic internal
tool that runs at batch 1 on a shared GPU. It is wasting a resource that had no better use.
The engineering needed to fix it would cost more than the waste.

## 14. Evaluation

Report tokens per second *and* fraction of peak arithmetic. Tokens per second alone cannot
tell a well-used small device apart from a badly-used large one.

Benchmark across the context distribution you actually serve. Report the whole batching
efficiency curve rather than a single number.

Measure prefill and decode throughput separately. They are different workloads with
different bottlenecks, and averaging them hides both.

Track cost per million tokens at the batch size you actually run. Recompute it whenever
either the context distribution or the traffic level changes.

Check the intensity model against a real measurement at least once. If achieved throughput
is far below $B/(Pb)$, the bottleneck is somewhere else. It might be kernel launch
overhead, transfers from the host CPU, or scheduling. In that case the analysis in this
chapter is not yet the one that limits you.

## 15. Advanced Concepts

The estimate of $2P$ operations per token ignores attention's own arithmetic. That costs
$O(c)$ per token per layer rather than $O(P)$; in plain words, it grows with context
rather than with model size. At short context it is negligible. At 128k context it becomes
a meaningful extra term. And it is compute, not bandwidth. So at very long context, attention
eventually pushes the work back into the compute-bound regime, even while the cache
dominates the traffic. The two effects have different crossovers. Neither listing captures
how they interact very well.

The balance-point model treats memory as a single layer. Real devices have a hierarchy of
layers: registers, shared memory, L2 cache, and HBM. Each layer is smaller and faster than
the one after it. The whole contribution of {{cite:dao2022flash}} is to exploit the gap
between two of those layers. A more faithful roofline has several ridges. An operation can
be limited at one level while having plenty of room at another. {{ch:inf-gpu-memory}} takes
this up properly.

It is worth dwelling on one fact from {{eq:decode-is-bandwidth-bound}}: intensity does not
depend on model size. This has a surprising consequence. A 70B model and a 7B model have the
*same* arithmetic intensity at the same batch size. Both read their weights once and do two
operations per weight. The larger model is slower in absolute terms, in proportion to its
size. But it is not less efficient, and it fills the device at exactly the same batch. So the
common belief that large models are "harder to serve efficiently" is wrong as stated. They
are more expensive, at the same efficiency. What really differs is that a larger model
leaves less memory for the KV cache. That limits the batch you can reach, and so limits the
intensity you can reach in practice. **The size penalty is a memory-capacity effect, not a
bandwidth-efficiency one.** The two call for different fixes.

There is a scheduling consequence that the arithmetic here understates. Because $T(n)$ is
*constant* below the balance point, adding one more sequence to a batch already in flight
costs no extra time at all. Not cheap: free. That is what makes continuous batching
({{cite:kwon2023pagedattention}}) so effective. It also means the cost of admitting one more
request has a jump in it. It is free up to the crossover, and grows in proportion after it.
Schedulers that model that cost as a straight line get the region before the crossover
wrong.

## 16. Connection to Previous Chapters

This chapter explains the expense property of {{eq:three-properties-break-the-stack}}. A
model call is expensive because decode runs the hardware at a fraction of a percent of what
it can do. The price reflects the hardware you occupy, not the work you do.

{{eq:variance-not-mean-drives-wait}} from {{ch:sd-async}} traces back to
{{eq:kv-traffic-overtakes-weights}}. Service time depends on context length and on what else
is in the batch, and both of these change from request to request.

{{eq:streaming-capacity-is-set-by-ttft}} depends on prefill. And
{{eq:phases-want-different-hardware}} shows that prefill is a completely different workload
from the decode that follows it.

{{eq:access-shape-decides-the-store}} from {{ch:sd-storage}} is the same operations-per-byte
reasoning, applied to storage instead of silicon.

## 17. Exercises

1. Compute the balance point for a device with 400 TFLOP/s and 1.6 TB/s. What batch size
   fills it, with 16-bit weights?

2. Derive $E(m, \rho) = (1+\rho)/(1+m\rho)$ from the traffic model. Find the $\rho$
   at which batch 64 reaches 50% efficiency.

3. Take a 70B model at 4-bit, with 8 KV heads, 80 layers, and head dimension 128. Where is
   the batch-16 crossover?

4. Change the second listing so it includes attention's own FLOPs. At what context does
   decode become compute-bound again?

5. For your own deployment, compute the fraction of peak arithmetic you actually achieve. If
   it is below 10%, find which of the five failure modes applies.

## 18. Interview Questions

1. Why does a GPU's FLOP/s figure barely matter when decoding a single stream?

2. What is arithmetic intensity, and what is its value for decode at batch 1?

3. Why does a bigger batch make long-context serving *worse* compared with the ideal?

4. Prefill and decode run on the same hardware, seconds apart. Why might you want different
   hardware for each?

5. Our CPU inference is 4× more expensive than GPU, but the GPU has 300× the FLOPs.
   Explain.

6. We upgraded to newer GPUs and cost per token went up. What would you check first? What
   does the answer tell you about the batch size we are running?

## 19. Research Questions

1. What is the right multi-layer roofline for transformer decode? Does the single-ridge
   model mislead people in practice?

2. Can the KV cache be partly shared across sequences, through prefix sharing, compression,
   or approximation? Could that change the shape of {{eq:kv-traffic-overtakes-weights}},
   not just its constant?

3. At today's model sizes, where is the real trade-off between quality and throughput as you
   change the number of KV heads? Measure it rather than assume it.

4. The cost of admitting one more request is free below the crossover and then jumps. Does
   that allow a scheduling policy that is provably better than continuous batching's greedy
   rule of admitting whatever arrives?

## 20. Chapter Summary

Arithmetic intensity, the number of operations per byte, decides whether a device's compute
or its memory is the limit. For a forward pass over $n$ tokens at $b$ bytes per weight,
intensity is $2n/b$. It is **independent of model size**
({{eq:decode-is-bandwidth-bound}}).

Decode at batch 1 has intensity **1.0**, against a current datacentre GPU's balance point
of **295**. So the device runs at **0.3%** of peak arithmetic. Batching to 256 reaches
**86.7%** and lifts throughput from **239** to **61,257** tokens per second. **Batching is
the mechanism that makes the hardware worth using**, not an optimisation
({{eq:batch-is-the-mechanism-not-an-optimisation}}).

Prefill at 900 tokens has intensity 900. It is compute-bound on the same hardware, in the
same request ({{eq:phases-want-different-hardware}}).

You pay for weight traffic once per pass, but you pay for KV traffic once per sequence. So
the crossover context falls as $c^\star(1)/m$. It is **24,704** tokens at batch 1 and
**193** at batch 128 ({{eq:kv-traffic-overtakes-weights}}). At 32k context, batch 128
achieves only **1.4%** of ideal batching. Grouped-query attention with four KV heads moves
the batch-32 crossover from **772** to **6176** tokens.

And here is the honest comparison. CPU decode at batch 1 costs **4.3×** as much as a
datacentre GPU, not the **309×** the FLOP datasheets suggest. The ratio that limits you is
bandwidth.

Two results from this chapter are worth remembering apart from their numbers. The numbers
will age, but the structure will not. First, a device's usefulness depends on a ratio, not
on either of its headline figures. So a buying conversation held in FLOPs is held in the
wrong unit. Second, the two phases of a single request are different workloads that just
happen to run one after the other. Every remaining chapter in this part is, in some sense, a
response to that fact.

Carry these forward: **compute the intensity before choosing the hardware**, and **the batch
size and the context length are one decision, not two**.

## 21. Further Reading

- {{cite:pope2022inference}}: the split between prefill and decode, and its arithmetic,
  set out properly.
- {{cite:kwon2023pagedattention}}: the paged KV cache and continuous batching. It shows what
  raises the batch size you can reach, and what it cannot do.
- {{cite:dao2022flash}}: being aware of data movement inside the memory hierarchy, and why
  that is mostly a prefill result.
- {{cite:patel2023splitwise}}: acting on {{eq:phases-want-different-hardware}} across a
  whole fleet.

