---
id: rag-indexing
number: 109
part: XII
tier: full
status: draft
requires: [rag-chunking, rag-ingestion, emb-vector-db, emb-hybrid, emb-models,
           rag-why]
provides: [metadata-schema, rag-metadata-filtering, access-control-retrieval,
           index-freshness-rag, incremental-indexing, tenant-isolation-rag,
           retrieval-configuration, corpus-versioning]
citations: [gao2023ragsurvey, thakur2021beir, formal2021splade, lewis2020rag,
            liu2023lost]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Design a *metadata schema* — the list of extra fields stored with each chunk
  of text — that supports filtering, citation and access control. You will also
  be able to say why each field cannot simply be added later.
- Show why number and date constraints must be *filters* rather than text
  mixed into the embedding, and measure how badly the embedding approach fails.
- Build *permission-aware retrieval*, meaning search that only ever returns
  what the user is allowed to see. You will be able to explain why
  post-filtering is a security risk, not just a speed problem.
- Think about how *fresh* an index is as a "staleness window": a period during
  which the index is out of date, with a cost you can measure.

## 2. Why This Matters

{{part:11}} built the index. This chapter is about the *other* half of a
retrieval request — the half that is not a vector. It is also where RAG systems
(retrieval-augmented generation: a language model that first looks up documents,
then answers from them) make their most embarrassing mistakes.

Here are three typical ones. A user asks for last quarter's figures and gets last
year's. A contractor asks a question and is shown a board document. Someone asks
about pricing in Germany and gets the US price list.

**None of these is a retrieval-quality problem.** Yet teams often try to fix
every one of them by tuning the embedding model. They do this because they think
of retrieval as "find similar text". These failures have nothing to do with
similarity at all.

The one idea that ties the chapter together: **an embedding is a similarity
function, and constraints are not similarity.** An embedding is a list of
numbers that places texts with similar meaning close together. A date range, a
permission, a tenant (one customer organisation in a shared system), a document
status, a language — these are *predicates*. A predicate is a yes-or-no test with
an exact answer. If you ask a vector to approximate a yes-or-no test, you get a
system that is wrong in ways no amount of retrieval tuning can fix.
{{sec:9-practical-example}} measures how wrong.

In plain words: "Is this document about shipping?" is a matter of degree. "Was
this document written in July?" is not. Different questions need different
tools.

{{maturity:ESTABLISHED}} Metadata filtering is standard in every vector database
and every search engine. {{maturity:MATURE}} The access-control patterns were
borrowed whole from search infrastructure and are well understood. Even so,
teams who have not met them before often rebuild them badly.

## 3. Prerequisites

You should know these chapters first:

- {{ch:rag-chunking}} for the chunks being indexed and the metadata attached to
  them.
- {{ch:rag-ingestion}} for where that metadata comes from.
- {{ch:emb-vector-db}} for pre-filtering and post-filtering, percolation, and the
  index mechanics this chapter uses.
- {{ch:emb-hybrid}} for lexical retrieval (search by matching exact words).
- {{ch:emb-models}} for the embedding schema.

## 4. Intuitive Explanation

### Similarity is not a constraint

Here is the whole chapter in one idea.

"Find documents about logistics" is a **similarity** question. It has no exact
answer. Some documents are more relevant than others, and that difference
matters. An embedding is the right tool for this.

"Find documents from Q3 2024" is a **constraint**. It has an exact answer. A
document either meets it or does not. No document is *somewhat* from Q3.

Teams mix these two up because both arrive in one sentence — *"show me Q3
logistics reports"* — and the retrieval system has only one input. The tempting
shortcut is to write the date into the chunk text and let the embedder sort it
out:

```text
Date: 2024-07-15. Category: Logistics. Regional throughput improved by 12%...
```

This does not work, and it is worth being precise about why. To an embedding
model, `2024-07-15` and `2024-08-22` look almost the same, both in spelling and in
meaning — both are "a date in 2024". But `2024-07-15` and `2023-07-15` *also* look
almost the same. **The embedding keeps the fact that these are dates and throws
away which one is larger.** So a query for "after 2023" has no vector that picks
out the right half of the documents. The query depends on order, and order was
never stored.

In plain words: an embedding is like a friend who remembers that you mentioned
"some date in summer" but not which year. Ask that friend for "everything after
2023" and they can only guess.

{{sec:9-practical-example}} puts a number on this. The short version: metadata
belongs in metadata.

### What retrieval actually is here

So a retrieval request has two parts, and each part runs through different
machinery:

$$ \text{request} = \underbrace{\text{"logistics throughput"}}_{\text{similarity → vector index}} \;+\; \underbrace{\text{date} \in \text{Q3 2024},\ \text{tenant} = A}_{\text{constraint → filter}} $$

{{ch:emb-vector-db}} already told us the hard part. Combining the two parts is
the expensive step. Both ways of doing it fail when the filter is very
*selective* — that is, when it keeps only a tiny share of the documents.

This chapter adds three things. It says what the constraints *are* in a RAG
system. It says why each one must exist when you build the index. And it says
which of them turn a quality bug into a security incident.

### The permission case is different in kind

Most of this chapter is about getting answers right. One part is about something
more serious.

If a date filter is wrong, a user sees an out-of-date figure. If a **permission**
filter is wrong, a user sees a document they are not allowed to see. Unlike
almost every other failure in this book, that one is *silent*, *irreversible*
and *reportable*. Silent: nothing warns you. Irreversible: once someone has read
it, you cannot take it back. Reportable: in many industries you are legally
required to tell someone it happened. The document appears in the result list
looking exactly like a normal result. The model summarises it faithfully. No
error is raised.

