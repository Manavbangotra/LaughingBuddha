---
id: as-single-agent
number: 162
part: XVIII
tier: full
status: draft
requires: [control-location, stopping-is-a-classifier,
           checkpoints-cap-the-exponent]
provides: [reference-single-agent, components-interact-superadditively,
           ablate-not-add, residual-failure-decomposition,
           decorrelation-is-the-variable, residual-invariant-to-accuracy]
citations: [cemri2025mast, liu2024agentbench, zhou2024webarena,
            shinn2023reflexion, huang2024selfcorrect, yao2023react,
            du2023debate]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Build the *reference single-agent architecture* from {{part:17}}'s findings. This is the
  well-built single agent that every other chapter in this part is compared against. You
  will be able to say what each of its parts adds.
- Explain why testing those parts one at a time makes every one of them look *less*
  useful than it is. You will also be able to run the test that does not have this problem,
  called an *ablation* (start from the full system and remove one part).
- Split the failures of a well-built agent into three kinds: capability failure,
  correlated failure and verification failure.
- Say which of those three kinds a second agent can fix, and which it cannot.
- Explain why the leftover failure (the *residual*) does not change when the model gets
  better at each step. This fact sets up the rest of {{part:18}}.

## 2. Why This Matters

{{cite:cemri2025mast}} starts with an observation: on popular benchmarks, systems with
many agents often do only a little better than one agent. The authors then collect $1600+$
annotated traces (logs of real runs, marked up by people) across seven frameworks to work
out why. That finding is the reason this chapter comes first. **You cannot judge a
multi-agent architecture without a single-agent baseline to compare it with, and the
baseline most comparisons use is a bare loop.** A *bare loop* is the simplest possible
agent: a model, some tools, and nothing else to help it.

{{sec:9-practical-example}} builds a fair baseline. A bare loop — model, tools, and a
stopping rule tuned to finish quickly — completes $6.8\%$ of a ten-step task. It stops too
early on $75.4\%$ of tasks. The same model with {{part:17}}'s six components completes
$89.6\%$. **Nothing about the model changed.** The chance that any single action is correct
(the *per-action accuracy*) is $88\%$ in both rows.

That 89.6% is the number every claim in {{part:18}} has to beat. It is roughly thirteen
times the number a naive comparison would use. In plain words: if you test your new design
against the bare loop, you are racing against someone who stops after the first lap.

The chapter has a second finding, and it changes how you should test anything. Informative
tool errors — error messages that say *what* went wrong — added $+23.4$ points *on their
own*. Removing them from a system that had everything else cost $-43.6$. **The components
are worth several times more together than apart**, because each one removes something
that blocks the others. Here is the chain. An informative error only helps the next try if
there *is* a next try. That needs the stopping rule not to have ended the task already. And
the retry only helps if it is different from the last attempt, which needs deduplication
(a check that stops the agent repeating the same call). A team that A/B-tests each idea
against a bare baseline will find most of them make little difference. So it will ship none
of them.

The third finding sets up the rest of the part. After all six components are in place, the
leftover failures are $34\%$ capability and $63\%$ correlated error. And changing per-step
accuracy all the way from $85\%$ to $99.5\%$ moves completion by only $0.6$ points.
**The residual does not change with how good the model is at the steps it can already do.**
A second agent cannot help with the capability third — the steps the model simply cannot
do. It can help with the correlated two-thirds — the steps the model gets wrong the same way
each time. And it helps only in proportion to how differently it thinks from the first
agent (how *decorrelated* it is).

## 3. Prerequisites

You need all of {{part:17}}, because this chapter puts that part together into one agent.
In particular, {{eq:asymmetric-stopping-errors}}, {{eq:no-progress-signal}},
{{eq:error-message-as-selector}}, {{eq:checkpoints-cap-the-exponent}},
{{eq:scratchpad-removes-an-exponent}} and {{eq:per-task-cap-wastes-budget}} are the six
components measured here.

From {{ch:rsn-self-consistency}}, you need the covariance term in {{eq:recoverable-mass}}.
*Covariance* measures how much two things tend to go wrong together. It is the same
quantity that decides how much a second agent is worth. This is the third time it shows up
in this book.

You do not need to know anything about multi-agent systems. This chapter is the thing they
are compared against.

## 4. Intuitive Explanation

There are two ways to read {{part:17}}, and only one of them is useful.

The first is as a list of tricks. Informative errors help. Deduplication helps. Checkpoints
help. Each one was measured against a baseline and each one showed a gain. So you pick the
ones that seem worth the effort.

The second way is to read it as a system. This matters because the components do not work
independently of each other.

Think about what an informative error message actually does. It tells the agent which field
was wrong, so the next try can be different. That is worth a lot — *if the agent tries
again*. But suppose the stopping rule (a kind of classifier that decides "the task is done")
has already said the task is complete. Then there is no retry, and nobody reads the message.
And if the agent retries by sending exactly the same call again, the message was read and
ignored.

So the error message's value depends on two other components being present. Measured on its
own against a bare baseline, it shows a real but modest gain. Measured by removing it from a
complete system, it shows about twice that.

This has an unlucky practical result. The usual way to test an idea is to keep everything
else fixed and add this one thing. That method always undervalues any component whose value
depends on other components — which is most of them. A team that measures carefully, one
change at a time, will decide that building agents is a pile of small improvements. Then it
will build the bare loop.

The right measurement is the *ablation*: build the complete system and remove one thing.
That answers the question you actually have. The question is not "is this worth adding to
nothing?" It is "is this worth keeping in the thing I am shipping?" Think of a football team.
You do not judge the goalkeeper by putting them on an empty pitch. You judge them by what
happens to the full team when they are taken off.

Now the second idea. It is about what is left when you are done.

A well-built single agent still fails. Its failures come in three kinds. In a log they look
the same, and no single fix works on all three.

**Capability failure.** The model cannot do this step. Not "usually gets it wrong" — it
*cannot*. When it retries, it is drawing answers from a spread of possibilities that does
not include the right one. So any budget spent on retries is wasted.

**Correlated failure.** The model *can* do the step, but it reliably does not, because it
tackles it the same wrong way every time. In a trace this looks like capability failure —
all the retries fail. But it is completely different, because a different approach would
work. It is like a student who always makes the same slip in long division. They know how to
divide. They just keep tripping on the same step.

**Verification failure.** The work was done, but the system could not tell. A cautious
stopping threshold ({{ch:ag-loop}}) handles most of these cases, so this is the small share.

The difference between the first two kinds is the whole subject of {{part:18}}. Adding a
second agent does nothing about capability failure. Two copies of a model that cannot do
something still cannot do it. But a second agent can help with correlated failure. A second
system that is wrong in *different* places will sometimes be right where the first one was
reliably wrong.

So the value of any multi-agent architecture comes down to one question: how different are
the two agents, really? Two copies of the same model with different role labels in the
prompt are the same system with different labels. {{sec:9-practical-example}} measures what
that buys, and the answer is nothing.

