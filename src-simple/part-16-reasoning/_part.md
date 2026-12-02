---
id: part-16-intro
status: final
---

## What this part is for

{{part:15}} got a model running. This part is about getting it to *think*. It is
also the part of the book where the gap is widest between what a technique is said
to do and what it does when you measure it.

**The danger here is that people call any system "reasoning" if it answers problems
that look like they need reasoning.** That is not a definition. A part built around
that word would teach you nothing. So this part is built around *mechanisms* instead
— the actual parts that do the work. What do the extra in-between words buy you?
What can a selector (a part that picks the best of several answers) recover? What
can a critic (a part that judges an answer) work out about its own output? Built
this way, the part teaches you something that will still be true after the next
model comes out.

> **The rule for this part: every claim is a measurement, and every listing reports
> what it found, not what it was built to show.** A *listing* is one of the book's
> code programs. Five of the fourteen listings in this part disproved the idea they
> were written to support. Those are the most useful pages here. They are left
> exactly as they came out.

## The organising idea

**Every chapter answers one question: what is the binding constraint, and can you
buy your way past it?** The *binding constraint* is the one limit that actually
holds you back — the bottleneck. "Buying your way past it" means spending more
compute or more money to remove it.

```text
   CHAPTER                   WHAT IT BUYS               WHAT THEN BINDS
   ───────────────────────   ────────────────────────   ─────────────────────────
   146 (the measurement)     a test that separates      nothing you can buy
   147 intermediate tokens   serial computation         per-step reliability
   148 more samples          coverage                   the selector
   149 aggregation           some of the coverage       the generator's mode
   150 supervision           a better selector          the annotation budget
   151 an executable check   ALL of the coverage        the specification
   152 (the measurement)     a number you can trust     the rendering you chose
```

There is one thread that runs through the whole part, and it is the reason the
chapters come in this order: **everything in this part is limited by verification,
and verification is the part nobody plans a budget for.** *Verification* means
checking whether an answer is right. Here is how that thread shows up:

- Sampling (asking the model many times) produces candidate answers. A weak
  verifier cannot turn those candidates into a right answer.
- Voting is a verifier built from the generator's own *mode* — its most common
  answer.
- Reflection is a verifier made of the generator itself, judging its own work.
- Reward models are verifiers trained on a signal that may be biased (tilted in
  one direction).
- A test suite is a verifier that is exact but incomplete. It checks what it
  checks perfectly, but it does not check everything.

So the real subject of {{part:16}} is not reasoning. It is checking.

**A second thread also turned up, one nobody planned.** Chapter after chapter, the
thing that decided the result was not how good a component was. It was the *shape of
its errors* — the pattern of when and how it goes wrong:

| Chapter | The quoted property | What actually decided it |
|---|---|---|
| {{ch:rsn-cot}} | chain-of-thought helps | whether the task has serial depth |
| {{ch:rsn-test-time-compute}} | sample budget | whether errors are systematic |
| {{ch:rsn-self-consistency}} | critic accuracy | critic–solver error covariance |
| {{ch:rsn-supervision}} | process vs outcome | the lucky-chain rate |
| {{ch:rsn-tool-assisted}} | using a tool | how many boundary crossings |
| {{ch:rsn-benchmarks}} | the score | the variance nobody reports |

A few words in that table need a quick explanation. *Serial depth* means how many
steps must happen one after another. *Systematic* errors are the same mistake made
every time, not random slips. *Covariance* here means how much two parts tend to be
wrong on the same problems. A *lucky chain* is a wrong line of working that still
lands on the right answer.

**This is not a coincidence about reasoning.** It is what happens when a field tests
each part on its own and then uses the parts together. Accuracy is a *marginal* — a
single average over all problems. But every result in this part turned on a
*conditional* — how one part behaves given what another part just did. In plain
words: knowing that each player is good does not tell you whether the team works.

## Ten things worth knowing before you start

**Intermediate tokens buy serial steps, not intelligence.** A *token* is a piece of
text, about a word or part of a word, that the model reads or writes. A *forward
pass* is one run of the model from input to output. A forward pass through $L$
layers does $L$ operations one after another. Writing a token and reading it back
buys another $L$. In plain words: each word the model writes out gives it one more
"round" of thinking. {{cite:merrill2024cotexpressive}} proved that the budget of
tokens sorts problems into tiers. Logarithmic, linear and polynomial token budgets
(small, medium and larger budgets as the problem grows) land in different
*complexity classes* — different groups of problems a machine can solve.
{{ch:rsn-cot}} measures what this means in practice. Models that answer directly are
**100% correct inside the trained range of step counts and scatter between
10.7–56.3% outside it**. The same model with chain-of-thought (writing out its
working) is 100% correct at every length.

**And the chain is not the reason for the answer.** {{ch:rsn-cot}}'s second listing
builds a model with two heads (two output parts). Each head has its own goal, and
nothing ties them together. A shortcut carries **53.3% of the answer head's weight,
and zeroing it leaves accuracy at 100%**. So the model did learn the correct
computation, but the shortcut *overrides* it — it wins when the two disagree. The
quality of the stated reasons stays flat at about 28% while accuracy falls from 100%
→ 6.3%. In plain words: the written working and the final answer can come from
different places.

**Sampling and selecting are different purchases.** *Coverage* means the chance that
at least one of your samples is right. A budget 256× larger (256 times as many
samples) took coverage from **9.4% to 89.2%**. But the majority vote went from
**9.4% to 8.8%** — it got slightly worse. Then a control generator was built. It had
the same single-sample accuracy, and the only difference was that its errors were
random instead of systematic. Its vote went from **9.9% to 99.6%**. Same accuracy,
same task, and a 90-point swing caused only by the error *shape*.

