---
id: emb-vector-db
number: 102
part: XI
tier: full
status: draft
requires: [emb-what-they-are, emb-similarity, emb-models, llm-inference,
           ml-metrics]
provides: [vector-database, metadata-filtering, pre-filtering, post-filtering,
           filter-percolation, index-freshness, tombstone-deletion,
           index-segments, vector-index-memory, multi-tenancy-isolation]
citations: [malkov2020hnsw, johnson2019faiss, jegou2011pq, guo2020scann,
            thakur2021beir, karpukhin2020dpr]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Say what a *vector database* gives you beyond an *index*. An index is the
  data structure that finds nearby vectors fast. The database is everything
  you need around it to run it for real.
- Compute the *over-retrieval budget* a post-filtered query needs. That is how
  many extra candidates you must fetch so that enough survive the filter. You
  will also show why that budget becomes impossible to afford when the filter
  is very strict (high *selectivity*).
- Explain why pre-filtering breaks graph indexes. Predict the selectivity at
  which it happens, using only the graph's *degree* (how many links each node
  has). Then check the prediction by experiment.
- Reason about deletion, freshness and segment merging. These are the day-to-day
  core of running a vector store.
- Work out how much memory an index will need before you deploy it.

## 2. Why This Matters

People write a lot about the index inside a vector database. Yet the index is the
part that causes the fewest problems in production.

{{ch:emb-ann}} covers the index. This chapter covers everything around it. Here is
why it deserves a whole chapter: **the hard problem in vector search is
not finding neighbours, it is finding neighbours that also satisfy a
predicate.** A *predicate* is a yes/no condition on a document. Every real query
has one: this customer (or *tenant*) only, this language, this date range, only
documents this user is allowed to read. And every approximate index is built on
assumptions that a predicate breaks.

There are two ways to handle a predicate, and both break. *Post-filtering* (search
first, filter after) gets worse slowly, until suddenly it gets much worse.
{{sec:9-practical-example}} measures that cliff. *Pre-filtering* (filter first,
search after) breaks the graph the index depends on. It breaks at a selectivity
that {{eq:percolation-threshold}} predicts from the graph's degree alone. No
system solves this well. Systems differ only in which failure they choose.

{{maturity:EMERGING}} The index algorithms are settled. The *systems* around
them are not. Every vector database on the market handles filtered search,
deletion and consistency in its own way. The differences matter a lot. And the
documentation rarely tells you which choice was made.

## 3. Prerequisites

You will use ideas from these chapters:
{{ch:emb-what-they-are}} for embeddings as a versioned index schema (changing the
model means rebuilding everything);
{{ch:emb-similarity}} for how you choose a similarity measure, and why that
choice is baked into the index;
{{ch:emb-models}} for the cost of moving to a new model, which makes these
decisions hard to undo;
{{ch:llm-inference}} for latency budgets and the arithmetic of serving;
{{ch:ml-metrics}} for *recall* (the share of the true answers you actually found).

## 4. Intuitive Explanation

### What the database adds

With {{ch:emb-ann}}'s index you can already answer "which vectors are nearest
to this one?". A real production system needs a good deal more:

**Filtering.** Find the nearest vectors *among documents that match a predicate*.
This is the hard one. Most of the chapter is about it.

**Mutation.** Documents are added, changed and deleted all the time. An ANN
(*approximate nearest neighbour*) index is a structure built from a fixed set of
points. Changing that set is either expensive or makes the index worse. Often it
is both.

**Freshness.** How long it takes from writing a document until a search can find
it. In a normal search engine this is seconds. In a naive vector index it is
however long a full rebuild takes.

**Durability and replication.** Durability means you do not lose data;
replication means keeping copies on several machines. The index is *derived*
data, built from the documents, so you can always rebuild it. But rebuilding over
a hundred million vectors takes hours. So a rebuild is a disaster-recovery plan,
not something you can do as part of normal operations.

**Isolation.** Several customers (tenants) share one index, with a hard guarantee
that tenant A never sees tenant B's documents. This is filtering again. But now a
failure is not just "wrong results". It is a data breach.

### Why filtering is hard

It is worth getting this intuition exactly right, because it explains both
failures.

An ANN index works by **not looking at most of the data**. That is the whole
point of it. You examine a few thousand vectors out of a hundred million and can
still be confident the answer is among them. To do that, the index uses structure
it built when the data was *whole*.

A predicate removes part of the data. So you have two options, and each has a
catch:

- Use the index first and filter afterwards. But the index does not know about
  the predicate. It spends its effort on documents you will throw away.
- Apply the predicate first and search only within the documents that survive.
  But the structure the index relies on was built for a set that no longer exists.

```text
   POST-FILTER                          PRE-FILTER
   ───────────────────────────          ───────────────────────────
   search whole index for B             restrict to matching set
   throw away non-matching              search within it
                                        
   cost: B grows as 1/selectivity       cost: index structure broken
   fails when: filter is selective      fails when: filter is selective
   symptom: latency, then empty         symptom: silent recall loss
```

