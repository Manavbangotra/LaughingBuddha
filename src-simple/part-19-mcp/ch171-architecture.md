---
id: mcp-architecture
number: 171
part: XIX
tier: full
status: draft
requires: [connectivity-is-the-real-quantity, loop-is-not-a-chain,
           agent-errors-correlate, replay-needs-idempotence]
provides: [sessions-pin-to-replicas, stateless-removes-the-chain,
           transport-decides-correlation, severity-hides-in-the-mean,
           replication-buys-tail]
citations: [mcp2026spec, hou2025mcp, cemri2025mast, greshake2023indirect]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Name MCP's four architectural roles and say exactly what each one is
  responsible for.
- Explain what changed when the protocol moved from *connection-scoped sessions*
  (one long conversation per connection) to *self-contained requests* (each
  message stands on its own). You will also put a price on both costs that change
  removed.
- Explain why *sticky routing* gets worse as a fleet of servers grows.
- Choose between the two standard *transports* (the channels messages travel over)
  based on the one property that really differs between them.
- Say why two deployments with the same availability can fail in completely
  opposite ways.

## 2. Why This Matters

{{ch:mcp-why}} showed that a protocol is only worth something if every client
that follows it can reach every server that follows it. This chapter is about what
the protocol actually is. Its most useful lesson is something the protocol
*stopped* doing.

Revisions up to `2025-11-25` set up a session for each connection. The client
sent `initialize`, the two sides agreed on terms once, and that shared state lasted
as long as the connection did. The current revision, `2026-07-28`, replaced this
with **stateless, self-contained requests**. Each request carries its own protocol
version and *capabilities* (the features it supports) in a field called `_meta`.
Capability negotiation now happens on every request. And there is a mandatory
`server/discover` RPC — a *remote procedure call*, meaning a request asking the
server to run a function and send back the answer ({{cite:mcp2026spec}}).

That sounds like a matter of taste. {{sec:9-practical-example}} prices it as a
matter of running the system, and finds that it removed two separate costs.

First, a stateful session is a *chain*, in exactly the sense of {{ch:ag-loop}}:
every step must survive for the whole to succeed. Completion falls from $100\%$ to
$59.8\%$ at a $5\%$ restart rate. The gap between the two designs grows from $+1.5$
points for a two-request session to $+61.4$ for a two-hundred-request one
({{eq:stateless-removes-the-chain}}).

Second, a session tied to one *replica* (one copy of the server) must keep going
back to that same copy. So the system balances *sessions* across replicas, not
individual requests. The *peak-to-mean load* compares the busiest replica with the
average one. It reaches $4.64$ at sixty-four replicas, against $1.31$ when you
balance requests ({{eq:sessions-pin-to-replicas}}). **Sticky routing gets worse as
you add replicas.** That is the opposite of what adding capacity is supposed to do.

The second half of the chapter is about the two transports. The usual comparison
says stdio is handy on your own machine and HTTP works over a network. That misses
the property that matters. stdio runs one server process for each client. HTTP
shares one process between many. So **the transport decides whether tool failures
are independent or correlated** ({{eq:transport-decides-correlation}}) — whether
they happen one at a time or all together. {{ch:as-failures}} already showed that
an average cannot see correlation. Two deployments measured $99.60\%$ and $99.59\%$
availability. Yet their *conditional severities* — how much of the system goes
down when something fails — were $5.0\%$ and $100.0\%$. In plain words: same
average, but one fails a little at a time and the other fails all at once.

## 3. Prerequisites

{{ch:mcp-why}}, for the argument about ecosystems and for the versioning policy
that this chapter's per-request negotiation puts into practice.

{{eq:loop-is-not-a-chain}} from {{ch:ag-loop}}. The stateless change turns on
exactly that difference. Here you read it backwards: a session *is* a chain, and
that is the problem.

{{eq:agent-errors-correlate}} from {{ch:as-failures}}. This chapter's second
listing is that same idea, showing up at the level of deployment.

{{eq:replay-needs-idempotence}} from {{ch:as-state-machines}}. If you retry a
self-contained request against a different replica, that is a *replay*: the same
request run a second time.

## 4. Intuitive Explanation

MCP names four things. It is worth getting the names right, because people often
mix two of them up.

A **host** is the LLM application: the code editor, the chat window, the agent
runtime. It is what the user deals with, and it decides which tools to offer the
model.

A **client** is a connector *inside* the host, one for each server it talks to. A
host with six tool servers has six clients. People forget this piece exists. It
matters, because the client is where each server's state, *credentials* (the keys
and passes that prove you may use something) and version negotiation live.

A **server** provides context and capabilities. It is usually not the tool itself.
It is an adapter in front of one: a wrapper around an issue tracker's API, not the
tracker.

The **model** is not part of the protocol at all. It sees the tool descriptions the
host chose to show it. It writes out calls, and the host runs them. Nothing in the
protocol reaches the model directly. {{ch:mcp-security}} depends on that fact.

Now the change that makes this chapter interesting.

At first, a connection was a conversation. The client opened it and said hello.
The two sides agreed on a version and a set of capabilities. Everything after that
happened inside that agreement. Most protocols work this way, and it is
comfortable to build.

It has two problems. Both are about running the system, not about theory.

The first problem: the session builds up state, and state can be destroyed. Say
the server process restarts halfway through. Maybe someone deployed new code, the
cloud provider reclaimed the machine (a *preemption*), or it crashed. Everything
the session set up is gone. The client must reconnect, agree on terms again, and
redo whatever the session had done. {{sec:9-practical-example}} finds this
throwing away up to $4.14$ finished requests per session.

That makes a session behave exactly like the chain in {{ch:ag-loop}}. Success means
surviving every step, so the risks multiply together. Long sessions are therefore
much worse than short ones. A self-contained request does not work like this. If
one request fails, you retry it, and the requests before it are untouched. Think
of writing an essay: a session is like typing with no save button, while
self-contained requests are like saving after every paragraph.

The second problem is *routing* — deciding which server copy handles each request.
This is the one that surprises people. If the session's state lives in one
process, every later request must reach *that* process. Behind a *load balancer*
(the component that spreads traffic across replicas), that means sticky routing.
And stickiness means the balancer hands out whole sessions, not single requests.

Sessions are *heavy-tailed*: a few clients make far more calls than the typical
one. So handing out sessions means sharing out a lopsided quantity into a small
number of bins. That is much less even than sharing out single requests. And it
gets *less* even as you add replicas, because each new replica splits the
sessions into smaller groups, where one heavy user dominates more. Picture
checkout lanes in a shop where each family must stay in one lane: one family with
three full trolleys can jam a lane, and more lanes do not fix that.
{{sec:9-practical-example}} measures the peak-to-mean load rising from $1.09$ at
two replicas to $4.64$ at sixty-four.

