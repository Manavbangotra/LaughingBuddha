---
id: ag-what-is-an-agent
number: 153
part: XVII
tier: full
status: draft
requires: [per-step-error-compounding, tokens-as-working-memory,
           coverage-selection-decomposition]
provides: [control-location, tail-mass-decides, autonomy-costs-variance,
           path-explosion, statistical-correctness-argument,
           failure-to-call-ratio]
citations: [yao2023react, liu2024agentbench, zhou2024webarena,
            schick2023toolformer, shinn2023reflexion, sprague2024tocot,
            brown2024monkeys, huang2024selfcorrect]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- State the one property that makes something an agent rather than a workflow. You
  will also be able to explain why it is a yes-or-no property, not a sliding scale.
- Compute the *tail mass* at which an agent's success rate overtakes a router's.
  Tail mass is the share of requests that do not fit any of the shapes you planned
  for. You will also see why the point where the agent becomes *cost-efficient* is
  somewhere else entirely.
- State the ratio that decides between an agent and a workflow for your own
  product.
- Describe an agent's cost as a distribution (a spread of values) rather than one
  number, and say what a step budget buys you.
- Explain why you argue a workflow is correct by *coverage* (testing every path),
  and why you cannot argue an agent is correct that way.

## 2. Why This Matters

"Agent" is the most heavily marketed word in this book, and most writing about it
describes frameworks — software libraries for building agents. A part of the book
built around frameworks would be out of date before it was printed. So this part
is built around one structural property instead, and this chapter is where that
property gets its name.

**The property is who chooses the next step.** In a workflow, a human writes the
control flow — the order of the steps — and the model fills in the gaps. In an
agent, the model chooses each action, including when to stop. That is not a
sliding scale. It is a fact about where control lives, and it predicts everything
else. A workflow fails when a case comes up that its author did not expect. An
agent fails by looping, wandering off, or stopping too early.

This matters because the two need *different correctness arguments* — different
ways of convincing yourself the system works — and teams often use the wrong one.
You can check a workflow by listing all its possible paths and testing each one.
{{sec:9-practical-example}} counts an agent's paths when it can take 12 steps and
gets $531{,}441$. A test suite of $500$ cases covers only $0.09\%$ of them. That is
not a problem you fix by testing harder. It is simply how big the set is.

It also matters because people usually choose between the two by taste, when the
choice is really a measurement. {{sec:9-practical-example}} finds that an agent
overtakes a six-branch router on success rate at about $20\%$ tail mass. (Again,
tail mass is the share of requests that do not fit any shape somebody listed in
advance.) But the agent *never* overtakes the router on success per model call,
anywhere in the range tested. The fact that these two crossover points are in
different places is the part that matters in practice. Which one counts for you
depends on what is expensive in your product: a failed task, or a model call. That
ratio can differ by a factor of hundreds or thousands between a chat assistant and
a coding agent.

And it matters because people expect too much. {{cite:zhou2024webarena}} built a
test environment of real, working websites. The best agent based on GPT-4 finished
tasks end to end only $14.41\%$ of the time. Humans managed $78.24\%$. In plain
words: humans succeeded more than five times as often. {{cite:liu2024agentbench}}
tested agents in eight different environments. It found the bottleneck was
long-horizon reasoning, decision-making and following instructions — not any single
missing skill. *Long-horizon* means tasks that need many steps in a row. These are
the numbers to design against.

## 3. Prerequisites

You need the compounding result from {{ch:rsn-cot}}. An agent takes many steps, and
its success is the product of the success of each step. So
{{eq:chain-accuracy-compounds}} is the main equation of this whole part.

You need the arithmetic from {{ch:rsn-tool-assisted}} about crossing a boundary —
stopping the model to call something outside it. Each agent step is such a
crossing, so the cost accounting there carries straight over.

From {{ch:rsn-test-time-compute}}, you need the split between *coverage* and
*selection*. Here it becomes the difference between an agent being *able* to solve
a task and reliably *choosing* to.

You do not need to know any framework, and none is taught. Everything here is
about the shape of the computation.

## 4. Intuitive Explanation

Think about three ways to handle a customer request.

The first way writes the steps down. Look up the account, check the order status,
draft a reply. A human decided that order, a model fills in the pieces, and every
request goes along the same path. This is a *pipeline*. Its defining property is
that you know in advance exactly what will happen.

The second way adds a fork. First sort the request into one of six kinds, then run
the pipeline for that kind. A human still wrote all six pipelines and decided that
there would be six. The model now makes one decision: *which* pipeline to use. This
is a *router*. It handles six shapes instead of one, but the sorting step can get
it wrong.

The third way gives the model the tools and the goal and lets it decide. Look up
the account — then, having seen it, decide what to do next. Maybe check the order,
maybe check a refund policy, maybe ask the customer a question. Nobody wrote the
order of steps, and different requests lead to different orders. This is an
*agent*.

The difference between the second and third is not a matter of degree. In the
router, a human listed the options and the model picked one from the list. In the
agent, the model builds the sequence itself. That means it can build sequences
nobody thought of — including bad ones. Think of a set menu versus letting the
chef cook whatever they like: you might get something brilliant, or something
strange.

That is the whole trade, and you can measure both halves.

**The benefit is covering the tail.** A router can only run flows that exist. So
the best it can ever do is the share of your traffic that fits a shape you listed.
If $95\%$ of requests are one of six kinds, a router handles $95\%$. Then the extra
errors an agent makes at each step buy you nothing. But if half your requests are
one-off combinations, no amount of listing will ever catch up. The agent's
per-step error cost is the price you pay to stop trying.

**The cost is that every step is a chance to go wrong, and the errors multiply.**
A five-step task where each step works $93\%$ of the time succeeds only $70\%$ of
the time. No single step is unreliable — $93\%$ sounds fine — but five in a row is
$0.93^5$. In plain words: you multiply 0.93 by itself five times, and the small
losses add up. This is the arithmetic from {{ch:rsn-cot}}, and it is why agent
demos look better than real deployments. A demo is three steps. A deployment is
twelve.

There are two more costs that averages hide. They are why this chapter has two
code listings rather than one.

The first is that an agent's cost is a *distribution* — a spread of possible
values, not one fixed number. A router spends exactly two model calls on every
request. An agent spends however many steps it needs, and that has a *tail*: a
small share of runs that take far longer. These come from retries, wandering, and
the occasional run that circles for a long time. {{sec:9-practical-example}}
measures an average of $6.29$ steps, a p99 of $17$, and a largest observed run of
$40$. (The *p99* is the value that 99 runs out of 100 stay under.) If you plan your
computing capacity on the average, you will be short by that factor — and short on
exactly the requests that hurt most.

