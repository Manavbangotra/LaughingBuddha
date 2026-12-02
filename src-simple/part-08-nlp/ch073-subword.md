---
id: nlp-subword
number: 73
part: VIII
tier: full
status: draft
requires: [nlp-preprocessing, tf-embeddings, math-probability, math-random-vars,
           py-fundamentals]
provides: [subword-tokenization, byte-pair-encoding, merge-table, wordpiece,
           unigram-tokenizer, sentencepiece, byte-level-bpe, viterbi-segmentation,
           subword-regularization, special-tokens, vocabulary-size-choice,
           compression-ratio]
citations: [gage1994, sennrich2016, schuster2012, wu2016, kudo2018sentencepiece,
            kudo2018subword, radford2019, petrov2023]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Build byte pair encoding (BPE) from scratch. That means both the training
   loop that learns a table of merges, and the encoder that applies it.
2. State WordPiece's rule for choosing a merge exactly. Show that it is a
   pointwise mutual information score, not a frequency count.
3. Derive the unigram tokenizer's objective and its Viterbi decoding. Explain
   what having a probability model gives you that BPE does not have.
4. Explain what SentencePiece changes, and why that change is independent of
   which merge algorithm you pick.
5. Explain why byte-level BPE makes the unknown token impossible by design.
6. Measure compression ratio against the number of merges, and choose a
   vocabulary size from that curve instead of from habit.
7. Say honestly what these algorithms do and do not know about language.

## 2. Why This Matters

**This is the algorithm that runs before every forward pass in the rest of the
book.** A *forward pass* is one run of the model on an input.
{{ch:nlp-preprocessing}} set out the problem. This chapter is the solution the
whole field settled on. GPT, Llama, T5, BERT, and every real-world model in
{{part:10}} tokenize with one of the three algorithms here, or a variant of one.

**It is the shortcut with the biggest consequences in machine learning.**
{{cite:gage1994}} is a 1994 article in a trade magazine about making files
smaller. It contains no linguistics, no statistics beyond counting, and no
learning. {{cite:sennrich2016}} applied it to text without changing it. Today it
is the input layer of models trained on tens of thousands of GPUs. In plain
words: a trick for zipping files now decides how the biggest AI models read.

**The three algorithms differ only a little, but the ways people describe them
differ hugely.** Most second-hand sources get WordPiece's merge rule wrong. They
say it is frequency, when it is really a *likelihood ratio* (a comparison of how
probable things are). Most also mix up SentencePiece with unigram. In fact
SentencePiece runs both BPE and unigram, and its real contribution is neither.
Getting this right is worth a whole chapter, because these details decide how a
model behaves.

**Vocabulary size is a design setting you will have to choose.** You pay for it
with embedding parameters, and you get shorter sequences in return
({{eq:tokenizer-tradeoff}}). The curve that controls this choice can be measured
in a few seconds. Almost nobody measures it.

## 3. Prerequisites

You need {{ch:nlp-preprocessing}} for the tradeoff this chapter resolves, for
fertility (tokens per word), and for the normalisation stage that runs before
any of these algorithms. You need {{ch:tf-embeddings}} for why $|V|$ decides the
parameter count. {{ch:math-probability}} covers the likelihood objective in
{{sec:6-mathematical-foundation}}. {{ch:math-random-vars}} covers the expected
value that the unigram model's EM step maximises. {{ch:py-fundamentals}} covers
the dictionaries and string operations the code uses.

## 4. Intuitive Explanation

You have a corpus (a big body of text) and a budget. You may keep $|V|$ strings,
and every piece of text must be writable as a sequence of them. Which strings do
you keep?

Start with every single character. Nothing is impossible to write, but
everything is as long as it can be. Now spend your budget buying shortcuts. Each
new vocabulary entry is a string of characters that, from now on, counts as one
token.

**The only question is which shortcut to buy next.** The three algorithms give
three different answers.

**BPE buys the most common neighbouring pair.** Look through the corpus. Find the
two neighbouring units that appear together most often. Glue them into one.
Repeat. That is the whole algorithm. It is greedy (it takes the best-looking step
each time), it is unambiguous, and it has no model of anything. It is exactly the
file compressor from 1994.

**WordPiece buys the most surprising pair.** Instead of asking "which pair is most
common?", it asks "which pair appears together far more often than its two halves
would suggest on their own?" `th` is very common. But `t` and `h` are both very
common too, so seeing them together is not remarkable. A pair that is frequent
*and* made of parts that are rare on their own is evidence of a real unit. That
ratio is the rule.

**Unigram buys nothing — it sells.** Start with a large list of candidate pieces.
Then keep throwing away the pieces whose removal hurts a probability model the
least. It prunes instead of merging. The model it prunes against gives it
something the other two lack: a probability for every possible way of splitting
a word. So the "best" split is a calculated answer, not just whatever the greedy
rule happened to produce.

> NOTE: SentencePiece is not a fourth algorithm. It is the decision to feed the
> raw Unicode string in — with spaces treated as an ordinary character, usually
> written `▁` — instead of splitting on whitespace first. It implements BPE and
> unigram; what it changes is the input, and that change is what makes the whole
> pipeline lossless and language-independent.

In plain words: SentencePiece does not decide *how* to merge. It decides *what
goes in* — the raw text, spaces and all — so nothing is lost and no language
needs special rules.

**The mental model:** a tokenizer is a *codebook* (a list of shorthand codes)
fitted by compression. The merge rule is a plan for spending a fixed codebook
budget. Where this picture breaks down: a compressor is judged only by how short
its output is. But a tokenizer also decides which units the model can treat as
single wholes. Nothing in any of these three objectives knows that.

## 5. Formal Explanation

### 5.1 Byte pair encoding

**Training.** You start with a corpus stored as a *multiset* of words (each word
with its count), each word written as a sequence of symbols. You also have a
target number of merges $M$:

1. Set the starting symbol list to the set of characters that appear in the
   corpus.
2. Count every pair of neighbouring symbols across the corpus, weighted by how
   often each word appears.
