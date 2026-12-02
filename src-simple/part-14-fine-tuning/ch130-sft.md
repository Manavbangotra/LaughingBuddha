---
id: ft-sft
number: 130
part: XIV
tier: full
status: draft
requires: [ft-when, fm-instruction-tuning, dl-optimizers, tf-complexity,
           llm-inference]
provides: [sft-mechanics, token-efficiency, length-bucketing, sequence-packing,
           cross-example-contamination, truncation-as-signal, effective-batch]
citations: [zhou2023lima, ouyang2022, wang2023selfinstruct, hu2021lora,
            vaswani2017, touvron2023llama]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

1. State the SFT objective, and say which tokens carry gradient (which tokens
   the model actually learns from).
2. Compute **token efficiency** for three ways of batching: naive padding,
   length bucketing and sequence packing. Explain why their real ranking is not
   the one people usually assume.
3. Spot the **cross-example contamination** that packing introduces, and name
   the two settings that prevent it.
4. Show that truncation is not just a small, proportional loss of data. It is an
   **active training signal** that teaches the model to stop early.
5. Set up a run whose effective batch size and number of epochs mean what you
   think they mean.

## 2. Why This Matters

{{ch:ft-when}} decided *whether* to fine-tune. This chapter is about *how*. It is
deliberately mechanical. The failures here are not subtle modelling mistakes.
They are default settings that quietly waste money, or teach the model the wrong
thing, while the loss curve looks perfect.

**Two measurements make the case.** Take a realistic instruction dataset with a
heavy tail: most examples are short, but a few are very long. On it, naive
padding has a token efficiency of **0.285**. That means **71% of the compute is
spent on padding**: filler tokens that are masked out of the loss and teach
nothing. You cannot see this waste. The gradients are correct and the loss curve
is clean. The only symptom is a bill bigger than expected, which people usually
blame on the model's size.

In plain words: you are paying for a full bus, but more than two thirds of the
seats are empty.

The fix people usually reach for is sequence packing. {{sec:9-practical-example}}
finds that **length bucketing beats packing on every row**: 0.998 against 0.854.
And bucketing is just a sort. It needs no change to the attention mask, and it
carries no risk of training on the wrong thing. **Here, the fancy option is
neither the most efficient nor the safest.** That is not the order people
usually expect.

The second measurement is about truncation (cutting off examples that are too
long), and it is the chapter's real finding. At a limit of 2048 tokens, **2.8% of
examples get cut, but 6.7% of completion tokens are lost**. The loss is **2.4×**
bigger than the share of examples suggests, because the examples that get cut are
the long ones. And those examples are not thrown away. **8.3% of the completion
tokens the model trains on come from an example that ends mid-sentence, at the
token limit.**

**So on a measurable share of its training data, the model is being taught that a
good answer stops suddenly at around max_len.** In production, the symptom is
answers that trail off. The usual diagnosis, "it needs a longer context window",
gets the cause backwards.

{{maturity:ESTABLISHED}} Everything in this chapter is well established. It is
here because the defaults are wrong often enough to deserve a chapter.

## 3. Prerequisites

You need {{ch:ft-when}} for the decision that brought you here.
{{ch:fm-instruction-tuning}} covers the objective, loss masking and chat
templates. This chapter does not repeat them. It builds on
{{eq:instruction-tuning-loss}} and {{eq:loss-masking}}. {{ch:dl-optimizers}}
explains what a batch means to an optimiser. {{ch:tf-complexity}} explains why
long sequences are expensive. {{ch:llm-inference}} covers what the trained model
then has to do.

## 4. Intuitive Explanation

### What SFT actually is

SFT (supervised fine-tuning) is next-token prediction on (prompt, completion)
pairs. You compute the loss on the completion tokens only. That is the whole
algorithm. {{ch:fm-instruction-tuning}} derived it, and nothing in this chapter
changes it.

**Everything hard is logistics.** Examples have different lengths. GPUs want
rectangles: every row in a batch must be the same length. Fitting one to the
other is where the money goes, and where the silent failures hide.

### Three ways to make rectangles

```text
   NAIVE PADDING     shuffle, batch, pad each batch to its longest member
                     -> one outlier sets the cost for everything beside it

   BUCKETING         sort by length, then batch
                     -> neighbours are similar, so the pad is tiny

   PACKING           concatenate examples to fill a fixed block
                     -> no padding at all, but the block's tail is wasted
                        and examples now share a sequence
```

The usual story ranks these in that order, with packing as the clever answer.
{{sec:9-practical-example}} measures **bucketing winning**. Packing's waste has
not disappeared. It has moved, from the end of each *batch* to the end of each
*block*. A block is 2048 tokens and a typical example is a few hundred tokens
long. So the leftover space at the end of each block is a real share of the
total.

In plain words: packing is like filling boxes with books of different sizes. The
last bit of each box is usually empty, because the next book does not fit.

**Sorting by length takes one line of code and recovers almost all of the
waste.** It is often skipped in favour of the more complicated option.

### The hazard packing introduces

When several examples share one sequence, a token can attend to (look at) tokens
from a *different* example, unless you stop it. {{sec:9-practical-example}}
measures **64.8% of the pairs that can attend to each other crossing an example
boundary**, on a realistic mix of lengths.

That is a big leak, and it points in a harmful direction. **The model is trained
to write a completion while looking at an unrelated example that happens to sit
before it.** It learns that whatever came before the current instruction matters
to it. At inference time, the symptom is a model that drags irrelevant material
from one conversation turn into the next.

The fix is two settings. The first is a **block-diagonal attention mask**, so each
packed example attends only to itself. The second is **position IDs that reset**
at the start of each example, so each one counts its positions from zero. Every
tool supports both, and both are easy to leave switched off.

### Truncation teaches something false

This is the failure worth taking away from this chapter.

Every run sets a maximum sequence length. Every dataset has some examples longer
than that. The common mental picture is "we lose a few per cent of examples". Two
facts make that picture wrong:

> **The cut always lands on the completion.** The prompt comes first, so
> truncation removes the end of the *answer*. That is exactly the part the loss
> is computed on. And long examples have long answers, so the loss is magnified:
> 2.8% of examples becomes 6.7% of completion tokens.
>
> **The cut example is not dropped. It is trained on.** Its last token is the one
> the model learns to follow with an end-of-sequence marker. That token sits
> wherever the budget ran out. Mid-sentence.

So the model gets repeated, consistent evidence that a good answer ends at around
max_len. **That is not missing data. It is wrong data**, and training actively
optimises for it.

In plain words: imagine learning to write essays from examples that were all
chopped off at the bottom of page two. You would learn to stop at page two.

**And the fix is free.** *Drop* the examples that do not fit, instead of cutting
them. You lose exactly the same completion tokens, because they were never going
to be trained on anyway. And you remove every fake stopping point. Or split long
examples at natural break points, so each piece ends where something really
ended.

Truncation is the default in most tools. Of the three options, it is the only
one that actively teaches something untrue.

## 5. Formal Explanation

### 5.1 The objective

Take a dataset of pairs $(x, y)$, with $y$ the completion:

$$ \mathcal{L}_{\text{SFT}} = -\sum_{(x,y)} \sum_{t=1}^{|y|} \log p_\theta\big(y_t \mid x,\, y_{<t}\big) $$ (eq:sft-objective)

This is {{eq:instruction-tuning-loss}} with the masking from {{eq:loss-masking}}
applied. In words: add up how surprised the model is by each completion token,
given the prompt and the completion so far. **Only completion tokens carry
gradient.** Every measurement in this chapter is counted in completion tokens for
that reason.

### 5.2 Token efficiency

$$ \eta = \frac{\sum_i \ell_i}{\text{tokens actually processed}} $$ (eq:token-efficiency)

In words: token efficiency is the useful tokens divided by all the tokens the GPU
actually processed, padding included. A value of 1 means no waste.

For naive padding with batch size $B$ and lengths $\ell$:

$$ \eta_{\text{pad}} = \frac{\mathbb{E}[\ell]}{\mathbb{E}\big[\max_{j \in \text{batch}} \ell_j\big]} $$ (eq:padding-efficiency)

**The bottom of this fraction is an expected maximum.** Each batch is padded to
its longest member. For a heavy-tailed distribution, that maximum grows with
$B$, the batch size, and sits far above the average. That one fact explains the 71% waste.

For bucketing, the members of a batch sit next to each other in the sorted list,
so they have nearly the same length. So
$\max_j \ell_j \approx \mathbb{E}[\ell \mid \text{bucket}]$ and $\eta \to 1$: the
longest member is about the same as the average, and efficiency approaches 1.

For packing with block length $L$:

$$ \eta_{\text{pack}} = 1 - \frac{\mathbb{E}[\text{block remainder}]}{L} \approx 1 - \frac{\mathbb{E}[\ell]}{2L} $$ (eq:packing-efficiency)

This is because the wasted space at the end of a block is, on average, about half
an example. **{{eq:packing-efficiency}} is why bucketing wins.** Bucketing's waste
vanishes once you sort. Packing's waste is a fixed share set by
$\mathbb{E}[\ell]/L$, the average example length divided by the block length.

### 5.3 Cross-example contamination

Take a packed block holding examples of lengths $b_1, \dots, b_m$, which add up to
$n$. Causal attention (each token can look back at every earlier token) allows
$\binom{n}{2}$ ordered pairs. Of these, $\sum_i \binom{b_i}{2}$ pairs fall inside
a single example. So the share of pairs that cross between examples is

$$ \gamma = 1 - \frac{\sum_i b_i(b_i - 1)}{n(n-1)} \;\approx\; 1 - \frac{\sum_i b_i^2}{n^2} $$ (eq:cross-contamination)

**$\gamma$ is large whenever the block holds many small examples.** That is
because $\sum b_i^2 \ll (\sum b_i)^2$ when there are many terms of similar size.
Measured: 64.8%.

In plain words: if you pack eight equal examples into a block, each token can see
eight times as much of the block as belongs to its own example. Most of what it
sees belongs to someone else.

Notice which way the harm points. This is not random noise. It *systematically*
teaches the model that unrelated text before the current example is relevant.
That is the opposite of what {{ch:llm-long-context}} wants a model to learn.

### 5.4 Truncation, formally

Take an example with prompt length $p$ and completion length $c$, under a length
limit $L$:

$$ c_{\text{kept}} = \min\big(c,\; \max(0,\, L - p)\big), \qquad c_{\text{lost}} = c - c_{\text{kept}} $$ (eq:truncation-hits-completions)

In words: you keep whatever part of the completion fits after the prompt, and
lose the rest.

The share of *examples* affected is $\Prob[p + c > L]$. The share of *completion
tokens* lost is $\mathbb{E}[c_{\text{lost}}]/\mathbb{E}[c]$. These two differ by a
factor

$$ A = \frac{\text{token loss}}{\text{example loss}} = \frac{\mathbb{E}[c_{\text{lost}}]}{\mathbb{E}[c]\,\Prob[\text{truncated}]} > 1 $$ (eq:truncation-amplification)

**$A > 1$ whenever completion length goes up with total length, which it always
does.** Measured: 2.39× at $L = 2048$, rising to 3.72× at 4096.

### 5.5 Truncation as a training signal

The real damage is not what {{eq:truncation-hits-completions}} removes. It is what
is left. A truncated example still contributes $c_{\text{kept}}$ tokens of
gradient. And its last position is followed by an end-of-sequence marker that is
*false*: the answer did not really end there. The share of trained completion
tokens that sit in such an example is:

$$ \phi = \frac{\sum_{\text{truncated}} c_{\text{kept}}}{\sum_{\text{all}} c_{\text{kept}}} $$ (eq:truncation-teaches-stopping)

