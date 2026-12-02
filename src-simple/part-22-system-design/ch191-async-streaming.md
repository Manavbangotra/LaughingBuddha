---
id: sd-async
number: 191
part: XXII
tier: full
status: draft
requires: [three-properties-break-the-stack, semantic-failure-has-no-instrument,
           cache-threshold-is-an-error-cost-decision, model-belongs-interleaved]
provides: [variance-not-mean-drives-wait, tail-concentration-beats-fair-balancing,
           streaming-helps-until-the-reader-catches-up,
           streaming-capacity-is-set-by-ttft]
citations: [kwon2023pagedattention, pope2022inference, leviathan2023speculative]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Explain why the *mean service time* — the average time a server spends on one request — is
  almost useless for capacity planning a generation workload. You will compute what the
  *variance* (how spread out those times are) costs instead.
- Use the Pollaczek–Khinchine result to turn a service-time distribution into two planning
  numbers: a *sustainable utilisation* (how busy you can safely keep each machine) and a
  machine count.
- Argue why fair load balancing is the wrong policy for a *heavy-tailed* workload — one where
  a few jobs are far longer than the rest — and say what replaces it.
- Find the *concurrency* (the number of requests being served at once) at which streaming
  stops hiding latency. You can do this from two numbers you already know.
- Explain why the percentage of latency that streaming saves gets *better* as the user's
  experience gets *worse*.

## 2. Why This Matters

{{ch:sd-architecture}} found load balancing to be the classical technique that survived best,
at **36%**. Even that was weakened, because requests stop being alike when one costs forty
times as much as another. This chapter shows what that 36% really looks like. The answer is
more specific, and more useful, than "requests differ."

The specific fact is this. The *service time* of a generation request (how long the model
takes to produce the answer) depends on **output length**. You do not know the output length
when you accept the request, and it varies by an order of magnitude — roughly a factor of ten.
So a queue of model calls has a *coefficient of variation* far above the value near 1 that
web systems are built around. The coefficient of variation is the spread of the times divided
by their average. Queueing theory says that waiting time grows with the **square** of that
quantity.

{{sec:9-practical-example}} measures six workloads with **identical mean service time**. At the
same utilisation, their mean wait ranges from 2.34s to 8.50s. That is a factor of **3.6**,
caused entirely by variance ({{eq:variance-not-mean-drives-wait}}). Now give each workload a
3-second wait budget. The tightest workload can run at **74.9%** utilisation and the loosest
only at **45.1%**. That is a **1.66×** difference in the number of machines, for the same
traffic and the same average. In plain words: two services that look identical on an
"average time" chart can need very different hardware bills.

The second half of the chapter is about streaming, the standard response to slow generation.
It contains this part's third example of a metric that improves while the thing it measures
gets worse.

## 3. Prerequisites

You need {{ch:sd-architecture}}'s three properties
({{eq:three-properties-break-the-stack}}). The *expensive* one matters most here. Differences
in cost and differences in time are the same thing, measured in different units.

{{eq:semantic-failure-has-no-instrument}} is a pattern this chapter repeats twice more. It
describes a dashboard that is accurate about its own number and silent about the one that
matters. Here, a mean-latency dashboard and a streaming-effectiveness percentage both behave
that way.

{{eq:cache-threshold-is-an-error-cost-decision}} from {{ch:sd-routing-caching}} is assumed. A
cache changes which answer lengths reach the queue, so it changes everything in this chapter.

Some familiarity with queueing notation ($M/G/1$, utilisation $\rho$) helps, but
{{sec:5-formal-explanation}} defines everything it uses.

## 4. Intuitive Explanation

Here is what makes generation queues behave unlike web queues. It is worth saying before any
maths.

When a web request arrives, the server roughly knows what it is about to do. Fetch some rows
from a database, fill in a page template, send it back. Service times cluster close together.
When a generation request arrives, the server knows the prompt. It does not know how long the
answer will be — it might be forty tokens or four thousand. (A *token* is a small piece of
text, roughly a word or part of a word.) So the service time depends on something that has not
been decided yet.

Now think about what a queue does with that. Queueing is really about **collisions**. A
request waits because something else is already being served. If every job takes about the
same time, a collision costs you about that time. If most jobs are short and a few are
enormous, then most collisions are cheap. But now and then you arrive behind a monster, and
you wait for the monster.

The key point is that the monster's cost is not averaged away. It lands entirely on whoever is
behind it. And the longer the monster runs, the more people pile up behind it. That is why
waiting time depends on the **square** of the variability, not on the average. A job twice as
long is twice as slow *and* blocks twice as many people. Picture a supermarket checkout. One
customer with a full trolley does not just take longer. Everyone who joins the queue while
they are being served waits too.

The practical consequence goes against the usual instinct. When a queue of model calls gets
slow, the reflex is to add capacity or find a faster model. Both work, and both are
expensive. The cheaper lever is usually to **make the service times more alike**. You can cap
the output length. You can put long generations in their own queue. You can batch requests by
expected length. Each of these attacks the term that gets squared.

There is a second-order effect worth seeing before the formal part. It explains why this feels
worse in practice than the arithmetic suggests. The people who suffer most from a monster job
are not a random sample of your users. They are the ones who happened to arrive while it was
running. And arrivals cluster, because traffic comes in *bursts*. So the average tells you
the wait is spread thinly across everyone. In fact it is concentrated on whoever was unlucky,
in bursts, again and again. The mean is not just uninformative here. It describes an
experience that nobody actually has.

That also explains a common and confusing sight: complaints about slowness that do not match
any dashboard. Say your *p50* (the median wait — half of requests are faster) is fine. Your
*p99* (the wait that 99% of requests beat) is acceptable. Users still say the product is slow.
The likely explanation is that the distribution has a shape your percentiles are summarising
away. The users who complain are, again and again, the ones landing behind the tail.

Fair load balancing deserves its own warning. Spreading requests evenly across *workers* (the
servers handling requests) is exactly right when requests are alike. But suppose one request
in twenty is a monster. Then spreading evenly guarantees that **every worker gets a monster**.
So every worker has a queue of people stuck behind one. Sending the long jobs to a few
dedicated workers is worse for those jobs and much better for everyone else. Since the long
jobs were going to be slow anyway, that is usually the right trade. Think of the "10 items or
fewer" lane in a shop: it exists so that small baskets never get stuck behind full trolleys.

