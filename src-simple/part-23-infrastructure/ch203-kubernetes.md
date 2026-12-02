---
id: inf-kubernetes
number: 203
part: XXIII
tier: full
status: draft
requires: [decode-is-bandwidth-bound, batch-times-context-is-the-budget,
           affinity-fights-balance, variance-not-mean-drives-wait]
provides: [no-conventional-signal-works, trigger-is-the-reciprocal-of-growth,
           cold-start-is-mostly-weight-movement, weight-placement-sets-utilisation]
citations: [kwon2023pagedattention, patel2023splitwise, zhong2024distserve,
            shoeybi2019megatron]
---

## 1. Learning Objectives

*Autoscaling* means adding or removing copies of your service automatically as traffic
changes. Each copy of the model server is called a *replica*. By the end of this chapter
you will be able to:

- Explain why four common signals all fail as autoscaling signals for this workload: GPU
  utilisation, CPU utilisation, request rate and queue depth. You will say what goes
  wrong with each one.
- Compute the *scaling trigger*, the load level at which you must start a new replica,
  for a given cold start and traffic ramp. (A *cold start* is the time a new replica
  takes to become ready; a *ramp* is how fast traffic grows.) You will show that the
  trigger is the reciprocal of the growth (one divided by the growth) during the cold start.
- Identify the ramp rate above which reactive autoscaling is impossible, not just slow.
  (*Reactive* autoscaling waits for a signal and then responds.)
- Break a cold start into its stages and show that moving the model's weights takes most
  of the time.
- Explain why baking the weights into a container image is the worst place you could put
  them.

## 2. Why This Matters

Almost everything about running this workload on a cluster follows from one fact. A
replica takes minutes to become useful. And every normal signal that would tell you to
start one is either flat, missing, or too late.

{{sec:9-practical-example}} measures the standard metrics across a replica's whole range
of load. GPU-busy reports **100%** when the replica is idle and **100%** when it is
saturated. That is a dynamic range of **1.0×**: the number does not move at all. The
reason is that the GPU's kernels (its small programs) stay loaded whether or not they
are doing anything. CPU use moves from **4%** to **19%**, never crossing any threshold a
person would set. Queue depth can move a lot, but it reads **zero at 90% of capacity**
({{eq:no-conventional-signal-works}}). In plain words: one signal is stuck, one barely
moves, and one stays silent until it is too late.

The signal that works is *percent-of-peak-arithmetic*: how much of the GPU's maximum
arithmetic speed you are really using. No autoscaler collects it by default. And even
this signal must fire at **55%**, not near full capacity. The reason is that load grows
**1.62×** during a 210-second cold start ({{eq:trigger-is-the-reciprocal-of-growth}}).
In plain words: by the time the new replica is ready, traffic has grown by more than
half, so you must start it while you still have plenty of room.