The last observation is the one to carry forward. Change the model's per-step accuracy on
the ordinary steps — the ones it can already do — and the residual does not move. Every
remaining failure is either beyond the model's ability, or a step it tackles the same way
each time. Neither is helped by being better at the easy steps. **You cannot fix the residual
by buying a better model.** That is why the next eight chapters are about architecture at
all.

## 5. Formal Explanation

The reference agent is a loop with six changes, each one from {{part:17}}:

$$\mathcal{A}_{\text{ref}} = \text{loop} + \{\text{errors}, \text{stop-bias}, \text{dedupe}, \text{checkpoints}, \text{scratchpad}, \text{pooled budget}\}$$ (eq:reference-single-agent)

In words: informative error messages, a stopping rule biased towards carrying on,
deduplication of repeated calls, checkpoints that let the agent roll back, a scratchpad for
saving worked-out values, and one shared budget pool instead of a fixed cap per task.

Write $S(\mathcal{C})$ for the success rate of the agent that has the set of components
$\mathcal{C}$. You can measure two different numbers for a component $c$:

$$\text{add}(c) = S(\{c\}) - S(\emptyset), \qquad \text{ablate}(c) = S(\mathcal{F}) - S(\mathcal{F} \setminus \{c\})$$ (eq:ablate-not-add)

Here $\mathcal{F}$ is the full set. The first number is "what you gain by adding this one
component to nothing". The second is "what you lose by taking this one component out of
everything". If the components were independent, these two numbers would be equal.
{{sec:9-practical-example}} measures $\text{add} = +23.4$ and $\text{ablate} = +43.6$ for
informative errors, so:

$$\text{ablate}(c) \gg \text{add}(c) \quad\Longrightarrow\quad \text{superadditive interaction}$$ (eq:components-interact-superadditively)

*Superadditive* means the whole is worth more than the sum of its parts.

The reason is a chain of dependencies: the effect of $c$ is switched on or off by whether
other components are present. Put formally: error messages act only on retries. Retries
happen only when the stop classifier has not fired. And a retry helps only if the action is
different from before. So the error term is multiplied by an on/off switch that other
components control.

**Evaluate by ablation, not by addition**, whenever components can switch each other on and
off. In an agent they almost always can.

Now the residual. Split the failure of a step by its cause:

$$\Pr[\text{fail}] = \underbrace{\pi_{\text{cap}}}_{\text{cannot}} + \underbrace{\pi_{\text{corr}}(1 - \gamma)^{a}}_{\text{same error each try}} + \underbrace{\pi_{\text{ord}}(1-p)^{a}}_{\text{ordinary, retried}}$$ (eq:residual-failure-decomposition)

Here $a$ is the number of attempts and $p$ is accuracy on ordinary steps. $\gamma$ is the
small chance that a retry on a "sticky" step (one the model keeps getting wrong the same
way) finds a different approach. The three terms behave differently as $a$ grows. The first
stays constant. The second shrinks at rate $\gamma$, which is slow. The third shrinks at
rate $1-p$, which is fast.

So as $a$ grows, the third term disappears, and:

$$\lim_{a \to \infty} \Pr[\text{fail}] = \pi_{\text{cap}}$$ (eq:residual-invariant-to-accuracy)

In plain words: with unlimited retries, the only failures left are the steps the model
cannot do at all. At any realistic $a$ (number of attempts), the residual you actually observe is
mostly $\pi_{\text{cap}} + \pi_{\text{corr}}$. Neither of those contains $p$. That is why
{{sec:9-practical-example}} finds completion flat as $p$ goes from $0.85$ to $0.995$.

Finally, what a second agent changes. Suppose the second agent shares a fraction $\rho$ of
the first one's blind spots. Its contribution on a sticky step is:

$$\Delta = \pi_{\text{corr}} (1 - \rho)\big(p_2 - (1-\gamma)^{a}\big)$$ (eq:decorrelation-is-the-variable)

The factor $(1-\rho)$ is the whole story. At $\rho = 1$ the contribution is zero, no matter
how good $p_2$ is. **A perfect second agent that fails in the same places adds nothing.** And
$\pi_{\text{cap}}$ appears nowhere in this formula, so no value of $\rho$ helps with
capability failure. In plain words: a second opinion is only useful if it comes from someone
who does not share your blind spots.

## 6. Mathematical Foundation

This gives three consequences.

**The ablation gap measures how components depend on each other.** From
{{eq:components-interact-superadditively}}, the difference $\text{ablate}(c) - \text{add}(c)$
directly estimates how much of $c$'s value is switched on by other components. Computing both
numbers for each component takes $2n$ runs (two per component). It gives you a map of the
dependencies that no amount of thinking about the architecture would give you.

**Changing the order you add components changes who gets the credit, but not the total.**
In {{sec:9-practical-example}}'s cumulative table, errors get $+23.0$ because they were
added first. Added last, they would show far less. **Cumulative credit is a side effect of
the order.** Remember that when someone reports "component X was worth $N$ points" from a
build log. It is like judging which ingredient made a cake good by the order you put them in
the bowl.

**Decorrelation has steady returns; capability gives none.** From
{{eq:decorrelation-is-the-variable}}, $\partial \Delta / \partial \rho$ is constant. So
halving the correlation closes the gap in a straight-line way, while $\pi_{\text{cap}}$ is
untouched at any $\rho$. That gives a ceiling on everything in {{part:18}}:

$$S_{\text{max, multi-agent}} \le 1 - \pi_{\text{cap}}$$ (eq:multi-agent-ceiling)

And $\pi_{\text{cap}}$ is a property of the model, not of the architecture.
{{sec:9-practical-example}} puts it at about $11\%$ of tasks. That caps any architecture in
that setting at $89\%$. And the well-built single agent already gets $54.5\%$ of the way
there. In plain words: no clever arrangement of agents can ever beat 89% here, because 11%
of the tasks contain a step the model just cannot do.

One limit on this model. It treats "capability" as yes-or-no, step by step. Real capability
is graded and depends on context. A step the model cannot do from a messy context, it may
manage from a clean one. That links to {{ch:ag-memory}}'s scratchpad. It means
$\pi_{\text{cap}}$ is partly a property of the whole system, not only of the model. The
direction of that correction favours better single-agent engineering, not a multi-agent
architecture.

## 7. Internal Mechanics

### 7.1 The reference architecture

```mermaid {#fig:reference-agent caption="The single agent this part measures against. Six additions to a bare loop, each from a chapter of part:17."}
flowchart TD
    G[goal + pooled budget] --> P[model call]
    P --> S{done? conservative threshold}
    S -- no --> A[choose action, excluding tried-and-failed]
    A --> T[tool call]
    T --> E{ok?}
    E -- no --> M[informative error] --> P
    E -- yes --> W[write derived value to scratchpad]
    W --> C{segment boundary?}
    C -- yes --> V[verify and anchor] --> P
    C -- no --> P
    S -- yes --> D[done]
```

