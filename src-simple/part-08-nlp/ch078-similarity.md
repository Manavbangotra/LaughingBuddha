---
id: nlp-similarity
number: 78
part: VIII
tier: full
status: draft
requires: [nlp-bert, nlp-contextual, nlp-static-embeddings, math-norms,
           math-eigen, ml-pca, ml-metrics, tf-complexity]
provides: [sentence-embedding, bi-encoder, cross-encoder, mean-pooling,
           cls-pooling, anisotropy, siamese-network, contrastive-sentence-training,
           retrieve-then-rerank, semantic-textual-similarity, hard-negatives,
           embedding-benchmark]
citations: [reimers2019, devlin2019bert, muennighoff2023mteb, pennington2014,
            mikolov2013distributed, sanh2019, liu2019roberta, levy2015]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Explain why a good token-level encoder does not automatically give you good
   sentence vectors, and show it with a test. (A *token-level encoder* is a
   model that turns each word-piece into a vector. A *sentence vector* is one
   vector for the whole sentence.)
2. Compare CLS pooling and mean pooling. *Pooling* means squashing many token
   vectors into one. Say why mean pooling usually wins on a model that has not
   been fine-tuned (trained further for this job).
3. Define *anisotropy*, measure it, and explain what it does to cosine
   similarity. Anisotropy means the vectors all point in roughly the same
   direction instead of spreading out.
4. Work out why bi-encoders are so much cheaper to run than cross-encoders.
   Then show that the "retrieve-then-rerank" design follows from that cost gap.
   It is forced by the numbers, not picked by taste.
5. Describe *siamese training* with a *contrastive objective*, and explain the
   role of *hard negatives*. (All three terms are explained in Section 5.)
6. Choose an embedding model by measuring it on your own task. Explain why a
   public leaderboard cannot make that choice for you.
7. Explain how everything in {{part:11}} and {{part:12}} rests on this chapter.

## 2. Why This Matters

**This is the chapter the rest of the book uses most.** Every retrieval system in
{{part:11}} depends on the design defined here. So does every RAG pipeline in
{{part:12}}. (*RAG*, retrieval-augmented generation, means a language model
that first looks up relevant documents and then writes its answer from them.)
Every semantic-search feature and every grouping of documents by meaning runs on
it too. If you read only one chapter of this part for its later value, read
this one.

**It also contains the part's most useful negative result.** A negative result
is a finding that something does *not* work. {{cite:reimers2019}} took BERT
straight out of the box, with no extra training. They made sentence vectors from
it in two ways: the CLS token, or the average of the token vectors. Both did
**worse** than simply averaging GloVe vectors on *semantic textual similarity*
(the task of scoring how close two sentences are in meaning). GloVe is an old
lookup table of word vectors. BERT is a contextual model with 110M parameters
(110 million learned numbers). Watching the big model lose to the lookup table
teaches you more than any benchmark table. In plain words: a representation that
is excellent for one job can be actively bad for another. The training objective
(the goal the model was trained to hit) decides which job it is good at.

**The bi-encoder/cross-encoder split is one of the most reusable design
patterns in the book.** It has the same shape as the cascade in
{{ch:nlp-extraction}}. It also has the same shape as speculative decoding in
{{part:23}}. In each case, a cheap stage with high *recall* (it rarely misses
anything relevant) sits in front of an expensive, precise stage. Where you split
the work between them is set by arithmetic, not by taste. Here the arithmetic is
clean enough to work out completely. Think of a hospital: a nurse checks every
patient quickly, and only the few who need it see the specialist.

**And it is where the contrastive objective from {{ch:nlp-static-embeddings}}
comes back.** A *contrastive objective* trains a model by pulling matching
pairs together and pushing non-matching ones apart. Negative sampling trained
word vectors this way in 2013. The same structure trains sentence encoders now:
attract the positive example, repel the sampled negatives. Once you see it is
the same objective, {{ch:emb-models}} will feel like a continuation, not a new
subject.

## 3. Prerequisites

