---
id: inf-distributed
number: 201
part: XXIII
tier: full
status: draft
requires: [parallelism-dimension-is-an-interconnect-decision, variance-not-mean-drives-wait,
           batch-times-context-is-the-budget, tensor-parallelism-is-in-node]
provides: [affinity-fights-balance, affinity-optimum-moves-with-load,
           parallel-group-is-one-failure-domain, smaller-domains-beat-more-replicas]
citations: [zhong2024distserve, patel2023splitwise, kwon2023pagedattention,
            shoeybi2019megatron]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Explain why *prefix-aware routing* and *load balancing* pull in opposite directions.
  Prefix-aware routing means sending a request to the machine that has already processed
  the start of its prompt. Load balancing means spreading requests evenly. You will
  compute the *affinity* level — how strongly the router prefers the machine holding the
  prefix — that gives the lowest *time-to-first-token* (how long a user waits before the
  first word of the answer appears).
- Show why that best affinity moves as the fleet gets busier, and as prefixes get longer.
  Explain why a fixed affinity weight is therefore wrong at one end of its own day.
- Compute the availability of a *tensor-parallel group* (a set of devices that each hold a
  slice of the same model). Show that it equals the availability of one device raised to
  the *parallelism degree* — the number of devices in the group.
- Work out how much extra redundancy a given parallelism degree forces on you.
- Argue for a topology — a way of arranging the devices — on reliability grounds, not just
  on bandwidth grounds.

## 2. Why This Matters

{{ch:inf-parallelism}} treated a parallel group as a unit that simply works. A
*distributed fleet* — many machines serving one model together — is where that
assumption stops holding. It is also where two new questions appear. You cannot even ask
them when you look at a single node (one machine).

The first question is *routing*: which machine should get each request? Suppose a
request's *prefix* — the start of its prompt — has already been processed somewhere. Then
that machine can skip most of the *prefill*, the first stage where the model reads the
whole prompt. So the router should send the request there. But doing that piles load onto
a few machines, and {{ch:sd-async}} showed what uneven load does to queues.
{{sec:9-practical-example}} finds that prefill saved rises from **203 ms** to **278 ms**
as affinity goes from zero to one. Over the same range, queue wait rises from **1.6 ms**
to **204.8 ms** ({{eq:affinity-fights-balance}}). In plain words: you save about 75
milliseconds of work, but you can add about 200 milliseconds of waiting in line. The best
setting is **0.8** — neither extreme. And it **moves with load**. It sits at 1.0 under
light traffic and at 0.0 under heavy traffic ({{eq:affinity-optimum-moves-with-load}}).

The second question is *failure*. A tensor-parallel group stops if any one member stops.
So its availability is the device availability raised to the degree. A 16-way group has
**16×** the downtime of one device ({{eq:parallel-group-is-one-failure-domain}}). With two
replicas (two full copies of the group), it is **256×** worse than a single device that is
duplicated in the same way. Now arrange the same sixteen devices differently: 4-way tensor
by 4-way pipeline. That layout is **16× better for the same device count**
({{eq:smaller-domains-beat-more-replicas}}).

## 3. Prerequisites

You need {{eq:parallelism-dimension-is-an-interconnect-decision}} and
{{eq:tensor-parallelism-is-in-node}} from {{ch:inf-parallelism}}. Those results chose how
to split a model based on the speed of the links between devices. This chapter adds the
reliability term that they leave out.

{{eq:variance-not-mean-drives-wait}} from {{ch:sd-async}} gives the queueing cost of
*skew* — load that is uneven across machines. That cost is what turns affinity routing
into a trade-off, rather than a free win.

{{eq:batch-times-context-is-the-budget}} from {{ch:inf-gpu-memory}} limits how big a
*prefix cache* each node can hold. (The prefix cache is the stored result of processing a
prompt's start, kept in memory for reuse.) That limit is what makes copying prefixes onto
many machines expensive.

The replay requirement from {{ch:as-state-machines}} — being able to re-run a request
from a saved point — comes back here as a hardware constraint.

## 4. Intuitive Explanation

Two things change when many machines serve a model instead of one. Neither shows up in a
single-node benchmark. Both come from the same shift. A single node has one place to put
a request and one thing that can break. A fleet has many of each. So two questions that
did not exist before become design decisions, with numbers attached.

**The first is that where a request goes matters.**

Most real traffic shares prefixes. A *system prompt* — the fixed instructions placed at the
start of every request — appears on every request. A document under discussion appears on
every request in that conversation. Suppose the machine you route to has already processed
that prefix. Then its *keys and values* (the stored attention data for those tokens, the KV
cache) are already sitting in memory. The request can skip straight to the interesting
part.

So route requests to machines that have their prefix. Obviously.

Except that popular prefixes are popular. Say forty percent of your traffic shares one
system prompt. If you route all of it to the machine holding that prompt, that machine
now has forty percent of your traffic. {{ch:sd-async}} showed exactly what happens to a
queue when load stops being even. It does not get a little worse. It gets much worse,
very fast.

The natural fix is to *replicate*: put the popular prefix on several machines. That
works, but it costs memory. It is the same memory {{ch:inf-gpu-memory}} showed is the
tightest limit on batch size. Copy a prefix onto every machine, and every machine spends
cache space on it. To make room, it has to *evict* (throw out) other prefixes.

So three quantities pull against each other:

- how much prefill you save,
- how uneven your load becomes,
- how much cache you spend on duplicate copies.

The router's affinity setting trades all three. There is a best setting somewhere in the
middle. It is not obvious, and it does not stay put — it moves as the fleet fills up.

**The second thing that changes is what "a failure" means.**

On one machine, one machine fails. In a tensor-parallel group, the model's matrices are
split across every member. So losing any one member stops the whole group. Sixteen devices
are not sixteen chances to keep working. They are sixteen chances to stop. It is like a
string of old Christmas lights: one bulb goes and the whole string goes dark.

The arithmetic is the same product this book has met several times already — the chain
in {{ch:ag-loop}}, the fan-out in {{ch:sd-retrieval-agents}}. Here it says that a group of
sixteen devices, each 99.992% available, is only 99.867% available as a group. That
sounds close. But over a year it means eleven and a half hours of downtime, against
forty-four minutes for one device.

So model parallelism costs you redundancy. You have to buy spare capacity to cover all
those extra chances to stop. And that cost does not appear in any throughput number. The
speedup tables in {{ch:inf-parallelism}} all assume that the group works.

There is also a cost that is special to this kind of workload. When the group goes down,
it takes every in-flight sequence's KV cache with it. That is not just the requests it was
about to serve. It is also the ones that were forty seconds into writing an answer.
Without *replay* (a way to restart those requests automatically), each of them is a
failure the user sees. And there are as many of them as your batch size.

## 5. Formal Explanation

**Routing.** Let a fleet have $N$ nodes. It serves a *prefix catalogue* — the set of
prefixes that appear in traffic. Prefix $i$ takes a share $\sigma_i$ of traffic and
is $\ell_i$ tokens long. An affinity parameter $\alpha \in [0,1]$ slides between two
extremes. At 0 the router spreads requests evenly (uniform routing). At 1 it always sends
a prefix to its one home machine (pinning). Replication — how many nodes hold a copy —
follows $r(\alpha) = N - \alpha(N-1)$. With uniform routing, a prefix must be everywhere
to be found. With pinning, it only needs to be in one place.

Each node must then hold a share $r/N$ of the catalogue. So with a cache of $C$ tokens per
node, the *resident set* (the prefixes actually kept in memory) is the most popular
prefixes that fit in $CN/r$. In plain words: the more copies of each prefix you keep, the
fewer different prefixes fit in the fleet. For a resident prefix, the chance of a *hit* —
landing on a machine that has it — is

$$ h_i(\alpha) \;=\; \alpha \;+\; (1-\alpha)\frac{r(\alpha)}{N} $$

Here is why. Some of the time (a fraction set by the affinity), affinity routing sends the request straight to a
holder. The rest of the time it routes evenly and lands on a holder with probability $r/N$.
The expected prefill saved is $\sum_i \sigma_i h_i \ell_i \pi$, where $\pi$ is the prefill
cost per token.

Load skew also grows with $\alpha$. Call it s(alpha): the busiest node's load divided by the
average. By {{eq:variance-not-mean-drives-wait}}, the queueing term is $\tau\rho/(1-\rho)$
with $\rho = \bar{\rho}\,s(\alpha)$. Here rho is the busiest node's *utilisation* (the
fraction of time it is busy), rho-bar is the average utilisation, and tau is a time
scale. Total time to first token is

