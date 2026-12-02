---
id: fm-datasets
number: 81
part: IX
tier: full
status: draft
requires: [fm-pretraining, fm-what-they-are, nlp-preprocessing, ds-cleaning,
           ds-leakage, mle-splits, math-probability]
provides: [corpus-construction, quality-filtering, near-duplicate-detection,
           minhash, shingling, benchmark-contamination, data-mixture, mixture-weights,
           memorisation, provenance-of-data, perplexity-filtering]
citations: [gao2020pile, lee2022dedup, gunasekar2023, touvron2023llama,
            brown2020, radford2019, hoffmann2022chinchilla, bommasani2021]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Describe the five stages of a pipeline that builds a pretraining *corpus*
   (the full collection of training text). Say what each stage removes.
2. Implement *MinHash* with *locality-sensitive hashing* (LSH), two tricks for
   finding near-copies fast. Explain why removing only exact copies is not
   enough.
3. Derive the LSH collision probability. Choose the *bands* and *rows* settings
   to hit a target similarity threshold.
4. Explain what {{cite:lee2022dedup}} showed about duplication, memorisation and
   overlap between training and test data.
5. Detect *benchmark contamination* (test questions leaking into training data)
   using $n$-gram overlap. State the limits of that method.
6. Explain what a *data mixture* is, and why its weights are a modelling
   decision that nobody publishes.
7. Judge a claim about a model's ability, given what you can and cannot know
   about its training data.

## 2. Why This Matters

**This is the input to the most expensive computation in the book.**
{{ch:fm-what-they-are}} showed that nothing later can repair it. Adaptation
carries roughly $10^{-8}$ of pretraining's information
{{eq:adaptation-information-ratio}}. A flaw here is permanent.

**Deduplication is not housekeeping. It is a way to raise quality.**
*Deduplication* means removing repeated text. {{cite:lee2022dedup}} showed that
standard corpora are full of near-duplicates. Removing them gives models that
memorise less, with equal or better quality. Getting two benefits from one cheap
pipeline stage is unusual. Normally you have to trade one thing for another.

**Contamination weakens evaluation everywhere else in this book.** The same
paper found overlap between training and test data that made reported results
look better than they were. Every benchmark number from {{part:10}} through
{{part:28}} carries that warning. The only defences are testing on data created
after the training cutoff, or on data you made yourself.

**And this chapter has a hole in it that cannot be filled.** Nobody outside the
labs knows what is in the leading models' training data. That is not a gap in my
research. It is the state of the field, and pretending otherwise would be worse
than saying so. {{cite:gao2020pile}} exists precisely because someone decided
that was unacceptable.

## 3. Prerequisites

You will lean on these earlier chapters:

- {{ch:fm-pretraining}} for the training run that uses this corpus, and for the
  sampler whose position is part of the training state.
- {{ch:fm-what-they-are}} for why pretraining data decides what adaptation
  cannot fix.
- {{ch:nlp-preprocessing}} for normalisation and tokenization, which happen
  after this pipeline.
- {{ch:ds-cleaning}} for the general skill of deciding what to throw away.
- {{ch:ds-leakage}} for *leakage* (test information sneaking into training),
  which comes back here as contamination at corpus scale.
- {{ch:mle-splits}} for honest evaluation.
- {{ch:math-probability}} for the collision probabilities in
  {{sec:6-mathematical-foundation}}.

## 4. Intuitive Explanation

You need a trillion tokens. The web has them, and almost all of it is
unsuitable. There is navigation clutter (menus, footers), spam, filler text from
machine translation, adult content, and huge amounts of near-identical text. The
same news article is republished across four hundred sites. The same licence
header sits in a million code repositories.

The pipeline has five stages, and each one throws away more than you would
expect.

**Source.** Crawl the web yourself, or take an existing crawl. Add curated
collections: books, code, papers, reference works.

**Filter.** Drop anything that is not text you want to model. Tools include
language identification, length limits, symbol ratios and a quality signal. The
quality signal is the interesting one. A common trick is to train a cheap
classifier to tell your crawl apart from a corpus you consider high quality.
Then you keep what the classifier thinks looks like the good side.

**Deduplicate.** This is the most valuable stage, and the least obvious. Exact
duplicates are easy to find and rare. *Near*-duplicates are everywhere, and
they are what really matter. Two pages that differ only in a timestamp and an
advert are the same document as far as training is concerned.

**Decontaminate.** Remove anything that appears in the benchmarks you plan to
test on. Otherwise you are measuring memorisation and calling it ability. In
plain words: if the exam questions were in the textbook, a high score proves
little.

**Mix.** Decide how much of each source to include, and how many times. This
stage has the biggest effect on the final model and the least published
evidence.

> NOTE: The stages are not independent, and their order matters. If you
> deduplicate before filtering, you waste work on documents you will drop
> anyway. If you filter for quality before identifying the language, your
> quality classifier sees languages it was never trained on. Pipeline order is a
> design decision with a cost. Usually it is copied from somewhere rather than
> chosen.

**Why near-duplicates hurt.** A document that appears a hundred times is seen a
hundred times by the model. That is a hundred gradient steps pushing it to
memorise that text. It uses up budget that unique text would have used. And it
teaches the model to repeat that text word for word. That is a privacy problem,
a copyright problem and a quality problem all at once.

**The mental model:** building a corpus is a filtering problem. Every stage
trades *recall* (keeping all the good text) for *precision* (keeping only good
text). What you want to maximise is *unique, in-distribution, uncontaminated
tokens per dollar*. "In-distribution" means text like the text you care about.
Here is where that picture breaks down. "Quality" has no definition apart from
the model you are about to train. So the quality filter encodes somebody's
judgement about what good text looks like. That judgement then spreads into
everything the model does.

## 5. Formal Explanation

### 5.1 The pipeline as a sequence of filters

Let $\Data_0$ be the raw corpus. Each stage is a function
$\Data_{i} = F_i(\Data_{i-1})$ that keeps some of its input. The share it keeps
is its **yield**, $y_i = |\Data_i| / |\Data_{i-1}|$:

