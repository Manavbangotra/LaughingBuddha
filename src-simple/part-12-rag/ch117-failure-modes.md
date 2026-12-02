---
id: rag-failures
number: 117
part: XII
tier: full
status: draft
requires: [rag-why, rag-ingestion, rag-chunking, rag-indexing, rag-generation,
           rag-query-understanding, rag-advanced-retrieval, rag-corrective,
           rag-agentic, rag-structured, llm-hallucination]
provides: [stage-localisation, oracle-substitution, prefix-gap-decomposition,
           symptom-stage-collapse, diagnostic-probes, rag-debugging-procedure]
citations: [barnett2024sevenfailures, es2023ragas, gao2023ragsurvey,
            liu2023lost, lewis2020rag]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Write a RAG pipeline's accuracy as a *cascade* — a series of stages where each
  one must work for the next to matter. (RAG, retrieval-augmented generation,
  means a model that answers using documents it fetches.) You will show that the
  gain from improving any one stage is proportional to the product of all the
  others. So you must find the broken stage (*localisation*) before you try to
  improve anything (*optimisation*).
- Show that swapping in a perfect version of one stage at a time (*one-at-a-time
  oracle substitution*) is **biased against downstream stages** — the later ones
  in the pipeline. Show that swapping stages in one after another, cumulatively
  (*prefix substitution*), splits the gap exactly.
- Prove that the symptoms a user can report do not tell you which stage failed,
  and measure how badly they mislead.
- Design four *probes* — quick checks that read the system's *state* instead of
  its output — and use them to pin down a single failure about 95% of the time.
- Run the whole procedure as a repeatable routine, not as a fresh investigation
  each time.

## 2. Why This Matters

This is the chapter this whole part of the book exists for.

Eleven chapters have each fixed one thing. But in real use you do not have "a
chunking problem" or "a retrieval problem". You have a **user saying the answer
was wrong**. And there are four or five stages that could have caused it, each
with fixes that have nothing in common. Re-chunking will not help a document that
was never loaded into the system. A better embedding model will not help a
generator that ignores the context it was given.

Two things make this harder than debugging ordinary software. Both are worth
naming.

**The output reads smoothly no matter which stage failed.** A missing document, a
chunk that cannot be found, a failed retrieval, and a generator that ignored good
context all produce a confident paragraph. {{sec:9-practical-example}} measures
what that means. The best *possible* classifier that sees only the symptom names
the right stage **51%** of the time. That is barely better than a coin flip. And
it never once names an ingestion or indexing failure, because their symptoms look
exactly like retrieval's.

**And the stages hide each other.** The obvious way to find the weak point is
this: replace one stage with a perfect version and see how much the score rises.
That method is **biased**, and biased in the expensive direction.
{{sec:9-practical-example}} finds a stage worth 0.121 when measured alone, but
**0.250** when measured in repair order. Its room for improvement (*headroom*)
was hidden behind a broken stage earlier in the pipeline. A team that trusts the
naive numbers works on the pipeline in an order that keeps disappointing.

{{cite:barnett2024sevenfailures}} is one of very few sources about how RAG
systems fail, rather than about techniques. Its central claim is the honest one:
**you can only really validate a RAG system while it is running in real use.**
This chapter gives you the procedure to follow when real use tells you something
is wrong.

## 3. Prerequisites

You need all of {{part:12}}, because the diagnosis covers all its stages. In
particular:

- {{ch:rag-ingestion}} for {{eq:ingestion-loss}} and {{eq:true-recall}}. This is
  the stage nobody measures.
- {{ch:rag-indexing}} for {{eq:index-staleness}}.
- {{ch:rag-generation}} for {{eq:attribution-rate}}, and for why a wrong answer
  still comes with citations.
- {{ch:rag-corrective}} for *graders*. These are tools for diagnosis as well as
  for handling failures.
- {{ch:llm-hallucination}} for {{eq:groundedness}}.

## 4. Intuitive Explanation

### One symptom, five causes, five unrelated fixes

A user reports: *"It told me our EMEA refund window is 14 days. It's 30."*

Five different things could have happened. They are genuinely different bugs:

```text
   1. INGESTION   the policy PDF's table never parsed; "30 days" is not
                  in the corpus at all                      -> fix the parser
   2. INDEXING    it parsed, but the chunk splitting put "30" in one chunk
                  and "refund window" in another            -> fix chunking
   3. RETRIEVAL   the chunk exists and is findable, and the query "refund
                  window EMEA" did not rank it top-k        -> fix retrieval
   4. GENERATION  the right chunk was in the prompt and the model answered
                  from its own priors                       -> fix the prompt
   5. THE CORPUS  the document really does say 14 days, and it is out of
                  date                                      -> fix the source
```

**The answer looked the same in all five cases.** That is the problem this
chapter solves. Stage 5 is worth keeping on the list. There, the RAG system works
correctly and faithfully reports an out-of-date (*stale*) document. That is the
one failure no amount of retrieval engineering can touch.

### The two questions, and they are different

**"Which stage should we work on?"** is a question about a *distribution* — a
whole collection — of questions. You answer it by measuring headroom over an
evaluation set. You do this weekly.

**"What went wrong with this query?"** is a question about *one* query. You answer
it by probing the system's state. You do this daily, and it is what the on-call
engineer (the person handling problems that day) needs.

The two questions need different tools. Mixing them up is why RAG debugging so
often turns into re-reading prompts. The rest of the chapter builds one tool for
each.

### Why localisation has to come first

Stages multiply. Suppose ingestion works 0.55 of the time. Then **45% of queries
are already lost before retrieval even runs**. So a heroic improvement in
retrieval moves end-to-end accuracy by almost nothing. The team that made it will
decide retrieval was not the problem. It was not — *yet*.

The general rule: **the gain from improving a stage is proportional to the product
of every other stage.** Work on the wrong one and the gain is not just small. It
is close to zero. This is why "we tried a better embedding model and it did
nothing" is such a common report. And it is why that report usually tells you
nothing about the embedding model. In plain words: polishing the second link of a
chain does not help if the first link is snapped.

### Why symptoms cannot localise, and states can

Here is the observation this whole chapter rests on:

> The stages are nearly **indistinguishable in their output** and perfectly
> **distinguishable in their state.**

