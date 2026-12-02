---
id: ag-tool-calling
number: 154
part: XVII
tier: full
status: draft
requires: [control-location, translation-versus-execution,
           boundary-crossing-cost]
provides: [four-decisions, distinctness-not-count, signature-cost,
           optional-is-not-free, error-message-as-selector,
           enumerate-before-remove]
citations: [schick2023toolformer, gao2023pal, yao2023react, liu2024agentbench,
            zhou2024webarena, greshake2023indirect, sprague2024tocot]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Break tool-call accuracy into four stages that you can measure separately, and
  say which stage your system is losing to.
- Explain why the *number* of tools costs almost nothing, while *overlap* between
  tools is expensive — and measure the difference on your own set of tools.
- Predict the effect of changing a tool's *signature* (its list of arguments)
  before you make the change.
- Explain why, from the model's point of view, an optional argument is not really
  optional.
- Explain why a tool's error message is the line of code with the best return in
  an agent system.

## 2. Why This Matters

{{ch:ag-what-is-an-agent}} treated an agent's per-step accuracy as one number. It
showed that everything depends on it. Task success is $p^k$ — the per-step
accuracy multiplied by itself once for each step. The point where an agent beats
a workflow moves with $p$. And how often steps fail controls the tail of the cost
distribution. This chapter is about where $p$ comes from.

The answer is not "the model". {{cite:schick2023toolformer}} splits tool use into
four decisions: which API to call, when to call it, what arguments to pass, and
how to use the result. {{sec:9-practical-example}} measures each one separately.
Most of what moves them lies in the *tool inventory* (the set of tools on offer)
and the tool signatures. You control those. You do not control the model's
weights.

Two findings in this chapter went against the idea they were written to test.
Both change what you should work on.

The first is that **the number of tools is nearly free**. The usual advice is to
keep the tool list short, as if picking gets harder with more options.
{{sec:9-practical-example}} finds selection at $100.0\%$ with four tools and
$100.0\%$ with $128$. The reason is that in a *semantic space* — a space where each
meaning is a point, and similar meanings sit close together — with many
dimensions, things that are truly different stay far apart. What ruins selection
is *overlap*. The same $128$ tools, squeezed into two families of look-alikes,
score $67.1\%$. In real systems, number and overlap tend to rise together, because
tool lists grow by piling up similar tools over time. The usual advice blames the
wrong one.

The second is that **the error message matters more than the signature**.
{{sec:9-practical-example}} gives a failed call three retries. Against a vague
error, the retries win back only $0.9$ points. Against a message that names the bad
field and lists the valid values, the same three retries win back $16.1$. A badly
designed tool with good errors beats a well designed tool with bad errors — *and it
makes fewer calls doing it*.

Both findings are about the tool, not the model. That is the point of this chapter.
And both compound. Because of the $p^k$ rule from {{ch:ag-what-is-an-agent}}, a
difference of a few points per call becomes a difference of tens of points per
task. {{sec:9-practical-example}} measures task success over five tool calls at
$43.94\%$ for the worst design and $99.99\%$ for the best.

## 3. Prerequisites

You need the framing from {{ch:ag-what-is-an-agent}}: per-step accuracy compounds
over a run. Every number in this chapter gets raised to the power of the horizon
(the number of steps).

From {{ch:rsn-tool-assisted}} you need two ideas. One is the difference between
*translation* (the model turning a request into a call) and *execution* (the tool
doing the work). The other is the cost of crossing the boundary between the model
and the tool. That chapter settled *whether* to use a tool. This one is about
making the call succeed once you have decided to.

From {{part:8}} you need *constrained decoding*: forcing the model's output to
follow a fixed format as it is generated. The strongest fix in this chapter is to
make an invalid call impossible to write, rather than just unlikely. Constrained
decoding is how you do that.

## 4. Intuitive Explanation

A tool call is four decisions in a row, and each fails for different reasons.

**Which tool.** The model has a request and a list of tools, and must pick one.
This is a matching problem. The request describes a need, each tool describes what
it can do, and the model finds the closest match.

**Whether to call at all.** Some requests need a tool and some do not. Calling one
when you do not need it is its own kind of failure. It wastes a step and adds an
irrelevant result to the context.

**What arguments.** Once it has chosen, the model must fill in the parameters.
After the first decision is working, this is where most failures happen. It is
also the decision you can control most.

**What the result means.** The tool returns something. The model has to read it
correctly and decide what to do next.

Now, the matching problem. The feeling that more tools make matching harder comes
from imagining a list you read top to bottom. But it is not like reading a list.
It is a *nearest-neighbour lookup*: you find the closest point in a space with many
dimensions. And spaces with many dimensions are extremely roomy. Two hundred
randomly chosen abilities all end up far apart. Adding the two hundred and first
does not crowd anything. Think of houses spread across a vast countryside: one more
house does not make any of them harder to find.

What *does* crowd the space is similarity. `search_docs`, `search_tickets`,
`search_code` and `search_docs_v2` are four points close together. A request that
lands anywhere near them could match any of the four. That is a hard problem, and
removing *other* tools far away does not make it any easier.

This difference matters because the two problems have different cures. If the
number of tools were the problem, you would remove tools — and lose what they can
do. If overlap is the problem, you merge the overlapping tools or make them more
different, and you lose nothing.

Arguments are simpler and more mechanical. Every argument the model has to write is
a chance to write it wrong, and those chances multiply. Two things follow.

First, limiting an argument helps more than removing it. A field with five allowed
values is almost free to get right. A free-text field is not. So *enumerate* —
list the allowed values — before you delete. You keep the ability and lose the
failure.

Second, an optional argument is not free. To the model, "optional" does not mean
"ignore this". It means "decide whether to fill this in". That is a decision with
two branches, and on one of them you can still get the value wrong. Six optional
parameters are six such decisions.

Finally, there is the thing almost nobody designs: what the tool says when it
refuses a call.

An agent that gets a call wrong will try again. If the error just said `error`, the
second try is a fresh guess from the same model in the same situation. It succeeds
at the same rate as the first one, so retrying buys almost nothing. But if the
error said *which field was wrong and which values are allowed*, the second try
uses that information. It is a completely different guess. It is like a teacher
who marks your answer "wrong" versus one who writes "the units in line 3 should be
metres".

That is the same split between coverage and selection from
{{ch:rsn-test-time-compute}}, turning up in the humblest possible place. An
informative error message is a *selector* — something that steers you towards the
right answer. It costs one string, and it is the cheapest selector in this book.