$$
\Data_{\text{final}} = F_{\text{mix}}\circ F_{\text{decon}}\circ F_{\text{dedup}}
 \circ F_{\text{filter}}\circ F_{\text{lang}}(\Data_0)
$$ (eq:corpus-pipeline)

The total yield is $y = \prod_i y_i$: all the stage yields multiplied together.
Reported yields from raw crawl to trainable tokens are around a few per cent. So
**the corpus you train on is a small, heavily selected subset of what you
started with.** And every selection is a modelling decision. In plain words: if
each of five sieves keeps half, only about 3 in 100 grains make it through.

### 5.2 Near-duplicate detection: shingles and Jaccard

You represent a document $d$ by its set of $k$-shingles. A *shingle* is a run of
$k$ tokens in a row. You take every such run:

$$
S_k(d) = \{\,d_{i:i+k}\ :\ 1 \le i \le |d| - k + 1\,\}
$$ (eq:shingles)

You measure similarity with the *Jaccard* score: the number of shared shingles
divided by the total number of different shingles across both documents.

$$
J(d_1,d_2) = \frac{|S_k(d_1)\cap S_k(d_2)|}{|S_k(d_1)\cup S_k(d_2)|}
$$ (eq:jaccard)

In plain words: 1 means the documents are identical, 0 means they share nothing.

Computing this for every pair of documents costs $O(n^2)$. That is impossible at
$n = 10^9$ documents, because a billion squared is far too many pairs. MinHash
plus LSH cuts the cost to roughly linear: it grows in step with the number of
documents.

### 5.3 MinHash

Take a random shuffling (*permutation*) $\pi$ of all possible shingles. Define
$h_\pi(d) = \min_{s\in S_k(d)} \pi(s)$. That is, after shuffling, find which of
the document's shingles comes first. The key property is:

$$
\Prob\big[h_\pi(d_1) = h_\pi(d_2)\big] = J(d_1,d_2)
$$ (eq:minhash-property)

**The chance that two documents' minimum hashes match is exactly their Jaccard
similarity.** The proof is in {{sec:6-mathematical-foundation}}.

Using $m$ independent hash functions gives each document a *signature*
$\vec{\sigma}(d)\in\mathbb{Z}^m$: a list of m whole numbers. Then

$$
\hat{J} = \frac{1}{m}\sum_{j=1}^{m}\Ind\big[\sigma_j(d_1) = \sigma_j(d_2)\big]
$$ (eq:minhash-estimator)

is an unbiased estimate of $J$, with variance $J(1-J)/m$. In plain words: count
how many of the m numbers match, and divide by m. The accuracy depends only on
the signature length, not on how long the documents are. That is like
estimating how similar two bags of marbles are by drawing the same number of
marbles from each, however big the bags.

### 5.4 Locality-sensitive hashing

Split the $m$-number signature into $b$ bands of $r$ rows each, so $m = br$. Two
documents become **candidates** (worth comparing properly) if they agree on
every row of at least one band. For similarity $s$:

$$
\Prob[\text{candidate}] = 1 - \big(1 - s^{\,r}\big)^{b}
$$ (eq:lsh-probability)

As the similarity $s$ rises, this makes an S-shaped curve. The curve turns sharply near
the threshold

$$
s^* \approx \left(\frac{1}{b}\right)^{1/r}
$$ (eq:lsh-threshold)

**$b$ and $r$ are the tuning knobs.** They trade *false positives* (flagging
different documents) against *false negatives* (missing real duplicates). A
larger $r$ makes the curve steeper. A larger $b$ moves the threshold lower.
{{sec:8-implementation}} measures the real curve rather than trusting the
approximation.

### 5.5 Contamination

Let $\mathcal{B}$ be a benchmark's test set. A training document $d$ is
*contaminated* if it shares a long enough $n$-gram (a run of n tokens) with any
test item:

$$
\text{contaminated}(d) \iff \exists\, t \in \mathcal{B}:\
 G_n(d)\cap G_n(t) \neq \emptyset
$$ (eq:contamination)

Here $G_n$ is the set of $n$-grams in a text. A typical $n$ is 8 to 13 tokens.

> WARNING: This only finds *word-for-word* overlap. It misses a paraphrase of a
> test item, a translation of it, or a discussion of its answer. Those are
> arguably worse: the model learns the answer without ever seeing the exact
> string. **Reported contamination rates are lower bounds**, so the true rate
> could be higher. Any statement like "we decontaminated against benchmark X"
> means only that exact $n$-gram matches were removed.

### 5.6 The data mixture

A corpus is a weighted combination of sources $\Data^{(1)},\dots,\Data^{(K)}$.
Each source has a sampling weight $w_k$ and an epoch count $e_k$ (how many times
it is repeated):

$$
\Data = \bigcup_{k=1}^{K} \big(\Data^{(k)}\big)^{\times e_k},
\qquad
w_k = \frac{e_k\,|\Data^{(k)}|}{\sum_j e_j\,|\Data^{(j)}|}
$$ (eq:data-mixture)

In plain words: each source's weight is its size times how often you repeat it,
as a share of the total.

The weights are a first-order modelling decision. They set how much code, how
much text in other languages, and how much of any field the model sees. And
**they are essentially unpublished for the leading models.**
{{cite:touvron2023llama}} is unusually specific, and it is the exception, not
the rule.

Note that $e_k > 1$ means repeating a source on purpose. That directly clashes
with {{cite:lee2022dedup}}'s deduplication result. Both practices are common.
The usual way to reconcile them: repeating a small, high-quality source on
purpose is not the same as failing to remove accidental web duplicates. But
nobody has mapped out exactly where the line falls.

## 6. Mathematical Foundation

### 6.1 Why MinHash works

Let $U = S_k(d_1)\cup S_k(d_2)$ be all shingles in either document, and let
$I = S_k(d_1)\cap S_k(d_2)$ be the shingles they share. Shuffle with a random
permutation $\pi$, where every ordering is equally likely. Look at the element of
$U$ that lands first. Every element of $U$ is equally likely to be that one.

Now, $h_\pi(d_1) = h_\pi(d_2)$ happens exactly when that first element lies in
$I$. If it is in $I$, it is in both sets, so it is the minimum of both. If it is
in $U\setminus I$, it belongs to only one document. That document then has a
smaller minimum than the other, so they do not match.

