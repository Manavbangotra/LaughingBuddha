---
id: mcp-why
number: 170
part: XIX
tier: full
status: draft
requires: [distinctness-not-count, error-message-as-selector,
           specialization-is-affordance-building]
provides: [maintenance-dominates-integration, protocol-makes-entry-constant,
           connectivity-is-the-real-quantity, support-window-beats-upgrade-pressure,
           negotiation-unlocks-the-window, breaking-means-breaking]
citations: [mcp2026spec, qin2023toolllm, patil2023gorilla, li2023apibank,
            schick2023toolformer, hou2025mcp]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- State the $N \times M$ argument correctly. It is not really an argument about the
  cost of building things. You will be able to name the term that actually drives it.
- Work out a *break-even* ecosystem size from your own numbers. The break-even is
  the point where a protocol starts costing less than hand-built connections.
- Explain why people adopt protocols before they have paid for themselves.
- Define an ecosystem's *connectivity* — the share of programs that can really talk
  to each other — and name the three policies that decide it.
- Say why supporting several versions and negotiating a version are one mechanism,
  not two separate ones.

## 2. Why This Matters

{{part:17}} treated tools as things an agent has. {{part:18}} treated them as things
a whole system is built around. Neither part asked where the tools come from. Yet
the answer decides what an agent can do more than any design in those two parts.

Here is the standard argument for a *tool protocol* — a shared set of rules that
lets any AI host talk to any tool provider. Say you have $N$ hosts (the AI apps,
such as a chat assistant or a coding assistant) and $M$ tool providers (the
services they connect to, such as an issue tracker or a calendar). Connecting each
pair by hand needs $N \times M$ *bespoke* integrations. "Bespoke" means
custom-built for one pair. A protocol cuts that to $N + M$, because each side
implements the protocol once. That argument gets the shape right. But, as people
usually state it, it gets the economics wrong. {{sec:9-practical-example}} finds a
small ecosystem where the protocol *loses* on build cost: $72$ engineer-days
against $144$. (An engineer-day is one person working for one day.)

So why does the protocol win anyway? Because of the term the standard argument
leaves out. You do not build an integration once and walk away. You repair it
every time either side changes, and there are $N \times M$ of them to repair. Look
over three years, with ten hosts and sixty providers. Maintenance is $72\%$ of the
bespoke cost, but only $15\%$ of the protocol's cost
({{eq:maintenance-dominates-integration}}). In plain words: most of the money in
hand-built connections goes on fixing them, not building them.

That new view matters because it explains the timing. Take one ecosystem. At year
zero it favours bespoke by $39$ days. By year four it favours the protocol by $659$
days. **Almost the whole case is made by the second year.** That is also why the
case is so hard to make in advance: the savings have not happened yet.

There is an even stronger claim, and it has nothing to do with totals. Picture a
new provider joining an ecosystem of a hundred hosts. Building by hand, it pays
$4{,}350$ days. With a protocol it pays $31$ days — the same $31$ it would pay to
join an ecosystem of just one host. **A protocol turns the newcomer's cost from
$O(N)$ into $O(1)$** ({{eq:protocol-makes-entry-constant}}). The notation means
the cost goes from "growing in step with the number of hosts" to "fixed". And the
newcomer — economists call it the *marginal joiner* — is the one actually making
the decision.

The second half of the chapter asks what a protocol must get right to deliver any
of this. The answer is its *versioning policy*: the rules for how new versions are
numbered, supported and agreed on. Here the lever an individual implementer holds
beats the lever the whole ecosystem holds. And a support window turns out to be
worth almost nothing unless negotiation lets the other side reach it.

## 3. Prerequisites

You need two results from {{ch:ag-tool-calling}}: {{eq:distinctness-not-count}}
and {{eq:error-message-as-selector}}. This part is about where tools come from.
That chapter is about what makes them usable once they arrive.

You also need {{eq:specialization-is-affordance-building}} from
{{ch:as-specialized}}. An *affordance* is something the environment offers an
agent that it can act on, like a verifier, an undo button, or a neatly structured
observation. A protocol is a way of handing out affordances: it is how something
built by one team reaches another team.

From {{ch:mcp-architecture}} onward, the book assumes you know a little about
JSON-RPC (a simple format for one program to ask another to run a function) and
HTTP (the request-and-response system the web runs on). This chapter needs
neither.

## 4. Intuitive Explanation

Before there was a protocol, connecting a model to a tool meant writing an
*adapter*: a small piece of code that translates between two systems. Say your
assistant needed to read the issue tracker. Someone wrote code that knew both your
assistant's format for calling tools and the tracker's *API* (the set of commands
the tracker accepts from other programs).

That works. It works for the second integration too. The trouble starts when you
notice a pattern. The person building a different assistant wrote their own
adapter to the same tracker. The tracker's own team wrote a third adapter for a
third assistant. None of the three can be shared, because each one is shaped to
one host's habits.

Now the tracker ships a *breaking* change to its API — a change that stops old code
from working. Three adapters break. Nobody who maintains them works for the
tracker, so they break silently. Each one gets repaired separately, by a different
person reading the same changelog.

That is the $N \times M$ problem. The usual way to draw it is a grid of lines
between hosts and providers. That picture makes it look like a construction
problem. {{sec:9-practical-example}} says it is not. Building $N \times M$
adapters is expensive, but it ends. *Maintaining* them is a cost that keeps coming
back, and it grows with the same product. After two years it dwarfs the cost of
building. Think of buying a car: the price tag matters, but over ten years the
fuel and repairs can cost far more.

A protocol changes who a changelog affects. The tracker publishes one *server* (a
program that offers the tracker's tools in the protocol's format). Each host
implements one *client* (the part of the host that talks to servers). When the
tracker's API changes, one server needs repair, and the people who made the
change do it. When a host changes its insides, nobody outside notices.

Building this way does cost more per endpoint. A server that follows the protocol
properly is more work than an adapter made for one purpose.
{{sec:9-practical-example}} finds a three-by-six ecosystem where the protocol
starts behind. It catches up in about six months.

But the argument that actually changes people's minds is different, and simpler.
Imagine you run the tracker and you are deciding whether to support AI assistants.
In the bespoke world, you must write one integration per host. That cost grows as
the ecosystem you want to join becomes more attractive. **The better the ecosystem,
the more it costs to enter.** With a protocol, you implement it once. Your cost is
the same whether there is one host or a thousand.

That is why protocols spread before anyone adds up the ecosystem's total cost.
Nobody is in a position to add it up. Each single decision is made against an
$O(N)$ alternative — a cost that grows with the number of hosts. And each single
decision comes out the same way.

