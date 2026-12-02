---
id: mcp-primitives
number: 172
part: XIX
tier: full
status: draft
requires: [distinctness-not-count, transport-decides-correlation,
           revalidation-is-cheapest, retry-needs-a-verifier]
provides: [decision-cost-versus-dilution, resources-go-stale,
           prediction-reduces-preloading, resource-when-selection-is-weak,
           primitive-is-a-controller-choice]
citations: [mcp2026spec, qin2023toolllm, li2023apibank, greshake2023indirect,
            huang2026mcpthreat]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Say what really separates MCP's three *primitives* — the three basic kinds of
  thing a server can offer. The answer is not the kind of data they carry.
- Explain why a tool call is a decision, and what decisions cost.
- Find the *interior optimum* — the best setting somewhere in the middle, not at
  either extreme — between the cost of decisions and the cost of *context
  dilution* (too much text in the model's view, crowding out what matters).
- Explain why better prediction of what is needed means you should preload
  *less*, not more.
- Apply the *freshness threshold*: the rate of change above which you must
  fetch data live. This threshold decides which primitive to use before any
  other consideration does.

## 2. Why This Matters

{{cite:mcp2026spec}} gives servers three things to offer: **Tools**, **Resources**
and **Prompts**. Many server authors expose everything as a tool, because a tool
can do anything. The result is a server that works less well than it should. And
the reason never shows up in a log, so nobody finds it.

The split between the three is not about the type of data. It is about **who
decides to use the thing** ({{eq:primitive-is-a-controller-choice}}):

- a tool is called by the *model*;
- a resource is included by the *host* (the application running the model,
  such as a chat app or an IDE);
- a prompt is chosen by the *user*.

So choosing between a tool and a resource is really choosing where a decision
lives. And {{ch:ag-tool-calling}} already measured what decisions cost. Every
tool call is a choice, and choices are imperfect. The harmful case is not a call
that fails. It is a call that returns the wrong thing, looks fine, and nobody
notices. {{sec:9-practical-example}} finds that this costs $21.9$ points of task
success when everything is fetched as a tool.

Resources remove the decision, but they charge for it in another way. Everything
you put into the model's context dilutes everything else. In plain words: the
more text the model has in front of it, the harder it is to pay attention to the
part that matters. {{ch:ag-memory}} measured this directly. So the two
primitives are expensive in opposite directions. That means the best answer lies
somewhere in the middle ({{eq:decision-cost-versus-dilution}}).

Two results from finding that middle point are worth the whole chapter.

First, **the better a host can predict what is needed, the *less* it should
preload.** The best preload share moves from $100\%$ to $25\%$ as demand gets
more concentrated on a few items ({{eq:prediction-reduces-preloading}}). Good
prediction lets a small set of resources do the work of a large one.

Second, **the worse the model is at choosing, the more you should choose for
it.** The best preload share moves from $0\%$ to $100\%$ as the model's chance of
picking the right tool falls from $98\%$ to $55\%$
({{eq:resource-when-selection-is-weak}}).

Then the second code listing adds a factor that overrides both. A resource is
read once, when the host builds the context. A tool is read at the moment it is
used. So resources can go *stale* — out of date ({{eq:resources-go-stale}}).
Above roughly $1\%$ change per step, the other questions stop mattering.
Preloading everything falls from $100\%$ to $22.5\%$ success, while fetching
everything does not move at all.

## 3. Prerequisites

{{ch:ag-tool-calling}}'s {{eq:distinctness-not-count}}. It showed that
*selection reliability* — how often the model picks the right tool — is one of
the two numbers that decide the split in this chapter.

{{ch:ag-memory}}'s dilution result. Dilution is the price resources pay.

{{ch:as-long-running}}'s {{eq:revalidation-is-cheapest}}. This chapter measures
a single-turn version of it.

{{ch:as-specialized}}'s {{eq:retry-needs-a-verifier}}. It explains why a wrong
fetch is worse than a failed one.

{{ch:mcp-architecture}} for the three roles. "The host decides" only means
something once you know that host, client and server are separate parts.

## 4. Intuitive Explanation

Imagine a server author who wants to give an agent access to a project's
documentation. There are three ways to do it, and MCP's three primitives match
them exactly.

**A tool**: `search_docs(query)`. The model decides when to call it, and with
what search words.

**A resource**: the documentation is content with an address, which the host
can include in the context. The host decides whether this turn needs it.

**A prompt**: a ready-made workflow — "review this file against the style
guide" — that the user starts, usually from a menu or a slash command.

Notice that the *data* is the same in all three cases. What changes is who
starts the action. That is the real difference. It is also why "expose
everything as tools" is a design mistake, not a shortcut. It hands every
decision to the model. That includes decisions the host or the user could have
made correctly, and for free.

Why does that matter? Because a tool call is a decision, and decisions have an
error rate. {{ch:ag-tool-calling}} found that tool selection copes well with a
*large* inventory of tools, but breaks down when tools *overlap*. Any real server
has overlap. `search_docs`, `get_readme`, `list_files` and `read_file` are four
different ways to reach the same content. The model has to guess which one fits.

The costly failure is subtle. A call that returns an error gets retried, and
{{ch:ag-tool-calling}} showed that a good error message makes that retry cheap.
The expensive case is a call that *succeeds and returns the wrong thing*. The
model asked for the wrong document. It got a real document back. It has no way
to tell anything went wrong. {{sec:9-practical-example}} assumes that $45\%$ of
selection errors are of this unnoticed kind, and finds that they make up most of
the decision cost.

A resource removes the decision completely. The host includes the content.
There is nothing for the model to get wrong.

But context is not free. {{ch:ag-memory}} found that making a context window
longer made recall of recent facts *worse*. Everything in the context competes
with everything else for attention. So preloading has a real cost. You pay it
on every turn, whether the content was needed or not. Think of a desk: the more
papers you pile on it, the longer it takes to find the one you need.

Two costs pulling in opposite directions means the best point is in the middle.
Where it sits depends on two things you can measure.

The first is how well the host can predict what a turn will need. Here the
answer runs against intuition. When demand is *concentrated* — most turns need
the same few items — preloading becomes *more efficient*. A small preloaded set
captures most of the benefit. Anything you add beyond it is pure dilution. So
**better prediction means less preloading**, not more.

The second is how good the model is at choosing. That is
{{ch:ag-tool-calling}}'s number. If the model picks well, let it pick; resources
would only add dilution. If it picks badly, decide for it.

Then there is the factor that overrides both, and most tools-versus-resources
discussions leave it out: **a resource is a snapshot.** The host read it when it
put the turn together. The model uses it eight steps later. If the real thing
changed in between, the model is reasoning about a world that no longer exists.
And nothing raises an error. It is like planning your route with a map printed
this morning, when a road closed at lunchtime. This is {{ch:as-long-running}}'s
silent drift, squeezed from days into a single turn. {{sec:9-practical-example}}
finds that it decides the whole question once things change by more than about
one percent per step.

## 5. Formal Explanation

Write the three primitives as a map from each capability to its *initiator* —
the party that starts it:

$$\text{Tool} \mapsto \text{model}, \qquad \text{Resource} \mapsto \text{host}, \qquad \text{Prompt} \mapsto \text{user}$$ (eq:primitive-is-a-controller-choice)

Each initiator knows different things and makes mistakes at a different rate.

- The model knows what its current reasoning needs, but picks imperfectly.
- The host knows the task and the history, but cannot see the model's
  reasoning.
- The user knows exactly what they want, but has to act on purpose.

**Choosing a primitive means choosing which of these three makes the
decision.** The rest of this section puts a price on that choice for the two
automatic cases: tools and resources.

Suppose a task needs $k$ items taken from an inventory of $n$. A fraction $\phi$
of the inventory is preloaded as resources. The rest is fetched with tools.

**Decision cost.** Each fetch picks the right item with probability $s$. A wrong
pick is noticed with probability $\nu$ and retried. Otherwise the task carries on
with the wrong content and fails. For one fetch:

$$p_{\text{fetch}} = s + (1-s)\nu s' , \qquad p_{\text{poison}} = (1-s)(1-\nu)$$

In plain words: a fetch "poisons" the task when the model both picks wrong and
fails to notice. Over the $k(1-\phi)$ expected fetches, the chance of getting
through safely is $\big(1 - p_{\text{poison}}\big)^{k(1-\phi)}$. This is
**decreasing in $(1-\phi)$**: the more you fetch, the more chances you have to
fetch wrong.

**Dilution cost.** With $r = \phi n$ items in the context, the chance of
getting each reasoning step right goes down:

$$p_{\text{step}}(r) = p_0\big(1 - \delta \max(r - k, 0)\big)$$

So the reasoning survives with probability $p_{\text{step}}(r)^k$. This is
**decreasing in $\phi$**: the more you preload, the more crowded the context.
Total success is the two multiplied together:

$$S(\phi) = \big(1 - (1-s)(1-\nu)\big)^{k(1-\phi)} \cdot p_{\text{step}}(\phi n)^{k}$$ (eq:decision-cost-versus-dilution)

The first factor goes up as $\phi$ grows, and the second goes down. Take the
logarithm: $\log S$ becomes a straight rising line plus a curve that bends
downward (a *concave* term). Such a sum has a peak in the middle whenever both
parts are active. That peak is the interior optimum.

**Prediction.** Suppose demand is skewed, with a concentration $\kappa$. Then
the top $\phi n$ items cover a share $\phi^{1/\kappa}$ of what is needed, not
just $\phi$. In plain words: if most requests hit a few popular items,
preloading those few covers far more than their share. The benefit term becomes
$\big(1-(1-s)(1-\nu)\big)^{k(1-\phi^{1/\kappa})}$, while the dilution term stays
the same. Taking the derivative gives:

$$\frac{\partial \phi^*}{\partial \kappa} < 0$$ (eq:prediction-reduces-preloading)

**Concentration lowers the best preload fraction.** It makes the benefit rise
very steeply near zero, without changing the cost. So the next resource you add
stops paying for itself sooner.

**Selection.** Take the derivative of $S$ with respect to $\phi$. Note that the
benefit term grows with $(1-s)(1-\nu)$, the rate of unnoticed wrong picks:

$$\frac{\partial \phi^*}{\partial s} < 0$$ (eq:resource-when-selection-is-weak)

**A resource is what you build when the model cannot reliably choose the tool.**

**Freshness.** Take an item preloaded at step $0$ and used at step $a$. If it
changes with probability $v$ each step, it is stale with probability
$1 - (1-v)^a$. Over $k$ preloaded items used, on average, at step $\bar{a}$:

$$S_{\text{fresh}}(\phi) = S(\phi)\cdot\big((1-v)^{\bar{a}}\big)^{k\phi}$$ (eq:resources-go-stale)

This factor equals $1$ at $v=0$, meaning nothing ever changes. It falls
exponentially in $v\bar{a}k\phi$ — very fast. A fetched item has no such factor,
because it is read at the moment it is used. So there is a threshold rate of
change above which $\phi^* = 0$, no matter what $s$ and $\kappa$ are:

$$v^* \approx \frac{-\log\big(1-(1-s)(1-\nu)\big)}{\bar{a}}$$

**Freshness decides first.** The other two considerations only matter below
the threshold.

## 6. Mathematical Foundation

Three lessons come out of the maths.

**The best point is in the middle only when both costs are active.** Look at
{{eq:decision-cost-versus-dilution}}. If selection is perfect, the benefit term
disappears and $\phi^* = 0$: fetch everything. If context is free, the cost term
disappears and $\phi^* = 1$: preload everything. Real systems sit between these
corners. That is why "always prefer resources" and "always prefer tools" are both
wrong — and why each can be defended by pointing at one corner case.

**Prediction changes the shape of the benefit, not its size.**
{{eq:prediction-reduces-preloading}} feels wrong at first. Surely concentrated
demand should justify more preloading? It justifies *more effective* preloading,
and that is a reason to do less of it. The top tenth of items already carries the
value.

**The freshness factor is exponential in $\bar{a}$, and $\bar{a}$ is growing.**
That symbol is the average step at which preloaded content gets used. It rises as
turns get longer, and agent turns are getting longer. So $v^*$, the safe
threshold, falls over time. In plain words: **content that was safe to preload
becomes unsafe without changing at all.** The content stays the same; the turn
around it gets longer.

## 7. Internal Mechanics

### 7.1 The controller distinction, drawn properly

```mermaid {#fig:primitive-control caption="The three primitives differ by who initiates, not by what they carry. The same documentation can be all three."}
flowchart TD
    U[user] -->|invokes| P[Prompt: templated workflow]
    H[host] -->|includes| R[Resource: addressed content]
    LM[model] -->|calls| T[Tool: a function]
    P --> CTX[the turn's context]
    R --> CTX
    T --> CTX
    CTX --> LM
```

A common shortcut is to say "tools do things, resources are data". It breaks at
once. A read-only `get_document` tool is a tool, and it returns data. The
distinction only holds up when you see it as a question of *who starts it*.

Here is a practical test for a server author: **could the host know it needs
this before the model asks?** If yes, make it a resource. If the answer depends
on the model's reasoning, make it a tool. If a human would reach for it on
purpose, make it a prompt.

### 7.2 Prompts, which are the least used and the most underrated

Prompts get the least attention of the three. Yet they solve a problem the other
two cannot.

A prompt is a *tested path*. The user starts it, so starting it is not a model
decision and cannot be picked wrongly. Its content is written by a person, so it
can hold the wording, the order of steps and the rules that were found to work.

That makes a prompt {{ch:ag-what-is-an-agent}}'s *router* applied to what the
user wants. (A router sends common cases down fixed, known-good paths.) It
handles the common cases with no decision cost at all, and it does not try to
handle the rare ones. For a workflow the same team runs every day, that is a very
good trade. You get it without any of {{sec:9-practical-example}}'s arithmetic.

Why are prompts underused? Because someone has to notice that a workflow keeps
repeating. That is an observation about how people use the system, not about the
code, so it is easy to miss.

### 7.3 Resource design: addressing and subscription

A resource is identified by a URI — an address, like a web link. That makes two
things possible that a tool result does not offer.

**Stable reference.** The same URI names the same thing across turns. So a host
can cache it (keep a copy), diff it (compare versions) and re-read it. The
re-validation in {{sec:9-practical-example}} depends on this.

**Selective inclusion.** The host can cheaply list what is available and include
only what this turn probably needs. That is exactly the behaviour
{{eq:prediction-reduces-preloading}} rewards.

The design lesson: resource URIs should be *stable and meaningful*. A URI that
holds a search query rather than an identity — `search?q=...` — cannot be
cached, compared or re-checked. It is a tool dressed up as a resource.

### 7.4 Why a wrong fetch is worse than a failed one

{{sec:9-practical-example}} assumes that $45\%$ of selection errors go
unnoticed, and that assumption carries most of the decision cost. It is
{{ch:as-specialized}}'s finding, applied inside a single call.

A failed fetch is a checked event. Something returned an error, and the model
knows. {{ch:ag-tool-calling}}'s result about error messages applies, and the
retry is cheap. A fetch that returns the wrong document is different. It returns
a *well-formed, believable* document. There is no *verifier* — nothing that
checks the answer. The model carries on.

This leads to a concrete server-design rule that costs nothing: **make it
possible to tell whether the thing returned is the thing requested.** Echo the
identity in the response — the document's title, its URI, its version. Then a
wrong pick becomes visible instead of silent. It is like a waiter repeating your
order back to you. This is the cheapest way to shrink $(1-\nu)$, the share of
wrong picks nobody notices. Almost no server does it.

### 7.5 Tool descriptions are an instruction channel

{{cite:huang2026mcpthreat}} tested seven MCP clients. They found that **tool
poisoning — hostile instructions hidden in a tool's metadata — was the most
common and most harmful client-side weakness**. They traced it to weak static
checks and poor visibility of parameters.

That is a security finding. It is also a design finding, because it comes from
something true of every server. A tool's description is text that reaches the
model. So it acts as an instruction, whether or not anyone wrote it as one. The
same goes for the contents of resources, which is the attack route
{{cite:greshake2023indirect}} described.

{{cite:mcp2026spec}} says this in its own security principles: tool annotations
"should be considered untrusted, unless obtained from a trusted server."
{{ch:mcp-security}} covers this properly. The point here is narrower. Your choice
of primitive decides *how much* untrusted text reaches the model by default. And
resources — which are included without any decision — are the largest such
channel.

### 7.6 The combined rule

Putting both listings together gives four rules.

**Above about $1\%$ change per step, use tools.** Freshness wins, and nothing
else matters.

**Below that, set the preload fraction from selection reliability and demand
skew.** Weak selection pushes you toward resources. Concentrated demand pushes
you toward a small, well-chosen set of resources rather than a large one.

**Re-check whatever you do preload**, at least once in the middle of the turn.
That was worth $+28.7$ points at high rates of change, for the price of one
extra read. It is the same fix {{ch:as-long-running}} found cheapest, at a scale
a thousand times larger.

**And use prompts wherever a workflow repeats.** A path the user starts has no
decision cost at all.

### 7.7 What this means for a server author

The rule that follows is unusual: **a good server offers the same underlying
capability through more than one primitive**, and lets the host choose.

Take documentation again. Offer it as a resource for hosts that can predict when
it is needed. Offer it as a search tool for hosts that cannot. And offer it as a
prompt for the daily review workflow that uses it. That looks like duplication,
but it is not. It places the same content at three different points on
{{eq:decision-cost-versus-dilution}}'s curve. A host with a different selection
reliability, or a different turn length, can then sit where it should.

A server that offers only one primitive forces every host to the same operating
point. {{sec:9-practical-example}} shows that point being wrong by fifty-six
points in the worst case.

### 7.8 The failure each initiator is prone to

{{eq:primitive-is-a-controller-choice}} says the three primitives differ by who
decides. Each decider fails in its own way. Naming the three failures is more
useful than naming the three primitives. When something goes wrong, the failure
tells you which one you are looking at.

**The model decides wrongly.** It picks a believable but wrong tool, gets a
well-formed answer to the wrong question, and carries on. This is the tool
failure. {{sec:9-practical-example}} finds it to be the bigger part of decision
cost. Its signature: a confidently wrong answer, where the trace shows a
successful call.

**The host decides wrongly.** It includes content the turn did not need
(dilution). Or it leaves out content the turn did need (so a fetch has to happen
anyway). Or it includes content that has since changed (staleness). All the
resource failures are failures of prediction. Their shared signature is that
nothing in the trace looks wrong at all, because including a resource is not an
event that gets logged.

**The user decides wrongly.** They start a prompt in a situation it was not
written for. This is the least harmful of the three, because it is the most
visible. The person who made the choice is right there, sees the result, and can
tell that the workflow did not fit.

Keep this ordering by visibility in mind, because it runs opposite to the
ordering by *autonomy* (how automatic the decider is). The most automatic decider
fails most silently. The least automatic fails most obviously. So moving a
capability from prompt to resource to tool buys convenience and gives up
detectability. That is {{ch:as-specialized}}'s verifier argument again, this
time as a statement about interface design rather than about domains.

It also tells you where to look when something is going wrong and you cannot see
what. Resource failures leave no trace. So if a system's errors are invisible,
suspect its resources first.

## 8. Implementation

There are two listings. The first trades decision cost against dilution. The
second adds freshness, which turns out to decide the question first.

```python {tier=A name=decision-cost-versus-dilution}
"""Why there are three primitives instead of one.

cite:mcp2026spec defines Tools, Resources and Prompts, and the split is not by
data type. It is by WHO DECIDES to use the thing:

  Tools      the MODEL decides, by emitting a call
  Resources  the HOST decides, by including content
  Prompts    the USER decides, by invoking a workflow

The common server-design error is to expose everything as a tool, on the grounds
that a tool can do anything. It can, and every tool call is a DECISION -- and
ch:ag-tool-calling measured what decisions cost when the inventory is not
perfectly distinct.

A resource removes the decision by putting the content in context directly. That
is not free either: ch:ag-memory found that everything in context dilutes
everything else. So there is a real trade, and this listing locates it
(eq:decision-cost-versus-dilution).
"""
import numpy as np

rng = np.random.default_rng(4127)

M = 50000
N_ITEMS = 40            # distinct pieces of context a task might need
NEEDED = 5              # how many a given task actually needs
P_SELECT = 0.90         # chance the model picks the right item to fetch
P_NOTICE = 0.55         # chance a wrong fetch is RECOGNISED as wrong
BASE = 0.995            # per-step success with everything present and undiluted


def dilution(loaded):
    """ch:ag-memory's effect: recall of any one item degrades as context grows.
    Modelled as a gentle decay in the per-step success rate."""
    return BASE * (1.0 - 0.0009 * max(loaded - NEEDED, 0))


def run(preload_frac, m=M, n_items=N_ITEMS, needed=NEEDED,
        p_select=P_SELECT, hit_rate=None):
    """`preload_frac` of the inventory is included as resources; the rest must be
    fetched by tool call. A task needs `needed` items. Items that were preloaded
    are simply present; items that were not cost a call that may pick wrong."""
    n_pre = int(round(preload_frac * n_items))
    # Which items a task needs, and whether each happened to be preloaded.
    # Preloading is prioritised by how often an item is needed, which is what a
    # host would actually do.
    if hit_rate is None:
        # Uniform demand: a preloaded item is useful with probability n_pre/n.
        pre_hits = rng.binomial(needed, n_pre / n_items, m)
    else:
        # Skewed demand: the most-needed items are preloaded first, so the
        # preloaded set covers more than its share.
        cover = min(1.0, (n_pre / n_items) ** (1.0 / max(hit_rate, 1e-6)))
        pre_hits = rng.binomial(needed, cover, m)
    to_fetch = needed - pre_hits
    # Each fetch is a decision that can go wrong. The damaging case is not a
    # fetch that fails -- it is one that returns the WRONG item plausibly, which
    # ch:as-specialized's weak-verifier result says often goes unnoticed.
    got = np.zeros(m, dtype=np.int64)
    calls = np.zeros(m, dtype=np.int64)
    poisoned = np.zeros(m, dtype=bool)
    for k in range(needed):
        active = np.flatnonzero(to_fetch > k)
        if not len(active):
            continue
        calls[active] += 1
        ok = rng.random(len(active)) < p_select
        got[active[ok]] += 1
        wrong = active[~ok]
        if len(wrong):
            noticed = rng.random(len(wrong)) < P_NOTICE
            # Noticed: retry, and the error message narrows the choice.
            r = wrong[noticed]
            calls[r] += 1
            again = rng.random(len(r)) < 0.93
            got[r[again]] += 1
            # Unnoticed: the task proceeds on wrong context.
            poisoned[wrong[~noticed]] = True
    have = pre_hits + got
    # The task succeeds if it has everything it needed and the diluted context
    # still supports the reasoning.
    p = dilution(n_pre)
    reason_ok = rng.random(m) < p ** needed
    ok = (have >= needed) & reason_ok & ~poisoned
    return float(ok.mean()), float(calls.mean()), n_pre


print(f"{M:,} tasks. {N_ITEMS} pieces of context exist; each task needs")
print(f"{NEEDED}. A tool fetch is a decision correct {P_SELECT:.0%} of the time;")
print(f"a wrong fetch is noticed {P_NOTICE:.0%} of the time and retried, and")
print("otherwise poisons the task. A preloaded resource needs no decision.")
print()
print(f"{'preloaded':>11}{'items':>8}{'success':>10}{'tool calls':>12}")
print("-" * 41)
tab = {}
for f in (0.0, 0.1, 0.25, 0.5, 0.75, 1.0):
    r = run(f)
    tab[f] = r
    print(f"{f:>11.0%}{r[2]:>8}{r[0]:>10.1%}{r[1]:>12.2f}")

best = max(tab, key=lambda k: tab[k][0])

print()
print()
print("The two costs separated. 'Decision cost' is what the fetches lose;")
print("'dilution cost' is what the loaded context loses.")
print()
print(f"{'preloaded':>11}{'decision cost':>15}{'dilution cost':>15}"
      f"{'total loss':>12}")
print("-" * 53)
sep = {}
for f in (0.0, 0.25, 0.5, 0.75, 1.0):
    n_pre = int(round(f * N_ITEMS))
    # Decision-only: no dilution.
    d_only = run(f)
    p = dilution(n_pre)
    dil = 1.0 - p ** NEEDED
    dec = 1.0 - d_only[0] / max(p ** NEEDED, 1e-9)
    sep[f] = (dec, dil)
    print(f"{f:>11.0%}{dec:>15.1%}{dil:>15.1%}{1 - d_only[0]:>12.1%}")

print()
print()
print("The optimum moves with how well the host can PREDICT what is needed.")
print("A skew of 1 means demand is uniform; higher means a few items dominate.")
print()
print(f"{'demand skew':>13}" + "".join(f"{'pre ' + format(f, '.0%'):>11}"
                                       for f in (0.0, 0.25, 0.5, 1.0))
      + f"{'best':>9}")
print("-" * 66)
sk = {}
for s in (1.0, 1.6, 2.5, 4.0):
    row = [run(f, hit_rate=s)[0] for f in (0.0, 0.25, 0.5, 1.0)]
    names = ["0%", "25%", "50%", "100%"]
    sk[s] = (row, names[int(np.argmax(row))])
    print(f"{s:>13.1f}" + "".join(f"{v:>11.1%}" for v in row)
          + f"{sk[s][1]:>9}")

print()
print()
print("And with selection reliability, which is ch:ag-tool-calling's variable.")
print("A server whose tools are hard to tell apart should preload more.")
print()
print(f"{'selection':>11}" + "".join(f"{'pre ' + format(f, '.0%'):>11}"
                                     for f in (0.0, 0.25, 0.5, 1.0))
      + f"{'best':>9}")
print("-" * 64)
sl = {}
for ps in (0.98, 0.90, 0.75, 0.55):
    row = [run(f, p_select=ps)[0] for f in (0.0, 0.25, 0.5, 1.0)]
    names = ["0%", "25%", "50%", "100%"]
    sl[ps] = (row, names[int(np.argmax(row))])
    print(f"{ps:>11.0%}" + "".join(f"{v:>11.1%}" for v in row)
          + f"{sl[ps][1]:>9}")

print(f"""
The first table has an interior optimum, which is the whole reason there are
three primitives instead of one. Preloading nothing gives {tab[0.0][0]:.1%};
preloading everything gives {tab[1.0][0]:.1%}; the best row is
{best:.0%} at {tab[best][0]:.1%}.

The second table separates the two costs and shows them crossing. Decision cost
falls from {sep[0.0][0]:.1%} to {sep[1.0][0]:.1%} as fetches are eliminated;
dilution cost rises from {sep[0.0][1]:.1%} to {sep[1.0][1]:.1%} as context grows.
**Neither primitive is free, and they are expensive in opposite directions**
(eq:decision-cost-versus-dilution).

Note what the decision cost actually consists of. It is not fetches that fail --
those get retried. It is fetches that return the wrong thing PLAUSIBLY and are not
noticed, which happens {1 - P_NOTICE:.0%} of the time a selection goes wrong. That
is ch:as-specialized's weak-verifier result appearing inside a tool call: **the
damaging failure is the one the model cannot see.**

The third table contains the result that reverses the intuition. As demand
concentrates -- a few items needed by most tasks -- the best preload fraction goes
DOWN, from {sk[1.0][1]} at uniform demand to {sk[4.0][1]} at a skew of {4.0}.

The reason is that skew makes preloading EFFICIENT rather than making it more
necessary. When a quarter of the inventory covers most of the demand, preloading
that quarter captures nearly all of the benefit, and preloading more only adds
dilution. **The better you can predict what is needed, the less you need to
preload** -- because prediction is what lets a small resource set do the work of a
large one.

Which means a host that cannot predict demand at all faces the worst version of
this trade, and its best move is not a middle setting but one of the extremes.

The fourth table is the actionable one, and it is ch:ag-tool-calling's variable.
At {0.98:.0%} selection reliability the best policy is to preload {sl[0.98][1]} --
let the model choose, it is good at it. At {0.55:.0%} the best policy is
{sl[0.55][1]}, and the gap between the extremes at that reliability is
{sl[0.55][0][3] - sl[0.55][0][0]:+.1%}.

**A resource is what you build when the model cannot reliably choose the tool.**
That is the practical content of the primitive distinction: tools put the decision
in the model, resources take it away, and which is right depends on a number
ch:ag-tool-calling told you how to measure.

So the rule is not "prefer resources" or "prefer tools". It is: measure your
selection reliability, measure your demand skew, and let those two numbers pick
the split.""")
```

The second listing asks what preloading costs in freshness.

```python {tier=A name=resources-go-stale}
"""The other half of the primitive choice, which is freshness.

The previous listing traded a DECISION against DILUTION and found an interior
optimum. It assumed the preloaded content was correct, and that assumption is the
one that fails in production.

A resource is included in context at the start of a turn. A tool is called when
the model wants it. So a resource carries whatever the world looked like when the
host assembled the context, and a tool carries whatever it looks like now
(eq:resources-go-stale).

That is ch:as-long-running's drift arriving at the scale of a single turn, and it
is the axis the tools-versus-resources discussion usually leaves out.
"""
import numpy as np

rng = np.random.default_rng(4159)

M = 50000
NEEDED = 5
TURN_LEN = 9            # steps in a turn, over which preloaded content ages
P_SELECT = 0.90
P_NOTICE = 0.55


def run(preload_frac, volatility, m=M, needed=NEEDED, turn_len=TURN_LEN,
        p_select=P_SELECT, revalidate=False):
    """`volatility` is the chance a given item changes per step of the turn.
    Preloaded items are read at step 0 and used later; fetched items are read
    when used. `revalidate` re-reads preloaded items at the halfway point."""
    n_pre = rng.binomial(needed, preload_frac, m)
    n_fetch = needed - n_pre
    # Preloaded items are used at a random step, having aged since step 0.
    age = rng.integers(1, turn_len + 1, (m, needed))
    if revalidate:
        age = np.minimum(age, np.maximum(age - turn_len // 2, 1))
    stale_p = 1.0 - (1.0 - volatility) ** age
    idx = np.arange(needed)[None, :]
    is_pre = idx < n_pre[:, None]
    stale = (rng.random((m, needed)) < stale_p) & is_pre
    # Fetched items are current, but the fetch is a decision.
    poisoned = np.zeros(m, dtype=bool)
    missing = np.zeros(m, dtype=bool)
    calls = np.zeros(m, dtype=np.int64)
    for k in range(needed):
        active = np.flatnonzero(n_fetch > k)
        if not len(active):
            continue
        calls[active] += 1
        ok = rng.random(len(active)) < p_select
        wrong = active[~ok]
        if len(wrong):
            noticed = rng.random(len(wrong)) < P_NOTICE
            r = wrong[noticed]
            calls[r] += 1
            again = rng.random(len(r)) < 0.93
            missing[r[~again]] = True
            poisoned[wrong[~noticed]] = True
    ok = ~poisoned & ~missing & ~stale.any(1)
    return float(ok.mean()), float(calls.mean()), float(stale.any(1).mean())


print(f"{M:,} tasks needing {NEEDED} items over a {TURN_LEN}-step turn.")
print("Preloaded items are read once at the start; fetched items are current.")
print()
print(f"{'preloaded':>11}" + "".join(f"{'vol ' + format(v, '.1%'):>13}"
                                     for v in (0.0, 0.005, 0.02, 0.06)))
print("-" * 63)
tab = {}
for f in (0.0, 0.25, 0.5, 0.75, 1.0):
    row = tuple(run(f, v)[0] for v in (0.0, 0.005, 0.02, 0.06))
    tab[f] = row
    print(f"{f:>11.0%}" + "".join(f"{x:>13.1%}" for x in row))

print()
print()
print("The best preload fraction at each volatility, and what it costs to get")
print("it wrong in either direction.")
print()
FRACS = (0.0, 0.25, 0.5, 0.75, 1.0)
print(f"{'volatility':>12}{'best preload':>14}{'best':>9}"
      f"{'all-resource':>14}{'all-tool':>11}")
print("-" * 60)
opt = {}
for v in (0.0, 0.002, 0.01, 0.03, 0.08):
    row = [run(f, v)[0] for f in FRACS]
    b = int(np.argmax(row))
    opt[v] = (FRACS[b], row[b], row[-1], row[0])
    print(f"{v:>12.1%}{FRACS[b]:>14.0%}{row[b]:>9.1%}{row[-1]:>14.1%}"
          f"{row[0]:>11.1%}")

print()
print()
print("How much staleness there actually is, which is the quantity nobody")
print("measures because a stale resource produces no error.")
print()
print(f"{'volatility':>12}{'stale rate, all-resource':>26}{'success':>10}")
print("-" * 48)
st = {}
for v in (0.0, 0.002, 0.01, 0.03, 0.08):
    r = run(1.0, v)
    st[v] = (r[2], r[0])
    print(f"{v:>12.1%}{r[2]:>26.1%}{r[0]:>10.1%}")

print()
print()
print("Re-reading resources partway through the turn is the cheap fix, and it")
print("is ch:as-long-running's re-validation at a much smaller scale.")
print()
print(f"{'volatility':>12}{'no revalidation':>17}{'revalidated':>13}{'gain':>9}")
print("-" * 51)
rv = {}
for v in (0.002, 0.01, 0.03, 0.08):
    a = run(1.0, v)[0]
    b = run(1.0, v, revalidate=True)[0]
    rv[v] = (a, b)
    print(f"{v:>12.1%}{a:>17.1%}{b:>13.1%}{b - a:>+9.1%}")

print()
print()
print("And the turn length, since a longer turn ages its preloaded context more.")
print()
print(f"{'turn steps':>12}{'all-resource':>14}{'all-tool':>11}{'best':>13}")
print("-" * 50)
tl = {}
for L in (2, 5, 12, 30):
    a = run(1.0, 0.02, turn_len=L)[0]
    b = run(0.0, 0.02, turn_len=L)[0]
    tl[L] = (a, b)
    print(f"{L:>12}{a:>14.1%}{b:>11.1%}"
          f"{('resources' if a > b else 'tools'):>13}")

print(f"""
The first table has a crossover in it, and the crossover is sharp.

At zero volatility, preloading everything gives {tab[1.0][0]:.1%} against
{tab[0.0][0]:.1%} for fetching everything -- resources win by
{tab[1.0][0] - tab[0.0][0]:.1f} points, exactly as the previous listing said they
should when selection is imperfect. At {0.06:.0%} volatility per step, preloading
everything gives {tab[1.0][3]:.1%} against {tab[0.0][3]:.1%}.

**The same design that wins by twenty-two points loses by fifty-six, and the only
thing that changed is how fast the world moves** (eq:resources-go-stale).

The second table locates the crossover at about {0.01:.0%} volatility per step.
Below it, preload; above it, fetch. That is a usable rule and it is stated in a
unit teams can actually measure -- how often does this thing change, per step of a
turn.

The third table is why this goes unnoticed. At {0.03:.0%} volatility,
{st[0.03][0]:.1%} of tasks are working from at least one stale item, and **a stale
resource produces no error**. It is well-formed, it is plausible, it was correct
recently. The task completes and the answer is wrong, which is
ch:as-long-running's silent drift compressed from days into a single turn.

The fourth table is the fix, and it is the same fix that chapter found. Re-reading
preloaded resources partway through the turn is worth
{rv[0.01][1] - rv[0.01][0]:+.1%} at {0.01:.0%} volatility and
{rv[0.08][1] - rv[0.08][0]:+.1%} at {0.08:.0%}, for one extra read.

**Re-validation is the cheapest intervention at every scale this book has measured
it** -- across a week-long workflow in ch:as-long-running and across a nine-step
turn here.

The last table adds the variable that makes this worse over time. A two-step turn
favours resources ({tl[2][0]:.1%} against {tl[2][1]:.1%}); a thirty-step turn
favours tools by {tl[30][1] - tl[30][0]:.1f} points at the same volatility.

Agentic turns are getting longer, which means **content that was safe to preload
becomes unsafe to preload without anything about it changing.** A resource set
tuned when turns were three steps will quietly rot when turns become twenty, and
the symptom will be wrong answers rather than errors.

Putting the two listings together gives the rule the primitive split is really
for:

**Preload as resources what is stable, predictable and hard to select. Fetch as
tools what is volatile.** Stability decides it first -- above about
{0.01:.0%} per-step volatility nothing else matters -- and below that threshold,
selection reliability and demand skew decide the fraction.""")
```

## 9. Practical Example

The first listing runs tasks that need five of forty context items. Tool
selection is correct $90\%$ of the time, and wrong selections are noticed $55\%$
of the time:

```
  preloaded   items   success  tool calls
-----------------------------------------
         0%       0     76.1%        5.28
        25%      10     78.9%        3.96
        50%      20     80.5%        2.63
       100%      40     83.1%        0.00
```

Here are the two costs, shown separately:

```
  preloaded  decision cost  dilution cost  total loss
-----------------------------------------------------
         0%          21.9%           2.5%       23.8%
        50%          11.5%           8.9%       19.4%
       100%          -0.1%          16.9%       16.8%
```

**The curves cross** ({{eq:decision-cost-versus-dilution}}). Decision cost falls
from $21.9\%$ to nothing as you remove fetches. Dilution rises from $2.5\%$ to
$16.9\%$ as the context grows. Most of the decision cost comes from *wrong
fetches nobody noticed*, not from failed ones. That is {{ch:as-specialized}}'s
weak-verifier result, happening inside a single call.

Now watch what happens as demand gets more concentrated:

```
  demand skew     pre 0%    pre 25%    pre 50%   pre 100%     best
------------------------------------------------------------------
          1.0      75.9%      79.2%      80.4%      83.1%     100%
          2.5      75.7%      85.8%      86.3%      82.8%      50%
          4.0      75.8%      88.7%      87.6%      82.9%      25%
```

**The better you can predict what is needed, the less you should preload**
({{eq:prediction-reduces-preloading}}). Concentration makes preloading
efficient. A small set captures the benefit, and the rest is pure dilution.

And here it is against selection reliability:

```
  selection     pre 0%    pre 25%    pre 50%   pre 100%     best
----------------------------------------------------------------
        98%      92.8%      92.1%      88.9%      83.1%       0%
        90%      75.9%      79.3%      80.4%      83.1%     100%
        55%      28.8%      38.6%      51.1%      82.8%     100%
```

**A resource is what you build when the model cannot reliably choose the tool**
({{eq:resource-when-selection-is-weak}}). At $55\%$ selection, the difference is
a $54$-point swing. In plain words: when the model picks the right tool only a
little more than half the time, choosing for it changes the outcome enormously.

The second listing adds freshness over a nine-step turn:

```
  preloaded     vol 0.0%     vol 0.5%     vol 2.0%     vol 6.0%
---------------------------------------------------------------
         0%        77.8%        77.8%        77.6%        78.4%
        50%        88.5%        82.8%        69.0%        43.3%
       100%       100.0%        88.6%        60.5%        22.5%
```

**The same design that wins by $22.2$ points loses by $55.9$.** The only thing
that changed is how fast the world moves ({{eq:resources-go-stale}}). Notice
that the all-tool row barely moves. Fetched content is current by construction,
because it is read when it is used.

Here is the crossover point:

```
  volatility  best preload     best  all-resource   all-tool
------------------------------------------------------------
        0.0%          100%   100.0%        100.0%      77.8%
        0.2%          100%    95.0%         95.0%      77.7%
        1.0%            0%    78.2%         77.8%      78.2%
        8.0%            0%    78.2%         14.0%      78.2%
```

It sits at about $1\%$ change per step. Below it, preload. Above it, fetch.

Why does this go unnoticed?

```
  volatility  stale rate, all-resource   success
------------------------------------------------
        1.0%                     22.2%     77.8%
        3.0%                     52.4%     47.6%
        8.0%                     86.2%     13.8%
```

At $3\%$ change per step, more than half of tasks work from at least one stale
item. And **a stale resource produces no error.** It is well-formed, believable,
and was correct a short while ago.

Re-validation — re-reading the resource partway through:

```
  volatility  no revalidation  revalidated     gain
---------------------------------------------------
        1.0%            77.8%        90.2%   +12.4%
        8.0%            13.9%        42.6%   +28.7%
```

It costs one extra read. **Re-validation is the cheapest fix at every scale this
book has measured it.** That holds across a week-long workflow in
{{ch:as-long-running}}, and across a nine-step turn here.

And turn length:

```
  turn steps  all-resource   all-tool         best
--------------------------------------------------
           2         86.0%      77.3%    resources
          12         52.4%      77.8%        tools
          30         22.8%      77.7%        tools
```

Agent turns are getting longer. So **content that was safe to preload becomes
unsafe without anything about it changing.**

## 10. Production Considerations

Sort each capability by who can know it is needed: the host (resource), the
model (tool), or the user (prompt). Ask that question for each capability. That
is the entire design.

Measure the per-step rate of change for anything you preload. Above roughly
$1\%$, make it a tool, and stop reasoning about the other variables.

Measure your selection reliability, as {{ch:ag-tool-calling}} describes. Below
the rate-of-change threshold, selection reliability and demand skew together set
the preload fraction.

Echo identity in every fetch response — title, URI, version — so that a wrong
pick can be spotted. It is the cheapest way to cut unnoticed wrong fetches, and
almost nothing does it.

Re-validate preloaded resources at least once in the middle of a turn.

Give resources stable URIs that carry an identity. A URI that holds a query is
really a tool.

Offer important capabilities through more than one primitive, so each host can
pick its own operating point.

Add prompts for repeated workflows. A path the user starts has no decision cost.

And treat tool descriptions and resource contents as untrusted text reaching the
model, as {{cite:mcp2026spec}}'s own guidance says.

## 11. Common Mistakes

**Exposing everything as tools.** This moves every decision to the model,
including the ones that would have been free.

**Reading the split as data versus actions.** The split is about who starts
the action.

**Preloading more because demand is concentrated.** This is backwards.
Concentration means a smaller set is enough.

**Preloading content that changes quickly.** Above the threshold, nothing else
matters.

**Returning content without its identity.** This makes a wrong pick silent.

**Resource URIs shaped like queries.** You cannot cache them, compare versions
of them, or re-check them.

**Ignoring prompts.** They are the one primitive with no decision cost at all.

**Tuning a resource set once and leaving it.** Turns get longer, and the tuning
quietly goes out of date.

## 12. Failure Modes

*Silent stale context.* The typical resource failure. The content is
believable, was correct recently, is now wrong, and raises no error.

*Unnoticed wrong fetch.* The typical tool failure, and the bigger half of
decision cost.

*Dilution from generous preloading.* {{ch:ag-memory}}'s effect. It is hard to
see because all the content is, technically, relevant.

*Tool poisoning.* {{cite:huang2026mcpthreat}}'s most common client-side
weakness. It rides on the metadata channel that every server has.

*Operating-point mismatch.* A server that offers only one primitive forces every
host to the same point on the curve, whether it suits them or not.

## 13. Alternatives

**Retrieval instead of either.** Build a search index over the inventory and
include the top-$k$ items by relevance. This is {{cite:qin2023toolllm}}'s setting.
It is not really a third option. It is a resource strategy where the host's
predictor is learned rather than hand-set.

**Lazy resources.** Include a *manifest* — a short list of what is available —
and let the model ask for any item to be expanded. This is a hybrid. Its first
step is a cheap decision over a list of clearly different items.

**Caching with invalidation.** Preload, but subscribe to change notices. This
turns the freshness problem into a delivery problem. It is the right answer when
the underlying system supports it.

**Prompt-only servers.** For a workflow that never varies, offering nothing but
prompts removes decision cost completely. The price is
{{eq:graph-surrenders-the-tail}}'s: you give up the rare cases the fixed path
does not cover.

## 14. Evaluation

Measure the per-step rate of change for each resource. It is one number per
item, and it decides the primitive.

Measure your unnoticed-wrong-fetch rate. Inject deliberate wrong picks and count
how many the model carries on with. This term dominates decision cost, and
nobody measures it.

Measure demand skew from real turns: what fraction of context requests land on
the top tenth of items.

Report success at several preload fractions, not just one. The curve is flat
near the best point and steep away from it, so one number hides a lot.

And measure again whenever turn length changes, because $v^*$ moves with it.

## 15. Advanced Concepts

**Host-side demand prediction as a learned part.** The coverage function in
{{eq:prediction-reduces-preloading}} could be learned from the history of past
turns. The preload set would then adapt by itself rather than being set by hand.
{{maturity:EMERGING}}.

**Resource protocols that know about change rates.** A server could publish a
change rate next to each resource. Hosts could then apply the threshold
automatically. Nothing does this yet, and it would be a small extension.

**Subscription semantics.** If servers pushed change notices, the freshness
problem would disappear. The cost is losing the *stateless* property — the
server not having to remember anything between requests — that
{{ch:mcp-architecture}} was written to defend.

**Measuring the instruction channel.** {{cite:huang2026mcpthreat}}'s finding
raises a question nobody has answered with numbers: how much of a typical turn's
context is text written by parties the user never chose?
{{maturity:RESEARCH FRONTIER}}.

## 16. Connection to Previous Chapters

{{ch:ag-tool-calling}}'s selection reliability turns out to be one of the two
numbers that set the primitive split. Its error-message finding also explains
why *failed* fetches are cheap and wrong ones are not.

{{ch:ag-memory}}'s dilution is the price of the resource side. This chapter is
where that cost finally gets weighed against something, instead of just being
noted.

{{ch:as-long-running}}'s re-validation comes back at a scale a thousand times
smaller, with the same verdict. That is about as strong a robustness check as
this book offers.

{{ch:as-specialized}}'s weak-verifier result explains the shape of decision
cost. The harmful failure is the one you cannot detect.

Coming next: {{ch:mcp-schemas}} looks at what tool descriptions cost in context,
and how discovery works over a large inventory. {{ch:mcp-security}} takes up the
instruction channel that {{sec:7-internal-mechanics}} names here.

## 17. Exercises

1. Derive $v^*$ from {{eq:resources-go-stale}}. Check it against the crossover
   in the second listing.

2. Add identity echo to the first listing, so that some wrong fetches become
   noticed. How much is it worth per point of $\nu$?

3. Build the lazy-resource hybrid: a manifest plus expansion. Where does it sit
   on the curve?

4. Model subscription-based invalidation. Find the rate of change at which its
   extra complexity pays off.

5. Make demand skew change over time. Test whether a fixed preload set gets
   worse.

6. Combine both listings into one model. Check whether the freshness threshold
   really does dominate, or whether very weak selection can overcome it.

## 18. Interview Questions

1. What separates a tool from a resource?

2. When is a wrong tool call worse than a failed one?

3. Your demand is highly concentrated. Should you preload more or less?

4. Your model picks the right tool $60\%$ of the time. What follows?

5. Your agent gives confidently wrong answers. No errors are logged, and all
   context is preloaded. What do you check?

6. Why would a server offer the same capability in three different ways?

## 19. Research Questions

1. Can host-side demand prediction be learned well enough to make preload sets
   adapt by themselves?

2. Should servers publish a change rate for each resource, and would hosts use
   it?

3. What are the right subscription rules for resources, given a stateless
   transport?

4. How much of a typical agent turn's context is written by third parties?

5. Does the freshness threshold hold across domains, or is $\bar{a}$ too
   specific to each task?

## 20. Chapter Summary

MCP's three primitives differ by **who decides to use them** — the model for
tools, the host for resources, the user for prompts
({{eq:primitive-is-a-controller-choice}}). They do not differ by what they carry.
Exposing everything as a tool moves every decision to the model, including the
free ones.

A tool call is a decision, and decisions cost. Fetching everything lost $21.9$
points. Most of that came from picks that returned the wrong thing *believably*
and were not noticed, not from calls that failed. A resource removes the decision
and pays in dilution instead — $16.9$ points at full preloading. So the two costs
cross, and the best point is in the middle
({{eq:decision-cost-versus-dilution}}).

Two results locate that point. **Better prediction means less preloading**: the
best share moved from $100\%$ to $25\%$ as demand concentrated
({{eq:prediction-reduces-preloading}}), because concentration makes a small set
enough. And **a resource is what you build when the model cannot reliably choose
the tool**: the best share moved from $0\%$ to $100\%$ as selection fell from
$98\%$ to $55\%$ ({{eq:resource-when-selection-is-weak}}).

Freshness overrides both. A resource is read when the host builds the turn and
used many steps later, so it goes stale ({{eq:resources-go-stale}}). Preloading
everything fell from $100\%$ to $22.5\%$ as the rate of change rose to $6\%$ per
step, while fetching everything did not move. **The crossover is about $1\%$ per
step**, and above it nothing else matters.

At $3\%$ change per step, more than half of tasks worked from a stale item, and
**a stale resource produces no error.** Re-reading once in the middle of the turn
recovered $+28.7$ points. That is the same fix {{ch:as-long-running}} found
cheapest across a week-long workflow, here across nine steps.

And a warning that will matter more over time: turn length enters the freshness
factor exponentially, and turns are getting longer. **Content that was safe to
preload becomes unsafe without changing at all.**

## 21. Further Reading

{{cite:mcp2026spec}} for the definitions of the primitives, and for its own
statement that tool annotations should be treated as untrusted.

{{cite:huang2026mcpthreat}} for tool poisoning as the leading client-side
weakness. It is the security side of the instruction-channel point in
{{sec:7-internal-mechanics}}. And {{cite:greshake2023indirect}} for the same
attack route through resource content.

{{cite:qin2023toolllm}} and {{cite:li2023apibank}} for the inventory sizes at
which host-side selection turns into retrieval. {{ch:mcp-schemas}} takes this up
next.

{{ch:ag-tool-calling}} for selection reliability and {{ch:ag-memory}} for
dilution — the two numbers this chapter's optimum is built from.