$$
\Prob\big[h_\pi(d_1) = h_\pi(d_2)\big] = \frac{|I|}{|U|} = J(d_1,d_2)
$$

$\square$

In plain words: the chance of a match is the chance that a random pick from all
the shingles lands on a shared one, which is exactly the Jaccard score.

**The estimator's cost does not depend on document length.** A signature is
always $m$ whole numbers, whatever the documents contain. That is what makes the
method usable on a corpus of billions.

### 6.2 The LSH S-curve

Within one band of $r$ rows, two documents agree on every row with probability
$s^r$. This follows from {{eq:minhash-property}}, assuming the hashes are
independent. So they fail to match in a band with probability $1 - s^r$. They
fail in all $b$ bands with probability $(1-s^r)^b$. One minus that gives
{{eq:lsh-probability}}.

$\square$

Here it is worked through with $m = 128$, $b = 32$, $r = 4$:

$$
s = 0.5:\ 1 - (1-0.5^4)^{32} = 1 - 0.9375^{32} = 0.87
$$

$$
s = 0.3:\ 1 - (1-0.3^4)^{32} = 1 - 0.9919^{32} = 0.23
$$

$$
s = 0.8:\ 1 - (1-0.8^4)^{32} = 1 - 0.5904^{32} \approx 1.000
$$

The threshold estimate {{eq:lsh-threshold}} gives $(1/32)^{1/4} = 0.42$. That
matches where the curve turns. **Documents that are 80% similar are caught
nearly always, and documents that are 30% similar mostly pass.** That is exactly
what you want. You catch republished articles, but you keep two separate
documents that happen to be on the same topic.

### 6.3 Why duplication costs more than its share of the budget

Suppose a fraction $\rho$ of a corpus is duplicated $c$ times on average. The
unique content is

$$
\text{unique fraction} = (1-\rho) + \frac{\rho}{c}
$$ (eq:unique-fraction)

With $\rho = 0.3$ and $c = 10$: $0.7 + 0.03 = 0.73$. So 27% of the training
budget buys nothing new.

But the harm to the loss is worse than the wasted budget. The duplicated
documents get $c$ times the gradient signal of unique ones. So the model's real
objective is tilted towards them:

$$
\Loss_{\text{effective}} = \sum_d \frac{c_d}{\sum_{d'} c_{d'}} \Loss(d)
$$ (eq:duplication-reweighting)

$\square$

In plain words: each document's share of the training goal is set by how many
copies of it exist, not by how useful it is.

**Duplication quietly changes the objective.** It gives extra weight to
whatever happens to be republished most: boilerplate, licences, popular
articles. That is the mechanism behind {{cite:lee2022dedup}}'s finding about
memorisation. It is also why deduplication improves quality, not just saves
compute. In plain words: if one song is on your playlist fifty times, you will
end up knowing it by heart, whether it is good or not.

## 7. Internal Mechanics

```mermaid {#fig:corpus-pipeline caption="The corpus pipeline. Yields compound, so a few per cent of the raw crawl survives to training. The deduplication and decontamination stages are the two that change model behaviour rather than merely reducing volume."}
graph LR
  A["raw crawl<br/>~10^15 bytes"] --> B["extract text<br/>strip boilerplate"]
  B --> C["language ID<br/>+ length, symbol ratios"]
  C --> D["quality filter<br/>classifier or perplexity"]
  D --> E["EXACT dedup<br/>hash the document"]
  E --> F["NEAR dedup<br/>MinHash + LSH"]
  F --> G["decontaminate<br/>n-gram vs benchmarks"]
  G --> H["mix + weight<br/>per-source epochs"]
  H --> I["tokenize, shard<br/>ch:nlp-subword"]
  style F fill:#dfe,stroke:#5a5
  style G fill:#fde,stroke:#c69
```

**Where the cost is.** Finding near-duplicates among $10^9$ documents is the
expensive stage, and it must be spread over many machines. Each document's
MinHash signature is computed on its own, so the work splits perfectly across
machines (*embarrassingly parallel*). The LSH banding step is a shuffle-and-group:
send documents with the same band to the same machine. That is why the whole job
fits naturally onto MapReduce-style systems.

**Quality filtering by perplexity.** A common approach goes like this. Train a
small language model on a reference corpus you trust. Use it to score every
candidate document. Keep the documents in a middle band of perplexity. Very high
perplexity means gibberish. Very low perplexity means boilerplate and repetition.
**Both ends are thrown away.** That surprises people who expect you to "keep the
most predictable text".

**Decontamination is per benchmark, so it is always incomplete.** You can only
decontaminate against benchmarks that exist when you build the corpus. A
benchmark published after your training cutoff is clean by design. That is
exactly why {{part:25}} recommends testing on data from after the cutoff.

**What the labs publish.** {{cite:gao2020pile}} lists 22 sources with their
sizes and weights. {{cite:touvron2023llama}}'s §2 gives proportions.
{{cite:brown2020}} gives a table of five sources with weights and epoch counts.
Beyond that, for today's leading models, the make-up of the data is not public.
{{cite:bommasani2021}}'s homogenisation argument turns that into a risk for the
whole system, not just a business secret.

## 8. Implementation

Here are MinHash and LSH from scratch, measured against the exact Jaccard score.

