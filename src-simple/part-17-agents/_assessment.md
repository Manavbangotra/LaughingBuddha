---
id: part-17-assessment
status: final
---

## How to use this

There are four sections. The knowledge check takes about two hours. The assignment
is an **agent design review with arithmetic**. That is because the main finding of
this part is that nine separate design questions each have a numeric answer, and
almost nobody works those numbers out. The challenge problems are open-ended: there
is no single right answer. The interview section lists what to practise saying out
loud.

No answers are given. You can answer every question from the chapters.

## Knowledge check

**What an agent is**

1. State the one property that makes something an agent rather than a workflow.
   Explain why it is a yes-or-no property, not a sliding scale.
2. Derive {{eq:tail-mass-decides}}. Then compute the crossover tail mass — the share
   of unusual tasks at which the agent starts to win — for
   $p_r = 0.94$, $p = 0.93$, $k_{\text{head}} = 3$, $k_{\text{tail}} = 6$.
3. The agent won on success rate at $20\%$ tail mass, but it never won on cost per
   call. State {{eq:failure-to-call-ratio}} and say what decides which of the two
   crossovers matters for you.
4. An agent's cost per task had a mean of $6.29$ calls, a p99 of $17$ and a maximum
   of $40$. (The p99 is the value that 99% of tasks stay under.) A router's cost was
   $2$ at every percentile. What does this do to a capacity plan — your estimate of
   how much computing you must reserve?
5. Explain why a loop with no budget has a finite *expected* cost but no limit on its
   *maximum* cost. What does that mean for anyone who states a p100 (a worst case)?
6. There are $531{,}441$ paths at horizon 12, and 500 tests cover only $0.09\%$ of
   them. State the correctness argument that replaces coverage, and the remainder it
   openly leaves uncovered.

**Tool calling**

7. Name {{cite:schick2023toolformer}}'s four decisions. Say which one depends on how
   many tools are in the inventory.
8. Tool selection was $100.0\%$ correct with 4 tools and with 128. Explain why using
   {{eq:distinctness-not-count}}, and say what *does* destroy it.
9. Making a set of distinct tools four times bigger cost nothing. Two families of
   look-alike tools at 64 tools cost 23 points. Name the measurement you should track
   as your tool inventory grows.
10. Enumerating three arguments (listing their allowed values) beat removing two.
    Derive {{eq:enumerate-before-remove}} and say why this ordering is convenient.
11. Six optional arguments cost $9.3$ points. Explain
    {{eq:optional-is-not-free}} in one sentence.
12. Three retries gained $0.9$ points against a vague error and $16.1$ against an
    informative one. Explain why using {{eq:error-message-as-selector}}. Connect it
    to the split between coverage and selection in {{ch:rsn-test-time-compute}}.

**The loop**

13. With a perfect judgement of when to stop, agents that are right $75\%$ and
    $99\%$ of the time per action both completed $100\%$ of tasks. State
    {{eq:loop-is-not-a-chain}} and explain where {{eq:chain-accuracy-compounds}}
    stops applying.
14. Cutting false stops $5\% \to 1\%$ gained $+19.6$ points. Improving recognition of
    a finished task $85\% \to 95\%$ gained only $+0.1$. Use
    {{eq:asymmetric-stopping-errors}} to explain why the two are so different.
15. Why is "ran out of budget" a better way to fail than "stopped early"?
16. A naive agent spent $35\%$ of its budget repeating actions. Explain
    {{eq:no-progress-signal}} without using the word "confused".
17. Rank three fixes by their measured effect: deduplication, raising temperature
    after a failure, and a bigger step limit. Say why teams usually reach for the
    third.

**ReAct and planning**

18. Derive {{eq:crossover-independent-of-length}}. State what it rules out about the
    advice "use ReAct for complex tasks".
19. Replanning when something surprising happens beat both pure strategies at every
    level. Explain why using the exponents in {{eq:replan-on-surprise}}. Name the
    component it needs that the pure strategies do not.
20. Writing a thought gained $+0.3$ points at composition depth 1 and $+42.3$ at
    depth 4. State {{eq:thought-buys-composition}}. Give two reasons to write a
    thought that have nothing to do with accuracy.
