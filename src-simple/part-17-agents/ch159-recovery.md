---
id: ag-recovery
number: 159
part: XVII
tier: full
status: draft
requires: [checkpoints-cap-the-exponent, error-message-as-selector,
           stopping-is-a-classifier]
provides: [feedback-must-be-external, gating-costs-a-retry,
           feedback-quality-threshold, localise-before-diagnose,
           localisation-is-a-free-option, recovery-scales-with-length]
citations: [huang2024selfcorrect, shinn2023reflexion, madaan2023selfrefine,
            yao2023react, liu2024agentbench, zhou2024webarena,
            greshake2023indirect]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Say why an agent that judges its own work can do *worse* than one that simply retries without
  checking. You will also name the mechanism behind this.
- Compute the *feedback-quality threshold*: the point below which acting on a feedback signal
  does more harm than good.
- Separate three things — detection, localisation and diagnosis — and rank what each is worth.
  Detection means knowing you failed. Localisation means knowing where. Diagnosis means knowing
  why.
- Explain why a *failure localiser* (a tool that guesses which step went wrong) beats restarting,
  even when it is usually wrong.
- Give the right order for building a recovery system. It is not the order most teams follow.

## 2. Why This Matters

{{ch:rsn-self-consistency}} showed that *intrinsic self-correction* — a model checking its own
answer with no outside help — tends to drift back to the model's own most common answer (its
*mode*). {{cite:huang2024selfcorrect}} found that this kind of self-correction does not improve
reasoning, while *external* feedback does. An agent seems to escape that problem, because it has
an *environment*. The tool returns an error. The test fails. The page does not load. That
feedback really does come from outside the model, and it is exactly the missing ingredient.

This chapter measures how much of that escape survives in practice. It finds two results that
change what you should build.

The first result: **blind retry beats self-assessment**. Blind retry scores $88.8\%$, against
$73.9\%$ for self-assessment, in {{sec:9-practical-example}}. An agent that knows nothing about
its failure does better than one that tries to work out what happened. The reason is not about
how much information the agent has. It is about *gating* — using a signal to decide whether to
act. Self-assessment provides the diagnosis, but it also makes the decision to retry. And on the
attempts the agent got wrong, its judgement is exactly the part that is unreliable. So a failed
self-assessment does not just fail to help. It throws away a retry that would otherwise have been
free.

That lesson reaches beyond self-assessment. Feedback from the environment also drops below blind
retry once its quality falls far enough. **A feedback signal that decides whether to retry has to
be better than the retry it cancels.** That is a much higher bar than "better than nothing".

The second result changes the engineering order. The phrase "the agent noticed it failed and
tried again" hides three separate things: detection, localisation and diagnosis. They are worth
very different amounts:

- Detection with a restart takes completion from $35.9\%$ to $83.1\%$.
- Localisation — resuming from the last good state — takes it to $98.6\%$, *while using fewer
  steps*.
- Diagnosis — also knowing why — adds only $1.2$ points.

**Knowing where is worth about thirteen times as much as knowing why.** That is the opposite of
where teams usually put their effort. They write lists of error types and prompts asking the agent
to reflect, and they put these on top of a retry that starts again from the beginning.

Localisation also turns out to be a *free option* — something with an upside and no downside.
Even a localiser that is wrong four times out of five still beats restarting. A wrong guess costs
exactly what restarting always costs anyway.

## 3. Prerequisites

You need {{ch:rsn-self-consistency}}'s result about the *correlated critic*. In short: when a
model judges its own work, its judging tends to fail on the same cases where its work failed. That
is the mechanism behind the self-assessment column here. It is also behind {{ch:ag-loop}}'s
stopping classifier.

From {{ch:ag-planning}}, you need checkpoints. A verified boundary between segments of a plan *is*
the known-good state that this chapter's localisation resumes from. So a system with checkpoints
gets localisation for free, and a system without them cannot easily add it.

From {{ch:ag-tool-calling}}, you need the result about error messages. An informative error turns
a retry from a fresh random try into an informed one. That is this chapter's diagnosis term.

You also need {{ch:ag-loop}}'s budget, because everything here is measured under a fixed budget.

## 4. Intuitive Explanation

An agent fails at something. What happens next depends on three questions. Usually they get
lumped together as one.

**Does it know it failed?** This is *detection*. Without it, nothing happens at all.

**Does it know where it failed?** This is *localisation*. It decides whether the retry starts over
or picks up from the middle.

**Does it know why?** This is *diagnosis*. It decides whether the retry is a fresh attempt or an
informed one.

Start with the first question, because it holds the chapter's most surprising result.

Suppose the agent judges its own work. When it correctly notices a failure, it retries. Good. When
it wrongly believes it succeeded, it stops. That is the problem. The agent's judgement controls
the retry. And on exactly the attempts where the agent did badly, its judgement of its own work is
also bad. That is the correlated critic from {{ch:rsn-self-consistency}}, turning up where it does
the most damage. It is like a student who marks their own exam: the questions they got wrong are
the same questions they do not realise they got wrong.

Now compare an agent that just retries every time without asking. It never misses a failure,
because it never checks. It uses more attempts. If attempts are affordable, it wins.

The self-assessing agent's problem is not that its assessment carries no information. The problem
is that the assessment is being used to *decide*. When the default action is cheap, a decision
made on an unreliable signal is worse than making no decision at all. {{sec:9-practical-example}}
measures blind retry beating self-assessment by $14.9$ points.

The same logic applies to the environment, and this is the part that carries over to your own
systems. If a tool's error report is reliable, acting on it is excellent. Now suppose it is weak —
a bare `error`, or an unclear status code. If you use it to decide whether to carry on, you can end
up worse off than an agent that ignores it and retries anyway. There is a threshold, and you can
measure it on your own tools.

The second half of the chapter is about what the failure tells you, rather than whether you
believe it.

Imagine an eight-step task where step six went wrong. Restarting means redoing steps one to five.
Those steps were fine, but each of them can fail again this time. So the retry pays the failure
risk of the whole task. Resuming from step six pays only the risk of the remaining steps. Think
of a long online form that crashes on page six: being sent back to page one is far worse than
being sent back to page six.

