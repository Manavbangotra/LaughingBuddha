---
id: res-test-time
number: 236
part: XXVIII
tier: full
status: draft
requires: [coverage-selection-decomposition, verifier-quality-ceiling,
           decode-is-bandwidth-bound, the-training-optimum-is-not-the-deployment-optimum]
provides: [test-time-compute-has-a-ceiling-training-does-not,
           the-axes-cross-at-a-quality-target,
           adaptation-must-amortise-over-reuse,
           per-request-adaptation-forfeits-the-batch]
citations: [snell2024testtime, brown2024monkeys, muennighoff2025s1, hu2021lora]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Treat *training compute* and *test-time compute* as two separate things you can buy, each with
  its own price, rather than as one resource you can swap freely. Training compute is the
  calculation you spend once to build a model. Test-time compute is the extra calculation you
  spend each time the model answers a question.
- Compute the *ceiling* that test-time compute runs into. That is the highest accuracy it can ever
  reach. You will also show that no sampling budget, however large, gets past it.
- Find the *crossover* request volume. That is the number of requests at which the two options
  cost the same. You will also explain why this number usually does not matter in practice.
- Choose an adaptation *scope* by *amortising* its cost over reuse. "Scope" means what you adapt
  the model on: one request, one session, one user, or everything. "Amortising" means spreading a
  one-off cost over all the times you get to use the result.
- Show why test-time training that updates all the weights throws away *batching*, while
  adaptation with a small add-on (an *adapter*) does not. Batching means answering many requests
  together in one pass, which is where almost all serving efficiency comes from.

## 2. Why This Matters

{{ch:rsn-test-time-compute}} explained how test-time compute works. This chapter asks the money
question that comes next. Suppose you have a quality target. Is it cheaper to train a better
model, or to let the model think longer on each question?

These two options are not interchangeable. Take a model trained with $3\times10^{23}$ FLOPs.
(A *FLOP* is one floating-point operation, one basic multiply or add. FLOPs here counts the total
calculation spent on training.) It scores **0.7399** on a hard task, meaning it gets about 74% of
questions right. To reach 0.90 you have two choices. You can train **4,687×** longer, or you can
*sample* **11** times. Sampling means asking the model for several answers to the same question
and picking the best one. To reach 0.97, only the first choice works. Test-time compute
*saturates* (stops improving) at **0.9636**. That limit is set by a *verifier* scoring 0.86. A
verifier is the part of the system that checks the answers and picks one. No number of samples
gets past that limit
({{eq:test-time-compute-has-a-ceiling-training-does-not}}).

Below the ceiling, the two options are priced in different units. Reaching 0.90 by training costs
**$1,262 million**; by sampling, **$0.000277** per request. In plain words: training is one huge
bill paid once, and sampling is a tiny bill paid on every single question. The two total costs
only become equal at **4.6 × 10¹²
requests** ({{eq:the-axes-cross-at-a-quality-target}}). That is 4.6 trillion requests, a volume
no product reaches.

Then there is a second way to spend test-time compute: *adapting the weights*. The *weights* (or
*parameters*) are the adjustable numbers inside the model. Adapting them means briefly training
the model on some extra data while it is in use. The gain from this does not peak when you adapt
on the input alone. It does not peak when you adapt on the whole *corpus* (the full body of text
you have) either. It peaks on **the session**, at **0.0779**. And the compute spent on adapting
must be paid back over how often the result is reused
({{eq:adaptation-must-amortise-over-reuse}}).

Finally, the limit that really decides the matter is memory, not FLOPs. Small adapters of *rank*
16 (a measure of how big the adapter is) cost **1.00×** throughput, which means no slowdown at
all. Adapting all the weights costs **591×**. That is, the system becomes 591 times slower. This
happens because a batch can only share the weights its members have in common
({{eq:per-request-adaptation-forfeits-the-batch}}).

## 3. Prerequisites

This chapter builds on four results from earlier chapters.

{{eq:coverage-selection-gap}} from {{ch:rsn-test-time-compute}} is the mechanism this chapter
puts a budget on. *Coverage* is the chance that at least one of your samples is correct. It rises
as you take more samples. *Selection* is the step that picks one answer, and it turns coverage
into actual accuracy.

{{eq:verifier-caps-selection}} from the same chapter becomes a budgeting rule here. Spending on
the verifier raises a ceiling. Spending on more samples only gets you closer to a ceiling that is
already fixed.

{{eq:decode-is-bandwidth-bound}} from {{ch:inf-cpu-gpu}} explains why the adapter's *size*, and
not the *cost* of adapting, decides whether test-time training can be served to users. In short:
producing each token is limited by how fast you can read the weights from memory.

{{eq:the-training-optimum-is-not-the-deployment-optimum}} from {{ch:res-scaling}} is a pattern
this chapter partly breaks. There, the number of requests decided the answer. Here, the ceiling
decides instead of the volume.

## 4. Intuitive Explanation

There are two ways to make a system give better answers. Organisations usually treat them as the
same decision, made by different teams.

You can train a better model. That moves a *scaling curve* (the curve of quality against training
spend) upward. It costs a large amount once, and it helps every request forever.

Or you can spend more compute at *inference*, the moment the model answers. You can sample several
answers and select among them, or let the model think in more steps. That costs a small amount on
every request, forever.

Put the two side by side and give each a price.

A model trained with $3\times10^{23}$ FLOPs scores **0.7399** on a hard task. Here is what each
option needs to reach higher targets:

- To reach 0.78: train **4.1×** longer, or sample **2** times.
- To reach 0.85: train **112×** longer, or take **4** samples.
- To reach 0.90: train **4,687×** longer, or take **11** samples.
- To reach 0.93: train **174,187×** longer, or take **33**.

Read down those two columns. With these settings, thinking longer does an enormous amount of work.
A handful of samples replaces four *orders of magnitude* of training compute. (One order of
magnitude is a factor of ten, so four is a factor of 10,000.)

Now look at the row that matters. To reach 0.97, you can train with $1.24\times10^{34}$ FLOPs,
or… nothing. Test-time compute **saturates at 0.9636** ({{cite:brown2024monkeys}},
{{cite:snell2024testtime}}). No number of samples gets past it. The reason is that selection is
capped by the verifier, and the verifier here scores 0.86. In plain words: the system can only be
as good as its ability to recognise the right answer among the ones it produced.

**That asymmetry is the most important thing in the chapter.** Over most of the useful range the
two options look like substitutes, but they are not the same kind of thing. *Training moves a
curve; test-time compute moves along one.* One of them has a ceiling and the other does not.
Think of a student. Studying more (training) makes the student smarter. Checking an exam answer
many times (sampling) can only find answers the student already knows how to reach.

Where does the useful range end? Look at what each extra sample returns:

- One sample: 0.7399.
- Two: 0.8102. That is 31.4% of everything test-time compute can ever deliver.
- Four: 53.0%.
- Sixteen: **77.9%**.
- Sixty-four: 89.6%.
- A thousand: 97.7%.
- Four thousand: 98.9%.

**The first sixteen samples deliver 78% of the total available gain.** This is
{{eq:coverage-selection-gap}}'s *log-linear* coverage (coverage grows by a fixed step each time
you double the samples) seen against its own *asymptote*, the limit it approaches but never
reaches. It tells you that the interesting operating points are all small. A budget of thousands
of samples buys the last two percent of a quantity with a fixed upper limit, at a cost that grows
in a straight line with the number of samples. It is like paying full price for each extra slice
of a pizza that is already almost finished.

