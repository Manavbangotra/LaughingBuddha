---
id: sd-retrieval-agents
number: 192
part: XXII
tier: full
status: draft
requires: [variance-not-mean-drives-wait, three-properties-break-the-stack,
           semantic-failure-has-no-instrument, context-is-a-budget]
provides: [fanout-amplifies-the-tail, hedging-beats-optimising-dependencies,
           scale-buys-redundancy-not-coverage, diversity-beats-depth]
citations: [malkov2020hnsw, johnson2019faiss, cemri2025mast, qin2023toolllm]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Compute how a *fan-out* of width $n$ turns the slow tail of one dependency into a slow
  tail for the whole request. A fan-out is when one request sends many calls at the same
  time and waits for all of them. You will also see why this effect is geometric (it
  multiplies) rather than linear (it adds).
- Show why making one dependency faster cannot close the gap that fan-out opens, and why
  *hedging* can. Hedging means sending a backup copy of a slow call and using whichever
  answer comes back first.
- Explain why growing a *corpus* (the collection of documents you search) makes what you
  retrieve *more* repetitive, not more complete.
- Tell apart two goals for retrieval, precision and coverage, and say which one the
  quality of the answer really depends on.
- Choose between retrieving more documents and reordering the ones you already have,
  with a number attached to each choice.

## 2. Why This Matters

Picture an agent that calls five tools in parallel. It has to wait for the slowest one.
Now picture a retrieval layer that queries eight *shards* (separate pieces of one big
index, each on its own machine). It also waits for the slowest. Neither one waits for the
average. And the slowest result in a group behaves nothing like the average result.

This is why a system built entirely from fast, healthy parts can still be slow and
unreliable, with **nothing in any component's dashboard looking wrong**.
{{sec:9-practical-example}} takes a dependency that returns in 0.05s **60%** of the time,
with a **1.3%** slow tail. By any normal standard that is a healthy dependency. Then it
fans it out. At width 20, the tail is hit on **23.0%** of requests
({{eq:fanout-amplifies-the-tail}}). The dependency's own dashboard still correctly reports
a 1.3% slow rate. But that number now describes something that happens to nearly a quarter
of user requests. In plain words: each call is still rarely slow, yet almost one user in
four now feels the slowness.

The second half of the chapter is about retrieval at scale. It contains this part's fourth
example of a metric that gets better while the system gets worse. You grow a corpus from
1,000 to 10 million documents. *Precision@10* (the share of the top ten results that are on
topic) rises from **4%** to **100%**. By the standard retrieval metric, that is a clear
success. Meanwhile *fact coverage* (the share of the facts the answer needs that appear
somewhere in the results) falls from **55.5%** to **17.2%**
({{eq:scale-buys-redundancy-not-coverage}}). Every returned document really is on topic.
Yet the answers are getting worse.

## 3. Prerequisites

You need the result from {{ch:sd-async}} that variance, not the mean, drives waiting
({{eq:variance-not-mean-drives-wait}}). Variance is how spread out the values are. This
chapter shows the same effect in a different layout. There, you had one queue whose service
times varied. Here, you have many parallel calls, and what matters is the slowest of them.

{{eq:three-properties-break-the-stack}} from {{ch:sd-architecture}} gives the cost
difference that decides when hedging is affordable. (In short: some calls are cheap to
repeat, and some are very expensive.)

{{eq:semantic-failure-has-no-instrument}} is the pattern both halves of this chapter repeat:
a failure in meaning that no ordinary measurement shows.

{{eq:context-is-a-budget}} from {{ch:mcp-schemas}} is the hard limit in the retrieval half.
The model's context window holds only so many tokens, so you cannot keep buying more
retrieved documents forever.

You should know a little about approximate nearest-neighbour indexes ({{ch:emb-ann}}) for
{{sec:7-internal-mechanics}}. You do not need them for the results.

## 4. Intuitive Explanation

Start with a dependency you would be happy with. It answers in 50 milliseconds most of the
time. Now and then, about one call in eighty, something goes wrong and it takes 1.6 seconds.
Maybe the cache was cold, or the document was large, or the call hit an unlucky shard. Its
*p95* is 180 milliseconds. (The p95 is the time that 95% of calls beat.) Nobody is going to
file a complaint about this service.

Now call it five times in parallel. Your agent needs five tools, and it cannot move on until
all five return. What is the chance that *at least one* of the five hits the slow path?

It is not one in eighty. It is roughly one in sixteen. At twenty parallel calls, it is
roughly one in four. The rare event has not become more likely for any single call. Each
call is exactly as reliable as before. But you now take many draws per request, and a
request is only fast if **every** draw is fast. Think of rolling dice. Rolling a six on one
die is rare. Rolling at least one six when you throw twenty dice is common.

This is the same arithmetic as the chain of steps in {{ch:ag-loop}}. Notice that running the
steps in parallel does not change it. Parallelism improves latency (how long you wait). It
does nothing at all for reliability, because reliability is a product either way. You
multiply the chances of success together whether the steps run one after another or side
by side.

So the usual conversation goes wrong in a predictable way. The agent is slow. Someone
profiles the tools and finds they are all fast. Someone else proposes making the slowest one
faster. But look at what that would have to achieve. To keep 95% of requests inside the
time budget at a fan-out of 20, each dependency needs to be fast **99.74%** of the time. It
currently manages **98.70%**. That means cutting the slow tail by four-fifths, and the tail
is where the real, hard work lives. A cold cache is a cold cache. You cannot wish it away.

What does work is refusing to wait for the slow one. After a short delay, send a duplicate
call for anything still outstanding, and take whichever answer arrives first. You pay a few
percent more load. In return, you attack the slowest result directly, instead of trying to
improve the whole spread of times it comes from.

The retrieval half has a different shape, but the same lesson. Intuition says a bigger
corpus is better: more documents, so more chance the answer is in there. That is true about
the corpus. It is false about what you retrieve from it.

The reason is that popular things get written about again and again, and rare things do not.
Double the corpus and you roughly double the number of documents that restate the well-known
facts. The obscure fact is still in just one document. *Similarity search* ranks documents
by how much they resemble the query, and resemblance follows popularity. So the bigger the
corpus, the more your ten result slots fill up with ten restatements of the same
well-covered material.

Every one of those ten documents is relevant. Precision is perfect. And the answer is
missing the one thing that was only ever mentioned once. It is like asking ten friends for
directions and getting the same main road ten times, while nobody mentions the shortcut.

## 5. Formal Explanation

