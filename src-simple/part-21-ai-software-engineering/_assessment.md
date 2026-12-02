---
id: part-21-assessment
status: final
---

## How to use this

This assessment has four sections. The knowledge check takes about ninety minutes. The
assignment is a **pipeline readiness audit**. You audit your team's build-and-test
pipeline, because the central finding of this part is that the real limit is the
environment the agent works in, not the model itself. The challenge problems are
open-ended. The interview section lists questions to practise answering out loud.

No answers are provided. You can answer every question from the chapters.

## Knowledge check

**Generation**

1. Why is acceptance rate (how often you accept a suggestion) not a measure of quality?
   At what moment is it recorded?
2. State {{eq:ratio-decides-acceptance}}. Then give the rule it implies for which
   suggestions you should accept.
3. Why do people review generated code less carefully than code they write? Explain
   how it happens, not why people choose to.
4. The apparent saving is $+66\%$ and the true saving is $-171\%$. Explain how both
   can be correct.
5. Writing code is $15\%$ of a task. What speedup do you get by making it free? Why is
   that share so small?
6. State {{eq:visible-half-is-what-is-reported}}. Say why the error always points in
   one direction (it is "signed") rather than being random noise.

**Repository understanding**

7. On a repository the model has never seen, where does issue resolution fail? Give
   the shares.
8. Why is localisation (finding the right place in the code) a ceiling, rather than
   just one term among others?
9. A model names the buggy file from the issue text alone $76\%$ of the time on
   benchmark repositories, and $53\%$ of the time elsewhere. What does the $23$-point
   gap measure? What does it turn into when you look at the whole task end to end?
10. State {{eq:structure-finds-what-text-cannot}}. Explain why retrieval using text
    alone collapses as a change spans more files.
11. Why does better text search improve structural retrieval, but not the other way
    round?
12. Name the four things a failing test gives you.
13. A task that touches several files fails. Should you retrieve more files? Justify
    your answer.

**SWE agents**

