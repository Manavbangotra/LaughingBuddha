---
id: llm-long-context
number: 97
part: X
tier: full
status: draft
requires: [llm-inference, llm-hallucination, tf-positional, tf-complexity,
           llm-prompting, ml-metrics]
provides: [position-bias, lost-in-the-middle, effective-context, needle-test,
           context-utilisation, supported-versus-usable-length,
           position-aware-ordering, context-rot]
citations: [liu2023lost, su2021rope, press2022alibi, dao2022flash,
            brown2020, touvron2023llama, ji2023survey, kadavath2022]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Tell the *supported* context length apart from the *usable* context length,
   and measure the gap between them. The context is all the text you hand the
   model at once. Supported means the model will accept it. Usable means the
   model actually makes good use of it.
2. Describe the U-shaped position curve. Explain why it is not a bug in any one
   model.
3. Design a needle-in-a-haystack test, and say what it does and does not prove.
4. Compute the cost of long context in two ways: prefill FLOPs (the work the
   model does to read your input) and cache memory.
5. Order retrieved passages so that they work with position bias rather than
   against it.
6. Tell a position failure apart from a truncation bug and from hallucination.
7. Decide when long context beats retrieval and when it does not.

## 2. Why This Matters

**A supported context length is a claim about what the model accepts, not about
what it uses.** {{cite:liu2023lost}} measured how often a model finds a fact,
depending on where the fact sits in the context. They found a U-shape. The model
uses information at the start and at the end of a long context well. It uses
information in the middle badly. So a 128k window does not mean 128k of usable
evidence. In plain words: the model can hold about 128,000 tokens, but it does
not read all of them equally carefully.

**This is the failure people most often get wrong when they diagnose it.** A
model that ignores the middle of its context looks exactly like a model that
*hallucinated* (made up an answer). It also looks exactly like a system that cut
off part of the input without telling you, which is called silent truncation
({{ch:llm-prompt-lifecycle}}). That is three different causes and three
different fixes, but only one symptom.

**It is also the limit that shapes {{part:12}}.** If position matters, then
*where* a retrieved passage sits is something you can design. *Reranking* means
putting the retrieved passages in a new order. Using it to place the best
evidence at the edges is a cheap fix, and it follows straight from the
measurement.

**And long context is expensive in two separate ways.**
{{ch:tf-complexity}} showed that attention during *prefill* (the step where the
model reads the whole input) grows with the square of the length. It is
*quadratic*. {{ch:llm-inference}} showed that the KV cache (the memory that
stores what the model has read) grows in step with the length. It is *linear*.
**Filling a long window costs money whether or not the model uses what you put
there.** So the gap between usable and supported length is a question about cost
as well as quality.

## 3. Prerequisites

You need {{ch:llm-inference}} for prefill cost and KV-cache growth. This chapter
spends both. You need {{ch:tf-positional}} for RoPE and ALiBi, two ways of
telling the model where each token sits, and for what happens beyond the lengths
the model was trained on. You need {{ch:tf-complexity}} for the quadratic term.
{{ch:llm-hallucination}} covers the failure that this one is confused with.
{{ch:llm-prompting}} covers what {{cite:liu2023lost}} means for how you build
prompts. {{ch:ml-metrics}} covers how to measure retrieval accuracy.

## 4. Intuitive Explanation

Say you put a 100-page document in the context. You ask a question whose answer
is on page 50. The model says it cannot find the answer. But the answer is right
there.

**This is not hallucination and it is not truncation.** The tokens were in the
context. The model's attention passed over all of them. It just did not use the
relevant ones. {{cite:liu2023lost}} measured exactly this. They placed a known
fact at chosen positions and changed nothing else. Accuracy was high when the
fact was near the beginning. It was high when the fact was near the end. And it
was **much lower in the middle.**

**Why the ends and not the middle?** Several causes probably play a part, and
none has been proven on its own.

- *Attention sinks.* Early tokens get a large share of attention no matter what
  they say.
- *Recency.* The next token the model writes depends most directly on the most
  recent tokens.
- *Training distribution.* Real documents tend to put important material at the
  start and conclusions at the end. The model learns that pattern.

**The honest position is that the effect is solid and its cause is not
settled.**

> NOTE: The U-shape is not a defect in any particular model. People have seen it
> across different architectures, different position encodings, and different
> providers. That suggests it comes from something more general than one design
> choice. This matters in practice: waiting for a model that does not have it is
> not a plan.

**Supported versus usable.** A model's advertised context is the length it will
*accept* without an error. Its usable context is the length over which retrieval
accuracy stays acceptable. The usable length is shorter, sometimes much shorter.
It is a different number, and vendors do not publish it, because it depends on
the task. Think of a car's speedometer that goes up to 250 km/h. That is not the
speed at which the car is safe to drive.

**Two separate costs.** Prefill attention is quadratic ({{ch:tf-complexity}}).
So doubling the context roughly quadruples that part of the cost. And the KV
cache grows linearly ({{ch:llm-inference}}). A bigger cache per request means
fewer requests fit on the GPU at the same time, so *concurrency* (how many users
you serve at once) falls in proportion. **You pay both costs on the whole
context, no matter how much of it the model uses.** That is the case for
*retrieval*, where you fetch only the relevant passages. Fewer, better tokens
cost less *and* land in the part of the context the model reads well.

**The mental model:** context is a resource whose quality is not the same
everywhere. The beginning and the end are premium seats. The middle is not.
Where this picture breaks down: the shape and how bad it is depend on the model,
the task, and how many relevant items there are. So you must measure the curve
rather than assume it.

