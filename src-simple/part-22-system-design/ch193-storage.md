---
id: sd-storage
number: 193
part: XXII
tier: full
status: draft
requires: [three-properties-break-the-stack, semantic-failure-has-no-instrument,
           cache-threshold-is-an-error-cost-decision, variance-not-mean-drives-wait]
provides: [access-shape-decides-the-store, cache-is-cheap-access-not-cheap-storage,
           derived-copies-multiply-contradiction, depth-beats-speed-for-staleness]
citations: [malkov2020hnsw, johnson2019faiss, guo2020scann, kwon2023pagedattention]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Put a piece of *state* (any data your system keeps) in the right store based on its
  *access shape*, not on what it contains. Access shape means how big the data is and how
  often it is read and written. You will also be able to price the difference.
- Explain why a *key-value cache* (a fast in-memory store that looks things up by a key) is
  at the same time the most expensive and the cheapest storage in a typical system, and
  what decides which one it is.
- List the *derived copies* of a fact that a production AI system holds. A derived copy is a
  version of the data built from another version, such as an embedding built from a
  document. You will compute the time window in which these copies can contradict each
  other.
- Show why reducing pipeline *depth* (how many copies are chained one after another) beats
  reducing pipeline *latency* (how fast each step runs) for *staleness* (copies being out
  of date). You will also see why synchronising the copies barely helps at all.
- Recognise every *materialised* derived copy (one that is computed ahead of time and stored)
  as a cache, subject to the error-cost arithmetic of {{ch:sd-routing-caching}}.

## 2. Why This Matters

Storage decisions in AI systems are usually made twice and thought about once. The first
decision is real. Embeddings need similarity search, so a *vector store* (a database built
to find similar embeddings) gets added. Every later decision is made by default. The state
goes wherever the existing database is, because it is already there and it already works.

That default is right more often than it deserves to be, which is why it survives.
{{sec:9-practical-example}} prices seven pieces of state that a real production AI system
holds. It finds the default correct on **five of seven**. The other two make the whole
storage bill **2.9×** what it should be ({{eq:access-shape-decides-the-store}}). In plain
words: you pay nearly three times as much as you need to. And the overpayment is so
concentrated that finding it takes a morning, not a rebuild of the system.

The second half covers a failure that no single store can see. An AI system holds the same
fact in several derived forms: the source document, the extracted text, the chunk
embeddings, a summary row, and a cached answer. Each one is rebuilt on its own schedule.
When the fact changes, they catch up at different times. In the gap, the system can
retrieve one version and quote another. With five copies, that gap covers **27.36%** of
queries ({{eq:derived-copies-multiply-contradiction}}). That is more than one query in four.
And every store involved reports perfect health the whole time.

## 3. Prerequisites

You need the three properties from {{ch:sd-architecture}}
({{eq:three-properties-break-the-stack}}) for the cost arithmetic. You especially need
{{eq:semantic-failure-has-no-instrument}}, the idea that some failures have no measuring
tool. The second half of this chapter is that same result, moved to the space *between*
stores.

{{eq:cache-threshold-is-an-error-cost-decision}} from {{ch:sd-routing-caching}} carries real
weight in {{sec:15-advanced-concepts}}. There, every materialised derived copy turns out to
be a cache.

{{eq:variance-not-mean-drives-wait}} from {{ch:sd-async}} appears as a contrast, not as
something you apply. The storage layer behaves differently from a queue, and the difference
teaches you something.

{{ch:emb-vector-db}} and {{ch:emb-ann}} give the vector-store background that
{{sec:7-internal-mechanics}} assumes.

## 4. Intuitive Explanation

Here is the question that decides where a piece of state belongs. It is not the question
people usually ask.

The question people ask is *what is this?* Embeddings, so a vector store. Files, so *object
storage* (cheap storage for whole files, like a giant online drive). Rows linked by keys, so
the database. That way of sorting is about the data. It is easy to apply, and it has almost
nothing to do with the bill.

The question that decides the bill is *how is this touched?* In particular: how big is it,
and how often is it read? Storage products price those two things separately, and they
price them in opposite directions.

Object storage is amazingly cheap per gigabyte and expensive per operation. A key-value
cache is the reverse. It costs many times more per gigabyte than anything else in the
system, and its reads cost almost nothing. That is not an accident. It is what the product
is: **a cache is not expensive storage, it is cheap access sold with expensive storage
attached.** Think of a gym. A pay-per-visit gym is cheap if you rarely go. A monthly
membership is cheap if you go every day.

That tells you exactly when each one wins. Something huge that is rarely read, such as the
original documents or the raw archive, belongs in object storage. You are paying for the
gigabytes and barely touching them. Something small that is read all the time, such as a
prompt cache or a busy lookup table, belongs in a cache. You are paying for the reads, and
there are hardly any gigabytes. Neither decision has anything to do with what the data
contains.

The interesting cases are in the middle, and this is the part worth remembering. The middle
is where *capability* requirements really decide. If size and access rate do not clearly
favour one store, the cost difference is small. Then questions like "does it need
*transactions* (all-or-nothing updates)?" or "does it need similarity search?" become the
deciding ones. At the extremes, those features are worth paying for only if you truly need
them, because the cost gap is an order of magnitude (about ten times).

The second half of the chapter is about something subtler. Count how many times your system
stores the same fact. Not the same *row*, but the same fact. The document is in object
storage. Its extracted text is somewhere else. Its chunks are embedded in the vector index.
A summary of it is a database row. An answer quoting it is in the prompt cache. That is five
versions of one fact, and each is rebuilt from the one before it on its own schedule.

Now the fact changes. The extracted text catches up in a few minutes. The embeddings take
longer. The cached answer, which nobody thought about, might take two hours. During that
window, the system can retrieve the new chunk and serve the old cached summary. It can then
produce an answer that contradicts itself.

The instinct is to make everything faster. That works, but it is expensive, and it is not
the best move available. The window is measured from the *source*, which is never out of
date, to the *slowest copy*. So it is set almost entirely by the deepest copy in the chain.
Deleting one copy, and computing it when a query arrives instead, closes more of the window
than halving every delay in the pipeline.

## 5. Formal Explanation

Let a store $j$ have price components $(\gamma_j, \rho_j, \omega_j)$. These are the cost of
storage per gigabyte-month, of reads per thousand, and of writes per thousand. The store
also has a latency floor $\ell_j$ (the fastest it can ever answer) and capability flags. A
piece of state $i$ has size $g_i$, monthly reads $r_i$, monthly writes $w_i$, a latency
budget $b_i$, and capability requirements.