A chunk is either in the index or it is not. You can check that in milliseconds,
with no judgement needed. Whether a wrong answer "feels like" a retrieval problem
is a judgement. {{sec:9-practical-example}} shows that judgement is worth about
as much as guessing.

So the move in diagnosis is always the same: **stop studying the answer, and go
and look at the thing (the *artefact*) the stage was supposed to produce.** Four
such checks get you to 95%. It is like a mechanic who stops listening to the
noise and opens the bonnet.

## 5. Formal Explanation

### 5.1 The pipeline as a cascade

Let $p_1, \dots, p_n$ be the chance that each stage succeeds, given that the stages
before it succeeded. Let $\lambda$
be the **parametric leak**. This is the chance that the generator answers
correctly anyway, from what it learned in training (its *weights*), even though
the pipeline failed to deliver the right text.

$$ E = \Big(\prod_{i=1}^{n-1} p_i\Big) p_n \;+\; \Big(1 - \prod_{i=1}^{n-1} p_i\Big) \lambda\, p_n $$ (eq:stage-cascade)

The leak is small but it matters. It is why {{eq:stage-cascade}} is not purely a
product. It is also why a broken RAG system still seems to work now and then. And
it is {{ch:rag-corrective}}'s *parametric fallback* — answering from memory —
turning up without being invited.

Now take the derivative with respect to $p_j$ for a stage before the generator. This asks: how
much does the total go up if this one stage gets a little better?

$$ \frac{\partial E}{\partial p_j} = (1 - \lambda)\, p_n \prod_{i \ne j,\, i < n} p_i $$ (eq:marginal-stage-value)

**The gain from a stage is proportional to the product of all the others.** At
$p_{\text{ingestion}} = 0.55$, every improvement further down is multiplied by
0.55 before it reaches the user. {{eq:marginal-stage-value}} is the formal reason
you must localise before you optimise. It says more than "find the bottleneck".
There is no single bottleneck. There is a *product*, and every factor scales every
other one.

### 5.2 Oracle substitution

Define the score you get when the stages in set $A$ are replaced by perfect
versions:

$$ E(A) = E\big(p_i = 1 \;\forall i \in A\big), \qquad E(\varnothing) = E, \qquad E(\text{all}) = \text{ceiling} $$ (eq:oracle-substitution)

The **individual headroom** of stage $j$ is $H_j = E(\{j\}) - E(\varnothing)$. In
plain words: how much the score rises if you make just that stage perfect. This is
the number most teams compute. It has two problems.

$$ \sum_j H_j \ne E(\text{all}) - E(\varnothing) $$ (eq:individual-overlap)

First, the individual headrooms **do not add up to the gap**. They overlap.
Suppose two stages are both broken for some query. Then fixing either one alone
still leaves that query lost, so neither gets credit for it. Second, and worse,
the error leans one way:

$$ H_j \;\le\; \Delta_j \equiv E\big(\{1..j\}\big) - E\big(\{1..j{-}1\}\big) \quad\text{for downstream } j $$ (eq:downstream-underrating)

**Swapping one stage at a time always under-rates the later stages.** Their
headroom is hidden by whatever is broken before them.

### 5.3 Prefix substitution decomposes exactly

Put the stages in order and swap in perfect versions one after another, keeping
earlier swaps in place. The increments *telescope* — the middle terms cancel, like
a collapsing telescope:

$$ \sum_{j=1}^{n} \Delta_j = \sum_{j=1}^{n} \Big[E(\{1..j\}) - E(\{1..j{-}1\})\Big] = E(\text{all}) - E(\varnothing) $$ (eq:prefix-decomposition)

**That is exactly the gap, with no overlap and nothing left over.** Each $\Delta_j$ is measured
in a world where every earlier stage already works. That is exactly the world in
which you will be fixing stage $j$, because repairs happen in pipeline order.

> **The honest caveat.** {{eq:prefix-decomposition}} telescopes for *any* order.
> So the *total* does not depend on the order, but how you *share it out* between
> stages does. Pipeline order is used because repairs must happen in that order:
> you cannot fix retrieval for a document that was never ingested. The share-out
> that does not depend on order is the *Shapley value*, a fair-credit rule from
> game theory, computed over every subset of stages. It needs $2^n$ evaluations.

### 5.4 Symptoms do not identify stages

Let $S$ be the symptom you can observe and $C$ the true cause. If you diagnose
from the symptom alone, the best you can ever do is the *Bayes-optimal
classifier*. This rule picks the cause that is most likely, given both how common
each cause is and how well it explains the symptom:

$$ \hat{C}(s) = \arg\max_c \Prob[C = c]\,\Prob[S = s \mid C = c] $$ (eq:map-triage)

Its accuracy is limited by how different the *likelihoods* are — how differently
each cause shows up as symptoms. For RAG, they barely differ:

$$ \Prob[S \mid C = \text{ingestion}] \;\approx\; \Prob[S \mid C = \text{indexing}] \;\approx\; \Prob[S \mid C = \text{retrieval}] $$ (eq:symptom-collapse)

That is because all three causes deliver *no relevant context* to the generator.
The generator then behaves the same way in every case. {{sec:9-practical-example}}
measures the resulting ceiling at **0.514**. Ingestion and indexing are never
named at all.

**One symptom escapes {{eq:symptom-collapse}}**, and it is worth building a
triage form around: *the answer contradicts the retrieved text*. For that to
happen, the right text must have arrived. So this symptom points at generation
specifically. And you can measure it automatically, as
{{ch:rag-generation}}'s {{eq:post-verification-rate}}.

### 5.5 Probes read state, not output

A probe answers a yes/no question about an artefact:

$$ \begin{aligned} \pi_1 &: \text{is the gold text in the parsed corpus?} \\ \pi_2 &: \text{is it inside an indexed chunk?} \\ \pi_3 &: \text{did that chunk return for this query?} \\ \pi_4 &: \text{given that chunk in the prompt, does the model answer correctly?} \end{aligned} $$ (eq:diagnostic-probes)

Each probe gives you a *fact*, not a judgement. The first three cost a text
search and a retrieval call. Run them in pipeline order and stop at the first one
that fails (*early exit*). That tells you the first stage that failed:

$$ \hat{C} = \min\{\, j : \pi_j = \text{false} \,\} $$ (eq:probe-attribution)

{{sec:9-practical-example}} measures **0.952** for this method, against 0.514 for
the symptom.

$$ \boxed{\text{stages are indistinguishable in output and distinguishable in state}} $$ (eq:state-versus-output)

### 5.6 The fifth stage

{{eq:diagnostic-probes}} assumes that a *correct ("gold") text exists*. When $\pi_1$ fails, two different worlds fit the facts. Either the document was parsed
badly, or **the corpus — your document collection — is simply wrong or out of
date**. {{ch:rag-why}}'s {{eq:rag-ceiling}} says the system can be no better than
what the corpus contains. So:

$$ \pi_0 : \text{does any document in the source system state the correct answer?} $$ (eq:corpus-probe)

**Run $\pi_0$ first.** It is the cheapest probe. It is also the only one whose
failure means the RAG system is working correctly and the answer is still wrong.

## 6. Mathematical Foundation

### 6.1 Marginal value, worked

Take $p = (0.55, 0.90, 0.80, 0.75)$ and $\lambda = 0.12$. The chance that the
pipeline delivers the right text is
$0.55 \times 0.90 \times 0.80 = 0.396$, so

$$ E = 0.396 \times 0.75 + 0.604 \times 0.12 \times 0.75 = 0.297 + 0.054 = 0.351 $$ (eq:cascade-worked)

That compares with 0.349 in simulation. Now look at the gain from a ten-point
improvement in each early stage, using {{eq:marginal-stage-value}}:

$$ \Delta_{\text{ingest}} = 0.10 \times 0.88 \times 0.72 \times 0.66 = 0.042, \qquad \Delta_{\text{retr}} = 0.10 \times 0.88 \times 0.495 \times 0.66 = 0.029 $$ (eq:marginal-worked)

using $(1-\lambda)p_n = 0.66$ and the matching partial products. **The same
ten-point improvement is worth 45% more at the ingestion stage than at
retrieval.** That is purely because of what sits around each stage. Notice that
nothing about how hard the two projects are enters this sum. That is the point:
the order to work in is a property of the pipeline, not of the work.

### 6.2 Why individual headroom under-rates the tail

Take two stages, $p_1$ and $p_2$, and ignore the leak. Then
$E = p_1 p_2$ and

$$ H_1 = p_2(1 - p_1), \qquad H_2 = p_1(1 - p_2), \qquad H_1 + H_2 = p_1 + p_2 - 2p_1p_2 $$ (eq:two-stage-headroom)

while the gap is $1 - p_1 p_2$. The shortfall is

$$ (1 - p_1p_2) - (H_1 + H_2) = (1-p_1)(1-p_2) $$ (eq:headroom-shortfall)

That is **exactly the chance that both stages fail**. These are the queries no
single fix rescues, so nobody gets credit for them. At $p_1 = 0.55$, $p_2 = 0.75$ that is $0.45 \times
0.25 = 0.113$ — an eighth of the whole range, and invisible in a
one-at-a-time breakdown.

It is worse for the later stage in particular. $H_2$ is scaled by
$p_1$ — the broken stage — while $\Delta_2$ is scaled by 1.

$$ \frac{\Delta_2}{H_2} = \frac{1}{p_1} $$ (eq:underrating-factor)

At $p_1 = 0.55$ the second stage is under-rated by a factor of **1.8**. In other
words, it looks only about half as valuable as it really is. The measured ratio
in {{sec:9-practical-example}} is 0.250 / 0.121 ≈ 2.1. The extra comes from the
two stages in between.

> **MATH NOTE:** {{eq:underrating-factor}} says the bias is worst exactly when the
> earlier stage is most broken. That is exactly when a team is most likely to be
> running this diagnosis. So the tool is least trustworthy just when you need it
> most. That is a good reason to prefer {{eq:prefix-decomposition}}, even though
> it costs $n$ evaluations instead of
> $n$… which is to say, it costs exactly the same. There is no reason to use the
> biased version.

### 6.3 The information in a symptom

From {{eq:symptom-collapse}}: if three of the four causes produce the same
symptoms, the symptom carries no information to tell them apart. The *MAP rule*
(pick the cause with the highest probability) then sends all three to whichever
is most common. With *priors* — how common each cause is before you look —
of $(0.22, 0.13, 0.40, 0.25)$, all of that lumped-together share goes to
retrieval. So:

$$ \text{accuracy} \approx \underbrace{0.40}_{\text{retrieval, right by default}} + \underbrace{0.25 \times 0.74}_{\text{generation, genuinely separable}} \approx 0.585 $$ (eq:triage-ceiling)

That compares with a measured 0.514. The difference comes from the generation
symptom leaking into the lumped group. **Both numbers say the same thing.** A
triage based on symptoms is just a guess from how common each cause is, dressed
up with extra steps. And it will never name two of your four stages.

## 7. Internal Mechanics

```mermaid {#fig:rag-diagnosis caption="The procedure. Probes run in pipeline order with early exit, and each reads an artefact rather than judging an answer (eq:state-versus-output). The pi-0 branch is the one most procedures omit: a correctly functioning system faithfully reporting a stale document is not a retrieval bug, and no retrieval work will fix it."}
flowchart TB
    F["a wrong answer"] --> P0{"does any source document<br/>state the correct answer?"}
    P0 -->|"no"| C0["NOT a RAG bug:<br/>the corpus is wrong or stale"]
    P0 -->|"yes"| P1{"is the gold text in<br/>the parsed corpus?"}
    P1 -->|"no"| C1["INGESTION<br/>fix the parser"]
    P1 -->|"yes"| P2{"is it inside an<br/>indexed chunk?"}
    P2 -->|"no"| C2["INDEXING / CHUNKING<br/>fix boundaries or refresh"]
    P2 -->|"yes"| P3{"did that chunk return<br/>for this query?"}
    P3 -->|"no"| C3["RETRIEVAL<br/>query, hybrid, rerank"]
    P3 -->|"yes"| P4{"with that chunk in the prompt,<br/>is the answer right?"}
    P4 -->|"no"| C4["GENERATION<br/>prompt, ordering, budget"]
    P4 -->|"yes"| C5["NON-DETERMINISM<br/>or a stale reproduction"]
```