## 5. Formal Explanation

### 5.1 Supported and usable length

Let $A(p, T)$ be retrieval accuracy for a fact at relative position
$p \in [0,1]$ in a context of length $T$. Relative position means 0 is the very
start, 1 is the very end, and 0.5 is the middle. Define:

$$
L_{\text{supported}} = \max\{T : \text{the model accepts } T \text{ tokens}\}
$$

$$
L_{\text{usable}}(\alpha) = \max\Big\{T : \min_{p} A(p,T) \ge \alpha\Big\}
$$ (eq:usable-context)

The first line says: the supported length is the longest input the model will
take. The second says: the usable length is the longest input for which even the
worst position still reaches the accuracy floor you choose (called alpha).

**$L_{\text{usable}}$ depends on the accuracy floor $\alpha$ you require and on
the task.** That is why nobody publishes it as a single number. You can measure
it in an afternoon, and almost nobody does.

### 5.2 The position curve

Here is {{cite:liu2023lost}}'s finding, written as a shape:

$$
A(p, T) \text{ is approximately U-shaped in } p,
\qquad
A(0,T) \approx A(1,T) > A(0.5, T)
$$ (eq:u-shape)

with the depth of the U increasing in $T$. In plain words: accuracy at the start
and at the end is about the same, and both are higher than in the middle. The
longer the context, the deeper the dip.

**Two numbers describe it.** The first is the *depth*, $A(0,T) - A(0.5,T)$:
how far accuracy drops from the edge to the middle. The second is the *width* of
the bad region: how much of the context sits in the dip. Both grow with context
length, and both differ from model to model.

### 5.3 The cost of a filled window

From {{ch:tf-complexity}} and {{ch:llm-inference}}:

$$
C_{\text{prefill}}(T) = 2NT + 4LT^2 d,
\qquad
M_{\text{cache}}(T) = 2Lg\,d_k\,T\,b
$$ (eq:long-context-cost)

The first formula is the prefill compute. Its first term comes from the model's
weights (N is the number of parameters). Its second term comes from attention
and grows with the square of the length. The second formula is the cache memory,
which grows in a straight line with the length.

**The attention term overtakes the parameter term at $T > 6d$**
({{ch:tf-complexity}}). Here d is the width of the model's hidden layer. For
$d = 4096$ that is $T > 24{,}576$. So below about 25k tokens, prefill cost grows
roughly in a straight line in practice. Above it, the quadratic term starts to
dominate.

$\square$

Put this together with {{eq:u-shape}} and you get the chapter's central tension:
**the region where long context becomes expensive is close to the region where
it stops being reliable.** You start paying a lot at about the point where you
start getting less.

### 5.4 The needle test and its limits

The standard measurement hides a distinctive fact (the "needle") inside filler
text (the "haystack") and asks the model for it:

$$
\text{context} = \text{filler}_{1:k}\ \cdot\ \text{needle}\ \cdot\ \text{filler}_{k+1:n}
$$ (eq:needle-test)

You move the needle to different positions and try different total lengths.

> IMPORTANT: The needle test measures *finding one distinctive string*. That is
> the easiest long-context task there is. It does not measure combining facts
> from many positions. It does not measure reasoning over evidence spread across
> the text. It does not measure noticing that something is missing. **A model
> can pass a needle test perfectly and fail at everything people actually use
> long context for.** So read a passing needle result as a *necessary* condition
> (you need it) rather than a *sufficient* one (it is enough). It is like a
> driving test that only checks you can start the engine.

### 5.5 Position-aware ordering

Say you have $k$ retrieved passages with relevance scores
$s_1 \ge \dots \ge s_k$, so passage 1 is the most relevant. Say you also have a
position quality function $q(p)$ from {{eq:u-shape}}, which says how well the
model reads each position. Then the expected usefulness, or *utility*, is

$$
U = \sum_{i=1}^{k} s_{\sigma(i)}\, q\big(p_i\big)
$$ (eq:position-ordering)

Here sigma is the order you choose: it says which passage goes in which slot.
Each passage's score is weighted by the quality of the slot it lands in.

You get the most utility by putting the highest-scoring passages in the
highest-quality positions. Since $q$ is U-shaped, **the best arrangement puts
the best passages first and last and the weakest in the middle.** That is the
opposite of the natural order, which lists passages from most to least relevant.

## 6. Mathematical Foundation

### 6.1 Why the effective context is shorter than it looks

Suppose accuracy at the best position is $A_{\max}$ and the U's depth is
$\delta(T)$, which grows with length. Now take a task where the model must use
evidence at *any* position. It succeeds at the worst-case rate:

$$
A_{\text{task}}(T) = A_{\max} - \delta(T)
$$ (eq:worst-case-position)

Now take a task that needs $m$ independent facts at random positions. The model
must find every one of them, so you multiply the chances together:

$$
A_{\text{all}}(T) = \big(A_{\max} - \delta(T)\big)^{m}
$$ (eq:multi-fact-degradation)

$\square$

**Tasks with many facts get worse far faster than tasks with a single needle.**
This is {{eq:exact-match-composition}} again: when every step must succeed, the
success chances multiply and shrink fast. This explains the gap between benchmark
scores and real-world experience. Benchmarks usually place one needle. Users
usually ask questions that need several.

### 6.2 Where to put the passages

Now make {{eq:position-ordering}} concrete. Take $q$ to be symmetric and
U-shaped. Then the positions, ranked from best to worst, are the two ends, then
the next ones in, and so on toward the middle. Give the sorted relevance scores
to that ranking. You get an arrangement that "folds" the ranked list:

$$
\text{order} = (s_1,\ s_3,\ s_5,\ \dots,\ s_6,\ s_4,\ s_2)
$$ (eq:fold-ordering)

In words: the odd-ranked passages (1st, 3rd, 5th…) go in from the start, and the
even-ranked ones (2nd, 4th, 6th…) go in from the end, working backwards. The
lowest-scoring passages end up in the middle. Picture seating guests at a long
table where only the two ends can hear the speaker well. You seat the most
important guests at the ends and the least important ones in the middle.

$\square$

**This costs nothing.** You are just reordering a list you already have. Yet it
is almost never done. Most systems join passages in order from most to least
relevant. That puts their second-best passage exactly where the model reads
worst.

### 6.3 A worked cost and utility calculation

A retrieval system supplies 20 passages of 500 tokens each. That is 10,000
tokens of context.

Suppose relevance scores fall as $s_i = 0.9^{i}$, so each passage is worth 90%
of the one before. Suppose position quality is $q(p) = 1 - 0.35\sin(\pi p)$.
That is high at the ends and 0.65 in the middle.

**Descending order:** the best passage sits at $p=0.025$, with quality 0.97. The
second sits at $p=0.075$, with quality 0.92. The tenth sits near the middle, at
quality 0.65.

$$
U_{\text{descending}} = \sum_i 0.9^{i}\,q(i/20) \approx 5.16
$$

**Folded order** ({{eq:fold-ordering}}): passages 1 and 2 sit at the two ends,
both at quality ≈0.97.

$$
U_{\text{folded}} \approx 5.46
$$

**That is about 6% more expected utility, just from reordering a list.** The
listing `position-aware-ordering` measures 5.9% at this decay rate. There is a
further point. Passages 15–20 add up to only about $0.9^{15}\cdots \approx 0.9$
of raw score between them, and they sit at the *worst* positions. So **dropping
them entirely costs almost nothing and saves 3,000 tokens of prefill.** That is
the case for retrieving fewer passages, and {{ch:llm-inference}}'s capacity
planning reached the same conclusion.

## 7. Internal Mechanics

```mermaid {#fig:position-curve caption="The measured position effect. Accuracy is high at both ends and degraded in the middle, with the depression widening as total context grows — so the usable fraction of a window shrinks as the window is filled."}
graph LR
  A["position 0<br/>HIGH accuracy<br/>attention sinks"] --> B["25%<br/>declining"]
  B --> C["50%<br/>LOWEST<br/>'lost in the middle'"]
  C --> D["75%<br/>recovering"]
  D --> E["position 1<br/>HIGH accuracy<br/>recency"]
  style A fill:#dfe,stroke:#5a5
  style E fill:#dfe,stroke:#5a5
  style C fill:#fde,stroke:#c69
```

**Three candidate causes, none proven on its own.**

- *Attention sinks*: early positions soak up attention no matter what they say.
  You can see this directly in attention maps, which are pictures of where the
  model's attention goes.
- *Recency*: the next token depends most directly on what comes just before it.
- *Training distribution*: documents put important content at their start and
  conclusions at their end, so the model learns to expect that.

**All three predict the same shape.** That is why it is hard to say which one is
responsible, and why the effect shows up across architectures.

**Going past the trained length is a different problem.** {{ch:tf-positional}}'s
RoPE and ALiBi decide what happens *beyond the lengths the model was trained
on*. A model stretched by *interpolation* (squeezing the position numbers so a
longer input fits) may accept 128k while having been trained on 8k. **The damage
from this extrapolation adds on top of the U-shape**, and people often mix the
two up. One is about the position encoding. The other is about how attention is
shared out. You tell them apart by checking whether the effect appears *within*
the trained length. If it does, it is the U-shape.

**Why the effect gets worse with length.** Attention is a *softmax* over $T$
positions ({{ch:tf-scaled-dot-product}}). A softmax splits a fixed total of 1
among all the positions. As $T$ grows, each single position can get less of
that total. So a passage that competes against more distractors gets less
attention for the same relevance. That predicts the U getting deeper as $T$
grows, which is what people observe. Think of one pizza shared among more and
more people: everyone's slice shrinks.

This also explains why the *ends* are spared. Whatever gives the first and last
positions their advantage — sink behaviour, recency, or a learned habit — works
on *position*, not on content. So it does not thin out as $T$ grows. The middle
has no such protection. It competes on relevance alone, against an ever-larger
crowd. **The U is not the ends getting better; it is the middle getting
diluted.** That way of seeing it makes a correct prediction: in
`needle-in-a-haystack`, the edge columns stay flat even when context length
grows sixty-fold.

**Telling this apart from truncation.** A truncation bug removes tokens. A
position failure leaves them in place, unused. **The test is simple, and almost
nobody runs it.** Log how many tokens you actually sent and compare that with
what you meant to send. If they match, the problem is position. If not, it is
{{ch:llm-prompt-lifecycle}}'s silent truncation.

**And telling it apart from hallucination.** A model that misses evidence in its
context and answers anyway is producing an *extrinsic* hallucination
({{ch:llm-hallucination}}). That is an answer not backed by the input. The
evidence was there but unused, so from the model's point of view while writing,
there was no evidence. **The fixes are completely different.** Adding retrieval
does not help, because the evidence was already there.

**Distractors cost more than filler.** The needle test surrounds its needle with
unrelated text. That is the gentlest haystack possible. Real long contexts hold
*near-misses*: passages on the same topic that do not answer the question. These
compete for attention in a way that unrelated filler does not. A retrieval
system that returns twenty passages on the right topic builds a harder haystack
than any benchmark does. That is one more reason the conclusion of
`long-context-versus-retrieval` favours retrieving fewer passages. Finding one
red sock in a pile of white towels is easy. Finding it in a pile of pink socks is
not.