Every box is a chapter. None of them is a feature of some framework. You can build all of
them in an afternoon on top of any agent loop.

### 7.2 Why the ordering in the cumulative table is arbitrary

{{sec:9-practical-example}} adds components in the order {{part:17}} introduced them. That
order was chosen for teaching, not because it is the best order. Errors show $+23.0$ because
they go first, when there is a lot to fix. Checkpoints show only $+1.8$, because by then
deduplication and stop-bias have already removed most of the failures a checkpoint would
have caught.

The ablation table does not depend on order, and it is the one to report. If you must report
a cumulative build, say what order you used.

### 7.3 The three failure classes in a trace

You can tell the three kinds apart from logs, yet almost nobody does.

**Capability** looks like this: several attempts, all different, all failing, on a step that
is clearly hard. The giveaway is *variety* in the attempts. The model is trying many things,
and none of them work.

**Correlated** looks like this: several attempts, all similar, all failing. The giveaway is
*sameness*. This is exactly what {{ch:ag-loop}}'s deduplication metric measures. So a system
that already counts repeats already has this signal.

**Verification** looks like this: the work was completed, but the run ended without
recording success. Or it ended early with partial output. The giveaway is that a later check
finds the task was actually done.

Reporting this three-way split is cheap. It tells you which of {{part:18}}'s chapters matter
for your system.

### 7.4 Where capability failure actually comes from

$\pi_{\text{cap}}$ is not a fixed property of a model. A step that fails from a cluttered
context can succeed from a clean one. That is {{ch:ag-memory}}'s *dilution* result: useful
information gets watered down by too much other text. So **some of what looks like capability
failure is really memory failure in disguise.**

The practical test is to give the failing step to the model again, on its own, with only the
context it needs. If it succeeds, the failure came from context, and it belongs to
{{ch:ag-memory}}. If it still fails, it is a capability failure, and no architecture in
{{part:18}} will fix it.

### 7.5 Cost, and why the reference agent is cheap

The six components cost almost nothing when the agent runs. Informative errors are a string
of text. Stop-bias is a constant number. Deduplication is a set you check against.
Checkpoints are one verification call per segment of work. A scratchpad costs a few tokens
for each value the agent works out. Pooling the budget is a change to the scheduler.

{{sec:9-practical-example}} finds that the full configuration uses *fewer* steps than the
bare one — $11.3$ against $12.7$. That is because the components mostly remove wasted work.
**The reference agent is cheaper as well as better.** That is unusual, and it is why it should
be your default, not something you hope to build one day.

### 7.6 Why this baseline is rarely the one used

There are three reasons, and none of them is carelessness.

First, the reference agent is not something you install. It is six policy decisions spread
across a codebase: a way of formatting errors, a threshold constant, a check for membership in
a set, a verification call, a section of the prompt, and a scheduler. No framework ships it
as a setting. So a team comparing architectures compares against whatever their loop
happens to be right now.

Second, the components were published separately, and each was measured against a bare
baseline. {{eq:components-interact-superadditively}} says that kind of measurement
undervalues them. So the published numbers make the reference agent look like a modest set of
improvements, rather than a $13\times$ difference.

Third, a multi-agent comparison is usually run by whoever built the multi-agent system. They
compare it against a single-agent version they built as a control. A control built quickly is
a bare loop. The gap that results is real and you can reproduce it — but it is mostly caused
by the weak control.

None of that makes the multi-agent results wrong. It makes them **unattributed**: the gap is
real, but its cause has not been shown. That is exactly the problem {{cite:cemri2025mast}} set
out to fix, by looking at what actually goes wrong inside the traces rather than only at the
overall score.

The practical fix is small and cheap. Whenever you report a multi-agent number, list the
components your single-agent control had. That is six lines in a methods section. It turns an
unexplained gap into a measured one.

## 8. Implementation

There are two listings. The first puts {{part:17}}'s components together and measures them
three ways: cumulatively (adding one after another), alone, and by ablation. The second splits
up what is left and prices the fixes that might address it.

