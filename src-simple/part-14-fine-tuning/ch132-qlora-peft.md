---
id: ft-qlora-peft
number: 132
part: XIV
tier: full
status: draft
requires: [ft-lora, ft-sft, tf-complexity, dl-optimizers]
provides: [training-memory-budget, optimiser-state-dominance,
           backward-still-full, peft-expressiveness, quantised-base-training,
           serial-versus-parallel-adaptation, peft-selection]
citations: [dettmers2023qlora, houlsby2019adapters, li2021prefixtuning,
            hu2021lora, biderman2024loralearnsless, kirkpatrick2017ewc]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Break the memory used in training into its separate parts. You will see which parts
  actually limit you, and say which method removes which part.
- Explain why LoRA and *quantisation* work together instead of competing.
  Quantisation means storing each number with fewer bits, so it takes less memory.
- Say why a 99.9% cut in trainable parameters buys only a **33%** cut in compute.
  (*Trainable parameters* are the numbers the training is allowed to change.)
- Choose between the PEFT families by **what kind of change they can express**, not
  by how many parameters they use. PEFT stands for *parameter-efficient
  fine-tuning*: methods that adapt a model by training only a small number of extra
  or selected parameters.
- Recognise the *conditioning penalty*. This is the hidden cost that makes serial
  adapters worse than parallel ones on real weight matrices. You will learn what
  "serial" and "parallel" mean here as you go.

## 2. Why This Matters

{{ch:ft-lora}} explained what LoRA *is*. This chapter is about why anyone can
afford to run it. It starts by taking apart the number everyone quotes.

"0.1% of parameters are trainable" is true. But it measures the wrong resource.
{{sec:9-practical-example}} breaks down the memory of a 7B fine-tune. (7B means a
model with seven billion parameters.) It finds **126 GB** of model state. Of that,
the weights are only **14 GB**. Everything the optimiser needs is
**112 GB — 89% of the bill.** The *optimiser* is the algorithm that updates the
weights during training, and it keeps its own running records for every weight it
trains. In plain words: the model itself is the small part of the cost.

**That is what LoRA removes.** The optimiser's records scale with the number of
*trainable* parameters. LoRA makes that number tiny, so the total falls from
126 GB → **14.1 GB**. Now notice what is left. It is the frozen weights, untouched.
You still have to hold the whole model in memory to use it.

**Which is exactly what {{cite:dettmers2023qlora}} attacks.** Store the frozen
base at 4 bits per number instead of 16, and what was left shrinks too:
**3.6 GB, 0.03× full fine-tuning.** That is about three hundredths of the memory a
full fine-tune needs. The two savings hit different parts of the bill, so they
**compose**: you can stack them. Neither one alone would put a 70B model on one
graphics card. Together they do.

Then come two corrections that the headline hides.

**Activation memory is untouched by any of this.** *Activations* are the
in-between results each layer produces during the forward pass. Training has to
keep them to compute gradients later. At 70B with a batch of 8, activations take
**81.6 GB checkpointed against 35 GB of quantised weights.** ("Checkpointed" means
using a trick that saves memory by recomputing some activations; we come back to
it.) The weights fit. The training run may still not.

**And compute drops by 33%, not 99.9%.** The backward pass still has to travel
through every frozen layer to carry gradients back to the adapters. **These are
memory techniques, not speed techniques.** If you plan your time using the
parameter ratio, your schedule will be wrong by two orders of magnitude. That
means wrong by a factor of about a hundred.

Finally, there is the question of which method to pick.
{{sec:9-practical-example}} shows that PEFT methods are **not points on a quality
curve**, where paying more always buys a bit better. They are different
*hypothesis classes*. A hypothesis class is the set of all changes a method is able
to make. A method that cannot express the change you need **does not improve with
budget**. A pure output offset stays at **0.5856** error for LoRA at rank 1 *and*
at rank 32. In plain words: giving it thirty-two times more room did nothing at
all.

{{maturity:ESTABLISHED}} LoRA, QLoRA, adapters. {{maturity:MATURE}} The memory
breakdown. {{maturity:EMERGING}} Choosing methods by what they can express rather
than by budget.

## 3. Prerequisites

You need {{ch:ft-lora}} for how LoRA sets up its parameters, and for
{{eq:forgetting-quadratic}}. This chapter's conditioning result feeds back into
that equation. You need {{ch:ft-sft}} for what one training step costs. You need
{{ch:tf-complexity}} for activation memory, which this chapter shows PEFT does not
touch. And you need {{ch:dl-optimizers}} for why the Adam optimiser carries two
*moments* per weight (two running averages it keeps for each weight).

**Quantisation theory belongs to {{part:15}}.** This chapter only uses the
result: a frozen base can be stored at 4 bits without ruining adaptation. For why
that works, see {{ch:q-theory}}. For the memory arithmetic on the inference side,
see {{ch:q-memory-math}}.

## 4. Intuitive Explanation

### The bill, itemised

Ask "how much memory does fine-tuning need?" The honest answer is four numbers,
not one:

```text
   TERM                 SCALES WITH              REMOVED BY
   ──────────────────   ──────────────────────   ────────────────────
   frozen weights       total parameters         quantisation
   master weights       trainable parameters     LoRA
   gradients            trainable parameters     LoRA
   optimiser moments    trainable parameters     LoRA
   activations          batch x length x depth   nothing here
```

**Once you write the table this way, you can see the whole chapter.** LoRA and
quantisation are not competing techniques. They are not two versions of one idea
either. They remove *different rows*. That is why QLoRA is the two of them used
together, rather than an improvement on either one.

The table also explains the failure everyone hits sooner or later: the last row
has no entry. You can shrink the model to almost nothing and still fail at the
first backward pass. Activations depend on the batch size and the sequence length.
They do not depend on how many parameters are trainable.

### Why the compute saving is small

Most people assume that trainable parameters drive the cost. That is wrong, and
the reason is worth remembering.

A backward pass computes two things for each layer. One is the gradient with
respect to the layer's **inputs**. The other is the gradient with respect to its
**weights**. Freezing the weights removes the second job. It cannot remove the
first. The adapter in layer 3 gets its gradient from layer 40, and that signal has
to pass through every layer in between. **The chain has to run all the way down.**

Think of a relay race where only the last runner wins a medal. Every runner before
them still has to run. Making the medal smaller does not shorten the race.

Weight gradients are roughly a third of the total work. So:

> **Trainable parameters: down 99.9%. Compute: down 33%.**

A ten-hour full fine-tune becomes about seven hours. Not ten minutes.

### PEFT methods are hypothesis classes, not budget tiers

Here is the comparison that parameter tables cannot make. Take three families of
methods, all applied to the same layer. Here *x* is the input to the layer and the
weight matrix is the layer's original, frozen weights:

- **LoRA** works in parallel: $y = x(W_0 + BA)$. It adds a small change to the
  **map** itself (the weight matrix that turns inputs into outputs).
- **Adapters** {{cite:houlsby2019adapters}} work in series: $y = (xW_0)(I + B'A')$.
  They take the layer's **output** and transform it afterwards.
- **Prefix/prompt tuning** {{cite:li2021prefixtuning}} and bias-only tuning:
  $y = xW_0 + b$. They add an **offset**, a fixed shift added to the output.

{{sec:9-practical-example}} runs all three with the same budget, on changes of
different kinds. The result is not a ranking:

```text
   task                 LoRA r=4   adapter r=4   bias only
   ──────────────────   ────────   ───────────   ─────────
   map change             0.0000        0.0000      0.8328
   output offset          0.5856        0.5856      0.0000
```

**Each method is almost exact on the change it can express. Each is useless on
the change it cannot.** And raising the budget does not help. LoRA on the offset
task scores **0.5856 at rank 1 and 0.5856 at rank 32.** The missing ability is not
about size. It is a term that the method's formula simply does not contain.

In plain words: a bigger hammer will not turn a screw.

**So you have to choose in the opposite order.** You can only answer "which method
is best per parameter?" after you answer "what kind of change does my task need?"
Methods that act on activations *steer a model through behaviour it already has*.
Methods that act on the map can *install behaviour that was not reachable before*.
If your task needs the second kind, and you use the first kind, it will look like
a data problem. You can add data forever and it will never be fixed.

### Why parallel beat serial, for a reason nobody cites

Suppose a layer's weight matrix is *invertible* (it has an inverse, so you can undo
it). Then $W_0 + \Delta = W_0(I + W_0^{-1}\Delta)$. So serial and parallel
adaptation can express the same changes. They are equally expressive.
{{sec:9-practical-example}} confirms it: the two give identical errors to four
decimal places.

**But they are not equally cheap.** The serial form must represent
$W_0^{-1}\Delta$. Its size (its *norm*) grows with the *condition number* of
$W_0$. The condition number measures how lopsided a matrix is: how much more it
stretches some directions than others. A value of 1 means perfectly even. A large
value means some directions are squashed almost flat. The measured growth is
**1.0×, 4.5×, 32.3×, 306.3×** as $\text{cond}(W_0)$ goes 1 → 1000.

The change is the same change. But expressing it from the output side needs 306×
more movement in the weights. That is harder to optimise. And by {{ch:ft-lora}}'s
{{eq:forgetting-quadratic}}, the model **forgets more to reach the same
adaptation.**

Real transformer weight matrices are badly conditioned. **That, and not the
latency argument people usually give, is the deeper reason the parallel form
won.** (The latency argument is that serial adapters add extra layers, so the
model answers more slowly.)

## 5. Formal Explanation

### 5.1 The training memory budget

Let $P$ be the total number of parameters and $P_a$ the number that are trainable.
Assume mixed-precision Adam. (*Mixed precision* means the model computes in 16-bit
numbers but the optimiser keeps a 32-bit "master" copy of each trained weight for
accuracy.) The memory for the model state, in bytes, is:

$$ M_{\text{state}} = \underbrace{b_w P}_{\text{frozen}} + \underbrace{4P_a}_{\text{master}} + \underbrace{4P_a}_{\text{grad}} + \underbrace{8P_a}_{m,\,v} = b_w P + 16 P_a $$ (eq:training-memory)

Here $b_w = 2$ for bf16 and $b_w = 0.5$ for 4-bit. (bf16 is a 16-bit number format,
so 2 bytes per weight. A 4-bit number is half a byte.) Each trainable parameter
costs 4 bytes for its master copy, 4 for its gradient, and 8 for Adam's two
moments.

**{{eq:training-memory}} is the whole chapter in one line.** LoRA acts on
$P_a$. Quantisation acts on $b_w$. They are separate factors in separate terms. In
plain words: one shrinks the optimiser's bill, the other shrinks the model's bill.

Full fine-tuning has $P_a = P$, giving $18P$. The measured 7B figure of 126 GB is
$18 \times 7\text{e}9$ bytes: 18 bytes for each of seven billion parameters.

### 5.2 Activations, and why nothing here helps

$$ M_{\text{act}} \approx c \cdot L \cdot (B \cdot S) \cdot d_{\text{model}} \cdot b $$ (eq:activation-memory-unchanged)

Here $L$ is the number of layers, $B$ the batch size, and $S$ the sequence length.
The model width is the size of each token's vector, and the last factor is the
bytes per number. The constant in front counts how many such vectors each layer
keeps.

**No term is $P_a$.** Nothing in this formula depends on how many parameters you
train. *Gradient checkpointing* is the one tool that helps. It throws away most
activations during the forward pass and recomputes them when needed. That costs an
extra forward pass and gives you a roughly $\sqrt{L}$ reduction in activation
memory. It is the only lever this chapter leaves you.

$$ M_{\text{total}} = M_{\text{state}} + M_{\text{act}} $$

Past a certain scale, the second term is the bigger one. That is why the fine
print on "70B on a consumer card" always includes a sequence length.

### 5.3 Compute is not saved

Count the work per token, in units of $P$ FLOPs. (A FLOP is one floating-point
operation, such as one multiply or one add.)

$$ C_{\text{full}} = \underbrace{2}_{\text{fwd}} + \underbrace{2}_{\partial/\partial x} + \underbrace{2}_{\partial/\partial W} = 6, \qquad C_{\text{PEFT}} = 2 + 2 + \epsilon \approx 4 $$ (eq:backward-still-full)

The forward pass costs 2. The gradient for the inputs costs 2. The gradient for
the weights costs 2. PEFT removes only the last one, apart from a tiny leftover for
the adapters.

$$ \text{speedup} = \frac{6}{4} = 1.5\times \quad\text{regardless of } P_a $$

**{{eq:backward-still-full}} does not depend on rank.** The reason is that
$\partial/\partial
x$ must travel through every layer to reach any adapter. Quantisation can even
make it *worse*. Every time you use a frozen 4-bit weight, you must first turn it
back into a 16-bit number (*dequantise* it). That is extra work a bf16 base does not
pay.

### 5.4 Expressiveness as a subspace

Each method limits which functions you can reach:

$$ \mathcal{F}_{\text{LoRA}} = \{x \mapsto x(W_0 + BA)\}, \quad \mathcal{F}_{\text{bias}} = \{x \mapsto xW_0 + b\} $$

Read each set as "every function this method could possibly produce". These sets
are **not nested**. Neither one contains the other:

$$ x \mapsto xW_0 + c \notin \mathcal{F}_{\text{LoRA}} \;\;\forall r, \qquad x \mapsto x(W_0 + \Delta) \notin \mathcal{F}_{\text{bias}} \;\;\forall b $$ (eq:peft-expressiveness)

In plain words: no LoRA, of any rank, can add a constant offset. And no bias, of
any value, can change the map itself.

**{{eq:peft-expressiveness}} is why the budget sweep is flat.** The lowest error
you can reach is $\inf_{f \in \mathcal{F}} \|f - f^{*}\|$. That is the distance from
the target function to the closest member of a *set*. Making $r$ larger makes
$\mathcal{F}_{\text{LoRA}}$ larger, but in a direction that never gets closer to
$f^{*}$. It is like searching harder and harder in the wrong room.

This has the same shape as {{ch:ft-lora}}'s {{eq:capacity-floor}}, but with a
sharper cause. There, enough extra rank eventually solved the problem. Here, no
rank ever does.

### 5.5 Serial and parallel are equivalent, and unequal

For invertible $W_0$:

$$ W_0 + \Delta = W_0\left(I + W_0^{-1}\Delta\right), \qquad \text{rank}(W_0^{-1}\Delta) = \text{rank}(\Delta) $$ (eq:serial-parallel-equivalence)

So the two families reach the same functions at the same rank. But look at how big
the serial update has to be:

$$ \frac{\|W_0^{-1}\Delta\|}{\|\Delta\|} \le \frac{1}{\sigma_{\min}(W_0)}, \qquad \text{and grows like } \kappa(W_0) \text{ in the worst case} $$ (eq:conditioning-penalty)

The smallest singular value of the weight matrix measures how much it squashes its
flattest direction. Dividing by a small number gives a big number. So the more
lopsided the matrix, the bigger the serial update must be.

**{{eq:conditioning-penalty}} is the measured 306×.** Combine it with
{{ch:ft-lora}}'s {{eq:forgetting-quadratic}}, which says forgetting grows as
$\|\Delta\|^2$. Then the serial form pays a **squared** penalty in disturbance to
the base model, for the same adaptation. In plain words: twice the movement means
about four times the damage.

### 5.6 What quantising the base does, and does not, break

{{cite:dettmers2023qlora}} claims that a base stored at 4 bits still supports
full-quality adaptation. The reason is that gradients flow to the **adapters**,
and the adapters stay in higher precision:

$$ y = x\,\text{dequant}(W_0^{q}) + \tfrac{\alpha}{r} x BA, \qquad \frac{\partial \mathcal{L}}{\partial B}\ \text{computed in bf16} $$ (eq:qlora-forward)

**The quantisation error enters as a fixed change to the frozen map. It does not
enter as noise in the gradient.** So the adapter learns to make up for it. It is
adapting $W_0^{q}$, not $W_0$. It is trained on exactly the model it will be used
with.

> **IMPORTANT:** That last point is the practical rule people break. An adapter
> trained against a 4-bit base is a correction *for that quantisation*. Suppose you
> merge it into the original bf16 model, or serve it next to a copy quantised a
> different way. Then you are not running the model you trained.
> {{ch:ft-lora}}'s {{eq:lora-merge}} assumes the base is identical, and
> quantisation breaks that.

## 6. Mathematical Foundation

### 6.1 Where the crossover is

From {{eq:training-memory}}, LoRA's saving in model state is

$$ \frac{b_w P + 16 P_a}{18 P} \xrightarrow{P_a \ll P} \frac{b_w}{18} $$ (eq:peft-memory-limit)

That is $2/18 = 0.11$ for bf16 and $0.5/18 = 0.028$ for 4-bit. **These are
exactly the 0.11× and 0.03× measured.** Notice what {{eq:peft-memory-limit}} says.
Once $P_a$ is even a little small, **rank stops mattering for memory.** Going from
rank 8 to rank 64 changes the total by well under a percent. So memory should not
drive your choice of rank. {{ch:ft-lora}}'s argument about capacity should.

### 6.2 When activations dominate

Set {{eq:activation-memory-unchanged}} against the quantised state:

$$ c L B S d\, b > 0.5 P \iff B S > \frac{0.5 P}{c L d b} $$ (eq:activation-crossover)

For a transformer, $P \approx 12 L d^2$. Put that in and the right side is
$\propto d / (c b)$. The number of layers cancels out, so it is **independent of
depth.** In plain words: the sequence budget at which activations overtake weights
depends on how *wide* the model is. Making the model deeper does not give you more
room.

### 6.3 The compute ratio, exactly

Suppose a fraction $\phi$ of the model's matrix multiplications have trainable
weights. Then

$$ C = 2 + 2 + 2\phi \quad\Rightarrow\quad \frac{C_{\text{full}}}{C_{\text{PEFT}}} = \frac{6}{4 + 2\phi} $$ (eq:compute-ratio)

At $\phi = 0$, the speedup is $1.5\times$. **{{eq:compute-ratio}} can never go
above 1.5, whatever you freeze.** Remember that sentence when someone suggests
PEFT as a way to train faster.

> **MATH NOTE:** {{eq:serial-parallel-equivalence}} needs $W_0$ to be invertible.
> Attention projections are square matrices and are usually invertible. MLP
> up-projections are not square (they map to a bigger size). There, the two families
> really do reach different sets of functions, not just at different cost. That is
> why the measurement uses a square layer.

## 7. Internal Mechanics

```mermaid {#fig:peft-map caption="The PEFT family arranged by where the trainable parameters act, not by how many there are. The horizontal axis is the one parameter tables show; the vertical axis is the one that decides whether a method can solve your problem at all (eq:peft-expressiveness)."}
flowchart TB
    subgraph ACT["acts on ACTIVATIONS — steers existing behaviour"]
        PT["prompt tuning<br/>(soft tokens)"]
        PX["prefix tuning<br/>(per-layer KV)"]
        BF["bias-only<br/>(BitFit)"]
    end
    subgraph MAP["acts on the MAP — can install new behaviour"]
        LO["LoRA<br/>parallel: W0 + BA"]
        AD["adapters<br/>serial: W0 (I + B'A')"]
        FT["full fine-tuning<br/>unconstrained"]
    end
    ACT -->|"cannot change<br/>what the layer computes"| MAP
    LO -->|"same reachable set<br/>eq:serial-parallel-equivalence"| AD
    AD -->|"but needs 306x the<br/>update norm at cond 1000"| LO
    MAP --> Q["+ quantised base<br/>= QLoRA: orthogonal saving"]
```

### 7.1 The families, priced

The table below lists each family. "Trainable" is how many parameters it trains
(*O(d)* means "grows in step with the model width", and so on). "Acts on" says
which part of the layer it changes. "Inference cost" is the extra price you pay
every time the trained model answers.