Let a request fan out to $n$ independent calls. Each call's latency follows a distribution
$X$ with CDF $F$. (A *CDF*, or cumulative distribution function, gives the chance that a
call finishes within a given time.) The request completes when the last call does, so its
latency is $M_n = \max(X_1, \ldots, X_n)$ with

$$ P(M_n \le t) \;=\; F(t)^n $$ (eq:fanout-amplifies-the-tail)

The consequences follow from the exponent. Write $\pi = 1 - F(t)$ for the chance that one
call takes longer than $t$. Then the chance at the request level is
$1 - (1 - \pi)^n \approx n\pi$ for small $\pi$. That is **linear amplification of the tail
in the fan-out width**: twice as many calls, roughly twice the chance of a slow request,
while that chance is still small. And the $q$-th percentile of $M_n$ is the
$q^{1/n}$-th percentile of $X$. So the p95 of a 20-way fan-out is the p99.74 of a
single call. In plain words: to make the whole request fast 95% of the time, each single
call must be fast 99.74% of the time.

That second form is the useful one for design. It turns a budget for the whole request into
a requirement for each dependency. To hold $P(M_n \le t) \ge q$ you need

$$ F(t) \;\ge\; q^{1/n} $$

For $q = 0.95, n = 20$ this demands $F(t) \ge 0.9974$. As $n$ grows, this requirement
moves towards 1 faster than any dependency can be improved. That is the formal meaning of
"you cannot optimise your way out of fan-out."

Hedging changes the distribution rather than the exponent. You send a duplicate at time $h$
and take the first response. This replaces everything slower than $h$ with $h$ plus a fresh
draw. The effective CDF for each call becomes

$$ \tilde{F}(t) \;=\; \begin{cases} F(t) & t \le h \\ F(h) + (1 - F(h))\,F(t - h) & t > h \end{cases} $$ (eq:hedging-beats-optimising-dependencies)

The cost is $n(1 - F(h))$ extra calls per request. $\tilde{F}$ is much tighter than $F$
in the tail. And {{eq:fanout-amplifies-the-tail}} raises whatever it is given to the $n$-th
power. So a modest improvement in $\tilde{F}$ produces a large improvement in $M_n$. Small
gains get multiplied, just as small losses did.

Now retrieval. Let a question need $F$ distinct facts. Each fact has a prevalence $p_f$ (how
often it is written about), and these follow a *Zipf law*: a few facts are very common and
most are rare. Let retrieval at corpus size $N$ return documents whose facts are drawn with
probability proportional to $p_f^{s(N)}$. Here the *selectivity* $s(N)$ grows with $N$,
because a larger corpus offers more near-copies of popular material. The coverage of the
needed facts by the top-$k$ results is

$$ C(N, k) \;=\; \frac{1}{F}\sum_{f=1}^{F}\Bigl(1 - (1 - q_f(N))^k\Bigr), \qquad q_f(N) \propto p_f^{s(N)} $$ (eq:scale-buys-redundancy-not-coverage)

Since $s$ is increasing in $N$ and $p_f < 1$, every $q_f$ for a rare $f$ falls as $N$
grows. **Coverage falls as the corpus grows, at fixed $k$ and fixed retriever.** In plain
words: same search engine, same number of slots, bigger library, fewer of the facts you
need.

## 6. Mathematical Foundation

The retrieval result has a design consequence worth working out, because it settles a choice
that teams often get wrong.

You have a fixed context budget of $k$ slots. Compare two policies. **Depth**: take the top
$k$ by similarity, which is {{eq:scale-buys-redundancy-not-coverage}}. **Diversity**: fill
the slots one at a time, each time picking the document that adds the most new coverage. So
slot $j$ goes to the document with the largest expected gain over what slots $1..j-1$
already cover.

This greedy coverage objective is *submodular*. That means each extra slot adds less than
the one before, like eating slices of pizza. Because of this, greedy selection is
guaranteed to reach within $1 - 1/e \approx 63\%$ of the best possible choice. More useful
is the comparison with depth. Depth spends slot $j$ on the $j$-th most similar document.
Its extra contribution is $\sum_f q_f (1 - q_f)^{j-1}$, and that sum is dominated by the
common, high-$q_f$ facts that are already covered. Diversity spends the slot on the largest
*residual*: what is still missing. The ratio between the two grows with $s(N)$, which gives

$$ \frac{C_{\text{div}}(N,k)}{C_{\text{depth}}(N,k)} \;\; \text{increasing in } N $$ (eq:diversity-beats-depth)

**The larger the corpus, the more reordering is worth compared with retrieving more.**
{{sec:9-practical-example}} measures the gain. It rises from **+8.6** points at 1,000
documents to **+25.3** points at 10 million. At that size, ten reordered slots match what
plain depth needs **111** slots to reach.

That is like getting eleven times the retrieval depth without retrieving anything extra.
This matters because {{eq:context-is-a-budget}} says the slots are the scarce resource. If
you try to hold coverage flat by depth alone, you need $k = 39$ at 100,000 documents. That
is 16,380 tokens against a 12,000-token budget. It does not fit. **Scale defeats retrieval
depth before it defeats the context window.**

## 7. Internal Mechanics

**Where the fan-out tail comes from.** In an ANN (approximate nearest-neighbour) index,
query latency is *bimodal*: it has two clusters of values. Most queries take a short path
through the search graph. Some fall into a region that needs a lot of backtracking.
{{cite:malkov2020hnsw}}'s layered structure makes the common case fast, but it does not
remove the tail. Sharding then multiplies the number of draws per query. That is
{{eq:fanout-amplifies-the-tail}} at work inside what looks like a single dependency. So
"one call" to a sharded vector store is really a fan-out, whether or not the caller knows
it.

**The shard-count trap.** Sharding a vector index is usually presented as a scaling choice
justified by *throughput* (how many queries you can handle per second). More shards means
more parallel capacity and a smaller working set per machine. That reasoning is sound, but
it leaves out the cost. Going from four shards to sixteen multiplies the draws per query by
four. By {{eq:fanout-amplifies-the-tail}}, that raises the request-level tail by roughly the
same factor. A team that shards for throughput and checks only the mean latency will see an
improvement. The p99 moves the other way. The right shard count balances throughput against
fan-out width, and almost nobody writes that second term down.

**Why hedges must be independent.** {{eq:hedging-beats-optimising-dependencies}} assumes
the backup call draws fresh from $F$. Suppose the hedge goes to the same overloaded shard.
Then it draws from a distribution where that shard is already known to be slow, and it buys
nothing. The hedge must go somewhere else, such as a different replica or a different copy
of the shard. That is a job for the infrastructure, not for the client code.