3. Let $(a,b)$ be the most frequent pair. Add $ab$ to the vocabulary and record
   the merge.
4. Replace every occurrence of the neighbouring pair $(a,b)$ with the single
   symbol $ab$.
5. Go back to step 2, until $M$ merges have been made.

The output is an **ordered list of merges**. The order is essential. When
encoding, you must apply the merges in exactly the order they were learned,
because later merges are built from symbols that earlier merges created.

**Encoding.** Split the input into characters. Then apply the learned merges in
order, each one everywhere it fits, until none applies.

$$
\tau_{\text{BPE}}(w) = \text{apply}(m_M, \cdots \text{apply}(m_2,
 \text{apply}(m_1, \text{chars}(w))))
$$ (eq:bpe-encode)

This always gives the same answer, but it is not the best answer in any sense.
{{sec:13-alternatives}} returns to the fact that a shorter valid split, using
the very same vocabulary, often exists.

### 5.2 WordPiece

WordPiece is BPE with a different step 3. Instead of the most frequent pair, it
picks the pair that most increases the likelihood of the training data under a
unigram model ({{cite:schuster2012}}; described in practical terms in
{{cite:wu2016}}). *Likelihood* here means how probable the model finds the
training text. For a corpus of $N$ symbol tokens, the unigram log likelihood is
$\sum_x c(x)\log p(x)$ with $p(x) = c(x)/N$. Merging $(a,b)$ changes it by an
amount that rises and falls together with

$$
\text{score}(a,b) = \frac{c(ab)}{c(a)\,c(b)}
$$ (eq:wordpiece-score)

where $c(\cdot)$ is a count over the corpus.

**This is a pointwise mutual information rule, not a frequency rule.**
*Pointwise mutual information* (PMI) measures how much more often two things
appear together than chance would predict. Multiply the top and bottom by $N$:

$$
\log \big(N\cdot\text{score}(a,b)\big)
 = \log \frac{p(ab)}{p(a)p(b)} = \text{PMI}(a,b)
$$ (eq:wordpiece-pmi)

So WordPiece merges the pair with the highest PMI, and BPE merges the pair with
the highest joint count. They differ exactly by the bottom of the fraction. That
bottom part holds back pairs that are frequent only because their parts are
frequent.

WordPiece also marks pieces that *continue* a word, instead of pieces that start
one. BERT's vocabulary writes `playing` as `play`, `##ing`, where `##` means "this
piece does not begin a word".

### 5.3 The unigram language model tokenizer

{{cite:kudo2018subword}} turns the construction upside down. Assume a *unigram*
model, where each piece is treated as independent. A split's probability is then
the product of its pieces' probabilities:

$$
P(\vec{x}) = \prod_{i=1}^{k} p(x_i), \qquad \sum_{x \in V} p(x) = 1
$$ (eq:unigram-model)

for a split $\vec{x} = (x_1,\dots,x_k)$ of a string. The best split is

$$
\vec{x}^* = \argmax_{\vec{x}\,\in\,S(w)} \prod_i p(x_i)
$$ (eq:unigram-viterbi)

taken over $S(w)$, the set of all splits of $w$ that use $V$. That set grows
exponentially with word length. But the objective breaks apart position by
position. So {{sec:7-internal-mechanics}} computes it exactly with *dynamic
programming* (solving small sub-problems once and reusing them) in
$O(|w|^2)$.

Training uses EM (expectation–maximisation) plus pruning:

1. Start $V$ with a large set of candidate substrings.
2. **E step**: work out the expected count of each piece under the current $p$.
3. **M step**: set $p(x)$ in proportion to its expected count.
4. **Prune**: for each piece, work out how much the total corpus likelihood
   would drop if it were removed. Drop the pieces at the bottom of that list.
5. Repeat until $|V|$ reaches the target.

Single characters are never pruned. That is what keeps the vocabulary complete.

**What the probability model gives you:** not just one split, but a whole
distribution over splits. If you sample from it during training, you get
**subword regularization**. This is real *data augmentation* — making extra,
varied training data from the same text. The model sees the same text split
differently in each pass through the data (each *epoch*). So it cannot over-fit
to one arbitrary split.

### 5.4 SentencePiece

{{cite:kudo2018sentencepiece}} is a choice about implementation. It is
independent of all three algorithms above. Every earlier subword tool assumed a
*pre-tokenizer* had already split the text on spaces. That has two
consequences:

- It is **wrong for languages without spaces between words** — Japanese,
  Chinese, Thai. For them, "split on spaces first" is not a simplification. It
  means having no sensible behaviour at all.
- It makes **turning tokens back into text ambiguous** everywhere else, because
  the number of spaces between two words was thrown away and must be guessed.

SentencePiece treats the input as a raw stream of Unicode. It stores whitespace
as an ordinary symbol, by convention `▁` (U+2581). Then

$$
\text{detokenize}(\vec{x}) = \text{replace}(\text{concat}(\vec{x}),\ \text{▁} \to \text{space})
$$ (eq:sentencepiece-detok)

is exact, with no guessing rules and no language-specific rules.

### 5.5 Byte-level BPE

{{cite:radford2019}} closes the vocabulary completely: run BPE over **bytes**
instead of Unicode characters. The starting alphabet is exactly the 256 byte
values. So every possible input — any script, any emoji, any broken encoding —
can be represented.

$$
|V| = 256 + M + |\text{specials}|
$$ (eq:byte-bpe-vocab)

**There is no unknown token, and there cannot be one.** This property made
byte-level BPE the default for generative models. A model that may be given any
prompt at all cannot afford an input it is unable to represent.

The cost is fertility on non-Latin scripts. There, one character is two to four
bytes before any merge applies. That is the mechanism behind the gaps between
languages that {{cite:petrov2023}} measured.

## 6. Mathematical Foundation

### 6.1 BPE by hand, completely

Corpus (word: frequency):

$$
\{\ \texttt{low}: 5,\quad \texttt{lower}: 2,\quad \texttt{newest}: 6,\quad
   \texttt{widest}: 3\ \}
$$