The second is that you cannot test an agent the way you test a workflow. Six
branches means six paths, and six tests cover them. Twelve steps with three
possible outcomes each means about half a million paths. You will never cover
that. The useful response is not to test harder. It is to notice that some paths
are far more likely than others. When the agent can take eight steps, ten paths
out of $6{,}561$ account for $85\%$ of runs. So an agent's correctness argument is
*statistical*: you cover the runs that actually happen most, not every possible
path. And it comes with an uncovered remainder that you must state openly. A
workflow's argument has no such remainder.

That remainder matters more than its size suggests. The rare paths are exactly
where the agent does something surprising with its tools. That is why
{{ch:ag-security}}'s answer is to limit the damage an action can do, rather than
to improve coverage.

## 5. Formal Explanation

Define the three architectures by who decides the sequence of actions
$a_1, \ldots, a_k$.

$$\text{pipeline: } a_i = f_i(\text{state}), \quad \text{router: } a_i = f_{r(x)}^{(i)}, \quad \text{agent: } a_i \sim \pi_\theta(\cdot \mid x, a_{1:i-1}, o_{1:i-1})$$ (eq:control-location)

In plain words: in a pipeline, each action is a fixed function of the current
state. In a router, a choice made at the start picks which fixed sequence to run.
In an agent, each action is *sampled* from the model — drawn at random from its
policy, given the goal, the earlier actions and what it has seen so far.

In the first two, a human writes $f$. The model's part is limited: it fills slots,
or it chooses $r(x)$ from a short, fixed list. In the third, the *policy*
$\pi_\theta$ — the rule for picking actions — is the model itself. The set of
possible actions is whatever the tools allow. And the number of steps $k$ is
itself chosen by $\pi_\theta$.

**That last part is the definition.** An agent chooses when to stop. That is why
*termination* — making sure the run ends — is a problem for agents and not for
workflows. It is the subject of {{ch:ag-termination}}.

Now success. Let $h$ be the share of tasks that match a shape somebody listed (the
*head*), so $1 - h$ is the tail mass. Let $p_r$ be the router's accuracy at
sorting, $p$ the agent's accuracy per step, and $k_{\text{head}}$,
$k_{\text{tail}}$ the number of steps each kind of task needs. Then:

$$S_{\text{router}} = h \cdot p_r, \qquad S_{\text{agent}} = h\, p^{\,k_{\text{head}}} + (1-h)\, p^{\,k_{\text{tail}}}$$ (eq:tail-mass-decides)

The router's success grows in a straight line with the head share, and it can
never go above $p_r$. The agent's success is a weighted average of two compounding
terms, and it has no such ceiling tied to $h$. Set the two equal and you get the
crossover tail mass. It moves in exactly two ways. **It moves left as $p$ rises**:
a more reliable agent is worth using sooner. **It moves right as you list more
shapes**: every shape you add turns some tail into head.

Cost is where the two architectures differ more sharply. The router's cost is
fixed. The agent's is a random variable — a number that changes from run to run:

$$C_{\text{router}} = 2, \qquad C_{\text{agent}} = K, \quad K \text{ random}$$ (eq:autonomy-costs-variance)

Here $K$ has a long tail, roughly like a *geometric* distribution, whenever the
loop can get stuck in states that make no progress. (A geometric distribution is
the pattern you get from "keep trying until something happens": short waits are
common, long waits are rare but possible.) The number that decides the choice is
neither average success nor average cost. It is how they compare with the cost of
failure. Let $c_f$ be the cost of a failed task and $c_m$ the cost of one model
call. Then an agent is the better choice when:

$$\big(S_{\text{agent}} - S_{\text{router}}\big)\, c_f \;>\; \big(\mathbb{E}[K] - 2\big)\, c_m$$ (eq:failure-to-call-ratio)

In plain words: the extra tasks the agent gets right, times what each failure
would have cost, must be bigger than the extra model calls it makes, times what
each call costs. This rearranges into a condition on $c_f / c_m$ alone. **That
ratio is the number to know about your product.** It is the reason the same
measurement can lead to opposite decisions for a high-volume assistant and for a
coding agent.

Finally, testing. Say each step has $m$ possible outcomes, and the agent can take
up to $k$ steps (the *horizon*). Then the number of different execution paths is:

$$P(k) = m^{k}$$ (eq:path-explosion)

A test suite with $T$ tests covers $\min(T, P)/P$ of them, and that share shrinks
towards zero very fast. But some paths are much more likely than others. So define
the *mass coverage* of the $N$ most common paths — the share of real runs those
paths account for:

$$M(N) = \sum_{j=1}^{N} \pi_{(j)}, \qquad \pi_{(1)} \ge \pi_{(2)} \ge \cdots$$ (eq:statistical-correctness-argument)

In plain words: sort the paths from most to least likely, then add up the
probabilities of the top N. $M$ grows far faster than $N/P$. The best correctness
argument you can make for an agent is a statement about $M$, not about path
coverage. And it comes with a $1 - M$ remainder — the runs you have not covered —
that a workflow does not have.

## 6. Mathematical Foundation

Three properties of {{eq:tail-mass-decides}} are worth pulling out.

**The crossover is more sensitive to task length than to per-step accuracy.**
$\partial S_{\text{agent}} / \partial k = p^k \ln p$. For $p$ near 1, that is
roughly $-(1-p) p^k$, which is small. But $\partial S / \partial p = k p^{k-1}$
carries a factor of $k$. In plain words: a longer task hurts more than a slightly
worse model. So the practical lever is *decomposition* — breaking a task into
smaller ones. Two five-step tasks succeed more often than one ten-step task. That
is the best justification {{ch:ag-planning}} could have, if it has one.

**The router's ceiling is hard and the agent's is soft.** While any tail mass
exists, no amount of investment in a router lifts $S$ above $p_r$. Listing more
shapes moves tasks from tail to head; it does not raise the ceiling. This is why
the argument eventually goes the agent's way in any area where the possible inputs
are open-ended. And it is why it never does in areas where the inputs are a closed
set.

**Cost and benefit move together in the wrong direction.** Tail tasks are both
rarer and longer. So the agent's cost goes up in exactly the place where its
advantage does. {{sec:9-practical-example}} measures the average number of calls
going from $3.00$ to $5.10$ across the tail sweep, while the agent's advantage
grows. That is why the cost-efficiency crossover never arrives in that range.

Now the cost distribution. Model the loop as a *Markov chain* — a system that hops
between states, where the next state depends only on the current one. There is a
productive state and a non-productive state. Each step, the agent falls into the
non-productive state with probability $q$, and escapes from it with probability
$e$. The time spent stuck follows a geometric distribution with average $1/e$. So:

$$\mathbb{E}[K] \approx \frac{k^{*}}{p} \Big(1 + \frac{q}{e}\Big)$$ (eq:expected-steps)

In plain words: the expected number of steps is the steps truly needed, scaled up
for per-step failures, and then scaled up again for time spent stuck.

The expectation is finite whenever $e > 0$. So the common claim that an agent with
no budget has *infinite* expected cost is *false* under this model, and
{{sec:9-practical-example}} says so plainly. What has no limit is the *maximum*.
The longest run you see grows like $\log N$, where N is the number of requests you
serve. So you cannot state a p100 — a true worst case — without also stating how
much traffic you handle.

That is a weaker argument for budgets than the usual one, but it still settles the
matter. A budget lets you state a worst case without mentioning traffic at all. And
{{sec:9-practical-example}} puts a price on it: capping at $12$ steps costs $4.1$
points of completion, and caps the worst case at $12$ instead of $40$.

## 7. Internal Mechanics

### 7.1 What the loop actually is

Take the framework away and an agent is this:

```mermaid {#fig:agent-loop caption="The agent loop. The only structural difference from a workflow is that the model, not the author, decides whether to take the branch back."}
flowchart LR
    G[goal + state] --> M[model call]
    M --> D{action or stop?}
    D -- action --> T[execute tool]
    T --> O[observation]
    O --> G
    D -- stop --> R[result]
```

Every framework is a version of that diagram, with its own opinions about how to
store state, handle errors and log what happens. The diagram is what you should
reason about. The opinions are what you compare when picking a library — and they
go out of date.

Notice what is *not* in the diagram: any promise that the arrow back is followed
only a limited number of times. That missing promise is the whole subject of
{{ch:ag-termination}}.

### 7.2 Why the model's step accuracy is not the number you think

The per-step accuracy $p$ in {{eq:tail-mass-decides}} is not the model's score on a
benchmark. It is the chance that, given the current state, the model produces an
action that moves the task forward. That bundles together four things: choosing
the tool, building its arguments, understanding the result, and judging what to do
next. {{cite:schick2023toolformer}} separates the first three.
{{ch:ag-tool-calling}} measures them one by one, because they fail at very
different rates.

What this means in practice: $p$ belongs to the *agent system*, not to the model.
Most of the ways to raise it are in how the tools are designed, not in the prompt.

### 7.3 Where the state lives

A workflow's state is a data structure the author designed. An agent's state is
whatever is in the *context window* — the text the model can see. That means it is
text, it loses detail, and it grows with every step.

Two things follow, and both belong to {{ch:ag-memory}}. First, the context grows in
step with the number of steps, so a long run gets expensive in exactly the way
{{part:15}} describes: a growing KV cache (the stored record of earlier text) is
read again on every step. Second, the state has no fixed types, so nothing stops it
from becoming inconsistent. That is one of the ways a loop falls into the
non-productive region of {{eq:expected-steps}}.

### 7.4 The correctness argument, stated precisely

For a workflow, "we tested it" means: the set of paths is small, we listed it, and
we checked each path. That is a coverage claim, and you can verify it.

For an agent, {{eq:path-explosion}} rules that claim out. The honest replacement
is: we sampled runs from the real mix of tasks; the sample covers $M$ of the
probability mass; and the remaining $1 - M$ contains behaviour we have not seen.
{{sec:9-practical-example}} computes $M$ for a loop of up to 8 steps. It finds that
ten paths cover $85.4\%$ of runs. So the replacement is far less hopeless than
{{eq:path-explosion}} alone suggests.

But state it as a claim about probability, not as a claim about coverage. The
difference matters when someone asks whether the agent can do some specific thing.
For a workflow, the answer is "no — here is the list of every path". For an agent,
it is "we have not seen it, at this sample size".

### 7.5 Why the rare paths are the dangerous ones

The uncovered mass is, by its nature, made of unusual outcomes. And unusual
outcomes are where an agent takes unusual actions: an unexpected tool, an
unexpected argument, a sequence nobody planned for.

So the untested part of an agent's behaviour is, again and again, the part with the
largest *blast radius* — the most damage if it goes wrong. This flips the usual
testing instinct, which says untested code is untested because it does not matter.
This is the argument behind {{ch:ag-security}}'s design response: limit what an
action *can do*, rather than trying to predict which action will be taken.

## 8. Implementation

There are two listings. The first measures the choice of architecture as tail mass
and cost change. The second measures the two things averages hide: the shape of an
agent's cost distribution, and what happens to testing.

