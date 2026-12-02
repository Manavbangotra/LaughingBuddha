---
id: as-graph
number: 165
part: XVIII
tier: full
status: draft
requires: [path-explosion, statistical-correctness-argument, tail-mass-decides]
provides: [graph-bounds-the-paths, graph-surrenders-the-tail,
           branch-count-is-an-exponent, escape-hatch-unbounds-again,
           graph-is-a-router-over-paths, readability-is-the-real-benefit]
citations: [cemri2025mast, liu2024agentbench, zhou2024webarena, yao2023react,
            greshake2023indirect, du2023debate]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- State the one property a graph gives you that a loop cannot, and price that property in tests.
- Show that a graph's testability advantage is largest exactly where an agent's behaviour is most
  varied.
- Explain why a graph loses to a free loop even when no requests fall outside its drawn routes.
- Compute what the number of branches does to reliability.
- Say what an *escape hatch* (a fallback route out of the graph) does to the property the graph
  was adopted for.

## 2. Why This Matters

*Graph orchestration* means you draw the agent's control flow in advance as a graph: boxes for
steps, arrows for the moves between them. It is usually sold on reliability. The flow is
declared, so the system does what you drew. {{sec:9-practical-example}} finds the opposite with
its settings. Take the case of *zero* tail mass. (The *tail* is the set of unusual requests that
no drawn route fits. Zero tail mass means every request fits a route.) That is where the graph
should be at its strongest. Yet the graph scores $66.1\%$ against a free loop's
$75.1\%$.

The reason is that a graph does not remove the model's uncertainty. It *moves* it. The question
changes from "which action?" to "which arrow?" — and choosing an arrow is still a classification
the model makes. Three branch points, each right $96\%$ of the time, give $88.5\%$ before any
step has even run. And **branch count is an exponent**: the errors multiply. Ten branches at
$90\%$ takes the graph down to $25.9\%$.

What a graph does give you is real, and it is just one thing. It puts a limit on the set of
possible paths. Six nodes with two edges each give $32$ paths. A $400$-case test suite covers
all of them. Compare that with $43$ million paths for a loop running up to 16 steps. **That is a
property; everything else about graph orchestration is a convenience.**

But the advantage is smaller than those path counts suggest. And it is largest in the wrong
place. Recall the correction from {{ch:ag-what-is-an-agent}}: paths are wildly unequal in how
often they happen, so what matters is *mass* (the share of real runs covered), not the count of
paths. With that correction, a loop with a horizon of 10 steps already covers $81.1\%$ of runs
with $400$ tests. And the gap grows exactly as behaviour gets *more varied*. When runs are spread
out (low concentration), the graph covers $90.0\%$ of mass and the loop covers $12.7\%$.
**A graph's testability advantage is largest exactly where you wanted an agent.**

Then comes the cost this chapter was written to measure. A graph can only run routes its author
drew. So it is the router from {{ch:ag-what-is-an-agent}}, with a bigger list of routes you can
write down. At $50\%$ tail mass it scores $33.2\%$, against the loop's $65.5\%$. And the obvious
fix is an escape hatch that hands odd requests to a free loop. But that turns the limited path
set back into an unlimited one, exactly as often as the hatch is used.

## 3. Prerequisites

You need two results from {{ch:ag-what-is-an-agent}}: the *path explosion* (a free loop can take
a huge number of paths) and the correction that counts mass instead of paths. This chapter
applies both to a different control structure.

Its tail-mass arithmetic ({{eq:tail-mass-decides}}) is reused by the second listing in
{{sec:9-practical-example}}. A graph is a router over paths, so the same equation applies.

From {{ch:as-multi-agent}} you need one observation: a count that sits in an exponent is a
first-order design choice — one of the most important numbers in the design. There, it was the
number of handoffs. Here, the number of branches plays that part.

## 4. Intuitive Explanation

A graph orchestration declares the control flow in advance. *Nodes* are steps. *Edges* are the
moves between steps. Conditions on the edges decide which move happens. The model still does the
work inside each node. What changes is that the *order* of steps is drawn beforehand rather than
chosen freely.

The appeal is obvious, and it really is about testing. A free loop can produce any sequence of
actions its *horizon* (its maximum number of steps) allows. That is an astronomically large set.
{{ch:ag-what-is-an-agent}} counted half a million paths at a horizon of twelve. A graph can only
produce the routes its edges allow. You can list that set, put it in a test plan, and tick each
one off.

That is a real property, and it is the only one. Everything else people credit to graphs —
clearer code, better observability, easier onboarding of new team members — comes from having
written the flow down. Any other explicit way of writing it down would give you the same.

Now three things complicate the picture. They come in order of rising importance.

**The path count overstates the problem it solves.** Paths are not equally likely. Most of a
loop's huge path set is outcomes that almost never happen. A few hundred tests already cover most
real runs. So the fair comparison is not $32$ against $43$ million. It is $100\%$ mass coverage
against $77\%$. That is a meaningful difference, but not a difference in kind. In plain words:
the graph lets you test every run, while the loop lets you test about three runs in four.

**And the advantage sits in the wrong place.** The graph's lead is largest when behaviour is
varied — when runs spread over many routes instead of bunching on a few. But varied behaviour is
what an agent is *for*. If your runs bunch on a handful of routes, the loop is nearly as testable
as the graph, and you might as well have written a fixed *workflow* (a set sequence of steps).
If they do not bunch, the graph's routes will not cover them.

**And the branches are their own source of error.** This is the one the chapter did not expect.
Every branch point in a drawn route is a decision, and the model makes it. Picking the right edge
is not free. It is a classification over a set the author fixed. That is a different problem from
choosing an action, but not obviously an easier one. A route with three branches, each right
$96\%$ of the time, has already lost $11.5\%$ before any node runs. Graphs with lots of branches
pay this on every request.