Self-contained requests remove both problems. Any replica can serve any request.
A restart costs only the requests that were in progress at that moment.

Then come the transports. There are exactly two.

**stdio**: the client starts the server as a *subprocess* (a child program it
launches and controls). The two exchange JSON-RPC messages, one per line, over the
child's *standard streams* — its normal input and output. Credentials come from the
*environment* (settings passed to the program when it starts). The specification
says plainly that stdio implementations should *not* use its OAuth login flow.

**Streamable HTTP**: each message is an HTTP POST (a web request that sends data)
to a single address. The reply is either a JSON object or an SSE stream for that
one request. SSE, *Server-Sent Events*, is a way for a server to send a series of
messages back over one open web connection.

People usually compare them on convenience. The real difference is that stdio
gives each client its own process, while HTTP shares one. That is a decision about
whether failures are correlated. {{sec:9-practical-example}} shows the two shapes
having the same averages and opposite *tails* (their rare, extreme outcomes).

## 5. Formal Explanation

Let a client make $n$ requests to a server. On each request, there is a chance
$q$ that the serving process restarts.

**Stateful.** A restart destroys the session. The client must set it up again (at
cost $c$) and redo everything. To complete the session within a budget $B$, the
client must survive a chain:

$$\Pr[\text{complete}] \approx \sum_{k \ge 0} \Pr[k \text{ restarts}] \cdot \mathbb{1}\big[n + k(n\bar{p} + c) \le B\big], \qquad \Pr[\text{no restart}] = (1-q)^n$$ (eq:stateless-removes-the-chain)

The sum adds up the chance of each possible number of restarts, counting only the
cases that still fit in the budget. The leading term is $(1-q)^n$ — **exponential
in the session length**. In plain words: each extra request multiplies the chance
of success by a little less than one, so long sessions sink fast. This is
{{eq:loop-is-not-a-chain}}'s chain, seen from the other side.

**Stateless.** A restart costs only the single request in flight, which gets
retried somewhere else. The expected cost is $n/(1-q)$. Completion within
$B = \beta n$ becomes near-certain for $\beta > 1/(1-q)$ — that is, as long as
the budget leaves a little room for retries:

$$\Pr[\text{complete}] \longrightarrow 1 \quad\text{independent of } n$$

**The exponent in $n$ disappears completely.** That is why the gap in
{{sec:9-practical-example}} grows with session length instead of staying the same.

Now routing. Let $R$ replicas serve $S$ sessions. Let each session's number of
requests $W_i$ be heavy-tailed, with mean $\mu$ and variance $\sigma^2$ (the
variance measures how spread out the values are). Under sticky routing, each
replica's load is the sum of the weights of roughly $S/R$ sessions:

$$\text{Var}[L_r^{\text{sticky}}] = \frac{S}{R}\sigma^2, \qquad \mathbb{E}[L_r] = \frac{S\mu}{R}$$

So the *coefficient of variation* — the spread divided by the average, a measure
of how uneven things are — is $\sigma\sqrt{R}/(\mu\sqrt{S})$. That is
**increasing in
$R$**. Under request-level routing, each replica adds up $S\mu/R$ single requests,
each with a weight of one:

$$\frac{\text{CV}^{\text{sticky}}}{\text{CV}^{\text{request}}} = \frac{\sigma}{\mu}\cdot\sqrt{\frac{\mu S/R}{S/R}} \;=\; \frac{\sigma}{\sqrt{\mu}}$$ (eq:sessions-pin-to-replicas)

This ratio does not depend on $R$. But the unevenness grows in absolute terms, and
the peak-to-mean figure that matters for planning capacity grows as $\sqrt{R\log R}$.
**Adding replicas increases sticky imbalance.**

Now transports. Let $p$ be the chance that a server process is down. There are $C$
clients and $M$ servers. Under stdio there are $CM$ separate processes, each
failing on its own:

$$\mathbb{E}[\text{share of fleet affected} \mid \text{any}] = \frac{1 - (1-p)^{M}}{1 - (1-p)^{CM}} \;\xrightarrow[p \to 0]{}\; \frac{1}{C}$$

The left side asks: given that some failure happened, what share of the fleet was
hit? As failures get rare, the answer heads to one over the number of clients — a
failure hits just one client. Under a shared server, one process serves all $C$
clients, so:

$$\mathbb{E}[\text{share affected} \mid \text{any}] = 1 \quad\text{always}$$ (eq:transport-decides-correlation)

In plain words: when the shared server fails, everyone is hit, every time. To a
first approximation, the average availability is $1 - p$ in *both* cases. The
distributions are completely different, and the average cannot see it:

$$\mathbb{E}[A]_{\text{stdio}} = \mathbb{E}[A]_{\text{shared}}, \qquad \text{Var}[A_{\text{fleet}}]_{\text{shared}} \gg \text{Var}[A_{\text{fleet}}]_{\text{stdio}}$$ (eq:severity-hides-in-the-mean)

This says the expected availability is equal, but the variance — how much the
fleet's availability jumps around — is far larger for the shared server. With $R$
replicas, the shared server is down only when all of them are down at once:

$$p_{\text{eff}} = p^R \quad\Longrightarrow\quad \Pr[\text{fleet outage}] = p^R$$ (eq:replication-buys-tail)

That moves the *tail* — the chance of a total outage — exponentially, while moving
the average by only $O(p)$, a tiny amount. For example, if each replica is down 1
time in 100, two replicas are both down only 1 time in 10,000. **Replication fixes
the tail, but people judge it with an availability number that cannot see tails.**

## 6. Mathematical Foundation

Three lessons come out of the formulas.

**Statelessness removes an exponent, not a constant.** From
{{eq:stateless-removes-the-chain}}, the stateful design's leading term is
$(1-q)^n$. The stateless design's is $O(1)$ in $n$: it does not grow with the
session length. {{ch:ag-planning}} used the same kind of difference with
checkpoints. It means the benefit has no upper limit as sessions get longer. It is
not a fixed percentage.

**Sticky imbalance grows as $\sqrt{R \log R}$.** {{eq:sessions-pin-to-replicas}}
predicts the direction most people would not expect. It is worth remembering,
because the usual fix for an overloaded fleet — add replicas — makes the imbalance
worse while the *average* use of each replica falls. A team watching average use
sees capacity being added successfully. Meanwhile, individual replicas keep
hitting their limits.

