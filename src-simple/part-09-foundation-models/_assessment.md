---
id: part-09-assessment
status: final
---

## How to use this

This assessment has four sections.

- The **knowledge check** takes about ninety minutes. It tells you which parts
  of the chapters to re-read.
- The **assignment** has you build the whole alignment pipeline, start to
  finish, on a model small enough to train on one machine. This is the piece of
  work this part was written for. It is a *measurement* project as much as a
  coding project, and that is on purpose.
- The **challenge** is open-ended. There is no single right answer.
- The **interview** section lists what to practise saying out loud.

No answers are provided. You can answer every question from the chapters.

## Knowledge check

**The paradigm**

1. State {{cite:bommasani2021}}'s definition of a foundation model. It has
   three clauses (parts). Say which clause is a technical claim and which are
   economic claims.
2. Use {{eq:pretraining-decomposition}} to explain why training on a stand-in
   goal (a *proxy objective*, here next-token prediction) produces general
   ability. Then find the step where that argument stops being true for any
   real model.
3. Work out what {{eq:adaptation-information-ratio}} implies. Why does
   fine-tuning teach *format* reliably but teach *facts* poorly?
4. State the *homogenisation* argument formally. (Homogenisation means many
   models are built from the same few base models.) Give one flaw that would
   spread to every model adapted from a base, and one that would not.
5. Instruction tuning uses about $10^{-5}$ of pretraining compute, that is,
   one hundred-thousandth. Yet it produces most of what a user sees as quality.
   What does that ratio prove?

**Pretraining**

6. Give the three reasons causal language modelling (predict the next word)
   beat masked language modelling (fill in hidden words). Say which reason the
   {{cite:clark2020electra}} natural experiment shows was the decisive one.
7. Which two numbers let you diagnose a language-model training run in its first
   ten minutes? What kind of problem does each one catch?
8. A run's loss falls convincingly and then stops at the unigram entropy. (The
   *unigram entropy* is the loss a model gets by knowing only how common each
   token is, with no context.) Give three possible causes.
9. Explain why padding a pretraining batch wastes compute quadratically, and
   what packing gets back. (*Padding* fills short sequences with blank tokens;
   *packing* fits several documents end to end into one sequence.)
10. What must a checkpoint (a saved copy of training) contain besides the
    weights and the optimiser state? What symptom do you see when it leaves
    something out?

**Data**

11. Prove {{eq:minhash-property}}. Why is the chance that two documents'
    minimum hashes match equal to their Jaccard similarity? (*Jaccard
    similarity* is the shared part of two sets divided by their combined size.)
12. Choose $b$ and $r$ for a 128-element signature so that the threshold sits
    near 0.6. Check your choice with {{eq:lsh-threshold}}. (Here b is the
    number of bands and r is the number of rows per band.)
13. Explain {{eq:duplication-reweighting}}. Why does deduplication improve
    quality, not only save compute?
14. Why is every published contamination rate a lower bound, meaning the true
    rate could only be higher? Give two kinds of contamination that leave no
    $n$-gram trace (no matching run of words).

**Scaling**

15. Derive {{eq:n-optimal}} from {{eq:chinchilla-form}}, using $C = 6ND$.
16. What did {{cite:kaplan2020scaling}} hold fixed that it should not have? In
    which direction did the resulting error push the answer?
17. Is $D/N = 20$ a law? Answer using the exponents, not just by saying so.
18. Write down {{eq:lifetime-cost-2}}. Explain why the best model size moves
    toward smaller models as the number of user requests rises. What lower limit
    does it approach?

**Emergence**

19. State the two clauses of the emergence definition. Say which one can be
    tested and proven false.
20. Use {{eq:transition-width}} to compute the transition width for $k = 25$.
    If you test five model sizes spaced evenly on a log scale, what is the
    chance that you see the transition?
21. You rescore a sharp curve using a continuous metric (one that gives partial
    credit), and it becomes flat and smooth. What does that prove, and what does
    it not prove?
22. Name the explanation for a sharp curve that survives every rescoring. Say
    why it grows together with model scale.

**Alignment**

23. Why can a demonstration (an example answer) not express a preference?
24. Show that adding $c(x)$ to both rewards leaves {{eq:bradley-terry}}
    unchanged. State what that means you are not allowed to report.
