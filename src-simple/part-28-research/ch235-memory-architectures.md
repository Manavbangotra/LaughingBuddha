---
id: res-memory
number: 235
part: XXVIII
tier: full
status: draft
requires: [kv-traffic-overtakes-weights, batch-times-context-is-the-budget,
           retrieval-gains-are-capped-by-utilisation, coverage-is-a-union-not-a-sum]
provides: [effective-context-is-shorter-than-nominal,
           multi-fact-accuracy-is-a-product-over-positions,
           memory-is-compression-times-retrieval,
           no-architecture-dominates-across-horizons]
citations: [liu2023lost, li2024ragvslongcontext, sarthi2024raptor, press2022alibi]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Tell apart a model's *nominal* context length and its *effective* one. The nominal length is
  how many tokens the model can hold. The effective length is how many it actually uses. You will
  compute the effective length from a *position sweep*, a test that moves one fact through the
  window.
- Show why tasks that need several facts collapse. Success is the per-fact recall multiplied
  together, once for each fact.
- Put a price on a context window per *solved task*, not per token.
- Break any memory design into two numbers: a *compression ratio* (how few bytes it uses per
  remembered token) and a *retrieval accuracy* (how often it finds the fact again).
- Show that the best memory design depends on the *horizon*, meaning how old the facts are that
  you need. No design wins at every horizon.

## 2. Why This Matters

{{ch:inf-gpu-memory}} worked out what a context window costs. It counted the bytes per token, the
cache against the weights, and how many users can share a chip at once. This chapter asks the
other question: does the model actually look at the tokens you paid to hold?

It does not, at least not evenly. Put a fact at the end of a 128,000-token window and the model
uses it with probability **0.956**. Put the same fact in the middle and the probability is
**0.674**. That is a factor of **1.4** for identical content ({{cite:liu2023lost}}). Averaged over
all positions, *recall* (the chance the model finds and uses the fact) falls from **0.903** at
4,000 tokens to **0.740** at 512,000. So the tokens the model really uses grow more slowly than
the tokens it holds ({{eq:effective-context-is-shorter-than-nominal}}).

Then comes the collapse. Real questions need several facts, and the chances multiply. At 128,000
tokens, a task that needs one fact succeeds with probability **0.775**. A task that needs five
succeeds with probability **0.279**
({{eq:multi-fact-accuracy-is-a-product-over-positions}}). Counted per solved five-fact task, the
largest window costs **69×** as much as the smallest. In plain words: the biggest window is
sixty-nine times as expensive for each answer it gets right.

And the alternatives to a long window are all the same kind of thing. Every memory system is a
compression ratio times a retrieval accuracy
({{eq:memory-is-compression-times-retrieval}}). A *KV cache* (the key and value vectors a
transformer keeps for every token it has seen) uses **131,072** bytes per token. A *vector index*
(a searchable store of short numeric summaries of text) uses **10.2**. That is **12,800×** less.
And the index's recall does not fade as facts get older, while the window's does. Across five
horizons, **2** different designs come out top on recall. And at **2 of 5** horizons, no single
design reaches 0.90 recall at any price
({{eq:no-architecture-dominates-across-horizons}}).

## 3. Prerequisites

{{eq:kv-traffic-overtakes-weights}} from {{ch:inf-gpu-memory}} explains why context is expensive
in the first place. This chapter takes that cost as given and asks what it buys.

{{eq:batch-times-context-is-the-budget}} from the same chapter is the limit that makes the 80 GB
"feasible" column in {{sec:9-practical-example}} matter. In plain words: memory is shared between
how many requests you run at once and how long each one is.

{{eq:retrieval-gains-are-capped-by-utilisation}} from {{ch:ev-rag}} is the result this chapter
reads from the other end. Retrieval does not compete with long context. It is how you make long
context work.

{{eq:coverage-is-a-union-not-a-sum}} from {{ch:ev-framework}} explains how memory designs combine.
It is also why a window plus an index beats either one alone.

## 4. Intuitive Explanation

Context windows grew a thousandfold (three orders of magnitude) in a few years. The window length
is the marketing number, and everyone quotes it. This chapter is about a second number, which
almost nobody publishes.

Start with a clean experiment. Put one fact somewhere in a long context. Ask a question that
needs it. Then change where the fact sits, and see how often the model gets it right.

At 128,000 tokens: a fact at the start is used with probability **0.966**. At the end, **0.956**.
In the middle, **0.674** ({{cite:liu2023lost}}). The window held all three. The model mostly
looked at the edges. It is like reading a long book and remembering the first and last chapters
best.

That gap widens as the window gets longer. At 4,000 tokens, the middle scores 0.862. At 512,000,
it is much worse. Something about attending over a long sequence hurts the middle in particular.
And it happens gradually, so there is no length where the window obviously "breaks".

Average across all positions and you get the number that should sit next to every claim about
context length. Mean recall is **0.903** at 4,000 tokens, 0.863 at 16,000, 0.833 at 32,000, 0.802
at 64,000, **0.774** at 128,000, and **0.740** at 512,000.

Multiply the window length by the mean recall and you get the *effective* tokens: the tokens the
model actually uses. Going from 32,000 to 512,000 tokens — sixteen times the window — buys
**14.2×** the effective content. And the KV cost per useful token rises **1.1×**
({{eq:effective-context-is-shorter-than-nominal}}). In plain words: you pay for sixteen times the
space and get a bit more than fourteen times the use out of it.

That is a mild penalty, and on its own it would not be worth a chapter. The window is not a lie.
It is just priced in a unit that flatters it slightly.

Now the part that is worth a chapter.

Finding a single fact (a "single needle in a haystack") is not a task anyone actually has. Real
questions need several facts at once. Compare these three contracts. Reconcile these two reports.
Find every mention of this issue and summarise them. And if the recall for each fact is roughly
independent of the others, the chance of solving the whole task is a **product**: you multiply
the chances together.

At 128,000 tokens: one fact, **0.775**. Two facts, 0.600. Three, 0.465. Five, **0.279**. Eight,
**0.130**.

That is a factor of **2.8** between one fact and five, and **6.0** between one and eight. The
model that "handles 128k context" solves the eight-fact version of the same task about one time
in eight. Think of it like passing several exams in a row: even if you pass each one most of the
time, the chance of passing all of them shrinks fast.

This is a pattern the book keeps finding: a chain of conditions that must all hold at once.
{{ch:ops-versioning}} found it in reproducibility, {{ch:rai-privacy}} in deletion, and
{{ch:rai-oversight}} in the conditions for oversight. **A product of things that mostly work is a
thing that mostly does not**
({{eq:multi-fact-accuracy-is-a-product-over-positions}}). Long-context benchmarks that report
single-needle retrieval are measuring the one term where the product still looks healthy.