Measured at $L = 2048$: $\phi = 8.3\%$. That is *bigger* than the 2.8% of
examples truncated. The reason is that each truncated example contributes the
largest possible number of tokens: it fills the whole budget.

$$ \phi > \Prob[\text{truncated}] \quad \text{always} $$ (eq:phi-exceeds-example-share)

**Dropping instead of truncating sets $\phi = 0$, and costs nothing in trained
tokens**, because the lost completion tokens were lost either way.

### 5.6 Effective batch size

$$ B_{\text{eff}} = B_{\text{device}} \times n_{\text{accum}} \times n_{\text{devices}} $$ (eq:effective-batch)

In words: the effective batch is the per-device batch, times the number of steps
you accumulate gradients over, times the number of devices. This matters because
the learning rate should scale with $B_{\text{eff}}$, not with the per-device
batch. And under *packing*, $B_{\text{eff}}$ counted in **examples** is no longer
fixed, because a block holds a varying number of examples. So

$$ \text{examples per step} = \frac{B_{\text{eff}} \cdot L}{\mathbb{E}[\ell]} \quad \text{(variable)} $$ (eq:packed-examples-per-step)

**Under packing, an "epoch" is not a fixed number of steps.** Two runs with the
same number of steps can see different amounts of data.

## 6. Mathematical Foundation

### 6.1 Why the expected maximum is so damaging

Draw $B$ lengths from a lognormal distribution (a common heavy-tailed shape) with
parameters $(\mu, \sigma)$. The expected maximum grows roughly as

$$ \mathbb{E}\big[\max_{1..B} \ell\big] \approx e^{\mu + \sigma\sqrt{2\ln B}} $$ (eq:expected-max)

while the mean is $e^{\mu + \sigma^2/2}$. At $\sigma = 0.9$, $B = 16$:

$$ \frac{\mathbb{E}[\max]}{\mathbb{E}[\ell]} \approx e^{0.9(2.35) - 0.405} = e^{1.71} \approx 5.5 $$

In plain words: the longest example in a batch of 16 is about five and a half
times the average length. So most of each padded row is filler.

This predicts $\eta \approx 0.18$, against a measured **0.285**. They are the
same order of size. The gap exists because the measurement clips lengths at the
block size. That clipping cuts off exactly the extreme outliers that
{{eq:expected-max}} is about.

**The dependence on $B$ is the part you can act on.** Under naive padding,
efficiency *falls* as the batch size rises. That is the opposite of the common
belief that bigger batches are always more efficient.

### 6.2 Bucketing against packing, decided

From {{eq:packing-efficiency}}, packing's best case at $\mathbb{E}[\ell] = 402$,
$L = 2048$ is:

$$ \eta_{\text{pack}} \approx 1 - \frac{402}{2 \times 2048} = 0.902 $$

The measured value is 0.854. The difference comes from the greedy filling, which
leaves more than half an example empty on average when lengths vary a lot.
Bucketing's best case is 1 minus the small spread of lengths inside a bucket, and
that spread shrinks towards zero as the dataset grows.

$$ \eta_{\text{bucket}} > \eta_{\text{pack}} \iff L < \frac{\mathbb{E}[\ell]}{2\,(1 - \eta_{\text{bucket}})} $$ (eq:bucket-beats-pack)

**Packing only overtakes bucketing when the block is very large compared with the
examples.** That is exactly the long-context setting where packing really is
right. It is not the instruction-tuning setting where it is usually recommended.

> **MATH NOTE:** This comparison looks at *token efficiency* only, and that is
> not the only reason to pack. Packing produces blocks of a fixed shape. That
> matters for a compiled graph, or for hardware that needs static shapes. It also
> removes the variation in batch size that bucketing introduces. Those are real
> benefits, and this listing does not measure them. **The claim here is narrower,
> and still useful: if you are packing for efficiency, measure first, because
> bucketing may already give you that.**

### 6.3 The truncation amplification, worked

Assume the completion length is a fixed share of the total length:
$c \approx (1-\pi)\ell$, where $\pi$ is the share taken by the prompt. The
truncated examples are the set $\{\ell > L\}$. For a lognormal tail, the average
of $\ell$ given $\ell > L$ (among the truncated examples) is much larger than $\mathbb{E}[\ell]$:

$$ A = \frac{\mathbb{E}[\ell - L \mid \ell > L]}{\mathbb{E}[\ell]} $$ (eq:amplification-worked)

At $L = 2048$ with a median of 402, this excess is several times the mean: 2.39×
as measured. **And $A$ *rises* as $L$ rises** (2.39 → 3.72 going from 2048 to
4096). That is because the examples still being truncated come from further and
further out in the tail.

This is surprising, so it is worth saying plainly: **raising max_len reduces the
total loss, but increases the amplification factor.** The examples still being
cut are more and more extreme, so each one loses a larger share of itself.

In plain words: raise the ceiling and fewer people bump their heads. But the
people who still do are the very tallest, and they bump harder.

## 7. Internal Mechanics

```mermaid {#fig:sft-batching caption="Three ways to turn variable-length examples into rectangles, with what each wastes and what each risks. Bucketing's waste vanishes with sorting; packing's is a fixed fraction of the block (eq:packing-efficiency) and it introduces the cross-example attention path that eq:cross-contamination measures. The truncation branch is separate and is the one that teaches something false."}
flowchart TB
    D["examples of<br/>variable length"] --> T{"longer than<br/>max_len?"}
    T -->|"yes: truncate"| BAD["trained on, ending<br/>mid-sentence<br/>(eq:truncation-teaches-stopping)"]
    T -->|"yes: DROP or SPLIT"| OK["no false stopping points"]
    T -->|"no"| B{"batching strategy"}
    B -->|"naive pad"| P1["pad to batch max<br/>eta = 0.285"]
    B -->|"sort, then batch"| P2["pad to bucket max<br/>eta = 0.998"]
    B -->|"pack into blocks"| P3["fill block<br/>eta = 0.854"]
    P3 -.->|"needs block-diagonal mask<br/>+ position ID reset"| P3
```