$$ T(\alpha) \;=\; \underbrace{\textstyle\sum_i \sigma_i \ell_i \pi - \sum_i \sigma_i h_i(\alpha)\ell_i\pi}_{\text{prefill not saved}} \;+\; \underbrace{\frac{\tau\,\bar{\rho}s(\alpha)}{1 - \bar{\rho}s(\alpha)}}_{\text{queue}} $$ (eq:affinity-fights-balance)

The first term (prefill you did not save) goes down as $\alpha$ grows. The second term
(queue time) goes up. So whenever neither term swamps the other, there is a minimum
somewhere in the middle.

The *comparative static* — how that minimum shifts when conditions change — is what makes
this awkward to run. Differentiate the queue term:

$$ \frac{\partial}{\partial\bar{\rho}}\left(\frac{\partial T}{\partial\alpha}\right) \;>\; 0 $$ (eq:affinity-optimum-moves-with-load)

This holds because $\rho/(1-\rho)$ is *convex*: it curves upward more and more steeply.
So **the extra cost of skew rises with base utilisation.** As a result $\alpha^\star$, the
best affinity, goes down as the fleet fills. A router with a fixed $\alpha$ is set wrong at
one end of its daily cycle. In plain words: a busy fleet cannot afford the queues that a
quiet fleet shrugs off.

**Failure.** Let one device have availability $a$ — the fraction of time it is working. A
parallel group of degree $n$ works only if all its members work:

$$ A(n) \;=\; a^n, \qquad \text{downtime} \;=\; (1 - a^n)\cdot 8760 \;\approx\; n(1-a)\cdot 8760 $$ (eq:parallel-group-is-one-failure-domain)

(8760 is the number of hours in a year, so this gives downtime in hours per year.)

Now add $r$ independent replicas. The service is down only if every replica is down at
once. That gives availability $1 - (1-a^n)^r$. Since $(1-a^n) \approx n(1-a)$, replicated
downtime scales as $n^r$. **The degree sets the base and the replica count sets the
power.** That is why the r=2 column in {{sec:9-practical-example}} shows 256× at degree 16,
not 16×. In plain words: 16 squared is 256. Replicas square the problem rather than
cancelling it.

## 6. Mathematical Foundation

The consequence for topology follows directly. You can arrange sixteen devices as one
16-way tensor group. Or you can arrange them as four 4-way tensor groups, chained into a
4-stage *pipeline* (where each stage holds some of the layers and passes its output to the
next). Both use sixteen devices. But their *failure domains* — the sets of devices that
fail together — are different.

With each arrangement duplicated, the ratio of their yearly downtime is

$$ \frac{(1 - a^{16})^2}{(1 - a^{4})^2} \;\approx\; \left(\frac{16}{4}\right)^2 \;=\; 16 $$ (eq:smaller-domains-beat-more-replicas)

**Sixteen times better reliability for the same device count.** You pay for it only by
choosing a different arrangement of the same hardware. The analysis in
{{ch:inf-parallelism}} would have preferred the 16-way tensor group on a fast link. That is
because it has no *pipeline bubble* — no idle time while later stages wait for earlier
ones. This chapter says that preference has a reliability price. The bandwidth
arithmetic does not include it.

Which effect wins depends on fleet size. With only a handful of groups, the bandwidth term
wins. Eleven hours of downtime a year on one group is bearable. With hundreds of groups,
failures happen all the time rather than now and then. Then the topology that keeps each
failure small — that limits its *blast radius* — wins.

The repair-time lever is worth looking at on its own, because it is not a hardware
purchase. Availability is $a = M/(M + R)$. Here $M$ is the *mean time between failures*
(MTBF), the average time a device runs before it breaks. $R$ is the *repair time*, how
long it takes to get it working again. So $1 - a \approx R/M$, and the group's downtime
scales **in direct proportion to repair time**. Halve the time to detect and replace a
broken device, and you halve downtime at every degree at once. No amount of extra
redundancy does that as cheaply. {{sec:9-practical-example}} finds that cutting repair
from 3.5 hours to 0.5 removes the need for one replica at degree 64. In plain words: a
faster pit crew saves you from buying a spare car.

## 7. Internal Mechanics

**Why the affinity curve is not monotone.** A *monotone* curve only ever goes one way.
This one does not. {{sec:9-practical-example}} shows a dip at $\alpha = 0.2$, and it is a
real effect, not a numerical glitch. At that setting, replication is 13 nodes. That is high
enough that each node must hold most of the catalogue, so it runs out of room and evicts.
But it is low enough that routing still misses 29% of the time. **Partial replication is
the worst of both.** You pay most of the memory cost of replicating, and you get little of
the targeting benefit of pinning.

