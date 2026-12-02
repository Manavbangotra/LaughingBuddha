---
id: fm-pretraining
number: 80
part: IX
tier: full
status: draft
requires: [fm-what-they-are, nlp-bert, tf-architectures, tf-complexity,
           dl-optimizers, dl-lr-schedules, dl-normalization, mle-reproducibility]
provides: [causal-language-modelling, pretraining-run, loss-spike, checkpoint-restart,
           data-order, token-budget, unigram-baseline,
           training-instability, curriculum, packing]
citations: [brown2020, radford2019, touvron2023llama, hoffmann2022chinchilla,
            gao2020pile, devlin2019bert, clark2020electra, kingma2015adam,
            loshchilov2017sgdr]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. State the *causal language modelling* objective: predict the next token from
   the ones before it. Derive the three reasons it beat *masked* language
   modelling (filling in hidden tokens) for pretraining.
2. Compute the *unigram-entropy baseline* for a corpus. Use it to tell a working
   training run from a broken one within the first hundred steps.
3. Explain *sequence packing*, and why padding a pretraining batch wastes
   compute quadratically.
4. Explain *gradient accumulation*. Compute how many accumulation steps you need
   to reach a target token batch on given hardware.
5. Diagnose a *loss spike* (a sudden jump up in the loss) and name its three
   usual causes.
6. Explain what *bit-exact checkpoint resumption* needs, and why the order of
   the data is part of what you must save.
7. Plan a pretraining run from start to finish: the token budget, the batch
   schedule, how often to save checkpoints, and how much time to allow for
   failures.

## 2. Why This Matters

**This is the only activity in this book where a single mistake costs seven
figures** (millions of dollars). A pretraining run keeps thousands of
accelerators (GPUs or similar chips) busy for weeks. Suppose you find a data
bug when the run is 60% done. That is not a debugging session. It is a decision
about whether to throw away a month of a data centre's time.

**It is also the stage that decides everything after it.**
{{ch:fm-what-they-are}} showed that the later correction stages carry roughly
$10^{-8}$ of pretraining's information {{eq:adaptation-information-ratio}}.
Whatever the base model does not learn here, nothing later can put in.

**Most of the difficulty is engineering, not maths.** The objective is one line,
and it has not changed since {{cite:radford2019}}. What is hard is *running* it.
You must handle data order, saving checkpoints, restarting after hardware
failures, and loss spikes at 3am. A run is a months-long process with humans
watching the curves. **This is the only chapter in the book where that is the
subject.** It is what separates people who have done this from people who have
only read about it.

**And the checks work at smaller scales too.** The unigram baseline in
{{sec:6-mathematical-foundation}} tells you within the first minute whether
*any* language-model training run is working. It applies just as well to the
fine-tuning in {{part:14}} as to the biggest runs.

## 3. Prerequisites

You will use these earlier chapters:

- {{ch:fm-what-they-are}} for the pipeline, and why pretraining is stage one.
- {{ch:nlp-bert}} for masked language modelling. It also gave the count of how
  much training signal each method gets, which this chapter's comparison relies
  on.
- {{ch:tf-architectures}} for the decoder-only stack.
- {{ch:tf-complexity}} for $6ND$ and the memory terms. All of
  {{sec:10-production-considerations}} is that arithmetic put to use.
- {{ch:dl-optimizers}} for Adam, and {{ch:dl-lr-schedules}} for warmup and
  cosine decay.
- {{ch:dl-normalization}} for the tools that keep training stable.
- {{ch:mle-reproducibility}} for determinism (getting exactly the same result
  every time). Here it becomes checkpoint resumption.

## 4. Intuitive Explanation

The objective is the simplest one in this book: **given some text, predict the
next token.** Then repeat that over trillions of tokens.

That is all of stage one. The rest of this chapter is about one fact: doing this
at scale is a logistics problem, not a modelling problem. In plain words: the
recipe is easy, but cooking it for a million people at once is hard.

**Why this objective and not the masked one?** {{ch:nlp-bert}} did the count.
Masked language modelling trains on 15% of positions. Causal modelling trains on
100%. That is a factor of about 6.7 more signal for the same compute. But this
*sample efficiency* (learning per example) is only the first of three reasons,
and it is not the one that decided the matter.

The second reason is **task alignment**. The pretraining objective *is* the job
you deploy the model for. A causal model needs no new output layer (head), no
new output format and no fine-tuning before it can generate text. What it was
trained to do is exactly what you want it to do.

The third reason is a **general-purpose interface**. Once a model generates
text, every task becomes a text task. Classification becomes "write the label".
Translation becomes "write the translation". Extraction becomes "write the
JSON". That merging of all tasks into one is what let one model do everything.
An encoder cannot do this.

> NOTE: The first reason is the one people usually quote. The third is the one
> that actually decided it. Sample efficiency is a fixed multiplier. A universal
> interface is a change in kind. {{cite:clark2020electra}} fixed the sample
> efficiency of the masked approach, and it still did not change the outcome.
> That is the *natural experiment*: a real-world test that separates the causes.

**Now the logistics.** Your corpus is trillions of tokens. Documents range from
a tweet to a novel. Your accelerators want neat, fixed-size rectangular batches.
Attention costs $O(T^2)$, meaning the cost grows with the square of the sequence
length. So padding a short document out to the longest one in the batch wastes
compute quadratically. The answer is **packing**. You join documents end to end
into one long stream, and cut fixed-length windows out of it.

Your batch needs millions of tokens so that the gradients are stable. Your
device holds only a few thousand. The answer is **gradient accumulation**. You
run many small batches, add up their gradients, and take one update step.

Your run takes weeks, and hardware fails. The answer is **checkpointing**:
saving everything regularly so you can restart. The subtle part is that the
checkpoint must record *where you were in the data*. Otherwise a restart quietly
trains again on tokens the model has already seen.

**The mental model:** pretraining is one trivial objective, wrapped in a lot of
machinery. The machinery's only job is to keep a very large computation running
correctly for a month. Here is where that picture breaks down: the machinery is
not neutral. Data order, batch size and the learning-rate schedule all change
the final model. So the logistics are part of the modelling, whether you mean
them to be or not.

## 5. Formal Explanation

### 5.1 The objective

Take a sequence of tokens $\vec{x} = (x_1,\dots,x_T)$. The model splits the
probability of the whole sequence into a chain of next-token probabilities. This
is called an *autoregressive* factorisation:

$$
P_\theta(\vec{x}) = \prod_{t=1}^{T} P_\theta\big(x_t \given x_{<t}\big)
$$ (eq:autoregressive-factorisation)