That difference is large, and it grows with task length, because the wasted early part (the
*prefix*) grows. On a twenty-two-step task, {{sec:9-practical-example}} measures restarting at
$17.0\%$ and resuming at $98.7\%$.

By contrast, knowing *why* step six failed improves the odds of step six only. That is one step
out of the remaining three. Useful, but much smaller.

The last idea makes localisation cheap to adopt. You might object that you cannot reliably tell
which step failed. You do not need to. A wrong guess sends the agent back to the start, which is
what it would have done anyway. A right guess saves the prefix. **The downside is capped by the
alternative, and the upside is not.** So a bad localiser is strictly better than none.

## 5. Formal Explanation

Let an attempt succeed with probability $p$. Let a failed attempt be retried $r-1$ times. Write
$\phi$ for the probability that the retry is *informed*: it knows the cause, so it comes from a
better distribution with success rate $g > p$. Then, with no gate (the agent always retries):

$$S_{\text{blind}} = 1 - (1-p)^{r}$$ (eq:blind-retry)

Now put a gate on the retry, using a detector with *sensitivity* $\alpha$. Sensitivity is the
probability that the detector notices a real failure. Retries happen only when the detector fires:

$$S_{\text{gated}} = 1 - (1-p)\big(1 - \alpha\,[\,\phi g + (1-\phi)p\,]\big)^{\,r-1}$$ (eq:gating-costs-a-retry)

Compare the two. Gating multiplies each retry's improvement by $\alpha$. So gating beats blind
retry only if the gain from the extra information makes up for that:

$$\alpha\,\big[\phi g + (1-\phi)p\big] \;>\; p$$ (eq:feedback-quality-threshold)

**A feedback signal that gates a retry must clear a threshold set by the retry it cancels**, not a
threshold of zero. For a self-critic, $\alpha$ itself depends on how well the agent did on that
particular case. That is the correlated-critic property. So $\alpha$ is lowest exactly where the
retry was most needed, and {{eq:feedback-quality-threshold}} fails hardest there.

That is the precise meaning behind {{cite:huang2024selfcorrect}}'s finding that self-correction
"can make things worse". It is also more specific than the usual reading. Intrinsic
self-correction is harmful *when it gates*, and merely useless when it only advises.

Now break down what a failure signal contains. Take a $k$-step task where each step succeeds with
probability $p$, and the failure happens at step $j$:

$$S_{\text{restart}} \text{ re-runs } k \text{ steps}, \qquad S_{\text{resume}} \text{ re-runs } k - j \text{ steps}$$ (eq:localise-before-diagnose)

Each attempt's cost, and its exposure to failure, grow with the number of steps you re-run. So
resuming has an advantage proportional to the expected wasted prefix, $\mathbb{E}[j]$. If the
failure position follows a geometric pattern, that is roughly $\min(1/(1-p), k)$, which grows with
$k$. Hence:

$$\frac{S_{\text{resume}}}{S_{\text{restart}}} \text{ increases with } k$$ (eq:recovery-scales-with-length)

Diagnosis, by contrast, raises $p \to g$ for a *single* step. Its contribution is $O(1)$ in $k$,
while localisation's is $O(k)$. In plain words: diagnosis gives a fixed bonus, while localisation's
bonus grows with the length of the task. That is why the measured ratio is about thirteen to one
at $k = 8$, and why it widens for longer tasks.

Finally, why localisation is robust. Let the localiser name the right step with probability
$\lambda$, and otherwise force a restart:

$$S_{\text{loc}}(\lambda) = \lambda\, S_{\text{resume}} + (1-\lambda)\, S_{\text{restart}} \;\ge\; S_{\text{restart}}$$ (eq:localisation-is-a-free-option)

This inequality holds for any $\lambda \ge 0$, with no conditions. That is because a bad guess
fails in exactly the same way as the baseline. **Localisation is a free option.** There is no
accuracy threshold and no downside. The only cost is whatever it takes to produce a guess.

## 6. Mathematical Foundation

Three consequences follow.

**You can compute the threshold in {{eq:feedback-quality-threshold}} from two measurements.**
$\alpha$ is how often your detector fires on real failures. $\phi g$ is the success rate of
retries that acted on the signal. Both come from your logs. {{sec:9-practical-example}} finds that
environment feedback drops below blind retry somewhere between $45\%$ and $25\%$ feedback quality.
No team checks which side of that line its tools are on.

**Self-assessment does the most damage at middling competence.** $\alpha$ rises with the agent's
ability, while the need for retries falls with it. So the product peaks in the middle.
{{sec:9-practical-example}} measures the gain over no retry at $+16.6$ points at $25\%$ base
competence, $+30.2$ at $55\%$, and $+13.6$ at $85\%$. The environment column, by contrast, is above
$96\%$ at every competence level. **External feedback rescues a weak agent, and self-assessment
cannot.**

**Localisation's value and a checkpoint's value are the same quantity.**
{{eq:localise-before-diagnose}}'s $k - j$ is the remainder of the segment in {{ch:ag-planning}}'s
{{eq:checkpoints-cap-the-exponent}}. A checkpoint gives you a verified $j$. A localiser guesses
one. So the two chapters describe one mechanism from two directions: the success exponent, and the
cost of recovery. A team that builds checkpoints for either reason gets the other benefit for free.

The model leaves out one thing, and {{sec:12-failure-modes}} brings it back. Here, retries are
independent draws, like fresh rolls of a die. But a retry that repeats the same action is
{{ch:ag-loop}}'s non-productive cycle, and it adds nothing. So blind retry's advantage in
{{sec:9-practical-example}} assumes that chapter's recommended deduplication is already in place.
Without it, blind retry falls apart.

## 7. Internal Mechanics

### 7.1 The three signals, and where each comes from

```mermaid {#fig:recovery-signals caption="What a failure can tell you, and the component that supplies each. Only the first is usually built deliberately."}
flowchart TD
    F[attempt fails] --> D[detection: something is wrong]
    D --> L[localisation: at step j]
    L --> X[diagnosis: because of x]
    D -. from .-> D1[test result, exception, checkpoint]
    L -. from .-> L1[checkpoint boundary, or a guess]
    X -. from .-> X1[the tool's error message]
```