```python {tier=A name=control-location}
"""Pipeline, router, agent: the choice is a measurement about your traffic.

The three architectures differ in ONE thing -- who chooses the next step. A
pipeline's control flow is written by a human. A router picks among human-written
flows. An agent chooses each action itself, including when to stop.

That difference has a cost and a benefit, and both are computable
(eq:control-location). The cost is that an agent's per-step choices compound
(ch:rsn-cot's eq:chain-accuracy-compounds arriving in a new place). The benefit is
that it can handle task shapes nobody anticipated.

So the question "should this be an agent" is not an architecture preference. It
is a question about how much of your traffic falls outside the shapes you
enumerated, and this listing puts a number on the crossover.
"""
import numpy as np

rng = np.random.default_rng(1451)

N_TASKS = 40000
N_SHAPES = 6            # task shapes the team enumerated and built flows for
STEPS_HEAD = 3          # steps a head task needs
STEPS_TAIL = 6          # steps a tail task needs (they are the awkward ones)
P_STEP = 0.93           # agent's per-step action accuracy
P_ROUTE = 0.94          # router's classification accuracy
COST_STEP = 1.0         # one model call
COST_FLOW = 1.0         # a hand-written flow is one call, no deliberation


def run(tail_mass, n=N_TASKS):
    """One draw of the task distribution, run through all three architectures."""
    is_tail = rng.random(n) < tail_mass
    shape = rng.integers(0, N_SHAPES, size=n)          # for head tasks
    steps = np.where(is_tail, STEPS_TAIL, STEPS_HEAD)

    # PIPELINE: one hand-written flow for the commonest shape. It is correct on
    # that shape and wrong on everything else, and it costs one call either way.
    pipe_ok = (~is_tail) & (shape == 0)
    pipe_cost = np.full(n, COST_FLOW)

    # ROUTER: classify into one of the known shapes, then run that flow. Correct
    # when the task is a known shape AND the classification is right. Costs one
    # call to route plus one to run.
    routed_right = rng.random(n) < P_ROUTE
    rout_ok = (~is_tail) & routed_right
    rout_cost = np.full(n, 2 * COST_FLOW)

    # AGENT: chooses each action. It can address any shape, and every step is a
    # chance to go wrong. Cost is one call per step.
    agent_ok = (rng.random((n, STEPS_TAIL)) < P_STEP)
    agent_ok = np.array([agent_ok[i, :steps[i]].all() for i in range(n)])
    agent_cost = steps * COST_STEP

    return {
        "pipeline": (float(pipe_ok.mean()), float(pipe_cost.mean())),
        "router": (float(rout_ok.mean()), float(rout_cost.mean())),
        "agent": (float(agent_ok.mean()), float(agent_cost.mean())),
    }


TAILS = [0.0, 0.05, 0.10, 0.20, 0.35, 0.50, 0.70]

print(f"{N_TASKS} tasks. {N_SHAPES} task shapes were enumerated and given")
print(f"hand-written flows; the rest is tail. Head tasks take {STEPS_HEAD}")
print(f"steps, tail tasks {STEPS_TAIL}. The agent is {P_STEP:.0%} accurate per")
print(f"step; the router is {P_ROUTE:.0%} accurate at classifying.")
print()
print(f"{'tail mass':>11}{'pipeline':>22}{'router':>20}{'agent':>20}")
print(f"{'':>11}{'success':>11}{'cost':>11}{'success':>10}{'cost':>10}"
      f"{'success':>10}{'cost':>10}")
print("-" * 73)

res = {}
for t in TAILS:
    r = run(t)
    res[t] = r
    print(f"{t:>11.0%}{r['pipeline'][0]:>11.1%}{r['pipeline'][1]:>11.2f}"
          f"{r['router'][0]:>10.1%}{r['router'][1]:>10.2f}"
          f"{r['agent'][0]:>10.1%}{r['agent'][1]:>10.2f}")

print()
print()
print("Success per unit of cost -- what you get for each model call.")
print()
print(f"{'tail mass':>11}{'pipeline':>12}{'router':>10}{'agent':>10}"
      f"{'best':>12}")
print("-" * 55)
eff = {}
for t in TAILS:
    r = res[t]
    e = {k: r[k][0] / r[k][1] for k in r}
    eff[t] = e
    best = max(e, key=e.get)
    print(f"{t:>11.0%}{e['pipeline']:>12.3f}{e['router']:>10.3f}"
          f"{e['agent']:>10.3f}{best:>12}")

print()
print()
print("Where does the agent overtake on raw success? Sweep finely.")
print()
print(f"{'tail mass':>11}{'router':>10}{'agent':>10}{'gap':>10}")
print("-" * 41)
fine = {}
for t in (0.08, 0.12, 0.16, 0.20, 0.24, 0.30):
    r = run(t, n=60000)
    fine[t] = (r["router"][0], r["agent"][0])
    print(f"{t:>11.0%}{r['router'][0]:>10.1%}{r['agent'][0]:>10.1%}"
          f"{r['agent'][0] - r['router'][0]:>+10.1%}")

cross = [t for t in sorted(fine) if fine[t][1] > fine[t][0]]
head_step = P_STEP ** STEPS_HEAD
tail_step = P_STEP ** STEPS_TAIL
print(f"""
The first table is the trade in its simplest form, and the two ends of the tail
column are the whole argument.

At {0:.0%} tail mass the pipeline succeeds {res[0.0]['pipeline'][0]:.1%} of the
time -- it only handles one of the {N_SHAPES} shapes -- the router
{res[0.0]['router'][0]:.1%}, and the agent {res[0.0]['agent'][0]:.1%}. The router
wins comfortably, and it wins because every task IS one of the shapes somebody
enumerated. There is nothing for autonomy to buy.

At {0.5:.0%} tail mass the same three are {res[0.5]['pipeline'][0]:.1%},
{res[0.5]['router'][0]:.1%} and {res[0.5]['agent'][0]:.1%}. The router's ceiling
is the head mass, by construction: it can only run flows that exist. The agent
has no such ceiling and pays for it per step.

{'The agent overtakes the router at a tail mass of about ' + format(cross[0], '.0%') + '.' if cross else 'The agent does not overtake the router over the range swept.'}

That crossover is the number to compute for your own traffic, and it moves with
two things you can measure. It moves LEFT as your agent's per-step accuracy
rises: at {P_STEP:.0%} per step a {STEPS_HEAD}-step task completes
{head_step:.1%} of the time and a {STEPS_TAIL}-step task {tail_step:.1%}. And it
moves RIGHT as you enumerate more shapes, because every shape you add converts
tail mass into head mass.

**So "should this be an agent" is a question with a numeric answer, and the
answer is mostly about your traffic rather than about your model.** A team whose
requests fall into six shapes should write six flows. A team whose requests have
a long tail of one-off combinations cannot enumerate their way out, and the
per-step tax is what they pay to avoid trying.

The second table adds cost, and it does not merely shift the crossover -- it
removes it over the whole range swept.

Per model call the router is the most efficient of the three at every tail mass
here: {eff[0.0]['router']:.3f} against the agent's {eff[0.0]['agent']:.3f} at
zero tail, and {eff[0.7]['router']:.3f} against {eff[0.7]['agent']:.3f} at
{0.7:.0%} -- where the agent is winning on raw success by
{res[0.7]['agent'][0] - res[0.7]['router'][0]:+.1%}. The agent spends
{res[0.0]['agent'][1]:.1f} calls at zero tail and {res[0.7]['agent'][1]:.1f} at
{0.7:.0%}, because tail tasks are longer as well as rarer, so its cost rises
exactly where its advantage does.

**The success crossover and the cost-efficiency crossover are in completely
different places, and on this cost model the second one never arrives.** Which
you should use depends on whether model calls or failed tasks are the expensive
thing, and those differ by orders of magnitude between products. For a
high-volume assistant the calls dominate and the router is correct well past the
success crossover. For an agent that files support tickets or writes code, a
failed task costs a human's time and the calls are a rounding error.

That is a more useful framing than "agents are expensive", because it says what
to measure: **the ratio of the cost of a failed task to the cost of a model
call.** Below roughly {res[0.2]['agent'][1] / res[0.2]['router'][1]:.1f} -- the
call-count ratio at the success crossover -- the router wins on both counts.

One thing this listing deliberately does not model, and it is the largest
omission: the agent's cost here is deterministic given the task length. Real
agent loops retry, wander, and occasionally do not stop at all, which turns cost
into a heavy-tailed distribution and makes the mean a poor summary. That is the
next listing's subject, and it moves the recommendation further toward the
router than this table suggests.""")
```

The second listing looks at the same agent through two lenses that an average
hides.