### 7.1 The four probes, concretely

| Probe | How to run it | Cost |
|---|---|---|
| $\pi_0$ | search the *source system* for the fact | a human minute |
| $\pi_1$ | exact-string grep over the parsed text store | milliseconds |
| $\pi_2$ | look the text up in the chunk store; check the chunk is whole | milliseconds |
| $\pi_3$ | run the query, check whether that chunk id is in the results | one retrieval |
| $\pi_4$ | put the gold chunk in the prompt and re-generate | one LLM call |

**Keeping the parsed text store is what makes $\pi_1$ possible.** (The parsed text
store holds the text your parser extracted, before it was cut into chunks.) It is
the single most valuable piece of debugging infrastructure in a RAG system. Some
systems parse straight into chunks and throw away the text in between. They can
never tell an ingestion failure from a chunking failure — not once, ever.

### 7.2 The last box is not a joke

Sometimes all four probes pass and the answer was still wrong. The usual causes
are ordinary, so check them before anything clever:

- The *temperature* (the setting for how random the output is) was above zero,
  and the prompt was genuinely ambiguous.
- The index version was different between the failing request and your attempt
  to reproduce it.
- A per-customer (*per-tenant*) filter ({{ch:rag-indexing}}) applied for the user
  but not for you.
- The conversation history changed the query that was actually run.

**The fourth one is the most common and the least often checked.** In a
multi-turn system, the retrieval query is not what the user typed. The system
rewrites it using the conversation so far. {{ch:rag-query-understanding}} showed
this, and reproduction scripts often ignore it.

### 7.3 Fixes by stage

| Stage | The fixes, in order of usual return |
|---|---|
| corpus | fix the source; add freshness metadata; make staleness visible in the answer |
| ingestion | better parser for the failing format; measure {{eq:ingestion-loss}}; consider visual retrieval ({{ch:rag-structured}}) |
| indexing | chunk boundaries; heading-path augmentation; incremental refresh; check {{eq:index-staleness}} |
| retrieval | hybrid ({{ch:emb-hybrid}}); rerank ({{ch:emb-reranking}}); query rewriting ({{ch:rag-query-understanding}}); parent–child ({{ch:rag-advanced-retrieval}}) |
| generation | ordering ({{eq:u-shape-ordering}}); explicit abstention instructions; smaller $k$; citation verification |

**Notice how little the rows overlap.** That is the whole reason finding the
stage is worth this much effort. A fix from the wrong row does not help a little.
It does nothing at all. It is like taking cough medicine for a broken leg.

## 8. Implementation

```python {tier=A name=stage-attribution-ladder}
"""Which stage to fix, and why the obvious way of deciding is biased.

A RAG pipeline is a chain of stages, and end-to-end accuracy tells you nothing
about which one is losing the queries. The standard localisation move is ORACLE
SUBSTITUTION: replace one stage with a perfect version and see how much the score
rises (eq:oracle-substitution).

Done one stage at a time, that measurement is biased in a direction that matters:
a downstream stage's headroom is HIDDEN while an upstream stage is broken, so the
procedure systematically under-rates exactly the stages you will need to fix
second (eq:downstream-underrating). Substituting a cumulative PREFIX of stages
instead gives increments that telescope, and therefore decompose the total gap
exactly (eq:prefix-decomposition).

This listing measures both on the same pipeline and compares the rankings.
"""
import numpy as np

rng = np.random.default_rng(97)

N = 200_000
STAGES = ("ingestion", "indexing", "retrieval", "generation")

# Per-stage conditional success. Ingestion is the badly broken one here, which is
# common and rarely where teams look first (ch:rag-ingestion).
BASE = {"ingestion": 0.55, "indexing": 0.90, "retrieval": 0.80, "generation": 0.75}

# The generator sometimes answers correctly from its own weights even when
# retrieval failed. That leak is what makes the pipeline non-multiplicative, and
# it is why this has to be simulated rather than multiplied out.
PARAMETRIC_LEAK = 0.12


def score(p):
    """End-to-end accuracy of the pipeline with per-stage success rates p."""
    reached = np.ones(N, dtype=bool)
    for s in ("ingestion", "indexing", "retrieval"):
        reached &= rng.random(N) < p[s]
    gen_ok = rng.random(N) < p["generation"]
    leak = (~reached) & (rng.random(N) < PARAMETRIC_LEAK) & gen_ok
    return float(((reached & gen_ok) | leak).mean())


def with_oracle(subset):
    p = dict(BASE)
    for s in subset:
        p[s] = 1.0
    return p


base = score(BASE)
ceiling = score(with_oracle(STAGES))

print(f"pipeline: " + ", ".join(f"{s} {BASE[s]:.2f}" for s in STAGES))
print(f"end-to-end accuracy {base:.3f}; perfect-pipeline ceiling {ceiling:.3f}; "
      f"gap {ceiling - base:.3f}\n")

print(f"{'stage':<14}{'fix it alone':>15}{'fix it in order':>18}{'':>4}"
      f"{'naive rank':>12}{'true rank':>11}")
print("-" * 74)

single = {s: score(with_oracle([s])) - base for s in STAGES}

prefix, prev = {}, base
for i, s in enumerate(STAGES):
    cur = score(with_oracle(STAGES[:i + 1]))
    prefix[s] = cur - prev
    prev = cur

naive_rank = {s: i + 1 for i, s in enumerate(sorted(STAGES, key=lambda x: -single[x]))}
true_rank = {s: i + 1 for i, s in enumerate(sorted(STAGES, key=lambda x: -prefix[x]))}

for s in STAGES:
    print(f"{s:<14}{single[s]:>15.3f}{prefix[s]:>18.3f}{'':>4}"
          f"{naive_rank[s]:>12}{true_rank[s]:>11}")

print("-" * 74)
print(f"{'sum':<14}{sum(single.values()):>15.3f}{sum(prefix.values()):>18.3f}"
      f"     (gap is {ceiling - base:.3f})")

print(f"""
Look at the two sums before anything else. The prefix increments add to
{sum(prefix.values()):.3f}, which is the gap exactly -- they telescope, because
each one is measured against a pipeline in which every earlier stage is already
perfect. The one-at-a-time jumps add to {sum(single.values()):.3f}, which is not
the gap and is not meant to be: those measurements overlap, and reporting them as
a breakdown implies an additivity they do not have.

The bias has a direction, and it is the direction that costs you. Fixing
generation alone is worth {single['generation']:.3f}, which looks like the
smallest project on the board. Fixed IN ORDER -- after the upstream stages are
working -- the same stage is worth {prefix['generation']:.3f}. The headroom was
always there; it was hidden, because a query the ingester dropped fails whether
or not the generator is any good.

So the one-at-a-time procedure systematically under-rates downstream stages while
anything upstream is broken. That is not a small distortion: here it changes the
ranking, and a team following the naive numbers would work through the pipeline
in an order that keeps under-delivering, because each fix unmasks the next.

One honesty note about the right-hand column before using it. Prefix increments
telescope for ANY ordering of the stages, so they always sum to the gap -- but
how much of the gap each stage is credited with DOES depend on the order chosen.
Pipeline order is used here because it is the order in which repairs actually
have to happen: you cannot fix retrieval for a document that was never ingested.
A fully order-free attribution is the Shapley value over stage subsets, which
costs 2^n evaluations and, for four stages, mostly confirms the same ranking.

The rule that follows is simple and worth stating plainly. LOCALISE IN PIPELINE
ORDER. Fix the earliest broken stage first, then re-measure everything -- the
measurements downstream of a repair are stale the moment the repair lands. A
diagnosis that took a day is worth repeating after every fix, and a dashboard
that reports one-at-a-time headroom for four stages simultaneously is reporting
four numbers that were never simultaneously true.""")
```