In plain words: the chance of the whole sentence is the chance of the first
word, times the chance of the second word given the first, and so on. Training
makes the negative log likelihood small:

$$
\Loss_{\text{CLM}} = -\frac{1}{T}\sum_{t=1}^{T}
 \log P_\theta\big(x_t \given x_{<t}\big)
$$ (eq:clm-loss)

In plain words: average, over all positions, how surprised the model was by the
token that really came next.

**Every position adds a term.** The causal mask ({{ch:tf-masking-kv}}) stops
each position from seeing the future. That lets the model make all $T$
predictions in one forward pass. So the factorisation is cheap, even though it
has $T$ factors.

### 5.2 Perplexity

The number usually reported is the exponentiated loss, called *perplexity*:

$$
\text{PPL} = \exp\big(\Loss_{\text{CLM}}\big)
$$ (eq:perplexity)

Perplexity can be read as **an effective branching factor**. A perplexity of 20
means the model is as unsure as if it were picking evenly among 20 tokens at
each position. In plain words: like guessing the next word with 20 equally
likely options.

> WARNING: You can only compare perplexity between models that share a
> tokenizer. Change the vocabulary and you change how many tokens a text becomes.
> Then the per-token loss changes, even if the model knows exactly the same
> things. Comparing perplexities across tokenizers is one of the most common
> errors in research papers. {{ch:nlp-preprocessing}}'s *fertility* (tokens per
> word) is exactly the hidden factor that spoils the comparison.

### 5.3 Packing

Let the documents have lengths $\ell_1,\dots,\ell_n$, and let $T$ be the
context length. **Padding** puts one document in each row, filled out to $T$:

$$
\text{tokens processed} = nT,
\qquad
\text{useful fraction} = \frac{\sum_i \ell_i}{nT}
$$ (eq:padding-waste)

**Packing** joins all the documents into one stream and cuts it into windows of
length $T$:

$$
\text{rows} = \left\lceil \frac{\sum_i \ell_i}{T} \right\rceil,
\qquad \text{useful fraction} \approx 1
$$ (eq:packing-efficiency)

With a realistic spread of lengths, the padded useful fraction is often below
0.3. That means under a third of the compute does real work. So packing gives a
direct 3x saving on the largest cost in the whole project. In plain words:
padding is like posting each small letter in its own huge box; packing fills each
box.

Packing has a cost. A window may hold the end of one document and the start of
another. **A document-boundary mask** stops attention from crossing that seam.
Whether the mask is worth its complexity is a question you settle by
experiment. {{sec:15-advanced-concepts}} takes it up.

### 5.4 Batch size and gradient accumulation

The batch size that matters is counted in **tokens**, not sequences:

$$
B_{\text{tokens}} = B_{\text{device}} \times T \times N_{\text{devices}}
 \times A_{\text{accum}}
$$ (eq:token-batch)

Here $A_{\text{accum}}$ is the number of *micro-batches* whose gradients you add
up before one optimiser step. Gradient accumulation trades time for memory. It
gives exactly the same update as one bigger batch would. The price is running
$A_{\text{accum}}$ forward-and-backward passes one after another.

$$
\vec{g} = \frac{1}{A}\sum_{a=1}^{A} \nabla_\theta \Loss(\text{micro-batch}_a)
$$ (eq:gradient-accumulation)

**The division matters, and forgetting it is a common bug.** If you add up the
gradients without dividing, you scale the gradient by $A$. That interacts with
Adam's normalisation in a way that does not simply cancel out
({{ch:dl-optimizers}}). The result is a change in the effective learning rate
that nobody intended.

### 5.5 The schedule

Pretraining runs use a *warmup* (the learning rate rises slowly from zero),
followed by *cosine decay* (it falls along a smooth curve)
({{ch:dl-lr-schedules}}, {{cite:loshchilov2017sgdr}}):

$$
\eta(s) = \begin{cases}
 \eta_{\max}\,\dfrac{s}{s_{\text{warm}}} & s < s_{\text{warm}}\\[2ex]
 \eta_{\min} + \tfrac{1}{2}(\eta_{\max}-\eta_{\min})
   \Big(1 + \cos\pi\tfrac{s - s_{\text{warm}}}{s_{\text{total}} - s_{\text{warm}}}\Big)
   & s \ge s_{\text{warm}}
\end{cases}
$$ (eq:pretraining-schedule)

Two consequences matter in practice:

- **Warmup is not optional.** At step zero the parameters are random. Adam's
  estimate of the gradient's size (its *second moment*) is not yet useful. So a
  full-size step would be large and random. Skipping warmup is a reliable way to
  make a run *diverge* (blow up).
- **$s_{\text{total}}$ must be chosen before the run starts**, because the shape
  of the cosine depends on it. Suppose you decide halfway through to train
  longer. Then the schedule no longer decays to $\eta_{\min}$ at the end. The
  final model is measurably worse than one planned for the longer budget from
  the start. **The token budget is a commitment, not a target.** In plain words:
  you cannot stretch a race halfway through and expect the runner to pace it
  well.

## 6. Mathematical Foundation

### 6.1 The unigram baseline, and how to use it

Before training, the model's output scores (*logits*) are close to equal across
all tokens. So the starting loss is

$$
\Loss_{\text{init}} \approx \log |V|
$$ (eq:init-loss)

In plain words: a model that knows nothing picks evenly from the whole
vocabulary, and its loss is the log of the vocabulary size.

Now take a model that has learned only how common each token is, with no
context at all. It reaches the *unigram entropy*:

$$
\Loss_{\text{unigram}} = H(X) = -\sum_{v\in V} p(v)\log p(v)
$$ (eq:unigram-entropy)

$\square$

**These two numbers are the diagnostic.** For $|V| = 50{,}000$,
{{eq:init-loss}} gives $\log 50000 = 10.82$. The unigram entropy of English over
a subword vocabulary is usually around 6–7 nats. (A *nat* is a unit of
information, like a bit but using natural logs.)

So in the first minutes of any language-model training run, you should see
this:

1. **The loss starts near 10.8.** If not, something is wrong with the
   vocabulary size, the label shift or the way the loss is averaged.
2. **The loss falls quickly to ~6–7 and then slows.** That is the model learning
   token frequencies. It happens within a few hundred steps.
3. **The loss keeps going below the unigram entropy.** That, and only that, is
   the model learning to use *context*. A run that stops at the unigram entropy
   has a broken attention mask, a broken positional encoding or shuffled labels.

