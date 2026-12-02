---
id: emb-hybrid
number: 104
part: XI
tier: full
status: draft
requires: [emb-what-they-are, emb-similarity, emb-models, emb-vector-db,
           nlp-preprocessing, ml-metrics]
provides: [sparse-retrieval, inverted-index, bm25, term-saturation,
           length-normalisation, hybrid-search, reciprocal-rank-fusion,
           score-fusion, learned-sparse-retrieval, retriever-complementarity]
citations: [robertson2009bm25, cormack2009rrf, formal2021splade, thakur2021beir,
            karpukhin2020dpr, izacard2022contriever, wang2022e5, sennrich2016]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Derive BM25's *saturation* and *length-normalisation* terms instead of just
  quoting them. Say what $k_1$ and $b$ control.
- Explain why BM25, a classic word-matching method, is still the baseline that
  dense retrieval must beat, and where it still wins.
- Implement *reciprocal rank fusion* (a way to merge two ranked lists). More
  importantly, state the condition under which it *hurts*.
- Decide whether your workload needs hybrid search at all.
- Place *learned sparse retrieval* as a third option that may make the whole
  question go away.

## 2. Why This Matters

{{part:8}} through {{ch:emb-ann}} built a *dense retrieval* stack: search by
comparing embedding vectors. This chapter is where the book admits something. The
older method that dense retrieval replaced still wins a good share of the time.

{{cite:thakur2021beir}} is the evidence. Dense retrievers trained on MS MARCO (a
large dataset of web search questions) often *lose* to BM25 on collections from
other domains. {{cite:izacard2022contriever}}
beat BM25 on 11 of 15 BEIR datasets without labelled training data. And
{{cite:wang2022e5}} claims the first zero-shot model (one used with no task-specific
training) to beat it without labels. Both papers present their result as a win
*against BM25*. That tells you what the real baseline is.

So here is the honest state of play, and the sentence this chapter exists to
justify: **dense retrieval wins on paraphrase and in-domain; BM25 wins on rare terms,
exact identifiers, and unfamiliar domains; neither dominates.** A *paraphrase* is
the same meaning in different words. *In-domain* means the kind of text the model
was trained on. Hybrid search, which uses both methods, follows from that. So does
its main failure. If one retriever is strong on a query and has already answered
it, fusing in a weak retriever makes the answer worse.
{{sec:9-practical-example}} measures exactly how much.

{{maturity:ESTABLISHED}} BM25 is forty years old and nobody has displaced it.
{{maturity:EMERGING}}
Learned sparse retrieval is a genuinely active topic. It may remove the need for
fusion by getting both behaviours from one index. The evidence is promising, but
not settled.

## 3. Prerequisites

You will use ideas from these chapters:
{{ch:nlp-preprocessing}} for tokenisation (splitting text into tokens), which is
where sparse retrieval's behaviour is really decided; {{ch:emb-what-they-are}} and
{{ch:emb-similarity}} for the dense side; {{ch:emb-models}} for what dense
retrievers are trained on; {{ch:emb-vector-db}} for indexes;
{{ch:ml-metrics}} for recall and ranking metrics.

## 4. Intuitive Explanation

### What a dense embedding structurally cannot do

{{ch:emb-what-they-are}} defined an embedding as a *lossy compression*: a summary
that throws information away, chosen so that a dot product approximates relevance.
The key word is **lossy**.

A 768-dimensional vector holds roughly 768 floats (decimal numbers) of information
about a document. Now think of a product code, a customer ID, a git SHA, a law's
section number, or a rare surname. Each is a token that appears in just a handful
of documents and identifies them exactly. There are millions of such tokens, and
only 768 numbers. **The
compression cannot preserve them, and no amount of training changes the
arithmetic.** In plain words: you cannot fit a phone book into a postcard, however
cleverly you write.

This is not a flaw in training. It is a *capacity bound*: a hard limit on how much
fits. That is why the case for keeping a *lexical* (word-matching) index is about
structure, not nostalgia. An *inverted index* stores an explicit *posting list* for
each term: the list of documents that contain it. A term that appears in three
documents costs three entries. It finds those three exactly, forever, at any corpus
size.

Turn it around and the other side is just as clear. A lexical index cannot match
*"how do I stop my car making that noise"* to a document about brake pad wear,
because they share no words. The dense retriever handles that easily.

**The two methods fail on different, non-overlapping sets of queries.** That is the
whole argument for hybrid search. As {{sec:9-practical-example}} shows, it is also
the reason fusion is more delicate than it looks.

### Why BM25 has the shape it has

There are three intuitions. Each one matches a term in {{eq:bm25}}.

**Rare terms matter more.** A document containing "sennrich" tells you far more
than one containing "the". This is called *inverse document frequency* (IDF): the
fewer documents a word appears in, the more it counts.

**The tenth occurrence tells you less than the second.** A document that mentions
"kubernetes" ten times is about kubernetes. One that mentions it a hundred times is
not ten times more about it. So the effect of term frequency must *saturate*: level
off.

**Long documents win by accident.** A document twice as long contains twice as
many of everything. So it scores higher without being more relevant. Length must
be *normalised* (corrected for), but only partly, because a longer document really
can be more thorough.

BM25 is those three intuitions, plus two parameters that control how strongly the
second and third are applied. It is not a pile of tricks. It is the closed-form
answer of a probability model ({{cite:robertson2009bm25}}), and the parameters are
where that model's assumptions show.

## 5. Formal Explanation

### 5.1 BM25

Take a query $q$ made of terms $t$, a document $d$, and a corpus of $N$ documents:

$$ \text{BM25}(q,d) = \sum_{t \in q} \text{IDF}(t) \cdot \frac{f(t,d)\,(k_1+1)}{f(t,d) + k_1\big(1 - b + b\,\frac{|d|}{\text{avgdl}}\big)} $$ (eq:bm25)

