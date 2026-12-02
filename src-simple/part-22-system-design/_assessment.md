---
id: part-22-assessment
status: draft
---

## How to use this

This assessment has four sections. The knowledge check takes about ninety minutes.

The assignment is an **instrument audit**. An *instrument* here means any metric or
dashboard you use to judge a system. The audit makes sense because of this part's
central finding: the metrics a platform gives you by default say nothing about the
thing that decides whether the system works.

The challenge problems are open-ended — there is no single right answer. The interview
section lists what to practise saying out loud.

No answers are provided. You can answer every question from the chapters.

## Knowledge check

**Architecture**

1. Name the three properties. For each, say which classical technique it breaks most
   completely.
2. State {{eq:three-properties-break-the-stack}}. Why does it matter that the formula
   is a product (things multiplied)? What would an additive model (things added) get
   wrong?
3. Expense and being-wrong each cut the number of working techniques in half. Why is
   being-wrong still the worse property?
4. A service reports $99.900\%$ availability with a $6\%$ semantic error rate (the
   share of answers that are wrong in meaning). Give the overspend against a $99.9\%$
   target. Explain what the dashboard is actually measuring.
5. State {{eq:boundary-decides-testability}}. Explain why coverage is a product.
6. `classify intent` ranks third by coverage-per-cost, but it sits second in the
   pipeline. Why does that one fact break the idea of a single boundary?
7. What does interleaving bring back that putting a model everywhere does not? Where
   in the pipeline does it bring it back?

**Routing and caching**

8. A cascade tries a cheap model first and passes hard cases to an expensive one. Why
   can a cascade with a perfect judge beat the expensive model on accuracy? Explain
   the mechanism, not the number.
9. State {{eq:cascade-is-a-verifier-bet}}. What does $\phi$ cost, and why does it cost
   twice?
10. Give the break-even judge recall for the worked cascade. (*Recall* is the share of
    bad answers the judge catches.) Say what design question this number turns into.
11. Describe the random-split test. Say what it catches.
12. State {{eq:cache-threshold-is-an-error-cost-decision}}. Why is the best setting not
    a property of the cache itself?
13. Three surfaces (places the cache serves) have error costs $2$, $20$, $200$. Give
    the best hit rates for each. Explain which way they move and why.
14. A tight cache raises accuracy above what fresh generation gets. Explain the
    mechanism.

**Queues and streaming**

15. State {{eq:variance-not-mean-drives-wait}}. Why does waiting grow with the square
    of the coefficient of variation? (The *coefficient of variation* is the spread of
    service times divided by their average.)
16. Six workloads have the same mean service time. Their sustainable utilisation (how
    busy you can keep a machine before queues blow up) runs from $74.9\%$ down to
    $45.1\%$. What does this mean for how many machines you need?
17. Why is fair load balancing the wrong policy for a heavy-tailed workload (one with
    a few very long jobs)? What replaces it?
18. Derive the streaming crossover concurrency from two numbers. Which two?
19. Below the crossover, does answer length affect capacity? What about above it?
20. Streaming's "time saved" percentage rose to $97\%$ while the user's wait grew
    $11\times$. Explain how both can be true. Say which one to report.

**Retrieval and agents at scale**

21. State {{eq:fanout-amplifies-the-tail}}. (*Fan-out* means one request calls many
    others in parallel.) Why does running calls in parallel help latency but not
    reliability?
22. A fan-out of $20$ under a $95\%$ budget needs $99.74\%$ reliability per call. The
    dependency achieves $98.70\%$. Why can you not close that gap by optimising the
    dependency?
23. Describe hedging (sending a backup request if the first is slow). Give its cost in
    the worked example. State the condition under which it buys nothing.
24. As the corpus (the collection of documents) grows, coverage falls while precision
    rises. Give the mechanism.
25. Why does raising $k$ (the number of documents retrieved) fail to bring coverage
    back on a large corpus?