Now the cost comparison. It is even more one-sided than the way the question is usually posed
suggests.

Reaching 0.90 by training costs **$1,262 million**. Reaching it by sampling costs **$0.000277**
per request. Those two totals become equal at **4.6 × 10¹² requests**, four and a half trillion.
At 0.93 the crossover is 5.7 × 10¹³, about fifty-seven trillion.

No product reaches those volumes. So for every target that test-time compute can reach, thinking
longer is cheaper than training longer. It is cheaper by orders of magnitude, at any realistic
volume ({{eq:the-axes-cross-at-a-quality-target}}).

**The reason to train a better model is not that it is cheaper. It is that above 0.9636 there is
nothing else on the menu.**

That is a different conclusion from those of {{ch:res-scaling}} and {{ch:res-moe}}. Both of those
chapters turned on serving volume, meaning how many requests you answer. Here, volume barely
matters, and the *ceiling* decides.

That makes the last table of the first listing the one to act on. Raise the verifier from 0.55 to
0.95, and the ceiling moves from **0.8830** to **0.9870**. That is a gain of 0.2470 over the base
model, against 0.1430 with the weak verifier. A perfect verifier would put the ceiling at 1.0000,
meaning every question could in principle be answered correctly.

**The verifier, not the sampler, sets what test-time compute is worth.** Spending on a better
verifier raises a ceiling. Spending on more samples only gets you closer to one. That is
{{eq:verifier-caps-selection}} turned from an observation into a line in a budget.

There is also a planner's version of the question. Suppose you have one pot of FLOPs. How should
you split it between training and answering? Take $4\times10^{24}$ FLOPs in total and
$3\times10^8$ requests (300 million). The best split spends **50% on training**. That leaves
enough to take **238 samples per request**, and reaches **0.9654**. Spending everything on
training reaches only **0.8086**. The best split lies somewhere in the middle, not at either
extreme, and it leans toward training. That is because the test-time cost is multiplied by the
number of requests, while the training cost is not. In plain words: every extra sample you take
is paid 300 million times over.

So much for spending test-time compute on sampling. The other way to spend it is on *training*.
You update the parameters using the test input, the session, or the user, and then answer. That
is *test-time training* in the proper sense. It fails, but for reasons that have nothing to do
with the ones you would expect.

Start with what to adapt on. Adaptation data has two properties that pull against each other:
**volume** (how much of it there is) and **relevance** (how closely it matches the question at
hand). The request itself is perfectly relevant and 2,000 tokens long. (A *token* is a small piece
of text, roughly a word or part of a word.) The whole corpus is 50 million tokens, but only 0.45
relevant, so less than half of it really bears on the question.

The gain peaks in between:

- Adapting on the request: **0.0414**.
- On the session: **0.0779**.
- On the user's history: **0.0663**.
- On the whole corpus: **0.0383**.

**The best thing to adapt on is neither the input nor everything.** That is not where either
camp's intuition points. The eye-catching research idea says: adapt on the test input. The familiar
production habit says: fine-tune on your whole corpus. The arithmetic says: adapt on the session.

Now the cost. Adapting on the request itself costs **6.9%** of one inference, and you use the
result exactly once. Adapting on the session costs more in total, but you reuse it 40 times, so
it costs **0.6%** per request. On the user's history it is **0.1%**. On the corpus it is
effectively zero. That last row is just *fine-tuning* (ordinary extra training on your data)
under a different name.

State it as a rule: **an adaptation must amortise over its reuse count**
({{eq:adaptation-must-amortise-over-reuse}}). In plain words: a one-off cost must be spread over
enough uses to be worth it. Say you allow at most a 5% overhead, so adapting may add no more than
5% to the cost of each answer. Then the request scope needs 1.4 reuses and gets one. The session
needs 5.1 and gets 40. The user needs 68.6 and gets 3,000.

So on compute alone, test-time training looks affordable. Even the per-request version adds only
7% overhead. **Compute is not the constraint.**

The constraint is batching. It is the same one {{ch:res-moe}} found from the other side.

Each serving step reads the weights that every member of the batch shares. If members use
different weights, they cannot share that read. And batching is where almost all serving
efficiency comes from. Think of a bus. Carrying 500 people costs about the same as carrying one,
as long as they all want to go the same way.

Put a price on it. The base weights take 40 GB in 80 GB of memory. With shared weights, a batch of
512 runs at **24,750** tokens per second. Now give each request its own rank-16 adapter
({{cite:hu2021lora}}). Each one is 40 MB, so 1,000 of them fit alongside the base. Throughput is
**24,750**, exactly unchanged. With rank-256 adapters, each one is 640 MB. Only 62 fit, and
throughput falls to **2,607**, which is **0.11×** the original.

With full-weight adaptation, each adapted copy of the model is 40 GB. Exactly **one** fits. The
effective batch is **1**, and throughput is **42** tokens per second.

**A factor of 591, and none of it is arithmetic**
({{eq:per-request-adaptation-forfeits-the-batch}}). In plain words: the slowdown has nothing to do
with the amount of calculation. It comes entirely from losing the shared bus.

That is the result to carry away. **Test-time training is affordable exactly to the extent that
what you adapt is small.** The learning method barely matters. What decides whether the technique
can be served at all is the parameter count of the thing being updated.

One more factor, and it closes a loop. Adaptations go *stale*. They are fitted to a
*distribution* (the mix of questions and data the system sees), and that distribution moves over
time. After 1,000 reuses, 84% of the gain remains. After 3,000, **53% of the distribution has
drifted and 62% of the gain remains.** That 3,000 is exactly the user scope's amortisation window.
After 10,000 reuses, 34% remains.

**The reuse that pays for the adaptation is the same reuse that wears it out.** The amortisation
window (how long you need to pay back the cost) and the freshness window (how long the adaptation
stays useful) are the same stretch of time, pulling in opposite directions. So there is a best
refresh rate, not a "reuse it as much as possible" rule. And the user scope's apparent advantage
on overhead is lost again to staleness: its raw gain is 0.0663, and after staleness it is
**0.0411**. It is like milk bought in bulk. It is cheaper per glass, until it goes off.

Put the three constraints together, and the answer is unexciting. The session scope wins on raw
gain at **0.0779**. It keeps **0.0774** after staleness, because it is not reused for long. It
carries a **0.6%** overhead, and it batches fine with small adapters.

It is also the scope nobody advertises, because it is neither the eye-catching research result nor
the familiar production one.

## 5. Formal Explanation