You need {{ch:nlp-bert}} for the encoder, the CLS convention, and why MLM (masked
language modelling, BERT's fill-in-the-blank training) does not train a sentence
representation. You need {{ch:nlp-contextual}} for per-token contextual vectors
and the anisotropy first noted there. You need {{ch:nlp-static-embeddings}} for
the contrastive objective and the averaged-GloVe baseline. {{ch:math-norms}}
covers cosine similarity. {{ch:math-eigen}} and {{ch:ml-pca}} cover
principal-component analysis, which you will use to measure and remove
anisotropy. {{ch:ml-metrics}} covers ranking metrics. {{ch:tf-complexity}}
covers the encoder cost that drives the argument in
{{sec:6-mathematical-foundation}}.

## 4. Intuitive Explanation

You have 1,000,000 documents and a query. Which document answers it?

**The accurate way** is to show the model both texts at once. Attention can
then relate every query token to every document token. That is a
**cross-encoder**. It takes a *pair* of texts and returns a score. It is as
accurate as the encoder allows, because nothing is hidden from it.

It is also unusable. One million documents means one million forward passes
(full runs of the model) for every single query. At 10 ms each, that is about
three hours. Nobody waits three hours for a search result.

**The cheap way** works differently. You encode each document once into a
single vector, in advance. When a query arrives, you encode it into a vector
too. Then you compare the query vector with each document vector using a dot
product. That is a **bi-encoder**. The million documents are encoded once,
offline, before any user shows up. The query costs one forward pass, and a
million dot products take milliseconds.

The bi-encoder is less accurate, and for a precise reason: **the document was
encoded without knowing the query.** Its vector must be a summary that is useful
for every possible question. A fixed-size summary cannot keep everything. Think
of writing a one-line blurb for a book before you know what readers will ask
about it. Some detail someone needs will always be missing.

> NOTE: This is the same tradeoff as the fixed-size bottleneck in
> {{ch:tf-why-attention}}. There, the choice was "compress, then compare"
> versus "attend across both". Attention won, because the sequences were short
> enough to afford it. Here the corpus is a million documents, and you cannot
> afford it. The answer is to use both, one after the other.

**Retrieve then rerank.** The bi-encoder scores everything and keeps the top
100. The cross-encoder then scores those 100 properly and puts them in a new
order. That is one hundred forward passes instead of a million, and you keep
most of the accuracy. The design falls straight out of the arithmetic, and
{{sec:6-mathematical-foundation}} does the sums.

**Now the awkward part.** You have a pretrained BERT. It produces excellent
token vectors. Surely averaging them gives a good sentence vector? It does give
a sentence vector, but a bad one. It is worse than averaging GloVe vectors.
There are two reasons, and both can be fixed. First, nothing in
{{eq:mlm-objective}} ever asked the model for a sentence representation. Second,
the vectors are **anisotropic**: they are all crowded into a narrow cone, so
every pair of sentences looks similar. Fine-tuning with a contrastive objective
on pairs of sentences fixes both. That fine-tuned model is what people mean by
an "embedding model".

**The mental model:** a sentence embedding is a lossy summary. "Lossy" means it
throws some information away, like a compressed photo. It is optimised so that
*distance in the summary space* matches the relation you care about. Which
relation that is depends entirely on what you trained on. Here is where the
picture breaks down: "similar" is not one thing. Take a model trained to spot
paraphrases (two sentences that say the same thing). It will happily rank a
contradiction of your query above the actual answer. Why? A contradiction uses
nearly the same words and the same topic. "The shop opens at 9" and "The shop
does not open at 9" look almost identical to it.

## 5. Formal Explanation

### 5.1 Two architectures

**Cross-encoder.** Join the two texts together and score them jointly:

$$
s_{\text{cross}}(a,b) = \vec{w}\T\,f_\theta\big(\texttt{[CLS]}\ a\ \texttt{[SEP]}\ b\big)_{\texttt{[CLS]}}
$$ (eq:cross-encoder)

**Bi-encoder.** Encode each text separately, then compare the vectors
geometrically:

$$
s_{\text{bi}}(a,b) = \cos\big(g_\theta(a),\ g_\theta(b)\big),
\qquad g_\theta(x) = \text{pool}\big(f_\theta(x)\big)
$$ (eq:bi-encoder)

Here is the practical difference. {{eq:cross-encoder}} lets every token of $a$
attend to every token of $b$. {{eq:bi-encoder}} forbids any interaction until
each text has been squeezed down to $d$ numbers. In plain words: the
cross-encoder reads both texts side by side, while the bi-encoder only ever
compares two finished summaries.

**The bi-encoder is a strictly smaller hypothesis class.** A *hypothesis class*
is the set of all scoring functions a model type can possibly express. Anything
a bi-encoder can express, a cross-encoder can too: just set the cross-encoder to
ignore the interaction between the texts. The reverse is not true. So the
bi-encoder can never be more accurate. Its only advantage is speed, and speed is
the entire argument for it.

### 5.2 Pooling

You start with token vectors $\vec{h}_1,\dots,\vec{h}_T$, one per token. You
also have an attention mask $m_i$. The mask is 1 for a real token and 0 for
padding (filler added so all sentences in a batch have the same length). The two
common ways to pool are:

$$
\text{pool}_{\text{cls}} = \vec{h}_{\texttt{[CLS]}},
\qquad
\text{pool}_{\text{mean}} = \frac{\sum_{i} m_i\vec{h}_i}{\sum_i m_i}
$$ (eq:pooling)

CLS pooling just takes the vector at the special `[CLS]` position. Mean pooling
averages the vectors of the real tokens only.

**Mask-aware averaging is not optional.** Suppose you average over the padding
positions too. Then padding vectors get mixed into the sentence vector. How much
gets mixed in depends on the longest sentence in the batch. So the same sentence
gets different vectors in different batches. This bug is silent, and it makes
your results impossible to reproduce.

**Why mean pooling usually beats CLS without fine-tuning.** Nothing in
{{eq:mlm-objective}} trains `[CLS]` to summarise the sentence. In the original
BERT, `[CLS]` is trained by NSP (next-sentence prediction: guessing whether
sentence B really followed sentence A). {{cite:liu2019roberta}} showed that task
was useless ({{ch:nlp-bert}}). In models that dropped NSP, nothing trains
`[CLS]` at all. So `[CLS]` is an arbitrary position. Its vector was never
optimised for the job. The mean at least combines positions that *were*
optimised, even if for a different task.

After contrastive fine-tuning the gap mostly closes. Now something is training
the pooled vector directly.

### 5.3 Anisotropy

Define the **mean cosine similarity** of a set of vectors over a corpus. It is
the average cosine between every pair of different items:

$$
\bar{s} = \E_{x\ne y}\big[\cos(\vec{v}_x, \vec{v}_y)\big]
$$ (eq:mean-cosine)

Suppose the vectors were $d$-dimensional and pointed in random directions
evenly, which is called *isotropic*. Then $\bar{s} \approx 0$: on average, two
random vectors are unrelated. Pretrained contextual encoders do something else.
They give $\bar{s}$ that is large and positive. The vectors sit in a narrow cone
instead of filling the space. Picture a crowd all facing roughly north, instead
of facing every which way.

What you lose is *resolution*, not information. All similarities get squashed
into a short interval near $\bar{s}$. So the difference between a relevant and
an irrelevant document may be 0.86 against 0.84. A real signal is crushed into
the second decimal place. At that scale, floating-point noise and your choice of
cut-off threshold make results fragile. It is like trying to rank runners whose
times all fall within a hundredth of a second.

There are two standard fixes:

$$
\vec{v}' = \vec{v} - \bar{\vec{v}}
 \quad\text{(centering)},
\qquad
\vec{v}'' = \vec{v}' - \sum_{k=1}^{K}(\vec{v}'\T\vec{u}_k)\vec{u}_k
 \quad\text{(remove top-}K\text{ PCs)}
$$ (eq:anisotropy-fix)

Here $\vec{u}_k$ are the top principal components ({{ch:ml-pca}}), the
directions in which the vectors vary the most. The first fix, *centering*,
subtracts the average vector from every vector. The second also removes the top
few principal directions. Both are post-processing: you apply them after the
model has run. Both cost almost nothing. Both are made unnecessary by
contrastive fine-tuning, which produces a well-spread space directly.

### 5.4 Siamese training

{{cite:reimers2019}} fine-tunes one encoder that is applied twice, once to each
sentence. The two copies share the same weights, which is why it is called
*siamese* (like twins). It is trained on pairs of sentences. Three objectives are
used in practice.

**Classification** over an *entailment* dataset. Entailment data labels sentence
pairs as "follows from", "contradicts" or "neutral". The model uses this feature
vector:

$$
\vec{u} = g_\theta(a),\quad \vec{v} = g_\theta(b),
\qquad
P = \softmax\big(\mat{W}[\vec{u};\vec{v};|\vec{u}-\vec{v}|]\big)
$$ (eq:sbert-classification)

The $|\vec{u}-\vec{v}|$ term is the one that matters. It is the elementwise
difference between the two vectors, given to the model directly. Without it, the
classifier head would have to learn how to compare from the two vectors simply
stuck end to end. It does that badly.

**Regression** on graded similarity scores (for example, humans rating pairs
from 0 to 5). Here you minimise
$\big(\cos(\vec{u},\vec{v}) - y\big)^2$: the squared gap between the model's
cosine and the human score.

**Contrastive**, which is what modern embedding models use. Take a batch of $N$
positive pairs $(a_i, b_i)$, where each pair belongs together. For the first sentence of each pair,
treat the other $N-1$ documents in the batch as negatives (wrong matches):

$$
\Loss_i = -\log
 \frac{\exp\big(\cos(\vec{u}_i,\vec{v}_i)/\tau\big)}
      {\sum_{j=1}^{N}\exp\big(\cos(\vec{u}_i,\vec{v}_j)/\tau\big)}
$$ (eq:infonce)

In plain words: the loss is small when each sentence is much closer to its own
partner than to everyone else's partner.

**This is {{eq:negative-sampling}} with a softmax normalisation instead of
separate logistic terms.** It also uses *in-batch negatives* (the other items in
the same batch) instead of separately sampled ones. The temperature $\tau$
controls how sharply the loss separates near misses. A small $\tau$ makes the
model very sensitive to hard negatives, but training becomes unstable. A large
$\tau$ makes the model lazy about fine differences.

**Hard negatives are the main way to improve quality.** A random negative is
trivially easy to tell apart: different topic, different words. So it produces
almost no *gradient* (the learning signal that tells the model how to change). A
*hard negative* is on exactly the same topic but means something different. That
is where the useful signal is. In-batch negatives are free, but mostly easy.
Mined hard negatives (ones you search for on purpose) are expensive, and they
are mostly what matters. It is like a quiz: questions you already know teach you
nothing, and the tricky look-alike questions teach you the most.

### 5.5 Retrieve then rerank

$$
\text{top-}k \xleftarrow{\ \text{bi-encoder}\ } \text{corpus},
\qquad
\text{reorder} \xleftarrow{\ \text{cross-encoder}\ } \text{top-}k
$$ (eq:retrieve-rerank)