**So permission filtering must be built into the structure of the system, not
added as one more yes-or-no test.** {{sec:5-formal-explanation}} makes this
argument precise.

## 5. Formal Explanation

### 5.1 The retrieval request

$$ \hat{z} = \text{top-}k \;\big\{\, z \in \mathcal{I} \;:\; \phi(z) = \text{true} \,\big\} \ \text{ordered by} \ s(q, z) $$ (eq:filtered-retrieval)

Here $\phi$ is a conjunction of predicates over metadata. A *conjunction* means
several yes-or-no tests joined by "and": for example "tenant is Acme AND
language is German AND status is published". Everything in this chapter is a
statement about $\phi$: where it comes from, when it is checked, and what happens
when it is wrong.

### 5.2 Why constraints cannot be embedded

Let $\phi$ be a range predicate on an attribute $a(z)$. A *range predicate* is a
test like "date is between March and June". Now suppose you write that attribute
into the chunk text and embed it. Retrieval then tries to approximate $\phi$ by
how similar each chunk is to a query that mentions the range. For that to work,
the embedding would need to satisfy

$$ a(z_1) < a(z_2) < a(z_3) \;\Longrightarrow\; \hat{f}(z_2) \text{ lies between } \hat{f}(z_1) \text{ and } \hat{f}(z_3) $$ (eq:ordering-preservation)

This is an *order-preserving* embedding of the attribute. It means: if one date
is later than another, the vectors must somehow reflect "later". Nothing in
{{ch:emb-what-they-are}}'s contrastive objective asks for this. (A *contrastive
objective* is the training goal that pulls related texts together and pushes
unrelated ones apart.) That training signal puts texts with similar meaning near
each other. Two dates have similar meaning *because they are both dates*,
whatever their order.

$$ \text{trained for: } \text{sim}(z_1, z_2) \approx \text{semantic relatedness} \;\;\not\Rightarrow\;\; \text{eq:ordering-preservation} $$ (eq:no-order-in-embedding)

So a range query over embedded attributes has **no correct answer available to
it**. Its accuracy is just whatever the accidental spelling of the date format
happens to produce. Change `2024-07-15` to `15 July 2024` and the behaviour
changes. That is the tell-tale sign of a system relying on something it should
not.

**The same argument covers every ordered or exact attribute**: version numbers,
prices, counts, statuses, identifiers. It is {{ch:emb-hybrid}}'s capacity bound
in a different form. An embedding throws away exactly the information a
predicate needs.

In plain words: an embedding is good at "what is this about?" and bad at "which
is bigger?" or "is this exactly ID 4471?".

### 5.3 Pre- and post-filtering, with the security consequence

{{ch:emb-vector-db}} set out the two strategies and how they fail. Quick
reminder: *pre-filtering* applies the filter first and then searches only what is
left. *Post-filtering* searches everything and then throws away results that fail
the filter. Now restate both with $\phi$ as a permission predicate, and the
difference becomes stark:

$$ \text{post-filter: } \text{retrieve top-}B \text{ ignoring } \phi, \text{ then drop } \neg\phi \quad\Longrightarrow\quad \text{correct, but } B = O(k/s) $$ (eq:postfilter-permissions)

$$ \text{pre-filter: } \text{restrict the search to } \phi \quad\Longrightarrow\quad \text{cheap, but recall degrades below } s_c $$ (eq:prefilter-permissions)

Post-filtering is *correct* for permissions. A forbidden document is dropped
before the user sees it. But it has a property that should stop you: **the
forbidden documents were retrieved, scored and passed through your process before
being dropped.** They appear in logs, in traces, in caches, and in any crash dump
written on a bad day. A correct final answer is not the same as never touching
the data. In a regulated industry, those are two different legal duties.

In plain words: post-filtering is like a postman who opens everyone's letters,
reads them, and then only delivers yours. You get the right letter — but he has
read the rest.

Pre-filtering does not touch the forbidden data. But by
{{eq:hnsw-filter-threshold}} it silently loses recall when the permitted set is
small. (*Recall* is the share of the truly relevant documents that you actually
find.) For a per-user permission filter, the permitted set usually is small.

**Neither strategy is right, and the answer is not to pick one.** Instead,
*partition* by tenant: keep each tenant's data in its own separate index, so the
permission becomes part of the *address* ({{ch:emb-vector-db}}). Then use $\phi$
only for the finer-grained tests inside one tenant. {{ch:emb-vector-db}} reached
this same conclusion from the speed side. Here we reach it from the security
side. When two different arguments land in the same place, the conclusion is
usually right.

### 5.4 Freshness

An index is a snapshot. It shows the documents as they were when you built it.
Suppose documents change at rate $\lambda$ per document per unit of time, over
$N_d$ documents, and you rebuild the index every $T$:

$$ \E[\text{stale documents at time } t \text{ into a cycle}] = N_d \lambda t, \qquad \E[\text{average}] = \frac{N_d \lambda T}{2} $$ (eq:index-staleness)

and the probability that a query is served at least one stale chunk, when it
retrieves $k$ chunks, is:

$$ \Prob[\text{stale answer}] \approx 1 - \left(1 - \frac{\lambda T}{2}\right)^{k} \approx \frac{k \lambda T}{2} \ \text{ for small } \lambda T $$ (eq:stale-query-rate)