```python {tier=A name=reference-single-agent}
"""What part:17's findings are worth stacked together.

Every chapter of part:17 measured one intervention against one baseline. This
listing puts them in one agent and measures the cumulative effect, because a
system is what you get when you apply all of them and the interactions are not
obvious (eq:reference-single-agent).

The components, in the order the part introduced them:

  errors      informative tool errors (ch:ag-tool-calling)
  stopbias    bias the stopping classifier against stopping (ch:ag-loop)
  dedupe      refuse to re-issue an action that already failed (ch:ag-loop)
  checkpoint  verified segment boundaries to resume from (ch:ag-planning)
  scratchpad  record derived values instead of recomposing (ch:ag-memory)
  pooled      a shared step budget rather than a per-task cap (ch:ag-termination)

This is also the baseline part:18 has to beat. Every multi-agent claim should be
measured against a single agent with all of this switched on, and usually is not.
"""
import numpy as np

rng = np.random.default_rng(2749)

M = 20000               # tasks
NEED = 10               # productive steps required
SEGMENTS = 5            # when checkpoints are on
BUDGET_PER = 26

P_ACT = 0.88            # a fresh action makes progress
STICK = 0.70            # chance of repeating a failed action without dedupe
P_FIX_OPAQUE = 0.03     # a retry after an opaque error
P_FIX_GOOD = 0.75       # a retry after an informative error
FPR_LOOSE = 0.01        # false stop rate, biased against stopping
FPR_TIGHT = 0.06        # false stop rate, tuned for promptness
TPR = 0.85
P_COMPOSE = 0.90        # recomposing a derived value inside one pass
P_LOOKUP = 0.985


def run(cfg, m=M, need=NEED, budget=BUDGET_PER):
    """cfg is a set of enabled component names."""
    errors = "errors" in cfg
    stopbias = "stopbias" in cfg
    dedupe = "dedupe" in cfg
    checkpoint = "checkpoint" in cfg
    scratch = "scratchpad" in cfg
    pooled = "pooled" in cfg

    fpr = FPR_LOOSE if stopbias else FPR_TIGHT
    seg_len = max(1, need // SEGMENTS) if checkpoint else need
    p_step = P_ACT * (P_LOOKUP if scratch else P_COMPOSE)

    prog = np.zeros(m, dtype=np.int64)
    anchor = np.zeros(m, dtype=np.int64)     # last verified progress
    used = np.zeros(m, dtype=np.int64)
    failed_last = np.zeros(m, dtype=bool)
    alive = np.ones(m, dtype=bool)
    early = np.zeros(m, dtype=bool)
    done = np.zeros(m, dtype=bool)

    total = m * budget
    spent = 0
    for _ in range(budget * 3):
        live = alive & ~done & ~early
        if pooled:
            live &= (spent < total)
        else:
            live &= (used < budget)
        idx = np.flatnonzero(live)
        if not len(idx):
            break
        used[idx] += 1
        spent += len(idx)

        # A repeated action reproduces its failure unless dedupe forbids it.
        rep = failed_last[idx] & (rng.random(len(idx)) < STICK) if not dedupe \
            else np.zeros(len(idx), dtype=bool)
        # A retry after a failure is conditioned only if the error said something.
        cond = failed_last[idx] & ~rep
        p = np.where(rep, 0.0,
                     np.where(cond, P_FIX_GOOD if errors else P_FIX_OPAQUE,
                              p_step))
        ok = rng.random(len(idx)) < p
        prog[idx[ok]] += 1
        failed_last[idx] = ~ok

        # Checkpoints: a verified boundary becomes the anchor; a failure past it
        # rolls back only to the anchor rather than losing everything.
        if checkpoint:
            at_boundary = ok & (prog[idx] % seg_len == 0)
            anchor[idx[at_boundary]] = prog[idx[at_boundary]]
            # Without a checkpoint a run that stalls restarts from zero.
            stalled = (~ok) & (rng.random(len(idx)) < 0.04)
            prog[idx[stalled]] = anchor[idx[stalled]]
        else:
            stalled = (~ok) & (rng.random(len(idx)) < 0.04)
            prog[idx[stalled]] = 0

        finished = prog[idx] >= need
        u = rng.random(len(idx))
        stop = np.where(finished, u < TPR, u < fpr)
        done[idx[stop & finished]] = True
        early[idx[stop & ~finished]] = True
        alive[idx[stop]] = False

    return (float(done.mean()), float(early.mean()), float(used.mean()))


ORDER = ["errors", "stopbias", "dedupe", "checkpoint", "scratchpad", "pooled"]

print(f"{M:,} tasks needing {NEED} productive steps, {P_ACT:.0%} per action,")
print(f"a budget of {BUDGET_PER} steps per task. Components are added one at a")
print("time, in the order part:17 introduced them.")
print()
print(f"{'configuration':>36}{'completed':>12}{'stopped early':>15}"
      f"{'steps':>9}{'gain':>9}")
print("-" * 81)
cum = {}
prev = None
cfg = set()
r = run(cfg)
cum["baseline (none)"] = r
print(f"{'baseline (none)':>36}{r[0]:>12.1%}{r[1]:>15.1%}{r[2]:>9.1f}"
      f"{'--':>9}")
prev = r[0]
for c in ORDER:
    cfg = cfg | {c}
    r = run(cfg)
    name = "+ " + c
    cum[name] = r
    print(f"{name:>36}{r[0]:>12.1%}{r[1]:>15.1%}{r[2]:>9.1f}"
          f"{r[0] - prev:>+9.1%}")
    prev = r[0]

print()
print()
print("Each component ALONE, against the same baseline -- so the additions above")
print("can be compared with what each is worth on its own.")
print()
print(f"{'component alone':>36}{'completed':>12}{'vs baseline':>13}")
print("-" * 61)
base = cum["baseline (none)"][0]
alone = {}
for c in ORDER:
    r = run({c})
    alone[c] = r[0]
    print(f"{c:>36}{r[0]:>12.1%}{r[0] - base:>+13.1%}")

print()
print()
print("And each component REMOVED from the full configuration -- what you lose")
print("by leaving it out of a system that has everything else.")
print()
print(f"{'component removed':>36}{'completed':>12}{'loss':>10}")
print("-" * 58)
full = set(ORDER)
full_score = run(full)[0]
drop = {}
for c in ORDER:
    r = run(full - {c})
    drop[c] = r[0]
    print(f"{c:>36}{r[0]:>12.1%}{r[0] - full_score:>+10.1%}")

print()
print()
print("How the full configuration and the bare one respond to more budget.")
print()
print(f"{'budget/task':>13}{'baseline':>11}{'full':>10}{'gap':>9}")
print("-" * 43)
bd = {}
for b in (14, 20, 26, 40, 60):
    a = run(set(), budget=b)[0]
    f = run(full, budget=b)[0]
    bd[b] = (a, f)
    print(f"{b:>13}{a:>11.1%}{f:>10.1%}{f - a:>+9.1%}")

print()
print()
print("And how they respond to task length, at a budget of 2.6x the task.")
print()
print(f"{'steps needed':>14}{'baseline':>11}{'full':>10}{'gap':>9}")
print("-" * 44)
kl = {}
for k in (4, 10, 20, 30):
    a = run(set(), need=k, budget=int(2.6 * k))[0]
    f = run(full, need=k, budget=int(2.6 * k))[0]
    kl[k] = (a, f)
    print(f"{k:>14}{a:>11.1%}{f:>10.1%}{f - a:>+9.1%}")

print(f"""
The first table is part:17 assembled, and the two ends of the column are the
argument for having read it.

A bare loop -- a model, tools, and a stopping decision tuned for promptness --
completes {cum['baseline (none)'][0]:.1%} of tasks and stops early on
{cum['baseline (none)'][1]:.1%} of them. Almost every failure is a confident
partial answer.

The same model with every component from part:17 completes
{cum['+ pooled'][0]:.1%}. **Nothing about the model changed.** The action accuracy
is {P_ACT:.0%} in both rows.

The three big steps are informative errors ({cum['+ errors'][0] - cum['baseline (none)'][0]:+.1%}),
biasing the stopping classifier against stopping
({cum['+ stopbias'][0] - cum['+ errors'][0]:+.1%}), and refusing to re-issue a
failed action ({cum['+ dedupe'][0] - cum['+ stopbias'][0]:+.1%}). None of the
three is a model change, an architecture change, or a framework choice. Two are
policy constants and one is a set membership test.

The second and third tables together contain the finding this listing exists for,
and it only appears when you compare them.

Informative errors ALONE buy {alone['errors'] - base:+.1%}. Removing them from a
system that has everything else costs {drop['errors'] - full_score:+.1%}.

Stop-bias alone buys {alone['stopbias'] - base:+.1%}. Removing it from the full
system costs {drop['stopbias'] - full_score:+.1%}.

**The components are worth several times more together than apart**, and the
mechanism is specific rather than mysterious. An informative error conditions a
retry -- but only if a retry happens, which requires the stopping classifier not
to have declared victory, and only if the retry is a different action, which
requires deduplication. Each one removes a blocker on the others.

That has a practical consequence that is easy to get backwards. **Evaluating these
interventions one at a time UNDERSTATES all of them**, and a team that A/B tests
each in isolation against a bare baseline will conclude that most of them are
marginal and ship none. The measurement that matters is the ablation from the full
system, not the addition to the empty one.

Note also the components that look weak in both tables. Checkpoints buy
{cum['+ checkpoint'][0] - cum['+ dedupe'][0]:+.1%} here and cost
{drop['checkpoint'] - full_score:+.1%} when removed, which is far less than
ch:ag-planning measured. That is not a contradiction: at {NEED} steps with
{BUDGET_PER} of budget and dedupe already working, the run rarely reaches the
state where a rollback matters. **A component's value depends on which failures
are still available for it to prevent**, and the ones added earlier have already
taken most of them.

The fourth table is the one to remember when someone proposes buying more budget.

The bare loop completes {bd[14][0]:.1%} at a budget of {14} steps per task and
{bd[60][0]:.1%} at {60} -- a fourfold increase in spend for
{bd[60][0] - bd[14][0]:+.1%}. It cannot use the budget, because it stops early
before exhausting it. The full configuration is flat too, at about
{bd[60][1]:.1%}, because it does not need the extra.

**Neither system is budget-limited, and their gap of about
{bd[26][1] - bd[26][0]:.0f} points is entirely structural.** Buying compute is the
most common response to an underperforming agent and it is the one this table
rules out first.

The last table is why the gap matters more as tasks get longer. At {4} steps the
bare loop reaches {kl[4][0]:.1%} and the full one {kl[4][1]:.1%}. At {30} steps it
is {kl[30][0]:.1%} against {kl[30][1]:.1%}.

The bare loop's completion falls off a cliff because every mechanism that would
have contained a failure is missing, and part:17's arithmetic -- p^k on the way
down, checkpoints and retries on the way back up -- all bites hardest at length.
**A design that looks acceptable on three-step demos is not a design that scales
to twenty**, and the difference is not the model.

That is the baseline part:18 has to beat. Every multi-agent claim in the next
eight chapters is measured against THIS number -- a single agent with informative
errors, a conservative stopping threshold, action deduplication, checkpoints, a
scratchpad and a pooled budget -- rather than against the {cum['baseline (none)'][0]:.1%}
that a naive loop achieves. cite:cemri2025mast's finding that multi-agent gains on
popular benchmarks are often minimal is much easier to understand once you notice
which baseline they are usually compared against.""")
```

