---
id: aise-generation
number: 183
part: XXI
tier: full
status: draft
requires: [amdahl-bounds-the-stack, execution-is-not-correctness,
           free-check-before-paid-check, habituation]
provides: [acceptance-is-not-correctness, generated-code-is-under-reviewed,
           ratio-decides-acceptance, writing-is-a-small-share,
           visible-half-is-what-is-reported]
citations: [becker2025devproductivity, jimenez2023swebench, chan2024mlebench,
            testini2025dsautomation, huang2024selfcorrect]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Explain why *acceptance rate* — the share of a tool's code suggestions that a
  developer keeps — is not a measure of quality, and what it cannot see.
- Say why people review generated code less carefully than code they write
  themselves, and what that costs.
- Apply the ratio rule that decides which suggestions you should accept.
- Compute the *Amdahl bound* on automating the writing stage. This is the largest
  possible speedup of a whole task when you speed up only one part of it.
- Explain the mechanism behind a measured $39$-point gap between what developers
  report about these tools and what measurement shows.

## 2. Why This Matters

Code is the domain with the strongest *verifier* in this book. A verifier is anything
that checks whether work is right. In code, tests run and pass or fail. A compiler
rejects programs that are badly formed. {{ch:as-specialized}} found that how far an
agent can go in a domain is set by whether it can check its own work. By that
standard, software engineering should be the success story. And mostly, it is.

This part asks how far that strong checking gets you. It opens with the narrowest
case: a tool that suggests the next few lines of code while you type.

Code completion tools are measured by **acceptance rate**: the share of suggestions a
developer keeps. {{sec:9-practical-example}} shows why that is not a measure of
quality. A suggestion can end in three ways. You can reject it. You can accept it and
it is correct. Or you can accept it and it is subtly wrong. Acceptance rate cannot tell
the last two apart ({{eq:acceptance-is-not-correctness}}). Across the experiment, the
*apparent* seconds spent per block of code fall the whole way. But the total cost,
once you include the debugging later, *rises*.

A second effect makes this worse. **People review generated code less carefully than
code they write** ({{eq:generated-code-is-under-reviewed}}). This is not laziness.
Reading is cheaper than writing. And code that looks finished feels like a completed
product rather than a rough draft. In the experiment, letting review depth fall from a
full review to a tenth of one cut the apparent time by $20\%$. But it raised the true
cost by $65\%$.

Put together, these give the chapter's most useful measurement. With high acceptance
and shallow review, the *apparent* saving is $+66\%$ and the *true* saving is $-171\%$.
The two have **opposite signs**: one says you saved time, the other says you lost a lot
of it. And the developer can see only the first one.

That is the mechanism behind a real result.
{{cite:becker2025devproductivity}} ran a *randomised trial* — an experiment where
chance decides which tasks get the tool, so the comparison is fair. It used sixteen
experienced open-source developers, $246$ tasks, and mature repositories they had
worked on for five years on average. Before starting, the developers forecast that AI
would make them $24\%$ faster. Afterwards, they estimated it had made them $20\%$
faster. When measured, they were **$19\%$ slower**
({{eq:visible-half-is-what-is-reported}}). In plain words: they felt faster and were
actually slower.

## 3. Prerequisites

{{ch:aids-stack}}'s {{eq:amdahl-bounds-the-stack}}. That rule says speeding up one
stage can only speed up the whole job as much as that stage's share allows. This
chapter applies it to a coding task and finds that writing is only $15\%$ of the work.

{{ch:aids-text-to-sql}}'s {{eq:execution-is-not-correctness}} and
{{eq:free-check-before-paid-check}}. Their pattern comes back here. The damaging
failure is the one that looks fine, and the cheap check is the one nobody runs.

{{ch:ag-termination}}'s {{eq:habituation}}. *Habituation* means people stop paying
close attention to something that happens over and over. It explains why review depth
drops as the number of suggestions grows, rather than staying the same.

## 4. Intuitive Explanation

Picture a developer typing. A suggestion appears. They read it, it looks right, and
they press tab to accept it.

Three things could be true. First, it is correct, and they saved thirty seconds.
Second, it is obviously wrong, and they rejected it at the cost of a glance. Third, it
is *plausibly* wrong. It has the right shape but the wrong boundary condition, or a
slightly different comparison. In that case they have just accepted a bug that will
take fifteen minutes to find in three weeks' time.

Acceptance rate counts the first and third cases together. So really it measures how
*persuasive* suggestions are. Persuasiveness goes along with quality, but it is not the
same thing. In plain words: a convincing wrong answer and a right answer both get the
same tick.

Now the second effect. This is the one worth really taking in.

To write code, you must decide what it should do. To read code, you only need to decide
whether you agree with what it does. That is a lower bar. You reach it faster, and a
tired developer reaches it without thinking. On top of that, a suggestion arrives
*looking finished*: neatly formatted, believable, complete. A blank line forces you to
make a decision. A believable function invites you to agree.

So review depth falls. It falls further as suggestions become routine — this is
{{ch:ag-termination}}'s habituation, happening inside a code editor.
{{sec:9-practical-example}} finds that this costs more than the acceptance problem
does.

Put the two effects together and you get a system where how it *feels* and what it
*does* point in different directions. The saving is immediate, all in one place, and
easy to see: you watched the tool write the function. The cost comes later, spread
out, and gets blamed on something else. A forty-minute debugging session does not
announce that twelve of its minutes belong to a suggestion you accepted an hour ago.

Next, the second listing asks where the time in a coding task really goes. The answer
is the same as {{ch:aids-stack}}'s answer for data science, moved over to code.

Writing the code is about $15\%$ of the task. The rest is understanding the issue,
finding where the change belongs, getting it to actually work, and merging it in. So
making writing *free* — not just fast, but taking no time at all — gives only about a
$1.17\times$ speedup.

That is the whole Amdahl argument, and it is unkind to the stage everyone means when
they say "AI coding". But it is not the interesting half.

The interesting half is this: the stages the tool does not speed up are stages it can
*slow down*. Reviewing generated code takes longer than reviewing your own. Debugging
code you did not write takes longer than debugging code you did. Merging a change
whose reasoning you did not follow takes longer too.

{{sec:9-practical-example}} finds the break-even point. The tool pays off if it adds
less than about $26\%$ to review, debugging and integration. If it adds more, it costs
you time.