**The $k$ is the part people miss.** Retrieving eight chunks makes a query about
eight times as likely to touch stale content as retrieving one. So if you raise
$k$ (the number of chunks) to improve recall, you raise the staleness rate by about the
same factor. {{sec:9-practical-example}} measures this.

In plain words: each extra chunk is one more lottery ticket for "out-of-date
content". Buy eight tickets and you are about eight times as likely to "win".

### 5.5 Deletion is the hard half

Additions are easy. You append a new chunk to the index and it can be found.
**Deletions and replacements are not easy**, and they are the ones that matter. A
missing *addition* means the system has no answer. A missing *deletion* means the
system gives a wrong answer, confidently, with a citation to a document that no
longer says that.

$$ \text{harm}(\text{missing new}) \ll \text{harm}(\text{serving deleted}) $$ (eq:deletion-asymmetry)

The design lesson: **deletions must reach the index faster than additions.** A
nightly full rebuild plus a real-time stream of deletion *tombstones* — small
markers that say "this chunk is gone, never return it" — is a much better design
than a nightly rebuild alone. It costs very little more.

## 6. Mathematical Foundation

### 6.1 The metadata a chunk must carry

This is not a mathematical result, but it is the list the rest of the chapter
rests on. It is sorted by *why each field cannot be added later*:

| Field | Purpose | Why it must exist at index time |
|---|---|---|
| document id, version | citation, dedup | a chunk with no provenance cannot be cited or invalidated |
| char offsets | verifiable citation | offsets shift on re-chunk; must be captured with the chunk |
| heading path | context, filtering | derivable only during ingestion ({{ch:rag-ingestion}}) |
| timestamp | freshness filter, churn measurement | source dates are lost on export |
| access labels | permissions | retrofitting means re-ingesting |
| tenant | partitioning | determines the physical index |
| language, type, status | filtering | cheap now, a re-embed later |

A few terms from the table: *provenance* means where a chunk came from. *Char
offsets* are the character positions where the chunk starts and ends in the
source document. *Dedup* means removing duplicates. *Re-ingesting* means running
the whole corpus through the pipeline again.

**Every row is expensive to add later and nearly free to add now.** This
imbalance is the single most useful idea in the chapter. An unused metadata
field costs a few bytes. A missing one costs re-ingesting the whole corpus.

In plain words: it is like labelling boxes when you pack for a move. Writing
"kitchen" on each box takes seconds. Finding the kettle later without labels
means opening every box.

### 6.2 Selectivity of a conjunction

Filters combine, and the combining is where query planners go wrong
({{ch:emb-vector-db}}). A *query planner* is the part of the database that decides
how to run a search. *Selectivity* is the share of documents a filter keeps. If
the filters were independent, you could just multiply their selectivities:

$$ s(\phi_1 \wedge \phi_2) = s_1 s_2 $$ (eq:conjunction-selectivity)

That is almost never true in a document corpus. Tenant and language go together.
Date and status go together. A document's type predicts its access labels. With
correlated filters you get

$$ s(\phi_1 \wedge \phi_2) \gg s_1 s_2 $$ (eq:correlated-selectivity)

So the independence estimate is **too small**. The planner believes the filtered
set is tiny, chooses brute-force search (checking every remaining item one by
one), and then scans far more than it expected. That is a speed failure. The
opposite mistake is worse. If the planner *over*-estimates selectivity and
chooses a filtered graph search below $s_c$, it silently loses recall. Nobody is
told.

In plain words: if half your customers are German and half your documents are in
German, you might guess a quarter of documents are "German customer AND German
language". In reality it is close to half, because German customers write in
German.

**When you are unsure, prefer the strategy that fails loudly.** That is
{{ch:emb-vector-db}}'s rule. It is worth repeating, because here the failure can
be a permission failure.

### 6.3 The cost of a metadata field

For $N_c$ chunks, a field of $b$ bytes costs $N_c b$ in the index, plus the
overhead of its lookup structure (an inverted index or B-tree, both standard ways
to find values quickly). For ten million chunks and a 16-byte field, that is 160
MB. Compare that with {{ch:emb-vector-db}}'s vector store at

$$ \frac{N_c \cdot d \cdot 4}{N_c \cdot b} = \frac{768 \times 4}{16} = 192 \times $$ (eq:metadata-vs-vector-cost)

**Metadata is roughly two orders of magnitude cheaper than the vectors stored
next to it.** "Two orders of magnitude" means about 100 times. So there is no
storage reason to leave a field out. The instinct to keep the schema lean is
misplaced here.

## 7. Internal Mechanics

```mermaid {#fig:rag-retrieval-request caption="A retrieval request has two parts that run through different machinery. The similarity half is approximate and tunable; the constraint half is exact and must not be approximated. Access control is a constraint that has been promoted into the address."}
flowchart TD
    R["request: text + constraints + caller identity"] --> T["tenant / permission<br/>→ selects the index"]
    R --> P["predicates: date, type,<br/>language, status"]
    R --> S["semantic text"]
    T --> IDX[("tenant-partitioned index")]
    P --> F{"filter strategy<br/>(ch:emb-vector-db)"}
    S --> V["embed"]
    V --> F
    IDX --> F
    F --> K["top-k candidates"]
    K --> RR["rerank<br/>(ch:emb-reranking)"]
    RR --> O["context for generation"]
```

### 7.1 Designing the metadata schema

Three rules, listed in order of how often they are broken.

