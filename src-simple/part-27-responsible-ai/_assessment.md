---
id: part-27-assessment
status: draft
---

## How to use this

This assessment has four sections. The knowledge check takes about ninety minutes. The
assignment is an **instrument audit**. An *instrument* here means any measurement or report
that produces a number: a fairness metric, an explanation tool, a privacy budget, a compliance
score. This part's rule was to name the question each instrument answers, and to put that
question next to the number. The most common finding is this: a report's headline number is
defensible and precise, but it is about something other than what the reader believes.

No answers are given. You can answer every question from the chapters.

## Knowledge check

**Bias and fairness**

1. State {{eq:three-fairness-criteria-cannot-hold-together}}. Name the two special cases where
   the conflict disappears. Say why a deployed system is in neither of them.
2. Two groups have base rates of 34% and 13% (the share of each group that is truly positive).
   Score quality is identical. A shared threshold gives a PPV (the share of flagged people who
   are truly positive) of 0.740 against 0.453. What happens to the true-positive rates if you
   equalise PPV instead?
3. Why is the size of the compromise a property of the population, not of the model?
4. What d-prime (a measure of how well the scores separate the two classes) would you need to
   close the conflict by improving the model? What AUC is that? What is a typical deployed
   value?
5. State {{eq:disparity-decomposes-and-only-some-parts-are-fixable}}. Which component has no
   fix on the model side? How large is it here?
6. Threshold adjustment returns 0.375 per unit of effort. Data collection returns 0.020. Why is
   the cheap remedy the one that usually gets skipped?
7. State {{eq:tokenisation-imposes-a-cost-disparity-before-any-model-runs}}. Why would this
   disparity show up in no fairness report?

**Explainability and interpretability**

8. State {{eq:attribution-is-not-an-intervention-effect}}. Under what condition are the two the
   same?
9. At a correlation of 0.97, attribution is 0.211 and the intervention effect is 0.012. Explain
   the factor of 17.2 in terms of what each quantity is computed over.
10. What does {{cite:lundberg2017shap}}'s uniqueness theorem actually claim, and over what?
11. State {{eq:local-fidelity-does-not-extend}}. How well does the surrogate (the simple model
    that imitates the real one near a single point) fit at the distance where policy is
    written?
12. Attributions rank features by how much they contributed. Users need to know what they can
    change. Give an example where the top-attributed feature is useless to the user.
13. A generated explanation accounts for 36% of what moved the decision. What is in the other
    64%? How often is the demographic cue named?
14. Reading catches 4% of unfaithful explanations. A swapped re-run (running it again with the
    input order changed) catches 62%. Why is reading so weak?
15. State {{eq:an-explanation-serves-one-audience}}. Why does every design that uses a single
    artefact have a worst column of 0.24 or below?

**Privacy, data governance and copyright**

16. State {{eq:epsilon-bounds-the-posterior-shift}}. Starting from a 1% prior (your belief
    before seeing the output), what does epsilon = 8 allow?
17. State {{eq:privacy-budget-composes-across-queries}}. Twenty queries at epsilon 0.5: what is
    the dataset's epsilon?
18. The reported spend is 0.5 and the actual spend is 8,833.6. Name the five consumers that are
    not counted.
19. Going from epsilon 8 to 3 costs 8 utility points for a 148× tighter bound. Going from 3 to 1
    costs 12 more for 20×. Where would you stop? What does the answer depend on?
20. State {{eq:deletion-is-a-product-over-derived-artefacts}}. Why is the reported completeness
    0.3231 while the honest one is exactly zero?
21. Retraining per deletion request costs $1,400,000; batched annually, $22.58 and a year of
    delay. Why is neither a deletion guarantee?
22. State {{eq:copyright-exposure-is-the-memorisation-rate}}. Why does DP (differential
    privacy) score 0.93 on privacy but 0.44 on copyright?

**Regulation and risk management**

23. State {{eq:compliance-cost-is-a-step-function}}. What is the step from limited to high
    risk, in money and in weeks?
24. Four readers reach three different conclusions about one system. Which classification
    factors are judgements, not measurements?
