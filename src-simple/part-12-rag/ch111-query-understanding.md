---
id: rag-query-understanding
number: 111
part: XII
tier: full
status: draft
requires: [rag-generation, rag-indexing, emb-what-they-are, emb-hybrid,
           llm-prompting, rag-why]
provides: [query-rewriting, hypothetical-document-embedding, query-expansion,
           multi-query-retrieval, query-decomposition, query-classification,
           conversational-query-resolution, retrieval-key]
citations: [gao2023hyde, ma2023rewrite, cormack2009rrf, karpukhin2020dpr,
            liu2023lost, gao2023ragsurvey, wang2022e5]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Explain why a question is a poor *retrieval key* — the thing you search with.
  The reason comes from the asymmetry {{ch:emb-what-they-are}} identified:
  questions and answers look different.
- Build and measure HyDE (searching with a made-up answer). You will see the
  surprising result that the made-up document's *factual accuracy does not
  matter*.
- Break multi-hop questions (ones that need several facts from different places)
  into smaller questions, and measure what this gains against what it costs.
- Resolve references in a conversation — words like "it" or "that one" — before
  you retrieve.
- Decide which of these techniques a given system actually needs.

## 2. Why This Matters

Every chapter so far has taken the query as given. This one asks a new question:
is the text the user typed the right thing to search with? Usually, the answer is
no.

The reason is built into the problem; it is not bad luck.
{{ch:emb-what-they-are}} showed that relevance links a *question* to an
*answer*, and that the two look nothing alike:

> *"why is my build slow"* — the document that answers it says
> *"incremental compilation is disabled when the output directory is on a
> network mount"*, and shares almost no words with the question.

An embedding model is trained to put similar texts near each other. Here you are
asking it to put *dissimilar* texts near each other. That is the gap that the
asymmetric training of {{cite:karpukhin2020dpr}} and the query/passage prefixes
of {{cite:wang2022e5}} were built to patch. They patch it only partly.

*Query transformation* attacks the same gap from the other side: **change the
query until it looks like the thing you are searching for.**
{{cite:gao2023hyde}}'s version of this is startling, and
{{sec:9-practical-example}} confirms it. The transformed query works *even when
it is factually wrong*, because it is used as a search key, not as an answer.

In plain words: if you are looking for a lost dog in a crowd, a photo of any dog
of the same breed helps more than the sentence "where is my dog?". The photo does
not have to be of *your* dog.

{{maturity:MATURE}} Query rewriting and expansion have been used in information
retrieval for decades. {{maturity:EMERGING}} Rewriting and decomposition using
LLMs are recent and effective. But the papers that report them usually leave out
what they cost.

## 3. Prerequisites

You should know these chapters first:

- {{ch:emb-what-they-are}} for the query/document asymmetry and the prefix
  convention.
- {{ch:emb-hybrid}} for what lexical (exact-word) retrieval does with a rewritten
  query, and for the warnings about fusion.
- {{ch:rag-indexing}} for pulling constraints out of a query.
- {{ch:llm-prompting}} for the generation step that produces rewrites.
- {{ch:rag-generation}} for what happens after retrieval.

## 4. Intuitive Explanation

### The query is not the target

There are four ways the text a user types differs from the text that answers
them. Here they are, roughly in order of how much damage each does:

**Vocabulary.** Users describe symptoms; documents describe causes. Compare
*"page won't load"* with *"HTTP 504 gateway timeout"*.

**Length and form.** A five-word question against a two-hundred-word passage.
Even when the words match, {{ch:emb-what-they-are}}'s geometry puts a short
question fragment and a long statement-style passage in different regions of the
embedding space.

**Under-specification.** *"what's the limit"* — which limit, whose, and when? The
constraints from {{ch:rag-indexing}} are in the user's head, not in the text.

**Compression.** *"how do I fix the thing we discussed"* — a reference to an
earlier conversation. Most of its meaning lives outside the message itself.

Each one is a different problem that needs a different fix. That is why "query
understanding" is a stage with several parts, not a single trick.

### HyDE, and why it is stranger than it sounds

This is the most surprising idea in this part of the book. Instead of searching
with the question, you ask a language model to *write the answer* — and then you
search with **that**. The method is called HyDE, short for *Hypothetical Document
Embeddings*.

```text
query:        "why is my build slow"
hypothetical: "Build times increase substantially when incremental compilation
               is disabled. This commonly occurs when the output directory is
               located on a network mount, causing timestamp comparisons to fail..."
```

Now search with the hypothetical answer. It uses answer-like words, has
answer-like length, and is written in answer-like form. So it lands where real
answers live in the embedding space.

**Here is the part that surprises people: it does not matter whether the
hypothetical is true.** The model may invent a cause that is wrong. But the
hypothetical is never shown to the user and never used as an answer. It is *only
a search key*. A key needs to have the right shape for the lock. It does not need
to be "correct".

{{sec:9-practical-example}} tests exactly this. It generates hypotheticals with
deliberately wrong facts and measures whether retrieval gets worse. **This is the
kind of claim that should be checked rather than repeated**, so the listing checks
it.

### Multi-query and decomposition

These are two related moves with different reasons behind them.

**Multi-query** sends several rewordings (*paraphrases*) of one question and
*fuses* the results — merges them into one ranked list. It is a hedge in case any
one wording misses. It buys recall (finding more of the relevant documents). It
costs $n$ retrievals plus a fusion step. It also inherits {{ch:emb-hybrid}}'s
warning that fusion can *hurt* when the retrievers are complementary.

