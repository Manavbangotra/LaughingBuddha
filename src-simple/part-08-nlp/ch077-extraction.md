---
id: nlp-extraction
number: 77
part: VIII
tier: full
status: draft
requires: [nlp-bert, nlp-contextual, ml-metrics, ml-logistic, dl-losses,
           ds-leakage, mle-splits]
provides: [sequence-labelling, named-entity-recognition, bio-tagging,
           entity-level-f1, span-extraction, conditional-random-field,
           structured-prediction, relation-extraction, annotation-agreement,
           text-classification-head, constrained-decoding-nlp]
citations: [tjongkimsang2003, lample2016, devlin2019bert, rajpurkar2016,
            liu2019roberta, sanh2019, wang2019glue, howard2018]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Set up three different kinds of output on top of the same encoder:
   *classification* (one label per text), *sequence labelling* (one label per
   token) and *span extraction* (a start and an end position).
2. Encode and decode BIO tags correctly. This includes the illegal tag sequences
   that a classifier working one token at a time can produce.
3. Explain why entity-level F1 and token-level F1 differ, compute both, and say
   which one to report.
4. Derive the training objective of the *linear-chain CRF*. Explain what you gain
   by predicting the whole sequence together (*structured prediction*) instead of
   deciding each token on its own.
5. Design a labelling process where you can measure how much the labellers agree.
   Explain why that agreement limits the accuracy any model can reach.
6. Compare encoders and LLMs for extraction on cost, speed, how easily you can
   change what you extract, and how each one fails. Then choose between them using
   evidence.
7. Spot the particular kinds of *leakage* — test information sneaking into
   training — that make extraction results look better than they are.

## 2. Why This Matters

**This is the chapter where the encoder does a real job.** Everything since
{{ch:nlp-preprocessing}} has been about representation: turning text into
vectors. This is the first task with an output somebody actually wants. Which
names appear in this text? Which contract clauses matter? Which support tickets
are urgent?

**The lesson about evaluation here is the one you can use most widely in this
part of the book.** {{cite:tjongkimsang2003}} decided that *named-entity
recognition* (NER) — finding names of people, places, organisations and so on —
would be scored on whole *spans* (complete stretches of text), not single tokens.
That one decision means this: a system that gets three tokens of a four-token
name right scores **zero** for that name. Choosing what you count as one unit of
success is itself a modelling decision. This is the book's cleanest example of
that.

**The task did not go away; it moved.** Most new extraction systems now ask an
LLM (a large language model) to produce structured output, instead of
fine-tuning an encoder ({{ch:llm-structured-output}}). That is a real shift, but
not a complete one. At high volume the encoder is two orders of magnitude cheaper
— about a hundred times. And cost decides more real-world system designs than
ability does. This chapter shows both sides, with the arithmetic.

**And structured prediction reaches far beyond NER.** The key insight is this.
When the possible labels have hard rules about how they fit together, deciding
them all together beats deciding each one alone. The same insight drives
*constrained decoding* for JSON output in {{ch:llm-structured-output}}, where the
model is only allowed to produce valid JSON. Meeting the idea first on a small
problem you can fully inspect makes it easy to recognise later.

## 3. Prerequisites

{{ch:nlp-bert}} covers the encoder you will fine-tune and the `[CLS]` habit.
{{ch:nlp-contextual}} covers feature-based transfer versus fine-tuning.
{{ch:ml-metrics}} covers precision, recall, F1 and the difference between
*micro* and *macro* averages. This chapter relies on it heavily.
{{ch:ml-logistic}} covers the classifier used for each token. {{ch:dl-losses}}
covers cross-entropy. {{ch:ds-leakage}} covers the leakage patterns in
{{sec:12-failure-modes}}. {{ch:mle-splits}} explains why splitting the data by
entity is not the same as splitting it at random.

## 4. Intuitive Explanation

Three tasks, one encoder, three different shapes of output.

**Classification** gives one label for the whole text. Is this ticket urgent? Is
this review positive? The encoder gives you one vector per token, but you need
one vector for the text. So you *pool* them — combine them into one, for example
by averaging — and then apply a linear layer.

**Sequence labelling** gives one label per token. Which words are a person's
name? This is where the interesting structure lives, because the labels are not
independent. "The second token of a person's name" cannot appear unless the
token before it was part of a person's name.

**Span extraction** gives a start position and an end position. Where in this
passage is the answer to this question? {{cite:rajpurkar2016}} made this the
standard format for question answering. Its strength is that the answer can be
*checked* against the source text, because it is a piece of that text. That
"grounding" property is what RAG (retrieval-augmented generation) later inherits.

**The BIO encoding is how sequence labelling represents spans.** Each token gets
one of three kinds of tag: `B-TYPE` (the beginning of an entity), `I-TYPE`
(inside one), or `O` (outside any entity). "Jane Smith visited Paris" becomes
`B-PER I-PER O B-LOC`. Here PER means person and LOC means location. The `B`/`I`
difference exists for one reason. Without it, two entities of the same type that
sit side by side would merge into one.

> NOTE: BIO is a way of squeezing a *span* problem into a *per-token* problem.
> Then ordinary classification tools can be used. Everything awkward about BIO —
> illegal sequences, the gap between entity and token scores — comes from that
> squeeze. It is a choice of representation, not a fact about language.

**And the squeeze leaks.** A classifier that labels each token on its own can
output `O I-PER O`. That means "not an entity, continuation of a person, not an
entity" — a continuation of nothing. Nothing in the model forbids it, because each
token was classified separately. It is like a form where each box is filled in by
a different person who cannot see the other boxes. There are two fixes. You can
repair the output afterwards. Or you can make the model decode the whole sequence
together, so illegal sequences are impossible. The second fix is the CRF, and it
is better.

**The mental model:** extraction is classification with a rule about shape. Almost
every practical difficulty comes from the rule, not from the classification.
Where this picture breaks down: some extraction problems have rules BIO cannot
express at all. Examples are *nested* entities (one inside another),
*discontinuous* mentions (split into separate pieces), and overlapping relations.
Those need a different output structure, not a better tagger.

## 5. Formal Explanation

### 5.1 Three output structures

Let $f_\theta(\vec{x}) \in \R^{T\times d}$ be the encoder's output for a
sequence of $T$ tokens: one vector of length d for each token.

**Classification**: pool to a single vector, then map it to $C$ classes.

$$
\hat{y} = \softmax\big(\mat{W}\,\text{pool}(f_\theta(\vec{x})) + \vec{b}\big),
\qquad \mat{W} \in \R^{C\times d}
$$ (eq:classification-head)

