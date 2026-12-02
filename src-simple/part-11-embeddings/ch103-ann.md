---
id: emb-ann
number: 103
part: XI
tier: full
status: draft
requires: [emb-similarity, emb-vector-db, math-norms, ml-clustering,
           emb-what-they-are]
provides: [approximate-nearest-neighbour, recall-qps-frontier, proximity-graph,
           hnsw-parameters, inverted-file-index, product-quantization,
           asymmetric-distance-computation, anisotropic-quantization,
           locality-sensitive-hashing, ann-rerank-cascade]
citations: [malkov2020hnsw, malkov2014nsw, jegou2011pq, johnson2019faiss,
            guo2020scann, indyk1998lsh, aumuller2020annbench, beyer1999nn]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Build two kinds of index from scratch: a *proximity-graph index* (vectors linked
  to their near neighbours) and a *product quantizer* (a way to squeeze each vector
  into a short code).
- Read and report a *recall/QPS frontier*. That is the full curve of accuracy
  against speed (queries per second), not a single operating point.
- Explain what HNSW's $M$ and $\text{ef}$
  really control, and choose them from your requirements.
- Derive why *asymmetric* distance computation beats *symmetric*, and measure the
  gap.
- Explain ScaNN's *anisotropic* insight (treating errors in different directions
  differently), and why it applies far beyond ANN.
- Combine a compressed index with exact *reranking* (rescoring the best candidates
  with the full vectors). This is how every large deployment really works.

## 2. Why This Matters

{{ch:emb-similarity}} showed that exact nearest-neighbour search makes sense for
learned embeddings. But exact search costs $O(Nd)$ per query: you compare the query
with every one of N vectors, each with d numbers. With a
hundred million 768-dimensional vectors, that is 300 GFLOPs (billion arithmetic
operations). That is about a second of a modern CPU core, for one query.

Approximation is what turns vector search from a research demo into a product. And
the trade is unusually good. {{sec:9-practical-example}} reaches 99.4%
recall while examining only 3.8% of the corpus. That is a 26× speedup. **That ratio,
near-exact answers for a twenty-sixth of the work, and a 56× speedup if 91%
recall is enough, is the whole reason {{part:12}} exists.** A
retrieval step that costs a second per query cannot sit in front of a language
model. In plain words: you give up less than one answer in a hundred and do the job
twenty-six times faster.

The second reason for this chapter: these are the settings people really tune,
usually by copying a blog post. $M$, $\text{ef}$, $n_{\text{probe}}$,
and the number of PQ subquantizers each control a specific trade-off that you can
work out. Knowing which one to move is the difference between a ten-minute fix and
a week of work.

{{maturity:ESTABLISHED}} Graph indexes, IVF and PQ are stable, well understood
and used everywhere. The open research is in filtered search ({{ch:emb-vector-db}})
and in versions that live on disk, not in the core algorithms.

## 3. Prerequisites

You will use ideas from these chapters:
{{ch:emb-similarity}} for metrics, the *concentration* result (in many dimensions,
all distances start to look alike), and why the inner product is not a true
distance; {{ch:emb-vector-db}} for filtering and the memory
budget; {{ch:ml-clustering}} for $k$-means, which is all there is to IVF and PQ;
{{ch:math-norms}} for the algebra of distances; {{ch:emb-what-they-are}} for why
the vectors look the way they do.

## 4. Intuitive Explanation

There are three families of index. Each gives up something different.

**Graphs give up completeness.** Build a network where each vector links to
some of its near neighbours. To answer a query, start somewhere and keep walking
to whichever neighbour is closer to the query. You examine a few hundred
vectors instead of a hundred million. What you give up is any guarantee that the
walk found the true nearest one. It can get stuck in a *local minimum*: a spot
where no neighbour is closer, even though a better vector exists elsewhere. The
only defence is to keep more candidates alive during the walk.

**Partitions give up coverage.** Group the vectors into clusters. At query time,
search only the few clusters nearest the query. This is cheap and simple. It fails
when the true nearest neighbour sits just across a cluster border. The knob is how
many clusters to search (probe).

**Quantization gives up precision.** Replace each vector with a short code, and
compute distances on the codes. Nothing is skipped, since every vector is still
scored. But every score is approximate. The knob is the code length.

The three **work together rather than compete**. The standard large-scale
setup uses all of them. Partition to narrow the set of candidates. Quantize to make
scoring cheap. Then rerank the survivors with the exact vectors.

### The one framing to keep

Every ANN index is a **cascade**. It has the same design as
{{ch:emb-reranking}}'s retrieve-then-rerank and {{ch:llm-routing}}'s model cascade.
A cheap, rough stage produces candidates. An expensive, precise stage puts them in
order. This is the fourth time the pattern appears in the book. By now you should
recognise it on sight, without working it out again.

{{sec:9-practical-example}} shows why the second stage is not optional. A product
quantizer that compresses 32× returns the true top-10 only 39.1% of the time on its
own. When its top-100 is rescored with exact vectors, that becomes 92.0% of the
time. At 64× compression, 22.4% becomes 71.6%. **The compression is a candidate
generator, not an answer.**

## 5. Formal Explanation

### 5.1 What "approximate" means

Take a query $q$, a corpus $\mathcal{D}$ (the whole collection), and the true
top-$k$ set $T_k(q)$. An index returns its own guess, $\hat{T}_k(q)$. The quality
measure is

$$ \text{recall@}k = \frac{|\hat{T}_k(q) \cap T_k(q)|}{k} $$ (eq:ann-recall)

In plain words: of the k true nearest neighbours, what share did the index find?