**Decomposition** splits up a question that no single search can answer. *"Did
revenue grow faster than headcount last year?"* needs two facts that live in
different documents. **No chunk contains the answer**, so retrieval cannot succeed
at any $k$. This is not a recall problem you can tune away. It is a mismatch in
the structure of the problem, and decomposition is the only fix in this chapter.

In plain words: asking the same question four different ways is like asking four
friends who all read the same newspaper. Decomposition is like asking one friend
about revenue and another about staff numbers.

## 5. Formal Explanation

### 5.1 The retrieval key

Retrieval scores $s(\hat{f}(q), \hat{g}(z))$: it embeds the query, embeds the
document, and compares them. Query transformation adds one step before that:

$$ q \xrightarrow{\ T\ } q' \longrightarrow \hat{f}(q') $$ (eq:query-transform)

and the transformation is worth doing when

$$ \E_{z^{*}}\big[s(\hat{f}(T(q)), \hat{g}(z^{*}))\big] \;>\; \E_{z^{*}}\big[s(\hat{f}(q), \hat{g}(z^{*}))\big] $$ (eq:transform-worth-it)

for the relevant document $z^{*}$. **Nothing here requires $T(q)$ to be true, or
even to make sense to a human.** It only has to be *closer to the target region of
the embedding space*. That is the precise version of HyDE's surprise. It also
explains why you cannot judge the technique by reading the hypotheticals. A good
key may look like a bad answer.

### 5.2 Why the asymmetry is not fully trainable away

{{ch:emb-what-they-are}} noted that dual encoders and prefix conventions exist to
deal with the asymmetry. (A *dual encoder* uses one encoder for queries and a
separate one for documents.) So why don't they solve it?

A dual encoder learns $\hat{f}$ for queries and $\hat{g}$ for documents from
example pairs. So it handles the asymmetries **that appear in its training
data**, and no others:

$$ \text{handled} = \big\{(q, z) \text{ patterns in the training pairs}\big\} \;\subsetneq\; \big\{\text{patterns in your traffic}\big\} $$ (eq:asymmetry-coverage)

Public retrievers are trained mostly on question/answer pairs from the web. A
query that is a log line, an error trace, a product code or half a sentence from
a chat thread is outside that training data. The learned asymmetry does not apply
to it. **Query transformation is a fix for distribution shift** — the gap between
the data a model was trained on and the data it meets in use. That is why it helps
most in exactly the areas {{cite:thakur2021beir}} found hard: unusual document
collections with unusual queries.

### 5.3 Multi-query recall

Take $n$ query variants. Each has individual recall $R$, and any two share a
fraction $\omega$ of their results (their *overlap*). Then the fused recall has
this upper limit:

$$ R_n \;\leq\; 1 - (1 - R)^{n_{\text{eff}}}, \qquad n_{\text{eff}} = 1 + (n-1)(1 - \omega) $$ (eq:multi-query-recall)

**The overlap term is why this is usually disappointing.** Paraphrases of one
question retrieve mostly the same documents — $\omega$ near 1 — so
$n_{\text{eff}} \approx 1$ and $n$ retrievals buy almost nothing. Here "effective
n" means how many truly independent searches you really got. Multi-query only pays
off when the variants are *genuinely different* queries. And that is
decomposition, not paraphrase.

This is {{ch:emb-hybrid}}'s complementarity result again: **fusion needs
diversity, and paraphrase is not diversity.**

### 5.4 Decomposition

Suppose a question needs facts $a_1 \dots a_m$ spread across several documents. A
single retrieval succeeds only if some chunk contains all of them:

$$ \Prob[\text{single-query success}] = \Prob\big[\exists z : a_1, \dots, a_m \in z\big] $$ (eq:multi-hop-containment)

This is {{ch:rag-chunking}}'s {{eq:span-containment}}, but across *documents*
instead of inside one. Across documents it is usually **zero**, because the facts
were written separately.

Decomposition retrieves once per sub-question. So it succeeds only if every one of
those separate retrievals succeeds:

$$ \Prob[\text{decomposed success}] = \prod_{i=1}^{m} R_i $$ (eq:decomposition-success)

**That is a product of numbers below one, and it shrinks fast.** Five
sub-questions at 90% each gives 59%. This is {{eq:tool-chain-success}} from
{{ch:llm-function-calling}} in a new setting. It limits how deep decomposition can
usefully go — a limit {{ch:rag-agentic}} runs straight into.

In plain words: if each of five steps works nine times out of ten, the whole chain
works only about six times out of ten. Every extra step is another chance to
fail.

### 5.5 Cost

Every technique in this chapter costs one generation call before retrieval:

$$ L_{\text{total}} = \underbrace{L_{\text{rewrite}}}_{\text{a model call}} + L_{\text{retrieve}} + L_{\text{generate}}, \qquad C_{\text{total}} = n \cdot C_{\text{retrieve}} + C_{\text{rewrite}} + C_{\text{generate}} $$ (eq:query-transform-cost)

$L_{\text{rewrite}}$ — the time to rewrite the query — sits on the *critical path*.
It cannot run at the same time as retrieval, because retrieval needs its output.
**For an interactive system this is often the deciding objection.** That is why a
small, fast model is a much better choice for rewriting than the model doing the
final generation. It is a {{ch:llm-routing}} decision applied to one stage of a
pipeline.