Both fail in the same situation (a strict filter), and for opposite reasons. That
is why "just use the other one" is not a fix.

## 5. Formal Explanation

### 5.1 Post-filtering and the over-retrieval budget

Let $s \in (0,1]$ be the **selectivity** of a predicate. Selectivity is the
fraction of the corpus (the whole document collection) that passes the filter. A
small selectivity means a strict filter. A post-filtering query fetches the top $B$
documents by vector similarity. Then it keeps only those that satisfy the predicate.

Suppose passing the predicate had nothing to do with how similar a document is.
Then the number of survivors follows $\text{Binomial}(B, s)$, with mean $Bs$. In
plain words: each of the B candidates passes with chance s, like flipping B
unfair coins. To return $k$ results you need:

$$ \E[\text{survivors}] = Bs \geq k \quad\Longrightarrow\quad B \geq \frac{k}{s} $$ (eq:postfilter-budget)

That gets you k results on average. To get $k$ results *with high probability*,
not just on average, a tail bound (a safety margin for bad luck) adds a further
factor. But {{eq:postfilter-budget}} is not the real requirement. Returning $k$
documents is not the same as returning the *correct* $k$. To get good recall of
the true filtered top-$k$, $B$ must be large enough that all $k$ true answers land
inside the unfiltered top-$B$. That is a stronger condition. {{sec:9-practical-example}}
measures it directly.

**The scaling is the point.** At $s = 0.5$ post-filtering costs nothing extra: half
of everything passes. At $s = 0.01$ you must fetch a hundred times as many
candidates. At $s = 10^{-4}$ (one tenant among ten thousand) you must scan the
whole corpus, and the index has bought you nothing.

> **WARNING:** The failure is worse than slowness. A post-filtered query that finds
> too few survivors returns a *short list*, not an error. Many systems cap $B$
> to keep latency (response time) down. Those systems quietly return fewer
> results than you asked for. They do it exactly on the strictest queries, which
> are usually the most important ones.

### 5.2 Pre-filtering and graph percolation

Pre-filtering limits the search to the matching subset. For an *inverted index*
(the word-to-documents lookup table a classic search engine uses) this is natural.
For a graph index ({{cite:malkov2020hnsw}}) it is a structural problem. The search
in a graph index is a walk from node to node, and the walk may only step on nodes
that match.

You can model the filter as independent *site percolation*. Percolation is the
physics of what happens when you randomly remove parts of a network: at some point
it falls apart. Here, each node is kept with probability $s$. A random graph with
mean degree $\langle \deg \rangle$ (average number of links per node) has a
*giant connected component* (one big piece that most nodes belong to) only above a
threshold:

$$ s_c \;\approx\; \frac{1}{\langle \deg \rangle} $$ (eq:percolation-threshold)

Below $s_c$ the kept subgraph shatters into many small pieces. A greedy walk that
starts anywhere can only reach its own piece. **The index does
not report this.** It returns the best node it could reach. That node may be
arbitrarily bad, and recall drops without any warning.

In plain words: think of a city's road network where most junctions are suddenly
closed. Above a certain share of open junctions you can still drive almost
anywhere. Below it, you are stuck in your own little neighbourhood.

{{eq:percolation-threshold}} is a genuinely useful engineering result, because
$\langle \deg \rangle$ is a parameter you chose. In HNSW (the most common graph
index), the parameter $M$ sets it, so

$$ s_c \approx \frac{1}{2M} \quad\text{and}\quad \text{a filter more selective than } s_c \text{ will lose recall} $$ (eq:hnsw-filter-threshold)

With the common $M = 16$, that is a selectivity of about 3%. So any filter that
keeps fewer than about 3 in 100 documents is in danger. {{sec:9-practical-example}}
builds the graph, measures its degree, predicts the threshold and confirms it.

> **MATH NOTE:** The percolation model assumes the filter has nothing to do with the
> graph's structure. Real filters usually *are* linked to position. A
> language filter, a tenant filter or a date filter each pick out regions of the
> embedding space. Such correlated filters stay connected at lower $s$ than
> {{eq:percolation-threshold}} predicts, because the kept nodes sit near
> each other. This is the rare case where the real world is kinder than the
> model. It is also why partitioning by the filter attribute works so well.

### 5.3 The strategies actually deployed

| Strategy | Cost | Fails when | Used by |
|---|---|---|---|
| post-filter | $B = O(k/s)$ | $s$ small | most, as the default |
| pre-filter + brute force | $O(sN)$ | $sN$ large | most, below a size cutoff |
| filtered graph traversal | near-normal | $s < s_c$ | graph indexes, with repairs |
| partition by attribute | near-normal | high-cardinality or multi-attribute | tenant isolation |
| filter-aware index build | build-time | filters not known in advance | specialised |

A few words from the table. *Brute force* means checking every vector, with no
index. *Partition by attribute* means keeping a separate section of the index for
each filter value. *High-cardinality* means the attribute has very many distinct
values.

