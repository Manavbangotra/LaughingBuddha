---
id: as-state-machines
number: 166
part: XVIII
tier: full
status: draft
requires: [checkpoints-cap-the-exponent, graph-bounds-the-paths,
           context-change-breaks-loops]
provides: [replay-needs-idempotence, dedup-key-is-the-fix,
           state-must-be-sufficient, tried-set-is-the-missing-field,
           checkpoint-frequency-trade, durability-degrades-with-crash-rate]
citations: [cemri2025mast, liu2024agentbench, greshake2023indirect,
            shinn2023reflexion, zhou2024webarena, yao2023react]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- State what an *at-least-once* execution guarantee (a promise that every step runs at least one
  time) actually promises. You will explain why that is really a statement about *side effects* —
  actions that change something outside the program, such as sending an email.
- Give every step that is not *idempotent* (safe to run twice) a *deduplication key*, built the
  right way.
- Choose how often to save progress (the checkpoint frequency) by weighing the replay window,
  rather than taking the default.
- List what a saved state must contain so that a *resume* is correct, not just a restart.
- Explain why the field that matters most is the one no workflow engine saves.

## 2. Why This Matters

{{ch:ag-planning}} showed that checkpoints are the biggest lever an agent has. A *checkpoint* is a
point where you save progress so you can go back to it. *Durable execution* is that same idea with
the state written to storage. So a restart can recover from a process crash (the program dying),
not only from a logical failure (the program making a mistake). Frameworks call this
at-least-once execution, and they treat it as a solved problem.

It is not solved, and {{sec:9-practical-example}} shows why in concrete terms. **An at-least-once
execution guarantee is an at-least-once side effect guarantee.** The engine replays the step.
Whether replaying is harmless depends on the step, and the engine cannot tell. With no idempotent
steps, $33.5\%$ of runs end with an effect done twice. That is about one run in three.

The fix that works is not more checkpoints, though those help. They take corruption from
$40.2\%$ to $0.0\%$ as the gap between checkpoints falls from twelve steps to one. The real fix is
a **deduplication key**. The engine records that a particular effect already happened, and blocks
the repeat. That takes every level of idempotence to $100\%$ correct, including zero.

The second half of the chapter is about what the saved state must *contain*. It produces the
chapter's most useful finding. Remove fields one at a time from a complete state (an *ablation*)
and see what breaks. By far the biggest loss comes from the **tried set** — the record from
{{ch:ag-loop}} of which actions already failed. Losing it costs $-38.6$ points. Losing the
position costs $-3.3$.

**The fields workflow engines save by default are not the ones that decide whether a resume gives
the right answer.** The position is what the *engine* needs to know where to restart. The tried
set, the derived values and the word-for-word goal are what the *agent* needs to be the same agent
it was before.

## 3. Prerequisites

You need the checkpoints from {{ch:ag-planning}}, because durable execution is that mechanism plus
saving to storage. That chapter's warning about the budget cliff applies here too.

From {{ch:ag-loop}} you need the deduplication set (the list of things already tried) and
{{eq:context-change-breaks-loops}}. A resume that has lost the record of failures brings back the
repetition failure. Its fresh, clean context makes the wrong approach look new again.

From {{ch:ag-memory}} you need the scratchpad. Derived values and the word-for-word goal are its
mechanisms. Durability is what lets them survive a restart.

From {{ch:as-graph}} you need the static-graph idea. A state machine is a graph whose edges are
checkable tests, so $p_e = 1$ and the path bound holds without the penalty for branching.

## 4. Intuitive Explanation

A long-running agent will be interrupted. A new version is deployed on top of it. The machine is
*preempted* (taken away for other work). The network drops. Durable execution is the answer:
write the state somewhere safe, and on restart carry on from where you stopped.

The engines that do this make a promise. Usually the promise is *at-least-once*: every step will
run at least one time. That is the honest thing to promise. *Exactly-once* is impossible in a
distributed system (one spread over several machines), for reasons much older than AI agents.

Here is what at-least-once means when a step has a side effect. The step sends an email. Then the
engine records that the step ran. But the machine dies between those two actions. On restart the
engine finds no record, so it replays the step, and sends the email again.

Nothing broke. The promise was kept. The customer got two emails.

So whether a durable agent is correct depends completely on a property of its steps that nobody
writes down: **what happens if this runs twice?** A read is fine. "Set status to approved" is
fine. "Send", "charge", "append" or "increment" is not. Think of pressing a lift button twice —
harmless. Paying a bill twice is not.

There are two ways to respond, and they are not equal.

The first is to checkpoint more often, so less gets replayed. This works, but it shrinks the
problem rather than removing it. The window between the last saved point and the crash is the part
that gets replayed. If you make that window one step, you get at most one duplicate. It costs one
durable write per checkpoint.

The second is a deduplication key. Before the effect, the engine writes a record labelled with the
run and the step. The code that performs the effect checks that label and refuses to act twice.
That removes the duplicate entirely, rather than narrowing the window.
{{sec:9-practical-example}} measures it taking corruption to zero at every level of natural
idempotence.

The key has to be built from the run and the step. It must not be made fresh each time. A fresh
key on replay is a different key, so the whole mechanism switches off. That is the most common
way people get this wrong.

Now for the second question: what does the saved state have to hold?

The obvious answer is the position: which step you reached. Every engine stores this, because the
engine needs it to know where to resume.

But think about what the *agent* needs. It had a set of approaches it had already tried and ruled
out. It had values it worked out from several inputs. It had the user's original request, which it
may have summarised since. A resume that restores only the position gives you an agent at step
seven with no memory of why it is not at step four. It will happily work its way back to the
approach the crashed run had already ruled out. It is like a student who loses their rough notes
halfway through an exam question and starts again down a path they already crossed out.