## 6. Mathematical Foundation

### 6.1 Why a hypothetical answer is a better key

Model an embedding as two parts added together: a topic part and a *form* part.
Form covers style of vocabulary, length, and whether the text is a statement or a
question:

$$ \hat{f}(x) \approx \alpha\, u_{\text{topic}}(x) + \beta\, u_{\text{form}}(x) $$ (eq:topic-form-decomposition)

Documents share a form: statements, long, explanatory. A question does not. So

$$ s(q, z^{*}) = \alpha^2 \langle u_{\text{topic}}\rangle + \beta^2 \langle u^{q}_{\text{form}}, u^{z}_{\text{form}}\rangle $$ (eq:asymmetric-score)

The second term is *small or negative* when you compare a question with a
document. It is *large* when you compare a document with a document. A
hypothetical answer has the document form. So it gains back the second term while
keeping the first.

In plain words: two documents "sound alike" even when they are about different
things, the way two newspaper articles sound alike. A question sounds different
from both. HyDE makes your query sound like an article.

**This makes a prediction you can test, and it is the main point of the
listing:** the form term in {{eq:asymmetric-score}} does not depend on the
hypothetical's *content* being correct. Wrong facts change $u_{\text{topic}}$ a
little and leave $u_{\text{form}}$ untouched. So retrieval should barely move.

### 6.2 The composition problem

Techniques can be stacked, and stacking is where systems get slower without
getting better. Combine rewriting, expansion to $n$ variants, and hybrid retrieval
({{ch:emb-hybrid}}), and a single user question becomes

$$ 1 \text{ question} \to 1 \text{ rewrite call} \to n \text{ variants} \to 2n \text{ retrievals} \to \text{fusion} \to \text{rerank} $$ (eq:pipeline-explosion)

For $n = 4$ that is eight retrievals, a fusion and a rerank for every question.
The recall gain is limited by {{eq:multi-query-recall}}'s $n_{\text{eff}}$, which
for paraphrases is close to 1.

**So the stack is often 8× the cost for a few points of recall.** That means eight
times the work for a small gain. The discipline this chapter asks for is to
measure what each stage adds on its own, rather than adopting the whole stack.

### 6.3 Which technique for which failure

Here is the decision procedure, based on what each transformation changes:

| Symptom | Diagnosis | Technique |
|---|---|---|
| retrieval misses on short questions | form mismatch ({{eq:asymmetric-score}}) | HyDE |
| misses on domain jargon | vocabulary gap | expansion, or hybrid ({{ch:emb-hybrid}}) |
| misses on follow-up turns | unresolved reference | conversational resolution |
| answer needs two documents | {{eq:multi-hop-containment}} is zero | decomposition |
| results ignore a stated constraint | not a retrieval problem | filter extraction ({{ch:rag-indexing}}) |
| recall fine, answer poor | not a query problem | {{ch:rag-generation}} |

**The last two rows matter most.** Teams often apply query transformation to
failures it cannot fix. It makes the pipeline slower, and the real bug stays
exactly where it was.

## 7. Internal Mechanics

```mermaid {#fig:query-pipeline caption="Query understanding as several components, not one. The classify step is what keeps eq:pipeline-explosion under control — most queries need none of the expensive branches, and deciding that cheaply is worth more than any single technique."}
flowchart TD
    Q["user message"] --> RES["resolve references<br/>against history"]
    RES --> EX["extract constraints<br/>→ filters (ch:rag-indexing)"]
    EX --> CL{"classify:<br/>what does this need?"}
    CL -->|"simple lookup"| D["retrieve directly"]
    CL -->|"form mismatch"| H["HyDE: generate a<br/>hypothetical answer"]
    CL -->|"multi-hop"| DEC["decompose into<br/>sub-questions"]
    CL -->|"no retrieval needed"| SKIP["answer directly"]
    H --> D
    DEC --> D2["retrieve per sub-question<br/>(eq:decomposition-success)"]
    D --> F["fuse + rerank"]
    D2 --> F
```

### 7.1 Conversational resolution

This is the most valuable component and the least discussed. In a multi-turn
chat, many messages do not make sense on their own:

```text
turn 1: "what's the rate limit on the search API?"
turn 2: "and for the write endpoint?"
```

If you embed turn 2 as it stands, you retrieve documents about write endpoints in
general, and probably nothing about rate limits. **The search key must be the
resolved question** — *"what is the rate limit on the write endpoint of the search
API"*. Getting there needs the history and a rewriting step.

Two rules matter more than the technique itself:

- **Resolve, do not concatenate.** If you just paste the previous turns onto the
  query, you add words from the old topic. That drags retrieval toward the old
  topic. When the user changes subject, this is worse than the unresolved query.
- **Detect topic changes.** A resolved query that pulls in an old topic causes a
  typical and confusing failure: the user changed subject, and the system keeps
  answering the old one.

### 7.2 Extracting constraints is parsing, not retrieval

{{ch:rag-indexing}} established that constraints must be filters. This is the
stage that finds them. *"our returns policy for EU customers last quarter"*
contains a region filter, a date filter and a document-type filter.

**This is a parsing problem with an exact answer**, and you should test it as one.
Measure precision and recall of the extracted filters against a labelled set.
(*Precision*: of the filters you extracted, how many were right. *Recall*: of the
filters that should have been extracted, how many you found.) Do not fold it into
end-to-end retrieval quality, where its errors become invisible.

