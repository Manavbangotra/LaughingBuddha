---
id: part-25-intro
status: draft
---
## What this part is for

{{part:24}} was about running a system that already worked: keeping it safe and under control. This part asks a harder question first. How would you even know that it works?

**Every quantity worth measuring about an AI system has no ground truth, and every
quantity with a ground truth is adjacent to the one you care about.**

That sentence is the whole part. *Ground truth* means a single correct answer you can check against. The things you really want to measure do not have one. The things that do have one sit next to what you care about, not on it. "Adjacent" means exactly that: close, but not the same thing.

Here is what that looks like in practice. A summary has no single correct answer. It has a whole space of acceptable ones. A benchmark score has no units until somebody measures a human on the same items. Without that, "72" means nothing. An AI judge agrees with people at exactly the rate people agree with each other, and no better. A retrieval metric measures a stage of the pipeline the user never sees. A success rate for an agent, measured on a single run, mixes together the tasks that always work and the tasks that never do. And the metric your product is really about is observed on only **0.8%** of sessions. In plain words: fewer than one visit in a hundred tells you anything about it.

None of that makes evaluation impossible. It makes it a *design* problem. You choose the measuring tool (the *instrument*). You learn how wrong it can be. And you stop treating its reading as if it were the thing itself. A bathroom scale tells you your weight, not your health.

> **The rule adopted for this part: every metric is a decision rule, and a decision rule
> that does not take its parameters has assumed them.** In plain words: every score quietly makes choices for you. If you do not tell it your choices, it picks some. F1 (a common score that balances two kinds of mistake) assumes that one kind of mistake costs 3 times the other, a 3:1 cost ratio.
> Exact match (counting an answer right only if it matches word for word) assumes an answer length. A reference metric (comparing against one written "correct" answer) assumes that one sample of a good answer is the truth. A
> proxy (an easy number you track in place of the real one) assumes the two move together. Each chapter digs out the hidden assumption and works out what it costs you.

## Where the numbers land

This table is a map of the part. Each row is one headline result, with the chapter where you will find it. You do not need to understand every row yet. Come back to it as you read.

| what | number | chapter |
|---|---|---|
| Scale at which one capability "emerges", at 2 vs 12 answer tokens | **$3$B** vs **$20$B** | {{ch:ev-why-hard}} |
| Correct summaries a single-reference metric marks wrong | **$99.4\%$** | {{ch:ev-why-hard}} |
| Excess cost of F1's threshold at a 40:1 business ratio | **$141\%$** | {{ch:ev-classical-metrics}} |
| Precision gap between two models with identical AUC, at equal recall | **$2.3\times$** | {{ch:ev-classical-metrics}} |
| Year a 4,000-item benchmark stops tracking generational progress | **year 2** | {{ch:ev-llm-benchmarks}} |
| Headroom closed by a scenario scoring 0.470 | **$-23\%$** | {{ch:ev-llm-benchmarks}} |
| Gap compression from a 14% label error rate | **$\times 0.720$** | {{ch:ev-human}} |
| Share of annotator disagreement caused by the guideline | **$37\%$**, at $6\times$ cheaper | {{ch:ev-human}} |
| Judge–human agreement against human–human agreement | **$81\%$** against **$81\%$** | {{ch:ev-llm-judge}} |
| Share of a judge selection loop's reported gain that is real | **$20\%$** | {{ch:ev-llm-judge}} |
| End-to-end value of one point of retrieval recall | **$0.377$** | {{ch:ev-rag}} |
| RAG failures visible to retrieval metrics | **$32.5\%$** | {{ch:ev-rag}} |
| Agent pass^8 against what independence would predict | **$27\%$** against **$1.21\%$** | {{ch:ev-agents}} |
| Outcome-evaluation passes that will not recur | **$24\%$** | {{ch:ev-agents}} |
| Nine instruments: sum of coverages against their union | **$1.827$** against **$0.956$** | {{ch:ev-framework}} |
| Reference-free share of the optimal evaluation budget | **$100\%$** | {{ch:ev-framework}} |
| Days to detect a 3% change on a click against on the outcome | **1.2** against **48.7** | {{ch:ev-online}} |
| Plausible regression gates that cannot detect their own tolerance | **4 of 5** | {{ch:ev-online}} |

