---
id: q-formats
number: 138
part: XV
tier: full
status: draft
requires: [ft-qlora-peft, dl-optimizers, math-random-vars]
provides: [format-is-a-budget, underflow-is-not-error, optimal-split,
           metric-picks-the-format, scale-factor-as-exponent, loss-scaling,
           fp8-division-of-labour]
citations: [micikevicius2018mixed, micikevicius2022fp8, dettmers2022int8,
            kumar2024precisionscaling]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Work out a format's *range* and *resolution* from its exponent/mantissa split
  alone. Range is how big and how small a number the format can hold. Resolution
  is how finely it can tell two nearby numbers apart.
- Explain why a value rounded to zero is a **qualitatively different** failure
  from a value rounded a little inaccurately. "Qualitatively different" means it
  is a different kind of problem, not just a bigger one.
- State the design rule for choosing the split, and explain why the two obvious
  ways of scoring a format disagree about it.
- Explain what a per-tensor scale factor *is* in terms of information: what job it
  does and what it saves.
- Say why, in the rest of this part, the interesting setting is not "bits per
  weight".

## 2. Why This Matters

{{ch:ft-qlora-peft}} stored a frozen base model at 4 bits and simply assumed that
this was possible. **This part is where you earn that assumption.** It starts with
one observation: a numeric format has exactly one design decision.

**A format with $B$ bits splits them between the exponent and the mantissa.
Nothing else is available.** The *exponent* buys dynamic range, which is the
spread between the largest and smallest numbers you can store. The *mantissa*
buys resolution, which is how many significant digits each number keeps. FP16
and BF16 are both 16 bits. They differ only in where the line falls: 5 exponent
bits and 10 mantissa bits (5/10) against 8/7. {{sec:9-practical-example}} shows
every consequence that follows from that single difference. BF16 reaches **5.2 ×
10³³ times** higher at the top. It pays for that with **8× coarser** resolution.
In plain words: BF16 can hold vastly bigger numbers, but each one is stored about
eight times less precisely.

**The trade is settled by the data, not in the abstract.** On transformer weights,
FP16's relative error is **1.79e-04** against BF16's **1.41e-03**. (Relative error
is the size of the rounding mistake divided by the size of the value. 1.79e-04
means 1.79 × 10⁻⁴, about two parts in ten thousand.) So FP16 is 8× better here,
and neither format loses a value. But gradients span eight decades, meaning their
sizes range over eight powers of ten. On them, FP16 **silently zeroes 9.33%** of
the values, and BF16 zeroes none.

> **Those are not the same kind of failure.** A gradient rounded a little wrong is
> still a gradient. A gradient rounded to zero is **absent**. The parameter it
> belonged to gets no update at all.

**Then we test the design question directly.** At 16 bits, you can try every
possible split. Doing so gives **two answers that disagree completely**. Score by
signal-to-noise ratio (SNR, how big the signal is compared with the rounding
noise), and more mantissa wins at *every* dynamic range. The best split, e=3 (3
exponent bits), scores **85.3 dB at e=3**, against 55.7 at e=8. (dB, decibels, is a
log scale: every 10 dB is ten times less noise.) Now score by counting the values
the format cannot reach at all. Then e=3 loses **46.7%** of a distribution that
spans eight decades. Almost half the values vanish.

**Both scores are right.** Which one matters depends on what happens to the
numbers next. That is why two 16-bit formats exist, and neither is better.

**Finally, the result that governs the rest of the part.** At 8 bits, you can add
a single **per-tensor scale factor**: one number that every value in the tensor is
multiplied by. This raises the best possible score from **34.4 dB to 37.4 dB**.
One number, stored once, is worth more than any reshuffling of the bits inside
each value. **An exponent field is a scale for each value; a scale factor is an
exponent for the whole tensor.**

{{maturity:ESTABLISHED}} All formats discussed. {{maturity:MATURE}} FP8 in
production. {{maturity:EMERGING}} Precision as a term in scaling laws.

## 3. Prerequisites

You need {{ch:ft-qlora-peft}} for {{eq:training-memory}}. That equation has a $b_w$
term (bits per weight), and this chapter explains it. You need {{ch:dl-optimizers}}
to see why gradients and weights have different statistics. You need
{{ch:math-random-vars}} for distributions and their dynamic range.

> **NOTE:** The word *precision* has two meanings in this book. {{part:10}} and
> {{part:11}} use it for a retrieval score (the share of returned results that are
> relevant). **In this part it always means numeric precision**: how exactly a
> number is stored. The retrieval meaning is never intended here.

## 4. Intuitive Explanation

### One decision, two consequences

A *floating-point number* is stored in three parts: a sign, an exponent and a
mantissa:

$$ x = (-1)^{s} \times 1.m \times 2^{e - \text{bias}} $$

The exponent says **where on the number line** you are. The mantissa says **how
precisely** you are placed there. Think of a street address. The exponent is the
town; the mantissa is the house number. The total width is fixed, so every bit you
give to one is taken from the other.

```text
   format      bits   exp   man        largest    smallest     decades
   ────────    ────   ───   ───   ────────────  ──────────   ─────────
   FP32          32     8    23      3.40e+38    1.40e-45        83.4
   FP16          16     5    10      6.55e+04    5.96e-08        12.0
   BF16          16     8     7      3.39e+38    9.18e-41        78.6
   FP8 E4M3       8     4     3      2.40e+02    1.95e-03         5.1
   FP8 E5M2       8     5     2      5.73e+04    1.53e-05         9.6
```

**FP16 and BF16 make a clean comparison** because their total width is the same.
BF16 covers 78.6 decades (powers of ten) of range, against FP16's 12.0. FP16
resolves values 8× more finely.

### Two failures that are not the same failure

This is the idea to take away from the chapter.

**Not enough resolution** makes every value a little wrong. The next computation
usually absorbs this. A matmul (matrix multiplication) adds up many terms, and
independent rounding errors partly cancel out, like random coin flips that roughly
balance.

**Not enough range** removes some values entirely. And **nothing later in the
computation can tell a value that rounded to zero apart from a value that really
was zero.**

{{sec:9-practical-example}} measures both on a gradient distribution. FP16 zeroes
**9.33%**, and BF16 zeroes **0%**. Yet FP16's relative error on the values that
survive is *better*. **The better-looking number is the wrong number to trust.**

### The design rule, and why one sweep gives two answers

If you try every 16-bit split, you get a real disagreement:

```text
   decades          e=3     e=4     e=5     e=6     e=7     e=8
   ────────  ────  ────    ────    ────    ────    ────    ────
        0.5   SNR  85.3    79.7    73.7    67.6    61.6    55.6
             dead   0.0%    0.0%    0.0%    0.0%    0.0%    0.0%
        8.0   SNR  80.5    79.6    73.7    67.6    61.4    55.7
             dead  46.7%   35.6%    9.2%    0.0%    0.0%    0.0%
```

**Under SNR, e=3 wins everywhere.** Under the count of dead values, e=3 loses nearly
half of a wide distribution. A *dead value* is a non-zero number that the format
rounds to zero.