### 7.3 Classification is what makes the rest affordable

{{eq:pipeline-explosion}} is only bearable if the expensive branches run rarely.
So a cheap classifier that decides *what this query needs* is worth more than any
single technique. It is {{ch:llm-routing}}'s argument applied to a pipeline stage
instead of to models.

The categories worth separating are:

- **needs no retrieval** — greetings, small talk, questions about the conversation
  itself;
- **simple lookup**;
- **needs transformation**;
- **multi-hop**.

The first category alone is often 20–30% of traffic in a chat product. That is
roughly one message in four. Retrieving for those messages wastes time and adds
*distractors* — irrelevant text — to a question the model could answer directly.

## 8. Implementation

```python {tier=A name=hyde-retrieval}
"""Searching with a hypothetical ANSWER instead of the question -- and what the
claim that its factual accuracy is irrelevant actually depends on.

Embeddings carry a topic component, a FACT component (the passage's specific
claims), and a FORM component (register, length, declarative vs interrogative)
-- eq:topic-form-decomposition. Documents share a form; questions do not, so
eq:asymmetric-score's form term works against a raw query.

Four retrieval keys over the same corpus:
  raw question         -- question form, right topic, no facts
  hypothetical, right  -- document form, right topic, right facts
  hypothetical, WRONG  -- document form, right topic, WRONG facts
  the true answer      -- an upper bound, unavailable at query time

HyDE's claim is that the third key works nearly as well as the second. That is
not a free-standing fact: it is a claim about how much of the embedding's mass
sits in the FACT component. So we sweep that weight rather than fixing it, and
report where the claim holds and where it fails.
"""
import numpy as np

rng = np.random.default_rng(41)

N_DOC, N_QUERY, K = 5000, 400, 10
D_TOPIC, D_FACT, D_FORM = 24, 12, 8
W_TOPIC, W_FORM = 1.0, 0.75
FACT_WEIGHTS = [0.10, 0.20, 0.35, 0.55, 0.80]


def unit(x):
    return x / np.linalg.norm(x, axis=-1, keepdims=True)


form_doc = unit(rng.normal(size=D_FORM))            # long, declarative
form_question = unit(rng.normal(size=D_FORM))       # short, interrogative

doc_topic = unit(rng.normal(size=(N_DOC, D_TOPIC)))
doc_fact = unit(rng.normal(size=(N_DOC, D_FACT)))
doc_form = unit(np.tile(form_doc, (N_DOC, 1))
                + rng.normal(scale=0.12, size=(N_DOC, D_FORM)))

# Fixed query draws, shared across every fact weight, so the sweep isolates w.
CASES = []
for _ in range(N_QUERY):
    i = int(rng.integers(0, N_DOC))
    CASES.append((
        i,
        unit(doc_topic[i] + rng.normal(scale=0.30, size=D_TOPIC)),   # query topic
        unit(doc_fact[i] + rng.normal(scale=0.45, size=D_FACT)),     # facts guessed right
        unit(rng.normal(size=D_FACT)),                               # facts wrong
        unit(rng.normal(size=D_FACT)) * 0.15,                        # question: no facts
    ))


def block(topic, fact, form, w_fact):
    return unit(np.concatenate([W_TOPIC * topic, w_fact * fact,
                                W_FORM * form], axis=-1))


print(f"{'fact weight':>12}{'raw question':>15}{'hypo (right)':>15}"
      f"{'hypo (WRONG)':>15}{'wrong vs right':>17}")
print("-" * 74)

for w in FACT_WEIGHTS:
    docs = block(doc_topic, doc_fact, doc_form, w)
    hits = {"raw": 0, "right": 0, "wrong": 0}
    for i, q_topic, f_right, f_wrong, f_none in CASES:
        keys = {
            "raw":   block(q_topic, f_none,  form_question, w),
            "right": block(q_topic, f_right, form_doc,      w),
            "wrong": block(q_topic, f_wrong, form_doc,      w),
        }
        for name, key in keys.items():
            if i in np.argpartition(-(docs @ key), K)[:K]:
                hits[name] += 1
    r_raw, r_right, r_wrong = (hits[k] / N_QUERY for k in ("raw", "right", "wrong"))
    print(f"{w:>12.2f}{r_raw:>15.3f}{r_right:>15.3f}{r_wrong:>15.3f}"
          f"{(r_wrong - r_right) * 100:>+16.1f}pp")

print("""
Read the raw-question column first: it is the worst key at every fact weight, and
it is the one every system uses by default. eq:asymmetric-score says why -- its
form component points somewhere documents do not live, so the form term works
AGAINST it however well the topic matches.

Now read the last column, which is HyDE's actual claim under test. At LOW fact
weight the wrong hypothetical performs close to the right one: retrieval is
carried by topic and form, and the invented facts barely register. At HIGH fact
weight the gap opens and the wrong hypothetical degrades sharply -- at the top of
the sweep it can fall below the raw question, because a confidently wrong fact
vector points AWAY from the target while an absent one merely fails to help.

So "the hypothetical does not need to be correct" is not a free-standing fact
about HyDE. It is a claim about where the embedding puts its mass, and it holds
in the regime where passage embeddings actually sit -- topic and register
dominating, specific claims contributing little. That is the regime described in
ch:emb-what-they-are, and it is why the technique works in practice.

But it also says exactly when to be careful: for a corpus where documents are
distinguished mainly by their SPECIFIC CLAIMS rather than their subject -- a
price list, a specification table, a set of near-identical policy variants -- the
fact component carries the discriminative signal, and a hypothetical with
invented specifics will retrieve confidently and wrongly.

Two practical consequences hold across the whole sweep. You cannot evaluate HyDE
by reading the hypotheticals: at low fact weight a factually wrong key is a good
key, so rejecting the technique because the text is wrong rejects it for the
wrong reason. And the rewriting model does not need to be a strong one -- it
needs to produce document-SHAPED text about the right topic, which is far cheaper
(eq:query-transform-cost).""")
```