Then comes the harder half. A protocol only delivers $N + M$ if every client that
follows it can actually talk to every server that follows it. That fails whenever
the two sides use revisions that do not fit together. Ecosystems usually handle
this by pushing implementers to stay up to date. That is slow, it creates
friction, and it never finishes. {{sec:9-practical-example}} finds that this
pressure is the weaker lever. Picture an ecosystem that lags behind, but where each
program accepts four revisions. It connects better than an up-to-date ecosystem
where each program accepts only one.

## 5. Formal Explanation

Now the same ideas as formulas. Let there be $n$ hosts and $m$ providers. Let $b$
be the cost to build one integration, and $f$ the cost of one repair. Let
$\lambda_h$ and $\lambda_p$ be how many breaking changes per year each host and
each provider makes. Over $T$ years, the bespoke approach costs:

$$C_{\text{bespoke}} = nmb + T\,nm(\lambda_h + \lambda_p)\,f$$ (eq:maintenance-dominates-integration)

The first term is the build cost: one build per pair. The second is the repair
cost: every year, every pair breaks at the combined rate of its two sides, and each
break costs one repair. Both terms are $O(nm)$, meaning they grow with the number
of pairs. But the second term keeps growing with $T$, without limit. Its share of
the total is:

$$\frac{T(\lambda_h+\lambda_p)f}{b + T(\lambda_h+\lambda_p)f} \;\longrightarrow\; 1$$

The arrow means this share heads towards 1 as time goes on. So for any ecosystem
you watch long enough, **the integration cost is a maintenance cost.** The protocol
approach replaces the product with a sum:

$$C_{\text{proto}} = n(c_c + s) + m(c_s + s) + T\lambda_{\text{spec}}(n+m)f_p$$

Here $c_c, c_s$ are the costs of implementing a client and a server. $s$ is what
each team pays once to learn the specification. $\lambda_{\text{spec}}$ is how often
the specification itself makes a breaking revision. Set the two costs equal and
you get a break-even point that depends on $T$. That is the whole point: **at $T=0$
the protocol can lose, and the break-even $m$ falls sharply as $T$ grows.** In
plain words: the longer the integrations will live, the fewer providers you need
before the protocol pays off.

Now the newcomer. A provider joining an ecosystem of $n$ hosts pays:

$$C_{\text{join}}^{\text{bespoke}} = n\big(b + T(\lambda_h+\lambda_p)f\big) = O(n), \qquad C_{\text{join}}^{\text{proto}} = c_s + s + T\lambda_{\text{spec}}f_p = O(1)$$ (eq:protocol-makes-entry-constant)

On the left, the bespoke newcomer builds and repairs one integration per host, so
its cost grows with the number of hosts. On the right, the protocol newcomer pays
for one server, one round of learning, and its share of spec repairs — a fixed
amount. **The protocol's effect on each single decision is much stronger than its
effect on the total**, and the single decision is the one that actually gets made.

Now connectivity. Let revisions of the protocol arrive at a rate of $\rho$ per
year. Let each implementation accept a *window* of $w$ revisions in a row. Let the
*adoption lag* — how far behind the newest revision each implementation sits — be
spread out with mean $\ell$. Write $t_h, t_s$ for the newest revision each side
accepts. A pair can work together if, and only if, their accepted ranges overlap:

$$\text{connected} \iff \max(t_h - w + 1,\; t_s - w + 1) \le \min(t_h,\; t_s)$$

That simplifies to $|t_h - t_s| \le w - 1$. In plain words: the two sides connect
if their newest revisions are fewer than a window's width apart. Since $t_h - t_s$
has a spread of $O(\rho
\ell)$ — it grows with how fast revisions come and how far behind people sit — you
get:

$$\Pr[\text{connected}] \approx \Pr\big[|\Delta| \le w-1\big], \qquad \Delta \sim \text{spread } \rho\ell$$ (eq:connectivity-is-the-real-quantity)

Three levers appear here, and they are not equal. $w$ enters as a *hard threshold*:
the gap must fall under it. $\rho$ and $\ell$ enter only through the *scale* of the
gap — how big the gap tends to be. If you widen $w$ past the spread, connectivity
goes to one, whatever $\rho\ell$ is. If you shrink $\ell$, that never happens,
because the spread is never exactly zero:

$$\lim_{w \to \infty}\Pr[\text{connected}] = 1 \quad\text{for any }\rho,\ell; \qquad \lim_{\ell \to 0}\Pr[\text{connected}] < 1 \quad\text{for } w = 1$$ (eq:support-window-beats-upgrade-pressure)

Think of a doorway. Making the door wider than everyone who walks through it gets
everyone in. Asking people to lose weight helps, but some will always be too wide
for a narrow door.

Finally, negotiation. Without it, a client offers only its newest revision $t_h$.
The server accepts if, and only if, $t_h$ falls inside the server's window. That
is a *one-sided* condition. It makes no use at all of the client's own window:

$$\Pr[\text{connected}]_{\text{no-neg}} = \Pr[t_s - w + 1 \le t_h \le t_s]$$

That probability is at most half of the two-sided one, and it does not get better
when the client's $w$ grows. So:

$$\frac{\partial}{\partial w}\Big(\Pr_{\text{neg}} - \Pr_{\text{no-neg}}\Big) > 0$$ (eq:negotiation-unlocks-the-window)

The formula says the advantage of negotiating gets bigger as the window gets
bigger. **Negotiation is worth more as the window grows, because negotiation is
what makes the window reachable.** The two are one mechanism.

One more policy hides inside $\rho$. If version numbers go up on every release,
$\rho$ is the release rate. If they go up only on breaking change, $\rho$ is the
breaking-change rate, which is much smaller:

$$\rho_{\text{breaking}} \ll \rho_{\text{release}}$$ (eq:breaking-means-breaking)

This costs nothing but discipline. {{cite:mcp2026spec}} makes exactly this choice.
Its version strings are dates, and the date moves forward only when backwards
compatibility breaks — that is, when old code would stop working.

## 6. Mathematical Foundation

Three lessons come out of the formulas.

**The break-even depends on time, not on size.** Teams argue about whether their
ecosystem is "big enough for a protocol". That is the wrong question, because the
break-even $m$ collapses as $T$ grows. {{sec:9-practical-example}} finds it going
from *never* at year zero to three providers at year three, for a single host. The
right question is how long the integrations will live.

**The window is a threshold, and lag is a scale.** The difference between the two
in {{eq:support-window-beats-upgrade-pressure}} is the whole reason the cross-table
in section 9 comes out the way it does. A threshold parameter can push a
probability all the way up to its limit (it can *saturate* it). A scale parameter
can only shrink something towards a floor. That difference applies well beyond
protocols.

