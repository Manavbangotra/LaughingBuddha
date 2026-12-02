---
id: part-18-assessment
status: final
---

## How to use this

This assessment has four sections. The knowledge check takes about two hours. The
assignment is an **architecture audit at equal cost**. An *audit* is a careful, sceptical
check of a system. "At equal cost" means you compare designs that spend the same amount of
compute (tokens), not the same number of agents. We chose this assignment because the main
finding of this part is that almost every multi-agent claim you will read was measured
against the wrong baseline — a weak starting point that makes anything look good. The
challenge problems are open-ended. The interview section lists questions to practise
answering out loud.

No answers are provided. You can answer every question from the chapters.

## Knowledge check

**The single-agent baseline**

1. A bare loop completes $6.8\%$ of the task. The same model with {{part:17}}'s components
   completes $89.6\%$, with identical per-action accuracy. Explain where the difference
   comes from, given that no single step got more reliable.
2. State {{eq:components-interact-superadditively}}. Explain why it makes adding components
   one at a time the wrong way to evaluate them.
3. Informative errors were worth $+23.4$ when added to nothing, and $+43.6$ when removed from
   everything. Which number would a standard ablation report? What would a team conclude
   from it?
4. Split a single agent's leftover (residual) failure into its three parts. Say which part
   no architecture in this part can touch.
5. Raising per-step accuracy across the range $85\% \to 99.5\%$ moved completion by only
   $0.6$ points. Say what that implies about waiting for a better model.
6. Giving the bare loop four times the budget moved it only $1.3$ points. Why did it not
   spend the budget it had?

**Multi-agent and roles**

7. State {{eq:handoff-is-a-bottleneck}}. Explain why a comparison at equal cost is the only
   meaningful one.
8. Three role-structured agents scored $18.2\%$, against one agent's $35.1\%$. Name the two
   separate costs that roles impose.
9. A critic using the same model with a different prompt was *worse than no critic*. State
   the correlation crossover (the correlation level above which a critic stops helping).
   Explain what puts a prompt-role critic above it.
10. State {{eq:critic-must-beat-more-attempts}}. Say why "more attempts" is the right thing
    to compare a critic against, rather than "no critic".
11. Explain the difference between a label role (a role that is only a name in the prompt)
    and a capability role (a role with different tools or permissions). Say why only one of
    them earns its handoffs.
12. Why does a critic set up only to advise have a floor (a limit on how much it can help)
    that a gating critic — one that can block the output — does not?

**Graphs and state machines**

13. A graph lost to a free loop at *zero* tail mass. Give the mechanism. Then compute the
    cost of three branches, each right $96\%$ of the time.
14. State {{eq:graph-surrenders-the-tail}}. Explain why a hybrid's escape hatch (a way to
    leave the graph and run free) does not give back the testability you bought the graph
    for.
15. What is the honest argument for a graph? Why is it not an argument about reliability?
16. Explain why a state machine has $p_e = 1$, and what it gives up in exchange.
17. State {{eq:replay-needs-idempotence}}. A workflow engine guarantees at-least-once
    execution. What has it really guaranteed?
18. A deduplication key took every idempotence level to $100\%$. Compare its cost with
    checkpointing after every step. Say which one removes the problem term completely,
    rather than shrinking it.
19. Where must the key be written, relative to the effect (before or after the action
    happens)? What window of risk does the wrong order leave open?
20. Leaving out the tried set cost $38.6$ points. Leaving out the position cost $3.3$.
    Explain this ranking. Say why no workflow engine stores the expensive one.
21. Saving nothing used *fewer* steps than saving everything. Why is that not a result about
    efficiency?

**Long-running work**

22. With recovery in place, running out of budget (exhaustion) happened $0.0\%$ of the time
    at every horizon. State {{eq:recovery-converts-failure-to-cost}}. Say what recovery
    turns step failure into.
23. State {{eq:horizon-changes-the-failure}}. Explain why drift enters the exponent no matter
    what, while step failure does not.
24. Re-validation took horizon 300 from $0.7\%$ to $76.8\%$, for $50\%$ more steps. Derive why
    the best setting is a corner (an extreme value). State the condition under which the
    best setting moves inward.
25. Re-validation was worth most at an *intermediate* staleness rate. Explain both ends:
    why it helps less when things go stale very slowly, and when they go stale very fast.
26. Twelve well-placed pauses did as well as a hundred evenly spread ones. State
    {{eq:placement-beats-frequency}}. Give the efficiency ratio in terms of consequence
    density (how many steps really matter).
27. An ideal reviewer reaches $97.9\%$, where the real one reaches $36.6\%$. What does that
    say about trying to buy oversight with more and more reviews?
28. State {{eq:oversight-has-a-horizon-limit}}. Give the three responses, in order of
    preference.

**Specialization**

29. Detection correlates $0.96$ with task success, and difficulty correlates $0.71$. Explain
    how research can have the highest per-step success and still finish third.
30. State {{eq:retry-needs-a-verifier}}. Say which of {{part:17}}'s mechanisms inherit the
    same factor.
31. Reversibility explained $83.3\%$ of the spread, and fidelity $23.4\%$. Which one was the
    listing written to promote? Why does that matter for how you read the result?
32. Two interventions worth $+1.0$ and $+0.3$ on their own were worth $+54.5$ together. State
    {{eq:domain-properties-are-complementary}}. Give what it means for how research should
    be managed.
33. Explain why the size of the action space enters logarithmically when the observation is
    faithful, but linearly when it is not.
34. Give four ways to build an undo where none exists. Say which one gathers all the
    irreversibility into a single step you can put a gate on.

**Failure modes**

