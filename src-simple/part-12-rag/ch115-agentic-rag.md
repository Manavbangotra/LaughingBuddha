---
id: rag-agentic
number: 115
part: XII
tier: full
status: draft
requires: [rag-query-understanding, rag-graph, rag-corrective,
           llm-function-calling, llm-long-context, llm-routing]
provides: [iterative-retrieval, retrieval-as-tool, loop-versus-chain,
           step-observability, retrieval-termination, no-progress-detection,
           quadratic-context-growth, agentic-adverse-selection]
citations: [yao2023react, trivedi2023ircot, jiang2023flare, asai2023selfrag,
            jin2025searchr1, song2025r1searcher, yang2018hotpotqa,
            trivedi2022musique, gao2023ragsurvey]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Say exactly what changes when retrieval becomes a loop instead of a single
  stage. *Retrieval* means fetching documents that might hold the answer. You
  will see that the real change is *unbounded iteration* — repeating with no
  fixed limit — and not just *iteration*, which means repeating at all.
- Show that a loop is not a chain. A *chain* is a row of steps where each one
  feeds the next. The compounding in {{eq:tool-chain-success}} (small errors
  multiplying into big ones) only applies when a failed step is invisible.
- Show that **step observability buys more than per-step accuracy does**.
  *Step observability* means how often the system can notice that a step went
  wrong.
- Work out why the token cost of an agentic loop grows quadratically with the
  number of steps, not linearly. *Quadratically* means roughly with the square:
  twice the steps, about four times the cost.
- Explain the *adverse selection* that makes unanswerable questions use most of
  the compute. Adverse selection means the worst cases are the ones that pile up
  where you least want them.
- Choose a rule for stopping the loop that rests on a signal the model cannot
  fake.

## 2. Why This Matters

{{ch:rag-corrective}} added a retry: if the first retrieval looked bad, the
system could try once more. **This chapter removes the limit on how many retries
there are.** That one change turns a pipeline into something quite different. It
now has a cost with no fixed ceiling and a set of possible failures with no fixed
edge. It also has a new problem: it has to decide when to stop.

The reason to do this is real, and {{ch:rag-query-understanding}} showed it. Take
a *multi-hop* question — one you can only answer by finding one fact and then
using it to find another. For such a question, **the search terms for the second
hop do not exist until the first hop has been answered**. Think of "Who coached
the team that won the 1998 final?" You cannot search for the coach until you know
which team won. {{cite:trivedi2023ircot}} states the idea cleanly. You retrieve
using the reasoning so far. You reason using what you just retrieved. Then you
repeat. {{cite:yao2023react}} is the loop that every later design has been a
variation on.

The danger is just as real. The usual objection is a piece of arithmetic.
{{ch:llm-function-calling}}'s {{eq:tool-chain-success}} says that five steps,
each right 92% of the time, all succeed together only 66% of the time. In plain
words: small chances of failure multiply up. So, the objection goes, retrieval
with many steps cannot work.

**That objection is wrong, and understanding why is the most useful thing in this
chapter.** A chain compounds its errors because a bad step is passed down the
line without anyone noticing. A *loop* is different. It can look at its own step
and redo it. So compounding does not come from having many steps. It comes from
**not being able to see a bad one**. {{sec:9-practical-example}} measures both
levers and finds that seeing failures is worth far more than making fewer of
them. Hold the per-step success rate fixed at a poor value. Adding observability
takes end-to-end success from 0.515 to 0.960. A large improvement in retrieval
quality, without observability, reaches only 0.856. In plain words: a mediocre
searcher who checks its work beats a good searcher who never checks.

This flips the usual order in which people build these systems. Iteration — the
looping — is the feature everyone can see, so it gets built first. Observability
is the part that actually holds the weight.

{{maturity:MATURE}} Iterative retrieve-then-reason loops.
{{maturity:EMERGING}} Retrieval policies trained with reinforcement learning (RL)
({{cite:jin2025searchr1}}, {{cite:song2025r1searcher}}). Here the decisions that
steer the loop are learned from experience instead of written into a prompt.

This chapter is about **retrieval that loops**. Agents as a whole architecture —
planning, memory, tools other than search, the power to act on someone's behalf
— are covered in {{part:17}}. This chapter stops at that boundary on purpose.

## 3. Prerequisites

You will need these earlier chapters:

- {{ch:llm-function-calling}} for {{eq:tool-chain-success}} and
  {{eq:tool-loop-cost}}. This chapter first uses them and then shows where they
  need correcting.
- {{ch:rag-corrective}} for the *grader*, a check that judges whether a retrieval
  was useful. It turns out to be the part that makes looping work at all.
- {{ch:rag-query-understanding}} for *decomposition* — splitting a question into
  sub-questions up front. That is the static alternative to a loop.
- {{ch:llm-long-context}} for what happens to a prompt that only ever grows.
- {{ch:rag-graph}} for *traversal*, which means walking a graph of linked facts.
  It is the other answer to multi-hop questions.

## 4. Intuitive Explanation

### What actually changes

Here are three designs, ordered by how much control they hand to the model:

```text
   STATIC PIPELINE          PLANNED DECOMPOSITION       AGENTIC LOOP
   ─────────────────        ──────────────────────      ─────────────────────
   retrieve once,           split the question up       retrieve, look, decide
   generate                 front, retrieve for each,   whether to retrieve
                            combine                     again, repeat, stop
   1 retrieval              n retrievals, n known       ? retrievals, ? unknown
   cost known               cost known                  cost UNKNOWN
```

The interesting column is the third one, and the interesting row is the last.
**Agentic retrieval's defining property is not that it repeats. It is that the
number of repeats is not known in advance.** Everything hard follows from that.
You cannot put a limit on the delay (*latency*). You cannot put a limit on the
cost. And you need a rule for stopping, which the fixed designs never needed.

So the honest question is not "is agentic RAG better?" (RAG, retrieval-augmented
generation, means a model that answers using documents it fetches.) The honest
question is this: **does the stream of questions you get contain questions whose
needed depth cannot be predicted from the question itself?** Sometimes the split
is clear up front, as in "compare X and Y on Z". Then
{{ch:rag-query-understanding}}'s planned decomposition does the same work at a
known cost. Agentic retrieval earns its unpredictability only when the depth is
truly unpredictable. In plain words: only pay for a flexible plan when you
cannot make a fixed one.