26. Diversity reranking gains $+8.6$ points at $1{,}000$ documents and $+25.3$ at
    $10$M. Why does the gain grow with corpus size?

**Storage**

27. State {{eq:access-shape-decides-the-store}}. Which ratios decide the crossover
    points? Why does that make the rule *scale-free* (true at any size)?
28. "A cache is cheap access sold with expensive storage attached." Justify this from
    the price table. Give the condition under which a cache wins.
29. Chat transcripts are $940$ GB and belong in the database. Why does a rule based on
    size alone get this wrong?
30. Five derived copies of the data contradict each other on $27.36\%$ of queries.
    Where does the window of disagreement come from? Why does syncing faster barely
    help?
31. Removing one copy beat halving every lag (delay before a copy catches up). Explain
    why, using {{eq:depth-beats-speed-for-staleness}}.
32. Both {{ch:sd-async}} and {{ch:sd-storage}} say "not the mean". Do they mean the
    same thing? Justify your answer.

**APIs, auth, rate limiting**

33. State {{eq:count-limits-cannot-bound-cost}}. Why do the two requirements need
    ranges that never overlap?
34. A safe count limit throttles (slows or blocks) light users $39\%$ of the time,
    while they use only $1.5\%$ of the ceiling. Explain how the limit was worked out.
35. Why can a cost limiter not simply charge after the request finishes?
36. State {{eq:delegation-moves-the-check}}. When an agent runs under a service account
    (one shared identity with wide rights), what stands in for the missing
    authorization check?
37. Row-level filtering moved over-permission only from $50.8\%$ to $43.6\%$. Why is
    that the wrong shape for a fix?
38. `update_record` is $51\%$ of exposure in $6\%$ of requests. Why does exposure
    concentrate like this, and what follows from it?

**Fault tolerance**

39. Give the expected value of a retry for a brief infrastructure glitch, and for a
    systematic failure of meaning. Explain why the sign (plus or minus) differs.
40. State the condition under which retrying a confidently-wrong answer loses value at
    *any* verifier recall.
41. State {{eq:uniform-retry-inverts-its-budget}}. Why is the misallocation built into
    the structure, rather than a tuning mistake?
42. The cost of detecting a regression grows with the square of the effect size —
    smaller effects need far more samples. What does this say about which regressions
    are expensive to catch?
43. Give the best sampling rate for the worked service, and the damage ratio it
    closes.
44. Why is sampling too little a false economy "in the same shape as over-caching"?

**Latency**

