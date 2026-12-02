---
id: part-25-assessment
status: draft
---

## How to use this

This assessment has four sections. The knowledge check takes about ninety minutes.

The assignment is an **instrument audit**. An *instrument* is any number or test you use to
judge a system. This part's main rule was that every metric is a decision rule with built-in
assumptions. The most common finding is that a number everyone trusts is precise, but about a
different question. The challenge problems are open-ended. The interview section is what to
practise saying out loud.

No answers are provided. You can answer every question from the chapters.

## Knowledge check

**Why evaluating AI is hard**

1. Take a smooth curve that shows a skill improving steadily. Raise it to the power $k$. Show
   that the result looks like a sudden threshold. Say what decides where that threshold sits.
2. State {{eq:metric-choice-manufactures-the-finding}}. The same skill seems to "emerge"
   (appear suddenly) at 3B with a two-token answer, and at 20B with a twelve-token one. What
   changed?
3. Why can a metric that reads zero not support a funding decision? Give the extrapolation
   numbers (what you get by stretching the trend forward).
4. A metric that compares each output to a single reference answer marks 99.4% of correct
   summaries as wrong. Derive that figure from the size of the acceptable-answer space (the set
   of all answers a person would accept as correct).
5. State {{eq:reference-scoring-penalises-valid-answers}}. Why does adding more reference
   answers not fix the problem? For which tasks does it fix it?
6. Execution-based grading runs the output (for example, the code) and checks what it does. Why
   does this avoid the problem completely? What does a test do that a reference does not?
7. Human annotators (the people who label the data) agree with each other 81% of the time.
   At that level, what is the highest correlation any metric can have with true quality?
   Derive it and state {{eq:agreement-caps-measurable-quality}}.

**Classical metrics revisited**

8. What cost ratio between the two kinds of mistake does F1 quietly assume? How would you
   recover it for your own score distribution?
9. At a 40:1 business cost ratio, following F1's threshold costs 141% more than the best
   threshold. Where exactly is the loss?
10. Why is F1's advice worst on *balanced* problems, where both classes are about equally
    common? Explain the mechanism.
11. AUC is a single number that summarises how well a model ranks positives above negatives.
    Build two models with identical AUC that differ by 2.3× in precision at a fixed recall.
    What difference in their shape produces this?
12. State {{eq:calibration-is-required-for-decisions}}. A model is *calibrated* when its
    stated probabilities match how often things really happen. Why can AUC not detect a model
    that is badly calibrated?
13. Recalibration is a monotone map: it changes the scores but never swaps their order. What
    does that guarantee stays the same, and what does it change?

**Benchmarks and their limits**

14. Contamination means test questions leaked into the training data. It inflates scores (makes
    them too high) and compresses gaps (makes models look closer together than they are).
    Which of those two effects can you correct for, and why?
15. State {{eq:headroom-sets-benchmark-lifespan}}. *Headroom* is the room left between current
    scores and the top. Why does making a benchmark bigger not make it last longer?
16. The same benchmark stays useful for 18 years for rough comparisons, but for only 2 for
    tracking progress between model generations. Explain.
17. A scenario scores 0.470 and has closed −23% of its headroom. What does that mean? Which
    two numbers did you need to be able to say it?
18. Two models tie on an aggregate (combined) gain. Give three summaries of the same pair
    that disagree.
19. Why does optimising (pushing up) the combined score of a benchmark suite reward polishing
    small things rather than real progress? State the Goodhart mechanism: when a measure
    becomes a target, it stops being a good measure.
20. What was {{cite:liang2022helm}}'s 17.9% measuring? Why does it make most published
    comparisons from that period unreliable?

**Human evaluation**

21. Why does label error act like random noise in a survey, but like a systematic bias in an
    evaluation set?
22. Derive the gap compression $(1-2e)$. Here the gap is the true difference between two
    systems, and it shrinks by this factor. Compute it at $e = 0.14$.
23. State {{eq:budget-splits-between-items-and-annotators}}. Redundancy means having several
    people label the same item. Show that redundancy never reduces the total labelling you
    need to detect a difference.
24. Under what constraint do you have to use redundant annotation? What does it convert into
    what?
25. Split annotator disagreement into its four sources. Rank the fixes by how much they pay
    back for the effort.
26. Why does shuffling the order in which items are shown *lower* the measured agreement? Why
    is that an improvement?
27. A *double-labelled pilot* is a small trial run where two people label every item. What two
    things does it produce that nothing else in the process produces?

**LLM-as-a-judge**

28. An LLM used as a judge agrees with humans 82% of the time. What is the strongest claim
    that number supports?
29. *Position bias* means the judge prefers whichever answer it sees first (or second).
    Express position bias in quality-equivalent units, that is, as an amount of real quality
    difference. What share of candidate pairs does a 0.06 advantage decide?
30. The both-orders protocol asks the judge twice, with the answers swapped. It raises accuracy
    from 74.6% to 88.7% and refuses to decide on 36% of pairs. Where does the gain come from?
    What happens if you force a decision on the ties?