The first stage sets a limit on recall. A document the bi-encoder does not
retrieve can never be reranked into place. So you tune the first stage for
**recall@k** (the fraction of relevant documents that land in the top k). You
tune the second stage for precision at the very top. Choosing $k$ means choosing
where to spend. A larger $k$ raises the ceiling on recall, and it costs $k$
cross-encoder passes.

## 6. Mathematical Foundation

### 6.1 The cost asymmetry, derived

Let $n$ be the corpus size (the number of documents) and $q$ the number of
queries. Let $C_{\text{enc}}$ be the cost of one encoder forward pass, and
$C_{\text{dot}}$ the cost of one $d$-dimensional dot product.

**Cross-encoder over everything:** every query is paired with every document.

$$
C_{\text{cross}} = q\,n\,C_{\text{enc}}
$$ (eq:cross-cost)

**Bi-encoder:** encode the corpus once, then pay a little per query.

$$
C_{\text{bi}} = \underbrace{n\,C_{\text{enc}}}_{\text{offline, once}}
 + \underbrace{q\big(C_{\text{enc}} + n\,C_{\text{dot}}\big)}_{\text{per query}}
$$ (eq:bi-cost)

Now divide the per-query cost of one by the per-query cost of the other:

$$
\frac{C_{\text{cross}}^{\text{query}}}{C_{\text{bi}}^{\text{query}}}
 = \frac{n\,C_{\text{enc}}}{C_{\text{enc}} + n\,C_{\text{dot}}}
 \;\xrightarrow[\ n \to \infty\ ]{}\;
 \frac{C_{\text{enc}}}{C_{\text{dot}}}
$$ (eq:cost-ratio)

As the corpus grows very large, the ratio settles at a single value. **The
long-run advantage is exactly the cost of a forward pass divided by the cost of
a dot product.** Put in real numbers. For BERT-base at $T=128$ (sentences of 128
tokens), a forward pass is roughly
$2\times 110\text{M}\times 128 \approx 2.8\times 10^{10}$ FLOPs. A FLOP is one
basic arithmetic operation, so that is about 28 billion of them. A
768-dimensional dot product is about $1.5\times 10^3$ FLOPs, or about 1,500.

$$
\frac{C_{\text{enc}}}{C_{\text{dot}}} \approx \frac{2.8\times10^{10}}{1.5\times10^3}
 \approx 1.9\times 10^{7}
$$ (eq:seven-orders)

$\square$

**Seven orders of magnitude.** That means a factor of about ten million. This is
not a speed-up you add for polish. It is the difference between a system that
can exist and one that cannot. It is why every retrieval system has this shape.
Compare it with reading every book in a library to answer one question, versus
checking the catalogue cards.

### 6.2 The cascade cost

Now add reranking of the top $k$ documents. The per-query cost becomes:

$$
C_{\text{cascade}}^{\text{query}} = C_{\text{enc}} + n\,C_{\text{dot}}
 + k\,C_{\text{enc}}
 = (k+1)C_{\text{enc}} + n\,C_{\text{dot}}
$$ (eq:cascade-cost)

Compare it with the full cross-encoder's $n\,C_{\text{enc}}$. The saving is a
factor of about $n/(k+1)$. Take $n = 10^6$ (a million documents) and $k=100$.
The saving is roughly **10,000x**: ten thousand times cheaper. Meanwhile the
reranker still sees every candidate the retriever found.

The quality cost is limited by one quantity only:

$$
\text{accuracy}_{\text{cascade}} \le \text{recall@}k_{\text{bi}}
$$ (eq:recall-ceiling)

**Whatever the first stage misses is lost for good.** So you should judge the
retriever on recall@k, and never on precision@1 (whether the very first result
is right). Getting this wrong is the most common evaluation mistake in RAG
systems, and {{part:12}} comes back to it. In plain words: the first stage is a
net. Its job is to catch the answer somewhere in the haul, not to put it on top.

### 6.3 Why random vectors are nearly orthogonal, and pretrained ones are not

Take two independent vectors, each pointing in a random direction on the unit
sphere in $\R^d$. Their cosine similarity has mean 0 and variance $1/d$:

$$
\E[\cos] = 0,\qquad \Var[\cos] = \frac{1}{d}
$$ (eq:random-cosine)

So typical similarities are about $O(1/\sqrt{d})$. That is about $0.036$ at
$d = 768$. **In high dimensions, random directions are nearly orthogonal** (at
right angles to each other). In plain words: in a space with hundreds of
directions, two random arrows almost never point the same way.

Real pretrained encoder vectors give $\bar{s}$ far above this, and often above
$0.5$. That gap is anisotropy. {{eq:random-cosine}} gives you a reference point,
which turns anisotropy into a measurement instead of a gut feeling. You should
compare $\bar{s}$ against $0$ with a spread of $1/\sqrt{d}$, not against
nothing.

### 6.4 A worked cost comparison

Here are the numbers. Corpus $n = 10^6$ documents. Queries $q = 10^4$ per day.
$C_{\text{enc}} = 10$ ms per forward pass. $C_{\text{dot}} = 1$ ns per dot
product. Rerank depth $k = 100$.

**Full cross-encoder:**
$10^4 \times 10^6 \times 10\ \text{ms} = 10^{11}\ \text{ms} \approx 3.2$
**years of compute per day.** You would need more than three years of machine
time to serve a single day of queries.

**Bi-encoder:** offline, $10^6\times 10\ \text{ms} = 2.8$ hours, paid once. Per
query, $10\ \text{ms} + 10^6\times 1\ \text{ns} = 11$ ms. So a day costs
$10^4 \times 11\ \text{ms} = 110$ seconds, under two minutes.

**Cascade:** per query, $101\times 10\ \text{ms} + 1\ \text{ms} = 1.01$ s. So a
day costs $10^4\times 1.01\ \text{s} = 2.8$ hours.

Three architectures, spanning **years, hours, and minutes** for the same task.
The cascade wins back most of the cross-encoder's accuracy for about 0.1% of the
cost of a full cross-encoder pass. This arithmetic is so lopsided that there is
essentially one retrieval architecture in production everywhere.

## 7. Internal Mechanics

```mermaid {#fig:bi-vs-cross caption="Bi-encoder and cross-encoder. The bi-encoder's documents are encoded once, offline, and never see the query; the cross-encoder sees both texts in one forward pass and must therefore run per pair. The cascade uses the first to reduce the candidate set the second must consider."}
graph TD
  subgraph BI["bi-encoder — offline once, then dot products"]
    A1["document"] --> B1["encoder"] --> C1["pool → vector"] --> D1[("vector index")]
    A2["query"] --> B2["encoder<br/>same weights"] --> C2["pool → vector"]
    C2 --> E1["cosine against index<br/>~1 ns each"]
    D1 --> E1
    E1 --> F1["top-k candidates"]
  end
  subgraph CROSS["cross-encoder — per pair, at query time"]
    F1 --> G["[CLS] query [SEP] document"]
    G --> H["encoder<br/>full attention across both"]
    H --> I["score"] --> J["reordered top-k"]
  end
  style D1 fill:#dfe,stroke:#5a5
  style H fill:#fde,stroke:#c69
```

**What gets encoded when is not symmetric.** Documents are encoded at index
time, and their vectors are stored. Queries are encoded at request time. This
has a big consequence. If you change the model, you must **re-encode the entire
corpus**. For a large index, that is a migration project, not a quick
deployment. Label the index with the model version that produced it, and never
mix vectors from two models.

**Normalisation and the metric.** Suppose every vector is L2-normalised (scaled
to length 1). Then cosine similarity and the dot product give the same number.
Also, "maximum inner product search" (find the largest dot product) becomes
plain nearest-neighbour search. That is exactly what vector indexes are built
for ({{ch:emb-ann}}). So normalise once, when you write each vector, rather
than again and again at query time.

