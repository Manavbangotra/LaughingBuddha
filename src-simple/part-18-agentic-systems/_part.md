---
id: part-18-intro
status: final
---

## What this part is for

{{part:17}} built one agent. An *agent* is a language model that runs in a loop: it reads
the situation, picks an action such as calling a tool, sees the result, and goes again. This
part asks what happens when you build several agents and make them work together. It is the
part of the book with the widest gap between what the architecture diagrams promise and what
the measurements actually show.

**The danger here is that multi-agent systems are easy to draw and hard to price.**
A diagram with a planner, three workers and a critic looks more capable than a diagram with
one box. Whether it really *is* more capable depends on numbers almost nobody collects. These
are: *error correlation* (do the agents make the same mistakes?), *handoff cost* (what is lost
each time one agent passes work to another?), *verifier detection rate* (how often does the
checker catch a real error?), and *tool reversibility* (can an action be undone?).

> **The rule adopted for this part: every architecture is compared at equal cost,
> against one agent.** Not against a bare loop — against {{ch:as-single-agent}}'s
> properly-built single agent, which completes $89.6\%$ of a task the bare loop
> completes $6.8\%$ of. Most published multi-agent comparisons use the wrong
> baseline, and the difference is the entire result.

In plain words: if you compare your fancy team of agents against a weak, careless single
agent, the team will always look good. That is like a football club bragging that it beat a
school side. The fair test is against a well-built single agent that costs the same. The
numbers above show how big the gap is: the good single agent finishes 89.6% of the task,
while the bare loop finishes only 6.8%.

## The organising idea

**A second agent buys exactly one thing: decorrelation.** *Decorrelation* means making
the agents' mistakes independent of each other, so that when one is wrong the other is
likely to be right. Everything else a second agent seems to buy is one of two things. Either
you could get it more cheaply from one agent, or it is a cost that people mistake for a
benefit.

The table below lists each chapter, the decision it helps you make, and what actually
decides the answer.

```text
   CHAPTER                   THE DECISION IT OWNS       WHAT DECIDES IT
   ───────────────────────   ────────────────────────   ─────────────────────────
   162 single agent          the baseline               component interactions
   163 multi-agent           one agent or several       error correlation
   164 roles                 label roles or capability  what the role changes
   165 graph orchestration   graph or free loop         branch count and tail mass
   166 state machines        what survives a crash      the agent's own state
   167 long-running          how long a run may be      how fast the world moves
   168 specialization        which domains work         the domain's verifier
   169 failure modes         where the checks go        coverage, then freshness
```

The thread that runs through all of it: **the topology is not the variable.** *Topology*
here means the shape of the agent graph — which agents exist and who talks to whom. Seven of
these eight chapters found that the outcome was decided by something else. It was decided by
a property of the environment or the tooling: correlation, tail mass (how much of the
workload is rare, unusual cases), verifier detection, reversibility, or staleness rate (how
fast the facts the agent relies on go out of date). It was not decided by the shape of the
agent graph. A team that has drawn its architecture but measured none of those things has
not really made a decision at all.

**And there is a second thread. {{part:17}} also had it, and it is stronger here.** In
chapter after chapter, the more elaborate structure lost:

| Chapter | The elaborate thing | What beat it |
|---|---|---|
| {{ch:as-multi-agent}} | a debate panel | one agent with diverse tools |
| {{ch:as-roles}} | planner / worker / critic | one agent at equal cost |
| {{ch:as-graph}} | a drawn control-flow graph | a free loop, at zero tail mass |
| {{ch:as-state-machines}} | frequent checkpointing | a deduplication key |
| {{ch:as-long-running}} | pausing a hundred times | pausing twelve times, placed well |
| {{ch:as-failures}} | nine voters | five voters that disagree |

That is one finding, restated six times. **Structure that adds components adds correlated
components**, and correlated components do not add up. If five people all copy their
homework from the same friend, you do not get five independent answers — you get one answer
five times. The structures that *did* win were capability partitions (giving each agent
different powers), deduplication keys (labels that stop the same action happening twice) and
spread-out critics. All of them work by limiting what can go wrong, not by adding more
judgement.

## Ten things worth knowing before you start

**A second agent's entire value is decorrelation.** An agent whose errors are identical to
the first one's buys $-0.0$ points. One with independent errors buys $+18.8$. Now look at why
a good single agent still fails. Its leftover failure is $25\%$ capability (the model simply
cannot do the step), $72\%$ correlated (errors that repeat on retry), and $4\%$ verification
(the checker missed something). No amount of architecture touches the capability part. In
plain words: adding agents can only help with the errors that are not shared, and it can
never make the model smarter.

**Evaluate by ablation, not by addition.** *Ablation* means starting from the full system and
removing one part to see how much you lose. *Addition* means starting from nothing and adding
one part. Informative errors (error messages that tell the agent what went wrong) were worth
$+23.4$ when added to nothing, and $+43.6$ when removed from everything. So the usual
method — test one part at a time on top of a bare system — undervalues every part that only
works alongside others. Most parts are like that. This mistake leads teams to ship the bare
loop.

**A role is a prompt, and a prompt does not decorrelate anything.** Giving an agent a role
("you are the planner") only changes the instructions it reads. Three role-structured agents
scored $18.2\%$, against one agent's $35.1\%$ at equal cost. Splitting work into roles is
worth the handoffs only when the roles carry different *capabilities*. For example: a reader
that cannot act, and an actor that cannot read.

**A graph lost to a free loop at zero tail mass**, which is the graph's best case. A *graph*
here is a fixed flowchart of steps the agent must follow. A *free loop* lets the agent decide
its next step itself. Each branch decision in the graph is a chance to go wrong, and these
chances multiply like an exponent: three branches, each right $96\%$ of the time, give
$88.5\%$ before any real step even runs. The real reason to use a graph is that the control
flow becomes something people can read and review. It should be argued for on those terms,
not on reliability.