| Method | Trainable | Acts on | Inference cost | Notes |
|---|---|---|---|---|
| bias-only | $O(d)$ per layer | offset | none | astonishingly cheap; very limited |
| prompt tuning | $O(kd)$ total | activations | longer sequence | steers only |
| prefix tuning {{cite:li2021prefixtuning}} | $O(Lkd)$ | activations | longer KV | steers only |
| adapters {{cite:houlsby2019adapters}} | $O(Ldr)$ | map, serial | **extra layers** | conditioning penalty |
| LoRA {{cite:hu2021lora}} | $O(Ldr)$ | map, parallel | none if merged | the default |
| QLoRA {{cite:dettmers2023qlora}} | same | map, parallel | dequant overhead | when memory binds |

### 7.2 Selecting, in order

Work through these questions in this order:

1. **What kind of change do you need?** Format and tone can often be reached by
   steering. A new capability cannot. {{eq:peft-expressiveness}} decides this,
   and nothing else does.
2. **Does the base fit in bf16 with adapters?** Check with {{eq:training-memory}}.
   If yes, use LoRA. The dequantisation overhead is not worth paying.
3. **If not, quantise the base.** Accept that the adapter now belongs to that
   exact quantisation.
4. **Check activations** against {{eq:activation-crossover}} *before* you launch.
   Use the real batch size and sequence length.
5. **Do not plan your time on the parameter ratio.** See {{eq:compute-ratio}}.

### 7.3 What QLoRA added beyond "LoRA plus quantisation"

The key idea is to combine the two. But three engineering pieces make it actually
work. All three are covered in detail in {{part:15}}:

- a *normal-float* number format, whose levels are spaced to match how weights are
  actually spread out, instead of an evenly spaced grid;
- quantising the quantisation constants themselves (the scale numbers stored
  alongside each block of weights), to save a little more memory;
- *paging* the optimiser state out to the computer's main memory (host memory)
  when a sudden spike would otherwise crash a long run.

**The third is the one you meet in practice as "it ran for six hours, then ran
out of memory on one long batch".** (Running out of memory is often written OOM.)
This is a problem with the *variance* of memory use, not its *mean*. Your average
use fits, but one unusual batch spikes past the limit. That is why the arithmetic
in {{sec:9-practical-example}} can be right and the run can still fail.

### 7.4 When activations bind, which they eventually do

{{eq:activation-memory-unchanged}} has no entry in the "removed by" column. So
when activations are the biggest term, this chapter's tools cannot help. You move
to a different set of trade-offs:

| Lever | Costs | Keeps |
|---|---|---|
| gradient checkpointing | ~30% more compute | batch, sequence, quality |
| shorter sequences | truncation ({{ch:ft-sft}}) | batch, compute |
| smaller batch + accumulation | more steps, worse GPU utilisation | effective batch |
| sequence parallelism | interconnect, complexity | everything, if you have the GPUs |

(*Accumulation* means adding up gradients over several small batches before taking
one update step, so it behaves like one bigger batch. *Sequence parallelism*
splits one long sequence across several GPUs. *Interconnect* is the link between
GPUs, which this uses heavily.)

**The order matters, and people usually get it wrong.** Checkpointing costs
almost nothing in quality, so it is the first move. Shortening sequences is the
*last* move. {{ch:ft-sft}} showed that cutting sequences short is not just losing
a fair share of data. It sends the model a training signal that teaches it where to
stop. **A memory fix that quietly changes what the model learns is worse than a
slower run.** This is exactly how that trade gets made without anyone noticing.

## 8. Implementation