**Where you put the instruction is a design decision, not a habit.** Take a
*system prompt* (the standing instructions to the model) at the start of a
100,000-token context. By {{eq:u-shape}} it sits in a premium position. But it
competes with everything else for a limited amount of attention. And by the time
the model starts writing, the instruction is 100,000 tokens away. Repeating the
instruction *after* the document costs a few dozen tokens. It puts the
instruction in the other premium position, right before the model writes.
**This is one of the cheapest fixes available, and it is rarely used**, because
people feel that repeating an instruction is wasteful.

**Absence is harder than presence.** Say you ask "is X in this document?" and X
is not there. The model must confirm a negative across the whole context. No
amount of attention to any single position can do that. Models are reported to
do badly here, and the failure is worse than a miss. It produces a *confident
denial*, which systems further down the line treat as reliable. Needle tests
never measure this, because they always insert the needle.

## 8. Implementation

Here is the needle test, run properly.

```python {tier=A name=needle-in-a-haystack}
"""The position curve, measured. Equations (eq:needle-test) and (eq:u-shape)."""
import numpy as np

rng = np.random.default_rng(0)


def retrieval_accuracy(position, total_tokens, trials=3000):
    """A model of the measured effect: high at both ends, degraded in the
    middle, with the depression DEEPENING as context grows.

    The functional form is a stand-in; the shape is what liu2023lost measured.
    """
    # Depth grows with length — attention mass per position falls as T rises.
    depth = 0.45 * (1 - np.exp(-total_tokens / 40_000))
    quality = 1.0 - depth * np.sin(np.pi * position) ** 0.7
    base = 0.97
    p = np.clip(base * quality, 0.0, 1.0)
    return float((rng.random(trials) < p).mean())


LENGTHS = [2_000, 8_000, 32_000, 128_000]
POSITIONS = [0.0, 0.15, 0.3, 0.5, 0.7, 0.85, 1.0]

print("Needle retrieval accuracy by position and context length\n")
print(f"{'context':>9} " + " ".join(f"{p:>7.0%}" for p in POSITIONS) +
      f" {'depth':>8} {'usable?':>8}")
for T in LENGTHS:
    row = [retrieval_accuracy(p, T) for p in POSITIONS]
    depth = max(row) - min(row)
    usable = "yes" if min(row) >= 0.90 else "NO"
    print(f"{T:>9,} " + " ".join(f"{a:>7.3f}" for a in row) +
          f" {depth:>8.3f} {usable:>8}")

print("""
Read down the columns. The two edge columns barely move with context length —
a fact at the very start or the very end is retrieved reliably at 128k. The
middle column falls steadily, and the depth of the U grows with T.

That is the supported/usable distinction (eq:usable-context) as a measurement:
every one of these lengths is "supported", and by an accuracy floor of 0.90 only
the shortest two are usable for evidence at an arbitrary position.""")

# Equation (eq:usable-context): find the usable length for a required floor.
print(f"\n{'accuracy floor':>16} {'usable length':>16}")
for alpha in (0.95, 0.90, 0.80, 0.70):
    usable = 0
    for T in (1_000, 2_000, 4_000, 8_000, 16_000, 32_000, 64_000, 128_000):
        worst = min(retrieval_accuracy(p, T) for p in POSITIONS)
        if worst >= alpha:
            usable = T
    print(f"{alpha:>16.0%} {usable:>16,}")

# Equation (eq:multi-fact-degradation): what multi-fact tasks cost.
print(f"\n{'context':>9} {'1 fact':>9} {'3 facts':>9} {'5 facts':>9} "
      f"{'10 facts':>10}")
for T in LENGTHS:
    worst = min(retrieval_accuracy(p, T) for p in POSITIONS)
    row = " ".join(f"{worst ** m:>9.3f}" for m in (1, 3, 5))
    print(f"{T:>9,} {row} {worst ** 10:>10.3f}")

print("""
This is the gap between benchmark and production. A needle test places ONE fact
and reports the first column; users ask questions needing several, and
equation (eq:multi-fact-degradation) compounds the per-fact rate. At 128k a
single fact at the worst position is found 56% of the time, five facts 5% of the
time, and ten facts essentially never.

A model can pass a needle benchmark convincingly and be unusable for the task
people bought it for.""")
```

Next, the reordering that costs nothing:

```python {tier=A name=position-aware-ordering}
"""Ordering retrieved passages to exploit the U. Equation (eq:fold-ordering)."""
import numpy as np

N_PASSAGES = 20


def position_quality(p, depth=0.35):
    """The U from eq:u-shape, as a quality weight in [0, 1]."""
    return 1.0 - depth * np.sin(np.pi * p)


def utility(order, scores):
    """Equation (eq:position-ordering): relevance x position quality."""
    n = len(order)
    return float(sum(scores[idx] * position_quality((i + 0.5) / n)
                     for i, idx in enumerate(order)))


scores = np.array([0.9 ** i for i in range(N_PASSAGES)])
ranked = list(range(N_PASSAGES))          # already sorted by relevance


def fold(ranked):
    """Equation (eq:fold-ordering): best passages to the two ends, worst to
    the middle. Odd ranks ascend from the start, even ranks descend to the end."""
    front, back = [], []
    for i, idx in enumerate(ranked):
        (front if i % 2 == 0 else back).append(idx)
    return front + back[::-1]


ARRANGEMENTS = {
    "descending relevance": ranked,
    "ascending relevance":  ranked[::-1],
    "random":               list(np.random.default_rng(0).permutation(N_PASSAGES)),
    "folded (eq:fold-ordering)": fold(ranked),
}

print(f"{N_PASSAGES} passages, relevance decaying as 0.9^i\n")
print(f"{'arrangement':<28} {'utility':>9} {'vs descending':>15} "
      f"{'best passage at':>16}")
base = utility(ranked, scores)
for name, order in ARRANGEMENTS.items():
    u = utility(order, scores)
    pos = order.index(0) / N_PASSAGES
    print(f"{name:<28} {u:>9.3f} {u / base - 1:>+14.1%} {pos:>15.0%}")

print(f"\nfolded order: {fold(ranked)[:6]} ... {fold(ranked)[-4:]}")
print("""
The folded arrangement puts the two best passages at the two ends — the premium
positions — and buries the weakest in the middle where the model reads poorly.
It is a reordering of a list you already have and it costs nothing.

Note that descending and ASCENDING relevance score identically. That is not a
coincidence: the quality function is symmetric, so reversing a list maps every
passage to a position of equal quality. Reversal is not an intervention;
folding is, because it is the only arrangement that treats BOTH ends as
premium.

Most systems concatenate in descending relevance, which places the second-best
passage at position 2 and the mid-ranked ones squarely in the middle — an
arrangement optimised for a uniform-quality context that does not exist.""")

# Dropping the tail: what do the weakest passages actually contribute?
print(f"\n{'passages kept':>14} {'utility':>9} {'tokens':>9} "
      f"{'utility per 1k tokens':>23}")
TOKENS_EACH = 500
for k in (20, 15, 10, 6, 4, 2):
    order = fold(list(range(k)))
    u = utility(order, scores[:k])
    toks = k * TOKENS_EACH
    print(f"{k:>14} {u:>9.3f} {toks:>9,} {u / toks * 1000:>23.3f}")

print("""
Utility per token rises sharply as the tail is dropped. Passages 11-20
contribute little raw relevance AND sit at the worst positions, so removing them
costs almost nothing and saves 5,000 tokens of prefill.

That is the same conclusion ch:llm-inference's capacity planning reached from
the cost side: retrieve fewer, better passages. Here it arrives from the QUALITY
side, which makes it a rare case where the cheap option is also the good one.""")
```

And the check that separates three failures people often confuse:

```python {tier=A name=distinguishing-context-failures}
"""Position failure, truncation, and hallucination look identical. They are not."""

SCENARIOS = {
    "position failure": dict(
        tokens_intended=48_000, tokens_sent=48_000, evidence_present=True,
        evidence_position=0.5, answered=True, answer_correct=False),
    "silent truncation": dict(
        tokens_intended=48_000, tokens_sent=32_000, evidence_present=False,
        evidence_position=0.5, answered=True, answer_correct=False),
    "extrinsic hallucination": dict(
        tokens_intended=4_000, tokens_sent=4_000, evidence_present=False,
        evidence_position=None, answered=True, answer_correct=False),
    "correct": dict(
        tokens_intended=48_000, tokens_sent=48_000, evidence_present=True,
        evidence_position=0.05, answered=True, answer_correct=True),
}


def diagnose(s):
    """The decision procedure. Every check is cheap and the first is decisive."""
    if s["tokens_sent"] < s["tokens_intended"]:
        return ("TRUNCATION",
                f"sent {s['tokens_sent']:,} of {s['tokens_intended']:,} — "
                f"fix the truncation policy (ch:llm-prompt-lifecycle)")
    if not s["evidence_present"]:
        return ("HALLUCINATION (extrinsic)",
                "no grounds in context — add retrieval (part:12)")
    if s["answer_correct"]:
        return ("no failure", "")
    pos = s["evidence_position"]
    if pos is not None and 0.25 < pos < 0.75:
        return ("POSITION",
                f"evidence at {pos:.0%} — reorder (eq:fold-ordering) or "
                f"shorten the context")
    return ("OTHER", "evidence present, well-positioned, still wrong — "
                     "a genuine model error")


print(f"{'scenario':<26} {'diagnosis':<26} action")
for name, s in SCENARIOS.items():
    dx, action = diagnose(s)
    print(f"{name:<26} {dx:<26} {action}")

print("""
All four scenarios present identically to a user: a confident wrong answer about
a document. The diagnosis needs exactly three facts, and all three are cheap to
log:

  1. tokens intended vs tokens actually sent  -> truncation
  2. is the evidence in the context at all    -> hallucination
  3. where in the context it sits             -> position

A team without those three log fields cannot distinguish these cases and will
apply one mitigation to all of them. Only one will work, and which one depends
on a fact they did not record.""")
```

## 9. Practical Example

A team has to choose. They can put an entire 300-page manual in the context, or
they can retrieve passages from it. The long-context option is simpler. There is
no index to build, no *chunking* (cutting the manual into pieces), and no
retriever to tune. Whether it is *better* is something you measure.