Here $f(t,d)$ is how often the term appears in $d$, $|d|$ is the document's length,
and $\text{avgdl}$ is the average document length. Also,

$$ \text{IDF}(t) = \log\left(1 + \frac{N - n_t + 0.5}{n_t + 0.5}\right) $$ (eq:bm25-idf)

where $n_t$ is the number of documents that contain $t$. The $+0.5$ terms are
*smoothing*. They stop a term that appears in every document from getting a
negative or infinite weight.

### 5.2 Saturation, derived

Set $b = 0$ to look at the frequency term on its own:

$$ \text{sat}(f) = \frac{f(k_1+1)}{f + k_1} $$ (eq:bm25-saturation)

Three properties make this the right function. Each is worth checking:

$$ \text{sat}(0) = 0, \qquad \text{sat}(1) = 1, \qquad \lim_{f \to \infty} \text{sat}(f) = k_1 + 1 $$ (eq:saturation-limits)

So it is zero when the term is absent. It is exactly 1 for a single occurrence,
which is the fixed reference point. And it is **bounded above by $k_1 + 1$ however
many times the term appears**. That bound is the whole point. No term can take over
a multi-word query just by being repeated. That is what makes BM25 resistant to
*keyword stuffing* (spammers repeating a word many times), without any special rule.

$k_1$ controls how fast it saturates. As $k_1 \to 0$, {{eq:bm25-saturation}}
approaches a step function: present or absent, with the count ignored. As
$k_1 \to \infty$ it approaches the raw count $f$, with no ceiling. The usual
$k_1 \in [1.2, 2.0]$ sits closer to the step function than to raw counts. That
reflects an experimental finding: whether a word appears matters far more than how
often.

### 5.3 Length normalisation, derived

The part of the denominator $\big(1 - b + b\,|d|/\text{avgdl}\big)$ slides between
two extremes:

$$ b = 0: \text{ no normalisation}, \qquad b = 1: \text{ full normalisation} $$ (eq:length-norm-endpoints)

The useful part is why neither extreme is right. With $b=0$, long
documents win just by containing more of everything. With $b=1$, length is divided
out completely. That assumes a document is long *only* because it is wordy. It
punishes a genuinely thorough document just as hard as a padded one.

The truth is in between, hence $b \approx 0.75$: **most of the length advantage
is fake, but not all of it.** That one sentence is what the parameter
stores. It is also why $b$ is the parameter worth tuning for each corpus. A corpus
of product descriptions that are all the same length needs a different value from
a corpus that mixes short abstracts and full papers.

### 5.4 Reciprocal rank fusion

You have two retrievers, two ranked lists, and scores that cannot be compared. A
BM25 score has no fixed range, while a cosine lives in $[-1,1]$. And
{{ch:emb-similarity}} showed that neither is *calibrated* (neither score means a
fixed chance of relevance). The answer from {{cite:cormack2009rrf}} is to throw away
the scores entirely and merge the **ranks**:

$$ \text{RRF}(d) = \sum_{r \in \mathcal{R}} \frac{1}{k + \text{rank}_r(d)} $$ (eq:rrf)

The value $k = 60$ comes from the original paper. Because it uses only ranks, it
needs no calibration, no score normalisation and no tuning for each corpus. That is
why it became the default in every vector database that offers hybrid search.

> **RESEARCH NOTE:** $k = 60$ is the value from one 2009 experiment on TREC data,
> and almost nobody re-tunes it. Its effect is not arbitrary, though. $k$ sets how
> sharply a lower rank position is discounted. A small $k$ makes fusion behave
> like "whichever retriever ranked it first wins". A large $k$ flattens toward
> equal weight across the whole list. If your two retrievers differ a lot in
> quality, $k$ is the knob that should be moved, and it is not.

### 5.5 When fusion helps, and when it hurts

{{eq:rrf}} has a property that is rarely mentioned: **a document ranked
moderately by both retrievers can outrank a document ranked first by one.**
Here are concrete numbers. With $k=60$, a document at rank 1 in one list and missing
from the other scores $1/61 = 0.0164$. A document at rank 40 in both lists scores
$2/101 = 0.0198$, and wins.

That is a *feature* when the two retrievers partly agree, because agreement is
evidence. It is a **defect** when they complement each other (each finds what the
other misses). Then "ranked first by one and missing from the other" is exactly what
a correct answer looks like.

$$ \text{fusion helps} \iff \text{retrievers agree often enough that agreement carries information} $$ (eq:fusion-condition)

{{sec:9-practical-example}} measures both situations and finds a large effect in
each direction. **This is the chapter's most useful result, and it contradicts how
hybrid search is usually sold.**

## 6. Mathematical Foundation

### 6.1 Where BM25 comes from

{{eq:bm25}} is not glued together from intuitions. It is the workable form of the
*probabilistic relevance framework*. That framework ranks documents by the odds
that they are relevant:

$$ \text{score}(d) = \log \frac{\Prob(R = 1 \given d, q)}{\Prob(R = 0 \given d, q)} $$ (eq:prf-odds)

Assume that terms are independent of each other once you know whether the document
is relevant. Then this splits into a sum of log-odds, one per term. For simple
present/absent terms, that sum is {{eq:bm25-idf}}. The remaining problem is that
"present or absent" is a poor summary of a term's evidence. Modelling
$f(t,d)$ properly needs a probability distribution over counts. The **eliteness**
model adds a hidden yes/no variable: is the document really *about* this term? The
count $f$ is then drawn from a mixture of two distributions. Averaging the hidden
variable away gives exactly the shape of {{eq:bm25-saturation}}.

Knowing this is valuable because it tells you where BM25 will fail: **the term
independence assumption.** BM25 cannot know that "new" and "york" together mean
something neither means alone. Every extension (BM25F, phrase queries, n-gram
indexing) attacks that one assumption.

### 6.2 What an inverted index costs