31. State {{eq:self-preference-distorts-the-ranking}}. *Self-preference* is a judge favouring
    answers written by its own model. Why does the size of the effect that matters keep
    getting smaller?
32. Why does an ensemble of five samples from one model not fix self-preference?
33. State {{eq:optimising-against-a-judge-diverges}}. Why does the judge's agreement rate with
    humans not limit how far the optimisation loop drifts away from real quality?
34. Why does producing more variants per round not improve the ratio?

**RAG evaluation**

35. RAG (retrieval-augmented generation) means the model first fetches documents, then writes
    an answer from them. Write end-to-end RAG accuracy as a product of terms. Which term has
    no standard metric?
36. Recall@k is the share of needed documents found in the top k results. Why is one point of
    recall@k worth 0.377 points of end-to-end accuracy, rather than one full point?
37. Give a change that lowers recall but improves the product. Why would a team that only
    ships when recall goes up reject it?
38. Faithfulness (the answer sticks to the retrieved text) is 0.734, and usefulness (the
    answer helps the user) is 0.627. Which quadrant does the gap fall in? What is the user
    experiencing?
39. State {{eq:faithfulness-and-usefulness-are-different-axes}}. Why can improving
    faithfulness not raise the ceiling on usefulness?
40. Measured faithfulness went up after a change to chunking (how documents are cut into
    pieces). What really happened, and what will the team wrongly conclude?
41. {{cite:barnett2024sevenfailures}} lists seven points where RAG fails. How many instruments
    do you need to pinpoint them? How many of them can a single end-to-end score tell apart?

**Agent evaluation**

42. An agent succeeds 58% of the time on a single run, but its pass^8 is 27%. (Pass^8 is the
    chance it succeeds on all eight of eight tries.) Reconcile the two numbers. What does the
    gap measure?
43. Two changes both raise pass^1 by +0.035. One raises pass^8 by +0.005 and the other by
    +0.055. What is the real difference between the two changes?
44. Why does an unconditional retry budget spend most of its attempts on tasks that will not
    respond?
45. Why is a *fast* failure a better signal to retry than a slow one?
46. State {{eq:outcome-evaluation-credits-lucky-trajectories}}. Outcome scoring only looks at
    the end result. In which two directions is it wrong? Why do the two errors not cancel out?
47. Trajectory matching compares the agent's steps to a fixed list of expected steps. Why does
    it fail even worse than matching a single answer to a reference?
48. An *invariant* is a rule that must hold whatever path the agent takes. What separates a
    sound invariant from a trajectory matcher in disguise?

**Building a framework, and online evaluation**

49. Nine instruments have coverages that add up to 1.827, yet together they cover only 0.956.
    Why? What does that mean for planning?
50. Why is the best portfolio of instruments, at a realistic budget, 100% reference-free
    (using no reference answers at all)?
51. State {{eq:gate-placement-is-set-by-cost-times-escape}}. A *gate* is a check that can
    block a release. Why is "put it as early as possible" wrong for an expensive check?
52. Derive a gate's blocking threshold. Why does adding an early gate lower the threshold of
    every later gate?
53. Why is the outcome metric (the thing you really care about) always the slowest experiment
    you can run?
54. A *proxy* is a quick stand-in metric. Why does running an experiment longer on a proxy
    with low correlation to the outcome not reduce the decision error?
55. Twelve metrics tracked across forty releases give 18 false alarms per quarter. What is the
    fix that is not a statistical correction?
56. State {{eq:a-gate-is-useless-if-mde-exceeds-tolerance}}. The MDE (minimum detectable
    effect) is the smallest change a gate can reliably notice. Why can you not spot this
    problem by looking at a gate's history of outputs?

## Assignment: an instrument audit

Pick an AI system whose evaluation you run or can inspect. Write an audit with six sections.

**1. The instrument inventory.** List every number your team looks at to decide whether the
system is good. For each one, write one sentence saying what it is *exactly* about. Follow
{{part:25}}'s organising table. Then mark every row where that is different from what the
number is used to decide.

**2. The four missing measurements.** Estimate these four things from your own system:

- the size of the acceptable-answer space $|A|$ for your most important task (how many
  different answers would count as correct);
- how often your annotators agree, and the metric ceiling that agreement implies;
- your judge's position advantage, in quality-equivalent units;
- your utilisation term if you use retrieval (how well the model uses the documents it
  fetched).

Each one takes about an afternoon. Say which of the four you already knew.

**3. The compression audit.** Look at each comparison your team makes, such as model against
model or release against release. For each, find which of {{part:25}}'s four compression
mechanisms applies, and estimate its factor. (A compression mechanism shrinks the visible
difference between two systems.) Multiply the factors together. That result tells you how much
of a real difference your measurements can actually see.

