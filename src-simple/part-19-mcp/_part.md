---
id: part-19-intro
status: final
---

## What this part is for

{{part:17}} gave an agent tools. An *agent* is a model that acts in a loop: it
decides on a step, takes it, looks at the result, and decides again. {{part:18}}
built bigger systems out of several agents. Neither part asked where the tools
come from. That question turns out to matter more than either of them.

**The trap here is that a protocol looks like plumbing.** A *protocol* is an
agreed set of rules for how two programs talk to each other, so that any program
that follows the rules can talk to any other. A protocol has a *specification* (the
official document that defines the rules). The specification leans on *RFCs*
(the numbered standards documents that define much of the internet). Faced with
all that, most people reach for an *SDK* — a ready-made software library that
speaks the protocol for you — and stop reading. This part does the opposite. It
works with the *wire format* itself, meaning the exact messages that travel
between the programs. The reason is simple: a library hides exactly the three
things worth measuring. Those are the version window (which versions of the
protocol each side can speak), the statelessness (whether each message stands on
its own), and what a tool description carries into the model.

> **A warning about how up to date this is.** The Model Context Protocol (MCP)
> is the protocol this part studies. Its current revision is **2026-07-28**, and
> its design is very different from the one most written material describes.
> Requests are now **stateless and self-contained**: each message carries
> everything the server needs, and the server does not remember earlier ones.
> Agreeing on the version and on *capabilities* (which features each side
> supports) now happens **per request**. It no longer happens once, in an opening
> exchange called the `initialize` handshake. `server/discover` is a mandatory
> RPC — a *remote procedure call*, which means a request one program sends asking
> another to run a function and send back the answer. And **servers no longer
> start JSON-RPC requests of their own**. (JSON-RPC is the simple message format
> MCP uses for those calls.) Because of that last change, the core set of features
> a client must offer shrank to one: Elicitation, where the server asks the user a
> question through the client. Anything written for the handshake model is
> describing a different protocol. Every claim in this part was checked against
> the specification on 2026-08-29.

## The organising idea

**A protocol is a way to make the cost of adding one more connection the same,
no matter how many connections already exist.** Economists call that extra cost
the *marginal* integration cost, and a protocol makes it constant. In plain words:
the hundredth plug costs no more to fit than the first, because every plug fits
the same socket. Everything else in this part follows from what that costs and
what it leaves out.

```text
   CHAPTER                   THE DECISION IT OWNS       WHAT DECIDES IT
   ───────────────────────   ────────────────────────   ─────────────────────────
   170 why protocols         adopt or hand-roll         how long integrations live
   171 architecture          transport and connection   failure correlation
   172 primitives            tool, resource, or prompt  volatility, then selection
   173 schemas and budgets   what reaches the context   inventory size
   174 security              what a token may reach     registry policy
   175 building              what your server owes      error information
   176 production            how many servers           marginal coverage
```

The table lists each chapter, the decision it is about, and the thing that
actually settles that decision. The common thread: **almost nothing in this part
is decided by the protocol.** The protocol fixes the wire — the format of the
messages. The real decisions are about five other things. *Volatility* is how
often the data changes. *Correlation* is whether failures happen together.
*Context budget* is how much text you can fit in front of the model. *Blast
radius* is how much damage one break-in can do. *Admission policy* is which
servers you let in. Every one of these is a measurement of your own situation, not
a clause in a specification.

**There is a second common thread, and by now it runs through the whole book.**
Four separate chapters in this part found a *structural* control beating a
*vigilant* one. A vigilant control means watching every case carefully. A
structural control means designing the system so the bad case cannot happen, or
matters less:

| Chapter | The vigilant thing | What beat it |
|---|---|---|
| {{ch:mcp-primitives}} | fetching fresh every time | re-reading on a schedule |
| {{ch:mcp-schemas}} | showing more tools for recall | showing fewer |
| {{ch:mcp-security}} | scanning tool metadata | partitioning capability |
| {{ch:mcp-production}} | staffing a review queue | requiring a signed identity |