### 7.1 A configuration checklist that is mostly about defaults

| Setting | Default is often | Should be |
|---|---|---|
| loss on prompt tokens | on | **off** ({{eq:loss-masking}}) |
| over-length examples | truncate | **drop or split** |
| batching | shuffle + pad | **sort into buckets** |
| packing attention mask | full causal | **block-diagonal** |
| packing position IDs | continuous | **reset per example** |
| learning rate | inherited | **scaled to $B_{\text{eff}}$** |

**Five of those six give no warning when they are wrong.** Only a bad learning
rate makes itself obvious.

### 7.2 How many epochs

Fewer than your instinct says. An *epoch* is one full pass over the training
data. {{cite:zhou2023lima}} trained a strong model from 1,000 examples, and that
result is also a statement about epochs. With high-quality data, the model picks
up the format quickly. Further passes memorise instead of generalise
({{ch:ft-when}}'s {{eq:memorise-not-generalise}}).

Two to three epochs is the usual range. The test comes from {{ch:ft-when}}:
**when held-out performance levels off while training loss keeps falling, extra
epochs are only buying memorisation.** {{ch:ft-training-config}} covers this
properly.

### 7.3 What to log

- **Token efficiency**, at every step. It is one division, and it catches the
  71% waste straight away.
- **Truncation rate and $\phi$** ({{eq:truncation-teaches-stopping}}), once, when
  you build the dataset.
- **Completion tokens per step**, not examples per step. Under packing these are
  different numbers ({{eq:packed-examples-per-step}}).
- **A sample generation every N steps.** The loss curve cannot show you that the
  model has started stopping early. A sample can.

### 7.4 Why these particular defaults are wrong

It is worth asking why a toolkit would ship settings that waste most of a run, or
teach a false stopping point. The answer tells you where to look for the next
such problem.

None of these defaults are careless. Truncation is the right default for
*pretraining*. There, the data is one continuous stream of text, and document
boundaries are arbitrary. Cutting at the budget loses nothing meaningful, because
nothing was supposed to end there. Naive shuffled padding is the right default
when all examples are about the same length, as they are in most classification
datasets. Full causal attention is the right default when a sequence holds just
one example.

**Each default was right for the setting it came from, and wrong for this one.**
The move happened silently, because the API looked the same. Watch for this shape
whenever a tool is used for something next door to what it was built for. The
defaults carry assumptions about the original setting. They do not warn you when
those assumptions stop being true.

In practice this is a habit, not a checklist. **For every default you inherit,
ask what workload it was chosen for.** Where that workload differs from yours in
a way the setting depends on, measure instead of assuming. That is exactly what
this chapter's two listings do, for three settings each.

## 8. Implementation

The first listing measures where the compute goes under each of the three
batching methods.

```python {tier=A name=padding-bucketing-packing}
"""Padding, bucketing and packing: where a fine-tuning budget actually goes.

Training examples have wildly different lengths and a GPU wants rectangles, so
something has to reconcile them. The three standard answers differ by a large
factor in how much of the compute is spent on real tokens
(eq:token-efficiency), and the difference is invisible in the loss curve --
padding tokens are masked out, so they cost money and produce nothing while the
run looks perfectly healthy.

Packing is the efficient answer and it introduces a hazard the other two do not
have: several examples share one sequence, so without a block-diagonal attention
mask, tokens attend ACROSS example boundaries and the model conditions on text
from an unrelated sample (eq:cross-contamination). This listing measures both the
saving and the exposure.
"""
import numpy as np

rng = np.random.default_rng(137)

N_EXAMPLE = 20000
BATCH = 16
BLOCK = 2048               # packed block length, and the max sequence length


def lengths(kind):
    """Realistic instruction-tuning length distributions are heavy-tailed: most
    examples are short and a few are very long."""
    if kind == "uniform-ish":
        L = rng.integers(200, 600, size=N_EXAMPLE).astype(float)
    elif kind == "heavy-tailed":
        L = rng.lognormal(mean=5.4, sigma=0.9, size=N_EXAMPLE)
    else:                                    # bimodal: short chats + long docs
        short = rng.lognormal(mean=4.8, sigma=0.4, size=N_EXAMPLE)
        long_ = rng.lognormal(mean=6.9, sigma=0.5, size=N_EXAMPLE)
        pick = rng.random(N_EXAMPLE) < 0.75
        L = np.where(pick, short, long_)
    return np.clip(L, 24, BLOCK).astype(int)


def naive_padding(L):
    """Shuffle, batch, pad each batch to its own longest member."""
    order = rng.permutation(len(L))
    used = total = 0
    for s in range(0, len(L), BATCH):
        b = L[order[s:s + BATCH]]
        used += b.sum()
        total += len(b) * b.max()
    return used / total


def bucketed(L):
    """Sort by length, then batch -- neighbours have similar lengths so the pad
    to the batch maximum is small."""
    srt = np.sort(L)
    used = total = 0
    for s in range(0, len(srt), BATCH):
        b = srt[s:s + BATCH]
        used += b.sum()
        total += len(b) * b.max()
    return used / total


def packed(L):
    """Concatenate examples into fixed BLOCK-length sequences, starting a new
    block only when the next example does not fit (eq:packing-efficiency)."""
    used = total = 0
    cur = 0
    for x in L:
        if cur + x > BLOCK:
            total += BLOCK
            used += cur
            cur = 0
        cur += x
    total += BLOCK
    used += cur
    return used / total


def contamination(L):
    """In a packed block WITHOUT a block-diagonal mask, every token may attend to
    every earlier token in the block. Report the share of attend-able pairs that
    cross an example boundary -- i.e. the share of attention capacity pointed at
    an unrelated example (eq:cross-contamination)."""
    blocks, cur = [], []
    tot = 0
    for x in L[:6000]:
        if tot + x > BLOCK:
            blocks.append(cur); cur = []; tot = 0
        cur.append(x); tot += x
    if cur:
        blocks.append(cur)
    cross = within = 0
    for b in blocks:
        b = np.asarray(b)
        n = b.sum()
        # Causal pairs inside the block, and those inside each example.
        cross += n * (n - 1) / 2
        within += (b * (b - 1) / 2).sum()
    return float((cross - within) / cross) if cross else 0.0


print(f"{N_EXAMPLE:,} examples, batch {BATCH}, block/max length {BLOCK}\n")
print(f"{'length profile':<18}{'median':>8}{'p99':>8}{'':>3}"
      f"{'naive pad':>12}{'bucketed':>11}{'packed':>9}{'':>3}"
      f"{'cross-example':>15}")
print("-" * 88)

res = {}
for kind in ("uniform-ish", "heavy-tailed", "bimodal"):
    L = lengths(kind)
    n, b, p = naive_padding(L), bucketed(L), packed(L)
    c = contamination(L)
    res[kind] = (n, b, p, c)
    print(f"{kind:<18}{int(np.median(L)):>8}{int(np.percentile(L, 99)):>8}{'':>3}"
          f"{n:>12.3f}{b:>11.3f}{p:>9.3f}{'':>3}{c:>15.1%}")

ht = res["heavy-tailed"]
bm = res["bimodal"]
print(f"""
The three efficiency columns are the fraction of processed tokens that are real
rather than padding. On the heavy-tailed profile -- which is what an instruction
dataset actually looks like, mostly short with a long tail -- naive padding runs
at {ht[0]:.3f}. Around {1 - ht[0]:.0%} of the compute is spent on padding tokens
that are masked out of the loss and contribute nothing.

That waste is invisible. Padding is masked, so the loss curve is clean, the
gradients are correct, and the run looks healthy while most of the bill buys
nothing. It surfaces only as "training is slower and costs more than expected",
which is usually blamed on the model size.

The mechanism is that a batch is padded to its OWN longest member, so one outlier
sets the cost for the fifteen examples beside it (eq:token-efficiency). With a
heavy-tailed distribution most batches contain such an outlier -- which is what
heavy-tailed means. The bimodal row is worse still at {bm[0]:.3f}, because a
mixture of short chats and long documents guarantees the outlier.

Now the result this listing was not built to find. Bucketing -- sort by length,
then batch -- reaches {ht[1]:.3f}, and packing reaches {ht[2]:.3f}. BUCKETING
WINS, on every row, and it wins by a clear margin.

The reason is that packing's waste has simply moved. A block is filled until the
next example does not fit, and the remainder is discarded, so packing pays a
partial block at the end of every block rather than a partial batch at the end of
every batch. With a block of {BLOCK} and a median example of a few hundred
tokens, that tail is a meaningful fraction. Bucketing has no such tail: after
sorting, the pad to the batch maximum is nearly zero because the batch's members
are nearly the same length.

So the usual ordering of these techniques is wrong, at least on token efficiency.
Sorting by length is one line, needs no attention-mask changes, and recovers
almost all of the loss. It is the first thing to try and it is routinely skipped
in favour of the more sophisticated option.

Bucketing does cost something the table does not show: batches are no longer
randomly composed, so examples within a batch are correlated by length, which
correlates them by type too. The standard mitigation is to shuffle the ORDER of
buckets while keeping their contents, which restores randomness across steps
while keeping it out of each step.

And packing carries a hazard bucketing does not, which is the last column. In a
packed block several unrelated examples share one sequence, and unless the
attention mask is block-diagonal, every token may attend to every earlier token
in the block -- including tokens belonging to somebody else's example. The
measured share of attend-able pairs that cross a boundary is {ht[3]:.0%} on the
heavy-tailed profile.

That is a large leak in an unhelpful direction (eq:cross-contamination). The model
is trained to produce a completion while conditioning on an unrelated example
that happens to precede it, which teaches precisely the wrong lesson: that
whatever came before the current instruction is relevant to it. The symptom at
inference is a model that drags irrelevant material across turn boundaries.

The fix is mechanical -- a block-diagonal attention mask so each packed example
attends only to itself, and position IDs that reset per example rather than
running across the block. Every serious training stack supports both, and both
are the kind of flag that is easy to leave unset.

Which gives a clear recommendation. Bucket first: it is simpler, more efficient
here, and has no correctness hazard. Reach for packing when you need fixed-shape
blocks for a compiled graph, or when sequence lengths approach the block size so
the tail waste disappears -- and if you do, verify the mask before the run rather
than after.""")
```

The first listing is about wasted compute. The second is about a default that
does something worse than waste.

```python {tier=A name=truncation-as-signal}
"""Truncation is not a small loss of data. It is a training signal.

Every fine-tuning run sets a maximum sequence length, and every dataset has
examples longer than it. The usual mental model is that a few per cent of
examples get shortened and the effect is proportional and small.

It is neither, for two reasons this listing measures.

First, truncation is not uniform over the example. The prompt comes first, so the
cut always lands on the COMPLETION -- the part being trained on -- and long
examples are exactly the ones with long completions
(eq:truncation-hits-completions).

Second, and worse: a truncated example is not dropped. It is trained on, with an
end-of-sequence position that is not where the answer ended. The model is being
shown, repeatedly, that a good answer stops mid-sentence at exactly the token
budget (eq:truncation-teaches-stopping).
"""
import numpy as np

rng = np.random.default_rng(139)

N = 40000
PROMPT_FRAC = 0.35            # of an example's tokens, roughly, are the prompt


def dataset():
    """Heavy-tailed total lengths; completion length correlates with total, as it
    does in practice -- long questions get long answers."""
    total = np.clip(rng.lognormal(mean=6.0, sigma=0.85, size=N), 48, 32000)
    prompt = total * (PROMPT_FRAC + 0.10 * rng.normal(size=N)).clip(0.15, 0.6)
    completion = total - prompt
    return total.astype(int), prompt.astype(int), completion.astype(int)


TOTAL, PROMPT, COMP = dataset()

print(f"{N:,} examples. median length {int(np.median(TOTAL))}, "
      f"p95 {int(np.percentile(TOTAL, 95))}, p99 {int(np.percentile(TOTAL, 99))}\n")
print(f"{'max_len':>9}{'% examples':>14}{'% completion':>16}"
      f"{'trained tokens from':>22}")
print(f"{'':>9}{'truncated':>14}{'tokens lost':>16}"
      f"{'a truncated example':>22}")
print("-" * 62)

rows = {}
for L in (512, 1024, 2048, 4096, 8192):
    trunc = TOTAL > L
    # Tokens of completion that survive: whatever is left after the prompt.
    kept_comp = np.clip(L - PROMPT, 0, COMP)
    lost_comp = COMP - kept_comp
    ex_frac = float(trunc.mean())
    tok_frac = float(lost_comp.sum() / COMP.sum())
    # Of the completion tokens the model DOES train on, what share come from a
    # truncated example -- i.e. end at a fake stopping point?
    fake_stop = float(kept_comp[trunc].sum() / kept_comp.sum())
    rows[L] = (ex_frac, tok_frac, tok_frac, fake_stop)
    print(f"{L:>9}{ex_frac:>14.1%}{tok_frac:>16.1%}{fake_stop:>22.1%}")

print(f"\n{'max_len':>9}{'amplification: lost tokens / truncated examples':>50}")
print("-" * 60)
for L in (512, 1024, 2048, 4096, 8192):
    e, t, _, _ = rows[L]
    print(f"{L:>9}{(t / e if e else 0):>50.2f}x")

a2, a8 = rows[2048], rows[8192]
print(f"""
Read the first two columns together at max_len 2048: {a2[0]:.1%} of examples are
truncated, and {a2[1]:.1%} of completion tokens are lost. Those are not the same
number, and the ratio in the second table is why -- the examples that get
truncated are the LONG ones, so each truncated example loses far more than an
average example contains (eq:truncation-hits-completions).

The amplification factor makes this concrete. At every budget, the share of
training signal lost is several times the share of examples affected. "We only
truncate a few per cent of examples" is a true statement that describes a much
larger loss than it sounds like, and it is the sentence that usually ends the
conversation.

Note that the amplification RISES with max_len, from 2.39x to 3.72x. That is
counter-intuitive and worth pausing on: raising the limit reduces the total loss
while making each remaining truncation worse, because the examples still being
cut are drawn from ever further out in the tail.

The direction of the loss compounds it. Truncation cuts from the END, and the
prompt is at the start, so the tokens removed are always completion tokens -- the
ones the loss is computed on. A truncated example does not lose 30% of itself
evenly; it keeps its entire prompt and loses the tail of its answer.

Now the last column, which is the part that is not a data-loss problem at all.
Those truncated examples are not discarded. They are trained on, and their final
token -- the one the model learns to follow with an end of sequence -- sits
wherever the budget ran out, mid-sentence. At max_len 2048, {a2[3]:.1%} of the
completion tokens the model trains on come from an example that ends at a fake
stopping point (eq:truncation-teaches-stopping).

The model is not merely missing those answers. It is being taught, on a
meaningful share of its training signal, that a good answer stops abruptly at
around the token budget. The symptom in production is a model that trails off on
long generations, and the diagnosis usually offered is "it needs a longer context
window" -- which is exactly backwards, because the behaviour was installed by
training rather than limited by capacity.

Raising max_len to 8192 improves every column ({a8[0]:.1%} of examples,
{a8[1]:.1%} of tokens, {a8[3]:.1%} fake stops) and costs quadratically in
attention. So the budget is a real constraint and the question is what to do
within it, which has a better answer than picking a number.

DROP the examples you cannot fit, rather than truncating them. Dropping loses
exactly the same completion tokens -- they were never going to be trained on --
and it removes the fake stopping points entirely. The cost is a slightly smaller,
slightly shorter-skewed dataset; the benefit is that nothing in the training data
is a lie about where answers end.

If long examples matter to your task, the answer is not truncation either. Split
them into multiple training examples at natural boundaries, so each one ends where
something actually ended. Both options are cheap. Truncation is the default in
most tooling, and it is the only one of the three that actively teaches something
false.""")
```

## 9. Practical Example

**Most of a naive fine-tuning run is padding.** On a heavy-tailed instruction
dataset, naive padding reaches **0.285** token efficiency. That means **71% of the
compute goes on masked-out tokens.** {{eq:expected-max}} explains why. Each batch
is padded to its own longest member, and with a heavy tail the expected longest
member sits far above the average.

**And under naive padding, efficiency *falls* as the batch size rises.** That is
the opposite of what most people expect.

**Bucketing beats packing on every row**: 0.998 against 0.854. The reason is
{{eq:packing-efficiency}}. Packing's waste has moved, not vanished: from the end
of each batch to the end of each block. **Sorting by length is one line of code,
needs no change to the attention mask, and recovers almost everything.**

> **IMPORTANT:** This is a narrower claim than "do not pack". It is about token
> efficiency only. Packing has real benefits this listing does not measure:
> fixed-shape blocks for a compiled graph, and no variation in batch size.
> {{eq:bucket-beats-pack}} says packing overtakes bucketing when the block is
> large compared with the examples. **That is the long-context setting, where
> packing really is right. It is not the instruction-tuning setting, where it is
> usually recommended.** If you are packing for efficiency, measure first.

**Packing also carries a risk that bucketing does not.** **64.8%** of the pairs
that can attend to each other cross an example boundary
({{eq:cross-contamination}}). That trains the model to base a completion on an
unrelated example that came before it, which is the opposite of what you want. The
fix is two settings that are easy to leave switched off.

**Truncation is the chapter's real finding.** At max_len 2048, **2.8% of examples
are truncated**, and **6.7% of completion tokens are lost**. That is an
amplification of **2.39×** ({{eq:truncation-amplification}}), because the
truncated examples are the long ones.

**And the amplification rises with max_len**: 2.39× → 3.72× from 2048 to 4096.
Raising the limit reduces the total loss, but makes each remaining truncation
worse, because the examples still being cut come from further out in the tail.

**But the lost data is not the real damage.** **8.3% of the completion tokens the
model trains on come from an example that ends mid-sentence at the budget**
({{eq:truncation-teaches-stopping}}). That share is *larger* than the share of
examples truncated, because each truncated example contributes the most tokens
it possibly can.

**So the model keeps receiving consistent evidence that a good answer stops at
around max_len.** In production, this shows up as answers that trail off. The
usual diagnosis, "it needs a longer context window", is backwards. Training put
the behaviour there. It is not a limit on the model's capacity.

**And the fix costs nothing.** Drop over-length examples instead of truncating
them. The same completion tokens are lost either way, and $\phi$ goes to zero.
Or split at natural break points so each piece ends where something ended.
**Truncation is the default in most tools, and it is the only one of the three
options that teaches something untrue.**

## 10. Production Considerations

**Log token efficiency at every step.** It is one division, and it catches a 71%
waste on the very first run.

**Sort examples into length buckets before batching.** Then shuffle the order of
the buckets across steps, so the randomness stays where it belongs.

**If you pack, check the block-diagonal mask and the position-ID reset before the
run, not after.** Both fail silently.

**Drop or split over-length examples. Never truncate.**

**Measure the truncation rate and $\phi$ when you build the dataset**
({{eq:truncation-teaches-stopping}}), and store them with the dataset.

**Scale the learning rate to $B_{\text{eff}}$**
({{eq:effective-batch}}), not to the per-device batch.

**Under packing, log completion tokens per step, not examples per step.**
{{eq:packed-examples-per-step}} makes an "epoch" a quantity that varies.

**Sample generations during training.** The loss curve cannot show you that the
model has started stopping early. A sample can.

## 11. Common Mistakes

**Truncating over-length examples.** This is the chapter's headline.

**Packing without the block-diagonal mask.**

**Reaching for packing before trying bucketing.**

**Computing the loss on prompt tokens** ({{eq:loss-masking}}).

**Reporting "we only truncate 3% of examples"** as if that described the loss.

**Raising max_len and assuming the truncation problem shrinks in proportion.** The
amplification rises.

**Treating an epoch as a fixed number of steps under packing.**

## 12. Failure Modes

**Early stopping in generations.** Symptom: answers trail off, often near a round
number of tokens. Cause: {{eq:truncation-teaches-stopping}}. To diagnose it, plot
a histogram of generation lengths and compare it with max_len.

**Cross-turn bleed.** Symptom: the model mentions content from an unrelated
earlier conversation. Cause: packing without a block-diagonal mask.

**Unexplained training cost.** Symptom: the run costs far more than the token
count suggests. Cause: {{eq:padding-efficiency}}.

**Correlated batches.** Symptom: the loss rises and falls in a regular rhythm that
matches the bucket structure. Cause: bucketing without shuffling the order of the
buckets.

**Learning-rate mismatch after a change of scale.** Symptom: a run that worked on
one number of devices falls apart on another. Cause: {{eq:effective-batch}}.

**Silent training on prompt tokens.** Symptom: the model continues prompts instead
of answering them. Cause: loss masking switched off.

## 13. Alternatives

| Instead of | Consider | When |
|---|---|---|
| naive padding | length bucketing | always — it is a sort |
| packing | bucketing | instruction-length data |
| bucketing | packing | long-context data, or fixed-shape requirements |
| truncation | dropping | always |
| truncation | splitting at boundaries | when long examples matter |
| full fine-tuning | LoRA ({{ch:ft-lora}}) | cost, and forgetting |

**The last row is the next chapter.** It changes the memory arithmetic of
everything above, without changing any of the data mechanics.

## 14. Evaluation

**Report token efficiency** next to the training cost. Without it, the cost
number cannot be interpreted.

**Report the truncation rate and $\phi$** with the dataset, not with the run.

**Plot a histogram of generation lengths** against max_len on the evaluation set.
A spike near the limit is {{eq:truncation-teaches-stopping}} showing itself.

**Evaluate on examples with long completions specifically.** Those are the ones
the truncation policy affected.

**Compare against the base model on general tasks**, not only on the target task.
That is the subject of {{ch:ft-training-config}}.

## 15. Advanced Concepts

**Curriculum by length.** {{maturity:EMERGING}} Bucketing already orders examples
by length. Using that order on purpose, for example short examples first, is a
*curriculum*. Whether it helps depends on the task, and it is rarely measured.

**Weighting the loss by example.** {{maturity:MATURE}} Not every training example
deserves equal weight, and length muddies the picture. A long completion has more
tokens, so it contributes more gradient. Averaging the loss per *example* instead
of per *token* changes what the run optimises. Neither choice is obviously right.

**Packing as a long-context tool.** {{maturity:MATURE}}
{{eq:bucket-beats-pack}} says packing wins when $L \gg \mathbb{E}[\ell]$: when
the block is far longer than a typical example. That is exactly the setting of
continued pretraining and long-context training. **The technique is right. The
usual reason given for it is not.**

**Truncation policy as a data decision.** {{maturity:ESTABLISHED}}
{{eq:truncation-teaches-stopping}} makes max_len a *dataset* setting rather than
a memory setting. It changes what the model is taught, not just how much. Treating
it as a memory knob is the root of the failure.

**Scaling laws for sequence length.** {{maturity:EMERGING}} The right max_len
depends on the distribution of completion lengths and on the cost of attention.
There is no established formula. In practice people choose it by available memory
and then justify it afterwards. {{eq:truncation-amplification}} suggests that is
backwards.

## 16. Connection to Previous Chapters

{{ch:fm-instruction-tuning}}'s {{eq:instruction-tuning-loss}} and
{{eq:loss-masking}} are this chapter's objective, unchanged. Everything here is
logistics around them. {{ch:ft-when}}'s {{eq:memorise-not-generalise}} is the
test for how many epochs to run. Its churn argument is what makes wasted training
cost matter beyond a single run. {{ch:tf-complexity}}'s quadratic attention (cost
that grows with the square of the length) is why max_len is fought over at all.
{{ch:llm-long-context}} is about the very skill that {{eq:cross-contamination}}
teaches the model to get wrong. Looking ahead: {{ch:ft-lora}} changes the memory
arithmetic without changing any of this. {{ch:ft-datasets}} decides what goes into
the pairs. And {{ch:ft-training-config}} handles the hyperparameters this chapter
deliberately left for later.