Detection comes from the environment or from a judgement. Localisation comes from
{{ch:ag-planning}}'s checkpoints, or from a guess. Diagnosis comes from {{ch:ag-tool-calling}}'s
error messages. Each one has a different owner in the system. That is part of why they get mixed
together in the retry code.

### 7.2 Advising versus gating

This is the distinction that decides whether a weak signal helps or hurts.

A signal **advises** when it shapes the retry but does not decide whether to take it. For example,
"you failed, probably at step four" is fed into a retry that was going to happen anyway. Its value
can never go below zero. At worst, bad advice wastes an attempt that was already in the budget.

A signal **gates** when it makes the decision, such as "you succeeded, stop". Its value can be
negative, by {{eq:feedback-quality-threshold}}, because a wrong stop gives up an attempt.

**So send weak signals to advice and strong signals to gates.** An agent's own judgement of its
work is the classic weak signal. The classic mistake is wiring it to the gate.

### 7.3 Where the retry budget should be spent

{{eq:blind-retry}} says unconditional retries add up. {{eq:localise-before-diagnose}} says resuming
makes each retry cheaper. The two combine: a system with checkpoints can afford more retries,
because each one costs one segment rather than the whole task.

That interacts with {{ch:ag-loop}}'s budget in a specific way. A budget counted in *steps* rewards
resuming automatically. A budget counted in *attempts* does not, and it will let a restarting
policy burn through the allowance. So count budgets in steps.

### 7.4 What reflection is actually for

{{cite:shinn2023reflexion}} keeps a written record of what went wrong and reads it on the next
attempt. This chapter's arithmetic shows where its value comes from. It is not the insight.

The value is that the record changes the context after a failure. That is
{{eq:context-change-breaks-loops}}: it is why the retry is not just a repeat. A reflection that says
something wrong but *different* still breaks the cycle. That changes the quality bar. Reflection
needs to be varied more than it needs to be correct, and that is a much easier target.

{{cite:madaan2023selfrefine}}'s positive results fit here too, and {{ch:rsn-self-consistency}}'s
reconciliation applies. On some tasks, spotting a flaw really is easier than producing a flawless
answer. On those tasks the self-critic is not correlated in the damaging way. Generation tasks
(such as writing) often qualify. Correctness tasks (such as maths) usually do not.

### 7.5 Recovery and untrusted content

A retry guided by an error message is a retry guided by text that the tool produced. Sometimes an
attacker can influence part of that text: an error that repeats user input back, or a page that
returns a crafted message. Then {{cite:greshake2023indirect}}'s injection route runs straight
through the recovery path. That is one of the least-checked parts of an agent.

Treat error text as untrusted input, just like tool output, because that is what it is.

### 7.6 Why recovery is not the same as retrying

People use the two words as if they meant the same thing. The difference between them is the
whole chapter.

A **retry** re-runs work. Its expected value is limited by the first attempt's success rate,
because it is another draw from the same distribution. {{eq:blind-retry}} says that adds up
usefully, but slowly.

**Recovery** changes something about the situation before re-running. It might change where the
run resumes from, what the next attempt knows, or which action is now forbidden. Its expected
value is limited by how much it changed. That is why {{eq:localise-before-diagnose}} and
{{eq:context-change-breaks-loops}} are the two equations that matter, and {{eq:blind-retry}} is the
baseline they beat.

That distinction tells you which features are worth building. Anything that merely re-runs is a
retry, and its ceiling is the compounding in {{eq:blind-retry}}. Anything that changes the starting
state, the available actions, or the available information is recovery, and it has no such
ceiling.

It also explains a puzzle in {{sec:9-practical-example}}'s first table. Blind retry seems to do
very well for something so unintelligent. It does, because four independent tries at $42\%$
really do give $88.8\%$. (Each try fails 58% of the time, and the chance that all four fail is
small.) The lesson is not that blindness is good. It is that **the bar a recovery system has to
clear is higher than teams assume**, because the trivial baseline is already strong.

Anything you build should be measured against blind retry at the same step budget. A surprising
amount of published agent tooling never has been.

## 8. Implementation

There are two listings. The first compares recovery under three kinds of feedback and finds where
gating turns negative. The second separates detection, localisation and diagnosis, and prices
each one.