**Here is the practical mix most systems end up with.** It is worth saying
plainly, because the documentation rarely does. Estimate $s$ from statistics.
Brute-force if $sN$ is small. Post-filter if $s$ is large. In between, walk the
graph with repairs. The estimate is the step where things go wrong.

## 6. Mathematical Foundation

### 6.1 Choosing between the strategies

Brute force over the filtered set costs $O(sNd)$: you check every one of the
matching vectors, each with d numbers. Post-filtered ANN costs
roughly $O\big(\frac{k}{s}\log N \cdot d\big)$ for a graph index. Set the two
equal:

$$ sNd \;=\; \frac{k}{s}\,d\log N \quad\Longrightarrow\quad s^{*} = \sqrt{\frac{k \log N}{N}} $$ (eq:strategy-crossover)

For $N = 10^7$, $k = 10$: $s^* \approx \sqrt{161/10^7} \approx 0.004$. **Below
about 0.4% selectivity, brute-forcing the filtered set beats post-filtering.**
That crossover is surprisingly high. It explains why "just scan it" is the right
answer more often than teams expect. In plain words: with ten million documents,
any filter that keeps fewer than four in a thousand is cheaper to handle with a
plain scan.

### 6.2 Memory, which decides everything else

$$ \text{bytes} \;=\; \underbrace{N \cdot d \cdot b}_{\text{vectors}} \;+\; \underbrace{N \cdot 2M \cdot 4}_{\text{graph edges}} \;+\; \underbrace{N \cdot (\text{payload})}_{\text{ids, metadata}} $$ (eq:index-memory)

Here $b$ is the number of bytes per component (per number in a vector). For
$N = 10^7$, $d = 768$, $b = 4$, $M = 16$: the vectors take 30.7 GB and the edges
1.3 GB. So the vectors are more than 20× larger than the graph.

Two consequences follow at once, and they shape the rest of {{part:11}}.
**First, dimension reduction and quantization are the only levers that matter**
for index size. Dimension reduction means using shorter vectors; quantization
means storing each number in fewer bytes. Hence {{ch:emb-models}}'s nested
embeddings and {{ch:emb-ann}}'s product quantization. **Second, the graph is nearly
free.** So raising $M$ to buy connectivity costs about 1% of the index per unit.
And by {{eq:hnsw-filter-threshold}}, more connectivity also means the index
copes better with strict filters.

### 6.3 Deletion and the tombstone

Graph indexes cannot delete cheaply. Removing a node cuts the paths that ran
through it. Repairing those paths means redoing the neighbour selection for every
node that pointed at it. So systems just mark deleted nodes and skip them at query
time. The mark is called a **tombstone**.

Tombstoned nodes can still be walked through, but they cannot be returned. So with
a deleted fraction $\delta$, the useful search budget shrinks:

$$ \text{effective candidates} \;\approx\; \text{ef} \cdot (1 - \delta) $$ (eq:tombstone-degradation)

Here ef is the search-effort setting: how many candidates the walk keeps track of.
Recall falls smoothly as $\delta$ grows. There is no error, and no metric moves
unless someone is watching recall specifically. **This is the single most common
cause of "our vector search got worse and nothing changed".** The fix is to
rebuild the index whenever $\delta$ crosses a threshold, typically 10–20%.

### 6.4 Freshness and the segment pattern

Every mature system ends up with the same answer, borrowed whole from Lucene (the
library behind many search engines). Keep one large index that never changes,
plus a small buffer that does. Query both. Merge them now and then.

$$ \text{query cost} = C_{\text{main}} + C_{\text{buffer}}, \qquad \text{freshness lag} = \text{buffer flush interval} $$ (eq:segment-search)

The buffer is searched by brute force, because it is small. That is why freshness
is cheap to buy. The cost lands on the merge. That is why vector workloads with
many writes are much harder to run than workloads that mostly read.

### 6.5 Sharding, and why vector search scales badly across machines

*Sharding* means splitting the data across several machines, each holding one
piece (a shard). Relational databases and inverted indexes shard well, because a
query usually touches one shard. The predicate names a key, and a router sends the
query to the shard holding that key. **A nearest-neighbour query names no key.**
The nearest vectors could be anywhere. So you must search every shard and merge
the results:

$$ \text{latency} = \max_{j=1..S} \text{latency}_j + \text{merge}, \qquad \text{work} = S \cdot \text{work}_j $$ (eq:shard-fanout)

Two consequences surprise teams who come from relational systems.

**Adding shards does not reduce tail latency.** *Tail latency* is the response
time of your slowest requests, such as the p99 (the time that 99% of requests beat).
The query waits for the slowest of $S$ responses. So the p99 of the whole is
roughly the p99$^{1/S}$ quantile of each shard. The fan-out *amplifies* tail
latency. This is the standard *scatter-gather* problem. Doubling the shard count
halves the work per shard, but it raises the chance that at least one shard is
slow. In plain words: if you must wait for every friend to arrive before dinner,
inviting more friends makes it likelier that someone is late.