## 17. Exercises

1. Derive {{eq:padding-efficiency}}. Explain why efficiency falls as the batch
   size rises.
2. Use {{eq:expected-max}} to predict token efficiency at batch 64 on the
   heavy-tailed profile. Then check it by changing `BATCH` in the listing.
3. Derive {{eq:packing-efficiency}}. Use {{eq:bucket-beats-pack}} to find the
   block size at which packing overtakes bucketing for a 402-token median.
4. In `padding-bucketing-packing`, set `BLOCK = 16384`. Does packing now win?
   Does the crossover match your answer to exercise 3?
5. Derive {{eq:cross-contamination}}. Compute $\gamma$ for a block holding four
   examples of equal length.
6. Prove {{eq:phi-exceeds-example-share}}.
7. In `truncation-as-signal`, add a policy that drops over-length examples.
   Report the resulting dataset size and $\phi$. What did dropping cost?
8. Take a dataset you fine-tune on. Compute its length distribution, the token
   efficiency of your current batching, the truncation rate, and $\phi$. Which of
   the four surprises you?

## 18. Interview Questions

1. Which tokens carry gradient in SFT?
2. What fraction of a naive fine-tuning run is padding, and why?
3. Rank padding, bucketing and packing by token efficiency. Justify your ranking.
4. What does packing risk, and how do you prevent it?
5. Why is truncation worse than dropping over-length examples?
6. Your fine-tuned model's answers trail off. Diagnose the problem.
7. Why does the truncation amplification rise as max_len rises?
8. What is the effective batch size, and what does it control?
9. Why is an "epoch" ambiguous under packing?
10. Which SFT misconfigurations give no warning?

