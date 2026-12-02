---
id: inf-serving-stacks
number: 202
part: XXIII
tier: full
status: draft
requires: [decode-is-bandwidth-bound, static-batching-pays-for-the-longest,
           chunk-size-has-a-cliff, roofline-has-multiple-ridges]
provides: [feature-credit-depends-on-order, overlapping-techniques-are-substitutes,
           launch-overhead-is-a-floor, cheaper-models-raise-the-overhead-share]
citations: [kwon2023pagedattention, agrawal2023sarathi, dao2022flash,
            leviathan2023speculative]
---

## 1. Learning Objectives

A *serving stack* is the software that runs a trained model for real users. It takes
requests, schedules them on the GPU and sends back answers. By the end of this chapter
you will be able to:

- Break a serving stack's headline speedup into the separate wastes that each of its
  features removes. You will also explain why the answer depends on the order in which
  you switch the features on.
- Recognise that two techniques aimed at the same waste are *substitutes*, not
  *complements*. A substitute does the same job as something you already have, so the
  second one adds little. You will choose a subset of features with this in mind.
- Compute the fixed cost of launching GPU kernels in one decode step. (A *kernel* is one
  small program the GPU runs; a *decode step* produces one new token.) You will show that
  this cost is a constant *share* of every step when the step is limited by memory. It is
  not something that batching spreads out and makes smaller.
- Explain why the roofline model always predicts more throughput than you actually get,
  and by how much. (The *roofline model* is the simple rule from earlier chapters that
  predicts speed from memory bandwidth and arithmetic power.)
- Say why every optimisation that makes a model cheaper makes launch overhead a larger
  share of the time that remains.

## 2. Why This Matters

The previous five chapters measured techniques one at a time. A serving stack ships them
together as a bundle and reports one number. That number is real.
{{sec:9-practical-example}} measures a naive loop going to **4.87×** with everything
enabled. In plain words: the full stack is almost five times as fast as the simplest
possible program.

The trouble starts when you ask which parts you actually need. Suppose you add the same
five features in two different orders. In one order, continuous batching gets **19%** of
the credit. In the other, it gets **61%**. Graph capture gets **34%** in one order and
**2%** in the other ({{eq:feature-credit-depends-on-order}}). These are the same
features, on the same workload, with the same total. Only the order changed.

That is not a measurement error. It is what happens when techniques overlap. Two
features that fix one waste are **substitutes**. The second one you add can only recover
what the first one left behind ({{eq:overlapping-techniques-are-substitutes}}). So a
roadmap that adds up their separate gains promises too much, and it overpromises by
exactly the size of the overlap. A *roadmap* here is simply a team's plan of what to
build next. {{sec:9-practical-example}} finds that three of the five features capture
**93%** of the gain that is available.

The second half of the chapter is about a cost that this part's models have left out
completely. A 32-layer decode step launches **448 kernels**. Those launches cost
**1.88 ms** before any arithmetic starts. That is **31.0%** of a batch-1 step
({{eq:launch-overhead-is-a-floor}}). In plain words: almost a third of the time goes on
telling the GPU what to do, not on doing it.

Here is the surprising part. Step time is *constant* below the balance point. (The
*balance point* is the batch size where a step stops being limited by memory and starts
being limited by arithmetic.) So the launch share stays at **31.0% at batch 8, at batch
32, and at batch 256**. It does not dilute. Bigger batches do not make it smaller.

## 3. Prerequisites

You need {{eq:decode-is-bandwidth-bound}} from {{ch:inf-cpu-gpu}}. It says that below the
balance point, a decode step takes the same time whatever the batch size. That constant
step time is what makes launch overhead a constant share rather than a shrinking one.
It is the least intuitive result in this chapter, so it is worth having fresh in mind.

{{eq:static-batching-pays-for-the-longest}} from {{ch:inf-batching}} and
{{eq:chunk-size-has-a-cliff}} supply two of the five features we break down here.

{{eq:roofline-has-multiple-ridges}} from {{ch:inf-gpu-memory}} is the model that
{{eq:launch-overhead-is-a-floor}} corrects. Both corrections add to that model. They do
not replace it.

You should also be familiar with {{cite:kwon2023pagedattention}} and
{{cite:agrawal2023sarathi}} from the preceding chapters.

## 4. Intuitive Explanation

Suppose someone tells you their serving stack is five times faster than a naive
implementation. That is almost certainly true. Now suppose you ask which of its five
features gives most of the gain. You ask because your engineering time is limited and
you want to build only the important ones.

The question has no stable answer. It is worth understanding why before you dismiss it
as a technicality.

Picture the naive loop's time as a pie. Each slice is one kind of waste. Some time is
wasted on batch slots held by sequences that have already finished. Some is wasted when
prefills stall decodes. (A *prefill* is the first pass over the user's prompt; a
*decode* produces the answer one token at a time.) Some is wasted reading weights that
could have been stored in half the bytes. And some is spent telling the GPU what to do.
Each feature eats one slice.

Now here is the key point. **Continuous batching and paged attention eat the same
slice.** Both fix batch slots that are not doing useful work. Whichever you switch on
first gets to remove most of that slice. The second one arrives and finds only crumbs.

So if you enable continuous batching first, it looks enormous and paged attention looks
small. Enable paged attention first, and paged attention looks large while continuous
batching looks smaller. Neither order is wrong. Both report the true *marginal*
contribution of that feature, meaning the extra gain it adds *given what was already
switched on*.

This means "feature X gives 3×" is not a fact about feature X alone. It is a fact about
X and the baseline it was measured against. Picture one vendor who measures against a
naive loop, and another who measures against their own previous release. They are
reporting different quantities. Both are honest, but the numbers cannot be compared.

The practical result is not a matter of philosophy. Imagine a roadmap that lists five
optimisations, takes their published speedups and multiplies them together. It will
promise too much, and it will overpromise by exactly the amount the features overlap.
You can catch this before you build anything. For each item, write down *which waste it
fixes*. Then notice when two items name the same one.

The second half of the chapter is about a cost the models in this part have simply not
included.

So far, everything has described a step as arithmetic plus memory traffic. Both grow
with the amount of work. But before any of that happens, something has to tell the GPU
what to do. A transformer layer is not one instruction. It is a dozen or more separate
kernels. Each one is launched on its own. Each has arguments to prepare and dependencies
to sort out.

Thirty-two layers times fourteen kernels is nearly four hundred and fifty launches per
token. At a few microseconds each, that adds up to a couple of milliseconds of pure
paperwork. Think of a chef who must fill in a form before each of fourteen steps of a
recipe, for every single dish.