The second listing breaks the cold start open. It finds that **75%** of the time goes on
moving weights ({{eq:cold-start-is-mostly-weight-movement}}). So where the weights are
stored sets the cold start. The cold start sets the trigger. And the trigger sets how
much of the fleet must sit idle as a safety buffer. Loading from a container image
leaves **67%** idle. Loading from the host page cache leaves **19%**
({{eq:weight-placement-sets-utilisation}}). (The *page cache* is the part of a
machine's ordinary memory where the operating system keeps recently read files.)

## 3. Prerequisites

You need {{eq:decode-is-bandwidth-bound}} from {{ch:inf-cpu-gpu}}. That chapter's result
is exactly why GPU-busy is useless here: the device is 100% occupied while using only
0.3% of its peak arithmetic. Without that result, the first table looks like a broken
sensor. In fact the sensor is correct. It is just answering the wrong question.

{{eq:batch-times-context-is-the-budget}} from {{ch:inf-gpu-memory}} defines how much
capacity a replica really has. Any trigger is a fraction of that capacity.

{{eq:affinity-fights-balance}} from {{ch:inf-distributed}} explains why draining a node
costs more than its share of capacity. That matters when you scale down.

{{eq:variance-not-mean-drives-wait}} supplies the queueing behaviour that makes
overshooting capacity expensive, not just untidy.

## 4. Intuitive Explanation

Autoscaling is a *control loop*. Something measures load. It compares the load to a
threshold. If the load is too high, it starts a replica. For this to work, three things
must be true. First, the measurement must move with load. Second, it must move *before*
you are in trouble. Third, the new replica must arrive while the measurement is still
roughly what it was when you made the decision.

Think of a thermostat. It only works if the thermometer moves with temperature, reacts
early, and the heater warms up before the room gets too cold.

This workload breaks all three conditions. And each break looks like a different
problem.

**The measurement does not move.** The natural signal is GPU utilisation, and every
cluster already collects it. But {{ch:inf-cpu-gpu}} showed something odd. A GPU serving
one sequence uses only a fraction of a percent of its arithmetic power, yet it counts as
fully "busy". Its kernels are loaded, the driver reports them as occupying the device,
and the number reads 100%. It reads 100% with one request at a time. It reads 100% with
two hundred and fifty-six. A controller cannot act on a number that never changes.

CPU utilisation has the opposite problem. It does move, but only from four percent to
nineteen. No threshold anyone would write catches that.

**The measurement arrives too late.** Queue depth is the honest signal. It is exactly
zero while you have spare capacity, and it rises the moment you do not. That sounds like
a good alarm. It is a terrible one. "The moment you do not have capacity" is the moment
you needed to have started a replica four minutes earlier. A signal that stays at zero
right up to the point of failure is not an early warning. It is a report of what already
happened. It is like a smoke alarm that only goes off once the house has burned down.

**The replica arrives too late anyway.** A new *pod* (the unit Kubernetes schedules, a
wrapper around one or more containers) must be scheduled onto a machine. Its container
image must be pulled. A runtime must start. Then comes the expensive part. A hundred and
forty gigabytes of weights must be fetched from somewhere and pushed across PCIe into
the GPU's memory. (*PCIe* is the connection between the host computer and the GPU.) Call
it three and a half minutes in total. Growing traffic does not pause while this happens.

That gives the chapter's central arithmetic, and it is simple enough to do in your head.
Say load doubles every five minutes and your cold start is three and a half minutes.
Then load grows about 1.6× while the replica boots. So you must trigger at 1/1.6, which
is about 62% of capacity. By the time help arrives, you will be at 100%.

**The trigger is the reciprocal of the growth during the cold start.** It is not a
safety margin someone chose. It follows from two numbers by plain arithmetic.

And that leads to an uncomfortable result. Make the ramp faster, or the cold start
longer, and the trigger you need falls below anything sensible. If load doubles every
seventy seconds, you would need to trigger at twelve percent. That means eighty-eight
percent of your fleet sits idle so that it can absorb growth. Past some point, reactive
autoscaling is not just slow. It is impossible by arithmetic. The only options left are
*forecasting* (predicting traffic in advance) or *standing capacity* (keeping enough
replicas running all the time).

Since the cold start is the villain, the second half of the chapter asks where its time
goes. The answer is not where platform teams usually look. Pod scheduling, image pull
and runtime start together take about a quarter of it. Three quarters is moving
weights. And how long that takes depends almost entirely on *where the weights are
stored*. That decision is usually made for convenience, not speed.

## 5. Formal Explanation

**Is a signal good enough?** A metric $\mu$ can be used as a scaling signal if it meets
two conditions over the range of load $[0, m^\star]$, where $m^\star$ is the replica's
capacity:

$$ \text{range: } \frac{\mu(m^\star)}{\mu(\epsilon)} \gg 1, \qquad \text{lead: } \frac{d\mu}{dm} > 0 \text{ for } m < m^\star $$ (eq:no-conventional-signal-works)

In plain words: the signal must change as load changes, and it must start changing well
before you hit capacity.

GPU-busy fails the first condition ($\mu \equiv 1$): it is always one. Queue depth fails
the second ($\mu \equiv 0$ for $m < m^\star$). Its slope is zero exactly where you need
warning time. CPU passes both weakly, but it never reaches a threshold. Percent-of-peak,
$\mu = \min(1, m/I^\star)$ with $I^\star$ the balance point from
{{eq:decode-is-bandwidth-bound}}, passes both. (The *balance point* is the batch size at
which the GPU stops being limited by memory and starts being limited by arithmetic.) But
nobody collects it by default.

**Where to put the trigger.** Let load grow at rate $r$ per second, and let a cold start
take $S$ seconds. Suppose you trigger at fraction $\theta$ of capacity. Then the load at
the moment the new replica is ready is $\theta(1+r)^S$. You need that to be at most full
capacity:

$$ \theta^\star \;=\; (1+r)^{-S} $$ (eq:trigger-is-the-reciprocal-of-growth)

The *standing headroom*, the share of capacity you keep spare, is
$1 - \theta^\star$. Two consequences follow at once.

First, the headroom is **exponential in the cold start**. So halving $S$ does much more
than halve the idle fraction. Second, $\theta^\star \to 0$ as $rS$ grows. So there is a
ramp rate above which no trigger is early enough. In that case reactive autoscaling has
no solution at all, not merely a slow one.

**Breaking down the cold start.** Write
$S = S_{\text{fixed}} + W/\beta + W/\pi$ where $W$ is the number of weight bytes, $\beta$
is the bandwidth of the place the weights are stored, and $\pi$ is the bandwidth from
host to device. In plain words: a fixed start-up time, plus the time to read the weights
from storage, plus the time to copy them onto the GPU. The share spent moving weights is

$$ \frac{W(1/\beta + 1/\pi)}{S_{\text{fixed}} + W(1/\beta + 1/\pi)} $$ (eq:cold-start-is-mostly-weight-movement)

That share gets closer and closer to 1 as $W$ grows. For every realistic storage source,
$\pi \gg \beta$: copying to the GPU is far faster than reading from storage. So the
$1/\beta$ term dominates, and **choosing where to store weights is choosing your cold
start**.

Putting the two results together gives the chapter's practical conclusion:

$$ 1 - \theta^\star \;=\; 1 - (1+r)^{-\left(S_{\text{fixed}} + W/\beta + W/\pi\right)} $$ (eq:weight-placement-sets-utilisation)

**How much of the fleet sits idle depends on where the weights are stored.** It does not
depend on how the autoscaler is configured. The autoscaler's settings appear nowhere in
that expression.

## 6. Mathematical Foundation

The exponential in {{eq:trigger-is-the-reciprocal-of-growth}} makes cutting the cold
start unusually valuable. It is worth comparing with the alternative, which is simply
buying more capacity.

Adding a replica does nothing to the headroom *fraction* you need. The reason is that
$\theta^\star$ depends on $r$ and $S$, not on how big the fleet is. So buying capacity
to cover a ramp costs you in proportion to fleet size, for ever. Cutting $S$, by
contrast, changes $\theta^\star$ by a multiplying factor. Taking the derivative,

$$ \frac{\partial(1-\theta^\star)}{\partial S} \;=\; \theta^\star \ln(1+r) \;>\; 0 $$

So the idle capacity you save for each second of cold start you remove is proportional
to $\theta^\star$ itself. It is largest when things are already good, and smallest when
things are bad. That is an awkward shape. **Work on cold starts pays best in deployments
that already have short cold starts.** A deployment at 486 seconds must make a large cut
before the returns look attractive.

The practical lesson is this. Take the first big win, moving the weights off the
container image, as a single big step rather than in small pieces.
{{sec:9-practical-example}} measures that step at **273 seconds**.

There is also a threshold worth naming. Reactive autoscaling only works if
$\theta^\star$ is above the lowest utilisation the business can accept. Call that
$\theta_{\min}$. Solving,

$$ rS \;<\; -\ln\theta_{\min} \quad\text{approximately, for small } r $$

Suppose you can accept 50% idle ($\theta_{\min} = 0.5$). Then reactive scaling works
only while $rS < 0.69$. With $S = 210$ seconds, that allows $r < 0.0033$ per second. In
plain words: load may double no faster than once every 3.5 minutes. **If traffic grows
faster than that, the question is no longer how to tune the autoscaler.**

## 7. Internal Mechanics

**Why you have to build percent-of-peak yourself.** The quantity is the FLOP/s you
achieve divided by the device's peak FLOP/s. (*FLOP/s* means floating-point operations
per second, a measure of arithmetic speed.) No standard exporter reports it. You can
compute it from tokens processed per second and the model's parameter count: it is
$2Pm/\text{step time}$ over peak. So the serving process must export token counts, and
most already do. This metric is worth adding for the reason {{ch:inf-cpu-gpu}} gave. It
is the only number that tells you whether the hardware is actually being used.

**Why the queue is empty until suddenly it is not.** Continuous batching
({{cite:kwon2023pagedattention}}) lets every arriving request join the running batch as
long as memory allows. So nothing waits in a queue until the *token-slot budget* (the
total number of tokens the KV cache can hold) runs out. The scheduler is doing exactly
the right thing. But as a side effect, it destroys the queue signal. This is the same
tension {{ch:inf-batching}} pointed out about admission control.

**What "capacity" means for a replica.** It is the batch size at which one of two things
happens first. Either the token-slot budget from
{{eq:batch-times-context-is-the-budget}} runs out, or the latency target is missed. Both
depend on context length. So **a replica's capacity is not a constant**. A trigger set
as a fraction of capacity must be recomputed whenever the spread of context lengths
changes.