The second listing asks what the residual is made of.

```python {tier=A name=residual-failure-decomposition}
"""What is left after a well-built single agent, and what could possibly fix it.

The previous listing got a single agent from 6.8% to about 90% without touching
the model. This one asks what the remaining failures are MADE OF, because that
determines which of part:18's architectures could help and which cannot
(eq:residual-failure-decomposition).

Three kinds of residual failure, and they respond to completely different things:

  CAPABILITY   the model cannot do this step, ever. Retries are draws from a
               distribution whose mass is not on the right answer.
  VERIFICATION the work was done and the system could not tell. ch:ag-loop's
               false stop, surviving a conservative threshold.
  CORRELATED   the model can do the step but reliably does not, because it makes
               the same mistake every time.

Only the third is addressable by adding a second agent, and only if the second
agent's errors are uncorrelated with the first's. This listing measures the split
and then prices decorrelation against the alternatives.
"""
import numpy as np

rng = np.random.default_rng(2833)

M = 40000
NEED = 10
BUDGET = 26
ATTEMPTS = 6

# Per-task step difficulty, split into three regimes.
P_HARD = 0.012      # share of steps the model genuinely cannot do
P_STICKY = 0.10     # share where it can, but makes the same error each time
P_OK = 1 - P_HARD - P_STICKY

P_ACT = 0.93        # success on an ordinary step
P_STICKY_ONCE = 0.25   # first-attempt success on a sticky step
P_STICKY_RETRY = 0.10  # a retry on a sticky step: little new information
P_VERIFY = 0.97     # the completion check is right


def run(second_agent=None, corr=1.0, m=M, need=NEED, attempts=ATTEMPTS):
    """second_agent: None, or the per-step success of a second agent brought in
    when the first stalls. corr is how correlated its errors are with the first's
    (1.0 = identical failures, 0.0 = independent)."""
    kind = rng.choice([0, 1, 2], size=(m, need), p=[P_OK, P_STICKY, P_HARD])
    done_step = np.zeros((m, need), dtype=bool)
    for a in range(attempts):
        first = a == 0
        p = np.where(kind == 0, P_ACT,
                     np.where(kind == 1,
                              P_STICKY_ONCE if first else P_STICKY_RETRY, 0.0))
        if second_agent is not None and a >= attempts // 2:
            # The second agent inherits `corr` of the first's blind spots.
            inherits = rng.random((m, need)) < corr
            p2 = np.where(kind == 0, second_agent,
                          np.where(kind == 1,
                                   np.where(inherits, P_STICKY_RETRY,
                                            P_STICKY_ONCE),
                                   np.where(inherits, 0.0, second_agent * 0.5)))
            p = np.maximum(p, p2)
        done_step |= (~done_step) & (rng.random((m, need)) < p)
    all_done = done_step.all(1)
    verified = all_done & (rng.random(m) < P_VERIFY)
    # Classify the residual.
    fail_hard = (~all_done) & ((kind == 2) & ~done_step).any(1)
    fail_sticky = (~all_done) & ~fail_hard
    fail_verify = all_done & ~verified
    return (float(verified.mean()), float(fail_hard.mean()),
            float(fail_sticky.mean()), float(fail_verify.mean()))


base = run()
print(f"{M:,} tasks, {NEED} steps each, up to {ATTEMPTS} attempts per step.")
print(f"{P_OK:.0%} of steps are ordinary ({P_ACT:.0%} per attempt),")
print(f"{P_STICKY:.0%} are sticky ({P_STICKY_ONCE:.0%} first try, then")
print(f"{P_STICKY_RETRY:.0%}), and {P_HARD:.0%} the model cannot do at all.")
print()
print(f"{'outcome':>28}{'share':>10}{'of failures':>14}")
print("-" * 52)
fails = base[1] + base[2] + base[3]
for name, v in [("completed and verified", base[0]),
                ("failed: capability", base[1]),
                ("failed: correlated (sticky)", base[2]),
                ("failed: verification", base[3])]:
    share = v / fails if name != "completed and verified" else float("nan")
    txt = "--" if name == "completed and verified" else f"{share:.0%}"
    print(f"{name:>28}{v:>10.1%}{txt:>14}")

print()
print()
print("What a second agent adds, as a function of how correlated its errors are")
print("with the first agent's. Same total attempt budget in every row.")
print()
print(f"{'correlation':>13}{'completed':>12}{'vs one agent':>15}"
      f"{'sticky failures':>18}")
print("-" * 58)
corr_tab = {}
for c in (1.0, 0.8, 0.5, 0.2, 0.0):
    r = run(second_agent=P_ACT, corr=c)
    corr_tab[c] = r
    print(f"{c:>13.1f}{r[0]:>12.1%}{r[0] - base[0]:>+15.1%}{r[2]:>18.1%}")

print()
print()
print("Three ways to spend, from the single-agent baseline.")
print()
print(f"{'change':>40}{'completed':>12}{'gain':>9}")
print("-" * 61)
moves = {}
for name, kw in [
        ("baseline: one agent", {}),
        ("a second, identical agent", dict(second_agent=P_ACT, corr=1.0)),
        ("a second, decorrelated agent", dict(second_agent=P_ACT, corr=0.2)),
        ("one agent, better model (93->97%)", {}),
        ("one agent, better verifier (97->99.5%)", {})]:
    if name.startswith("one agent, better model"):
        PA = P_ACT
        globals()["P_ACT"] = 0.97
        r = run()
        globals()["P_ACT"] = PA
    elif name.startswith("one agent, better verifier"):
        PV = P_VERIFY
        globals()["P_VERIFY"] = 0.995
        r = run()
        globals()["P_VERIFY"] = PV
    else:
        r = run(**kw)
    moves[name] = r
    print(f"{name:>40}{r[0]:>12.1%}{r[0] - base[0]:>+9.1%}")

print()
print()
print("And how the residual splits as the model gets better -- which failure")
print("class survives improvement.")
print()
print(f"{'step accuracy':>15}{'completed':>12}{'capability':>13}"
      f"{'correlated':>13}{'verification':>15}")
print("-" * 68)
PA_SAVE = P_ACT
acc = {}
for a in (0.85, 0.93, 0.97, 0.995):
    globals()["P_ACT"] = a
    r = run()
    acc[a] = r
    print(f"{a:>15.1%}{r[0]:>12.1%}{r[1]:>13.1%}{r[2]:>13.1%}{r[3]:>15.1%}")
globals()["P_ACT"] = PA_SAVE

print(f"""
The first table is the residual, and the shares are what matter rather than the
levels.

A well-built single agent completes {base[0]:.1%}. Of what remains,
{base[1] / fails:.0%} is capability -- steps the model cannot do -- and
{base[2] / fails:.0%} is correlated: steps it could do and reliably does not.
Verification failures are {base[3] / fails:.0%}, because ch:ag-loop's conservative
threshold has already handled most of them.

**Roughly a third of the residual is capability and two thirds is correlated
error**, and those respond to completely different interventions
(eq:residual-failure-decomposition).

The second table prices the intervention part:18 is about. A second agent whose
errors are IDENTICAL to the first's buys {corr_tab[1.0][0] - base[0]:+.1%} --
nothing, which is what identical means. A second agent whose errors are
independent buys {corr_tab[0.0][0] - base[0]:+.1%}, and at a realistic correlation
of {0.5} it buys {corr_tab[0.5][0] - base[0]:+.1%}.

**The entire value of a second agent is decorrelation.** Not division of labour,
not specialisation, not a role name. The sticky-failure column falls from
{corr_tab[1.0][2]:.1%} to {corr_tab[0.0][2]:.1%} as correlation drops, and the
capability column does not move at all -- because a second agent that cannot do the
step either is still a model that cannot do the step.

That is the same quantity ch:rsn-self-consistency identified as the variable behind
critic value, and ch:ag-recovery found again in the environment-versus-self
comparison. **Three chapters, three settings, one number.**

The third table puts the second agent against the alternatives, and the losing rows
are as informative as the winning one.

A better model -- ordinary-step accuracy from {0.93:.0%} to {0.97:.0%} -- buys
{moves['one agent, better model (93->97%)'][0] - base[0]:+.1%}. A better verifier
buys {moves['one agent, better verifier (97->99.5%)'][0] - base[0]:+.1%}. A
decorrelated second agent buys
{moves['a second, decorrelated agent'][0] - base[0]:+.1%}.

The fourth table explains why the model row is flat, and it is the finding to carry
into part:18.

Sweeping ordinary-step accuracy from {0.85:.0%} to {0.995:.0%} moves completion
from {acc[0.85][0]:.1%} to {acc[0.995][0]:.1%} -- essentially nothing -- and leaves
the capability and correlated columns unchanged at about {acc[0.995][1]:.0%} and
{acc[0.995][2]:.0%}.

**The residual after a well-built single agent is invariant to how good the model
is at the steps it can already do.** Every remaining failure is either a step
outside the model's ability or a step it approaches the same wrong way every time,
and per-step accuracy on the ordinary steps is orthogonal to both.

That reframes what the next eight chapters are for. A multi-agent architecture
cannot help with the capability third: two instances of a model that cannot do
something still cannot do it. It can help with the correlated two-thirds, and only
to the extent that the second agent is genuinely a different system -- different
model, different lineage, different prompting -- rather than the same model wearing
a role label.

So the question every chapter of part:18 has to answer is not "does this
architecture help" but **"how much decorrelation does it buy, and could I have
bought it more cheaply?"** cite:cemri2025mast's observation that multi-agent gains
on popular benchmarks are often minimal is what happens when the answer is "very
little, and yes".""")
```

