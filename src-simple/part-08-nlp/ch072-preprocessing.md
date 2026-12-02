---
id: nlp-preprocessing
number: 72
part: VIII
tier: full
status: draft
requires: [tf-embeddings, tf-architectures, ds-cleaning, py-fundamentals,
           ml-metrics]
provides: [tokenization, token, vocabulary, out-of-vocabulary, unicode-normalization,
           tokenizer-fertility, character-tokenization, word-tokenization,
           byte-tokenization, text-preprocessing-pipeline, lemmatization-stemming]
citations: [petrov2023, rust2021, sennrich2016, radford2019, kudo2018sentencepiece,
            conneau2020xlmr]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. State the tokenization problem formally, as a choice of *segmentation
   function* — the rule that cuts text into pieces. Explain why it has no
   single correct answer.
2. Derive the three-way tradeoff between vocabulary size, sequence length, and
   the out-of-vocabulary rate. Show that you cannot optimise the three
   separately.
3. Compute a tokenizer's **fertility** (how many tokens a word becomes, on
   average). Use it to compare how text is split across languages and content
   types.
4. Explain why Unicode normalisation is needed for correctness, not just for
   neatness. Name the case where NFC and NFKC make the model behave differently.
5. Explain why lowercasing, stopword removal and stemming dropped out of the
   NLP pipeline. Name the two situations where they are still the right call.
6. Put numbers on what tokenization costs a non-English user in money, waiting
   time (latency), and usable context.
7. Choose how finely to cut text based on measured cost, not on habit.

## 2. Why This Matters

**Every model in the remaining twenty-one parts of this book starts with the
step this chapter describes.** Before an embedding is looked up
({{ch:tf-embeddings}}), and before a single attention score is computed, a
string of text becomes a list of integers. That step is not learned together
with the rest of the model. It is fitted once, frozen, and then everything after
it depends on it.

**It is the last hand-designed part of a modern language model, and it is the
part people think about least.** The architecture is learned. The weights are
learned. But the way text is cut up is a *greedy heuristic* — a quick rule of
thumb that takes the best-looking step each time — fitted to a body of text
(a *corpus*) that somebody chose. After that, it can never change for the
model's whole life.

**It has a price, in real money.** {{cite:petrov2023}} took the same content,
translated into different languages, and measured its length in tokens. The
lengths differed by up to a factor of fifteen. API prices, waiting time and
context limits are all counted in tokens. So the very same request costs a
Burmese speaker about ten times more — an *order of magnitude* more — than an
English speaker. That is not a rounding error. Nobody chose it as a policy
either. It simply follows from which corpus the tokenizer was fitted on.

**It causes model failures that look like reasoning failures.** Suppose a model
cannot correctly compare `9.11` and `9.9`. It may be bad at arithmetic. Or its
tokenizer may have cut those strings into pieces that wreck the place-value
structure — the idea that each digit position means ones, tenths, hundredths.
These two problems need different fixes. To tell them apart, you need to know
what the tokenizer did. {{sec:12-failure-modes}} lists the whole family of such
failures.

## 3. Prerequisites

You need {{ch:tf-embeddings}} for the embedding matrix that takes in token IDs.
It also explains why vocabulary size decides the parameter count, not just
which words are covered. You need {{ch:tf-architectures}} for what a "sequence"
means to a transformer. {{ch:ds-cleaning}} gives the general rule that choices
made while preparing data are really modelling choices.
{{ch:py-fundamentals}} covers Python's string and bytes types, which this
chapter's failure modes depend on. {{ch:ml-metrics}} gives you the habit of
measuring a design choice instead of arguing about it.

## 4. Intuitive Explanation

A model takes in vectors, and each vector is looked up by an integer. So
somewhere between a user typing a sentence and the first matrix multiplication,
the sentence must become a list of integers. The question is where to cut.

Three answers are obvious, and all three are bad.

**Cut at every character.** The vocabulary is tiny — a hundred symbols or so —
and every possible input can be written down. But the sequence becomes five
times longer than the word count. Attention costs $O(T^2)$
({{ch:tf-complexity}}): its cost grows with the square of the length. So five
times longer means twenty-five times more expensive. Worse, the model must spend
its early layers learning again that `c`,`a`,`t` belongs together as one unit.
That is model capacity spent on something a cutting rule could have handled for
free.

**Cut at every word.** Sequences are short and each piece has meaning. But the
vocabulary has no limit. English has hundreds of thousands of word forms, and
new ones appear all the time. Any fixed vocabulary will meet words it has never
seen. Those become a single `UNK` ("unknown") placeholder, which means the model
literally cannot read them. And the words most likely to be unknown are names
and technical terms — exactly the words that carry the important information.

**Cut at every byte.** Nothing can ever fail to be written down, and the
vocabulary is exactly 256. But for non-ASCII text (anything beyond plain
English letters), sequences get even longer than with characters, because one
character may take four bytes.

> NOTE: The three failures are the same failure seen from three sides. Short
> sequences require a large vocabulary; a bounded vocabulary requires small
> units; small units make long sequences. You are choosing a point on a curve,
> not finding a right answer.

In plain words: you can have short sequences, a small vocabulary, or no unknown
words — and getting more of one costs you another. It is like packing a
suitcase: bigger items mean fewer of them, but they may not fit.