```python {tier=A name=decomposition-and-fusion}
"""Multi-query paraphrase against genuine decomposition.

Two ways to turn one question into several retrievals, with very different
justifications:

  paraphrase    -- n rephrasings of the same question, results fused. Hedges
                   against one phrasing missing. eq:multi-query-recall says the
                   gain is governed by how much the variants OVERLAP.
  decomposition -- split a question whose answer lives in several documents.
                   eq:multi-hop-containment says single retrieval cannot succeed
                   at all, so this is structural rather than a recall tweak.

We measure both on multi-hop questions and report the cost alongside.
"""
import numpy as np

rng = np.random.default_rng(13)

N_DOC, N_QUERY, K, DIM = 6000, 600, 10, 48
HOPS = [1, 2, 3, 4]


def unit(x):
    return x / np.linalg.norm(x, axis=-1, keepdims=True)


docs = unit(rng.normal(size=(N_DOC, DIM)))


def retrieve(key, k=K):
    return set(np.argpartition(-(docs @ key), k)[:k].tolist())


def run(n_hops, paraphrases):
    """A question whose answer needs facts from `n_hops` distinct documents."""
    single_ok = para_ok = decomp_ok = 0
    for _ in range(N_QUERY):
        targets = rng.choice(N_DOC, n_hops, replace=False)

        # The single query is a blend of all the sub-topics -- which is what a
        # user's one sentence actually is, and it resembles none of them well.
        blended = unit(docs[targets].mean(axis=0)
                       + rng.normal(scale=0.35, size=DIM))
        got = retrieve(blended)
        single_ok += int(all(t in got for t in targets))

        # Paraphrases: the SAME blended query, perturbed. Fused by union.
        union = set()
        for _ in range(paraphrases):
            v = unit(blended + rng.normal(scale=0.12, size=DIM))
            union |= retrieve(v)
        para_ok += int(all(t in union for t in targets))

        # Decomposition: one query per sub-question, each aimed at its own fact.
        # A sub-question is SPECIFIC, so it retrieves its own target far more
        # reliably than the blended query retrieves any of them.
        union_d = set()
        for t in targets:
            v = unit(docs[t] + rng.normal(scale=0.18, size=DIM))
            union_d |= retrieve(v)
        decomp_ok += int(all(t in union_d for t in targets))

    return single_ok / N_QUERY, para_ok / N_QUERY, decomp_ok / N_QUERY


PARAPHRASES = 4
print(f"all {PARAPHRASES} paraphrases and all sub-questions retrieve k={K}\n")
print(f"{'hops':>6}{'single query':>15}{f'{PARAPHRASES} paraphrases':>17}"
      f"{'decomposed':>13}{'retrievals: 1 /':>18}{PARAPHRASES:>3} /  hops")
print("-" * 76)
for h in HOPS:
    s, p, d = run(h, PARAPHRASES)
    print(f"{h:>6}{s:>15.3f}{p:>17.3f}{d:>13.3f}"
          f"{'':>18}{'':>3}    {h}")

print(f"""
Read the single-query column down the hops. It collapses, and it collapses for
the reason eq:multi-hop-containment gives: the answer is not in any one document,
so there is nothing for a single retrieval to find. This is NOT a recall problem
that a larger k would fix -- the required documents are individually unremarkable
and the blended query resembles none of them.

Now compare the paraphrase column against the single-query column. Four
retrievals, four times the cost, and the gain is small. eq:multi-query-recall
explains it: paraphrases of one question overlap almost completely, so the
effective number of independent queries stays near one. FUSION NEEDS DIVERSITY
AND PARAPHRASE IS NOT DIVERSITY -- which is ch:emb-hybrid's complementarity
result arriving in a new setting.

The decomposed column is the one that works, and note that at h hops it costs h
retrievals -- the SAME order of cost as the paraphrases that bought nothing. The
difference is not how many queries were issued but whether they were asking
DIFFERENT THINGS.

Note also what the decomposed column does NOT show. It declines only slightly
across hops, because each sub-question here retrieves its own target with recall
near 0.99, and 0.99^4 is still 0.96. eq:decomposition-success is a product, so
that gentle slope is an artefact of an unrealistically reliable retriever -- at a
more typical per-hop recall of 0.85, four hops would be 0.52 and eight would be
0.27. The wall is real; this listing simply sits well short of it, and
ch:rag-agentic is where a system runs into it.

So the two techniques are not variants of one idea with different budgets. One
addresses a structural gap and the other hedges a phrasing risk, and reaching for
paraphrase when the question was multi-hop is the most common way this stage is
misapplied.""")
```

## 9. Practical Example

**HyDE.** The raw question is the **worst** key at every setting. It scores around
0.46, while a correct hypothetical reaches 0.58–0.80. {{eq:asymmetric-score}}
explains why. The question's form part points somewhere documents do not live, so
the form term works against it, however well the topic matches. That much is
clear, and it is the case for using the technique.