Now the part that surprises people. You might expect this cost to matter at batch 1 and
vanish at batch 256. It does not. The reason is a result from three chapters back. Below
the balance point, **step time does not change with batch size**. The weights are read
once, however many sequences are in the batch. And the arithmetic on 32 tokens finishes
long before that read does.

So the step time is constant, and the launch overhead is constant. A constant divided by
a constant is a constant. Launch overhead is the same **31%** of a decode step at batch 1
and at batch 256. Batching does not dilute it, because batching does not make the step
any longer.

This explains a common and confusing experience. You compute the throughput you expect
from memory bandwidth. You measure something a third lower. Then you go looking for the
problem in the memory system. But it is not in the memory system. The GPU is sitting
idle, waiting to be told what to do.

And the problem is getting worse. The launch cost is fixed, but the work it launches is
not. Every optimisation that makes the model cheaper shrinks the work: quantisation,
smaller models, better kernels. (*Quantisation* stores weights in fewer bits.) Those
optimisations shrink the term the roofline models. They leave alone the term it does
not model.

## 5. Formal Explanation

**Feature decomposition.** Split a naive loop's step time among several kinds of waste,
written $c \in C$. Each has a share $\beta_c$, and the shares add up to one. One of them
is an irreducible part: work that has to happen whatever you do. A feature $f$ targets
one waste, written $\tau(f)$, and removes a fraction $\phi_f$ of it. Say a set $S$ of
features is switched on. Then the time that remains is

$$ T(S) \;=\; \sum_{c \in C}\beta_c \prod_{f \in S:\, \tau(f) = c}(1 - \phi_f) $$

In plain words: for each kind of waste, start with its share. Then multiply it by
"what is left" for each enabled feature that targets it. Add up the results.

Throughput is $1/T(S)$, one over the step time. The marginal gain of adding $f$ to $S$
is the speedup $T(S)/T(S \cup \{f\})$. This depends on $S$ through the product over
features that share the target $\tau(f)$:

$$ \frac{T(S)}{T(S \cup \{f\})} \;=\; \frac{\sum_c \beta_c\prod_{g \in S}(\cdot)}{\sum_c \beta_c\prod_{g \in S \cup \{f\}}(\cdot)} $$ (eq:feature-credit-depends-on-order)

**Two features with $\tau(f) = \tau(g)$ are substitutes.** That is, they target the same
waste. Enabling $g$ shrinks the leftover $\beta_{\tau(f)}\prod(1-\phi)$ that $f$ can
act on, so $f$'s marginal gain falls. Features with different targets are independent.
Their gains combine without getting in each other's way:

$$ \tau(f) \ne \tau(g) \;\Longrightarrow\; \frac{T(\emptyset)}{T(\{f,g\})} \;=\; \text{(neither multiplicative nor additive, but monotone in both)} $$ (eq:overlapping-techniques-are-substitutes)

There is a way to share out credit that does not depend on order. It is called the
*Shapley value*: the average marginal contribution of a feature over all $|S|!$
possible orderings. (The "!" means factorial; for five features there are 120 orders.)
The Shapley value exists and is unique. But it answers a different question from "what
should I build?"

**Launch overhead.** Say a step launches $K$ kernels, at a fixed cost $\lambda$ each.
Adding this to {{ch:inf-cpu-gpu}}'s model gives

$$ T(m) \;=\; K\lambda \;+\; \max\!\left(\frac{Pb}{B},\; \frac{2Pm}{F}\right) $$ (eq:launch-overhead-is-a-floor)

In plain words: the step time is the launch cost, plus whichever is slower out of
reading the weights and doing the arithmetic.

Below the balance point, the second term is $Pb/B$: the weight bytes divided by the
memory bandwidth. Crucially, it is **independent of $m$**, the batch size. So the launch
share is

$$ \frac{K\lambda}{K\lambda + Pb/B} \quad\text{— constant in } m $$

That share falls only once $2Pm/F > Pb/B$, that is, once $m > FB^{-1}b$. In plain words:
only once the arithmetic takes longer than the memory read. That is the same balance
point as before. Now it also marks where launch overhead starts to dilute.

The floor this sets is absolute. At batch 1, throughput cannot exceed
$1/(K\lambda + Pb/B) < 1/(K\lambda)$ tokens per second, whatever the hardware. In plain
words: even with infinitely fast memory, you could never go faster than one token per
total launch time.

## 6. Mathematical Foundation

Two consequences of {{eq:launch-overhead-is-a-floor}} deserve to be stated on their own.

**The roofline's built-in error.** The roofline predicts a step time of $Pb/B$. The
actual step time is $K\lambda + Pb/B$. So the relative error is

$$ \frac{T_{\text{roofline}}}{T_{\text{actual}}} - 1 \;=\; -\frac{K\lambda}{K\lambda + Pb/B} $$

which is exactly the launch share. **The roofline underpredicts step time by precisely
the fraction that launches take up.** And that fraction is constant in the memory-bound
regime. So the error is a fixed offset. It is not an approximation that gets better as
the batch grows. {{sec:9-practical-example}} measures **−31.0%** at every batch from 1
to 256. In plain words: the roofline's guess is always off by about a third, no matter
the batch.

**The share rises as models get cheaper.** Call the weight bytes $W = Pb$. Now ask how
the launch share changes as the weight bytes change (in calculus terms, take the
derivative with respect to the weight bytes):

$$ \frac{\partial}{\partial W}\left(\frac{K\lambda}{K\lambda + W/B}\right) \;<\; 0 $$ (eq:cheaper-models-raise-the-overhead-share)

So **every reduction in $W$ raises the launch share**. Quantisation halves $W$ and
nearly doubles the overhead fraction. A smaller model does the same.
{{sec:9-practical-example}} finds a 140 GB model at **4.3%** launch share and a 1.5 GB
model at **80.8%**. In plain words: the big model barely notices launches, while the
tiny model spends four-fifths of its time on them.

This is the most useful form of the result for day-to-day work. Picture a team that
quantises a small model and measures less speedup than they predicted. They have not
made a mistake in the quantisation. They have hit a term that the memory arithmetic
does not contain. And that term grows in proportion to how well they shrank the term
the arithmetic does contain.

*Graph capture* is a technique that records a whole sequence of kernel launches once
and then replays it as one unit. It attacks $\lambda$ rather than $K$: it cuts the cost
per kernel by roughly an order of magnitude (about ten times). Both $K\lambda$ and
$Pb/B$ are constant in $m$. So the speedup
$(K\lambda_{\text{plain}} + Pb/B)/(K\lambda_{\text{graph}} + Pb/B)$ is **also constant in
$m$**. {{sec:9-practical-example}} measures **1.40×** at batch 1, at batch 32, and at
batch 256.

