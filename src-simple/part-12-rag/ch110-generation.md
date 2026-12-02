---
id: rag-generation
number: 110
part: XII
tier: full
status: draft
requires: [rag-indexing, rag-chunking, llm-prompting, llm-long-context,
           llm-hallucination, rag-why]
provides: [context-assembly, context-ordering, context-budget-allocation,
           citation-verification, grounded-generation, abstention-in-rag,
           answer-attribution, prompt-template-rag]
citations: [liu2023lost, es2023ragas, ji2023survey, lewis2020rag,
            gao2023ragsurvey, kadavath2022]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Treat *context assembly* — building the prompt from the retrieved chunks — as
  a constrained optimisation, not just gluing text together. You will choose an
  order that accounts for *position effects* (the model pays more attention to
  some places in the prompt than others).
- Split a *token budget* (the fixed number of tokens the model can take) between
  chunks, conversation history and instructions, using a rule you can defend.
- Write generation instructions that make *abstention* — the model saying "I
  don't know" — an outcome it can actually reach.
- Build **citation verification**. This is the chapter's central idea. It turns
  a citation from a decoration on the screen into a guarantee you can measure.

## 2. Why This Matters

Retrieval hands you a ranked list of chunks. Something has to turn that list into
a prompt. Usually that something is a `"\n\n".join(chunks)` written in the first
hour of the project and never looked at again.

This is the most important stage in this part of the book that people rarely
examine. The same chunks, put together differently, give answers that are
measurably different. {{cite:liu2023lost}} showed that models use information at
the *edges* of a long context far better than information in the middle. So
**rank order — best chunk first, then the rest in descending order — puts the
second-best chunk in the worst possible place**, and the worst chunk in a good
one. Fixing this is a free quality gain, and almost nobody does it.

In plain words: a model reading a long prompt is like a student skimming a long
chapter the night before an exam. They remember the start and the end, and the
middle goes blurry. So you should not put your second-most-important point in the
middle.

The bigger claim is about citations. RAG systems show links to sources, and users
trust them. But in most systems **nothing has checked that the cited document
actually supports the sentence it is attached to.** The model was asked to cite,
and it produced a citation. That is all. An unchecked citation is not evidence.
It is *decoration that looks like evidence*. That is worse than no citation,
because it turns a user's healthy doubt into confidence they should not have.
{{sec:9-practical-example}} measures what verification catches.

{{maturity:MATURE}} Building prompts for RAG is well-known practice.
{{maturity:EMERGING}} Citation verification is not standard yet. It is cheap, and
it is the most valuable thing in this chapter.

## 3. Prerequisites

You should know these chapters first:

- {{ch:rag-indexing}} for the retrieved set and its metadata.
- {{ch:rag-chunking}} for what a chunk contains.
- {{ch:llm-prompting}} for prompts as *conditioning* (shaping the model's output
  probabilities rather than giving it hard rules).
- {{ch:llm-long-context}} for the position effects this chapter takes advantage
  of.
- {{ch:llm-hallucination}} for *groundedness* (whether an answer is backed by the
  sources) and abstention.
- {{ch:rag-why}} for the context budget.

## 4. Intuitive Explanation

### Assembly is a decision, not a formatting step

Say you have ten retrieved chunks and a token budget. You must decide **which
chunks to include, in what order, and with what text around them.** Each of these
is a real choice with an effect you can measure.

*Which* is a knapsack problem. Picture packing a bag with a weight limit: each
item has a value and a weight, and you want the most value that fits. Here,
chunks have values (relevance) and costs (tokens). {{ch:rag-why}}'s
{{eq:context-budget}} showed that adding more is not always better. Each extra
chunk spreads the model's attention more thinly across the whole context.

*What order* matters because the model's attention is not even across positions
({{cite:liu2023lost}}). The obvious order — most relevant first, descending — is
actually bad. It puts your second-best evidence in the middle, which is where the
model is least likely to use it.

*What surrounding text* decides three things. Does the model treat the chunks as
authority or as suggestion? Can it say "I don't know"? And does it cite in a form
you can check?

### Citations, and what they are for

Three different things get called a "citation". Mixing them up is the mistake:

**A UI affordance.** A link the user can click. Useful, but it makes no claim
about whether the answer is correct.

**A provenance record.** "This answer was generated from documents 3, 7, and
12." This is true by construction, because those are the documents you put in the
context. But it says nothing about which sentence came from which document, or
whether any of them supports it.

**A verified attribution.** "This sentence is supported by this part of document
7, and something checked." Only this one is evidence.

Most systems ship the second kind and present it as the third. That gap is where
users lose trust, and it is hard to win back. They usually find it by spotting one
confident citation that does not say what the answer claimed.

**Verification closes the gap, and it is cheap.** For each claim in the answer,
check whether the cited text really supports it. {{sec:9-practical-example}}
shows how much of the gap this closes and what it costs.

In plain words: a footnote in an essay only counts if the book it points to
actually says what you wrote. Verification is the teacher who opens the book and
checks.

### Abstention has to be reachable

{{ch:llm-hallucination}} established abstention as a proper outcome, not a
failure. In RAG it matters even more, because the failure is worse. Give a model
irrelevant context and it will often *use* it anyway. The result is an answer
that is fluent, cited, and about the wrong thing. **The citation makes it more
believable, not less.**

