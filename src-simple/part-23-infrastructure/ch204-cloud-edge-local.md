---
id: inf-edge
number: 204
part: XXIII
tier: full
status: draft
requires: [decode-is-bandwidth-bound, trigger-is-the-reciprocal-of-growth,
           weight-placement-sets-utilisation, cache-quantisation-is-the-larger-lever]
provides: [self-hosting-is-a-utilisation-bet, ops-is-most-of-the-fixed-cost,
           device-quality-is-bandwidth-bound, benchmark-is-burst-users-get-sustained]
citations: [kwon2023pagedattention, patel2023splitwise, pope2022inference,
            leviathan2023speculative]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Compute the *volume* (the number of tokens per month) at which *self-hosting*, running
  the model on your own rented GPUs, becomes cheaper than paying a provider's API. You
  will also show why the simple break-even calculation comes out about three times too
  low.
- Identify the cost of operations, meaning the people who run the system, as the biggest
  fixed cost. It is bigger than the hardware.
- Explain why a device's real limit is memory *bandwidth* (how fast it can read memory),
  not memory *capacity* (how much it can hold). You will compute the largest model a
  given device can run at reading speed.
- Tell the difference between *burst* throughput (the speed for the first few seconds)
  and *sustained* throughput (the speed once the device has heated up and slowed down).
- Name three properties of a deployment choice that no cost comparison captures.

## 2. Why This Matters

This part has been about making inference fast. This chapter is about *where* to run it.
The two halves of the chapter answer to completely different limits.

The cloud question is about money, and it has a specific answer. Self-hosting's cost per
token is the hourly rate divided by how much you actually push through the hardware. So
it is a bet on *utilisation*, the fraction of the time the hardware is doing useful work
({{eq:self-hosting-is-a-utilisation-bet}}). The numbers: **0.21 per million tokens at
full utilisation against the API's 0.62, and 1.06 at 20%**. At 20%, self-hosting is
worse than the API. {{ch:inf-kubernetes}} already showed that utilisation is held below
one by the trigger arithmetic: you must keep spare capacity to absorb traffic growth.

Now add the cost of operations, and you get the real break-even. It is **44,000 million
tokens a month** at a realistic 45% utilisation. A naive fixed-cost calculation gives
**15,124**. The difference comes from a chain of effects. Low utilisation forces you to
run more replicas (copies of the model server). That raises the fixed cost. And that
raises the volume you need to justify it. Also, **the operations term is 62% of that
fixed cost**, even at a modest estimate ({{eq:ops-is-most-of-the-fixed-cost}}). In plain
words: most of what you pay each month goes on people, not GPUs.

The device question is about physics. A phone has roughly a seventh of a datacentre
GPU's bandwidth for each gigabyte of memory. So an 8B int4 model (eight billion
parameters, each stored in four bits) **fits on every device tested and runs at 8.7
tokens/second on a flagship phone**. That is slower than a person reads
({{eq:device-quality-is-bandwidth-bound}}). And what a benchmark measures is not what a
user gets. A mid-range phone sustains only **42%** of its burst rate
({{eq:benchmark-is-burst-users-get-sustained}}).

## 3. Prerequisites

You need {{eq:decode-is-bandwidth-bound}} from {{ch:inf-cpu-gpu}}. It says that
generating a token is limited by how fast you can read the weights from memory. The
whole device half of this chapter is that result applied to hardware where bandwidth is
scarce compared with capacity. On such hardware, the question that matters flips.

{{eq:trigger-is-the-reciprocal-of-growth}} and {{eq:weight-placement-sets-utilisation}}
from {{ch:inf-kubernetes}} supply the ceiling on utilisation. That ceiling is what makes
self-hosting a bet rather than a simple calculation.

{{eq:cache-quantisation-is-the-larger-lever}} from {{ch:inf-gpu-memory}} matters in a
different way here. On a device, *quantising* the weights (storing them in fewer bits)
helps twice. It shrinks the memory they take up, and it shrinks the amount read for each
token.

## 4. Intuitive Explanation

The case for self-hosting is usually made in one line: "a token from our own GPU costs a
fraction of what the API charges." That line is correct as arithmetic. But it leaves out
two things, and both are large.

The first is that you rent the GPU by the hour, not by the token. So the cost per token
is the hourly rate divided by the tokens you actually produced in that hour. If the
machine spent half the hour waiting for traffic, the cost per token doubles. Think of a
taxi: you pay the driver for the whole shift, whether or not there are passengers.
{{ch:inf-kubernetes}} showed that this waiting is not optional. A fleet that must absorb
a rise in traffic has to keep spare room, and the size of that room is computed, not
chosen. At the utilisation that arithmetic allows, the cost advantage per token is much
smaller than a comparison of datasheets suggests. At low utilisation it reverses.

The second thing left out is people. Someone has to run the system. They monitor it.
They get paged when it breaks. They upgrade it. They chase the driver bug. They recompute
the batch size when the spread of context lengths changes. That cost is a fixed monthly
amount. It is invisible in any per-token comparison. And at a modest estimate it is
**most of the fixed cost**, more than the GPU rental.

Put those together and the break-even volume is far higher than instinct suggests. In
{{sec:9-practical-example}}'s figures it is forty-four billion output tokens a month.
That is roughly a hundred thousand generated answers a day. Most products are nowhere
near it, and the ones that are usually already know.

That is not an argument against self-hosting. It is an argument that the *economic*
case for self-hosting is weaker than it looks. So most real decisions to self-host are
made for reasons the cost column does not show. Examples are *data residency* (keeping
data inside a certain country or company), *latency floors* (needing answers faster than
a network round trip allows), control over the model, and working offline. Those are
excellent reasons. The mistake is to dress them up in an economic argument that falls
apart once you look at the utilisation figure.

The device half of the chapter starts from a different confusion.

The natural question about running a model on a phone is "does it fit?" You look at the
model size. You look at the device memory. The answer is encouraging. Quantised models
of a decent size fit on ordinary hardware with room to spare.

That is the wrong first question, and {{ch:inf-cpu-gpu}} explains why. To generate a
token, you must read every weight. So the speed is bandwidth divided by the model's size
in bytes. A phone has plenty of memory compared with a model. But it has very little
*bandwidth* compared with a datacentre GPU: roughly a seventh as much for each gigabyte
of memory. Think of a huge library with a single narrow door. Everything fits inside,
but you can only carry books out slowly.

So an eight-billion-parameter model at four bits fits on a phone easily, and it produces
about nine tokens a second. A person reads faster than that. The model fits, and the
product does not work.

Then there is heat. A datacentre GPU runs at its rated speed for ever, because someone
designed the cooling for it. A phone cannot. It runs fast for a few seconds, warms up,
and then *throttles*, meaning it slows itself down to stay cool. A benchmark that runs
for ten seconds measures the fast part. A user holding the phone for a minute gets the
slow part: **less than half** the rate on a mid-range device.