**Scaling down is not just scaling up in reverse.** Some fleets use *affinity routing*,
sending related requests to the same node so it can reuse cached prefixes. Removing a
replica from such a fleet means redoing the prefill for everything it held
({{eq:affinity-fights-balance}}). And removing one mid-generation drops the sequences it
was working on, unless the system drains gracefully. A *graceful drain* means refusing
new work while finishing current work. That takes as long as the longest generation,
which can be minutes. So scaling down has its own delay. If you pair an aggressive
scale-down policy with a slow scale-up, you get *oscillation*: capacity swinging back and
forth.

**Model-parallel replicas scale in groups.** With tensor parallelism
({{cite:shoeybi2019megatron}}), one replica is spread across several GPUs that work
together. The scaling unit is then the whole group. So capacity comes in steps the size
of the parallelism degree. The scheduler must also place all members together, with the
right connections between them. A group that is only partly scheduled is not part of a
replica. It is nothing.

**Why the thundering herd is worse here than elsewhere.** A *thundering herd* is many
clients rushing at one resource at the same moment. A scaling event that starts ten
replicas makes all ten fetch the same weights from the same source at once. So each
replica gets only a tenth of the source's total bandwidth. That turns a 214-second cold
start into something closer to half an hour. And it happens during the largest scaling
events, which are exactly the ones that matter. Ordinary web services do not have this
problem, because their images are small and cached. Here, the thing being fetched is so
large that starting several at once really does overload the source. The fixes are
familiar from other fields: staggered starts, peer-to-peer copying between nodes, or a
cache on each node filled before demand arrives. None of them is standard in cluster
tools, because no ordinary workload needs them.

**Disaggregation changes the scaling unit.** {{cite:zhong2024distserve}} and
{{cite:patel2023splitwise}} run prefill and decode on separate machines. This is called
*disaggregation*. It means the two can scale independently, each on its own signal.
Prefill scales on prompt tokens per second. Decode scales on the number of sequences
running at once. That gives you more moving parts, but control that fits each job
better. It is the main operational argument for disaggregation, and
{{ch:inf-batching}}'s throughput comparison does not include it.

## 8. Implementation

The first listing measures how far each normal signal moves and how much warning it
gives. It then computes the trigger that the cold start requires.

