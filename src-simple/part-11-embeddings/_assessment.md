---
id: part-11-assessment
status: final
---

## How to use this

There are four sections. The knowledge check takes about two hours. It tells you
which chapters to re-read. The assignment has you build a retrieval system (a
system that finds the right documents for a query) from start to finish. As in
{{part:10}}, what you hand in is the measurement table, not the code. That is
because every important decision in this part is settled by a number you either
measured or did not. The challenge is open-ended. The interview section lists
what to practise saying out loud.

No answers are given. You can answer every question from the chapters.

## Knowledge check

**What an embedding is**

1. State the definition that {{ch:emb-what-they-are}} builds everything from.
   Use it to explain why embeddings are normalised (scaled to length 1), and why
   their dimension is a few hundred rather than a few million.
2. Explain the difference between a representation learned as a *by-product*
   and one trained *to be* an embedding. Why is mean-pooled BERT (BERT with its
   word vectors averaged into one) a poor retriever, when BERT is a good language
   model?
3. Derive {{eq:infonce-gradient}}. Use it to explain why random negatives (random
   wrong answers used in training) stop teaching the model anything. Give the
   suppression factor at $\tau = 0.07$ and margin 0.3.
4. State {{eq:infonce-mi-bound}}. What does it show about batch size that is
   different from the role batch size plays anywhere else in deep learning?
5. {{ch:emb-what-they-are}} measures an encoder that has the *best* alignment in
   its group but nearly the worst retrieval. Explain how that can happen. Then
   say what it tells you about using {{eq:alignment}} on its own.
6. In the same experiment, centring by one global mean (subtracting the average
   vector from every vector) improved every geometry diagnostic. Yet it made
   retrieval worse. What was the mechanism, and what is the correct fix?

**Geometry**

7. Prove {{eq:rank-equivalence}} from {{eq:l2-ip-identity}}. Say exactly where
   the assumption that all vectors have the same length comes in.
8. On vectors that were not normalised, inner product and negative-L2 picked the
   same top document 0.00% of the time. Use {{eq:magnitude-bias}} to explain why
   this is not random noise.
9. The rank correlation between two scorers was 0.815, while they agreed on the
   top result only 4.3% of the time. What does that tell you about judging a
   retrieval change with Spearman or Kendall tau (two standard rank-correlation
   measures)?
10. State {{eq:beyer-condition}} with its assumptions. Then explain why
    768-dimensional vector search works. Also explain why "reduce dimensions to
    beat the curse of dimensionality" does not follow.
11. Define $k$-occurrence ({{eq:k-occurrence}}): how often a document shows up
    in other items' nearest-neighbour lists. Then explain hubness. In the
    measured i.i.d. control (fully random data) at 512 dimensions, what fraction
    of the collection could never be retrieved? Why does no recall metric ever
    show that number?
12. Why is inner product not a metric (a true distance), and what does that
    break? Give the exact reduction in {{eq:mips-augmentation}}, and the
    condition under which it gets worse.

**Training and choosing**

13. {{eq:capacity-allocation}}: why do hard negatives (wrong answers that look
    very like the right one) help fine-grained retrieval far more than coarse
    retrieval? What does that mean for an evaluation set drawn evenly at random
    from the collection?
14. Mined negatives showed run-to-run variance 4.7× lower than random ones. In
    plain words, results from repeated runs varied almost five times less. The
    random variance was bigger than the effect being measured. What does this
    mean for how you must evaluate an embedding fine-tune?
15. Explain why {{ch:emb-models}} could not reproduce false-negative poisoning
    at realistic mining rates. (A false negative is a "wrong" answer that is
    actually right.) Explain why that result fits with the hazard being real. In
    which round does it start to hurt?
16. Use {{eq:embedding-costs}} to separate dimension from capacity. Which is a
    cost you pay when serving queries, and which a cost you pay when loading
    data in? Which one carries quality?
17. Explain {{eq:matryoshka-loss}}. Explain why the *widest* prefix is slightly
    worse than a model trained at that width alone.
18. Use {{eq:paired-eval-size}} to say how many labelled pairs a domain
    evaluation set needs. Explain why the paired figure is so much smaller than
    the unpaired one.

**Indexes and search**

19. Derive {{eq:postfilter-budget}}. Compute the budget you need at 0.2%
    selectivity for $k=10$. (Selectivity is the share of documents that pass
    the filter.) At what point has the index given you nothing?