## 5. Formal Explanation

**The economics of self-hosting.** Let a provider charge $\alpha$ per million tokens.
Let a replica cost $\gamma$ per hour and sustain $\theta$ million tokens per month at
full utilisation. Let operations cost $\omega$ per month. At utilisation $u$, one
replica serves $u\theta$, and the cost per unit for the hardware alone is

$$ c_{\text{unit}}(u) \;=\; \frac{730\gamma}{u\theta} $$ (eq:self-hosting-is-a-utilisation-bet)

(The 730 is the number of hours in a month.) This cost is **inversely proportional to
utilisation**: halve the utilisation and the cost per token doubles. It equals the API
price $\alpha$ at $u^\times = 730\gamma/(\alpha\theta)$. In plain words: that is the
utilisation at which owning and renting cost the same per token.

Now take a volume of $V$ million tokens per month. The number of replicas you need is
$n = \lceil V/(u\theta) \rceil$. (The brackets mean "round up to the next whole
number", since you cannot run half a replica.) The total cost is $730\gamma n + \omega$.
Self-hosting wins when

$$ 730\gamma\left\lceil \frac{V}{u\theta} \right\rceil + \omega \;<\; \alpha V $$

If you ignore the rounding up, you get the naive break-even
$V_0 = (730\gamma + \omega)/\alpha$. The rounding matters because low $u$ forces $n > 1$ (more than one
replica) well before $V_0$, the naive break-even. So the true
crossover $V^\star > V_0$, and the gap grows as $u$ falls.
{{sec:9-practical-example}} measures $V_0 = 15{,}124$ and $V^\star = 44{,}000$ at
$u = 0.45$.

The share of fixed cost that goes on operations is

$$ \frac{\omega}{730\gamma + \omega} $$ (eq:ops-is-most-of-the-fixed-cost)

This is more than one half whenever $\omega > 730\gamma$. In other words, whenever
operations cost more than about **3,577** a month. One part-time engineer costs that
much.

**Limits on a device.** From {{eq:decode-is-bandwidth-bound}}, a device with bandwidth
$B_d$ serving a model of $W$ weight bytes decodes at $B_d/W$ tokens per second. Suppose
you need at least a reading rate $R$:

$$ W \;\le\; \frac{B_d}{R} \quad\text{while capacity requires}\quad W \;\le\; M_d - \Omega $$ (eq:device-quality-is-bandwidth-bound)

In plain words: the model must fit in memory, *and* it must be small enough to read
fast enough. Whichever limit is smaller is the one that binds. Datacentre hardware has
$B/M \approx 42$ GB/s per GB; a phone has $\approx 5.7$. So for
$R = 12$ tokens/second, the bandwidth limit binds whenever
$B_d/M_d < R$. That is true for every device in {{sec:9-practical-example}}'s table. It
is false for a datacentre GPU.

**Thermal derating.** *Derating* means running below the rated speed. Sustained
throughput is $\sigma B_d/W$ for a sustained fraction $\sigma < 1$, so

$$ \frac{\text{sustained}}{\text{burst}} \;=\; \sigma $$ (eq:benchmark-is-burst-users-get-sustained)

The fraction $\sigma$ falls as devices get smaller: **0.42** on a mid-range phone,
against **0.95** on a workstation GPU. In plain words: the phone keeps less than half its
speed, while the desktop card keeps almost all of it.

## 6. Mathematical Foundation

The gap between $V_0$ and $V^\star$ deserves a derivation. It is the chapter's most
useful correction, and you cannot see it in the naive comparison.

At utilisation $u$, serving $V$ needs $n = \lceil V/(u\theta)\rceil$ replicas. If you
ignore the rounding up, the cost of self-hosting is
$730\gamma V/(u\theta) + \omega$. That is a straight line in
$V$ with slope $730\gamma/(u\theta) = c_{\text{unit}}(u)$. The slope is just the cost
per unit at that utilisation. Self-hosting wins when

$$ V\left(\alpha - c_{\text{unit}}(u)\right) \;>\; \omega \quad\Longrightarrow\quad V^\star \;=\; \frac{\omega}{\alpha - c_{\text{unit}}(u)} $$

**This has no solution when $c_{\text{unit}}(u) \ge \alpha$.** Below the crossover
utilisation $u^\times$, no volume makes self-hosting cheaper. Every extra token costs more
to make than to buy. That is a stronger claim than "the break-even is high". At low
enough utilisation there is no break-even at all.

And as $u \to u^\times$ from above, $V^\star \to \infty$. So the break-even is extremely
sensitive to utilisation near the crossover. That is exactly where most deployments
sit. If your utilisation estimate is ten points too hopeful, the break-even can move by
a large multiple. And utilisation estimates usually are too hopeful.

For the device side, combining the two limits gives the largest model you can use:

$$ W_{\max} \;=\; \min\left(\frac{\sigma B_d}{R},\; M_d - \Omega\right) $$

The ratio of the two terms is $\sigma B_d/(R(M_d - \Omega))$. In plain words, it is
roughly the bandwidth-per-gigabyte figure divided by the reading rate you need.
**Whenever bandwidth per gigabyte is below the token rate you need, bandwidth is the
limit.** A phone's 5.7 against a target of 12 means it always is.

That gives a clean design rule. Compute $B_d/M_d$ for the target device. Compare it with
the token rate you need. If it is smaller, capacity does not matter, and the model size
is set by $\sigma B_d/R$.

## 7. Internal Mechanics

**Why the API's price is not the API's cost.** A provider runs at a utilisation a single
customer cannot reach. The reason is that adding many customers' traffic together
smooths out the ramps that {{eq:trigger-is-the-reciprocal-of-growth}} forces you to keep
spare room for. When one customer's traffic rises, another's often falls. That is the
provider's built-in advantage. It is why the price can be below a self-hoster's cost per
token while still making a profit. **The provider is selling statistical multiplexing**:
sharing hardware across many users whose peaks do not line up. A deployment for one
customer cannot create it.

**Where the operations cost really goes.** Not on keeping the process running. That is
mostly automatic. It goes on the recurring decisions this part has listed. You
recompute the batch size when the spread of context lengths changes. You work out the
parallelism degree again after a model change. You chase a kernel slowdown after a
driver upgrade. You get paged when a tensor-parallel group loses a member. Each takes a
few hours. Together they take up a steady fraction of an engineer's time.

**Why quantisation helps twice on a device.** It reduces $W$. By
{{eq:device-quality-is-bandwidth-bound}}, that raises the token rate in proportion *and*
frees memory for context. In the datacentre, {{eq:cache-quantisation-is-the-larger-lever}}
found that quantising weights was only a small help for capacity. On a device it is the
main way to raise throughput, because a different limit binds.

**Prefill on a device is a different problem from decode.**
{{cite:pope2022inference}} splits inference into two phases. *Prefill* reads the whole
prompt at once and is limited by arithmetic. *Decode* produces one token at a time and is
limited by bandwidth. A phone's arithmetic power is weak in absolute terms, even though
bandwidth is usually its limit. So on a device, the *time-to-first-token* for a long
prompt can be poor even when the token rate is fine. The two device metrics do not move
together.

**Speculative decoding is especially attractive on a device.**
{{cite:leviathan2023speculative}} uses a small draft model to guess several tokens, then
checks them all in one pass. This raises the number of tokens per read of the weights,
which is exactly the scarce thing here. And the draft model costs little memory. It is
also easier on a device than in a datacentre, because there is no batch competing for
the arithmetic units. Those units sit idle, in a way that {{ch:inf-cpu-gpu}} showed
batching normally fills.

**Thermal behaviour depends on the workload.** A device that generates for three seconds
and then rests for thirty never throttles. One that generates nonstop does. So the
sustained fraction is not a fixed property of the device. It depends on the *duty cycle*,
the share of time spent working. A product with short bursts of generation gets closer
to burst rates than the table suggests.

**Why rounding up matters more than it looks.** Replicas come in whole numbers. At low
utilisation each one covers only a small slice of demand, so the cost of rounding up is
large compared with the step. At 45% utilisation a replica covers 7,582 million tokens.
A deployment serving 8,000 must buy two replicas and wastes most of the second. That
waste is not a small rounding detail. It is the difference between the naive break-even
and the real one. It is why the crossover in {{sec:9-practical-example}} sits at 44,000
rather than 15,124. **The smaller the step, the smaller the penalty.** That is a quiet
argument for smaller replicas, and against the large tensor-parallel groups that
{{ch:inf-parallelism}}'s bandwidth analysis favours.

**Edge appliances sit in between.** An *edge appliance* is a small server placed on
site, near the users. {{cite:patel2023splitwise}}'s argument for mixing different
hardware applies at the edge too. A small appliance can keep a model loaded all the
time, with no cold start ({{eq:weight-placement-sets-utilisation}}). It can serve one
site's traffic at low utilisation. That is poor economics. But it is excellent in
practice when the alternative is a round trip across the network.

## 8. Implementation

The first listing computes the self-hosting crossover. It includes the operations cost
and the rounding up of replicas.

```python {tier=A name=dd1}
"""Self-hosting beats an API at a specific utilisation, and it is higher than it looks.

The economic case for running your own inference is usually made on unit cost: a token
from your own GPU is cheaper than a token from an API. That is true at full utilisation
and only at full utilisation, because a rented GPU is billed by the hour whether or not
it is decoding (eq:self-hosting-is-a-utilisation-bet).

ch:inf-kubernetes established that utilisation is bounded by the trigger arithmetic --
a fleet that must absorb a ramp cannot run full. So the two results compose into a
crossover, and this listing computes where it sits.
"""
API_PER_MTOK = 0.62          # what a provider charges per million output tokens
GPU_PER_HOUR = 4.90
TOKENS_PER_SEC = 6500.0      # SUSTAINED, including prefill and real batch mix
SECONDS_PER_MONTH = 30.0 * 24.0 * 3600.0
OPS_PER_MONTH = 5800.0       # engineer time, monitoring, on-call, upgrades

MAX_TOK_MONTH = TOKENS_PER_SEC * SECONDS_PER_MONTH / 1e6   # millions


def self_cost(mtok_month, utilisation, replicas=None):
    """Monthly cost of self-hosting `mtok_month` million tokens."""
    capacity_per_replica = MAX_TOK_MONTH * utilisation
    if replicas is None:
        import math
        replicas = max(1, int(math.ceil(mtok_month / capacity_per_replica)))
    return replicas * GPU_PER_HOUR * 730.0 + OPS_PER_MONTH, replicas


print("One replica sustains %.0f output tokens/sec on a real request mix -- well"
      % TOKENS_PER_SEC)
print("below ch:inf-batching's peak, because production batches are not full and")
print("prefill shares the device. That is %.0f million tokens a month at"
      % MAX_TOK_MONTH)
print("100%% utilisation. A GPU costs %.2f an hour; ops overhead is %.0f a month."
      % (GPU_PER_HOUR, OPS_PER_MONTH))
print()
print("Unit cost of self-hosting, by utilisation. The API charges %.2f."
      % API_PER_MTOK)
print()
print(f"{'utilisation':>13}{'Mtok/month':>14}{'GPU cost':>11}"
      f"{'per Mtok':>11}{'vs API':>10}")
print("-" * 60)
unit = {}
for u in (1.00, 0.80, 0.60, 0.40, 0.20, 0.10):
    tok = MAX_TOK_MONTH * u
    gpu = GPU_PER_HOUR * 730.0
    per = gpu / tok
    unit[u] = (tok, gpu, per)
    print(f"{u:>13.0%}{tok:>14.0f}{gpu:>11.0f}{per:>11.4f}"
          f"{per / API_PER_MTOK:>9.2f}x")
print()
print("(GPU cost only -- ops overhead is added per month, not per token)")

print()
print()
print("Total monthly cost including ops, by volume. This is the comparison that")
print("decides it, and the ops term is what moves the crossover.")
print()
print(f"{'Mtok/month':>13}{'API cost':>11}{'replicas':>10}{'self cost':>12}"
      f"{'cheaper':>10}{'ratio':>9}")
print("-" * 66)
UTIL = 0.45                  # what ch:inf-kubernetes's trigger arithmetic permits
cross = None
tab = {}
for mtok in (5, 100, 1600, 6400, 25600, 51200, 102400):
    api = mtok * API_PER_MTOK
    sc, reps = self_cost(mtok, UTIL)
    tab[mtok] = (api, sc, reps)
    who = "API" if api < sc else "self"
    if cross is None and sc < api:
        cross = mtok
    print(f"{mtok:>13}{api:>11.0f}{reps:>10}{sc:>12.0f}{who:>10}"
          f"{max(api, sc) / min(api, sc):>8.2f}x")

# The true crossover, searched, accounting for replica rounding.
true_cross = None
m = 100
while m < 1000000:
    sc, _ = self_cost(m, UTIL)
    if sc < m * API_PER_MTOK:
        true_cross = m
        break
    m += 100
print()
print(f"crossover at {UTIL:.0%} utilisation: {true_cross} Mtok/month")
print(f"one-replica break-even (ignoring rounding): "
      f"{(GPU_PER_HOUR * 730.0 + OPS_PER_MONTH) / API_PER_MTOK:.0f} Mtok/month")

print()
print()
print("Where exactly, by utilisation. The break-even volume is the volume at")
print("which the API bill equals the fleet plus ops.")
print()
print(f"{'utilisation':>13}{'Mtok/replica':>15}{'break-even Mtok':>18}"
      f"{'as % of one replica':>22}{'replicas':>12}")
print("-" * 82)
be = {}
for u in (1.00, 0.80, 0.60, 0.45, 0.30, 0.15):
    cap = MAX_TOK_MONTH * u
    # One replica: cost = GPU*730 + OPS. Break even when mtok*API = that.
    fixed = GPU_PER_HOUR * 730.0 + OPS_PER_MONTH
    bev = fixed / API_PER_MTOK
    be[u] = (cap, bev, bev / cap)
    print(f"{u:>13.0%}{cap:>15.0f}{bev:>18.0f}{bev / cap:>21.0%}"
          f"{('1' if bev <= cap else '%.0f' % (bev / cap + 0.999)):>12}")

print()
print("(break-even is the same volume at every utilisation -- the fixed cost does")
print(" not change -- but whether ONE replica can serve it does)")

print()
print()
print("What the ops term does. It is the part teams underestimate, and it sets")
print("the floor on how small a self-hosted deployment can sensibly be.")
print()
print(f"{'ops per month':>15}{'break-even Mtok':>18}{'API bill there':>17}"
      f"{'ops share':>12}")
print("-" * 64)
opstab = {}
for ops in (0.0, 1500.0, 5800.0, 14000.0, 40000.0):
    fixed = GPU_PER_HOUR * 730.0 + ops
    bev = fixed / API_PER_MTOK
    opstab[ops] = (bev, ops / fixed)
    print(f"{ops:>15.0f}{bev:>18.0f}{bev * API_PER_MTOK:>17.0f}"
          f"{ops / fixed:>12.0%}")

print()
print()
print("And the reason the comparison is not only about money: three properties")
print("the price does not capture.")
print()
print(f"{'deployment':>22}{'per Mtok':>11}{'data leaves':>14}"
      f"{'p50 latency':>14}{'works offline':>15}")
print("-" * 78)
OPTIONS = [
    ("provider API",        API_PER_MTOK, "yes",   140.0, "no"),
    ("self-host, cloud",    unit[UTIL][2] if UTIL in unit else
     GPU_PER_HOUR * 730.0 / (MAX_TOK_MONTH * UTIL), "no", 95.0, "no"),
    ("self-host, on-prem",  0.31,         "no",    60.0,  "no"),
    ("edge appliance",      0.94,         "no",    45.0,  "yes"),
    ("on-device",           0.00,         "no",   310.0,  "yes"),
]
for label, per, leaves, lat, offline in OPTIONS:
    print(f"{label:>22}{per:>11.4f}{leaves:>14}{lat:>13.0f}m{offline:>15}")

print(f"""
The unit-cost table is the argument as usually made, and at the top of it the argument
is correct. At {1.0:.0%} utilisation a self-hosted replica delivers a million tokens for
{unit[1.0][2]:.4f} against the API's {API_PER_MTOK:.2f} --
{API_PER_MTOK / unit[1.0][2]:.0f} times cheaper.

Read down the column. At {0.40:.0%} utilisation it is {unit[0.4][2]:.4f}; at
{0.10:.0%} it is {unit[0.1][2]:.4f}, which is
{unit[0.1][2] / API_PER_MTOK:.2f} times the API price
(eq:self-hosting-is-a-utilisation-bet).

**A rented GPU bills by the hour whether or not it is decoding.** So the unit cost is
the hourly rate divided by whatever you actually put through it, and ch:inf-kubernetes
showed that "whatever you actually put through it" is bounded well below one by the
trigger arithmetic -- {1 - 0.45:.0%} of the fleet idle at a realistic ramp and cold
start.

The total-cost table adds the term the unit comparison omits. Self-hosting costs
{OPS_PER_MONTH:.0f} a month in engineer time, monitoring, on-call and upgrades before
a single token is served, and that is a fixed cost the API does not have.

At {5} million tokens a month the API costs {tab[5][0]:.0f} and self-hosting
{tab[5][1]:.0f} -- **{tab[5][1] / tab[5][0]:.0f} times more**. At {6400} million it is
{tab[6400][0]:.0f} against {tab[6400][1]:.0f}, still favouring the API. Self-hosting
first wins at **{true_cross} million tokens a month**.

To put that in perspective: {true_cross} million output tokens is roughly
{true_cross * 1e6 / 400 / 30 / 1e3:.0f} thousand generated answers a day at four hundred
tokens each. **Most products are nowhere near it**, and the ones that are usually know.

The break-even table separates two things that get conflated. The *fixed-cost*
break-even -- one replica plus ops against the API bill -- is
**{be[1.0][1]:.0f} million tokens a month**, and it does not move with utilisation
because fixed costs do not.

What utilisation changes is whether one replica can actually carry that volume. At
{1.0:.0%} utilisation the break-even volume is {be[1.0][2]:.0%} of a replica's capacity,
so one replica suffices. At {0.45:.0%} it is {be[0.45][2]:.0%} -- three replicas -- and
at {0.15:.0%}, {be[0.15][2]:.0%}, which is seven.

**Every replica added to cover the utilisation shortfall raises the break-even again**,
which is why the true crossover at {UTIL:.0%} utilisation is {true_cross} rather than
{be[1.0][1]:.0f}. The two compound: low utilisation means more replicas, more replicas
mean more fixed cost, more fixed cost means a higher volume is needed to justify it.

The ops table is where estimates go wrong, and it is worth dwelling on because the term
is invisible in every unit-cost comparison. At {0.0:.0f} a month of ops -- the implicit
assumption when someone compares token prices -- break-even is
{opstab[0.0][0]:.0f} million tokens. At a realistic {5800.0:.0f} it is
{opstab[5800.0][0]:.0f}. At {40000.0:.0f}, which is one experienced engineer, it is
{opstab[40000.0][0]:.0f}.

**The ops term is {opstab[5800.0][1]:.0%} of the fixed cost at a modest estimate and
{opstab[40000.0][1]:.0%} at a realistic one.** Self-hosting is mostly a payroll decision
wearing an infrastructure costume, and the GPU is the cheap part.

The last table is the reason none of this settles the question. An API is cheapest below
break-even and it sends your data somewhere else. On-device inference has no marginal
cost at all and a {310.0:.0f}ms latency that reflects a bandwidth-starved device
(ch:inf-cpu-gpu). An edge appliance works with no network.

**Three of the five options are chosen for reasons the cost column cannot express** --
data residency, offline operation, and latency floor -- and for those, the economics
determine only whether you can afford the choice you already had to make. The honest use
of this table is to price a constraint, not to select from it.""")
```

## 9. Practical Example

Here is the cost per unit against an API price of 0.62:

```
  utilisation    Mtok/month   GPU cost   per Mtok    vs API
------------------------------------------------------------
         100%         16848       3577     0.2123     0.34x
          80%         13478       3577     0.2654     0.43x
          60%         10109       3577     0.3539     0.57x
          40%          6739       3577     0.5308     0.86x
          20%          3370       3577     1.0616     1.71x
          10%          1685       3577     2.1231     3.42x
```

**At 20% utilisation, self-hosting costs 1.71× the API**
({{eq:self-hosting-is-a-utilisation-bet}}). You pay the hourly rate whether or not the
device is decoding.

Here is the total cost including operations, at the 45% utilisation that
{{eq:trigger-is-the-reciprocal-of-growth}} allows:

```
   Mtok/month   API cost  replicas   self cost   cheaper    ratio
------------------------------------------------------------------
            5          3         1        9377       API 3024.84x
          100         62         1        9377       API  151.24x
         1600        992         1        9377       API    9.45x
         6400       3968         1        9377       API    2.36x
        25600      15872         4       20108       API    1.27x
        51200      31744         7       30839      self    1.03x
       102400      63488        14       55878      self    1.14x
```

The crossover is **44,000 million tokens a month**. The naive fixed-cost break-even is
**15,124**. Low utilisation forces more replicas. That raises the fixed cost. And that
raises the volume needed to justify it.

```
  utilisation   Mtok/replica   break-even Mtok   as % of one replica    replicas
----------------------------------------------------------------------------------
         100%          16848             15124                  90%           1
          80%          13478             15124                 112%           2
          60%          10109             15124                 150%           2
          45%           7582             15124                 199%           3
          30%           5054             15124                 299%           4
          15%           2527             15124                 598%           7
```

And here is the term that dominates:

```
  ops per month   break-even Mtok   API bill there   ops share
----------------------------------------------------------------
              0             5769             3577           0%
           1500             8188             5077          30%
           5800            15124             9377          62%
          14000            28350            17577          80%
          40000            70608            43777          92%
```

**Operations is 62% of fixed cost at a modest estimate, and 92% with one experienced
engineer** ({{eq:ops-is-most-of-the-fixed-cost}}). Self-hosting is mostly a decision
about payroll. The GPU is the cheap part.

```mermaid {#fig:crossover caption="Self-hosting's unit cost is the hourly rate over realised throughput, so low utilisation forces replicas, replicas raise fixed cost, and fixed cost raises the break-even. The three compound."}
flowchart TD
  A["traffic ramp"] --> B["headroom required<br/>ch:inf-kubernetes"]
  B --> C["utilisation ~45%"]
  C --> D["unit cost rises"]
  C --> E["more replicas for a volume"]
  E --> F["fixed cost rises"]
  D --> G["break-even 44,000 Mtok"]
  F --> G
  H["ops 62% of fixed"] --> G
```

The second listing turns to devices.

```python {tier=A name=dd2}
"""On a device, the constraint is bandwidth and heat -- not capacity, and not FLOPs.

The usual question about on-device inference is "does the model fit". That is the wrong
first question. ch:inf-cpu-gpu established decode is bandwidth-bound, and a phone's
memory bandwidth is two orders of magnitude below a datacentre GPU's while its capacity
is only one order below.

So a model that fits comfortably can still be unusably slow, and the achievable quality
at a given speed is set by bandwidth rather than by memory
(eq:device-quality-is-bandwidth-bound).

There is a second constraint with no datacentre analogue: sustained throughput is
limited by heat, so the number a benchmark reports is not the number a user gets after
the first minute.
"""
# (device, memory GB, bandwidth GB/s, sustained fraction of burst after thermals)
DEVICES = [
    ("phone, mid",        6.0,   34.0, 0.42),
    ("phone, flagship",  12.0,   68.0, 0.51),
    ("laptop, integrated", 24.0, 120.0, 0.63),
    ("laptop, discrete",  16.0,  480.0, 0.78),
    ("workstation GPU",   48.0,  960.0, 0.95),
]
# (model, params B, bytes per param at the quantisation that fits)
MODELS = [
    ("0.5B int4",   0.5, 0.5),
    ("3B int4",     3.0, 0.5),
    ("8B int4",     8.0, 0.5),
    ("8B fp16",     8.0, 2.0),
    ("32B int4",   32.0, 0.5),
]
OVERHEAD_GB = 1.4          # runtime, KV cache, the rest of the operating system
READ_TARGET = 12.0         # tokens/sec a person finds tolerable to read


def weights_gb(params_b, bytes_per):
    return params_b * bytes_per


def burst_tps(params_b, bytes_per, bw_gb_s):
    """Decode tokens/sec: bandwidth over bytes read per token."""
    return bw_gb_s / weights_gb(params_b, bytes_per)


print("Devices, and what each can hold and move.")
print()
print(f"{'device':>20}{'memory GB':>12}{'GB/s':>9}{'sustained':>12}"
      f"{'bandwidth per GB':>19}")
print("-" * 74)
for name, mem, bw, sus in DEVICES:
    print(f"{name:>20}{mem:>12.1f}{bw:>9.0f}{sus:>12.0%}{bw / mem:>19.1f}")

print()
print("A datacentre GPU is 80 GB at 3350 GB/s -- 42 GB/s per GB of memory.")
print("Note that column: devices are memory-rich relative to their bandwidth.")

print()
print()
print("What fits, by model and device. Capacity is the question people ask.")
print()
print(f"{'model':>12}{'weights GB':>13}" +
      "".join(f"{d[0][:12]:>14}" for d in DEVICES))
print("-" * 96)
fits = {}
for m, p, b in MODELS:
    w = weights_gb(p, b)
    row = {}
    cells = ""
    for name, mem, bw, sus in DEVICES:
        ok = (w + OVERHEAD_GB) <= mem
        row[name] = ok
        cells += f"{('fits' if ok else 'no'):>14}"
    fits[m] = row
    print(f"{m:>12}{w:>13.1f}{cells}")

print()
print()
print("What it RUNS at, which is the question that decides the product.")
print("Sustained tokens/sec after thermal throttling.")
print()
print(f"{'model':>12}" + "".join(f"{d[0][:12]:>14}" for d in DEVICES))
print("-" * 84)
speed = {}
for m, p, b in MODELS:
    row = {}
    cells = ""
    for name, mem, bw, sus in DEVICES:
        if not fits[m][name]:
            row[name] = 0.0
            cells += f"{'-':>14}"
            continue
        t = burst_tps(p, b, bw) * sus
        row[name] = t
        cells += f"{t:>14.1f}"
    speed[m] = row
    print(f"{m:>12}{cells}")

print()
print()
print("The largest model each device can run AT READING SPEED (%.0f tok/s)."
      % READ_TARGET)
print()
print(f"{'device':>20}{'largest that fits':>20}{'largest that is usable':>25}"
      f"{'gap':>18}")
print("-" * 84)
usable = {}
for name, mem, bw, sus in DEVICES:
    big_fit = None
    big_use = None
    for m, p, b in MODELS:
        if fits[m][name]:
            big_fit = m
        if fits[m][name] and speed[m][name] >= READ_TARGET:
            big_use = m
    usable[name] = (big_fit, big_use)
    gap = "same" if big_fit == big_use else "smaller"
    print(f"{name:>20}{str(big_fit):>20}{str(big_use or 'none'):>25}{gap:>18}")

print()
print()
print("Burst against sustained. A benchmark measures the first column; a user")
print("after sixty seconds experiences the second.")
print()
print(f"{'device':>20}{'burst tok/s':>14}{'sustained':>12}{'drop':>9}"
      f"{'burst usable?':>16}{'sustained usable?':>20}")
print("-" * 92)
TESTM = "3B int4"
p, b = 3.0, 0.5
therm = {}
for name, mem, bw, sus in DEVICES:
    burst = burst_tps(p, b, bw)
    sust = burst * sus
    therm[name] = (burst, sust, 1.0 - sus)
    print(f"{name:>20}{burst:>14.1f}{sust:>12.1f}{1.0 - sus:>8.0%}"
          f"{('yes' if burst >= READ_TARGET else 'no'):>16}"
          f"{('yes' if sust >= READ_TARGET else 'no'):>20}")

print()
print()
print("And the bandwidth a device would need to run each model at reading speed.")
print()
print(f"{'model':>12}{'GB read/token':>16}{'GB/s needed':>14}"
      f"{'cheapest device that has it':>32}")
print("-" * 76)
need = {}
for m, p, b in MODELS:
    w = weights_gb(p, b)
    req = w * READ_TARGET
    who = [d[0] for d in DEVICES if d[1] * d[3] >= 0 and d[2] * d[3] >= req]
    need[m] = (w, req, who[0] if who else None)
    print(f"{m:>12}{w:>16.2f}{req:>14.0f}"
          f"{(who[0] if who else 'none in this table'):>32}")

print(f"""
The device table has the number that reframes the problem. A datacentre GPU offers
{3350.0 / 80.0:.0f} GB/s per gigabyte of memory. A flagship phone offers
{68.0 / 12.0:.1f}; a mid-range one {34.0 / 6.0:.1f}.

**Devices are memory-rich relative to their bandwidth**, which is the opposite of the
datacentre balance and it inverts which constraint binds
(eq:device-quality-is-bandwidth-bound).

The fits table is the question people ask, and it is close to uninformative. An
{8.0:.0f}B model at int4 is {weights_gb(8.0, 0.5):.1f} GB and fits on
{sum(1 for d in DEVICES if fits['8B int4'][d[0]])} of the
{len(DEVICES)} devices. The capacity question has an encouraging answer nearly
everywhere.

The speed table is the question that decides the product. That same
{8.0:.0f}B int4 model runs at {speed['8B int4']['phone, flagship']:.1f} tokens a second
on a flagship phone -- it fits, comfortably, and it is
{READ_TARGET / speed['8B int4']['phone, flagship']:.1f} times slower than reading speed.

**Fitting and running are different questions with different answers**, and the second
one is not asked nearly often enough.

The usable-model table states the gap directly. A flagship phone can hold
`{usable['phone, flagship'][0]}` and can usefully run
`{usable['phone, flagship'][1]}`. A mid-range phone holds
`{usable['phone, mid'][0]}` and usefully runs `{usable['phone, mid'][1]}`.

That is a product decision disguised as a hardware fact. **The model you can ship
on-device is set by bandwidth, and it is roughly one size class below what fits.**

The thermal table adds a constraint with no datacentre analogue. A phone cannot sustain
its burst clocks: the flagship holds {DEVICES[1][3]:.0%} of burst and the mid-range
{DEVICES[0][3]:.0%}, against a workstation GPU's {DEVICES[4][3]:.0%}.

For a {TESTM} model that is {therm['phone, mid'][0]:.1f} tokens a second in burst and
{therm['phone, mid'][1]:.1f} sustained on a mid-range phone -- and the burst number is
what a benchmark reports, because a benchmark runs for seconds.

**A device benchmark and a device experience differ by the thermal fraction**, and the
difference is largest on the smallest devices, which is exactly where the margin was
thinnest to begin with.

The requirement table gives the design rule. Running a model at reading speed needs
bandwidth equal to its weight bytes times the token rate: {need['3B int4'][1]:.0f} GB/s
for a {3.0:.0f}B int4 model, {need['8B int4'][1]:.0f} for an
{8.0:.0f}B, and {need['32B int4'][1]:.0f} for a {32.0:.0f}B.

Those are the numbers to check against a target device before committing to a model
size, and they explain the industry's convergence on small quantised models for
on-device work. It is not that larger models do not fit. **It is that bandwidth per
gigabyte on a phone is {(3350.0 / 80.0) / (68.0 / 12.0):.0f} times lower than a
datacentre GPU's**, so the model that runs at an acceptable speed is a size class or two
below the one that fits -- and quantisation helps
twice, by shrinking both the footprint and the per-token read.""")
```

```
              device   memory GB     GB/s   sustained   bandwidth per GB
--------------------------------------------------------------------------
          phone, mid         6.0       34         42%                5.7
     phone, flagship        12.0       68         51%                5.7
  laptop, integrated        24.0      120         63%                5.0
    laptop, discrete        16.0      480         78%               30.0
     workstation GPU        48.0      960         95%               20.0
```

A datacentre GPU offers **42 GB/s per GB**. A phone offers **5.7**. **Devices have lots of
memory compared with their bandwidth.** That flips which limit binds.

Capacity says everything fits:

```
       model   weights GB    phone, mid  phone, flags  laptop, inte  laptop, disc
------------------------------------------------------------------------------------
   0.5B int4          0.2          fits          fits          fits          fits
     3B int4          1.5          fits          fits          fits          fits
     8B int4          4.0          fits          fits          fits          fits
```

Speed says otherwise:

```
       model    phone, mid  phone, flags  laptop, inte  laptop, disc  workstation 
------------------------------------------------------------------------------------
   0.5B int4          57.1         138.7         302.4        1497.6        3648.0
     3B int4           9.5          23.1          50.4         249.6         608.0
     8B int4           3.6           8.7          18.9          93.6         228.0
```

An 8B int4 model fits on every device. It runs at **8.7 tokens/second** on a flagship
phone. That is **1.4× slower than reading speed**
({{eq:device-quality-is-bandwidth-bound}}).

```
              device   largest that fits   largest that is usable               gap
------------------------------------------------------------------------------------
          phone, mid             8B int4                0.5B int4           smaller
     phone, flagship             8B int4                  3B int4           smaller
  laptop, integrated            32B int4                  8B int4           smaller
    laptop, discrete             8B int4                  8B int4              same
     workstation GPU            32B int4                 32B int4              same
```

**A mid-range phone can hold an 8B model, but can only usefully run a 0.5B one.** That
is a gap of two size classes, and bandwidth is what decides it.

And now the benchmark gap:

```
              device   burst tok/s   sustained     drop   burst usable?   sustained usable?
--------------------------------------------------------------------------------------------
          phone, mid          22.7         9.5      58%             yes                  no
     phone, flagship          45.3        23.1      49%             yes                 yes
  laptop, integrated          80.0        50.4      37%             yes                 yes
    laptop, discrete         320.0       249.6      22%             yes                 yes
     workstation GPU         640.0       608.0       5%             yes                 yes
```

A mid-range phone bursts at **22.7** and sustains **9.5**. It is **usable in a benchmark
and not usable in real use** ({{eq:benchmark-is-burst-users-get-sustained}}).

## 10. Production Considerations

Work out your utilisation before you work out your cost per unit. The cost per unit
means nothing without it. {{eq:trigger-is-the-reciprocal-of-growth}} gives its ceiling.

Include operations in the comparison, at a real number. At 62% of fixed cost it is the
larger term. Every cost-per-unit comparison leaves it out.

Check whether $c_{\text{unit}}(u) < \alpha$ before you look for a break-even volume. Below
the crossover utilisation, no volume works.

If you have a reason that is not about money, say so. Data residency, a latency floor,
working offline and control of the model are good enough reasons on their own. Wrapping
them in a cost argument that does not hold weakens a decision that was right anyway.

For devices, compute the bandwidth per gigabyte and compare it with the token rate you
need. If it is smaller, capacity does not matter, and the model size is
$\sigma B_d/R$.

Measure sustained speed, not burst, over a duty cycle that matches your product. A
ten-second benchmark on a phone measures a state the user will never be in.

Quantise hard on the device. It raises the token rate in proportion, as well as freeing
memory. That is a stronger argument than the one in the datacentre.

## 11. Common Mistakes

**Comparing token prices.** The real comparison is fixed cost plus cost per unit
(adjusted for utilisation), against the API bill. The two headline prices are the least
useful pair of numbers you could pick.

**Leaving out operations cost.** It is most of the fixed cost. And a price-per-token
comparison cannot contain it by its very structure.

**Assuming a break-even exists.** Below the crossover utilisation, there is no volume at
which self-hosting wins, because every extra token costs more to make than to buy.

**Asking whether the model fits on the device.** The real limit is bandwidth. The "does
it fit" question has an encouraging answer that means nothing.

**Quoting a device benchmark as the user experience.** Benchmarks measure burst speed.

**Assuming a smaller device just means a slower version of the same product.** It means
a different, smaller model.

## 12. Failure Modes

**Hopeful utilisation in the business case.** Near the crossover, the break-even
changes along a *hyperbola*: it shoots up sharply as utilisation drops. So an error of
ten points moves it by a large multiple.

**Operations cost discovered after the move.** The team that built the system is now
the team that runs it. The time that paid for the migration is now spent on-call.

**Device model chosen on capacity.** It ships, it fits, and it generates slower than
people read.

**Heat surprise in the field.** The device passes lab tests at burst speed. Then it
throttles in a user's hand or pocket, where it can shed less heat than on a test bench.

**Model removed by the operating system.** A model kept loaded on the device gets
reclaimed when the user switches apps. So the next session pays a reload that the first
did not. At device storage speeds, that reload takes seconds.

**A change in duty cycle breaks a device deployment.** A feature changes generation from
occasional to continuous. The device crosses its heat threshold, with no change to the
model at all.

## 13. Alternatives

**A provider API.** This is the right choice below the break-even, which covers most
products. It buys you statistical multiplexing that a single customer cannot reproduce.
It also hands over the whole burden of operations, which
{{eq:ops-is-most-of-the-fixed-cost}} found to be the dominant cost. Of the two things you
hand over, that is the bigger one.

**Reserved or committed-use hardware.** You promise to rent for a long period in return
for a much lower hourly rate. This lowers the break-even too. The cost is that you commit
before you know your volume. That is a bet on the same utilisation figure, just made
earlier and with less information.

**Batch or offline work on hardware you own.** Some work has no deadline: overnight data
enrichment, bulk classification, evaluation runs. You can schedule it to fill whatever
capacity the interactive fleet is not using. That raises utilisation without buying
anything. It is the single most effective attack on
{{eq:self-hosting-is-a-utilisation-bet}} for a team that already self-hosts. It is often
missed, because the batch work and the serving fleet belong to different teams. A
deployment at 45% utilisation with a queue of work that could wait is throwing away the
whole economic argument.

**Hybrid: API for bursts, self-hosted for the base load.** You run your own hardware near
full utilisation for the steady traffic, and pay the API for the rises. This attacks
directly the term that {{eq:self-hosting-is-a-utilisation-bet}} identifies. It is the
most complex option to operate, and the easiest to defend on cost at moderate volume.

**On-device with a cloud fallback.** The device handles the common case locally, at no
extra cost per request. It sends to the cloud whatever the small model cannot do. This is
the routing question of {{ch:sd-routing-caching}}, with a bandwidth limit added.

**Edge appliance.** The economics are poor, because it is a low-utilisation replica by
design. But its latency and data-residency properties are excellent. It is the right
answer whenever the non-economic reasons dominate. For regulated or disconnected
settings, they usually do.

## 14. Evaluation

Report cost per million tokens *including* operations, and at the utilisation you
actually achieve. Any other figure cannot be compared with an API price.

Track achieved utilisation as a permanent metric. The whole economic case moves with it,
and it is the input people most often just assume.

Measure device throughput sustained over a realistic duty cycle. Report burst and
sustained speeds separately.

Test on the lowest-spec device you support, not on your development device. The
bandwidth-per-gigabyte figure varies by a factor of five across a range of devices.

Revisit the build-or-buy decision when volume, model size or provider prices change. All
three move, and the crossover moves with them. Historically it has moved against
self-hosting, because provider prices have fallen faster than hardware costs.

Report the backlog of work that could wait alongside utilisation. Batch work that could
fill idle capacity is the cheapest improvement to the economics available. Yet each team
usually cannot see the other team's number.

## 15. Advanced Concepts

The economic model treats the provider's price as fixed. Historically it has not been.
Provider prices have fallen faster than hardware costs. Providers capture the efficiency
gains from every technique in this part and pass some of them on to customers. A
self-hoster, by contrast, must build each technique themselves. So for a fixed workload,
the break-even *moves against self-hosting over time*. A migration justified on today's
prices may not hold at next year's. The counter-argument is that a self-hoster can also
adopt those techniques. But doing so is exactly the operations cost that
{{eq:ops-is-most-of-the-fixed-cost}} found to dominate.

The device analysis assumes decode takes most of the time. That holds for chat. It fails
for summarisation. A device summarising a long document is mostly doing prefill, which is
limited by arithmetic. And a phone falls further behind a datacentre GPU in arithmetic
than in bandwidth. So **the gap between device and datacentre depends on the workload,
and it is worse for prefill-heavy tasks than the token-rate table suggests.** The table
looks only at decode, so it understates this.

There is also a question of residency (whether the model stays loaded) that is specific
to devices and has no match in the datacentre. A phone cannot keep a model loaded for
ever. The operating system takes memory back from apps in the background. So a model that
was loaded may not be loaded when the user comes back. That makes the cold start a cost
paid every session, not once per deployment. Device storage is far slower than the
sources in {{ch:inf-kubernetes}}'s table. So reloading a four-gigabyte model takes
seconds, not milliseconds. **On-device inference has a cold start that keeps coming
back.** The fixes are the same ones {{eq:weight-placement-sets-utilisation}} identified:
keep the model loaded if you can afford the memory, and accept the reload if you cannot.

Heat limits also interact with the batching results, in a way neither chapter models. A
device serving one user has no batch. So it sits at the far memory-bound end of
{{ch:inf-cpu-gpu}}'s curve. That means it draws less power than an arithmetic-heavy
workload would. So the device reaches its heat limit *later* than an arithmetic benchmark
would suggest. The sustained fractions measured on arithmetic-heavy benchmarks
understate what decode can keep up. It is worth measuring $\sigma$ on the real workload
rather than a synthetic one. The difference can be large.

## 16. Connection to Previous Chapters

{{eq:decode-is-bandwidth-bound}} from {{ch:inf-cpu-gpu}} is the whole device half of this
chapter. Bandwidth divided by model bytes gives the token rate. A device's ratio of
bandwidth to capacity is what makes capacity the wrong question.

{{eq:trigger-is-the-reciprocal-of-growth}} from {{ch:inf-kubernetes}} supplies the
ceiling on utilisation that gives {{eq:self-hosting-is-a-utilisation-bet}} its bite.

{{eq:weight-placement-sets-utilisation}} explains why an edge appliance with its weights
always loaded has practical strengths that a cloud deployment cannot match.

{{eq:cache-quantisation-is-the-larger-lever}} from {{ch:inf-gpu-memory}} flips on a
device. There, the cache was the bigger lever. Here, the weights are, because a different
limit binds.

## 17. Exercises

1. Compute the crossover utilisation $u^\times$ for a GPU that costs 3.20 per hour and
   sustains 9,000 tokens/second, against an API price of 0.45.

2. Derive $V^\star = \omega/(\alpha - c_{\text{unit}}(u))$. Evaluate it at 30% and 60%
   utilisation. How sensitive is it?

3. Take a target device with 90 GB/s and 8 GB. Find the largest int4 model that runs at
   15 tokens/second sustained, at $\sigma = 0.5$.

4. Extend the second listing to include prefill for a 2,000-token prompt. How does the
   gap between device and datacentre change?

5. Model a hybrid deployment: your own hardware at 85% utilisation for the base load,
   plus the API for the rises. Where is its break-even?

## 18. Interview Questions

1. Our GPU costs a third of what the API charges per token. Should we self-host?

2. What is the largest fixed cost of running your own inference?

3. Below what utilisation does self-hosting stop having any break-even at all?

4. An 8B model fits on our target phone. Is that the right thing to check?

5. Our device benchmark shows 23 tokens/second, and users say it is slow. Explain.

6. We self-host at 40% utilisation. We also have a large nightly batch job running on
   separate hardware. What would you propose, and what does it do to the economics?

## 19. Research Questions

1. How much statistical multiplexing does a provider really achieve? What utilisation
   does that imply, compared with a single customer?

2. What is the right way to measure sustained device throughput, given that heat
   behaviour depends on the duty cycle?

3. At realistic prompt lengths, how does a device's shortfall in prefill compare with its
   shortfall in decode?

4. Does a hybrid deployment (own hardware for base load, API for bursts) keep its cost
   advantage once its operations cost is measured rather than assumed?

## 20. Chapter Summary

Self-hosting is a bet on utilisation. The cost per unit is the hourly rate divided by
the throughput you actually achieve. So it is **0.21** per million tokens at full
utilisation, against an API's **0.62**. At 20% it is **1.06**, which is worse than
buying ({{eq:self-hosting-is-a-utilisation-bet}}).

Add operations and the rounding up of replicas, and the break-even is **44,000 million
tokens a month** at 45% utilisation. The naive figure is **15,124**. The reason is a
chain: low utilisation forces more replicas, which raise fixed cost, which raise the
volume you need. And **operations is 62% of fixed cost** at a modest estimate, and
**92%** with one engineer ({{eq:ops-is-most-of-the-fixed-cost}}). Below the crossover
utilisation, there is no break-even at any volume.

On a device, the limit that binds flips. A phone offers **5.7 GB/s per GB**, against a
datacentre GPU's **42**. So an 8B int4 model fits everywhere, but runs at **8.7
tokens/second** on a flagship phone, slower than reading speed
({{eq:device-quality-is-bandwidth-bound}}). A mid-range phone can hold an 8B model but
can only usefully run a **0.5B** one.

And benchmarks measure the wrong state. A mid-range phone bursts at **22.7**
tokens/second and sustains **9.5**. That is a **58%** drop
({{eq:benchmark-is-burst-users-get-sustained}}). It is usable in a test and not in real
use.

Both halves of the chapter correct a comparison made on the wrong quantity. The case for
self-hosting is usually argued on price per token, which leaves out the two terms that
decide it. The device case is usually argued on whether the model fits, which is not the
real limit. In each case, the easy number is simple to get. The right number takes one
more step: divide by utilisation, or divide bandwidth by model bytes. That extra step
reverses the conclusion often enough that it is worth taking every time.

Carry these forward: **price the utilisation, not the token**, and **on a device, check
the bandwidth before you check the fit**.

## 21. Further Reading

- {{cite:pope2022inference}} — prefill and decode. Their different shortfalls on devices
  are understated when you look only at token rate.
- {{cite:leviathan2023speculative}} — speculative decoding, which suits devices
  especially well because their arithmetic units sit idle.
- {{cite:kwon2023pagedattention}} — the serving machinery whose day-to-day running is
  most of self-hosting's fixed cost.
- {{cite:patel2023splitwise}} — placing work on mixed hardware, which applies at the edge
  as well as in the datacentre.
