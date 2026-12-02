---
id: rag-why
number: 106
part: XII
tier: full
status: draft
requires: [fm-what-they-are, llm-long-context, llm-hallucination,
           emb-what-they-are, emb-reranking, llm-routing]
provides: [parametric-knowledge, non-parametric-knowledge, rag-architecture,
           knowledge-freshness, attribution, retrieval-cost-model,
           context-stuffing, rag-long-context-tradeoff]
citations: [lewis2020rag, guu2020realm, izacard2022atlas, li2024ragvslongcontext,
            liu2023lost, gao2023ragsurvey, ji2023survey, hoffmann2022chinchilla]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Say precisely what RAG changes about a system. RAG (*retrieval-augmented
  generation*) means fetching relevant documents and giving them to the model
  before it answers. It does not "add knowledge". It *moves* knowledge.
- Derive the four properties that decide whether you should move knowledge out
  of the model.
- Compute the *cost crossover*: the point where retrieval becomes cheaper than
  long-context stuffing (pasting everything into the prompt). Say which way that
  point moves when token prices change.
- Explain why fine-tuning is the wrong tool for teaching a model facts, using
  the information argument from {{part:9}}.
- Describe the ways RAG can fail as a *consequence* of how it is built, not as a
  random list of bugs.

## 2. Why This Matters

A *foundation model* is a large model trained on a huge amount of general text.
It knows what was in its training data, up to its *cutoff* date (the day the
training data stops). It has no way to say where any piece of knowledge came
from. And it cannot forget one particular thing when asked. For a very large
number of real applications, each one of those limits is a deal-breaker.

RAG is the standard answer, so it is worth being exact about what it does.
**It does not add knowledge to a model. It moves knowledge out of the model and
puts a retrieval step in front of it.** Everything good and everything bad about
RAG follows from that move. On the good side, the knowledge can now be updated,
traced back to a source (*attributable*), and restricted to the right users
(*access-controlled*). On the bad side, it becomes a *distributed system*: many
separate parts that must all work together. That system has four new places
where things can fail, and none of them existed before.

In plain words: it is like moving from remembering facts in your head to looking
them up in a library. You can now update the books and check sources. But the
library can also lose a book, file it wrongly, or you can grab the wrong one.

This chapter is the decision. The eleven chapters that follow deal with its
consequences.

{{maturity:ESTABLISHED}} The basic design is settled and used everywhere.
{{maturity:EMERGING}} Where the line sits between RAG and long-context models is
still genuinely moving. It moves with token prices, not with what models can do.

## 3. Prerequisites

You will use ideas from these chapters:

- {{ch:fm-what-they-are}} for the *adaptation-information argument*, which shows
  why fine-tuning is the wrong tool for facts.
- {{ch:llm-long-context}} for the gap between the context a model can really use
  and the context its makers advertise.
- {{ch:llm-hallucination}} for *groundedness* (whether an answer is supported by
  its sources) and why you can measure it even when you cannot measure truth.
- {{ch:emb-what-they-are}} and {{ch:emb-reranking}} for the retrieval tools this
  part is built on.
- {{ch:llm-routing}} for the *cascade* arithmetic (sending a query to cheap or
  expensive options) that is reused here.

## 4. Intuitive Explanation

### Two places knowledge can live

**In the weights**, called *parametric* knowledge. It is written into the model
during *pretraining* (the first, huge training run). It is squeezed into billions
of floating-point numbers. You get it back by running the model forward once
(a *forward pass*). It is fast and fluent. But it is tangled up with everything
else the model knows, so you cannot pull one fact out on its own.

**Outside the weights**, called *non-parametric* knowledge. It lives in
documents, in a database, or in a search index. You get it back by looking it up
and inserting it into the prompt.

The difference is not about what the model can do. A model can answer from
either source. The difference is about **four operational properties**, the
everyday jobs you need to do with knowledge. These are what the decision depends
on:

| | parametric | non-parametric |
|---|---|---|
| updating one fact | retrain or fine-tune | edit one row |
| saying where it came from | impossible | trivial |
| hiding a document from one user | impossible | a filter |
| removing a fact on request | not reliably possible | delete it |

Read the second column: **every one of those is a routine operation.** Read the
first column: every one is either impossible or needs a training run. That
imbalance, not accuracy, is why RAG exists.

### The thing people get wrong

People often describe RAG as "giving the model access to your data". That makes
it sound like an addition. It is really a *relocation*, a move, and moves have
costs.

Once knowledge lives outside the model, a question can fail in four new places
before the model even sees the answer:

- the document may never have been loaded in correctly (*ingested*);
- it may have been cut into chunks so that the answer is split across a
  boundary;
- retrieval may not have found it;
- or the model may have been handed it and then ignored it.

**A RAG system has four failure stages where a bare model had one.**
{{ch:rag-failures}} exists because telling these four apart is a real skill.

The good news is that all four can be *inspected*. When a bare model gets a fact
wrong, there is nothing to look at. When a RAG system gets a fact wrong, you can
ask which stage lost it. In a real deployed system (*production*), being able to
check like this is worth more than the difference in answer quality.

### Why not just fine-tune?

Fine-tuning means training an existing model a bit more on your own data. It is
the most common alternative, and {{part:9}} already answered this question.
{{eq:adaptation-information-ratio}} showed that fine-tuning supplies about eight
orders of magnitude less information than pretraining. Eight orders of magnitude
means a hundred million times less. The practical result there was that
**fine-tuning teaches format reliably and facts poorly.**