That is one claim made four times: **a control you pay for once, at design time,
scales; a control you pay for on every item does not.** The reason is that the
number of items is set by someone else. If attackers or the market double the
volume, a per-item control doubles in cost, and a design-time control stays put.
Think of a school that checks every bag at the door versus one that simply locks
the side entrances. {{part:17}} and {{part:18}} said the same thing about agents.
This part says it about *ecosystems* — whole networks of programs built by many
different people.

## Ten things worth knowing before you start

**The $N \times M$ argument is about maintenance, not about building.** The
argument goes like this. With N host programs and M tool providers, connecting
each pair by hand needs N times M separate integrations, while a shared protocol
needs only about N plus M. But on the cost of building alone, a small ecosystem
*loses* with a protocol. At two hosts and three providers, hand-built connections
cost $72$ engineer-days, against $144$ for a protocol. (An engineer-day is one
person working for one day.) Now look over three years, at ten hosts by sixty
providers. Maintenance — the work of keeping things running as they change — is
$72\%$ of the hand-built cost but only $15\%$ of the protocol's cost. In plain
words: the right question is how long the integrations will live, not how many
there are.

**What actually drives adoption is the newcomer.** Picture one provider joining
an ecosystem of a hundred hosts. Building by hand, it pays $4{,}350$ days. With a
protocol it pays $31$ — the same $31$ it would pay to join an ecosystem of just one
host. So the cost of entry goes from $O(N)$ to $O(1)$. That notation means "grows
in step with the number of hosts" versus "stays fixed whatever the number". And
that entry cost is the sum each participant actually does before joining.

**Whether things connect depends on a threshold, not a rate.** Compare two
ecosystems. One lags behind, but each program supports four protocol revisions at
once — a *support window* of four. The other is fully current, but each program
supports only one revision. The lagging one reached $73.2\%$ *interoperability*
(the share of pairs that can actually talk to each other). The current one reached
only $52.8\%$. And *negotiation* — the two sides agreeing which version to use —
is what makes a window usable. A window of eight revisions that cannot be
announced to the other side loses to a window of three that can.

**A stateful session is a chain; a stateless request is not.** In a *stateful*
session the server remembers each step, so every step depends on the ones before.
If the server restarts, the chain breaks. With a *stateless* request, each message
stands alone. At a $5\%$ restart rate, task completion for the stateful design
fell from $100\%$ to $59.8\%$. The gap between the two designs grew from $+1.5$
points for a two-request task to $+61.4$ for a two-hundred-request task. Worse,
*sticky routing* — always sending one user's requests to the same server copy, so
it can remember them — gets *worse* as you add copies (called *replicas*). The
peak-to-mean load, which compares the busiest replica with the average one, rose
from $1.09$ at two replicas to $4.77$ at sixty-four. In plain words: with
sixty-four servers, the busiest one carried almost five times its fair share.

**The transport decides whether failures happen together.** The *transport* is
the channel the messages travel over. Two deployments measured $99.60\%$ and
$99.59\%$ availability — almost identical. But their *conditional severities*
were $5.0\%$ and $100.0\%$. Conditional severity asks: when something does fail,
how much of the system goes down with it? In the first, a failure took out a
twentieth of the work. In the second, it took out everything. Availability cannot
see that difference. The number that can is conditional severity, and nobody
reports it.

**How fresh the data needs to be decides the primitive first.** MCP offers a few
basic building blocks, called *primitives*. Two of them matter here. A *resource*
is data you can load into the model's context ahead of time. A *tool* is a
function the model calls when it needs something. When the data changes more than
about $1\%$ per step, preloaded resources collapse — from $100\%$ to $22.5\%$ —
while fetched tools do not move at all. Below that rate, other things take over.
Weak *selection* (the model is poor at choosing the right tool) pushes you toward
resources. Concentrated demand (most tasks need the same few items) pushes you
toward a *smaller* preloaded set, not a larger one.