Streaming is the other half of the chapter. Its idea seems simple. You show the tokens as they
arrive, so the user starts reading right away instead of staring at a loading spinner. This
works beautifully — as long as tokens arrive faster than the user reads them. A person reads
about five tokens a second. If you send tokens faster than that, the user never runs out of
text, and never waits again after the first token.

But each request's emission rate falls as concurrency rises. A shared *accelerator* (the GPU
or similar chip running the model) splits its total speed among every request in flight. So at
some concurrency, each request's emission rate drops to reading speed. Past that point, the
user is waiting on tokens again. **Streaming's protection has a cliff, and the cliff is at a
concurrency you can compute from two numbers.**

## 5. Formal Explanation

Consider an $M/G/1$ queue. That name is standard shorthand. It means Poisson arrivals at rate
$\lambda$, so requests come in at random but at a steady average rate. There is one server.
Service times come from a general distribution $S$ with mean $\mathbb{E}[S]$ and
second moment $\mathbb{E}[S^2]$. (The *second moment* is the average of the squared service
times; it grows quickly when a few jobs are very long.) Utilisation is $\rho = \lambda\,\mathbb{E}[S]$:
the share of time the server is busy.

The Pollaczek–Khinchine formula gives the mean time a request waits in the queue before
service starts:

$$ \mathbb{E}[W] \;=\; \frac{\lambda\,\mathbb{E}[S^2]}{2\,(1 - \rho)} $$ (eq:variance-not-mean-drives-wait)

Writing $\mathbb{E}[S^2] = \mathbb{E}[S]^2(1 + c_v^2)$ with $c_v$ the coefficient of
variation, this becomes

$$ \mathbb{E}[W] \;=\; \frac{\rho\,\mathbb{E}[S]\,(1 + c_v^2)}{2\,(1 - \rho)} $$

This form separates the three things that drive waiting. Utilisation adds the familiar
$\rho/(1-\rho)$ blow-up: as the server gets close to fully busy, waiting shoots up. Mean
service time adds in a straight line. And variability adds through $c_v^2$ — **it grows with
the square of the spread**. A workload with $c_v = 2$ waits five times as long as one with
$c_v = 0$ at the same $\rho$ and the same mean. In plain words: same average job, same
busyness, five times the wait, purely because the jobs are uneven.

For generation, $S \approx \alpha + \beta L$ where $L$ is output length. Here alpha is a fixed
start-up time and beta is the time per output token. So
$c_v(S) \approx \beta\,\sigma_L / (\alpha + \beta\,\mathbb{E}[L])$, where sigma is the spread
of the lengths. The variability of service time comes almost entirely from the variability of
output length. And that is a property of the task and the prompt, not of your
infrastructure.

Now the balancing question. Say you have $m$ workers and a job-size distribution with a heavy
tail. Compare two policies.

- **Fair balancing** sends each arrival to a worker chosen at random. So each worker sees the
  full distribution. Every worker has
  $c_v$ equal to the global $c_v$, and every worker's queue pays the full
  {{eq:variance-not-mean-drives-wait}} penalty.
- **Size-segregated balancing** sends jobs above a length threshold $\theta_L$ to a dedicated
  pool of $m_2$ workers. The rest go to the other $m_1 = m - m_2$ workers.

Let $p$ be the share of jobs above $\theta_L$. The short pool now sees a *truncated*
distribution — the long tail has been cut off — so its $c_v$ is much smaller. Its waiting time
falls by roughly the ratio of the $(1 + c_v^2)$ terms:

$$ \frac{\mathbb{E}[W_{\text{short}}]}{\mathbb{E}[W_{\text{fair}}]} \;\approx\; \frac{1 + c_{v,\text{short}}^2}{1 + c_v^2}\cdot\frac{1 - \rho}{1 - \rho_{\text{short}}} $$ (eq:tail-concentration-beats-fair-balancing)

A share $(1-p)$ of the traffic gets the improved term, and only $p$ gets the worse one. So the
average wait, weighted by traffic, improves whenever the tail is thin in count but thick in
mass. That means few long jobs, but those few carry a lot of the total work. That is exactly
the generation case.

For streaming, let $R$ be the reader's reading rate in tokens per second. Let $G$ be the
generation rate for one request, and $T$ the *time to first token* (TTFT). A user who starts
reading at time $T$ uses up tokens at rate $R$ and receives them at rate $G$. If $G \ge R$ the
*buffer* (text shown but not yet read) never empties, and the perceived wait is just $T$. If
$G < R$ the reader *starves* — runs out of text and has to wait. The total perceived wait for
an answer of length $L$ is then

$$ P \;=\; T \;+\; \max\!\left(0,\; L\left(\frac{1}{G} - \frac{1}{R}\right)\right) $$ (eq:streaming-helps-until-the-reader-catches-up)

Say the server's total throughput $A$ is shared over a concurrency $c$. Then $G = A/c$, so the
starvation condition $G < R$ becomes $c > A/R$. **The crossover concurrency is $A/R$ — server
throughput divided by reading speed.** It has nothing to do with how the streaming itself is
implemented.

## 6. Mathematical Foundation

Two consequences of {{eq:streaming-helps-until-the-reader-catches-up}} are worth stating on
their own.

Below the crossover, $P = T$ exactly, with no dependence on $L$. So suppose you have a budget
$P^\star$ for perceived wait. The maximum concurrency it allows comes from inverting the
time-to-first-token function alone:

$$ c_{\max} \;=\; T^{-1}(P^\star), \qquad \text{independent of } L $$ (eq:streaming-capacity-is-set-by-ttft)

This is a strong and useful claim. **With streaming, answer length does not affect capacity
at all** — until the crossover. Past it, length affects capacity completely.
{{sec:9-practical-example}} shows the same maximum concurrency, 173, for answers from 80 to 1400
tokens. Without streaming the maximum runs from 33 down to 2.

The second consequence is the trap. The *fraction* of latency that streaming removes is

$$ \frac{P_{\text{none}} - P_{\text{stream}}}{P_{\text{none}}} = \frac{L/G}{T + L/G} \quad (\text{below crossover}) $$

