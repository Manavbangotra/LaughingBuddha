---
id: fm-what-they-are
number: 79
part: IX
tier: full
status: draft
requires: [nlp-bert, nlp-contextual, tf-architectures, nlp-similarity,
           ml-what-it-is, mle-registry]
provides: [foundation-model, pretrain-adapt-paradigm, homogenisation,
           in-context-learning, base-model, alignment-pipeline, capability-overhang,
           model-provenance, proxy-objective]
citations: [bommasani2021, brown2020, ouyang2022, touvron2023llama,
            devlin2019bert, howard2018, radford2019, hoffmann2022chinchilla]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Say what makes a *foundation model* different from just a large pretrained
   model. Say whether that difference is technical or economic (about money and
   who pays).
2. Explain the *pretrain-then-adapt* approach: train one general model first,
   then adjust it for a job. Say which stage each of the next eight chapters
   covers.
3. Explain *in-context learning* (a model getting better at a task from
   examples in its prompt) as a side effect of how the model was trained, not
   as a feature someone designed.
4. State the *homogenisation* argument precisely. Give a concrete way a flaw
   spreads from a base model to everything built on top of it.
5. Explain why every stage after pretraining exists. Each one fixes a specific
   gap in the training goal of the stage before it.
6. Judge a claim about a foundation model by the kind of evidence behind it. Say
   what a lab reporting on its own model can and cannot prove.
7. Decide whether to use, adapt or train a model, based on what each option
   costs.

## 2. Why This Matters

**This part is where the models you actually use come from.** Everything from
{{part:10}} onward assumes a model made by the pipeline this chapter introduces.
That includes prompting, tool use, RAG (retrieval-augmented generation, where
the model looks things up) and agents. Once you understand the pipeline, those
later behaviours become predictable instead of surprising.

**The single most useful idea in this part is that every alignment stage is a
patch.** Pretraining trains the model to predict the next token (a word or part
of a word) in web text. Nobody actually wants that. It is just the thing that
can be trained at huge scale. Instruction tuning exists because such a model does
not see a request as a request. RLHF exists because "be helpful and harmless"
cannot be written down as a loss, the formula training tries to make small. Each
stage fixes something the previous training goal left out. When a model
misbehaves, you debug it by working out which patch produced which behaviour.

**The evidence here is weaker than anywhere else in this book, and that is
itself the lesson.** Several of this part's main sources were never
peer-reviewed (checked by other experts before publication). The most important
numbers are unpublished: what is in the training data, and what recipes the
leading labs use. This chapter builds the habit the rest of the part relies on:
**say what kind of evidence a claim rests on, in the sentence that makes the
claim.**

**And money decides more of the design than abilities do.** Almost nobody trains
a foundation model. The real decision is whether to use one, adapt one or distil
one (make a smaller copy). {{sec:9-practical-example}} does that arithmetic.

## 3. Prerequisites

You will lean on these earlier chapters:

- {{ch:nlp-bert}} for pretraining and fine-tuning as separate stages. It also
  taught the lesson that you must give competing methods equal budgets before
  comparing them. This part needs that lesson again and again.
- {{ch:nlp-contextual}} for transfer learning (reusing a model trained on one
  task for another) and {{cite:howard2018}}'s recipe.
- {{ch:tf-architectures}} for the decoder-only stack that these models are
  built from.
- {{ch:nlp-similarity}} for contrastive training (learning by comparing pairs),
  which comes back here as preference learning.
- {{ch:ml-what-it-is}} for the difference between an *objective* (what you
  train for) and a *goal* (what you actually want).
- {{ch:mle-registry}} for versioning saved models and files. Here it becomes
  *model provenance*: knowing where a model came from.

## 4. Intuitive Explanation

Until about 2018, building a language (NLP) system meant one thing. You
collected labelled data for your task and trained a model on it. A sentiment
classifier saw sentiment labels, such as "positive" or "negative". A translation
system saw pairs of translated sentences. The model was built for the job.

The foundation-model approach turns this upside down. First you train one very
large model on a huge amount of unlabelled text. Its training goal has nothing
to do with any particular task: just predict the next token. Then you *adapt*
it. The adaptation might be fine-tuning (more training on a smaller set of
examples). Or it might be nothing more than describing the task in the prompt.

**The strange part is that the second approach does better on tasks than the
first, even on tasks the model was never trained for.** That needs explaining.
The explanation is the one Part VIII gave for learning representations.
Predicting the next token well requires knowing a great deal about the world.
The next token often depends on grammar, on facts, on arithmetic, or on what the
writer is trying to do. The training goal is a *proxy*, a stand-in for what you
really want. But the proxy is demanding enough that meeting it produces general
ability. In plain words: to finish other people's sentences really well, you
have to understand what they are talking about.

> NOTE: This is the autoencoder argument from {{ch:dl-autoencoders}} and the
> ELMo argument from {{ch:nlp-contextual}}, at a different scale. You set up a
> task that can only be solved with a good internal model of the data, and then
> you use that internal model. It is the same trick three times. The third time,
> it produced something different in kind, not just in size.

**Then the trouble starts.** A model trained to continue text is a *text
continuer*. Ask it a question, and a likely continuation is another question,
because in web text questions tend to appear in groups. Think of a page of quiz
questions. The model has the knowledge but not the behaviour you want.

So the pipeline grew extra stages. **Instruction tuning** teaches the model that
a request should be answered. **Alignment** teaches it which answers people
prefer. **Distillation** makes the result cheap enough to run for many users.
Each stage exists because the stage before it trained for something that was not
quite the goal.

