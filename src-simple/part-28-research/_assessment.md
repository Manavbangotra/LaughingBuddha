---
id: part-28-assessment
status: draft
---

## How to use this

This assessment has four sections. The knowledge check takes about ninety minutes. The
assignment is a **currency audit**. This part's rule was to name the currency, then find the
exchange rate. A *currency* here means the resource a piece of work spends or saves: training
compute, memory, time, review hours, and so on. The most common finding is that a team is
optimising a budget that stopped being the real limit some time ago. The challenge problems are
open-ended, and several have no known answer yet. The interview section lists what to practise.

No answers are given. You can answer every question from the chapters.

## Knowledge check

**Scaling laws revisited**

1. Derive the condition for the compute-optimal split (the best way to divide a compute budget
   between model size and data). Show that it depends only on the exponents.
2. Two exponent pairs give 325.0 and 11.9 tokens per parameter. What changed, and what did not?
3. State {{eq:scaling-exponents-set-allocation-not-the-ceiling}}. What happens to the floor (the
   part of the loss that cannot be removed) as the budget grows?
4. Why does each halving of the reducible loss cost 86× more compute? Derive it from $a$ and $b$.
5. State {{eq:the-training-optimum-is-not-the-deployment-optimum}}. Why does the best model size
   shrink as serving volume (how much the model is used) rises?
6. One smooth training run scores 4.2 on loss and 1152.9 on 20-token exact match, when you
   measure how jumpy its curve looks. What produces the difference?
7. A fit over two decades (a 100-fold range) with no floor term is 48.9% wrong six decades out.
   Why? In which direction is it wrong?

**Mixture of experts and sparse models**

8. Why is comparing models at matched FLOPs (the same amount of arithmetic) the wrong
   comparison? What is the right one?
9. State {{eq:sparsity-moves-the-bottleneck-from-flops-to-memory}}. Why is 3.0× the FLOPs and
   85.7× the weights a bad trade when you serve the model?
10. Compute the break-even serving volume for a sparse design. What decides it?
11. Why does a batch of 512 requests read all 128 experts?
12. State {{eq:capacity-factor-trades-dropped-tokens-for-wasted-compute}}. Why does doubling
    capacity remove less than two thirds of the dropped tokens?
13. Why do balance (spreading work evenly across experts) and specialisation trade against each
    other, rather than being independent?
14. There are two ways the balance loss can fail. Which one is dangerous, and why?

**Long context and memory**

15. State {{eq:effective-context-is-shorter-than-nominal}}. What is the mean recall at 512,000
    tokens?
16. Success at finding one fact is 0.775. Why does success at finding five facts fall to 0.279?
17. Why does the largest window cost 69× as much as the smallest, per solved task?
18. State {{eq:memory-is-compression-times-retrieval}}. Compare a sliding window with a vector
    index on both terms.
19. At which horizons does no single architecture reach 0.90 recall? What fixes it?
20. Why does a window plus an index beat either one alone? Which earlier result is that?

**Test-time training and test-time compute**

21. State {{eq:test-time-compute-has-a-ceiling-training-does-not}}. What sets the ceiling?
22. The first 16 samples deliver 77.9% of the available gain. What does a budget of 4,096
    samples buy?
23. Training to 0.90 costs $1,262M; sampling costs $0.000277 per request. The crossover is at
    $4.6\times10^{12}$ requests. Why does that crossover not matter?
24. State {{eq:adaptation-must-amortise-over-reuse}}. Why does adapting the model for each single
    request fail it?
25. Why is the gain from adaptation highest at the level of a session, rather than a single
    request or the whole corpus?
26. Full-weight adaptation adds only 6.9% compute overhead. Why does it cost 591× in throughput
    (requests served per second)?

**Continual, online and self-improving systems**

27. State {{eq:plasticity-and-retention-are-one-dial}}. Why can no mechanism be plastic (quick to
    learn) about new information and rigid about old information at the same time?
28. Which regulariser has the best pair of absorption and forgetting scores? Why is it not used?
29. State {{eq:update-cadence-has-an-interior-optimum}}. Which term is usually left out of models
    of how often to update?
30. Suppose the drift half-life is 14 days: within 14 days, half of what the model learned has
    gone stale. Even so, the best cadence is annual. Explain.
31. State {{eq:self-training-improves-only-the-verifiable-fraction}}. What is the ceiling at
    $v = 0.20$?
32. Why does mixing in real data set the *rate* at which diversity shrinks, rather than a floor
    below which it cannot fall?

**World models and embodied AI**

33. Derive the usable planning horizon from the per-step error and how fast errors grow
    (amplification). Why is it logarithmic in $1/\epsilon$?
34. State {{eq:model-based-gain-is-bounded-by-the-usable-horizon}}. Why are long-horizon tasks
    broken into pieces rather than planned in one go?
35. What do the cheap techniques for extending the horizon have in common?
36. State {{eq:embodied-data-is-rate-limited-not-cost-limited}}. Why do 50 robots mean a 51-month
    schedule?
37. Why is video of human demonstrations the most expensive source per real-equivalent
    trajectory (per unit of data worth one real robot run)?