That is why the effect flips from good to bad across different settings. Think of an
expert on a mature codebase they know well. They already write fast. And they hold a
huge amount of knowledge about the codebase's rules that the tool lacks. That is the
least favourable case for the tool. A beginner, or anyone working on unfamiliar code
or a brand-new project, is in a much better position. **The randomised trial studied
the hardest case.** That is what makes its result important. It is also why the result
does not carry over to every setting.

## 5. Formal Explanation

Now the same ideas as formulas.

**Acceptance and correctness.** Let a suggestion be correct with probability $p$,
accepted with probability $a$, and reviewed with depth $d \in [0,1]$ where a full
review catches a fraction $c_0 d$ of incorrect accepted suggestions. Think of depth as
how thorough the review is, from zero (no look at all) to one (a full review). For each
block, let $T$ be the time to write it by hand, $g$ the cost of a glance, $r$ the cost
of a full review, and $D$ the cost of a bug that escapes:

$$\mathbb{E}[\text{apparent}] = g + (1-a)T + a\,r d, \qquad \mathbb{E}[\text{true}] = \mathbb{E}[\text{apparent}] + a(1-p)(1 - c_0 d)\,D$$ (eq:acceptance-is-not-correctness)

The apparent term is decreasing in $a$ and in $-d$; the escape term is increasing in
both. In plain words: accepting more and reviewing less both make the work *feel*
cheaper, and both make the hidden bug cost bigger. **The two parts move in opposite
directions for both of the things you control.** That is why what you feel and what is
measured drift apart.

**Review depth.** Now ask how each cost changes as you review more deeply. You do this
by taking the derivative with respect to $d$:

$$\frac{\partial}{\partial d}\mathbb{E}[\text{apparent}] = ar > 0, \qquad \frac{\partial}{\partial d}\mathbb{E}[\text{true}] = ar - a(1-p)c_0 D$$ (eq:generated-code-is-under-reviewed)

The true cost goes down with deeper review whenever $D > r/((1-p)c_0)$. In words:
whenever an escaped bug costs more than a full review divided by the chance that the
review would have caught it. For realistic values this is easily true. So **deeper
review is always worth it, and always feels worse.**

**The ratio rule.** The best acceptance rate depends on $T$ and $D$ only through their
ratio. Accepting is worth it when the expected time saved is bigger than the expected
cost of an escaped bug:

$$T - rd > (1-p)(1 - c_0 d)\,D \quad\Longleftrightarrow\quad \frac{D}{T} < \frac{1 - rd/T}{(1-p)(1-c_0 d)}$$ (eq:ratio-decides-acceptance)

**Accept when the ratio of bug cost to time saved is small.** In practice that means
accepting long, mechanical blocks and rejecting short, subtle ones. The reason is that
the top of the fraction grows with what the suggestion saves, while the bottom does
not.

**Amdahl on the task.** Suppose a task has stages with times $t_i$, and a tool
multiplies each stage's time by $\mu_i$ (below one means faster, above one means
slower):

$$S = \frac{\sum_i t_i}{\sum_i t_i \mu_i}$$ (eq:writing-is-a-small-share)

Setting $\mu_{\text{write}} = 0$ and all others to $1$ bounds the speedup at
$1/(1 - t_{\text{write}}/\sum t_i)$. In plain words: even if writing takes no time at
all, the other stages are untouched. At a $15\%$ share that is $1.17$.

**The reported quantity.** Split the stages into visible ones $V$ and invisible ones
$I$. Visible stages are the ones you notice the tool helping with, like writing.
Invisible ones are where the extra cost hides, like later debugging. A developer's own
report follows only the visible stages, $V$:

$$\hat{S} = \frac{\sum_{i \in V} t_i}{\sum_{i \in V} t_i\mu_i}, \qquad S = \frac{\sum_i t_i}{\sum_i t_i \mu_i}$$ (eq:visible-half-is-what-is-reported)

and since $\mu_i < 1$ on $V$ and $\mu_i > 1$ on $I$ by construction, $\hat{S} > S$
always. **The self-report is pushed upward by exactly the friction it cannot see.**
And it is still an honest report of the half it *can* see.

The break-even friction $\phi^*$ solves
$\sum_V t_i \mu_i + \phi^* \sum_I t_i = \sum_i t_i$, giving:

$$\phi^* = 1 + \frac{\sum_V t_i (1 - \mu_i)}{\sum_I t_i}$$

In plain words: this is how much the tool may slow down the invisible stages before
its gains on the visible stages are used up.

## 6. Mathematical Foundation

Three lessons come out of the formulas.

**Both things you control push the two goals in opposite directions.** From
{{eq:acceptance-is-not-correctness}}, raising acceptance and lowering review depth
each improve the *felt* cost and worsen the *true* one. Suppose a developer optimises
what they feel. They will drift to a corner that is bad on both counts — and they will
experience the whole trip as getting better.

**The best setting depends on a ratio, not a rate.**
{{eq:ratio-decides-acceptance}} contains $D/T$. So the question "what acceptance rate
should I have?" has no single answer. It depends on the size of the suggestion and on
how costly a bug is in this codebase. Both of those change many times within one
working day.

**The error in self-reports always points one way.**
{{eq:visible-half-is-what-is-reported}} gives $\hat S > S$ unconditionally under the
stated sign pattern. That is a stronger claim than "self-reports are unreliable". It
says self-reports are wrong in a *known direction*. So a survey of developers cannot be
used as evidence about the effect, even if you average many answers. In plain words:
averaging lots of answers that all lean the same way still leans that way.

## 7. Internal Mechanics

### 7.1 The three outcomes of a suggestion

```mermaid {#fig:suggestion-outcomes caption="What acceptance rate can and cannot see. The two accepted branches are indistinguishable at the moment of acceptance, which is the moment the metric is recorded."}
flowchart TD
    S[suggestion appears] --> R{does it look right?}
    R -->|no| REJ["rejected<br/>cost: a glance"]
    R -->|yes| ACC[accepted]
    ACC --> C{is it right?}
    C -->|yes| GOOD["saved the typing"]
    C -->|no| BAD["defect, discovered later<br/>cost: a debugging session"]
    ACC -.->|"acceptance rate<br/>counts both"| M[(metric)]
```

The dotted edge is the problem. The metric is recorded at the moment the two accepted
branches look identical, and nothing later goes back to update it.

### 7.2 What makes a suggestion safe to accept

{{eq:ratio-decides-acceptance}} gives the principle. Four practical signs follow from
it.

**Length.** A long suggestion saves more time, so it can afford a higher chance of a
bug. This goes against the instinct to trust short suggestions because they are easier
to read.