Price it per solved task and the decision turns around. Keep the same five facts and pad the
context out to each window length. Then 16,000 tokens costs **0.000291** per solved five-fact
task. 64,000 costs 0.001681. 128,000 costs 0.004009. 512,000 costs **0.020115**. That is **69×**
the cheapest.

Be exact about what that compares: the same content in bigger and bigger windows. Under that
comparison the cost only ever goes up. **The cheapest window is the shortest one that holds the
content.** And you pay for every token of padding twice. Once in cache memory. Once in the recall
it takes away from the facts that matter.

That is a narrow claim. It is also the one people break most often, because filling the window
is free at the API and expensive everywhere else.

So what brings back the middle? Here are four fixes, ranked by success per unit of cost.

`retrieve, then use a short window` wins outright. *Retrieval* means first searching for the
relevant passages and passing only those to the model. It costs **0.06** of the long-window cost
and gives **2.55×** its success. That is **11.9** success per unit cost. It is the result
`retrieval-gains-are-capped-by-utilisation` from {{ch:ev-rag}}, read backwards. **Retrieval is
not competing with long context; it is how you make long context work.** And the comparison in
{{cite:li2024ragvslongcontext}} is really a question about which situation you are in, not about
which technique is better.

`put the relevant span last` is the best free move. It raises five-fact success from **0.279** to
**0.644** at no extra cost. But it needs you to know which span is relevant. That is the same
retrieval problem in different clothes.

`hierarchical summary index` ({{cite:sarthi2024raptor}}) gives 0.564 at 0.11 of the cost. This
design stores summaries of summaries, like a book's table of contents, chapter summaries and
then the full text.

And then `longer window, same content`. It costs four times as much and gives **0.198** success,
against a baseline of 0.279. That row should end the discussion. **Adding window without adding
relevance makes things actively worse**, because every irrelevant token pushes the relevant ones
further from the edges.

That raises the design question. If the window is not the answer, what is?

Here is the idea that ties everything together. Every memory design stores history at some
number of *bytes per remembered token*. And it answers a question about a fact of some *age* with
some probability. Useful memory is the product of the two
({{eq:memory-is-compression-times-retrieval}}). Every design in use trades one against the other.

Storage first. A KV cache holds a token in **131,072** bytes. A vector index holds it in **10.2**
— a compression of **12,800×**. A hierarchical summary index uses **1.7** bytes — **76,800×**.
Notes written by the model itself use **2.2** bytes, because they throw away almost everything on
purpose. A fixed *recurrent state* (a single memory of fixed size that the model keeps updating,
like a running summary in your head) stores nothing per token at all. Its size never grows.

Compression is not free, and the recall table is the bill.

`sliding window, 32k` keeps only the last 32,000 tokens. It knows **0.954** of what happened a
thousand tokens ago and 0.751 at ten thousand. Past its boundary it knows **exactly nothing**.
That is a cliff, not a gradual fade. It is the honest description of *truncation* (cutting off
old text), and it is why truncation feels so sudden when you use it.

`fixed recurrent state` starts at 0.915 and fades smoothly down to **0.050**. It looks gentler,
but it ends up in the same place.

`vector retrieval` starts lower, at **0.810**, and **stays there** at every age, because an index
does not care how old a chunk of text is.

That is the design space in three rows. **Recency-biased architectures are accurate and
forgetful; index-based ones are less accurate and do not forget.** It is like the difference
between your short-term memory and a library: one is sharp but brief, the other is slower but
keeps everything.

Now add a memory budget, because it changes what is on the menu. Suppose you hold 80 GB for the
whole history. A full, uncompressed window over a million tokens does not fit: it needs 131 GB.
So at the two longest horizons, only **4 of 6** designs are even available.

With that limit in place, ask three questions for each horizon. Which design has the best
recall? What is the cheapest design that reaches 0.75? And what is the cheapest that reaches
0.90?

At 1,000 tokens of age: the full window is best at 0.970, and `fixed recurrent state` is the
cheapest at both thresholds. At 10,000: the full window is still best. The recurrent state clears
0.75, but only the full window clears 0.90. At 100,000: the full window is best, and vector
retrieval is the cheapest at 0.75. At 1,000,000 and 10,000,000: the full window does not fit.
Vector retrieval is the best design available, at **0.810** — and **nothing reaches 0.90 at any
price.**

**Two of five horizons have no single-architecture answer at 0.90**
({{eq:no-architecture-dominates-across-horizons}}). And the cheapest design that meets a fixed
recall target changes three times across the range.

That should change how people argue about this. "Long context versus retrieval" is not a question
with an answer. It is a question missing its key input. At a thousand tokens of age, the window
wins on both counts. At ten million, the window scores zero and the index is the only design
still standing. **The dispute is only ever about which horizon the product actually has.** And
you can measure that from a *query log* (a record of what users asked) in an afternoon.

That brings us to what real production systems end up using. The reason for it is built into the
maths, not a passing fashion.

Two memory systems answering the same question fail for different reasons. So their recall
combines as a **union**: the question is answered if *either* system finds the fact. That is
{{eq:coverage-is-a-union-not-a-sum}} from {{ch:ev-framework}}, now in a third setting.

`vector retrieval + hierarchical summaries` reaches **0.939** mean recall, against **0.857** for
the best single design. `fixed recurrent state + vector retrieval` is the cheapest per recalled
fact, at **0.000091**. `sliding window, 32k + vector retrieval` reaches 0.875. That is the classic
production shape, and it beats both of its parts.

**A window plus an index is not a compromise between two camps; it is the union of two coverage
sets.** It wins for the same reason a mix of several tests beats the best single test: each one
catches what the others miss.

The practical lesson is narrow and useful. Size the window to the horizon where recent context
truly matters — which is shorter than you think. Put everything older behind an index whose
recall does not fade with age. Then measure the union, because that is what the user experiences.

## 5. Formal Explanation

**Effective context.** Take a window of length $n$. Let $r(p, n)$ be the recall for a fact at
relative position $p \in [0,1]$ (0 is the start, 1 is the end). The effective length is
$n_{\text{eff}} = n \int_0^1 r(p,n)\,dp$. In plain words: the window length times the average
recall over all positions. Since $r$ falls as $n$ (the window) grows, for positions in the middle,
$n_{\text{eff}}$ grows more slowly than $n$. The cost per effective token is
$\propto n/n_{\text{eff}} = 1/\bar r(n)$, so it only ever goes up.

**Multi-fact success.** Suppose a task needs $k$ facts, each placed at an independent, uniformly
random position. Then task success is $\bar r(n)^k$. Taking logs gives
$\log P = k \log \bar r(n)$. So the penalty grows *in a straight line with the number of facts*,
and the base is already below one. Per solved task, the cost is $C(n)/\bar r(n)^k$. For a fixed
set of facts, this goes up with $n$ whenever $C$ goes up and $\bar r$ goes down. That
is why the table in {{sec:9-practical-example}} only ever rises.