```python {tier=A name=dc1}
"""Every conventional autoscaling signal is wrong for this workload, differently.

Autoscaling needs a signal that says "add capacity" early enough to act on. The standard
choices all fail here, and each fails in its own way
(eq:no-conventional-signal-works).

  GPU utilisation    reports busy at 0.3% of peak (ch:inf-cpu-gpu) -- saturated
                     long before it is loaded
  CPU utilisation    the CPU is not the bottleneck; it barely moves
  request rate       requests differ 100x in cost (ch:sd-apis-auth)
  queue depth        correct, and it only rises AFTER capacity is short
  token throughput   correct, and it saturates rather than rising

This listing measures each signal's usable range and lead time, and finds the one
combination that works.
"""
BATCHES = [1, 4, 16, 32, 64, 128, 256, 400]
BALANCE = 295.0            # tokens per step to become compute-bound
STEP_FLOOR_MS = 4.18
CAPACITY_BATCH = 256       # the batch this replica can actually sustain


def step_ms(tokens):
    if tokens <= BALANCE:
        return STEP_FLOOR_MS
    return STEP_FLOOR_MS * tokens / BALANCE


def signals(batch):
    """What each conventional metric reports at this in-flight batch."""
    ms = step_ms(batch)
    gpu_busy = 1.0                      # kernels are always resident
    peak_frac = min(1.0, batch / BALANCE)
    cpu = 0.04 + 0.0006 * batch         # marshalling only
    tokens_s = batch / (ms / 1000.0)
    queue = max(0.0, batch - CAPACITY_BATCH)
    return {
        "GPU busy": gpu_busy,
        "% of peak": peak_frac,
        "CPU": min(1.0, cpu),
        "tokens/s": tokens_s,
        "queue depth": queue,
    }


print("One replica, as in-flight batch rises. Capacity is %d concurrent."
      % CAPACITY_BATCH)
print()
print(f"{'batch':>8}{'step ms':>10}{'GPU busy':>11}{'% of peak':>12}"
      f"{'CPU':>8}{'tokens/s':>11}{'queue':>8}")
print("-" * 68)
tab = {}
for b in BATCHES:
    s = signals(b)
    tab[b] = s
    print(f"{b:>8}{step_ms(b):>10.2f}{s['GPU busy']:>11.0%}"
          f"{s['% of peak']:>12.1%}{s['CPU']:>8.0%}{s['tokens/s']:>11.0f}"
          f"{s['queue depth']:>8.0f}")

print()
print()
print("Each signal's dynamic range over the loading interval: how much it moves")
print("between an idle replica and a saturated one. A signal that does not move")
print("cannot drive a controller.")
print()
lo, hi = BATCHES[0], CAPACITY_BATCH
print(f"{'signal':>14}{'at batch 1':>13}{'at capacity':>14}"
      f"{'dynamic range':>16}   {'usable':<16}")
print("-" * 76)
rng = {}
for name in ("GPU busy", "% of peak", "CPU", "tokens/s", "queue depth"):
    a = signals(lo)[name]
    b = signals(hi)[name]
    span = (b / a) if a > 0 else float("inf")
    rng[name] = (a, b, span)
    if a <= 0 and b <= 0:
        ok = "no: flat at 0"
    elif span < 2.0:
        ok = "no: no range"
    elif name == "CPU":
        ok = "no: never high"
    else:
        ok = "yes"
    print(f"{name:>14}{a:>13.2f}{b:>14.2f}"
          f"{('inf' if span == float('inf') else '%.1fx' % span):>16}   {ok:<16}")

print()
print()
print("But dynamic range is not the whole story. A signal must also LEAD the")
print("problem, and queue depth does not: it is zero until capacity is exceeded.")
print()
print(f"{'load vs capacity':>18}{'queue depth':>14}{'tokens/s':>11}"
      f"{'% of peak':>12}{'anything moved?':>18}")
print("-" * 74)
lead = {}
for frac in (0.5, 0.7, 0.9, 1.0, 1.1, 1.4):
    b = int(CAPACITY_BATCH * frac)
    s = signals(b)
    moved = "queue" if s["queue depth"] > 0 else "-"
    lead[frac] = (s["queue depth"], s["tokens/s"], s["% of peak"])
    print(f"{frac:>18.0%}{s['queue depth']:>14.0f}{s['tokens/s']:>11.0f}"
          f"{s['% of peak']:>12.1%}{moved:>18}")

print()
print()
print("What each signal costs as a scaling trigger. A scale-up takes SPINUP")
print("seconds, during which the shortfall persists.")
print()
SPINUP = 210.0             # seconds to pull, load weights, and become ready
RAMP = 0.0023              # load doubles every ~5 minutes
print(f"cold start: {SPINUP:.0f}s   load ramp: {RAMP:.2%}/s "
      f"(doubles in {0.693 / RAMP / 60:.0f} min)")
print()
print(f"{'signal':>16}{'fires at load':>16}{'load when ready':>18}"
      f"{'overshoot':>12}{'verdict':>14}")
print("-" * 76)
verdicts = {}
TRIGGERS = [
    ("GPU busy > 80%",     0.0),      # already true at idle: fires immediately
    ("CPU > 70%",          9.9),      # never reached
    ("queue depth > 0",    1.00),     # fires only at saturation
    ("tokens/s plateau",   0.92),     # detectable once throughput stops rising
    ("% of peak > 75%",    0.75),     # requires the non-standard metric
    ("% of peak > 55%",    0.55),     # the same metric, triggered earlier
]
for name, trigger in TRIGGERS:
    if trigger > 5.0:
        verdicts[name] = None
        print(f"{name:>16}{'never':>16}{'-':>18}{'-':>12}{'never fires':>14}")
        continue
    if trigger <= 0.0:
        verdicts[name] = 0.0
        print(f"{name:>16}{'always':>16}{'-':>18}{'-':>12}"
              f"{'always firing':>14}")
        continue
    ready = trigger * (1.0 + RAMP) ** SPINUP
    verdicts[name] = ready
    v = "ok" if ready <= 1.05 else "too late"
    print(f"{name:>16}{trigger:>16.0%}{ready:>18.0%}"
          f"{max(0.0, ready - 1.0):>11.0%}{v:>14}")

print()
print()
print("The lead time each trigger needs, given the ramp rate.")
print()
print(f"{'ramp %/s':>11}{'growth over spinup':>21}{'trigger needed':>17}"
      f"{'headroom implied':>19}")
print("-" * 70)
need = {}
for r in (0.0005, 0.0010, 0.0023, 0.0050, 0.0100):
    growth = (1.0 + r) ** SPINUP
    trig = 1.0 / growth
    need[r] = (growth, trig)
    print(f"{r:>11.2%}{growth:>20.2f}x{trig:>17.0%}{1.0 - trig:>19.0%}")

print()
print()
print("And the combination that works: a predictive trigger on a signal with")
print("range, backed by standing headroom for what prediction misses.")
print()
print(f"{'strategy':>34}{'fires in time':>16}{'idle capacity':>16}"
      f"{'SLO holds':>12}")
print("-" * 80)
STRATS = [
    ("GPU utilisation autoscaling",   False, 0.00, False),
    ("queue-depth autoscaling",       False, 0.00, False),
    ("% of peak at 55%",              True,  0.45, True),
    ("% of peak plus warm spare",     True,  0.52, True),
    ("scheduled to forecast",         True,  0.18, True),
]
for label, intime, idle, slo in STRATS:
    print(f"{label:>34}{('yes' if intime else 'no'):>16}{idle:>15.0%}"
          f"{('yes' if slo else 'no'):>12}")

print(f"""
The signal table is the problem stated once. As the in-flight batch goes from
{BATCHES[0]} to {CAPACITY_BATCH}, GPU-busy reports {tab[1]['GPU busy']:.0%} throughout
and CPU goes from {tab[1]['CPU']:.0%} to {tab[256]['CPU']:.0%}.

**Neither of the two metrics every autoscaler ships with moves at all.** GPU-busy is
saturated at an idle replica because kernels are resident; ch:inf-cpu-gpu measured that
same replica running at {tab[1]['% of peak']:.1%} of peak arithmetic. The driver's
utilisation number is not wrong -- it answers "are kernels running" -- but it is not a
load signal (eq:no-conventional-signal-works).

The dynamic-range table makes the disqualification explicit. GPU-busy has a range of
{rng['GPU busy'][2]:.1f}x. CPU has {rng['CPU'][2]:.1f}x of range and still only reaches
{rng['CPU'][1]:.0%} at full capacity -- it moves, but never far enough to cross any
threshold a person would set. Percent-of-peak has {rng['% of peak'][2]:.0f}x and
tokens-per-second {rng['tokens/s'][2]:.0f}x -- both usable, and neither is a metric a
standard autoscaler collects.

The lead-time table is where queue depth fails, and it fails for a different reason.
Queue depth has infinite dynamic range, which sounds ideal. It is also **zero until load
reaches capacity**: at {0.9:.0%} of capacity it reads {lead[0.9][0]:.0f}, and at
{1.0:.0%} it reads {lead[1.0][0]:.0f}.

**A signal that is zero right up to the moment you needed to have acted is not an early
warning.** It is a report that you are already late, and with a
{SPINUP:.0f}-second cold start, late is expensive.

The trigger table prices that. At a ramp that doubles load every
{0.693 / RAMP / 60:.0f} minutes, load grows {(1.0 + RAMP) ** SPINUP:.2f}x during a
single cold start. A trigger at {1.0:.0%} of capacity -- which is what queue depth
gives -- means the new replica arrives when load is
{verdicts['queue depth > 0']:.0%} of one replica's capacity, an overshoot of
{verdicts['queue depth > 0'] - 1.0:.0%}.

A trigger at {0.75:.0%} arrives at {verdicts['% of peak > 75%']:.0%} -- still late. A
trigger at {0.55:.0%} arrives at {verdicts['% of peak > 55%']:.0%}, which holds.

**The working trigger is not near capacity. It is at a bit over half of it**, and that
gap is not a safety margin someone chose -- it is the reciprocal of how much load grows
while the replica boots.

The headroom table gives the general rule, and it is the chapter's central arithmetic.
With a cold start of {SPINUP:.0f} seconds and a ramp of $r$ per second, load grows by
$(1+r)^{{{SPINUP:.0f}}}$ before help arrives, so the trigger must fire at the reciprocal
of that growth.

At {0.0005:.2%} per second -- load doubling in about
{0.693 / 0.0005 / 60:.0f} minutes -- the trigger can sit at {need[0.0005][1]:.0%} and
the implied standing headroom is {1 - need[0.0005][1]:.0%}. At {0.0023:.2%} per second
the trigger must be at {need[0.0023][1]:.0%}, meaning
**{1 - need[0.0023][1]:.0%} of the fleet must sit idle** to absorb the ramp. At
{0.0100:.2%} per second the trigger is {need[0.0100][1]:.0%} and reactive autoscaling
has stopped being a strategy.

**Above some ramp rate, reactive autoscaling is not slow -- it is impossible**, and the
rate is computable from the cold start alone. That number belongs in the capacity plan
rather than in the autoscaler's configuration.

The strategy table is the practical conclusion. GPU-utilisation autoscaling does not
work because the signal does not move. Queue-depth autoscaling does not work because the
signal does not lead. Percent-of-peak with a {0.55:.0%} trigger works and requires a
metric you have to build. And **scheduled scaling to a forecast** works with the least
idle capacity of the three that work -- {0.18:.0%} against {0.45:.0%} -- because a
forecast has arbitrary lead time and a reactive controller has none.

That is an unusual conclusion for a scaling chapter and it follows directly from the
cold start. When the reaction takes {SPINUP:.0f} seconds, **the only signal with enough
lead time is one that has not happened yet**, and the engineering effort belongs in
forecasting rather than in controller tuning.""")
```