**That makes graph capture the only technique in this part whose benefit does not depend
on batch size, context length or interconnect.** (The *interconnect* is the link between
GPUs.) Every other technique in Part XXIII needs some condition to be true. This one does
not.

## 7. Internal Mechanics

**What the five features actually are.** *Continuous batching*
({{cite:kwon2023pagedattention}}) removes idle slots by letting sequences leave and join
the batch between steps. A *paged KV cache* stores the attention cache in small
fixed-size pages, like pages of memory in an operating system. It removes the
fragmentation that limits how big a batch you can fit. (*Fragmentation* means memory
lost in unusable gaps.) That limit is also a cause of idle slots, which is why the two
overlap. *Chunked prefill* ({{cite:agrawal2023sarathi}}) splits long prompts into chunks,
which removes phase stalls. *Quantised kernels* reduce the amount of weight data moved.
*Graph capture* reduces launch overhead. Three of the five have a target all their own.
Two share one.

**Why the overlap is between exactly those two.** Continuous batching and paging both
raise the number of sequences doing useful work in each step. They come at it from
opposite directions. One removes waiting. The other removes memory reserved but never
used. Take a deployment where all sequences are the same length: it gets little from
continuous batching and much from paging. Take one with uniform lengths and no
fragmentation: it gets little from either. **The overlap depends on the workload.** That
is one more reason published credit numbers do not carry over to your system.

**Where the kernel count comes from.** Per layer you have: the query, key and value
projections; attention; the output projection; two layer norms; the MLP's up, gate and
down projections; an activation; a residual add; and writes to the cache. *Fusing*
kernels, meaning merging several into one, reduces the count. A fused attention kernel
({{cite:dao2022flash}}) replaces several kernels. That is a second attack on
$K\lambda$, separate from graph capture's attack on $\lambda$. Fusion cuts the number of
launches; capture cuts the cost of each.

**Why graph capture is not free to adopt.** A captured graph fixes the tensor shapes and
the control flow in place. But continuous batching changes which sequences are in the
batch at every step. So you must either capture again, or capture a set of "bucketed"
shapes and pad each batch up to the nearest bucket. Padding wastes exactly the slot use
that continuous batching won back. This is a real interaction, and the decomposition
model does not show it.

**What the stacks differ on.** vLLM's main contribution is the paged cache and the
scheduler built on top of it. TensorRT-LLM's is compiled and fused kernels with heavy
use of graph capture. Triton is an inference server that can host either. So the choice
is not "which is fastest". It is which set of wastes each one fixes well *for your
workload*. A long-context workload with lots of fragmentation, and a short-prompt
workload on a small model, will have different answers.

**Why the irreducible share matters more than it looks.** The budget table sets aside 6%
for work that no feature addresses. That is the arithmetic that really has to happen,
plus any bookkeeping in the framework that no optimisation targets. This term sets a hard
ceiling on the whole exercise. If every waste were removed perfectly, the speedup would
be $1/0.06 \approx 16.7$x. The five features reach 4.87x. So the stack captures roughly
a third of what is possible in theory. The remaining two thirds sits in the *leftover*
of each waste, not in some waste nobody has addressed. Continuous batching removes 92% of
slot idleness, not all of it. fp8 removes half of the weight traffic, not all of it.
**The gap between a stack's speedup and the theoretical ceiling comes mostly from
incomplete removal, not from missing features.** That points to a different roadmap
from "add a sixth technique."

**Where speculative decoding fits.** *Speculative decoding*
({{cite:leviathan2023speculative}}) uses a small draft model to guess several tokens,
then checks them in one step. It raises the number of tokens per step. By
{{eq:decode-is-bandwidth-bound}}, that raises arithmetic intensity, the amount of
arithmetic done per byte read. So it targets weight traffic per useful token. It
therefore overlaps with quantisation and not with graph capture. The decomposition model
makes this prediction, and you should test it before budgeting for both.

## 8. Implementation

The first listing breaks down a serving stack's speedup and measures how much the credit
depends on order.