{{sec:9-practical-example}} measures this. Leaving the tried set out of an otherwise complete
saved state costs $38.6$ points. That is an order of magnitude (about ten times) more than leaving
out the position.

That result is worth thinking about, because the tried set is the field no workflow engine saves.
Engines store what engines need. The agent's working knowledge is *application state* — data that
belongs to your program, not to the engine. If you do not write it down on purpose, a resume gives
you a fresh agent wearing the old one's position.

## 5. Formal Explanation

Now in symbols. Say a workflow has $n$ steps. After each step there is a crash probability $c$.
There is a durable checkpoint every $\kappa$ steps. On a crash, the run resumes from the last
checkpoint. So the expected number of steps replayed is:

$$\mathbb{E}[\text{replayed} \mid \text{crash}] = \frac{\kappa - 1}{2}$$ (eq:checkpoint-frequency-trade)

This grows as $\kappa$ grows. Each replayed step that has a side effect does it again, unless the
step is idempotent. If a fraction $\iota$ of steps are idempotent:

$$\Pr[\text{corrupt}] \approx 1 - \big(1 - c\,(1-\iota)\big)^{\,n \cdot \frac{\kappa-1}{2\kappa}}$$ (eq:replay-needs-idempotence)

Two levers appear here, and they work differently. Raising $\iota$ removes the harm. Lowering
$\kappa$ reduces how exposed you are. The first is a property of the tools. The second is a
setting.

A deduplication key changes the first lever. If the engine writes a key before the effect, and
the effect code checks it, the replay is blocked. The *effective* idempotent fraction becomes one:

$$\iota_{\text{eff}} = 1 \quad\Longrightarrow\quad \Pr[\text{corrupt}] = 0$$ (eq:dedup-key-is-the-fix)

This does not depend on $\kappa$ or on $c$. **That is why keys dominate checkpoint
frequency**: they remove a term rather than shrink it.

The key must have one property, and this is where implementations fail:

$$k = f(\text{run id}, \text{step id}) \quad\text{— deterministic across replays}$$ (eq:key-must-be-deterministic)

A key created at the moment of the effect — a UUID (a random unique ID), or a timestamp — is
different on replay. So it blocks nothing.

Now, is the saved state enough? Write the agent's working state as a *tuple* (an ordered group of
fields). A resume rebuilds it from whatever was saved:

$$\sigma = \langle \text{pos}, \text{outputs}, \text{tried}, \text{derived}, \text{goal} \rangle$$ (eq:state-must-be-sufficient)

A resume is *correct* if the rebuilt $\hat\sigma$ leads to the same spread of outcomes that
$\sigma$ would have. Each missing field does damage in a different way:

- leaving out **pos** costs re-running steps. That is expensive, but not wrong;
- leaving out **outputs** costs re-running work that was already finished;
- leaving out **tried** costs exploring again the approaches already ruled out. This is
  {{eq:context-change-breaks-loops}} in reverse: after the resume, the context no longer differs
  from the context before the failure;
- leaving out **derived** costs working the values out again, at the rate of
  {{eq:scratchpad-removes-an-exponent}} from {{ch:ag-memory}};
- leaving out **goal** costs a slow drift toward a reworded version of the task.

Only the first two are re-running costs. **The last three are correctness costs.** And they are
the three no engine stores.

$$\text{engine state} = \langle \text{pos}, \text{outputs}\rangle, \qquad \text{agent state} = \langle \text{tried}, \text{derived}, \text{goal}\rangle$$ (eq:tried-set-is-the-missing-field)

Finally, how this depends on the environment. Every quantity above is multiplied by $c$, so:

$$\frac{\partial}{\partial c}\big(S_{\text{full}} - S_{\text{partial}}\big) > 0$$ (eq:durability-degrades-with-crash-rate)

**The gap between a good durable design and a poor one widens with the crash rate.** That means a
design tested only in a stable environment is really untested. It fails exactly when durability
was supposed to help.

## 6. Mathematical Foundation

Here are three results you can pull out of the formulas.

**Keys and checkpoints are not substitutes.** From {{eq:replay-needs-idempotence}} and
{{eq:dedup-key-is-the-fix}}, checkpoint frequency scales how exposed you are, while a key removes
the harm. {{sec:9-practical-example}} measures keys worth $+33.7$ points at zero natural
idempotence, and checkpointing every step worth $+40.2$. Those are similar. But the key holds at
every crash rate, while the checkpoint's benefit wears away. And a key costs one write per effect,
while checkpointing every step costs one write per step.

**The right checkpoint interval follows from the write cost.** You want to minimise two costs
together. One is the replay cost, which depends on $\kappa$. The other is the write cost,
$n/\kappa$ writes. Balancing them gives a best value in the middle, at
$\kappa \propto \sqrt{w/c}$ for write cost $w$. In plain words: if writes are cheap and crashes are
frequent, checkpoint every step. If writes are expensive and crashes rare, checkpoint less often.
This is a two-number calculation that nobody does.

**Cost comparisons must be conditioned on completion.** In the last table of
{{sec:9-practical-example}}, saving nothing uses fewer steps than saving everything. That is only
because most of its runs died early. **A broken durability design looks efficient.** Comparing
steps-per-run between designs that finish at different rates means nothing. It is like praising a
car for low fuel use when it keeps breaking down halfway.

One warning about the model. It treats "outputs" as mattering only through how far back a resume
must rewind. That makes its ablation read as zero. In a real system, the outputs are what lets the
resumed run carry on at all. You cannot continue from step seven without knowing what steps one to
six produced. So the listing undersells that field. The ranking to take from it is between the
three *agent-state* fields, not between all five.

## 7. Internal Mechanics

### 7.1 The three writes around a side effect