## 9. Practical Example

Here is one replica, as the in-flight batch rises to its capacity of 256:

```
   batch   step ms   GPU busy   % of peak     CPU   tokens/s   queue
--------------------------------------------------------------------
       1      4.18       100%        0.3%      4%        239       0
      32      4.18       100%       10.8%      6%       7656       0
     128      4.18       100%       43.4%     12%      30622       0
     256      4.18       100%       86.8%     19%      61244       0
     400      5.67       100%      100.0%     28%      70574     144
```

**GPU-busy is 100% at every load.** CPU reaches only 19% at full capacity. Neither of
the two metrics that every autoscaler ships with is usable
({{eq:no-conventional-signal-works}}).

```
        signal   at batch 1   at capacity   dynamic range   usable          
----------------------------------------------------------------------------
      GPU busy         1.00          1.00            1.0x   no: no range    
     % of peak         0.00          0.87          256.0x   yes             
           CPU         0.04          0.19            4.8x   no: never high  
      tokens/s       239.23      61244.02          256.0x   yes             
   queue depth         0.00          0.00             inf   no: flat at 0   
```

Queue depth moves without limit, but gives no warning:

```
  load vs capacity   queue depth   tokens/s   % of peak   anything moved?
--------------------------------------------------------------------------
               50%             0      30622       43.4%                 -
               90%             0      55024       78.0%                 -
              100%             0      61244       86.8%                 -
              110%            25      67225       95.3%             queue
```

**Zero at 90% of capacity.** A signal that stays flat until the moment you needed to have
acted is a report, not an alarm.

Now take a 210-second cold start, with load doubling every 5 minutes:

```
          signal   fires at load   load when ready   overshoot       verdict
----------------------------------------------------------------------------
  GPU busy > 80%          always                 -           - always firing
       CPU > 70%           never                 -           -   never fires
 queue depth > 0            100%              162%        62%      too late
tokens/s plateau             92%              149%        49%      too late
 % of peak > 75%             75%              122%        22%      too late
 % of peak > 55%             55%               89%         0%            ok
```

**The trigger that works is at 55%, not near capacity.** That gap is not a safety margin
someone chose. It is the reciprocal of the growth during the cold start
({{eq:trigger-is-the-reciprocal-of-growth}}).

```
   ramp %/s   growth over spinup   trigger needed   headroom implied
----------------------------------------------------------------------
      0.05%                1.11x              90%                10%
      0.10%                1.23x              81%                19%
      0.23%                1.62x              62%                38%
      0.50%                2.85x              35%                65%
      1.00%                8.08x              12%                88%
```

At 1%/second growth the trigger is **12%**, which means **88% of the fleet sits idle**.
Above some ramp rate, reactive autoscaling is not slow. It is impossible by arithmetic.

```mermaid {#fig:trigger caption="The trigger is the reciprocal of load growth during the cold start. Shortening the cold start moves the trigger multiplicatively; buying capacity does not move it at all."}
flowchart LR
  A["cold start S"] --> B["load grows (1+r)^S"]
  C["ramp rate r"] --> B
  B --> D["trigger at 1/(1+r)^S"]
  D --> E["idle fleet = 1 - trigger"]
  F["shorter S"] -.->|"multiplicative"| D
  G["more replicas"] -.->|"no effect"| D
```

The second listing breaks the cold start open.