**Average availability is blind by design.** {{eq:severity-hides-in-the-mean}} says
the two deployments look identical on the number almost everyone reports. The
measure that tells them apart is *conditional severity*: given a bad stretch of
time, what share of the fleet was affected? It costs nothing to compute from data
you already have.

## 7. Internal Mechanics

### 7.1 The four roles, and what carries what

```mermaid {#fig:mcp-roles caption="MCP's participants. The model is not a protocol participant: it sees what the host chooses to show it, and the host executes what it emits."}
flowchart LR
    U[user] --> H[host: the LLM application]
    H --> LM[model]
    LM -. tool call .-> H
    H --> C1[client 1]
    H --> C2[client 2]
    H --> C3[client 3]
    C1 --> S1[server: issue tracker]
    C2 --> S2[server: filesystem]
    C3 --> S3[server: search]
    S1 --> X1[(tracker API)]
    S3 --> X3[(the web)]
```

There is one client per server, and all clients live inside the host. The host is
the only part that sees everything. That makes it the only place where you can run
a check on the combined set of capabilities, like the one in {{ch:ag-security}}.
{{ch:mcp-security}} builds on this point.

### 7.2 The message model, which is narrower than it was

{{cite:mcp2026spec}} sets a rule worth stating in full. A *binding* (a way of
carrying MCP over some transport) must deliver *requests* and *notifications* sent
by the client to the server. It must deliver *responses* and *notifications* sent
by the server to the client. And **no other direction of message exists.** Servers
do not start JSON-RPC requests. Clients do not send responses.

