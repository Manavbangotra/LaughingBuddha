---
id: part-10-intro
status: final
---

## What this part is for

{{part:9}} explained how a foundation model is *made*. A *foundation model* is
a large model trained on huge amounts of general text, which you can then use
for many different jobs. This part explains what such a model *does*. It walks
through the machinery step by step, from the moment a prompt arrives to the
moment the model puts out a token (a small piece of text, often part of a word).
Then it looks at what breaks when you put that machinery behind an API (a
service other programs call over the internet) and let real users send it
traffic.

This is the longest part in the book so far. It is also, on purpose, the part
that guesses the least. Every claim here is about a system that really exists,
runs at large scale today, and can be measured. Sometimes a number comes from a
lab reporting on its own product. In that case the rule from {{part:9}} still
holds: the sentence tells you so, because a company grading its own homework is
not the same as an independent test.

## The organising idea

Everything a *large language model* (LLM) seems to do is a loop wrapped around
**one** basic operation:

$$
\text{one forward pass} \;\longrightarrow\; \text{one distribution over the vocabulary}
$$

That is the whole of what the model computes. A *forward pass* means running the
input through the network once, from start to finish. The result is a
*distribution over the vocabulary*: a score for every token the model knows,
saying how likely each one is to come next.

A model does not "answer a question," "call a tool," "follow a format," or
"reason step by step." It produces $P(x_t \mid x_{<t})$, once. In plain words:
the probability of each possible next token, given all the tokens that came
before it. Then something outside the model picks a token from that list, adds
it to the text, and calls the model again. **Every ability in this part is
either a way of shaping what goes into that calculation, or a way of shaping
what comes out of it.**

```text
   THE PRIMITIVE            SHAPING THE INPUT         SHAPING THE OUTPUT
   ───────────────────      ───────────────────       ────────────────────
   88 anatomy: tokens       92 the prompt's real      90 decoding — sampling
      to logits                lifecycle                 from the distribution
   89 next-token             93 prompting — the       94 structured output —
      prediction and            conditioning is a         masking it
      cross-entropy             lever, not magic      95 function calling —
   91 inference: what       97 long context — why         a token pattern the
      the loop actually        more conditioning          harness executes
      costs                     is not more use

                        WHAT THE LOOP CANNOT FIX
                        ─────────────────────────
                        96 hallucination — fluency is not knowledge
                        98 routing — choosing which model runs the loop
```

Read the whole part through that split. The most useful question to carry with
you is: *which side of the basic operation does this technique work on?* Does it
change the input, or does it change the output? This matters because the two
kinds of technique fail in completely different ways. Mixing them up causes a
large share of the bugs people hit when they run LLMs in real products.

## Four things worth knowing before you start

**The model has no memory.** Not "limited memory" — none at all. On every turn
of a conversation, the whole history is sent again and the model recomputes it
from scratch ({{eq:request-stages}}). The *KV cache* ({{eq:kv-cache-serving}})
is a stored copy of work the model has already done on earlier tokens. It is a
speed-up *inside* one request. It does not carry anything from one request to
the next. Once you truly take this in, almost every wrong belief about how LLMs
behave falls away. Think of a person with no short-term memory who is handed
the full chat transcript every time you speak to them.

**Prefill and decode are different machines.** *Prefill* is the step where the
model reads your whole prompt. *Decode* is the step where it writes the answer,
one token at a time. {{eq:arithmetic-intensity-phases}} shows that they differ
by three orders of magnitude (about a thousand times) in *arithmetic
intensity* — how much calculation the chip does for each byte of data it moves.
Prefill is limited by raw computing power and can work on many tokens in
parallel. Decode is limited by how fast data moves out of memory, and it must
go strictly one step after another. The two share the model's weights and
nothing else. Every latency figure, every choice about batching requests
together, and every cost model in this part follows from that one split.

**Structure is enforced outside the model, or not at all.**
{{ch:llm-structured-output}} draws the line that the rest of the part depends
on. If you ask the model in the prompt to write JSON, you get JSON *usually*. If
you instead mask the logits ({{eq:valid-token-set}}), you get JSON *always*.
*Logits* are the raw scores the model gives each token before they become
probabilities. *Masking* them means blocking every token that would break the
format. A blocked token gets probability zero, not just a low probability, so
it can never be picked. Function calling ({{ch:llm-function-calling}}) is the
same mechanism with a schema (a description of the allowed shape) attached. The
model never runs anything itself; it only writes text that other software runs.

**Fluency and correctness are produced by the same process.**
{{ch:llm-hallucination}} is not a chapter about a bug. A *hallucination* is when
a model states something false in a confident, fluent way.
{{eq:next-token-distribution}} trains the model to produce text that is
*plausible*. A true continuation and a made-up one that fits the pattern equally
well look exactly the same to that training goal. In plain words: the model was
rewarded for sounding right, not for being right. That is why you can reduce
hallucination but never remove it completely, and it is why {{part:12}} exists.

## What this part does not cover

Retrieval ({{part:12}}), agents and multi-step planning ({{part:13}}), and the
tools for evaluating models ({{part:19}}) appear here only as far as the
single-model machinery reaches. *Retrieval* means fetching documents to give the
model. *Agents* are systems that let a model take actions over many steps. When
a technique needs more than one model and one loop, the chapter points you to
the later part that covers it and stops there.

## How the chapters build

Chapters 88–91 carry the weight of everything else. Read them in order.
Chapter 91 matters most: it is the cost model that the whole rest of the book
uses to work out what things cost. Chapter 92 pulls the first four together.
Re-read it whenever the machinery starts to feel abstract. Chapters 93–95 are
the core of day-to-day practice. Chapters 96–98 cover what you need to know
before you ship anything to real users.