$$ \text{posting entries} = \sum_{t} n_t = \sum_{d} |\{\text{unique terms in } d\}| \approx N \cdot \bar{u} $$ (eq:inverted-index-size)

The size grows with the corpus size times the number of distinct terms per
document. Each entry holds a document id and a frequency, typically 4–8 bytes after
compression. For $N = 10^7$ with
$\bar{u} = 200$: about 2 billion entries, or 8–16 GB.

Compare that with {{ch:emb-vector-db}}'s dense index at the same $N$: 30.7 GB for
768-dimensional float32 vectors. **The lexical index is roughly half the size and
needs no GPU to build.** A query's cost depends on the posting lists of its terms,
so a rare term is almost free. Dense retrieval is the opposite: every query costs
the same, however selective it is.

### 6.3 Complementarity, measured

Whether hybrid search is worth it depends on your workload, and you can put a number
on it. For a query set $Q$ and the top-$k$ results of the two retrievers,
$A_k(q)$ and $B_k(q)$:

$$ \text{overlap} = \frac{1}{|Q|}\sum_{q} \frac{|A_k(q) \cap B_k(q)|}{k} $$ (eq:retriever-overlap)

In plain words: on average, what share of the top results do the two retrievers have
in common? Near 1, the retrievers are redundant, and fusion adds cost without adding
information. Near 0, they complement each other. Then, by {{eq:fusion-condition}},
RRF is the *wrong* way to combine them, because it will bury each retriever's
confident answers.

$$ \text{overlap} \approx 0.3\!-\!0.6 \;\Rightarrow\; \text{fuse}; \qquad \text{overlap} \approx 0 \;\Rightarrow\; \text{route or concatenate} $$ (eq:fusion-decision)

**Measure this before you build hybrid search.** It takes one pass over a few
hundred queries, and it decides the design.

## 7. Internal Mechanics

```mermaid {#fig:hybrid-architecture caption="Hybrid retrieval. The two paths share nothing but the query text and the fusion step, which is what makes them independently tunable — and what makes the fusion step the only place their incomparable scores can be reconciled."}
flowchart LR
    Q["query text"] --> T["tokenise<br/>(ch:nlp-preprocessing)"]
    Q --> E["encode<br/>(ch:emb-models)"]
    T --> I[("inverted index")]
    E --> V[("vector index")]
    I -->|"top-100 by BM25"| F["fuse: RRF (eq:rrf)<br/>or interleave, or route"]
    V -->|"top-100 by cosine"| F
    F -->|"top-k"| R["rerank<br/>(ch:emb-reranking)"]
```

### 7.1 Tokenisation is where sparse retrieval is decided

How an inverted index behaves depends on its *analyser* (the step that turns text
into index terms), not on its scoring formula. This is where most sparse-retrieval
failures live.

- **Stemming** cuts words to a common root, so "running" and "run" merge. That helps
  recall. It hurts when "SAP" is stemmed into something meaningless.
- **Stopword removal** (dropping very common words) was essential when indexes were
  small. Now it mostly does harm. It destroys "to be or not to be", and BM25's IDF
  already turns down common words automatically.
- **Case folding** (making everything lower case) helps, except for acronyms.
- **Splitting identifiers into sub-tokens.** Splitting `ERR_TIMEOUT_5031` into three
  tokens turns one exact identifier into three common words. That destroys exactly
  the ability you kept the lexical index for.

> **PRODUCTION TIP:** If you keep a lexical index for identifiers, check that the
> analyser preserves them. Index a document containing a known product code, and
> search for it. This ten-second test catches the most common way the lexical half
> of a hybrid system becomes useless.

### 7.2 Combiners other than RRF

{{eq:rrf}} is the default, not the only option. And
{{eq:fusion-condition}} implies that the others are sometimes better:

| Method | Needs | Best when |
|---|---|---|
| RRF | nothing | overlap moderate; the safe default |
| weighted score fusion | per-corpus score normalisation | one retriever is reliably better |
| interleaving | nothing | retrievers complementary; preserves each one's confident answers |
| routing by query class | a classifier | query types are distinguishable and disjoint |
| concatenate then rerank | a reranker | you have one anyway — often the best answer |

**Interleaving deserves more use than it gets.** You take results from each list in
turn. This keeps each retriever's top result exactly, which is precisely what RRF
destroys when the retrievers complement each other. It is one line of code and has
no parameters.

**And "concatenate then rerank" is often the right answer.** A
cross-encoder ({{ch:emb-reranking}}) scores the combined set directly and needs no
fusion rule at all. If the pipeline already has a reranker, fusion is solving a
problem that the reranker will solve better.

### 7.3 Learned sparse retrieval

{{cite:formal2021splade}} uses a transformer to produce a *sparse* vector over the
vocabulary: a weight for each word, with most weights zero. It adds explicit
pressure to stay sparse, and it does *term expansion*. So a document about brake pads
gets a nonzero weight on "noise" without containing the word.

It is served by an inverted index. So it keeps exact matching and all the mature
tooling, while learning the meaning-based expansion that dense retrieval provides.
**If it works, hybrid search becomes unnecessary**, because one index does both jobs.

The catch is cost. SPLADE's expansion makes documents much denser than natural
language: hundreds of active terms per document, rather than the long tail of
natural word use. So posting lists grow, and query latency grows with them. The
trade-off is real, and the question is open.

## 8. Implementation

The first listing shows where each retriever wins and what fusion does about it.
The second shows what the two BM25 parameters actually do.