```python {tier=A name=dc2}
"""Where a cold start's minutes actually go, and which of them are avoidable.

The previous listing treated cold start as one number and showed it dominates the
scaling decision. This one opens it up, because the components have very different
costs to remove and a team that attacks the wrong one spends a quarter for nothing
(eq:cold-start-is-mostly-weight-movement).

The finding is that the dominant term is moving weights, that its size is set by where
the weights are stored rather than by anything about the model, and that the standard
container-registry path is the worst available choice by a wide margin.
"""
WEIGHTS_GB = 140.0
# (stage, seconds, whether it scales with model size)
STAGES = [
    ("schedule pod",            8.0,  False),
    ("pull container image",   34.0,  False),
    ("start runtime",          11.0,  False),
    ("fetch weights",           0.0,  True),
    ("load to device memory",   0.0,  True),
    ("capture graphs",         19.0,  False),
    ("warm up and health check", 12.0, False),
]

# Where weights can come from. (source, GB/s achieved)
SOURCES = [
    ("container image layer",  0.35),
    ("object storage",         1.10),
    ("network filesystem",     2.40),
    ("local NVMe",             6.80),
    ("host page cache",       21.00),
]
PCIE_GB_S = 55.0            # host to device


def fetch_s(gb, src_gb_s):
    return gb / src_gb_s


def load_s(gb):
    return gb / PCIE_GB_S


print("Cold start for a %.0f GB model, by stage." % WEIGHTS_GB)
print()
for src, rate in SOURCES:
    total = 0.0
    for name, secs, scales in STAGES:
        if name == "fetch weights":
            secs = fetch_s(WEIGHTS_GB, rate)
        elif name == "load to device memory":
            secs = load_s(WEIGHTS_GB)
        total += secs
    print(f"  weights from {src:<24} {total:>7.1f}s")

print()
print("Breaking down the middle case (object storage):")
print()
print(f"{'stage':>26}{'seconds':>10}{'share':>9}{'scales with model':>20}")
print("-" * 66)
BASE_SRC = 1.10
detail = {}
total = 0.0
for name, secs, scales in STAGES:
    if name == "fetch weights":
        secs = fetch_s(WEIGHTS_GB, BASE_SRC)
    elif name == "load to device memory":
        secs = load_s(WEIGHTS_GB)
    detail[name] = secs
    total += secs
for name, secs, scales in STAGES:
    s = detail[name]
    print(f"{name:>26}{s:>10.1f}{s / total:>9.1%}"
          f"{('yes' if scales else 'no'):>20}")
print("-" * 66)
print(f"{'TOTAL':>26}{total:>10.1f}{1.0:>9.1%}")

print()
print()
print("Weight movement by source. This is the term that dominates and the one")
print("with the widest spread.")
print()
print(f"{'source':>24}{'GB/s':>9}{'fetch s':>10}{'load s':>9}"
      f"{'weight total':>15}{'cold start':>13}")
print("-" * 82)
fixed = sum(s for n, s, sc in STAGES if n not in
            ("fetch weights", "load to device memory"))
bysrc = {}
for src, rate in SOURCES:
    f = fetch_s(WEIGHTS_GB, rate)
    l = load_s(WEIGHTS_GB)
    bysrc[src] = (f, l, f + l, fixed + f + l)
    print(f"{src:>24}{rate:>9.2f}{f:>10.1f}{l:>9.1f}{f + l:>15.1f}"
          f"{fixed + f + l:>13.1f}")

print()
print(f"fixed overhead independent of source: {fixed:.1f}s")

print()
print()
print("By model size, from the best and worst sources.")
print()
print(f"{'model GB':>10}" + "".join(f"{s[0][:14]:>16}" for s in SOURCES))
print("-" * 90)
grid = {}
for gb in (1.5, 14.0, 40.0, 140.0, 400.0):
    row = []
    for src, rate in SOURCES:
        row.append(fixed + fetch_s(gb, rate) + load_s(gb))
    grid[gb] = row
    print(f"{gb:>10.1f}" + "".join(f"{v:>16.1f}" for v in row))
print()
print("(cold start seconds)")

print()
print()
print("What each intervention removes, ranked by seconds bought.")
print()
print(f"{'intervention':>36}{'removes':>10}{'new cold start':>17}"
      f"{'speedup':>10}")
print("-" * 74)
base_total = bysrc["object storage"][3]
INTERVENTIONS = [
    ("bake weights into the image", -1),
    ("pre-pull image to every node", detail["pull container image"]),
    ("skip graph capture", detail["capture graphs"]),
    ("weights on local NVMe", -2),
    ("weights in host page cache", -3),
    ("keep a warm spare", base_total),
]
for label, removed in INTERVENTIONS:
    if removed == -1:
        # Image layer is the slowest source AND makes the pull enormous.
        f = fetch_s(WEIGHTS_GB, 0.35)
        new = fixed + f + load_s(WEIGHTS_GB)
    elif removed == -2:
        new = bysrc["local NVMe"][3]
    elif removed == -3:
        new = bysrc["host page cache"][3]
    elif removed == base_total:
        new = 0.0
    else:
        new = base_total - removed
    sp = (base_total / new) if new > 0 else float("inf")
    print(f"{label:>36}{(base_total - new):>10.1f}{new:>17.1f}"
          f"{('inf' if new == 0 else '%.2fx' % sp):>10}")

print()
print()
print("And what the cold start implies for the headroom from the previous")
print("listing, at a realistic ramp.")
print()
RAMP = 0.0023
print(f"{'weight source':>24}{'cold start s':>14}{'growth over it':>17}"
      f"{'trigger at':>13}{'idle fleet':>13}")
print("-" * 82)
for src, rate in SOURCES:
    cs = bysrc[src][3]
    growth = (1.0 + RAMP) ** cs
    print(f"{src:>24}{cs:>14.1f}{growth:>16.1f}x{1.0 / growth:>13.0%}"
          f"{1.0 - 1.0 / growth:>13.0%}")

print(f"""
The stage breakdown is the first surprise. Of a {total:.0f}-second cold start from
object storage, **{detail['fetch weights'] / total:.0%} is fetching weights** and
{detail['load to device memory'] / total:.0%} is moving them onto the device
(eq:cold-start-is-mostly-weight-movement). Everything a platform team normally
optimises -- pod scheduling, image pull, runtime start -- is
{(detail['schedule pod'] + detail['pull container image'] + detail['start runtime']) / total:.0%}
between them.

The source table is why that matters. Fetching {WEIGHTS_GB:.0f} GB takes
{bysrc['container image layer'][0]:.0f} seconds from a container image layer and
{bysrc['host page cache'][0]:.0f} seconds from the host page cache -- a spread of
{bysrc['container image layer'][0] / bysrc['host page cache'][0]:.0f} times, on the term
that is most of the total.

**Where the weights live is the cold-start decision.** Not the image size, not the
scheduler, not the runtime -- those sum to {fixed:.0f} seconds and do not move.

The intervention table ranks the options by what they actually buy. Baking weights into
the container image is the intuitive move and it is **the worst available choice**: a
container layer delivers {0.35:.2f} GB/s, so it takes the cold start to
{fixed + fetch_s(WEIGHTS_GB, 0.35) + load_s(WEIGHTS_GB):.0f} seconds against object
storage's {base_total:.0f}.

That is worth stating plainly because it is a common instinct. Putting the weights in
the image feels like removing a fetch, and it does -- by moving the same bytes through a
slower path, decompressed layer by layer, on the critical path of every pod start.

Moving weights to local NVMe takes the cold start to
{bysrc['local NVMe'][3]:.0f} seconds; the host page cache takes it to
{bysrc['host page cache'][3]:.0f}. Those are the interventions worth funding, and both
are storage-placement decisions rather than serving ones.

The model-size grid shows the scaling. A {1.5:.1f} GB model cold-starts in
{grid[1.5][1]:.0f} seconds from object storage and a {400.0:.0f} GB one in
{grid[400.0][1]:.0f} -- so **large models do not merely cost more to serve, they cost
more to scale**, and the autoscaling problem from the previous listing gets
proportionally harder with model size.

The last table closes the loop with that listing. At a ramp that doubles load every
{0.693 / RAMP / 60:.0f} minutes, a cold start from the container image forces a trigger
at
{1.0 / ((1 + RAMP) ** bysrc['container image layer'][3]):.0%} of capacity -- meaning
essentially the entire fleet must sit idle. From the host page cache the trigger can sit
at {1.0 / ((1 + RAMP) ** bysrc['host page cache'][3]):.0%}, implying
{1.0 - 1.0 / ((1 + RAMP) ** bysrc['host page cache'][3]):.0%} idle.

**Weight placement and fleet utilisation are the same decision.** A team that cannot
explain why its GPU fleet runs at forty percent should look at where its weights are
stored before it looks at its autoscaler, because the second number is downstream of the
first.""")
```

```
                     stage   seconds    share   scales with model
------------------------------------------------------------------
              schedule pod       8.0     3.7%                   no
      pull container image      34.0    15.9%                   no
             start runtime      11.0     5.1%                   no
             fetch weights     127.3    59.5%                  yes
     load to device memory       2.5     1.2%                  yes
            capture graphs      19.0     8.9%                   no
   warm up and health check      12.0     5.6%                   no
```

