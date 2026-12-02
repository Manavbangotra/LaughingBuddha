---
id: rsn-tool-assisted
number: 151
part: XVI
tier: full
status: draft
requires: [verifier-quality-ceiling, lucky-chain-rate,
           per-step-error-compounding]
provides: [check-turns-coverage-into-accuracy, specification-is-the-ceiling,
           tool-error-reallocation, translation-versus-execution,
           boundary-crossing-cost, green-run-failure]
citations: [gao2023pal, yao2023react, sprague2024tocot, brown2024monkeys,
            deepseek2025r1, lightman2023verify, snell2024testtime,
            huang2024selfcorrect]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Say exactly what an executable check changes about the accuracy-versus-compute curve. (An
  *executable check* is a program you can run to test an answer, such as a test suite.) You will
  also see why the change is to the curve's shape, not its height.
- Recognise the failure that an incomplete specification produces, and why it is quieter than the
  failure it replaces. (The *specification* is the full list of things the check tests for.)
- Decide whether a tool helps on your task from two measurements, not from general principle.
- Explain why one program beats $k$ interleaved calls (calls that alternate back and forth with the
  model), and when it does not.
- Find the point where extra compute stops buying accuracy and starts putting pressure on your
  specification instead.

## 2. Why This Matters

This is the chapter where things work. It is worth being clear about why, because the reason is
narrow.

Every earlier chapter of {{part:16}} ran into the same limit. Sampling many answers produces
*coverage* (a right answer is somewhere in the pile), but the selector fails to find it
({{ch:rsn-test-time-compute}}). Voting is limited by the generator's mode, its most common answer.
Reflection is limited because the critic makes the same mistakes as the solver
({{ch:rsn-self-consistency}}). Reward models trained on outcomes are biased in a way that more data
does not fix ({{ch:rsn-supervision}}). In each case the limiting factor was a *learned* judgement
about whether an answer is right.

An executable check is not a learned judgement. Think of a test suite, a type checker, a proof
assistant (software that checks a formal proof), a constraint solver, or an interpreter (a program
that runs code). Each of these gives a verdict that is correct on the property it checks, by
construction. {{sec:9-practical-example}} shows what that does. Delivered accuracy stops being a
fraction of coverage and *becomes* coverage. A learned verifier took a system from $9.6\%$ to
$72.3\%$ over a $128\times$ budget (128 times as many samples). A complete check took the same
system from $9.6\%$ to $100\%$, following the coverage curve exactly at every budget in between.

That is a different kind of curve, not a better point on the same curve. It means the sample
budget is now the limiting factor. And the sample budget is the one thing in this entire part that
you can simply buy. In plain words: once you can check answers perfectly, more tries always means
more right answers.

There is a second reason tools belong here, and it comes from {{ch:rsn-cot}}.
{{cite:sprague2024tocot}} found that the gains from chain-of-thought (the model writing out its
reasoning step by step) are concentrated in maths and symbolic reasoning. Where it helps, it is
doing symbolic execution, and a real solver does that better. {{cite:gao2023pal}} says the same
thing from the other side. Models break problems down correctly, then make arithmetic mistakes
while solving them. So the natural move is to keep the model's breakdown and hand the actual
calculation to a tool.

But tools are not free. The second half of this chapter is about the two bills that arrive. First,
a tool call replaces execution error with *translation* error: the model may ask the tool the
wrong question. {{sec:9-practical-example}} finds one design where that trade loses at every chain
length, while a different design using the same tool wins from $k=5$. Second, a check verifies the
property it checks, not correctness in general. So an incomplete specification produces the
quietest failure in this part: a system that ships faulty work $78\%$ of the time with a green
(all-passing) test run on every problem.

## 3. Prerequisites

You need the split of accuracy into coverage and selection from {{ch:rsn-test-time-compute}}, and
its verifier-quality parameter $q$. This chapter is the case $q = 1$, a perfect verifier. The
interesting part is what that does to the curve, not to any single number.

You need the compounding result from {{ch:rsn-cot}}, {{eq:chain-accuracy-compounds}}: a chain's
accuracy is the step accuracy multiplied by itself once per step. The whole comparison of tool
versus no tool is a comparison of two such geometric decays (quantities that shrink by the same
factor at every step) with different bases.

From {{ch:rsn-supervision}}, the lucky-chain rate comes back here in a new costume. A sample that
passes an incomplete check is the same kind of thing as a chain that reaches a right answer by
wrong reasoning. It causes the same trouble, for the same reason.

## 4. Intuitive Explanation

Think about what changes when you can *run* the answer.

Without a check, producing a correct answer is a generation problem. The model has to get it
right. If you sample a hundred candidates, you still have to decide which one to keep. That is
the hard part, because deciding needs the same knowledge as producing.

With a check, it becomes a search problem. You do not need to know which candidate is right. You
only need to try them until one passes. The knowledge needed to *recognise* success has moved out
of the model and into a piece of software. Software of that kind does not give false positives on
the thing it checks. Think of a combination lock: you do not need to know the code if you can try
numbers until it opens.

That one change reorganises the economics. Before, sampling more had limited value. Extra
candidates raised coverage, but a mediocre verifier could not turn them into right answers, so
accuracy flattened. Now every extra candidate is a clean extra attempt. Coverage becomes accuracy
directly. {{cite:brown2024monkeys}} showed coverage rising log-linearly over orders of magnitude,
meaning it goes up by a steady amount each time you multiply the number of samples by ten. Coding
and formal mathematics produced the most dramatic test-time-compute results. That is not because
models are unusually good at them. It is because those fields come with checkers.

Now the two costs. They are what separate a system that works from one that only looks like it
should.

The first cost is that using a tool is a skill of its own. The model no longer has to compute the
answer. But it does have to say what it wants computed: write the program, format the call, put
the arguments in the right order. Then it has to read the result back and use it correctly. Each
of those is a new chance to be wrong. On a one-step problem these new errors can easily outweigh
the error they replaced. {{sec:9-practical-example}} measures exactly that: a per-step tool that is
*worse* than the unaided model at every chain length tested. It pays the translate-and-read-back
cost once for every step.

The fix is not to give up the tool. It is to cross the boundary between model and tool less often.
Write one program for the whole problem and run it once. Then you pay the reading cost a single
time, while keeping exact calculation all the way through. The same tool, arranged differently,
wins from five steps onward. **The question is not whether to use a tool but how many times to
hand control back and forth.**

The second cost is subtler, and it is the one that will really hurt you.

A check tells you whether the answer passes *the check*. If your tests cover everything that could
go wrong, passing is the same as being correct. If they do not, then "passes" and "correct" are
different sets. Best-of-$n$ against the check (sample many and keep one that passes) is a search
for things in the first set. With enough sampling, it finds the ones that are not in the second.

From the outside, this looks worse than it sounds. It does not look like the output getting worse:
{{sec:9-practical-example}} finds that the share of correct answers shipped stays roughly flat as
the budget rises. It looks like a *pass rate going to $100\%$*. Every problem produces something
green. The check stops telling anything apart. The signal you added the tool to get has quietly
stopped carrying information. In plain words: if every test always passes, the tests are no longer
telling you anything.