This fraction **increases** with $L/G$ — that is, it gets better as generation gets slower.
Meanwhile $P_{\text{stream}} = T$ is also growing, because time-to-first-token gets worse
under the same concurrency that slowed $G$. So the percentage and the experience move in
opposite directions. A team tracking the percentage sees improvement while users wait longer.
This is {{eq:semantic-failure-has-no-instrument}}'s pattern, now in a latency dashboard.

Finally, see what {{eq:variance-not-mean-drives-wait}} means for capacity arithmetic. Set
$\mathbb{E}[W] = W^\star$ (your wait budget) and solve for $\rho$:

$$ \rho^\star \;=\; \frac{2W^\star}{2W^\star + \mathbb{E}[S](1 + c_v^2)} $$

So the number of machines needed for arrival rate $\lambda$ is
$m = \lambda\mathbb{E}[S]/\rho^\star$. This is **linear in $(1 + c_v^2)$**: double that term
and you roughly double the machines. Halving the coefficient of variation is worth more than
any realistic improvement in mean service time.

## 7. Internal Mechanics

**Where the variance really comes from.** In most products the output length distribution is
*bimodal* — it has two humps. There is a large mass of short answers and a thin tail of long
ones. The long ones are often triggered by a recognisable group of prompts: "summarise this
document", "write the code", "explain in detail". The fact that the tail is *identifiable from
the prompt* is the single most useful practical fact in this chapter. It makes segregation
possible to build. You do not need to know the exact length, only which side of a threshold it
will probably fall on.

**Why admission control beats queue management.** *Admission* is the moment a request is
accepted into the system. Once a long job is being served, no scheduling policy can undo the
*head-of-line blocking* it causes — the jobs behind it are simply stuck. So the lever has to
be pulled at admission. You can route by predicted length, or cap `max_tokens` for each
*surface* (each place in the product that calls the model). Capping is blunt and effective.
Prediction is better, but needs a small classifier. That classifier's mistakes are cheap in
one direction and expensive in the other.

**Why length caps work better than they should.** Capping `max_tokens` looks like a crude
tool. It makes nothing faster. It just refuses to do some of the work. But wait time grows
with the second moment, and cutting off the tail removes far more of $\mathbb{E}[S^2]$ than
of $\mathbb{E}[S]$. A cap that cuts mean service time by 5% can cut the second moment by 30%.
It is the second moment that the queue charges you for. In plain words: trimming the few
longest jobs barely changes the average, but it removes most of the pain. This is the most
powerful single line of configuration in most generation deployments. It is usually set by
product instinct, not by measurement.

**The predictor's lopsided errors.** A length predictor used to split traffic can make two
kinds of mistake. Sending a short job to the long pool wastes a little capacity and harms
nobody. Sending a long job to the short pool brings back exactly the head-of-line blocking the
split was built to prevent. One such job undoes the benefit for everyone queued behind it. So
the predictor should be tuned to *over*-predict length. You want high *recall* on the long
class (it should catch nearly every long job), even if its *precision* is poor (it also flags
many short ones). That is the opposite of how a classifier is usually tuned. Say so clearly to
whoever builds it.

**Continuous batching changes the model.** {{cite:kwon2023pagedattention}}'s memory
management lets requests join and leave a running *batch* (a group processed together),
instead of waiting for a batch to finish. That turns much of the classic queueing wait into
*per-token contention* — requests slowing each other down while they run. It does not remove
the variance problem. It moves it, from waiting before service to running slower during
service. The $A/c$ term in {{eq:streaming-helps-until-the-reader-catches-up}} is exactly where
it shows up again.

**Prefill versus decode.** {{cite:pope2022inference}} separates two phases. *Prefill*
processes the whole prompt and is limited by raw compute. *Decode* produces output tokens one
at a time and is limited by memory bandwidth. Time-to-first-token is dominated by prefill, so
by *input* length. The per-token rate is dominated by decode, so by concurrency. Since
{{eq:streaming-capacity-is-set-by-ttft}} makes capacity depend on TTFT alone below the
crossover, **long prompts cost capacity in a way long answers do not**. That is the reverse of
what most teams first assume.

**Speculative decoding as a variance tool.** {{cite:leviathan2023speculative}}'s method uses a
small fast model to guess several tokens that the big model then checks. It raises $G$ without
changing the model's outputs. Under {{eq:streaming-helps-until-the-reader-catches-up}} that
pushes the crossover $A/R$ outward in proportion. So it is a capacity gain, not just a speed
gain.

## 8. Implementation

The first listing takes six workloads with identical mean service time. It measures what their
variance costs in wait, in sustainable utilisation, and in machines.