**Negotiation turns a one-sided test into a two-sided one.** Without negotiation,
the compatibility test only checks one side, so the client's flexibility goes
unused. That is why {{sec:9-practical-example}} finds an eight-revision window
without negotiation losing to a three-revision window with it. A capability you
cannot announce is not a capability.

## 7. Internal Mechanics

### 7.1 What a protocol standardises, and what it cannot

```mermaid {#fig:protocol-layers caption="What a tool protocol fixes and what it leaves to the parties. The layers it standardises are exactly the ones that were being rewritten per pair."}
flowchart TD
    A["transport and framing<br/>(standardised)"] --> B["message shape: JSON-RPC<br/>(standardised)"]
    B --> C["discovery: what tools exist<br/>(standardised)"]
    C --> D["schemas: argument types<br/>(standardised shape, free content)"]
    D --> E["semantics: what the tool MEANS<br/>(NOT standardised)"]
    E --> F["quality: does it work well<br/>(NOT standardised)"]
```

The diagram shows six layers, from the bottom of the stack to the top of the
meaning. The top four layers are what every bespoke adapter had to write again.
That is why standardising them removes the *quadratic* term — the cost that grows
with N times M. The bottom two layers are not covered by any protocol. That is
where the findings of {{ch:ag-tool-calling}} still apply in full. A protocol will
happily carry a tool whose name is confusing, whose arguments are too loosely
defined, and whose error messages say nothing.

**A protocol removes the integration cost and leaves the design cost.** It is
worth saying this plainly, because people mix the two up when they argue for
adoption.

### 7.2 Why the tool inventory got large enough to need this

{{cite:qin2023toolllm}} gathered over sixteen thousand real APIs across forty-nine
categories. {{cite:li2023apibank}} covered 2,138 APIs across a thousand domains.
Those numbers are why a protocol became necessary, not just neat. With a handful
of tools, bespoke integration is obviously fine. The world those datasets describe
is not that world.

{{cite:patil2023gorilla}} supplies the other half of the argument. It paired the
model's answers with a *document retriever* — a search step that pulls in the
current documentation. That did two things. It reduced API *hallucination* (the
model inventing commands that do not exist). And it let the system keep up with
documentation changes without retraining. In other words, knowledge of an API has
a freshness date, and knowledge baked into a model goes stale like old bread.
**A discovery mechanism is not a convenience. It is the alternative to being wrong
about signatures** (the exact names and argument types of each command).

### 7.3 The three versioning policies, concretely

The three levers measured in {{sec:9-practical-example}} match three decisions a
protocol makes. {{cite:mcp2026spec}} makes all three in the direction the
measurements favour:

**Bump the version only on breaking change.** MCP versions are dates, and the date
moves only when backwards compatibility breaks
({{eq:breaking-means-breaking}}). This moves an ecosystem several columns to the
left in the first connectivity table, at zero cost.

**Let implementations support several revisions at once.** The specification says
clients and servers MAY support several protocol versions at the same time. That
is the window lever, which the measurements show is the strongest.

**Make the window reachable.** If a request uses a version the server does not
support, the server returns an `UnsupportedProtocolVersionError`. That error
*lists the versions the server does support*. So the client can retry with a
version both sides share, instead of just failing. That is
{{eq:negotiation-unlocks-the-window}}. Pairing it with the previous choice is what
makes either one worth having.

### 7.4 Per-request negotiation and why it changes the picture

The 2026-07-28 revision of MCP states the protocol version *on every request*, in a
field called `_meta`. It no longer states it once per connection, during an opening
exchange called the handshake ({{cite:mcp2026spec}}). On Streamable HTTP — MCP's
transport over the web — the same value is copied into an `MCP-Protocol-Version`
header. That lets *intermediaries* (programs in the middle, such as load
balancers) route the request without reading the body. The body stays the source
of truth.

This is a bigger change than it sounds. With a handshake per connection, a version
mismatch fails the whole session. And a client that supports several revisions has
to pick one to offer before it knows anything about the server. With a version on
each request, the negotiation in {{eq:negotiation-unlocks-the-window}} happens
exactly where the information is available. A client can also talk to a mixed
group of servers without keeping track of session state for each one.

It also means a server accepts or rejects each request on its own. That is why the
same revision could make requests *stateless and self-contained*: each one carries
everything needed, and the server remembers nothing between them.
{{ch:mcp-architecture}} covers that change in full.

### 7.5 The registry problem the protocol does not solve

A protocol says how to talk to a server you already have. It does not say how you
found it. It does not say whether its author is who they claim to be. And it does
not say whether its tool descriptions are honest.

{{cite:hou2025mcp}} makes this concrete. It splits a server's life into four
phases — creation, deployment, operation and maintenance — covering sixteen
activities. It finds threats spread across all of them. Several of the named ones,
including *installer spoofing* (a fake installer pretending to be the real one),
happen **before any protocol message is sent**. That is exactly why defences
built into the protocol cannot stop them.

So the $N + M$ sum assumes a relationship of trust that it does not supply.
{{ch:mcp-security}} and {{ch:mcp-production}} are about that gap. It is the main
way in which "we adopted a protocol" is an incomplete answer.

### 7.6 Why this is the Language Server Protocol argument

{{cite:mcp2026spec}} says openly that MCP takes inspiration from the Language
Server Protocol (LSP). LSP is the protocol that lets code editors get features such
as auto-complete for any programming language. The comparison is close enough to
use as a prediction.

LSP faced the same product: $N$ editors, $M$ languages, and a quadratic number of
plugins, each maintained by whoever cared enough. It was solved the same way, on
the same economics. Its visible results are worth expecting here too. Support for
rare languages in editors became normal, because the extra cost of adding one fell
to $O(1)$ — a fixed amount. The quality of language tools stopped depending on how
popular an editor was. And a *long tail* appeared: many small, niche integrations
that had never been worth building before.

The prediction for tool ecosystems is the same. **The visible effect of a protocol
is not that existing integrations get cheaper. It is that integrations nobody would
have built start to exist.** That is a tail-coverage argument — an argument about
covering the many rare cases. {{ch:ag-what-is-an-agent}} already showed that the
tail is where the value is.

### 7.7 When not to adopt a protocol

The measurements support a real exception, not just a polite nod to one.

Suppose $T$ really is short: a prototype, a one-off migration, or an integration
you expect to delete. Then the maintenance term never builds up, and
{{eq:maintenance-dominates-integration}} has no force. The year-zero table in
{{sec:9-practical-example}} is that case. It favours bespoke when $n \times m$ is
small.

Suppose you control both sides, and neither side changes on its own. Then you get
to schedule the $\lambda$ terms yourself, which removes most of the repeating cost.