The starting symbols are characters, with a word-end marker `_` added to each
word. Here are the pair counts, weighted by word frequency:

- `(e,s)`: appears in `newest` (6) and `widest` (3) → **9**
- `(s,t)`: `newest` (6) + `widest` (3) → **9**
- `(l,o)`: `low` (5) + `lower` (2) → 7
- `(o,w)`: `low` (5) + `lower` (2) → 7
- `(t,_)`: `newest` (6) + `widest` (3) → 9
- `(w,e)`: `newest` (6) + `lower` (2) → 8

Three pairs tie at 9. Ties are broken by a fixed rule — take the one met first.
This is worth noticing: **the vocabulary depends on an arbitrary tie-break.** We
take `(e,s)`.

**Merge 1: `e`+`s` → `es`.** Now `newest` = `n e w es t _`, `widest` = `w i d es
t _`.

Count again: `(es,t)` = 6 + 3 = **9**, still the highest.

**Merge 2: `es`+`t` → `est`.** Now `newest` = `n e w est _`.

Count again: `(est,_)` = 9.

**Merge 3: `est`+`_` → `est_`.** The ending and the word boundary are now one
token.

Count again: `(l,o)` = 7, `(o,w)` = 7, `(w,e)` = 6 + 2 = 8 → take `(w,e)`.

**Merge 4: `w`+`e` → `we`.**

After four merges the vocabulary is the characters plus
$\{\texttt{es}, \texttt{est}, \texttt{est\_}, \texttt{we}\}$, and `newest`
encodes as `n we est_` — three tokens instead of seven.

**Notice what happened at merge 3.** The algorithm glued an ending to a word
boundary. It made a token that means "…est at the end of a word". That is a
sensible unit in terms of *morphology* (how words are built from meaningful
parts). And it came from pure counting, with no knowledge of language. **This is
why BPE looks as if it learns morphology, and why that impression is
misleading.** The same procedure will just as happily make a token that spans the
end of one meaningful part and the start of the next, whenever the counts point
that way.

### 6.2 Why WordPiece's denominator matters

Take a corpus where $c(\texttt{t}) = 10{,}000$, $c(\texttt{h}) = 8{,}000$,
$c(\texttt{th}) = 5{,}000$, and separately $c(\texttt{q}) = 200$,
$c(\texttt{u}) = 3{,}000$, $c(\texttt{qu}) = 195$.

BPE's rule:

$$
c(\texttt{th}) = 5000 \;>\; c(\texttt{qu}) = 195 \implies \text{merge } \texttt{th}
$$

WordPiece's rule {{eq:wordpiece-score}}:

$$
\frac{5000}{10000 \times 8000} = 6.25\times10^{-5},
\qquad
\frac{195}{200\times 3000} = 3.25\times 10^{-4}
$$

$$
\implies \text{merge } \texttt{qu},\ \text{by a factor of } 5.2
$$ (eq:qu-vs-th)

**WordPiece prefers `qu`, and it is right to.** In English, `q` is almost always
followed by `u`. So `qu` is a real unit: once you see a `q`, you know almost
everything about the next letter. `th` is common only because `t` and `h` are
both common. The PMI rule detects the difference. The frequency rule cannot.

In plain words: BPE asks "how often?", WordPiece asks "how much more often than
chance?". Out of 200 `q`s, 195 are followed by `u` — that is no accident.

### 6.3 Viterbi segmentation is exact and cheap

Let $w$ have length $n$. Let $\text{best}(i)$ be the log probability of the best
split of the first part of the word, the prefix $w_{1:i}$. Then

$$
\text{best}(i) = \max_{j < i,\ w_{j+1:i}\,\in\,V}
 \Big[\text{best}(j) + \log p(w_{j+1:i})\Big],
 \qquad \text{best}(0) = 0
$$ (eq:viterbi-recurrence)

Each of the $n$ positions looks back at no more than $n$ earlier positions. So
finding the exact best answer, out of an exponentially large set, costs only
$O(n^2)$ — and in practice $O(nL)$, with $L$ the length of the longest
vocabulary entry.

$\square$

In plain words: instead of trying every split, you walk along the word once and
remember the best way to reach each position. It is like planning the cheapest
route by noting the cheapest way to reach each town along the road.

**This is the concrete difference between unigram and BPE.** BPE's output is
whatever its greedy merge order produced. Unigram's output is the split with the
highest probability under an explicit model, and that can be proved. Does that
matter for quality on the final task? That is a question for experiment, and the
answer is "slightly, sometimes". But it does mean unigram can *sample*
alternative splits, and BPE cannot.

## 7. Internal Mechanics

```mermaid {#fig:bpe-training caption="BPE training and encoding. Training produces an ordered merge list; encoding replays it. The order is load-bearing — merge k may operate on symbols that merge j<k created, so applying the list out of order produces a different, silently wrong segmentation."}
graph TD
  subgraph TRAIN["fit, once"]
    A["corpus → word frequencies"] --> B["split every word<br/>into characters"]
    B --> C["count adjacent pairs<br/>weighted by word frequency"]
    C --> D{"budget<br/>exhausted?"}
    D -- no --> E["merge the argmax pair<br/>append to merge list"]
    E --> C
    D -- yes --> F["merge list m₁…m_M<br/>+ vocabulary"]
  end
  subgraph ENCODE["serve, every request"]
    G["word → characters"] --> H["apply m₁, then m₂, …<br/>in learned order"]
    H --> I["token strings → IDs"]
  end
  F -.->|frozen artefact| H
  style F fill:#dfe,stroke:#5a5
```

**What the training loop costs.** A simple implementation counts every pair again
after every merge. That costs $O(M \cdot |C|)$ for a corpus of size $|C|$ and $M$
merges. With $M = 50{,}000$ on a large corpus, that is far too slow. Real
implementations keep an index from each pair to the words that contain it. After
a merge, they update only the words that changed. The from-scratch code in
{{sec:8-implementation}} uses the simple version, because that is the one you can
read. Speeding it up is left as an exercise.