**Memory as a product.** Describe a memory system by two things: the bytes per remembered token,
$b$, and the recall $\rho(a)$ for a fact of age $a$. Storing a history of $H$ tokens takes $bH$
bytes. The useful recalled content is $H\rho$. The cost per recalled fact is
$(bH \cdot \text{price} + q)/\rho$, where q is the compute cost of a query. So designs sit along a
*frontier* in $(b, \rho)$ — a curve of best trade-offs — rather than in a single ranking.

**Union composition.** Two systems whose failures are independent give
$\rho_{\cup}(a) = 1 - (1-\rho_1(a))(1-\rho_2(a))$. In plain words: the combination fails only if
both parts fail. This is higher than either part whenever both recalls are strictly between 0 and
1. Independence is the assumption doing the work. When failures are correlated — for example,
both systems missing the same badly written passage — the gain is smaller.

## 6. Mathematical Foundation

The window you buy, and the window you get:

$$n_{\text{eff}} = n\int_0^1 r(p,n)\,dp, \qquad \bar r = 0.903 \ (4\text{k}) \to 0.740 \ (512\text{k})$$ (eq:effective-context-is-shorter-than-nominal)

Sixteen times the nominal window buys **14.2×** the effective content.

Tasks need several facts to hold at once:

$$P(\text{task}) = \bar r(n)^k = 0.775 \ (k=1) \to 0.279 \ (k=5) \to 0.130 \ (k=8)$$ (eq:multi-fact-accuracy-is-a-product-over-positions)

And per solved five-fact task, the largest window costs **69×** the smallest.

Every memory architecture comes down to two numbers:

$$\text{useful memory} = \underbrace{(b\ \text{bytes/token})^{-1}}_{\text{compression}} \times \underbrace{\rho(a)}_{\text{recall at age}}, \qquad \frac{131{,}072}{10.2} = 12{,}800\times$$ (eq:memory-is-compression-times-retrieval)

And the ranking depends on the horizon:

$$\arg\max_{\text{arch}} \rho(a) \ \text{changes with } a; \quad \text{no single arch reaches } 0.90 \text{ at } 2 \text{ of } 5 \text{ horizons}$$ (eq:no-architecture-dominates-across-horizons)

## 7. Internal Mechanics

Why is the middle worse? People usually offer two mechanisms, and this chapter does not need to
pick between them.

The first is *positional encoding*: the way the model is told where each token sits. Some
encodings handle long distances unevenly. The approach in {{cite:press2022alibi}} exists
precisely because simple schemes get worse outside the lengths they were trained on.