For facts in particular, three things go wrong:

1. A fact seen a handful of times in fine-tuning competes against the opposite
   fact seen thousands of times in pretraining. The old version usually wins.
2. There is no way to *remove* an out-of-date fact. You can only add a competing
   one.
3. The model cannot tell you which of the two versions it used.

**Fine-tune for behaviour, retrieve for facts.** That is the whole rule.
{{part:14}} covers the other half, behaviour.

## 5. Formal Explanation

### 5.1 What RAG is

A bare model computes

$$ P(y \given x) $$ (eq:parametric-generation)

In words: the probability of answer y given question x, using only what is in
the weights. RAG also conditions on a set of retrieved documents:

$$ P(y \given x) = \sum_{z \in \mathcal{Z}} \underbrace{P(z \given x)}_{\text{retriever}} \; \underbrace{P(y \given x, z)}_{\text{generator}} $$ (eq:rag-marginal)

{{cite:lewis2020rag}} trained both parts together. They also *marginalised* over
the top-$k$ documents: they averaged the answer over every retrieved document,
weighted by how likely each one was to be the right one. **Almost no production
system does this.** The standard design takes the *arg-max* instead, meaning it
simply keeps the best-scoring documents and uses those:

$$ \hat{z} = \text{top-}k\text{-}\argmax_{z} P(z \given x), \qquad \hat{y} = \argmax_y P\big(y \given x, \hat{z}\big) $$ (eq:rag-practical)

This is worth saying clearly. It means **the retriever's errors are not averaged
away. The system commits to them.** The original version
({{eq:rag-marginal}}) could tolerate an imperfect retriever, because a wrong
document only got a small weight. That tolerance does not survive the shortcut.
This is why {{ch:emb-reranking}}'s *recall ceiling* bites so hard here.

### 5.2 The ceiling

This leads to the single most important inequality in the part:

$$ \Prob[\text{correct answer}] \;\leq\; \Prob\big[\text{answer} \in \hat{z}\big] \;=\; \text{recall@}k $$ (eq:rag-ceiling)

**A RAG system cannot be more accurate than its retriever's recall.** *Recall*
here means the share of questions for which the right document was actually
retrieved. No prompt, no larger model and no reranker can recover a document that
was never retrieved. This is {{eq:recall-ceiling}} from {{ch:emb-reranking}},
with the generator in place of the reranker.

In practice, this gives you a diagnosis rule that {{ch:rag-failures}} builds on:
measure recall@$k$ *first*. Recall@k is the share of questions whose right
document appears among the top k results. If it is 0.6, the ceiling is 0.6. That
means at most 60% of answers can be right. Every hour spent tuning prompts is
capped by a number nobody looked at.

### 5.3 The four properties, formally

**Freshness.** A parametric model's knowledge is frozen at its cutoff $T_c$.
Suppose facts go out of date at a steady rate $\lambda$:

$$ \text{accuracy}_{\text{param}}(t) \approx a_0 e^{-\lambda (t - T_c)}, \qquad \text{accuracy}_{\text{RAG}}(t) \approx a_0 \cdot \text{recall@}k $$ (eq:freshness-decay)

The parametric curve falls over time, and the RAG curve does not.
{{sec:9-practical-example}} computes where the two curves cross. The answer is
months, not years, for fast-moving subjects. That is the measured version of the
complaint "the model is out of date".

**Attribution.** {{ch:llm-hallucination}} defined groundedness
({{eq:groundedness}}) and noted that you can measure it even when you cannot
measure truth. RAG makes it *computable*, because you know exactly which sources
the model was given:

$$ \text{grounded}(y) = \Ind\big[\text{every claim in } y \text{ is supported by some } z \in \hat{z}\big] $$ (eq:rag-groundedness)

A bare model has no $\hat{z}$, no set of retrieved sources, so this quantity
does not even exist for it. **This is RAG's strongest argument, and it is not
about accuracy at all.**

**Access control.** Filter the document collection $\mathcal{Z}$ by the user's
permissions *before* retrieval. Then the model cannot reveal anything it was
never given. With parametric knowledge, there is no equivalent operation. Note
that this is {{ch:emb-vector-db}}'s *pre-filtering* problem again, but with a
worse failure. There, a mistake gave bad results. Here, a mistake is a data
breach.

**Cost of update.** Adding a document means one ingest job. Adding a fact to the
weights means a training run.

### 5.4 The cost comparison

This is the question everyone asks. Define the symbols first. $N_c$ is the number
of tokens in the corpus (the whole document collection). $Q$ is the number of
queries. You retrieve $k$ chunks of $L_c$ tokens each. And $p$ is the price per
input token.

$$ C_{\text{stuff}} = Q \cdot N_c \cdot p, \qquad C_{\text{RAG}} = \underbrace{N_c \cdot p_e}_{\text{embed once}} + Q \cdot k L_c \cdot p + C_{\text{index}} $$ (eq:rag-cost-comparison)

The key structural difference is this. **Stuffing is linear in corpus size *per
query***: every query pays for the whole corpus. RAG's per-query cost does not
depend on corpus size at all. So:

$$ \frac{C_{\text{stuff}}}{C_{\text{RAG}}} \approx \frac{N_c}{k L_c} \quad \text{for large } Q $$ (eq:cost-ratio)

Take a 10-million-token corpus, with $k=8$ chunks of 500 tokens. The ratio is
10,000,000 divided by 4,000, a factor of 2,500. In plain words: stuffing costs
2,500 times as much per query. **The comparison is not close, and no price change
you can foresee will make it close**, because {{eq:cost-ratio}} has no price in
it. If tokens get cheaper, both sides get cheaper by the same factor.

Prices only decide the boundary for *small* corpora, and
{{sec:9-practical-example}} computes it.

> **IMPORTANT:** {{cite:li2024ragvslongcontext}} found long context wins on
> *quality* when the corpus fits, and its own conclusion is a router — send each
> query to whichever is better. That is {{ch:llm-routing}}'s architecture
> applied one level up, and it is the honest answer: not "which wins" but "which
> for this query".

In plain words: when everything fits in the prompt, long context gives better
answers. So the honest design is a *router*, a small decision step that sends
each query to whichever method suits it.

## 6. Mathematical Foundation

### 6.1 Why stuffing does not scale even when affordable

{{eq:cost-ratio}} is about money. There is a second argument, about *attention*,
and it still holds even if tokens were free.

{{ch:llm-long-context}} showed that the context a model can really use is well
below the advertised size ({{eq:usable-context}}). {{cite:liu2023lost}} showed
that how well a model finds a fact depends on *where* in the context it sits
({{eq:u-shape}}). Let $\rho(n)$ be the probability that the model pays attention
to a relevant fact hidden among $n$ context tokens. Then

$$ \Prob[\text{use the fact}] = \underbrace{\Prob[\text{fact present}]}_{1 \text{ if stuffed}} \times \rho(n) $$ (eq:presence-times-attention)

In words: the chance of a right answer is the chance the fact is in the context
*times* the chance the model notices it. Stuffing pushes the first factor to its
maximum, but it hurts the second. Retrieval does the opposite. It accepts
$\text{recall@}k < 1$ (sometimes the fact is missing) in return for a small $n$,
where $\rho$ is close to 1 (the model almost always notices what is there).

**So RAG and stuffing are two positions on one trade-off, not two different
techniques.** Here is the framing that makes the choice manageable. **Stuffing is
implicit selection, done by attention, and you cannot audit it. Retrieval is
explicit selection, done by a component you can measure.** When the selection
goes wrong, only one of the two lets you find out why. Think of two students
revising. One reads the whole textbook and hopes to remember the right page. The
other uses the index to find the page. If the second one gets it wrong, you can
check which page they looked up.

### 6.2 Retrieval as a substitute for parameters

Here is {{cite:izacard2022atlas}}'s claim, in the form worth remembering. A
parametric model stores facts at some rate of bits per parameter. *Scaling laws*
({{ch:fm-scaling-laws}}) say that ability grows as a power of the number of
parameters. Now take a retrieval-augmented model of size $M$ with a corpus of
$N_c$ tokens. On tasks that need a lot of knowledge, it behaves roughly like a
parametric model of a bigger size $M' > M$:

$$ M'(M, N_c) > M \quad\text{with}\quad \frac{\partial M'}{\partial N_c} > 0 \text{ at negligible cost} $$ (eq:retrieval-substitutes)

The engineering point is the difference in cost. Growing $N_c$, the corpus, is
just an ingest job. Growing $M$, the model, needs a training run *and* a
permanent increase in the cost of running the model. **Retrieval buys capability
at storage prices instead of compute prices.** That exchange rate is the economic
case for this entire part. In plain words: adding books to a library is far
cheaper than growing a bigger brain.

It does not extend to reasoning. {{ch:fm-emergence}}'s capabilities, such as
multi-step reasoning, are not written in any corpus, so no retrieval improves
them. That is exactly why {{part:16}} exists as a separate subject.

### 6.3 The budget, as a constrained optimisation

Suppose you have a context budget of $B$ tokens, and you choose $k$ chunks of
length $L_c$:

$$ \max_{k, L_c} \; \underbrace{R(k)}_{\text{recall}} \cdot \underbrace{\rho(k L_c)}_{\text{attention}} \quad \text{s.t.} \quad k L_c \leq B $$ (eq:context-budget)

As $k$ grows, the two factors pull in opposite directions. More chunks raise
recall ({{eq:recall-saturation}}). But they lower the chance that each chunk gets
noticed. **So there is a best value somewhere in the middle (an *interior
optimum*). It is usually much smaller than the budget allows, and almost nobody
looks for it.** {{ch:rag-generation}} measures it directly. The point here is
that "use the whole context window" is a choice with a cost, not a free default.

## 7. Internal Mechanics

```mermaid {#fig:rag-stages caption="The four stages a question passes through, and where each can lose it. A bare model has only the last box; RAG has four, which is the trade the architecture makes — more places to fail, and a place to look when it does."}
flowchart LR
    D["source documents"] -->|"1. ingest<br/>(ch:rag-ingestion)"| P["parsed text"]
    P -->|"2. chunk<br/>(ch:rag-chunking)"| C["chunks + metadata"]
    C -->|"embed, index"| I[("index")]
    Q["question"] -->|"3. retrieve<br/>(ch:rag-indexing)"| I
    I -->|"top-k"| G["4. generate<br/>(ch:rag-generation)"]
    Q --> G
    G --> A["answer + citations"]
    D -.->|"lost in parsing"| X1["never retrievable"]
    C -.->|"answer straddles a boundary"| X2["never retrievable"]
    I -.->|"eq:rag-ceiling"| X3["not retrieved"]
    G -.->|"ignored the context"| X4["wrong despite having it"]
```