A system with no way to abstain turns retrieval failures into confident made-up
answers. That is strictly worse than the plain model it replaced. Making
abstention reachable takes three things: an instruction, an example and a
threshold. It is the difference between a system that gets a bit worse when
things go wrong and one that misleads.

## 5. Formal Explanation

### 5.1 The assembly problem

You have candidates $\{(z_i, r_i, t_i)\}$: each chunk has a relevance $r_i$ and a
token cost $t_i$. You have a budget $B$, and a position-dependent utilisation
$\rho(p)$ — how well the model uses whatever sits at position p. You choose a
subset $S$ and an ordering $\pi$:

$$ \max_{S, \pi} \sum_{i \in S} r_i \cdot \rho\big(\pi(i)\big) \quad \text{s.t.} \quad \sum_{i \in S} t_i \leq B $$ (eq:context-assembly)

Two structures are worth naming. If $\rho$ is constant (every position is used
equally well), this is a **0/1 knapsack**. You take chunks in descending
$r_i/t_i$ — relevance per token — until the budget runs out. That alone is better
than the usual approach of sorting by plain descending-$r_i$. If $\rho$ is not
constant, the ordering becomes a separate problem, and it is linked to which
chunks you select.

### 5.2 Optimal ordering under a non-uniform profile

Fix the set $S$. The order that maximises {{eq:context-assembly}} pairs the
largest $r_i$ with the largest $\rho(p)$. This is the **rearrangement
inequality**, a standard result that says: to get the biggest sum of products,
match big with big and small with small.

$$ \pi^{*} \text{ assigns the } j\text{-th most relevant chunk to the } j\text{-th best position} $$ (eq:optimal-ordering)

In plain words: put your best players in the positions that matter most.

Under {{cite:liu2023lost}}'s U-shape, the best positions are the two ends. So the
best order is not descending rank. It is an **outside-in interleave**:

$$ \text{positions in decreasing } \rho: \quad 1,\, n,\, 2,\, n-1,\, 3,\, \dots $$ (eq:u-shape-ordering)

This puts chunk 1 first, chunk 2 **last**, chunk 3 second, and so on. The
*least* relevant chunks end up buried in the middle, where they will be used
least. You are only reordering text you were going to send anyway: **zero cost,
no extra tokens, no extra calls.**

> **NOTE:** {{eq:optimal-ordering}} only needs $\rho$ to be non-uniform (uneven).
> It does not need it to be U-shaped in particular. Measure $\rho$ for your model
> ({{ch:llm-long-context}}) and sort to match. If $\rho$ turns out to be monotone
> decreasing — always falling as position increases — then descending rank *is*
> the best order. But that is something you find out, not something you assume.

### 5.3 Budget allocation

The context holds more than chunks:

$$ B = \underbrace{B_{\text{sys}}}_{\text{instructions}} + \underbrace{B_{\text{hist}}}_{\text{conversation}} + \underbrace{B_{\text{ctx}}}_{\text{retrieved}} + \underbrace{B_{\text{out}}}_{\text{reserved for the answer}} $$ (eq:budget-decomposition)

$B_{\text{out}}$ — the room left for the model's answer — is the part people
forget. Forgetting it causes cut-off answers in exactly the situations where the
answer needs to be longest: a long conversation and many chunks.

The real contest in any multi-turn chat is between $B_{\text{hist}}$ (the
conversation history) and $B_{\text{ctx}}$ (the retrieved chunks). There is no
universal answer. **A rule you can defend: reserve $B_{\text{out}}$ first, cap
$B_{\text{hist}}$ at a fixed budget and summarise anything beyond it, and give
what is left to retrieval.** The reason: history still works fine when you
summarise it, but retrieved evidence breaks when you cut it off.

In plain words: an old conversation can be squeezed into "we talked about X and
agreed Y". A policy document cut off halfway might lose the one sentence that
answers the question.

### 5.4 Groundedness and citation verification

{{ch:llm-hallucination}} defined groundedness. RAG makes it something you can
compute ({{eq:rag-groundedness}}), because you know exactly which sources the
model was given. Split an answer into claims $c_1 \dots c_m$, each with a cited
span $\sigma(c_j)$ — the piece of source text it points to:

$$ \text{verified}(c_j) = \Ind\big[\, \sigma(c_j) \text{ entails } c_j \,\big], \qquad \text{attribution rate} = \frac{1}{m}\sum_j \text{verified}(c_j) $$ (eq:attribution-rate)

**You can check this without knowing the true answer**, and that is what makes it
usable in a live system. You are not asking whether the claim is *true*. You are
only asking whether the cited text supports it. This is {{ch:llm-hallucination}}'s
point — groundedness can be measured while truth cannot — now arriving with an
implementation.

The verifier can be simple word overlap, an NLI model (*natural language
inference*: a model trained to decide whether one sentence follows from another),
or an LLM judge ({{cite:es2023ragas}}). The usual trade applies: cheaper means
less accurate. All three are far cheaper than the generation they check.

### 5.5 What verification buys, precisely

Let $\alpha$ be the share of claims that are truly unsupported. Let the verifier
have true-positive rate $\tau$ (how often it catches a bad claim) and
false-positive rate $\phi$ (how often it wrongly rejects a good one). After you
remove the claims the verifier rejects:

$$ \text{unsupported rate after} = \frac{\alpha(1 - \tau)}{\alpha(1-\tau) + (1-\alpha)(1 - \phi)} $$ (eq:post-verification-rate)