```mermaid {#fig:durable-effect caption="The ordering that makes replay safe. The key is written before the effect, so a crash between them replays into a suppressed handler rather than a duplicate."}
flowchart LR
    A[step begins] --> K[write dedup key]
    K --> E[perform effect]
    E --> R[record completion]
    R --> N[next step]
    K -. crash here .-> S[replay: key exists, suppressed]
    E -. crash here .-> S
```

The order matters. Key first, then effect, then the completion record. A crash anywhere after the
key is written leaves the key in place, so the replay is blocked. Now suppose a system writes the
key *after* the effect. Then there is a window where the effect has happened but the key does not
exist yet. That is exactly the bug this design exists to prevent.

### 7.2 What makes a step idempotent

There are four patterns. They are listed from most often available to least.

**Assignment rather than mutation.** "Set status to approved" is idempotent. "Move status on to
the next stage" is not. Most state changes can be written either way, and the idempotent form is
usually no harder.

**Conditional effects.** "Send unless already sent" needs a record of what was sent. That is a
deduplication key under another name.

**Natural keys in the downstream system.** Many APIs (the interfaces of other services) accept an
idempotency key for exactly this reason. An agent tool that does not pass one through is throwing
away a guarantee that was on offer.

**Compensating actions.** Where an effect cannot be made idempotent, a recorded *inverse* (an
action that undoes it) lets you undo a duplicate. This is the rollback from {{ch:ag-planning}}.
It is the fallback when the other three fail.

### 7.3 Persisting the agent's state, specifically

{{eq:tried-set-is-the-missing-field}} says three fields matter and no engine stores them. Here is
what each one is.

**tried** — a list of (action, arguments, outcome) for every failed attempt. If you built the
deduplication from {{ch:ag-loop}}, this is already in memory. Durability just means writing it
out.

**derived** — the scratchpad from {{ch:ag-memory}}, with stable keys so a resume can look values
up instead of working them out again.

**goal** — the original request, word for word. Not a summary. A summary is a *lossy*
re-encoding: some detail is thrown away. A resume that reads it inherits that loss for good.

All three are small. All three are cheap to *serialise* (turn into data you can store). And all
three are the difference between truly resuming and merely restarting from a position.

### 7.4 A state machine is a graph with $p_e = 1$

{{ch:as-graph}} found that a graph's branch decisions cost $p_e^{\beta}$ on every request. It
separated static graphs, whose edges are checkable tests on typed state, from dynamic graphs,
whose edges are model judgements.

A *state machine* is the static case taken seriously. Its transitions are functions of the saved
state. So they are *deterministic* (always the same given the same state). So
$p_e = 1$ and the penalty in {{eq:branch-count-is-an-exponent}} disappears. It keeps the path
bound and drops the branch cost.

What it gives up is the tail. A state machine can only be in states someone declared in advance.
That is {{eq:graph-surrenders-the-tail}} in its strongest form. It is why this design belongs to
workflows whose nodes are filled in by an agent, rather than to agents with a workflow bolted on.

### 7.5 Events, and why ordering is a correctness property

*Event-driven* agent systems — ones that react to incoming messages — add a second replay hazard.
Events may arrive out of order, or more than once. So the code handling them (the *handler*) must
be safe in both cases. That is the same idempotence requirement, with an extra condition about
order.

The practical rule: make handlers *commutative* where you can. That means the final state does not
depend on the order events arrive in, just as adding two numbers gives the same total in either order. Where that is not possible, put
events in order yourself, using a version or a sequence number, rather than trusting the order
they were delivered in. An agent that reasons over an out-of-order history of events reaches a
state no design expected. That is one of the system-design failure modes in
{{cite:cemri2025mast}}.

### 7.6 Durability and untrusted content

A durable store is a persistence boundary: data that crosses it lasts. The warning from
{{ch:ag-memory}} applies even more strongly here. Content written from untrusted input outlives
the run. It is read back on resume. And it is trusted, because it is "our own state". The
injection attack in {{cite:greshake2023indirect}} — hiding instructions inside content the agent
reads — reaches further when the target is durable.

Record *provenance* (where each value came from) next to the value. Treat a resumed run's state
with the same suspicion as any other content you retrieved.

### 7.7 Resume is not restart, and the difference is measurable

The distinction this chapter keeps coming back to deserves a name. People use the two words as if
they meant the same thing. They do not.

A **restart** puts the run back at a position, with the engine's state intact. Every workflow
framework provides this. It is a statement about progress: no finished work is redone, and the
process continues from where it stopped.

A **resume** puts the *agent* back where it was. That needs the agent's working knowledge to have
survived: what it had ruled out, what it had worked out, what it was actually asked. It is a
statement about continuity of reasoning. No framework provides it, because the framework does not
know what that knowledge is.

The gap between them is exactly {{eq:tried-set-is-the-missing-field}}.
{{sec:9-practical-example}} prices it at $38.6$ points for the biggest field alone. A system that
restarts perfectly but resumes badly will show clean operational numbers — no lost work, no
failed executions. Yet it gives worse answers than a system with no durability at all. The
restarted agent spends its remaining budget walking again down a path it had already abandoned.

That failure is really awkward to spot, because every dashboard the framework gives you measures
restart quality. The measurement that would catch it is in {{sec:14-evaluation}}. Compare the
answer quality of runs that crashed and resumed against runs that did not, matched on the same
tasks. If durability is working, the two sets of results overlap. If only restart is working, the
resumed runs are clearly worse — and nothing in the operational *telemetry* (the system's
automatic monitoring data) tells you so.

## 8. Implementation

There are two listings. The first measures what replay costs when steps are not idempotent, and
prices the two responses. The second varies what is in the saved state, and measures whether the
resume is correct.