**Sequence labelling**: map every position to $|\mathcal{T}|$ tags (the number
of possible tags).

$$
\hat{y}_i = \softmax\big(\mat{W}f_\theta(\vec{x})_i + \vec{b}\big),
\qquad \mat{W}\in\R^{|\mathcal{T}|\times d}
$$ (eq:tagging-head)

**Span extraction**: two maps that each give one number per position. A softmax
over positions turns those numbers into probabilities.

$$
P_{\text{start}}(i) = \frac{\exp(\vec{w}_s\T f_\theta(\vec{x})_i)}
                           {\sum_j \exp(\vec{w}_s\T f_\theta(\vec{x})_j)},
\qquad \text{likewise } P_{\text{end}}
$$ (eq:span-head)

In plain words: one head scores how likely each position is to be the start; the
other scores how likely each is to be the end.

The predicted span is $\argmax_{i\le j} P_{\text{start}}(i)P_{\text{end}}(j)$:
the start-end pair with the highest combined probability. The rule $i \le j$
(the start cannot come after the end) is enforced when decoding. The model does
not have to learn it.

**Notice how little changes.** The encoder is identical. Only the head and the
loss change. That is what "pretrain once, fine-tune for each task" means in
practice.

### 5.2 BIO tagging

For a set of entity types $\mathcal{E}$, the tag set is:

$$
\mathcal{T} = \{\texttt{O}\} \cup \{\texttt{B-}e,\ \texttt{I-}e
 \ :\ e \in \mathcal{E}\},
\qquad |\mathcal{T}| = 2|\mathcal{E}| + 1
$$ (eq:bio-tagset)

In plain words: one `O` tag, plus a `B-` and an `I-` tag for each entity type.

A tag sequence is **well-formed** if every `I-`$e$ comes right after `B-`$e$ or
`I-`$e$. The well-formed sequences are only some of all possible sequences,
$\mathcal{T}^T$. And the fraction that are well-formed shrinks as the sequence
gets longer:

$$
\frac{|\text{well-formed}|}{|\mathcal{T}|^T} \to 0
 \quad\text{as } T\to\infty
$$ (eq:wellformed-fraction)

**A classifier that labels each token alone searches the whole space, and the
rule is not part of what it can represent.** (The set of things a model can
represent is its *hypothesis class*.) So it will produce badly formed output some
of the time. How often depends on the decoding method, not on how well the model
learned.

### 5.3 Entity-level evaluation

{{cite:tjongkimsang2003}} makes the **span** the unit of evaluation. Let
$\hat{S}$ be the predicted entities and $S$ the *gold* ones (the correct answers
from human labels). Each entity is a triple: (start, end, type). An entity counts
as correct only if all three match exactly:

$$
\text{P} = \frac{|\hat{S}\cap S|}{|\hat{S}|},\quad
\text{R} = \frac{|\hat{S}\cap S|}{|S|},\quad
\text{F}_1 = \frac{2\text{PR}}{\text{P}+\text{R}}
$$ (eq:entity-f1)

In plain words: *precision* (P) is the share of your predicted entities that are
right. *Recall* (R) is the share of the true entities you found. *F1* combines
the two into one score.

Compare this with *token-level* F1, which is computed over the tag predicted for
each token.

> IMPORTANT: These are different numbers, and token-level F1 is almost always
> higher. Two reasons add up. First, `O` makes up most tokens, so a model that
> predicts `O` everywhere already scores well on tokens. Second, token level gives
> partial credit, and entity level does not. **Report entity-level F1 for any span
> task.** A paper or dashboard that reports token-level F1 for NER is reporting
> an easier task under the same name.

### 5.4 The linear-chain CRF

Classifying each token on its own assumes:

$$
P(\vec{y}\given\vec{x}) = \prod_{i=1}^{T} P(y_i \given \vec{x})
$$ (eq:independent-tagging)

In plain words: the probability of the whole tag sequence is just the product of
each token's probability, with no link between neighbours.

This gives some probability to badly formed sequences. A **conditional random
field**, or CRF ({{cite:lample2016}}), instead scores the whole sequence. It adds
a learned *transition* term that scores each pair of neighbouring tags:

$$
s(\vec{x},\vec{y}) = \sum_{i=1}^{T} \underbrace{E_{i,y_i}}_{\text{emission}}
 + \sum_{i=1}^{T+1} \underbrace{A_{y_{i-1},y_i}}_{\text{transition}}
$$ (eq:crf-score)

Here $\mat{E}\in\R^{T\times|\mathcal{T}|}$ are the *emission* scores from
{{eq:tagging-head}}: how well each tag fits each token. And
$\mat{A}\in\R^{(|\mathcal{T}|+2)\times(|\mathcal{T}|+2)}$ is a learned transition
matrix: how well each tag fits after each other tag. It includes extra start and
stop states. The probability of a tag sequence is:

$$
P(\vec{y}\given\vec{x}) = \frac{\exp\,s(\vec{x},\vec{y})}
 {\sum_{\vec{y}'\in\mathcal{T}^T}\exp\,s(\vec{x},\vec{y}')}
$$ (eq:crf-distribution)

**The bottom of the fraction adds up over $|\mathcal{T}|^T$ sequences** — a huge
number. Yet it can be computed exactly in $O(T|\mathcal{T}|^2)$ steps by the
*forward algorithm*. The derivation is in {{sec:6-mathematical-foundation}}. To
find the best tag sequence you use *Viterbi*, the same *dynamic program* (a method
that reuses partial results) as {{eq:viterbi-recurrence}} in {{ch:nlp-subword}}.
And setting $A_{\texttt{O},\texttt{I-}e} = -\infty$ makes illegal transitions
**impossible**, not just unlikely. In plain words: a score of minus infinity means
"never", so the decoder can never choose `I-` straight after `O`.

### 5.5 Relation extraction

Entities on their own are rarely what you need to deliver. You usually want how
they are related: who signed with whom, who works where. Given entities
$e_1,\dots,e_n$, a *relation classifier* predicts a label for each ordered pair:

$$
P(r \given e_i, e_j, \vec{x})
 = \softmax\big(\mat{W}[\vec{h}_{e_i};\vec{h}_{e_j};\vec{h}_{\text{ctx}}]\big)
$$ (eq:relation-extraction)

In plain words: glue together the vectors for the two entities and their
context, and classify the relation between them.

That is $O(n^2)$ classifications per document — one for every pair. And errors
pile up: if you miss an entity, you also lose every relation it is part of.
**Errors piling up through the pipeline are the biggest practical problem in
extraction systems.** That is why *joint* models, which do both steps at once,
exist.

## 6. Mathematical Foundation

### 6.1 The forward algorithm