**Agent fan-out is correlated fan-out.** {{cite:cemri2025mast}}'s list of failure types and
{{eq:agent-errors-correlate}} both show that parallel agent calls fail together more often
than independence would predict. Usually they share a context, a set of retrieved documents,
or a rate limit. *Correlated* fan-out (calls that tend to be slow or fail together) is
*worse* than {{eq:fanout-amplifies-the-tail}} suggests for reliability. It is *better* for
latency, since correlated slowness at least happens at the same moment.

**Tool count and selection.** {{cite:qin2023toolllm}} studied large collections of tools and
ran into the same repetition problem as document retrieval. Many tools are near-copies of
each other. If you pick the top-$k$ tools by how similar their descriptions are to the task,
you fill the budget with variants of one ability. The diversity argument in
{{eq:diversity-beats-depth}} applies without change.

**Diversity signals that do not need a second pass.** The obvious way to build
{{eq:diversity-beats-depth}} is *maximal marginal relevance* over pairwise embedding
similarity. That means comparing every candidate with every other one. It costs $O(k^2)$
similarity computations per query. That is affordable at $k = 10$ and not at $k = 200$.
Cheaper signals are usually enough: the cluster a document sits in inside the index, which
source document it came from, which section of a document, or which range of publication
dates. Each is a rough stand-in for "covers different material." Because the coverage
objective is submodular, even a rough diversity signal captures most of the possible gain.
The mistake to avoid is diversifying on something unrelated to the facts a document holds.
Diversifying by document length, for example, shuffles the slots without changing what they
cover.

**Removing duplicates in the index versus at selection time.** Removing near-duplicates when
you build the index is cheaper. But it destroys information, because two similar documents
may differ in the one detail that matters. Removing them at selection time keeps the whole
corpus and costs a reranking pass. {{cite:johnson2019faiss}}'s clustering structures make
this practical at scale, since cluster identity is a usable diversity signal without a
second embedding pass.

## 8. Implementation

The first listing measures three things. It shows how fan-out width turns one dependency's
tail into a request-level tail. It shows what per-dependency reliability you would need to
make up for that. And it shows what hedging buys you instead.

