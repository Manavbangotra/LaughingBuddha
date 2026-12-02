---
id: part-08-assessment
status: final
---

## How to use this

There are four sections. The knowledge check takes about an hour. It shows you
what to re-read. The assignment asks you to build a tokenizer and test it
honestly. It is the piece of work this part was written for. On purpose, it is
a *measurement* project, not a modelling project: you spend your effort on
checking, not on building a clever model. The challenge is open-ended. The
interview section lists what to practise saying out loud.

No answers are given. Every question can be answered from the chapters, and
looking the answer up is the exercise.

## Knowledge check

**The tokenization problem**

1. Name the three quantities that pull against each other in
   {{eq:tokenizer-tradeoff}}. For each one, say what you pay to get more of it.
2. Use {{eq:zipf-coverage}} to explain why you cannot solve the
   out-of-vocabulary problem (words the tokenizer has never seen) by just making
   the vocabulary bigger. Give the coverage at $|V|=10^4$ and $10^5$ for
   $R=10^6$.
3. Define fertility (how many tokens a word turns into on average). Name the
   kind of languages for which it is not a fair comparison, and say why.
4. Why is Unicode normalisation a matter of correctness, not just of style? Give
   an input where NFC and NFKC disagree in a way that matters to a model doing
   algebra.
5. A model compares `9.11` and `9.9` wrongly. Describe the two-minute check
   that tells you whether the tokenizer is to blame.

**Subword algorithms**

6. Run BPE by hand for three merges on `{low: 5, lower: 2, newest: 6, widest: 3}`.
   Say where the tie-break rule (how you choose between equally frequent pairs)
   changed the vocabulary.
7. State WordPiece's rule for choosing a merge. Show that it is a pointwise
   mutual information score. Why does it prefer `qu` to `th`?
8. What does SentencePiece add? It is not an algorithm. Say what it actually
   is.
9. Why can byte-level BPE never output an unknown token? What does that
   property cost you?
10. Unigram can do subword regularization (giving the same word different
    splits during training). BPE cannot. Explain the difference in terms of
    what each algorithm's output *is*.

**Static embeddings**

11. Derive the skip-gram objective. Say exactly why {{eq:skipgram-softmax}} is a
    definition and not something you can actually compute in practice.
12. Write down the negative-sampling gradient {{eq:negsampling-gradient}}. Read
    its two terms aloud in plain words.
13. State the result of {{cite:levy2014}}. What does it tell you about the
    split between "count" methods and "predict" methods? What does it say about
    the role of $K$?
14. What did {{cite:levy2015}} find? What does it require of anyone who compares
    two embedding methods?
15. Chapter 74 trained on a body of text where `doctor` and `nurse` never appear
    together, yet they came out as close neighbours. What does that show?

**Contextual representations**

16. State the input of {{eq:static-embedding}} and the input of
    {{eq:contextual-embedding}}. Explain why no amount of model size lets the
    first one copy the second.
17. Derive {{eq:polysemy-floor}}. What does it say the error that can never be
    removed is? Which words have a small one?
18. Prove that ELMo's learned mix of layers is never worse than any single
    layer. What is the paper's *experimental* claim, as separate from this
    proof?
19. Explain the difference between feature-based transfer (using a frozen
    model's outputs as inputs) and fine-tuning transfer (training the whole
    model further). Name the factor that usually decides which to use.
20. What did {{cite:howard2018}} show first that people usually give BERT the
    credit for?

**Masked language modelling**

21. Use {{eq:dependency-closure}} to explain why the token being predicted must
    be removed from the *input*. Why is it not enough to hide it inside the
    attention pattern?
22. State the three branches of {{eq:bert-corruption}} and what each one gains
    you. Which of the three is most often described wrongly?
23. Compute how much learning signal MLM gets per unit of compute, compared with
    a causal (left-to-right) objective. Which chapter's technique wins that
    ratio back?
24. Next-sentence prediction was removed and nothing was lost. Give RoBERTa's
    evidence and ALBERT's explanation. State the general lesson about extra side
    tasks added to training.
25. What is the first number to check in an MLM training run? What does it tell
    you when it is wrong?

**Extraction**

26. Why does BIO need `B-` as well as `I-`? Give a sentence that breaks without
    it.
27. The true labels are `B-PER I-PER O B-ORG I-ORG I-ORG`, and the predicted
    labels are `B-PER I-PER O B-ORG I-ORG O`. Compute precision, recall and F1
    (P/R/F1) both at the token level and at the entity level.
28. Use {{eq:token-recall}} and {{eq:entity-recall}} to explain how one system
    can score 0.875 on one metric and 0.000 on the other with the very same
    predictions.
29. Write down the CRF score {{eq:crf-score}}. Say why the sum over transitions
    runs to $T+1$ and not $T$. What breaks if you forget?
30. An entity recogniser has recall 0.9. What is the best possible recall of a
    two-entity relation extractor built on top of it, even before it makes any
    mistakes of its own?

**Similarity and retrieval**