21. Plan quality and how often you replan fix different, non-overlapping losses.
    State {{eq:disjoint-losses}} and compute which loss is bigger at $q = 0.9$,
    $k = 12$, $\delta = 0.08$.
22. Six segments took a 12-step task from $48.7\%$ to $97.5\%$. State
    {{eq:checkpoints-cap-the-exponent}} and explain why 12 segments did worse than 6.
23. Four segments with a budget of 14 steps completed **zero** tasks. Explain
    {{eq:budget-split-coupling}}. Say what this tells you about changing just one
    setting at a time.

**Memory**

24. Name the three mechanisms in {{eq:three-memories}} and the kind of dependency
    each one serves.
25. Making the window longer, from 6 to 14 steps, took recall of *recent* facts from
    $21.0\%$ to $10.5\%$. Explain {{eq:longer-window-hurts-recent}}.
26. A scratchpad gained $+21.1$ points when a value was reused once. Derive the
    break-even point from {{eq:scratchpad-removes-an-exponent}}.
27. The accuracy of the store kept rising as it grew, yet $34.1\%$ of answers came
    from out-of-date entries. Explain why this harm is invisible, and what
    measurement would show it.
28. The value of curation (cleaning the store) went from $2.3$ points at 50 entries
    to $24.2$ at 3,000. Is the cause size or staleness? Support your answer with the
    fixed-size sweep.

**Recovery, termination, security**

29. Blind retry beat self-assessment by $14.9$ points. State
    {{eq:gating-costs-a-retry}} and explain how this happens.
30. Derive {{eq:feedback-quality-threshold}}. Say what standard a gating signal must
    meet.
31. Localisation (finding where it failed) gained $+15.5$ points and diagnosis
    (finding why) gained $+1.2$. Explain the order using
    {{eq:localise-before-diagnose}}.
32. Localisation that was only $20\%$ accurate still beat restarting. Prove
    {{eq:localisation-is-a-free-option}} and say which objection it answers.
33. Three reviewers checking 3,000 actions reached a catch rate of only $2.2\%$.
    Show from {{eq:habituation}} that the total number of catches levels off, and
    give that maximum.
34. With a fixed review budget, harm avoided per hour ranged from $0.07$ to $34.52$.
    State {{eq:gate-on-consequence}} and say why the model's confidence is the wrong
    thing to sort by.
35. A cap per task stayed at $41\%$ even when the total budget grew sixfold. Explain
    {{eq:per-task-cap-wastes-budget}}. Say why a shared pool still needs a cap.
36. Why does escalation sit on a different part of the habituation curve from
    confirmation? Use {{eq:escalate-not-confirm}}.
37. Explain {{eq:no-channel-separation}} and why a defence written into the prompt
    cannot work.
38. At $99\%$ detector recall, $69$ tasks were broken for every incident prevented,
    and the ratio gets worse with tuning. Derive this from {{eq:detection-ratio}}.
39. As prompt injection became a hundred times more common, detection got worse but
    containment did not. State the property of {{eq:contain-do-not-detect}} that
    explains this.
40. Reviewing tools one at a time missed $69\%$ of the risk surface. State
    {{eq:blast-radius-is-a-union}} and say why reviewing each tool separately scales
    badly.
41. Splitting sixteen tools between two agents gained **nothing**. Splitting
    capabilities cut the combined risk by $43\%$. Explain
    {{eq:partition-capabilities-not-tools}}.

## Assignment: an agent design review, with arithmetic

Take an agent you run, or plan to run. **You will hand in a four-page review plus
the calculations behind it.** Every recommendation must trace back to a number you
measured.

**Establish the architecture**

1. Take 200 real requests. Sort them by whether they match a shape you already have
   a fixed flow for. Report the **tail mass** (the share that matches none), and
   evaluate {{eq:tail-mass-decides}}.
2. Estimate $c_f/c_m$ — the cost of a failed task divided by the cost of one model
   call. Say which crossover in {{eq:failure-to-call-ratio}} applies to you.
3. Report how your agent's cost is spread: p50, p90, p99, the largest value you
   saw, and how often runs end by hitting the budget.

**Establish per-step reliability**

4. Use your traces to split tool-call failures into the four stages of
   {{eq:four-decisions}}. Which stage is losing you the most?
5. Embed your tool descriptions (turn each into a vector) and report how far each
   one is from its nearest neighbour. Name your three most easily confused pairs.