**This is not retrieval quality.** {{ch:emb-what-they-are}} drew this line, and it
matters most here. {{eq:ann-recall}} measures how faithfully the index copies *exact
search over the same embedding*. So an index with 100% recall over a bad embedding
finds the wrong documents perfectly. Index recall measures one component, not the
whole system.

An ANN result is a *curve*, not a number ({{cite:aumuller2020annbench}}):

$$ \mathcal{F} = \big\{\,(\text{recall}(\theta),\ \text{throughput}(\theta))\ :\ \theta \in \Theta\,\big\} $$ (eq:recall-qps-frontier)

Here the curve runs over all the settings of the index's parameters $\theta$.
Reporting a single point means nothing, because any index can reach any recall by
working harder. **The question is always: at your required recall, what does it
cost?**

### 5.2 Proximity graphs

Here is the observation from {{cite:malkov2014nsw}}. Build a graph by inserting
points one at a time. Connect each new point to the $M$ nearest points already
inserted. Early points have few others to choose from, so their links are *long*.
Later points find close neighbours, so their links are short. The result has the
*small-world* property: long links for rough navigation and short links for
precision. In plain words: like flights between cities plus local streets within
them. This comes from the order of insertion alone, with no extra design.

Search is *greedy best-first* with a candidate list of size $\text{ef}$. You always
expand the most promising candidate next:

$$ \text{visit } u^{*} = \argmin_{u \in C} d(q, u), \quad C \leftarrow C \cup \mathcal{N}(u^{*}), \quad |C| \leq \text{ef} $$ (eq:greedy-graph-search)

With $\text{ef} = 1$ you have pure hill-climbing, and it gets stuck. A larger
$\text{ef}$ keeps other options alive and escapes local minima, and

$$ \text{recall} \nearrow \text{ and } \text{cost} \nearrow \quad \text{monotonically in ef} $$ (eq:ef-monotone)

This is what makes $\text{ef}$ the *right* knob to turn at run time. It only ever
moves one way (it is *monotone*). It needs no rebuild. And it moves you along
{{eq:recall-qps-frontier}} directly.

{{cite:malkov2020hnsw}} adds a hierarchy of layers. Each point appears in layer
$\ell$ with a probability that shrinks geometrically as the layers go up. Search
goes from the coarse top layer down to the fine bottom layer. This gives

$$ \E[\text{hops}] = O(\log N) $$ (eq:hnsw-complexity)

In plain words: the number of hops grows only with the logarithm of the corpus size,
so a thousand times more data adds only a few more hops.

**There are two parameters with two different lifetimes.** Mixing them up is the
usual mistake:

| Parameter | When | Controls | Changing it |
|---|---|---|---|
| $M$ | build | graph degree, memory, filter robustness | requires a rebuild |
| $\text{ef}_{\text{construction}}$ | build | graph quality | requires a rebuild |
| $\text{ef}$ | query | recall/latency | free, per query |

### 5.3 IVF

IVF stands for *inverted file*. Cluster $\mathcal{D}$ into $n_{\text{list}}$
*Voronoi cells* (regions, each holding the points closest to one centre) using
$k$-means ({{ch:ml-clustering}}). At query time, search the $n_{\text{probe}}$
cells whose centres (centroids) are nearest:

$$ \text{cost} \approx \underbrace{n_{\text{list}} \cdot d}_{\text{centroid scan}} + \underbrace{\frac{n_{\text{probe}}}{n_{\text{list}}} \cdot N \cdot d}_{\text{cell scan}} $$ (eq:ivf-cost)

The first term is checking every centre. The second is scanning the vectors inside
the probed cells. Minimising over $n_{\text{list}}$ gives the standard rule of thumb
$n_{\text{list}} \approx \sqrt{N}$, where both terms are $O(\sqrt{N} d)$.

The failure is built into the design. A true neighbour in a cell you did not probe
is invisible. **This happens exactly for queries near a cell border.** And in high
dimension, most queries are near some border. Raising $n_{\text{probe}}$ is both
the fix and the cost.

IVF's advantage over graphs is not speed. It is that **the partition is
explicit**: you can see which vector is in which cell. So it fits naturally with
splitting by metadata ({{ch:emb-vector-db}}), it makes deletion cheap, and it can
live on disk.

### 5.4 Product quantization

Product quantization (PQ) comes from {{cite:jegou2011pq}}. Split
$x \in \R^d$ into $m$ subvectors, each of dimension $d/m$. Then compress each piece
with its own *codebook*: a list of $2^b$ centroids learned by $k$-means. Each piece
is stored as just the number of its nearest centroid:

$$ x \approx \big[\,c^{(1)}_{i_1},\, c^{(2)}_{i_2},\, \dots,\, c^{(m)}_{i_m}\,\big], \qquad \text{stored as } (i_1,\dots,i_m) $$ (eq:pq-code)

The effective codebook is the *product* of the small ones:
$2^{bm}$ distinct possible vectors from just
$m \cdot 2^b$ stored centroids. With $b=8, m=16$ that is $2^{128}$ from 4,096
centroids. That is the trick. In plain words: like a combination lock, a few dials
with a few positions each give an enormous number of combinations.

Storage falls from $4d$ bytes to $mb/8$:

$$ \text{compression} = \frac{32\,d}{m\,b} $$ (eq:pq-compression)

For $d = 768, m = 96, b = 8$: 32×. Recall {{ch:emb-vector-db}}'s memory equation,
where the vectors outweigh everything else 20-to-1. This compression is the
difference between fitting in RAM and not fitting.

### 5.5 Asymmetric distance computation

This is the subtle and important part. There are two ways to compare a query with
a code:

**Symmetric (SDC).** Compress the query too, and compare code with code. Both sides
are approximate.

**Asymmetric (ADC).** Keep the query exact. First build a table: the score of each
piece of $q$ against every centroid. Then you can score any code with $m$ table
lookups and additions:

$$ \hat{s}_{\text{ADC}}(q, x) = \sum_{j=1}^{m} \big\langle q^{(j)},\, c^{(j)}_{i_j} \big\rangle, \qquad \text{table cost } m \cdot 2^b \cdot \tfrac{d}{m} $$ (eq:adc)

You build the table once per query and reuse it across the whole corpus. So ADC is
**no more expensive than SDC at query time**, and it is strictly more accurate. It
adds compression error on one side instead of two. Roughly:

$$ \E\big[\epsilon^2_{\text{SDC}}\big] \approx 2\,\E\big[\epsilon^2_{\text{ADC}}\big] $$ (eq:adc-vs-sdc)

In plain words: symmetric comparison has about twice the squared error.
**ADC is free accuracy**, and every real implementation uses it.
{{sec:9-practical-example}} measures the gap.

### 5.6 The anisotropic correction

This is {{cite:guo2020scann}}'s insight, and the deepest idea in the chapter.
*Anisotropic* means "not the same in every direction".

$k$-means minimises the *reconstruction error* $\lVert x - \hat{x}\rVert^2$: how far
the compressed vector is from the original. It treats error in every direction the
same. But what you do next with the vector is take an inner product with a query.
Split the error (the *residual*) $r = x - \hat{x}$ into a part along $x$'s own
direction and a part at right angles to it:

$$ r = r_{\parallel} + r_{\perp}, \qquad r_{\parallel} = \frac{\langle r, x\rangle}{\lVert x\rVert^2}\,x $$ (eq:residual-decomposition)

Now think about queries that are *near* $x$. Those are the ones whose ranking you
care about. Such a $q$ points roughly the same way as $x$. So
$\langle q, r_{\perp}\rangle \approx 0$ (the right-angle error barely affects the
score), while $\langle q, r_{\parallel}\rangle$ passes straight through. **The
parallel part of the error spoils the score, and the right-angle part mostly does
not.**

So the objective should weight the two parts differently:

$$ \Loss_{\text{aniso}} = \eta \lVert r_{\parallel}\rVert^2 + \lVert r_{\perp}\rVert^2, \qquad \eta > 1 $$ (eq:anisotropic-loss)

> **IMPORTANT:** The general lesson is worth more than the algorithm.
> **Reconstruction error is the wrong objective whenever the downstream operation
> discards part of the error.** The same argument applies to compressing model
> weights ({{part:14}}), to lossy compression before a classifier, and to any
> approximation that is later used through a projection.

## 6. Mathematical Foundation

### 6.1 Why greedy graph search works at all

Greedy descent on an arbitrary graph has no guarantee. It works here for a reason.
The data has low *intrinsic dimension* ({{ch:emb-similarity}}): although each vector
has hundreds of numbers, the points really lie near a much simpler shape. A
proximity graph over such data behaves like a **navigable small world**. From any
node, the neighbours cover a range of distances, short and long. So each hop cuts
the distance to the target by at least a constant factor:

$$ d(u_{t+1}, q) \leq \alpha \, d(u_t, q), \quad \alpha < 1 \;\Longrightarrow\; t = O(\log N) \text{ hops} $$ (eq:contraction)

In plain words: if every hop at least halves (say) the remaining distance, you
arrive in a number of hops that grows only with the logarithm of N.

{{eq:contraction}} fails in two cases. One is when every neighbour is close by, so
there is no rough navigation. The other is when the intrinsic dimension is so high
that {{cite:beyer1999nn}}'s concentration makes "closer" meaningless. **Both failures
are properties of the data, not the index.** That is why an ANN index that works on
one embedding can do badly on another with exactly the same dimension.

### 6.2 What $\text{ef}$ buys

Greedy search fails by stopping at a local minimum. If you keep $\text{ef}$
candidates, you fail only if *all* $\text{ef}$ of them are local minima. Suppose
each candidate fails independently with chance $p$:

$$ \Prob[\text{miss}] \approx p^{\,\text{ef}} \quad\Longrightarrow\quad \text{recall} \approx 1 - p^{\,\text{ef}} $$ (eq:ef-recall-model)

Recall approaches 1 geometrically as $\text{ef}$ grows, while cost grows roughly in
a straight line. That is the shape {{sec:9-practical-example}} measures. It also
explains the typical *knee* in the curve. Early increases in $\text{ef}$ buy a lot
of recall cheaply. Later ones do not.

The practical result: **tune $\text{ef}$ to your recall target and stop.**
Past the knee you are paying in a straight line for gains that shrink exponentially.

### 6.3 Composing the cascade

Here is the standard setup of IVF, then PQ, then rerank, with its cost:

$$ \underbrace{n_{\text{list}} d}_{\text{centroids}} + \underbrace{\tfrac{n_{\text{probe}}}{n_{\text{list}}} N m}_{\text{ADC scan}} + \underbrace{R \, d}_{\text{exact rerank}} $$ (eq:ivfpq-cost)

Here $R$ is the rerank depth: how many candidates get rescored exactly. Notice the
middle term costs $m$ per vector rather than
$d$. For $d=768, m=96$ that is an 8× saving on the biggest term. The last
term is tiny for $R \sim 100$.

**The rerank stage is what makes heavy compression safe.** Without it,
PQ's ranking mistakes are the final answer. With it, PQ only has to get the true
answers somewhere into the top $R$. That is a much easier job. It is why real
systems compress harder than any PQ-only recall number would seem to allow.