**How mechanical it is.** Think of boilerplate, a repeated pattern, or code that fills
in a required interface. You can check that kind of code by looking at it rather than by
reasoning it through. So reviewing it is cheap, and bugs are easy to spot.

**Whether a test covers it.** This is {{ch:as-specialized}}'s verifier argument at the
level of one block. If a suggestion sits in code with good test coverage, there is an
independent check. An escaped bug is then caught by a test, not by a long debugging
session.

**Whether the logic is load-bearing.** A boundary condition, a comparison operator, an
error path: these are where plausible-but-wrong code lives. They are also short. So this
sign adds to the first one — short and subtle is the worst mix.

The combined rule: **accept long mechanical suggestions in tested code; type the
boundary conditions yourself.**

### 7.3 Why reading feels like reviewing and is not

The mechanism behind {{eq:generated-code-is-under-reviewed}} is worth stating
precisely. "Review generated code carefully" is advice everyone agrees with and nobody
follows.

Writing code forces a decision for every token, every small piece of code. You cannot
type the comparison without choosing which way it points. Reading code lets you make
one decision per *block*. You form an impression of what it does and check that
impression against what you wanted. This is faster and usually right. But it fails in
exactly the cases where the code does something *close to* what you expected.

Those are precisely the cases a language model produces. A model's errors are not
random. They are plausible, because plausibility is what the model is trained to
produce. So the way shallow review fails and the way generation fails are the same
failure, seen from two sides.

This is {{ch:as-failures}}'s correlation result in a small setting: **the reviewer's
blind spot and the generator's errors land in the same place.** The only difference is
that the reviewer here is a tired human rather than a second model.

### 7.4 The cheap check nobody runs

{{ch:aids-text-to-sql}} found a free step on the ladder of checks. The query had
already run, and nobody looked at whether the result was empty. Code completion has a
free step too.

**Run the tests before accepting the next suggestion.** Not when you commit, but when
you accept. The cost is whatever the test suite costs. For a well-organised project,
that is seconds. And it turns a bug that would escape into one that announces itself,
at the moment when the context for fixing it is still in your head.

Why is this not standard practice? Speed. A suggestion arrives in a second, and a test
suite takes twenty. But that is the wrong comparison. The real comparison is against
the fifteen minutes an escaped bug costs. {{sec:9-practical-example}}'s ratio table
shows which side that lands on.

If your full suite is slow, the same argument applies to whatever part of it is fast.

### 7.5 Where the friction actually comes from

The invisible stages in {{eq:visible-half-is-what-is-reported}} get worse for three
clear reasons. Telling them apart matters, because each has a different fix.

**Comprehension debt.** Code you did not write is code whose reasoning you do not
carry in your head. Debugging it later means rebuilding that reasoning — work that
nobody did when the code was written. Like a loan, the cost is paid later. *Fix: read
the suggestion as though you will have to debug it, because you will.*

**Constraint violation.** A mature codebase has *invariants* — rules that must always
hold — that the tool does not know. For example: this module must not import that one;
this function must never allocate memory; this error must be passed upward rather than
just logged. A suggestion that breaks one of these looks fine and is wrong in a way only
a maintainer would notice. *Fix: this is what {{ch:aise-repo}} is about. It is the
strongest argument for giving the tool context from the whole repository.*

**Scope creep.** A suggestion often does more than you asked. It handles a case you were
not dealing with, adds a parameter, or makes something more general. Accepting it makes
the change bigger. And nobody reviews the extra part, because it was not the point of
the change. *Fix: reject suggestions that go beyond the scope you intended, even when
they are correct.*

The third is the least talked about and the easiest to avoid.

### 7.6 Reading the productivity trial honestly

{{cite:becker2025devproductivity}} is the most careful measurement available. It is
also easy to read too much into, in either direction.

**What it shows.** With random assignment, on real tasks, in mature repositories: a
$19\%$ slowdown. This held up across the twenty possible explanations the authors
checked. It also shows a $39$-point gap between what developers estimated and what was
measured. That gap is the finding that applies most widely. It means what practitioners
tell you about these tools is not evidence.

**What it does not show.** That the effect holds for other developers, other codebases,
or other tool setups. Sixteen developers is a small sample. Experienced maintainers on
repositories they have worked on for five years are just one cell of
{{sec:9-practical-example}}'s last table. And the model says that cell is the one where
the tool can help least and add the most friction.

**What to do with it.** The right reading is not "these tools do not work". Nor is it
"this study is not representative". The right reading is that **the effect depends on
the setting, and flips sign within the range of realistic settings.** So each team has
to measure it rather than assume it either way. And that measurement cannot be a
survey.

### 7.7 Why this part is not the pessimistic one

Two chapters of this book have now measured an automation and found the total effect
smaller, or worse, than it felt. It would be easy to see a pattern there that is not
real.

The difference in software engineering is that **the verifier is real.** Tests run. A
compiler rejects badly formed programs. A type checker rejects a whole class of the
plausible-but-wrong errors this chapter is about — automatically and for free.
{{ch:as-specialized}} found that this is exactly what sets how far a domain can go. And
software has the strongest verifier of any domain in the book.

That changes the shape of every recommendation. In {{ch:aids-agentic-eda}}, exploring
data had no verifier. So the advice there was structural and defensive: hold data back,
count your comparisons, and do not let unchecked output spread. Here the advice can be
constructive, because **the escape cost that dominates
{{eq:ratio-decides-acceptance}} is something a team controls.**

Improve test coverage and $D$ falls, because the test suite catches a bug instead of a
debugging session three weeks later. Adopt stricter typing and $(1-p)$ falls for a whole
class of errors. Shorten the feedback loop and the friction on the invisible stages
falls directly.

Each of those moves the ratio. And moving the ratio is what makes higher acceptance
safe. So the right order is the opposite of how teams usually adopt these tools:
**invest in verification first, and let the acceptance rate follow from it.** The usual
way is to let acceptance rise first and then ask verification to catch up.

This also explains something practitioners report and this chapter's model predicts.
Teams with strong test suites and fast pipelines describe these tools far more
favourably than teams without. They are not more optimistic people. They are working at
a different $D/T$, and the same rule gives them a different answer.

## 8. Implementation

There are two listings. The first puts a price on acceptance and review depth. The
second breaks a coding task into stages and reproduces the self-report gap.

