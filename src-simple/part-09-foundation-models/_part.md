---
id: part-09-intro
status: final
---

## What this part is for

{{part:8}} ended with the encoder era losing the pretraining race to causal
language models. (An *encoder* model reads a whole text at once to understand
it. A *causal language model* reads left to right and learns to guess the next
word.) This part is about what the winners did next.

It is also the part where the book has to change how it treats evidence. The
reason is simple: the source material itself changes.

Count where the papers were published. This part introduces sixteen works.
Six of them have no peer-reviewed venue at all. "Peer-reviewed" means other
experts checked the work before it was published. PPO, one of the most-cited
papers in machine learning, was never formally published. Several papers were
written by the companies that sell the models they describe. And the numbers
that would settle most arguments are not public. Nobody outside the labs knows
exactly what is in the training data or what the best recipes are. That
information will not become public either.

> **The rule adopted for this part: when a result comes from a lab reporting on
> its own product, say so in the sentence that reports it.** This is not doubt
> for its own sake. You are about to read nine chapters about systems whose
> construction is mostly secret. Naming the source in each sentence is the only
> honest way to do that without hinting at more certainty than really exists.
> In plain words: if a company grades its own homework, we say so.

## The organising idea

One change drives everything in this part: **the model stops being trained for a
task and starts being trained for everything, after which the task becomes an
inference-time concept.**

In plain words: older models were trained to do one job, such as sorting
emails. Foundation models are trained on almost everything first. You only
choose the job later, when you use the model (at *inference time*), by what you
ask it.

Each stage that follows is a patch. It fixes something the stage before it was
missing.

```text
   THE CAPABILITY                 THE CORRECTIONS              THE COST
   ────────────────────────       ──────────────────────       ─────────────
   79 what foundation models      84 instruction tuning        87 distillation
      are, and the pipeline          — a text continuer           — making it
   80 pretraining as an              does not answer              servable
      engineering process         85 RLHF — "be helpful"
   81 the corpus that feeds it       is not a loss function
   82 scaling laws — how big     86 DPO — the same
   83 emergence — what scaling       objective, without
      does NOT predict               the machinery
```

Here is the chain in words. Pretraining teaches the model to predict the next
token in web text. (A *token* is a word or a piece of a word.) Nobody actually
wants a next-token predictor. It is simply the thing that can be trained at
huge scale. Instruction tuning exists because such a model does not see a
request as a request. Ask it a question and it may just continue your text.
RLHF exists because "be helpful and harmless" cannot be written down as a loss
function, the formula a model is trained to make small. Distillation exists
because the final model is too expensive to run for every user.

**Read the part as that chain, not as a list of techniques.** Carry one question
with you through every chapter: *what is this stage fixing that the previous
stage got wrong?*

## Three things worth knowing before you start

**Adaptation cannot install what pretraining lacks.**
"Adaptation" means any training you do after pretraining, such as fine-tuning.
{{eq:adaptation-information-ratio}} shows that fine-tuning supplies about eight
orders of magnitude less information than pretraining. Eight orders of
magnitude means a factor of about one hundred million. That one inequality
explains several things. It explains why instruction tuning teaches *format*
well but teaches *facts* poorly. It explains why alignment only tilts what the
model already tends to do rather than creating new behaviour. And it explains
why {{part:12}}'s retrieval has to exist at all. Retrieval puts knowledge into
the *context*, the text you hand the model with your question. That avoids the
limit completely. In plain words: you cannot teach a whole library in an
afternoon, but you can hand someone the right book.

**A third reported advance dissolved when someone equalised the budget.**
This has now happened three times. {{cite:levy2015}} found it for word
embeddings in {{part:8}}. {{cite:liu2019roberta}} found it for encoder
pretraining. And {{cite:kaplan2020scaling}} versus
{{cite:hoffmann2022chinchilla}} is the same mistake again. In that case, runs of
different lengths all shared one learning-rate schedule (the plan for how big
each training step is over time). That design choice flipped the field's rule
for splitting a budget, and the wrong rule stood for two years. Both papers
fitted hundreds of models and reported tight confidence intervals, meaning
their numbers looked very precise. **Statistical rigour did not protect against
a design error.** The habit this should teach you is worth more than any single
result in these nine chapters: before you believe a comparison, ask what was
held fixed. In plain words: careful arithmetic on an unfair race still gives an
unfair result.

**Scaling laws predict loss, and loss is not capability.**
A *scaling law* is a formula for how a model's error (its *loss*) falls as you
make it bigger. {{ch:fm-scaling-laws}} shows these curves are remarkably
accurate. {{ch:fm-emergence}} shows where planning breaks down: the step from
"lower loss" to "can it write correct code". It also shows that a choice of how
to measure can create a sudden, qualitative-looking jump out of a smooth,
gradual improvement.

## What is genuinely unsettled

**Whether emergent abilities are real.** An *emergent ability* is a skill that
seems to appear suddenly once a model is big enough. {{cite:wei2022emergent}}
recorded sharp jumps in ability curves. {{cite:schaeffer2023}} then showed that
an all-or-nothing scoring rule can make smooth progress look sharp. Both are
partly right, and neither settles it. A third explanation also survives every
rescoring: *contamination*, where test questions leak into training data, and
bigger models soak up more of them. It is the explanation people check least
often.

**Whether the RL in RLHF was ever load-bearing.** RLHF uses reinforcement
learning (RL), where the model learns from a score. {{cite:rafailov2023}}
replaces the three-stage RLHF pipeline with one simple classification loss and
gets comparable results. If that holds, the real value was always in the
preference data (people's choices between two answers), not in the RL machinery.
Frontier labs still mostly keep *online* methods, which generate fresh answers
during training. The best remaining argument for RL is this online versus
offline difference, not anything about the reward model itself.

**What data quality is worth.** Neither {{cite:kaplan2020scaling}} nor
{{cite:hoffmann2022chinchilla}} has any term for data quality in its formula.
Yet {{cite:gunasekar2023}} beats their curves at small scale by using carefully
chosen data. And {{cite:lee2022dedup}} shows that repeated tokens are worth less
than unique ones. So the laws are missing a variable. Nobody yet has a
definition of "quality" that you can both measure in advance and actually use.

## A note on {{ch:fm-dpo}}

{{ch:fm-rlhf}} works out the exact best solution (the *closed-form optimum*) of
the KL-regularised objective in full. That is the RLHF goal with a penalty for
drifting too far from the original model. The derivation is more complete than
the result seems to need. That is on purpose. {{ch:fm-dpo}} is just three
algebra steps away from that equation. Read in order, the derivation is one of
the most satisfying passages in the book. A reward model, a value model, a
sampling loop and PPO all disappear, and nothing is approximated along the way.

Read the two chapters together, in order, in one sitting.

## What you should be able to do at the end

By the end of this part you should be able to do the following. Plan a
pretraining run from three inputs: a compute budget, a forecast of user traffic,
and an audit of your training text. Know which of the three usually limits you
first. Diagnose a training run from two numbers in its first ten minutes.
Implement MinHash deduplication, a fast way to find near-copies of documents,
and explain why it improves quality, not just saves compute. Judge an emergence
claim by asking three questions: what is the metric, how many model sizes were
tested, and did anyone check for contamination? Derive DPO from RLHF's optimum.
And compute, rather than just claim, whether distillation pays for itself at
your volume of users.

Above all: **state what kind of evidence a claim rests on, in the sentence that
makes the claim.** Nine chapters built mostly on sources that nobody refereed is
good practice for the rest of the field, where the same problem is common.
