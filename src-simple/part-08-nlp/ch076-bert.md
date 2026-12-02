---
id: nlp-bert
number: 76
part: VIII
tier: full
status: draft
requires: [nlp-contextual, nlp-subword, tf-architectures, tf-multi-head,
           dl-losses, dl-lr-schedules, ml-metrics]
provides: [mlm-objective, masking-rate, mask-token-mismatch, next-sentence-prediction,
           sentence-order-prediction, cls-token, segment-embedding, roberta-recipe,
           dynamic-masking, replaced-token-detection, encoder-distillation,
           curse-of-multilinguality, benchmark-saturation]
citations: [devlin2019bert, liu2019roberta, lan2020albert, clark2020electra,
            sanh2019, conneau2020xlmr, wang2019glue, rajpurkar2016, peters2018,
            howard2018, radford2019, levy2015]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Derive the *masked language modelling* (MLM) objective — the training goal
   where the model fills in hidden words. Work out how much it learns from each
   example compared with *causal language modelling*, which predicts the next
   word.
2. Explain exactly why the `[MASK]` token causes a mismatch between training and
   testing. State the 80/10/10 patch, and say what it does fix and what it does
   not.
3. Explain why the masking rate is 15%, and why that number is less carefully
   reasoned than it looks.
4. State what {{cite:liu2019roberta}} changed, and what its result means for the
   encoder research of 2019-2020.
5. Explain why next-sentence prediction failed, using the evidence from both
   RoBERTa and ALBERT.
6. Describe BERT's input format — `[CLS]`, `[SEP]` and segment embeddings — and
   what each part is for.
7. Explain why bidirectional encoders lost the race for pretraining but won at
   retrieval (searching for relevant documents).

## 2. Why This Matters

**This chapter is where the answers of the encoder era were settled.** Every one
of them is still running in real systems somewhere. *Cross-encoder rerankers*,
which re-score search results ({{ch:emb-reranking}}), are BERT. *Embedding
models* ({{ch:emb-models}}) descend from BERT. The `[CLS]`-token habit, the
segment embedding, and the recipe "fine-tune a small head on top" all start here.

**It also contains the most useful lesson about method in this part of the
book.** {{cite:liu2019roberta}} changed no architecture. It changed only the
training budget, the amount of data, and two details of the training goal. And it
reached *state of the art* — the best scores anyone had. Its stated conclusion is
that BERT was significantly *undertrained*: it had not been trained long enough.
What follows from that is uncomfortable. **Many of the architecture papers
published between BERT and RoBERTa were really measuring training budget, while
reporting it as a gain from architecture.** In plain words: a model "won"
because it trained longer, but the paper credited its design. This is the same
mistake {{cite:levy2015}} found in the word-embedding research, and {{part:9}}
finds it again at pretraining scale.

**Knowing why MLM lost pretraining explains why decoder-only models won.** The
reasons are specific and you can count them: how much each example teaches
(*sample efficiency*), how well the training goal matches the real task, and the
ability to generate text. Each is a number, not a matter of taste. Without them,
"decoder-only won" is just a fact to memorise.

**And this is where a benchmark got used up in public.** A *benchmark* is a fixed
test that models are scored on. GLUE ({{cite:wang2019glue}}) was built as a hard
test made of many tasks. It was largely solved within about a year. {{part:25}}
is mostly about not repeating that mistake. It helps to have watched it happen
once.

## 3. Prerequisites

{{ch:nlp-contextual}} covers contextual representations and the two ways of
reusing a model: feature-based transfer and fine-tuning. It also covers the gap
this chapter closes: ELMo glues two one-direction views together instead of
looking at both sides at once. {{ch:nlp-subword}} covers the WordPiece vocabulary
BERT uses, which splits words into common pieces. {{ch:tf-architectures}} covers
the encoder stack and bidirectional attention. {{ch:tf-multi-head}} covers what
the layers compute. {{ch:dl-losses}} covers *cross-entropy*, the standard loss for
predicting a category. {{ch:dl-lr-schedules}} covers warmup, which BERT needs.
{{ch:ml-metrics}} supports the discussion of how benchmark scores are combined in
{{sec:14-evaluation}}.

## 4. Intuitive Explanation

{{ch:nlp-contextual}} left a specific gap. ELMo ran a left-to-right model and a
right-to-left model and glued their outputs together. No single calculation in
that model ever saw both sides of a word at once. The gluing happens afterwards.
So each half formed its opinion without knowing what the other half saw.

Why not just train a bidirectional language model directly? Because the task
becomes too easy. Say the goal is "predict word $t$", and the model can see word
$t$. Then it simply reads off the answer. In a network with many layers that looks
both ways, the information leaks upward through the stack. Layer two's view of
position $t-1$ already contains position $t$. It is like a test where the answer
sheet is stapled to the back of the question paper.

**BERT's answer is to delete the word being predicted.** It replaces 15% of the
tokens (the word pieces) with a `[MASK]` placeholder. Then it trains the model to
rebuild the missing tokens from everything else. Now the model may look both ways
freely, because the thing it is looking for is not there.

That is masked language modelling. It is a *cloze test* — the fill-in-the-blank
exercise language teachers have used for a century.

**The obvious objection is also correct.** During training the model spends its
whole life looking at `[MASK]` tokens. But `[MASK]` never appears when the model
is used for real (at *inference* time). So the training data and the real data
look different, on purpose, because of how the training goal works. BERT patches
this. Of the tokens chosen for prediction, 80% of the time the token is masked,
10% of the time it is swapped for a random word, and 10% of the time it is left
alone. The model can never be sure which positions need correcting. So it has to
build a good representation of every position.

> NOTE: The patch reduces the problem; it does not remove it. `[MASK]` still
> appears in 12% of tokens during training and 0% at inference.
> {{cite:clark2020electra}} gets rid of the token entirely, which is a better
> answer. And it did not win. That is worth remembering the next time a cleaner
> method loses.

**And there is a cost nobody advertised.** Only the masked positions produce a
learning signal. So BERT learns from 15% of its tokens, while a causal language
model learns from 100% of them. That is a factor of six or seven. Added up over a
whole pretraining run, it is a large part of why generative models were scaled
further. Picture two students given the same book: one is quizzed on every word,
the other on only about one word in seven.

**The mental model:** MLM gets to look both ways by destroying part of the input.
It pays for this in two ways: it learns less per example, and it trains on a token
that only exists during training. That trade is excellent for *encoding* a
document you already have. It is poor for *generating* one you do not have yet.
That is the whole story of what happened next.

## 5. Formal Explanation