**Each shard must return more than $k$.** The global top-$k$ may be spread unevenly
across shards. So each shard returns $k' > k$, and the merge picks the true top-$k$.
Setting $k' = k$ is a correctness bug. It shows up as a small recall loss that
never goes away.

The way out is to shard *by the filter attribute* whenever one exists: tenant,
language, region. Then the predicate does name a key, and the fan-out shrinks to
one shard. This is the same insight as {{sec:5-formal-explanation}}'s
advice to partition, reached from the latency side instead of the correctness
side. It is the strongest design argument in the chapter:
**a filter you can shard on is worth more than any index tuning.**

## 7. Internal Mechanics

```mermaid {#fig:filter-strategies caption="How a query is planned. The selectivity estimate is the load-bearing part and the usual source of error: a wrong estimate does not merely pick a slower path, it can pick one that silently loses recall."}
flowchart TD
    Q["query + predicate"] --> E["estimate selectivity s"]
    E --> C{"s x N small?"}
    C -->|yes| BF["brute force the<br/>filtered set — exact"]
    C -->|no| D{"s > s_c<br/>(eq:percolation-threshold)"}
    D -->|yes| PF["post-filter with<br/>B = k/s (eq:postfilter-budget)"]
    D -->|no| G["filtered traversal<br/>+ connectivity repair"]
    G -.->|"if estimate was wrong"| L["silent recall loss"]
    PF -.->|"if B capped for latency"| S["short result list"]
```

### 7.1 Repairs for filtered traversal

When $s < s_c$ the graph shatters. The fixes people actually deploy all come down
to adding entry points or adding edges:

- **Several random entry points** among the matching nodes. This is cheap. It
  turns "stuck in one small piece" into "visiting a few small pieces". It is a
  partial fix: recall goes up, but the graph is still not connected.
- **Walk through non-matching nodes**, and filter only the returned set. This keeps
  the graph fully connected. It is the most common real implementation. It
  costs a larger $\text{ef}$, because most of the nodes you visit are unusable.
- **Higher $M$ at build time.** This lowers $s_c$ directly, by
  {{eq:hnsw-filter-threshold}}, and costs ~1% of index memory per unit
  ({{eq:index-memory}}).
- **A separate index for each filter value.** This is exact, but it only works
  when there are few distinct values (low cardinality).

Reach for the second one by default. It keeps the guarantee, and you pay with a
setting you can already tune.

### 7.2 The selectivity estimate

The planner in {{fig:filter-strategies}} turns on a single number. That number is
estimated the same way a relational database estimates one: from statistics
gathered when the index was built. These are histograms (counts by value) for each
attribute and counts of distinct values. Any link between attributes is assumed
away.

All three classic estimation errors apply. They matter more here, because the
result is silent wrong answers rather than slow answers:

- **Correlated predicates.** `language = "de" AND region = "EU"` is estimated by
  multiplying the two separate fractions together. In fact the true set is far
  larger, because German documents mostly come from the EU. So the planner picks
  brute force for a set that turns out to be huge.
- **Skew.** A tenant filter that averages 0.01% selectivity may have one tenant at
  30%. If you estimate from the average, you pick the wrong path for both.
- **Staleness.** The statistics were computed on last quarter's corpus.

The lesson from relational databases carries over directly: **when the estimate is
uncertain, prefer the strategy that degrades gracefully.** If the estimate is
wrong, post-filtering with a generous budget just gets slow. Filtered traversal
loses recall silently. When you are unsure, pick the failure that shows up on a
latency graph.

### 7.3 Multi-tenancy

Tenant isolation is filtering where a miss is a security incident. For that
reason the options rank differently.

| Approach | Isolation | Cost |
|---|---|---|
| index per tenant | strongest | poor at high tenant count; per-index overhead dominates |
| partition per tenant, one index | strong | good; the usual answer |
| filter on a tenant field | weakest | depends entirely on correct filtering |

**Using a filter for isolation puts a data breach one buggy line of code away.**
The failure is silent, too. One tenant's document in another tenant's result
list looks like any other result. So partition instead. Treat the tenant key as
part of the *address* of the data, not as a predicate.

## 8. Implementation

The first listing measures what a post-filter costs. The second shows the
pre-filter graph falling apart.