The first listing chooses which project to work on. The second is the one an
on-call engineer runs on a single complaint.

```python {tier=A name=symptom-versus-probe}
"""Diagnosing ONE failing query: why the symptom does not tell you the stage.

The previous listing decided which stage to work on across a whole evaluation
set. This one is the other job, and the one that actually arrives on a Tuesday:
a user reports a bad answer, and something has to decide which stage lost it.

The obstacle is that a RAG pipeline emits the same few symptoms whatever broke.
A fabricated answer looks identical whether the document was never ingested,
never retrieved, or retrieved and ignored -- because the generator writes fluent
prose in all three cases (eq:symptom-collapse). This listing measures how much a
symptom is worth, then measures four cheap PROBES against it
(eq:diagnostic-probes).
"""
import numpy as np

rng = np.random.default_rng(2024)

N = 60_000
STAGES = ["ingestion", "indexing", "retrieval", "generation"]
SYMPTOMS = ["fabricated", "says-not-found", "contradicts-source", "partial"]

# How often each stage is the true culprit.
PRIOR = np.array([0.22, 0.13, 0.40, 0.25])

# P(symptom | stage). Rows are stages. The first three rows are nearly identical
# in their first two columns, and that is the whole problem: the symptoms a user
# can report do not separate the stages that produce them.
LIKELIHOOD = np.array([
    [0.50, 0.38, 0.02, 0.10],      # ingestion: gone from the corpus entirely
    [0.46, 0.36, 0.04, 0.14],      # indexing: present but unfindable
    [0.48, 0.34, 0.04, 0.14],      # retrieval: findable but not found
    [0.20, 0.06, 0.46, 0.28],      # generation: it had the text and misused it
])

# Probe reliability. Probes read the SYSTEM, not the answer, which is why they
# separate stages that the answer cannot (eq:state-versus-output).
PROBE_ACC = {"in_corpus": 0.97, "in_index": 0.93, "in_topk": 0.98, "used": 0.90}

truth = rng.choice(len(STAGES), size=N, p=PRIOR)
symptom = np.array([rng.choice(len(SYMPTOMS), p=LIKELIHOOD[t]) for t in truth])


def guess_from_symptom():
    """The best possible symptom-only classifier: maximum a posteriori under the
    true generative model (eq:map-triage). No real triage does better."""
    post = PRIOR[:, None] * LIKELIHOOD          # stage x symptom
    best = post.argmax(axis=0)
    return best[symptom]


def guess_from_probes():
    """Four checks, run in pipeline order, each answering one yes/no question
    about the system rather than about the answer:

      in_corpus : does the gold text exist anywhere in the parsed corpus?
      in_index  : is it in a chunk that the index actually holds?
      in_topk   : did that chunk come back for this query?
      used      : given the gold chunk in the prompt, does the model answer?
    """
    out = np.empty(N, dtype=int)
    noisy = {k: rng.random(N) < v for k, v in PROBE_ACC.items()}
    for i in range(N):
        t = truth[i]
        # A probe fails at the broken stage; upstream probes pass. Each probe
        # reports correctly with its own accuracy (eq:probe-attribution).
        if t == 0:
            out[i] = 0 if noisy["in_corpus"][i] else 1
        elif t == 1:
            out[i] = 1 if noisy["in_index"][i] else 2
        elif t == 2:
            out[i] = 2 if noisy["in_topk"][i] else 3
        else:
            out[i] = 3 if noisy["used"][i] else 2
    return out


def confusion(pred, title):
    print(f"\n{title}   accuracy {float((pred == truth).mean()):.3f}")
    print(f"{'true \\ called':<16}" + "".join(f"{s[:9]:>12}" for s in STAGES))
    for i, s in enumerate(STAGES):
        row = [(float(((truth == i) & (pred == j)).sum())
                / max((truth == i).sum(), 1)) for j in range(len(STAGES))]
        print(f"{s:<16}" + "".join(f"{v:>12.2f}" for v in row))


print(f"{N:,} failing queries. True stage prior: "
      + ", ".join(f"{s} {p:.0%}" for s, p in zip(STAGES, PRIOR)))

confusion(guess_from_symptom(), "SYMPTOM ONLY (optimal MAP classifier)")
confusion(guess_from_probes(), "FOUR PROBES, in pipeline order")

print("""
The first matrix is the ceiling on what the reported symptom can tell you, and it
is low. It is not a bad classifier -- it is the OPTIMAL one under the true
generative model, so no amount of prompt engineering on a triage rubric beats it.
Read the first three rows: ingestion, indexing and retrieval failures produce
almost the same symptom distribution, so the classifier gives up and assigns
nearly all of them to whichever is most common. Two entire stages are effectively
invisible -- the ingestion and indexing COLUMNS are empty, which means this
procedure will never once name them, no matter how many tickets it processes.

The one useful signal is in the last row. "The answer contradicts the text that
was retrieved" genuinely does discriminate, because it is the only symptom that
requires the right text to have ARRIVED. That is worth building into a triage
form, and ch:rag-generation's citation verification computes it automatically.
Everything else a user can tell you is close to noise.

The second matrix is what four yes/no probes buy, and the jump is the point of
the chapter: 0.514 to 0.952. Each probe interrogates the SYSTEM rather than the
answer -- is the text in the corpus, is it in the index, did it come back, was it
used. None requires a judgement about quality, all four are cheap, and together
they locate the failure almost exactly.

Note why they work where the symptom does not. The stages are indistinguishable
in their OUTPUT and perfectly distinguishable in their STATE -- a chunk is either
in the index or it is not. So the diagnostic move is always the same: stop
studying the answer and go and look at the artefact the stage was supposed to
produce.

The probes are also cheap in the order given. Run them in pipeline order and stop
at the first failure: most investigations end after one or two, and the last and
most expensive probe -- re-running generation with the gold chunk supplied -- is
needed only for queries that got all the way through.""")
```

