---
id: part-24-assessment
status: draft
---

## How to use this

This assessment has four sections.

- The **knowledge check** takes about ninety minutes.
- The **assignment** is a *control audit*. A control is any check or limit that is meant to
  keep your system safe — a budget, an alert, a test gate. This part's rule was that you judge
  a control by what it *bounds* (puts a hard limit on), not by what it reports. The most common
  finding is that a control everyone trusts bounds nothing at all. The audit asks you to check
  this on a real system.
- The **challenge problems** are open-ended. There is no single right answer.
- The **interview section** lists questions to rehearse out loud.

No answers are provided. You can answer every question from the chapters.

## Knowledge check

**The lifecycle**

1. Split a lifecycle period into two parts: work and waiting. (The *lifecycle period* is the
   full calendar time for a change to go from idea to running in production.) Why is the
   waiting share so hard to measure? What does that predict about which of the two parts teams
   end up improving?
2. State {{eq:lifecycle-period-is-wait-not-work}}. Suppose work is 18% of the calendar time.
   What happens to the period if you halve the team's throughput (the amount of work it gets
   done per week)?
3. Fifteen changes are in flight at once, and a live defect is 53 days old. Explain why this
   makes the loop period a *diagnostic* property — something that affects how easily you can
   find causes — rather than a throughput one.
4. Rework makes the expected effort 2.08× (2.08 times) the effort of a clean pass. Almost all
   of that rework lands on one stage, and that stage has a rework probability of zero. Explain
   how both facts can be true at once.
5. Moving detection from the canary stage to the evaluation stage is worth 1.03×. Moving it to
   a stage with zero return trip is worth 1.23×. State
   {{eq:shift-to-shorter-return-not-earlier}}. Then say what is wrong with the advice "shift
   left" (test earlier) as people usually phrase it.

**Versioning**

6. Why is reproducibility a product over artefact coverage rather than a sum? (An *artefact* is
   any piece the system depends on — code, prompt, model, corpus and so on. *Coverage* is how
   often that piece is versioned.) What does this imply for a programme that covers nine of
   the ten artefacts?
7. Application code is versioned 99% of the time. The retrieval corpus is versioned 12% of the
   time, yet the corpus changes the output 88% of the time. What does the product come to, and
   why?
8. State {{eq:partial-coverage-buys-little}}. Half the effort buys only 10.30%. Why is the
   value curve convex — that is, why does it start flat and bend upwards only near the end?
9. Justify the same artefact list as incident tooling instead, and the value curve becomes
   *concave* — it rises steeply at first and then flattens. What changed? What does that mean
   for how you should argue for a backlog of work?
10. The candidate space is 66,960 combinations, and the cost of a diagnosis is the logarithm of
    that number. Why does each artefact you pin pay off on its own under this goal, but not
    under the other goal? (To *pin* an artefact means to fix and record its exact version.)
11. The corpus ranks first by exposure but sixth by payback. Which ordering should a team with
    no reproducibility programme follow, and why?

**Deployment**

12. Derive why the time a canary needs to detect a semantic signal is inversely proportional
    to its share of traffic. (A *semantic* signal is a change in the meaning or quality of
    answers, not a crash. *Inversely proportional* means: halve the share, double the time.)
    Which term does the canary size divide?
13. State {{eq:exposure-is-invariant-to-canary-size}}. Why do share and duration cancel out?
    What does a small canary actually limit, if not exposure?
14. The best canary size is 20% for the modelled failure, 50% for subtle regressions and 10%
    for obvious ones. What quantity decides which of these regimes you are in?
15. A rollback recovers 10% of a bad deploy's damage. List the categories that make up the
    other 90%. Say which of them can be recovered at all.
16. State {{eq:reversibility-is-a-design-property}}. Give two design decisions that change the
    31% unrecoverable share.
17. Why do a small canary and a rollback work *badly* together? Use the figures: 87% permanent
    damage at a 1% canary, against 46% at a 50% canary.

**Observability**

18. Why does standard tracing resolve only 14% of investigations for a semantic failure? (A
    *trace* is the record of everything one request did as it passed through the system.)
    Name the four classes of field it records, and say what they have in common.
19. The field `verifier score` resolves 17% of investigations in 40 bytes. The field
    `retrieved doc text` resolves 31% in 46,000 bytes. What does that tell you about ranking
    fields by their size?
20. State {{eq:cheap-fields-carry-most-attribution}}. Why are the densest fields also the
    choice that best protects privacy? (A *dense* field carries a lot of useful information
    per byte.)
21. Uniform sampling — keeping a random, equal share of all requests — captures exactly the
    sampling rate's share of every failure mode. Why is that a tautology (true by definition)?
    Why do teams still get it wrong?