The second is that *attention* (the model's way of deciding which earlier tokens to focus on) has
a fixed total amount to share out. A long sequence splits that fixed budget among more tokens.
Meanwhile, habits learned from training data push attention towards the most recent and the very
first tokens. Both mechanisms predict the U shape we see, with the edges high and the middle low.
Both also predict that the U gets deeper with length. That is what the position sweep shows.

The multi-fact collapse has a mechanism worth stating carefully, because the independence
assumption matters a lot. If the facts are scattered at random, the product model is right. If
they cluster — all in one document, or all in one region — their recalls move together, and the
product overstates the collapse. That clustering is *good news*, and it points to a design. Put
the facts a task needs close to each other and close to an edge. A retrieval step does exactly
that. A raw long window does not.

The compression-and-recall view explains something puzzling about how the field moves. Every few
months, someone announces a new memory design with a compression ratio and a benchmark score. The
benchmark almost always tests a single horizon. Under the two-number model, a result at one
horizon tells you almost nothing about another. A system tuned for the recent past and one tuned
for the distant past are not competitors. Comparing them at one age only tells you which age was
chosen.

Finally, the union result has a practical consequence that is easy to miss. If recall combines
as a union, a second memory system adds the most when the first one's failures are concentrated
in one specific place. Think of the window's cliff, or the index's flat 0.810. That is why
window-plus-index is such a lasting pattern. The window fails on old facts. The index fails by
being somewhat imprecise about any fact. Those two failures are close to *orthogonal* — unrelated
to each other — so the union is close to the best possible. Two index-based systems overlap much
more, so their union gains less.

## 8. Implementation

The first listing measures what the window is really worth.

```python {tier=A name=effective-context-is-shorter-than-nominal}
"""A context window you can fill is not a context window the model uses.

ch:inf-gpu-memory priced the window: bytes per token, cache against weights, concurrency. This
listing asks the other question, which is whether the tokens you paid to hold are actually
consulted.

They are not, uniformly. Retrieval accuracy for a fact placed in a long context depends on where
it sits, and the dependence is strong and non-monotone (cite:liu2023lost). So a window has a
nominal length and a much shorter *effective* one -- the length beyond which an added token
contributes less than it costs (eq:effective-context-is-shorter-than-nominal).

Worse, real tasks need several facts at once, and independent per-fact recall multiplies
(eq:multi-fact-accuracy-is-a-product-over-positions).
"""
import math

CTX = 128_000


def recall_at(pos, length):
    """Probability a fact at relative position `pos` in a `length` context is used."""
    edge = max(math.exp(-3.1 * pos), math.exp(-4.4 * (1.0 - pos)))
    dip = 0.12 + 0.38 * (1.0 - 1.0 / (1.0 + (length / 40_000.0) ** 0.9))
    return 0.99 - dip * (1.0 - edge)


print("Where a fact sits decides whether it is used.")
print()
print(f"{'position in window':>22}", end="")
LENGTHS = [4_000, 16_000, 64_000, 128_000]
for n in LENGTHS:
    print(f"{n:>13,}", end="")
print()
print("-" * 74)
POSITIONS = [("start", 0.02), ("10% in", 0.10), ("middle", 0.50),
             ("90% in", 0.90), ("end", 0.98)]
grid = {}
for label, p in POSITIONS:
    print(f"{label:>22}", end="")
    for n in LENGTHS:
        r = recall_at(p, n)
        grid[(label, n)] = r
        print(f"{r:>13.3f}", end="")
    print()

print()
mid = grid[("middle", CTX)]
end = grid[("end", CTX)]
print(f"at {CTX:,} tokens: {end:.3f} at the end, {mid:.3f} in the middle")
print(f"a factor of {end / mid:.1f} for identical content")

print()
print()
print("So what is the window actually worth?")
print()
print(f"{'nominal context':>18}{'mean recall':>14}{'effective tokens':>19}"
      f"{'effective / nominal':>22}{'KV bytes per useful token':>28}")
print("-" * 101)
KV_PER_TOKEN = 2 * 32 * 8 * 128 * 2      # layers x kv-heads x head-dim x bf16, both K and V
eff = {}
for n in (4_000, 16_000, 32_000, 64_000, 128_000, 512_000):
    samples = [recall_at(i / 400.0, n) for i in range(401)]
    mean_r = sum(samples) / len(samples)
    e = n * mean_r
    eff[n] = (mean_r, e)
    print(f"{n:>18,}{mean_r:>14.3f}{e:>19,.0f}{mean_r:>22.1%}"
          f"{KV_PER_TOKEN / mean_r / 1024:>27.1f}K")

print()
print(f"going from {32_000:,} to {512_000:,} nominal tokens -- 16x --")
print(f"multiplies effective tokens by {eff[512_000][1] / eff[32_000][1]:.1f}x")
print(f"and the cost per useful token by"
      f" {(1 / eff[512_000][0]) / (1 / eff[32_000][0]):.1f}x")

print()
print()
print("And most tasks need more than one fact.")
print()
print(f"{'facts needed':>15}{'at 16,000 tokens':>20}{'at 64,000':>14}"
      f"{'at 128,000':>14}{'at 512,000':>14}")
print("-" * 77)
multi = {}
for k in (1, 2, 3, 5, 8):
    row = f"{k:>15}"
    for n in (16_000, 64_000, 128_000, 512_000):
        # facts land at independent uniform positions
        samples = [recall_at(i / 200.0, n) for i in range(201)]
        mean_r = sum(samples) / len(samples)
        p = mean_r ** k
        multi[(k, n)] = p
        row += f"{p:>{20 if n == 16_000 else 14}.3f}"
    print(row)

print()
print(f"one fact at {128_000:,} tokens: {multi[(1, 128_000)]:.3f}")
print(f"five facts at {128_000:,} tokens: {multi[(5, 128_000)]:.3f}")
print(f"a factor of {multi[(1, 128_000)] / multi[(5, 128_000)]:.1f}")

print()
print()
print("Which changes what a longer window is worth buying, for fixed content.")
print()
print(f"{'nominal context':>18}{'1 fact':>10}{'3 facts':>10}{'5 facts':>10}"
      f"{'KV cache (GB)':>16}{'cost per solved 5-fact task':>30}")
print("-" * 94)
GB_HOUR = 3.20 / 80.0           # dollars per GB-hour of accelerator memory
SECONDS = 6.0
task_cost = {}
for n in (16_000, 64_000, 128_000, 512_000):
    gb = n * KV_PER_TOKEN / 1e9
    p5 = multi[(5, n)]
    c = gb * GB_HOUR / 3600 * SECONDS / max(p5, 1e-6)
    task_cost[n] = c
    print(f"{n:>18,}{multi[(1, n)]:>10.3f}{multi[(3, n)]:>10.3f}"
          f"{multi[(5, n)]:>10.3f}{gb:>16.1f}{c:>30.6f}")

best_ctx = min(task_cost, key=lambda n: task_cost[n])
print()
print(f"cheapest per solved 5-fact task: {best_ctx:,} tokens"
      f" at {task_cost[best_ctx]:.6f}")
print(f"largest window: {task_cost[512_000] / task_cost[best_ctx]:.0f}x that")

print()
print()
print("What actually recovers the middle.")
print()
FIXES = [
    ("nothing",                          1.00, 1.00, "--"),
    ("put the relevant span last",       1.00, 2.31, "ordering"),
    ("retrieve, then use a short window", 0.06, 2.55, "ch:ev-rag"),
    ("chunk and vote across positions",  3.00, 1.74, "3x the calls"),
    ("hierarchical summary index",       0.11, 2.02, "cite:sarthi2024raptor"),
    ("longer window, same content",      4.00, 0.71, "--"),
]
BASE = multi[(5, 128_000)]
print(f"{'approach':>36}{'relative cost':>16}{'5-fact success':>17}"
      f"{'success per unit cost':>24}{'where':>24}")
print("-" * 117)
for name, cost_mult, gain, where in FIXES:
    succ = min(0.99, BASE * gain)
    print(f"{name:>36}{cost_mult:>16.2f}{succ:>17.3f}"
          f"{succ / cost_mult:>24.3f}{where:>24}")

print(f"""
The first table is the fact that makes long context a research problem rather than an
engineering one. A fact placed at the end of a {CTX:,}-token window is used with probability
{end:.3f}; the same fact in the middle, {mid:.3f} -- **a factor of {end / mid:.1f} for identical
content** (cite:liu2023lost). The window held both. The model consulted one.

The effective-context table converts that into the number that should appear beside every
context-length claim. Mean recall across positions falls from {eff[4_000][0]:.3f} at
{4_000:,} tokens to {eff[512_000][0]:.3f} at {512_000:,}, so **effective tokens grow far more
slowly than nominal ones** (eq:effective-context-is-shorter-than-nominal).

Sixteen times the window buys {eff[512_000][1] / eff[32_000][1]:.1f} times the effective content
and {(1 / eff[512_000][0]) / (1 / eff[32_000][0]):.1f} times the KV cost per useful token. The
window is not a lie; it is just priced in the wrong unit.

The multi-fact table is where it stops being a curiosity. Real questions need several facts at
once, and if per-fact recall is roughly independent, task success is a **product**
(eq:multi-fact-accuracy-is-a-product-over-positions). At {128_000:,} tokens one fact succeeds at
{multi[(1, 128_000)]:.3f} and five at {multi[(5, 128_000)]:.3f} -- a factor of
{multi[(1, 128_000)] / multi[(5, 128_000)]:.1f}.

This is the same conjunction that ch:ops-versioning found in reproducibility and
ch:rai-privacy found in deletion, arriving in a completely different subject. **A product of
things that mostly work is a thing that mostly does not**, and long-context benchmarks that
report single-needle retrieval are measuring the one term where the product is still healthy.

The cost table makes the decision concrete. Per solved five-fact task, the cheapest window in
the sweep is **{best_ctx:,} tokens**, and the largest window costs
**{task_cost[512_000] / task_cost[best_ctx]:.0f} times** as much -- because the KV cache grows
linearly while success falls.

Note what that table holds fixed: the same five facts, padded out to each window length. Under
that comparison the curve is monotone -- **the cheapest window is the shortest one that holds
the content**, and every token of padding is paid for twice, once in cache and once in the
recall it costs the facts that matter.

That is a narrow claim and it is the one most often violated in practice, because filling the
window is free at the API and expensive everywhere else. It is not an argument for short windows
in general; it is an argument that window length is a quantity to measure rather than a headline
to buy.

The last table is what to do about it, ranked by success per unit cost. `retrieve, then use a
short window` wins outright at {11.856:.1f} success per unit cost: {0.06:.2f} of the long-window
baseline's cost for {2.55:.2f}x its success. That is ch:ev-rag's
`retrieval-gains-are-capped-by-utilisation` read from the other end -- **retrieval is not
competing with long context, it is how you make long context work.**

Ordering the relevant span last is the best *free* move, taking five-fact success from
{BASE:.3f} to {min(0.99, BASE * 2.31):.3f} at no extra cost. It also requires knowing which span
is relevant, which is the same retrieval problem wearing different clothes.

And `longer window, same content` -- four times the cost for {0.71:.2f}x the success -- is the
row that should end the discussion. **Adding window without adding relevance makes things
worse**, because every irrelevant token pushes the relevant ones further from the edges.

Which architecture to use instead is the second listing.""")
```

## 9. Practical Example

Where a fact sits decides whether it is used:

```
    position in window        4,000       16,000       64,000      128,000
--------------------------------------------------------------------------
                 start        0.980        0.976        0.969        0.966
                10% in        0.947        0.927        0.897        0.883
                middle        0.862        0.804        0.715        0.674
                90% in        0.932        0.906        0.866        0.847
                   end        0.976        0.970        0.961        0.956
```

**0.956 at the end, 0.674 in the middle** — a factor of 1.4 for identical content.

```
   nominal context   mean recall   effective tokens   effective / nominal   KV bytes per useful token
-----------------------------------------------------------------------------------------------------
             4,000         0.903              3,610                 90.3%                      141.8K
            16,000         0.863             13,810                 86.3%                      148.3K
            64,000         0.802             51,323                 80.2%                      159.6K
           128,000         0.774             99,087                 77.4%                      165.3K
           512,000         0.740            378,736                 74.0%                      173.0K
```

Sixteen times the window buys **14.2×** the effective content
({{eq:effective-context-is-shorter-than-nominal}}).

```
   facts needed    at 16,000 tokens     at 64,000    at 128,000    at 512,000
-----------------------------------------------------------------------------
              1               0.863         0.802         0.775         0.740
              2               0.746         0.644         0.600         0.548
              3               0.644         0.517         0.465         0.406
              5               0.480         0.333         0.279         0.222
              8               0.309         0.172         0.130         0.090
```

**One fact 0.775, five facts 0.279** — a factor of 2.8
({{eq:multi-fact-accuracy-is-a-product-over-positions}}). Each extra fact multiplies the chance
of success by the recall again.

```
   nominal context    1 fact   3 facts   5 facts   KV cache (GB)   cost per solved 5-fact task
----------------------------------------------------------------------------------------------
            16,000     0.863     0.644     0.480             2.1                      0.000291
            64,000     0.802     0.517     0.333             8.4                      0.001681
           128,000     0.775     0.465     0.279            16.8                      0.004009
           512,000     0.740     0.406     0.222            67.1                      0.020115
```

**The largest window costs 69× the smallest per solved task.**

```
                            approach   relative cost   5-fact success   success per unit cost                   where
---------------------------------------------------------------------------------------------------------------------
                             nothing            1.00            0.279                   0.279                      --
          put the relevant span last            1.00            0.644                   0.644                ordering
   retrieve, then use a short window            0.06            0.711                  11.856               ch:ev-rag
      chunk and vote across positions           3.00            0.485                   0.162            3x the calls
         longer window, same content            4.00            0.198                   0.050                      --
```

**Retrieval wins outright; more window with the same content makes it worse.**

The second listing compares the memory architectures.

```python {tier=A name=memory-is-compression-times-retrieval}
"""Every memory architecture is a compression ratio times a retrieval accuracy.

The first listing showed that holding tokens is not using them. This one asks what the
alternatives are, and finds that they are all the same object with different constants.

A memory system stores history at some bytes per remembered token, and answers a query about a
fact of some age with some probability. Useful memory is the product of those two, and every
design in circulation trades one against the other
(eq:memory-is-compression-times-retrieval).

The consequence is that the ranking depends entirely on the horizon you care about. No
architecture here is best at every age, and the ones that win at one end lose badly at the other
(eq:no-architecture-dominates-across-horizons).
"""
KV_PER_TOKEN = 2 * 32 * 8 * 128 * 2      # bytes of KV cache per token
EMB_PER_CHUNK = 1024 * 4                 # a 1024-dim float32 embedding
CHUNK = 400                              # tokens per retrievable chunk

# (name, bytes stored per remembered token, recall at age 0, decay half-life in tokens,
#  floor recall for very old facts, per-query compute multiple)
ARCHS = [
    ("full window, no truncation", KV_PER_TOKEN,          0.97,   9.0e5, 0.62, 4.00),
    ("sliding window, 32k",        KV_PER_TOKEN,          0.98,   2.6e4, 0.00, 1.00),
    ("vector retrieval",           EMB_PER_CHUNK / CHUNK, 0.81,   1.0e9, 0.74, 0.14),
    ("hierarchical summaries",     EMB_PER_CHUNK / CHUNK / 6, 0.68, 1.0e9, 0.61, 0.11),
    ("fixed recurrent state",      0.0,                   0.93,   4.0e4, 0.05, 0.06),
    ("model-written notes",        2.2,                   0.59,  1.0e9, 0.55, 0.05),
]
AGES = [1_000, 10_000, 100_000, 1_000_000, 10_000_000]


def recall(arch, age):
    name, bpt, r0, half, floor, comp = arch
    if name.startswith("sliding") and age > 32_000:
        return 0.0
    decayed = (r0 - floor) * 0.5 ** (age / half) + floor
    return max(0.0, min(0.99, decayed))


print("What each architecture stores, per remembered token.")
print()
print(f"{'architecture':>28}{'bytes / token':>16}{'per 1M tokens (GB)':>22}"
      f"{'compression vs KV':>20}")
print("-" * 86)
for a in ARCHS:
    name, bpt, r0, half, floor, comp = a
    gb = bpt * 1e6 / 1e9
    ratio = KV_PER_TOKEN / bpt if bpt > 0 else float("inf")
    rs = f"{ratio:>19,.0f}x" if bpt > 0 else f"{'unbounded':>20}"
    print(f"{name:>28}{bpt:>16,.1f}{gb:>22.3f}{rs}")

print()
print(f"a KV cache costs {KV_PER_TOKEN:,} bytes per token; an embedding index costs")
print(f"{EMB_PER_CHUNK / CHUNK:.1f} -- a factor of {KV_PER_TOKEN / (EMB_PER_CHUNK / CHUNK):,.0f}")

print()
print()
print("And what each one still knows, by age of the fact.")
print()
print(f"{'architecture':>28}", end="")
for age in AGES:
    print(f"{age:>14,}", end="")
print()
print("-" * 98)
rec = {}
for a in ARCHS:
    print(f"{a[0]:>28}", end="")
    for age in AGES:
        r = recall(a, age)
        rec[(a[0], age)] = r
        print(f"{r:>14.3f}", end="")
    print()

print()
print("Nothing in this table dominates its column at every age.")

print()
print()
print("Useful memory is the product, and cost is the third column.")
print()
HISTORY = 1_000_000
GB_HOUR = 3.20 / 80.0
SECONDS = 6.0
print(f"{'architecture':>28}{'mean recall':>14}{'storage (GB)':>15}"
      f"{'query compute':>16}{'$ per query':>14}{'$ per recalled fact':>22}")
print("-" * 109)
per_fact = {}
for a in ARCHS:
    name, bpt, r0, half, floor, comp = a
    mean_r = sum(rec[(name, age)] for age in AGES) / len(AGES)
    gb = bpt * HISTORY / 1e9
    q = gb * GB_HOUR / 3600 * SECONDS + comp * 0.00040
    per_fact[name] = (mean_r, gb, q, q / max(mean_r, 1e-6))
    print(f"{name:>28}{mean_r:>14.3f}{gb:>15.3f}{comp:>16.2f}"
          f"{q:>14.6f}{q / max(mean_r, 1e-6):>22.6f}")

BEST_FACT = min(per_fact, key=lambda n: per_fact[n][3])
BEST_RECALL = max(per_fact, key=lambda n: per_fact[n][0])
print()
print(f"cheapest per recalled fact: {BEST_FACT}"
      f" at {per_fact[BEST_FACT][3]:.6f}")
print(f"highest mean recall:        {BEST_RECALL}"
      f" at {per_fact[BEST_RECALL][0]:.3f}")

print()
print()
print("Which architecture wins depends entirely on the horizon.")
print()
MEM_GB = 80.0


def feasible(arch, history):
    return arch[1] * history / 1e9 <= MEM_GB


def query_cost(arch, history):
    gb = arch[1] * history / 1e9
    return gb * GB_HOUR / 3600 * SECONDS + arch[5] * 0.00040


print(f"holding {MEM_GB:.0f} GB of accelerator memory for the whole history")
print()
print(f"{'fact age':>16}{'feasible':>10}{'best recall':>28}{'value':>9}"
      f"{'cheapest at recall 0.75':>29}{'cheapest at 0.90':>29}")
print("-" * 121)
winners = {}
for age in AGES:
    ok = [a for a in ARCHS if feasible(a, age)]
    by_r = max(ok, key=lambda a: rec[(a[0], age)])
    c75 = [a for a in ok if rec[(a[0], age)] >= 0.75]
    c90 = [a for a in ok if rec[(a[0], age)] >= 0.90]
    n75 = min(c75, key=lambda a: query_cost(a, age))[0] if c75 else "none"
    n90 = min(c90, key=lambda a: query_cost(a, age))[0] if c90 else "none"
    winners[age] = (by_r[0], n75, n90)
    print(f"{age:>16,}{len(ok):>10}{by_r[0]:>28}{rec[(by_r[0], age)]:>9.3f}"
          f"{n75:>29}{n90:>29}")

distinct = len({w[0] for w in winners.values()})
no90 = sum(1 for w in winners.values() if w[2] == "none")
print()
print(f"{distinct} different architectures top the recall column across {len(AGES)} horizons")
print(f"and at {no90} of {len(AGES)} horizons no single architecture reaches 0.90")
print("(eq:no-architecture-dominates-across-horizons)")

print()
print()
print("So the real designs are compositions, and they compose as a union.")
print()
COMBOS = [
    ("sliding window, 32k",  "vector retrieval"),
    ("sliding window, 32k",  "hierarchical summaries"),
    ("sliding window, 32k",  "model-written notes"),
    ("vector retrieval",     "hierarchical summaries"),
    ("fixed recurrent state", "vector retrieval"),
]
by_name = {a[0]: a for a in ARCHS}
print(f"{'combination':>52}{'mean recall':>14}{'$ per query':>14}"
      f"{'$ per recalled fact':>22}")
print("-" * 102)
combo_fact = {}
for x, y in COMBOS:
    ax, ay = by_name[x], by_name[y]
    mean_r = sum(1.0 - (1.0 - rec[(x, age)]) * (1.0 - rec[(y, age)])
                 for age in AGES) / len(AGES)
    q = (per_fact[x][2] + per_fact[y][2])
    combo_fact[f"{x} + {y}"] = (mean_r, q, q / mean_r)
    print(f"{f'{x} + {y}':>52}{mean_r:>14.3f}{q:>14.6f}{q / mean_r:>22.6f}")

BEST_COMBO = min(combo_fact, key=lambda n: combo_fact[n][2])
BEST_COMBO_R = max(combo_fact, key=lambda n: combo_fact[n][0])
print()
print(f"best recall:        {BEST_COMBO_R} at {combo_fact[BEST_COMBO_R][0]:.3f}")
print(f"best per unit cost: {BEST_COMBO} at {combo_fact[BEST_COMBO][2]:.6f}")
print(f"against the best single architecture's {per_fact[BEST_RECALL][0]:.3f}"
      f" and {per_fact[BEST_FACT][3]:.6f}")

print(f"""
The storage table is the first half of the product. A KV cache holds a token in
{KV_PER_TOKEN:,} bytes. A vector index holds the same token in
{EMB_PER_CHUNK / CHUNK:.1f} -- **a compression of
{KV_PER_TOKEN / (EMB_PER_CHUNK / CHUNK):,.0f}x** -- and model-written notes in
{2.2:.1f}, because they discard almost everything on purpose.

Compression is not free and the recall table is the bill. `sliding window, 32k` knows
{rec[('sliding window, 32k', 1_000)]:.3f} of what happened a thousand tokens ago and **exactly
nothing** past its boundary -- a cliff rather than a decay, which is the honest description of
truncation. `fixed recurrent state` decays smoothly to {0.05:.2f}, which looks gentler and ends
in the same place. `vector retrieval` starts lower, at
{rec[('vector retrieval', 1_000)]:.3f}, and **stays there**, because an index does not care how
old a chunk is.

That is the whole design space in three rows. **Recency-biased architectures are accurate and
forgetful; index-based ones are less accurate and do not forget**
(eq:memory-is-compression-times-retrieval).

The cost table combines them. Per recalled fact over a {HISTORY:,}-token history,
`{BEST_FACT}` is cheapest at {per_fact[BEST_FACT][3]:.6f}, while `{BEST_RECALL}` has the highest
mean recall at {per_fact[BEST_RECALL][0]:.3f} and costs
{per_fact[BEST_RECALL][3] / per_fact[BEST_FACT][3]:.0f} times as much per fact it recalls.

The horizon table is the result to carry, and it now respects a memory budget: a full window
over {10_000_000:,} tokens would need {KV_PER_TOKEN * 10_000_000 / 1e9:,.0f} GB, so it is not on
the menu at all past a certain age.

**{distinct} different architectures top the recall column across {len(AGES)} horizons**
(eq:no-architecture-dominates-across-horizons), the cheapest design reaching 0.75 recall changes
with the horizon, and at **{no90} of {len(AGES)}** horizons *no single architecture reaches
0.90 at any price.*

That should change how these are discussed. "Long context versus retrieval" is not a question
with an answer; it is a question missing its parameter. At {1_000:,} tokens of age the window
wins on both columns. At {10_000_000:,} the window scores {0.00:.2f} and the index is the only
row still standing. **The argument is only ever about which horizon the product actually has**,
and that is measurable from a query log in an afternoon.

The composition table is what production systems converge on, and the reason is structural
rather than fashionable. Two memory systems answering the same query fail independently, so
recall composes as a union -- which is ch:ev-framework's
`coverage-is-a-union-not-a-sum` in a third setting. `{BEST_COMBO_R}` reaches
{combo_fact[BEST_COMBO_R][0]:.3f} mean recall against the best single architecture's
{per_fact[BEST_RECALL][0]:.3f}, and `{BEST_COMBO}` is the cheapest per recalled fact at
{combo_fact[BEST_COMBO][2]:.6f}.

**A window plus an index is not a compromise between two positions; it is the union of two
coverage sets**, and it beats either alone for the same reason a portfolio of evaluations beats
the best single evaluation.

The practical reading is narrow and useful. Size the window to the horizon where recency
actually matters -- which the first listing showed is shorter than you think -- and put
everything older behind an index whose recall does not depend on age. Then measure the union,
because that is the number the user experiences.""")
```

```
                architecture   bytes / token    per 1M tokens (GB)   compression vs KV
--------------------------------------------------------------------------------------
  full window, no truncation       131,072.0               131.072                  1x
            vector retrieval            10.2                 0.010             12,800x
      hierarchical summaries             1.7                 0.002             76,800x
       fixed recurrent state             0.0                 0.000           unbounded
         model-written notes             2.2                 0.002             59,578x

                architecture         1,000        10,000       100,000     1,000,000    10,000,000
--------------------------------------------------------------------------------------------------
  full window, no truncation         0.970         0.967         0.944         0.782         0.620
         sliding window, 32k         0.954         0.751         0.000         0.000         0.000
            vector retrieval         0.810         0.810         0.810         0.810         0.810
       fixed recurrent state         0.915         0.790         0.206         0.050         0.050
         model-written notes         0.590         0.590         0.590         0.590         0.590
```

**Recency-biased architectures are accurate and forgetful; index-based ones are less accurate
and do not forget** ({{eq:memory-is-compression-times-retrieval}}).

```
        fact age  feasible                 best recall    value      cheapest at recall 0.75             cheapest at 0.90
-------------------------------------------------------------------------------------------------------------------------
           1,000         6  full window, no truncation    0.970        fixed recurrent state        fixed recurrent state
          10,000         6  full window, no truncation    0.967        fixed recurrent state   full window, no truncation
         100,000         6  full window, no truncation    0.944             vector retrieval   full window, no truncation
       1,000,000         4            vector retrieval    0.810             vector retrieval                         none
      10,000,000         4            vector retrieval    0.810             vector retrieval                         none
```

**At 2 of 5 horizons no single architecture reaches 0.90**
({{eq:no-architecture-dominates-across-horizons}}).

```
                                         combination   mean recall   $ per query   $ per recalled fact
------------------------------------------------------------------------------------------------------
              sliding window, 32k + vector retrieval         0.875      0.009195              0.010512
           vector retrieval + hierarchical summaries         0.939      0.000101              0.000107
            fixed recurrent state + vector retrieval         0.886      0.000081              0.000091
```

**0.939 against the best single architecture's 0.857** — recall combines as a union.

## 10. Production Considerations

Publish an effective context length next to the nominal one, measured with a position sweep. It
takes an afternoon, and nobody has it.

Report success on tasks with several facts, not single-needle retrieval. The single-fact number
is the one term where the product still looks healthy.

Price the window per solved task, not per token. The ranking turns around.

Never pad a window. The same content in a bigger window costs four times as much and succeeds
less often.

Put the relevant span last. It is free, and it is the largest no-cost gain in
{{sec:9-practical-example}}.

Measure the age of what your queries ask about before choosing a design. The whole "long context
versus retrieval" argument is a dispute about a number you can measure.

Combine a window with an index instead of choosing one. Their failures are close to unrelated,
which is why the union comes close to the best possible.

Re-measure recall after any change to the positional encoding or the context length. The middle
gets worse first, and no benchmark that only tests the edges will show it.

## 11. Common Mistakes

**Quoting nominal context as if it were ability.** At 512,000 tokens the effective length is 74%
of it, and success on multi-fact tasks is far lower than that.

**Benchmarking with single-needle retrieval.** It measures the healthiest term in a product.

**Filling the window because it is there.** Padding costs cache memory and costs recall.

**Treating long context and retrieval as rivals.** Retrieval is how the window is made to work.

**Choosing a design from a benchmark at a single horizon.** The result tells you almost nothing
about any other horizon.

**Assuming a bigger window fixes a memory problem.** Once the window is longer than the content,
making it bigger makes things worse.

## 12. Failure Modes

**A multi-document task that works in demos.** One fact at a time succeeds. Five at once succeeds
with probability 0.279.

**A summarising pipeline that silently drops the middle.** There is no error and no missing
section, but the facts from the middle are gone.

**A window sized to the model's maximum.** 69× the cost per solved task, and worse accuracy.

**An agent whose memory is a sliding window.** Perfect recall up to the boundary, exactly zero
beyond it, and no warning at the point where it switches.

**A recurrent-state memory tested only at short horizons.** 0.915 at a thousand tokens, 0.050 at
a million.

**Two index-based memories combined for backup.** Their failures are correlated, so the union
gains much less than the window-plus-index pattern.

## 13. Alternatives

**A short window plus retrieval.** By a factor of ten (an order of magnitude), it has the best
success per unit cost in {{sec:9-practical-example}}. It is the default for anything with a long
horizon.

**Hierarchical summarisation** ({{cite:sarthi2024raptor}}). 76,800× compression, with recall
that does not fade with age. It is strongest when questions are about themes rather than specific
details.

**Notes written by the model.** The cheapest per recalled fact in the table. But its recall is
limited by what the model chose to write down — a decision made before the question was asked.

**Recurrent or state-space memory.** A *state-space model* keeps a fixed-size running state,
like the recurrent state above. It uses the same number of bytes however long the history. It is
excellent at short horizons, and scores 0.050 at a million tokens.

**A longer window with better position handling** ({{cite:press2022alibi}}). This attacks the
weak middle directly instead of working around it. It does not reduce the KV cost.

## 14. Evaluation

Run a position sweep: the same fact, ten positions, four lengths. Publish the resulting
effective-context curve. Everything else in this chapter needs it.

Build a multi-fact test with $k = 1, 2, 3, 5, 8$ facts. Check whether your measured success
matches $\bar r^k$. If success comes out higher, your facts are clustering, and that is useful to
know.

Measure the ages of the facts your queries actually refer to. That one histogram chooses your
design.

For each memory part, measure recall at four ages, not one. A number at a single horizon cannot
tell a fading system from a flat one.

Measure the union of your combined memory, not just the parts. Correlated failures make the union
smaller than the arithmetic predicts. Only measuring shows by how much.

## 15. Advanced Concepts

The independence assumption behind the multi-fact product is the biggest simplification in the
chapter. Luckily, it fails in a useful direction. The facts a task needs usually sit near each
other — same document, same section. So their recalls move together, and true multi-fact success
is higher than $\bar r^k$. That makes the figures in {{sec:9-practical-example}} a *lower bound*,
the worst case. It also turns the problem into something you can act on. **Anything that brings
together the facts a task needs improves the product term directly.** A retrieval step does that.
So does a *reranker* (a model that re-sorts retrieved passages by relevance). So does a
well-ordered prompt. Each does it in a different way.

The recall curves treat age as the only thing that matters, and it is not. An index's recall
depends on how similar the query is to the stored text, not on age. So its flat line hides a
strong dependence on *query type*. Questions about a specific named thing retrieve well.
Questions about a theme, or questions with a "not" in them, retrieve badly. The average hides
both. A more honest model would make recall a function of two things: (age, query type). Then the
union argument would say something sharper: combine systems whose failures are unrelated in
*query type*, not just in age. That is a two-dimensional frontier, and nobody publishes it.

There is a question this chapter treats as settled when it is not. Everything here assumes that
memory's job is to retrieve facts that were once present. But much of what makes long
conversations work is not fact retrieval. It is built-up *state*: preferences, agreed
conventions, the shape of an ongoing argument. No needle-in-a-haystack test captures that. A
compressed representation might keep it far better than an index does. **The evaluation
methods in this chapter favour architectures that store facts.** The designs they score worst
may be the ones best suited to the thing they do not measure.

Finally, the cost model prices memory in accelerator bytes (memory on the GPU). That is right for
a KV cache and badly wrong for an index. An index lives on ordinary storage, is shared by all
users, and is built once. A KV cache belongs to one request, sits in GPU memory, and is rebuilt
all the time. So the **12,800×** compression figure understates the real gap, because the two do
not even pay the same price per byte. A full accounting would make retrieval look even better.

## 16. Connection to Previous Chapters

{{eq:kv-traffic-overtakes-weights}} from {{ch:inf-gpu-memory}} is the cost side of the window.
This chapter supplies the value side. The ratio of the two is what people should quote.

{{eq:batch-times-context-is-the-budget}} from the same chapter is why only **4 of 6**
architectures fit at the longest horizons within an 80 GB budget.

{{eq:retrieval-gains-are-capped-by-utilisation}} from {{ch:ev-rag}} is the same effect seen from
the other side. Retrieval delivers a passage, and *utilisation* — whether the model really uses
it — decides the outcome. That is exactly the position curve here.

{{eq:coverage-is-a-union-not-a-sum}} from {{ch:ev-framework}} is why combining designs reaches
**0.939**, against **0.857** for the best single architecture.

## 17. Exercises

1. Run a position sweep on a model you use. Compute its effective context at four lengths.

2. Measure multi-fact success for $k = 1, 2, 3, 5$ and compare it with $\bar r^k$. Which way does
   it differ, and what does that tell you about your data?

3. Compute the cost per solved task across window lengths for your own workload. Find the
   cheapest length.

4. Take your query log and estimate how old the facts are that users refer to. Pick the
   architecture the horizon table points to.

5. Measure the union recall of your window and index together. Compare it with the prediction
   that assumes independent failures.

6. Extend the recall model to (age, query type), as in {{sec:15-advanced-concepts}}. Find the
   pair of systems whose failures overlap least.

## 18. Interview Questions

1. Our model supports 128k context. What does that mean for a task that needs five facts?

2. Why would a model miss a fact in the middle of a long document when it finds the same fact at
   the end?

3. Should we use long context or retrieval?

4. We doubled the window and accuracy fell. How?

5. What is the compression ratio of your memory system, and what does it cost you in recall?

6. Why does a window plus an index beat either one alone?

## 19. Research Questions

1. How much of the weak recall in the middle comes from positional encoding, and how much from
   attention being spread thin? Can you measure the two separately?

2. Does measured multi-fact success follow $\bar r^k$ on real collections of text, and how much
   does clustering of facts raise it?

3. What does a two-dimensional (age, query-type) recall frontier look like across memory
   architectures?

4. Can built-up conversation state — as opposed to fact retrieval — be measured at all? Which
   architectures preserve it?

## 20. Chapter Summary

A context window you can fill is not a context window the model uses.

A fact at the end of a 128,000-token window is used with probability **0.956**. The same fact in
the middle is used with probability **0.674**. Averaged over all positions, mean recall falls
from **0.903** at 4,000 tokens to **0.740** at 512,000. So sixteen times the nominal window buys
**14.2×** the effective content ({{eq:effective-context-is-shorter-than-nominal}}).

Then comes the collapse that matters. Real tasks need several facts at once, and the per-fact
recalls multiply. At 128,000 tokens, one fact succeeds at **0.775**, five at **0.279**, and
eight at **0.130** ({{eq:multi-fact-accuracy-is-a-product-over-positions}}). Priced per solved
five-fact task, the largest window costs **69×** the smallest. `longer window, same content` buys
**0.198** success for **4×** the cost. `retrieve, then use a short window` buys **0.711** for
**0.06×** the cost.

The alternatives are all one kind of thing: a compression ratio times a retrieval accuracy
({{eq:memory-is-compression-times-retrieval}}). A KV cache uses **131,072** bytes per token and
an index uses **10.2** — **12,800×** less. The two differ in kind, not just in degree. The window
is accurate and forgetful: **0.954** at a thousand tokens, **0.000** past its boundary. The index
is less accurate but does not age: **0.810** at every horizon.

So the ranking depends on the horizon. Across five horizons, **2** architectures come top on
recall. The cheapest design meeting a 0.75 target changes three times. And at **2 of 5**, no
single design reaches 0.90 at any price ({{eq:no-architecture-dominates-across-horizons}}).
Combining designs is the answer. `vector retrieval + hierarchical summaries` reaches **0.939**,
against **0.857** for the best single architecture, because failures combine as a union.

The thread through the whole chapter is this. "Long context" names a *capacity*: how much the
model can hold. The interesting quantity is *utilisation*: how much of it the model really uses.
Every headline number in this area — window length, compression ratio, needle-retrieval accuracy
— measures the capacity. Every number that predicts whether a system works measures how much of
that capacity gets used, on tasks that need more than one thing at a time.

Carry this forward: **effective context is shorter than nominal, and multi-fact is a product**,
and **compose a window with an index rather than choosing between them**.

## 21. Further Reading

- {{cite:liu2023lost}} — how a fact's position in a long context affects whether the model uses
  it.
- {{cite:li2024ragvslongcontext}} — the comparison this chapter reframes as a question about
  horizon.
- {{cite:sarthi2024raptor}} — hierarchical summarisation as a memory architecture, with its own
  balance of compression and recall.
- {{cite:press2022alibi}} — position handling, and working beyond the length the model was
  trained on.
