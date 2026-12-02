---
id: part-14-assessment
status: final
---

## How to use this

There are four sections. The knowledge check takes about two hours. It tells you
which chapters to read again. The assignment has you run a real fine-tune from
start to finish. As in {{part:12}} and {{part:13}}, what you hand in is a
**decision memo backed by a table of measurements**. That is because every choice
in this part is settled by a number, and either you measured it or you did not.
The challenge problems are open-ended. The interview section lists questions to
practise answering out loud.

No answers are given. You can answer every question from the chapters.

## Knowledge check

**The decision, and what fine-tuning does not fix**

1. State {{eq:fine-tuning-decision}}. Then name the term in {{eq:adaptation-tco}}
   that decides the question in practice, and that people usually leave out.
2. Fine-tuning teaches format reliably but teaches facts unreliably. Explain why
   this happens. Then say what it tells you about where {{part:12}} ends and this
   part begins.
3. A team says their fine-tune "did not work" and asks for more data. List the
   four things you would check first, in order. For each, name the chapter it
   comes from.

**Supervised fine-tuning**

4. In {{ch:ft-sft}}, bucketing beat packing on token efficiency, **0.998 against
   0.854**. Explain what each number means. Then explain why bucketing also helps
   with the memory-*variance* problem in {{ch:ft-qlora-peft}} (memory use that
   jumps around from batch to batch).
5. At `max_len` 2048, 2.8% of examples were cut short (truncated), and 6.7% of
   completion tokens were lost. Explain why the token loss is 2.39× larger than
   the example loss. Then explain why the 8.3% figure is a worse problem than
   either.
6. Dropping over-long examples and truncating them lose the same tokens. So why
   is dropping them better?

**LoRA and PEFT**

7. State the low-rank hypothesis precisely. What exactly is it that is low rank?
8. Work out what {{eq:eckart-young}} implies for a rank-$r$ adapter trying to
   learn a rank-8 update. Then explain why {{eq:capacity-floor}} means "train
   longer" cannot help below the wall.
9. Explain {{eq:learns-less-forgets-less}} as one mechanism, not two separate
   findings. Use the measured update sizes (norms), 1.100 → 1.398.
10. Break {{eq:training-memory}} into its parts for a 7B model. Which part does
    LoRA remove? Which part does quantisation remove? Why do the two savings
    combine?
11. Trainable parameters fall by 99.9%, but compute falls by only 33%. Derive the
    1.5× ceiling from {{eq:compute-ratio}}. Say why it holds for every method in
    {{ch:ft-qlora-peft}}.
12. LoRA scored **0.5856** on an output-offset task at rank 1 *and* at rank 32.
    Explain this using {{eq:peft-expressiveness}}. State the diagnostic test it
    gives you.
13. Serial and parallel adapters can represent the same functions. Why does the
    serial form need **306×** the update size when $\text{cond}(W_0) = 1000$?
    What does {{eq:forgetting-quadratic}} do to that penalty?

**Data**

14. 1,000 stratified examples (chosen evenly across categories) beat 30,000
    random ones on macro accuracy (the average over categories). They lost on the
    natural distribution. Explain both results using
    {{eq:macro-versus-aggregate}}, and say which result is "correct".
15. State {{eq:metric-inherits-bias}}. Explain why adding more evaluation data
    does not fix it.
16. A random split reported 0.811, while a group split reported 0.768. Derive
    {{eq:leakage-inflates}}. Explain why the gap gets bigger as the model gets
    more capacity.
17. Decontamination at a threshold moved the reported score from **+0.031** to
    **−0.031**, yet left 50% of the test set leaked. Explain both failures. Then
    explain why the two partly cancelling each other is worse than either one on
    its own.
18. Why does pushing the decontamination threshold harder *raise* the leaked
    share of the test set that is left?

**Synthetic data**

19. Eight generations of pure self-training (a model training on its own output)
    kept all 8 modes. Adding a quality filter left only 1. Explain why the filter
    is the dangerous part, using {{eq:quality-filters-rareness}} and
    {{eq:filter-contraction}}.
20. Grounding at 30% (mixing in that share of real data) brought back all 8
    modes, but only 6% of the tail mass, against a true value of 20%. What
    exactly does grounding fix, and what does it not fix?