45. State {{eq:sum-of-tails-overprovisions}}. Give the over-provisioning factor in
    terms of the stage standard deviations (how spread out each stage's times are).
46. All six stages miss their allocation, yet the system passes with $373$ms to spare.
    Which number is wrong, and why?
47. Why is a stage's share of the budget not the same as its slack (room to spare)?
    Give the gateway and generation figures.
48. State {{eq:tail-attribution-differs-from-mean}}. Why do mean reductions ignore a
    stage's size while variance reductions do not?
49. The obvious target saves $11.82$ms per week and the best target saves $93.39$ms.
    Name both interventions and explain the gap.
50. On the generation stage itself, the mean lever wins. Square that with your
    previous answer.

## Assignment: an instrument audit

Take a system you can access. It can be yours, your employer's, or an open-source
deployment you can add measurements to. Write an audit with five sections.

**1. The instrument inventory.** List every metric the system currently alerts on or
reviews each week. For each one, write two things: the quantity it really measures,
and the quantity a reader would assume it measures. Mark every row where the two
differ. The table in {{part:22}}'s introduction is the template. Your version should be
specific to your system.

**2. The missing second instrument.** Find out whether anything measures whether
answers are *right* — not just whether responses arrived. If nothing does, price one.
Use {{eq:semantic-breaker-is-affordable}} with your own traffic rate, review cost, and
estimated cost of an error. State the sampling rate and the yearly figure. If something
does exist, state its sampling rate and what it would detect within 24 hours.

**3. Two ratios.** First, compute reads-per-gigabyte for your three largest pieces of
state (stored data) ({{eq:access-shape-decides-the-store}}). Second, compute the
breakdown of your retry budget by failure kind
({{eq:uniform-retry-inverts-its-budget}}). You can get both from data you already keep.
Report what you found, even if the answer is "correctly placed" and "well allocated". A
negative result is still a result.

**4. One counterfactual.** A *counterfactual* is the "what if we had done it the other
way" option. Pick the latency, cost, or reliability problem your team is working on
now. Work out the shape-based alternative from the table in {{part:22}}'s introduction,
and price both options. Say which you would now choose, and what would change your
mind.

**5. What you could not measure.** List every quantity this audit needed that your
telemetry (the data your system records about itself) does not keep. This section is
the most valuable one. It is the reason to do the audit before you need it.

Length: enough to act on, and no more. A good audit is six pages and a spreadsheet.

## Challenge problems

**A. Correlated everything.** Every model in this part assumes independence somewhere
— that one event does not affect another. Take three of them:
{{eq:fanout-amplifies-the-tail}}, {{eq:sum-of-tails-overprovisions}}, and
{{eq:derived-copies-multiply-contradiction}}. Work out which direction each error runs
under positive correlation (when failures tend to happen together). Which of the part's
recommendations survive, and which flip?

**B. The composed exposure problem.** {{ch:sd-apis-auth}} computes over-permission one
tool at a time. But an agent that can both read and send data can exfiltrate it (leak
it out). That danger belongs to the *pair* of tools, not to either one. Write down
exposure over reachable pairs. Compute it for the listing's tool set. Decide whether
removing the two tools is still the right fix.

**C. Interleaving under correlation.** {{ch:sd-architecture}} argues that a
deterministic stage between two model stages breaks the link between their failures,
because it re-grounds the input (resets it to known facts). Design an experiment that
would measure this. Say what result would prove it false. Estimate what the experiment
would cost to run.

**D. The unified budget.** Three chapters allocate the same underlying resource:
{{ch:sd-apis-auth}}'s cost limiter, {{ch:sd-async}}'s capacity model, and
{{ch:sd-latency}}'s latency budget. Write one formulation that produces all three. Say
what it shows that the separate treatments do not.

**E. When does the boundary move?** {{ch:sd-architecture}} ranks stages by coverage per
unit of cost. Model how that ranking changes as model cost falls by an order of
magnitude (ten times) and deterministic tooling improves by half. Which stages cross
over, and in what order? What would you build differently today, knowing that?

## Interview preparation

Practise these until your answer is a structure you can build, not a fact you try to
remember.

1. "Our availability is $99.97\%$ and users say the answers got worse." — Name the
   missing instrument. Price it. Say what it would have caught.
2. "We cut inference cost $70\%$ with a cascade." — Ask the accuracy question first,
   then the random-split question, then the judge-recall question, in that order.
3. "Our cache has a $60\%$ hit rate." — Before saying anything else, ask what a wrong
   answer costs on that surface.
4. "Every tool has a p95 under 200ms and the agent's p95 is 1.6 seconds." — Explain
   fan-out, with the arithmetic. (A *p95* is the time 95 out of 100 calls beat.)
5. "Our rate limit is 100 requests/minute and the bill is $3\times$ forecast." —
   Explain the two horns of the dilemma, and why no third number exists.
6. "Should we optimise the slowest stage?" — Explain mean versus variance attribution,
   and the per-stage test.
7. "Why is retrying a model call different from retrying a database call?" — Cover
   resampling, the verifier, and the harm rate.
8. "How many copies of a fact does your system store?" — Ask them this. Most teams have
   never counted, and the count predicts a failure they have already seen.

The pattern across all eight: **name the quantity being measured, name the quantity
that matters, and say whether they are the same.** That question is this whole part in
one sentence. It is the one worth having ready.