**Two axes.** Write accuracy on the training axis as $a_T(C) = A - \alpha C^{-\gamma}$. Here C is
the training compute. Accuracy rises with C and is bounded above only by $A$. On the test-time
axis, coverage after $s$ samples is $1 - (1-a)^{1 + \beta\log_2 s}$, where a is the accuracy of a
single sample. Selection turns a fraction $v$ of the extra coverage into accuracy (v is the
verifier's quality). That gives $a_S(s) = a + v\,(\text{cov}(s) - a)$. As $s \to \infty$, $\text{cov} \to 1$ and
$a_S \to a + v(1-a)$. In plain words: with endless samples, some sample is almost surely right, but
the verifier only picks it a fraction v of the time. That gives a hard ceiling set by the
verifier's quality.

**The crossing.** The training cost is $c_T$, paid once. The test-time cost is $c_S$, paid on
every request. Take a target $t$ that both axes can reach. The total costs become equal at a
request volume $R^\star = c_T(t)/c_S(t)$. As $t \to A$, $c_T$ grows like
$\left((A-t)/\alpha\right)^{-1/\gamma}$, which explodes as you near the top. Meanwhile $c_S$ grows
only in a straight line with $s$, and $s$ grows exponentially with the coverage you demand. So
$R^\star$ is large for every $t$ you can reach. The two axes cross far outside any real request
volume.

**Adaptation amortisation.** Let the adaptation cost be $F_a$, spread over $r$ reuses, and let
the cost of one inference be $F_i$. Then the overhead per request is $F_a/(rF_i)$. $F_a$ grows
with the amount of adaptation data, and $r$ grows as the scope gets broader. So the overhead falls
steadily as the scope widens. But relevance, and with it the gain, falls too. Both change
steadily with scope, in opposite directions. That is why the best point is in the middle.

**Batching.** Let the base weights be $W_b$, the adapter size $W_a$, and the memory $M$. The
number of different adapters that fit is $\lfloor (M - W_b)/W_a \rfloor$ (the brackets mean
"round down to a whole number"). The effective batch can be no larger than that. Throughput is
$\min(B/(\text{read}/\text{BW}),\ \text{FLOPS}/(2N))$. The first term is the limit set by reading
weights from memory (BW is memory bandwidth). The second is the limit set by raw calculation
speed. As $W_a \to W_b$, the number that fit falls to 1, and throughput drops by roughly the batch
size.

## 6. Mathematical Foundation

One axis has an upper limit and the other does not:

$$\lim_{s \to \infty} a_S(s) = a + v(1-a) = 0.9636, \qquad \sup_C a_T(C) = A = 0.980$$ (eq:test-time-compute-has-a-ceiling-training-does-not)

The first 16 samples deliver **77.9%** of everything the test-time axis can supply.

The two are priced in different units, and they cross very far away:

$$R^\star = \frac{c_T(t)}{c_S(t)} = \frac{\$1{,}262\text{M}}{\$0.000277} = 4.6 \times 10^{12} \ \text{requests at } t = 0.90$$ (eq:the-axes-cross-at-a-quality-target)

Adaptation must pay for itself over reuse:

$$\text{overhead} = \frac{F_a}{r\,F_i} = 6.9\% \ (r=1), \ 0.6\% \ (r=40), \ 0.1\% \ (r=3000)$$ (eq:adaptation-must-amortise-over-reuse)

And the batch can only share what its members have in common:

$$B_{\text{eff}} \le \left\lfloor \frac{M - W_b}{W_a} \right\rfloor: \quad 24{,}750 \to 42 \ \text{tokens/s}, \ \text{a factor of } 591$$ (eq:per-request-adaptation-forfeits-the-batch)

## 7. Internal Mechanics

Why does the test-time axis have a ceiling at all? Because it does not create ability. It chooses
among abilities the model already has. Coverage, the chance that *some* sample is correct, does
approach 1. But the system must choose one answer, and the chooser is a verifier whose quality is
fixed. At $v = 0.86$, fourteen percent of the coverage gain is thrown away no matter how large the
sample budget is. That lost fourteen percent is exactly the ceiling. Training does not work this
way. It changes the spread of answers the model produces, rather than the choice made among them.

That mechanism explains a practical asymmetry in where to invest. Improving the sampler moves you
along a curve toward a fixed point. Improving the verifier moves the fixed point itself. And
verifiers are usually much cheaper to improve. A verifier is a narrower thing than a *generator*
(the model that writes the answers). It needs to recognise a correct answer, not produce one. On
many tasks, recognising is much easier. Think of marking a maths exam versus sitting it.

The adaptation-scope result has a mechanism worth naming, because it has the same shape as several
earlier chapters. Relevance goes down as scope widens. Volume goes up. The gain is roughly a
product of the two. Any product of one rising and one falling factor has its maximum somewhere in
the middle. That is why the session, a scope nobody puts in a headline, beats both the input and
the corpus.

The batching mechanism deserves the most careful statement, because it is the one that kills the
technique when it does get killed. At production batch sizes, serving throughput is set by how
many bytes of weights you read per token. A batch spreads one read across all its members. That
saving *only works if the members share weights*. Per-request weights make the batch size one in
all but name. The loss is in proportion to the batch you would otherwise have run. Here that batch
is 512, and the measured loss is 591 once the limit on raw calculation is taken into account.

Small adapters escape this for one reason. The base weights, which are the expensive read, stay
shared. The adapter bytes add to the read but do not multiply it. So a 40 MB adapter next to 40 GB
of base weights is a rounding error, even with 512 different adapters. **The technique's
viability is a ratio, not an algorithm.** In plain words: what matters is how big the adapter is
compared with the model, not how clever the learning rule is.

Finally, staleness and amortisation share the same interval. That is unusual and worth noticing.
Most amortisation arguments in this book get better steadily with more reuse. Examples are the
break-even point in {{ch:res-moe}} and the evidence in {{ch:rai-regulation}}. This one does not.
The same reuse that pays for the adaptation moves the distribution away from it. That turns a
"maximise reuse" instruction into a "find the refresh interval" one. The best point is where the
extra cost of adapting again equals the extra gain lost to *drift* (the slow change in the data).

## 8. Implementation

The first listing puts prices on the two axes.

```python {tier=A name=test-time-compute-has-a-ceiling-training-does-not}
"""Two ways to buy accuracy, and only one of them has no ceiling.

ch:rsn-test-time-compute established the mechanism: sample more, select better, and accuracy
rises with the log of the budget until the verifier runs out (cite:brown2024monkeys,
cite:snell2024testtime). This listing asks the budgeting question that follows -- given a
quality target, is it cheaper to train a better model or to think longer?

They are not interchangeable. Training compute moves a scaling curve with no ceiling in the
range of interest; test-time compute moves along a coverage-selection curve that saturates at
the verifier's quality (eq:test-time-compute-has-a-ceiling-training-does-not).

Above that ceiling no amount of thinking substitutes for a better model. Below it the two are
priced in different units -- one paid once, one paid per request -- and the crossing point is
the decision (eq:the-axes-cross-at-a-quality-target).
"""
import math

A_CEIL, A_SCALE, A_EXP = 0.980, 270.6, 0.130
VERIFIER = 0.86
ACTIVE, TOKENS_OUT = 2.0e10, 700
FLOP_COST = 3.20 / 3600 / 9.9e14
BASE_FLOPS = 3.0e23


def acc_train(flops):
    return A_CEIL - A_SCALE * flops ** -A_EXP


def acc_test(base, samples, verifier=VERIFIER):
    """Coverage rises with log samples; selection caps the gain at the verifier."""
    coverage = 1.0 - (1.0 - base) ** (1.0 + 0.28 * math.log(max(samples, 1), 2))
    return base + (coverage - base) * verifier


def samples_for(base, target, verifier=VERIFIER, cap=100_000):
    s = 1
    while s < cap and acc_test(base, s, verifier) < target:
        s += 1
    return s if acc_test(base, s, verifier) >= target else None


BASE_ACC = acc_train(BASE_FLOPS)
CEIL_TEST = acc_test(BASE_ACC, 10 ** 9)

print("What each axis buys on its own.")
print()
print(f"a model trained with {BASE_FLOPS:.1e} FLOPs scores {BASE_ACC:.4f}")
print()
print(f"{'accuracy target':>18}{'training FLOPs needed':>24}{'multiple of base':>19}"
      f"{'samples needed':>17}{'test FLOPs / request':>23}")
print("-" * 101)
need = {}
TARGETS = (0.78, 0.85, 0.90, 0.93, 0.95, 0.97)
for target in TARGETS:
    tf = (max(A_CEIL - target, 1e-9) / A_SCALE) ** (-1 / A_EXP)
    s = samples_for(BASE_ACC, target)
    need[target] = (tf, s)
    ss = f"{s:>17,}" if s else f"{'unreachable':>17}"
    tt = f"{2 * ACTIVE * TOKENS_OUT * s:>23.2e}" if s else f"{'--':>23}"
    print(f"{target:>18.2f}{tf:>24.2e}{tf / BASE_FLOPS:>18.1f}x{ss}{tt}")

print()
print(f"test-time compute saturates at {CEIL_TEST:.4f}, set by the verifier at {VERIFIER:.2f}")
print(f"training has no ceiling below {A_CEIL:.3f}")

print()
print()
print("Diminishing returns on the test-time axis.")
print()
print(f"{'samples':>10}{'accuracy':>12}{'gain over 1':>14}{'gain per doubling':>21}"
      f"{'share of the ceiling':>23}")
print("-" * 80)
prev = None
for s in (1, 2, 4, 16, 64, 256, 1024, 4096):
    a = acc_test(BASE_ACC, s)
    g = f"{a - prev:>20.4f}" if prev is not None else f"{'--':>21}"
    print(f"{s:>10,}{a:>12.4f}{a - BASE_ACC:>14.4f}{g}"
          f"{(a - BASE_ACC) / (CEIL_TEST - BASE_ACC):>23.1%}")
    prev = a

SHARE16 = (acc_test(BASE_ACC, 16) - BASE_ACC) / (CEIL_TEST - BASE_ACC)
print()
print(f"the first 16 samples deliver {SHARE16:.0%} of everything test-time")
print("compute can ever deliver on this model")

print()
print()
print("The two axes are priced in different units.")
print()
print(f"{'accuracy target':>18}{'train-more $M':>21}{'samples':>10}"
      f"{'think-longer $ / request':>27}{'crossover requests':>21}{'reachable?':>15}")
print("-" * 112)
cross = {}
for target in TARGETS:
    tf, s = need[target]
    train_cost = (tf - BASE_FLOPS) * FLOP_COST
    if s is None:
        print(f"{target:>18.2f}{train_cost / 1e6:>21,.1f}{'--':>10}{'--':>27}"
              f"{'--':>21}{'training only':>15}")
        continue
    per_req = 2 * ACTIVE * TOKENS_OUT * s * FLOP_COST
    cross[target] = (train_cost, s, per_req, train_cost / per_req)
    print(f"{target:>18.2f}{train_cost / 1e6:>21,.1f}{s:>10,}{per_req:>27.6f}"
          f"{train_cost / per_req:>21.2e}{'yes':>15}")

print()
print(f"at {0.90:.2f}: training costs {cross[0.90][0] / 1e6:,.1f}M, thinking costs")
print(f"{cross[0.90][2]:.6f} per request, and they cross at"
      f" {cross[0.90][3]:.1e} requests")

print()
print()
print("Splitting a fixed budget between the two.")
print()
TOTAL, REQS = 4.0e24, 3.0e8
print(f"total budget {TOTAL:.1e} FLOPs, {REQS:.0e} requests")
print()
print(f"{'share spent on training':>26}{'train FLOPs':>15}{'base accuracy':>16}"
      f"{'samples affordable':>21}{'final accuracy':>17}")
print("-" * 95)
best = None
for share in (0.20, 0.50, 0.80, 0.90, 0.95, 0.99, 0.999):
    tf = TOTAL * share
    s = max(1, int(TOTAL * (1 - share) / (2 * ACTIVE * TOKENS_OUT * REQS)))
    b = acc_train(tf)
    a = acc_test(b, s)
    if best is None or a > best[1]:
        best = (share, a, s, b)
    print(f"{share:>26.3f}{tf:>15.2e}{b:>16.4f}{s:>21,}{a:>17.4f}")

ALL_TRAIN = acc_train(TOTAL)
print()
print(f"best split: {best[0]:.1%} on training, {best[2]:,} samples per request,"
      f" reaching {best[1]:.4f}")
print(f"spending it all on training gives {ALL_TRAIN:.4f}")

print()
print()
print("What moves the ceiling.")
print()
print(f"{'verifier quality':>19}{'ceiling accuracy':>19}{'samples to 90% of it':>24}"
      f"{'headroom over base':>21}")
print("-" * 83)
ceilings = {}
for v in (0.55, 0.70, 0.86, 0.95, 1.00):
    ceil = acc_test(BASE_ACC, 10 ** 9, v)
    ceilings[v] = ceil
    s = samples_for(BASE_ACC, BASE_ACC + 0.90 * (ceil - BASE_ACC), v)
    print(f"{v:>19.2f}{ceil:>19.4f}{s:>24,}{ceil - BASE_ACC:>21.4f}")

print(f"""
The first table is the budgeting question nobody sets up explicitly. A model trained with
{BASE_FLOPS:.1e} FLOPs scores {BASE_ACC:.4f}. To reach {0.90:.2f} you can train
{need[0.90][0] / BASE_FLOPS:,.0f} times longer, or sample {need[0.90][1]:,} times per request.
Both work.

To reach {0.97:.2f} only one of them works. Test-time compute saturates at **{CEIL_TEST:.4f}**,
set by the verifier's quality at {VERIFIER:.2f}, and no number of samples crosses it
(eq:test-time-compute-has-a-ceiling-training-does-not). Training has no ceiling below
{A_CEIL:.3f}.

That asymmetry is the most important thing in this listing. Across most of the useful range the
two axes look like substitutes, and they are not the same kind of object: **one moves a curve,
the other moves along one.**

The diminishing-returns table says where the useful range ends. The first 16 samples deliver
**{SHARE16:.0%}** of everything test-time compute can ever deliver on this model, and 1,024
deliver {(acc_test(BASE_ACC, 1024) - BASE_ACC) / (CEIL_TEST - BASE_ACC):.0%}. That is
ch:rsn-test-time-compute's `coverage-log-linear` seen against its own asymptote: the interesting
operating points are all small, and a budget of thousands of samples is buying the last two
percent of a bounded quantity.

The cost table is where the decision gets made, and the numbers are more one-sided than the
framing suggests. Reaching {0.90:.2f} by training costs **${cross[0.90][0] / 1e6:,.0f} million**; reaching it by
sampling costs **{cross[0.90][2]:.6f} per request**. Those cross at
**{cross[0.90][3]:.1e} requests** -- a volume no product reaches
(eq:the-axes-cross-at-a-quality-target).

So for every target test-time compute can reach, thinking longer is cheaper than training
longer, by orders of magnitude, at any realistic volume. **The reason to train a better model is
not that it is cheaper. It is that above {CEIL_TEST:.4f} there is nothing else on the menu.**

That is a genuinely different conclusion from ch:res-scaling's and ch:res-moe's, which both
turned on serving volume. Here volume barely matters and the *ceiling* decides -- which is why
the last table is the one to act on.

The joint-budget table confirms the shape at a planner's level of abstraction. Splitting
{TOTAL:.1e} FLOPs across {REQS:.0e} requests, the best split spends **{best[0]:.1%} on training**
and affords {best[2]:,} samples per request, reaching {best[1]:.4f} -- against {ALL_TRAIN:.4f}
for spending it all on training. The optimum is interior and it is skewed heavily toward
training, because the test-time term is multiplied by the request count and the training term is
not.

The last table is the lever everything rests on. Raising the verifier from {0.55:.2f} to
{0.95:.2f} moves the ceiling from {ceilings[0.55]:.4f} to {ceilings[0.95]:.4f} -- a gain of
{ceilings[0.95] - ceilings[0.55]:.4f}, larger than anything the sampling budget can buy at a
fixed verifier.

**The verifier, not the sampler, sets what test-time compute is worth.** That is
ch:rsn-test-time-compute's `verifier-quality-ceiling` restated as a budgeting instruction:
spending on a better verifier raises a ceiling, and spending on more samples only approaches
one.""")
```

## 9. Practical Example

Here are the two ways to reach a target:

```
   accuracy target   training FLOPs needed   multiple of base   samples needed   test FLOPs / request
-----------------------------------------------------------------------------------------------------
              0.78                1.22e+24               4.1x                2               5.60e+13
              0.85                3.36e+25             111.9x                4               1.12e+14
              0.90                1.41e+27            4686.6x               11               3.08e+14
              0.93                5.23e+28          174186.9x               33               9.24e+14
              0.95                2.66e+30         8862258.6x              172               4.82e+15
              0.97                1.24e+34     41467506033.8x      unreachable                     --
```

**Test-time compute saturates at 0.9636; training has no ceiling below 0.980**
({{eq:test-time-compute-has-a-ceiling-training-does-not}}). In plain words: no number of samples
gets you above about 96%, but more training can keep pushing toward 98%.

```
   samples    accuracy   gain over 1    gain per doubling   share of the ceiling
--------------------------------------------------------------------------------
         1      0.7399        0.0000                   --                   0.0%
         2      0.8102        0.0703               0.0703                  31.4%
        16      0.9141        0.1742               0.0557                  77.9%
       256      0.9526        0.2127               0.0123                  95.1%
     4,096      0.9612        0.2212               0.0027                  98.9%
```

**The first 16 samples deliver 77.9%** of everything the axis can supply. The later rows add very
little for a lot more cost.

```
   accuracy target        train-more $M   samples   think-longer $ / request   crossover requests     reachable?
----------------------------------------------------------------------------------------------------------------
              0.78                  0.8         2                   0.000050             1.65e+10            yes
              0.85                 29.9         4                   0.000101             2.97e+11            yes
              0.90              1,262.1        11                   0.000277             4.56e+12            yes
              0.93             46,918.8        33                   0.000830             5.66e+13            yes
              0.97     11,169,698,594.7        --                         --                   --  training only
```

**They cross at 4.6 × 10¹² requests** ({{eq:the-axes-cross-at-a-quality-target}}). That is beyond
any product. Note the last row: 0.97 is marked "training only", because sampling cannot reach it.

```
   share spent on training    train FLOPs   base accuracy   samples affordable   final accuracy
-----------------------------------------------------------------------------------------------
                     0.200       8.00e+23          0.7687                  380           0.9617
                     0.500       2.00e+24          0.7924                  238           0.9654
                     0.900       3.60e+24          0.8062                   47           0.9599
                     0.999       4.00e+24          0.8086                    1           0.8086

   verifier quality   ceiling accuracy    samples to 90% of it   headroom over base
-----------------------------------------------------------------------------------
               0.55             0.8830                      69               0.1430
               0.86             0.9636                      69               0.2236
               0.95             0.9870                      69               0.2470
               1.00             1.0000                      69               0.2600
```

**The verifier moves the ceiling; the sampler only approaches it.** In the second table, every
row needs the same number of samples to get 90% of the way to its ceiling. Only the verifier
changes where that ceiling sits.

The second listing puts prices on adaptation.

```python {tier=A name=adaptation-must-amortise-over-reuse}
"""Adapting at test time is cheap in FLOPs and expensive in batching.

The first listing spent test-time compute on sampling. The other way to spend it is on
*training*: update the parameters using the test input, the session, or the user, and then
answer.

Two things decide whether that is a good idea, and neither is the obvious one. The adaptation
compute has to amortise over however many requests reuse the adapted weights, which is a scope
decision rather than an algorithmic one
(eq:adaptation-must-amortise-over-reuse).

And whatever is adapted has to fit in memory *per distinct adapter*, because a batch can only
share the weights its members have in common. Small adapters (cite:hu2021lora) survive this;
full-weight adaptation does not, and batching is where all serving efficiency comes from
(eq:per-request-adaptation-forfeits-the-batch).
"""
import math

ACTIVE, TOKENS_OUT, BYTES = 2.0e10, 700, 2
LORA_PARAMS = 2.0e7
G_MAX, TAU = 0.085, 3.0e3
HBM_BW, FLOPS_S, HBM_GB = 3.35e12, 9.9e14, 80.0
INFER_FLOPS = 2 * ACTIVE * TOKENS_OUT

# (scope, tokens adapted on, passes, reuse count, relevance of that data)
SCOPES = [
    ("no adaptation",     0,          0, 1,           0.00),
    ("the request itself", 2_000,     8, 1,           1.00),
    ("the session",        20_000,    3, 40,          0.92),
    ("the user's history", 400_000,   2, 3_000,       0.78),
    ("the whole corpus",   50_000_000, 1, 1_000_000_000, 0.45),
]


def gain(tokens, relevance):
    if tokens == 0:
        return 0.0
    tau = TAU / max(relevance, 1e-6) ** 2
    return G_MAX * relevance * (1.0 - math.exp(-tokens / tau))


print("Where the adaptation data comes from, and what it is worth.")
print()
print(f"{'adapted on':>22}{'tokens':>14}{'passes':>9}{'relevance':>12}"
      f"{'accuracy gain':>16}{'reuses':>17}")
print("-" * 90)
rows = {}
for name, tok, passes, reuse, rel in SCOPES:
    g = gain(tok, rel)
    flops = 6 * LORA_PARAMS * tok * passes
    rows[name] = (tok, passes, reuse, rel, g, flops)
    print(f"{name:>22}{tok:>14,}{passes:>9}{rel:>12.2f}{g:>16.4f}{reuse:>17,}")

BEST_GAIN = max((n for n in rows if n != "no adaptation"), key=lambda n: rows[n][4])
print()
print(f"largest gain: {BEST_GAIN} at {rows[BEST_GAIN][4]:.4f}")
print("relevance and volume pull in opposite directions, and the optimum is neither end")

print()
print()
print("Adaptation compute, amortised over whatever reuses it.")
print()
print(f"{'adapted on':>22}{'adapt FLOPs':>15}{'reuses':>16}{'FLOPs / request':>18}"
      f"{'share of inference':>21}{'gain per 1% overhead':>23}")
print("-" * 115)
amort = {}
for name, tok, passes, reuse, rel in SCOPES:
    _, _, _, _, g, flops = rows[name]
    per_req = flops / reuse
    share = per_req / INFER_FLOPS
    eff = g / max(share * 100, 1e-9)
    amort[name] = (per_req, share, eff)
    es = f"{eff:>23.4f}" if name != "no adaptation" else f"{'--':>23}"
    print(f"{name:>22}{flops:>15.2e}{reuse:>16,}{per_req:>18.2e}{share:>20.2%}{es}")

print()
print("the last column degenerates as overhead approaches zero, which is the")
print("corpus row's whole story: it is fine-tuning, and fine-tuning is free per request")
print(f"adapting on the request itself costs {amort['the request itself'][1]:.1%}"
      f" of an inference for {rows['the request itself'][4]:.4f}")

print()
print()
print("How many reuses each scope needs before the overhead is under 5%.")
print()
print(f"{'adapted on':>22}{'adapt FLOPs':>15}{'reuses for 5%':>17}"
      f"{'actual reuses':>16}{'amortises?':>13}")
print("-" * 83)
for name, tok, passes, reuse, rel in SCOPES:
    if name == "no adaptation":
        continue
    _, _, _, _, g, flops = rows[name]
    need = flops / (0.05 * INFER_FLOPS)
    print(f"{name:>22}{flops:>15.2e}{need:>17,.1f}{reuse:>16,}"
          f"{('yes' if reuse >= need else 'no'):>13}")

print()
print("(eq:adaptation-must-amortise-over-reuse)")

print()
print()
print("Now the constraint that actually decides it: batching.")
print()
BASE_GB = ACTIVE * BYTES / 1e9
print(f"base weights {BASE_GB:.0f} GB, {HBM_GB:.0f} GB of memory")
print()
MECHS = [
    ("none, shared weights",   0.0,            1),
    ("LoRA rank 16",           LORA_PARAMS,    1),
    ("LoRA rank 256",          LORA_PARAMS * 16, 1),
    ("full-weight adaptation", ACTIVE,         1),
]
print(f"{'adaptation mechanism':>24}{'bytes per adapter':>20}{'adapters that fit':>20}"
      f"{'effective batch':>18}{'tokens/s':>13}{'relative':>11}")
print("-" * 106)
WANT_BATCH = 512
thr = {}
SHARED_TPS = None
for name, params, _ in MECHS:
    ad_bytes = params * BYTES
    room = HBM_GB * 1e9 - BASE_GB * 1e9
    fit = int(room / ad_bytes) if ad_bytes > 0 else WANT_BATCH
    batch = min(WANT_BATCH, max(1, fit))
    read = BASE_GB * 1e9 + ad_bytes * (batch if ad_bytes > 0 else 0)
    mem = batch / (read / HBM_BW)
    comp = FLOPS_S / (2 * ACTIVE)
    tps = min(mem, comp)
    thr[name] = tps
    if SHARED_TPS is None:
        SHARED_TPS = tps
    print(f"{name:>24}{ad_bytes:>20,.0f}{fit:>20,}{batch:>18,}"
          f"{tps:>13,.0f}{tps / SHARED_TPS:>10.2f}x")

SHARED = thr["none, shared weights"]
FULL = thr["full-weight adaptation"]
print()
print(f"shared weights: {SHARED:,.0f} tokens/s; full-weight adaptation:"
      f" {FULL:,.0f}")
print(f"a factor of {SHARED / FULL:,.0f}, and none of it is arithmetic")

print()
print()
print("And adaptations go stale, so the reuse count is not free either.")
print()
print(f"{'requests since adapting':>26}{'drift':>10}{'gain retained':>16}"
      f"{'effective gain':>17}")
print("-" * 69)
G0 = rows["the user's history"][4]
retained = {}
for r in (1, 10, 100, 1_000, 10_000, 100_000):
    drift = 1.0 - math.exp(-r / 4_000.0)
    keep = 1.0 - 0.72 * drift
    retained[r] = keep
    print(f"{r:>26,}{drift:>10.3f}{keep:>16.3f}{G0 * keep:>17.4f}")

print()
print(f"after {3_000:,} reuses -- the user scope's amortisation window --")
print(f"{1.0 - math.exp(-3_000 / 4_000.0):.2f} of the distribution has drifted and"
      f" {1.0 - 0.72 * (1.0 - math.exp(-3_000 / 4_000.0)):.2f} of the gain remains")

print()
print()
print("Putting the three constraints together.")
print()
print(f"{'adapted on':>22}{'raw gain':>11}{'after staleness':>18}"
      f"{'overhead':>11}{'distinct adapters in a 512 batch':>34}{'net verdict':>28}")
print("-" * 124)
DISTINCT = {
    "the request itself": 512,
    "the session":        512,
    "the user's history": 512,
    "the whole corpus":   1,
}
VERDICTS = {
    "the request itself": "no reuse, but batchable",
    "the session":        "the practical sweet spot",
    "the user's history": "amortises, then goes stale",
    "the whole corpus":   "this is just fine-tuning",
}
for name, tok, passes, reuse, rel in SCOPES:
    if name == "no adaptation":
        continue
    g = rows[name][4]
    drift = 1.0 - math.exp(-reuse / 4_000.0)
    net = g * (1.0 - 0.72 * drift)
    print(f"{name:>22}{g:>11.4f}{net:>18.4f}{amort[name][1]:>10.1%}"
          f"{DISTINCT[name]:>34,}{VERDICTS[name]:>28}")

print(f"""
The first table separates two things that get conflated. Adaptation data has a *volume* and a
*relevance*, and they move in opposite directions. The request itself is perfectly relevant and
{2_000:,} tokens long. The whole corpus is {50_000_000:,} tokens and only {0.45:.2f} relevant.

The gain peaks in between: `{BEST_GAIN}` at **{rows[BEST_GAIN][4]:.4f}**, against
{rows['the request itself'][4]:.4f} for the request alone and
{rows['the whole corpus'][4]:.4f} for the corpus. **The best thing to adapt on is neither the
input nor everything**, which is not where either camp's intuition points.

The amortisation table prices it. Adapting on the request itself costs
{amort['the request itself'][1]:.1%} of an inference and is reused exactly once; adapting on the
corpus costs {rows['the whole corpus'][5]:.2e} FLOPs and is reused a billion times, so its
per-request overhead is {amort['the whole corpus'][1]:.4%} -- effectively free, and it is also
just fine-tuning under a different name.

The threshold table states the rule directly (eq:adaptation-must-amortise-over-reuse). Every
scope clears a 5% overhead budget except adapting on the request itself, which needs
{rows['the request itself'][5] / (0.05 * INFER_FLOPS):,.1f} reuses and gets exactly one.

So on compute alone, test-time training looks affordable and even the per-request version is
only a {amort['the request itself'][1]:.0%} overhead. **Compute is not the constraint.**

The batching table is (eq:per-request-adaptation-forfeits-the-batch). A serving step reads the
weights every batch member shares, so a batch can only be as wide as the number of members using
the same weights. With cite:hu2021lora-style adapters that is fine: a rank-16 adapter is
{LORA_PARAMS * BYTES / 1e6:.0f} MB, so {int((HBM_GB * 1e9 - BASE_GB * 1e9) / (LORA_PARAMS * BYTES)):,}
of them fit alongside the base weights and the batch is unaffected.

With full-weight adaptation it is not fine. Each adapted copy is {BASE_GB:.0f} GB, exactly one
fits, and the effective batch is **1**. Throughput falls from {SHARED:,.0f} tokens per second to
{FULL:,.0f} -- **a factor of {SHARED / FULL:,.0f}, none of it arithmetic.**

That is the result to carry out of this listing. **Test-time training is affordable exactly to
the extent that what you adapt is small.** The algorithm barely matters; the parameter count of
the thing being updated decides whether the technique can be served at all, and it is the same
constraint ch:res-moe found from the other direction.

The staleness table adds the third term. An adaptation is fitted to a distribution that moves.
After {3_000:,} reuses -- which is exactly the user scope's amortisation window --
{1.0 - math.exp(-3_000 / 4_000.0):.0%} of the distribution has drifted and
{1.0 - 0.72 * (1.0 - math.exp(-3_000 / 4_000.0)):.0%} of the gain remains.

**The reuse that pays for the adaptation is the same reuse that erodes it**, which means the
amortisation window and the freshness window are the same interval pulling in opposite
directions, and there is an optimal refresh rather than a maximal one.

The summary table is the practical answer. `the session` wins on raw gain, survives staleness
almost intact because its reuse count is small, carries a
{amort['the session'][1]:.1%} overhead, and batches fine. It is also the scope nobody markets,
because it is neither the striking research result nor the familiar production one.""")
```

```
            adapted on        tokens   passes   relevance   accuracy gain           reuses
------------------------------------------------------------------------------------------
    the request itself         2,000        8        1.00          0.0414                1
           the session        20,000        3        0.92          0.0779               40
    the user's history       400,000        2        0.78          0.0663            3,000
      the whole corpus    50,000,000        1        0.45          0.0383    1,000,000,000
```

**Gain peaks on the session**, which is neither the input nor everything.

```
            adapted on    adapt FLOPs    reuses for 5%   actual reuses   amortises?
-----------------------------------------------------------------------------------
    the request itself       1.92e+12              1.4               1           no
           the session       7.20e+12              5.1              40          yes
    the user's history       9.60e+13             68.6           3,000          yes
```

({{eq:adaptation-must-amortise-over-reuse}}) Only the request scope fails to pay back its cost:
it needs 1.4 reuses and gets 1.

```
    adaptation mechanism   bytes per adapter   adapters that fit   effective batch     tokens/s   relative
----------------------------------------------------------------------------------------------------------
    none, shared weights                   0                 512               512       24,750      1.00x
            LoRA rank 16          40,000,000               1,000               512       24,750      1.00x
           LoRA rank 256         640,000,000                  62                62        2,607      0.11x
  full-weight adaptation      40,000,000,000                   1                 1           42      0.00x
```

**A factor of 591, and none of it is arithmetic**
({{eq:per-request-adaptation-forfeits-the-batch}}). Small rank-16 adapters keep the full speed.
Full-weight adaptation drops to 42 tokens per second.

```
   requests since adapting     drift   gain retained   effective gain
---------------------------------------------------------------------
                     1,000     0.221           0.841           0.0557
                    10,000     0.918           0.339           0.0225

            adapted on   raw gain   after staleness   overhead  distinct adapters in a 512 batch                 net verdict
----------------------------------------------------------------------------------------------------------------------------
    the request itself     0.0414            0.0414      6.9%                               512     no reuse, but batchable
           the session     0.0779            0.0774      0.6%                               512    the practical sweet spot
    the user's history     0.0663            0.0411      0.1%                               512  amortises, then goes stale
      the whole corpus     0.0383            0.0107      0.0%                                 1    this is just fine-tuning
```

## 10. Production Considerations

Measure your test-time ceiling before you budget either axis. It is a property of the verifier, and
it tells you which targets you can reach at all.

Spend on the verifier before you spend on samples. Going from 0.55 to 0.95 moves the ceiling by
0.1040 of headroom (extra room to improve). No sampling budget does that.

Work at small sample counts. Sixteen samples deliver 77.9% of the available gain. A thousand
deliver 97.7%, but at 64× the cost.

Do not compute a training-versus-thinking crossover and expect it to matter. It sits at
10¹²–10¹⁴ requests, between a trillion and a hundred trillion. The ceiling is the real constraint.

Choose an adaptation scope by amortisation, not by how new and exciting it sounds. Per-request
adaptation needs 1.4 reuses and gets one.

Keep adapters small. Whether the technique works depends on the ratio of adapter bytes to base
bytes, not on the learning algorithm.

Never ship full-weight test-time adaptation to a serving system that relies on batches. It costs
591× throughput, and no amount of engineering wins that back.

Refresh adaptations on a schedule, not when they hit a reuse limit. Amortisation and staleness
share the same window and pull in opposite directions.

## 11. Common Mistakes

**Treating training and test-time compute as substitutes.** One has a ceiling. The other does not.

**Budgeting thousands of samples.** You are buying the last two percent of a quantity with a fixed
limit, and paying for every sample in full.

**Improving the sampler when the verifier is the ceiling.** You get closer to a fixed point
instead of moving it.

**Adapting on the test input alone.** It is perfectly relevant, but only 2,000 tokens, and it is
used once.

**Fine-tuning on everything and calling it adaptation.** Relevance is 0.45, and the gain is only
0.0383.

**Measuring adaptation cost in FLOPs.** The compute overhead is 0.6%. The batching loss is 591×.

**Reusing an adaptation as long as possible.** After 3,000 reuses, only 62% of the gain remains.

## 12. Failure Modes

**A quality target above the ceiling.** No sampling budget reaches 0.97, and the team keeps
raising $k$, the number of samples.

**A sample budget chosen for a benchmark.** The evaluation uses 4,096 samples, production uses 4,
and the reported number describes neither.

**Full-weight test-time training that looks good in a benchmark at batch 1.** Under real load,
24,750 tokens per second becomes 42.

**Rank-256 adapters chosen for quality.** Only 62 fit, the batch shrinks to 62, and throughput
falls to 0.11×.

**A per-user adaptation that is never refreshed.** It pays back its cost beautifully, but keeps
only 62% of its gain.

**A verifier improved after the sampler.** The order is backwards. The sampler work was capped by
the verifier the whole time.

## 13. Alternatives

**Train a better model.** It is the only option above the ceiling. That is the honest reason to do
it, not cost.

**Improve the verifier.** Across the range measured here, it moves the ceiling from 0.8830 to
0.9870. It is usually the cheapest lever on the page.

**Distil the sampling procedure into the model.** This is the direction of
{{cite:muennighoff2025s1}}. To *distil* means to train the model to produce directly what the
sampling process would have found. You pay the test-time cost once, during training, and then
serve at the cost of a single sample.

**Adapt at session scope with small adapters.** You get 0.0779 gain, 0.6% overhead and no batching
cost. It is the unexciting winner in {{sec:9-practical-example}}.

**Use retrieval instead of adaptation.** *Retrieval* means looking up relevant documents and
putting them in the model's input (its *context*). It brings in the same relevant material through
the context instead of the weights. The weights stay shared. This is also what {{ch:res-memory}}
recommended, for related reasons.

## 14. Evaluation

Measure your verifier's quality directly, and compute the test-time ceiling it implies. Every
sampling decision depends on it.

Test sample counts on a *log grid* (1, 2, 4, 8 and so on, doubling each time). Report the
share-of-ceiling column, not just accuracy. It tells you where to operate.

Report the evaluation sample budget and the production sample budget together. A benchmark run at
4,096 samples does not describe a product served at 4.

Measure the adaptation gain at each scope on your own data. Measure relevance separately from
volume. The best point in the middle depends on both.

Benchmark adapted serving at the real production batch size, never at batch 1. That is where the
591× shows up.

Track how old each adaptation is, and measure how much gain it keeps as it ages. The right refresh
interval is something you have to measure, not derive.

## 15. Advanced Concepts

The ceiling argument assumes two things: that the verifier is fixed, and that it does not depend
on the sampler. Neither holds exactly. Suppose the verifier checks samples from a stronger model.
Its job gets harder, because the wrong answers are more believable. So the effective $v$ falls as
the generator improves. That makes the ceiling *move down* as training improves the model, which
partly cancels the gain. It also predicts that the value of test-time compute peaks at some model
quality, rather than growing forever with it. Nothing in this chapter measures that. It is the most
important missing number in the chapter.

The sample-budget analysis treats samples as *independent draws*, each one made without knowing
about the others. That undersells what structured search can do. You can sample using different
ways of breaking the problem down. Or you can run a search where later attempts learn from earlier
failures. Both give coverage that grows faster than the independent model. More importantly, they
can go above the independent ceiling. A sampler that learns as it goes is doing something the
verifier's selection is not. So the independence assumption makes the ceiling in
{{sec:9-practical-example}} a lower bound on what test-time compute can achieve. It is not a lower
bound on what parallel sampling (many independent tries at once) can achieve.

There is also an economic difference between the axes that this chapter's cost model does not
capture. Training compute is *capital*: spent once, on a schedule, by a research team. Test-time
compute is *operating expense*: spent continuously, by a serving team, and *visible in a monthly
bill*. The crossover at 10¹² requests says the two are barely comparable on cost. But a finance
department that treats the two kinds of spending differently will make a different choice than
the arithmetic suggests. That is the same governance point {{ch:res-moe}} ended on, reached from a
different direction.

Finally, the adaptation analysis assumes that updating the weights and providing context are
alternatives. Mechanically, they are. But they differ in one way this chapter does not price: an
adaptation lasts, and a context does not. That makes weight adaptation the only method here that
can build up across sessions without paying for all the built-up material on every request. It
also means staleness applies to it. So does the deletion problem from {{ch:rai-privacy}}, because a
fact learned into the weights falls under the absorbing term of
{{eq:deletion-is-a-product-over-derived-artefacts}}. In plain words: once something is learned into
the weights, it is hard to remove. **Per-user adaptation is a per-user model, with everything that
implies.**

## 16. Connection to Previous Chapters

{{eq:coverage-selection-gap}} from {{ch:rsn-test-time-compute}} is the curve this chapter budgets
against. What this chapter adds is its asymptote, and the fact that 16 samples reach **77.9%** of
it.

{{eq:verifier-caps-selection}} from the same chapter becomes the chapter's central budgeting rule.
Raising the verifier from 0.55 to 0.95 moves the ceiling from **0.8830** to **0.9870**.

{{eq:decode-is-bandwidth-bound}} from {{ch:inf-cpu-gpu}} explains why adapter *size* decides
whether the technique is practical: **591×** slower for full weights, **1.00×** for rank 16.

{{eq:the-training-optimum-is-not-the-deployment-optimum}} from {{ch:res-scaling}} is the pattern
this chapter breaks. The crossover exists, at **4.6 × 10¹²** requests, but it never comes into
play. So the ceiling decides instead of the volume.

## 17. Exercises

1. Measure your verifier's selection accuracy. Compute the test-time ceiling it implies for your
   task.

2. Test a range of sample counts and find where you reach 80% of your ceiling. How far is that
   from the setting you use in production?

3. Compute the training-versus-sampling crossover for a target you currently miss. Does it matter
   at your volume?

4. Estimate gain, relevance and reuse for three adaptation scopes on your workload. Find the best
   point in the middle.

5. Benchmark your serving system with 1, 64 and 512 different adapters at a fixed batch size.
   Where does throughput break down?

6. Model the verifier decline from {{sec:15-advanced-concepts}}, where $v$ falls as the generator
   improves. Find the model quality at which test-time compute is worth the most.

## 18. Interview Questions

1. Should we train a better model or sample more?

2. We are sampling 1,024 times per request. What is that buying us?

3. Our accuracy target is above what sampling can reach. How would you know that in advance?

4. Where should the next dollar go: the sampler or the verifier?

5. We want to adapt the model to each user. What does that cost?

6. Why would test-time training that looks good in benchmarks collapse in production?

## 19. Research Questions

1. How does a verifier's quality drop as the generator it judges improves, measured on the same
   task?

2. Can search that learns from earlier attempts go above the independent-sampling ceiling, and by
   how much?

3. What does the real curve of relevance against volume look like for adaptation data across
   scopes?

4. How quickly does a per-user adaptation go stale in production, and what is the best refresh
   interval?

## 20. Chapter Summary

Test-time compute and training compute are two separate things you buy, each with a price. The
interesting fact about them is that only one has a ceiling.

A model at $3\times10^{23}$ FLOPs scores **0.7399**. Reaching 0.90 costs **4,687×** the training
compute or **11** samples. Reaching 0.97 costs $1.24\times10^{34}$ FLOPs, or is impossible by
sampling. That is because the test-time axis saturates at **0.9636**. The limit comes from the
verifier's quality, not the sampler's budget
({{eq:test-time-compute-has-a-ceiling-training-does-not}}). Sixteen samples deliver **77.9%** of
everything that axis can supply, so the interesting operating points are all small.

Below the ceiling the two axes barely compete. Reaching 0.90 costs **$1,262 million** to train and
**$0.000277** per request to think, crossing at **4.6 × 10¹² requests**
({{eq:the-axes-cross-at-a-quality-target}}). **The reason to train a better model is not cost —
it is that above the ceiling there is nothing else on the menu.** That makes verifier quality the
lever to pull: going from 0.55 to 0.95 moves the ceiling from **0.8830** to **0.9870**.

Spending test-time compute on adaptation instead brings a different set of constraints, but the
same shape of answer. The gain peaks on the **session** at **0.0779**. It is lower on the input
(**0.0414**) and on the corpus (**0.0383**), because relevance and volume pull in opposite
directions. Adaptation must amortise: it adds **6.9%** overhead at one reuse, and **0.6%** at forty
({{eq:adaptation-must-amortise-over-reuse}}).

And the constraint that really decides it is not compute. A batch can only share the weights its
members have in common. So rank-16 adapters cost **1.00×** throughput, while full-weight adaptation
costs **591×**: 24,750 tokens per second down to 42
({{eq:per-request-adaptation-forfeits-the-batch}}). **Test-time training is affordable exactly
to the extent that what you adapt is small.** Then staleness closes the loop. The reuse that pays
for an adaptation is the same reuse that wears it out, and the user scope's 0.0663 becomes
**0.0411**.

One idea runs through the whole chapter. Both halves are decided by something next to the
technique, not the technique itself. Sampling is decided by the verifier, not the sampler.
Adaptation is decided by the adapter's size in bytes, not the learning rule. In each case, the
published research improves the part that is not the bottleneck, and the real bottleneck is
cheaper to fix.

Carry forward: **the verifier sets the ceiling**, and **adapt something small, at session
scope**.

## 21. Further Reading

- {{cite:snell2024testtime}} — how to divide inference compute against model size.
- {{cite:brown2024monkeys}} — repeated sampling, coverage, and what selection does to it.
- {{cite:muennighoff2025s1}} — spending the test-time budget during training instead.
- {{cite:hu2021lora}} — the low-rank adapters that make adaptation at each scope possible to serve
  at all.
