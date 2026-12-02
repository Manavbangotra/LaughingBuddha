---
id: part-20-assessment
status: final
---

## How to use this

This assessment has four sections. The knowledge check takes about ninety minutes.
The assignment is an **audit of a real analysis** — a careful check of work already
done. That is because most of this part's findings are things you can measure on
analyses you have already finished. The challenge problems are open-ended, with no
single right answer. The interview section lists questions to practise answering
out loud.

No answers are given. You can answer every question from the chapters.

## Knowledge check

**The stack**

1. Benchmark attention in data science follows what can be graded, not where the
   time goes. Explain why. Then say why this comes from how benchmarks are built,
   rather than being a simple mistake someone could fix.
2. State {{eq:amdahl-bounds-the-stack}}. Then compute the speedup you get from
   perfectly automating an activity that takes $11\%$ of the time.
3. Only about a third of an analyst's day can be graded. What does that mean for
   any claim that "agents can do $X\%$ of data science"?
4. State {{eq:pipeline-fails-at-the-weakest-verifier}}. Explain why the rule for
   where to put checks here is different from the rule in {{ch:as-failures}}.
5. You can either add a check or build a verifier (a tool that confirms work is
   right). Why do those two choices point at opposite ends of the pipeline?
6. Why does a good score on held-out data not prove the analysis is right?

**Text-to-SQL**

7. Name the four sub-problems. Say which one causes the gap on realistic databases.
8. Derive {{eq:grounding-not-syntax}}. Explain why a sub-problem's *gap* matters
   more than its *level* (how well it is done today).
9. A human analyst scores $92.96\%$. What would you need to give a model so it could
   match that? Is any of it modelling work?
10. State {{eq:silent-failure-dominates}}. Explain why it follows from the
    breakdown into sub-problems, rather than being a separate fact.
11. Which check on the ladder of checks is free? Why is it free?
12. Automatic reconciliation (comparing a result against a known total) catches
    roughly twice what a human SQL review catches, at a twenty-fifth of the cost.
    Which chapter's ordering of checks is that?
13. Most users will not read the query. So why show it to them at all?

**Exploration and cleaning**

14. State {{eq:more-exploration-finds-only-noise}}. Explain why the column of true
    findings stays flat.
15. Bonferroni correction (dividing your significance threshold by the number of
    tests) suits confirming a finding but not exploring. Why?
16. Every multiple-comparisons correction needs one input. What is it, and why does
    an exploring agent not provide it?
17. Why must a holdout be protected by access control (the agent simply cannot read
    it) rather than by an instruction not to look?
18. Explain why picking results because they look "interesting" makes precision
    worse. (*Precision* is the share of reported findings that are real.)
19. State {{eq:cleaning-choices-move-the-answer}}. Say why more data makes the
    multiverse problem relatively worse. (The *multiverse* is the set of all
    defensible ways you could have done the analysis.)
20. The risk of automating cleaning is not that the agent makes bad choices. What
    is it, then?

**Feature engineering and model selection**

21. Explain why automated feature engineering is, by its design, a search for
    leakage.
22. For a leakage guard, derive the sign of $\partial V/\partial g$ and
    $\partial D/\partial g$. Then state what this means for how a team is judged.
23. Your churn model (a model predicting which customers will leave) scores $99\%$
    on validation. Give the one-sentence test that tells you something is wrong.
24. Why does the gap between validation and deployment *shrink* as more features
    are selected?
25. Show that the real share of an AutoML search's apparent gain does not depend on
    how big the search is. Say what it does depend on.
26. Explain why a noisier validation score picks a worse configuration — not just
    one whose score is measured less accurately.
27. State {{eq:search-must-be-scored-off-search}}. Name three places this rule
    shows up in this part.
28. Why does a final holdout fully fix selection optimism, but do nothing at all
    about leakage?

**Autonomous work and oversight**

29. State {{eq:self-judging-measures-correlation}}. Explain what a self-judged
    acceptance rate actually measures.
30. An automated reviewer agrees with humans almost as well as humans agree with
    each other on paper scores. Why does that still not justify the acceptance
    claim?
31. Why does neither a better judge from the same model family, nor more of them,
    help?
32. Generating a paper costs \$15. Derive the cost per usable result. Say which term
    dominates as the numbers grow large.
33. State {{eq:volume-overflows-the-filter}} and give its limit.
34. Explain why reviewer attention behaves like a commons — a shared resource that
    everyone draws on and nobody refills.
35. State {{eq:humans-go-where-nothing-else-is}}. Explain why the stage with the
    most errors can come last in priority for human review.
36. Removing automated checks costs $28$ points wherever the human is placed. What
    does that show?