```python {tier=A name=post-filter-overretrieval}
"""What a metadata filter costs a post-filtered search.

Post-filtering retrieves the top B by vector similarity and discards
non-matching results. We measure recall of the TRUE filtered top-k -- the k
nearest documents that actually satisfy the predicate -- as a function of the
predicate's selectivity and the retrieval budget B.

The predicate here is independent of position, which is the favourable case.
A predicate correlated with the embedding is worse.
"""
import numpy as np

rng = np.random.default_rng(31)

N, DIM, K = 20_000, 32, 10
N_QUERY = 200
BUDGETS = [100, 500, 2000]
LADDER = [100, 200, 500, 1000, 2000, 5000, 10_000, 20_000]

X = rng.normal(size=(N, DIM))
X /= np.linalg.norm(X, axis=1, keepdims=True)
queries = rng.normal(size=(N_QUERY, DIM))
queries /= np.linalg.norm(queries, axis=1, keepdims=True)
sims = queries @ X.T                       # exact scores; the index is not the point


def recall_at_budget(sims, mask, truth, budget):
    """Retrieve top-`budget` ignoring the filter, then keep matching results."""
    budget = min(budget, sims.shape[1] - 1)
    cand = np.argpartition(-sims, budget, axis=1)[:, :budget]
    hits = []
    for i in range(len(sims)):
        kept = cand[i][mask[cand[i]]]
        hits.append(len(set(kept.tolist()) & truth[i]) / K)
    return float(np.mean(hits))


print(f"{'selectivity':>12}{'matching':>10}"
      + "".join(f"{'B=' + str(b):>10}" for b in BUDGETS)
      + f"{'B for 95%':>12}{'as % corpus':>13}")
print("-" * 79)

for sel in [0.5, 0.2, 0.05, 0.01, 0.002]:
    mask = rng.random(N) < sel
    idx = np.flatnonzero(mask)
    # Ground truth: the k nearest documents that SATISFY the predicate.
    truth_idx = idx[np.argsort(-sims[:, idx], axis=1)[:, :K]]
    truth = [set(row.tolist()) for row in truth_idx]

    row = [recall_at_budget(sims, mask, truth, b) for b in BUDGETS]

    needed = None
    for b in LADDER:
        if recall_at_budget(sims, mask, truth, b) >= 0.95:
            needed = b
            break

    print(f"{sel:>12.3f}{len(idx):>10d}"
          + "".join(f"{r:>10.3f}" for r in row)
          + f"{str(needed):>12}{100 * (needed or N) / N:>12.1f}%")

print("""
Read the B for 95% column. It is very close to k/selectivity -- which is
eq:postfilter-budget, confirmed. The budget a post-filtered query needs scales as
the RECIPROCAL of selectivity, so a filter that admits half the corpus is free
and one that admits a fifth of a percent requires scanning a quarter of it.

At that point the index has bought nothing. This is the arithmetic behind
eq:strategy-crossover: past a certain selectivity, brute-forcing the filtered set
is simply cheaper than post-filtering, and the crossover is at a higher
selectivity than most people guess.

Now note what the low-budget columns do. At selectivity 0.002 and B=100, recall
is 0.029 -- the query returned SOMETHING, ranked plausibly, and it was almost
entirely wrong. A production system with a latency-capped B does exactly this,
and it does it worst on the most selective queries, which are usually the ones a
user has narrowed deliberately.""")
```

```python {tier=A name=pre-filter-connectivity}
"""Why pre-filtering breaks a graph index, and at exactly which selectivity.

A graph index answers queries by walking from node to neighbour. Pre-filtering
means the walk may only step on nodes that satisfy the predicate -- which is
site percolation on the graph, and percolation has a threshold.

We build a k-NN graph, retain each node independently with probability s, and
measure the largest connected component of the retained subgraph. Everything
outside that component is unreachable by a walk that starts inside it.
"""
import numpy as np
from collections import deque

rng = np.random.default_rng(41)

N, DIM, M = 6000, 24, 16
TRIALS = 4

X = rng.normal(size=(N, DIM))
X /= np.linalg.norm(X, axis=1, keepdims=True)
sims = X @ X.T
np.fill_diagonal(sims, -np.inf)

# A k-NN graph, symmetrised -- which is what a graph index maintains.
knn = np.argpartition(-sims, M, axis=1)[:, :M]
neighbours = [set() for _ in range(N)]
for i in range(N):
    for j in knn[i]:
        neighbours[i].add(int(j))
        neighbours[int(j)].add(i)

mean_degree = float(np.mean([len(s) for s in neighbours]))
predicted_sc = 1.0 / mean_degree


def components(mask):
    """Largest component as a fraction of retained nodes, and component count."""
    remaining = set(np.flatnonzero(mask).tolist())
    sizes = []
    while remaining:
        start = remaining.pop()
        seen, queue = {start}, deque([start])
        while queue:
            u = queue.popleft()
            for v in neighbours[u]:
                if v in remaining:
                    remaining.discard(v)
                    seen.add(v)
                    queue.append(v)
        sizes.append(len(seen))
    return max(sizes) / int(mask.sum()), len(sizes)


print(f"mean degree after symmetrisation: {mean_degree:.1f}")
print(f"predicted percolation threshold s_c = 1/degree = {predicted_sc:.3f}"
      f"   (eq:percolation-threshold)\n")
print(f"{'selectivity':>12}{'retained':>10}{'largest component':>19}"
      f"{'components':>12}{'reachable':>11}")
print("-" * 66)

for sel in [1.0, 0.5, 0.3, 0.2, 0.15, 0.10, 0.05, 0.02]:
    fracs, counts, kept = [], [], []
    for _ in range(TRIALS):
        mask = np.ones(N, bool) if sel == 1.0 else rng.random(N) < sel
        f, c = components(mask)
        fracs.append(f)
        counts.append(c)
        kept.append(int(mask.sum()))
    frac = float(np.mean(fracs))
    flag = "ok" if frac > 0.9 else ("degraded" if frac > 0.3 else "SHATTERED")
    print(f"{sel:>12.2f}{int(np.mean(kept)):>10d}{frac:>19.3f}"
          f"{np.mean(counts):>12.1f}{flag:>11}")

print(f"""
The largest-component column IS the recall ceiling for a filtered graph walk. A
greedy search enters at one node and can only reach that node's component, so
whatever fraction of the retained set lies outside it is unreachable -- no matter
how large ef is, and with no error reported.

The collapse is not gradual. Down to selectivity 0.3 the retained subgraph is
essentially intact. By 0.05 the largest component holds under 6% of retained
nodes and the subgraph has shattered into more than a hundred pieces. The
transition sits right around the predicted threshold of {predicted_sc:.3f}, which
is eq:percolation-threshold doing real work: the mean degree is a parameter you
CHOSE at build time, so this number is knowable before deployment.

Two engineering readings follow. First, raising M lowers s_c proportionally and
costs about 1% of index memory per unit (eq:index-memory) -- an unusually cheap
way to buy filter robustness. Second, and more important: the honest fix is to
traverse THROUGH non-matching nodes and filter only the returned set, which
preserves connectivity exactly and pays in a larger ef. Restricting the walk
itself is the version that fails silently.""")
```