22. Biasing the sample toward flagged requests captures 22× more failures, but it flips the
    ranking of which failures look most common. State
    {{eq:biased-sampling-distorts-composition}}, and give the operating rule that follows.

**Prompt and evaluation-set versioning**

23. Application code escapes at 8.3% through five gates. A prompt escapes at 100% through zero
    gates. (A defect *escapes* when it gets past every check and reaches users.) What does the
    model assume about the two defect rates *before* any gate? Why does that assumption matter
    to the argument?
24. Prompts make up 63% of changes but 88% of escaped defects. Derive the ratio between these
    two, and explain what causes it.
25. State {{eq:format-check-is-the-cheapest-gate}}. What exactly does a format check assert?
    Why does it work when golden-output testing (comparing against a stored "correct" answer)
    does not?
26. An evaluation set drifting at 3.5% a week covers only 16% of real traffic after a year. Why
    does its reported pass rate stay at 93%?
27. State {{eq:refresh-beats-growth}}. Why does quadrupling the size of the set not substitute
    for refreshing it? Answer in terms of *variance* (random noise in the score) and *bias*
    (a steady error that more data does not fix).
28. Replacing 25% of the set each month on a rolling basis holds coverage at 75%, for a quarter
    of the cost of rebuilding the whole set. Name the second advantage, the one that does not
    appear in the cost table.

**Agent tracing**

29. One engineer can localise (find the cause of) 14 of 3,780 failing traces a day. Why does
    the chapter call human triage a sampling strategy rather than partial coverage?
30. State {{eq:triage-capacity-is-the-binding-constraint}}. Twenty-five engineers plus full
    automated coverage still leave 79.8% of failures untriaged. Which term dominates? Why can
    neither channel — human or automated — rescue the other?
31. Automated triage is 11% accurate. Argue that it is worth running. Then argue that it is
    dangerous. Say what decides between the two.
32. State {{eq:structure-improves-both-channels}}. Why is trace structure the only variable in
    the model that improves both channels at once?
33. On average, the cause of an agent failure sits 2.7 steps before the visible failure. Why
    does the cost of finding it grow *superlinearly* with that distance — faster than in a
    straight line — rather than linearly?
34. Checking each step for correctness catches 27% of causes. Explain the mechanism in one
    sentence. Connect it to {{eq:semantic-failure-has-no-instrument}}.
35. Recording step boundaries and tool arguments cuts triage time from 26.4 to 16.9 minutes,
    for 1.5 units of effort. What do those two fields have in common that the expensive fields
    do not?
36. Replay — re-running the agent to reproduce the failure — localises a failure in 11 minutes,
    better than a raw trace. State {{eq:record-beats-replay}}. Why is recording still the
    main path?

**Governance**

37. State {{eq:budget-overrun-is-set-by-feedback-delay}}. Where does the budget limit appear in
    the expression? What follows from that?
38. Why is a fast but approximate spend meter a better control than an exact billing export?
    Name the two jobs involved, and say why one instrument cannot do both.
39. Once detection is fixed, 81% of the remaining incident loss is collateral — damage to
    things that were not the cause. State {{eq:attribution-precedes-control}}. Explain why
    detection and attribution come one after the other, rather than being alternatives.
40. The mean (average) cost per agent request sits at the 84th percentile: it is higher than
    84% of requests. Derive why, from the distribution of when agents stop and from how cost
    grows with each step.
41. A slower dependency, a prompt edit and a harder customer segment together move monthly
    spend by 51%. Why does no cost-control system have an opinion about any of them?
42. A step limit does not remove the cost tail (the rare, very expensive requests). What does it
    do instead? What in the percentile table shows this?
43. State {{eq:per-request-cap-beats-aggregate-budget}}. Why is the ratio of spend removed to
    successes lost so favourable? What assumption does that rest on?
44. An 8× cap (a per-request spending limit) means giving up \$4.10 for each success you lose. What would
    you compare that number against? Where does that comparison figure come from?

## Assignment: a control audit

Take an AI system you operate or can add instruments to. Write an audit with six sections.

**1. The control inventory.** List every control your team believes bounds something:
budgets, canaries, alerts, evaluation gates, rate limits, step limits, dashboards. For each
one, write one sentence that says what it *bounds*, not what it reports. Mark every row where
the honest answer is "nothing".

**2. The four measurements.** Work out four numbers from your own system:

- your lifecycle period and its work share;
- your reproducibility product across the artefact list in {{ch:ops-versioning}};
- the share of investigations your current telemetry (the data your system records about
  itself) can resolve;
- the ratio of the mean to the median in your per-request cost distribution.

Each takes about an afternoon. Say which of the four you already knew.