```python {tier=A name=training-memory-budget}
"""What LoRA actually saves, and what it does not.

The headline for cite:hu2021lora is a parameter count -- "0.01% of the
parameters are trainable" -- and it is true and misleading, because trainable
parameters are not the resource that binds.

Three different resources are at stake and they behave differently
(eq:training-memory). Optimiser state scales with TRAINABLE parameters, so LoRA
removes nearly all of it. Frozen weights scale with TOTAL parameters, so LoRA
removes none of it and cite:dettmers2023qlora attacks that instead. Activations
scale with batch and sequence length, and NEITHER method touches them.

Compute is the fourth, and the one people get wrong: the backward pass still runs
through every frozen layer, because the adapters need gradients that arrive from
above (eq:backward-still-full).
"""
BYTES = {"fp32": 4, "bf16": 2, "int4": 0.5}


def full_ft(P):
    """Mixed-precision Adam: bf16 weights, fp32 master, fp32 grads, m and v."""
    return {"weights": 2 * P, "master": 4 * P, "grads": 4 * P, "adam": 8 * P}


def lora(P, P_a):
    """Base frozen in bf16; only adapters get master weights, grads, Adam."""
    return {"weights": 2 * P, "master": 4 * P_a, "grads": 4 * P_a,
            "adam": 8 * P_a}


def qlora(P, P_a):
    """Base frozen at 4 bits (part:15 owns how); adapters unchanged."""
    return {"weights": 0.5 * P, "master": 4 * P_a, "grads": 4 * P_a,
            "adam": 8 * P_a}


def gb(x):
    return x / 1e9


MODELS = [("7B", 7e9), ("13B", 13e9), ("70B", 70e9)]
RANK_FRAC = 0.001          # adapters ~0.1% of parameters, a typical r=16 config

print("Memory for the MODEL STATE alone (activations excluded, they come next).\n")
print(f"{'model':>7}{'method':>9}" + "".join(f"{c:>10}" for c in
      ("weights", "master", "grads", "adam", "TOTAL")) + f"{'vs full':>10}")
print("-" * 76)

for name, P in MODELS:
    P_a = P * RANK_FRAC
    base = sum(full_ft(P).values())
    for label, d in (("full", full_ft(P)), ("LoRA", lora(P, P_a)),
                     ("QLoRA", qlora(P, P_a))):
        t = sum(d.values())
        print(f"{name:>7}{label:>9}"
              + "".join(f"{gb(d[c]):>10.1f}" for c in
                        ("weights", "master", "grads", "adam"))
              + f"{gb(t):>10.1f}{t / base:>10.2f}x")
    print()

print("\nActivation memory, which none of the above changes.\n")
print(f"{'model':>7}{'batch x seq':>14}{'no checkpoint':>16}"
      f"{'checkpointed':>15}")
print("-" * 54)
# Rough transformer activation model: ~ layers * tokens * hidden * 2 bytes * k
SHAPES = {"7B": (32, 4096), "13B": (40, 5120), "70B": (80, 8192)}
K = 34          # tensors kept per layer per token, order of magnitude
for name, P in MODELS:
    L, H = SHAPES[name]
    for tokens in (8 * 2048,):
        a = L * tokens * H * 2 * K
        ck = (L ** 0.5) * tokens * H * 2 * K
        print(f"{name:>7}{'8 x 2048':>14}{gb(a):>16.1f}{gb(ck):>15.1f}")

print("\n\nCompute per token, in units of P FLOPs.\n")
print(f"{'method':>10}{'forward':>10}{'grad wrt':>11}{'grad wrt':>11}"
      f"{'TOTAL':>9}{'saving':>9}")
print(f"{'':>10}{'':>10}{'inputs':>11}{'weights':>11}{'':>9}{'':>9}")
print("-" * 60)
print(f"{'full':>10}{2:>10}{2:>11}{2:>11}{6:>9}{'--':>9}")
print(f"{'LoRA':>10}{2:>10}{2:>11}{'~0':>11}{4:>9}{1 - 4/6:>9.0%}")
print(f"{'QLoRA':>10}{2:>10}{2:>11}{'~0':>11}{4:>9}{1 - 4/6:>9.0%}")

p7 = 7e9
tot_full = sum(full_ft(p7).values())
tot_lora = sum(lora(p7, p7 * RANK_FRAC).values())
tot_q = sum(qlora(p7, p7 * RANK_FRAC).values())
print(f"""
Take the 7B rows first. Full fine-tuning needs {gb(tot_full):.0f} GB of model
state before a single activation is stored, and look at where it goes: the
weights are {gb(2*p7):.0f} GB and everything the OPTIMISER needs is
{gb(16*p7):.0f} GB. Adam's two moments, the fp32 master copy and the gradients
are {16/18:.0%} of the bill, and the model itself is the small term
(eq:training-memory).

That is what LoRA removes. Optimiser state scales with TRAINABLE parameters, and
at {RANK_FRAC:.1%} of parameters it effectively vanishes: {gb(tot_lora):.0f} GB
total, {tot_lora/tot_full:.2f} of full fine-tuning. But notice what is left. The
frozen weights are untouched, because you still have to hold the model.

So LoRA converts a problem dominated by optimiser state into one dominated by
frozen weights -- and then cite:dettmers2023qlora attacks exactly that residual,
storing the frozen base at 4 bits instead of 16. {gb(tot_q):.0f} GB, or
{tot_q/tot_full:.2f} of full fine-tuning.

The two savings are independent and they compose, which is the point that gets
lost when QLoRA is described as "LoRA but smaller". They target different terms
of eq:training-memory: LoRA removes optimiser state, quantization removes weight
storage. Neither would be sufficient alone at 70B, and together they put it on
one 80 GB card.

Now the second table, which is where the arithmetic stops being encouraging.
Activation memory depends on batch size, sequence length, and depth -- not on how
many parameters are trainable. Nothing in this chapter reduces it. At 70B with a
modest batch it is larger than the quantized weights, so a QLoRA run that fits on
paper still fails at the first backward pass unless activations are checkpointed,
and checkpointing costs an extra forward pass.

This is why "QLoRA lets you fine-tune 70B on a 24 GB card" comes with a sequence
length in the fine print. The weights fit. Whether the run fits is a question
about activations.

The third table is the one that most often surprises people. Trainable parameters
drop by {1-RANK_FRAC:.1%}, and compute drops by 33%.

The reason is eq:backward-still-full. Gradients for the adapters in layer 3 arrive
from layer 40, which means the backward pass must propagate through every frozen
layer in between. What LoRA skips is only the weight-gradient computation --
roughly a third of the total -- and never the input-gradient chain.

So the honest summary is: LoRA and QLoRA are MEMORY techniques that make training
possible on hardware where it was impossible. They are not, and were never, speed
techniques. A run that took ten hours full fine-tuning takes about seven, not ten
minutes, and budgeting on the parameter ratio produces schedules that are wrong
by two orders of magnitude.""")
```

The memory table says what each method removes. The second listing asks the
question that parameter tables cannot: are these methods interchangeable when you
give them the same budget?