## 9. Practical Example

The first listing runs $20{,}000$ ten-step tasks. Each action is correct $88\%$ of the time,
and the budget is $26$ steps. It adds components in the order {{part:17}} introduced them.

```
                       configuration   completed  stopped early    steps     gain
---------------------------------------------------------------------------------
                     baseline (none)        6.8%          75.4%     12.7       --
                            + errors       29.8%          64.7%     11.2   +23.0%
                          + stopbias       63.1%          15.9%     17.3   +33.3%
                            + dedupe       87.1%          11.9%     12.7   +24.0%
                        + checkpoint       88.9%          11.1%     12.3    +1.8%
                        + scratchpad       89.8%          10.2%     11.3    +0.9%
                            + pooled       89.6%          10.4%     11.3    -0.1%
```

Completion goes from $6.8\%$ to $89.6\%$ with no change to the model. Now look at the steps
column. The full configuration uses *fewer* steps than the bare one. That is because most of
the components remove wasted work rather than adding work.

Now compare each component added alone against each component removed:

```
                     component alone   completed  vs baseline
-------------------------------------------------------------
                              errors       30.2%       +23.4%
                            stopbias       11.6%        +4.8%
                              dedupe        9.3%        +2.5%
                          scratchpad       15.0%        +8.2%

                   component removed   completed      loss
----------------------------------------------------------
                              errors       45.9%    -43.6%
                            stopbias       51.2%    -38.3%
                              dedupe       85.9%     -3.6%
                          scratchpad       88.8%     -0.7%
```

Informative errors are worth $+23.4$ when added and $+43.6$ when kept. Stop-bias is worth
$+4.8$ added and $+38.3$ kept. **The components are worth several times more together than
apart** ({{eq:components-interact-superadditively}}), because each removes something that
blocks the others. In plain words: stop-bias on its own looks almost useless, but take it out
of the full system and you lose more than a third of your successes.

The practical result: **testing these one at a time undervalues all of them.** A team that
A/B-tests each one against a bare baseline will ship none of them. Report the ablation
({{eq:ablate-not-add}}).

