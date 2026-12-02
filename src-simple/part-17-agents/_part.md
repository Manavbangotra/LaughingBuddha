---
id: part-17-intro
status: final
---

## What this part is for

{{part:16}} taught a model to reason. This part is about letting it *act*: call tools,
change things in the world, and decide what to do next. It is also the part of the
book where the gap between what is advertised and what is actually measured is
widest.

**The danger here is that "agent" is a product category, and most of what has been
written about it is framework documentation.** A *framework* is a software library
that helps you build agents, and new ones appear every few months. A part built
around frameworks would be out of date before it was even printed. So this part is
built around one idea that does not go out of date: *who chooses the next action*.
That idea will still be true after the next release.

> **The rule this part follows: every recommendation comes with a price, and the
> thing you compare against is always the simplest option.** That means retrying
> blindly, giving every task the same budget, or having no check at all. In several
> chapters here, the clever fix lost to the simple one. Those are the pages worth
> reading twice.

## The organising idea

**An agent is a control loop with a stochastic policy and no guarantee of
termination.** In plain words: an agent runs in a loop. At each step, a model picks
the next action. That choice is *stochastic* — it involves chance, so the same
situation can lead to different actions. And nothing promises that the loop will
ever stop. Everything that lasts in this part follows from that one sentence.

```text
   CHAPTER                   THE DECISION IT OWNS       WHAT DECIDES IT
   ───────────────────────   ────────────────────────   ─────────────────────────
   153 (the definition)      agent or workflow          your tail mass
   154 tool calling          which tool, what arguments tool DISTINCTNESS
   155 the loop              when to stop               the false-stop rate
   156 reason and act        plan or interleave         observation informativeness
   157 planning              plan or checkpoint         which loss dominates
   158 memory                context, pad, or store     which dependency you have
   159 recovery              retry, resume, or diagnose where it failed
   160 termination           who ends the run           reviewer attention
   161 security              what it may reach          the capability union
```

The thread running through all of it: **almost every question in this part turns
out to be a measurement of your environment, not a choice about your
architecture.** You do not decide these things by picking a clever design. You
decide them by measuring something about the tasks you actually face. The things to
measure are tail mass, informativeness, drift, dependency distance, feedback
quality, reviewer load and the capability union. Each chapter explains its own
number. Nine chapters, nine numbers. A team that has measured none of them is
choosing by taste.

**There is a second thread too, and nobody planned it.** Chapter after chapter, the
naive starting point beat the carefully designed improvement:

| Chapter | The sophisticated thing | What beat it |
|---|---|---|
| {{ch:ag-loop}} | tuning action accuracy | fixing the stopping threshold |
| {{ch:ag-planning}} | a better plan | a checkpoint |
| {{ch:ag-recovery}} | self-assessment | retrying blindly |
| {{ch:ag-termination}} | difficulty-aware budgets | a shared pool with no model |
| {{ch:ag-security}} | an injection detector | removing the capability |

This is not a strange accident that only happens with agents. It happens whenever
you put a new component between a decision and what would have happened by default.
**An unreliable signal that GATES is worse than no signal at all.** A *gate* is a
check that can block an action. If the check is unreliable, it sometimes blocks the
right action, and you lose the default behaviour that would have worked. That one
sentence explains four of the five rows in the table.

## Ten things worth knowing before you start

**An agent is a workflow whose control flow the model writes.** A *workflow* is a
fixed program: you, the developer, decide the order of the steps. In an agent, the
model decides the order as it goes. This is a yes-or-no difference, not a sliding
scale, and it changes how you argue that the system is correct.
{{ch:ag-what-is-an-agent}} counts $531{,}441$ possible execution paths when the agent
can take 12 steps. 500 tests cover only $0.09\%$ of them. For a workflow, you argue
correctness by *coverage*: you test every path. For an agent you cannot, so the
argument has to be *statistical* — about which paths happen most often. Ten paths
out of $6{,}561$ covered $85.4\%$ of real runs.

**And choosing between them is a matter of arithmetic.** The agent beat a
six-branch router on success rate once *tail mass* reached about $20\%$. A *router*
is a workflow that sorts each task into one of a few fixed branches. *Tail mass* is
the share of tasks that do not fit any of those branches. But the agent never beat
the router on success per model call. The number that decides it is how much a
failed task costs you, divided by how much one model call costs.

**The number of tools hardly matters; overlap between tools does.** The model chose
the right tool $100.0\%$ of the time with four tools, and still $100.0\%$ with
$128$. That is because tools with clearly different descriptions sit far apart from
each other, like houses spread across a huge field. Put the same $128$ tools into
two families of look-alikes and selection fell to $67.1\%$.

**The error message is the cheapest way to improve tool choice in the whole
book.** With three retries against a vague error, success rose by just $0.9$ points.
With an error that named the wrong field and listed the valid values, it rose by
$16.1$. **A badly designed tool with good error messages beat a well designed tool
with bad error messages — and it made fewer calls.**