**The mental model to carry:** a foundation model is a general ability, produced
by a proxy training goal. It is wrapped in layers of correction that turn that
ability into useful behaviour. Here is where that picture breaks down: the
layers are thin. The corrections are much smaller than pretraining. They are
applied to a model whose knowledge they cannot change much. A lot of what looks
like a reasoning failure is really the base model showing through a thin patch.
In plain words: it is like a fresh coat of paint on an old wall. The paint
changes how it looks, not what the wall is made of.

## 5. Formal Explanation

### 5.1 The definition, and what it commits to

{{cite:bommasani2021}} defines a foundation model as one "trained on broad data
at scale" and "adaptable to a wide range of downstream tasks". (A *downstream
task* is any job you use the model for later.) The definition has three clauses,
and each one matters:

- **Broad data.** Not data for one task, and not data from one field. The
  training text is not chosen for what the model will do later.
- **At scale.** No number is given on purpose, and the definition is weaker
  because of that.
- **Adaptable.** One model serves many tasks. Adapting it is cheap compared with
  training it.

> IMPORTANT: The term was coined by an institute that also builds such models.
> It appeared in a report with 128 authors and no peer review. That does not
> make it wrong. The category is real and the word is useful. But a technical
> term introduced by people with an interest in it deserves the same checking as
> any other claim. And the definition is *not* a technical threshold. There is
> no parameter count, no corpus size and no ability test that decides whether a
> model counts.

Now compare the two approaches in maths. Task-specific training solves

$$
\theta^*_{\text{task}} = \argmin_{\theta}\ \E_{(x,y)\sim\Data_{\text{task}}}
 \big[\Loss_{\text{task}}(f_\theta(x), y)\big]
$$ (eq:task-specific-training)

for each task separately. That needs $\Data_{\text{task}}$, a labelled dataset
for that task, to exist. In plain words: find the weights that make the fewest
mistakes on this task's examples. The foundation-model approach instead solves
one general problem,

$$
\theta^*_{\text{base}} = \argmin_{\theta}\ \E_{x\sim\Data_{\text{broad}}}
 \big[\Loss_{\text{proxy}}(f_\theta, x)\big]
$$ (eq:foundation-pretraining)

and then gets task behaviour through a cheap adaptation step $A$:

$$
f_{\text{task}} = A\big(f_{\theta^*_{\text{base}}},\ c_{\text{task}}\big),
\qquad \text{cost}(A) \ll \text{cost}(\theta^*_{\text{base}})
$$ (eq:adaptation)

In plain words: train once on everything with a stand-in goal, then cheaply
bend the result towards each task. The "≪" sign means "much smaller than".

**The economics are the paradigm.** {{eq:foundation-pretraining}} is paid for
once, by someone with a data centre. {{eq:adaptation}} is paid for by everyone
else. When $c_{\text{task}}$ is just a prompt, adapting costs *zero training
runs*. That is what changed who can build things with AI.

### 5.2 The adaptation ladder

Here are the ways to adapt a model, ordered from cheapest to most expensive:

{#tbl:adaptation-ladder caption="Ways to turn a base model into task behaviour, from cheapest to most expensive. The first three change no weights at all — which is the practical content of the foundation-model paradigm, and the reason most teams never train anything."}

| Adaptation | Weights changed | Data needed | Cost | Where treated |
|---|---|---|---|---|
| Zero-shot prompt | none | none | one inference | {{ch:llm-prompting}} |
| Few-shot prompt | none | a handful of examples | one inference | {{ch:llm-prompting}} |
| Retrieval augmentation | none | a corpus | inference + index | {{part:12}} |
| Parameter-efficient tuning | ~0.1–1% | hundreds to thousands | GPU-hours | {{part:14}} |
| Full fine-tuning | all | thousands+ | GPU-days | {{part:14}} |
| Continued pretraining | all | billions of tokens | GPU-months | {{sec:15-advanced-concepts}} |
| Pretraining from scratch | all | trillions of tokens | $10^6$–$10^8$ | {{ch:fm-pretraining}} |

A few terms from the table. *Zero-shot* means you only describe the task.
*Few-shot* means you also show a few examples. *One inference* means one run of
the model on your input. *Parameter-efficient tuning* trains only a small extra
set of weights, around 0.1–1% of them. The last row's cost is in dollars:
between one million and one hundred million.

### 5.3 In-context learning

{{cite:brown2020}} made a central observation. For large enough models, putting
$k$ input–output examples in the prompt improves performance on the task. No
gradient update happens, meaning the weights are not trained at all. The model
computes:

$$
P\big(y \given x,\ (x_1,y_1),\dots,(x_k,y_k);\ \theta\big)
$$ (eq:in-context-learning)

In plain words: the chance of the answer y, given the question x, a list of
worked examples, and the fixed weights.

The model's weights are exactly the same before and after. **Whatever "learning"
means here, it happens inside one forward pass (one run through the network) and
is thrown away when the context is.** It is like a student who picks up the
pattern from three examples on a worksheet but forgets it once the worksheet is
gone.

How this works inside the model is not settled, and {{ch:llm-prompting}} covers
it properly. What *is* settled, and belongs here, is *why it exists*. With no
task-specific training stage, the only place left to put the task is the input.
In-context learning is not a feature somebody designed. It is what a general
next-token predictor does when you feed it a pattern. The field discovered it
rather than building it.

### 5.4 The pipeline, and why each stage exists

$$
\underbrace{\text{pretrain}}_{\text{capability}}
\ \to\ \underbrace{\text{instruction-tune}}_{\text{format}}
\ \to\ \underbrace{\text{align}}_{\text{preference}}
\ \to\ \underbrace{\text{distil}}_{\text{cost}}
$$ (eq:foundation-pipeline)

Each arrow is a fix for a gap in the training goal on its left:

| Stage | Corrects | Chapter |
|---|---|---|
| Pretraining | nothing — this is the proxy | {{ch:fm-pretraining}} |
| Instruction tuning | a text continuer does not answer requests | {{ch:fm-instruction-tuning}} |
| Alignment | "helpful and harmless" is not a loss function | {{ch:fm-rlhf}}, {{ch:fm-dpo}} |
| Distillation | the result is too expensive to serve | {{ch:fm-distillation}} |

**A base model is the output of stage one only.** It behaves very differently
from anything you have used through a chat app. Knowing that difference is what
makes the later chapters easy to follow.

### 5.5 Homogenisation

This is {{cite:bommasani2021}}'s argument that has held up best.
*Homogenisation* means many applications are built on the same base model. When
that happens:

$$
\text{defect}(\text{base}) \implies
 \text{defect}\big(A_1(\text{base})\big),\ \dots,\ \text{defect}\big(A_n(\text{base})\big)
$$ (eq:homogenisation)

This holds for any adaptation $A_i$ that does not specifically remove the
defect. In plain words: a flaw in the base becomes a flaw in everything built on
it. A bias, a wrong fact, a security weakness or a missing ability in the base
is inherited by everything above it. And since
$\text{cost}(A_i) \ll \text{cost}(\text{base})$, the adaptations are far too
small to fix anything deep.

**This is an argument about structure, not a guess about the future.** It is
the same reasoning as a shared library in software: if a thousand apps use one
library and the library has a bug, all thousand apps have the bug. The
consequence is the same too. The damage from one flaw reaches the whole
ecosystem above it. Systems failing *together* is the normal case, not the
exception.

## 6. Mathematical Foundation

### 6.1 Why the proxy objective produces general capability

The pretraining objective is
$\Loss = -\E[\log P(x_t \given x_{<t})]$. In words: on average, how surprised
the model is by each next token, given all the tokens before it. The best
possible solution is the true distribution of the data: the real chances of
each next token. You can split this cross-entropy (the measure of surprise)
into two parts:

$$
\E\big[-\log P_\theta(x_t\given x_{<t})\big]
 = \underbrace{H(X_t \given X_{<t})}_{\text{irreducible}}
 + \underbrace{\KL\big(P^* \,\|\, P_\theta\big)}_{\text{what training reduces}}
$$ (eq:pretraining-decomposition)

$\square$

The first term is the entropy of the text itself: the randomness that is
really there. No model can reduce it. If a sentence could honestly end in ten
different ways, no model can know which one. **All progress is in the second
term.** It measures the gap between the model's guesses and the true chances.
Pushing it to zero means matching the true distribution in *every* context in
the corpus.

That is the whole argument in one line. The corpus contains arithmetic, so
matching it requires arithmetic. It contains code, so it requires knowing code
syntax. It contains dialogue, so it requires modelling what people intend.
**Generality is not a side effect of scale. It is a requirement of the
objective, and scale is what makes meeting it possible.**

Here is the honest limit of this argument. It says the *best possible* model
has these abilities. It says nothing about how far along that path a given model
is. There is a gap between "would need to model arithmetic" and "does model
arithmetic". That gap is where most disappointment with these systems lives.

### 6.2 Why adaptation cannot fix what pretraining lacks

Say adaptation changes the parameters by an amount $\Delta\theta$, using
$n_A$ examples. Pretraining used $n_P$ tokens. For the adapted model to gain an
ability the base did not have, $\Delta\theta$ must carry the information for
that ability.

Here is a rough but important count. Fine-tuning on $n_A$ examples supplies at
most $O(n_A)$ label-bits of new information. (The big O means "roughly in
proportion to".) The base took in $O(n_P)$ token-bits. With
$n_P \approx 10^{12}$ and $n_A \approx 10^4$:

$$
\frac{n_A}{n_P} \approx 10^{-8}
$$ (eq:adaptation-information-ratio)

**Adaptation is eight orders of magnitude smaller than pretraining.** That is a
factor of one hundred million. So adaptation can pick out, emphasise and
reformat what the base already knows. It cannot install an ability the base
lacks. In plain words: a weekend course can change how a doctor talks to
patients, but it cannot replace medical school.

$\square$

This is the formal version of a rule people learn the hard way: **fine-tuning
teaches format and style reliably, and facts and skills poorly.** {{part:14}}
comes back to it with measurements. It is also the reason {{part:12}}'s
retrieval exists. Putting knowledge in the *context*, rather than in the
weights, avoids {{eq:adaptation-information-ratio}} completely.

### 6.3 Where the pipeline's compute goes

Here is the rough compute for a 7B model (7 billion parameters), in FLOPs
(floating-point operations, single multiplications or additions). It uses the
$6ND$ rule from {{ch:tf-complexity}}: about 6 operations per parameter per
training token.

$$
C_{\text{pretrain}} = 6ND = 6 \times 7\times10^9 \times 2\times10^{12}
 \approx 8.4\times10^{22}
$$

$$
C_{\text{instruct}} \approx 6 \times 7\times10^9 \times 5\times10^7
 \approx 2.1\times10^{18},
\qquad
\frac{C_{\text{instruct}}}{C_{\text{pretrain}}} \approx 2.5\times10^{-5}
$$ (eq:stage-compute-ratio)

**Instruction tuning is about one part in forty thousand of the pretraining
compute.** Yet it causes most of the difference between a base model and
something a person would call usable. In plain words: if pretraining were a
four-year degree, instruction tuning would be about one hour of it. That ratio
is the strongest single piece of evidence that these stages teach *behaviour*
rather than ability. It also fits with {{eq:adaptation-information-ratio}}.

## 7. Internal Mechanics

```mermaid {#fig:foundation-pipeline caption="The foundation-model pipeline. Pretraining is the only stage that builds capability, and it consumes essentially all of the compute; the stages to its right shape behaviour and cost. A base model is the output of stage one alone, and behaves very unlike a chat model."}
graph TD
  A["broad corpus<br/>10^12+ tokens"] --> B["PRETRAIN<br/>next-token prediction<br/>~100% of compute"]
  B --> C["base model<br/>capability, no behaviour"]
  C --> D["INSTRUCTION TUNE<br/>demonstrations<br/>~0.0025% of compute"]
  D --> E["instruct model<br/>answers requests"]
  E --> F["ALIGN<br/>preference data<br/>RLHF or DPO"]
  F --> G["aligned model<br/>preferred answers"]
  G --> H["DISTIL / QUANTISE<br/>optional"]
  H --> I["served model"]
  C -.->|"few-shot prompt<br/>no weights changed"| I
  style B fill:#fde,stroke:#c69
  style C fill:#dfe,stroke:#5a5
```

**The dotted path matters.** A base model with a few-shot prompt reaches the
serving stage with no training at all. That is {{cite:brown2020}}'s result. It is
the reason the approach changed who can build things.

**What a base model actually does.** Suppose you prompt a base model with "What
is the capital of France?". It may answer. It may continue with more questions.
Or it may produce the footer of a quiz web page. All of these are likely
continuations in web text. The model is not failing. It is doing exactly what it
was trained to do. Every chapter after this one is about closing the distance
between that and a system people can use.

**Where the saved models live.** Each stage produces a checkpoint (a saved
copy of the weights), and each must be versioned. *Provenance* is the practical
side of {{eq:homogenisation}}. To know whether a flaw affects you, you must know
which base you are on and which adaptations were applied. {{ch:mle-registry}}'s
rules apply. The complication is that the base is usually someone else's model,
and you cannot look at what went into it.

## 8. Implementation

The adaptation ladder is a cost decision before it is a technical one. The
arithmetic is short enough to do exactly.

```python {tier=A name=adaptation-cost-ladder}
"""What each rung of the adaptation ladder costs, in compute and dollars."""

N = 7e9                     # parameters
D_PRETRAIN = 2e12           # pretraining tokens
FLOPS_PER_TOKEN_TRAIN = 6 * N          # the 6ND rule, ch:tf-complexity
FLOPS_PER_TOKEN_INFER = 2 * N

GPU_FLOPS = 1e15            # a realistic sustained rate, not peak
GPU_COST_PER_HOUR = 2.50
MFU = 0.45                  # ch:tf-complexity: 40-55% is the achievable band


def hours(flops):
    return flops / (GPU_FLOPS * MFU) / 3600


def dollars(flops, n_gpus=1):
    return hours(flops) * GPU_COST_PER_HOUR * n_gpus


RUNGS = [
    ("zero-shot prompt",        0,        "none"),
    ("few-shot prompt",         0,        "none"),
    ("parameter-efficient tune", 6 * N * 1e7 * 0.01, "~1% of weights"),
    ("full fine-tune",          6 * N * 1e7,        "all weights"),
    ("continued pretraining",   6 * N * 5e10,       "all weights"),
    ("pretrain from scratch",   6 * N * D_PRETRAIN, "all weights"),
]

print(f"{'adaptation':<24} {'train FLOPs':>13} {'GPU-hours':>12} "
      f"{'cost (1 GPU)':>14} {'vs pretrain':>13}")
base = 6 * N * D_PRETRAIN
for name, flops, _ in RUNGS:
    if flops == 0:
        print(f"{name:<24} {'0':>13} {'0':>12} {'$0':>14} {'—':>13}")
        continue
    print(f"{name:<24} {flops:>13.2e} {hours(flops):>12,.1f} "
          f"${dollars(flops):>13,.0f} {flops / base:>12.1e}x")

print(f"\nPretraining on one GPU would take {hours(base) / 24 / 365:,.1f} years "
      f"— which is why it is done on thousands at once.")

# Equation (eq:stage-compute-ratio): instruction tuning against pretraining.
instruct = 6 * N * 5e7
print(f"instruction tuning / pretraining = {instruct / base:.1e}")
print("That fraction produces most of the difference between a base model and "
      "one a person would call usable — which is evidence it teaches behaviour, "
      "not capability.")

# The decision nobody does the arithmetic for: at what request volume does
# serving your own adapted model beat paying per token?
API_PER_1K_TOKENS = 0.002
SELF_HOST_GPU_HOUR = 2.50
TOKENS_PER_REQUEST = 800

throughput = GPU_FLOPS * MFU / FLOPS_PER_TOKEN_INFER      # tokens/second
self_host_per_token = SELF_HOST_GPU_HOUR / 3600 / throughput
api_per_token = API_PER_1K_TOKENS / 1000

print(f"\nself-hosted throughput: {throughput:,.0f} tokens/s")
print(f"self-hosted: ${self_host_per_token:.3e}/token   "
      f"API: ${api_per_token:.3e}/token")
if self_host_per_token < api_per_token:
    daily = 24 * 3600 * throughput / TOKENS_PER_REQUEST
    print(f"Self-hosting is cheaper per token, but only if the GPU is BUSY: "
          f"it must serve ~{daily:,.0f} requests/day to stay saturated.")
    print("An idle GPU costs full price. Utilisation, not unit cost, is the "
          "variable that decides this.")
```

The last block is the calculation teams actually make in practice. Its answer
usually surprises people. Self-hosting (running the model on your own GPUs) wins
on cost per token. But it loses on *utilisation*, meaning how much of the time
the GPU is actually busy. An idle GPU still costs full price. So the deciding
question is whether your traffic can keep the hardware busy. In plain words: a
cheap taxi is only cheap if you keep it full of passengers.

Next, the homogenisation argument. It is easier to believe as a simulation than
as prose:

```python {tier=A name=homogenisation}
"""How a defect in one base propagates to everything adapted from it."""
import numpy as np

rng = np.random.default_rng(0)

N_APPS, N_PROBES = 200, 2000
BASE_DEFECT_RATE = 0.04          # 4% of probes trigger a base-model defect
ADAPT_FIX_RATE = 0.25            # adaptation happens to fix a quarter of them
ADAPT_OWN_DEFECT = 0.01          # and introduces its own, independently


def simulate(n_bases):
    """N_APPS applications spread over n_bases distinct base models."""
    base_of = rng.integers(0, n_bases, N_APPS)
    base_defects = rng.random((n_bases, N_PROBES)) < BASE_DEFECT_RATE

    fails = np.zeros((N_APPS, N_PROBES), dtype=bool)
    for a in range(N_APPS):
        inherited = base_defects[base_of[a]] & (rng.random(N_PROBES) > ADAPT_FIX_RATE)
        own = rng.random(N_PROBES) < ADAPT_OWN_DEFECT
        fails[a] = inherited | own

    per_app = fails.mean(1).mean()
    # The quantity that matters for systemic risk: given one app fails on a
    # probe, how much of the ecosystem fails on that same probe?
    hit = fails.sum(0)
    correlated = float(hit[hit > 0].mean() / N_APPS)
    worst = float(hit.max() / N_APPS)
    return per_app, correlated, worst


print(f"{N_APPS} applications, {N_PROBES} probes, "
      f"base defect rate {BASE_DEFECT_RATE:.0%}\n")
print(f"{'distinct bases':>15} {'per-app failure':>17} "
      f"{'mean co-failure':>17} {'worst probe':>13}")
for n_bases in (1, 2, 5, 20, 200):
    per_app, corr, worst = simulate(n_bases)
    print(f"{n_bases:>15} {per_app:>17.3f} {corr:>17.1%} {worst:>13.1%}")

print("""
Read the first column against the last.

Per-app failure barely moves: about 4% however many bases exist, because each
application's reliability is dominated by its own adaptation. An audit that
samples one application cannot distinguish these worlds at all.

The worst-probe column is where homogenisation lives. On one shared base, the
single worst input takes down ~82% of the ecosystem simultaneously; spread over
two hundred bases, the same per-application reliability caps the worst input at
~13%. Mean co-failure moves much less, because it averages over the many probes
that trip only one or two applications — the tail is the risk, not the mean.

That is equation (eq:homogenisation) as a measurement: homogenisation does not
make any individual system worse, it makes the whole system fail TOGETHER, and
only a tail statistic can see it.""")
```

## 9. Practical Example

A team is building a customer-support assistant. Someone asks whether they
should fine-tune a model on their past support conversations. This is the
default suggestion, and it is usually wrong. {{eq:adaptation-information-ratio}}
says why. The support history contains *knowledge*, and fine-tuning is a poor
way to put knowledge into a model.

There are four options, and it is worth choosing between them on evidence.

```python {tier=A name=use-adapt-or-train}
"""Choosing an adaptation: what each option can actually deliver."""

REQUIREMENTS = {
    "answer from our current docs":      "knowledge",
    "keep up when docs change weekly":   "knowledge-freshness",
    "reply in our house voice":          "style",
    "always emit our JSON ticket schema": "format",
    "handle our product's jargon":       "vocabulary",
    "cost under $0.01 per conversation": "cost",
}

# What each adaptation is actually good at. Grounded in
# eq:adaptation-information-ratio: adaptation reshapes, retrieval supplies.
CAPABILITY = {
    "prompting only":      {"style": 0.6, "format": 0.7, "vocabulary": 0.4,
                            "knowledge": 0.1, "knowledge-freshness": 0.1, "cost": 0.9},
    "prompt + retrieval":  {"style": 0.6, "format": 0.7, "vocabulary": 0.8,
                            "knowledge": 0.9, "knowledge-freshness": 0.95, "cost": 0.7},
    "fine-tune":           {"style": 0.95, "format": 0.95, "vocabulary": 0.8,
                            "knowledge": 0.3, "knowledge-freshness": 0.0, "cost": 0.8},
    "fine-tune + retrieval": {"style": 0.95, "format": 0.95, "vocabulary": 0.85,
                              "knowledge": 0.9, "knowledge-freshness": 0.95, "cost": 0.6},
}
THRESHOLD = 0.5      # a requirement counts as met above this

SETUP_COST = {"prompting only": 0, "prompt + retrieval": 15_000,
              "fine-tune": 40_000, "fine-tune + retrieval": 55_000}

print(f"{'requirement':<36} {'need':<20}")
for req, need in REQUIREMENTS.items():
    print(f"  {req:<34} {need:<20}")

print(f"\n{'approach':<24} {'worst requirement':<24} {'score':>7} {'setup':>10}")
rows = []
for approach, caps in CAPABILITY.items():
    scores = {need: caps[need] for need in REQUIREMENTS.values()}
    weakest = min(scores, key=scores.get)
    rows.append((approach, weakest, scores[weakest], SETUP_COST[approach]))
    print(f"{approach:<24} {weakest:<24} {scores[weakest]:>7.2f} "
          f"${SETUP_COST[approach]:>9,}")

viable = [r for r in rows if r[2] >= THRESHOLD]
best = min(viable, key=lambda r: r[3]) if viable else None
print(f"\nA system is only as good as its weakest requirement, so the column "
      f"to read is the minimum, not the average.")
if best:
    print(f"Cheapest option clearing every requirement: {best[0]} "
          f"(${best[3]:,} setup)")
else:
    print("No option clears every requirement — the requirements need cutting.")

print("""
Note what the table says about fine-tuning alone: it scores highest on style
and format and fails outright on knowledge freshness, because weights are
frozen at training time and the docs change weekly. No amount of fine-tuning
fixes that — it is a property of where the information lives, which is
equation (eq:adaptation-information-ratio) showing up as a product decision.""")
```

**The conclusion holds well beyond this example.** Fine-tuning is for *how the
model behaves*. Retrieval is for *what it knows*. Teams reach for fine-tuning
when they really mean retrieval, because fine-tuning sounds like the more serious
step. It is just the more expensive way of not solving the problem.

> PRODUCTION TIP: Before any fine-tuning project, write down which requirement
> it is meant to meet. If the answer is a fact the model should know, rather
> than a behaviour it should have, the project is aimed at the wrong target.
> {{part:12}} is the chapter you need.

## 10. Production Considerations

**Provenance is the practical form of homogenisation.** For every model you
serve, record which base model, which version and which adaptations produced it.
Flaws in base models do get announced. When one is, you must be able to answer
"does this affect us?" in minutes. You can only do that if you recorded the
model's history when you built it ({{ch:mle-registry}}).

**Base models can change underneath you.** A hosted model behind a fixed name
may be updated, and its behaviour changes with it. Pin the exact version where
the provider allows it. Keep a regression set: a fixed list of test inputs with
known good answers. Re-run it every time the provider announces a change. This
is {{ch:mle-drift}}'s drift problem, with the extra annoyance that the drift
comes from someone else's update.

**Choosing a model is a supply-chain decision.** Availability, licence terms,
where the data is stored, and whether the provider stays in business all matter.
None of them appear in a benchmark table.

**Budget for the whole pipeline, not just the training run.** Evaluation,
red-teaming (deliberately trying to break the model) and monitoring happen again
and again. Training happens once. Teams often budget for the visible one-off cost
and forget the invisible repeating one.

**What to monitor:** cost per conversation; latency at p95 (the response time
that 95% of requests beat); refusal rate; requests that hit the context limit;
and a fixed regression set run on a schedule. The regression set is the one
that catches a change to the base model.

## 11. Common Mistakes

**Beginners:**

*Believing a base model is a chat model.* They behave very differently. A base
model continues text. It does not answer. Most surprise at "raw" model behaviour
comes from missing this difference.

*Fine-tuning to add knowledge.* Remember {{eq:adaptation-information-ratio}}:
adaptation carries roughly $10^{-8}$ of pretraining's information. It reshapes.
It does not install. Use retrieval.

*Treating parameter count as ability.* Past a certain point, training tokens,
data quality and alignment all improve quality more per unit than extra
parameters do. See {{cite:hoffmann2022chinchilla}} and
{{cite:touvron2023llama}} in {{ch:fm-scaling-laws}}.

**Experienced practitioners:**

*Comparing models without holding the prompt fixed.* Models are sensitive
enough to wording that a different prompt can flip which model ranks first. If
the prompt is not fixed, the comparison means nothing. This is
{{cite:levy2015}}'s lesson from {{part:8}} in new clothes.

*Trusting a lab's evaluation of its own model.* This is not because labs are
dishonest. It is because the choice of *what to report* is itself a free choice
that nobody measures. Rerun anything that matters for your decision on your own
data.

*Ignoring contamination.* {{cite:lee2022dedup}} found overlap between training
and test data. That means a benchmark score may reflect memorisation, not skill.
Be suspicious of any benchmark whose test set was published before the model's
training cutoff date.

*Assuming the pipeline stages are independent.* Alignment can reduce ability
({{ch:fm-rlhf}}'s *alignment tax*). Distillation inherits everything that came
before it. The stages affect each other, so testing one alone gives an
over-hopeful picture.

## 12. Failure Modes

**Base-model drift.** A hosted model changes, and your prompts quietly start
working differently. *Symptom:* quality moves even though you deployed nothing.
*Detection:* a scheduled regression set. *This is the most common surprise in
production with hosted models, and the one least often monitored.*

**Inherited defects.** A bias or weakness in the base shows up in your product,
and no adaptation you can afford removes it {{eq:homogenisation}}. *Detection:*
test the base model directly, not only your adapted system.

**Correlated ecosystem failure.** Everyone built on the same base fails at the
same moment on the same input. *Symptom:* you cannot see it in any single
application's numbers. The `homogenisation` listing shows exactly this.
*Mitigation:* use several different bases for truly critical paths. That is
expensive and rarely done.

**Capability overhang.** The base can do something the adaptation did not plan
for, including things you would rather it did not. An unusual enough prompt
brings it out. This is the mechanism behind much of {{part:26}}: the ability was
always there, and alignment is only a thin layer over it.

**Contamination-inflated expectations.** The model scores well on a benchmark it
has, in effect, memorised. Then real-world performance does not match.
*Detection:* test on data created after the training cutoff, or on your own data.

**Cost surprise at scale.** Per-request costs that are tiny in a pilot become
large at full production volume. The pilot also left out retries, long contexts
and the retrieved passages. *Detection:* run the arithmetic in
`adaptation-cost-ladder` before launch, not after the first bill arrives.

## 13. Alternatives

{#tbl:model-sourcing caption="Where a model can come from, and what each choice trades. The rows differ far more in operational and legal exposure than in capability, which is why the decision is rarely made on benchmarks."}

| Source | Control | Cost shape | Data exposure | Main risk |
|---|---|---|---|---|
| Hosted API, frontier | none | per token | leaves your boundary | drift, dependency |
| Hosted API, small | none | per token, lower | leaves your boundary | capability ceiling |
| Open weights, self-hosted | full | per GPU-hour | stays inside | utilisation, ops burden |
| Open weights, fine-tuned | full | GPU-hour + setup | stays inside | staleness, maintenance |
| Trained from scratch | total | $10^6$–$10^8$ | total | almost never justified |

**What really differs, and what is just cheaper.** The first four rows are the
same approach at different points on a cost-versus-control curve. All of them
use a base that someone else pretrained. The last row is a different activity.
Honestly, training from scratch is justified for almost no one. The exceptions
are a handful of big labs and a few truly unusual fields where no public base
model has ever seen the right kind of data.

**Continued pretraining is the underused middle option.** Some organisations
have billions of tokens of their own text: clinical notes, legal filings, a large
private codebase. For them, continuing pretraining on a public base is far
cheaper than training from scratch. And unlike fine-tuning, it supplies enough
tokens to change what the model knows. It sits between rows four and five. It is
skipped more often than its costs would justify.

## 14. Evaluation

**Is the adaptation doing what I think?** Ablate it, meaning remove it and see
what changes. Compare base + prompt, base + retrieval, and the fine-tuned model,
all on the *same* held-out test set with the *same* prompt. Teams often deploy a
fine-tuned model without ever comparing it with the prompt-only baseline. And
sometimes that baseline is just as good.

**Is this model right for this task?** Test it on your own task and your own
data. Public benchmarks help you make a shortlist. They do not make the
decision, because of contamination ({{sec:12-failure-modes}}) and prompt
sensitivity ({{sec:11-common-mistakes}}).

**Is the system stable over time?** Run a fixed regression set on a schedule,
with alerts when results move. For a hosted model, this is the only tool that
catches a change on the provider's side.

**What kind of evidence is this?** Ask this of every claim in this part. Take a
result from a lab about its own model, in a paper with no peer review, on a
benchmark that may be contaminated. It is still evidence. It is just weaker than
the same result reproduced by someone independent. That difference should show
in how you write the claim down. {{part:25}} turns this into a full discipline.

## 15. Advanced Concepts

**Continued pretraining.** {{maturity:ESTABLISHED}} You keep pretraining on
text from your field, at $10^{10}$–$10^{11}$ tokens (ten to a hundred billion).
Unlike fine-tuning, that is enough information to change what the model knows.
You must take care to avoid *catastrophic forgetting*, where the model loses
older knowledge as it learns the new.

**Model merging.** {{maturity:EMERGING}} You combine the weights of several
models that were fine-tuned from the same base. You do it by averaging them or
by "task arithmetic" (adding and subtracting weight differences). It works much
better than you would expect, and nobody fully understands why.

**Mixture of experts as a scaling axis.** {{maturity:ESTABLISHED}} You grow the
total number of parameters while keeping fixed the number actually used for each
token. That breaks the $2N$ rule from {{ch:tf-complexity}} and changes what
"model size" means. {{ch:res-moe}} covers it properly.

**Synthetic pretraining data.** {{maturity:EMERGING}}
{{cite:gunasekar2023}} trains on generated, carefully chosen text. It reaches
results that the scaling curves do not predict at that size. That is evidence
that data quality is a term the scaling laws leave out. The worries about
contamination it raised are part of the result, and should be reported with it.

**Capability forecasting.** {{maturity:RESEARCH FRONTIER}} This means predicting
what a model will be able to do before you train it. {{ch:fm-scaling-laws}}
predicts *loss* reliably but ability poorly. {{ch:fm-emergence}} is about why
that gap is disputed.

## 16. Connection to Previous Chapters

**Backwards.** {{ch:nlp-bert}} set up pretrain-then-fine-tune and the
equal-budget lesson that this part needs again and again. {{cite:howard2018}} in
{{ch:nlp-contextual}} set up the transfer recipe, before the architecture that
later carried it. {{ch:tf-architectures}} is the decoder-only stack these models
are built from. {{ch:tf-complexity}}'s $6ND$ is what lets you compute
{{eq:stage-compute-ratio}}. {{ch:dl-autoencoders}} supplied the proxy-objective
pattern that {{eq:pretraining-decomposition}} puts into maths.
{{ch:mle-registry}} supplied the versioning habits that become provenance here.

**Forwards.** {{ch:fm-pretraining}} covers stage one in detail.
{{ch:fm-datasets}} covers what goes into it. {{ch:fm-scaling-laws}} says how big
to make it. {{ch:fm-emergence}} asks what scaling produces.
{{ch:fm-instruction-tuning}}, {{ch:fm-rlhf}} and {{ch:fm-dpo}} are the
correction stages. {{ch:fm-distillation}} makes the result affordable.
{{part:10}} takes the finished model and follows a prompt through it.
{{part:12}} is the answer to {{eq:adaptation-information-ratio}}. {{part:14}}
measures the adaptation ladder properly.

## 17. Exercises

**Beginner**

1. Give three ways a base model might respond to "What is the capital of
   France?". Explain why each is a reasonable continuation of web text.
2. For each pipeline stage in {{eq:foundation-pipeline}}, name the gap it
   fixes.
3. Why is in-context learning called "learning" when no weights change?

**Intermediate**

4. Use {{eq:stage-compute-ratio}} to compute the instruction-tuning fraction for
   a 70B model trained on $3\times10^{12}$ pretraining tokens and $10^8$
   instruction tokens.
5. State the homogenisation argument formally. Give one concrete flaw that would
   spread to adapted models, and one that would not.
6. A team wants the model to know their internal API. Argue against fine-tuning
   using {{eq:adaptation-information-ratio}}. Then say what you would do
   instead.

**Advanced**

7. {{eq:pretraining-decomposition}} says all progress is in the KL term. Explain
   why this does not mean a low-loss model is generally capable. Find the step
   where that reasoning fails.
8. Design a task where few-shot prompting must beat fine-tuning at equal cost.
   Design another where the reverse must be true. Say what makes them different.
9. Critique {{cite:bommasani2021}}'s definition. Propose a sharper one. Give a
   case that your version leaves out but theirs lets in.

**Implementation**

10. Extend `adaptation-cost-ladder` with a break-even analysis between a hosted
    API and self-hosting. Make it depend on daily request volume and GPU
    utilisation. Plot where the two cross.
11. Extend `homogenisation` so adaptations vary in strength. Find the adaptation
    fix-rate at which using diverse bases stops reducing correlated failure.
12. Build a provenance record. Make a small schema that stores the base model,
    version, adaptation type, data hash and evaluation results. Add a query that
    answers "which of our deployed systems use base X?"

**Reasoning**

13. People claim foundation models *democratise* AI (open it up to everyone) by
    removing the need to train. Give the strongest case for this, the strongest
    case against, and say what evidence would settle it.
14. Explain why {{eq:adaptation-information-ratio}} predicts that retrieval
    would become important, before retrieval is introduced in {{part:12}}.

## 18. Interview Questions

**Beginner**

1. What is a foundation model, and how is it different from a task-specific
   model?
2. What is the difference between a base model and an instruction-tuned model?
3. What is in-context learning?

**Intermediate**

4. Walk through the stages from raw text to a served chat model. Say what each
   stage fixes.
5. When would you fine-tune, and when would you use retrieval?
6. What is homogenisation, and why does it matter for risk?

**Senior**

7. A team proposes fine-tuning on support tickets so the model knows their
   product. How do you respond?
8. How do you decide between a hosted API and self-hosted open weights?
9. Your provider updated their model and quality changed. How do you detect it,
   measure it and respond?

**Systems**

10. Design provenance tracking for an organisation with fifty LLM-backed
    features spread across three base models.
11. How would you evaluate a new base model before adopting it? What would you
    not rely on?

## 19. Research Questions

**How much of a model's ability comes from data, and how much from scale?**
{{cite:gunasekar2023}} suggests the data term is large and that the scaling laws
leave it out. Design the controlled experiment: same architecture and compute,
with corpora that differ only in how carefully they were chosen. Report what
fraction of the gap the choice of data explains.

**Can the information limit in {{eq:adaptation-information-ratio}} be made
rigorous?** The argument here is a rough estimate, not a theorem. What is the
real *channel capacity* of fine-tuning, meaning the most information it can
carry? Does that predict, with numbers, why fine-tuning teaches style but not
knowledge?

**Does using diverse bases really buy robustness?** The `homogenisation` listing
shows correlated failure falling as bases become more diverse. But it assumes
the bases fail independently, and that is certainly false. Bases share
architectures, data sources and methods. Measure the real correlation between
base models on adversarial probes (inputs designed to make models fail). If it
is high, diversity buys much less than the simulation suggests.

**What is the real half-life of a deployed prompt?** Prompts are tuned against
one model version, and models change. Measure how prompt performance decays
across provider updates. Nobody has published this, and every production team
is exposed to it.

## 20. Chapter Summary

A foundation model is trained on broad data at scale, with a training goal that
has nothing to do with any specific task. Then it is adapted. The definition
{{cite:bommasani2021}} gives is not a technical threshold. It describes an
economic arrangement: {{eq:foundation-pretraining}} is paid for once by an
organisation with a data centre, and {{eq:adaptation}} is paid for by everyone
else.

The proxy goal produces general ability for a reason you can derive. It is not
a mystery. {{eq:pretraining-decomposition}} shows that all progress is in the
KL term, the gap to the true distribution of the text. Matching that
distribution over a corpus with arithmetic, code and dialogue means modelling
all three. The argument describes the best possible model, not any real one.
The gap between the two is where most disappointment lives.

**Adaptation cannot install what pretraining lacks.**
{{eq:adaptation-information-ratio}} puts fine-tuning about eight orders of
magnitude below pretraining in the information it supplies. That is the formal
version of the practical rule: fine-tuning teaches format and style reliably,
and facts and skills poorly. This one inequality is why {{part:12}}'s retrieval
exists. Retrieval supplies knowledge through the context, not the weights.

**Each pipeline stage is a patch for the gap left by the previous training
goal.** Instruction tuning exists because a text continuer does not answer
requests. Alignment exists because "be helpful" is not a loss function.
Distillation exists because the result is too expensive. And
{{eq:stage-compute-ratio}} shows instruction tuning is about one part in forty
thousand of pretraining compute, yet it makes most of the difference a user
notices. That is strong evidence these stages teach behaviour, not ability.

**Homogenisation is a risk built into the structure, not a guess.** When
everything is adapted from a few bases, flaws spread {{eq:homogenisation}}, and
adaptations are far too weak to fix them. The `homogenisation` listing shows a
consequence that no single application's numbers can reveal. Shared bases do not
make any one system less reliable. They make the whole ecosystem fail together.

Finally, the evidence habit this part needs. Many of its main sources have no
peer review. Several are labs reporting on their own products. And the most
important facts, such as what is in the training data, are unpublished. Say
what kind of evidence a claim rests on, in the sentence that makes the claim.

## 21. Further Reading

{{cite:bommasani2021}} is 200 pages, and nobody should read all of it. Read §1
for the definition and §1.3 on homogenisation, the argument that has aged best.
Keep in mind that it is a report from an institute that also builds these
models. Notice how much of it is a plan for future research rather than a
result.

{{cite:brown2020}} is the paper that established the approach. Read §1 and
§3.1. Notice that the striking result is not the benchmark scores. It is that a
model with frozen weights got better from examples in its input. Nobody had
designed that, and nobody could explain it at first.

{{cite:ouyang2022}} is the other key paper. It belongs to {{ch:fm-rlhf}}, but
its abstract is worth reading now for one number: people preferred a 1.3B
aligned model to a 175B base model. That is a model over one hundred times
smaller winning. Carry that fact through the rest of the part.

{{cite:touvron2023llama}} is the clearest short statement of the
inference-aware correction to scaling laws: the best model size changes once you
count the cost of running it for users. It is also the reason open-weight models
exist as a category. §3 describes the training setup.

**Where to go next:** {{ch:fm-pretraining}} opens up stage one. It shows what a
pretraining run really is, as an engineering process rather than an equation.