```python {tier=A name=acceptance-is-not-correctness}
"""Accepting a suggestion is not the same as having working code.

Code completion is measured by acceptance rate: what share of suggestions a
developer keeps. That is a real number and it is not a quality measure, for the
reason ch:aids-text-to-sql found about queries -- the damaging outcome is the one
that looks fine.

A suggestion can be rejected (costs a glance), accepted and correct (saves the
typing), or accepted and subtly wrong (saves the typing and costs a debugging
session later). The third case is the one acceptance rate cannot see
(eq:acceptance-is-not-correctness).

There is a second effect that makes it worse and that this listing measures
separately: generated code is REVIEWED LESS CAREFULLY than written code, because
reading is cheaper than writing and finished-looking code invites less scrutiny
(eq:generated-code-is-under-reviewed).
"""
import numpy as np

rng = np.random.default_rng(4967)

M = 60000
TYPE_TIME = 42.0        # seconds to write the block by hand
GLANCE = 4.0            # seconds to read and reject a suggestion
REVIEW_FULL = 18.0      # seconds to review a suggestion properly
DEBUG_COST = 900.0      # seconds to find and fix a subtle defect later
P_SUGGEST_OK = 0.72     # a suggestion is correct this often


def run(n_blocks=1, m=M, accept_rate=0.30, review_depth=1.0,
        p_ok=P_SUGGEST_OK, catch_full=0.80, type_time=TYPE_TIME,
        review_full=None):
    """One block of code. `review_depth` scales how thoroughly an accepted
    suggestion is reviewed; 1.0 means as carefully as hand-written code.

    Returns (seconds spent, defects escaped per block).
    """
    offered = np.ones(m, dtype=bool)
    correct = rng.random(m) < p_ok
    # A developer accepts more often when the suggestion looks right, but
    # cannot fully distinguish correct from plausible-wrong.
    look_right = correct | (rng.random(m) < 0.55)
    accepted = look_right & (rng.random(m) < accept_rate / 0.72)

    # Reviewing scales with the size of the suggestion, not with a constant.
    rev = REVIEW_FULL * (type_time / TYPE_TIME) if review_full is None         else review_full
    time = np.zeros(m)
    time[~accepted] = GLANCE + type_time
    time[accepted] = GLANCE + rev * review_depth

    # A wrong-but-accepted suggestion is caught in review with a probability
    # proportional to review depth.
    bad = accepted & ~correct
    caught = bad & (rng.random(m) < catch_full * review_depth)
    time[caught] += type_time          # fix it by hand after catching it
    escaped = bad & ~caught
    time[escaped] += DEBUG_COST * 0.0  # the debug cost lands later, counted apart

    return float(time.mean()), float(escaped.mean()), float(accepted.mean())


print(f"One block of code: {TYPE_TIME:.0f}s to write by hand. A suggestion costs")
print(f"{GLANCE:.0f}s to glance at, {REVIEW_FULL:.0f}s to review properly, and is")
print(f"correct {P_SUGGEST_OK:.0%} of the time. A subtle defect that escapes costs")
print(f"{DEBUG_COST:.0f}s later.")
print()
print(f"{'acceptance rate':>17}{'seconds/block':>15}{'defects escaped':>17}"
      f"{'true cost':>12}")
print("-" * 61)
tab = {}
for a in (0.0, 0.15, 0.30, 0.50, 0.70):
    t, e, acc = run(accept_rate=a)
    tab[a] = (t, e, t + e * DEBUG_COST)
    print(f"{a:>17.0%}{t:>15.1f}{e:>17.3f}{t + e * DEBUG_COST:>12.1f}")

print()
print()
print("The same, with review depth falling as suggestions become routine --")
print("which is what happens, because finished-looking code invites less")
print("scrutiny than a blank line does.")
print()
print(f"{'review depth':>14}{'seconds/block':>15}{'defects escaped':>17}"
      f"{'true cost':>12}")
print("-" * 58)
rd = {}
for d in (1.0, 0.7, 0.45, 0.25, 0.1):
    t, e, acc = run(accept_rate=0.30, review_depth=d)
    rd[d] = (t, e, t + e * DEBUG_COST)
    print(f"{d:>14.0%}{t:>15.1f}{e:>17.3f}{t + e * DEBUG_COST:>12.1f}")

print()
print()
print("Apparent speed against true cost. The apparent saving is what a")
print("developer experiences; the true cost includes the debugging.")
print()
base = run(accept_rate=0.0)[0]
print(f"{'acceptance':>12}{'review depth':>14}{'apparent saving':>17}"
      f"{'true saving':>14}")
print("-" * 57)
ap = {}
for a, d in ((0.30, 1.0), (0.30, 0.45), (0.55, 0.45), (0.70, 0.25)):
    t, e, _ = run(accept_rate=a, review_depth=d)
    true = base - (t + e * DEBUG_COST)
    ap[(a, d)] = (base - t, true)
    print(f"{a:>12.0%}{d:>14.0%}{(base - t) / base:>17.1%}"
          f"{true / base:>14.1%}")

print()
print()
print("The break-even: how good a suggestion must be for shallow review to be")
print("worth it, at a 30% acceptance rate.")
print()
print(f"{'suggestion correct':>20}{'deep review':>14}{'shallow review':>17}"
      f"{'better':>10}")
print("-" * 61)
be = {}
for p in (0.55, 0.72, 0.85, 0.95, 0.99):
    deep = run(accept_rate=0.30, review_depth=1.0, p_ok=p)
    shal = run(accept_rate=0.30, review_depth=0.35, p_ok=p)
    dc = deep[0] + deep[1] * DEBUG_COST
    sc = shal[0] + shal[1] * DEBUG_COST
    be[p] = (dc, sc)
    print(f"{p:>20.0%}{dc:>14.1f}{sc:>17.1f}"
          f"{('shallow' if sc < dc else 'deep'):>10}")

print()
print()
print("And the variable that actually decides it: how much typing a")
print("suggestion saves, against what an escaped defect costs. The ratio is")
print("what matters, so this sweeps the size of the suggestion.")
print()
print(f"{'a suggestion saves':>20}{'defect/save ratio':>19}"
      f"{'best acceptance':>17}{'true cost':>12}")
print("-" * 68)
sz = {}
for tt in (12.0, 42.0, 150.0, 600.0):
    best, bv = None, 1e18
    for a in (0.0, 0.15, 0.30, 0.5, 0.7, 0.9):
        for d in (0.25, 0.45, 0.7, 1.0):
            t, e, _ = run(accept_rate=a, review_depth=d, type_time=tt)
            v = t + e * DEBUG_COST
            if v < bv:
                best, bv = (a, d), v
    sz[tt] = (best, bv)
    print(f"{tt:>20.0f}{DEBUG_COST / tt:>19.0f}{best[0]:>17.0%}{bv:>12.1f}")

print()
print()
print("At each size, the best acceptance rate and the review depth that goes")
print("with it.")
print()
print(f"{'a suggestion saves':>20}{'best acceptance':>17}{'best depth':>13}")
print("-" * 50)
for tt in (12.0, 42.0, 150.0, 600.0):
    (a, d), _ = sz[tt]
    print(f"{tt:>20.0f}{a:>17.0%}{d:>13.0%}")

print(f"""
The first table moves the wrong way. True cost rises from {tab[0.0][2]:.1f}
seconds per block at zero acceptance to {tab[0.7][2]:.1f} at
{0.7:.0%} -- **accepting more suggestions costs more in total**, because the
typing saved is smaller than the debugging added
(eq:acceptance-is-not-correctness).

The seconds-per-block column falls the whole way, from {tab[0.0][0]:.1f} to
{tab[0.7][0]:.1f}. That column is what a developer feels. The true-cost column is
what happens.

The second table adds the effect that makes it worse and that nobody meters.
Holding acceptance at {0.30:.0%} and letting review depth fall from
{1.0:.0%} to {0.1:.0%}, apparent time falls from {rd[1.0][0]:.1f} to
{rd[0.1][0]:.1f} seconds and true cost rises from {rd[1.0][2]:.1f} to
{rd[0.1][2]:.1f}.

**Generated code gets reviewed less carefully than written code**
(eq:generated-code-is-under-reviewed), and the reason is not laziness. Reading is
cheaper than writing, so the same amount of attention goes further and feels like
more; and finished-looking code presents as a completed artefact rather than as a
draft. A blank line demands a decision. A plausible function demands agreement.

The third table is the one to carry, because it is the mechanism behind a real
measurement. At {0.70:.0%} acceptance with {0.25:.0%} review depth, the apparent
saving is {ap[(0.70, 0.25)][0] / base:+.1%} and the true saving is
{ap[(0.70, 0.25)][1] / base:+.1%}.

**The two numbers have opposite signs**, and the developer only has access to the
first one. cite:becker2025devproductivity found experienced developers estimating
they had been made 20% faster while measurement showed them 19% slower -- a
39-point error, by people who had just done the work. This table is what that looks
like block by block.

The break-even table says when shallow review is defensible: at
{0.99:.0%} suggestion correctness and not before. At {0.95:.0%} -- which would be a
remarkable model -- deep review still wins.

And the last two tables give the rule that is actually usable, because acceptance
rate is the wrong thing to tune. What decides it is the RATIO of what a suggestion
saves to what a defect costs.

At a ratio of {DEBUG_COST / 12.0:.0f} -- a small suggestion, an expensive
codebase -- the best acceptance rate is {sz[12.0][0][0]:.0%}. At a ratio of
{DEBUG_COST / 600.0:.0f} -- a large mechanical block -- it is
{sz[600.0][0][0]:.0%}.

**Accept long mechanical suggestions and be sceptical of short subtle ones.** The
saving scales with the size of the suggestion and the risk is roughly constant per
acceptance, so the ratio is what matters and the crossover in this table sits
around a defect costing ten times what the suggestion saves.

That is a rule a developer can apply in the moment, which "your acceptance rate
should be 30%" is not.""")
```