```python {tier=A name=autonomy-costs-variance}
"""The two things autonomy costs that a mean does not show.

The previous listing compared architectures on average success and average cost.
Averages are the wrong summary for an agent, and this listing measures the two
reasons (eq:autonomy-costs-variance).

The first is that an agent's cost is a DISTRIBUTION, not a number. A router
spends exactly two calls on every request. An agent spends however many steps it
takes, and "however many it takes" has a tail: retries, wandering, and the case
where it does not converge at all. Capacity planning against a mean under-
provisions by whatever the tail is.

The second is that an agent has more distinct execution paths than you can
enumerate, which changes what "tested" can mean. A pipeline has one path. A
router has one per branch. An agent's path count grows exponentially in the
horizon, and this listing computes what fraction of it a test suite covers.
"""
import numpy as np

rng = np.random.default_rng(1523)

N_RUNS = 200000
P_STEP = 0.93           # a step does the right thing
P_STUCK = 0.06          # a step enters a non-productive cycle
STEPS_NEEDED = 5        # productive steps required to finish
P_ESCAPE = 0.35         # chance of leaving a non-productive cycle each step


def simulate(budget):
    """One agent run. Each step either makes progress, gets stuck, or is a wasted
    retry. Returns (completed, steps_used)."""
    done = np.zeros(N_RUNS, dtype=bool)
    steps = np.zeros(N_RUNS, dtype=np.int64)
    progress = np.zeros(N_RUNS, dtype=np.int64)
    stuck = np.zeros(N_RUNS, dtype=bool)
    alive = np.ones(N_RUNS, dtype=bool)
    for _ in range(budget):
        idx = np.flatnonzero(alive)
        if not len(idx):
            break
        steps[idx] += 1
        u = rng.random(len(idx))
        # Runs in a non-productive cycle either escape or burn a step.
        st = stuck[idx]
        esc = st & (u < P_ESCAPE)
        stuck[idx[esc]] = False
        # Runs not stuck make progress, get stuck, or waste the step.
        free = ~st
        v = rng.random(len(idx))
        adv = free & (v < P_STEP)
        newstuck = free & (v >= P_STEP) & (v < P_STEP + P_STUCK)
        progress[idx[adv]] += 1
        stuck[idx[newstuck]] = True
        fin = progress[idx] >= STEPS_NEEDED
        done[idx[fin]] = True
        alive[idx[fin]] = False
    return done, steps


BUDGETS = [5, 8, 12, 20, 40, 100]

print(f"An agent needs {STEPS_NEEDED} productive steps. Each step makes progress")
print(f"{P_STEP:.0%} of the time, enters a non-productive cycle {P_STUCK:.0%} of")
print(f"the time, and otherwise is wasted; a cycle is escaped {P_ESCAPE:.0%} of")
print("the time per step.")
print()
print(f"{'step budget':>13}{'completed':>12}{'mean':>8}{'p50':>7}{'p90':>7}"
      f"{'p99':>7}{'max':>7}")
print(f"{'':>13}{'':>12}{'steps':>8}{'':>7}{'':>7}{'':>7}{'':>7}")
print("-" * 61)

tab = {}
for b in BUDGETS:
    done, steps = simulate(b)
    q = np.percentile(steps, [50, 90, 99])
    tab[b] = (float(done.mean()), float(steps.mean()), q[0], q[1], q[2],
              int(steps.max()))
    print(f"{b:>13}{tab[b][0]:>12.1%}{tab[b][1]:>8.2f}{q[0]:>7.0f}{q[1]:>7.0f}"
          f"{q[2]:>7.0f}{tab[b][5]:>7}")

print()
print()
print("What does the budget cost in completions, and what does it buy in")
print("predictability? Compare each budget against the largest.")
print()
ref = BUDGETS[-1]
print(f"{'step budget':>13}{'completions':>14}{'p99 cost':>11}"
      f"{'worst case':>13}")
print(f"{'':>13}{'lost':>14}{'vs b=' + str(ref):>11}{'cost':>13}")
print("-" * 51)
for b in BUDGETS:
    print(f"{b:>13}{tab[b][0] - tab[ref][0]:>+14.1%}"
          f"{tab[b][4] - tab[ref][4]:>+11.0f}{b:>13}")

print()
print()
print("How many distinct execution paths are there? A path is a sequence of")
print("per-step outcomes, and a test case exercises one of them.")
print()
K_OUT = 3               # outcomes per step: progress, stuck, wasted
N_TESTS = 500
print(f"{'architecture':>22}{'distinct paths':>17}{'covered by':>13}"
      f"{'coverage':>11}")
print(f"{'':>22}{'':>17}{str(N_TESTS) + ' tests':>13}{'':>11}")
print("-" * 63)
arch = [("pipeline", 1), ("router, 6 branches", 6)]
for h in (3, 5, 8, 12):
    arch.append((f"agent, horizon {h}", K_OUT ** h))
for name, paths in arch:
    cov = min(N_TESTS, paths)
    print(f"{name:>22}{paths:>17,}{cov:>13,}{cov / paths:>11.2%}")

print()
print()
print("Paths are not equally likely. What share of PROBABILITY MASS do the")
print("commonest paths cover, for an agent at horizon 8?")
print()
H = 8
probs = np.array([P_STEP, P_STUCK, 1 - P_STEP - P_STUCK])
mass = np.array([1.0])
for _ in range(H):
    mass = np.outer(mass, probs).ravel()
mass = np.sort(mass)[::-1]
cum = np.cumsum(mass)
print(f"{'commonest N paths':>20}{'share of runs':>16}"
      f"{'share of paths':>17}")
print("-" * 53)
for n in (1, 10, 50, 200, 1000, len(mass)):
    print(f"{n:>20,}{cum[n - 1]:>16.1%}{n / len(mass):>17.2%}")

hit_90 = int(np.searchsorted(cum, 0.90) + 1)
hit_99 = int(np.searchsorted(cum, 0.99) + 1)
print(f"""
The first table is the shape of an agent's cost, and the columns to compare are
the mean and the p99.

At a budget of {BUDGETS[-1]} steps the agent completes {tab[ref][0]:.1%} of tasks
using {tab[ref][1]:.2f} steps on average -- and a p99 of {tab[ref][4]:.0f} and a
worst case of {tab[ref][5]}. **The tail is {tab[ref][4] / tab[ref][1]:.1f} times
the mean**, and capacity planned against the mean under-provisions by that factor
for the requests that matter most, which are the slow ones.

A router's equivalent row would read: mean 2, p50 2, p90 2, p99 2, max 2. That is
the difference autonomy makes to a capacity plan, and it is invisible in any
comparison of averages.

The second table is what a step budget buys, and it is the most useful thing in
this listing because the trade is so lopsided.

Cutting the budget from {BUDGETS[-1]} to {20} costs
{tab[20][0] - tab[ref][0]:+.1%} in completions and takes the p99 from
{tab[ref][4]:.0f} steps to {tab[20][4]:.0f}. Cutting to {12} costs
{tab[12][0] - tab[ref][0]:+.1%} and caps the worst case at {12}.

**A budget converts a worst case you do not control into one you do, at a small
cost in completions**, and that is the argument for having one.

Be precise about what the uncapped case is, because the usual telling
overstates it. The run-length distribution here has a geometric tail rather than
an infinite one: escape probability is positive, so every run terminates with
probability 1, and across {N_RUNS:,} runs the longest observed was
{tab[ref][5]} steps -- {tab[ref][5] / tab[ref][1]:.1f} times the mean. The
expected cost is finite. What is not bounded is the MAXIMUM, which grows
logarithmically with how many requests you serve: the worst run you will see this
year is a function of your traffic volume, not of your system.

That is the honest form of the argument, and it is still decisive for a capacity
plan. You cannot state a p100 without stating a request count, and a budget lets
you state one without either.

The third table is the other thing autonomy costs, and it is about what testing
can mean.

A pipeline has one execution path and {N_TESTS} tests cover it. A six-branch
router has six, and {N_TESTS} tests cover them all. An agent at horizon
{8} has {K_OUT ** 8:,} distinct paths and {N_TESTS} tests cover
{N_TESTS / K_OUT ** 8:.2%} of them; at horizon {12} it is
{N_TESTS / K_OUT ** 12:.4%}.

**A workflow can be verified by enumerating its paths and an agent cannot.** That
is not a matter of testing harder. It is a statement about the size of the set,
and it means the two architectures need different correctness arguments: a
workflow's is coverage, and an agent's has to be something else.

The fourth table says what that something else is, and it is the reason the
situation is not hopeless.

Paths are wildly unequal in probability. At horizon {H}, the commonest
{hit_90:,} paths -- {hit_90 / len(mass):.2%} of the total -- account for
{0.9:.0%} of runs, and {hit_99:,} paths account for {0.99:.0%}. The exponential
blow-up is real and almost all of it is in outcomes that essentially never
happen.

So the achievable correctness argument for an agent is **statistical rather than
exhaustive**: sample from the real distribution of runs, cover the mass rather
than the paths, and accept that the remaining {1 - 0.99:.0%} contains behaviours
nobody has ever seen. That is a weaker guarantee than a workflow's and it is not
nothing, and stating it in those terms is more honest than either "we tested it"
or "it cannot be tested".

One consequence worth drawing out. Because the uncovered mass is where the
unusual outcomes live, and because unusual outcomes are exactly where an agent
does something surprising with its tools, **the untested fraction of an agent's
behaviour is systematically the dangerous fraction**. That is
ch:ag-security's subject, and it is why the design response there is about
limiting consequences rather than about improving coverage.""")
```