## 5. Formal Explanation

Following {{cite:schick2023toolformer}}, split a call into four stages, each with
its own chance of success:

$$p_{\text{call}} = p_{\text{select}} \cdot p_{\text{when}} \cdot p_{\text{args}} \cdot p_{\text{read}}$$ (eq:four-decisions)

In plain words: a call succeeds only if all four stages succeed, so you multiply
their success rates. The value of this split is that the four depend on different
things. Only $p_{\text{select}}$ depends on the inventory. $p_{\text{args}}$
depends on the signature. $p_{\text{read}}$ depends on the format of the response.
A single "tool use accuracy" number is a product of four numbers, each with its
own fix.

Model selection as a nearest-neighbour lookup. Each tool sits at a point
$t_1, \ldots, t_n$ in a $D$-dimensional semantic space. A request for tool $i$
lands at $t_i + \varepsilon$, with $\varepsilon \sim \mathcal{N}(0, \sigma^2 I)$ —
that is, near the right tool, plus some random noise. Selection succeeds when:

$$\|\varepsilon\| < \tfrac{1}{2}\min_{j \neq i}\|t_i - t_j\|$$ (eq:distinctness-not-count)

approximately. In plain words: the noise must be smaller than half the distance to
the nearest other tool. So what matters is the *nearest-neighbour distance*, not
$n$. For points scattered evenly in $D$ dimensions, that distance shrinks like
$n^{-1/D}$. For $D = 24$, doubling the number of tools shrinks it by only $3\%$ —
almost nothing. But if tools come in $c$ clusters, the nearest-neighbour distance is
set by how spread out each cluster is. It does not depend on $n$ at all, only on
$c$ and the size of the clusters.

**So the number of tools enters through a $n^{-1/D}$ term that is nearly flat, and
overlap enters through a term that does not involve $n$.** That is the formal
version of this chapter's first finding.

For arguments, let $r$ be the number of required arguments, $o$ the number of
optional ones (each filled in with probability $s$), and $p_a$ the chance of getting
any one argument right:

$$p_{\text{args}} = p_a^{\,r} \cdot \big(1 - s(1 - p_a)\big)^{o}$$ (eq:signature-cost)

The second factor is the cost of being optional. An optional argument contributes
$1 - s(1 - p_a)$ rather than $1$. So it is free only when $s = 0$ (never filled in)
or $p_a = 1$ (never wrong). With $s = 0.5$, an optional argument costs half as much
as a required one. That is much closer to "required" than to "free", which is why
{{eq:optional-is-not-free}} gets its own name:

$$\text{cost of an optional argument} = \tfrac{s}{1} \times \text{cost of a required one}$$ (eq:optional-is-not-free)

Now retries. Let $p_0$ be the chance the first call succeeds, and $\phi$ the chance
that a failed call's error message lets the model find the fault. After $m$
retries:

$$p_m = 1 - (1 - p_0)\,(1 - \phi)^{m}$$ (eq:error-message-as-selector)

In plain words: the call still fails only if the first try failed *and* every retry
failed to find the fault. The expected number of calls is
$\sum_{j=0}^{m}(1 - p_j)$ plus one. Notice the shape. $\phi$ appears in a base
raised to the number of retries, just as in {{eq:chain-accuracy-compounds}}. So
improving the error message pays off *geometrically* with retries — the gain grows
with each retry — while improving $p_0$ pays off only in a straight line.

That is the formal reason the effect of the error message in
{{sec:9-practical-example}} is bigger than any signature effect. They sit in
different places in the same equation.

## 6. Mathematical Foundation

Three consequences are worth pulling out.

**Enumerate before you remove.** From {{eq:signature-cost}}, dropping one required
argument multiplies $p_{\text{args}}$ by $1/p_a$. Enumerating all $r$ of them — so
each is chosen from a list — replaces $p_a^r$ with $p_e^r$. The second wins
whenever:

$$\left(\frac{p_e}{p_a}\right)^{r} > \frac{1}{p_a} \quad\Longleftrightarrow\quad r \ln\frac{p_e}{p_a} > \ln\frac{1}{p_a}$$ (eq:enumerate-before-remove)

This holds for $r \ge 2$ at any realistic $p_e$ and $p_a$. In plain words: once
you have two or more arguments, listing their allowed values beats deleting one.
And since removing an argument removes an ability while limiting it does not, this
ordering is convenient as well as correct.

**The horizon is an exponent on everything.** A per-call improvement $\delta$
becomes a task improvement of about $k\delta$ near $p = 1$, and much more
when $p$ is lower. {{sec:9-practical-example}} measures $84.84\%$ against
$99.99\%$ per call becoming $43.94\%$ against $99.99\%$ over five calls. **Tool
design is a concern for agents, not just for APIs.** Nothing in an API's own
metrics would show it.

**Retries and coverage are the same thing.** Set $\phi = 0$ in
{{eq:error-message-as-selector}} and it reduces to $p_m = p_0$. Retrying after a
vague failure is sampling without a selector. {{ch:rsn-test-time-compute}} showed
that this gives you coverage you cannot cash in. With $\phi > 0$, the retry is
*conditioned* on new information, which is exactly what a selector does. An error
message is a selector written as a string.

That link also sets a limit. $\phi$ is the chance that the message identifies the
fault, so it can be no higher than what the tool actually knows about why it
refused. A validation layer that checks fields in order and reports the first bad
one has a higher $\phi$ than one that just returns true or false. Neither needs a
model.

## 7. Internal Mechanics

### 7.1 What a tool description is for

A tool description has two jobs that pull in opposite directions. It must make the
tool *findable* — close to the requests it should serve. And it must make it
*distinguishable* — far from the tools it might be confused with. Teams write
descriptions for the first job and are then surprised by failures caused by the
second.

Here is how to measure it. *Embed* your tool descriptions — turn each into a vector
— and compute each one's distance to its nearest neighbour. Two tools whose
descriptions are close are two tools the model will mix up. The fix is to write
into the descriptions what makes them *different*. Usually that is a sentence about
when *not* to use each one.

### 7.2 Why "when to call" is a separate failure

Deciding whether a tool is needed at all is a different calculation from deciding
which one. It can fail in two directions: calling when you did not need to, and not
calling when you did. The two have different costs.