35. State {{eq:correlation-cuts-both-ways}}. Explain why $r^k$ is too pessimistic for a chain
    and too optimistic for a vote.
36. A vote of nine was worth $+14.4$ points with independent agents and $+1.2$ with
    correlated ones. Derive $k_{\text{eff}}$ and work it out at $\rho = 0.9$, $k = 9$.
37. The chance of all agents failing at once rose from $0.01\%$ to $9.53\%$. Name the four
    sources of shared cause, from biggest contribution to smallest.
38. State {{eq:detection-decays-with-lag}}. Explain why agents further down the chain
    agreeing with an error is not real corroboration (independent confirmation).
39. Four early critics lost to four spread-out ones, even though the early ones had the
    lowest lag. Explain using {{eq:coverage-before-freshness}}. Say why a gap in coverage is
    a different kind of problem from a lack of freshness.
40. The default architecture is a long chain with one reviewer at the end. Why does that
    design come about? How bad is it at twenty-four agents?

## Assignment: an architecture audit at equal cost

Take a multi-agent system. It can be yours, an open-source one, or one from a paper. Write a
report that a sceptical reviewer would accept.

**Part 1: the baseline.** Build {{ch:as-single-agent}}'s properly-equipped single agent for
the same task — not a bare loop. Report both systems at *equal token cost*, not equal agent
count. Most of the audit's value comes from this step.

**Part 2: correlation.** Estimate $\rho$ (the error correlation) for any panel, vote or critic
in the system. Use joint failures on cases where you know the right answer. Report
$k_{\text{eff}}$ (the effective number of independent agents) next to every panel size. If the
system has no panel, estimate the correlation between its critic and its generator instead.

**Part 3: the affordance audit.** An *affordance* is what a tool lets the agent do. For every
tool, answer three questions. Is it idempotent (safe to repeat)? Is it reversible (can it be
undone)? What is the detection rate of whatever checks its output? Measure that rate on your
own error distribution; do not just take someone's claim. This gives one table. That table
drives your durability design, where you place oversight, and your verdict on whether the
domain is ready.

**Part 4: durability.** List what the system saves to survive a crash. Check it against the
five fields in {{eq:tried-set-is-the-missing-field}}. Say which of the three agent-state
fields are missing.

**Part 5: placement.** Find every critic and every human gate. Report coverage gaps first,
then the mean lag (how long, on average, an error travels before it is checked). Recommend a
better placement at the same budget.

**Part 6: the recommendation.** Say whether the multi-agent structure is earning its cost.
If it is, say which mechanism it earns it through. The only two acceptable answers are
"decorrelation" and "capability partitioning". If neither applies, say so.

Deliverable: eight pages, with the equal-cost comparison as figure one.

## Challenge problems

**A. The complementarity trap.** Some improvements only show their value once other limits
are removed. Design an evaluation method that values an affordance improvement correctly
while other constraints still hold it back. Check your method against {{ch:as-specialized}}'s
counterfactual table. This is the method problem behind a lot of agent research that only
looks stuck.

**B. Optimal critic placement.** You are given a distribution of where errors happen,
estimated from traces (logs of real runs), and a critic budget $m$. Compute the placement that
minimises expected loss under {{eq:coverage-before-freshness}}. Compare it with even spacing.
When does even spacing lose?

**C. Diversity as portfolio construction.** An investor picks shares that do not all fall
together. Do the same for agents. Write panel selection as a formal problem: minimise
measured error correlation, while keeping mean accuracy above a floor. Test whether this
panel beats a panel of the same size chosen only for individual accuracy.

**D. Drift-aware evaluation.** {{cite:zhou2024webarena}} and {{cite:liu2024agentbench}} use
static environments — the world never changes during a run. So the main long-horizon failure,
drift, cannot happen in them. Design an environment where you control how fast things go
stale, and report what current systems score.

**E. Agent state as an engine primitive.** A *primitive* is a basic building block the engine
supports directly. Specify what a workflow engine would need in order to save the three
agent-state fields as a built-in concept. Then build it on top of an existing engine.

**F. Estimating $H^{*}$.** You are given a system's consequence density, its drift rate and
its reviewer's habituation curve (how fast a reviewer's attention fades). Compute the horizon
beyond which gate-based oversight cannot keep harm below a target. Check your answer against a
real workload.

## Interview preparation

Practise until you explain the mechanism before you name the technique.

1. What does a second agent actually buy?
2. Your multi-agent system beats a bare loop. What have you shown?
3. Why is testing one component at a time (one-at-a-time ablation) the wrong method here?
4. When does splitting work into roles earn the cost of its handoffs?
5. Why did a graph lose to a free loop at zero tail mass?
6. What is the honest argument for a control-flow graph?
7. Your engine guarantees at-least-once execution. What does that really guarantee?
8. Why is a deduplication key better than checkpointing more often?
9. Your saved state has the position and the outputs. What is missing, and what does
   leaving it out cost?
10. Your long-running agent finished and returned a wrong answer, with nothing odd in the
    logs. What happened?
11. You doubled the budget on a long-running workflow and nothing changed. Why?
12. Would you pause for approval more often on a week-long run?
13. You have budget for twelve approvals. Where do they go?
14. Why do coding agents work better than research agents, when research tasks have higher
    per-step success?
15. What does a retry need in order to be a real correction rather than just another random
    try (a resample)?
16. Your fidelity improvement did not move the eval score. What do you conclude?
17. Your eight-agent pipeline works out to $27\%$ on paper but measures at $60\%$. Explain.
18. You added six voters and accuracy did not move. Why?
19. Where do four critics go in a twelve-agent chain, and why not at the end?
20. What is the probability that every agent in your system is wrong at the same time?