```python {tier=A name=minhash-lsh}
"""Near-duplicate detection: MinHash signatures, LSH banding, measured."""
import hashlib
from collections import defaultdict

import numpy as np

rng = np.random.default_rng(0)
SHINGLE_K, NUM_HASHES = 5, 128
BANDS, ROWS = 32, 4                    # BANDS * ROWS must equal NUM_HASHES
assert BANDS * ROWS == NUM_HASHES

MERSENNE = (1 << 61) - 1
coeffs = rng.integers(1, MERSENNE, size=(NUM_HASHES, 2))


def shingles(text, k=SHINGLE_K):
    """Equation (eq:shingles), over whitespace tokens."""
    toks = text.split()
    if len(toks) < k:
        return {" ".join(toks)}
    return {" ".join(toks[i:i + k]) for i in range(len(toks) - k + 1)}


def base_hash(s):
    return int(hashlib.blake2b(s.encode(), digest_size=8).hexdigest(), 16)


def signature(text):
    """m independent min-hashes — equation (eq:minhash-property)."""
    sh = np.array([base_hash(s) for s in shingles(text)], dtype=np.uint64)
    if len(sh) == 0:
        return np.zeros(NUM_HASHES, dtype=np.uint64)
    a, b = coeffs[:, 0][:, None], coeffs[:, 1][:, None]
    hashed = (a * sh[None, :].astype(object) + b) % MERSENNE
    return np.array([min(row) for row in hashed], dtype=object)


def exact_jaccard(t1, t2):
    s1, s2 = shingles(t1), shingles(t2)
    return len(s1 & s2) / len(s1 | s2)


def estimated_jaccard(sig1, sig2):
    """Equation (eq:minhash-estimator)."""
    return float(np.mean([x == y for x, y in zip(sig1, sig2)]))


BASE = ("the quarterly report shows revenue growth across all regions with "
        "particular strength in the enterprise segment and continued expansion "
        "of the subscription business during the period under review")


def perturb(text, fraction):
    """Replace a fraction of tokens — a stand-in for editorial variation."""
    toks = text.split()
    n = int(len(toks) * fraction)
    idx = rng.choice(len(toks), size=n, replace=False)
    for i in idx:
        toks[i] = f"tok{rng.integers(0, 999)}"
    return " ".join(toks)


print("MinHash estimate against exact Jaccard\n")
print(f"{'perturbation':>13} {'exact J':>9} {'estimated':>11} {'error':>8}")
sig_base = signature(BASE)
for frac in (0.0, 0.05, 0.15, 0.30, 0.50, 0.80):
    variant = perturb(BASE, frac)
    ex = exact_jaccard(BASE, variant)
    es = estimated_jaccard(sig_base, signature(variant))
    print(f"{frac:>12.0%} {ex:>9.3f} {es:>11.3f} {abs(ex - es):>8.3f}")

print(f"\nestimator standard error at J=0.5, m={NUM_HASHES}: "
      f"{(0.5 * 0.5 / NUM_HASHES) ** 0.5:.4f}")


def lsh_buckets(signatures):
    """Band the signatures; documents sharing any band are candidates."""
    buckets = defaultdict(list)
    for doc_id, sig in signatures.items():
        for band in range(BANDS):
            key = (band, tuple(sig[band * ROWS:(band + 1) * ROWS]))
            buckets[key].append(doc_id)
    pairs = set()
    for members in buckets.values():
        for i in range(len(members)):
            for j in range(i + 1, len(members)):
                pairs.add(tuple(sorted((members[i], members[j]))))
    return pairs


# Build a corpus with a known duplicate structure.
docs, truth = {}, {}
docs["orig"] = BASE
for name, frac in [("edit-0.5%", 0.005), ("edit-1%", 0.01), ("edit-2%", 0.02),
                   ("edit-5%", 0.05), ("edit-10%", 0.10), ("edit-20%", 0.20),
                   ("edit-40%", 0.40)]:
    docs[name] = perturb(BASE, frac)
    truth[name] = exact_jaccard(BASE, docs[name])
docs["unrelated"] = " ".join(f"q{i % 200}" for i in range(400))
truth["unrelated"] = exact_jaccard(BASE, docs["unrelated"])

sigs = {k: signature(v) for k, v in docs.items()}
candidates = lsh_buckets(sigs)

print(f"\nLSH with b={BANDS}, r={ROWS} "
      f"(threshold ~ (1/b)^(1/r) = {(1 / BANDS) ** (1 / ROWS):.2f})\n")
print(f"{'document':>11} {'exact J':>9} {'flagged':>9} {'predicted P':>13}")
for name in ("edit-0.5%", "edit-1%", "edit-2%", "edit-5%", "edit-10%",
             "edit-20%", "edit-40%", "unrelated"):
    s = truth[name]
    flagged = ("orig", name) in candidates or (name, "orig") in candidates
    predicted = 1 - (1 - s ** ROWS) ** BANDS      # equation (eq:lsh-probability)
    print(f"{name:>11} {s:>9.3f} {str(flagged):>9} {predicted:>13.3f}")

print("\nThe S-curve does the work: high-similarity documents are caught almost "
      "always, low-similarity ones almost never, and the transition is sharp "
      "enough to separate a republished article from an independent one on the "
      "same topic.")
```

Next, the duplication cost from {{eq:duplication-reweighting}}. This is the
argument that deduplication raises quality rather than just saving money:

```python {tier=A name=duplication-cost}
"""What duplication does to the training budget and to the objective."""
import numpy as np

rng = np.random.default_rng(1)

N_UNIQUE = 10_000
DUP_FRACTION = 0.30          # share of documents that are duplicated
DUP_COPIES = 10              # how many times each appears

# Build a corpus: most documents appear once, a subset appears many times.
n_dup_docs = int(N_UNIQUE * DUP_FRACTION)
counts = np.ones(N_UNIQUE, dtype=int)
counts[:n_dup_docs] = DUP_COPIES

total_docs = counts.sum()
unique_fraction = N_UNIQUE / total_docs
print(f"{N_UNIQUE:,} unique documents, {n_dup_docs:,} of them duplicated "
      f"{DUP_COPIES}x")
print(f"corpus as stored : {total_docs:,} documents")
print(f"distinct docs / stored docs : {unique_fraction:.3f}")
print(f"reads spent re-reading      : {1 - unique_fraction:.1%} of the budget\n")

# Equation (eq:duplication-reweighting): the effective objective weights.
weights = counts / counts.sum()
dup_share = weights[:n_dup_docs].sum()
print(f"duplicated documents are {n_dup_docs / N_UNIQUE:.0%} of unique content")
print(f"but receive {dup_share:.0%} of the gradient signal")
print(f"over-representation factor: {dup_share / (n_dup_docs / N_UNIQUE):.1f}x\n")

# Memorisation proxy: exposures determine how strongly a document is imprinted.
print(f"{'document class':<22} {'exposures':>10} {'relative imprint':>18}")
print(f"{'unique':<22} {1:>10} {1.0:>18.1f}x")
print(f"{'duplicated':<22} {DUP_COPIES:>10} {float(DUP_COPIES):>18.1f}x")

# What deduplication actually frees. It does not create data.
freed = total_docs - N_UNIQUE
print(f"At a fixed budget of {total_docs:,} document-reads:")
print(f"  with duplicates : {N_UNIQUE:,} distinct documents seen, "
      f"{freed:,} reads re-reading")
print(f"  after dedup     : the same {N_UNIQUE:,} seen in {N_UNIQUE:,} reads, "
      f"{freed:,} freed")
print(f"  those freed reads buy new content only if the corpus HAS more unique "
      f"documents.\n  Deduplication frees budget; it does not create data.")

print("""
Two effects, and the second is the one that matters. Deduplication frees budget
(the first effect, and it is merely a saving). It also removes an unintended
reweighting of the objective — equation (eq:duplication-reweighting) — that was
pushing the model toward whatever the web happens to republish most:
boilerplate, licences, syndicated articles. That is why removing duplicates
improves quality rather than just costing less.""")
```