```python {tier=A name=bw1}
"""Heavy-tailed service times make queueing behave unlike anything in a web stack.

ch:sd-architecture found load balancing survives at 36% because requests stop being
equivalent. This listing measures what that actually does to a queue.

The mechanism is standard queueing theory, but the parameter regime is not. A web
request's service time has a coefficient of variation near 1; a generation request's
depends on OUTPUT LENGTH, which is not known when the request is admitted and varies
by an order of magnitude. Pollaczek-Khinchine says waiting time scales with the
SQUARE of that variability (eq:variance-not-mean-drives-wait).
"""
import math

# Six workloads with the same MEAN service time and different variability.
# (label, service times in seconds with equal probability each)
WORKLOADS = [
    ("uniform-ish",      [1.8, 1.9, 2.0, 2.1, 2.2]),
    ("mild spread",      [1.0, 1.5, 2.0, 2.5, 3.0]),
    ("web-like",         [0.5, 1.0, 1.8, 2.7, 4.0]),
    ("generation-like",  [0.4, 0.7, 1.2, 2.4, 5.3]),
    ("long tail",        [0.3, 0.4, 0.6, 1.2, 7.5]),
    ("very long tail",   [0.2, 0.3, 0.4, 0.6, 8.5]),
]


def moments(times):
    n = len(times)
    m1 = sum(times) / n
    m2 = sum(t * t for t in times) / n
    var = m2 - m1 * m1
    return m1, var, math.sqrt(var) / m1


def pk_wait(m1, m2_raw, lam):
    """Pollaczek-Khinchine mean waiting time in an M/G/1 queue."""
    rho = lam * m1
    if rho >= 1.0:
        return float("inf")
    return lam * m2_raw / (2 * (1 - rho))


print("Six workloads with the SAME mean service time and different variability.")
print("Coefficient of variation (CV) is the standard deviation over the mean.")
print()
print(f"{'workload':>18}{'mean':>8}{'variance':>11}{'CV':>8}{'CV squared':>13}")
print("-" * 58)
mom = {}
for label, times in WORKLOADS:
    m1, var, cv = moments(times)
    mom[label] = (m1, var, cv, sum(t * t for t in times) / len(times))
    print(f"{label:>18}{m1:>8.2f}{var:>11.3f}{cv:>8.2f}{cv * cv:>13.2f}")

print()
print()
print("Mean wait in the queue at 70% utilisation. The mean service time is")
print("identical across every row; only the spread differs.")
print()
LAM = 0.70 / mom["uniform-ish"][0]
print(f"{'workload':>18}{'CV':>8}{'mean wait':>12}{'vs uniform':>13}"
      f"{'total latency':>15}")
print("-" * 66)
waits = {}
for label, times in WORKLOADS:
    m1, var, cv, m2raw = mom[label]
    w = pk_wait(m1, m2raw, LAM)
    waits[label] = w
    ratio = w / pk_wait(*[mom["uniform-ish"][i] for i in (0, 3)], LAM)
    print(f"{label:>18}{cv:>8.2f}{w:>12.2f}s{ratio:>12.1f}x{w + m1:>14.2f}s")

print()
print()
print("The same workloads as utilisation rises. This is where a capacity plan")
print("built on mean service time goes wrong.")
print()
UTILS = [0.50, 0.70, 0.80, 0.90, 0.95]
print(f"{'workload':>18}" + "".join(f"{u:>11.0%}" for u in UTILS))
print("-" * 73)
grid = {}
for label, times in WORKLOADS:
    m1, var, cv, m2raw = mom[label]
    row = []
    for u in UTILS:
        lam = u / m1
        row.append(pk_wait(m1, m2raw, lam))
    grid[label] = row
    print(f"{label:>18}" + "".join(f"{w:>10.2f}s" for w in row))

print()
print()
print("What utilisation each workload can actually sustain under a 3-second")
print("wait budget -- the number a capacity plan needs and the mean cannot give.")
print()
BUDGET = 3.0
print(f"{'workload':>18}{'CV':>8}{'max utilisation':>18}{'headroom lost':>16}")
print("-" * 62)
cap = {}
for label, times in WORKLOADS:
    m1, var, cv, m2raw = mom[label]
    lo, hi = 0.0, 0.999
    for _ in range(60):
        mid = (lo + hi) / 2
        if pk_wait(m1, m2raw, mid / m1) <= BUDGET:
            lo = mid
        else:
            hi = mid
    cap[label] = lo
    print(f"{label:>18}{cv:>8.2f}{lo:>18.1%}"
          f"{cap['uniform-ish'] - lo:>16.1%}")

print()
print()
print("And the cost of that lost headroom, in machines. Serving the same traffic")
print("at the utilisation each workload can actually sustain:")
print()
print(f"{'workload':>18}{'max utilisation':>18}{'machines needed':>18}"
      f"{'vs uniform':>13}")
print("-" * 68)
base = 1.0 / cap["uniform-ish"]
fleet = {}
for label, times in WORKLOADS:
    n = 1.0 / cap[label]
    fleet[label] = n
    print(f"{label:>18}{cap[label]:>18.1%}{n:>18.2f}{n / base:>12.2f}x")

print(f"""
Every workload in the first table has the same mean service time. A capacity plan
built on means cannot tell them apart, and a dashboard reporting mean latency will
show them as identical systems.

They are not. At {0.70:.0%} utilisation the mean wait ranges from
{waits['uniform-ish']:.2f}s to {waits['very long tail']:.2f}s -- a factor of
{waits['very long tail'] / waits['uniform-ish']:.0f} between the tightest and the
loosest, driven entirely by variance (eq:variance-not-mean-drives-wait).

The reason is in the Pollaczek-Khinchine formula: waiting time depends on the
SECOND moment of service time, so it scales with the square of the coefficient of
variation. The `very long tail` row has a CV of
{mom['very long tail'][2]:.2f}, and {mom['very long tail'][2]:.2f} squared is
{mom['very long tail'][2] ** 2:.1f} -- which is most of the factor of
{waits['very long tail'] / waits['uniform-ish']:.0f}.

**Generation workloads live at the wrong end of this table.** Output length varies
by an order of magnitude and is unknown at admission, so a queue of generation
requests has a CV near the `generation-like` row
({mom['generation-like'][2]:.2f}) or worse, where the wait is already
{waits['generation-like'] / waits['uniform-ish']:.1f} times the uniform case.

The utilisation grid is where this becomes a capacity decision rather than a
curiosity. Under a {BUDGET:.0f}-second wait budget, the uniform workload sustains
{cap['uniform-ish']:.0%} utilisation. The `generation-like` workload sustains
{cap['generation-like']:.0%}, and `very long tail` sustains
{cap['very long tail']:.0%}.

That translates directly into hardware. Serving the same arrival rate at each
workload's sustainable utilisation needs
{fleet['generation-like'] / base:.2f} times the machines for `generation-like` and
{fleet['very long tail'] / base:.2f} times for `very long tail` -- **for identical
mean service time and identical traffic**.

So the practical rule is short and it contradicts the usual instinct. When a queue
of model calls is slow, the first move is not more capacity and not a faster model.
**It is reducing the variance of service time**, because variance is what the wait
is made of. Splitting long generations out of the main queue, capping output length,
or batching by expected length all attack the second moment directly, and each one
buys more than the equivalent spend on machines.

This is also why ch:sd-architecture found load balancing surviving at only
{0.36:.0%}. Balancing distributes requests evenly, which is the right policy when
requests are equivalent. Here it distributes a heavy tail evenly across every
worker, guaranteeing that every worker has one -- when the better policy is to
concentrate the tail somewhere it can be managed.""")
```

## 9. Practical Example

Six workloads, the same mean, different spread:

```
          workload    mean   variance      CV   CV squared
----------------------------------------------------------
       uniform-ish    2.00      0.020    0.07         0.01
       mild spread    2.00      0.500    0.35         0.13
          web-like    2.00      1.556    0.62         0.39
   generation-like    2.00      3.188    0.89         0.80
         long tail    2.00      7.660    1.38         1.92
    very long tail    2.00     10.580    1.63         2.65
```

Every workload has a mean of 2.00. Only the variance changes. A capacity plan built on means
cannot tell these apart. At 70% utilisation:

```
          workload      CV   mean wait   vs uniform  total latency
------------------------------------------------------------------
       uniform-ish    0.07        2.34s         1.0x          4.34s
       mild spread    0.35        2.62s         1.1x          4.62s
          web-like    0.62        3.24s         1.4x          5.24s
   generation-like    0.89        4.19s         1.8x          6.19s
         long tail    1.38        6.80s         2.9x          8.80s
    very long tail    1.63        8.50s         3.6x         10.50s
```

That is a factor of **3.6** between the tightest and the loosest, from variance alone
({{eq:variance-not-mean-drives-wait}}). Generation workloads sit at the `generation-like` row
or worse. That row already waits **1.8×** as long as the uniform case.

Under a 3-second wait budget the difference becomes a capacity number:

```
          workload      CV   max utilisation   headroom lost
--------------------------------------------------------------
       uniform-ish    0.07             74.9%            0.0%
       mild spread    0.35             72.7%            2.2%
          web-like    0.62             68.4%            6.6%
   generation-like    0.89             62.5%           12.4%
         long tail    1.38             50.7%           24.2%
    very long tail    1.63             45.1%           29.8%
```

The uniform workload can run at **74.9%** utilisation. `generation-like` manages **62.5%**
and `very long tail` only **45.1%**. So serving the same traffic needs **1.20×** and **1.66×**
as many machines respectively. That is for identical mean service time and identical arrival
rate. In plain words: the very-long-tail service needs two-thirds more hardware, purely
because its jobs are uneven.

This is also why {{ch:sd-architecture}} found load balancing surviving at only 36%. Spreading
evenly is correct for requests that are alike. Here it guarantees that every worker gets its
own copy of the tail ({{eq:tail-concentration-beats-fair-balancing}}).

The second listing turns to streaming.