So the graph's declared control flow does not remove the model's judgement. It moves the
judgement to the edges, and the errors add up. That is why {{sec:9-practical-example}} finds the
graph behind a free loop even in its best case.

The last idea is what happens when you notice the tail problem and add an escape hatch: a
fallback that hands requests with no matching route to a free agent. It works, in the sense that
the tail now gets handled. But it dissolves the property you bought the graph for. The runs that
take the hatch cannot be listed. And they are the unusual ones — which {{ch:ag-what-is-an-agent}}
noted are the ones with the biggest consequences.

You end up with a testable core and an untestable edge region, and the edge region is where the
interesting failures live. That is a reasonable position to take. But you should state it plainly
as that, not describe it as "a graph with a fallback".

## 5. Formal Explanation

Now in symbols. A free loop has $m$ possible outcomes per step and a horizon of $k$ steps. Its
set of reachable paths has size $m^k$. A graph has $n$ nodes, and each node has $b$ outgoing
edges (its *branching factor*):

$$|\Pi_{\text{loop}}| = m^{k}, \qquad |\Pi_{\text{graph}}| = b^{\,n-1}$$ (eq:graph-bounds-the-paths)

Both grow exponentially. The difference is that the author controls the graph's exponent, and
nobody controls the loop's. That is the whole structural difference. It is why a graph is a
*bound* (a limit), not an improvement.

The usual coverage of a test suite with $T$ tests is $\min(T, |\Pi|)/|\Pi|$ — the share of all
paths you tested. That is the wrong statistic. Following {{eq:statistical-correctness-argument}},
use mass instead:

$$M(T) = \sum_{j=1}^{T}\pi_{(j)}, \qquad \pi_{(j)} \propto j^{-s}$$ (eq:mass-under-skew)

Here $s$ is the concentration of run probability: how strongly real runs bunch onto a few paths.
$\partial M/\partial s > 0$ for both shapes. In plain words: for both graph and loop, more
bunching means better coverage. But the loop's coverage rises faster. So the graph's advantage
$M_{\text{graph}} - M_{\text{loop}}$ *shrinks* as runs bunch up.
{{sec:9-practical-example}} measures the gap at $77.3$ points when $s = 0.6$, and at $0.0$
when $s = 2.2$.

**The graph's testability advantage is largest at low concentration.** That is exactly the
situation where the loop's flexibility is being used.

Now reliability. Say a drawn route has $\beta$ branch points. Each is taken correctly with
probability $p_e$. The route also has $k_h$ steps, each succeeding with probability $p$:

$$S_{\text{graph}} = h \cdot p_e^{\,\beta} \cdot p^{\,k_h}, \qquad S_{\text{loop}} = h\,p^{\,k_h} + (1-h)\,p^{\,k_t}$$ (eq:branch-count-is-an-exponent)

Here $h$ is the *head mass*: the share of requests that fit a drawn route. There are two
differences. The graph carries a $p_e^{\beta}$ factor that the loop does not. The loop carries a
tail term that the graph does not.

So the graph wins only when:

$$p_e^{\,\beta} \;>\; 1 + \frac{(1-h)\,p^{\,k_t}}{h\,p^{\,k_h}}$$ (eq:graph-is-a-router-over-paths)

The right-hand side is bigger than one for any $h < 1$. The left-hand side is at most one.
**The graph cannot win on this comparison at any positive tail mass.** At zero tail mass it wins
only if $p_e = 1$, meaning it never picks a wrong edge. That is the formal version of the first
row in {{sec:9-practical-example}}.

Finally, the escape hatch. Suppose a fraction $e$ of runs leave the graph for a free loop. Then
the share of behaviour you can still list is:

$$\text{enumerable} = 1 - e$$ (eq:escape-hatch-unbounds-again)

This is a straight line, and it is unforgiving. A hatch used on $15\%$ of runs leaves $85\%$ of
behaviour listable. And those $15\%$ are, by design, the runs no route expected.

## 6. Mathematical Foundation

Here are three results you can pull out of the formulas.

**Branch reliability should be measured, and it almost never is.** In
{{eq:branch-count-is-an-exponent}}, $p_e$ is a classification accuracy over the edges at each
node. You can measure it straight from traces. At each branch, ask: did the run take the edge a
human would have chosen? {{sec:9-practical-example}} shows $p_e = 0.90$ with ten branches taking
the graph to $25.9\%$. So this is a first-order number.

**Branch count is a design choice inside an exponent, like handoff count.** From
{{eq:branch-count-is-an-exponent}}, $\partial \log S/\partial \beta = \log p_e$. In plain words:
each extra branch multiplies success by the same factor, so each one costs the same share. A graph
rebuilt with fewer, wider decision points is strictly better than one with many narrow ones at the
same $p_e$. Yet when a graph sends a request the wrong way, the instinct is to add more
conditions. That makes it worse.

**The escape-hatch trade can be measured, and you should state it.** From
{{eq:escape-hatch-unbounds-again}}, a system with a hatch can claim testability of
$1 - e$ and the capability of the full loop. People usually report only the first. That is
misleading, because the uncovered $e$ is the unusual behaviour.

**And the tail is given up completely, not just served worse.** Read
{{eq:branch-count-is-an-exponent}} again. $S_{\text{loop}}$ carries a $(1-h)$ term and
$S_{\text{graph}}$ carries none. A request with no route has no path, so it adds nothing. That
caps the graph's success at the head mass:

$$S_{\text{graph}} = h \cdot p_e^{\,\beta} \cdot p^{\,k_h} \;\le\; h$$ (eq:graph-surrenders-the-tail)

The two sides are equal only at $p_e = p = 1$. **Perfect branching and perfect steps still lose
the tail.** So a graph's ceiling is set by the mix of requests coming in, not by how well it is
engineered. That is why {{sec:7-internal-mechanics}} argues the fair comparison is against what a
loop does with that same $(1-h)$, not against how reliable the loop is on the head paths.