And contamination detection, with its limits made visible:

```python {tier=A name=contamination-check}
"""n-gram contamination detection, and what it cannot see."""

N_GRAM = 8

BENCHMARK = [
    "what is the capital city of the republic of france in europe",
    "compute the derivative of the function f of x equals x squared plus three",
    "who wrote the novel one hundred years of solitude in nineteen sixty seven",
]

TRAINING_DOCS = {
    "clean-1": "the weather in paris is generally mild during the spring months",
    "clean-2": "derivatives measure how quickly a function changes at a point",
    "verbatim": ("a quiz question asks what is the capital city of the republic "
                 "of france in europe and the answer is paris"),
    "paraphrase": ("france is a european republic whose capital city is paris, "
                   "a fact commonly tested in geography examinations"),
    "answer-only": ("the answer to the famous solitude authorship question is "
                    "gabriel garcia marquez who published it in 1967"),
}


def ngrams(text, n=N_GRAM):
    toks = text.split()
    return {" ".join(toks[i:i + n]) for i in range(max(0, len(toks) - n + 1))}


bench_ngrams = set()
for item in BENCHMARK:
    bench_ngrams |= ngrams(item)

print(f"benchmark: {len(BENCHMARK)} items, {len(bench_ngrams)} distinct "
      f"{N_GRAM}-grams\n")
print(f"{'document':<14} {'overlap':>9} {'flagged':>9}  note")
for name, doc in TRAINING_DOCS.items():
    overlap = len(ngrams(doc) & bench_ngrams)
    flagged = overlap > 0
    note = ""
    if name == "paraphrase" and not flagged:
        note = "<- CONTAMINATED but invisible to n-grams"
    if name == "answer-only" and not flagged:
        note = "<- teaches the answer, no string overlap"
    print(f"{name:<14} {overlap:>9} {str(flagged):>9}  {note}")

detected = sum(1 for n, d in TRAINING_DOCS.items() if ngrams(d) & bench_ngrams)
truly_contaminated = 3          # verbatim, paraphrase, answer-only
print(f"\ndetected {detected} of {truly_contaminated} genuinely contaminated "
      f"documents -> recall {detected / truly_contaminated:.0%}")

# Sensitivity to n: shorter n-grams catch more and produce false positives.
print(f"\n{'n':>4} {'flagged docs':>13} {'note':<40}")
for n in (5, 8, 13, 20):
    bench_n = set()
    for item in BENCHMARK:
        bench_n |= ngrams(item, n)
    hits = sum(1 for d in TRAINING_DOCS.values() if ngrams(d, n) & bench_n)
    note = ("catches more, risks false positives" if n <= 5
            else "misses paraphrase and restatement")
    print(f"{n:>4} {hits:>13} {note:<40}")

print("""
Equation (eq:contamination) detects verbatim overlap and nothing else. The
paraphrase and the bare answer are contamination by any reasonable definition
and neither leaves an n-gram trace, so every published contamination rate is a
LOWER BOUND. "We decontaminated against benchmark X" means exact n-gram matches
were removed — which is worth doing and is not the same as a clean evaluation.""")
```

## 9. Practical Example

A team is putting together a corpus for continued pretraining. It is built from
ten years of internal engineering documents: design docs, incident reports, code
review threads and wiki pages. The instinct is that internal data is clean
because it is not the web. It is not clean. It is dirty in different ways, and
those ways are predictable.

