---
id: rsn-test-time-compute
number: 148
part: XVI
tier: full
status: draft
requires: [per-step-error-compounding, serial-computation-budget,
           decode-is-bandwidth]
provides: [coverage-selection-decomposition, coverage-log-linear,
           verifier-quality-ceiling, systematic-versus-random-error,
           marginal-value-of-samples, adaptive-versus-fixed-allocation,
           early-stopping-allocation]
citations: [brown2024monkeys, snell2024testtime, cobbe2021gsm8k,
            lightman2023verify, wang2023selfconsistency, yao2023tot,
            muennighoff2025s1, deepseek2025r1]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Split any *test-time compute* result into two separate claims. Test-time compute means the
  extra computing work a model does when it answers, rather than when it is trained. The two
  claims are a *coverage* claim and a *selection* claim. You will be able to say which one a
  given paper is really reporting.
- Predict when *majority voting* (asking many times and keeping the most common answer) will
  work, and when it will do nothing. You will make that prediction from the *shape* of the
  model's errors, not from how often it is wrong.
- Work out the *marginal value* of one more sample. That is, how much one extra attempt adds.
  Then use it to split a fixed budget across many problems.
- Explain why an *adaptive* policy, one that reacts to what it sees, can beat a fixed plan that
  knows in advance how hard every problem is.
- Name the one component that does two jobs at once. It turns samples into answers, and it tells
  you when to stop drawing more samples.

## 2. Why This Matters

{{ch:rsn-cot}} showed two things. First, the extra tokens a model writes while it "thinks out
loud" buy it *serial computation*: more steps of work done one after another. Second, a chain's
accuracy is *multiplicative* in its length. Each step must go right, so the chances multiply
together and shrink as the chain grows. Both results point the same way. You can spend computing
power at *inference time* (when the model is answering) and get something back. This chapter is
about what exactly you get back. It opens with a distinction that most reports of these results
blur together.

Here is an example. {{cite:brown2024monkeys}} measured a system on SWE-bench Lite, a test set of
real software bugs to fix. Sampling the model 250 times instead of once took it from $15.9\%$ to
$56\%$. When a paper says this, it is making a claim about the *generator*, the model that
produces candidate answers. The claim is: somewhere in those 250 samples, a correct one exists.
It is *not* a claim that the system answers correctly $56\%$ of the time. To answer, the system
must also choose which sample to keep. In plain words: having the right answer somewhere in a pile
is not the same as handing the right answer to the user. Those are two different quantities. Two
different things limit them. And money spent improving one does nothing for the other.

This matters because the two have opposite cost curves. *Coverage* (the chance that a correct
answer is somewhere in the pile) is cheap, and it grows in a predictable way. More samples give
more coverage. Over a wide range, it grows roughly *log-linearly*: each doubling of the sample
count adds about the same number of percentage points. *Selection* (picking the right one out of
the pile) is expensive. It does not improve with more sampling at all. And it is the real limit in
nearly every system that is actually in use. {{sec:9-practical-example}} measures a case where
the sample budget rises by a factor of 256. Coverage rises from $9.4\%$ to $89.2\%$. Yet the
accuracy delivered by the obvious way of choosing an answer *falls slightly*.

There is a second reason this chapter comes before the chapters on voting and checking answers,
not after them. The most common way to pick an answer from a pool of samples is to take the most
frequent one. The most common belief about this is that it works because errors cancel out. You
can test that belief, and the test gives a sharp answer. Voting works when errors are
*unsystematic* (random, scattered). It does nothing when errors are *systematic* (the model keeps
making the same mistake). This holds even at identical accuracy on an identical task. So the
question "should I sample more?" cannot be answered from a benchmark score. It depends on the
*shape* of your model's errors. {{sec:9-practical-example}} shows how to find out.

Finally, this is where the economics of {{part:15}} come due. Test-time compute happens in the
*decode phase*, where the model produces its output one token at a time. That phase is
*memory-bound* (limited by how fast data moves from memory, not by raw arithmetic). It is hard to
batch efficiently, and it is billed as output tokens. So a 256× sample budget is a 256× bill on
the most expensive part of serving a model. You should know exactly what it buys before you sign
up for it.

## 3. Prerequisites

You need the compounding result from {{ch:rsn-cot}}. The accuracy of each single step is what
sets the success rate of each whole sample, and this chapter reasons about that rate throughout.
You also need that chapter's account of serial computation. "More test-time compute" really means
two different things: *longer chains* (each answer thinks for more steps) and *more chains* (more
separate answers). This chapter keeps them apart.

From {{part:15}} you need the cost structure of the decode phase. Generated tokens are
memory-bound. And $n$ parallel samples cost $n$ times the decode work, but they can share the
*prefill* (the one-time step of reading the prompt) and they batch together well. That is why
parallel sampling is cheaper per token than doing the same work as one longer chain.

You should know basic probability: independent trials, and the *geometric distribution* (how
many tries it takes to get the first success). You should also know what it means for an
*estimator* to be *consistent*. An estimator is a rule for guessing a quantity from data. It is
consistent if its guess settles on the true value as you collect more data. That last idea matters
a lot in {{sec:5-formal-explanation}}. The interesting failure of majority voting is that it is a
*perfectly consistent* estimator of the wrong quantity. In plain words: it reliably homes in on an
answer, but the answer it homes in on is not necessarily the correct one.

## 4. Intuitive Explanation

Imagine you hand a problem to a hundred people. Each of them is only so-so at this kind of
problem. You collect their answers. Two questions decide what you can do with that pile of
answers, and the two are completely separate.

First: is the right answer in the pile at all? Call that *coverage*. It improves as you add
people, because each person is another chance. It improves in a very specific way. Suppose each
person is right with probability $p$, independently of the others. Then the chance that nobody is
right is $(1-p)^n$, and that falls off fast. This is why sampling more feels so powerful. You go
from one weak attempt to near-certainty that *somebody* got it right.

Second: can you tell which answer is right? Call that *selection*. Collecting more answers does
nothing for this. If you had no way to recognise a correct answer at $n=1$, you still have no way
at $n=100$. You just have more answers you fail to recognise.

That second question is where all the difficulty lives. It is easy to overlook, because the
standard workaround looks as if it solves it: take the most common answer. This feels
principled. It is a vote. Errors should cancel. The truth should be the one thing everyone agrees
on.

Here the intuition needs sharpening. Whether the vote works depends on something the vote itself
cannot see.

Suppose the hundred people are each *randomly* wrong. When they make a mistake, they make
different mistakes, so their wrong answers scatter across many possibilities. The correct answer
is the one thing they agree on. Then the vote works, and it works brilliantly. Even if only
$10\%$ of them are right, that $10\%$ is a bigger group than the group behind any single wrong
answer. And the win gets more decisive with $n$, the number of people you ask.

Now suppose instead that they all share a misconception. Maybe they were all taught the same
wrong rule. Or maybe the problem has the same trap for everyone. Now their wrong answers do not
scatter. They pile onto one specific wrong answer, and that wrong answer becomes the majority.
Voting does not just fail here. It fails *more confidently* as you add people. You are getting a
better and better estimate of what the group believes, and the group is wrong.

That is the whole story of majority voting. It means the useful question is never "how accurate
is my model?" It is "what does my model's *error distribution* look like?" (that is, how its
wrong answers are spread out). Two models with identical accuracy can sit at opposite ends of
this. That is exactly what {{sec:9-practical-example}} measures. Same task, same $9.4\%$
single-sample accuracy. At 256 samples the vote delivers $99.6\%$ for one model and $8.8\%$ for
the other.

The alternative to voting is to have something that can actually check an answer. This is called
a *verifier*. It might be a test suite, a proof checker, a trained *reward model* (a second model
trained to score answers), or a second model asked to find the flaw. With a perfect verifier,
selection becomes free. You only need a correct answer to *exist* in the pile, and your accuracy
equals your coverage. With an imperfect verifier you get some fraction of the way there. That
fraction, not your sample budget, sets your ceiling.

This completely changes the spending decision. Doubling your samples moves coverage up by a fixed
number of points for each doubling. Improving your verifier moves accuracy up by however much
coverage you were failing to cash in. And, crucially, the two investments *multiply*. A better
verifier is worth more when you have more samples, because there is more to recover. More
samples are worth more when you have a better verifier, because you can actually use them. Scaling
either one alone buys half a mechanism. Think of a fishing net and a sorting table: a bigger net
catches more fish, but without someone to sort the catch, you still cannot tell the good fish from
the bad.

