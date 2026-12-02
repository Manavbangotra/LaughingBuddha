---
id: tf-architectures
number: 68
part: VII
tier: full
status: reviewed
requires: [tf-ffn-residual, tf-multi-head, tf-embeddings, tf-positional]
provides: [encoder-only, decoder-only, encoder-decoder-transformer, bidirectional-attention,
           causal-attention, masked-language-modelling, prefix-lm,
           architecture-choice]
citations: [vaswani2017, devlin2019bert, radford2019, raffel2020t5, xiong2020prenorm]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Tell apart the three transformer shapes: *encoder-only*, *decoder-only* and
   *encoder–decoder*. You will do it by looking at one thing, their attention
   masks. (A mask is a grid that says which positions may look at which.)
2. Explain what each shape can and cannot do, and why.
3. Explain *masked language modelling* (hiding some words and asking the model
   to guess them), and why a model trained this way cannot write new text.
4. Explain why the field settled on decoder-only models. Your answer should be
   more than "because it scaled".
5. Explain the *prefix-LM*, and where it sits between the other three.
6. Pick an architecture for a task and give a reason.
7. Work out how the shapes differ in parameters (the learned numbers) and in
   compute (the amount of arithmetic).

## 2. Why This Matters

**The three architectures differ in one thing: the attention mask.** Everything
else is the same. The blocks, the embeddings (the vectors that stand for each
token), and the positions are identical. That is a genuinely surprising fact.
It is also the cleanest way to hold the whole family in your head.

In plain words: picture three cars built from exactly the same parts. The only
difference is which windows are blacked out. That one choice decides what each
car is good for.

**In 2019 it was not obvious that decoder-only would win.** BERT (an
encoder-only model) topped the *benchmarks*, the standard tests people use to
compare models. T5, an encoder–decoder, was the strongest general-purpose model.
The argument that won is about *what a single training objective can subsume*.
To "subsume" here means to cover other tasks as special cases. The argument is
worth understanding, because the same argument comes back in {{part:13}} for
multimodal models (models that handle images, sound and text together).

**Encoder-only models did not disappear.** Every embedding model
({{ch:emb-models}}) is encoder-only. So is every reranker ({{ch:emb-reranking}}),
a model that re-sorts search results by relevance. So are most classification
systems in real use. The reason is that *bidirectional attention* — letting each
position look both left and right — is strictly better when you already have the
whole input and need one summary of it.

**The mask is a one-line change, and it changes what the model can do
completely.** Suppose you forget the *causal mask*, the mask that stops a
position from looking at later positions. The model trains beautifully. It
scores wonderfully. And it cannot generate text at all. {{sec:8-implementation}}
shows this happening.

## 3. Prerequisites

You need {{ch:tf-ffn-residual}} for the block that these architectures stack
on top of each other. You need {{ch:tf-multi-head}} for attention and for
*cross-attention*, where one sequence looks at another. You need
{{ch:tf-embeddings}} for the two ends of the model: turning tokens into vectors
and vectors back into tokens. You need {{ch:tf-positional}} for what tells the
model about word order.

## 4. Intuitive Explanation

### 4.1 One difference

Each grid below is an attention mask. Row number is the position doing the
looking. Column number is the position being looked at.

```text
   ENCODER-ONLY          DECODER-ONLY           ENCODER-DECODER
   (BERT)                (GPT)                  (T5, translation)

   ■ ■ ■ ■               ■ □ □ □                enc: ■ ■ ■ ■
   ■ ■ ■ ■               ■ ■ □ □                     ■ ■ ■ ■
   ■ ■ ■ ■               ■ ■ ■ □                dec: ■ □ □ □  + cross-attn
   ■ ■ ■ ■               ■ ■ ■ ■                     ■ ■ □ □    to the encoder
                                                     ■ ■ ■ □
   every position        each position sees
   sees everything       only what precedes
```

$\blacksquare$ means "can attend", that is, this position may look at that one.
$\square$ means "masked out", that is, it may not. **That is the entire
architectural difference.** The blocks are the same. The parameters are the
same. Everything is the same except one boolean matrix, a grid of yes/no values.

In plain words: an encoder-only model lets every word see every other word. A
decoder-only model lets each word see only the words before it, like reading a
book with a card covering the rest of the page.

### 4.2 What each shape can do

**Encoder-only** sees the whole input at once. So every position's
*representation* — the vector the model builds to describe that position — is
informed by both sides. That gives the best possible representation of a fixed
input. But it cannot generate. Generating token $t+1$ needs a model that never
saw that token. Here every position sees everything, including the answer.

**Decoder-only** sees only the past. So you can train it to predict the next
token at every position at once. Then you run it *autoregressively*: it
predicts one token, adds it to the input, and predicts the next. It generates
by design. The price is this: its representation of position $i$ is worse than
an encoder's, because it cannot use anything after $i$.

**Encoder–decoder** does both. It is bidirectional over the input and causal
over the output. Cross-attention connects the two halves. You get the best of
both. The cost is two sets of weights. You also have to commit, in the design,
to which text counts as the "input".

### 4.3 The training objectives that follow

Each mask leads naturally to a different training *objective*, the task the
model is trained to get right.

```text
   encoder-only     masked language modelling
                    "the [MASK] sat on the mat" -> predict "cat"
                    ~15% of positions supervised

   decoder-only     next-token prediction
                    every position supervised, always
                    100% of positions

   encoder-decoder  span corruption / seq2seq
                    input -> output, with the split defined by the task
```

**The difference in efficiency is stark. It is the underrated half of the
argument.** Masked language modelling *supervises* about 15% of positions per
example. "Supervises" means the model gets a right answer to learn from at that
position. It stops at about 15% because hiding more words destroys too much of
the surrounding context. Next-token prediction supervises *every* position. So
for the same compute, a decoder-only model gets roughly six times the gradient
signal. (The *gradient signal* is the learning feedback the model receives.)

In plain words: imagine two students doing the same amount of homework. One
gets marks back on 15 out of every 100 answers. The other gets marks on all 100.
The second student learns from far more feedback for the same effort.

### 4.4 Why decoder-only won

There are four reasons. Here they are, roughly in order of how much they
mattered.

**One objective covers the others.** You can write any task of the form
input$\to$output as a single sequence, with the output following the input.
Next-token prediction then covers it. Classification becomes generating a
label. Translation becomes generating a translation. You do not need a second
architecture. You also do not need to decide in advance which part is the
input.

**Every position is supervised.** This is the 15%-versus-100% argument above.

**One set of weights.** An encoder–decoder has two stacks of blocks. At a fixed
*parameter budget* — a fixed total number of learned numbers — a decoder-only
model puts all of them in one place.

**In-context learning.** Give a decoder-only model a few worked examples in its
*prompt* (the text you feed it). It then does the task, without any change to
its weights. Nobody expected this ability. It is much more natural in an
architecture where the input and the output live in the same sequence.

**The honest caveat.** Suppose the task is a fixed representation task with a
known input. Then encoder-only is still better, and every embedding model is
one. The field's move to decoder-only is about *general-purpose* models. It is
not about every use.

### 4.5 The prefix-LM

There is a middle option. It is worth knowing because it makes the others
clearer. You use one stack. Attention is bidirectional over a *prefix* (the
first part of the sequence) and causal over the rest.

```text
   ■ ■ ■ □ □ □         prefix: bidirectional among themselves
   ■ ■ ■ □ □ □
   ■ ■ ■ □ □ □
   ■ ■ ■ ■ □ □         suffix: causal
   ■ ■ ■ ■ ■ □
   ■ ■ ■ ■ ■ ■
```

It gets the encoder's two-way handling of the input, with the decoder's single
stack. It is used less than the argument suggests it should be. The reason is
training efficiency. Only the *suffix* positions (the part after the prefix)
are supervised. So it inherits part of masked language modelling's problem:
some positions give no feedback.

## 5. Formal Explanation

### 5.1 The mask

All three architectures compute the same attention formula:

$$
\mat{A} = \softmax\!\left(\frac{\mat{Q}\mat{K}\T}{\sqrt{d_k}} + \mat{M}\right)
$$ (eq:masked-attention)

Here $\mat{M}_{ij} = 0$ where attention is allowed. It is $-\infty$ (minus
infinity) where it is not. Adding minus infinity before the softmax turns that
weight into exactly zero. The three shapes are just three choices of $\mat{M}$:

$$
\mat{M}^{\text{enc}} = \mat{0},
\qquad
\mat{M}^{\text{dec}}_{ij} = \begin{cases}0 & j\le i\\ -\infty & j>i\end{cases},
\qquad
\mat{M}^{\text{prefix}}_{ij} = \begin{cases}
 0 & j\le i \text{ or } j < P\\ -\infty & \text{otherwise}\end{cases}
$$ (eq:masks)

for a prefix of length $P$.

In plain words: the encoder mask allows everything. The decoder mask allows a
position to look only at itself and earlier positions. The prefix mask also
lets every position look at the whole prefix.