One warning about this model. It assumes a graph's nodes are as reliable per step as a loop's
steps. That is generous to the loop in one way and to the graph in another. A node with a
narrower job may well run more reliably. That is the specialisation argument from
{{ch:as-multi-agent}}, which found retries eating that advantage. And a loop that can go back to
a step has retries that a rigid graph lacks. Both corrections are small next to
$p_e^{\beta}$.

## 7. Internal Mechanics

### 7.1 Where the model still decides

```mermaid {#fig:graph-decisions caption="A graph moves the model's judgement from the action to the edge. The dashed decisions are the ones a graph adds; they do not exist in a free loop."}
flowchart TD
    A[start] --> B[node: fetch]
    B --> C{edge condition}
    C -- path 1 --> D[node: transform]
    C -- path 2 --> E[node: escalate]
    D --> F{edge condition}
    F -- path 1 --> G[node: write]
    F -- path 2 --> E
    C -.model decides.-> C
    F -.model decides.-> F
```

The dashed notes are the point. A graph does not remove judgement. It schedules it.

### 7.2 What makes an edge condition reliable

The same things that make a tool call reliable ({{ch:ag-tool-calling}}), for the same reason. An
edge condition is a classification over a fixed, listed set.

**Fewer alternatives per branch.** A three-way branch is easier than a nine-way one. That argues
for stacking decisions in layers (hierarchy) rather than spreading them wide (breadth).

**Distinguishable conditions.** The overlap result from {{ch:ag-tool-calling}} carries over. If
two edges have conditions that describe similar situations, the model will confuse them. And
lists of edges pile up over time, the same way lists of tools do.

**Structural conditions where possible.** Some edges depend on a typed field — the status is
`failed`, or the record exists. Such an edge has $p_e = 1$, because it is a plain check, not a
guess. An edge that depends on a judgement does not.
**The cheapest way to raise $p_e$ is to make conditions checkable rather than
inferable.** Most graph frameworks allow both kinds without telling them apart.

### 7.3 The escape hatch, honestly

A hatch is the right design. But you should measure it, not hide it. Record three things.

**The rate.** {{eq:escape-hatch-unbounds-again}} makes it your testability claim.

**What took it.** If a group of similar requests keeps taking the hatch, that is a route you
should draw. If the requests are scattered, that is genuine tail.

**What happened after.** Hatch runs are the behaviour nobody listed. So they deserve more logging
than graph runs, not less.

### 7.4 Graphs and the failure taxonomy

The system-design category in {{cite:cemri2025mast}} is mostly about control flow that does not
fit the task. A graph makes those failures *visible*. A wrongly routed request shows up as a wrong
edge, which you can inspect. In a loop, it would be a wrong action buried somewhere in a trace.

That is a real benefit in day-to-day operation. But it is about diagnosis, not prevention. A
graph does not misroute less. It misroutes in a way you can read.

### 7.5 What a graph is really for

The measurements in this chapter are unfavourable. Even so, graph orchestration is still the
right choice for many systems. The reason is not in the tables.

**The control flow becomes an artefact a human can read, review, version and diff.** ("Diff"
means compare two versions line by line.) On a system several people maintain, that is worth a
great deal. A change to the flow is a change to a file, which can be reviewed in the normal way.
Without a graph, it would be a change to a prompt, with unpredictable effects on behaviour.

That is a software-engineering property, not a reliability one. You should argue for it on those
terms. A team that adopts a graph for maintainability, and accepts $p_e^{\beta}$ as the price, has
made a sound trade. A team that adopts one expecting higher success rates has not measured
$p_e$.

### 7.6 The two graphs people mean

"Graph orchestration" covers two designs that behave very differently. Mixing them up is why the
reliability argument survives despite measurements like this chapter's.

**The static graph** has edges whose conditions are checkable tests on typed state: a status
field, whether a record exists, whether a number passes a threshold. Given the state, its routing
is *deterministic* — always the same. So the branch term in {{eq:branch-count-is-an-exponent}}
disappears completely, and its only cost is the tail. This is a *state machine*. It really is
more reliable than a free loop on the traffic it covers. It is the subject of
{{ch:as-state-machines}}.

**The dynamic graph** has edges whose conditions are model judgements: "if the user seems to be
asking about billing", "if the result looks incomplete". Its routing is a classification. It pays
the full $p_e^{\beta}$ penalty. It is what {{sec:9-practical-example}} measures.

Most real graphs are a mix. The mix's reliability is the product over both kinds of edge. So a
graph with eight structural edges and two judged ones pays $p_e^2$, not $p_e^{10}$.

That gives you a practical tool. **Count your judged edges separately from your structural
ones**, because only the judged ones appear in the exponent. Sometimes you can turn a judged edge
into a structural one, by having an earlier node write a typed field instead of leaving the
decision vague. That is worth a full factor of $p_e$, and it is usually possible.

It also explains why this chapter disagrees with what many practitioners report. A team whose
graph is mostly structural edges is running something close to the design in
{{ch:as-state-machines}}. They are right to report it as reliable. A team whose edges are
judgements is running the design measured here.

### 7.7 Why the tail argument is weaker than it looks

{{eq:graph-surrenders-the-tail}} treats a request with no route as a failure. That is the right
model for a pure graph. For a real deployment it is too gloomy in one specific way:
**a graph fails unroutable requests VISIBLY.**

That is the distinction from {{ch:ag-loop}} arriving again. Give a free loop a request it cannot
handle, and it wanders, burns budget, and may return a confident wrong answer. Give a graph a
request no edge matches, and it has nowhere to go and says so.