### The loop-versus-chain distinction

Take the gloomy arithmetic seriously first. Say each step succeeds with
probability $p$ and there are $h$ of them. Say a failure at any step ruins the
result. Then the chance that everything works is $p^h$. At $p = 0.85$ and $h = 4$ that is 0.52. A system
that works about half the time is not a system.

Now notice the assumption hiding in "a failure at any step ruins the result."
That is true of a **chain**, where step $i+1$ uses step $i$'s output without
checking it. It is not true of a **loop**, where the agent sees what came back
and can go again.

> A bad step in a chain is a **defect**. A bad step in a loop is an **event** —
> if, and only if, something notices it.

The "if and only if" is where the engineering lives. Suppose an agent cannot tell
a useful retrieval from a useless one. Then it is really running a chain with
extra steps. It will do worse than a single retrieval, because every extra step
is another chance to go wrong without anyone knowing. **The grader from
{{ch:rag-corrective}} is the part that turns an agentic loop into a real loop.**
In plain words: a loop helps only if something checks each step.

### Two things that only get worse

**Cost grows quadratically, not linearly.** Each round adds its retrieved chunks
(pieces of documents) to the prompt, and nothing is ever taken out. So round $i$
re-reads everything from rounds $1 \dots i-1$. Twelve steps do not cost twelve
times one step. {{sec:9-practical-example}} measures **48 times**. It is like a
group chat where each new person must first read every earlier message before
replying.

**And the expensive questions are the useless ones.** A question whose answer
exists stops as soon as the answer is found. A question whose answer is missing
*cannot* stop that way. So it runs until it hits whatever limit exists. The
result is adverse selection: 15% of traffic uses **53% of the tokens** and
produces nothing. In plain words: about one question in seven eats more than half
the bill, and gives no answer.

### Stopping

There are three possible rules, and one of them is a trap:

1. **The model says it is done.** This is the cheapest to build and nearly
   everyone ships it. But the model reports what it *believes* it has learned.
   That belief includes every bad step it failed to notice.
   {{sec:9-practical-example}} measures this rule wrecking the system:
   correctness 0.796 → 0.487, harm 0.000 → 0.477.
2. **A hard budget.** Stop after a fixed number of steps. It is safe but blunt.
   It limits the damage, but it pays full price for every dead end.
3. **No progress.** Stop after $m$ retrievals in a row that returned nothing
   new. This costs almost nothing, because a question that is making progress
   never triggers it. It cut the bill by 45% and lowered correctness by only
   0.003.

The lesson to take away: **stop on a signal the model cannot make up.**
Confidence is the model's own story about itself. Progress is a fact about the
retrieved documents, and you can check it from outside.

## 5. Formal Explanation

### 5.1 The loop

$$ s_{t+1} = f\big(s_t,\; R(q_t)\big), \qquad q_{t+1} = \pi(s_{t+1}), \qquad \text{stop when } \sigma(s_t) $$ (eq:retrieval-loop)

Here $s_t$ is the state built up so far, $\pi$ is the *query policy* (the rule
for choosing what to search next), and $\sigma$ is the *termination rule* (the
rule for stopping). Compare this with the dispatch loop in
{{ch:llm-function-calling}} ({{eq:dispatch-loop}}). The only new piece is the
stopping rule, $\sigma$. Yet it carries most of this chapter's failures.

**$\pi$ is the part the research papers improve, and $\sigma$ is the part that
decides whether you can afford the system.**
{{cite:jin2025searchr1}} and {{cite:song2025r1searcher}} learn the query policy $\pi$
with *outcome-based RL*: the model is rewarded only for getting the final answer
right. Both report large gains. Neither makes $\sigma$ cheap.

### 5.2 Chain reliability, and why it does not apply

For a chain of $h$ steps that each depend on the last, {{eq:tool-chain-success}}
gives

$$ \Prob[\text{success}] = p^{\,h} $$ (eq:chain-compounding)

Now add observability $o$. This is the probability that a failed step is
*detected*. Also add a budget $B$, the most steps you allow in total. A detected
failure gets retried. An undetected one is passed along, and the task is lost.
So the task survives all its $h$ hops only if every failure along the way was
caught:

$$ \Prob[\text{success}] \approx \sum_{j \ge 0} \Prob[j \text{ failures, all detected, within budget}] \;\xrightarrow[o \to 1,\; B \to \infty]{}\; 1 $$ (eq:loop-with-recovery)

In plain words: if you catch nearly every failure and have room to retry, success
heads towards certain. At the other end,

$$ o = 0 \;\Longrightarrow\; \Prob[\text{success}] = p^{\,h} $$ (eq:loop-degenerates)

**{{eq:loop-degenerates}} is the important line.** With zero observability the
loop *is* a chain. The compounding objection is exactly right — but it is right
about a system nobody should build. All the value of the loop comes from $o > 0$,
that is, from catching at least some failures.

Look at how {{eq:loop-with-recovery}} changes as you nudge each number, keeping
the depth fixed. This shows where the leverage is. Raising $p$ lowers the
*number* of failures. Raising $o$ changes the *cost* of each failure, from "lose
the task" to "spend one more step". The second is a change in kind. The first is
only a change in amount. That is what {{sec:9-practical-example}} measures. An
everyday picture: proofreading an essay helps more than typing slightly more
carefully, because proofreading turns a fatal typo into a quick fix.

### 5.3 Cost: the quadratic term

Let the prompt at round $i$ hold a fixed base of $B_0$ tokens, plus $c$ tokens
from each of the $i$ retrievals so far. The total input tokens over $s$ steps
are:

$$ T(s) = \sum_{i=1}^{s} \big(B_0 + c\,i\big) = s B_0 + c\,\frac{s(s+1)}{2} = O(s^2) $$ (eq:quadratic-context)

Compare {{eq:tool-loop-cost}}, which grows in a straight line with the number of
calls. The difference is that a retrieval loop *piles up evidence in the prompt*
instead of handing a single result along. At $B_0 = 900$, $c = 1100$, twelve
steps cost 48 times one step, not twelve times.

**There are two consequences.** First, budgeting on the average number of steps
understates the bill. That is because $\mathbb{E}[T(s)] \ne T(\mathbb{E}[s])$ and the function is
*convex* — it curves upwards. In plain words: the cost of the average question is
less than the average cost of the questions, because the long ones are
much more expensive than their length suggests. Second, *context pruning* —
dropping retrievals that later ones have replaced — attacks a *quadratic* term.
That is why pruning matters more here than anywhere else in the book.

