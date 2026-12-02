---
id: llm-anatomy
number: 88
part: X
tier: full
status: draft
requires: [tf-architectures, tf-embeddings, tf-masking-kv, tf-complexity,
           nlp-subword, fm-instruction-tuning, dl-normalization]
provides: [llm-forward-pass, logit-vector, residual-stream-trace, unembedding-step,
           shape-discipline, model-as-function, final-norm, next-token-distribution]
citations: [vaswani2017, radford2019, brown2020, touvron2023llama,
            shazeer2020glu, zhang2019rmsnorm, su2021rope, press2017tying]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Follow a prompt all the way from a string of text to a *logit vector* (one
   raw score for every possible next token). Name every step on the way and
   the shape of the data each step produces.
2. Say what an LLM (large language model) *is*, mathematically, in one sentence
   that holds up when someone checks it closely.
3. Explain what the *residual stream* carries — the running set of vectors that
   flows through the model — and why every block reads from it and writes back
   to it.
4. Explain what the final normalisation step does, and why taking it out breaks
   the scale of the logits.
5. Work out how many parameters a model has from its configuration, and check
   your answer against the published number.
6. Spot the properties that users credit to "the model" which are not stored in
   its weights at all.
7. Write a complete forward pass in code and check it with shape assertions
   (tests that each array has the size you expect).

## 2. Why This Matters

**This part of the book is a debugging manual, and this chapter is its map.**
Everything in {{part:10}} — decoding, prompting, structured output,
hallucination, long context — asks the same kind of question. What happens
between a string arriving and a token leaving? You cannot find a fault in a
pipeline you cannot follow step by step.

**The single most useful idea in this part is stated here.** An LLM is a
function. It takes a sequence of tokens and returns a probability distribution
over the next token. That is all it is. Temperature is not in it. Top-p is not
in it. (Both are settings that control how a token is picked; you will meet them
in later chapters.) The system prompt gets no special power inside the model.
Whether a tool gets called is not a property of the weights. **Nearly every
complaint about LLM behaviour turns out to be about the decoding strategy or the
serving setup, not about the model.** Knowing where to place the blame is what
separates useful debugging from guessing. Think of a car that drives badly: the
problem may be the engine, but it is more often the driver or the road.

**This is also where the shapes are finally nailed down.** {{part:7}} built each
part of the transformer separately. Here you put them together, and every
in-between size is stated and checked. Shape confusion is the most common source
of bugs when people first write or change these models.

**And the parameter arithmetic pays off straight away.** If you can compute a
model's size from its configuration, you can check a published claim. You can
estimate memory before you load anything. And you can notice when a
configuration is not what it says it is.

## 3. Prerequisites

You need {{ch:tf-architectures}} for the *decoder-only stack* (the
transformer design that only predicts forward, used by most LLMs). This chapter
puts it together rather than deriving it again. You need {{ch:tf-embeddings}}
for the embedding and unembedding matrices and for weight tying.
{{ch:tf-masking-kv}} covers causal masking, the rule that a token may only look
at tokens before it. {{ch:tf-complexity}} covers counting parameters and FLOPs
(floating-point operations, the basic unit of compute work).
{{ch:nlp-subword}} explains what a token is. {{ch:fm-instruction-tuning}}
explains the chat template that wraps the user's text before any of this
starts. {{ch:dl-normalization}} covers RMSNorm.

## 4. Intuitive Explanation

A user types a sentence. A few milliseconds later a word appears. Between those
two moments there is a chain of steps. You can open up and look at every one of
them.

**The string becomes numbers.** The chat template wraps the text
({{ch:fm-instruction-tuning}}). The tokenizer splits it into pieces
({{ch:nlp-subword}}). Now you have a list of whole numbers — say 47 of them.
Each number is a token ID.

**The integers become vectors.** Each token ID picks out one row of the
*embedding matrix*, a big lookup table of vectors. That gives you a
$47 \times d$ array: 47 rows, each with d numbers. This is the only place where
the *identity* of the token comes in. From here on, the model only sees vectors.

**The vectors are refined, again and again.** Each transformer block reads the
current vectors, computes something, and *adds* the result back. Attention lets
each position collect information from earlier positions. The feed-forward
network then works on each position on its own. After $L$ blocks you still have
a $47\times d$ array — exactly the same shape as the input.

> NOTE: The fact that the shape never changes is the most important structural
> fact about a transformer. The vectors form a **residual stream** that every
> block reads from and writes to. It is not a pipeline that turns one thing into
> a different thing. If a block has nothing useful to add, it can add roughly
> zero, and the information passes through untouched. Think of a shared
> notebook passed around a group: each person may add a note, or add nothing,
> and the notebook stays the same size.

**The last position becomes a distribution.** Take the final row — the vector
for the last token. Normalise it (rescale it to a standard size). Then multiply
it by the *unembedding matrix* to get one score per word in the vocabulary. That
list of scores is the **logit vector**. It has length $|V|$, the size of the
vocabulary: 128,000 numbers, one for each possible next token.

**And then the model is done.** It has produced a distribution over next tokens.
It has not picked one. Picking is the subject of {{ch:llm-decoding}}. It happens
outside the model, and that is where temperature and top-p live.

**Why only the last position?** In fact every position produced a logit vector.
The model predicts a next token *at every position*, and that is what made
training efficient ({{ch:fm-pretraining}}): one pass gives many training
examples. But at inference time — when you use the trained model — you already
know the real next token for every position except the last. So only the last
one's prediction is new.

**The mental model:** the model is a function $\R^{T} \to \R^{|V|}$. In plain
words: tokens go in, one score per vocabulary item comes out. You apply it to a
sequence that keeps growing. Here is where that picture breaks down. The
function is applied over and over, each time with its own output added to the
end. That loop is where almost everything interesting happens, and also where
almost everything goes wrong. The loop is not the model.

## 5. Formal Explanation

### 5.1 The model as a function

An LLM with parameters $\theta$ (all its learned weights) is a map

$$
f_\theta : \{1,\dots,|V|\}^{T} \to \R^{|V|}
$$ (eq:llm-as-function)