So the tail comparison in {{sec:9-practical-example}} undersells the graph on the dimension that
matters most for anything with *side effects* (actions that change the world, like sending an
email or writing to a database). The graph's $33.2\%$ at high tail mass means $33.2\%$ correct and
$66.8\%$ *refused*. The loop's $65.5\%$ means $65.5\%$ correct and $34.5\%$ a mix of refusals and
confident errors.

That is a real point in the graph's favour. It is a containment argument, not a capability one —
the same shape as the argument in {{ch:ag-security}}. A graph can only do what it was drawn to do.
For an agent with write access, that is worth something the success column does not show.

## 8. Implementation

There are two listings. The first counts what each shape can reach, and what a test budget
covers. The second measures what the graph gives up.

```python {tier=A name=graph-bounds-the-paths}
"""What a graph buys, in the only currency it can pay in.

A graph orchestration declares the control flow: nodes, edges, and the conditions
on them. The claim is usually about reliability, and the mechanism is about
TESTABILITY -- ch:ag-what-is-an-agent showed a free-running loop has more execution
paths than any test suite can cover, and a graph has as many as its edges allow
(eq:graph-bounds-the-paths).

This listing counts what each shape can reach and what a fixed test budget covers,
and then asks the question that decides whether the trade is worth taking: how much
of the real task distribution does the graph's path set actually contain?
"""
import numpy as np

rng = np.random.default_rng(3251)

TESTS = 400
OUTCOMES = 3            # per-step outcomes in a free loop


def loop_paths(horizon):
    return OUTCOMES ** horizon


def graph_paths(nodes, avg_out):
    """Paths through a DAG of `nodes` with `avg_out` outgoing edges each, up to
    the longest route. This is an upper bound on distinct executions."""
    return int(avg_out ** max(1, nodes - 1))


print(f"A test suite of {TESTS} cases. A free loop has {OUTCOMES} outcomes per")
print("step; a graph has as many paths as its edges permit.")
print()
print(f"{'shape':>30}{'paths':>14}{'covered':>11}{'coverage':>11}")
print("-" * 66)
shapes = [("graph, 6 nodes, 2 edges each", graph_paths(6, 2)),
          ("graph, 10 nodes, 2 edges each", graph_paths(10, 2)),
          ("graph, 10 nodes, 3 edges each", graph_paths(10, 3)),
          ("free loop, horizon 6", loop_paths(6)),
          ("free loop, horizon 10", loop_paths(10)),
          ("free loop, horizon 16", loop_paths(16))]
cov = {}
for name, p in shapes:
    c = min(TESTS, p)
    cov[name] = (p, c / p)
    print(f"{name:>30}{p:>14,}{c:>11,}{c / p:>11.2%}")

print()
print()
print("Coverage is the wrong metric -- ch:ag-what-is-an-agent showed paths are")
print("wildly unequal. What share of RUNS does a test suite cover?")
print()


def mass_covered(paths, tests, skew):
    """Paths ranked by probability with a Zipf-like skew; how much probability
    mass do the commonest `tests` of them hold?"""
    n = min(paths, 2_000_000)
    r = np.arange(1, n + 1, dtype=float)
    w = r ** (-skew)
    w /= w.sum()
    return float(w[:min(tests, n)].sum())


print(f"{'shape':>30}{'paths':>12}{'path coverage':>16}{'mass covered':>15}")
print("-" * 73)
mc = {}
for name, p in shapes:
    m = mass_covered(p, TESTS, 1.2)
    mc[name] = m
    print(f"{name:>30}{p:>12,}{min(TESTS, p) / p:>16.2%}{m:>15.1%}")

print()
print()
print("How much mass a test suite covers, by how concentrated the runs are.")
print()
print(f"{'skew':>8}{'graph, 10 nodes':>18}{'loop, horizon 10':>19}"
      f"{'loop, horizon 16':>19}")
print("-" * 64)
sk = {}
for s in (0.6, 0.9, 1.2, 1.6, 2.2):
    row = (mass_covered(graph_paths(10, 2), TESTS, s),
           mass_covered(loop_paths(10), TESTS, s),
           mass_covered(loop_paths(16), TESTS, s))
    sk[s] = row
    print(f"{s:>8.1f}{row[0]:>18.1%}{row[1]:>19.1%}{row[2]:>19.1%}")

print()
print()
print("And how many tests each shape needs for 99% mass coverage.")
print()
print(f"{'shape':>30}{'tests for 90%':>16}{'for 99%':>11}{'for 99.9%':>12}")
print("-" * 69)
need = {}


def tests_for(paths, target, skew=1.2):
    n = min(paths, 2_000_000)
    r = np.arange(1, n + 1, dtype=float)
    w = r ** (-skew)
    w /= w.sum()
    c = np.cumsum(w)
    idx = int(np.searchsorted(c, target)) + 1
    return min(idx, n)


for name, p in shapes:
    need[name] = tuple(tests_for(p, t) for t in (0.90, 0.99, 0.999))
    print(f"{name:>30}{need[name][0]:>16,}{need[name][1]:>11,}"
          f"{need[name][2]:>12,}")

print(f"""
The first table is the claim, and it holds. A graph with {6} nodes and two edges
each has {cov['graph, 6 nodes, 2 edges each'][0]} distinct paths, and
{TESTS} tests cover all of them. A free loop at horizon {16} has
{cov['free loop, horizon 16'][0]:,}, of which the same suite covers
{cov['free loop, horizon 16'][1]:.2%}.

**A graph bounds the path set** (eq:graph-bounds-the-paths), and that is the one
thing it does that a loop cannot. Everything else about graph orchestration is a
convenience; this is a property.

The second table applies ch:ag-what-is-an-agent's correction, which is that path
coverage is the wrong statistic because paths are wildly unequal. On mass, the
free loop at horizon {10} is at {mc['free loop, horizon 10']:.1%} and the graph at
{mc['graph, 10 nodes, 2 edges each']:.1%}.

That narrows the gap considerably. The loop is not as untestable as its path count
suggests, because most runs take one of a few routes -- which was
ch:ag-what-is-an-agent's finding and it survives here.

The third table says when the gap matters, and it is entirely about how
concentrated the runs are. At skew {2.2} -- runs overwhelmingly following a few
routes -- the loop covers {sk[2.2][1]:.1%} of mass with {TESTS} tests and the graph
{sk[2.2][0]:.1%}. At skew {0.6}, where behaviour is genuinely varied, the loop
covers {sk[0.6][1]:.1%} and the graph {sk[0.6][0]:.1%}.

**A graph's testability advantage is largest exactly where an agent's behaviour is
most varied** -- which is where you wanted an agent. That tension is the chapter,
and the next listing prices the other side of it.

The last table is the practical form. Reaching {0.99:.0%} mass coverage needs
{need['graph, 10 nodes, 2 edges each'][1]:,} tests for a ten-node graph and
{need['free loop, horizon 10'][1]:,} for a horizon-10 loop; at horizon {16} it is
{need['free loop, horizon 16'][1]:,}.

Those are the numbers to put beside a testing budget. A graph makes exhaustive-ish
testing a purchasing decision; a loop makes it impossible and leaves you with
sampling and an explicit uncovered remainder.""")
```