```python {tier=A name=bx1}
"""Fan-out converts a good tail into a bad one, and the conversion is arithmetic.

An agent that calls five tools in parallel, or a retrieval layer that queries eight
shards, waits for the SLOWEST of them. That is not the mean latency of a dependency;
it is the maximum of a sample, and the maximum of a sample behaves very differently.

This listing measures how fan-out width turns a per-dependency tail into a
request-level one (eq:fanout-amplifies-the-tail), and what that does to the
p99 a user actually experiences.

The result is why a system composed entirely of fast, reliable components can be
slow and unreliable, with nothing in any component's dashboard looking wrong.
"""
# A dependency whose latency is mostly fast with a thin slow tail.
# (latency in seconds, probability)
DEP = [
    (0.05, 0.60),
    (0.09, 0.25),
    (0.18, 0.10),
    (0.45, 0.037),
    (1.60, 0.013),   # the tail: 1.3% of calls
]
WIDTHS = [1, 2, 3, 5, 8, 12, 20]


def percentile_of_max(width, q):
    """The q-th percentile of the MAXIMUM of `width` independent draws.

    P(max <= t) = P(single <= t)^width, so we walk the support and find the
    smallest t whose cumulative probability raised to `width` reaches q.
    """
    cum = 0.0
    for t, p in DEP:
        cum += p
        if cum ** width >= q:
            return t
    return DEP[-1][0]


def mean_of_max(width):
    """Expected value of the maximum of `width` independent draws."""
    total = 0.0
    prev = 0.0
    cum = 0.0
    for t, p in DEP:
        cum += p
        # P(max == t) = P(all <= t) - P(all <= previous t)
        total += t * (cum ** width - prev)
        prev = cum ** width
    return total


def p_slow(width, threshold):
    """P(at least one of `width` draws exceeds `threshold`)."""
    fast = sum(p for t, p in DEP if t <= threshold)
    return 1.0 - fast ** width


print("One dependency: fast most of the time, with a 1.3% tail at 1.60s.")
print()
print(f"{'latency':>10}{'probability':>14}{'cumulative':>13}")
print("-" * 37)
c = 0.0
for t, p in DEP:
    c += p
    print(f"{t:>9.2f}s{p:>14.1%}{c:>13.1%}")

single_mean = sum(t * p for t, p in DEP)
print()
print(f"mean {single_mean:.3f}s, p50 {percentile_of_max(1, 0.50):.2f}s, "
      f"p95 {percentile_of_max(1, 0.95):.2f}s, "
      f"p99 {percentile_of_max(1, 0.99):.2f}s")

print()
print()
print("Now fan out: call N of them in parallel and wait for all to return.")
print("The request's latency is the MAXIMUM, not the mean.")
print()
print(f"{'fan-out':>9}{'mean':>10}{'p50':>9}{'p95':>9}{'p99':>9}"
      f"{'P(hits tail)':>15}")
print("-" * 61)
tab = {}
for w in WIDTHS:
    m = mean_of_max(w)
    p50 = percentile_of_max(w, 0.50)
    p95 = percentile_of_max(w, 0.95)
    p99 = percentile_of_max(w, 0.99)
    pt = p_slow(w, 0.45)
    tab[w] = (m, p50, p95, p99, pt)
    print(f"{w:>9}{m:>9.3f}s{p50:>8.2f}s{p95:>8.2f}s{p99:>8.2f}s{pt:>15.1%}")

print()
print()
print("The same thing stated as amplification against a single call.")
print()
print(f"{'fan-out':>9}{'mean grows':>13}{'p95 grows':>12}"
      f"{'tail probability':>19}")
print("-" * 53)
for w in WIDTHS:
    m, p50, p95, p99, pt = tab[w]
    print(f"{w:>9}{m / single_mean:>12.2f}x{p95 / percentile_of_max(1, 0.95):>11.2f}x"
          f"{pt:>19.1%}")

print()
print()
print("What it takes to keep a 0.50s budget as fan-out grows: the per-dependency")
print("tail probability you would have to achieve.")
print()
BUDGET_P = 0.95      # we want 95% of requests inside budget
print(f"{'fan-out':>9}{'needed per-dep reliability':>29}"
      f"{'current':>11}{'gap':>10}")
print("-" * 60)
CURRENT_FAST = sum(p for t, p in DEP if t <= 0.45)
need = {}
for w in WIDTHS:
    # need fast**w >= BUDGET_P  ->  fast >= BUDGET_P**(1/w)
    r = BUDGET_P ** (1.0 / w)
    need[w] = r
    print(f"{w:>9}{r:>29.4%}{CURRENT_FAST:>11.2%}"
          f"{(r - CURRENT_FAST):>+10.2%}")

print()
print()
print("And the fix that actually works: hedging. Issue a duplicate request for any")
print("dependency still outstanding at the hedge point, and take the first answer.")
print()
HEDGE_AT = 0.18
print(f"{'fan-out':>9}{'p95 plain':>12}{'p95 hedged':>13}{'extra calls':>14}"
      f"{'improvement':>14}")
print("-" * 63)


def hedged_percentile(width, q, hedge_at):
    """With a hedge, a slow draw is replaced by hedge_at plus a fresh draw, so
    the effective per-call distribution is truncated: anything slower than the
    hedge point becomes hedge_at + (a fresh, usually fast, draw)."""
    eff = []
    slow_mass = 0.0
    for t, p in DEP:
        if t <= hedge_at:
            eff.append((t, p))
        else:
            slow_mass += p
    # The hedged retry lands at hedge_at + a draw from the same distribution.
    for t, p in DEP:
        eff.append((hedge_at + t, slow_mass * p))
    eff.sort()
    cum = 0.0
    for t, p in eff:
        cum += p
        if cum ** width >= q:
            return t
    return eff[-1][0]


for w in WIDTHS:
    plain = tab[w][2]
    hed = hedged_percentile(w, 0.95, HEDGE_AT)
    extra = w * sum(p for t, p in DEP if t > HEDGE_AT)
    print(f"{w:>9}{plain:>11.2f}s{hed:>12.2f}s{extra:>14.2f}"
          f"{(1 - hed / plain):>13.0%}")

print(f"""
A single call to this dependency has a mean of {single_mean:.3f}s and a p95 of
{percentile_of_max(1, 0.95):.2f}s. By any normal standard it is a healthy
dependency: {DEP[0][1]:.0%} of calls return in {DEP[0][0]:.2f}s and only
{DEP[-1][1]:.1%} hit the slow path.

Fan out to {WIDTHS[4]} parallel calls and the picture changes completely. The mean
becomes {tab[8][0]:.3f}s, p95 becomes {tab[8][2]:.2f}s, and the probability that at
least one call lands in the tail rises to {tab[8][4]:.1%}
(eq:fanout-amplifies-the-tail).

At fan-out {WIDTHS[-1]} the tail is hit on {tab[20][4]:.1%} of requests. **The rare
event has become the common case**, and nothing about the dependency changed. Its
own dashboard still shows a {DEP[-1][1]:.1%} slow rate, correctly, and that number
is now describing something that happens to {tab[20][4]:.0%} of user requests.

The mechanism is that P(all fast) is a PRODUCT. Each additional parallel call
multiplies in another chance to be unlucky, so per-request reliability decays
geometrically in the fan-out width -- which is ch:ag-loop's chain
(eq:loop-is-not-a-chain) with the steps running side by side instead of end to
end. Sequential or parallel, the arithmetic is the same; only the latency changes.

The reliability table is the part worth internalising, because it inverts the usual
engineering conversation. To keep {BUDGET_P:.0%} of requests inside a
{0.50:.2f}s budget at fan-out {WIDTHS[-1]}, each dependency needs to stay fast
{need[20]:.2%} of the time. It currently manages {CURRENT_FAST:.2%}.

**That gap is not closeable by optimising the dependency.** Going from
{CURRENT_FAST:.2%} to {need[20]:.2%} means cutting the tail from
{1 - CURRENT_FAST:.2%} to {1 - need[20]:.2%} -- removing four fifths of it -- and
the tail is usually where the real work is -- a cold cache, a large document, a slow
shard. So the answer to "our agent is slow" is rarely "make the tools faster".

Hedging is the lever that does work, and the table shows why. Issuing a duplicate
call for anything still outstanding at {HEDGE_AT:.2f}s cuts p95 at fan-out
{WIDTHS[4]} from {tab[8][2]:.2f}s to {hedged_percentile(8, 0.95, HEDGE_AT):.2f}s --
a {(1 - hedged_percentile(8, 0.95, HEDGE_AT) / tab[8][2]):.0%} improvement -- for
{8 * sum(p for t, p in DEP if t > HEDGE_AT):.2f} extra calls per request, which is
{sum(p for t, p in DEP if t > HEDGE_AT):.0%} more load.

That trade is the chapter's practical result: **a few percent more load buys back
most of the tail amplification**, because a hedge attacks the maximum directly
rather than trying to improve the distribution it is drawn from.

The caveat is that hedging only works when the duplicate is genuinely independent --
a second call to the same overloaded shard hedges nothing. And under ch:sd-async's
cost model, a hedge on an expensive model call is not a few percent of load, it is a
few percent of a large bill, which is why hedging is a retrieval technique far more
often than a generation one.""")
```

## 9. Practical Example

Here is a healthy dependency: 60% of calls finish in 0.05s, there is a 1.3% tail at 1.60s,
and the p95 is 0.18s. Fan it out:

```
  fan-out      mean      p50      p95      p99   P(hits tail)
-------------------------------------------------------------
        1    0.108s    0.05s    0.18s    1.60s           1.3%
        2    0.157s    0.09s    0.45s    1.60s           2.6%
        3    0.199s    0.09s    0.45s    1.60s           3.8%
        5    0.271s    0.18s    1.60s    1.60s           6.3%
        8    0.360s    0.18s    1.60s    1.60s           9.9%
       12    0.458s    0.18s    1.60s    1.60s          14.5%
       20    0.615s    0.45s    1.60s    1.60s          23.0%
```

At fan-out 8 the mean is **0.360s** and the tail is hit on **9.9%** of requests. At fan-out
20 it is **23.0%** ({{eq:fanout-amplifies-the-tail}}). The dependency has not changed. Its
dashboard still correctly reports a 1.3% slow rate. That rate now describes something that
happens to nearly a quarter of user requests.

Look at the p95. It jumps from 0.18s to 1.60s between fan-out 3 and 5. Why? The p95 of a
5-way fan-out is roughly the p99 of one call, and that is where the tail lives.

What would making the dependency faster have to achieve?

```
  fan-out   needed per-dep reliability    current       gap
------------------------------------------------------------
        1                     95.0000%     98.70%    -3.70%
        2                     97.4679%     98.70%    -1.23%
        3                     98.3048%     98.70%    -0.40%
        5                     98.9794%     98.70%    +0.28%
        8                     99.3609%     98.70%    +0.66%
       12                     99.5735%     98.70%    +0.87%
       20                     99.7439%     98.70%    +1.04%
```