The CRF's *partition function* is the bottom of the fraction in
{{eq:crf-distribution}}:
$Z = \sum_{\vec{y}}\exp s(\vec{x},\vec{y})$. At first sight it seems to need a
sum over $|\mathcal{T}|^T$ sequences. Instead, define:

$$
\alpha_i(t) = \sum_{\substack{\vec{y}_{1:i}\\ y_i = t}}
 \exp\Big(\sum_{k\le i} E_{k,y_k} + \sum_{k\le i} A_{y_{k-1},y_k}\Big)
$$ (eq:forward-alpha)

This is the total weight of all partial tag sequences (*prefixes*) that end in
tag $t$ at position i. The score only links neighbouring pairs of tags. So
$\alpha$ obeys a simple step-by-step rule:

$$
\alpha_i(t) = \exp(E_{i,t})\sum_{t'\in\mathcal{T}}
 \alpha_{i-1}(t')\exp\big(A_{t',t}\big)
$$ (eq:forward-recurrence)

with $\alpha_1(t) = \exp(E_{1,t} + A_{\text{start},t})$ and
$Z = \sum_t \alpha_T(t)\exp(A_{t,\text{stop}})$.

$\square$

In plain words: to get the total for "tag t at this position", take the total for
every tag at the previous position, weight each by how well it leads into t, and
add them up. You never list whole sequences.

**Each of the $T$ steps costs $|\mathcal{T}|^2$.** So the exact partition
function, over a set of sequences that grows exponentially, costs only
$O(T|\mathcal{T}|^2)$. For $|\mathcal{T}|=9$ and $T=128$ that is about 10,000
operations. That is tiny next to one pass through the encoder. It is like
planning the cheapest train route by keeping only the best way to reach each
station, instead of listing every possible journey.

In practice you compute the recurrence in log space, using
$\logsumexp$, so the numbers do not *underflow* (become too small for the
computer to store). This is the same trick for numerical stability as the
log-sum-exp trick in {{ch:dl-losses}}.

### 6.2 Why entity-level and token-level F1 diverge

Take $n$ gold entities, each $L$ tokens long, in a document of $T$ tokens.
Suppose the model's tags are all correct, except that it drops the last token of
every entity.

**Token level.** There are $nL$ entity tokens. Of these, $n(L-1)$ are tagged
correctly, and $n$ are wrongly tagged `O`:

$$
\text{recall}_{\text{token}} = \frac{n(L-1)}{nL} = 1 - \frac{1}{L}
$$ (eq:token-recall)

**Entity level.** Every predicted span has the wrong end position. So no span
matches exactly:

$$
\text{recall}_{\text{entity}} = 0
$$ (eq:entity-recall)

$\square$

With $L = 4$: **token-level recall of 0.75 and entity-level recall of 0.00.**
These come from the very same predictions. In plain words: one score says the
model found three-quarters of what it should; the other says it found nothing.
This is not a made-up extreme case. Errors at the edges of entities are the most
common NER failure. They happen especially around titles, initials and
punctuation at the end of a name.

The gap can go the other way too, though less sharply. A model can score poorly
on tokens by mislabelling a few tokens of a long entity, while still getting some
spans exactly right.

### 6.3 A worked evaluation

Gold: `[Jane Smith]_PER visited [Paris]_LOC in [March 2024]_DATE`.

Tokens: `Jane Smith visited Paris in March 2024` → gold tags
`B-PER I-PER O B-LOC O B-DATE I-DATE`.

Prediction: `B-PER O O B-LOC O B-DATE I-DATE`.

**Token level.** 6 of 7 tags are correct → accuracy 0.857. Of the six gold
tokens that are not `O`, 5 are right: token recall $5/6 = 0.833$.

**Entity level.** Predicted spans: `[Jane]_PER`, `[Paris]_LOC`,
`[March 2024]_DATE`. Gold spans: `[Jane Smith]_PER`, `[Paris]_LOC`,
`[March 2024]_DATE`. Exact matches: 2 of 3.

$$
\text{P} = 2/3 = 0.667,\quad \text{R} = 2/3 = 0.667,\quad \text{F}_1 = 0.667
$$

**0.857 against 0.667, from a single dropped token.** Both are computed
correctly. But only one describes what happens to whoever uses the entities next.
A system that reads `Jane` where the person is `Jane Smith` has the wrong
person.

## 7. Internal Mechanics

```mermaid {#fig:extraction-heads caption="One encoder, three heads. The pretrained encoder is identical in all three cases; the task is entirely determined by the head, the loss, and — for sequence labelling — the decoder. The CRF is the only component that reasons about the output sequence as a whole."}
graph TD
  A["tokens"] --> B["pretrained encoder<br/>T x d contextual vectors"]
  B --> C["pool → linear → C classes<br/><i>classification</i>"]
  B --> D["linear at every position<br/>→ |T| tags"]
  B --> E["two linear scorers<br/>→ start, end distributions<br/><i>span extraction</i>"]
  D --> F["argmax per token<br/>illegal transitions possible"]
  D --> G["CRF: emissions + transitions<br/>Viterbi over well-formed only"]
  F --> H["BIO decode<br/>+ repair"]
  G --> I["BIO decode<br/>no repair needed"]
  style F fill:#fdd,stroke:#c66
  style G fill:#dfe,stroke:#5a5
```

**Subword alignment is the detail that bites.** Labels are written on whole
words, but the encoder reads *subwords* — pieces of words ({{ch:nlp-subword}}).
`Smith` may become `Sm`,`##ith`, so a one-word label must cover two positions. The
usual convention is this. Label the first subword of each word, and mark the rest
as "ignore" in the loss. Then, when decoding, take the prediction from the first
subword. Getting this off by one position is the most common bug in NER
pipelines. And it shows up as "the model is bad", not as an error message.

**The transition matrix is small and easy to read.** For 4 entity types,
$\mat{A}$ is $11\times 11$, including start and stop. After training you can read
its entries directly. The `O`→`I-PER` cell should be strongly negative. If it is
not, the training data contains badly formed labels.

**Where the compute goes.** The encoder takes almost all of it. For BERT-base at
$T = 128$, the encoder is ~110M parameters of matrix multiplication. The CRF's
forward algorithm is $128 \times 81 \approx 10^4$ operations. **The CRF is
free.** So the usual argument against it — that it adds complexity — is the only
real one.

## 8. Implementation

First, BIO encoding and decoding, with the illegal transitions made visible:

```python {tier=A name=bio-encode-decode}
"""BIO tagging: encode spans to tags, decode tags to spans, repair what leaks."""

TOKENS = ["Jane", "Smith", "visited", "Paris", "in", "March", "2024",
          "with", "Mary", "Jones", "and", "Ann", "Lee"]
# Adjacent same-type entities are the reason B- exists at all.
GOLD_SPANS = [(0, 2, "PER"), (3, 4, "LOC"), (5, 7, "DATE"),
              (8, 10, "PER"), (11, 13, "PER")]


def spans_to_bio(spans, n):
    tags = ["O"] * n
    for start, end, typ in spans:
        tags[start] = f"B-{typ}"
        for i in range(start + 1, end):
            tags[i] = f"I-{typ}"
    return tags


def bio_to_spans(tags):
    """Decode. Any I- without a matching open entity is dropped as ill-formed."""
    spans, start, typ = [], None, None
    for i, tag in enumerate(tags + ["O"]):
        if tag.startswith("B-") or tag == "O" or \
                (tag.startswith("I-") and tag[2:] != typ):
            if typ is not None:
                spans.append((start, i, typ))
                start, typ = None, None
        if tag.startswith("B-"):
            start, typ = i, tag[2:]
        elif tag.startswith("I-") and typ is None:
            pass                      # ill-formed: I- with nothing open
    return spans


gold_tags = spans_to_bio(GOLD_SPANS, len(TOKENS))
print(f"{'token':<10} {'gold tag':<10}")
for tok, tag in zip(TOKENS, gold_tags):
    print(f"{tok:<10} {tag:<10}")

assert bio_to_spans(gold_tags) == GOLD_SPANS
print("\nround trip: spans -> BIO -> spans is exact")

# Two adjacent PER entities: without B-, 'Mary Jones and Ann Lee' would decode
# as one entity. Check that they stay separate.
decoded = bio_to_spans(gold_tags)
print(f"entities decoded: {len(decoded)} (gold {len(GOLD_SPANS)})")

# What an independent per-token classifier can emit.
ILLEGAL = ["O", "I-PER", "O", "B-LOC", "I-DATE", "B-DATE", "I-DATE",
           "O", "B-PER", "I-LOC", "O", "I-PER", "I-PER"]


def find_illegal(tags):
    bad = []
    prev = "O"
    for i, tag in enumerate(tags):
        if tag.startswith("I-"):
            typ = tag[2:]
            if not (prev == f"B-{typ}" or prev == f"I-{typ}"):
                bad.append((i, prev, tag))
        prev = tag
    return bad


print(f"\nill-formed sequence: {' '.join(ILLEGAL)}")
for i, prev, tag in find_illegal(ILLEGAL):
    print(f"  position {i}: '{tag}' after '{prev}' — continuation of nothing")
print(f"decoded anyway (repair drops them): {bio_to_spans(ILLEGAL)}")
print("\nRepair is a patch. The CRF makes these sequences unreachable instead.")
```

Now the evaluation that {{sec:6-mathematical-foundation}} argued about. It is
computed both ways, on the same predictions:

```python {tier=A name=entity-vs-token-f1}
"""The same predictions, scored two ways. Equation (eq:entity-f1)."""

GOLD = ["B-PER", "I-PER", "O", "B-LOC", "O", "B-DATE", "I-DATE"]
TOKENS = ["Jane", "Smith", "visited", "Paris", "in", "March", "2024"]

# A single dropped final token on the PER entity — the most common NER error.
PRED = ["B-PER", "O", "O", "B-LOC", "O", "B-DATE", "I-DATE"]


def bio_to_spans(tags):
    spans, start, typ = [], None, None
    for i, tag in enumerate(list(tags) + ["O"]):
        if tag.startswith("B-") or tag == "O" or \
                (tag.startswith("I-") and tag[2:] != typ):
            if typ is not None:
                spans.append((start, i, typ))
                start, typ = None, None
        if tag.startswith("B-"):
            start, typ = i, tag[2:]
    return set(spans)


def prf(tp, n_pred, n_gold):
    p = tp / n_pred if n_pred else 0.0
    r = tp / n_gold if n_gold else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return p, r, f


# Token level, over non-O gold tokens (the usual convention).
tp_tok = sum(1 for g, p in zip(GOLD, PRED) if g == p and g != "O")
n_pred_tok = sum(1 for p in PRED if p != "O")
n_gold_tok = sum(1 for g in GOLD if g != "O")

# Entity level: a span counts only on exact start, end, and type.
gold_spans, pred_spans = bio_to_spans(GOLD), bio_to_spans(PRED)
tp_ent = len(gold_spans & pred_spans)

print(f"{'':13} {'precision':>10} {'recall':>8} {'F1':>8}")
for name, (p, r, f) in [
        ("token level", prf(tp_tok, n_pred_tok, n_gold_tok)),
        ("entity level", prf(tp_ent, len(pred_spans), len(gold_spans)))]:
    print(f"{name:<13} {p:>10.3f} {r:>8.3f} {f:>8.3f}")

print(f"\ntoken accuracy over all positions: "
      f"{sum(g == p for g, p in zip(GOLD, PRED)) / len(GOLD):.3f}")
print(f"gold spans: {sorted(gold_spans)}")
print(f"pred spans: {sorted(pred_spans)}")
print(f"exactly matched: {sorted(gold_spans & pred_spans)}")

# Now the systematic case from equation (eq:token-recall): drop the last token
# of every entity, for entities of length L.
print(f"\n{'L':>3} {'token recall':>14} {'entity recall':>15}")
for L in [2, 3, 4, 8]:
    print(f"{L:>3} {1 - 1 / L:>14.3f} {0.0:>15.3f}")
print("\nEquation (eq:token-recall) against (eq:entity-recall): the token metric "
      "rises toward 1.0 as entities get longer while the entity metric stays "
      "at zero. Reporting the first for a span task reports a different task.")
```

Finally the CRF, with the forward algorithm and Viterbi written out directly:

```python {tier=A name=crf-decoding}
"""A linear-chain CRF: exact partition function, and constrained decoding."""
import numpy as np
from itertools import product

TAGS = ["O", "B-PER", "I-PER", "B-LOC", "I-LOC"]
K = len(TAGS)
rng = np.random.default_rng(0)


def build_transitions(constrain):
    """Transitions, plus start and stop vectors — equation (eq:crf-score).

    The start vector is easy to forget and is exactly where the constraint
    leaks: without start[I-*] = -inf a sequence may BEGIN with a continuation
    tag, which no pairwise transition can forbid.
    """
    A = rng.normal(0, 0.5, (K, K))
    start = rng.normal(0, 0.5, K)
    stop = rng.normal(0, 0.5, K)
    if constrain:
        for j, tag in enumerate(TAGS):
            if tag.startswith("I-"):
                typ = tag[2:]
                start[j] = -np.inf                      # cannot open with I-
                for i, prev in enumerate(TAGS):
                    if prev not in (f"B-{typ}", f"I-{typ}"):
                        A[i, j] = -np.inf               # cannot continue nothing
    return A, start, stop


def logsumexp(a, axis=None):
    m = np.max(a, axis=axis, keepdims=True)
    m = np.where(np.isfinite(m), m, 0.0)       # an all -inf row contributes nothing
    return np.squeeze(m, axis=axis) + np.log(np.exp(a - m).sum(axis=axis))


def log_partition(E, A, start, stop):
    """The forward algorithm — equation (eq:forward-recurrence), in log space."""
    alpha = E[0] + start
    for t in range(1, len(E)):
        alpha = E[t] + logsumexp(alpha[:, None] + A, axis=0)
    return logsumexp(alpha + stop)


def brute_force_log_partition(E, A, start, stop):
    """Sum over every one of K^T sequences. Tractable only because T is tiny."""
    scores = []
    for seq in product(range(K), repeat=len(E)):
        s = sum(E[t, y] for t, y in enumerate(seq)) + start[seq[0]] + stop[seq[-1]]
        s += sum(A[seq[t - 1], seq[t]] for t in range(1, len(seq)))
        scores.append(s)
    return logsumexp(np.array(scores))


def viterbi(E, A, start, stop):
    """Best path — the same dynamic program as (eq:viterbi-recurrence)."""
    T = len(E)
    delta = E[0] + start
    back = np.zeros((T, K), dtype=int)
    for t in range(1, T):
        scores = delta[:, None] + A
        back[t] = np.argmax(scores, axis=0)
        delta = E[t] + np.max(scores, axis=0)
    delta = delta + stop
    path = [int(np.argmax(delta))]
    for t in range(T - 1, 0, -1):
        path.append(int(back[t, path[-1]]))
    return [TAGS[i] for i in reversed(path)]


def illegal_count(tags):
    n, prev = 0, None
    for tag in tags:
        if tag.startswith("I-") and prev not in (f"B-{tag[2:]}", f"I-{tag[2:]}"):
            n += 1
        prev = tag
    return n


T = 6
E = rng.normal(0, 1.0, (T, K))         # emissions from the encoder head

# 1. The forward algorithm is exact, not an approximation — check it both with
#    and without the -inf entries, since those are where a log-space bug hides.
print(f"log Z over {K ** T:,} sequences")
for label, constrain in [("free transitions", False), ("constrained", True)]:
    A, st, sp = build_transitions(constrain)
    exact = brute_force_log_partition(E, A, st, sp)
    fast = log_partition(E, A, st, sp)
    print(f"  {label:<18} brute force {exact:>10.6f}   "
          f"forward {fast:>10.6f}   ({T} x {K}^2 = {T * K * K} operations)")
    assert abs(exact - fast) < 1e-9

# 2. Independent argmax versus free Viterbi versus constrained Viterbi.
A_free, st_free, sp_free = build_transitions(False)
A_con, st_con, sp_con = build_transitions(True)

print()
for name, tags in [
        ("independent argmax", [TAGS[i] for i in E.argmax(1)]),
        ("CRF, free transitions", viterbi(E, A_free, st_free, sp_free)),
        ("CRF, constrained", viterbi(E, A_con, st_con, sp_con))]:
    print(f"{name:<24} {' '.join(f'{t:<6}' for t in tags)}  "
          f"illegal: {illegal_count(tags)}")

# 3. The property, over many random emission matrices.
n_trials, bad_independent, bad_constrained = 2000, 0, 0
for _ in range(n_trials):
    Ei = rng.normal(0, 1.0, (T, K))
    bad_independent += illegal_count([TAGS[i] for i in Ei.argmax(1)]) > 0
    bad_constrained += illegal_count(viterbi(Ei, A_con, st_con, sp_con)) > 0

print(f"\nover {n_trials:,} random emission matrices:")
print(f"  independent argmax produced ill-formed output "
      f"{bad_independent / n_trials:.1%} of the time")
print(f"  constrained Viterbi produced ill-formed output "
      f"{bad_constrained / n_trials:.1%} of the time")
assert bad_constrained == 0
```

The final check states the case for structured prediction as a guarantee, not as
a benchmark gain: **the constrained decoder cannot produce a badly formed
sequence, whatever the emission scores are.** Repairing the output afterwards
also gives you a well-formed sequence. But a repaired sequence is not the
highest-scoring well-formed sequence. Viterbi's is.

## 9. Practical Example

A contracts team needs to extract party names, dates and money amounts from
50,000 documents per day. The output feeds an automatic tracker of contract
obligations. The question is whether to fine-tune an encoder or to prompt an LLM.

Both work. The decision comes down to cost, speed (*latency*), and how often the
*schema* — the list of things to extract — changes.

```python {tier=A name=encoder-vs-llm-extraction}
"""Encoder fine-tuning versus LLM prompting for extraction, priced."""

DOCS_PER_DAY = 50_000
TOKENS_PER_DOC = 1_200
SCHEMA_CHANGES_PER_YEAR = 6
LABELLED_EXAMPLES_NEEDED = 2_000
COST_PER_LABEL_USD = 1.50          # a domain expert, per annotated document

# Encoder route: fine-tune once, serve cheaply, relabel when the schema changes.
ENCODER = dict(
    gpu_hours_per_finetune=4, gpu_cost_per_hour=2.0,
    ms_per_doc=35, cpu_cost_per_hour=0.10, cores=4,
)
# LLM route: no labelling, no training, priced per token forever.
LLM = dict(input_per_1k=0.003, output_per_1k=0.015, output_tokens=150,
           ms_per_doc=2_500)

# --- encoder ---
label_cost = LABELLED_EXAMPLES_NEEDED * COST_PER_LABEL_USD
train_cost = ENCODER["gpu_hours_per_finetune"] * ENCODER["gpu_cost_per_hour"]
setup_per_change = label_cost * 0.3 + train_cost      # partial relabel each change
encoder_setup_year = label_cost + train_cost + SCHEMA_CHANGES_PER_YEAR * setup_per_change

doc_seconds = ENCODER["ms_per_doc"] / 1000
core_hours_day = DOCS_PER_DAY * doc_seconds / 3600
encoder_serve_day = core_hours_day * ENCODER["cpu_cost_per_hour"]

# --- LLM ---
llm_per_doc = (TOKENS_PER_DOC / 1000 * LLM["input_per_1k"]
               + LLM["output_tokens"] / 1000 * LLM["output_per_1k"])
llm_serve_day = DOCS_PER_DAY * llm_per_doc

print(f"{'':22} {'setup (yr 1)':>14} {'serving/day':>13} {'serving/yr':>13} "
      f"{'total yr 1':>13}")
for name, setup, day in [("fine-tuned encoder", encoder_setup_year, encoder_serve_day),
                         ("LLM prompting", 0.0, llm_serve_day)]:
    print(f"{name:<22} ${setup:>13,.0f} ${day:>12,.2f} ${day * 365:>12,.0f} "
          f"${setup + day * 365:>12,.0f}")

print(f"\nper-document: encoder "
      f"${encoder_serve_day / DOCS_PER_DAY:.6f}, LLM ${llm_per_doc:.4f} "
      f"({llm_per_doc / (encoder_serve_day / DOCS_PER_DAY):,.0f}x)")
print(f"latency:      encoder {ENCODER['ms_per_doc']} ms, "
      f"LLM {LLM['ms_per_doc']:,} ms "
      f"({LLM['ms_per_doc'] / ENCODER['ms_per_doc']:.0f}x)")

# Where the crossover sits.
breakeven = encoder_setup_year / (llm_serve_day - encoder_serve_day)
print(f"\nbreak-even: {breakeven:.0f} days of production volume.")
print("Below that the LLM is cheaper outright; above it the encoder's setup "
      "cost is amortised. The schema-change rate is what moves this number, "
      "because every change re-pays part of the labelling.")
```