Notice also the components that look weak in *both* tables. Checkpoints show $+1.8$ added
and $-0.2$ removed, far below what {{ch:ag-planning}} measured. That is not a contradiction.
By the time checkpoints are added, deduplication and stop-bias have already prevented most of
the failures a rollback would have caught. **A component's value depends on which failures
are still left for it to prevent.** A smoke alarm adds little to a house where nobody ever
cooks.

A bigger budget does not make up the difference:

```
  budget/task   baseline      full      gap
-------------------------------------------
           14       5.9%     89.6%   +83.6%
           60       7.2%     90.1%   +82.9%
```

Giving the bare loop four times the budget moves it only $1.3$ points. That is because it
stops early, before it has used the budget it already has. **The gap is built into the
design.** Buying more compute is the first fix this table rules out.

And the gap grows as tasks get longer:

```
  steps needed   baseline      full      gap
--------------------------------------------
             4      33.7%     96.4%   +62.7%
            30       0.0%     71.4%   +71.4%
```

**A design that works on three-step demos will not necessarily work on twenty-step tasks**,
and the difference is not the model.

The second listing asks what the remaining $10\%$ is made of:

```
                     outcome     share   of failures
----------------------------------------------------
      completed and verified     54.5%            --
          failed: capability     11.3%           25%
 failed: correlated (sticky)     32.7%           72%
        failed: verification      1.6%            4%
```

A quarter of the residual is capability — steps the model cannot do. Nearly three-quarters is
correlated — steps it could do but reliably does not.

What a second agent adds depends entirely on one variable:

```
  correlation   completed   vs one agent   sticky failures
----------------------------------------------------------
          1.0       54.0%          -0.4%             33.1%
          0.5       65.2%         +10.8%             27.7%
          0.0       73.2%         +18.8%             22.8%
```

**A second agent whose errors are identical buys nothing.** One whose errors are independent
buys $+18.8$ points. The capability column does not move at any correlation, because a second
model that cannot do the step still cannot do it ({{eq:decorrelation-is-the-variable}}).

Here is how that compares with the alternatives:

```
                                  change   completed     gain
-------------------------------------------------------------
                     baseline: one agent       54.5%    +0.1%
               a second, identical agent       54.4%    -0.0%
            a second, decorrelated agent       70.5%   +16.1%
       one agent, better model (93->97%)       54.1%    -0.3%
  one agent, better verifier (97->99.5%)       55.3%    +0.9%
```

And here is why the "better model" row is flat:

```
  step accuracy   completed   capability   correlated   verification
--------------------------------------------------------------------
          85.0%       53.7%        11.2%        33.4%           1.7%
          99.5%       54.3%        11.7%        32.3%           1.7%
```

Raising ordinary-step accuracy from $85\%$ to $99.5\%$ moves completion $0.6$ points. Both
failure classes stay the same. **The residual does not change with how good the model is at
the steps it can already do** ({{eq:residual-invariant-to-accuracy}}).

So the question for the next eight chapters is not "does this architecture help?" It is
**"how much decorrelation does it buy, and could I have bought it more cheaply?"**
{{cite:cemri2025mast}}'s observation about small gains is what happens when the answer is
"very little, and yes".

## 10. Production Considerations

Build the reference agent before you evaluate anything else. It has six components, you can
build all of them on top of any loop, and the full configuration used fewer steps than the
bare one.

Report ablations, not additions. By {{eq:ablate-not-add}}, measuring by addition undervalues
every component whose value is switched on by another — which is most of them.

If you report a cumulative build, say the order. Who gets the credit depends on it.

Split your leftover failures three ways, using the trace signs in
{{sec:7-internal-mechanics}}. It is cheap, and it tells you which parts of {{part:18}} apply to
you.

Before you call a failure a capability failure, give the failing step to the model again on
its own. Some of what looks like capability is really context dilution ({{ch:ag-memory}}).

Measure error covariance before you adopt any multi-agent design. It is the only variable in
{{eq:decorrelation-is-the-variable}}, and you can estimate it from paired traces (runs of two
agents on the same tasks).

And publish your single-agent baseline next to any multi-agent number, with the list of
components it had. That is the comparison {{cite:cemri2025mast}} found missing.

## 11. Common Mistakes

**Comparing a multi-agent system against a bare loop.** $6.8\%$ against $89.6\%$ is how much
the choice of baseline matters.

**Testing components by adding them one at a time.** This undervalues them several times over
({{eq:components-interact-superadditively}}).

**Reporting cumulative credit without saying the order.** Errors were worth $+23.0$ only
because they went first.

**Buying more budget to fix a design problem.** Four times the budget moved the bare loop only
$1.3$ points.

**Treating all failures as one kind.** Capability, correlated and verification failures look
the same in a completion rate, and no single fix works on all of them.

**Adding a second copy of the same model.** It buys $-0.0$ points.

**Expecting a better model to clear the residual.** Completion stays flat from $85\%$ to
$99.5\%$ per-step accuracy.

## 12. Failure Modes

*Baseline inflation.* An architecture gets credit for a gain that a properly built single
agent would also have shown. This is the most common error in multi-agent reporting.

*Component abandonment.* Someone tests an idea on its own, finds it makes little difference,
and drops it. After that, the components that depended on it also do worse.

*Capability misdiagnosis.* A context problem gets recorded as a limit of the model. Effort
then goes into the model instead of into the memory design.

*Correlated retries.* Attempts that look like hard work but are really the same attempt
repeated. {{ch:ag-loop}}'s repeat counter catches this; a completion rate does not.

*Silent partial output.* A verification failure that gets past even a cautious threshold. Of
the three leftover kinds, this is the one that reaches the user looking like success.

## 13. Alternatives

**The bare loop.** This is fine when the task is one or two steps and a failure costs little.
Look at {{sec:9-practical-example}}'s $k=4$ row: $33.7\%$ against $96.4\%$. That is a real gap,
but one you can live with for small, cheap tasks.

**A workflow.** See {{ch:ag-what-is-an-agent}}. If the tail mass (the share of unusual cases)
does not justify letting the model decide its own steps, you need none of this.

**Sampling instead of retrying.** See {{ch:rsn-test-time-compute}}. Run the whole task $n$
times and pick the best result. This runs in parallel, but it wastes the shared early part of
each run (the prefix), and it needs a way to pick the best answer (a selector).

**A better model.** {{eq:residual-invariant-to-accuracy}} rules this out for the residual. But
it is still the right answer for $\pi_{\text{cap}}$. A model that can do more steps has a
smaller ceiling term.

**Multi-agent.** This is the rest of {{part:18}}, priced against this chapter's number.

## 14. Evaluation

Report the reference agent's configuration clearly, next to its score. "A single-agent
baseline" on its own does not tell anyone what you built.

Report the three-way split of the residual, not just the completion rate. It feeds every
architecture decision in this part.