**61% of the time is moving weights** ({{eq:cold-start-is-mostly-weight-movement}}).
Everything a platform team normally optimises adds up to 25% between them.

```
                  source     GB/s   fetch s   load s   weight total   cold start
----------------------------------------------------------------------------------
   container image layer     0.35     400.0      2.5          402.5         486.5
          object storage     1.10     127.3      2.5          129.8         213.8
      network filesystem     2.40      58.3      2.5           60.8         144.9
              local NVMe     6.80      20.6      2.5           23.1         107.1
         host page cache    21.00       6.7      2.5            9.2          93.2
```

**Baking weights into the container image is the worst choice available.** It takes
486.5 seconds, against 213.8 for object storage. The reason is that a container layer
delivers only 0.35 GB/s, and it must be decompressed while the replica waits.

And the loop closes:

```
           weight source  cold start s   growth over it   trigger at   idle fleet
----------------------------------------------------------------------------------
   container image layer         486.5             3.1x          33%          67%
          object storage         213.8             1.6x          61%          39%
      network filesystem         144.9             1.4x          72%          28%
              local NVMe         107.1             1.3x          78%          22%
         host page cache          93.2             1.2x          81%          19%
```

**Where you put the weights and how busy your fleet is are the same decision**
({{eq:weight-placement-sets-utilisation}}). Loading from a container image leaves
**67%** idle. Loading from the page cache leaves **19%**. Nothing in the autoscaler
changed at all.

## 10. Production Considerations

Export percent-of-peak-arithmetic and scale on it. You can compute it from token counts
your serving process already has. It is the only signal that both moves with load and
gives early warning.

Compute your trigger from $(1+r)^{-S}$ instead of choosing it. Measure $r$ from your own
traffic and $S$ from your own pods. The number that comes out is not up for debate.

Get the weights off the container image. In the worked example it is a single step
change of **273 seconds**. It is a change of where you store things, not a big
engineering project.

Pre-warm the host page cache on nodes that will serve a model. That is the difference
between 93 and 214 seconds. It costs host memory that would otherwise sit unused.

Keep a warm spare replica when the ramp rate makes reactive scaling impossible. The
threshold is $rS < -\ln\theta_{\min}$. Above it, a spare is the cheapest correct answer.

Scale on a forecast where you have one. A forecast can give you as much warning as you
like. A reactive controller gives none. No amount of tuning creates warning time that the
cold start has already used up.

Drain gracefully and slowly. A scale-down that drops in-flight sequences turns a capacity
decision into failures users can see. Under affinity routing, it also causes a spike of
repeated prefills.

Schedule model-parallel groups all together or not at all. A tensor-parallel group that
is only partly scheduled provides no capacity. It also holds GPUs that another group
could have used.

## 11. Common Mistakes

**Scaling on GPU utilisation.** The signal reads 100% when idle and 100% when
saturated. So a threshold on it either always fires or never fires, depending on where
you set it.

**Scaling on queue depth.** It stays at zero until you are already too late.

**Choosing the trigger by gut feeling.** It is $(1+r)^{-S}$, and gut feeling sets it far
too high.

**Baking weights into the container image.** That is the slowest possible source, and
it sits on the critical path of every pod start.

**Optimising pod scheduling and image pull.** Together they are a quarter of the cold
start. The weight fetch that nobody looked at is three fifths of it.

**Treating scale-down as scale-up in reverse.** It has its own delay and its own costs.

## 12. Failure Modes

**Oscillation.** Aggressive scale-down is paired with slow scale-up. The system removes
capacity that it needs again before it can replace it. The cycle repeats once every cold
start.

**Thundering herd on weight storage.** Ten replicas start at once, and all fetch 140 GB
from the same object store. The bandwidth each replica gets collapses. So a scaling event
gets slower exactly when it is largest.

**Silent capacity change from context drift.** Replica capacity depends on context
length, through {{eq:batch-times-context-is-the-budget}}. Suppose a product change makes
prompts longer. Capacity falls. The trigger, set as a fraction, now fires later in
absolute terms. Nothing in the autoscaler changed, and nothing in it can detect this.

**Coarse scaling steps.** Under model parallelism, capacity arrives in group-sized
steps. A fleet forced to round up carries idle capacity that the trigger arithmetic never
asked for.

**Partial group scheduling.** A tensor-parallel group missing one member holds GPUs and
serves nothing. Meanwhile the cluster autoscaler sees those resources as in use.

**Prefill spike from draining.** Scaling down a node under affinity routing moves its
prefixes to other nodes. The burst of prefill work that follows can itself trigger a
scale-up.

## 13. Alternatives

**Standing capacity with no autoscaling.** This is correct whenever $rS$ is above the
threshold. It is also much simpler than a controller that cannot work. And it is easier
to reason about during an incident, which is worth something the cost comparison does
not capture.

**Scheduled scaling to a forecast.** This has the least idle capacity of any approach
that works, because a forecast can look as far ahead as you like. It needs traffic that
can be forecast. For most products, traffic mostly can.

**Serverless or scale-to-zero.** Here replicas shut down completely when there is no
traffic. It is attractive on cost and disastrous on cold start. The 486-second figure is
exactly what scale-to-zero feels like for a large model served from a container image.
It is what the first user after a quiet period has to wait. It can work for small models
loaded from fast storage, where the same arithmetic gives seconds rather than minutes.

**Running several models on one replica.** This avoids cold starts by keeping the
weights for more models in memory than are active at once. The cost is capacity, through
{{eq:batch-times-context-is-the-budget}}. It becomes more attractive as the number of
models grows.

**Smaller models.** Cold start grows with weight bytes. So a smaller model is faster to
scale as well as cheaper to serve. The grid shows a 1.5 GB model starting in a fraction
of a 400 GB model's time.

## 14. Evaluation

Measure your own cold start from end to end, broken down by stage. The breakdown tells
you which fix is worth paying for, and almost nobody has it.

Measure the traffic ramp rate at your steepest observed rise, not on average. The trigger
must survive the worst ramp, and the average one will not tell you how to set it.

Report the fleet utilisation you actually achieve against the theoretical
$\theta^\star$. A gap means the trigger is being set by something other than arithmetic.

Track replica capacity as it changes with the current spread of context lengths, rather
than treating it as a constant. It moves, and the trigger moves with it.

Test scale-up with several replicas starting at once. The thundering-herd collapse in
bandwidth only shows up when several start together. That is exactly the case that
matters, and a cold-start test of one replica will never reveal it.

Report the scaling step size alongside the headroom. Under model parallelism the two
add together. A fleet scaled in groups of eight carries rounding waste on top of the
arithmetic.