### 5.4 Adverse selection

Split questions into two kinds: answerable ones (found at some depth) and dead
ends. Under a rule that only uses a budget:

$$ \mathbb{E}[s \mid \text{answerable}] = \text{small}, \qquad \mathbb{E}[s \mid \text{dead end}] = B $$ (eq:adverse-selection)

So the dead ends' share of *steps* is bigger than their share of traffic. And by
the convexity of {{eq:quadratic-context}}, their share of *tokens* is bigger
still than their share of steps:

$$ \frac{T(B)}{\mathbb{E}[T(s)]} \;\gg\; \frac{B}{\mathbb{E}[s]} $$ (eq:cost-tail-amplification)

**A loop spends most of its money on the questions it cannot answer**, and the
quadratic term makes it worse. Measured: 15% of traffic, 53% of tokens. Picture a
help desk where the callers with unsolvable problems stay on the line longest.

### 5.5 Termination rules, compared

$$ \sigma_{\text{self}}(s_t) = \text{model asserts done}, \qquad \sigma_{\text{budget}}(s_t) = [\,t \ge B\,], \qquad \sigma_{\text{prog}}(s_t) = [\,\text{stale}_t \ge m\,] $$ (eq:termination-rules)

What matters is what each rule can see. Write $\text{felt}_t$
for the progress the model *believes* it has made. Write $\text{hops}_t$ for the
progress it really made. The two differ by exactly the failures nobody caught:

$$ \text{felt}_t - \text{hops}_t \;=\; \#\{\text{failures not detected}\} \;\sim\; (1-o) $$ (eq:felt-versus-real)

$\sigma_{\text{self}}$ depends on $\text{felt}$, the felt progress. So **it takes on the
observability gap directly**. Worse, it takes it on at the very moment the
system commits to an answer. This is {{ch:rag-corrective}}'s *terminal handler*
problem again — a final, irreversible decision — and it is the worst place to
put an unreliable decision-maker.

$\sigma_{\text{prog}}$ depends on the *retrieved sets*, which the *harness* (the
code that runs the loop around the model) can see. The model cannot fake them,
and that is the whole advantage.