### 5.1 The masked language modelling objective

You have a sequence of tokens $\vec{x} = (x_1,\dots,x_T)$. You pick a random set
of positions to hide, the *mask set* $M \subset \{1..T\}$, with $|M| \approx pT$.
Here the masking rate is the fraction of positions you hide. Let
$\tilde{\vec{x}}$ be the sequence with the positions in $M$ corrupted.
The objective is:

$$
\Loss_{\text{MLM}} = -\sum_{i \in M}
 \log P\big(x_i \given \tilde{\vec{x}};\ \theta\big)
$$ (eq:mlm-objective)

In plain words: for each hidden position, look at how much probability the model
gives to the true token, given the corrupted sentence. The loss punishes low
probabilities.

Compare this with the causal objective of {{ch:tf-architectures}}:

$$
\Loss_{\text{CLM}} = -\sum_{i=1}^{T} \log P\big(x_i \given x_{<i};\ \theta\big)
$$ (eq:clm-objective)

In plain words: at every position, predict the token from only the tokens before
it.

**There are two differences, and both matter.** First, MLM conditions on all of
$\tilde{\vec{x}}$ — both sides — while CLM sees only the left side. Second, the
MLM sum runs over $|M| \approx 0.15T$ terms, while the CLM sum runs over all $T$.
So MLM sees more context per prediction, but makes far fewer predictions.

### 5.2 The corruption rule

For each $i \in M$, {{cite:devlin2019bert}} applies this rule:

$$
\tilde{x}_i = \begin{cases}
 \texttt{[MASK]} & \text{with probability } 0.8\\
 u \sim \text{Uniform}(V) & \text{with probability } 0.1\\
 x_i & \text{with probability } 0.1
\end{cases}
$$ (eq:bert-corruption)

In plain words: a chosen position becomes `[MASK]` 8 times in 10, a random
vocabulary word 1 time in 10, and stays as it was 1 time in 10.

The loss is computed at every chosen position — all of $M$ — whichever branch
happened. That
includes the 10% where the token was left unchanged. There, the model is asked to
predict a token it can actually see.

**Why the third branch exists.** Suppose every chosen position became `[MASK]`.
Then the model would learn a shortcut: positions holding `[MASK]` need a
prediction, and all others do not. It would only build useful representations at
mask positions. Leaving 10% unchanged means the model cannot tell which positions
are being tested. So it must represent every position well. Fine-tuning depends
on exactly this, because fine-tuning uses all positions and masks none.

**Why the second branch exists.** Random replacement forces the model to notice,
from context, that a token is wrong. It cannot just fill an obvious hole. It is a
small dose of the "spot the fake" signal that {{cite:clark2020electra}} later
turns into the whole objective.

### 5.3 Sample efficiency

For each sequence of $T$ tokens, MLM gives $pT$ prediction targets and CLM
gives $T$:

$$
\frac{\text{signal}_{\text{MLM}}}{\text{signal}_{\text{CLM}}} = p = 0.15
$$ (eq:mlm-sample-efficiency)

The forward and backward passes (running the network, then working out the
gradients) cost the same in both cases. So **MLM gets roughly one-seventh of the
learning signal for the same compute.** In plain words: for the same electricity
bill, BERT gets about a seventh of the lessons.

{{cite:clark2020electra}} attacks this accounting directly, by scoring every
position. It is one concrete, measured reason why the generative side was scaled
further. It is not the only reason — see {{sec:12-failure-modes}} — but it is the
one that is a number.

### 5.4 Choosing the masking rate

The rate $p$ balances two effects against each other:

- **Higher $p$**: more prediction targets per sequence, so more signal for the
  same compute. But less context is left to predict from. Each prediction is
  harder, and the model's picture of the context gets worse.
- **Lower $p$**: more context, more accurate predictions, but less signal.

At $p = 1$ everything is hidden, so the model must generate with no context at
all. As $p \to 0$ the task becomes trivially easy, and the model learns almost
nothing from each sequence. The right answer sits somewhere in between, like the
right amount of salt.

> RESEARCH NOTE: {{cite:devlin2019bert}} chose 15% by experiment, and almost
> everyone copied it for years. Later work has trained successfully with much
> higher rates, especially for larger models. That suggests the best rate depends
> on how big the model is, rather than being a fixed property of the task. Treat
> 15% as a well-tested default, not as something derived from theory. It belongs
> on the same list as the $3/4$ exponent in {{eq:noise-distribution}}.

### 5.5 The input format

BERT's input is always built the same way:

$$
\texttt{[CLS]}\ x_1 \dots x_n\ \texttt{[SEP]}\ y_1 \dots y_m\ \texttt{[SEP]}
$$ (eq:bert-input)

and the embedding of position $i$ is the sum of three vectors:

$$
\vec{e}_i = \mat{E}^{\text{token}}_{x_i}
 + \mat{E}^{\text{segment}}_{s_i}
 + \mat{E}^{\text{position}}_{i}
$$ (eq:bert-embedding-sum)

In plain words: each input vector says *which token* it is, *which segment* it
belongs to, and *where* in the sequence it sits.

**`[CLS]`** is a position with no word in it. Its final vector is used to stand
for the whole sequence when you classify it. This is a convention, not a built-in
mechanism. Nothing in {{eq:mlm-objective}} trains it to summarise anything. That
is why {{ch:nlp-similarity}} finds that *mean pooling* (averaging all the token
vectors) usually beats it on a model that has not been fine-tuned.

**`[SEP]`** marks the boundary between the two segments. The **segment
embedding** $s_i \in
\{0,1\}$ tells the model which side of the boundary a token is on. This is needed
for tasks on pairs of texts. Examples are *entailment* (does sentence A imply
sentence B?) and question answering. In those tasks the same token can mean
different things in the first text (the *premise*) and in the second (the
*hypothesis*).

### 5.6 Next-sentence prediction, and its failure

BERT also trains a second goal, *next-sentence prediction* (NSP). You give it two
segments. It must say whether B really followed A in the text, or was picked at
random:

$$
\Loss_{\text{BERT}} = \Loss_{\text{MLM}} + \Loss_{\text{NSP}}
$$ (eq:bert-total-loss)

The idea was to teach how sentences relate to each other, for entailment and
question answering.

**Two papers took it apart.** {{cite:liu2019roberta}} removed NSP entirely. Every
downstream result stayed the same or got better. {{cite:lan2020albert}} explained
why. A randomly picked segment B usually comes from a different document. So it
is about a different *topic*. And you can spot a topic change just from which
words appear. The task can be solved without any reasoning about how sentences
connect. It is like a "does this page belong in this book?" quiz where the wrong
pages come from a cookbook and the book is about football.