```python {tier=A name=domain-corpus-audit}
"""Auditing a domain corpus before committing it to a training run."""
import numpy as np

rng = np.random.default_rng(4)

# A synthetic stand-in with the pathologies real internal corpora have.
TEMPLATE_HEADER = "confidential internal document do not distribute externally"
INCIDENT_BOILER = "incident severity impact detection mitigation follow up actions"

docs = []
# 1. Genuine unique content.
for i in range(600):
    docs.append(("unique", f"design note {i} " + " ".join(
        f"w{rng.integers(0, 400)}" for _ in range(60))))
# 2. Template-heavy documents: mostly identical boilerplate.
for i in range(300):
    docs.append(("templated", f"{TEMPLATE_HEADER} {INCIDENT_BOILER} "
                 + " ".join(f"w{rng.integers(0, 40)}" for _ in range(12))))
# 3. Machine-generated logs: high volume, near-zero information.
for i in range(400):
    docs.append(("generated", "timestamp service latency status code "
                 + " ".join(str(rng.integers(0, 9)) for _ in range(40))))
# 4. Verbatim copies (a doc pasted into several threads).
for i in range(120):
    docs.append(("duplicate", docs[i % 50][1]))

labels = [d[0] for d in docs]
texts = [d[1] for d in docs]
print(f"corpus: {len(docs):,} documents\n")


def token_entropy(text):
    """Low entropy signals templated or generated text."""
    toks = text.split()
    _, counts = np.unique(toks, return_counts=True)
    p = counts / counts.sum()
    return float(-(p * np.log(p)).sum())


def type_token_ratio(text):
    toks = text.split()
    return len(set(toks)) / max(len(toks), 1)


print(f"{'class':<12} {'n':>5} {'mean entropy':>14} {'mean TTR':>10} "
      f"{'verdict':<22}")
for cls in ("unique", "templated", "generated", "duplicate"):
    sel = [t for t, l in zip(texts, labels) if l == cls]
    ent = np.mean([token_entropy(t) for t in sel])
    ttr = np.mean([type_token_ratio(t) for t in sel])
    verdict = "keep" if ent > 3.5 and ttr > 0.7 else "filter or downweight"
    print(f"{cls:<12} {len(sel):>5} {ent:>14.3f} {ttr:>10.3f} {verdict:<22}")

# Exact duplicate detection is trivial and worth doing first.
seen, exact_dups = set(), 0
for t in texts:
    if t in seen:
        exact_dups += 1
    seen.add(t)
print(f"\nexact duplicates: {exact_dups} ({exact_dups / len(texts):.1%})")

# What survives, and what the corpus is actually worth.
keep = [t for t, l in zip(texts, labels) if l in ("unique",)]
unique_keep = set(keep)
raw_tokens = sum(len(t.split()) for t in texts)
kept_tokens = sum(len(t.split()) for t in unique_keep)
print(f"raw tokens        : {raw_tokens:,}")
print(f"tokens after audit: {kept_tokens:,}  "
      f"(yield {kept_tokens / raw_tokens:.1%})")

print(f"""
The yield is the number to take to the planning meeting. A corpus advertised as
{raw_tokens:,} tokens is worth {kept_tokens:,} for training purposes, and the
difference is templates, machine-generated logs, and copies — none of which a
document count reveals. Equation (eq:adaptation-information-ratio) says
continued pretraining needs on the order of 10^10 tokens to move what a model
knows; measure the real yield before assuming you have them.""")
```

**The general point:** every corpus is advertised by its raw size. What it is
really worth is its count of unique, in-distribution tokens. Those two numbers
differ by a large factor, and you can measure that factor in an afternoon.

> PRODUCTION TIP: Run the audit before the planning meeting, not after the
> training run. The most common result is that the corpus is an order of
> magnitude (ten times) smaller than advertised. That changes the decision from
> "continued pretraining" to "retrieval". It is much cheaper to learn that early.

## 10. Production Considerations

**Version the corpus, not just the model.** Record the source snapshot, the
pipeline version, the filter thresholds and the mixture weights. Without them, a
model cannot be reproduced. {{ch:mle-reproducibility}}'s habits apply here at a
scale where even re-running the pipeline is expensive.

**Deduplication must be spread across machines, and it is the pipeline's
biggest cost.** MinHash signatures split across machines easily. The LSH
grouping is a shuffle. Budget for it on purpose, rather than finding out the
cost later.

**Decontaminate against every benchmark you will report**, and record which
ones. Then say so in the write-up. A contamination claim without a list of
benchmarks is not really a claim.

**Keep a held-out slice from the same pipeline.** {{ch:fm-pretraining}} needs
it to catch pipeline faults. It must go through exactly the same processing.
Otherwise the comparison measures the pipeline, not the model.

**Licensing and provenance are engineering limits, not legal footnotes.** Which
sources are allowed? Must you honour requests to remove data? Can a source be
shared onward? All of these shape the pipeline's design. {{part:27}} covers this
properly. The point here is that these choices are made when you build the
corpus, and they are expensive to change later.

**What to log:** the yield of each stage; how big the duplicate clusters are;
token counts per source before and after each stage; and contamination hits per
benchmark. Yields are the health check. If a stage's yield changes between
runs, the input data has changed.

## 11. Common Mistakes

**Beginners:**

*Removing exact duplicates and calling it done.* Exact duplicates are the easy,
rare case. Near-duplicates are everywhere, and they are what
{{cite:lee2022dedup}} measured.

*Assuming more data is always better.* Duplicated and low-quality data does
active harm, through {{eq:duplication-reweighting}}. What you want to maximise is
unique in-distribution tokens, not bytes.

*Trusting a corpus's advertised size.* `domain-corpus-audit` shows the gap
between raw and usable, and it is usually large.

**Experienced practitioners:**

*Treating contamination detection as complete.* It gives a lower bound
({{sec:5-formal-explanation}}). Paraphrases and discussions of answers are
invisible to $n$-grams, and they are real contamination.

*Filtering only the high-perplexity end.* Both ends should go. Very low
perplexity is boilerplate. Keeping the most predictable text is the opposite of
what you want.

*Getting the pipeline order wrong.* Deduplicating before filtering wastes work.
Quality-filtering before language identification uses a classifier on languages
it was never trained on.

*Ignoring that the quality filter encodes a judgement.* Say a classifier learns
that "high quality" means "looks like this reference corpus". Then it brings
that corpus's mix of people, writing styles and topics into the model. That is
not a neutral step, and {{part:27}} is where it comes back.

## 12. Failure Modes

**Contamination discovered after publication.** Benchmark results are inflated,
and the model looks more capable than it is. *Detection:* re-run
{{eq:contamination}} against the released test sets. Better still, test on data
from after the cutoff. *This is the most serious failure in this chapter,
because it corrupts the evidence, not just the model.*

**Memorisation of duplicated content.** The model repeats training text word for
word. That is a privacy risk and a copyright risk at once. *Detection:* prompt
with the start of known training documents and measure how much of the rest it
reproduces exactly. *Cause:* {{eq:duplication-reweighting}}.

**A quality filter removing a group of people or a style of writing.** A
classifier trained to resemble a reference corpus keeps dropping dialects,
non-standard spelling and languages with little text online. *Symptom:* the
model works poorly for the groups that were filtered out of its training data.
*Detection:* measure the filter's yield for each group, not only overall.

**Mixture weights that nobody remembers choosing.** The weights were copied from
an earlier project and applied to a different corpus. *Symptom:* the model is
surprisingly strong or weak in some field. *Detection:* the per-source token log.

**Pipeline drift between runs.** A source changes its format, and the extractor
quietly starts producing damaged text. *Symptom:* one stage's yield moves
between runs. *This is why you log yields.*