## 7. Internal Mechanics

```mermaid {#fig:ann-cascade caption="The standard large-scale configuration. Each stage narrows the candidate set and raises the precision of scoring; the exact vectors are read only for the final hundred. This is the same cascade as retrieve-then-rerank and model routing."}
flowchart LR
    Q["query"] --> C1["coarse: probe<br/>n_probe of n_list cells"]
    C1 -->|"~N x n_probe/n_list"| C2["ADC scan over<br/>PQ codes (eq:adc)"]
    C2 -->|"top R ~ 100"| C3["exact rescoring<br/>on full vectors"]
    C3 -->|"top k"| O["results"]
    S[("PQ codes<br/>in RAM")] -.-> C2
    F[("full vectors<br/>on SSD")] -.-> C3
```

### 7.1 Choosing $M$

$M$ sets the graph degree. By {{ch:emb-vector-db}}'s memory equation it costs
about 1% of index size per unit, which is cheap. A higher $M$ gives better recall
at the same $\text{ef}$, slower builds, and, by
{{eq:hnsw-filter-threshold}}, better robustness to filters.

The reason not to set it very high is shrinking returns plus build time, not
memory. **Set $M$ from the strictest filter you must support.** Then check
that recall without filters is good enough. If you do it the other way round, you
get an $M$ that fails under filtering.

### 7.2 The three parameters people confuse

- **$\text{ef}_{\text{construction}}$** is how hard the *builder* searches for
  each new node's neighbours. Higher means a better graph and a slower build, with
  no cost at query time at all.
- **$\text{ef}$** is how hard the *query* searches. You can change it for free.
- **$M$** is the degree. You must rebuild to change it.

A recall problem is almost always fixed by raising $\text{ef}$ first, because it
costs nothing to try.

### 7.3 Training the quantizer

PQ's codebooks are $k$-means centroids. So everything {{ch:ml-clustering}} says
about $k$-means applies, including the parts people forget.

**The training sample must look like the whole corpus.** Suppose the corpus is
ordered by the date documents arrived. Centroids fitted to the first hundred
thousand documents will describe only whatever arrived first. A random sample of
100k–1M vectors is enough; taking the first ones in order is not.

**How you start matters more than how many rounds you run.** Starting with
$k$-means++ or with random data points reaches a usable answer in twenty rounds.
A poor start leaves *dead centroids*: codes that no vector ever uses, which wastes
bits. Count the codes in use after training. Anything below about 95%
use means the starting step failed, not that your data is unusual.

**Each piece (subspace) is trained on its own.** That is exactly the assumption
that OPQ ({{sec:15-advanced-concepts}}) relaxes. Neighbouring dimensions are often
strongly correlated in embeddings, because the model has no reason to make its
output numbers independent. Then the independent split wastes capacity. Rotating
the vectors before splitting wins it back, at no extra cost at query time.

### 7.4 Reading a frontier

{{eq:recall-qps-frontier}} is a curve, and comparing two curves needs a rule. Here
is the rule the field has settled on:

- **Fix a recall target** from the application, and compare throughput *there*. The
  target is usually the recall@$R$ that {{ch:emb-reranking}}'s reranker inherits.
- **Never compare each index at its own best point.** That is how vendor benchmarks
  are built, and why every vendor seems to win.
- **Plot log-throughput against recall.** The interesting region is the high-recall
  end, where throughput falls off a cliff. A linear axis hides that.
- **State the build parameters.** An index tuned at build time for one recall
  region will lose in another. A curve without its $M$ and
  $\text{ef}_{\text{construction}}$ cannot be reproduced.

### 7.5 Where LSH went

{{cite:indyk1998lsh}} is the historical foundation of LSH (*locality-sensitive
hashing*), and in honesty, it lost. LSH uses hash functions where similar vectors
are more likely to land in the same bucket. This gives provable guarantees that
search takes less than linear time. It was the first such result, and every
practical index still lives inside its way of framing the problem.

But it does not win in practice. Its guarantees are for the worst case, over data
chosen to be as hard as possible. Real embeddings are far from worst case. Graph
indexes exploit the structure in the data, which LSH ignores on purpose. **The
theory outlived the algorithm.** That is a common pattern, and worth noticing.

## 8. Implementation

The first listing builds a graph index and traces its frontier. The second builds
a product quantizer and measures compression against recall.