ALBERT's replacement is **sentence-order prediction**. It takes two segments that
really are next to each other, and asks whether they have been swapped. Now the
topic is the same in both cases. The only clue left is the order of ideas in the
text (the *discourse order*). And this version does help.

**The general lesson is worth more than this one objective.** An extra
(*auxiliary*) task teaches only what you need to tell its *negatives* — the wrong
examples — apart from the right ones. Choose bad negatives and you have built an
easy task that teaches nothing. And the loss curve still looks perfectly healthy.

## 6. Mathematical Foundation

### 6.1 Why bidirectional conditioning leaks without masking

Take an encoder with $L$ layers that looks both ways. Its representations are
$\vec{h}^{(\ell)}_i$, and every layer attends to (looks at) all positions:

$$
\vec{h}^{(\ell)}_i = f\big(\vec{h}^{(\ell-1)}_1,\dots,\vec{h}^{(\ell-1)}_T\big)
$$ (eq:bidirectional-layer)

Define the *dependency set* $S^{(\ell)}_i$ as the set of input positions that
$\vec{h}^{(\ell)}_i$ depends on. At the input, $S^{(0)}_i = \{i\}$: each position
depends only on itself. Then:

$$
S^{(\ell)}_i = \bigcup_{j=1}^{T} S^{(\ell-1)}_j = \{1,\dots,T\}
 \quad\text{for all } \ell \ge 1
$$ (eq:dependency-closure)

**After just one bidirectional layer, every position depends on every input** —
including the token it is meant to predict. So predicting $x_i$ from
$\vec{h}^{(L)}_j$ for any $j$ is just reading off the answer. No clever
architecture can fix that while $x_i$ is still in the input.

$\square$

This is why the token must be *removed from the input*, not just hidden from some
attention pattern. It is also why "just block each position from attending to
itself" (masking the *diagonal* of the attention matrix) does not work. The leak
passes along: position A sees B, and B already saw A's token. One layer is enough
to close that loop. Like gossip, the answer reaches everyone after one round.

### 6.2 The effective batch size of MLM

Let $B$ be the number of sequences in a batch and $T$ the number of tokens in a
sequence. The number of predictions that contribute to the gradient is:

$$
n_{\text{MLM}} = pBT, \qquad n_{\text{CLM}} = BT
$$ (eq:effective-predictions)

For BERT's settings, $B = 256$, $T = 512$, $p = 0.15$:

$$
n_{\text{MLM}} = 0.15 \times 256\times 512 = 19{,}660
$$

A causal model at the same compute gets $131{,}072$ predictions per batch. Over
BERT's 1,000,000 training steps that adds up to $1.97\times 10^{10}$ prediction
targets for BERT. The causal model, at the same cost, gets
$1.31\times 10^{11}$. In plain words: about 19.7 billion lessons against about 131
billion.

**Same FLOPs, one-seventh of the supervision.** (FLOPs count the arithmetic
operations, so "same FLOPs" means the same amount of compute.) This one line is
the strongest number we have for why the two objectives scaled so differently.

### 6.3 What the corruption rule costs

During pretraining, the model sees `[MASK]` in $0.8p = 12\%$ of positions. During
fine-tuning and inference it sees it in $0\%$. Call the pretraining input
distribution $\Data_{\text{pre}}$ and the fine-tuning one $\Data_{\text{fine}}$.
The shift between them is:

$$
\Prob_{\text{pre}}(\texttt{[MASK]}) = 0.12,
\qquad
\Prob_{\text{fine}}(\texttt{[MASK]}) = 0
$$ (eq:mask-distribution-shift)

The 80/10/10 rule shrinks the *conditional* mismatch. The model cannot tell from
what a position contains whether it is a prediction target. But the rule does not
remove the *marginal* shift above: the plain fact that `[MASK]` shows up in
training and never later. **The mismatch is built into the objective itself.**
Only an objective that never puts the token in at all can remove it. That is what
{{cite:clark2020electra}}'s *replaced-token detection* does.

### 6.4 A worked masking example

Take a sequence of 20 tokens with $p = 0.15$ → 3 masked positions. Under
{{eq:bert-corruption}}, the expected split across those 3 is
$(2.4,\ 0.3,\ 0.3)$. That means about two `[MASK]` tokens per sequence. And
roughly one position in every three sequences gets a random replacement, or is
left unchanged.

The loss {{eq:mlm-objective}} is a sum over exactly those 3 positions. The other
17 tokens supply context. They get no direct training signal of their own.

At the start of training, with $|V| = 30{,}522$ tokens in the vocabulary, the
model spreads its guesses evenly over all of them. Then:

$$
\Loss_{\text{MLM}} = -\log\frac{1}{30522} = 10.33
$$ (eq:mlm-baseline-loss)

**This is the first number to check in any MLM training run.** If the loss starts
near 10.3 and falls, the setup is correct. If it starts anywhere else, something
is wrong: the vocabulary size, how the labels line up with the inputs, or which
positions the loss is computed at. Without this check, those bugs just look like
a model that trains poorly. It is like checking a scale reads zero before you
weigh anything.

## 7. Internal Mechanics

```mermaid {#fig:mlm-mechanics caption="One masked-language-modelling step. Only the masked positions contribute to the loss — the other 85% of positions do the work of providing context and receive no direct supervision, which is the sample-inefficiency term of equation (eq:mlm-sample-efficiency)."}
graph TD
  A["the cat sat on the mat"] --> B["sample 15% of positions"]
  B --> C["80%: → [MASK]<br/>10%: → random token<br/>10%: → unchanged"]
  C --> D["the [MASK] sat on the mat"]
  D --> E["embedding sum<br/>token + segment + position"]
  E --> F["L bidirectional encoder layers<br/>every position sees every other"]
  F --> G["MLM head at masked positions only<br/>softmax over |V|"]
  G --> H["cross-entropy against 'cat'"]
  F --> I["all other positions:<br/>no loss term"]
  style I fill:#fdd,stroke:#c66
  style H fill:#dfe,stroke:#5a5
```

**The MLM head and weight tying.** The output layer maps $\R^d \to \R^{|V|}$: from
the model's hidden vector to one score per vocabulary token. It normally shares
(*ties*) its weights with the input embedding matrix ({{ch:tf-embeddings}}). That
saves $|V|d$ parameters — 23M of BERT-base's 110M at $|V|=30{,}522$, $d=768$. In
plain words: tying removes about a fifth of the model's size for free. The head is
thrown away after pretraining. Only the encoder is fine-tuned.