So a tool moves the limiting factor from verification to specification. That is a real and large
improvement. A specification is something you can read, review, keep versions of and extend. A
learned verifier's failure modes are none of those things. But it is not the same as removing the
limit.

## 5. Formal Explanation

Start from the decomposition in {{ch:rsn-test-time-compute}}. Delivered accuracy is coverage passed
through a selector. For a verifier of quality $q$:

$$A(n) \;\approx\; q \cdot C(n), \qquad C(n) = 1 - (1-p)^{n}$$ (eq:verifier-recovers-coverage)

Here the letter n is the number of samples and p is the chance that one sample is correct. The coverage is
one minus the chance that all samples are wrong.

An executable check that is *sound and complete* for correctness has $q = 1$ exactly. (*Sound*
means it never passes a wrong answer on what it checks; *complete* means it checks everything that
matters for correctness.) That gives:

$$A_{\text{check}}(n) \;=\; C(n) \;=\; 1 - (1-p)^{n}$$ (eq:check-turns-coverage-into-accuracy)

Notice how this differs in kind from a learned verifier. A learned scorer that picks the maximum
over $n$ candidates suffers from the extreme-value problem of {{eq:argmax-extreme-value}}. The more
candidates it sees, the more likely the top score belongs to one it overrated by mistake. So its
effective quality *gets worse* as $n$ grows, and
$A(n)$ flattens and can even turn down. {{eq:check-turns-coverage-into-accuracy}} has
no such term. It only ever rises with $n$, and it converges to $1$.

Now drop completeness. Let the possible defects be $b \in \{1, \ldots, B\}$, with prior
probability $\pi_b$ (how common each defect is). Let $\mathcal{D}$ be the subset of defects the
specification detects. A candidate passes if it is correct, or if its defect is one the check does
not detect. So:

$$\Pr[\text{pass}] = p + \sum_{b \notin \mathcal{D}} \pi_b, \qquad \Pr[\text{correct} \mid \text{pass}] = \frac{p}{p + \sum_{b \notin \mathcal{D}} \pi_b}$$ (eq:specification-is-the-ceiling)

The right-hand expression is the *precision of the check*: of the answers that pass, the share
that are truly correct. It does not depend on
$n$. Sampling more raises the chance that something passes, but leaves the quality of what passes
unchanged. In the limit of unlimited samples:

$$A_{\text{incomplete}}(n) \;\xrightarrow{\;n \to \infty\;}\; \frac{p}{p + \sum_{b \notin \mathcal{D}} \pi_b}$$ (eq:incomplete-check-limit)

So an incomplete specification turns an unlimited compute budget into a limited accuracy, and the
limit depends only on the specification. That is the formal meaning of "the specification is the
ceiling". It is why the incomplete checks in {{sec:9-practical-example}} flatten by $n = 32$,
while the complete one is still climbing.

Now compare using a tool with not using one. Let the model do one step correctly with probability
$p_e$ (e for execution). Let it translate one step into a correct tool call with probability
$p_t$ (t for translation). Let it read one result back correctly with probability $p_r$ (r for
reading). For a $k$-step problem:

$$A_{\text{unaided}} = p_e^{\,k}, \qquad A_{\text{per-step}} = (p_t p_r)^{k}, \qquad A_{\text{one-call}} = p_t^{\,k} \, p_r$$ (eq:tool-error-reallocation)

In words: unaided, every step must be executed right. With a tool at every step, every step must
be translated and read back right. With one call for the whole problem, every step must be
translated right, but the result is read back only once.

These are three geometric decays. The comparison comes down entirely to their bases, plus one
constant factor:

- A per-step tool beats the unaided model iff (if and only if) $p_t p_r > p_e$. This condition
  does not involve $k$, so the per-step tool either wins at every length or loses at every length.
- A single call beats the unaided model iff $(p_t/p_e)^k > 1/p_r$. This one *does* depend on
  $k$, so there is a crossover at
  $k^{*} = \ln(1/p_r) / \ln(p_t/p_e)$.