## 9. Practical Example

**Choosing the project.** The pipeline scores **0.349**. A perfect pipeline would
score 1.000. So there is a gap of 0.651 to share out between stages. Here are two
ways of sharing it, from the same simulation:

| Stage | fix it alone | fix it in order |
|---|---|---|
| ingestion | 0.218 | 0.215 |
| indexing | 0.031 | 0.053 |
| retrieval | 0.065 | 0.134 |
| generation | **0.121** | **0.250** |
| **sum** | **0.436** | **0.651** |

**The in-order (prefix) increments add up to 0.651 — exactly the gap**, thanks to
the telescoping in {{eq:prefix-decomposition}}. The one-at-a-time jumps add up to
0.436. That is not the gap, and it never was. This is {{eq:individual-overlap}}:
the "both stages failed" share from {{eq:headroom-shortfall}} is credited to
nobody.

**And the two rankings disagree at the top.** Measured alone, generation is worth
0.121 — the second-smallest project. Measured in repair order, it is worth
**0.250** — the largest. {{eq:underrating-factor}} predicted a factor of $1/p_1 = 1.8$ from the ingestion stage alone. The measured 2.1 also includes the two
stages in between. The headroom was always there. It was hidden, because a query
the ingester dropped fails whether or not the generator is any good.

> **IMPORTANT:** The practical result is a rule, not a footnote. **Localise in
> pipeline order, fix the earliest broken stage, then measure everything again.**
> Every later measurement goes out of date the moment a repair lands earlier in
> the pipeline. So a dashboard showing one-at-a-time headroom for four stages
> shows four numbers that were never true at the same time. Both methods cost $n$
> evaluations, so there is no reason to run the biased one.

**Diagnosing one complaint.** The symptom-only classifier reaches **0.514**. And
it is not a weak classifier. It is the Bayes-optimal one under the true model. So
no triage checklist can beat it. Its *confusion matrix* — the table of which true
cause got which label — holds the key finding:

**the ingestion and indexing columns are empty.** Not inaccurate — *empty*. The
method never names those stages, for any ticket, ever. {{eq:symptom-collapse}}
makes their symptoms look exactly like retrieval's, and because retrieval is the
most common cause, the lumped share all goes to retrieval. A team that triages by
symptom will decide its system has a retrieval problem, forever, whatever it
actually has.

The one exception is the generation row, at 0.74. **"The answer contradicts the
retrieved text" is the only symptom that needs the right text to have arrived.**
So it genuinely points to a stage. And you can compute it automatically with
{{ch:rag-generation}}'s citation checking, instead of waiting for a user to
report it.

**Four probes take accuracy to 0.952.** On the diagonal (the correct diagnoses):
ingestion 0.97, indexing 0.93, retrieval 0.98, generation 0.90. The probes are
not cleverer than the symptom classifier. They are looking somewhere else. **The
stages are indistinguishable in their output and perfectly distinguishable in
their state** ({{eq:state-versus-output}}). A chunk is either in the index or it
is not.

Run in pipeline order with early exit, most investigations stop after one or two
checks. The only expensive probe — re-generating with the gold chunk supplied —
is reached only by queries that passed every earlier check.

## 10. Production Considerations

**Keep the parsed text store.** Without it, $\pi_1$ is impossible, and you can
never tell ingestion failures from retrieval failures. It is the most valuable
debugging infrastructure in a RAG system, and it is just a *blob store* — a
simple place to keep files.

**Log these for every query: the retrieval query actually used, the chunk ids
returned, their scores, a *hash* (a short fingerprint) of the assembled prompt,
and the answer.** Without the *actual* query, you cannot reproduce a multi-turn
failure ({{ch:rag-query-understanding}}).

**Run the ladder weekly**, in pipeline order, on a fixed evaluation set. It is the
only measurement that tells you what to work on.

**Automate $\pi_3$ and $\pi_4$** as a "diagnose this query" button or endpoint.
If a diagnosis takes an engineer an afternoon, it will not happen. If it takes
thirty seconds, it happens on every ticket.

**Give each index a version number, and record it with each answer.** Half of the
failures nobody can reproduce are attempts made against a different index.

**Run $\pi_0$ on purpose, at regular intervals.** A stale corpus is invisible to
every other tool. And it is the one failure where the RAG system is working
perfectly.

**Track which stages are failing over time**, not just how often things fail. A
shift from retrieval failures to ingestion failures usually means a new document
format has arrived.

**Sample and diagnose successes too.** The leak in {{eq:stage-cascade}} means
some correct answers came from the model's memory, not your corpus. Those will
break silently when the model changes.

## 11. Common Mistakes

**Debugging by re-reading the prompt.** The prompt belongs to stage four. Three
other stages come before it, and they are more often at fault.

**Triaging by symptom.** {{sec:9-practical-example}}: two of the four stages are
never named.

**Showing one-at-a-time headroom as a breakdown of the total.**
{{eq:individual-overlap}} — the numbers literally do not add up.

**Improving before localising.** {{eq:marginal-stage-value}} says the gain from
working on the wrong stage is near zero. Near-zero results then get misread as
proof that the technique does not work.