```python {tier=A name=lexical-vs-dense}
"""Where each retriever wins, and what fusion does about it.

A synthetic corpus with three retrievable signals:
  * topic vocabulary  -- semantic content a dense encoder can represent
  * an identifier     -- one token unique to each document, which a fixed-width
                         embedding structurally cannot preserve
  * a category token  -- shared by about twenty documents, so it NARROWS but does
                         not identify

Three query types exercise them separately, and the point of the experiment is
that the right combiner depends on which type you actually get.
"""
from collections import Counter
import numpy as np

rng = np.random.default_rng(5)

N_DOC, N_TOPIC, VOCAB, DOC_LEN = 4000, 40, 3000, 60
K1, B, RRF_K, DEPTH, K = 1.2, 0.75, 60, 100, 10
N_QUERY = 150

# Topic-conditional word distributions: sparse and overlapping.
topic_w = np.zeros((N_TOPIC, VOCAB))
for t in range(N_TOPIC):
    idx = rng.choice(VOCAB, 120, replace=False)
    topic_w[t, idx] = rng.random(120) ** 2
topic_w /= topic_w.sum(axis=1, keepdims=True)

mixture = rng.dirichlet(np.ones(N_TOPIC) * 0.3, size=N_DOC)
identifier = VOCAB + np.arange(N_DOC)              # unique per document
N_CAT = N_DOC // 20
category = VOCAB + N_DOC + rng.integers(0, N_CAT, size=N_DOC)

docs = []
for i in range(N_DOC):
    p = mixture[i] @ topic_w
    toks = rng.choice(VOCAB, DOC_LEN, p=p).tolist()
    toks += [int(identifier[i]), int(category[i])]
    docs.append(toks)

# ---- BM25 (eq:bm25) --------------------------------------------------------
tf = [Counter(d) for d in docs]
doc_len = np.array([len(d) for d in docs], dtype=float)
avgdl = doc_len.mean()
df = Counter()
for c in tf:
    for w in c:
        df[w] += 1
idf = {w: np.log(1 + (N_DOC - n + 0.5) / (n + 0.5)) for w, n in df.items()}


def bm25(q_tokens):
    scores = np.zeros(N_DOC)
    for w in q_tokens:
        if w not in idf:
            continue
        weight = idf[w]
        for i, counts in enumerate(tf):
            f = counts.get(w, 0)
            if f:
                scores[i] += weight * f * (K1 + 1) / (
                    f + K1 * (1 - B + B * doc_len[i] / avgdl))
    return scores


# ---- Dense: document = its topic mixture; query = topic posterior of its ----
# tokens. Tokens outside the topic vocabulary contribute NOTHING, which is the
# capacity bound of section 4 made literal.
E = mixture + rng.normal(scale=0.005, size=mixture.shape)
E /= np.linalg.norm(E, axis=1, keepdims=True)


def dense(q_tokens):
    q = np.full(N_TOPIC, 1e-6)
    for w in q_tokens:
        if w < VOCAB:
            q += topic_w[:, w]
    return E @ (q / np.linalg.norm(q))


def rrf(*ranked):
    """Fuse the top-DEPTH of each list (eq:rrf). A document outside a
    retriever's top-DEPTH receives nothing from it -- as deployed."""
    s = np.zeros(N_DOC)
    for scores in ranked:
        for rank, d in enumerate(np.argsort(-scores)[:DEPTH]):
            s[d] += 1.0 / (RRF_K + rank + 1)
    return s


def interleave(*ranked):
    """Take alternate results from each list, preserving each one's top hit."""
    lists = [np.argsort(-s)[:DEPTH] for s in ranked]
    out, seen = [], set()
    for pos in range(DEPTH):
        for lst in lists:
            d = int(lst[pos])
            if d not in seen:
                seen.add(d)
                out.append(d)
    return out


def make_query(i, kind):
    p = mixture[i] @ topic_w
    if kind == "semantic":                       # different words, same topic
        return rng.choice(VOCAB, 20, p=p).tolist()
    if kind == "identifier":                     # contains the exact token
        return rng.choice(VOCAB, 3, p=p).tolist() + [int(identifier[i])]
    return rng.choice(VOCAB, 10, p=p).tolist() + [int(category[i])]  # partial


def evaluate(kind):
    hits = {"bm25": [], "dense": [], "rrf": [], "interleave": []}
    overlaps = []
    for _ in range(N_QUERY):
        i = int(rng.integers(0, N_DOC))
        q = make_query(i, kind)
        sb, sd = bm25(q), dense(q)

        top_b = set(np.argsort(-sb)[:K].tolist())
        top_d = set(np.argsort(-sd)[:K].tolist())
        overlaps.append(len(top_b & top_d) / K)

        hits["bm25"].append(float(i in top_b))
        hits["dense"].append(float(i in top_d))
        hits["rrf"].append(float(i in set(np.argsort(-rrf(sb, sd))[:K].tolist())))
        hits["interleave"].append(float(i in set(interleave(sb, sd)[:K])))
    out = {k: float(np.mean(v)) for k, v in hits.items()}
    # An oracle router: send each query type to whichever retriever is better on
    # it. This is the ceiling a perfect query classifier would reach.
    out["oracle"] = max(out["bm25"], out["dense"])
    return out, float(np.mean(overlaps))


results, overlaps = {}, {}
print(f"{'query type':<13}{'BM25':>8}{'dense':>8}{'RRF':>8}{'interleave':>12}"
      f"{'oracle route':>14}{'overlap':>10}")
print("-" * 73)
for kind in ["semantic", "identifier", "partial"]:
    results[kind], overlaps[kind] = evaluate(kind)
    r = results[kind]
    print(f"{kind:<13}{r['bm25']:>8.3f}{r['dense']:>8.3f}{r['rrf']:>8.3f}"
          f"{r['interleave']:>12.3f}{r['oracle']:>14.3f}{overlaps[kind]:>10.3f}")

mixed = {k: float(np.mean([results[c][k] for c in results])) for k in results["semantic"]}
print(f"{'MIXED':<13}{mixed['bm25']:>8.3f}{mixed['dense']:>8.3f}{mixed['rrf']:>8.3f}"
      f"{mixed['interleave']:>12.3f}{mixed['oracle']:>14.3f}"
      f"{np.mean(list(overlaps.values())):>10.3f}")

print(f"""
Read the three query-type rows first. They are the whole argument for keeping a
lexical index: on IDENTIFIER queries BM25 scores {results['identifier']['bm25']:.3f}
and the dense retriever {results['identifier']['dense']:.3f}, and no amount of
training fixes that -- a unique token cannot survive compression into a
fixed-width vector. On SEMANTIC queries the positions reverse just as sharply.

Now read the RRF column against the best single retriever in each row, because
this is where the usual story about hybrid search breaks. On the two rows where
one retriever DOMINATES, fusion is much worse than simply using it. That is
eq:fusion-condition: with k=60, a document at rank 40 in both lists scores
2/101 = 0.0198 and outranks a document at rank 1 in one list and absent from the
other at 1/61 = 0.0164. When the retrievers are complementary, "first in one and
absent from the other" is exactly what a CORRECT answer looks like -- and RRF
buries it.

On the PARTIAL row, where both retrievers have real but incomplete signal, RRF
beats both. That is the case fusion was designed for and it works.

The MIXED row is the honest justification for hybrid search, and note what it
actually says: RRF beats either single retriever ACROSS THE WORKLOAD while losing
to the better one on most individual query types. Fusion is insurance against
query heterogeneity, not a way to make any given query better.

Now the OVERLAP column, which predicted all of this in advance. It sits near
{np.mean(list(overlaps.values())):.2f} -- the two retrievers almost never return
the same documents -- and eq:fusion-decision says that at that value RRF is the
wrong combiner. Compare INTERLEAVE, which is one line of code with no parameters
and simply takes alternate results, preserving each retriever's top hit by
construction. It beats RRF on three of the four rows, including the mixed
workload, and it is the better default whenever overlap is low.

ORACLE ROUTE is the ceiling: send each query type to whichever retriever is
better on it. It beats every combiner, and the gap between it and interleaving is
what a query classifier would actually be worth. That is the same argument as
ch:llm-routing -- when a cheap signal predicts which system should answer,
routing beats blending -- arriving here in a new setting.""")
```