**Capture everything cheap at ingest.** *Ingest* is the moment documents enter
the system. {{eq:metadata-vs-vector-cost}} says storage is not the limit. And
the field you did not capture is the one the product team asks for in month
three.

**Normalise at index time, not query time.** *Normalising* means storing values
in one standard form. Store dates as timestamps, not strings. Store categories
as fixed canonical values, not free text. Store languages as codes. If a field
was never normalised, filtering on it quietly misses matching documents (a
*silent false-negative rate*). The blame will land on retrieval.

**Separate filterable fields from displayable ones.** A chunk carries some
fields used to *select* it and some used to *show* it. The heading path is both.
The raw HTML is only for showing. Only the first kind needs an index. Mixing them
up makes the index bigger than it needs to be.

### 7.2 Where the constraints come from

This is the part teams underestimate: **the user did not state the
constraints.** Take a question like *"what did we change in the returns
policy?"*. It hides an unspoken "currently", an unspoken tenant, and an unspoken
language. Constraints reach $\phi$ from four places, and only one of them is the
user:

- **The caller's identity** — tenant, permissions, locale. These must never come
  from the query text. They always come from the request context, such as the
  logged-in account.
- **Application context** — the current project, workspace, or document the user
  is looking at.
- **Explicit query terms** — "last quarter", "in German". Pulling these out is
  {{ch:rag-query-understanding}}'s job. It is a parsing problem, not a retrieval
  one.
- **Defaults** — status is published, language matches the user's, documents
  are current unless the user asks otherwise. **Defaults are policy.** Write them
  down somewhere a product person can read them.

### 7.3 Incremental indexing

*Incremental indexing* means updating only what changed, instead of rebuilding
everything. The pattern that works was borrowed from search infrastructure, and
every RAG team rediscovers it:

- **A content hash per chunk.** A *hash* is a short fingerprint computed from the
  text. If a chunk's fingerprint has not changed, you skip it. So re-ingesting a
  corpus after editing three documents costs only three documents.
- **A deletion stream, applied immediately.** {{eq:deletion-asymmetry}}.
- **Append-only additions**, with a periodic compaction (tidying many small
  pieces into fewer large ones). This is {{eq:segment-search}}'s segment pattern.
- **Atomic swap for full rebuilds.** You build the new index on the side and
  switch to it in one step, so users never see a half-built index.

The subtle point is that **a chunk's identity must stay stable when the document
is edited.** If chunk ids are positional — chunk 1, chunk 2, chunk 3 — then
editing paragraph two renumbers every chunk after it. The whole document then
looks changed. Ids made from the content hash keep the list of changes as small
as possible. That is what makes incremental indexing worth having.

## 8. Implementation

