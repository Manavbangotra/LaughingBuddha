---
id: part-28-intro
status: draft
---

## What this part is for

{{part:27}} treated legal and ethical obligations as engineering problems with properties you
can measure. This part does the same for the *frontier*: the newest research, where nothing is
settled yet. It ends the book by giving you a tool for reading that kind of unsettled work.

**Every chapter here takes a research direction that people usually describe only in words, and
puts a price on it.** Here is what each chapter turns each direction into:

- Scaling laws become a rule for splitting a budget.
- Sparsity becomes an exchange rate between two budgets.
- Long context (letting a model read very long inputs) becomes a question of how well the model
  actually uses what it reads.
- Test-time compute (spending more computing power when the model answers, not when it trains)
  becomes an axis with a ceiling.
- Continual learning (a model that keeps learning after release) becomes a single dial.
- World models (models that predict what happens next in an environment) become a question of how
  far ahead they can plan.
- Automated science becomes a queue of results waiting for review.
- And the frontier itself becomes a scoring rubric with a break-even point.

> **The rule adopted for this part: name the currency, then find the exchange rate.** Every
> result here is a trade between two resources that people usually talk about separately. For
> example: training FLOPs (the amount of arithmetic used to train) against serving bytes (the
> memory moved each time the model answers). Or the planning horizon against the error at each
> step. Or wall-clock time against transfer (how well something learned in one setting carries
> over to another). Or generating ideas against checking them. None of these chapters says a
> direction is good or bad. Each one says what it costs and in which currency. And the currency
> that matters is usually not the one being optimised.

In plain words: think of each research direction as a shop. The chapters do not tell you whether
to shop there. They tell you the real price, and which of your wallets it comes out of.

## Where the numbers land

The table below collects the key numbers from every chapter in this part. Do not worry if many
of the terms are new. Each chapter explains its own rows. Use the table as a map, and come back
to it after you have read a chapter.

| what | number | chapter |
|---|---|---|
| Tokens-per-parameter under two exponent pairs | **325.0** vs **11.9** | {{ch:res-scaling}} |
| Floor's share of the loss at $10^{27}$ FLOPs | **$94.2\%$** | {{ch:res-scaling}} |
| Compute for each halving of the reducible loss | **86×** | {{ch:res-scaling}} |
| Overspend from serving a training-optimal model | **13.7×** | {{ch:res-scaling}} |
| Apparent discontinuity, loss against 20-token exact match | **4.2** vs **1152.9** | {{ch:res-scaling}} |
| Power-law fit error six decades out, no floor term | **$48.9\%$** | {{ch:res-scaling}} |
| MoE weights against a dense baseline | **85.7×** | {{ch:res-moe}} |
| Training saving against the dense model it matches | **3.2×** | {{ch:res-moe}} |
| Serving cost against that same dense model | **5.10×** | {{ch:res-moe}} |
| Break-even for a sparse design, in tokens served | **$2.02 \times 10^{12}$** | {{ch:res-moe}} |
| Tokens dropped at capacity factor 1.0, then 2.0 | **$25.75\%$** → **$10.90\%$** | {{ch:res-moe}} |
| Loss cost of no balance loss, then heavy balance | **+0.0597** / **+0.0456** | {{ch:res-moe}} |
| Recall at a window's end against its middle | **0.956** vs **0.674** | {{ch:res-memory}} |
| One fact against five, at 128,000 tokens | **0.775** → **0.279** | {{ch:res-memory}} |
| Cost per solved task, largest window against smallest | **69×** | {{ch:res-memory}} |
| KV cache against a vector index, per token | **12,800×** | {{ch:res-memory}} |
| Horizons where no single memory architecture reaches 0.90 | **2 of 5** | {{ch:res-memory}} |
| Test-time ceiling at a verifier of 0.86 | **0.9636** | {{ch:res-test-time}} |
| Share of that ceiling from the first 16 samples | **$77.9\%$** | {{ch:res-test-time}} |
| Crossover between training and sampling, in requests | **$4.6 \times 10^{12}$** | {{ch:res-test-time}} |
| Throughput cost of full-weight test-time adaptation | **591×** | {{ch:res-test-time}} |
| Absorption and forgetting at plasticity 0.10, then 4.00 | **0.221**/**0.0028** → **1.000**/**0.4029** | {{ch:res-continual}} |
| Cheapest update cadence, against daily | **$827,919** vs **$40.7M** | {{ch:res-continual}} |
| Self-improvement peak round, then round 8 | **0.5996** → **0.4901** | {{ch:res-continual}} |
| Planning horizon at per-step error 0.030, then 0.003 | **9** → **35** steps | {{ch:res-world-models}} |
| Model-based gain, grasping against cooking | **0.4200** vs **0.0095** | {{ch:res-world-models}} |
| Horizon per unit cost, hierarchy against a better model | **2.57** vs **0.03** | {{ch:res-world-models}} |
| Fleet-months for the real residual, 50 robots | **50.8** | {{ch:res-world-models}} |
| Established findings at 400 candidates, then 400,000 | **17.0** → **17.0** | {{ch:res-ai-for-science}} |
| Worth of verifying a candidate at the generator's base rate | **−\$1,390** | {{ch:res-ai-for-science}} |
| Value per dollar, reproduction against novelty | **0.6721** vs **0.1250** | {{ch:res-ai-for-science}} |
| Cost of an unpublished negative, against publishing it | **4.8×** | {{ch:res-ai-for-science}} |
| Confidence range, all evidence against none | **53×** | {{ch:res-frontier}} |
| Correlation with confidence: citations, then a reproduction | **0.21** → **0.81** | {{ch:res-frontier}} |
| Adoption break-even probability at a 1.55 lead premium | **0.549** | {{ch:res-frontier}} |
| Five-year survival: established, emerging, speculative | **0.89** / **0.38** / **0.09** | {{ch:res-frontier}} |

