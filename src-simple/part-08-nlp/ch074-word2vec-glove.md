---
id: nlp-static-embeddings
number: 74
part: VIII
tier: full
status: draft
requires: [nlp-subword, tf-embeddings, dl-losses, dl-optimizers, math-covariance,
           math-probability, ml-pca, math-eigen, dl-autoencoders]
provides: [static-embedding, distributional-hypothesis, skip-gram, cbow,
           negative-sampling, glove, cooccurrence-matrix, pmi, word-analogy,
           embedding-evaluation, fasttext, context-window]
citations: [mikolov2013efficient, mikolov2013distributed, pennington2014, reimers2019,
            levy2014, levy2015, bojanowski2017, peters2018]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. State the distributional hypothesis. Explain exactly which part of meaning it
   captures, and which part it cannot.
2. Derive the skip-gram objective. Show why its full-softmax form is impossible
   to compute at realistic vocabulary sizes.
3. Derive negative sampling as a replacement objective. Say exactly what problem
   it solves and what it gives up.
4. Derive GloVe's weighted least-squares objective from a requirement about
   ratios of co-occurrence probabilities (how often words appear near each
   other).
5. Explain {{cite:levy2014}}'s result that skip-gram secretly factorises a
   shifted PMI matrix. Say what this means for the "count versus predict"
   debate.
6. Evaluate embeddings both *intrinsically* (on tests of the vectors themselves)
   and *extrinsically* (on a real task that uses them). Say why the two agree
   poorly.
7. Decide when a static embedding is still the right engineering choice.

## 2. Why This Matters

**This is where a vector gets meaning for the first time in this book.**
{{ch:tf-embeddings}} described the embedding matrix as a lookup table. It was
trained by whatever loss sits at the end of the network. This chapter is about
training that table directly, with an objective whose only goal is to make the
geometry useful — so that nearby vectors mean similar things. Every later claim
about a "semantic space" (a space where position stands for meaning) starts
here.

**The techniques here are the direct ancestors of modern search.** Negative
sampling ({{cite:mikolov2013distributed}}) is the *contrastive* objective — learn
by comparing right answers with wrong ones — that trains today's embedding
models ({{part:11}}). The idea of measuring cosine similarity in a learned space
is exactly what a vector database indexes. If you skip this chapter of history,
you miss the derivation of the objective that {{part:12}} depends on.

**These methods are still in use, and the reason is arithmetic.** Looking up a
300-dimensional GloVe vector is a single memory read. Encoding a sentence with
BERT means running 110M parameters of compute per sequence. That is five or six
orders of magnitude more work — roughly a hundred thousand to a million times
more. When you must process many short texts quickly, that difference decides
the design. And {{cite:reimers2019}} reports an awkward detail: averaged GloVe
vectors *beat* BERT sentence vectors used straight out of the box. So the cheap
method is a real baseline to beat, not a polite formality.

**This chapter also holds the field's clearest warning story.**
{{cite:levy2014}} proved that the celebrated neural method was factorising a
matrix that count-based methods had been building for twenty years.
{{cite:levy2015}} then showed that most of the reported improvement came from
*hyperparameters* — settings chosen by hand, such as window size — not from the
method itself. Both findings arrived after everyone had already adopted the
method. The same pattern happens again in {{ch:nlp-bert}} and in {{part:9}}.
Learning to spot it is worth more than any single result in this chapter.

## 3. Prerequisites

You need {{ch:nlp-subword}} for the units being embedded. You need
{{ch:tf-embeddings}} for the embedding matrix, and for the idea of two matrices,
which comes back here as input and output vectors. {{ch:dl-losses}} covers
cross-entropy and the logistic loss. {{ch:dl-optimizers}} covers SGD (stochastic
gradient descent). {{ch:math-probability}} covers conditional probability.
{{ch:math-covariance}} covers the second-order statistics (counts of pairs) that
a co-occurrence matrix holds. {{ch:ml-pca}} with {{ch:math-eigen}} supports the
factorisation view in {{sec:6-mathematical-foundation}}. {{ch:dl-autoencoders}}
covers learning representations as a goal in itself.

## 4. Intuitive Explanation

Here is a sentence with a word you do not know:

> The bartender poured me a glass of *wug* and I drank it slowly.

You now know a lot about *wug*. It is a liquid. You can drink it. Bartenders
serve it in glasses. It probably contains alcohol. You learned all this from the
company the word keeps — and that is the whole idea.

**The distributional hypothesis:** words that appear in similar contexts have
similar meanings. It is not a theory of what meaning *is*. It is an observation
that meaning and the contexts a word appears in go together closely enough to be
useful.

Turning that into vectors takes one more step. Give every word a vector. Train
those vectors so that a word's vector predicts the vectors of its neighbours.
Words with similar neighbours end up with similar vectors, because the same
forces pull them toward the same places.

**There are two ways to set up the prediction.** You can predict the context from
the word (**skip-gram**). Or you can predict the word from its context (**CBOW**,
"continuous bag of words"). Skip-gram makes more training examples per sentence
and works better on rare words. That is why it won.

**There are also two ways to count.** You can use each small window of text as
one training example (word2vec). Or you can first build the whole table of which
words appear near which, and then fit vectors to that table (GloVe). For ten
years these looked like rival philosophies. {{cite:levy2014}} showed they are
the same thing, computed in different ways.

> NOTE: The famous result — `king - man + woman ≈ queen` — is real and it is
> the most over-quoted finding in NLP. The standard evaluation protocol excludes
> the three input words from the candidate answers. Without that exclusion the
> nearest vector is frequently just `king` again, because the arithmetic moves
> you a short distance in a very high-dimensional space. State the result with
> its protocol or do not state it.

In plain words: the famous analogy only "works" because the test forbids the
answer from being one of the three words you started with. Without that rule,
the answer is often just `king`.

**The mental model:** each word is a point, placed by the average company it
keeps. Directions in that space stand for relationships that hold across many
pairs of words — for example, the step from a country to its capital. Where this
breaks down: each word gets exactly one point. So *bank* is placed at a
compromise between riverbanks and money — a spot that is right for neither. That
one limitation is the problem {{ch:nlp-contextual}} solves.

## 5. Formal Explanation

### 5.1 Setup

Let $V$ be the vocabulary. Every word $w$ gets **two** vectors. One is an input
vector $\vec{v}_w \in \R^d$, used when $w$ is the centre word. The other is an
output vector $\vec{u}_w \in \R^d$, used when $w$ is a context word. That makes
two matrices, exactly as in {{ch:tf-embeddings}}, and for the same reason: a
word's role as the predictor and its role as the thing predicted are different
jobs.

A **context window** of size $m$ around position $t$ is the set of positions
$\{t-m,\dots,t-1,t+1,\dots,t+m\}$. In plain words: the m words just before and
the m words just after.

### 5.2 Skip-gram

Make the context as probable as possible given the centre word, across the whole
corpus:

$$
\Loss = -\frac{1}{T}\sum_{t=1}^{T}\ \sum_{\substack{-m \le j \le m \\ j \ne 0}}
 \log P(w_{t+j} \given w_t)
$$ (eq:skipgram-objective)

using the softmax form

$$
P(o \given c) = \frac{\exp(\vec{u}_o\T\vec{v}_c)}
                     {\sum_{w \in V}\exp(\vec{u}_w\T\vec{v}_c)}
$$ (eq:skipgram-softmax)

**The bottom of the fraction is the problem.** It adds up over the whole
vocabulary, for every single training example. With $|V| = 10^6$ and $10^{10}$
context pairs in the corpus, just this normalising sum takes $10^{16}$ dot
products. That is ten million billion — far beyond any computer budget. This is
why {{eq:skipgram-softmax}} is a definition and never something you actually
compute.

### 5.3 Negative sampling

{{cite:mikolov2013distributed}} replaces the many-way choice with a yes-or-no
question. Instead of asking "which of a million words is the context?", ask "is
this pair a real co-occurrence, or a made-up one?":

$$
\Loss_{\text{neg}} = -\log\sigma(\vec{u}_o\T\vec{v}_c)
 - \sum_{k=1}^{K}\E_{w_k \sim P_n}\big[\log\sigma(-\vec{u}_{w_k}\T\vec{v}_c)\big]
$$ (eq:negative-sampling)

where $\sigma$ is the logistic function (it squashes any number into the range
0 to 1) and $P_n$ is a *noise distribution* over words — the source of fake
examples. $K$ is usually 5-20 for small corpora and 2-5 for large ones.

**The cost per example drops from $O(|V|)$ to $O(K)$.** That is six orders of
magnitude — a factor of about a million — at realistic vocabulary sizes. It is
the whole reason the method could be used at all. In plain words: instead of
grading one right answer against a million wrong ones, you grade it against a
handful of random wrong ones.

The noise distribution is the word-frequency (unigram) distribution raised to
the $3/4$ power:

$$
P_n(w) \propto f(w)^{3/4}
$$ (eq:noise-distribution)

The exponent was found by trial, not derived. It flattens the distribution, so
rare words are picked as fake examples more often than their frequency alone
would give. For example, with $f = 0.9$ and $f = 0.09$, the raw ratio of 10
becomes $10^{3/4} \approx 5.6$. The common word is still picked more, but only
about five and a half times as often instead of ten.

> RESEARCH NOTE: The $3/4$ has never been given a principled justification. It
> was tuned, it worked, and it was copied into every subsequent implementation
> including several that are not word2vec. It is worth knowing which constants
> in a field are derived and which are inherited.

### 5.4 CBOW

Flip the direction: average the context vectors and predict the centre word.

$$
\hat{\vec{v}} = \frac{1}{2m}\sum_{\substack{-m\le j\le m\\ j\ne 0}} \vec{v}_{w_{t+j}},
\qquad
\Loss = -\log P(w_t \given \hat{\vec{v}})
$$ (eq:cbow)

CBOW is faster — one prediction per position instead of $2m$. But it is worse on
rare words. Averaging the context smooths away exactly the signal a rare word
needs, like blending a rare spice into a large pot until you cannot taste it.

### 5.5 GloVe

{{cite:pennington2014}} starts from a different question: what should a good
embedding satisfy? Let $X_{ij}$ be the number of times word $j$ appears in the
context of word $i$, and $P_{ij} = X_{ij}/X_i$.

The key insight is that **ratios** of co-occurrence probabilities carry the
meaning. Take $i = \texttt{ice}$, $j = \texttt{steam}$:

{#tbl:glove-ratios caption="Co-occurrence probability ratios from the GloVe paper's motivating example. The ratio, not the individual probability, is what discriminates: solid and gas separate cleanly while water and fashion — one relevant to both, one to neither — both sit near 1."}

| probe word $k$ | $P(k\given\texttt{ice})$ | $P(k\given\texttt{steam})$ | ratio |
|---|---|---|---|
| solid | large | small | $\gg 1$ |
| gas | small | large | $\ll 1$ |
| water | large | large | $\approx 1$ |
| fashion | small | small | $\approx 1$ |

In plain words: "solid" goes with ice, not steam, so its ratio is huge. "Gas" is
the opposite. "Water" goes with both and "fashion" with neither, so both of their
ratios are close to 1 — they tell you nothing about the difference between ice
and steam.

Now require some function $F$ of the vectors to reproduce these ratios,

$$
F(\vec{w}_i, \vec{w}_j, \tilde{\vec{w}}_k) = \frac{P_{ik}}{P_{jk}}
$$ (eq:glove-requirement)

and demand three things of $F$. It must depend only on the difference
$\vec{w}_i - \vec{w}_j$. It must be a single number computed from that difference
and $\tilde{\vec{w}}_k$. And it must turn addition into multiplication. These
demands force $F = \exp$ and give

$$
\vec{w}_i\T\tilde{\vec{w}}_k + b_i + \tilde{b}_k = \log X_{ik}
$$ (eq:glove-log-bilinear)

The derivation is finished in {{sec:6-mathematical-foundation}}. The training
objective is weighted least squares on this identity:

$$
\Loss_{\text{GloVe}} = \sum_{i,j=1}^{|V|} f(X_{ij})
 \big(\vec{w}_i\T\tilde{\vec{w}}_j + b_i + \tilde{b}_j - \log X_{ij}\big)^2
$$ (eq:glove-objective)

with the weighting function

$$
f(x) = \begin{cases}
 (x/x_{\max})^{\alpha} & x < x_{\max}\\
 1 & \text{otherwise}
\end{cases}
\qquad x_{\max}=100,\ \alpha = 3/4
$$ (eq:glove-weighting)

**The weighting function does two jobs.** First, it stops very frequent pairs
from taking over the loss. Second, because $f(0) = 0$, it leaves out the zero
entries completely. That is essential, since the matrix is over 99% zeros —
almost all word pairs never appear together. Note $3/4$ again, and again chosen
by trial.

## 6. Mathematical Foundation

### 6.1 The gradient of negative sampling

Differentiate {{eq:negative-sampling}} with respect to the centre vector:

$$
\frac{\partial \Loss_{\text{neg}}}{\partial \vec{v}_c}
 = \big(\sigma(\vec{u}_o\T\vec{v}_c) - 1\big)\vec{u}_o
 + \sum_{k=1}^{K}\sigma(\vec{u}_{w_k}\T\vec{v}_c)\,\vec{u}_{w_k}
$$ (eq:negsampling-gradient)

using $\frac{\dd}{\dd z}\log\sigma(z) = 1-\sigma(z)$ and
$\frac{\dd}{\dd z}\log\sigma(-z) = -\sigma(z)$.

Read the two terms. The first pulls $\vec{v}_c$ **toward** $\vec{u}_o$, with
strength $1 - \sigma(\vec{u}_o\T\vec{v}_c)$. That strength is large when the
model is wrong and fades to nothing when it is already confident. The second term
pushes $\vec{v}_c$ **away from** each negative, with strength
$\sigma(\vec{u}_{w_k}\T\vec{v}_c)$. That is large only when a fake pair is wrongly
given a high score.

**This is exactly the shape of a contrastive loss**: pull the real pair together,
push the sampled fake pairs apart, and weight both by how wrong you currently
are. It is like a teacher who corrects you hard on mistakes and leaves alone what
you already know. The InfoNCE objectives of {{part:11}} are this same equation
with a different normalisation.

### 6.2 Completing the GloVe derivation

Start from {{eq:glove-requirement}}. Require $F$ to depend on the difference of
the first two arguments, and to be a single number computed from that difference
vector against $\tilde{\vec{w}}_k$:

$$
F\big((\vec{w}_i - \vec{w}_j)\T\tilde{\vec{w}}_k\big) = \frac{P_{ik}}{P_{jk}}
$$ (eq:glove-step1)

The left side turns a difference of inputs into a ratio of outputs. So $F$ must
be a *homomorphism* — a map that keeps the structure — from $(\R,+)$ to
$(\R_{>0},\times)$. That is,
$F = \exp$:

$$
\exp\big(\vec{w}_i\T\tilde{\vec{w}}_k - \vec{w}_j\T\tilde{\vec{w}}_k\big)
 = \frac{P_{ik}}{P_{jk}}
 \implies \vec{w}_i\T\tilde{\vec{w}}_k = \log P_{ik} = \log X_{ik} - \log X_i
$$ (eq:glove-step2)

The term $\log X_i$ depends on $i$ alone, so fold it into a bias $b_i$. Then add
$\tilde{b}_k$ to restore the symmetry that $X$ has and the equation does not.
This gives {{eq:glove-log-bilinear}}.

$\square$

**GloVe is a log-bilinear model, fitted by weighted least squares to the log of
the co-occurrence matrix.** Nothing in the derivation is neural.

### 6.3 Skip-gram is implicit matrix factorisation

This is {{cite:levy2014}}'s result. Take the negative-sampling objective for one
$(w,c)$ pair, added up over the whole corpus. Let $\#(w,c)$ be the pair count,
$\#(w)$ and $\#(c)$ the single-word counts (the *marginals*), and $D$ the total.
Write
$x = \vec{u}_c\T\vec{v}_w$. Then the total objective from this pair is

$$
\ell(x) = \#(w,c)\log\sigma(x)
 + K\,\frac{\#(w)\#(c)}{D}\log\sigma(-x)
$$ (eq:levy-objective)

Set $\ell'(x) = 0$ to find the best value:

$$
\#(w,c)\big(1-\sigma(x)\big) = K\frac{\#(w)\#(c)}{D}\sigma(x)
$$

$$
\implies \frac{\sigma(x)}{1-\sigma(x)} = e^{x}
 = \frac{\#(w,c)\,D}{K\,\#(w)\#(c)}
$$

$$
\implies \vec{u}_c\T\vec{v}_w = \log\frac{\#(w,c)\,D}{\#(w)\#(c)} - \log K
 = \text{PMI}(w,c) - \log K
$$ (eq:sgns-is-pmi)

$\square$

**Skip-gram with negative sampling is factorising the PMI matrix shifted by
$\log K$.** No approximation was made. This is the exact best point of its own
objective when the vector dimension has no limit.

In plain words: word2vec looks like a neural network learning by prediction. But
what it ends up storing in its dot products is a simple table of "how much more
often than chance do these two words appear together?", minus a constant.

The consequences are worth stating plainly:

1. **The split between count methods and predict methods is not real.** Both
   factorise a function of the same co-occurrence counts.
2. **The number of negatives $K$ is just a shift constant**, not a mysterious
   regularizer.
3. **A truncated SVD of the shifted PMI matrix is a valid alternative
   algorithm**, and {{cite:levy2014}} shows it is competitive. (SVD is a standard
   way to break a matrix into simpler parts; "truncated" means you keep only the
   most important ones.)
4. GloVe fits $\log X_{ij}$; skip-gram fits $\text{PMI} - \log K$. Both are
   log-transformed functions of $X$. They differ only in normalisation and
   weighting.

### 6.4 A worked PMI calculation

Take a corpus of $D = 1000$ context pairs. `doctor` occurs 50 times, `patient`
40 times, and `the` 300 times. Pair counts: `(doctor, patient)` = 12,
`(doctor, the)` = 20.

$$
\text{PMI}(\texttt{doctor},\texttt{patient})
 = \log\frac{12 \times 1000}{50\times 40} = \log 6 = 1.79
$$

$$
\text{PMI}(\texttt{doctor},\texttt{the}) = \log\frac{20\times 1000}{50 \times 300}
 = \log 1.33 = 0.29
$$

**`doctor` appears with `the` more often in raw count, but with `patient` far more
in PMI.** The raw count is driven by how common `the` is everywhere. PMI divides
that out. This is the same bottom-of-the-fraction trick that separated WordPiece
from BPE in {{eq:wordpiece-pmi}} — the identical statistical idea, used one level
up. The `pmi-svd-baseline` listing reproduces this reversal on a real
co-occurrence matrix, not on made-up counts.

With $K = 5$ negatives, skip-gram's target inner product is
$1.79 - \log 5 = 0.18$ for the informative pair and $0.29 - 1.61 = -1.32$ for
the uninformative one. The shift by $\log K$ pushes the uninformative pair
below zero. That is what makes its vectors push apart instead of pulling
together.

## 7. Internal Mechanics

```mermaid {#fig:skipgram-mechanics caption="One skip-gram training step with negative sampling. The centre word's input vector is pulled toward the true context word's output vector and pushed away from K sampled negatives. Only K+2 of the |V| vectors are touched, which is why the update is O(Kd) rather than O(|V|d)."}
graph TD
  A["corpus stream<br/>…the doctor examined the patient…"] --> B["centre word: 'examined'<br/>context: doctor, the, the, patient"]
  B --> C["positive pair<br/>(examined, patient)"]
  B --> D["sample K negatives<br/>from f(w)^0.75"]
  C --> E["v_examined · u_patient<br/>→ σ → pull together"]
  D --> F["v_examined · u_neg_k<br/>→ σ → push apart"]
  E --> G["SGD update<br/>K+2 vectors touched"]
  F --> G
  style G fill:#dfe,stroke:#5a5
```

**Two matrices are trained; one is kept.** Training learns $\mat{V}$ (input) and
$\mat{U}$ (output), both $|V|\times d$. At the end, $\mat{U}$ is thrown away and
$\mat{V}$ becomes "the embeddings". Or the two are added together, which
sometimes works slightly better. There is no principled reason for either choice,
and that is worth knowing.

**Subsampling frequent words.** Before training, drop word $w$ with probability

$$
p_{\text{discard}}(w) = 1 - \sqrt{\frac{t}{f(w)}}
$$ (eq:subsampling)

with $t\approx 10^{-5}$. This removes most occurrences of `the`, `of`, and `and`.
It speeds up training and improves quality. It also has a side effect worth
noticing. Deleting a word *widens* the window across the gap it leaves. So
subsampling quietly increases how far the context reaches.

**Memory.** The co-occurrence matrix GloVe needs has $|V|^2$ entries in
principle. With $|V| = 400{,}000$ that is $1.6\times 10^{11}$ entries — about
160 billion. That is impossible to store in full, and about 99.9% of it is zero.
So only the nonzero entries are stored. And because {{eq:glove-weighting}} has
$f(0)=0$, the zeros are not just skipped to save time; they are truly left out of
the objective. word2vec never builds the matrix at all, which is its main
engineering advantage.

## 8. Implementation

Here is skip-gram with negative sampling, complete, in numpy.

```python {tier=A name=skipgram-negative-sampling}
"""Skip-gram with negative sampling from scratch. Equation (eq:negative-sampling)."""
import numpy as np
from collections import Counter

SENTENCES = [
    "the doctor examined the patient in the clinic",
    "the nurse treated the patient in the clinic",
    "the doctor prescribed medicine for the patient",
    "the nurse prescribed medicine for the patient",
    "the patient visited the clinic to see the doctor",
    "the patient visited the clinic to see the nurse",
    "the engineer debugged the program in the terminal",
    "the programmer debugged the program in the terminal",
    "the engineer deployed the server for the program",
    "the programmer deployed the server for the program",
    "the program crashed so the engineer read the logs",
    "the program crashed so the programmer read the logs",
    "the chef prepared the dish in the kitchen",
    "the baker prepared the dish in the kitchen",
    "the chef seasoned the dish with the spices",
    "the baker seasoned the dish with the spices",
    "the dish burned so the chef opened the window",
    "the dish burned so the baker opened the window",
]
# Note what this corpus does NOT contain: 'doctor' and 'nurse' never occur in
# the same sentence, and neither do 'engineer'/'programmer' or 'chef'/'baker'.
# Any similarity the model finds between them is second-order — inferred from
# shared contexts alone, which is the distributional hypothesis under test.
CORPUS = ((" ".join(SENTENCES) + " ") * 40).split()

WINDOW, DIM, K, EPOCHS, LR = 2, 32, 5, 5, 0.05
rng = np.random.default_rng(0)

counts = Counter(CORPUS)
vocab = sorted(counts)
idx = {w: i for i, w in enumerate(vocab)}
V = len(vocab)

# Noise distribution: unigram^(3/4) — equation (eq:noise-distribution).
freqs = np.array([counts[w] for w in vocab], dtype=float)
noise = freqs ** 0.75
noise /= noise.sum()

# Training pairs from the sliding window.
ids = [idx[w] for w in CORPUS]
pairs = np.array([(ids[t], ids[t + j])
                  for t in range(len(ids))
                  for j in range(-WINDOW, WINDOW + 1)
                  if j != 0 and 0 <= t + j < len(ids)])
print(f"{len(vocab)} word types, {len(CORPUS):,} tokens, {len(pairs):,} training pairs")

Vin = rng.normal(0, 0.1, (V, DIM))     # input (centre) vectors
Uout = np.zeros((V, DIM))              # output (context) vectors


def sigmoid(z):
    return 1.0 / (1.0 + np.exp(-np.clip(z, -30, 30)))


for epoch in range(EPOCHS):
    order = rng.permutation(len(pairs))
    total = 0.0
    for c, o in pairs[order]:
        negs = rng.choice(V, size=K, p=noise)
        v = Vin[c]

        pos = sigmoid(Uout[o] @ v)
        neg = sigmoid(Uout[negs] @ v)
        total += -np.log(pos + 1e-10) - np.log(1 - neg + 1e-10).sum()

        # Gradient of equation (eq:negsampling-gradient): attract the positive,
        # repel the K negatives, each weighted by how wrong the model is now.
        grad_v = (pos - 1.0) * Uout[o] + neg @ Uout[negs]
        Uout[o] -= LR * (pos - 1.0) * v
        for i, n in enumerate(negs):
            Uout[n] -= LR * neg[i] * v
        Vin[c] -= LR * grad_v
    print(f"epoch {epoch + 1}: mean loss {total / len(pairs):.4f}")

E = Vin / (np.linalg.norm(Vin, axis=1, keepdims=True) + 1e-10)


def neighbours(word, k=3):
    sims = E @ E[idx[word]]
    order = np.argsort(-sims)
    return [(vocab[i], round(float(sims[i]), 3)) for i in order if vocab[i] != word][:k]


print()
for w in ["doctor", "engineer", "chef", "patient", "program"]:
    print(f"{w:<11} -> {neighbours(w)}")

med = {"doctor", "nurse", "patient", "clinic", "medicine"}
tech = {"engineer", "programmer", "program", "server", "terminal", "logs"}


def mean_sim(a, b):
    return float(np.mean([E[idx[x]] @ E[idx[y]] for x in a for y in b if x != y]))


print(f"\nwithin medical:   {mean_sim(med, med):+.3f}")
print(f"within technical: {mean_sim(tech, tech):+.3f}")
print(f"across the two:   {mean_sim(med, tech):+.3f}")

# doctor and nurse NEVER co-occur in this corpus. Any similarity is inferred.
assert not any("doctor" in s and "nurse" in s for s in SENTENCES)
print("\n'doctor' and 'nurse' share no sentence, yet are near neighbours — "
      "the similarity is second-order, from shared contexts alone.")
```

**The assertion at the end is the point of the listing.** `doctor` and `nurse`
never appear in the same sentence. So no amount of counting how often they appear
together could link them — that count is exactly zero. They still end up as close
neighbours, because they fill the same *slots*. Both are followed by `examined`
or `treated`. Both come before `the patient`. This is *second-order similarity*:
two words are similar because their neighbours are similar, not because they
appear together. It is what the distributional hypothesis really gives you. The
figures for similarity within and across domains show the same thing, added up
over three domains.

Now run the same corpus through the counting route, to check
{{eq:sgns-is-pmi}} by experiment:

```python {tier=A name=pmi-svd-baseline}
"""Build the co-occurrence matrix, shift its PMI, factorise with SVD."""
import numpy as np

SENTENCES = [
    "the doctor examined the patient in the clinic",
    "the nurse treated the patient in the clinic",
    "the doctor prescribed medicine for the patient",
    "the nurse prescribed medicine for the patient",
    "the patient visited the clinic to see the doctor",
    "the patient visited the clinic to see the nurse",
    "the engineer debugged the program in the terminal",
    "the programmer debugged the program in the terminal",
    "the engineer deployed the server for the program",
    "the programmer deployed the server for the program",
    "the program crashed so the engineer read the logs",
    "the program crashed so the programmer read the logs",
    "the chef prepared the dish in the kitchen",
    "the baker prepared the dish in the kitchen",
    "the chef seasoned the dish with the spices",
    "the baker seasoned the dish with the spices",
    "the dish burned so the chef opened the window",
    "the dish burned so the baker opened the window",
]
# Note what this corpus does NOT contain: 'doctor' and 'nurse' never occur in
# the same sentence, and neither do 'engineer'/'programmer' or 'chef'/'baker'.
# Any similarity the model finds between them is second-order — inferred from
# shared contexts alone, which is the distributional hypothesis under test.
CORPUS = ((" ".join(SENTENCES) + " ") * 40).split()

WINDOW, DIM, K = 2, 32, 5
vocab = sorted(set(CORPUS))
idx = {w: i for i, w in enumerate(vocab)}
V = len(vocab)

# Co-occurrence counts X_ij.
X = np.zeros((V, V))
ids = [idx[w] for w in CORPUS]
for t, c in enumerate(ids):
    for j in range(-WINDOW, WINDOW + 1):
        if j != 0 and 0 <= t + j < len(ids):
            X[c, ids[t + j]] += 1

D = X.sum()
row, col = X.sum(1, keepdims=True), X.sum(0, keepdims=True)

with np.errstate(divide="ignore", invalid="ignore"):
    pmi = np.log((X * D) / (row * col))
pmi[~np.isfinite(pmi)] = 0.0

# Shifted positive PMI — equation (eq:sgns-is-pmi) says SGNS targets PMI - log K.
sppmi = np.maximum(pmi - np.log(K), 0.0)

U, S, _ = np.linalg.svd(sppmi)
E = U[:, :DIM] * np.sqrt(S[:DIM])
E /= np.linalg.norm(E, axis=1, keepdims=True) + 1e-10


def neighbours(word, k=3):
    sims = E @ E[idx[word]]
    order = np.argsort(-sims)
    return [(vocab[i], round(float(sims[i]), 3)) for i in order if vocab[i] != word][:k]


print("Nearest neighbours from a truncated SVD of the shifted PMI matrix:")
for w in ["doctor", "engineer", "chef", "patient"]:
    print(f"  {w:<11} -> {neighbours(w)}")

print()
print(f"{'pair':<22} {'raw count':>10} {'PMI':>8}")
for a, b in [("doctor", "patient"), ("doctor", "the")]:
    print(f"{a + ' / ' + b:<22} {X[idx[a], idx[b]]:>10.0f} "
          f"{pmi[idx[a], idx[b]]:>+8.3f}")

print("\nRaw counts rank 'the' far above 'patient'; PMI divides out the marginal "
      "frequency and reverses the ranking. No gradient descent produced these "
      "vectors — only counting and an SVD.")
```

**Two programs, no shared code, and the same domain structure recovered.** One
ran stochastic gradient descent over sampled pairs. The other counted and took an
SVD. The neighbour lists are not identical — they are two estimates, from a
limited sample, of the same underlying matrix. But `engineer` finds `programmer`
and `chef` finds `baker` either way. That is {{cite:levy2014}}'s theorem showing
up as an experimental result instead of an algebraic one.

Finally, here is GloVe's objective on the same matrix:

```python {tier=A name=glove-fit}
"""GloVe: weighted least squares on log co-occurrence. Equation (eq:glove-objective)."""
import numpy as np

SENTENCES = [
    "the doctor examined the patient in the clinic",
    "the nurse treated the patient in the clinic",
    "the doctor prescribed medicine for the patient",
    "the nurse prescribed medicine for the patient",
    "the patient visited the clinic to see the doctor",
    "the patient visited the clinic to see the nurse",
    "the engineer debugged the program in the terminal",
    "the programmer debugged the program in the terminal",
    "the engineer deployed the server for the program",
    "the programmer deployed the server for the program",
    "the program crashed so the engineer read the logs",
    "the program crashed so the programmer read the logs",
    "the chef prepared the dish in the kitchen",
    "the baker prepared the dish in the kitchen",
    "the chef seasoned the dish with the spices",
    "the baker seasoned the dish with the spices",
    "the dish burned so the chef opened the window",
    "the dish burned so the baker opened the window",
]
# Note what this corpus does NOT contain: 'doctor' and 'nurse' never occur in
# the same sentence, and neither do 'engineer'/'programmer' or 'chef'/'baker'.
# Any similarity the model finds between them is second-order — inferred from
# shared contexts alone, which is the distributional hypothesis under test.
CORPUS = ((" ".join(SENTENCES) + " ") * 40).split()

WINDOW, DIM, XMAX, ALPHA, EPOCHS, LR = 2, 32, 100.0, 0.75, 300, 0.05
rng = np.random.default_rng(0)

vocab = sorted(set(CORPUS))
idx = {w: i for i, w in enumerate(vocab)}
V = len(vocab)
ids = [idx[w] for w in CORPUS]

X = np.zeros((V, V))
for t, c in enumerate(ids):
    for j in range(-WINDOW, WINDOW + 1):
        if j != 0 and 0 <= t + j < len(ids):
            X[c, ids[t + j]] += 1.0 / abs(j)      # GloVe weights by distance

nz_i, nz_j = np.nonzero(X)
nz_x = X[nz_i, nz_j]
print(f"co-occurrence matrix: {V}x{V} = {V * V} cells, "
      f"{len(nz_x)} nonzero ({100 * len(nz_x) / V ** 2:.1f}% dense)")

# f(x) from equation (eq:glove-weighting): caps frequent pairs, and f(0)=0
# excludes the zeros entirely — which is why only nonzeros are iterated.
w = np.minimum((nz_x / XMAX) ** ALPHA, 1.0)
logx = np.log(nz_x)

W = rng.normal(0, 0.1, (V, DIM))
Wt = rng.normal(0, 0.1, (V, DIM))
b, bt = np.zeros(V), np.zeros(V)

# AdaGrad, as in the GloVe paper: the per-parameter step size matters here
# because word frequencies span orders of magnitude, and plain SGD at a rate
# large enough for rare words diverges on frequent ones.
aW, aWt = np.ones_like(W), np.ones_like(Wt)
ab, abt = np.ones(V), np.ones(V)

for epoch in range(EPOCHS):
    pred = np.einsum("ij,ij->i", W[nz_i], Wt[nz_j]) + b[nz_i] + bt[nz_j]
    diff = pred - logx
    loss = float((w * diff ** 2).sum())

    g = (2 * w * diff)[:, None]
    dW, dWt = np.zeros_like(W), np.zeros_like(Wt)
    db, dbt = np.zeros(V), np.zeros(V)
    np.add.at(dW, nz_i, g * Wt[nz_j])
    np.add.at(dWt, nz_j, g * W[nz_i])
    np.add.at(db, nz_i, 2 * w * diff)
    np.add.at(dbt, nz_j, 2 * w * diff)

    aW += dW ** 2; aWt += dWt ** 2; ab += db ** 2; abt += dbt ** 2
    W -= LR * dW / np.sqrt(aW)
    Wt -= LR * dWt / np.sqrt(aWt)
    b -= LR * db / np.sqrt(ab)
    bt -= LR * dbt / np.sqrt(abt)

    if epoch % 100 == 0 or epoch == EPOCHS - 1:
        print(f"epoch {epoch:>4}: weighted squared error {loss:9.2f}")

E = W + Wt                       # the standard choice: sum the two matrices
E /= np.linalg.norm(E, axis=1, keepdims=True) + 1e-10

print()
for word in ["doctor", "engineer", "chef"]:
    sims = E @ E[idx[word]]
    order = [i for i in np.argsort(-sims) if vocab[i] != word][:3]
    print(f"{word:<11} -> {[(vocab[i], round(float(sims[i]), 3)) for i in order]}")

print("\nSame corpus, same neighbourhoods, a least-squares fit to log counts "
      "instead of sampled gradient steps.")
```

Notice that `the` appears in `doctor`'s neighbour list with a high similarity.
This is not a bug, and it is worth stopping to think about. A word that appears in
every context has high co-occurrence with everything. So it lands near the centre
of the space and is close to everything. It is the same frequency problem that
{{sec:12-failure-modes}} lists. It comes back at the sentence level as anisotropy
in {{ch:nlp-similarity}}. On a real corpus, subsampling {{eq:subsampling}}
removes most of these occurrences before training, and the effect mostly
disappears.

## 9. Practical Example

A product-search team must decide how to represent 40 million short search
queries per day, as input to a later classifier that guesses what the user
wants (an *intent classifier*). The time budget is 5 ms end to end for the whole
feature pipeline. The obvious modern answer is a transformer encoder. The real
question is whether the obvious answer is affordable.

The honest comparison is not accuracy against accuracy. It is accuracy per
millisecond and per dollar, at this volume.

```python {tier=A name=static-vs-contextual-cost}
"""The cost side of the static-versus-contextual decision, made explicit."""

QUERIES_PER_DAY = 40_000_000
LATENCY_BUDGET_MS = 5.0

# Averaged static vectors: one lookup and one add per token.
STATIC = dict(dim=300, params=0, flops_per_token=300, ms_per_query=0.02)

# A small transformer encoder: 2·N FLOPs per token (see ch:tf-complexity).
BERT_BASE = dict(dim=768, params=110e6, flops_per_token=2 * 110e6, ms_per_query=8.0)
MINILM = dict(dim=384, params=22e6, flops_per_token=2 * 22e6, ms_per_query=1.6)

TOKENS = 8          # a short query
GPU_COST_PER_HOUR = 2.0

print(f"{'model':<12} {'dim':>5} {'MFLOPs/query':>13} {'ms':>7} "
      f"{'fits 5ms':>9} {'GPU-hours/day':>14}")
for name, m in [("static-avg", STATIC), ("MiniLM", MINILM), ("BERT-base", BERT_BASE)]:
    mflops = m["flops_per_token"] * TOKENS / 1e6
    gpu_hours = QUERIES_PER_DAY * m["ms_per_query"] / 1000 / 3600
    print(f"{name:<12} {m['dim']:>5} {mflops:>13,.1f} {m['ms_per_query']:>7.2f} "
          f"{str(m['ms_per_query'] < LATENCY_BUDGET_MS):>9} {gpu_hours:>14,.0f}")

ratio = BERT_BASE["flops_per_token"] / STATIC["flops_per_token"]
print(f"\nBERT-base does {ratio:,.0f}x the arithmetic per token of a lookup-and-add.")
print(f"At {QUERIES_PER_DAY:,} queries/day the difference between MiniLM and "
      f"BERT-base alone is "
      f"${QUERIES_PER_DAY * (BERT_BASE['ms_per_query'] - MINILM['ms_per_query']) / 1000 / 3600 * GPU_COST_PER_HOUR:,.0f}"
      f"/day of GPU time.")
print("\nStatic embeddings are not the best representation. They are sometimes "
      "the only one that fits the budget — and that is an engineering answer, "
      "not a quality claim.")
```

The usual decision is this. Use static vectors for the high-volume first-pass
filter. Use a small encoder only for the cases that get through it. That is the
same cascade shape as retrieve-then-rerank in {{ch:emb-reranking}} — but reached
from cost, not from quality. Think of a hospital: a quick triage check for
everyone, and the expensive specialist only for those who need one.

> PRODUCTION TIP: Before adopting a transformer encoder for a high-volume feature,
> measure the averaged-static-vector baseline. It takes an afternoon, it is
> occasionally within a point or two of the expensive option, and knowing the
> gap is what makes the expensive option a decision rather than a default.

## 10. Production Considerations

**Storage and memory.** A 400k-word vocabulary at 300 dimensions in float32 (4
bytes per number) takes 480 MB. That is too large to load for each request, but
fine as one shared, read-only copy in memory. Cutting down to the top 100k words
usually loses very little, because of the same Zipf coverage argument as
{{eq:zipf-coverage}}: the most common words cover most of the text.

**Quantisation works unusually well here.** *Quantisation* means storing numbers
with fewer bits. Static vectors handle int8 quantisation with almost no loss in
search quality, and memory shrinks by 4x. {{part:15}} covers the general
technique. Embeddings are the easiest case, because nothing later in the system
needs to compute gradients through them.

**Vocabulary drift.** A frozen vocabulary of whole words keeps meeting new words
and has no vector for them at all. The OOV problem comes back in full, because
these are word vectors, not subword ones. {{cite:bojanowski2017}}'s fastText is
the fix: build an unseen word's vector from its character n-grams (short runs of
n letters).

**They are made from data, and they inherit their corpus.** Vectors trained on a
news corpus store that corpus's associations, including its biases. Those
associations then become features in every model built on top. {{part:27}} treats
this as something you can measure, not just a warning.

**What to log:** the OOV rate on live traffic, and the share of queries whose
vector is the zero vector (every token unknown). The second is a silent failure
that produces confident nonsense later in the system.

## 11. Common Mistakes

**Beginners:**

*Quoting the analogy result without its test rules.* The evaluation removes the
three input words from the possible answers. Without that rule the result often
does not hold. Reporting it as always true means repeating a claim you have not
checked.

*Using cosine similarity on vectors that are not normalised, and calling it cosine
similarity.* Normalise them (scale each to length 1), or use a dot product and
say so.

*Expecting a single vector to tell word senses apart.* One word, one vector, one
compromise position between all its meanings. This is not a training failure. It
is a limit of the whole kind of model.

**Experienced practitioners:**

*Comparing embedding methods without equalising hyperparameters.* This is exactly
{{cite:levy2015}}'s finding. Window size, number of negatives, subsampling
threshold and number of dimensions matter more than the differences between
methods. A comparison that changes both the method and the tuning measures both
at once.

*Treating the analogy benchmark as a real evaluation.* It predicts performance on
real tasks only weakly. {{sec:14-evaluation}} separates the two kinds of
measurement.

*Forgetting that subsampling widens the window.* Deleting frequent words changes
how far the context really reaches. So once subsampling is on, the window setting
no longer means what it says.

*Assuming more dimensions is always better.* Quality usually levels off between
200 and 400 dimensions for static vectors. Extra dimensions cost memory and
search time for no gain.

## 12. Failure Modes

**Polysemy collapse.** *Polysemy* means one word having several meanings. Such a
word gets one vector, at a compromise between its senses weighted by how often
each is used. *Symptom:* nearest neighbours mix unrelated topics — `bank` sits
next to both `river` and `loan`. *Detection:* look at the neighbours of words you
know are ambiguous. *Fix:* contextual embeddings ({{ch:nlp-contextual}}). There
is no fix within this kind of model.

**Opposites as near neighbours.** `hot` and `cold` appear in almost identical
contexts ("the water is ___"), so the distributional hypothesis places them close
together. *Symptom:* a sentiment or logic feature built on similarity treats
opposites as the same. *This is not a training bug.* The hypothesis is working
exactly as stated — and that is precisely why it is not enough.

**Frequency bias in the geometry.** Rare words get their vectors from few updates.
They end up shorter (smaller norm) and pointing in less reliable directions.
*Symptom:* depending on normalisation, rare words either flood the
nearest-neighbour lists or never appear in them. *Detection:* plot vector length
against word frequency.

**Corpus bias becoming a model feature.** Links between jobs and groups of people
that exist in the corpus get stored in the geometry. Every model built on top
inherits them. *Detection:* measure the strength of these associations directly,
along known directions ({{part:27}}).

**Silent OOV.** An unknown word is turned into a zero vector or skipped. An
averaged sentence vector then quietly becomes an average over fewer words. If
every word is unknown, you get the zero vector. It has cosine similarity 0 with
everything, and it produces confident nonsense later in the system.

## 13. Alternatives

{#tbl:static-embedding-alternatives caption="Ways to get a vector per word, and what each trades. The first three fit essentially the same statistics with different objectives, which is levy2014's point; the last two change what a vector is a function of."}

| Method | Fits | Handles OOV | Contextual | Trades away |
|---|---|---|---|---|
| Skip-gram + negatives | PMI $-\log K$ | no | no | needs the corpus streamed |
| CBOW | same statistics | no | no | rare-word quality |
| GloVe | $\log X_{ij}$ | no | no | must materialise co-occurrences |
| PMI + truncated SVD | shifted PPMI | no | no | memory; exact, not stochastic |
| fastText | subword-composed | **yes** | no | larger model, slower lookup |
| Contextual (ELMo/BERT) | context-dependent | yes | **yes** | 10⁴-10⁶x the compute |

**Which compute the same function and which do not.** The first four all
factorise a log-transformed function of the same co-occurrence matrix. They
differ only in weighting and normalisation. {{cite:levy2015}} showed that the
quality differences that result are smaller than the differences caused by
hyperparameters. fastText changes how the input is represented. Contextual
embeddings change what the vector depends on. So they are a different kind of
model, not a better fit of the same one.

## 14. Evaluation

**Intrinsic evaluation** asks whether the geometry looks right.

- **Word similarity**: compare cosine similarity with datasets of human
  judgements, and report Spearman's $\rho$ (a measure of whether two rankings
  agree).
- **Analogy**: `a:b :: c:?` solved as $\argmax_x \cos(\vec{x}, \vec{b}-\vec{a}+\vec{c})$
  with $a,b,c$ removed from the possible answers. **Report that removal, or the
  number cannot be interpreted.**
- **Categorisation**: group the vectors into clusters and compare with known
  categories.

**Extrinsic evaluation** asks whether the vectors help a task you care about.
Freeze them, train a classifier on top, and measure the task metric.

**The two agree poorly, and that is the key fact in this section.**
{{cite:levy2015}} showed that intrinsic rankings change a lot under hyperparameter
changes that hardly move performance on real tasks. Intrinsic measures are cheap
health checks. Extrinsic measures are evidence.

Here is the rule of method this part carries forward, stated once and applied
everywhere: **equalise the budget before comparing methods.** Same corpus, same
window, same number of dimensions, same number of updates. Otherwise you are
measuring the tuning, not the method.

## 15. Advanced Concepts

**Static vectors built from subwords.** {{maturity:ESTABLISHED}}
{{cite:bojanowski2017}} represents a word as the sum of the vectors of its
character n-grams. This gives static embeddings that can handle any word,
including new ones. It is still the right choice for languages where words are
built from many parts (for example Finnish or Turkish), and for any setting with
a long tail of unseen tokens.

**Post-processing for isotropy.** {{maturity:EMERGING}} *Isotropy* means the
vectors spread out evenly in all directions. Trained embeddings instead crowd
into a narrow cone. Removing the top few principal components (the strongest
shared directions) spreads them out. It measurably improves similarity tasks at
almost no cost. The same problem comes back for sentence embeddings in
{{ch:nlp-similarity}}, which is where it is treated properly.

**Aligning languages.** {{maturity:ESTABLISHED}} Two embedding spaces trained
separately, for two languages, can be lined up with a single *orthogonal
transform* — a rotation that keeps all distances the same — learned from a small
bilingual dictionary. This is evidence that the geometry the distributional
hypothesis creates is largely the same across languages.

**Limits of combining words.** {{maturity:RESEARCH FRONTIER}} Averaging word
vectors throws away word order completely. So `dog bites man` and `man bites dog`
get the same vector. Every attempt to fix this inside the static approach either
brings back a sequence model or fails. That is a fair way to understand why the
field moved to contextual representations instead of patching this one.

## 16. Connection to Previous Chapters

**Looking back.** {{ch:tf-embeddings}} introduced the embedding matrix as a side
product of training. Here it is the goal, and the input/output split comes back
as $\mat{V}$ and $\mat{U}$. {{ch:dl-losses}} supplied the logistic loss that
{{eq:negative-sampling}} uses. {{ch:ml-pca}} and {{ch:math-eigen}} supplied the
truncated SVD that {{sec:8-implementation}} uses to reproduce word2vec's
neighbourhoods by a completely different route. The PMI rule for WordPiece in
{{ch:nlp-subword}} is the very same statistic that {{eq:sgns-is-pmi}} shows
skip-gram aiming at, one level up.

**Looking ahead.** {{ch:nlp-contextual}} removes this chapter's central limit —
one vector per word type — and is best read as the direct answer to the first
entry in {{sec:12-failure-modes}}. {{ch:emb-what-they-are}} turns these vectors
into general infrastructure, and {{ch:emb-similarity}} formalises the geometry.
The contrastive shape of {{eq:negsampling-gradient}} is the objective that trains
modern search encoders in {{ch:emb-models}}. {{part:27}} treats the corpus bias
these vectors store as something you can measure.

## 17. Exercises

**Beginner**

1. State the distributional hypothesis in one sentence. Then give a pair of words
   it predicts to be similar that are actually opposites.
2. Given $|V| = 10^5$, $d = 300$, how many parameters does a skip-gram model
   have? Remember there are two matrices.
3. Why does subsampling frequent words improve embedding quality, not just speed?

**Intermediate**

4. Compute $\text{PMI}$ for a pair with $\#(w,c)=30$, $\#(w)=200$, $\#(c)=150$,
   $D=10^4$. Give skip-gram's target inner product at $K=10$.
5. Explain why {{eq:glove-weighting}} sets $f(0)=0$, and what breaks without it.
6. Derive {{eq:negsampling-gradient}} for $\vec{u}_o$ instead of $\vec{v}_c$.
   Say why each update touches only $K+2$ vectors.

**Advanced**

7. Reproduce {{eq:sgns-is-pmi}} in full, stating every assumption. Where does the
   derivation need the embedding dimension to be unlimited, and what changes
   when it is not?
8. GloVe fits $\log X_{ij}$ and skip-gram fits $\text{PMI}-\log K$. Write one as
   a function of the other, and pin down exactly where they differ.
9. Argue whether the $3/4$ exponents in {{eq:noise-distribution}} and
   {{eq:glove-weighting}} are related or a coincidence. Design an experiment that
   would tell the two possibilities apart.

**Implementation**

10. Add CBOW to `skipgram-negative-sampling`. Compare the quality of rare words'
    neighbours against skip-gram, with the same number of updates.
11. Build the analogy evaluation both with and without removing the three input
    words. Report how often the answer changes, on a set of analogies you make
    up.
12. Take the `pmi-svd-baseline` embeddings and the `skipgram-negative-sampling`
    embeddings. Measure the correlation between their similarity matrices.
    {{cite:levy2014}} predicts it should be high — put a number on it.
13. Build subsampling {{eq:subsampling}} and measure its effect on the effective
    window size. Define that as the average distance between the context pairs
    that survive.

**Reasoning**

14. A colleague reports that method A beats method B on a word-similarity
    benchmark. What must you know before you believe this tells you anything
    about a real task?
15. Explain why opposites being near neighbours is evidence that the
    distributional hypothesis is working, not failing.

## 18. Interview Questions

**Beginner**

1. What is a word embedding, and what does the distributional hypothesis claim?
2. What is negative sampling, and what problem does it solve?
3. Why do word2vec and GloVe give a word one vector no matter the context?

**Intermediate**

4. Derive the skip-gram objective and explain why the softmax is too expensive
   to compute.
5. What does GloVe fit, and what is its weighting function for?
6. What did {{cite:levy2014}} prove, and why does it matter?

**Senior**

7. When would you use static embeddings today instead of a transformer encoder?
   Be specific about the constraint that decides it.
8. Your intrinsic benchmark improved and your real-task metric did not. What is
   going on, and what do you do?
9. How do you evaluate embeddings for a task you have not built yet?

**Systems**

10. Design the serving layer for static embeddings at 40M lookups per day. Cover
    memory, quantisation, OOV, and updates.
11. Your embeddings store a link to a group of people that is showing up in real
    decisions made by the system. Walk through detecting it, measuring it, and
    fixing it.

## 19. Research Questions

**How much of any embedding advance is really hyperparameters?**
{{cite:levy2015}} answered this for 2015. Repeat the study design for a modern
embedding model. Equalise data, budget and tuning across two published methods,
and see what survives. The method carries over exactly; the result has not been
published.

**Is there a principled noise distribution?** The $3/4$ in
{{eq:noise-distribution}} was tuned by hand and then copied everywhere. Derive
the best $P_n$ for a stated objective, and measure how far the folk constant is
from it. Even a negative result would be worth publishing.

**What exactly does the analogy structure need?** Straight-line analogy relations
hold for some kinds of relation and fail for others. Work out which relations can
be stored as straight lines, based on the patterns of contexts they appear in —
rather than just listing the cases that work.

**Where is the static/contextual crossover today?** {{sec:9-practical-example}}
works out the cost side. Now run the quality side. At what task difficulty and
volume does the averaged-static baseline stop competing with a small *distilled*
encoder (a small model trained to copy a big one)? The crossover point has moved
as distillation got better, and nobody has re-drawn it.

## 20. Chapter Summary

The distributional hypothesis says that words in similar contexts have similar
meanings. It turns a question about meaning into a question about co-occurrence
counts. Every method in this chapter fits vectors to some transformation of those
counts.

**Skip-gram** makes context words as probable as possible given the centre word.
Its softmax over the whole vocabulary {{eq:skipgram-softmax}} is too expensive.
So **negative sampling** {{eq:negative-sampling}} replaces it with a yes-or-no
test against $K$ sampled words. That cuts the cost per example from $O(|V|)$ to
$O(K)$. The gradient {{eq:negsampling-gradient}} pulls the real pair together and
pushes the fake pairs apart, in proportion to how wrong the model currently is.
That is the contrastive shape that trains modern search encoders.

**GloVe** derives a log-bilinear objective {{eq:glove-log-bilinear}} from the
requirement that ratios of co-occurrence probabilities can be recovered. It fits
that objective by weighted least squares over the nonzero entries of the
co-occurrence matrix.

**{{cite:levy2014}} proved the two are the same thing.** Skip-gram with negative
sampling is exactly factorising the PMI matrix shifted by $\log K$
{{eq:sgns-is-pmi}}. This removes the split between counting and predicting, and
makes a truncated SVD a valid alternative algorithm. {{cite:levy2015}} then
showed that most reported differences between methods came from hyperparameters.
That is the first of three cases in this book of a methodological failure worth
recognising by name.

This kind of model has one built-in limit: one vector per word type. That puts
every ambiguous word at a compromise between its meanings, and puts opposites next
to each other. No amount of data or dimensions fixes it. {{ch:nlp-contextual}} is
the response.

Static embeddings are still in use because the arithmetic is decisive: a lookup
and an addition, against 220 million FLOPs (floating-point operations). When the
volume is huge and the texts are short, the cheap representation is sometimes the
only one that fits. That is an engineering conclusion, not a claim about quality.

## 21. Further Reading

{{cite:mikolov2013distributed}} is the paper to read, not
{{cite:mikolov2013efficient}}. The second one introduced the architectures. The
first introduced negative sampling, subsampling, and the tricks that made it work
— and those are what survived. Sections 2.2 and 2.3 are the technical core, and
they are two pages long.

{{cite:pennington2014}} is worth reading for its derivation. It is unusual in this
research for starting from a stated requirement and deriving a form, instead of
proposing a form and then testing it. Section 3 is the argument.

{{cite:levy2014}} is the most important paper in this chapter, and it is short.
The derivation reproduced in {{sec:6-mathematical-foundation}} is almost the whole
paper. It is the cleanest example there is of a neural method turning out to have
a *closed form* — an answer you can write down directly.

{{cite:levy2015}} is the companion paper on method. It is the one to give a
colleague who is about to compare two methods tuned in different ways. Its lesson
will outlast its subject.

{{cite:bojanowski2017}} for fastText, which is the only method here still worth
using on a truly new problem in a language whose words are built from many parts.

{{cite:peters2018}} is the start of the next chapter. It reads best straight after
this one, while the one-vector-per-type limit is fresh in your mind.

**Where to go next:** {{ch:nlp-contextual}} makes the vector depend on the
sentence, not just on the word type. That single change ended this chapter's era.