**Not keeping the parsed text.** You cannot get it back, and you find out exactly
when you need it.

**Reproducing with the user's typed question**, instead of the query the system
actually sent.

**Assuming the corpus is right.** $\pi_0$ takes a minute and is skipped all the
time.

**Stopping at the first believable cause.** Several stages fail at the same time
more often than intuition suggests. {{eq:headroom-shortfall}} puts it at 11% of
the range in the worked example.

## 12. Failure Modes

**The confident fabrication.** Smooth, cited, and wrong. Cause: any of stages
1–3. Tell them apart with $\pi_1$–$\pi_3$. The symptom cannot.

**The stale-but-faithful answer.** The system correctly reports what an
out-of-date document says. $\pi_0$ is the only probe that catches it, and no
retrieval work fixes it. {{ch:rag-why}}'s {{eq:rag-ceiling}}.

**The half-answer.** The retrieved chunk holds only part of the answer:
{{ch:rag-chunking}}'s {{eq:span-containment}} failed. Symptom: answers that are
right but incomplete, again and again, on the same type of document.

**The right document, wrong chunk.** Retrieval finds the correct document but the
wrong passage inside it. This is {{ch:rag-advanced-retrieval}}'s augmentation
collapse. Detect it by scoring recall at the document level and at the chunk
level separately.

**The miss caused by a permission filter.** The chunk exists, is indexed and can
be found — but this user is not allowed to see it. It looks exactly like a
retrieval failure, yet it is the correct security outcome.
{{ch:rag-indexing}}. Reproduce the problem as the user, not as yourself.

**Multi-turn query drift.** The query the system sent looks little like the
user's last message. So you cannot reproduce the failure from the chat
transcript.

**The regression you cannot measure.** Answers get worse after a model upgrade,
but no stage metric moves. The change was in the *leak*: the model used to know
some things from training and now does not, or the other way round. Detect it by
tracking accuracy with retrieval switched off, as a *control* (a baseline for
comparison).

**The evaluation set that no longer matches real traffic.** Every stage metric is
green, and users are unhappy. This is {{cite:barnett2024sevenfailures}}'s point:
offline validation is not real validation.

## 13. Alternatives

| Approach | What it gives | What it misses |
|---|---|---|
| End-to-end accuracy alone | one number, cheap | which stage — the entire problem |
| Reference-free metrics ({{cite:es2023ragas}}) | continuous monitoring, no labels | judge bias; separates retrieval from generation but not ingestion from retrieval |
| Per-stage unit metrics (recall@k, groundedness) | localisation without a labelled end-to-end set | interactions, and {{eq:marginal-stage-value}}'s weighting |
| The probe ladder (this chapter) | per-query attribution at ~95% | needs a gold answer per failing query |
| Full ablation grid ($2^n$) | order-free Shapley attribution | cost, for little ranking change at $n = 4$ |
| Human review of transcripts | finds what you did not think to measure | does not scale; irreplaceable anyway |

**The second and fourth rows work together; they do not compete.**
*Reference-free* metrics (ones that need no correct answer to compare against)
run all the time on everything and tell you *when* something goes wrong. The
probe ladder runs on a handful of failures and tells you *what* went wrong. A
system with only the first cannot see causes. A system with only the second is
blind until someone complains.

## 14. Evaluation

**Keep retrieval quality and generation quality separate in every report.** Mixing
them is the field's typical mistake, and {{cite:es2023ragas}} exists because of
it.

**Report which stages the failures come from**, not only how often they happen.

**Use prefix decomposition for headroom** ({{eq:prefix-decomposition}}). Never use
the one-at-a-time version.

**Keep a control condition**: run the same evaluation with retrieval switched
off. It measures the leak. It is also the only way to catch a regression after a
model upgrade that no stage metric shows.

**Include questions that cannot be answered, and questions whose documents are
stale**, in the evaluation set, at their real-world rates. Otherwise abstention
(declining to answer) and $\pi_0$ failures stay invisible.

**Rebuild the evaluation set from real traffic every quarter.** When offline
scores and user complaints disagree, treat that as evidence about the
*evaluation set*.

**Measure how long a diagnosis takes.** If pinning down one failure takes an
afternoon, nobody will follow the procedure in this chapter, and its value is
zero.

## 15. Advanced Concepts

**Probes running all the time, as monitoring.** {{maturity:EMERGING}} Run $\pi_3$ automatically on every answered query — was the top chunk the one the answer
cited? That gives you retrieval-quality monitoring without labels, at the cost of
one comparison per query.

**Counterfactual context.** {{maturity:EMERGING}} Re-run generation with each
retrieved chunk removed in turn. The chunk whose removal changes the answer is the
one that was used. This is expensive but exact. It turns
{{ch:rag-generation}}'s question of which source was used (*attribution*) into a
measurement.

**Stage attribution as credit assignment.** {{maturity:EXPERIMENTAL}}
{{eq:prefix-decomposition}} is a way of splitting credit in a *cooperative game*
(a game where players win together). The fact that the result depends on order is
exactly why the Shapley value was invented. For $n = 4$ the full
$2^n$ grid is 16 evaluations. That is affordable, and it removes the last
arbitrary choice in the procedure.

**Diagnosis as part of the product.** {{maturity:EMERGING}} If you show the user
which chunks were retrieved, a mysterious failure becomes one they can report.
"It used the wrong document" is a diagnosis a user can give you for free, and it
maps straight onto $\pi_3$.