**Storing words with their counts.** Notice that training works on *unique words
with counts*, not on the raw stream of tokens. A corpus of a billion tokens may
have only a few million different words. So this cuts the work by two or three
*orders of magnitude* — that is, by a factor of a hundred to a thousand. It is
also why the word-end marker matters. Without it, merges could cross from one
word into the next, and counting each unique word once would no longer be valid.

**What encoding costs.** Applying $M$ merges to a word of length $n$ in the simple
way costs $O(Mn)$. Real encoders instead use a *priority queue* — a structure
that always hands you the highest-ranked item next — over the merge ranks. That
gives $O(n\log n)$ per word. They also cache the result for each unique word.
This works very well, because word frequencies follow Zipf's law: a small number
of words make up most of the text, so most lookups hit the cache.

## 8. Implementation

Here is a complete BPE trainer and encoder. This is the whole algorithm. Nothing
is left out to save space.

```python {tier=A name=bpe-from-scratch}
"""Byte pair encoding: train a merge table, then apply it. Complete."""
from collections import Counter

CORPUS = """
the quick brown fox jumps over the lazy dog the quick brown fox
lowest lower low newest newer new widest wider wide
the lowest of the low and the newest of the new
tokenization tokenizer tokenized tokenizing token tokens
"""


def word_freqs(text):
    """Training operates on unique words with counts, not the raw stream."""
    return Counter(text.split())


def pair_counts(splits, freqs):
    """Count adjacent symbol pairs, weighted by the frequency of their word."""
    pairs = Counter()
    for word, symbols in splits.items():
        f = freqs[word]
        for a, b in zip(symbols, symbols[1:]):
            pairs[(a, b)] += f
    return pairs


def merge_pair(splits, pair):
    """Replace every adjacent occurrence of `pair` with the joined symbol."""
    a, b = pair
    joined = a + b
    out = {}
    for word, symbols in splits.items():
        merged, i = [], 0
        while i < len(symbols):
            if i < len(symbols) - 1 and symbols[i] == a and symbols[i + 1] == b:
                merged.append(joined)
                i += 2
            else:
                merged.append(symbols[i])
                i += 1
        out[word] = merged
    return out


def train_bpe(text, n_merges):
    """Returns the ordered merge list and the resulting vocabulary."""
    freqs = word_freqs(text)
    # '_' marks the end of a word, so merges cannot cross word boundaries and
    # a suffix at word-end is distinguishable from the same letters inside.
    splits = {w: list(w) + ["_"] for w in freqs}
    vocab = {s for symbols in splits.values() for s in symbols}
    merges = []
    for _ in range(n_merges):
        pairs = pair_counts(splits, freqs)
        if not pairs:
            break
        best = max(pairs, key=lambda p: (pairs[p], p))   # deterministic tie-break
        if pairs[best] < 2:
            break
        merges.append(best)
        vocab.add(best[0] + best[1])
        splits = merge_pair(splits, best)
    return merges, vocab


def encode(word, merges):
    """Replay the merges in the order they were learned. Order is load-bearing."""
    symbols = list(word) + ["_"]
    for a, b in merges:
        merged, i = [], 0
        while i < len(symbols):
            if i < len(symbols) - 1 and symbols[i] == a and symbols[i + 1] == b:
                merged.append(a + b)
                i += 2
            else:
                merged.append(symbols[i])
                i += 1
        symbols = merged
    return symbols


merges, vocab = train_bpe(CORPUS, n_merges=40)

print(f"vocabulary: {len(vocab)} symbols after {len(merges)} merges")
print(f"first ten merges: {[a + b for a, b in merges[:10]]}\n")

for w in ["token", "tokenizer", "tokenizers", "unbelievable", "lowest"]:
    pieces = encode(w, merges)
    print(f"{w:<14} -> {' '.join(pieces):<40} ({len(pieces)} tokens)")

# The critical property: a word never seen in training is still representable,
# because the character symbols are always in the vocabulary.
assert "unbelievable" not in CORPUS
assert "".join(encode("unbelievable", merges)).rstrip("_") == "unbelievable"
print("\nunseen word encodes losslessly — no UNK is possible")
```

`tokenizers` was never in the training corpus, and it still encodes. It reuses
the pieces learned from `tokenizer` and `tokens`. That is the *open-vocabulary*
property: new words can always be built from known pieces. It is the whole reason
this replaced word-level splitting.

Next is the vocabulary-size curve. This is the measurement you should make before
choosing $|V|$:

```python {tier=A name=merges-vs-compression}
"""How much compression does each additional merge buy?"""
from collections import Counter

CORPUS = """
the quick brown fox jumps over the lazy dog the quick brown fox
lowest lower low newest newer new widest wider wide
the lowest of the low and the newest of the new
tokenization tokenizer tokenized tokenizing token tokens
statistical machine learning learns statistics from machines
"""


# A minimal trainer, re-declared so this listing stands alone.
def _wf(t):
    return Counter(t.split())


def _pairs(sp, fr):
    p = Counter()
    for w, s in sp.items():
        for a, b in zip(s, s[1:]):
            p[(a, b)] += fr[w]
    return p


def _merge(sp, pair):
    a, b = pair
    out = {}
    for w, s in sp.items():
        m, i = [], 0
        while i < len(s):
            if i < len(s) - 1 and s[i] == a and s[i + 1] == b:
                m.append(a + b); i += 2
            else:
                m.append(s[i]); i += 1
        out[w] = m
    return out


def total_tokens(splits, freqs):
    return sum(len(s) * freqs[w] for w, s in splits.items())


freqs = _wf(CORPUS)
splits = {w: list(w) + ["_"] for w in freqs}
base = total_tokens(splits, freqs)
n_words = sum(freqs.values())
n_chars = sum(len(w) * f for w, f in freqs.items())

print(f"{'merges':>7} {'vocab':>7} {'tokens':>8} {'fertility':>10} "
      f"{'chars/token':>12} {'marginal':>9}")
prev = base
for step in range(0, 61):
    if step:
        p = _pairs(splits, freqs)
        if not p:
            break
        best = max(p, key=lambda k: (p[k], k))
        splits = _merge(splits, best)
    if step % 10 == 0:
        t = total_tokens(splits, freqs)
        marginal = (prev - t) / 10 if step else 0.0
        print(f"{step:>7} {len(set(s for v in splits.values() for s in v)):>7} "
              f"{t:>8} {t / n_words:>10.2f} {n_chars / t:>12.2f} "
              f"{marginal:>9.1f}")
        prev = t

print("\nThe marginal column is the point: the first merges buy a great deal "
      "and later ones buy progressively less, which is the curve that should "
      "decide the vocabulary size.")
```