**Almost nobody runs the step 3 check.** It tells "training slowly" apart from
"not training at all" in the first ten minutes, rather than after the first ten
hours. In plain words: a student who only learns that "the" is the most common
word will improve at first, then get stuck. Getting below that point proves
they are reading the sentence.

### 6.2 Why causal beats masked, quantified

There are three terms. Only the first one is a number.

**Supervision density.** From {{ch:nlp-bert}}: masked language modelling (MLM)
trains on a fraction $p$ of positions. Causal modelling trains on all of them.

$$
\frac{\text{signal}_{\text{CLM}}}{\text{signal}_{\text{MLM}}}
 = \frac{1}{p} = \frac{1}{0.15} \approx 6.7
$$ (eq:supervision-ratio)

**Objective/deployment match.** MLM's training data contains `[MASK]` in 12% of
positions. Real use contains it in none ({{eq:mask-distribution-shift}}). Causal
modelling has no such gap: the training objective is exactly generation.

**Interface generality.** Any task you can write as text becomes one more case
of {{eq:clm-loss}}. You cannot put a number on this, yet it is the reason that
decided the outcome. The evidence: {{cite:clark2020electra}} removed the first
two disadvantages, and encoder pretraining still lost.

### 6.3 The token budget as a constrained optimisation

From {{ch:tf-complexity}}, training compute is $C \approx 6ND$, for $N$
parameters and $D$ tokens. Suppose your budget $C$ is fixed.
{{cite:hoffmann2022chinchilla}} finds that the split that gives the lowest loss
has

$$
N^* \propto C^{1/2},\qquad D^* \propto C^{1/2},
\qquad \frac{D^*}{N^*} \approx 20
$$ (eq:chinchilla-ratio)

In plain words: when your budget grows, grow the model and the data equally,
with about 20 training tokens per parameter.

**But the lowest loss is not the best choice for deployment.**
{{cite:touvron2023llama}} trains far past $D/N = 20$. Their argument: you pay
for training compute once, but you pay for inference compute on every request,
forever. A smaller model trained longer is cheaper to run.
{{ch:fm-scaling-laws}} derives the corrected objective. What belongs here is the
practical consequence. **The token budget is decided by how much the model will
be used, not only by training compute.** And it must be decided before step one,
because {{eq:pretraining-schedule}} depends on it.

### 6.4 A worked run plan