25. State {{eq:tier-boundaries-create-design-incentives}}. What is the boundary worth here? Of
    the five moves that lower the tier, how many change a label and not a risk?
26. Why does the tier explain roughly 98% of the variation in cost, and the system's complexity
    only the rest?
27. State {{eq:most-compliance-evidence-is-engineering-you-already-do}}. Which two obligations
    have the largest gaps? What do they have in common?
28. Why is the right planning unit an artefact (a document or record you produce), not an
    obligation?
29. State {{eq:evidence-must-be-contemporaneous}}. Which of the six critical facts can still be
    recovered later? Why is it the exception?

**Human oversight**

30. State {{eq:review-helps-only-when-catch-exceeds-override-odds}}. Derive it from the
    expression for team accuracy.
31. The team (model plus human) beats the model in 4 of 5 tasks. It beats the better of its two
    members in only 2. Explain why those are different claims.
32. The fraud queue's bar is 15.7, against a reviewer ratio of 5.5. What should be done? What is
    usually done?
33. Break-even is at 0.921 model accuracy. What happens to a review process after a model
    upgrade? What in the pipeline signals it?
34. State {{eq:an-explanation-raises-confidence-faster-than-accuracy}}. Why does a plausible
    but wrong explanation lower *both* the catch rate and the override rate?
35. Why is an uncalibrated confidence score (one whose numbers do not match how often the model
    is really right) worse than no confidence score?
36. Sending the bottom 20% to review beats reviewing everything. Sending the bottom 5% does not.
    Why?
37. Perfect routing is worth 4.2 points and no more. What is the binding constraint (the limit
    that actually holds you back)? What moves it?
38. State {{eq:oversight-is-a-conjunction-of-preconditions}}. Which factor is the limit in five
    of six arrangements? Which one do organisations actually design for?
39. An appeal process has the best quality per item in the table. Why is it not the system's
    oversight?
40. Complete verification takes 16.0 minutes, against a 90-second budget. Why does a 30%
    increase in the budget buy nothing?
41. State {{eq:reviewers-bear-the-cost-of-rejecting-not-approving}}. Derive the 94% threshold.
42. Which two interventions move the threshold? What do they share that the other three lack?

## Assignment: an instrument audit

Take an AI system you are responsible for, or one you can inspect. Take a report about it that
someone actually reads. It could be a fairness review, a model card, a privacy assessment, a
compliance package or an oversight design. Write an audit of it with six sections.

**1. The question gap.** For every headline number in the report, write two lines. The first is
the question the instrument actually answers. The second is the question the reader believes it
answers. Mark every row where the two differ. This is the part's rule, applied to your own
documents. It usually takes about an hour.

**2. The fairness decision.** Compute your groups' base rates and score quality. Show the
conflict between the fairness criteria at your numbers. Say which criterion you are choosing,
and publish how badly the other two are broken. Then compute *token fertility* (how many tokens
the same text needs) across the languages you serve. Say whether that gap is larger than
anything in your fairness report.

**3. The second measurement.** Pick one of the part's three:

- Re-run the explanations with the input order swapped, and count how many change.
- Meter the total epsilon spent by every consumer of the data, not just the queries someone
  accounted for.
- Run a blind re-adjudication (have cases judged again by someone who cannot see the first
  decision), and estimate your reviewers' catch and override rates.

Each takes an afternoon. Report the gap between what you measured and what your current
documents say.

**4. The evidence inventory.** Map the eleven conformity obligations onto the artefacts you
already produce, and compute your coverage. Then, for each gap, check whether the facts
underneath still exist. Split the gap into a *cost* (evidence you can still produce, at a price)
and a *loss* (facts that are gone). Price both.

**5. The oversight arrangement.** Score every oversight arrangement in your system on four
things: authority, information, time and incentive. Multiply the four scores, then multiply
again by coverage. Find the smallest factor. Then time the checking steps for one item type
against your real SLA (the time you have promised to respond in). Compute what share of the
catchable errors your reviewers can actually reach.

