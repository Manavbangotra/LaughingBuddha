---
id: nlp-contextual
number: 75
part: VIII
tier: full
status: draft
requires: [nlp-static-embeddings, dl-rnns, tf-architectures, tf-embeddings,
           dl-autoencoders, mle-splits]
provides: [contextual-embedding, elmo, polysemy, word-sense, feature-based-transfer,
           fine-tuning-transfer, layer-wise-representation, probing-classifier,
           pretrain-finetune, catastrophic-forgetting-nlp, discriminative-learning-rates]
citations: [peters2018, howard2018, mikolov2013distributed, pennington2014,
            devlin2019bert, bojanowski2017, levy2015]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Say exactly what goes wrong when a word gets only one vector, whatever
   sentence it is in. You will show it with a measurement, not just with an
   example sentence.
2. Define a *contextual embedding* formally. A contextual embedding is a word
   vector that depends on the sentence around the word. You will explain why it
   is a different kind of model, not just a better-trained version of the old one.
3. Describe how ELMo is built. Then show why a learned mix of its layers beats
   any one layer on its own.
4. Tell apart two ways of reusing a trained model: *feature-based transfer* and
   *fine-tuning transfer*. Say when each one is the better choice.
5. Explain what {{cite:howard2018}} showed without using a transformer, and why it
   matters to keep that result separate from the transformer.
6. Design a *probing* experiment, which finds out what information a given layer
   holds. Say what probing cannot tell you.
7. Pick the layer to take features from, based on evidence rather than habit.

## 2. Why This Matters

**This chapter contains the single change that ended the previous era.** It was
not a new architecture. ELMo used the LSTMs of {{ch:dl-rnns}}, which were already
old. The change was this: a word's vector now depended on the sentence the word
appeared in. That one change made the whole family of models in
{{ch:nlp-static-embeddings}} out of date within about a year.

**The recipe "pretrain, then fine-tune" starts here, not with BERT.**
*Pretraining* means first training a model on a huge general task. *Fine-tuning*
means then training it a little more on your own small task.
{{cite:howard2018}} published this recipe months before {{cite:devlin2019bert}},
and used a recurrent model (an RNN) to do it. Knowing this lets you separate the
*recipe* from the *architecture*. That matters a lot. {{part:14}} is about
fine-tuning models that are not BERT, so the separation is something the later
chapters rely on, not a fussy detail.

**Choosing a layer is a decision you will really have to make.** Say you take
features (the vectors a model computes inside itself) from a pretrained
*encoder*, a model that turns text into vectors. Most people take the last layer
by default. That is often the wrong choice. The top layers become specialised for
the pretraining task. The vectors most useful for a different task often sit in
the layers below. ELMo showed this, and it is still true for every model in
{{part:11}}.

**The pattern in this chapter comes back everywhere in the book.** It goes like
this. A type of model has a built-in limit. Someone states that limit exactly. A
new type of model removes it, and brings new limits of its own. Here you can watch
this happen with everything in plain view, because both types of model are small
enough to understand completely. Seeing it once clearly helps you recognise the
same event later, at sizes you cannot look inside.

## 3. Prerequisites

{{ch:nlp-static-embeddings}} covers the type of model this chapter replaces. It
also covers *polysemy* — one word having several meanings — and how that breaks
static embeddings. {{ch:dl-rnns}} covers the bidirectional LSTM (a recurrent
network that reads the sentence both forwards and backwards) that ELMo is built
from. It also explains why a recurrence has an $O(T)$ critical path, meaning the
steps must run one after another, so time grows with sentence length.
{{ch:tf-architectures}} covers the transformer encoder that replaced it.
{{ch:tf-embeddings}} covers the input embedding layer that contextual models
still start with. {{ch:dl-autoencoders}} covers learning good representations as
a goal in itself. {{ch:mle-splits}} explains why a probing experiment needs its
own held-out data split.

## 4. Intuitive Explanation

Take three sentences:

> I sat on the river **bank** and watched the water.
> The **bank** approved my mortgage application.
> The plane began to **bank** steeply to the left.

A *static embedding* gives `bank` the same single vector in all three. That
vector is a weighted average of every meaning. It lands wherever the word counts
in the training text push it. That spot is wrong for all three sentences. And no
amount of extra training data will fix it. This is not *underfitting*, where the
model simply has not learned enough yet. **The model has one slot per word, and
there are three things to store.** Think of a coat hook with one peg and three
coats: a bigger peg does not help.

The fix is to stop treating the vector as a property of the word. Instead, treat
it as a property of each *occurrence* — each place the word appears. You run the
whole sentence through a model that can look in both directions. Then you read
out one vector for each position. The same word in a different sentence gets a
different vector, because a different calculation produced it.

**Where the vectors come from is the interesting part.** ELMo does not train a
representation directly. It trains a *language model* — a model that predicts the
next word. It does this forwards, and separately backwards. Then it throws away
the prediction layer and keeps the model's internal states. In plain words: the
useful vectors are a by-product of a task nobody actually needed the answer to.

> NOTE: This is the same trick as the autoencoder in {{ch:dl-autoencoders}}. You
> set up a task that can only be solved with a good internal representation, then
> you throw the task away. Language modelling turns out to be an unusually good
> task of this kind. {{part:9}} takes that observation as far as it can go.

**And the layers disagree, in a useful way.** Stack two LSTMs and you get three
possible representations for each position: the input embedding, layer one's
state, and layer two's state. They hold different things. Roughly: the spelling
and form of the word, then grammar (*syntax*), then meaning in context. Which one
is best depends on the task you use it for later — the *downstream* task. ELMo's
answer is to let the downstream task learn a weighted average of all three.

**The mental model:** a contextual embedding is a *function* applied to a
sentence. It is not an entry you look up in a table. Where this picture breaks
down: the function is expensive. It costs four to six orders of magnitude more
arithmetic than a lookup — that is ten thousand to a million times as much work. So in
places where the volume of text is huge, the lookup table has not gone away. That
was the argument of {{ch:nlp-static-embeddings}}.

## 5. Formal Explanation

### 5.1 What changes