## 9. Practical Example

The first listing runs $40{,}000$ tasks through all three architectures. Six task
shapes were listed and given hand-written flows; everything else is tail. Head
tasks take three steps, and tail tasks take six. The agent is $93\%$ accurate per
step, and the router is $94\%$ accurate at sorting.

```
  tail mass              pipeline              router               agent
               success       cost   success      cost   success      cost
-------------------------------------------------------------------------
         0%      16.5%       1.00     94.0%      2.00     80.5%      3.00
        10%      15.1%       1.00     84.5%      2.00     78.6%      3.30
        20%      13.2%       1.00     75.3%      2.00     77.6%      3.60
        50%       8.3%       1.00     46.7%      2.00     72.5%      4.51
        70%       4.9%       1.00     28.3%      2.00     69.4%      5.10
```

At zero tail mass the router wins easily. Every task *is* one of the shapes
somebody listed, so there is nothing for the agent's freedom to buy. At $70\%$ the
router is down to $28.3\%$, against the agent's $69.4\%$. That is because the
router's ceiling is the head mass, by design.

A finer sweep puts the success crossover at about $20\%$ tail mass:

```
  tail mass    router     agent       gap
-----------------------------------------
        12%     82.8%     78.5%     -4.2%
        16%     79.1%     77.9%     -1.2%
        20%     75.4%     77.5%     +2.2%
        30%     65.9%     75.9%    +10.0%
```

That crossover moves left as per-step accuracy rises, and right as you list more
shapes ({{eq:tail-mass-decides}}). **So "should this be an agent?" has a numeric
answer, and it depends mostly on your traffic, not on your model.**

The cost table does not just move the crossover — it removes it:

```
  tail mass    pipeline    router     agent        best
-------------------------------------------------------
         0%       0.165     0.470     0.268      router
        20%       0.133     0.377     0.216      router
        70%       0.049     0.141     0.136      router
```

Per model call, the router is the most efficient of the three at every tail mass
tested. That includes $70\%$, where the agent is winning on raw success by $41$
points. The agent's cost rises from $3.00$ to $5.10$ calls exactly where its
advantage grows, because tail tasks are longer as well as rarer.

**The success crossover and the cost-efficiency crossover are in different places,
and on this cost model the second one never comes.** Which one counts depends on
$c_f / c_m$ ({{eq:failure-to-call-ratio}}). For a high-volume assistant, the cost
of calls dominates, and the router is the right choice well past the success
crossover. For an agent that files tickets or writes code, a failed task costs a
person's time, and the cost of the calls is tiny by comparison.

The second listing gives the agent five productive steps to complete. Each step
has a $6\%$ chance of falling into a non-productive cycle, and each step in the
cycle has a $35\%$ chance of escaping.

```
  step budget   completed    mean    p50    p90    p99    max
-------------------------------------------------------------
            8       85.7%    5.77      5      8      8      8
           12       95.9%    6.16      5     10     12     12
           20       99.7%    6.28      5     10     17     20
          100      100.0%    6.29      5     10     17     40
```

At a budget of $100$ the average is $6.29$ steps, the p99 is $17$, and the longest
of $200{,}000$ runs is $40$. A router's row would read $2, 2, 2, 2, 2$. **That is
what freedom does to a capacity plan, and you cannot see it in any comparison of
averages.**

Capping at $12$ steps costs $4.1$ points of completion and caps the worst case at
$12$. Capping at $20$ costs $0.3$ points.

Be precise about the case with no cap, because people usually overstate it. The
distribution has a geometric tail, not an infinite one. Every run ends with
probability 1, and the expected cost is finite ({{eq:expected-steps}}). What has no
limit is the *maximum*, which grows with traffic volume. You cannot state a p100
without stating a request count. A budget lets you state one without either.