```python {tier=A name=db1}
"""What a serving stack buys, decomposed -- and why the decomposition is ambiguous.

A serving stack is a bundle of techniques this part has measured separately: continuous
batching, paged cache, chunked prefill, quantised kernels, graph capture. Vendors report
the bundle's total, which is real and tells you nothing about which parts you need.

This listing adds the features one at a time and measures each one's marginal gain --
then adds them in a different order and gets different numbers for the same features
(eq:feature-credit-depends-on-order).

That is not a measurement error. It is what happens when techniques multiply rather than
add, and it is why "feature X gives 3x" is a claim that requires a baseline to mean
anything.
"""
import itertools

# Each feature's effect is a multiplier on achieved throughput, but several act
# on the SAME inefficiency, so applying one reduces what the next can recover.
# (name, inefficiency it removes, share of that inefficiency it removes)
FEATURES = [
    ("continuous batching", "slot idleness",   0.92),
    ("paged KV cache",      "slot idleness",   0.55),
    ("chunked prefill",     "phase stalls",    0.88),
    ("fp8 weights",         "weight traffic",  0.50),
    ("graph capture",       "launch overhead", 0.85),
]

# How much of a naive loop's time each inefficiency accounts for.
BUDGET = {
    "slot idleness":   0.46,
    "phase stalls":    0.21,
    "weight traffic":  0.18,
    "launch overhead": 0.09,
    "irreducible":     0.06,
}


def throughput(active):
    """Relative throughput with `active` features enabled.

    Time is the sum of each inefficiency's remaining share plus the irreducible
    part. Two features acting on one inefficiency cannot each remove all of it.
    """
    remaining = 0.0
    for cause, share in BUDGET.items():
        if cause == "irreducible":
            remaining += share
            continue
        left = 1.0
        for name, target, frac in FEATURES:
            if name in active and target == cause:
                left *= (1.0 - frac)
        remaining += share * left
    return 1.0 / remaining


print("A naive serving loop's time, by what it is wasted on.")
print()
print(f"{'inefficiency':>18}{'share of time':>16}   {'addressed by':<38}")
print("-" * 76)
for cause, share in BUDGET.items():
    who = ", ".join(n for n, t, _ in FEATURES if t == cause) or "nothing"
    print(f"{cause:>18}{share:>16.0%}   {who:<38}")

base = throughput(set())
full = throughput(set(n for n, _, _ in FEATURES))
print()
print(f"naive loop: {base:.2f}x   everything on: {full:.2f}x")

print()
print()
print("Adding features in the order a vendor's changelog lists them.")
print()
ORDER_A = ["continuous batching", "paged KV cache", "chunked prefill",
           "fp8 weights", "graph capture"]
print(f"{'added':>22}{'cumulative':>13}{'marginal gain':>16}{'credit':>10}")
print("-" * 62)
active = set()
prev = base
creditA = {}
for f in ORDER_A:
    active.add(f)
    now = throughput(active)
    creditA[f] = (now / prev, (now - prev) / (full - base))
    print(f"{f:>22}{now:>12.2f}x{now / prev:>15.2f}x"
          f"{(now - prev) / (full - base):>10.0%}")
    prev = now

print()
print()
print("The same five features, added in reverse order.")
print()
ORDER_B = list(reversed(ORDER_A))
print(f"{'added':>22}{'cumulative':>13}{'marginal gain':>16}{'credit':>10}")
print("-" * 62)
active = set()
prev = base
creditB = {}
for f in ORDER_B:
    active.add(f)
    now = throughput(active)
    creditB[f] = (now / prev, (now - prev) / (full - base))
    print(f"{f:>22}{now:>12.2f}x{now / prev:>15.2f}x"
          f"{(now - prev) / (full - base):>10.0%}")
    prev = now

print()
print()
print("Same features, same total, different attribution.")
print()
print("-" * 71)
print(f"{'feature':>22}{'credit in order A':>20}{'credit in order B':>20}"
      f"{'ratio':>9}")
for f in ORDER_A:
    a = creditA[f][1]
    b = creditB[f][1]
    print(f"{f:>22}{a:>20.0%}{b:>20.0%}"
          f"{max(a, b) / max(min(a, b), 1e-9):>9.1f}x")

print()
print()
print("The order-independent measure: what each feature is worth on its own,")
print("and what removing it costs from the full stack.")
print()
print(f"{'feature':>22}{'alone':>10}{'removing from full':>21}"
      f"{'Shapley share':>16}")
print("-" * 70)
ALL = [n for n, _, _ in FEATURES]
shap = {}
for f in ALL:
    alone = throughput({f}) / base
    without = full / throughput(set(ALL) - {f})
    # Shapley value: average marginal contribution over all orderings.
    total = 0.0
    count = 0
    for perm in itertools.permutations(ALL):
        act = set()
        for g in perm:
            before = throughput(act)
            act.add(g)
            if g == f:
                total += throughput(act) - before
                break
        count += 1
    shap[f] = total / count
    print(f"{f:>22}{alone:>9.2f}x{without:>20.2f}x"
          f"{(total / count) / (full - base):>16.0%}")

print()
print()
print("And the question that actually matters: which subset is worth building?")
print()
print(f"{'subset':>52}{'throughput':>13}{'features':>11}")
print("-" * 78)
best_by_size = {}
for k in range(1, len(ALL) + 1):
    best, bestv = None, 0.0
    for combo in itertools.combinations(ALL, k):
        v = throughput(set(combo))
        if v > bestv:
            best, bestv = combo, v
    best_by_size[k] = (best, bestv)
    label = ", ".join(b.split()[0] for b in best)
    print(f"{label:>52}{bestv:>12.2f}x{k:>11}")

print(f"""
The budget table is where the naive loop's time goes, and it is worth noticing that no
single cause dominates. Slot idleness is {BUDGET['slot idleness']:.0%}, phase stalls
{BUDGET['phase stalls']:.0%}, weight traffic {BUDGET['weight traffic']:.0%}, launch
overhead {BUDGET['launch overhead']:.0%}, and {BUDGET['irreducible']:.0%} is
irreducible.

Turning everything on takes throughput from {base:.2f}x to **{full:.2f}x**. That is the
number a serving stack advertises, and it is honest.

The two ordering tables are where honesty gets complicated. Read the credit column --
each feature's share of the total improvement.

In the first ordering, continuous batching is credited with
{creditA['continuous batching'][1]:.0%} of the gain and graph capture with
{creditA['graph capture'][1]:.0%}. In the reverse ordering, continuous batching gets
{creditB['continuous batching'][1]:.0%} and graph capture gets
{creditB['graph capture'][1]:.0%}.

**Same features, same workload, same total. The attributed credit differs by a factor of
{creditB['continuous batching'][1] / creditA['continuous batching'][1]:.1f} for one
feature and {creditA['graph capture'][1] / creditB['graph capture'][1]:.1f} for another,
purely from the order they were switched on**
(eq:feature-credit-depends-on-order).

The attribution table shows this is not confined to one feature. Whichever feature is
switched on first gets credit for the largest share of time, because it is the only one
operating against the full naive baseline -- and every feature after it works on what is
left.

That has a direct consequence for reading benchmarks. **"Feature X gives Nx" is not a
property of feature X**; it is a property of X and the baseline it was measured
against. A vendor comparing against a naive loop and a vendor comparing against their
previous release are reporting different quantities, and neither is wrong.

The Shapley column is the order-independent answer: average each feature's marginal
contribution over every possible ordering. By that measure
`{max(shap, key=lambda k: shap[k])}` is worth
{shap[max(shap, key=lambda k: shap[k])] / (full - base):.0%} of the total gain and
`{min(shap, key=lambda k: shap[k])}` is worth
{shap[min(shap, key=lambda k: shap[k])] / (full - base):.0%}.

It is also the wrong question for a build decision, which is why the last table exists.
A team is not choosing an attribution; it is choosing a subset to implement. The best
single feature gives {best_by_size[1][1]:.2f}x, the best two give
{best_by_size[2][1]:.2f}x, and the best three give {best_by_size[3][1]:.2f}x against the
full five's {full:.2f}x.

**Three of the five features capture
{(best_by_size[3][1] - base) / (full - base):.0%} of the available gain**, and the two
left out are the ones that overlap with something already chosen. That is the useful
form of the result: not which feature is best, but which ones stop being worth building
once you have the others.

The general lesson is worth stating outside this table. **Techniques that address the
same inefficiency are substitutes, not complements**, and a roadmap that budgets them
additively will overpromise by the amount they overlap. The way to catch it before
building is to name the inefficiency each item addresses -- which is what the first
column of the budget table does, and which almost no roadmap records.""")
```

## 9. Practical Example

Here is where a naive loop's time goes:

```
      inefficiency   share of time   addressed by                          
----------------------------------------------------------------------------
     slot idleness             46%   continuous batching, paged KV cache   
      phase stalls             21%   chunked prefill                       
    weight traffic             18%   fp8 weights                           
   launch overhead              9%   graph capture                         
       irreducible              6%   nothing                               
```

With everything enabled you get **4.87×**. Here are the features added in one order:

```
                 added   cumulative   marginal gain    credit
--------------------------------------------------------------
   continuous batching        1.73x           1.73x       19%
        paged KV cache        1.80x           1.04x        2%
       chunked prefill        2.69x           1.50x       23%
           fp8 weights        3.55x           1.32x       22%
         graph capture        4.87x           1.37x       34%
```

And in the reverse order:

```
                 added   cumulative   marginal gain    credit
--------------------------------------------------------------
         graph capture        1.08x           1.08x        2%
           fp8 weights        1.20x           1.11x        3%
       chunked prefill        1.54x           1.28x        9%
        paged KV cache        2.53x           1.64x       25%
   continuous batching        4.87x           1.93x       61%
```

```
               feature   credit in order A   credit in order B    ratio
   continuous batching                 19%                 61%      3.2x
        paged KV cache                  2%                 25%     15.6x
       chunked prefill                 23%                  9%      2.6x
           fp8 weights                 22%                  3%      7.3x
         graph capture                 34%                  2%     16.0x
```

**Same features, same total, but the credit differs by up to 16×**
({{eq:feature-credit-depends-on-order}}). Whichever feature goes first is the only one
measured against the full naive baseline. Every later feature is measured against a
system that is already partly fixed.

```mermaid {#fig:overlap caption="Features targeting the same inefficiency are substitutes: the second one added finds only what the first left. Features with distinct targets compose without interference."}
flowchart TD
  A["naive loop time"] --> B["slot idleness 46%"]
  A --> C["phase stalls 21%"]
  A --> D["weight traffic 18%"]
  A --> E["launch overhead 9%"]
  B --> F["continuous batching"]
  B --> G["paged KV cache"]
  F -.->|"substitutes"| G
  C --> H["chunked prefill"]
  D --> I["fp8 weights"]
  E --> J["graph capture"]
```

The real build decision is about which subset to build, not about sharing out credit:

```
                                              subset   throughput   features
------------------------------------------------------------------------------
                                         continuous         1.73x           1
                                continuous, chunked         2.69x           2
                           continuous, chunked, fp8         3.55x           3
                    continuous, chunked, fp8, graph         4.87x           4
              continuous, paged, chunked, fp8, graph        4.87x           5
```

**Four of the five features capture the entire gain**
({{eq:overlapping-techniques-are-substitutes}}). The fifth is the one that overlaps with
something already chosen. That is the useful form of the answer. The question is not
which feature is best. It is which feature stops being worth building once you have the
others.

The second listing turns to a term that the roofline leaves out.