```python {tier=A name=graph-ann-frontier}
"""A proximity-graph index from scratch, and its recall/cost frontier.

Build: insert points one at a time, connecting each to the M nearest already
inserted, found by greedy search on the partial graph (eq:greedy-graph-search).
This is Malkov's NSW construction -- the long-range links that make the graph
navigable come from insertion ORDER, not from explicit design.

Search: greedy best-first with a candidate list of size ef. We report recall
against exact search and the number of distance computations, which is the
honest cost unit -- it is what the frontier of eq:recall-qps-frontier is made of.
"""
import heapq
import numpy as np

rng = np.random.default_rng(7)

N, DIM, LATENT = 12_000, 32, 12
M, EF_CONSTRUCTION, K = 12, 40, 10
N_QUERY = 150

# Data with low intrinsic dimension -- the regime where eq:contraction holds.
proj = rng.normal(size=(LATENT, DIM)) / np.sqrt(LATENT)
X = rng.normal(size=(N, LATENT)) @ proj
X /= np.linalg.norm(X, axis=1, keepdims=True)
queries = rng.normal(size=(N_QUERY, LATENT)) @ proj
queries /= np.linalg.norm(queries, axis=1, keepdims=True)

truth = [set(row.tolist())
         for row in np.argsort(-(queries @ X.T), axis=1)[:, :K]]

neighbours = [[] for _ in range(N)]


def search(v, entry, ef, counter):
    """Greedy best-first with a bounded candidate list (eq:greedy-graph-search).

    `cand` is a min-heap on distance (nearest first, to expand next).
    `best`  is a max-heap on distance (farthest first, so it can be trimmed).
    """
    d0 = -float(X[entry] @ v)
    cand, best, seen = [(d0, entry)], [(-d0, entry)], {entry}
    while cand:
        d, u = heapq.heappop(cand)
        if len(best) >= ef and d > -best[0][0]:
            break                       # nothing left that can improve the list
        for w in neighbours[u]:
            if w in seen:
                continue
            seen.add(w)
            counter[0] += 1
            dw = -float(X[w] @ v)
            if len(best) < ef or dw < -best[0][0]:
                heapq.heappush(cand, (dw, w))
                heapq.heappush(best, (-dw, w))
                if len(best) > ef:
                    heapq.heappop(best)
    return sorted((-d, i) for d, i in best)


for i in range(1, N):
    found = search(X[i], int(rng.integers(0, i)), min(EF_CONSTRUCTION, i), [0])
    chosen = [j for _, j in found[:M]]
    neighbours[i] = chosen
    for j in chosen:
        neighbours[j].append(i)
        if len(neighbours[j]) > 2 * M:          # prune to keep degree bounded
            neighbours[j] = sorted(
                neighbours[j], key=lambda w: -float(X[j] @ X[w]))[:2 * M]

mean_degree = float(np.mean([len(s) for s in neighbours]))
print(f"graph built: {N} nodes, mean degree {mean_degree:.1f}\n")
print(f"{'ef':>6}{'recall@10':>12}{'distance comps':>17}{'vs brute force':>16}"
      f"{'speedup':>10}")
print("-" * 61)

for ef in [10, 20, 40, 80, 160, 320]:
    recalls, total = [], 0
    for qi in range(N_QUERY):
        counter = [0]
        found = search(queries[qi], int(rng.integers(0, N)), ef, counter)
        got = {i for _, i in found[:K]}
        recalls.append(len(got & truth[qi]) / K)
        total += counter[0]
    comps = total / N_QUERY
    print(f"{ef:>6}{np.mean(recalls):>12.4f}{comps:>17.1f}"
          f"{comps / N:>15.2%}{N / comps:>10.1f}x")

print("""
This table IS eq:recall-qps-frontier, and it is the only honest way to report an
ANN index. A single recall number means nothing, because any index reaches any
recall by working harder; the question is always what your required recall costs.

Read the knee. Going from ef=10 to ef=40 buys a large jump in recall for roughly
double the work. Going from ef=160 to ef=320 doubles the work again and buys
nothing, because recall has already saturated. That shape is eq:ef-recall-model:
recall approaches 1 geometrically in ef while cost grows linearly, so there is
always a knee and you should stop at it.

The speedup column is the reason approximate search exists. Near-exact answers
while touching a small percentage of the corpus -- and note that this graph was
built by nothing more than inserting points in a random order and linking each to
its nearest predecessors. The long-range links that make it navigable are a free
consequence of the early insertions having few candidates to choose from.""")
```

```python {tier=A name=product-quantization}
"""Product quantization from scratch: compression against recall.

Split each vector into m subvectors and quantize each with its own 256-centroid
codebook (eq:pq-code). Storage falls from 4d bytes to m bytes.

Three scorers compared:
  ADC  -- query exact, table lookup per subspace (eq:adc)
  SDC  -- query quantized too; both sides approximated
  ADC then exact rerank of the top 100, which is what real systems do
"""
import numpy as np
from scipy.cluster.vq import kmeans2

rng = np.random.default_rng(11)

N, DIM, LATENT, K = 20_000, 64, 32, 10
N_QUERY, N_BITS, RERANK = 200, 256, 100

proj = rng.normal(size=(LATENT, DIM)) / np.sqrt(LATENT)
X = rng.normal(size=(N, LATENT)) @ proj
X /= np.linalg.norm(X, axis=1, keepdims=True)
queries = rng.normal(size=(N_QUERY, LATENT)) @ proj
queries /= np.linalg.norm(queries, axis=1, keepdims=True)
truth = [set(r.tolist()) for r in np.argsort(-(queries @ X.T), axis=1)[:, :K]]


def recall(scores, rerank=0):
    hits = []
    for i in range(N_QUERY):
        if rerank:
            cand = np.argpartition(-scores[i], rerank)[:rerank]
            top = cand[np.argsort(-(queries[i] @ X[cand].T))[:K]]
        else:
            top = np.argpartition(-scores[i], K)[:K]
        hits.append(len(set(top.tolist()) & truth[i]) / K)
    return float(np.mean(hits))


print(f"{'m':>4}{'bytes/vec':>11}{'compression':>13}{'ADC':>9}{'SDC':>9}"
      f"{'ADC+rerank':>13}")
print("-" * 59)

for m in [4, 8, 16, 32]:
    sub = DIM // m
    centroids = np.zeros((m, N_BITS, sub))
    codes = np.zeros((N, m), dtype=np.int32)
    for j in range(m):
        block = X[:, j * sub:(j + 1) * sub]
        c, labels = kmeans2(block, N_BITS, minit='points', seed=1, iter=25)
        centroids[j], codes[:, j] = c, labels

    # ADC: build a per-query table against each subspace's centroids, then the
    # score for any code is m lookups. The table cost is paid once per query.
    adc = np.zeros((N_QUERY, N))
    for j in range(m):
        table = queries[:, j * sub:(j + 1) * sub] @ centroids[j].T
        adc += table[:, codes[:, j]]

    # SDC: quantize the query as well, then compare reconstructions.
    q_codes = np.zeros((N_QUERY, m), dtype=np.int32)
    for j in range(m):
        block = queries[:, None, j * sub:(j + 1) * sub]
        q_codes[:, j] = ((block - centroids[j][None]) ** 2).sum(-1).argmin(1)
    q_recon = np.concatenate([centroids[j][q_codes[:, j]] for j in range(m)], 1)
    recon = np.concatenate([centroids[j][codes[:, j]] for j in range(m)], 1)
    sdc = q_recon @ recon.T

    print(f"{m:>4}{m:>11d}{DIM * 4 // m:>12d}x{recall(adc):>9.4f}"
          f"{recall(sdc):>9.4f}{recall(adc, RERANK):>13.4f}")

print(f"""
Compare ADC against SDC first. ADC wins at every compression level, and it costs
NOTHING extra at query time -- the lookup table is built once per query and
amortised over the whole corpus. Keeping the query exact introduces quantization
error on one side instead of two (eq:adc-vs-sdc). This is free accuracy, and it
is why every real implementation is asymmetric.

Now read the ADC column on its own and it looks like bad news: at 32x compression
the quantizer returns the true top-10 well under half the time. A system shipping
that number would be broken.

Then read the rerank column. The SAME codes, rescoring only the top {RERANK}
candidates with exact vectors, recover most of what was lost -- and the harder
the compression, the larger the recovery in absolute terms. That is eq:ivfpq-cost's
third term, and it costs {RERANK} full-precision dot products per query --
negligible beside the scan.

The reframing is the point. PQ is not an answer, it is a CANDIDATE GENERATOR, and
its job is not to rank correctly but to get the true answers somewhere into the
top {RERANK}. That is a far weaker requirement than ranking, which is why
production systems compress far harder than any PQ-only recall number would
justify -- and it is the same cheap-then-exact cascade as retrieve-then-rerank
and model routing, arriving for the fourth time.""")
```