```python {tier=A name=bm25-parameters}
"""What k1 and b actually do, and why neither endpoint is right.

Saturation (eq:bm25-saturation) and length normalisation are usually quoted.
Here they are plotted as functions and then tested on a corpus with a planted
pathology: one document that repeats a query term many times without being about
it, and one that is genuinely relevant but long.
"""
import numpy as np

K1_VALUES = [0.0001, 0.5, 1.2, 2.0, 8.0]
B_VALUES = [0.0, 0.25, 0.75, 1.0]


def saturation(f, k1):
    return f * (k1 + 1) / (f + k1)


print("Term-frequency saturation: sat(f) = f(k1+1)/(f+k1)   (eq:bm25-saturation)")
print(f"{'k1':>10}" + "".join(f"{'f=' + str(f):>9}" for f in [1, 2, 5, 20, 100])
      + f"{'limit':>9}")
print("-" * 64)
for k1 in K1_VALUES:
    row = "".join(f"{saturation(f, k1):>9.3f}" for f in [1, 2, 5, 20, 100])
    print(f"{k1:>10.4f}{row}{k1 + 1:>9.3f}")

print("""
Every row equals exactly 1.000 at f=1 -- that is the calibration point of
eq:saturation-limits -- and every row is bounded by k1+1 no matter how large f
gets. The bound is what makes BM25 immune to keyword stuffing with no special
handling: repeating a term a hundred times cannot buy more than k1+1.

Read the extremes. At k1 -> 0 the function is a step: present or absent, count
ignored. At k1 = 8 it is still climbing at f=100. The conventional 1.2 sits far
closer to the step than to raw counts, which IS the empirical finding -- whether
a term occurs matters enormously and how often matters remarkably little.
""")

# ---- The pathology, on a small corpus ------------------------------------
CORPUS = {
    "rel-short":  {"kubernetes": 3, "scheduler": 2, "pod": 2},
    "rel-long":   {"kubernetes": 6, "scheduler": 4, "pod": 5, "filler": 85},
    "stuffed":    {"kubernetes": 40, "buy": 30, "cheap": 30},
    "off-topic":  {"database": 4, "index": 3},
}
QUERY = ["kubernetes", "scheduler"]
N_D = len(CORPUS)
lengths = {d: sum(c.values()) for d, c in CORPUS.items()}
avgdl = float(np.mean(list(lengths.values())))
idf = {}
for term in QUERY:
    n_t = sum(1 for c in CORPUS.values() if term in c)
    idf[term] = np.log(1 + (N_D - n_t + 0.5) / (n_t + 0.5))


def score(doc, k1, b):
    c = CORPUS[doc]
    total = 0.0
    for term in QUERY:
        f = c.get(term, 0)
        if f:
            total += idf[term] * f * (k1 + 1) / (
                f + k1 * (1 - b + b * lengths[doc] / avgdl))
    return total


print(f"query: {QUERY}   lengths: "
      + ", ".join(f"{d}={lengths[d]}" for d in CORPUS))
print(f"\n{'setting':<32}" + "".join(f"{d:>11}" for d in CORPUS) + "   winner")
print("-" * 80)
table = {}
for label, k1, b in [("k1->0    (presence only)", 0.0001, 0.75),
                     ("k1=1.2,  b=0    (no len norm)", 1.2, 0.0),
                     ("k1=1.2,  b=0.75 (standard)", 1.2, 0.75),
                     ("k1=1.2,  b=1    (full len norm)", 1.2, 1.0),
                     ("k1=8,    b=0.75 (weak satur.)", 8.0, 0.75)]:
    s = {d: score(d, k1, b) for d in CORPUS}
    table[label] = s
    print(f"{label:<32}" + "".join(f"{s[d]:>11.3f}" for d in CORPUS)
          + f"   {max(s, key=s.get)}")

std = table["k1=1.2,  b=0.75 (standard)"]
weak = table["k1=8,    b=0.75 (weak satur.)"]
no_norm = table["k1=1.2,  b=0    (no len norm)"]
full_norm = table["k1=1.2,  b=1    (full len norm)"]

print(f"""
Follow the STUFFED column. That document contains "kubernetes" forty times and is
about nothing. Under standard saturation it scores {std['stuffed']:.3f}, well
below both genuinely relevant documents. Weaken the saturation to k1=8 and it
jumps to {weak['stuffed']:.3f} -- a factor of
{weak['stuffed'] / std['stuffed']:.1f} -- close enough to the relevant long
document's {weak['rel-long']:.3f} to start displacing real results. The cap at
k1+1 in eq:saturation-limits is doing the anti-spam work, and it needs no rule
about repetition to do it.

Now the two length settings, on the two documents that are BOTH genuinely
relevant. With b=0 the long document wins ({no_norm['rel-long']:.3f} against
{no_norm['rel-short']:.3f}) purely by containing more of everything -- the
spurious advantage of section 5.3. Turn normalisation on and the ordering flips:
at the standard b=0.75 the short document leads {std['rel-short']:.3f} to
{std['rel-long']:.3f}, and at b=1 the gap widens further to
{full_norm['rel-short']:.3f} against {full_norm['rel-long']:.3f}.

That widening is the argument against b=1. Full normalisation divides length out
entirely, which assumes a document is long ONLY because it is padded -- so it
penalises a thorough document exactly as hard as a stuffed one. The conventional
0.75 is the claim that most of a long document's advantage is spurious but not
all of it, and b is the parameter genuinely worth tuning per corpus: uniform
product descriptions and mixed abstracts want different answers.""")
```