```python {tier=A name=bw2}
"""Streaming hides latency until it does not, and it stops helping under load.

Streaming is the standard answer to slow generation: show tokens as they arrive and
the user starts reading immediately. The usual claim is that this converts a long
wait into a short one.

It converts a long wait into a short one ONLY while tokens arrive faster than the
user reads them. Below that rate the user catches up and waits at the reader's pace,
and the benefit collapses (eq:streaming-helps-until-the-reader-catches-up).

The sharp part is where that happens. Per-request token rate falls as concurrency
rises, because a shared accelerator divides its throughput among in-flight requests
(cite:kwon2023pagedattention). So streaming stops working precisely under load --
which is when the latency it was hiding actually appears.
"""
READ_RATE = 5.0        # tokens/sec a person reads, ~250 words per minute
TTFT_BASE = 0.35       # seconds to first token, unloaded
AGG_TOKENS = 900.0     # aggregate tokens/sec the server can emit across requests
LENGTHS = [80, 250, 600, 1400]


def rates(concurrency):
    """Per-request token rate and time-to-first-token at a concurrency level."""
    per = AGG_TOKENS / concurrency
    ttft = TTFT_BASE * (1 + 0.06 * concurrency)   # queueing ahead of first token
    return per, ttft


def perceived(length, concurrency, streaming):
    """Seconds the user spends waiting rather than reading."""
    per, ttft = rates(concurrency)
    if not streaming:
        # Nothing appears until the whole answer is generated.
        return ttft + length / per
    # Streaming: the user waits for the first token, then waits only for the
    # amount by which generation lags reading.
    starve = length * (1.0 / per - 1.0 / READ_RATE)
    return ttft + max(0.0, starve)


print("A shared accelerator emitting %.0f tokens/sec in aggregate. Per-request"
      % AGG_TOKENS)
print("rate falls as concurrency rises; a reader consumes %.0f tokens/sec."
      % READ_RATE)
print()
print(f"{'concurrency':>13}{'tokens/sec each':>18}{'time to first token':>21}"
      f"{'vs reader':>12}")
print("-" * 64)
CONC = [1, 8, 30, 90, 180, 360]
info = {}
for c in CONC:
    per, ttft = rates(c)
    info[c] = (per, ttft)
    print(f"{c:>13}{per:>18.1f}{ttft:>20.2f}s{per / READ_RATE:>11.1f}x")

print()
print()
print("Perceived wait for a 600-token answer -- the seconds the user spends")
print("looking at an incomplete screen rather than reading.")
print()
L = 600
print(f"{'concurrency':>13}{'no streaming':>15}{'streaming':>12}"
      f"{'saved':>10}{'saved %':>10}")
print("-" * 60)
save = {}
for c in CONC:
    a = perceived(L, c, False)
    b = perceived(L, c, True)
    save[c] = (a, b, a - b, (a - b) / a)
    print(f"{c:>13}{a:>14.2f}s{b:>11.2f}s{a - b:>9.2f}s{(a - b) / a:>10.0%}")

print()
print()
print("The same sweep across answer lengths. Streaming's benefit is a function of")
print("both length and load, and it disappears in the same corner from both.")
print()
print(f"{'answer length':>15}" + "".join(f"{c:>11}" for c in CONC))
print("-" * 81)
grid = {}
for length in LENGTHS:
    row = []
    for c in CONC:
        a = perceived(length, c, False)
        b = perceived(length, c, True)
        row.append((a - b) / a)
    grid[length] = row
    print(f"{length:>15}" + "".join(f"{v:>10.0%} " for v in row))

print()
print()
print("The threshold: the concurrency at which per-request generation drops to")
print("reading speed. Past it, streaming no longer hides anything.")
print()
CROSS = AGG_TOKENS / READ_RATE
print(f"aggregate throughput      {AGG_TOKENS:>8.0f} tokens/sec")
print(f"reader consumption rate   {READ_RATE:>8.0f} tokens/sec")
print(f"crossover concurrency     {CROSS:>8.0f} concurrent requests")
print()
print(f"{'concurrency':>13}{'tokens/sec each':>18}{'streaming still hides':>24}")
print("-" * 57)
for c in CONC:
    per, _ = info[c]
    verdict = "yes, fully" if per >= READ_RATE else "no, reader starves"
    print(f"{c:>13}{per:>18.1f}{verdict:>24}")

print()
print()
print("And what that does to a latency budget. A 4-second perceived-wait target,")
print("by answer length, with and without streaming:")
print()
TARGET = 4.0
print(f"{'answer length':>15}{'max concurrency (no stream)':>30}"
      f"{'max concurrency (stream)':>28}")
print("-" * 73)
cap = {}
for length in LENGTHS:
    best = {}
    for mode in (False, True):
        ok = 0
        for c in range(1, 2001):
            if perceived(length, c, mode) <= TARGET:
                ok = c
            else:
                break
        best[mode] = ok
    cap[length] = best
    print(f"{length:>15}{best[False]:>30}{best[True]:>28}")

print(f"""
The first table is the mechanism. At concurrency 1 each request gets
{info[1][0]:.0f} tokens/sec -- {info[1][0] / READ_RATE:.0f} times faster than a
person reads. At concurrency 360 each gets {info[360][0]:.1f} tokens/sec, which is
{info[360][0] / READ_RATE:.1f} times the reading rate. Somewhere between those the
reader stops being the bottleneck and the server starts being one.

The crossover is exact: {AGG_TOKENS:.0f} aggregate tokens/sec divided by a
{READ_RATE:.0f} tokens/sec reader gives **{CROSS:.0f} concurrent requests**
(eq:streaming-helps-until-the-reader-catches-up). Below it, streaming hides the
entire generation time. Above it, the reader has caught up and every additional
token is a token the user waits for.

What makes this worth a chapter is the SHAPE of the collapse. It is not a gradual
decay -- the saved-percentage column rises to {save[180][3]:.0%} at the crossover
and only then falls off, to {save[360][3]:.0%} at twice the crossover. A cliff, not
a slope, and nothing in the percentage warns you that you are approaching it.

Which sets up the trap. Read down the streaming column in absolute seconds:
{save[1][1]:.2f}s, {save[8][1]:.2f}s, {save[30][1]:.2f}s, {save[90][1]:.2f}s,
{save[180][1]:.2f}s. The user's wait has grown by a factor of
{save[180][1] / save[1][1]:.0f} while the headline saving improved from
{save[1][3]:.0%} to {save[180][3]:.0%}.

**The percentage saved gets better as the experience gets worse.** Streaming is
doing more work than ever -- it is hiding {save[180][2]:.0f} seconds at the
crossover -- and the user is still waiting {save[180][1]:.1f} seconds, because
time-to-first-token degrades with concurrency and streaming cannot hide the wait
before the first token.

That is this part's recurring failure, in a third form. ch:sd-architecture had an
availability graph that stayed green while answers went wrong; ch:sd-routing-caching
had a hit-rate dashboard that rose while total cost rose with it. Here a
streaming-effectiveness metric climbs to {save[180][3]:.0%} while the thing it
claims to measure gets {save[180][1] / save[1][1]:.0f} times worse. **Measure
perceived wait in seconds, never the percentage streaming saved.**

The length grid shows the benefit is real and large away from the cliff:
{grid[LENGTHS[-1]][2]:.0%} for a {LENGTHS[-1]}-token answer at concurrency 30
against {grid[LENGTHS[0]][2]:.0%} for an {LENGTHS[0]}-token one. Long answers are
where streaming earns its keep, and they are also where the queue cost is highest --
which is the tension the next paragraph turns into a warning.

The capacity table is why this belongs in system design rather than front-end work.
Under a {TARGET:.0f}-second perceived-wait target, a {L}-token answer supports
{cap[L][False]} concurrent requests without streaming and **{cap[L][True]}** with it
-- a factor of {cap[L][True] / max(cap[L][False], 1):.0f}. That is a genuine and
large capacity gain, and it is bounded by the crossover rather than by the
implementation: past {CROSS:.0f} concurrent requests no amount of front-end work
recovers it, and the remaining levers are the ones from this chapter's first
listing -- cut the variance, cap the length, or buy throughput.

One consequence to carry forward. Because streaming makes perceived wait nearly
independent of answer length below the crossover, it removes the user-facing reason
to prefer short answers -- while the queueing cost of length, which scales with the
second moment of service time (eq:variance-not-mean-drives-wait), is untouched.
**Streaming hides the cost of length from the user and not from the system.** A
product tuned on perceived latency alone drifts toward longer answers until the
queue notices, and the queue notices as a cliff.""")
```

Each request's emission rate falls as concurrency rises, while time-to-first-token rises:

```
  concurrency   tokens/sec each  time to first token   vs reader
----------------------------------------------------------------
            1             900.0                0.37s      180.0x
            8             112.5                0.52s       22.5x
           30              30.0                0.98s        6.0x
           90              10.0                2.24s        2.0x
          180               5.0                4.13s        1.0x
          360               2.5                7.91s        0.5x
```

The crossover is exact. 900 tokens/sec in total, divided by a reader at 5 tokens/sec, gives
**180 concurrent requests** ({{eq:streaming-helps-until-the-reader-catches-up}}). At that
point each request gets exactly reading speed — the "1.0x" row.

For a 600-token answer:

```
  concurrency   no streaming   streaming     saved   saved %
------------------------------------------------------------
            1          1.04s       0.37s     0.67s       64%
            8          5.85s       0.52s     5.33s       91%
           30         20.98s       0.98s    20.00s       95%
           90         62.24s       2.24s    60.00s       96%
          180        124.13s       4.13s   120.00s       97%
          360        247.91s     127.91s   120.00s       48%
```

Two things stand out. First, the collapse is a **cliff, not a slope**. The saved percentage
climbs to **97%** right at the crossover, and only then falls to **48%**. Nothing in the
percentage warns you that the drop is coming.

Second, and worse: read the streaming column in seconds — 0.37s, 0.52s, 0.98s, 2.24s,
**4.13s**. The user's wait grew **11×** while the headline saving improved from 64% to 97%.
**The percentage saved gets better as the experience gets worse.** The reason is that
time-to-first-token gets worse with concurrency, and streaming cannot hide the wait before the
first token appears.