**Systematic error caps coverage too.** In the same comparison, coverage reached
89.2% against 100%. Systematic error beats the generator and the selector at the
same time, and no budget gets past it. In plain words: if the model makes the same
mistake every time, asking it again does not help.

**Self-consistency is argmax versus sum.** *Greedy decoding* always picks the most
likely next token, so it follows the single most likely path. That is an *argmax* —
"take the biggest one". Voting instead returns the answer with the most total
probability mass, added up over all the different paths that reach it — a *sum*
({{cite:wang2023selfconsistency}}). {{ch:rsn-self-consistency}} measures **+8.4
points over greedy and +20.7 over a temperature-matched single sample**.
(*Temperature* is a setting that controls how random the sampling is.) It also finds
that the best temperature for the vote is not the best temperature for a single
answer.

**Reflection is self-consistency, done one step at a time and for more money.**
*Reflection* means the model critiques and revises its own answer. Two critics with
**identical confusion matrices** (exactly the same counts of right and wrong
judgements) produced different results. So what matters is covariance — whether the
critic is wrong on the same problems as the solver — not how good the critic is. The
self-critic accepted a correct proposal only **10.6% of the time on problems whose
modal answer was wrong**. It was backwards exactly where help was needed. And
revising toward its own critique reached **36.5% against a majority vote of 36.8%**
— slightly worse than simply voting.

**Outcome supervision is biased, not noisy.** *Outcome supervision* trains a model
using only whether the final answer was right. *Process supervision* checks each step
of the working. A fourfold increase in outcome labels (four times as many) moved
accuracy only **+0.6 points**, against **+3.1** for process supervision. The outcome
model had already learned everything its signal contained; more of the same signal
did not help. And the advantage of process supervision **reverses** when a wrong line
of working rarely reaches a right answer. This explains why {{cite:uesato2022process}}
and {{cite:lightman2023verify}} seemed to disagree.

**An executable check changes the shape of the curve, not its height.** An
*executable check* is one you can actually run, like a test. A learned verifier
flattened out at **72.3%** over a 128× budget. A complete check followed coverage all
the way to **100%**. Then the constraint moves somewhere else. If the specification
(the description of what counts as correct) is incomplete, accuracy is capped at
**66%, 37% or 22%** while the pass rate goes to **100%**. In plain words: every test
shows green on every problem, yet the code is still wrong 78% of the time.

**A tool is a boundary, and crossings are what cost.** Each time the model hands work
to a tool and takes the result back, it crosses a boundary. The same tool called at
every step **lost at every chain length** (from 0.97× down to 0.38× — that is, worse
than not using it). Called once per problem, it broke even at k=5 steps and reached
**1.34×**. The cost of parsing (translating to and from the tool) is paid once per
crossing. The benefit of the translation adds up with every step. So fewer crossings
win.

**A benchmark score is a draw** — like one roll of a die. Two models whose true
abilities differ by 1.2 points produced a measured gap with a standard deviation of
1.4. (The *standard deviation* says how much a number jumps around from one
measurement to the next.) **The worse model won on 21.5% of renderings.** A
*rendering* is one particular wording of the same question. Averaging over eight
renderings fixes this. More trials per item does not, because **96.7% of the
variance was the wording**. In plain words: the score mostly measured how the
question was phrased, not the model.

## What this part deliberately does not cover

**How reasoning models are trained.** {{cite:deepseek2025r1}}'s RL recipe (RL is
*reinforcement learning*, learning from rewards) is named in {{ch:rsn-supervision}}.
It is developed in {{part:9}}'s alignment material. This part is about what the
behaviour *is* and what it costs at *inference* — when the trained model is being
used.

**Agents.** Multi-step tool use with memory, planning and environments belongs to
{{part:17}}. {{ch:rsn-tool-assisted}} stops at a single tool and the arithmetic of
calling it.

**Serving reasoning models.** The money side belongs to {{part:15}}. Here we use its
results rather than work them out again. Reasoning tokens are decode-phase output
tokens — tokens the model writes one at a time — and that is what makes long chains
of reasoning expensive.

**Evaluation infrastructure.** {{ch:rsn-benchmarks}} is about what a score means. It
is not about how to run an eval harness (the software that runs tests on a model).
That belongs to {{part:25}}.

## How to read it

{{ch:rsn-vs-generation}} and {{ch:rsn-cot}} are the foundation. In particular,
{{eq:chain-accuracy-compounds}} and the invariance criterion are used in every later
chapter. And {{eq:trace-and-answer-are-untied}} explains why
{{ch:rsn-self-consistency}}'s reflection result comes out the way it does.

{{ch:rsn-test-time-compute}} and {{ch:rsn-self-consistency}} make a single argument
in two steps. First: what does sampling buy? Second: what can combining the samples
recover from it? **Read them in order.**

{{ch:rsn-supervision}} and {{ch:rsn-tool-assisted}} are the building half. They show
how to build the verifier that everything else has been waiting for, and what happens
when that verifier is exact.

{{ch:rsn-benchmarks}} closes the part by asking what any of the earlier numbers mean.
It comes last on purpose. It applies {{ch:rsn-vs-generation}}'s test to the
measurements that the rest of the part relied on.

> **One thing to notice on a second reading**: several listings in this part got the
> *direction* of a published result right but not its *size*. For example,
> {{ch:rsn-supervision}} gets 20.7% against 19.5% on a measure where
> {{cite:uesato2022process}} reports 14.0% against 3.4%. Each time, the book explains
> why, and the reason always has the same shape: **a synthetic model of a component
> is a lower bound on what a well-built one does**. A *synthetic* model is a small,
> made-up stand-in; a *lower bound* is the least you can expect. The honest thing is
> to say which half of a result you have actually shown.