The interesting result is the *conditional* one. Testing it, rather than just
repeating it, changed what this section says. **"The hypothetical does not need to
be correct" is not a standalone fact about HyDE. It is a claim about where the
embedding puts its weight**, and the sweep shows exactly where it holds:

- At **low fact weight**, a deliberately wrong hypothetical scores 0.562 against
  the correct one's 0.580 — a gap of **1.7 points**. Retrieval is driven by topic
  and form, and the invented details barely register. The claim holds.
- At **high fact weight**, the wrong hypothetical collapses to 0.177 against
  0.792 — a gap of **61.5 points** — and falls *below the raw question*. A
  confidently wrong fact points away from the target, while a missing fact merely
  fails to help.

In plain words: when documents differ mainly by subject, a wrong detail is
harmless noise. When documents differ mainly by their details, a wrong detail
sends you to the wrong place.

Real passage embeddings sit in the first regime. Topic and writing style dominate,
and specific claims add little ({{ch:emb-what-they-are}}). That is why the
technique works in practice.

**But the second regime is a real warning, and it is not in the paper.** Some
collections of documents are told apart mainly by their *specific claims*, not
their subject. Think of a price list, a specification table, or a set of nearly
identical policy versions. There, the fact part carries the signal that separates
documents. A hypothetical with invented details will retrieve confidently — and
wrongly.

Two lessons hold across the whole sweep. First, **you cannot judge HyDE by reading
the hypotheticals.** In the regime where it works, a factually wrong key is a good
key. Rejecting the technique because the text is wrong rejects it for the wrong
reason. Second, **the rewriting model does not need to be good.** It only needs to
write document-shaped text on the right topic, which is far cheaper
({{eq:query-transform-cost}}).

**Decomposition.** The single-query column goes from 0.422 at one hop to **exactly
0.000 at two hops and beyond**. That is a total collapse, exactly as
{{eq:multi-hop-containment}} predicts. **This is not a recall problem that a larger
$k$ would fix.** The answer is in no single document, so there is nothing for one
search to find.

Four paraphrases cost four retrievals and buy **nothing** — 0.003 at two hops.
{{eq:multi-query-recall}} explains it. Paraphrases overlap almost completely, so
$n_{\text{eff}}$ stays near 1. They are even slightly *worse* than the single query
at one hop. Each reworded variant is a slightly worse key than the original, and
combining four worse keys need not beat one good one. **Fusion needs diversity, and
paraphrase is not diversity** — {{ch:emb-hybrid}}'s complementarity result in a new
setting.

Decomposition stays at 0.96–0.99 for every number of hops, and at $h$ hops it
costs $h$ retrievals. **That is about the same cost as the paraphrases that bought
nothing.** The difference is not how many queries were sent. It is whether they
asked *different things*.

> **NOTE:** The decomposed column falls only gently here, because each sub-question
> retrieves with recall near 0.99. {{eq:decomposition-success}} is a product, so
> that gentle slope comes from an unrealistically good retriever. At a more typical
> 0.85 per hop, four hops gives 0.52 and eight gives 0.27 — roughly a coin flip and
> then about one in four. **The wall is real; this listing stays well short of
> it.** {{ch:rag-agentic}} is where a system runs into it.

> **IMPORTANT:** The two techniques are not versions of one idea at different
> budgets. Decomposition fixes a gap in structure. Paraphrase hedges against a bad
> wording. **Using multi-query when the question was multi-hop is the most common
> way this stage is misused.** It gives you a system that is 4× slower — four times
> the waiting — and still cannot answer the question.

## 10. Production Considerations

**Classify before transforming.** {{eq:pipeline-explosion}}: the expensive branches
must run rarely. Spotting the 20–30% of chat traffic that needs no retrieval at all
is usually the single biggest win here.

**Use a small, fast model for rewriting.** It sits on the critical path
({{eq:query-transform-cost}}). And as the HyDE result shows, it does not need to be
good.

**Resolve conversation references; do not paste in the history.** Pasting history
drags retrieval toward old topics.

**Extract filters as a parsing task with its own metric** ({{ch:rag-indexing}}),
not as part of end-to-end retrieval quality.

**Cache heavily.** A rewrite always comes out the same for the same query and
history. And a few queries are asked far more often than the rest. So a cache hit
rate of 30–50% is normal — a third to a half of rewrites come free. That removes
the speed objection for repeated traffic.

**Log the transformed query next to the original.** When retrieval fails, the first
question is which query actually ran. Often it is not the one the user typed.

**Measure what each stage adds, one at a time.** Adopting the whole stack because a
paper reported gains is how you get {{eq:pipeline-explosion}}'s cost without its
benefit.

**Have a fallback to the raw query.** If the rewriter times out or returns
nonsense, searching with the original query is a fine fallback, and far better than
failing.

## 11. Common Mistakes

**Using multi-query for a multi-hop question.** {{eq:multi-query-recall}} against
{{eq:multi-hop-containment}}: this is the chapter's central mistake.

**Judging HyDE by whether the hypothetical is correct.**

**Pasting the conversation history into the search key.**

**Applying transformation to failures it cannot fix** — the last two rows of
{{sec:6-mathematical-foundation}}'s table.

**Using the main generation model to rewrite.** Expensive, slow and unnecessary.