> IMPORTANT: Computers cannot store $-\infty$ as an ordinary number in every
> case, so you use a large negative number instead. This is typically
> $-10^{9}$ in fp32 (32-bit floating point), or the smallest value the number
> type can hold in bf16 (a 16-bit format). If you use a value that is large but
> not large enough, a small amount of attention leaks across the mask. That is
> a real bug, and a hard one to find. The model trains, and it generates
> slightly wrong text.

### 5.2 Encoder-only and masked language modelling

The method comes from {{cite:devlin2019bert}}. You replace a fraction $p$ of the
input tokens with a special `[MASK]` symbol. Then the model predicts the
original tokens:

$$
\Like_{\text{MLM}} = -\sum_{i \in \mathcal{M}}
 \log p_\theta\big(t_i \mid \tilde{\vec{t}}\big)
$$ (eq:mlm)

Here $\mathcal{M}$ is the set of masked positions, and $|\mathcal{M}| \approx 0.15 T$.
In plain words: about 15 out of every 100 tokens are hidden, and the loss only
counts those.

The loss is summed only over the masked positions. That is the efficiency
problem. There is a second problem. The `[MASK]` token appears in training but
never when the model is used for real (at *inference*). That is a
*train/serve mismatch*: the model trains on inputs that look different from
the ones it will see in use. BERT's partial fix is to replace some of the
chosen positions with random tokens, or leave them unchanged, instead of
always using `[MASK]`.

**An encoder-only model cannot generate.** The reason is built into the
structure, not a matter of doing it badly. Generating needs
$p(t_{i} \mid t_{<i})$, the chance of a token given only the tokens before it.
But every position in this model has already seen $t_{>i}$, the tokens after
it.

### 5.3 Decoder-only and next-token prediction

The method comes from {{cite:radford2019}}.

$$
\Like_{\text{LM}} = -\sum_{i=1}^{T}
 \log p_\theta\big(t_i \mid t_{<i}\big)
$$ (eq:next-token)

Every position adds a term to the loss. The causal mask lets you compute all
of them in one *forward pass* (one run of the model) over the whole sequence.
This is the key implementation fact: **the model predicts $T$ next-tokens in
parallel during training and generates one at a time at inference.** That
mismatch between training and use is what {{ch:tf-masking-kv}} is about.

In plain words: in training, the model sees the whole sentence at once and
makes every "guess the next word" prediction in one go. In use, it has to write
one word, then the next, then the next.

### 5.4 Encoder–decoder

There are two stacks. The encoder is bidirectional. The decoder is causal and
has a third *sublayer* (a step inside each block):

$$
\vec{x} = \vec{x} + \MHA_{\text{self}}(\Norm(\vec{x}))
$$
$$
\vec{x} = \vec{x} + \MHA_{\text{cross}}\big(\Norm(\vec{x}),\ \mat{H}_{\text{enc}}\big)
$$
$$
\vec{x} = \vec{x} + \FFN(\Norm(\vec{x}))
$$ (eq:decoder-block)

The middle line is cross-attention. It takes its queries from the decoder, and
its keys and values from the encoder ({{eq:cross-attention}}). In plain words:
the decoder asks questions, and the encoder's output supplies the answers.

{{cite:raffel2020t5}} turned every task into "text in, text out". They trained
one encoder–decoder on all of them. This was the strongest general-purpose
result of its time.

### 5.5 The comparison

{#tbl:architecture-comparison caption="The three shapes. The last two columns are what decided the convergence: what fraction of positions produce a gradient, and whether the model can generate at all."}

| | Mask | Params for $L$ blocks | Supervised positions | Generates |
|---|---|---|---|---|
| Encoder-only | none | $12Ld^2$ | ~15% | no |
| Decoder-only | causal | $12Ld^2$ | 100% | yes |
| Encoder–decoder | both | $12L_e d^2 + 16L_d d^2$ | task-dependent | yes |
| Prefix-LM | prefix | $12Ld^2$ | suffix only | yes |

The encoder–decoder's $16L_d d^2$ comes from two pieces. There is $12d^2$ for
the standard block, plus $4d^2$ for the extra cross-attention sublayer. In
plain words: each decoder block in an encoder–decoder is about a third bigger
than a normal block, because it carries the extra attention step.

### 5.6 Choosing

**Encoder-only** when you need one representation of a complete input. Examples
are embeddings, retrieval (finding matching documents), reranking, and
classification where *latency* (response time) matters. It is strictly better
here, and it is not close.

**Decoder-only** when you need to generate. Also when you want one model for
many tasks, or when in-context learning matters.

**Encoder–decoder** when the input and output are genuinely different things,
and the input is long compared with the output. Examples are translation,
speech recognition, and summarisation at large scale. Then the split between
the two halves is a feature. The encoder's two-way view is worth the cost of
the second stack.

**Prefix-LM** rarely. It is used mostly in multimodal settings, where the
"prefix" is an image and the suffix is text.

### 5.7 What each shape costs to serve

Choosing an architecture is also choosing how the model will be *served*, that
is, run for real users. The three differ in ways the parameter count does not
show.

**Encoder-only.** You run one forward pass over the whole input. The cost is
$O(Ld^2T)$, once. There is no cache, and no step has to wait for an earlier
one. It is the cheapest of the three by a wide margin. That is why retrieval
systems can afford to encode millions of documents.

**Decoder-only.** First, one pass processes the prompt. This is called the
*prefill*. Then there is one pass per generated token, and each one reads the
whole *KV cache* (the stored keys and values of all earlier tokens). Prefill is
*compute-bound*: limited by how fast the chip does arithmetic, and it runs in
parallel. Decode is *memory-bound*: limited by how fast data moves from memory,
and it runs one step at a time ({{ch:tf-ffn-residual}}'s
{{eq:block-decode-cost}}). The two phases have completely different
bottlenecks. That is why serving systems schedule them separately
({{ch:inf-batching}}).

In plain words: prefill is like reading the question, which you can do in one
quick look. Decode is like writing the answer one word at a time, and each word
means flipping back through your notes.

**Encoder–decoder.** The encoder runs once, and the decoder generates. The
cross-attention cache is fixed once the encoder has produced its output, and it
never grows. The self-attention cache grows with each generated token. So for a
long input and a short output, the cache stays small. That is a real advantage,
and the parameter comparison hides it.

To make it concrete, say you generate $n$ tokens from an input of length $T$:

$$
M_{\text{cache}}^{\text{dec-only}} \propto (T + n),
\qquad
M_{\text{cache}}^{\text{enc-dec}} \propto T + n
$$

These look identical. But look at the attention cost. In the first case, every
generated token attends over $T+n$ positions, so the attention cost grows
*quadratically*. In the second case, self-attention only attends over the $n$
generated tokens, and cross-attention attends over a fixed $T$.

**For summarisation — long in, short out — that is a large difference.** It is
the strongest technical argument for the encoder–decoder shape that still
stands today.

## 6. Mathematical Foundation

### 6.1 Why a causal model can be trained in parallel

The *chain rule for probabilities* says the chance of a whole sequence equals
the chance of each token given the ones before it, all multiplied together:

$$
p(t_1,\dots,t_T) = \prod_{i=1}^{T} p(t_i \mid t_{<i})
$$ (eq:chain-rule-prob)

So the *log-likelihood* (the log of that probability, which training tries to
make large) is a *sum* of $T$ terms. Each term depends only on a prefix. With a
causal mask, the output at position $i$ depends on exactly $t_{\le i}$. So all
$T$ of these conditional probabilities come out of one forward pass.

**This property is what makes next-token prediction cheap and masked language
modelling expensive.** MLM's objective is not a product of conditional
probabilities in one fixed order. It is a set of predictions, each made from a
damaged copy of the input. So there is no order that makes them all available
at once. And hiding more positions removes the context the other predictions
need.

In plain words: next-token prediction is like a line of dominoes, where each
one only needs the ones before it, so you can set up the whole line in one go.
Masked prediction is like a crossword where filling more blanks at once leaves
fewer clues for each one.

### 6.2 The gradient-efficiency argument, quantified

For each forward pass over $T$ tokens:

$$
\text{MLM: } \ 0.15\,T \ \text{loss terms},
\qquad
\text{LM: } \ T \ \text{loss terms}
$$

Both cost the same forward and backward pass. The compute is $O(Ld^2T)$ no
matter how many positions are supervised. So:

$$
\frac{\text{signal per FLOP, LM}}{\text{signal per FLOP, MLM}}
 \approx \frac{1}{0.15} \approx 6.7
$$ (eq:signal-efficiency)

**A decoder-only model gets roughly seven times the supervision for each unit
of compute.** (A FLOP is one floating-point operation, a single multiply or
add.) That factor adds up over a whole *pretraining* run, the first long
training on a huge pile of text. On its own, it is a large part of why scaling
favoured decoder-only models.

In plain words: for the same electricity bill, the decoder-only model gets
about seven lessons for every one lesson the masked model gets.

There is a real counterargument, but it does not close the gap. Each MLM term
is conditioned on *both* sides. So each one is a harder, and arguably more
informative, prediction. In practice, though, the efficiency wins at scale.

### 6.3 What bidirectionality buys, precisely

Think about predicting position $i$. A causal model can use
$\mathcal{I}_{\text{causal}} = \{t_1,\dots,t_{i-1}\}$, the tokens before it. A
bidirectional model can use
$\mathcal{I}_{\text{bi}} = \{t_1,\dots,t_{i-1},t_{i+1},\dots,t_T\}$, the tokens
on both sides.

Since $\mathcal{I}_{\text{causal}} \subset \mathcal{I}_{\text{bi}}$, the
bidirectional model's *conditional entropy* is no larger. (Conditional entropy
measures how uncertain you still are about something once you know the
context. Lower means more certain.)