To keep 95% of requests inside a 0.50s budget at fan-out 20, each dependency must be fast
**99.74%** of the time. It manages **98.70%**. Closing that gap means cutting the tail from
1.30% to 0.26%, so removing four out of every five slow calls. **That gap is not closeable
by optimising the dependency**, because the tail is where the real work is: a cold cache, a
large document, a slow shard.

Hedging is the lever that works:

```
  fan-out   p95 plain   p95 hedged   extra calls   improvement
---------------------------------------------------------------
        8       1.60s        0.36s          0.40          78%
```

Send a duplicate call for anything still outstanding at 0.18s. That cuts p95 at fan-out 8
from **1.60s** to **0.36s**, a **78%** improvement. It costs **0.40** extra calls per
request, or 5% more load ({{eq:hedging-beats-optimising-dependencies}}). In plain words:
you pay for one extra call in every twenty, and the slow requests become more than four
times faster.

```mermaid {#fig:hedge caption="Fan-out raises the per-call CDF to the n-th power, so a request is fast only if every call is. Hedging tightens the CDF being raised, which is why a few percent more load buys back most of the amplification."}
flowchart LR
  A["per-call tail<br/>1.3%"] --> B["fan-out to n"]
  B --> C["request tail<br/>23% at n=20"]
  A --> D["hedge at 0.18s"]
  D --> E["effective tail<br/>much tighter"]
  E --> F["fan-out to n"]
  F --> G["p95 0.36s<br/>at 5% more load"]
```

The second listing turns to retrieval at scale.