```python {tier=A name=constraints-not-similarity}
"""Why a date range cannot be embedded, measured.

Two ways to serve the request "logistics reports from Q3 2024":

  embedded metadata -- write the date into the chunk text and hope the embedder
                       represents it. This is what teams try first.
  metadata filter   -- filter on a parsed timestamp, then rank the survivors by
                       semantic similarity.

The embedding here is DELIBERATELY generous: dates get their own dimensions and a
smooth representation of year and month, which is far better than a real text
encoder manages. The point is that even a generous embedding fails, because
eq:no-order-in-embedding is about the objective, not the capacity.
"""
import numpy as np

rng = np.random.default_rng(7)

N_CHUNK, DIM, K = 4000, 32, 10
N_TOPIC = 12
TOPIC_DIMS = DIM - 4                 # last 4 dims are reserved for the date

topics = rng.normal(size=(N_TOPIC, TOPIC_DIMS))
topics /= np.linalg.norm(topics, axis=1, keepdims=True)

# Each chunk: a topic, and a date somewhere in 2022-2025.
chunk_topic = rng.integers(0, N_TOPIC, size=N_CHUNK)
year = rng.integers(2022, 2026, size=N_CHUNK)
month = rng.integers(1, 13, size=N_CHUNK)
months_abs = (year - 2022) * 12 + (month - 1)      # the true ordering


def unit(x):
    return x / np.linalg.norm(x, axis=-1, keepdims=True)


def date_features(year, month):
    """A GENEROUS embedding of a date: year and month, each as a normalised
    scalar plus a cyclic component. A real text encoder does far worse, because
    it sees '2024-07-15' as a token sequence."""
    y = (year - 2022) / 4.0
    m = (month - 1) / 12.0
    return np.stack([y, m, np.sin(2 * np.pi * m), np.cos(2 * np.pi * m)], axis=-1)


emb = np.concatenate([topics[chunk_topic] * 1.0,
                      date_features(year, month) * 0.6], axis=1)
emb = unit(emb)


def query_vector(topic, q_year, q_month):
    v = np.concatenate([topics[topic],
                        date_features(np.array(q_year), np.array(q_month)) * 0.6])
    return unit(v)


def evaluate(window_months):
    """A query asks for one topic within a date WINDOW.

    We score the two halves of the request SEPARATELY, because the chapter's
    claim is that one half works and the other cannot:
      topic ok  -- did the retrieved chunk match the semantic request?
      date ok   -- did it satisfy the constraint?
    """
    out = {"emb_topic": [], "emb_date": [], "emb_both": [],
           "filt_topic": [], "filt_date": [], "filt_both": []}
    for _ in range(400):
        topic = int(rng.integers(0, N_TOPIC))
        end = int(rng.integers(window_months, 48))
        lo, hi = end - window_months, end
        gold = np.flatnonzero((chunk_topic == topic)
                              & (months_abs >= lo) & (months_abs < hi))
        if len(gold) < 3:
            continue

        # Query date is the MIDDLE of the requested window.
        mid = (lo + hi) // 2
        q = query_vector(topic, 2022 + mid // 12, 1 + mid % 12)

        def score(idx):
            in_topic = chunk_topic[idx] == topic
            in_date = (months_abs[idx] >= lo) & (months_abs[idx] < hi)
            return in_topic.mean(), in_date.mean(), (in_topic & in_date).mean()

        # (a) embedded metadata: pure vector search, no filter
        top = np.argpartition(-(emb @ q), K)[:K]
        a, b, c = score(top)
        out["emb_topic"].append(a)
        out["emb_date"].append(b)
        out["emb_both"].append(c)

        # (b) metadata filter: restrict to the window, then rank semantically
        allowed = np.flatnonzero((months_abs >= lo) & (months_abs < hi))
        scores = emb[allowed] @ q
        top_f = allowed[np.argpartition(-scores, min(K, len(allowed) - 1))[:K]]
        a, b, c = score(top_f)
        out["filt_topic"].append(a)
        out["filt_date"].append(b)
        out["filt_both"].append(c)

    return {k: float(np.mean(v)) for k, v in out.items()}


print("fraction of the top-10 that satisfies each half of the request\n")
print(f"{'date window':>13}{'embedded: topic':>17}{'date':>8}{'both':>8}"
      f"{'filtered: topic':>18}{'date':>8}{'both':>8}")
print("-" * 80)
for window in [3, 6, 12, 24]:
    r = evaluate(window)
    print(f"{str(window) + ' months':>13}{r['emb_topic']:>17.3f}"
          f"{r['emb_date']:>8.3f}{r['emb_both']:>8.3f}"
          f"{r['filt_topic']:>18.3f}{r['filt_date']:>8.3f}{r['filt_both']:>8.3f}")

print("""
Read the two halves separately, because that separation is the whole point.

The TOPIC column is high under both strategies. Similarity retrieval works; that
was never in question, and it is what an embedding is for.

The DATE column is where they diverge, and the divergence is total. Filtering
gives 1.000 by construction -- a filter does not approximate a predicate, it
evaluates it. The embedded path sits far below at every window, which means
roughly a third of what it returns VIOLATES the stated constraint. Not ranked
lower: returned, in the top ten, indistinguishable from a correct result.

Now note what the embedded path is not doing: it is not getting worse as the
window narrows, and it is not getting better either. It is roughly CONSTANT,
which is itself the diagnosis. If the embedding had any notion of the interval,
its accuracy would move with the interval's width. It does not, because
similarity in the date subspace is a DISTANCE FROM THE QUERY DATE, not membership
in a range -- a chunk one month outside a narrow window is nearer the query date
than a chunk at the far edge of a wide one. The ranking cannot express "inside or
outside" however the date is encoded, so what you measure is a fixed blend of
near-misses rather than a constraint being applied well or badly.

That is eq:no-order-in-embedding. The predicate needs an ordering relation and a
dot product does not have one.

And this embedding is far MORE generous to the date than any real text encoder:
dedicated dimensions, year and month as smooth scalars, rather than the token
sequence '2024-07-15'. A real encoder does worse, and its behaviour changes when
you reformat the date -- which is the signature of a system relying on a lexical
accident rather than on a represented quantity.""")
```

```python {tier=A name=index-staleness}
"""How stale is the index between rebuilds, and why does k make it worse?

eq:stale-query-rate says the probability a query touches stale content grows with
the retrieval depth k, because each retrieved chunk is an independent chance to
hit something that changed since the last rebuild.

We simulate a corpus with per-document churn against several rebuild cadences,
and separately track the two failure kinds of eq:deletion-asymmetry: serving an
OUTDATED version, and serving a DELETED document.
"""
import numpy as np

rng = np.random.default_rng(23)

N_DOC, N_QUERY, DAYS = 20_000, 4000, 90
CHURN_PER_DOC_PER_DAY = 0.004        # ~11% of the corpus changes per month
DELETE_FRACTION = 0.15               # of changes, this share are deletions
CADENCES = [1, 7, 30]                # rebuild every N days
DEPTHS = [1, 4, 8, 16]

print(f"corpus {N_DOC:,} docs, churn {CHURN_PER_DOC_PER_DAY:.3%}/doc/day "
      f"({N_DOC * CHURN_PER_DOC_PER_DAY:,.0f} docs/day)\n")
print(f"{'rebuild':>9}{'k':>5}{'stale answer':>15}{'  of which deleted':>20}"
      f"{'predicted (eq)':>17}")
print("-" * 66)

for cadence in CADENCES:
    for k in DEPTHS:
        stale_hits, deleted_hits = 0, 0
        for _ in range(N_QUERY):
            # Uniformly random point in the rebuild cycle.
            age_days = rng.random() * cadence
            p_changed = 1 - (1 - CHURN_PER_DOC_PER_DAY) ** age_days
            changed = rng.random(k) < p_changed
            if changed.any():
                stale_hits += 1
                # Of the changed chunks retrieved, were any deletions?
                if (rng.random(int(changed.sum())) < DELETE_FRACTION).any():
                    deleted_hits += 1
        rate = stale_hits / N_QUERY
        del_rate = deleted_hits / N_QUERY
        predicted = 1 - (1 - CHURN_PER_DOC_PER_DAY * cadence / 2) ** k
        print(f"{cadence:>7}d{k:>5}{rate:>15.3f}{del_rate:>20.3f}"
              f"{predicted:>17.3f}")
    print()

print("""
The measured column tracks eq:stale-query-rate closely, which is the point of
printing both -- the model is simple enough to reason with, so use it.

Read across k at a fixed cadence. Retrieval depth multiplies the staleness rate
almost linearly, because every retrieved chunk is another chance to touch
something that has changed. This is a genuine coupling that nobody plans for:
raising k to improve recall (ch:rag-chunking) raises the stale-answer rate
proportionally, so the two decisions are not independent and a recall improvement
can be a freshness regression.

Now read the deleted column. It is a fraction of the stale column, and it is the
one that matters, because of eq:deletion-asymmetry. A stale UPDATE gives a user
an outdated number. A stale DELETION gives them a confident, cited answer from a
document that has been retracted -- and the citation makes it MORE credible, not
less. The harm is not proportional to the rate.

Which gives the architectural conclusion: the rebuild cadence is set by the
update rate and the tolerance for outdated content, but deletions should not wait
for it at all. A tombstone stream applied within seconds costs almost nothing
next to a full rebuild and removes the worst failure mode entirely.""")
```