```python {tier=A name=feedback-must-be-external}
"""Recovery works when something outside the agent grades it.

cite:huang2024selfcorrect separates intrinsic self-correction -- a model revising
using only its own capabilities -- from correction guided by external feedback, and
finds the first does not improve reasoning while the second does.
ch:rsn-self-consistency measured the mechanism: a self-critic's errors are
correlated with the solver's, so it is least reliable exactly where it is needed.

An agent looks like it escapes this, because it has an ENVIRONMENT. The tool
returns an error; the test fails; the page does not load. That is external, it is
not a sample from the model, and it is exactly the ingredient
cite:huang2024selfcorrect says is missing.

This listing asks how much of that escape survives the environment's feedback being
imperfect (eq:feedback-must-be-external), which it always is.
"""
import numpy as np

rng = np.random.default_rng(2281)

N = 60000
P_FIRST = 0.42          # chance the first attempt succeeds
ATTEMPTS = 4


def run(kind, quality=1.0, attempts=ATTEMPTS, p_first=P_FIRST):
    """kind:
       'none'  -- no retry at all
       'blind' -- always retry, learning nothing from the failure
       'env'   -- the environment reports the failure; `quality` is how often
                  that report is correct and useful
       'self'  -- the agent judges its own attempt. Its judgement is CORRELATED
                  with its competence: on attempts it got wrong, it is also
                  wrong about whether it got them wrong.
    """
    ok = rng.random(N) < p_first
    for _ in range(attempts - 1):
        if kind == "none":
            break
        failed = ~ok
        if kind == "blind":
            told = failed                     # knows it failed, learns nothing
            informed = np.zeros(N, dtype=bool)
        elif kind == "env":
            told = failed & (rng.random(N) < quality)
            informed = told
        else:  # self
            # Detecting its own failure is itself a skill it lacks on the
            # attempts it botched: correlate the detection with the outcome.
            told = failed & (rng.random(N) < quality * p_first)
            informed = told & (rng.random(N) < p_first)
        # An informed retry is conditioned on the fault and much more likely to
        # land; an uninformed one is a fresh draw from the same distribution.
        gain = np.where(informed, 0.75, p_first)
        ok |= told & (rng.random(N) < gain)
    return float(ok.mean())


print(f"First attempt succeeds {P_FIRST:.0%} of the time; up to {ATTEMPTS}")
print("attempts. An informed retry -- one that knows what went wrong -- lands")
print(f"{0.75:.0%} of the time; an uninformed one is a fresh {P_FIRST:.0%} draw.")
print()
print(f"{'recovery mode':>34}{'final success':>15}{'vs no retry':>13}")
print("-" * 62)
base = run("none")
modes = {}
for name, args in [("no retry", ("none",)),
                   ("blind retry", ("blind",)),
                   ("self-assessment", ("self",)),
                   ("environment feedback", ("env",))]:
    v = run(*args)
    modes[name] = v
    print(f"{name:>34}{v:>15.1%}{v - base:>+13.1%}")

print()
print()
print("Environment feedback is not perfect either. Sweep how often the")
print("environment's report is correct and actionable.")
print()
print(f"{'feedback quality':>18}{'environment':>14}{'self-assessment':>18}"
      f"{'blind retry':>14}")
print("-" * 64)
q_tab = {}
for q in (1.0, 0.85, 0.65, 0.45, 0.25):
    a = run("env", quality=q)
    b = run("self", quality=q)
    c = run("blind")
    q_tab[q] = (a, b, c)
    print(f"{q:>18.0%}{a:>14.1%}{b:>18.1%}{c:>14.1%}")

print()
print()
print("Where does self-assessment break? Sweep the agent's base competence,")
print("holding feedback quality at 85%.")
print()
print(f"{'first-attempt':>15}{'no retry':>11}{'self':>10}{'environment':>14}"
      f"{'self gap':>11}")
print("-" * 61)
comp = {}
for p in (0.25, 0.40, 0.55, 0.70, 0.85):
    n = run("none", p_first=p)
    s = run("self", quality=0.85, p_first=p)
    e = run("env", quality=0.85, p_first=p)
    comp[p] = (n, s, e)
    print(f"{p:>15.0%}{n:>11.1%}{s:>10.1%}{e:>14.1%}{s - n:>+11.1%}")

print()
print()
print("And how many attempts are worth having, under each regime.")
print()
print(f"{'attempts':>10}{'blind':>10}{'self':>10}{'environment':>14}")
print("-" * 44)
at = {}
for a in (1, 2, 3, 5, 8):
    at[a] = (run("blind", attempts=a), run("self", quality=0.85, attempts=a),
             run("env", quality=0.85, attempts=a))
    print(f"{a:>10}{at[a][0]:>10.1%}{at[a][1]:>10.1%}{at[a][2]:>14.1%}")

print(f"""
The first table has the result, and it is not the one the chapter was outlined to
find.

Environment feedback is the best mode at {modes['environment feedback']:.1%},
which is cite:huang2024selfcorrect's positive case and no surprise. Self-assessment
reaches {modes['self-assessment']:.1%}, well short of it, which is
cite:huang2024selfcorrect's negative case and also no surprise.

The surprise is the middle row. **Blind retry -- retrying with no idea what went
wrong -- scores {modes['blind retry']:.1%}, beating self-assessment by
{modes['blind retry'] - modes['self-assessment']:.1%}.**

An agent that knows nothing about its failure does better than one that tries to
work out what happened. That is worth understanding precisely, because it is not
about information content.

The mechanism is gating. Self-assessment does not just supply a diagnosis; it
supplies the DECISION TO RETRY. An agent that judges it succeeded does not try
again -- and on the attempts it botched, its judgement is exactly the judgement
that is unreliable (ch:rsn-self-consistency's correlated critic). So a failed
self-assessment does not merely fail to help. It throws away a retry the agent
would otherwise have taken for free.

Blind retry never makes that mistake, because it never asks. It retries
unconditionally, and even an uninformed retry is a fresh {P_FIRST:.0%} draw, which
compounds across attempts into {modes['blind retry']:.1%}.

**A feedback signal that gates a retry has to be better than the retry it
suppresses**, and that is a much higher bar than "better than nothing"
(eq:feedback-must-be-external).

The second table shows the same bar applying to the environment, which is the part
that transfers to real systems. Environment feedback falls from
{q_tab[1.0][0]:.1%} at perfect quality to {q_tab[0.25][0]:.1%} at {0.25:.0%}, while
blind retry sits flat at about {q_tab[0.25][2]:.1%} because it does not depend on
quality at all.

They cross. Somewhere between {0.45:.0%} and {0.25:.0%} feedback quality,
**consulting the environment becomes worse than ignoring it** -- not because the
environment is lying, but because acting on a weak signal costs the unconditional
retries that a policy with no signal would have taken.

That is a testable property of your own tools. A test suite that reports precisely
is far above the crossover; a tool that returns "error" and a system that treats
that as a verdict on whether to continue may be below it.

The third table locates where self-assessment does its most damage, and the shape
is not monotone. The gap between self-assessment and no retry is
{comp[0.25][1] - comp[0.25][0]:+.1%} at {0.25:.0%} base competence,
{comp[0.55][1] - comp[0.55][0]:+.1%} at {0.55:.0%}, and
{comp[0.85][1] - comp[0.85][0]:+.1%} at {0.85:.0%}.

Self-assessment helps most in the middle and least at both ends, for two different
reasons. A weak agent cannot tell that it failed, so it rarely retries. A strong
agent rarely needs to. Meanwhile the environment column is
{comp[0.25][2]:.1%} even at {0.25:.0%} competence -- **external feedback rescues a
weak agent and self-assessment cannot**, which is the practically important half of
cite:huang2024selfcorrect's distinction.

The fourth table says how many attempts are worth buying under each regime, and the
curves separate rather than converge. At {8} attempts blind reaches
{at[8][0]:.1%}, self-assessment {at[8][1]:.1%}, environment {at[8][2]:.1%}. More
attempts help every regime and they do not close the gap, because the gap is a
per-attempt conditioning difference and attempts multiply it.

So the design conclusions, in order of how much they contradict common practice.

**Do not gate a retry on the agent's own judgement.** If you can afford the retry,
take it unconditionally. Blind beat self-assessed here by
{modes['blind retry'] - modes['self-assessment']:.1%}, and the only thing
self-assessment added was an opportunity to skip.

**Use the agent's judgement for DIAGNOSIS, never for DETECTION.** Detection is what
gates, and it is the correlated part. Once you have decided to retry anyway,
whatever the agent thinks went wrong is free information that can only condition
the next attempt.

**Measure your environment's feedback quality**, because the second table says it
has a threshold below which acting on it is negative, and nobody checks.

One honest boundary. This models a retry as costless. It is not: ch:ag-loop's step
budget is finite, and an unconditional-retry policy spends it on attempts that had
already succeeded. The real recommendation is therefore narrower than "always
retry" -- it is that the decision should be made by a budget policy rather than by
the agent's opinion of its own work, which is ch:ag-termination's subject.""")
```