**A loop with slack is not a chain.** *Slack* here means spare steps: the agent can
try again if an action fails. Imagine the agent always knows exactly when it is
finished. Then an agent whose actions work $75\%$ of the time and one whose actions
work $99\%$ of the time both finished $100\%$ of tasks. They only differed in how
many steps they took. Retries turn reliability into cost, so
{{eq:chain-accuracy-compounds}} — the rule that errors multiply along a chain — no
longer decides success. Instead, success depends on the *stopping classifier*, the
part that decides "I am done". Cutting false stops from $5\% \to 1\%$ gained $+19.6$
points. Raising action accuracy from $90\%$ to $99\%$ gained only $+2.4$.

**A loop is a fixed point, not a malfunction.** A naive agent spent $35\%$ of its
budget running actions again that had already failed. This happens because after a
failure, the context the model sees has barely changed, so it makes the same
choice. Think of someone who keeps pushing a door marked "pull". Simply refusing to
repeat a failed action did better than upgrading the model from $82\%$ to $96\%$
accuracy. It took fifteen lines of code.

**Whether to plan first or to plan as you go does not depend on task length.**
Both approaches have a success rate of the form "a per-step number raised to the
power $k$", where k is the number of steps. When you compare them, $k$ cancels
out. So "how complex is the task" drops out of the decision entirely. What matters
is how often an observation tells you something you could not have predicted. And
replanning only when something surprising happens beat both pure strategies at
every level.

**Checkpoints are the biggest lever in the whole part.** A *checkpoint* is a point
where the work so far is checked before moving on. Cutting a 12-step task into six
checked segments took the same agent from $48.7\%$ to $97.5\%$ success. The reason:
the exponent that controls failure changes from the length of the whole task to the
length of one segment. This beat a five-point improvement in the model. But adding
checkpoints without raising the step budget took completion to **zero**.

**Giving the model a longer context window made it worse at recalling recent
facts** — from $21.0\%$ down to $10.5\%$. The *context window* is the text the model
can see at once. Making it longer dilutes everything in it, including the recent
facts. Three different mechanisms are all called "memory", and you cannot swap one
for another. In every row of the experiment, the right one with a small context beat
the wrong one with a large context.

**Asking a human to confirm everything is close to confirming nothing.** Three
reviewers checking three thousand actions a day caught only $2.2\%$ of the harmful
ones. That is seventy-five hours of human time to prevent $3\%$ of the harm — while
leaving an audit trail that says all those actions were reviewed. With a fixed
amount of reviewer time, harm prevented per human hour ranged from $0.07$ to
$34.52$. The only thing that changed was how actions were chosen for review.

## What this part deliberately does not cover

**Multi-agent systems.** These are in {{part:18}}. This part stops at one agent. It
does recommend one pattern with more than one agent — the reader/actor split in
{{ch:ag-security}} — but for a security reason, not as a way to coordinate work.

**Tool protocols and ecosystems.** These are in {{part:19}}. {{ch:ag-tool-calling}}
is about what makes a tool easy for a model to call correctly, not about how tools
are published or found.

**Training agents.** This is covered by {{part:9}}'s alignment material and by
{{ch:rsn-supervision}}. This part takes the model as it is.

**Serving economics.** This is {{part:15}}'s topic, and its results are used here
without being worked out again. An agent loop makes many model calls one after
another, each with a growing cache of earlier text. That is the most expensive kind
of request there is.

## How to read it

{{ch:ag-what-is-an-agent}} and {{ch:ag-loop}} are the foundation.
{{eq:chain-accuracy-compounds}} comes in from {{part:16}}. Then
{{eq:loop-is-not-a-chain}} explains where it stops applying. This is one of the few
places in the book where a rule from an earlier part is given a clear limit.

{{ch:ag-tool-calling}} is the reliability chapter, and its results feed everything
after it. The finding about error messages comes back in {{ch:ag-loop}} as a way to
break loops, and in {{ch:ag-recovery}} as the diagnosis term.

{{ch:ag-react}}, {{ch:ag-planning}} and {{ch:ag-memory}} look at the same question
from three angles: what should the agent carry forward, and in what form? Read them
together.

{{ch:ag-recovery}}, {{ch:ag-termination}} and {{ch:ag-security}} are the control
chapters. They share one structure: a decision, a signal that might help with it,
and the finding that a weak signal wired to a gate is worse than no signal.

> **One thing to notice on a second reading**: {{ch:ag-planning}} finds that
> checkpoints are worth more than plan quality. {{ch:ag-recovery}} finds that
> finding *where* a failure happened is worth thirteen times more than working out
> *why*. {{ch:ag-security}} finds that splitting up what each part can do is worth
> more than any detector. **All three are the same finding**: structure that limits
> what can go wrong beats effort spent making it less likely. Think of a seatbelt
> versus trying harder to drive well. That is the idea from {{part:17}} you can most
> easily use elsewhere, and no single chapter says it on its own.