25. Derive {{eq:rlhf-optimal-policy}} from {{eq:rlhf-objective}}.
26. Explain {{eq:over-optimisation}}. The KL penalty does not make the reward
    model any better. So why does it help?
27. Invert {{eq:rlhf-optimal-policy}} and show that $Z(x)$ cancels out in the
    Bradley–Terry likelihood. Why is that cancellation the whole method?
28. What is *likelihood displacement*? What property of preference pairs makes
    it likely to happen?

**Distillation**

29. Derive the two factors of $1/T$ in {{eq:distillation-gradient}}. Explain
    what the $T^2$ correction is for.
30. Why does a soft target (a full spread of probabilities) carry more teaching
    signal per example than a hard label (just the one right answer)? Put a
    number on it.
31. Name three things a student model inherits from its teacher that you would
    rather it did not. Say why losing capacity removes rare knowledge first.

## Practical assignment

**Build the alignment pipeline end to end on a small model, and measure every
stage.** The goal is not a good model. At this scale you cannot make one. The
goal is a pipeline where you have checked every claim yourself.

### Part A — pretrain

1. **A causal language model**, trained on a corpus (collection of text) you
   put together. Keep it small enough to train in under an hour. A character
   vocabulary or a small BPE vocabulary is fine.
2. **The two diagnostics.** Assert (check in code) that the starting loss is
   close to $\log|V|$, within a tolerance. Also assert that the final loss is
   below the unigram entropy by a margin you state.
3. **Bit-exact checkpoint resumption**, including where the data sampler was.
   Write the test that proves it. Resume from step $k$ and confirm that the loss
   at step $k{+}1$ matches the run that was never interrupted, exactly.
4. **Packing rather than padding.** Measure how much more efficient it is than
   a padded baseline, using the real spread of document lengths in your corpus.

**Acceptance criteria.** All three assertions pass. The resumption test is the
one that matters most. It is also the one almost nobody writes.

### Part B — the corpus

5. **MinHash + LSH deduplication** over your corpus. Measure precision and
   recall against a set of duplicates that you label by hand.
6. **The $b$/$r$ operating curve.** Sweep the banding settings. Plot the
   S-curve you observe against the prediction from {{eq:lsh-probability}}.
7. **A contamination audit** against whatever test sets you will evaluate on.
   Report a count for each benchmark and state the $n$ you used.
8. **Per-stage yields**, logged. Report what fraction of your raw corpus
   survives all the way to training.

### Part C — align

9. **Instruction tuning** with correct loss masking. Assert that the mask covers
   every assistant turn and that the first token of each response is trained on.
10. **A reward model** fitted from synthetic pairwise comparisons (made-up
    "A is better than B" pairs). Report how often its ordering agrees with the
    hidden true reward.
11. **DPO**, with the $\log 2$ starting-loss check written as an assertion.
12. **The displacement measurement.** Track $\log\pi_\theta(y_w)$ through the
    whole of training, not only the loss. Report whether it fell.

### Part D — distil and decide

13. **Distil** your aligned model into a smaller student. Sweep the temperature
    and report the curve.
14. **The slice evaluation.** Build a rare subgroup into your evaluation set.
    Report how much worse the student does on it, compared with how it does
    overall.
15. **The economics.** Compute your break-even volume (the number of requests at
    which distillation pays for itself). Say honestly whether distillation would
    have been worth it at your scale.

### Part E — the report

16. Two pages. For every number you report, say how you measured it and what
    would change it. For every claim you took from a chapter instead of
    measuring it, say so clearly.

**The last clause is the point.** This part is nine chapters of results from
sources that mostly could not be checked. The skill that carries over to every
other topic is writing a document that separates what you verified from what
you simply inherited.

## Advanced challenge

Pick one. Each is a real experiment, and the answer is not in the chapters.

**Reproduce the Kaplan bias.** Run a small scaling sweep twice. First, give all
runs one shared learning-rate schedule. Second, end each run's schedule
correctly for its own length. Fit the exponents both ways and show the
allocation rule (how to split budget between model and data) flipping. This is
the cheapest way to show that one overlooked setting can carry a whole field's
conclusion for two years.

**Separate the three explanations for emergence.** Build a task where you
control which cause is at work: metric composition, sparse sampling (too few
model sizes tested), or contamination. Show that a continuous rescoring can tell
the first two apart but fails on the third.