and the share of good claims wrongly dropped is $\phi$. **This is
{{eq:risk-coverage}} again** — the abstention trade-off from
{{ch:llm-hallucination}}. But here it is applied per claim instead of per whole
answer. That is a strictly better place to apply it. The system can drop one bad
sentence instead of refusing the entire answer.

## 6. Mathematical Foundation

### 6.1 Why more chunks stop helping

{{eq:context-assembly}} makes {{ch:rag-why}}'s claim exact. Adding chunk $k+1$
changes the objective by

$$ \Delta = \underbrace{r_{k+1}\rho(p_{k+1})}_{\text{new evidence}} \;-\; \underbrace{\sum_{i \leq k} r_i \big[\rho_k(p_i) - \rho_{k+1}(p_i)\big]}_{\text{dilution of existing evidence}} $$ (eq:marginal-chunk-value)

The first term — the value of the new chunk — shrinks as $k$ grows, because
chunks arrive in descending order of relevance. The second term — the damage to
the chunks already there — grows. A longer context spreads $\rho$ thinner and
pushes existing chunks toward the middle. **So there is a $k$ where $\Delta$ turns
negative. Past that point, retrieving more actively hurts.**

In plain words: inviting one more expert to a meeting helps at first. But each
new guest adds less, and everyone else gets less time to speak. At some point the
next guest makes the meeting worse.

That is the "sweet spot in the middle" that {{ch:rag-why}} promised, now with a
reason behind it. It also explains a common and confusing observation. Raising $k$
improves retrieval recall and makes answers worse *at the same time*. That looks
contradictory until you notice the two effects are different terms of the same
expression.

### 6.2 The verification asymmetry

Here is why verification is unusually worth doing, even with a mediocre
verifier. The two kinds of error cost very different amounts:

$$ \text{false negative (drop a good claim)} \to \text{a less complete answer} $$
$$ \text{false positive (keep a bad claim)} \to \text{a confident cited falsehood} $$ (eq:verification-asymmetry)

The top of {{eq:post-verification-rate}} falls as $\tau$ rises. Meanwhile the only
cost of a large $\phi$ is a less complete answer. So **the setting should lean
aggressive**: when in doubt, drop the borderline claim. That is the opposite of
the usual instinct with a classifier. It follows from the imbalance in costs, not
from personal taste.

In plain words: leaving out a true sentence makes the answer a bit shorter.
Keeping a false sentence with a citation makes the answer confidently wrong.
Those are not equal mistakes.

**But notice there is a region where no judgement is needed at all.** Suppose the
verifier's scores for truly supported claims never go below some floor
$v_{\min}$. Then every threshold under that floor gives $\phi = 0$:

$$ \theta < v_{\min} \;\Longrightarrow\; \phi = 0 \;\text{ and }\; \tau > 0 $$ (eq:free-verification-region)

This catches some made-up claims at literally zero cost in completeness.
{{sec:9-practical-example}} measures how much this free region is worth. The
answer is: enough to make verification worth deploying even for a team that will
not drop a single correct claim.

### 6.3 Instructions are conditioning, not rules

{{ch:llm-prompting}}'s {{eq:prompt-conditioning}} applies in full. "Only use the
provided context" does not *force* the model to do anything. It *conditions* it —
it shifts the odds. {{eq:next-token-distribution}} still gives a non-zero
probability to every possible continuation, including one drawn from the model's
*parametric memory* (what it learned during training).

$$ \Prob[\text{ungrounded claim}] > 0 \quad \text{regardless of the instruction} $$ (eq:instructions-not-guarantees)

**So instructions lower a rate, and verification gives a guarantee.** If a
system's whole groundedness plan lives in the prompt, it has an error rate it has
never measured. This is the same distinction {{ch:llm-structured-output}} drew
between asking for JSON in the prompt and *masking* the output so only valid JSON
is possible. It is a running theme of this book. Here it lands on the most
important property RAG claims to offer.

In plain words: a "please drive carefully" sign lowers accidents. A speed bump
actually stops speeding. Instructions are the sign; verification is the bump.

## 7. Internal Mechanics

```mermaid {#fig:context-assembly caption="From ranked chunks to a verified answer. The two boxes below the main path are the ones most systems omit: the reorder is free, and the verifier is the only step that makes a citation mean anything."}
flowchart TD
    R["ranked chunks + metadata"] --> SEL["select under budget<br/>(eq:context-assembly)"]
    SEL --> DED["deduplicate<br/>near-identical chunks"]
    DED --> ORD["reorder outside-in<br/>(eq:u-shape-ordering)"]
    ORD --> FMT["format: id, source,<br/>heading path, text"]
    FMT --> P["prompt: instructions +<br/>context + history + question"]
    P --> G["generate with<br/>inline citations"]
    G --> V["verify each claim<br/>against its cited span<br/>(eq:attribution-rate)"]
    V --> A["answer + checked citations"]
    V -.->|"attribution rate low"| AB["abstain or flag"]
```

### 7.1 Formatting a chunk

Each chunk needs a **short, stable identifier the model can cite**, plus enough
provenance (source details) for the citation to be checkable:

```text
[3] Q3 Report → EMEA → Logistics (2024-10-02)
Regional throughput improved by 12% following the depot consolidation...
```

Three things are worth the tokens they use. The **bracketed id** gives the model
a cheap citation token — much more reliable than asking it to copy out a title.
The **heading path** ({{ch:rag-ingestion}}) supplies context the chunk lacks on its
own. The **date** lets the model prefer recent evidence and notice conflicts.