And suppose you need something the protocol cannot express. Then following the
protocol is extra work on top of the bespoke work, not a replacement for it.

Here is what does *not* justify skipping it: "we only have three integrations".
In this model, three integrations that live three years are already past
break-even. The count is the wrong thing to look at.

## 8. Implementation

There are two listings. The first prices the $N \times M$ argument over time and
finds the break-even. The second measures what a protocol must get right to
deliver it.

```python {tier=A name=maintenance-dominates-integration}
"""The N x M argument, priced properly.

The case for a tool protocol is always drawn the same way: N hosts and M tool
providers need N x M bespoke integrations, and a protocol turns that into N + M.

That picture is right about the shape and wrong about the economics, because it
compares BUILD costs and the build cost is not what dominates. An integration is
not built once; it is maintained against changes on both sides for as long as it
exists (eq:maintenance-dominates-integration).

This listing prices both regimes over time and finds the break-even.
"""
import numpy as np

# Costs in engineer-days. These are the model's assumptions, stated plainly so
# the conclusions can be checked against your own numbers.
BESPOKE_BUILD = 12.0     # one host <-> one provider, from scratch
BESPOKE_FIX = 3.0        # repairing one integration after a change on either side
PROTO_SERVER = 18.0      # implementing a compliant server: more than one adapter
PROTO_CLIENT = 25.0      # implementing a compliant client: more still
PROTO_FIX = 2.0          # repairing one endpoint after a spec revision
SPEC_LEARN = 8.0         # per team, one-time cost of learning the protocol

HOST_CHANGES = 1.4       # breaking changes per host per year
PROV_CHANGES = 2.1       # breaking changes per provider per year
SPEC_REVS = 0.8          # backwards-incompatible spec revisions per year


def bespoke(n, m, years):
    """Every host-provider pair is its own integration, and every change on
    either side breaks the pairs that touch it."""
    build = n * m * BESPOKE_BUILD
    # A host change breaks that host's m integrations; a provider change breaks
    # that provider's n integrations.
    breaks = years * (n * HOST_CHANGES * m + m * PROV_CHANGES * n)
    return build + breaks * BESPOKE_FIX


def protocol(n, m, years):
    """Each side implements the protocol once. A change on one side is absorbed
    by the protocol rather than propagated; only spec revisions touch everyone."""
    build = n * PROTO_CLIENT + m * PROTO_SERVER + (n + m) * SPEC_LEARN
    revs = years * SPEC_REVS * (n + m)
    return build + revs * PROTO_FIX


print("Integration cost in engineer-days. Bespoke: every host-provider pair is")
print("its own adapter. Protocol: each side implements the protocol once.")
print()
print(f"{'hosts x providers':>19}{'bespoke':>11}{'protocol':>11}"
      f"{'ratio':>9}{'winner':>10}")
print("-" * 60)
Y = 3.0
grid = {}
for n, m in ((2, 3), (3, 8), (5, 20), (10, 60), (20, 200)):
    b = bespoke(n, m, Y)
    p = protocol(n, m, Y)
    grid[(n, m)] = (b, p)
    print(f"{f'{n} x {m}':>19}{b:>11,.0f}{p:>11,.0f}{b / p:>9.1f}"
          f"{('protocol' if p < b else 'bespoke'):>10}")

print()
print()
print("The same ecosystems at year zero -- build cost only, before anything has")
print("had to be maintained.")
print()
print(f"{'hosts x providers':>19}{'bespoke':>11}{'protocol':>11}"
      f"{'ratio':>9}{'winner':>10}")
print("-" * 60)
zero = {}
for n, m in ((2, 3), (3, 8), (5, 20), (10, 60), (20, 200)):
    b = bespoke(n, m, 0.0)
    p = protocol(n, m, 0.0)
    zero[(n, m)] = (b, p)
    print(f"{f'{n} x {m}':>19}{b:>11,.0f}{p:>11,.0f}{b / p:>9.1f}"
          f"{('protocol' if p < b else 'bespoke'):>10}")

print()
print()
print("How the verdict moves with time, for a small ecosystem where the build")
print("cost initially favours bespoke.")
print()
N0, M0 = 3, 6
print(f"{'years':>7}{'bespoke':>11}{'protocol':>11}{'advantage':>12}")
print("-" * 41)
tm = {}
for y in (0.0, 0.5, 1.0, 2.0, 4.0):
    b = bespoke(N0, M0, y)
    p = protocol(N0, M0, y)
    tm[y] = (b, p)
    print(f"{y:>7.1f}{b:>11,.0f}{p:>11,.0f}{b - p:>+12,.0f}")

print()
print()
print("Break-even ecosystem size, as the number of providers at a fixed host")
print("count. The smallest m at which the protocol is cheaper.")
print()
print(f"{'hosts':>7}{'break-even m, year 0':>22}{'year 1':>10}{'year 3':>10}")
print("-" * 49)
be = {}
for n in (1, 2, 3, 5, 10):
    row = []
    for y in (0.0, 1.0, 3.0):
        m = 1
        while m < 10000 and protocol(n, m, y) >= bespoke(n, m, y):
            m += 1
        row.append(m if m < 10000 else None)
    be[n] = row
    cells = "".join(f"{(str(v) if v else 'never'):>{w}}"
                    for v, w in zip(row, (22, 10, 10)))
    print(f"{n:>7}{cells}")

print()
print()
print("What each regime is actually paying for, at 10 x 60 over three years.")
print()
n, m, y = 10, 60, 3.0
b_build = n * m * BESPOKE_BUILD
b_maint = bespoke(n, m, y) - b_build
p_build = n * PROTO_CLIENT + m * PROTO_SERVER + (n + m) * SPEC_LEARN
p_maint = protocol(n, m, y) - p_build
print(f"{'':>12}{'build':>12}{'maintenance':>14}{'maint share':>14}")
print("-" * 52)
print(f"{'bespoke':>12}{b_build:>12,.0f}{b_maint:>14,.0f}"
      f"{b_maint / (b_build + b_maint):>14.0%}")
print(f"{'protocol':>12}{p_build:>12,.0f}{p_maint:>14,.0f}"
      f"{p_maint / (p_build + p_maint):>14.0%}")

print()
print()
print("And who pays. In the bespoke regime someone must own each pair; under a")
print("protocol each party implements once. Cost borne by a single NEW provider")
print("joining an ecosystem that already has n hosts:")
print()
print(f"{'hosts already present':>23}{'bespoke':>11}{'protocol':>11}")
print("-" * 45)
who = {}
for n in (1, 3, 10, 30, 100):
    b = n * BESPOKE_BUILD + Y * n * (HOST_CHANGES + PROV_CHANGES) * BESPOKE_FIX
    p = PROTO_SERVER + SPEC_LEARN + Y * SPEC_REVS * PROTO_FIX
    who[n] = (b, p)
    print(f"{n:>23}{b:>11,.0f}{p:>11,.0f}")

print(f"""
The first table is the argument as it is usually made, and it is correct: at
{20} x {200} the protocol costs {grid[(20, 200)][1] / grid[(20, 200)][0]:.0%} of
bespoke. The second table is the same ecosystems with the maintenance term
removed, and it disagrees at the small end.

At {2} x {3}, building bespoke adapters costs {zero[(2, 3)][0]:,.0f} days against
the protocol's {zero[(2, 3)][1]:,.0f}. At {3} x {8} it is still
{zero[(3, 8)][0]:,.0f} against {zero[(3, 8)][1]:,.0f}. **For a small ecosystem the
protocol loses on build cost**, and it loses for an unsurprising reason: a
compliant server is more work than a single-purpose adapter, and a compliant
client is more work still.

So the N x M argument is not really a build-cost argument, and stating it as one
invites a correct objection from anyone with three integrations to write.

The third table shows what it actually is. The same {N0} x {M0} ecosystem that
favours bespoke by {tm[0.0][1] - tm[0.0][0]:,.0f} days at year zero favours the
protocol by {tm[1.0][0] - tm[1.0][1]:,.0f} days after one year and
{tm[4.0][0] - tm[4.0][1]:,.0f} after four.

The decomposition table says why. Over three years at {10} x {60}, maintenance is
{b_maint / (b_build + b_maint):.0%} of the bespoke regime's cost and
{p_maint / (p_build + p_maint):.0%} of the protocol's.

**The N x M problem is a maintenance problem wearing a build problem's clothes**
(eq:maintenance-dominates-integration). A bespoke adapter has to be repaired
whenever either side changes, and there are N x M of them to repair; a protocol
endpoint is repaired only when the PROTOCOL changes, and there are N + M of them.
The quadratic term is in the maintenance, not the construction.

The break-even table makes this concrete and slightly startling. At year zero a
single host needs an ecosystem the model never reaches before the protocol pays
off. At three years, one host breaks even at {be[1][2]} providers and ten hosts
break even at {be[10][2]}.

**Almost the entire case for a protocol is made by the second year**, which is
also why the case is so hard to make in advance: the costs it avoids have not
happened yet, and the costs it imposes are due immediately.

The last table is the mechanism behind adoption, and it is not about totals at
all. A new provider joining an ecosystem with {100} hosts pays
{who[100][0]:,.0f} days to integrate bespoke and {who[100][1]:,.0f} days to
implement the protocol -- and that {who[100][1]:,.0f} is the SAME number it would
pay to join an ecosystem with one host.

**A protocol turns the marginal joiner's cost from O(N) into O(1)**
(eq:protocol-makes-entry-constant). That is a different claim from the total-cost
claim and a much stronger one, because the marginal joiner is the party deciding
whether to participate. An ecosystem can be below its total-cost break-even and
still adopt a protocol enthusiastically, because every individual decision to
join is made against the O(N) alternative.

Which is the honest summary of why these protocols spread the way they do. Not
because someone computed the ecosystem total -- nobody is in a position to -- but
because each participant faced a constant cost instead of a growing one.""")
```