```python {tier=A name=bx2}
"""At scale, retrieval gets better by its own metrics and worse at its job.

A question needs several distinct facts to answer. A corpus contains documents, and
as the corpus grows the popular facts get restated many times while the rare ones
stay rare. Similarity search ranks by resemblance to the query, and resemblance
tracks popularity.

So a bigger corpus makes the top-k MORE redundant: the same well-covered facts,
restated. Precision rises, because there are more relevant documents and every slot
fills with genuinely on-topic material. Fact coverage falls, because the slots are
spent on repetition (eq:scale-buys-redundancy-not-coverage).

This is ch:sd-architecture's pattern again -- a metric that is accurate about its own
quantity and silent about the one that decides whether the answer is right.
"""
import math

F = 24                 # distinct facts a full answer needs
FACTS_PER_DOC = 3.0    # facts carried by a typical retrieved document
N0 = 1000              # reference corpus size
CORPORA = [1000, 10000, 100000, 1000000, 10000000]
KS = [3, 5, 10, 20, 40]

# Fact prevalence: Zipf. Fact 1 is discussed everywhere, fact 24 almost nowhere.
PREV = [1.0 / (i + 1) for i in range(F)]
_z = sum(PREV)
PREV = [p / _z for p in PREV]


def selectivity(n):
    """How sharply retrieval concentrates on popular facts, by corpus size.

    A larger corpus gives similarity search more near-duplicates to choose from,
    so the top-k skews further toward whatever is most commonly discussed.
    """
    return 1.0 + 0.42 * math.log10(float(n) / N0)


def per_doc_probs(n):
    """P(a retrieved document carries fact f), for each f."""
    s = selectivity(n)
    w = [p ** s for p in PREV]
    tot = sum(w)
    return [FACTS_PER_DOC * x / tot for x in w]


def coverage(n, k):
    """Expected share of the F needed facts present anywhere in the top-k."""
    q = per_doc_probs(n)
    got = 0.0
    for qi in q:
        qi = min(qi, 1.0)
        got += 1.0 - (1.0 - qi) ** k
    return got / F


def precision_at_k(n, k, relevant_rate=0.0004):
    """Share of the top-k that are topically relevant -- the metric a retrieval
    evaluation usually reports, and the one that improves with scale.

    A larger corpus contains more relevant documents, so the top-k fills up with
    genuinely on-topic material instead of padding.
    """
    relevant = n * relevant_rate
    return min(1.0, relevant / k)


print("A question needing %d distinct facts. Fact prevalence is Zipf: the most" % F)
print("discussed fact appears %.0fx more often than the least."
      % (PREV[0] / PREV[-1]))
print()
print(f"{'corpus size':>14}{'selectivity':>14}{'P(top doc has fact 1)':>24}"
      f"{'P(has fact 24)':>17}")
print("-" * 69)
sel = {}
for n in CORPORA:
    q = per_doc_probs(n)
    sel[n] = (selectivity(n), q[0], q[-1])
    print(f"{n:>14,}{selectivity(n):>14.2f}{min(q[0], 1.0):>24.3f}"
          f"{q[-1]:>17.5f}")

print()
print()
print("Fact coverage at k=10, as the corpus grows. The retriever is unchanged;")
print("only the corpus is bigger.")
print()
K = 10
print(f"{'corpus size':>14}{'fact coverage':>16}{'precision@10':>15}"
      f"{'what a report says':>21}")
print("-" * 69)
main = {}
for n in CORPORA:
    cov = coverage(n, K)
    rec = precision_at_k(n, K)
    main[n] = (cov, rec)
    verdict = "improving" if rec >= main[CORPORA[0]][1] else "degrading"
    print(f"{n:>14,}{cov:>16.1%}{rec:>15.1%}{verdict:>21}")

print()
print()
print("The same across retrieval depth. More slots help, but they are spent on")
print("increasingly redundant documents.")
print()
print(f"{'corpus size':>14}" + "".join(f"{('k=%d' % k):>10}" for k in KS))
print("-" * 64)
grid = {}
for n in CORPORA:
    row = [coverage(n, k) for k in KS]
    grid[n] = row
    print(f"{n:>14,}" + "".join(f"{v:>10.1%}" for v in row))

print()
print()
print("How much retrieval depth it takes to hold coverage flat as the corpus")
print("grows -- and whether a context budget can pay for it.")
print()
TARGET = grid[CORPORA[0]][2]      # coverage achieved at k=10 on the small corpus
print(f"holding coverage at {TARGET:.1%}, the level a 1,000-document corpus")
print("reaches with k=10:")
print()
print(f"{'corpus size':>14}{'k needed':>11}{'vs k=10':>10}"
      f"{'context tokens':>17}{'feasible':>11}")
print("-" * 64)
TOK_PER_DOC = 420
BUDGET_TOK = 12000
need = {}
for n in CORPORA:
    kk = None
    for k in range(1, 4001):
        if coverage(n, k) >= TARGET:
            kk = k
            break
    need[n] = kk
    if kk is None:
        print(f"{n:>14,}{'never':>11}{'--':>10}{'--':>17}{'no':>11}")
    else:
        tok = kk * TOK_PER_DOC
        print(f"{n:>14,}{kk:>11}{kk / 10.0:>9.1f}x{tok:>17,}"
              f"{('yes' if tok <= BUDGET_TOK else 'no'):>11}")

print()
print()
print("And the alternative: deduplicate by fact before filling the context.")
print("Same slots, spent on distinct content instead of the top of the ranking.")
print()
print(f"{'corpus size':>14}{'plain k=10':>13}{'deduped k=10':>15}"
      f"{'gain':>9}{'equivalent plain k':>21}")
print("-" * 72)


def deduped_coverage(n, k):
    """Fill k slots, skipping a document whose facts are already covered.

    Modelled by drawing from the residual: each slot targets the highest-
    prevalence fact not yet covered, which is what a diversity reranker does.
    """
    q = per_doc_probs(n)
    covered = [0.0] * F
    for _ in range(k):
        # The slot goes to the document most likely to add something new.
        gains = [min(q[i], 1.0) * (1.0 - covered[i]) for i in range(F)]
        j = max(range(F), key=lambda i: gains[i])
        # That document carries its target fact plus incidental others.
        for i in range(F):
            add = min(q[i], 1.0) if i != j else 1.0
            covered[i] = covered[i] + (1.0 - covered[i]) * add
    return sum(covered) / F


ded = {}
for n in CORPORA:
    plain = coverage(n, 10)
    dd = deduped_coverage(n, 10)
    eq = None
    for k in range(1, 4001):
        if coverage(n, k) >= dd:
            eq = k
            break
    ded[n] = (plain, dd, eq)
    print(f"{n:>14,}{plain:>13.1%}{dd:>15.1%}{dd - plain:>+9.1%}"
          f"{(str(eq) if eq else 'never'):>21}")

print(f"""
The selectivity table is the mechanism. At {CORPORA[0]:,} documents a retrieved
document carries the rarest fact with probability {sel[CORPORA[0]][2]:.5f}. At
{CORPORA[-1]:,} documents that has fallen to {sel[CORPORA[-1]][2]:.5f}, because a
larger corpus offers similarity search more near-duplicates of the popular material
and it takes them.

Nothing about the retriever changed. The corpus got bigger, which every intuition
says should help, and the rare facts got harder to reach.

The consequence is the second table, and it is the finding. At k={K}, growing the
corpus from {CORPORA[0]:,} to {CORPORA[-1]:,} documents moves fact coverage from
{main[CORPORA[0]][0]:.1%} to {main[CORPORA[-1]][0]:.1%} -- **down
{(main[CORPORA[0]][0] - main[CORPORA[-1]][0]) * 100:.0f} points** -- while
precision@10 rises from {main[CORPORA[0]][1]:.0%} to {main[CORPORA[-1]][1]:.0%}
(eq:scale-buys-redundancy-not-coverage).

**The two metrics move in opposite directions on the same system.** A retrieval
evaluation reporting precision@10 sees a system improving from
{main[CORPORA[0]][1]:.0%} to {main[CORPORA[-1]][1]:.0%} as the corpus grows, which
reads as a clear success, and every document it returns really is on topic. The
answers built from those documents are getting worse, because the top-k has become
{1 - main[CORPORA[-1]][0]:.0%} redundant.

The depth grid shows why buying more slots does not rescue it. On the
{CORPORA[-1]:,}-document corpus, going from k={KS[0]} to k={KS[-1]} -- more than a
tenfold increase in retrieved context -- moves coverage from
{grid[CORPORA[-1]][0]:.1%} to {grid[CORPORA[-1]][-1]:.1%}. The extra slots are
filled with more copies of what was already there.

The feasibility table prices that directly. Holding coverage at {TARGET:.1%} --
the level the small corpus reaches at k=10 -- needs k={need[CORPORA[1]]} at
{CORPORA[1]:,} documents and k={need[CORPORA[2]]} at {CORPORA[2]:,}. At
{CORPORA[2]:,} documents that is {need[CORPORA[2]] * TOK_PER_DOC:,} tokens of
context, against a {BUDGET_TOK:,}-token budget.

**Scale defeats retrieval depth well before it defeats the context window**, and
ch:mcp-schemas's context budget is the binding constraint.

The last table is the lever that works. Spending the same ten slots on distinct
content rather than on the top of the ranking moves coverage at {CORPORA[-1]:,}
documents from {ded[CORPORA[-1]][0]:.1%} to {ded[CORPORA[-1]][1]:.1%} -- a gain of
{(ded[CORPORA[-1]][1] - ded[CORPORA[-1]][0]) * 100:.0f} points from **reordering,
not from retrieving more**.

That is the architectural conclusion, and it is a specific one. As a corpus grows,
the marginal return on a better retriever and on a larger context window both fall,
while the marginal return on **diversity-aware selection** rises. The system's
bottleneck migrates from finding relevant documents to choosing which relevant
documents to spend the budget on -- and those are different problems with different
owners, different metrics, and usually different teams.""")
```

Here is what happens as the corpus grows, with the retriever unchanged:

```
   corpus size   fact coverage   precision@10   what a report says
---------------------------------------------------------------------
         1,000           55.5%            4.0%            improving
        10,000           42.0%           40.0%            improving
       100,000           30.6%          100.0%            improving
     1,000,000           22.5%          100.0%            improving
    10,000,000           17.2%          100.0%            improving
```

Fact coverage falls from **55.5%** to **17.2%**, down 38 points. Meanwhile precision@10
rises from **4%** to **100%** ({{eq:scale-buys-redundancy-not-coverage}}). **The two
metrics move in opposite directions on the same system.** Every returned document is truly
on topic. But the top-k has become 83% redundant: most slots repeat what other slots
already say.

Buying more slots does not rescue it:

```
   corpus size       k=3       k=5      k=10      k=20      k=40
----------------------------------------------------------------
         1,000     27.4%     37.8%     55.5%     74.8%     90.6%
        10,000     21.7%     29.0%     42.0%     58.1%     75.2%
       100,000     16.7%     21.7%     30.6%     42.1%     56.2%
     1,000,000     13.1%     16.5%     22.5%     30.3%     40.3%
    10,000,000     10.6%     13.1%     17.2%     22.6%     29.4%
```

On the 10-million-document corpus, you can raise the retrieved context more than tenfold
(k=3 to k=40). Coverage only moves from **10.6%** to **29.4%**. To hold coverage at the
small corpus's 55.5%, you need k=39 at 100,000 documents. That is 16,380 tokens against a
12,000-token budget. **Scale defeats retrieval depth before it defeats the context
window.**