The second listing asks where a coding task's time goes.

```python {tier=A name=writing-is-a-small-share}
"""Where a coding task's time goes, and why speeding up typing does so little.

cite:becker2025devproductivity ran a randomised controlled trial: 16 experienced
open-source developers, 246 tasks, mature repositories they averaged five years
on. Developers forecast AI would make them 24% faster. Afterwards they estimated
it had made them 20% faster. It made them 19% SLOWER.

That is three numbers and the interesting one is the gap between the second and
the third: a 39-point error in self-assessment, by people who had just done the
work.

This listing decomposes a coding task and asks which arrangement of effects
reproduces that pattern (eq:writing-is-a-small-share). The structure is
ch:aids-stack's: a stage that gets automated is a stage that was small, and the
automation adds work elsewhere.
"""
import numpy as np

# Minutes per task, by stage, for an experienced developer on a familiar
# codebase. These are this listing's assumptions, stated so they can be checked.
# (stage, baseline minutes, AI multiplier, is the change VISIBLE to the developer)
STAGES = [
    ("understand the issue",   18.0, 0.95, True),
    ("locate the change",      22.0, 0.80, True),
    ("write the code",         16.0, 0.45, True),
    ("review what was written", 9.0, 1.60, False),
    ("get it actually working", 31.0, 1.35, False),
    ("integrate and land it",  14.0, 1.05, False),
]

BASE = sum(s[1] for s in STAGES)

print("An experienced developer's task on a codebase they know, by stage.")
print()
print(f"{'stage':>26}{'minutes':>10}{'share':>8}{'with AI':>10}{'change':>10}"
      f"{'visible?':>11}")
print("-" * 75)
for name, base, mult, vis in STAGES:
    print(f"{name:>26}{base:>10.0f}{base / BASE:>8.0%}{base * mult:>10.1f}"
          f"{base * (mult - 1):>+10.1f}{('yes' if vis else 'no'):>11}")

total_ai = sum(s[1] * s[2] for s in STAGES)
print("-" * 75)
print(f"{'total':>26}{BASE:>10.0f}{1.0:>8.0%}{total_ai:>10.1f}"
      f"{total_ai - BASE:>+10.1f}")
print()
print(f"   measured effect: {total_ai / BASE - 1:+.0%} on task time")

print()
print()
print("What the developer EXPERIENCES: only the visible stages, which are the")
print("ones where the tool is doing something in front of them.")
print()
vis_base = sum(s[1] for s in STAGES if s[3])
vis_ai = sum(s[1] * s[2] for s in STAGES if s[3])
inv_base = sum(s[1] for s in STAGES if not s[3])
inv_ai = sum(s[1] * s[2] for s in STAGES if not s[3])
print(f"{'':>26}{'baseline':>11}{'with AI':>10}{'change':>10}")
print("-" * 57)
print(f"{'visible stages':>26}{vis_base:>11.0f}{vis_ai:>10.1f}"
      f"{vis_ai / vis_base - 1:>+10.0%}")
print(f"{'invisible stages':>26}{inv_base:>11.0f}{inv_ai:>10.1f}"
      f"{inv_ai / inv_base - 1:>+10.0%}")
print(f"{'all stages':>26}{BASE:>11.0f}{total_ai:>10.1f}"
      f"{total_ai / BASE - 1:>+10.0%}")
print()
print(f"   Self-estimate, if only visible stages register: "
      f"{vis_ai / vis_base - 1:+.0%}")
print(f"   Measured:                                       "
      f"{total_ai / BASE - 1:+.0%}")
print(f"   Gap:                                            "
      f"{abs(vis_ai / vis_base - total_ai / BASE):.0%} points")

print()
print()
print("Amdahl on the stage everyone means by 'AI coding'. Perfect automation")
print("of writing, and nothing else changed:")
print()
write = next(s for s in STAGES if s[0] == "write the code")
print(f"{'writing time':>26}{'total':>10}{'speedup':>10}")
print("-" * 46)
for mult, label in ((1.0, "unchanged"), (0.45, "as measured"),
                    (0.10, "near-perfect"), (0.0, "free")):
    t = BASE - write[1] * (1 - mult)
    print(f"{label:>26}{t:>10.1f}{BASE / t:>10.2f}x")

print()
print()
print("The two effects separated. 'Assistance' is the speedup on the stages AI")
print("helps; 'friction' is the slowdown on the ones it does not.")
print()
print(f"{'friction multiplier':>21}{'total':>10}{'effect':>10}{'verdict':>12}")
print("-" * 53)
fr = {}
for f in (1.0, 1.1, 1.25, 1.35, 1.6):
    t = sum(s[1] * (s[2] if s[3] else 1.0 + (s[2] - 1.0) * (f - 1.0) / 0.35)
            for s in STAGES)
    t = sum(s[1] * s[2] if s[3] else s[1] * f for s in STAGES)
    fr[f] = (t, t / BASE - 1)
    print(f"{f:>21.2f}{t:>10.1f}{t / BASE - 1:>+10.0%}"
          f"{('faster' if t < BASE else 'slower'):>12}")

print()
print()
print("And where the effect flips. The break-even friction, and what it implies")
print("about which developers and codebases benefit.")
print()
lo, hi = 1.0, 2.0
for _ in range(60):
    mid = (lo + hi) / 2
    t = sum(s[1] * s[2] if s[3] else s[1] * mid for s in STAGES)
    if t < BASE:
        lo = mid
    else:
        hi = mid
breakeven = (lo + hi) / 2
print(f"   break-even friction multiplier: {breakeven:.2f}")
print(f"   i.e. the tool pays off if it adds less than "
      f"{(breakeven - 1) * 100:.0f}% to review, debugging and integration.")
print()
print(f"{'setting':>34}{'assistance':>12}{'friction':>10}{'effect':>10}")
print("-" * 66)
SETTINGS = [
    ("expert, mature familiar codebase", 0.45, 1.35),
    ("expert, unfamiliar codebase", 0.45, 1.10),
    ("novice, any codebase", 0.35, 1.05),
    ("greenfield, few constraints", 0.25, 1.00),
]
st = {}
for label, wmult, f in SETTINGS:
    t = 0.0
    for name, base, mult, vis in STAGES:
        if name == "write the code":
            t += base * wmult
        elif vis:
            t += base * mult
        else:
            t += base * f
    st[label] = t / BASE - 1
    print(f"{label:>34}{wmult:>12.2f}{f:>10.2f}{t / BASE - 1:>+10.0%}")

print(f"""
The share column is the first finding and it is ch:aids-stack's exactly. **Writing
the code is {16 / BASE:.0%} of the task.** Understanding, locating, debugging and
integrating are the other {1 - 16 / BASE:.0%}.

So the Amdahl table is unsurprising once the share is known: making writing FREE
gives a {BASE / 94.0:.2f}x speedup on the task. Not free -- free. The stage that
"AI coding" means is the stage that was already small.

The second table is the mechanism this listing was built for.

Visible stages -- the ones where the tool is doing something on screen -- improve
by {vis_ai / vis_base - 1:.0%}. Invisible stages -- reviewing, getting it actually
working, landing it -- worsen by {inv_ai / inv_base - 1:+.0%}. The total is
{total_ai / BASE - 1:+.0%}.

**A developer who registers the visible stages would report being
{abs(vis_ai / vis_base - 1):.0%} faster while being {total_ai / BASE - 1:+.0%}
slower**, a gap of {abs(vis_ai / vis_base - total_ai / BASE) * 100:.0f} points.

cite:becker2025devproductivity measured that gap at 39 points -- self-estimate
-20%, measurement +19% -- and this decomposition reproduces its shape from
plausible per-stage assumptions. Note the honest discrepancy: this listing's
parameters produce {total_ai / BASE - 1:+.0%} where the trial measured +19%, which
means the real friction on the invisible stages was **larger** than assumed here,
not smaller.

The reason the gap exists at all is that the two effects land in different places.
The assistance is concentrated, immediate and observed. The friction is diffuse,
delayed, and indistinguishable from the ordinary difficulty of software. A
developer debugging for forty minutes does not experience twelve of those minutes
as attributable to the suggestion they accepted an hour ago.

**The self-report is not dishonest. It is a faithful report of the visible half.**

The friction table locates the boundary. The break-even multiplier is
{breakeven:.2f}: **the tool pays off if it adds less than
{(breakeven - 1) * 100:.0f}% to review, debugging and integration** and costs time
if it adds more.

Which makes the last table the important one, because it says who is on which side.

An expert on a mature codebase they know well: {st['expert, mature familiar codebase']:+.0%}.
The same expert on unfamiliar code: {st['expert, unfamiliar codebase']:+.0%}. A
novice: {st['novice, any codebase']:+.0%}. Greenfield work with few constraints:
{st['greenfield, few constraints']:+.0%}.

**The effect changes sign across settings**, and it does so for a legible reason:
assistance is worth most where the developer's own writing speed is the constraint,
and friction is worst where the code has many constraints the developer knows and
the tool does not.

cite:becker2025devproductivity studied experienced open-source developers on mature
repositories they averaged five years on -- **the least favourable cell in this
table**, and also the cell where the strongest claims are usually made. That is not
a criticism of the study; it is the reason its result is important and the reason
it does not generalise to every setting.

The practical readings are three.

**Do not infer the effect from how it feels.** The felt quantity and the measured
quantity have different signs in some settings and nobody can tell from inside.

**Expect the benefit where writing is the constraint** -- unfamiliar APIs,
boilerplate, greenfield, novices -- and expect friction where the constraint is
knowing what the code must not break.

**And measure it on your own work**, because the parameters that decide this are
per-team and the sign flips inside the plausible range.""")
```