```python {tier=A name=peft-expressiveness}
"""The PEFT family is not one axis. It is two, and only one is the parameter count.

Every parameter-efficient method answers "where do the trainable parameters live",
and the usual comparison is a table of parameter counts at matched quality. That
comparison hides the thing that actually decides between them: methods differ in
WHAT KIND OF CHANGE they can express, and a method that cannot express your
change does not improve with budget (eq:peft-expressiveness).

Three families, on one linear layer:

  LoRA (parallel)    y = x (W0 + BA)          -- adds to the MAP
  adapter (serial)   y = (x W0)(I + B'A')     -- transforms the OUTPUT
  bias / prompt      y = x W0 + b             -- adds an OFFSET

This listing puts them on tasks of different kinds at matched budget, then asks a
second question the parameter table cannot see: when the two low-rank families
CAN express the same change, does it cost them the same to do it?
"""
import numpy as np

rng = np.random.default_rng(157)
D, N = 64, 6000


def conditioned_W0(cond):
    """A base map with a chosen condition number."""
    U, _ = np.linalg.qr(rng.normal(size=(D, D)))
    V, _ = np.linalg.qr(rng.normal(size=(D, D)))
    s = np.logspace(0, -np.log10(cond), D)
    return U @ np.diag(s) @ V.T


def rel(P, Y):
    return float(np.linalg.norm(P - Y) / np.linalg.norm(Y))


def fit_lora(W0, X, Y, r, steps=900, lr=0.05):
    A = rng.normal(size=(D, r)) / np.sqrt(D); B = np.zeros((r, D))
    for _ in range(steps):
        G = 2.0 * (X @ (W0 + A @ B) - Y) / len(X); GD = X.T @ G
        gA, gB = GD @ B.T, A.T @ GD
        A -= lr * gA; B -= lr * gB
    return X @ (W0 + A @ B)


def fit_adapter(W0, X, Y, r, steps=900, lr=0.05):
    """Serial: the frozen layer runs first, then a low-rank correction."""
    H = X @ W0
    A = rng.normal(size=(D, r)) / np.sqrt(D); B = np.zeros((r, D))
    for _ in range(steps):
        G = 2.0 * (H + H @ (A @ B) - Y) / len(X); GD = H.T @ G
        gA, gB = GD @ B.T, A.T @ GD
        A -= lr * gA; B -= lr * gB
    return H + H @ (A @ B)


def fit_bias(W0, X, Y):
    """The whole family that acts on activations rather than weights: it can
    shift the output and nothing else."""
    return X @ W0 + (Y - X @ W0).mean(axis=0)


W0 = conditioned_W0(3.0)
X = rng.normal(size=(N, D))

Aq = rng.normal(size=(D, 4)) / np.sqrt(D); Bq = rng.normal(size=(4, D)) / 2
TASKS = {
    "map change (rank 4)": X @ (W0 + Aq @ Bq),
    "output offset":       X @ W0 + rng.normal(size=D) * 0.5,
    "both":                X @ (W0 + Aq @ Bq) + rng.normal(size=D) * 0.5,
}

print(f"D={D}. Matched budget: rank 4 for both low-rank methods "
      f"({2*D*4:,} params), bias has {D} params.\n")
print(f"{'task':>22}{'LoRA r=4':>11}{'adapter r=4':>14}{'bias only':>12}")
print("-" * 59)
for name, Y in TASKS.items():
    print(f"{name:>22}{rel(fit_lora(W0, X, Y, 4), Y):>11.4f}"
          f"{rel(fit_adapter(W0, X, Y, 4), Y):>14.4f}"
          f"{rel(fit_bias(W0, X, Y), Y):>12.4f}")

print("\n\nDoes raising the budget rescue a method that cannot express the "
      "change?\n")
print(f"{'task':>22}{'LoRA r=1':>11}{'r=4':>9}{'r=16':>9}{'r=32':>9}")
print("-" * 60)
for name in ("map change (rank 4)", "output offset"):
    Y = TASKS[name]
    print(f"{name:>22}" + "".join(f"{rel(fit_lora(W0, X, Y, r), Y):>{w}.4f}"
                                  for r, w in ((1, 11), (4, 9), (16, 9),
                                               (32, 9))))

print("\n\nWhen BOTH low-rank families can express the change, what does it "
      "cost each?\n")
print(f"{'cond(W0)':>10}{'LoRA update':>14}{'adapter update':>17}"
      f"{'ratio':>9}")
print(f"{'':>10}{'norm needed':>14}{'norm needed':>17}{'':>9}")
print("-" * 50)
ratios = {}
for cond in (1.0, 10.0, 100.0, 1000.0):
    Wc = conditioned_W0(cond)
    delta = Aq @ Bq                       # the same additive change every time
    serial = np.linalg.pinv(Wc) @ delta   # what a serial adapter must represent
    nl, na = np.linalg.norm(delta), np.linalg.norm(serial)
    ratios[cond] = na / nl
    print(f"{cond:>10.0f}{nl:>14.3f}{na:>17.3f}{na/nl:>9.1f}x")

print(f"""
The first table is the argument. At an identical budget the three methods are not
three points on a quality curve -- they are three different hypothesis classes,
and each is near-exact on the change it can express and useless on the one it
cannot.

LoRA and the serial adapter both handle a change to the MAP, and both fail on a
pure output offset, because x(W0+BA) is linear in x and cannot produce a constant
term. The bias-only method is the mirror image: it nails the offset with {D}
parameters and cannot touch the map at any budget.

The second table makes the failure mode unmistakable. On the map-change task,
LoRA improves with rank exactly as ch:ft-lora predicts. On the offset task it
does not improve at all -- rank 32 is no better than rank 1, because the missing
capability is not capacity. It is a term the parameterisation does not have
(eq:peft-expressiveness).

That is the practical lesson, and it inverts the usual selection procedure.
"Which PEFT method gives the best quality per parameter" is answerable only after
"what kind of change does my task need", and the second question is rarely asked.
Prompt and prefix tuning act on activations, so they steer a model through its
existing behaviour; LoRA and adapters act on the map, so they can install
behaviour that was not reachable. A task that needs the second will look like a
data problem or a capacity problem under the first, and no amount of tuning fixes
it.

Now the third table, which is the subtler result. When both low-rank families CAN
express the same change, they are not equivalent, and the difference is the base
layer's conditioning.

A serial adapter has to represent W0^-1 * delta rather than delta, so its required
update grows with the condition number: {ratios[1.0]:.1f}x at cond 1 rising to
{ratios[1000.0]:.1f}x at cond 1000. The change is the same change. The cost of
expressing it from the output side is not.

Two consequences follow, and both are measured elsewhere in this part. The larger
update is harder to optimise, which shows up as a serial adapter needing more
steps and a smaller learning rate on exactly the tasks where LoRA is
well-behaved. And by ch:ft-lora's eq:forgetting-quadratic, a larger update
disturbs the base model more -- so the serial form forgets more to achieve the
same adaptation, on ill-conditioned layers.

Real transformer weight matrices are not well conditioned. That, rather than the
latency argument usually given, is the deeper reason the parallel form won.""")
```

## 9. Practical Example

**The bill, itemised.** A 7B full fine-tune needs **126 GB** of model state. The
weights take **14 GB**. Everything the optimiser needs takes **112 GB — 89%.**
LoRA brings it to **14.1 GB (0.11×)** by removing the optimiser terms. QLoRA brings
it to **3.6 GB (0.03×)** by shrinking what was left. At 70B the numbers are
**1,260 GB → 141 GB → 36 GB.** In plain words: from a rack of servers, to two big
cards, to one.

**The two savings are orthogonal.** That means they are independent: each works
on its own axis. People lose this point when they describe QLoRA as "LoRA but
smaller". {{eq:training-memory}} has $P_a$ and $b_w$ as independent factors of
different terms. {{eq:peft-memory-limit}} predicts exactly the measured ratios.

**Activation memory is untouched.** At 70B, with a batch of 8 × 2048 tokens,
activations take **730 GB unchecked and 81.6 GB checkpointed. Compare that with 35
GB of quantised weights.** The weights fit and the run does not. **This is why "70B
on a 24 GB card" always comes with a sequence length in the fine print.**

**And compute drops 33%, not 99.9%.** By {{eq:backward-still-full}}: forward
costs 2, input gradients cost 2, weight gradients cost ≈ 0. So it is 4 against 6.
A ten-hour run becomes seven hours. **These are memory techniques.**

**PEFT methods are hypothesis classes.** With the same budget, LoRA and adapters
score **0.0000** error on a map change and **0.5856** on an output offset.
Bias-only scores **0.8328** and **0.0000**, the other way round. Each is exact on
what it can express and useless on the rest.

**And budget does not rescue expressiveness.** LoRA on the offset task scores
**0.5856 at rank 1, 4, 16 and 32**. That is perfectly flat.
{{eq:peft-expressiveness}} makes the floor a distance to a set, and rank does not
bring you closer to it. Compare the map-change row, which goes
**0.6813 → 0.0000** exactly as {{ch:ft-lora}} predicts.

> **IMPORTANT:** This is the check that saves the most time in practice. **A flat
> response to budget means you have the wrong method. A falling response means you
> have the wrong setting.** Both look the same on a loss curve, but they need
> opposite fixes.

**Serial and parallel are equally expressive and unequally priced.** Both reach
0.0000 on the map task, as {{eq:serial-parallel-equivalence}} requires. But the
update size a serial adapter must represent grows **1.0× → 4.5× → 32.3× → 306.3×**
as $\text{cond}(W_0)$ goes 1 → 1000. This follows {{eq:conditioning-penalty}}.