**Measure DPO against RLHF at matched KL.** Most published comparisons do not
control how far each model drifts from the reference model. So they may be
comparing two points on the same curve. Implement both, hold the KL fixed, and
report what difference is left.

**Find the data-quality term.** Train small models on corpora that differ only
in how carefully they were cleaned and chosen. Fit {{eq:chinchilla-form}} to
each. Then find out whether an "effective token" definition makes the constants
carry over across data mixtures. A negative result (it does not work) is still
publishable.

**Test whether upweighting rare examples recovers distillation's tail loss.**
Section 7 of {{ch:fm-distillation}} argues that rare knowledge goes first,
because the training goal is an average over examples. Give rare examples more
weight, and measure what that costs on the common cases.

## Interview preparation

**The seven derivations to do without notes.**

1. Why a proxy objective produces general ability —
   {{eq:pretraining-decomposition}}.
2. The compute-optimal split from $C = 6ND$ — {{eq:n-optimal}}.
3. MinHash's defining property — {{eq:minhash-property}}.
4. Exact match as a step function applied to a smooth quantity —
   {{eq:exact-match-composition}} and {{eq:transition-width}}.
5. The KL-regularised optimum — {{eq:rlhf-optimal-policy}}.
6. DPO from that optimum, including why $Z(x)$ cancels.
7. The $T^2$ factor in distillation — {{eq:distillation-gradient}}.

**The eight numbers.**

- **$\approx 10^{-8}$** — how much information fine-tuning gives, compared with
  pretraining.
- **$\approx 10^{-5}$** — how much compute instruction tuning uses, compared
  with pretraining.
- **$\log|V|$ and $H(X)$** — the two diagnostics for any language-model training
  run.
- **$D/N \approx 20$** — the Chinchilla-optimal ratio of tokens to parameters,
  true at Chinchilla's scale only. It drifts upward as $C^{0.11}$.
- **6.7x** — how much more training signal causal LM gets than MLM for the same
  compute.
- **1.3B beat 175B** — {{cite:ouyang2022}}'s result: a small aligned model was
  preferred over a much larger base model.
- **$\log 2 = 0.693$** — DPO's loss at the start of training, always.
- **4 models against 2** — how many models RLHF's stage 3 needs versus DPO. This
  is why the open-source world chose DPO.

**The six things people get wrong, and the correction.**

- *"Fine-tune to teach the model facts."* Fine-tuning re-weights what the model
  already does. It does not add new knowledge. Use retrieval instead.
- *"$D/N = 20$ is the law."* It is the value from one fitted setup at one
  scale. It is also the wrong target for any model served to many users.
- *"Emergence has been debunked."* The evidence was shown to be weaker than
  claimed. That is a different statement.
- *"RLHF works because of the RL."* One classification loss matches it. The
  value is in the preference data.
- *"DPO has no KL control."* It does, through $\beta$ and the reference model.
  The control is hidden inside the formula, so it is easier to loosen by
  accident.
- *"The student can be better than the teacher."* The student is trained on the
  teacher's outputs. The teacher sets the ceiling.

**The debugging order for a pipeline that produces a bad model.**

1. **Starting losses.** $\log|V|$ for pretraining, $\log 2$ for DPO. Both cost
   nothing to check, and both catch whole families of setup bugs.
2. **The unigram floor.** Did pretraining learn to use context, or only how
   common each token is?
3. **Loss masks.** Check that instruction tuning's mask covers every assistant
   turn.
4. **Template match** between training and serving. Use one shared function and
   one assertion against a known-correct "golden" string.
5. **Contamination**, in the pretraining corpus *and* in any generated data.
6. **Slice evaluation**, because averages hide the regressions that matter.
7. **Absolute log-probabilities**, not only the loss, wherever a preference
   objective is involved.

Steps 1, 2 and 7 are specific to this part. Each one catches a failure that
still produces a training curve that looks fine.

**The one disposition to carry forward.** This part's most useful lesson is not
really about foundation models. It is this: **the field's most confident, most
widely adopted results have repeatedly turned out to rest on an uncontrolled
nuisance variable.** A nuisance variable is a setting nobody meant to study but
which changed the result: a learning-rate schedule, a choice of metric, a set of
hyperparameters. Each time, it was a replication study (someone redoing the
work carefully) that found the problem, not a new method. So the question to
take into {{part:10}} and everything after is not "is this result impressive?"
but **"what was held fixed?"**