**No limit on decomposition depth.** {{eq:decomposition-success}} is a product of
numbers below one.

**Not caching rewrites.**

**No fallback path.** This turns a rewriter outage into a retrieval outage.

## 12. Failure Modes

**Topic drift on follow-ups.** The resolver pulls in an old topic after the user
changes subject. The system confidently answers the previous question.

**Over-specific hypotheticals.** The generated document invents a narrow scenario,
and retrieval lands in the wrong neighbourhood. The symptom: HyDE helps on average
but hurts badly on one particular slice of queries. Check the tail, not the
average. This is {{sec:9-practical-example}}'s high-fact-weight regime showing up in
a slice of queries rather than a whole collection. Even when facts carry little
weight overall, the queries that depend on one specific number or identifier are
exactly the ones an invented hypothetical will send to the wrong place.

**Decomposing into sub-questions that cannot be answered.** The split follows the
grammar rather than the meaning, and each fragment retrieves nothing.

**Fusion burying the good result.** {{ch:emb-hybrid}}'s warning about RRF
(reciprocal rank fusion, a common way to merge ranked lists) applies to multi-query
fusion in exactly the same way.

**Latency creep.** {{eq:pipeline-explosion}} arrives without anyone measuring it.
The p99 latency — the time within which 99% of requests finish — doubles, for a
recall gain nobody isolated.

**The rewriter inventing a constraint.** The model adds "in 2023" to a query that
had no date, and the filter silently excludes the answer. **This is the most
dangerous failure in the chapter**, because a rewriting mistake becomes an exact
filter.

**Prompt injection through the query.** User text reaches a model that shapes
retrieval, so a user can try to smuggle in instructions. {{part:26}} applies here,
and this is one of the earliest points in the pipeline where it does.

## 13. Alternatives

**Hybrid retrieval** ({{ch:emb-hybrid}}). This fixes the vocabulary-gap failure
directly, with no generation call and no added delay. Try it *before* query
expansion, which is a more expensive way to get a similar effect.

**A better embedding model.** {{eq:asymmetry-coverage}}: a retriever fine-tuned on
your own query/document pairs handles your asymmetries natively. Then you no longer
need HyDE.

**Query logs as training data.** The results users clicked give you real
query/document pairs. That is {{ch:emb-models}}'s domain fine-tuning, using data
you already have.

**Ask the user.** When a query is genuinely vague, a clarifying question is more
accurate than guessing, and often better product design.

**Retrieve more and rerank.** Raising $k$ and adding a *reranker* — a slower, more
accurate model that reorders the top results ({{ch:emb-reranking}}) — improves
recall without a model call before retrieval. It often compares well on speed.

