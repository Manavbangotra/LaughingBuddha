---
id: part-03-assessment
status: final
---

## How to use this

Part III is about not being fooled. So this assessment cares more about
finding errors than about producing results. The assignment asks you to break
a pipeline (a chain of data-processing steps) that someone else wrote. The
challenge asks you to make a causal claim ("this causes that") from
observational data, meaning data you watched rather than an experiment you ran.
Then it asks you to say honestly how much you believe your own claim.

---

## Knowledge Check

Twenty questions.

1. What is the single most valuable thing to know about a dataset? Why is that
   thing not stored in the dataset itself? [{{ch:ds-what-it-is}}]

2. Explain the difference between data drift (the inputs change) and concept
   drift (the link between inputs and outcome changes). Which one is harder to
   detect, and why? [{{ch:ds-what-it-is}}]

3. Selection bias does not shrink when you collect a bigger sample. Explain
   why, using {{eq:selection-bias-magnitude}}. [{{ch:ds-collection}}]

4. You have 2 million events from 40,000 users. Why is that not 2 million
   independent observations? Roughly how wrong are your confidence intervals
   as a result? [{{ch:ds-collection}}]

5. Schema drift means the structure of incoming data changes over time. Which
   kinds of schema drift are dangerous, and what makes them dangerous?
   [{{ch:ds-collection}}]

6. Sort missing data into MCAR, MAR and MNAR (the three types of
   "missingness"). Which of these can you tell apart using the data alone?
   [{{ch:ds-cleaning}}]

7. Mean-imputing 30% of a variable means filling its gaps with the average.
   By what factor does that weaken (attenuate) its correlations?
   [{{ch:ds-cleaning}}]

8. The z-score rule flags values far from the mean. Why does it fail to detect
   outliers when there are several of them? [{{ch:ds-cleaning}}]

9. Give three things a single histogram can tell you. [{{ch:ds-eda}}]

10. A feature has Pearson correlation 0.01 and Spearman correlation 0.02 with
    the target, but high mutual information with it. What is going on? What
    would a screen that keeps only correlated features do with it?
    [{{ch:ds-eda}}]

11. State the fundamental problem of causal inference. [{{ch:ds-causation}}]

12. Why does randomisation work even for confounders (hidden common causes)
    that you have not measured? [{{ch:ds-causation}}]

13. In Simpson's paradox, which answer is correct, the pooled one or the
    subgroup one? What decides it? [{{ch:ds-causation}}]

14. What is a collider, and what happens if you adjust for one?
    [{{ch:ds-causation}}]

15. Why must the randomisation unit (what you assign to groups, such as a user)
    be the same as the analysis unit (what you count)? [{{ch:ds-experiments}}]

16. Explain why peeking (checking results again and again before the test
    ends) raises the false-positive rate. Is each individual test still valid?
    [{{ch:ds-experiments}}]

17. Target encoding replaces a category with the average outcome for that
    category. Why must it be computed out of fold during training, but not at
    prediction time? [{{ch:ds-feature-eng}}]

18. Name the four leakage mechanisms, and give an example of each.
    [{{ch:ds-leakage}}]

19. Why does precision depend on the base rate (how common positives are),
    while sensitivity does not? What does that mean for deploying a model in a
    new market? [{{ch:ds-leakage}}]

20. Why is random k-fold cross-validation invalid for time series, and what do
    you use instead? [{{ch:ds-timeseries}}]

**Bonus.** Why can you not apply the SVD (singular value decomposition)
directly to a ratings matrix? And why does the feedback loop mean that offline
evaluation favours the incumbent model, the one already running?
[{{ch:ds-recsys}}]

---

## Practical Assignment

### Audit a pipeline, then rebuild it

You get an end-to-end analysis with defects planted in it. Either someone
gives it to you, or you write it yourself, hand it to a colleague, and get it
back. Your job is to find every defect, write each one up, and produce a
corrected version whose numbers you can defend.

**Part 1 — Build the flawed version (or use one you are given).**

Write a churn analysis (an analysis of which customers leave). It must contain
at least eight of the following defects. Do not mark where they are:

- a feature that is only filled in after the outcome happens
- a rolling feature computed without shifting, so it includes the current row
- a scaler or imputer fitted before the train/test split
- feature selection done on the full dataset
- a random split on data where the same users appear many times
- a random split on data that is ordered in time
- target encoding computed in-fold
- oversampling applied before splitting
- a join that inflates the row count
- a correlation reported as if it were a causal effect
- a comparison that flips direction when you break it into subgroups
- accuracy reported on a 2% positive rate

**Part 2 — Audit it.** Write a findings report with one row per defect. Each
row gives the mechanism, how you detected it, how severe it is, and your
estimate of how much it moves the headline number. Use the checks from
{{ch:ds-leakage}}, cheapest first. Include the shuffled-target test, where you
scramble the target and check that the model's score collapses to chance.

**Part 3 — Rebuild it correctly.**

- Checked data loading with a data contract, a written agreement about what
  the data must look like ({{ch:ds-collection}}).
- Cleaning done as a fitted transformation, with a written reason for every
  decision ({{ch:ds-cleaning}}).
- A systematic EDA (exploratory data analysis) pass, with findings ranked by
  how serious they are ({{ch:ds-eda}}).