The monthly cost of putting $i$ in $j$ is

$$ K_{ij} \;=\; g_i\gamma_j \;+\; r_i\rho_j \;+\; w_i\omega_j $$ (eq:access-shape-decides-the-store)

This is defined only where $\ell_j \le b_i$ and $j$ provides what $i$ requires. The
placement problem is to choose $\sigma(i) = \arg\min_j K_{ij}$ over the stores $j$ that
work, and the total is $\sum_i K_{i\sigma(i)}$. In plain words: for each piece of data, pick
the cheapest store that is fast enough and has the needed features, then add up the bill.

The useful question is which term dominates. Compare two stores $j$ and $j'$. The sign of
$K_{ij} - K_{ij'}$ (which one is cheaper) is set by

$$ g_i(\gamma_j - \gamma_{j'}) \;+\; r_i(\rho_j - \rho_{j'}) \;+\; w_i(\omega_j - \omega_{j'}) $$

So the crossover point depends on the **ratios** $r_i/g_i$ and $w_i/g_i$, meaning reads and
writes per gigabyte. It does not depend on any absolute amount. That is why you can state
the right placement rule without knowing how big the system is:

$$ \frac{r_i}{g_i} \;>\; \frac{\gamma_{\text{cache}} - \gamma_{\text{other}}}{\rho_{\text{other}} - \rho_{\text{cache}}} \;\;\Longrightarrow\;\; \text{cache wins} $$ (eq:cache-is-cheap-access-not-cheap-storage)

**A cache is the right choice exactly when reads per gigabyte are larger than the ratio of
its extra storage price to its access discount**, and in no other case. Run the same
inequality the other way and it identifies object storage.

Now consistency. Let a fact have $n$ derived versions. Version $k$ catches up a random time
$L_k \ge 0$ after the source changes, with $L_1 = 0$ for the source itself. The system can
contradict itself whenever some copy has caught up and another has not. That is the
interval $[\min_k L_k, \max_k L_k]$. Its expected length is

$$ W \;=\; \mathbb{E}\!\left[\max_k L_k\right] - \mathbb{E}\!\left[\min_k L_k\right] \;=\; \int_0^\infty\!\Bigl(1 - \textstyle\prod_k F_k(t)\Bigr)dt \;-\; \int_0^\infty\!\textstyle\prod_k\bigl(1 - F_k(t)\bigr)dt $$ (eq:derived-copies-multiply-contradiction)

If changes arrive at rate $\lambda_c$, the share of queries that land inside a window is
$\min(1, W\lambda_c)$. In plain words: the longer the window and the more often the fact
changes, the more queries fall into the gap.

## 6. Mathematical Foundation

{{eq:derived-copies-multiply-contradiction}} has a consequence that tells you what to do
about it. It is very different from the queueing result in {{ch:sd-async}}.

The source is never stale, so $L_1 = 0$ for certain. That means $\min_k L_k = 0$, and the
second integral disappears. The window shrinks to

$$ W \;=\; \mathbb{E}\!\left[\max_k L_k\right] $$

This is dominated by whichever version has the largest lag (delay). Three consequences
follow.

**Speed helps in proportion.** If you scale every $L_k$ by $\alpha$, you scale $W$ by
$\alpha$. Halving all lags halves the window. That is real and linear, and it is expensive.

**Synchronisation barely helps.** Suppose you set every derived $L_k$ to the same constant
$L^\star$. Then $W = L^\star$, which is no better than the deepest copy already was. No
schedule can close a gap whose other end is fixed at zero.

**Depth helps more than in proportion.** Removing the deepest version replaces
$\mathbb{E}[\max_k L_k]$ with $\mathbb{E}[\max_{k \ne n} L_k]$. When lags are
*right-skewed* (usually short, sometimes very long) and grow with depth, this is a big
drop. The maximum of a set is dominated by its most extreme member. Formally, if $L_n$
*stochastically dominates* the rest (it is reliably the largest),

$$ \frac{W_{n-1}}{W_n} \;\approx\; \frac{\mathbb{E}[\max_{k<n} L_k]}{\mathbb{E}[L_n]} \;\ll\; 1 $$ (eq:depth-beats-speed-for-staleness)

{{sec:9-practical-example}} measures this. Removing one copy takes contradiction from
**27.36%** to **9.64%**. Halving every lag in the pipeline only gets you to **13.81%**.

Compare this with {{eq:variance-not-mean-drives-wait}}, where variance dominated and the
mean barely mattered. The difference is in the structure. A queue compares every job with
every other job, so the spread is what costs you. A staleness window is measured against a
fixed zero, so the extreme value is what costs you. **Both chapters say "not the mean," and
they mean different things by it.**

## 7. Internal Mechanics

**Why vector stores are priced the way they are.** An ANN (approximate nearest-neighbour)
index keeps its graph or its *quantised codes* (compressed vectors) in memory so it can
answer queries quickly ({{cite:malkov2020hnsw}}, {{cite:guo2020scann}}). So its storage
price reflects memory, not disk. That is why the vector store sits between the database
and the cache in cost per gigabyte. It is also why "just put everything in the vector
store" is expensive for anything that does not need similarity search.

**Rebuilding the index is the deepest lag in most pipelines.** You can add items to an HNSW
graph one by one. But over time, *recall* (how many true neighbours a search finds) gets
worse. The graph becomes harder to navigate than a fresh build would be. So you need
periodic rebuilds. {{cite:johnson2019faiss}}'s cluster-based indexes have the same problem
for a different reason: the cluster centres drift as the data changes. So the rebuild
interval is a trade-off between recall and freshness. It shows up directly in
{{eq:derived-copies-multiply-contradiction}} as one of the larger $L_k$.

**The prompt cache is a storage decision dressed up as a speed trick.**
{{cite:kwon2023pagedattention}}'s way of managing the KV cache makes it cheap enough to
reuse prompt prefixes. That creates a new piece of state that is hot (read constantly) and
small, with an access shape unlike anything else in the system. By
{{eq:cache-is-cheap-access-not-cheap-storage}}, where it belongs is obvious once anyone
works out the ratio.

**Latency floors are capability limits in disguise.** Object storage cannot serve the
prompt cache, and the reason is not price. It is the 95-millisecond floor against a
5-millisecond budget. Those floors come from the access path: a network round trip to a
distributed object store, compared with a lookup in memory. You cannot buy your way past
them. This matters because it makes placement a truly constrained problem, not just a money
problem. Several cells in the cost table are empty. For two of the seven items, only one
store works at all. When a latency budget and a size profile point at different stores, the
budget wins. The right response is to question the budget, not the placement.

**Write amplification through the chain of copies.** One change to the source triggers a
write to every derived version. So the *write* column in
{{eq:access-shape-decides-the-store}} grows with the depth of the chain. This links the two
halves of the chapter. Reducing depth shrinks both the contradiction window and the write
bill. The write saving is usually the one that gets a project approved.

**Why the audit log belongs where it does.** A tool-call audit log is written a lot, read
almost never, and needs transactional integrity because it is evidence. That combination
has no cheap answer. Object storage is cheapest per gigabyte, but its write prices are
harsh and it offers no transactions. The database wins by default. This is the case where
"it's already there" is truly correct reasoning, not just a lack of reasoning.

## 8. Implementation

The first listing prices seven pieces of state against four stores, using access shape
alone. It then compares the result with the default of keeping everything in the main
database.

```python {tier=A name=by1}
"""Where a piece of state belongs, decided by access shape rather than by type.

Storage choices in an AI system are usually made by naming the thing -- embeddings go
in a vector store, rows go in a database, files go in object storage -- or by not
making them at all, and leaving everything in whatever database already exists. Both
taxonomies are about the DATA. Cost is driven by the ACCESS: how often it is read,
how often written, and how much of it there is.

This listing prices seven pieces of state a production AI system actually holds
against four stores, using access shape alone
(eq:access-shape-decides-the-store), and compares that against the default of
keeping everything in the primary database.
"""
# Stores: (name, cost per GB-month, cost per 1k reads, cost per 1k writes,
#          read latency ms, supports similarity search, supports transactions)
STORES = [
    ("relational db",  0.230, 0.180, 0.900,   3.0, False, True),
    ("vector store",   0.850, 0.400, 2.200,  12.0, True,  False),
    ("key-value cache", 3.400, 0.012, 0.030,  0.4, False, False),
    ("object storage", 0.021, 0.420, 5.400, 95.0, False, False),
]

# State: (name, size GB, reads per month in thousands, writes per month in
#         thousands, needs similarity, needs transactions, latency budget ms)
STATE = [
    ("chat transcripts",      940.0,   380.0,   620.0, False, False, 250.0),
    ("document embeddings",   210.0,  4200.0,    18.0, True,  False,  60.0),
    ("document originals",   6400.0,    45.0,    12.0, False, False, 900.0),
    ("user profiles",           4.0,  8800.0,   140.0, False, True,   25.0),
    ("prompt cache",           38.0, 26000.0,  9100.0, False, False,   5.0),
    ("tool call audit log",   150.0,     6.0,  1900.0, False, True,  900.0),
    ("eval label sets",         2.0,    30.0,     4.0, False, True,  900.0),
]


def cost(state, store):
    """Monthly cost, or None if the store cannot serve this state at all."""
    _, gb, r, w, sim, txn, lat = state
    _, per_gb, per_r, per_w, ms, has_sim, has_txn = store
    if sim and not has_sim:
        return None
    if txn and not has_txn:
        return None
    if ms > lat:
        return None
    return gb * per_gb + r * per_r + w * per_w


def default_store(state):
    """What most systems actually do: everything goes in the primary database,
    because it is already there and it already works. A vector store is added
    when embeddings arrive, because the database cannot do similarity search.

    This is not a straw man. It is the path of least resistance, and it is
    correct for several of these rows.
    """
    name, gb, r, w, sim, txn, lat = state
    if sim:
        return "vector store"
    return "relational db"


print("Four stores, priced per GB-month and per thousand operations.")
print()
print(f"{'store':>17}{'$/GB-mo':>10}{'$/1k rd':>10}{'$/1k wr':>10}"
      f"{'latency':>10}{'similarity':>12}{'txns':>7}")
print("-" * 76)
for s in STORES:
    print(f"{s[0]:>17}{s[1]:>10.3f}{s[2]:>10.3f}{s[3]:>10.3f}{s[4]:>9.1f}ms"
          f"{('yes' if s[5] else 'no'):>12}{('yes' if s[6] else 'no'):>7}")

print()
print()
print("Seven pieces of state a production AI system holds, by access shape.")
print()
print(f"{'state':>22}{'size GB':>10}{'k reads':>10}{'k writes':>10}"
      f"{'read:write':>12}{'budget':>9}")
print("-" * 73)
for st in STATE:
    rw = st[2] / st[3] if st[3] else float("inf")
    print(f"{st[0]:>22}{st[1]:>10.1f}{st[2]:>10.1f}{st[3]:>10.1f}"
          f"{rw:>12.2f}{st[6]:>8.0f}ms")

print()
print()
print("Monthly cost in each store. A dash means the store cannot serve it --")
print("wrong access pattern, no transactions, or too slow for the budget.")
print()
print(f"{'state':>22}" + "".join(f"{s[0][:14]:>16}" for s in STORES))
print("-" * 86)
costs = {}
for st in STATE:
    row = {}
    cells = ""
    for store in STORES:
        c = cost(st, store)
        row[store[0]] = c
        cells += f"{('--' if c is None else '%.0f' % c):>16}"
    costs[st[0]] = row
    print(f"{st[0]:>22}{cells}")

print()
print()
print("Cheapest feasible store for each, against the default of keeping it in")
print("the primary database.")
print()
print(f"{'state':>22}{'by access shape':>18}{'by default':>18}"
      f"{'cost of default':>17}")
print("-" * 76)
total_best = 0.0
total_naive = 0.0
picks = {}
for st in STATE:
    feasible = {k: v for k, v in costs[st[0]].items() if v is not None}
    best = min(feasible, key=lambda k: feasible[k])
    nv = default_store(st)
    nvc = costs[st[0]].get(nv)
    if nvc is None:
        # The default store cannot serve this state at all; fall back to the
        # cheapest feasible one and mark it.
        nvc = feasible[best]
        nv = nv + " (X)"
    picks[st[0]] = (best, feasible[best], nv, nvc)
    total_best += feasible[best]
    total_naive += nvc
    print(f"{st[0]:>22}{best:>18}{nv:>18}{nvc - feasible[best]:>17.0f}")

print("-" * 76)
print(f"{'TOTAL':>22}{total_best:>18.0f}{total_naive:>18.0f}"
      f"{total_naive - total_best:>17.0f}")

print()
print()
print("Where the money actually goes, for the two most expensive pieces of state.")
print()
for target in ("prompt cache", "document embeddings"):
    st = [s for s in STATE if s[0] == target][0]
    print(f"{target}:")
    print(f"{'store':>19}{'storage':>11}{'reads':>11}{'writes':>11}{'total':>11}")
    print("  " + "-" * 61)
    for store in STORES:
        c = cost(st, store)
        if c is None:
            continue
        print(f"{store[0]:>19}{st[1] * store[1]:>11.0f}{st[2] * store[2]:>11.0f}"
              f"{st[3] * store[3]:>11.0f}{c:>11.0f}")
    print()

print(f"""
The cost table is what happens when access shape is priced instead of assumed, and
the three rows where it disagrees with the default are the interesting ones.

**The prompt cache is the expensive mistake.** At
{[t for t in STATE if t[0] == 'prompt cache'][0][2]:.0f}k reads and
{[t for t in STATE if t[0] == 'prompt cache'][0][3]:.0f}k writes a month against only
{[t for t in STATE if t[0] == 'prompt cache'][0][1]:.0f} GB, it costs
{costs['prompt cache']['relational db']:.0f} a month in the database and
{costs['prompt cache']['key-value cache']:.0f} in a cache --
**{costs['prompt cache']['relational db'] / costs['prompt cache']['key-value cache']:.0f}
times more** for the identical data.

The reason is worth stating as a rule, because it is the one people get backwards. A
key-value cache is the most expensive storage in the table at
{STORES[2][1]:.2f} per GB -- {STORES[2][1] / STORES[3][1]:.0f} times object storage --
and the cheapest access at {STORES[2][2]:.3f} per thousand reads. **A cache is not
expensive storage; it is cheap access sold with expensive storage attached.** It wins
whenever the read count is large relative to the size, and the prompt cache is read
{[t for t in STATE if t[0] == 'prompt cache'][0][2] / [t for t in STATE if t[0] == 'prompt cache'][0][1]:.0f}
thousand times per gigabyte per month.

**Document originals invert it exactly.**
{[t for t in STATE if t[0] == 'document originals'][0][1]:.0f} GB read only
{[t for t in STATE if t[0] == 'document originals'][0][2]:.0f}k times a month is
large-and-cold, and object storage serves it for
{costs['document originals']['object storage']:.0f} against the database's
{costs['document originals']['relational db']:.0f} --
{costs['document originals']['relational db'] / costs['document originals']['object storage']:.0f}
times cheaper, on the same argument running the other way.

**And chat transcripts are the row where the default is right.** They are large
enough to tempt an object-storage migration and read often enough that it would cost
more: {costs['chat transcripts']['relational db']:.0f} in the database against
{costs['chat transcripts']['object storage']:.0f} in object storage. A rule that
moved everything large out of the database would get this one wrong by
{costs['chat transcripts']['object storage'] - costs['chat transcripts']['relational db']:.0f}
a month, which is why the decision needs the access shape rather than a size
threshold.

Totalling the columns gives the chapter's number. Placing all seven by access shape
costs {total_best:.0f} a month; leaving everything in the primary database except the
embeddings costs {total_naive:.0f} -- **{total_naive / total_best:.1f} times more**
(eq:access-shape-decides-the-store), for identical data, identical durability, and
identical query results.

Two of the seven rows account for essentially all of it.
{(costs['prompt cache']['relational db'] - costs['prompt cache']['key-value cache'] + costs['document originals']['relational db'] - costs['document originals']['object storage']) / (total_naive - total_best):.0%}
of the overpayment is the prompt cache and the document originals, which is the
useful operational form of the result: **you do not need to reclassify your whole
storage layer, you need to find the two pieces of state whose access shape is most
extreme.**

The general rule the table encodes is simple enough to apply without arithmetic.
Storage cost is dominated by whichever of size and access rate is larger relative to
the store's pricing. Large-and-cold belongs in object storage almost regardless of
what it contains; small-and-hot belongs in a cache almost regardless of what it
contains; and the middle is where transactional and similarity requirements actually
decide, because only there is the cost difference small enough for a capability to be
worth paying for.

That is why sorting state by what it IS fails in the specific way it does. The two
dimensions that dominate the bill are both properties of how it is USED, and neither
is visible in the name.""")
```

## 9. Practical Example

Here are four stores, priced separately for size and for access:

```
            store   $/GB-mo   $/1k rd   $/1k wr   latency  similarity   txns
----------------------------------------------------------------------------
    relational db     0.230     0.180     0.900      3.0ms          no    yes
     vector store     0.850     0.400     2.200     12.0ms         yes     no
  key-value cache     3.400     0.012     0.030      0.4ms          no     no
   object storage     0.021     0.420     5.400     95.0ms          no     no
```

The cache costs **162×** what object storage costs per gigabyte, yet only **1/35th** as much
per thousand reads. That spread is the whole chapter in one row. In plain words: the cache
is the priciest place to keep data and the cheapest place to read it.

Now price the seven pieces of state:

```
                 state   relational db    vector store  key-value cach  object storage
--------------------------------------------------------------------------------------
      chat transcripts             843            2315            3219            3527
   document embeddings              --            1898              --              --
    document originals            1491            5484           21761             218
         user profiles            1711              --              --              --
          prompt cache           12879              --             714              --
   tool call audit log            1746              --              --              --
       eval label sets               9              --              --              --
```

Compare this with the default of leaving everything in the main database:

```
                 state   by access shape        by default  cost of default
----------------------------------------------------------------------------
      chat transcripts     relational db     relational db                0
   document embeddings      vector store      vector store                0
    document originals    object storage     relational db             1273
         user profiles     relational db     relational db                0
          prompt cache   key-value cache     relational db            12165
   tool call audit log     relational db     relational db                0
       eval label sets     relational db     relational db                0
----------------------------------------------------------------------------
                 TOTAL              7139             20576            13437
```

Placing by access shape costs **7139**. The default costs **20576**, which is **2.9×** more
({{eq:access-shape-decides-the-store}}). You get identical data, identical durability, and
identical query results for nearly three times the money.

**All of the overpayment comes from two rows.** The prompt cache is 38 GB read 26 million
times a month. It costs **12879** in the database against **714** in a cache, so **18×**
more ({{eq:cache-is-cheap-access-not-cheap-storage}}). Document originals are 6400 GB read
45 thousand times. They cost **1491** in the database against **218** in object storage, so
**7×** more, by the same argument run the other way.

And chat transcripts are the row where the default is right: **843** in the database
against **3527** in object storage. A rule that moved everything large out of the database
would get this one wrong by 2684 a month. That is why the decision needs the access shape,
not a size cut-off.

The second listing turns to the same fact stored several times over.

```python {tier=A name=by2}
"""Every derived copy of a fact is another chance for the system to contradict itself.

An AI system stores the same fact several times over. The source document sits in
object storage; a chunked copy sits in a vector index; an extracted summary sits in a
database; a cached answer quoting it sits in a cache. Each is derived from the last
and each updates on its own schedule.

When the underlying fact changes, those copies converge at different times. During
the gap the system can retrieve one version and quote another
(eq:derived-copies-multiply-contradiction).

The window in which that is possible is E[max lag] - E[min lag] across the copies.
Since the source itself is never stale, that window is set by the DEEPEST copy --
which makes pipeline depth, not pipeline speed, the parameter that matters.
"""
import math

# Derived representations, in dependency order. Each is rebuilt from the one
# above it. (name, mean lag in minutes after the source changes, lag std dev)
PIPELINE = [
    ("source document",      0.0,   0.0),
    ("extracted text",       4.0,   3.0),
    ("chunk embeddings",    22.0,  26.0),
    ("summary row",         35.0,  40.0),
    ("cached answer",      110.0, 210.0),
]
CHANGE_PER_DAY = 3.2       # how often a given fact changes
QUERIES_PER_DAY = 900.0    # queries touching that fact
MINUTES = 1440.0
GRID = [i * 0.5 for i in range(0, 4801)]      # 0 to 2400 minutes


def cdf(t, mean, sd):
    """P(lag <= t) for a lognormal lag with the given mean and standard deviation.

    Lognormal because a rebuild lag is non-negative and right-skewed: it is
    usually near its typical value and occasionally much longer.
    """
    if mean <= 0.0:
        return 1.0
    if t <= 0.0:
        return 0.0
    if sd <= 0.0:
        return 1.0 if t >= mean else 0.0
    var = math.log(1.0 + (sd * sd) / (mean * mean))
    mu = math.log(mean) - var / 2.0
    return 0.5 * (1.0 + math.erf((math.log(t) - mu) / (math.sqrt(var) * math.sqrt(2.0))))


def disagreement_window(copies):
    """E[max lag] - E[min lag]: the expected minutes, after each change, during
    which at least one copy has caught up and at least one has not."""
    if len(copies) < 2:
        return 0.0
    step = GRID[1] - GRID[0]
    e_max = 0.0
    e_min = 0.0
    for t in GRID:
        all_done = 1.0
        none_done = 1.0
        for _, m, s in copies:
            f = cdf(t, m, s)
            all_done *= f
            none_done *= (1.0 - f)
        e_max += (1.0 - all_done) * step      # E[max] = integral of P(max > t)
        e_min += none_done * step             # E[min] = integral of P(min > t)
    return e_max - e_min


def contradiction_rate(copies):
    """P(a random query lands inside a disagreement window)."""
    w = disagreement_window(copies)
    return min(1.0, w * CHANGE_PER_DAY / MINUTES)


print("A fact, stored five times over. Each copy is rebuilt from the one above.")
print()
print(f"{'representation':>20}{'mean lag':>12}{'std dev':>10}"
      f"{'spread ratio':>15}")
print("-" * 57)
for name, m, sp in PIPELINE:
    ratio = sp / m if m else 0.0
    print(f"{name:>20}{m:>10.0f}m{sp:>9.0f}m{ratio:>15.2f}")

print()
print()
print("Contradiction rate as copies are added, one at a time. The window is")
print("E[slowest copy] - E[fastest copy] after each change to the fact.")
print()
print(f"{'copies kept':>13}{'deepest copy':>20}{'window':>11}"
      f"{'contradiction':>16}{'queries/day':>14}")
print("-" * 74)
rates = {}
for i in range(2, len(PIPELINE) + 1):
    sub = PIPELINE[:i]
    w = disagreement_window(sub)
    r = contradiction_rate(sub)
    rates[i] = (r, w)
    print(f"{i:>13}{sub[-1][0]:>20}{w:>10.0f}m{r:>16.2%}"
          f"{r * QUERIES_PER_DAY:>14.0f}")

print()
print()
print("Now hold the number of copies at five and vary how fast the fact changes.")
print("This is the parameter a product decision moves without noticing.")
print()
print(f"{'changes/day':>13}{'contradiction rate':>21}{'queries/day affected':>22}")
print("-" * 56)
byrate = {}
BASE_WINDOW = disagreement_window(PIPELINE)
for cpd in (0.2, 1.0, 3.2, 12.0, 48.0):
    r = min(1.0, BASE_WINDOW * cpd / MINUTES)
    byrate[cpd] = r
    print(f"{cpd:>13.1f}{r:>21.2%}{r * QUERIES_PER_DAY:>22.0f}")

print()
print()
print("Three ways to attack the window: speed up every stage, tighten the")
print("variance, or synchronise everything onto one schedule.")
print()
print(f"{'strategy':>36}{'worst lag':>12}{'window':>10}{'contradiction':>16}")
print("-" * 74)


def variant(scale_mean, scale_sd):
    return [(n, m * scale_mean, s * scale_sd) for n, m, s in PIPELINE]


OPTIONS = [
    ("as built",                             1.00, 1.00),
    ("all lags halved",                      0.50, 0.50),
    ("all lags quartered",                   0.25, 0.25),
    ("variance halved, means unchanged",     1.00, 0.50),
    ("variance quartered, means unchanged",  1.00, 0.25),
    ("all copies on one 110m schedule",      0.00, 0.00),
]
res = {}
for label, sm, ss in OPTIONS:
    if label.startswith("all copies on one"):
        v = [(n, 0.0 if m == 0 else 110.0, 0.0) for n, m, s in PIPELINE]
    else:
        v = variant(sm, ss)
    r = contradiction_rate(v)
    w = disagreement_window(v)
    worst = max(m for _, m, _ in v)
    res[label] = (r, worst, w)
    print(f"{label:>36}{worst:>10.0f}m{w:>9.0f}m{r:>16.2%}")

print()
print()
print("And the structural alternative: stop deriving. Serve the deep copies from")
print("the shallow ones at query time instead of materialising them.")
print()
print(f"{'design':>32}{'copies':>9}{'contradiction':>16}{'read cost':>12}")
print("-" * 69)
struct = {}
for label, keep, extra in (
        ("materialise all five",        5, 1.00),
        ("materialise four",            4, 1.35),
        ("materialise three",           3, 1.90),
        ("materialise two",             2, 3.10),
        ("source of truth only",        1, 6.40)):
    r = contradiction_rate(PIPELINE[:keep]) if keep >= 2 else 0.0
    struct[keep] = (r, extra)
    print(f"{label:>32}{keep:>9}{r:>16.2%}{extra:>11.2f}x")

print(f"""
The pipeline table looks unremarkable. Every lag is a number somebody chose
deliberately, and the slowest is under two hours. No individual row is alarming.

The second table is what those rows compose into. Two representations disagree for
{rates[2][1]:.0f} minutes after each change, giving a contradiction rate of
{rates[2][0]:.2%}. Five representations disagree for {rates[5][1]:.0f} minutes,
giving {rates[5][0]:.2%} (eq:derived-copies-multiply-contradiction) -- at
{QUERIES_PER_DAY:.0f} queries a day, {rates[5][0] * QUERIES_PER_DAY:.0f} queries
where the system can retrieve one version of a fact and quote another.

Look at where the growth comes from. Adding the cached answer -- ONE copy -- takes
the window from {rates[4][1]:.0f} minutes to {rates[5][1]:.0f}, nearly tripling it,
while adding the summary row before it added only
{rates[4][1] - rates[3][1]:.0f}. The window is the distance from the fastest copy to
the slowest, the source is never stale, and so **the deepest copy sets the window
almost single-handedly.**

**Nothing in any store's monitoring shows this.** Every store is healthy, every write
succeeded, every read returned exactly what it held. The inconsistency exists only
BETWEEN the stores, which is precisely where nobody is looking -- the same gap
ch:sd-architecture identified for semantic failure, relocated to the storage layer.

The change-rate table is why this is a product problem rather than an infrastructure
one. At {0.2:.1f} changes per day the contradiction rate is {byrate[0.2]:.2%}; at
{48.0:.0f} it is {byrate[48.0]:.2%}. A feature that makes documents editable, or a
migration that starts syncing an upstream system hourly, moves this parameter by an
order of magnitude with no storage change at all and no review that would catch it.

The strategy table is where the intuition carried over from ch:sd-async breaks, and
the break is worth being precise about. There, variance did the damage and reducing
the mean barely helped. Here it is the other way round: halving every lag and its
variance takes contradiction from {res['as built'][0]:.2%} to
{res['all lags halved'][0]:.2%}, while halving the variance alone reaches only
{res['variance halved, means unchanged'][0]:.2%} and quartering it
{res['variance quartered, means unchanged'][0]:.2%}.

Synchronising is worth even less. Putting every derived copy on one
{110.0:.0f}-minute schedule gives {res['all copies on one 110m schedule'][0]:.2%} --
almost no improvement -- and the reason is the one thing the two chapters do share.
A queue's wait depends on the spread of service times because every job is compared
against every other. **A staleness window is measured against the source, and the
source is instant.** You cannot synchronise a derived copy to a thing that was never
late; there is no schedule slow enough to close a gap whose other end is zero.

So the lever here is neither speed nor synchronisation. It is DEPTH, and the last
table prices it. Dropping the cached answer -- the single deepest copy -- takes
contradiction from {struct[5][0]:.2%} to {struct[4][0]:.2%}, better than halving
every lag in the pipeline achieved, and it costs {struct[4][1]:.2f} times the read
cost rather than an infrastructure project. Dropping to three copies reaches
{struct[3][0]:.2%} at {struct[3][1]:.2f} times.

**Removing one derived copy beat making the entire pipeline twice as fast.** That is
the chapter's practical result, and it inverts the usual response, which is to keep
every materialisation and buy freshness with engineering.

It is worth naming what a materialised derived copy actually is, because the name
makes the decision obvious. **It is a cache** -- precomputed output kept because
recomputing is expensive -- and every cache over a changing source is a bet that
staleness costs less than recomputation. Here the bet is made implicitly, once, by
whoever built the pipeline, and it is never revisited when the change rate moves,
which eq:cache-threshold-is-an-error-cost-decision says is exactly when it should
be.""")
```

Here are five derived versions, each rebuilt from the one above:

```
      representation    mean lag   std dev   spread ratio
---------------------------------------------------------
     source document         0m        0m           0.00
      extracted text         4m        3m           0.75
    chunk embeddings        22m       26m           1.18
         summary row        35m       40m           1.14
       cached answer       110m      210m           1.91
```

No single row looks alarming. Here is what they add up to:

```
  copies kept        deepest copy     window   contradiction   queries/day
--------------------------------------------------------------------------
            2      extracted text         4m           0.94%             9
            3    chunk embeddings        23m           5.01%            45
            4         summary row        43m           9.64%            87
            5       cached answer       123m          27.36%           246
```

Five copies contradict each other on **27.36%** of queries. That is **246** queries a day
where the system can retrieve one version of a fact and quote another
({{eq:derived-copies-multiply-contradiction}}). Adding the cached answer alone took the
window from 43 to **123** minutes, nearly tripling it.

**Nothing in any store's monitoring shows this.** Every store is healthy, every write
succeeded, and every read returned exactly what it held. The inconsistency exists only
*between* the stores.

```mermaid {#fig:derived caption="The contradiction window runs from the source, which is never stale, to the deepest materialised copy. Synchronising the derived copies cannot close a gap whose other end is fixed at zero; removing the deepest copy can."}
flowchart LR
  S["source document<br/>lag 0"] --> A["extracted text<br/>4m"]
  A --> B["chunk embeddings<br/>22m"]
  B --> C["summary row<br/>35m"]
  C --> D["cached answer<br/>110m"]
  S -.->|"window = 123m"| D
```

Here are three ways to attack it:

```
                            strategy   worst lag    window   contradiction
--------------------------------------------------------------------------
                            as built       110m      123m          27.36%
                     all lags halved        55m       62m          13.81%
                  all lags quartered        28m       31m           6.94%
    variance halved, means unchanged       110m      114m          25.32%
 variance quartered, means unchanged       110m      110m          24.54%
     all copies on one 110m schedule       110m      110m          24.44%
```

Halving every lag and its variance gets you to **13.81%**. Halving the variance alone gets
you only to **25.32%**. Synchronising every copy onto one schedule gets you to **24.44%**,
which is almost nothing. **You cannot synchronise a derived copy to a source that was never
late.**

This is where the intuition from {{ch:sd-async}} breaks, and the break is worth studying.
There, the spread did the damage, because a queue compares every job with every other.
Here, the window is measured against a fixed zero, so the *extreme value* does the damage.
Both chapters say "not the mean," and they mean different things by it.

The lever is depth:

```
                          design   copies   contradiction   read cost
---------------------------------------------------------------------
            materialise all five        5          27.36%       1.00x
                materialise four        4           9.64%       1.35x
               materialise three        3           5.01%       1.90x
                 materialise two        2           0.94%       3.10x
            source of truth only        1           0.00%       6.40x
```

Dropping the single deepest copy takes contradiction from **27.36%** to **9.64%**, at
**1.35×** the read cost. That is **better than halving every lag in the pipeline
achieved**. And it is a configuration change, not an infrastructure project
({{eq:depth-beats-speed-for-staleness}}).

## 10. Production Considerations

Work out reads per gigabyte and writes per gigabyte for every piece of state you hold. It is
one query against your billing data plus a list of sizes, and it takes an afternoon. By
{{eq:cache-is-cheap-access-not-cheap-storage}}, it is enough to find every misplacement
worth fixing.

Look at the two extremes first. The overpayment gathers in whatever is smallest and hottest,
and in whatever is largest and coldest. The middle of the range is rarely worth moving.

List the derived copies of a fact openly, as a diagram, and write an estimated lag on each
arrow. Most teams have never written this down, and they are surprised by the count. Five is
common, and eight is not rare.

Treat the deepest copy as the one that has to justify itself. It sets the contradiction
window almost by itself. It is usually the one added most recently, with the least thought,
by someone who needed a quick win on speed.

Alert on the *window*, not on the lag of each pipeline step. A lag alarm fires when one step
is slow. The window is what decides whether users see contradictions, and no per-step alarm
computes it.

Label each derived copy with the source revision (version number) it was built from, and
check that revision when you read it. This does not close the window, but it makes
contradictions detectable. It turns an invisible failure into one you can log. That is the
storage layer's version of the second instrument from {{ch:sd-architecture}}.

Look at placement again after any change in how often facts change. A feature that makes
documents editable moves the contradiction rate by an order of magnitude, with no storage
change and no review that would catch it.

## 11. Common Mistakes

**Sorting state by what it is.** The two things that dominate the bill are both about how
it is used.

**Treating a cache as expensive.** It is expensive storage and cheap access. Whether it is
expensive overall depends entirely on reads per gigabyte.

**Using a size cut-off to decide on object storage.** Chat transcripts are large and still
belong in the database. The cut-off has to be on the ratio.

**Making the pipeline faster to fix staleness.** This works, in a straight line, at high
cost. Removing one copy beats it.

**Synchronising derived copies.** This cannot close a window whose other end is zero.

**Adding a materialised copy for speed without pricing the staleness.** This is how the
deepest copy usually arrives.

## 12. Failure Modes

**Silent contradiction.** The system retrieves one version and quotes another. Both stores
report success, and no dashboard moves.

**Change-rate drift.** A product change makes facts change more often. The contradiction
rate rises with it, and there is no deployment to link it to.

**Index rebuild starvation.** Under constant heavy writing, the vector index rebuild never
finishes. Its lag grows without limit and quietly becomes the deepest copy.

**Cost inversion after growth.** A piece of state that was placed correctly at one size
becomes misplaced as its ratio of access to size changes. Nothing checks it again.

**Orphaned derived state.** A copy whose user was removed is still kept up to date. It pays
write costs and widens the contradiction window for no benefit.

## 13. Alternatives

**One store for everything.** This is simple to run. At small scale, where the absolute
amounts are tiny, the **2.9×** premium is sometimes worth paying. It stops being worth it
exactly when someone notices the bill.

**Compute everything when it is read.** This gives zero contradiction, at **6.4×** the read
cost in the listing's model. It is the right choice for low-traffic, high-stakes parts of a
product. That is the high-$\lambda$ case of {{eq:cache-threshold-is-an-error-cost-decision}}
showing up in the storage layer.

**Event-based invalidation.** Send each change out as an event, so every derived copy is
marked out of date at once instead of rebuilding on a timer. This shrinks the window to the
time it takes the event to spread. The cost is a delivery guarantee that you then have to
run and maintain.

**Read-through with a revision check.** Serve the stored copy, but check its source
revision first. If it does not match, recompute. This puts a limit on contradiction at the
cost of one check per read, and it works well together with
{{eq:depth-beats-speed-for-staleness}}.

**Tiered storage with automatic migration.** Let the store move data between hot and cold
tiers based on how often it is actually used. This captures much of
{{eq:access-shape-decides-the-store}} automatically. It captures none of the reasoning
about capabilities.

## 14. Evaluation

Report the cost of each piece of state, not the cost of each store. A bill per store cannot
show that one item inside it is in the wrong place, and that is exactly the finding you
want.

Measure the contradiction window directly, by tracking source revisions through the chain of
copies. Estimating it from configured lags is a starting point. Measuring it catches the
rebuild that quietly stopped finishing.

Track the depth of the chain as an architecture metric, next to the testable share from
{{ch:sd-architecture}}. Both are counts that predict a type of failure, and neither appears
on any default dashboard.

Take a sample of derived copies and compare them with freshly recomputed ones. The rate of
disagreement in that sample is the ground truth for
{{eq:derived-copies-multiply-contradiction}}, and it needs no labels.

Judge placement decisions by the access ratios, not by absolute cost. Absolute cost changes
with scale. The ratios are what decide the right store.

## 15. Advanced Concepts

The independence assumption in {{eq:derived-copies-multiply-contradiction}} is optimistic,
and in a useful direction. Real chains of copies are *sequential*: the summary cannot be
rebuilt until the extraction has been. So the lags are positively correlated, and
$\max_k L_k$ is closer to $\sum_k \ell_k$ than the independent model suggests. In plain
words: when each step waits for the one before, the delays add up. Sequential dependency
makes depth matter even more than {{eq:depth-beats-speed-for-staleness}} shows, because
each step's lag adds on rather than competing to be the maximum.

Every materialised derived copy is a cache. Seeing that means the arithmetic of
{{ch:sd-routing-caching}} applies directly. There, the threshold question was about
similarity. Here, it is about how much staleness you can accept. But
{{eq:cache-threshold-is-an-error-cost-decision}} has the same form. The best choice depends
on what a wrong answer costs in that part of the product, not on the pipeline itself. A
summary shown in a list view and a summary quoted in a price quote deserve different chain
depths. Almost no system treats them differently.

There is a subtle point about how to weigh contradictions, which the model deliberately
ignores. It counts a query as contradictory whenever any two copies disagree. But not every
disagreement reaches the user. A query that retrieves a stale chunk and never looks at the
summary row is not affected by their difference. So the contradiction rate you can actually
observe is lower than {{eq:derived-copies-multiply-contradiction}} suggests. It is lower by
a factor equal to the chance that a single query really touches two copies that disagree.
That factor can be measured. It is a property of the *query plan* (which stores a query
reads), not of the storage, and it varies hugely between systems. An answer that quotes a
cached summary next to freshly retrieved chunks touches two copies on every request. A
system that reads exactly one version per query touches two on none. **The count of derived
copies sets an upper limit on the problem; the query plan decides how much of that limit is
reached.** So a system can lower its risk by reading fewer versions per query, without
removing any of them.

The placement problem in {{eq:access-shape-decides-the-store}} was solved one item at a
time. That is correct only because, in this model, the stores have no shared capacity
limit. With reserved capacity, minimum spending commitments, or a fixed cache size,
placement becomes a *knapsack problem*: fitting the most value into a limited space. Then
the greedy one-item-at-a-time choice is no longer the best. It is still a good starting
point, though, since the two extreme items dominate the total.

## 16. Connection to Previous Chapters

{{eq:semantic-failure-has-no-instrument}} from {{ch:sd-architecture}} predicted failures that
no instrument catches. {{eq:derived-copies-multiply-contradiction}} is one that lives
between instruments rather than underneath them. That is why it is harder to add a detector
for it later.

{{eq:variance-not-mean-drives-wait}} from {{ch:sd-async}} is the useful contrast. Spread
dominates a queue, the extreme value dominates a staleness window, and mixing the two up
leads you to buy the wrong fix.

{{eq:cache-threshold-is-an-error-cost-decision}} from {{ch:sd-routing-caching}} governs every
decision here about storing a copy, once you see derived copies as caches.

{{eq:scale-buys-redundancy-not-coverage}} from {{ch:sd-retrieval-agents}} interacts with
index rebuild timing. A corpus growing fast enough to change coverage is also growing fast
enough to make the rebuild lag the deepest copy.

## 17. Exercises

1. Work out the reads-per-gigabyte threshold at which the cache beats the database, using
   the listing's prices. Which of the seven items pass it?

2. Add a fifth store: a columnar analytics warehouse, which is cheap per gigabyte and
   expensive for reading single items. Find which items move.

3. Change the second listing so the lags are sequential rather than independent. How much
   worse does the window get?

4. Given a stated cost for each contradiction, find the read-cost multiplier at which
   storing four copies beats storing three.

5. Draw the derived copies in a system you work on. How many are there, and which is the
   deepest?

## 18. Interview Questions

1. Why is a key-value cache both the most and the least expensive storage in a typical
   system?

2. Our chat transcripts are 940 GB. Should they move to object storage?

3. The system sometimes cites a version of a document that does not match the summary it
   shows. Where do you look, and what would have caught it?

4. Why does putting every derived copy on one schedule barely reduce contradictions?

5. Both {{ch:sd-async}} and this chapter say the mean is the wrong statistic. Do they mean
   the same thing?

## 19. Research Questions

1. Can you estimate the contradiction window from monitoring data alone, without tracking
   source revisions through every derived copy?

2. How should you express chain depth as a cost, so you can optimise it together with
   storage placement rather than afterwards?

3. In modern ANN indexes, how does the loss of recall from adding items one by one really
   grow with the amount of writing? What rebuild interval does that imply?

4. Is there a principled way to set how much staleness each part of a product can accept,
   similar to the per-part error cost in {{ch:sd-routing-caching}}?

## 20. Chapter Summary

Storage placement is decided by access shape, not by data type. Cost is
$g\gamma + r\rho + w\omega$ ({{eq:access-shape-decides-the-store}}), so the crossover points
depend on reads and writes *per gigabyte*. Pricing seven realistic pieces of state,
placement by access shape costs **7139** a month. The default of leaving everything in the
main database costs **20576**, which is **2.9×** as much. All of the overpayment sits in two
items.

A cache is not expensive storage; it is cheap access sold with expensive storage attached
({{eq:cache-is-cheap-access-not-cheap-storage}}). That is why a 38 GB prompt cache read 26
million times costs **18×** more in a database. And 6400 GB of document originals read 45
thousand times costs **7×** more there too.

The same fact is stored in several derived forms, and they catch up at different times.
Five copies contradict each other on **27.36%** of queries
({{eq:derived-copies-multiply-contradiction}}). Every store reports perfect health, because
the inconsistency exists only between them.

The window runs from a source that is never stale to the deepest copy. So synchronisation is
nearly useless (**24.44%**), and halving every lag helps only in a straight line
(**13.81%**). Removing the single deepest copy reaches **9.64%** at **1.35×** the read cost
({{eq:depth-beats-speed-for-staleness}}).

Both halves of the chapter reward the same move: counting something nobody counts. Reads per
gigabyte is not on any storage dashboard. Chain depth is not on any architecture diagram. Yet
each one predicts a large and specific cost that the numbers teams do track cannot see at
all.

Carry forward: **place state by reads per gigabyte**, and **shorten the chain of copies
before speeding it up**.

## 21. Further Reading

- {{cite:malkov2020hnsw}}: HNSW. Explains why vector-store storage is priced like memory.
- {{cite:johnson2019faiss}}: similarity search over billions of items, and how indexes are
  rebuilt.
- {{cite:guo2020scann}}: anisotropic quantisation. Shows the trade between storage and
  recall inside the index.
- {{cite:kwon2023pagedattention}}: KV cache management, which creates the small, hot state
  this chapter places.