The fix — the subject of {{ch:nlp-subword}} — is to let the data choose the
pieces. Keep common words whole. Break rare words into smaller pieces. Let a
count over the data decide which is which. This chapter sets out what that
choice is up *against*.

**The mental model to carry:** the tokenizer is a *lossy compressor* — a
squeezer that may throw some detail away — whose codebook was fitted to one
corpus. Every property of the model after it depends on how well that corpus
matched the text you actually send: cost, context length, arithmetic skill, and
fairness across languages. Where this picture breaks down: the tokenizer is not
*only* a compressor. The pieces it produces are the smallest units the model can
reason about as wholes. A compressor that hides structure the model needs is
worse than a less efficient one that keeps it visible.

## 5. Formal Explanation

### 5.1 The segmentation function

Let $\Sigma$ be an alphabet (Unicode code points, or bytes) and $\Sigma^*$ the
set of all finite strings made from it. A **tokenizer** is a pair $(V, \tau)$.
Here $V \subset \Sigma^*$ is a finite **vocabulary** of strings, and

$$
\tau : \Sigma^* \to V^*
$$ (eq:tokenizer-map)

is a segmentation function. It maps a string to a sequence of vocabulary items.

Two properties matter, and they are independent of each other:

**Losslessness.** $\tau$ is lossless if there is a $\tau^{-1}$ with
$\tau^{-1}(\tau(s)) = s$ for all $s$. In plain words: if you join the pieces
back together, you must get the exact input back. That includes whitespace,
which is where careless implementations fail.

**Completeness.** $\tau$ is complete if it is defined on all of $\Sigma^*$ —
that is, it can handle every possible string. A word-level tokenizer is not
complete. It must send unseen words to a special item
$\texttt{UNK} \in V$. Many different words then land on the same item, so you
cannot tell them apart afterwards (the map is not *injective*). So losslessness
fails too.

A byte-level vocabulary that contains all 256 byte values is complete and
lossless by construction ({{cite:radford2019}}). This is not a small advantage.
It is the difference between "this input may be impossible to represent" and
"no input is".

### 5.2 The three quantities in tension

For a corpus $C$ and a tokenizer $(V,\tau)$, define:

- **Vocabulary size** $|V|$.
- **Sequence length** $T(s) = |\tau(s)|$, the number of tokens for a string $s$.
- **OOV rate** (out-of-vocabulary rate), the fraction of corpus tokens that end
  up as `UNK`.

The embedding and unembedding matrices cost $2|V|d$ parameters
({{ch:tf-embeddings}}), so you pay for $|V|$ with memory. Attention costs
$O(T^2)$, so you pay for $T$ with compute. And you pay for the OOV rate with
capability, because an `UNK` is information destroyed before the model ever sees
it.

$$
\text{cost} \;\propto\; \underbrace{2|V|d}_{\text{parameters}}
 \;+\; \underbrace{c_1 T + c_2 T^2}_{\text{compute per sequence}}
 \;+\; \underbrace{\lambda \cdot \text{OOV}}_{\text{unpriced}}
$$ (eq:tokenizer-tradeoff)

The third term has no natural units. You cannot easily say how many parameters
one lost word is worth. That is exactly why the field settled on making it
exactly zero. A complete vocabulary removes the term instead of trading against
it.

### 5.3 Fertility

This is the standard measure for comparing tokenizers:

$$
\text{fertility}(\tau, C) = \frac{\sum_{s \in C} |\tau(s)|}{\sum_{s\in C} w(s)}
$$ (eq:fertility)

where $w(s)$ is the number of words in $s$, counted by splitting on spaces.
Fertility is tokens per word. A value of 1.0 means every word is one token. A
value of 3.0 means the average word is cut into three pieces.

**Fertility is the number that turns into money.** {{cite:petrov2023}} measured
it across languages for tokenizers in real use. They found ratios up to 15
between the best-served and worst-served languages. {{cite:rust2021}} kept the
model and the data fixed and changed only the tokenizer. They traced a
measurable share of the gap between single-language and many-language models to
fertility alone. That shows fertility affects what the model can do, not only
what it costs.

### 5.4 What Unicode requires

A "character" is not clearly defined. The string `café` can be stored as:

- **NFC**: `c`,`a`,`f`,`é` — four code points, `é` = U+00E9.
- **NFD**: `c`,`a`,`f`,`e`,`◌́` — five code points, `e` followed by a combining
  acute accent U+0301.

A *code point* is one numbered entry in the Unicode table. These two versions
are different byte sequences that look exactly the same on screen. If the
training data was NFC and a user sends NFD, the tokenizer sees a string it has
never met. The model's behaviour on it is then undefined, in the everyday sense
of the word: nobody can say what it will do.

There are four normalisation forms — four standard ways of rewriting text into
one agreed shape:

{#tbl:unicode-forms caption="Unicode normalisation forms. NFC and NFD are lossless round trips of each other; NFKC and NFKD are not reversible and destroy distinctions that may matter."}

| Form | Composition | Compatibility folding | Reversible |
|---|---|---|---|
| NFC | composed | no | yes |
| NFD | decomposed | no | yes |
| NFKC | composed | yes | **no** |
| NFKD | decomposed | yes | **no** |

"Composed" means accents are joined onto their letter as one code point.
"Decomposed" means the letter and the accent are stored separately.
*Compatibility folding* goes further: it replaces special-looking characters with
plain ones. It maps `ﬁ` (the joined-letter ligature, U+FB01) to `fi`, the
full-width `Ａ` to `A`, and the superscript `²` to `2`. That last one is the
case to remember: **under NFKC, `x²` and `x2` become the same string.** A search
index sometimes wants that. A model that needs to understand maths never does.

## 6. Mathematical Foundation

### 6.1 Why vocabulary size has diminishing returns

Word frequencies roughly follow a *power law*: a few words are extremely common
and a huge number are rare. Under Zipf's law, the word of rank $r$ has
frequency proportional to $r^{-\alpha}$ with $\alpha \approx 1$. So the share of
all word occurrences covered by the top $|V|$ words is

$$
\text{coverage}(|V|) = \frac{\sum_{r=1}^{|V|} r^{-\alpha}}
                            {\sum_{r=1}^{R} r^{-\alpha}}
 \;\approx\; \frac{\ln |V|}{\ln R}
$$ (eq:zipf-coverage)

for $\alpha = 1$ and total vocabulary $R$, using
$\sum_{r=1}^{n} r^{-1} \approx \ln n + \gamma$.

**Coverage grows only with the logarithm of vocabulary size.** Each time you
double $|V|$, you gain the same fixed amount of coverage. But you also pay a
fixed *fraction* more parameters. So each extra parameter buys less and less.
In plain words: the first thousand words cover a huge share of text, and every
extra thousand covers a little less than the one before.

Here are the numbers, with $R = 10^6$ different word forms:

$$
\text{coverage}(10^4) \approx \frac{\ln 10^4}{\ln 10^6} = \frac{9.21}{13.82}
 = 0.667, \qquad
\text{coverage}(10^5) \approx \frac{11.51}{13.82} = 0.833
$$

Ten times the vocabulary buys 17 percentage points of coverage — and still
leaves 17% of tokens unknown. That is about one word in six. **This is the
number-based reason word-level tokenization was dropped instead of scaled up.**
There is no vocabulary size at which the OOV problem goes away, because the long
tail of rare words never ends. Names, numbers, typos and compound words are
constantly being created, not picked from a fixed list.

### 6.2 The sequence-length cost of small units

Let $f$ be fertility. A document of $W$ words becomes $T = fW$ tokens. The
attention cost in each layer grows with the square of length
({{ch:tf-complexity}}):

$$
\text{FLOPs}_{\text{attn}} \propto T^2 = f^2 W^2
$$ (eq:fertility-quadratic)

**Attention cost grows with the square of fertility.** Take a tokenizer with
$f = 2.0$ on some language. On the attention term, it does not cost twice as much
as one with $f=1.0$. It costs four times as much. The parameter term $2NT$ grows
only in step with $f$. So which term matters more depends on context length. But
at long context, the extra cost piles up.

Put this together with {{eq:zipf-coverage}}. If you shrink the vocabulary to
save embedding parameters, fertility goes up. Higher fertility raises attention
cost with the square. The two levers push against each other, and neither is
free.

### 6.3 A worked fertility calculation

Take the string `unbelievability` (1 word, 15 characters) under each scheme:

- Character: 15 tokens, $f = 15$.
- Word, in the vocabulary: 1 token, $f = 1$.
- Word, out of the vocabulary: 1 token (`UNK`), $f = 1$ — but with all
  information destroyed, which fertility does not measure.
- Subword: `un`,`bel`,`iev`,`abil`,`ity` — 5 tokens, $f = 5$.

**Fertility alone does not rank these.** The out-of-vocabulary case has the best
fertility and the worst behaviour. So you can only compare fertility between
*complete* tokenizers — ones that never produce `UNK`. That is one more reason
the field made completeness the standard.

## 7. Internal Mechanics

The pipeline that turns a string into input for the model has four stages. Each
stage is a place where information can be destroyed:

```mermaid {#fig:tokenizer-pipeline caption="The four stages between a user's string and the model's first matrix multiplication. Stages 1 and 2 are lossy by design; stages 3 and 4 are lossless bookkeeping. Everything downstream sees only the output of stage 4."}
graph LR
  A["raw string<br/>bytes from the wire"] --> B["1 · normalise<br/>NFC / NFKC, casing"]
  B --> C["2 · segment<br/>string → subword strings"]
  C --> D["3 · map to IDs<br/>vocabulary lookup"]
  D --> E["4 · assemble<br/>specials, truncation, padding"]
  E --> F["tensor of int64<br/>shape (B, T)"]
  style B fill:#fde,stroke:#c69
  style C fill:#fde,stroke:#c69
```

**Stage 1, normalisation**, applies a Unicode form and any decision about upper
and lower case. It cannot be undone whenever it merges things that were
different. It must be exactly the same at training time and at *inference* time
(when the model is used). If not, the model sees inputs from a distribution it
never saw in training.

**Stage 2, segmentation**, is the algorithm {{ch:nlp-subword}} covers. Notice
that it works on the *normalised* string. So if you change the normalisation, a
vocabulary you already fitted silently stops being valid.

**Stage 3, ID mapping**, is a dictionary lookup from piece to number. The only
subtle point is that the mapping is fixed when the tokenizer is fitted. Adding a
token later moves nothing. But an ID that has been handed out can never be used
again for something else. That is why vocabularies are padded to a round number
with reserved, empty slots.

**Stage 4, assembly**, adds special tokens (`[CLS]`, `[SEP]`, `<s>`, `</s>`). It
cuts the input to the context limit (*truncation*). It also pads every sequence
in a batch to the same length, with an attention mask that marks the padding so
the model ignores it ({{ch:tf-masking-kv}}).

> WARNING: Truncation at stage 4 is silent by default in most libraries. A
> document longer than the context limit is cut, and the model answers
> confidently about a document whose second half it never received. Log the
> truncation rate; it belongs on a dashboard, not in a debug print.

In plain words: if a document is too long, most tools quietly chop off the end
and say nothing. The model then answers as if it had read the whole thing.

## 8. Implementation

Below are the three basic cutting schemes, plus the measurement that compares
them. Nothing is learned here yet — that comes in {{ch:nlp-subword}}. But the
measuring code built here is what the next chapter's tokenizer is judged
against.

```python {tier=A name=baseline-tokenizers}
"""The three naive segmentations, and the fertility measurement that ranks them."""
import unicodedata

SAMPLES = {
    "english":  "The quick brown fox jumps over the lazy dog near the riverbank.",
    "german":   "Die Donaudampfschifffahrtsgesellschaft veroeffentlichte gestern "
                "ihren Geschaeftsbericht.",
    "code":     "def fit(self, X, y): return self._solve(X.T @ X, X.T @ y)",
    "numbers":  "Revenue rose from 1234567 to 2345678 between 2023 and 2024.",
}


def char_tokenize(s):
    """One token per Unicode code point. Complete, lossless, maximally fertile."""
    return list(s)


def word_tokenize(s):
    """Whitespace segmentation. Incomplete: any unseen word becomes UNK."""
    return s.split()


def byte_tokenize(s):
    """One token per UTF-8 byte. Complete and lossless with a 256-item vocabulary."""
    return [bytes([b]) for b in s.encode("utf-8")]


def fertility(tokens, text):
    """Tokens per whitespace-delimited word — equation (eq:fertility)."""
    words = max(len(text.split()), 1)
    return len(tokens) / words


print(f"{'sample':<10} {'words':>6} {'chars':>6} {'bytes':>6} "
      f"{'f_char':>7} {'f_byte':>7}")
for name, text in SAMPLES.items():
    w = len(word_tokenize(text))
    c = len(char_tokenize(text))
    b = len(byte_tokenize(text))
    print(f"{name:<10} {w:>6} {c:>6} {b:>6} "
          f"{fertility(char_tokenize(text), text):>7.2f} "
          f"{fertility(byte_tokenize(text), text):>7.2f}")

# The vocabulary each scheme needs to cover just these four samples.
print()
print(f"character vocabulary: {len(set(''.join(SAMPLES.values())))} distinct")
print(f"word vocabulary:      "
      f"{len(set(w for t in SAMPLES.values() for w in t.split()))} distinct")
print(f"byte vocabulary:      256 by construction, always")
```

The character and word rows are the two ends of {{eq:tokenizer-tradeoff}}.
Cutting by character needs a vocabulary of only a few dozen symbols, but gives a
sequence five times longer than the word count. Cutting by word needs one entry
for every different word form, and gives the shortest sequence possible.

Now the normalisation problem. This is the one that causes silent bugs instead
of obvious ones:

```python {tier=A name=unicode-normalisation}
"""Two strings that render identically and tokenize differently."""
import unicodedata

composed = "café"            # e-acute as one code point
decomposed = "café"          # 'e' + combining acute

print(f"visually equal:      {composed == decomposed}")
print(f"code points:         {len(composed)} vs {len(decomposed)}")
print(f"utf-8 bytes:         {len(composed.encode())} vs "
      f"{len(decomposed.encode())}")
print(f"equal after NFC:     "
      f"{unicodedata.normalize('NFC', composed) == unicodedata.normalize('NFC', decomposed)}")

# Compatibility folding destroys distinctions that NFC preserves.
pairs = [("x²", "x2"), ("ﬁre", "fire"), ("ＡBC", "ABC")]
print()
print(f"{'input':<10} {'NFC':<10} {'NFKC':<10} {'NFKC collides':>14}")
for a, b in pairs:
    nfc = unicodedata.normalize("NFC", a)
    nfkc = unicodedata.normalize("NFKC", a)
    print(f"{a!r:<10} {nfc!r:<10} {nfkc!r:<10} {str(nfkc == b):>14}")

assert unicodedata.normalize("NFKC", "x²") == "x2"
assert unicodedata.normalize("NFC", "x²") != "x2"
print("\nNFKC merges the superscript with the digit; NFC does not.")
```

The assertion at the end is the whole point: **choosing NFKC decides that `x²`
and `x2` are the same input.** For a search index that is usually right. For a
model expected to do algebra, it is a skill taken away before training even
started.

## 9. Practical Example

A team is extending a support-ticket classifier from English to eight
languages. The model stays the same; only the data is new. Accuracy on the new
languages is much worse. The team's first guess is that there is too little
training data.

The check that should be run first takes ten minutes: measure fertility. If
fertility is high, the model faces a *harder problem* on those languages no
matter how much data there is. There are more tokens per unit of meaning. So
there are more positions to attend over, more of the context window is used up,
and the model has to rebuild words from pieces that the English tokenizer would
have handed over whole.

```python {tier=A name=fertility-diagnostic}
"""Fertility across scripts, with the cost consequences spelled out."""

# A rough stand-in for a Latin-fitted subword vocabulary: common English
# fragments are single tokens, everything else falls back to bytes.
LATIN_MERGES = {
    "the", "ing", "ed", "er", "tion", "ly", "an", "re", "in", "on", "at",
    "es", "is", "it", "or", "en", "of", "to", "and", "for", "with", "sup",
    "port", "ticket", "account", "pay", "ment", "please", "help",
}

DOCUMENTS = {
    "english":   "please help with my payment account support ticket",
    "german":    "bitte helfen sie mir mit meinem zahlungskonto",
    "turkish":   "lutfen odeme hesabimla ilgili bana yardim edin",
    "greek":     "παρακαλώ "
                 "βοηθήστε με",
    "japanese":  "支払いアカウントを"
                 "手伝ってください",
}


def latin_fitted_tokenize(text):
    """Greedy longest-match over the merge set; bytes for anything unmatched."""
    out, i = [], 0
    while i < len(text):
        for length in range(min(8, len(text) - i), 0, -1):
            piece = text[i:i + length]
            if piece in LATIN_MERGES:
                out.append(piece)
                i += length
                break
        else:
            # No merge applies: fall back to the UTF-8 bytes of one character.
            out.extend(bytes([b]) for b in text[i].encode("utf-8"))
            i += 1
    return out


PRICE_PER_1K = 0.003   # a representative input price, in dollars
baseline = None

print(f"{'language':<10} {'words':>6} {'tokens':>7} {'fertility':>10} "
      f"{'vs english':>11} {'$/1M docs':>11}")
for lang, text in DOCUMENTS.items():
    toks = latin_fitted_tokenize(text)
    words = len(text.split())
    f = len(toks) / words
    if baseline is None:
        baseline = f
    cost = len(toks) / 1000 * PRICE_PER_1K * 1_000_000
    print(f"{lang:<10} {words:>6} {len(toks):>7} {f:>10.2f} "
          f"{f / baseline:>10.1f}x {cost:>11,.0f}")

print("\nSame request, same information, different bill — and the ratio is a "
      "property of the merge table, not of the languages.")
```

The output makes the argument better than a paragraph could. The non-Latin rows
are not slightly worse. They are several times worse. And those multipliers are
the same kind of ratio that {{cite:petrov2023}} measured on tokenizers in real
use.

Read the Japanese row carefully, because it is misleading in a useful way. Its
fertility of 51 is arithmetically correct and close to meaningless. Japanese is
written without spaces, so the bottom of the fraction in {{eq:fertility}} — the
word count — is 1 for the whole sentence. **You can only compare fertility
between languages that mark word boundaries the same way.** For the others,
compare bytes per token or characters per token instead. The standard metric
quietly breaks on a quarter of the world's text. That is the same mistake as
using `.split()`, described in {{sec:11-common-mistakes}}, just one level up.

The team's guess about data volume may still be true. But fertility is a
second, separate problem, and more data will not fix it.

## 10. Production Considerations

**Always version the tokenizer together with the model.** A model and its
tokenizer are one single product. If you serve a model with a tokenizer fitted
separately — even one that differs by a single merge — you get silently wrong
IDs. The outputs look like lower quality, not like a bug. Pin the tokenizer's
*hash* (a fingerprint of its exact contents) in the model registry
({{ch:mle-registry}}), and refuse to load a mismatch.

**Normalise in exactly the same way at training and serving time.** This is the
same *train/serve skew* problem that {{ch:mle-pipelines}} describes for features:
the data at use time is prepared differently from the data at training time. It
has the same fix. Write one piece of code, call it from both places, and never
write it a second time.

**Metrics worth logging for every request:** tokens in, tokens out, truncation
events, and the share of input that fell back to byte-level tokens. The last one
is the early warning. A rising byte-fallback rate means real traffic is drifting
away from the corpus the vocabulary was fitted on. That drift shows up as cost
before it shows up as quality.

**Allow for fertility when you quote costs across markets.** A cost model built
on English measurements underestimates non-English traffic by the fertility
ratio. This is a forecasting error, not a modelling one. You can predict it
completely in advance.

**Tokenize once and cache the result.** Tokenization is cheap compared with
running the model, but it is not free. In a search system ({{part:12}}) the same
documents are tokenized again and again. Store the token IDs next to the text.

## 11. Common Mistakes

**Beginners:**

*Using `len(text)` as an estimate of cost.* Cost is counted in tokens. The ratio
between characters and tokens varies by a factor of ten across the inputs a real
system sees. Measure; do not guess.

*Removing punctuation and lowercasing "to clean the text".* Both throw away
information that a contextual model uses. `US` and `us` are different words.
`Apple's` and `Apples` are different constructions. See
{{sec:13-alternatives}} for the two cases where this is still right.

*Assuming that splitting on spaces works for every language.* Japanese, Chinese
and Thai are written without spaces between words. A pipeline that starts with
`.split()` does not just have a bug on those languages. It has no sensible
behaviour at all.

**Experienced practitioners:**

*Changing the normalisation form while reworking the data pipeline.* This
silently breaks a fitted vocabulary. No error appears. Tokenization just becomes
slightly wrong, and weeks later you see a small quality drop that nobody can
explain.

*Adding special tokens after fitting without reserving their IDs.* Every ID after
the insertion point shifts by one. The rows of the embedding matrix no longer
match the tokens they were trained for.

*Measuring quality across languages without controlling for fertility.* This is
{{cite:rust2021}}'s finding. Part of what looks like a modelling gap is really a
tokenization gap, and the two need different fixes. If you compare models
without holding fertility fixed, you measure both at once.

*Trusting a token counter from a different model family.* Tokenizers are not
interchangeable, and their counts differ by tens of percent. A budget worked out
with one and spent on another will be wrong.

## 12. Failure Modes

**Number splitting.** A tokenizer fitted by frequency gives single tokens to
common number strings and splits rare ones in arbitrary ways. `2024` may be one
token while `2027` is `20`+`27`. `9.11` may split as `9`+`.`+`11` while `9.9` is
`9`+`.`+`9`. Doing arithmetic and comparisons on digits that are split
inconsistently is genuinely harder than on digits split the same way each time.
*Symptom:* arithmetic errors that depend on the particular numbers, not on the
operation. *Detection:* tokenize the failing inputs and look at the pieces before
you draw any conclusion about reasoning.

**Whitespace attached to words.** Most modern tokenizers store a leading space as
part of the token. So `" the"` and `"the"` have different IDs. Now suppose a
prompt ends with a trailing space. The natural next token — the one that carries
its own leading space — is now wrong, because the space is already used up.
*Symptom:* clearly worse completions from a prompt that differs only by a
trailing space. *Detection:* strip trailing whitespace and run again.

**Byte fallback explosion.** Text unlike the fitting corpus — an unusual script,
lots of emoji, base64-encoded data — falls back to byte tokens, and one emoji
becomes four. *Symptom:* an input that looks short goes over the context limit.
*Detection:* the byte-fallback rate metric from
{{sec:10-production-considerations}}.

**Code indentation.** In Python, meaning lives in the leading whitespace. A
tokenizer that normalises whitespace, or that splits four spaces differently
from eight, damages the structure the model must reproduce. *Symptom:* generated
code with slightly wrong indentation.

**Normalisation mismatch between client and server.** Different platforms
normalise differently. macOS file systems use NFD; most web input arrives as
NFC. So the same string, looking the same to the user, arrives as different bytes
from different clients. *Symptom:* cache misses and quality differences that
follow the user's platform instead of the content.

**Silent truncation.** Covered in {{sec:7-internal-mechanics}}, and repeated here
because it has the worst effects. The model answers about a document whose end it
never saw, with no sign that anything was dropped.

## 13. Alternatives

{#tbl:segmentation-alternatives caption="Segmentation granularities and what each trades away. Only the last row is used for new models; the others are here because they are still correct for specific jobs, and because subword tokenization is only comprehensible as the resolution of their tradeoffs."}

| Scheme | Vocabulary | Fertility | Complete | Trades away |
|---|---|---|---|---|
| Character | ~100 | ~5 | yes | sequence length, early-layer capacity |
| Byte | 256 | ~5-20 | yes | sequence length, worst for non-Latin scripts |
| Word | unbounded | 1.0 | **no** | completeness — the OOV problem is unfixable |
| Word + stemming | smaller | 1.0 | no | inflection, tense, number — irreversibly |
| Morphological | ~50k | ~1.5 | no | needs a hand-built analyser per language |
| Subword | 30k-256k | 1.2-2.5 | yes (byte-level) | nothing structural; the merges are arbitrary |

*Stemming* means chopping words down to a rough root, so "running" becomes "run".
A *morphological* tokenizer splits words into their real meaningful parts, using
a hand-built set of rules for each language.

**Where the classic pipeline is still right.** There are two cases, and only two:

1. **Sparse lexical retrieval** — search that matches exact words. BM25 and
   similar methods ({{ch:emb-hybrid}}) match on exact terms. So stemming really
   does help them find more — `running` should match `run`. The information that
   stemming destroys is information BM25 could not use anyway.
2. **Count-based features that people need to read.** Sometimes the result you
   deliver is a coefficient a human will read ({{ch:ds-feature-eng}}). Then a
   stemmed bag of words, with stopwords (very common words like "the" and "of")
   removed, gives features that mean something to a person. The model is worse
   and the explanation is better. Sometimes that is the right trade.

Everywhere else, the classic pipeline survives in tutorials only because it
existed in 2012. All it does is remove information from the model's input.

## 14. Evaluation

Keep two questions separate, as {{ch:ml-metrics}} insists.

**Is the tokenizer built correctly?** Check three properties. You can test all of
them without a model:

1. **Round trip:** `decode(encode(s)) == s` for a test set that includes emoji,
   combining characters, and mixed scripts. Any failure here is a bug, not a
   tradeoff.
2. **Determinism:** the same string gives the same IDs in every process and
   every library version.
3. **Vocabulary coverage:** no input in a held-out sample produces `UNK`.

**Does the tokenizer suit this traffic?** Take four measurements:

1. **Fertility** ({{eq:fertility}}) for each language and each content type,
   measured on real traffic, not on a benchmark corpus.
2. **Byte-fallback rate** — the share of tokens that are raw bytes.
3. **Compression ratio** — bytes of input per token. Higher is cheaper, and this
   is the number that converts straight into cost.
4. **Performance on the final task, with the tokenizer as the only thing you
   change.** This is {{cite:rust2021}}'s design. It is the only measurement that
   answers the question that actually matters.

The first three are cheap. They only partly predict the fourth. Run them all the
time; run the fourth when you are choosing a tokenizer.

## 15. Advanced Concepts

**Tokenizer-free models.** {{maturity:EXPERIMENTAL}} Some architectures take in
raw bytes and learn their own way of grouping them. This removes the
hand-designed part completely. The cost is sequence length, which people tackle
with early layers that group or shrink the sequence step by step. The idea comes
back every so often, and it has not replaced subword tokenization in any
real-world system.

**Vocabulary adaptation and tokenizer transplants.** {{maturity:EMERGING}} Take a
pretrained model and replace its tokenizer with one fitted to a target language.
Start the new embedding rows from the old ones. This attacks
{{cite:rust2021}}'s finding head-on. It also attacks {{cite:conneau2020xlmr}}'s
*capacity dilution* — the way one model's capacity gets spread thin across many
languages. It is one of the few changes that improve a fixed model on
non-English text without retraining it.

**Learned segmentation as part of the model.** {{maturity:RESEARCH FRONTIER}}
The idea is to make $\tau$ *differentiable* — smooth enough for gradients to pass
through — so the cutting is trained together with the model. The obstacle is
that cutting is a yes-or-no, discrete choice. The tricks that make it smooth are
expensive.

**Sharing one vocabulary across many languages.** {{maturity:ESTABLISHED}} When
you fit one vocabulary over many languages, the mix of languages you sample from
decides who gets whole words and who gets bytes. {{cite:conneau2020xlmr}}
documents the tradeoff that results when model capacity is fixed: sharing helps
languages with little data and hurts languages with lots of data. That split is
a policy decision made by an engineer, and it is worth seeing it as one.

## 16. Connection to Previous Chapters

**Looking back.** {{ch:tf-embeddings}} showed that the embedding matrix costs
$|V|d$ parameters and is often shared with the unembedding. That is why the
first term of {{eq:tokenizer-tradeoff}} is $2|V|d$, and why vocabulary size is a
decision about the model's architecture. {{ch:tf-complexity}} gave the $O(T^2)$
growth that makes fertility expensive, not just untidy. {{ch:ds-cleaning}}
argued that choices made in preparing data are modelling choices. This chapter is
the strongest example of that claim in the book, because this choice is frozen
for the model's whole life. {{ch:mle-pipelines}} gave train/serve skew, which
comes back here as normalisation mismatch.

**Looking ahead.** {{ch:nlp-subword}} resolves {{eq:tokenizer-tradeoff}} and gives
the three algorithms actually used. {{ch:llm-anatomy}} picks up the pipeline at
stage 4 and follows the IDs all the way to logits (the model's raw output
scores). {{ch:rag-chunking}} makes the same cut-the-text decision at the scale of
whole documents, and again there is no correct answer. {{part:15}} returns to
vocabulary size as a memory cost when models are *quantised* (stored with fewer
bits) to run on local machines.

## 17. Exercises

**Beginner**

1. Work out by hand the fertility of a character tokenizer on `"machine
   learning"`. Explain why the number is bigger than the character count divided
   by the word count only if you count the space.
2. Give a string for which NFC and NFKC differ, and one for which they agree.
3. Explain in two sentences why a 500,000-word vocabulary still has an OOV
   problem.

**Intermediate**

4. Use {{eq:zipf-coverage}} to find the vocabulary size needed for 95% coverage
   with $R = 10^6$. Comment on whether that answer is practical.
5. A tokenizer has fertility 1.3 on English and 3.9 on Finnish. By what factor
   does the attention part of the cost differ? By what factor does the parameter
   part differ? Explain why the two answers are different.
6. Find two inputs to a tokenizer of your choice that look identical on screen
   but give different ID sequences.

**Advanced**

7. Show that no complete tokenizer can have fertility below 1.0 on a corpus that
   has more different word forms than $|V|$. State the bound exactly.
8. Argue for or against this claim: compatibility normalisation (NFKC) should
   never be used for a generative model. Back up your position with a specific
   failure.

**Implementation**

9. Extend `baseline-tokenizers` with a fourth scheme. It keeps the 1,000 most
   common words whole and falls back to bytes for everything else. Measure
   fertility and byte-fallback rate on the sample corpus. Plot fertility against
   vocabulary size for 100, 1,000 and 10,000 kept words.
10. Write a round-trip test. It should generate random strings that include
    combining characters, emoji with modifiers, and mixed scripts. It should
    check `decode(encode(s)) == s` for a byte tokenizer. Then break it on purpose
    by adding NFKC normalisation, and record which inputs fail.
11. Build the truncation monitor from {{sec:10-production-considerations}}.
    Given a stream of documents and a context limit, report the truncation rate
    and the spread of lengths of the cut-off endings.

**Reasoning**

12. A colleague suggests lowercasing all input to halve the effective
    vocabulary. Give the strongest argument for the idea. Then give the argument
    that defeats it. Say what measurement would settle the question.
13. Explain why fertility is a fair comparison between two complete tokenizers,
    but an unfair one between a complete and an incomplete tokenizer.

## 18. Interview Questions

**Beginner**

1. What is a token, and why do models not just use words?
2. What is the out-of-vocabulary problem, and what does `UNK` cost you?
3. Why is `len(text)` a poor stand-in for API cost?

**Intermediate**

4. Walk through what happens to a string between arriving at the API and the
   first matrix multiplication.
5. Why is Unicode normalisation a matter of correctness? Give a concrete failure.
6. A model does arithmetic badly. How would you find out whether the tokenizer is
   to blame?

**Senior**

7. You are launching in eight new languages. What tokenization work happens
   before launch, and what do you measure afterwards?
8. Your bill for running the model rose 30% while the number of requests stayed
   flat. Tokenization is a possible cause. How do you confirm it or rule it out?
9. Argue both sides of replacing a pretrained model's tokenizer with one built for
   a specific language.

**Systems**

10. Design the tokenization layer for a shared API that serves several model
    families to many customers. Cover versioning, caching, and the metrics you
    expose.
11. How do you guarantee that tokenization at training and at serving can never
    drift apart? Not "be careful" — a mechanism.

## 19. Research Questions

**Is there a better goal for cutting text than compression?** BPE's rule is
frequency and unigram's is likelihood ({{ch:nlp-subword}}). Neither one optimises
anything the model downstream cares about. What would a goal look like that
aimed at the downstream loss? Why has nobody made one work at scale? Start from
{{cite:kudo2018sentencepiece}} and ask what it does *not* optimise.

**How much skill is lost to tokenization?** {{cite:rust2021}} isolated the
tokenizer and found a measurable effect on one dimension. Design the same kind of
experiment for arithmetic: keep the model fixed, change only how digits are
split, and measure. Predict the result first.

**Can the fairness gap be closed without retraining?** {{cite:petrov2023}}
documents the unfairness; adapting the vocabulary is the obvious lever. What share
of the gap does it close, and what does it cost in English performance?

**Why has byte-level modelling not won?** The completeness argument is
overwhelming. Sequence length is the only argument against it. Attention is
getting cheaper ({{ch:tf-efficient}}). Does that argument still hold at today's
context lengths? This is an experiment you can run, not a question you answer by
reading papers.

## 20. Chapter Summary

Tokenization is the map from strings to integers. It is the last hand-designed
part of an otherwise learned pipeline. It is fitted once and then frozen for the
model's whole life. So every one of its properties is inherited by everything
after it, not chosen by anyone downstream.

The problem has no correct answer, because three quantities pull against each
other. Vocabulary size costs embedding parameters. Sequence length costs
attention, which grows with the square of length. And the out-of-vocabulary rate
costs capability directly. Word-level cutting gets the second right and fails the
third. {{eq:zipf-coverage}} shows you cannot fix that by scaling up, because
coverage grows only with the logarithm of vocabulary size. Character and byte
cutting fix completeness and pay in sequence length.
{{eq:fertility-quadratic}} shows that this is a squared penalty on the attention
term.

**Fertility — tokens per word — is the number that makes the tradeoff
concrete.** It turns directly into money, waiting time, and usable context.
{{cite:petrov2023}} measured ratios up to fifteen across languages for the same
content. {{cite:rust2021}} showed the effect is not only about money: keeping the
model fixed and changing only the tokenizer changes accuracy on the final task.

Unicode normalisation is needed for correctness; it is not a style choice. NFC and
NFD are different byte sequences for text that looks the same. NFKC also turns
`x²` into `x2`, and that cannot be undone. The pipeline's four stages —
normalise, cut, map to IDs, assemble — must be identical, byte for byte, at
training and serving time. When they are not, the failure is silent.

The classic preparation steps — lowercasing, stopword removal and stemming —
survive in exactly two places. One is search by exact words, where the
information they destroy could not have been used anyway. The other is
count-based features that people read, where a worse model buys a clearer
explanation. Everywhere else they only take information away.

## 21. Further Reading

{{cite:petrov2023}} is the paper to read first, and it is short. Its contribution
is a measurement, not a method. That measurement changes how you see
tokenization: from a small implementation detail into a question about who is
served well, with a price attached. Read the tables rather than the discussion.

{{cite:rust2021}} is the controlled experiment: same model, same data, different
tokenizer. It is the paper to cite when someone claims the tokenizer does not
matter much. Its method — isolate one part and hold everything else fixed — is
worth more than its specific result.

{{cite:sennrich2016}} and {{cite:kudo2018sentencepiece}} are the subject of
{{ch:nlp-subword}}, and they are better read after it. But §2 of the
SentencePiece paper is the clearest short explanation of why splitting on spaces
first is a bug, not a simplification.

The Unicode Standard Annex #15 on normalisation forms is the original source for
{{tbl:unicode-forms}}. It is a specification, not a paper. The useful part is the
table of compatibility mappings. Reading it once cures you of the belief that
"normalise the text" is one single, well-defined operation.

**Where to go next:** {{ch:nlp-subword}} resolves the tradeoff this chapter set
up, with the three algorithms that every real-world tokenizer uses.