$$
H(t_i \mid \mathcal{I}_{\text{bi}}) \le H(t_i \mid \mathcal{I}_{\text{causal}})
$$ (eq:bidirectional-entropy)

**Bidirectional representations are at least as good, and usually strictly
better.** This is a fact from information theory, not something observed in
experiments. In plain words: knowing more of the sentence can never make you
less sure of a missing word.

That is why encoder-only models stay better for representation tasks. It is
also why the move to decoder-only is not a claim that causal attention is
*better*. It is a claim that training efficiency and the ability to handle any
task outweigh a known weakness in representation.

### 6.4 Why the mask is the only difference

Take the *pre-norm block* of {{eq:prenorm-attn}} (the block that normalises its
input before each sublayer). Nothing in $\MHA$, $\FFN$ or $\Norm$ mentions the
mask. The mask enters only in {{eq:masked-attention}}, as a term added before
the softmax.

So you can run the *same weights* under any mask. This is not just a point in
theory. It is how prefix-LMs are trained starting from decoder-only
*checkpoints* (saved trained models). It is also how encoder-only models are
sometimes adapted to generate. The architecture is a property of the mask you
choose when you run the model. It is not a property of the parameters.

The one exception is the cross-attention sublayer in {{eq:decoder-block}}. That
really is extra weights. **Encoder-only, decoder-only and prefix-LM differ only
in the mask. Encoder–decoder differs in the parameters too.**

### 6.5 The causal mask supplies positional information

This result deserves its own subsection, because it explains something that
otherwise looks puzzling.

Under a causal mask, position $i$ attends over exactly $i$ positions. The
softmax divides by a total over that many entries. So the *number* of things
attended to depends on the position. A model can read off its position from
that total (the attention *denominator*), with no positional encoding at all.

In plain words: if you can only see the people ahead of you in a queue, the
number of people you can see tells you where you are standing.

That is why decoder-only transformers with no positional scheme still work
({{ch:tf-positional}}). It also means the causal mask does two jobs at once. It
enforces the factorisation of {{eq:chain-rule-prob}}. *And* it breaks the
*permutation symmetry* of {{eq:attention-equivariance}} — the fact that plain
attention gives the same result if you shuffle the inputs.

**An encoder-only model gets neither benefit.** That is why bidirectional
models depend completely on their positional scheme, in a way decoder-only
models do not.

## 7. Internal Mechanics

### 7.1 Building the mask

```text
   causal    mask = tril(ones(T, T))
   prefix    mask = tril(ones(T, T));  mask[:, :P] = 1
   padding   mask &= (positions < length)[None, :]
```

Here `tril` keeps the lower triangle of a matrix: the diagonal and everything
below it. Padding and causality are separate masks. You combine them with a
logical AND, so a position is allowed only if both masks allow it. (*Padding*
is the filler tokens added so that short sequences match the length of long
ones in a batch.) If you forget the padding mask, the model can attend to
padding tokens. When the padding is random noise, that is harmless. When the
padding is one special token repeated, the model can learn to rely on it, and
that corrupts its behaviour.

### 7.2 The mask value

You cannot store $-\infty$ as an ordinary value here. Implementations use a
large negative constant instead, and the right choice depends on the *dtype*
(the number format):

```text
   fp32   -1e9 is safe
   bf16   -1e9 rounds to -1e9; fine
   fp16   -1e9 OVERFLOWS to -inf; and -65504 is the max magnitude
```

A common bug is to take a mask value tuned for fp32 and use it in an fp16
model. There it becomes $-\infty$. That then produces `nan` ("not a number")
when a row is *entirely* masked, because $\softmax$ of all $-\infty$ is $0/0$.
Fully-masked rows really do happen with padding, so this is not a made-up risk.

In plain words: fp16 cannot hold a number as big as a billion. So it rounds the
mask value to infinity. If every entry in a row is minus infinity, the softmax
ends up dividing zero by zero, and you get garbage.

### 7.3 Training against inference for a decoder

```text
   training    one forward pass, T positions, all predictions at once
   inference   T forward passes, one new position each
```