### 7.1 The naive baseline, and why it is the right starting point

The simplest RAG system works like this. Parse the documents. Split them into
pieces of fixed length. Turn each piece into an embedding (a list of numbers
that captures its meaning). Retrieve the top-$k$ pieces by cosine similarity.
Paste them together into a prompt. {{cite:gao2023ragsurvey}} calls this *naive
RAG*, and you can build it in an afternoon.

**Build it first, always.** Not because it is good. Build it because it is the
only way to find out which of {{fig:rag-stages}}'s four stages *your* corpus
actually breaks. The chapters that follow are all *responses to specific failures
that someone measured*. If you add them without measuring first, your RAG system
ends up with six extra components and no idea what is actually wrong.

### 7.2 What the naive baseline gets wrong, by stage

| Stage | Naive behaviour | Typical damage |
|---|---|---|
| ingest | text extraction only | tables destroyed, 10–30% of PDF content lost |
| chunk | fixed length, no structure | answers straddle boundaries |
| retrieve | dense top-$k$, no filter | identifiers unmatchable ({{ch:emb-hybrid}}) |
| generate | concatenate in rank order | best chunk buried mid-context ({{eq:u-shape}}) |

Every later chapter in this part is one row of this table, expanded. For
example, the first row says that pulling out plain text alone loses 10–30% of
the content of a typical PDF. That is up to almost a third of your documents gone
before any search happens.

### 7.3 When not to use RAG

This is worth saying plainly, because people now reach for RAG without thinking.

- **The corpus fits comfortably in the context window.** Stuffing is simpler and
  has no failure stages. According to {{cite:li2024ragvslongcontext}}, it is
  also usually *better*. Note that {{sec:9-practical-example}} finds this is
  **not** a cost argument: retrieval becomes cheaper almost immediately. It is an
  argument about simplicity and quality, which is a stronger one.
- **The task needs no outside knowledge.** Examples are summarising, rewriting,
  translating, and transforming code. Retrieval only adds delay (*latency*) and
  distracting text.
- **The knowledge is structured**, like rows in a database. A schema plus a query
  planner beats a vector index over rows turned into text ({{ch:rag-structured}}).
- **The answer is a property of the whole corpus.** "What are the main themes?"
  is not written in any single chunk ({{ch:rag-graph}}).
- **Latency is the main constraint.** Retrieval adds an extra round trip. For
  some interactive uses, that delay alone rules it out.

## 8. Implementation

```python {tier=A name=rag-cost-model}
"""When is retrieval cheaper than stuffing, and by how much?

Compares two architectures across corpus sizes at a fixed query volume:

  stuff -- put the entire corpus in the context on every query
  rag   -- embed the corpus once, retrieve k chunks per query

Prices are set as constants at the top and are the only thing that dates. The
STRUCTURE of the comparison (eq:cost-ratio) does not depend on them, which is the
point the table is meant to make.
"""

PRICE_INPUT = 3.00 / 1_000_000      # $ per input token to the generator
PRICE_EMBED = 0.02 / 1_000_000      # $ per token to embed, one pass
INDEX_GB_MONTH = 0.25               # $ per GB-month for the vector index
BYTES_PER_VECTOR = 768 * 4          # float32, before any compression

CHUNK_TOKENS = 500
K_RETRIEVED = 8
QUERIES_PER_MONTH = 100_000

CORPUS_SIZES = [10_000, 100_000, 1_000_000, 10_000_000, 100_000_000]


def stuffing_cost(corpus_tokens, queries):
    """Every query pays for the whole corpus: linear in corpus size PER QUERY."""
    return queries * corpus_tokens * PRICE_INPUT


def rag_cost(corpus_tokens, queries):
    """Embedding is paid once; the per-query term is constant in corpus size."""
    n_chunks = corpus_tokens / CHUNK_TOKENS
    embed = corpus_tokens * PRICE_EMBED
    index_gb = n_chunks * BYTES_PER_VECTOR / 1e9
    index = index_gb * INDEX_GB_MONTH
    generate = queries * K_RETRIEVED * CHUNK_TOKENS * PRICE_INPUT
    return embed + index + generate, embed, index, generate


print(f"assumptions: {QUERIES_PER_MONTH:,} queries/month, k={K_RETRIEVED} chunks "
      f"of {CHUNK_TOKENS} tokens, ${PRICE_INPUT * 1e6:.2f}/M input tokens\n")
print(f"{'corpus tokens':>15}{'stuff $/mo':>14}{'RAG $/mo':>12}"
      f"{'ratio':>10}{'RAG: embed/index/gen':>28}")
print("-" * 80)

for corpus in CORPUS_SIZES:
    stuff = stuffing_cost(corpus, QUERIES_PER_MONTH)
    total, embed, index, gen = rag_cost(corpus, QUERIES_PER_MONTH)
    ratio = stuff / total
    print(f"{corpus:>15,}{stuff:>14,.0f}{total:>12,.0f}{ratio:>9.1f}x"
          f"   {embed:>7,.1f} /{index:>7,.1f} /{gen:>8,.0f}")

# Where do the two meet?
lo, hi = 1.0, 1e9
for _ in range(200):
    mid = (lo + hi) / 2
    if stuffing_cost(mid, QUERIES_PER_MONTH) < rag_cost(mid, QUERIES_PER_MONTH)[0]:
        lo = mid
    else:
        hi = mid
breakeven = (lo + hi) / 2

print(f"""
Break-even corpus size: {breakeven:,.0f} tokens -- which is exactly
k * chunk_tokens = {K_RETRIEVED} * {CHUNK_TOKENS}, and that is not a coincidence.
Below that size RAG would retrieve the entire corpus anyway, so the two
architectures ARE the same thing and there is nothing to compare.

The honest conclusion is therefore stronger and less interesting than the usual
one: on cost, RAG wins essentially as soon as the corpus exceeds the context you
would retrieve. There is no meaningful cost regime in which stuffing is the
cheaper choice.

So COST IS NOT THE REASON TO STUFF A SMALL CORPUS. The reasons are simplicity and
quality -- no ingestion, no chunking, no retrieval, none of the four failure
stages in fig:rag-stages, and the finding in cite:li2024ragvslongcontext that
long context is BETTER when everything fits. Those are good reasons. "It is
cheaper" is not one, and teams that justify stuffing on cost grounds are usually
right for the wrong reason.

Above the break-even the gap opens fast, because eq:cost-ratio says the ratio
grows as corpus/(k * chunk) and nothing in that expression is a price. At 10M
tokens the factor is {stuffing_cost(10_000_000, QUERIES_PER_MONTH) / rag_cost(10_000_000, QUERIES_PER_MONTH)[0]:,.0f}x.
Halving the price of tokens halves BOTH columns and moves the ratio not at all.

Finally read the RAG breakdown columns and note which term dominates: generation,
by three orders of magnitude over embedding and index at every corpus size here.
The one-time embedding cost teams agonise over is a rounding error, and the
index storage is smaller still. The only lever that matters is k -- the number of
chunks put in the context on every query -- which is a quality decision
(eq:context-budget) that turns out to be the cost decision too.""")
```