The `chars/token` column is the compression ratio. It is the number that turns
into money: more characters per token means fewer tokens per request.

Finally, here is WordPiece's rule compared with BPE's on the same corpus. It makes
{{eq:qu-vs-th}} concrete:

```python {tier=A name=wordpiece-vs-bpe-criterion}
"""The same pair counts, ranked by frequency and by the WordPiece score."""
from collections import Counter

TEXT = ("the theory that the queen requires a quiet quarter is quite the "
        "thing that these theorists think through thoroughly, and the "
        "quantity of quotations they require is quite the quandary")

symbols = Counter(TEXT.replace(" ", ""))
pairs = Counter()
for word in TEXT.split():
    for a, b in zip(word, word[1:]):
        pairs[(a, b)] += 1

rows = []
for (a, b), c_ab in pairs.items():
    if c_ab < 2:
        continue
    bpe_score = c_ab
    wp_score = c_ab / (symbols[a] * symbols[b])      # equation (eq:wordpiece-score)
    rows.append((a + b, c_ab, symbols[a], symbols[b], bpe_score, wp_score))

print("Top 6 by BPE's criterion (raw joint count):")
for p, c, ca, cb, _, wp in sorted(rows, key=lambda r: -r[4])[:6]:
    print(f"  {p:<4} count={c:<4} c(a)={ca:<4} c(b)={cb:<4} wp={wp:.2e}")

print("\nTop 6 by WordPiece's criterion (pointwise mutual information):")
for p, c, ca, cb, _, wp in sorted(rows, key=lambda r: -r[5])[:6]:
    print(f"  {p:<4} count={c:<4} c(a)={ca:<4} c(b)={cb:<4} wp={wp:.2e}")

qu = next((r for r in rows if r[0] == "qu"), None)
th = next((r for r in rows if r[0] == "th"), None)
if qu and th:
    print(f"\nqu: count {qu[1]}, wp score {qu[5]:.2e}")
    print(f"th: count {th[1]}, wp score {th[5]:.2e}")
    print(f"BPE prefers 'th' by count ({th[1]} > {qu[1]}); "
          f"WordPiece prefers 'qu' by {qu[5] / th[5]:.1f}x")
```

The two rankings disagree, and the disagreement follows a pattern. BPE's list is
full of pairs of common letters. WordPiece's list is full of pairs that really do
predict each other.

## 9. Practical Example

A team is fitting a tokenizer for a code assistant. The obvious move is to copy a
general-purpose setup — 32,000 merges, fitted on web text — because that is what
everything else uses. The measurement that shows why this is wrong takes less
than a minute.

Code uses symbols in a different mix from ordinary prose. It has four-space
indents, `_` and `.` inside names, and `()` and `[]` very often. It also has
camelCase and snake_case compound names, which a vocabulary fitted on prose has
never seen as units.

```python {tier=A name=domain-fitted-vocabulary}
"""Fitting on the wrong domain has a measurable, and large, cost."""
from collections import Counter

PROSE = """
the report describes how the team measured the effect of the change on the
users of the service and the results were consistent with the earlier study
which described a similar effect in a different population of users
"""

CODE = """
def get_user_by_id(self, user_id): return self._db.get_user(user_id)
def get_user_by_name(self, user_name): return self._db.get_user_by(user_name)
def set_user_name(self, user_id, user_name): self._db.set_user(user_id, user_name)
class UserRepository: def __init__(self, db_conn): self._db = db_conn
"""


def train(text, n_merges):
    freqs = Counter(text.split())
    splits = {w: list(w) + ["_"] for w in freqs}
    merges = []
    for _ in range(n_merges):
        p = Counter()
        for w, s in splits.items():
            for a, b in zip(s, s[1:]):
                p[(a, b)] += freqs[w]
        if not p or max(p.values()) < 2:
            break
        best = max(p, key=lambda k: (p[k], k))
        merges.append(best)
        a, b = best
        new = {}
        for w, s in splits.items():
            m, i = [], 0
            while i < len(s):
                if i < len(s) - 1 and s[i] == a and s[i + 1] == b:
                    m.append(a + b); i += 2
                else:
                    m.append(s[i]); i += 1
            new[w] = m
        splits = new
    return merges


def apply_merges(text, merges):
    total = 0
    for word in text.split():
        s = list(word) + ["_"]
        for a, b in merges:
            m, i = [], 0
            while i < len(s):
                if i < len(s) - 1 and s[i] == a and s[i + 1] == b:
                    m.append(a + b); i += 2
                else:
                    m.append(s[i]); i += 1
            s = m
        total += len(s)
    return total


prose_merges = train(PROSE, 40)
code_merges = train(CODE, 40)
words = len(CODE.split())

matched = apply_merges(CODE, code_merges)
mismatched = apply_merges(CODE, prose_merges)

print(f"code text: {words} words")
print(f"  tokenized with a code-fitted vocabulary:  {matched:>4} tokens "
      f"(fertility {matched / words:.2f})")
print(f"  tokenized with a prose-fitted vocabulary: {mismatched:>4} tokens "
      f"(fertility {mismatched / words:.2f})")
print(f"  penalty for the mismatch: {mismatched / matched:.2f}x")
print("\nThe penalty is paid on every request, forever, and it is invisible "
      "unless it is measured before the vocabulary is frozen.")
```