Use numeric ids, not document titles. A number is one token, it cannot be
confused with anything else, and it maps straight back to a source. If you ask a
model to cite `"the Q3 EMEA logistics report"`, it will tend to paraphrase. A
paraphrased citation cannot be checked automatically.

### 7.2 The instruction block

These are the instructions that actually change behaviour, roughly in order of
effect:

- **Cite inline, per claim**, in a fixed format. This is what makes
  {{eq:attribution-rate}} possible to compute at all. If all citations sit at the
  end of the answer, you cannot check them claim by claim.
- **An explicit abstention instruction with a phrase to use.** For example: "If
  the context does not contain the answer, say *I don't have that information.*"
  Naming the exact output makes it reachable ({{ch:llm-prompting}}).
- **A conflict instruction.** Retrieved chunks disagree more often than teams
  expect — an old policy and its replacement, or regional versions. Without an
  instruction, the model quietly picks one.
- **Scope.** Say whether the model may add its own background knowledge to the
  context. Either answer is defensible. Leaving it unsaid is not.

### 7.3 Deduplication before assembly

{{ch:emb-vector-db}}'s {{eq:duplicate-slot-loss}} shows up here as wasted budget.
Overlapping chunks ({{ch:rag-chunking}}) and near-duplicate documents
({{ch:rag-ingestion}}) both produce retrieved sets where three of eight slots say
the same thing.

Remove duplicates *after* retrieval and *before* assembly. Use a content hash (a
fingerprint of the text) for exact matches, and high cosine similarity for near
matches. **This is the cheapest way to raise the effective $k$ without raising
the budget.** And by {{eq:marginal-chunk-value}}, it does so without the
attention-thinning that raising the real $k$ would cause.

## 8. Implementation

```python {tier=A name=context-ordering}
"""Reordering the same chunks, for free.

A model does not use context uniformly by position (ch:llm-long-context). Given
a position-utilisation profile rho, eq:optimal-ordering says pair the most
relevant chunk with the best position -- which under a U-shaped rho means an
outside-in interleave, NOT descending rank.

Nothing here changes which chunks are sent or how many tokens are spent. It is a
permutation of text you were already going to send.

The rho profiles below are INPUTS, stated explicitly rather than fitted: a flat
control, a U-shape of the kind reported for long-context models, and a
monotone-decreasing alternative. The conclusion is a function of rho, and the
listing shows how it changes when rho does.
"""
import numpy as np

rng = np.random.default_rng(31)

N_CHUNK, N_TRIAL = 12, 4000

PROFILES = {
    "flat": lambda n: np.ones(n),
    "U-shaped": lambda n: 0.45 + 0.55 * np.abs(np.linspace(-1, 1, n)) ** 1.6,
    "monotone decreasing": lambda n: np.linspace(1.0, 0.35, n),
}


def descending(order_by_relevance):
    """The usual: best chunk first, then descending."""
    return list(order_by_relevance)


def outside_in(order_by_relevance):
    """eq:u-shape-ordering: 1st, last, 2nd, second-last, ... -- the most
    relevant chunks at the ends, the least in the middle."""
    n = len(order_by_relevance)
    slots = [None] * n
    lo, hi = 0, n - 1
    for j, c in enumerate(order_by_relevance):
        if j % 2 == 0:
            slots[lo] = c
            lo += 1
        else:
            slots[hi] = c
            hi -= 1
    return slots


def shuffled(order_by_relevance):
    return list(rng.permutation(order_by_relevance))


STRATEGIES = {"descending rank": descending,
              "outside-in": outside_in,
              "random": shuffled}


# One fixed set of relevance draws, shared by every strategy and profile, so
# that any difference between strategies is attributable to placement alone.
DRAWS = np.sort(rng.random((N_TRIAL, N_CHUNK)), axis=1)[:, ::-1]


def expected_utilisation(strategy, rho):
    """Sum of relevance x position-utilisation over the shared relevance draws --
    the objective of eq:context-assembly with the subset held fixed."""
    totals = []
    for rel in DRAWS:
        placed = strategy(list(range(N_CHUNK)))       # placed[p] = chunk index
        totals.append(sum(rel[c] * rho[p] for p, c in enumerate(placed)))
    return float(np.mean(totals))


for pname, pfn in PROFILES.items():
    rho = pfn(N_CHUNK)
    print(f"\n{pname} profile   rho = "
          + " ".join(f"{v:.2f}" for v in rho))
    base = None
    for sname, sfn in STRATEGIES.items():
        val = expected_utilisation(sfn, rho)
        if base is None:
            base = val
        print(f"   {sname:<20}{val:>9.4f}{(val / base - 1) * 100:>+9.2f}%")

print("""
Under the FLAT profile the deterministic strategies score IDENTICALLY -- not
approximately, exactly -- because with rho constant the objective is just the sum
of relevances and placement cannot change it. That is the control: if position
does not matter, ordering does not matter, and every difference in the blocks
below is attributable to rho alone.

Under the U-SHAPED profile the outside-in order beats descending rank. The
mechanism is eq:optimal-ordering, a rearrangement inequality: descending rank
puts the SECOND most relevant chunk in position two, which under a U-shape is
among the worst places in the context. Outside-in puts it last instead -- one of
the best -- and pushes the least relevant chunks into the middle where their low
utilisation costs least.

Note that random ordering scores close to descending rank. That is worth
knowing on its own: descending rank is not a good order that outside-in improves
slightly, it is a MEDIOCRE order that happens to be the obvious one. Sorting by
relevance feels right and, under a U-shape, buys almost nothing over shuffling.

And the gain is free. No extra tokens, no extra calls, no model change -- a
permutation of text already being sent.

The MONOTONE DECREASING block is the honest control on the recommendation. If
your model's rho falls with position rather than U-shaping, descending rank IS
optimal and outside-in is a mistake. eq:optimal-ordering depends on rho being
non-uniform, not on its shape, so measure rho for your model (ch:llm-long-context)
rather than adopting a conclusion from a paper about a different one.""")
```

