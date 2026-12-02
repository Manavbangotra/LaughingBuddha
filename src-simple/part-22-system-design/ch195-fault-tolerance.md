---
id: sd-fault-tolerance
number: 195
part: XXII
tier: full
status: draft
requires: [three-properties-break-the-stack, semantic-failure-has-no-instrument,
           retry-needs-a-verifier, hedging-beats-optimising-dependencies]
provides: [retry-value-depends-on-failure-kind, uniform-retry-inverts-its-budget,
           detection-time-sets-the-blast-radius, semantic-breaker-is-affordable]
citations: [cemri2025mast, kwon2023pagedattention, qin2023toolllm]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Sort failures into kinds, where each kind gives a different payoff when you retry it. A
  *retry* means sending the same request again after it failed. You will compute the
  *expected value* of a retry for each kind — the average gain you get from it, minus what
  it costs.
- Explain why a *uniform retry policy* (one rule, "retry everything the same number of
  times") spends its budget in the opposite way to where the budget helps. You will also
  see why this comes from the structure of the problem, not from a badly tuned setting.
- Work out how good a *verifier* must be before it is worth retrying an answer that is
  wrong but sounds confident. A verifier is a checker that looks at an answer and says
  whether it seems right.
- Compute how much traffic a *semantic circuit breaker* must sample to catch a drop in
  answer quality within a chosen number of hours. A circuit breaker is a switch that stops
  sending traffic to something that is failing. "Semantic" means it watches whether the
  answers are *correct*, not just whether they arrived.
- Put a price on that tool and compare it with the damage you allow if your breaker only
  watches *availability* (whether the service answered at all).

## 2. Why This Matters

{{ch:sd-architecture}} looked at the classic tools for keeping a system running when parts
of it fail. It found that retry kept only **9%** of its usefulness, and circuit breakers
only **12%**, once three special properties of model-based systems were taken into
account. Both fell for the same reason. When you retry a model, you get a fresh sample,
not a second attempt at the same thing. And a breaker cannot trip on an error rate that
nobody measures.

Those numbers are correct, but they are too rough to act on. "Retries do not work" is not
a policy. A team that hears it will do one of two things. It will keep all the retries it
already has, or it will remove them all. Both choices are wrong.

{{sec:9-practical-example}} sorts failures into kinds. It finds that the value of a retry
differs between kinds by more than an *order of magnitude* (a factor of ten). A retry on a
passing infrastructure failure is worth **20.12**. A retry on a systematic semantic failure
— a wrong answer the model will give every time — is worth **-0.04**, so it loses money
({{eq:retry-value-depends-on-failure-kind}}). Even more useful, the section finds that a
uniform policy of three retries spends **65%** of its budget on the two kinds that return
the least. And the reason is built into the problem. The kinds that retries cannot fix are
exactly the kinds that keep failing. So they use up the full allowance every single time
({{eq:uniform-retry-inverts-its-budget}}).

The second half of the chapter asks what it would take to build a breaker that *can* see
semantic failure. The answer is a stream of sampled answers that something reviews. The
surprise is the price. To catch a realistic drop in quality within **17.5 hours**, you need
to review **210** answers a day on a service handling 42,000 requests a day
({{eq:semantic-breaker-is-affordable}}). In plain words: a small, steady amount of checking
buys you a warning system you did not have before.

## 3. Prerequisites

You need two results from {{ch:sd-architecture}}: {{eq:three-properties-break-the-stack}}
and {{eq:semantic-failure-has-no-instrument}}. The first says that three properties of
models break the usual reliability tools. The second says that nothing in a normal system
measures wrong answers. This chapter is the practical answer to both.

{{eq:retry-needs-a-verifier}} from {{ch:ag-recovery}} said that a retry on a model needs a
checker to be useful. Here you turn that into numbers. The need for a verifier turns out to
have a threshold. Below that threshold the retry loses value, no matter how good the
verifier's *recall* is. (Recall is the share of real failures that the verifier catches.)

{{eq:hedging-beats-optimising-dependencies}} from {{ch:sd-retrieval-agents}} is the
speed-focused cousin of this chapter's retry discussion. A *hedge* is a retry you send
before the first attempt has even failed, to get whichever answer comes back first.

It helps if you know a little about *two-proportion hypothesis testing* for
{{sec:6-mathematical-foundation}}. That is a standard statistics test for whether two
percentages really differ or only differ by chance. You do not need to know it already.

## 4. Intuitive Explanation

Start with why the standard advice fails. "Retry with exponential backoff" is one of the
most reliable pieces of engineering advice ever written. *Exponential backoff* means you
wait a little before the first retry, then twice as long before the next, and so on. The
advice rests on one assumption. It assumes a failure is a *thing that happened to the
request*, not a *property of the request*. Network blips, overloaded servers, short-lived
competition for resources — these go away by themselves, and trying again works.

A model produces failures that are a property of the request. Ask it something it gets
wrong, and asking again is a fresh draw from a *distribution* — a spread of possible
answers — centred on the same wrong place. Sometimes you get lucky. Mostly you pay for
another call and get the same failure for the same reason. Think of asking a friend a
maths question they misunderstand. Asking again, in the same words, usually gets the same
wrong answer.

But — and this is where "retries do not work" goes wrong — your system has both kinds of
failure in it, mixed together. The upstream service really does return a 503 ("service
unavailable") sometimes. The *rate limiter*, which caps how many requests you may send,
really does say 429 ("too many requests"). Those failures are *transient* (short-lived),
and retrying them works beautifully. It is only the model-shaped failures where retrying
is pointless.

So the question is not *how many retries* but *which failures*. And here is the part that
makes a uniform policy actively harmful, not just a little below the best.

Imagine a hundred failures. Some "will succeed on retry". The rest "will never succeed".
You retry everything three times. The fixable ones succeed on the first or second retry,
and then stop using your budget. The hopeless ones fail, fail, and fail again. They use
the full three attempts, every single time.

**The failures that cannot be fixed consume the most budget precisely because they
cannot be fixed.** So a uniform retry policy spends most of its money on the cases where
money achieves nothing. This is not a mistake in the settings. It is simply what "retry
until success or until you run out" does when the chance of success varies between cases.
It is like a teacher who gives extra time to whoever has not finished yet. The students
who are stuck on an impossible question get all the extra time, and it does not help them.

The fix is a *classifier* — something that sorts each failure into its kind — and it is
much cheaper than it sounds. You do not need a model to tell a 503 from a 429, from a
failure to match the expected data format, from a verifier rejection. That is a `switch`
statement over information the system already has and currently throws away.

The second half of the chapter is about circuit breakers. It starts from an annoying fact.
A breaker watches an error rate. Semantic failure does not show up in any error rate,
because it returns a perfectly good 200 ("OK"). The service answered; the answer was just
wrong.

The only way to see this kind of failure is to look at some answers. Take a sample — a
small share — of the answers, have something judge them, and watch the judged error rate.
When it jumps, trip the breaker.

The obvious objection is cost. Reviewing answers is expensive, and reviewing enough of
them to be confident sounds far too expensive. That objection turns out to be wrong, and
for a specific reason: **detection difficulty scales with the square of the effect
size.** The *effect size* here is how much the error rate changed. A drop in quality that
doubles your error rate is enormously easier to catch than one that nudges it up a little.
And the drops worth tripping on are the big ones. In plain words: big problems are loud,
so you only need to listen briefly to hear them.

## 5. Formal Explanation

Now the same ideas with symbols. Split failures into kinds $k$. Each kind has a share
$\pi_k$ of all failures, a chance $p_k$ that a retry succeeds, and a chance $\eta_k$ that a
retry does harm. Every call costs $\kappa$. Let $\Lambda$ be the cost of a failure that
nobody fixes.

Take a kind of failure that the system can *see* has failed. The expected value of one
retry is

$$ V_k \;=\; p_k\Lambda \;-\; \kappa $$ (eq:retry-value-depends-on-failure-kind)

In plain words: with some chance you save the cost of a failure, and you always pay for
one more call. The retry is worth doing when the first part is bigger than the second.

Now take a kind the system cannot see — an answer that is wrong but confident and comes
back with a 200. A retry happens only when a verifier with recall $\tau$ flags the answer.
And the retry may replace a good answer with a bad one:

$$ V_{\text{wrong}} \;=\; \tau\bigl(p\Lambda - \eta\Lambda - \kappa\bigr) $$

This is positive only when $p > \eta + \kappa/\Lambda$. **The verifier does not merely
enable the retry; the retry must be net-positive before recall is applied.** No level of
recall can rescue a kind where the harm is bigger than the benefit. In plain words: a
better checker only lets you do the retry more often. If each retry is a bad bet, doing it
more often just loses more.

Now the budget. Suppose a uniform policy allows $n$ retries. The expected number of
retries used up by kind $k$ is

$$ R_k \;=\; \pi_k \sum_{i=0}^{n-1}(1 - p_k)^i \;=\; \pi_k\,\frac{1 - (1-p_k)^n}{p_k} $$

Each term in the sum is the chance that the failure is still unfixed before the next try.
The value returned is $\pi_k\bigl(1 - (1-p_k)^n\bigr)\Lambda - R_k$. The share of the
budget used by kind $k$ is $R_k / \sum_j R_j$. Since
$\sum_{i<n}(1-p_k)^i$ is **decreasing in $p_k$** (the harder a kind is to fix, the more
tries it eats), we get

$$ \frac{\partial}{\partial p_k}\left(\text{budget share of } k\right) \;<\; 0 \quad\text{while}\quad \frac{\partial V_k}{\partial p_k} \;>\; 0 $$ (eq:uniform-retry-inverts-its-budget)

**Budget share and value per retry move in opposite directions in $p_k$.** As a kind gets
easier to fix, it takes a smaller share of the budget but returns more per retry. That is
the formal statement of the harm: the policy spends the most where it returns the least,
and this holds all the way along.

Now the breaker. Let the semantic error rate move from $e_0$ to $e_1$. You want to detect
the move at confidence $z$ (a number from statistics; a bigger value means more sure) using a
two-proportion test. That needs roughly

$$ n \;=\; \frac{z^2\,\cdot 2\bar{e}(1 - \bar{e})}{(e_1 - e_0)^2}, \qquad \bar{e} = \frac{e_0 + e_1}{2} $$

samples. Notice the gap between the two error rates is squared on the bottom. Suppose you
sample a share $s$ of traffic that arrives at rate $T$. Then detection takes $n/(sT)$, and
the damage done during that time is

$$ D \;=\; T\cdot\frac{n}{sT}\cdot(e_1 - e_0)\cdot\Lambda \;=\; \frac{n(e_1-e_0)\Lambda}{s} $$ (eq:detection-time-sets-the-blast-radius)

In words: traffic per unit time, times how long you take to notice, times the extra error
rate, times the cost of each error. The *blast radius* is this damage — how far the harm
spreads before you react.

If you put in the formula for $n$, you get $D \propto 1/\bigl(s(e_1 - e_0)\bigr)$.
**Damage falls linearly in the effect size.** So large drops in quality are both easier to
detect and cost less for each hour of delay in detecting them.

## 6. Mathematical Foundation

How much should you sample? You balance a steady cost against a cost that only arrives
now and then. Each reviewed sample costs $\rho$, so the yearly review bill is
$365\,sT\rho$. If you expect $\lambda_r$ quality drops (regressions) per year, the
expected yearly damage is $\lambda_r D$. The total yearly cost is

$$ C(s) \;=\; 365\,sT\rho \;+\; \lambda_r\,\frac{n(e_1 - e_0)\Lambda}{s} $$

The first term grows as you sample more. The second shrinks as you sample more. The
curve is *convex* in $s$ — shaped like a bowl — and its lowest point is at

$$ s^\star \;=\; \sqrt{\frac{\lambda_r\,n\,(e_1 - e_0)\,\Lambda}{365\,T\rho}} $$ (eq:semantic-breaker-is-affordable)

The square root is what makes this affordable. The best sampling rate $s^\star$ grows
with the *square root* of the ratio of damage to review cost. So if you get either number
wrong by a factor of ten, the best sampling rate moves by only about a factor of three
(since the square root of ten is about 3.2). The decision holds up even when the
estimates are rough — and these are exactly the estimates teams are least sure about.

If you put in $n$ from {{sec:5-formal-explanation}}, you get
$s^\star \propto 1/\sqrt{e_1 - e_0}$. **Larger regressions need less sampling**, not more.
{{sec:9-practical-example}} finds $s^\star = 0.5\%$, which is 210 reviews a day. At a tenth
of that rate, the total yearly cost is **4.0×** higher.

The lopsidedness is worth saying plainly. Sampling too little is expensive, but the cost
does not show up on the sampling line of the budget. Sampling too much is expensive in a
way that does show up there. That is the same accounting trap as
{{eq:cache-threshold-is-an-error-cost-decision}}. It produces the same steady pull toward
the answer that looks cheap but is wrong. In plain words: people cut the cost they can see
and pay a bigger cost they cannot see.

## 7. Internal Mechanics

**What a failure classifier actually needs.** The kinds that matter can be told apart
using information already flowing back with the response. You need five facts. What class
of HTTP status came back (2xx, 4xx, 5xx)? Did the output *parse* — could the program read
it at all? Did it match the *schema*, the expected shape of the data? Did a verifier reject
it? And did the same *request signature* (the same kind of request) fail recently? Only
the last one takes real work. It is what separates *systematic* semantic failure from
*recoverable* semantic failure. A request that failed the same way twice will fail the same
way a third time.

**Backoff is the wrong dimension for semantic failures.** Exponential backoff exists
because short-lived failures go along with high load, and waiting lets the load die down.
A semantic failure has nothing to do with load. So waiting before you resample achieves
nothing except making the user wait. For semantic retries, the useful change is in the
*request* itself. You might use a different *temperature* (the setting that controls how
random the model's output is), a reworded prompt, or extra retrieved context. That is a
different operation from a retry. It deserves a different name in the code.

**Idempotence is a precondition, not a detail.** An operation is *idempotent* if doing it
twice has the same effect as doing it once. A retry that reaches a tool with *side
effects* (actions in the outside world) carries out those side effects again. For tools
that only read data, this does not matter. For anything that writes, sends or charges, the
retry must carry an *idempotency key* — a unique ID the tool uses to spot and ignore
repeats. Otherwise your retry policy is really a duplication policy. Picture a payment
that gets retried and charges the customer twice. This matters more in agent systems than
in ordinary ones. There, the retry decision is often made several layers above the side
effect -- an orchestrator (the part that plans the steps) retries a step, the step calls a
tool again, and the tool has no idea it is a repeat. The honest rule is this: a tool
without idempotency support cannot be retried. The classifier should treat it as a
zero-retry kind, whatever kind of failure happened.

**Where the retry decision belongs.** Suppose you retry inside the tool client, inside the
orchestrator and inside the HTTP library, all at once. The retry counts multiply, and
nobody chose the result. Three layers each allowing three attempts is twenty-seven calls.
This is a common and expensive setup mistake. You cannot see it by looking at any one
layer's settings. Retries should be allowed at exactly one layer, and switched off on
purpose in the others -- a point for code review rather than for the architecture, but one
worth writing down.

**Retries interact with the queue.** {{ch:sd-async}} showed that waiting time grows with
the *second moment* of service time — roughly, with how spread out the service times are,
not just their average. Retries add extra weight to the slow tail of that spread exactly
during incidents. So a retry policy is also a capacity policy. One with no budget makes
things worse exactly when capacity is short. {{cite:kwon2023pagedattention}}'s *continuous
batching* (serving many requests together in one running batch) makes this sharper.
Retried requests join the running batch and slow down every request sharing it.

**Correlated failures break the retry model.** {{cite:cemri2025mast}}'s list of failure
types shows that failures in multi-agent systems come in clusters. When failures are
*correlated* (linked, so they happen together), the per-kind $p_k$ you measured on normal
traffic overstates $p_k$ during an incident: the real chance is lower. Retries are least likely to succeed exactly when
the most of them are being sent.

**Trip and recovery semantics for a semantic breaker.** A breaker that trips on a semantic
signal must have somewhere to fall back *to*. And the fallback needs its own known error
rate. Falling back to a smaller model, a cached answer or a polite refusal are all
reasonable. Falling back to "return the answer anyway" makes the breaker decoration only.
To close the breaker again, you should need a fresh sample that shows quality is back above
the threshold, not a timer. The problem that tripped it does not fix itself with time.

**Tool-level breakers.** {{cite:qin2023toolllm}}'s large collections of tools make a
breaker per tool both practical and necessary. One broken tool should not bring down an
agent that has other options. And the agent should be told the tool is unavailable, rather
than finding out by failing.

## 8. Implementation

The first listing sorts failures into kinds and measures where a uniform retry budget
really goes.

```python {tier=A name=cb1}
"""A blanket retry policy spends most of its budget where retries cannot help.

ch:sd-architecture found retry surviving at 9% under the three properties, and
ch:ag-recovery established why: a retry against a model is a fresh sample, not a
second attempt at the same computation.

But "retries do not work" is too coarse to act on. Failures come in kinds, and retries
have a different expected value for each. This listing separates them and finds where
a fixed retry budget actually goes (eq:retry-value-depends-on-failure-kind).

The result is that a uniform retry policy spends most of its budget on the two
categories where retrying is worthless or harmful, and the fix is a classifier, not a
smaller retry count.
"""
# Failure kinds. (label, share of all failures, P(a retry succeeds),
#                 P(a retry replaces a GOOD answer with a bad one), cost multiple)
KINDS = [
    ("transient infrastructure", 0.31, 0.88, 0.00, 1.0),
    ("rate limited upstream",    0.14, 0.72, 0.00, 1.0),
    ("semantic, recoverable",    0.22, 0.34, 0.00, 1.0),
    ("semantic, systematic",     0.19, 0.04, 0.00, 1.0),
    ("wrong but confident",      0.14, 0.31, 0.18, 1.0),
]
BASE_FAIL = 0.11        # share of requests that fail somehow
CALL_COST = 1.0
ERROR_COST = 24.0       # what an unrecovered failure costs
MAX_RETRIES = 3


def expected_value(kind, verifier_recall):
    """Net value of retrying one failure of this kind, once.

    Retrying costs a call. It may fix the failure, worth ERROR_COST. For the
    'wrong but confident' kind, the system does not KNOW it failed -- so a retry
    only happens if a verifier flags it, and an unflagged retry can also make a
    good answer worse.
    """
    label, share, p_fix, p_harm, cm = kind
    if label == "wrong but confident":
        # Only flagged cases get retried at all.
        p_retry = verifier_recall
        gain = p_retry * p_fix * ERROR_COST
        loss = p_retry * p_harm * ERROR_COST + p_retry * CALL_COST * cm
        return gain - loss
    return p_fix * ERROR_COST - CALL_COST * cm


print("Five kinds of failure, and what a retry does to each.")
print()
print(f"{'failure kind':>27}{'share':>9}{'retry fixes':>13}"
      f"{'retry harms':>13}")
print("-" * 62)
for k in KINDS:
    print(f"{k[0]:>27}{k[1]:>9.0%}{k[2]:>13.0%}{k[3]:>13.0%}")

print()
print()
print("Net value of one retry, per failure, with a verifier of the stated recall.")
print("An unrecovered failure costs %.0f; a call costs %.0f." % (ERROR_COST,
                                                                CALL_COST))
print()
for vr in (0.0, 0.5, 0.9):
    print(f"verifier recall {vr:.0%}:")
    print(f"{'failure kind':>27}{'net value':>12}{'verdict':>20}")
    print("  " + "-" * 57)
    for k in KINDS:
        ev = expected_value(k, vr)
        verdict = ("never retried" if ev == 0.0 else
                   "worth retrying" if ev > 1.0 else
                   "marginal" if ev > 0 else "actively harmful")
        print(f"{k[0]:>27}{ev:>12.2f}{verdict:>20}")
    print()

print()
print("Now a fixed retry budget under a uniform policy: retry everything that")
print("reports failure, up to %d times." % MAX_RETRIES)
print()
print(f"{'failure kind':>27}{'share of retries':>18}{'value returned':>17}"
      f"{'per retry':>12}")
print("-" * 76)
# Under a uniform policy, only kinds the system KNOWS failed get retried.
KNOWN = [k for k in KINDS if k[0] != "wrong but confident"]
known_mass = sum(k[1] for k in KNOWN)
uniform = {}
total_retries = 0.0
total_value = 0.0
for k in KINDS:
    if k[0] == "wrong but confident":
        share_of_retries = 0.0
        val = 0.0
        retries = 0.0
    else:
        # Expected retries spent on this kind before success or exhaustion.
        p = k[2]
        retries = sum((1 - p) ** i for i in range(MAX_RETRIES))
        share_of_retries = k[1] * retries
        val = k[1] * (1 - (1 - p) ** MAX_RETRIES) * ERROR_COST - share_of_retries
    uniform[k[0]] = (share_of_retries, val)
    total_retries += share_of_retries
    total_value += val

for k in KINDS:
    sr, val = uniform[k[0]]
    frac = sr / total_retries if total_retries else 0.0
    per = val / sr if sr else 0.0
    print(f"{k[0]:>27}{frac:>18.0%}{val:>17.2f}{per:>12.2f}")

print("-" * 76)
print(f"{'TOTAL':>27}{1.0:>18.0%}{total_value:>17.2f}"
      f"{total_value / total_retries:>12.2f}")

print()
print()
print("Where that budget goes, ranked. The categories are not equally worth")
print("spending on, and the policy does not know that.")
print()
rank = sorted([k for k in KINDS if uniform[k[0]][0] > 0],
              key=lambda k: -(uniform[k[0]][1] / uniform[k[0]][0]))
print(f"{'rank':>6}{'failure kind':>27}{'budget share':>15}{'value per retry':>18}")
print("-" * 66)
for i, k in enumerate(rank, 1):
    sr, val = uniform[k[0]]
    print(f"{i:>6}{k[0]:>27}{sr / total_retries:>15.0%}{val / sr:>18.2f}")

print()
print()
print("A classified policy: retry only the kinds where it pays, and stop after")
print("the retry count that kind actually warrants.")
print()
print(f"{'failure kind':>27}{'retries allowed':>17}{'budget share':>15}"
      f"{'value':>10}")
print("-" * 69)
POLICY = {
    "transient infrastructure": 3,
    "rate limited upstream":    3,
    "semantic, recoverable":    1,
    "semantic, systematic":     0,
    "wrong but confident":      0,
}
c_retries = 0.0
c_value = 0.0
cls = {}
for k in KINDS:
    n = POLICY[k[0]]
    if n == 0:
        cls[k[0]] = (0.0, 0.0)
        continue
    p = k[2]
    retries = sum((1 - p) ** i for i in range(n))
    sr = k[1] * retries
    val = k[1] * (1 - (1 - p) ** n) * ERROR_COST - sr
    cls[k[0]] = (sr, val)
    c_retries += sr
    c_value += val
for k in KINDS:
    sr, val = cls[k[0]]
    frac = sr / c_retries if c_retries else 0.0
    print(f"{k[0]:>27}{POLICY[k[0]]:>17}{frac:>15.0%}{val:>10.2f}")
print("-" * 69)
print(f"{'TOTAL':>27}{'':>17}{1.0:>15.0%}{c_value:>10.2f}")

print()
print()
print("The two policies compared.")
print()
print(f"{'policy':>22}{'retries spent':>16}{'value returned':>17}"
      f"{'value per retry':>18}")
print("-" * 73)
print(f"{'uniform, 3 retries':>22}{total_retries:>16.3f}{total_value:>17.2f}"
      f"{total_value / total_retries:>18.2f}")
print(f"{'classified':>22}{c_retries:>16.3f}{c_value:>17.2f}"
      f"{c_value / c_retries:>18.2f}")

print(f"""
The per-kind value table is the argument for classifying at all. A transient
infrastructure failure is worth {expected_value(KINDS[0], 0.0):.2f} to retry; a
systematic semantic failure is worth {expected_value(KINDS[3], 0.0):.2f}, which is
negative -- you pay for a call that reproduces the same failure for the same reason.

The `wrong but confident` row is the one ch:sd-architecture said had no instrument,
and its value depends entirely on the verifier. With no verifier it is worth
{expected_value(KINDS[4], 0.0):.2f} -- exactly zero, because nothing flags it and no
retry ever happens. With a {0.9:.0%}-recall verifier it is worth
{expected_value(KINDS[4], 0.9):.2f}.

Note how much of the theoretical value the harm term eats. A flagged retry on this
kind fixes the answer {KINDS[4][2]:.0%} of the time and makes a good answer bad
{KINDS[4][3]:.0%} of the time, so the gross gain of
{KINDS[4][2] * ERROR_COST:.2f} nets down to
{KINDS[4][2] * ERROR_COST - KINDS[4][3] * ERROR_COST - CALL_COST:.2f} per flagged
case before recall is applied. That is eq:retry-needs-a-verifier's requirement made
quantitative: **the verifier does not merely enable the retry, it has to be good
enough to outrun the harm the retry can do** -- and if the harm rate reached
{KINDS[4][2] - CALL_COST / ERROR_COST:.0%} the whole category would be negative at
any recall.

The budget table is the finding. Under a uniform three-retry policy,
{uniform['semantic, systematic'][0] / total_retries:.0%} of all retries are spent on
systematic semantic failures, returning
{uniform['semantic, systematic'][1] / uniform['semantic, systematic'][0]:.2f} per
retry (eq:retry-value-depends-on-failure-kind). Another
{uniform['semantic, recoverable'][0] / total_retries:.0%} goes to recoverable semantic
failures at {uniform['semantic, recoverable'][1] / uniform['semantic, recoverable'][0]:.2f}
per retry.

Together **{(uniform['semantic, systematic'][0] + uniform['semantic, recoverable'][0]) / total_retries:.0%}
of the retry budget goes to the two categories that return least**, and it goes there
for a structural reason: the kinds that retries cannot fix are precisely the kinds
that keep failing, so they consume the full retry allowance every time while the
recoverable ones succeed on the first attempt and stop consuming it.

**A uniform retry policy allocates its budget in inverse proportion to where the
budget is useful.** That is not a tuning error, it is what "retry until success or
exhaustion" does when success probability varies by kind.

The classified policy fixes it by asking what kind of failure this is before
retrying. It spends {c_retries:.3f} retries against the uniform policy's
{total_retries:.3f} -- **{1 - c_retries / total_retries:.0%} fewer** -- and returns
{c_value:.2f} against {total_value:.2f}, which is
{c_value / total_value:.0%} of the value for
{c_retries / total_retries:.0%} of the calls.

Per retry the improvement is {total_value / total_retries:.2f} to
{c_value / c_retries:.2f}, a factor of
{(c_value / c_retries) / (total_value / total_retries):.1f}.

The practical requirement this creates is a failure classifier, and it is a much
smaller ask than it sounds. Distinguishing "the upstream returned 503" from "the
upstream returned 429" from "the model produced output that failed schema validation"
from "the model produced valid output that the verifier rejected" needs no machine
learning at all -- it is a switch statement over things the system already knows.
**The information required to allocate retries well is almost always already present
and almost never used**, because the retry decision is made by a library that was
written before the failure taxonomy existed.""")
```

## 9. Practical Example

Here are five kinds of failure, and what a retry does to each:

```
               failure kind    share  retry fixes  retry harms
--------------------------------------------------------------
   transient infrastructure      31%          88%           0%
      rate limited upstream      14%          72%           0%
      semantic, recoverable      22%          34%           0%
       semantic, systematic      19%           4%           0%
        wrong but confident      14%          31%          18%
```

Here is the net value of one retry, with a verifier that has 90% recall (it catches 90% of
real failures):

```
               failure kind   net value             verdict
  ---------------------------------------------------------
   transient infrastructure       20.12      worth retrying
      rate limited upstream       16.28      worth retrying
      semantic, recoverable        7.16      worth retrying
       semantic, systematic       -0.04    actively harmful
        wrong but confident        1.91      worth retrying
```

Retrying a transient failure is worth **20.12**. Retrying a systematic semantic failure is
worth **-0.04** ({{eq:retry-value-depends-on-failure-kind}}). In plain words: the first is a
great deal, and the second is a small, steady loss.

The `wrong but confident` row depends entirely on the verifier. With no verifier it is
**0.00**. Nothing flags the answer, so no retry happens. With 90% recall it is **1.91**.
Notice how much the harm term eats. A flagged retry fixes the answer 31% of the time and
harms a good answer 18% of the time. So a gross gain of 7.44 shrinks to 2.12 for each
flagged case, before recall is applied. If the harm rate reached **27%**, this kind would
lose value at any recall.

Now look at where a uniform three-retry budget goes:

```
               failure kind  share of retries   value returned   per retry
----------------------------------------------------------------------------
   transient infrastructure               23%             7.08       20.12
      rate limited upstream               12%             3.10       16.28
      semantic, recoverable               30%             3.30        7.16
       semantic, systematic               35%            -0.02       -0.04
        wrong but confident                0%             0.00        0.00
----------------------------------------------------------------------------
                      TOTAL              100%            13.45        8.68
```

**35%** of all retries go to systematic semantic failures, which return **-0.04** each.
Add the recoverable semantic failures, and **65%** of the budget goes to the two kinds
that return the least ({{eq:uniform-retry-inverts-its-budget}}).

The reason is structural. Kinds that retries cannot fix keep failing, so they use the full
allowance every time. Fixable kinds succeed early and stop using it. **A uniform retry
policy allocates its budget in inverse proportion to where the budget is useful.** That
is: the less a retry helps a kind, the more retries that kind gets.

```mermaid {#fig:retrybudget caption="Retry budget flows toward low-success failure kinds because low success means full allowance consumption. Classification redirects it."}
flowchart TD
  A["failure"] --> B{"classify"}
  B -->|"transient / 429"| C["retry up to 3<br/>value 20.12 per retry"]
  B -->|"semantic, recoverable"| D["retry once<br/>value 7.16"]
  B -->|"semantic, systematic"| E["do not retry<br/>value -0.04"]
  B -->|"wrong but confident"| F["verifier decides<br/>value 1.91 at 90% recall"]
```

Now classify first:

```
                policy   retries spent   value returned   value per retry
-------------------------------------------------------------------------
    uniform, 3 retries           1.550            13.45              8.68
            classified           0.762            11.75             15.42
```

The classified policy gets **87%** of the value for **49%** of the calls. Value per retry
rises from **8.68** to **15.42**, a factor of **1.8**. In plain words: you give up a little
value and save about half the calls, so each call you do make is worth nearly twice as
much.

The second listing asks what a breaker that can see semantic failure would cost.

```python {tier=A name=cb2}
"""A circuit breaker cannot trip on an error rate nobody measures.

ch:sd-architecture found circuit breakers surviving at 12%, because a breaker trips
on observable errors and semantic failure returns 200 OK. This listing asks the
follow-up question: what would it take to build a breaker that CAN see semantic
failure, and is it affordable?

The mechanism is sampling. Review a share of answers, watch the measured error rate,
and trip when it shifts. Detection time then falls with the sample rate and with the
square of the effect size (eq:detection-time-sets-the-blast-radius), and the damage a
regression does is traffic multiplied by that time.

The result is that the sample rate needed to catch a real regression quickly is far
lower than intuition suggests, and the reason teams do not have this instrument is
not that it is expensive.
"""
import math

TRAFFIC = 42000.0        # requests per day
BASE_ERR = 0.04          # semantic error rate before the regression
REVIEW_COST = 0.85       # cost of reviewing one sampled answer
ERROR_COST = 24.0        # cost of one wrong answer reaching a user
Z = 2.58                 # ~99% confidence, to avoid tripping on noise


def samples_needed(e0, e1):
    """Sampled answers required to distinguish e1 from e0 at Z confidence."""
    if e1 <= e0:
        return float("inf")
    ebar = (e0 + e1) / 2.0
    return (Z * Z * 2.0 * ebar * (1.0 - ebar)) / ((e1 - e0) ** 2)


def detect_hours(e1, rate):
    """Hours to detect a shift to e1, sampling `rate` of traffic."""
    n = samples_needed(BASE_ERR, e1)
    per_hour = TRAFFIC * rate / 24.0
    if per_hour <= 0:
        return float("inf")
    return n / per_hour


def damage(e1, hours):
    """Cost of the extra wrong answers served during the detection window."""
    return TRAFFIC * (hours / 24.0) * (e1 - BASE_ERR) * ERROR_COST


print("A service at %.0f requests/day with a %.0f%% semantic error rate."
      % (TRAFFIC, BASE_ERR * 100))
print("A regression raises that rate. How long until a sampled monitor notices?")
print()
SHIFTS = [0.06, 0.08, 0.12, 0.20, 0.35]
print(f"{'new error rate':>16}{'effect size':>13}{'samples needed':>17}"
      f"{'reviews/day at 1%':>20}")
print("-" * 66)
need = {}
for e1 in SHIFTS:
    n = samples_needed(BASE_ERR, e1)
    need[e1] = n
    print(f"{e1:>16.0%}{e1 - BASE_ERR:>13.0%}{n:>17.0f}"
          f"{TRAFFIC * 0.01:>20.0f}")

print()
print()
print("Detection time by sample rate. The column that matters is how long a")
print("regression runs before anything notices.")
print()
RATES = [0.001, 0.005, 0.02, 0.05, 0.15]
print(f"{'new error rate':>16}" + "".join(f"{r:>13.1%}" for r in RATES))
print("-" * 81)
grid = {}
for e1 in SHIFTS:
    row = [detect_hours(e1, r) for r in RATES]
    grid[e1] = row
    cells = "".join((f"{h:>12.1f}h" if h < 1000 else f"{'--':>13}") for h in row)
    print(f"{e1:>16.0%}{cells}")

print()
print()
print("What that detection window costs, in wrong answers reaching users.")
print()
print(f"{'new error rate':>16}" + "".join(f"{r:>13.1%}" for r in RATES))
print("-" * 81)
dmg = {}
for e1 in SHIFTS:
    row = [damage(e1, h) for h in grid[e1]]
    dmg[e1] = row
    cells = "".join((f"{d:>13.0f}" if d < 1e7 else f"{'--':>13}") for d in row)
    print(f"{e1:>16.0%}{cells}")

print()
print()
print("The trade. Sampling costs money every day; detection lag costs money only")
print("when a regression happens. Assume one regression a quarter.")
print()
REGRESSIONS_PER_YEAR = 4.0
TARGET = 0.12          # the regression size worth designing for
print(f"{'sample rate':>13}{'reviews/day':>14}{'review cost/yr':>17}"
      f"{'detect':>10}{'damage/yr':>13}{'total/yr':>12}")
print("-" * 79)
best = None
totals = {}
for r in RATES:
    reviews = TRAFFIC * r
    rc = reviews * REVIEW_COST * 365.0
    h = detect_hours(TARGET, r)
    d = damage(TARGET, h) * REGRESSIONS_PER_YEAR
    tot = rc + d
    totals[r] = (reviews, rc, h, d, tot)
    if best is None or tot < totals[best][4]:
        best = r
    print(f"{r:>13.1%}{reviews:>14.0f}{rc:>17.0f}{h:>9.1f}h{d:>13.0f}"
          f"{tot:>12.0f}")

print()
print(f"cheapest: {best:.1%} sampling, {totals[best][4]:.0f} per year total")

print()
print()
print("And the comparison that matters: what an availability-only breaker does.")
print()
print(f"{'breaker':>28}{'detects semantic':>19}{'detect time':>14}"
      f"{'damage/yr':>13}")
print("-" * 74)
print(f"{'availability / status code':>28}{'no':>19}{'never':>14}"
      f"{damage(TARGET, 24.0 * 90) * REGRESSIONS_PER_YEAR:>13.0f}")
for r in (0.005, 0.02):
    h = detect_hours(TARGET, r)
    print(f"{('sampled semantic at %.1f%%' % (r * 100)):>28}{'yes':>19}"
          f"{h:>13.1f}h{damage(TARGET, h) * REGRESSIONS_PER_YEAR:>13.0f}")

print(f"""
The samples-needed column is the first surprise. Detecting a shift from
{BASE_ERR:.0%} to {0.12:.0%} takes {need[0.12]:.0f} reviewed answers -- not
thousands, and not a share of traffic. It is an absolute count, and it is small.

That is because detection scales with the SQUARE of the effect size. A shift to
{0.06:.0%} -- an effect of two points -- needs {need[0.06]:.0f} samples. A shift to
{0.20:.0%} needs {need[0.2]:.0f}. **Big regressions, which are the ones that matter,
are cheap to detect** (eq:detection-time-sets-the-blast-radius), and the expensive
case is distinguishing small drifts that may not be worth tripping on anyway.

The detection grid turns that into wall-clock time. At {0.005:.1%} sampling -- one
answer in two hundred -- a shift to {0.12:.0%} is caught in
{grid[0.12][1]:.1f} hours. At {0.02:.0%} it is caught in {grid[0.12][2]:.1f} hours.

Those are hours, on a service doing {TRAFFIC:.0f} requests a day, for a review budget
of {TRAFFIC * 0.005:.0f} to {TRAFFIC * 0.02:.0f} answers a day.

The cost table prices the whole design. The cheapest configuration is
**{best:.1%} sampling** at {totals[best][4]:.0f} a year all-in -- {totals[best][1]:.0f}
in review cost and {totals[best][3]:.0f} in damage from the four regressions it
catches slightly late.

Sampling less is not cheaper. At {0.001:.1%} the review bill falls to
{totals[0.001][1]:.0f} but detection takes {totals[0.001][2]:.1f} hours and damage
rises to {totals[0.001][3]:.0f} -- a total of {totals[0.001][4]:.0f}, or
{totals[0.001][4] / totals[best][4]:.1f} times the optimum. **Under-sampling is a
false economy in the same shape as ch:sd-routing-caching's over-caching**: the saving
is visible on one line and the cost lands on another.

The last table is the one to take to a design review. An availability breaker never
detects this at all -- the regression returns 200 responses and the breaker has
nothing to trip on -- so the damage runs until a human notices, which the table prices
at a quarter's worth. A sampled semantic breaker at {best:.1%} catches it in
{detect_hours(TARGET, best):.1f} hours.

The ratio between those two damage figures is roughly
{damage(TARGET, 24.0 * 90) / damage(TARGET, detect_hours(TARGET, best)):.0f}
to one, and the instrument that closes it costs
{TRAFFIC * best * REVIEW_COST:.0f} a day.

So the conclusion is narrower and more useful than "you need better observability".
**The second instrument ch:sd-architecture said every model-backed system needs is
affordable at a sampling rate of {best:.1%} -- {TRAFFIC * best:.0f} reviewed answers
a day -- and it is the only thing in the stack that can drive a circuit breaker.**
The reason most systems lack it is not cost. It is that nobody has computed these two
columns and put them next to each other.

One caveat on the mechanism. A breaker driven by sampled review trips on a statistic,
so it inherits every property of the statistic -- including that it will occasionally
trip on noise, and that the Z of {Z:.2f} used here is what keeps that rate low at the
cost of the detection times in the grid. A breaker that trips too readily on a
{TRAFFIC:.0f}-request-a-day service is worse than no breaker, because the response to
a semantic trip is usually to fall back to a degraded mode, and degraded modes have
their own error rates.""")
```

Here is what it takes to detect a shift from a 4% baseline error rate:

```
  new error rate  effect size   samples needed   reviews/day at 1%
------------------------------------------------------------------
              6%           2%             1581                 420
              8%           4%              469                 420
             12%           8%              153                 420
             20%          16%               55                 420
             35%          31%               22                 420
```

To detect a shift to 12% you need **153** reviewed answers. That is a fixed count, not a
share of traffic, and it is a small one. Detection scales with the *square* of the effect
size. So a shift to 20% needs only **55** samples, and a shift to 35% needs only **22**.
**Big regressions, the ones that matter, are cheap to detect**
({{eq:detection-time-sets-the-blast-radius}}).

Here is the same thing in hours, on a service handling 42,000 requests a day:

```
  new error rate         0.1%         0.5%         2.0%         5.0%        15.0%
---------------------------------------------------------------------------------
              6%       903.4h       180.7h        45.2h        18.1h         6.0h
              8%       268.2h        53.6h        13.4h         5.4h         1.8h
             12%        87.5h        17.5h         4.4h         1.7h         0.6h
             20%        31.4h         6.3h         1.6h         0.6h         0.2h
             35%        12.4h         2.5h         0.6h         0.2h         0.1h
```

And here is the full cost trade-off, assuming one regression every quarter (three months):

```
  sample rate   reviews/day   review cost/yr    detect    damage/yr    total/yr
-------------------------------------------------------------------------------
         0.1%            42            13030     87.5h      1175786     1188817
         0.5%           210            65152     17.5h       235157      300310
         2.0%           840           260610      4.4h        58789      319399
         5.0%          2100           651525      1.7h        23516      675041
        15.0%          6300          1954575      0.6h        7839      1962414
```

The best rate is **0.5%** sampling — **210** reviewed answers a day — at **300310** a year
in total. Sample a tenth of that, and the review bill drops to **13030**. But damage rises
to **1175786**, and the total is **4.0×** the best. **Under-sampling is a false economy in
the same shape as {{ch:sd-routing-caching}}'s over-caching.** The saving shows up on one
line of the budget, and the cost lands on another. It is like skipping a cheap car service
and then paying for a new engine.

Compare this with a breaker that only watches availability:

```
                     breaker   detects semantic   detect time    damage/yr
--------------------------------------------------------------------------
  availability / status code                 no         never      2903040
   sampled semantic at 0.5%                 yes         17.5h       235157
   sampled semantic at 2.0%                 yes          4.4h        58789
```

An availability breaker never detects this problem. The regression returns 200, so there
is nothing to trip on. The damage runs on until a human notices. The tool that closes a
**123:1** damage gap costs **178** a day ({{eq:semantic-breaker-is-affordable}}). In plain
words: for every 1 unit of damage the semantic breaker lets through, the availability
breaker lets through 123.

## 10. Production Considerations

Classify before you retry. The information is already in the response, and the
classifier is a `switch` statement. The win is **1.8×** the value per retry, with half the
calls.

Set a retry count for each kind, not one global count. Three for transient failures, one
for recoverable semantic failures, zero for systematic ones. Make "systematic" mean "this
request signature already failed this way".

Give retries a global budget, as a share of normal load. When the system is overloaded,
drop retries before you drop new requests. Without a cap, retries pile up exactly when
capacity is short. That is {{ch:sd-retrieval-agents}}'s *hedge storm* failure in a
different costume.

Build the sampled review stream. At **0.5%** of a 42,000-request service, that is 210
answers a day. It is the only tool in the whole system that can drive a semantic breaker.

Give the semantic breaker somewhere to fall back to, with a known error rate. A breaker
whose fallback is "serve it anyway" is decoration only.

To close the breaker, require a fresh sample that is back above the threshold, not a
timer. The problem does not go away on its own.

Measure $p_k$ for each kind from your own incident data instead of guessing. Everything
in {{eq:uniform-retry-inverts-its-budget}} follows from it. And you can get it cheaply from
logs you already keep.

## 11. Common Mistakes

**A single global retry count.** It spends most of the budget where it returns the
least.

**Exponential backoff on semantic failures.** It adds waiting time and changes nothing.
There is no load to let die down.

**Retrying confidently-wrong answers without checking the harm rate.** If
$p > \eta + \kappa/\Lambda$ does not hold, no verifier recall makes it worthwhile.

**Treating a resample as a retry in the code.** They succeed for different reasons and
deserve different names. Otherwise the next engineer will tune them together.

**Assuming a semantic breaker is unaffordable.** In the worked example it is 210 reviews a
day.

**Closing a semantic breaker on a timer.** The failure does not heal itself.

## 12. Failure Modes

**Retry storm during a systematic regression.** Every request fails the same way. Every
one uses the full allowance. Load triples during the incident.

**Verifier-driven retry loop.** A verifier that rejects everything turns retries into an
endless resample. The cap on the retry budget is what stops it.

**Breaker flapping on noise.** If you set the confidence level too loose, the breaker trips
on random sampling noise and keeps switching on and off. Then the fallback's own error rate
becomes the error rate your users get.

**Silent classifier drift.** A new upstream service returns a status code the classifier
does not know. That request falls through to the default retry policy. The uniform
behaviour comes back, without anyone changing the retry settings.

**Sampling bias.** If you review only the requests that are easy to review, you measure
only part of the traffic. The breaker becomes confident about the wrong group of
requests.

**Multiplied retries across layers.** Three layers each allowing three attempts produce
twenty-seven calls, and no single layer's settings show it. The symptom is a jump in load
during incidents that nobody can explain from the settings they can see.

## 13. Alternatives

**No retries at all.** This is reasonable when most failures are semantic. But it is
strictly worse than classifying whenever transient failures exist — which is always.

**Retry with modification rather than resampling.** Change the temperature, add context, or
reword the prompt. This succeeds more often than a plain resample. It is no longer really a
retry, though. It belongs in {{ch:ag-recovery}}'s vocabulary.

**Hedging instead of retrying.** {{eq:hedging-beats-optimising-dependencies}} — send the
duplicate before the first attempt has failed. This fights slowness rather than wrong
answers. It is only affordable where the call is cheap.

**Human review of everything.** No semantic errors reach users, but the cost is far too
high. This is the $s \to 1$ end of the sampling design: you sample everything.

**Proxy signals instead of review.** *Proxy signals* are indirect hints, such as users
retrying, thumbs-down clicks or complaints being escalated. They are cheaper than review
but biased in ways you do not know. They are a reasonable extra signal and a poor
replacement for the breaker's main signal.

## 14. Evaluation

Report the value per retry, for each kind. An overall retry success rate mixes together
the very kinds this chapter exists to separate.

Track retries as a share of normal load, and set an alert on that ratio rather than on the
raw count. Incidents show up here before they show up anywhere else.

Measure the semantic breaker's real detection time. Do it by injecting a known drop in
quality into a *shadow path* (a copy of the traffic that does not reach users). The
formula gives a starting estimate. The measured value also includes the time answers wait
in the review queue, which is usually the bigger part.

Report the sampled semantic error rate next to availability, permanently. This is
{{ch:sd-architecture}}'s second instrument. It needs an owner and a target, not a dashboard
nobody reads.

Check how often requests fall through the classifier to the default branch. Those requests
are running the uniform policy this chapter argues against.

## 15. Advanced Concepts

The model assumes that retries are *independent* — that each try is a fresh coin toss.
That assumption is too hopeful, and it is worth measuring by how much. Suppose a kind's
retry successes are correlated: the same underlying cause decides all the attempts. Then
$1 - (1-p)^n$ badly overstates how many failures you recover. With perfect correlation,
$n$ retries recover exactly $p$ of failures rather than $1 - (1-p)^n$. For
$p = 0.34, n = 3$ that is **34%**, against the model's **71%**. Real behaviour lies
somewhere between. You can measure the correlation from retry logs. Compare how often
retries really recovered with what the independent model predicts.

The breaker's sampling design assumes a *step change*: the error rate jumps suddenly. Real
regressions are sometimes gradual. A retrieval *corpus* (the collection of documents the
system searches) may drift slowly, or a prompt may be edited bit by bit over months. A
two-proportion test against a fixed baseline catches those poorly. A *CUSUM* or
*exponentially weighted* control chart is the right tool for drift. These charts keep a
running total of evidence over time rather than re-testing from scratch, so their sampling
costs work differently.

The value model also gives every failure the same cost, $\Lambda$. That flattens a
difference {{ch:sd-architecture}} spent a whole chapter establishing. A wrong answer on a
low-stakes page and a wrong answer in a price quote can differ in cost by orders of
magnitude (many factors of ten). The retry decision compares value against $\kappa$. So
the *same* failure kind can be worth retrying on one *surface* (one part of the product)
and not on another. Strictly, $\Lambda$ belongs to each surface, and the retry policy
should differ by surface too -- which means the classifier's output should be a (kind,
surface) pair, not a kind alone. That roughly doubles the size of the policy table and
changes several of its entries. It is the same per-surface argument that
{{eq:cache-threshold-is-an-error-cost-decision}} made about cache thresholds.

There is a link between the two halves of the chapter that nobody has explored yet. A
verifier good enough to decide retries is also good enough to *be* the sampling tool for
the breaker. So in a system that already retries on verifier rejections, the extra cost of
a semantic breaker is close to zero. The reviews are already happening. Some systems build
the verifier for retries and then separately decide they cannot afford semantic
monitoring. They have paid for the tool twice and used it once.

## 16. Connection to Previous Chapters

{{eq:three-properties-break-the-stack}} put retry at 9% and circuit breakers at 12%. This
chapter shows what those surviving shares look like when you engineer them on purpose
instead of inheriting them.

{{eq:retry-needs-a-verifier}} from {{ch:ag-recovery}} gains a threshold here:
$p > \eta + \kappa/\Lambda$. Below it, no level of recall helps.

{{eq:semantic-failure-has-no-instrument}} from {{ch:sd-architecture}} gets a practical
answer for the first time. {{eq:semantic-breaker-is-affordable}} puts a price on the
missing tool.

{{eq:variance-not-mean-drives-wait}} from {{ch:sd-async}} explains why a retry policy with
no budget is also a risk to capacity.

## 17. Exercises

1. Find the harm rate $\eta$ above which retrying a confidently-wrong answer loses value at
   any verifier recall, for $\Lambda = 24$, $\kappa = 1$.

2. Extend the first listing so that retry successes are correlated, with a parameter
   $\rho$. At what $\rho$ does the classified policy stop having an advantage?

3. Compute $s^\star$ for a service at 4 million requests/day with review cost 2.50 and
   error cost 8. Is it larger or smaller as a share of traffic? Explain why.

4. Replace the two-proportion test with a CUSUM chart. How do the sampling costs change
   for a gradual drift?

5. Take your own incident log and estimate $\pi_k$ and $p_k$ for four failure kinds. What
   share of your retry budget goes to the worst two?

## 18. Interview Questions

1. Why does a uniform retry policy spend most of its budget on failures it cannot fix?

2. When is retrying a model call worse than not retrying it?

3. Our availability is 99.97% and our answers got worse last Tuesday. What tool was
   missing, and what would it have cost?

4. Why are large regressions cheaper to detect than small ones?

5. A semantic breaker trips. What should the system do next, and what makes that question
   hard?

6. Your orchestrator, tool client and HTTP library each retry three times. How many calls
   does one failure produce? Where would you look to find that out?

## 19. Research Questions

1. How correlated are retry outcomes in practice? What does that do to the
   independent-attempts model that most retry libraries assume?

2. Can you predict the failure kind from the request rather than the response? That would
   let you make the retry decision before the first attempt.

3. What is the right control chart for slow semantic drift? How do its sampling costs
   compare with detecting a sudden step change?

4. How much do you really save by sharing the verifier between deciding retries and
   sampling for the breaker? Does the shared signal create a correlation that harms both?

## 20. Chapter Summary

Retries have a different expected value for each kind of failure: **20.12** for transient
infrastructure failures against **-0.04** for systematic semantic failures
({{eq:retry-value-depends-on-failure-kind}}). Retrying a confidently-wrong answer is worth
**1.91** at 90% verifier recall and **0.00** without a verifier. It loses value at any
recall once the harm rate goes above **27%**.

A uniform three-retry policy sends **65%** of its budget to the two kinds that return the
least. The kinds that retries cannot fix use the full allowance every time, while the
fixable ones succeed early and stop ({{eq:uniform-retry-inverts-its-budget}}). Classifying
first gets **87%** of the value for **49%** of the calls, raising value per retry from
**8.68** to **15.42**.

A circuit breaker cannot trip on semantic failure, because a wrong answer still returns
200. Building one that can needs sampled review. Detection scales with the *square* of the
effect size — **153** samples for a 4%-to-12% shift, but only **22** for a shift to 35%
({{eq:detection-time-sets-the-blast-radius}}).

The best sampling rate is **0.5%** — **210** answers a day on a 42,000-request service.
It detects the problem in **17.5 hours**, where an availability breaker never does. It
closes a **123:1** damage gap for **178** a day ({{eq:semantic-breaker-is-affordable}}).

Both halves rest on the same observation, and it is worth carrying beyond this chapter.
Imagine a control that treats a mixed population all the same way. It does not just do an
average job across the population -- it does worst exactly where the population is most
extreme, because the extremes use up the control's capacity. That was true of the retry
budget flowing to failures that cannot be fixed. It was also true of the rate limiter in
{{ch:sd-apis-auth}}, which had to size itself to the most expensive request. Differences
do not average out; they concentrate.

Carry forward: **classify the failure before retrying it**, and **the missing instrument
is affordable — build it**.

## 21. Further Reading

- {{cite:cemri2025mast}} — the failure list this chapter's kinds are drawn from, and
  evidence that failures are correlated.
- {{cite:kwon2023pagedattention}} — continuous batching; why retries slow down every
  request sharing a batch.
- {{cite:qin2023toolllm}} — large tool collections, where a breaker for each tool becomes
  necessary.