Take a 7B model trained on 2T tokens. It runs on 512 accelerators, each
sustaining $10^{15}$ FLOPs per second at 45% MFU. (*MFU*, model FLOPs
utilisation, is the share of the chip's peak speed you actually get.)

$$
C = 6ND = 6\times 7\times10^9\times 2\times10^{12} = 8.4\times10^{22}
$$

$$
t = \frac{C}{512\times 10^{15}\times 0.45}
 = \frac{8.4\times10^{22}}{2.3\times10^{17}}
 \approx 3.6\times10^{5}\ \text{s} \approx 4.2\ \text{days}
$$ (eq:run-duration)

In plain words: just over four days of the whole cluster working flat out.

With a token batch of $4\times10^6$, the run is
$2\times10^{12}/4\times10^6 = 500{,}000$ steps.

**And the failure budget.** Suppose the whole fleet has a mean time between
failures (MTBF) of 20 hours. Then a 4.2-day run should expect about 5
interruptions. If each restart loses an hour, that is 5 hours, or 5% of the run.
That is why you choose how often to save checkpoints based on the failure rate,
not by habit.

## 7. Internal Mechanics

```mermaid {#fig:pretraining-loop caption="A pretraining step. The data path on the left is where the subtle failures live: the sampler's position is part of the training state, and a checkpoint that omits it silently re-trains on seen tokens after a restart."}
graph TD
  A["corpus shards<br/>on object storage"] --> B["sampler<br/>seeded, resumable"]
  B --> C["pack into T-length windows<br/>no padding"]
  C --> D["micro-batch"]
  D --> E["forward + backward"]
  E --> F{"accumulated<br/>A micro-batches?"}
  F -- no --> D
  F -- yes --> G["all-reduce gradients<br/>across devices"]
  G --> H["clip, then optimiser step"]
  H --> I{"checkpoint<br/>step?"}
  I -- yes --> J["write weights + optimiser<br/>+ RNG + SAMPLER POSITION"]
  I -- no --> D
  J --> D
  style B fill:#fde,stroke:#c69
  style J fill:#dfe,stroke:#5a5
```

**What must be in a checkpoint.** The weights are the obvious part, and the
smallest part of the problem. A checkpoint you can truly resume from needs:

- **Model weights**, in the precision used for training, not a converted copy.
- **Optimiser state.** Adam keeps two running averages (*moments*) per weight.
  That is $8N$ bytes in fp32 ({{ch:tf-complexity}}), and it takes up most of
  the file.
- **Where you are in the learning-rate schedule.** That is the step counter,
  because {{eq:pretraining-schedule}} depends on it.
- **RNG state**, the state of the random number generator, used for dropout and
  any random data changes.
- **The data sampler's position**: which data comes next.

**The last one is the one people forget**, and when it goes wrong, nothing tells
you. A restart that resets the sampler trains again on tokens the model has
already seen. It does not crash. It does not make the loss spike. It just
quietly turns a run that should see each token once into one that sees some
tokens twice. {{cite:lee2022dedup}} shows what repeated exposure does: it
increases memorisation. A sampler that was not resumed creates exactly those
duplicates.

**Loss spikes.** A pretraining loss curve is not smooth. Sudden upward spikes are
normal. They have three usual causes:

1. **A bad data shard.** A *shard* is one chunk of the dataset. A bad one holds
   corrupted, repeated or unusual text. You find it by matching the step where
   the spike happened against the sampler position. That is another reason to
   log the position.
2. **Numerical instability** in the attention scores or in the optimiser's
   second moment. This usually happens in low precision, where numbers can
   overflow.
3. **A learning rate too high for the current shape of the loss surface**
   (its *curvature*). Warmup and gradient clipping exist to limit this.

The usual response is to skip the bad batches and restart from the last good
checkpoint. A run that spikes and then recovers by itself is fine. A run that
spikes and blows up has usually hit cause 2.

## 8. Implementation

Here is a complete causal language-model training loop. It is small enough to
run in seconds, and it checks the baselines from
{{sec:6-mathematical-foundation}} as it goes.

```python {tier=A name=pretraining-loop}
"""A causal LM pretraining loop, with the two baselines that diagnose it."""
import math
from collections import Counter

import torch
import torch.nn as nn

torch.manual_seed(0)

# A tiny structured corpus: sentences with real conditional structure, so a
# context-using model can beat the unigram baseline and a broken one cannot.
SUBJ = ["the doctor", "the engineer", "the chef", "the pilot"]
VERB = {"the doctor": "examined", "the engineer": "debugged",
        "the chef": "seasoned", "the pilot": "landed"}
OBJ = {"examined": "the patient", "debugged": "the service",
       "seasoned": "the dish", "landed": "the aircraft"}
TEXT = " . ".join(f"{s} {VERB[s]} {OBJ[VERB[s]]}" for s in SUBJ * 60).split()

vocab = sorted(set(TEXT))
idx = {w: i for i, w in enumerate(vocab)}
V = len(vocab)
data = torch.tensor([idx[w] for w in TEXT])

# --- the two baselines of section 6.1 ---------------------------------------
init_loss = math.log(V)
counts = Counter(TEXT)
total = sum(counts.values())
unigram_entropy = -sum((c / total) * math.log(c / total) for c in counts.values())

print(f"vocabulary {V} types, corpus {len(TEXT):,} tokens")
print(f"  loss at initialisation  log|V|      = {init_loss:.4f}")
print(f"  unigram entropy         H(X)        = {unigram_entropy:.4f}")
print(f"  a working run must fall BELOW the unigram entropy.\n")

T, D, HEADS = 8, 64, 4


class TinyCausalLM(nn.Module):
    def __init__(self):
        super().__init__()
        self.tok = nn.Embedding(V, D)
        self.pos = nn.Embedding(T, D)
        self.attn = nn.MultiheadAttention(D, HEADS, batch_first=True)
        self.n1, self.n2 = nn.LayerNorm(D), nn.LayerNorm(D)
        # The final norm before the tied unembedding is not decoration: without
        # it the residual stream's scale sets the logit scale, and the loss at
        # initialisation is whatever that happens to be rather than log|V|.
        self.nf = nn.LayerNorm(D)
        self.ff = nn.Sequential(nn.Linear(D, 4 * D), nn.GELU(), nn.Linear(4 * D, D))
        # nn.Embedding defaults to N(0,1), which is far too large for a TIED
        # unembedding: the logits inherit that scale and the loss at
        # initialisation is ~15 instead of log|V|. See ch:dl-initialization.
        nn.init.normal_(self.tok.weight, std=0.02)
        nn.init.normal_(self.pos.weight, std=0.02)

    def forward(self, x, causal=True):
        h = self.tok(x) + self.pos(torch.arange(x.shape[1]))
        mask = None
        if causal:
            # The causal mask is what makes this a language model rather than
            # a lookup: without it, position t can read token t.
            mask = torch.triu(torch.full((x.shape[1], x.shape[1]), float("-inf")), 1)
        a, _ = self.attn(self.n1(h), self.n1(h), self.n1(h),
                         attn_mask=mask, need_weights=False)
        h = h + a
        h = h + self.ff(self.n2(h))
        return self.nf(h) @ self.tok.weight.T   # weight tying, ch:tf-embeddings


def batches(bs=16):
    starts = torch.randint(0, len(data) - T - 1, (bs,))
    x = torch.stack([data[s:s + T] for s in starts])
    y = torch.stack([data[s + 1:s + T + 1] for s in starts])
    return x, y


def train(causal, steps=400, accum=2, lr=3e-3, warmup=40):
    torch.manual_seed(0)
    model = TinyCausalLM()
    opt = torch.optim.AdamW(model.parameters(), lr=lr)
    history = []
    for step in range(1, steps + 1):
        # Warmup then cosine, equation (eq:pretraining-schedule).
        if step < warmup:
            scale = step / warmup
        else:
            prog = (step - warmup) / (steps - warmup)
            scale = 0.5 * (1 + math.cos(math.pi * prog))
        for g in opt.param_groups:
            g["lr"] = lr * scale

        opt.zero_grad()
        total_loss = 0.0
        for _ in range(accum):                      # equation (eq:gradient-accumulation)
            x, y = batches()
            loss = nn.functional.cross_entropy(
                model(x, causal).reshape(-1, V), y.reshape(-1))
            (loss / accum).backward()               # the division matters
            total_loss += loss.item() / accum
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        history.append(total_loss)
    return model, history


model, hist = train(causal=True)
print(f"{'step':>6} {'loss':>9} {'perplexity':>12} {'vs unigram':>12}")
for s in (1, 50, 100, 200, 400):
    L = hist[s - 1]
    verdict = "learning context" if L < unigram_entropy else "frequencies only"
    print(f"{s:>6} {L:>9.4f} {math.exp(L):>12.2f} {verdict:>18}")

assert abs(hist[0] - init_loss) < 1.5, "step-1 loss should start near log|V|"
assert hist[-1] < unigram_entropy, "a working run must beat the unigram entropy"
print(f"\nfinal loss {hist[-1]:.4f} < unigram entropy {unigram_entropy:.4f} "
      f"-> the model is using context, not just frequencies")
```

The two assertions are the whole point of this listing. The first catches a bug
in the vocabulary or the label shift. The second catches a model that is not
using context at all.

**The first assertion proved its worth while this chapter was being written.**
The model above first used PyTorch's default `nn.Embedding` starting values,
drawn from $\mathcal{N}(0,1)$ (a normal distribution with spread 1). With a
*tied* unembedding ({{ch:tf-embeddings}}), the same matrix is used to turn the
final hidden state back into token scores. So that large scale flows straight
into the logits. A LayerNorm'd hidden vector of width $d$, multiplied by rows
with variance 1, gives logits with a standard deviation of
$\approx\sqrt{d}$. The result was a cross-entropy of about 15, rather than
$\log|V| = 2.83$. Nothing else was wrong. The model trained perfectly well and
reached a low loss.

That is the failure to remember: **the run looked healthy in every way except
the one number you can check in advance.** Tied embeddings need small starting
values, usually $\sigma = 0.02$. {{eq:init-loss}} is what tells you whether
yours are right. Next, a demonstration that the second assertion really catches
problems:

```python {tier=A name=broken-run-diagnosis}
"""A run with no causal structure available plateaus at the unigram entropy."""
import math
from collections import Counter

import torch
import torch.nn as nn

torch.manual_seed(0)

# Same corpus and model as the previous listing, deliberately kept independent.
SUBJ = ["the doctor", "the engineer", "the chef", "the pilot"]
VERB = {"the doctor": "examined", "the engineer": "debugged",
        "the chef": "seasoned", "the pilot": "landed"}
OBJ = {"examined": "the patient", "debugged": "the service",
       "seasoned": "the dish", "landed": "the aircraft"}
TEXT = " . ".join(f"{s} {VERB[s]} {OBJ[VERB[s]]}" for s in SUBJ * 60).split()

vocab = sorted(set(TEXT))
idx = {w: i for i, w in enumerate(vocab)}
V = len(vocab)
data = torch.tensor([idx[w] for w in TEXT])
counts = Counter(TEXT)
total = sum(counts.values())
unigram_entropy = -sum((c / total) * math.log(c / total) for c in counts.values())
T, D = 8, 64


class M(nn.Module):
    def __init__(self):
        super().__init__()
        self.tok = nn.Embedding(V, D)
        self.pos = nn.Embedding(T, D)
        self.attn = nn.MultiheadAttention(D, 4, batch_first=True)
        self.n1, self.n2 = nn.LayerNorm(D), nn.LayerNorm(D)
        self.nf = nn.LayerNorm(D)
        self.ff = nn.Sequential(nn.Linear(D, 4 * D), nn.GELU(), nn.Linear(4 * D, D))
        nn.init.normal_(self.tok.weight, std=0.02)
        nn.init.normal_(self.pos.weight, std=0.02)

    def forward(self, x, shuffle_labels=False):
        h = self.tok(x) + self.pos(torch.arange(x.shape[1]))
        mask = torch.triu(torch.full((x.shape[1], x.shape[1]), float("-inf")), 1)
        a, _ = self.attn(self.n1(h), self.n1(h), self.n1(h),
                         attn_mask=mask, need_weights=False)
        h = h + a
        h = h + self.ff(self.n2(h))
        return self.nf(h) @ self.tok.weight.T


def run(scramble, steps=400):
    torch.manual_seed(0)
    m = M()
    opt = torch.optim.AdamW(m.parameters(), lr=3e-3)
    last = None
    for _ in range(steps):
        starts = torch.randint(0, len(data) - T - 1, (16,))
        x = torch.stack([data[s:s + T] for s in starts])
        y = torch.stack([data[s + 1:s + T + 1] for s in starts])
        if scramble:
            # Break the link between context and target: the model can still
            # learn the marginal token distribution and nothing more.
            y = y[torch.randperm(len(y))]
        loss = nn.functional.cross_entropy(m(x).reshape(-1, V), y.reshape(-1))
        opt.zero_grad()
        loss.backward()
        opt.step()
        last = loss.item()
    return last


healthy = run(scramble=False)
broken = run(scramble=True)

def verdict(loss):
    """Report the GAP to H(X), not a binary — a broken run lands ON it, and
    may sit a hair either side because the batch marginal is not exactly the
    corpus marginal. What identifies it is the distance, not the sign."""
    gap = unigram_entropy - loss
    if gap > 0.5:
        return f"{gap:+.4f} below H(X) — using context"
    if abs(gap) <= 0.5:
        return f"{gap:+.4f} from H(X) — AT the unigram floor"
    return f"{gap:+.4f} — worse than frequencies alone"


print(f"unigram entropy H(X)          : {unigram_entropy:.4f}")
print(f"healthy run, final loss       : {healthy:.4f}   {verdict(healthy)}")
print(f"scrambled labels, final loss  : {broken:.4f}   {verdict(broken)}")

assert unigram_entropy - healthy > 0.5, "healthy run must clear H(X) decisively"
assert abs(unigram_entropy - broken) <= 0.5, "scrambled run must sit at H(X)"
print("""
The broken run does not crash, does not spike, and produces a loss curve that
falls convincingly — it simply stops at the unigram entropy, because token
frequencies are all the signal left. Watching the loss GO DOWN tells you
nothing. Watching where it stops tells you everything.""")
```

And here is the packing arithmetic from {{eq:padding-waste}}. It is the largest
single efficiency decision in a run:

```python {tier=A name=packing-efficiency}
"""Padding versus packing on a realistic document-length distribution."""
import numpy as np

rng = np.random.default_rng(0)
CONTEXT = 2048
N_DOCS = 20_000

# Document lengths in a web corpus are heavy-tailed: mostly short, a long tail.
lengths = np.clip(rng.lognormal(mean=5.8, sigma=1.4, size=N_DOCS).astype(int), 8, 60_000)

useful = int(lengths.sum())
print(f"{N_DOCS:,} documents, {useful:,} useful tokens")
print(f"length percentiles: p50={np.percentile(lengths, 50):,.0f}  "
      f"p90={np.percentile(lengths, 90):,.0f}  "
      f"p99={np.percentile(lengths, 99):,.0f}  max={lengths.max():,}\n")

# --- one document per row, padded to the context length ---------------------
truncated = np.minimum(lengths, CONTEXT)
padded_rows = N_DOCS
padded_processed = padded_rows * CONTEXT
padded_useful = int(truncated.sum())

# --- packed: concatenate, then slice fixed windows --------------------------
packed_rows = int(np.ceil(useful / CONTEXT))
packed_processed = packed_rows * CONTEXT

print(f"{'strategy':<12} {'rows':>9} {'tokens processed':>18} "
      f"{'useful':>12} {'efficiency':>12}")
for name, rows, processed, use in [
        ("padding", padded_rows, padded_processed, padded_useful),
        ("packing", packed_rows, packed_processed, useful)]:
    print(f"{name:<12} {rows:>9,} {processed:>18,} {use:>12,} "
          f"{use / processed:>11.1%}")

print(f"\nrows saved: {(1 - packed_rows / padded_rows):.1%}")
print(f"tokens lost to truncation under padding: "
      f"{useful - padded_useful:,} ({(useful - padded_useful) / useful:.1%})")

# Attention is quadratic in the row length (ch:tf-complexity), and padded rows
# are full-length regardless of content, so the waste compounds.
attn_padded = padded_rows * CONTEXT ** 2
attn_packed = packed_rows * CONTEXT ** 2
print(f"\nattention work, padding : {attn_padded:.3e}")
print(f"attention work, packing : {attn_packed:.3e}")
print(f"ratio                   : {attn_padded / attn_packed:.1f}x")
print("\nPacking is not a micro-optimisation. On this distribution it is a "
      "multiple of the entire training cost, and it also recovers the tokens "
      "that truncation would have discarded.")
```

## 9. Practical Example

A team has a budget of 30 days on 256 accelerators. They must decide the model
size and the number of training tokens. The instinct is to pick the largest
model that fits in memory. That is the wrong thing to optimise, and the
arithmetic shows it in about twenty lines.

```python {tier=A name=run-planning}
"""Planning a pretraining run: budget, size, duration, and the failure budget."""

DEVICES = 256
DEVICE_FLOPS = 1e15
MFU = 0.45
DAYS = 30
MTBF_HOURS = 20.0          # mean time between failures across the whole fleet
RESTART_MINUTES = 25.0     # detect, reschedule, reload, replay

budget = DEVICES * DEVICE_FLOPS * MFU * DAYS * 86_400
print(f"compute budget: {budget:.3e} FLOPs over {DAYS} days on {DEVICES} devices\n")

# Equation (eq:chinchilla-ratio): C = 6ND with D/N = 20 gives N = sqrt(C/120).
n_opt = (budget / (6 * 20)) ** 0.5
d_opt = 20 * n_opt
print(f"Chinchilla-optimal : N = {n_opt / 1e9:.2f}B params, "
      f"D = {d_opt / 1e9:.0f}B tokens")

print(f"\n{'model':>8} {'tokens':>10} {'D/N':>6} {'train days':>11} "
      f"{'infer TFLOPs/1k tok':>21}")
for n in (1e9, 3e9, 7e9, 13e9, 30e9):
    d = budget / (6 * n)
    days = budget / (DEVICES * DEVICE_FLOPS * MFU) / 86_400
    infer = 2 * n * 1000 / 1e12          # 2N per token, ch:tf-complexity
    print(f"{n / 1e9:>7.0f}B {d / 1e9:>9.0f}B {d / n:>6.1f} {days:>11.1f} "
          f"{infer:>21.2f}")

print("""
Every row spends the same compute — that is what a fixed budget means. The
choice is where to spend it, and the last column is why the answer is usually
smaller than Chinchilla says: inference cost scales with N alone and is paid on
every request forever, while training compute is paid once.""")

# The failure budget: how often to checkpoint.
run_hours = DAYS * 24
expected_failures = run_hours / MTBF_HOURS
print(f"\nexpected interruptions over {run_hours:.0f} h at {MTBF_HOURS} h MTBF: "
      f"{expected_failures:.1f}")

print(f"\n{'checkpoint every':>18} {'lost work/failure':>19} "
      f"{'total lost':>12} {'ckpt overhead':>15} {'total':>9}")
CKPT_WRITE_MIN = 4.0
best = None
for interval_min in (15, 30, 60, 120, 240, 480):
    # On average a failure loses half the interval, plus the restart cost.
    lost_per = interval_min / 2 + RESTART_MINUTES
    total_lost = expected_failures * lost_per / 60
    overhead = (run_hours * 60 / interval_min) * CKPT_WRITE_MIN / 60
    total = total_lost + overhead
    if best is None or total < best[1]:
        best = (interval_min, total)
    print(f"{interval_min:>15} min {lost_per:>16.0f} min {total_lost:>10.1f} h "
          f"{overhead:>13.1f} h {total:>7.1f} h")

print(f"\noptimal checkpoint interval: every {best[0]} minutes "
      f"({best[1]:.1f} h lost in total, {best[1] / run_hours:.1%} of the run)")
print("Checkpoint cadence is a tradeoff between work lost to failures and time "
      "spent writing. It is chosen against the measured MTBF, not by habit.")
```

**The last table is the calculation teams skip.** Saving a checkpoint every four
hours just because it sounds reasonable can cost more of the run than the
failures do. The best interval can be computed from two numbers the cluster
already reports: how often things fail, and how long a save takes.

> PRODUCTION TIP: Measure your fleet's MTBF before the run, rather than finding
> it out during the run. With 256 devices, a failure rate that is tiny for one
> device is not tiny for the whole fleet. A checkpoint interval worked out from
> the wrong MTBF will be wrong in the expensive direction.

## 10. Production Considerations

**The token budget is a commitment.** {{eq:pretraining-schedule}}'s cosine
depends on $s_{\text{total}}$. So if you extend a run partway through, the
schedule has the wrong shape. The final model ends up worse than one planned for
the longer budget. Decide the budget before step one.

**Log the sampler position with every checkpoint.** It makes restarts correct.
It is also the only way to link a loss spike to the data that caused it.

**Monitor the gradient norm, not only the loss.** The *gradient norm* is the
overall size of the gradient. It moves before the loss does, so a rising norm is
the earliest warning that training is becoming unstable. Log it, together with
the learning rate, MFU and tokens per second.

**Hold out a validation set from the same kind of data, and never train on it.**
A run over trillions of tokens sees each token only once (a *single epoch*). So
overfitting in the classic sense is not the worry. Instead, the validation set
catches *pipeline* faults: a data shard that changed format, or a mismatched
tokenizer version. These show up as a gap between training loss and validation
loss that has nothing to do with how well the model generalises.

**Budget for restarts on purpose.** The `run-planning` listing turns MTBF into a
checkpoint interval. Do that arithmetic while planning, not after the first
outage.

**Determinism is worth what it costs.** {{ch:mle-reproducibility}}'s habits are
harder at this scale and more valuable. Without bit-exact resumption, you cannot
tell a real drop in quality from a side effect of a restart.

## 11. Common Mistakes

**Beginners:**

*Not checking the starting loss against $\log|V|$.* {{eq:init-loss}} costs
nothing and catches a whole family of setup bugs in the first ten seconds.

*Padding instead of packing.* The `packing-efficiency` listing puts a number on
it. The waste is a multiple of the training cost.

*Forgetting to divide in gradient accumulation.* {{eq:gradient-accumulation}}
needs the $1/A$. Without it, the effective learning rate changes by a factor of
$A$, in a way Adam does not fully absorb.

**Experienced practitioners:**

*Leaving the sampler position out of checkpoints.* Nothing warns you. And it
creates exactly the repeated exposure that {{cite:lee2022dedup}} shows is
harmful.

*Comparing perplexity across tokenizers.* Different tokenizers turn the same
text into different numbers of tokens, so per-token loss is not comparable.
Compare *bits-per-byte* instead. It measures loss per byte of raw text, which
removes the tokenizer from the comparison.

*Extending a run past its planned budget.* The schedule is shaped for
$s_{\text{total}}$. Changing it mid-run throws away part of the benefit of the
decay.

*Treating a loss spike as automatically fatal.* Spikes are normal. What matters
is whether the run recovers. You also need to work out which of the three causes
in {{sec:7-internal-mechanics}} applies, and that needs the sampler position you
did or did not log.

*Chasing MFU as the goal.* MFU is a health check, not a target. A setup with
higher MFU but slower learning per token is worse.

## 12. Failure Modes

**Divergence.** The loss rises and does not come back down. Usual causes: a
learning rate that is too high, no warmup, or numbers overflowing in low
precision. *Detection:* the gradient norm rises before the loss does.
*Response:* restart from the last good checkpoint with a lower peak learning
rate.

**Plateau at the unigram entropy.** The model learns frequencies but no context.
*Symptom:* a convincing-looking loss curve that stops at $H(X)$. *Cause:* a
broken attention mask, a broken positional encoding or misaligned labels.
*Detection:* {{eq:unigram-entropy}}. This is exactly what
`broken-run-diagnosis` shows, and it is why you should know the number in
advance.

**Silent data repetition after a restart.** The sampler resets and the model
re-reads tokens it has seen. *Symptom:* none, until someone measures
memorisation. *Detection:* log the sampler position and assert it is correct on
resume.

**Loss spikes from a bad shard.** *Detection:* match the step of the spike with
the sampler position. *Response:* skip that range of data and restart.

**Silent throughput collapse.** One slow device or a weak network link cuts the
speed of the whole fleet. In *synchronous* training, every device waits for the
slowest one at each step. *Symptom:* MFU falls with no code change.
*Detection:* look at the spread of per-device step times, not the average.

**Validation and training loss drifting apart because of a pipeline fault.**
This is not overfitting. It is a format change or tokenizer mismatch in one of
the two paths. *Detection:* the held-out set from
{{sec:10-production-considerations}}.

## 13. Alternatives

{#tbl:pretraining-objectives-ix caption="Pretraining objectives for a general model, by supervision density and what the resulting model can do. Only the first is used for models intended to generate, and the reason is the last column rather than the second."}

| Objective | Supervision | Generates | Bidirectional | Status |
|---|---|---|---|---|
| Causal LM | 100% | yes | no | the default |
| Masked LM | ~15% | no | yes | encoders only ({{ch:nlp-bert}}) |
| Prefix LM | ~50% | yes | partial | occasional |
| Span corruption (T5) | ~15% | yes | encoder side | encoder–decoder |
| Replaced-token detection | 100% | no | yes | minority ({{cite:clark2020electra}}) |

"Supervision" is the share of positions that give a training signal.
"Bidirectional" means the model can look both left and right in the text.

**Which ones compute the same thing.** All five learn properties of the same
distribution of text. They differ in what each prediction is allowed to see,
and in how much of each sequence produces a gradient. Causal LM's advantage is
not that it models language better. It is that its training task and its
deployment task are identical, so nothing has to be bolted on afterwards.

**Curriculum ordering** is a real alternative, but along a different axis. It is
not a different objective. You train on easy or high-quality data first, or you
give certain fields more weight late in the run. The public evidence for
curricula at pretraining scale is weaker than the idea's appeal.
{{cite:gunasekar2023}} is the strongest case that *which* data you choose
matters more than the *order* you show it in.

## 14. Evaluation

**Is the run healthy?** Do four checks in the first ten minutes:

1. **Starting loss $\approx \log|V|$** {{eq:init-loss}}.
2. **The loss falls below the unigram entropy** {{eq:unigram-entropy}}. This is
   the context check.
3. **The gradient norm is stable**, not creeping upward.
4. **MFU is in the 40–55% band** ({{ch:tf-complexity}}). Far below means a speed
   problem. Far above usually means you counted the FLOPs wrong.

**Is the model any good?** During the run, the main signal is the validation
loss on held-out data of the same kind. That is a *loss*, not a measure of
ability. Testing on real tasks belongs after pretraining, and it is the subject
of {{part:25}}. Running ability benchmarks in the middle of the run mostly
measures noise.

**Is it reproducible?** Resume from a checkpoint and confirm that the next
step's loss matches the original run bit for bit. This is the single most
valuable test in the chapter. Almost nobody writes it, because it only pays off
during an incident, and by then it is too late to add.

## 15. Advanced Concepts

**Document-boundary masking.** {{maturity:ESTABLISHED}} This stops attention
from crossing the seam between packed documents. Whether it is worth the extra
complexity is truly disputed. The model can learn that a boundary token means
"start fresh", and several strong models were trained without the mask.

**Curriculum and data mixing schedules.** {{maturity:EMERGING}} You give
high-quality or specialist data more weight late in the run. Many people believe
it helps, but there is less public evidence than its popularity suggests.

**Continued pretraining and re-warming.** {{maturity:ESTABLISHED}} To extend a
finished run on new data, you must warm up the learning rate again. Doing it
carelessly causes a loss spike and some forgetting of earlier knowledge.

**Mixed precision and loss scaling.** {{maturity:MATURE}} The bf16 number format
has a wide enough range of exponents to avoid the *loss-scaling* tricks that
fp16 needs. That is why bf16 became the default at this scale. {{part:15}}
covers precision properly.

**Muon, Shampoo, and second-order optimisers.** {{maturity:EMERGING}} These
optimisers promise faster learning per token than Adam. Results at the largest
scales are reported mostly by the labs that propose them. That is exactly the
evidence problem {{ch:fm-what-they-are}} warned about.

## 16. Connection to Previous Chapters

**Backwards.** {{ch:tf-architectures}} is the model being trained.
{{ch:tf-masking-kv}}'s causal mask is what lets you compute
{{eq:autoregressive-factorisation}} in one pass. {{ch:tf-complexity}}'s $6ND$
and memory terms are the whole basis of {{sec:9-practical-example}}.
{{ch:nlp-bert}}'s count of training signal is {{eq:supervision-ratio}}.
{{ch:dl-optimizers}} supplies Adam, whose $8N$ state takes up most of the
checkpoint. {{ch:dl-lr-schedules}} supplies {{eq:pretraining-schedule}} and the
reason warmup is required. {{ch:mle-reproducibility}} supplies determinism, which
becomes bit-exact resumption.

**Forwards.** {{ch:fm-datasets}} is what goes into the sampler on the left of
{{fig:pretraining-loop}}. {{ch:fm-scaling-laws}} derives the budget that
{{sec:9-practical-example}} assumes. {{ch:fm-instruction-tuning}} is the next
stage. {{ch:llm-anatomy}} follows one prompt through the finished model.
{{part:23}} builds the distributed systems that this chapter's arithmetic takes
for granted.

## 17. Exercises

**Beginner**

1. Compute the starting loss for $|V| = 32{,}000$. Say what a starting loss of
   4.2 would tell you.
2. A model reports a perplexity of 12. What does that mean in practice?
3. Why must a checkpoint include the optimiser state? How big is it compared
   with the weights?

**Intermediate**

4. Use {{eq:token-batch}} to find the number of accumulation steps needed for a
   4M-token batch at $T=4096$, on 128 devices that hold 4 sequences each.
5. Compute the packing efficiency for 1,000 documents with a mean length of 400
   at $T=2048$, first with padding and then with packing.
6. A run's loss stops at 6.5, with $|V|=50{,}000$ and a unigram entropy of 6.4.
   Diagnose it.

**Advanced**

7. Using {{eq:pretraining-schedule}}, derive why extending
   $s_{\text{total}}$ in the middle of a run makes the final model worse.
8. Argue for or against document-boundary masking. Design the experiment that
   would settle it.
9. {{eq:supervision-ratio}} gives 6.7x in favour of causal LM. Yet
   {{cite:clark2020electra}} won back that factor for the masked family, and
   encoders still lost. What does that prove about the three reasons in
   {{sec:6-mathematical-foundation}}?

**Implementation**

10. Extend `pretraining-loop` with bit-exact checkpoint resumption: weights,
    optimiser, schedule position, RNG and sampler position. Write a test that
    asserts the loss after resuming equals the loss of the uninterrupted run.
11. Implement packing with document-boundary masking. Measure the difference in
    quality against unmasked packing on the toy corpus.
12. Add a deliberately bad shard (a block of repeated tokens) and show the loss
    spike. Then write detection code that reports which sampler range caused it.
13. Implement bits-per-byte. Show that two tokenizers that give different
    perplexities on the same text give the same bits-per-byte.

**Reasoning**

14. Explain why the unigram-entropy check catches bugs that a falling loss curve
    hides. Name two other places in this book where "it improved" is not enough
    evidence on its own.
15. A colleague suggests running ability benchmarks every 1,000 steps to track
    progress. Give the case for and the case against.

## 18. Interview Questions

**Beginner**

1. What is the pretraining objective for a modern LLM?
2. What is perplexity, and when can you compare it between models?
3. Why do we need warmup?

**Intermediate**

4. Why did causal language modelling beat masked language modelling for
   pretraining? Give more than one reason.
5. What is sequence packing, and why does it matter?
6. What goes into a checkpoint?

**Senior**

7. Plan a pretraining run, given a fixed cluster and 30 days. What do you decide
   first?
8. A run's loss spiked at step 40,000. Walk through how you would diagnose it.
9. How do you choose how often to save checkpoints?

**Systems**

10. Design the data pipeline for a trillion-token run. Cover sharding, sampling,
    resumability and validation.
11. How do you detect a single slow device in a 512-device synchronous run? Why
    does it matter more than its share of the fleet would suggest?

## 19. Research Questions

**How much does data order matter at scale?** Curriculum learning sounds
sensible, but the evidence at pretraining scale is thin. Keep the corpus fixed
and change only the order: random, rising quality, or grouped by field. Measure
the final loss and real-task ability. The experiment is expensive, but the result
would settle a widely held belief.

**Is document-boundary masking worth it?** Strong models exist on both sides.
Measure at equal compute. Report whether the difference is bigger than the
normal variation between repeated runs. That comparison is almost never made.

**What actually causes loss spikes?** The three causes in
{{sec:7-internal-mechanics}} are folklore, pieced together from incident
reports. A careful study would match spikes against data content, precision and
curvature. It would be truly useful, and it needs only logging that runs already
have.

**Can the unigram-entropy check be generalised?** It cleanly separates "no
context" from "some context". Is there a similar threshold that separates "short
context" from "long-range context"? For example, a bigram or $n$-gram entropy
floor where a model that fails to use long-range structure would get stuck?

## 20. Chapter Summary

Pretraining makes the negative log likelihood of the next token small
{{eq:clm-loss}}, using an autoregressive factorisation
{{eq:autoregressive-factorisation}}. The causal mask lets the model make all $T$
predictions in a single pass.

Causal modelling beat masked modelling for three reasons, and only the first is
a number. First, it trains on every position rather than 15%
{{eq:supervision-ratio}}. Second, its training objective is the same as the job
it is deployed for. Third, and decisively, its text interface is general enough
that every task becomes a case of the same objective.
{{cite:clark2020electra}} removed the first two disadvantages from the masked
family, and the outcome did not change. That natural experiment points to the
third reason as the real cause.

**Two numbers diagnose any language-model training run in its first minutes.**
The loss must start near $\log|V|$ {{eq:init-loss}}. And it must fall *below*
the unigram entropy {{eq:unigram-entropy}}. The second one matters most. A model
with a broken mask, broken positions or shuffled labels still shows a
convincingly falling loss curve. It just stops at $H(X)$, because token
frequencies are the only signal it can use. `broken-run-diagnosis` shows exactly
this. Watching the loss go down tells you nothing. Watching where it stops tells
you everything.

The rest is logistics, and none of it is optional. **Packing** rather than
padding saves a multiple of the training cost on a realistic spread of document
lengths {{eq:padding-waste}}. **Gradient accumulation**
{{eq:gradient-accumulation}} gives you a large token batch from small device
memory, and forgetting the $1/A$ division is a classic silent bug. **The
schedule** {{eq:pretraining-schedule}} needs warmup and needs the total step
count in advance. That makes the token budget a commitment, not a target.

**A checkpoint must contain the sampler position.** Weights, optimiser state,
schedule step and RNG are the obvious parts. The data position is the one that
gets forgotten, and nothing warns you when it is missing. A restart re-reads
seen tokens and creates exactly the repeated exposure {{cite:lee2022dedup}}
shows is harmful. And how often to checkpoint can be computed from the fleet's
MTBF, rather than chosen by habit. `run-planning` shows how.

## 21. Further Reading

{{cite:brown2020}}'s §2 is the clearest published description of a large
pretraining setup. In a few pages it covers model sizes, batch schedules and the
data mix. Read it for the table of configurations. It shows how batch size and
learning rate were scaled together across two orders of magnitude (a factor of
100) of model size.

{{cite:touvron2023llama}}'s §2 and §3 are the most useful short account of a
modern run. They are unusually specific about the data sources and training
setup. Read them next to {{cite:brown2020}}, and notice what became standard in
the three years between the two papers.

{{cite:hoffmann2022chinchilla}} belongs to {{ch:fm-scaling-laws}}, but its §3
shows how to turn a compute budget into a run plan. That is this chapter's
{{sec:9-practical-example}}.

{{cite:gao2020pile}} is the next chapter's subject. It is worth having open while
you read this one. The sampler in {{fig:pretraining-loop}} is drawing from
something, and this paper is the best-documented example of what that something
contains.

**Where to go next:** {{ch:fm-datasets}} is the left-hand side of
{{fig:pretraining-loop}}. It covers where the tokens come from, and what has to
happen to them before they are worth training on.