```python {tier=A name=citation-verification}
"""An unverified citation is decoration. Verification is what makes it evidence.

Every claim in a generated answer carries a citation. Some claims are genuinely
supported by the cited chunk; some are not -- drawn from parametric memory, from a
different chunk, or fabricated. Nothing in the generation step distinguishes
them, because the model was asked to cite and it emitted a citation.

We simulate answers at a known unsupported rate, run a verifier over each claim,
and measure eq:post-verification-rate: what survives, and at what cost in dropped
good claims. The verifier is a lexical-overlap proxy; a real one is an NLI model
or an LLM judge, both stronger and both far cheaper than the generation.
"""
import numpy as np

rng = np.random.default_rng(17)

N_ANSWER, CLAIMS_PER_ANSWER, VOCAB = 1500, 6, 400
UNSUPPORTED_RATE = 0.22        # fraction of claims not entailed by their citation
CHUNK_LEN, CLAIM_LEN = 60, 12


def make_case():
    """One claim with its cited chunk.

    A SUPPORTED claim is a PARAPHRASE of the chunk, not a copy of it -- so it
    shares most of the chunk's content words and introduces some of its own.
    An UNSUPPORTED claim is about the right topic and says something the chunk
    does not, so it shares fewer.

    The two distributions therefore OVERLAP, which is what makes the threshold
    sweep a real trade-off rather than an exercise. A verifier that separated
    them perfectly would not need a threshold, and would not resemble any
    verifier you can build.
    """
    chunk = rng.choice(VOCAB, CHUNK_LEN, replace=False)
    outside = np.setdiff1d(np.arange(VOCAB), chunk)
    supported = rng.random() > UNSUPPORTED_RATE
    if supported:
        n_shared = int(rng.integers(5, CLAIM_LEN + 1))    # 42%-100% overlap
    else:
        n_shared = int(rng.integers(2, 11))               # 17%-83% overlap
    claim = np.concatenate([
        rng.choice(chunk, n_shared, replace=False),
        rng.choice(outside, CLAIM_LEN - n_shared, replace=False)])
    return set(chunk.tolist()), set(claim.tolist()), supported


def coverage(chunk, claim):
    """Fraction of the claim's content present in the cited span. A crude but
    real verifier: an NLI model or LLM judge does the same job better."""
    return len(claim & chunk) / len(claim)


cases = [make_case() for _ in range(N_ANSWER * CLAIMS_PER_ANSWER)]
scores = np.array([coverage(c, m) for c, m, _ in cases])
truth = np.array([s for _, _, s in cases])

baseline = 1 - truth.mean()
print(f"claims: {len(cases):,}   genuinely unsupported: {baseline:.1%}")
print(f"\n{'threshold':>10}{'claims kept':>13}{'unsupported kept':>18}"
      f"{'good dropped':>14}{'unsupported caught':>20}")
print("-" * 76)

for thr in [0.0, 0.40, 0.50, 0.58, 0.67, 0.75, 0.84, 0.92]:
    keep = scores >= thr
    if keep.sum() == 0:
        continue
    kept_rate = keep.mean()
    unsupported_kept = (~truth[keep]).mean()
    good_dropped = (truth & ~keep).sum() / truth.sum()
    caught = (~truth & ~keep).sum() / (~truth).sum()
    print(f"{thr:>10.2f}{kept_rate:>13.1%}{unsupported_kept:>18.1%}"
          f"{good_dropped:>14.1%}{caught:>20.1%}")

print(f"""
The threshold=0.00 row is the system almost everyone ships: every claim is kept,
every citation is displayed, and {baseline:.0%} of what the user reads is a
confident statement attached to a source that does not support it. Nothing about
the output signals which ones. The citation is not merely uninformative there --
it is actively harmful, because it converts a reader's healthy scepticism into
misplaced confidence.

Now walk down the threshold column, and note that it has two regimes rather than
one.

The first rows are a FREE REGION. Up to the lowest coverage any genuine
paraphrase achieves, the filter catches a third of the fabrications and drops
nothing -- because no supported claim scores that low. Every system should take
this region unconditionally; it is a pure gain and it requires no judgement about
how to value the trade.

Past it the trade turns, and turns UNFAVOURABLY: each further point of
unsupported claims caught costs several points of good claims dropped. That is
worth stating plainly, because the tidy story would be that the curve stays
favourable throughout and it does not. Reaching zero unsupported claims here
means discarding three quarters of the good ones, which is not a system anyone
would ship.

So the recommendation is conditional rather than universal. Take the free region
always. Beyond it, eq:verification-asymmetry is the argument for leaning
aggressive -- a dropped good claim costs COMPLETENESS while a kept bad claim
costs a confident cited falsehood, and those are not comparable harms -- but it
is a genuine trade with a genuine cost, and where you sit on it is a product
decision about how much incompleteness your users will tolerate.

Note also what this measurement does NOT require: no ground truth about whether
the claim is TRUE. It asks only whether the cited text supports it, which is
checkable from material you already have. That is ch:llm-hallucination's point
that groundedness is measurable while truth is not, arriving with an
implementation -- and it is why this is deployable as a runtime filter rather
than only as an offline evaluation.

The verifier here is deliberately crude -- lexical overlap. An NLI model or an LLM
judge does the same job substantially better and still costs a fraction of the
generation being checked. The reason to show the crude version is that even it
separates the two populations well, so the usual objection -- that verification
is too expensive or too unreliable to be worth it -- does not survive contact with
the numbers.""")
```