The second listing asks what makes the protocol actually work.

```python {tier=A name=connectivity-is-the-real-quantity}
"""What a protocol has to get right to actually deliver N + M.

The previous listing assumed the protocol works: every compliant client talks to
every compliant server. That assumption is doing a great deal of work, and it is
false whenever the two sides are at incompatible revisions.

An ecosystem's real connectivity is the fraction of (host, server) pairs that can
actually interoperate (eq:connectivity-is-the-real-quantity). Three policy
choices decide it:

  revision rate   how often the spec makes a backwards-incompatible change
  support window  how many revisions each implementation accepts at once
  upgrade lag     how far behind the current revision implementations sit

MCP's own choices are informative: version strings increment ONLY on breaking
change, implementations MAY support several versions simultaneously, and an
unsupported version returns an error listing what IS supported so the caller can
retry (cite:mcp2026spec). This listing measures what each of those is worth.
"""
import numpy as np

rng = np.random.default_rng(4001)

M = 40000
N_HOSTS = 40
N_SERVERS = 400


def connectivity(rev_rate, window, lag_mean, years=3.0, m=M,
                 negotiate=True, hosts=N_HOSTS, servers=N_SERVERS):
    """Revisions arrive at rev_rate per year. Each implementation targets a
    revision it adopted `lag` years ago and accepts `window` consecutive
    revisions. A pair interoperates if their accepted sets intersect."""
    n_rev = max(1, int(round(rev_rate * years)))
    # Each side's newest supported revision, as an index into the revision list.
    h_lag = rng.exponential(lag_mean, hosts)
    s_lag = rng.exponential(lag_mean, servers)
    h_top = np.clip(n_rev - np.round(h_lag * rev_rate), 0, n_rev).astype(int)
    s_top = np.clip(n_rev - np.round(s_lag * rev_rate), 0, n_rev).astype(int)
    h_bot = np.maximum(h_top - (window - 1), 0)
    s_bot = np.maximum(s_top - (window - 1), 0)
    # Broadcast every host against every server.
    lo = np.maximum(h_bot[:, None], s_bot[None, :])
    hi = np.minimum(h_top[:, None], s_top[None, :])
    overlap = hi >= lo
    if not negotiate:
        # Without negotiation a pair must agree on one specific revision: the
        # client offers its newest and the server takes it or fails.
        overlap = (h_top[:, None] >= s_bot[None, :]) & \
                  (h_top[:, None] <= s_top[None, :])
    return float(overlap.mean())


print(f"{N_HOSTS} hosts and {N_SERVERS} servers over 3 years. A pair connects")
print("when their supported revision ranges intersect.")
print()
print(f"{'support window':>16}{'rev 0.5/yr':>13}{'rev 1/yr':>11}"
      f"{'rev 2/yr':>11}{'rev 4/yr':>11}")
print("-" * 62)
tab = {}
for w in (1, 2, 3, 5, 8):
    row = tuple(connectivity(r, w, 0.6) for r in (0.5, 1.0, 2.0, 4.0))
    tab[w] = row
    print(f"{w:>16}" + "".join(f"{v:>{c}.1%}" for v, c in
                               zip(row, (13, 11, 11, 11))))

print()
print()
print("Upgrade lag is the variable ecosystems try to fix, by pressuring")
print("implementers to keep current. Revision rate 2/yr, window 2:")
print()
print(f"{'mean upgrade lag':>18}{'connectivity':>14}")
print("-" * 32)
lg = {}
for L in (0.1, 0.3, 0.6, 1.2, 2.4):
    v = connectivity(2.0, 2, L)
    lg[L] = v
    print(f"{L:>18.1f}{v:>14.1%}")

print()
print()
print("Widening the window is the other lever, and costs the implementer rather")
print("than the ecosystem. Same revision rate, lag held at 1.2 years:")
print()
print(f"{'support window':>16}{'connectivity':>14}{'gain':>9}")
print("-" * 39)
wd = {}
prev = None
for w in (1, 2, 3, 4, 6, 8):
    v = connectivity(2.0, w, 1.2)
    wd[w] = v
    g = "--" if prev is None else f"{v - prev:+.1%}"
    print(f"{w:>16}{v:>14.1%}{g:>9}")
    prev = v

print()
print()
print("The two levers against each other, at a fixed connectivity target.")
print("Each cell is connectivity; the ecosystem chooses a row, the implementer")
print("chooses a column.")
print()
print(f"{'mean lag':>10}" + "".join(f"{'window ' + str(w):>13}"
                                    for w in (1, 2, 4, 8)))
print("-" * 62)
mx = {}
for L in (0.2, 0.6, 1.2, 2.4):
    row = tuple(connectivity(2.0, w, L) for w in (1, 2, 4, 8))
    mx[L] = row
    print(f"{L:>10.1f}" + "".join(f"{v:>13.1%}" for v in row))

print()
print()
print("And what negotiation is worth. Without it, a client offers one revision")
print("and the server accepts or fails; with it, the pair finds any revision")
print("they share.")
print()
print(f"{'support window':>16}{'no negotiation':>16}{'negotiation':>13}"
      f"{'gain':>9}")
print("-" * 54)
ng = {}
for w in (1, 2, 3, 5, 8):
    a = connectivity(2.0, w, 1.2, negotiate=False)
    b = connectivity(2.0, w, 1.2, negotiate=True)
    ng[w] = (a, b)
    print(f"{w:>16}{a:>16.1%}{b:>13.1%}{b - a:>+9.1%}")

print(f"""
The first table is the ecosystem's health as a function of two things it can
choose, and the choice that matters is the one implementers make rather than the
one the spec authors make.

At {2} revisions a year, a support window of {1} connects {tab[1][2]:.1%} of pairs
and a window of {8} connects {tab[8][2]:.1%}. Across the whole table, moving down
a column is worth far more than moving left along a row.

The second and third tables put the two levers side by side. Upgrade lag -- the
variable ecosystems actually try to manage, through deprecation notices and
pressure to stay current -- moves connectivity from {lg[0.1]:.1%} at a lag of
{0.1} years to {lg[2.4]:.1%} at {2.4}. Widening the window from {1} to {8} moves
it from {wd[1]:.1%} to {wd[8]:.1%} at a FIXED lag of {1.2} years.

The cross-table settles it. **A slow ecosystem with wide windows beats a diligent
one with narrow windows**: mean lag {2.4} with window {4} reaches {mx[2.4][2]:.1%},
against {mx[0.2][0]:.1%} for mean lag {0.2} with window {1}. And window {8}
reaches {mx[2.4][3]:.1%} at every lag in the table
(eq:support-window-beats-upgrade-pressure).

That is worth dwelling on because the effort usually goes the other way. Chasing
upgrade lag means persuading hundreds of independent implementers to do work on
your schedule, which is slow, adversarial, and never finishes. Widening a window
means one implementer accepting a few extra revisions, which is a local decision
with a local cost.

Note also that lag has a floor -- {lg[1.2]:.1%} at {1.2} years and {lg[2.4]:.1%} at
{2.4} -- because once everyone is far behind, they are far behind TOGETHER. A
uniformly stale ecosystem is more connected than a half-upgraded one, which is an
uncomfortable thing to know about deprecation campaigns.

The last table is the one that explains a design choice rather than just scoring
it. Negotiation -- the pair searching for any revision they share, rather than the
client offering one and the server accepting or failing -- is worth
{ng[1][1] - ng[1][0]:+.1%} at a window of {1} and {ng[8][1] - ng[8][0]:+.1%} at a
window of {8}.

**The value of negotiation grows with the window, because negotiation is what
makes a window reachable** (eq:negotiation-unlocks-the-window). A server that
supports eight revisions and cannot say so is a server that supports one:
{ng[8][0]:.1%} without negotiation, against {ng[3][1]:.1%} for a THREE-revision
window that can negotiate.

So multi-version support and version negotiation are not two independent good
ideas. They are one mechanism, and implementing either alone wastes most of it.
That is why cite:mcp2026spec pairs them: implementations MAY support several
revisions at once, and an unsupported version returns an error LISTING what is
supported, so the caller can retry into the overlap.

The third choice in that specification is the first table's columns -- version
strings increment only on backwards-incompatible change, so the revision rate in
this model counts breaking changes rather than releases. **Making the version
number mean "breaking" rather than "new" moves an ecosystem several columns to the
left**, and it costs nothing but discipline.""")
```

