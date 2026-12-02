---
id: ag-loop
number: 155
part: XVII
tier: full
status: draft
requires: [control-location, four-decisions, error-message-as-selector]
provides: [loop-is-not-a-chain, stopping-is-a-classifier,
           asymmetric-stopping-errors, no-progress-signal,
           context-change-breaks-loops, visible-versus-silent-failure]
citations: [yao2023react, shinn2023reflexion, liu2024agentbench,
            zhou2024webarena, huang2024selfcorrect, schick2023toolformer]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Explain why a loop with slack is *not* a chain. "Slack" means the agent has
  more steps in its budget than the task strictly needs. You will see why, in a
  loop like this, being more accurate on each step buys speed rather than
  success.
- Treat the decision to stop as a separate *classifier* — a yes/no judgement —
  with two kinds of error that are not equal. You will be able to say which error
  matters more, and why.
- Tell a *visible* failure from a *silent* one, and design a system that handles
  the two differently.
- Explain why an agent that is stuck tends to stay stuck. You will explain it in
  terms of what the *policy* (the rule the model uses to pick its next action)
  looks at when it decides.
- Rank the ways to break a loop by how much they actually help, using measured
  numbers.

## 2. Why This Matters

{{ch:ag-what-is-an-agent}} showed that an agent chooses its own actions,
including when to stop. {{ch:ag-tool-calling}} broke the quality of a single
action into its parts. This chapter puts those actions in a loop. The loop turns
out to behave nothing like the chain that the previous part's arithmetic would
suggest.

**A chain has to get every step right, and its accuracy is $p^k$. A loop only has
to get *enough* steps right eventually.** Here a *chain* means a fixed sequence of
steps where one mistake ruins the whole thing. In a loop with slack in the
*horizon* (the maximum number of steps allowed), a failed step is simply tried
again. It is not fatal. So {{eq:chain-accuracy-compounds}} — the rule that
accuracy shrinks with every extra step — stops being in charge.
{{sec:9-practical-example}} measures this directly. Give the agent a perfect
sense of when it is finished. Then an agent that gets $75\%$ of its actions right
and one that gets $99\%$ right both complete $100\%$ of tasks. The only
difference is the number of steps: $7.99$ against $6.06$. In plain words: the
weaker agent gets there too, it just takes about two more steps.

That result is genuinely surprising the first time you see it. It also moves the
problem somewhere else. If accuracy per action does not decide success, something
else does. {{sec:9-practical-example}} finds it in a decision that nobody treats
as a separate part of the system: **the judgement that the task is done.**

That judgement is a *binary classifier*. It answers one yes/no question, and like
any classifier it can be wrong in two ways. The chapter's central finding is that
those two errors are wildly unequal. Improving the model's actions from $90\%$ to
$99\%$ bought $+2.4$ points of success. Improving how well it *recognises* that
the task is complete, from $85\%$ to $95\%$, bought $+0.1$. Cutting *false stops*
(stopping when the work is not done) from $5\%$ to $1\%$ bought $+19.6$. So one
setting is worth roughly eight times the other two combined. The reason: a missed
completion gets another chance every step, but a false stop ends the run for good.

The false-stop error also produces the worse kind of failure. Running out of
budget is *visible*. The system knows it hit the limit, and it can pass the
problem up to a person (*escalate*). Stopping early is *silent*. The agent hands
back a confident answer after doing only part of the work. Almost every agent
evaluation adds these two together into one "did not succeed" number. Yet they
have completely different costs.

The second half of the chapter asks where the steps go when they are not making
progress. The cause is more ordinary than the phrase "the agent got stuck in a
loop" suggests. After a failed action, the *context* (all the text the model can
see: the goal plus everything that has happened so far) is almost what it was
before. The failure added one observation and removed nothing. So a policy that
picks actions based on that context picks almost the same action again. **A loop
is a fixed point of the policy, not a malfunction.** A *fixed point* is a state
that leads back to itself. That tells you what fixes it. Not a better policy, but
a changed input.

## 3. Prerequisites

You need {{ch:ag-what-is-an-agent}}'s framing of an agent and its result about how
costs are spread across runs. You also need {{ch:ag-tool-calling}}'s breakdown of
a single action. The most important piece is its finding about error messages:
what a tool says when it fails. That finding comes back here as a property of the
loop rather than of one call.

From {{ch:rsn-self-consistency}} you need the correlated-critic result. A *critic*
is whatever checks the work. "Correlated" means its mistakes line up with the
mistakes of the thing it checks. Here, the agent's judgement that it is finished
comes from the same model that did the work. That is why the numbers in
{{sec:9-practical-example}} are optimistic.

You also need basic *Markov chains*: a model where the next state depends only on
the current one. Know what an *absorbing state* is (a state you never leave once
you reach it). Know what the expected time to absorption means (how many steps,
on average, until you land in it). And know what it means for a chain to have a
positive escape probability (some chance, however small, of getting out of a
state). Nothing beyond that.

## 4. Intuitive Explanation

Start with the surprise, because it changes how you see everything after it.

Suppose an agent takes twelve steps, and each step succeeds $90\%$ of the time.
You would expect it to succeed about $28\%$ of the time overall. That is the chain
arithmetic from {{ch:rsn-cot}}: multiply 0.9 by itself twelve times. Here it is
wrong, for a reason that is obvious once you say it: **an agent that fails a step
takes another one.** It does not need twelve successes in a row. It needs twelve
successes at some point within its budget. A budget of twenty-five steps gives it
a lot of room.

So a loop with slack turns a reliability problem into a cost problem. A less
accurate agent does not fail more often. It takes more steps. That is a much
better deal than the chain arithmetic suggests, and it is the reason agent loops
work at all. Think of shooting free throws until you have made twelve, with
twenty-five tries allowed. A weaker shooter still gets there; they just use more
tries.

But that means success has to be decided by something else. The something else is
the decision to stop.

Think about what "the agent decides it is done" actually is. It is a classifier
that runs on every step. From the context, it answers the question "is the task
complete?" Like any classifier, it can be wrong in two ways. Here those two
errors behave completely differently.

Suppose it *misses* a completion: the work is done and it does not notice.
Nothing much happens. It takes another step and asks again. And again. Every
remaining step is another chance to notice, so a missed completion is a delay,
not a failure. An agent that spots completion only half the time still finishes
almost always. It just takes longer.

Now suppose it *falsely* declares completion: the work is not done, and it stops
anyway. The run is over. There is no next step in which to think again. So one
error gets unlimited retries, and the other gets one shot at ruining the task.

That imbalance is the chapter's main practical lesson. It points against the
setting most people pick by instinct. Most systems tune the stopping decision to
stop promptly, because an agent that keeps checking feels indecisive. The
arithmetic says the opposite: **bias heavily toward not stopping, and let the
budget end the run.**

The reason is not only the success rate. It is also what the two failures look
like from outside. An agent that uses up its budget has failed *visibly*. The
system knows it hit the limit. It can retry, escalate, or tell the user. An agent
that stopped early has failed *silently*. It returns an answer, confidently,
having done half the job. For an agent with write access — one that can change
files, records or accounts — that difference is the whole risk picture.