An unnecessary call wastes a step and adds an irrelevant result, which makes the
next decision worse. A missing call produces a confident wrong answer from the
model's *parametric knowledge* — what it memorised during training. That is worse,
and harder to spot. Systems that tune this decision usually push it towards calling
more. That swaps the second failure for the first, which is usually right. But it
should be a deliberate choice, because it changes where your costs come from.

### 7.3 The response format is part of the tool

$p_{\text{read}}$ in {{eq:four-decisions}} depends on what the tool returns. A
response that is long, deeply nested, oddly shaped, or full of fields the agent
does not need is harder to read correctly. It *also* takes up context that the rest
of the run must carry ({{part:15}}'s growing KV cache).

The design rule that follows: return the smallest thing that answers the question,
in a consistent shape, with the field the agent needs at the top. This is not about
looks. It is about $p_{\text{read}}$ and about context cost, and both compound over
a run.

### 7.4 Where constrained decoding fits

{{part:8}}'s constrained decoding is the strongest fix available here. It changes
an argument from *unlikely to be wrong* to *impossible to be wrong*. A JSON schema
with listed allowed values, enforced while the model generates, sets the structural
part of $p_{\text{args}}$ to 1.

What it cannot fix is meaning. The model can still write a perfectly valid call
with the wrong values. So constrained decoding removes one class of failures
completely and leaves another untouched. Measure which of your failures fall into
which class before you invest in either fix.

### 7.5 Tools as an attack surface

Every tool is an ability that a successful *prompt injection* can reach. (A prompt
injection is hostile text, hidden in content the agent reads, that tries to give it
orders.) {{cite:greshake2023indirect}} showed that retrieved content can control
which APIs an application calls. So the tool inventory is also the *blast radius* —
the limit on how much damage an attack can do. {{ch:ag-security}} treats it that
way.

Two design consequences belong here rather than there, because they are decisions
about signatures. An argument that can name any resource at all is more dangerous
than one picked from a list. So the same change that raises $p_{\text{args}}$ also
shrinks the attack surface. And a tool that does one thing has a smaller blast
radius than one with a `mode` parameter. So the same piling-up of tools that hurts
selection also concentrates risk.

## 8. Implementation

There are two listings. The first splits tool-call failure into the four stages. It
measures each one as the number of tools grows and as overlap grows. The second
measures what a signature and an error message are worth.

```python {tier=A name=four-decisions}
"""Tool-call accuracy is four numbers, and only one of them moves with scale.

cite:schick2023toolformer decomposes tool use into four decisions: which API to
call, when to call it, what arguments to pass, and how to incorporate the result.
Systems report one aggregate "tool use accuracy" that multiplies all four
together, which hides the fact that they behave completely differently as a
system grows (eq:four-decisions).

This listing measures each stage separately against the size of the tool
inventory. Selection is modelled as what it is -- a nearest-neighbour
discrimination in a semantic space, where a request lands near its correct tool
and the model picks the closest one. Everything else is modelled as a per-call
property that has no reason to depend on how many other tools exist.

The prediction going in was that selection degrades with inventory size. It does
not, and the reason it does not is the useful finding: in a space of any real
dimensionality, genuinely distinct tools stay far apart no matter how many you
add. What destroys selection is OVERLAP, and inventories acquire overlap by
growing the way real ones do.
"""
import numpy as np

rng = np.random.default_rng(1597)

D = 24                  # semantic dimensions
N_REQ = 30000
SIGMA = 0.55            # how imprecisely a request locates its tool
P_WHEN = 0.97           # decides correctly WHETHER to call a tool
P_ARGS_BASE = 0.985     # gets one argument right
P_READ = 0.98           # reads the result back correctly


def selection_accuracy(n_tools, cluster=0):
    """Tools live at points in a semantic space; a request is its tool's point
    plus noise; the model picks the nearest tool. `cluster` groups tools into
    families whose descriptions overlap, which is what a real inventory looks
    like once it has grown by accretion."""
    if cluster:
        centres = rng.normal(size=(cluster, D))
        assign = rng.integers(0, cluster, size=n_tools)
        tools = centres[assign] + 0.35 * rng.normal(size=(n_tools, D))
    else:
        tools = rng.normal(size=(n_tools, D))
    tgt = rng.integers(0, n_tools, size=N_REQ)
    req = tools[tgt] + SIGMA * rng.normal(size=(N_REQ, D))
    # Nearest tool by squared distance.
    d = ((req[:, None, :] - tools[None, :, :]) ** 2).sum(2)
    return float(np.mean(d.argmin(1) == tgt))


SIZES = [4, 8, 16, 32, 64, 128]
N_ARGS = 3

print(f"{N_REQ} requests. A request locates its tool to within noise {SIGMA};")
print(f"the model calls the nearest tool. Each call needs {N_ARGS} arguments,")
print(f"each right {P_ARGS_BASE:.1%} of the time. Deciding whether to call at")
print(f"all is {P_WHEN:.0%} accurate and reading the result back {P_READ:.0%}.")
print()
print(f"{'tools':>8}{'select':>10}{'when':>9}{'arguments':>12}{'read':>9}"
      f"{'end to end':>13}")
print("-" * 61)

p_args = P_ARGS_BASE ** N_ARGS
stages = {}
for n in SIZES:
    sel = selection_accuracy(n)
    e2e = sel * P_WHEN * p_args * P_READ
    stages[n] = (sel, P_WHEN, p_args, P_READ, e2e)
    print(f"{n:>8}{sel:>10.1%}{P_WHEN:>9.1%}{p_args:>12.1%}{P_READ:>9.1%}"
          f"{e2e:>13.1%}")

print()
print()
print("Which stage is costing the most? Errors attributable to each, as a share")
print("of all end-to-end failures.")
print()
print(f"{'tools':>8}{'select':>10}{'when':>9}{'arguments':>12}{'read':>9}")
print("-" * 48)
for n in SIZES:
    sel = stages[n][0]
    losses = np.array([1 - sel, 1 - P_WHEN, 1 - p_args, 1 - P_READ])
    share = losses / losses.sum()
    print(f"{n:>8}{share[0]:>10.1%}{share[1]:>9.1%}{share[2]:>12.1%}"
          f"{share[3]:>9.1%}")

print()
print()
print("What happens when the inventory grows by accretion, so tools cluster")
print("into families with overlapping descriptions?")
print()
print(f"{'tools':>8}{'distinct':>12}{'8 families':>13}{'4 families':>13}"
      f"{'2 families':>13}")
print("-" * 59)
clus = {}
for n in (16, 32, 64, 128):
    row = [selection_accuracy(n)]
    for c in (8, 4, 2):
        row.append(selection_accuracy(n, cluster=c))
    clus[n] = row
    print(f"{n:>8}{row[0]:>12.1%}{row[1]:>13.1%}{row[2]:>13.1%}"
          f"{row[3]:>13.1%}")

print()
print()
print("Where does tool COUNT start to matter? Sweep how precisely a request")
print("locates its tool, on a distinct (non-overlapping) inventory.")
print()
print(f"{'noise':>8}" + "".join(f"{str(n) + ' tools':>12}" for n in (8, 32, 128)))
print("-" * 44)
SIG_SAVE = SIGMA
noise_tab = {}
for sg in (0.55, 0.9, 1.3, 1.8, 2.5):
    SIGMA = sg
    row = [selection_accuracy(n) for n in (8, 32, 128)]
    noise_tab[sg] = row
    print(f"{sg:>8.2f}" + "".join(f"{v:>12.1%}" for v in row))
SIGMA = SIG_SAVE

print()
print()
print("Four ways to spend an engineering week, on a realistic inventory:")
print("64 tools that have grown into 2 overlapping families.")
print()
print(f"{'intervention':>40}{'selection':>12}{'end to end':>13}")
print("-" * 65)
base_sel = selection_accuracy(64, cluster=2)
interv = {}


def price(name, sel, na, pa):
    e = sel * P_WHEN * (pa ** na) * P_READ
    interv[name] = (sel, e)
    print(f"{name:>40}{sel:>12.1%}{e:>13.1%}")


price("baseline (64 tools, 2 families)", base_sel, N_ARGS, P_ARGS_BASE)
price("halve the inventory, same overlap", selection_accuracy(32, cluster=2),
      N_ARGS, P_ARGS_BASE)
price("split into 8 families, same count", selection_accuracy(64, cluster=8),
      N_ARGS, P_ARGS_BASE)
price("make all 64 genuinely distinct", selection_accuracy(64), N_ARGS,
      P_ARGS_BASE)
price("drop one required argument", base_sel, N_ARGS - 1, P_ARGS_BASE)
price("constrain args to enums (98.5->99.8%)", base_sel, N_ARGS, 0.998)

s4, s128 = stages[4][0], stages[128][0]
e4, e128 = stages[4][4], stages[128][4]
print(f"""
The first table is the decomposition, and the column that was supposed to move
does not.

Selection is {s4:.1%} at {4} tools and {s128:.1%} at {128}. That was not the
expected result, and the reason for it is worth more than the result I was
looking for: in {D} semantic dimensions, randomly placed points are
overwhelmingly likely to be far apart, so adding tools does not crowd the space.
Distinguishing a request's tool from {127} unrelated alternatives is barely
harder than distinguishing it from three.

**Tool count, on its own, is nearly free.** The advice to "keep the tool list
short" is not wrong for context-window reasons, and it is wrong for the reason it
is usually given.

The second table follows from the first: with selection contributing nothing,
failures are dominated by argument construction at
{(1 - p_args) / ((1 - s4) + (1 - P_WHEN) + (1 - p_args) + (1 - P_READ)):.1%} of
the total, then the when-to-call decision at
{(1 - P_WHEN) / ((1 - s4) + (1 - P_WHEN) + (1 - p_args) + (1 - P_READ)):.1%}, then
reading the result. **Three arguments at {P_ARGS_BASE:.1%} each cost more than
choosing among {128} tools.**

The third table is where selection actually breaks, and it is the mechanism the
first table ruled out being replaced by the one that matters.

Real inventories do not grow by adding unrelated tools. They grow by accretion:
`search_docs`, `search_tickets`, `search_code`, `search_docs_v2`. Forcing {64}
tools into {2} families takes selection from {clus[64][0]:.1%} to
{clus[64][3]:.1%}, and {128} tools into {2} families gives
{clus[128][3]:.1%}.

Compare the two effects at the same inventory size. Quadrupling from {16} to
{64} distinct tools costs {clus[16][0] - clus[64][0]:.1%}. Taking {64} tools from
distinct to two families costs {clus[64][0] - clus[64][3]:.1%}.

**Tool count is not the variable. Tool DISTINCTNESS is**, and the two are
routinely confused because they correlate in practice -- inventories that got
large got large by accretion. The metric to track is not the size of the list but
how separable the descriptions are, which you can measure directly by embedding
them and looking at nearest-neighbour distances.

The fourth table says where the boundary is, because "count does not matter" is
only true while the space is roomy. At noise {0.55} selection is
{noise_tab[0.55][2]:.1%} even at {128} tools. At noise {1.8} it is
{noise_tab[1.8][0]:.1%} at {8} tools and {noise_tab[1.8][2]:.1%} at {128}.

So count matters exactly when the request does NOT locate its tool precisely, and
the two failure modes -- vague requests and overlapping tools -- are the same
failure mode seen from opposite ends. Both are distances in the same space.

The last table prices the interventions on a realistic inventory: {64} tools in
{2} families, which is what an inventory looks like after two years.

Halving the inventory while keeping the overlap buys
{interv['halve the inventory, same overlap'][1] - interv['baseline (64 tools, 2 families)'][1]:+.1%}
end to end. Splitting the same {64} tools into {8} distinguishable families buys
{interv['split into 8 families, same count'][1] - interv['baseline (64 tools, 2 families)'][1]:+.1%}.
Making all {64} genuinely distinct buys
{interv['make all 64 genuinely distinct'][1] - interv['baseline (64 tools, 2 families)'][1]:+.1%}.

Against those, dropping one required argument buys
{interv['drop one required argument'][1] - interv['baseline (64 tools, 2 families)'][1]:+.1%}
and constraining the arguments to enumerated values buys
{interv['constrain args to enums (98.5->99.8%)'][1] - interv['baseline (64 tools, 2 families)'][1]:+.1%}.

The ordering is the practical output. **Deduplicating an overlapping inventory is
worth several times what shortening it is, and both are worth more than argument
work once overlap is present** -- but with overlap removed, argument construction
is the whole remaining budget, which is the second table's finding.

One thing this listing does not model, and it is the largest omission. Selection
here is one decision. In an agent the model selects repeatedly, so selection
error compounds over the run in the way ch:rsn-cot's
eq:chain-accuracy-compounds describes: an inventory that costs
{clus[64][3]:.1%} per selection costs {clus[64][3] ** 5:.1%} over five steps
against {clus[64][0] ** 5:.1%} for a distinct one. **The overlap penalty is
raised to the power of the horizon**, which is why it matters far more in an
agent than in a single function call, and why an inventory that is fine for a
chat assistant can be unusable for an agent.""")
```

The second listing keeps the set of tools fixed and changes the tool itself.

```python {tier=A name=signature-and-errors}
"""Tool design: the signature, and the error message.

The previous listing found argument construction to be the whole remaining
failure budget once tool overlap is removed. This one asks what a tool's DESIGN
does to that budget (eq:signature-cost), and then measures the design decision
that is almost never treated as one: what the tool says when it fails.

An agent that gets a call wrong will try again. Whether the second attempt is
better than the first depends entirely on whether the error told it anything, and
that is a property of the tool rather than of the model.
"""
import numpy as np

rng = np.random.default_rng(1663)

N = 60000
P_FREE = 0.965          # an argument the model must compose freely
P_ENUM = 0.995          # an argument chosen from an enumerated set
MAX_RETRIES = 3


def first_call(n_req, n_opt, p_req, p_opt=None):
    """Probability the call is well formed. Required arguments must all be
    right; optional ones only matter when the model chooses to supply them,
    which it does half the time."""
    p_opt = p_req if p_opt is None else p_opt
    supplied = rng.random((N, n_opt)) < 0.5 if n_opt else np.zeros((N, 0), bool)
    ok_req = (rng.random((N, n_req)) < p_req).all(1) if n_req else np.ones(N, bool)
    ok_opt = ((rng.random((N, n_opt)) < p_opt) | ~supplied).all(1) \
        if n_opt else np.ones(N, bool)
    return ok_req & ok_opt


print(f"A well-formed call needs every required argument right. A free-text")
print(f"argument is right {P_FREE:.1%} of the time; an enumerated one")
print(f"{P_ENUM:.1%}. Optional arguments are supplied half the time and can")
print("only hurt when they are.")
print()
print(f"{'signature':>34}{'first call':>13}{'vs 3 free':>12}")
print("-" * 59)
SIGS = [
    ("3 required, free text", 3, 0, P_FREE),
    ("2 required, free text", 2, 0, P_FREE),
    ("1 required, free text", 1, 0, P_FREE),
    ("3 required, enumerated", 3, 0, P_ENUM),
    ("2 required + 2 optional, free", 2, 2, P_FREE),
    ("2 required + 6 optional, free", 2, 6, P_FREE),
    ("2 required + 6 optional, enum", 2, 6, P_ENUM),
]
sig = {}
base = None
for name, nr, no, p in SIGS:
    v = float(first_call(nr, no, p).mean())
    if base is None:
        base = v
    sig[name] = v
    print(f"{name:>34}{v:>13.1%}{v - base:>+12.1%}")

print()
print()
print("Now let the agent retry. A tool's error message either identifies the")
print("problem, hints at it, or says nothing. Success after up to")
print(f"{MAX_RETRIES} retries, on the '2 required + 6 optional, free' signature:")
print()
QUALITY = [("opaque ('error')", 0.02),
           ("generic ('invalid request')", 0.20),
           ("names the bad field", 0.62),
           ("names it and lists valid values", 0.93)]
print(f"{'error message':>34}" + "".join(f"{'try ' + str(k):>10}"
                                         for k in range(MAX_RETRIES + 1)))
print("-" * 74)
p0 = sig["2 required + 6 optional, free"]
retry = {}
for name, fix in QUALITY:
    cum, p = [p0], p0
    for _ in range(MAX_RETRIES):
        # A retry succeeds if the message let the model locate the fault.
        p = p + (1 - p) * fix
        cum.append(p)
    retry[name] = cum
    print(f"{name:>34}" + "".join(f"{v:>10.1%}" for v in cum))

print()
print()
print("Two budgets for the same end-to-end target. Which is cheaper: a better")
print("signature, or a better error message?")
print()
print(f"{'design':>44}{'calls made':>13}{'success':>11}")
print("-" * 67)


def cost_and_success(p_first, fix, tries=MAX_RETRIES):
    p, calls, succ = p_first, 1.0, p_first
    for _ in range(tries):
        calls += (1 - p)          # a retry happens only if the last call failed
        p = p + (1 - p) * fix
    return calls, p


plans = [
    ("6 optional args, opaque errors", sig["2 required + 6 optional, free"],
     0.02),
    ("6 optional args, good errors", sig["2 required + 6 optional, free"],
     0.93),
    ("no optional args, opaque errors", sig["2 required, free text"], 0.02),
    ("no optional args, good errors", sig["2 required, free text"], 0.93),
    ("enumerated args, opaque errors", sig["3 required, enumerated"], 0.02),
]
plan = {}
for name, pf, fx in plans:
    c, s = cost_and_success(pf, fx)
    plan[name] = (c, s)
    print(f"{name:>44}{c:>13.2f}{s:>10.2%}")

print()
print()
print("And what it costs across an agent run. Five tool calls per task, each")
print("with retries, under the same designs.")
print()
print(f"{'design':>44}{'task success':>14}{'calls':>9}")
print("-" * 67)
for name, pf, fx in plans:
    c, s = cost_and_success(pf, fx)
    print(f"{name:>44}{s ** 5:>14.2%}{5 * c:>9.1f}")

opa = retry["opaque ('error')"]
good = retry["names it and lists valid values"]
print(f"""
The first table is the signature, and the ordering is not subtle.

Going from three required free-text arguments to one buys
{sig['1 required, free text'] - sig['3 required, free text']:+.1%}. Keeping three
but enumerating them buys
{sig['3 required, enumerated'] - sig['3 required, free text']:+.1%} -- more,
because {P_ENUM:.1%} per argument cubed still beats {P_FREE:.1%} per argument
once.

**Constraining an argument's range is worth more than removing it**, which is
convenient, because removing arguments removes capability and constraining them
does not.

The optional-argument rows are the ones worth staring at. Adding six optional
arguments to a two-required signature costs
{sig['2 required + 6 optional, free'] - sig['2 required, free text']:.1%}, even
though the model supplies each of them only half the time and is never obliged to
supply any. An optional argument is not free. It is a coin flip on whether the
model creates an opportunity to be wrong, and six of them are six coin flips.

Enumerating those same six recovers most of it:
{sig['2 required + 6 optional, enum'] - sig['2 required + 6 optional, free']:+.1%}.

The second table is the design decision that is almost never treated as one.

With an opaque error message, three retries take success from {opa[0]:.1%} to
{opa[3]:.1%} -- the retries are independent draws from the same distribution and
buy {opa[3] - opa[0]:.1%}. With a message that names the bad field and lists the
valid values, the same three retries take it to {good[3]:.1%}.

**The error message is worth {good[3] - opa[3]:.1%}, which is more than any
signature change in the first table.** And it costs nothing at inference time: it
is a string the tool already had to construct in order to reject the call.

The reason the effect is so large is worth stating precisely. A retry after an
opaque failure is a fresh sample from the same distribution, so it succeeds at
the original rate -- ch:rsn-test-time-compute's coverage, with no selector. A
retry after an informative failure is CONDITIONED on the fault, so it is a
different and much better distribution. **An error message is the cheapest
selector in this book**, and it is the only one that requires no model at all.

The third table prices designs against each other, and it contains the practical
recommendation.

Six optional arguments with opaque errors reaches {plan['6 optional args, opaque errors'][1]:.2%}
in {plan['6 optional args, opaque errors'][0]:.2f} calls. The same signature with
good errors reaches {plan['6 optional args, good errors'][1]:.2%} in
{plan['6 optional args, good errors'][0]:.2f}. Removing the optional arguments
and keeping opaque errors reaches {plan['no optional args, opaque errors'][1]:.2%}.

So a bad signature with good errors beats a good signature with bad errors, by
{plan['6 optional args, good errors'][1] - plan['no optional args, opaque errors'][1]:.1%}
-- and it does so while making FEWER calls, because most of its retries succeed
on the first attempt after the fault is named.

The last table is the same comparison across an agent run of five tool calls, and
it is where the numbers stop being incremental. Task success goes
{plan['6 optional args, opaque errors'][1] ** 5:.1%} for the worst design against
{plan['no optional args, good errors'][1] ** 5:.1%} for the best. **Per-call
differences of a few points become task differences of tens of points**, because
five calls compound (ch:rsn-cot's eq:chain-accuracy-compounds, again).

That exponent is the reason tool design is an agent concern rather than an API
concern. A tool whose call succeeds {sig['2 required + 6 optional, free']:.0%}
of the time is a perfectly reasonable API and a bad agent tool, and nothing about
the API's own metrics would tell you.

Three rules follow, in order of what they buy.

Enumerate every argument that can be enumerated, and make the enumeration part of
the schema so constrained decoding (part:8) can enforce it. This removes the
failure rather than reducing it.

Make every error message name the field and list the acceptable values. It is the
highest-return line of code in an agent system and it is usually written by
whoever was in a hurry.

And treat every optional argument as a required decision. If the model has to
decide whether to supply it, it is not optional from the model's point of view --
it is a required decision with two branches, and it costs like one.""")
```

## 9. Practical Example

The first listing places tools at points in a $24$-dimensional semantic space. It
puts each request near its correct tool, with noise of $0.55$, and has the model
call the nearest tool.

```
   tools    select     when   arguments     read   end to end
-------------------------------------------------------------
       4    100.0%    97.0%       95.6%    98.0%        90.8%
      32    100.0%    97.0%       95.6%    98.0%        90.8%
     128    100.0%    97.0%       95.6%    98.0%        90.8%
```

The column that was supposed to change does not. Selection is $100.0\%$ at four
tools and $100.0\%$ at $128$. In $24$ dimensions, randomly placed points are almost
certain to be far apart ({{eq:distinctness-not-count}}). **The number of tools, on
its own, is nearly free.**

With selection costing nothing, most failures come from building arguments:
$47.0\%$ of all failures. Next is the decision of when to call, at $31.8\%$, and
then reading the result. Three arguments at $98.5\%$ each cost more than choosing
among $128$ tools.

Here is where selection actually breaks:

```
   tools    distinct   8 families   4 families   2 families
-----------------------------------------------------------
      16      100.0%        96.5%        94.0%        87.9%
      64      100.0%        89.8%        83.9%        76.9%
     128      100.0%        85.3%        77.8%        67.1%
```

Real tool sets grow by piling up — `search_docs`, `search_tickets`, `search_code`,
`search_docs_v2`. Forcing $64$ tools into two families takes selection from
$100.0\%$ to $76.9\%$. Compare the two effects. Going from $16$ to $64$ *distinct*
tools — four times as many — costs nothing. Taking $64$ tools from distinct to two
families costs $23.1$ points.

**The number of tools is not what matters. How distinct they are is.** People mix
the two up because, in real systems, they tend to rise together.

The number of tools does start to matter when requests point to their tool only
vaguely:

```
   noise     8 tools    32 tools   128 tools
--------------------------------------------
    0.55      100.0%      100.0%      100.0%
    1.30       94.7%       89.0%       75.2%
    2.50       65.3%       43.1%       23.1%
```

So vague requests and overlapping tools are the same failure seen from opposite
ends. Both are distances in the same space. A large set of tools is safe only while
requests are specific.

Here are the prices of different fixes on a realistic set of tools ($64$ tools, in
two families):

```
                            intervention   selection   end to end
-----------------------------------------------------------------
         baseline (64 tools, 2 families)       76.3%        69.3%
       halve the inventory, same overlap       85.5%        77.6%
       split into 8 families, same count       89.3%        81.1%
          make all 64 genuinely distinct      100.0%        90.8%
              drop one required argument       76.3%        70.3%
   constrain args to enums (98.5->99.8%)       76.3%        72.1%
```

Removing duplicates is worth $+11.8$ points, and making every tool fully distinct
is worth $+21.5$. Dropping an argument is worth only $+1.0$, and enumerating
arguments $+2.8$. **When overlap is present, work on the tool set beats work on
signatures.** And once overlap is gone, the second table shows that signature work
is all that is left to gain.

The second listing fixes the set of tools and changes the tool:

```
                         signature   first call   vs 3 free
-----------------------------------------------------------
             3 required, free text        89.9%       +0.0%
             1 required, free text        96.5%       +6.6%
            3 required, enumerated        98.5%       +8.6%
     2 required + 6 optional, free        83.9%       -6.0%
     2 required + 6 optional, enum        97.5%       +7.6%
```

Enumerating three arguments beats removing two of them ($+8.6$ against $+6.6$).
That is {{eq:enumerate-before-remove}}, and it is convenient, because removing
arguments removes abilities.

And six optional arguments cost $9.3$ points compared with a baseline of two
required ones — even though the model fills each in only half the time and never
has to. **An optional argument is a required decision with two branches**
({{eq:optional-is-not-free}}).

Then comes the design decision almost nobody treats as one:

```
                     error message     try 0     try 1     try 2     try 3
--------------------------------------------------------------------------
                  opaque ('error')     83.9%     84.2%     84.5%     84.8%
       generic ('invalid request')     83.9%     87.1%     89.7%     91.8%
               names the bad field     83.9%     93.9%     97.7%     99.1%
   names it and lists valid values     83.9%     98.9%     99.9%    100.0%
```

Three retries against a vague error gain $0.9$ points. The same three retries
against a message that names the field and lists the valid values gain $16.1$.
**The error message is worth more than any signature change in the first table**,
and it costs nothing when the model runs.

The reason is {{eq:error-message-as-selector}}. A retry after a vague failure is a
fresh sample from the same distribution — coverage with no selector. A retry after
an informative failure is *conditioned* on the fault.

```
                                      design   calls made   success
-------------------------------------------------------------------
              6 optional args, opaque errors         1.47    84.84%
                6 optional args, good errors         1.17    99.99%
             no optional args, opaque errors         1.20    93.57%
               no optional args, good errors         1.07   100.00%
```

A badly designed tool with good errors beats a well designed tool with bad errors
by $6.4$ points, *while making fewer calls*. Most of its retries succeed straight
away once the fault is named.

Over five tool calls per task, the same designs give $43.94\%$ and $99.97\%$.
Differences of a few points per call become differences of tens of points per task
({{eq:chain-accuracy-compounds}}).

## 10. Production Considerations

Measure the four stages separately. Log which tool was chosen, whether a call was
made, whether the call was well formed, and whether the result was used correctly.
The overall number tells you nothing about where to work.

Embed your tool descriptions and compute nearest-neighbour distances. Tools whose
descriptions are close are tools the model will mix up. You can get this number
today from data you already have.

Write descriptions that say when *not* to use each tool. Teams work hard on making
tools findable. What actually fails is telling them apart.

Enumerate every argument that can be enumerated, and enforce it with a schema while
the model generates ({{part:8}}). This removes a class of failure rather than just
reducing it.

Check your optional arguments. Each one is a decision with a cost
({{eq:optional-is-not-free}}). A tool with eight optional parameters is usually
several tools that were merged to make life easier for whoever built them.

Make every error message name the field and list the allowed values. It is the
change with the best return in this chapter, and it is usually written by whoever
was in a hurry.

Return the smallest useful response in a consistent shape. That raises
$p_{\text{read}}$ and lowers context cost, and both compound over a run.

## 11. Common Mistakes

**Shortening the tool list to fix selection.** {{sec:9-practical-example}} finds
the number of tools nearly free and overlap expensive. Halving an overlapping set
of tools gained $+8.3$ points. Removing the overlap gained $+21.5$.

**Treating optional arguments as free.** Six of them cost $9.3$ points.

**Retrying against a vague error.** Three retries gained $0.9$ points. The same
retries against an informative error gained $16.1$.

**Reporting one tool-use accuracy number.** It is a product of four factors, each
with its own fix ({{eq:four-decisions}}).

**Adding a `mode` parameter instead of a second tool.** It concentrates the blast
radius and makes the description harder to tell apart. It also turns a selection
decision, which the model is good at, into an argument decision, which it is worse
at.

**Optimising the API's own metrics.** A tool that succeeds $84\%$ per call is a
reasonable API but a bad agent tool: over five calls it succeeds only $44\%$.

## 12. Failure Modes

*Silent tool confusion.* The model calls a plausible neighbour of the right tool,
gets a plausible result, and carries on. Nothing raises an error. This is the main
failure of a tool set that has grown by piling up. You cannot see it unless you log
which tool was chosen on every call.

*Retry storms.* A vague error plus an aggressive retry policy produces the same
failing call again and again. This is {{eq:error-message-as-selector}} with
$\phi \approx 0$. It is also one of the non-productive cycles in {{ch:ag-loop}}.

*Context poisoning by long responses.* Large tool outputs fill up the context, make
later decisions worse, and raise cost. Tested on its own, the tool looks fine.

*Schema drift.* A tool's signature changes and the agent's $p_{\text{args}}$ drops,
with no change to the model. Tool-call accuracy is a property of a model *working
against a particular interface*.

*Over-calling.* A system tuned to call tools whenever it might help keeps adding
irrelevant results. Each one is cheap, but over many steps they get expensive.

## 13. Alternatives

**One program instead of many calls.** See {{cite:gao2023pal}} and
{{ch:rsn-tool-assisted}}. Where the steps do not depend on results seen along the
way, have the model write one program and pay the boundary cost once.

**Constrained decoding.** From {{part:8}}: make invalid calls impossible to write.
Where it applies, it is strictly better than checking after the fact.

**Tool retrieval.** For very large tool sets, first retrieve a shortlist of likely
tools, then select from it. {{sec:9-practical-example}} says this is unnecessary
for distinct tools. It does help when the set is truly huge, or when context cost is
the limit. But it adds a retrieval failure before the selection failure.

**Trained tool use.** From {{cite:schick2023toolformer}}: train the model on the
four decisions instead of prompting for them. This raises $p$ for a fixed cost, but
you must do it again whenever the interface changes.

**Fewer, larger tools.** Merging tools makes selection easier but makes arguments
harder and the blast radius bigger. {{sec:9-practical-example}} says this is
usually a bad trade, because selecting among distinct tools is nearly free and
arguments are not.

## 14. Evaluation

Report the accuracy of each of the four stages, not their product. Report them per
tool, not just overall — one badly described tool can cause most of the selection
errors.

Measure the nearest-neighbour distance across your tool descriptions, and track it
as the set grows. It is the early warning sign for the failure that
{{sec:9-practical-example}} measures.

Measure $\phi$ for each tool — the share of failed calls whose retry succeeds. It
measures the quality of your error messages. You can compute it from logs you
already have, and it is the number that {{eq:error-message-as-selector}} depends
on.

Evaluate at the horizon you deploy at. A benchmark that measures single calls
understates the effect of every fix in this chapter, by the exponent $k$.

And evaluate after changing the schema. Tool-call accuracy is a property of a model
working against an interface. A system that has never been measured after an
interface change has not really been measured.

## 15. Advanced Concepts

**Optimising descriptions as a retrieval problem.** You could search for
descriptions that push tools apart while keeping each one findable. This is a
clearly defined optimisation over embeddings, yet it is almost never done. The goal
is to maximise the smallest distance between any two tools in
{{eq:distinctness-not-count}}, while each description stays close to the requests
it should serve. {{maturity:EMERGING}}.

**Error messages as a learned interface.** $\phi$ depends on the message *and* on
the model reading it. You can tune messages for the specific model that reads them,
and measure the result, but almost nobody does. The message that helps a human debug
is not always the one that helps a model retry.

**The trade between calling too often and too rarely.** $p_{\text{when}}$ can go
wrong in two directions with different costs. The right balance should come from the
ratio of those costs, not from a default setting. Almost no system lets you adjust
it.

**Tool composition.** Suppose tools could be chained — one call producing a value
that another uses — described directly rather than passed through the model's
context. Then the number of boundary crossings from {{ch:rsn-tool-assisted}} would
drop sharply. {{cite:gao2023pal}}'s program generation does this implicitly. Doing
it explicitly at the tool layer is {{maturity:RESEARCH FRONTIER}}.

## 16. Connection to Previous Chapters

The per-step accuracy from {{ch:ag-what-is-an-agent}} is {{eq:four-decisions}}, and
this chapter tells you which of its four factors to work on. The $p^k$ compounding
is why the answers matter more in an agent than in a single call.

{{ch:rsn-tool-assisted}} settled when to use a tool at all. Its result on
boundary-crossing cost is why {{sec:13-alternatives}} recommends one program over
many calls when the steps do not depend on each other's results.

The coverage/selection split from {{ch:rsn-test-time-compute}} comes back in
{{eq:error-message-as-selector}}. A retry with no new information is coverage, and
the error message is the selector.

{{part:8}}'s constrained decoding is the strongest fix available. {{part:12}}'s
retrieval is the fallback for tool sets so large that context cost becomes the
limit.

Looking ahead: {{ch:ag-loop}} takes the per-call accuracy this chapter broke down
and puts it inside a loop. {{ch:ag-security}} takes up the point that the tool set
is also the blast radius.

## 17. Exercises

1. In the first listing, lower $D$ from 24 down to 4 and run the tool-count sweep
   again. At what number of dimensions does the number of tools start to matter?
   What does that tell you about {{eq:distinctness-not-count}}?

2. Add a stage that retrieves the top 8 tools and then selects from them. Compare
   it with direct selection at 128 tools in 2 families. Where does it help, and what
   does it cost?

3. Derive {{eq:enumerate-before-remove}}. Find the $r$ at which enumerating beats
   removing, for $p_a = 0.95$ and $p_e = 0.995$.

4. In the second listing, make the quality of the error message depend on which
   argument was wrong. Which argument most deserves a good message?

5. Model over-calling directly. Add a cost for each unnecessary call, and find the
   best $p_{\text{when}}$ setting as that cost changes.

6. Take your own set of tools, embed the descriptions, and compute how far each is
   from its nearest neighbour. Name the three pairs most likely to be confused.

## 18. Interview Questions

1. Your agent calls the wrong tool 15% of the time. What do you check first?

2. Why is adding the 50th tool cheaper than you would expect, and what is expensive
   instead?

3. Should you remove an argument, or limit its values? Why?

4. Why is an optional argument not free?

5. Your agent retries a lot, and its retries succeed barely more often than its
   first calls. What does that tell you?

6. A tool succeeds on 90% of calls. What does that mean for a five-step task, and
   what does it say about the quality of the tool's API?

## 19. Research Questions

1. Can tool descriptions be optimised for being findable and being distinct at the
   same time? How much would that gain over hand-written descriptions?

2. Can you predict $\phi$ — how often a retry succeeds after a given error message —
   from the message alone? Can you generate messages that maximise it for a
   specific model?

3. What decides the effective number of dimensions in a model's tool-matching space?
   Does it differ enough between models to change the conclusion about number
   versus overlap?

4. Can the balance between calling too often and too rarely be set separately for
   each request, rather than once for everything?

5. Constrained decoding removes structural failures. Does that change the remaining
   failures in a way that makes errors of meaning harder to spot?

## 20. Chapter Summary

Tool-call accuracy is four numbers multiplied together ({{eq:four-decisions}}), and
each has a different fix. Reporting only the product hides which one you are losing
to.

**The number of tools is nearly free.** Selection was $100.0\%$ with four tools and
$100.0\%$ with $128$, because distinct points in a space with many dimensions stay
far apart ({{eq:distinctness-not-count}}). What ruins selection is overlap. The same
$64$ tools in two families scored $76.9\%$, and $128$ in two families scored
$67.1\%$. Making a set of distinct tools four times bigger cost nothing. Making one
set less distinct cost $23$ points. **Distinctness matters, not number.** The
number only starts to matter when the requests themselves are vague.

With overlap gone, building arguments is all that is left to improve. Three
arguments at $98.5\%$ each cost more than choosing among $128$ tools. Enumerating
arguments beats removing them ({{eq:enumerate-before-remove}}). That is convenient,
because removing them removes abilities. And optional arguments are not free: six
cost $9.3$ points. "Optional" means "decide whether to fill this in", which is a
decision with two branches ({{eq:optional-is-not-free}}).

**The error message is worth more than any of it.** Three retries against a vague
error gained $0.9$ points. Against a message naming the field and listing the valid
values, they gained $16.1$. A badly designed tool with good errors beat a well
designed tool with bad errors by $6.4$ points, while making fewer calls. The reason
is {{eq:error-message-as-selector}}: a retry with no information is coverage with no
selector, and a retry with information is conditioned on the fault. **An error
message is the cheapest selector in this book.**

All of it compounds. Over five tool calls, the same designs gave $43.94\%$ and
$99.97\%$ task success. That is why tool design is a concern for agents and not just
for APIs — and why nothing in an API's own metrics would tell you.

## 21. Further Reading

Read {{cite:schick2023toolformer}} for the four-decision breakdown this chapter is
built on. It also shows that all four decisions can be trained rather than
prompted.

Read {{cite:gao2023pal}} for the alternative that avoids most of these failures by
avoiding most of the calls, and {{ch:rsn-tool-assisted}} for when that applies.

Read {{cite:liu2024agentbench}} and {{cite:zhou2024webarena}} for what tool-using
agents actually achieve on long, many-step tasks. That shows how much the numbers in
this chapter matter in practice.

Read {{cite:greshake2023indirect}} because the tool set is also the attack surface,
and {{ch:ag-security}} follows that up.