## 9. Practical Example

The first listing prices both approaches in engineer-days over three years:

```
  hosts x providers    bespoke   protocol    ratio    winner
------------------------------------------------------------
              2 x 3        261        168      1.6  protocol
             5 x 20      4,350        805      5.4  protocol
           20 x 200    174,000      6,916     25.2  protocol
```

Read each row as one ecosystem: hosts times providers. "Ratio" is the bespoke
cost divided by the protocol cost. At two hosts and three providers, bespoke costs
1.6 times as much. At twenty by two hundred, it costs 25.2 times as much.

Now take the same ecosystems and remove the maintenance term. The small end
disagrees:

```
              2 x 3         72        144      0.5   bespoke
              3 x 8        288        307      0.9   bespoke
             5 x 20      1,200        685      1.8  protocol
```

**For a small ecosystem the protocol loses on build cost.** A server that follows
the protocol is more work than an adapter made for one job. If you state the
$N \times M$ case as an argument about building, anyone with three integrations to
write can rightly object.

Here is what happens over time, for a three-by-six ecosystem:

```
  years    bespoke   protocol   advantage
-----------------------------------------
    0.0        216        255         -39
    1.0        405        269        +136
    4.0        972        313        +659
```

"Advantage" is how many days the protocol saves. It starts at minus 39 (the
protocol costs more), and by year four it is ahead by 659 days.

And here is where the money goes, at ten by sixty over three years:

```
                   build   maintenance   maint share
----------------------------------------------------
     bespoke       7,200        18,900           72%
    protocol       1,890           336           15%
```