Now reorder the same ten slots for diversity:

```
   corpus size   plain k=10   deduped k=10     gain   equivalent plain k
------------------------------------------------------------------------
         1,000        55.5%          64.1%    +8.6%                   14
        10,000        42.0%          54.1%   +12.1%                   18
       100,000        30.6%          47.4%   +16.8%                   27
     1,000,000        22.5%          43.9%   +21.5%                   51
    10,000,000        17.2%          42.5%   +25.3%                  111
```

The gain grows with corpus size: **+8.6** points at 1,000 documents and **+25.3** at 10
million. At that size, ten reordered slots match what plain depth needs **111** slots to
reach ({{eq:diversity-beats-depth}}). That is an eleven-fold boost in effective retrieval
depth from reordering alone, without retrieving anything extra.

## 10. Production Considerations

Measure fan-out width as a main metric. It is the exponent in
{{eq:fanout-amplifies-the-tail}}, and most systems do not record it. Without it, tail
slowdowns look unexplainable when a new feature quietly adds a sixth parallel tool call.

Hedge retrieval, not generation. A hedge costs a duplicate call. Under the expense property
from {{ch:sd-architecture}}, duplicating a retrieval call costs almost nothing.
Duplicating a generation call (a call to a large model) is expensive.

Set the hedge point at roughly the p90 of the dependency, not at a fixed timeout. The p90 is
the time that 90% of calls beat. Hedging at the p90 costs 10% extra load by design, because
only the slowest 10% of calls get a backup. It still captures most of the tail. Hedging at
the p50 (the median) doubles the load for little extra benefit.

Make sure hedges reach independent replicas. A hedge to the same shard does nothing, yet it
looks like a fix. That is worse than no fix, because people stop looking for the real
problem.

Put a cap on the total hedge budget, written as a share of normal load. When the budget runs
out, drop hedges rather than requests. Without a cap, hedging becomes a *positive feedback
loop*, a cycle that feeds itself: the system slows, more calls cross the hedge point, load
rises, and the system slows further. The cap turns a possible collapse into a gentle rise in
tail latency, which is the failure you want if something has to fail.

Record which slot each retrieved document took and whether it helped the answer. This is
cheap. It is a join between the retrieval log and whatever attribution the generation step
already produces. It is also the fastest real-world way to notice that slots four through
ten contribute nothing. That is exactly what {{eq:scale-buys-redundancy-not-coverage}}
predicts, and most teams have never checked.

Report retrieval coverage, not only precision and *recall* (the share of all relevant
documents that you found). Coverage needs you to know which facts an answer required, so
you need a labelled evaluation set. That is expensive. It is also the only thing that would
have caught the decline in {{eq:scale-buys-redundancy-not-coverage}}.

Use diversity reranking before you increase $k$. It is cheaper, it works better as the
corpus grows, and it does not use up context budget.

Re-check the retrieval setup after the corpus grows, not only after the retriever changes.
The corpus is an input to {{eq:scale-buys-redundancy-not-coverage}}, and it changes all the
time without anyone deploying anything.

## 11. Common Mistakes

**Optimising a dependency to fix a fan-out problem.** The reliability you need rises faster
than any dependency can be improved.

**Assuming parallelism helps reliability.** It helps latency. Reliability is a product
either way.

**Hedging to the same replica.** The backup draws from a distribution that is already known
to be slow, so it buys nothing.

**Reading precision@k as a sign of healthy retrieval.** It rises while coverage falls.

**Adding retrieval depth to fix redundancy.** The extra slots fill with more of the same.

**Removing duplicates at index time to save reranking cost.** This destroys the small
differences that made near-duplicates worth keeping.

## 12. Failure Modes

**Silent fan-out growth.** A feature adds one more parallel call. The p99 moves, and no
component's dashboard changes.

**Correlated tail collapse.** Parallel calls share a rate limit or a shard, so they all slow
down together. This breaks both the independence assumption and the hedge.

**Hedge amplification under load.** Hedges fire more often as the system slows. They add
load exactly when there is least to spare. This positive feedback loop needs a hedge budget
cap to break it.

**Coverage decay as the corpus grows.** Answers get steadily worse as the corpus grows,
while every retrieval metric improves.

**Diversity reranking that diversifies noise.** A reranker that maximises how different
documents are, instead of how much new relevant material they add, fills slots with
off-topic documents. By every diversity metric it looks like it is working.

## 13. Alternatives

**Sequential instead of parallel calls.** This removes the slowest-of-many problem and
replaces it with a sum of times. That is worse for latency and the same for reliability. It
is sometimes right when each call depends on the one before anyway.

**Partial results with a deadline.** Return whatever arrived by time $t$ and carry on
without the rest. This turns a latency failure into a coverage failure. That is the right
trade when the missing dependency mattered little. But the answer path must be able to cope
with missing pieces, and that is a design decision you make early or not at all.

**Larger context instead of better selection.** This buys coverage in a straight line
against a problem that gets worse geometrically. {{eq:diversity-beats-depth}} shows that
reordering wins as the corpus grows.

**Hierarchical retrieval.** Retrieve short summaries first, then expand only the useful
ones. In effect this raises $k$ per token and attacks {{eq:context-is-a-budget}} directly.

**Query decomposition.** Send several narrow searches instead of one broad one, so each
sub-query's top-k covers a different fact. This swaps a coverage problem for a fan-out one,
and you now know the fan-out cost is geometric.

## 14. Evaluation

Report tail latency at the request level and at the dependency level, side by side. The gap
between them is the fan-out amplification. It is the number that explains p99s that
otherwise make no sense.

Measure hedge effectiveness as p95 improvement per percent of extra load. A hedge that
improves p95 by 78% for 5% more load is excellent. The same improvement for 100% more load
is really a decision to buy more capacity, dressed up as something else.

Build a coverage evaluation set: questions with a written list of the facts each one needs.
Even a small set helps. Precision and recall cannot detect
{{eq:scale-buys-redundancy-not-coverage}}, and nothing else will.

Track corpus size as an evaluation variable. A retrieval setup that was tested at one corpus
size is not tested at another, and you can predict which way the error will go.

Compare diversity reranking against a larger $k$ at the same context budget, not at the same
number of documents. The budget is the real limit.

## 15. Advanced Concepts

