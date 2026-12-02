---
id: part-05-assessment
status: final
---

## Knowledge Check

Answer these without looking anything up. Each question ends with the chapter
it comes from, so you know where to go back to if you get stuck.

**Honest evaluation**

1. A random split quietly assumes something about the rows of your data. Say
   what it assumes. Then give two ways real data breaks that assumption.
   ({{ch:mle-splits}})

2. Your data has an intraclass correlation of 0.4 across customers. (This
   measures how alike rows from the same customer are: 0 means not at all, 1
   means identical.) What does a random split do to your error estimate? What
   does it do to your confidence intervals? Answer both with numbers, not just
   words. ({{ch:mle-splits}})

3. One feature is a 14-day trailing mean (the average over the last 14 days).
   The label is only known 60 days later. How long must the embargo be? (The
   *embargo* is a gap you leave between training and test data.) Which of the
   two time limits is the one that decides the answer? ({{ch:mle-splits}})

4. Over six months, four people each checked a handful of models against the
   test set. Why is that a problem? Roughly how big is the problem?
   ({{ch:mle-splits}})

5. A split was correct when it was written, but now it leaks. Name how this
   happens and how you defend against it. ({{ch:mle-splits}})

**Search**

6. Why does random search beat grid search? Give the reason based on geometry
   (the shape of the search space), not a benchmark result. ({{ch:mle-hpo}})

7. How many random trials do you need for a 95% chance of landing in the top
   5% of a search space? What does that number depend on, and what does it
   not depend on? ({{ch:mle-hpo}})

8. In *successive halving*, you start many trials, keep the best half, give
   them more budget, and repeat. Each round is called a *rung*. Explain why
   every rung costs the same, and what you gain from that. ({{ch:mle-hpo}})

9. A colleague says their speed-up came from Bayesian optimisation (a search
   that uses past results to choose the next trial). What question do you ask
   them? What did the measurement in {{ch:mle-hpo}} actually find?

10. Why is the best score from a 2,000-trial search not an estimate of
    anything? What one extra step fixes this? ({{ch:mle-hpo}})

**Pipelines**

11. Name the four causes of training/serving skew (when the model sees
    different data in real use than in training). Which one does a shared
    feature definition remove? Which ones are left? ({{ch:mle-pipelines}})

12. What is the difference between *event time* (when something happened) and
    *availability time* (when your system could first know about it)? Why does
    this matter for an as-of join, which matches each row to the latest data
    known at that moment? ({{ch:mle-pipelines}})

13. Your five cross-validation folds all give very similar scores. Why does
    that not prove your join is correct? ({{ch:mle-pipelines}})

14. A scaler fitted on all the data leaks $O(1/n)$; a target encoder leaks
    $O(1)$. In plain words: the scaler's leak shrinks as you get more rows,
    but the target encoder's leak does not. Explain why the two differ, and
    say what decides which case you are in. ({{ch:mle-pipelines}})

**Reproducibility**

15. Explain the difference between *experiment tracking* (writing down what
    you ran) and *reproducibility* (being able to run it again and get the
    same result). Give a situation where a team clearly has one but not the
    other. ({{ch:mle-reproducibility}})

16. Why is one global seed (a single random-number starting point for
    everything) not enough? What do you use instead?
    ({{ch:mle-reproducibility}})

17. Floating-point nondeterminism (tiny run-to-run differences in computer
    arithmetic) was described as a tie-breaking mechanism, not a perturbation
    mechanism. Explain what that means, and what the measurement showed.
    ({{ch:mle-reproducibility}})

18. Which level of reproducibility would you aim for with a credit model (one
    that decides who gets a loan)? What does reaching it cost?
    ({{ch:mle-reproducibility}})

19. Which number makes a reported improvement meaningful? How do you get that
    number? ({{ch:mle-reproducibility}})

**Deployment and monitoring**

20. Name six things a registry entry must carry besides the model weights. Say
    which one people most often leave out. ({{ch:mle-registry}})