## 9. Practical Example

**Post-filtering.** The budget needed for 95% recall closely follows $k/s$. That
confirms {{eq:postfilter-budget}}. At 50% selectivity, 100 candidates are enough.
At 0.2% selectivity you need 5,000. That is a quarter of the corpus. At that point
the index has bought you nothing, and {{eq:strategy-crossover}} says to
brute-force instead.

The low-budget columns hold the real operational lesson. At 0.2% selectivity with
a budget of 100, recall is **0.029**. In plain words: fewer than three in every
hundred true answers were found. The query still returned a ranked list that
looked believable, but it was almost entirely wrong. Any system that caps $B$ for
latency does this. It does it worst on exactly the queries where a user has
carefully narrowed the search.

**Pre-filtering.** The graph has mean degree 18.1. So
{{eq:percolation-threshold}} predicts a threshold near 0.055. Here is what was
measured. At selectivity 0.30, the largest piece still holds 99.7% of the kept
nodes. At 0.15 it holds 92%. At 0.10, 70%. At 0.05 it holds just **5.9%**, and the
subgraph is in over 160 pieces. The collapse happens right where the formula said
it would.

That largest-piece fraction *is* the upper limit on recall for a filtered walk. A
greedy search enters at one node and cannot leave its piece. No value of
$\text{ef}$ helps, and nothing reports an error.

> **IMPORTANT:** The two experiments describe the same situation from opposite
> sides. At low selectivity, post-filtering fails by getting slow and then
> returning short lists. Pre-filtering fails by silently losing recall.
> **A selective filter is hard for a vector index, full stop.** The right response
> is usually neither strategy. It is partitioning, which makes the filter part of
> the address instead of a predicate.

## 10. Production Considerations

**Record selectivity for every query.** The planner in {{fig:filter-strategies}}
depends on an estimate, and a wrong estimate silently picks a failing path. Log
both the estimate and the real value. The gap between them is your bug rate.

**Set $M$ from your filters, not from a benchmark.** {{eq:hnsw-filter-threshold}}
turns the strictest filter you must support into a minimum $M$.
{{eq:index-memory}} shows the cost is about 1% per unit. Values of $M$ tuned on
benchmarks are tuned for recall with no filter.

**Watch the deleted fraction and rebuild at a threshold.**
By {{eq:tombstone-degradation}}, recall decays smoothly and nothing raises an
alarm. Rebuilding at $\delta = 0.15$ is a sensible default.

**Partition for tenancy.** Never rely on a filter for isolation.

**Work out memory before choosing a model.** {{eq:index-memory}} is dominated by
$N \cdot d \cdot b$. Do that arithmetic while the dimension is still up to you.

**Shard on a filter attribute if you have one.** By {{eq:shard-fanout}}, this
turns a scatter-gather into a query to a single place. It is worth more than any
index tuning.

**Set each shard's $k'$ above $k$.** Otherwise the merge silently loses results
that are spread unevenly across shards.

**Measure recall against exact search all the time**, on a fixed probe set (a
fixed list of test queries with known right answers). It is the only signal that
catches tombstone decay, filter percolation and a corrupted index. None of those
move a latency or error-rate metric. This is {{ch:llm-routing}}'s probe-set
argument, applied to a different system.

## 11. Common Mistakes

**Assuming the filter is free.** At any interesting selectivity, it is the most
expensive part of the query.

**Capping the retrieval budget for latency without capping selectivity.** This
produces the 0.029-recall query from {{sec:9-practical-example}}, silently.

**Treating a short result list as "no matches".** It usually means the budget ran
out. That is a different fact, and it needs a different fix.