```python {tier=A name=replay-needs-idempotence}
"""Durable execution is a checkpoint that survives a crash. Replay is not free.

ch:ag-planning's checkpoint lets a failed segment restart from a known-good state.
Durable execution is the same mechanism with the state written to storage, so the
restart can follow a process crash rather than only a logical failure.

The complication is that an agent step usually has a SIDE EFFECT, and replaying it
does it again. A workflow engine that guarantees at-least-once execution therefore
guarantees at-least-once side effects, and the correctness of a resume depends
entirely on how many of the replayed steps are idempotent
(eq:replay-needs-idempotence).

This listing counts the replays and the duplicate effects they cause.
"""
import numpy as np

rng = np.random.default_rng(3413)

M = 40000
STEPS = 12
P_CRASH = 0.05          # chance of a crash after any given step
MAX_ITERS = 200


def run(idem_frac, ck_every, m=M, steps=STEPS, crash=P_CRASH, keys=False):
    """Walk the workflow. A crash rolls the position back to the last durable
    checkpoint; every step between the checkpoint and the crash point is then
    executed a second time. A replayed non-idempotent step duplicates its side
    effect, unless a deduplication key suppresses it."""
    idem = rng.random((m, steps)) < idem_frac
    pos = np.zeros(m, dtype=np.int64)
    anchor = np.zeros(m, dtype=np.int64)
    ran = np.zeros((m, steps), dtype=bool)
    dupes = np.zeros(m, dtype=np.int64)
    corrupt = np.zeros(m, dtype=bool)
    steps_taken = np.zeros(m, dtype=np.int64)
    rows = np.arange(m)
    for _ in range(MAX_ITERS):
        live = (pos < steps) & ~corrupt
        idx = np.flatnonzero(live)
        if not len(idx):
            break
        j = pos[idx]
        steps_taken[idx] += 1
        replay = ran[idx, j]
        bad = replay & (~idem[idx, j]) & (not keys)
        dupes[idx] += bad
        corrupt[idx[bad]] = True
        ran[idx, j] = True
        pos[idx] += 1
        # A checkpoint durably records progress.
        at_ck = (pos[idx] % ck_every) == 0
        anchor[idx[at_ck]] = pos[idx[at_ck]]
        # A crash rolls back to the last durable point.
        crashed = rng.random(len(idx)) < crash
        pos[idx[crashed]] = anchor[idx[crashed]]
    done = (pos >= steps) & ~corrupt
    return (float(done.mean()), float(corrupt.mean()), float(dupes.mean()),
            float(steps_taken.mean()))


print(f"{M:,} runs of a {STEPS}-step workflow, {P_CRASH:.0%} crash chance after")
print("each step. On resume the run replays from the last durable checkpoint,")
print("so every step between the checkpoint and the crash executes twice.")
print()
print(f"{'idempotent steps':>18}{'completed':>12}{'corrupted':>12}"
      f"{'duplicates':>13}{'steps run':>12}")
print("-" * 67)
tab = {}
for f in (0.0, 0.5, 0.8, 0.95, 1.0):
    r = run(f, 3)
    tab[f] = r
    print(f"{f:>18.0%}{r[0]:>12.1%}{r[1]:>12.1%}{r[2]:>13.2f}{r[3]:>12.1f}")

print()
print()
print("Checkpoint frequency decides how much gets replayed, so it decides how")
print("many duplicate side effects a crash causes.")
print()
print(f"{'checkpoint every':>18}{'completed':>12}{'corrupted':>12}"
      f"{'duplicates':>13}{'steps run':>12}")
print("-" * 67)
ck = {}
for c in (1, 2, 3, 6, 12):
    r = run(0.5, c)
    ck[c] = r
    print(f"{c:>18}{r[0]:>12.1%}{r[1]:>12.1%}{r[2]:>13.2f}{r[3]:>12.1f}")

print()
print()
print("A deduplication key makes a non-idempotent step effectively idempotent:")
print("the engine records that the effect happened and suppresses the repeat.")
print()
print(f"{'idempotent steps':>18}{'no key':>12}{'with key':>12}{'gain':>9}")
print("-" * 51)
dk = {}
for f in (0.0, 0.5, 0.8, 1.0):
    a = run(f, 3)[0]
    b = run(f, 3, keys=True)[0]
    dk[f] = (a, b)
    print(f"{f:>18.0%}{a:>12.1%}{b:>12.1%}{b - a:>+9.1%}")

print()
print()
print("And how it all moves with the crash rate, which is what durability is")
print("bought to survive.")
print()
print(f"{'crash rate':>12}{'ck every 12':>14}{'ck every 3':>13}"
      f"{'ck every 1':>13}{'ck 3 + keys':>14}")
print("-" * 66)
cr = {}
for c in (0.01, 0.05, 0.15, 0.30):
    row = (run(0.5, 12, crash=c)[0], run(0.5, 3, crash=c)[0],
           run(0.5, 1, crash=c)[0], run(0.5, 3, crash=c, keys=True)[0])
    cr[c] = row
    print(f"{c:>12.0%}{row[0]:>14.1%}{row[1]:>13.1%}{row[2]:>13.1%}"
          f"{row[3]:>14.1%}")

print(f"""
The first table is the cost of replay, and the first row is the case a workflow
engine's guarantee does not cover.

With no idempotent steps, {tab[0.0][1]:.1%} of runs end corrupted -- a duplicate
side effect somewhere -- against {tab[1.0][1]:.1%} when every step is idempotent.
The completion column tracks it inversely: {tab[0.0][0]:.1%} to {tab[1.0][0]:.1%}.

**An at-least-once execution guarantee is an at-least-once SIDE EFFECT guarantee**
(eq:replay-needs-idempotence), and the engine cannot tell the difference. It
replays the step; whether that is harmless is a property of the step.

The second table is the knob most teams reach for, and it works. Checkpointing
after every step gives {ck[1][0]:.1%} and checkpointing only at the end gives
{ck[12][0]:.1%}, because the amount replayed after a crash is exactly the distance
back to the last durable point.

It is not free: the steps-run column goes {ck[12][3]:.1f} to {ck[1][3]:.1f}, and
each checkpoint is a durable write. **Checkpoint frequency trades write cost
against replay blast radius**, and it is the same trade ch:ag-planning found
between segment count and verification overhead.

The third table is the fix that actually solves the problem rather than shrinking
it. A deduplication key -- the engine records that a particular effect already
happened and suppresses the repeat -- takes every idempotence level to
{dk[0.0][1]:.1%}.

**A key makes a non-idempotent step idempotent from the engine's point of view**,
and it is the difference between mitigating replay and eliminating it. Note the
size: {dk[0.0][1] - dk[0.0][0]:+.1%} at zero natural idempotence, against the
{ck[1][0] - ck[12][0]:+.1%} that checkpointing every step buys.

The last table is why this matters more as systems get less reliable. At
{0.01:.0%} crash rate the coarse-checkpoint design still reaches {cr[0.01][0]:.1%}
and the difference between designs looks academic. At {0.30:.0%} it is
{cr[0.3][0]:.1%} against {cr[0.3][3]:.1%} with keys.

**Durability is bought to survive crashes and its own correctness degrades with
the crash rate** unless the replay is made safe. A design validated in a stable
environment will fail in an unstable one in a way that looks like the environment's
fault.

Three rules follow.

**Ask of every step: what happens if this runs twice?** That question, per tool,
is the entire content of durable-execution correctness, and it is answerable at
design time rather than discovered in an incident.

**Give every non-idempotent effect a deduplication key**, derived from the run and
the step rather than generated fresh -- a fresh key on replay is not a key.

**Checkpoint often enough that the replay window is small**, and treat the write
cost as the price of a smaller blast radius rather than as overhead.""")
```