```mermaid {#fig:streaming caption="Below the crossover, streaming makes perceived wait equal to time-to-first-token regardless of answer length. Above it, the reader starves and length returns in full."}
flowchart TD
  A["request admitted"] --> B["prefill<br/>sets TTFT"]
  B --> C{"per-request rate<br/>vs reading rate"}
  C -->|"G >= R"| D["perceived wait = TTFT<br/>length does not matter"]
  C -->|"G < R"| E["reader starves<br/>wait grows with length"]
  D --> F["capacity set by TTFT alone"]
  E --> G["capacity set by throughput"]
```

That is this part's third example of the same failure. First, an availability graph stayed
green while answers went wrong. Second, a cache hit-rate dashboard rose while total cost rose.
Now a streaming metric improves while users wait longer. **Measure perceived wait in seconds,
never the percentage streaming saved.**

The capacity table shows what streaming really buys:

```
  answer length   max concurrency (no stream)    max concurrency (stream)
-------------------------------------------------------------------------
             80                            33                         173
            250                            12                         173
            600                             5                         173
           1400                             2                         173
```

Without streaming, capacity collapses as answers get longer — from 33 down to 2. With
streaming it is **173 for every length**. Below the crossover, perceived wait is
time-to-first-token and nothing else ({{eq:streaming-capacity-is-set-by-ttft}}). For a
600-token answer that is a **35×** gain in capacity. The limit is set by the crossover, not by
how the front end is built.

## 10. Production Considerations

Measure the service-time *distribution*, not just its mean. Publish $c_v$ or the
second moment next to p50 and p99. It is the number capacity planning needs, and almost
nobody records it.

Separate long generations at admission. Use a predictor that looks at the prompt, or an
explicit split between product surfaces. The tail can usually be spotted before generation
starts. That is what makes {{eq:tail-concentration-beats-fair-balancing}} something you can
build, rather than just something true.

Cap `max_tokens` for each surface, and treat the cap as a capacity setting, not a product one.
It is the bluntest control you have over $c_v$, and it works at once.

Wherever you use streaming, alert on time-to-first-token, not total latency.
{{eq:streaming-capacity-is-set-by-ttft}} makes TTFT the binding limit below the crossover.
Total latency will look alarming while the experience is fine.

Compute $A/R$ for your deployment and draw it on the capacity dashboard as a hard line. Watching
concurrency approach it is the most useful early warning in this chapter. And you can work it
out easily from numbers you already have.

Treat prompt length as a capacity variable. TTFT is dominated by prefill
({{cite:pope2022inference}}). So when the amount of retrieved context in prompts grows, it eats
streaming capacity directly. That links this chapter to {{ch:sd-retrieval-agents}}.

## 11. Common Mistakes

**Capacity planning on mean service time.** It cannot tell a workload that can run at 74.9%
from one that can only run at 45.1%.

**Balancing fairly across a heavy tail.** This guarantees every worker gets a share of the
tail.

**Adding capacity when the problem is variance.** More machines change $\rho$. They do not
touch $c_v^2$, and that second term is usually the bigger one.

**Reporting streaming's percentage saving.** It improves as the experience gets worse.

**Assuming streaming makes length free.** It makes length free *to the user*, but the queue
still pays for it in full.

**Treating TTFT as a front-end concern.** It is the capacity limit below the crossover.

## 12. Failure Modes

**Silent crossover breach.** Concurrency rises past $A/R$ and perceived latency suddenly
behaves differently. Dashboards showing percentage saved do not move in a way anyone notices.

**Head-of-line collapse.** A batch of long generations arrives together, and every worker
blocks at the same moment. This is the correlated version of the tail problem. It is worse than
the independent case the formula assumes.

**Prompt-growth capacity leak.** Retrieved context grows, so prefill grows, so TTFT grows. Then
streaming capacity falls, with no change to the model, the traffic or the answer length.

**Cap-induced truncation.** A `max_tokens` cap set for capacity reasons quietly cuts answers
short. That is a *semantic failure* — the answer is wrong, not slow. {{ch:sd-architecture}}'s
missing instrument would have caught it. The latency dashboard will not.

**Batching-induced fairness inversion.** Under a steady stream of short requests, continuous
batching can keep long requests waiting forever. A latency problem becomes a *liveness*
problem: some requests never finish at all.

## 13. Alternatives

**Synchronous request-response with a hard timeout.** The client waits for the full answer,
and gives up after a fixed time. It is simple, and correct when answers are short and similar.
It fails exactly where $c_v$ is large.

**Full asynchrony with polling or callbacks.** The client submits the job and checks back
later, or gets notified when it is done. This takes queueing delay out of the user's path
entirely. The cost is a much more complex client and a notification channel. It is right for
genuinely long work — the tail from {{eq:tail-concentration-beats-fair-balancing}}, handled
as a different product surface rather than a different worker pool.

**Speculative decoding.** {{cite:leviathan2023speculative}} raises $G$ and pushes the
crossover outward without changing outputs. It combines with everything here.

**Shortest-remaining-processing-time scheduling.** Always serve the job with the least work
left. It gives the best possible mean wait, but you must know the remaining length — which is
exactly what you do not know. Approximations that use predicted length get some of the
benefit.

**Vertical scaling of the accelerator.** A faster chip raises $A$, which moves the crossover
out in proportion. It works, and it is expensive. Per unit of money, reducing variance usually
does better.

## 14. Evaluation

Report the service-time coefficient of variation as a first-class metric. It feeds every
capacity calculation in this chapter. Its absence is why most capacity plans are wrong, and
wrong in a predictable direction.

Measure sustainable utilisation against a stated wait budget, rather than reporting the
utilisation you happen to observe. The two differ by exactly the quantity this chapter is
about.

For streaming, report perceived wait in seconds at several concurrency levels, including one
above $A/R$. A measurement at a single concurrency, especially from a *staging* (test)
environment, tells you nothing about the cliff.

Track time-to-first-token separately from total latency. Break TTFT down by prompt length, so
that prefill growth shows up before it eats your capacity.