**Using a filter for multi-tenant isolation.** One bug means one breach.

**Deleting with tombstones and never rebuilding.**

**Benchmarking without filters and deploying with them.** The published recall
numbers for every index assume there is no predicate.

**Choosing a database by its index benchmarks.** The index is the commodity part,
much the same everywhere. Filtering, deletion and freshness are where databases
really differ. They are also where the documentation is thinnest.

## 12. Failure Modes

**Silent recall loss from filter percolation.** It happens below $s_c$, with no
error. Only a probe set catches it.

**Tombstone decay.** {{eq:tombstone-degradation}}, slowly over weeks.

**Short lists on selective queries.** The system returns three results when
$k=10$, and the caller simply shows three results.

**Drift in the selectivity estimate.** The statistics were computed when the index
was built. Then the mix of attribute values in the corpus changes. The planner
keeps choosing the path that was right last quarter.

**Fan-out makes the tail worse.** By {{eq:shard-fanout}}, a p99 that was fine on one
shard is not fine as the maximum over sixteen. Adding shards to fix a latency
problem can make the slowest requests even slower.

**Merge storms.** The merge in {{eq:segment-search}} is expensive. A burst of
writes can trigger several merges at once, so latency spikes at the worst moment.

**Cross-tenant leakage.** The filter was correct in the main query path and
missing from the fallback path.

**Unavailable during a rebuild.** The rebuild takes six hours and the index works
badly the whole time. Teams find this out the first time they need a rebuild.

## 13. Alternatives

**pgvector or another index inside your existing database.** The vectors sit next
to the data the predicates come from. So filtering becomes the database's query
planner's problem. That is a genuinely different, and often better, answer to this
chapter's central question. It is slower at large scale, but correct by design.

**A search engine with vector support** (Elasticsearch, OpenSearch). You get
mature filtering, mature multi-tenancy and mature operations, plus hybrid search
({{ch:emb-hybrid}}) for free. The vector index is usually a generation behind.

**A library, not a database** ({{cite:johnson2019faiss}}). You get full control,
but you must build filtering, persistence, replication and deletion yourself. That
is right for a corpus that never changes. It is a trap for one that does.

**No index at all.** Brute force is exact, trivial to filter, and fast enough
below roughly a million vectors. {{eq:strategy-crossover}} shows it wins
outright when filters are strict. It is the most under-used option in this
whole part of the book.

## 14. Evaluation

**Recall against exact search, at your real filter selectivities.** Recall without
filters is not the number you will actually live with.

**Latency at the p95 and p99, broken down by selectivity.** The average hides the
strict queries completely.

**Completeness of the result set.** What fraction of queries returned fewer than
$k$ results? Nobody measures this, and it is exactly where post-filtering's failure
lives.

**Freshness lag.** The time from write to findable, at the p99.

**Recall after simulated deletion.** Delete 20% and measure again. This gives you
your tombstone budget, and tells you how often to rebuild.

**Rebuild time on the clock.** This is your recovery time objective (how long it
takes to recover from disaster), whether or not anyone has written it down.

## 15. Advanced Concepts

**Filter-aware index construction.** If you know the filter attributes when you
build the index, you can build the graph so that each attribute's own subgraph is
connected by itself. You do this by adding edges within each attribute class. It
beats {{eq:percolation-threshold}} by design. The price is a bigger graph and
being locked into a fixed set of filters.

**Correlated filters stay connected better.** Recall the note in
{{sec:5-formal-explanation}}: real predicates select regions of the embedding
space, so the kept nodes are neighbours of each other. This is why partitioning by
the filter attribute works much better than the independent model suggests. It is
also why synthetic filter benchmarks are too pessimistic.

**Streaming updates and the freshness/recall trade-off.** The buffer in
{{eq:segment-search}} is searched by brute force. So a large buffer is fresh but
slow, and a small one is stale but fast. The knob is the flush interval. It is the
same trade-off as {{ch:llm-inference}}'s batching.

**Disk-based indexes.** {{eq:index-memory}} says the vectors dominate memory.
DiskANN-style designs keep compressed (quantized) vectors in memory for the walk,
and full vectors on an SSD for the final scoring. This changes the cost from RAM
to IOPS (disk reads per second), which is often about ten times cheaper.

**Vector search as a join.** This is the framing that makes the whole chapter
click. A filtered vector query is a *join* between a predicate scan and a
similarity scan. Everything in this chapter is the same join-ordering problem a
relational planner solves. Post-filter means similarity first; pre-filter means
predicate first. The crossover ({{eq:strategy-crossover}}) is a cost-based
decision. Vector databases are re-inventing query planning, mostly without
saying so.

## 16. Connection to Previous Chapters

{{ch:emb-what-they-are}}'s point about schema versions is why every decision here
is hard to undo. {{ch:emb-similarity}}'s choice of metric is built into the index.
{{ch:emb-models}}'s result on dimension is what {{eq:index-memory}} charges you
for, and its nested embeddings are the lever for shrinking it.
{{ch:llm-inference}}'s latency budgets and replication apply unchanged.
{{ch:llm-routing}}'s probe set comes back as the only tool that sees recall
decaying silently. This is the third time in the book that a fixed probe set turns
out to catch what overall averages cannot.

