---
id: q-runtimes
number: 144
part: XV
tier: full
status: draft
requires: [q-memory-math, q-gguf, q-activation-kv]
provides: [scheduling-policy, continuous-batching, chunked-prefill-scheduling,
           preemption-policy, wasted-work-fraction, regime-not-runtime]
citations: [kwon2023pagedattention, pope2022inference, dao2022flash,
            leviathan2023speculative, dettmers2023case4bit]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Explain why different *scheduling policies* give different throughput, without
  talking about kernels at all. (A scheduling policy is the rule a server uses to
  decide which requests run when. *Throughput* is how many requests it finishes
  per second.)
- Spot the stall that continuous batching introduces, and work out what fixing it
  costs.
- Describe the three things a runtime can do when the cache fills up, and work out
  which one is right from a ratio of hardware speeds.
- Measure **wasted work** — computation that gets thrown away — rather than just
  counting preemptions.
- Choose a runtime (the software that loads and serves a model) by **which regime
  its defaults assume**, rather than by its feature list. A *regime* here means
  the kind of situation it is built for, such as one user or hundreds.

## 2. Why This Matters

**This chapter is the one most at risk of turning into a catalogue** — a list of
products and their features. Such a list would be out of date before it was
useful. So this chapter is about the two things that do not change: **how work is
scheduled**, and **what happens when memory runs out.**

{{sec:9-practical-example}} simulates three scheduling policies. It uses one
workload, one set of hardware constants, and identical kernels (the low-level GPU
programs that do the maths). **Static batching reaches 2.58 requests per second.
Continuous batching reaches 5.00.** That is **1.94×** — nearly double. The only
change is that continuous batching reuses a finished sequence's slot
immediately, instead of waiting.

**The latency difference is even larger than the throughput one.** Look at *time
to first token* (TTFT): how long a user waits before the first word of the answer
appears. It is **34,701 ms** under static batching, against **130 ms** under
continuous batching. That is a factor of **267**. Under static batching, a
request that arrives one step after a batch starts must wait for the whole batch
to finish. In plain words: 35 seconds of waiting versus about a tenth of a second.

**Then comes the problem continuous batching creates.** Letting a new request in
means *prefilling* it — reading its whole prompt. While that runs, every
sequence that is *decoding* (writing out its answer) is stopped. The measured
worst stall is **1,472 ms**. That is one and a half seconds during which every
streaming user's output freezes, because somebody else sent a long prompt.

**Chunked prefill cuts that to 57 ms**, a factor of **26** smaller. It does this
by reading the long prompt in small pieces between decode steps. But it costs
TTFT: **130 → 187 ms**. **This is a real trade, with no side that wins on
everything**, so runtimes expose it as a dial you set.

**Then comes the behaviour that defines a runtime under load: what it does when
the cache fills.** (The *cache* is the KV cache, the stored keys and values for
every active request.) Rejection completes **487 of 500** requests. Recompute
completes all 500, but **throws away 33.9% of all the prefill work it did**. Swap
completes all 500 and wastes **none**, paying for memory transfers instead.

> **Preemption is not a feature to optimise. It is a symptom of being
> under-provisioned** — at four times the cache, the recompute policy preempts
> **zero** times and wastes **0.0%**.

*Preemption* means pausing or evicting a running request to make room for
others. *Under-provisioned* means you did not buy enough memory. In plain words:
if you keep having to kick people out of the room, the fix is a bigger room.

{{maturity:ESTABLISHED}} Continuous batching, paged allocation.
{{maturity:MATURE}} Chunked prefill, preemption policies.
{{maturity:EMERGING}} Disaggregated prefill and decode.

## 3. Prerequisites

You need three earlier chapters. {{ch:q-memory-math}} gives the capacity that this
chapter schedules against, and {{eq:admission-control-memory}}. {{ch:q-gguf}}
gives {{eq:memory-bound-crossover}}, which provides the model of how long one
step takes. {{ch:q-activation-kv}} gives the memory allocator that these
policies depend on.

## 4. Intuitive Explanation

### Runtimes differ in scheduling, not in kernels

Fused attention, quantized matrix multiplies and paged caches are largely shared
across serving stacks. Often they are literally the same code. **What differs is
when work runs.** Think of two restaurants with the same kitchen equipment: the
one that seats people faster serves more meals.

```text
   policy                 throughput   TTFT p50   worst stall
   ────────────────────   ──────────   ────────   ───────────
   static batching              2.58     34,701 ms      9,751 ms
   continuous batching          5.00        130 ms      1,472 ms
   continuous + chunked         4.92        187 ms         57 ms
```

**Three rows, one workload, identical hardware constants.** The only thing that
changes between the rows is the scheduling policy. "Worst stall" is the longest
time any user's stream of output froze.

### Why static batching wastes the machine

Under static batching, a batch moves forward as one unit and finishes as one
unit. So a request that only needs thirty tokens **sits in the batch until the
request generating two thousand tokens finishes**. Its slot stays taken, but idle,
for the rest of that time.

**So the machine runs a smaller effective batch than it was set up for.** That
is where the throughput went. The steps were not slower. They just carried fewer
live sequences than they could have. It is like a bus that cannot let anyone new
on until every passenger has reached the last stop.

**The latency effect is severe**: 34,701 ms to first token. A request that arrives
one step after a batch starts is not let in until that whole batch is done.

### Continuous batching, and the stall it introduces

*Continuous batching* fixes this. You retire each sequence as soon as it finishes,
and let the next one in immediately. The batch stays full. Throughput rises
**1.94×**, and TTFT falls by a factor of 267.

**But letting a request in means prefilling it.** Prefill is compute-bound
(limited by how fast the chip does arithmetic) and its cost grows with prompt
length. **While it runs, every decoding sequence is stopped.**

A 32k-token prompt takes over three seconds of prefill. **Every streaming user
sees their output freeze**, because of a request that is not even theirs.

Measured worst stall: **1,472 ms.**

### Chunked prefill, and what it costs

*Chunked prefill* breaks the long prompt into pieces. Process 512 prompt tokens,
run one decode step for everyone else, then process the next 512. **The long
prompt takes the same total time, and it no longer stops anyone.**

```text
   chunk    TTFT p50    TTFT p99    worst stall
   ─────    ────────    ────────    ───────────
     128      1,955 ms    7,299 ms         14 ms
     512        187 ms    1,704 ms         57 ms
   2,048        132 ms    1,048 ms        228 ms
   8,192        130 ms      934 ms        910 ms
```

TTFT p50 is the median wait (half of users wait less); TTFT p99 is the wait that
only 1 in 100 users exceed. Read down the table: smaller chunks give shorter
stalls but longer first-token waits.

**Chunking trades the prefilling request's own latency for everyone else's
smoothness.** No setting is best on both columns. That is why it is a
configuration parameter. It is also why **leaving it at a default is a decision
about your users that somebody else made.**

### And then the cache fills