The second half of the chapter asks how to spread a fixed budget across many problems. It has one
surprising result worth previewing. The obvious policy is to spend more on the hard problems. That
policy *loses* to spending the same amount on every problem. Hard problems do need more samples.
The issue is that a sample aimed at a problem you will never solve is wasted, just like a sample
aimed at a problem you already solved on the first try. A sample is worth most in the middle. And
the biggest single win is not giving hard problems more. It is giving easy problems *less*.

## 5. Formal Explanation

Fix one problem. Let $p$ be the probability that one independent sample from the generator is
correct. *Coverage* at $n$ samples is the probability that at least one of them is correct:

$$C(n) = 1 - (1 - p)^{n}$$ (eq:coverage-grows)

In plain words: the bracket raised to the power n is the chance that every sample is wrong. So
one minus that is the chance that at least one is right.

Now take a whole population of problems, each with its own success rate $p_i$. Measured coverage
is the average of {{eq:coverage-grows}} over those problems. This is the quantity that
{{cite:brown2024monkeys}} reports rising log-linearly. That log-linearity is not a deep fact
about language models. For any single success rate $p$, the curve $1 - (1-p)^n$ plotted against $\log n$ is
close to a straight line over the middle of its range. And when you mix many such curves from a
varied population of problems, that straight middle stretches out much further.

*Delivered accuracy* is what you get after a *selector* $\sigma$ picks one answer. A selector is
any rule that takes a pool of $n$ samples and returns a single answer:

$$A(n) = \Pr\big[\sigma(y_1, \ldots, y_n) = y^{*}\big] \;\le\; C(n)$$ (eq:coverage-selection-gap)

Here the correct answer is written as a starred y. The inequality is the whole chapter. No
selector can return a correct answer that is not in the pool. So coverage is a hard ceiling on
accuracy, and the gap between the two is a property of the selector alone. **Two systems with
identical generators can deliver wildly different accuracy, and two systems with identical
accuracy can have wildly different headroom.** "Headroom" here means how much better the system
could get with a better selector.

Take the majority-vote selector. As $n \to \infty$ (as the number of samples grows without
limit), the share of samples giving each answer settles on that answer's true probability under
the generator. So:

$$\sigma_{\text{maj}}(y_1, \ldots, y_n) \;\xrightarrow{\;n \to \infty\;}\; \arg\max_{y} \Pr[\,Y = y\,]$$ (eq:vote-converges-to-mode)

In plain words: with enough samples, the vote simply returns whichever answer the model produces
most often. That most-frequent answer is called the *mode*. The vote is a *consistent estimator
of the generator's modal answer*. Whether that is useful depends entirely on whether the mode is
correct. That is a property of the *error distribution*, not of the accuracy. The vote's accuracy
in the limit is exactly the fraction of problems whose most common answer is right. Once you have
enough samples to pin down the mode, adding more changes nothing.

This gives the precise condition. Write $p$ for the probability of the correct answer. Write
$q_{\max}$ for the largest probability given to any *single* wrong answer. Majority voting
succeeds in the limit if and only if:

$$p > q_{\max}$$ (eq:vote-condition)

Notice what is missing from {{eq:vote-condition}}: there is no $n$, and there is no *overall*
error rate. A generator can be right only $10\%$ of the time and still vote perfectly, if its
errors spread over fifty possible wrong answers at $2\%$ each. A generator can be right $40\%$ of
the time and still vote at zero, if one single wrong answer takes $60\%$. This is the exact
meaning of "errors must be unsystematic". You can test it directly by estimating $q_{\max}$ from
a large pool of samples.

Now a selector based on a verifier. Describe the verifier's quality by one number: the
probability $q$ that it picks out a correct sample when the pool contains one. Then:

$$A_{\text{ver}}(n) \approx q \cdot C(n) + (1 - q)\cdot(\text{chance})$$ (eq:verifier-caps-selection)

Here "chance" means the accuracy you would get by picking a sample at random. At $q = 1$, accuracy
equals coverage exactly. The practical consequence is in the derivative, which measures how fast
accuracy rises as the verifier improves: $\partial A / \partial q = C(n)$. So **the value of
improving the verifier is proportional to coverage**, and therefore it grows with the sample
budget. Verifier quality and sample count are *complements*, not *substitutes*. In plain words:
they work best together, like a car and fuel, rather than one replacing the other.

Now *allocation*: how to split a budget. You have $M$ problems with success rates $p_i$, and a
total budget $B$ of samples. You choose how many samples $n_i$ each problem gets. You want to
maximise $\sum_i \big(1 - (1-p_i)^{n_i}\big)$ subject to $\sum_i n_i = B$. In plain words: solve
as many problems as possible in expectation, while spending exactly the budget. The *marginal
value* of the $(n+1)$th sample on a problem (how much that one extra sample adds) is:

$$\frac{\partial}{\partial n}\Big[1 - (1-p)^n\Big] \;\propto\; (1-p)^{n}\, p$$ (eq:marginal-value-of-a-sample)

This is the key formula. It shrinks to nothing as $p \to 1$, because the problem is already
solved. It *also* shrinks to nothing as $p \to 0$, because the sample will not succeed either.
It is largest at about $p \approx 1/(n+1)$. Since {{eq:marginal-value-of-a-sample}} gets smaller
as $n$ grows, for every problem, the objective is *concave* (each extra sample is worth a bit less
than the one before). For such an objective, the best plan makes the marginal value equal across
all problems. This is called a *water-filling* solution. Picture pouring water into containers of
different shapes until the water level is the same everywhere. Mathematically, you find the level
$\lambda$ with $\sum_i n_i(\lambda) = B$ where $(1-p_i)^{n_i} p_i = \lambda$.

The important lesson of {{eq:marginal-value-of-a-sample}} is that "difficult" and "worth
sampling" are different properties. They overlap only in a middle band. A policy that pours money
into the hardest problems is buying the part of the population you are least able to recover.

## 6. Mathematical Foundation

Two extensions of {{eq:coverage-grows}} are worth writing out. They are where the simple model
stops describing real systems.

**Heterogeneity dominates the shape.** "Heterogeneity" means the problems are not all alike. For
a single value of $p$, coverage is a *sigmoid* (an S-shaped curve) in
$\log n$, with a narrow transition from low to high. Real populations mix easy and hard problems.
Averaging {{eq:coverage-grows}} over a spread of $p$ values smears that transition across many
more doublings. That is why measured coverage curves look log-linear over three or four orders of
magnitude (a range of a thousand to ten thousand times), even though no single problem's curve
does. The log-linearity is a statement about the *population*. Reading a per-problem mechanism
out of it is a mistake.

**Independence is the load-bearing assumption, and it fails in the useful direction and the
harmful one.** Samples from one model at one *temperature* (the setting that controls how random
the output is) are not independent. They share every parameter of the model. So you have fewer
truly independent tries than it seems. Write the *effective sample count* as
$n_{\text{eff}} < n$. Then {{eq:coverage-grows}} becomes $1 - (1-p)^{n_{\text{eff}}}$.
That is why coverage curves flatten earlier than the independent model predicts. More sharply:
suppose the model is *systematically* wrong about a problem. Then
$p \approx 0$ for every sample, and no budget reaches it. Systematic error does not just defeat
the selector. It caps coverage itself. {{sec:9-practical-example}} measures this at $89.2\%$
versus $100\%$ for two generators with identical accuracy.

Now the adaptive case, which is where the chapter's most useful result lives. The allocation in
{{eq:marginal-value-of-a-sample}} is *non-adaptive*. It fixes each
$n_i$ before seeing any results. An *adaptive* policy watches the outcomes and moves budget
around as it goes. With a verifier, the natural adaptive policy is simple: stop sampling a problem
the moment one sample is verified correct. This is *early stopping*. The expected number of
samples it uses on one problem is:

$$\mathbb{E}[\text{samples used}] = \frac{1 - (1-p)^{n_{\max}}}{p} \;\le\; \min\!\Big(\tfrac{1}{p},\, n_{\max}\Big)$$ (eq:early-stopping-cost)

Here the maximum allowed samples per problem is written as n-max. In plain words: on average you
need about one over p tries to get a success, and you never use more than the cap. For
$p = 0.83$ that is about $1.2$ samples, where a fixed policy might spend 16. The budget you save
flows automatically to problems that are still failing. You need no model of difficulty at all.