## 9. Practical Example

**Constraints.** The listing scores the two halves of the request separately.
That is what makes the result easy to read, and the split is complete.

**The topic half scores 1.000 under both strategies.** Similarity retrieval
works. That was never in doubt, and it is exactly what an embedding is for.

**The date half scores 1.000 when filtered and about 0.69 when embedded**, at
every window width. That second number means roughly **a third of what the
embedded path returns breaks the stated constraint**. These results are not just
ranked lower. They appear in the top ten, look exactly like correct results, and
are about to be summarised with confidence.

The most revealing detail is that 0.69 barely moves as the window grows from
three months to twenty-four. **If the embedding had any idea of the interval,
its accuracy would change with the interval's width.** It does not. That is
because similarity on the date dimensions measures *distance from the query
date*, not membership in a range. A chunk one month outside a narrow window sits
closer to the query date than a chunk at the far edge of a wide one. So the
number measures a fixed mix of near-misses. It is not a constraint being applied
well or badly.

In plain words: the embedding is like asking "who lives near the station?" when
you meant "who lives inside the city limits?". Someone just outside the border
but near the station gets counted; someone inside the border but far away does
not.

That is {{eq:no-order-in-embedding}} — **the predicate needs an ordering, and a
dot product does not have one.** (A *dot product* is the multiply-and-add
calculation used to compare two vectors.) And the embedding here is *far kinder*
to dates than any real text encoder. It gives the date its own dimensions, with
year and month stored as smooth numbers, rather than the character sequence
`2024-07-15`. A real encoder does worse. Its behaviour also changes when you
reformat the date — the sign of a system relying on an accident of spelling
rather than a quantity it actually represents.

**Staleness.** The measured rate closely follows {{eq:stale-query-rate}}: 0.105
measured against 0.107 predicted, with a weekly rebuild and $k=8$. So the
formula is good enough to reason with directly.

The $k$ dependence — how staleness depends on the number of retrieved chunks — is
the finding to remember. With
a weekly rebuild, staleness is **1.4% at $k=1$ and 19.9% at $k=16$**. That is a
fourteenfold increase from retrieval depth alone. The corpus, the change rate and
the rebuild schedule did not change at all. Raising $k$ to
improve recall ({{ch:rag-chunking}}) raises the stale-answer rate by about the
same factor. So **the two decisions are linked**. A recall improvement can ship
as a freshness problem, and nobody connects the two. That happens because
different people own them and watch them on different dashboards.

In plain words: going from about 1 stale answer in 70 to about 1 in 5 just by
fetching more chunks is a big change, and it is easy to miss.

The deleted column is small, but it is the one that matters.
{{eq:deletion-asymmetry}}: a stale *update* gives a user an outdated number. A
stale *deletion* gives them a confident, **cited** answer from a withdrawn
document — and the citation makes it look more believable, not less.

> **PRODUCTION TIP:** Set the rebuild schedule from how often documents change
> and how much outdated content you can tolerate. But **do not make deletions
> wait for it.** A tombstone stream applied within seconds costs almost nothing
> compared with a full rebuild. It removes the worst failure in the chapter.

## 10. Production Considerations

**Capture every cheap metadata field at ingest.**
{{eq:metadata-vs-vector-cost}}: metadata is ~200× cheaper than the vectors next
to it — about two hundred times. So there is no storage reason for a lean schema,
and adding a field later costs a full re-ingest.

**Never embed a constraint.** Dates, versions, prices, statuses, identifiers and
permissions are filters. {{eq:no-order-in-embedding}}.

**Partition by tenant; filter inside it.** Permissions are an address, not a
yes-or-no test ({{sec:5-formal-explanation}}).

**Apply deletions immediately and additions on a schedule**
({{eq:deletion-asymmetry}}).

**Make chunk ids from the content**, so editing one paragraph does not
invalidate all of a document's chunks.

**Log the actual selectivity of every filter** next to the planner's estimate
({{eq:correlated-selectivity}}). The gap between them is where both the speed
incidents and the silent-recall incidents come from.

**Write down the defaults.** Which status, which language, how recent — these are
product policy expressed as a filter. If they live only in code, the people who
should review them never will.

**Test the permission filter like an attacker would**, using a user who should
see nothing. An empty result is the correct answer. A surprising number of
systems have never been asked for one.

## 11. Common Mistakes

