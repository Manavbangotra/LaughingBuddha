---
id: res-moe
number: 234
part: XXVIII
tier: full
status: draft
requires: [sparsity-erodes-with-batch-size, training-economics-are-not-serving-economics,
           decode-is-bandwidth-bound, the-training-optimum-is-not-the-deployment-optimum]
provides: [sparsity-moves-the-bottleneck-from-flops-to-memory,
           sparsity-trades-training-cost-for-serving-cost,
           capacity-factor-trades-dropped-tokens-for-wasted-compute,
           balance-and-quality-are-opposed]
citations: [shazeer2017moe, fedus2021switch, pope2022inference, shoeybi2019megatron]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Compare a *sparse* model with the right dense model. A sparse model is one where each token
  uses only a small part of the network. The right dense model to compare against is the one
  that matches its quality, not the one that matches its FLOPs (its amount of arithmetic). You
  will then compute how much training money the sparse model saves.
- Show why a sparse parameter takes up exactly as many bytes of memory as a dense one. You will
  also see what that does to *serving throughput*, which is how many tokens per second the
  model can produce for users.
- Compute the *break-even serving volume*. This is the number of tokens served at which the
  sparse design stops being the cheaper system overall.
- Start from how a router spreads tokens across experts, and work out how a *capacity factor*
  splits the damage between dropped tokens and wasted compute.
- Find the best setting of an *auxiliary balance loss*, an extra training penalty that pushes
  the load to be even. You will show that the best setting lies somewhere in the middle, and
  explain why both extremes are bad.

## 2. Why This Matters

A *mixture-of-experts* layer (MoE for short) works like this. You take the feed-forward block
of a transformer and make $E$ copies of it. Each copy is called an *expert*. Then, for each
token, a small router picks $k$ of them to do the work
({{cite:shazeer2017moe}}, {{cite:fedus2021switch}}). The number of parameters grows by a
factor of $E$. The arithmetic (FLOPs) grows only by a factor of $k$. That split between size
and arithmetic is real. But the conclusion people usually draw from it is not.

Compare the sparse model with the dense model that reaches the same loss. (Loss is the model's
average error, so the same loss means the same quality.) Do not compare it with the dense model
that uses the same FLOPs. Then a design with 128 experts and $k=4$ trains **3.2× cheaper**.
That is the genuine win. And it is a win at training time.

Serving goes the other way. When a model serves users, it must read its weights from memory
again and again. A byte of a sparse model costs just as much to read as a byte of a dense model
({{eq:sparsity-moves-the-bottleneck-from-flops-to-memory}}). The numbers: **1103.8 GB** of
weights against **12.9**, **14** accelerators (GPU-like chips) against **1**, and **5.10×** the
cost per served token against the dense model of the same quality. In plain words: the sparse
model is cheaper to build but about five times dearer to run.

So there is a break-even point. Below it, sparse is cheaper overall. Above it, dense is. And it
is a number that a product manager owns, not a researcher: **2.02 × 10¹² tokens served**
({{eq:sparsity-trades-training-cost-for-serving-cost}}). That is about two trillion tokens.

Then there is routing, which has to work before anything else matters. A router with only a
mild bias puts **5.67×** the average load on its busiest expert. Each expert has a fixed number
of slots. At a *capacity factor* of 1.0 (slots equal to the average load) that bias drops
**25.75%** of the routed tokens. Even doubling the compute still drops **10.90%**
({{eq:capacity-factor-trades-dropped-tokens-for-wasted-compute}}). The usual fix is a balance
loss, and it taxes the very specialisation that made the design attractive. Using no balance
loss costs **+0.0597** in loss. Using a heavy one costs **+0.0456**
({{eq:balance-and-quality-are-opposed}}). Both extremes hurt.

## 3. Prerequisites

{{eq:sparsity-erodes-with-batch-size}} from {{ch:inf-parallelism}} is the mechanism this chapter
puts a price on. As the batch grows, more and more experts get used by at least one token. In the
end the sparse model behaves like the full dense model hidden inside it.

{{eq:training-economics-are-not-serving-economics}} from the same chapter said, in words, that
training costs and serving costs follow different rules. Here we turn that into a number: the
break-even in tokens served.

{{eq:decode-is-bandwidth-bound}} from {{ch:inf-cpu-gpu}} explains why bytes, not FLOPs, set how
fast a model serves. *Decode* is the step that produces each new token, and it is limited by
*memory bandwidth* (how fast bytes move from memory to the chip). That is why a 3× increase in
FLOPs can come with an 86× increase in bytes and still get called "cheap".

{{eq:the-training-optimum-is-not-the-deployment-optimum}} from {{ch:res-scaling}} reached the
same conclusion by looking at model size. This chapter reaches it by looking at sparsity. Two
unrelated mechanisms give the same answer, and that agreement is the strongest signal in this
part of the book.

## 4. Intuitive Explanation

Here is the sales pitch, and it is a good one. In a transformer, the feed-forward blocks hold
most of the parameters. Every token uses all of them. That looks wasteful. A token about protein
folding and a token about Portuguese grammar go through exactly the same weights.

So make $E$ copies of the block. Add a small learned *gate* (the router) that scores the copies.
Send each token to the $k$ experts the gate likes best. The parameter count goes up by roughly
$E$. The FLOPs per token go up by roughly $k$. If $k \ll E$ (that is, if k is much smaller than
E), you have bought a much bigger model for almost no extra arithmetic. It is like a hospital
with many specialists: each patient sees only one or two doctors, but the hospital as a whole
knows a lot.

That is true, and the arithmetic backs it up. In {{sec:9-practical-example}}, a design with 128
experts and $k=4$ uses **3.0×** the FLOPs per token of the dense baseline. It reaches a loss of
**1.851** against **2.038**. That is a real gain. A dense model would need far more compute to
match it.

Now the question almost nobody asks in that comparison: *how much* more?

The usual comparison puts a sparse model next to a dense model with the **same FLOPs**. Sparsity
wins that comparison by design, because FLOPs are exactly what it saves. The useful comparison is
against the dense model with the **same loss**, because quality is what you actually want.

So do that. The 128-expert design reaches a loss of 1.851. A dense model needs **6.25 × 10¹⁰**
parameters (62.5 billion) to reach the same number. The sparse model has 1.93 × 10¹⁰ *active*
parameters, meaning the ones each token actually uses. So it trains **3.2× cheaper** than the
dense model it matches.

**That is the real result, and you should state it as a training result**, because everything
else about it goes the other way.

Look at the weights. The sparse model holds **5.52 × 10¹¹** parameters in total (552 billion).
At two bytes each, that is **1103.8 GB**, against the baseline's **12.9 GB**. You need **14**
accelerators just to hold the weights, instead of one. And you pay for them before a single
request arrives.

Why does that matter so much? Because of {{eq:decode-is-bandwidth-bound}} from
{{ch:inf-cpu-gpu}}. To generate a token, the chip reads the weights from memory and does very
little arithmetic for each byte it reads. So throughput is set by bandwidth, not by FLOPs. In
plain words: the chip spends most of its time waiting for data to arrive, not calculating.

And **a sparse parameter costs exactly as many bytes as a dense one**
({{eq:sparsity-moves-the-bottleneck-from-flops-to-memory}}). The whole saving was in a currency
that serving does not spend. It is like saving on petrol by buying a car that is twice as heavy
to park: the saving is real, but it is in the wrong bill.