20. State {{eq:percolation-threshold}}. Explain why pre-filtering shatters a
    graph index into disconnected pieces. Predict $s_c$ for $M = 16$, and say
    what the largest connected component means in practice.
21. Both filtering strategies fail in the same conditions. Name the symptom of
    each, and say which one is more dangerous.
22. Derive {{eq:strategy-crossover}} and compute $s^{*}$ at $N = 10^7$, $k=10$.
    Why is the answer surprising?
23. Explain the shape of {{eq:ef-recall-model}}. Explain why every ANN
    (approximate nearest neighbour) index has a knee, a point after which extra
    effort buys little.
24. Why does {{eq:pq-code}}'s product codebook give $2^{bm}$ reconstructions
    from only $m2^b$ stored centroids?
25. Derive why ADC beats SDC. State what ADC costs compared with SDC at query
    time.
26. Raw PQ recall at 32× compression was 39.1%. After reranking the top 100 it
    was 92.0%. Given that, restate PQ's job in one sentence.
27. State {{cite:guo2020scann}}'s anisotropic argument. Give one use of the same
    idea outside ANN search.

**Lexical, hybrid, and reranking**

28. Explain why a dense embedding, by its very structure, cannot store an
    identifier. Is this a training problem?
29. Derive the three limits of {{eq:bm25-saturation}}. What does the $k_1+1$
    bound give you, when there is no rule about word repetition anywhere in the
    system?
30. Why is neither $b = 0$ nor $b = 1$ correct? What claim does $b = 0.75$
    build in?
31. Show that under {{eq:rrf}} with $k = 60$, a document at rank 40 in both lists
    beats one at rank 1 in only a single list. Then state
    {{eq:fusion-condition}} and explain when RRF *hurts*.
32. Interleaving, which has no settings to tune, beat RRF on three of four
    measured rows. Explain the mechanism. Say what {{eq:retriever-overlap}}
    would have told you in advance.
33. State {{eq:factorisation-constraint}}. Use it to explain why a cross-encoder
    cannot be a first stage, while late interaction can.
34. Derive {{eq:recall-ceiling}}. A reranker improved by 4 points offline, but
    end-to-end quality did not move. Give the diagnosis and the next thing to
    measure.
35. In the measured cascade, the reranker was within 1.6% of its ceiling at
    $k=100$ and within 4.3% at $k=1000$. What does that say about "which stage
    is the bottleneck"?
36. Explain {{eq:bottleneck}} and derive the $1/\sqrt{2}$. In terms of this
    equation, what is chunking?

## Practical assignment: a retrieval system and its measurement table

Build a complete retrieval pipeline over a collection of at least 100,000
documents that you did not generate. Good choices are a Wikipedia dump, a
package registry, your own codebase or an email archive. The collection must be
real. Half the failures in this part come from properties that made-up data
does not have.

**Required components.**

1. **An embedding pipeline** with its schema pinned down. Record the model
   version, dimension, normalisation, prefix convention, metric and maximum
   sequence length. Store them *with* the index and check them at query time
   ({{ch:emb-what-they-are}}). When loading data, log how often text gets cut
   off for being too long (the truncation rate).
2. **A geometry report** on the vectors you get. Include the mean pairwise
   cosine ({{eq:mean-cosine}}), alignment and uniformity ({{eq:alignment}},
   {{eq:uniformity}}), relative contrast ({{eq:relative-contrast}}), and the
   $k$-occurrence distribution ({{eq:k-occurrence}}). That includes **the
   fraction of your collection with $N_k = 0$**: the documents that never show
   up as anyone's neighbour. Nobody measures this number.
3. **A graph or IVF index that you write yourself**, not a library. Report it as
   a recall/QPS frontier ({{eq:recall-qps-frontier}}): a curve of accuracy
   against queries per second, rather than a single point.
4. **Product quantization**, with the ADC/SDC comparison and a column for exact
   reranking ({{ch:emb-ann}}).
5. **A metadata filter** at three selectivities that span
   {{eq:strategy-crossover}}. Measure both strategies: post-filter recall at a
   capped budget, and the largest connected component of the pre-filtered
   graph.
6. **BM25 written from scratch**, plus an RRF combiner and an interleaving
   combiner. Report {{eq:retriever-overlap}} first.
7. **A cross-encoder reranker** with the depth varied. Report first-stage
   recall@$k$ and the **oracle-rerank ceiling** (the best a perfect reranker
   could do) next to end-to-end quality.

