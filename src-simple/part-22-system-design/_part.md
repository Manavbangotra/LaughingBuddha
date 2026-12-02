---
id: part-22-intro
status: draft
---

## What this part is for

{{part:21}} asked how far a strong verifier gets you. (A *verifier* is a checker that
tells you whether an answer is right.) This part asks a different question. It is the
question that decides whether any of the twenty-one parts before it survives contact
with production. *Production* means the real, live system that real users depend on.

**A language model is nondeterministic, expensive, and occasionally wrong. Normal
system design assumes none of those.** *Nondeterministic* means the same input can give
a different output each time. The problem is not any one of these on its own. It is
all three at once, in the one component the whole system is built around.

Each one has been seen before on its own. Engineers know nondeterminism from
*distributed systems* — systems spread over many machines, where messages arrive in
unpredictable order. They know expense from anything with a cloud bill. What nobody has
seen before is the third property: a component that **succeeds and is wrong**. It
returns `200 OK` (the web's standard "all fine" signal) together with a confident wrong
answer. That one turns out to do the most damage. It is also the one that nothing in
the usual software stack measures.

In plain words: a crashed server is easy to spot. A server that cheerfully gives the
wrong answer looks perfectly healthy.

> **The rule this part follows: every technique is judged by what survives, not by
> whether it still runs.** A cache that serves out-of-date answers still answers
> quickly. A health check on a wrong answer still passes. A retry on a failure of
> meaning still runs. "Survives" means the technique still does the job you adopted it
> for.

## Where the numbers land

The table below lists the headline result of each chapter. You do not need to follow
every row yet. Each one is explained in its own chapter.

| what | number | chapter |
|---|---|---|
| Classical techniques surviving all three properties | nothing above **$36\%$**; health checks **$5\%$** | {{ch:sd-architecture}} |
| A $6\%$ semantic error rate against a $99.9\%$ availability budget | **$61\times$** overspend, dashboard reads $99.900\%$ | {{ch:sd-architecture}} |
| Cascade with a perfect judge vs the expensive model alone | **$97.5\%$** against **$91\%$**, at **$33\%$** of cost | {{ch:sd-routing-caching}} |
| Six workloads, identical mean service time | **$74.9\%$** down to **$45.1\%$** sustainable utilisation | {{ch:sd-async}} |
| A $1.3\%$ per-call tail, fanned out $20$ ways | **$23.0\%$** of requests | {{ch:sd-retrieval-agents}} |
| Corpus $1{,}000 \to 10$M, fixed retriever | coverage **$55.5\% \to 17.2\%$**, precision **$4\% \to 100\%$** | {{ch:sd-retrieval-agents}} |
| Storage placed by access shape vs left in the database | **$2.9\times$**, all of it in two items | {{ch:sd-storage}} |
| Agent on a service account | **$50.8\%$** of blast radius unreachable by the invoking user | {{ch:sd-apis-auth}} |
| Uniform three-retry policy | **$65\%$** of budget to the two worst categories | {{ch:sd-fault-tolerance}} |
| Sum of per-stage p99s vs true system p99 | **$1.27\times$**; all six stages "fail" while the system passes | {{ch:sd-latency}} |

Some quick guides to reading it. A *p99* is the 99th percentile — the time that 99 out
of 100 requests beat. A *cascade* tries a cheap model first and only calls the
expensive one when needed. *Blast radius* is how much damage one mistake can reach. The
61× row says something striking: the system overspends its error allowance
sixty-one times over, yet the dashboard still shows a perfect-looking 99.900%.

## The organising idea

**Every chapter in this part finds a metric that is accurate about its own quantity
and silent about the one that decides whether the system is working.**

A *metric* is a number you track, like uptime or average speed. The metric is not
lying about what it measures. It is just measuring the wrong thing.

This is not a matter of style or repetition. It follows directly from the third
property. When failure is invisible to your instruments, every instrument keeps
reporting that all is well. And instruments are what teams manage by. In plain words:
if the fuel gauge only reads "engine running", you will not notice the tank is empty.

```text
   CHAPTER                  THE INSTRUMENT THAT LIES    WHAT IT MISSES
   ──────────────────────   ─────────────────────────   ─────────────────────────
   189 architecture         availability                semantic failure
   190 routing, caching     cost saved, hit rate        accuracy given up
   191 async, streaming     % latency streaming saved   seconds users wait
   192 retrieval at scale   precision@k                 fact coverage
   193 storage              per-store health            disagreement between stores
   194 APIs, rate limiting  requests per minute         cost per minute
   195 fault tolerance      retry success rate          value per retry, by kind
   196 latency              per-stage p99 compliance    what the system absorbs
```

Read the middle column from top to bottom. In every row the instrument that fails is
the *default* one. It is the metric your tools give you without being asked — the
number on the dashboard someone already built. **The second instrument, the one that
catches the real problem, always has to be built on purpose. It never comes free with
the platform.**

## The two through-lines

Two ideas run through every chapter in this part.

**First: heterogeneity does not average out, it concentrates.**

*Heterogeneity* means the items are not all alike. Some requests are cheap, some are
very expensive; some failures can be fixed by retrying, some never can.

Suppose you design a control for a population where everything is alike. Then you use
it on a mixed population. It does not just do an average job. It does its worst job
exactly where the population is most extreme, because the extreme cases eat up the
control's capacity. Three examples follow. The retry budget flows to failures that can
never be fixed, *because* they can never be fixed — they keep coming back
({{ch:sd-fault-tolerance}}). The rate limit sizes itself to the most expensive request
and starves everyone else ({{ch:sd-apis-auth}}). The time spent waiting in a queue is
set by the *second moment* (how spread out the service times are), not the *first*
(their average) ({{ch:sd-async}}). It is the same mechanism in three layers of the
system.

**Second: the fix that works usually changes the shape of a distribution. The fix that
fails is the one your instinct to optimise reaches for first.**

A *distribution* here means the whole spread of values — not just the average, but how
wide and how lopsided it is.

| Chapter | The instinct | What actually works |
|---|---|---|
| {{ch:sd-architecture}} | one boundary, model behind it | interleave; the good stages are not contiguous |
| {{ch:sd-async}} | add capacity | reduce service-time variance |
| {{ch:sd-retrieval-agents}} | optimise the slow dependency | hedge the tail; reorder the context |
| {{ch:sd-storage}} | speed up the pipeline | remove the deepest derived copy |
| {{ch:sd-apis-auth}} | rebuild delegation | remove two tools |
| {{ch:sd-fault-tolerance}} | tune the retry count | classify the failure first |
| {{ch:sd-latency}} | optimise the widest bar | narrow the noisiest stage |

In every row the instinct makes sense, costs a lot, and is beaten by something cheaper.
A measurement would have pointed to that cheaper option. This pattern is worth naming
because it predicts things. When the obvious fix for latency (delay), cost, or
reliability looks expensive, a fix based on shape is usually available. And usually
nobody has priced it yet.

## What this part does not settle

Three things are still truly open. It is better to say so than to pretend the story is
finished.

**How to design the second instrument.** {{ch:sd-fault-tolerance}} prices a sampled
check of meaning — a *semantic monitor* that looks at a small sample of answers — at
**$0.5\%$** of traffic, and shows it is affordable. It does not settle what the judge
should be, how to keep it *calibrated* (honest about how sure it is), or how to stop the
sample from drifting away from real traffic. All of these are open problems.

**Correlation.** Every model in this part assumes *independence* somewhere — that one
event does not affect another. It assumes this across stages, across parallel calls,
across retries, and across derived copies of data. Real systems share infrastructure,
so one fault can hit many parts at once. The assumption then fails, and it fails in
different directions for latency and for reliability. Each chapter states its
correction, but none of them is measured.

**Where the boundary moves.** The interleaving result in {{ch:sd-architecture}} depends
on what each stage costs and how much it covers. Both change as models get cheaper and
ordinary (deterministic) tools get better. The method will still work. The specific
answer has a shelf life, like food with a use-by date.

## How to read this part

The chapters are in an order where each chapter's failing instrument is introduced
before the chapter that has to work around it. {{ch:sd-architecture}} holds up all seven
chapters after it. Do not skip it.

You may be fixing a live system rather than reading straight through. If so, go to
{{ch:sd-latency}} and {{ch:sd-fault-tolerance}}. They hold the two cheapest diagnostic
checks in the part: a ranking of efficiency per week, and a breakdown of failures by
kind. You can compute both from data you already have.