**Static versus dynamic masking.** BERT masked its training text once, during
preparation. It copied the data ten times with different masks. So each sequence
was seen with ten patterns across 40 epochs (full passes over the data). That
means each mask pattern was seen four times. {{cite:liu2019roberta}} picks a fresh
mask every time a sequence is used, so no pattern ever repeats. **Dynamic masking
is free** — it costs one call to a random number generator. It is one of the
changes that made RoBERTa better.

**Where the compute goes.** BERT-base has 110M parameters, at $T=512$. The encoder
takes most of the compute. The MLM head runs at only 15% of positions. So the
$|V|$-wide softmax, which would dominate a causal model's output layer, is cheap
here. This is the one place where MLM's sparse targets help instead of hurt.

**Why warmup is needed.** BERT uses 10,000 warmup steps
({{ch:dl-lr-schedules}}), where the learning rate starts small and rises. Without
warmup, large gradients early on shake a deep stack that has no pre-layer
normalisation ("pre-norm") to steady it, and training becomes unstable. That is
the same reason {{cite:howard2018}}'s slanted triangular schedule exists.

## 8. Implementation

First, the masking function. It is implemented exactly and checked against the
probabilities in {{eq:bert-corruption}}:

```python {tier=A name=mlm-masking}
"""BERT's 80/10/10 corruption rule, and the property each branch buys."""
import numpy as np

rng = np.random.default_rng(0)

VOCAB = ["[PAD]", "[CLS]", "[SEP]", "[MASK]"] + [f"w{i}" for i in range(96)]
MASK_ID, SPECIAL = 3, {0, 1, 2, 3}
V, MASK_RATE = len(VOCAB), 0.15
IGNORE = -100          # positions excluded from the loss


def mask_tokens(ids, rng):
    """Returns the corrupted input and the label array. Equation (eq:bert-corruption)."""
    ids = np.asarray(ids)
    labels = np.full_like(ids, IGNORE)

    maskable = np.array([i for i, t in enumerate(ids) if t not in SPECIAL])
    n = max(1, int(round(MASK_RATE * len(maskable))))
    chosen = rng.choice(maskable, size=n, replace=False)

    labels[chosen] = ids[chosen]           # the loss is computed only here
    out = ids.copy()

    draw = rng.random(n)
    out[chosen[draw < 0.8]] = MASK_ID                                   # 80%
    mid = chosen[(draw >= 0.8) & (draw < 0.9)]
    out[mid] = rng.integers(len(SPECIAL), V, size=len(mid))             # 10%
    # the remaining 10% keep their original token, and are still labelled
    return out, labels


seq = [1] + list(rng.integers(4, V, size=18)) + [2]
corrupted, labels = mask_tokens(seq, rng)

print("original :", " ".join(VOCAB[t] for t in seq))
print("corrupted:", " ".join(VOCAB[t] for t in corrupted))
print("supervised positions:", int((labels != IGNORE).sum()), "of", len(seq))

# Verify the branch probabilities over many draws.
counts = {"mask": 0, "random": 0, "unchanged": 0, "total": 0}
for _ in range(4000):
    s = [1] + list(rng.integers(4, V, size=48)) + [2]
    c, l = mask_tokens(s, rng)
    for i in np.flatnonzero(l != IGNORE):
        counts["total"] += 1
        if c[i] == MASK_ID:
            counts["mask"] += 1
        elif c[i] == l[i]:
            counts["unchanged"] += 1
        else:
            counts["random"] += 1

t = counts["total"]
print(f"\nover {t:,} masked positions:")
for k, target in [("mask", 0.80), ("random", 0.10), ("unchanged", 0.10)]:
    print(f"  {k:<10} {counts[k] / t:6.3f}   (target {target:.2f})")

assert abs(counts["mask"] / t - 0.80) < 0.02
assert abs(counts["unchanged"] / t - 0.10) < 0.02

# The 12% figure from equation (eq:mask-distribution-shift).
print(f"\n[MASK] occupies {0.8 * MASK_RATE:.0%} of tokens in pretraining "
      f"and 0% at inference — the mismatch the rule mitigates but cannot remove.")
```

Now a complete MLM training loop. It is small enough to run in seconds. And it is
big enough to show the loss falling below the even-guess baseline of
{{eq:mlm-baseline-loss}}:

```python {tier=A name=mlm-training-loop}
"""A tiny masked language model. The loss must start near log|V| and fall."""
import math
import torch
import torch.nn as nn

torch.manual_seed(0)

# A structured toy language: each sentence is SUBJ VERB OBJ, drawn from three
# domains whose words never mix. Reconstructing a masked token therefore
# requires reading the rest of the sentence — which is the point of the task.
DOMAINS = {
    "med": (["doctor", "nurse", "surgeon"], ["examined", "treated", "admitted"],
            ["patient", "child", "athlete"]),
    "tech": (["engineer", "developer", "architect"], ["deployed", "debugged", "refactored"],
             ["service", "pipeline", "database"]),
    "food": (["chef", "baker", "cook"], ["seasoned", "baked", "plated"],
             ["dish", "bread", "dessert"]),
}
SENTENCES = [[s, v, o] for subj, vb, ob in DOMAINS.values()
             for s in subj for v in vb for o in ob]

words = sorted({w for s in SENTENCES for w in s})
VOCAB = ["[MASK]"] + words
idx = {w: i for i, w in enumerate(VOCAB)}
V, D, T = len(VOCAB), 32, 3
MASK_ID, IGNORE = 0, -100

X = torch.tensor([[idx[w] for w in s] for s in SENTENCES])
print(f"{len(SENTENCES)} sentences, {V} vocabulary items")
print(f"uniform-prediction loss = log|V| = {math.log(V):.4f}   "
      f"<- equation (eq:mlm-baseline-loss)")


class TinyEncoder(nn.Module):
    """A one-layer bidirectional transformer encoder with a tied MLM head."""

    def __init__(self):
        super().__init__()
        self.tok = nn.Embedding(V, D)
        self.pos = nn.Embedding(T, D)
        self.attn = nn.MultiheadAttention(D, num_heads=4, batch_first=True)
        self.norm1, self.norm2 = nn.LayerNorm(D), nn.LayerNorm(D)
        self.ff = nn.Sequential(nn.Linear(D, 4 * D), nn.GELU(), nn.Linear(4 * D, D))

    def forward(self, x):
        h = self.tok(x) + self.pos(torch.arange(x.shape[1]))
        a, _ = self.attn(h, h, h, need_weights=False)     # no mask: bidirectional
        h = self.norm1(h + a)
        h = self.norm2(h + self.ff(h))
        return h @ self.tok.weight.T                      # weight tying


def corrupt(x, gen):
    """Mask exactly one position per sentence — 1/3, since T = 3."""
    labels = torch.full_like(x, IGNORE)
    pos = torch.randint(0, T, (x.shape[0],), generator=gen)
    rows = torch.arange(x.shape[0])
    labels[rows, pos] = x[rows, pos]
    out = x.clone()
    draw = torch.rand(x.shape[0], generator=gen)
    out[rows[draw < 0.8], pos[draw < 0.8]] = MASK_ID
    rand = (draw >= 0.8) & (draw < 0.9)
    out[rows[rand], pos[rand]] = torch.randint(1, V, (int(rand.sum()),), generator=gen)
    return out, labels


gen = torch.Generator().manual_seed(0)
model = TinyEncoder()
opt = torch.optim.AdamW(model.parameters(), lr=3e-3)

for step in range(1, 601):
    inp, lab = corrupt(X, gen)
    logits = model(inp)
    loss = nn.functional.cross_entropy(
        logits.reshape(-1, V), lab.reshape(-1), ignore_index=IGNORE)
    opt.zero_grad()
    loss.backward()
    opt.step()
    if step % 150 == 0 or step == 1:
        print(f"step {step:>4}: MLM loss {loss.item():.4f}")

# Does the model use both sides of the mask?
model.eval()
with torch.no_grad():
    probes = [["[MASK]", "examined", "patient"],
              ["engineer", "[MASK]", "pipeline"],
              ["chef", "seasoned", "[MASK]"]]
    print()
    for p in probes:
        x = torch.tensor([[idx[w] for w in p]])
        out = model(x)[0, p.index("[MASK]")]
        top = torch.topk(out.softmax(-1), 3)
        preds = [(VOCAB[i], round(float(v), 3)) for v, i in zip(top.values, top.indices)]
        print(f"{' '.join(p):<34} -> {preds}")

print("\nThe first probe masks position 0 and is only solvable by reading to "
      "the RIGHT — which a causal model could not do.")
```