## 9. Practical Example

**Ordering.** Under a flat profile — every position used equally — every
ordering strategy scores the same. That is the *control*, the baseline that makes
the other results meaningful. If position does not matter, order does not matter.

Under a U-shaped profile, the outside-in order beats descending rank. The reason
is {{eq:optimal-ordering}}. Descending rank puts your **second-best evidence in
position two**, which under a U-shape is one of the worst places in the context.
Outside-in puts it last instead — one of the best places — and pushes the weakest
chunks into the middle, where poor attention costs least.

In the measurements, outside-in scores **14.9% above descending rank** under the
U-shaped profile. Random ordering scores within half a percent of descending.
That second fact is worth stopping on. **Descending rank is not a good order that
outside-in slightly improves. It is a mediocre order that just happens to be the
obvious one.** Sorting by relevance feels right. Under a U-shape it gains almost
nothing over shuffling the chunks randomly.

And the gain is free. No extra tokens, no extra calls, no model change — just a
reshuffle of text you were already sending.

The monotone-decreasing block is the honest check on this advice. **If your
model's $\rho$ falls steadily with position instead of forming a U, descending
rank is best and outside-in is a mistake.** In the measurements it loses 12.0%
there. {{eq:optimal-ordering}} needs $\rho$ to be uneven, not specifically
U-shaped. So measure $\rho$ for your own model ({{ch:llm-long-context}}) instead of
borrowing a conclusion about a different one.

**Citation verification.** The `threshold = 0.00` row is the system almost
everyone ships. Every claim is kept and every citation is shown. And **22% of what
the user reads is a confident statement attached to a source that does not
support it.** Nothing in the output marks which ones those are.

In plain words: more than one sentence in five has a source link that does not
back it up — and the user cannot tell which.

Stepping through the thresholds shows **two regimes, not one**. This corrected
what I expected to find.

The first is a **free region**. Set the threshold below the lowest score any
genuine paraphrase gets. There, the filter catches **34% of the made-up claims
while dropping zero good ones.** No supported claim scores that low, so there is
nothing to lose. Every system should take this region, no questions asked.

Past that point the trade turns, and it turns *against* you. Each extra point of
unsupported claims caught costs several points of good claims. Getting unsupported
claims all the way to zero means throwing away three quarters of the good ones.
Nobody would ship that. **The neat story would be that the curve stays favourable
the whole way. It does not.**

So the advice depends on where you are. Always take the free region. Beyond it,
{{eq:verification-asymmetry}} argues for leaning aggressive. A dropped good claim
costs completeness, while a kept bad claim costs a confident, cited falsehood, and
those harms are not comparable. But it is a real trade with a real cost. Where you
sit on it is a product decision about how much incompleteness you can tolerate. It
is not a fact about verification.

> **IMPORTANT:** This measurement needs **no knowledge of whether the claim is
> actually true.** It only asks whether the cited text supports it, using material
> you already have. That is {{ch:llm-hallucination}}'s groundedness point arriving
> with an implementation. It is why verification can run as a live filter on every
> answer, not just as an offline evaluation.

The verifier here is deliberately crude — it just measures word overlap. An NLI
model or an LLM judge does the job much better, at a small fraction of the cost
of generation. The reason to show the crude version is that **even it separates
the good claims from the bad ones well.** So the usual objection — that
verification is too expensive or too unreliable — does not survive the numbers.

## 10. Production Considerations

**Reserve output tokens first** ({{eq:budget-decomposition}}). Cut-off answers
appear exactly when the answer needed to be longest.

**Remove duplicate chunks before assembly.** It is the cheapest way to raise the
effective $k$ without paying {{eq:marginal-chunk-value}}'s attention-thinning
cost.

**Measure $\rho$ for your model, then order to match.** A *needle test* — hide one
key fact at different positions and see if the model finds it — at your usual
context length ({{ch:llm-long-context}}) takes an afternoon. It settles
{{eq:optimal-ordering}}.

**Use short numeric chunk ids.** One token, unambiguous, easy to trace, and
checkable — unlike a title the model can paraphrase.

**Verify citations at runtime and act on the result.** Drop the claim, flag it, or
abstain. Logging the attribution rate without acting on it is just measurement for
show.

**Log the attribution rate as a main metric**, for each query and overall. It is
the closest thing RAG has to a correctness signal that needs no labelled data.

**Give abstention a named phrase, and test it.** Send deliberately unanswerable
questions in CI (the automatic tests that run on every code change). A system that
has never been asked one will not handle one.