$$ \boxed{\text{terminate on state the harness can verify, not on the model's report of it}} $$ (eq:termination-principle)

## 6. Mathematical Foundation

### 6.1 A worked comparison at depth 4

Take $p = 0.85$, $h = 4$. As a chain: $0.85^4 = 0.522$. Roughly a coin flip.

Now run it as a loop with observability $o$ and no limit on the budget. Each hop
is retried until it succeeds, or until a failure slips through unnoticed. The
chance that a hop eventually succeeds is a *geometric series* — a sum where each
term is the previous one times a fixed factor. Here the repeating pattern is
"fail, get caught, retry":

$$ P_{\text{hop}} = \frac{p}{p + (1-p)(1-o)} $$ (eq:hop-with-retry)

which is $p$ at $o = 0$ and $1$ at $o = 1$. In plain words: catch nothing and you
are back to the chain; catch everything and every hop gets through in the end.
Over four hops, $P_{\text{hop}}^4$.

At $o = 0.85$: $P_{\text{hop}} = 0.85 / (0.85 + 0.15 \times 0.15) = 0.9742$, and
$0.9742^4 = 0.901$. **From 0.522 to 0.901 without touching retrieval quality.**
The searcher is just as bad as before. It simply checks its work.

Now try the other investment. Hold $o = 0$ and improve retrieval until $p =
0.95$: $0.95^4 = 0.815$. That is still below the loop with the *worse*
retriever. A ten-point gain in retrieval accuracy is a large, expensive project.
Adding a grader is a prompt and a threshold. In plain words: the cheap fix beats
the expensive one.

> **MATH NOTE:** {{eq:hop-with-retry}} assumes an unlimited budget and that each
> retry is independent of the last. Both assumptions flatter the loop. The
> measured numbers in {{sec:9-practical-example}} come from a simulation with a
> limited budget, and they land close to this prediction. That is the useful
> outcome: the formula is too hopeful, but not by enough to change the decision.
> What *would* change the decision is *correlated* failures — a hop that is hard
> is hard on every attempt. That is the same independence warning as the retry in
> {{ch:rag-corrective}}, one loop deeper.

### 6.2 The cost of a step, in the right units

From {{eq:quadratic-context}} with $B_0 = 900$, $c = 1100$:

$$ T(1) = 2{,}000, \qquad T(4) = 14{,}600, \qquad T(12) = 96{,}600 $$ (eq:token-growth-worked)

So a 12-step question costs $96{,}600 / 2{,}000 = 48.3\times$ a 1-step question.
**Now put a price on a dead end.** A dead end always runs to $B$, the budget
limit. Suppose 15% of questions are dead ends and the rest take about 4 steps on
average. Then:

$$ \frac{0.15 \cdot T(12)}{0.15 \cdot T(12) + 0.85 \cdot T(4)} = \frac{14{,}490}{14{,}490 + 12{,}410} = 0.539 $$ (eq:dead-end-share-worked)

**54% of the bill comes from 15% of the traffic.** That is worked out by hand,
and the simulation confirms it at 53.0%. This is the number to put in a capacity
plan (your forecast of how much compute you will need). It is not the number you
get by multiplying the average step count by the prompt size.

### 6.3 Why a no-progress rule is nearly free

A no-progress rule fires when $m$ steps in a row return nothing new. Take an
answerable question that makes progress at rate $p$. The chance of $m$ stale
steps in a row at any given point is $(1-p)^m$. At $p = 0.85$, $m = 3$ that is
$0.003$, or three chances in a thousand. That is the correctness cost. It matches
the measured drop from 0.796 to 0.793 almost exactly.

$$ \text{cost of } \sigma_{\text{prog}} \approx (1-p)^m, \qquad \text{benefit} = \text{the entire dead-end tail} $$ (eq:no-progress-economics)

**This is a rule whose cost falls fast — geometrically — as $m$ grows, and whose
benefit is at least the dead-end rate.** Choose $m$ from {{eq:no-progress-economics}},
not by gut feeling: $m = 3$ at $p = 0.85$, $m = 4$ if $p$ is lower.

## 7. Internal Mechanics

```mermaid {#fig:agentic-retrieval-loop caption="The loop, with the two components that decide whether it works at all. The grader (eq:loop-degenerates) is what stops the loop being a chain. The progress check (eq:termination-principle) reads the retrieved sets, not the model's opinion, which is why it cannot be fabricated. Note that context only ever grows — that edge is the quadratic term in eq:quadratic-context."}
flowchart TB
    Q["question"] --> S["state: question<br/>+ everything retrieved"]
    S --> P["policy: what to<br/>search for next"]
    P --> R["retrieve"]
    R --> GD{"grader:<br/>is this useful?"}
    GD -->|"no, and DETECTED"| P
    GD -->|"no, UNDETECTED<br/>(the chain case)"| S
    GD -->|"yes"| S
    S --> PR{"progress in last<br/>m steps?"}
    PR -->|"no"| AB["stop: abstain"]
    PR -->|"yes"| ST{"question<br/>answered?"}
    ST -->|"no, budget left"| P
    ST -->|"no, budget spent"| AB
    ST -->|"yes"| G["generate + cite"]
```

### 7.1 Retrieval as a tool

Mechanically, this is the set-up from {{ch:llm-function-calling}}. There is a
`search(query)` tool, a loop, and the model decides when to call the tool.
Everything that chapter said about tool descriptions still applies. Two things
are special to retrieval:

**The tool's result has no fixed size and no fixed shape.** A `get_weather` call
returns a number. A `search` call returns a thousand tokens of prose, and you do
not know if it is useful. That is exactly why you need a grader here and did not
need one there.

**The tool is idempotent, and that is a trap.** *Idempotent* means calling it
again with the same input gives the same output. Call `search` twice with the
same query and you get the same thing back. So a loop that never changes its
query is a loop that never ends. This is {{ch:rag-corrective}}'s
{{eq:retry-independence}} again — but now as a question of whether the loop
finishes at all (a *liveness* property), not of answer quality.

### 7.2 What each iteration must carry

| Carried forward | Why | Cost |
|---|---|---|
| the original question | the model drifts from it | small, constant |
| retrieved chunks | the evidence | **$c$ per step, quadratically** |
| what has been tried | otherwise the query repeats | small |
| what is still unknown | drives the next query | small |

**Only the second row grows dangerously.** That tells you exactly where to fix
things: summarise or drop chunks that newer ones have replaced, and keep the rest
word for word. If you prune the wrong row, you save nothing and the model loses
track of what it was doing.

### 7.3 Progress, defined operationally

"New information" needs a definition the harness can compute. Here are the
options, from cheapest to most expensive:

- **New document ids** in the retrieved set. Each stored document has an id, so
  you just ask whether any id is new. Free, and a good first try.
- **New entities or n-grams** compared with the state so far. Entities are
  named things such as people and places. N-grams are short runs of words. Cheap.
- **Embedding distance.** An *embedding* turns text into a list of numbers so
  that similar texts get nearby numbers. You measure how far the centre (the
  *centroid*) of the new results sits from the state so far. Cheap, and less
  fragile than exact matching.
- **A grader asked "does this add anything the state lacks?"** One extra call to
  a language model (LLM), and the most faithful option.

**Start with document ids.** In the simulation in {{sec:9-practical-example}},
this crude signal captures nearly all of the benefit. The reason is that
dead-end questions keep retrieving the same unhelpful documents over and over.

## 8. Implementation

```python {tier=A name=loop-versus-chain}
"""A loop is not a chain -- but only if its failures are visible.

ch:llm-function-calling's eq:tool-chain-success says h steps at per-step success p
succeed together with probability p^h, and at h=5, p=0.92 that is 0.66. The usual
conclusion is that multi-step retrieval cannot work.

The conclusion is wrong, and the reason matters more than the arithmetic. A CHAIN
compounds because a failed step is passed downstream unnoticed. A LOOP can
observe its own step and retry it. So the compounding penalty is not a property
of having many steps -- it is a property of not being able to SEE a bad step,
which is exactly what ch:rag-corrective's grader provides.

This listing sweeps observability against per-step accuracy and asks which one is
worth buying.
"""
import numpy as np

rng = np.random.default_rng(17)

N_TASK = 40_000
BUDGET = 10                     # total retrieval steps the agent may spend


def run(p_step, observability, budget=BUDGET, depths=(1, 2, 3, 4)):
    """Simulate an agentic retrieval loop.

    Each hop succeeds with probability p_step. A failed hop is DETECTED with
    probability `observability` -- detected failures are retried (costing a step
    from the budget); undetected failures are carried forward silently and the
    task is lost, which is the chain behaviour (eq:loop-degenerates).
    """
    depth = rng.choice(depths, size=N_TASK)
    solved = np.zeros(N_TASK, dtype=bool)
    steps_used = np.zeros(N_TASK, dtype=int)

    for t in range(N_TASK):
        hops_done, steps, alive = 0, 0, True
        while alive and hops_done < depth[t] and steps < budget:
            steps += 1
            if rng.random() < p_step:
                hops_done += 1
            elif rng.random() >= observability:
                alive = False           # silent bad hop: the loop became a chain
        solved[t] = alive and hops_done == depth[t]
        steps_used[t] = steps
    return solved.mean(), steps_used.mean()


print(f"{N_TASK:,} multi-hop tasks of depth 1-4; budget {BUDGET} retrieval steps\n")
print(f"{'p_step':>8}{'chain (o=0)':>14}{'o=0.25':>10}{'o=0.50':>10}"
      f"{'o=0.75':>10}{'o=0.95':>10}{'steps @o=0.95':>16}")
print("-" * 78)

table = {}
for p_step in (0.75, 0.85, 0.92):
    row = {}
    for o in (0.0, 0.25, 0.50, 0.75, 0.95):
        row[o] = run(p_step, o)
    table[p_step] = row
    print(f"{p_step:>8.2f}" + "".join(f"{row[o][0]:>10.3f}" if o else
                                      f"{row[o][0]:>14.3f}"
                                      for o in (0.0, 0.25, 0.50, 0.75, 0.95))
          + f"{row[0.95][1]:>16.2f}")

better_p = table[0.92][0.25][0]
better_o = table[0.75][0.95][0]
print(f"""
Read the first column as the pessimistic claim, and it is correct as far as it
goes: with no observability the loop IS a chain, and success is the product of
per-step successes over the task's depth. At p_step = 0.75 that is
{table[0.75][0.0][0]:.3f}.

Now read across a row rather than down a column. Holding per-step accuracy fixed
at the WORST value in the table, raising observability from 0 to 0.95 takes
success from {table[0.75][0.0][0]:.3f} to {better_o:.3f}. Holding observability
near the bottom and raising per-step accuracy from 0.75 all the way to 0.92 --
a large, expensive improvement in retrieval quality -- reaches only
{better_p:.3f}.

Being able to SEE a bad step is worth more than making bad steps rarer. That is
not a general law, it is a consequence of the loop structure: a detected failure
costs one step from a budget, while an undetected failure costs the task. The
same grader ch:rag-corrective built for a single retry is what converts a
compounding chain into a self-correcting loop, and without it, agentic retrieval
inherits eq:tool-chain-success in full.

Which reverses the usual build order. Teams add iteration first and observability
later, because iteration is the visible feature. The table says the observability
is the load-bearing part, and iteration without it makes things worse -- more
steps, each a fresh chance to go silently wrong.""")
```

The second listing takes the loop as given. It asks what the loop costs, and
when it should stop.

```python {tier=A name=termination-and-cost-tail}
"""Termination, and where an agentic loop actually spends its money.

ch:rag-corrective's loop ran exactly once. Removing that bound is what makes
retrieval agentic, and it introduces a problem a fixed pipeline never had: the
loop has to decide when to stop.

The cost is not evenly distributed. A query whose answer exists is finished when
it is found; a query whose answer is ABSENT never finishes, so it runs to
whatever limit exists. eq:adverse-selection says the queries that consume the
most compute are systematically the ones that will not produce an answer, and
eq:quadratic-context says the token bill grows faster than the step count because
each iteration re-reads everything the previous ones retrieved.

This listing measures both, and prices three termination policies.
"""
import numpy as np

rng = np.random.default_rng(53)

N_QUERY = 40_000
UNANSWERABLE = 0.15         # share of queries whose answer is not in the corpus
P_STEP = 0.85               # a retrieval step makes progress
OBSERVABILITY = 0.85        # a bad step is noticed (ch:rag-corrective's grader)
BUDGET = 12
NO_PROGRESS_LIMIT = 3       # consecutive steps with no new information
P_DECLARE = 0.30            # chance the model calls itself finished, per step

BASE_TOKENS = 900           # instructions, question, scratchpad
STEP_TOKENS = 1100          # what each retrieval adds, and never removes


def tokens_for(steps):
    """eq:quadratic-context: iteration i re-reads every earlier retrieval, so
    the bill is the SUM of growing prompts, not steps x prompt."""
    return steps * BASE_TOKENS + STEP_TOKENS * steps * (steps + 1) // 2


def simulate(policy):
    depth = rng.choice((1, 2, 3, 4), size=N_QUERY)
    dead_end = rng.random(N_QUERY) < UNANSWERABLE

    correct = np.zeros(N_QUERY, dtype=bool)
    harmful = np.zeros(N_QUERY, dtype=bool)     # answered, and wrong
    steps_used = np.zeros(N_QUERY, dtype=int)

    for t in range(N_QUERY):
        # `hops` is real progress; `felt` is what the agent BELIEVES it has,
        # and the two diverge exactly when a bad step goes unnoticed
        # (eq:felt-versus-real).
        hops, felt, steps, stale, alive, answered = 0, 0, 0, 0, True, False
        while steps < BUDGET:
            steps += 1
            if (not dead_end[t]) and rng.random() < P_STEP:
                hops, felt, stale = hops + 1, felt + 1, 0
            elif rng.random() < OBSERVABILITY:
                stale += 1                      # noticed: nothing was learned
            else:
                felt, stale = felt + 1, 0       # NOT noticed: false progress
                if not dead_end[t]:
                    alive = False               # and wrong information carried on
            if alive and not dead_end[t] and hops >= depth[t]:
                answered = True
                break
            if policy == "self-report" and felt >= 1 and rng.random() < P_DECLARE:
                # The model declares itself finished, on `felt` rather than on
                # `hops` -- it cannot see the difference, which is the point.
                answered = True
                break
            if policy == "no-progress" and stale >= NO_PROGRESS_LIMIT:
                break
        steps_used[t] = steps
        if answered:
            ok = alive and (not dead_end[t]) and hops >= depth[t]
            correct[t] = ok
            harmful[t] = not ok
    return correct, harmful, steps_used, dead_end


print(f"{N_QUERY:,} queries, {UNANSWERABLE:.0%} with no answer in the corpus. "
      f"Budget {BUDGET} steps,\np_step {P_STEP}, observability {OBSERVABILITY}. "
      f"Prompt grows by {STEP_TOKENS} tokens per iteration.\n")
print(f"{'termination':<16}{'correct':>9}{'harm':>8}{'abstain':>9}"
      f"{'mean':>8}{'p95':>7}{'Mtok':>9}{'% tok on dead ends':>21}")
print("-" * 87)

for policy in ("budget only", "self-report", "no-progress"):
    correct, harmful, steps, dead = simulate(policy)
    tok = tokens_for(steps)
    print(f"{policy:<16}{correct.mean():>9.3f}{harmful.mean():>8.3f}"
          f"{1 - correct.mean() - harmful.mean():>9.3f}"
          f"{steps.mean():>8.2f}{np.percentile(steps, 95):>7.0f}"
          f"{tok.sum() / 1e6:>9.1f}{tok[dead].sum() / tok.sum():>20.1%}")

print(f"""
Start with the last column, because it is the one that shows up on an invoice.
Dead ends are {UNANSWERABLE:.0%} of the traffic and, under a budget-only policy,
53% of the token spend -- for output that cannot exist, because the answer is not
in the corpus. That is eq:adverse-selection stated as a bill: a loop runs until
it succeeds or until it is stopped, so the queries that never succeed are exactly
the queries that run longest. Fifteen per cent of the traffic, more than half the
compute, none of the answers.

eq:quadratic-context is what turns a bad ratio into a worse one. Each iteration
re-reads every earlier retrieval, so a {BUDGET}-step query does not cost
{BUDGET} times a 1-step query -- it costs {tokens_for(BUDGET) / tokens_for(1):.0f}
times as much. The dead ends' share of TOKENS is therefore far above their share
of STEPS, and a capacity plan built on mean step count is wrong in the expensive
direction.

Self-report is the policy most agent frameworks ship, and it is the worst row in
the table. Letting the model declare itself finished halves the bill and destroys
the system: correct answers fall from 0.796 to 0.487 and harm rises from 0.000 to
0.477. The mechanism is in the simulation: the model decides on `felt` progress,
which includes the bad steps it failed to notice, so it stops early on real
questions and fabricates answers on dead ends. Note that it does not even fix the
cost problem it was reached for -- the dead ends' share is 56.5%, HIGHER than
under a plain budget. This is ch:rag-corrective's terminal-handler problem wearing
a different hat: an unreliable decider handed an irreversible action.

The no-progress detector is the cheap fix, and cheap is an understatement.
Stopping after {NO_PROGRESS_LIMIT} consecutive steps that retrieved nothing new
holds correctness at 0.793 against budget-only's 0.796 -- a difference of three
thousandths -- while cutting the token bill by 45% and the dead ends' share from
53.0% to 17.6%. It costs nothing because a query that is making progress never
triggers it.

Look at what the detector measures, because that is the transferable part. Not
whether the agent is CONFIDENT, which it always is and which the self-report row
shows is worthless. Whether it is LEARNING ANYTHING -- which is a property of the
retrieved set, visible from outside the model, and cheap to check. Terminate on
the checkable signal, never on the model's own account of itself.""")
```

## 9. Practical Example

**Observability against accuracy.** The first column reproduces the gloomy claim
exactly. With zero observability the loop *is* a chain. Tasks needing 1 to 4
hops, at $p = 0.75$, succeed 0.515 of the time. That is {{eq:loop-degenerates}}.

Now read across the table instead of down. **Keep retrieval quality at the worst
value in the table, and raise observability from 0 to 0.95. Success goes from
0.515 to 0.960.** Now keep observability near the bottom and raise retrieval
quality all the way from 0.75 to 0.92 — a large, costly project. Success reaches
only **0.856**.

**Seeing a bad step is worth more than making bad steps rarer.** The reason is
built into the structure, not a quirk of the data. A detected failure costs one
step from the budget. An undetected one costs the whole task. {{eq:hop-with-retry}}
predicted 0.901 for the case $p = 0.85$, $o = 0.85$. The simulation with a
limited budget gives 0.898. The formula is a little too hopeful, but not in a way
that changes any decision.

> **IMPORTANT:** This reverses the order in which these systems are usually
> built. Iteration is the feature people can see, so it gets built first. The
> grader looks like plumbing, so it gets put off. The table says the opposite.
> The grader carries the weight, and iteration without it actually makes things
> worse: more steps, each a fresh chance to go wrong without anyone noticing.
> **If you are adding a loop to a RAG system that has no retrieval grader, add
> the grader instead and stop there.**

**Where the money goes.** Dead ends are 15% of traffic. Under a budget-only rule
they take **53.0% of the token spend** — for answers that cannot exist. That is
{{eq:adverse-selection}} written as a bill. {{eq:cost-tail-amplification}}
explains why it is worse than their share of steps: a 12-step question costs
**48×** a 1-step question, not 12×. A capacity plan built on the average step
count is wrong, and wrong in the expensive direction. {{eq:dead-end-share-worked}}
predicted 53.9% by hand. The simulation gives 53.0%.

**Self-report is the worst rule in the table.** Letting the model say it is
finished halves the bill, but it wrecks the system: correctness **0.796 →
0.487**, harm **0.000 → 0.477**. In plain words: about half the answers become
wrong or harmful. The mechanism is {{eq:felt-versus-real}}. The model decides on
*felt* progress, which counts the bad steps it never noticed. So it stops too
early on real questions, and it makes up answers on dead ends.

**And it does not even fix the cost problem it was chosen to fix.** The dead
ends' share rises to 56.5%, above the plain budget's 53.0%. This is
{{ch:rag-corrective}}'s terminal-handler problem in a new place. An unreliable
decision-maker is given a choice that cannot be undone, at the moment when the
stakes are highest.

**The no-progress detector costs almost nothing.** Correctness is **0.793**,
against 0.796 for budget-only. That is a difference of three thousandths —
exactly what the $(1-p)^m = 0.003$ in {{eq:no-progress-economics}} predicts.
Meanwhile it cuts the token bill by **45%**, and it cuts the dead-end share
from 53.0% to **17.6%**.

The lesson that carries over is *what* the detector reads. It does not read
whether the agent is confident. The agent is always confident, and the
self-report row shows what that is worth. It reads whether the agent is
*learning anything*. That is a fact about the retrieved sets. The harness can
see it, and **the model cannot fake it**. {{eq:termination-principle}}.

## 10. Production Considerations

**Build the grader before the loop.** {{eq:loop-degenerates}}. A loop without
observability is just a chain with a bigger bill.

**Stop on progress, not on the model's word**
({{eq:termination-principle}}). Choose $m$ from {{eq:no-progress-economics}}.

**Keep a hard budget anyway**, as a safety net under the progress rule. Use two
independent stopping conditions, because each one covers the other's failures.

**Prune the context between rounds.** {{eq:quadratic-context}} is the only
quadratic term in the system, and you can attack it. Drop retrievals that later
ones replaced. Keep the question and the still-open sub-questions word for word.

**Log these for every question: step count, grader verdicts, progress signal,
and the reason the loop stopped.** Without the stop reason you cannot tell a
working loop from a *thrashing* one (one that spins without getting anywhere).
Both just look like "some questions take longer".

**Alert on the whole spread of step counts, not on the average.** A *bimodal*
spread — two humps, one for quick answers and one for budget-length dead ends —
is healthy, and {{eq:adverse-selection}} predicts it. A rising *mode* (the most
common step count creeping up) means the loop is getting worse.

**Change the query each round, or the loop cannot end.** Search is idempotent,
so a repeated query gives a repeated result.

**Put the timeout on the whole loop.** Timeouts on each call do not limit
$\sum_i T_i$, the total time over all calls. The p95 latency (the delay that 95%
of requests stay under) is roughly $B \times$ the p50 (the median delay).

**Cache retrievals inside a loop.** The same query comes up often. A cache hit
also works as a progress signal, because a repeat is evidence of no progress.

## 11. Common Mistakes

**Adding iteration without observability.** This is the single most costly
mistake, and the table puts a number on it.

**Trusting the model when it says "I have enough information".**
{{eq:felt-versus-real}}.

**Budgeting on the average number of steps.** {{eq:quadratic-context}} curves
upwards, so the average step count does not give you the average cost.

**Never pruning context.** Then a ten-step question pays for fifty-five
retrievals' worth of tokens (1 + 2 + … + 10 = 55).

**Letting the loop repeat a query.** It cannot end and it cannot learn anything.

**No handling for dead ends.** Then 15% of traffic quietly eats half the compute.

**Using an agentic loop where planned decomposition would do.** If you can
predict the depth from the question, {{ch:rag-query-understanding}} does the same
work at a known cost.

**Testing only on answerable questions.** This hides the entire cost tail, and
the whole question of when the system should decline to answer (*abstain*).

## 12. Failure Modes

**Silent steps piling up.** Observability is lower than you assumed. The agent
confidently finishes tasks built on wrong in-between facts. Symptom: high
reported success, low success when a human audits the answers. Detect it by
grading the in-between steps, not just the answers.

**Query oscillation.** The agent flips between two wordings of its query forever.
Symptom: a high step count and the same document ids again and again. The
progress detector catches this, which is one more reason to have one.

**Context overflow in the middle of the loop.** {{eq:quadratic-context}} grows
past the model's context window (the most text it can read at once) at step
$k$. The earliest retrievals — often the most relevant — are dropped without
warning ({{ch:llm-long-context}}). Symptom: quality falls as step count rises.

**Stopping too early on multi-hop questions.** Self-report fires after hop 1 of
3, and the answer is confidently incomplete. Symptom: harm concentrated on deep
questions.

**Cost blowup after a corpus change.** You re-index the documents (the *corpus*),
and retrieval quality drops. More steps fire, the quadratic term magnifies them,
and the bill doubles. Nobody links the bill to the change.

**The loop "succeeds" on a dead end.** The agent stops and answers a question
whose answer is not in the corpus. In the self-report row this is 47.7% harm.
It is the most damaging failure here, because it looks like the system working.

**Evaluation leaking into the stopping rule.** The test harness stops the loop
when the answer is found — which needs you to already know the answer. Offline
results look excellent, and production cannot repeat them, because in production
nobody knows the answer in advance.

## 13. Alternatives

| Alternative | What it trades | When it wins |
|---|---|---|
| Planned decomposition ({{ch:rag-query-understanding}}) | adaptivity | depth predictable from the question — most of the time |
| Graph traversal ({{ch:rag-graph}}) | build cost, extraction accuracy | hub entities, {{eq:degree-crossover}} |
| Single retrieval with large $k$ | precision, {{eq:u-shape}} | shallow questions; often enough |
| One corrective retry ({{ch:rag-corrective}}) | depth beyond 2 | most production traffic |
| FLARE ({{cite:jiang2023flare}}) | more calls during generation | long generations |
| Learned policy ({{cite:jin2025searchr1}}) | training infrastructure | high volume, stable domain |

**The first and fourth rows deserve more weight than they usually get.** In most
real systems, the questions are mostly depth-1: one lookup answers them. Suppose
a system loops on all of them just to serve a 5% multi-hop tail. Then it pays
the {{eq:quadratic-context}} price on everything. **Route by predicted depth**
({{ch:rag-corrective}}'s {{eq:router-breakeven}}), and loop only where looping
is needed. In plain words: do not send every letter by courier because a few are
urgent.

## 14. Evaluation

**Report the spread of step counts, not the average.** By design it has two
humps.

**Grade the in-between steps, not only the final answers.** Multi-hop datasets
that label the supporting facts ({{cite:yang2018hotpotqa}}) exist for exactly
this.

**Use data that resists shortcuts.** {{cite:trivedi2022musique}} was built
because much apparent multi-hop skill is really single-hop *shortcut
exploitation* — the model finds the answer in one lookup by a lucky match. A loop
tested on questions like that will look like it is working when it is not
looping usefully at all.

**Measure observability directly.** Take a labelled sample. How often does the
grader correctly flag a useless retrieval? {{sec:9-practical-example}} says this
is the number that matters most.

**Report cost per *answered* question and cost per *abandoned* question
separately.** The blended number hides {{eq:adverse-selection}}.

**Include dead ends in the test set at their real rate.** Otherwise your cost
model is fiction.

**Record why each loop stopped.** What fraction stopped on progress, on budget,
or on self-report? A shift in that mix is the earliest sign that something is
getting worse.

## 15. Advanced Concepts

**Learned retrieval policies.** {{maturity:EMERGING}} {{cite:jin2025searchr1}}
and {{cite:song2025r1searcher}} train $\pi$ with outcome-based RL. Two groups,
two recipes, the same conclusion within a week of each other. That agreement is
worth more than either result alone. Notice what is *not* learned: $\sigma$ and
the cost tail are still engineering problems.

**Retrieval mixed into generation.** {{maturity:EMERGING}}
{{cite:jiang2023flare}} triggers a retrieval whenever the model is unsure about
its next sentence. That makes the loop continuous instead of turn by turn. It
suits long pieces of writing, and it multiplies {{eq:quadratic-context}} by the
number of sentences.

**Context pruning as a core component.** {{maturity:EMERGING}} The quadratic term
is the only cost in the pipeline that grows faster than a straight line. So
summarising or dropping replaced retrievals is worth more per line of code than
almost anything else here. Yet it is barely studied compared with policies.

**The recoverability principle, one level up.** {{ch:rag-corrective}} argued for
recoverable handlers (ones that can be undone) over terminal ones. This chapter
shows the same argument decides whether a many-step system compounds its errors.
**Unreliable steps are affordable exactly when they are observable and
undoable.** That is also why {{part:17}}'s agents may retry reads but not
writes: reading twice is harmless, but sending the same payment twice is not.

**Where this stops being retrieval.** {{maturity:EMERGING}} Once the loop calls
tools other than search, keeps memory across sessions, or takes actions with
side effects in the world, the analysis here is still needed but no longer
enough. {{part:17}} takes over from there, and {{ch:ag-termination}} widens
{{eq:termination-principle}} to agents in general.

## 16. Connection to Previous Chapters

{{ch:llm-function-calling}}'s {{eq:tool-chain-success}} is the objection this
chapter answers. Its {{eq:tool-loop-cost}} is the cost model that
{{eq:quadratic-context}} corrects: retrieval piles up in the prompt, while a
normal tool result does not. {{ch:rag-corrective}}'s grader turns out to be the
part the whole chapter depends on ({{eq:loop-degenerates}}). Its argument about
terminal versus recoverable handlers comes back as
{{eq:termination-principle}}. {{ch:rag-query-understanding}}'s decomposition is
the static alternative, and it is cheaper whenever depth is predictable.
{{ch:rag-graph}}'s traversal is the other answer to multi-hop questions, and its
{{eq:path-reliability}} is {{eq:chain-compounding}} on a graph.
{{ch:llm-long-context}} governs what happens as the prompt grows.
{{part:17}} picks up where this chapter stops.

## 17. Exercises

1. Derive {{eq:hop-with-retry}} and state its assumptions. Which assumption
   flatters the loop the most?
2. Using {{eq:quadratic-context}}, compute the token cost of an 8-step loop at
   $B_0 = 1200$, $c = 1500$. Compare it with $8 \times$ the single-step cost.
3. In `loop-versus-chain`, add correlated hop difficulty: a hard hop stays hard
   on every retry. How much of the observability advantage survives?
4. Reduce `BUDGET` to 5 in the same listing. Which cells change most, and why
   those ones?
5. In `termination-and-cost-tail`, sweep `NO_PROGRESS_LIMIT` from 1 to 6. Plot
   correctness against cost. Compare the *knee* (the point where the curve bends
   sharply) with {{eq:no-progress-economics}}.
6. Add context pruning to the same listing: keep at most four retrievals. What
   happens to cost? What would it cost in correctness?
7. Raise `UNANSWERABLE` to 0.35. At what dead-end rate does budget-only spend
   more than 75% of its tokens on dead ends?
8. Design the observability measurement for a real system. What do you label,
   and how many examples? What is the resulting *confusion matrix* (the table of
   right and wrong grader verdicts) used for?

## 18. Interview Questions

1. What separates agentic retrieval from planned decomposition?
2. Why does $p^h$ not apply to a loop?
3. What is step observability, and why does it matter more than step accuracy?
4. Why is an agentic loop's token cost quadratic?
5. Why do unanswerable questions take up most of the compute bill?
6. Why is "the model says it is done" a bad stopping rule?
7. Design a progress signal the model cannot fake.
8. Your agentic RAG p99 latency is 40× its p50 latency. Explain why, and fix it.
9. When would you not use an agentic loop?
10. How would you evaluate a multi-hop retrieval system, and on what data?

## 19. Research Questions

1. {{eq:hop-with-retry}} assumes independent retries. How should the analysis
   change when hop difficulty is correlated? Can you measure that correlation
   from production logs?
2. Is there a principled context-pruning policy — a rule for which retrievals to
   drop at step $i$ — that provably keeps the question answerable while limiting
   {{eq:quadratic-context}}?
3. RL-trained policies improve $\pi$. Can $\sigma$ be learned at the same time,
   against a goal that also counts cost, so the model learns when to give up?
4. In principle you can spot dead ends after a few steps. Is there a cheap early
   classifier for them, and how much of {{eq:adverse-selection}} would it win
   back?
5. Observability is measured against labelled retrieval quality. Is there a
   *self-supervised* proxy — a signal you can get without human labels — that
   tracks it closely enough to tune against?

## 20. Chapter Summary

**Agentic retrieval's defining property is that the number of rounds is not
known in advance.** Every difficulty in this chapter follows from that. Cost has
no ceiling, delay has no ceiling, and the system needs a stopping rule that fixed
pipelines never needed.

**A loop is not a chain, but only if its failures are visible.**
{{eq:chain-compounding}}'s pessimism is exactly right at zero observability
({{eq:loop-degenerates}}) and wrong otherwise. A detected failure costs one step.
An undetected one costs the whole task. Measured: at the *worst* per-step
accuracy in the table, adding observability took success from **0.515 to
0.960**. At low observability, a large improvement in retrieval quality reached
only **0.856**. **Seeing a bad step is worth more than making bad steps rarer.**
So the grader from {{ch:rag-corrective}} is what makes agentic retrieval work.
Building the loop first means building the expensive half.

**The cost is quadratic and falls hardest on the wrong questions.** Each round
re-reads every earlier retrieval ({{eq:quadratic-context}}). So twelve steps cost
**48×** one step, not 12×. And the questions that run longest are the ones with
no answer: **15% of traffic, 53% of tokens, zero answers**
({{eq:adverse-selection}}). {{eq:dead-end-share-worked}} predicts that figure by
hand to within a point.

**The stopping rule must read a signal the model cannot make up.** Self-report is
the rule most frameworks ship, and it was the worst row measured: correctness
**0.796 → 0.487**, harm **0.000 → 0.477**. That happens because the model decides
on *felt* progress, which includes the failures it did not notice
({{eq:felt-versus-real}}). It did not even reduce the dead-end share. The
no-progress detector kept correctness at **0.793** while cutting the bill by
**45%** and the dead-end share to **17.6%**. Its small cost was exactly the
$(1-p)^m$ that {{eq:no-progress-economics}} predicts.

**Confidence is the model's story about itself. Progress is a fact about the
retrieved set.** {{eq:termination-principle}} — stop on the second one.

And here is the idea worth keeping beyond this part of the book: **unreliable
steps are affordable exactly when they are observable and undoable.** That one
sentence explains this chapter. It explains {{ch:rag-corrective}}. And it is what
{{part:17}} builds on.

## 21. Further Reading

Start with {{cite:trivedi2023ircot}}. It is the clearest account of why
single-shot retrieval fails on multi-hop questions, and the direct ancestor of
everything here.
Read {{cite:yao2023react}} for the loop itself. Every alternative is described
in comparison with it.
{{cite:jiang2023flare}} makes retrieval continuous instead of turn by turn.
{{cite:asai2023selfrag}} builds the observability signal into the model itself.
Read {{cite:jin2025searchr1}} and {{cite:song2025r1searcher}} together for
learned policies. Their value is that two groups reached the same conclusion
independently, within a week.
{{cite:yang2018hotpotqa}} gives supporting-fact labels that let you score the
*steps*. {{cite:trivedi2022musique}} shows why a multi-hop benchmark that can be
solved by shortcuts will flatter a loop that is not looping usefully.
{{cite:gao2023ragsurvey}} places all this under "modular RAG". {{part:17}}
carries on past retrieval.