**The $N \times M$ problem is a maintenance problem dressed up as a build
problem** ({{eq:maintenance-dominates-integration}}). The quadratic term is in the
repairs, not the construction. In plain words: hand-built connections spend
almost three-quarters of their money on repairs.

The break-even ecosystem size — the smallest number of providers at which the
protocol is cheaper:

```
  hosts  break-even m, year 0    year 1    year 3
-------------------------------------------------
      1                 never     never         3
      3                    10         3         2
     10                     4         2         1
```

For one host at year zero, the protocol never pays off. By year three it pays off
at three providers. Almost the whole case is made by the second year, which is why
it is hard to make in advance.

And the mechanism behind adoption, for a single new provider joining:

```
  hosts already present    bespoke   protocol
---------------------------------------------
                      1         44         31
                     10        435         31
                    100      4,350         31
```

**A protocol turns the newcomer's cost from $O(N)$ into $O(1)$**
({{eq:protocol-makes-entry-constant}}). The bespoke column grows tenfold each time
the number of hosts grows tenfold. The protocol column stays at 31. Under the
bespoke approach, the better the ecosystem, the more it costs to get in.

The second listing measures whether the protocol delivers. *Connectivity* is the
share of host-server pairs that can actually work together:

```
  support window   rev 0.5/yr   rev 1/yr   rev 2/yr   rev 4/yr
--------------------------------------------------------------
               1        65.9%      41.7%      28.2%      16.0%
               3       100.0%      98.7%      88.8%      63.8%
               8       100.0%     100.0%     100.0%      95.3%
```

Each row is a support window (how many revisions each program accepts). Each
column is how many breaking revisions the protocol makes per year. Moving down a
column helps far more than moving along a row.

Now the two levers against each other directly:

```
  mean lag     window 1     window 2     window 4     window 8
--------------------------------------------------------------
       0.2        52.8%        93.9%       100.0%       100.0%
       1.2        16.7%        45.0%        78.5%       100.0%
       2.4        21.8%        37.4%        73.2%       100.0%
```

Each row is a mean adoption lag in years — how far behind implementers sit. Each
column is a window size.

**A lagging ecosystem with wide windows beats an up-to-date one with narrow
windows.** Lag $2.4$ with window $4$ reaches $73.2\%$. Lag $0.2$ with window $1$
reaches only $52.8\%$ ({{eq:support-window-beats-upgrade-pressure}}). Window $8$
reaches $100\%$ at every lag, because a window is a threshold and lag is only a
scale.

Notice the floor, too: $43.1\%$ at lag $1.2$ and $37.7\%$ at $2.4$. Once everyone
is far behind, they are far behind *together*. An ecosystem that is evenly out of
date connects better than one that is half upgraded. That is awkward news for
*deprecation campaigns* — efforts to push everyone off old versions.

And what negotiation is worth:

```
  support window  no negotiation  negotiation     gain
------------------------------------------------------
               1           18.5%        21.8%    +3.2%
               3           40.1%        68.6%   +28.5%
               8           57.8%       100.0%   +42.2%
```

**Negotiation is worth more as the window grows, because negotiation is what makes
the window reachable** ({{eq:negotiation-unlocks-the-window}}). An eight-revision
window that cannot be announced loses to a three-revision window that can. The two
are one mechanism, and {{cite:mcp2026spec}} pairs them for this reason.

## 10. Production Considerations

Argue for a protocol on maintenance, not on build cost. Someone can knock down
the build-cost version of the argument. They cannot knock down the maintenance
version.

Estimate $T$ before you estimate $n \times m$. The break-even depends on how long
the integrations live, and teams often guess that too short, by years.

If you are a provider, work out your entry cost both ways. The comparison of
$O(N)$ against $O(1)$ usually settles the question by itself.

Bump your version only on breaking change. It is free, and it moves you several
columns along in the first connectivity table.

Support a window of revisions, not just one. Make sure you can *announce* the
window. A window nobody can see is nearly wasted.

Prefer widening your own window to campaigning for others to upgrade. Widening is
a decision you make locally. Campaigning is an endless negotiation with strangers.

And do not confuse adopting a protocol with solving trust. Most of the threats in
{{cite:hou2025mcp}} strike before the first message is sent.

## 11. Common Mistakes

**Arguing $N \times M$ as a saving on build cost.** At small scale it is not one,
and the people who object are right.

**Asking whether the ecosystem is big enough.** The break-even depends far more on
$T$ than on size.

**Bumping the version on every release instead of on breaking change.** It
inflates $\rho$ and gains you nothing.

**Supporting only one revision.** That leaves the threshold lever unpulled.

**Supporting many revisions without saying so.** Without negotiation, most of that
work cannot be reached.

**Running deprecation campaigns to fix connectivity.** That is the weaker lever, and
it creates conflict as well.

**Assuming that following the protocol means you can trust a server.** The protocol
says how to talk, not who to talk to.

## 12. Failure Modes

*Silent adapter rot.* A bespoke integration breaks because of a change upstream
that nobody told its maintainer about. This is the failure the protocol exists to
prevent.

*Version islands.* Groups within the ecosystem that work with each other but not
across groups. This is what the low cells of the connectivity table look like in
real life.

*Unadvertised capability.* A server that supports five revisions but behaves like a
server that supports one, because it cannot say so.

*Protocol as false assurance.* Treating "it follows the protocol" as "it is safe".
That is the subject of {{ch:mcp-security}}.

*Semantic mismatch under a correct wire format.* Both sides speak the protocol
correctly but disagree about what a tool *means*. That is the layer no protocol
covers.

## 13. Alternatives

**Bespoke adapters.** The right choice for short-lived integrations, and when you
control both sides.

**A shared client library instead of a protocol.** This removes duplicated work
without asking providers to change anything. The cost is that it only helps hosts
that adopt your library. It fixes the $N$ side only.

**Generating code from API specifications.** Tools that turn an OpenAPI
description (a standard format for describing web APIs) into model tools attack
the same quadratic. But the tools they produce fail the design criteria of
{{ch:ag-tool-calling}}, because an API's surface is not a good tool surface.

**A hosted integration platform.** Someone else runs the $N \times M$ grid for you.
This is a real answer. It swaps the maintenance cost for a dependency on that
company and a fee per call.

**Fine-tuning a model on API documentation.** {{cite:patil2023gorilla}} found that
this goes stale while retrieval does not. So it is the weakest option here.

## 14. Evaluation

Measure your own $b$, $f$, $\lambda_h$ and $\lambda_p$ from your issue tracker
before you trust this chapter's assumed values. The conclusions hold up when the
ratios between those numbers are similar. They do not depend on the exact numbers.