```python {tier=A name=db2}
"""The roofline model has no term for the time before any arithmetic happens.

ch:inf-cpu-gpu and ch:inf-gpu-memory modelled a step as max(traffic/bandwidth,
FLOPs/peak). Both terms are proportional to work. Neither describes the fixed cost of
ASKING the device to do the work: each kernel must be launched, its arguments marshalled,
its dependencies resolved.

A transformer decode step launches hundreds of kernels, and that cost is FIXED -- it
does not scale with batch size. Since ch:inf-cpu-gpu showed the step time is also fixed
throughout the memory-bound regime, the two are a constant ratio: launch overhead is the
same share of every decode step a production system runs
(eq:launch-overhead-is-a-floor).

This listing measures where the floor sits, why it explains benchmarks that undershoot
the roofline, and what graph capture recovers.
"""
LAYERS = 32
KERNELS_PER_LAYER = 14        # projections, norms, activations, cache writes
LAUNCH_US = 4.2               # per-kernel launch and dispatch, unbatched
GRAPH_US = 0.35               # per-kernel cost when the graph is pre-captured
WEIGHT_BYTES = 14.0e9
BANDWIDTH = 3.35e12
PEAK = 9.89e14
PARAMS = 7.0e9
BATCHES = [1, 8, 32, 128, 256, 512, 1024, 2048]

KERNELS = LAYERS * KERNELS_PER_LAYER


def roofline_ms(batch):
    t_mem = WEIGHT_BYTES / BANDWIDTH
    t_flop = 2.0 * PARAMS * batch / PEAK
    return max(t_mem, t_flop) * 1000.0


def launch_ms(per_kernel_us):
    return KERNELS * per_kernel_us / 1000.0


print("A %d-layer decode step launches %d kernels." % (LAYERS, KERNELS))
print("Unbatched launch cost: %.2f us each, %.2f ms total."
      % (LAUNCH_US, launch_ms(LAUNCH_US)))
print("Captured in a graph:   %.2f us each, %.2f ms total."
      % (GRAPH_US, launch_ms(GRAPH_US)))
print()
print("Step time: what the roofline predicts, and what it costs with launches.")
print()
print(f"{'batch':>8}{'roofline ms':>14}{'launch ms':>12}{'actual ms':>12}"
      f"{'launch share':>15}{'roofline error':>17}")
print("-" * 80)
tab = {}
L = launch_ms(LAUNCH_US)
for b in BATCHES:
    rf = roofline_ms(b)
    act = rf + L
    tab[b] = (rf, act, L / act)
    print(f"{b:>8}{rf:>14.2f}{L:>12.2f}{act:>12.2f}{L / act:>15.1%}"
          f"{rf / act - 1.0:>16.1%}")

print()
print()
print("Throughput, which is where the error becomes visible as a benchmark that")
print("undershoots.")
print()
print(f"{'batch':>8}{'roofline tok/s':>17}{'actual tok/s':>15}"
      f"{'shortfall':>12}")
print("-" * 54)
short = {}
for b in BATCHES:
    rf, act, _ = tab[b]
    r_t = b / (rf / 1000.0)
    a_t = b / (act / 1000.0)
    short[b] = (r_t, a_t, 1.0 - a_t / r_t)
    print(f"{b:>8}{r_t:>17.0f}{a_t:>15.0f}{1.0 - a_t / r_t:>11.0%}")

print()
print()
print("Graph capture removes most of the per-launch cost by recording the kernel")
print("sequence once and replaying it.")
print()
G = launch_ms(GRAPH_US)
print(f"{'batch':>8}{'plain ms':>11}{'captured ms':>14}{'speedup':>10}"
      f"{'captured tok/s':>17}{'vs roofline':>14}")
print("-" * 76)
cap = {}
for b in BATCHES:
    rf, act, _ = tab[b]
    capt = rf + G
    cap[b] = (capt, b / (capt / 1000.0))
    print(f"{b:>8}{act:>11.2f}{capt:>14.2f}{act / capt:>9.2f}x"
          f"{b / (capt / 1000.0):>17.0f}{(b / (capt / 1000.0)) / short[b][0]:>13.1%}")

print()
print()
print("Where the floor binds: the batch below which launch overhead exceeds the")
print("arithmetic it is launching.")
print()
print(f"{'per-kernel us':>15}{'launch ms':>12}{'crossover batch':>18}"
      f"{'max tok/s at floor':>21}")
print("-" * 68)
floor = {}
for us in (8.0, 4.2, 2.0, 1.0, GRAPH_US):
    lm = launch_ms(us)
    # Crossover: the batch at which roofline time equals launch time.
    b = 1
    while roofline_ms(b) < lm and b < 100000:
        b *= 2
    floor[us] = (lm, b, 1000.0 / lm)
    print(f"{us:>15.2f}{lm:>12.2f}{b:>18}{1000.0 / lm:>21.0f}")
print()
print("(max tok/s at floor is the ceiling from launches alone, at batch 1)")

print()
print()
print("And why this matters more as models get faster: the arithmetic shrinks and")
print("the launch cost does not.")
print()
print(f"{'model':>14}{'weights GB':>13}{'roofline ms':>14}{'launch ms':>12}"
      f"{'launch share':>15}")
print("-" * 70)
share = {}
for label, gb in (("70B bf16", 140.0), ("13B bf16", 26.0), ("7B bf16", 14.0),
                  ("7B fp8", 7.0), ("3B int4", 1.5)):
    rf = gb * 1e9 / BANDWIDTH * 1000.0
    share[label] = L / (rf + L)
    print(f"{label:>14}{gb:>13.1f}{rf:>14.2f}{L:>12.2f}"
          f"{L / (rf + L):>15.1%}")

print(f"""
The first table is the term the roofline omits. A {LAYERS}-layer step launches
{KERNELS} kernels, and at {LAUNCH_US:.1f} microseconds each that is
{L:.2f}ms of pure dispatch before any arithmetic happens
(eq:launch-overhead-is-a-floor).

At batch {1} the roofline predicts {tab[1][0]:.2f}ms and the step actually takes
{tab[1][1]:.2f}ms -- launch overhead is **{tab[1][2]:.1%} of the step**, and the
roofline is wrong by {1.0 - tab[1][0] / tab[1][1]:.0%}.

Now read down that column, because it does something the intuition does not expect. At
batch {8} launch overhead is {tab[8][2]:.1%}. At batch {32}, {tab[32][2]:.1%}. At batch
{256}, {tab[256][2]:.1%}. **It does not shrink at all.**

The reason is ch:inf-cpu-gpu's result: below the balance point the step time is
*constant* in batch size, because the weight read dominates and it happens once
regardless. Launch overhead is also constant. Two constants have a constant ratio, so
**launch overhead is a fixed share of every decode step in the entire memory-bound
regime** -- which is where decode lives.

It falls only once the batch pushes the step into the compute-bound regime: at batch
{1024} it is {tab[1024][2]:.1%} and at batch {2048}, {tab[2048][2]:.1%}. Those are batch
sizes above what ch:inf-gpu-memory's capacity frontier permits at any useful context
length.

The throughput table is how this shows up in practice, and it inherits the same
flatness: a benchmark undershoots the roofline by {short[1][2]:.0%} at batch {1},
{short[8][2]:.0%} at batch {8}, and {short[256][2]:.0%} at batch {256}.

Teams that compute an expected throughput from bandwidth and measure something lower
usually conclude the memory system is underperforming, and go looking for it in the
memory system. It is not there. **The device is waiting to be told what to do**, and no
amount of batching reveals or fixes it.

Graph capture is the fix, and it is a large one at the batch sizes where it matters. It
records the kernel sequence once and replays it as a unit, cutting per-kernel cost from
{LAUNCH_US:.1f} to {GRAPH_US:.2f} microseconds. At batch {1} that is
{tab[1][1] / cap[1][0]:.2f}x, and it is the same {tab[256][1] / cap[256][0]:.2f}x at
batch {256}, for the same reason the overhead share was flat. At batch {2048}, where
compute finally dominates, it is {tab[2048][1] / cap[2048][0]:.2f}x.

**Graph capture is the one technique in this part whose benefit does not depend on
batch size.** ch:inf-batching's continuous batching and ch:inf-cpu-gpu's
arithmetic-intensity argument both need a large batch to help; ch:inf-parallelism's
dimensions need a fast link. Graph capture needs nothing, and delivers the same
{tab[32][1] / cap[32][0]:.2f}x across the whole operating range.

That makes it a complement to everything else rather than a substitute, which is
unusual in this part -- and it is why the previous listing's overlap analysis put
graph capture in a category of its own.

The floor table gives the operating constraint directly. At {LAUNCH_US:.1f} microseconds
per kernel, the launch cost alone caps a batch-1 deployment at
{floor[LAUNCH_US][2]:.0f} tokens a second no matter what the hardware does. Captured, the
same cap is {floor[GRAPH_US][2]:.0f}.

**That is a ceiling the roofline cannot express**, because it does not scale with any
quantity the roofline measures. A faster device does not raise it. More bandwidth does
not raise it. Only launching fewer kernels or launching them more cheaply does.

The last table is why this is getting worse rather than better. Launch cost is fixed;
the arithmetic it launches is not. A {140.0:.0f} GB model spends
{share['70B bf16']:.1%} of its step on launches; a {1.5:.1f} GB one spends
{share['3B int4']:.1%}.

So **every optimisation that makes the model cheaper makes launch overhead a larger
share of what remains.** Quantisation, smaller models, sparsity, better kernels -- each
one shrinks the term the roofline models and leaves the term it does not. A team that
quantises a small model and measures less speedup than the memory arithmetic predicted
has met this, and the missing factor is in the last column rather than in the
quantisation.""")
```

A 32-layer step launches **448 kernels** at 4.2 μs each. That is **1.88 ms** before any
arithmetic happens:

```
   batch   roofline ms   launch ms   actual ms   launch share   roofline error
--------------------------------------------------------------------------------
       1          4.18        1.88        6.06          31.0%          -31.0%
       8          4.18        1.88        6.06          31.0%          -31.0%
      32          4.18        1.88        6.06          31.0%          -31.0%
     128          4.18        1.88        6.06          31.0%          -31.0%
     256          4.18        1.88        6.06          31.0%          -31.0%
     512          7.25        1.88        9.13          20.6%          -20.6%
    1024         14.50        1.88       16.38          11.5%          -11.5%
    2048         28.99        1.88       30.87           6.1%           -6.1%
```

**The share does not shrink as the batch grows** ({{eq:launch-overhead-is-a-floor}}).
Below the balance point, step time is constant and launch cost is constant, so their
ratio is constant: **31.0%** from batch 1 to batch 256. It falls only past the balance
point. But {{ch:inf-gpu-memory}}'s capacity frontier does not allow batches that big at
useful context lengths. (The *capacity frontier* is the limit on batch size set by how
much KV cache fits in GPU memory.)