Then testing:

```
          architecture   distinct paths   covered by   coverage
                                           500 tests           
---------------------------------------------------------------
              pipeline                1            1    100.00%
    router, 6 branches                6            6    100.00%
      agent, horizon 5              243          243    100.00%
      agent, horizon 8            6,561          500      7.62%
     agent, horizon 12          531,441          500      0.09%
```

**You can verify a workflow by listing its paths, and you cannot do that for an
agent** — not because it takes too much effort, but because the set is too big. The
two architectures need different correctness arguments.

And here is why the situation is not hopeless:

```
   commonest N paths   share of runs   share of paths
-----------------------------------------------------
                   1           56.0%            0.02%
                  10           85.4%            0.15%
                  50           96.4%            0.76%
                 200           99.4%            3.05%
```

When the agent can take 8 steps, ten paths out of $6{,}561$ cover $85.4\%$ of runs,
and two hundred cover $99.4\%$. The explosion in the number of paths is real, but
almost all of it is in outcomes that practically never happen. So the argument you
can make is statistical ({{eq:statistical-correctness-argument}}): cover the mass,
and say clearly what is left over.

## 10. Production Considerations

Measure your tail mass before you choose an architecture. Take a few hundred real
requests, sort them against the shapes you have flows for, and work out the share
that fits none. That number, plus {{eq:tail-mass-decides}}, settles the question.

Work out $c_f / c_m$ for your product. Suppose a failed task costs a person ten
minutes and a model call costs a fraction of a cent. That puts you in a completely
different situation from a free assistant, and the same measurement can point to
opposite decisions.

Report agent cost as a distribution: the p50, p90, p99 and the largest value seen,
not an average. Build capacity plans and rate limits on the p99.

Always set a step budget. {{sec:9-practical-example}} shows it costs a few points
of completion in exchange for a limited worst case. Without one, your worst case
depends on how much traffic you get.

Record what happens inside the loop, not just the final outcome. Record the steps
taken, the tools called, and whether the run ended in success or by hitting the
budget. The share of runs that hit the budget tells you whether the budget is set
right.

Do not turn a workflow into an agent just because agents are interesting. Turn it
into one when the tail mass justifies it — and expect to keep the workflow for the
head. The two work together. A router with an agent as its fallback branch is
usually better than either one alone.

## 11. Common Mistakes

**Treating agent-versus-workflow as a sliding scale.** It is a fact about who
chooses the next action ({{eq:control-location}}), and the two need different
correctness arguments. Blurring them means using a coverage argument for something
that cannot support one.

**Comparing architectures on average cost.** A router's cost is fixed. An agent's
is a distribution whose p99 is nearly three times its average.

**Building an agent for a closed set of inputs.** If your requests fit six shapes,
a router beats an agent on both success and cost. No amount of prompt work changes
that.

**Treating demo results as deployment results.** A three-step demo at $93\%$ per
step finishes $80\%$ of the time. A twelve-step deployment finishes $42\%$. The
model did not get worse; the task got longer.

**Running without a step budget.** The expected cost is finite, but the maximum
depends on traffic ({{eq:expected-steps}}). Without a cap you cannot state a worst
case at all.

**Claiming an agent is "tested".** State the mass covered and the sample size
instead. {{eq:path-explosion}} rules out the coverage claim.

## 12. Failure Modes

*Silent tail failure.* An agent handles the head well and fails on the tail — which
is exactly where it was supposed to earn its cost. Because the tail is rare by
definition, overall metrics look fine.

*Cost blowup under load.* The p99 run costs three times the average. So a spike in
traffic does not raise cost in a straight line. It raises it by however many extra
requests land in the tail — and those requests also hold capacity the longest.

*Non-productive cycles.* The loop repeats an action, gets the same result, and
repeats it again. This is the $q/e$ term in {{eq:expected-steps}}, and it is why
budgets matter more than they seem to.

*Untested behaviour with a large blast radius.* The uncovered probability mass is
made of unusual actions, and those are the ones with real consequences
({{sec:7-internal-mechanics}}).

*Enumeration creep.* A team keeps adding shapes to a router until the sorting step
itself becomes unreliable. Routing is a classification problem over a growing set
of labels, and it gets worse as the set grows.

## 13. Alternatives

**A router with a fallback.** Handle the listed head with fixed flows and send the
rest to an agent. You get the router's cost on most traffic and the agent's
coverage on the tail. This is usually the right first architecture.

**Constrained agents.** Let the model choose actions, but limit which actions it
can take and how many steps. This shrinks {{eq:path-explosion}} enough that
listing part of the paths becomes meaningful. It is the practical middle ground.

**A workflow with model-filled slots.** {{part:8}}'s constrained decoding forces
the model's output into a valid structure by design. That removes a large class of
the failures in {{ch:ag-tool-calling}}.

**Human in the loop.** Where $c_f$ is very large, asking a human to confirm turns a
failure into a delay. {{ch:ag-termination}} puts a price on this.

**Not automating the tail.** Sometimes this is the right answer. Suppose the tail is
$5\%$ and each case costs a person two minutes. An agent that handles it at $70\%$
and still needs supervision may not be cheaper.

## 14. Evaluation

Evaluate on the mix of tasks you actually have, weighted by how often each occurs.
An agent tested on hand-picked tasks is really being tested on the head.
{{cite:zhou2024webarena}}'s $14.41\%$, against a human $78.24\%$, is what happens
when the tasks are long and realistic.

Report success *and* the cost distribution *and* the share of runs that hit the
budget. That is three numbers. The third tells you whether your budget is actually
limiting runs.

Break failures down by cause: wrong tool, wrong arguments, wrong reading of the
result, wrong next step, or never finished. The overall number hides which of the
four is costing you. {{ch:ag-tool-calling}} measures them separately for that
reason.

Measure the mass coverage of your evaluation set
({{eq:statistical-correctness-argument}}): what share of real runs follow a path
you have tested? That is the honest form of a coverage claim.

And compare against the router baseline every time. It is cheap, and
{{sec:9-practical-example}} shows it wins more often than discussions of
architecture suggest.

## 15. Advanced Concepts

**Decomposition as the main lever.** From {{sec:6-mathematical-foundation}}, task
length hurts more than per-step accuracy. Splitting a ten-step task into two
five-step tasks, with a checkpoint in between, raises completion a lot. It is also
cheaper than improving the model. This is the strongest argument for adding
structure inside an agent, and it is {{ch:ag-planning}}'s job to make it or fail
to.