The second listing prices the cost.

```python {tier=A name=graph-surrenders-the-tail}
"""What a graph gives up, which is the thing that motivated the agent.

The previous listing measured what a graph buys: a path set small enough to test.
This one measures what it costs, and the cost is the same quantity
ch:ag-what-is-an-agent used to justify having an agent at all -- tail coverage
(eq:graph-surrenders-the-tail).

A graph can only execute routes its author drew. A request needing a sequence
nobody anticipated fails, exactly as a router fails on a shape nobody enumerated.
So a graph is a router over paths rather than over flows, and the same arithmetic
applies with a larger enumerable set.
"""
import numpy as np

rng = np.random.default_rng(3331)

M = 60000
P_STEP = 0.93
STEPS_HEAD = 4
STEPS_TAIL = 8
P_EDGE = 0.96           # the graph picks the right edge at a branch
BRANCHES = 3            # branch points on a typical route


def run(tail_mass, shape, m=M, escape=0.0):
    """shape: 'graph' | 'loop' | 'hybrid'. `escape` is the share of tail
    requests a hybrid routes out of the graph and into a free loop."""
    is_tail = rng.random(m) < tail_mass
    steps = np.where(is_tail, STEPS_TAIL, STEPS_HEAD)
    if shape == "loop":
        ok = (rng.random((m, STEPS_TAIL)) < P_STEP)
        ok = np.array([ok[i, :steps[i]].all() for i in range(m)])
        return float(ok.mean()), float(steps.mean())
    if shape == "graph":
        # Head requests follow a drawn route; each branch may be mis-taken.
        edges_ok = (rng.random((m, BRANCHES)) < P_EDGE).all(1)
        body_ok = (rng.random((m, STEPS_HEAD)) < P_STEP).all(1)
        ok = (~is_tail) & edges_ok & body_ok
        return float(ok.mean()), float(np.where(is_tail, 1.0,
                                                STEPS_HEAD).mean())
    if shape == "hybrid":
        edges_ok = (rng.random((m, BRANCHES)) < P_EDGE).all(1)
        body_ok = (rng.random((m, STEPS_HEAD)) < P_STEP).all(1)
        graph_ok = (~is_tail) & edges_ok & body_ok
        routed = is_tail & (rng.random(m) < escape)
        loop_ok = (rng.random((m, STEPS_TAIL)) < P_STEP).all(1)
        ok = graph_ok | (routed & loop_ok)
        cost = np.where(is_tail, np.where(routed, STEPS_TAIL + 1, 1.0),
                        STEPS_HEAD)
        return float(ok.mean()), float(cost.mean())
    raise ValueError(shape)


TAILS = [0.0, 0.05, 0.15, 0.30, 0.50]

print(f"{M:,} requests. Head requests take {STEPS_HEAD} steps on a drawn route")
print(f"with {BRANCHES} branch points ({P_EDGE:.0%} per branch); tail requests")
print(f"take {STEPS_TAIL} steps and no route exists for them. Steps are")
print(f"{P_STEP:.0%} reliable.")
print()
print(f"{'tail mass':>11}{'graph':>20}{'free loop':>20}")
print(f"{'':>11}{'success':>11}{'steps':>9}{'success':>11}{'steps':>9}")
print("-" * 51)
tab = {}
for t in TAILS:
    g = run(t, "graph")
    l = run(t, "loop")
    tab[t] = (g, l)
    print(f"{t:>11.0%}{g[0]:>11.1%}{g[1]:>9.1f}{l[0]:>11.1%}{l[1]:>9.1f}")

print()
print()
print("The hybrid: a graph for the head, an escape hatch to a free loop for")
print("anything the graph cannot route.")
print()
print(f"{'tail mass':>11}{'graph':>9}{'loop':>9}{'hybrid':>10}{'steps':>9}"
      f"{'best':>10}")
print("-" * 58)
hy = {}
for t in TAILS:
    g = tab[t][0][0]
    l = tab[t][1][0]
    h = run(t, "hybrid", escape=1.0)
    hy[t] = h
    best = max([("graph", g), ("loop", l), ("hybrid", h[0])],
               key=lambda x: x[1])[0]
    print(f"{t:>11.0%}{g:>9.1%}{l:>9.1%}{h[0]:>10.1%}{h[1]:>9.1f}{best:>10}")

print()
print()
print("What the hybrid costs in testability, since the escape hatch is a free")
print("loop and therefore unenumerable. Share of RUNS that stay in the graph:")
print()
print(f"{'tail mass':>11}{'runs in graph':>16}{'runs in the loop':>19}"
      f"{'enumerable share':>19}")
print("-" * 65)
for t in TAILS:
    print(f"{t:>11.0%}{1 - t:>16.1%}{t:>19.1%}{1 - t:>19.1%}")

print()
print()
print("And how branch reliability limits the graph, independent of the tail.")
print()
print(f"{'branches':>10}" + "".join(f"{'edge ' + format(p, '.0%'):>13}"
                                    for p in (0.99, 0.96, 0.90))
      + f"{'free loop':>12}")
print("-" * 61)
br = {}
BR_SAVE = BRANCHES
for b in (1, 3, 6, 10):
    globals()["BRANCHES"] = b
    row = []
    for pe in (0.99, 0.96, 0.90):
        PE = P_EDGE
        globals()["P_EDGE"] = pe
        row.append(run(0.0, "graph")[0])
        globals()["P_EDGE"] = PE
    globals()["BRANCHES"] = BR_SAVE
    br[b] = row
    print(f"{b:>10}" + "".join(f"{v:>13.1%}" for v in row)
          + f"{tab[0.0][1][0]:>12.1%}")

print(f"""
The first table contains a result the chapter was not written to expect, and it is
in the first row rather than the last.

At {0:.0%} tail mass -- every request fits a route the author drew, which is the
graph's best case -- the graph scores {tab[0.0][0][0]:.1%} against the free loop's
{tab[0.0][1][0]:.1%}. **The graph is behind where it should be strongest.**

The reason is the branch decisions. A drawn route has branch points, and each is a
decision that can go wrong: {BRANCHES} branches at {P_EDGE:.0%} is
{P_EDGE ** BRANCHES:.1%} before any step executes. **A graph does not remove the
model's uncertainty; it relocates it from "which action" to "which edge"** -- and
an edge choice is a classification over a set the author fixed, which is not
obviously easier.

The last table isolates that. One branch at {0.99:.0%} gives {br[1][0]:.1%},
essentially matching the loop. Ten branches at {0.90:.0%} gives {br[10][2]:.1%}.
**Branch count is an exponent**, exactly as handoff count was in
ch:as-multi-agent, and a richly-branched graph pays it on every request.

Then the tail, which is the cost the chapter was written to measure. At
{0.5:.0%} tail mass the graph scores {tab[0.5][0][0]:.1%} against the loop's
{tab[0.5][1][0]:.1%}, because a request needing a sequence nobody drew has nowhere
to go (eq:graph-surrenders-the-tail). That is ch:ag-what-is-an-agent's router
result with a larger enumerable set: **a graph is a router over paths.**

The second table adds the obvious fix, and it does not rescue the design here. A
hybrid -- graph for the head, escape to a free loop for anything unroutable --
reaches {hy[0.15][0]:.1%} at {0.15:.0%} tail against the pure loop's
{tab[0.15][1][0]:.1%}. It beats the pure graph everywhere and beats the loop
nowhere, because the graph half is itself behind.

The third table is what the hybrid costs in the currency the graph was bought
with. At {0.15:.0%} tail mass, {0.15:.0%} of runs leave the graph and enter an
unenumerable loop, so the enumerable share of behaviour is {0.85:.0%}. **An escape
hatch converts a bounded path set back into an unbounded one at exactly the rate
it is used**, and the runs that use it are the unusual ones -- which
ch:ag-what-is-an-agent noted are the consequential ones.

So the honest summary of these two listings is narrower than the usual case for
graphs, and it is not about reliability.

**A graph buys testability and pays for it twice**: in branch decisions, which cost
{1 - P_EDGE ** BRANCHES:.1%} on every request at this branching factor, and in tail
coverage, which is the thing that motivated using an agent at all.

Where that trade is worth taking is where the path set is genuinely small and the
tail is genuinely thin -- a workflow with a handful of branches, which is
ch:ag-what-is-an-agent's router by another name. Where the tail is thick, the graph
is buying testability with the capability that justified the system.

And there is one thing a graph buys that neither listing measures and that is
probably its strongest justification in practice: **the control flow becomes an
artefact a human can read, review, version and diff.** That is not a reliability
property and it is worth a great deal on a system several people maintain. It
should be argued for on those terms rather than on the numbers above.""")
```