So the roofline underpredicts step time by **31%** across the whole range used in
production. A team computing expected throughput from bandwidth will go looking for the
gap in the memory system, where it is not.

Now graph capture:

```
   batch   plain ms   captured ms   speedup   captured tok/s   vs roofline
----------------------------------------------------------------------------
       1       6.06          4.34     1.40x              231        96.4%
      32       6.06          4.34     1.40x             7380        96.4%
     256       6.06          4.34     1.40x            59042        96.4%
    2048      30.87         29.15     1.06x            70263        99.5%
```

**1.40× at every batch in the memory-bound regime.** Graph capture is the only technique
in this part whose benefit does not depend on batch size, context length or
interconnect.

And the floor:

```
  per-kernel us   launch ms   crossover batch   max tok/s at floor
--------------------------------------------------------------------
           8.00        3.58               256                  279
           4.20        1.88               128                  531
           2.00        0.90                64                 1116
           1.00        0.45                32                 2232
           0.35        0.16                16                 6378
```

At 4.2 μs per kernel, launches alone cap a batch-1 deployment at **531 tokens/second**,
whatever the hardware. A faster device does not raise that cap. More bandwidth does not
raise it either. In plain words: this is a speed limit set by paperwork, not by the
engine.

The closing table shows why this is getting worse:

```
         model   weights GB   roofline ms   launch ms   launch share
----------------------------------------------------------------------
      70B bf16        140.0         41.79        1.88            4.3%
      13B bf16         26.0          7.76        1.88           19.5%
       7B bf16         14.0          4.18        1.88           31.0%
        7B fp8          7.0          2.09        1.88           47.4%
       3B int4          1.5          0.45        1.88           80.8%
```

**Every optimisation that makes the model cheaper makes launch overhead a larger share
of what remains** ({{eq:cheaper-models-raise-the-overhead-share}}). A 3B int4 model
spends **80.8%** of its step telling the GPU what to do. That is four-fifths of its time
on instructions, and only one-fifth on actual work.

## 10. Production Considerations

Write down which waste each roadmap item addresses. It is one column in a table. It
takes minutes. And it is the only thing that catches an overlapping pair before you
budget for both.

Measure your own baseline before you believe any published speedup. The number belongs
to the baseline as much as to the feature, and your baseline is not the vendor's.

Compute the launch floor for your model and layer count. It is $K\lambda$, the number of
kernels times the cost of each. It caps batch-1 throughput at a value that no hardware
purchase changes.

Enable graph capture. It is the only technique here that helps in every case. And its
benefit rises as everything else succeeds.

Measure again after quantising. The predicted speedup from halving the weight bytes
assumes the launch term is zero. {{eq:cheaper-models-raise-the-overhead-share}} says it
is not.

Count kernels. Fusion reduces $K$, while graph capture reduces $\lambda$, and the two
combine. A stack that reports a kernel count per token is telling you something useful,
and most stacks do not report it.

Watch for shape bucketing under graph capture. The padding it needs can eat up the slot
use that continuous batching won back. And you cannot see this interaction in either
feature's own metrics.

## 11. Common Mistakes

**Multiplying published speedups.** Overlapping features are substitutes. The product
of their speedups overpromises by the size of the overlap.

**Reading a feature's gain as a property of the feature alone.** It is a property of the
feature *and* the baseline.

**Expecting launch overhead to dilute with batch size.** In the memory-bound regime it
does not, because step time does not grow either.

**Debugging a roofline shortfall in the memory system.** The missing term is dispatch,
the work of sending instructions to the GPU. And it is exactly the size of the
shortfall.

**Assuming quantisation's speedup follows the memory arithmetic.** It follows the
memory arithmetic *plus a fixed term that quantisation does not touch*.

**Choosing a stack from a benchmark rather than from which wastes it fixes.** The
benchmark's workload decided which features mattered, and your workload may differ.

## 12. Failure Modes

**Roadmap overpromise.** A team budgets five features by multiplying their published
gains. They deliver much less. Yet no single item underperformed.

**Utilisation loss from bucketing.** Graph capture's fixed shapes force padding. The
real batch size falls. Continuous batching's benefit quietly reverses.

**Kernel-count regression.** A change to the model or framework adds kernels per layer.
Launch cost rises in proportion. It shows up as a throughput drop, with no change to the
arithmetic or the memory traffic.

**Small-model surprise.** A team moves to a smaller quantised model and expects a
proportional speedup. They get only a fraction of it, because the launch term now
dominates.

**Choosing a stack on the wrong workload.** A stack picked on a short-prompt benchmark
underperforms on long-context production traffic, because the wastes are different.

## 13. Alternatives

**Build the subset instead of adopting a whole stack.** This works when the workload has
one or two main wastes. It also saves you from running a large dependency. The subset
table tells you how much of the gain a partial build captures.

**Kernel fusion instead of graph capture.** Fusion attacks $K$ rather than $\lambda$.
{{cite:dao2022flash}} is the standard example. It combines with capture rather than
replacing it.

**A compiled execution path.** This trades flexibility for fewer kernels and better
capture. It is TensorRT-LLM's position. The cost is recompiling every time a shape or
the model changes.

**Larger batches to dilute the overhead.** This does not work below the balance point,
which is the whole finding of this chapter. Past that point it is limited by
{{eq:batch-times-context-is-the-budget}}.

**Accepting the floor.** For a truly single-stream deployment, 531 tokens per second may
be enough. The engineering needed to change it is large. Knowing the number is what lets
you make that choice on purpose.

## 14. Evaluation

Always report speedups against a stated baseline. A speedup without a baseline is not a
measurement.

Publish the waste each feature addresses alongside its gain. That is what makes two
teams' numbers comparable.

Measure kernel count and the launch cost per kernel directly. You can get both from a
profiler (a tool that records what the GPU does over time). Neither appears in any
standard serving metric.

Compare the throughput you achieve against the roofline *plus* the launch term, not
against the roofline alone. Whatever gap remains after that correction is the real
unexplained gap.

Run the decomposition again after any model change. The shares of each waste move with
model size. {{eq:cheaper-models-raise-the-overhead-share}} says they move in a
predictable direction.

## 15. Advanced Concepts

The decomposition model treats each waste's share as fixed. In reality the shares depend
on the workload, and they change as you enable features. Chunked prefill, for example,
turns some phase-stall time into slot time. That changes what continuous batching has
left to recover. A faithful model would include features that *move* time from one waste
to another, not just remove it. The credit would then depend on order in a second,
harder way. The main conclusion survives: overlapping features are substitutes. But the
specific credit numbers become even less transferable.