The second listing asks what has to be saved.

```python {tier=A name=state-must-be-sufficient}
"""What has to be in the durable state for a resume to be correct.

A checkpoint that records the wrong things produces a resume that looks successful
and is not. This listing sweeps what is persisted and measures how often the
resumed run reaches the right answer (eq:state-must-be-sufficient).

The candidate fields come from part:17, which is not a coincidence -- they are the
same artefacts ch:ag-memory and ch:ag-planning said to build, and durability is
what makes them survive a restart:

  position   how far the run got
  outputs    what each completed step produced
  tried      which actions failed (ch:ag-loop's deduplication set)
  derived    values computed from several inputs (ch:ag-memory's scratchpad)
  goal       the original request, verbatim rather than summarised
"""
import numpy as np

rng = np.random.default_rng(3491)

M = 60000
STEPS = 10
P_CRASH = 0.10
P_STEP = 0.95
P_RECOMPUTE = 0.86      # re-deriving a lost derived value
P_REDISCOVER = 0.55     # re-learning which actions fail, per lost entry
P_REGOAL = 0.90         # reconstructing the goal from a summary

FIELDS = ["position", "outputs", "tried", "derived", "goal"]


def run(persisted, m=M, steps=STEPS, crash=P_CRASH):
    have = set(persisted)
    ok = np.ones(m, dtype=bool)
    pos = np.zeros(m, dtype=np.int64)
    work = np.zeros(m, dtype=np.int64)
    resumes = np.zeros(m, dtype=np.int64)
    for _ in range(steps * 6):
        live = ok & (pos < steps) & (work < steps * 5)
        idx = np.flatnonzero(live)
        if not len(idx):
            break
        work[idx] += 1
        p = np.full(len(idx), P_STEP)
        good = rng.random(len(idx)) < p
        pos[idx[good]] += 1
        crashed = rng.random(len(idx)) < crash
        c = idx[crashed]
        if len(c):
            resumes[c] += 1
            # Without position, the run restarts from zero.
            if "position" not in have:
                pos[c] = 0
            # Without outputs, completed work must be redone.
            elif "outputs" not in have:
                pos[c] = np.maximum(pos[c] - 2, 0)
            # Without the tried set, the resumed run re-explores dead ends.
            if "tried" not in have:
                ok[c] &= rng.random(len(c)) < P_REDISCOVER
            # Without derived values, they are recomputed, sometimes wrongly.
            if "derived" not in have:
                ok[c] &= rng.random(len(c)) < P_RECOMPUTE
            # Without the verbatim goal, the run continues toward a paraphrase.
            if "goal" not in have:
                ok[c] &= rng.random(len(c)) < P_REGOAL
    done = ok & (pos >= steps)
    return float(done.mean()), float(work.mean()), float(resumes.mean())


print(f"{M:,} runs, {STEPS} steps, {P_CRASH:.0%} crash rate per step.")
print("Fields are added to the durable state one at a time.")
print()
print(f"{'persisted state':>44}{'completed':>12}{'steps':>9}{'gain':>9}")
print("-" * 76)
cum = {}
have = []
r = run(have)
cum["(nothing durable)"] = r
print(f"{'(nothing durable)':>44}{r[0]:>12.1%}{r[1]:>9.1f}{'--':>9}")
prev = r[0]
for f in FIELDS:
    have.append(f)
    r = run(have)
    cum["+ " + f] = r
    print(f"{('+ ' + f):>44}{r[0]:>12.1%}{r[1]:>9.1f}{r[0] - prev:>+9.1%}")
    prev = r[0]

print()
print()
print("Each field REMOVED from a complete state -- what you lose by omitting it")
print("from a system that persists everything else.")
print()
print(f"{'field omitted':>44}{'completed':>12}{'loss':>10}")
print("-" * 68)
full = run(FIELDS)
drop = {}
for f in FIELDS:
    r = run([x for x in FIELDS if x != f])
    drop[f] = r[0]
    print(f"{f:>44}{r[0]:>12.1%}{r[0] - full[0]:>+10.1%}")

print()
print()
print("How the ranking changes with the crash rate, since a rare crash makes")
print("every field look unnecessary.")
print()
print(f"{'crash rate':>12}{'nothing':>11}{'position only':>16}"
      f"{'position+outputs':>19}{'everything':>13}")
print("-" * 71)
cr = {}
for c in (0.02, 0.10, 0.25, 0.45):
    row = (run([], crash=c)[0], run(["position"], crash=c)[0],
           run(["position", "outputs"], crash=c)[0],
           run(FIELDS, crash=c)[0])
    cr[c] = row
    print(f"{c:>12.0%}{row[0]:>11.1%}{row[1]:>16.1%}{row[2]:>19.1%}"
          f"{row[3]:>13.1%}")

print()
print()
print("And the cost side: what persisting everything saves in re-executed work.")
print()
print(f"{'persisted state':>28}{'completed':>12}{'steps used':>13}"
       f"{'resumes':>10}")
print("-" * 63)
for name, fields in [("nothing", []), ("position only", ["position"]),
                     ("position + outputs", ["position", "outputs"]),
                     ("everything", FIELDS)]:
    r = run(fields)
    print(f"{name:>28}{r[0]:>12.1%}{r[1]:>13.1f}{r[2]:>10.2f}")

print(f"""
The first table adds durable fields one at a time and the totals are unremarkable
until you compare them with the second, which is where the finding is.

Removing the TRIED set -- ch:ag-loop's record of which actions already failed --
from a state that persists everything else costs
{drop['tried'] - full[0]:+.1%}. That is by far the largest single loss, and it is
the field no workflow engine persists.

The reason is ch:ag-loop's, transplanted. A resumed run with no memory of what
failed re-derives the same wrong approach the crashed run had already eliminated,
and it does so with a fresh context that makes the wrong approach look new. **A
resume without the failure set is a run that has forgotten why it was going the
way it was going** (eq:state-must-be-sufficient).

Derived values cost {drop['derived'] - full[0]:+.1%} and the verbatim goal
{drop['goal'] - full[0]:+.1%}. Both are ch:ag-memory's mechanisms needing to
survive a restart, and both are cheap to write and easy to omit.

Position costs {drop['position'] - full[0]:+.1%}, which is much less than its
prominence suggests -- and OUTPUTS costs {drop['outputs'] - full[0]:+.1%}, which is
zero. That second number is an artefact of this model rather than a finding: here
outputs only matter through their effect on how far back a resume must go, which
position already captures. In a real system outputs are what makes the resumed run
able to continue at all, and the listing understates them.

**The ordering to take away is that the fields workflow engines persist by default
-- position and outputs -- are not the ones that decide whether a resume produces
the right answer.** Position is what the engine needs to know where to restart.
The tried set, the derived values and the goal are what the AGENT needs to be the
same agent it was.

The third table shows the ranking depending on the crash rate, which is the reason
this is easy to miss. At {0.02:.0%} crashes, persisting nothing gives {cr[0.02][0]:.1%}
and persisting everything {cr[0.02][3]:.1%} -- a gap of
{cr[0.02][3] - cr[0.02][0]:.1%}, noticeable but survivable. At {0.45:.0%} it is
{cr[0.45][0]:.1%} against {cr[0.45][3]:.1%}.

**A durable-state design validated in a low-crash environment is untested**, and
the failure appears exactly when the environment degrades -- which is when
durability was supposed to help.

The last table prices it. Persisting everything uses {run(FIELDS)[1]:.1f} steps
against {run([])[1]:.1f} for persisting nothing, and completes
{run(FIELDS)[0] - run([])[0]:+.1%} more. The extra steps are not overhead; they are
runs that got far enough to need them, and the "nothing" row is cheap because most
of its runs died early.

**Cost comparisons between durability designs have to be conditioned on
completion**, or the broken design looks efficient.""")
```