The first probe is the key demonstration. The mask is at position 0, so every
clue is to its right. A left-to-right model would have nothing to go on there.
The bidirectional encoder works out the topic from the words that follow.

Finally, the sample-efficiency accounting of {{eq:effective-predictions}}. This is
the argument made with numbers, not a hunch:

```python {tier=A name=mlm-vs-clm-efficiency}
"""Same compute, different amounts of supervision."""

BATCH, SEQ_LEN, MASK_RATE, STEPS = 256, 512, 0.15, 1_000_000
VOCAB = 30_522
PARAMS = 110e6

tokens_per_step = BATCH * SEQ_LEN
mlm_targets = MASK_RATE * tokens_per_step
clm_targets = tokens_per_step

# Compute is 6ND per token for training (see ch:tf-complexity) and is the same
# for both objectives — the masking changes the loss, not the forward pass.
flops_per_step = 6 * PARAMS * tokens_per_step

print(f"{'objective':<12} {'targets/step':>13} {'targets total':>16} "
      f"{'PFLOPs total':>14} {'targets/PFLOP':>15}")
for name, targets in [("MLM (15%)", mlm_targets), ("causal LM", clm_targets)]:
    total = targets * STEPS
    pflops = flops_per_step * STEPS / 1e15
    print(f"{name:<12} {targets:>13,.0f} {total:>16.3e} "
          f"{pflops:>14,.0f} {total / pflops:>15,.0f}")

print(f"\nsupervision ratio: {clm_targets / mlm_targets:.2f}x in favour of causal LM")
print(f"equation (eq:mlm-sample-efficiency) predicts 1/{MASK_RATE:.2f} = "
      f"{1 / MASK_RATE:.2f}x — the same number")

# What ELECTRA changes: score every position, not 15% of them.
print(f"\nELECTRA scores all {tokens_per_step:,} positions per step rather than "
      f"{mlm_targets:,.0f} — which is exactly this ratio, recovered.")
```

## 9. Practical Example

A team is choosing a pretrained encoder for a classifier that sorts support
tickets. It must serve 30 requests per second, with 50 ms to answer each one.
There are four candidates: BERT-base, RoBERTa-base, DistilBERT, and a
multilingual model. The multilingual one is in the running because 30% of tickets
are not in English.

The interesting part is that the GLUE ranking does not decide it. Speed
(*latency*) and the multilingual trade-off do. And you can measure both before
you commit.

```python {tier=A name=encoder-selection}
"""Encoder selection under a latency budget, with the multilingual tradeoff priced."""

BUDGET_MS, RPS, NON_ENGLISH = 50.0, 30, 0.30

# Representative figures, not verified benchmark results: parameter counts are
# exact, GLUE scores are approximate, and latencies stand in for a 128-token
# sequence on one CPU core. Substitute your own measurements before deciding
# anything — the listing is the shape of the argument, not a source of numbers.
CANDIDATES = {
    "BERT-base":      dict(params=110e6, layers=12, latency_ms=42, glue=79.6, multi=False),
    "RoBERTa-base":   dict(params=125e6, layers=12, latency_ms=44, glue=83.2, multi=False),
    "DistilBERT":     dict(params=66e6,  layers=6,  latency_ms=21, glue=77.0, multi=False),
    "XLM-R-base":     dict(params=270e6, layers=12, latency_ms=48, glue=80.4, multi=True),
}

print(f"{'model':<15} {'params':>9} {'ms':>6} {'GLUE':>6} {'fits 50ms':>10} "
      f"{'cores@30rps':>12} {'non-EN':>8}")
for name, c in CANDIDATES.items():
    fits = c["latency_ms"] < BUDGET_MS
    cores = RPS * c["latency_ms"] / 1000
    print(f"{name:<15} {c['params'] / 1e6:>8.0f}M {c['latency_ms']:>6} "
          f"{c['glue']:>6.1f} {str(fits):>10} {cores:>12.1f} "
          f"{('yes' if c['multi'] else 'no'):>8}")

print()
best_glue = max(CANDIDATES, key=lambda k: CANDIDATES[k]["glue"])
cheapest = min(CANDIDATES, key=lambda k: CANDIDATES[k]["latency_ms"])
print(f"best GLUE:     {best_glue} ({CANDIDATES[best_glue]['glue']})")
print(f"lowest latency:{cheapest} ({CANDIDATES[cheapest]['latency_ms']} ms, "
      f"{CANDIDATES[best_glue]['glue'] - CANDIDATES[cheapest]['glue']:.1f} GLUE points behind)")

# The 30% of non-English traffic cannot be served by a monolingual model at all.
english_only_coverage = 1 - NON_ENGLISH
print(f"\nA monolingual model serves {english_only_coverage:.0%} of traffic. "
      f"The remaining {NON_ENGLISH:.0%} needs either XLM-R or a second model.")

# Two-model cascade: DistilBERT for English, XLM-R for the rest.
cascade_ms = english_only_coverage * CANDIDATES["DistilBERT"]["latency_ms"] \
    + NON_ENGLISH * CANDIDATES["XLM-R-base"]["latency_ms"]
print(f"cascade (DistilBERT for EN, XLM-R otherwise): "
      f"{cascade_ms:.1f} ms weighted mean, "
      f"{RPS * cascade_ms / 1000:.1f} cores — versus "
      f"{RPS * CANDIDATES['XLM-R-base']['latency_ms'] / 1000:.1f} for XLM-R alone.")
print("\nTwo models cost more to operate than one. That is the real decision, "
      "and no benchmark column contains it.")
```