**Log the full assembled prompt, not just the chunk ids.** When an answer turns
out wrong six weeks later, you need the exact bytes the model saw. You cannot
rebuild them from ids once chunking or formatting has changed.

## 11. Common Mistakes

**Joining chunks in rank order without measuring $\rho$.**

**Showing citations nobody checked.** {{eq:attribution-rate}}: this is the
chapter's central mistake, and it is worse than showing no citations.

**Filling the context just because there is room.**
{{eq:marginal-chunk-value}} turns negative.

**No abstention path.** This turns retrieval failures into confident made-up
answers.

**Citations at the end of the answer instead of per claim.** These cannot be
checked, by design.

**Forgetting $B_{\text{out}}$.**

**Assuming an instruction is a guarantee.**
{{eq:instructions-not-guarantees}} — prompting lowers a rate; verification gives a
guarantee.

**Letting history crowd out retrieval.** History survives summarising; evidence
does not survive being cut off.

## 12. Failure Modes

**A confident, ungrounded answer with a citation.** This is the worst failure in
RAG, because the citation *raises* credibility. Only verification catches it.

**Lost-in-the-middle miss.** The right chunk was in the context, at position five
of ten, and the model ignored it. The symptom: the answer gets better when $k$ is
*reduced*. That pattern tells you what is going on.

**Context overflow silently cutting off evidence.** The client library drops the
last chunks, and nothing reports it.

**Answering from memory despite good context.** The symptom: the answer sounds
plausible, has no citation, and contradicts a retrieved chunk.

**A conflict resolved silently.** Two chunks disagree. The model picks one and
presents it as settled.

**Citation drift after re-chunking.** Stored offsets now point at the wrong text.
So verification rejects correct claims — and the team switches verification off
instead of fixing the offsets.

**Abstention that never happens**, because the instruction exists but the
threshold does not.

## 13. Alternatives

**Generate first, then retrieve to verify.** Write the answer first. Then
retrieve evidence for each claim and drop the unsupported ones. This is slower,
and it makes attribution the *main* mechanism rather than a check.

**Extractive answering.** Return the retrieved passages themselves instead of a
generated answer. It is perfectly grounded by design and less fluent. It is the
right choice more often than product teams expect — especially for high-stakes
lookups.

**Structured output** ({{ch:llm-structured-output}}). Force the output into a
schema of `{claim, citation}` pairs. Then {{eq:attribution-rate}} can be computed
without parsing prose. Cheap, and not used enough.

**Summarise each chunk before assembly.** Shrink each chunk to the part relevant
to the query, so more evidence fits in the budget. The cost: one extra call per
chunk, and one more place to lose information.

**Long context, no assembly.** Send everything and let attention pick
({{cite:li2024ragvslongcontext}}). You accept {{ch:rag-why}}'s cost and lose a
selection step you can audit.

**Generate in steps, retrieving partway through the answer**
({{ch:rag-agentic}}). This replaces one assembly decision with several.

## 14. Evaluation

**Attribution rate** ({{eq:attribution-rate}}). This is the main metric of the
chapter, and it needs no labels.

**Groundedness and answer relevance** ({{cite:es2023ragas}}), with the cautions
about LLM judges from {{part:25}}.

**Position sensitivity.** Keep the chunk set fixed, shuffle the order, and measure
how much the results vary. This directly measures $\rho$'s effect on your real
workload.

**Abstention rate** on unanswerable questions, which should be high, and on
answerable ones, which should be low. Measure both, or the number means nothing.

**Answer correctness given perfect context.** Supply the correct ("gold") chunk
and measure. This separates generation from retrieval. It is the only way to know
which stage {{ch:rag-failures}} should blame.

**Context utilisation**: how many of the supplied chunks get cited at all. If this
is always low, $k$ is too high and {{eq:marginal-chunk-value}} has gone negative.

## 15. Advanced Concepts

**Assembly is prompt engineering with a search engine attached.** This is
{{ch:rag-why}}'s framing, made concrete. Everything {{ch:llm-prompting}} showed
about conditioning, ordering effects and sensitivity to instructions applies here.
The RAG research mostly rediscovers it.

**Abstaining on single claims beats abstaining on whole answers.**
{{eq:post-verification-rate}} works per claim, so a system can drop one sentence
and keep the rest. That is a finer tool than {{ch:llm-hallucination}}'s
all-or-nothing refusal. And you get it for free once citations are per claim.

**Verification changes what generation is for.** If every claim is checked, the
generator's job is to *recombine the supplied evidence fluently*, not to know
things. That argues for a smaller, cheaper model than teams usually pick. It is
{{ch:llm-routing}}'s cascade, applied to the generation stage.

**Conflicting evidence is poorly specified in almost every system.** Retrieved
chunks disagree regularly. The right behaviour is a product decision: prefer the
recent one, prefer the authoritative one, or show both. That decision is almost
never made on purpose, so the model makes it by accident.

**The citation format is a contract with three parties.** The model must produce
it, the verifier must parse it, and the user must be able to follow it. Optimising
for any one alone breaks the others. Prose citations suit the user but make
verification impossible.

## 16. Connection to Previous Chapters

{{ch:llm-long-context}}'s position effects are what {{eq:optimal-ordering}} makes
use of. Its finding about usable context length is why
{{eq:marginal-chunk-value}} turns negative. {{ch:llm-prompting}}'s idea of
prompts as conditioning is why {{eq:instructions-not-guarantees}} holds.
{{ch:llm-structured-output}}'s split between prompting and masking has the same
shape as this chapter's split between instruction and verification.
{{ch:llm-hallucination}}'s groundedness becomes an implementation here, and its
risk–coverage curve comes back at the level of single claims.
{{ch:emb-vector-db}}'s duplicate-crowding equation is why deduplication comes
before assembly.