## 9. Practical Example

The first listing runs a twelve-step workflow with a $5\%$ crash chance after each step. After a
crash it resumes from the last durable checkpoint.

```
  idempotent steps   completed   corrupted   duplicates   steps run
-------------------------------------------------------------------
                0%       66.5%       33.5%         0.34        10.2
               50%       77.5%       22.5%         0.23        11.1
               95%       97.2%        2.8%         0.03        12.5
              100%      100.0%        0.0%         0.00        12.6
```

**An at-least-once execution guarantee is an at-least-once side effect guarantee**
({{eq:replay-needs-idempotence}}). Nothing broke in the $33.5\%$. The engine kept its promise, and
the effect happened twice.

Checkpointing more often shrinks the exposure:

```
  checkpoint every   completed   corrupted   duplicates   steps run
-------------------------------------------------------------------
                 1      100.0%        0.0%         0.00        12.0
                 3       77.8%       22.2%         0.22        11.1
                12       59.8%       40.2%         0.40        10.5
```

The replay window is the distance back to the last saved point
({{eq:checkpoint-frequency-trade}}). It costs a write per checkpoint.

A deduplication key removes it:

```
  idempotent steps      no key    with key     gain
---------------------------------------------------
                0%       66.3%      100.0%   +33.7%
               50%       77.6%      100.0%   +22.4%
              100%      100.0%      100.0%    +0.0%
```

**A key makes a non-idempotent step idempotent from the engine's point of view**
({{eq:dedup-key-is-the-fix}}). It removes the term rather than shrinking it. And it costs one
write per *effect* rather than one per *step*.

And here is how it depends on the environment:

```
  crash rate   ck every 12   ck every 3   ck every 1   ck 3 + keys
------------------------------------------------------------------
          1%         90.7%        95.1%       100.0%        100.0%
          5%         60.4%        77.5%       100.0%        100.0%
         30%          3.3%        20.1%       100.0%        100.0%
```

