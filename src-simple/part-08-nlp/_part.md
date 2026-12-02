---
id: part-08-intro
status: final
---

## What this part is for

{{part:7}} built the architecture: the transformer. This part covers the six
years in which the field worked out three things. What to feed that
architecture. What to train it on. And how to get a useful *representation*
out of it — a list of numbers that captures what a piece of text means. Then
the field watched most of its conclusions get replaced by *decoder-only*
models, the kind that generate text one word at a time, like the chatbots you
know.

That last point is why this part is easy to write badly. BERT, the famous model
of this era, is seven years old. You already know how the story ends. If this
part treated the encoder era as a museum, it would waste thirty thousand words
on models nobody will ever put into use.

**The encoder era's answers are still in use today. They just do different
jobs from the ones they were built for.**

> Subword tokenization is the input layer of every model in this book. Masked
> language modelling lost pretraining and won retrieval. Named-entity
> recognition became structured extraction from an LLM. The bi-encoder, invented
> to make sentence similarity tractable, is the retrieval architecture that
> {{part:11}} and {{part:12}} are built on.

In plain words: the way text is chopped into pieces is still how every model
reads. Masked language modelling — training a model to fill in hidden words —
stopped being the main way to train big models, but it is now the standard way
to build search. Finding names of people and places in text is now done by
asking a large language model (LLM) to pull them out. And the *bi-encoder*, a
design that turns each sentence into one vector so you can compare them
quickly, is the search engine that {{part:11}} and {{part:12}} build on.

So read this part as plumbing, not as history. *RAG* (retrieval-augmented
generation) is a system where a model first looks up documents and then writes
an answer using them. Three of the parts that hold up the RAG systems in
{{part:12}} are designed here. Two of them — the tokenizer and the bi-encoder —
run inside every text-generating system in the remaining twenty parts.

## The build order

```text
   THE INPUT                     THE REPRESENTATION           THE OUTPUT
   ─────────────────────         ────────────────────────     ──────────────
   72 the tokenization           74 static embeddings         77 classification,
      problem: why there            word2vec, GloVe, and         NER, extraction
      is no right answer            what they cannot do
   73 BPE, WordPiece,            75 contextual embeddings     78 sentence
      SentencePiece, and            ELMo, and the transfer        embeddings,
      byte-level BPE                recipe before BERT           bi-encoders,
                                 76 BERT, RoBERTa, and MLM       reranking
                                    what the budget hid
```

Chapters 72–73 are the input layer. The tokenizer is the one hand-designed piece
left in a pipeline where everything else is learned. These two chapters also
give the algorithm every real-world tokenizer actually runs. Chapters 74–76 are
about representation, in the order the field discovered it. First one vector per
word. Then one vector per occurrence of a word, so "bank" by a river and "bank"
with money get different vectors. Then *bidirectional pretraining*, where the
model reads the words on both sides at once. Chapters 77–78 are the two kinds of
output that survived: pulling structure out of text, and comparing meaning.

**Chapter 78 is the one to read if you read only one.** It is where
{{part:11}} and {{part:12}} begin.

## Three things worth knowing before you start

**The tokenizer is fitted once and then frozen for the model's whole life.** It
is not learned together with the rest of the model. It has no goal connected to
how well the model does its final task. Yet every property of the model on top
of it depends on it: cost, context length (how much text fits in at once),
skill at arithmetic, and fairness across languages. All of these come from a
compression shortcut that somebody ran over a body of text that may no longer
exist. In plain words: one quick, early decision quietly shapes everything
built after it. {{ch:nlp-preprocessing}} makes this concrete.
{{ch:nlp-subword}} gives the algorithm. That algorithm is a file-compression
trick from 1994, applied to text without changes.