The mismatch penalty is a permanent multiplier on the cost of serving the model.
It also permanently shrinks how much useful text fits in the context. And it
cannot be fixed after pretraining. That is what makes this decision worth ten
minutes of measuring.

> PRODUCTION TIP: Fit a candidate vocabulary on a sample of your *actual traffic*
> and compare its fertility against the vocabulary you were going to adopt. If
> the ratio is above roughly 1.2, the domain mismatch is costing more than most
> inference optimisations will ever save.

In plain words: if the borrowed tokenizer needs 20% more tokens than one fitted
on your own data, you are losing more money than most speed tricks will win back.

## 10. Production Considerations

**The merge list is a frozen product and must be versioned like one.** It is not
a setting, and you cannot rebuild it from anything else. It is the output of a fit
over a corpus that may no longer exist. Store it with the model weights, take its
hash (a fingerprint of its contents), and refuse to load a mismatched pair
({{ch:mle-registry}}).

**Encoding speed matters when you process data at scale.** A simple $O(Mn)$
encoder is fine for chat. It is a disaster for indexing a large set of documents
({{part:12}}). Real encoders are compiled and use a priority queue over merge
ranks. Cache encoded results, keyed on each unique word.

**Reserve IDs for special tokens when you fit.** Set aside a block of unused IDs
before you freeze the vocabulary. If you add `[TOOL_CALL]` later without
reserved space, you must either retrain the embedding matrix or add IDs whose
embeddings were never trained.

**Vocabulary size is a decision about serving cost, not only about quality.** A
larger $|V|$ costs $2|V|d$ parameters, plus a wider softmax at every step of
generating text ({{ch:llm-decoding}}). In return, every request needs fewer
tokens. At high volume, the saving on tokens usually wins. At small scale, the
parameter cost usually wins.

**Metrics to log:** compression ratio (characters per token) on live traffic,
byte-fallback rate, and encoding time at p99 (the slowest 1 in 100 requests). The
first two drift as traffic changes. The third does not drift, but it can get
worse when you upgrade a library.

## 11. Common Mistakes

**Beginners:**

*Believing BPE learns morphology.* It learns frequency. Pieces that look like
real word parts are a common side effect, not a goal, and relying on them is
unwise. {{sec:6-mathematical-foundation}} showed an ending appear, and also showed
why nothing guarantees it.

*Applying merges in the wrong order, or as an unordered set.* The merge list is
ordered, and later merges use symbols that earlier ones created. Applying them as
an unordered set gives different output that is silently wrong.

*Assuming two tokenizers with the same vocabulary size are comparable.* If they
were fitted on different corpora, they behave completely differently on your
text. Only fertility measured on your traffic can compare them.

**Experienced practitioners:**

*Fitting the vocabulary on cleaned data and then serving raw data.* The fit sees
data that real traffic does not match. So fertility in production is worse than
the fit reported.

*Ignoring the tie-break.* The worked example in
{{sec:6-mathematical-foundation}} had a three-way tie at the first merge.
Different implementations break ties differently. So "BPE with 32k merges" does
not pin down one single tokenizer. That matters when you try to reproduce a
published result.

*Mixing up SentencePiece with unigram.* SentencePiece runs both BPE and unigram.
Its contribution is the rule of feeding in raw Unicode. Saying "we used
SentencePiece" does not tell anyone which merge algorithm is running.

*Reusing a tokenizer across model families.* Token counts differ by tens of
percent, so any budget or context calculation you carry across will be wrong.

## 12. Failure Modes

**Domain mismatch.** The vocabulary was fitted on data that real traffic does not
match, so fertility stays high forever. *Symptom:* each request costs more than
in a similar system, with no difference in quality. *Detection:* the measurement
from {{sec:9-practical-example}}. *Fix:* only at pretraining time, or by adapting
the vocabulary ({{ch:nlp-preprocessing}} §15).

**Greedy suboptimality.** BPE's output is not the shortest split possible with
its own vocabulary. A word may encode in five pieces when a four-piece split
exists, because the greedy order committed too early. *Symptom:* you cannot see it
unless you compare against a Viterbi decode over the same vocabulary.
*Consequence:* a few percent of extra, unnecessary fertility.

**Frozen vocabulary versus changing traffic.** New product names, new libraries
and new slang all arrive after the fit. They break into fragments, and the
byte-fallback rate slowly rises over months. *Detection:* track the compression
ratio on live traffic over time, not on a fixed benchmark.

**Numbers and names broken into fragments.** BPE gives whole tokens to common
numbers and splits rare ones in arbitrary ways. The same happens to names in
code. *Symptom:* errors in arithmetic and in copying names, which depend on the
exact string. *Mitigation:* some tokenizers force every digit to be its own
token. That gives up some compression in return for consistency — a deliberate
choice that goes against the compression goal.

**Whitespace-boundary ambiguity in pipelines without SentencePiece.** Turning
tokens back into text means guessing the spaces, and the guess is wrong for code,
for CJK (Chinese, Japanese, Korean) text, and for anything where runs of spaces
matter. *Symptom:* generated code with broken indentation, and round-trip tests
that fail only on whitespace.

## 13. Alternatives