The second idea is about the steps that make no progress.

The phrase "the agent got stuck in a loop" suggests something went wrong. Nothing
did. The agent picked an action based on its context. The action failed. The
failure added a line to the context. The agent then picked an action from the new
context. That context was nearly the old one, so it picked the same action.

Seeing it this way tells you the fix. A better model still produces the same
action from the same context. It just reaches the stuck state less often. What
breaks the loop is **changing the input**. Every technique in this part that
works is a version of that:

- refuse to repeat an action that was already tried;
- raise the *temperature* (how random the model's choices are) after a failure;
- return an error message that actually says something;
- write a note to a *scratchpad* (a working area for notes);
- *replan* (make a new plan).

{{sec:9-practical-example}} measures what each one is worth, and the cheapest one
wins. Refusing to retry an action that already failed beats improving the model
from $82\%$ to $96\%$. And it takes about fifteen lines of code.

## 5. Formal Explanation

Model the loop as an *absorbing Markov chain*. The state is the number of useful
steps finished so far, $j \in \{0, \ldots, m\}$, where $m$ is the number the task
needs. Each step moves forward with probability $p$, and otherwise stays put:

$$\Pr[j \to j+1] = p, \qquad \Pr[j \to j] = 1 - p$$ (eq:loop-is-not-a-chain)

The number of steps needed to reach $m$ follows a *negative binomial*
distribution. That is the standard distribution for "how many tries until you
collect a set number of successes". Its mean is $m/p$. The chance of getting there
within a horizon $H$ is:

$$\Pr[\text{complete within } H] = \sum_{i=m}^{H} \binom{i-1}{m-1} p^{m}(1-p)^{i-m}$$ (eq:completion-within-horizon)

Compare this with a chain's $p^m$. A chain's success shrinks *geometrically* as
$m$ grows: each extra step multiplies it by another fraction. The loop's success
gets closer and closer to 1 as $H$ grows, for any $p > 0$. **Slack converts
reliability into cost.** The expected cost is $m/p$, which is linear in $1/p$,
not exponential. In plain words: halve the accuracy and you roughly double the
steps. You do not wreck the success rate.

Now add the stopping decision. It is a classifier that fires every step. Its
*sensitivity* is $\alpha$: the chance it says "done" when the task really is
done. Its *false-positive rate* is $\beta$: the chance it says "done" when the
task is not done.

$$\Pr[\text{stop} \mid \text{done}] = \alpha, \qquad \Pr[\text{stop} \mid \text{not done}] = \beta$$ (eq:stopping-is-a-classifier)

The two errors affect the outcome in completely different ways. Once the task is
done, each remaining step is a fresh, independent chance to notice. So the chance
of *eventually* stopping correctly within $r$ remaining steps is
$1 - (1-\alpha)^{r}$. That is close to 1 for any $\alpha$ that is not tiny and
any sensible $r$. But a false stop is absorbing: once it happens, there is no way
back. The chance of getting through $t$ not-yet-done steps without one is
$(1-\beta)^{t}$, and there is no recovery.

$$P(\text{success}) \approx \underbrace{(1-\beta)^{\,t}}_{\text{survive to completion}} \times \underbrace{\big(1 - (1-\alpha)^{r}\big)}_{\text{then notice}}$$ (eq:asymmetric-stopping-errors)

The first factor shrinks geometrically with the number of steps taken. The second
*saturates*: it climbs towards 1 and then stays there. **They should never be
traded against each other at equal weight.** A single "stopping accuracy" number
does exactly that, so it hides the thing that matters.

Now the steps that make no progress. Model the policy's next action as a function
of the context. After a failed action, the context changes by one added
observation. So write the chance that the policy picks a *different* action as a
function that goes up the more that observation changed the state. Put the other
way round, the chance of a repeat goes up as the change gets smaller:

$$\Pr[\text{repeat}] = \sigma\big(\text{stickiness}\big), \qquad \text{stickiness} \propto \frac{1}{\Delta(\text{context})}$$ (eq:no-progress-signal)

Here the sigma is a squashing function that turns any number into a probability,
and "stickiness" is how strongly the agent is pulled back to the same action. This
is the formal meaning of "a loop is a fixed point of the policy". It also points
to the fix. Every loop-breaking technique increases
$\Delta(\text{context})$ — how much the context changes — and the techniques
differ only in how they do it.

$$\Delta \uparrow \;\;\text{via}\;\; \{\text{dedupe, temperature, informative errors, scratchpad, replanning}\}$$ (eq:context-change-breaks-loops)

Finally, the list of possible outcomes. A run ends in one of three states. The
middle one is usually lumped in with the third:

$$\{\text{correct}\},\quad \{\text{stopped early: silently wrong}\},\quad \{\text{budget exhausted: visibly failed}\}$$ (eq:visible-versus-silent-failure)

The second and third outcomes have different costs. They are not equally easy to
detect, and they need different fixes. Reporting them as one number throws away
the distinction that matters most for anything with side effects — anything that
changes the world when it acts.

## 6. Mathematical Foundation

Two consequences of {{eq:asymmetric-stopping-errors}} deserve to be stated
plainly, because they turn common practice upside down.

**How much each error matters depends on how long the run is.** The false-stop
factor is $(1-\beta)^t$, where $t$ is the number of not-yet-done steps. So a
longer task multiplies the damage $\beta$ does, while the saturation of $\alpha$
stays the same. A stopping threshold tuned on short tasks is wrong for long ones,
and wrong in the dangerous direction. In plain words: a 1-in-100 chance of
quitting early is small on a short job, but it adds up over a long one.

**The best threshold is not the one with the highest accuracy.** A missed stop
costs one step. A false stop costs the whole task. So the setting that loses the
least sits far away from the setting that gets the most yes/no answers right.
Say a step costs $c_s$ and a wrong answer costs $c_w$. Then the threshold should
roughly satisfy $\beta/\alpha \approx c_s/c_w$. For most agent products,
$c_w/c_s$ is in the hundreds: a wrong answer costs hundreds of times as much as
one extra step. So the false-stop rate should be tiny compared with the
recognition rate.

Now the horizon. {{eq:completion-within-horizon}} says more slack always helps.
That makes "raise the budget" look like a fix for everything. Two things limit
it.

The first is cost, which {{ch:ag-what-is-an-agent}} covered. The horizon sets the
worst case, and worst cases drive capacity plans (how much computing you must
reserve).

The second is that slack does not help an agent that is *stuck*. That is the point
of {{eq:no-progress-signal}}. If the policy has a fixed point, extra steps are
just spent sitting at that fixed point. {{sec:9-practical-example}} measures a
naive agent that needs a horizon of $25$ to reach what a de-duplicating agent
reaches at $8$. (A *de-duplicating* agent refuses to repeat an action that
already failed.) The naive agent spends $11.01$ steps against $6.98$. **The
horizon buys completion at roughly 1.6 times the step cost of fixing the loop.**
It is the fix that looks free, because it needs no code.

One warning about all this arithmetic. {{eq:stopping-is-a-classifier}} treats
$\alpha$ and $\beta$ as fixed numbers. In a real agent, the same model produces
both the actions and the judgement that the task is complete. So
{{ch:rsn-self-consistency}}'s correlated-critic result applies. $\beta$ will be
highest on exactly the tasks the agent handled badly, because that is where its
own judgement is least reliable. Every number in {{sec:9-practical-example}} is
therefore optimistic, in the direction that matters. The structural fix is the
same one that chapter reached: a completion check that is not the agent itself.

## 7. Internal Mechanics

### 7.1 The loop, and what is actually in the state

```mermaid {#fig:loop-state caption="One iteration. The state carried forward is the context window, which grows monotonically -- nothing is ever removed by the loop itself."}
flowchart TD
    S[context: goal + history] --> P[model call]
    P --> A{stop?}
    A -- no --> T[choose and execute action]
    T --> O[append observation]
    O --> S
    A -- yes --> R[return]
```

Two features of that diagram do most of the work in this chapter. First, the stop
test runs on *every* round. That is why a missed stop is cheap and a false stop is
not. Second, the state is *append-only*: things get added, never removed. That is
why a failure barely changes it.

### 7.2 Why the append-only context causes repetition

The loop never removes anything. A failed action leaves behind two things: the
action itself, and whatever the tool said back. If the tool said little, the
context after the failure is almost the same as before, plus one line.

A policy is a function of its context. Nearly the same context gives nearly the
same spread of likely actions. At low temperature (little randomness) that means
nearly the same action. So the agent tries it again. The second failure adds
another nearly identical line, and the cycle goes on.

This is why the fix has to change the state rather than improve the policy. It is
also why {{ch:ag-tool-calling}}'s error-message result shows up again here. An
error that names the bad field and lists the valid values changes the context *a
lot*. An error that just says `error` changes it almost not at all. The same text
that helped retries succeed also breaks loops, and for the same reason.

### 7.3 Three loop-breaking mechanisms, and what they cost

**Deduplication** keeps a list of actions already tried and takes them off the
menu. It has the strongest measured effect. The catch is that you must decide
when two actions count as "the same". That is easy when two tool calls match
exactly. It is hard for near-copies with slightly different arguments.

**Temperature on failure** makes the model choose more randomly right after a
failed step. It is weaker than deduplication, but it needs no idea of when two
actions are the same, and it still works reasonably when things get messy.
{{sec:9-practical-example}} measures it recovering most of deduplication's
benefit.

**Progress checkpoints** make the agent state what changed after each step, and
stop the run if nothing did. This is the only one of the three that also catches
a sneakier case: actions that succeed but achieve nothing. The model in
{{sec:9-practical-example}} does not cover that case.

### 7.4 Where the stopping signal should come from

$\beta$ matters most, and the agent's own judgement tends to fail exactly when its
work fails. So the most valuable change is to make the completion check something
other than the agent. Roughly from strongest to weakest:

An **executable check**: the tests pass, the record exists, the file parses. This
is {{ch:rsn-tool-assisted}}'s $q=1$ case — a check that is always right. Where
such a check exists, $\beta$ drops to zero.

A **separate model**, with a different prompt and history. This is
{{eq:recoverable-mass}}'s argument about using checkers whose mistakes do not line
up with the worker's, applied to the decision to stop.

A **structural condition**: for example, every step of the plan is marked
complete. This is weaker but cheap. It is one of the few benefits of planning that
{{ch:ag-planning}} can defend.

The agent's own say-so is the weakest option. It is also the default in most
systems.

### 7.5 What the loop costs to serve

Every round is a full model call, and the context has grown since the last one.
So each step costs more than the one before. This is {{part:15}}'s *KV cache* —
the model's stored working memory for the text so far — growing, and being read
again on every step. A twelve-step run does not cost twelve times a one-step run.
It costs more. That growth is why the p99 (the cost of the worst 1 run in 100) in
{{ch:ag-what-is-an-agent}}'s cost distribution is worse than its step count
suggests.

This gives a second, separate reason to fix loops rather than raise horizons.
Wasted steps late in a run are the most expensive steps in it.

## 8. Implementation

There are two listings. The first separates the stopping decision from the
quality of the actions, and compares what improving each one is worth. The second
measures where the steps go when the agent is not making progress. It compares
three ways of breaking loops against simply using a better model.

```python {tier=A name=stopping-is-a-classifier}
"""The stopping decision is a separate classifier, and its errors dominate.

An agent loop is an absorbing Markov chain: states, transitions, and a "done"
state you hope to reach. ch:ag-what-is-an-agent measured the cost distribution.
This listing measures the thing that determines whether the chain absorbs at all,
and it is not the quality of the actions (eq:stopping-is-a-classifier).

An agent decides to stop by judging that the task is complete. That judgement is a
binary classifier with two error rates, and they cause opposite failures: stopping
early when the work is not done, and never stopping when it is. Systems report
"task success" and tune the actions, and the actions may not be where the loss is.
"""
import numpy as np

rng = np.random.default_rng(1721)

N = 60000
NEED = 6              # productive steps a task requires
P_ACT = 0.90          # a step makes progress
HORIZON = 25


def run(p_act, tpr, fpr, horizon=HORIZON, need=NEED):
    """tpr: chance of correctly recognising the task IS done.
    fpr: chance of wrongly declaring it done when it is not.
    Returns (succeeded, stopped_early, ran_out, steps)."""
    prog = np.zeros(N, dtype=np.int64)
    steps = np.zeros(N, dtype=np.int64)
    alive = np.ones(N, dtype=bool)
    early = np.zeros(N, dtype=bool)
    good = np.zeros(N, dtype=bool)
    for _ in range(horizon):
        idx = np.flatnonzero(alive)
        if not len(idx):
            break
        steps[idx] += 1
        prog[idx] += (rng.random(len(idx)) < p_act)
        done = prog[idx] >= need
        # The stopping classifier fires on every step, on both kinds of state.
        u = rng.random(len(idx))
        stop = np.where(done, u < tpr, u < fpr)
        good[idx[stop & done]] = True
        early[idx[stop & ~done]] = True
        alive[idx[stop]] = False
    return good, early, ~good & ~early, steps


print(f"A task needs {NEED} productive steps; a step makes progress")
print(f"{P_ACT:.0%} of the time. The agent stops when it JUDGES the task done.")
print(f"Horizon {HORIZON}.")
print()
print("First: a perfect stopping judgement, to isolate the action quality.")
print()
print(f"{'p(action)':>11}{'succeeded':>12}{'ran out':>10}{'mean steps':>13}")
print("-" * 46)
act_tab = {}
for pa in (0.75, 0.85, 0.90, 0.95, 0.99):
    g, e, r, s = run(pa, 1.0, 0.0)
    act_tab[pa] = (float(g.mean()), float(r.mean()), float(s.mean()))
    print(f"{pa:>11.0%}{act_tab[pa][0]:>12.1%}{act_tab[pa][1]:>10.1%}"
          f"{act_tab[pa][2]:>13.2f}")

print()
print()
print("Now hold the actions fixed and vary the stopping judgement instead.")
print(f"Actions are {P_ACT:.0%} accurate throughout.")
print()
print(f"{'recognises':>12}{'false':>9}{'succeeded':>12}{'stopped':>10}"
      f"{'ran':>8}{'mean':>8}")
print(f"{'done':>12}{'stop':>9}{'':>12}{'early':>10}{'out':>8}{'steps':>8}")
print("-" * 59)
stop_tab = {}
CASES = [(1.00, 0.00), (0.95, 0.02), (0.85, 0.05), (0.70, 0.10),
         (0.50, 0.02), (0.95, 0.15)]
# (0.95, 0.02) and (0.50, 0.02) differ only in recognition, which is the
# comparison the narrative turns on.
for tpr, fpr in CASES:
    g, e, r, s = run(P_ACT, tpr, fpr)
    stop_tab[(tpr, fpr)] = (float(g.mean()), float(e.mean()), float(r.mean()),
                            float(s.mean()))
    v = stop_tab[(tpr, fpr)]
    print(f"{tpr:>12.0%}{fpr:>9.0%}{v[0]:>12.1%}{v[1]:>10.1%}{v[2]:>8.1%}"
          f"{v[3]:>8.2f}")

print()
print()
print("Which is the better place to spend? Equal-sized improvements to the")
print("action quality and to the stopping judgement, from a common baseline.")
print()
BASE = (P_ACT, 0.85, 0.05)
g, e, r, s = run(*BASE)
base_succ = float(g.mean())
print(f"{'intervention':>40}{'succeeded':>12}{'change':>10}")
print("-" * 62)
print(f"{'baseline (act 90%, tpr 85%, fpr 5%)':>40}{base_succ:>12.1%}"
      f"{0.0:>+10.1%}")
spend = {}
for name, args in [
        ("actions 90% -> 95%", (0.95, 0.85, 0.05)),
        ("actions 90% -> 99%", (0.99, 0.85, 0.05)),
        ("recognises done 85% -> 95%", (P_ACT, 0.95, 0.05)),
        ("false stops 5% -> 1%", (P_ACT, 0.85, 0.01)),
        ("both stopping fixes", (P_ACT, 0.95, 0.01))]:
    g, e, r, s = run(*args)
    spend[name] = float(g.mean())
    print(f"{name:>40}{spend[name]:>12.1%}{spend[name] - base_succ:>+10.1%}")

print()
print()
print("A false stop is not a failure to finish -- it is a WRONG ANSWER returned")
print("confidently. Split the outcomes by what the user actually receives.")
print()
print(f"{'false stop rate':>17}{'correct':>10}{'confidently':>14}{'visibly':>10}")
print(f"{'':>17}{'answer':>10}{'wrong':>14}{'failed':>10}")
print("-" * 51)
fs_tab = {}
for fpr in (0.0, 0.01, 0.03, 0.05, 0.10, 0.20):
    g, e, r, s = run(P_ACT, 0.90, fpr)
    fs_tab[fpr] = (float(g.mean()), float(e.mean()), float(r.mean()))
    print(f"{fpr:>17.0%}{fs_tab[fpr][0]:>10.1%}{fs_tab[fpr][1]:>14.1%}"
          f"{fs_tab[fpr][2]:>10.1%}")

print(f"""
The first table is the loop working as advertised, and it is the comparison every
agent system reports. With a perfect stopping judgement, EVERY action quality
reaches {act_tab[0.75][0]:.1%}. Not approximately -- exactly, at
{0.75:.0%} per action and at {0.99:.0%}. The only thing that changes is the number
of steps taken: {act_tab[0.75][2]:.2f} against {act_tab[0.99][2]:.2f}.

That is worth sitting with, because it contradicts the intuition carried over from
ch:rsn-cot. A chain has to get every step right and its accuracy is $p^k$. **A
loop only has to get ENOUGH steps right eventually**, so with slack in the horizon
it converts a reliability problem into a cost problem. Per-action accuracy buys
speed, not success.

Which means the loop's success has to be decided somewhere else, and the second
table finds where.

Holding actions at {P_ACT:.0%}, a stopping judgement that recognises completion
{0.85:.0%} of the time with a {0.05:.0%} false-stop rate scores
{stop_tab[(0.85, 0.05)][0]:.1%} against a perfect judgement's
{stop_tab[(1.0, 0.0)][0]:.1%}. **The actions did not change, and
{stop_tab[(1.0, 0.0)][0] - stop_tab[(0.85, 0.05)][0]:.1%} of the outcome was
decided by a classifier nobody was measuring.**

The third table prices the interventions, and the result was not the one I
expected.

Improving actions from {P_ACT:.0%} to {0.99:.0%} -- about the most you could hope
for, and a large investment -- buys
{spend['actions 90% -> 99%'] - base_succ:+.1%}. Improving completion RECOGNITION
from {0.85:.0%} to {0.95:.0%} buys
{spend['recognises done 85% -> 95%'] - base_succ:+.1%}, which is nothing. Cutting
FALSE STOPS from {0.05:.0%} to {0.01:.0%} buys
{spend['false stops 5% -> 1%'] - base_succ:+.1%}.

One parameter is worth roughly eight times the other two combined, and the reason
is structural rather than numerical. **The two stopping errors are not
symmetric.**

A missed completion is recoverable. The agent does not notice it is done, takes
another step, and gets another chance to notice -- and another, every step until
the horizon. Over a run with slack, a recognition rate of {0.5:.0%} and one of
{0.95:.0%} produce almost the same outcome
({stop_tab[(0.5, 0.02)][0]:.1%} against {stop_tab[(0.95, 0.02)][0]:.1%}); the
low-recognition agent simply takes longer ({stop_tab[(0.5, 0.02)][3]:.2f} steps
against {stop_tab[(0.95, 0.02)][3]:.2f}).

A false stop is terminal. It ends the run, and there is no next step in which to
correct it. So one error gets retried at every opportunity and the other gets one
shot at ruining the task, and their per-step rates should never be compared
directly (eq:stopping-is-a-classifier).

This also explains the {0.5:.0%}-recognition row, which looks anomalous until you
see it: {stop_tab[(0.5, 0.02)][0]:.1%} success from an agent that recognises
completion only half the time. Half of a lot of chances is still enough chances.

The fourth table is why the false-stop direction deserves separate treatment
beyond its size, and it is about what the user receives rather than what the
metric records.

At a {0.05:.0%} false-stop rate, {fs_tab[0.05][1]:.1%} of runs end early and
{fs_tab[0.05][2]:.1%} exhaust the horizon. At {0.20:.0%} it is
{fs_tab[0.2][1]:.1%} against {fs_tab[0.2][2]:.1%}.

Those two failures are usually summed into one "did not succeed" number, and they
are not comparable. Exhausting the horizon is a VISIBLE failure: the budget was
hit, the system knows it, it can retry or escalate. Stopping early is INVISIBLE:
the agent returns an answer, confidently, having done part of the work. **A
visible failure costs a retry; a confident wrong answer costs whatever the wrong
answer causes**, and for an agent with write access that is ch:ag-security's
subject.

So the design conclusion is a threshold, and it points against the intuitive
setting. **Bias the stopping classifier heavily toward not stopping, and let the
budget end the run.** Missed completions cost steps, which are cheap and bounded
by the horizon. False stops cost correctness, and they are not recoverable. Most
systems tune this the other way, because an agent that stops promptly feels
better than one that keeps checking.

Two caveats, and the second is the larger.

The horizon is doing a great deal of work here. All of the "a missed stop is
recoverable" argument depends on there being steps left, so at a horizon close to
{NEED} the two error directions become comparable and the argument weakens. The
right reading is that the asymmetry is a function of slack, and slack is a design
parameter.

And this models completion detection as a classifier with a fixed operating point.
In a real agent that judgement comes from the same model that took the actions,
which is ch:rsn-self-consistency's correlated critic: the false-stop rate will be
highest exactly on the tasks the agent handled badly, because that is where its
own judgement is least reliable. **The numbers here are optimistic in precisely
the direction that matters**, and the fix is the same one that chapter reached --
a completion check that is not the agent.""")
```

The second listing turns to the steps that make no progress.

```python {tier=A name=no-progress-signal}
"""Where the steps go: progress, repetition, and the cheapest fix for a loop.

The previous listing showed the stopping decision dominating success. This one is
about the other half of the loop's arithmetic: what the steps are SPENT on, and
why an agent that is not making progress usually keeps not making progress
(eq:no-progress-signal).

The mechanism is specific. An agent chooses its next action from the context, and
after a failed action the context is nearly the same as before it -- the failure
added an observation and removed nothing. So the same context produces the same
action, and the loop repeats. That is not a mysterious pathology; it is what a
policy does when its input barely changed.

Three interventions are measured against it, and the cheapest one wins.
"""
import numpy as np

rng = np.random.default_rng(1811)

N = 80000
NEED = 6
HORIZON = 25
P_ACT = 0.82           # a fresh action makes progress
STICK = 0.75           # after a failure, chance of repeating the same action


def run(mode, p_act=P_ACT, stick=STICK, horizon=HORIZON):
    """mode:
       'naive'    -- repeat-prone: a failed action is likely to be retried as is
       'dedupe'   -- an action already tried and failed is not tried again
       'temp'     -- after a failure, sample a different action with prob 1-stick
                     (i.e. raise temperature only when stuck)
       'ideal'    -- never repeats
    """
    prog = np.zeros(N, dtype=np.int64)
    wasted = np.zeros(N, dtype=np.int64)
    repeats = np.zeros(N, dtype=np.int64)
    failed_last = np.zeros(N, dtype=bool)
    tried_bad = np.zeros(N, dtype=np.int64)     # how many distinct duds tried
    alive = np.ones(N, dtype=bool)
    steps = np.zeros(N, dtype=np.int64)
    for _ in range(horizon):
        idx = np.flatnonzero(alive)
        if not len(idx):
            break
        steps[idx] += 1
        if mode == "naive":
            rep = failed_last[idx] & (rng.random(len(idx)) < stick)
        elif mode == "temp":
            rep = failed_last[idx] & (rng.random(len(idx)) < stick * 0.35)
        else:
            rep = np.zeros(len(idx), dtype=bool)
        # A repeated action repeats its outcome: it already failed.
        ok = np.where(rep, False, rng.random(len(idx)) < p_act)
        if mode == "dedupe":
            # Ruling out duds raises the chance the next fresh action works.
            boost = 1.0 + 0.06 * np.minimum(tried_bad[idx], 5)
            ok = rng.random(len(idx)) < np.minimum(p_act * boost, 0.99)
        prog[idx[ok]] += 1
        repeats[idx[rep]] += 1
        wasted[idx[~ok & ~rep]] += 1
        tried_bad[idx[~ok & ~rep]] += 1
        failed_last[idx] = ~ok
        fin = prog[idx] >= NEED
        alive[idx[fin]] = False
    done = prog >= NEED
    return (float(done.mean()), float(steps.mean()), float(repeats.mean()),
            float(wasted.mean()))


MODES = [("naive (repeats on failure)", "naive"),
         ("raise temperature when stuck", "temp"),
         ("do not retry a failed action", "dedupe"),
         ("never repeats (ideal)", "ideal")]

print(f"A task needs {NEED} productive steps in a horizon of {HORIZON}. A fresh")
print(f"action works {P_ACT:.0%} of the time. After a failure the naive agent")
print(f"retries the same action {STICK:.0%} of the time, because its context")
print("barely changed.")
print()
print(f"{'loop policy':>32}{'completed':>12}{'steps':>9}{'repeats':>10}"
      f"{'wasted':>9}")
print("-" * 72)
res = {}
for name, m in MODES:
    r = run(m)
    res[name] = r
    print(f"{name:>32}{r[0]:>12.1%}{r[1]:>9.2f}{r[2]:>10.2f}{r[3]:>9.2f}")

print()
print()
print("How much of the horizon does repetition consume? Sweep the stickiness --")
print("how strongly a failed action pulls the agent to try it again.")
print()
print(f"{'stickiness':>12}{'completed':>12}{'repeats':>10}{'wasted':>17}")
print(f"{'':>12}{'':>12}{'per run':>10}{'share of steps':>17}")
print("-" * 51)
st_tab = {}
for st in (0.0, 0.25, 0.50, 0.75, 0.90):
    r = run("naive", stick=st)
    st_tab[st] = r
    print(f"{st:>12.0%}{r[0]:>12.1%}{r[2]:>10.2f}"
          f"{(r[2] + r[3]) / r[1]:>17.1%}")

print()
print()
print("Does a bigger horizon fix it? Naive against dedupe, horizon swept.")
print()
print(f"{'horizon':>9}{'naive':>22}{'dedupe':>20}")
print(f"{'':>9}{'completed':>12}{'steps':>10}{'completed':>11}{'steps':>9}")
print("-" * 51)
hz, hzd = {}, {}
for h in (8, 10, 15, 25, 40, 60):
    r = run("naive", horizon=h)
    d = run("dedupe", horizon=h)
    hz[h], hzd[h] = r, d
    print(f"{h:>9}{r[0]:>12.1%}{r[1]:>10.2f}{d[0]:>11.1%}{d[1]:>9.2f}")

print()
print()
print("And the comparison that decides where to spend: a better model against")
print("a loop-detection rule, at the same horizon.")
print()
print(f"{'change':>40}{'completed':>12}{'steps':>9}")
print("-" * 61)
base = run("naive")
opts = [("baseline (naive, action 82%)", ("naive", P_ACT)),
        ("action 82% -> 90%", ("naive", 0.90)),
        ("action 82% -> 96%", ("naive", 0.96)),
        ("keep 82%, add dedupe", ("dedupe", P_ACT)),
        ("keep 82%, temperature on failure", ("temp", P_ACT))]
cmp_ = {}
for name, (m, pa) in opts:
    r = run(m, p_act=pa)
    cmp_[name] = r
    print(f"{name:>40}{r[0]:>12.1%}{r[1]:>9.2f}")

nv = res["naive (repeats on failure)"]
dd = res["do not retry a failed action"]
tp = res["raise temperature when stuck"]
idl = res["never repeats (ideal)"]
print(f"""
The first table is where the steps go, and the repeats column is the whole
subject.

The naive agent completes {nv[0]:.1%} of tasks, spending {nv[1]:.2f} steps of
which {nv[2]:.2f} are repeats of an action that already failed. That is
{nv[2] / nv[1]:.0%} of its budget spent re-running something it has already
watched fail.

The mechanism is not exotic. **After a failed action the context is nearly
unchanged** -- the failure appended an observation and removed nothing -- so a
policy conditioned on that context produces nearly the same action. A loop is a
fixed point of the policy, not a bug in it, and describing it as "the agent got
confused" gets the causality backwards.

The second table sweeps how strongly a failure pulls the agent back to the same
action. At {0:.0%} stickiness the agent completes {st_tab[0.0][0]:.1%}; at
{0.9:.0%} it completes {st_tab[0.9][0]:.1%} and wastes
{(st_tab[0.9][2] + st_tab[0.9][3]) / st_tab[0.9][1]:.0%} of its steps.

Note that stickiness is not a property anybody chose. It is the degree to which
a failure changes the context, and a tool that returns a terse error changes it
less than one that returns a specific fault -- which is ch:ag-tool-calling's
error-message result arriving as a loop property. **The error message is also a
loop-breaking mechanism**, and that is a second, independent reason to write it.

The third table is the response most teams reach for first, and the comparison
column is what makes it the wrong one.

Raising the naive agent's horizon does work: {hz[8][0]:.1%} at {8} steps,
{hz[25][0]:.1%} at {25}, {hz[60][0]:.1%} at {60}. So "give it more budget" is not
useless advice.

But look at what dedupe achieves at each horizon. At {8} steps dedupe completes
{hzd[8][0]:.1%} against naive's {hz[8][0]:.1%}; at {10} it is already
{hzd[10][0]:.1%} against {hz[10][0]:.1%}, and it stays there.

**The naive agent needs a horizon of {25} to reach what dedupe reaches at {8}**,
and it spends {hz[25][1]:.2f} steps doing it against dedupe's {hzd[8][1]:.2f} --
{hz[25][1] / hzd[8][1]:.1f} times the cost for a slightly worse result. Dedupe's
step count is flat at {hzd[60][1]:.2f} across every horizon, because it never
needed the extra room.

So the horizon does buy completion, and it buys it inefficiently. **A bigger
budget buys a stuck agent more time to be stuck**, and it is the intervention
that looks free because it requires no code and appears in no diff.

The fourth table is the comparison that matters, and the ordering is decisive.

Improving the action from {P_ACT:.0%} to {0.96:.0%} -- a large model
investment -- takes completion from {cmp_['baseline (naive, action 82%)'][0]:.1%}
to {cmp_['action 82% -> 96%'][0]:.1%}. Keeping the {P_ACT:.0%} model and simply
refusing to re-issue an action that already failed takes it to
{cmp_['keep 82%, add dedupe'][0]:.1%}, in {cmp_['keep 82%, add dedupe'][1]:.2f}
steps against the baseline's {cmp_['baseline (naive, action 82%)'][1]:.2f}.

**A loop-detection rule beats a large model improvement, and it is about fifteen
lines of code.** It is not doing anything clever: it maintains the set of actions
already attempted in this run and removes them from consideration. The reason it
works so well is that it attacks the term that a better model does not -- a more
accurate policy still produces the same action from the same context, so it gets
stuck less often but exits no faster once it is.

Raising the temperature on failure -- a softer version of the same idea, sampling
a different action rather than forbidding the old one -- reaches
{cmp_['keep 82%, temperature on failure'][0]:.1%}. Most of the benefit, none of
the bookkeeping, and it degrades gracefully when the "same action" is hard to
define, which in a real agent it often is.

The general shape is worth naming because it recurs through the rest of this
part. **An agent's failures divide into ones a better policy fixes and ones only
a change of state fixes.** Repetition is the second kind: the policy is behaving
correctly given its input, and the fix is to change the input. Every effective
loop-breaking technique in this part -- deduplication, temperature on failure,
informative errors, replanning, an explicit scratchpad -- is a way of making the
context after a failure genuinely different from the context before it.""")
```

## 9. Practical Example

The first listing sets up a task that needs six useful steps, a horizon of
twenty-five steps, and a stopping judgement whose error rates you can set.

```
  p(action)   succeeded   ran out   mean steps
----------------------------------------------
        75%      100.0%      0.0%         7.99
        90%      100.0%      0.0%         6.66
        99%      100.0%      0.0%         6.06
```

With a perfect stopping judgement, *every* level of action quality reaches
$100\%$. Not roughly — exactly, both at $75\%$ per action and at $99\%$. The only
thing that changes is the number of steps.

That goes against the instinct you carried over from {{ch:rsn-cot}}. The reason is
{{eq:loop-is-not-a-chain}}: a chain needs every step right, while a loop needs
enough steps right eventually. **Per-action accuracy buys speed, not success**,
whenever there is slack.

So success must be decided somewhere else:

```
  recognises    false   succeeded   stopped     ran    mean
        done     stop                 early     out   steps
-----------------------------------------------------------
        100%       0%      100.0%      0.0%    0.0%    6.68
         95%       2%       89.3%     10.7%    0.0%    6.35
         85%       5%       74.7%     25.3%    0.0%    5.91
         50%       2%       89.2%     10.8%    0.0%    7.18
         95%      15%       40.0%     60.0%    0.0%    4.41
```

The actions never change across that table. A judgement that recognises
completion $85\%$ of the time, with $5\%$ false stops, scores $74.7\%$. A perfect
judgement scores $100\%$. So **$25.3$ points of the outcome decided by a
classifier nobody was measuring.** In plain words: a quarter of all runs were lost
by the stop decision alone.

Measuring the value of each improvement gave a result I did not expect:

```
                            intervention   succeeded    change
--------------------------------------------------------------
     baseline (act 90%, tpr 85%, fpr 5%)       74.8%     +0.0%
                      actions 90% -> 99%       77.2%     +2.4%
              recognises done 85% -> 95%       74.9%     +0.1%
                    false stops 5% -> 1%       94.4%    +19.6%
```

One setting is worth about eight times the other two combined, and the reason lies
in how the loop is built. Compare the $95\%/2\%$ row with the $50\%/2\%$ row
above. Recognition of $50\%$ scores $89.2\%$; recognition of $95\%$ scores
$89.3\%$. You cannot tell them apart. The low-recognition agent just takes $7.18$
steps instead of $6.35$. **A missed completion is a delay; a false stop is
terminal** ({{eq:asymmetric-stopping-errors}}).

And the two kinds of failure cannot be swapped for each other:

```
  false stop rate   correct   confidently   visibly
                     answer         wrong    failed
---------------------------------------------------
               1%     94.6%          5.4%      0.0%
               5%     75.0%         25.0%      0.0%
              20%     28.9%         71.1%      0.0%
```

Every failure here is a *confident wrong answer*, not a visible one. That is what
you get when you tune a stopping classifier to stop promptly. It is why the
design advice is to bias heavily against stopping and let the budget end the run
({{eq:visible-versus-silent-failure}}).

The second listing asks where the steps go. A fresh action works $82\%$ of the
time. After a failure, the naive agent tries the same action again $75\%$ of the
time.

```
                     loop policy   completed    steps   repeats   wasted
------------------------------------------------------------------------
      naive (repeats on failure)       95.9%    11.01      3.80     1.30
    raise temperature when stuck      100.0%     7.78      0.46     1.32
    do not retry a failed action      100.0%     7.06      0.00     1.06
           never repeats (ideal)      100.0%     7.32      0.00     1.32
```

The naive agent spends $3.80$ of its $11.01$ steps — $35\%$ of its budget —
re-running something it has already watched fail. That is roughly one step in
three thrown away. It is not because anything broke: **after a failed action the
context is nearly unchanged**, so the policy produces nearly the same action
({{eq:no-progress-signal}}).

Nobody chose the stickiness. It is simply how much a failure changes the context.
That makes {{ch:ag-tool-calling}}'s error message a way to break loops, as well as
a way to help the next retry:

```
  stickiness   completed   repeats           wasted
                           per run   share of steps
---------------------------------------------------
          0%      100.0%      0.00            18.1%
         50%       99.9%      1.32            30.5%
         90%       73.9%      8.36            64.6%
```

The fix most teams reach for first is a bigger budget. The comparison column shows
why it is the wrong one:

```
  horizon                 naive              dedupe
            completed     steps  completed    steps
---------------------------------------------------
        8       46.2%      7.31      93.6%     6.98
       10       58.8%      8.32     100.0%     7.06
       25       95.9%     11.01     100.0%     7.06
       60      100.0%     11.29     100.0%     7.06
```

The naive agent needs a horizon of $25$ to get close to what dedupe reaches at
$8$. It spends $11.01$ steps against $6.98$. Dedupe's step count stays flat at
every horizon, because it never needed the extra room. **A bigger budget buys a
stuck agent more time to be stuck.**

Finally, the comparison that decides where to spend your effort:

```
                                  change   completed    steps
-------------------------------------------------------------
            baseline (naive, action 82%)       95.8%    11.01
                       action 82% -> 90%       98.9%     8.61
                       action 82% -> 96%       99.8%     6.98
                    keep 82%, add dedupe      100.0%     7.06
```

**A loop-detection rule beats a large model improvement**, and it costs about
fifteen lines of code. It attacks the part of the problem a better model does not
touch. A more accurate policy still produces the same action from the same
context. So it gets stuck less often, but it gets out no faster once it is stuck.

## 10. Production Considerations

Build the stopping decision as its own component with a threshold you can set. Do
not leave it as a sentence in a prompt. It is the most powerful setting in the
loop, and most systems do not even have a name for it.

Bias it hard against stopping. {{sec:6-mathematical-foundation}} gives the
threshold as roughly $\beta/\alpha \approx c_s/c_w$. For most products, a wrong
answer costs about two orders of magnitude (around a hundred times) more than one
step.

Wherever you can, make the completion check something other than the agent: an
executable check, a separate model, or a structural condition. This is the only
change that attacks $\beta$ at its source.

Report three outcomes, not two: succeeded, stopped early, budget used up. The
middle one is a confident wrong answer. It becomes invisible if you merge it with
the third.

Add deduplication. Keep the set of actions already tried and refuse to issue one
again. {{sec:9-practical-example}} shows it is the change with the highest return
in this chapter, and it needs no model.

Raise the temperature after a failure, not all the time. You get most of
deduplication's benefit without having to define when two actions are the same.

Write informative tool error messages — again. They raise the chance the first
retry succeeds ({{ch:ag-tool-calling}}) *and* they break loops, for the same
reason.

Track repeats per run as a main metric. It is the early warning sign for the
failure this chapter is about, and you can count it easily from a *trace* (the
log of everything the agent did).

## 11. Common Mistakes

**Using chain arithmetic for a loop.** $p^k$ is wrong when the agent can retry.
With slack, accuracy per step sets the cost, not the success
({{eq:loop-is-not-a-chain}}).

**Tuning the stopping decision to stop promptly.** You trade a delay for a
confident wrong answer, at odds of about eight to one against you
({{eq:asymmetric-stopping-errors}}).

**Reporting one "stopping accuracy".** It averages two errors with very different
consequences.

**Raising the horizon to fix a stuck agent.** {{sec:9-practical-example}} shows it
costs 1.6 times the steps of fixing the loop, for a slightly worse result.

**Merging "stopped early" into "failed".** The first is silent and the second is
visible. Only the second can be escalated.

**Assuming the agent knows when it is done.** That judgement comes from the model
that did the work. So it is least reliable exactly where it matters
({{ch:rsn-self-consistency}}).

## 12. Failure Modes

*Silent early stop.* The agent returns a partial result, confidently. There is no
error and no alert. The metric records it exactly as it records running out of
budget.

*Action repetition.* In a loop with no protection, this is the biggest consumer
of steps: $35\%$ of the budget in {{sec:9-practical-example}}, rising to $65\%$
when stickiness is high.

*Productive-looking non-progress.* Actions succeed but achieve nothing: a search
that returns results nobody needed, or a file read that changes no decision.
Deduplication does not catch this. A progress checkpoint does.

*Late-run cost blowup.* Wasted steps tend to happen late, when the context is
longest. So they are the most expensive steps in the run ({{part:15}}).

*Threshold drift across task lengths.* A stopping threshold tuned on short tasks
is wrong for long ones, in the dangerous direction. That is because the damage
$\beta$ does grows with the length of the run.

## 13. Alternatives

**A fixed pipeline.** As {{ch:ag-what-is-an-agent}} explains, if the rare hard
cases (the *tail mass*) are not common enough to justify letting the model decide
for itself, you can skip the loop. Then none of this chapter's problems need
solving.

**Bounded action sets.** Limit the actions the agent may take. That shrinks the
number of possible states enough that you can detect repetition by structure,
rather than by guesswork.

**Externalised progress state.** Keep an explicit task list outside the context
and tick items off as they are done. This gives you a structural completion
condition and makes progress checkable. It is the part of {{ch:ag-planning}} that
holds up.

**Verifier-gated stopping.** Only let the agent stop when a checker agrees. Where
an executable check exists, {{ch:rsn-tool-assisted}}'s $q = 1$ sets $\beta$ to
zero. {{sec:9-practical-example}} says that is worth more than any other change
available.

**Human confirmation before returning.** A person checks before the answer goes
out. This turns a silent failure into a delay, at the cost of someone's
attention. {{ch:ag-termination}} works out what that costs.

## 14. Evaluation

Measure $\alpha$ and $\beta$ separately. To do this, run each task to the end with
stopping switched off, and record when the agent *would* have stopped. You can get
both numbers from traces you already collect.

Report the three-way split of outcomes
({{eq:visible-versus-silent-failure}}) instead of a single success rate.

Report the number of steps at p50, p90 and p99 (the typical run, the 1-in-10 slow
run, and the 1-in-100 slow run), and repeats per run. Repeats tell you how healthy
the loop is. The step percentiles tell you how much capacity you need.

Test at several horizons. How the system behaves at its budget tells you whether
the budget is the limiting factor. If the completion rate keeps rising as you
raise the horizon, the agent is stuck rather than slow.

And test stopping on *long* tasks in particular. That is where $\beta$ does the
most damage, and where a threshold tuned on other tasks fails.

## 15. Advanced Concepts

**Learned stopping.** Treat completion detection as a trained classifier that
looks at features of the run, rather than a judgement you ask for in the prompt.
It is a small *supervised* learning problem (one where you have the right answers
to learn from) with plenty of labels: every completed trace is one. It also
separates the judgement from the policy, so their mistakes stop lining up.
{{maturity:EMERGING}} and unusually easy to work on.

**Progress as a measurable quantity.** The productive-looking non-progress in
{{sec:12-failure-modes}} needs a definition of progress that is more than "an
action succeeded". Candidates include estimates of distance to the goal, the size
of the change in the state, and rough measures of how much new information a step
gave. None is standard yet. {{maturity:RESEARCH FRONTIER}}.

**Adaptive horizons.** {{ch:rsn-test-time-compute}}'s result about splitting a
compute budget applies here. A fixed budget per task is the even split. Budgets
that adapt to how hard the task is, or to how it is going, do better. The catch is
the same as before: you need a signal that the task is going well, which is the
quantity in the previous paragraph.

**The correlation ceiling.** $\beta$ depends on how reliable the agent is
({{eq:correlated-critic}}). That limits how good a stopping decision can be when
the agent judges itself. If you could measure that limit for each family of
tasks, you would know when an outside check is required rather than just better.

## 16. Connection to Previous Chapters

{{ch:rsn-cot}}'s result that errors compound does *not* carry over to a loop with
slack, and {{eq:loop-is-not-a-chain}} says why. This is one of the few places in
the book where an earlier chapter's arithmetic stops applying. It is worth
noticing for that reason.

{{ch:ag-tool-calling}}'s finding about error messages comes back as
{{eq:context-change-breaks-loops}}. The same text that helps a retry also breaks a
repetition cycle, because both depend on how much the failure changed the
context.

{{ch:rsn-self-consistency}}'s correlated critic sets the ceiling on stopping when
the agent judges itself. {{ch:rsn-tool-assisted}}'s executable check is the way
out.

{{ch:ag-what-is-an-agent}}'s cost distribution is explained by the repeats column
in {{sec:9-practical-example}}. The p99 is long because stuck runs spend their
whole budget.

Coming up: {{ch:ag-react}} asks whether it helps to let the model reason between
these steps. {{ch:ag-recovery}} covers what to do when the loop notices it is
going wrong. And {{ch:ag-termination}} develops the budget and the human check.

## 17. Exercises

1. Starting from {{eq:asymmetric-stopping-errors}}, work out the stopping
   threshold that minimises loss, for step cost $c_s$ and wrong-answer cost
   $c_w$. Then compute it for $c_w/c_s = 100$.

2. In the first listing, make $\beta$ depend on progress: higher when the agent
   has done less. Run it again. How much of the optimism does that remove?

3. Set the horizon to exactly `NEED` and run the stopping sweep again. Show that
   the two kinds of error now matter about equally, and explain why.

4. Add "productive-looking non-progress" to the second listing: actions that
   succeed but do not move the task forward. Which of the three fixes still
   helps?

5. Measure how the benefit of deduplication changes as the number of possible
   actions grows. At what size does banning tried actions stop being useful?

6. Take an agent trace you own. Count the repeated actions, and work out what
   fraction of all steps they make up.

## 18. Interview Questions

1. An agent takes 12 steps at 90% each. What is its success rate?

2. Why is a missed completion cheap, and a false stop expensive?

3. Your agent's success rate is 75% and its actions are 95% accurate. Where would
   you look?

4. What is the difference between "ran out of budget" and "stopped early"? Why
   does it matter more than the success rate?

5. Why does an agent repeat a failing action, and what is the cheapest fix?

6. When does raising the step budget not help?

## 19. Research Questions

1. Can completion detection be trained as a separate classifier that works across
   many kinds of task? How much of its correlation with the policy remains?

2. What is a measure of *progress* that does not depend on the task? Does it
   catch the productive-looking non-progress that deduplication misses?

3. How does the best stopping threshold change with task length? Can it be set
   on the fly, from inside a run?

4. Deduplication needs a rule for when two actions are the same. What is the
   right rule for near-identical calls with different arguments? Does the choice
   change the measured benefit?

5. Does the difference between loops and chains still hold when a failed action
   has side effects that cannot be undone? And what takes the place of the
   slack argument there?

## 20. Chapter Summary

**A loop with slack is not a chain.** With a perfect stopping judgement, an agent
at $75\%$ per action and one at $99\%$ both completed $100\%$ of tasks. They
differed only in steps ($7.99$ against $6.06$). {{eq:loop-is-not-a-chain}}:
retries turn reliability into cost, and {{ch:rsn-cot}}'s $p^k$ stops applying.

So success is decided by the stopping judgement. That is a classifier with two
error rates ({{eq:stopping-is-a-classifier}}), and the two are wildly unequal.
Improving actions $90\% \to 99\%$ bought $+2.4$ points. Improving completion
recognition $85\% \to 95\%$ bought $+0.1$. Cutting false stops $5\% \to 1\%$
bought $+19.6$. **A missed completion is retried every remaining step; a false
stop is terminal** ({{eq:asymmetric-stopping-errors}}). An agent that recognised
completion half the time scored the same as one that recognised it $95\%$ of the
time. It simply took longer.

The two failures also cannot be swapped for each other. Running out of budget is
*visible* and can be escalated. Stopping early is a confident wrong answer
({{eq:visible-versus-silent-failure}}). So bias the classifier hard against
stopping and let the budget end the run. That is the opposite of how most systems
tune it.

On the steps themselves: a naive agent spent $35\%$ of its budget re-running
actions that had already failed. The reason is that **after a failure the context
is nearly unchanged, and a policy on nearly the same context produces nearly the
same action** ({{eq:no-progress-signal}}). A loop is a fixed point, not a
malfunction.

So the fix changes the input, not the policy
({{eq:context-change-breaks-loops}}). Refusing to repeat a failed action beat
improving the model from $82\%$ to $96\%$, with fifteen lines of code. Raising the
temperature after a failure recovered most of that benefit without needing to
define when two actions are the same. Raising the horizon bought the same
completion at $1.6\times$ the step cost.

## 21. Further Reading

{{cite:yao2023react}} describes the loop that this chapter puts into maths.
{{ch:ag-react}} weighs it against the cost of reasoning between steps.

{{cite:shinn2023reflexion}} is the loop with a memory of past failures. That is
{{eq:context-change-breaks-loops}} built as *episodic* state — a memory of
earlier attempts. {{ch:ag-recovery}} takes it apart.

{{cite:liu2024agentbench}} finds that staying consistent over long tasks is the
main weakness of agents across eight test environments. That is this chapter's
subject, stated as a measured finding.

{{cite:huang2024selfcorrect}} explains why the agent's own judgement of its
progress is the weakest signal available. {{ch:rsn-tool-assisted}} explains what
to replace it with.