**The evaluation set is a stage too.** {{maturity:MATURE}}
{{cite:barnett2024sevenfailures}} claims that validation is only possible during
real use. That is really a claim that the evaluation set has its own recall
against the true mix of questions — and nothing in the pipeline measures it.
Treat an out-of-date evaluation set the same way you treat an out-of-date index
({{ch:rag-indexing}}'s {{eq:index-staleness}}).

## 16. Connection to Previous Chapters

This chapter is where the thread running through this part lands.
{{ch:rag-why}}'s {{eq:rag-ceiling}} is $\pi_0$. {{ch:rag-ingestion}}'s
{{eq:ingestion-loss}} is
$\pi_1$, and it is the stage this chapter shows to be invisible to triage by
symptom. {{ch:rag-chunking}}'s {{eq:span-containment}} and {{ch:rag-indexing}}'s
{{eq:index-staleness}} are $\pi_2$. {{ch:rag-query-understanding}} and
{{ch:emb-hybrid}} are the fixes behind $\pi_3$. {{ch:rag-generation}}'s
{{eq:attribution-rate}} and {{eq:post-verification-rate}} are $\pi_4$, and the one
symptom that really points to a stage. {{ch:rag-corrective}}'s grader is a probe
you leave running in production. {{ch:rag-agentic}}'s argument about observability
is this chapter's {{eq:state-versus-output}}, applied inside a loop instead of
across a pipeline. {{ch:rag-graph}} and {{ch:rag-structured}} add stages with
their own probes — extraction accuracy and schema recall — and both fit into the
same ladder.

## 17. Exercises

1. Derive {{eq:headroom-shortfall}} and explain what the leftover term means.
2. Prove that {{eq:prefix-decomposition}} telescopes for any order. Build a
   two-stage example where two orders share out the credit differently.
3. In `stage-attribution-ladder`, set `PARAMETRIC_LEAK = 0`. Which numbers change?
   What does the leak stand for in a real system?
4. Reorder `STAGES` in the same listing. Does the sum still equal the gap? Do the
   ranks change?
5. Compute the full $2^4$ ablation grid and the Shapley value for each stage. Does
   the ranking differ from the pipeline-order prefix?
6. In `symptom-versus-probe`, lower the accuracy of `in_index` to 0.6. Which
   off-diagonal cell grows, and why that one?
7. Add a fifth stage — a stale corpus — that no probe detects. What does it do to
   both matrices? What probe would you add?
8. Write the diagnosis runbook (a step-by-step checklist) for your own system:
   the exact query for each probe, and the expected time for the whole ladder.

## 18. Interview Questions

1. A user says the answer was wrong. What do you check first, and why that?
2. Why does end-to-end accuracy not tell you which stage to fix?
3. Why is one-at-a-time oracle substitution biased?
4. What does prefix substitution give you that individual substitution does not?
5. Why can a user's description of the failure not identify the stage?
6. Design four probes that localise a RAG failure, in order.
7. What is the one symptom that really points to a stage, and why that one?
8. Your retrieval recall@10 is 0.94 and users are unhappy. Where do you look?
9. What infrastructure must exist before a RAG system can be debugged at all?
10. When is a wrong answer not a RAG bug?

## 19. Research Questions

1. {{eq:prefix-decomposition}}'s share-out depends on order. Is pipeline order the
   right convention? Or is there a principled case for Shapley in a pipeline where
   the stages come in a fixed cause-and-effect order?
2. Probes need a gold answer for each failing query. Can $\pi_1$–$\pi_3$ be made
   reference-free, using the answer's own citations as the gold target?
3. {{eq:symptom-collapse}} is measured on a model of symptoms. What are the real
   likelihoods on real support tickets? Does any signal a user can report separate
   ingestion from retrieval?
4. The leak in {{eq:stage-cascade}} shifts with each model version, and stage
   metrics cannot see it. Is there a cheap way to estimate it continuously?
5. Evaluation sets go out of date as the mix of questions changes. Can this be
   detected automatically, by comparing the embedding distributions of evaluation
   questions and real questions?

## 20. Chapter Summary

**A RAG failure is a smooth paragraph, and five different bugs produce the same
one.** That is why this part ends with a procedure, not a list.

**Localise before you optimise.** {{eq:stage-cascade}} makes the pipeline a
product. So {{eq:marginal-stage-value}} makes the gain from any stage proportional
to all the others. With ingestion at 0.55, every improvement further down is cut
to 0.55 of its size before a user sees it. Work on the wrong stage and the gain is
not just small. It will also be misread as proof that the technique does not
work.

**One-at-a-time oracle substitution is the standard method, and it is biased.**
The individual headrooms do not add up to the gap ({{eq:individual-overlap}}).
They also under-rate later stages by $1/p_{\text{upstream}}$
({{eq:underrating-factor}}). Measured: generation was worth 0.121 alone and
**0.250** in repair order, which changed the ranking at the top. Cumulative
prefix substitution telescopes to the gap **exactly**, and it costs the same
number of evaluations. So there is no reason to run the biased version.

**Symptoms cannot localise. States can.** The Bayes-optimal symptom classifier
reached **0.514**, and its ingestion and indexing columns were *empty*. A triage
based on symptoms will never once name those stages, whatever is actually wrong.
Four probes that read the system's artefacts instead reached **0.952**.
{{eq:state-versus-output}}: **stop studying the answer, and go and look at the
artefact the stage was supposed to produce.**

**The one exception is worth building for.** "The answer contradicts the
retrieved text" needs the right text to have arrived, so it points to a stage.
And {{ch:rag-generation}}'s citation checking computes it without asking anyone.

**Run $\pi_0$ first.** A system that works correctly and faithfully reports a
stale document is the one failure no retrieval work can help. And it takes a
minute to rule out.

And here is the thread of this part, stated one last time: **every RAG failure
belongs to exactly one stage, the stages need completely different fixes, and the
answer looks the same either way.** So the ability to tell them apart — cheaply,
repeatably, in thirty seconds instead of an afternoon — is the difference between
a RAG system that improves and one that is merely tuned.

## 21. Further Reading

Start with {{cite:barnett2024sevenfailures}}. Read it as an engineering report,
not as a list of categories. Its claim that validation is only possible during
real use is the sentence that should shape how you evaluate.
{{cite:es2023ragas}} covers continuous monitoring without labels — the *when* to
this chapter's *what*. Keep {{part:25}}'s warnings about LLM judges in mind.
{{cite:gao2023ragsurvey}} gives you the vocabulary to describe whichever stage you
find.
{{cite:liu2023lost}} covers the generation-stage failure that looks like a
retrieval failure, which $\pi_4$ is designed to catch.
Read {{cite:lewis2020rag}} once more. The original two-stage design is still the
thing being debugged. Everything in this part is a stage added to it, and every
stage added is a stage that can fail.
Within the book: {{ch:ev-rag}} for evaluation infrastructure at scale,
{{part:24}} for running all this in production, and {{ch:rag-corrective}} for
turning a probe into a handler that runs live.