**The disagreement has a cause, and the cause is the useful part.** SNR weights each
value by its **energy**, which is its square. In a distribution that spans eight
decades, almost all the energy is in the top decade. Think of counting money: a
few large bills hold almost all the value, and the pile of tiny coins barely
matters. Zeroing a value at $10^{-7}$ costs SNR almost nothing, because there was
almost nothing there. Counting dead values weights every element **equally**, like
counting coins by number instead of by value.

**Put together, the two scores give a rule.** Spend the *smallest* exponent that
reaches across your whole distribution. Then put every remaining bit into the
mantissa. The dead-value count sets a floor on the exponent. SNR says never go
above that floor.

The measured results: half a decade needs **e=3**, four decades needs **e=5**, and
eight decades needs **e=6**.

### Which is why both 16-bit formats exist

**Activations feeding a matmul** produce a weighted sum. So an error's effect grows
with the size of the value. SNR is the right score, and more mantissa is the right
answer. **That is FP16.**

**For gradients**, each element is one parameter's update. A gradient rounded to
zero means that parameter does not move at all. It does not matter that the
gradient was small. Small, steady updates are how most parameters learn anything.
Dead values are the right score, and more exponent is the right answer. **That is
BF16.**

> **Neither format is better.** Each is the best choice under a different loss
> function, meaning a different way of scoring the damage. The *role* the tensor
> plays chooses the loss function, not the tensor's statistics.

### The scale factor, and what it actually is

At 8 bits the problem is so severe that the formats barely work without scaling.
{{sec:9-practical-example}} finds that E4M3 (4 exponent bits, 3 mantissa bits)
scores **1.02e-01** relative error on weights. That is *worse* than E5M2's
4.53e-02, which seems to contradict what E4M3 was designed for.

**It is not a contradiction.** E4M3's smallest normal value is **1.56e-02**. These
weights have a standard deviation of 0.02. So most of the distribution falls into
E4M3's *subnormal* region. Subnormals are the very small numbers below the
smallest normal value, where the format runs out of exponent and loses precision.
**The format does not lack resolution. It lacks the range to place the
distribution where its resolution lives.**

Here is the fix. Divide every value by one constant so the distribution fills the
format's range. Then quantize, and multiply back afterwards. Now the designed
behaviour appears. E4M3 drops to **2.25e-02**, beating E5M2's **4.48e-02** on
weights. Meanwhile E5M2 zeroes only **0.21%** of gradients, against E4M3's
**42.94%**.

**So the division of labour in {{cite:micikevicius2022fp8}} (E4M3 for the forward
pass, E5M2 for gradients) is not just a habit. It is exactly that table, and it
only appears once the scale factor is present.**

### And that reframes the rest of the part

**An exponent field is a scale for each value, carried by every element. A scale
factor is an exponent for the whole tensor, carried once.** Suppose the values in a
tensor share most of their size information. Weights within one layer usually do.
Then giving every element its own exponent means paying again and again for
something that is nearly constant.

Push this to the end and you get **integer quantization: no exponent bits at all,
every bit in the mantissa, and one shared scale.**

> **So the interesting setting is not "how many bits per weight". It is "how many
> weights share one scale factor."** Every scheme in {{ch:q-int8-int4}} is a point
> on that axis. The bit-width everyone quotes is the less interesting half of the
> description.

## 5. Formal Explanation

### 5.1 The budget

Take $e$ exponent bits and $m$ mantissa bits, with a bias of $2^{e-1}-1$. (The
bias is a fixed offset that lets the exponent be negative.) Then:

$$ x_{\max} = (2 - 2^{-m})\,2^{\,2^{e}-2-\text{bias}}, \qquad x_{\min}^{\text{norm}} = 2^{\,1-\text{bias}}, \qquad x_{\min}^{\text{sub}} = 2^{\,1-\text{bias}-m} $$ (eq:format-is-a-budget)

Here $1 + e + m = B$ is fixed. **{{eq:format-is-a-budget}} is the whole design
space.** Range spans roughly $2^{2^{e}}$, and relative resolution is $2^{-m}$. Making
either one better makes the other worse.

The relative rounding error for a normal value is bounded by the *machine epsilon*,
the smallest relative gap the format can show:

$$ \frac{|x - Q(x)|}{|x|} \le 2^{-(m+1)} $$ (eq:relative-resolution)

**This is independent of $e$.** Resolution depends only on the mantissa. That is why
the two axes really are separate.

### 5.2 Underflow is not rounding

*Underflow* means a value is too small for the format. For $|x| < x_{\min}^{\text{sub}}/2$, we get $Q(x) = 0$ and

$$ \frac{|x - Q(x)|}{|x|} = 1 $$ (eq:underflow-is-not-error)

**{{eq:underflow-is-not-error}} is why the two failures need separate
bookkeeping.** Relative error tops out at 1. At that point it can no longer tell
"slightly wrong" from "gone". Yet the effects later on are completely different. A
matmul shrugs off a 1% error in one of its terms. It cannot recover a term that is
missing.

### 5.3 The two scores

$$ \text{SNR} = 10\log_{10}\frac{\sum_i x_i^2}{\sum_i (x_i - Q(x_i))^2}, \qquad \text{dead} = \frac{1}{N}\big|\{i : x_i \ne 0,\ Q(x_i) = 0\}\big| $$

SNR is **energy-weighted**: big values count more. Dead is **count-weighted**: every
value counts the same. Take a distribution whose sizes spread over $D$ decades,
roughly evenly on a $\log$ scale. Then

$$ \frac{\text{energy below } 10^{-k}}{\text{total energy}} \approx 10^{-2k} $$ (eq:energy-concentrates)

**{{eq:energy-concentrates}} is why the scores disagree.** At $k=4$, the values four
decades down hold $10^{-8}$ of the energy, but $1/D$ of the *count*. In plain words:
they hold almost none of the energy, but a fair share of the elements.

### 5.4 The design rule

$$ e^{*} = \min\{e : x_{\min}^{\text{sub}}(e, B-1-e) \le \min_i |x_i|\}, \qquad m^{*} = B - 1 - e^{*} $$ (eq:optimal-split)

**{{eq:optimal-split}} combines the two scores.** The constraint (reach every value)
comes from the dead count. The goal (as much mantissa as possible) comes from SNR.
The measured best splits follow directly from it: e=3 at half a decade, e=5 at four,
e=6 at eight.

### 5.5 Why the metric is a modelling choice

Let $g$ be whatever the next part of the computation does with the values. The
error that matters is $|g(x) - g(Q(x))|$, and

$$ g(x) = \textstyle\sum_i w_i x_i \;\Rightarrow\; \text{error} \propto \|x - Q(x)\|_2 \quad\text{(SNR)} $$

$$ g(x) = \text{"does parameter } i \text{ move?"} \;\Rightarrow\; \text{error} \propto \text{dead} $$ (eq:metric-picks-the-format)

**{{eq:metric-picks-the-format}} is the chapter's central claim.** The right format
follows from the tensor's *role* in the computation, not from its histogram (the
shape of its distribution). Two tensors with identical distributions can want
different formats.

### 5.6 A scale factor is an exponent, amortised

*Amortised* means its cost is spread over many values. You store $s = \max_i|x_i| / x_{\max}$ once and quantize $x/s$:

$$ \text{bits} = N \cdot (1 + e + m) + 32 \quad\text{versus}\quad N \cdot (1 + e' + m'),\ e' > e $$ (eq:scale-factor-as-exponent)

**{{eq:scale-factor-as-exponent}} shows the saving.** A shared scale costs 32 bits in
total. One extra exponent bit costs $N$ bits, one for each of the N values. For $N = 64$ the shared scale costs less than *half* an exponent bit per element. And it
does the same job, as long as the values inside the tensor do not spread too
widely.

The condition is exactly that:

$$ \frac{\max_i |x_i|}{\min_i |x_i|} \ \lesssim\ 2^{\,2^{e}} \quad \text{within the group sharing } s $$ (eq:scale-group-condition)

> **IMPORTANT:** {{eq:scale-group-condition}} is the heart of {{ch:q-int8-int4}}.
> The *group* is the set of values that share one scale, and so share the
> assumption. You can shrink the group from a whole tensor, to one channel, to 64
> weights. Each step makes the assumption easier to satisfy, at a storage cost of
> $32/N$ bits per weight.

### 5.7 Loss scaling is a manual exponent

You can multiply by $2^k$ before rounding and divide by it afterwards:

$$ Q_{\text{scaled}}(x) = 2^{-k}\,Q(2^{k}x) $$ (eq:loss-scaling)

This shifts the window of representable numbers by $k$ powers of two, without
changing the format. **{{eq:loss-scaling}} is {{eq:scale-factor-as-exponent}}
applied to gradients during training.** The measurement shows it working. FP16
underflow falls from **9.33%** at $k=0$ to **0.05%** at $k=8$ and **0.00%** at $k=16$.

**BF16 needs none of this at any $k$**, because it has enough exponent bits to begin
with. That is the whole reason BF16 replaced FP16 for training.

## 6. Mathematical Foundation

### 6.1 The FP16/BF16 ratio, worked

$$ \frac{x_{\max}^{\text{BF16}}}{x_{\max}^{\text{FP16}}} = \frac{(2-2^{-7})2^{127}}{(2-2^{-10})2^{15}} \approx 2^{112} \approx 5.2\times10^{33} $$

$$ \frac{\epsilon_{\text{BF16}}}{\epsilon_{\text{FP16}}} = \frac{2^{-8}}{2^{-11}} = 8 $$

**Three extra exponent bits bought $2^{112}$ of range and cost a factor of 8 in
resolution.** This lopsided trade is no coincidence. At first glance it looks balanced: range
is *exponential* in $e$, and resolution is exponential in $m$. But look closer.
Range is exponential in $2^e$, while resolution is exponential in $m$ alone.

$$ \text{range} \sim 2^{2^{e}}, \qquad \text{resolution} \sim 2^{-m} $$ (eq:double-exponential)

**{{eq:double-exponential}} explains why each exponent bit is so much more
"valuable" than a mantissa bit.** Range grows double-exponentially: each exponent
bit squares the range. So formats tend to use a small $e$. A couple of exponent
bits go a very long way, and after that the mantissa is the better buy.

### 6.2 Why 8 bits needs a scale and 16 does not

From {{eq:format-is-a-budget}}, an 8-bit format has at most $2^{2^{e}}$ of range,
with $7-e$ mantissa bits. At $e=4$, that is 5.1 decades of range and 3 mantissa
bits. A weight tensor with $\sigma = 0.02$ has sizes centred around $10^{-1.7}$.
That is **below E4M3's smallest normal value.** So the distribution sits in the
subnormal region. There, the step between neighbouring values is fixed at $1.95\times10^{-3}$, which is a tenth of the standard deviation.

$$ \frac{\text{step}}{\sigma} = \frac{1.95\times10^{-3}}{0.02} \approx 0.1 $$

**A step of a tenth of a standard deviation is a disaster.** It means the grid of
storable values is very coarse compared with the spread of the weights. It
explains the measured 1.02e-01 exactly. At 16 bits the same distribution sits
comfortably in the normal range of every split. That is why nobody scales FP16
weights.

> **MATH NOTE:** {{eq:relative-resolution}} limits the error only for *normal*
> values. In the subnormal region the step is a fixed size, not a fixed fraction.
> So relative error grows without limit as $|x| \to 0$. Most surprises blamed on
> "FP8 being lossy" are really this. The distribution was in the subnormals, and a
> scale factor moves it out.

### 6.3 Precision as a scaling-law term

A *scaling law* is a formula for how a model's quality changes with its size and
training. {{cite:kumar2024precisionscaling}} makes precision a variable in that law,
rather than an implementation detail. Two consequences are worth stating early:

1. Training at lower precision **reduces the effective parameter count**. A
   low-precision model of size $N$ behaves like a smaller full-precision one.
2. **The damage from quantizing after training grows with the number of
   pretraining tokens.** Past a certain point, more pretraining makes a model
   *worse* once you quantize it.

**The second point goes against the usual intuition.** {{ch:q-theory}} develops it.
Its practical form: you validate a quantization recipe on a **checkpoint** (one
saved state of one model), not on an architecture.

## 7. Internal Mechanics

```mermaid {#fig:format-budget caption="A fixed bit budget and the two things it can buy. Range is double-exponential in the exponent width (eq:double-exponential), so a few exponent bits go a long way; resolution is exponential in the mantissa width. A per-tensor scale factor is a third option that buys range without spending per-value bits (eq:scale-factor-as-exponent), which is why every 8-bit scheme has one and no 16-bit scheme needs one."}
flowchart TB
    B["B bits per value"] --> E["exponent: e bits"]
    B --> M["mantissa: m bits"]
    E -->|"range ~ 2^(2^e)"| R["reaches small values"]
    M -->|"resolution ~ 2^-m"| P["locates them precisely"]
    R --> D{{"dead values?<br/>count-weighted"}}
    P --> S{{"rounding error?<br/>energy-weighted"}}
    D -->|"sets a FLOOR on e"| RULE["eq:optimal-split"]
    S -->|"says never exceed it"| RULE
    SC[("per-tensor scale:<br/>32 bits, shared")] -->|"buys range<br/>off-budget"| R
```

### 7.1 The formats, and what each is for

| Format | Split | Designed for | Because |
|---|---|---|---|
| FP32 | 8/23 | anything | 83 decades and 24-bit resolution; no trade needed |
| TF32 | 8/10 | matmul accumulation | FP32 range, FP16-ish resolution, hardware-native |
| FP16 | 5/10 | activations, weights | resolution matters, range is known |
| BF16 | 8/7 | gradients, general training | range unknown; underflow is unacceptable |
| FP8 E4M3 | 4/3 | forward pass | resolution-leaning half of the FP8 pair |
| FP8 E5M2 | 5/2 | backward pass | range-leaning half |
| INT8/INT4 | 0/$m$ | stored weights | $e=0$; the scale factor does all the range work |

**The last row is the point of the table.** Integer quantization is not a different
kind of thing from floating point. It is the $e = 0$ corner of the same design
space. All the range work is handed to a shared scale.

### 7.2 What to check when a format "does not work"

1. **Is the distribution in the subnormals?** Compare $\min|x|$ against $x_{\min}^{\text{norm}}$. This is the most common cause, and a scale factor fixes it.
2. **Are values being zeroed?** Count them. Do not guess from relative error, which
   tops out at 1 ({{eq:underflow-is-not-error}}).