## 9. Practical Example

The first listing prices one block of code. It takes $42$ seconds to write by hand.
Suggestions are correct $72\%$ of the time. A bug that escapes costs $900$ seconds
(fifteen minutes):

```
  acceptance rate  seconds/block  defects escaped   true cost
-------------------------------------------------------------
               0%           46.0            0.000        46.0
              30%           39.4            0.013        51.0
              70%           30.6            0.030        57.5
```

**Apparent time falls the whole way, and true cost rises**
({{eq:acceptance-is-not-correctness}}). Review depth makes it worse:

```
  review depth  seconds/block  defects escaped   true cost
----------------------------------------------------------
          100%           39.4            0.013        51.2
           45%           34.7            0.041        71.2
           10%           31.5            0.059        84.7
```

**Generated code gets reviewed less carefully than written code**
({{eq:generated-code-is-under-reviewed}}). A blank line forces a decision; a believable
function invites agreement.

The two effects together:

```
  acceptance  review depth  apparent saving   true saving
---------------------------------------------------------
         30%          100%            14.6%        -11.3%
         55%           45%            45.4%       -105.0%
         70%           25%            66.4%       -170.7%
```

**Opposite signs.** And the developer can see only the first column.

Since acceptance rate is the wrong dial, here is the rule you can actually use:

```
  a suggestion saves  defect/save ratio  best acceptance   true cost
--------------------------------------------------------------------
                  12                 75               0%        16.0
                  42                 21               0%        46.0
                 150                  6              90%       124.8
                 600                  2              90%       263.3
```

**Accept long mechanical suggestions, and be sceptical of short subtle ones**
({{eq:ratio-decides-acceptance}}). The time saved grows with the size of the suggestion,
but the risk per acceptance does not.

The second listing breaks down a task for an experienced developer on code they know:

```
                     stage   minutes   share   with AI    change   visible?
---------------------------------------------------------------------------
      understand the issue        18     16%      17.1      -0.9        yes
         locate the change        22     20%      17.6      -4.4        yes
            write the code        16     15%       7.2      -8.8        yes
   review what was written         9      8%      14.4      +5.4         no
   get it actually working        31     28%      41.9     +10.9         no
     integrate and land it        14     13%      14.7      +0.7         no
```

**Writing is $15\%$ of the task**, so:

```
              writing time     total   speedup
----------------------------------------------
               as measured     101.2      1.09x
                      free      94.0      1.17x
```

Making writing *free* gives $1.17\times$ ({{eq:writing-is-a-small-share}}). In plain
words: a task that took an hour would still take about fifty-one minutes.

And the mechanism behind the gap:

```
                             baseline   with AI    change
---------------------------------------------------------
            visible stages         56      41.9      -25%
          invisible stages         54      71.0      +31%
                all stages        110     112.9       +3%
```

**A developer who notices only the visible stages reports being $25\%$ faster while
actually being $3\%$ slower** ({{eq:visible-half-is-what-is-reported}}). That is a
$28$-point gap from believable assumptions. {{cite:becker2025devproductivity}} measured
$39$ points, which means the real friction was *larger* than assumed here.

The break-even friction is $1.26$. In plain words: the tool pays off if it adds less
than $26\%$ to review, debugging and integration. That decides who benefits:

```
                           setting  assistance  friction    effect
------------------------------------------------------------------
  expert, mature familiar codebase        0.45      1.35       +4%
       expert, unfamiliar codebase        0.45      1.10       -8%
              novice, any codebase        0.35      1.05      -12%
       greenfield, few constraints        0.25      1.00      -16%
```

**The effect changes sign across settings.** The randomised trial studied the least
favourable cell. That is what makes its result important, and also why it does not
carry over everywhere.

## 10. Production Considerations

Do not report acceptance rate as a quality metric. It is recorded at the moment when the
good and bad branches look identical.

Accept long mechanical suggestions. Type the boundary conditions, comparisons and error
paths yourself.

Run the fast tests when you accept a suggestion, not when you commit. That turns an
escaped bug into one that announces itself while the context is still in your head.

Reject suggestions that go beyond the scope you intended, even correct ones. Nobody
reviews the extra part.

Read a suggestion as though you will debug it later, because you will.

Expect a benefit where writing is the bottleneck. Expect friction where the hard part
is knowing what not to break.

Measure the effect on your own team, on real tasks, with a comparison group. And do not
measure it with a survey — its error always points the same way.

## 11. Common Mistakes

**Treating acceptance rate as quality.** It counts correct and plausible-but-wrong
suggestions together.

**Tuning toward a target acceptance rate.** The best setting is a ratio, and it changes
within a single working day.

**Trusting short suggestions because they are easy to read.** Short suggestions save the
least time and carry the subtle logic.

**Letting review depth drift down.** It is the bigger of the two effects and the harder
to see.

**Accepting correct suggestions that do more than you asked.** The extra part escapes
review entirely.

**Surveying developers about the effect.** The error in self-reports has a known
direction.

**Assuming the trial's slowdown applies to every setting**, or dismissing it because it
does not.

## 12. Failure Modes

*Plausible-wrong acceptance.* The typical failure: right shape, wrong boundary, found
three weeks later.

*Review erosion.* Review depth falling as volume grows, invisibly, as suggestions become
routine.

*Comprehension debt.* Code in the repository that nobody has reasoned through —
including the person who committed it.

*Silent scope growth.* Changes bigger than intended, because a suggestion offered more.

*Constraint violation.* A believable change that breaks a rule only a maintainer knows
about.

*Confident testimony.* A team sincerely reporting big gains, based only on the visible
half.

## 13. Alternatives

**Suggestions in bigger pieces.** Whole functions or files instead of lines. This raises
the time saved per acceptance and moves the ratio in your favour. It is the setting of
{{ch:aise-swe-agents}}.

**Test-first generation.** Write the test first, generate code against it, and let the
verifier grade the suggestion. This is the strongest setup available, and it is
{{ch:aise-testing}}'s subject.

**Explain before you accept.** The developer must say what the suggestion does before
accepting it. This forces deeper reading, at a real cost to the flow of work.

**Suggestions as reference, not insertion.** Show the code, but make the developer type
it. Slower, but it removes comprehension debt entirely.

**Only offer completion on tested code.** Where a verifier exists, the escape cost
falls by an order of magnitude — about ten times. The ratio rule then allows much higher
acceptance.

## 14. Evaluation