## 9. Practical Example

The first listing's table is the chapter in miniature. It says three things.

**The capacity bound is real.** On identifier queries, BM25 finds the target
essentially always, and the dense retriever essentially never. This is not a
training problem. A token found in only one document cannot survive compression into
a fixed-size vector, and the arithmetic in {{sec:4-intuitive-explanation}} says so.
On meaning-based (semantic) queries, the positions reverse just as sharply. **The two
methods fail on different sets of queries**, which is the argument for keeping both.

**RRF hurts badly when one retriever is much better.** On semantic queries it scores
0.307 against the dense retriever's 0.820. On identifier queries it scores 0.693
against BM25's 1.000. The cause is {{eq:rrf}} itself. With $k=60$, a document at rank
40 in both lists scores $2/101 = 0.0198$. That beats a document at rank 1 in a single
list, at $1/61 = 0.0164$. So fusion consistently buries exactly the confident answers
that complementary retrievers produce. This is the opposite of how hybrid search is
usually described, and it follows directly from the formula.

RRF does win where it was designed to. On *partial-signal* queries, where both
retrievers have real but incomplete information, it scores 0.527 against 0.253
and 0.400.

**Interleaving beats RRF almost everywhere, and this was the surprise.** With no
parameters and one line of code, interleaving scores 0.707 and 0.967 on the two
single-signal query types, against RRF's 0.307 and 0.693. On the mixed workload it
scores 0.691 against 0.509. By design it keeps each retriever's top hit, which is
exactly what {{eq:rrf}} gives up.

**And the overlap statistic predicted this in advance.** {{eq:retriever-overlap}}
comes out at about 0.04 for every query type. In plain words: the two retrievers
almost never return the same documents. {{eq:fusion-decision}} says that at that
value, RRF is the wrong combiner. It is, by a large margin. The check costs one
pass over a few hundred queries. It would have picked correctly here without running
the comparison at all.

**Oracle routing is the ceiling.** An *oracle* here means a router that always knows
which retriever is better for each query type. Sending each type to its better
retriever reaches 0.740 on the mixed workload, against RRF's 0.509. Interleaving, at
0.691, closes most of that gap with no classifier at all. The oracle gap measures
what classifying queries is worth. It is {{ch:llm-routing}}'s argument showing up in
a new setting: when a cheap signal tells you which system should answer, routing
beats blending.

> **IMPORTANT:** Measure {{eq:retriever-overlap}} on your own queries before
> you build hybrid search. One pass over a few hundred queries lets you choose
> between fusion, interleaving, routing and not bothering. The value that justifies
> each one is in {{eq:fusion-decision}}.

The second listing confirms that the parameters do what {{sec:5-formal-explanation}}
derives. Every $k_1$ gives exactly 1.000 at $f=1$ and is capped at $k_1+1$. You can
see the effect in the keyword-stuffed document. At the standard
$k_1 = 1.2$ it scores 0.748. Weakening saturation to $k_1 = 8$ multiplies
that by 3.2, to 2.413. That is close to the genuinely relevant long document's
2.452, close enough to start pushing real results down. **The cap does the anti-spam
work, with no rule about repetition anywhere in the system.**

Length normalisation flips the order of the two relevant documents, exactly as
predicted. At $b = 0$ the long one leads 1.827 to 1.514, on sheer size alone. At
$b = 0.75$ the short one leads 1.950 to 1.609. At $b = 1$ the gap widens to
2.160 against 1.548. That widening is the argument against the $b=1$ extreme: it
punishes a thorough document exactly as hard as a padded one.

## 10. Production Considerations

**Test that the analyser keeps identifiers intact.** This is the ten-second check
from {{sec:7-internal-mechanics}}. If it fails, the lexical index is not doing the
job you kept it for.

**Measure retriever overlap before choosing a combiner**
({{eq:retriever-overlap}}).

**Tune $b$ for each corpus, and leave $k_1$ alone.** $b$ stores an assumption about
your document lengths, and that varies hugely between corpora. Results change little
across $k_1$'s usual range.

**Prefer interleaving to RRF when overlap is low.** {{sec:9-practical-example}}
finds it beating RRF by a wide margin when overlap is near zero, with no parameters
to tune. RRF's advantage appears only where both retrievers have partial signal.