3. **Are values being clipped at the top?** This is rarer. It shows up as a hard
   ceiling, not as noise.
4. **Is the failure energy-weighted or count-weighted?** See
   {{eq:metric-picks-the-format}}. The answer tells you which way to move the split.

### 7.3 Accumulation precision is a separate decision

**Storage precision and accumulation precision are independent.** Storage precision
is how numbers are kept in memory. Accumulation precision is how the running total
is kept while you add them up. Mixing the two up causes real bugs. A matmul may
read FP8 inputs and accumulate in FP32. That is what tensor cores (the matrix units
on a GPU) do. The product of two 8-bit values needs more than 8 bits to represent,
and summing thousands of them needs more still.

$$ \text{Var}\big[\textstyle\sum_{i=1}^{K} \epsilon_i\big] = K\,\text{Var}[\epsilon] $$ (eq:accumulation-error)

**{{eq:accumulation-error}} says accumulation error grows as $\sqrt{K}$**, where K is
the number of terms added. So a long sum in low precision is a different failure
from lossy storage. That is why "we quantized to 8 bits" almost always refers to
storage.

## 8. Implementation

```python {tier=A name=format-is-a-budget}
"""Every float format is one bit budget split two ways.

A format with B bits spends some on the EXPONENT, which buys dynamic range, and
the rest on the MANTISSA, which buys resolution. Nothing else is available. FP16
and BF16 are both 16 bits and differ only in where the line is drawn, and every
consequence people attribute to them follows from that line
(eq:format-is-a-budget).

This listing implements the rounding for each format directly, so the numbers
come from the arithmetic rather than from a table, and then applies them to two
distributions with very different shapes -- transformer weights, which are tightly
clustered, and gradients, which span many orders of magnitude.
"""
import numpy as np

rng = np.random.default_rng(229)


def fp_round(x, e_bits, m_bits):
    """Round to the nearest value representable with `e_bits` of exponent and
    `m_bits` of mantissa. Subnormals fall out of clamping the exponent at its
    minimum, which is exactly what the hardware does."""
    bias = 2 ** (e_bits - 1) - 1
    emin, emax = 1 - bias, (2 ** e_bits - 2) - bias
    maxval = (2.0 - 2.0 ** (-m_bits)) * 2.0 ** emax
    ax = np.abs(x)
    safe = np.where(ax > 0, ax, 1.0)
    e = np.clip(np.floor(np.log2(safe)), emin, emax)
    step = 2.0 ** (e - m_bits)
    q = np.round(x / step) * step
    q = np.clip(q, -maxval, maxval)
    return np.where(ax > 0, q, 0.0)


def int_round(x, bits):
    """Symmetric per-tensor integer quantization, for contrast: a FIXED step
    everywhere rather than a step that scales with magnitude."""
    qmax = 2 ** (bits - 1) - 1
    s = np.max(np.abs(x)) / qmax
    return np.clip(np.round(x / s), -qmax, qmax) * s


FORMATS = [
    ("FP32", 8, 23), ("FP16", 5, 10), ("BF16", 8, 7),
    ("FP8 E4M3", 4, 3), ("FP8 E5M2", 5, 2),
]


def describe(e_bits, m_bits):
    bias = 2 ** (e_bits - 1) - 1
    emin, emax = 1 - bias, (2 ** e_bits - 2) - bias
    return ((2.0 - 2.0 ** (-m_bits)) * 2.0 ** emax,      # largest normal
            2.0 ** emin,                                  # smallest normal
            2.0 ** (emin - m_bits))                       # smallest subnormal


print("What each format can represent, from the exponent/mantissa split alone.\n")
print(f"{'format':>10}{'bits':>6}{'exp':>5}{'man':>5}{'largest':>12}"
      f"{'smallest':>12}{'smallest':>12}{'decades of':>12}")
print(f"{'':>10}{'':>6}{'':>5}{'':>5}{'normal':>12}{'normal':>12}"
      f"{'subnormal':>12}{'range':>12}")
print("-" * 74)
for name, e, m in FORMATS:
    hi, lo, sub = describe(e, m)
    print(f"{name:>10}{1+e+m:>6}{e:>5}{m:>5}{hi:>12.2e}{lo:>12.2e}"
          f"{sub:>12.2e}{np.log10(hi/sub):>12.1f}")

W = rng.normal(0, 0.02, size=200000)                      # transformer weights
G = rng.normal(0, 1.0, size=200000) * 10.0 ** rng.uniform(-8, 0, size=200000)

print("\n\nApplied to two real distribution shapes.\n")
print(f"{'':>16}{'TRANSFORMER WEIGHTS  N(0, 0.02)':>30}"
      f"{'GRADIENTS  spanning 1e-8 to 1':>30}")
print(f"{'format':>16}{'rel err':>12}{'zeroed':>10}{'over':>8}"
      f"{'rel err':>12}{'zeroed':>10}{'over':>8}")
print("-" * 76)


def report(q, x, maxval=np.inf):
    nz = x != 0
    rel = float(np.mean(np.abs(q[nz] - x[nz]) / np.abs(x[nz])))
    zeroed = float(np.mean((q == 0) & nz))          # fell below the format
    over = float(np.mean(np.abs(x) > maxval))        # rose above it
    return rel, zeroed, over


def scaled(x, e_bits, m_bits):
    """What real FP8 does: divide by a per-tensor scale so the distribution
    uses the format's range, quantize, multiply back. The scale is stored
    alongside in higher precision and is part of the format in practice."""
    hi = describe(e_bits, m_bits)[0]
    s = np.max(np.abs(x)) / hi
    return fp_round(x / s, e_bits, m_bits) * s


rows = {}


def line(name, a, b):
    rows[name] = (a, b)
    print(f"{name:>16}{a[0]:>12.2e}{a[1]:>10.2%}{a[2]:>8.2%}"
          f"{b[0]:>12.2e}{b[1]:>10.2%}{b[2]:>8.2%}")


for name, e, m in FORMATS:
    hi = describe(e, m)[0]
    line(name, report(fp_round(W, e, m), W, hi),
         report(fp_round(G, e, m), G, hi))

print(f"{'':>16}{'--- with a per-tensor scale factor ---':>70}")
for name, e, m in FORMATS[3:]:
    line(name + " +scale", report(scaled(W, e, m), W), report(scaled(G, e, m), G))
line("INT8 +scale", report(int_round(W, 8), W), report(int_round(G, 8), G))

print("\n\nLoss scaling: what multiplying by a constant before rounding buys.\n")
print(f"{'scale':>10}{'FP16 zeroed':>14}{'BF16 zeroed':>14}"
      f"{'FP16 rel err':>15}")
print("-" * 53)
for k in (0, 8, 16, 24):
    s = 2.0 ** k
    f16 = report(fp_round(G * s, 5, 10) / s, G)
    b16 = report(fp_round(G * s, 8, 7) / s, G)
    print(f"{'2^' + str(k):>10}{f16[1]:>14.2%}{b16[1]:>14.2%}{f16[0]:>15.2e}")

w16, wbf = rows["FP16"][0], rows["BF16"][0]
g16, gbf = rows["FP16"][1], rows["BF16"][1]
e4, e5 = rows["FP8 E4M3"], rows["FP8 E5M2"]
e4s, e5s = rows["FP8 E4M3 +scale"], rows["FP8 E5M2 +scale"]
i8s = rows["INT8 +scale"]
print(f"""
The first table is the whole design space in one sentence: at equal total width,
every bit given to the exponent is a bit taken from the mantissa. FP16 and BF16
are both 16 bits. FP16 spends 5 on the exponent and 10 on the mantissa; BF16
spends 8 and 7. Everything else in that table follows -- BF16 reaches
{describe(8,7)[0]/describe(5,10)[0]:.0f}x higher at the top and far lower at the
bottom, and pays {2**(10-7):.0f}x coarser resolution for it
(eq:format-is-a-budget).

The second table shows that the trade is not settled in the abstract. It is
settled by the DISTRIBUTION you intend to store.

On transformer weights -- tightly clustered, spanning a few decades -- FP16's
extra mantissa bits win: {w16[0]:.2e} against BF16's {wbf[0]:.2e}, about
{wbf[0]/w16[0]:.0f}x better, with neither format losing a value. The range BF16
bought is range this distribution never uses.

On gradients spanning eight decades the ranking reverses, and it reverses in the
column that matters rather than the one you were watching. FP16 silently zeroes
{g16[1]:.1%} of them; BF16 zeroes {gbf[1]:.1%}. FP16's relative error on the
survivors is still the better number and it is the wrong number, because a
gradient rounded to zero is not imprecise -- it is ABSENT, and the parameter it
belonged to receives no update at all (eq:underflow-is-not-error).

That distinction is the most useful idea in the chapter and it generalises past
floats. Resolution failures degrade every value slightly and the process usually
absorbs them. Range failures remove some values completely, and nothing
downstream can tell a value that rounded to zero from a value that was zero.

Now the block with the scale factors, which changes the reading of the two FP8
rows above it entirely.

Unscaled, E4M3 is WORSE than E5M2 on weights: {e4[0][0]:.2e} against
{e5[0][0]:.2e}. That looks like a contradiction of its design and it is not.
E4M3's smallest normal value is {describe(4,3)[1]:.2e}, and these weights have a
standard deviation of 0.02, so most of the distribution falls into E4M3's
subnormal region where the step size is fixed and coarse. The format does not lack
resolution; it lacks the RANGE to place this distribution where its resolution
lives.

Give each format a single per-tensor scale factor -- divide by a constant so the
distribution fills the format's range, quantize, multiply back -- and the designed
behaviour appears. E4M3 goes from {e4[0][0]:.2e} to {e4s[0][0]:.2e} on weights,
now beating E5M2's {e5s[0][0]:.2e}. On gradients E5M2 zeroes {e5s[1][1]:.2%}
against E4M3's {e4s[1][1]:.1%}.

So the division of labour cite:micikevicius2022fp8 specifies -- E4M3 for weights
and activations, E5M2 for gradients -- is not a convention. It is this table, and
it only appears once the scale factor is present.

Which is the practical lesson: at 8 bits, the scale factor is not an
implementation detail, it is part of the format. Eight bits is not enough to
carry both the location of a distribution and its shape, so the location is
factored out and stored separately at higher precision. Every scheme in the
chapters that follow is an argument about how FINELY to factor it out -- per
tensor, per channel, per block of 64 weights -- and that granularity choice
matters more than the bit-width people quote.

The INT8 row makes the same point from the other side. Integer quantization has no
exponent field at all, so its steps are uniform rather than log-spaced. With a
scale factor it reaches {i8s[0][0]:.2e} on weights against E4M3's
{e4s[0][0]:.2e}: an 8-bit FLOAT beats an 8-bit INTEGER on a bell-shaped
distribution, because log-spaced steps put resolution where a bell curve puts its
mass. On the eight-decade gradients it zeroes {i8s[1][1]:.1%}, because one uniform
step cannot serve eight decades at any scale.

The last table is the historical footnote that turns out to be the clearest
demonstration in the listing. Loss scaling multiplies gradients by a large
constant before storing them in FP16 and divides afterwards, and underflow falls
from {g16[1]:.1%} toward nothing as the constant grows.

That is a manual exponent adjustment, applied because the format's own exponent
field is too small. BF16 needs none of it at any scale.
cite:micikevicius2018mixed introduced loss scaling as a necessary part of FP16
training; BF16 removed the need by moving the bits; cite:micikevicius2022fp8 then
encoded the same lesson into two formats rather than into the training loop. One
idea, learned three times, each time pushed further down the stack.""")
```