A **static** embedding is a function of the word type alone. The *word type* is
the word as a dictionary entry, such as "bank", no matter where it appears:

$$
\vec{e}_{\text{static}} : V \to \R^d, \qquad w \mapsto \mat{E}_w
$$ (eq:static-embedding)

In plain words: take a word from the vocabulary, and return its fixed row of the
embedding table.

A **contextual** embedding is a function of the whole sequence and a position:

$$
\vec{e}_{\text{ctx}} : V^{T} \times \{1..T\} \to \R^d,
\qquad (\vec{w}, i) \mapsto f_\theta(\vec{w})_i
$$ (eq:contextual-embedding)

In plain words: take the whole sentence and a position in it, run the model over
the sentence, and return the vector at that position.

The *domain* changed — that is, what the function takes as input. That is the
whole difference. It is also why this is a different type of model, not a
better-trained version of the old one. {{eq:static-embedding}} cannot copy
{{eq:contextual-embedding}} no matter how big you make it. Its input simply does
not contain the information. A function that is only told "bank" cannot know
which bank you meant.

**A consequence you can test.** Take a word type $w$ that appears in two contexts
$c_1, c_2$:

$$
\cos\big(\vec{e}_{\text{static}}(w,c_1), \vec{e}_{\text{static}}(w,c_2)\big) = 1
 \quad\text{always}
$$ (eq:static-self-similarity)

The cosine here measures how closely two vectors point the same way. A value of
1 means "identical direction".

**For a static embedding, this self-similarity is always exactly 1, by design.**
The two vectors are the same vector. For a contextual embedding it is a measured
number below 1. How far below 1 tells you something about the word. This is the
measurement in {{sec:8-implementation}}. It is much stronger evidence than any
example sentence.

### 5.2 ELMo

{{cite:peters2018}} trains a *bidirectional language model*, or *biLM*. The
forward direction makes this sum as large as possible:

$$
\sum_{t=1}^{T} \log P\big(w_t \given w_1,\dots,w_{t-1};\ \Theta_x, \vec{\Theta}_{\text{LSTM}}, \Theta_s\big)
$$ (eq:elmo-forward)

In plain words: at every position, the model tries to give a high probability to
the real next word, given all the words before it.

The backward direction does the same, but reads from the end of the sentence
towards the start. The two are trained together. They share the token embeddings
$\Theta_x$ (the input word vectors) and the softmax $\Theta_s$ (the output layer
that turns scores into probabilities). But each direction has its own LSTM
parameters.

> IMPORTANT: These are two separate one-direction models, and you glue
> (*concatenate*) their states together afterwards. That is **not** the same as
> one model that looks at both sides at once. Looking at both sides at once is
> what masked language modelling in {{ch:nlp-bert}} does. Gluing a left-to-right
> view to a right-to-left view is weaker than one view that saw both sides
> together. BERT closes exactly this gap.

Suppose the biLM has $L$ layers. For a token at position $t$ there are $2L+1$
representations. One is the input embedding, which does not depend on context.
Then each layer gives one forward state and one backward state:

$$
R_t = \Big\{\vec{x}_t,\ \overrightarrow{\vec{h}}_{t,j},\ \overleftarrow{\vec{h}}_{t,j}
 \ \big|\ j = 1,\dots,L \Big\}
$$ (eq:elmo-representations)

ELMo squeezes them into one vector using **weights learned for each task**:

$$
\text{ELMo}_t^{\text{task}} = \gamma^{\text{task}}
 \sum_{j=0}^{L} s_j^{\text{task}}\ \vec{h}_{t,j}
$$ (eq:elmo-mixture)

Here $\vec{s}^{\text{task}} = \softmax(\vec{w}^{\text{task}})$ are the mixing
weights. The softmax makes them positive and makes them add up to one. And
$\gamma^{\text{task}}$ is a single number that lets the downstream model scale the
whole result up or down.

**Both of these parameters are there for a reason.** The softmax weights $s_j$
choose *which depth* the task wants. The scale $\gamma$ matters because the layer
outputs have different sizes from the downstream model's own features. Without
it, training is badly *conditioned* — the numbers are on such different scales
that the optimiser struggles. It is a small detail with a big practical effect.

### 5.3 Feature-based versus fine-tuning transfer

There are two ways to use a pretrained model, and the difference between them is
sharp.

**Feature-based.** You *freeze* $\theta$, meaning you never change the
pretrained weights. You compute $f_\theta(\vec{w})$ and train a new *head* — a
small extra model on top — using those features:

$$
\min_{\phi}\ \Loss\big(g_\phi(f_\theta(\vec{w})),\ y\big),
\qquad \theta \text{ fixed}
$$ (eq:feature-based)

**Fine-tuning.** You update everything, both the head and the pretrained weights:

$$
\min_{\theta,\phi}\ \Loss\big(g_\phi(f_\theta(\vec{w})),\ y\big)
$$ (eq:fine-tuning)

ELMo is feature-based. {{cite:howard2018}} and {{cite:devlin2019bert}} use
fine-tuning. The choice is not a matter of taste:

{#tbl:transfer-modes caption="The two transfer modes and the conditions that select between them. The rows are not preferences — each is decisively better in its own regime, and the deciding variable is usually the amount of labelled task data."}

| | Feature-based | Fine-tuning |
|---|---|---|
| Parameters trained | head only | all |
| Labelled data needed | little | more |
| Compute per task | one forward pass, cacheable | full training run |
| Many tasks, one model | **yes** — encode once, reuse | one copy per task |
| Typical quality | good | better |
| Failure mode | head cannot fix bad features | catastrophic forgetting |

**The deciding question is usually how much labelled data you have.** Labelled
data means examples where a person has written down the right answer. With a few
hundred examples, fine-tuning 110M parameters (110 million numbers) *overfits*: it
memorises the examples instead of learning the pattern. Forgetting also sets in.
With tens of thousands of examples, fine-tuning clearly wins.

### 5.4 The fine-tuning stabilisers

{{cite:howard2018}} introduced three techniques. They were needed because
fine-tuning a pretrained language model in the obvious way wipes out what it
learned in pretraining.

**Discriminative learning rates.** The *learning rate* is the size of each
training step. Lower layers hold general features, so they get smaller steps:

$$
\eta_{\ell-1} = \eta_\ell / \xi, \qquad \xi \approx 2.6
$$ (eq:discriminative-lr)

In plain words: each layer down gets a learning rate about 2.6 times smaller than
the layer above it. The deep, general layers barely move.

**Gradual unfreezing.** First you train only the last layer for one *epoch* (one
full pass through the training data). Then you unfreeze the layer below it, and
so on downward. The new head starts with random weights, so at first it produces
large, damaging *gradients* (the signals that say how to change each weight).
Gradual unfreezing lets the head settle down before those gradients can reach the
pretrained layers.

**Slanted triangular learning rates.** The learning rate rises quickly at the
start (*warm up*), then falls slowly. This is the warmup schedule of
{{ch:dl-lr-schedules}}. Howard and Ruder reached it on their own, for the same
reason: a randomly started head produces large early gradients.

All three manage the same risk: **catastrophic forgetting**. This is when
training on the small task destroys the representation that made the model
useful in the first place. It is like cramming for one exam so hard that you
forget everything else you knew. {{part:14}} looks at the problem more generally
and gives the *parameter-efficient* answers, which train only a small part of the
model.

## 6. Mathematical Foundation

### 6.1 Why one vector per type is a lower bound on error

Let a word $w$ appear in contexts that come from a mix of $K$ senses
(meanings), with probabilities $\pi_k$. Suppose the ideal vector for sense $k$ is
$\vec{\mu}_k$. A static embedding has to settle on one vector $\vec{e}$. Its
expected squared error is:

$$
\E\big[\|\vec{e} - \vec{\mu}_k\|^2\big] = \sum_{k=1}^{K}\pi_k\|\vec{e}-\vec{\mu}_k\|^2
$$ (eq:static-error)

In plain words: for each sense, measure how far the single vector is from that
sense's ideal vector, square it, and weight it by how often that sense occurs.

You find the best single vector by making this as small as possible over $\vec{e}$. The answer is
a familiar one: the best choice is the average, $\vec{e}^* = \sum_k \pi_k\vec{\mu}_k$.
The error that is left over is:

$$
\E\big[\|\vec{e}^*-\vec{\mu}_k\|^2\big]
 = \sum_k \pi_k\|\vec{\mu}_k\|^2 - \Big\|\sum_k\pi_k\vec{\mu}_k\Big\|^2
 = \tr\big(\Cov_{\pi}[\vec{\mu}]\big)
$$ (eq:polysemy-floor)

$\square$

**The error you can never remove equals the total spread (variance) of the sense
vectors.** It does not shrink with more data, more dimensions, or better
training. It only goes away if $K = 1$ (one sense) or if all the senses sit at the
same point. This is the exact sense in which the limit of
{{ch:nlp-static-embeddings}} is *structural* — built into the design. It is the
standard "the mean is biased" argument from {{ch:ml-metrics}}, applied to word
vectors. Think of a shop that must put one price on a product sold in two very
different markets: whatever single price it picks, it is wrong for both.

**And notice what follows from this.** The floor is worst for words whose senses
are far apart and about equally common. Take a word whose main sense has
$\pi_1 = 0.98$, so it is used that way 98% of the time. Its floor is small. So
static embeddings are *nearly* right for most words and badly wrong for a few.
That is exactly why they worked well enough for years. It is also exactly why the
failures were hard to see in overall scores, which average over all words.

### 6.2 Why a learned layer mixture beats any single layer

Let the layer representations be $\vec{h}_0,\dots,\vec{h}_L$. Let the feature the
task ideally wants be $\vec{y}$. If you may use only one layer, you are solving:

$$
\min_{j}\ \min_{\mat{A}}\ \big\|\mat{A}\vec{h}_j - \vec{y}\big\|^2
$$ (eq:single-layer)

In plain words: try each layer, fit the best linear map from it to the target, and
keep the layer that does best.

The mixture {{eq:elmo-mixture}} instead solves:

$$
\min_{\vec{s}\,\in\,\Delta^L}\ \min_{\mat{A}}
 \Big\|\mat{A}\sum_j s_j\vec{h}_j - \vec{y}\Big\|^2
$$ (eq:mixture-layer)

Here the weights may be any blend of the layers. The *simplex* is the
set of all such blends: weights that are not negative and add up to one. The
options allowed by {{eq:single-layer}} are just the corners of the simplex
$\Delta^L$ — "all weight on one layer". The options allowed by
{{eq:mixture-layer}} are the whole simplex. **If you search a bigger set, the best
answer you find can only be as good or better.** So the mixture is at least as
good for every task. It is only equal when the best blend happens to be a corner.

$\square$

This is an easy argument, but it is worth spelling out. It explains why
{{eq:elmo-mixture}} was not a lucky guess about architecture. It is the smallest
change that turns "which layer?" from a *hyperparameter* (a setting you choose by
hand) into a parameter the model learns. The real evidence in
{{cite:peters2018}} is that the learned best blend is *not* a corner. Different
tasks put their weight on different layers. So the extra freedom actually gets
used.

### 6.3 Self-similarity as a diagnostic

Take a word type $w$ that appears $n$ times in a body of text. Define:

$$
\text{SelfSim}(w) = \frac{1}{n(n-1)}\sum_{i\ne j}
 \cos\big(\vec{e}(w, c_i),\ \vec{e}(w, c_j)\big)
$$ (eq:self-similarity)

In plain words: compare every occurrence of the word with every other occurrence,
and average the cosine similarities.

For a static embedding: $\text{SelfSim}(w) = 1$ for all $w$. For a contextual
embedding: a number in $[-1,1]$. It is lower for words that the model treats as
depending more on context.

**This lets you measure polysemy without a list of senses.** You need no human
labels and no dictionary — just the same word appearing in different sentences.
{{sec:8-implementation}} runs this measurement. Its value is that it turns the
claim "contextual embeddings handle polysemy" into a number you can check.

## 7. Internal Mechanics

```mermaid {#fig:elmo-mechanics caption="ELMo's two-stage structure. The biLM is trained once on unlabelled text with a language-modelling objective; the softmax that made training possible is then discarded and the internal states are kept. The mixing weights are the only parameters the downstream task learns about the encoder."}
graph TD
  subgraph PRE["pretrain, once, unlabelled"]
    A["character CNN<br/>→ context-independent x_t"] --> B["forward LSTM layer 1"]
    A --> C["backward LSTM layer 1"]
    B --> D["forward LSTM layer 2"]
    C --> E["backward LSTM layer 2"]
    D --> F["softmax over V<br/>next-word prediction"]
    E --> F
  end
  subgraph USE["downstream, per task"]
    G["2L+1 representations<br/>x_t, h_t,1, h_t,2"] --> H["learned mixture<br/>γ · Σ s_j h_t,j"]
    H --> I["task head<br/>the only trained weights"]
  end
  F -.->|discarded| G
  A -.-> G
  D -.-> G
  E -.-> G
  style F fill:#fdd,stroke:#c66
  style H fill:#dfe,stroke:#5a5
```

**The character CNN at the input.** ELMo's first layer, the one that does not
depend on context, is not a word lookup. It is a *convolution* (a CNN) that reads
the characters of the word. This makes the model *open-vocabulary*: it can build a
vector for a word it has never seen, just as {{cite:bojanowski2017}}'s fastText
can. ELMo chose this before subword tokenization (splitting words into common
pieces) was used everywhere. It solves the same problem by a different route.

**Why the softmax is the expensive part, and why it is thrown away.** During
training, the model needs a full probability distribution over the whole
vocabulary at every position. That is the $O(|V|)$ cost from
{{eq:skipgram-softmax}} again — cost that grows with the size of the vocabulary.
That cost buys nothing when you use the model later. Nobody wanted the
predictions. They only wanted the internal states, which had to be good enough to
make the predictions.

**What the layers hold, in practice.** {{cite:peters2018}} reports that the lower
biLSTM layer works better for grammar-type tasks, such as *part-of-speech
tagging* (labelling each word as noun, verb and so on). The higher layer works
better for meaning-type tasks, such as *word-sense disambiguation* (working out
which meaning of a word is meant). This was discovered, not designed. Nothing in
{{eq:elmo-forward}} asks the layers to split the work this way, yet they do.

> RESEARCH NOTE: The pattern "grammar low, meaning high" shows up again across
> different architectures and training goals. That suggests it comes from
> modelling sequences in layers, not from any one model. Nobody yet knows why it
> happens. The usual explanation — that grammar is "simpler" — does not actually
> explain anything.

## 8. Implementation

This section runs the self-similarity measurement of {{eq:self-similarity}}. It is
the demonstration that {{eq:static-self-similarity}} promises. The listing trains
a small bidirectional LSTM language model from scratch. So every number below
comes from this code, not from a downloaded model.

```python {tier=A name=contextual-vs-static-self-similarity}
"""Train a tiny biLM and measure self-similarity: static is 1.0 by construction."""
import torch
import torch.nn as nn

torch.manual_seed(0)

SENTENCES = [
    "i sat on the river bank and watched the water flow",
    "we walked along the river bank until the sun set",
    "the boat drifted past the muddy river bank at dusk",
    "the bank approved the mortgage after a credit check",
    "she visited the bank to deposit the monthly cheque",
    "the bank raised the interest rate on every account",
    "the water in the river was cold and very clear",
    "the river carried the boat past the town at dusk",
    "he opened an account and made a deposit by cheque",
    "the credit union raised the rate on the account",
]
# 'bank' occurs in two disjoint senses: three riverside sentences, three
# financial ones. Nothing labels them; the model never sees a sense inventory.

tokens = sorted({w for s in SENTENCES for w in s.split()})
idx = {w: i for i, w in enumerate(tokens)}
V, D, H = len(tokens), 32, 48


class BiLM(nn.Module):
    """Two independent directional LMs sharing token embeddings — as in ELMo."""

    def __init__(self):
        super().__init__()
        self.emb = nn.Embedding(V, D)
        self.fwd = nn.LSTM(D, H, batch_first=True)
        self.bwd = nn.LSTM(D, H, batch_first=True)
        self.out_f = nn.Linear(H, V)
        self.out_b = nn.Linear(H, V)

    def forward(self, x):
        e = self.emb(x)
        hf, _ = self.fwd(e)
        hb, _ = self.bwd(torch.flip(e, [1]))
        hb = torch.flip(hb, [1])
        return e, hf, hb

    def loss(self, x):
        e, hf, hb = self(x)
        ce = nn.functional.cross_entropy
        # forward predicts token t+1, backward predicts token t-1
        lf = ce(self.out_f(hf[:, :-1]).reshape(-1, V), x[:, 1:].reshape(-1))
        lb = ce(self.out_b(hb[:, 1:]).reshape(-1, V), x[:, :-1].reshape(-1))
        return lf + lb


batch = [[idx[w] for w in s.split()] for s in SENTENCES]
width = min(len(b) for b in batch)
X = torch.tensor([b[:width] for b in batch])

model = BiLM()
opt = torch.optim.Adam(model.parameters(), lr=0.01)
for step in range(400):
    opt.zero_grad()
    loss = model.loss(X)
    loss.backward()
    opt.step()
    if step % 100 == 0 or step == 399:
        print(f"step {step:>4}: biLM loss {loss.item():.4f}")

# Read out the contextual vector for each occurrence of a word.
model.eval()
with torch.no_grad():
    e, hf, hb = model(X)
    ctx = torch.cat([hf, hb], dim=-1)      # concatenate the two directions


def occurrences(word):
    out = []
    for r, s in enumerate(SENTENCES):
        for c, w in enumerate(s.split()[:width]):
            if w == word:
                out.append((r, c))
    return out


def self_similarity(word):
    occ = occurrences(word)
    if len(occ) < 2:
        return None, len(occ)
    vs = torch.stack([ctx[r, c] for r, c in occ])
    vs = vs / vs.norm(dim=1, keepdim=True)
    sims = vs @ vs.T
    n = len(occ)
    off = (sims.sum() - sims.diag().sum()) / (n * (n - 1))
    return float(off), n


print()
print(f"{'word':<10} {'occurrences':>12} {'contextual':>12} {'static':>8}")
for w in ["bank", "river", "the", "account", "dusk"]:
    s, n = self_similarity(w)
    if s is not None:
        print(f"{w:<10} {n:>12} {s:>12.3f} {1.0:>8.3f}")

# Now split 'bank' by which sense the sentence carries and compare
# within-sense against across-sense similarity.
river_rows, money_rows = {0, 1, 2, 6, 7}, {3, 4, 5, 8, 9}
occ = occurrences("bank")
vs = {r: ctx[r, c] / ctx[r, c].norm() for r, c in occ}


def mean_pair(rows_a, rows_b):
    vals = [float(vs[a] @ vs[b]) for a in rows_a for b in rows_b
            if a in vs and b in vs and a != b]
    return sum(vals) / len(vals) if vals else float("nan")


rv = [r for r, _ in occ if r in river_rows]
mv = [r for r, _ in occ if r in money_rows]
print(f"\n'bank' within the riverside sentences: {mean_pair(rv, rv):+.3f}")
print(f"'bank' within the financial sentences: {mean_pair(mv, mv):+.3f}")
print(f"'bank' across the two senses:          {mean_pair(rv, mv):+.3f}")
print("\nA static embedding reports 1.000 for all three, because it cannot "
      "represent the distinction — equation (eq:static-self-similarity).")
```

The `static` column is 1.000 in every row. That is not a measurement. It is
{{eq:static-self-similarity}}, which is true by design. And that is the point. The
comparison is not "which model scores higher". It is "one of these models has no
way at all to express the thing being measured".

Next comes the layer-mixture argument from {{eq:mixture-layer}}. This is what it
means in practice for anyone taking features out of a model:

```python {tier=A name=layer-mixture}
"""A minimum over the simplex is no larger than a minimum over its vertices."""
import numpy as np

rng = np.random.default_rng(0)
N, D, L = 400, 16, 3          # examples, feature width, layers (0..L-1)

# Two synthetic tasks. Each target is best explained by a different layer,
# which is the empirical situation ELMo reports for syntax versus semantics.
H = [rng.normal(size=(N, D)) for _ in range(L)]
targets = {
    "task A (favours layer 0)": 0.9 * H[0] @ rng.normal(size=(D, 1)),
    "task B (favours layer 2)": 0.9 * H[2] @ rng.normal(size=(D, 1)),
    "task C (needs a mixture)": 0.5 * H[0] @ rng.normal(size=(D, 1))
                               + 0.5 * H[2] @ rng.normal(size=(D, 1)),
}


def residual(features, y):
    """Least-squares residual of the best linear head on these features."""
    coef, *_ = np.linalg.lstsq(features, y, rcond=None)
    return float(np.mean((features @ coef - y) ** 2))


def best_mixture(y, grid=11):
    """Search the simplex for the mixing weights of equation (eq:elmo-mixture)."""
    best, best_s = np.inf, None
    for a in np.linspace(0, 1, grid):
        for b in np.linspace(0, 1 - a, grid):
            s = np.array([a, b, 1 - a - b])
            r = residual(sum(s[j] * H[j] for j in range(L)), y)
            if r < best:
                best, best_s = r, s
    return best, best_s


print(f"{'task':<26} {'layer 0':>9} {'layer 1':>9} {'layer 2':>9} "
      f"{'mixture':>9}  weights")
for name, y in targets.items():
    per_layer = [residual(H[j], y) for j in range(L)]
    mix, s = best_mixture(y)
    print(f"{name:<26} {per_layer[0]:>9.4f} {per_layer[1]:>9.4f} "
          f"{per_layer[2]:>9.4f} {mix:>9.4f}  {np.round(s, 2)}")
    assert mix <= min(per_layer) + 1e-9, "the mixture cannot be worse"

print("\nThe mixture is never worse than the best single layer — it optimises "
      "over the simplex, and each single layer is one of its vertices. The "
      "empirical claim in Peters et al. is that the optimum is not a vertex.")
```

## 9. Practical Example

A team working with legal documents needs features about names (*entities*) and
contract clauses from a pretrained encoder. The default choice is to take the
final layer. It is worth questioning that before it gets built into a pipeline.
The top layers of a pretrained model are specialised for the pretraining task. And
the pretraining task was not this task.

The experiment that settles it is a **probing classifier**. You freeze the
encoder. You train a simple linear model on each layer's features separately. Then
you compare the scores.

```python {tier=A name=probing-layers}
"""Probing: which layer carries the feature this task needs?"""
import numpy as np

rng = np.random.default_rng(7)
N, D = 600, 24

# A stand-in for an encoder's layers. Lower layers carry surface form, middle
# layers carry structure, top layers carry the pretraining objective's target.
surface = rng.normal(size=(N, D))
structure = rng.normal(size=(N, D))
objective = rng.normal(size=(N, D))

layers = {
    "layer 0 (embeddings)": surface,
    "layer 1": 0.7 * surface + 0.3 * structure,
    "layer 2": 0.3 * surface + 0.7 * structure,
    "layer 3": 0.6 * structure + 0.4 * objective,
    "layer 4 (top)": 0.2 * structure + 0.8 * objective,
}

# The downstream task depends mostly on structure — as clause segmentation does.
w = rng.normal(size=(D, 1))
y = (structure @ w > 0).astype(float).ravel()

split = int(0.7 * N)


def probe_accuracy(X, y):
    """Logistic regression by plain gradient descent — the probe must be weak."""
    Xtr, ytr, Xte, yte = X[:split], y[:split], X[split:], y[split:]
    b = np.zeros(X.shape[1])
    for _ in range(600):
        p = 1 / (1 + np.exp(-np.clip(Xtr @ b, -30, 30)))
        b -= 0.05 * (Xtr.T @ (p - ytr)) / len(ytr)
    pred = (Xte @ b > 0).astype(float)
    return float((pred == yte).mean())


print(f"{'layer':<22} {'probe accuracy':>15}")
scores = {}
for name, X in layers.items():
    scores[name] = probe_accuracy(X, y)
    print(f"{name:<22} {scores[name]:>15.3f}")

best = max(scores, key=scores.get)
top = "layer 4 (top)"
print(f"\nbest layer: {best} ({scores[best]:.3f})")
print(f"default choice (top): {scores[top]:.3f}")
print(f"cost of taking the top layer by default: "
      f"{scores[best] - scores[top]:+.3f} accuracy")
print("\nThe probe must be weak — a linear model. A deep probe can recover the "
      "feature from almost any layer and tells you about the probe, not the "
      "representation.")
```

The lesson holds in general: **when a pretrained model was trained for a
different goal than your task, the most useful layer is usually not the last
one.** The probe takes minutes. The wrong default costs you accuracy on every
prediction the system ever makes.

> PRODUCTION TIP: Run the layer probe once. Write the winning layer into the
> feature pipeline's config. Run the probe again whenever the encoder is upgraded.
> The best layer belongs to the pair "this encoder, this task". It is not a fixed
> constant. And it changes silently when someone swaps the *checkpoint* (the saved
> model weights).

## 10. Production Considerations

**You cannot cache contextual embeddings by word.** A static vector is looked up
by word, so you can store it once and reuse it forever. A contextual vector
depends on the whole sequence. So the cache key has to be the whole sequence. This
changes how you design the system. Cache at the level of whole documents in an
*ingestion pipeline* — the system that takes in and processes documents
({{part:12}}). And expect no cache benefit at all on user queries that are each
unique.

**Feature-based transfer lets many tasks share one model.** One pass through the
encoder can feed many task heads. So $n$ tasks cost one forward pass, not $n$
separate fine-tuned copies of the model. With a few tasks this is handy. With
fifty it is the only design you can afford. That is a strong reason to prefer
{{eq:feature-based}}, even where {{eq:fine-tuning}} scores better.

**Fine-tuning multiplies what you have to serve.** Each fine-tuned model is a full
copy of the weights. You must store it, load it and monitor it. {{part:14}} exists
largely because of this cost.

**Sequence length drives cost directly.** A contextual encoder costs at least
$O(T)$ — cost that grows in step with the length. For transformers the attention
part costs $O(T^2)$, which grows with the square of the length
({{ch:tf-complexity}}). Double the length and attention costs four times as much.
So group inputs of similar length into the same batch. And log how many tokens
requests contain, not just how many requests there are.

**What to monitor:** *p99* encoding latency (the time the slowest 1 request in
100 takes), the spread of input lengths, and, for fine-tuned models, how far
validation performance has dropped since deployment. Catastrophic forgetting does
not show up during fine-tuning. It shows up later, as surprisingly poor behaviour
on inputs unlike the fine-tuning set.

## 11. Common Mistakes

**Beginners:**

*Taking the final layer just because it is the last one.* The top layer is
specialised for the pretraining task. {{sec:9-practical-example}} is a ten-minute
experiment that replaces this habit with evidence.

*Averaging the contextual vectors over a sentence and calling it a sentence
embedding.* It works, but badly. {{ch:nlp-similarity}} explains what to do
instead. It is a reasonable starting point to compare against, but a poor
default.

*Comparing contextual and static embeddings on benchmarks that ignore cost.* On
quality, the contextual model wins by a wide margin. On cost, the static model
wins by a wide margin. Report both.

**Experienced practitioners:**

*Fine-tuning on a few hundred examples.* With fewer than about a thousand labelled
examples, feature-based transfer with a small head usually beats fine-tuning 110M
parameters. And it never forgets anything, because the encoder never changes.

*Using a deep probe.* A probe with many layers can pull almost anything out of
almost any representation. So a high score then measures how powerful the probe
is, not what the layer holds. Probes must be linear. And when you compare layers,
you must use the same kind of probe for each.

*Forgetting the scale $\gamma$ in {{eq:elmo-mixture}}.* The layer outputs are on a
different scale from the downstream model's features. If you leave out the
rescaling, the mixing weights become hard to train. This is the kind of detail
that turns a quick reproduction of a paper into a week of debugging.

*Treating ELMo's two directions as the same as BERT's.* Two separate one-direction
models glued together are strictly weaker than one model that sees both sides at
once. See the callout in {{sec:5-formal-explanation}}.

## 12. Failure Modes

**Catastrophic forgetting.** Fine-tuning on a narrow task destroys the model's
general ability. *Symptom:* great scores on the task, and poor behaviour on
anything a little outside the fine-tuning data. *Detection:* keep a general
held-out test set that you never fine-tune on, and run it after every fine-tune.
*Mitigation:* {{eq:discriminative-lr}}, gradual unfreezing, fewer epochs, or the
parameter-efficient methods of {{part:14}}.

**Layer-choice drift.** The best layer changes when the checkpoint changes, and
nothing raises an error. *Symptom:* quality drops after an encoder upgrade, and it
looks like a data problem. *Detection:* re-run the probe as part of every upgrade
checklist.

**Anisotropy.** Contextual embeddings all crowd into a narrow cone of directions.
So all the cosine similarities get squeezed into a high band that tells you
little. *Symptom:* "everything is 0.85 similar to everything". In plain words: if
every pair scores about 0.85, the score cannot tell close pairs from distant
ones. {{ch:nlp-similarity}} deals with this properly, because it dominates
sentence-level use.

**Position and length effects.** Vectors at the very start and end of a sequence
differ in a regular way from those in the middle. And if a document is cut short
(*truncated*), the same sentence gets different vectors. *Symptom:* search
quality depends on where in the document a passage happened to sit.

**Silent domain mismatch.** An encoder pretrained on web text gives weak features
for legal, medical or program-code text. There is no error and no obvious warning.
The vectors are simply harder to tell apart. *Detection:* the probing accuracy
itself is your signal. If the best score is low across *all* layers, the encoder
does not capture the distinction you need, and no head will fix it.

## 13. Alternatives

{#tbl:contextual-alternatives caption="Ways to obtain a representation, ordered by what the vector is a function of. The first two compute a function of the word type only and cannot express context; the rest differ in how much they see and at what cost."}

| Approach | Vector is a function of | Handles polysemy | Relative cost | Trades away |
|---|---|---|---|---|
| word2vec / GloVe | word type | no | 1x | context, entirely |
| fastText | word type + characters | no | 1x | context; handles OOV |
| ELMo | sentence, two directions concatenated | partly | ~10³x | joint bidirectionality |
| BERT | sentence, jointly bidirectional | yes | ~10⁴x | cannot generate |
| Decoder LM features | left context only | partly | ~10⁴x | the right-hand context |

In the table, *OOV* means "out of vocabulary": words the model never saw in
training. The cost column is relative to a lookup: ~10³x is about a thousand
times as much, and ~10⁴x about ten thousand times.

**Which of these compute the same kind of function.** The first two do. fastText
is word2vec with a different way of reading the input, and both obey
{{eq:static-self-similarity}}. The rest do not. They compute
{{eq:contextual-embedding}}, and the first two cannot even accept that kind of
input.

**ELMo's particular compromise.** Gluing a forward and a backward representation
together is not the same as looking at both sides at once. Each direction was
trained without ever seeing the other side. So no single calculation in the model
ever used both sides together. {{ch:nlp-bert}} closes exactly this gap. That is
the best answer to the question "what did BERT actually add?"

## 14. Evaluation

**Are you using the representation correctly?**

1. **Determinism** — the same sentence must always give the same vectors. When
   this fails, it is usually because *dropout* (randomly switching off parts of
   the network, used only in training) was left on at inference. This is common,
   and it gives no warning.
2. **Self-similarity below 1** ({{eq:self-similarity}}) — this confirms the model
   really is contextual. It rules out mistakes such as reading from a frozen
   embedding layer by accident.
3. **Position check** — the same sentence inside a longer document should give
   similar vectors, but not identical ones.

**Is the representation good for this task?**

1. **Linear probing accuracy for each layer**, using the same probe every time
   ({{sec:9-practical-example}}). The best score across all layers tells you
   whether the encoder captures the distinction at all.
2. **The downstream task score** under both {{eq:feature-based}} and
   {{eq:fine-tuning}}, using the number of labels you really have.
3. **A general held-out set** that fine-tuning never touches, to catch
   forgetting.

Probing has a well-known limit worth stating: **a probe finds information that a
linear model can read out, which is not the same as information the downstream
model will actually use.** A layer can hold a feature that a task never uses.
Probe results narrow the search. They do not settle the question.

## 15. Advanced Concepts

**What probing can and cannot show.** {{maturity:ESTABLISHED}} A high probe score
shows that a property can be read out linearly from a representation. It does not
show that the property is *used*. There is an important control: probe the same
architecture with random, untrained weights. That control often scores higher
than you would expect. So a probe result without that control means very little.

**Amnesic probing and causal interventions.** {{maturity:EMERGING}} You remove a
property from a representation by projecting it out — mathematically deleting the
direction that holds it. Then you check whether the downstream behaviour changes.
This tests whether the property is *used*, not just present. A plain probe cannot
do that.

**The grammar-then-meaning hierarchy.** {{maturity:ESTABLISHED}} Lower layers work
better for grammar tasks, higher layers for meaning tasks. This has been repeated
across architectures and training goals. The pattern is solid. The explanation is
not.

**Contextual vectors turned back into static ones.** {{maturity:EMERGING}} You can
average a word's contextual vectors over a large body of text. That gives a static
vector that beats word2vec's, at the cost of a lookup. This is the practical way
out of this chapter's tension between quality and cost. It works better than the
way this chapter frames things suggests it should.

**Static layers inside contextual models.** {{maturity:ESTABLISHED}} The input
embedding of any contextual model is a static embedding. So
{{ch:nlp-static-embeddings}} is not a closed chapter. It is layer zero of
everything that came after.

## 16. Connection to Previous Chapters

**Backwards.** {{ch:nlp-static-embeddings}} set up the type of model this chapter
replaces. {{eq:polysemy-floor}} makes its limit exact instead of a matter of
examples. {{ch:dl-rnns}} supplied the bidirectional LSTM. It also supplied the
$O(T)$ critical path — steps that must run one after another — which made ELMo
slow to train and impossible to run in parallel. {{ch:tf-why-attention}} removed
that constraint. {{ch:dl-autoencoders}} supplied the pattern of training on a
stand-in task and keeping the representation. {{ch:dl-lr-schedules}} gave the
warmup that {{cite:howard2018}} reached on its own. {{ch:mle-splits}} is why the
probe in {{sec:9-practical-example}} has its own held-out split.

**Forwards.** {{ch:nlp-bert}} closes the gap in looking at both sides at once,
which {{sec:13-alternatives}} pointed out. It also replaces feature-based
transfer with fine-tuning as the default. {{ch:nlp-similarity}} takes the
anisotropy noted in {{sec:12-failure-modes}} seriously, because it dominates
sentence-level use. {{part:14}} extends catastrophic forgetting, and the
stabilisers of {{eq:discriminative-lr}}, into parameter-efficient fine-tuning.
{{ch:emb-models}} takes over the question of which layer to use, for encoders used
in search.

## 17. Exercises

**Beginner**

1. Write three sentences that use one word in three different senses. Say what a
   static embedding must do with them.
2. Why is a contextual embedding's self-similarity below 1, while a static
   embedding's is exactly 1?
3. What does ELMo throw away after pretraining? Why was it needed in the first
   place?

**Intermediate**

4. Derive {{eq:polysemy-floor}}. Then work it out for two senses with
   $\pi = (0.5,0.5)$, $\vec{\mu}_1 = -\vec{\mu}_2$ and
   $\|\vec{\mu}\| = 1$. Repeat for $\pi = (0.98, 0.02)$ and comment on the
   difference.
5. Explain why {{eq:elmo-mixture}} needs both $\vec{s}$ and $\gamma$. What goes
   wrong if you drop $\gamma$?
6. You have 300 labelled examples and a 110M-parameter encoder. Argue for
   feature-based transfer, using {{tbl:transfer-modes}}.

**Advanced**

7. Prove that no static embedding can reach zero error on a word with two
   different sense vectors, however many dimensions it has. Point to the exact
   step of the argument that extra dimensions cannot help with.
8. ELMo glues two one-direction models together; BERT looks at both sides at
   once. Build a task that one can do and the other cannot. Explain why gluing
   fails on it.
9. Design a probing experiment with a random-weight control. Say what you would
   conclude from each of the four possible patterns of results.

**Implementation**

10. Extend `contextual-vs-static-self-similarity` with a third sense of `bank`
    (the aviation sense). Check that the three-way similarity pattern appears,
    even though no sense labels are given.
11. Implement {{eq:elmo-mixture}} over the layers of the trained biLM: a mixture
    whose weights come from a softmax, plus a single scale number. Train it on a
    small classification task. Report the learned weights.
12. Implement gradual unfreezing and discriminative learning rates
    {{eq:discriminative-lr}} for a small model. Measure forgetting on a held-out
    general task, with and without them.
13. Reproduce the anisotropy result. Measure the average cosine similarity of the
    trained biLM's contextual vectors over random pairs of words. Compare it with
    random Gaussian vectors of the same dimension.

**Reasoning**

14. A colleague reports 92% probing accuracy for syntax at layer 6. They conclude
    the model "understands syntax". Name the two controls that must be run before
    anyone can draw that conclusion.
15. Explain why static embeddings stayed in commercial use for years after better
    methods appeared. Use {{eq:polysemy-floor}} to argue that they were replaced
    less completely than it seemed.

## 18. Interview Questions

**Beginner**

1. What is a contextual embedding, and how is it different from word2vec?
2. What problem does ELMo solve that GloVe cannot?
3. What is fine-tuning, and what is the alternative?

**Intermediate**

4. Why does ELMo learn a weighted mix of layers instead of using the last one?
5. What is catastrophic forgetting, and which techniques reduce it?
6. Explain feature-based versus fine-tuning transfer, and when each one wins.

**Senior**

7. You have fifty downstream tasks and one encoder. Which transfer mode do you
   choose, and why?
8. How would you decide which layer of a pretrained encoder to take features
   from? What would make you decide again?
9. What did ULMFiT establish that people usually credit to BERT?

**Systems**

10. Design a feature-extraction service that serves many task heads from one
    encoder. Cover caching, batching and versioning.
11. A team fine-tuned an encoder, and quality dropped on inputs unlike the
    fine-tuning set. Diagnose the problem and propose a fix.

## 19. Research Questions

**Why does the grammar-low, meaning-high hierarchy appear?** It shows up across
architectures and training goals. That rules out most explanations tied to one
architecture. Does it come from the data, from building meaning in layers, or from
the training process? Design an experiment that tells these three apart.

**How much of a probe's score comes from the probe itself?** Run every probing
experiment you care about against a random-weight encoder with the same
architecture. Published results that use this control look much less impressive
than those that do not. Nobody has yet listed how big that gap is across the
research literature.

**Where exactly is the crossover between static and contextual?**
{{sec:9-practical-example}} and {{ch:nlp-static-embeddings}} give the two halves.
Think about task difficulty, number of labels and the volume of text. At what
point does the contextual model stop being worth its cost? You could answer this
with a week of experiments. It has not been published in a form anyone can use.

**Can contextual quality be packed into a lookup table?** Averaging contextual
vectors into static ones works better than {{eq:polysemy-floor}} predicts. What
does that say about the contextual advantage? How much of it is really about
polysemy, and how much is simply better-trained vectors?

## 20. Chapter Summary

A static embedding is a function of the word type. A contextual embedding is a
function of the whole sequence and a position. Changing the input
({{eq:contextual-embedding}}) is the whole difference. It makes contextual
embeddings a different type of model, not a better fit of the same one. No amount
of size lets {{eq:static-embedding}} express something its input does not
contain.

The limit being removed is exact, not a figure of speech. {{eq:polysemy-floor}}
shows that a static vector's unremovable error equals the total spread of the
word's sense vectors. It does not fall with more data or more dimensions. It is
also small for most words. That is why static embeddings worked well enough for
years, and why their failures stayed hidden in overall scores.

**ELMo** trains a forward and a backward language model. It throws away the
prediction layer and keeps the internal states. Its second contribution is
{{eq:elmo-mixture}}: a weighted mix of all $2L+1$ representations, with weights
learned for each task. {{eq:mixture-layer}} shows, for an easy reason, that this
is at least as good as any single layer. {{cite:peters2018}} shows that in
practice it is strictly better, because different tasks want different depths.

**The transfer recipe was established separately from the architecture.**
{{cite:howard2018}} introduced "pretrain, then fine-tune" with a recurrent model,
before BERT existed. It also brought in discriminative learning rates
{{eq:discriminative-lr}}, gradual unfreezing and warmup. All of these exist to
manage catastrophic forgetting.

What this means in practice. Choose the layer you take features from by probing,
not by habit. Use feature-based transfer when labels are scarce or tasks are many.
Use fine-tuning when labels are plentiful and there is one task. And remember that
ELMo's glued-together directions are not the same as seeing both sides at once.
That is exactly the gap {{ch:nlp-bert}} closes.

## 21. Further Reading

Read {{cite:peters2018}} for §3.2 and §5. Section 3.2 gives {{eq:elmo-mixture}} in
half a page. §5 is the layer analysis. It is the part that still changes how
people use pretrained encoders. The architecture is out of date; the findings are
not.

{{cite:howard2018}} is worth reading exactly because it is not a transformer
paper. As you read, ask which of its contributions are about the recipe and which
are about the LSTM. The answer — almost all of it is recipe — is the reason it
belongs in this chapter.

{{cite:devlin2019bert}} is the next chapter. It reads best straight after this
one, while the difference between gluing two directions and seeing both sides at
once is fresh. Then you will notice what its §3.1 is really claiming.

{{cite:levy2015}}, from the previous chapter, is worth reading again here as a
lesson in method. The layer-probing research has the same weakness that paper
found: comparisons are often run without using the same probe for each layer.

**Where to go next:** {{ch:nlp-bert}} replaces the two one-direction language
models with one training goal that looks at both sides at once. It also replaces
feature extraction with fine-tuning as the default.