The independence assumption in {{eq:fanout-amplifies-the-tail}} is the model's weakest
point. Real parallel calls share infrastructure, so their latencies are positively
correlated: when one is slow, others tend to be slow too. Correlation *reduces* the maximum
compared with independence. If calls are slow together, the slowest is not much worse than
a single call. So {{eq:fanout-amplifies-the-tail}} is cautious (it overstates the problem)
for latency. It is optimistic for reliability, since correlated failure means the whole
fan-out fails rather than just part of it.

The Zipf assumption in {{eq:scale-buys-redundancy-not-coverage}} matters more than it looks.
How fast coverage decays depends on the *tail index*, which describes how many rare facts
there are. A heavier-tailed prevalence distribution decays faster. A corpus that has been
cleaned of near-duplicates has a lighter tail. So **corpus curation is a retrieval
intervention**. It acts on the exponent rather than on the retriever.

The selectivity function $s(N)$ is the least well-founded part of the model. It encodes the
claim that a larger corpus lets similarity search focus harder on popular material. That is
believable from experience, but as far as the author knows, it has not been measured at
scale. {{sec:19-research-questions}} returns to this.

There is a subtle point in the coverage model. It treats all $F$ facts as equally needed.
Real questions have a core, which the answer fails without, and a periphery, which only adds
detail. The rare facts are not spread evenly between those two groups. Suppose rarity goes
with being peripheral, so the obscure fact is usually the unimportant one. Then coverage
decay matters far less than the numbers suggest. Now suppose rarity goes with *importance*.
That is the case for questions whose whole point is to find something not widely known. Then
the decay is worse than modelled, because the lost facts are exactly the ones the question
was asked to find. Which case a product is in is a question you can test. The effect on how
much any of this matters is large, and you can answer it from a coverage evaluation set at
modest cost.

Finally, {{eq:diversity-beats-depth}} and {{eq:hedging-beats-optimising-dependencies}} have
the same structure. In both, the fix that works acts on the *shape* of a distribution rather
than on its mean. And in both, the fix that fails is the one ordinary optimisation instinct
suggests first.

## 16. Connection to Previous Chapters

{{eq:variance-not-mean-drives-wait}} from {{ch:sd-async}} and
{{eq:fanout-amplifies-the-tail}} are the same insight in two layouts. The shape of the
distribution, not its centre, decides what a user experiences.

{{eq:loop-is-not-a-chain}} from {{ch:ag-loop}} is {{eq:fanout-amplifies-the-tail}} with the
steps side by side instead of end to end. The arithmetic is identical.

{{eq:context-is-a-budget}} from {{ch:mcp-schemas}} is why retrieval depth cannot solve the
coverage problem.

{{eq:semantic-failure-has-no-instrument}} predicted metrics that are accurate but beside the
point. Precision@k is the fourth example this part has produced.

## 17. Exercises

1. For the listing's dependency, find the fan-out width at which the p50 (not the p95)
   first reaches 0.45s. Why does the median move so much later than the tail?

2. Find the hedge point that gives the lowest p95 while adding at most 10% extra load.

3. Change the first listing so the calls are correlated with coefficient $\rho$. At what
   $\rho$ does hedging stop helping?

4. For the listing's parameters, find the corpus size at which diversity reranking on 10
   slots beats plain retrieval on 50.

5. Design a coverage evaluation set for a subject you know: twenty questions, each with a
   list of the facts it needs. How long did it take? What would it cost to keep up to date?

## 18. Interview Questions

1. Every tool in our agent has a p95 under 200ms, and the agent's p95 is 1.6 seconds.
   Explain why.

2. Why does making the slowest dependency faster not fix a fan-out tail?

3. When is hedging free, and when is it unaffordable?

4. Our retrieval precision improved from 40% to 100% after we expanded the corpus. Is that
   good news?

5. You have ten context slots and a ten-million-document corpus. Argue for spending
   engineering effort on reranking rather than on a better embedding model.

## 19. Research Questions

1. How does retrieval selectivity really change with corpus size on real corpora? The $s(N)$
   in {{eq:scale-buys-redundancy-not-coverage}} is believable but unmeasured.

2. Can you estimate fact coverage without a labelled evaluation set? For example, could you
   use some built-in measure of how varied the retrieved set is?

3. What is the right hedging policy when dependencies are correlated, so a hedge may land on
   the same overloaded resource?

4. Does cleaning near-duplicates out of the corpus improve coverage more than diversity
   reranking does? At what corpus size does the order flip?

## 20. Chapter Summary

Fan-out raises the per-call CDF to the $n$-th power ({{eq:fanout-amplifies-the-tail}}), so a
request is fast only if every call is fast. A dependency with a **1.3%** tail produces a
**23.0%** request-level tail at fan-out 20. Meanwhile the dependency's own dashboard, quite
correctly, shows no change.

Making the dependency faster cannot fix this. Fan-out 20 under a 95% budget demands
**99.74%** per-call reliability, against **98.70%** achieved. Hedging can fix it. A duplicate
at 0.18s cuts p95 at fan-out 8 from **1.60s** to **0.36s**. That is a **78%** improvement
for **5%** more load ({{eq:hedging-beats-optimising-dependencies}}).

At scale, retrieval gets more repetitive rather than more complete. Growing a corpus from
1,000 to 10 million documents drives fact coverage from **55.5%** down to **17.2%**, while
precision@10 rises from **4%** to **100%** ({{eq:scale-buys-redundancy-not-coverage}}).

Depth cannot pay for it. Holding coverage flat needs 16,380 tokens against a 12,000 budget
at only 100,000 documents. Diversity reranking can pay for it. The same ten slots gain
**+25.3** points at 10 million documents, matching what plain depth needs **111** slots to
reach ({{eq:diversity-beats-depth}}).

Both results share a structure worth naming, because it comes up far beyond this chapter.
The fix that works acts on the shape of a distribution. The fix that fails is the one an
ordinary optimisation instinct reaches for first. Faster dependencies do not fix fan-out,
and more retrieval does not fix redundancy. In both cases, the reason is the same: the
quantity being optimised was never the one doing the damage.

Carry forward: **hedge the tail rather than optimising the dependency**, and **reorder the
context rather than enlarging it**.

## 21. Further Reading

- {{cite:malkov2020hnsw}}: hierarchical navigable small world graphs. Explains the bimodal
  query latency behind the fan-out tail.
- {{cite:johnson2019faiss}}: similarity search over billions of items. Shows cluster
  structure as a cheap diversity signal.
- {{cite:cemri2025mast}}: a list of the ways multi-agent systems fail. Explains why parallel
  agent calls fail together.
- {{cite:qin2023toolllm}}: large tool collections, where the same repetition problem appears
  in choosing tools.