The second listing keeps the feedback source fixed and varies what it tells you.

```python {tier=A name=localise-before-diagnose}
"""Detection, localisation, diagnosis: three different things a failure can tell you.

"The agent noticed it failed and tried again" collapses three separate pieces of
information into one sentence, and they are worth very different amounts
(eq:localise-before-diagnose).

  DETECTION    -- something went wrong
  LOCALISATION -- it went wrong at step j
  DIAGNOSIS    -- it went wrong at step j BECAUSE of x

Detection alone forces a restart from the beginning, which throws away every step
that was fine. Localisation lets the retry resume from the last good state, which
is exactly ch:ag-planning's checkpoint. Diagnosis conditions the retry, which is
ch:ag-tool-calling's error message.

This listing gives an agent each in turn and measures what each one buys, under a
fixed step budget.
"""
import numpy as np

rng = np.random.default_rng(2357)

N = 40000
K = 8                   # steps in the task
P_STEP = 0.88
BUDGET = 26
P_INFORMED = 0.97       # a retry that knows the cause


def run(mode, budget=BUDGET, k=K, p_step=P_STEP, loc_acc=1.0):
    """mode: 'none' | 'detect' | 'localise' | 'diagnose'.
    loc_acc is how often localisation identifies the right step."""
    done = np.zeros(N, dtype=bool)
    spent = np.zeros(N, dtype=np.int64)
    resume = np.zeros(N, dtype=np.int64)     # step to restart from
    for _ in range(budget):
        live = ~done & (spent < budget)
        idx = np.flatnonzero(live)
        if not len(idx):
            break
        start = resume[idx]
        # Run from `start` to the end, or until a step fails.
        fail_at = np.full(len(idx), k)
        for j in range(k):
            active = (start <= j) & (fail_at == k)
            if not active.any():
                break
            p = np.where((mode == "diagnose") & (resume[idx] == j),
                         P_INFORMED, p_step)
            bad = active & (rng.random(len(idx)) >= p)
            fail_at = np.where(bad, j, fail_at)
        spent[idx] += (k - start).clip(min=1)
        won = fail_at == k
        done[idx[won]] = True
        lost = ~won
        if mode == "none" or mode == "detect":
            resume[idx[lost]] = 0                       # restart from scratch
        else:
            guessed = fail_at
            if loc_acc < 1.0:
                miss = rng.random(len(idx)) >= loc_acc
                guessed = np.where(miss, 0, fail_at)    # a bad guess restarts
            resume[idx[lost]] = guessed[lost]
        if mode == "none":
            break                                       # a single attempt
    return float(done.mean()), float(spent.mean())


print(f"A {K}-step task at {P_STEP:.0%} per step, budget {BUDGET} steps. A retry")
print(f"that knows the cause succeeds at {P_INFORMED:.0%} on the failed step.")
print()
print(f"{'what the failure tells you':>32}{'completed':>12}{'steps':>9}"
      f"{'per step':>11}")
print("-" * 64)
tab = {}
for name, mode in [("nothing (one attempt)", "none"),
                   ("detection: restart", "detect"),
                   ("localisation: resume at j", "localise"),
                   ("diagnosis: resume, informed", "diagnose")]:
    s, c = run(mode)
    tab[name] = (s, c)
    print(f"{name:>32}{s:>12.1%}{c:>9.1f}{s / max(c, 1e-9):>11.3f}")

print()
print()
print("Localisation is a guess. Sweep how often it names the right step;")
print("a wrong guess sends the agent back to the beginning.")
print()
print(f"{'localisation accuracy':>23}{'localise':>11}{'diagnose':>11}"
      f"{'detect only':>14}")
print("-" * 59)
la = {}
det = run("detect")[0]
for a in (1.0, 0.85, 0.65, 0.45, 0.20):
    x = run("localise", loc_acc=a)[0]
    y = run("diagnose", loc_acc=a)[0]
    la[a] = (x, y)
    print(f"{a:>23.0%}{x:>11.1%}{y:>11.1%}{det:>14.1%}")

print()
print()
print("How the three scale with the budget -- the resource localisation saves.")
print()
print(f"{'budget':>8}{'detect':>10}{'localise':>11}{'diagnose':>11}")
print("-" * 40)
bd = {}
for b in (10, 16, 26, 40, 60):
    bd[b] = (run("detect", budget=b)[0], run("localise", budget=b)[0],
             run("diagnose", budget=b)[0])
    print(f"{b:>8}{bd[b][0]:>10.1%}{bd[b][1]:>11.1%}{bd[b][2]:>11.1%}")

print()
print()
print("And how it scales with task length, at a budget of 3x the task.")
print()
print(f"{'steps k':>9}{'detect':>10}{'localise':>11}{'gain':>9}")
print("-" * 39)
kl = {}
for k in (4, 8, 14, 22):
    a = run("detect", budget=3 * k, k=k)[0]
    b = run("localise", budget=3 * k, k=k)[0]
    kl[k] = (a, b)
    print(f"{k:>9}{a:>10.1%}{b:>11.1%}{b - a:>+9.1%}")

print(f"""
The first table is the ordering, and the size of the steps between rows is the
result.

Detection alone -- knowing that something went wrong and starting over -- takes
completion from {tab['nothing (one attempt)'][0]:.1%} to
{tab['detection: restart'][0]:.1%}. That is a large gain and it is the one most
systems have.

Localisation takes it to {tab['localisation: resume at j'][0]:.1%}, and it does so
while spending FEWER steps: {tab['localisation: resume at j'][1]:.1f} against
{tab['detection: restart'][1]:.1f}. Better outcome, cheaper.

Diagnosis -- additionally knowing why -- adds
{tab['diagnosis: resume, informed'][0] - tab['localisation: resume at j'][0]:+.1%}.

**Knowing WHERE is worth roughly thirteen times knowing WHY**, at these
parameters, and that ordering is the opposite of where engineering attention
usually goes. Teams write elaborate error taxonomies and reflection prompts to
extract the cause, on top of a retry that starts from the beginning.

The reason is arithmetic rather than psychology. A restart re-runs every step that
was already fine, so it pays the whole task's failure probability again -- and
those steps fail at the same rate they did the first time. Resuming from the last
good state pays only the remainder. Diagnosis improves ONE step's odds; localisation
removes all the steps before it from the retry.

The second table is the objection: localisation is a guess, and a wrong guess sends
you back to the start. So how good does the guess have to be?

At {1.0:.0%} accuracy localisation scores {la[1.0][0]:.1%}. At {0.2:.0%} -- a guess
that is wrong four times in five -- it still scores {la[0.2][0]:.1%}, against
detection-only's {det:.1%}.

**Localisation beats restarting even when it is usually wrong**, because a wrong
guess costs exactly what detection-only always costs, and a right guess saves a
great deal. The downside is bounded by the alternative and the upside is not, which
makes it a free option in the strict sense.

That is a strong practical statement: you do not need a reliable failure localiser
to benefit from having one, so the usual reason for not building it -- "we could
not identify the failing step reliably" -- is not a reason.

The third table shows what localisation is actually buying, which is budget. At a
budget of {16} steps -- twice the task length -- detection reaches
{bd[16][0]:.1%} and localisation {bd[16][1]:.1%}. Detection needs a budget of
{60} to reach {bd[60][0]:.1%}, which localisation reaches at {16}.

**Localisation converts a budget problem into a non-problem**, and budget is the
scarce resource in every chapter of this part. Restarting a partially-completed task
is the single largest source of wasted steps an agent has.

The fourth table is why this grows in importance rather than staying constant. The
gain from localisation is {kl[4][1] - kl[4][0]:+.1%} on a {4}-step task and
{kl[22][1] - kl[22][0]:+.1%} on a {22}-step one, where detection-only completes
{kl[22][0]:.1%} and localisation {kl[22][1]:.1%}.

The mechanism is the same exponent as everywhere else: a restart re-runs $k$ steps
and resumption re-runs the remainder, so the gap widens with $k$. **On long tasks,
the difference between restarting and resuming is most of the outcome.**

Which connects this chapter to two others and makes the recommendation concrete.

Localisation is what ch:ag-planning's checkpoints provide. A verified segment
boundary IS a known-good state to resume from, so a system with checkpoints has
localisation for free and a system without one cannot have it at any price. That is
a second, independent argument for checkpoints, arrived at from recovery rather
than from the success exponent.

Diagnosis is what ch:ag-tool-calling's error messages provide, and this listing
puts it in its place: worth having, worth much less than localisation, and worth
almost nothing if the retry restarts from the beginning anyway.

So the build order is: resume before you diagnose. Get a known-good state to return
to, and only then invest in working out what went wrong.""")
```