## 9. Practical Example

The first listing counts paths and coverage against a $400$-case test suite.

```
                         shape         paths    covered   coverage
------------------------------------------------------------------
  graph, 6 nodes, 2 edges each            32         32    100.00%
 graph, 10 nodes, 2 edges each           512        400     78.12%
          free loop, horizon 6           729        400     54.87%
         free loop, horizon 16    43,046,721        400      0.00%
```

**A graph bounds the path set** ({{eq:graph-bounds-the-paths}}). That is the one thing it does
that a loop cannot.

But path coverage is the wrong statistic:

```
                         shape       paths   path coverage   mass covered
-------------------------------------------------------------------------
 graph, 10 nodes, 2 edges each         512          78.12%          98.3%
         free loop, horizon 10      59,049           0.68%          81.1%
         free loop, horizon 16  43,046,721           0.00%          76.8%
```

The loop is far more testable than its path count suggests, because most runs take a few routes.
And the advantage sits in the wrong place:

```
    skew   graph, 10 nodes   loop, horizon 10   loop, horizon 16
----------------------------------------------------------------
     0.6             90.0%              12.7%               3.1%
     1.2             98.3%              81.1%              76.8%
     2.2            100.0%             100.0%             100.0%
```

When runs bunch tightly, the two are identical. When they spread out, the graph leads by
$77.3$ points. **The graph's testability advantage is largest exactly where behaviour is most
varied** — which is where you wanted an agent ({{eq:mass-under-skew}}).

The second listing measures the cost. The first row is the surprise:

```
  tail mass               graph           free loop
               success    steps    success    steps
---------------------------------------------------
         0%      66.1%      4.0      75.1%      4.0
        15%      56.1%      3.5      71.9%      4.6
        50%      33.2%      2.5      65.5%      6.0
```

At *zero* tail mass — the graph's best case — it scores $66.1\%$ against $75.1\%$.
**The graph is behind where it should be strongest.** A drawn route has branch points, and each is
a decision that can go wrong. Three branches at $96\%$ give $88.5\%$ before any step runs.

```
  branches     edge 99%     edge 96%     edge 90%   free loop
-------------------------------------------------------------
         1        74.4%        71.7%        67.4%       75.1%
         3        72.4%        66.1%        54.9%       75.1%
        10        67.6%        49.5%        25.9%       75.1%
```

**Branch count is an exponent** ({{eq:branch-count-is-an-exponent}}), exactly as handoff count
was in {{ch:as-multi-agent}}. And notice the instinct a misrouting graph triggers: add more
conditions. That makes this worse.

The escape hatch does not rescue it:

```
  tail mass    graph     loop    hybrid    steps      best
----------------------------------------------------------
         0%    66.1%    75.1%     66.0%      4.0      loop
        15%    56.1%    71.9%     64.6%      4.8      loop
        50%    33.2%    65.5%     61.3%      6.5      loop
```

The hybrid beats the pure graph everywhere, and beats the loop nowhere, because its graph half is
itself behind. And it costs the property the graph was bought for:

```
  tail mass   runs in graph   runs in the loop   enumerable share
-----------------------------------------------------------------
        15%           85.0%              15.0%              85.0%
        50%           50.0%              50.0%              50.0%
```

**An escape hatch unbounds the path set at exactly the rate it is used**
({{eq:escape-hatch-unbounds-again}}). And the runs that use it are the unusual ones.

So a graph buys testability and pays for it twice: once in branch decisions, and once in the tail
coverage that was the reason to use an agent at all. The trade is worth making where the path set
is genuinely small and the tail genuinely thin. That is just the router from
{{ch:ag-what-is-an-agent}} under another name.

## 10. Production Considerations

Measure $p_e$ for each branch from traces. Ask: did the run take the edge a human would have
chosen? It is a first-order number, and it is not in any dashboard.

Count your branches, and treat the count as an exponent. Rebuild toward fewer, wider decision
points, not more, narrower ones.

Make edge conditions structural wherever you can — a typed field, not a judgement. That sets
$p_e = 1$ for those edges. It is the cheapest improvement available.

Check your edge conditions for overlap, the way {{ch:ag-tool-calling}} checks tool descriptions.
Lists of edges pile up in the same way.

Measure the escape hatch. Its rate is your testability claim. Groups of similar requests inside
it are routes you should draw.

Report mass coverage, not path coverage, and report it next to the hatch rate.
"$100\%$ of paths tested" over $85\%$ of runs is a different claim from testing all runs.

And adopt graphs for maintainability, if that is the reason. It is a good reason. It survives the
numbers in this chapter in a way that the reliability argument does not.

## 11. Common Mistakes

**Adopting a graph for reliability.** It lost to a free loop even at zero tail mass.

**Adding conditions when a graph misroutes.** Branch count is an exponent
({{eq:branch-count-is-an-exponent}}).

**Reporting path coverage.** Paths are not equally likely. Mass is the statistic that counts.

**Ignoring the escape-hatch rate.** It is $1 -$ your testability claim.

**Writing edge conditions as judgements where a field would do.** That leaves free $p_e$ on the
table.

**Assuming the graph's advantage grows with the system.** It shrinks as runs bunch together and
grows as they spread out. That is the opposite of what most people expect.

**Never measuring $p_e$.** Everything in {{eq:branch-count-is-an-exponent}} depends on it.

## 12. Failure Modes

*Silent misrouting.* A wrong edge sends the request down a valid route that answers a different
question. You can see it in the graph, which is the diagnosis benefit — but only if someone looks.

*Condition overlap.* Two edges match the same situation, and which one wins is arbitrary. This is
the distinctness problem from {{ch:ag-tool-calling}}, applied to the edge set.

*Hatch creep.* The escape hatch handles a growing share of traffic. Quietly, the graph system
turns into a loop system with extra steps.

*Branch proliferation.* Each misroute leads to a new condition, which multiplies
$p_e^{\beta}$ down further.

*Dead routes.* Drawn paths that no traffic ever takes. They cost review effort and give nothing
back — the graph's version of an unused tool.

## 13. Alternatives

**A free loop with checkpoints.** From {{ch:ag-planning}}: structure without edges, so there is no
$p_e^{\beta}$ term.

**A router with an agent fallback.** From {{ch:ag-what-is-an-agent}}: the same trade at a coarser
level, with fewer decision points.

**Structural edges only.** A graph whose conditions are all typed fields has
$p_e = 1$ and keeps the path bound. This is a state machine, the subject of
{{ch:as-state-machines}}.

**Explicit flow, free execution.** Write the flow down for humans, but let the agent run freely.
Use the diagram as documentation and as a structure for evaluation, not as control. That captures
the real benefit described in {{sec:7-internal-mechanics}} at none of the cost.

**A workflow.** If the tail is thin enough for a graph, it may be thin enough for a fixed
*pipeline* (a set sequence of steps with no choices).

## 14. Evaluation

Report mass coverage and the number of tests, not path coverage.

Report the escape-hatch rate as part of any testability claim.

Measure $p_e$ for each branch and report the product $p_e^{\beta}$. It is your ceiling on picking
the right route.

Evaluate at the run concentration you actually measure. {{eq:mass-under-skew}} says the graph's
advantage depends on it entirely. You can estimate it from a sample of traces.

And compare against a free loop at equal budget, as the rule from {{ch:as-multi-agent}} requires.
The graph saves steps on requests it cannot route. That is not a benefit if those requests failed.