It takes a sequence of token IDs and returns a vector of logits for the next
token. In plain words: T whole numbers in, one real number per vocabulary item
out. If you then apply a *softmax* — the function that turns any list of scores
into positive probabilities that add up to 1 — you get a distribution:

$$
P(x_{T+1} = v \given x_{1:T}) = \softmax\big(f_\theta(x_{1:T})\big)_v
$$ (eq:next-token-distribution)

**Everything in {{part:10}} is about one of two things.** Either it is about
computing $f_\theta$ efficiently, or it is about what to do with
{{eq:next-token-distribution}} once you have it. Keeping that boundary clear is
the main thing this chapter gives you.

### 5.2 The trace, with shapes

Here are the symbols. Let $T$ be the sequence length (number of tokens), $d$ the
model width (length of each vector), $L$ the number of layers, $h$ the number of
attention heads, $d_{\text{ff}}$ the width inside the feed-forward network, and
$|V|$ the vocabulary size.

**1. Embedding.** The token IDs $\vec{x}\in\{1..|V|\}^{T}$ pick rows out of the
embedding matrix $\mat{E}\in\R^{|V|\times d}$:

$$
\mat{H}^{(0)} = \mat{E}[\vec{x}] \in \R^{T\times d}
$$ (eq:embed-step)

In plain words: you look up one row per token and stack the rows into a table
with T rows and d columns.

**2. Blocks.** For $\ell = 1,\dots,L$, using *pre-normalisation* (normalise the
input to each sublayer before using it, {{ch:tf-ffn-residual}}):

$$
\mat{H}' = \mat{H}^{(\ell-1)} + \Attn\big(\Norm(\mat{H}^{(\ell-1)})\big)
$$ (eq:attn-sublayer)

$$
\mat{H}^{(\ell)} = \mat{H}' + \FFN\big(\Norm(\mat{H}')\big)
$$ (eq:ffn-sublayer)

Both sublayers — attention and the feed-forward network — output $\R^{T\times d}$,
and both results are *added* to what was there. So the shape stays the same
across all $L$ blocks.

**3. Final normalisation.**

$$
\mat{H}^{\text{final}} = \Norm\big(\mat{H}^{(L)}\big) \in \R^{T\times d}
$$ (eq:final-norm)

**4. Unembedding**, at the last position only:

$$
\vec{z} = \mat{H}^{\text{final}}_{T,:}\,\mat{W}_U \in \R^{|V|},
\qquad \mat{W}_U \in \R^{d\times|V|}
$$ (eq:unembed-step)

This takes the last row (a vector of length d) and multiplies it by a matrix
with d rows and one column per vocabulary item. The result is one score per
token. With weight tying ({{ch:tf-embeddings}}), $\mat{W}_U = \mat{E}\T$. That
means the output matrix is simply the embedding matrix flipped on its side, so
you store one matrix instead of two.

### 5.3 Why the final norm is load-bearing

{{eq:final-norm}} looks like tidying up. It is not. The residual stream collects
$2L$ added contributions — two per block — so its size grows as you go up the
stack. And {{eq:unembed-step}} multiplies it straight by the unembedding matrix.

Without the final norm, the *scale* of the logits is just whatever the size of
the residual stream happens to be. That size changes with depth, with the input,
and as training goes on. The softmax is sensitive to scale. Multiplying the
logits by $c$ is exactly the same as applying temperature $1/c$
({{ch:llm-decoding}}). So a stream that is not normalised means a temperature
that nobody controls and that changes with every input. Imagine a volume knob
that turns itself depending on what song is playing.

> IMPORTANT: This really happened. {{ch:fm-pretraining}}'s listing failed its own
> check on the starting loss for exactly this reason. It used a tied unembedding
> with no final norm. That produced logits whose scale was set by the size of
> the residual stream. The loss at initialisation was 64, instead of
> $\log|V| = 2.8$ — the value you expect from a model that guesses evenly.
> The model still trained. It just started from some arbitrary place.

### 5.4 Parameter accounting

From {{ch:tf-complexity}}, each block has this many parameters:

$$
N_{\text{block}} = \underbrace{4d^2}_{\text{attention}}
 + \underbrace{2\,d\,d_{\text{ff}}}_{\text{FFN}}
$$ (eq:block-params)

The attention part has four d-by-d matrices (queries, keys, values and output).
The FFN part has two matrices. For a *gated* FFN (SwiGLU,
{{cite:shazeer2020glu}}) the second term is $3\,d\,d_{\text{ff}}$ instead,
because there are three matrices rather than two.

The total is:

$$
N = \underbrace{|V|d}_{\text{embedding}}
 + L\,N_{\text{block}}
 + \underbrace{|V|d}_{\text{unembedding, if untied}}
$$ (eq:total-params)

**At small scale, the embedding term is not tiny.** At $|V| = 128{,}000$
and $d = 2048$ it is 262M parameters (262 million). That is more than the
entire stack of blocks in a small model. This is why weight tying matters most
exactly where models are smallest: sharing one matrix saves the biggest share
there.

### 5.5 What is not in the model

This is worth saying plainly, because so much confusion sticks to it:

{#tbl:not-in-the-model caption="Properties users routinely attribute to a model that are not in its weights. Every row is a decision made outside f_theta, and every row is a place a fault can be localised that is not the model's fault."}

| Property | Where it actually lives | Chapter |
|---|---|---|
| Temperature, top-p, top-k | the sampling loop | {{ch:llm-decoding}} |
| Context window length | positional scheme + serving config | {{ch:llm-inference}} |
| "System prompt" privilege | a training convention, then a template | {{ch:llm-prompting}} |
| Valid JSON output | a token mask at decode time | {{ch:llm-structured-output}} |
| Whether a tool is called | template + dispatch loop | {{ch:llm-function-calling}} |
| Stopping | a stop-token check outside the model | {{ch:llm-prompt-lifecycle}} |
| Streaming | how the loop's output is delivered | {{ch:llm-prompt-lifecycle}} |

Read each row as: "people think the model does this, but it is really done
here." When something goes wrong in one of these areas, look in the right-hand
place first.

## 6. Mathematical Foundation

### 6.1 The residual stream as a sum

If you unroll {{eq:attn-sublayer}} and {{eq:ffn-sublayer}} across all the
layers, you get:

$$
\mat{H}^{(L)} = \mat{H}^{(0)}
 + \sum_{\ell=1}^{L}\Big[\Attn_\ell\big(\Norm(\cdot)\big)
 + \FFN_\ell\big(\Norm(\cdot)\big)\Big]
$$ (eq:residual-stream-sum)

$\square$

**The final representation is the embedding plus the sum of what every sublayer
added.** In plain words: the output is the starting vectors plus a pile of
corrections, one from each sublayer. Three consequences follow directly:

1. **Every sublayer has a direct path to the output.** During training, the
   gradient (the signal that says how to change each weight) reaches layer 1
   without having to pass through a product of $L$ Jacobians — the matrices of
   derivatives for each layer. Long products like that tend to shrink to zero
   or blow up. Avoiding them is why deep transformers can be trained at all
   ({{ch:dl-backprop}}).
2. **Sublayers can do almost nothing.** A block that adds roughly zero leaves
   the stream unchanged. So extra depth is never forced to do work.
3. **The stream is a shared workspace, not a pipeline.** Blocks communicate by
   reading and writing one common representation. This is the basis for the
   *interpretability* view of transformers — the study of what each part of a
   model is actually doing.

### 6.2 Why the logit scale is the temperature

Let $\vec{z}$ be the logits, and multiply them all by a number: $\vec{z}' = c\vec{z}$.

$$
\softmax(c\vec{z})_i = \frac{e^{cz_i}}{\sum_j e^{cz_j}}
 = \frac{e^{z_i/(1/c)}}{\sum_j e^{z_j/(1/c)}}
 = \softmax(\vec{z}; T = 1/c)_i
$$ (eq:scale-is-temperature)

$\square$

**Scaling the logits by $c$ is exactly the same as sampling at temperature
$1/c$.** For example, doubling every logit is the same as halving the
temperature, which makes the model more confident and less random. So anything
that changes the size of the logits changes the effective temperature. That
includes the final norm's gain parameter (its built-in multiplier), the scale of
the unembedding matrix, and numerical precision at the output. This identity
comes back again and again in {{ch:llm-decoding}}. It is the reason the final
norm is not optional.

### 6.3 A worked parameter count

Take a model with $L = 32$, $d = 4096$, $d_{\text{ff}} = 11008$ (a gated FFN),
$|V| = 32000$, and untied embeddings (separate input and output matrices).

Per block:

$$
4d^2 = 4(4096)^2 = 67.1\text{M},
\qquad
3\,d\,d_{\text{ff}} = 3(4096)(11008) = 135.3\text{M}
$$

$$
N_{\text{block}} = 202.4\text{M}
$$

Total:

$$
N = 32\times 202.4\text{M} + 2\times 32000\times 4096
 = 6.48\text{B} + 0.26\text{B} = 6.74\text{B}
$$

**About 6.7B** — 6.7 billion parameters. That matches the published size of
models with this configuration to better than one per cent.
`parameter-accounting` checks four configurations this way. The match is close
enough that if your count disagrees with the published one, the gap tells you
something is wrong; it is not normal noise. Note the split: **the FFN is
two-thirds of the block** — 135M against 67M. This is the result from
{{ch:tf-ffn-residual}}. Most of a model's parameters and most of its FLOPs live
in the FFN, even though attention gets most of the attention.

### 6.4 What one forward pass costs

From {{ch:tf-complexity}}, the cost of *prefill* (reading the whole prompt) over
$T$ tokens is:

$$
C_{\text{prefill}} \approx 2NT + 4LT^2 d
$$

The first term is the cost of pushing each token through the weights. The
second is the cost of every token attending to every other token.

At $N = 6.7\times10^9$, $T = 512$, $L = 32$, $d = 4096$:

$$
2NT = 6.9\times10^{12},
\qquad
4LT^2d = 4(32)(512^2)(4096) = 1.4\times10^{11}
$$

So the parameter term is about fifty times the attention term at this length.
This is the $T < 6d$ case from {{ch:tf-complexity}}: as long as the prompt is
shorter than about six times the model width, the weights dominate. It is a
useful reminder that "attention is the expensive part" is false for ordinary
prompt lengths.

## 7. Internal Mechanics

```mermaid {#fig:llm-forward caption="One forward pass. The shape is T x d from the embedding through to the final norm — every block reads the residual stream and adds to it. Only the last row is unembedded at inference, because the predictions at earlier positions are for tokens already known."}
graph TD
  A["token IDs<br/>(T,)"] --> B["embedding lookup<br/>(T, d)"]
  B --> C["block 1"]
  C --> D["block 2 … block L<br/>shape invariant: (T, d)"]
  D --> E["final norm<br/>(T, d)"]
  E --> F["take last row<br/>(d,)"]
  F --> G["unembed: (d,) x (d, |V|)<br/>-> logits (|V|,)"]
  G --> H["softmax -> distribution<br/>MODEL ENDS HERE"]
  H -.->|"outside the model"| I["sampling: temperature,<br/>top-k, top-p"]
  style H fill:#dfe,stroke:#5a5
  style I fill:#fde,stroke:#c69
```

**Inside one block.** Attention first projects the normalised stream into
queries, keys and values ($T\times d$ each). It reshapes them into $h$ heads,
each of width $d/h$. It computes the masked score matrix
($h\times T\times T$ — the only object whose size grows with the square of the
sequence length). It uses the scores to weight the values, glues the heads back
together, and projects back to $T\times d$. The FFN projects each position up to
width $d_{\text{ff}}$, applies a nonlinearity (a simple bending function), and
projects back down.

**Where the memory goes at inference.** The weights take $bN$ bytes (b bytes
per parameter times N parameters), and that never changes. The KV cache — the
stored keys and values of earlier tokens — takes $2Lg d_k T b$ bytes, and it
grows with every token the model generates ({{ch:tf-masking-kv}}). The
activations (the in-between results) are temporary. **In long conversations the
cache grows bigger than the weights.** That is the subject of
{{ch:llm-inference}}.

**Why only the last row is unembedded.** Computing logits for all $T$ positions
costs $2dT|V|$ FLOPs. At $T = 512$, $d = 4096$ and $|V| = 32000$ that is
$1.3\times10^{11}$ — about as much as the whole rest of the forward pass.
During *training* you need it, because every position gives a loss term. During
*inference* it is pure waste. Skipping it is one of the first speed-ups any
serving stack makes.

**The template runs before any of this.** By the time token IDs exist, the chat
template from {{ch:fm-instruction-tuning}} has already wrapped the user's text in
role markers (labels such as "user" and "assistant"). A model seems to "know"
it is in a conversation only because those markers are in its input. Nothing in
the architecture is built for dialogue.

**Batching changes the shapes and nothing else.** A server handles many
sequences at once. So every array in {{sec:5-formal-explanation}} gets an extra
batch dimension in front: $(B, T, d)$ through the stack, $(B, h, T, T)$ for the
scores, $(B, |V|)$ for the logits. The sequences in a batch have different
lengths. So they are padded (filled with dummy tokens) up to a common $T$, and
an *attention mask* marks which tokens are padding. This padding mask must be
combined with the causal mask, not used in place of it. **Getting that
combination wrong is a common bug, and the two ways of getting it wrong are not
equally visible.** If the model attends to padding, quality drops quietly. If
the model is blocked from real tokens, it produces obvious nonsense. So the
dangerous mistake is the one that does not announce itself.

**Numerical precision at the output deserves its own note.** On modern
hardware the stack runs in bf16, a 16-bit number format. But
{{eq:unembed-step}} produces a vector of length $|V|$ that then goes through a
softmax, and bf16 only has about three significant decimal digits. The
differences between the small probabilities in the tail are close to the
smallest step bf16 can represent. That tail is exactly the region where top-p
truncation works ({{ch:llm-decoding}}). So serving stacks compute the final
projection and the softmax in float32 (a 32-bit, more precise format), even when
everything before it is bf16. It is a one-line decision. It has a measurable
effect on sampling, and you would never see it in an architecture diagram.

**Where the trace can be cut short.** Nothing forces all $L$ blocks to run
before you unembed. {{eq:residual-stream-sum}} means the stream lives in the
same space at every depth. So you can apply the unembedding matrix to the output
of layer $\ell$ and get a valid distribution — just a worse one. This idea is the
basis of the *logit lens* in {{sec:15-advanced-concepts}} and of *early-exit*
inference (stopping early when the answer is already clear). It follows
directly from the residual structure. Nobody had to add it to the architecture.

## 8. Implementation

Here is a complete forward pass, with every shape checked.

```python {tier=A name=llm-forward-pass}
"""A full LLM forward pass in numpy, with every intermediate shape checked."""
import numpy as np

rng = np.random.default_rng(0)

# A model small enough to inspect, with a real model's structure.
V, D, L, H, D_FF = 512, 64, 4, 4, 176      # vocab, width, layers, heads, ffn
D_HEAD = D // H
assert D % H == 0

params = {
    "embed": rng.normal(0, 0.02, (V, D)),
    "final_norm_gain": np.ones(D),
    "blocks": [],
}
for _ in range(L):
    params["blocks"].append({
        "n1_gain": np.ones(D), "n2_gain": np.ones(D),
        "wq": rng.normal(0, 0.02, (D, D)), "wk": rng.normal(0, 0.02, (D, D)),
        "wv": rng.normal(0, 0.02, (D, D)), "wo": rng.normal(0, 0.02, (D, D)),
        "w_gate": rng.normal(0, 0.02, (D, D_FF)),
        "w_up": rng.normal(0, 0.02, (D, D_FF)),
        "w_down": rng.normal(0, 0.02, (D_FF, D)),
    })


def rmsnorm(x, gain, eps=1e-6):
    """ch:dl-normalization — no mean subtraction, just scale."""
    return x / np.sqrt((x ** 2).mean(-1, keepdims=True) + eps) * gain


def softmax(z, axis=-1):
    z = z - z.max(axis=axis, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=axis, keepdims=True)


def silu(x):
    return x / (1 + np.exp(-x))


def attention(x, p, trace):
    T = x.shape[0]
    q = (x @ p["wq"]).reshape(T, H, D_HEAD).transpose(1, 0, 2)   # (H, T, dh)
    k = (x @ p["wk"]).reshape(T, H, D_HEAD).transpose(1, 0, 2)
    v = (x @ p["wv"]).reshape(T, H, D_HEAD).transpose(1, 0, 2)
    trace["q"] = q.shape

    scores = q @ k.transpose(0, 2, 1) / np.sqrt(D_HEAD)          # (H, T, T)
    trace["scores"] = scores.shape
    # Causal mask, ch:tf-masking-kv: position t may not see t' > t.
    mask = np.triu(np.full((T, T), -np.inf), 1)
    weights = softmax(scores + mask)
    assert np.allclose(weights.sum(-1), 1.0), "attention rows must be distributions"
    assert np.allclose(np.triu(weights, 1), 0.0), "no attention to future positions"

    out = (weights @ v).transpose(1, 0, 2).reshape(T, D)          # (T, D)
    return out @ p["wo"]


def ffn(x, p):
    """Gated FFN — three matrices, not two (shazeer2020glu)."""
    return (silu(x @ p["w_gate"]) * (x @ p["w_up"])) @ p["w_down"]


def forward(token_ids, verbose=True):
    T = len(token_ids)
    trace = {}
    h = params["embed"][token_ids]                                # (T, D)
    if verbose:
        print(f"{'stage':<28} {'shape':>14}")
        print(f"{'token ids':<28} {str((T,)):>14}")
        print(f"{'after embedding':<28} {str(h.shape):>14}")
    assert h.shape == (T, D)

    for i, p in enumerate(params["blocks"]):
        h = h + attention(rmsnorm(h, p["n1_gain"]), p, trace)     # eq:attn-sublayer
        assert h.shape == (T, D), "attention sublayer must preserve shape"
        h = h + ffn(rmsnorm(h, p["n2_gain"]), p)                  # eq:ffn-sublayer
        assert h.shape == (T, D), "ffn sublayer must preserve shape"
        if verbose and i == 0:
            print(f"{'  qkv per head':<28} {str(trace['q']):>14}")
            print(f"{'  attention scores':<28} {str(trace['scores']):>14}")
            print(f"{'after block 1':<28} {str(h.shape):>14}")

    h = rmsnorm(h, params["final_norm_gain"])                     # eq:final-norm
    if verbose:
        print(f"{'after block ' + str(L):<28} {str(h.shape):>14}")
        print(f"{'after final norm':<28} {str(h.shape):>14}")

    last = h[-1]                                                  # (D,)
    logits = last @ params["embed"].T                             # weight tying
    if verbose:
        print(f"{'last position only':<28} {str(last.shape):>14}")
        print(f"{'logits':<28} {str(logits.shape):>14}")
    assert logits.shape == (V,)
    return logits


tokens = rng.integers(0, V, size=12)
logits = forward(tokens)
probs = softmax(logits)

print(f"\nlogit range        : [{logits.min():+.3f}, {logits.max():+.3f}]")
print(f"probabilities sum  : {probs.sum():.6f}")
print(f"top-5 token ids    : {np.argsort(-probs)[:5].tolist()}")
print(f"entropy            : {-(probs * np.log(probs + 1e-12)).sum():.4f} nats")
print(f"uniform entropy    : {np.log(V):.4f} nats  (untrained model, so close)")

# The shape invariance of eq:residual-stream-sum, verified across lengths.
print(f"\n{'sequence length':>16} {'logits shape':>14}")
for T in (1, 5, 40):
    lg = forward(rng.integers(0, V, size=T), verbose=False)
    print(f"{T:>16} {str(lg.shape):>14}")
print("\nThe logit vector is (|V|,) whatever the input length — the model maps "
      "any sequence to one distribution over the next token, which is "
      "equation (eq:llm-as-function).")
```

Next, the parameter accounting, checked against a real configuration:

```python {tier=A name=parameter-accounting}
"""Compute a model's parameter count from its configuration and check it."""

CONFIGS = {
    # (layers, width, ffn width, vocab, heads, gated FFN, tied embeddings)
    "GPT-2 small":   dict(L=12, d=768,  d_ff=3072,  V=50257, gated=False, tied=True),
    "GPT-2 XL":      dict(L=48, d=1600, d_ff=6400,  V=50257, gated=False, tied=True),
    "7B-class":      dict(L=32, d=4096, d_ff=11008, V=32000, gated=True,  tied=False),
    "13B-class":     dict(L=40, d=5120, d_ff=13824, V=32000, gated=True,  tied=False),
}

PUBLISHED = {"GPT-2 small": 124e6, "GPT-2 XL": 1558e6,
             "7B-class": 6.74e9, "13B-class": 13.0e9}


def count_params(L, d, d_ff, V, gated, tied):
    attn = 4 * d * d                      # eq:block-params
    ff = (3 if gated else 2) * d * d_ff
    blocks = L * (attn + ff)
    embed = V * d
    unembed = 0 if tied else V * d
    return dict(blocks=blocks, attn=L * attn, ff=L * ff,
                embed=embed, unembed=unembed,
                total=blocks + embed + unembed)


print(f"{'model':<14} {'computed':>11} {'published':>11} {'error':>8} "
      f"{'embed share':>12} {'FFN share of block':>20}")
for name, cfg in CONFIGS.items():
    c = count_params(**cfg)
    pub = PUBLISHED[name]
    embed_share = (c["embed"] + c["unembed"]) / c["total"]
    ff_share = c["ff"] / c["blocks"]
    print(f"{name:<14} {c['total'] / 1e9:>10.3f}B {pub / 1e9:>10.3f}B "
          f"{abs(c['total'] - pub) / pub:>7.1%} {embed_share:>12.1%} "
          f"{ff_share:>20.1%}")

print("""
Three things to read off.

The accounting is accurate to well under 1% against published figures, using
nothing but the config. It omits biases, normalisation gains and position
embeddings, all of which are O(Ld) rather than O(Ld^2) and so vanish at scale.
If YOUR computed count is off by more than a per cent or two, the configuration
is not what you think it is — that is the check this listing is for.

The embedding share collapses with scale: 31% of GPT-2 small, 2.5% of a 13B
model. That is why weight tying matters most exactly where models are smallest,
and why vocabulary size is a real design constraint for a small model and a
rounding error for a large one.

And the FFN is almost exactly two-thirds of every block, in every configuration
here. Attention gets the attention; the feed-forward network holds the
parameters.""")
```

## 9. Practical Example

A team is choosing between two models for a feature where speed matters. One is
called "3B" and the other "7B". The names suggest a 2.3x difference in
everything. But the two models are not the same shape. The differences that
matter for serving do not scale in line with the name.

```python {tier=A name=model-shape-comparison}
"""What a model's configuration tells you that its parameter count does not."""

MODELS = {
    "A (3B, wide)":   dict(L=26, d=3072, d_ff=8192,  V=32000, h=24, kv_h=24),
    "B (3B, deep)":   dict(L=40, d=2560, d_ff=6912,  V=32000, h=20, kv_h=20),
    "C (7B, GQA)":    dict(L=32, d=4096, d_ff=11008, V=32000, h=32, kv_h=8),
}

BYTES = 2                      # bf16
CONTEXT = 8192
BATCH = 16


def analyse(L, d, d_ff, V, h, kv_h):
    d_head = d // h
    params = L * (4 * d * d + 3 * d * d_ff) + 2 * V * d
    weights_gb = params * BYTES / 1e9
    # KV cache: 2 (K and V) x layers x kv_heads x head_dim x tokens x bytes
    kv_per_token = 2 * L * kv_h * d_head * BYTES
    kv_gb = kv_per_token * CONTEXT * BATCH / 1e9
    return dict(params=params, weights_gb=weights_gb,
                kv_per_token=kv_per_token, kv_gb=kv_gb,
                depth=L, flops_per_token=2 * params)


print(f"context {CONTEXT:,}, batch {BATCH}, bf16\n")
print(f"{'model':<15} {'params':>9} {'weights':>9} {'KV/token':>10} "
      f"{'KV total':>10} {'total GB':>10} {'depth':>7}")
rows = {}
for name, cfg in MODELS.items():
    a = analyse(**cfg)
    rows[name] = a
    total = a["weights_gb"] + a["kv_gb"]
    print(f"{name:<15} {a['params'] / 1e9:>8.2f}B {a['weights_gb']:>8.1f}G "
          f"{a['kv_per_token']:>9,}B {a['kv_gb']:>9.1f}G {total:>9.1f}G "
          f"{a['depth']:>7}")

a, b, c = rows["A (3B, wide)"], rows["B (3B, deep)"], rows["C (7B, GQA)"]
print(f"\nA and B are both '3B' and differ by "
      f"{abs(a['params'] - b['params']) / a['params']:.1%} in parameters.")
print(f"  KV cache per token : {a['kv_per_token']:,} vs {b['kv_per_token']:,} "
      f"({b['kv_per_token'] / a['kv_per_token']:.2f}x)")
print(f"  depth              : {a['depth']} vs {b['depth']} layers "
      f"-> B has {b['depth'] / a['depth']:.2f}x the sequential steps per token")

print(f"\nC is {c['params'] / a['params']:.1f}x A's parameters, but its KV "
      f"cache per token is {c['kv_per_token'] / a['kv_per_token']:.2f}x —")
print(f"grouped-query attention ({MODELS['C (7B, GQA)']['h']} query heads, "
      f"{MODELS['C (7B, GQA)']['kv_h']} KV heads) decouples the two.")

print(f"\ntotal memory at this batch and context:")
for name in rows:
    r = rows[name]
    print(f"  {name:<15} {r['weights_gb'] + r['kv_gb']:>6.1f} GB "
          f"({r['kv_gb'] / (r['weights_gb'] + r['kv_gb']):.0%} of it cache)")

print("""
The parameter count answers one question — how much arithmetic per token — and
is silent on the two that decide serving.

Depth sets the sequential critical path: decoding is one token at a time, so a
40-layer model has 40 sequential dependencies per token against a 26-layer
model's 26, at identical parameter count. That shows up directly in inter-token
latency and cannot be batched away.

And the KV cache is a function of layers, KV heads and head dimension, with no
term in the parameter count at all. C has more than twice A's parameters and a
SMALLER cache per token, because grouped-query attention decoupled them. At
batch 16 and 8k context the cache is a large share of total memory, which is
what actually limits concurrency.

'3B' and '7B' are marketing. The configuration is the specification.""")
```

> PRODUCTION TIP: Read the config file, not the model name. The number of
> layers, the number of KV heads and the head dimension decide how the model
> behaves when you serve it. Two models with the same parameter count can differ
> by a factor of two in cache memory and in sequential depth (how many steps
> must run one after another).

## 10. Production Considerations

**Log the shapes once, at startup.** When a model loads, compute and log the
sequence length, the batch size, and the KV-cache memory they lead to. Most
memory surprises show up in that arithmetic before any request arrives.

**Check the parameter count against the config.** `parameter-accounting` takes
seconds. It catches a wrong configuration — a wrong `d_ff`, or an embedding
that is untied when you did not expect it — before it turns into an
out-of-memory failure.

**Do not compute logits for all positions at inference.** It costs roughly as
much as the rest of the forward pass. Every serving stack gets this right;
home-made inference code often does not.

**Version the tokenizer, the template, and the weights together.** In practice
all three are part of $f_\theta$, even though only one of them is stored in the
checkpoint ({{ch:mle-registry}}). Change one without the others and you have
quietly changed the function.

**Blame the right layer.** {{tbl:not-in-the-model}} is your checklist. Before
you dig into a model's behaviour, find out whether that behaviour is a model
property at all. Most of the time it is a question about decoding or the
template, and those are far cheaper to fix.

## 11. Common Mistakes

**Beginners:**

*Believing temperature is a model property.* Temperature is applied to the
logits after the model has finished. See {{tbl:not-in-the-model}}.

*Thinking the model chooses a token.* It produces a distribution. Choosing is
covered in {{ch:llm-decoding}}, and it happens outside $f_\theta$.

*Confusing the length of the logit vector with the sequence length.* Logits are
$|V|$-dimensional — one per vocabulary item — not $T$-dimensional.

**Experienced practitioners:**

*Comparing models by parameter count alone.* `model-shape-comparison` shows
that depth and KV configuration decide how a model serves, and neither shows up
in the count.

*Leaving out the final norm when writing a model from scratch.* The logit scale
then depends on the input, which means a temperature nobody controls
{{eq:scale-is-temperature}}. This is the exact bug that broke
{{ch:fm-pretraining}}'s listing.

*Assuming the FFN is a minor part.* It is two-thirds of every block, in both
parameters and FLOPs.

*Forgetting that the template is part of the input.* A model does not know it is
in a conversation. It sees role markers that were inserted before tokenization.

## 12. Failure Modes

**Shape mismatch in a modified model.** *Symptom:* a crash, if you are lucky. If
you are unlucky, a silently wrong result, because broadcasting happened to work.
(*Broadcasting* is when a library stretches a smaller array to fit a bigger one
automatically.) *Detection:* the shape assertions in `llm-forward-pass`.
Broadcasting is what makes this dangerous — numpy and torch will happily combine
$(T, d)$ with $(d,)$ without complaint.

**Missing or misplaced causal mask.** *Symptom:* an excellent training loss but
incoherent generated text. The model learned to read the answer, because it
could see future tokens. *Detection:* the `np.triu(weights, 1) == 0`
assertion, and the generation check from {{ch:tf-masking-kv}}.

**Uncontrolled logit scale.** *Symptom:* a model that acts as if its temperature
is wrong, and does not react as expected when you change the temperature.
*Cause:* a missing final norm, or an unembedding whose scale drifted.

**Cache growing past memory in the middle of a conversation.** *Symptom:*
failures that track conversation length rather than how many requests come in.
*Detection:* the cache arithmetic in `model-shape-comparison`, computed at the
maximum context length rather than the typical one.

**Configuration and weights do not match.** The config claims a different
`d_ff` or number of heads than the checkpoint really has. *Symptom:* it loads
fine, then produces nonsense. *Detection:* the parameter-count check.

## 13. Alternatives

{#tbl:llm-architecture-variants caption="Variants on the standard decoder-only stack that change the trace in this chapter. The first three are near-universal now; the last two change the shape story materially."}

| Variant | Changes | Effect on this chapter's trace |
|---|---|---|
| Pre-norm ({{cite:vaswani2017}} post-norm originally) | norm position | stabilises deep stacks; the trace shown |
| RMSNorm ({{cite:zhang2019rmsnorm}}) | drops mean subtraction | cheaper, same shapes |
| SwiGLU ({{cite:shazeer2020glu}}) | 3 FFN matrices | FFN parameters rise 1.5x |
| RoPE ({{cite:su2021rope}}) | position applied in attention | no separate position embedding |
| Grouped-query attention | fewer KV heads | KV cache shrinks; parameters barely move |
| Mixture of experts | routed FFN | total ≫ active parameters; $2N$ identity breaks |

**Which ones change the function, and which change the cost.** RMSNorm, SwiGLU
and GQA (grouped-query attention) all change the function the model computes.
RoPE changes where position information enters, but not the shapes. **Mixture of
experts is the one that breaks this chapter's accounting.** In a *mixture of
experts* model, each token is sent to only a few of many FFN "experts". So
{{eq:total-params}} counts parameters that a given token never uses. The
parameter count then stops predicting FLOPs, and "model size" becomes unclear
({{ch:res-moe}}). It is like a hospital with a hundred doctors where each
patient sees only two: the staff count does not tell you the cost of one visit.

## 14. Evaluation

**Is the implementation correct?** Here are five checks. All are cheap:

1. **Shapes** at every stage — the assertions in `llm-forward-pass`.
2. **Attention rows sum to 1**, and are zero above the diagonal (no peeking at
   future tokens).
3. **Logits have length $|V|$** — not $T$, and not $d$.
4. **The parameter count matches the configuration** to within a few per cent.
5. **The loss at initialisation is $\approx\log|V|$** ({{ch:fm-pretraining}}).
   As {{sec:5-formal-explanation}} notes, this is really a check on the logit
   scale, and so on the final norm.

**Is the model behaving?** That question belongs to the rest of this part. The
first step is always to place the blame. Use {{tbl:not-in-the-model}} to find
out whether the behaviour you are looking at is a model property at all. A
surprising number of model investigations end at that table.

## 15. Advanced Concepts

**The residual stream as an object to study.**
{{maturity:EMERGING}} {{eq:residual-stream-sum}} makes the final representation
a sum of contributions. So you can work out how much each head and each layer
pushed a given logit up or down. This breakdown is the foundation of most
*mechanistic interpretability* work — research that tries to reverse-engineer
what a model is doing inside ({{part:27}}).

**Logit lens.** {{maturity:EMERGING}} You apply the unembedding to the residual
stream of a middle layer, to see what the model would predict if it stopped
there. It works because the stream lives in the same space all the way through —
{{eq:residual-stream-sum}} again.

**The trade-off in weight tying.** {{maturity:ESTABLISHED}}
{{cite:press2017tying}} saves $|V|d$ parameters. But it forces the embedding and
unembedding to be transposes of each other, and that is a real restriction.
Large models more and more often untie them, because the saving stops mattering
at their size.

**Multi-token prediction.** {{maturity:EMERGING}} The model predicts several
future tokens at each position, which changes the codomain (the output space) of
{{eq:llm-as-function}}. Two things motivate it. One is speculative decoding, a
speed-up method. The other is the observation that predicting one token at a
time is an arbitrary choice of step size ({{ch:nlp-subword}}).

**Depth versus width for a fixed number of parameters.** {{maturity:EMERGING}}
This is the trade-off that `model-shape-comparison` exposes. A deeper model has
more steps that must run in order, and is often more capable per parameter. A
wider model runs better in parallel. The best choice depends on serving limits
as much as on quality.

## 16. Connection to Previous Chapters

**Looking back.** {{ch:tf-architectures}} built the stack this chapter follows.
The parameter split from {{ch:tf-ffn-residual}} is {{eq:block-params}}. The
causal mask from {{ch:tf-masking-kv}} is checked in `llm-forward-pass`, and its
KV-cache accounting is what `model-shape-comparison` computes. The
$2N$-per-token identity from {{ch:tf-complexity}} (about two FLOPs per
parameter per token) sits under every cost figure here. {{ch:tf-embeddings}}
gave us weight tying. The initial-loss failure in {{ch:fm-pretraining}} is
{{eq:scale-is-temperature}} in practice. The template from
{{ch:fm-instruction-tuning}} runs before the first line of this chapter's trace.

**Looking ahead.** {{ch:llm-next-token}} takes {{eq:next-token-distribution}}
and asks what its probabilities mean. {{ch:llm-decoding}} covers everything that
happens to the logit vector afterwards. {{ch:llm-inference}} follows the KV
cache. {{ch:llm-prompt-lifecycle}} wraps the whole trace inside the serving
path. {{part:23}} builds the systems that run it, and {{part:27}} uses
{{eq:residual-stream-sum}} for interpretability.

## 17. Exercises

**Beginner**

1. Say what an LLM is as a function. Give its domain (what goes in) and
   codomain (what comes out).
2. For $T = 20$, $d = 512$, $|V| = 32000$: what is the shape after embedding,
   after block 3, and of the logits?
3. Why is only the last position unembedded at inference?

**Intermediate**

4. Compute the parameter count for $L=24$, $d=2048$, $d_{\text{ff}}=5632$,
   $|V|=32000$, with a gated FFN and tied embeddings.
5. Using {{eq:scale-is-temperature}}, show that doubling the final norm's gain
   is the same as halving the temperature.
6. Two models have the same parameter count. One has 24 layers of width 2048;
   the other has 48 of width 1448. Compare their KV cache per token and their
   sequential depth.

**Advanced**

7. Derive {{eq:residual-stream-sum}} and state its three consequences.
8. Prove that leaving out the final norm makes the effective temperature depend
   on the input. Describe the symptom a user would report.
9. Explain why mixture of experts makes {{eq:total-params}} much less useful.
   Suggest what should be reported instead of "parameter count".

**Implementation**

10. Extend `llm-forward-pass` with a KV cache. Assert that cached, step-by-step
    decoding gives bit-identical logits to recomputing everything.
11. Implement the logit lens: unembed every layer's residual stream and show how
    the top prediction changes with depth.
12. Add RoPE to the attention function. Check that relative positions behave
    as {{ch:tf-positional}} describes.
13. Remove the final norm on purpose. Measure how the logit scale varies with
    input length, and turn that spread into an equivalent range of temperatures.

**Reasoning**

14. A user reports that the model is "too random". List every place in the
    pipeline that could cause this, in the order you would check them.
15. Explain why a model does not "know" it is in a conversation, and what makes
    it act as though it does.

## 18. Interview Questions

**Beginner**

1. What does an LLM output?
2. What shape is the logit vector, and why?
3. Where is temperature applied?

**Intermediate**

4. Walk through a forward pass, giving the shapes.
5. What is the residual stream, and why does its shape never change?
6. Compute a model's parameter count from its config.

**Senior**

7. Two models are both called 7B. What do you need to know before you choose?
8. What is the final norm for, and what breaks without it?
9. A user says the model is behaving badly. How do you decide whether the model
   is really to blame?

**Systems**

10. What would you log when a model loads, and why?
11. Why is computing logits for every position wasteful at inference, but
    necessary in training?

## 19. Research Questions

**Is one token at a time the right step size?**
The codomain of {{eq:llm-as-function}} is a distribution over single tokens.
That choice comes from the arbitrary way text is cut into pieces in
{{ch:nlp-subword}}. Multi-token prediction changes it. Measure quality and speed
against how many tokens are predicted at once, to find where the trade-off
balances.

**What is the right depth-to-width ratio under a serving limit?**
`model-shape-comparison` shows that depth costs sequential latency and width
costs parallel FLOPs. Optimise for a latency target instead of for loss. See how
far the answer moves away from the shape that is best for loss.

**How much does weight tying cost at scale?** It saves $|V|d$ parameters and
forces the two matrices to be transposes. Measure the quality cost as a function
of model size. Find the crossover point where untying starts to pay off.

**Can the residual stream's contributions be credited reliably?**
{{eq:residual-stream-sum}} makes the breakdown exact. But to credit a
*behaviour* to one term, the terms must each mean something on their own. The
nonlinear steps between them work against that. Working out when the breakdown
can be interpreted is still largely an open problem.

## 20. Chapter Summary

An LLM is a function. It maps a sequence of tokens to a vector of logits over
the vocabulary {{eq:llm-as-function}}. A softmax turns those logits into a
distribution over the next token {{eq:next-token-distribution}}. **That is the
whole of what the model does.** It does not choose a token. It has no
temperature. It has no idea of a conversation beyond the role markers that a
template put into its input.

The trace is short, and every shape is fixed. Token IDs pick rows of the
embedding matrix to give $T\times d$. Each of the $L$ blocks reads the residual
stream, computes an attention or feed-forward contribution, and *adds* it back,
so the shape stays the same. A final normalisation is applied. Then the last row
alone is multiplied by the unembedding matrix to give $|V|$ logits.

**The fact that the shape never changes is the key structural fact.**
{{eq:residual-stream-sum}} shows that the final representation is the embedding
plus the sum of every sublayer's contribution. That is why gradients reach layer
1 directly. It is why blocks may do almost nothing. And it is why the stream is a
shared workspace rather than a pipeline.

**The final norm carries real weight; it is not decoration.**
{{eq:scale-is-temperature}} shows that scaling the logits by $c$ is exactly
sampling at temperature $1/c$. So without normalisation, the effective
temperature is set by whatever size the residual stream happens to have. That is
the bug that broke the initial-loss check in {{ch:fm-pretraining}}.

**You can compute the parameter count, but it is not the full description.**
{{eq:total-params}} matches published sizes to within a few per cent. The
breakdown matters more than the total. The FFN is two-thirds of every block. The
embedding's share falls from a fifth at GPT-2 small to under 4% at 13B. At the
same time, `model-shape-comparison` shows two models with the same parameter
count that differ sharply in KV-cache memory and sequential depth. Neither of
those shows up in the count, and both decide how the model behaves in serving.

Finally, {{tbl:not-in-the-model}}: temperature, context length, system-prompt
privilege, valid JSON, calling tools, stopping, and streaming all live outside
$f_\theta$. Most complaints about model behaviour are really complaints about
one of those. The first debugging step in this whole part is deciding which one.

## 21. Further Reading

{{cite:vaswani2017}} is still the reference for the block structure. But the
architecture in this chapter differs from it in three ways, all of which became
standard later: pre-normalisation, RMSNorm, and a gated feed-forward network.
Reading it today is most useful for seeing which of its choices survived.

Section §2 of {{cite:touvron2023llama}} is the clearest published description of
a modern configuration. It is detailed enough that you can check
`parameter-accounting` against it — and that exercise is worth doing.

Read {{cite:radford2019}} for the decoder-only design and for the observation
that a single next-token predictor can act as a general-purpose interface. Its
§2 is only two pages.

Read {{cite:press2017tying}} for weight tying. It is a short paper about a
one-line change with a measurable effect. It is also a good example of how much
of this architecture is a pile of small decisions rather than one grand design.

**Where to go next:** {{ch:llm-next-token}} asks what the numbers in the logit
vector really mean. Does a probability of 0.7 mean the model is right 70% of the
time? And what follows when it does not?