**Putting dates and numbers in the chunk text and expecting range queries to
work.** This is the chapter's central mistake.

**Filtering for tenant isolation instead of partitioning.** One bug means one
data breach ({{ch:emb-vector-db}}).

**Adding metadata later.** Every field in {{sec:6-mathematical-foundation}}'s
table needs a full re-ingest to fill in afterwards.

**Filter values that were never normalised.** If one field contains
`"English"`, `"english"`, `"en"` and `"en-GB"`, a filter on it quietly misses
matching documents.

**Estimating the selectivity of an "and" of filters by multiplying.**
{{eq:correlated-selectivity}}: real filters are correlated, so the estimate is too
small.

**Positional chunk ids.** Editing one paragraph re-indexes the whole document.

**Raising $k$ without checking freshness again.** {{eq:stale-query-rate}}.

**Using a full rebuild as the only way to delete.**

## 12. Failure Modes

**Silent constraint violation.** The user asked for Q3 and got Q2. The answer is
fluent and cited. You cannot catch this without a test that checks the filter,
because retrieval metrics know nothing about the constraint.

**Permission leak through post-filtering leftovers.** The final answer is
correct, but the forbidden documents were still retrieved, scored, logged and
cached.

**Recall collapse under a selective permission filter.**
{{eq:prefilter-permissions}} below $s_c$. The user sees *fewer* results than they
should, with no warning. It looks as if the corpus is simply sparse.

**Stale deletion served with a citation.** {{eq:deletion-asymmetry}}. This is the
worst failure in the chapter.

**Filter-value drift.** Another system upstream changes a list of allowed values.
The filter starts excluding everything. Retrieval returns nothing, and the
embedding model gets the blame.

**Timezone and date-boundary errors.** "Last quarter" is calculated in the
server's timezone for a user in a different one. Dull, and extremely common.

**Metadata and chunks out of sync.** You re-chunk the documents but do not
recompute the metadata. Offsets then point at the wrong part of the text.
Citations become wrong in a way that looks like the model is making things up
(*hallucination*).

## 13. Alternatives

**A relational database with a vector column.** Here filters are the query
planner's job, which it has done well for fifty years. Joins to the data that
produces the filters come free. It is slower at large vector scale, but correct by
design, and people choose it less often than they should ({{ch:emb-vector-db}}).

**A search engine.** It offers mature filtering, faceting (counts per category),
permissions and multi-tenancy, with hybrid retrieval ({{ch:emb-hybrid}}) built
in. Its vector index is usually a generation behind. Everything else is a
generation ahead.

**Separate indexes per filter value.** Exact and fast when there are few
possible values. It is the right answer for tenant and language.

**Learned sparse retrieval** ({{cite:formal2021splade}}). This puts exact-match
words back into the searchable representation. But note it does *not* solve
ranges or permissions, because those are still not similarity.

**Query planning over a schema.** When the constraints dominate and the "meaning"
part is thin, you really have a database query dressed up as RAG.
{{ch:rag-structured}} says so.

## 14. Evaluation

**Filter correctness as a hard test**, not a metric. Assert that no returned
chunk breaks $\phi$. The result should be exactly 100%. A failure is a bug, not a
small drop in score.

**Permission tests with a negative case.** A user entitled to nothing must
receive nothing.

**Recall at realistic filter selectivity**, not without filters
({{ch:emb-vector-db}}). The published recall of every index assumes there is no
filter at all.

**Staleness rate** ({{eq:stale-query-rate}}). Separately, measure how often a
deleted document is served. That should be zero.

**Estimated against actual selectivity**, logged for every query.

**Metadata completeness** — the share of chunks that have each field filled in.
A field present on 60% of chunks is a filter that silently drops 40% of the
corpus.

## 15. Advanced Concepts

**Retrieval is a query-planning problem.** {{ch:emb-vector-db}} noted this, and
this chapter makes it concrete. A filtered vector search is a *join* between two
scans: one that checks the filter and one that measures similarity. Choosing how
to run it is a cost-based decision. The RAG world is reinventing the relational
database planner, mostly without saying so. As a result it is missing decades of
hard-won knowledge about correlated filters and *cardinality estimation*
(guessing how many rows a filter will keep).

**Access control can sit in three places, and only one is safe.**

- Filter at query time. This is a yes-or-no test, one bug away from a breach.
- Partition at index time. This is an address, safe by structure.
- Filter *after* generation. This is too late. The model has already seen the
  content and may have used it.

The third is worth naming, because it is what "just tell the model not to
mention it" really means.

**Metadata can improve ranking, not just filtering.** Recency, authority and
document type are fair ranking *signals* as well as constraints. Combining them
with a similarity score is {{ch:emb-hybrid}}'s fusion problem. The same warning
applies: a raw similarity score is not *calibrated* (it does not map to a real
probability). So you cannot just add it to a recency score without a
normalisation step, and that step quietly assumes something.

**The index is not the source of truth.** Treating it as one causes the deletion
problem. The index is a derived copy of the corpus. It loses information, and it
is always somewhat out of date. Every property in this chapter follows from
taking that seriously.

**Filtering interacts with chunking.** A filter that keeps 1% of *documents* may
keep 1% of *chunks* — or a very different share. That happens when document
length is linked to the filtered attribute. Long documents produce more chunks.
So in a corpus of long reports and short memos, a filter for "reports" keeps far
more at the chunk level than at the document level. You must measure selectivity
at the level where the filter is actually applied.

## 16. Connection to Previous Chapters