## 17. Exercises

1. Prove {{eq:optimal-ordering}} from the rearrangement inequality. State what it
   assumes about $\rho$ being independent of content.
2. Derive the $k$ at which {{eq:marginal-chunk-value}} turns negative for
   $\rho(p) = 1/(1 + \beta n)$ and relevance that decays geometrically (each chunk
   a fixed fraction as relevant as the one before).
3. In `context-ordering`, add a profile with a single sharp peak at position one.
   What is the best ordering? Does outside-in still help?
4. Change the same listing so relevance values have many ties. Does the gain from
   reordering grow or shrink, and why?
5. In `citation-verification`, raise `UNSUPPORTED_RATE` to 0.4. How does the best
   threshold move under {{eq:verification-asymmetry}}?
6. Replace the word-overlap verifier with one that also requires the claim's
   numbers to appear in the chunk. What does that fix, and what does it miss?
7. Using {{eq:post-verification-rate}}, compute the surviving unsupported rate
   for $\alpha = 0.2$, $\tau = 0.8$, $\phi = 0.1$.
8. Design the position-sensitivity test for a live system. What do you shuffle,
   what do you keep fixed, and what do you measure?

## 18. Interview Questions

1. How do you order retrieved chunks in the prompt, and why?
2. What is wrong with a citation nobody checked?
3. How would you verify a citation automatically?
4. Why does adding more retrieved chunks eventually hurt?
5. How do you make a RAG system say "I don't know"?
6. Two retrieved chunks contradict each other. What should happen?
7. What is the difference between an instruction and a guarantee?
8. Your answer is right but cites the wrong source. Does that matter?
9. How do you budget the context window in a multi-turn RAG system?
10. How would you tell whether a wrong answer was retrieval's fault or
    generation's?

## 19. Research Questions

1. $\rho$ depends on the model and on context length, and it is rarely measured.
   Is there a cheap test that estimates it well enough to drive
   {{eq:optimal-ordering}} automatically?
2. {{eq:optimal-ordering}} assumes how well a position is used does not depend on
   content. That is false — related chunks placed together may support each other.
   What does the linked problem look like?
3. Can claim-level verification be made differentiable (so gradients flow through
   it) and trained together with generation, instead of bolted on afterwards?
4. Is there a principled rule for conflicting evidence that is more than a
   hand-written list of preferences?
5. If verification is reliable, how small can the generator be before quality
   drops? Nobody has drawn that curve, and it decides the economics of the whole
   design.

## 20. Chapter Summary

Context assembly is a **constrained optimisation** ({{eq:context-assembly}}), not
just gluing text together. You choose which chunks, in what order, with what
framing, within a budget.

**Ordering is free quality.** {{eq:optimal-ordering}} is a rearrangement
inequality: pair the most relevant chunk with the best position. Under a U-shaped
profile, that means an outside-in interleave rather than descending rank.
Descending rank buries your second-best evidence in the worst spot in the context.
In the measurements, outside-in beats descending under a U-shape and *loses* under
a steadily falling profile. So **measure $\rho$ instead of borrowing a
conclusion.**

**More chunks stop helping, and there is a reason.**
{{eq:marginal-chunk-value}}: each new chunk adds less, while the thinning of
attention on the existing chunks grows. So there is a $k$ past which retrieving
more hurts. That is why recall can go up while answer quality goes down.

**The central claim: an unchecked citation is decoration.** Most systems show
provenance and present it as attribution. With 22% of claims unsupported in the
measurements, the shipped setup hands users confident statements attached to
sources that do not back them up — and nothing marks which ones. Verification
({{eq:attribution-rate}}) fixes this. It needs **no knowledge of what is actually
true** — only whether the cited text supports the claim. Even a crude word-overlap
verifier separates good claims from bad ones well. The threshold sweep has two
regimes. First, a **free region** ({{eq:free-verification-region}}) below the
lowest score of any supported claim. It catches 34% of made-up claims at zero cost
in completeness, and every system should take it. Beyond it lies a genuine trade,
where each extra point caught costs several points of good claims.
{{eq:verification-asymmetry}} argues for leaning aggressive there. A dropped good
claim costs completeness, while a kept bad one costs a confident, cited falsehood.
But it is a product decision, not a free lunch.

Underneath it all is {{eq:instructions-not-guarantees}}: **prompting lowers a
rate; verification gives a guarantee.** It is the same distinction
{{ch:llm-structured-output}} drew for JSON, now applied to the property RAG most
claims to offer.

## 21. Further Reading

{{cite:liu2023lost}} for the position effects behind {{eq:optimal-ordering}}. Read
it as a *measurement of one family of models*, which is how this chapter uses it.
{{cite:es2023ragas}} for groundedness metrics that need no reference answers, and
for a practical verifier design.
{{cite:ji2023survey}} for the map of hallucination types. Citation verification
deals with one branch of it.
{{cite:lewis2020rag}} to see how thin the original assembly step was —
concatenation in rank order — and how little most systems have changed since.
{{cite:kadavath2022}} for models' own confidence signals. These offer another route
to the abstention decision that this chapter reaches through verification.