**Required evaluation set.** Collect two to three hundred query–document
judgements yourself. Draw them from realistic queries. On purpose, include a
named **identifier slice** (queries for codes, IDs and names) and a named
**paraphrase slice** (queries that say the same thing in other words). Build
this first. {{eq:paired-eval-size}} says it is enough. {{ch:emb-models}} says it
is the most valuable thing you will make in the whole pipeline.

**You hand in one table.** It has a row per configuration, and columns for
quality, latency, memory and build time. Add a paragraph for each row. Say which
of {{eq:two-stage-decomposition}}'s two knobs the number points to. Anyone can
wire up a retrieval pipeline. This part is about knowing which half of it to fix.

## Advanced challenge

Pick one.

**Find your unreachable documents.** Compute {{eq:k-occurrence}} over your
collection. Find every document with $N_k = 0$ for a realistic mix of queries.
Describe them: are they short, long, duplicated, or off-manifold (unlike the rest
of the data)? Then test whether any of these rescue them: per-side centring
({{ch:emb-what-they-are}}), a different pooling, or chunking. Report what
fraction of the collection could be retrieved in principle but never was in
practice. Also say what it would have cost to find this out any other way.

**Break your own filter.** Measure how selective the real filters in your
system are. Then find the selectivity at which your index quietly loses recall.
Predict it first from {{eq:percolation-threshold}} and your graph's measured
degree (links per node). Then check it. Report the gap between prediction and
measurement. Explain the gap in terms of how the filter correlates with where
documents sit in the graph.

**Beat the ceiling instead of the reranker.** First show that your reranker is
saturated ({{eq:recall-ceiling}}): it cannot do better with what it is given.
Then raise the ceiling in three ways: a larger $k$, a hybrid first stage, and
distilling the cross-encoder into the bi-encoder (training the fast model to
copy the slow one). Compare the three on quality per unit of cost. Also check
whether the distillation arm fixed {{ch:emb-models}}'s false-negative problem.
Design that measurement yourself.

## Interview preparation

**"What is an embedding?"** Your answer should mention the dot product. A
representation is an embedding only when someone set it up so that a dot
product in it means something.

**"Cosine or dot product?"** This is a question about whether your model
normalises its vectors. It is not a matter of taste. On the unit sphere (all
vectors of length 1) the two give exactly the same ranking.

**"A similarity of 0.9 — is that good?"** On its own it means nothing. Ask for
the collection's background similarity. Candidates who answer "yes" have never
debugged a threshold.

**"Doesn't the curse of dimensionality break vector search?"** The theorem is
about intrinsic dimension, the number of directions the data really uses.
Learned embeddings are low-rank and sit outside its assumptions. A strong
answer states the assumption, not just the conclusion.

**"We're switching embedding models next sprint."** That means re-embedding the
full collection, rebuilding the index, running two indexes during the
switch-over, and checking the schema at query time. It is a migration, not an
upgrade.

**"How do you pick an embedding model?"** Leaderboards narrow it to about five.
Two to three hundred paired judgements from your own domain decide it. A strong
answer says you build the evaluation set *first*.

**"Why is filtering hard?"** An ANN index is fast because it does not look at
most of the data. A filter removes part of the data the structure was built
from. Then: post-filtering costs $k/s$, pre-filtering shatters the graph, and
both fail in the same conditions.

**"Our vector search got worse over three months and nothing was deployed."**
Possible causes: tombstones (deleted items still in the index), stale
codebooks, a growing collection, or a shift in how selective filters are. A
strong answer asks whether recall against exact search is being measured on a
fixed set of test queries. It also knows that nothing else would have caught
the problem.

**"Users can't find things by product code."** This is the capacity limit. A
fixed-width vector cannot hold millions of identifiers. You need a lexical
(word-matching) index. You also need to check that the analyser is not splitting
the codes into sub-tokens.

**"Should we add hybrid search?"** Measure {{eq:retriever-overlap}} first. Then
explain: fusion is insurance against a mix of very different query types. It is
often interleaving rather than RRF. And if you already have a reranker, simply
concatenate the result lists instead of fusing them.

**"Our reranker improved and the product metric didn't move."** The ceiling.
Report first-stage recall@$k$ and the oracle-rerank number. This question
separates people who have run a retrieval system from people who have only read
about one.