The first listing takes the formats as given. The second asks where the line
between exponent and mantissa should go.

```python {tier=A name=optimal-split}
"""Where should the line between exponent and mantissa go?

The previous listing took the existing formats as given. This one asks the design
question directly: at a fixed total width, sweep every possible split and measure
which one wins.

The interesting part is that the sweep gives two different answers depending on
how you score it, and the disagreement is not a flaw in the experiment -- it is
the reason more than one format exists (eq:metric-picks-the-format). Then it asks
a second question that matters more in practice: what happens to the whole
picture once a per-tensor scale factor is allowed?
"""
import numpy as np

rng = np.random.default_rng(233)
N = 120000


def fp_round(x, e_bits, m_bits):
    bias = 2 ** (e_bits - 1) - 1
    emin, emax = 1 - bias, (2 ** e_bits - 2) - bias
    maxval = (2.0 - 2.0 ** (-m_bits)) * 2.0 ** emax
    ax = np.abs(x)
    safe = np.where(ax > 0, ax, 1.0)
    e = np.clip(np.floor(np.log2(safe)), emin, emax)
    step = 2.0 ** (e - m_bits)
    q = np.clip(np.round(x / step) * step, -maxval, maxval)
    return np.where(ax > 0, q, 0.0)


def int_round(x, bits):
    qmax = 2 ** (bits - 1) - 1
    s = np.max(np.abs(x)) / qmax
    return np.clip(np.round(x / s), -qmax, qmax) * s


def snr_db(x, q):
    """Weights every value by its ENERGY, so large values dominate and small
    ones are nearly free to lose."""
    err = np.sum((x - q) ** 2)
    return float(10 * np.log10(np.sum(x ** 2) / max(err, 1e-300)))


def dead(x, q):
    """Fraction of nonzero values that rounded to zero -- values the format
    could not reach at all, weighted equally regardless of magnitude."""
    nz = x != 0
    return float(np.mean((q[nz] == 0)))


def dist(decades):
    """Values spanning `decades` orders of magnitude below the largest."""
    mag = 10.0 ** rng.uniform(-decades, 0, size=N)
    return rng.normal(0, 1, size=N) * mag


TOTAL = 16
E_RANGE = (3, 4, 5, 6, 7, 8, 9, 10)
DECADES = (0.5, 1, 2, 4, 8)

print("Fixed budget of 16 bits: 1 sign, e exponent, 15 - e mantissa.")
print("Two scores, because they disagree. SNR in dB (higher better) weights by")
print("energy. 'dead' is the share of values the format cannot reach at all,")
print("and its 'best' column is the SMALLEST exponent that loses nothing.")
print()
print(f"{'decades':>9}{'':>6}" + "".join(f"{'e=' + str(e):>9}" for e in E_RANGE)
      + f"{'best':>7}")
print("-" * 94)

best_snr, best_dead, tab = {}, {}, {}
for d in DECADES:
    x = dist(d)
    qs = [fp_round(x, e, TOTAL - 1 - e) for e in E_RANGE]
    sn = [snr_db(x, q) for q in qs]
    dd = [dead(x, q) for q in qs]
    best_snr[d] = E_RANGE[int(np.argmax(sn))]
    ok = [e for e, v in zip(E_RANGE, dd) if v < 5e-4]
    best_dead[d] = ok[0] if ok else E_RANGE[int(np.argmin(dd))]
    tab[d] = (sn, dd)
    print(f"{d:>9.1f}{'SNR':>6}" + "".join(f"{v:>9.1f}" for v in sn)
          + f"{'e=' + str(best_snr[d]):>7}")
    print(f"{'':>9}{'dead':>6}" + "".join(f"{v:>9.1%}" for v in dd)
          + f"{'e=' + str(best_dead[d]):>7}")

print()
print()
print("Same question at 8 bits, with and without a per-tensor scale factor.")
print()
E8 = (2, 3, 4, 5, 6)
print(f"{'decades':>9}{'':>6}" + "".join(f"{'e=' + str(e):>9}" for e in E8)
      + f"{'INT8':>9}{'best':>7}")
print("-" * 70)

raw8, sc8 = {}, {}
for d in DECADES:
    x = dist(d)
    raw = [snr_db(x, fp_round(x, e, 7 - e)) for e in E8]
    sc = []
    for e in E8:
        hi = (2.0 - 2.0 ** -(7 - e)) * 2.0 ** ((2 ** e - 2) - (2 ** (e - 1) - 1))
        ss = np.max(np.abs(x)) / hi
        sc.append(snr_db(x, fp_round(x / ss, e, 7 - e) * ss))
    i8 = snr_db(x, int_round(x, 8))
    raw8[d], sc8[d] = (raw, i8), sc
    print(f"{d:>9.1f}{'raw':>6}" + "".join(f"{v:>9.1f}" for v in raw)
          + f"{i8:>9.1f}" + f"{'e=' + str(E8[int(np.argmax(raw))]):>7}")
    print(f"{'':>9}{'+sc':>6}" + "".join(f"{v:>9.1f}" for v in sc)
          + f"{i8:>9.1f}" + f"{'e=' + str(E8[int(np.argmax(sc))]):>7}")

s_lo, d_lo = tab[0.5]
s_hi, d_hi = tab[8]
print(f"""
Read the 16-bit table one row-pair at a time and the two scores disagree
completely.

Under SNR, e=3 wins at EVERY dynamic range -- {s_lo[0]:.1f} dB at half a decade
and {s_hi[0]:.1f} dB at eight decades, against e=8's {s_hi[5]:.1f} dB. More
mantissa always wins, no matter how much range the distribution spans.

Under the dead-value count, the picture is a hard constraint rather than a
ranking. At half a decade every split reaches everything, so e={best_dead[0.5]}
suffices. At four decades you need e={best_dead[4]}, and at eight you need
e={best_dead[8]}. Below that threshold the losses are not marginal: e=3 cannot
reach {d_hi[0]:.1%} of the eight-decade values and e=4 cannot reach
{d_hi[1]:.1%}.

Both numbers are correct, and the reason they disagree is worth more than either
of them. SNR is an ENERGY-weighted score, and in a distribution spanning eight
decades essentially all the energy sits in the top decade. Zeroing a value at
1e-7 costs SNR almost nothing, because there was almost nothing there to lose.
Counting dead values weights every element EQUALLY, so the same rounding is a
total loss.

Put the two together and they are not really in conflict -- they compose into a
design rule. Spend the SMALLEST exponent that reaches your distribution, then put
every remaining bit in the mantissa (eq:optimal-split). The dead-value row sets
the floor; the SNR row says never exceed it.

What that rule needs is knowledge of the distribution's dynamic range, and whether
you have it is the actual difference between the formats. FP16's e=5 is the right
answer if you know your values span a few decades. BF16's e=8 is the right answer
if you do not know, or if the range varies between tensors and you want one format
for all of them.

And which score matters downstream decides how much risk the floor carries
(eq:metric-picks-the-format).

For an activation tensor feeding a matmul, the output is a weighted sum, so an
error's effect is roughly proportional to its magnitude -- SNR is the right score,
and more mantissa is the right answer. That is FP16.

For a gradient tensor, every element is the update for one parameter. A gradient
rounded to zero means that parameter does not move, and it does not matter that
the gradient was small -- over many steps, small consistent updates are how most
parameters learn anything. Dead values are the right score, and more exponent is
the right answer. That is BF16.

So the two 16-bit formats are not a historical accident and neither is better.
They are optimal under two different loss functions, and the loss function is
chosen by the tensor's role rather than by its statistics.

The 8-bit table then makes the practical point that governs the rest of
{{part:15}}.

Compare each raw row against the +sc row below it. At eight decades the best raw
split reaches {max(raw8[8][0]):.1f} dB; with a single per-tensor scale factor the
best reaches {max(sc8[8]):.1f} dB. One number, stored once for the whole tensor,
is worth more than any redistribution of the per-value bits.

The reason is that an exponent field is a PER-VALUE scale, carried by every
element. A scale factor is a PER-TENSOR exponent, carried once. If the values in a
tensor share most of their magnitude information -- and weights within one layer
usually do -- then an exponent field per element pays repeatedly for something
nearly constant.

Push that to its conclusion and you get integer quantization: no exponent bits at
all, every bit in the mantissa, one shared scale. The INT8 column is competitive
at low dynamic range ({raw8[0.5][1]:.1f} dB against the best float's
{max(raw8[0.5][0]):.1f}) and falls behind as the range widens, which is exactly
what that reading predicts.

And it reframes the question the next chapters answer. The interesting parameter
is not "how many bits per weight" but "how many weights share a scale factor". A
tensor-wide scale is free and assumes the whole tensor has one dynamic range. A
per-channel or per-64-weight scale costs a little storage and assumes much less.
Every INT4 and INT8 scheme in {{ch:q-int8-int4}} is a position on that axis, and
the bit-width everyone quotes is the less interesting half of the
specification.""")
```