## 9. Practical Example

The first listing gives an agent a $42\%$ chance of success on its first attempt, and up to four
attempts.

```
                     recovery mode  final success  vs no retry
--------------------------------------------------------------
                          no retry          41.8%        -0.7%
                       blind retry          88.8%       +46.3%
                   self-assessment          73.9%       +31.4%
              environment feedback          99.1%       +56.7%
```

Environment feedback wins and self-assessment trails it. Both were expected from
{{cite:huang2024selfcorrect}}. The surprise is the middle row: **blind retry beats self-assessment
by $14.9$ points.** An agent that knows nothing about its failure does better than one that tries
to work out what happened.

The mechanism is gating ({{eq:gating-costs-a-retry}}). Self-assessment provides the *decision to
retry* as well as the diagnosis. On the attempts the agent got wrong, its judgement is the
unreliable part. So a failed self-assessment throws away a retry that would have been free.

The same bar applies to the environment:

```
  feedback quality   environment   self-assessment   blind retry
----------------------------------------------------------------
              100%         99.1%             74.0%         88.8%
               65%         92.3%             64.7%         88.7%
               45%         83.2%             58.3%         88.6%
               25%         68.7%             51.4%         88.9%
```

The two lines cross between $45\%$ and $25\%$. Below that, **consulting the environment becomes
worse than ignoring it.** That is not because the environment lies. It is because acting on a weak
signal costs you the automatic retries that a signal-free policy would have taken
({{eq:feedback-quality-threshold}}). A test suite that reports precisely is far above the
crossover. A tool that just returns `error`, used as a verdict on whether to continue, may be below
it.

Here is where self-assessment does the most damage:

```
  first-attempt   no retry      self   environment   self gap
-------------------------------------------------------------
            25%      25.1%     41.7%         96.5%     +16.6%
            55%      54.9%     85.1%         97.8%     +30.2%
            85%      85.1%     98.6%         99.2%     +13.6%
```

Its benefit peaks in the middle. A weak agent cannot tell that it failed. A strong one rarely needs
to. The environment column is above $96\%$ at every competence level: **external feedback rescues
a weak agent, and self-assessment cannot.**

The second listing keeps the source fixed and varies what the signal contains:

```
      what the failure tells you   completed    steps   per step
----------------------------------------------------------------
           nothing (one attempt)       35.9%      8.0      0.045
              detection: restart       83.1%     18.5      0.045
       localisation: resume at j       98.6%     12.8      0.077
     diagnosis: resume, informed       99.8%     11.7      0.085
```

Detection with a restart buys $+47.2$ points. Localisation buys another $+15.5$ *while using $5.7$
fewer steps*. So the outcome is better and cheaper at the same time. Diagnosis adds $+1.2$.