```python {tier=A name=knowledge-freshness}
"""How fast does a frozen model go stale, and when does retrieval overtake it?

A MODEL, clearly labelled as one: a corpus of facts, each with a probability per
month of being superseded. A parametric model answers from its training snapshot;
a RAG system answers from the current corpus but only when retrieval finds the
fact.

The question is not whether RAG wins -- it obviously does eventually -- but HOW
SOON, because that is what decides whether staleness is an architectural problem
or a scheduling one.
"""
import numpy as np

rng = np.random.default_rng(19)

N_FACTS, N_TRIALS = 5000, 40
RECALL_AT_K = 0.85           # the retriever's ceiling, eq:rag-ceiling
PARAM_ACCURACY = 0.92        # accuracy on facts the model DID learn correctly
MONTHS = [0, 3, 6, 12, 18, 24, 36]

# Monthly probability that a given fact is superseded, by domain.
CHURN = {"stable (regulations)": 0.005,
         "moderate (product docs)": 0.03,
         "fast (pricing, staffing)": 0.10}

print(f"{'domain / architecture':<30}{'churn':>8}"
      + "".join(f"{'m' + str(m):>8}" for m in MONTHS))
print("-" * (38 + 8 * len(MONTHS)))

for label, churn in CHURN.items():
    param_row, rag_row = [], []
    for months in MONTHS:
        p_current = (1 - churn) ** months        # fact unchanged since cutoff
        acc_param = np.mean([
            np.mean(rng.random(N_FACTS) < p_current * PARAM_ACCURACY)
            for _ in range(N_TRIALS)])
        acc_rag = np.mean([
            np.mean(rng.random(N_FACTS) < RECALL_AT_K * PARAM_ACCURACY)
            for _ in range(N_TRIALS)])
        param_row.append(acc_param)
        rag_row.append(acc_rag)
    print(f"{label:<30}{churn:>8.3f}"
          + "".join(f"{v:>8.3f}" for v in param_row) + "   parametric")
    print(f"{'':<30}{'':>8}"
          + "".join(f"{v:>8.3f}" for v in rag_row) + "   RAG")
    # First month at which RAG overtakes the frozen model.
    cross = next((m for m, p, r in zip(MONTHS, param_row, rag_row) if r > p), None)
    verdict = f"month {cross}" if cross is not None else "not within 36 months"
    print(f"{'  -> RAG overtakes at ' + verdict:<30}\n")

print(f"""
Read the crossover line, which is the only number in the table that changes a
decision.

At month zero the parametric model WINS in every domain: it answers from a
perfect memory of its training snapshot, while RAG pays the eq:rag-ceiling tax of
{RECALL_AT_K:.0%} recall on every query. Retrieval is not free accuracy -- it
trades a retrieval failure mode for a staleness failure mode.

How long that trade takes to pay off is entirely a property of the DOMAIN, not of
the technology. In the fast-churn row the frozen model is overtaken within a
couple of quarters; in the stable row it stays ahead for years, and a RAG system
there is buying attribution and access control rather than accuracy.

That is the useful decomposition. Freshness is one of the four properties in
section 5.3 and it is the only one with a clock on it -- so measure your corpus's
churn rate before assuming staleness is your problem. Teams frequently build RAG
for freshness when what they actually needed was citations.""")
```