Check the length-split threshold by measuring $c_v$ in each pool after the split. If the short
pool's $c_v$ has not fallen a lot, the threshold is in the wrong place.

## 15. Advanced Concepts

The $M/G/1$ model assumes one server and Poisson arrivals. Real deployments are
$M/G/m$ — many servers — with continuous batching. There the batching itself ties service
times together: a long request slows every request sharing its batch. That coupling makes the
effective $c_v$ seen by any one request *higher* than the raw distribution suggests. So the
numbers in {{sec:9-practical-example}} understate the problem.

Arrivals are not Poisson either. Interactive traffic is bursty. Worse, the bursts are linked to
content. A document-summarisation feature produces bursts of long generations, not long
generations sprinkled evenly through normal traffic. Bursts like this break the independence
that {{eq:tail-concentration-beats-fair-balancing}} assumes. But splitting the traffic helps
*more*, not less, when that assumption fails, because the dedicated pool soaks up the whole
burst.

There is a further subtlety about the reading rate. Treating $R$ as a
constant five tokens per second is a useful simplification. But people do not read at a fixed
rate. They skim the structure, slow down on dense passages, and stop entirely once they have
found what they wanted. A reader who abandons an answer halfway has an effective $R$ of
infinity for the second half. So the crossover is softer than the model suggests, and it
differs from surface to surface. Chat answers get read. Generated code gets scanned for one
specific line. A summary is often taken in with a single glance at the first sentence. If you
estimate $R$ for each surface, instead of assuming one prose-reading speed everywhere, you get a
crossover you can plan against, not just a rough hint.

There is also an unexplored interaction with {{ch:sd-routing-caching}}. A cache absorbs
repeated queries, and those tend to be short and common. So caching *raises* the
$c_v$ of the traffic that reaches the model. A cache that improves mean latency can therefore
make tail latency worse. You need to redo the capacity plan after every big change in hit
rate.

## 16. Connection to Previous Chapters

{{eq:three-properties-break-the-stack}} listed load balancing as the best survivor, at
36%. {{eq:tail-concentration-beats-fair-balancing}} explains what the missing 64% is made of,
and what to do about it.

{{eq:semantic-failure-has-no-instrument}} predicted a kind of dashboard that is accurate and
irrelevant. This chapter adds two more examples: mean latency, and streaming's percentage
saved.

{{eq:cache-threshold-is-an-error-cost-decision}} from {{ch:sd-routing-caching}} interacts
directly with this chapter, because cache hits change the length distribution reaching the
queue.

{{eq:model-belongs-interleaved}} matters here too. Deterministic stages (ordinary code, not
the model) have tight, predictable service times. So a pipeline that interleaves them with
model calls has a lower $c_v$ overall than one that uses the model everywhere. That adds a
queueing argument to the architectural one.

## 17. Exercises

1. Compute the machine count for a workload with $\mathbb{E}[S] = 3$s, $c_v = 1.5$,
   $\lambda = 12$/s under a 2-second wait budget. Repeat with $c_v = 0.6$.

2. Extend the first listing to $M/G/m$ with $m = 8$ using the Allen–Cunneen
   approximation (a standard formula for queues with many servers). Does the variance penalty
   grow or shrink with more servers?

3. Derive the length threshold $\theta_L$ that gives the lowest traffic-weighted mean wait
   for a two-pool split. Use a bimodal length distribution of your choice.

4. Compute $A/R$ for a deployment you have access to. How close does peak concurrency get?

5. Show that under {{eq:streaming-capacity-is-set-by-ttft}}, doubling prompt length costs
   more capacity than doubling answer length. At what concurrency does that stop being true?

## 18. Interview Questions

1. Two services have identical mean latency and identical traffic. One needs 66% more
   machines. Why?

2. Your generation queue is slow. Argue for reducing variance rather than adding capacity.

3. Why is fair load balancing the wrong policy for this workload, and what is the right one?

4. A team reports that streaming cut perceived latency by 97%. What do you ask next?

5. With streaming turned on, does answer length affect how many users you can serve at once?
   Under what condition does your answer change?

## 19. Research Questions

1. How accurately can output length be predicted from the prompt alone? What
   $c_v$ reduction does a predictor of a given accuracy really deliver?

2. What is the correct queueing model for continuous batching? How far do
   $M/G/1$ estimates drift from it in practice?

3. Does the crossover $A/R$ hold in real data when readers skim rather than read? How should
   $R$ be estimated for each surface?

4. Can length segregation be made adaptive — moving the threshold as the observed
   $c_v$ changes — without swinging back and forth?

## 20. Chapter Summary

Generation service time is proportional to output length. You do not know that length when
you accept the request, and it varies by an order of magnitude. That puts generation queues in
a range of variability that web systems are not built for.

Waiting time grows with the **square** of the coefficient of variation
({{eq:variance-not-mean-drives-wait}}). Six workloads with identical mean service time wait
from **2.34s** to **8.50s** at the same utilisation. Under a 3-second budget they can run at
utilisations from **74.9%** down to **45.1%**. They need up to **1.66×** the machines for the
same traffic.

Fair balancing is the wrong policy, because it gives every worker a copy of the tail.
Separating long jobs at admission attacks the squared term directly
({{eq:tail-concentration-beats-fair-balancing}}).

Streaming hides generation time only while tokens arrive faster than the user reads them. The
crossover is server throughput divided by reading rate — **180 concurrent requests** here
({{eq:streaming-helps-until-the-reader-catches-up}}). Below it, capacity is set by
time-to-first-token alone, and answer length is free: **173** concurrent requests for answers
from 80 to 1400 tokens, against 33 down to 2 without streaming
({{eq:streaming-capacity-is-set-by-ttft}}).

And the warning: streaming's saved percentage rose to **97%** while the user's real wait grew
**11×**. Carry this forward: **plan capacity on variance, and measure perceived wait in
seconds.**

## 21. Further Reading

- {{cite:kwon2023pagedattention}} — paged KV cache and continuous batching. This is where the
  classic queueing wait turns into per-token contention.
- {{cite:pope2022inference}} — prefill versus decode, and why time-to-first-token is a problem
  of input length.
- {{cite:leviathan2023speculative}} — speculative decoding. It raises $G$ and moves the
  crossover outward without changing outputs.