## 19. Research Questions

1. {{eq:bucket-beats-pack}} compares only on token efficiency. What is the right
   comparison once you include the benefits for compiled graphs and the cost of
   varying batch size?
2. Bucketing makes the examples within a batch similar to each other. How much
   does that cost in optimisation quality? Does shuffling the bucket order fully
   recover it?
3. {{eq:truncation-teaches-stopping}} predicts a visible effect on generation
   length. How large is it in a real fine-tune? Does it last after further
   training on untruncated data?
4. Averaging the loss per token or per example changes what is optimised. Which
   one better matches how humans judge answer quality?
5. Is there a principled way to choose max_len from the distribution of
   completion lengths and the attention budget, instead of from memory limits?

## 20. Chapter Summary

SFT is next-token prediction on completions ({{eq:sft-objective}}). **Everything
hard is logistics.** The failures are default settings that waste money, or teach
the wrong thing, while the loss curve looks perfect.

**Naive padding runs at 0.285 token efficiency.** That is 71% of the compute spent
on masked-out padding. The cause is that the bottom of {{eq:padding-efficiency}}
is an expected maximum over a heavy tail. **The waste is invisible, and it grows
with batch size.**

**Bucketing beats packing on every row**: 0.998 against 0.854.
{{eq:packing-efficiency}} shows that packing's waste moved rather than vanished.
Sorting by length is one line of code and recovers nearly everything.
{{eq:bucket-beats-pack}} says packing overtakes only when the block is large
compared with the examples. **That is the long-context setting, not the
instruction-tuning setting where packing is usually recommended.**