## 9. Practical Example

**The design space, worked out from the split alone.** FP32 covers 83.4 decades,
FP16 12.0, BF16 78.6, FP8 E4M3 5.1 and FP8 E5M2 9.6. **BF16 reaches $5.2\times10^{33}$ times higher than FP16 at the top, and pays 8× in resolution.** Those are
three extra exponent bits at work, as {{eq:double-exponential}} predicts.

**The data settles the trade.** On transformer weights, FP16 has **1.79e-04**
relative error against BF16's **1.41e-03**, and neither loses a value. On gradients
spanning eight decades, FP16 **zeroes 9.33%** and BF16 zeroes none. Even so, FP16's
error on the values that survive is still better.

> **IMPORTANT:** The better-looking number is the wrong number.
> {{eq:underflow-is-not-error}} explains why. A gradient rounded to zero is not
> imprecise; it is **absent**, and the parameter it belonged to does not move.

**The design sweep gives two answers.** Under SNR, e=3 wins at every dynamic range:
**85.3 dB** at half a decade and **80.5** at eight, against 55.7 for e=8. Under the
dead-value count, e=3 loses **46.7%** of an eight-decade distribution, e=4 loses
**35.6%**, and e=5 loses **9.2%**.

**{{eq:energy-concentrates}} explains the disagreement.** In a wide distribution,
almost all the energy is in the top decade. **Combine the two scores through
{{eq:optimal-split}}** and you get the answer. e=3 is enough at half a decade,
**e=5** is needed at four, and **e=6** at eight.