21. At 20% corruption, the affected region scored 0.393. That is below chance.
    Derive {{eq:systematic-noise-is-learnable}}. Explain why the accuracy drops
    below 0.5 instead of just down to it.
22. Explain {{eq:self-eval-agreement}}. Explain why you can detect random errors
    from inside a pipeline, but not systematic ones.

**Preference optimisation**

23. Annotators agree 56.9% of the time. The reward model's measured accuracy is
    58.9%, and its true accuracy is 71.3%. Derive {{eq:p-from-agreement}} and
    {{eq:deconvolved-accuracy}}, and compute the correction.
24. Why is unbiased annotator noise a budget multiplier (you just need more
    labels) rather than a capability ceiling? What would turn it into a ceiling?
25. Binary feedback (thumbs up or down) won when there was zero bar drift, and
    collapsed when drift was high. Pairwise feedback stayed flat. Prove
    {{eq:comparison-cancels-the-bar}}.
26. Why are annotators with different bars harmless when they are assigned at
    random, but harmful when they are routed? Connect this to
    {{ch:ft-synthetic}}.

**Configuration, forgetting, merging**

27. The exchange rate fell from 19.0 → 0.1 along one run. Derive
    {{eq:rate-collapses}}. Explain why the first steps are nearly free.
28. Three learning rates, spanning a factor of ten, gave nearly the same damage
    when compared at the same distance moved. Explain this with
    {{eq:distance-is-the-lever}}. Say what the small remaining difference at long
    distances is.
29. Why does {{eq:rehearsal-gradient}} beat {{eq:anchor-penalty}}? Why is the gap
    small enough that nobody bothers to implement EWC?
30. State {{eq:lever-ratio}}. Explain what it tells you about where to spend your
    effort.
31. Why does averaging two networks trained separately fail? Why does starting
    from a shared base fix it? Use {{eq:permutation-symmetry}}.
32. A merge's best interpolation weight is 0.95. What does that tell you, and
    why?
33. Explain why {{eq:soup-variance}} and {{eq:conflict-governs-merging}} describe
    different situations that happen to share a name.
34. Merge quality got eight times worse as the tasks went from aligned to
    opposed, while the specialist models stayed flat. What does that say about
    the best that *any* merging algorithm can do?
35. The rate of sign conflicts peaked at $\rho = -0.5$, but the worst merge was
    at $\rho = -0.9$. Explain why the two do not line up.

## Assignment: one fine-tune, measured properly

Pick a real task you care about and a base model you can run. **Hand in a
decision memo of at most three pages, plus the table of measurements behind
it.** The goal is not a good model. The goal is an honest, defensible account of
what you traded away and what you got.

**Before any training**

1. Write the **skill taxonomy** ({{ch:ft-datasets}}): a list of the kinds of
   skill your data covers. It does not need to be right. It needs to exist.
   Report the number of strata (categories) and how many examples are in the
   rarest one.
2. Record a **provenance key** for every example: a tag saying where it came
   from. Use it to split the data ({{eq:group-split}}). If you cannot, say so
   clearly, and state that your held-out numbers carry an unknown upward bias.
3. Choose how to split effort between common cases and rare ones (the
   **head/tail allocation**), and record it. This is a product decision. Name the
   person who made it.
4. If any data is synthetic, take **thirty failures and group them into
   clusters** ({{eq:concentration-test}}). Report the kinds of error you find,
   not just the error rate.
5. Set up the **base-capability benchmark** you will track: a test of what the
   model could already do. Use anything that convinced you the base model was
   good enough in the first place.

**Configuration**

6. Compute {{eq:training-memory}} and {{eq:activation-memory-unchanged}} for your
   real batch size and sequence length, before you launch. Report both.
7. Choose the PEFT method by **the kind of change your task needs**
   ({{eq:peft-expressiveness}}), not by how few parameters it trains. Say why.
8. Choose the rank. State whether you chose it from {{eq:effective-rank}}, from a
   sweep (trying several values), or just by convention.
9. Write down $\omega$ or $R_{\min}$ ({{eq:joint-stopping}}, {{eq:stop-on-rate}})
   **before the run**.