**The honest summary is a cascade, not a single winner.** Use the LLM to create
the first labels, and to handle the *long tail* of rare entity types. Fine-tune an
encoder for the common types that come in high volume. Send the cases where the
encoder is unsure to the LLM. This structure appears again in
{{ch:emb-reranking}} and in {{part:22}}, always for the same reason: a cheap stage
that catches nearly everything (*high recall*), in front of an expensive stage
that is careful (*precise*). Think of a hospital: a quick triage nurse first, then
the specialist only for the cases that need one.

> PRODUCTION TIP: The strongest argument for the LLM route is not cost or
> quality. It is that changing the schema means editing a prompt, not a whole new
> labelling project. If your schema is still changing, that outweighs everything
> in the table above.

## 10. Production Considerations

**Confidence thresholds are the main control you have.** An extraction system
that feeds an automatic process needs a minimum precision. You get it by having
the system *abstain* — decline to answer — below a score threshold, and sending
those documents to a person for review. Set the threshold on a held-out set, so
that it meets the precision the next process needs. Set it again after every
model change.

**Label quality limits the accuracy you can reach.** Say two human labellers
(*annotators*) agree 90% of the time. Then a model that scores 95% against one of
them is measuring noise. In plain words: the model cannot really be more right
than the humans who wrote the answer key. Measure *inter-annotator agreement*
before you measure the model, and treat it as the ceiling.

**Entity linking is a separate system.** Knowing that `Paris` is a location does
not tell you which Paris — France or Texas. Linking a name to an entry in a
*knowledge base* (a database of real things) is its own problem, with its own
failure modes. Mixing up the two is a common mistake when planning a project.

**Schema changes are a fact of life.** New entity types keep arriving. Either
budget for some relabelling and retraining, or accept the LLM route's higher cost
per document in return for being able to change the schema quickly.

**What to monitor:** entity-level precision and recall for each type, on a regular
labelled sample; the *abstention rate* (how often the system declines); how many
entities each document has (a sudden drop usually means something changed in how
documents are read in, not in the model); and, if you are not using constrained
decoding, how often the output is badly formed.

## 11. Common Mistakes

**Beginners:**

*Reporting token-level F1 for a span task.* {{eq:token-recall}} against
{{eq:entity-recall}} shows how far apart these can be. Entity-level is the number
that matters to whoever uses the output.

*Misaligning subword labels.* Labels are on words; the encoder reads subwords.
Label the first subword and ignore the rest. Being off by one shows up as poor
model quality, not as a bug.

*Using accuracy on a tagging task.* `O` is by far the most common tag. So
predicting `O` everywhere gives high accuracy and is completely useless.

**Experienced practitioners:**

*Splitting documents at random when the same entities appear in many of them.* If
the same company name appears in both training and test data, memorising looks
like real learning. This is the pattern from {{ch:ds-leakage}}. The fix is to
split by document or by entity, whichever matches how the system will be used.

*Skipping the CRF because it seems old-fashioned.* {{sec:7-internal-mechanics}}
shows it costs about $10^4$ operations, against the encoder's $10^{11}$. In plain
words: the CRF adds about one ten-millionth to the work. The cost argument
against it falls apart once you look at the numbers.