Measure how often bugs escape from accepted suggestions. Do this by tagging lines that
came from suggestions and tracking later fixes to them. This is the number acceptance
rate pretends to stand for, and you can recover it from version control.

Measure review depth directly — the time between a suggestion appearing and its
acceptance. Watch it over weeks. The trend tells you what is happening.

Measure how long tasks take using random assignment, not a survey.

Report the setting alongside any productivity claim: how experienced the developers
are, how mature the codebase is, and how familiar they are with it. Whether the effect
is positive or negative depends on these.

And measure what a bug costs in your own codebase. It is the denominator in the only
rule this chapter gives you.

## 15. Advanced Concepts

**Verification at the moment of acceptance.** Running the relevant tests inside the
editor before you accept, as fast as suggestions appear. The engineering challenge is
choosing which tests to run. The payoff follows directly from
{{eq:ratio-decides-acceptance}}. {{maturity:EMERGING}}.

**Tracking bugs back to suggestions.** Tagging generated lines through version control,
so escape rates are measured rather than guessed.

**Suggestions that know when they are guessing.** Imagine a completion that signalled
when it was unsure about a boundary condition. That would let review depth follow the
risk instead of following how tired you are. {{maturity:RESEARCH FRONTIER}}.

**Completion that knows the rules.** Feeding the codebase's architectural rules into
the suggestion's context. This attacks the biggest source of friction directly, and it
is {{ch:aise-repo}}'s subject.

## 16. Connection to Previous Chapters

{{ch:aids-stack}}'s Amdahl argument carries over exactly. The automated stage is small
because being easy to check made it efficient first.

{{ch:aids-text-to-sql}}'s free-check finding comes back here as running the tests when
you accept, rather than when you commit.

{{ch:as-failures}}'s correlation result appears in miniature. A model's errors are
plausible, and shallow review fails on plausible errors. So the generator's errors and
the reviewer's blind spot fall in the same region.

{{ch:ag-termination}}'s habituation explains why review depth drifts down rather than
holding steady.

Ahead: {{ch:aise-repo}} takes up the problem of knowing the codebase's rules, which
{{sec:7-internal-mechanics}} identifies as the biggest source of friction. And
{{ch:aise-swe-agents}} moves to the setting where the suggestion is a whole change.

## 17. Exercises

1. Derive the review-depth condition from
   {{eq:generated-code-is-under-reviewed}}. Then evaluate it using your own team's bug
   cost.

2. Measure your team's bug cost. Sample recent bug fixes and time how long the
   investigation took.

3. Add testing at acceptance time to the first listing, as an escape probability that
   test coverage reduces. Find how much it moves the best acceptance rate.

4. Change the second listing's settings to model a beginner on unfamiliar code. Check
   whether the effect becomes positive or negative.

5. Model scope creep explicitly, as accepted suggestions that make the change bigger.
   How much of the friction does it explain?

6. Time three of your own tasks to estimate your stage shares. Compute your Amdahl
   bound.

## 18. Interview Questions

1. Your completion tool reports a $35\%$ acceptance rate. What have you learned?

2. Which suggestions should you accept without close review?

3. Why do people review generated code less carefully than code they write?

4. You make writing code free. How much faster is the task?

5. Developers report a $20\%$ speedup, and measurement shows a $19\%$ slowdown. Are
   they lying?

6. Would you expect a junior or a senior engineer to benefit more? Why?

## 19. Research Questions

1. Can verification at acceptance time be made fast enough to run as quickly as
   suggestions appear?

2. Can bugs that came from suggestions be reliably traced through version control?

3. Does the productivity effect really flip sign across the settings the model
   predicts?

4. Can a model signal its own uncertainty about a boundary condition well enough to
   adjust how closely you review?

5. How much of the measured friction comes from comprehension debt, from constraint
   violation, and from scope creep?

## 20. Chapter Summary

Code completion is measured by acceptance rate. That number is recorded at the moment
when correct and plausible-but-wrong suggestions look identical. Across the experiment,
the apparent time per block fell the whole way. But the true cost, including later
debugging, *rose* from $46.0$ to $57.5$ seconds ({{eq:acceptance-is-not-correctness}}).

**People review generated code less carefully than code they write**
({{eq:generated-code-is-under-reviewed}}). Reading lets you make one decision per
block, while writing forces one per token. And a believable function invites agreement,
while a blank line forces a decision. Letting review depth fall from full to a tenth
cut apparent time by $20\%$ and raised true cost by $65\%$. A model's errors are
plausible by design, so shallow review's blind spot and the generator's errors are the
same region.

Together these give opposite signs. With high acceptance and shallow review, the
apparent saving is $+66\%$ while the true saving is $-171\%$. The rule you can use is
not an acceptance rate but a ratio: **accept long mechanical suggestions, and type the
boundary conditions yourself** ({{eq:ratio-decides-acceptance}}). The crossover comes
at about the point where a bug costs ten times what the suggestion saves.

Breaking the task down, **writing is $15\%$ of it**. So making writing free gives
$1.17\times$ ({{eq:writing-is-a-small-share}}). The stages the tool does not speed up
are stages it can slow down, through comprehension debt, constraint violation and scope
creep. The break-even is a friction multiplier of $1.26$.

That explains a measured result. {{cite:becker2025devproductivity}} found sixteen
experienced developers who forecast being $24\%$ faster, estimated afterwards they were
$20\%$ faster, and measured **$19\%$ slower**. Splitting stages into visible and
invisible reproduces that pattern ({{eq:visible-half-is-what-is-reported}}). The error
is *signed* — it always points one way. The self-report is an honest account of the
half the developer can see.

The effect changes sign across settings: $+4\%$ for an expert on mature, familiar code,
and $-16\%$ on a brand-new project. The trial studied the least favourable case. So the
honest conclusion is neither that the tools do not work nor that the study is
unrepresentative. **The effect has to be measured team by team, and it cannot be
measured by asking people.**

## 21. Further Reading

{{cite:becker2025devproductivity}} is worth reading in full, including its twenty
possible explanations. It is the most careful measurement available. Of its two
findings, the self-report gap is the one that applies more widely.

{{cite:jimenez2023swebench}} shows where this part goes next: resolving whole issues
rather than completing lines, with a verifier that actually runs the code.

{{cite:chan2024mlebench}} for the finding that the scaffolding around a model matters as
much as the model itself. That result comes back throughout this part.

{{ch:aids-stack}} for the Amdahl framing this chapter borrows, and
{{ch:aids-text-to-sql}} for the free-check argument that returns here as testing at
acceptance time.