**During and after**

10. At every checkpoint, log three things: the target-task loss, the
    **base-capability score**, and $\|\theta - \theta_0\|$ (how far the weights
    have moved from where they started).
11. Report the **exchange-rate curve** and the checkpoint your stated rule picked.
    Put it next to the checkpoint the naive rule would have picked, and show the
    difference between them.
12. Report **macro and aggregate** metrics, together with the taxonomy.
13. Run one **mitigation** (rehearsal is the cheapest). Report how much it helps
    when target-task quality is held equal.
14. If you made more than one fine-tune, run the **sign-agreement screen**. If you
    merged them, report {{eq:merge-efficiency}}.

**The memo**

Cover these, in this order: what you traded, what it cost, what you did not
measure, and which of your numbers you do not trust and why. **The last two
sections are what make it a memo rather than a report.** They are what this whole
part has been building toward.

## Challenge problems

**A. The measurement that is not corrupted.** Three chapters in this part found
an evaluation corrupted by the process it measures: selection bias, the beliefs
of the generator model, and annotator noise. Find a *fourth* case in your own
pipeline. Name the process and the corruption. Then design an outside check that
breaks the loop. This is the most valuable exercise in the part.

**B. Effective rank in the wild.** Fine-tune one layer of a real model with no
limit on rank. Take the SVD (singular value decomposition) of the delta, and
report $\rho_{\text{eff}}$ at thresholds 0.9, 0.95 and 0.99. Compare this with the
rank you would have picked by convention. Does the claim in {{ch:ft-lora}} that
rank is measurable still hold on a real model?

**C. Two collapse mechanisms, separated.** Build a synthetic-data pipeline and
measure diversity every round. Show which of {{eq:collapse-recursion}} and
{{eq:filter-contraction}} dominates in your setting. Find the sample size where
one takes over from the other.

**D. Deconvolve a published result.** Find a published reward-model or
preference-optimisation result that reports accuracy but not an agreement rate.
Estimate the agreement rate from any source you can. Apply
{{eq:deconvolved-accuracy}}, and report how the conclusion changes.

**E. The stopping decision, priced.** For a real fine-tune, produce the
exchange-rate curve. Show the actual menu of checkpoints to whoever owns the
product. Report which one they chose and why. **What you hand in is the
conversation, not the model.**

**F. Merge screens on real adapters.** Take two adapters trained on one base
model. Run the shared-ancestor and sign-agreement screens. Predict whether merging
will work, then merge, and report {{eq:merge-efficiency}}. Then break one of the
preconditions on purpose (quantise one of the bases) and confirm that it fails the
way you expect.

## Interview preparation

**These questions separate people who have actually done this from people who
have only read about it:**

1. When would you *not* fine-tune? Give three cases and the alternative for each.
2. Break fine-tuning memory into its parts. Which part is the limit, and when does
   that change?
3. Trainable parameters fall by 99.9%. What happens to wall-clock time (the real
   time the run takes)?
4. Your LoRA run levels off above your target. How do you tell a capacity floor
   from too little training? And how do you tell both from having picked the
   wrong PEFT method?
5. Is LoRA as good as full fine-tuning?
6. How would you choose the rank without running a sweep?
7. Your held-out score is excellent, but production is not. Name three mechanisms
   from this part that cause exactly that, and the diagnostic test for each.
8. Your synthetic data is 95% accurate. What else do you need to know?
9. Your reward model scores 58%. Is that bad?
10. Which is the bigger lever on catastrophic forgetting: the learning rate,
    rehearsal, or the stopping point? Back your answer with numbers.
11. When can you merge two fine-tuned models, and what limits the result?
12. Your merge's best interpolation weight is at the edge of the range. What
    happened?
13. What is the single cheapest thing a team can do to improve a fine-tuning
    project, and why does almost nobody do it?

**On the last one**: this part gives three defensible answers. Write the
taxonomy. Record the provenance key. Log base capability at each checkpoint. All
three take less than a day. All three are decided before training starts. And none
of them can be added afterwards. **Being able to explain why the answer has that
shape matters more than which of the three you pick.**