**6. What you could not measure.** List every number this audit needed that you could not get.
As in the audits for {{part:22}} through {{part:26}}, this is the most valuable section. Here it
will usually be dominated by three things: the ratio of the cost of a harm to the cost of a
refusal, the risk classification, and your reviewers' real catch and override rates.

Length: eight to twelve pages, plus a spreadsheet.

## Challenge problems

**A. Finding out which fairness criterion you hold.**
{{eq:three-fairness-criteria-cannot-hold-together}} turns an argument into a decision, but it
does not make the decision for you. Design a process that draws the choice out of an
organisation. Use its incident history, the preferences revealed in past appeals, and the
relative cost of the two kinds of error. Run the process. Report which criterion the organisation
is currently behaving as though it holds.

**B. The faithfulness test battery.** {{ch:rai-interpretability}} shows that a swapped re-run
catches 62% of unfaithful explanations, against 4% for reading. Design a set of cheap
*perturbation tests* (small changes to the input that should or should not change the
explanation). Measure what share they catch together, per {{eq:coverage-is-a-union-not-a-sum}}.
Find the smallest set that reaches 90%.

**C. The full epsilon meter.** Build the accounting that turns 0.5 into 8,833.6. Track every
consumer of the sensitive dataset, including hyperparameter sweeps, ablations, dashboards and
analysts. Report what your real epsilon is. Report what it would cost to bring it under a value
you could publish.

**D. Manifest-only retention.** {{ch:rai-regulation}}'s {{sec:15-advanced-concepts}} proposes
keeping *manifests* (records of what data was used) and decisions, not the data itself. The aim
is to meet the evidence obligations and the deletion obligations at the same time. Specify such
a scheme concretely: what is kept, what is destroyed, and what ability to reproduce results you
give up. Then test it against both obligations.

**E. The oversight value of out-of-distribution failure.** Everything in {{ch:rai-oversight}}
prices a reviewer against *in-distribution* accuracy, that is, on the kinds of cases the model
was tested on. On a good model, that recommends removing the reviewer. Design an instrument
that measures what a reviewer adds on failures the evaluation set does not contain. Say honestly
whether it can be run before an incident happens.

**F. The whole-part residual.** Combine four numbers into one responsible-AI *residual* (the
risk left over) for one system: {{ch:rai-bias}}'s disparity floor, {{ch:rai-privacy}}'s
deletion completeness, {{ch:rai-regulation}}'s evidence coverage and {{ch:rai-oversight}}'s
effective oversight. Which term dominates? Does the ranking of remedies change when you optimise
them together instead of one at a time?

## Interview preparation

Practise these until your answer is a structure you can rebuild, not something you memorised.
Each line gives a claim you might hear, then the shape of a good reply.

1. "Our model is fair — we equalised the false-positive rates." — Ask which criterion. Then say
   what the theorem says the other two are doing.
2. "SHAP says income is the biggest driver." — Attribution versus intervention, then the 17.2.
3. "We give every user an explanation of their decision." — Which audience? Then 36%, then what
   the user can act on.
4. "We use differential privacy." — What epsilon? Then: who else queried the dataset?
5. "We honour deletion requests within thirty days." — Nine destinations, then the weights, then
   0.3231 against zero.
6. "We only train on data we have rights to." — What share has unresolved provenance (unclear
   origin), and when was that recorded?
7. "We're classified as limited risk." — Who read it that way? Then the step in cost, then get
   it in writing.
8. "Compliance is a separate workstream starting next quarter." — 62% is already done, and 5 of
   6 facts are expiring.
9. "A human reviews every decision." — Catch rate, override rate, and the model's odds of being
   right.
10. "We show reviewers the model's reasoning to help them." — Confidence 0.78, catch rate 0.19.
11. "Our reviewers reject 0.3% of items, so quality is high." — The 94% threshold, then who
    bears the cost of saying no.
12. "We have a named accountable executive." — Authority 0.99, product 0.0067.

The pattern across all twelve has three steps. **Name the question the instrument answers, ask
what the second measurement would show, and trace the constraint upstream to the decision that
was cheap when it was made.** That is the whole part in one sentence, and it is the question
worth having ready.