There is a second effect on top of that, and {{ch:inf-parallelism}} named it. A dense model reads
its weights once and uses them for the whole batch, so the cost of the read is shared. This is
called *amortising* the read. An MoE must read an expert if *any* token in the batch is routed
to it. At batch 1 with $k=4$, you read four experts to make one token. At batch 512 with 64
experts, you read all of them ({{eq:sparsity-erodes-with-batch-size}}).

Put the numbers together at batch 512. The dense baseline serves **76,834** tokens per second.
It is *compute-bound*, which means the chip's arithmetic is the limit. That is the good regime,
because the chip is busy. The 128-expert model serves **21,755** tokens per second across 14
accelerators, and it is *memory-bound*. Per served token (the table counts per million tokens): **$0.012** against **$0.572**.

Now compare it with the dense model that *matches its quality*. Per served token, the sparse
model costs **5.10×** as much.

So: **3.2× cheaper to train, 5.10× more expensive to serve.** Sparsity did not make the system
cheaper. It moved the cost from one budget to another.

That means there is a break-even, and you can compute it. The training saving here is worth about
**$929,650**. The serving penalty is **$0.460** per million tokens. The two lines cross at
**2.02 × 10¹² tokens served**.

In plain words: each million tokens you serve eats a little of the training saving. After about
two trillion tokens, the saving is all gone
({{eq:sparsity-trades-training-cost-for-serving-cost}}).

The other rows of the table put that number in context, and they do not line up the way you
might expect. The 8-expert, $k=1$ design breaks even at **6.98 × 10¹²** tokens. The 8-expert
$k=2$ design breaks even at **1.50 × 10¹³**. Those are *further out* than the much bigger
128-expert design. Why? Their serving penalties are small, so their modest training saving takes
a long time to be eaten up. The aggressive designs are the ones whose economics settle soonest,
in both directions. They save the most up front and lose the most per token afterwards. So
**sparsity's risk grows sharper with the number of experts**. A cautious 8-expert design is not
a smaller version of the same bet. It is a different, gentler bet.

Two trillion tokens is a real quantity with a real meaning. A mid-sized product reaches it in
months. A research model that nobody uses never does. **The same architecture is the right
choice for one team and the wrong one for another, and the number that decides it is a traffic
forecast.** A traffic forecast is a guess about how many tokens users will ask for.

That is the result of {{ch:res-scaling}}, reached through a different mechanism. That chapter got
there through FLOPs and model size. This one gets there through bandwidth and expert count. The
fact that both agree is worth more than either finding on its own.

Now the half that decides whether any of this works at all: the routing.

An MoE only works if tokens spread out across the experts. Learned routing does not spread them
evenly. And the reason is built into the idea itself. It is not a bug in training.

A gate that has learned something useful sends related tokens to the same place. That is what
*specialisation* means. But sending related tokens to the same place is exactly what makes the
load uneven. Balance and specialisation are not two separate goals that happen to clash. **They
are one quantity read in two directions.** Think of a school where every maths question goes to
the maths teacher: that is specialisation, and it is also why the maths teacher has a queue.

Measure it. A uniform router puts **128** tokens on each of 64 experts. A router with a mild
*skew* (bias) of 0.60 puts **5.67×** the average on its busiest expert.

The hardware cannot adjust for that, because each expert's compute is set aside in advance. Each
expert gets a fixed number of *slots*. The number of slots is the *capacity factor* times the
average load. Tokens that arrive after an expert's slots are full get *dropped*. A dropped token
skips the layer completely. Nothing reports an error. The output just gets a little worse,
silently.

At capacity factor 1.0, you set aside exactly the average. Then **25.75%** of routed tokens are
dropped. At the same time, **25.75%** of the slots you paid for sit empty. The same bias that
overflows the busy experts starves the quiet ones.

Raise the factor. At 1.25, 20.11% are dropped and 36.09% of slots are wasted. At 2.0, you pay for
twice the compute. Still **10.90%** are dropped, and **55.45%** of slots sit idle.

**Paying twice for the compute removes less than two thirds of the drops.** The reason is that
the load has a long tail (a few very busy experts) while capacity is the same for everyone. No
setting avoids both problems
({{eq:capacity-factor-trades-dropped-tokens-for-wasted-compute}}). The capacity factor only
chooses the mix. The common choice of about 1.25 is a compromise people found by measuring, not
by any principle.

So force the router to balance. That is what the *auxiliary balance loss* does: it adds a penalty
to training whenever the load is uneven. It works, and that is why it is the standard fix.

It also taxes the very thing you built the architecture for.

Sweep it at capacity factor 1.25. With no balance loss, the skew is 0.900, **36.66%** of tokens
are dropped, specialisation is 0.750, and the loss is **1.9918**. Turn it up to a weight of 0.30:
skew 0.345, 7.80% dropped, specialisation 0.287, and a loss of **1.9322**. That is the best in
the sweep. Turn it up further to 0.80: skew 0.070, **nothing** dropped, specialisation 0.058,
and a loss of **1.9778**.

**Both ends are bad, and the best point is in the middle**
({{eq:balance-and-quality-are-opposed}}). No balance costs **+0.0597**. Heavy balance costs
**+0.0456**. The damage is similar in size, but the causes are opposite.

That symmetry in the numbers hides a dangerous asymmetry in practice. This is the warning the
chapter exists to give.

Too little balance is loud. Tokens drop, throughput collapses, capacity errors appear in the logs,
and somebody gets paged (woken by an alert). It gets fixed within a day.

Too much balance is silent. The model trains fine. The load is beautifully even. The usage charts
look excellent. Nothing is dropped and nothing errors. And yet the model is quietly worth less
than a dense model of the same active size. Every expert has drifted towards being the average
expert. You are paying 86× the bytes for a model that has stopped specialising.

**One failure pages you and the other does not**, and the second one is the one that reaches
production. The only tool that catches it is a measurement of specialisation. Examples are
*routing entropy* (a number for how spread out or focused the routing is) or a breakdown of
which kinds of text each expert receives. Neither is on any default dashboard.

One last number sharpens the serving story. The model is **32× sparse per token**: each token
uses 2 experts out of 64. But routing happens per token, so a request with many tokens touches
more experts. At 8 tokens, it touches 22.4% of the experts. At 64 tokens, 86.9%. At **512
tokens, 100.0%**.

**Sparsity is a property of a token; density is a property of a request.** And every serving
cost is charged per request: the weights that must sit in memory, the bytes read, the
accelerators needed.

Be clear about what this does and does not undermine. The architecture is not failing at
anything it promised. Each token really is processed by two experts out of sixty-four. The
arithmetic really is what a much smaller model would do. The training saving really is in the
bank. What changed is the unit of accounting underneath the claim. The research result is stated
per token, because the mechanism lives at the level of a token. The bill is computed per request,
because a request is what a user sends. Nobody lied about anything. The two numbers simply differ
by a factor of thirty-two.

That is the whole chapter in one line: the sparsity is real where the training happens, and it
has mostly vanished by the time anyone is billed for it.

## 5. Formal Explanation