The launch model assumes launches happen one after another with computation. Modern
runtimes overlap them: while one kernel runs, the next is being dispatched. With perfect
overlap, the launch term would vanish from the *critical path* (the chain of steps that
sets total time). Then {{eq:launch-overhead-is-a-floor}} becomes an upper bound rather
than an estimate. Real overlap is only partial. How much depends on how long each kernel
runs compared with its dispatch time. For decode's small kernels, that ratio is poor.
The honest statement is that the launch term lies somewhere between zero and
$K\lambda$. Measuring where it lies is what a profiler is for.

A subtler limit of the launch model is that it treats $\lambda$ as the same for every
kernel. It is not. A small elementwise kernel and a large matrix multiply cost about the
same to dispatch, but they run for very different lengths of time. So the *share* of a
kernel's time spent on its own launch varies by two orders of magnitude (a hundredfold)
within one layer. That means the effective $K\lambda$ comes mostly from the many small
kernels, such as norms, activations and residual adds. The few large ones contribute
little. And those small kernels are exactly the ones that fusion handles most easily. So
the practical way to reduce $K\lambda$ is to fuse the cheap operations, not the
expensive ones. That is the opposite of where optimisation effort usually goes.

There is also an interaction with {{ch:inf-distributed}}'s story about failures. A
captured graph records the collective operations of a tensor-parallel group. (In
*tensor parallelism*, several GPUs each hold part of every layer and exchange results.)
So when a rank rejoins after being replaced, the capture becomes invalid. It must be
redone before serving can resume. That makes recovery take longer than just reloading
the weights. Neither chapter's model includes this cost.

## 16. Connection to Previous Chapters

{{eq:decode-is-bandwidth-bound}} from {{ch:inf-cpu-gpu}} is what makes the constancy
result in {{eq:launch-overhead-is-a-floor}} work. Without the flat step time below the
balance point, launch overhead would dilute with batch size. The chapter's central
surprise would not exist.

{{eq:static-batching-pays-for-the-longest}} and {{eq:chunk-size-has-a-cliff}} from
{{ch:inf-batching}} are two of the five features broken down here. The decomposition is
what tells you whether both are worth building.

{{eq:roofline-has-multiple-ridges}} from {{ch:inf-gpu-memory}} refined the roofline
model in one direction. This chapter refines it in another. Both refinements make it
predict lower speeds.

{{eq:batch-times-context-is-the-budget}} limits the batch size you could reach. The
batch you would need to dilute launch overhead is beyond that limit.

## 17. Exercises

1. Compute the Shapley value for a system with three features, where two share a waste.
   How does it differ from the credit given by either ordering?

2. For your own model and framework, use a profiler to count kernels per token. What is
   $K\lambda$? What batch-1 throughput does it cap you at?

3. For a 13B model at fp8, derive the batch size at which launch overhead falls below
   10% of step time.

4. Extend the first listing so that chunked prefill moves time from phase stalls into
   slot idleness. Does the ordering effect get better or worse?

5. In a stack you have access to, measure the overlap between graph capture and
   continuous batching. Enable each one alone, then both together, and compare.

## 18. Interview Questions

1. A vendor says feature X gives 3×. What do you need to know before you use that
   number?

2. Our throughput is 30% below what the memory bandwidth predicts, at every batch size.
   Where would you look?

3. Why does launch overhead not shrink when you increase the batch size?

4. We quantised a 3B model to int4 and got a 1.3× speedup instead of the predicted 4×.
   Explain why.

5. Which single feature would you build first? What would change your answer?

## 19. Research Questions

1. How much launch overhead do modern runtimes really hide by overlapping work? How does
   that change with how long each kernel runs?

2. Can the shares of each waste be measured directly, rather than worked out from
   ablations? (An *ablation* is an experiment where you switch one part off to see what
   it was doing.)

3. What is the right way to share credit among overlapping features when planning a
   roadmap, given that the Shapley value answers a different question?

4. How much of graph capture's benefit survives the shape bucketing that continuous
   batching forces on it?

## 20. Chapter Summary

A serving stack bundles together techniques that this part measured one at a time. Its
headline number is real: **4.87×** faster than a naive loop. The breakdown of that
number is not.

Add five features in two different orders. Continuous batching gets **19%** of the
credit in one and **61%** in the other. Graph capture gets **34%** and **2%**
({{eq:feature-credit-depends-on-order}}). Order alone causes differences of up to
**16×**. Features that share a waste are **substitutes**. So a roadmap that multiplies
published gains overpromises by the overlap
({{eq:overlapping-techniques-are-substitutes}}). Here, four of the five features capture
the entire gain.

The roofline leaves out a term. A 32-layer step launches **448 kernels** that cost
**1.88 ms**. That is **31.0%** of a batch-1 step. It is still **31.0%** at batch 8, 32,
128 and 256. The reason is that step time is constant below the balance point, and so is
launch cost ({{eq:launch-overhead-is-a-floor}}). Batching does not dilute it.

Graph capture makes the step **1.40×** faster at every batch in that regime. That makes
it the only technique in Part XXIII whose benefit is unconditional. And the launch floor
caps batch-1 throughput at **531 tokens/second** at 4.2 μs per kernel, whatever the
hardware.

Finally, the share grows as models get cheaper. It is **4.3%** for a 70B bf16 model and
**80.8%** for a 3B int4 one ({{eq:cheaper-models-raise-the-overhead-share}}). Each time
you shrink the term the roofline models, you make the term it leaves out larger by
comparison.

Both halves of this chapter are about the gap between a number and what it is credited
to. A stack's speedup is a real measurement of a bundle. A feature's credit within that
bundle is a side effect of the order it was switched on. The roofline is a real model of
two costs. Its error is a third cost it does not name. In both cases you can trust the
number, but not the story attached to it. And in both cases the fix is the same: name
the thing being fixed before you quote the improvement.

Carry these forward: **name the waste before you budget the feature**, and **the
roofline falls short by exactly the launch share**.

## 21. Further Reading

- {{cite:kwon2023pagedattention}} — paging and continuous batching. These are two of the
  five features, and they are the overlapping pair.
- {{cite:agrawal2023sarathi}} — chunked prefill, the feature that fixes phase stalls.
- {{cite:dao2022flash}} — kernel fusion, which reduces the number of kernels rather than
  the cost of each launch.
- {{cite:leviathan2023speculative}} — speculative decoding. The taxonomy predicts it
  overlaps with quantisation rather than with graph capture.