**Over-filtering.** Harsh thresholds give a small, uniform and very clean
corpus, and a model that is narrow. You cannot see this failure in the pipeline
numbers. Every yield looks fine, because each stage is doing exactly what it was
told.

## 13. Alternatives

{#tbl:dedup-methods caption="Ways to find duplicate content, by what they catch and what they cost. Only the first is cheap enough to skip thinking about; the rest trade recall against compute, and the last catches what none of the others can."}

| Method | Catches | Cost | Misses |
|---|---|---|---|
| Exact hash | byte-identical | $O(n)$ | anything edited at all |
| Suffix array | long exact substrings | $O(n\log n)$, high memory | reordered or reworded text |
| MinHash + LSH | high Jaccard | $O(n)$ approx | paraphrase, translation |
| SimHash | high cosine on features | $O(n)$ | same as MinHash |
| Embedding + ANN | semantic near-duplicates | encoder pass per doc | nothing much — but costs a forward pass each |

**What really differs.** The first four are all *lexical*: they compare the
surface text, using different similarity measures. None of them catches a
document that says the same thing in different words. Embedding-based detection
({{part:11}}) does catch that. The price is running an encoder over the whole
corpus. At $10^9$ documents, that costs about as much as a training run. That is
why it is used on curated subsets, not raw crawls.

**For quality filtering**, there are three options. You can use a classifier
compared against a reference corpus. You can use perplexity bands from a small
model. Or you can use hand-written rules (symbol ratios, line lengths, whether
common words like "the" appear). All three are used in real systems. The rules
are the easiest to inspect and the least effective. The classifier is the most
effective and the hardest to inspect. That is exactly the trade-off
{{part:27}} cares about.

## 14. Evaluation

**Is the pipeline correct?**

1. **Each stage's yield** is within its expected range, and stable between
   runs.
2. **Deduplication recall and precision**, measured against a hand-labelled set
   of known duplicates. The `minhash-lsh` listing is that measurement in
   miniature.
3. **Round-trip integrity.** You can trace any extracted text back to its
   source. That is what makes removal requests possible to act on.
4. **Contamination hits per benchmark**, reported as a count, not a yes or no.

**Is the corpus any good?** You can only answer this by training. That is the
uncomfortable part of the chapter. A corpus's quality is defined by the model it
produces, and each round of feedback costs a training run. The practical answer
is to use stand-ins: train small models on candidate mixtures and compare them.
That is in effect what {{cite:gunasekar2023}} did, and it is the strongest
method available.

**What can you actually know about someone else's corpus?** For an open corpus,
you know its documented make-up. For a leading closed model, you know almost
nothing. Any claim about *why* such a model behaves a certain way that depends on
its training data is a guess. Say so when you write it.

## 15. Advanced Concepts

**Synthetic and curated data.** {{maturity:EMERGING}}
{{cite:gunasekar2023}} generates and selects text for its teaching value. At
small sizes it beats what scaling laws predict. The contamination worries it
raised are part of the result and belong next to it.

**Data-constrained scaling.** {{maturity:EMERGING}} What do you do when you run
out of unique tokens before you run out of compute? Repeating data for a few
epochs hurts only a little, up to a point. Beyond that point, more repeats make
things worse. This is the direct clash with {{cite:lee2022dedup}} noted in
{{sec:5-formal-explanation}}.

**Learned data selection.** {{maturity:RESEARCH FRONTIER}} You choose training
documents by their measured effect on the final loss, rather than by a quality
stand-in. The obstacle is that measuring that effect needs training.

**Machine unlearning.** {{maturity:RESEARCH FRONTIER}} This means removing a
document's influence after training, without training again. Removal requests
drive it directly. Current methods do not give the guarantee that this use needs.

**Model collapse from synthetic data.** {{maturity:EMERGING}} More and more web
text is written by models. So training on the web partly means training on
earlier models' output. Whether this makes models worse over generations is being
actively studied and is not settled. In plain words: it is like photocopying a
photocopy.

## 16. Connection to Previous Chapters

**Backwards.** {{ch:fm-pretraining}} uses this pipeline's output. Its sampler
draws from the end of {{fig:corpus-pipeline}}. {{ch:fm-what-they-are}}'s
{{eq:adaptation-information-ratio}} is why flaws here are permanent.
{{ch:ds-leakage}} introduced leakage in a single dataset. Contamination is the
same failure at corpus scale. The difference is that the test set is public and
the training set is not. {{ch:mle-splits}} required honest evaluation, and
{{eq:contamination}} is the corpus-scale defence of it. {{ch:nlp-subword}} is the
stage after this one. {{ch:nlp-preprocessing}}'s normalisation must be identical
here and when serving.

**Forwards.** {{ch:fm-scaling-laws}} assumes a token budget, and this chapter
decides how big that budget really is. {{ch:emb-ann}} extends the LSH of
{{eq:lsh-probability}} into *approximate nearest-neighbour search*: the same
technique doing a different job. {{part:25}} carries the contamination warning
for every benchmark it discusses. {{part:27}} takes up the judgements hidden in
the filter as a fairness question.

## 17. Exercises

**Beginner**

1. Compute the Jaccard similarity of the 3-shingle sets of "the cat sat on the
   mat" and "the cat sat on a mat".
2. Why is removing only exact duplicates not enough? Give a concrete pair of
   documents.
3. In a corpus, 30% of documents are duplicated 5 times. What fraction of the
   training budget buys new content?

**Intermediate**

4. Use {{eq:lsh-probability}} to compute the candidate probability at $s=0.6$
   for $b=20, r=6$ and for $b=50, r=3$. Which setting lets more pairs through,
   and why?
5. Choose $b$ and $r$ for $m=100$ to give a threshold near 0.7. Check it with
   {{eq:lsh-threshold}}.
6. Explain why both the high and low ends of perplexity are filtered out.

**Advanced**

7. Prove {{eq:minhash-property}}. Find where the argument needs $\pi$ to be a
   uniformly random permutation.
8. Derive {{eq:duplication-reweighting}}. Explain why counting the wasted budget
   alone does not capture the effect.
9. Design a contamination detector that catches paraphrases. State its risk of
   false positives, and why that risk might be unacceptable.

**Implementation**

10. Extend `minhash-lsh` to measure the precision and recall of the LSH
    candidate set against exact Jaccard at a threshold of 0.7. Use a corpus of
    1,000 synthetic documents. Sweep $b$ and $r$ and plot the operating curve.
11. Implement exact long-substring deduplication using a suffix array. Compare
    what it catches with what MinHash catches on the same corpus.
12. Implement perplexity filtering. Train a small model on a reference corpus,
    score candidates, and show that both ends contain text you would not want.
13. Build the per-stage yield dashboard from
    {{sec:10-production-considerations}} over a synthetic pipeline. Change the
    format of one source and show which yield moves.

**Reasoning**

14. {{cite:lee2022dedup}} says remove duplicates. {{eq:data-mixture}}'s
    $e_k>1$ says repeat good sources on purpose. Reconcile these. State what
    experiment would find the boundary between them.
15. A model scores highly on a benchmark published before its training cutoff.
    List the possible explanations, and say what evidence would tell them apart.

## 18. Interview Questions

**Beginner**

1. What are the stages of a pretraining data pipeline?
2. What is a near-duplicate, and why does it matter?
3. What is benchmark contamination?

**Intermediate**

4. Explain MinHash. Why does the estimator's cost not depend on document length?
5. How do you tune LSH bands and rows, and what do they trade off?
6. Why does deduplication improve quality, not just save compute?

**Senior**

7. You have a domain corpus and want to continue pretraining. Walk through the
   audit you would do before committing.
8. How would you decide the mixture weights for a corpus of code and prose?
9. A published model scores well on a benchmark. What would make you doubt it,
   and what would settle the doubt?

**Systems**

10. Design deduplication over $10^9$ documents. Cover parallelism, memory and
    the shuffle.
11. How do you make a training corpus reproducible and auditable? Include
    honouring a removal request two years later.

## 19. Research Questions

**Where is the line between harmful duplication and useful repetition?**
{{cite:lee2022dedup}} says remove duplicates. Standard practice repeats curated
sources. Both cannot be right in every case. Measure final quality as a function
of the epoch count, separately for high- and low-quality sources, and find where
they cross.

**How much contamination goes undetected?** Every published rate uses $n$-gram
overlap and is a lower bound. Build a detector that catches paraphrases. Run it
on an open corpus against public benchmarks. Report the ratio of meaning-level
contamination to word-level contamination. If it is large, much of the
evaluation literature needs re-reading.

**What does the quality filter actually select for?** Train two models on the
same crawl. Filter one with a quality classifier and the other with hand-written
rules only. Measure performance for each dialect and each writing style. The idea
that quality filtering imports the reference corpus's mix of people can be tested,
and mostly has not been.

**Does model-written text in the corpus make later generations worse?** More
and more web text is written by models. Simulate the loop at small scale over
several generations, with realistic mixing ratios. Measure whether things get
worse at ratios similar to the real web.

## 20. Chapter Summary

A pretraining corpus is built by a pipeline of filters
{{eq:corpus-pipeline}}: source, filter, deduplicate, decontaminate, mix. The
stage yields multiply together, so only a few per cent of the raw crawl
survives. Every stage is a modelling decision, and
{{eq:adaptation-information-ratio}} means none of them can be corrected later.

**Near-duplicate detection is the pipeline's most valuable stage.** Exact
matches are easy and rare. The common case is documents that differ only in a
timestamp or an advert. MinHash lets you estimate similarity using a fixed
amount of space, whatever the document length. It works because the chance that
two documents' minimum hashes match is exactly their Jaccard similarity
{{eq:minhash-property}}. LSH banding turns the all-pairs problem into a roughly
linear one, with a tunable S-curve {{eq:lsh-probability}}. The curve is sharp
enough to catch a republished article while letting through two separate
documents on the same topic.

**Deduplication improves quality, not just cost.** The budget argument
{{eq:unique-fraction}} is the smaller half. The larger half is
{{eq:duplication-reweighting}}. Duplicated documents get proportionally more
gradient, so duplication quietly tilts the objective towards whatever the web
republishes most. That is the mechanism behind {{cite:lee2022dedup}}'s
memorisation result.

**Contamination detection gives a lower bound, and you should always describe it
as one.** {{eq:contamination}} finds word-for-word $n$-gram overlap. A
paraphrase, a translation or a discussion of the answer is contamination that
leaves no word-level trace, as `contamination-check` shows. Every benchmark
number in the rest of this book carries that warning. The lasting defences are
testing on data from after the cutoff, or on data you made yourself.

**The mixture weights are the most important unpublished numbers in the
field.** {{eq:data-mixture}} writes them down explicitly. {{cite:gao2020pile}}
and {{cite:touvron2023llama}} are the notable exceptions to their being secret.
For the leading models, you cannot know from outside what is in the training
data. So any explanation of such a model's behaviour that depends on its corpus
is a guess, and you should say so.

## 21. Further Reading

{{cite:lee2022dedup}} is the essential paper here, and it is short. Read §3 for
the methods and §5 for the finding about overlap between training and test data.
That finding matters well beyond this chapter. It is a rare paper whose result
makes your models better *and* your evaluations more honest.

{{cite:gao2020pile}} is best read as a table. §2's list of 22 sources with
sizes and weights is the real content. What matters is that it exists at all.
Compare how specific it is with any leading model's description of its data.

{{cite:touvron2023llama}}'s §2 is two pages long. It is the most specific public
description of a modern pretraining mixture. Read it next to
{{cite:brown2020}}'s Table 2.2. Notice that both are far more detailed than
anything published since.

{{cite:gunasekar2023}} is the source for the data-quality argument. Read it with
some doubt: the contamination worries are real, and the benchmark is narrow. But
take seriously the point that the scaling laws contain no data-quality term at
all.

**Where to go next:** {{ch:fm-scaling-laws}} takes the corpus this chapter builds
and the run {{ch:fm-pretraining}} describes. It answers the question both of them
took for granted: how big a model, trained on how many tokens?