## 9. Practical Example

Both listings together are the practical example. Each produces a frontier, not a
single number.

**The graph.** It is built by nothing more than inserting points in random order
and linking each to its nearest earlier points. Even so, the index reaches 99.4%
recall while examining 3.8% of the corpus, and 90.9% while examining 1.8%. The
table's shape is
{{eq:ef-recall-model}}: a steep early climb, then a knee, then cost growing in a
straight line for tiny gains. **Tune $\text{ef}$ to the recall you need and stop.**
The region past the knee is pure waste, and it is where hastily tuned indexes
usually sit.

**The quantizer.** ADC beats SDC at every compression level, at no extra query
cost: 0.390 against 0.259 at 32×, and 0.620 against 0.516 at 16×. That is exactly
what {{eq:adc-vs-sdc}} predicts.

The rerank column is the result to take to heart. At 32× compression the raw ADC
recall is 39.1%. That number looks like a broken system. Rescoring the
top 100 with exact vectors brings it to 92.0%. At 16×, the same move takes 62.0%
to 99.7%. Nothing about the codes changed. **PQ's job is not to rank; it is to get the true answers into the top
$R$.** That is a much easier requirement. It is why the heavy compression that
{{ch:emb-vector-db}}'s memory arithmetic demands is safe in practice.

> **NOTE:** The two listings fit together. A production index at scale uses the
> graph or IVF to generate candidates, PQ for cheap scoring, and exact rerank for
> the final order. See {{fig:ann-cascade}}, and {{eq:ivfpq-cost}} for the cost.
> Neither stage is good enough alone, and neither is trying to be.

## 10. Production Considerations

**Always report the frontier.** A single recall number is not a result
({{cite:aumuller2020annbench}}). Sweep $\text{ef}$ or $n_{\text{probe}}$ and plot
recall against latency.

**Keep measuring recall against exact search, on a fixed probe set** (a fixed list
of test queries). It is the only signal that catches drift, tombstone decay
({{ch:emb-vector-db}}) or a parameter that got worse. Nothing else moves.

**Set $\text{ef}$ per type of query, not globally.** A high-value query can afford
more. An autocomplete cannot. It is a free knob at run time, and treating it as a
single fixed constant wastes value.

**Always rerank.** The third term of {{eq:ivfpq-cost}} is cheap, and it changes how
much compression you can afford. Keeping full vectors on SSD only for reranking is
the standard disk-based design, and it is usually the right one.

**Train the quantizer on a sample of the real corpus.** Do not train it on the first
$n$ documents, and not on a public dataset. PQ codebooks are $k$-means centroids,
so they inherit every assumption about the data's distribution
({{ch:ml-clustering}}).

**Retrain the codebooks when the corpus changes.** Centroids fitted to last
year's documents compress this year's documents badly. As with
everything else in this part of the book, the symptom is a quiet fall in recall.

**Plan for build time.** Building the graph takes $O(N \log N)$ distance
computations, with a large constant. At a hundred million vectors that is hours,
and that is how long you need to recover from losing the index.

**Warm the index before serving it.** A freshly loaded index has nothing in the
page cache (the memory the operating system uses to hold recently read data). Graph
search jumps around the whole vector array almost at random. So the first thousand
queries after a deploy can be about ten times slower than normal. Replay a sample
of real queries before putting a copy into service. Otherwise the deploy shows up
as a latency incident that fixes itself and that nobody can explain.

## 11. Common Mistakes

**Reporting recall at one operating point.** It means nothing on its own.