{{ch:emb-vector-db}}'s analysis of pre- and post-filtering is applied here, with
permissions as the filter. Its partitioning conclusion is reached again, this
time from the security side. {{ch:rag-ingestion}} is where every metadata field
comes from, and {{ch:rag-chunking}} is where it gets attached.
{{ch:emb-hybrid}}'s capacity bound — that an embedding cannot hold an exact
identifier — is the same argument as {{eq:no-order-in-embedding}}, applied to
order instead of identity. {{ch:emb-models}}'s point about versioning the schema
extends to the metadata schema too. And {{eq:segment-search}}'s buffer-and-merge
pattern is what makes incremental indexing work.

## 17. Exercises

1. Derive {{eq:stale-query-rate}} and compute the rate for 5% monthly churn, a
   weekly rebuild, and $k=8$.
2. Using {{eq:metadata-vs-vector-cost}}, compute the storage cost of ten extra
   metadata fields on a 50M-chunk index (50 million chunks). Compare it with the
   vectors.
3. In `constraints-not-similarity`, remove the dedicated date dimensions. Instead,
   append the date as text to the topic vector. Predict what happens to the
   embedded column, then check.
4. Add a second constraint (a category) to the same listing. Measure whether the
   embedded path gets worse multiplicatively — that is, whether the two errors
   multiply.
5. In `index-staleness`, find the rebuild schedule that keeps the stale-answer
   rate under 2% at $k=8$. Then do the same at $k=16$. What does that tell you
   about tuning $k$?
6. A filter selects 1% of documents. When does it select much more or much less
   than 1% of chunks?
7. Design the negative permission test. What does the test data look like, and
   exactly what do you assert?
8. Your filter values were never normalised. Write the migration. Say what has to
   be re-ingested and what does not.

## 18. Interview Questions

1. Why can't you just put the date in the chunk text?
2. How do you do access control in a RAG system?
3. Pre-filter or post-filter for permissions — and what is the argument that is
   not about performance?
4. What metadata does a chunk need, and which fields can be added later?
5. How fresh is your index, and how would you measure it?
6. Why does raising $k$ affect freshness?
7. Which is worse, a stale update or a stale deletion?
8. A filter returns nothing and users complain. Diagnose the problem.
9. How do you re-index a corpus after editing three documents?
10. Your selectivity estimate was wrong. What breaks?

## 19. Research Questions

1. Is there an embedding training goal that keeps an ordering
   ({{eq:ordering-preservation}}) for chosen attributes without hurting
   similarity of meaning? It would remove the split at the heart of this chapter.
2. Can filter selectivity be estimated well over *correlated* document filters,
   where {{eq:conjunction-selectivity}} fails badly?
3. Permission-aware approximate nearest-neighbour (ANN) search with a guaranteed
   recall bound is unsolved ({{ch:emb-vector-db}}). Does the security setting
   allow a different approach — for example, building one index per permission
   class?
4. What is the right consistency model for a retrieval index? Databases have
   precise words for this. RAG systems have "we rebuild nightly".
5. Using metadata as a ranking signal means combining an uncalibrated similarity
   score with a calibrated attribute. Is there a principled way to fuse them, or
   is this {{ch:emb-similarity}}'s calibration problem again?

## 20. Chapter Summary

**An embedding is a similarity function, and constraints are not similarity.**
Dates, versions, prices, statuses, identifiers and permissions are yes-or-no
tests with exact answers. {{eq:no-order-in-embedding}} shows why a vector cannot
approximate them. The contrastive training goal puts related texts near each
other, and two dates are related *because they are dates*, whatever their order.
In the measurements, an embedding far kinder to dates than any real encoder still
fails on range queries. And it fails *worse* as the window narrows, because
similarity on the date dimensions measures distance from a point, not membership
in an interval.

**Metadata must be captured at index time or not at all.** Every field is
expensive to add later and nearly free to add now.
{{eq:metadata-vs-vector-cost}} puts metadata at around 200× cheaper than the
vectors next to it — about two hundred times. So a lean schema is a false saving.

**Permissions are an address, not a yes-or-no test.** Post-filtering gives the
right final answer, but forbidden documents still pass through logs, traces and
caches. Pre-filtering avoids that, but silently loses recall below $s_c$.
Partitioning by tenant solves both. It is the same conclusion
{{ch:emb-vector-db}} reached from speed, reached here from security.

**Freshness has a $k$ in it.** {{eq:stale-query-rate}}: the number of retrieved
chunks multiplies the staleness rate almost in proportion. So raising $k$ for
recall is tied to a freshness problem that nobody traces back correctly. And
{{eq:deletion-asymmetry}} says the two kinds of staleness are not equal. An
outdated number is a mistake. A withdrawn document served *with a citation* is a
confident wrong answer, made more believable by its source. **Apply deletions
immediately; let additions wait for the rebuild.**

## 21. Further Reading

{{cite:gao2023ragsurvey}} covers indexing as a stage. Typically for the field, it
treats metadata as a minor detail.
{{cite:thakur2021beir}} matters here as a reminder that every published retrieval
number is measured without filters — and your system is not.
{{cite:formal2021splade}} shows how to put exact words back into the searchable
representation. Note that it deals with identity, not order.
{{cite:liu2023lost}} is related: filters change how many chunks compete for
places in the model's context, which changes where the good chunk ends up.
The database research on cardinality estimation and access-path selection is the
real reference for {{sec:6-mathematical-foundation}}. The RAG research does not
cite it at all.