38. Why does system identification (measuring the real robot's physical properties) beat
    fine-tuning on real data, per unit cost?

**AI for science, and reading the frontier**

39. State {{eq:autonomous-output-shifts-the-bottleneck-to-review}}. Why do 400,000 candidates a
    year produce the same output as 400?
40. Elsewhere in this book, cheap checks applied widely win. Why is thorough verification the
    right choice here?
41. State {{eq:a-finding-is-worth-its-verification-probability}}. Why is triage (filtering
    candidates first) worth more than faster review?
42. Why does a bold hypothesis have low information content? Derive it.
43. Compute the waste multiple of a negative result that is never published.
44. State {{eq:confidence-is-a-product-over-independent-evidence}}. Why is four out of five
    factors not 80%?
45. Why do citations correlate only 0.21 with confidence, while a reproduction correlates 0.81?
46. State {{eq:adoption-value-is-tier-times-lead-time}}. How can two teams make different
    adoption choices on identical evidence, and both be right?

## Assignment: a currency audit

Take a system, a roadmap, or a research programme you are responsible for. Write an audit with
six sections.

**1. The currency inventory.** List each major investment now underway. For each one, write two
lines: the resource it improves, and the resource that actually limits you. Mark every row where
the two differ. This is the part's organising idea applied to your own plan. It usually takes an
afternoon.

**2. The serving forecast.** Write down your expected token or request volume for twelve months
and for three years, with your reasoning. Then use your own numbers to compute three things:

- the inference-aware optimal model size (the best size once you count the cost of running it);
- the break-even volume for any sparse design you are considering;
- the crossover between training and sampling for your quality target.

Three chapters depend on this one number, and it is usually nobody's job.

**3. The utilisation measurements.** Run a context position sweep (test recall with the key fact
at different places in the input) and compute the effective context. Measure multi-fact success
at $k = 1, 3, 5$. Measure how well your verifier picks the right answer, and the test-time
ceiling that implies. Each takes about an afternoon. Each is a number almost no team has.

**4. The drift estimate.** Estimate your data distribution's half-life from past accuracy on
freshly labelled samples. Compute the best update cadence, and compare it with your current
schedule. Then build one drift signal that needs no labels, and measure how well it correlates
with the labelled one.

**5. The evidence audit.** Score every research claim your roadmap depends on, using
{{ch:res-frontier}}'s five-factor rubric. Compute your lead-time premium (the extra value of
adopting early) and the break-even it implies. Report how exposed you are at each evidence tier,
and the rework you should expect over your planning horizon.

**6. What you could not measure.** List every quantity this audit needed but you could not get.
As in the audits for {{part:22}} through {{part:27}}, this is the most valuable section. Here it
will usually be dominated by four things: the sparse-parameter credit, the transfer coefficient,
the verifier quality, and your own drift rate.

Length: ten to fourteen pages, plus a spreadsheet.

## Challenge problems

**A. The sparse-parameter credit.** {{ch:res-moe}}'s $\rho$ decides where the break-even sits,
and the chapter assumes its value throughout. Design a measurement that fits it directly: a
ladder of dense and sparse training runs matched for quality. Then find out whether it varies with
corpus diversity, as {{sec:15-advanced-concepts}} predicts.

**B. The two-dimensional memory frontier.** {{ch:res-memory}} models recall as depending on age
alone, and notes that it also depends on the type of query. Build the recall surface over (age,
query-type) for three memory architectures. Find the pair whose failures overlap least (are most
orthogonal).

**C. Verifier degradation.** {{ch:res-test-time}} assumes verifier quality does not depend on the
generator, and then argues that it does: a stronger generator produces more plausible wrong
answers. Measure how much the verifier degrades. Find the model quality at which test-time
compute is worth the most.

**D. The transfer coefficient's dependence on policy.** {{ch:res-world-models}} treats $\tau$ as a
property of a simulator, and argues it is really a property of a (simulator, task, policy)
triple. Measure $\tau$ at three points during a training run. Find out whether it falls as the
policy improves.

**E. The true external-data fraction.** {{ch:res-continual}}'s $r$ decides whether a production
feedback loop gets worse over time. The trouble is that a deployed model's own outputs leak into
"external" data without anyone seeing it. Design a method for estimating the true $r$ in a live
system, and run it.

**F. The novelty multiplier.** {{ch:res-ai-for-science}} shows that the ranking of experiments
flips only if a novel result is worth roughly 30× a replication. The field acts as though it is.
Measure the real downstream impact of bold results against replications and ablations, using a
decade of citation and adoption data. Report the multiplier.

**G. The whole-part residual.** Combine four results into one system design for a specific
product and serving forecast: {{ch:res-scaling}}'s deployment optimum, {{ch:res-moe}}'s
break-even, {{ch:res-memory}}'s utilisation and {{ch:res-test-time}}'s ceiling. Which term
dominates? Does the ranking change when you optimise them together rather than one at a time?

## Interview preparation

Practise these until your answer is a structure you can rebuild, not something you memorised.
Each line gives a claim you might hear, then the shape of a good reply.

1. "We're training compute-optimally." — Ask: optimal for which phase, training or serving? Then
   the 13.7×.
2. "The model has 500 billion parameters and 20 billion active." — Bytes per request, then the
   5.10×.
3. "It supports 128k context." — Effective context, then five-fact success at 0.279.
4. "We sample 1,024 times for accuracy." — The ceiling, then 77.9% of the gain at sixteen
   samples.
5. "We adapt the model per user." — Adapter size, then the batch, then 591×.
6. "We retrain weekly to stay fresh." — Drift half-life, then the regression term.
7. "Our self-improvement loop is on round twelve." — Diversity, then the peak at round three.
8. "The world model plans twenty steps ahead." — Per-step error, then the tolerance.
9. "We need more robot data." — Robot-days, not dollars, then the transfer coefficient.
10. "The system generates 500 hypotheses a day." — Review capacity, then 17.0.
11. "This paper has four hundred citations." — Correlation 0.21, then ask who ran it.
12. "This result is established." — Five factors, then which one is missing.

The pattern across all twelve is the same. **Name the currency the claim is measured in, ask
which currency actually limits you, and price the exchange rate between them.** That is the whole
part in one sentence. Everything specific in it will have changed by the time you need it, so
this is the only part worth memorising.