{{ch:q-memory-math}} computes how many sequences fit. It does not say what
happens when that number is exceeded. And it will be exceeded, because you do not
know how long each answer will be when you let a request in.

There are **three answers**, and every stack implements one of them:

```text
   policy      completed   throughput   preempts   wasted work
   ─────────   ─────────   ──────────   ────────   ───────────
   reject          487/500        2.40         13          0.0%
   recompute       500/500        2.02         30         33.9%
   swap            500/500        2.37         11          0.0%
```

**Read the "completed" column first.** Rejection is not answering the same
question as the other two. It *drops* the sequences it evicts. So its throughput
is measuring a service that fails some requests.

> **A system under memory pressure reporting good latency is often reporting the
> latency of the requests it did not drop.**

**Between the two policies that keep every request**, the difference is what they
pay. *Recompute* throws away the evicted request's cache and later re-runs its
prefill from scratch. It is simple and needs no transfers to host memory (the
CPU's ordinary RAM). But **33.9% of all the prefill work it did was later thrown
away**. *Swap* moves the cache out to host memory and back again later. It wastes
no work, and pays for the transfers instead.

**Which one wins is a hardware ratio, not a design opinion.** You compare the
cost of re-prefilling $P$ tokens against the cost of moving $P$ tokens of cache
twice (out and back).

### Preemption is a symptom, not a feature

```text
   cache tokens   throughput   preempts   wasted work
   ────────────   ──────────   ────────   ───────────
         60,000         1.59         65         49.7%
        120,000         2.02         30         33.9%
        240,000         2.41          4          8.7%
        480,000         2.51          0          0.0%
```

As the cache grows, preemptions and wasted work fall to zero, and throughput
climbs.

**Every byte saved by the previous chapters — paged allocation, GQA, KV
quantization — shows up here as a preemption that does not happen.** The memory
chapters and the scheduling chapters are about the same resource.

## 5. Formal Explanation

### 5.1 Why static batching loses throughput

Take batch size $B$ and output lengths $O_i$ for each sequence. A static batch
occupies the machine for $\max_i O_i$ steps — as long as its longest answer. But
at step $t$ it carries only $|\{i : O_i \ge t\}|$ live sequences: those whose
answers are not yet finished. The mean occupancy is

$$ \bar{B}_{\text{static}} = \frac{\sum_i O_i}{\max_i O_i} $$ (eq:static-occupancy)

**For a heavy-tailed $O$, $\max_i O_i \gg \mathbb{E}[O_i]$.** "Heavy-tailed"
means a few answers are much longer than typical. Then the longest answer is far
longer than the average one, so $\bar{B}_{\text{static}} \ll B$: the real
occupancy is much lower than the batch size. Continuous batching keeps occupancy
at $B$ by design, giving

$$ \frac{\text{throughput}_{\text{cont}}}{\text{throughput}_{\text{static}}} \approx \frac{B}{\bar{B}_{\text{static}}} = \frac{B\max_i O_i}{\sum_i O_i} $$ (eq:scheduling-policy)

**{{eq:scheduling-policy}} predicts the measured 1.94× from the distribution of
output lengths alone.** No property of the hardware enters into it.

### 5.2 The prefill stall

Letting in a request with prompt length $P$ stalls every decoding sequence for

$$ t_{\text{stall}} = \frac{P}{R_{\text{prefill}}} $$ (eq:prefill-stall)

In words: the stall is the prompt length divided by the prefill speed. Chunking
at size $C$ caps it:

$$ t_{\text{stall}}^{\text{chunked}} = \frac{C}{R_{\text{prefill}}} $$ (eq:chunked-prefill-scheduling)

**and it makes the prefilling request's own TTFT longer**, namely

$$ \text{TTFT} = \frac{P}{R_{\text{prefill}}} + \left\lceil\frac{P}{C}\right\rceil \cdot t_{\text{step}} $$ (eq:chunk-ttft-cost)

**{{eq:chunked-prefill-scheduling}} and {{eq:chunk-ttft-cost}} move in opposite
directions as $C$ changes.** That is the *Pareto trade* the sweep measures — a
trade where you cannot improve one side without hurting the other. At $C = 128$
the stall is 14 ms and TTFT p50 is 1,955 ms. At $C = 8192$, they are 910 ms and
130 ms.

### 5.3 The preemption decision

Evicting a sequence with prompt $P$ and current cache length $\ell$ costs

$$ c_{\text{recompute}} = \frac{P}{R_{\text{prefill}}}, \qquad c_{\text{swap}} = \frac{2\ell}{R_{\text{swap}}} $$ (eq:preemption-policy)

So swapping wins when

$$ \frac{2\ell}{R_{\text{swap}}} < \frac{P}{R_{\text{prefill}}} \quad\Longleftrightarrow\quad \frac{\ell}{P} < \frac{R_{\text{swap}}}{2 R_{\text{prefill}}} $$ (eq:swap-versus-recompute)

**{{eq:swap-versus-recompute}} is a hardware ratio and a workload ratio**, not a
design preference. At the measured constants — 9,000 prefill tokens/s and 60,000
cache-tokens/s of transfer — the threshold is $\ell/P < 3.3$. Most requests
satisfy that, which is why swap wins here.

**On a machine with a slow link to host memory, or with GQA making $\ell$ small
compared with $P$, the inequality flips.** A stack that implements both policies,
and picks between them by measuring, is doing the right thing.

### 5.4 Wasted work is the metric

$$ w = \frac{\text{prefill tokens processed} - \text{prefill tokens that survived}}{\text{prefill tokens processed}} $$ (eq:wasted-work-fraction)

This is the fraction of all prefill work that was later thrown away.
**{{eq:wasted-work-fraction}} is what the preemption count does not tell you.**
Measured: 30 preemptions under recompute cost **33.9%** of all prefill work. 11
preemptions under swap cost **0%**. **The counts are similar, and the damage is
not.**

> **IMPORTANT:** {{eq:wasted-work-fraction}} is the quantity that says the machine
> is running to stand still, and almost no serving stack exposes it. Preemption
> counters are common; wasted-work fractions are not.

"Running to stand still" means working hard while getting nowhere — like a
hamster on a wheel.

### 5.5 Which regime a runtime assumes

$$ \text{value of scheduling} \;\propto\; (B - 1) $$ (eq:regime-not-runtime)

**{{eq:regime-not-runtime}} is trivial and decisive.** In words: the value of
every scheduling feature grows with how many requests share the machine. At
$B = 1$, continuous batching has no second sequence to let in. Chunked prefill
has nobody to protect. Preemption never happens. So every scheduler feature is
pure overhead. At $B = 64$, the scheduling policy *is* the performance.

**Runtimes are not fast or slow. They are built for different points, and the
point follows from the $B$ they were built for.**

## 6. Mathematical Foundation

### 6.1 The occupancy loss, worked

Suppose output lengths follow a *lognormal* distribution (a common long-tailed
shape) with the measured median of 154 and a cap of 4096. Then the mean is
roughly 260, and the longest of 64 draws is in the low thousands. From
{{eq:static-occupancy}}:

$$ \bar{B}_{\text{static}} \approx \frac{64 \times 260}{2000} \approx 8.3 $$

That is against a configured batch of 64 — **an eightfold occupancy loss.** The
measured 1.94× is the part of that loss that survives a second effect: static
batching also spends less time prefilling for each unit of decode.

**The prediction gives the direction, and the mechanism is exact.** Heavy-tailed
output lengths make batch-level retirement expensive. The heavier the tail, the
worse it gets.

### 6.2 Why the stall is worse than the throughput number suggests

A 1,472 ms stall, on a stream that produces a token every 22 ms, is **67 tokens'
worth of silence**. The throughput figures barely notice. It is one gap in a run
of many thousands of steps. But every user connected at that moment experiences
it.

$$ \text{stalls per user per minute} \approx \lambda \cdot P(\text{long prompt}) \cdot 60 $$

At 5 requests/s with 5% long prompts, that is **15 stalls per minute for every
connected user.** That is a product problem that an average throughput figure
cannot show. It is the general reason tail metrics (like p99) belong beside
averages.

### 6.3 The provisioning relationship

From the cache sweep, wasted work falls **49.7% → 33.9% → 8.7% → 0.0%** as the
cache doubles, then doubles again. Throughput rises **1.59 → 2.51**. That is an
improvement of **58%** from memory alone, with no change to any policy.

$$ \text{throughput} \approx \text{throughput}_{\infty}\,(1 - w) $$ (eq:wasted-work-throughput)

**{{eq:wasted-work-throughput}} closes the loop with {{part:15}}'s memory
chapters.** Cache quantization at 4× ({{ch:q-activation-kv}}) moves this workload
from the 120,000 row to the 480,000 row. **Preemptions go from 30 to zero, and
throughput rises 24%.** That is a throughput gain delivered by a memory
technique.

> **MATH NOTE:** {{eq:wasted-work-throughput}} makes the two halves of this part
> commensurable. Memory work and scheduling work are usually owned by different
> people and measured in different units, and this is the exchange rate: **memory
> recovered becomes throughput through the preemption term**, and only through it.

"Commensurable" means measurable on the same scale. In plain words: the formula
works like a currency exchange. It tells you how many requests per second each
gigabyte of saved memory is worth.

## 7. Internal Mechanics

```mermaid {#fig:scheduler caption="A serving scheduler as three decisions, each with a measured cost. When to retire a sequence (eq:scheduling-policy) is worth 1.94x. How to admit a new one (eq:chunked-prefill-scheduling) trades one request's first token against everyone else's smoothness. And what to do when the cache fills (eq:preemption-policy) is decided by a hardware ratio rather than by design taste — with the wasted-work fraction (eq:wasted-work-fraction), not the preemption count, as the quantity that matters."}
flowchart TB
    ARR["request arrives"] --> Q["queue"]
    Q --> ADM{{"room in cache?<br/>ch:q-memory-math"}}
    ADM -->|"yes"| PRE{{"prefill: whole prompt,<br/>or chunks of C?"}}
    PRE -->|"whole"| STALL["stalls all decoding<br/>eq:prefill-stall"]
    PRE -->|"chunked"| SMOOTH["bounded stall,<br/>slower own TTFT"]
    STALL --> DEC["decode step"]
    SMOOTH --> DEC
    DEC --> FIN{{"sequence finished?"}}
    FIN -->|"yes, retire now"| ADM
    FIN -->|"batch-granular"| WAIT["slot idle until<br/>the batch drains"]
    ADM -->|"no"| PMT{{"reject, recompute<br/>or swap?"}}
    PMT --> W["eq:wasted-work-fraction"]
```

The diagram shows a scheduler as three decisions: when to retire a sequence, how
to admit a new one, and what to do when the cache is full.

### 7.1 What each design point optimises

| Built for | Batch | Wants | Gives up |
|---|---|---|---|
| one local user | 1 | startup time, footprint, single-stream latency | throughput it will never use |
| a few local users | 2–8 | simple continuous batching | tail-latency machinery |
| a shared server | 32–256 | occupancy, admission control, preemption | simplicity, startup time |
| a latency SLO | varies | chunked prefill, small batches | throughput |

**{{eq:regime-not-runtime}} is the whole table.** A runtime is a set of defaults
for one row. Running it in another row's regime produces the complaints people
make about it.

### 7.2 The questions to ask about a runtime

Do not ask "is it fast?". That cannot be answered without knowing the regime.
Ask these instead:

1. **Does it retire sequences one at a time?** If not, {{eq:scheduling-policy}}
   tells you what that costs.
2. **Can it chunk prefill, and can you set the chunk size?**
   {{eq:chunk-ttft-cost}} is a dial someone must set.
3. **What does it do when the cache fills, and can you choose?**
   {{eq:swap-versus-recompute}} depends on the machine.
4. **Does it report the wasted-work fraction?** Almost none do, and it is the
   number that says whether the deployment is healthy.
5. **Does it keep separate limits for resident sequences and for concurrent
   prefills?** ({{ch:q-memory-math}}'s {{eq:admission-control-memory}}.)

### 7.3 Benchmark the regime, not the runtime

**Every stack looks similar at 30% cache use.** The differences appear at 95%.
That is where any deployment run to make money actually sits.

So a benchmark that never fills the cache has not tested the behaviour that will
define production. And a benchmark that sends requests one after another cannot
produce the prefill stall, the preemption, or {{ch:q-memory-math}}'s
overlapping-prefill failure.

**A useful load test needs three things: requests arriving at the same time, a
realistic spread of lengths including its long tail, and enough load to fill the
cache.** Anything less only measures the comfortable case.

### 7.4 Where the named runtimes actually sit

Naming products in a book is how a chapter goes out of date. So this section names
**design points** instead, and leaves it to you to match them to real products.
You can check that against whatever exists when you read this.

**The single-user local point.** Batch 1, so {{eq:regime-not-runtime}} makes
every scheduling feature worthless. What matters instead is the time from launch
to first token, which is dominated by loading the model. Memory footprint
matters too, on a machine that is also running everything else. And the
dequantization cost (unpacking compressed weights) that {{ch:q-gguf}} showed is
decisive on a CPU. Such a runtime should ship weight-only quantized formats that
are cheap to unpack, load lazily (only when needed), and have almost no
scheduler. **Complaints that it "scales badly" are complaints that it is not the
thing it is.**

**The shared-server point.** Batch 32–256. Here {{eq:scheduling-policy}} is worth
1.94×, {{eq:chunked-prefill-scheduling}} is worth a factor of 26 in stall, and
{{eq:preemption-policy}} decides what happens on a bad afternoon. Such a runtime
needs a paged allocator, one-at-a-time retirement, configurable chunking, a
preemption policy, and admission control on two dimensions. **Its startup time and
memory overhead rightly come last, and complaints about them are complaints
about the wrong thing.**

**The accelerator-specific point.** A runtime built for one memory design can
assume things that portable runtimes cannot. For example, *unified memory* (where
CPU and GPU share one pool) removes the swap-versus-recompute question entirely.
There is nowhere to swap *to*, and nothing to transfer.
{{eq:swap-versus-recompute}}'s ratio is not just different there; the question
never comes up.

**The useful exercise is to read a runtime's defaults and work out its regime.**
Look at the default batch size, whether chunking is on, whether preemption exists
at all, and what it does at startup. Those tell you which row of
{{sec:7-internal-mechanics}}'s table it was written for. That is a more lasting
fact about it than any benchmark.

## 8. Implementation

```python {tier=A name=scheduling-policy}
"""What actually separates one inference runtime from another: the scheduler.

Feature lists go stale. The scheduling policy does not, and it is where the
throughput differences between serving stacks come from -- not from kernels, which
are largely shared.

This listing simulates three policies on one workload with one set of hardware
constants (eq:scheduling-policy). Static batching collects a batch and runs it to
completion. Continuous batching admits a new request the moment a slot frees.
Chunked prefill additionally refuses to let a long prompt stall everyone else.

The metrics are the two that matter and disagree: aggregate throughput, and the
latency the individual user experiences.
"""
import numpy as np

rng = np.random.default_rng(277)

# Hardware constants, in the shape ch:q-gguf derived: decode is memory-bound and
# nearly batch-independent below the crossover, then compute-bound above it.
STEP_BASE_MS = 22.0          # one decode step, small batch
CROSSOVER_B = 48             # ch:q-gguf's eq:memory-bound-crossover
STEP_SLOPE_MS = 0.42         # per extra sequence above the crossover
PREFILL_TOK_PER_S = 9000.0   # prefill is compute-bound: tokens per second
MAX_SEQS = 64                # what the memory budget allows (ch:q-memory-math)


def step_ms(b):
    return STEP_BASE_MS + STEP_SLOPE_MS * max(0, b - CROSSOVER_B)


def workload(n, rate, seed=0):
    """`rate` is requests per second. Measuring throughput needs an overloaded
    system; measuring latency needs an underloaded one, so the two questions get
    two workloads."""
    r = np.random.default_rng(1000 + seed)
    prompt = np.clip(r.lognormal(6.4, 1.1, n).astype(int), 32, 32768)
    out = np.clip(r.lognormal(4.6, 0.8, n).astype(int), 8, 2048)
    arrive = np.cumsum(r.exponential(1000.0 / rate, n))
    return prompt, out, arrive


P, O, ARRIVE = None, None, None
N = 0


def use(rate, n=600):
    global P, O, ARRIVE, N
    P, O, ARRIVE = workload(n, rate)
    N = len(P)


def simulate(policy, chunk=None):
    """Returns per-request time-to-first-token and total latency, in ms."""
    now = 0.0
    nxt = 0                       # next request not yet admitted
    ttft = np.full(N, np.nan)
    done = np.full(N, np.nan)
    active, remaining = [], {}
    pending_prefill = []          # (index, tokens left to prefill)
    gaps, last_step = [], None    # interval between consecutive decode steps

    while nxt < N or active or pending_prefill:
        if policy == "static":
            # Fill a batch only when the previous one has fully drained.
            if not active and not pending_prefill:
                now = max(now, ARRIVE[nxt])
                take = []
                while nxt < N and len(take) < MAX_SEQS and ARRIVE[nxt] <= now:
                    take.append(nxt); nxt += 1
                if not take:
                    take = [nxt]; nxt += 1
                now += sum(P[i] for i in take) / PREFILL_TOK_PER_S * 1000.0
                for i in take:
                    ttft[i] = now - ARRIVE[i]
                    remaining[i] = O[i]
                active = take
        else:
            # Admit whenever there is room and a request has arrived.
            while (nxt < N and len(active) + len(pending_prefill) < MAX_SEQS
                   and ARRIVE[nxt] <= now):
                pending_prefill.append([nxt, int(P[nxt])]); nxt += 1
            if not active and not pending_prefill and nxt < N:
                now = max(now, ARRIVE[nxt])
                continue
            if pending_prefill:
                if policy == "continuous":
                    # A whole prompt is prefilled in one go, stalling decode.
                    i, tok = pending_prefill.pop(0)
                    now += tok / PREFILL_TOK_PER_S * 1000.0
                    ttft[i] = now - ARRIVE[i]
                    remaining[i] = O[i]
                    active.append(i)
                else:
                    # Chunked: one chunk per scheduler tick, then decode.
                    i, tok = pending_prefill[0]
                    piece = min(chunk, tok)
                    now += piece / PREFILL_TOK_PER_S * 1000.0
                    pending_prefill[0][1] -= piece
                    if pending_prefill[0][1] <= 0:
                        pending_prefill.pop(0)
                        ttft[i] = now - ARRIVE[i]
                        remaining[i] = O[i]
                        active.append(i)

        if active:
            if last_step is not None:
                gaps.append(now - last_step)
            now += step_ms(len(active))
            last_step = now
            finished = []
            for i in active:
                remaining[i] -= 1
                if remaining[i] <= 0:
                    done[i] = now - ARRIVE[i]
                    finished.append(i)
            for i in finished:
                active.remove(i)
        elif not pending_prefill and nxt >= N:
            break
    return ttft, done, now, np.array(gaps) if gaps else np.array([0.0])


use(40)
print(f"SATURATED: {N} requests offered far faster than any policy can serve,")
print(f"so the throughput column is each policy's ceiling. Prompt median "
      f"{int(np.median(P))} tokens, output median {int(np.median(O))}.")
print()
print(f"{'policy':>24}{'throughput':>14}{'vs static':>12}")
print("-" * 50)
sat = {}
for name, pol, ck in (("static batching", "static", None),
                      ("continuous batching", "continuous", None),
                      ("continuous + chunked", "chunked", 512)):
    _, _, span, _ = simulate(pol, ck)
    sat[name] = N / (span / 1000.0)
    print(f"{name:>24}{sat[name]:>14.2f}{sat[name]/sat['static batching']:>11.2f}x")

use(3.0)
print()
print()
print(f"UNDERLOADED at 3 requests per second, so these measure scheduling")
print("rather than queueing. 'Stall' is the gap between consecutive decode")
print("steps -- what a streaming user sees as the output pausing.")
print()
print(f"{'policy':>24}{'TTFT p50':>11}{'TTFT p99':>11}{'latency p50':>13}"
      f"{'stall p99':>13}{'worst stall':>13}")
print(f"{'':>24}{'ms':>11}{'ms':>11}{'ms':>13}{'ms':>13}{'ms':>13}")
print("-" * 85)
res = {}
for name, pol, ck in (("static batching", "static", None),
                      ("continuous batching", "continuous", None),
                      ("continuous + chunked", "chunked", 512)):
    t, d, span, g = simulate(pol, ck)
    res[name] = (np.nanpercentile(t, 50), np.nanpercentile(t, 99),
                 np.nanpercentile(d, 50), np.percentile(g, 99), g.max())
    print(f"{name:>24}{res[name][0]:>11.0f}{res[name][1]:>11.0f}"
          f"{res[name][2]:>13.0f}{res[name][3]:>13.0f}{res[name][4]:>13.0f}")

print()
print()
print("Chunk size is the dial between the prefilling request and everyone else.")
print("Underloaded, so these are scheduling effects.")
print()
print(f"{'chunk':>8}{'TTFT p50':>11}{'TTFT p99':>11}{'stall p99':>13}"
      f"{'worst stall':>13}")
print("-" * 56)
ck_rows = {}
for ck in (128, 512, 2048, 8192):
    t, d, span, g = simulate("chunked", ck)
    ck_rows[ck] = (np.nanpercentile(t, 50), np.nanpercentile(t, 99),
                   np.percentile(g, 99), g.max())
    print(f"{ck:>8}{ck_rows[ck][0]:>11.0f}{ck_rows[ck][1]:>11.0f}"
          f"{ck_rows[ck][2]:>13.0f}{ck_rows[ck][3]:>13.0f}")

st, co, chk = (res["static batching"], res["continuous batching"],
               res["continuous + chunked"])
print(f"""
Three policies, one workload, one set of hardware constants, and the same
kernels. Everything that differs between the rows is when work is scheduled.

Static batching reaches {sat['static batching']:.2f} requests per second.
Continuous batching reaches {sat['continuous batching']:.2f} --
{sat['continuous batching']/sat['static batching']:.2f}x more
(eq:scheduling-policy).

The mechanism is in the latency table. Under static batching a request generating
thirty tokens sits in the batch until the request generating two thousand
finishes, because the batch advances and retires as a unit. Its slot is occupied
and idle for most of that time, so the machine runs a smaller EFFECTIVE batch than
it was configured for. That is where the throughput went -- not into slower steps,
but into steps carrying fewer live sequences than they could have.

The latency consequence is brutal: TTFT p50 of {st[0]:.0f} ms against continuous
batching's {co[0]:.0f} ms, a factor of {st[0]/co[0]:.0f}. A request that arrives
one step after a batch starts waits for the entire batch to drain before it is
even admitted.

So continuous batching wins on both columns, which is why every serving stack
adopted it. The interesting question is what it does NOT fix, and that is the
stall column.

Admitting a request under continuous batching means prefilling its prompt, and
prefill is compute-bound and takes as long as the prompt is long. While it runs,
every sequence already decoding is stopped. The worst stall is {co[4]:.0f} ms --
one and a half seconds during which every streaming user's output freezes,
because somebody else sent a long prompt.

Chunked prefill interleaves: 512 prompt tokens, then a decode step, then the next
512. The long prompt takes the same total time and no longer stops anyone. The
worst stall falls to {chk[4]:.0f} ms, a factor of {co[4]/chk[4]:.0f}.

And it is not free, which is the part worth dwelling on. TTFT p50 rises from
{co[0]:.0f} to {chk[0]:.0f} ms and p99 from {co[1]:.0f} to {chk[1]:.0f}, because
the request being prefilled now has its prefill spread across many scheduler
ticks. Throughput drops slightly, from {sat['continuous batching']:.2f} to
{sat['continuous + chunked']:.2f}.

Chunking trades the prefilling request's latency for everyone else's smoothness.
That is a real trade with no dominant side, and the second table makes it a dial.

At a chunk of 128 the worst stall is {ck_rows[128][3]:.0f} ms and TTFT p50 is
{ck_rows[128][0]:.0f} ms. At 8192 the stall is {ck_rows[8192][3]:.0f} ms and TTFT
p50 is {ck_rows[8192][0]:.0f} ms. There is no setting that is best on both
columns, which is exactly why it is exposed as a configuration parameter rather
than chosen for you -- and why leaving it at a default is a decision about your
users that somebody else made.

Which is the durable way to think about inference runtimes, and it outlasts any
feature comparison. They are not fast or slow. They implement different points in
this space, and the point they implement follows from what they were built for.

A runtime designed for one user on a laptop has a batch size of one. Continuous
batching buys it nothing, because there is never a second sequence to admit.
Chunked prefill only delays its own first token, because there is nobody else to
protect. Every line of scheduler code is overhead against a fixed budget. Such a
runtime should optimise single-stream latency, startup time and memory footprint
-- and the ones that people run locally do exactly that.

A runtime designed to serve many users needs every row here, because at batch 1 it
is wasting the hardware and at batch 64 the scheduling policy IS the performance.
Its complexity is not gratuitous; it is the price of the
{sat['continuous batching']/sat['static batching']:.2f}x, and of the
{co[4]/chk[4]:.0f}x reduction in stall on top of it.

So the question to ask about a runtime is not which is faster. It is which regime
its defaults assume, and whether that is your regime. Running a server stack for a
single local user buys the overhead without the benefit. Running a single-stream
stack behind an API buys a fraction of the hardware you paid for. Both mistakes
are common, and neither shows up in a benchmark run the wrong way round.""")
```

The first listing is about scheduling when there is room. The second is about
what happens when there is not.

```python {tier=A name=preemption-policy}
"""What a runtime does when it runs out of cache, which is the thing it will do.

ch:q-memory-math computes how many sequences fit. It does not say what happens
when the number is exceeded, and that will happen: sequence lengths are unknown
when a request is admitted, so a scheduler that admits by current size will
eventually find the cache full with everything mid-generation.

There are three answers, and every serving stack implements one of them
(eq:preemption-policy). Refuse to admit until memory frees. Evict a running
sequence and RECOMPUTE its prefill later. Or evict it to host memory and SWAP it
back, paying the transfer instead of the recomputation.

This listing simulates all three and measures the quantity that distinguishes
them: how much of the machine's work was thrown away.
"""
import numpy as np

STEP_BASE_MS = 22.0
CROSSOVER_B = 48
STEP_SLOPE_MS = 0.42
PREFILL_TOK_PER_S = 9000.0
CACHE_TOKENS = 120_000          # total KV slots, from ch:q-memory-math
SWAP_TOK_PER_MS = 60.0          # host transfer rate, tokens of cache per ms


def step_ms(b):
    return STEP_BASE_MS + STEP_SLOPE_MS * max(0, b - CROSSOVER_B)


def workload(n, rate, seed=3):
    r = np.random.default_rng(seed)
    prompt = np.clip(r.lognormal(6.5, 1.2, n).astype(int), 32, 32768)
    out = np.clip(r.lognormal(5.0, 1.0, n).astype(int), 8, 4096)
    return prompt, out, np.cumsum(r.exponential(1000.0 / rate, n))


N = 500
P, O, ARRIVE = workload(N, 5.0)


def simulate(policy):
    now, nxt = 0.0, 0
    done = np.full(N, np.nan)
    active = {}                  # index -> [tokens generated, cache length]
    swapped = {}                 # index -> cache length, held in host memory
    queue = []
    prefill_tokens = 0.0         # total prefill work done, including redone
    useful_tokens = 0.0          # prefill work that was not later discarded
    preempts = 0

    def used():
        return sum(v[1] for v in active.values())

    while nxt < N or active or queue or swapped:
        while nxt < N and ARRIVE[nxt] <= now:
            queue.append(nxt); nxt += 1
        if not active and not queue and not swapped and nxt < N:
            now = max(now, ARRIVE[nxt]); continue

        # Admit if there is room. Swapped-out sequences come back first.
        if swapped and used() + max(swapped.values()) <= CACHE_TOKENS:
            i = min(swapped)
            now += swapped[i] / SWAP_TOK_PER_MS
            active[i] = [O[i] - (O[i] - active.get(i, [O[i], 0])[0]), swapped[i]]
            active[i] = [active[i][0], swapped.pop(i)]
        elif queue and used() + P[queue[0]] <= CACHE_TOKENS:
            i = queue.pop(0)
            now += P[i] / PREFILL_TOK_PER_S * 1000.0
            prefill_tokens += P[i]
            useful_tokens += P[i]
            active[i] = [O[i], int(P[i])]

        if not active:
            if queue or swapped:
                # Nothing fits and nothing is running: the cache is stuck.
                now += STEP_BASE_MS
            continue

        now += step_ms(len(active))
        for i in list(active):
            active[i][0] -= 1
            active[i][1] += 1
            if active[i][0] <= 0:
                done[i] = now - ARRIVE[i]
                del active[i]

        # Over budget? Apply the policy to the most recently admitted sequence.
        while used() > CACHE_TOKENS and active:
            victim = max(active, key=lambda k: active[k][1])
            preempts += 1
            if policy == "recompute":
                useful_tokens -= P[victim]      # that prefill is now wasted
                queue.insert(0, victim)
                del active[victim]
            elif policy == "swap":
                swapped[victim] = active[victim][1]
                now += active[victim][1] / SWAP_TOK_PER_MS
                del active[victim]
            else:                                # "reject": never over budget
                del active[victim]
                done[victim] = np.nan
    return done, now, prefill_tokens, useful_tokens, preempts


print(f"{N} requests at 5/s, cache holds {CACHE_TOKENS:,} tokens.")
print("Prompt median", int(np.median(P)), "tokens, output median",
      int(np.median(O)), "tokens.")
print()
print(f"{'policy':>14}{'completed':>11}{'throughput':>12}{'latency p50':>13}"
      f"{'latency p99':>13}{'preempts':>10}{'wasted work':>13}")
print("-" * 86)

res = {}
for pol in ("reject", "recompute", "swap"):
    d, span, pre, useful, pre_n = simulate(pol)
    ok = np.isfinite(d).sum()
    res[pol] = (ok, ok / (span / 1000.0), np.nanpercentile(d, 50),
                np.nanpercentile(d, 99), pre_n,
                1.0 - useful / max(pre, 1.0))
    print(f"{pol:>14}{ok:>11}{res[pol][1]:>12.2f}{res[pol][2]:>13.0f}"
          f"{res[pol][3]:>13.0f}{pre_n:>10}{res[pol][5]:>12.1%}")

print()
print()
print("How the answer moves with cache size. Recompute policy.")
print()
print(f"{'cache tokens':>14}{'throughput':>12}{'latency p99':>13}"
      f"{'preempts':>10}{'wasted work':>13}")
print("-" * 62)
grid = {}
for cap in (60_000, 120_000, 240_000, 480_000):
    CACHE_TOKENS = cap
    d, span, pre, useful, pre_n = simulate("recompute")
    ok = np.isfinite(d).sum()
    grid[cap] = (ok / (span / 1000.0), np.nanpercentile(d, 99), pre_n,
                 1.0 - useful / max(pre, 1.0))
    print(f"{cap:>14,}{grid[cap][0]:>12.2f}{grid[cap][1]:>13.0f}"
          f"{pre_n:>10}{grid[cap][3]:>12.1%}")

rj, rc, sw = res["reject"], res["recompute"], res["swap"]
print(f"""
The completed column is the first thing to read, because one policy is not
answering the same question as the others.

Rejection completes {rj[0]} of {N} requests. The other two complete
{rc[0]} and {sw[0]}. Rejection does not queue the sequence it evicts -- it drops
it -- so its throughput number is measuring a service that is failing requests,
and comparing it to the others on throughput alone would be a category error. It
is in the table to make that visible, because a system under memory pressure that
reports good latency is often reporting the latency of the requests it did not
drop (eq:preemption-policy).

Between the two policies that keep every request, the difference is what they pay
to free the memory.

Recompute discards the victim's cache and re-runs its prefill later. That is
simple, needs no host transfers, and throws work away: {rc[5]:.1%} of all prefill
tokens processed were later discarded and had to be done again. The machine did
that work and has nothing to show for it.

Swap moves the victim's cache to host memory and brings it back, paying a transfer
in each direction rather than a recomputation. It wastes {sw[5]:.1%} of prefill
work -- none, by construction -- and pays {sw[4]} transfers instead.

Which wins depends on a ratio you can compute rather than guess: the cost of
re-prefilling P tokens against the cost of moving P tokens of cache twice.
Prefill runs at {PREFILL_TOK_PER_S:,.0f} tokens per second and the transfer at
{SWAP_TOK_PER_MS * 1000:,.0f} cache-tokens per second, so swapping is cheaper
here -- and on a machine with a slow host link, or with grouped-query attention
making the cache small relative to the prefill, it would not be.

That is the useful form of the comparison. It is not a question about which
runtime is better designed; it is a hardware ratio, and a stack that supports both
and picks by measurement is doing the right thing.

The second table shows how the whole question dissolves with enough memory. At
{60_000:,} cache tokens the recompute policy wastes {grid[60_000][3]:.1%} of its
prefill work and preempts {grid[60_000][2]} times. At {480_000:,} it preempts
{grid[480_000][2]} times and wastes {grid[480_000][3]:.1%}.

So preemption is not a feature to optimise, it is a symptom of being under-
provisioned, and every ounce of memory recovered by the previous chapters --
paged allocation, grouped-query attention, KV quantization -- shows up here as
preemptions that do not happen. That is the connection worth carrying: the
memory chapters and the scheduling chapters are about the same resource, and
work done in one appears as a different quantity in the other.

Two consequences for choosing and configuring a runtime.

First, ask what it does under pressure, not what it does when comfortable. Every
stack looks similar at 30% cache utilisation. The differences appear at 95%, which
is where any economically-run deployment sits, and a benchmark that never fills
the cache has not tested the behaviour that will define production.

Second, watch the wasted-work fraction rather than the preemption count. Preempts
are cheap under swap and expensive under recompute, so the count alone does not
say whether anything is wrong. The fraction of prefill work discarded is the
quantity that tells you the machine is running to stand still.""")
```

## 9. Practical Example

**Scheduling, not kernels.** One workload, identical hardware constants. Static
batching gives **2.58** requests per second; continuous batching gives **5.00**.
That is **1.94×** ({{eq:scheduling-policy}}), just from retiring sequences one at
a time instead of as a whole batch.

**And the latency gap is bigger than the throughput gap.** TTFT p50 is **34,701
ms** against **130 ms**, a factor of **267**. The reason is
{{eq:static-occupancy}}: a request that arrives late must wait for a whole batch
to finish.

**Continuous batching brings its own problem.** The worst stall is **1,472 ms**
({{eq:prefill-stall}}): one long prompt freezes every streaming user's output.
**Chunked prefill at 512 cuts it to 57 ms, a factor of 26.**

**And that has a cost.** TTFT p50 goes **130 → 187 ms**, and throughput goes
**5.00 → 4.92**. The sweep shows the Pareto shape. Chunk 128 gives a **14 ms**
stall for a **1,955 ms** TTFT. Chunk 8192 gives **910 ms** for **130 ms**.

> **IMPORTANT:** {{eq:chunked-prefill-scheduling}} and {{eq:chunk-ttft-cost}} move
> in opposite directions in $C$, so **no setting is best on both columns.**
> Leaving the chunk size at a default is a decision about your users that somebody
> else made.

**Then comes what happens when the cache fills.** Rejection completes **487 of
500**; recompute and swap complete all 500. **Read the completed column first.**
A system under pressure reporting good latency is often reporting the latency of
the requests it did not drop.

**Recompute threw away 33.9% of all the prefill work it did.** Swap wasted
**none**, and paid for 11 transfers instead. By {{eq:swap-versus-recompute}}, at
9,000 prefill tokens/s against 60,000 cache-tokens/s of transfer, swapping wins
whenever $\ell/P < 3.3$. **That is a hardware ratio, not a design opinion.** It
flips on a machine with a slow link to host memory.

**And preemption is a symptom.** Across cache sizes, wasted work falls **49.7% →
33.9% → 8.7% → 0.0%**, and throughput rises **1.59 → 2.51**.

**{{eq:wasted-work-throughput}} is the exchange rate between the two halves of
this part.** 4× cache quantization ({{ch:q-activation-kv}}) takes this workload
from 30 preemptions to zero and lifts throughput 24%. **That is a throughput gain
delivered entirely by a memory technique.**

## 10. Production Considerations

**Load-test at the cache use you will actually run at**, not at a comfortable
one.

**Send requests that arrive at the same time, with a realistic long tail of
lengths.** Tests that send one request at a time cannot produce the failures that
matter.

**Set the prefill chunk size on purpose**, from
{{eq:chunked-prefill-scheduling}} and your latency target.

**Choose the preemption policy from {{eq:swap-versus-recompute}}**, measured on
your own machine.

**Track the wasted-work fraction.** If your stack does not report it, you can
rebuild it from the preemption counter plus the prompt lengths.

**Treat rising preemptions as a sign you need more memory**, not as something to
tune away.

**Match the runtime to the regime.** A server stack for one local user is pure
overhead. A single-stream stack behind a public API wastes the hardware.

## 11. Common Mistakes

**Comparing runtimes on throughput without saying what batch regime you tested.**

**Benchmarking with one request at a time**, which cannot produce stalls or
preemption.

**Never filling the cache during testing.**

**Reading preemption counts** instead of {{eq:wasted-work-fraction}}.

**Leaving the chunk size at a default** and then complaining about either TTFT
or stalls.

**Comparing a rejecting policy's throughput** with a queueing policy's. They are
not doing the same job.

**Tuning the scheduler** when {{eq:wasted-work-throughput}} says the real problem
is memory.

**Assuming the swap-versus-recompute answer carries over** from one machine to
another.

## 12. Failure Modes

Each line gives a symptom, then its likely cause.

**Output freezes now and then for all users.** Cause: {{eq:prefill-stall}} — a
long prompt that was not chunked.

**Throughput far below what the arithmetic says.** Cause: retiring whole batches
at once ({{eq:static-occupancy}}), or preemption thrash — evicting and redoing
work over and over ({{eq:wasted-work-throughput}}).

**Latency looks fine, but users complain.** Cause: some requests are being
rejected and left out of the latency statistics.

**Throughput collapses as load rises.** Cause: recompute preemption. The machine
does more work and finishes less.

**The benchmark does not reproduce production.** Cause: the cache never filled,
or requests arrived one at a time.

**Chunking made TTFT worse, and nobody expected it.** Cause:
{{eq:chunk-ttft-cost}}. This is the correct behaviour.

## 13. Alternatives

| Alternative | Trades | When |
|---|---|---|
| static batching | throughput, latency | offline batch jobs only |
| continuous batching | complexity | any multi-user serving |
| chunked prefill | own TTFT | when streaming smoothness matters |
| swap preemption | host bandwidth | when {{eq:swap-versus-recompute}} holds |
| recompute preemption | wasted work | simple stacks, small prompts |
| priority scheduling | fairness | mixed SLO classes |
| more memory | money | **usually the correct answer** |

**The last row is not a joke.** {{eq:wasted-work-throughput}} says that at 33.9%
wasted work, a third of the machine is producing nothing. And the cache sweep
shows that adding memory removes the problem entirely, rather than just softening
it. **Clever scheduling is what you use when you cannot buy your way out. It is
not a substitute for having enough hardware.**

## 14. Evaluation

**Report the batch regime with any throughput number.**

**Report TTFT, inter-token stall and total latency separately.** They respond to
different policies, and they can move in opposite directions.

**Report cache use during the test.**

**Report the completion rate**, so a rejecting policy cannot be mistaken for a
fast one.

**Report the wasted-work fraction**, or the preemption count plus prompt lengths.

**Report the length distribution**, including its tail.

## 15. Advanced Concepts

**Disaggregated prefill and decode.** {{maturity:EMERGING}}
{{eq:prefill-stall}} exists because one machine does both phases, and the two
phases have opposite bottlenecks ({{ch:q-memory-math}}). Running them on separate
hardware removes the stall completely, instead of just limiting it. The cost is
shipping the KV cache between machines — which is exactly
{{eq:swap-versus-recompute}}'s transfer term, showing up in a new place.

**Speculative decoding as a scheduling technique.** {{maturity:MATURE}}
*Speculative decoding* uses a small, fast model to guess several tokens, which the
big model then checks in one go ({{cite:leviathan2023speculative}}). It spends the
idle arithmetic that {{ch:q-gguf}} measured at 98.6%. It interacts with batching.
At large batch there is no idle arithmetic left to spend. So **speculation and
batching are substitutes rather than complements** — you use one or the other,
not both. That is not how they are usually presented.

**Priority and fairness.** {{maturity:MATURE}} Once sequences retire one at a
time, the order in which you let requests in is a policy choice with real effects.
*Shortest-job-first* (always run the shortest request next) gives the lowest
average latency, but it starves long requests — they may wait forever. Results
from the general scheduling literature apply directly here, but are rarely cited.

**Wasted work as an SLO.** {{maturity:EMERGING}} (An *SLO*, or service-level
objective, is a target the service promises to meet.)
{{eq:wasted-work-fraction}} is a better health signal than utilisation. A machine
can be 100% utilised and still produce nothing. **No mainstream stack reports
it.** Rebuilding it from counters takes little work and tells you a lot.

**Regime detection.** {{maturity:RESEARCH FRONTIER}} A runtime could measure its
own $B$, cache use and length distribution, and pick its policies to match. That
would replace a dozen flags whose correct values can be worked out anyway.
**Nearly every constant in this chapter can be computed while the system runs.**

## 16. Connection to Previous Chapters

{{ch:q-memory-math}} computes the capacity this chapter schedules against.
{{eq:wasted-work-throughput}} is the bridge between them: **that chapter's memory
results become this chapter's throughput through the preemption term.**
{{ch:q-gguf}}'s {{eq:memory-bound-crossover}} supplies the step-time model that
makes batching worth anything. Its measurement of idle arithmetic is what
speculative decoding spends.
{{ch:q-activation-kv}}'s paged allocator is what makes one-at-a-time retirement
possible at all. A cache that reserves fixed blocks cannot retire one sequence and
let in another of a different size.
Looking forward: {{ch:q-throughput-latency}} takes the tension between latency and
throughput shown here and makes it the main subject. {{part:23}} covers
deployment, autoscaling and serving across many machines.

## 17. Exercises

1. Derive {{eq:static-occupancy}}. Compute it for output lengths drawn from your
   own workload.
2. From {{eq:scheduling-policy}}, predict the continuous-batching speedup for a
   workload where all outputs have the same length. Why is it near 1?
3. Compute {{eq:chunk-ttft-cost}} for a 32k prompt at chunk sizes 256 and 4096.
4. Use {{eq:swap-versus-recompute}} to find the host bandwidth at which recompute
   becomes the better choice, using the listing's constants.
5. In `scheduling-policy`, make output lengths uniform. Which differences between
   policies survive?
6. In `preemption-policy`, add a policy that evicts the sequence with the
   SHORTEST remaining output, rather than the largest cache. Does it help?
7. Compute {{eq:wasted-work-throughput}}'s prediction for the 60,000-token cache
   row. Compare it with the measured throughput.
8. For a deployment you have: measure cache use and preemption count, and rebuild
   the wasted-work fraction.

## 18. Interview Questions

1. Why is continuous batching faster than static batching?
2. What does continuous batching make worse?
3. What does chunked prefill cost, and who pays?
4. A runtime reports excellent latency under load. What would you check?
5. Name the three things a runtime can do when the cache fills.
6. How would you choose between swap and recompute?
7. Why is preemption count a poor health metric?
8. Why does quantizing the KV cache improve throughput?
9. Why might speculative decoding help less at large batch?
10. How would you benchmark a serving stack so the result carries over to
    production?

## 19. Research Questions

1. {{eq:scheduling-policy}} predicts the speedup from the output-length
   distribution alone. How well does that hold on real workloads, and what
   explains the gap?
2. {{eq:swap-versus-recompute}}'s threshold can be computed while the system
   runs. Would a policy that chooses separately for each evicted request beat
   either fixed policy? By how much?
3. Speculation and batching both use up idle arithmetic. What is the best split
   between them, as a function of the load on the system?
4. {{eq:wasted-work-fraction}} is not reported by mainstream stacks. What share of
   real deployments run with a meaningful amount of wasted work? Would knowing it
   change how much hardware people buy?
5. Nearly every constant here can be measured while the system runs. What would a
   self-configuring scheduler give up? Is that loss smaller than the tuning
   mistakes it removes?

## 20. Chapter Summary

**Runtimes differ in scheduling, not in kernels.** With one workload and identical
hardware constants, static batching gives **2.58** requests per second and
continuous batching gives **5.00** — **1.94×** ({{eq:scheduling-policy}}). TTFT is
**34,701 ms** against **130 ms**, a factor of **267**.
{{eq:static-occupancy}} explains why. A batch that retires as a unit runs at a
fraction of its configured occupancy whenever output lengths are heavy-tailed.

**Continuous batching creates a stall that it does not fix.** Letting a request in
means prefilling it, and prefill stops every decoding sequence: **1,472 ms**
measured ({{eq:prefill-stall}}). That is sixty-seven tokens of silence for every
connected user. **Chunked prefill caps it at 57 ms**, and the cost falls on the
prefilling request's own first token — **130 → 187 ms**.
{{eq:chunked-prefill-scheduling}} and {{eq:chunk-ttft-cost}} move in opposite
directions, so **no chunk size is best on both columns.**

**Then the cache fills, which it will.** Rejection completed **487 of 500**
requests. **A system under pressure reporting good latency is often reporting the
latency of the requests it did not drop.** Recompute completed all 500, and threw
away **33.9% of every prefill token it processed**. Swap completed all 500 and
wasted none. {{eq:swap-versus-recompute}} says which is right from a hardware
ratio, not from design taste.

**Preemption is a symptom of too little memory, not a feature to optimise.**
Across cache sizes, wasted work fell **49.7% → 33.9% → 8.7% → 0.0%**, and
throughput rose **1.59 → 2.51**. {{eq:wasted-work-throughput}} puts this part's
two halves on one scale: **memory recovered becomes throughput through the
preemption term, and only through it.**

That gives a way to think about runtimes that will outlast any feature list.
**{{eq:regime-not-runtime}}: the value of every scheduling technique is
proportional to $B - 1$** — the number of other requests sharing the machine. A
runtime is a set of defaults for one regime. The question is not which runtime is
faster, but **which regime its defaults assume, and whether that is yours.**
Running a server stack for one local user buys overhead with no benefit. Running a
single-stream stack behind an API uses only a fraction of the hardware.
**Neither mistake shows up in a benchmark run the wrong way round.**

## 21. Further Reading

{{cite:kwon2023pagedattention}} for the allocator that makes one-at-a-time
retirement possible. Notice how much of its reported gain comes from scheduling
rather than computation — this chapter's simulation suggests most of it.
{{cite:pope2022inference}} for the analytical framing, developed properly in
{{ch:q-throughput-latency}}.
{{cite:dao2022flash}} for the kernel that these policies schedule. That kernel is
shared across every stack compared here.
{{cite:leviathan2023speculative}} for the technique that competes with batching
for the same idle arithmetic — a trade-off rarely made explicit.
{{cite:dettmers2023case4bit}} as a reminder: the weight-precision decision, which
fills most of this part, comes before everything measured here. Its effect on
serving throughput is smaller than that of the scheduling decisions.