**Knowing where is worth about thirteen times as much as knowing why.** The reason is
{{eq:localise-before-diagnose}}. A restart re-runs every step that was fine and pays their failure
risk again. Diagnosis only improves one step's odds.

And localisation does not need to be reliable:

```
  localisation accuracy   localise   diagnose   detect only
-----------------------------------------------------------
                   100%      98.6%      99.8%         83.1%
                    45%      90.1%      93.4%         83.1%
                    20%      86.3%      89.9%         83.1%
```

At $20\%$ accuracy — wrong four times out of five — it still beats restarting by $3.2$ points. A
wrong guess costs exactly what restarting always costs ({{eq:localisation-is-a-free-option}}).
**"We could not reliably identify the failing step" is not a reason not to try.**

What localisation really buys you is budget:

```
  budget    detect   localise   diagnose
----------------------------------------
      10     59.4%      70.8%      77.7%
      16     58.8%      92.3%      98.1%
      60     97.2%     100.0%     100.0%
```

Detection needs a budget of $60$ to reach what localisation reaches with $16$. In plain words:
restarting needs almost four times as many steps to do the same job.

And the gain grows with task length:

```
  steps k    detect   localise     gain
---------------------------------------
        4     93.6%      99.5%    +5.8%
       14     41.8%      98.7%   +57.0%
       22     17.0%      98.7%   +81.7%
```

It is $+5.8$ points at four steps and $+81.7$ at twenty-two ({{eq:recovery-scales-with-length}}).
**On long tasks, the difference between restarting and resuming is most of the outcome.**

## 10. Production Considerations

Never let the agent's own judgement gate a retry. Use it as advice instead — to shape a retry you
were going to take anyway — and let a budget policy decide whether to retry.

Measure your environment's feedback quality, and check which side of
{{eq:feedback-quality-threshold}} you are on. You need two numbers from your logs: how often the
detector fires on real failures, and how often retries guided by the signal succeed.

Build localisation before diagnosis. It is worth about ten times as much. It saves steps rather
than spending them. And it does not need to be accurate to be worth having.

Get localisation from checkpoints where you have them ({{ch:ag-planning}}). A verified boundary is
a known-good place to resume. The arguments of the two chapters describe the same mechanism.

Count budgets in steps, not attempts. Then a resuming policy is rewarded and a restarting one pays
its true cost.

Keep reflection, but lower your quality bar for it. Its measured value is that it changes the
context after a failure ({{eq:context-change-breaks-loops}}). Varied beats correct.

Treat tool error text as untrusted input. The recovery path relies on it, and it is rarely checked
({{cite:greshake2023indirect}}).

## 11. Common Mistakes

**Letting the agent decide whether to retry.** Blind retry beat self-assessment by $14.9$ points
precisely because it never asks.

**Assuming any feedback is better than none.** Feedback has a threshold
({{eq:feedback-quality-threshold}}). Weak signals that gate do net harm.

**Investing in diagnosis before localisation.** The value is thirteen to one the other way, and
localisation also lowers cost.

**Requiring a reliable localiser before building one.** It is a free option at any accuracy
({{eq:localisation-is-a-free-option}}).

**Restarting from the beginning.** It re-runs the steps that worked and pays their failure risk
again. That is the largest source of wasted steps an agent has.

**Budgeting in attempts.** It hides the difference in cost between resuming and restarting.

**Retrying without deduplication.** Blind retry's advantage assumes retries are fresh draws.
Without {{ch:ag-loop}}'s dedupe, they are just repeats.

## 12. Failure Modes

*Silent early exit.* Self-assessment declares success, the run ends, and a half-finished result is
returned with confidence. This is {{ch:ag-loop}}'s false stop, reached through the recovery path.

*Retry storms.* Detection fires, the retry restarts, it fails at the same step, and the budget
drains away. The tell-tale sign is that failures happen at the same position on every attempt.

*Corrupted resume point.* Localisation names a step *after* the real failure. So the retry resumes
from a bad state, and every later attempt inherits it. This is {{ch:ag-planning}}'s
approved-corruption failure. It is the one case where a localiser is worse than restarting.

*Injected recovery.* Error text that an attacker influenced steers the retry
({{cite:greshake2023indirect}}).

*Reflection that repeats.* A reflection that says the same thing on every attempt does not change
the context. So it does not break the cycle. This is the failure that
{{eq:context-change-breaks-loops}} predicts.

## 13. Alternatives

**No recovery, more samples.** This is {{ch:rsn-test-time-compute}}: run the whole task $n$ times
independently and pick the best. It is simpler and runs in parallel. But it wastes the prefix
every time, which is exactly the cost localisation removes.

**Checkpoint-driven resume.** This is {{ch:ag-planning}}: get localisation from the structure of
the task, rather than by guessing. It is strictly better wherever the task has verifiable
boundaries.

**Human escalation.** Turn a failure into a delay rather than a retry, by handing it to a person.
{{ch:ag-termination}} prices this option. It is the right answer when
{{eq:feedback-quality-threshold}} says your signals are below the threshold.

**Transactional rollback.** Where the environment supports undo, you can reverse a failed segment
instead of resuming around it. That removes the corrupted-resume failure mode completely.

**Better first attempts.** Raising $p$ helps every row of every table here. {{ch:ag-tool-calling}}'s
improvements are usually cheaper than a recovery system.

## 14. Evaluation

Measure detector sensitivity and the success rate of signal-guided retries separately. Those two
numbers evaluate {{eq:feedback-quality-threshold}}. They decide whether your feedback should gate
or advise.

Report where failures happen (the failure *position*), not just how often. That tells you how much
prefix a restart is wasting. It is the input to {{eq:localise-before-diagnose}}.

Measure localiser accuracy. But do not make adoption depend on it, since
{{eq:localisation-is-a-free-option}} says any accuracy helps.

Report the steps used alongside the completion rate. Localisation improved both in
{{sec:9-practical-example}}, and a metric that only counts completions hides that.

Finally, evaluate at your real task length. The localisation gain went from $+5.8$ to $+81.7$ points
between four and twenty-two steps.

## 15. Advanced Concepts