**Counting parameters and FLOPs.** Take a transformer with $L$ layers and model dimension $d$
(the length of each token's vector). Each layer has $4d^2$ attention parameters and a
feed-forward block of $8d^2$ parameters. Then:

$$N_{\text{total}} = L(4d^2 + 8Ed^2), \qquad N_{\text{active}} = L(4d^2 + 8kd^2)$$

Serving reads $N_{\text{total}}$, scaled by how many of the experts get touched. Training and
per-token arithmetic scale with $N_{\text{active}}$. The two numbers differ by a factor of about
$E/k$. In plain words: the total grows with the number of experts, the active part grows only
with the number each token uses.

**How much quality the extra parameters buy.** Sparse parameters help, but less than dense ones.
We model that as $N_{\text{eff}} = N_{\text{active}} (N_{\text{total}}/N_{\text{active}})^{\rho}$
with $\rho \in (0,1)$. Here "eff" means *effective*: the size of the dense model that would be
just as good. Then we apply a dense scaling law to $N_{\text{eff}}$. Everything in this chapter
moves steadily in one direction as $\rho$ changes, and the conclusions in words do not depend on
its exact value. $\rho$ decides *where* the break-even sits, not *whether* there is one.

**Expert coverage.** Suppose $m$ tokens are each routed, independently, to $k$ of $E$ experts.
The expected share of experts that get at least one token is $1 - (1 - k/E)^m$ —
{{eq:sparsity-erodes-with-batch-size}}. This reaches 1 exponentially fast in $m$, the number of
tokens. So coverage is complete long before batch sizes reach the values used in production.

**Capacity.** Write the load on expert i as $\ell_i$, and the capacity as
$c = f \cdot \bar\ell$, where f is the capacity factor and ℓ̄ is the average load. Dropped tokens
are $\sum_i (\ell_i - c)^+$ and idle slots are $\sum_i (c - \ell_i)^+$. (The little plus sign
means "count it only if it is positive".) Both are positive whenever the load is not perfectly
even. Only $f \to \infty$ (infinite capacity) gets rid of drops, and it gets rid of none of the
waste.

**The balance trade.** Write the loss as
$L = L_0 - g(\sigma) + p \cdot \text{drop}(\sigma, f)$ for specialisation $\sigma$. Here $g$ is
the gain from specialising, and it is increasing. The drop term is also increasing in $\sigma$. The best
point is where the two slopes are equal:
$g'(\sigma^\star) = p \cdot \partial\text{drop}/\partial\sigma$. Both sides are positive, so the
best point lies strictly inside the range for any $p > 0$ and any strictly increasing $g$. In
plain words: as long as specialising helps and dropping hurts, the answer is never "all the way"
in either direction.

## 6. Mathematical Foundation

Sparse parameters are free in FLOPs and full price in bytes:

$$\text{FLOPs} \propto N_{\text{active}} = 3.0\times, \qquad \text{bytes} \propto N_{\text{total}} = 85.7\times$$ (eq:sparsity-moves-the-bottleneck-from-flops-to-memory)

That is **1103.8 GB** against **12.9 GB**, and **14** accelerators against **1**.

This turns one budget into another:

$$T^\star = \frac{\text{training saved}}{\text{serving penalty per token}} = 2.02 \times 10^{12} \ \text{tokens}$$ (eq:sparsity-trades-training-cost-for-serving-cost)

**3.2× cheaper to train, 5.10× more expensive to serve.**

Capacity is handed out evenly, but load is not even:

$$\text{drop}(f) = \sum_i (\ell_i - f\bar\ell)^+, \qquad \text{idle}(f) = \sum_i (f\bar\ell - \ell_i)^+$$ (eq:capacity-factor-trades-dropped-tokens-for-wasted-compute)

At $f = 1.0$: **25.75%** dropped. At $f = 2.0$: **10.90%** dropped and **55.45%** idle.

And the balance loss has its best point in the middle:

$$g'(\sigma^\star) = p \cdot \frac{\partial\,\text{drop}}{\partial \sigma}, \qquad \Delta L = +0.0597 \ (\text{no balance}), \ +0.0456 \ (\text{heavy})$$ (eq:balance-and-quality-are-opposed)

## 7. Internal Mechanics

Why is the comparison at equal FLOPs the wrong one? Because it holds fixed the very resource
sparsity was designed to save, so the answer is decided in advance. It is the same mistake as
comparing two video compression schemes at equal decoding time. The comparison is well defined,
but it is not the decision anyone faces. The real decision is "what is the cheapest system that
reaches quality $q$?" To answer it, you must match the two models on $q$.

The bandwidth mechanism is worth saying again, because it feels backwards if you think from the
training side. During training, *arithmetic intensity* is high. That is the amount of arithmetic
done per byte read. Batches are large, intermediate results get reused, and the matrices are big.
So FLOPs dominate, and sparsity's saving is fully realised. During decode, arithmetic intensity
is low. Each step makes one token per sequence and reads all the weights that token needs. **The
same architecture sits on opposite sides of the roofline in its two life stages.** (The
*roofline* is a chart that shows whether a job is limited by compute or by memory.) That is why a
design judged in one stage gets its price wrong in the other.

The exponential form of expert coverage has a practical consequence. Because coverage is
$1 - (1-k/E)^m$, it fills up *fast*. With $k/E = 1/32$, coverage passes 87% by 64 tokens. At
production batch sizes, there is no setting where the sparse model reads meaningfully fewer bytes
than the dense model it contains. The sparsity is real per token and almost absent per request.
No scheduling trick gets it back. Routing depends on the content of each token, so grouping
tokens by which expert they like fights against load balance. That is the result
`affinity-fights-balance` from {{ch:inf-parallelism}}.

The capacity mechanism is a queueing result in disguise. A queue is any line of work waiting for
a fixed server. Fixed, even capacity against uneven demand always wastes some slots and always
drops some work. Only the split between the two moves. This is the same structure as the approval
queue in {{ch:sec-permissions}} and the review budget in {{ch:rai-oversight}}: a fixed service
capacity meeting a lopsided stream of arrivals. It gives the same kind of answer. There is no
free setting, only a trade with a price.

Finally, why is the best balance point in the middle for *any* positive drop penalty? The gain
from specialisation is *concave* and increasing in skew: it rises, but more and more slowly. The
cost of drops is increasing and *convex* in skew: it rises, and faster and faster. A benefit that
flattens out against a cost that speeds up always has a best point in the middle, as long as both
slopes start positive. The result comes from the shapes alone. So a team that finds its best
point at one end has almost certainly measured one of the two terms wrongly. Usually it is
specialisation, because nobody measures it.

## 8. Implementation

The first listing puts a price on the exchange between training cost and serving cost.

```python {tier=A name=sparsity-moves-the-bottleneck-from-flops-to-memory}
"""Sparsity trades a training cost for a serving cost, and the exchange rate is your traffic.

A mixture-of-experts layer replicates the feed-forward block E times and routes each token to k
of them (cite:shazeer2017moe, cite:fedus2021switch). Total parameters grow by roughly E; FLOPs
per token grow by roughly k. That decoupling is the whole idea and it is real.

What it does not do is make the model cheaper to serve. A generation step reads weights and does
little arithmetic per byte read, so throughput is set by bandwidth
(cite:pope2022inference), and sparse parameters cost exactly as many bytes as dense ones
(eq:sparsity-moves-the-bottleneck-from-flops-to-memory).

So the honest framing is not "cheaper" or "better". It is an exchange: fewer training FLOPs for
a given quality, more bytes moved per served token, and a break-even measured in tokens served
(eq:sparsity-trades-training-cost-for-serving-cost).
"""
D_MODEL, LAYERS = 4096, 32
D2 = D_MODEL ** 2
ATTN_PER_LAYER = 4 * D2          # qkv + out projections
FFN_PER_LAYER = 8 * D2           # up + down, 4x expansion
BYTES = 2                        # bf16 weights
RHO = 0.35                       # sparse parameters are worth this much, in log space
E_FLOOR, A_RED, ALPHA = 1.69, 753.6, 0.34
HBM_BW = 3.35e12                 # bytes/s per accelerator
FLOPS = 9.9e14                   # bf16 FLOP/s per accelerator
GPU_HOUR = 3.20
TRAIN_TOKENS = 4e12


def config(experts, k):
    attn = LAYERS * ATTN_PER_LAYER
    total = attn + LAYERS * experts * FFN_PER_LAYER
    active = attn + LAYERS * k * FFN_PER_LAYER
    return total, active


def effective(total, active):
    """Dense-equivalent parameters: sparse capacity counts, sublinearly."""
    return active * (total / active) ** RHO


def loss_of(n_eff):
    return E_FLOOR + A_RED / n_eff ** ALPHA


def dense_for(target_loss):
    """Parameter count a dense model needs to reach a given loss."""
    return (A_RED / (target_loss - E_FLOOR)) ** (1 / ALPHA)


CONFIGS = [
    ("dense",           1, 1),
    ("8 experts, k=1",  8, 1),
    ("8 experts, k=2",  8, 2),
    ("64 experts, k=2", 64, 2),
    ("128 experts, k=4", 128, 4),
]

print("What sparsity buys and what it costs.")
print()
print(f"{'configuration':>20}{'total params':>15}{'active':>13}{'dense-equiv':>14}"
      f"{'loss':>9}{'weights (GB)':>15}{'80GB GPUs':>12}")
print("-" * 98)
rows = {}
for name, e, k in CONFIGS:
    total, active = config(e, k)
    neff = effective(total, active)
    gb = total * BYTES / 1e9
    rows[name] = (total, active, neff, loss_of(neff), gb, int(-(-gb // 80)), e, k)
    print(f"{name:>20}{total:>15.3e}{active:>13.3e}{neff:>14.3e}"
          f"{loss_of(neff):>9.3f}{gb:>15.1f}{-(-gb // 80):>12.0f}")

DENSE = rows["dense"]
BEST = min(rows, key=lambda n: rows[n][3])
print()
print(f"best loss: {BEST} at {rows[BEST][3]:.3f}, against {DENSE[3]:.3f} dense")
print(f"it uses {rows[BEST][1] / DENSE[1]:.1f}x the FLOPs per token"
      f" and {rows[BEST][0] / DENSE[0]:.1f}x the weights")

print()
print()
print("The fair comparison: a dense model at the same quality.")
print()
print(f"{'configuration':>20}{'loss':>9}{'dense needed':>15}{'active params':>16}"
      f"{'training FLOPs':>17}{'cheaper to train by':>22}")
print("-" * 99)
match = {}
for name, e, k in CONFIGS:
    total, active, neff, l, gb, gpus, _, _ = rows[name]
    dn = dense_for(l)
    tr_sparse = 6 * active * TRAIN_TOKENS
    tr_dense = 6 * dn * TRAIN_TOKENS
    match[name] = (dn, tr_sparse, tr_dense)
    print(f"{name:>20}{l:>9.3f}{dn:>15.3e}{active:>16.3e}"
          f"{tr_sparse:>17.2e}{tr_dense / tr_sparse:>21.1f}x")

print()
print(f"`{BEST}` trains {match[BEST][2] / match[BEST][1]:.1f}x cheaper than the dense")
print(f"model it matches ({match[BEST][0]:.2e} parameters)")

print()
print()
print("Now serving, at system level, where the bytes are charged.")
print()


def touched(experts, k, batch):
    """Expected share of experts at least one token in the batch routes to."""
    if experts == 1:
        return 1.0
    return 1.0 - (1.0 - k / experts) ** batch


def gpus_for(gb):
    return max(1, int(-(-gb // 80)))


def serve(total_gb, attn_bytes, expert_bytes, active, experts, k, batch):
    """System tokens/s and the GPU count holding the weights."""
    g = gpus_for(total_gb)
    read = attn_bytes + expert_bytes * touched(experts, k, batch)
    mem = batch / (read / (g * HBM_BW))
    comp = g * FLOPS / (2 * active)
    return min(mem, comp), g, ("memory" if mem < comp else "compute")


print(f"{'configuration':>20}{'batch':>8}{'experts touched':>18}{'GPUs':>7}"
      f"{'tokens/s':>13}{'bound by':>11}{'$ / 1M tokens':>16}")
print("-" * 93)
thr, cost = {}, {}
for name, e, k in CONFIGS:
    total, active, neff, l, gb, gpus, _, _ = rows[name]
    attn_bytes = LAYERS * ATTN_PER_LAYER * BYTES
    expert_bytes = LAYERS * e * FFN_PER_LAYER * BYTES
    for batch in (1, 32, 512):
        tps, g, bound = serve(gb, attn_bytes, expert_bytes, active, e, k, batch)
        c = g * GPU_HOUR / 3600 / tps * 1e6
        thr[(name, batch)] = tps
        cost[(name, batch)] = c
        print(f"{name:>20}{batch:>8}{touched(e, k, batch):>18.1%}{g:>7}"
              f"{tps:>13.0f}{bound:>11}{c:>16.3f}")
    print()

print()
print("Against the dense model that matches each one's quality.")
print()
print(f"{'configuration':>20}{'loss':>9}{'sparse $ / 1M':>16}"
      f"{'matched dense $ / 1M':>23}{'serving penalty':>18}")
print("-" * 86)
BATCH = 512
penalty = {}
for name, e, k in CONFIGS:
    total, active, neff, l, gb, gpus, _, _ = rows[name]
    dn = match[name][0]
    dgb = dn * BYTES / 1e9
    dtps, dg, _ = serve(dgb, dn * BYTES, 0.0, dn, 1, 1, BATCH)
    dcost = dg * GPU_HOUR / 3600 / dtps * 1e6
    penalty[name] = cost[(name, BATCH)] / dcost
    print(f"{name:>20}{l:>9.3f}{cost[(name, BATCH)]:>16.3f}"
          f"{dcost:>23.3f}{cost[(name, BATCH)] / dcost:>17.2f}x")

print()
print(f"at batch {BATCH}, `{BEST}` serves at {penalty[BEST]:.1f}x the cost of the")
print("dense model it matches, and trains at a fraction of it")

print()
print()
print("So there is a break-even, and it is measured in tokens served.")
print()
print(f"{'configuration':>20}{'training saved ($)':>21}"
      f"{'extra serving $ / 1M tok':>27}{'break-even tokens served':>27}")
print("-" * 95)
breakeven = {}
FLOP_COST = GPU_HOUR / 3600 / FLOPS      # dollars per training FLOP, roughly
for name, e, k in CONFIGS:
    if name == "dense":
        continue
    saved = (match[name][2] - match[name][1]) * FLOP_COST
    dn = match[name][0]
    dgb = dn * BYTES / 1e9
    dtps, dg, _ = serve(dgb, dn * BYTES, 0.0, dn, 1, 1, BATCH)
    dcost = dg * GPU_HOUR / 3600 / dtps * 1e6
    extra = cost[(name, BATCH)] - dcost
    be = saved / extra * 1e6 if extra > 0 else float("inf")
    breakeven[name] = be
    print(f"{name:>20}{saved:>21,.0f}{extra:>27.3f}{be:>27.3e}")

SAVED_BEST = (match[BEST][2] - match[BEST][1]) * FLOP_COST
EXTRA_BEST = SAVED_BEST / breakeven[BEST] * 1e6
print()
print("Below the break-even the sparse model is the cheaper system; above it,")
print("the dense one is.")

print(f"""
The first table is the decoupling that makes sparsity interesting. `{BEST}` reaches a loss of
{rows[BEST][3]:.3f} against the dense baseline's {DENSE[3]:.3f}, using
{rows[BEST][1] / DENSE[1]:.1f} times the FLOPs per token and
**{rows[BEST][0] / DENSE[0]:.1f} times the weights** -- {rows[BEST][4]:.0f} GB against
{DENSE[4]:.0f}, which is {rows[BEST][5]} accelerators against {DENSE[5]}.

The model credits a sparse parameter at {RHO:.2f} of a dense one in log space. That number is
the whole argument's sensitivity and it is not measured here; the structure below is what
transfers.

The matched-quality table is the comparison that should be made and usually is not. Rather than
asking "is this better than a dense model with the same FLOPs", ask what dense model reaches the
same loss. For `{BEST}` that is {match[BEST][0]:.2e} parameters, and the sparse model trains
**{match[BEST][2] / match[BEST][1]:.1f} times cheaper** than it.

**That is the real result, and it is a training result.**

The serving table is the other half (eq:sparsity-moves-the-bottleneck-from-flops-to-memory).
Every configuration is memory-bound at small batch, because a generation step reads weights and
does almost nothing per byte read. A dense model amortises one weight read across the whole
batch. **An MoE reads an expert if any token in the batch routes to it** -- so at batch 1 a
`k = 4` model reads four experts to produce one token, and at batch {BATCH} it reads all of
them.

Expert reuse is therefore a function of batch size, which is a function of concurrent traffic,
which is a product fact rather than a modelling one.

The penalty table puts the two halves together. At batch {BATCH}, `{BEST}` costs
**{penalty[BEST]:.1f} times** the dense model that matches its quality, per served token, while
having cost {match[BEST][2] / match[BEST][1]:.1f} times less to train.

**Sparsity does not make the system cheaper. It moves the cost from training to serving**
(eq:sparsity-trades-training-cost-for-serving-cost), and whether that is a good trade is
arithmetic rather than architecture.

The break-even table does that arithmetic. For `{BEST}` the training saving is worth about
${SAVED_BEST:,.0f} and the serving penalty is {EXTRA_BEST:.3f} per million tokens, which break
even at **{breakeven[BEST]:.2e} tokens served**.

Below that the sparse model is the cheaper system outright; above it the dense one is, and the
gap grows with every served token. Two trillion tokens is a real quantity -- a mid-sized product
reaches it in months and a research artefact never does -- which is exactly why the same
architecture is the right answer for one team and the wrong one for another.

Which reproduces ch:res-scaling's result in a second variable. That chapter found the
training-optimal model is not the deployment-optimal one and that the gap widens with serving
volume. This one finds the same for sparsity, from a completely different mechanism -- bandwidth
rather than FLOPs. **Two independent analyses, one conclusion: the serving forecast is a model
architecture decision**, and it is usually made by people who are not in the room.

None of this touches whether the routing works at all, which is the second listing's problem and
a different kind of failure.""")
```

## 9. Practical Example

What sparsity buys and what it costs:

```
       configuration   total params       active   dense-equiv     loss   weights (GB)   80GB GPUs
--------------------------------------------------------------------------------------------------
               dense      6.442e+09    6.442e+09     6.442e+09    2.038           12.9           1
      8 experts, k=1      3.651e+10    6.442e+09     1.182e+10    1.973           73.0           1
      8 experts, k=2      3.651e+10    1.074e+10     1.648e+10    1.943           73.0           1
     64 experts, k=2      2.770e+11    1.074e+10     3.349e+10    1.889          554.1           7
    128 experts, k=4      5.519e+11    1.933e+10     6.247e+10    1.851         1103.8          14
```

**3.0× the FLOPs per token and 85.7× the weights**
({{eq:sparsity-moves-the-bottleneck-from-flops-to-memory}}). In plain words: three times the
arithmetic, but nearly eighty-six times the memory.

```
       configuration     loss   dense needed   active params   training FLOPs   cheaper to train by
---------------------------------------------------------------------------------------------------
               dense    2.038      6.442e+09       6.442e+09         1.55e+23                  1.0x
      8 experts, k=2    1.943      1.648e+10       1.074e+10         2.58e+23                  1.5x
     64 experts, k=2    1.889      3.349e+10       1.074e+10         2.58e+23                  3.1x
    128 experts, k=4    1.851      6.247e+10       1.933e+10         4.64e+23                  3.2x
```

Against the dense model at **the same loss**, the sparse one trains **3.2× cheaper**.

```
       configuration   batch   experts touched   GPUs     tokens/s   bound by   $ / 1M tokens
---------------------------------------------------------------------------------------------
               dense       1            100.0%      1          260     memory           3.419
               dense     512            100.0%      1        76834    compute           0.012
    128 experts, k=4       1              3.1%     14         1213     memory          10.257
    128 experts, k=4     512            100.0%     14        21755     memory           0.572
```

```
       configuration     loss   sparse $ / 1M   matched dense $ / 1M   serving penalty
--------------------------------------------------------------------------------------
               dense    2.038           0.012                  0.012             1.00x
      8 experts, k=1    1.973           0.038                  0.021             1.78x
     64 experts, k=2    1.889           0.287                  0.060             4.77x
    128 experts, k=4    1.851           0.572                  0.112             5.10x
```

**5.10× the serving cost of the dense model it matches.**

```
       configuration   training saved ($)   extra serving $ / 1M tok   break-even tokens served
-----------------------------------------------------------------------------------------------
      8 experts, k=1              115,938                      0.017                  6.981e+12
      8 experts, k=2              123,713                      0.008                  1.500e+13
     64 experts, k=2              490,377                      0.227                  2.160e+12
    128 experts, k=4              929,650                      0.460                  2.022e+12
```

**Break-even at 2.02 × 10¹² tokens served**
({{eq:sparsity-trades-training-cost-for-serving-cost}}). Below that volume the sparse model is
the cheaper system; above it, the dense one wins.

The second listing puts a price on the routing.

```python {tier=A name=capacity-factor-trades-dropped-tokens-for-wasted-compute}
"""Routing is a load-balancing problem with a quality term, and the two pull opposite ways.

An MoE layer only works if tokens spread across experts. Learned routing does not spread them:
gates that specialise are gates that concentrate, and concentration is what makes an expert
useful.

Two consequences follow. Hardware needs a fixed per-expert capacity, so an imbalanced batch
either drops tokens or wastes compute, and the capacity factor picks the mix
(eq:capacity-factor-trades-dropped-tokens-for-wasted-compute).

And the auxiliary loss that forces balance is a direct tax on the specialisation that motivated
the architecture (cite:shazeer2017moe, cite:fedus2021switch). Push it hard enough and every
expert becomes the average expert (eq:balance-and-quality-are-opposed).
"""
import math

EXPERTS, TOPK, TOKENS = 64, 2, 4096
BASE_LOSS, SPEC_GAIN, DROP_PENALTY = 2.050, 0.300, 0.550
MAX_SKEW = 1.20


def loads(skew):
    """Expected tokens per expert under a power-law routing distribution."""
    w = [(i + 1) ** -skew for i in range(EXPERTS)]
    z = sum(w)
    return [TOKENS * TOPK * x / z for x in w]


def capacity_split(skew, factor):
    """Dropped and wasted token-slots at a given capacity factor."""
    ld = loads(skew)
    cap = factor * TOKENS * TOPK / EXPERTS
    dropped = sum(max(0.0, x - cap) for x in ld)
    wasted = sum(max(0.0, cap - x) for x in ld)
    allocated = factor * TOKENS * TOPK
    return dropped / (TOKENS * TOPK), wasted / allocated, cap


def specialisation(skew):
    """How concentrated the routing is, normalised against the steepest gate."""
    return min(1.0, skew / MAX_SKEW)


print("How unevenly a learned router actually spreads tokens.")
print()
print(f"{'routing skew':>15}{'busiest expert':>17}{'quietest':>12}"
      f"{'max / mean':>13}{'specialisation':>17}")
print("-" * 74)
for s in (0.0, 0.3, 0.6, 0.9, 1.2):
    ld = loads(s)
    mean = sum(ld) / EXPERTS
    print(f"{s:>15.2f}{max(ld):>17.1f}{min(ld):>12.1f}"
          f"{max(ld) / mean:>13.2f}{specialisation(s):>17.3f}")

print()
print(f"a perfectly uniform router puts {TOKENS * TOPK / EXPERTS:.0f} tokens on each")
print("of 64 experts; a mildly skewed one puts several times that on the first")

print()
print()
print("Capacity is fixed per expert, so imbalance costs one of two ways.")
print()
SKEW = 0.6
print(f"at routing skew {SKEW:.2f}")
print()
print(f"{'capacity factor':>18}{'slots per expert':>19}{'tokens dropped':>17}"
      f"{'capacity wasted':>18}{'compute multiple':>19}")
print("-" * 91)
for cf in (1.0, 1.1, 1.25, 1.5, 2.0, 3.0):
    dropped, wasted, cap = capacity_split(SKEW, cf)
    print(f"{cf:>18.2f}{cap:>19.0f}{dropped:>17.2%}{wasted:>18.2%}"
          f"{cf:>19.2f}x")

print()
print(f"at capacity factor 1.0, {capacity_split(SKEW, 1.0)[0]:.1%} of routed tokens are dropped")
print(f"at 2.0, {capacity_split(SKEW, 2.0)[0]:.1%} still are, and"
      f" {capacity_split(SKEW, 2.0)[1]:.1%} of the allocated compute is idle")

print()
print()
print("The auxiliary balance loss, which is the usual fix.")
print()


def skew_under(alpha):
    """Routing skew as the balance loss is strengthened."""
    return 0.90 * math.exp(-3.2 * alpha)


CF = 1.25
print(f"at capacity factor {CF:.2f}")
print()
print(f"{'balance weight':>17}{'routing skew':>15}{'max / mean':>13}"
      f"{'dropped':>10}{'specialisation':>17}{'model loss':>13}")
print("-" * 85)
results = {}
for alpha in (0.00, 0.05, 0.10, 0.20, 0.30, 0.40, 0.60, 0.80):
    s = skew_under(alpha)
    ld = loads(s)
    mean = sum(ld) / EXPERTS
    dropped, wasted, cap = capacity_split(s, CF)
    spec = specialisation(s)
    l = BASE_LOSS - SPEC_GAIN * spec ** 0.5 + DROP_PENALTY * dropped
    results[alpha] = (s, max(ld) / mean, dropped, spec, l)
    print(f"{alpha:>17.2f}{s:>15.3f}{max(ld) / mean:>13.2f}"
          f"{dropped:>10.2%}{spec:>17.3f}{l:>13.4f}")

BEST_A = min(results, key=lambda a: results[a][4])
print()
print(f"best loss at balance weight {BEST_A:.2f}: {results[BEST_A][4]:.4f}")
print(f"no balance loss at all: {results[0.0][4]:.4f}"
      f" (+{results[0.0][4] - results[BEST_A][4]:.4f}, {results[0.0][2]:.1%} dropped)")
print(f"heavy balance loss:     {results[0.80][4]:.4f}"
      f" (+{results[0.80][4] - results[BEST_A][4]:.4f},"
      f" specialisation {results[0.80][3]:.3f})")

print()
print()
print("Both failure directions cost about the same, for opposite reasons.")
print()
print(f"{'setting':>26}{'what goes wrong':>37}{'loss above best':>18}")
print("-" * 81)
for alpha, why in ((0.00, "a quarter of tokens dropped"),
                   (0.10, "still dropping heavily"),
                   (0.20, "nearly balanced, still specialised"),
                   (0.30, "the compromise"),
                   (0.60, "experts becoming similar"),
                   (0.80, "every expert is the average expert")):
    tag = "  <- best" if alpha == BEST_A else ""
    print(f"{f'balance weight {alpha:.2f}':>26}{why:>37}"
          f"{results[alpha][4] - results[BEST_A][4]:>+18.4f}{tag}")

print()
print("The optimum is interior and neither end is safe")
print("(eq:balance-and-quality-are-opposed).")

print()
print()
print("And one more thing the router decides: how much of the model a single")
print("request touches.")
print()
print(f"{'sequence length':>18}{'expected experts touched':>27}"
      f"{'share of weights read':>24}{'effective sparsity':>21}")
print("-" * 90)
for seq in (1, 8, 64, 512, 4096):
    frac = 1.0 - (1.0 - TOPK / EXPERTS) ** seq
    print(f"{seq:>18}{frac * EXPERTS:>27.1f}{frac:>24.1%}"
          f"{1 / max(frac, 1e-9):>20.1f}x")

SEQ = 512
FRAC = 1.0 - (1.0 - TOPK / EXPERTS) ** SEQ
print()
print(f"a single {SEQ}-token request touches {FRAC:.1%} of the experts")
print(f"the model is {EXPERTS // TOPK}x sparse per token and"
      f" {1 / FRAC:.1f}x sparse per request")

print(f"""
The first table is the fact that makes routing hard. A uniform router would put
{TOKENS * TOPK / EXPERTS:.0f} tokens on each of {EXPERTS} experts. A router with skew
{SKEW:.2f} -- mild by any standard -- puts {max(loads(SKEW)) / (TOKENS * TOPK / EXPERTS):.2f}
times the mean on its busiest expert and specialises at {specialisation(SKEW):.3f}.

Those two columns are the same phenomenon. **A gate that has learned something puts related
tokens together**, and putting related tokens together is exactly what unbalances the load.
Balance and specialisation are not independent objectives that happen to conflict; they are the
same quantity read in two directions.

The capacity table is what that costs on hardware
(eq:capacity-factor-trades-dropped-tokens-for-wasted-compute). Each expert gets a fixed number
of slots, `capacity factor x tokens x k / experts`. At factor 1.0 the allocation exactly matches
the average and **{capacity_split(SKEW, 1.0)[0]:.1%} of routed tokens are dropped** -- they skip
the layer entirely, which is a silent quality loss rather than an error. Doubling the capacity
to factor 2.0 costs twice the compute, still drops {capacity_split(SKEW, 2.0)[0]:.1%}, and
leaves {capacity_split(SKEW, 2.0)[1]:.1%} of the allocated slots idle.

**Paying twice for the compute removes less than two thirds of the drops**, because the
distribution has a tail and capacity is uniform. There is no setting that avoids both, the
capacity factor only picks the mix, and the usual choice of about {CF:.2f} is a compromise
arrived at by measuring rather than by principle.

The balance-loss table is the standard remedy and it has the shape the section title promised.
With no auxiliary loss, {results[0.0][2]:.1%} of tokens are dropped and the model loses
**{results[0.0][4] - results[BEST_A][4]:.4f}** against the best setting. With a heavy one,
specialisation falls to {results[0.80][3]:.3f} and it loses
**{results[0.80][4] - results[BEST_A][4]:.4f}** -- comparable damage, for the opposite reason.

**The optimum is interior and both ends are bad** (eq:balance-and-quality-are-opposed). At
balance weight {BEST_A:.2f} the model reaches {results[BEST_A][4]:.4f}, with
{results[BEST_A][2]:.1%} dropped and specialisation {results[BEST_A][3]:.3f}.

That is worth stating as a warning, because the two failures look completely different in
practice. Too little balance shows up as throughput collapse and dropped tokens -- visible,
alarming, quickly fixed. Too much shows up as a model that trains fine, serves fine, balances
beautifully, and is quietly worth less than a dense model of the same active size. **One failure
pages you and the other does not**, and the second is the one that survives to production.

The last table returns to the serving question from the first listing, and sharpens it. The
model is {EXPERTS // TOPK}x sparse per token -- {TOPK} experts of {EXPERTS}. But routing is
per-token, so a single {SEQ}-token request touches **{FRAC:.1%} of the experts**, and its
effective sparsity is {1 / FRAC:.1f}x rather than {EXPERTS // TOPK}x.

**Sparsity is a property of a token and density is a property of a request.** Everything about
serving -- the weights that must be resident, the bytes read, the accelerators required -- is
charged at the request level, which is why the first listing's serving penalty exists at all.""")
```

```
   routing skew   busiest expert    quietest   max / mean   specialisation
--------------------------------------------------------------------------
           0.00            128.0       128.0         1.00            0.000
           0.30            321.3        92.3         2.51            0.250
           0.60            726.0        59.9         5.67            0.500
           0.90           1427.5        33.8        11.15            0.750
```

```
   capacity factor   slots per expert   tokens dropped   capacity wasted   compute multiple
-------------------------------------------------------------------------------------------
              1.00                128           25.75%            25.75%               1.00x
              1.25                160           20.11%            36.09%               1.25x
              2.00                256           10.90%            55.45%               2.00x
              3.00                384            5.33%            68.44%               3.00x
```

**Doubling the compute removes less than two thirds of the drops**
({{eq:capacity-factor-trades-dropped-tokens-for-wasted-compute}}).

```
   balance weight   routing skew   max / mean   dropped   specialisation   model loss
-------------------------------------------------------------------------------------
             0.00          0.900        11.15    36.66%            0.750       1.9918
             0.20          0.475         4.10    13.74%            0.395       1.9369
             0.30          0.345         2.86     7.80%            0.287       1.9322
             0.60          0.132         1.52     0.74%            0.110       1.9546
             0.80          0.070         1.25     0.00%            0.058       1.9778
```

**Both ends are bad: +0.0597 with no balance, +0.0456 with heavy balance**
({{eq:balance-and-quality-are-opposed}}).

```
   sequence length   expected experts touched   share of weights read   effective sparsity
------------------------------------------------------------------------------------------
                 1                        2.0                    3.1%                32.0x
                 8                       14.4                   22.4%                 4.5x
                64                       55.6                   86.9%                 1.2x
               512                       64.0                  100.0%                 1.0x
```

**32× sparse per token, 1.0× sparse per request.** In plain words: by the time a request is a
few hundred tokens long, it uses the whole model.

## 10. Production Considerations

Compare against the dense model at matched **loss**, never at matched FLOPs. Sparsity wins the
FLOP-matched comparison by design, so it tells you nothing.

State the decision as a break-even in tokens served. Get a traffic forecast in writing. Two
trillion tokens is what separates the right answer from the wrong one.

Budget for the weights before you think about the arithmetic. 1103.8 GB means 14 accelerators
standing idle when traffic is low. You pay that cost whether or not anyone sends a request.

Measure specialisation all the time, not just balance. Load balance is on every dashboard.
Routing entropy is on none. And the silent failure is the one only entropy can see.

Tune the capacity factor by measuring drops and idle slots together. Both are positive at every
setting. Reporting only one of them is how a team convinces itself that a factor is free.

Treat dropped tokens as a quality metric, not an error rate. They do not raise exceptions, but
they do change the outputs.

Do not group tokens by expert preference to win back sparsity. It fights load balance
({{ch:inf-parallelism}}), and coverage fills up by 64 tokens anyway.

Re-run the break-even after every improvement to serving efficiency. Quantisation (storing
weights in fewer bits) and better batching change the serving side, and that moves the crossing
point.

## 11. Common Mistakes

**Comparing at equal FLOPs.** This fixes the conclusion in advance and answers no real question.

**Calling a sparse model "cheap".** It is cheap in FLOPs and expensive in bytes, and serving
spends bytes.

**Ignoring the cost of weights sitting in memory when traffic is low.** Fourteen accelerators,
1213 tokens per second, and a bill that does not care how busy you are.

**Reporting balance without specialisation.** The failure that reaches production cannot be seen
in the balance metric.

**Choosing a capacity factor from the drop rate alone.** Idle slots are the other half of the
cost, and they are the larger half.

**Assuming per-token sparsity is per-request sparsity.** 32× becomes 1.0× by 512 tokens.

## 12. Failure Modes

**A sparse model shipped in a consumer product.** It costs 5.10× as much to serve, and the team
finds out from the inference bill after launch.

**Capacity factor 1.0 chosen to be efficient.** 25.75% of tokens silently skip the layer.

**The balance loss turned up until the dashboards look clean.** Specialisation falls to 0.058.
There are no alerts. The architecture is now just an expensive dense model.

**Expert-preference batching added to win back throughput.** The load becomes more lopsided,
drops rise, and the fix makes things worse.

**A sparse model evaluated only during training.** Arithmetic intensity is high there, so the
sparsity looks fully realised. The serving profile is never measured.

**A break-even computed once and never again.** The serving side improves, and the crossing point
moves.

## 13. Alternatives

**A dense model of the matched size.** It is simpler, fits on one accelerator here, and is 5.10×
cheaper per served token. It is the right answer above the break-even volume.

**Fewer, larger experts.** This cuts the total bytes and slows how fast coverage fills up. The
price is coarser specialisation. The 8-expert rows show the shape of this trade.

**Shared-plus-routed experts.** Here every token also goes through a shared dense path. So no
token goes unserved when an expert is full. A drop then lowers quality gently instead of making
the token skip the layer entirely, like a slope rather than a cliff.

**Quantise the experts.** Store expert weights in fewer bits. This attacks the real constraint,
bytes, rather than FLOPs. It also combines with everything else in this section.

**Distil the sparse model into a dense one.** *Distillation* trains a smaller model to copy a
bigger one. You collect the training saving once and then serve with dense economics. This is the
natural move for anything past the break-even.

## 14. Evaluation

Fit your own $\rho$ — the reduced credit sparse parameters earn — from a ladder of small training
runs. Everything in this chapter moves steadily with it, and nobody publishes theirs.

Measure serving cost per token at your real mix of batch sizes, not at a benchmark batch. The
point from {{ch:inf-edge}} applies: benchmarks measure short bursts, but users produce steady
load.

Compute your break-even and compare it with your token forecast for the next twelve months. If
the two are within a factor of two of each other, the architecture decision is really a
forecasting decision.

Log routing entropy and the load on each expert together, on every run. The pair tells the two
failure modes apart. Neither number alone can.

Measure the dropped-token rate and see whether it lines up with output quality on a held-out test
set. If quality does not change at all, your capacity factor is too high.

## 15. Advanced Concepts

The $\rho$ parameter carries the whole numerical argument, and it is almost certainly not a
constant. Sparse capacity should help most when the data is varied — many domains, many
languages, many formats. It should help least when the data is uniform, because there is nothing
to specialise on. That predicts $\rho$ rising with the variety of the training *corpus* (the body
of text the model learns from). If so, **the case for sparsity is strongest for exactly the
general-purpose models that are hardest to serve**. Nothing here measures that. It is the single
most useful missing number in the chapter.

The capacity analysis assumes every drop does the same harm, and that is not true. A dropped token
skips one layer's feed-forward block but keeps its *residual stream* (the running copy of the
token's vector that flows past each layer). So the damage depends on how much that layer matters
for that token. And the tokens that crowd a busy expert are exactly the ones the router assigned
with most confidence. **Drops land on the tokens the routing was most sure about.** That is the
worst possible match, and it makes the equal-damage model in {{sec:9-practical-example}} too
hopeful. A capacity policy that dropped the least confident assignments first would be strictly
better. It needs only a sort.

There is a deeper question this chapter steps around. Everything here treats the expert count as
a setting to tune, and routing as a way of using it. The more interesting version is
*conditional computation in general*: any design where the model decides how much work to do per
input. Depth-adaptive models, early exit and cascades all trade the same currencies — arithmetic,
bytes and latency. All of them face the same problem of requests turning dense. The MoE version
is the one with evidence from production. The analysis in this chapter carries over to the
others; you just swap in a different coverage term.

Finally, the break-even assumes that training money and serving money can be swapped freely. In
most organisations they cannot. Training is a capital cost, decided once, by a research team.
Serving is an operating cost, decided all the time, by a different team. **A break-even that is
correct overall can be irrelevant to both teams.** That is the honest reason sparse models get
built more often than the arithmetic supports. It is a problem of who decides, not a technical
one.

## 16. Connection to Previous Chapters

{{eq:sparsity-erodes-with-batch-size}} from {{ch:inf-parallelism}} is the coverage term that
takes 32× sparsity down to 1.0× by 512 tokens. This chapter puts a price on that erosion.

{{eq:training-economics-are-not-serving-economics}} from the same chapter is the statement in
words. **2.02 × 10¹² tokens** is the same statement as a number.

{{eq:decode-is-bandwidth-bound}} from {{ch:inf-cpu-gpu}} is why 85.7× the bytes matters more
than 3.0× the FLOPs.

{{eq:the-training-optimum-is-not-the-deployment-optimum}} from {{ch:res-scaling}} reached this
conclusion through model size. This chapter reaches it through sparsity. Two mechanisms, one
answer.

## 17. Exercises

1. Redo the matched-quality comparison for $\rho = 0.2$ and $\rho = 0.5$. How far does the
   break-even move?

2. Derive the expected expert coverage. Find the sequence length at which it passes 95% for your
   own $E$ and $k$.

3. Compute the drop and idle fractions for your measured load across capacity factors 1.0 to
   3.0. Where is your operating point?

4. Sweep an auxiliary balance weight and find the best point in the middle. How wide is the flat
   region around it?

5. Build the confidence-ordered drop policy from {{sec:15-advanced-concepts}}. Measure the
   quality difference against dropping evenly at the same capacity.

6. Compute the break-even after storing the experts in 4 bits. Does the architecture decision
   flip?

## 18. Interview Questions

1. Our MoE has 500 billion parameters and the FLOPs of a 20-billion model. What does it cost to
   serve?

2. Why compare against a dense model at the same loss rather than the same FLOPs?

3. At what traffic volume does this sparse model stop being the cheaper system?

4. Our expert load is beautifully balanced. Is that good?

5. What is a dropped token, and how would you know one had been dropped?

6. We're at batch 1. How sparse is the model really?

## 19. Research Questions

1. How does the sparse-parameter credit $\rho$ change with the variety of the corpus, measured
   directly?

2. Do capacity policies that drop by confidence clearly beat even dropping at equal capacity?

3. How does routing entropy relate to quality on real tasks, across balance-loss settings?

4. Can expert-preference batching and load balance be optimised together, or is the trade
   built in?

## 20. Chapter Summary

A mixture of experts separates parameter count from arithmetic. That separation is real, but in
only one currency.

Compare it with the dense model that matches its **loss**, not its FLOPs. Then a 128-expert
$k=4$ design trains **3.2× cheaper**. That is the genuine result, and it is a training result.

Serving goes the other way. The decode step from {{ch:inf-cpu-gpu}} reads weights, and sparse
bytes cost what dense bytes cost
({{eq:sparsity-moves-the-bottleneck-from-flops-to-memory}}). The numbers: **1103.8 GB** against
**12.9**, **14** accelerators against **1**, **21,755** tokens per second against **76,834**,
and **5.10×** the cost per served token. So the architecture does not make the system cheaper.
**It moves the cost from training to serving**, with a break-even at **2.02 × 10¹² tokens
served** ({{eq:sparsity-trades-training-cost-for-serving-cost}}). That is a traffic forecast,
not an opinion about architecture.

Routing brings the second trade. A gate that specialises is a gate that concentrates, so balance
and specialisation are one quantity read two ways. A skew of 0.60 puts **5.67×** the average load
on the busiest expert. At capacity factor 1.0 that drops **25.75%** of tokens and leaves
**25.75%** of slots idle. Paying double removes less than two thirds of the drops
({{eq:capacity-factor-trades-dropped-tokens-for-wasted-compute}}). The balance loss that fixes
this has its best point in the middle: **+0.0597** with none, **+0.0456** with too much
({{eq:balance-and-quality-are-opposed}}). And only the first failure makes a noise.

And the sparsity itself mostly vanishes before anyone is billed: **32× per token, 1.0× per
512-token request**.

The thread through the whole chapter is this: every headline number for this architecture is
measured where it looks best. FLOPs rather than bytes. Training rather than serving. Per token
rather than per request. Balance rather than specialisation. None of those measurements is
wrong. But each one is taken on the good side of a trade, and the other side is paid by someone
else in the organisation.

Carry this forward: **match on quality, then count bytes**, and **measure specialisation, not
just balance**.

## 21. Further Reading

- {{cite:shazeer2017moe}} — the sparsely-gated layer, and the load-balancing problem it creates.
- {{cite:fedus2021switch}} — routing simplified to $k = 1$, with the capacity factor made
  explicit.
- {{cite:pope2022inference}} — the serving-side arithmetic that decides whether any of this is
  affordable.
- {{cite:shoeybi2019megatron}} — the parallelism machinery a model of this size needs before it
  can serve a single request.