{#tbl:subword-algorithms caption="The three merge criteria and what each optimises. All three produce complete vocabularies when combined with a character or byte base alphabet; they differ in what they consider a good unit and in whether a segmentation has a probability."}

| Algorithm | Criterion | Direction | Segmentation | Probabilistic |
|---|---|---|---|---|
| BPE {{cite:sennrich2016}} | joint count $c(ab)$ | grow by merging | greedy, deterministic | no |
| WordPiece {{cite:schuster2012}} | PMI $c(ab)/c(a)c(b)$ | grow by merging | greedy longest-match | implicitly |
| Unigram {{cite:kudo2018subword}} | likelihood loss on removal | shrink by pruning | Viterbi, exact | **yes** |
| Byte-level BPE {{cite:radford2019}} | joint count, over bytes | grow by merging | greedy | no |
| Word-level | frequency cutoff | — | trivial | no |
| Character / byte | none | — | trivial | no |

**Which to choose.** For a generative model that may be given any prompt at all,
use byte-level BPE. Completeness is not up for negotiation. For an encoder that
works on a known kind of text, WordPiece and unigram are both reasonable, and the
difference is small. For a model that handles many languages, unigram with
SentencePiece is the common choice. Part of the reason is that subword
regularization helps most where data is thinnest.

**What each one approximates and what it computes exactly.** BPE and WordPiece
compute *a* split. Unigram computes *the* most probable split under its model
{{eq:unigram-viterbi}}, and that decode is exact. But the model itself is only a
unigram approximation — it pretends pieces are independent. So an exact decode
does not mean a correct result. It is worth one sentence to be precise about
which layer is exact.

## 14. Evaluation

**Is the implementation correct?**

1. **Round trip.** `decode(encode(s)) == s` for every $s$ in a test set that
   includes emoji, CJK text, and code. For byte-level BPE this must hold for any
   bytes at all, including invalid UTF-8.
2. **Same output on every run and every platform**, including how ties are
   broken.
3. **Merge order is respected.** A test that shuffles the merge list and checks
   that the output changes is a real regression test (a test that catches things
   breaking later).
4. **Completeness.** No input in a held-out sample produces `UNK`.

**Is this vocabulary good for this traffic?**

1. **Compression ratio** (characters per token) on a sample of real traffic. This
   is the main number.
2. **Fertility** ({{eq:fertility}}) for each language and each content type.
3. **The marginal-merge curve** from `merges-vs-compression`. It is what makes
   $|V|$ a measured decision instead of a copied one.
4. **Performance on the final task, with the tokenizer as the only thing you
   change.** This is expensive and decisive. It is the only one that answers the
   real question.

A tokenizer that wins on 1-3 and loses on 4 should lose. In practice, you run 1-3
all the time, and you run 4 once, before the vocabulary is frozen forever.

## 15. Advanced Concepts

**Subword regularization.** {{maturity:ESTABLISHED}} You sample from
{{eq:unigram-model}}'s distribution over splits during training. So the model sees
the same string split differently in different epochs ({{cite:kudo2018subword}}).
It is real data augmentation, and it helps most when data is scarce.
BPE-dropout gets a similar effect by randomly skipping merges.

**Trimming or growing the vocabulary after pretraining.** {{maturity:EMERGING}}
You can remove unused rows to shrink a deployed model. Or you can add tokens for
your domain, with embeddings started from the average of the pieces they used to
be split into. The second is one of the few fixes you can apply after the fact to
a frozen tokenizer.

**Moving a tokenizer between models.** {{maturity:EMERGING}} This means mapping
one model's vocabulary into another's, so weights can be reused across
tokenizers. It is driven by *model merging* (combining trained models) and by
adapting models fitted on English to other languages.

**Learned or differentiable segmentation.** {{maturity:RESEARCH FRONTIER}} The
idea is to train the splitting together with the model. The obstacle is that
splitting is a discrete, yes-or-no choice. The smooth approximations that allow
gradients have not yet paid for their cost at scale.

**Multi-token prediction and tokenizer-aware decoding.** {{maturity:EMERGING}}
Once you accept that tokens are just a side product of compression, "predict the
next token" is an arbitrary unit of prediction. Predicting several tokens at once
becomes a natural question. {{part:16}} returns to this.

## 16. Connection to Previous Chapters

**Looking back.** {{ch:nlp-preprocessing}} set up {{eq:tokenizer-tradeoff}}, and
this chapter resolves it. Subword vocabularies get completeness *and* low
fertility, which is why word-level and character-level splitting both
disappeared. {{ch:tf-embeddings}} priced $|V|$ in parameters, which is one side of
the vocabulary-size decision. {{ch:math-probability}} supplies the likelihood that
{{eq:unigram-model}} maximises. {{ch:math-random-vars}} supplies the expected
counts that the EM step uses. {{ch:ds-feature-eng}} made the point that features
are fitted products, which need the same careful versioning as models. That point
applies here in its strongest form.

**Looking ahead.** {{ch:llm-anatomy}} takes the token IDs this chapter produces
and follows them to logits. {{ch:llm-decoding}} shows the softmax over $|V|$ at
every step, which is the other side of the vocabulary-size cost.
{{ch:rag-chunking}} faces the same cut-the-text problem at the level of whole
documents, again with no principled objective. {{part:15}} counts the embedding
matrix as a memory cost when models are quantised (stored with fewer bits) to run
locally.

## 17. Exercises

**Beginner**

1. Run BPE by hand for three merges on the corpus `{aaab: 3, aab: 2}`. Give the
   vocabulary and the merge list.
2. Explain in two sentences why the merge list is ordered and not just a set.
3. Given $c(a)=100$, $c(b)=50$, $c(ab)=40$ and $c(x)=1000$, $c(y)=900$,
   $c(xy)=300$, say which pair BPE merges and which pair WordPiece merges. Show
   the arithmetic.

**Intermediate**

4. Prove that a byte-level BPE vocabulary is complete for every possible input
   byte string. Say where the argument would fail if the starting alphabet were
   characters instead of bytes.
5. Use {{eq:viterbi-recurrence}} to split `abcabc` under
   $V=\{a,b,c,ab,bc,abc\}$ with $p = (0.1, 0.1, 0.1, 0.25, 0.2, 0.25)$. Show the
   dynamic programming (DP) table.
6. Explain why training on unique words with counts, instead of on the raw stream
   of tokens, is valid. Give a case where it would not be.

**Advanced**

7. Build a corpus and a vocabulary where BPE's greedy split is strictly longer
   than the Viterbi split over the same vocabulary. Put a number on the gap.
8. WordPiece's rule comes from the gain in likelihood from a merge. Carry out that
   derivation, and find the approximation that turns it into
   {{eq:wordpiece-score}}.
9. Argue for or against forcing every digit to be its own token. Use the cost in
   fertility and the benefit of consistent arithmetic.

**Implementation**

10. Replace the simple recount in `bpe-from-scratch` with an index from pairs to
    the words they affect, updated step by step. Measure the speed-up as the
    number of merges grows, and confirm the output is identical byte for byte.
11. Build the unigram tokenizer. Start a candidate vocabulary from all substrings
    up to length 6, run EM, prune to a target size, and decode with the Viterbi
    recurrence {{eq:viterbi-recurrence}}. Compare its fertility with BPE at the
    same vocabulary size.
12. Build subword regularization by sampling splits from the unigram model. Show
    that the same string gives different splits on different draws.
13. Extend `bpe-from-scratch` to byte level. Work on `bytes` instead of `str`.
    Check with a property test (a test run on many random inputs) that any byte
    string round-trips — including sequences that are not valid UTF-8.

**Reasoning**

14. A colleague suggests doubling the vocabulary to halve fertility. Use
    {{eq:zipf-coverage}} to explain why the second half of that sentence is
    wrong.
15. Explain why unigram can do subword regularization and BPE cannot, in terms of
    what each algorithm's output actually is.

## 18. Interview Questions

**Beginner**

1. What problem does subword tokenization solve that word-level tokenization does
   not?
2. Walk through BPE training on a three-word corpus.
3. What is the difference between a merge list and a vocabulary?

**Intermediate**

4. How does WordPiece's merge rule differ from BPE's, and why does the difference
   matter?
5. What exactly does SentencePiece add? Is it an algorithm?
6. Why can byte-level BPE never output an unknown token?

**Senior**

7. You are choosing a vocabulary size for a model that will mostly handle code.
   What do you measure, and what do you trade off?
8. A model has a tokenizer fitted on 2019 web text, and it now serves 2026
   traffic. What gets worse? How would you detect it? What can you actually do?
9. When would you choose unigram over BPE? Be specific about the evidence.

**Systems**

10. Design a tokenization service for a pipeline that takes in a billion
    documents. Cover throughput, caching, and versioning.
11. Two models in one product have different tokenizers. How do you build a
    cost-estimation API that is correct for both?

## 19. Research Questions

**Is there a splitting objective that matches the downstream loss?** Every
algorithm here optimises compression or likelihood of the *text*, not the
performance of the *model*. What would it take to optimise the thing we really
care about? Why has nobody made it work? Begin from {{cite:kudo2018subword}}'s
objective and ask what it is standing in for.

**How much does the greedy gap cost?** Exercise 7 builds a case where BPE's split
is longer than it needs to be. Measure this at scale. On a real corpus, what
share of fertility comes purely from greedy choices, and could be won back by
Viterbi decoding over the identical vocabulary? The experiment is a weekend's
work, and the answer does not seem to have been published.

**Can vocabulary space be shared fairly across languages?**
{{cite:petrov2023}} measured the unfairness. Write the sharing as a constrained
optimisation: make the worst language's fertility as low as possible, within a
fixed vocabulary budget. Then ask what the fair solution costs English.

**Does the tokenizer's arbitrariness matter at scale?** Larger models seem to
cope better with tokenization problems. Is that a real trend or a side effect of
how it was measured? If it is real, does the problem solve itself?

## 20. Chapter Summary

Subword tokenization resolves the tradeoff between vocabulary size and sequence
length. It lets counts over the corpus decide the units. Common strings stay
whole. Rare ones break into pieces. And because the starting alphabet is always
kept, every input can be represented.

**BPE** merges the most frequent neighbouring pair, again and again. It produces
an ordered merge list that must be replayed in the same order when encoding. It
is {{cite:gage1994}}'s file-compression algorithm, applied to text without change
by {{cite:sennrich2016}}, and it has no model of language.

**WordPiece** merges the pair that maximises $c(ab)/c(a)c(b)$.
{{eq:wordpiece-pmi}} shows that this is pointwise mutual information. The bottom
of that fraction is the whole difference from BPE, and it is what makes `qu` beat
`th`.

**Unigram** works the other way round: start large, then prune by likelihood
loss. It is the only one of the three with an explicit probability model. That
model gives an exact Viterbi decode {{eq:viterbi-recurrence}} and a distribution
over splits. BPE cannot provide either, and subword regularization needs the
second.

**SentencePiece** is independent of all three. It feeds in raw Unicode with
whitespace as an ordinary symbol. That makes splitting lossless, reversible, and
correct for languages that do not put spaces between words.

**Byte-level BPE** makes completeness built in. With 256 starting symbols, the
unknown token cannot exist. The cost is higher fertility on non-Latin scripts.

The practical consequences can be measured, and they are mostly ignored.
Vocabulary size should come from the curve of extra compression per merge, not
from habit. A mismatch between the fitting corpus and real traffic is a permanent
multiplier on cost. And the merge list is a frozen product that must be versioned
with the model, because it cannot be rebuilt from anything.

## 21. Further Reading

{{cite:sennrich2016}} is three pages of algorithm, and you should read all of it.
What stands out on a careful reading is how little is there. The method section is
one figure and one paragraph. The paper's contribution is noticing that an
existing compression algorithm solves an open-vocabulary problem that nobody had
linked it to.

{{cite:kudo2018subword}} is the most technically interesting paper in this
chapter, because it is the only one that starts from an objective. Sections 3.1
and 3.2 give the model and the EM procedure in a compact form. Read it after you
have built BPE, when the contrast will make sense.

{{cite:kudo2018sentencepiece}} is a demo paper and reads like one. But §2 is the
clearest statement anywhere of why splitting on spaces first is a bug, not a
convenience.

{{cite:schuster2012}} is where WordPiece came from, and it is behind a paywall.
§3.1 of {{cite:wu2016}} is the description you can actually get to, and it is what
most implementations follow. Read the second and cite the first.

{{cite:gage1994}} is worth finding for one reason. You read a 1994 article on data
compression and recognise in it, unchanged, the input layer of a modern language
model. That is the quickest cure there is for the belief that tokenizers know
something about language.

**Where to go next:** {{ch:nlp-static-embeddings}} takes the units this chapter
produces and asks what vector each one should get. It is the first learned
representation in this part, and the origin of the geometry that {{part:11}}
builds its infrastructure around.