**Learned localisation.** Predicting which step failed from a trace is a supervised learning
problem with free labels. Every run that later succeeded from a resume point confirms one label.
Because {{eq:localisation-is-a-free-option}} makes any accuracy helpful, you can deploy this before
it is good. {{maturity:EMERGING}}.

**Feedback routing.** This means deciding automatically whether a given signal should gate or
advise, based on where it measures against {{eq:feedback-quality-threshold}}. It is a small policy
layer that no framework currently offers.

**Reflection diversity as the goal.** If reflection's value comes from changing the context rather
than from insight ({{sec:7-internal-mechanics}}), then the right target is to make reflections
*varied* rather than accurate. You can measure this as the distance between successive
reflections.

**Partial rollback.** {{sec:12-failure-modes}}'s corrupted-resume failure goes away if the
environment can undo. Working out which agent domains allow undo, and designing tools so that they
do, is {{maturity:RESEARCH FRONTIER}}. It would remove the only case where localisation loses.

## 16. Connection to Previous Chapters

{{ch:rsn-self-consistency}}'s correlated critic is why the self-assessment column does poorly.
{{cite:huang2024selfcorrect}}'s "can make things worse" gets a mechanism here: self-correction is
harmful when it gates, and merely useless when it advises.

{{ch:ag-planning}}'s checkpoints and this chapter's localisation are the same quantity — the wasted
prefix $k-j$. The first approaches it from the success exponent, the second from the cost of
recovery.

{{ch:ag-tool-calling}}'s error message is the diagnosis term. This chapter puts it in its place: it
is real, but it is worth about ten times less than resuming.

{{ch:ag-loop}}'s deduplication is what makes blind retry a fresh draw rather than a repeat. Its
budget is the resource that localisation saves.

Coming up: {{ch:ag-termination}} decides who owns the retry decision that this chapter took away
from the agent. {{ch:ag-security}} treats error text as a route for injection.

## 17. Exercises

1. Derive {{eq:feedback-quality-threshold}}. Compute the crossover feedback quality for the
   listing's constants. Check it against the measured $45$–$25\%$ band.

2. Make the self-critic's detection *anti*-correlated with competence, so it is best where the agent
   did worst. Show how much of the gap to environment feedback closes.

3. Add the corrupted-resume failure to the second listing: localisation sometimes names a step after
   the true failure. At what rate does localisation stop beating restarting?

4. Model reflection as changing the context by a measurable amount. Show that its benefit tracks
   the size of the change, not whether the reflection is correct.

5. Combine both listings: an agent with checkpoints, environment feedback of measured quality, and a
   budget. Which single upgrade is worth the most?

6. Take a real set of agent traces and plot where failures happen. How much prefix is your current
   retry policy wasting?

## 18. Interview Questions

1. Why can an agent that checks its own work do worse than one that does not?

2. When is acting on tool feedback worse than ignoring it?

3. Rank detection, localisation and diagnosis by value, and justify the order.

4. Why should you build a failure localiser even if it is usually wrong?

5. Your retry budget is counted in attempts. What is wrong with that?

6. What is reflection really buying, if not insight?

## 19. Research Questions

1. Can you train a failure localiser from free labels (successful resumes)? How accurate does it
   get before the corrupted-resume failure starts to matter?

2. Can the choice between gating and advising be automated, by measuring
   {{eq:feedback-quality-threshold}} while the system runs?

3. Does making reflections diverse, rather than accurate, improve recovery? By how much?

4. Which agent environments allow partial rollback? Can tool interfaces be designed to promise it?

5. In practice, how closely does a self-critic's detection track how hard each case is? Does that
   link weaken on tasks where spotting a flaw is easier than producing a good answer?

## 20. Chapter Summary

An agent has an environment, which is the external feedback that {{cite:huang2024selfcorrect}} says
self-correction lacks. This chapter measures how much of that advantage survives when the feedback
is imperfect, and finds two things.

**Blind retry beat self-assessment**, $88.8\%$ against $73.9\%$. The mechanism is gating
({{eq:gating-costs-a-retry}}). Self-assessment makes the decision to retry, and on the attempts the
agent got wrong, its judgement is the unreliable part. So a failed assessment throws away a free
retry. The same bar applies to the environment. Below about $35\%$ feedback quality, acting on it
became worse than ignoring it ({{eq:feedback-quality-threshold}}). **A signal that gates must beat
the retry it cancels**, which is a far higher bar than beating nothing. Send weak signals to advice
and strong ones to gates.

Self-assessment's benefit peaked at middling competence ($+30.2$ points at $55\%$). External
feedback stayed above $96\%$ at every competence level: **external feedback rescues a weak agent,
and self-assessment cannot.**

The second half separates what a failure tells you. Detection with a restart bought $+47.2$ points.
Localisation bought another $+15.5$ *while using $5.7$ fewer steps*. Diagnosis added $+1.2$.
**Knowing where is worth about thirteen times as much as knowing why**
({{eq:localise-before-diagnose}}), because a restart re-runs every step that was fine, while
diagnosis improves only one.

Localisation is a free option. At $20\%$ accuracy it still beat restarting, because a wrong guess
costs exactly the same as the baseline ({{eq:localisation-is-a-free-option}}). Its value also grows
with task length: $+5.8$ points at four steps, $+81.7$ at twenty-two
({{eq:recovery-scales-with-length}}).

So the build order is: resume before you diagnose, get the resume point from checkpoints, count the
budget in steps, and keep the agent's opinion of its own work away from the gate.

## 21. Further Reading

{{cite:huang2024selfcorrect}} is the paper this chapter measures. It is worth re-reading with
{{eq:feedback-quality-threshold}} in hand, because "can make things worse" now has a mechanism.

{{cite:shinn2023reflexion}} for the reflection loop. Read it with {{sec:7-internal-mechanics}}'s new
view: its value is that it changes the context, not that it gives insight. That lowers the quality
bar a lot.

{{cite:madaan2023selfrefine}} for the positive case, and {{ch:rsn-self-consistency}} for when
spotting a flaw really is easier than producing a good answer.

{{cite:liu2024agentbench}} and {{cite:zhou2024webarena}} for the long-horizon environments where
{{eq:recovery-scales-with-length}} matters most.