**That is why both 16-bit formats exist.** Look at {{eq:metric-picks-the-format}}.
Activations feed weighted sums, so SNR is the right score and FP16's longer
mantissa wins. Gradients are updates to single parameters, so dead values are the
right score and BF16's longer exponent wins. **Neither format is better. Each is
best under a different loss function, and the tensor's role picks the loss
function.**

**At 8 bits, the scale factor becomes part of the format.** Without scaling, E4M3
scores **1.02e-01** on weights. That is *worse* than E5M2's 4.53e-02. The reason:
E4M3's smallest normal value is 1.56e-02, and the weights have σ = 0.02. That puts
the distribution in the subnormals, where the step is a tenth of a standard
deviation.

**Add one scale for the whole tensor and the intended design appears.** E4M3 drops
to **2.25e-02**, beating E5M2's **4.48e-02** on weights. Meanwhile E5M2 zeroes
**0.21%** of gradients, against E4M3's **42.94%**. The division of labour in
{{cite:micikevicius2022fp8}} is exactly that table.

**The scale factor is worth more than the bits.** At eight decades, the best 8-bit
split reaches **34.4 dB** without scaling and **37.4 dB** with it. As
{{eq:scale-factor-as-exponent}} shows, 32 bits shared by everyone beats
reshuffling $N$ bits. **An 8-bit float also beats an 8-bit integer on a bell curve**
(2.25e-02 against **4.38e-02**). The float's steps are spaced on a log scale, so they
are fine near zero and coarse far away. That puts the resolution where a bell curve
puts most of its values.

**Finally, loss scaling acts as a manual exponent.** FP16 gradient underflow falls
**9.33% → 0.05% → 0.00%** at scales $2^0, 2^8, 2^{16}$. BF16 needs none of it.
{{cite:micikevicius2018mixed}} introduced loss scaling because FP16 training needed
it. BF16 removed the need by moving bits from mantissa to exponent. Then
{{cite:micikevicius2022fp8}} built the same lesson into two formats. **The field
learned one idea three times, each time pushing it deeper into the hardware.**

## 10. Production Considerations

**Use BF16 for training** unless you have a specific reason not to. It removes the
need for loss scaling and a whole class of underflow bugs.

**Check the subnormal boundary before you blame a format.** Compare $\min|x|$
against $x_{\min}^{\text{norm}}$. This is the most common cause of "FP8 is lossy".

**Count dead values. Do not guess them from relative error**, which tops out at 1.

**Treat the scale factor as part of any 8-bit format**, never as an optional
optimisation.

**Keep accumulation in FP32** unless you have measured that something else is safe
({{eq:accumulation-error}}).

**Record the format of every stored tensor**, including the KV cache (the stored
keys and values from earlier tokens). Mixed assumptions across a pipeline are a
repeated source of silent loss of quality.

**Do not assume a quantization result carries over to another checkpoint**
({{cite:kumar2024precisionscaling}}). {{ch:q-theory}} develops this.

## 11. Common Mistakes

**Comparing formats by bit-width** instead of by how they split the bits.

**Using relative error as the only metric**, so that underflow stays invisible.

**Assuming FP8 works like FP16 with fewer bits.** Without a scale factor, it does
not work at all on typical weights.

**Mixing up storage precision and accumulation precision.**

**Applying loss scaling under BF16**, where it does nothing.

**Choosing a format from a tensor's histogram** instead of from its role
({{eq:metric-picks-the-format}}).

**Quoting "4-bit" without the group size**, which is the half of the description
that matters more.

## 12. Failure Modes

**Training loss stops improving under FP16.** Cause: gradient underflow
({{eq:underflow-is-not-error}}). Fix: loss scaling, or switch to BF16.

**FP8 weights are far worse than expected.** Cause: the distribution sits in the
subnormal region. Fix: a per-tensor scale.

**Quality is fine on average but broken on rare inputs.** Cause: an energy-weighted
metric hid a count-weighted failure.

**Long sums lose accuracy even though storage precision is enough.** Cause:
{{eq:accumulation-error}}.

**A format that worked on one checkpoint fails on the next one.** Cause:
{{cite:kumar2024precisionscaling}}. Robustness belongs to the checkpoint, not to the
architecture.

**Values clipped at the top of the range, showing up as saturated outputs.** Cause:
the scale factor was computed on data that did not represent real use.

## 13. Alternatives

| Alternative | Trades | When |
|---|---|---|
| FP32 everywhere | 2× memory, 2× bandwidth | numerical debugging, small models |
| BF16 | resolution | training; the default |
| FP16 + loss scaling | operational complexity | hardware without BF16 |
| TF32 | resolution | matmul on hardware that offers it |
| FP8 with per-tensor scale | resolution, calibration | inference on supporting hardware |
| INT8/INT4 with group scales | range flexibility | storage; {{ch:q-int8-int4}} |
| stochastic rounding | determinism | very low precision accumulation |

"Trades" means what you give up. "When" means when it is the right choice.

**The last row deserves a mention it rarely gets.** Round-to-nearest is *biased*
when you round the same kind of value again and again, as happens during
accumulation. The small errors all lean the same way and pile up. *Stochastic
rounding* rounds up or down at random, with odds set by how close the value is to
each neighbour. That removes the bias, but you lose exact reproducibility. It
matters most exactly where {{eq:accumulation-error}} hurts.

## 14. Evaluation

**Report the format's split, not just its width.**

**Always report both an energy-weighted error and a count-weighted error.**

**Report the scale granularity** (how many values share one scale) for any format
below 16 bits.

**Report accumulation precision separately from storage precision.**

**Report the checkpoint**, not just the architecture, for any quantization result.

## 15. Advanced Concepts

**Integer quantization is the $e=0$ corner.** {{maturity:ESTABLISHED}} Treat
integers and floats as one design space, not two separate families. Then the
choices in {{ch:q-int8-int4}} make sense: the group size is where the range went.

**Microscaling formats.** {{maturity:EMERGING}} These formats build a small shared
exponent into their block structure. For example, one scale per 32 elements is
stored inside the format rather than next to it. They are
{{eq:scale-factor-as-exponent}} taken to its logical end, and they are starting to
appear in hardware.

**Stochastic rounding.** {{maturity:MATURE}} It stays unbiased under repeated
rounding. That matters for low-precision accumulation and for optimiser states. It
is used less than it should be, because it breaks reproducibility.