**Where the reranker's advantage comes from.** In the cross-encoder, attention
directly computes how each query token interacts with each document token. That
is precisely the term the bi-encoder deleted when it compressed each side on its
own. It accounts for the whole quality difference. It is also why the gap is
largest for queries whose relevance depends on one specific overlapping detail,
rather than on the general topic.

**Batch encoding.** Documents vary in length, and attention costs $O(T^2)$
({{ch:tf-complexity}}): double the length and the cost goes up four times. A
batch is padded to its longest member, so mixing long and short documents
wastes compute, and the waste grows quadratically. Sort documents by length
before batching. This often halves indexing time and changes nothing else.

## 8. Implementation

First, the pooling methods and a measurement of anisotropy, checked against the
{{eq:random-cosine}} reference:

```python {tier=A name=pooling-and-anisotropy}
"""Pooling strategies, and anisotropy measured against the isotropic baseline."""
import numpy as np

rng = np.random.default_rng(0)
N, T, D = 500, 24, 128


def mean_cosine(V):
    """Equation (eq:mean-cosine), over all distinct pairs."""
    U = V / (np.linalg.norm(V, axis=1, keepdims=True) + 1e-12)
    S = U @ U.T
    n = len(V)
    return float((S.sum() - np.trace(S)) / (n * (n - 1)))


def similarity_stats(V):
    U = V / (np.linalg.norm(V, axis=1, keepdims=True) + 1e-12)
    s = (U @ U.T)[np.triu_indices(len(V), 1)]
    return float(s.mean()), float(s.std()), float(s.min()), float(s.max())


def top_pc_share(V, k=1):
    """Fraction of total variance in the top k principal components."""
    Xc = V - V.mean(0)
    sv = np.linalg.svd(Xc, compute_uv=False)
    return float((sv[:k] ** 2).sum() / (sv ** 2).sum())


# 1. The isotropic reference: mean 0, standard deviation 1/sqrt(d).
iso = rng.normal(size=(N, D))
print(f"isotropic reference, d={D}")
print(f"  mean cosine      {mean_cosine(iso):+.4f}   (equation eq:random-cosine "
      f"predicts 0.0000)")
print(f"  predicted spread {1 / np.sqrt(D):.4f}")

# 2. An anisotropic representation: two shared directions with positive,
#    varying coefficients plus noise — the shape a pretrained encoder's
#    vectors empirically take.
c1 = rng.normal(size=D)
c1 /= np.linalg.norm(c1)
c2 = rng.normal(size=D)
c2 -= (c2 @ c1) * c1
c2 /= np.linalg.norm(c2)
aniso = (np.abs(rng.normal(1.5, 0.8, (N, 1))) * c1
         + np.abs(rng.normal(1.0, 0.6, (N, 1))) * c2
         + 0.12 * rng.normal(size=(N, D)))

# 3. The two fixes of equation (eq:anisotropy-fix), measured on three axes.
centred = aniso - aniso.mean(0)
_, _, Vt = np.linalg.svd(centred, full_matrices=False)
stripped = centred - (centred @ Vt[:2].T) @ Vt[:2]

print()
print(f"{'representation':<18} {'mean cos':>10} {'sd':>7} {'range':>16} "
      f"{'PC1 var share':>15}")
for name, V in [("raw", aniso), ("centred", centred),
                ("centred, -PC1,2", stripped), ("isotropic ref", iso)]:
    m, sd, lo, hi = similarity_stats(V)
    print(f"{name:<18} {m:>+10.3f} {sd:>7.3f} "
          f"{f'[{lo:+.2f}, {hi:+.2f}]':>16} {top_pc_share(V):>15.3f}")

print("""
Read the columns separately, because they do not agree.

  * Centering removes the high mean entirely and INCREASES the spread — the
    similarity score becomes usable again. This is the reliable fix.
  * Removing principal components leaves the mean where centering put it and
    SHRINKS the spread. It removed variance, and variance is not automatically
    noise. On a ranking task it can cost accuracy.

Anisotropy compresses the usable range of the similarity score. It does not
necessarily destroy the ranking, which is why a system can have a badly
anisotropic space and still retrieve acceptably — and why fixing the geometry
is not the same as fixing the retrieval.""")

# 4. Mean pooling must respect the attention mask.
H = rng.normal(size=(3, T, D))
lengths = np.array([20, 8, 3])
mask = (np.arange(T)[None, :] < lengths[:, None]).astype(float)

naive = H.mean(axis=1)
masked = (H * mask[..., None]).sum(1) / mask.sum(1, keepdims=True)

print(f"\n{'sentence':>9} {'true length':>12} {'padding in mean':>17} "
      f"{'cos(naive, masked)':>20}")
for i, L in enumerate(lengths):
    c = float(naive[i] @ masked[i]
              / (np.linalg.norm(naive[i]) * np.linalg.norm(masked[i])))
    print(f"{i:>9} {L:>12} {1 - L / T:>16.0%} {c:>20.3f}")
print("\nThe shorter the sentence, the more padding the naive mean absorbs — "
      "and the batch's longest member decides how much, so the same sentence "
      "gets a different vector in a different batch.")
```

Next, the cost model that {{sec:6-mathematical-foundation}} worked out. This
time it is computed by code rather than just stated:

```python {tier=A name=retrieval-cost-model}
"""Bi-encoder, cross-encoder, and the cascade. Equations (eq:cross-cost) onward."""

CORPUS = 1_000_000
QUERIES_PER_DAY = 10_000
ENCODER_MS = 10.0            # one forward pass over a 128-token pair
DOT_NS = 1.0                 # one 768-dimensional dot product
TOP_K = 100

enc_s = ENCODER_MS / 1000
dot_s = DOT_NS / 1e9

cross_query = CORPUS * enc_s
bi_query = enc_s + CORPUS * dot_s
cascade_query = (TOP_K + 1) * enc_s + CORPUS * dot_s

SECONDS_PER_DAY = 86_400


def human(seconds):
    for unit, size in [("years", 365 * 86400), ("days", 86400),
                       ("hours", 3600), ("minutes", 60)]:
        if seconds >= size:
            return f"{seconds / size:,.1f} {unit}"
    return f"{seconds:,.2f} seconds"


print(f"corpus {CORPUS:,}  queries/day {QUERIES_PER_DAY:,}  "
      f"encoder {ENCODER_MS} ms  top-k {TOP_K}\n")
print(f"{'architecture':<18} {'per query':>14} {'compute per day':>20} "
      f"{'index build':>14}")
for name, per_query, build in [
        ("full cross-encoder", cross_query, 0.0),
        ("bi-encoder only", bi_query, CORPUS * enc_s),
        ("cascade", cascade_query, CORPUS * enc_s)]:
    print(f"{name:<18} {human(per_query):>14} "
          f"{human(per_query * QUERIES_PER_DAY):>20} {human(build):>14}")

print(f"\ncost ratio, equation (eq:cost-ratio): "
      f"{enc_s / dot_s:,.0f}x  (a forward pass against a dot product)")
print(f"cascade saving over full cross-encoder: "
      f"{cross_query / cascade_query:,.0f}x")
print(f"real-time feasibility at 1 query: "
      f"cross {cross_query:,.0f} s, cascade {cascade_query:.2f} s, "
      f"bi {bi_query * 1000:.1f} ms")

# The recall ceiling of equation (eq:recall-ceiling).
print(f"\n{'recall@k of the retriever':<28} {'cascade accuracy ceiling':>26}")
for recall in [0.80, 0.90, 0.95, 0.99]:
    print(f"{recall:<28.2f} {recall:>26.2f}")
print("\nNo reranker can exceed the retriever's recall@k — which is why the "
      "first stage is tuned for recall and never for precision@1.")
```