*Blocking bad transitions but forgetting the start state.* Setting
$A_{t',\texttt{I-}e} = -\infty$ stops "continuing nothing" in the middle of a
sequence. But it says nothing about position 1, which has no tag before it. So
the decoder can still happily begin with `I-PER`. You also need
$A_{\text{start},\texttt{I-}e} = -\infty$. The symptom is a small, stubborn rate
of badly formed output that survives "adding a CRF". It is also the reason
{{eq:crf-score}} sums over $T+1$ transitions rather than $T$.

*Evaluating against one annotator.* If you do not measure agreement, you do not
know whether the remaining error belongs to the model or to the labels.

*Assuming nested entities can be represented.* BIO cannot express an entity
inside another entity. `[Bank of [England]_LOC]_ORG` needs a different output
structure, and no amount of tagger quality makes up for that.

## 12. Failure Modes

**Boundary errors.** These are the most common NER error, and the one that
entity-level F1 punishes hardest. Titles (`Dr.`), initials, a trailing "'s", and
names with hyphens all produce spans that are one token off. *Symptom:* a large
gap between token-level and entity-level scores. *Detection:* compute both; the
gap is the warning sign.

**Nested and discontinuous entities.** BIO gives each token one tag. So nesting
cannot be represented, and split-up mentions (`neither X nor Y syndrome`) cannot
be encoded. *Symptom:* an error rate that will not go below a certain level on
particular kinds of document. *Fix:* a span-based or *hypergraph* output
structure (one that can link any set of positions), not a better tagger.

**Entity leakage across splits.** The same rare entity shows up in both training
and test data. *Symptom:* excellent test scores, but poor performance on new
documents in production. *Detection:* measure how many entity names (*surface
forms*) are shared between splits. For rare types it should be near zero.

**Annotation drift.** The labelling rules change partway through the project. So
early and late documents follow different conventions. *Symptom:* accuracy that
goes up or down with the date a document was labelled. *Detection:* break the
evaluation down by labelling batch.

**Domain shift in which entities appear.** A model trained on news meets legal
documents, where the `party` names look nothing like the names in news.
*Symptom:* recall collapses on one kind of document, while precision stays the
same.

**Errors piling up through the pipeline.** Relation extraction depends on entity
extraction, so entity recall gets multiplied in. At 0.9 entity recall, a relation
that needs both of its entities is capped at $0.9^2 = 0.81$ — before the relation
classifier makes a single mistake. In plain words: missing one entity in ten
already loses almost one relation in five. *This ceiling is pure arithmetic, and
people often mistake it for a problem with the relation model.*

## 13. Alternatives

{#tbl:extraction-approaches caption="Ways to extract structure from text, with the constraint each imposes and the regime where it wins. The first two remain in production not because they are better but because they are auditable and free."}

| Approach | Setup | Per-doc cost | Schema change | Wins when |
|---|---|---|---|---|
| Regex / gazetteer | hours | ~0 | edit a list | formats are fixed, audit matters |
| CRF over hand features | days | ~0 | retrain | tiny data, interpretability required |
| Fine-tuned encoder + CRF | weeks (labelling) | ~$10^{-6}$ | relabel + retrain | high volume, stable schema |
| LLM prompting | hours | ~$10^{-3}$ | edit the prompt | schema moves, volume is low |
| LLM + fine-tuned encoder cascade | weeks | mixed | partial | high volume, long-tail types |

A *regex* (regular expression) is a text pattern, such as "two capital letters
followed by six digits". A *gazetteer* is a fixed list of known names, such as all
country names.

**What is truly different here, and what is just cheaper.** Regex and gazetteers
check for an exact match against a fixed pattern. That is a different kind of
function, not a worse copy of the same one. It is the right answer when the thing
you want really has a fixed format, like an invoice number. The encoder and the
LLM approximate the same function as each other. The LLM does it *zero-shot* —
with no labelled examples, just the schema in the prompt. The encoder does it after
seeing labelled examples.

**Why the encoder has not been replaced.** {{sec:9-practical-example}} gives the
ratio: about three orders of magnitude in cost per document (about a thousand
times), and about two in latency (about a hundred times). When neither matters,
the LLM wins on flexibility, and usually on quality for rare types. When either
one matters, it does not.

## 14. Evaluation

**Is the code correct?**

1. **Round-trip BIO** — going `spans → tags → spans` must give back exactly what
   you started with. This includes two entities of the same type side by side.
2. **Subword alignment** — on real data, before training, check that every gold
   entity's first token maps to a labelled position.
3. **Rate of badly formed output** — it should be exactly zero with constrained
   decoding. Without it, it is something you measure.
4. **Class balance check** — the share of `O` in the predictions should be close
   to the share of `O` in the gold labels.

**Is the model good?**

1. **Entity-level precision, recall and F1 for each type** {{eq:entity-f1}}. Do
   it per type, because a macro average hides a rare class that has collapsed,
   and a micro average is dominated by the common one ({{ch:ml-metrics}}).
2. **Inter-annotator agreement as the ceiling.** Report the model's score next
   to it. A model at 0.88, where annotators agree at 0.90, is close to the
   ceiling. More modelling work there is effort in the wrong place.
3. **A breakdown of boundary errors** — how many errors are the wrong type, and
   how many the wrong boundary. They have different fixes. Type errors need more
   data. Boundary errors need better tokenization or clearer labelling rules.
4. **Hold out whole documents, not single sentences**, when the system will see
   whole documents in use.

## 15. Advanced Concepts

**Span-based models.** {{maturity:ESTABLISHED}} Instead of tagging tokens, you
list possible spans and classify each one. This handles nesting naturally. The
cost is $O(T^2)$ candidate spans, usually cut down by setting a maximum span
width.

**Joint entity and relation extraction.** {{maturity:EMERGING}} You predict both
in one model, to avoid the piling-up of errors in
{{sec:12-failure-modes}}. It helps — but less than the pipeline arithmetic
suggests it should. The joint model's own errors tend to happen together.

**Few-shot and zero-shot extraction.** {{maturity:EMERGING}} You prompt a
generative model with a schema and a handful of examples
({{ch:llm-structured-output}}). It is the main approach for new schemas and for
rare (*long-tail*) types. It is still expensive at high volume.

**Weak supervision.** {{maturity:ESTABLISHED}} You create rough, noisy labels from
rules, gazetteers and rules of thumb. You model how noisy they are. Then you train
on the result. This is the standard answer when labels cost $1.50 each and you
need 2,000 of them — a bill of three thousand dollars before you start.

**Constrained decoding beyond BIO.** {{maturity:ESTABLISHED}} The core idea of the
CRF is to restrict the outputs so invalid structures can never be reached. That
is exactly what grammar-constrained decoding does for JSON in
{{ch:llm-structured-output}}. It is the same principle on a different structure,
twenty years apart.

## 16. Connection to Previous Chapters

**Backwards.** {{ch:nlp-bert}} supplied the encoder. This chapter is the
fine-tuning half of that recipe. {{ch:nlp-subword}} supplied the subword units.
Their mismatch with word-level labels is this chapter's most common bug.
{{ch:ml-metrics}} supplied precision, recall and the micro/macro difference.
{{eq:entity-f1}} applies those tools to a unit of evaluation that chapter did not
plan for. The Viterbi recurrence from {{ch:nlp-subword}},
{{eq:viterbi-recurrence}}, comes back unchanged as the CRF's decoder.
{{ch:ds-leakage}} supplied the pattern of leakage through shared entities.
{{ch:mle-splits}} supplied the reason to split by document.

**Forwards.** {{ch:llm-structured-output}} does this chapter's task with a
generative model. The CRF's idea of constraints comes back there as
grammar-constrained decoding. {{ch:nlp-similarity}} builds the bi-encoder that
turns these documents into vectors you can search. {{part:12}} uses span
extraction to ground citations in their source. That is
{{cite:rajpurkar2016}}'s format doing a new job. {{part:25}} extends the lesson
"choosing the unit of evaluation is a modelling decision" to generative systems,
where the right unit is far less obvious than a span.

## 17. Exercises

**Beginner**

1. Encode `[Marie Curie]_PER won the [Nobel Prize]_MISC in [1903]_DATE` in BIO.
2. Why does BIO need `B-` at all? Give a sentence that breaks without it.
3. Why is accuracy a poor score for sequence labelling?

**Intermediate**

4. Compute entity-level and token-level P/R/F1 for the gold tags
   `B-PER I-PER O B-ORG I-ORG I-ORG` and the prediction
   `B-PER I-PER O B-ORG I-ORG O`.
5. Using {{eq:token-recall}}, find the entity length at which token-level recall
   is above 0.9 while entity-level recall is 0.
6. A relation extractor scores 0.95 when given the gold entities, and 0.70 end to
   end, with entity recall 0.85. How much of the drop is just arithmetic?

**Advanced**

7. Derive {{eq:forward-recurrence}} from {{eq:forward-alpha}}. State exactly which
   property of {{eq:crf-score}} makes this splitting-up valid.
8. Prove that constrained Viterbi returns the highest-scoring **well-formed**
   sequence. Give an emission matrix where repairing the independent best guess
   returns a different, lower-scoring sequence.
9. Design an output structure for nested entities, and state how long decoding
   takes in big-O terms.

**Implementation**

10. Extend `crf-decoding` with CRF training. Implement the negative log
    likelihood $-s(\vec{x},\vec{y}) + \log Z$, and fit the transition matrix by
    gradient descent on made-up well-formed sequences. Check that the learned
    `O`→`I-` entries become strongly negative.
11. Implement subword alignment. Given word-level BIO labels and a subword
    tokenizer, produce subword labels. Write a test that catches an off-by-one
    error.
12. Implement the span-extraction head {{eq:span-head}} with the $i \le j$
    rule. Compare it with an unconstrained best guess on how often each gives an
    invalid span.
13. Build the entity-leakage detector. Given training and test splits, report the
    share of test entity names that also appear in training, broken down by how
    common the entity is.

**Reasoning**

14. A model reports 0.94 entity F1, and annotators agree at 0.89. What can you
    conclude, and what can you not?
15. Argue first for the encoder route and then for the LLM route, for a system
    that extracts six entity types from 200 documents per day, with a schema that
    changes monthly. Name the fact that decides it.

## 18. Interview Questions

**Beginner**

1. What is named-entity recognition, and what is BIO tagging?
2. Why is `B-` needed as well as `I-`?
3. What is the difference between classification and sequence labelling?

**Intermediate**

4. Why is entity-level F1 lower than token-level F1?
5. What does a CRF add over classifying each token on its own?
6. How do you handle the mismatch between word-level labels and subword tokens?

**Senior**

7. Encoder or LLM for extraction? Walk through the decision with numbers.
8. Your NER model scores 0.92 offline and does badly in production. List the
   causes, most likely first.
9. How do you set a confidence threshold for an extraction system that feeds an
   automatic process?

**Systems**

10. Design an extraction pipeline for 50,000 documents a day, with a schema that
    changes monthly. Cover versioning, re-extracting old documents, and
    evaluation.
11. How would you build the labelling process, and how would you know the labels
    are good enough?

## 19. Research Questions

**How much of the published NER progress comes from labels, not models?** Scores
on CoNLL-2003 have risen steadily for two decades. Yet the dataset's own labels
are not perfect. What is the agreement ceiling on that dataset, and how close are
today's numbers to it? If the answer is "right at it", the leaderboard has been
measuring noise for years.

**Does joint entity-relation extraction beat the pipeline once you account for
errors that happen together?** The pipeline ceiling is $0.9^2$ arithmetic, and
joint models report gains. Design the comparison so that the joint model's linked
errors stay visible instead of being averaged away.

**Where exactly is the crossover between encoder and LLM, for each entity type?**
Common types almost certainly favour the encoder, and rare ones the LLM. Measure
F1 and cost for each type. Then produce the rule for routing each type, not just
an overall comparison. This would be directly useful, and it has not been
published.

**Is constrained decoding still needed with a strong enough encoder?** A very good
tagger rarely produces badly formed sequences, even without constraints. Measure
that rate as encoder quality improves. Decide whether the CRF still earns its
place, or has become a free but useless safety net.

## 20. Chapter Summary

Classification, sequence labelling and span extraction are three output
structures on top of one encoder. Only the head and the loss differ
({{eq:classification-head}}, {{eq:tagging-head}}, {{eq:span-head}}). That is what
makes "pretrain once" make economic sense.

BIO tagging squeezes a span problem into a per-token problem, and every awkward
result follows from that squeeze. Classifying each token on its own can produce
badly formed sequences — `I-PER` continuing nothing. That is because well-formed
sequences are a shrinking fraction of all possible outputs
{{eq:wellformed-fraction}}, and the rule is not part of the model's hypothesis
class. The **CRF** {{eq:crf-score}} scores the whole sequence with a learned
transition matrix. It computes its partition function exactly in
$O(T|\mathcal{T}|^2)$ using the forward algorithm {{eq:forward-recurrence}}. And it
decodes with Viterbi. That makes illegal transitions impossible to reach, not just
unlikely, at a cost that is tiny next to the encoder.

**The evaluation decision of {{cite:tjongkimsang2003}} is the lesson from this
chapter you can carry furthest.** Scoring whole spans instead of tokens means that
one dropped token turns a token-level recall of $1 - 1/L$ into an entity-level
recall of zero {{eq:token-recall}}, {{eq:entity-recall}}. Both numbers are
computed correctly. Only one describes what the next user of the output
experiences. Choosing the unit of evaluation is a modelling decision.

Relation extraction multiplies errors together. At 0.9 entity recall, a relation
between two entities is capped at 0.81 before the relation model makes any
mistake at all. That arithmetic ceiling is often mistaken for a modelling failure.

The task has largely moved to prompting a generative model, but not completely.
The encoder is roughly three orders of magnitude cheaper per document, and two
orders faster. The LLM handles a schema change with a prompt edit instead of a
new labelling project. Which of these facts matters more decides the design. The
common answer is a cascade that uses both.

## 21. Further Reading

{{cite:tjongkimsang2003}} is five pages long and worth reading in full, mostly for
§2 and the definition of the evaluation. It describes a *shared task* (a
competition where everyone tackles the same problem), not new research. Its
lasting content is a set of decisions — four entity types, span-level scoring,
BIO encoding — that outlived every model ever tested under them.

Read {{cite:lample2016}} for the BiLSTM-CRF in §2. The transformer replaced the
BiLSTM but left the CRF where it was. So read the CRF half carefully and the
architecture half quickly.

Read {{cite:rajpurkar2016}} for the span-extraction format. Read §2 on how the
data was collected. It is unusually open about how the way the dataset was built
shaped what the task rewards — and so what the models learned to do.

{{cite:devlin2019bert}} §4.3 and §4.4 give the fine-tuning setups for token-level
and span tasks in about a page. They are the concrete version of the three heads
in {{sec:5-formal-explanation}}.

**Where to go next:** {{ch:nlp-similarity}} is the last chapter of this part, and
the one that reaches furthest ahead. It builds the bi-encoder that {{part:11}}
and {{part:12}} are built on.