6. Report $\phi$ for each tool — the share of failed calls whose retry succeeds.
   That number measures how good your error messages are, and it is already in your
   logs.

**Establish the loop**

7. Measure $\alpha$ and $\beta$ for your stopping decision by running with stopping
   turned off. Report the three-way split of outcomes.
8. Report repeated actions per run. What share of your budget is
   {{eq:no-progress-signal}} using up?
9. Measure observation informativeness. For each step, ask: could you have known
   the correct action before seeing the previous result? Evaluate
   {{eq:crossover-independent-of-length}}.

**Establish structure**

10. Plot where in a run failures happen. How much finished work does a restart throw
    away?
11. Find places where checked checkpoints could go. Write each one as a statement
    about the *state* that must be true. Compute the best segment length from
    {{eq:budget-split-coupling}}.
12. Sort your step dependencies into the four categories of {{eq:three-memories}}.
    What does the histogram tell you to build?

**Establish the controls**

13. Measure your reviewers' catch rate under load. Do this by planting known-bad
    actions at different volumes. Report harm avoided per human hour for your
    current gate.
14. List your **capability union** — everything the agent can reach in total — and
    the dangerous pairs it can combine. Compare this with what reviewing each tool
    on its own found.
15. For every capability that cannot be undone, say whether it is really needed.
    Design the undo path that would move it to a safer tier.

**State the plan**

16. Write one page: the three changes you will make, how many points you expect each
    to gain, and which measurement backs it. **No recommendation without a
    number.**

## Challenge problems

**A. The gate-versus-advise router.** {{eq:feedback-quality-threshold}} says a signal
should gate (block actions) only if it is above a certain quality. Build a layer
that measures each signal's quality while the system runs. It should then send the
signal automatically to either gating or advising. Compare it with a fixed
assignment.

**B. Learned failure localisation.** {{eq:localisation-is-a-free-option}} shows that
localisation helps at any accuracy above zero. So you can deploy it before it is
good. Train it from labels you get for free: every successful resume confirms a
localisation. Find the point where resuming from a corrupted state starts to cause
real damage.

**C. Non-uniform checkpoint placement.** Steps are not all equally reliable. Write
the best checkpoint placement as a dynamic program — a method that builds the best
answer from the best answers to smaller pieces — over the measured reliability of
each step. Measure how much it gains over equal splits.

**D. Capability reachability beyond pairs.** {{eq:blast-radius-is-a-union}} counts
pairs of capabilities, but real systems have longer chains. Build the reachability
calculation over a graph of capabilities. Measure how much bigger the true risk
surface is on a real tool inventory.

**E. Progress without an answer key.** Several chapters needed a signal that says
"this run is going well", and none exists. Propose one: for example the size of the
change in state, the distance to the goal, or the information gained. Test it
against the case deduplication misses: an agent that looks busy but makes no
progress.

**F. The habituation curve, measured.** Every number in {{ch:ag-termination}}
depends on a curve nobody has published. Run the experiment. Plant known-bad
actions into a real review queue at different volumes, and fit {{eq:habituation}}.

## Interview preparation

Practise until you explain the mechanism before you name the technique.

1. What makes an agent different from a workflow, in one sentence?
2. Your router handles 94% of requests. When is an agent better?
3. Why is adding the 50th tool cheaper than you would expect?
4. Should you remove an argument, or limit its allowed values?
5. An agent takes 12 steps at 90% success each. What is its overall success rate?
6. Why is a missed completion cheap, but a false stop expensive?
7. Why does an agent repeat a failing action, and what is the cheapest fix?
8. Does the point where planning beats interleaving move as tasks get longer?
9. A 12-step task at 90% per step succeeds 28% of the time. How do you reach 90%
   without changing the model?
10. Why can a longer context window make an agent worse?
11. When is it worth writing a derived value down?
12. Why can an agent that checks its own work do worse than one that does not?
13. Rank detection, localisation and diagnosis, and explain your ranking.
14. Why is requiring approval for every action a bad policy?
15. You doubled the step budget and nothing changed. What do you check?
16. Why can prompt injection not be fixed in the prompt?
17. Two tools are each safe on their own. When are they not safe together?
18. You split your agent's tools between two agents. What did that gain you?