Finally, contrastive training with in-batch negatives. It shows that hard
negatives are where the gradient (the learning signal) comes from:

```python {tier=A name=contrastive-sentence-training}
"""In-batch contrastive training — equation (eq:infonce) — and hard negatives."""
import math
import torch
import torch.nn as nn

torch.manual_seed(0)
D, N_TOPICS, DIM, TAU = 64, 8, 32, 0.07

# Synthetic sentence features: each topic has a centre, a "sentence" is that
# centre plus noise, and a positive pair is two sentences from one topic.
centres = torch.randn(N_TOPICS, D)
centres = centres / centres.norm(dim=1, keepdim=True)


def sample(topics, noise=0.12):
    return centres[topics] + noise * torch.randn(len(topics), D)


encoder = nn.Sequential(nn.Linear(D, 64), nn.Tanh(), nn.Linear(64, DIM))
opt = torch.optim.Adam(encoder.parameters(), lr=1e-2)


def embed(X):
    Z = encoder(X)
    return Z / (Z.norm(dim=1, keepdim=True) + 1e-9)


def infonce(a, b, tau=TAU):
    """Positives on the diagonal, every other column an in-batch negative."""
    S = embed(a) @ embed(b).T / tau
    return nn.functional.cross_entropy(S, torch.arange(len(a))), S


topics = torch.arange(N_TOPICS)
print(f"random-guess loss for {N_TOPICS} in-batch candidates = "
      f"log {N_TOPICS} = {math.log(N_TOPICS):.4f}")
for step in range(1, 401):
    loss, _ = infonce(sample(topics), sample(topics))
    opt.zero_grad()
    loss.backward()
    opt.step()
    if step in (1, 100, 200, 300, 400):
        print(f"step {step:>4}: InfoNCE loss {loss.item():.4f}")

# Did the space separate by topic?
with torch.no_grad():
    labels = topics.repeat_interleave(6)
    Z = embed(sample(labels))
    S = Z @ Z.T
    same = labels[:, None] == labels[None, :]
    off = ~torch.eye(len(labels), dtype=bool)
    within = S[same & off].mean().item()
    between = S[~same].mean().item()

print(f"\nmean similarity, same topic:      {within:+.3f}")
print(f"mean similarity, different topic: {between:+.3f}")
print(f"separation:                       {within - between:+.3f}")

# Where does the gradient come from? An easy batch versus a hard one.
with torch.no_grad():
    easy = infonce(sample(topics), sample(topics))                     # 8 topics
    zeros = torch.zeros(N_TOPICS, dtype=torch.long)
    hard = infonce(sample(zeros), sample(zeros))                       # all one topic

print(f"\n{'batch':<28} {'loss':>8} {'P(correct)':>12} {'gradient signal':>17}")
for name, (l, S) in [("random negatives (easy)", easy),
                     ("same-topic negatives (hard)", hard)]:
    pc = S.softmax(-1).diag().mean().item()
    print(f"{name:<28} {l.item():>8.4f} {pc:>12.3f} {1 - pc:>17.3f}")

print("\nAfter training, random negatives are perfectly separated: the loss is "
      "~0 and so is the gradient, so those batches teach nothing further. The "
      "hard batch is back at the random-guess baseline — all the remaining "
      "learning is there, which is why hard-negative mining is the main quality "
      "lever in an embedding model.")
```

## 9. Practical Example

Picture a documentation search over 200,000 pages. The team ships a bi-encoder
built on a pretrained BERT with mean pooling and no fine-tuning. The results are
poor in a telling way: everything is *topically* right and specifically wrong.
A query about "rotating API keys" returns twelve pages about API keys. None of
them is about rotation.

That symptom points to the cause. "On topic but not specific" is what a
bi-encoder does when its space was never trained to separate near neighbours.
The fixed-size summary kept the topic and threw away the detail. The space is
probably also anisotropic. The interesting question, which the measurement
below answers, is this: is anisotropy a second *cause* of the problem, or just a
second *symptom*?

Here are three interventions, from cheapest to most expensive:

```python {tier=A name=search-quality-interventions}
"""Three interventions on a weak bi-encoder, evaluated on recall@k and MRR."""
import numpy as np

rng = np.random.default_rng(3)
D, N_TOPICS, N_ASPECTS, PER_CELL = 64, 25, 8, 5
N_QUERIES, K = 200, 50

# Every document has a TOPIC ("API keys") and an ASPECT ("rotating", "creating").
# A query names both, and the distractors share its topic while differing in
# aspect — which is the 'twelve pages about API keys, none about rotation'
# situation, and the one bi-encoders actually fail at.
topic_vec = rng.normal(size=(N_TOPICS, D))
topic_vec /= np.linalg.norm(topic_vec, axis=1, keepdims=True)
aspect_vec = rng.normal(size=(N_ASPECTS, D))
aspect_vec /= np.linalg.norm(aspect_vec, axis=1, keepdims=True)

meta = np.array([(t_, a) for t_ in range(N_TOPICS) for a in range(N_ASPECTS)
                 for _ in range(PER_CELL)])
N_DOCS = len(meta)
docs = (topic_vec[meta[:, 0]] + 0.9 * aspect_vec[meta[:, 1]]
        + 0.10 * rng.normal(size=(N_DOCS, D)))

gold = rng.choice(N_DOCS, N_QUERIES, replace=False)
queries = (topic_vec[meta[gold, 0]] + 0.9 * aspect_vec[meta[gold, 1]]
           + 0.20 * rng.normal(size=(N_QUERIES, D)))

# The weak encoder: a bottleneck that keeps the topic and attenuates the aspect,
# plus a shared offset direction. That is a summary which preserved the topic
# and discarded the detail — plus anisotropy on top.
shared = rng.normal(size=D)
shared /= np.linalg.norm(shared)
aspect_basis = np.linalg.qr(aspect_vec.T)[0][:, :N_ASPECTS]


def weak_encoder(X):
    aspect_part = (X @ aspect_basis) @ aspect_basis.T
    return (X - aspect_part) + 0.10 * aspect_part + 2.5 * shared


def normalise(X):
    return X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-12)


def evaluate(dv, qv, k=10):
    S = normalise(qv) @ normalise(dv).T
    order = np.argsort(-S, axis=1)
    ranks = np.array([np.where(order[i] == gold[i])[0][0] for i in range(N_QUERIES)])
    mean_cos = float(
        (normalise(dv) @ normalise(dv).T)[np.triu_indices(N_DOCS, 1)].mean())
    return dict(r1=float((ranks == 0).mean()), r10=float((ranks < k).mean()),
                mrr=float((1 / (ranks + 1)).mean()), cos=mean_cos), S


results = {}
dv, qv = weak_encoder(docs), weak_encoder(queries)
results["1. as shipped"], _ = evaluate(dv, qv)

# Intervention A: centre the space — equation (eq:anisotropy-fix).
mu = dv.mean(0)
results["2. + centering"], _ = evaluate(dv - mu, qv - mu)

# Intervention B: also remove the top principal component.
Xc = dv - mu
_, _, Vt = np.linalg.svd(Xc, full_matrices=False)
strip = lambda X: X - (X @ Vt[:1].T) @ Vt[:1]
results["3. + remove PC1"], S3 = evaluate(strip(Xc), strip(qv - mu))

# Intervention C: rerank the top K with a scorer that sees both texts jointly
# and can therefore use the aspect dimensions the summary compressed away.
ranks = []
for i in range(N_QUERIES):
    cand = np.argsort(-S3[i])[:K]
    joint = -np.linalg.norm(docs[cand] - queries[i], axis=1)
    reordered = cand[np.argsort(-joint)]
    pos = np.where(reordered == gold[i])[0]
    ranks.append(int(pos[0]) if len(pos) else K + 1)
ranks = np.array(ranks)
results[f"4. + rerank top-{K}"] = dict(
    r1=float((ranks == 0).mean()), r10=float((ranks < 10).mean()),
    mrr=float((1 / (ranks + 1)).mean()), cos=results["3. + remove PC1"]["cos"])

print(f"{N_DOCS} documents, {N_QUERIES} queries, {N_TOPICS} topics x "
      f"{N_ASPECTS} aspects\n")
print(f"{'stage':<22} {'recall@1':>10} {'recall@10':>11} {'MRR':>8} {'mean cos':>10}")
for name, m in results.items():
    print(f"{name:<22} {m['r1']:>10.3f} {m['r10']:>11.3f} {m['mrr']:>8.3f} "
          f"{m['cos']:>10.3f}")

retriever_recall = float(np.mean(
    [gold[i] in np.argsort(-S3[i])[:K] for i in range(N_QUERIES)]))
print(f"\nretriever recall@{K} = {retriever_recall:.3f}   "
      f"<- the ceiling from equation (eq:recall-ceiling)")
print(f"reranked recall@10 = {results[f'4. + rerank top-{K}']['r10']:.3f}, "
      f"which cannot exceed it")

print("""
Three things in this table are worth more than the headline improvement.

  * Centering fixed the geometry completely (mean cosine 0.8 -> 0.0) and did
    NOT fix the retrieval. Removing a principal component made recall@1 very
    slightly worse. The anisotropy was real, and it was not the problem.
  * Reranking moved recall@1 by an order of magnitude, because the failure was
    information the bi-encoder's summary had discarded — which is exactly what
    a joint scorer can recover and a geometric fix cannot.
  * Reranked recall@10 is capped by the retriever's recall@50. The reranker
    reorders the candidate set; it can never add to it.""")
```

