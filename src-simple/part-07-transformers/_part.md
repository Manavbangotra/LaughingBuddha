---
id: part-07-intro
status: final
---

## What this part is for

{{part:6}} ended with a problem it could not solve. A *recurrence* (a network
that reads a sequence one step at a time, like a recurrent neural network) carries
a fixed-size state forward from step to step. Think of it as a small notebook
that gets passed along a line of people, and each person rewrites it. So if you
want to relate position $i$ to position $j$, the information has to travel
$|i-j|$ steps through that notebook. Each step is lossy: a little gets
overwritten or blurred. On top of that, the whole computation has an $O(T)$
*critical path*. That means step 100 cannot start until step 99 has finished,
so the work takes time in proportion to the sequence length T. No amount of
hardware can run those steps side by side.

In plain words: recurrent networks forget over long distances, and they are
slow because they must go one step at a time.

This part builds the architecture that removed both limits at once: the
*transformer*. It builds it **component by component from scratch**, rather
than showing you a diagram to memorise.

> **Attention replaces "carry information forward" with "look it up".** Every
> position computes a description of what it is looking for. It compares that
> against a description that every other position offers. Then it reads a
> weighted average of what those positions hold. One layer, any distance, fully
> parallel.

An everyday picture: instead of passing a note down a long line of people, each
person can stand up, look around the whole room, and ask directly whoever has
the information they need.

The price is stated as plainly as the benefit. Attention costs $O(T^2)$ in both
time and memory. That means if you double the sequence length, the cost goes up
four times. Attention also has no compressed state: it keeps everything rather
than a short summary. And when you run the model for users (at *serving time*),
it keeps a memory called the *key–value cache*. That cache grows linearly with
the conversation, so a conversation twice as long needs twice the memory.
{{ch:tf-complexity}} does that arithmetic, and {{ch:tf-efficient}} is the
response to it.

## The build order

```text
   THE MECHANISM              THE SUPPORTING PARTS        THE ASSEMBLY
   ─────────────────          ─────────────────────       ───────────────
   62 why recurrence failed   65 positional encoding      68 encoder,
   63 scaled dot-product      66 embeddings /                decoder,
   64 multi-head                 unembedding                 encoder-decoder
                              67 feed-forward,            69 causal masking,
                                 residual, norm              the KV cache

                              THE COST
                              ─────────────────────────────────────────
                              70 complexity: where the time and memory go
                              71 efficient attention: what to do about it
```

Chapters 62–64 are the mechanism itself. Chapters 65–67 are the parts that turn
it into a working architecture. Each of those exists because attention alone is
missing something specific:

- It is *permutation-equivariant*. That means if you shuffle the input words,
  the outputs just get shuffled the same way, so attention cannot tell word
  order on its own. It needs positions.
- It operates on vectors (lists of numbers), so it needs a vocabulary map that
  turns words into vectors and back.
- It is entirely linear in its values: it only mixes them with weighted sums.
  So it needs a *nonlinearity*, a step that can bend and reshape the numbers.

Chapters 68–69 assemble the parts. Chapters 70–71 cover the cost and the
engineering response to it.

## Three things worth knowing before you start

**Attention is not new; the removal of recurrence is.**
{{cite:bahdanau2015}} introduced attention *inside* a recurrent
encoder–decoder. An *encoder–decoder* is a model that reads an input (say, a
French sentence) with one network and writes an output (say, the English
translation) with another. Attention was added there as a patch for the
fixed-size-bottleneck problem that {{ch:dl-rnns}} describes: the whole input
had to squeeze through one fixed-size vector. {{cite:vaswani2017}}'s
contribution was to notice that the patch had outgrown the thing it patched.
So they deleted the recurrence entirely. The title of their paper says so.
Knowing this stops you from treating the transformer as an invention that came
from nowhere. It is the end point of a specific argument.

**A single attention head is mostly linear.** An *attention head* is one copy
of the attention mechanism. Once you know the attention weights, the output is
a *convex combination* of value vectors. That is a weighted average where the
weights are positive and add up to 1. The query, key and value projections are
all linear maps too (plain matrix multiplications). The only nonlinearity in the
whole mechanism is the softmax that produces the weights. {{ch:tf-ffn-residual}}
shows that the feed-forward block holds roughly two-thirds of the parameters. It
also supplies essentially all of the *elementwise* nonlinearity (the kind applied
to each number on its own). Most diagrams give a different impression.

**Most of the architecture's details are engineering, and they matter.**
Here are some examples. Pre-normalisation rather than post
({{ch:dl-normalization}}). Rotary positions rather than sinusoidal.
Grouped-query attention rather than multi-head. Gated feed-forward rather than
plain. You will meet each of these later. Each is a small change with a
measured reason behind it. Together they make up most of the difference between
the 2017 paper and a 2026 model. This part gives the reason in each case. A
recipe you cannot justify is a recipe you cannot adapt, just as a cook who
knows why a step matters can change it when the ingredients change.

## What is genuinely unsettled

**Whether quadratic attention is necessary.** *Quadratic* means the cost grows
with the square of the sequence length. Linear and sparse variants (cheaper
versions that skip some of the work) have existed since 2020. None has replaced
full attention at scale. The honest reading is that {{cite:dao2022flash}} moved
the goalposts. Their method made exact attention far cheaper in practice,
without approximating anything. That removed most of the pressure that the
approximate variants were built to relieve. Whether the remaining pressure at
very long context is enough to matter is still open.
{{maturity:EMERGING}}

**What attention heads actually compute.** *Interpretability* research tries to
find out what is happening inside a trained model. It has found specific
*circuits* (small groups of parts that work together) in small models. Two
examples are induction heads and name-mover heads. Nobody knows yet whether
those findings hold in large models, or whether the head is even the right unit
to study. {{ch:tf-multi-head}} states what is established and what is not.
{{maturity:RESEARCH FRONTIER}}

**How to extend a context window after training.** The *context window* is how
many tokens the model can look at at once. RoPE scaling (a way of stretching
the model's position system) works. Several recipes compete, and the choice is
mostly made by trying them and measuring. {{ch:tf-positional}} covers them and
does not pretend the question is settled.
{{maturity:EMERGING}}

## A note on {{ch:tf-scaled-dot-product}}

That chapter was written first, as the model chapter that set this book's
format. It is the most detailed chapter in the part. It is where the mechanism
is derived in full. That includes why the $\sqrt{d_k}$ scaling is there. The
scaling comes from a variance calculation (how spread out the numbers are), not
from habit or convention. Read it slowly. The eight chapters around it assume
you know it.

## What you should be able to do at the end

By the end of this part you should be able to:

- Derive scaled dot-product attention, and explain the scaling factor from the
  variance of a dot product.
- Implement multi-head attention with correct shapes, and explain what the
  multiple heads buy you.
- Explain why a transformer needs positional information at all, and derive
  RoPE's relative-position property.
- Account for every parameter and every FLOP (one floating-point arithmetic
  operation, like a multiply or an add) in a transformer block.
- Explain the KV cache, and compute its size for a given model and context
  length.
- Say why the KV cache, and not the weights, is what limits how many users you
  can serve at once.
- Derive attention's quadratic cost, and explain what FlashAttention changes and
  what it does not.
- Build the whole thing from scratch in NumPy, and check it against a reference
  implementation.

The assignment at the end asks for exactly that. You will write a working
transformer from the components of this part. You will also write the
diagnostics (small checks) that show each component is doing what its chapter
said it would.