**4. The portfolio.** Draw a matrix: instruments down one side, failure classes across the top.
Compute the union coverage, meaning the share of failures caught by at least one instrument.
Run the greedy build on your own costs (adding, one at a time, the instrument with the most
new coverage per unit cost). Compare that order with the order you actually built in. Name the
instruments you own that the greedy build would not have chosen.

**5. The capability check.** For every gate that can block a release, compute two numbers: its
minimum detectable effect and its stated tolerance (the largest drop you are willing to
accept). If no tolerance is stated, say so. That missing number is itself the finding. Report
how many of your gates are capable, meaning they can detect a drop as small as the tolerance.

**6. What you could not measure.** List every quantity this audit needed that you could not get.
As in the audits for {{part:22}} through {{part:24}}, this is the most valuable section. Here it
will usually be dominated by $|A|$ and by the tolerance.

Length: six to ten pages, plus a spreadsheet.

## Challenge problems

**A. One compression, four mechanisms.** Four results each multiply a true difference by a
factor below one, so the difference you see is smaller than the real one. They are
{{eq:contamination-inflates-and-flattens}},
{{eq:budget-splits-between-items-and-annotators}}'s $(1-2e)$,
{{eq:position-advantage-decides-close-pairs}} and
{{eq:a-fast-proxy-buys-speed-with-decision-error}}. Write one general formula that covers them.
Derive each of the four as a special case. Then work out whether the factors simply multiply
when several mechanisms happen at once, as they do in every real evaluation.

**B. Measuring $|A|$.** Design a protocol that estimates the size of the acceptable-answer space
for a task, and work out what it costs. Use independent double-writing: two people write answers
separately, and you see how often they overlap. Include how to handle answers that are not all
equally likely. Run it on one of your tasks and report the number. As far as this book could
find, nobody has published this number for any production task.

**C. The correlated portfolio.** {{ch:ev-framework}} assumes each instrument catches failures
independently of the others. In practice, instruments that all inspect the text tend to catch
the same failures. Model realistic correlation between them and redo the greedy build. Which
additions are still worth it? How much flatter does the coverage curve become?

**D. Judge correlation decay.** {{ch:ev-online}} argues that once a proxy becomes something you
optimise, its correlation with the real outcome decays. It decays at
{{eq:optimising-against-a-judge-diverges}}'s rate. Model this decay. Find how long the proxy
stays the cheapest good choice. Then design a schedule for re-checking the correlation that
does not need the expensive experiment the proxy was meant to replace.

**E. The stated tolerance.** {{ch:ev-online}} finds that you cannot do the MDE check without a
stated tolerance. It also finds the tolerance is usually never stated, because stating it means
making a decision nobody wants to make. Design a process that draws the tolerance out of people.
You could use incident history, what people would be willing to pay, or what past rollbacks
reveal about real preferences. Test your process on three metrics.

**F. The whole-part portfolio.** Combine three ideas: {{ch:ev-framework}}'s coverage model,
{{ch:ev-online}}'s capability check, and {{ch:ops-lifecycle}}'s period (how long one round of
the improvement loop takes). Find the evaluation programme that catches the most defects while
staying within a budget *and* keeping the loop period under a limit. Which instruments does the
period limit remove that the budget limit does not?

## Interview preparation

Practise these until your answer is a structure, not a memory. Each line gives a claim you
might hear, then the outline of a good reply.

1. "This capability emerged at 20B parameters." — Ask how long the answer is. Then measure
   again with a continuous score instead of right-or-wrong.
2. "Our model scores 72% on the benchmark." — Ask for the expert baseline and the non-expert
   baseline. Then ask how much of the headroom has been closed.
3. "Our F1 improved by 3 points." — Ask what cost ratio F1 assumes, and whether it matches
   yours.
4. "Two models have the same AUC." — Point out that their curves may cross. Then ask for
   precision at the recall you have committed to.
5. "Our annotators only agree 76% of the time." — Fix the guideline first, the way items are
   presented second, and the people last. Report the ambiguity floor (the disagreement that
   no fix can remove).
6. "Our judge agrees with humans 82% of the time." — Ask: compared with what rate of agreement
   between humans?
7. "Our judge score improved 15% over six months." — Check for answer length, self-preference,
   and how often humans spot-check the judge.
8. "Recall@k went from 0.78 to 0.92 and nothing changed." — Ask about utilisation. Then explain
   the 0.377.
9. "Our faithfulness is 0.95." — Ask faithful to what, and whether the retrieved context had
   enough information.
10. "The agent succeeds on 60% of tasks." — Ask for pass^k. Then ask how success is spread
    across types of task.
11. "The A/B test on click-through says ship." — Ask how well click-through correlates with the
    real outcome. Then ask about the decision error.
12. "Our regression gate has passed every release for a year." — Compare its MDE with the
    tolerance.

All twelve follow one pattern: **name what the instrument is exactly about, name what the
decision needs, and measure the gap.** That one sentence sums up this whole part. It is the
question worth having ready.