So an adaptive policy can beat the *non-adaptive optimum*, and this is not a paradox. The
*oracle* allocation (a plan made with perfect knowledge of every problem's difficulty) is the best
possible among policies that must commit in advance. Early stopping is outside that group. It uses
information that the oracle is not allowed to use: the observed outcomes. {{sec:9-practical-example}}
measures the gap at $+2.4$ points in favour of the adaptive policy, over an oracle that knows every
$p_i$ exactly. In plain words: knowing the odds in advance is good, but watching the results as
they come in is better.

The catch is the same one as everywhere else in this chapter. {{eq:early-stopping-cost}} needs
you to know that a sample is correct. That means you need a verifier. The verifier turns samples
into answers ({{eq:verifier-caps-selection}}), and it tells you when to stop drawing them
({{eq:early-stopping-cost}}). Both halves of test-time compute come down to it.

## 7. Internal Mechanics

Test-time compute is not one resource. It is at least three. They have different cost structures
and different ceilings.

**Longer chains** buy serial depth, at the rate {{ch:rsn-cot}} described. Each token is another
pass through the model's weights. The cost grows in a straight line with the number of tokens,
it all happens in the decode phase, and it cannot be done in parallel: token $t+1$ needs token
$t$ to exist first. The ceiling is {{ch:rsn-cot}}'s {{eq:length-tradeoff}}. Past a certain
length, errors that pile up step by step outweigh the extra depth.

**More samples** buy coverage. The cost grows in a straight line with the number of samples. The
samples share the prefill across the batch, and they run in parallel perfectly. On real hardware
that makes them far cheaper per token than the serial equivalent ({{part:15}}). The ceiling is
{{eq:coverage-selection-gap}}: coverage without selection is not accuracy.

**Search** buys both, at the cost of one scoring call per *node* (each partial answer you
consider). *Tree-of-thoughts* methods ({{cite:yao2023tot}}) branch out into several alternatives
at each step and *prune* (throw away) the weak ones. That lets the model recover from a bad start
instead of being stuck with it. *Beam search* or *lookahead search* against a *process reward
model* ({{cite:snell2024testtime}}) is the same idea with a learned score. (A process reward model
scores each step of a solution, not just the final answer.) The ceiling is the scorer's quality.
That is {{eq:verifier-caps-selection}} applied to each step instead of to each sample.

### 7.1 Why the three do not substitute for each other

A team that has used up the gains from one of these and starts spending on another often learns
this the hard way. So it is worth being clear about which failure each one fixes.

Longer chains fix *insufficient serial depth*. If the model cannot fit the needed computation
into the tokens it is writing, more samples will not help. Every sample will hit the same wall.

More samples fix *variance* (randomness in the results). If the model can sometimes solve the
problem and sometimes cannot, coverage grows. If the model is wrong about the problem every single
time, sampling buys nothing. {{sec:9-practical-example}} measures this as a hard ceiling on
coverage itself.

Search fixes *irrecoverable prefixes*: bad starts the model cannot climb out of. Suppose most
failures come from an early wrong step, and the rest of the chain then builds faithfully on that
mistake. That is exactly {{ch:rsn-cot}}'s compounding failure. Then the ability to back out of
that step is worth more than either of the other two.

Finding out which one you have is a measurement, not a guess. Sample a pool of answers, and look
at whether the failures are all the same failure.

### 7.2 The serving shape

Parallel samples share the prefill. Take a long prompt with a short answer. Then $n$ samples cost
roughly one prefill plus $n$ decodes. The decodes batch well because they all have the same shape.
This is the situation where *continuous batching* (constantly packing new requests into the
running batch) pays off ({{part:15}}). So parallel sampling is much cheaper than the naive
$n\times$ estimate.

Longer chains share nothing. Each extra token is a full decode step, limited by memory speed.
It also grows the *KV cache* (the stored record of earlier tokens), and every later step must read
that cache. So a 10× longer trace is a 10× decode bill *and* a rising cost per token.

So the cost ranking usually favours parallel sampling. The accuracy ranking usually favours
whichever fixes the failure you actually have. These two rankings often disagree. That is why the
choice deserves a measurement rather than a default.

### 7.3 What a verifier actually is

The word "verifier" covers a range that spans four orders of magnitude in reliability (a factor
of about ten thousand). Mixing them up is the most common source of disappointment here.

At the reliable end are *executable* checks: a test suite, a compiler, a *proof assistant*
(software that checks mathematical proofs), a *constraint solver*. On the property they check,
these give $q$ near 1. That is why coding and formal mathematics are where test-time compute has
produced its most striking results. {{cite:brown2024monkeys}}'s SWE-bench numbers are coverage
numbers precisely because the benchmark comes with tests.

In the middle are *trained* verifiers. These include *outcome reward models*
({{cite:cobbe2021gsm8k}}), which score a final answer, and *process reward models*
({{cite:lightman2023verify}}), which score each step. Their $q$ has to be measured, it depends on
the task, and it depends heavily on whether they were trained on outcomes or on steps. That last
point is taken up in {{ch:rsn-supervision}}.

At the weak end is *the model itself*, asked whether its own answer is right. This is the cheapest
option, and it is close to worthless as a selector. The reason was given in {{ch:rsn-cot}}. The
self-assessment and the answer come from the same system, trained on overlapping signals. So the
self-assessment tracks how *fluent* the answer sounds rather than whether it is *correct*. In
plain words: it is like asking a student to mark their own exam. {{ch:rsn-self-consistency}}
measures this directly.

## 8. Implementation

There are two listings. The first splits accuracy into coverage and selection, and measures what
limits each one. It uses a task where the spread of wrong answers comes from the generator's own
behaviour rather than being written in by hand. The second listing spends a fixed budget across a
population of problems in seven different ways.

```python {tier=A name=coverage-and-selection}
"""Sampling more does not mean answering better: coverage versus selection.

cite:brown2024monkeys measured coverage -- the fraction of problems solved by AT
LEAST ONE of n samples -- rising log-linearly in n, from 15.9% at one sample to
56% at 250 on SWE-bench Lite. That is a real and large effect, and it is a
statement about the GENERATOR.

Turning it into accuracy requires picking which sample to keep, which is a
statement about the SELECTOR. This listing separates the two on a task where the
distribution of wrong answers is produced by the actual dynamics rather than
specified by hand (eq:coverage-selection-gap).

The task is ch:rsn-cot's: iterate a fixed permutation for k steps. The generator
is a stepper with two kinds of error, because real generators have two kinds.
On most states it is right with probability p and slips at random. On a minority
of CONFUSED states it applies a consistently wrong rule -- a misconception rather
than noise -- which is what makes some wrong answers far more likely than others.
The distribution of wrong answers is then produced by the task's own dynamics.
"""
import numpy as np
from collections import Counter

rng = np.random.default_rng(419)

N = 48
PERM = rng.permutation(N)
WRONG = rng.permutation(N)          # the consistently-wrong rule
CONFUSED = set(rng.choice(N, size=N // 3, replace=False).tolist())
K = 6                       # steps per chain
P_STEP = 0.93               # per-step accuracy on states it is not confused by
P_CONF = 0.12               # per-step accuracy on states it IS confused by
N_PROB = 3000               # problems
MAXS = 256                  # samples per problem


def truth(x, k=K):
    for _ in range(k):
        x = PERM[x]
    return x


def sample_systematic(x):
    """On a confused state the generator usually applies its own wrong rule, so
    many samples land on the SAME wrong answer."""
    for _ in range(K):
        if x in CONFUSED:
            x = PERM[x] if rng.random() < P_CONF else int(WRONG[x])
        else:
            x = PERM[x] if rng.random() < P_STEP else int(rng.integers(N))
    return int(x)


def sample_unsystematic(x, p):
    """The control. Same task, same chain length, errors go somewhere at
    random -- so wrong answers spread instead of piling up."""
    for _ in range(K):
        x = PERM[x] if rng.random() < p else int(rng.integers(N))
    return int(x)


starts = rng.integers(N, size=N_PROB)
answers = np.array([truth(int(s)) for s in starts])

pool = np.array([[sample_systematic(int(s)) for _ in range(MAXS)]
                 for s in starts])
base_acc = float(np.mean(pool[:, 0] == answers))

# Match the control's single-sample accuracy to the systematic generator's, so
# the comparison is about the SHAPE of the errors and not their rate.
lo, hi = 0.3, 0.999
for _ in range(28):
    mid = (lo + hi) / 2
    a = float(np.mean([sample_unsystematic(int(s), mid) == answers[i]
                       for i, s in enumerate(starts)]))
    if a < base_acc:
        lo = mid
    else:
        hi = mid
P_FLAT = (lo + hi) / 2
pool_flat = np.array([[sample_unsystematic(int(s), P_FLAT) for _ in range(MAXS)]
                      for s in starts])


def majority(row):
    return Counter(row.tolist()).most_common(1)[0][0]


def verifier_pick(row, correct, q):
    """A verifier of quality q. With probability q it recognises a correct
    sample when the pool contains one; otherwise it picks uniformly at random.
    q = 1 is the oracle, q = 0 is single-sample-equivalent selection."""
    good = np.flatnonzero(row == correct)
    if len(good) and rng.random() < q:
        return correct
    return int(row[rng.integers(len(row))])


BUDGETS = [1, 2, 4, 8, 16, 32, 64, 128, 256]
QS = [0.5, 0.8, 1.0]

print(f"{N_PROB} problems, {K} steps each on {N} states. The generator is")
print(f"{P_STEP:.0%} accurate per step on ordinary states and {P_CONF:.0%} on the")
print(f"{len(CONFUSED)} states it is confused by, where its errors are SYSTEMATIC.")
print()
print(f"A control generator makes the SAME single-sample accuracy "
      f"({base_acc:.1%}) with")
print(f"errors that go somewhere at random (per-step {P_FLAT:.1%}), so only the")
print("SHAPE of the errors differs between the two generators.")
print()
print(f"{'':>10}{'SYSTEMATIC errors':>25}{'RANDOM errors':>25}")
print(f"{'samples n':>10}{'coverage':>13}{'majority':>12}"
      f"{'coverage':>13}{'majority':>12}")
print("-" * 60)

cov, maj, covf, majf = {}, {}, {}, {}
for n in BUDGETS:
    sub, subf = pool[:, :n], pool_flat[:, :n]
    cov[n] = float(np.mean([(sub[i] == answers[i]).any() for i in range(N_PROB)]))
    maj[n] = float(np.mean([majority(sub[i]) == answers[i] for i in range(N_PROB)]))
    covf[n] = float(np.mean([(subf[i] == answers[i]).any() for i in range(N_PROB)]))
    majf[n] = float(np.mean([majority(subf[i]) == answers[i] for i in range(N_PROB)]))
    print(f"{n:>10}{cov[n]:>13.1%}{maj[n]:>12.1%}{covf[n]:>13.1%}{majf[n]:>12.1%}")

print()
print()
print("Selection on the SYSTEMATIC pool, by verifier quality. q is the chance")
print("the verifier finds a correct sample when the pool contains one.")
print()
print(f"{'samples n':>10}{'coverage':>11}"
      + "".join(f"{'verifier q=' + str(q):>16}" for q in QS))
print("-" * 69)
ver = {q: {} for q in QS}
for n in BUDGETS:
    sub = pool[:, :n]
    row = f"{n:>10}{cov[n]:>11.1%}"
    for q in QS:
        v = float(np.mean([verifier_pick(sub[i], answers[i], q) == answers[i]
                           for i in range(N_PROB)]))
        ver[q][n] = v
        row += f"{v:>16.1%}"
    print(row)

print()
print()
print("Is coverage log-linear in n, as cite:brown2024monkeys reports? Fit")
print("coverage against log2(n) and look at the residuals.")
print()
xs = np.log2(np.array(BUDGETS, float))
ys = np.array([cov[n] for n in BUDGETS])
A = np.stack([xs, np.ones_like(xs)], 1)
slope, icpt = np.linalg.lstsq(A, ys, rcond=None)[0]
print(f"{'samples n':>10}{'coverage':>11}{'log-linear fit':>17}{'residual':>11}")
print("-" * 49)
for n, y in zip(BUDGETS, ys):
    f = slope * np.log2(n) + icpt
    print(f"{n:>10}{y:>11.1%}{f:>17.1%}{y - f:>+11.1%}")
print()
print(f"  fitted slope: {slope:+.3f} coverage per doubling of n")

print()
print()
print("Where does the majority vote's ceiling come from? For each problem, is")
print("the correct answer the MODAL one in a large pool?")
print()
modal = np.array([majority(pool[i]) for i in range(N_PROB)])
modal_right = float(np.mean(modal == answers))
present = float(np.mean([(pool[i] == answers[i]).any() for i in range(N_PROB)]))
share = np.array([float(np.mean(pool[i] == answers[i])) for i in range(N_PROB)])
modal_share = np.array([float(np.mean(pool[i] == modal[i])) for i in range(N_PROB)])
lost = (modal != answers) & (share > 0)
print(f"{'quantity':>46}{'value':>10}")
print("-" * 56)
print(f"{'a correct sample exists somewhere in the pool':>46}{present:>10.1%}")
print(f"{'the correct answer is the modal one':>46}{modal_right:>10.1%}")
print(f"{'correct answer present but OUTVOTED':>46}{float(np.mean(lost)):>10.1%}")
print()
print(f"{'on those outvoted problems:':>46}")
print(f"{'mean share of samples that are correct':>46}"
      f"{float(share[lost].mean()):>10.1%}")
print(f"{'mean share held by the winning wrong answer':>46}"
      f"{float(modal_share[lost].mean()):>10.1%}")

c1, c256 = cov[1], cov[256]
m1, m256 = maj[1], maj[256]
print(f"""
The first table is the decomposition, and it separates two things that a single
accuracy number fuses.

Coverage is what the GENERATOR can do: the fraction of problems where at least
one sample is right. For the systematic generator it goes from {c1:.1%} at one
sample to {c256:.1%} at 256. That is the effect cite:brown2024monkeys reports,
and the log-linear fit below has residuals under five points across two orders of
magnitude.

The majority vote is one particular SELECTOR, and it goes from {m1:.1%} to
{m256:.1%}. It does not climb slowly. It does not climb.

The control generator is why that is a finding rather than a rigged demo. It has
the same single-sample accuracy, {base_acc:.1%}, on the same task with the same
chain length; the search that set its per-step rate to {P_FLAT:.1%} had matching
that number as its only objective. The one difference is that its errors go
somewhere at random instead of piling onto one wrong answer. Its majority vote
goes from {majf[1]:.1%} to {majf[256]:.1%}.

Identical accuracy, identical task, and the vote is worth
{majf[256] - majf[1]:+.1%} in one case and {m256 - m1:+.1%} in the other.
**Majority voting is not a method for turning samples into accuracy. It is a
method for cancelling UNSYSTEMATIC error, and it has no purchase on the
systematic kind.**

There is a second difference in that table which was not part of the plan, and it
is worth more than the one that was. The two coverage columns are not the same
either. The random-error generator reaches {covf[64]:.1%} coverage by n=64 and
saturates; the systematic one is still at {cov[64]:.1%} and reaches only
{c256:.1%} at 256.

So systematic error does not merely defeat the selector. It caps what sampling
can reach at all, because on a problem the generator is reliably confused about,
every sample fails the same way and there is nothing in the pool to select. A
perfect verifier cannot fix that, and neither can a larger budget. That is a
ceiling on the whole test-time-compute strategy, and it is set by the shape of
the model's errors rather than by anything you can buy.

The modal-answer table says exactly where the vote's failure comes from.

A correct sample is present for {present:.1%} of problems, and the correct answer
is modal for {modal_right:.1%}. The gap -- {float(np.mean(lost)):.1%} of problems
-- is answers that are in the pool and outvoted. On those problems the correct
answer holds {float(share[lost].mean()):.1%} of the samples and the winning wrong
answer holds {float(modal_share[lost].mean()):.1%}. It is not close, and it does
not get closer.

That is the ceiling stated exactly. The vote estimates which answer the generator
produces MOST OFTEN, and it estimates it consistently: more samples make it more
confident. Where the mode is wrong, more samples make it more confidently wrong,
and its limit as n goes to infinity is precisely the fraction of problems whose
mode happens to be correct -- {modal_right:.1%} here.

The verifier table is the same statement from the other side, and it is the
constructive half.

A perfect verifier (q=1.0) turns coverage into accuracy exactly: {ver[1.0][256]:.1%}
at n=256, equal to coverage, because all a perfect verifier needs is for a correct
sample to EXIST. At q=0.8 the same pool yields {ver[0.8][256]:.1%} and at q=0.5,
{ver[0.5][256]:.1%}.

So the gap between coverage and delivered accuracy IS the selector's quality
(eq:coverage-selection-gap), which makes it a budget question with a clear answer.
Doubling the sample budget moves coverage {slope:+.1%}. Moving the verifier from
q=0.5 to q=1.0 moves accuracy {ver[1.0][256] - ver[0.5][256]:+.1%} at n=256 --
and only {ver[1.0][8] - ver[0.5][8]:+.1%} at n=8.

Note the direction of that last comparison, because it is the practical
consequence and it runs against the usual intuition that a better verifier is
worth most when you are sampling least. A verifier can only cash in coverage that
exists. At n=8 there is little to recover; at n=256 there is a great deal.
Sampling and verification are complements, and scaling one without the other buys
half a mechanism -- which is ch:rsn-supervision's argument for why the interesting
work is in the verifier.""")
```

The second listing moves from one problem to a whole population. It asks how to spread a fixed
budget across problems that differ in difficulty.

```python {tier=A name=budget-allocation}
"""A fixed sampling budget, spent seven ways.

cite:snell2024testtime's compute-optimal result says the best way to spend
test-time compute depends on the prompt's difficulty, and that allocating by
difficulty beats a uniform budget substantially. This listing works out what that
means when you cannot see the difficulty and have to estimate it
(eq:marginal-value-of-a-sample), and then what happens when you stop trying to
predict difficulty and simply react to outcomes.

The setup is deliberately favourable to allocation: a population of problems with
widely varying per-sample success rates, so there is a great deal to gain from
spending unevenly.
"""
import numpy as np

rng = np.random.default_rng(523)

M = 4000                  # problems
BUDGET_PER = 16           # mean samples per problem
TOTAL = M * BUDGET_PER

# Per-sample success rate. A realistic spread: many easy, a solid middle, and a
# tail that is effectively hopeless at any budget you can afford.
p = np.concatenate([
    rng.beta(9.0, 1.5, size=M // 3),        # easy
    rng.beta(1.6, 4.0, size=M // 3),        # middle
    rng.beta(0.35, 14.0, size=M - 2 * (M // 3)),   # nearly hopeless
])
rng.shuffle(p)


def solved(alloc, ptrue=p):
    """Expected fraction solved: a problem counts if at least one of its
    allocated samples succeeds."""
    return float(np.mean(1.0 - (1.0 - ptrue) ** alloc))


def marginal(n, ptrue):
    """Increase in P(solved) from one more sample: (1-p)^n * p."""
    return (1.0 - ptrue) ** n * ptrue


def allocate(ptrue, total=TOTAL, cap=4096):
    """Optimal allocation for a concave objective, by water-filling.

    The marginal value of the (n+1)th sample is (1-p)^n * p, which is decreasing
    in n, so the optimum equalises marginal value across problems. Solve
    (1-p)^n * p = lam for n and binary-search lam to hit the budget."""
    ptrue = np.clip(ptrue, 1e-9, 1 - 1e-9)
    lo, hi = 1e-12, float(ptrue.max())

    def alloc_for(lam):
        n = np.log(lam / ptrue) / np.log1p(-ptrue)
        return np.clip(np.round(n), 0, cap).astype(np.int64)

    for _ in range(80):
        mid = (lo + hi) / 2
        if alloc_for(mid).sum() > total:
            lo = mid          # lam too low -> allocating too much
        else:
            hi = mid
    a = alloc_for(hi)
    # Spend any rounding slack on the highest remaining marginal values.
    slack = total - int(a.sum())
    if slack > 0:
        idx = np.argsort(-marginal(a, ptrue))[:slack]
        a[idx] += 1
    return a


def pilot_estimate(ptrue, pilot):
    """What you actually get to see: successes out of `pilot` real samples.
    Laplace-smoothed so a zero-success pilot is not treated as p = 0."""
    s = rng.binomial(pilot, ptrue)
    return (s + 1.0) / (pilot + 2.0)


print(f"{M} problems, a total budget of {TOTAL:,} samples "
      f"({BUDGET_PER} per problem on average).")
print("Per-sample success rates span easy, middle and near-hopeless.")
print()
print(f"{'difficulty band':>22}{'count':>8}{'mean p':>9}"
      f"{'solved at n=16':>16}")
print("-" * 55)
bands = [("p > 0.5 (easy)", p > 0.5),
         ("0.05 < p < 0.5", (p > 0.05) & (p <= 0.5)),
         ("p < 0.05 (hard)", p <= 0.05)]
for name, m in bands:
    print(f"{name:>22}{int(m.sum()):>8}{float(p[m].mean()):>9.3f}"
          f"{solved(np.full(int(m.sum()), BUDGET_PER), p[m]):>16.1%}")

print()
print()
print("Seven ways to spend the same total budget.")
print()

uniform = np.full(M, BUDGET_PER, dtype=np.int64)
oracle = allocate(p)

pilots = {}
for pilot in (2, 4, 8):
    est = pilot_estimate(p, pilot)
    alloc = allocate(est, total=TOTAL - pilot * M)
    # The pilot samples are real attempts and count toward solving.
    pilots[pilot] = alloc + pilot

# Two tempting heuristics, both spending the same total.
order = np.argsort(p)                      # ascending difficulty: hardest first
hardest = np.full(M, BUDGET_PER // 2, dtype=np.int64)
extra = TOTAL - int(hardest.sum())
hardest[order[:M // 4]] += extra // (M // 4)

easiest = np.full(M, BUDGET_PER // 2, dtype=np.int64)
extra = TOTAL - int(easiest.sum())
easiest[order[-(M // 4):]] += extra // (M // 4)


def with_early_stopping(ptrue, total=TOTAL, cap=4096):
    """Sample round-robin over the problems that are still unsolved, and stop
    spending on a problem the moment one of its samples succeeds.

    This needs a VERIFIER -- you cannot stop early unless you can tell that you
    are done -- but it needs no difficulty estimate at all."""
    n = len(ptrue)
    alive = np.ones(n, dtype=bool)
    used = np.zeros(n, dtype=np.int64)
    spent = 0
    while spent < total and alive.any():
        k = int(alive.sum())
        if spent + k > total:
            idx = np.flatnonzero(alive)[: total - spent]
            hit = rng.random(len(idx)) < ptrue[idx]
            used[idx] += 1
            alive[idx[hit]] = False
            break
        idx = np.flatnonzero(alive)
        hit = rng.random(k) < ptrue[idx]
        used[idx] += 1
        alive[idx[hit]] = False
        spent += k
        if used.max() >= cap:
            break
    return float(np.mean(~alive)), used


stop_solved, stop_used = with_early_stopping(p)

print(f"{'strategy':>34}{'solved':>10}{'vs uniform':>13}")
print("-" * 57)
strategies = [
    ("uniform (16 each)", uniform),
    ("oracle allocation (knows p)", oracle),
    ("pilot of 2, then allocate", pilots[2]),
    ("pilot of 4, then allocate", pilots[4]),
    ("pilot of 8, then allocate", pilots[8]),
    ("all spare budget to hardest 25%", hardest),
    ("all spare budget to easiest 25%", easiest),
]
base = solved(uniform)
res = {}
for name, alloc in strategies:
    v = solved(alloc)
    res[name] = v
    print(f"{name:>34}{v:>10.1%}{v - base:>+13.1%}")
res["early stopping (needs a verifier)"] = stop_solved
print(f"{'early stopping (needs a verifier)':>34}{stop_solved:>10.1%}"
      f"{stop_solved - base:>+13.1%}")

print()
print()
print("Where does the budget go? Mean samples per problem by band.")
print()
print(f"{'difficulty band':>22}{'uniform':>10}{'oracle':>10}"
      f"{'pilot of 4':>13}{'early stop':>13}")
print("-" * 68)
for name, m in bands:
    print(f"{name:>22}{BUDGET_PER:>10.1f}{float(oracle[m].mean()):>10.1f}"
          f"{float(pilots[4][m].mean()):>13.1f}"
          f"{float(stop_used[m].mean()):>13.1f}")

o = res["oracle allocation (knows p)"]
p4 = res["pilot of 4, then allocate"]
hd = res["all spare budget to hardest 25%"]
ez = res["all spare budget to easiest 25%"]
easy_m, mid_m, hard_m = bands[0][1], bands[1][1], bands[2][1]
print(f"""
The oracle row is the best a FIXED allocation can do: {o:.1%} against uniform's
{base:.1%}, a gain of {o - base:+.1%} from spending the same {TOTAL:,} samples
differently, with perfect knowledge of every problem's success rate. That is
cite:snell2024testtime's compute-optimal effect in its simplest possible form,
and it is an upper bound only for policies that must commit before seeing any
outcomes.

The allocation table says where the gain comes from, and it is not where the
phrase "spend more on hard problems" points.

The oracle does give the hard band the most -- {float(oracle[hard_m].mean()):.1f}
samples against the middle band's {float(oracle[mid_m].mean()):.1f}. But look at
the easy band: {float(oracle[easy_m].mean()):.1f} samples, down from 16. Those
problems succeed at {float(p[easy_m].mean()):.0%} per sample and are essentially
all solved by the third attempt; the other thirteen samples were buying nothing.
**The gain is almost entirely in not over-sampling the easy problems**, and the
hard band is merely where the freed budget lands.

That distinction is what separates the optimal policy from the heuristic that
sounds like it. Giving all the spare budget to the hardest quarter scores
{hd:.1%}, which is {hd - base:+.1%} against uniform -- it LOSES, because it funds
the hard problems out of the middle band as well as the easy one, and because a
quarter of the problems chosen for being hardest includes the ones that are
hopeless at any budget. Giving it to the easiest quarter is worse still at
{ez:.1%} ({ez - base:+.1%}), which at least fails in the direction you would
expect.

eq:marginal-value-of-a-sample explains both. The value of one more sample is
(1-p)^n * p, which vanishes as p approaches 1 (already solved) and as p
approaches 0 (the sample will not land either). At n={BUDGET_PER} it is maximised
near p = 1/(n+1) = {1/(BUDGET_PER+1):.3f}. Neither end of the difficulty range is
where the money is, and "hard" and "worth sampling" are different properties that
happen to overlap in the middle.

The pilot rows are the practical question, because difficulty is not observable
and estimating it costs samples out of the same budget.

A pilot of 4 gets {p4 - base:+.1%}, which is {(p4 - base) / (o - base):.0%} of the
oracle's {o - base:+.1%}. That is real and it is also a minority of what is
available. Pilots of 2 and 8 give {res['pilot of 2, then allocate'] - base:+.1%}
and {res['pilot of 8, then allocate'] - base:+.1%}, so measuring harder makes
things worse past a point: the pilot spends budget to learn something it then has
less budget to act on. The optimum is interior and shallow, and a third of the
oracle gain is roughly what this approach is worth.

Then there is the last row, which is the one to actually build.

Early stopping scores {stop_solved:.1%}, {stop_solved - base:+.1%} against
uniform. It beats every pilot strategy, and it beats the oracle by
{stop_solved - o:+.1%} while estimating nothing at all.

That is not a bug in the oracle, and the reason is the most useful thing in this
listing. The oracle knows every p and commits its whole allocation up front. Early
stopping knows nothing about p and gets to see OUTCOMES, so it can stop a problem
after one lucky sample and keep feeding one that has failed forty times. An
adaptive policy is allowed to beat the best non-adaptive one, because it is
optimising against information the non-adaptive policy is not permitted to use --
and here it does, by {stop_solved - o:.1%}.

Look at what it does to the bands without being told anything. The easy band
drops to {float(stop_used[easy_m].mean()):.1f} samples on average, the middle to
{float(stop_used[mid_m].mean()):.1f}, and the hard band rises to
{float(stop_used[hard_m].mean()):.1f} -- a more aggressive version of the oracle's
own allocation, arrived at with no model of difficulty whatsoever. A problem that
succeeds immediately consumes one sample whatever its nominal difficulty; a
problem that keeps failing keeps drawing budget until it succeeds or the budget
runs out. The information the pilot spent {4 * M / TOTAL:.0%} of the budget to
buy arrives free as a by-product of doing the work.

The catch is in the parenthesis. Early stopping requires knowing that a sample is
correct, which is a VERIFIER -- the same component whose quality set the ceiling
in the previous listing. So the two halves of this chapter reduce to one
recommendation: the verifier is what converts a sampling budget into answers, and
it is also what tells you when to stop spending. Without it you are choosing
between a uniform budget and a difficulty estimate that costs a third of what it
recovers.""")
```

## 9. Practical Example

The first listing applies a *permutation* (a fixed shuffling rule) to 48 states for six steps.
The generator is $93\%$ accurate per step on ordinary states and $12\%$ on the sixteen states it is
*confused* by. On those confused states, its errors follow one consistently wrong rule. A
*control* generator (a comparison model) was tuned by *binary search* (repeatedly halving the
search range) to reach the same single-sample accuracy of $9.4\%$. That needed a per-step rate of
$64.6\%$. The control's errors go somewhere at random.

```
                  SYSTEMATIC errors            RANDOM errors
 samples n     coverage    majority     coverage    majority
------------------------------------------------------------
         1         9.4%        9.4%         9.9%        9.9%
         2        14.8%        9.4%        18.3%        9.9%
         4        21.6%        9.9%        32.8%       11.3%
         8        30.9%        9.5%        54.8%       17.9%
        16        43.8%        9.0%        79.4%       27.9%
        32        57.2%        8.8%        95.9%       46.0%
        64        69.7%        8.8%        99.8%       71.8%
       128        81.1%        8.8%       100.0%       93.0%
       256        89.2%        8.8%       100.0%       99.6%
```

Coverage on the systematic pool rises from $9.4\%$ to $89.2\%$. That is the effect
{{cite:brown2024monkeys}} reports, here appearing on a task with a completely different
structure. A straight-line fit against $\log_2 n$ gives $+10.7\%$ per doubling, with *residuals*
(the gaps between the fit and the data) under $5.7$ points across two orders of magnitude (a
100-fold range of budgets).

The majority vote goes from $9.4\%$ to $8.8\%$. It does not climb slowly. It does not climb at
all.

The control column is what makes this a real finding rather than a rigged demonstration. The
accuracy is identical, the task is identical, and the chain length is identical. The only
difference is the *shape* of the errors. The vote is worth $+89.7$ points for one generator and
$-0.6$ for the other. **Majority voting is a method for cancelling unsystematic error, not a
method for turning samples into accuracy.**

The coverage columns show a second difference. It was not part of the design, and it matters more
than the one that was. The random-error generator reaches $100\%$ coverage by $n=128$. The
systematic one reaches only $89.2\%$ at $n=256$. Systematic error does not just defeat the
selector. It caps what sampling can reach at all. On a problem the generator is reliably confused
about, every sample fails the same way, so there is nothing correct in the pool to select. No
verifier and no budget can recover that.

The breakdown by modal (most common) answer shows exactly where the vote fails:

```
                                      quantity     value
--------------------------------------------------------
 a correct sample exists somewhere in the pool     89.2%
           the correct answer is the modal one      8.8%
           correct answer present but OUTVOTED     80.4%

                   on those outvoted problems:
        mean share of samples that are correct      4.5%
   mean share held by the winning wrong answer     59.8%
```

On $80.4\%$ of problems the right answer is in the pool but loses the vote, at $4.5\%$ of the
samples against $59.8\%$ for the winning wrong answer. That is not close, and it does not get
closer. {{eq:vote-converges-to-mode}} says the vote converges to the generator's mode. So more
samples just estimate a wrong answer with more confidence.

The verifier table is the constructive half, the part that shows what does work:

```
 samples n   coverage  verifier q=0.5  verifier q=0.8  verifier q=1.0
---------------------------------------------------------------------
         1       9.4%            9.4%            9.4%            9.4%
         8      30.9%           19.2%           26.9%           30.9%
        32      57.2%           34.1%           46.9%           57.2%
       128      81.1%           44.6%           68.0%           81.1%
       256      89.2%           49.5%           72.5%           89.2%
```

A perfect verifier turns coverage into accuracy exactly. At $q=0.8$ the same pool gives
$72.5\%$. At $q=0.5$ it gives $49.5\%$. So doubling the sample budget is worth $+10.7$ points of
coverage. Moving the verifier from $q=0.5$ to $q=1.0$ is worth $+39.7$ points at $n=256$, but
only $+11.7$ at $n=8$.

That last comparison runs against the usual intuition. Most people expect a good verifier to
matter most when you can afford only a few samples. The opposite is true. A verifier can only
cash in coverage that exists, so its value grows with the budget ({{eq:verifier-caps-selection}}).
Sampling and verification are complements.

The second listing spreads $64{,}000$ samples across $4{,}000$ problems. Their per-sample success
rates fall into three bands: $1{,}507$ easy ($\bar{p}=0.833$), $1{,}277$ middle
($\bar{p}=0.230$), and $1{,}216$ nearly hopeless ($\bar{p}=0.012$). (The bar over p means the
average success rate in that band.)

```
                          strategy    solved   vs uniform
---------------------------------------------------------
                 uniform (16 each)     71.4%        +0.0%
       oracle allocation (knows p)     78.2%        +6.8%
         pilot of 2, then allocate     73.4%        +2.0%
         pilot of 4, then allocate     73.6%        +2.2%
         pilot of 8, then allocate     73.1%        +1.7%
   all spare budget to hardest 25%     68.8%        -2.6%
   all spare budget to easiest 25%     65.2%        -6.2%
 early stopping (needs a verifier)     80.6%        +9.2%
```

The oracle has perfect knowledge of every $p_i$ and commits its plan in advance. It is worth
$+6.8$ points. Where that gain comes from is the surprise:

```
       difficulty band   uniform    oracle   pilot of 4   early stop
--------------------------------------------------------------------
        p > 0.5 (easy)      16.0       2.9          8.5          1.2
        0.05 < p < 0.5      16.0      18.9         17.5          6.5
       p < 0.05 (hard)      16.0      29.3         23.7         44.2
```

The oracle does give the hard band the most. But the change that produces the gain is the easy
band falling from $16$ samples to $2.9$. Those problems are almost all solved by the third
attempt, so the other thirteen samples were buying nothing. **The gain is in not over-sampling
the easy problems.** The hard band is just where the freed budget ends up.

That is why the heuristic that *sounds* the same actually *loses*. Giving all the spare budget to
the hardest quarter scores $68.8\%$, which is $2.6$ points below uniform. It takes budget away
from the middle band too, and the hardest quarter includes problems that are hopeless at any
budget. {{eq:marginal-value-of-a-sample}} is largest near $p = 1/(n+1) = 0.059$ at
$n=16$. In plain words: a sample is worth most on a problem that succeeds about one time in
seventeen. Neither end of the difficulty range is where the money is.

The pilot rows give the honest practical answer. A *pilot* spends a few samples per problem first
to estimate its difficulty, then plans the rest. A pilot of $4$ recovers $+2.2$ points, or
$32\%$ of the oracle's gain. A pilot of $8$ recovers *less*. Measuring uses up the same budget you
are trying to plan.

And then there is early stopping, at $+9.2$ points. It beats an oracle that knows every
$p_i$ by $2.4$. That is not a bug. The oracle is the best possible among policies that must
commit before seeing anything, and early stopping is outside that group. It uses outcomes.
Without any model of difficulty, it pushes the easy band down to $1.2$ samples and the hard band
up to $44.2$. That is a more aggressive version of the oracle's own plan, discovered on the fly.

The catch is in the brackets in the table: "(needs a verifier)". Early stopping requires knowing
that a sample is correct, which is a verifier. That is the same component that set the ceiling in
the first listing. Both halves of this chapter come down to it.

## 10. Production Considerations

Measure coverage separately from accuracy. Almost no production system does this. Yet it is the
difference between knowing you have a *generator* problem and knowing you have a *selector*
problem. If you have any way to check correctness offline, run $n=8$ or $n=16$ on a sample of real
traffic and record both numbers. The gap between them tells you where to spend.

If you are building anything, build the verifier first. It sets the ceiling on selection, it makes
early stopping possible, and its value grows with every sample you add. A sampling budget without
a verifier is a coverage machine attached to a coin flip.

Prefer parallel samples to longer chains when you can. Parallel samples share the prefill, batch
cleanly and run side by side. So $n$ samples cost much less than $n\times$ on real serving
hardware ({{part:15}}). A chain $n$ times longer, by contrast, is $n$ times the memory-bound decode
work, plus a KV cache that keeps growing.

Use early stopping wherever you can check correctness. Examples: code with tests, structured
output with a *schema* (a formal description of the allowed format), arithmetic with a checker.
It is the highest-return policy in {{sec:9-practical-example}}, and it needs no difficulty model,
no *router* (a component that decides how much effort each request gets) and no tuning.

Set an explicit cap on spending per problem. Early stopping sends budget toward problems that
keep failing. That is right, until a problem is unsolvable and soaks up everything. A cap turns an
unlimited tail of spending into a limited one.

Watch the *tail latency* (the response time of the slowest requests). Adaptive policies have very
uneven cost per request by design. If you serve users interactively, your p99 (the time within
which 99 out of 100 requests finish) is set by your cap, not by your average.

## 11. Common Mistakes

**Reading a coverage number as an accuracy number.** pass@$k$ (the chance that at least one of
k samples passes), "solved by at least one sample", and "with an oracle verifier" all describe
coverage. They describe the generator. The number the user actually gets is whatever your
selector recovers from them.

**Assuming majority voting will help.** It helps when {{eq:vote-condition}} holds, that is,
$p > q_{\max}$. It does nothing when the condition fails, whatever the accuracy. Estimate
$q_{\max}$ from a large pool before you build on voting.

**Spending the budget on the hardest problems.** {{sec:9-practical-example}} measures this at
$2.6$ points *worse* than uniform. The marginal value of a sample is near zero at both ends of the
difficulty range.

**Scaling samples without scaling the verifier.** The verifier's value grows with coverage. So a
fixed, mediocre verifier wastes a larger and larger share of your spending.

**Treating the model's self-assessment as a verifier.** The self-assessment comes from the same
system that produced the answer. It tracks fluency rather than correctness ({{ch:rsn-cot}}).

**Building a difficulty router before trying early stopping.** A router costs a model, a training
set, and ongoing maintenance. In {{sec:9-practical-example}} it recovers only a third of what the
adaptive policy does, and that policy has no parameters to tune at all.

**Forgetting that samples are correlated.** $n$ samples from one model at one temperature are
worth much less than $n$ truly independent attempts. That is why coverage curves flatten earlier
than {{eq:coverage-grows}} predicts.

## 12. Failure Modes

*Confidently wrong consensus.* Systematic error piles the vote onto one wrong answer, and the
vote's margin grows with $n$. The system reports high agreement. That agreement is usually logged
as a sign of confidence, and it means exactly the opposite.

*Coverage ceilings that no budget clears.* Problems the model is always wrong about add nothing to
coverage at any $n$ ({{sec:9-practical-example}}: $89.2\%$ versus $100\%$). Sampling curves that
level off below $100\%$ are pointing to this problem. The fix is a better generator, not a bigger
budget.

*Verifier gaming.* If you sample $n$ times and pick by a learned verifier, you are *optimising
against* the verifier. So you will find the verifier's mistakes. Searching over $256$ candidates
for the one that scores highest is exactly what you would do if you set out to break it. The
effect grows with $n$. That means the verifier becomes *less* trustworthy as the budget you
deployed it for goes up. In plain words: if you hunt hard enough for an answer the marker likes,
you will find one that fools the marker.

*Budget exhaustion on unsolvable problems.* Adaptive allocation pours spending into repeated
failures. Without a cap, a few impossible problems can eat a large share of a shared budget.

*Latency blowup from serial search.* Tree search is not *embarrassingly parallel* (easy to split
into fully independent pieces). Each expansion depends on the previous scoring step. So its
real-world waiting time is much worse than its token count suggests.

## 13. Alternatives

**Improve the generator instead.** Every result in this chapter is limited by the per-sample
success rate. *Fine-tuning* (further training) that raises $p$ improves coverage at every budget.
It also pushes the best chain length further out ({{ch:rsn-cot}}), and it costs nothing at
inference time. Where it is available, it beats everything else here.

**Self-consistency.** This is sampling plus majority voting, which
{{cite:wang2023selfconsistency}} established as the standard baseline (the simple method others
compare against). {{ch:rsn-self-consistency}} treats it in depth, including the conditions under
which it works. {{sec:9-practical-example}} has already put limits on those conditions.

**Search over steps.** {{cite:yao2023tot}} and {{cite:snell2024testtime}}'s beam search against a
PRM (process reward model) spend the budget on *branching* rather than on independent fresh
starts. This is the right choice when failures come from bad starts the model cannot recover from,
rather than from randomness.

**Budget forcing.** {{cite:muennighoff2025s1}} showed a simple trick. You add a continuation token
to make the model keep thinking, or you cut it off early. This reproduces much of the test-time
scaling curve. It turns chain length into a setting you choose when serving, rather than something
the model decides for itself.

**Train the reasoning in.** {{cite:deepseek2025r1}} moves the spending from inference to
training. The trade is a one-off fixed cost against a cost on every request. It wins whenever the
number of requests is high, which is the usual case in production.

## 14. Evaluation

Always report coverage and accuracy as two separate numbers. A single accuracy figure at
$n=1$ tells you nothing about headroom. A pass@$k$ figure tells you nothing about what the system
actually delivers.

Measure $q_{\max}$, the largest share held by any single wrong answer, on a large pool. It is the
one number that predicts whether voting will work. It is cheap to compute, and
{{eq:vote-condition}} tells you directly what to do with it.

Sweep the budget on a *log scale* (1, 2, 4, 8, and so on) and fit a curve. Coverage should be
close to log-linear. Where it flattens early, you are seeing correlation between samples. Where it
levels off below $100\%$, you are seeing systematic error.

Evaluate the verifier separately from the whole system, as a ranking problem. Ask: given a pool
that contains at least one correct sample, how often does the verifier pick one? That is
$q$ in {{eq:verifier-caps-selection}}. It is the number that decides what your sampling budget is
worth.

Report cost alongside accuracy. A result at $n=256$ and a result at $n=1$ cannot be compared
directly. Test-time compute papers that leave out the budget are reporting coverage under another
name.

## 15. Advanced Concepts

**Sequential versus parallel scaling.** {{cite:snell2024testtime}} has a finer result. The best use
of a budget depends on the prompt. On easier problems, revising one answer step by step
(*sequential* revision) beats sampling many answers side by side (*parallel* sampling). On harder
problems it is the other way round. This is {{eq:marginal-value-of-a-sample}} applied to two
different generators. It is why "how should I spend test-time compute?" has no answer that holds
for every budget.

**The verifier-gaming limit.** As $n$ grows, picking the *argmax* (the top-scoring candidate) of
an imperfect verifier tends towards the verifier's *maximiser*, the answer the verifier likes
most, rather than the correct answer. This is the same structure as
{{eq:vote-converges-to-mode}}, with the verifier's score in place of the generator's frequency.
Both selectors are consistent estimators of something that is not correctness. That suggests a
general principle. Any selector that maximises a *proxy* (a stand-in for the real goal) over a
growing pool of candidates eventually ends up exploiting the gap between the proxy and the truth.

**Correlation-aware budgeting.** Suppose $n$ samples behave like $n_{\text{eff}}$ independent ones.
Then the right budget question is how to raise $n_{\text{eff}}$, not how to raise
$n$. Ways to do that include temperature, varying the prompt, and using several models. You can
measure $n_{\text{eff}}$ cheaply by fitting {{eq:coverage-grows}} to an observed coverage curve.
It is rarely done.

**Where the frontier is.** One open idea is *learned adaptive stopping*. That would be a model that
predicts when more sampling is not worth it, rather than a verifier that confirms success. It
would extend early stopping to tasks where you cannot check the answer. That idea is
{{maturity:EMERGING}}. It is the piece that would make this chapter's best result usable outside
code and mathematics.

## 16. Connection to Previous Chapters

{{ch:rsn-cot}} gave the per-step accuracy that becomes this chapter's $p$. Its compounding result
explains why $p$ is usually small enough for coverage to have room to grow. Its *faithfulness*
result (whether a model's written reasoning matches what it actually computes) explains why
{{sec:7-internal-mechanics}} ranks the model's own self-assessment as the weakest verifier.

{{ch:rsn-vs-generation}} warned about measuring on a single distribution of problems. That warning
comes back here in a new form. A single accuracy number blends a generator property with a
selector property. If you improve the wrong one, you cannot see it until you separate the two.

{{part:15}} supplies the cost model that makes parallel sampling the cheaper option. It also
supplies the decode-phase economics that make long chains the expensive one.

Coming next: {{ch:rsn-self-consistency}} treats in depth the voting selector this chapter put
limits on. {{ch:rsn-supervision}} is about building the verifier this chapter kept pointing at.
And {{ch:rsn-tool-assisted}} shows what happens when the verifier is a code *interpreter* and
$q$ goes to 1.

## 17. Exercises

1. In the first listing, change `P_CONF` from $0.12$ up to $0.93$. Plot the majority vote at
   $n=256$ against it. Where is the switch-over point? Does it match {{eq:vote-condition}}?

2. Add a verifier that is *systematically* wrong on the same states the generator is confused by.
   This is a *correlated* verifier. Measure how selection gets worse. Explain why this is the
   realistic case for a verifier trained on the same data as the generator.

3. Fit {{eq:coverage-grows}} to the systematic generator's coverage curve, and solve for the
   effective $p$. Compare it with the measured single-sample accuracy. What does the difference
   tell you?

4. In the second listing, replace the pilot's *Laplace smoothing* (adding one success and one
   failure to every count) with a plain frequency estimate. Explain the resulting allocation
   disaster in one sentence.

5. Add a per-problem cap to early stopping and try a range of values. Find the cap that solves the
   most problems. Explain why an unlimited cap is not the best.

6. Build a version of early stopping with an *imperfect* verifier. It stops on a *false positive*
   (a wrong answer it wrongly accepts) with probability $1-q$. At what $q$ does it stop beating a
   uniform allocation?

## 18. Interview Questions

1. A paper reports pass@100 of $80\%$. What have you learned about the accuracy of the system
   once it is deployed?

2. Two models have identical accuracy on your benchmark. One gains hugely from self-consistency,
   and the other gains nothing. What is different between them? How would you measure it in
   advance?

3. You have a fixed inference budget. Do you spend it on more samples or on longer chains? What
   measurement decides?

4. Why does a better verifier become *more* valuable as you raise the sample budget?

5. Explain how an allocation policy that knows nothing about problem difficulty can beat one that
   knows every problem's difficulty exactly.

6. Your team wants to add a model that predicts difficulty, to decide how much reasoning effort
   each request gets. What would you try first? What would you need to measure to justify the
   router?

## 19. Research Questions

1. Can $n_{\text{eff}}$, the effective number of independent samples, be raised cheaply?
   Temperature and rewording the prompt both help a little. What would help a lot without running
   several models?

2. Is there a selector that does not get worse under its own optimisation pressure? Both voting
   and verifier-argmax tend towards a proxy's maximiser as
   $n$ grows.

3. What predicts, from the model alone, whether its errors on a task are systematic or
   unsystematic? This decides whether sampling is worth anything. Right now the only way to find
   out is to sample.

4. Can adaptive stopping be learned for tasks with no checkable answer? What signal would it use,
   other than the model's own confidence?

5. {{cite:snell2024testtime}} finds that sequential revision is better on easy problems and
   parallel sampling is better on hard ones. Is there a single quantity, measurable before you
   generate anything, that predicts which side of that line a prompt falls on?

## 20. Chapter Summary

Accuracy from a pool of samples splits into two independent quantities. *Coverage* is what the
generator can reach. It equals $1 - (1-p)^n$, it is log-linear over a wide range, and it went from
$9.4\%$ to $89.2\%$ across a 256× budget in {{sec:9-practical-example}}. *Selection* is what a
selector recovers from that coverage. {{eq:coverage-selection-gap}} makes coverage a hard ceiling
that no selector can beat.

Majority voting is a consistent estimator of the generator's *mode*
({{eq:vote-converges-to-mode}}). It is useful only when the mode is correct. Two generators had
identical $9.4\%$ single-sample accuracy on the same task. At $n=256$ their votes gave
$99.6\%$ and $8.8\%$. The difference is entirely the shape of the errors.
{{eq:vote-condition}} states the test as $p > q_{\max}$. Systematic error also caps coverage
itself, at $89.2\%$ against $100\%$, so it defeats both halves at once.

A verifier of quality $q$ recovers $q$ of the available coverage. That makes its value
proportional to the budget. Moving from $q=0.5$ to $q=1.0$ was worth $+11.7$ points at $n=8$ and
$+39.7$ at $n=256$. Sampling and verification are complements.

Across problems, the marginal value of a sample is $(1-p)^n p$
({{eq:marginal-value-of-a-sample}}). It vanishes at both ends of the difficulty range and peaks
near $p = 1/(n+1)$. The best fixed allocation was worth $+6.8$ points. It got there mainly by
cutting easy problems from 16 samples to $2.9$. The intuitive "spend on the hardest" rule
*lost* $2.6$ points. Estimating difficulty with a pilot recovered only about a third of the
available gain.

The policy that won was early stopping: sample until an answer is verified correct, then stop.
It scored $+9.2$ points, beating an oracle that knows every success rate by $2.4$. It wins because
it uses outcomes rather than predictions, and it needs no difficulty model at all. Its one
requirement is a verifier, which is also what turns coverage into accuracy. Both halves of
test-time compute come down to the same component, and {{ch:rsn-supervision}} is about how to
build it.

## 21. Further Reading

{{cite:brown2024monkeys}} is the coverage paper. Read it with this chapter's split into coverage
and selection in mind. Its central curve measures the generator. Its most interesting sections are
the ones about what happens when you must select an answer without a test suite.

{{cite:snell2024testtime}} is the allocation paper. Read it for the result that the best spending
depends on difficulty. Also read it for the comparison with spending on more model parameters
instead. That trade is what this chapter's economics are really about.

{{cite:cobbe2021gsm8k}} introduced the recipe of sampling plus a verifier. It is the origin of the
numbers everything here is built on. {{cite:lightman2023verify}} is its successor and belongs to
{{ch:rsn-supervision}}.

{{cite:wang2023selfconsistency}} is the self-consistency paper. It is best read just before
{{ch:rsn-self-consistency}}.

{{cite:muennighoff2025s1}} is short and worth reading for the budget-forcing idea alone: chain
length as a control you set at inference time, rather than a fixed property of the model.