**The order matters, and so does the negative result.** The free
post-processing goes first because it costs nothing and *rules out* a geometry
problem. Here it does exactly that: it fixes the geometry and changes nothing
else. That is a useful outcome, not a wasted step. It tells the team the
anisotropy was cosmetic, only skin deep. The real loss was in the bottleneck,
and the reranker then confirms it.

The general point is worth saying plainly, because the popular version of this
advice is wrong: **anisotropy makes similarity scores uninformative, not
rankings incorrect.** If you set a cut-off on an absolute score, show the score
to a user, or compare it with human judgements, fix the anisotropy. If you are
just taking a top-$k$, it may cost you nothing at all. And removing principal
components throws away variance, which is sometimes real signal. In plain
words: if every runner's time is shifted by the same amount, the times look
odd, but the finishing order is unchanged.

Fine-tuning the encoder on in-domain pairs (query-document pairs from your own
documents) usually beats all three interventions. It is not shown here, because
it needs labelled data. It becomes the right answer once the team can produce a
few thousand query-document pairs.

> PRODUCTION TIP: "Everything is topically right and specifically wrong" is the
> signature of a bi-encoder failing in the way a cross-encoder fixes. If the
> failures were topically *wrong*, the problem is the retriever or the index,
> not the reranker. Adding a reranker will not help in that case.

## 10. Production Considerations

**Changing the embedding model means re-encoding the corpus.** Document vectors
can only be compared with query vectors from the same model. So an upgrade is a
migration. Build the new index alongside the old one. Check it on a held-out set
of queries (queries kept aside for testing). Then switch over. Store the model's
name and version in the index metadata, and refuse queries from a mismatched
encoder.

**Normalise at write time.** L2-normalising each vector once, when you index it,
turns the dot product into a cosine. It also lets the index use inner-product
search directly ({{ch:emb-ann}}).

**Dimensionality is a storage decision.** At $n = 10^7$ documents (ten million),
768-dimensional float32 vectors take 30 GB. At 384 dimensions stored as int8
(one byte per number), they take 3.8 GB, about an eighth as much.
{{cite:sanh2019}}-style distilled encoders (smaller models trained to copy a
bigger one) often produce smaller vectors with a small loss in quality. That
trade is usually worth it for the retrieval stage. It is not worth it for the
reranker, where quality is the whole point.

**Set $k$ from measured recall.** {{eq:recall-ceiling}} makes $k$ the accuracy
ceiling for the whole system. Measure recall@k on real queries and pick the
*knee*, the point where the curve stops rising steeply. Guessing 10 because it
looks tidy is the most common way to cap a RAG system's quality below what its
generator could do.

**Batch by length when indexing.** Attention cost grows quadratically with
length ({{ch:tf-complexity}}). So batching documents sorted by length typically
halves the time to build the index.

**What to monitor:**

- recall@k on a fixed, labelled set of queries, run daily;
- the distribution of top-1 similarity scores (if it shifts, the corpus has
  drifted or the encoder does not match the index);
- the abstention rate (how often the system declines to answer) if you use a
  score threshold;
- and index build time.

## 11. Common Mistakes

**Beginners:**

*Using `[CLS]` from a model that was not fine-tuned.* Nothing trained it to
summarise. Mean pooling is the better default, and a model actually trained for
the job beats both.

*Averaging over padding.* {{eq:pooling}} needs the mask. Without it, a
sentence's vector depends on what else happened to be in its batch.

*Comparing vectors from two different models.* The two spaces are unrelated. A
cosine similarity between them is a number with no meaning, like comparing a
price in rupees with a price in yen as if they were the same unit.

**Experienced practitioners:**

*Judging the retriever by precision@1.* {{eq:recall-ceiling}} says the
retriever's job is recall@k. Precision is the reranker's job. Tuning the first
stage for precision makes the whole cascade worse.

*Training only on in-batch negatives.* They are free, but mostly easy, so the
gradient fades quickly. Mined hard negatives hold the remaining quality. The
`contrastive-sentence-training` listing measures exactly this.

*Assuming "similar" is one relation.* A model trained on paraphrase pairs ranks
contradictions highly. That is because a contradiction uses almost the same
words and topic as the sentence it contradicts. If your task needs entailment
(does B follow from A?), train on entailment.

*Trusting a leaderboard to choose your model.* {{cite:muennighoff2023mteb}}
shows that no model wins everywhere, and that rankings depend on the task. A
popular leaderboard also attracts people tuning their models to it. Use it to
make a shortlist, then measure on your own queries.

*Reusing thresholds after an encoder change.* Score distributions shift with
the model. So a similarity threshold of 0.8 means something different
afterwards. Recalibrate it as part of the migration.

## 12. Failure Modes

**Anisotropy.** The vectors sit in a narrow cone, and all similarities crowd
near a high mean. *Symptom:* "everything is 0.85 similar to everything", and
thresholds that work one week and not the next. *Detection:* compare
{{eq:mean-cosine}} against the $1/\sqrt{d}$ reference of {{eq:random-cosine}}.
*Fix:* centering {{eq:anisotropy-fix}}, or contrastive fine-tuning. **Note what
this does not fix:** anisotropy damages the *score*, but a top-$k$ ranking may
be completely unaffected. {{sec:9-practical-example}} measures a case where the
geometry is badly anisotropic and correcting it changes retrieval by nothing.
Fix it when you set a threshold on the score, show the score, or compare it
with human judgement. Do not expect it to rescue a ranking.

**Topically right, specifically wrong.** The fixed-size summary kept the topic
and lost the detail that tells documents apart. *Symptom:* the failure in
{{sec:9-practical-example}}. *Fix:* a reranker, or fine-tuning on in-domain
pairs. *Not fixed by:* a larger $k$, which just retrieves more of the same.