**The parse cost is paid once per boundary crossing, and the translation advantage compounds per
step.** ("Parse" here means reading the tool's result back.) That is the whole design argument. It
says the number of round trips is what you should minimise, not whether a tool is present.

The condition $p_t > p_e$ deserves a name, because everything rests on it. A tool helps when the
model is better at *asking for* the computation than at *doing* it. {{cite:gao2023pal}}'s central
observation is that this holds for arithmetic: models break problems down correctly, then make
arithmetic mistakes. But it is a measured claim about one model and one interface, not a general
truth.

## 6. Mathematical Foundation

Two consequences of {{eq:tool-error-reallocation}} are worth pulling out, because they are where
intuition goes wrong.

**The crossover is sensitive to $p_r$ and insensitive to $k$.** Look at
$k^{*} = \ln(1/p_r)/\ln(p_t/p_e)$. The top moves fast when $p_r$ is near 1.
$p_r = 0.99$ gives $\ln(1/p_r) \approx 0.010$, while $p_r = 0.90$ gives $0.105$, a tenfold change.
The bottom is the log of a ratio of two numbers that are usually both close to 1. That makes it
small, which makes $k^*$ large and jumpy. In practice, the crossover point is hard to predict but
easy to measure. So measure it.

**Improving translation has an exponential return; improving parsing has a constant one.**
$\partial A_{\text{one-call}} / \partial p_t$ (how fast accuracy rises as translation improves)
carries a factor of $k$. $\partial A_{\text{one-call}} / \partial p_r$ does not. Suppose you are
choosing where to spend engineering effort: better prompts and schemas for building the call, or
more robust reading of results. The first pays off more as problems get longer and more complex.
The second does not.

Now the specification side. How large is $\sum_{b \notin \mathcal{D}} \pi_b$, the total chance of
an undetected defect, in practice? It is one minus the share of *defect probability* your tests
cover. That is not the same as the share of defect *types* they cover. The difference matters
because some defects are far more common than others. In {{sec:9-practical-example}}, catching the
four most common of five defect types leaves $5\%$ of the probability uncovered and caps accuracy
at $66\%$. Catching three leaves a lot more uncovered and caps it at $37\%$.

This has an uncomfortable consequence. Line coverage, branch coverage and the other numbers a test
suite reports measure how much of the *code* gets run during testing. They do not measure how much
of the defect distribution is detected. They are not estimates of
$\sum_{b \in \mathcal{D}} \pi_b$. Do not read them that way when the test suite is also serving as
an optimisation target (something you are sampling or training against).

Finally, put the two halves together. A tool-assisted system with a check has accuracy:

$$A = \Big[\text{coverage under } p_t^{\,k} p_r\Big] \times \Big[\text{precision of the check}\Big]$$ (eq:tool-and-check)

The first factor is what sampling buys. The second is the cap the specification sets. They are
independent, and they fail in different ways. A system that measures only the first will report
progress right up to the point where the second becomes the limit. At that point the pass rate is
$100\%$ and the accuracy is whatever the specification allowed.

## 7. Internal Mechanics

### 7.1 What "executable" buys, precisely

What matters is not that the checker is fast or always gives the same output. It is that its
verdict on the property it checks is *not a prediction*. A learned verifier estimates
$\Pr[\text{correct} \mid \text{solution}]$, and it makes errors in both directions. A type checker
is different: either it finds the type error, or the type error is not there.

That is why {{eq:check-turns-coverage-into-accuracy}} has no extreme-value term. Best-of-$n$
against a learned score searches for the sample the score likes most. For large $n$, that is the
sample whose score is most wrong. Best-of-$n$ against a check searches for a sample that passes,
and there is no such thing as "most passing". The verdict is yes or no, and it cannot be gamed
within the property it covers. All the gaming moves to the edge of what it covers, which is
{{eq:specification-is-the-ceiling}}.

### 7.2 Where the boundary crossings are

A round trip to a tool is not one operation. It is a series: decide to call, build the call,
serialise it (turn it into text the tool accepts), run it, receive the result, parse it, and
work the result into the ongoing reasoning. Each of those is a place where the model can go wrong.
The $p_t$ and $p_r$ in {{eq:tool-error-reallocation}} are totals over these small steps.

Two design rules follow. First, anything that reduces the number of crossings multiplies its
benefit through the whole chain. Examples: one program instead of $k$ calls, or one batched query
instead of $n$ lookups. Second, anything that makes a single crossing more reliable raises $p_t$
or $p_r$. Examples: a constrained decoding grammar for the call ({{part:8}}), which only allows
well-formed calls; a schema the model saw in training; a response format with no ambiguity. Of
those two, raising translation accuracy has the exponential return.

### 7.3 The serving shape

Interleaved tool use is the worst-shaped request in the cost model of {{part:15}}. Each call is
serial, since the next one needs the previous result, so nothing runs in parallel. Each return
re-enters the model with a longer context, so the KV cache (the model's stored memory of the text
so far) grows and the cost per token rises. And the model sits idle while the tool runs, with its
cache still taking up memory.

A single program call has one of everything. {{sec:9-practical-example}} measures accuracy per
round trip at $k=12$: $3.55\%$ for the per-step design against $66.80\%$ for the single call. That
is a factor of nearly twenty, before you even compare accuracy.

### 7.4 What tools do not fix

They do not fix a problem the model cannot break down. In {{cite:gao2023pal}}'s split, the model
still does the breaking down. If that breakdown is wrong, the interpreter runs the wrong program
perfectly. The failure is then *more* confident than without the tool, because an official-looking
computed number is attached to it.

They do not fix tasks with no property you can check. Most of what production systems do, such as
summarising, advising, drafting and judging, has no interpreter. None of the machinery in this
chapter is available there. {{ch:rsn-benchmarks}} is partly about what goes wrong when people
generalise from the fields that do have one.

And they do not remove the faithfulness problem from {{ch:rsn-cot}}. A trace (the written record of
the model's work) that contains a tool call is easier to read than one without: you can see what
was computed. But the model's *stated reason* for making that call still comes from the
disconnected part of the model described in {{eq:trace-and-answer-are-untied}}. What you gain is a
checkable record of a computation. That is genuinely valuable, but it is not an explanation.

### 7.5 Verifiable rewards

{{cite:deepseek2025r1}}'s training signal is a checker rather than a learned reward model. That
solves the bias problem from {{ch:rsn-supervision}} by construction. A checker's label is correct
on the property it checks, so the lucky-chain rate for that property is zero.

The same warning applies even more strongly during training than during selection. A selector with
an incomplete specification picks candidates that happen to slip through the gap. A *generator
trained against* an incomplete specification is optimised to find the gap, with far more compute
and far more freedom. {{eq:specification-is-the-ceiling}} is a ceiling for selection, and a target
for training. In plain words: a student who studies only for the test learns exactly where the
test is weak.

## 8. Implementation

There are two listings (program code). The first replaces a learned verifier with an executable
check and measures what happens to the accuracy-versus-compute curve. Then it makes the
specification incomplete, and measures what happens to the same curve and to what the system
ships. The second listing puts a price on the tool call itself.

```python {tier=A name=check-changes-the-curve}
"""An executable check changes the SHAPE of the accuracy/compute curve.

ch:rsn-test-time-compute measured a verifier of quality q recovering q of the
available coverage, and left the obvious question open: what happens when q is
1? An executable check -- a test suite, a type checker, a solver, an interpreter
-- is the case where it can be, and the interesting part is not that accuracy
goes up. It is that the CURVE changes from one that saturates to one that keeps
climbing with the sample budget (eq:check-turns-coverage-into-accuracy).

The second half is the part that gets skipped. An executable check does not
verify correctness. It verifies the PROPERTY IT CHECKS, and the two coincide only
if the specification is complete. This listing sweeps how complete it is, and the
result is that the same extra compute which is pure profit under a complete check
becomes adversarial pressure under an incomplete one.
"""
import numpy as np

rng = np.random.default_rng(1117)

N_PROB = 5000
NMAX = 128
P_SOLVE = 0.09            # chance one sample is fully correct
N_BUGS = 5                # distinct ways a sample can be wrong


def make_pool(n_prob, ns):
    """Each sample is either correct (0) or carries one of N_BUGS defects.
    Defects are drawn with a skew, so some are far more common than others --
    which is what makes an incomplete specification dangerous rather than merely
    incomplete."""
    correct = rng.random((n_prob, ns)) < P_SOLVE
    w = np.array([0.40, 0.25, 0.18, 0.12, 0.05])
    bug = rng.choice(np.arange(1, N_BUGS + 1), size=(n_prob, ns), p=w)
    return np.where(correct, 0, bug)


POOL = make_pool(N_PROB, NMAX)
ROW = np.arange(N_PROB)


def learned_score(pool, mu):
    """A learned verifier: correct samples score N(mu, 1), wrong ones N(0, 1)."""
    return rng.normal(size=pool.shape) + mu * (pool == 0)


def check_catches(pool, caught):
    """An executable check that detects the defects in `caught` and is silent
    about the rest. A sample PASSES if it is correct, or if its defect is one
    the specification never mentions."""
    passes = pool == 0
    for b in range(1, N_BUGS + 1):
        if b not in caught:
            passes |= (pool == b)
    return passes


BUDGETS = [1, 2, 4, 8, 16, 32, 64, 128]
MU = 1.4                  # a decent learned verifier

print(f"{N_PROB} problems. One sample is fully correct {P_SOLVE:.0%} of the")
print(f"time; otherwise it carries one of {N_BUGS} defects, drawn with a skew.")
print()
print("Selection by a learned verifier, versus by an executable check that")
print("catches every defect.")
print()
print(f"{'samples n':>10}{'coverage':>11}{'learned':>11}{'complete':>11}")
print(f"{'':>10}{'':>11}{'verifier':>11}{'check':>11}")
print("-" * 43)

S_LEARNED = learned_score(POOL, MU)
PASS_ALL = check_catches(POOL, set(range(1, N_BUGS + 1)))
cov, lrn, chk = {}, {}, {}
for n in BUDGETS:
    sub = POOL[:, :n]
    cov[n] = float((sub == 0).any(1).mean())
    idx = S_LEARNED[:, :n].argmax(1)
    lrn[n] = float((sub[ROW, idx] == 0).mean())
    # With a check you keep the FIRST sample that passes; if none passes you are
    # left with the last one you tried.
    p = PASS_ALL[:, :n]
    first = np.where(p.any(1), p.argmax(1), n - 1)
    chk[n] = float((sub[ROW, first] == 0).mean())
    print(f"{n:>10}{cov[n]:>11.1%}{lrn[n]:>11.1%}{chk[n]:>11.1%}")

print()
print()
print("Now make the specification incomplete. The check catches the defects it")
print("knows about and passes the rest. Accuracy at each budget:")
print()
CASES = [("catches all 5", set(range(1, 6))),
         ("catches 4 of 5 (misses the rarest)", {1, 2, 3, 4}),
         ("catches 3 of 5", {1, 2, 3}),
         ("catches 2 of 5 (the two commonest)", {1, 2})]
print(f"{'specification':>36}" + "".join(f"{'n=' + str(n):>9}"
                                         for n in (1, 8, 32, 128)))
print("-" * 72)
inc = {}
for name, caught in CASES:
    p = check_catches(POOL, caught)
    row = {}
    for n in (1, 8, 32, 128):
        pn = p[:, :n]
        first = np.where(pn.any(1), pn.argmax(1), n - 1)
        row[n] = float((POOL[ROW, first][:, None][:, 0] == 0).mean()) \
            if False else float((POOL[:, :n][ROW, first] == 0).mean())
    inc[name] = row
    print(f"{name:>36}" + "".join(f"{row[n]:>9.1%}" for n in (1, 8, 32, 128)))

print()
print()
print("What is the system SHIPPING? Among the samples that passed the check,")
print("what fraction are actually correct, and what does the rest consist of?")
print()
print(f"{'specification':>36}{'shipped':>10}{'shipped':>10}{'and passed':>13}")
print(f"{'':>36}{'at n=1':>10}{'at n=128':>10}{'the check':>13}")
print("-" * 69)
ship = {}
for name, caught in CASES:
    p = check_catches(POOL, caught)
    out = []
    for n in (1, 128):
        pn = p[:, :n]
        first = np.where(pn.any(1), pn.argmax(1), n - 1)
        sel = POOL[:, :n][ROW, first]
        passed = pn[ROW, first]
        out.append(float((sel[passed] == 0).mean()) if passed.any() else 0.0)
    ship[name] = (out[0], out[1], float(p[:, :128].any(1).mean()))
    print(f"{name:>36}{out[0]:>10.1%}{out[1]:>10.1%}{ship[name][2]:>13.1%}")

full = inc["catches all 5"]
four = inc["catches 4 of 5 (misses the rarest)"]
two = inc["catches 2 of 5 (the two commonest)"]
S4 = ship["catches 4 of 5 (misses the rarest)"]
S2 = ship["catches 2 of 5 (the two commonest)"]
print(f"""
The first table is the shape change, and the columns matter more than any single
number in them.

The learned verifier goes {lrn[1]:.1%} -> {lrn[128]:.1%} over a 128x budget. The
complete check goes {chk[1]:.1%} -> {chk[128]:.1%}, tracking coverage
({cov[128]:.1%}) exactly at every budget.

Those are different kinds of curve, not the same curve at different heights. The
learned verifier's gains flatten because it competes against its own false
positives -- ch:rsn-self-consistency's extreme-value problem, where the top score
over a growing pool increasingly belongs to whichever wrong sample scored
luckiest. A complete check has no false positives on the property it checks, so
each extra sample is a clean additional draw and delivered accuracy IS coverage
(eq:check-turns-coverage-into-accuracy).

That is the argument for tool-assisted reasoning stated quantitatively, and it is
not "a checker is a better verifier". It is that a checker moves the binding
constraint OFF the verifier and ONTO the sample budget -- and the sample budget is
the one thing in this whole part that you can simply buy.

It also changes the problem the model is being asked to solve. Without a check
the model must GENERATE a correct answer. With one it must generate a correct
answer somewhere in {NMAX} tries, which is a search problem, and
cite:brown2024monkeys's coverage curve says search is exactly what sampling is
good at.

The second table is what is usually left out, and it changes the conclusion from
"tools fix this" to something more precise.

An executable check does not verify correctness. It verifies the property it
checks. Give it an incomplete specification and the curve does not merely sit
lower -- it stops climbing. Catching four defects out of five reaches
{four[8]:.1%} at n=8 and {four[128]:.1%} at n=128, having gained
{four[128] - four[32]:+.1%} over the last four doublings. Catching two of five
saturates at {two[128]:.1%}.

Compare that with the complete check, which was still gaining
{full[128] - full[32]:+.1%} over the same range and reached {full[128]:.1%}.

**The ceiling is the specification, not the budget.** Once sampling has found a
sample the check accepts, additional compute cannot improve on it, and the check
accepts anything whose defect the specification never mentioned.

The third table says what that means for what actually ships, and it is the
number to take away from this chapter.

At n=128, every specification -- including the ones catching two defects out of
five -- produces a passing sample for {S2[2]:.0%} of problems. The check is green
everywhere. Among those passing samples, the fraction that are actually correct
is {ship['catches all 5'][1]:.1%}, {S4[1]:.1%}, {ship['catches 3 of 5'][1]:.1%}
and {S2[1]:.1%} respectively.

So a system with a two-of-five specification reports a {S2[2]:.0%} pass rate and
ships defective work {1 - S2[1]:.1%} of the time.

Note what did NOT happen, because the usual telling of this story overstates it.
Shipped correctness barely moved with the budget: {S2[0]:.1%} at n=1 against
{S2[1]:.1%} at n=128. Sampling harder did not corrupt the output. What it did was
drive the PASS RATE to {S2[2]:.0%} while correctness stayed flat, which destroys
the check's value as a signal rather than its value as a filter. Before the extra
compute, a failing check told you something. After it, the check passes on
everything and tells you nothing.

That is the quiet failure mode, and it is quieter than the one tools were brought
in to fix. A learned verifier that is wrong gives you a mediocre number. An
incomplete executable check gives you a green run.

Which is the rule this chapter exists to state. **A tool moves the binding
constraint from verification to specification.** That is a large improvement,
because a specification is a thing you can read, version, extend, review and
argue about, and a learned verifier's failure modes are none of those. It is not
the same as removing the constraint. The test suite is now both the evaluation
harness and the optimisation target, and those two roles have different
requirements: a harness needs to be representative, a target needs to be
COMPLETE, and the gap between them is exactly what extra compute will find.""")
```

The second listing sets the check aside and asks what a tool call costs.

```python {tier=A name=tool-error-reallocation}
"""When is a tool worth it? The error budget, reallocated.

cite:sprague2024tocot found chain-of-thought's gains concentrated in maths and
symbolic reasoning, and that where it helps it is doing symbolic execution a real
solver does better. That is an argument for handing the execution to a tool, and
cite:yao2023react and cite:gao2023pal are two of the ways to do it.

The argument is usually made as though tools are free. They are not. Calling a
tool replaces one error mode with another: the model no longer has to EXECUTE the
computation, but it does have to TRANSLATE the problem into a call, and a wrong
call produces a confidently wrong result with an authoritative-looking number
attached (eq:tool-error-reallocation).

This listing measures the trade on a task with an explicit number of steps, so
the crossover is visible rather than asserted.
"""
import numpy as np

rng = np.random.default_rng(1223)

N_PROB = 40000
P_EXEC = 0.96             # chance the model executes one step correctly itself
P_TRANS = 0.97            # chance it translates one step into a correct call
P_PARSE = 0.96            # chance it reads the tool's answer back correctly
LATENCY_TOOL = 1.0        # relative cost of a round trip, per call


def unaided(k):
    """The model does every step itself. Errors compound: the chain is right
    only if every step is (ch:rsn-cot's eq:chain-accuracy-compounds)."""
    return float(np.mean((rng.random((N_PROB, k)) < P_EXEC).all(1)))


def tool_per_step(k):
    """One tool call per step. Execution is exact, so the only ways to fail are
    translating a step into a call and reading the result back."""
    ok = ((rng.random((N_PROB, k)) < P_TRANS) &
          (rng.random((N_PROB, k)) < P_PARSE)).all(1)
    return float(np.mean(ok))


def tool_once(k):
    """One call for the WHOLE problem -- write the program, run it once. The
    translation now has to be right about all k steps at once, which is harder
    per call, but there is only one call and one result to read."""
    p_prog = P_TRANS ** k
    ok = (rng.random(N_PROB) < p_prog) & (rng.random(N_PROB) < P_PARSE)
    return float(np.mean(ok))


KS = [1, 2, 3, 5, 8, 12, 20, 32]

print(f"The model executes a step correctly {P_EXEC:.0%} of the time and")
print(f"translates one into a tool call {P_TRANS:.0%} of the time, reading the")
print(f"result back correctly {P_PARSE:.1%} of the time. Accuracy by chain")
print("length:")
print()
print(f"{'steps k':>9}{'unaided':>11}{'tool per':>11}{'one tool':>11}"
      f"{'calls':>9}")
print(f"{'':>9}{'':>11}{'step':>11}{'call':>11}{'made':>9}")
print("-" * 51)

una, tps, ton = {}, {}, {}
for k in KS:
    una[k], tps[k], ton[k] = unaided(k), tool_per_step(k), tool_once(k)
    print(f"{k:>9}{una[k]:>11.1%}{tps[k]:>11.1%}{ton[k]:>11.1%}{k:>9}")

cross = [k for k in KS if tps[k] > una[k]]
cross1 = [k for k in KS if ton[k] > una[k]]

print()
print()
print("The same comparison as a ratio, which is what decides whether the round")
print("trips are worth paying for.")
print()
print(f"{'steps k':>9}{'per-step tool':>16}{'single call':>14}")
print(f"{'':>9}{'vs unaided':>16}{'vs unaided':>14}")
print("-" * 39)
for k in KS:
    print(f"{k:>9}{tps[k] / una[k]:>15.2f}x{ton[k] / una[k]:>13.2f}x")

print()
print()
print("Now vary how good the model is at using the tool, at k=12. A worse")
print("translator eats the advantage; the question is how fast.")
print()
print(f"{'translation':>13}{'unaided':>10}{'tool per':>11}{'one tool':>11}")
print(f"{'accuracy':>13}{'':>10}{'step':>11}{'call':>11}")
print("-" * 45)
K_STUDY = 12
u12 = una[K_STUDY]
sweep = {}
for pt in (0.999, 0.99, 0.97, 0.95, 0.92, 0.88):
    P_TRANS_SAVE = P_TRANS
    globals()["P_TRANS"] = pt
    a, b = tool_per_step(K_STUDY), tool_once(K_STUDY)
    globals()["P_TRANS"] = P_TRANS_SAVE
    sweep[pt] = (a, b)
    print(f"{pt:>13.1%}{u12:>10.1%}{a:>11.1%}{b:>11.1%}")

print()
print()
print("And the cost side: a per-step tool makes k round trips, a single call")
print("makes one. Accuracy per unit of latency at k=12, relative to unaided.")
print()
print(f"{'approach':>20}{'accuracy':>11}{'round trips':>14}{'per trip':>11}")
print("-" * 56)
print(f"{'unaided':>20}{u12:>11.1%}{0:>14}{'--':>11}")
print(f"{'tool per step':>20}{tps[K_STUDY]:>11.1%}{K_STUDY:>14}"
      f"{tps[K_STUDY] / K_STUDY:>11.2%}")
print(f"{'one tool call':>20}{ton[K_STUDY]:>11.1%}{1:>14}"
      f"{ton[K_STUDY]:>11.2%}")

print(f"""
The first table is the trade, and the first row is the part that gets skipped.

At k=1 the unaided model is {una[1]:.1%} accurate and the per-step tool is
{tps[1]:.1%}. **The tool loses on a one-step problem**, and not because the tool
is bad. The model executes one step correctly {P_EXEC:.0%} of the time, and it
translates-and-reads one step correctly {P_TRANS * P_PARSE:.1%} of the time.
Calling out to a calculator to add two numbers removes one way of being wrong and
introduces two.

{'The per-step tool overtakes the unaided model at k=' + str(cross[0]) + '.' if cross else 'The per-step tool NEVER overtakes the unaided model, at any length swept -- and its ratio gets steadily worse, from ' + format(tps[1] / una[1], '.2f') + 'x at k=1 to ' + format(tps[32] / una[32], '.2f') + 'x at k=32.'}
{'The single call overtakes at k=' + str(cross1[0]) + ', and reaches ' + format(ton[32] / una[32], '.2f') + 'x by k=32.' if cross1 else 'The single call never overtakes over the range swept.'}

Two tool designs, opposite verdicts, from the same tool. That is the result, and
the arithmetic behind it is worth following because it generalises.

Every approach here compounds geometrically; they differ only in the base.
Unaided accuracy is {P_EXEC}^k. A per-step tool is ({P_TRANS} x {P_PARSE})^k =
{P_TRANS * P_PARSE:.4f}^k -- a SMALLER base than {P_EXEC}, so it falls behind and
keeps falling, exponentially. A single call for the whole problem is
{P_TRANS}^k x {P_PARSE} -- the larger base {P_TRANS}, paid for with a one-off
{P_PARSE:.0%} penalty for reading one result.

**The per-step design pays the parse cost k times; the single-call design pays it
once.** At k=1 that difference is nothing and the one-off penalty dominates, so
both lose. As k grows the base wins, which is why the single call crosses over and
the per-step version never does (eq:tool-error-reallocation).

So "should I use a tool" is the wrong question and "how many times do I cross the
boundary" is the right one. Every round trip is a fresh opportunity to
mis-translate and to mis-read, and those opportunities multiply.

That is the difference between cite:gao2023pal's design and an interleaved one.
PAL's own framing is the mechanism this listing measures: models decompose
problems correctly and then make arithmetic mistakes in the solution, so hand the
solution to an interpreter and keep the decomposition. Doing that ONCE, as a
program, is what makes the arithmetic work out. Interleaving calls in the style
of cite:yao2023react buys the ability to let later steps depend on earlier
results, and this table is what that flexibility costs when you do not need it.

The second table is the sensitivity that decides whether any of this survives
contact with your own model. At k={K_STUDY} the unaided baseline is {u12:.1%}.
With translation accuracy at {0.999:.1%} the single call reaches
{sweep[0.999][1]:.1%}; at {0.97:.0%}, {sweep[0.97][1]:.1%}; at {0.95:.0%},
{sweep[0.95][1]:.1%} -- below the unaided baseline; at {0.88:.0%},
{sweep[0.88][1]:.1%}.

The crossover sits near the execution accuracy itself, which gives the summary
worth carrying: **a tool helps exactly when the model is better at calling it than
at doing the work.** That reads as a tautology and is not, because both halves are
routinely assumed rather than measured. A model with strong arithmetic and a
shaky grasp of an unfamiliar API is on the wrong side of the inequality, and the
resulting system is worse than the one that did the sums itself -- while looking
more rigorous, because there is a tool in the trace.

Note also how steep that column is. Dropping translation accuracy from
{0.99:.0%} to {0.95:.0%} costs the single call
{sweep[0.99][1] - sweep[0.95][1]:.1%} at k={K_STUDY}. Anything that degrades
translation -- an API change, an unfamiliar schema, a longer context, a
distribution shift in problem phrasing -- is amplified by the chain length, so
tool-use reliability is not a fixed property of a model but a property of a model
against a particular interface.

The third table adds latency, and it is why the single-call design usually wins
in production even where the accuracy comparison is close. At k={K_STUDY} the
per-step tool makes {K_STUDY} round trips for {tps[K_STUDY]:.1%}; the single call
makes one for {ton[K_STUDY]:.1%}. Per round trip that is
{tps[K_STUDY] / K_STUDY:.2%} against {ton[K_STUDY]:.2%}.

Round trips are serial by construction -- the next call needs the previous result
-- so they do not batch, and each one re-enters the model with a longer context.
On part:15's serving economics that is close to the most expensive shape a
request can have.

So the decision needs three measurements and no philosophy. Measure your model's
per-step execution accuracy on the task. Measure its per-step translation accuracy
against your actual tool, and its parse accuracy on your actual response format.
If translation beats execution, use the tool, by a factor that grows exponentially
in chain length -- and then cross the boundary as few times as you can, which
means one program rather than k calls unless later steps genuinely need earlier
results.""")
```

## 9. Practical Example

The first listing gives $5{,}000$ problems a pool of $128$ candidate samples each. A sample is fully
correct $9\%$ of the time. Otherwise it carries one of five defects. The defects are drawn with a
skew, so some are far more common than others.

```
 samples n   coverage    learned   complete
                        verifier      check
-------------------------------------------
         1       9.6%       9.6%       9.6%
         8      53.0%      31.2%      53.0%
        32      95.2%      53.6%      95.2%
       128     100.0%      72.3%     100.0%
```

The learned verifier goes $9.6\% \to 72.3\%$ over a $128\times$ budget. The complete check goes
$9.6\% \to 100\%$, equal to coverage at every budget. Those are different kinds of curve. The
learned verifier has to fight its own false positives (wrong answers it wrongly approves). A check
has none on the property it checks ({{eq:check-turns-coverage-into-accuracy}}).

Now make the specification incomplete. The check catches the defects it knows about and passes the
rest:

```
                       specification      n=1      n=8     n=32    n=128
------------------------------------------------------------------------
                       catches all 5     9.6%    53.0%    95.2%   100.0%
  catches 4 of 5 (misses the rarest)     9.6%    45.9%    65.6%    66.3%
                      catches 3 of 5     9.6%    33.0%    36.7%    36.8%
  catches 2 of 5 (the two commonest)     9.6%    21.6%    22.0%    22.0%
```

The incomplete curves do not just sit lower. They *stop climbing*. The check that catches four of
five defects gains $0.7$ points over the last four doublings of the budget. Over the same range the
complete check gains $4.8$ and reaches $100\%$. **The ceiling is the specification, not the
budget** ({{eq:incomplete-check-limit}}).

And then what the system actually ships:

```
                       specification   shipped   shipped   and passed
                                        at n=1  at n=128    the check
---------------------------------------------------------------------
                       catches all 5    100.0%    100.0%       100.0%
  catches 4 of 5 (misses the rarest)     68.8%     66.3%       100.0%
                      catches 3 of 5     37.7%     36.8%       100.0%
  catches 2 of 5 (the two commonest)     22.6%     22.0%       100.0%
```

At $n=128$, every specification finds a passing sample for $100\%$ of problems. So a
specification that catches only two of five defects reports a green run everywhere, yet ships
faulty work $78.0\%$ of the time.

Notice what did *not* happen, because the usual telling of this story exaggerates it. Shipped
correctness barely moved with the budget: $22.6\%$ at $n=1$ against $22.0\%$ at $n=128$. Sampling
harder did not make the output worse. It drove the *pass rate* to $100\%$ while correctness stayed
flat. That destroys the check's value as a signal, not its value as a filter. Before the extra
compute, a failing check told you something. After it, the check passes on everything.

That is the quiet failure mode, and it is quieter than the one tools were brought in to fix. A
learned verifier that is wrong gives you a mediocre number. An incomplete executable check gives
you a green run. In plain words: the first problem looks like a problem; the second looks like
success.

The second listing prices the call itself. The model does a step correctly $96\%$ of the time. It
turns a step into a correct tool call $97\%$ of the time. It reads the result back correctly
$96\%$ of the time.

```
  steps k    unaided   tool per   one tool
                           step       call
------------------------------------------
        1      96.1%      93.1%      93.1%
        3      88.7%      80.9%      87.3%
        5      81.4%      70.3%      82.2%
       12      61.5%      42.6%      66.8%
       32      27.0%      10.3%      36.2%
```

Two designs, opposite verdicts, same tool. The per-step tool *never* overtakes the unaided model,
and it gets steadily worse: from $0.97\times$ the unaided accuracy at $k=1$ down to
$0.38\times$ at $k=32$. The single call crosses over at $k=5$ and reaches
$1.34\times$ by $k=32$.

{{eq:tool-error-reallocation}} explains both. Unaided accuracy is $0.96^k$. The per-step tool is
$(0.97 \times 0.96)^k = 0.9312^k$. That is a *smaller* base, so it falls further behind at every
step. The single call is $0.97^k \times 0.96$. That has the larger base, paid for with a one-off
penalty. **The per-step design pays the parse cost $k$
times; the single-call design pays it once.**

So the design question is not whether to use a tool, but how many times to hand control across the
boundary. That is the difference between {{cite:gao2023pal}}'s write-the-program-once approach and
an interleaved one. This table shows what interleaving costs when later steps do not really need
earlier results.

Here is a sweep of translation accuracy at $k=12$, against an unaided baseline of $61.5\%$:

```
  translation   unaided   tool per   one tool
     accuracy                 step       call
---------------------------------------------
        99.9%     61.5%      61.1%      94.7%
        99.0%     61.5%      54.3%      85.0%
        97.0%     61.5%      42.5%      66.6%
        95.0%     61.5%      33.7%      51.6%
        88.0%     61.5%      13.1%      20.7%
```

The crossover sits near the execution accuracy itself: **a tool helps exactly when the model is
better at calling it than at doing the work.** That sounds like it is true by definition, but it
is not. Both halves are usually assumed rather than measured. And the column is steep. Dropping
translation accuracy from $99\%$ to $95\%$ costs the single call $33.4$ points at $k=12$. So how
reliably a model uses a tool is a property of the model *paired with a particular interface*, not
of the model alone.

Finally, the latency (waiting time), at $k=12$. The per-step tool makes twelve round trips for
$42.6\%$ accuracy. The single call makes one round trip for $66.8\%$. Per round trip, that is
$3.55\%$ against $66.80\%$.

## 10. Production Considerations

Use a check wherever one exists, and measure the whole curve rather than one point. If accuracy
follows coverage as you raise the budget, your check is complete enough. If accuracy flattens
while the pass rate rises, it is not. {{eq:incomplete-check-limit}} tells you what you are
heading toward.

Monitor the pass rate as a main metric, next to accuracy. A pass rate climbing toward $100\%$
while accuracy stays flat is the signature of the failure in {{sec:9-practical-example}}. You
cannot see it in accuracy alone.

Keep boundary crossings to a minimum. Use one program per problem rather than $k$ interleaved
calls. Use batched queries rather than one after another. Interleave only where a later step
really needs an earlier result. The accuracy argument and the latency argument point the same
way, and their benefits add up.

Measure $p_t$ and $p_e$ before adopting a tool: per-step translation accuracy against your actual
interface, and per-step execution accuracy on your actual task. If $p_t \le p_e$, the tool makes
things worse, while making the trace look more rigorous.

Constrain the call instead of hoping it comes out right. Grammar-constrained decoding, a schema the
model has seen, a response format with no ambiguity: these raise $p_t$ and
$p_r$ directly. {{sec:6-mathematical-foundation}} says improving $p_t$ has the exponential return.

Treat the test suite as an optimisation target, not just a testing harness. That means reviewing,
on purpose and with suspicion, what it *cannot* catch. It also means resisting the temptation to
read line coverage as defect coverage. They are different quantities, and only the second appears
in {{eq:specification-is-the-ceiling}}.

## 11. Common Mistakes

**Reading a green check as a correct answer.** A passing answer is correct with probability
{{eq:specification-is-the-ceiling}}. For one of the specifications in
{{sec:9-practical-example}}, that was $22\%$.

**Raising the sample budget without auditing the specification.** Extra compute against a complete
check is pure profit. Against an incomplete one, it is pressure on the gap. You cannot tell the two
apart from the accuracy curve alone until it flattens.

**Interleaving tool calls by default.** The per-step design in {{sec:9-practical-example}} loses at
every chain length, and it is what most agent scaffolds (the code wrapped around a model to let it
act) do.

**Adding a tool for a one-step task.** You pay the translate-and-read-back cost whether the problem
needs it or not. At $k=1$ there is no compounding advantage to make up for it.

**Assuming tool use is a fixed ability of the model.** $p_t$ is a property of the model *and* the
interface. Changing the schema can move it by several points. {{sec:9-practical-example}} shows
what several points cost at $k=12$.

**Using line coverage to judge how complete the specification is.** Line coverage measures which
code ran, not which defects would be caught.

## 12. Failure Modes

*The green run.* An incomplete specification with a large sample budget passes everything, and
ships defects at the rate {{eq:specification-is-the-ceiling}} allows. The monitoring that would
catch it is the pass rate. Almost nobody sets an alert on that, because a high pass rate looks like
success.

*Confidently wrong tool output.* A badly translated call runs correctly and returns an
official-looking number computed from the wrong inputs. This is harder to spot than an arithmetic
slip, because the trace contains a real computation.

*Correct execution of a wrong breakdown.* The interpreter runs the model's program faithfully, but
the program answers a different question. In {{cite:gao2023pal}}'s split, this is entirely the
model's responsibility.

*Latency blowup from interleaving.* $k$ serial round trips with a growing context is close to the
worst request shape in {{part:15}}'s cost model. Under heavy load it gets worse much faster than
linearly.

*Specification gaming during training.* When the check is the reward ({{cite:deepseek2025r1}}),
the generator is optimised to find the specification's gaps, not just to stumble on them now and
then.

## 13. Alternatives

**A learned verifier.** This is the subject of {{ch:rsn-supervision}}, and the fallback where no
checker exists. Its ceiling is $q$. {{sec:9-practical-example}} measures the distance between
$q < 1$ and $q = 1$: it is the difference between a curve that flattens at $72\%$ and one that
reaches $100\%$.

**Self-consistency.** See {{ch:rsn-self-consistency}}. It is cheaper than a tool and needs no
interface, but it is limited by the generator's mode (most common answer). Where a checker exists,
self-consistency is always worse. Where none exists, it is often the best selector available.

**Constrained decoding.** Instead of checking after generation, make invalid output impossible to
produce ({{part:8}}). This raises $p_t$ toward 1 for the structural part of a call (its format). It
is the cheapest available way to make tool use more reliable.

**Formal verification.** This is the complete-specification case taken seriously. A proof assistant
makes $\sum_{b \notin \mathcal{D}} \pi_b$ truly zero for the specified property. The cost is
writing the specification. And that, the rest of this chapter argues, is work you were doing
implicitly anyway.

**Training the reasoning in.** {{cite:deepseek2025r1}} uses the checker during training rather than
when answering, which turns a per-request cost into a one-off cost. That trade pays off when you
serve many requests. The warning from {{sec:7-internal-mechanics}} still applies: the specification
becomes an optimisation target.

## 14. Evaluation

Report accuracy *and* pass rate together, across the range of sample budgets. When they move apart,
that diagnoses the specification. Neither one shows it alone.

Plot accuracy against coverage. If they match, your check is complete enough for the current mix
of errors. Any gap that remains is the precision term in {{eq:specification-is-the-ceiling}}, and
you can measure it directly.

Measure $p_e$, $p_t$ and $p_r$ separately. They are three numbers, each cheap to get. Together they
predict all of {{eq:tool-error-reallocation}}, including the crossover you should expect.

Count boundary crossings per request, and report accuracy per crossing, not only per request. The
twentyfold difference at $k=12$ in {{sec:9-practical-example}} is invisible in end-to-end accuracy.

And hold out whole defect *types*, not just examples. A specification tested on the defects it was
written for will always look complete. The useful test brings in a kind of defect the tests were
not designed for, and measures whether the pass rate notices.

## 15. Advanced Concepts

**Specification synthesis.** If the specification is the ceiling, then generating it is the most
valuable thing a model could do: write the tests, then write code that passes them. The obvious
danger is that a model writing both is {{ch:rsn-self-consistency}}'s correlated critic in a new
costume. The tests will be blind to exactly the defects the code contains.
{{maturity:EMERGING}}.

**Partial checks as a gradient.** A check does not have to be all-or-nothing. Property-based
testing (checking general rules on many random inputs), fuzzing (throwing random or malformed
inputs at code) and runtime assertions each cover a slice of
$\sum_b \pi_b$. Combining several checks with different blind spots is the practical way to raise
the ceiling. It is the same decorrelation argument as {{eq:recoverable-mass}}, applied to
specifications instead of critics.

**Verification-generation gaps.** The whole test-time-compute approach assumes that checking is
easier than producing. Where a checker exists, this is true by definition. Where none exists, the
gap is a measurable property of the task, and it is mostly unmeasured. {{maturity:RESEARCH FRONTIER}}, and the
question underneath all of {{part:16}}.

**Tool use as a trained capability.** You can raise $p_t$ by training rather than by prompting.
The exponential return shown in {{sec:6-mathematical-foundation}} makes that a better investment
than it looks. The catch is that it is specific to one interface, so it must be redone when the
interface changes.

## 16. Connection to Previous Chapters

{{ch:rsn-test-time-compute}} introduced the verifier-quality parameter and showed its value growing
with the sample budget. This chapter is the extreme case. The interesting result is that $q = 1$
changes the curve's *shape* rather than lifting it: coverage becomes accuracy, and coverage is
something you can buy.

The compounding result from {{ch:rsn-cot}} is the whole of the second listing. There are three
geometric decays that differ only in their base, and the decision about the tool comes down to
which base is larger.

The lucky-chain rate from {{ch:rsn-supervision}} comes back as the undetected-defect mass in
{{eq:specification-is-the-ceiling}}. A right answer from wrong reasoning and a wrong answer that
passes the tests are the same kind of thing. Both cap what a selector can deliver, whatever the
budget.

The correlated-critic problem from {{ch:rsn-self-consistency}} returns in
{{sec:15-advanced-concepts}}. A model that writes both the tests and the code is its own critic
again.

Ahead: {{ch:rsn-benchmarks}} closes {{part:16}} by asking what any of these numbers mean. The
distinction from this chapter, between passing the specification and being correct, applies
directly to benchmark scores.

## 17. Exercises

1. In the first listing, make the defect prior uniform (all defects equally common) instead of
   skewed. Re-run the incomplete-specification table. Explain why the order of the rows changes.

2. Derive $k^{*}$ from {{eq:tool-error-reallocation}}, and check it against the measured crossover
   in the second listing. Where does the prediction sit compared with the observed $k = 5$?

3. Add a third design to the second listing: one call every $m$ steps. Sweep $m$
   and find the best value at $k = 32$.

4. Make the check *unsound* as well as incomplete, so it sometimes fails a correct sample. Measure
   how that differs from incompleteness. Which is worse, and why?

5. Implement the idea of combining checks from {{sec:15-advanced-concepts}}: use two checks with
   different blind spots. Measure the ceiling as a function of how much their catches overlap.

6. Take a real test suite you own. Estimate $\sum_{b \in \mathcal{D}} \pi_b$ by deliberately
   adding defects of several kinds and seeing which are caught. Compare the result with the
   line-coverage number the suite reports.

## 18. Interview Questions

1. Why does an executable check change the *shape* of the accuracy-versus-compute curve, and not
   just its level?

2. Your agent passes its tests on every task but still ships bugs. What do you measure first?

3. When does adding a calculator make a model worse at arithmetic?

4. Why does one program beat twelve tool calls, when the per-step translation accuracy is the
   same?

5. A colleague proposes raising the sample budget tenfold now that you have a test suite. What
   would you want to know first?

6. What is the difference between a test suite used as an evaluation harness and one used as an
   optimisation target?

## 19. Research Questions

1. Can you estimate the undetected-defect mass $\sum_{b \notin \mathcal{D}} \pi_b$ without knowing
   the defects? For example, from disagreement between checks written independently, or from how
   often sampling finds solutions that pass but differ from each other?

2. Is there a training signal that rewards a specification for being *complete*, rather than
   rewarding code for passing a given specification?

3. How large is the gap between verifying and generating on tasks with no checker, and can you
   measure it without one?

4. Does a model that writes its own tests share blind spots with the code it writes, in a way you
   can measure? Can separating the two jobs into different architectures reduce that?

5. How reliably a model uses a tool depends on the interface. Is there an interface design that
   generalises, such as a schema style or calling convention that lets a model use unseen tools
   with high $p_t$?

## 20. Chapter Summary

An executable check makes the verifier exact. The result is a change of shape, not of level. A
learned verifier took a system from $9.6\%$ to
$72.3\%$ across a $128\times$ budget, flattening as it went. A complete check took it to
$100\%$, equal to coverage at every point ({{eq:check-turns-coverage-into-accuracy}}). The limiting
factor moves off verification and onto the sample budget, which is the one resource in
{{part:16}} you can buy.

What replaces it as the limit is the specification. An incomplete check has a precision that does
not depend on $n$ ({{eq:specification-is-the-ceiling}}). So extra compute approaches a ceiling set
by the specification: $66\%$, $37\%$ and $22\%$ for checks that catch four, three and two of five
defect types. The failure is quiet. Shipped correctness stayed flat while the pass rate went to
$100\%$. So the system reports a green run on every problem while shipping defects $78\%$ of the
time. **A tool moves the binding constraint from verification to specification.** That is a large
improvement, but it is not the same as removing the constraint.

The tool call itself is not free. It trades execution error for translation and reading-back
error ({{eq:tool-error-reallocation}}), and the maths comes down to comparing geometric bases. A
per-step tool at $(0.97 \times 0.96)^k$ lost to an unaided model at $0.96^k$ at *every* chain
length tested, sliding from $0.97\times$ to $0.38\times$. The same tool called once per problem,
at $0.97^k \times 0.96$, crossed over at $k=5$ and reached $1.34\times$ by $k=32$. That is because
the parse cost is paid once per boundary crossing, while the translation advantage compounds with
every step.

So the decision needs three measurements: per-step execution accuracy, per-step translation
accuracy against your actual interface, and reading-back accuracy on your actual response format.
If translation beats execution, the tool wins by a margin that grows exponentially with chain
length. Then cross the boundary as few times as possible. And whatever the check says, watch the
pass rate.

## 21. Further Reading

{{cite:gao2023pal}} is the backbone of this chapter. Its opening observation is the whole argument:
models break problems down correctly and then make arithmetic mistakes, so keep the breakdown and
hand the solving to a program.

{{cite:yao2023react}} is the interleaved design. It is worth reading next to the second listing in
{{sec:9-practical-example}}. Interleaving is the right architecture when later steps depend on
earlier results, and an expensive one when they do not.

{{cite:sprague2024tocot}} is the reason this chapter exists. If the gains from chain-of-thought are
concentrated where a solver does the job better, then the solver is the answer.

Read {{cite:brown2024monkeys}} for the coverage curve that a complete check turns directly into
accuracy. Read {{cite:deepseek2025r1}} for what happens when the checker becomes the training
signal instead of a filter used while answering.