**3. The delay audit.** Take each control from section 1 that does bound something. Measure its
feedback delay: the time from the event, to the first signal, to the first possible action.
Multiply that delay by the relevant rate (for example, dollars per minute). The result is how
much the control lets through before it can act. This follows {{ch:ops-governance}}'s method.
It is the number that matters, and it is almost never written in the runbook (the team's
operating instructions).

**4. Two corrections.** Pick the two controls that let through the most loss. Work out what
fixing each one would gain, in the units your organisation uses. Rank them by gain per week of
work. At least one should be a change to what you measure or how you record it, not an
increase in capacity. If neither is, explain why your system is the exception.

**5. The attribution test.** Pick a realistic incident — a spike in spend, a drop in quality,
a change in latency. Walk through, step by step, what your current instruments would let you
blame it on. Use only fields you actually keep. Stop at the first question you cannot answer.

**6. What you could not measure.** List every quantity this audit needed that your telemetry
does not keep. As in the audits for {{part:22}} and {{part:23}}, this is the most valuable
section. It is also the reason to do the exercise *before* an incident rather than during one.

Length: six to ten pages, plus a spreadsheet.

## Challenge problems

**A. One result in four currencies.** {{eq:rework-cost-is-set-by-detection-lateness}},
{{eq:detection-time-sets-the-blast-radius}}, {{eq:cause-distance-drives-triage-cost}} and
{{eq:budget-overrun-is-set-by-feedback-delay}} could be read as the same claim in four
different units. Write the general form. Derive each of the four as a special case of it. Then
find something the general form predicts that no single chapter states.

**B. Correlated gates.** Every model in this part assumes independence: between gates, between
recorded fields, between detectors. In real life these checks tend to fail together. Take three
of the models and add realistic correlation. Work out which of the part's recommendations still
hold and which reverse.

**C. The mid-run stuck detector.** {{ch:ops-governance}} argues that the stuck mode — an agent
looping without progress — can be detected while the run is still going. {{ch:ops-agent-tracing}}
lists the fields such a detector would use. Specify the detector: its inputs, what triggers it,
and the cost of a false positive (stopping a run that was fine). Estimate how much earlier it
fires than a cost cap, and which controls it replaces.

**D. Stratified refresh and stratified fidelity.** {{ch:ops-prompt-versioning}} suggests
refreshing the high-stakes slices of the evaluation set more often. {{ch:ops-agent-tracing}}
suggests recording traces in more detail when the outcome is bad. Both are biased sampling,
justified by their purpose. (*Stratified* means you split the data into groups and treat each
group differently.) Design one stratification policy that serves both. State exactly which
later statistics it makes invalid.

**E. Reversibility as a design budget.** {{ch:ops-deployment}} finds that 31% of deploy damage
cannot be recovered. Treat reversibility as a budget you share out across derived stores,
caches, notifications and written records. What does the best split look like? What does it
cost, compared with the 69% baseline?

**F. The economics of the trace format.** {{ch:ops-agent-tracing}} finds that changing the trace
format is worth more than tripling the triage team. Build the full business case: the cost of
adding instruments, storage cost, how long you keep the data, the triage capacity you gain, and
the gain in the automated channel. Find the retention period (how long to keep traces) that
gives the most net value.

## Interview preparation

Rehearse these until your answer comes out as a structure, not as something you are trying to
remember. Each line gives a statement you might hear, then the outline of a good reply.

1. "We shifted testing left and nothing improved." — Talk about the return trip, not the point
   of detection, and quote the 1.03× number.
2. "Everything is in version control." — Give the artefact list, then the product, then the
   0.27%.
3. "We roll out to 1% first, so the blast radius is small." — Detection time divides by share,
   so exposure stays the same; then give the 93,855.
4. "We rolled it back." — Say what a rollback restores, then the 10%, then which categories of
   damage are permanent.
5. "We have full tracing." — Contrast control flow (which steps ran) with payload (what data
   they handled), then the 14%, then the four dense fields.
6. "Our evaluation suite has passed at 93% for two years." — Explain coverage decay, then why
   the reported number cannot move.
7. "We alarm on every failed tool call." — The step that caused the failure succeeded; then
   the 27%.
8. "We need more engineers to triage agent failures." — Do the capacity arithmetic, then the
   minutes per trace, then the format change.
9. "Our AI budget was exceeded by 30%." — Loop delay times burn rate, then attribution, then
   what the budget actually bounded.
10. "Our mean cost per request is 2.7× the median." — The mean is a tail statistic (the rare,
    expensive requests drive it); then the per-request cap.

The pattern across all ten: **ask what the control bounds, then measure its delay, then
check whether the quantity it reports is the quantity that binds.** That one sentence sums up
the whole part. It is the question worth having ready.