14. State {{eq:tests-are-a-partial-specification}}. Give the expression for inflation.
15. What did differential testing (comparing the patch's behaviour with the correct
    version's) find about patches that pass the test suite?
16. Why does adding differential testing look like the agent got worse?
17. Show that precision among passing patches (the share that are truly correct) does
    not depend on how often the agent produces plausible patches. Say what follows as
    agents improve.
18. Two scaffold parts add about zero when added on their own, yet removing them from
    the full system costs eighteen points. Which two are they, and why?
19. Why does trying again (iteration) work for coding agents but not for exploratory
    data analysis?
20. Which is better: a model $20\%$ better with no scaffold, or the baseline model with
    a full scaffold?

**Testing and refactoring**

21. Why does a test suite generated from the code reach the highest coverage but the
    lowest detection of bugs?
22. Split detection into two factors. Which one does coverage report?
23. What single change to the prompt wins back most of the independence? What does it
    cost?
24. Why must independence be built into how the work is set up, rather than just asked
    for?
25. State {{eq:refactoring-safety-is-coverage}}. Explain why the success of debugging
    barely changes with coverage.
26. State {{eq:worst-code-is-least-covered}}. Say why this is not a coincidence.
27. When is it right to generate tests from the implementation? Give the question that
    tells the cases apart.
28. A characterisation test (a test that records what the code does now) fails during
    a refactor. What should happen?

**Pipelines and autonomy**

29. Derive {{eq:gate-by-blast-radius-not-author}}. Show that the number of changes
    (volume) cancels out.
30. Why does reviewing everything work worse in a real running pipeline than it does on
    paper?
31. Documentation is your largest category of change, yet it ranks last for review.
    Explain why.
32. State {{eq:automatability-is-verify-times-reverse}}. Say why the ranking of
    activities drops off a cliff rather than sloping down gently.
33. Why is architecture the activity least open to automation? Why is that not a claim
    that architecture is harder?
34. Where is a verifier worth the most? Why is that the opposite of where verifiers
    actually exist?
35. State {{eq:no-mode-dominates}}. Give the property of a task that decides which mode
    to use.
36. Why can full autonomy, applied to everything, be worse than doing the work by hand?
37. Show that the "human-hours" objective does not depend on the task. Say what an
    organisation that optimises it will conclude.
38. Reconcile the measured $19\%$ slowdown with the break-even analysis.
39. List the seven prerequisites in the environment. Say which ones depend on which.
40. Why can a more skilled model not replace containment (limits on what it can
    touch)?

## Assignment: a pipeline readiness audit

**Part 1: the corrections.** Take a coding agent's currently reported resolution rate.
Apply the contamination correction, the verification correction, and your own
adjustment for coverage. State the number you would plan with, and show the arithmetic.

**Part 2: measure your stages.** Take a sample of recent tasks. Record the time spent
in each stage: understand, locate, write, review, get it working, integrate. Then
compute your Amdahl bound — the most you could speed up the whole task by automating
only the writing stage.

**Part 3: measure localisation.** Take twenty resolved issues. For each one, check
whether a retrieval system finds the full change set, not just the file the issue
names. Report recall (the share of needed files found) against change span (how many
files the change touches).

**Part 4: measure your suites.** Run mutation testing on two modules: one with
hand-written tests and one with generated tests. (Mutation testing plants small bugs on
purpose and counts how many the tests catch.) Report coverage and mutation score for
both. Then compute the independence this implies.

**Part 5: build the gating table.** For each type of change, find three numbers from
your incident history: the defect rate, the CI catch rate, and the cost when a defect
escapes. Rank change types by cost avoided per minute of review. Compare that ranking
with your current review policy.

**Part 6: locate yourself.** Score your environment on the seven prerequisites:
coverage, test independence, reproduction, CI latency, gating, rollback time, and
architectural constraints that can be run as checks. Pick the next one to build.

**Part 7: the recommendation.** Give three things: a rule for routing work by task
type, a revised review policy, and one prerequisite to build next. Justify each with a
number from parts 1–6.

Deliverable: eight pages, with the gating table as figure one.

## Challenge problems

**A. Differential testing without a reference.** Build a check that a patch changes
behaviour on the reported case and nowhere else. Use generated inputs and the version of
the code before the patch. Measure what it catches on real merged patches. Then measure
how much of {{cite:wang2025solvedcorrectly}}'s divergence rate it recovers without a
reference patch to compare against.

**B. Measuring localisation without contamination.** Measure how accurately a model
identifies the buggy file on repositories created after its training cutoff, so it
cannot have seen them. Compare with {{cite:liang2025swebenchillusion}}'s $76\%/53\%$
figures.

**C. Verification at the moment of acceptance.** Build test selection fast enough to
run the relevant tests in the time it takes a suggestion to appear. Measure how much it
reduces escaped defects, and weigh that against the extra waiting time.

**D. Co-change retrieval.** Search version control history for files that have often
changed together. Use that as a link for retrieval. Measure how much extra recall it
gives on top of following the call graph alone.

**E. Architecture decision records you can run.** An ADR (architecture decision
record) is a short document recording a design choice. Design a format in which an ADR
carries constraints a machine can check. Write checkers for three real constraints in a
codebase you have. Measure what they reject.

**F. Your own randomised trial.** Repeat {{cite:becker2025devproductivity}}'s design on
a small scale with your own team. Randomly assign tasks to allow or forbid agent use.
Measure how long tasks take, and collect each person's own estimate. Report the gap.

## Interview preparation

Practise until you explain how a thing works before you say its name.

1. Your completion tool reports a $35\%$ acceptance rate. What have you learned?
2. Which suggestions should you accept without close review?
3. You make writing code free. How much faster is the project?
4. Developers report being $20\%$ faster, and measurement shows them $19\%$ slower. Are
   they lying?
5. Where does issue resolution actually fail?
6. What does a $76\%$ file-identification rate from issue text alone tell you?
7. Your retrieval found the file the issue mentions, but the patch is still
   incomplete. Why?
8. What is the best localiser available, and why is it usually used for something
   else?
9. An agent resolves $65\%$ of a benchmark. What has that established?
10. Why does adding differential testing look like the agent got worse?
11. Your agent improved, but your defect rate did not fall. Why?
12. You add a test runner and resolution does not improve. Do you keep it?
13. Your generated tests reach $92\%$ coverage. What have you learned?
14. When is it right to generate tests from the implementation?
15. Which pull requests should need a human review?
16. Documentation is your largest category. Should you review it?
17. Why is architecture hard to automate?
18. You can invest in a better model or in your pipeline. Which one, and by how much?