## 17. Exercises

1. Derive {{eq:strategy-crossover}}. Compute $s^*$ for $N = 10^6$ and
   $N = 10^9$ at $k = 10$. Why does the crossover *fall* as $N$ grows?
2. Use {{eq:index-memory}} to size an index for 50M documents at 768 float32
   dimensions with $M = 32$. Repeat at 256 dimensions. What did the reduction save?
   What did it cost, by {{ch:emb-models}}'s argument?
3. In `post-filter-overretrieval`, make the predicate *correlated* with the
   query direction. Does the budget get better or worse? Why?
4. In `pre-filter-connectivity`, try `M` over $\{8, 16, 32\}$. Confirm the
   threshold moves as $1/2M$.
5. Add a repair to `pre-filter-connectivity`: let the walk pass through
   non-matching nodes. Measure how much reachability comes back, and how many
   extra nodes the walk visits.
6. Simulate tombstones. Mark a fraction $\delta$ as deleted, keep them walkable,
   and compare the measured recall with {{eq:tombstone-degradation}}.
7. Design the monitoring for a filtered vector index. What are the three metrics?
   Which failure does each one catch?
8. Your corpus is 200M vectors with a required per-user filter that averages 0.01%
   selectivity. Design the system. (There is a right answer, and it is not an ANN
   index.)

## 18. Interview Questions

1. Why is filtering hard in a vector database?
2. Pre-filter or post-filter: when would you use each?
3. At what selectivity does post-filtering stop working, and why?
4. What happens to a graph index when you limit the walk to a subset of nodes?
5. How do you delete from an HNSW index?
6. Our vector search got worse over three months, with no deploys. Diagnose it.
7. Multi-tenant isolation: filter or partition?
8. What takes up most of a vector index's memory?
9. When would you not use a vector index at all?
10. How do you know your ANN index is still returning good results?

## 19. Research Questions

1. Is there an index with a *guaranteed* bound on recall under any filter, instead
   of one that gets worse silently?
2. Can {{eq:percolation-threshold}} be made adaptive? Imagine a graph that adds
   edges on demand when a filter shatters it, spreading that cost across many
   queries.
3. What is the right cost model for a filtered vector query? Can a relational
   planner's machinery be used directly, given the join framing in
   {{sec:15-advanced-concepts}}?
4. Deletion in graph indexes is unsolved. Is there a structure with logarithmic
   search and cheap deletion, or is that trade-off unavoidable?
5. Real filters are linked to where documents sit in embedding space. Is there a
   usable *measure* of that link that predicts percolation better than $s$?

## 20. Chapter Summary

A vector database is an index plus the things that let you run it: filtering,
mutation, freshness, durability and isolation. The index is the commodity part.

**Filtering is the hard problem, and both strategies fail in the same situation.**
Post-filtering needs a budget that grows as $k/s$ ({{eq:postfilter-budget}}).
Measured: 5,000 candidates from a 20,000-document corpus at 0.2% selectivity. When
the budget is capped, it returns a believable list with 0.029 recall.
Pre-filtering is site percolation on the index graph. The graph shatters below
$s_c \approx 1/\langle\deg\rangle$ ({{eq:percolation-threshold}}). Measured: the
largest piece falls from 99.7% at $s=0.3$ to 5.9% at $s=0.05$ on a graph of
mean degree 18.1, exactly where predicted. That fraction is a hard ceiling on
recall that no amount of search effort can raise.

The answer is rarely to pick one strategy. Brute force wins outright below
$s^* = \sqrt{k\log N / N}$ ({{eq:strategy-crossover}}), which is around 0.4% at
ten million documents. Partitioning makes the filter part of the address. And
raising $M$ buys robustness to filters for about 1% of index memory per unit.

**Everything else is operational, and silent.** Tombstones slowly erode recall
({{eq:tombstone-degradation}}). Freshness comes from a buffer searched by brute
force ({{eq:segment-search}}). Memory is dominated by the vectors themselves
({{eq:index-memory}}). Isolation must use partitioning, not filtering, because a
filtering bug is a breach. None of these move a latency or error-rate metric. That
is why a fixed probe set, measured against exact search, is the only monitoring
that works.

## 21. Further Reading

{{cite:malkov2020hnsw}} for what the graph assumes. The connectivity argument in
its Section 4 is exactly what {{eq:percolation-threshold}} attacks.
{{cite:johnson2019faiss}} for the library view, and for why IVF (an index that
groups vectors into clusters) fits naturally with partition-based filtering.
{{cite:jegou2011pq}} and {{cite:guo2020scann}} for the compression that
{{eq:index-memory}} makes necessary.
{{cite:thakur2021beir}} as a reminder that all of this serves retrieval
quality, which is measured elsewhere.