37. Which half of a task should you hand to an agent, and how do you decide?
38. Why does "agent proposes, human judges" only tie a human working alone on work
    that needs a lot of judgement?
39. Give a formal distinction between review and sampling.
40. State {{eq:the-middle-is-the-frontier}}. Say what it implies about which parts
    of the work the research literature covers.

## Assignment: audit a real analysis

Take an analysis that you or your team finished. Ideally, pick one that helped make
a real decision.

**Part 1: the time map.** Work out where the hours really went, using the seven
stages of {{ch:aids-stack}}. For each stage, compute the Amdahl bound — the most the
whole project could speed up if that stage were automated perfectly. Name the tool
you were about to buy, and say what its ceiling is.

**Part 2: the verifier map.** For each stage, say what checked it: an automated
check, a human, or nothing. Then plant a known error at three stages. Measure what
your existing checks catch. Report the detection rates you measured, not guesses.

**Part 3: the multiverse.** List the cleaning and analysis choices that someone could
reasonably defend. Run every combination (the grid). Compare the spread of results
with the confidence interval you first reported. Name the two decisions that cause
most of the spread.

**Part 4: the denominators.** How many comparisons were run before the reported
findings? How many model configurations were tried? Was any result reported on the
same data that was used to pick it? If the records cannot answer these questions,
that itself is the finding.

**Part 5: the conclusion check.** Ask {{ch:aids-oversight}}'s four questions about
the conclusion. Does it follow from the evidence? What would change it? Is the
effect big enough to act on? What was the denominator?

**Part 6: reallocate.** Use your measured detection rates and a fixed budget of
review time. Work out where human attention should have gone. Compare that with
where it actually went.

**Part 7: the specification.** Write down one standard that used to live only in
people's heads. For example: what a cleaned table must satisfy, what would count as
enough exploration, or what result would change the decision. If you can, write it
as code that runs.

What to hand in: eight pages, with the multiverse spread as figure one.

## Challenge problems

**A. A verifier for exploration.** {{ch:aids-stack}} and {{ch:aids-oversight}} both
call this the part's biggest open problem. Propose a definition of "enough
exploration" that can be checked. It might cover how much of the data was looked at,
how sensitive results are to analysis choices, and whether the questions set out in
advance were answered. Build it. Then measure whether it matches the analyses that
were later found to be sound.

**B. Automated multiverse reporting.** Write a tool that reads a notebook and finds
the analysis decisions in it automatically. Have it run the grid of choices, then
summarise the spread and which decisions caused it.
{{eq:speed-makes-the-multiverse-free}} says this is practical, yet almost nobody
builds it.

**C. Own-output reviewer agreement.** Run the experiment that {{ch:aids-autonomous}}
says is missing. Measure how often an automated reviewer agrees with independent
human experts *on output from its own generator*, rather than on a general
collection of papers. Report both numbers and the gap between them.

**D. Point-in-time verification.** Build a checker that confirms, mechanically, that
a feature pipeline only uses information available at the time of each prediction
(its *temporal validity*). Run it on a real production pipeline. Report what it
rejects and what that does to the validation score.

**E. Outcome-linked grading.** Link a set of finished analyses to the decisions they
informed, and to how those decisions turned out. Ask whether this gives you a
usable, if delayed, verifier for the stages that cannot be graded today. Say how
long the delay is and how noisy the signal is.

**F. The redesign effect.** Design a study that measures the value of analyses done
*because* they became cheap — questions nobody would have asked at the old cost.
This part admits it cannot see this effect. The effect may be bigger than everything
the part did measure.

## Interview preparation

Practise until you explain how a thing works before you say the name of the
technique.

1. A data science agent scores $30\%$ on a benchmark. What does that let you say?
2. You automate model selection perfectly. How much faster is the whole project?
3. Text-to-SQL scores $40\%$ on real databases. Where is the gap, and what fixes it?
4. Your system reports that $95\%$ of generated queries run. What have you learned?
5. What is the cheapest correctness check you are probably not doing?
6. Your agent explored for an hour and found forty patterns. What do you conclude?
7. Would you use Bonferroni correction on the output of exploration?
8. Your analysis reports $0.33 \pm 0.05$. What is missing?
9. Why is automated feature engineering a search for leakage?
10. You add a leakage guard and your validation score drops four points. What do you
    say?
11. AutoML tried two thousand configurations and reports $0.90$. What is that worth?
12. With a fixed budget, would you choose a larger search or more folds?
13. A pipeline reports that $80\%$ of its output passes its own review. So what?
14. It costs \$15 a paper. What does a usable paper cost?
15. You have one analyst-day a week for review. Where does it go?
16. Your cleaning stage has the highest error rate. Should you review it?
17. Can human review replace automated checks?
18. Which half of an analysis would you give an agent, and why that half?