31. Prove that everything a bi-encoder can compute, a cross-encoder can also
    compute — but not the other way round. (Its set of possible functions is a
    strict subset.)
32. Derive {{eq:cost-ratio}} and work out its value. Why is that answer the
    reason every search system has the shape it has?
33. State {{eq:recall-ceiling}}. What does it say about which metric you should
    tune the first stage on? What is the common mistake?
34. Why do plain BERT sentence vectors, used straight out of the box, lose to
    averaged GloVe vectors? Give both reasons.
35. Define anisotropy. Give the reference value it should be compared with.
    Chapter 78 removed it and search did not improve. What does that prove?
36. Why do in-batch negatives (the other examples in the same batch, used as
    wrong answers) stop teaching anything once a model is trained? What
    replaces them?

## Practical assignment

**Build a subword tokenizer from scratch and test it honestly.** Not a model —
a tokenizer, plus the measuring tools that decide whether it is any good. The
point is that almost nobody does the second half. And the second half is where
the real decisions are made.

### Part A — the tokenizer

Build all of these in one file, without using any tokenization library:

1. **A BPE trainer.** It produces an ordered list of merges. It works on the
   unique words and their counts. It breaks ties in a fixed way that you choose
   and write down.
2. **An encoder.** It replays the merges in order and keeps a cache for each
   word, so it never splits the same word twice.
3. **A byte-level version.** Its starting alphabet is the 256 byte values.
4. **A unigram tokenizer.** Start from every substring up to length 6. Run EM
   (expectation–maximisation, a repeat-until-stable fitting method). Prune
   pieces by how much likelihood you lose without them, until you reach a
   target size. Decode with the Viterbi recurrence {{eq:viterbi-recurrence}}.

**Acceptance criteria.** `decode(encode(s)) == s` must hold for every string in
a test set. That set must include emoji with modifiers, combining characters,
CJK (Chinese, Japanese, Korean) text, code where the indentation matters, and —
for the byte-level version — at least one byte sequence that is not valid UTF-8.
Fit the BPE and unigram tokenizers to the same target vocabulary size, from the
same body of text.

### Part B — the measurements

For each tokenizer, measure on held-out text that you did not fit on:

5. **Compression ratio**, in characters per token. Also **fertility**
   {{eq:fertility}}, for each language and each content type. Report fertility
   only where it means something, and say where it does not.
6. **The marginal-merge curve.** Plot compression against the number of merges,
   from 0 to your target. Find the knee (the point where extra merges stop
   helping much). State the vocabulary size you would choose from it, together
   with its parameter cost $2|V|d$ at $d = 768$.
7. **Byte-fallback rate** for each content type: how often the tokenizer has to
   drop down to raw bytes.
8. **The greedy gap.** Run Viterbi decoding using BPE's *own* vocabulary. Report
   what fraction of fertility comes purely from BPE's greedy, step-by-step
   choices not being the best overall. Chapter 73 notes that this seems never to
   have been published — so measure it and find out.

**Acceptance criterion.** Each measurement must be a number with a named body of
text and a stated method. A plot without labelled axes does not count.

### Part C — the pathologies

9. **Digits.** Tokenize the integers 1–10,000. Report how many are a single
   token. Report how many pieces a number typically splits into. Say whether the
   splitting is consistent between small and large numbers.
10. **Whitespace.** Show the trailing-space failure. Find a prompt whose
    tokenization changes when you add a space at the end. Explain what that does
    to a model that generates text.
11. **Domain mismatch.** Fit on prose and test on code. Then fit on code and
    test on prose. Report the penalty ratio both ways, and say which direction is
    worse.
12. **Non-Latin cost.** Take one paragraph and translate it into five languages,
    including at least two that do not use the Latin alphabet. Make a table of
    tokens, cost, and the share of a 128k context window each one uses up.
    Compare your ratios with the range that {{cite:petrov2023}} reports.

### Part D — the decision

13. Write one page recommending a vocabulary size and an algorithm for a use
    case you choose. Name the mix of traffic, the volume, and the time limit for
    each response (the latency budget). Justify your choice from your own numbers
    in Parts B and C. State clearly which measurement would change your mind.

**The last sentence is the point.** If no measurement could overturn a
recommendation, it is just a preference. This part has spent three chapters on
why preferences are hard to tell apart from findings.

## Advanced challenge

Pick one. Each is a real experiment, and nobody has handed you the answer.

**Measure what tokenization costs arithmetic.** {{ch:nlp-preprocessing}} claims
that splitting digits inconsistently makes arithmetic harder. Test it. Keep a
small model and its training data fixed. Change *only* how digits are split:
byte-level, fitted by frequency, or forced to single digits. Measure accuracy on
addition and on comparing numbers, grouped by how large the numbers are. Predict
the result before you run it, and write the prediction down.

**Equalise the budget on an encoder claim.** Take one claim about model design
from the 2019–2020 encoder research. Rebuild both sides with truly matched
training budget and data, and report what survives. {{cite:liu2019roberta}} did
this once, and the field is still taking it in. A negative result here is worth
more than a positive one.