## 9. Practical Example

**The cost model.** It corrected the framing I expected going in. The break-even
corpus size comes out at 4,000 tokens. That is exactly $k \cdot L_c$, the
amount of text you would retrieve anyway, and this is no coincidence. Below that
size, RAG would retrieve the whole corpus, so the two designs are the same thing.

So the honest conclusion is blunter than the usual one. **On cost, RAG wins as
soon as the corpus is bigger than the context you would retrieve. There is no
meaningful range in which stuffing is cheaper.** That means cost is *not* the
reason to stuff a small corpus. The real reasons are these:

- it is simpler;
- it avoids {{fig:rag-stages}}'s four failure stages;
- and {{cite:li2024ragvslongcontext}} found that long context gives *better*
  answers when everything fits.

Those are good reasons. Teams that justify stuffing on cost are usually right
for the wrong reason. They will lose the argument to the first person who opens a
spreadsheet.

Above the break-even, the gap widens fast, and prices do not affect it. That is
because {{eq:cost-ratio}}'s $N_c/(kL_c)$ contains no price. The measured gap is
2,500× at ten million tokens and 25,000× at a hundred million. In plain words: at
a hundred million tokens, stuffing costs twenty-five thousand times as much as
RAG for each question.

The breakdown columns hold a second lesson. **Generation costs more than
embedding and the index by three orders of magnitude**, about a thousand times,
at every corpus size in the table. Teams worry a lot about embedding cost and
index storage. Meanwhile the real bill is $k$ chunks × every query. That means
$k$, which you choose for quality reasons using {{eq:context-budget}}, is also
the only cost lever that matters.

**The freshness model.** Here the crossover is the number that changes a
decision. The first row of the table surprises people: **at month zero, the
frozen model wins in every domain.** RAG pays {{eq:rag-ceiling}}'s recall tax on
every query from the first day. Some questions fail because retrieval misses. So
RAG is not free accuracy. It swaps one way of failing (out-of-date answers) for
another (retrieval misses).

How long that swap takes to pay off depends on the *subject area*. Knowledge
that changes fast overtakes within a couple of quarters (about six months).
Knowledge that changes slowly may take years. A RAG system built over a stable
corpus is buying **attribution and access control**, not accuracy. That is a
perfectly good reason, but it is a different one, and you should say so.

> **PRODUCTION TIP:** Measure your corpus's churn rate before assuming staleness
> is the problem. A surprising number of RAG projects are motivated by
> "the model is out of date" and would have been better served by scheduled
> fine-tuning plus a citation requirement — or, more often, would have been
> served by admitting that citations were the actual requirement all along.

In plain words: *churn rate* is how fast your documents change. Check it before
you blame the model for being out of date. Often the real need was citations all
along.

## 10. Production Considerations

**Build the naive baseline first and measure recall@$k$ before anything else.**
{{eq:rag-ceiling}} caps everything that comes after it. The number takes an
afternoon to produce.

**Measure all four stages from the start.** Track the ingestion loss rate,
statistics about chunk boundaries, retrieval recall, and groundedness
({{eq:rag-groundedness}}). Adding per-stage tracking to a running system later is
much harder than building it in. Without it, {{ch:rag-failures}} cannot be used.

**Decide how access control works before you decide how retrieval works.**
Filtering by permission is {{ch:emb-vector-db}}'s pre-filtering problem. Its cost
depends on *selectivity*, meaning how small a share of documents each user may
see. Adding it later to an index built without it often means rebuilding the
index.

**Treat $k$ as a setting that controls both cost and quality**
({{eq:context-budget}}). Do not copy the number from a tutorial.

**Version the corpus, not just the index.** Suppose an answer turns out wrong six
weeks later. You need to know what the retriever could have seen at that time.
Store old document versions and retrieval logs. Both are cheap, and neither can
be rebuilt afterwards.

**Give the corpus and the system separate owners, on purpose.** RAG makes the
corpus something your live system depends on ({{sec:15-advanced-concepts}}).
So someone must be responsible for what it covers and whether it is correct. That
person is usually not on the engineering team. Systems where nobody owns the
corpus decay in a typical way. Retrieval scores stay healthy, because the
retriever faithfully returns the best of what exists. But answer quality falls,
because users' questions drift away from what anyone wrote down. **No technical
metric catches this.** The fix is editorial (writing and updating documents),
not architectural.

**Have an abstention path**, a way for the system to decline to answer.
{{ch:llm-hallucination}}'s {{eq:risk-coverage}} applies directly. When retrieval
returns nothing good, "I don't know" is a correct answer, and the system needs a
way to say it. A RAG system without this turns retrieval failures into confident
made-up answers. That is strictly worse than the bare model it replaced.

## 11. Common Mistakes

**Building RAG for a corpus that fits in the context window.** But get the reason
right. {{sec:9-practical-example}} shows the reason is simplicity and quality,
not cost. If you argue it on cost, the first person to open a spreadsheet will
reverse the decision.

**Fine-tuning to add facts.** See {{eq:adaptation-information-ratio}}. Fine-tune
for behaviour, retrieve for facts.