**The benchmark column is the least important number in the table.** The 6-point
GLUE spread across these models is smaller than what a week of labelling more
data would give you. The latency spread, a factor of two, shows up in the
infrastructure bill every month.

> PRODUCTION TIP: {{cite:sanh2019}} exists for exactly this situation. Try
> *distillation* — training a small model to copy a big one — before you accept a
> larger model because of its benchmark score. A model that is 40% smaller and 60%
> faster, and gives up two GLUE points, is usually the right trade for a
> classifier. It is usually the wrong trade for a reranker, where quality is the
> whole product.

## 10. Production Considerations

**Encoders are cheap to serve, and that is why they are still here.** A distilled
encoder classifies a text in a few milliseconds (single digits) on an ordinary
CPU. Asking a large language model (an *LLM*) to do the same classification
costs two orders of magnitude more — about a hundred times as much — and adds
network delay. At high volume this decides the design. It is why the comparison
in {{ch:nlp-extraction}} is not just a footnote from history.

**Fine-tuned models multiply; encoders do not.** Each fine-tuned copy is a full
set of weights that you must store, version and monitor. If you have many tasks,
two things keep the size under control: feature-based transfer
({{ch:nlp-contextual}}), or the *adapter* methods of {{part:14}}, which add small
trainable pieces to a frozen model.

**Sequence length is what drives cost.** Attention costs $O(T^2)$
({{ch:tf-complexity}}): double the length and you quadruple the cost. BERT's
512-token limit is a hard limit of the architecture. It comes from its learned
position embeddings, and it is not a setting you can change. Longer documents
must be cut into pieces (*chunked*). {{ch:rag-chunking}} treats that problem
properly.

**Handling many languages costs capacity.** {{cite:conneau2020xlmr}} shows the
trade-off directly. At a fixed model size, adding languages helps *low-resource*
languages (those with little training text) and hurts *high-resource* ones (those
with lots). One multilingual model is simpler to run. But for each single
language it is weaker than a model built for that language alone.

**What to monitor:** p99 latency (the time the slowest 1% of requests take),
broken down by input length; the *truncation rate* — how often inputs are cut at
512 tokens; the mix of predicted classes over time, since *drift* (the data
slowly changing) shows up here before it shows up in labelled scores; and, for
fine-tuned models, performance on a general held-out set that fine-tuning never
touched.

## 11. Common Mistakes

**Beginners:**

*Using `[CLS]` as a sentence embedding without fine-tuning.* Nothing in
{{eq:mlm-objective}} trains `[CLS]` to summarise anything. It only becomes a
summary when a fine-tuning objective makes it one. Mean pooling is the better
default ({{ch:nlp-similarity}}).

*Computing the loss at unmasked positions.* The label array must be `IGNORE`
everywhere outside the mask set. Get this wrong and the model learns to copy its
input. The loss curve looks excellent the whole time, because copying is easy.

*Expecting BERT to write text.* It has no *autoregressive* setup — no way of
producing one word after another, each based on the last. It can fill in masks,
and that is not the same as generating text.

**Experienced practitioners:**

*Static masking.* Masking once during data preparation throws away the free
variety that dynamic masking gives. It is one of RoBERTa's changes, and it costs
nothing to adopt.

*Comparing pretrained models without matching their training budgets.* This is
the whole point of {{cite:liu2019roberta}}. It is also the point of
{{cite:levy2015}}, restated at a larger scale. If two architectures had different
budgets, comparing them measures the budgets.

*Copying 15% without thinking.* It is a well-tested default found by experiment,
and the best value seems to depend on model size. Treat it as a hyperparameter
you have inherited, not one that has been settled.

*Keeping next-sentence prediction.* Removing it costs nothing and helps a little.
Anything based on the original BERT recipe should drop it.

*Fine-tuning with no general held-out set.* Catastrophic forgetting — losing
general ability while learning the new task — cannot show up in the fine-tuning
scores. Those scores only measure the new task.

## 12. Failure Modes

**The `[MASK]` mismatch.** The token appears in 12% of pretraining positions and
never at inference {{eq:mask-distribution-shift}}. *Symptom:* fine-tuned
performance is a bit worse than the pretraining loss would lead you to expect.
*Structural:* you cannot remove it within MLM, only reduce it.

**Easy auxiliary tasks, like NSP.** If a task's wrong examples can be told apart
by a shortcut, the model learns the shortcut. *Symptom:* the auxiliary loss drops
quickly to near zero, and downstream performance does not improve. *Detection:*
try to solve the auxiliary task with a *bag-of-words* baseline, which only counts
which words appear. If that works, the task is teaching nothing that needed a
transformer.

**Length truncation at 512.** BERT's position embeddings are learned for 512
positions, and they do not stretch to longer inputs ({{ch:tf-positional}}).
*Symptom:* worse performance on long documents, every time, with no warning.

**Capacity dilution in multilingual models.** This is the *curse of
multilinguality* from {{cite:conneau2020xlmr}}. At a fixed size, quality in each
language falls as more languages are added. *Symptom:* a multilingual model does
worse than a single-language model on the big language it was also supposed to
serve.

**Benchmark saturation.** {{cite:wang2019glue}} was built to be hard. It was
largely solved within about a year. After that, differences between models on it
no longer told you anything. *Symptom:* a leaderboard where the top entries are
closer together than the variation between two runs of the same model. *This is
not a model failure.* It is a failure of the evaluation, and {{part:25}} is about
avoiding it.