**Confusing index recall with retrieval quality.** {{eq:ann-recall}} measures
faithfulness to exact search over the same embedding, nothing more.

**Tuning $M$ when $\text{ef}$ was the problem.** $\text{ef}$ is free; $M$ needs a
rebuild. Try the free one first.

**Using PQ without reranking.** The listing's ADC column shows what that looks like.

**Using SDC.** It is strictly worse and no cheaper.

**Training the quantizer on the wrong distribution of data.**

**Benchmarking on random Gaussian vectors.** {{ch:emb-similarity}} showed these
are the *hardest* possible case: full intrinsic dimension and maximum
concentration. Results carry over pessimistically at best, and the ranking between
indexes can flip.

**Assuming published parameters carry over.** $M$ and $\text{ef}$ depend on the
data's intrinsic dimension, which differs from one embedding model to another.

## 12. Failure Modes

**Recall collapse on unusual queries.** The graph was built from the corpus. A
query far from where the corpus lies (*out of distribution*) enters at a poor point,
and {{eq:contraction}} no longer holds. Symptom: fine on test queries, poor on real
ones.

**Stale codebooks.** The corpus drifts, the centroids do not, compression error
grows, and recall falls over months.

**Getting trapped in local minima at low $\text{ef}$.** Recall is *stable and
mediocre*, and it is easy to mistake this for a problem with embedding quality.

**Too few links after deletion.** Tombstones (deleted nodes still in the graph) plus
pruning reduce the useful degree. The constant in {{eq:contraction}} gets worse, and
recall falls ({{ch:emb-vector-db}}).

**Build and query settings that do not match.** An index built with a low
$\text{ef}_{\text{construction}}$ has a ceiling that no query-time $\text{ef}$ can
raise. To diagnose: if recall levels off below 1.0 as $\text{ef} \to$ large, the
graph itself is the problem.

**Memory blowup from $M$.** This is rare, since vectors dominate memory. But it is
real for short or heavily compressed vectors, where the graph *can* become the
larger term.

## 13. Alternatives

**Brute force.** Exact, trivial to filter, and fast enough below roughly a
million vectors. {{ch:emb-vector-db}}'s crossover shows it also wins outright
under strict filters. It is under-used.

**IVF alone.** Simple, supports deletion, works well on disk, and fits with
metadata partitioning. In memory, its recall for the cost is worse than a graph's.

**DiskANN-style.** The graph lives on SSD, with compressed vectors in RAM for the
walk. This changes the cost from RAM to IOPS (disk reads per second), which is often
about ten times cheaper.

**ScaNN** ({{cite:guo2020scann}}). Anisotropic quantization plus partitioning. It is
strongest on MIPS (*maximum inner product search*) specifically.

**LSH** ({{cite:indyk1998lsh}}). Provable guarantees, but beaten in practice.

**GPU brute force** ({{cite:johnson2019faiss}}). At tens of millions of vectors, a
scan on a GPU is exact and fast, and it removes every failure mode in this chapter.
If the corpus fits, it is the simplest correct answer.

## 14. Evaluation

**The frontier**: recall@k against queries per second, swept over $\text{ef}$ or
$n_{\text{probe}}$ ({{eq:recall-qps-frontier}}).

**On your embeddings and your queries.** Intrinsic dimension controls
everything ({{ch:emb-similarity}}). So published numbers on standard test sets such
as SIFT or GIST predict little about a 768-dimensional text embedding.

**Recall at the $k$ your reranker uses.** If a cross-encoder reranks 100, measure
recall@100. That is the ceiling the reranker inherits ({{ch:emb-reranking}}).

**Tail latency, not the average.** Graph search varies: unlucky entry points take
many more hops. The p99 (the time 99% of queries beat) can be several times the
average.

**Build time and memory**, since these are the limits you operate within.

**Recall under your filters.** This is a different number, and usually much worse
({{ch:emb-vector-db}}).

## 15. Advanced Concepts

**Why the hierarchy helps less than expected.** The layers of
{{cite:malkov2020hnsw}} give $O(\log N)$ hops. But a flat NSW (a single-layer
graph) with good long links is often within a few percent. The hierarchy's real
gift is *robustness*. It makes the entry point unimportant, which matters most when
queries look different from the corpus.

**OPQ: rotate before quantizing.** PQ assumes the pieces are independent. A learned
rotation that removes the correlation before splitting reduces error at no
query cost. It is nearly free to add.

**Residual quantization.** Quantize, then quantize what is left over, and repeat.
It is more accurate than PQ for the same number of bits, and slower to decode. This
is the usual trade between accuracy and complexity.

**Anisotropy applies widely.** {{eq:anisotropic-loss}} says: weight each error by
how sensitive the next step is to it. That principle applies to compressing model
weights, to lossy compression before a classifier, and to any approximation that is
later used through a projection. It is the most portable idea in the chapter.

**Graph indexes are learned indexes without the learning.** The graph stores the
shape of the data in its structure. It is a lookup structure fitted to the data,
not fixed in advance. That is exactly the idea of a "learned index", reached from a
different direction, and earlier.

**The entry-point problem.** {{eq:contraction}} assumes you start somewhere
reasonable. HNSW's top layer solves this by design; flat graphs use several random
entry points. For out-of-distribution queries neither works well. That is the
first entry in {{sec:12-failure-modes}}.

## 16. Connection to Previous Chapters