- Features that will exist at prediction time, with target encoding done out
  of fold ({{ch:ds-feature-eng}}).
- Validation that respects groups and time order ({{ch:ds-leakage}},
  {{ch:ds-timeseries}}).
- Metrics that suit the class balance, with confidence intervals
  ({{ch:math-inference}}).
- Every causal statement either backed by randomisation or clearly labelled as
  only an association ({{ch:ds-causation}}).

**Part 4 — Report the difference.** Give the headline number before and after.
Then explain which specific defects caused the gap. This is the deliverable.
It is not the model. It is a defensible account of why the first number was
wrong.

**Acceptance criteria**

- Every planted defect found, with its mechanism named.
- The shuffled-target test gives chance-level performance on the corrected
  pipeline.
- Row counts checked with assertions before and after every join.
- No causal language attached to an observational estimate.
- A written statement of what the corrected analysis *cannot* conclude.

---

## Advanced Challenge

### Make a causal claim from observational data, and say how much you believe it

Pick a dataset where a randomised experiment is impossible. It could be a
public dataset, or logs from a system you know. Try to estimate a causal
effect from it.

**Part A — Draw the causal graph first.** Before you touch the data, write
down what you believe causes what. For every covariate (extra variable) you
have, decide which kind it is: a confounder, a mediator, a collider, or a
predictor of the outcome only ({{tbl:adjustment-rules}}). Choose an adjustment
set, the variables you will control for, and write down why.

**Part B — Estimate.** Produce three estimates: a naive one, a stratified one
(computed within subgroups), and a regression-adjusted one. Where they
disagree, explain which assumption causes the difference.

**Part C — Attack your own estimate.** Go through each threat below. Either
rule it out with an argument, or state that you cannot:

- an unmeasured confounder;
- reverse causation (Y actually causes X);
- a collider inside your adjustment set;
- selection into the sample;
- a Simpson reversal on a variable you did not consider.

**Part D — Bound the damage.** Use {{eq:confounding-bias}} to work out how
strong an unmeasured confounder would have to be to explain away your whole
effect. State that number. It is the single most informative sentence in the
analysis. It is what separates an observational claim you can defend from one
you cannot.

In plain words: you are saying "for my result to be fake, a hidden factor
would need to be this strong". The reader can then judge whether such a
factor is likely.

**Part E — Say what would settle it.** Design the experiment that would
answer the question properly. Include the randomisation unit, the sample size
and the duration ({{ch:ds-experiments}}). State what it would cost.

**Deliverable.** A report whose conclusion is calibrated, meaning its
confidence matches the evidence. Not "X causes Y". Instead: "the association
is this large, it survives adjustment for these variables, and an unmeasured
confounder of this strength would be needed to explain it away."

---

## Interview Preparation

### Junior

1. What is the difference between correlation and causation?
2. How do you handle missing values?
3. What is an outlier, and what should you do about one?
4. What is A/B testing, and why do you randomise?
5. Why is accuracy a bad metric for rare events?
6. What is data leakage?
7. Why can you not use random cross-validation on time series?

### Mid-level

8. Explain Simpson's paradox, and how you would decide which answer to report.
9. A colleague's model has 0.99 AUC (area under the ROC curve, where 1.0 is
   perfect). What do you check?
10. When should you adjust for a variable, and when should you not?
11. Explain why peeking at an experiment raises the false-positive rate.
12. How would you target-encode a high-cardinality column (one with very many
    distinct values) safely?
13. Your test shows a 2% conversion lift and 300 ms of extra latency (delay).
    What now?
14. Explain the difference between MCAR, MAR and MNAR, and why it matters.
15. What is training-serving skew (features computed differently in training
    and in live use), and how do you prevent it?

### Senior

16. Design an experiment for a two-sided marketplace (for example, buyers and
    sellers). What breaks?
17. You have 10 million rows from 50,000 users. How many independent
    observations do you have, and what does that do to your intervals?
18. How would you detect leakage in a pipeline you did not write?
19. How would you decide whether an observational estimate is good enough to
    act on?
20. Explain the recommender feedback loop and what it means for evaluation.
21. Your model's offline metrics improved, but the A/B test was flat. Give four
    explanations, and say how you would tell them apart.
22. When is more data not the answer?

### Systems and judgement

23. An agent produces a complete analysis in thirty seconds. What do you check
    before you believe it, and in what order?
24. A stakeholder wants to act on a correlation you think is confounded. How do
    you handle it?
25. You inherit a churn model running in production with no documentation.
    Describe your first week.

---

## Before moving on

You are ready for {{part:4}} when you can do all of these without looking
anything up:

- Ask the right questions about where a dataset came from (its provenance)
  before you analyse it.
- Justify every cleaning decision, and implement it as a fitted
  transformation.
- Run a systematic EDA and rank what it finds.
- Build an example of Simpson's paradox, and explain why the data alone cannot
  settle it.
- Decide what to adjust for using a causal graph, not using correlations.
- Design and analyse an experiment without peeking, using the right unit.
- Find leakage in a pipeline you do not know, including with the
  shuffled-target test.
- Validate a time-ordered model without training on the future.

{{part:4}} builds models on the data this part prepared. It assumes you can
tell whether the number that comes out means anything.