**Unstable fine-tuning on small datasets.** Fine-tuning BERT on a few thousand
examples gives very different results with different random *seeds* (the starting
numbers for the random generator). *Detection:* fine-tune with several seeds and
report the spread. A result from one seed on a small dataset is not a real
measurement.

## 13. Alternatives

{#tbl:pretraining-objectives caption="Pretraining objectives for text, by what fraction of positions produce learning signal and what the resulting model can do. The last column is the honest reason each survives or does not."}

| Objective | Signal per token | Bidirectional | Can generate | Where it is used now |
|---|---|---|---|---|
| MLM {{cite:devlin2019bert}} | 15% | yes | no | embeddings, rerankers |
| MLM, no NSP {{cite:liu2019roberta}} | 15% | yes | no | the encoder default |
| Sentence-order + MLM {{cite:lan2020albert}} | 15% | yes | no | rarely, as a diagnostic |
| Replaced-token detection {{cite:clark2020electra}} | **100%** | yes | no | a minority choice |
| Causal LM {{cite:radford2019}} | 100% | no | **yes** | everything generative |
| Distillation {{cite:sanh2019}} | teacher-defined | inherits | inherits | deployment |

**Which of these compute the same function.** The first three differ only in
their extra objective and their training budget. RoBERTa is BERT with the budget
fixed. Replaced-token detection is a truly different objective. It fixes MLM's
biggest measured waste — and lost anyway. That is the row worth thinking about.

**Why causal LM won pretraining even though it only looks one way.** There are
three reasons, most important first. It trains on every position. Its objective
*is* the task, so it needs no fine-tuning to generate text. And generating text
turned out to be a general way to do every other task too — you can ask for an
answer in words. Looking both ways is a real advantage for encoding. It lost to
those three.

**Why encoders kept retrieval.** Retrieval means turning a fixed document into one
vector. Both sides of every token are available, and there is nothing to
generate. So the arguments that beat MLM at pretraining do not apply here.
{{ch:nlp-similarity}} shows the architecture that comes next.

## 14. Evaluation

**Is the pretraining code correct?** Four checks, all cheap:

1. **Starting loss $\approx \log|V|$** {{eq:mlm-baseline-loss}}. Any other
   starting value points to a bug in how labels line up, or in the vocabulary.
2. **The masking rate and branch proportions** match {{eq:bert-corruption}}. You
   must measure them, as `mlm-masking` does, not assume them.
3. **The loss is computed only at masked positions.** Test this by masking
   nothing. The loss should then be undefined or zero, not just small.
4. **The model really looks both ways.** Mask position 0 and check that the model
   beats chance. It can only do that by reading to the right.

**Is the pretrained model good?**

1. **Fine-tune on your own task**, with several seeds, and report the spread.
2. **Linear probing for each layer** ({{ch:nlp-contextual}}), if you use the
   model feature-based.
3. **Use benchmark scores only as a weak hint.** GLUE-style totals average over
   tasks of different sizes, with different scoring methods. That makes the total
   hard to interpret and easy to game. And a used-up benchmark tells you almost
   nothing about the differences you care about.

**The rule about method that this part keeps coming back to:** match the budgets
before you compare. {{cite:liu2019roberta}} shows what happens when someone
finally does.

## 15. Advanced Concepts

**Replaced-token detection.** {{maturity:ESTABLISHED}} {{cite:clark2020electra}}
uses a small *generator* model to swap in plausible wrong tokens. It then trains
the encoder to label every position as original or replaced. The model learns from
100% of positions, never sees `[MASK]`, and uses compute much more efficiently. It
is a better idea that is still a minority choice.

**Parameter sharing.** {{maturity:EMERGING}} {{cite:lan2020albert}} reuses the same
parameters in every layer. It also splits the embedding matrix into two smaller
ones, so the vocabulary width no longer has to match the hidden width. This cuts
the number of parameters but not the compute. For most deployments, compute is
what matters. That is why it stayed a niche idea.

**Distillation.** {{maturity:MATURE}} {{cite:sanh2019}} trains a 6-layer *student*
model to copy BERT's outputs. It keeps most of the performance with 40% fewer
parameters and 60% faster inference. It is the standard deployment step for
encoders. {{part:14}} treats it in general.

**Cross-lingual transfer.** {{maturity:ESTABLISHED}} {{cite:conneau2020xlmr}}
trains one MLM over a hundred languages. Skills then transfer to languages with
almost no labelled data. The price is the capacity dilution described in
{{sec:12-failure-modes}}.

**Encoders inside generative systems.** {{maturity:ESTABLISHED}} Today BERT is
used most often not for classification but for retrieval. *Bi-encoders* find many
possible matches quickly (*recall*); *cross-encoders* then pick the best ones
carefully (*precision*) ({{part:11}}, {{part:12}}). These sit inside systems
where the part the user sees is a decoder-only model.

## 16. Connection to Previous Chapters

**Backwards.** {{ch:nlp-contextual}} pointed out the gap this chapter closes: ELMo
glues its two one-direction models together. {{eq:dependency-closure}} shows why
truly two-way training needs the target removed from the input, not just hidden
in attention. {{ch:tf-architectures}} supplied the encoder stack and the two-way
attention pattern. {{ch:nlp-subword}} supplied the WordPiece vocabulary.
{{ch:dl-losses}} supplied the cross-entropy that {{eq:mlm-objective}} adds up.
{{ch:dl-lr-schedules}} supplied the warmup BERT needs. {{ch:tf-embeddings}}
supplied the weight tying that makes the MLM head almost free.

**Forwards.** {{ch:nlp-extraction}} fine-tunes this encoder for tasks that label
single tokens. {{ch:nlp-similarity}} fixes what BERT does badly out of the box —
sentence vectors — and builds the bi-encoder that {{part:11}} relies on.
{{part:9}} takes the pretraining question to large scale, and finds the lesson of
{{cite:liu2019roberta}} again in {{ch:fm-scaling-laws}}. {{part:14}} extends
fine-tuning to methods that do not copy the whole model. {{part:25}} treats the
benchmark saturation seen here as the central problem of evaluation.

## 17. Exercises

**Beginner**

1. Why can a bidirectional model not be trained with the objective of
   {{eq:clm-objective}}?
2. State the three branches of {{eq:bert-corruption}} and what each one is for.
3. What is `[CLS]`, and what trains it to be useful?

**Intermediate**

4. Work out the number of supervised predictions in a BERT pretraining run with
   $B=512$, $T=256$, $p=0.15$, and 500k steps. Compare it with a causal model at
   the same compute.
5. Using {{eq:dependency-closure}}, explain why masking the attention diagonal
   cannot replace removing the token.
6. NSP was removed with no loss in quality. Give ALBERT's explanation and the
   experiment that supports it.

**Advanced**

7. Write down a simple model of the trade-off between signal and context. Derive
   the best masking rate under it. Say which of your assumptions matters most to
   the answer.
8. {{eq:mask-distribution-shift}} shows the mismatch is built into the objective.
   Prove that no corruption rule that ever inserts a special token can remove it.
   Say what that means for ELECTRA.
9. Does RoBERTa's result mean the 2019-2020 encoder research told us nothing, or
   something weaker than that? Be precise about what it does and does not prove.

**Implementation**

10. Extend `mlm-training-loop` with next-sentence prediction, and then with
    sentence-order prediction. Measure how fast each extra loss falls. Connect
    the difference to ALBERT's explanation.
11. Try masking rates of $\{0.05, 0.15, 0.30, 0.50\}$. Plot the final MLM loss,
    and probe accuracy on a downstream task, against the rate.
12. Implement dynamic masking. Compare it with static masking over the same
    number of steps, keeping everything else fixed.
13. Implement replaced-token detection. A small generator fills in the masks, and
    the main model labels every position as original or replaced. Compare how
    fast it learns per step against MLM.

**Reasoning**

14. A colleague suggests MLM pretraining for a code-completion model (one that
    suggests the next lines of code). Explain what is wrong, using the objective
    itself rather than "that's not how it's done".
15. Encoders lost pretraining but kept retrieval. Explain both halves using the
    properties of {{eq:mlm-objective}}.

## 18. Interview Questions

**Beginner**

1. What is masked language modelling?
2. Why does BERT use `[MASK]`, and what problem does it create?
3. In one sentence, what is the difference between BERT and GPT?

**Intermediate**

4. Explain the 80/10/10 rule and the purpose of each branch.
5. What did RoBERTa change, and what did it establish?
6. Why did next-sentence prediction not work?

**Senior**

7. Would you pretrain an encoder today? When would you?
8. How would you choose between BERT-base, DistilBERT and a multilingual model for
   a production classifier?
9. Explain why MLM learns little per example, and what ELECTRA does about it.

**Systems**

10. Design how you would serve twenty text classifiers built from one pretrained
    encoder.
11. Your fine-tuned classifier gets worse over six months, with no change to the
    code. List the possible causes, and the monitoring that would have caught
    each one.

## 19. Research Questions

**What is the best masking rate for each model size?** 15% is inherited. Later
work trains successfully at much higher rates, especially for large models. Run a
sweep at three model sizes and see whether the best rate moves. The experiment is
small, and the answer would be truly useful.

**Why did ELECTRA lose?** It fixes MLM's most-quoted waste. It uses compute more
efficiently. It removes the `[MASK]` mismatch. Yet it is not the default. Is this
a real weakness, an accident of timing, or the effect of everyone already using
BERT tools? That is a question about how the field adopts methods, and you can
answer it.

**How much of the 2019-2020 encoder research survives matched budgets?**
{{cite:liu2019roberta}} did this for one model. Do it for five architecture claims
from that period, at matched budgets, and report what is left. A negative result
would be worth more than most positive ones.

**Is two-way pretraining worth trying again at scale?** The case against it was
low sample efficiency and the inability to generate. Both have changed. Compute is
far cheaper, and mixed objectives exist. Nobody has run the large two-way
experiment with a modern budget. Part of the reason is social — what the field
happens to be interested in — not technical.

## 20. Chapter Summary

Masked language modelling makes truly two-way pretraining possible by deleting
what the model must predict. {{eq:dependency-closure}} shows why nothing weaker
works. After one two-way layer, every position depends on every input. So the
target must be removed from the input, not just hidden inside the calculation.

The objective {{eq:mlm-objective}} has two costs, and both are measured.
{{eq:mlm-sample-efficiency}} shows that only 15% of positions produce a learning
signal. So for the same compute, MLM gets roughly one-seventh of the training
signal a causal objective gets. {{eq:mask-distribution-shift}} shows that `[MASK]`
fills 12% of pretraining tokens and none at inference. The 80/10/10 rule
{{eq:bert-corruption}} stops the model from spotting which positions are targets.
But it cannot remove the overall shift.

**{{cite:liu2019roberta}} changed no architecture and reached state of the art.**
It trained longer, on more data, with dynamic masking and no NSP. Its finding —
BERT was significantly undertrained — means that many architecture papers of the
same time were really measuring training budget. That is the same mistake
{{cite:levy2015}} found in the embedding research. It is also the one
{{ch:fm-scaling-laws}} finds at pretraining scale.

**Next-sentence prediction failed because its wrong examples were too easy.** A
random segment is about a different topic, and you can spot a topic change from
the words alone. {{cite:lan2020albert}}'s sentence-order prediction keeps the
topic the same, and it works. The lesson you can carry elsewhere: an extra task
teaches exactly what you need to tell its wrong examples apart, and nothing more.

Encoders lost pretraining to causal models on three counts: sample efficiency,
match between objective and task, and the ability to generate. They kept
retrieval. There, none of those arguments applies, and encoding a fixed document
while looking both ways is exactly the right job. That split is why this
chapter's models still run in real systems, underneath a decoder that is the part
users see.

## 21. Further Reading

Read {{cite:devlin2019bert}} for §3.1 and for the *ablations* in §5.1 —
experiments that remove one part at a time to see what it was doing. The
ablations are the more interesting half. In them the paper argues with itself
about which of its parts matter. Read next to {{cite:liu2019roberta}}, they show
how hard that question is to answer without matching budgets.

{{cite:liu2019roberta}} is the most useful paper in this chapter, and the least
glamorous. It is a *replication study*: it re-runs someone else's work carefully.
Read §3 and §4 as a template for comparing two systems honestly. Then notice how
much rarer it is to publish this than a new architecture.

Read {{cite:clark2020electra}} for the objective that fixes MLM's waste. Ask, as
you read, why it is not the default. Treat that as an open question, not a
settled one.

Read {{cite:lan2020albert}} for the sentence-order argument in §3 in particular.
The parameter-sharing ideas matter less than its explanation of why NSP was
useless.

{{cite:wang2019glue}} is best read looking back from today, knowing it got used
up. Its introduction argues the benchmark is hard and will stay useful. It is a
short, useful lesson in how much to trust that kind of claim.

**Where to go next:** {{ch:nlp-extraction}} puts this encoder to work on the
token-level tasks the encoder era was built for. It also asks honestly whether an
LLM should be doing them instead.