**Residency versus recency.** A router knows which node last *saw* a prefix. It does not
know whether that node still *holds* it. Eviction quietly turns an affinity hit into a
miss, and the router's estimate of its hit rate drifts away from reality. Systems in which
nodes report what they hold back to the router do much better. The reporting is cheap: a
*bloom filter* per node (a small, compact summary that answers "do you probably hold
this?"), refreshed every so often.

**Affinity makes the fleet stateful.** A *stateful* node is one whose value depends on what
it stores. Under affinity routing, a node's value depends on the prefixes it holds. So
taking one out for maintenance (*draining* it) costs more than its share of capacity. The
prefixes it held must be prefilled again somewhere else. {{ch:inf-kubernetes}} has to plan
around this. It is the main reason model-serving fleets resist the "cattle, not pets"
treatment that *stateless* services get.

**Why a failure destroys in-flight work.** The KV cache lives in device memory on the
group that failed. There is no checkpoint, no saved copy. The cache blocks in
{{cite:kwon2023pagedattention}} are laid out for speed, not for durability. So recovery
means prefilling the prompt again and regenerating every token produced so far. At batch
32, with a mean of 190 tokens already generated per request, one failure costs 32 requests
and 6,080 tokens of redone work.

**Why the queueing cost of skew is convex and the prefill benefit is not.** The two terms
in {{eq:affinity-fights-balance}} have different shapes. That difference is what
guarantees a best point in the middle rather than at one end. Prefill saved has a ceiling:
the total prefill cost. There is only so much work to skip. Once the hit rate reaches one,
there is nothing left to gain. Queueing cost has no ceiling. As utilisation on the hot
node gets close to one, the wait time heads towards infinity. So the benefit levels off
while the cost keeps climbing. Past some affinity, each extra step always costs more than it
gives. **Any system that trades a bounded benefit against an unbounded cost has a best
point in the middle.** Spotting that shape is often faster than computing exactly where
the point lies.

**Disaggregation changes the failure story.** *Disaggregation* means running prefill and
*decode* (the stage that generates the answer one token at a time) on different machines.
{{cite:zhong2024distserve}} and {{cite:patel2023splitwise}} do this. As a result, a
failure on a decode machine does not lose the prefill work. The cache was shipped over, so
it still exists somewhere else. That is a reliability argument for disaggregation. Neither
paper puts it forward, and the throughput comparison in {{ch:inf-batching}} does not
include it.

**Tensor-parallel groups cannot be partly replaced.** The split in
{{cite:shoeybi2019megatron}} makes every *rank* (every member device) hold a slice of every
layer. So a replacement device must load its slice and rejoin the *collective* — the
group's shared communication step — before the group can serve again. Pipeline stages are
independent enough to be swapped one at a time. That is the mechanism behind
{{eq:smaller-domains-beat-more-replicas}}.

## 8. Implementation

The first listing sweeps the router from pure load balancing to full prefix pinning, and
finds the best point in between.

```python {tier=A name=da1}
"""Cache-aware routing and load balancing want opposite things.

Across a fleet, a request whose prefix is already resident on some node can skip most of
its prefill. So the router should send it there.

Two things stop that being free. Sending requests where their prefix lives concentrates
load, and ch:sd-async established what uneven load does to queueing. And a node's cache
is finite: routing uniformly means every node tries to hold every popular prefix, which
does not fit (eq:affinity-fights-balance).

This listing sweeps between pure load balancing and pure prefix pinning and finds the
optimum is at neither end -- and that it moves with fleet load and prefix length.
"""
NODES = 16
CACHE_TOKENS = 9000.0      # prefix tokens one node can keep resident

# Prefix popularity: a few shared system prompts and documents dominate.
# (label, share of requests, prefix tokens)
PREFIXES = [
    ("shared system prompt", 0.44, 1800),
    ("common document A",    0.14, 6200),
    ("common document B",    0.09, 5400),
    ("team template",        0.07, 2900),
    ("long tail",            0.26, 700),
]
PREFILL_MS_PER_TOK = 0.11
DECODE_MS = 4.18
CATALOGUE = sum(t for _, _, t in PREFIXES)


def replication(affinity):
    """How many nodes hold a given prefix. Uniform routing needs it everywhere;
    full affinity needs it in one place."""
    return NODES - affinity * (NODES - 1)


def resident(affinity):
    """Which prefixes fit on a node.

    At replication r each prefix sits on r of NODES nodes, so one node must hold
    a share r/NODES of the catalogue. Low affinity means high replication means
    every node tries to hold everything -- which does not fit. Popular prefixes
    are kept first.
    """
    budget = CACHE_TOKENS * NODES / replication(affinity)
    keep, used = set(), 0.0
    for label, share, toks in sorted(PREFIXES, key=lambda p: -p[1]):
        if used + toks <= budget:
            keep.add(label)
            used += toks
    return keep


def hit_rate_for(affinity, label, share):
    """P(this request lands on a node that has its prefix resident)."""
    if label not in resident(affinity):
        return 0.0
    r = replication(affinity)
    # Affinity routing targets a holder; the residual routes uniformly and hits
    # with probability r/NODES.
    return affinity + (1.0 - affinity) * (r / NODES)


def load_skew(affinity):
    """Busiest node's load over the mean. Pinning a prefix that carries 44% of
    traffic to a subset of nodes concentrates load on them."""
    return 1.0 + affinity * 2.5


def wait_ms(skew, rho_mean=0.28):
    rho = min(0.985, rho_mean * skew)
    return DECODE_MS * rho / (1.0 - rho)


print("A %d-node fleet, %.0f prefix tokens resident per node." % (NODES,
                                                                  CACHE_TOKENS))
print("The prefix catalogue totals %d tokens." % CATALOGUE)
print()
print(f"{'prefix':>24}{'share':>9}{'tokens':>9}{'prefill ms':>13}")
print("-" * 56)
for label, share, toks in PREFIXES:
    print(f"{label:>24}{share:>9.0%}{toks:>9}{toks * PREFILL_MS_PER_TOK:>13.0f}")
mean_prefill = sum(s * t for _, s, t in PREFIXES) * PREFILL_MS_PER_TOK
print()
print(f"mean prefill if nothing is cached: {mean_prefill:.0f} ms")

print()
print()
print("Sweeping affinity from pure load balancing to pure prefix pinning.")
print()
AFF = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]
print(f"{'affinity':>10}{'replication':>13}{'hit rate':>11}"
      f"{'prefill saved':>15}{'load skew':>12}{'queue wait':>13}")
print("-" * 74)
sweep = {}
for a in AFF:
    hr = sum(s * hit_rate_for(a, l, s) for l, s, _ in PREFIXES)
    saved = sum(s * hit_rate_for(a, l, s) * t
                for l, s, t in PREFIXES) * PREFILL_MS_PER_TOK
    sk = load_skew(a)
    w = wait_ms(sk)
    sweep[a] = (hr, saved, sk, w)
    print(f"{a:>10.1f}{replication(a):>13.1f}{hr:>11.1%}{saved:>14.0f}m"
          f"{sk:>12.2f}{w:>12.1f}m")

print()
print()
print("Total time to first token: prefill not saved, plus queue wait.")
print()
print(f"{'affinity':>10}{'prefill ms':>13}{'queue ms':>11}{'TTFT ms':>11}"
      f"{'vs balanced':>14}")
print("-" * 62)
total = {}
for a in AFF:
    hr, saved, sk, w = sweep[a]
    pf = mean_prefill - saved
    total[a] = pf + w
    print(f"{a:>10.1f}{pf:>13.0f}{w:>11.1f}{pf + w:>11.1f}"
          f"{(pf + w) / total[0.0]:>13.2f}x")

best = min(total, key=lambda k: total[k])
print()
print(f"best affinity: {best:.1f} at {total[best]:.1f} ms TTFT")

print()
print()
print("How the optimum moves with fleet load. A busier fleet cannot afford skew.")
print()


def total_at(a, rho_mean):
    saved = sum(s * hit_rate_for(a, l, s) * t
                for l, s, t in PREFIXES) * PREFILL_MS_PER_TOK
    return (mean_prefill - saved) + wait_ms(load_skew(a), rho_mean)


print(f"{'mean utilisation':>18}" + "".join(f"{('a=%.1f' % a):>9}" for a in AFF)
      + f"{'best':>8}")
print("-" * 80)
bestrow = {}
for rho in (0.12, 0.20, 0.28, 0.36, 0.44):
    vals = {a: total_at(a, rho) for a in AFF}
    b = min(vals, key=lambda k: vals[k])
    bestrow[rho] = b
    print(f"{rho:>18.0%}" + "".join(f"{vals[a]:>9.0f}" for a in AFF)
          + f"{b:>8.1f}")

print()
print()
print("And with prefix length, which decides how much a hit is worth.")
print()


def total_scaled(a, scale):
    mp = sum(s * t * scale for _, s, t in PREFIXES) * PREFILL_MS_PER_TOK
    saved = sum(s * hit_rate_for(a, l, s) * t * scale
                for l, s, t in PREFIXES) * PREFILL_MS_PER_TOK
    return mp - saved + wait_ms(load_skew(a))


print(f"{'prefix scale':>14}{'mean prefill':>14}"
      + "".join(f"{('a=%.1f' % a):>9}" for a in AFF) + f"{'best':>8}")
print("-" * 90)
scalebest = {}
for scale in (0.2, 0.5, 1.0, 2.0, 5.0):
    mp = sum(s * t * scale for _, s, t in PREFIXES) * PREFILL_MS_PER_TOK
    vals = {a: total_scaled(a, scale) for a in AFF}
    b = min(vals, key=lambda k: vals[k])
    scalebest[scale] = b
    print(f"{scale:>14.1f}{mp:>13.0f}m"
          + "".join(f"{vals[a]:>9.0f}" for a in AFF) + f"{b:>8.1f}")

print()
print()
print("What the cache capacity does: it is why uniform routing cannot simply")
print("cache everything everywhere.")
print()
print(f"{'cache tokens/node':>19}{'catalogue fits at a=0':>24}"
      f"{'best affinity':>16}")
print("-" * 60)
for cap in (2000.0, 4500.0, 9000.0, 17000.0, 40000.0):
    CACHE_TOKENS = cap
    fits = CATALOGUE <= cap
    vals = {a: total_at(a, 0.28) for a in AFF}
    b = min(vals, key=lambda k: vals[k])
    print(f"{cap:>19.0f}{('yes' if fits else 'no'):>24}{b:>16.1f}")
CACHE_TOKENS = 9000.0

print(f"""
The sweep is the conflict in one table. Raising affinity from {0.0:.1f} to {1.0:.1f}
takes replication from {replication(0.0):.0f} nodes per prefix to
{replication(1.0):.0f}, the hit rate from {sweep[0.0][0]:.1%} to {sweep[1.0][0]:.1%},
and prefill saved from {sweep[0.0][1]:.0f}ms to {sweep[1.0][1]:.0f}ms.

It also takes load skew from {sweep[0.0][2]:.2f} to {sweep[1.0][2]:.2f}, and queue wait
from {sweep[0.0][3]:.1f}ms to {sweep[1.0][3]:.1f}ms
(eq:affinity-fights-balance). **Both columns are real and they point in opposite
directions.**

Prefix affinity is not load balancing with a cache benefit attached. It is a trade of
queueing behaviour for prefill, and ch:sd-async established precisely how expensive
queueing gets when load stops being even.

The total column resolves it at **{best:.1f}**, giving {total[best]:.1f}ms against
{total[0.0]:.1f}ms for pure balancing and {total[1.0]:.1f}ms for pure pinning.
**Neither extreme is right.**

The curve is not monotone, and the dip at {0.2:.1f} is worth explaining rather than
smoothing away. At that affinity replication is {replication(0.2):.0f} nodes, which is
low enough that each node must hold {CACHE_TOKENS * NODES / replication(0.2):.0f}
tokens of catalogue and high enough that it still misses on
{1 - sweep[0.2][0]:.0%} of requests. **Partial replication is the worst of both**: it
pays most of the capacity cost of replicating and gets little of the targeting benefit
of pinning. A router configured half-way between the two strategies without
understanding which regime it is in can land here, and the symptom is a hit rate lower
than either pure strategy would give.

The utilisation table shows the optimum is not a constant. At {0.12:.0%} mean
utilisation the best affinity is {bestrow[0.12]:.1f}; at {0.44:.0%} it is
{bestrow[0.44]:.1f}.

The reason is that the queueing term is convex: at low utilisation a hot node absorbs
the extra work and skew costs almost nothing, while near saturation the same skew costs
a great deal. **The correct router behaviour is therefore load-dependent** -- lean on
affinity when there is headroom, fall back to balancing when there is not -- and a
router with a fixed affinity weight is wrong at one end of its own day.

The prefix-length table is the other axis, and it gives a rule that needs no arithmetic:
at {0.2:.1f} times these prefix lengths the best affinity is {scalebest[0.2]:.1f}, and
at {5.0:.1f} times it is {scalebest[5.0]:.1f}. **The longer the shared prefix, the more
skew is worth tolerating.**

A deployment where every request carries a two-thousand-token system prompt should route
aggressively by affinity. One with short, unique prompts should not build the
infrastructure at all.

The capacity table explains why uniform routing cannot simply sidestep this by caching
everything on every node. The catalogue is {CATALOGUE} tokens; a node holding
{CACHE_TOKENS:.0f} cannot keep all of it, so at low affinity the least popular prefixes
are evicted everywhere and their hits are lost. **Cache capacity is what makes
replication expensive**, and it is the term that converts this from a load-balancing
question into a placement one.

Two implementation notes. The hit rate depends on the prefix being *resident*, not on
its having been seen -- so an eviction on the target node silently converts an affinity
hit into a miss, and the router cannot tell without asking. And affinity routing makes
the fleet stateful: a node's value depends on what it holds, so draining one for
maintenance costs more than its capacity share, which ch:inf-kubernetes has to plan
around.""")
```

## 9. Practical Example

Here is a 16-node fleet with a *concentrated* prefix catalogue — a few prefixes take most
of the traffic:

```
  affinity  replication   hit rate  prefill saved   load skew   queue wait
--------------------------------------------------------------------------
       0.0         16.0      84.0%           203m        1.00         1.6m
       0.2         13.0      71.4%           172m        1.50         3.0m
       0.4         10.0      72.1%           198m        2.00         5.3m
       0.6          7.0      77.5%           216m        2.50         9.8m
       0.8          4.0      85.0%           237m        3.00        21.9m
       1.0          1.0     100.0%           278m        3.50       204.8m
```

Prefill saved rises from **203 ms** to **278 ms**. Queue wait rises from **1.6 ms** to
**204.8 ms** ({{eq:affinity-fights-balance}}). **Both columns are real, and they point in
opposite directions.**

```
  affinity   prefill ms   queue ms    TTFT ms   vs balanced
--------------------------------------------------------------
       0.0           76        1.6       77.4         1.00x
       0.2          106        3.0      109.2         1.41x
       0.4           80        5.3       85.3         1.10x
       0.6           63        9.8       72.4         0.94x
       0.8           42       21.9       63.7         0.82x
       1.0            0      204.8      204.8         2.65x
```

The best setting is **0.8**, at **63.7 ms** to first token. Compare **77.4** for pure
balancing and **204.8** for pure pinning. In plain words: the middle setting beats even
balancing by about 18%, and beats pinning by more than three times. The dip at 0.2 is
partial replication being the worst of both, as section 7 explained.

And the best setting moves:

```
  mean utilisation    a=0.0    a=0.2    a=0.4    a=0.6    a=0.8    a=1.0    best
--------------------------------------------------------------------------------
               12%       76      107       81       64       44        3     1.0
               20%       77      108       83       67       48       10     1.0
               28%       77      109       85       72       64      205     0.8
               36%       78      111       91      100      316      274     0.0
               44%       79      114      111      337      316      274     0.0
```

It goes **from 1.0 at light load to 0.0 at heavy load**
({{eq:affinity-optimum-moves-with-load}}), because the queueing term is convex. A router
with a fixed affinity weight is wrong at one end of its own day.

Prefix length moves it the other way:

```
  prefix scale  mean prefill    a=0.0    a=0.2    a=0.4    a=0.6    a=0.8    a=1.0    best
------------------------------------------------------------------------------------------
           0.2           56m       17       24       21       22       30      205     0.0
           1.0          278m       79      111       85       72       64      205     0.8
           5.0         1392m      381      534      405      323      231      205     1.0
```

**The longer the shared prefix, the more skew is worth putting up with.** A deployment
with a two-thousand-token system prompt on every request should route by affinity hard.
One with short, unique prompts should not build the routing machinery at all.

The second listing turns to failure.

```python {tier=A name=da2}
"""Model parallelism multiplies the failure rate, and replication has to pay for it.

A tensor-parallel group is one machine as far as failure is concerned: lose any device
and the whole group stops, because the layer's matrices are split across all of them.

So splitting a model across n devices multiplies its failure rate by n, and the
availability of the group is the device availability raised to the n
(eq:parallel-group-is-one-failure-domain).

That is the same product that has appeared throughout this book -- ch:ag-loop's chain,
ch:sd-retrieval-agents's fan-out -- arriving as a hardware reliability question. This
listing measures what it costs and what replication has to do about it.
"""
import math

MTBF_HOURS = 42000.0        # mean time between failures for one device
REPAIR_HOURS = 3.5          # time to detect, drain, and replace
DEVICE_AVAIL = MTBF_HOURS / (MTBF_HOURS + REPAIR_HOURS)
DEGREES = [1, 2, 4, 8, 16, 32, 64]
TARGET = 0.99999


def group_avail(n):
    return DEVICE_AVAIL ** n


def group_mtbf(n):
    return MTBF_HOURS / n


print("One device: MTBF %.0f hours, repair %.1f hours, availability %.5f."
      % (MTBF_HOURS, REPAIR_HOURS, DEVICE_AVAIL))
print()
print("A tensor-parallel group fails when ANY member fails.")
print()
print(f"{'degree':>8}{'group MTBF hrs':>17}{'group availability':>21}"
      f"{'downtime hrs/yr':>18}{'vs 1 device':>14}")
print("-" * 80)
tab = {}
for n in DEGREES:
    a = group_avail(n)
    down = (1.0 - a) * 8760.0
    tab[n] = (group_mtbf(n), a, down)
    print(f"{n:>8}{group_mtbf(n):>17.0f}{a:>21.5f}{down:>18.1f}"
          f"{down / tab[1][2]:>13.1f}x")

print()
print()
print("Downtime per year against replica count. This is the continuous form of")
print("the redundancy question -- integer replicas make the threshold coarse.")
print()
print(f"{'degree':>8}" + "".join(f"{('r=%d' % r):>16}" for r in (1, 2, 3))
      + f"{'r=2 vs degree 1':>18}")
print("-" * 74)
down = {}
for n in DEGREES:
    av = group_avail(n)
    row = [(1.0 - av) ** r * 8760.0 for r in (1, 2, 3)]
    down[n] = row
    print(f"{n:>8}" + "".join(f"{v:>15.4f}h" for v in row)
          + f"{row[1] / down[1][1]:>17.0f}x")

print()
print()
print("Replicas needed to hold a %.3f%% target." % (TARGET * 100))
print()
print(f"{'degree':>8}{'group avail':>14}{'replicas':>11}"
      f"{'devices total':>16}{'redundancy':>13}")
print("-" * 64)
need = {}
for n in DEGREES:
    av = group_avail(n)
    r = 1
    while 1.0 - (1.0 - av) ** r < TARGET and r < 40:
        r += 1
    need[n] = (r, r * n)
    print(f"{n:>8}{av:>14.5f}{r:>11}{r * n:>16}"
          f"{(r - 1) / float(r):>12.0%}")

print()
print()
print("How repair time moves it. Faster replacement is the cheapest lever,")
print("because it acts on every degree at once.")
print()
print(f"{'repair hours':>14}" + "".join(f"{('d=%d' % n):>10}" for n in
                                        (4, 8, 16, 32, 64)))
print("-" * 66)
rep = {}
for rh in (0.5, 1.0, 3.5, 8.0, 24.0):
    av = MTBF_HOURS / (MTBF_HOURS + rh)
    row = []
    for n in (4, 8, 16, 32, 64):
        a = av ** n
        r = 1
        while 1.0 - (1.0 - a) ** r < TARGET and r < 40:
            r += 1
        row.append(r)
    rep[rh] = row
    print(f"{rh:>14.1f}" + "".join(f"{v:>10}" for v in row))
print()
print("(replicas needed to hold the target)")

print()
print()
print("And the part that is easy to miss: a partial failure does not merely stop")
print("the group, it drops every in-flight sequence's KV cache.")
print()
BATCH = 32
MEAN_DONE = 190          # tokens already generated when the failure lands
STEP_MS = 4.18
print(f"{'degree':>8}{'failures/yr':>14}{'sequences lost/yr':>20}"
      f"{'tokens recomputed/yr':>23}")
print("-" * 68)
loss = {}
for n in DEGREES:
    f_per_yr = 8760.0 / group_mtbf(n)
    seqs = f_per_yr * BATCH
    toks = seqs * MEAN_DONE
    loss[n] = (f_per_yr, seqs, toks)
    print(f"{n:>8}{f_per_yr:>14.2f}{seqs:>20.0f}{toks:>23.0f}")

print()
print()
print("Pipeline parallelism has the same exposure per group but smaller groups")
print("are possible, because stages can be replicated independently.")
print()
print(f"{'topology':>34}{'failure domain':>17}{'availability':>15}"
      f"{'downtime at r=2':>18}")
print("-" * 84)
TOPO = [
    ("16-way tensor, one group",        16),
    ("8-way tensor x 2-way pipeline",    8),
    ("4-way tensor x 4-way pipeline",    4),
    ("2-way tensor x 8-way pipeline",    2),
]
for label, dom in TOPO:
    a = group_avail(dom)
    print(f"{label:>34}{dom:>17}{a:>15.5f}"
          f"{(1.0 - a) ** 2 * 8760.0:>17.4f}h")

print(f"""
The first table is the multiplication. A device with a {MTBF_HOURS:.0f}-hour MTBF and
{DEVICE_AVAIL:.5f} availability, put into a {16}-way tensor-parallel group, gives that
group an availability of {tab[16][1]:.5f} and
{tab[16][2]:.1f} hours of downtime a year against a single device's
{tab[1][2]:.1f} (eq:parallel-group-is-one-failure-domain).

**Sixteen times the downtime, because the group fails if any member does.** That is
ch:ag-loop's chain and ch:sd-retrieval-agents's fan-out in a rack: a product of
per-component reliabilities, and the exponent is the parallelism degree.

The downtime table prices it continuously. With {2} replicas, a degree-{1} service is
down {down[1][1]:.4f} hours a year and a degree-{16} service is down
{down[16][1]:.4f} -- **{down[16][1] / down[1][1]:.0f} times more**, because squaring a
worse number leaves a worse number.

The replica table converts that into hardware. Holding a {TARGET:.3%} target needs
{need[1][0]} replicas at degree 1 and {need[64][0]} at degree {64}, which is
{need[64][1]} devices for {64} devices of capacity --
{(need[64][0] - 1) / float(need[64][0]):.0%} redundancy.

**Model parallelism does not merely cost communication; it costs redundancy**, and the
redundancy cost is the one that does not appear in any throughput benchmark.
ch:inf-parallelism's speedup tables are all computed on a group that is assumed to
work.

The repair table is the cheapest available lever, and it is worth noticing that it is
not a hardware lever. At degree {64}, cutting repair time from {3.5:.1f} hours to
{0.5:.1f} takes the replicas needed from {rep[3.5][4]} to {rep[0.5][4]}; at
{24.0:.0f} hours it would take {rep[24.0][4]}. At degree {32} the same cut takes it
from {rep[8.0][3]} to {rep[0.5][3]}.

**Detection and replacement speed buys redundancy across every degree at once**, which
makes it the highest-leverage reliability investment in a model-parallel fleet --
automated draining, hot spares, and fast health detection rather than more hardware.

The in-flight table is the cost nobody budgets for. A failure does not merely stop the
group; it destroys the KV cache of every sequence in flight. At degree {16} that is
{loss[16][0]:.2f} failures a year, each dropping {BATCH} sequences that have already
generated {MEAN_DONE} tokens -- {loss[16][2]:.0f} tokens a year recomputed, and
{loss[16][1]:.0f} user-visible request failures unless something replays them.

**This is where ch:as-state-machines's replay requirement becomes a hardware
constraint.** A serving system without request-level replay converts every hardware
failure into a batch of user-visible errors, and the batch size is the batch size.

The topology table is the design response. A {16}-way tensor group has availability
{group_avail(16):.5f} and, duplicated, {(1 - group_avail(16)) ** 2 * 8760.0:.4f} hours
of annual downtime. Splitting the same sixteen devices as {4}-way tensor by {4}-way
pipeline gives each failure domain availability {group_avail(4):.5f} and
{(1 - group_avail(4)) ** 2 * 8760.0:.4f} hours --
**{((1 - group_avail(16)) ** 2) / ((1 - group_avail(4)) ** 2):.0f} times better for the
same device count**.

That is a real argument for pipeline parallelism that ch:inf-parallelism's
communication analysis does not contain: **smaller failure domains**. A pipeline stage
can be replaced independently while tensor-parallel ranks cannot, so the topology
decision has a reliability term alongside the bandwidth one -- and on a large fleet the
reliability term is frequently the larger.""")
```

A tensor-parallel group fails when any member fails:

```
  degree   group MTBF hrs   group availability   downtime hrs/yr   vs 1 device
--------------------------------------------------------------------------------
       1            42000              0.99992               0.7          1.0x
       4            10500              0.99967               2.9          4.0x
      16             2625              0.99867              11.7         16.0x
      64              656              0.99468              46.6         63.8x
```

That is **sixteen times the downtime at degree 16** — 11.7 hours a year, against 44
minutes for one device ({{eq:parallel-group-is-one-failure-domain}}).

Replication makes the gap bigger rather than fixing it:

```
  degree             r=1             r=2             r=3   r=2 vs degree 1
--------------------------------------------------------------------------
       1         0.7299h         0.0001h         0.0000h                1x
       4         2.9194h         0.0010h         0.0000h               16x
      16        11.6717h         0.0156h         0.0000h              256x
      64        46.5937h         0.2478h         0.0013h             4075x
```

At two replicas, degree 16 is **256×** worse than degree 1, and degree 64 is **4075×**
worse. That is because the degree sets the base and the replica count sets the power.

```mermaid {#fig:domains caption="A tensor-parallel group is one failure domain: availability is the device availability raised to the degree. Rearranging the same devices into smaller domains improves reliability without buying anything."}
flowchart TD
  A["16 devices"] --> B["one 16-way tensor group<br/>0.99867, 0.0156h at r=2"]
  A --> C["4x4-way tensor,<br/>4-stage pipeline<br/>0.99967, 0.0010h at r=2"]
  B --> D["16x worse<br/>same hardware"]
  C --> D
```

Repair time is the cheapest lever:

```
  repair hours       d=4       d=8      d=16      d=32      d=64
------------------------------------------------------------------
           0.5         2         2         2         2         2
           3.5         2         2         2         2         3
          24.0         2         3         3         3         4
```

The table shows how many replicas you need at each degree and repair time. Faster repair
works on every degree at once. And it is an investment in operations — people, tools,
spare parts on the shelf — not in hardware.

Now the in-flight cost that nobody budgets for. At degree 16 there are **3.34 failures a
year**. Each one drops **32 sequences** that have each generated 190 tokens. That adds up
to **107 user-visible failures a year**, unless something replays them.

And the topology response. A 16-way tensor group gives **0.0156 h** of yearly downtime at
two replicas. A 4-way tensor by 4-way pipeline layout gives **0.0010 h** — **16× better for
the same device count** ({{eq:smaller-domains-beat-more-replicas}}).

## 10. Production Considerations

Make affinity depend on load. A single fixed weight is wrong at one end of the daily
cycle. The router should relax towards balancing as utilisation rises. You can compute the
crossover point from {{eq:affinity-optimum-moves-with-load}}.

Have nodes report what is actually in their cache, rather than guessing from what they saw
recently. Eviction quietly turns hits into misses, and a bloom filter sent every so often
is cheap.

Measure your prefix distribution before you build affinity routing at all. If prefixes
are short or unique, the machinery is wasted. The prefix-scale table gives the threshold.

Choose the topology on reliability as well as bandwidth. On a large fleet the failure term
usually wins, and {{eq:smaller-domains-beat-more-replicas}} costs you nothing extra in
hardware.

Invest in faster detection and replacement before you buy replicas. It works on every
degree at once, and it is the only lever here that is not hardware.

Build request-level replay. Without it, every hardware failure produces a batch of errors
that users see — and the size of that batch is your batch size.

Place replicas across *correlated-failure boundaries*, and know where those boundaries
are. A correlated failure is one where several things break together for one shared
reason. Two replicas in one *chassis* (the same physical box) are not really two replicas.
The availability arithmetic assumes the devices fail independently. Shared power and
cooling do not give you that independence.

Count the drain cost of a stateful node. Removing a node from an affinity-routed fleet
costs more than its share of capacity. Size your maintenance windows to cover the
re-prefill.

## 11. Common Mistakes

**A fixed affinity weight.** It is wrong at one end of the daily load cycle. And the end
where it is wrong is the busy one, where being wrong costs the most.

**Guessing residency from recency.** Eviction breaks that guess without telling anyone.

**Assuming replication fixes model-parallel fragility.** It squares a worse number.

**Choosing topology on bandwidth alone.** On a large fleet, the reliability term is often
bigger.

**Treating a serving node as stateless.** Affinity routing makes it stateful, so draining
it costs more than its capacity.

**Not building replay.** This turns each hardware failure into a batch of errors users
see. The size of that batch is set by your batch size, not by anything the user did.

## 12. Failure Modes

**Affinity-induced hotspot cascade.** A popular prefix pins traffic to one node. The node
saturates, its queue grows, and requests *time out* (give up after waiting too long). All
the while the rest of the fleet sits idle.

**Silent hit-rate collapse after a cache-size change.** A configuration change shrinks the
number of prefixes each node can keep. The affinity router keeps routing the same way. So
prefill cost goes up, even though nothing about the routing changed.

**Correlated device failure.** The availability model assumes devices fail independently.
But a shared *power rail* (power supply line), cooling zone, or firmware bug can take out a
whole group at once. Replicating within that shared domain buys you nothing.

**Rejoin storm.** A replacement device in a large tensor group must load its slice of the
weights before the group can serve. If several replacements happen at the same time, they
can ask for more weight data than the *fabric* (the network linking the devices) can
deliver. That stretches out an outage that the hardware swap had already fixed.

**Replica cache divergence.** Under affinity routing, replicas end up holding different
prefixes. So losing one costs a burst of prefill on top of the lost capacity. And that
burst is biggest exactly when affinity is doing the most good.

**Drain-induced re-prefill spike.** Taking a node out for maintenance moves its prefixes
elsewhere. The resulting burst of prefill can be bigger than the *chunking budget* from
{{ch:inf-batching}} — the amount of prefill work the batch scheduler can mix in per step
— can absorb.

## 13. Alternatives

**Pure load balancing.** This is correct when prefixes are short or unique, and the
prefix-scale table tells you exactly when. It is also the right default while a fleet is
small enough that the routing machinery would cost more than the prefill it saves.

**Consistent hashing on prefix.** *Consistent hashing* sends each prefix to a node chosen
by a fixed formula, so the same prefix always lands in the same place. It is a common way
to get high affinity with little routing state, and it needs no central record of what
each node holds. But it inherits the hotspot problem in full. *Bounded-load* versions cap
the share any single node can take, and that cap is what makes them usable in practice.
That cap is the same load-dependent relaxation that {{eq:affinity-optimum-moves-with-load}}
argues for. It is just built into the hashing layer instead of the router.

**Global prefix cache in shared storage.** Instead of routing the request to the node
that holds the cache, you fetch the cache to wherever the request goes. That fully
separates routing from residency, so the router can balance load freely. The price is the
transfer: {{ch:inf-gpu-memory}}'s 419 MB per 3200-token prefix. So it works inside one
*rack* (one cabinet of machines with fast local links) but not beyond it. It turns a
routing problem into a bandwidth problem.

**Smaller parallel groups with more replicas.** This is the
{{eq:smaller-domains-beat-more-replicas}} answer. Its cost is pipeline bubbles.

**Fewer, larger nodes.** Use devices with more memory, so you need a lower parallelism
degree. That removes the reliability problem instead of patching it. It is the cleanest
answer when such hardware exists. It also removes the fast-link requirement from
{{ch:inf-parallelism}}. That is a second saving, and it is rarely counted when people
decide what to buy.

## 14. Evaluation

Report prefix hit rate and load skew together. Either one alone tells you little. The pair
together shows where you stand in the routing trade.

Measure time-to-first-token separately for popular and rare prefixes (by *popularity
bucket*). Affinity routing helps popular prefixes and can hurt rare ones. A single average
hides both effects.

Report availability per group, not per device. The group is the unit that fails. The
per-device number looks too good, by a factor equal to the parallelism degree.

Publish the replica placement map, laid against the correlated-failure boundaries it is
meant to cross. Every calculation here assumes independence. That assumption is the one
most easily broken — for example by a routine rack consolidation that nobody linked to
serving availability.

Track how many in-flight requests each failure loses, and compare it with how many were
replayed. The gap is your count of failures that users see.

Measure *mean time to replacement* as a key operational metric in its own right. It feeds
every redundancy calculation here, and it is usually estimated rather than measured.

## 15. Advanced Concepts

The independence assumption in {{eq:parallel-group-is-one-failure-domain}} is the weakest
part of the failure model. And it fails in the expensive direction. Devices in one group
share a chassis, a power supply, a cooling zone and a firmware version. So their failures
are *positively correlated*: when one fails, others are more likely to fail too.
Correlation makes $A(n)$ *better* than $a^n$ for a single group. Several devices failing
together is one outage, not several. But it makes replication *worse*, because replicas
placed inside the same correlated domain fail together. The practical rule is that
replicas must sit on opposite sides of the correlation boundary. Finding that boundary is
a datacentre question, not a serving one.

The routing model treats the prefix catalogue as fixed. Real catalogues *churn* — they
turn over. Documents enter and leave conversations. System prompts get new versions. A
prefix that was popular this morning is cold this afternoon. So the resident set changes
over time. And the best affinity depends on how fast the catalogue churns, as well as on
load and prefix length. A fast-churning catalogue argues for lower affinity. Pinning
traffic to a node that is about to hold a stale prefix makes you pay twice.

The redundancy arithmetic also assumes replicas are interchangeable. Affinity routing
breaks that. Two replicas of a parallel group hold different prefix caches. So losing one
does more than halve capacity. It also loses whatever prefixes only that replica held, and
the survivor must prefill them again. **Affinity routing and replication interact
badly.** The more the replicas' caches differ, the more a failure costs beyond its share
of capacity. And the effect is largest exactly where affinity is most valuable. A fleet
running high affinity has two choices. It can copy cache contents across failure domains
on purpose, and accept the memory cost. Or it can accept that a failure brings a burst of
prefill as well as a loss of capacity.

There is one combination this chapter does not settle: affinity routing together with
disaggregation. With prefill and decode on separate machines, the prefix cache lives on
the prefill machines. The decode machines hold no prefix state. So affinity applies only
to the prefill fleet, and load balancing applies freely to decode. That split removes most
of the tension in {{eq:affinity-fights-balance}}, because the two goals now apply to
different machines. It is a stronger argument for disaggregation than either the
throughput argument or the reliability one. Whether it survives the cost of moving the KV
cache, at realistic prefix sizes, has not been measured.

## 16. Connection to Previous Chapters

{{eq:variance-not-mean-drives-wait}} from {{ch:sd-async}} is what makes affinity a
trade-off rather than a free improvement. The convex shape of the queueing term is why
{{eq:affinity-optimum-moves-with-load}} holds.

{{eq:batch-times-context-is-the-budget}} from {{ch:inf-gpu-memory}} limits the prefix
cache. That limit is what makes replication expensive rather than free.

{{eq:parallelism-dimension-is-an-interconnect-decision}} from {{ch:inf-parallelism}} chose
a topology on bandwidth. {{eq:smaller-domains-beat-more-replicas}} adds the reliability
term it left out.

{{eq:loop-is-not-a-chain}} from {{ch:ag-loop}} appears for the fourth time in this book,
now as hardware availability. The product form is the same. Only the parts being
multiplied are different.

## 17. Exercises

1. For a catalogue with just two prefixes, derive the affinity at which the prefill
   savings and the queueing cost change at the same rate (have equal derivatives).

2. Take a 32-way tensor group of devices with a 30,000-hour MTBF and a 2-hour repair
   time. Compute the group availability, and the downtime with two replicas.

3. Using the parameters in {{ch:inf-parallelism}}, find the fleet size at which the
   reliability term in the topology decision becomes bigger than the bandwidth term.

4. Model prefix catalogue churn. Find how much it lowers the best affinity.

5. For a deployment you can access, measure the prefix distribution. What affinity would
   you choose? How would you make it depend on load?

## 18. Interview Questions

1. Why is it a bad idea to route every request to the node that holds its prefix?

2. Our affinity router works well overnight and badly at peak times. Explain why.

3. Sixteen GPUs, each 99.99% available, run one model. What is the model's availability?

4. Would you rather have one 16-way tensor group, or four 4-way groups in a pipeline? On
   what grounds?

5. A GPU fails in the middle of a batch. What did the users see, and what would have
   prevented it?

6. We run two replicas of a 16-way group, and our availability is still worse than a
   duplicated single device. Is that expected? By how much?

## 19. Research Questions

1. Disaggregation puts the cache on a separate fleet. How much of the tension in
   {{eq:affinity-fights-balance}} does that remove, after paying the cost of moving the
   KV cache?

2. What is the right online policy — one that adjusts as traffic comes in — for adapting
   affinity to load? How does it behave when load swings up and down?

3. In practice, how correlated are device failures within one chassis? Where should the
   boundaries for replica placement be drawn?

4. Can you predict which prefixes each node holds well enough to route on, without each
   node reporting its contents?

## 20. Chapter Summary

Prefix affinity and load balancing want opposite things. Across a 16-node fleet, raising
affinity from 0 to 1 lifts prefill saved from **203 ms** to **278 ms**. It also lifts
queue wait from **1.6 ms** to **204.8 ms** ({{eq:affinity-fights-balance}}). The best
setting is **0.8**, at **63.7 ms**. Compare **77.4** for balanced routing and **204.8** for
pinned routing.

That best setting does not stay put. Because the queueing term is convex, it moves from
**1.0** at 12% utilisation to **0.0** at 44% ({{eq:affinity-optimum-moves-with-load}}).
Prefix length moves it the other way — 0.0 for short prefixes, 1.0 for long ones. **A
fixed affinity weight is wrong at one end of its own day.**

A tensor-parallel group is one failure domain. Its availability is $a^n$. So a 16-way
group has **16×** the downtime of one device
({{eq:parallel-group-is-one-failure-domain}}), and **256×** at two replicas. Each failure
also wipes out every in-flight sequence's cache. That means **107 user-visible failures a
year** at degree 16, if you have no replay.

The answer is topology rather than more redundancy. Sixteen devices arranged as 4-way
tensor by 4-way pipeline give **0.0010 h** of yearly downtime, against **0.0156 h** for
one 16-way group. That is **16× better for the same hardware**
({{eq:smaller-domains-beat-more-replicas}}). And faster repair is cheaper than either,
because it works on every degree at once.

Both halves of this chapter describe costs that you cannot see by measuring one node, and
that a fleet pays all the time. Prefix affinity is not even a question until there is
somewhere else to send a request. Failure domains are not a question until a group is one
of many. So a serving design that was tested on one node and then scaled out carries two
decisions nobody looked at. Both of them have best settings that move with conditions,
rather than sitting at a default.

Carry forward: **the router's affinity is a function, not a constant**, and **the failure
domain is the parallel group, not the device**.

## 21. Further Reading

- {{cite:zhong2024distserve}} — disaggregation. Neither this paper nor {{ch:inf-batching}}
  brings out what it means for reliability.
- {{cite:patel2023splitwise}} — fleets of mixed hardware, and splitting the prefill and
  decode phases as a way of designing a fleet.
- {{cite:kwon2023pagedattention}} — the cache blocks that a failure destroys.
- {{cite:shoeybi2019megatron}} — why tensor-parallel ranks cannot be replaced one at a
  time on their own.