**Close the fairness gap without retraining.** {{cite:petrov2023}} documents the
unfairness between languages, and adapting the vocabulary is the obvious fix.
Take a pretrained model. Replace its tokenizer with one fitted to a target
language. Start the new embedding rows from the old ones. Measure both how much
of the gap you closed and how much English performance you lost.

**Find out whether ELECTRA should have won.** Build replaced-token detection and
MLM with the same compute on the same data. Compare the quality on later tasks
for each FLOP (one floating-point operation, the basic unit of compute) spent.
Then decide whether ELECTRA's minority status is a technical fact or an accident
of what tools and habits the community had. Say which of your measurements
supports that view.

**Separate anisotropy from the bottleneck.** {{ch:nlp-similarity}} found that
fixing the geometry did not fix search. Take a real embedding model and a real
body of text. Split the bi-encoder's gap to a cross-encoder into two parts: the
part caused by the narrow cone of vectors, and the part caused by squeezing each
text into one fixed-size summary. The standard advice assumes the first part is
bigger. The chapter's experiment suggests it is not.

## Interview preparation

**The six derivations to do without notes.**

1. Skip-gram's objective, why its softmax is too expensive to compute, and
   negative sampling as the replacement — {{eq:skipgram-objective}} to
   {{eq:negative-sampling}}.
2. The negative-sampling gradient, read as "pull together and push apart"
   {{eq:negsampling-gradient}}.
3. Skip-gram as a hidden PMI factorisation {{eq:sgns-is-pmi}}.
4. Why reading in both directions leaks the answer unless you mask
   {{eq:dependency-closure}}.
5. The CRF forward recurrence {{eq:forward-recurrence}}, and why it is exact.
6. The bi-encoder cost ratio {{eq:cost-ratio}} and the recall ceiling
   {{eq:recall-ceiling}}.

**The six numbers.**

- **15%** of positions produce MLM's learning signal. That is a factor of about
  **6.7** less than a causal objective, for the same compute.
- **12%** of pretraining tokens are `[MASK]`; **0%** are at inference (when the
  model is actually used).
- **Up to 15x** difference in tokenized length for the same content in different
  languages.
- **~10⁷** — the ratio of one encoder forward pass to one dot product. This is
  the reason search is done as a cascade.
- **$2|V|d$** parameters that you pay for with vocabulary size; **$O(T^2)$**
  compute that you pay for with fertility.
- **$1/\sqrt{d}$** — the typical spread of cosine similarity between random
  directions. Anisotropy must be measured against this reference.

**The six things people get wrong, and the correction.**

- *"BPE learns morphology."* It learns frequency. Pieces that look like word
  parts are a side effect of counting, not a goal.
- *"WordPiece merges the most frequent pair."* It merges the pair with the
  highest PMI. The denominator is the whole difference from BPE.
- *"SentencePiece is a tokenization algorithm."* It is a way of handling input
  — raw Unicode, with whitespace treated as an ordinary symbol. It runs BPE
  *and* unigram.
- *"BERT's `[CLS]` is a sentence embedding."* Nothing in the MLM objective
  trains it to summarise. Mean pooling (averaging all the token vectors) is the
  better default without tuning, and both lose to a model trained for the job.
- *"Word2Vec and GloVe are rival approaches."* {{cite:levy2014}}: both
  factorise a log-transformed function of the same co-occurrence matrix.
- *"Fix anisotropy to fix retrieval."* Anisotropy squeezes the scores, not
  necessarily the rankings. Measure before you assume it is your problem.

**The debugging order for an extraction or retrieval system that underperforms.**

1. **Subword–label alignment.** Being off by one looks like a bad model, not
   like an error.
2. **Pooling mask.** The same sentence must give exactly the same vector in a
   batch of 1 and in a batch of 64.
3. **Encoder and index versions match.** Vectors from two different models
   cannot be compared, and nothing will warn you.
4. **Recall@k of the retriever** (how often the right document is in the top k
   results), measured with questions whose answers you know. This is the most
   overlooked failure in RAG.
5. **Entity-level F1, not token-level F1.** If the two disagree sharply, the
   errors are at the boundaries of entities. Those need better labelling, not
   more data.
6. **Fertility on live traffic**, compared with the text you fitted on. A rising
   byte-fallback rate is drift (real inputs moving away from training inputs).
   It shows up as cost before it shows up as quality.

Steps 1, 2 and 4 are specific to this part. Each one is a bug that gives you a
system that looks fine, with no error message anywhere.

**The one habit to carry forward.** Three times in seven chapters, a reported
breakthrough disappeared when somebody gave all systems the same training
budget: {{cite:levy2015}} for embeddings, {{cite:liu2019roberta}} for encoders,
and {{ch:fm-scaling-laws}} for foundation models. Each was found *after*
everyone had already adopted the idea. It was found by a study that repeated
the experiments, not by a new method. The habit to take into {{part:9}} is not
general distrust of results. It is one specific question: **what was held
fixed?** Ask it before you believe a result, not after you have put it into
use.