**Consider routing instead of fusing** if you can tell query types apart. The
oracle gap in {{sec:9-practical-example}} shows what you stand to gain.

**If you already have a reranker, concatenate instead of fusing.** A cross-encoder
scores the combined set directly and needs no combiner ({{ch:emb-reranking}}).

**Budget for two indexes.** Compare {{eq:inverted-index-size}} with
{{ch:emb-vector-db}}'s dense equation. The lexical index is roughly half the size
of the dense one. So hybrid costs about 1.5× the memory and has two write paths.
That also means two consistency problems and two ways to fail.

**Keep the lexical index even if dense wins today.** It is your fallback while the
embedding model is being replaced ({{ch:emb-models}}). During a re-embed it may be
the only working retriever you have.

## 11. Common Mistakes

**Assuming hybrid always beats both.** {{sec:9-practical-example}} shows RRF
losing badly on single-signal queries.

**Reaching for RRF because it is the default.** It is the right combiner in one
situation (moderate overlap), and measurably the wrong one outside it. Interleaving
is simpler, has no parameters, and won on three of four rows in the listing.

**Fusing raw scores without normalising them.** BM25 scores have no upper limit,
while cosines live in $[-1,1]$. Adding them gives BM25 an arbitrary weight. Fuse
ranks instead, or normalise first and know what the normalisation assumes.

**Using $k = 60$ without thinking.** It is the value from one 2009 experiment.

**Removing stopwords.** IDF already handles them, and removing them destroys
phrase-like queries.

**Splitting identifiers into sub-tokens in the lexical index.** This removes its
whole advantage.

**Reporting hybrid gains on a benchmark whose query mix differs from yours.** The
mixed row is a weighted average, and the weights are your traffic.

**Treating BM25 as an old baseline you can ignore.** {{cite:thakur2021beir}} says it
is the one to beat outside the training domain.

## 12. Failure Modes

**Analyser drift.** A library upgrade changes stemming or tokenisation, and the
lexical half quietly gets worse. Nothing raises an error.

**Fusion burying confident answers.** This is {{eq:fusion-condition}} at work. The
users who notice are the ones who searched for something exact.

**Score-scale drift.** With weighted score fusion, a change to either retriever
shifts its range of scores and silently changes the balance of the blend. This is
the argument for fusing by rank.

**Vocabulary mismatch after re-embedding.** The dense half moves to a new model, the
lexical half does not, and their relative quality changes. Nobody revisits the
fusion weights.

**Indexes drifting apart.** Two indexes, two write paths, and a document that is in
one but not the other. You can only detect this with a job that explicitly compares
them.

**IDF drift on a growing corpus.** {{eq:bm25-idf}} depends on $N$ and $n_t$. So a
term's weight changes as the corpus grows. Usually that is harmless, sometimes not.
A term that was rare and became common quietly loses its power to tell documents
apart.

## 13. Alternatives

**Learned sparse** ({{cite:formal2021splade}}). One index with both behaviours, at a
higher query cost. It is the most likely thing to make this chapter out of date.

**Dense only.** Right when the corpus has no identifiers and the domain matches the
model's training. That is rarer than teams assume.

**Lexical only.** Right more often than the research literature suggests, especially
for code, logs and product catalogues. And it needs no GPU, no re-embedding and no
migration.

**Query expansion.** Use an LLM to rewrite the query with added synonyms, then run
BM25. This captures much of dense retrieval's benefit with no vector index. The cost
is one LLM generation call per query.

**Multi-field BM25 (BM25F).** Give the title, body and tags different weights. This
is often a bigger win than adding a dense retriever, and much cheaper.

## 14. Evaluation

**Measure each query type separately, never only the overall total.** The mixed row
hides everything that matters. The overall score is a weighted average whose weights
are your traffic.

**Retriever overlap** ({{eq:retriever-overlap}}), which decides the design.

**Against both single-retriever baselines.** A hybrid system that does not beat
both on your workload costs 1.5× as much for nothing.

**On out-of-domain queries specifically**, because that is where BM25's advantage
lives ({{cite:thakur2021beir}}).

**Recall@k at the reranker's $k$** ({{ch:emb-reranking}}).

**Identifier queries as their own named slice.** They are a small fraction of
traffic but a large fraction of user frustration. They are also the reason the
lexical index exists.

## 15. Advanced Concepts

**BM25's independence assumption is its ceiling.** {{eq:prf-odds}} splits into a sum
only if terms are independent given relevance. So BM25 can never represent that
"new york" means something neither word means alone. Every extension attacks this.

**Why RRF's use of ranks is both its strength and its weakness.** Throwing away the
scores means it needs no calibration. That is what made it universal. But it also
throws away *confidence*. A retriever that is certain and a retriever that is
guessing count the same at the same rank. Score fusion keeps the confidence and pays
with a calibration problem, which is the unsolved problem from
{{ch:emb-similarity}}.

**Learned sparse as the combination of both.** {{cite:formal2021splade}} is what you
get when you ask a transformer to output the sparse representation directly:
meaning-based expansion plus exact matching, in one index. The open question is
whether the posting-list cost is unavoidable, or just a side effect of today's
methods for forcing sparsity.

**Tokenisation links the two halves.** The dense encoder sees the subword vocabulary
of {{cite:sennrich2016}}. The lexical analyser is a different tokenisation of the
same text. **Hybrid systems have two tokenisers, and usually nobody is responsible
for keeping them consistent.** That is why an identifier can survive in one path and
be destroyed in the other.

**Fusion is a special case of ensembling** (combining several models), and the usual
condition applies. Ensembles help when the members are accurate and different from
each other. {{eq:fusion-condition}} is that condition, applied to rankings. The
research on ensemble diversity carries over directly, and most retrieval
practitioners have not read it.

## 16. Connection to Previous Chapters