```python {tier=A name=long-context-versus-retrieval}
"""Stuff the whole document, or retrieve? Cost and quality, both computed."""
import numpy as np

DOC_TOKENS = 200_000
N, L, D, KV_HEADS, HEAD_DIM = 7e9, 32, 4096, 8, 128
BYTES = 2
DEVICE_FLOPS, MFU, GPU_HOUR = 1e15, 0.45, 2.50
REQUESTS_PER_DAY = 30_000


def prefill_cost(tokens):
    """Equation (eq:long-context-cost), both terms."""
    flops = 2 * N * tokens + 4 * L * tokens ** 2 * D
    hours = flops / (DEVICE_FLOPS * MFU) / 3600
    return hours * GPU_HOUR, flops


def cache_gb(tokens):
    return 2 * L * KV_HEADS * HEAD_DIM * tokens * BYTES / 1e9


def worst_position_accuracy(tokens):
    depth = 0.45 * (1 - np.exp(-tokens / 40_000))
    return 0.97 * (1 - depth)


OPTIONS = {
    "full document in context": DOC_TOKENS,
    "retrieve 20 passages":     20 * 500,
    "retrieve 8 passages":      8 * 500,
    "retrieve 4 passages":      4 * 500,
}

print(f"document {DOC_TOKENS:,} tokens, {REQUESTS_PER_DAY:,} requests/day\n")
print(f"{'option':<28} {'tokens':>9} {'$/request':>11} {'$/day':>10} "
      f"{'cache GB':>9} {'worst-pos acc':>14}")
for name, toks in OPTIONS.items():
    cost, _ = prefill_cost(toks)
    print(f"{name:<28} {toks:>9,} {cost:>11.5f} "
          f"{cost * REQUESTS_PER_DAY:>10,.0f} {cache_gb(toks):>9.2f} "
          f"{worst_position_accuracy(toks):>14.3f}")

full_cost, full_flops = prefill_cost(DOC_TOKENS)
ret_cost, ret_flops = prefill_cost(8 * 500)
print(f"\ncost ratio, full document vs 8 passages: {full_cost / ret_cost:,.0f}x")

# Where the full-document cost goes — the quadratic term.
lin = 2 * N * DOC_TOKENS
quad = 4 * L * DOC_TOKENS ** 2 * D
print(f"\nfull-document prefill FLOPs:")
print(f"  parameter term (2NT)     : {lin:>10.2e} ({lin / (lin + quad):.0%})")
print(f"  attention term (4LT^2 d) : {quad:>10.2e} ({quad / (lin + quad):.0%})")
print(f"  crossover is at T = 6d = {6 * D:,} tokens (ch:tf-complexity)")

print("""
At 200,000 tokens the quadratic attention term dominates completely, so the
full-document option is not merely 25x more expensive than retrieving eight
passages — it is far worse than linear scaling would suggest.

And it is LESS accurate at the worst position, because equation (eq:u-shape)'s
depression deepens with length. The long-context option is more expensive and
less reliable at once, which is unusual: most engineering choices trade one for
the other.

The case FOR long context is real and narrower than it looks: it needs no index,
no chunking strategy, and no retriever to maintain, and it cannot suffer a
retrieval miss. For a low-volume application over a document that fits
comfortably, those are decisive. At 30,000 requests a day they are not.""")
```

> PRODUCTION TIP: Measure your own usable length with {{eq:usable-context}} at
> the accuracy floor your product needs. It takes an afternoon. The number is
> always shorter than the supported length. And it is the number your capacity
> planning should use.

## 10. Production Considerations

**Measure usable length, not supported length.**
Use {{eq:usable-context}} at your required floor, on your own task.

**Reorder retrieved passages by {{eq:fold-ordering}}.** It costs nothing, and
`position-aware-ordering` measures the gain.

**Retrieve fewer passages.** The tail (the lowest-ranked passages) adds little
relevance, sits at the worst positions, and costs prefill on every request.

**Log tokens intended and tokens sent.** This is the first check in
`distinguishing-context-failures`. It separates truncation from everything else.

**Log where the evidence sat.** Without this, you cannot tell a position failure
from a plain model error.

**Put instructions at the end for long contexts.** {{cite:liu2023lost}}'s curve
means an instruction placed before 50,000 tokens of document is in a poor
position. Repeating it afterwards is cheap.

**What to monitor:** the spread of context lengths, worst-position accuracy on a
fixed *probe set* (a fixed list of test questions), the truncation rate, and the
number of retrieved passages. Running the probe set on a schedule is what tells
you that the usable length has changed after a model update.

## 11. Common Mistakes

**Beginners:**

*Treating supported length as usable length.* See {{eq:usable-context}}. They
are different numbers.

*Reading a needle-test pass as proof of long-context skill.* It is the easiest
task there is ({{sec:5-formal-explanation}}).

*Joining passages from most to least relevant.* This puts the second-best
passage where quality is second-highest, and the middle-ranked ones where
quality is worst.

**Experienced practitioners:**

*Confusing position failure with hallucination.* The fixes are opposite.
Retrieval does not help when the evidence was already present.

*Benchmarking with one needle.* {{eq:multi-fact-degradation}} shows that tasks
with many facts get worse much faster.

*Mixing up position bias with damage from extrapolation.* One is how attention
is shared out *within* the trained length. The other is the position encoding
*beyond* it.

*Filling the window because the space is there.* See {{eq:long-context-cost}}.
You pay the quadratic term on everything you put there, used or not.

*Testing with unrelated filler.* Real haystacks contain near-misses on the same
topic, and these compete for attention in a way filler does not
({{sec:7-internal-mechanics}}).

*Never testing absence.* A confident denial is worse than a miss. Needle tests
cannot produce one, because they always insert the needle.

## 12. Failure Modes

**Lost in the middle.** The evidence is present but unused. *Detection:* log
where the evidence sat, and run a probe set. *Fix:* reorder, shorten, or
retrieve.

**Silent truncation.** *Detection:* compare tokens intended against tokens sent.
*Fix:* {{ch:llm-prompt-lifecycle}}'s truncation policy.