**Tuning prompts before measuring recall@$k$.** Whatever you gain is capped by
{{eq:rag-ceiling}}.

**Assuming RAG reduces hallucination on its own.** RAG supplies material. Whether
the model uses it is a separate question. A generator that ignores perfect
retrieval is a well-documented failure ({{ch:rag-failures}}).

**Making $k$ as large as possible.** {{eq:context-budget}} has a best value in
the middle, and {{eq:presence-times-attention}} explains why.

**Treating citations as a user-interface feature.** They are how you check the
answer ({{ch:rag-generation}}). A citation nobody verifies is decoration.

**Choosing RAG over long context because of what it can do.** The real reasons
are cost and auditability ({{cite:li2024ragvslongcontext}}). If you claim
otherwise, someone will rebut you, and they will be right.

## 12. Failure Modes

Here are the four stages, each with its symptom. This is {{ch:rag-failures}}'s
classification in miniature, and it is worth carrying with you from the first
chapter.

**Ingestion loss.** The answer is in a table that the parser flattened into
jumbled text. Symptom: answers are consistently wrong for one *type* of
document. It never shows up in retrieval scores, because the text is not in the
index to be retrieved.

**Chunk-boundary loss.** The answer is split across two chunks. Symptom:
retrieval returns a chunk that sits right next to the answer, but not the answer.

**Retrieval miss.** Symptom: recall@$k$ is lower than expected on one group of
queries. Usually these are queries for identifiers such as product codes
({{ch:emb-hybrid}}) or queries that paraphrase the document's wording.

**Generation failure.** The right chunk was in the context, and the model
answered from its own built-in knowledge anyway. Symptom: the answer sounds
plausible, has no citation, and contradicts the retrieved text.

**And the failure behind the failures:** no tracking of which stage failed. Then
every one of the problems above gets reported as "RAG doesn't work", and people
try to fix it by changing the prompt.

## 13. Alternatives

**Long context.** Simpler, and better when everything fits. But enormously more
expensive when it does not ({{eq:cost-ratio}}).

**Fine-tuning.** The right tool for behaviour, format and the style of a field.
The wrong tool for facts.

**Continued pretraining.** This really does add knowledge, but at pretraining
cost. It gives no attribution and no way to remove anything.

**Tool use.** {{ch:llm-function-calling}}: instead of retrieving documents, the
model calls an API (a program interface) that knows the answer. **This is
structurally better whenever the knowledge lives in a system rather than in
written text.** It is used far less than it should be, compared with RAG.

**A search box.** Sometimes the user wanted the documents themselves, not an
answer about them. The honest version of that product is a search engine.

**Model editing.** Changing the weights directly to alter one fact. It is still
at the research stage and easily broken. It is interesting for the same reason
RAG is: it tackles the update problem.

## 14. Evaluation

**Measure retrieval and generation separately, always.** Mixing them is the
field's typical mistake, and {{cite:es2023ragas}} exists because of it. For
retrieval, measure recall@$k$ and precision (the share of retrieved items that
are relevant). For generation, measure groundedness and answer correctness
*given* the retrieved context.

**Find the stage for every failure.** Ask which of the four lost the answer.
Without this, end-to-end accuracy is a number you cannot act on.

**Measure groundedness against the retrieved set** ({{eq:rag-groundedness}}).
You can compute it here, unlike for a bare model.

**Test abstention.** When nothing relevant is retrieved, does the system say so?
Test it with questions you know cannot be answered. A shocking number of systems
have never been asked one.

**Break down the cost per query.** Use {{eq:rag-cost-comparison}}: retrieval,
context tokens, and generation.

**Compare against the honest baselines.** These are the bare model, and stuffing
if the corpus fits. A RAG system that does not beat both gives you four failure
stages for nothing.

## 15. Advanced Concepts

**{{eq:rag-marginal}} versus {{eq:rag-practical}}.** {{cite:lewis2020rag}}
averaged over the retrieved documents. Production systems take the arg-max, the
single best set, which throws away the design's tolerance for retrieval errors.
Nothing forces this choice. It is made to save time per query (latency).
Revisiting it is one of the more interesting directions in this part that few
people have explored.

**{{cite:guu2020realm}}'s question is still open.** Training the retriever
together with the generator is clearly better, and clearly expensive. The
industry uses frozen, ready-made retrievers to save money. Whether that will last
or is only temporary is genuinely unclear.

**Retrieval is a form of conditioning, and conditioning is what
{{ch:llm-prompting}} said a prompt is.** So RAG is really *automatic prompt
building with a search engine attached*. That sounds dismissive, but it is
actually the most useful way to think about {{ch:rag-generation}}. It means every
result about prompting carries over.

**The split between knowledge and behaviour is not clean.** Retrieved examples
can change behaviour (this is *few-shot* prompting, showing the model a few
examples). And fine-tuning does add some facts. The rule in
{{sec:4-intuitive-explanation}} is a strong rule of thumb about *reliability*,
not a proven theorem.

**RAG makes the corpus something your live system depends on.** Its quality,
coverage and freshness are now properties of the system. The biggest quality
gain is often editorial, not technical: writing the twenty missing documents.
This is unglamorous, it is not in any paper, and it is often the right move.

## 16. Connection to Previous Chapters