At $1\%$ crashes the difference between designs looks unimportant. At $30\%$ it is
$3.3\%$ against $100\%$. **A durability design validated in a stable environment is
untested** ({{eq:durability-degrades-with-crash-rate}}).

The second listing varies what is saved. The ablation is where the finding is:

```
                               field omitted   completed      loss
--------------------------------------------------------------------
                                    position       96.7%     -3.3%
                                     outputs      100.0%     +0.0%
                                       tried       61.4%    -38.6%
                                     derived       86.2%    -13.8%
                                        goal       90.0%    -10.0%
```

Leaving out the **tried set** costs $38.6$ points — an order of magnitude more than leaving out
the position. A resumed run with no memory of what failed works its way back to the approach the
crashed run had ruled out. Its fresh context makes that approach look new
({{eq:context-change-breaks-loops}} in reverse).

Derived values cost $13.8$, and the word-for-word goal $10.0$. Both are mechanisms from
{{ch:ag-memory}} that need to survive a restart.

The `outputs` row reads zero. That is a side effect of this model, not a finding. Here, outputs
matter only through how far back you rewind, and the position already captures that. In a real
system, outputs are what lets the resume carry on at all.

**The three fields that decide correctness are the three no engine stores**
({{eq:tried-set-is-the-missing-field}}). Position and outputs are what the *engine* needs. Tried,
derived and goal are what the *agent* needs.

```
  crash rate    nothing   position only   position+outputs   everything
-----------------------------------------------------------------------
          2%      88.0%           88.5%              88.4%       100.0%
         45%       0.3%            0.8%               4.3%       100.0%
```

And the cost side, which hides a trap:

```
             persisted state   completed   steps used   resumes
---------------------------------------------------------------
                     nothing       46.5%          9.4      0.93
                  everything      100.0%         10.5      1.05
```

Saving nothing uses *fewer* steps — because most of its runs died early.
**Cost comparisons between durability designs must be conditioned on completion.** Otherwise the
broken design looks efficient.

## 10. Production Considerations

Ask of every tool: what happens if this runs twice? Answer that question for each tool, and you
have covered everything that makes durable execution correct. You can answer it at design time,
before anything runs.

Give every non-idempotent effect a deduplication key built from the run and step IDs
({{eq:key-must-be-deterministic}}). Write it *before* the effect.

Pass idempotency keys through to downstream APIs that accept them. A tool that drops one is
throwing away a guarantee that was on offer.

Save the tried set, the derived values and the word-for-word goal — not just position and
outputs. These are three small fields, and the ablation says they decide correctness.

Store the goal word for word. A summary loses detail, and a resume inherits that loss for good.

Choose the checkpoint interval from write cost and crash rate, not by default. And remember that a
checkpoint only reduces the problem, while a key fixes it.

Test at a raised crash rate. {{eq:durability-degrades-with-crash-rate}} says a design that passed
at $1\%$ tells you nothing about $30\%$.

And record provenance on durable state. It outlives the run, and the injection attack in
{{cite:greshake2023indirect}} reaches further when the target lasts.

## 11. Common Mistakes

**Treating at-least-once as a correctness guarantee.** It is a delivery guarantee. Correctness is
a property of your steps.

**Generating the deduplication key at effect time.** A fresh key on replay blocks nothing.

**Writing the key after the effect.** That leaves a window where the effect has happened and the
key does not exist.

**Saving only position and outputs.** The three fields that decide correctness are the other
three.

**Storing a summarised goal.** The loss becomes permanent at the first resume.

**Comparing durability designs on steps-per-run.** The broken one looks cheaper, because its runs
die early.

**Testing durability only at production's normal crash rate.** The gap between designs grows
exactly when you need durability.

## 12. Failure Modes

*Duplicate side effects.* The classic one: two emails, two charges, two rows. There is no error
anywhere. The engine did what it promised.

*Amnesiac resume.* A run carries on from the right position but has forgotten what it had ruled
out. It repeats the rejected approach, and seems confident about it.

*Goal drift across resumes.* Each restart reads a summary that has lost a little more detail. In
the end, a long-running task answers a related but different question.

*Out-of-order event application.* A handler that assumes events arrive in order reaches a state no
design expected. This is one of the system-design modes in {{cite:cemri2025mast}}.

*Persisted injection.* Untrusted content is written to durable state, then read back on resume as
trusted fact.

## 13. Alternatives

**No durability, just retry from scratch.** This is correct if steps are cheap and effects are
idempotent. It avoids every problem in this chapter.

**Compensating transactions.** Where effects cannot be made idempotent, record the inverse and
undo duplicates. It needs more machinery. It is the only option for effects that truly cannot be
reversed any other way.

**Externalised state in a database.** The agent reads and writes typed state in a database rather
than carrying it around. Durability becomes the database's job, and the handoff cost from
{{ch:as-multi-agent}} falls too.

**A state machine.** From {{sec:7-internal-mechanics}}: transitions are tests on saved state, so
$p_e = 1$. The price is {{eq:graph-surrenders-the-tail}}.

**Shorter runs.** The cheapest way to reduce crash exposure is to have less running time to crash
during. That is the decomposition from {{ch:ag-planning}}, arriving for an operational reason.

## 14. Evaluation

Check every tool for idempotence, and publish the list. It feeds every decision in this chapter.
It is a table, not a project.

Measure how often crashes and preemptions really happen. Then test durability at several times
that rate.

Measure resume *correctness*, not resume *success*: whether the resumed run reaches the right
answer, not whether it finishes. The two split apart exactly where this chapter's fields are
missing.

Count duplicate effects directly, by looking downstream. How many messages, rows or charges come
from the same logical action? That is the only direct measurement of
{{eq:replay-needs-idempotence}}.