**Do nothing.** If retrieval is already as good as it can get
({{ch:emb-reranking}}'s oracle test), query transformation cannot help. It will
only make the system slower.

## 14. Evaluation

**Retrieval recall with and without each transformation, one at a time.** The whole
point is to know which stage earns its cost.

**Results split by query type.** HyDE helps short questions and can hurt long,
precise ones. An overall average hides both effects.

**Precision and recall of filter extraction**, as its own parsing metric.

**Accuracy of conversational resolution** on multi-turn logs. Include the cases
where the topic changes, because that is where it fails.

**Latency at p95 and p99** (the times within which 95% and 99% of requests
finish), since {{eq:query-transform-cost}} is on the critical path.

**Decomposition quality**: can each sub-question be answered on its own? Splitting
a question into unanswerable fragments is worse than not splitting it.

**Cache hit rate.** This decides whether the latency you measured is the latency
users actually see.

## 15. Advanced Concepts

**Query transformation is test-time compute for retrieval.** *Test-time compute*
means spending more computation when the model is used, to get a better answer.
{{part:16}} makes this trade for reasoning. Here it is applied to the retrieval
stage. Seeing it this way puts the cost question first, and links it to research
that takes the trade-off seriously.

**The rewriter can be trained** ({{cite:ma2023rewrite}}), using the final answer
quality as the reward. That is the principled version of what prompting does by
rule of thumb. It is rare in production, because the reward signal needs an
end-to-end evaluation loop that most teams do not have.

**HyDE reverses the direction of retrieval.** Instead of mapping queries into the
space of documents, it *generates* straight into document space. This framing
suggests other uses. You can generate a hypothetical *table row* for structured
retrieval ({{ch:rag-structured}}), or a hypothetical *code snippet* for code
search. They work for the same reason.

**Decomposition depth is limited by {{eq:decomposition-success}}.** This is the same
wall that {{ch:llm-function-calling}}'s tool chains hit. Any design whose success is
a product of per-step reliabilities can only go a few steps deep in practice. That
is the single most important limit on {{ch:rag-agentic}} and on {{part:17}}.

**The query distribution is shaped by the product.** Users learn what a system
answers well and adjust their questions. So the queries you measure reflect past
behaviour. A transformation that unlocks a new type of query will not show its
value until users discover it. This makes short-term A/B tests (live experiments
comparing two versions) of query understanding consistently too pessimistic.

## 16. Connection to Previous Chapters

{{ch:emb-what-they-are}}'s query/document asymmetry is the problem this chapter
tackles. {{eq:asymmetry-coverage}} explains why the dual-encoder fix is only
partial. {{ch:emb-hybrid}}'s complementarity result comes back as
{{eq:multi-query-recall}}: fusion needs diversity, and paraphrase is not
diversity. {{ch:rag-indexing}}'s constraints are extracted here.
{{ch:llm-function-calling}}'s compounding reliability becomes
{{eq:decomposition-success}}, and it limits how deep decomposition can go.
{{ch:llm-routing}}'s routing argument is what makes {{eq:pipeline-explosion}}
affordable.

## 17. Exercises

1. Derive {{eq:multi-query-recall}} and compute $n_{\text{eff}}$ for $n=5$ at
   $\omega = 0.9$ and $\omega = 0.4$.
2. Using {{eq:decomposition-success}}, find the largest useful number of hops for a
   per-hop recall of 0.85 and a 60% end-to-end target.
3. In `hyde-retrieval`, vary the form weight from 0 to 1.5. Find where the raw
   question stops being the worst key. What does that tell you about
   {{eq:asymmetric-score}}?
4. Corrupt the hypothetical's *topic* instead of its facts. Predict the effect
   before running it, then check, and explain the difference.
5. In `decomposition-and-fusion`, reduce the paraphrase perturbation (how much each
   rewording changes) to near zero. What happens to the paraphrase column, and why
   is that the expected result?
6. Add a strategy that splits into $h$ sub-questions but retrieves only $k/h$ for
   each. Does it beat full decomposition at the same total cost?
7. Design the test set for conversational resolution. What cases must it contain,
   and which one will your system fail?
8. A rewriter adds a date filter the user did not ask for. Write the guard that
   stops it.

## 18. Interview Questions

1. Why is the user's question a bad thing to search with?
2. What is HyDE, and why does it work when the hypothetical is wrong?
3. When does multi-query help, and when is it a waste?
4. Your system fails on "and what about the write endpoint?". Diagnose the
   problem.
5. How would you handle "did revenue grow faster than headcount?"
6. What is the latency cost of query rewriting, and how do you hide it?
7. How deep can you decompose a question?
8. Would you use hybrid retrieval or query expansion for a vocabulary gap?
9. How do you know query transformation is helping?
10. A rewriter invents a constraint. What breaks, and how do you prevent it?

## 19. Research Questions

1. Can the query classifier of {{sec:7-internal-mechanics}} be learned from
   retrieval results instead of written by hand, so the pipeline routes itself?
2. {{eq:asymmetry-coverage}} suggests query transformation can replace fine-tuning
   the retriever. Is there a principled account of when each is cheaper, for a
   fixed budget?
3. HyDE works because form dominates. Is there a *direct* way to move a query into
   document form without generating text? Would it be cheaper?
4. {{eq:decomposition-success}}'s product limit applies to every multi-step design.
   Is there a decomposition strategy that degrades more slowly than a product — for
   instance, one where later steps can repair earlier ones?
5. Rewriters can add constraints the user never stated. Is there a verification
   step for query transformation, like {{ch:rag-generation}}'s citation
   verification?

## 20. Chapter Summary

**A question is a poor search key**, and the reason is built into the problem.
Relevance links a question to an answer, and those look nothing alike. Dual
encoders and prefix conventions only patch the asymmetries found in their
*training* data ({{eq:asymmetry-coverage}}). That is why transformation helps most
in exactly the areas where public retrievers are weakest.

**HyDE's surprise survives testing, with a condition.** Searching with a generated
hypothetical answer beats searching with the question at every setting measured.
Whether the hypothetical needs to be *correct* depends on how much of the
embedding's weight sits in specific claims rather than in topic and style. In the
measurements, a wrong hypothetical costs 1.7 points where facts carry little weight
and 61.5 points where they dominate — falling below the raw question there. Real
passage embeddings sit in the first regime, which is why the technique works. A
collection of price lists or nearly identical policy versions sits in the second,
and that is when not to use it. Two lessons hold throughout: you cannot judge the
technique by reading the hypotheticals, and the rewriting model does not need to be
good.

**Multi-query and decomposition are different things.** Paraphrases overlap, so
{{eq:multi-query-recall}}'s $n_{\text{eff}}$ stays near 1 and $n$ retrievals buy
little. Fusion needs diversity, and paraphrase is not diversity. Decomposition
fixes a gap in *structure*. When the answer lives in several documents,
{{eq:multi-hop-containment}} is zero and no $k$ can succeed. In the measurements,
single-query success collapses as the number of hops grows, while decomposition
holds up — at about the same cost as the paraphrases that bought nothing.

**And decomposition has a depth limit.** {{eq:decomposition-success}} is a product
of per-step recalls, so five hops at 90% each gives 59%. It is the same wall tool
chains hit, and the main limit on everything in {{ch:rag-agentic}}.

The discipline this chapter asks for: **classify first**
({{eq:pipeline-explosion}}), measure what each stage adds, and resist adopting a
stack of techniques whose combined cost is certain and whose combined benefit is
not.

## 21. Further Reading

{{cite:gao2023hyde}} for HyDE. It is short, and its Section 3 makes the
"key, not an answer" argument that this chapter tests.
{{cite:ma2023rewrite}} for a *trained* rewriter and the reward signal that makes it
principled.
{{cite:cormack2009rrf}} for the fusion step that multi-query depends on, and for why
it is more fragile than it looks.
{{cite:karpukhin2020dpr}} and {{cite:wang2022e5}} for handling the asymmetry inside
the retriever. That is the alternative to fixing it at query time.
{{cite:gao2023ragsurvey}} for the standard map of these techniques. It covers
thoroughly what exists, and says little about when each is worth its cost.