{{ch:emb-similarity}}'s result on intrinsic dimension is what makes
{{eq:contraction}} hold, and so it is what makes graph search work at all. Its
analysis of metrics is why MIPS needs {{eq:anisotropic-loss}}.
{{ch:ml-clustering}}'s $k$-means is the whole of IVF and PQ.
{{ch:emb-vector-db}}'s memory equation is why compression is required, and its
percolation result is why $M$ should be set from your filters.
{{ch:emb-models}}'s nested embeddings attack the same memory term from the side of
the representation. And {{ch:llm-routing}}'s cascade equation is
{{eq:ivfpq-cost}} written with different letters. That is the fourth appearance of
one design.

## 17. Exercises

1. Derive $n_{\text{list}} \approx \sqrt{N}$ from {{eq:ivf-cost}}.
2. Compute {{eq:pq-compression}} for $d=1536, m=192, b=8$. What is the index
   memory for $10^8$ vectors, with and without PQ?
3. In `graph-ann-frontier`, sweep `M` over $\{6, 12, 24\}$ with `ef` fixed.
   Which changes more: recall or the number of distance computations?
4. Set `EF_CONSTRUCTION` to 5 and rebuild. Show that no query-time `ef` gets back
   full recall. Explain why, using {{eq:contraction}}.
5. Replace the low-intrinsic-dimension data with i.i.d. (independent, identically
   distributed) Gaussians and measure again. Link the drop to
   {{ch:emb-similarity}}'s concentration result.
6. In `product-quantization`, sweep `RERANK` over $\{10, 50, 100, 500\}$ at
   $m=8$. Where does it level off, and what does that tell you about $R$?
7. Implement OPQ. Fit a rotation using the SVD of the residuals, apply it before
   quantizing, and measure the improvement.
8. Implement {{eq:anisotropic-loss}} as a re-weighted $k$-means. Measure
   whether it beats plain PQ on inner-product recall.

## 18. Interview Questions

1. What does "approximate" give up, and how do you control how much?
2. HNSW's $M$ against $\text{ef}$: which do you tune first, and why?
3. Why does product quantization compress so much more than its codebook size
   suggests?
4. Why is asymmetric distance computation better than symmetric, and what does it
   cost?
5. Your ANN recall is 100%. Is retrieval good?
6. Recall levels off at 0.85 no matter how high $\text{ef}$ goes. Diagnose it.
7. When would you not use an ANN index?
8. Why does ScaNN weight quantization error anisotropically?
9. How do you report an ANN benchmark honestly?
10. You have 100M 1536-dimensional vectors and 64 GB of RAM. Design the system.

## 19. Research Questions

1. Is there an index with a recall guarantee that holds for *any* data
   distribution and also wins in practice? Or is the gap between theory and
   practice, open since {{cite:indyk1998lsh}}, unavoidable?
2. The $\alpha$ in {{eq:contraction}} cannot be measured in advance. Can it be
   estimated from a corpus cheaply enough to predict an index's frontier before
   you build it?
3. Deletion in graph indexes is still unsolved ({{ch:emb-vector-db}}). Can you have
   logarithmic search together with cheap deletion?
4. How far does the principle of {{eq:anisotropic-loss}} reach? Is there a general
   theory of "compress for the operation that comes next" that covers weight
   quantization and ANN together?
5. Choosing an entry point for out-of-distribution queries is done by rules of
   thumb everywhere. Is there a principled method?

## 20. Chapter Summary

Approximate search gives up a guarantee in exchange for doing fifty or more times
less work. The trade is good because learned embeddings have low intrinsic
dimension. That is what makes the greedy descent of {{eq:contraction}} reach its
target.

**Three families give up three different things.** Graphs give up completeness.
They are controlled by $\text{ef}$, a free run-time knob whose recall follows
{{eq:ef-recall-model}}: gains that shrink geometrically against cost that grows in a
straight line. Hence a knee, and tuning past it is waste. Partitions give up
coverage. They are controlled by
$n_{\text{probe}}$, with $n_{\text{list}} \approx \sqrt{N}$ from
{{eq:ivf-cost}}. Quantization gives up precision. The product codebook of
{{eq:pq-code}} gives $2^{bm}$ possible vectors from $m2^b$ stored centroids.

**Two results are worth carrying with you.** First, asymmetric distance computation
({{eq:adc}}) is strictly more accurate than symmetric at the same query cost,
because the table is reused across the whole corpus. It is free accuracy, and
everyone uses it. Second, PQ is a candidate generator, not an answer. Measured: 32×
compression gives poor recall alone, and gets most of it back when the top 100 are
rescored exactly. That easier requirement is what allows the heavy compression that
memory demands.

**Everything fits into one cascade** ({{fig:ann-cascade}},
{{eq:ivfpq-cost}}). This is the fourth appearance in this book of "a cheap stage,
then a precise stage". And the anisotropic argument of {{cite:guo2020scann}} is the
most portable idea here: **reconstruction error is the wrong objective whenever the
downstream operation discards part of the error.**

Finally, report the frontier ({{eq:recall-qps-frontier}}). A single recall number
is not a result, because any index can reach any recall by working harder.

## 21. Further Reading

{{cite:malkov2020hnsw}} for HNSW. Sections 3 and 4 cover the construction
rule and the analysis of the parameters.
{{cite:malkov2014nsw}} for the original insight that the order of insertion creates
the long links.
{{cite:jegou2011pq}} for product quantization. Section 3.2 is the ADC/SDC
analysis behind {{eq:adc-vs-sdc}}.
{{cite:guo2020scann}} for the anisotropic loss. Section 3 has the residual
decomposition.
{{cite:johnson2019faiss}} for how these pieces fit into a system, and for the GPU
brute-force option that makes much of this unnecessary at moderate scale.
{{cite:aumuller2020annbench}} for how to benchmark honestly.