If you run an ecosystem, measure connectivity directly: what share of (client,
server) pairs can actually complete a call today. Almost nobody publishes this, and
it is the number that matters.

Track the whole spread of revisions people have adopted, not just the average. The
floor effect in {{sec:9-practical-example}} means that a split ecosystem — half
new, half old — behaves very differently from one that lags evenly, even at the
same average.

Count integration repairs per quarter. That is a direct measurement of the term
that decides the whole argument.

## 15. Advanced Concepts

**Connectivity as a published ecosystem metric.** Registries could calculate and
publish the share of pairs that can work together. That would turn arguments about
version policy into questions you can check with data. Nothing does this yet.
{{maturity:EMERGING}}.

**Automatic window widening.** Imagine a server that keeps handlers for older
revisions automatically, rather than through code someone has to maintain. That
would make $w$ cheap enough that
{{eq:support-window-beats-upgrade-pressure}} could be pushed to its limit.

**Semantic compatibility checking.** This is the layer no protocol standardises:
whether two implementations mean the same thing by a tool. It is a problem of
specification, not of wire format. {{maturity:RESEARCH FRONTIER}}.

**Measuring the tail effect.** The LSP prediction in {{sec:7-internal-mechanics}}
says the visible result is integrations nobody would have built. You could test
that against data on how registries grow. Nobody has yet.

## 16. Connection to Previous Chapters

The design criteria from {{ch:ag-tool-calling}} survive the protocol completely. A
protocol standardises the wire. It leaves the naming, the schemas and the error
messages exactly as important as that chapter found them.

The affordance argument from {{ch:as-specialized}} gains a way to spread. A
verifier or a structured observation built once can now reach every host. That is
the strongest practical case for the protocol, and this chapter does not put a
price on it.

The tail-mass idea from {{ch:ag-what-is-an-agent}} comes back in
{{sec:7-internal-mechanics}}: the protocol's visible effect is the long tail of
integrations that become worth building.

Ahead: {{ch:mcp-architecture}} takes up the per-request, stateless design that this
chapter's negotiation result points towards. {{ch:mcp-security}} takes up the
trust that the $N + M$ sum quietly assumes.

## 17. Exercises

1. Put your own $b$, $f$, $\lambda_h$, $\lambda_p$ into the first listing. Recompute
   your break-even $T$.

2. Add a term for the cost of a *broken* integration — the downtime, not just the
   repair. See how much it moves the break-even.

3. Derive the connectivity formula for a support window with gaps. For example, an
   implementation that supports revisions 3 and 7 but not 5. Does the threshold
   argument still hold?

4. Model an adoption pattern with two peaks (half the ecosystem new, half old).
   Compare it with the exponential one at the same average.

5. Implement one-sided negotiation, where only the server announces its versions.
   Find how much of the two-sided benefit it gets back.

6. Extend the first listing so that some providers refuse to adopt the protocol.
   At what refusal rate does the mixed ecosystem lose to pure bespoke?

## 18. Interview Questions

1. State the $N \times M$ argument. Then say what is wrong with the usual version of
   it.

2. Your ecosystem has three hosts and six providers. Should you adopt a protocol?

3. Why do people adopt protocols before they break even on total cost?

4. Your ecosystem's connectivity is $40\%$. What are your two levers, and which one
   is stronger?

5. When should a protocol's version number change?

6. A server supports eight revisions, but connectivity did not improve. What is
   missing?

## 19. Research Questions

1. Can ecosystem connectivity be measured and published in a way that changes how
   people set version policy?

2. Can support windows be widened automatically, rather than through code people
   have to maintain?

3. Is there a workable idea of *semantic* compatibility — agreement about meaning —
   above the wire format?

4. Does the LSP prediction about the long tail hold up in numbers for tool
   ecosystems?

5. How do the economics change when one company runs both a host and a registry?

## 20. Chapter Summary

The $N \times M$ argument for a tool protocol gets the shape right. As people
usually state it, it gets the economics wrong. On build cost alone, a small
ecosystem favours bespoke adapters: $72$ engineer-days against $144$ at two hosts
and three providers.

What decides it is maintenance. Over three years at ten hosts by sixty providers,
repairs are $72\%$ of the bespoke cost and $15\%$ of the protocol's cost
({{eq:maintenance-dominates-integration}}). **The quadratic term is in the
repairs, not the construction.** A three-by-six ecosystem that is behind by $39$
days at year zero is ahead by $659$ at year four. Between year zero and year three,
the break-even collapses from *never* to two or three providers. **The right
question is how long the integrations will live, not how many there are.**

But the claim that explains adoption is about the newcomer. A provider joining an
ecosystem of a hundred hosts pays $4{,}350$ days bespoke and $31$ with a protocol —
the same $31$ as joining an ecosystem of one. **A protocol turns the cost of entry
from $O(N)$ into $O(1)$** ({{eq:protocol-makes-entry-constant}}). That is the
sum each participant actually does.

Delivering $N + M$ then depends on versioning policy. Connectivity is set by a
*threshold* — the support window — working against a *scale* — the revision rate
times the adoption lag. Thresholds can saturate; scales can only shrink towards a
floor ({{eq:support-window-beats-upgrade-pressure}}). A lagging ecosystem with
four-revision windows reached $73.2\%$. An up-to-date one with single-revision
windows reached only $52.8\%$. An eight-revision window reached $100\%$ at every
lag.

Negotiation is what makes a window reachable, and it is worth more as the window
grows: $+3.2$ points at window one, $+42.2$ at window eight
({{eq:negotiation-unlocks-the-window}}). An eight-revision window that cannot be
announced loses to a three-revision window that can. **Supporting several versions
and negotiating between them are one mechanism.** That is why
{{cite:mcp2026spec}} adopts both. It also makes the third free choice: bumping the
version only on breaking change ({{eq:breaking-means-breaking}}).

## 21. Further Reading

{{cite:mcp2026spec}} is the main source for the rest of this part. Its page on
versioning is worth reading side by side with the second listing in
{{sec:9-practical-example}}. The three policies it adopts are the three levers
measured there.

Read {{cite:qin2023toolllm}} and {{cite:li2023apibank}} for the sheer number of
tools that made a protocol necessary rather than just neat. Read
{{cite:patil2023gorilla}} for why tool discovery must happen while the system runs,
not when the model is trained.

Read {{cite:hou2025mcp}} for the full life of a server and every point where it can
be attacked. Those are the risks the $N + M$ sum ignores, and
{{ch:mcp-security}} takes them up.

Read {{ch:ag-tool-calling}} for everything a protocol does not standardise. That
is most of what makes a tool good.