**It is the same change, with 306× the movement.** That is harder to optimise.
And by {{eq:forgetting-quadratic}}, it does quadratically more damage to the base
model (damage grows with the square of the movement). Real weight matrices are
badly conditioned. **This explains why parallel adaptation won better than the
usual latency argument does.**

## 10. Production Considerations

**Compute {{eq:training-memory}} and {{eq:activation-memory-unchanged}} before you
launch.** Use the real batch size and sequence length. Most failed PEFT runs fail
on the term nobody worked out.

**Use a bf16 base if it fits.** Quantisation costs extra dequantisation work. It
also ties the adapter to one specific quantised copy.

**Treat an adapter as tied to its base's exact quantisation.**
{{eq:lora-merge}} assumes the base is identical, and that does not survive a
change of precision.

**Turn on gradient checkpointing by default** at scale. Budget the time for the
extra forward pass.

**Do not schedule on the parameter ratio.** {{eq:compute-ratio}} caps the speedup
at 1.5×.

**Check whether the response to budget is flat or falling** before you add data or
training steps.

**Prefer parallel to serial adaptation.** The exception is when you need separate
per-task modules at serving time. If you go serial, know that you are paying
{{eq:conditioning-penalty}}.

**Watch how much memory use varies, not just its average.** The out-of-memory
crash six hours in, on one long batch, is a problem with the spread of batch sizes.

## 11. Common Mistakes

**Quoting trainable parameters as the memory saving.** {{eq:training-memory}} has
four terms, not one.

**Expecting a speedup in proportion to the parameter cut.** See
{{eq:backward-still-full}}.

**Forgetting that activations exist.** They are often the term that actually
limits you.

**Choosing a PEFT method by parameter efficiency** before asking what change you
need.

**Raising the rank when the budget curve is flat.** A flat curve is an
expressiveness problem, and more rank will not fix it.

**Merging a QLoRA adapter into an unquantised base.**

**Assuming a higher rank costs much memory.** {{eq:peft-memory-limit}} says it
does not. Choose rank for capacity reasons.

**Using serial adapters by default**, and paying {{eq:conditioning-penalty}}
without seeing it.

## 12. Failure Modes

**Out of memory even though the weight arithmetic was right.** Cause:
{{eq:activation-memory-unchanged}}. Fix: checkpointing, shorter sequences, or a
smaller batch.

**Out of memory now and then, hours into the run.** Cause: memory use varies
across long batches. Fix: paged optimiser state, and batches grouped by length
({{ch:ft-sft}}).

**The adapter produces nonsense on what is supposedly the "same" base.** Cause:
the base was quantised differently.

**Training is far slower than the parameter ratio suggested.** Cause: this is
expected; see {{eq:compute-ratio}}.

**Quality stops improving no matter how much you raise the rank.** Cause:
{{eq:peft-expressiveness}}. The method cannot express the change.

**A serial adapter is unstable where LoRA was fine.** Cause:
{{eq:conditioning-penalty}} on a badly conditioned layer.

**The quantised base loses a capability that nobody tested.** Cause: quantisation
error is a change to the frozen map. The adapter makes up for it *on the training
data's kind of inputs* only. Everywhere else, the error is still there.

## 13. Alternatives

| Alternative | Trades | When |
|---|---|---|
| full fine-tuning | memory, copies, forgetting | capability that PEFT cannot reach |
| LoRA in bf16 | memory | the base fits; the default |
| QLoRA | dequant overhead, base binding | memory is the binding constraint |
| prompt/prefix tuning | expressiveness | steering only; very small footprint |
| bias-only | expressiveness | offsets and calibration |
| gradient checkpointing | ~30% more compute | activations bind |
| ZeRO / sharding | interconnect, complexity | many GPUs available |
| smaller base model | capability | often the honest answer |

("Trades" is what you give up. ZeRO and sharding split the model state across many
GPUs, so each one holds only a slice.)

**The last row deserves more thought than it usually gets.** A lot of QLoRA
engineering exists to fine-tune a large model on hardware that is too small for
it. A smaller model, fine-tuned comfortably, is often better than a large one
adapted "through a straw". {{ch:ft-when}}'s cost model can actually settle that
comparison for you.

## 14. Evaluation

**Report the memory breakdown, not just the total.** The separate terms tell a
reader whether your result will work on their hardware.

**Report batch size and sequence length with any memory claim.**

**Report wall-clock time next to parameter counts.** The two differ by
{{eq:compute-ratio}}.

**Evaluate an adapter trained on a quantised base against that same quantised
base.** That is the model that will actually run.

**Run the budget sweep.** It tells you whether a weak result comes from
expressiveness or from capacity. Do this before you report a method as not good
enough.

**Compare PEFT families at matched quality, not matched parameters.** Matching
parameters compares hypothesis classes that were never comparable in the first
place.

## 15. Advanced Concepts

**Quantisation error as a change the adapter absorbs.**
{{maturity:MATURE}} By {{eq:qlora-forward}}, the adapter is fitted to
$W_0^{q}$. So it partly *corrects* the quantisation error on the training
distribution. It does not correct it off that distribution. Few people have
measured this imbalance. It is a likely source of the quiet loss of capability that
people report.

**Rank is free in memory but expensive in forgetting.** {{maturity:MATURE}}
{{eq:peft-memory-limit}} removes the usual reason to keep rank small. That leaves
{{ch:ft-lora}}'s {{eq:learns-less-forgets-less}} as the real limit. **Most rank
sweeps are optimising the wrong goal.**

**Serial adapters are still right for one thing.** {{maturity:ESTABLISHED}}
Modules that stay unmerged can be swapped in per task at serving time. That is the
concern of {{part:23}}. {{eq:conditioning-penalty}} is the price you pay.

**PEFT as a tool for keeping alignment.** {{maturity:EMERGING}}
{{cite:kirkpatrick2017ewc}} and {{cite:biderman2024loralearnsless}} together
suggest that limiting how far the weights move is a *safety* property, not only an
efficiency one. A fine-tune that cannot move far cannot undo much of the model's
safety training. This extends the ordering {{ch:ft-lora}} argued for.

**PEFT that saves compute is an open gap.** {{maturity:RESEARCH FRONTIER}}
{{eq:backward-still-full}}'s 1.5× ceiling holds for every method in this chapter.
All of them need the full chain of input gradients. A method that also shortened
that chain would be something genuinely new.