**Recall ceiling.** The correct document is not in the top $k$, so no amount of
reranking can bring it back. *Symptom:* a RAG system that answers confidently
and wrongly, even though the answers are provably in the corpus. *Detection:*
measure recall@k directly, using queries whose answers you already know. This is
the single most under-diagnosed failure in RAG systems.

**Query and document lengths differ.** Queries are short and documents are
long. So their vectors come from different distributions, even with the same
encoder. *Symptom:* similarity scores that follow document length rather than
relevance. *Fix:* train with this length gap present, or use models designed
for it.

**Stale index.** The documents changed, and their vectors did not. *Symptom:*
retrieval that slowly gets worse, with no deployment to blame. *Detection:*
track how old the index entries are compared with when the source documents
were last changed.

**Score-threshold drift.** An absolute similarity threshold set on one corpus
does not carry over to another. It does not even carry over to the same corpus
after it grows. *Fix:* prefer relative rules over absolute thresholds. Examples
are a top-$k$, or a margin against the $k+1$th score (how far ahead a result is
of the next one).

## 13. Alternatives

{#tbl:similarity-architectures caption="Ways to score the similarity of two texts, by how much interaction between them the architecture allows. Interaction and cost move together, and the whole design space is a choice of where on that line to sit."}

| Architecture | Interaction | Query cost over n docs | Corpus precompute | Where it is used |
|---|---|---|---|---|
| Averaged static vectors | none | $n$ dot products | trivial | high-volume first pass |
| Bi-encoder | none until pooling | $1$ pass + $n$ dots | $n$ passes | retrieval, everywhere |
| Late interaction | token-level, after encoding | $n$ small matmuls | $n$ passes, $T$ vectors each | precision-critical retrieval |
| Cross-encoder | full, every token pair | $n$ passes | none possible | reranking a shortlist |
| Cascade | staged | $1 + k$ passes + $n$ dots | $n$ passes | production default |

The table orders the designs by how much the two texts get to interact. More
interaction costs more and gives more accuracy.

**What is approximating what.** The bi-encoder approximates the cross-encoder's
scoring function under a *rank constraint*. That means it is forced to split the
score into a product of two vectors, each computed on its own. Late interaction
loosens that limit. It keeps one vector per token and delays the comparison
until query time. That buys accuracy, but storage grows by a factor of $T$
(the number of tokens per document). Averaged static vectors approximate the
bi-encoder without running the encoder at all.

**Why the cascade is the answer nearly everywhere.**
{{eq:cascade-cost}} gives savings of $n/(k+1)$ against a full cross-encoder,
while the reranker still sees every candidate the retriever found. The only
design question left is $k$, and {{eq:recall-ceiling}} tells you how to choose
it.

## 14. Evaluation

**Is the implementation correct?**

1. **Pooling respects the mask.** The same sentence must produce exactly the
   same vector in a batch of 1 and in a batch of 64. This one-line test catches
   the most common bug in this chapter.
2. **Normalisation.** Every stored vector has length 1, if the index assumes
   it.
3. **Determinism.** Dropout (random switching-off of units, used in training)
   is disabled at inference. The same input gives bit-identical output.
4. **Encoder and index agree.** The index metadata names the model that built
   it, and the query encoder is that same model.

**Is the retrieval good?**

1. **Recall@k of the retriever**, on real queries with known answers. This is
   the main number, and {{eq:recall-ceiling}} is why.
2. **MRR or nDCG after reranking**, for end-to-end quality
   ({{ch:ml-metrics}}). Both reward putting the right answer near the top.
3. **Mean cosine** {{eq:mean-cosine}} as a health check on the geometry,
   compared against $1/\sqrt{d}$.
4. **A breakdown by type of query.** Overall retrieval metrics hide the exact
   failure this chapter is about. A system can score well on average and fail
   completely on queries whose answer depends on one telling detail.

**On benchmarks.** {{cite:muennighoff2023mteb}} tests models across eight types
of task and finds no model that wins everywhere. The ranking depends on which
task you measure. That is the evidence for refusing to answer "which embedding
model is best?" without first naming the task. Make a shortlist from the
leaderboard, then decide using your own queries. Also note that a widely used
leaderboard is one people tune their models against. That is
{{cite:wang2019glue}}'s story ({{ch:nlp-bert}}) happening again.

## 15. Advanced Concepts

**Late interaction.** {{maturity:ESTABLISHED}} Keep one vector per token
instead of one per document. At query time, compare them with a
maximum-similarity step: each query token finds its best-matching document
token. This wins back much of the cross-encoder's accuracy. The storage cost is
roughly $T$ times a bi-encoder's. For a large corpus, that storage is the limit
that actually bites.

**Matryoshka representations.** {{maturity:EMERGING}} Named after Russian
nesting dolls. You train so that the first $m$ dimensions of a vector are
themselves a usable embedding, for any $m$. Then one model can serve a cheap
64-dimensional first pass and an accurate 768-dimensional rerank. Two indexes
become one.

**Hard-negative mining.** {{maturity:ESTABLISHED}} Retrieve candidates with the
current model. Take the high-scoring ones that are *not* relevant and use them
as negatives. Then retrain. This is the main quality lever in embedding
training. It is why strong embedding models are trained in rounds rather than
in one pass.

**Instruction-aware embeddings.** {{maturity:EMERGING}} You put a short
description of the relation you want in front of the input, such as "represent
this passage for retrieval". That way one model can serve several meanings of
"similar". It is a direct answer to the "'similar' is not one thing" problem in
{{sec:11-common-mistakes}}.

**Embeddings from decoder-only models.** {{maturity:EMERGING}} Here you pool
the hidden states of a generative model, usually after a contrastive
fine-tune. It works competitively. It also breaks the neat story that encoders
own retrieval. What matters is less the architecture and more the objective the
vectors were trained under.

## 16. Connection to Previous Chapters

**Backwards.** {{ch:nlp-bert}} gave you the encoder and the `[CLS]` token.
{{sec:5-formal-explanation}} explains why that token falls short, and the
explanation is {{cite:liu2019roberta}}'s NSP result.
{{ch:nlp-static-embeddings}} gave you two things: the averaged-GloVe baseline
that beats BERT without fine-tuning, and the contrastive objective that
{{eq:infonce}} restates. {{ch:nlp-contextual}} first noted the anisotropy that
{{sec:5-formal-explanation}} finally deals with. {{ch:math-norms}} gave you
cosine similarity. {{ch:ml-pca}} gave you the component removal in
{{eq:anisotropy-fix}}. {{ch:tf-complexity}} gave you the encoder cost that
makes {{eq:seven-orders}} a precise seven-order-of-magnitude number rather than
a vague "expensive". And the fixed-size bottleneck of {{ch:tf-why-attention}} is
the bi-encoder's limitation, seen again at the scale of whole documents.

**Forwards.** {{ch:emb-what-they-are}} and {{ch:emb-similarity}} take this
geometry further. {{ch:emb-models}} shows how these encoders are trained at
scale. {{ch:emb-ann}} shows how the dot products in {{eq:bi-cost}} are made
*sublinear*, so you no longer compare the query with every single document.
{{ch:emb-reranking}} covers the second stage of {{eq:retrieve-rerank}} in full.
{{part:12}} builds on all of it. {{ch:rag-failures}} is largely a list of ways
{{eq:recall-ceiling}} gets broken in production. {{part:25}} treats choosing
benchmarks as a subject of its own.

## 17. Exercises

**Beginner**

1. Why is `[CLS]` a poor sentence representation without fine-tuning?
2. What is the cost of scoring one query against 1,000,000 documents with a
   cross-encoder at 10 ms per pair?
3. What does mean pooling need the attention mask for?

**Intermediate**

4. Use {{eq:cost-ratio}} to compute the bi-encoder's advantage for
   $C_{\text{enc}} = 5$ ms, $C_{\text{dot}} = 2$ ns.
5. A retriever has recall@10 of 0.85, and the reranker is perfect. What is the
   system's maximum accuracy? What does that tell you about where to spend
   effort?
6. Explain why {{eq:random-cosine}} makes anisotropy something you can measure,
   rather than just an impression.

**Advanced**

7. Prove that the bi-encoder's hypothesis class is a strict subset of the
   cross-encoder's. Then build a relevance function that no bi-encoder can
   express, at any dimension.
8. Derive the best $k$ for {{eq:cascade-cost}}, given a latency budget (a time
   limit per query) and a measured recall@k curve.
9. Explain why removing the top principal component helps similarity tasks,
   even though it throws away information. Say when it would hurt.

**Implementation**

10. Extend `pooling-and-anisotropy` with max pooling and with a learned
    attention pooling. Compare all four on a retrieval task.
11. Build the recall@k curve. For the synthetic corpus in
    `search-quality-interventions`, plot recall against $k$ from 1 to 500 and
    find the knee. Relate it to {{eq:cascade-cost}}.
12. Implement hard-negative mining. Train with in-batch negatives, retrieve
    candidates, and take the top-scoring non-relevant ones as negatives. Retrain,
    and measure the improvement over a second round.
13. Build the mask-correctness test from {{sec:14-evaluation}}: the same
    sentence in a batch of 1 and a batch of 64 must give identical vectors.
    Check that it fails against a deliberately naive mean.

**Reasoning**

14. A RAG system answers confidently and wrongly on questions whose answers are
    in the corpus. Give the three most likely causes, in order, and the
    measurement that tells them apart.
15. Explain why an embedding model trained on paraphrase pairs might rank a
    contradiction of the query above its answer. What should you train on
    instead?

## 18. Interview Questions

**Beginner**

1. What is a sentence embedding, and what is it for?
2. What is the difference between a bi-encoder and a cross-encoder?
3. Why can you not compare vectors from two different embedding models?

**Intermediate**

4. Why is BERT, straight out of the box, bad at sentence similarity?
5. What is anisotropy, and how would you detect it?
6. Explain retrieve-then-rerank and why it exists.

**Senior**

7. Design search over 10 million documents with a 200 ms time budget. Justify
   each component with arithmetic.
8. How do you choose an embedding model? What role does a leaderboard play?
9. Your retrieval quality got worse after an encoder upgrade. Walk through how
   you would find the cause.

**Systems**

10. How do you deploy a new embedding model over an existing 50-million-document
    index with no downtime?
11. What do you monitor in a production retrieval system, and what does each
    metric catch?

## 19. Research Questions

**How much of the bi-encoder gap comes from the objective rather than the
architecture?** The usual explanation is the fixed-size bottleneck. Test it:
keep the bottleneck fixed, vary only the training objective and the way
negatives are mined, and measure how much of the gap to a cross-encoder closes.
If most of it closes, the standard explanation is wrong.

**How many dimensions does the useful part of the space really need?**
Matryoshka results suggest a 64-dimensional prefix keeps much of the quality of
768. Measure the recall-versus-dimension curve on real corpora and find the
knee. The answer directly sets the storage cost of every vector index in
production.

**Can one embedding serve several meanings of similarity?** Instruction-aware
embeddings claim so. Test it in an adversarial way, meaning you try hard to
break it. Build pairs that are paraphrases under one instruction and
contradictions under another. See whether one model places them correctly under
both.

**Is the MTEB leaderboard still informative?** {{cite:muennighoff2023mteb}} is
now widely tuned against. That is the same process {{cite:wang2019glue}} showed
happening to GLUE. Measure how well leaderboard rank predicts performance on
fresh, unpublished retrieval tasks. A weak link would be worth knowing, and
nobody has established it yet.

## 20. Chapter Summary

A **cross-encoder** scores a pair of texts in one forward pass, with full
attention across both {{eq:cross-encoder}}. A **bi-encoder** encodes each side
separately and compares the resulting vectors {{eq:bi-encoder}}. Everything the
bi-encoder can express, the cross-encoder can too, so the bi-encoder cannot be
more accurate. It is faster, and {{eq:seven-orders}} shows by how much: roughly
seven orders of magnitude. That is the difference between a system that can
exist and one that cannot.

**Retrieve-then-rerank follows from that arithmetic, not from taste.** The
bi-encoder scores everything cheaply, and the cross-encoder reorders a
shortlist. The saving is about $n/(k+1)$ {{eq:cascade-cost}}. The one hard limit
is {{eq:recall-ceiling}}: the cascade's accuracy cannot beat the retriever's
recall@k. So you judge the first stage on recall, never on precision@1. Breaking
this rule is the most under-diagnosed failure in RAG systems.

**A pretrained encoder does not give good sentence vectors.**
{{cite:reimers2019}} found BERT without fine-tuning was worse than averaged
GloVe at semantic similarity, for two reasons. First, nothing in
{{eq:mlm-objective}} trains a sentence representation. `[CLS]` was trained by
NSP, which {{cite:liu2019roberta}} showed taught nothing useful. Second, the
vectors are anisotropic. They sit in a narrow cone, so all similarities crowd
near a high mean. {{eq:random-cosine}} gives the $1/\sqrt{d}$ reference that
turns this into a measurement. Centering and removing top components
{{eq:anisotropy-fix}} are free, partial fixes. Contrastive fine-tuning is the
real one.

**Siamese contrastive training** {{eq:infonce}} is {{eq:negative-sampling}} from
{{ch:nlp-static-embeddings}}, with a softmax normalisation and in-batch
negatives. It is the same objective that trained word vectors in 2013, now
training sentence encoders. Hard negatives are the main quality lever. Random
negatives are already well separated, so they give almost no gradient.

You cannot hand model choice over to a leaderboard.
{{cite:muennighoff2023mteb}} shows that no model wins everywhere, and that the
ranking depends on the task. Make a shortlist from the benchmark, then decide on
your own queries. And expect a widely used leaderboard to be tuned against.

## 21. Further Reading

{{cite:reimers2019}} is the paper this chapter is built on, and it is short.
Read §4 for the pooling comparison. Read §6 for the finding that matters most:
BERT's out-of-the-box sentence vectors doing worse than averaged GloVe. That
single table is the best warning you will find against assuming a bigger model
is better at every job.

{{cite:muennighoff2023mteb}} is best read as a set of tables. The whole argument
is in one observation: the rankings reshuffle from one task type to the next.
The useful lesson is a procedure, not a result: shortlist, then measure on your
own data.

{{cite:mikolov2013distributed}} is worth rereading at this point. Read §2.2 on
negative sampling, side by side with {{eq:infonce}}. They are ten years and
several model generations apart, yet the objective has the same shape. Seeing
that for yourself is worth more than being told it.

Read {{cite:sanh2019}} for the distillation that makes the retrieval stage
affordable at scale. The encoder in a bi-encoder is usually a distilled one, and
the reasoning is the cost argument of {{sec:10-production-considerations}}.

**Where to go next:** this is the last chapter of {{part:8}}. The part
assessment asks you to build a tokenizer from scratch and evaluate it honestly.
Then {{part:9}} leaves the encoder era behind for the models that replaced it.
It takes three things along: the tokenizer of {{ch:nlp-subword}}, the transfer
recipe of {{ch:nlp-contextual}}, and the retrieval architecture of this chapter.
The generative era inherited all three unchanged.