That is a real narrowing. Earlier revisions let servers start requests. That is
what made two features possible in the core protocol: *server-driven sampling*
(the server asking the client's model to generate text) and *root enumeration*
(the server asking which folders it may use). Those moved out of the core. The only
core client feature now is **Elicitation**: a server asking the user, through the
client, for more information.

This narrowing is what allows the stateless model. A server that can start requests
needs a channel back to one specific client. That is a session under another name.

### 7.3 Server primitives, and who each is for

There are three, and the difference between them is about *who decides to use
them*:

**Tools** — functions the *model* runs. The model controls them.

**Resources** — context and data for the user or the model. The application
controls them: the host decides what to include.

**Prompts** — ready-made message templates and workflows for *users*. The user
controls them. They usually appear as slash commands or menu items.

{{ch:mcp-primitives}} covers this properly. The point here is that the split is
about who is in control, not about the type of data. Getting it wrong is the most
common mistake in designing a server.

### 7.4 The two transports in detail

**stdio.** JSON-RPC messages, one per line, over the standard streams of a
subprocess the client launched. To cancel a request, the client sends a
`notifications/cancelled` notification. Credentials come from the environment.
{{cite:mcp2026spec}} says stdio implementations SHOULD NOT use the OAuth flow.

**Streamable HTTP.** Each message is an HTTP POST to a single MCP address. The
reply is a JSON object or an SSE stream for that one request. To cancel, the client
closes the response stream. Request details are copied from `_meta` into HTTP
*headers* (labels on the outside of a web request), including
`MCP-Protocol-Version`. That way, intermediaries can route and inspect requests
without reading the body, **while the body stays the source of truth**.

That last part matters for security, not just convenience. If the header and the
body disagree, the server must reject the request. Otherwise an attacker could make
an intermediary and a server disagree about what a request says — like an envelope
addressed to one person with a letter inside for another.

You may build your own transports. They must keep the JSON-RPC format, the patterns
of messages, and the per-request metadata model. Custom transports that run over a
reliable two-way stream of bytes — Unix sockets or TCP, for example — SHOULD reuse
the stdio framing. That framing is just JSON-RPC, one message per line, plus rules
for starting and stopping the process.

### 7.5 Extensions, and why they are separate

Beyond the core, {{cite:mcp2026spec}} defines *extensions*: optional features that
both sides must agree to use. Three are named. **Tasks** handles long-running jobs
that finish later, with polling (checking back on progress), input part-way
through, and durable handles (references to the job that survive restarts).
**Skills over MCP** is the second. **MCP Apps** is the third; it shows small
interactive user interfaces inside the conversation.

Tasks is the one this book has already argued for. {{ch:as-long-running}} found that
long jobs need durable handles, and that waiting time in the real world is a cost
in its own right. Offering exactly that as an extension, outside the core, is the
right way to divide things up. A protocol that forced every server to support
durable execution would have a much higher $c_s$ in the cost sums of
{{ch:mcp-why}} — and for a capability most servers do not need.

### 7.6 What per-request negotiation costs

Nothing here is free. An honest account has three entries.

**Every request carries its own metadata.** So you pay a few extra bytes on every
request, where a session paid that cost once. At normal tool-call sizes this is
small. It is the price of being able to route any request anywhere.

**A server cannot cache work for a session**, because there is no session to attach
it to. Servers that need continuity must keep it outside the process, in a proper
store. That is the subject of {{ch:as-state-machines}}, the chapter on durable
state. Doing it openly is better than hiding it in process memory.

**Retrying a request against a different replica is a replay.** So
{{eq:replay-needs-idempotence}} applies in full: a replay is only safe if running
the request twice has the same effect as running it once. The protocol makes
retries easy. It does not make them safe. Safety is still a property of the tool.

### 7.7 Choosing a transport

The measured advice is unsurprising. The condition attached to it is not.

Use **stdio** on a single user's machine. It uses fewer resources when there are
fewer than about five clients. Each client is isolated for free. And there is no
authorization surface to attack at all, because credentials come from the
environment.

Use **Streamable HTTP** for anything shared. Past a handful of clients, the
resource savings become huge — $16\times$ at a hundred clients, and
$82\times$ at five hundred.

The condition: choosing the shared path turns failures that are spread out into
failures that are concentrated. **You now owe the fleet replication that you did
not need before.** {{eq:replication-buys-tail}} says to size it against the tail,
not against an availability target, because a single replica will already meet the
availability target.

### 7.8 What `server/discover` is for

The current revision makes `server/discover` a **mandatory RPC**: every server must
implement it. But it makes the *call* optional. A client may send any request
straight away, and deal with a version error if one comes back
({{cite:mcp2026spec}}).

This lopsided rule is deliberate, and it is worth understanding. It is the
negotiation result from {{ch:mcp-why}}, built into a single *round trip* (one
message out and one reply back). A client that wants to pick a version up front
asks once. It gets back the server's supported versions, its capabilities and its
identity, all together. A client that would rather guess and correct sends its
request straight away. If the guess is wrong, it receives an
`UnsupportedProtocolVersionError` **listing what the server does support**. That is
enough to retry with a version both sides share.

Both paths end up in the same place. Choosing between them is a question of
*latency* — how long you wait. The discovery call always costs one round trip. The
guessing path costs nothing when the guess is right, and two round trips when it is
wrong. For a client that talks to the same servers every day, guessing wins. For
one that talks to strangers, discovery wins.

Requiring every server to *implement* it, while leaving the *call* optional, lets
the client make that choice. The server does not force it. That is a small piece
of protocol design worth copying: **make the capability available everywhere, and
leave its use up to the caller**, so the side with the information decides.

It also gives clients a place to learn a server's identity before they trust its
tool descriptions. {{ch:mcp-security}} needs that. The older handshake mixed it
into a step that had already committed to the connection.

## 8. Implementation

There are two listings. The first prices the connection model. The second measures
what the choice of transport really decides.

```python {tier=A name=stateless-removes-the-chain}
"""What the connection model costs, which is why the current revision changed it.

Revisions of MCP through 2025-11-25 established a connection-scoped session: the
client sent `initialize`, the pair negotiated once, and the session carried state
for its lifetime. The 2026-07-28 revision replaced that with stateless,
self-contained requests carrying their own version and capabilities in `_meta`
(cite:mcp2026spec).

That reads like a protocol-design preference. It is an operational one, and this
listing measures the two costs it removes.

  restart exposure  a session pinned to a process dies when that process does,
                    and everything not yet done in it is lost
  routing           a session must return to the SAME replica, so a fleet needs
                    sticky routing, and stickiness costs balance
                    (eq:sessions-pin-to-replicas)

A stateless request has neither property: any replica can serve it, and a restart
loses only what was in flight.
"""
import numpy as np

rng = np.random.default_rng(4051)

M = 40000
SESSION_LEN = 14        # requests a client makes against one server
REPLICAS = 6


def run(restart_per_req, stateful, m=M, session_len=SESSION_LEN,
        replicas=REPLICAS, resume_cost=3, resumable=True, budget_mult=1.6):
    """Walk a session of `session_len` requests. In the stateful regime the
    session is pinned to one replica; if that replica restarts, the session is
    lost and must be re-established from scratch, costing `resume_cost`
    requests of setup. In the stateless regime a restart costs only the one
    request in flight, which is retried elsewhere."""
    done = np.zeros(m, dtype=np.int64)
    cost = np.zeros(m, dtype=np.int64)
    lost = np.zeros(m, dtype=np.int64)
    alive = np.ones(m, dtype=bool)
    # The budget covers the work plus, for the stateful regime, its one-time
    # handshake -- so the tables below isolate the RESTART cost rather than
    # re-charging setup overhead, which the cost column already reports.
    budget = int(session_len * budget_mult) + (resume_cost if stateful else 0)
    if stateful:
        cost += resume_cost          # the initialize handshake
    for _ in range(session_len * 6):
        # ch:ag-termination's budget is what makes lost work fatal rather than
        # merely expensive: an agent step does not have unlimited retries.
        live = alive & (done < session_len) & (cost < budget)
        idx = np.flatnonzero(live)
        if not len(idx):
            break
        cost[idx] += 1
        hit = rng.random(len(idx)) < restart_per_req
        if stateful:
            # The whole session is gone; re-establish and start over.
            s = idx[hit]
            lost[s] += done[s]
            done[s] = 0
            cost[s] += resume_cost
            if not resumable:
                alive[s] = False
            done[idx[~hit]] += 1
        else:
            # Only the in-flight request is lost; retry it anywhere.
            done[idx[~hit]] += 1
    ok = alive & (done >= session_len) & (cost <= budget)
    return (float(ok.mean()), float(cost.mean()), float(lost.mean()))


print(f"{M:,} client sessions of {SESSION_LEN} requests each.")
print("A restart during a stateful session destroys the session; during a")
print("stateless one it costs the single request in flight.")
print()
print(f"{'restart / request':>19}{'stateful ok':>13}{'stateless ok':>14}"
      f"{'stateful cost':>15}{'stateless cost':>16}")
print("-" * 77)
tab = {}
for r in (0.0005, 0.002, 0.008, 0.02, 0.05):
    a = run(r, True)
    b = run(r, False)
    tab[r] = (a, b)
    print(f"{r:>19.2%}{a[0]:>13.1%}{b[0]:>14.1%}{a[1]:>15.1f}{b[1]:>16.1f}")

print()
print()
print("Wasted work: requests completed inside a session that was later lost.")
print()
print(f"{'restart / request':>19}{'stateful waste':>16}{'stateless waste':>17}")
print("-" * 52)
for r in (0.0005, 0.002, 0.008, 0.02, 0.05):
    print(f"{r:>19.2%}{tab[r][0][2]:>16.2f}{tab[r][1][2]:>17.2f}")

print()
print()
print("Session length is the exposure. A stateful session is a chain in exactly")
print("ch:ag-loop's sense; a stateless one is not.")
print()
print(f"{'session length':>16}{'stateful ok':>13}{'stateless ok':>14}{'gap':>9}")
print("-" * 52)
sl = {}
for L in (2, 8, 20, 60, 200):
    a = run(0.008, True, session_len=L)[0]
    b = run(0.008, False, session_len=L)[0]
    sl[L] = (a, b)
    print(f"{L:>16}{a:>13.1%}{b:>14.1%}{b - a:>+9.1%}")

print()
print()
print("And what happens when a lost session is NOT resumable -- the client has no")
print("retry loop, which is the common case for a tool call inside an agent step.")
print()
print(f"{'restart / request':>19}{'stateful, retry':>17}{'no retry':>11}"
      f"{'stateless':>12}")
print("-" * 59)
nr = {}
for r in (0.002, 0.008, 0.02, 0.05):
    a = run(r, True)[0]
    b = run(r, True, resumable=False)[0]
    c = run(r, False)[0]
    nr[r] = (a, b, c)
    print(f"{r:>19.2%}{a:>17.1%}{b:>11.1%}{c:>12.1%}")

print()
print()
print("The routing cost. A stateful session must return to the replica that")
print("holds it, so a fleet balances SESSIONS; a stateless fleet balances")
print("REQUESTS. Load imbalance across a fleet, as replicas are added:")
print()


def imbalance(replicas, stateful, sessions=240, trials=400):
    """Peak-to-mean load across the fleet. Sessions are concurrent and their
    weights are heavy-tailed -- a few clients make far more calls than the
    median, which is the case sticky routing handles worst."""
    out = []
    for _ in range(trials):
        w = rng.lognormal(0.0, 1.1, sessions)
        if stateful:
            # A session is pinned, so its whole weight lands on one replica.
            who = rng.integers(0, replicas, sessions)
            load = np.bincount(who, weights=w, minlength=replicas)
        else:
            # Each request is routed independently, so weights split.
            load = np.zeros(replicas)
            for r in range(replicas):
                load[r] = w.sum() / replicas
            load += rng.normal(0, np.sqrt(w.sum() / replicas) * 0.35, replicas)
        out.append(load.max() / load.mean())
    return float(np.mean(out))


print(f"{'replicas':>10}{'sticky (sessions)':>19}{'any replica':>13}"
      f"{'excess':>9}")
print("-" * 51)
im = {}
for R in (2, 4, 8, 16, 64):
    a = imbalance(R, True)
    b = imbalance(R, False)
    im[R] = (a, b)
    print(f"{R:>10}{a:>19.3f}{b:>13.3f}{a - b:>+9.3f}")

print(f"""
The first table's completion columns are the operational claim, and the cost
columns are the one that shows up on a bill.

At a {0.05:.0%} restart rate the stateful regime completes {tab[0.05][0][0]:.1%} of
sessions against the stateless regime's {tab[0.05][1][0]:.1%}, and it costs
{tab[0.05][0][1]:.1f} requests against {tab[0.05][1][1]:.1f}. Even at the lowest
rate tested the handshake alone puts stateful at {tab[0.0005][0][1]:.1f} against
{tab[0.0005][1][1]:.1f} -- about {tab[0.0005][0][1] / tab[0.0005][1][1] - 1:+.0%}
before anything goes wrong.

The waste table names the mechanism. A restart in a stateful session discards
{tab[0.05][0][2]:.2f} already-completed requests on average; in a stateless one it
discards {tab[0.05][1][2]:.2f}. **Session state is work that a crash can destroy,
and a self-contained request has none of it to destroy.**

The third table is the shape of the problem, and it is a shape this book has
measured before. The gap grows from {sl[2][1] - sl[2][0]:+.1%} at a two-request
session to {sl[200][1] - sl[200][0]:+.1%} at two hundred.

**A stateful session is a chain in exactly ch:ag-loop's sense**: its success is
the product of surviving every request, so it compounds. A stateless sequence is
not a chain, because a failed request is retried without disturbing the ones
before it. That chapter found the distinction worth more than a large model
improvement, and it applies here unchanged.

The fourth table matters because the retry loop the third assumes is often absent.
Inside an agent step, a tool call that fails is usually just a failed tool call --
nobody re-establishes the session and replays it. Without that loop the stateful
regime falls to {nr[0.05][1]:.1%} at a {0.05:.0%} restart rate while the stateless
regime stays at {nr[0.05][2]:.1%}.

The last table is the reason this is an operations decision rather than an
aesthetic one, and it is the one that gets discovered late.

A stateful session must return to the replica holding its state, so the fleet
balances SESSIONS rather than requests. With heavy-tailed client behaviour --
a few clients calling far more than the median, which is universal -- peak-to-mean
load reaches {im[64][0]:.2f} at {64} replicas against {im[64][1]:.2f} for
request-level routing.

**Sticky routing gets worse as you add replicas** (eq:sessions-pin-to-replicas).
With {2} replicas the excess is {im[2][0] - im[2][1]:.3f}; with {64} it is
{im[64][0] - im[64][1]:.3f}. Each replica added divides the sessions more finely,
and finer division of a heavy-tailed quantity is less even, not more. The usual
response to an overloaded fleet -- add capacity -- therefore works less well than
it should, and the diagnosis is unpleasant to reach because every replica looks
correctly configured.

That is the case for the design cite:mcp2026spec adopted. Not that stateless is
tidier, but that a self-contained request has no state to lose on restart, no
handshake to amortise, no chain to compound, and no affinity to route.""")
```

The second listing asks what the transports really differ on.

```python {tier=A name=transport-decides-correlation}
"""The two transports, and the thing they actually decide.

cite:mcp2026spec defines two standard bindings. They are usually compared on
convenience -- stdio is easy locally, HTTP works remotely -- and that comparison
misses the property that matters operationally.

  stdio             the client LAUNCHES the server as a subprocess. One process
                    per (client, server) pair, on the client's machine, taking
                    credentials from the environment.
  Streamable HTTP   one server, shared. Every client of that server depends on
                    the same process.

So the transport chooses whether tool failures are INDEPENDENT or CORRELATED
across your clients (eq:transport-decides-correlation), and ch:as-failures
already established that mean availability hides everything interesting about
correlated failure.

This listing measures resource cost and the failure tail together.
"""
import numpy as np

rng = np.random.default_rng(4099)

DAYS = 4000
CLIENTS = 60
SERVERS = 12
P_DOWN = 0.004          # chance a given server process is down on a given day
MEM_STDIO = 85.0        # MB per subprocess
MEM_HTTP = 260.0        # MB for a shared server, which does more


def simulate(mode, days=DAYS, clients=CLIENTS, servers=SERVERS,
             p_down=P_DOWN, replicas=1):
    """Return per-client-tool availability and the distribution of how many
    clients are simultaneously affected."""
    if mode == "stdio":
        # One process per (client, server): failures are independent.
        down = rng.random((days, clients, servers)) < p_down
    else:
        # One shared process per server, replicated: a server is down only if
        # every replica is, and when it is, ALL clients lose it together.
        rep = rng.random((days, servers, replicas)) < p_down
        server_down = rep.all(2)
        down = np.repeat(server_down[:, None, :], clients, axis=1)
    avail = 1.0 - float(down.mean())
    # How many clients lose at least one tool on the same day.
    affected = down.any(2).sum(1) / clients
    return avail, affected


print(f"{CLIENTS} clients using {SERVERS} tool servers over {DAYS:,} days, with")
print(f"each server process down {P_DOWN:.1%} of the time.")
print()
print(f"{'deployment':>22}{'availability':>14}{'processes':>11}{'memory GB':>12}")
print("-" * 59)
res = {}
for name, mode, reps in (("stdio (per client)", "stdio", 1),
                         ("http, 1 replica", "http", 1),
                         ("http, 2 replicas", "http", 2),
                         ("http, 3 replicas", "http", 3)):
    a, aff = simulate(mode, replicas=reps)
    procs = CLIENTS * SERVERS if mode == "stdio" else SERVERS * reps
    mem = procs * (MEM_STDIO if mode == "stdio" else MEM_HTTP) / 1024
    res[name] = (a, aff, procs, mem)
    print(f"{name:>22}{a:>14.3%}{procs:>11,}{mem:>12,.1f}")

print()
print()
print("The same runs, viewed as ch:as-failures viewed a panel: not the mean but")
print("the joint behaviour. Share of days on which more than half the fleet")
print("loses a tool at the same moment.")
print()
print(f"{'deployment':>22}{'availability':>14}{'any client hit':>16}"
      f"{'>50% hit together':>19}")
print("-" * 71)
for name in res:
    a, aff, _, _ = res[name]
    print(f"{name:>22}{a:>14.3%}{float((aff > 0).mean()):>16.1%}"
          f"{float((aff > 0.5).mean()):>19.2%}")

print()
print()
print("The measure that separates them: GIVEN a bad day, what share of the")
print("fleet is affected? That is correlation, and it is invisible in a mean.")
print()
print(f"{'process down rate':>19}{'stdio avail':>13}{'stdio severity':>16}"
      f"{'http avail':>12}{'http severity':>15}")
print("-" * 75)
sev = {}
for pd in (0.001, 0.004, 0.02, 0.08):
    a_s, aff_s = simulate("stdio", p_down=pd)
    a_h, aff_h = simulate("http", p_down=pd, replicas=1)
    bad_s = aff_s[aff_s > 0]
    bad_h = aff_h[aff_h > 0]
    ss = float(bad_s.mean()) if len(bad_s) else 0.0
    sh_ = float(bad_h.mean()) if len(bad_h) else 0.0
    sev[pd] = (a_s, ss, a_h, sh_)
    print(f"{pd:>19.1%}{a_s:>13.2%}{ss:>16.1%}{a_h:>12.2%}{sh_:>15.1%}")

print()
print()
print("Replication is the fix for the correlated deployment, and it works on the")
print("tail rather than only on the mean.")
print()
print(f"{'replicas':>10}{'availability':>14}{'>50% hit together':>19}"
      f"{'memory GB':>12}")
print("-" * 55)
rp = {}
for reps in (1, 2, 3, 4):
    a, aff = simulate("http", replicas=reps)
    mem = SERVERS * reps * MEM_HTTP / 1024
    rp[reps] = (a, float((aff > 0.5).mean()), mem)
    print(f"{reps:>10}{a:>14.4%}{float((aff > 0.5).mean()):>19.3%}"
          f"{mem:>12,.1f}")

print()
print()
print("And how the resource comparison moves with fleet size, which is what")
print("actually decides the transport for a deployed product.")
print()
print(f"{'clients':>9}{'stdio processes':>17}{'stdio GB':>11}"
      f"{'http GB (2x)':>14}{'ratio':>9}")
print("-" * 60)
sz = {}
for c in (1, 5, 25, 100, 500):
    sp = c * SERVERS
    sm = sp * MEM_STDIO / 1024
    hm = SERVERS * 2 * MEM_HTTP / 1024
    sz[c] = (sp, sm, hm)
    print(f"{c:>9}{sp:>17,}{sm:>11,.1f}{hm:>14,.1f}{sm / hm:>9.2f}")

print(f"""
The first table is the comparison people make, and by it the shared deployment
wins comfortably: {res['stdio (per client)'][2]:,} processes and
{res['stdio (per client)'][3]:,.1f} GB against {res['http, 2 replicas'][2]} and
{res['http, 2 replicas'][3]:,.1f}, at better availability.

The second table is the comparison ch:as-failures says to make instead, and it
does not agree.

Per-client availability for stdio is {res['stdio (per client)'][0]:.3%} and for a
single-replica HTTP server {res['http, 1 replica'][0]:.3%} -- the same number. But
stdio has some client affected on {float((res['stdio (per client)'][1] > 0).mean()):.1%}
of days and more than half the fleet affected on
{float((res['stdio (per client)'][1] > 0.5).mean()):.2%}, while the shared server
affects anyone on only {float((res['http, 1 replica'][1] > 0).mean()):.1%} of days
and affects more than half on {float((res['http, 1 replica'][1] > 0.5).mean()):.2%}.

Every bad day for the shared server is a bad day for everyone.

The third table states that directly. Conditional on a day when something is down,
the share of the fleet affected is {sev[0.001][1]:.1%} for stdio at a
{0.001:.1%} process failure rate and {sev[0.001][3]:.1%} for the shared server --
and the availability columns beside them agree to two decimal places in every row.

**The transport decides whether tool failures are independent or correlated**
(eq:transport-decides-correlation), and correlation is invisible in the number
everyone reports. An availability SLO is a statement about the mean; the thing
that wakes people up is the severity, and these two deployments have identical
means and opposite severities.

That is ch:as-failures' result about panels, arriving at the deployment layer.
Sharing a dependency is what makes failures correlate, and it does not matter
whether the shared thing is a base model or a process.

The fourth table is the fix, and it is worth noting WHERE it acts. Going from one
replica to two takes availability from {rp[1][0]:.4%} to {rp[2][0]:.4%} -- a small
move -- and takes the fleet-wide outage rate from {rp[1][1]:.3%} to
{rp[2][1]:.3%}, a factor of about {rp[1][1] / max(rp[2][1], 1e-9):.0f}.
**Replication buys tail, not mean**, which is exactly what the correlated
deployment needs and exactly what an availability-driven capacity plan will
under-provision.

The last table is what actually decides the transport in practice. At one client
the stdio deployment uses {sz[1][1] / sz[1][2]:.2f} times the memory of the shared
one; at {25} clients {sz[25][1] / sz[25][2]:.1f} times; at {500} clients
{sz[500][1] / sz[500][2]:.0f} times.

The crossover is around {5} clients, which is the honest summary of the two
transports: **stdio for a single user's machine, HTTP for anything shared.** That
is the guidance everyone already gives, and the listing's contribution is the
condition attached to it -- if you take the shared path, you have converted a
diffuse failure mode into a concentrated one, and you owe the fleet replication
you would not have needed before.""")
```

## 9. Practical Example

The first listing runs client sessions of fourteen requests each against a budget:

```
  restart / request  stateful ok  stateless ok  stateful cost  stateless cost
-----------------------------------------------------------------------------
              0.05%        99.5%        100.0%           17.1            14.0
              0.80%        92.7%        100.0%           17.8            14.1
              5.00%        59.8%        100.0%           21.0            14.7
```

Even at the lowest restart rate, the opening handshake puts the stateful design
$22\%$ above the baseline cost before anything goes wrong. *Wasted work* means
requests that were finished inside a session that was later lost. It reaches $4.14$
per session for the stateful design, against $0.00$ for the stateless one.

Now against session length:

```
  session length  stateful ok  stateless ok      gap
----------------------------------------------------
               2        98.5%        100.0%    +1.5%
              20        91.2%        100.0%    +8.8%
             200        38.6%        100.0%   +61.4%
```

**A stateful session is a chain in exactly the sense of {{ch:ag-loop}}**
({{eq:stateless-removes-the-chain}}). Success means surviving every request, so the
chances multiply. A stateless sequence is not a chain, because a failed request is
retried without disturbing the ones before it.

Next, the case where the client has no retry loop. That is the normal case for a
tool call inside a step of an agent:

```
  restart / request  stateful, retry   no retry   stateless
-----------------------------------------------------------
              0.80%            93.0%      89.4%      100.0%
              5.00%            59.9%      48.5%      100.0%
```

The cost of routing:

```
  replicas  sticky (sessions)  any replica   excess
---------------------------------------------------
         2              1.094        1.013   +0.080
         8              1.537        1.069   +0.468
        64              4.640        1.315   +3.325
```

**Sticky routing gets worse as you add replicas**
({{eq:sessions-pin-to-replicas}}). Each new replica splits a heavy-tailed quantity
into smaller pieces, and smaller pieces of a heavy tail are less even. So the usual
answer to an overloaded fleet works less well than it should — and every replica
still looks correctly set up.

The second listing runs sixty clients against twelve servers:

```
            deployment  availability  processes   memory GB
-----------------------------------------------------------
    stdio (per client)       99.597%        720        59.8
       http, 1 replica       99.621%         12         3.0
      http, 2 replicas      100.000%         24         6.1
```

Going by that table, the shared deployment wins easily. Looking at both numbers
together tells a different story:

```
            deployment  availability  any client hit  >50% hit together
-----------------------------------------------------------------------
    stdio (per client)       99.597%           94.2%              0.00%
       http, 1 replica       99.621%            4.4%              4.42%
```

The availability is identical. With stdio, *someone* is affected almost every day,
but more than half the fleet is never hit at once. With the shared server, bad days
are rare — but every bad day is a bad day for everyone. Think of a power cut that
hits one house at a time, against one that blacks out the whole town.

Stated directly:

```
  process down rate  stdio avail  stdio severity  http avail  http severity
---------------------------------------------------------------------------
               0.1%       99.90%            2.3%      99.90%         100.0%
               2.0%       98.01%           21.4%      97.97%         100.0%
               8.0%       91.98%           63.4%      92.16%         100.0%
```

**Availability agrees to two decimal places in every row, and severity does not**
({{eq:severity-hides-in-the-mean}}). This is the panel result from
{{ch:as-failures}}, showing up at the deployment level. Sharing a dependency is what
makes failures correlated. It does not matter whether the shared thing is a base
model or a process.

Replication, and where it acts:

```
  replicas  availability  >50% hit together   memory GB
-------------------------------------------------------
         1      99.5979%             4.750%         3.0
         2      99.9979%             0.025%         6.1
         3     100.0000%             0.000%         9.1
```

The average barely moves, but the rate of fleet-wide outages falls by a factor of
about a hundred. **Replication buys tail, not mean** ({{eq:replication-buys-tail}}).
That is exactly what a correlated deployment needs. It is also exactly what a
capacity plan driven by availability will provide too little of.

And the resource comparison that decides it in practice:

```
  clients  stdio processes   stdio GB  http GB (2x)    ratio
------------------------------------------------------------
        1               12        1.0           6.1     0.16
        5               60        5.0           6.1     0.82
      100            1,200       99.6           6.1    16.35
      500            6,000      498.0           6.1    81.73
```

## 10. Production Considerations

Prefer self-contained requests wherever the protocol gives you the choice. If a
server truly must remember something, keep it in an outside store, not in process
memory.

If you must keep sessions, keep them *short*. The risk grows exponentially with
length. So splitting one long session into several short ones helps more than
making restarts rarer.

Do not add replicas to fix an imbalance caused by sticky routing. It makes the
imbalance worse. The fix is routing by request, or keeping state outside the
process.

Report **conditional severity** next to availability: given a bad stretch of time,
what share of the fleet was affected? It costs nothing, and it is the only number
that tells the two deployment shapes apart.

Size replication against the tail of fleet-wide outages, not against an
availability target. A single replica already meets the target.

Choose stdio below roughly five clients and Streamable HTTP above that. When you
take the shared path, budget for the replication that path now needs.

Reject requests whose copied HTTP headers disagree with the body. The body is the
source of truth, and any disagreement is a way in for an attacker.

And treat every retry as a replay. {{eq:replay-needs-idempotence}} does not go away
just because the protocol made retrying easy.

## 11. Common Mistakes

**Mixing up host and client.** There is one client per server, inside the host. It
is where version and credential state live.

**Assuming the model takes part in the protocol.** It does not. The host handles
everything in between, and that is what makes rules enforced by the host possible.

**Long sessions.** The risk grows exponentially with length.

**Adding replicas to fix sticky imbalance.** That pushes in the wrong direction.

**Reporting availability alone.** It cannot tell failures that are spread out from
failures that are concentrated.

**Treating stdio versus HTTP as a matter of convenience.** It is a choice about
failure correlation that happens to affect convenience too.

**Trusting copied headers over the body.** The specification says which one wins.

## 12. Failure Modes

*Session loss on deploy.* The most common failure of the stateful model in real
use. From the server's side, it looks like a bug in the client.

*Fleet-wide tool outage.* The concentrated failure that a shared server brings in.
It is rare and total, and an availability *SLO* (a service level objective, the
availability target a team promises) cannot see it.

*Replicas maxing out while the average looks balanced.* This is the signature of
{{eq:sessions-pin-to-replicas}}: overall use looks fine, and single replicas keep
falling over.

*Duplicate effects from automatic retries.* The protocol makes retrying easy, and
the hazard from {{ch:as-state-machines}} follows — the same action done twice.

*Header/body disagreement.* An intermediary and a server acting on two different
versions of the same request.

*Untrusted content over a trusted transport.* A server that follows the protocol
perfectly returns the kind of hidden attack payload described in
{{cite:greshake2023indirect}}. The transport is authenticated; the content is not.

## 13. Alternatives

**Session affinity with state kept outside.** Keep the idea of a session, but store
its state in a shared store so any replica can serve it. You get most of the
benefit for the cost of running a store. It is what the stateless design achieves
without needing the idea of a session at all.

**One server process per tenant.** A *tenant* is one customer or organisation.
This brings back isolation inside an HTTP deployment. You get stdio's resource
profile and HTTP's ability to be reached over a network.

**A local proxy in front of remote servers.** The host talks stdio to a local
process, and that process speaks HTTP to the outside world. This common shape gives
you stdio's simplicity inside the host and HTTP's economics further out.

**Direct API integration.** The bespoke option from {{ch:mcp-why}}, still the right
choice for integrations that will not live long.

## 14. Evaluation

Measure your restart rate per request, not per day. Both listings turn on that
number, and it is usually unknown.

Measure conditional severity. Availability plus severity is two numbers, and
together they describe the system. Availability alone describes neither shape.

Measure the peak-to-mean load across replicas, not the average use. Track it *as you
add replicas*: the trend is what tells you what is wrong.

Test a *rolling deploy* (updating replicas one after another) under load, and count
the sessions lost. That is the failure the stateless design removes, and the only
way to know what it is worth to you.

And check which of your tools are safe to retry, since the transport now makes
retrying the default.

## 15. Advanced Concepts

**Partial-state sessions.** Keep only the expensive parts of session state in an
outside store, while keeping requests self-contained. This is the practical middle
ground, but there is no established pattern for it yet. {{maturity:EMERGING}}.

**Severity-aware SLOs.** Service objectives stated over the whole joint pattern of
availability and severity, not just the average. {{eq:severity-hides-in-the-mean}}
argues this is the only form that can tell deployment shapes apart. Rare in
practice.

**Transport-level provenance.** Carry the provenance question from
{{ch:ag-security}} — where did this content come from? — inside `_meta`, so that
later components can reason about it. {{maturity:RESEARCH FRONTIER}}.

**Formal analysis of the message-direction rule.** The current revision's statement
that "no other message direction exists" is strong enough to support real proofs
about what a server can and cannot cause. Nobody has done that work yet.

## 16. Connection to Previous Chapters

{{eq:loop-is-not-a-chain}} from {{ch:ag-loop}} is this chapter's central tool, used
in reverse. A session *is* a chain, and removing it removes an exponent.

The correlation result from {{ch:as-failures}} comes back at the deployment level.
The shared process plays the role that the shared base model played there.

The idempotence rule from {{ch:as-state-machines}} now carries real weight, because
the stateless model makes retries across replicas routine.

The durable handles from {{ch:as-long-running}} appear as the Tasks extension. They
sit outside the core, for the reason the cost sums of {{ch:mcp-why}} predict.

Ahead: {{ch:mcp-primitives}} takes up the three server primitives and the
"who is in control" distinction sketched in {{sec:7-internal-mechanics}}.
{{ch:mcp-security}} takes up the authorization binding and the trust boundary that
only the host is in a position to enforce.

## 17. Exercises

1. Derive the $\sqrt{R\log R}$ growth in sticky peak-to-mean load. Check it against
   the last table of the first listing.

2. Add session state kept outside the process to the first listing: a session that
   survives a restart, at the cost of a lookup. How much of the stateless benefit
   does it get back?

3. Measure the extra bytes that per-request `_meta` adds to a realistic tool-call
   payload. At what payload size does it stop being negligible?

4. Implement the one-process-per-tenant deployment in the second listing. Find
   where its resource use and severity sit between the two extremes.

5. Compute the replication factor you need to keep fleet-wide outages below one day
   per year, at your measured process failure rate.

6. Model a rolling deploy explicitly, with replicas restarting one after another
   rather than independently. Compare the result with the independent model.

## 18. Interview Questions

1. Name MCP's participants, and say which one the model is.

2. Why did the protocol move from sessions to self-contained requests?

3. Your fleet is unevenly loaded under sticky routing. You add replicas. What
   happens?

4. Two deployments both report $99.6\%$ availability. What would you ask next?

5. When would you choose stdio over Streamable HTTP?

6. What does the stateless model make easy that you now have to make safe?

## 19. Research Questions

1. What is the right form for an SLO over the joint pattern of availability and
   severity?

2. Can session state be partly moved outside the process using a general pattern,
   rather than custom work for each server?

3. Given the current revision's rule on message directions, what can be proven
   about how much a server can influence?

4. Could provenance usefully be carried at the transport level, and what would use
   it?

5. How much of the reliability difference seen between MCP deployments comes from
   the choice of transport, rather than from server quality?

## 20. Chapter Summary

MCP names hosts, clients and servers. There is one client per server, all inside
the host. It pointedly does not name the model, which sees only what the host shows
it.

The current revision replaced sessions tied to a connection with **stateless,
self-contained requests**. Each carries its own version and capabilities. The
revision also removed requests started by the server from the core
({{cite:mcp2026spec}}). That change is about running the system, and it removes two
costs.

First, a stateful session is a chain in exactly the sense of {{ch:ag-loop}}.
Completion fell from $100\%$ to $59.8\%$ at a $5\%$ restart rate, throwing away up
to $4.14$ finished requests per session. The gap grew from $+1.5$ points at two
requests to $+61.4$ at two hundred ({{eq:stateless-removes-the-chain}}).
**Statelessness removes an exponent, not a constant.**

Second, a pinned session must go back to its own replica, so the fleet balances
sessions instead of requests. Peak-to-mean load rose from $1.09$ at two replicas to
$4.64$ at sixty-four ({{eq:sessions-pin-to-replicas}}). **Sticky routing gets worse
as you add replicas**, so the usual fix for an overloaded fleet is the wrong one.

On transports, stdio gives each client its own process, and Streamable HTTP shares
one. So **the transport decides whether failures are independent or correlated**
({{eq:transport-decides-correlation}}). Two deployments measured $99.60\%$ and
$99.59\%$ availability, with conditional severities of $5.0\%$ and $100.0\%$.
**Availability cannot see the difference** ({{eq:severity-hides-in-the-mean}}).
Replication fixes it. It moves fleet-wide outages from $4.750\%$ to $0.025\%$
while barely moving the average. **Replication buys tail**
({{eq:replication-buys-tail}}), and that is exactly what an availability target
will provide too little of.

The point where the resource costs cross over is near five clients. Below it, use
stdio; above it, use HTTP. And above it, you owe the fleet replication that the
spread-out failure mode never needed.

## 21. Further Reading

{{cite:mcp2026spec}} is the main source. Its pages on transports and versioning are
worth reading directly. Pay special attention to the statement that no message
direction exists beyond client requests and server responses. That rule is what
makes the stateless model possible.

Read {{ch:ag-loop}} for the chain distinction this chapter applies in reverse, and
{{ch:as-failures}} for the correlation result that the second listing puts into
numbers.

Read {{cite:hou2025mcp}} for the threats at the deployment stage, which this
chapter's architecture opens up. Read {{cite:cemri2025mast}} for the category of
system-design failures that these operational failures belong to.

Read {{ch:as-state-machines}} for the idempotence rule, which the stateless model
makes a daily concern rather than an occasional one.