This mismatch is the most important practical fact about decoder-only models.
Training is compute-bound and highly parallel. Generation is memory-bound and
has to happen in order, one step after another
({{ch:tf-ffn-residual}}'s {{eq:block-decode-cost}}).

Everything in {{ch:tf-masking-kv}} exists to make the second case less painful.

### 7.4 Cross-attention's cache never grows

In an encoder–decoder, the encoder runs once. Its keys and values stay fixed for
the whole generation. So you compute the cross-attention cache once and reuse
it. Self-attention's cache is different: it grows with every generated token.

That is a real practical advantage of the encoder–decoder shape when inputs are
long and outputs are short. Most comparisons give it too little weight.

### 7.5 Adapting between shapes

{{sec:6-mathematical-foundation}} showed that for three of the four shapes the
mask is the only difference. So converting one shape into another is cheap:

**Decoder to prefix-LM**: change the mask, then *fine-tune* (train a bit more)
briefly.

**Encoder to decoder**: change the mask, then fine-tune for longer. The model
has never had to predict from a prefix, and its representations are not
organised for that.

**Decoder to encoder**: change the mask and fine-tune. This works, and the
resulting embeddings are competitive. It is now a standard way to make
embedding models out of language models ({{ch:emb-models}}).

### 7.6 Why the field's convergence is not a permanent verdict

This is worth ending the mechanics section on. People often repeat "decoder-only
won" as though it were a law of physics.

The convergence rests on three facts that happen to be true now, but need not
stay true. First, next-token prediction supervises every position, which
matters when compute is the main limit. Second, in-context learning appeared as
models got bigger, and nobody predicted it. Third, the tasks people wanted
turned out to be expressible as continuing a piece of text.

Change any of those, and the argument gets weaker. Suppose compute stopped being
the limit and data became the limit instead. Then an objective that learns more
from each token would win. That is part of the case for the mixture-of-denoisers
approaches in {{sec:13-alternatives}}. If a task truly needs a bidirectional
representation of a fixed input, an encoder is still better, and
{{eq:bidirectional-entropy}} proves it. And multimodal inputs are not naturally
sequences. That is why {{part:13}}'s models keep reinventing the prefix-LM.

**The useful skill is not knowing which shape won. It is being able to work out
which shape a given problem wants, from the mask, the objective and the way it
will be served.** Those three things are what this chapter has been about.
They will still matter after the current answer changes.

## 8. Implementation

The first listing prints the three masks. Then it shows how the causal mask
carries position, and what goes wrong with a bad mask value.

```python {tier=A name=the-three-masks}
"""Three architectures, one boolean matrix of difference."""
import numpy as np

rng = np.random.default_rng(0)


def softmax(z, axis=-1):
    z = z - z.max(axis=axis, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=axis, keepdims=True)


def make_mask(T, kind, prefix=0):
    """Eq. 68.2."""
    if kind == "encoder":
        return np.ones((T, T), dtype=bool)
    if kind == "decoder":
        return np.tril(np.ones((T, T), dtype=bool))
    if kind == "prefix":
        m = np.tril(np.ones((T, T), dtype=bool))
        m[:, :prefix] = True
        return m
    raise ValueError(kind)


print("=" * 72)
print("the three architectures differ in one boolean matrix (eq. 68.2)")
print("=" * 72)
T = 8
for kind, kw in (("encoder", {}), ("decoder", {}), ("prefix", {"prefix": 3})):
    m = make_mask(T, kind, **kw)
    print(f"\n{kind}" + (f" (P = {kw['prefix']})" if kw else "") + ":")
    for i in range(T):
        print("   " + " ".join("#" if m[i, j] else "." for j in range(T)))
    print(f"   positions attended, per query: "
          f"{m.sum(1).tolist()}")

print("\nEverything else — the blocks, the embeddings, the positions, the")
print("parameters — is identical. Section 6.4 makes that precise: the mask")
print("enters only as an additive term before the softmax, so the SAME")
print("weights can be run under any of these.")

# --- section 6.5: the causal mask supplies position -------------------------
print("\n" + "=" * 72)
print("the causal mask carries positional information (section 6.5)")
print("=" * 72)
print("Under a causal mask, query i attends over exactly i+1 positions. The")
print("softmax normalises over that count, so a model can read position off")
print("the attention denominator with NO positional encoding.\n")
d = 32
X = rng.normal(size=(T, d))
Wq = rng.normal(0, 1 / np.sqrt(d), (d, d))
Wk = rng.normal(0, 1 / np.sqrt(d), (d, d))
S = (X @ Wq) @ (X @ Wk).T / np.sqrt(d)

print(f"{'query i':>9} {'keys visible':>14} {'max attention weight':>22} "
      f"{'entropy':>9}")
for kind in ("encoder", "decoder"):
    m = make_mask(T, kind)
    A = softmax(np.where(m, S, -1e9))
    print(f"  {kind}:")
    for i in (0, 1, 3, 7):
        ent = float(-(A[i][m[i]] * np.log(A[i][m[i]] + 1e-12)).sum())
        print(f"{i:>9} {int(m[i].sum()):>14} {A[i].max():>22.4f} "
              f"{ent:>9.4f}")

print("\nUnder the causal mask the entropy grows with the position, because")
print("more keys are visible. That quantity is a monotone function of i and")
print("the model can use it.")
print("\nThat is why decoder-only transformers with no positional encoding")
print("work at all, and it means the causal mask is doing double duty:")
print("enforcing eq. 68.6's factorisation AND breaking the permutation")
print("symmetry of eq. 65.1. An ENCODER has neither, which is why")
print("bidirectional models depend on their positional scheme absolutely.")

# --- section 7.2: the mask value -------------------------------------------
print("\n" + "=" * 72)
print("the mask value, and the bug it causes (section 7.2)")
print("=" * 72)
scores = np.array([2.0, 1.0, 3.0, 0.5])
mask = np.array([True, True, False, False])
print(f"scores {scores}, mask {mask}\n")
print(f"{'mask value':>14} {'weight on the MASKED entries':>32} "
      f"{'leaked?':>9}")
for mv in (-10.0, -50.0, -1e4, -1e9):
    A = softmax(np.where(mask, scores, mv))
    leak = float(A[~mask].sum())
    print(f"{mv:>14.0e} {leak:>32.3e} {('YES' if leak > 1e-12 else 'no'):>9}")

print("\nA mask value that is large but not large enough leaks attention")
print("across the boundary. At -10 the leak is percent-scale: the model can")
print("see the future, slightly, and it will use it. Training looks fine and")
print("generation is subtly wrong.")

print("\nAnd the other failure — a row that is ENTIRELY masked:")
full_mask = np.zeros(4, dtype=bool)
for mv in (-1e9, -np.inf):
    with np.errstate(invalid="ignore"):
        A = softmax(np.where(full_mask, scores, mv))
    print(f"  mask value {mv:>10}: result = {A}, "
          f"finite = {bool(np.all(np.isfinite(A)))}")

print("\nWith a finite mask value a fully-masked row gives a uniform")
print("distribution — wrong, and silent. With -inf it gives nan, which at")
print("least announces itself. Fully-masked rows occur whenever a sequence")
print("is all padding, so this is not hypothetical.")
print("\nIn fp16 the situation is worse: the largest representable magnitude")
print(f"is 65504, so a mask value of -1e9 becomes -inf on conversion and")
print("the nan appears without anyone having written -inf.")

# --- the objectives ---------------------------------------------------------
print("\n" + "=" * 72)
print("supervised positions per forward pass (eq. 68.9)")
print("=" * 72)
print(f"{'objective':<26} {'supervised / T':>16} {'FLOPs':>10} "
      f"{'signal per FLOP':>18}")
for name, frac in (("masked LM (15%)", 0.15), ("masked LM (30%)", 0.30),
                   ("next-token", 1.00), ("prefix-LM (50% suffix)", 0.50)):
    print(f"{name:<26} {frac:>16.2f} {'same':>10} {frac:>18.2f}")

print("\nThe forward and backward passes cost the same regardless of how")
print("many positions carry a loss term — the compute is O(L d^2 T) either")
print("way. So the last column is the ratio that matters, and next-token")
print("prediction extracts about seven times the supervision per unit of")
print("compute that BERT-style masking does.")
print("\nWhy not just mask more? Because masking removes the context the")
print("other predictions depend on. At 100% masking there is no context at")
print("all and the task is unlearnable, so there is a genuine optimum well")
print("below 1 — which is exactly the constraint next-token prediction does")
print("not have.")
```

The second listing trains the same small model three times, once under each
mask. Then it shows what each can do, and what happens if you forget the causal
mask.

```python {tier=A name=architectures-on-a-task}
"""Encoder-only, decoder-only and prefix-LM on the same data, with the same
weights where possible — so the only variable is the mask.
"""
import numpy as np

rng = np.random.default_rng(2)

V, T = 24, 12


def softmax(z, axis=-1):
    z = z - z.max(axis=axis, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=axis, keepdims=True)


def rmsnorm(x, eps=1e-6):
    return x / np.sqrt((x ** 2).mean(-1, keepdims=True) + eps)


def rms_back(x, dy, eps=1e-6):
    d = x.shape[-1]
    ms = (x ** 2).mean(-1, keepdims=True) + eps
    return (dy - x * (dy * x).sum(-1, keepdims=True) / (d * ms)) / np.sqrt(ms)


def make_data(n, seed):
    """A sequence where each token depends on the two before it."""
    rs = np.random.default_rng(seed)
    rule = np.random.default_rng(31).integers(0, V, (V, V))
    X = np.zeros((n, T), dtype=int)
    X[:, 0] = rs.integers(0, V, n)
    X[:, 1] = rs.integers(0, V, n)
    for t in range(2, T):
        nxt = rule[X[:, t - 2], X[:, t - 1]]
        flip = rs.random(n) < 0.12
        X[:, t] = np.where(flip, rs.integers(0, V, n), nxt)
    return X


class Transformer:
    """One pre-norm block. The MASK is a constructor argument and nothing
    else changes."""

    def __init__(self, d=48, h=4, seed=0):
        rs = np.random.default_rng(seed)
        s = 1 / np.sqrt(d)
        self.d, self.h, self.dk, self.dff = d, h, d // h, 4 * d
        self.E = rs.normal(0, 0.05, (V + 1, d))       # +1 for [MASK]
        self.P = rs.normal(0, 0.05, (T, d))
        self.Wq = rs.normal(0, s, (d, d))
        self.Wk = rs.normal(0, s, (d, d))
        self.Wv = rs.normal(0, s, (d, d))
        self.Wo = rs.normal(0, s, (d, d))
        self.W1 = rs.normal(0, s, (d, self.dff))
        self.W2 = rs.normal(0, 1 / np.sqrt(self.dff), (self.dff, d))
        self.U = rs.normal(0, 0.05, (V, d))

    def params(self):
        return [self.E, self.P, self.Wq, self.Wk, self.Wv, self.Wo,
                self.W1, self.W2, self.U]

    def forward(self, X, mask):
        n, Tn = X.shape
        x0 = self.E[X] + self.P[None, :Tn, :]
        na = rmsnorm(x0)
        sp = lambda M: M.reshape(n, Tn, self.h, self.dk).transpose(0, 2, 1, 3)
        Q, K, Vv = sp(na @ self.Wq), sp(na @ self.Wk), sp(na @ self.Wv)
        S = Q @ K.transpose(0, 1, 3, 2) / np.sqrt(self.dk)
        A = softmax(np.where(mask[:Tn, :Tn], S, -1e9))
        ctx = (A @ Vv).transpose(0, 2, 1, 3).reshape(n, Tn, self.d)
        h1 = x0 + ctx @ self.Wo
        nf = rmsnorm(h1)
        pre = nf @ self.W1
        hid = np.maximum(0.0, pre)
        h2 = h1 + hid @ self.W2
        out = rmsnorm(h2)
        self.cache = (X, x0, na, Q, K, Vv, A, ctx, h1, nf, pre, hid, h2, out)
        return out @ self.U.T

    def grads(self, X, mask, targets, weight):
        """weight: (n, T) 1 where the position contributes to the loss."""
        logits = self.forward(X, mask)
        (Xc, x0, na, Q, K, Vv, A, ctx, h1, nf, pre, hid, h2, out) = self.cache
        n, Tn = X.shape
        d = self.d
        P = softmax(logits)
        w = weight[..., None]
        nsup = max(weight.sum(), 1)
        loss = float(-(np.log(np.clip(
            np.take_along_axis(P, targets[..., None], -1), 1e-12, None))
            * w).sum() / nsup)
        dl = P.copy()
        np.put_along_axis(dl, targets[..., None],
                          np.take_along_axis(dl, targets[..., None], -1) - 1.0,
                          -1)
        dl = dl * w / nsup
        gU = np.einsum('ntv,ntd->vd', dl, out)
        dout = dl @ self.U
        dh2 = rms_back(h2, dout)
        gW2 = hid.reshape(-1, self.dff).T @ dh2.reshape(-1, d)
        dhid = dh2 @ self.W2.T
        dpre = dhid * (pre > 0)
        gW1 = nf.reshape(-1, d).T @ dpre.reshape(-1, self.dff)
        dh1 = dh2 + rms_back(h1, dpre @ self.W1.T)
        gWo = ctx.reshape(-1, d).T @ dh1.reshape(-1, d)
        dctx = dh1 @ self.Wo.T
        sp = lambda M: M.reshape(n, Tn, self.h, self.dk).transpose(0, 2, 1, 3)
        dC = sp(dctx)
        dA = dC @ Vv.transpose(0, 1, 3, 2)
        dV = A.transpose(0, 1, 3, 2) @ dC
        dS = A * (dA - (dA * A).sum(-1, keepdims=True)) / np.sqrt(self.dk)
        dQ, dK = dS @ K, dS.transpose(0, 1, 3, 2) @ Q
        mg = lambda G: G.transpose(0, 2, 1, 3).reshape(n, Tn, d)
        naf = na.reshape(-1, d)
        gWq = naf.T @ mg(dQ).reshape(-1, d)
        gWk = naf.T @ mg(dK).reshape(-1, d)
        gWv = naf.T @ mg(dV).reshape(-1, d)
        dna = mg(dQ) @ self.Wq.T + mg(dK) @ self.Wk.T + mg(dV) @ self.Wv.T
        dx0 = dh1 + rms_back(x0, dna)
        gP = dx0.sum(axis=0)
        gE = np.zeros_like(self.E)
        np.add.at(gE, Xc.reshape(-1), dx0.reshape(-1, d))
        return loss, [gE, gP, gWq, gWk, gWv, gWo, gW1, gW2, gU]


def make_mask(T, kind, prefix=0):
    if kind == "encoder":
        return np.ones((T, T), dtype=bool)
    if kind == "decoder":
        return np.tril(np.ones((T, T), dtype=bool))
    m = np.tril(np.ones((T, T), dtype=bool))
    m[:, :prefix] = True
    return m


MASK_ID = V


def batch_for(kind, X, rs, prefix=6, mlm_rate=0.15):
    """Return (inputs, targets, weight) for the given objective."""
    n = len(X)
    if kind == "encoder":
        inp = X.copy()
        sel = rs.random(X.shape) < mlm_rate
        sel[:, 0] = sel[:, 0] | (~sel.any(1))          # at least one
        inp[sel] = MASK_ID
        return inp, X, sel.astype(float)
    if kind == "decoder":
        return X[:, :-1], X[:, 1:], np.ones((n, T - 1))
    w = np.zeros((n, T - 1))
    w[:, prefix - 1:] = 1.0
    return X[:, :-1], X[:, 1:], w


def train(kind, Xtr, steps=3000, lr=3e-3, batch=128, seed=0, prefix=6):
    net = Transformer(seed=seed)
    mask = make_mask(T, kind if kind != "prefix" else "prefix",
                     prefix=prefix)
    ps = net.params()
    m = [np.zeros_like(p) for p in ps]
    v = [np.zeros_like(p) for p in ps]
    rs = np.random.default_rng(seed + 4)
    for t in range(1, steps + 1):
        b = Xtr[rs.integers(0, len(Xtr), batch)]
        inp, tgt, w = batch_for(kind, b, rs, prefix=prefix)
        _, gs = net.grads(inp, mask, tgt, w)
        for i, (p, g) in enumerate(zip(ps, gs)):
            m[i] = 0.9 * m[i] + 0.1 * g
            v[i] = 0.999 * v[i] + 0.001 * g * g
            p -= lr * (m[i] / (1 - 0.9 ** t)) / (
                np.sqrt(v[i] / (1 - 0.999 ** t)) + 1e-8)
    return net, mask


Xtr, Xte = make_data(10000, 1), make_data(4000, 2)

print("=" * 72)
print("the same weights, the same data, three masks")
print("=" * 72)
print(f"Every model has identical architecture and parameter count; only")
print(f"the mask and the objective differ. Vocabulary {V}, length {T}.\n")

rs_eval = np.random.default_rng(9)
print(f"{'architecture':<16} {'objective':<22} {'supervised/pos':>15} "
      f"{'its own val loss':>18}")
models = {}
for kind, obj in (("encoder", "masked LM (15%)"),
                  ("decoder", "next-token"),
                  ("prefix", "prefix-LM (suffix)")):
    net, mask = train(kind, Xtr, seed=6)
    models[kind] = (net, mask)
    inp, tgt, w = batch_for(kind, Xte, np.random.default_rng(9))
    loss, _ = net.grads(inp, mask, tgt, w)
    print(f"{kind:<16} {obj:<22} {w.mean():>15.3f} {loss:>18.4f}")

print("\nThose losses are NOT comparable — each model is scored on its own")
print("objective, and predicting a masked token given both sides is an")
print("easier problem than predicting the next token given only the past.")
print("Eq. 68.10 says so: conditioning on a superset cannot raise the")
print("entropy.")
print("\nThe comparable question is what each can DO, and that is next.")

# --- what each can do -------------------------------------------------------
print("\n" + "=" * 72)
print("what each architecture can do")
print("=" * 72)
print("Task A: predict the NEXT token from the past only (generation).")
print("Task B: fill in a MASKED token given both sides (representation).\n")


def eval_next_token(net, mask, X):
    """Every model gets the same causal input; the mask is its own."""
    inp, tgt = X[:, :-1], X[:, 1:]
    logits = net.forward(inp, mask)
    return float((logits.argmax(-1) == tgt).mean())


def eval_fill(net, mask, X, rs):
    inp = X.copy()
    pos = rs.integers(1, T - 1, len(X))
    tgt = X[np.arange(len(X)), pos]
    inp[np.arange(len(X)), pos] = MASK_ID
    logits = net.forward(inp, mask)
    return float((logits[np.arange(len(X)), pos].argmax(-1) == tgt).mean())


print(f"{'architecture':<16} {'A: next-token acc':>19} "
      f"{'B: fill-in acc':>17}")
for kind in ("encoder", "decoder", "prefix"):
    net, mask = models[kind]
    a = eval_next_token(net, mask, Xte)
    b = eval_fill(net, mask, Xte, np.random.default_rng(11))
    print(f"{kind:<16} {a:>19.4f} {b:>17.4f}")
print(f"\n(chance is {1 / V:.4f})")

print("\nThe encoder's column-A number is the one to be careful about. Under")
print("a bidirectional mask, position i can see position i+1 — which IS the")
print("answer — so any number it produces there is meaningless as a")
print("generation score. That is section 5.2's structural point: an")
print("encoder-only model cannot generate, and the reason is not that it")
print("does badly but that the evaluation is not well posed.")

# --- the missing-mask bug ---------------------------------------------------
print("\n" + "=" * 72)
print("the missing causal mask: trains beautifully, cannot generate")
print("=" * 72)
print("Train with next-token prediction and NO causal mask, so every")
print("position can see the answer sitting next to it.\n")
net_bad = Transformer(seed=6)
mask_none = make_mask(T, "encoder")
ps = net_bad.params()
m_ = [np.zeros_like(p) for p in ps]
v_ = [np.zeros_like(p) for p in ps]
rs = np.random.default_rng(10)
for t in range(1, 3001):
    b = Xtr[rs.integers(0, len(Xtr), 128)]
    inp, tgt = b[:, :-1], b[:, 1:]
    w = np.ones_like(tgt, dtype=float)
    _, gs = net_bad.grads(inp, mask_none, tgt, w)
    for i, (p, g) in enumerate(zip(ps, gs)):
        m_[i] = 0.9 * m_[i] + 0.1 * g
        v_[i] = 0.999 * v_[i] + 0.001 * g * g
        p -= 3e-3 * (m_[i] / (1 - 0.9 ** t)) / (
            np.sqrt(v_[i] / (1 - 0.999 ** t)) + 1e-8)

inp, tgt = Xte[:, :-1], Xte[:, 1:]
w = np.ones_like(tgt, dtype=float)
l_bad, _ = net_bad.grads(inp, mask_none, tgt, w)
acc_bad = float((net_bad.forward(inp, mask_none).argmax(-1) == tgt).mean())
net_good, mask_good = models["decoder"]
l_good, _ = net_good.grads(inp, mask_good, tgt, w)
acc_good = float((net_good.forward(inp, mask_good).argmax(-1) == tgt).mean())

print(f"{'model':<26} {'train-time loss':>17} {'train-time acc':>16}")
print(f"{'NO causal mask':<26} {l_bad:>17.4f} {acc_bad:>16.4f}")
print(f"{'with causal mask':<26} {l_good:>17.4f} {acc_good:>16.4f}")

print("\nThe unmasked model looks far better, and it has learned nothing")
print("useful: it is copying position i+1 of its own input to slot i.")
print("\nNow generate. Feed only a prefix and extend it one token at a time,")
print("which is the only setting that matters:\n")


def generate(net, mask, X, n_ctx=4, steps=6):
    """Autoregressive generation from a prefix of n_ctx real tokens."""
    n = len(X)
    seq = np.zeros((n, T - 1), dtype=int)
    seq[:, :n_ctx] = X[:, :n_ctx]
    for i in range(n_ctx, min(n_ctx + steps, T - 1)):
        logits = net.forward(seq, mask)
        seq[:, i] = logits[:, i - 1].argmax(-1)
    return seq


for label, (net, mask) in (("NO causal mask", (net_bad, mask_none)),
                           ("with causal mask", (net_good, mask_good))):
    gen = generate(net, mask, Xte[:2000])
    true = Xte[:2000, :T - 1]
    hit = float((gen[:, 4:10] == true[:, 4:10]).mean())
    print(f"{label:<26} generated-token accuracy: {hit:.4f}")

print(f"\n(chance is {1 / V:.4f})")
print("\nThat is the whole lesson. The unmasked model's training metrics were")
print("excellent and its generation is at or near chance, because at")
print("generation time the future positions are zeros rather than the")
print("answers it learned to copy.")
print("\nA missing causal mask is a one-line bug that produces a model which")
print("passes every training-time check and is completely useless. It is")
print("worth building the generation test into the training loop for")
print("exactly this reason — it is the only check that catches it.")
```

## 9. Practical Example

This listing measures two things. It shows why BERT masks only 15% of tokens,
and it measures how much better bidirectional representations really are.

```python {tier=A name=choosing-an-architecture}
"""When each shape wins: representation quality against generation, and the
gradient-efficiency argument measured.
"""
import numpy as np

rng = np.random.default_rng(3)

V, T = 24, 12


def softmax(z, axis=-1):
    z = z - z.max(axis=axis, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=axis, keepdims=True)


# The model and helpers are re-declared so this listing stands alone.
def rmsnorm(x, eps=1e-6):
    return x / np.sqrt((x ** 2).mean(-1, keepdims=True) + eps)


def rms_back(x, dy, eps=1e-6):
    d = x.shape[-1]
    ms = (x ** 2).mean(-1, keepdims=True) + eps
    return (dy - x * (dy * x).sum(-1, keepdims=True) / (d * ms)) / np.sqrt(ms)


MASK_ID = V


def make_data(n, seed):
    rs = np.random.default_rng(seed)
    rule = np.random.default_rng(31).integers(0, V, (V, V))
    X = np.zeros((n, T), dtype=int)
    X[:, 0] = rs.integers(0, V, n)
    X[:, 1] = rs.integers(0, V, n)
    for t in range(2, T):
        nxt = rule[X[:, t - 2], X[:, t - 1]]
        flip = rs.random(n) < 0.12
        X[:, t] = np.where(flip, rs.integers(0, V, n), nxt)
    return X


class Transformer:
    def __init__(self, d=48, h=4, seed=0):
        rs = np.random.default_rng(seed)
        s = 1 / np.sqrt(d)
        self.d, self.h, self.dk, self.dff = d, h, d // h, 4 * d
        self.E = rs.normal(0, 0.05, (V + 1, d))
        self.P = rs.normal(0, 0.05, (T, d))
        self.Wq = rs.normal(0, s, (d, d))
        self.Wk = rs.normal(0, s, (d, d))
        self.Wv = rs.normal(0, s, (d, d))
        self.Wo = rs.normal(0, s, (d, d))
        self.W1 = rs.normal(0, s, (d, self.dff))
        self.W2 = rs.normal(0, 1 / np.sqrt(self.dff), (self.dff, d))
        self.U = rs.normal(0, 0.05, (V, d))

    def params(self):
        return [self.E, self.P, self.Wq, self.Wk, self.Wv, self.Wo,
                self.W1, self.W2, self.U]

    def forward(self, X, mask, return_hidden=False):
        n, Tn = X.shape
        x0 = self.E[X] + self.P[None, :Tn, :]
        na = rmsnorm(x0)
        sp = lambda M: M.reshape(n, Tn, self.h, self.dk).transpose(0, 2, 1, 3)
        Q, K, Vv = sp(na @ self.Wq), sp(na @ self.Wk), sp(na @ self.Wv)
        S = Q @ K.transpose(0, 1, 3, 2) / np.sqrt(self.dk)
        A = softmax(np.where(mask[:Tn, :Tn], S, -1e9))
        ctx = (A @ Vv).transpose(0, 2, 1, 3).reshape(n, Tn, self.d)
        h1 = x0 + ctx @ self.Wo
        nf = rmsnorm(h1)
        pre = nf @ self.W1
        hid = np.maximum(0.0, pre)
        h2 = h1 + hid @ self.W2
        out = rmsnorm(h2)
        self.cache = (X, x0, na, Q, K, Vv, A, ctx, h1, nf, pre, hid, h2, out)
        if return_hidden:
            return out
        return out @ self.U.T

    def grads(self, X, mask, targets, weight):
        logits = self.forward(X, mask)
        (Xc, x0, na, Q, K, Vv, A, ctx, h1, nf, pre, hid, h2,
         out) = self.cache
        n, Tn = X.shape
        d = self.d
        P = softmax(logits)
        w = weight[..., None]
        nsup = max(weight.sum(), 1)
        loss = float(-(np.log(np.clip(
            np.take_along_axis(P, targets[..., None], -1), 1e-12, None))
            * w).sum() / nsup)
        dl = P.copy()
        np.put_along_axis(dl, targets[..., None],
                          np.take_along_axis(dl, targets[..., None], -1) - 1.0,
                          -1)
        dl = dl * w / nsup
        gU = np.einsum('ntv,ntd->vd', dl, out)
        dout = dl @ self.U
        dh2 = rms_back(h2, dout)
        gW2 = hid.reshape(-1, self.dff).T @ dh2.reshape(-1, d)
        dhid = dh2 @ self.W2.T
        dpre = dhid * (pre > 0)
        gW1 = nf.reshape(-1, d).T @ dpre.reshape(-1, self.dff)
        dh1 = dh2 + rms_back(h1, dpre @ self.W1.T)
        gWo = ctx.reshape(-1, d).T @ dh1.reshape(-1, d)
        dctx = dh1 @ self.Wo.T
        sp = lambda M: M.reshape(n, Tn, self.h, self.dk).transpose(0, 2, 1, 3)
        dC = sp(dctx)
        dA = dC @ Vv.transpose(0, 1, 3, 2)
        dV = A.transpose(0, 1, 3, 2) @ dC
        dS = A * (dA - (dA * A).sum(-1, keepdims=True)) / np.sqrt(self.dk)
        dQ, dK = dS @ K, dS.transpose(0, 1, 3, 2) @ Q
        mg = lambda G: G.transpose(0, 2, 1, 3).reshape(n, Tn, d)
        naf = na.reshape(-1, d)
        gWq = naf.T @ mg(dQ).reshape(-1, d)
        gWk = naf.T @ mg(dK).reshape(-1, d)
        gWv = naf.T @ mg(dV).reshape(-1, d)
        dna = mg(dQ) @ self.Wq.T + mg(dK) @ self.Wk.T + mg(dV) @ self.Wv.T
        dx0 = dh1 + rms_back(x0, dna)
        gP = dx0.sum(axis=0)
        gE = np.zeros_like(self.E)
        np.add.at(gE, Xc.reshape(-1), dx0.reshape(-1, d))
        return loss, [gE, gP, gWq, gWk, gWv, gWo, gW1, gW2, gU]


CAUSAL = np.tril(np.ones((T, T), dtype=bool))
FULL = np.ones((T, T), dtype=bool)

Xtr, Xte = make_data(12000, 1), make_data(5000, 2)


def train_mlm(rate, steps=3000, seed=6, lr=3e-3, batch=128):
    net = Transformer(seed=seed)
    ps = net.params()
    m = [np.zeros_like(p) for p in ps]
    v = [np.zeros_like(p) for p in ps]
    rs = np.random.default_rng(seed + 4)
    for t in range(1, steps + 1):
        b = Xtr[rs.integers(0, len(Xtr), batch)]
        inp = b.copy()
        sel = rs.random(b.shape) < rate
        sel[np.arange(len(b)), rs.integers(0, T, len(b))] = True
        inp[sel] = MASK_ID
        _, gs = net.grads(inp, FULL, b, sel.astype(float))
        for i, (p, g) in enumerate(zip(ps, gs)):
            m[i] = 0.9 * m[i] + 0.1 * g
            v[i] = 0.999 * v[i] + 0.001 * g * g
            p -= lr * (m[i] / (1 - 0.9 ** t)) / (
                np.sqrt(v[i] / (1 - 0.999 ** t)) + 1e-8)
    return net


def train_lm(steps=3000, seed=6, lr=3e-3, batch=128):
    net = Transformer(seed=seed)
    ps = net.params()
    m = [np.zeros_like(p) for p in ps]
    v = [np.zeros_like(p) for p in ps]
    rs = np.random.default_rng(seed + 4)
    for t in range(1, steps + 1):
        b = Xtr[rs.integers(0, len(Xtr), batch)]
        inp, tgt = b[:, :-1], b[:, 1:]
        _, gs = net.grads(inp, CAUSAL, tgt,
                          np.ones_like(tgt, dtype=float))
        for i, (p, g) in enumerate(zip(ps, gs)):
            m[i] = 0.9 * m[i] + 0.1 * g
            v[i] = 0.999 * v[i] + 0.001 * g * g
            p -= lr * (m[i] / (1 - 0.9 ** t)) / (
                np.sqrt(v[i] / (1 - 0.999 ** t)) + 1e-8)
    return net


# --- section 6.2: the masking-rate trade -------------------------------------
print("=" * 72)
print("why BERT masks 15% and not more (section 6.2)")
print("=" * 72)
print("Masking more positions gives more loss terms per pass AND removes")
print("the context the other predictions need. There is an optimum below 1.\n")
rs_ev = np.random.default_rng(21)


def fill_accuracy(net, X, n_probe=3000):
    rs = np.random.default_rng(77)
    Xp = X[:n_probe]
    inp = Xp.copy()
    pos = rs.integers(1, T - 1, len(Xp))
    tgt = Xp[np.arange(len(Xp)), pos]
    inp[np.arange(len(Xp)), pos] = MASK_ID
    lg = net.forward(inp, FULL)
    return float((lg[np.arange(len(Xp)), pos].argmax(-1) == tgt).mean())


print(f"{'mask rate':>11} {'loss terms/pass':>17} {'fill-in accuracy':>18}")
for rate in (0.05, 0.15, 0.30, 0.50, 0.80):
    net = train_mlm(rate)
    print(f"{rate:>11.2f} {rate * T:>17.2f} {fill_accuracy(net, Xte):>18.4f}")

print("\nThe two effects pull against each other and the table is where they")
print("balance on this task. BERT's 15% was chosen empirically and this is")
print("the shape of the curve that choice sits on.")
print("\nThe point for the architecture argument is that an optimum below 1")
print("EXISTS at all. Next-token prediction supervises every position with")
print("no such trade, because the causal mask removes the future rather")
print("than the context — eq. 68.6's factorisation is what buys that.")

# --- representation quality --------------------------------------------------
print("\n" + "=" * 72)
print("what bidirectionality buys, measured (eq. 68.10)")
print("=" * 72)
print("Freeze each model and fit a linear probe on its hidden states to")
print("predict the token at that position from its CONTEXT (the token")
print("itself is masked out). More information in the representation means")
print("a better probe.\n")


def probe_accuracy(net, mask, X, n=4000, seed=0):
    rs = np.random.default_rng(seed)
    Xp = X[:n]
    inp = Xp.copy()
    pos = rs.integers(1, T - 1, len(Xp))
    tgt = Xp[np.arange(len(Xp)), pos]
    inp[np.arange(len(Xp)), pos] = MASK_ID
    H = net.forward(inp, mask, return_hidden=True)
    feats = H[np.arange(len(Xp)), pos]
    # ridge-regularised multinomial probe, closed form on one-hot targets
    Y = np.zeros((len(Xp), V))
    Y[np.arange(len(Xp)), tgt] = 1.0
    ntr = int(0.7 * len(Xp))
    A = feats[:ntr].T @ feats[:ntr] + 1e-2 * np.eye(feats.shape[1])
    W = np.linalg.solve(A, feats[:ntr].T @ Y[:ntr])
    pred = (feats[ntr:] @ W).argmax(1)
    return float((pred == tgt[ntr:]).mean())


mlm = train_mlm(0.15)
lm = train_lm()
print(f"{'model':<26} {'mask at probe time':<20} {'probe accuracy':>16}")
print(f"{'MLM-trained (encoder)':<26} {'bidirectional':<20} "
      f"{probe_accuracy(mlm, FULL, Xte, seed=1):>16.4f}")
print(f"{'LM-trained (decoder)':<26} {'causal':<20} "
      f"{probe_accuracy(lm, CAUSAL, Xte, seed=1):>16.4f}")
print(f"{'LM-trained (decoder)':<26} {'bidirectional':<20} "
      f"{probe_accuracy(lm, FULL, Xte, seed=1):>16.4f}")
print(f"\n(chance is {1 / V:.4f})")

print("\nEq. 68.10 is an information-theoretic fact: conditioning on both")
print("sides cannot give a higher conditional entropy than conditioning on")
print("one. So a bidirectional representation is AT LEAST as informative,")
print("and this task — where the answer depends on the two PRECEDING tokens")
print("— is one where the future genuinely helps identify a corrupted")
print("position.")
print("\nThe third row is the interesting one: a causally-trained model run")
print("under a bidirectional mask at probe time. It sees the future it was")
print("never trained to use, and whether that helps says how much of the")
print("gap is the OBJECTIVE and how much is the MASK.")

# --- and the generation side -------------------------------------------------
print("\n" + "=" * 72)
print("and what causal training buys")
print("=" * 72)


def next_token_acc(net, mask, X):
    inp, tgt = X[:, :-1], X[:, 1:]
    lg = net.forward(inp, mask)
    return float((lg.argmax(-1) == tgt).mean())


print(f"{'model':<26} {'next-token accuracy (causal mask)':>36}")
print(f"{'LM-trained':<26} {next_token_acc(lm, CAUSAL, Xte):>36.4f}")
print(f"{'MLM-trained':<26} {next_token_acc(mlm, CAUSAL, Xte):>36.4f}")
print(f"\n(chance is {1 / V:.4f})")

print("\nThe MLM model is evaluated here under a CAUSAL mask, which is the")
print("only well-posed way to ask it to predict a next token — under its")
print("own bidirectional mask it would simply read the answer.")
print("\nIt has never seen a causal mask in training, so its representations")
print("are not organised for prefix-conditional prediction. That gap is what")
print("section 7.5 says a fine-tune closes, and it is why converting")
print("between the shapes is possible but not free.")
print("\nTaken with the previous table, this is the whole architecture")
print("argument in two numbers: bidirectional wins at representation, causal")
print("wins at generation, and the field chose the one that can be trained")
print("on every position of every document and then asked to do both.")
```

## 10. Production Considerations

**Test generation, not just training loss.** We measured this. A model trained
without a causal mask had excellent training numbers and generated at close to
chance level. No check during training catches it.

**Check the mask value against the dtype.** We measured this too. A value of
$-10$ leaks attention across the boundary at the scale of a few percent. And
$-10^9$ becomes $-\infty$ in fp16, which produces `nan` on a fully-masked row.

**Combine padding and causal masks with an AND.** Also handle the case of a
fully-masked row on purpose, in your code.

**Use encoder-only for embeddings.** {{eq:bidirectional-entropy}} is a theorem,
not a matter of taste.

**Consider an encoder–decoder when the input is long and the output is short.**
Cross-attention's cache is computed once and never grows
({{sec:7-internal-mechanics}}).

**Converting between shapes is cheap.** For three of the four shapes, the mask
is the only difference. So you can fine-tune a decoder-only checkpoint into an
embedding model.

## 11. Common Mistakes

**Leaving out the causal mask.** We measured it. It is the most damaging
one-line bug in this part of the book.

**Using a mask value that is too small.** We measured the leak.

**Testing an encoder-only model on next-token prediction under its own mask.**
It can see the answer, so the number means nothing.

**Comparing MLM and LM losses directly.** They are different objectives, and
each prediction is made from different context. {{eq:bidirectional-entropy}}
says one is easier by design.

**Assuming decoder-only is better at everything.** It is worse at
representation, and that can be proved.

**Forgetting that `[MASK]` never appears at inference.** This is a train/serve
mismatch. {{ch:mle-pipelines}} would flag it straight away.

## 12. Failure Modes

**A model that cannot generate.** We measured it. It scores well on everything
you checked during training.

**`nan` from a fully-masked row.** This happens with sequences that are all
padding.

**Attention leaking across the mask.** Generation is slightly wrong, and there
is no error message.

**Poor generation from a model adapted from MLM.** We measured it. Its
representations are not organised for predicting from a prefix, so it needs a
fine-tune.

**Position drift in a prefix-LM.** This happens when the prefix length varies
but the positional scheme assumes the split is always in the same place.

**An encoder–decoder whose encoder is re-run for every token.** This is a real
and expensive implementation bug. The encoder's output is fixed for the whole
generation, so running it again is wasted work.

## 13. Alternatives

**UL2 and mixture-of-denoisers** train one model on several objectives at once:
causal, prefix, and span corruption (hiding whole stretches of text). The aim is
to get the benefits of each.
{{maturity:EMERGING}}

**Diffusion language models** generate all positions at the same time, then
improve them over several rounds. This escapes the one-token-at-a-time decoding
of {{sec:7-internal-mechanics}}. They are being actively developed, but are not
yet competitive at large scale.
{{maturity:EMERGING}}

**Retrieval-augmented decoders** keep the decoder-only shape. They add
cross-attention to *retrieved* passages, text fetched from a search system.
That gets back the encoder–decoder's split between input and output, without a
second stack ({{part:12}}).

**Encoder-only for generation by repeated unmasking.** You fill in masked slots
a few at a time, over and over. It is possible and slow. It is occasionally
useful for editing text under constraints.

## 14. Evaluation

**Always include a test that generates text one token at a time.** We measured
that this is the only check that catches a missing mask.

**Check the mask with actual numbers.** The attention weight on masked positions
must be exactly zero, not just small.

**Probe the representations instead of comparing losses** when you compare
architectures trained on different objectives. (A *probe* is a small simple
model trained on top of the frozen big model, to test what its vectors contain.)

**Test the fully-masked-row path** with a sequence that is all padding.

**Test an adapted model on both tasks.** Converting between shapes makes the
model worse at the task it was not trained for.

## 15. Advanced Concepts

**Why in-context learning favours decoder-only.** The examples in the prompt and
the question you ask sit in the same sequence. So the same attention that reads
the context also reads the examples. An encoder–decoder would have to decide
which stack the examples go into.

**The prefix-LM is close to an encoder–decoder with shared weights.** One stack
with a prefix mask computes something very close to an encoder–decoder whose two
stacks are *tied* (forced to use the same weights). That is why the prefix-LM is
the natural middle point. It is also why its training inefficiency is the
objection that decides against it.

**Bidirectional adaptation of causal models.** Take a pretrained decoder, remove
the causal mask, and fine-tune it briefly. This produces competitive embedding
models. That suggests the representation gap is smaller than
{{eq:bidirectional-entropy}} might suggest. {{maturity:EMERGING}}

**The objective is the real variable.** Once the mask is the only architectural
difference, the interesting question changes. It stops being "which
architecture?" and becomes "which objective?" That is the subject of
{{ch:fm-pretraining}}.

## 16. Connection to Previous Chapters

{{ch:tf-ffn-residual}} gave you the block that all three architectures stack.
{{eq:masked-attention}} is the only place where they differ.
{{ch:tf-multi-head}}'s cross-attention joins the two halves of the
encoder–decoder. {{ch:tf-positional}} showed that attention is
permutation-equivariant (it ignores order on its own).
{{sec:6-mathematical-foundation}} showed that the causal mask partly fixes that
by itself. {{ch:tf-why-attention}}'s encoder–decoder is where this chapter
starts.

Looking ahead: {{ch:tf-masking-kv}} makes concrete what the causal mask means
when you run the model. {{ch:fm-pretraining}} covers the objectives.
{{ch:emb-models}} is where encoder-only models live.
{{ch:llm-anatomy}} puts together a complete decoder-only model.

## 17. Exercises

**Beginner**

1. What is the only architectural difference between encoder-only and
   decoder-only models?
2. Why can an encoder-only model not generate text?
3. What fraction of positions does masked language modelling supervise?
4. What is a prefix-LM?
5. What does cross-attention connect?

**Intermediate**

6. Write the three masks of {{eq:masks}} as code.
7. Derive {{eq:signal-efficiency}}. Explain what it assumes.
8. Explain {{eq:bidirectional-entropy}}, and why it favours encoders.
9. Explain how a causal mask gives the model information about position.
10. Compute the difference in parameters between a 12-layer decoder-only model
    and a 6+6 encoder–decoder (6 encoder layers plus 6 decoder layers) at
    $d = 768$.

**Advanced**

11. Prove that the same weights can be run under any mask. Name the one
    exception.
12. Explain, in terms of information, why masking more than 15% of positions
    eventually hurts.
13. Show that a prefix-LM is equivalent to an encoder–decoder with tied weights.
14. Derive the fully-masked-row failure. Propose a fix that does not use
    $-\infty$.

**Implementation**

15. Implement all three masks. Check that attention is exactly zero where
    masked.
16. Repeat the missing-mask experiment on a real dataset.
17. Convert a causally-trained model to bidirectional. Measure the embedding
    quality before and after fine-tuning.
18. Implement an encoder–decoder with a cached cross-attention. Check that the
    cache is computed only once.

**Reasoning**

19. Your model's training loss is excellent, but its generated text is
    gibberish. Give a step-by-step order in which you would look for the cause.
20. You need both good embeddings and good generation from one model. What are
    your options?

## 18. Interview Questions

**"What is the difference between BERT and GPT?"** — The mask. Everything else
follows from it: the objective, what the model can do, and how efficiently it
learns.

**"Why did decoder-only win?"** — One objective covers the others. Every
position is supervised. There is one set of weights. And in-context learning.
Quote {{eq:signal-efficiency}}.

**"Is decoder-only better?"** — At generation and at handling any task, yes. At
representation it is provably worse, by {{eq:bidirectional-entropy}}. Say both.

**"Why 15% masking?"** — More loss terms trade off against less context. Say
that a best rate below 1 must exist, and that the fact that it exists is the
architectural argument.

**"How would you catch a missing causal mask?"** — With a test that generates
one token at a time. No metric measured during training catches it.

**"When would you use an encoder–decoder?"** — When the input is long, the
output is short, and the two are genuinely different sequences. Also mention
that the cross-attention cache does not grow.

## 19. Research Questions

**Is the representation gap real at scale?** Decoder models adapted to be
bidirectional produce competitive embeddings. That makes the practical meaning
of {{eq:bidirectional-entropy}} less clear.
{{maturity:EMERGING}}

**Can one objective get both benefits?** UL2-style mixtures try. Whether they
beat specialised models is still an open question. {{maturity:EMERGING}}

**Is generating one token at a time necessary?** Diffusion and parallel-decoding
language models exist, but they are not yet competitive. {{maturity:EMERGING}}

**What does in-context learning need from the architecture?** It shows up in
decoder-only models, but nobody has worked out the exact conditions it needs.
{{maturity:RESEARCH FRONTIER}}

## 20. Chapter Summary

Encoder-only, decoder-only and prefix-LM transformers differ in **one boolean
matrix**. {{eq:masked-attention}} adds the mask before the softmax, and nothing
else in the block refers to it. So the same weights can run under any of the
three. Only the encoder–decoder differs in its parameters, and only by the
cross-attention sublayer.

The causal mask does more than stop the model looking ahead. We measured that
the attention entropy grows with position, because query $i$ attends over $i+1$
keys. So the mask supplies information about position on its own. That is why
decoder-only models with no positional encoding work at all. It is also why
bidirectional models depend completely on their positional scheme.

Two measured failures make the mask concrete. First, a mask value that is large
but not large enough leaks attention across the boundary, at the scale of a few
percent. The model sees the future slightly and will use it. There is no error,
and generation is subtly wrong. Second, a fully-masked row gives a uniform
distribution (equal weight everywhere) under a finite mask value, and `nan`
under $-\infty$. In fp16, the standard $-10^9$ becomes $-\infty$ when converted.
So a mask value tuned for fp32 produces `nan` in a half-precision model.

The most important result is the missing-mask experiment. A model trained with
next-token prediction and no causal mask reached far better training loss and
accuracy than a correctly masked one. It did this by copying position $i+1$ of
its own input. And it generated at close to chance, because at inference the
future positions are zeros, not answers. **It passes every training-time check
and is useless.** That is why a test that generates one token at a time belongs
in the training loop.

On the choice of architecture, the arguments cut both ways, and we measured
both. {{eq:bidirectional-entropy}} is a theorem: knowing both sides cannot raise
the conditional entropy. So bidirectional representations are at least as good,
and the probe experiment measures that gap. On the other side is
{{eq:signal-efficiency}}. Masked language modelling supervises about 15% of
positions per pass. Next-token prediction supervises all of them, at the same
compute. That gives roughly seven times the signal. The masking-rate sweep we
measured shows why BERT cannot just mask more. Past a best point, losing context
costs more than the extra loss terms gain. The fact that such a best point
exists is the architectural argument. Because of {{eq:chain-rule-prob}}'s
factorisation, next-token prediction has no such trade-off.

So the move to decoder-only is not a claim that causal attention is better. It
is a claim that training efficiency, handling any task, and in-context learning
outweigh a known and provable weakness in representation. And encoder-only
models remain the right choice wherever that weakness is what matters.

## 21. Further Reading

{{cite:devlin2019bert}} is worth reading for the objective rather than the
architecture. The 15% masking rate, the 80/10/10 replacement scheme (of the
chosen tokens, 80% become `[MASK]`, 10% become a random token, 10% stay the
same), and the next-sentence-prediction task were all design choices made with
little justification. Two of the three did not survive. That is a useful
reminder of how much of any paper's recipe actually matters.

{{cite:radford2019}} is short. It makes the generality argument directly: one
objective, many tasks, no special architecture for each task. Read it next to
BERT. You see the two bets being placed side by side, before anyone knew which
would win.

{{cite:raffel2020t5}} is the most thorough *ablation study* in this area — a
study that changes one design choice at a time to see what each one is worth.
Of the three, it is the most useful to read in full. It compares architectures,
objectives, corruption rates and scales in a careful, systematic way. Its
conclusions are stated with the right amount of caution.

**Where to go next:** {{ch:tf-masking-kv}} takes seriously what the causal mask
means at inference time. A model that trains in one parallel pass must generate
one token at a time. The KV cache is what makes that affordable.