The "lossy compression" of {{ch:emb-what-they-are}} is the exact reason a dense
vector cannot hold an identifier. That argument justifies this whole chapter.
{{ch:emb-similarity}}'s result that scores cannot be compared is why {{eq:rrf}} fuses
ranks. {{ch:emb-models}}'s discussion of BEIR is the evidence that BM25 is still the
baseline. {{ch:emb-vector-db}}'s memory arithmetic is what
{{eq:inverted-index-size}} is compared against. The tokenisation choices of
{{ch:nlp-preprocessing}} turn out to decide the lexical half's behaviour completely.
And {{ch:llm-routing}}'s central claim, that routing beats blending when a cheap
signal predicts the right system, is put into numbers here by the oracle column.

## 17. Exercises

1. Check {{eq:saturation-limits}} algebraically for all three limits.
2. Show that as $k_1 \to 0$, {{eq:bm25-saturation}} approaches the indicator
   $\Ind[f > 0]$ (1 if the term is present, 0 if not). Explain what that means.
3. Derive the condition under which a document at rank $r$ in both lists
   outranks a document at rank 1 in one list under {{eq:rrf}}. Solve for $r$ at
   $k = 60$ and at $k = 5$.
4. In `lexical-vs-dense`, sweep `RRF_K` over $\{5, 20, 60, 200\}$. Which query
   type is most sensitive? Does any value make RRF beat the oracle?
5. Add a weighted score-fusion combiner that uses min-max normalised scores. Compare
   it with RRF on all three query types. Explain the difference using the confidence
   argument in {{sec:15-advanced-concepts}}.
6. Compute {{eq:retriever-overlap}} for each query type in the listing. Does
   {{eq:fusion-decision}} predict the right combiner in each case?
7. In `bm25-parameters`, add a document that is relevant, short, and mentions
   each query term once. What value of $b$ does it need to win?
8. Design the evaluation slice of identifier queries for a system you know. How would
   you collect it? How would you know it was representative?

## 18. Interview Questions

1. Why does BM25 still matter?
2. What do $k_1$ and $b$ control? Which would you tune?
3. Why does term frequency saturate?
4. Why does RRF fuse ranks instead of scores?
5. When does hybrid search make results *worse*?
6. Your users complain that searching for an exact product code fails. Diagnose it.
7. What is learned sparse retrieval, and what problem does it solve?
8. How would you decide whether to build hybrid search?
9. Fusion or routing?
10. What does an inverted index cost compared to a vector index?

## 19. Research Questions

1. Is there a fusion method that keeps RRF's freedom from calibration, while also
   keeping each retriever's confident answers, with no parameter to tune?
2. Can you predict how complementary two retrievers are ({{eq:retriever-overlap}})
   from statistics of the corpus and queries, instead of measuring it?
3. Does the posting-list cost of {{cite:formal2021splade}} have a lower limit, or is
   it a side effect of today's methods for forcing sparsity?
4. BM25's parameters are fitted for each corpus by grid search (trying many values).
   Could you set them directly from measurable corpus statistics, such as the
   spread of document lengths or how fast the vocabulary grows?
5. Hybrid systems keep two tokenisers. Is there one shared tokenisation that works
   for both a subword encoder and a lexical index, without hurting either?

## 20. Chapter Summary

**A dense embedding structurally cannot store an identifier.** A fixed-size vector
holds a fixed amount of information, and there are millions of rare tokens. This is a
capacity bound, not a flaw in training, and it is the whole argument for keeping a
lexical index. Measured: on identifier queries, BM25 finds the target essentially
always and a dense retriever essentially never. On paraphrase queries the positions
are sharply reversed.

**BM25 is derived, not glued together.** {{eq:bm25}} is the workable form of
{{eq:prf-odds}} when terms are assumed independent. Saturation is capped at $k_1+1$
and fixed at 1.000 for $f=1$ ({{eq:saturation-limits}}). That is why keyword
stuffing does not work. The value $b \approx 0.75$ says that most of a long
document's advantage is fake, but not all of it. BM25's ceiling is the independence
assumption.

**Reciprocal rank fusion hurts when the retrievers complement each other.** This is
the chapter's most useful result, and it contradicts the usual sales pitch. Under
{{eq:rrf}} with $k=60$, a document ranked 40th by both retrievers beats one ranked
first by one retriever and missed by the other. When the retrievers complement each
other, that second pattern is what a correct answer looks like. Measured: fusion
loses badly on both single-signal query types, and wins on the type where both
retrievers have partial signal.

**Measure overlap before choosing a combiner.** {{eq:retriever-overlap}} came out
near 0.04 in the listing: the retrievers almost never agree. From that alone,
{{eq:fusion-decision}} predicts that RRF is wrong here. And it is. Interleaving,
which has no parameters and keeps each retriever's top hit, scored 0.691 on the
mixed workload against RRF's 0.509. Oracle routing scored 0.740. The check is one
pass over a few hundred queries, and it chooses the design.

So the honest case for hybrid search is narrower than people usually say. It is
insurance against a mix of very different queries. It should usually use
interleaving or routing, not rank fusion. And it costs you something on every query
where you would have known which retriever to ask.

Learned sparse retrieval ({{cite:formal2021splade}}) may make the question go away
by getting both behaviours from one index. Its posting-list cost is real today, and
possibly not unavoidable.

## 21. Further Reading

{{cite:robertson2009bm25}} is the definitive treatment. Sections 3 and 4 derive
{{eq:bm25}} from {{eq:prf-odds}}, including the eliteness model behind saturation.
It is the one reference in this chapter to read in full.
{{cite:cormack2009rrf}} is two pages long and contains the whole method, including
the $k=60$ that nobody has re-tuned since.
{{cite:formal2021splade}} for learned sparse retrieval.
{{cite:thakur2021beir}} for the evidence that BM25 is still the baseline to beat
outside the training domain.