{{ch:fm-what-they-are}}'s adaptation-information ratio is why fine-tuning cannot
be the answer for facts. {{ch:llm-hallucination}}'s groundedness becomes
computable here, because $\hat{z}$, the retrieved set, exists.
{{ch:llm-long-context}}'s result on usable context is one half of
{{eq:presence-times-attention}}. {{cite:liu2023lost}}'s U-shape is the other half.
{{ch:emb-reranking}}'s recall ceiling comes back as {{eq:rag-ceiling}}, with the
generator in the reranker's place. And {{ch:llm-routing}}'s cascade is where
{{cite:li2024ragvslongcontext}} ends up: route between RAG and long context
instead of choosing one.

## 17. Exercises

1. Derive {{eq:cost-ratio}} from {{eq:rag-cost-comparison}}. Explain why no
   token price appears in it.
2. Recompute the break-even in `rag-cost-model` at a tenth of the token price.
   How much does it move? Why so little?
3. Set $k = 30$ in the same listing. What happens to the ratio? What does
   {{eq:context-budget}} say about whether that $k$ was a good idea anyway?
4. In `knowledge-freshness`, add a domain where 0.5% of facts change each month,
   and find its crossover. What retriever recall would you need to bring the
   crossover under twelve months?
5. Prove {{eq:rag-ceiling}}. State the assumption it makes about the generator.
6. Your RAG system is 70% accurate. Recall@10 is 0.72. Where is the remaining
   error? What should you measure next?
7. Write the argument for using RAG over a corpus that never changes. Which of
   the four properties are you buying?
8. A team proposes fine-tuning every week on new documents instead of using
   retrieval. Give three specific things that will go wrong, referring to
   {{part:9}}.

## 18. Interview Questions

1. What does RAG actually change about a system?
2. Why not fine-tune the knowledge in?
3. Long context windows are getting huge. Is RAG obsolete?
4. What limits a RAG system's accuracy?
5. When would you *not* use RAG?
6. How do you know whether a RAG failure came from retrieval or from generation?
7. What does RAG give you that has nothing to do with accuracy?
8. Your RAG system hallucinates. What are the first three things you check?
9. How does access control work in a RAG system, and where does it break?
10. What is the most expensive part of a RAG system at scale?

## 19. Research Questions

1. Production uses {{eq:rag-practical}}'s arg-max, not {{eq:rag-marginal}}'s
   average. Is there a cheap approximation of the average that brings back
   robustness to retrieval errors?
2. Is there a principled way to decide, *for each query*, between built-in and
   retrieved knowledge, before paying for retrieval? This is
   {{ch:llm-routing}}'s problem of estimating difficulty, in a new setting.
3. Can you get the four properties without moving knowledge out? That would mean
   parametric knowledge that is attributable, updatable and removable. Model
   editing is the attempt, and nothing works reliably yet.
4. {{eq:context-budget}}'s $\rho$ differs from model to model, and nobody has
   measured it for most models. Is there a cheap test that estimates it?
5. Is training the retriever and generator together ({{cite:guu2020realm}})
   worth its cost at today's model sizes? Does the answer change as retrievers
   get cheaper?

## 20. Chapter Summary

RAG does not add knowledge to a model. It **moves knowledge out of the weights**
and puts a retrieval step in front. That move buys four things: freshness,
attribution, access control, and cheap updates. Each one is routine when
knowledge lives outside the model. Each one is impossible, or needs a training
run, when it lives inside. **That imbalance is the argument, and accuracy is not
on the list.**

Fine-tuning is the wrong tool for facts. {{eq:adaptation-information-ratio}}
shows it supplies orders of magnitude less information than pretraining. It
teaches format reliably and facts poorly. Fine-tune for behaviour, retrieve for
facts.

The cost comparison with stuffing comes from structure, not from prices.
{{eq:cost-ratio}}'s $N_c/(kL_c)$ contains no price. So cheaper tokens lower both
sides and leave the ratio unchanged. The measured ratio is thousands of times at
a ten-million-token corpus. And in the RAG bill, generation costs far more than
embedding or the index. The break-even is just $k \cdot L_c$. Below it, the two designs are the same thing. So
**the case for stuffing a small corpus is simplicity and quality, never cost.**

{{eq:presence-times-attention}} is the argument that still holds even if tokens
were free. Stuffing maximises whether the fact is present but hurts attention.
Retrieval does the reverse. **Stuffing is implicit selection by attention, which
you cannot audit. Retrieval is explicit selection by a component you can
measure.**

The costs are real. {{eq:rag-ceiling}} caps accuracy at recall@$k$, which is why
you measure it before anything else. The freshness model shows RAG *losing* at
month zero in every domain, because the recall tax is paid from the first day.
Four stages can lose a question where a bare model had one. But all four can be
inspected, and that ability to check usually matters more than the difference in
quality.

## 21. Further Reading

{{cite:lewis2020rag}} for where RAG began and for {{eq:rag-marginal}}. Notice how
much of the paper's method production systems throw away.
{{cite:guu2020realm}} for retrieval learned during pretraining, the road not
taken.
{{cite:izacard2022atlas}} for the measured version of "retrieval can stand in for
parameters".
{{cite:li2024ragvslongcontext}} for the comparison with long context. Read its
conclusion about routing, not just its headline.
{{cite:gao2023ragsurvey}} for the naive/advanced/modular vocabulary the rest of
this part uses.