**Agents as search.** The split from {{ch:rsn-test-time-compute}} applies here. An
agent that can retry is *sampling*, and its coverage grows with the number of
tries. What it lacks is a selector: the agent must decide for itself whether it
succeeded. That is the problem behind {{eq:correlated-critic}} all over again,
unless the environment tells it the answer.

**The horizon at which everything changes.** {{cite:liu2024agentbench}} identifies
staying consistent over many steps as the bottleneck. There is a number of steps
beyond which every current system fails. It depends on the task, and measuring it
for your task tells you more than any overall benchmark. {{maturity:EMERGING}} as
a practice.

**Compositional guarantees.** A workflow's correctness can be *compositional*:
check each step, and you have checked the whole. An agent's cannot, because the
set of steps is not fixed. To get any compositional guarantee back, you must limit
the actions enough to list them. That is the constrained-agent option in
{{sec:13-alternatives}}, and it is the only known route.
{{maturity:RESEARCH FRONTIER}}.

## 16. Connection to Previous Chapters

{{eq:chain-accuracy-compounds}} from {{ch:rsn-cot}} is the main equation of this
part. {{eq:tail-mass-decides}} is that equation applied to two task lengths at
once.

The boundary-crossing arithmetic from {{ch:rsn-tool-assisted}} explains why each
agent step is expensive, and why fewer, bigger steps beat many small ones. It is
the same argument that made one program beat twelve separate calls.

The correlated-critic result from {{ch:rsn-self-consistency}} explains why an agent
cannot reliably judge its own progress. The model that made the mistake is the one
checking for it. That is the mechanism behind the non-productive cycles in
{{eq:expected-steps}}, and the subject of {{ch:ag-recovery}}.

Looking ahead: {{ch:ag-tool-calling}} breaks down the per-step accuracy that this
chapter treated as one number. {{ch:ag-loop}} develops {{eq:expected-steps}}
properly. And {{ch:ag-security}} takes up the point that the untested mass is the
dangerous mass.

## 17. Exercises

1. Solve {{eq:tail-mass-decides}} for the crossover tail mass using symbols. Check
   your answer against the listing's measured $20\%$.

2. Add a fourth architecture to the first listing: a router whose fallback branch
   is the agent. Measure it across the tail sweep and say where it wins.

3. Derive {{eq:failure-to-call-ratio}}. Compute the threshold $c_f/c_m$ at each tail
   mass in the listing.

4. In the second listing, lower $P_{\text{ESCAPE}}$ towards zero and watch what
   happens to the average and the maximum. At what point does the average stop
   being a useful summary?

5. Compute the mass coverage {{eq:statistical-correctness-argument}} for a horizon
   of 12 steps. Find how many paths cover $99\%$. Compare with a horizon of 8.

6. Take a workflow you own and sample 200 real requests. Measure its tail mass.
   Decide whether it should be an agent, and write down which number decided it.

## 18. Interview Questions

1. What makes an agent different from a workflow? Answer in one sentence.

2. Your router handles 94% of requests correctly. When is an agent better, and what
   would you measure to find out?

3. How can an agent win on success but lose on cost at the same tail mass?

4. What is wrong with reporting an agent's average cost?

5. Why can you not test an agent the way you test a pipeline, and what do you do
   instead?

6. A three-step agent demo works 80% of the time. What do you expect from a
   twelve-step deployment, and why?

## 19. Research Questions

1. Can you estimate tail mass cheaply from a request log, without sorting every
   request by hand against a list of shapes?

2. {{eq:path-explosion}} makes checking every path impossible. Is there a way to
   limit the actions that brings back a compositional guarantee, without losing the
   coverage that was the reason for building an agent?

3. What decides the number of steps at which long-horizon consistency collapses
   ({{cite:liu2024agentbench}})? Can you predict it from how a model behaves on a
   single step?

4. Is the mass-coverage number in {{eq:statistical-correctness-argument}} the same
   on an evaluation set and on real production traffic? If not, what does that mean
   for how we evaluate agents?

5. Non-productive cycles are the biggest cost term in {{eq:expected-steps}}. What
   could detect one from inside the loop, given that the agent's own judgement is
   tied to the same error that caused the cycle?

## 20. Chapter Summary

An agent differs from a workflow in exactly one property: **the model chooses the
next action, including whether to stop** ({{eq:control-location}}). That is a
yes-or-no fact, not a sliding scale, and it decides everything else.

The benefit is covering the tail, and the cost is compounding errors. A router's
success can never go above its head mass. An agent's success is a weighted sum of
$p^{k}$ terms with no such ceiling ({{eq:tail-mass-decides}}).
{{sec:9-practical-example}} measures the success crossover at about $20\%$ tail
mass. But it finds the router more efficient per model call at *every* tail mass
tested — even where the agent leads on success by $41$ points. The two crossovers
are in different places. Which one counts is decided by $c_f/c_m$: the cost of a
failed task divided by the cost of one model call.

Averages hide two things. First, an agent's cost is a distribution: an average of
$6.29$ steps, a p99 of $17$, and a largest run of $40$, against a router's fixed
$2$. Second, the number of an agent's execution paths is $m^k$
({{eq:path-explosion}}). That is $531{,}441$ when it can take 12 steps, and 500
tests cover only $0.09\%$ of them.

A step budget is good value. Capping at 12 steps costs $4.1$ points of completion,
and caps the worst case at 12 instead of 40. The usual reason given is overstated —
the expected cost is finite ({{eq:expected-steps}}). But the *maximum* grows with
traffic, so a budget is what lets you state a worst case at all.

And the correctness argument has to change. Paths are very unequal: ten out of
$6{,}561$ cover $85.4\%$ of runs. So an agent's argument is statistical — cover the
mass, and state what is left over ({{eq:statistical-correctness-argument}}). The
leftover matters more than its size, because rare paths are where an agent takes
unusual actions with real tools.

## 21. Further Reading

{{cite:zhou2024webarena}} sets realistic expectations. Read it for how the test
environment is built, and for the $14.41\%$ against $78.24\%$. That is the most
useful single number in this part.

{{cite:liu2024agentbench}} gives the diagnosis. Across eight environments, the
bottleneck is staying consistent over many steps, not any single skill. Notice
also its finding that training on code helps some agent tasks and hurts others.

{{cite:yao2023react}} is the architecture the next few chapters build on.
{{ch:ag-react}} reads it alongside the boundary-crossing cost from
{{ch:rsn-tool-assisted}}.

Read {{cite:schick2023toolformer}} for the four-decision breakdown of tool use that
{{ch:ag-tool-calling}} measures, and {{cite:shinn2023reflexion}} for the feedback
loop that {{ch:ag-recovery}} takes apart.