A few rows, read out loud. The same model seems to gain a skill at 3 billion parameters or at 20 billion, depending only on whether the answer is 2 tokens or 12 tokens long. A metric that compares against a single written summary marks 99.4% of correct summaries as wrong: almost all of them. Two models with the same AUC score can differ by 2.3 times in precision. And the last row says that 4 out of 5 sensible-looking safety checks cannot actually spot the problem they were built to catch.

## The organising idea

**Every chapter finds an instrument that is precise about something adjacent.**

Earlier parts each had their own kind of broken measuring tool. In {{part:22}} the instruments were silent: they did not report the problem at all. In {{part:23}} they were aimed at the wrong quantity.
In {{part:24}} they reported numbers without saying how far off those numbers could be. This part's instruments are different. They are *accurate*. But they accurately answer a different question from the one you are asking. Think of a very precise thermometer held in the wrong room.

The diagram below lines up each chapter's instrument (left) against the question you actually wanted answered (right).

```text
   CHAPTER                  THE INSTRUMENT IS EXACT ABOUT   THE QUESTION WAS
   ──────────────────────   ─────────────────────────────   ────────────────────────
   212 why hard             this reference answer           any acceptable answer
   213 classical metrics    a 3:1 cost ratio                your cost ratio
   214 benchmarks           a fixed item set, aging         the current frontier
   215 human evaluation     what two annotators agree on    what is true
   216 LLM-as-judge         concordance with annotators     correctness
   217 RAG evaluation       retrieval, then faithfulness    utilisation, then sufficiency
   218 agent evaluation     one run, one outcome            every run, the whole trajectory
   219 the framework        each instrument's own coverage  the union, and the loop's time
   220 online evaluation    a proxy, very precisely         the outcome
```

Read the right column from top to bottom. Every entry is harder to measure than the one to its left. In every case the *reason* is the same. The left column is a property of things the system has already produced, so a computer can check it alone. The right column needs a judgement from outside the system. **The measurable set and the binding set are separated by whether a human has
to say something.** In plain words: the things you can measure cheaply and the things that really decide success are split by one question. Does a person have to weigh in?

## The three through-lines

Three ideas run through every chapter of this part. Here they are up front, so you can spot them as you go.

**First: the escape from every reference problem is a predicate.**

A *reference* is one example of a correct answer that you compare against. A *predicate* is a yes-or-no test that any acceptable answer must pass. {{ch:ev-why-hard}} shows that a reference is just one draw from a whole space of acceptable answers. The only clean way out is to write down an acceptance condition instead. Examples are
{{cite:chen2021humaneval}}'s tests (does the code pass its unit tests?) and {{cite:jimenez2023swebench}}'s issues (is the reported bug actually fixed?). That same result then comes back, unchanged, in four more chapters:

| Chapter | The reference that fails | The predicate that works |
|---|---|---|
| {{ch:ev-why-hard}} | one written summary | a unit test |
| {{ch:ev-rag}} | a gold answer | a faithfulness or utilisation check |
| {{ch:ev-agents}} | a reference trajectory | an invariant on consequences |
| {{ch:ev-framework}} | a labelled evaluation set | schema, execution, invariants |
| {{ch:ev-online}} | a two-sided significance test | a one-sided non-inferiority bound |

This is also why **{{ch:ev-framework}}'s optimal portfolio is 100% reference-free at any
realistic budget.** A *portfolio* here is the mix of checks you choose to pay for. The best mix uses no reference answers at all. That is not a coincidence. It is this same result, with a price attached.

**Second: the same compression arithmetic appears from four unrelated mechanisms.**

Suppose two systems really differ by some amount: the *gap*. In each case below, your measurement multiplies that gap by a factor less than one, so the gap looks smaller than it is. Meanwhile the score itself keeps looking reasonable, so nothing warns you:

| Chapter | Mechanism | Compression |
|---|---|---|
| {{ch:ev-llm-benchmarks}} | contamination makes items uninformative | $\times(1-c)$ |
| {{ch:ev-human}} | label error makes items anti-informative | $\times(1-2e)$ |
| {{ch:ev-llm-judge}} | position bias decides close pairs | $\times$ flip rate |
| {{ch:ev-online}} | proxy correlation | $\times\rho$ |

Here c is the share of test items the model has already seen, e is the label error rate, and the Greek letter rho is the correlation between the proxy and the real outcome.

**Score inflation is a bias you can subtract; gap compression is a loss of signal and there
is nothing to subtract.** In plain words: if every score is 5 points too high, you just take off 5. But if the difference between two systems has been squashed, the information is gone. You cannot get it back by arithmetic. In all four cases the number of test items you need grows as the square of the compression. Halve the visible gap, and you need four times as many items. That is why each of them ends in an item count that nobody has.

**Third: the instrument that gets built is the one that needs nothing external.**

Look at which measurements teams actually build, and why. Faithfulness (does the answer stick to the retrieved documents?) dominates RAG dashboards because it compares two things the pipeline already produced. Exact match dominates because nobody has to argue over a yes-or-no. AUC dominates because it needs no threshold, so nobody has to pick a cut-off. Recall@k dominates because relevance labels already exist. Click-through dominates because it is a side effect of people using the product.

In every case, the property that made the instrument cheap is the same property that made it adjacent. **Self-referential is why it is cheap and why it cannot bound the thing you care
about.** "Self-referential" means it only looks at the system's own outputs. That is what makes it free, and also what stops it from telling you anything firm about the real goal. The chapters that say this most sharply are {{ch:ev-rag}} and
{{ch:ev-online}}.

## What this part does not settle

Some questions stay open. It is better that you know which ones.

**Correlated errors are assumed away everywhere.** Errors are *correlated* when they tend to happen together. The part mostly assumes they do not. That assumption appears between gates, between annotators, between AI judges and the humans that trained them, and between instruments in a portfolio. Each chapter names its assumption. When you correct for it, the result is mostly worse than the hopeful reading, and none of these correlations has been measured.

**Whether judge biases are stable enough to correct for is open.** {{ch:ev-llm-judge}}
argues that it is better to use a test design that the bias cannot affect than to estimate the bias and subtract it. That is the right instinct while nobody knows how big the biases are. It would be the wrong one if their sizes were known.

**The tolerance is never written down.** The *tolerance* is the largest drop in quality you are willing to accept. {{ch:ev-online}}'s capability check needs somebody to state the regression they refuse to ship. That decision is exactly what a significance threshold usually stands in for, without anyone saying so.

**And nobody measures $|A|$.** Here A is the set of acceptable answers to a question, and the bars mean "how many there are". The size of that set is the parameter that
{{ch:ev-why-hard}}, {{ch:ev-rag}} and {{ch:ev-agents}} all depend on. You could estimate it in one afternoon by having two people write answers to the same questions. Yet this book found no published figures for it.

## How to read this part

{{ch:ev-why-hard}} holds up everything else. Its result about reference sampling and its limit on agreement are used in six of the eight chapters that follow. Its conclusion, use a predicate and not a reference, is the single most useful idea to take away from the part.

If you are building a system rather than reading straight through: {{ch:ev-framework}} has a greedy build order, meaning the order in which to add checks so each one gives the most value for its cost. It is short enough to act on directly. The first three instruments in it cost
under 35 per thousand items between them and reach **0.484** coverage. In plain words: three cheap checks already catch nearly half of all problems.

If you already run evaluations and want to know whether they work, go to
{{ch:ev-online}}'s capability check first. For each existing gate, you compare its MDE (*minimum detectable effect*, the smallest change it can reliably notice) against your tolerance. That takes an hour. On the numbers here, it retires four gates in five.