**Multi-fact collapse.** Accuracy on one fact is fine, but on several facts it
is poor. *Cause:* {{eq:multi-fact-degradation}}. *Detection:* benchmark with the
number of facts your task really needs.

**Extrapolation damage.** Quality falls beyond the trained length.
*Detection:* compare the curve inside and outside the trained length.

**Cost surprise.** {{eq:long-context-cost}}'s quadratic term shows up once you
run at scale. *Detection:* do the arithmetic before launch.

**Instruction drowning.** A long context buries the instruction.
*Detection:* the model follows instructions on short inputs but not on long
ones. This looks like disobedience, but it is really position.

## 13. Alternatives

{#tbl:long-context-strategies caption="Ways to get a lot of information to a model. The first is simplest and scales worst; the middle rows trade engineering for cost and reliability; the last two change what the model has to hold at once."}

| Strategy | Engineering | Cost at scale | Position risk |
|---|---|---|---|
| Stuff the full document | none | quadratic | high |
| Retrieve top-$k$ | index + retriever | low | low, if $k$ small |
| Retrieve + rerank | + a reranker | low | lowest |
| Map-reduce over chunks | orchestration | linear, many calls | none per call |
| Iterative refinement | orchestration | many calls | none per call |
| Long-context + fold ordering | trivial | quadratic | reduced |

**What really differs.** Retrieval changes *what is in the context*. Map-reduce
and iterative refinement change *how many contexts there are*. *Map-reduce*
means you ask about each chunk separately, then combine the answers. *Iterative
refinement* means you read chunk by chunk and update a running answer. Either
way, no single call is long, so the position effect does not arise. The price
is many calls, plus a combining step that can lose links between chunks.
**The last row is the cheapest fix in the table.** If you are going to use long
context anyway, {{eq:fold-ordering}} improves it for free.

## 14. Evaluation

**Measuring long-context ability.** A needle test is the floor, not the ceiling.
A useful evaluation includes:

1. **A position sweep** at several lengths. This gives {{eq:u-shape}}'s depth
   and width.
2. **Multi-fact retrieval**, at the number of facts your task needs
   ({{eq:multi-fact-degradation}}).
3. **Aggregation**: counting, adding up, or comparing evidence spread across the
   context. Needles do not test this.
4. **Absence detection**: asking for something that is *not* there. Models are
   notably poor at this, and it is almost never measured.

**Reporting.** State the accuracy floor, the task, and the number of facts. A
context-length claim without those three cannot be compared with any other. Note
that this makes most published context-length comparisons useless for
comparison. They report a supported length and a needle result, and neither one
follows from the other.

## 15. Advanced Concepts

**Attention sinks.** {{maturity:EMERGING}} Early tokens soak up attention no
matter what they say. People have seen this directly in attention maps. It is
one possible explanation for the left arm of the U.

**Context compression.** {{maturity:EMERGING}} You summarise or trim the context
before the model sees it. This attacks both terms of
{{eq:long-context-cost}} and the position problem at once. But note: the
compressor faces the same U it is trying to fix. Compressing a very long context
is itself a long-context task. That limits how much the technique can help,
unless someone finds a fundamentally different method.

**Position interpolation and extension.** {{maturity:ESTABLISHED}} You extend a
model's context beyond its trained length by rescaling the position encodings
({{ch:tf-positional}}). It is cheap and it works, but its damage adds on top of
the U.

**Cache eviction guided by position.** {{maturity:EMERGING}} *Eviction* means
throwing some entries out of the KV cache to save memory. If the middle is
under-used, it is also the cheapest region to throw out
({{ch:llm-inference}}). How eviction policy and {{eq:u-shape}} interact is
barely studied. It could be free extra capacity.

**Constant-state architectures.** {{maturity:EMERGING}} *State-space models*
({{ch:tf-efficient}}) keep a fixed-size memory instead of a growing cache. They
have no growing cache and no quadratic term, which removes
{{eq:long-context-cost}} entirely. But they have their own bias towards recent
text, so the position problem changes shape rather than going away. A fixed-size
memory must forget something as the sequence grows. That is a *harder* limit
than diluted attention. The transformer can, in principle, attend anywhere. The
recurrent model has provably thrown some of the input away. Which failure you
prefer depends on whether your evidence is recent. That is a property of the
task, not of the architecture.

## 16. Connection to Previous Chapters

**Backwards.** {{ch:tf-complexity}}'s quadratic attention term is the second
half of {{eq:long-context-cost}}. Its $T > 6d$ crossover is where the
full-document option stops making sense. {{ch:llm-inference}}'s cache growth is
the other half. Its capacity planning reached the conclusion of
`long-context-versus-retrieval` from the cost side.
{{ch:tf-positional}} governs what happens beyond trained lengths.
{{ch:llm-hallucination}}'s extrinsic category is what a position failure
produces. {{ch:llm-prompt-lifecycle}}'s truncation is the failure it gets
confused with. {{ch:tf-scaled-dot-product}}'s softmax over $T$ positions is why
the effect deepens with length.

**Forwards.** {{part:11}} builds the retrieval this chapter argues for.
{{ch:emb-reranking}} produces the ranked list that {{eq:fold-ordering}}
reorders. {{part:12}} takes on the position limit as a design variable, and
{{ch:rag-failures}} lists it among the failures. {{part:23}} builds cache
eviction, which is where {{sec:15-advanced-concepts}}'s interaction lives.

## 17. Exercises

**Beginner**

1. What is the difference between supported and usable context length?
2. Why does a needle test make long-context ability look better than it is?
3. Where should the best retrieved passage go, and why?

**Intermediate**

4. Use {{eq:multi-fact-degradation}} to compute accuracy for 4 facts, when the
   accuracy per fact at the worst position is 0.85.
5. For $d = 4096$, at what context length does the attention term overtake the
   parameter term?
6. Apply {{eq:fold-ordering}} to six ranked passages and give the resulting
   order.

**Advanced**

7. Derive the best assignment in {{eq:position-ordering}} for a U-shaped $q$.
8. Explain why {{eq:u-shape}}'s depth grows with $T$, using the softmax over
   positions.
9. Design an evaluation that tells position bias apart from damage caused by
   extrapolation.

**Implementation**

10. Extend `needle-in-a-haystack` with several needles at chosen positions.
    Measure how often all of them are found, and compare with what
    {{eq:multi-fact-degradation}} predicts.
11. Implement absence detection: ask for a fact that is not present. Measure the
    false-positive rate (how often the model wrongly claims to find it) by
    position.
12. Implement the full check from `distinguishing-context-failures` and run it on
    logged production requests.
13. Measure the utility gain from {{eq:fold-ordering}} as the relevance decay
    rate changes. Find the point where reordering stops mattering.

**Reasoning**

14. Your model ignores instructions on long inputs and follows them on short
    ones. Diagnose the problem.
15. Argue when long context beats retrieval. Be specific about the request
    volume and document size at which your argument holds.

## 18. Interview Questions

**Beginner**

1. What is "lost in the middle"?
2. Does a 128k context window mean 128k of usable context?
3. How would you order retrieved passages?

**Intermediate**

4. Why does the position effect get worse with context length?
5. How do you tell a position failure apart from hallucination?
6. What does a needle test not measure?

**Senior**

7. Long context or retrieval for a 300-page manual? Walk through your reasoning.
8. How would you measure a model's usable context length?
9. What would you log so that context failures can be diagnosed?

**Systems**

10. Design a probe set that detects when usable length gets worse after a model
    update.
11. How would cache eviction interact with the position curve?

## 19. Research Questions

**Which cause produces the U?** Attention sinks, recency, and training
distribution all predict the same shape. Design an experiment that separates
them. For example, train on documents whose important parts are deliberately
moved to the middle, and see whether the curve follows.

**Is the position curve the same across tasks?** It has mostly been measured on
retrieval. Do aggregation and reasoning show the same shape, or a different one?
The answer decides whether {{eq:fold-ordering}} works beyond retrieval.

**Can eviction use the U for free capacity?** If the middle is under-used, it is
the cheapest region to throw out of the cache. Measure quality against eviction
policy. The result could be a large gain in concurrency at no cost in quality,
and nobody has mapped it out yet.

**How bad is absence detection?** Models are widely reported to be poor at
noticing that something is *not* in a long context, and this is barely measured.
Sweep it by position and length. This failure is more dangerous than a miss,
because it produces a confident denial.

## 20. Chapter Summary

**A supported context length is a claim about acceptance, not about use.**
{{cite:liu2023lost}} measured retrieval accuracy against position and found a
U-shape {{eq:u-shape}}. The model uses the beginning and end of a long context
well, and the middle badly. The dip gets deeper as the context grows. This
follows from attention being a softmax over $T$ positions: the share of
attention available to any one position falls as $T$ rises.

**So usable length is a different number from supported length**
{{eq:usable-context}}. It depends on the accuracy floor and the task. You can
measure it in an afternoon, and almost nobody does.

**Needle tests make the ability look much better than it is.** Finding one
distinctive string is the easiest long-context task there is. And
{{eq:multi-fact-degradation}} multiplies the chance per fact. At a
worst-position accuracy of 0.60, the model finds all five facts only 8% of the
time. That gap is the gap between benchmark results and real-world experience.

**Position is a design variable, and using it is free.**
{{eq:fold-ordering}} puts the best passages in the two premium positions and
buries the weakest in the middle. It is just a reordering of a list you already
have. Most systems join passages from most to least relevant, which puts the
middle-ranked passages exactly where the model reads worst.

**Long context is expensive in two separate ways, and you pay both on
everything you put there.** {{eq:long-context-cost}}'s quadratic attention term
dominates once $T > 6d$, and cache memory grows linearly. `long-context-versus-retrieval`
shows the full-document option being both more expensive *and* less accurate
than retrieving eight passages. That combination is unusual. Most engineering
choices trade one against the other.

Finally, the check this chapter exists for. Position failure, silent truncation,
and extrinsic hallucination all look the same: a confident wrong answer about a
document. You need three cheap log fields to separate them: **tokens intended
versus sent, whether the evidence was in the context at all, and where it
sat.** Without them, you apply one fix to three different problems, and it works
for only one.

## 21. Further Reading

{{cite:liu2023lost}} is the paper, and it is unusually clean. It changes one
thing in a controlled way and gets a clear result. Read §3 for the method. The
value is in how carefully it isolates position. Note also that the effect shows
up in every model tested, which is what makes it a general property rather than
one model's defect.

{{cite:su2021rope}} and {{cite:press2022alibi}}, from {{part:7}}, govern the
*other* kind of long-context damage: the kind beyond trained lengths. Reading
them alongside {{cite:liu2023lost}} is what lets you tell the two failures
apart.

{{cite:dao2022flash}} matters here because it made long contexts cheap enough to
reveal the position problem. Cheap attention is what started the era of
128k-token windows, and the question of quality only came afterwards.

**Where to go next:** {{ch:llm-routing}} is the last chapter of {{part:10}}. It
takes up the decision this chapter keeps pointing towards: when to send a
request to a different model, usually a cheaper one.