## 15. Advanced Concepts

**Learned edge conditions.** $p_e$ is a classification accuracy. So you can train it from traces
where a human labelled the correct edge. Almost nobody does this, and it is the improvement with
the biggest payoff available to a graph system. {{maturity:EMERGING}}.

**Graph synthesis from traces.** Group hatch runs by the route they took, and turn frequent ones
into drawn edges. That turns tail into head automatically. It is the "enumerate more shapes"
advice from {{eq:tail-mass-decides}}, made into an ongoing process.

**Hierarchical graphs.** Cutting $\beta$ at each level, while keeping the same total range of
behaviour, attacks the exponent directly. It is the structural answer to
{{eq:branch-count-is-an-exponent}}.

**Verified edges.** If every edge condition were a checkable test on typed state, then
$p_e^{\beta} = 1$, and the graph's only cost would be the tail. That is a state machine. How much
agent capability survives when everything must be typed is {{maturity:RESEARCH FRONTIER}}.

## 16. Connection to Previous Chapters

The path explosion and mass-coverage correction from {{ch:ag-what-is-an-agent}} are both applied
here. Its tail-mass equation governs {{eq:graph-is-a-router-over-paths}}, because a graph is a
router over paths.

The idea from {{ch:as-multi-agent}} that "a count in an exponent is a design choice" comes back
as branch count. The advice for rebuilding is the same.

The distinctness result from {{ch:ag-tool-calling}} carries over to edge conditions. They pile up
and overlap exactly as tool descriptions do.

The checkpoints from {{ch:ag-planning}} are the alternative structure: limited recovery without
limited routes.

Ahead: {{ch:as-state-machines}} takes the structural-edge idea all the way, to where
$p_e = 1$ and durability becomes the subject.

## 17. Exercises

1. Solve {{eq:graph-is-a-router-over-paths}} for the $p_e$ at which a graph matches a loop at
   zero tail mass, for $\beta \in \{1, 3, 10\}$.

2. Add retries inside graph nodes and re-run the first table. How much of the graph's shortfall
   does that win back?

3. Measure mass coverage for a real set of your own traces, and estimate the skew. Which side of
   the crossover in {{eq:mass-under-skew}} are you on?

4. Build the graph-synthesis idea: group hatch runs and turn frequent routes into edges. How much
   tail becomes head after one round?

5. Model hierarchical graphs — two levels of three branches instead of one level of nine. Work
   out how much that reduces $p_e^{\beta}$.

6. Take a graph you own and count its branches. Estimate $p_e$ by checking a hundred routings
   against your own judgement.

## 18. Interview Questions

1. What does a graph give you that a loop cannot?

2. Your graph misroutes. Should you add a condition?

3. Why can a graph lose to a free loop even when every request fits a drawn route?

4. Your system reports 100% path coverage. What else do you need to know?

5. When is a graph's testability advantage largest, and why is that awkward?

6. What does an escape hatch cost?

## 19. Research Questions

1. In practice, what is $p_e$ for edge conditions in real graph systems? How much do structural
   conditions raise it?

2. Can edge conditions be trained from labelled traces? How much does that move
   $p_e^{\beta}$?

3. Does automatic graph synthesis from hatch groups settle down? Or does the tail grow back as
   fast as you draw it?

4. How much agent capability survives if every edge condition must be a checkable test?

5. How strongly do runs actually bunch in real agent systems? Is it enough to justify the extra
   cost of a graph for testability?

## 20. Chapter Summary

A graph bounds the path set ({{eq:graph-bounds-the-paths}}): $32$ paths against a loop's $43$
million. That is the one property it supplies. Everything else is a convenience.

The advantage is smaller than the counts suggest, and it sits in the wrong place. Measured by
mass coverage, a loop with a horizon of 10 already covers $81.1\%$ of runs with $400$ tests. And
the graph's lead *grows* as behaviour gets more varied ({{eq:mass-under-skew}}) — which is the
situation an agent exists for.

With these settings the graph also loses on reliability, even at zero tail mass: $66.1\%$ against
$75.1\%$. **A graph does not remove the model's judgement; it relocates it to the edges.** Three
branches at $96\%$ cost $11.5\%$ before any step runs. **Branch count is an exponent**
({{eq:branch-count-is-an-exponent}}). Ten branches at $90\%$ take the graph to $25.9\%$. And the
instinct to add conditions when a graph misroutes makes it worse.

Then the tail: $33.2\%$ against $65.5\%$ at $50\%$ tail mass, because a graph can only run routes
its author drew ({{eq:graph-is-a-router-over-paths}}). An escape hatch handles the tail, but
dissolves the property the graph was bought for. **Enumerable behaviour falls linearly in hatch
rate** ({{eq:escape-hatch-unbounds-again}}). And the runs taking the hatch are the unusual ones,
with the biggest consequences.

So the honest case for graph orchestration is not reliability, and not coverage. It is that
**the control flow becomes an artefact a human can read, review, version and diff**. That is a
software-engineering property. It is worth a great deal on a system several people maintain. And
it survives the numbers here in a way the reliability argument does not.

## 21. Further Reading

The system-design failure category in {{cite:cemri2025mast}} is mostly control flow that does not
fit the task. A graph makes those failures readable — the diagnosis benefit that
{{sec:7-internal-mechanics}} separates from prevention.

Read {{ch:ag-what-is-an-agent}} for the path and mass arithmetic this chapter reuses, and
{{ch:as-multi-agent}} for the pattern of a count sitting in an exponent.

Read {{cite:zhou2024webarena}} and {{cite:liu2024agentbench}} for test environments whose run
concentration would settle {{eq:mass-under-skew}} in practice. That is the measurement this
chapter says nobody makes.

Read {{ch:as-state-machines}} next, for what happens when every edge condition must be
checkable.