## The organising idea

**Every chapter finds the frontier optimising a currency that is not the one that binds.** In
other words, researchers keep improving one resource while a different resource is the real
limit.

{{part:26}}'s controls pointed at the wrong thing. {{part:27}}'s measurements answered the wrong
question. This part's *research* improves the wrong resource. It does so correctly and
carefully, but it spends a budget that was not the real constraint.

```text
   CHAPTER                  WHAT THE WORK OPTIMISES     WHAT ACTUALLY BINDS
   ──────────────────────   ─────────────────────────   ────────────────────────────
   233 scaling laws         training FLOPs              serving bytes, and a floor
   234 mixture of experts   FLOPs per token             bytes per request
   235 long context         window length               utilisation of the window
   236 test-time compute    the sampler                 the verifier's ceiling
   237 continual learning   the update rule             the drift estimate
   238 world models         per-step prediction error   wall-clock and transfer
   239 automated science    hypothesis generation       review capacity
   240 the frontier         which claims are true       which claims are checkable
```

Read the right-hand column. Not one of those items is exotic. In every case, someone could
measure it in an afternoon, if they thought to. **The left column is where the papers are, and
the right column is where the decisions are.** The gap between the two is what this part is
about.

## The three through-lines

Three ideas run through the whole part.

**First: the same conclusion arrives four times from unrelated mechanisms.**

| Chapter | The mechanism | The conclusion |
|---|---|---|
| {{ch:res-scaling}} | FLOPs and model size | the deployment optimum is not the training one |
| {{ch:res-moe}} | memory bandwidth and expert count | break-even at $2.02 \times 10^{12}$ served tokens |
| {{ch:res-test-time}} | verifier ceiling and per-request cost | crossover at $4.6 \times 10^{12}$ requests |
| {{ch:res-world-models}} | wall-clock and transfer coefficient | a better simulator beats a bigger fleet |

**The serving forecast is a research decision.** (The *serving forecast* is your estimate of how
much the model will be used once it is live.) Four separate routes reach this conclusion: plain
arithmetic, memory bandwidth, verification and robotics. When four unrelated mechanisms agree,
the conclusion is about the shape of the problem itself, not about any one of them.

**Second: the cheap fixes work by not needing the expensive thing.**

{{ch:res-world-models}}'s hierarchy (breaking a long task into a few big steps) extends the
planning horizon by making the sequence shorter. It scores **2.57** against a better model's
**0.03**. {{ch:res-memory}}'s retrieval (looking up only the relevant pieces) makes a long window
work by not filling it. It scores **11.9** success per unit cost against a longer window's
**0.05**. {{ch:res-ai-for-science}}'s triage (sorting candidates before review) raises the prior,
the share of candidates likely to be good, instead of raising the review rate. In each case the
direct approach is available. But it is expensive, and roughly two orders of magnitude (about a
hundred times) worse per unit.

**Third: every ceiling in this part belongs to a verifier or a floor, not to a budget.** A
*verifier* is whatever checks whether an answer is right. A *floor* is a part of the error that
cannot be removed.

- {{ch:res-scaling}}'s irreducible loss, the error no model can remove, makes up **94.2%** of the
  reported number.
- {{ch:res-test-time}}'s sampling levels off at **0.9636**, a limit set by the verifier.
- {{ch:res-continual}}'s self-training improves only the part of the work that can be verified.
- {{ch:res-ai-for-science}}'s output is capped by how much can be reviewed.

**Spending more of the obvious resource approaches a ceiling. Moving the ceiling requires
spending on something else.** And that something else is nearly always cheaper. It is like a
car stuck in traffic: a bigger engine does not help, but a different route might.

## What this part does not settle

**The sparse-parameter credit is not measured.** {{ch:res-moe}}'s $\rho$ decides where the
break-even point sits. It is assumed, not fitted to data. The same is true of
{{ch:res-world-models}}'s transfer coefficient, {{ch:res-test-time}}'s verifier quality, and
{{ch:res-frontier}}'s value multiplier for novelty. Each one is flagged where it appears.

**Correlation is assumed away, again.** Several chapters treat things as independent when they
may not be. {{ch:res-memory}}'s multi-fact product assumes the positions of facts are
independent. {{ch:res-frontier}}'s rubric assumes the pieces of evidence are independent.
{{ch:res-continual}}'s diversity model squeezes diversity into a single number. We know which
direction the corrections would go in, but none of them is measured.

**And this part's own numbers are speculative by its own rubric.** {{ch:res-frontier}} says so
openly. The structural claims here (the shapes and relationships) can be derived. The exact
coefficients are furniture: placeholders to make the examples concrete. That distinction is the
part's method applied to itself. You should apply it too, as a reader.

## How to read this part

{{ch:res-scaling}} is the foundation for {{ch:res-moe}} and {{ch:res-test-time}}. It also gives
the part its recurring shape: a curve, a floor, and a budget spent in the wrong currency.

If you are choosing a model architecture this quarter, read {{ch:res-moe}} and
{{ch:res-memory}} together. Start by writing down your serving forecast. Both chapters depend on
it, and neither question can be decided without it.

If you are planning a research programme, read {{ch:res-ai-for-science}} and then
{{ch:res-frontier}}, in that order. The first says the bottleneck is verification. The second
says how to do verification.

And {{ch:res-frontier}} is the chapter to read even if you skip the rest. It is the tool for
everything in this part that will have changed by the time you read it. By its own survival
table, that is most of it.