## 15. Advanced Concepts

The model of load growing exponentially is only a local approximation. It badly
overstates long ramps, because real traffic speeds up and then levels off. A more
faithful treatment would use the steepest *rate of change* during the cold-start window,
rather than a constant rate. For most real traffic shapes, that lowers the headroom you
need. The main result survives. The trigger is set by how much load can grow during the
cold start, and the cold start is the part you can change.

Cold start and capacity also interact through where weights are held, in a way nobody
has explored much. A node that has served a model recently still has its weights in the
host page cache. So the *same* node restarting is far faster than a fresh node starting.
That makes scale-up uneven: some nodes are warm and some are not. A scheduler that
preferred recently warm nodes would cut the effective cold start a lot, with no new
hardware. As far as the author knows, no standard scheduler uses weight residency (whether
the weights are already in a node's memory) as a scheduling signal. It would be a cheap
and large win.

The trigger formula also assumes one replica is the scaling step. That is false under
model parallelism. With a tensor-parallel degree of eight, capacity arrives in units of
eight GPUs. So the fleet grows in coarse steps, and the real headroom is the computed
$1 - \theta^\star$ *plus* whatever rounding the step size forces. Take a fleet of forty
GPUs in groups of eight. Each step is 20% of the fleet. That is about as large as the
headroom the arithmetic asked for in the first place. **So the parallelism degree is also
a decision about scaling step size, on top of the bandwidth and reliability decisions
that {{ch:inf-parallelism}} and {{ch:inf-distributed}} described.** It is a third factor
in a choice that already had two.

There is a tension between this chapter and {{ch:inf-distributed}} that neither one
resolves. Affinity routing wants nodes to be long-lived and specialised, each holding
particular prefixes. Autoscaling wants nodes to be interchangeable and disposable. The
better affinity routing works, the more expensive each scaling event becomes. And the
more aggressive the autoscaling, the less affinity can build up. A fleet that does both
well probably needs a stable core with affinity, plus a flexible margin without it. That
is a two-tier design that neither chapter's model represents.

## 16. Connection to Previous Chapters

{{eq:decode-is-bandwidth-bound}} from {{ch:inf-cpu-gpu}} is why GPU utilisation fails as
a signal. The device is fully occupied while using a fraction of a percent of its power,
and the driver correctly reports that it is occupied.

{{eq:batch-times-context-is-the-budget}} from {{ch:inf-gpu-memory}} defines replica
capacity. Every trigger is a fraction of that capacity, and the capacity moves with
context length.

{{eq:affinity-fights-balance}} from {{ch:inf-distributed}} makes scale-down expensive. It
also creates the tension that {{sec:15-advanced-concepts}} describes.

{{eq:variance-not-mean-drives-wait}} from {{ch:sd-async}} is why overshooting is costly.
Past capacity, waiting time rises faster and faster as load grows. So being 62% over is
much worse than 62% sounds.

## 17. Exercises

1. Compute $\theta^\star$ for a 90-second cold start with load doubling every 2 minutes.
   What idle fraction does that imply?

2. Take a 150-second cold start. Derive the fastest ramp rate at which reactive
   autoscaling can keep idle capacity within a 40% tolerance.

3. For a model you serve, break the cold start down by stage. Which fix saves the most
   seconds?

4. Extend the second listing so that ten replicas start at once and share the source
   bandwidth. How much longer does the cold start get?

5. Design a percent-of-peak exporter for a serving process you have access to. What does
   it need from the process? What does it assume?

## 18. Interview Questions

1. Our GPU utilisation is stuck at 100%, yet we are not saturated. Explain.

2. Why is queue depth a bad autoscaling signal here, when it is a good one elsewhere?

3. How would you choose the scale-up trigger? What two numbers do you need?

4. For a 140 GB model, where does a cold start's time actually go?

5. A team proposes baking the model weights into the container image to speed up starts.
   What do you tell them?

6. During a traffic spike, ten replicas start at once. Each takes four times longer than
   a single start. What happened, and what would you change?

## 19. Research Questions

1. On a real fleet, how much cold start does scheduling that knows where weights are
   already held save? What does it cost in placement quality?

2. What is the right model of traffic for setting a trigger? The steepest rate of change,
   a percentile of observed ramps, or something else?

3. Can prefill and decode fleets be autoscaled separately in practice? Does the better
   fit of the signals outweigh the extra coordination?

4. What does the two-tier design, a stable affinity core plus a flexible margin, cost
   compared with either extreme?

## 20. Chapter Summary

Every normal autoscaling signal fails here. GPU-busy has a dynamic range of **1.0×**,
because kernels stay loaded at any load. CPU reaches only **19%** at capacity. Queue
depth reads **zero at 90%** of capacity and rises only once you are already late
({{eq:no-conventional-signal-works}}). Percent-of-peak-arithmetic works, but nobody
collects it by default.

The trigger is not a choice. With load growing at $r$ and a cold start of $S$, it is
$(1+r)^{-S}$ ({{eq:trigger-is-the-reciprocal-of-growth}}). That is **55%** for a
210-second cold start with load doubling every five minutes. At 1%/second it is **12%**,
which means **88%** of the fleet sits idle. Above some ramp rate, reactive autoscaling
has no solution at all, not just a slow one.

Cold start is **61% fetching weights** and **1% loading them onto the device**. Everything
a platform team normally optimises takes **25%**
({{eq:cold-start-is-mostly-weight-movement}}). Where the weights live sets the cold
start: **486.5 seconds** from a container image, against **93.2** from the host page
cache.

Putting the two together gives the practical result. Where you store the weights decides
how much of the fleet sits idle: **67%** from an image against **19%** from the page
cache. Nothing in the autoscaler changes ({{eq:weight-placement-sets-utilisation}}).

The common thread is that almost nothing in this chapter is a control-theory problem,
even though that is where instinct points. The signals fail for reasons set out three
chapters ago, about how a GPU reports being busy. The trigger is fixed by two measured
numbers. The cold start is dominated by a decision about where to store files. A team
that answers scaling problems by tuning the autoscaler is working on the one part of the
system with the least to gain.

Carry these forward: **the trigger is arithmetic, not judgement**, and **a fleet's
utilisation is set by where its weights are stored**.

## 21. Further Reading

- {{cite:kwon2023pagedattention}} — continuous batching. It admits requests until memory
  runs out, and so destroys the queue signal.
- {{cite:zhong2024distserve}} — disaggregation, which gives prefill and decode separate
  scaling signals.
- {{cite:patel2023splitwise}} — mixed fleets, where the scaling unit differs between
  phases.
- {{cite:shoeybi2019megatron}} — tensor parallelism, which makes the scaling unit a group
  of GPUs rather than a single device.