**An at-least-once execution guarantee is an at-least-once side effect guarantee.** Many
workflow engines promise to run each step "at least once" — if something crashes, they run it
again. But if the step sends an email or charges a card, running it again does that twice.
With no *idempotent* steps (steps that are safe to repeat), $33.5\%$ of runs ended with a
duplicated effect, even though nothing broke. A deduplication key takes every configuration to
$100\%$. It removes the problem completely, where checkpointing only makes it smaller.

**The durable field that matters most is the one no engine stores.** A *durable field* is a
piece of state saved to disk so it survives a crash. Leaving out the tried set (the list of
things the agent has already tried) cost $38.6$ points. Leaving out the position (which step
it was on) cost $3.3$. Engines save what *engines* need. But the tried set, the values worked
out along the way, and the exact original goal are what the *agent* needs to carry on as the
same agent it was.

**Long runs fail silently.** With recovery in place, running out of budget happened $0.0\%$
of the time at every horizon (the number of steps in a run). Yet silent drift was $94.3\%$ of
failures at horizon 10. *Drift* means the world changed under the agent and its old
assumptions became wrong. A drifted run finishes with every step marked green. Re-checking
assumptions took a 300-step run from $0.7\%$ to $76.8\%$ success, for $50\%$ more steps. That
was the best trade measured in this part.

**Place oversight by consequence, not by frequency.** Twelve pauses for human review, placed
just before irreversible steps, did as well as a hundred pauses spread evenly — at an eighth
of the delay. The reason is *habituation*: when a person is asked to approve too often, they
stop paying attention, and most of the value of frequent checks disappears. An ideal reviewer
would take every-step pausing to $97.9\%$. A real reviewer gets $36.6\%$.

**A domain's ceiling is its verifier, not its difficulty.** A *verifier* is whatever checks
the agent's work, such as running tests. How well the verifier detects errors correlates
$0.96$ with task success. Per-step difficulty correlates only $0.71$. (A correlation of 1
would be a perfect match.) Research has the *highest* per-step success in the table, yet it
loses to coding by thirty-five points. Why? Because coding has `pytest`, a tool that checks
code automatically, and research has nothing like it for checking whether sources agree.

**Nine agents that share a cause are worth about one.** A majority vote of nine agents turned
$85\%$ accuracy into $99.4\%$ when their errors were independent, but only $86.2\%$ when they
were correlated. At the same time, the chance of *all* agents failing together rose from
$0.01\%$ to $9.53\%$. That shared-failure tail is exactly what the simple $r^k$ calculation
hides — and, oddly, that same calculation is also too pessimistic about your pipeline overall.

## What this part deliberately does not cover

**Tool protocols and discovery.** That is {{part:19}}. This part assumes the agents already
have tools. How those tools are published, versioned and found across organisations is the
subject of MCP (the Model Context Protocol).

**Training or fine-tuning for coordination.** The models are taken as given here.
{{ch:as-specialized}} admits that each domain's habits and conventions are a real property of
the model. It then sets them aside, because they do not explain why some domains do better
than others.

**Analogies to human teams.** This is left out on purpose. A human team benefits from roles
because people really do have different knowledge and really do make independent judgements.
That is exactly the property {{ch:as-roles}} finds missing when the "roles" are just
different prompts on one model. The human-team analogy is the source of most of the bad
architecture in this field.

**Serving economics.** That is {{part:15}}'s subject. Note only this: multi-agent systems are
the worst kind of request to serve. They make many decodes one after another, each with a
growing cache (the model's working memory of the conversation so far), and then multiply all
of that by the number of agents.

## How to read it

{{ch:as-single-agent}} is not optional. It is the baseline every other chapter measures
against. If you read the rest without it, you will make the same mistake the published
research makes — comparing an elaborate system to a bad simple one.

{{ch:as-multi-agent}}, {{ch:as-roles}} and {{ch:as-failures}} are one argument in three
parts, and the third explains how the first two work. {{ch:as-multi-agent}} found that
decorrelation is cheap to buy. {{ch:as-failures}} explains why: the effective number of
independent agents, $k_{\text{eff}}$, grows in a straight line as correlation falls (it is
linear in $1-\rho$), but hardly grows at all as you add agents (it is flat in $k$). In plain
words: making agents disagree helps far more than adding more of them. If you read nothing
else in this part, read those three together.

{{ch:as-graph}} and {{ch:as-state-machines}} are the structural pair. The first covers what a
graph gains and gives up. The second covers what has to survive a crash. They share one
observation: a state machine is a graph whose edges can be checked. So the cost of branch
decisions disappears, but the system gives up completely on the rare unusual cases (the
tail).

{{ch:as-long-running}} and {{ch:as-specialized}} are the environment chapters. Both find the
same shape: something outside the agent sets the ceiling — the staleness rate in one, the
verifier in the other.

> **One thing to notice on a second reading**: {{ch:as-state-machines}} finds a
> deduplication key beating more checkpoints, {{ch:as-long-running}} finds placed
> gates beating frequent ones, {{ch:as-failures}} finds spread critics beating
> concentrated ones, and {{ch:as-specialized}} finds staging beating caution.
> **All four are the same finding**: bounding where a failure can reach beats
> reducing how often it occurs. {{part:17}} closed on the single-agent version of
> that sentence; this part is what it looks like across a system.

In plain words: it is better to make sure a mistake can only do limited damage than to try
hard to make mistakes rarer. A fuse in your house does not stop faults from happening. It
stops one fault from burning the whole house down.