**A closing warning about where the savings are measured.**
{{maturity:ESTABLISHED}} The memory figures here are for training, and they are
real. They say nothing about serving. When serving, an adapter must sit in memory
next to the base. And the speed depends on how many *different* adapters appear in
one batch, not on the size of any one of them. **A method that makes training fit
on one device can still make serving cost more.** The two budgets usually belong to
different teams, in different quarters of the year. That is how this trade goes
unpriced.

## 16. Connection to Previous Chapters

{{ch:ft-lora}} supplies the LoRA set-up and {{eq:forgetting-quadratic}}.
{{eq:conditioning-penalty}} multiplies into it to give a squared penalty for
serial adapters. {{ch:ft-sft}}'s length bucketing (grouping examples of similar
length into the same batch) fixes this chapter's memory *variance* problem. That is
a second reason to prefer it over packing.
{{ch:tf-complexity}}'s accounting of activations is the term
{{eq:activation-memory-unchanged}} shows PEFT cannot touch.
{{ch:dl-optimizers}} explains the $8P_a$ that dominates {{eq:training-memory}}.
Looking forward: {{ch:q-theory}} and {{ch:q-memory-math}} own the quantisation
that this chapter only uses as a result. {{ch:ft-training-config}} measures the
forgetting. {{ch:ft-merging}} inherits {{eq:qlora-forward}}'s rule that the base
must be identical.

## 17. Exercises

1. Compute {{eq:training-memory}} for a 34B model at rank 32, once in bf16 and once
   at 4 bits. Which one fits on 80 GB before you count activations?
2. Using {{eq:activation-crossover}}, find the batch × sequence budget at which
   activations overtake quantised weights for a 13B model.
3. Derive {{eq:compute-ratio}}. Then state the speedup when half the matrix
   multiplications are trainable.
4. Prove {{eq:serial-parallel-equivalence}}. Then say where it fails for a layer
   that is not square.
5. In `peft-expressiveness`, add a method $y = x(W_0 + BA) + b$. Which rows does it
   solve? What does that suggest about combining families?
6. In the same listing, raise the condition number to $10^4$. Predict the ratio
   from {{eq:conditioning-penalty}} before you run it.
7. Explain, using {{eq:qlora-forward}}, why you should not merge a QLoRA adapter
   into a bf16 base.
8. Design an experiment that separates two effects in a QLoRA run: making up for
   quantisation error, and genuine adaptation to the task.

## 18. Interview Questions

1. Break fine-tuning memory into its parts. Which part does LoRA remove?
2. Why do LoRA and quantisation work together rather than compete?
3. Trainable parameters fall by 99.9%. What happens to compute, and why?
4. Your QLoRA run runs out of memory even though the weights fit. What did you
   forget?
5. Quality stays flat as you raise the rank. What are the two possible
   explanations, and how do you tell them apart?
6. Are serial adapters and LoRA equally expressive? Are they equally cheap?
7. Why is a QLoRA adapter tied to one particular quantised base?
8. Does rank affect training memory much? Back up your answer with the arithmetic.
9. When would you choose prefix tuning over LoRA?
10. When is a smaller base model a better answer than QLoRA?

## 19. Research Questions

1. {{eq:qlora-forward}} lets an adapter make up for quantisation error on the
   training distribution. How big is the gap off that distribution? Does it explain
   the capability loss people report?
2. {{eq:backward-still-full}} caps the PEFT speedup at 1.5×. Is there a method that
   shortens the chain of input gradients without ruining adaptation quality?
3. {{eq:conditioning-penalty}} predicts that serial adapters forget more on badly
   conditioned layers. Does that hold in real transformers, layer by layer?
4. {{eq:peft-memory-limit}} makes rank almost free in memory. If you chose rank
   only by {{eq:learns-less-forgets-less}}, how different would the settings be from
   what people use today?
5. Can you *diagnose* a task's expressiveness class from its data before training,
   instead of finding out from a flat budget sweep?

## 20. Chapter Summary

**Fine-tuning memory is four terms, not one** ({{eq:training-memory}}). For 7B:
**126 GB total, 14 GB weights, 112 GB — 89% — optimiser.** LoRA removes the terms
that grow with *trainable* parameters (**→ 14.1 GB, 0.11×**). Quantisation shrinks
the term that grows with *total* parameters (**→ 3.6 GB, 0.03×**).

**They stack because they attack different factors.** That is why QLoRA is the
two combined rather than an improvement on either. It is also why neither alone
puts 70B on one card.

**There are two corrections the headline hides.** First, activations are
untouched: **81.6 GB checkpointed at 70B against 35 GB of quantised weights**. So
the weights fitting does not mean the run fits. Second, compute falls **33%, not
99.9%** ({{eq:backward-still-full}}). It is capped at **1.5× by
{{eq:compute-ratio}} whatever you freeze**, because the chain of input gradients
must reach every adapter. **These are memory techniques, not speed techniques.**

**PEFT methods are hypothesis classes, not budget tiers.** With the same budget,
LoRA and adapters score **0.0000** on a map change and **0.5856** on an offset.
Bias-only does the reverse. **And budget does not rescue expressiveness**:
**0.5856 at rank 1 and at rank 32**, flat. {{eq:peft-expressiveness}} makes the
floor a distance to a set. **A flat response to budget means the wrong method. A
falling one means the wrong setting.** The fixes are opposite.

**Serial and parallel adaptation reach the same functions**
({{eq:serial-parallel-equivalence}}) **but do not pay the same price.** The serial
form needs **306× the update norm at $\text{cond}(W_0) = 1000$**
({{eq:conditioning-penalty}}). By {{eq:forgetting-quadratic}}, that is a squared
penalty in forgetting. **Real weight matrices are badly conditioned. That is the
deeper reason parallel adaptation won.**

And the rule to carry forward: **an adapter trained against a quantised base
belongs to that base.** By {{eq:qlora-forward}}, it has partly learned to correct
that quantisation. So {{ch:ft-merging}}'s arithmetic for combining models inherits
a stricter "same base" requirement than it seems.

## 21. Further Reading

Read {{cite:dettmers2023qlora}} for how the two savings combine. It also covers
three engineering pieces: the normal-float format, double quantisation, and paged
optimisers. The third decides whether a long run survives.
Read {{cite:houlsby2019adapters}} for the serial form, with
{{eq:conditioning-penalty}} in mind. The paper's own ablations (experiments that
remove one part at a time) look different once you know what the update norm is
doing.
Read {{cite:li2021prefixtuning}} for the family that acts on activations. It is the
clearest example of a method whose limits come from what it can express, not from
budget.
Read {{cite:hu2021lora}} for the parallel form this chapter puts a price on.
Read {{cite:biderman2024loralearnsless}} and {{cite:kirkpatrick2017ewc}} together
for the argument that limiting movement is a safety property.
Read {{ch:q-theory}} before you rely on a quantised base for anything that matters.