**Precision in the scaling law.** {{maturity:EMERGING}}
{{cite:kumar2024precisionscaling}} treats low-precision training as a reduction in
effective parameters. That turns "which precision?" into a term in the compute
budget, rather than a choice you make only at deployment.

**Outliers as a range problem.** {{maturity:MATURE}} An *outlier* is a value far
larger than the rest. {{cite:dettmers2022int8}} found "emergent features": a few
coordinates in large models that take huge values. In this chapter's terms, they
break {{eq:scale-group-condition}}. A few coordinates blow up the group's dynamic
range and force the shared scale to cover a range it cannot.
**{{ch:q-int8-int4}} is mostly about that one inequality.**

## 16. Connection to Previous Chapters

In {{ch:ft-qlora-peft}}, {{eq:training-memory}} has $b_w$ as a free setting. This
chapter says what values it can take and what each one costs.
{{ch:dl-optimizers}} explains why gradients and weights have different dynamic
ranges. {{eq:metric-picks-the-format}} turns that difference into different formats.
{{ch:math-random-vars}} supplies the distributions.

Looking forward: {{ch:q-theory}} asks why the resulting errors are bearable at all.
{{ch:q-int8-int4}} is {{eq:scale-group-condition}} put into practice.
{{ch:q-memory-math}} uses {{eq:format-is-a-budget}} to answer "will it fit?".
{{ch:q-activation-kv}} applies all of it to tensors whose statistics come from the
input data rather than from training.

## 17. Exercises

1. Using {{eq:format-is-a-budget}}, work out $x_{\max}$, $x_{\min}^{\text{norm}}$ and $x_{\min}^{\text{sub}}$ for
   E4M3 and E5M2. Check your answers against the listing.
2. A tensor has $\sigma = 0.02$ and $\max|x| = 0.15$. Which of FP16, BF16, E4M3 and
   E5M2 need a scale factor, and why?
3. Using {{eq:double-exponential}}, compute how much range one more exponent bit
   buys at $e=4$ and at $e=8$. Why are the answers so different?
4. Using {{eq:scale-factor-as-exponent}}, find the group size at which a shared
   32-bit scale costs the same as one extra bit per element.
5. In `format-is-a-budget`, add a distribution with $\sigma = 10^{-4}$. Which
   formats need a scale now?
6. In `optimal-split`, change the dead-value rule. Count values that lose more than
   50% of their size, not only values that become exactly zero. Does the design
   rule change?
7. Explain why an 8-bit float beat an 8-bit integer on the weight distribution.
   Explain why it would lose on a uniform distribution.
8. Derive {{eq:accumulation-error}}. Estimate how wide the accumulator must be for
   a $K = 4096$ sum of FP8 products.

## 18. Interview Questions

1. FP16 and BF16 are both 16 bits. What is the difference, and what follows from
   it?
2. Why is a value rounded to zero a different problem from a value rounded a little
   wrong?
3. Your FP16 training run stalls. What do you check?
4. Why does BF16 not need loss scaling?
5. Why do both E4M3 and E5M2 exist?
6. Your FP8 weights are far worse than your FP8 activations. What is the likely
   cause?
7. What is a scale factor, in terms of information?
8. Why is integer quantization part of the same design space as floating point?
9. What is the difference between storage precision and accumulation precision?
10. Why is "4-bit" an incomplete description?

## 19. Research Questions

1. {{eq:optimal-split}} assumes you know the distribution's range. How well can you
   predict it for each tensor before training? What would choosing a format per
   tensor buy you?
2. Microscaling formats put the scale inside each block. What is the best block
   size, given a tensor's internal dynamic range? Does it match the sizes that
   hardware makers have chosen?
3. {{eq:metric-picks-the-format}} argues that the format follows from the tensor's
   role. Could software work out that role automatically from the computation
   graph?
4. Stochastic rounding is unbiased but not reproducible. Is there a version that
   gives the same result for the same random seed, keeping both the lack of bias
   and the ease of debugging?
5. {{cite:kumar2024precisionscaling}} makes precision a term in the scaling law.
   What does the compute-optimal precision look like if you include the cost of
   running the model (inference), not only the cost of training it?

## 20. Chapter Summary

**A numeric format has one design decision**: how to split a fixed bit budget
between the exponent, which buys range, and the mantissa, which buys resolution
({{eq:format-is-a-budget}}). FP16 and BF16 are both 16 bits. BF16's three extra
exponent bits buy **$5.2\times10^{33}$** of range and cost a factor of **8** in
resolution. That is because {{eq:double-exponential}} makes range double-exponential
in
$e$.

**Range failures and resolution failures are different failures.** FP16 gave **8×
better** relative error on weights, yet **silently zeroed 9.33%** of gradients.
{{eq:underflow-is-not-error}} explains it. A zeroed gradient is not imprecise; it is
absent. Relative error stops at 1 instead of reporting the loss.

**Trying every split gives two answers that disagree.** SNR picks **e=3
everywhere**. The dead-value count needs **e=5** at four decades and **e=6** at
eight. {{eq:energy-concentrates}} explains why: nearly all the energy sits in the top
decade. {{eq:optimal-split}} combines the two: **use the smallest exponent that
reaches your whole distribution, then put everything else in the mantissa.**

**That is why both 16-bit formats exist and neither is better.** See
{{eq:metric-picks-the-format}}. Activations feed weighted sums, so SNR is the right
score and FP16 wins. Gradients are updates to single parameters, so dead values are
the right score and BF16 wins. **The format follows from the tensor's role, not
from its histogram.**

**At 8 bits, the scale factor is part of the format.** Unscaled E4M3 scored
**1.02e-01** on weights, worse than E5M2. The reason: the distribution sat in its
subnormals, at a step of a tenth of a standard deviation. **With scaling, E4M3
reaches 2.25e-02 and beats E5M2.** Meanwhile E5M2 zeroes **0.21%** of gradients
against **42.94%**. The intended division of labour only appears once the scale is
there.

**A shared scale is worth more than the bits it saves.** One 32-bit constant gives
**34.4 → 37.4 dB**. That is because {{eq:scale-factor-as-exponent}} spreads one cost
over all the values, where an exponent field pays for every element. **An exponent
field is a scale for each value; a scale factor is an exponent for the whole
tensor.**

This sets up the whole part. **Integer quantization is the $e = 0$ corner of this
same design space**, with all the range handed to shared scales. So the interesting
setting is not bits per weight. It is **how many weights share a scale**. And
{{eq:scale-group-condition}} is the inequality that {{ch:q-int8-int4}} spends most of
its length on.

## 21. Further Reading

{{cite:micikevicius2018mixed}} describes the mixed-precision pattern that every
training system still uses. It is also the clearest example of loss scaling as a
manual exponent adjustment.

{{cite:micikevicius2022fp8}} introduces E4M3 and E5M2. Read it alongside the scaled
rows in {{sec:9-practical-example}}: the division of labour is a measurement, not a
habit.

{{cite:dettmers2022int8}} covers outliers. In this chapter's vocabulary, they break
{{eq:scale-group-condition}}, and {{ch:q-int8-int4}} builds on that view.

{{cite:kumar2024precisionscaling}} treats precision as a term in the scaling law. It
also gives the result that makes quantization robustness a property of the
checkpoint.
