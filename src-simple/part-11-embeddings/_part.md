---
id: part-11-intro
status: final
---

## What this part is for

{{part:10}} finished the story of the single model. This part is **the first part
of the book about infrastructure rather than models**. Infrastructure here means
the systems built around models: the stores, indexes and search machinery that
let you find things. The change in subject brings a change in the main danger.

Parts IX and X were troubled by sources that no expert had checked, and by
folklore that had a paper somewhere far behind it. Here the opposite is true.
**The research is excellent and forty years deep, and practice ignores most of
it.** Three examples show the gap:

- *BM25* is a classic formula for scoring how well a document matches a set of
  search words. It was derived from a probability model before most readers of
  this book were born. It is still the baseline that dense retrieval (search by
  learned vectors) loses to out of domain, meaning on data unlike its training
  data.
- The *curse of dimensionality* is the idea that distances stop being useful
  when you have very many dimensions. It was proved precisely in 1999. People
  often cite it for conclusions the theorem does not support.
- *HNSW* is a popular fast search index. Its settings are often tuned by copying
  blog posts, in systems whose authors have not read the paper.

> **The rule for this part: when a widely repeated claim has a theorem behind
> it, state what the theorem actually assumes.** That is where the real
> engineering lives. {{cite:beyer1999nn}}'s concentration result does not say
> that high-dimensional search is hopeless. It says something narrower, and
> learned embeddings break its assumptions. {{cite:cormack2009rrf}}'s $k = 60$
> comes from one 2009 experiment, and almost nobody has re-tuned it since.

In plain words: when someone repeats a famous result, check its fine print. The
fine print is often exactly what decides whether it applies to you.

## The organising idea

**Representation and search are one design. Treating them as two is the most
expensive mistake in this part.**

*Representation* means how you turn a piece of text into numbers. *Search* means
how you find the closest stored numbers quickly. The way the chapters are split
hides the link between them, so it is worth saying outright. Every choice on the
representation side has a cost on the search side:

| Representation choice | What it does to search |
|---|---|
| dimension $k$ | index memory and distance cost both grow in direct proportion to it |
| normalisation | scaling every vector to length 1; decides whether cosine and inner product are the same problem |
| single- versus multi-vector | one vector per document, or many; multiplies index size by the number of vectors per document |
| dense versus learned sparse | mostly non-zero numbers, or mostly zeros; changes the index *data structure*, not just a setting |
| asymmetric query/document prefixes | different labels put before queries and documents; locks the index to one model version |

It works the other way round too. Each search method assumes something about the
representation. *Product quantization*, a way of compressing vectors, assumes
that slices of the vector are nearly independent of each other. Graph indexes
assume a *metric*, a distance that behaves like real distance. An *inverted
index*, the classic search-engine structure, assumes sparsity, meaning most
entries are zero. A retrieval system is one design with two halves. The seam
between the halves is where the failures live.

```text
   REPRESENTATION                SEARCH                    GIVING UP
   ─────────────────────────     ────────────────────      ──────────────────
   99  what an embedding IS      102 the database          105 the cascade —
   100 the geometry it lives         around the index          when the query
       in                        103 approximate search        finally meets
   101 how to train and              — graphs, IVF, PQ         the document
       choose one                104 what compression
                                     cannot preserve
```

The common thread is stated in {{ch:emb-what-they-are}} and comes back in
{{ch:emb-reranking}}: **an embedding is a lossy compression of meaning. It is
chosen so that one cheap operation, a dot product, approximates one expensive
relation, relevance.** "Lossy" means some information is thrown away, the way a
small JPEG photo loses fine detail. Everything in this part follows from that
sentence:

- Reranking exists because the compression is lossy, so a second, more careful
  look helps.
- Approximate search exists because even the compressed comparison is too slow
  to run against every stored item.
- Hybrid search exists because the compression throws away exact word matches,
  and no amount of training gets them back.

## Four things worth knowing before you start

**The score is a rank, not a measurement.** {{eq:ranking-constraint}} only
constrains *differences* between scores. So a cosine of 0.82 means nothing on
its own. It means something different under another model, and it drifts as
your collection of documents grows. Only the margin above the collection's
background level ({{eq:score-margin}}) carries information. Every fixed
similarity cut-off in a production system relies on a property nobody trained
the model to have. In plain words: a score tells you which result is better,
not how good a result is, like a race position rather than a finishing time.

**Concentration tracks intrinsic dimension, not stored dimension.**
*Concentration* means that, in many dimensions, all distances become nearly the
same, so "nearest" stops meaning much. {{eq:beyer-condition}}'s assumption is
about the relative spread of the distances. That spread is set by the data's
*effective* (intrinsic) dimension: how many independent directions the data
really uses, not how many numbers you store. Learned embeddings are low-rank,
meaning they really use only a few directions. So they sit outside the
theorem's range. {{ch:emb-similarity}} shows this. It holds the intrinsic
dimension at 8 while increasing the stored width to 512. Relative contrast (how
much nearer the nearest point is than the farthest) stays flat. Meanwhile the
i.i.d. control, random data whose every number is drawn independently,
collapses. **This is why 768-dimensional retrieval works at all.**

**An embedding model is a versioned schema for its index.** A *schema* is the
fixed format a database expects. Vectors from two model versions are not just
slightly worse when mixed. They are meaningless together, because the two spaces
have no relation to each other. There is no step-by-step migration and no partial
upgrade. The only option is a full re-embed, running every document through the
new model again. That single fact makes the choice of model ({{ch:emb-models}})
matter more than any benchmark difference between candidates. In plain words:
picking a model is like picking a file format for your whole library. Switching
later means converting every book.

**The cascade is everywhere, and it is not only a retrieval technique.** A
*cascade* runs a cheap, rough stage first, then an expensive, precise stage on
what survives. You see it in {{ch:emb-ann}}'s IVF-then-PQ-then-exact search, in
{{ch:emb-reranking}}'s retrieve-then-rerank, and earlier in {{ch:llm-routing}}'s
model cascade and {{ch:nlp-extraction}}'s encoder-then-LLM. {{ch:emb-reranking}}
shows why. The cascade follows from a simple cost inequality, so it appears
wherever that inequality holds. Think of a job hiring process: a quick CV screen
first, then long interviews only for the shortlist.

## What this part does not cover

Chunking (cutting documents into pieces), context assembly and generation belong
to {{part:12}}. This part stops at *a ranked list of documents*. Multimodal
embeddings, which mix text with images or sound, are in {{part:13}}. Still,
{{ch:emb-similarity}}'s geometry does not depend on the type of data, so it
carries over unchanged.

## How the chapters build

Chapters 99 and 100 carry the weight of everything after them. Read them in
order. Chapter 100 in particular makes the choice of distance measure. Every
later chapter inherits that choice, and an index bakes it in. Chapter 101 is
the practical core. If you read only one chapter, read that one. Chapters 102
through 104 cover what breaks in production. Chapter 102's result on filtering
is the one most likely to surprise you. Chapter 105 gives the largest quality
gain available, and it explains where to spend your effort.