**And packing carries a risk that bucketing does not.** Without a block-diagonal
mask, **64.8%** of the pairs that can attend to each other cross an example
boundary ({{eq:cross-contamination}}). That trains the model to treat unrelated
earlier text as relevant.

**Truncation is the finding to take away.** At 2048 tokens, 2.8% of examples
truncated turns into **6.7% of completion tokens lost**. That is an amplification
of **2.39×**, rising to **3.72×** at 4096, because the examples still being cut
come from further out in the tail.

**But the lost data is not the damage.** **8.3% of trained completion tokens come
from an example that ends mid-sentence at the budget**
({{eq:truncation-teaches-stopping}}). That share is larger than the fraction of
examples truncated, because each truncated example contributes as many tokens as
it can. **The model is taught, consistently, that a good answer stops at
max_len.** In production that shows up as answers that trail off, and it gets
wrongly blamed on the context window.

**The fix costs nothing.** Drop over-length examples instead. The same completion
tokens are lost either way, and the false stopping points disappear completely.
Or split at natural break points.

**Truncation is the default in most tools, and it is the only option that
actively teaches something untrue.** That is the shape of this whole chapter. The
expensive mistakes are not modelling decisions. They are settings nobody changed.

## 21. Further Reading

Read {{cite:ouyang2022}} for what SFT does in the wider training pipeline, and
{{ch:fm-instruction-tuning}} for the objective this chapter takes as given.
Read {{cite:zhou2023lima}} for the argument about data quality. It decides the
number of epochs as much as it decides the size of the dataset.
Read {{cite:wang2023selfinstruct}} for where the (prompt, completion) pairs come
from. {{ch:ft-synthetic}} develops this further.
Read {{cite:touvron2023llama}} for a full training recipe, reported in enough
detail that you can study the logistics and not just the results.
Read {{cite:vaswani2017}} for why the cost of attention grows with the square of
the sequence length, and {{ch:tf-complexity}} for what that costs at fine-tuning
scale.
Read {{cite:hu2021lora}} next. It changes the memory arithmetic of everything
here.