**Adding tools barely hurts choosing, but badly hurts the context.** Every tool
description takes up space in the model's *context* — the text the model can see
at once. Going from eight to two thousand tools, *selection loss* (picking the
wrong tool) moved only from $9.0\% \to 13.5\%$. But *dilution loss* (the useful
text being drowned out by all the descriptions) moved from $3.9\% \to 99.9\%$.
*Retrieval* — looking up only the tools likely to matter and showing just those —
starts to win somewhere between sixteen and sixty-four tools. That is one or two
servers' worth, not a whole marketplace.

**More context is not always better.** Success peaked near $24{,}000$ tokens of
context and fell to $9.7\%$ at $160{,}000$. (A *token* is a chunk of text,
roughly three-quarters of a word.) The reason: each useful component stops adding
much after a point, but dilution keeps growing. The best way to split the budget
also shifts as the budget grows. So a setup tuned when space was scarce is wrong
for a large window.

**Token passthrough grows with the square of the number of servers.** Here
"token" means something different: an *access token*, a digital pass that proves
you are allowed in. *Passthrough* means a server takes the pass it was given and
forwards it to other services. From two connected servers to eighty, passthrough
exposure grew from $0.5 \to 384.9$. With *audience binding* — stamping each pass
so it only works at the one service it was meant for — exposure grew only from
$0.2 \to 9.6$. That is why the specification says MUST (a hard rule) rather than
SHOULD (a recommendation). And only *scope* minimisation — giving each pass the
fewest permissions it needs — lowers the ceiling, from $54$ reachable scopes to
$18$.

**The extra server starts doing harm sooner than anyone expects.** Success peaked
at eight connected servers without a retrieval layer and at sixteen with one. The
seventeenth server added $0.9\%$ of coverage (new tasks it made possible) against
$0.84\%$ of exposure (new ways things could go wrong). In plain words: a server
that would newly enable under about one percent of your tasks costs more than it
brings.

## What this part deliberately does not cover

**How to use an SDK.** {{ch:mcp-building}} implements the protocol directly. The
idea is that you should know what a library decides for you before you let it
decide. For real production work, use the SDK.

**Every RFC in the authorization chain.** *Authorization* is the process of
checking what someone is allowed to do. {{ch:mcp-security}} covers the rules that
limit the blast radius: audience binding, resource indicators, scope step-up
(asking for more permission only when needed), and `iss` validation (checking who
issued a pass). It treats the rest — PKCE, client registration and metadata
discovery — as standard OAuth, the common login-and-permission system, which you
should get right by using a library.

**Other protocols.** There are others, and the arithmetic in {{ch:mcp-why}}
applies to any of them. This part uses MCP because it has a current, public
specification that you can check for yourself.

**Designing tools at the prompt level.** That belongs to {{ch:ag-tool-calling}},
and it stays true whatever protocol you use. A protocol will happily carry a tool
whose name is confusing and whose error messages say nothing.

## How to read it

{{ch:mcp-why}} and {{ch:mcp-architecture}} are the foundation. If you have used
MCP before, read the second one carefully — the way connections work has changed.

{{ch:mcp-primitives}} and {{ch:mcp-schemas}} are one argument about context, split
in two: what to put in it, and how much. Read them together, because the question
of resources and the question of schemas (the formal descriptions of each tool)
compete for the same space.

{{ch:mcp-security}} and {{ch:mcp-production}} are also one argument. The first
finds that every defence weakens as certain numbers grow, and that the defender
cannot see those numbers. The second finds out where those numbers are set. If you
read only the first, you are left defending against a rate that somebody else
chose.

{{ch:mcp-building}} can be read at any point. It is the fastest way to make the
rest concrete: it contains a complete server and client in just two listings.

> **One thing to notice on a second reading.** {{ch:mcp-why}} finds that a
> support window is worth little without negotiation. {{ch:mcp-schemas}} finds
> that a large inventory of tools is worth little without retrieval.
> {{ch:mcp-security}} finds that audience binding is worth little without scope
> minimisation. {{ch:mcp-production}} finds that a registry policy is worth little
> without *provenance* (proof of where a server came from). **All four have the
> same shape.** A capability and the mechanism that makes it reachable are one
> design. If you ship either one alone, you waste most of it.