And condition every cost comparison on completion.

## 15. Advanced Concepts

**Deriving idempotence from tool schemas.** A tool's *signature* (its name and inputs) usually
shows whether it changes, sets, or adds to something. So the audit in {{sec:14-evaluation}} could
be generated automatically instead of written by hand. {{maturity:EMERGING}}.

**Agent state as a first-class engine concept.** Workflow engines save position and outputs
because those are what the engine needs. Imagine an engine that also saved a declared schema for
agent state. It would make the omission in {{eq:tried-set-is-the-missing-field}} impossible by
design. None does.

**Commutative handler design.** In event-driven systems, you can design handlers so the final
state does not depend on order. That removes a whole class of replay hazard. But it is not well
understood when agent steps can be made commutative.

**Provenance-carrying durable state.** This combines the provenance question from
{{ch:ag-security}} with saving to storage. If durable state recorded where each value came from,
decisions about what to trust on resume could be built into the structure.
{{maturity:RESEARCH FRONTIER}}.

## 16. Connection to Previous Chapters

The checkpoint from {{ch:ag-planning}} is this chapter's mechanism, with saving to storage added.
Its budget-cliff warning still applies.

The deduplication set from {{ch:ag-loop}} turns out to be the most valuable field to save.
{{eq:context-change-breaks-loops}} explains why: losing it makes the context after the resume the
same as the context before the failure.

The scratchpad and word-for-word goal from {{ch:ag-memory}} are the other two agent-state fields.
{{eq:scratchpad-removes-an-exponent}} gives the rate at which losing them costs you.

The static/dynamic split from {{ch:as-graph}} is settled here. A state machine is the static case,
with $p_e = 1$ and the tail given up.

Ahead: {{ch:as-long-running}} looks at what happens over long horizons when no single step is
wrong. {{ch:as-failures}} returns to the system-design category of {{cite:cemri2025mast}}. This
chapter's failures are examples of it.

## 17. Exercises

1. Work out the best checkpoint interval from {{eq:checkpoint-frequency-trade}} plus a write cost.
   Compute it for the listing's crash rate.

2. Build the wrong key ordering — key written after the effect. Measure the window it leaves.

3. Make "outputs" a real requirement in the second listing: a resume without them cannot continue
   at all. How does the ablation ranking change?

4. Model goal drift as building up across resumes rather than happening once. Measure a
   long-running task's answer quality against the number of resumes.

5. Add out-of-order event delivery. Find which handlers must be commutative for correctness.

6. Check your own tools for idempotence and compute your $\iota$. Where does that put you in the
   first table?

## 18. Interview Questions

1. What does at-least-once execution actually guarantee?

2. Your workflow engine replays a step that sends an email. Whose bug is it?

3. Why is a deduplication key better than checkpointing more often?

4. Where must the key be written relative to the effect, and why?

5. Your durable state has position and outputs. What is missing?

6. Design A completes 47% using 9.4 steps; design B completes 100% using 10.5. Which
   is cheaper?

## 19. Research Questions

1. Can tool idempotence be inferred from schemas reliably enough to generate the audit
   automatically?

2. What would a workflow engine look like if agent state were a built-in, declared schema? Would
   declaring it prevent the omission in {{eq:tried-set-is-the-missing-field}}?

3. When can agent steps be made commutative? How much of the event-ordering hazard does that
   remove?

4. How much does goal drift across resumes actually build up in long-running systems?

5. Could durable state carry provenance well enough to make trust decisions after a resume part
   of the structure?

## 20. Chapter Summary

Durable execution is the checkpoint from {{ch:ag-planning}} with saving to storage added. Its
guarantee is narrower than it sounds. **An at-least-once execution guarantee is an at-least-once
side effect guarantee** ({{eq:replay-needs-idempotence}}). With no idempotent steps, $33.5\%$ of
runs ended with an effect done twice — and nothing broke.

Checkpointing more often shrinks the replay window. Corruption fell from $40.2\%$ to $0.0\%$ as
the interval went from twelve steps to one. It costs a write per step. A **deduplication key**
removes the term instead of shrinking it. It takes every idempotence level to $100\%$, at one write
per *effect* ({{eq:dedup-key-is-the-fix}}). It must be built from the run and step IDs, and
written *before* the effect ({{eq:key-must-be-deterministic}}).

The gap between designs grows with the crash rate: $90.7\%$ against $100\%$ at $1\%$ crashes, and
$3.3\%$ against $100\%$ at $30\%$. So **a durability design validated in a stable environment is
untested** ({{eq:durability-degrades-with-crash-rate}}).

On what to save, the ablation is decisive. Leaving out the **tried set** costs $38.6$ points,
against $3.3$ for leaving out the position. Derived values cost $13.8$, and the word-for-word goal
$10.0$. **The three fields that decide correctness are the three no workflow engine stores**
({{eq:tried-set-is-the-missing-field}}). Engines save what engines need, and the agent's working
knowledge is application state.

And a warning about cost. Saving nothing used *fewer* steps than saving everything, because most of
its runs died early. **Cost comparisons must be conditioned on completion.**

## 21. Further Reading

The system-design failure category in {{cite:cemri2025mast}} contains this chapter's failures, as
seen in real traces. It is worth reading alongside {{sec:12-failure-modes}}.

Read {{ch:ag-planning}} for the checkpoint mechanism and its budget cliff, and {{ch:ag-loop}} for
the deduplication set that turns out to be the field that matters.

Read {{ch:as-graph}} for the static/dynamic edge split this chapter settles. Read
{{cite:greshake2023indirect}} for why durable state is a persistence boundary for untrusted content,
not just for progress.

Read {{cite:liu2024agentbench}} and {{cite:zhou2024webarena}} for the long-horizon settings where
crash exposure builds up enough for any of this to matter.