21. Why do you test for *non-inferiority* ("the new model is not worse by more
    than a margin") rather than *superiority* ("the new model is better")?
    Where should the margin come from? ({{ch:mle-registry}})

22. The ML Test Score combines its parts by taking the minimum, not the
    average. Describe the way systems fail that justifies this.
    ({{ch:mle-registry}})

23. A *canary* (a new model given a small share of real traffic first) has
    served 1% of traffic for an hour. The conversion rate looks unchanged.
    What have you actually learned? ({{ch:mle-registry}})

24. Give three effects of a prediction that a rollback (switching back to the
    old model) does not undo. ({{ch:mle-registry}})

25. There are three kinds of shift: covariate shift (the inputs change), label
    shift (how common each answer is changes) and concept drift (the link
    between inputs and answers changes). Which one cannot be seen by watching
    the inputs, and why? ({{ch:mle-drift}})

26. Why must the conjunction alert (an alert that needs two signals together)
    be asymmetric, treating the two signals differently? ({{ch:mle-drift}})

27. You test thirty features every day at $\alpha = 0.05$ (a 5% false-alarm
    chance per test). How often does a completely stable system raise an
    alert? What is the one-line fix? ({{ch:mle-drift}})

28. In the measurement, the usual PSI threshold of 0.25 never fired — not on
    stable data, and not on a real shift either. (PSI, the population
    stability index, scores how much a distribution has moved.) What does that
    tell you? What should you do instead? ({{ch:mle-drift}})

29. Your monitor fires. Name five possible responses, and say when each one is
    the right choice. ({{ch:mle-drift}})

30. Why is retraining not automatically the right response to drift?
    ({{ch:mle-drift}})

## Practical Assignment

**Take a model you have already built and make it ready to deploy.**

Use anything from Part IV's assignment, or any model of your own. The goal is
not to make the model better. The goal is to build everything around it that
Part IV left out.

**What you hand in: a repository and a one-page operations note.**

*Part 1 — an honest number.*

1. Find the grouping and time structure in your data (for example, many rows
   per customer, or rows spread over months). Write the split as a function.
   Give it an assertion layer: checks that confirm its own rules hold. Break
   one rule on purpose and show the assertion catching it.
2. Estimate the intraclass correlation across your grouping variable. Report
   the *effective sample size* (how many truly independent rows your data is
   worth). Report how much too narrow your naive confidence intervals were.
3. Set up a holdout set with a ledger, a written log of every time you look at
   it. At the end of the assignment, report $K_{\text{total}}$ (the total
   number of looks) and the optimism correction it implies, that is, how much
   you should knock off your score for looking that often.

*Part 2 — a search you can defend.*

4. Define your search space with each scale stated clearly. For every log
   scale, give a one-sentence reason why that setting should be searched on a
   log scale.
5. Run the search twice at the same budget: once with a pruner (which stops
   bad trials early) and once without. Report the best score and the total
   compute for both.
6. Apply a stopping rule based on the standard error you measured between
   folds. Say at which trial it would have told you to stop.
7. Test the winning settings again on a fresh split. Report both numbers.

*Part 3 — a pipeline that cannot lie.*

8. Write your feature code once. Call that same code from a batch path (many
   rows at once, for training) and a single-row path (one request at a time,
   for serving). Add a parity test that fails if the two disagree.
9. If your data has any time structure, build an as-of join using availability
   timestamps. Report the staleness distribution: how old each value was when
   it was used.
10. Add a *contract*, a check that compares each new batch with a reference on
    schema (the column names and types), value ranges, null rates and row
    counts. Feed it four batches you broke on purpose, and show it catching
    each one.

*Part 4 — a run you can rebuild.*

11. Record everything about the run: the code commit (with a check that there
    were no uncommitted changes), a content hash (a fingerprint) of every input
    file, the software environment, the full configuration including default
    values, and a separate seed for each component.
12. Measure how much your pipeline's result varies from run to run, over at
    least ten seeds. Write it down. Use it every time you later report a
    difference between two models.
13. Write a verifier: a script that re-checks the record and refuses to go on
    if anything no longer matches. Show it refusing after you add one row to
    your input data.

*Part 5 — the handoff and the aftermath.*

14. Write a registry entry with everything listed in {{eq:registry-entry}}.
    Include evaluation on at least three slices (subgroups of the data) that
    you chose before you looked at the results.
15. Build a promotion gate (the checks a model must pass before it goes live)
    with at least six checks. Derive the non-inferiority margin from the noise
    you measured. Run the gate on three candidate models. At least one must
    fail for a reason other than the overall score.
16. Build a monitor. Set its thresholds from a stable period so that you hit a
    stated false-alarm rate. Give it an asymmetric alerting rule, and
    *hysteresis* (it needs a clear return to normal before it switches the
    alarm off, so it does not flicker). Simulate at least three kinds of
    incident and report what each rule catches.

*Part 6 — the operations note.*

One page, written for whoever is on call when something breaks. Cover: what
the model does; what it must not be used for; what each alert means; what to do
about each one; and how to roll back. If it takes more than a page, the system
is too complicated.

**Marking yourself honestly:** you pass if someone else could take your
repository, retrain the model, check they got the same thing, deploy it behind
the gate, and know what to do when it sends an alert — all without asking you
anything.

## Advanced Challenge

**Build a skew detector that finds a bug nobody planted.**

Every measurement in this part used a bug that was built in on purpose. That is
the easy case, because you knew what to look for. The hard version is finding
a bug you did not plant yourself.

1. **Log both sides for comparison.** Take any real system you can get into:
   your own project, an open-source ML repository, or a public pipeline. For a
   sample of decisions, log the feature values that the training path computed
   and the values that the serving path computed. Store them together under the
   decision's id.

2. **Build the comparison.** Report how often each feature disagrees, the
   spread of the relative differences, and how stale (old) each value was. Set
   a tolerance, the amount of difference you will accept, and justify it.

3. **Hunt for time travel in particular.** For every feature that has a
   timestamp, check that the value used was available strictly before the
   decision was made. Report any feature where you cannot do this check. "We
   do not record availability time" is itself a finding.

4. **Estimate what a leak would be worth.** For each feature, measure how much
   the validation score would change if the feature were computed from one day
   later. That tells you how sensitive your pipeline is to a one-day timestamp
   mistake. It also tells you which joins deserve a closer look.

5. **Write it up as an incident report** for a bug that has not happened yet.
   Say what would break, how you would notice, how long it would take to spot,
   and what it would cost per day while unnoticed. Use the incident-cost
   arithmetic from {{ch:mle-registry}}.

**Stretch:** repeat step 4 for staleness instead of time travel. Produce a
list of features ranked by how much a one-hour cache delay would cost. That
ranking is what you need to decide which features need a real-time path and
which do not. In other words, it answers the feature-store question of
{{ch:mle-pipelines}} (should we adopt one?) with evidence instead of hope.

## Interview Preparation

These are the questions people really get asked about this material, and what
a strong answer contains.

**"How would you split this data?"**

This is almost always asked with a dataset that has a hidden group structure.
A strong answer starts by asking what one row represents. Next it asks what
production will look like. Only then does it suggest a split. Saying you would
*estimate* the intraclass correlation, instead of guessing it, marks you out as
someone who has done this for real. Mentioning the embargo for data with a
time structure is a bonus that few candidates offer.

**"Your validation AUC is 0.94 and production is 0.71. What happened?"**

This is the single most common ML engineering interview question. (AUC is a
score from 0.5, a coin flip, to 1, perfect.) A strong answer is a ranked list,
not a guess:

- first, leakage in the features or joins, because it is the most common;
- then a split that was not honest for this data;
- then training/serving skew;
- then distribution shift;
- then selection optimism from a wide search (the best of many tries looks
  better than it is).

Saying which one you would check first, *and why it comes first*, matters more
than how long your list is.

**"How do you tune hyperparameters?"**

Weak answer: "grid search" or "Optuna". Strong answer: random or model-based
sampling, with a pruner; log scales for anything that acts by multiplying; a
budget fixed in advance; a stopping rule based on the standard error between
folds; and a final re-test of the winner on a fresh split. If you can add that
the pruner and the sampler are separate parts that each contribute about as
much, you show that you have measured this, not just read about it.

**"What is training/serving skew and how do you prevent it?"**

The trap is to answer "use a feature store". The strong answer names the four
causes. It says that a shared feature definition fixes exactly one of them. It
then describes the parity test that would catch the others. Point-in-time
correctness using availability timestamps is the detail that shows real depth.

**"How do you know a model is reproducible?"**

Weak answer: "we set a seed." Strong answer: explain the difference between
tracking and reproducibility; name what the run record must contain; and say
that you *measure* run-to-run variance rather than assuming results never
change. If asked how far you would go, the right answer is a question back:
what happens if we cannot reproduce it?

**"What goes in a model registry?"**

A strong answer starts with "the pipeline", because that is what people
forget. It also includes evaluation on each slice and the output contract (what
the model promises to return). If you can say why the gate should require
non-inferiority rather than superiority, and where the margin comes from, your
answer stands out.

**"How would you monitor this model in production?"**

This question separates people who have *run* a model in production from people
who have only trained one. First, ask when the labels arrive. It is the first
question to ask, and most candidates never ask it. Then cover: the input
distribution; the prediction distribution; a proxy measure you have checked
against the real one; and the true metric when it finally arrives. Then give
the alerting rule, and the reason it must be asymmetric. Then say what each
alert means and what you would do about it.

**"When would you retrain?"**

The trap is "when drift is detected". The strong answer separates the causes.
A broken pipeline must be fixed at its source, because retraining would just
teach the model the bug. A real change in the world does justify a retrain.
Either way, the retrained model is only a candidate, and it must pass the same
gate. Mentioning scheduled retraining, as a way to keep the retraining path in
working order, shows real operational experience.

**"Your monitoring alerts three times a week and the model has always been
fine. What do you do?"**

This is not a question about thresholds, and answering it as one is the trap.
The strong answer diagnoses first. Are these artefacts of running many tests at
once? Is the drift real but harmless? Does the alert rule have no link at all
to anything downstream that matters? Then it proposes the conjunction alert. It
notes that raising the threshold just swaps false alarms for missed problems,
one for one, while the conjunction does not.

**Two questions worth preparing. They are rarely asked, but they make you
stand out:**

*"What is the run-to-run variance of your pipeline?"* — almost nobody has
measured it, yet every improvement they report depends on it.

*"How many times has your test set been evaluated?"* — the answer is almost
always "I don't know". Knowing that you *should* know is the point.