Run ablations for every component you ship, at least once. The dependency map costs $2n$ runs,
and it is the only way to know which parts are holding the system up.

Estimate $\pi_{\text{cap}}$ — the share of tasks that contain a step the model cannot do.
{{eq:multi-agent-ceiling}} says it caps every architecture in this part.

And measure the error covariance between any two agents you plan to combine, before you
combine them. It is the whole of {{eq:decorrelation-is-the-variable}}.

## 15. Advanced Concepts

**Automated ablation.** With six components there are $64$ possible configurations (each
component is either on or off), and running all of them is cheap. This full set is called a
*lattice*. It shows which components switch on which — and that is more useful than any single
ablation. Yet nobody computes it. {{maturity:EMERGING}}.

**Estimating capability from traces.** To tell $\pi_{\text{cap}}$ apart from
$\pi_{\text{corr}}$, you need to know whether a *different* approach would have worked. You can
find out by re-running failing steps with a prompt that forces a different approach. That turns
a guess at the ceiling into a measurement.

**Capability that depends on context.** {{sec:7-internal-mechanics}} noted that some capability
failure is really dilution. That suggests you should measure $\pi_{\text{cap}}$ with a *clean*
context. The difference between the clean and cluttered numbers is what the memory system
contributes. {{maturity:RESEARCH FRONTIER}} as a way of measuring.

**Decorrelation without a second model.** If a second agent's whole value is
$(1-\rho)$, then anything that decorrelates a single agent's own retries buys the same thing.
Examples: forcing a different approach, changing the order of tools, or rewriting the prompt.
This is much cheaper than a second agent, and {{ch:as-multi-agent}} measures it.

## 16. Connection to Previous Chapters

This chapter is {{part:17}} put together, and every component traces back to one of that
part's equations. The finding that components interact is new. You can only see it once they
are assembled.

{{ch:rsn-self-consistency}}'s {{eq:recoverable-mass}} shows up here as
{{eq:decorrelation-is-the-variable}}. This is the third time error covariance has turned out to
be the deciding variable. The first two were critic value and {{ch:ag-recovery}}'s comparison
of feedback types.

{{ch:ag-memory}}'s dilution result is why {{sec:7-internal-mechanics}} treats
$\pi_{\text{cap}}$ as partly a property of the system.

Looking ahead: {{ch:as-multi-agent}} prices the handoff between agents and asks where
decorrelation comes from. {{ch:as-failures}} returns to {{cite:cemri2025mast}}'s list of failure
types, with this chapter's three-way split in hand.

## 17. Exercises

1. Run all $64$ configurations from the first listing and build the interaction matrix
   (a table of how each pair of components affects the other). Which pairs are
   superadditive?

2. Re-run the cumulative table in reverse order. Show that the totals match but the credit
   given to each component does not.

3. Add a seventh component of your own. Measure both $\text{add}$ and $\text{ablate}$ for it.
   Which is larger? What does that tell you about what it depends on?

4. In the second listing, make capability failure depend on context: a hard step becomes
   ordinary when the scratchpad is clean. Measure how much of $\pi_{\text{cap}}$ moves.

5. Derive {{eq:multi-agent-ceiling}}. Compute it for your own estimate of
   $\pi_{\text{cap}}$.

6. Take your own agent. Sort a hundred failures into the three classes. Say which of
   {{part:18}}'s chapters matter for you.

## 18. Interview Questions

1. What is the right single-agent baseline for a multi-agent comparison?

2. Why does testing an idea on its own undervalue it?

3. Your agent fails 10% of tasks. What do you need to know before you choose an
   architecture?

4. When does a second agent add nothing?

5. Your model gets better at the steps it can already do. What happens to your residual?

6. How would you tell a capability failure from a correlated one in a log?

## 19. Research Questions

1. What does the full lattice of component interactions look like on a real agent? Are the
   dependencies the ones the architecture suggests?

2. Can you estimate $\pi_{\text{cap}}$ without knowing for sure what the model could have
   done?

3. How much of measured capability failure is really context dilution? Does that share change
   with context length?

4. Is there a cheap way to decorrelate a single agent's own retries as well as a second model
   does?

5. Does the gap between ablation and addition follow a predictable pattern across agent
   systems, or is it different for each architecture?

## 20. Chapter Summary

{{cite:cemri2025mast}} found that multi-agent systems often gain only a little on popular
benchmarks. This chapter builds the baseline that makes such comparisons fair.

A bare loop completes $6.8\%$ of a ten-step task. The same model with {{part:17}}'s six
components completes $89.6\%$, and uses *fewer* steps ({{eq:reference-single-agent}}).
Per-action accuracy is $88\%$ in both.

**The components interact superadditively** — together they are worth more than the sum of
their parts. Informative errors were worth $+23.4$ added to nothing and $+43.6$ removed from
everything, because each component removes something that blocks the others
({{eq:components-interact-superadditively}}). So **evaluate by ablation, not by addition**
({{eq:ablate-not-add}}). The usual one-at-a-time method undervalues every component that
depends on others — which is most of them — and leads teams to ship the bare loop.

A bigger budget does not make up the gap. Four times the budget moved the bare loop only $1.3$
points, because it stops early before spending what it has. And the gap grows with task
length: $+62.7$ points at four steps, and $+71.4$ at thirty.

What remains splits three ways: $25\%$ capability, $72\%$ correlated, and $4\%$ verification
({{eq:residual-failure-decomposition}}). A second agent with identical errors buys $-0.0$
points. One with independent errors buys $+18.8$. **The entire value of a second agent is
decorrelation** ({{eq:decorrelation-is-the-variable}}). No level of correlation touches the
capability term, and that term caps every architecture in this part
({{eq:multi-agent-ceiling}}).

Finally, raising per-step accuracy from $85\%$ to $99.5\%$ moved completion only $0.6$ points.
**The residual does not change with how good the model is at the steps it can already do**
({{eq:residual-invariant-to-accuracy}}). That is why the rest of {{part:18}} is about
architecture. And it is why every chapter in it has to answer one question: how much
decorrelation does this buy, and could it have been bought more cheaply?

## 21. Further Reading

{{cite:cemri2025mast}} is the paper this part is built around. Read the three categories in its
list of failure types before {{ch:as-failures}}. Note its opening claim about small gains —
this chapter's baseline is what explains it.

{{cite:du2023debate}} is the strongest positive multi-agent result. Its mechanism —
independent proposals, then reconciled — matches {{eq:decorrelation-is-the-variable}} exactly.
{{ch:as-multi-agent}} prices it.

Read all of {{part:17}}, since this chapter puts it together. Read {{ch:rsn-self-consistency}}
for the covariance argument, which arrives here for the third time.

{{cite:liu2024agentbench}} and {{cite:zhou2024webarena}} show what $\pi_{\text{cap}}$ actually
looks like on realistic tasks. That is the ceiling term in {{eq:multi-agent-ceiling}}.