**Three separate times, a reported breakthrough turned out to be just a bigger
training budget.** {{cite:levy2015}} found this for word embeddings.
{{cite:liu2019roberta}} found it for encoder pretraining. {{ch:fm-scaling-laws}}
finds it again for foundation models. Each time, when the researchers gave every
compared system the same budget, most of the reported difference disappeared.
It is like a race where the winner turns out to have had a head start. The
habit this should teach you is simple: *ask what was held fixed before you
believe a comparison*. That habit is the most useful thing to carry away from
these seven chapters. It is worth more than any of the architectures.

**"Similar" is not one single relation, and choosing which one you mean is a
training decision.** Suppose a model is trained on *paraphrase pairs* —
sentences that say the same thing in different words. It will rank a
contradiction of your question above the actual answer. Why? A contradiction
uses almost the same words and the same topic as the thing it contradicts. "The
drug is safe" and "The drug is not safe" look nearly identical. {{ch:nlp-similarity}}
treats this as a design choice you must make, not as a footnote. It is the
failure that most often makes a search system feel slightly wrong in a way you
cannot fix.

## What is genuinely unsettled

**Whether subword tokenization has any basis in linguistics.** *BPE* (byte-pair
encoding) repeatedly merges the pair of neighbouring pieces that appears most
often. That rule has nothing to do with *morphology* — how words are really
built from meaningful parts such as "un-", "happy" and "-ness". The pieces it
produces often cut right across those meaningful parts. Sometimes it does
produce pieces that look like real word parts, but that is a side effect of
counting, not a design goal. Twelve years of attempts to make it more
linguistic have not replaced it. That failure is itself evidence about how
little the ignored structure is worth in practice.

**Why bidirectional pretraining lost, and whether it should have.** The
arguments against masked language modelling can be listed. First, it gets
one-seventh as much learning signal for the same compute, because only a few
words per sentence are hidden and graded. Second, it uses a `[MASK]` token
during training that never appears when the model is actually used. Third, it
cannot generate text. {{cite:clark2020electra}} fixed the first two problems,
and it is still a minority choice. Nobody has run the large bidirectional
experiment with a modern compute budget. The reasons are partly about people
and fashion, not only about science.

**Whether the anisotropy everyone reports actually matters.** *Anisotropy* means
the vectors all point in roughly the same direction, so they crowd into a narrow
cone. {{ch:nlp-similarity}} measures it, finds it severe, and removes it — and
search does not get better. Anisotropy makes similarity *scores* hard to read.
It does not necessarily make the *rankings* wrong. Think of a test where
everyone scores in a narrow band near the top: the raw marks tell you little, but the order
of students can still be right. The popular advice on this is stated more
confidently than the evidence supports, and the chapter says so.

## A note on {{ch:nlp-similarity}}

The last chapter of this part carries more weight into later chapters than any
other chapter in the book so far. It defines four ideas. The split between the
bi-encoder and the *cross-encoder* (a slower model that reads two texts
together). The *retrieve-then-rerank cascade* (a fast first search, then a
careful second sort). The *recall ceiling* (the second step can never find what
the first step missed). And *contrastive training with hard negatives* (teaching
the model with tricky wrong answers). All four are defined there. All four are
then assumed, without being re-derived, throughout {{part:11}}, {{part:12}}, and
the capstone.

Its cost derivation is also the cleanest example in the book of a design that
falls out of arithmetic rather than taste. {{eq:seven-orders}} is a ratio of
about $10^7$ between running a full model once (a *forward pass*) and computing
one dot product. That is about ten million times. Every search system in real
use has the shape it has because of that number.

## What you should be able to do at the end

Build a BPE tokenizer from scratch. Choose its vocabulary size from a measured
compression curve, not from habit. Derive skip-gram's objective, its
negative-sampling replacement, and the PMI factorisation that shows two older
traditions were computing the same thing. Explain what masked language
modelling costs and what it gives you, in numbers. Encode and decode BIO tags,
and say why entity-level F1 and token-level F1 disagree so strongly. Derive the
bi-encoder's cost advantage and the recall ceiling that comes with it.

And, all the way through: **state what was held fixed before you believe a
comparison.** Three chapters of this part exist because somebody finally did.
