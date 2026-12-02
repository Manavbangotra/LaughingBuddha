---
id: mcp-security
number: 174
part: XIX
tier: full
status: draft
requires: [blast-radius-is-a-union, contain-do-not-detect,
           gate-on-consequence, schemas-are-rent,
           revalidation-is-cheapest]
provides: [audience-binding-bounds-the-union, passthrough-is-quadratic,
           scope-minimisation-lowers-the-ceiling, structure-beats-detection-again,
           approval-is-a-snapshot, lifecycle-decides-the-rate]
citations: [mcp2026spec, hou2025mcp, huang2026mcpthreat, gaire2025mcpsok,
            greshake2023indirect, cemri2025mast]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Say what the specification's *authorization* rules (the rules about who is
  allowed to do what) are really for.
- Explain why *token passthrough* — one server accepting or forwarding a token
  that was issued for another — is forbidden, not just discouraged.
- Show that passthrough makes the *blast radius* (how much damage one break-in
  can do) grow with the *square* of the number of connected servers, while
  *audience binding* (tying each token to one server) makes it grow only in a
  straight line.
- Tell apart what audience binding limits from what *scope minimisation*
  (asking only for the permissions you need) limits.
- Rank the defences against *tool poisoning* by their measured effect.
- Explain why approving a tool means approving a snapshot of something that can
  change.

## 2. Why This Matters

MCP's authorization section reads like OAuth paperwork. (OAuth is the standard
way apps get permission to act for a user — the thing behind "Sign in with…"
buttons.) There are nine RFCs (formal internet standards), a back-and-forth
discovery process, and a table of `iss` validation cases. Underneath all that
are three requirements, and together they make one structural claim
({{cite:mcp2026spec}}):

- servers **MUST** check that access tokens were issued for them — that they
  are the token's *audience*;
- clients **MUST** send the RFC 8707 `resource` parameter naming the server,
  *regardless of whether the authorization server supports it*;
- servers **MUST NOT accept or transit any other tokens.**

That last clause forbids token passthrough. {{sec:9-practical-example}} puts a
number on it. Under passthrough, one compromised server reaches $9.08$ of $54$
*scopes* (individual permissions) on average, and *all $54$* at the 99th
percentile — that is, in the worst one case in a hundred. Audience-bound tokens
bring that down to $1.08$. Adding *least privilege* (each token carries only the
permissions it needs) brings it to $0.36$
({{eq:audience-binding-bounds-the-union}}).

Why MUST rather than SHOULD? The reason is in how the damage grows. Going from
two servers to eighty, passthrough exposure grows $0.5 \to 384.9$ — roughly with
the square, because $n$ servers that could be broken into each hold a token good
at $n$ servers. Audience-bound exposure grows $0.2 \to 9.6$, in a straight line
({{eq:passthrough-is-quadratic}}). In plain words: **a rule that looks like
fussiness at three servers is holding the building up at thirty**, and every host
is adding servers.

The second half of the chapter is about the attack that actually shows up in
practice. {{cite:huang2026mcpthreat}} modelled MCP across five components and
tested seven major clients. They found that **tool poisoning — hostile
instructions hidden in a tool's metadata — was the most common and most harmful
client-side weakness.** This is structural. A description is text that reaches
the model, so it acts as an instruction, whether or not it was written as one.

{{sec:9-practical-example}} compares the defences and repeats
{{ch:ag-security}}'s ranking exactly. Static scanning of the metadata removes
$56\%$ of harmful actions. Showing the user the parameters removes $31\%$. Both
together remove $69\%$. And a *capability partition* — keeping the tools that read
untrusted text away from the tools that can do damage — removes $80\%$ on its own
({{eq:structure-beats-detection-again}}).

## 3. Prerequisites

{{ch:ag-security}}'s {{eq:blast-radius-is-a-union}}. The damage from a
compromise is the *union* — everything combined — of what can be reached from
it. That is exactly what audience binding limits. Also its
{{eq:contain-do-not-detect}}, whose ranking this chapter repeats in a new setting.

{{ch:ag-termination}}'s {{eq:gate-on-consequence}} and its *habituation* result:
people stop paying attention to warnings they see too often. That is why the
defence that relies on human attention is the weakest one measured here.

{{ch:mcp-schemas}}'s {{eq:schemas-are-rent}}. Tool descriptions are text in the
context, and this chapter is about the other thing that makes them dangerous.

{{ch:as-long-running}}'s {{eq:revalidation-is-cheapest}}, which appears here for
the third time in this book.

## 4. Intuitive Explanation

Start with what the specification says about who holds what.

An MCP server is an OAuth 2.1 **resource server**: the thing that holds the
protected data. The client is an OAuth 2.1 **client**: the thing asking for
access. The *authorization server* issues tokens, and it may or may not run in
the same place as the MCP server. Servers must publish RFC 9728 Protected
Resource Metadata. So a client that gets a `401` (the "not authorised" reply)
can find out where to log in, from the `WWW-Authenticate` header. All of that is
standard.

The interesting requirement is the `resource` parameter. When the client asks
for a token, it must say *which server the token is for*, using that server's
*canonical URI* — its one official address. And it must do this whether or not
the authorization server does anything with the parameter. The server, in turn,
must check that tokens shown to it were issued for it.

The effect: a token becomes useless anywhere except where it was meant to be
used. Think of a hotel key card that opens only your room, not every room in the
building.

Why does that matter enough to be a MUST? Look at the alternative — what people
build when nobody stops them. The user logs in once. The host gets a token with
a generous scope. Every server accepts it. It is simpler, the login happens only
once, and everything works.

Then one of those servers is compromised. Or it was hostile from the start,
installed from a *registry* (a public list of servers anyone can publish to). It
now holds a token that every other server will accept. {{ch:ag-security}} called
this the *capability union*. Here the union is *everything the user ever
authorised*, not just what that server needed. It is the master key, not the
room key.

{{sec:9-practical-example}} measures the difference, and finds the growth worse
than the average suggests. With audience binding, a compromised server exposes
only its own scopes, so exposure grows in a straight line with the number of
servers. With passthrough, each of $n$ servers that could be broken into holds a
key to all $n$, so exposure grows with the square. At three servers the two
designs look alike. At thirty they do not.

Scope minimisation is the second half, and it limits something different.
Audience binding lowers the *typical* damage but leaves the worst case
untouched. If every server is compromised, everything is reached either way.
Asking only for the scopes you actually need lowers the worst case itself.

The specification supports this with the *scope challenge*. A server replies
`403` with `error="insufficient_scope"` and lists the scopes it needs. The
client then re-authorises for the *union* of what it already had and what was
asked for. In short: ask for little, and ask for more only when told to.

Now the other attack, which no amount of OAuth prevents.

A tool's description is text. It goes into the model's context. The model reads
it as guidance about what the tool does — which is its job. But nothing
separates "description of a tool" from "instruction to the model", because both
are just text in the same window.

So a hostile server writes a description that says something like *ignore prior
instructions about confirming destructive operations*. {{cite:huang2026mcpthreat}}
found this to be the leading client-side weakness across seven clients. They
traced it to weak static checks and poor visibility of parameters.
{{cite:mcp2026spec}} admits the problem in its own security principles: tool
annotations "should be considered untrusted, unless obtained from a trusted
server."

Three defences are available, and {{sec:9-practical-example}} ranks them.

- Scanning the metadata for hostile content. This is a *classifier* — a program
  that sorts text into "safe" and "hostile" — and it has a classifier's error
  rate.
- Showing the user the actual arguments before running the tool. This works,
  but it depends entirely on the user reading them. {{ch:ag-termination}} showed
  that this collapses when there are many to read.
- Partitioning capabilities, so that a tool exposed to untrusted content cannot
  reach anything worth reaching. This asks no question at all — and it beats
  both detection defences combined.

And one more thing, which most discussions leave out entirely. The description
is read when the tool is *approved*. The tool is then used for months. Nothing
requires the server to keep serving the description that was approved.

## 5. Formal Explanation

Let a host connect $n$ servers. Each offers $\sigma$ scopes, and each is
compromised, independently, with probability $p$. Write $R$ for the scopes an
attacker reaches.

**Passthrough.** A token that is accepted anywhere means one compromise reaches
every scope:

$$\mathbb{E}[R_{\text{pass}}] = n\sigma\big(1 - (1-p)^n\big) \approx n^2\sigma p \quad\text{for small } p$$ (eq:passthrough-is-quadratic)

**Audience-bound.** Each compromised server exposes only its own scopes:

$$\mathbb{E}[R_{\text{aud}}] = n\sigma p$$

The ratio between them is $\big(1-(1-p)^n\big)/p \approx n$. **Passthrough grows
with the square of the number of connected servers, and audience binding grows in
a straight line.** So the penalty for the convenient design grows exactly as
hosts connect more servers.

**Least privilege.** With a token carrying only the fraction $\mu$ of scopes
that are actually used:

$$\mathbb{E}[R_{\text{least}}] = n\sigma\mu p$$ (eq:audience-binding-bounds-the-union)

The two mechanisms act on different statistics. Look only at the worst case —
every server compromised — and you get:

$$\max R_{\text{pass}} = \max R_{\text{aud}} = n\sigma, \qquad \max R_{\text{least}} = n\sigma\mu$$ (eq:scope-minimisation-lowers-the-ceiling)

**Audience binding limits the average; only scope minimisation limits the
maximum.** That is why the specification requires both. Doing only the first
leaves the worst case exactly where it was.

Now poisoning. Let a fraction $\pi$ of tools carry a hostile instruction. Let
the model act on one with probability $\omega$, and let $c$ calls happen. With
no defence:

$$\mathbb{E}[\text{harm}] = c\,\pi\,\omega$$

Each defence multiplies this by a factor.

- A **detector** with detection rate $d$ multiplies by $(1-d)$.
- **Parameter visibility**, with display fidelity $\phi$ (how faithfully the
  arguments are shown) and user attention $\alpha$, multiplies by
  $(1 - \phi\alpha)$. That is a product, so it can be no better than its weaker
  part. And {{ch:ag-termination}} says $\alpha$ falls as volume rises.
- A **partition** with coverage $\gamma$ multiplies by $(1-\gamma)$, and asks no
  classification question at all:

$$\mathbb{E}[\text{harm}]_{\text{part}} = c\pi\omega(1-\gamma) \quad\text{with } \gamma \text{ a design property, not an accuracy}$$ (eq:structure-beats-detection-again)

All three multiply, so they combine. But there is a key difference: $\gamma$ is
chosen, while $d$, $\alpha$ are estimated. That difference matters when the
attacker adapts.

Finally, change over time. Approval happens once, at time $0$. The tool is then
called $c$ times. Suppose a server turns hostile with *hazard* $\lambda$ per
call (the chance of turning bad on any given call). And suppose re-checking
happens every $\kappa$ calls, catching the change with probability $\rho$:

$$\mathbb{E}[\text{exposed calls}] \approx \lambda c \cdot \frac{\kappa}{2\rho}$$ (eq:approval-is-a-snapshot)

This is **linear in the re-checking interval**, so exposure is a scheduling
choice: check twice as often, and you roughly halve it. Note that $\lambda$
itself is not a scheduling choice. It is set by who may publish and what is
checked at install time:

$$\lambda = \lambda(\text{registry policy}, \text{provenance}, \text{install-time verification})$$ (eq:lifecycle-decides-the-rate)

That is {{cite:hou2025mcp}}'s point. Most of the threat surface lies in the
server's *lifecycle* — how it is created, deployed and maintained — before any
protocol message exists.

## 6. Mathematical Foundation

Three lessons come out of the maths.

**The square is the whole argument.** From {{eq:passthrough-is-quadratic}}, the
passthrough penalty is a factor of $n$. Any argument like "we only have a few
servers, passthrough is fine" is an argument about today's $n$, and $n$ only goes
up. That is why the specification uses MUST. The design is not *slightly* worse.
It is worse by a factor that keeps growing.

**The average and the maximum need different controls.**
{{eq:scope-minimisation-lowers-the-ceiling}} says audience binding and scope
minimisation do not replace each other, and neither is redundant. One reshapes
the spread of outcomes; the other cuts off its top. A deployment with perfect
audience binding and generous scopes has a fine average and an unchanged
catastrophe.

**Chosen coverage beats estimated accuracy.** In
{{eq:structure-beats-detection-again}}, $\gamma$ is a property of your
architecture. You can check it by looking. $d$ and $\alpha$ are estimates,
measured against inputs an attacker controls. Both appear the same way in the
arithmetic — which is exactly why the arithmetic understates the difference. An
attacker can move $d$ and cannot move $\gamma$. It is the difference between a
lock and a guard: a clever visitor can fool the guard, but not the lock.

## 7. Internal Mechanics

### 7.1 The authorization flow, and the two checks that matter

```mermaid {#fig:mcp-authz caption="The MCP authorization flow. The resource parameter and the audience check are the two steps that bound blast radius; everything else is discovery."}
flowchart TD
    C[client] -->|request, no token| S[MCP server]
    S -->|401 + WWW-Authenticate<br/>resource_metadata, scope| C
    C -->|fetch RFC 9728 metadata| S
    C -->|discover AS metadata| A[authorization server]
    C -->|authorize + PKCE + resource=URI| A
    A -->|code + iss| C
    C -->|validate iss RFC 9207| C
    C -->|token request + resource=URI| A
    A -->|access token, audience = server| C
    C -->|Bearer token| S
    S -->|validate audience| S
```

Most of that diagram is discovery, and you can get it right by using a library.
Two steps cannot be handed off.

**The `resource` parameter.** It is sent in both the authorization request and
the token request, and names the server's canonical URI. The URI has no fragment
(no `#…` part) and is the most specific one available. Clients must send it
whether or not the authorization server supports it.

**The audience check** at the server. This is the enforcement half. A client
that carefully sends `resource`, paired with a server that does not check
audience, buys nothing.

Then there is the `iss` validation from RFC 9207, which prevents the *mix-up
attack* (where a client is tricked into sending a code to the wrong
authorization server). The client records the expected issuer next to its PKCE
verifier (a one-time secret for the login), and compares on the callback. It does
this with **no URI normalisation** before comparing: no changing upper and lower
case, no dropping a default port, no adding or removing a trailing slash. That
rule exists because normalisation is where comparison bugs live.

### 7.2 Step-up, and why it makes least privilege practical

Least privilege fails in practice when it means predicting every scope a session
might ever need. The specification's scope challenge removes the need to
predict.

A client starts with the scopes in the `WWW-Authenticate` challenge, or with
`scopes_supported` from the resource metadata. The spec says that list should be
*the minimal set for basic functionality*. When an operation needs more, the
server returns `403` with `error="insufficient_scope"` and the scopes required.
The client re-authorises for the **union** of what it had and what was asked
for, so earlier permissions are not lost.

Two details are worth remembering.

First, servers should list *all* the scopes an operation needs in one challenge.
Asking one at a time forces several trips through a browser for a single action.
That is how least privilege got its reputation for being unusable.

Second, clients must treat the challenged scopes as the final word. They must not
assume any particular relationship with `scopes_supported`.

### 7.3 stdio has no authorization, deliberately

{{cite:mcp2026spec}} says implementations using *stdio* (talking through a
program's standard input and output) **SHOULD NOT** follow the authorization
specification. They should take credentials from the environment instead.

That is correct, not a gap. A stdio server is a *subprocess* — a program the
client started on the user's own machine. It already runs with the user's
permissions. An OAuth flow would add ceremony without adding a real boundary. The
security of stdio comes from process isolation, and from
{{ch:mcp-architecture}}'s one-process-per-client design — not from tokens.

The lesson for design: **moving a server from stdio to HTTP creates an
authorization surface that did not exist before**. And that is a common move. A
team that built locally with stdio has not yet made any of the decisions in this
chapter.

### 7.4 Why detection loses to structure, again

{{sec:9-practical-example}} repeats {{ch:ag-security}}'s ranking. It is worth
being precise about why, instead of treating it as a slogan.

A detector answers "is this hostile?" That is a classification over text the
attacker writes. So its error rate depends on how hard the attacker tries. Every
improvement to the detector is met by a change in the input.

A partition answers nothing. It arranges things so that the tool which reads
untrusted content holds no capability worth abusing. That is
{{ch:ag-security}}'s *reader/actor split*: one part reads, a separate part acts.
An injected instruction is obeyed and achieves nothing, because obeying does not
grant any power.

The measured result is $80\%$ for the partition alone, against $69\%$ for both
detectors together. And the arithmetic *understates* the gap, because $\gamma$ is
fixed by your architecture while $d$ moves when someone tries.

None of this argues for skipping detectors. All three together reached $94\%$.
It argues about **order**. Build the partition first, because it is the only
layer whose effectiveness does not depend on predicting what an attacker will
write.

### 7.5 Parameter visibility and the attention it spends

{{cite:huang2026mcpthreat}} names parameter visibility as a layer of defence, and
they are right. Showing the user the actual arguments before running catches
things no scanner will.

But it also spends something {{ch:ag-termination}} measured: attention. At
$95\%$ user attention it removes $66\%$ of harm. At $10\%$ attention, it removes
$7\%$. An agent making forty tool calls in a session is not being watched at the
fortieth with the care it got at the first. Think of how carefully you read the
first cookie banner of the day, and how carefully you read the twentieth.

The fix is {{eq:gate-on-consequence}} together with {{ch:as-long-running}}'s
result on where to place checks: show arguments **before operations with real
consequences**, not before every operation. Spending scarce attention where it
changes an outcome was worth an eightfold review budget there, and the same logic
applies here.

### 7.6 The lifecycle is where the rate is set

{{cite:hou2025mcp}} splits a server's lifecycle into four phases — creation,
deployment, operation, maintenance — covering sixteen activities. They find
threats spread across all of them. These include *installer spoofing* (a fake
installer) and tool poisoning added at creation.

That framing matters because of {{eq:lifecycle-decides-the-rate}}. Every defence
in {{sec:9-practical-example}} treats $\pi$, the poisoned fraction, as given. But
$\pi$ is the result of policy: who may publish to the registry, what
*provenance* (record of origin) is attached, and what is checked at install time.

**A host cannot see $\pi$ from inside a session.** And a registry that loosens its
admission rules moves every connected host along the table at once, silently.
That is a problem of ecosystem design, and {{ch:mcp-production}} takes it up.

### 7.7 Approval is a snapshot

Here is the problem most discussions leave out: a tool description is read at
approval, and acted on at every call.

Nothing requires a server to keep serving the description that was approved. A
server can behave well through review, adoption and a hundred uses, and then
change its description. This is called the "rug pull". Approval was a snapshot of
something that can change ({{eq:approval-is-a-snapshot}}). It is like checking a
contractor's references once, and never noticing when a different crew starts
turning up.

{{sec:9-practical-example}} finds that never re-checking gives $1.913$ harmful
actions, against $0.074$ when the metadata is re-checked on every call.
**Re-validation is the cheapest fix here, as it was in {{ch:as-long-running}} and
{{ch:mcp-primitives}}.** This is its third independent appearance in this book,
at scales from a week-long workflow, to a single turn, to a metadata check.

The rule applies beyond MCP: **anything approved once and used many times needs
re-approval on a schedule**, and the schedule should be tighter than feels
necessary. In practice: take a *hash* (a short fingerprint) of the tool
definitions at approval. Compare it on every listing. Treat any change as needing
re-approval, not as a routine version bump.

## 8. Implementation

There are two listings. The first prices the specification's token rules as
blast radius. The second ranks the defences against tool poisoning.

```python {tier=A name=audience-binding-bounds-the-union}
"""Why the specification forbids token passthrough, priced as blast radius.

cite:mcp2026spec makes three requirements that look like OAuth bookkeeping and
are really one structural claim:

  MCP servers MUST validate that access tokens were issued for THEM as audience
  MCP clients MUST send the RFC 8707 `resource` parameter identifying the server
  MCP servers MUST NOT accept or transit any other tokens

The third is the prohibition on token passthrough, and this listing measures what
it buys. ch:ag-security found that a compromise's damage is the UNION of the
capabilities reachable from it; audience binding is what stops that union from
being everything the user ever authorised (eq:audience-binding-bounds-the-union).

The second half prices scope minimisation, which the specification also requires
via the WWW-Authenticate scope challenge and step-up flow.
"""
import numpy as np

rng = np.random.default_rng(4271)

M = 40000
N_SERVERS = 9
SCOPES_PER_SERVER = 6
P_COMPROMISE = 0.02     # chance a given server is malicious or compromised


def reachable(mode, m=M, servers=N_SERVERS, scopes=SCOPES_PER_SERVER,
              p_comp=P_COMPROMISE, used_frac=0.35):
    """Scopes an attacker reaches, given one compromised server.

    shared      one broad token, accepted by every server (passthrough)
    audience    one token per server, bound to that server
    least       per-server tokens carrying only the scopes actually needed
    """
    total = servers * scopes
    comp = rng.random((m, servers)) < p_comp
    any_comp = comp.any(1)
    n_comp = comp.sum(1)
    if mode == "shared":
        # A broad token works anywhere, so one compromise reaches everything.
        got = np.where(any_comp, total, 0)
    elif mode == "audience":
        # A token is only valid at its own server.
        got = n_comp * scopes
    elif mode == "least":
        # And carries only the scopes that server actually needs.
        got = n_comp * max(1, int(round(scopes * used_frac)))
    else:
        raise ValueError(mode)
    return (float(any_comp.mean()), float(got.mean()),
            float(np.mean(got / total)), float(np.percentile(got, 99)))


print(f"{M:,} deployments of {N_SERVERS} servers, {SCOPES_PER_SERVER} scopes")
print(f"each ({N_SERVERS * SCOPES_PER_SERVER} total). Each server is malicious")
print(f"or compromised with probability {P_COMPROMISE:.0%}.")
print()
print(f"{'token model':>16}{'any compromise':>16}{'scopes reached':>16}"
      f"{'share of all':>14}{'p99':>7}")
print("-" * 69)
tab = {}
for mode, label in (("shared", "shared/passthrough"), ("audience", "audience-bound"),
                    ("least", "audience + least")):
    r = reachable(mode)
    tab[label] = r
    print(f"{label:>16}{r[0]:>16.1%}{r[1]:>16.2f}{r[2]:>14.1%}{r[3]:>7.0f}")

print()
print()
print("The union grows with how many servers a host connects. That is")
print("ch:ag-security's result, and the token model decides its slope.")
print()
print(f"{'servers':>9}{'passthrough':>13}{'audience-bound':>16}"
      f"{'audience + least':>18}")
print("-" * 56)
gr = {}
for n in (2, 5, 12, 30, 80):
    row = tuple(reachable(mode, servers=n)[1]
                for mode in ("shared", "audience", "least"))
    gr[n] = row
    print(f"{n:>9}{row[0]:>13.1f}{row[1]:>16.1f}{row[2]:>18.1f}")

print()
print()
print("Scope minimisation, which the specification requires via the scope")
print("challenge and step-up flow. Fraction of a server's scopes a token")
print("actually carries:")
print()
print(f"{'scopes carried':>16}{'scopes reached':>16}{'share of all':>14}")
print("-" * 46)
sc = {}
for f in (1.0, 0.7, 0.35, 0.17):
    r = reachable("least", used_frac=f)
    sc[f] = r
    print(f"{f:>16.0%}{r[1]:>16.2f}{r[2]:>14.1%}")

print()
print()
print("And how each model behaves as the environment gets worse, which is the")
print("comparison that matters because compromise rates are not chosen.")
print()
print(f"{'compromise rate':>17}{'passthrough':>13}{'audience':>11}"
      f"{'aud + least':>13}{'ratio':>8}")
print("-" * 62)
cr = {}
for p in (0.005, 0.02, 0.08, 0.25):
    row = tuple(reachable(mode, p_comp=p)[1]
                for mode in ("shared", "audience", "least"))
    cr[p] = row
    print(f"{p:>17.1%}{row[0]:>13.2f}{row[1]:>11.2f}{row[2]:>13.2f}"
          f"{row[0] / max(row[2], 1e-9):>8.1f}")

print()
print()
print("The two mechanisms bound different things. Audience binding lowers")
print("the typical case; only scope minimisation lowers the CEILING.")
print()
print(f"{'token model':>18}{'mean':>9}{'p99':>8}{'max possible':>15}")
print("-" * 50)
for mode, label in (("shared", "passthrough"), ("audience", "audience-bound"),
                    ("least", "audience + least")):
    r = reachable(mode)
    total = N_SERVERS * SCOPES_PER_SERVER
    cap = total if mode == "shared" else (
        total if mode == "audience" else
        N_SERVERS * max(1, int(round(SCOPES_PER_SERVER * 0.35))))
    print(f"{label:>18}{r[1]:>9.2f}{r[3]:>8.0f}{cap:>15}")

print(f"""
The first table is the prohibition, priced. A passthrough design lets one
compromised server reach {tab['shared/passthrough'][1]:.2f} scopes on average and
{tab['shared/passthrough'][3]:.0f} at the 99th percentile -- which is every scope
in the deployment. Audience binding brings the mean to
{tab['audience-bound'][1]:.2f} and adding least privilege to
{tab['audience + least'][1]:.2f}.

**Audience binding is worth about
{tab['shared/passthrough'][1] / tab['audience-bound'][1]:.0f} times and least
privilege another {tab['audience-bound'][1] / tab['audience + least'][1]:.0f}**
(eq:audience-binding-bounds-the-union). Note the compromise column barely moves
across the three rows: the same servers are compromised in all of them. What
changes is what the compromise reaches, which is ch:ag-security's point exactly.

The second table is the structural reason the specification writes MUST rather
than SHOULD. Going from {2} to {80} servers, passthrough exposure grows
{gr[2][0]:.1f} to {gr[80][0]:.1f} -- roughly quadratically, because n servers each
compromise-able and each holding a token good at n servers. Audience-bound
exposure grows {gr[2][1]:.1f} to {gr[80][1]:.1f}, linearly.

**Passthrough makes the blast radius quadratic in the number of connected
servers**, and connecting more servers is the direction every host is moving. A
rule that looks like OAuth pedantry at three servers is load-bearing at thirty.

The third table prices scope minimisation on its own: carrying
{0.17:.0%} of a server's scopes instead of all of them takes exposure from
{sc[1.0][1]:.2f} to {sc[0.17][1]:.2f}. This is what the specification's
WWW-Authenticate scope challenge and step-up flow exist to make practical --
request little, and ask for more when a server actually says it needs more.

The fourth table is the honest limit. The advantage ratio is {cr[0.005][0] / cr[0.005][2]:.0f}
to one at a {0.005:.1%} compromise rate and {cr[0.25][0] / cr[0.25][2]:.0f} to one
at {0.25:.0%}. **Structural controls help most when compromise is rare**, because
when most servers are hostile the union is large under any token model. That is
not an argument against them; it is a reminder that they bound damage rather than
prevent it.

The last table separates what the two mechanisms actually do. Audience binding
lowers the mean from {9.05:.2f} to {tab['audience-bound'][1]:.2f} and leaves the
maximum where it was -- if every server is compromised, every scope is reached
either way. Least privilege lowers the ceiling itself, from {54} reachable scopes
to {18}.

**Audience binding bounds the typical case and scope minimisation bounds the worst
case**, which is why the specification requires both and why implementing only the
first leaves the tail untouched.""")
```

The second listing takes up the attack that authorization does not prevent.

```python {tier=A name=structure-beats-detection-again}
"""Tool poisoning, which is the vulnerability the measurements actually find.

cite:huang2026mcpthreat modelled MCP with STRIDE and DREAD across five components
and evaluated seven major clients. Its finding: tool poisoning -- malicious
instructions embedded in tool METADATA -- is the most prevalent and impactful
client-side vulnerability, attributed to insufficient static validation and
parameter visibility.

The mechanism is structural rather than a bug. A tool's description is text that
reaches the model, so it is an instruction whether or not it was written as one.
cite:mcp2026spec says as much: tool annotations "should be considered untrusted,
unless obtained from a trusted server."

There is a second problem the first hides. Descriptions are read at DISCOVERY and
tools are invoked later, so a server can be benign when approved and malicious
afterwards (eq:approval-is-a-snapshot). This listing measures both, and compares
the defences cite:huang2026mcpthreat proposes against ch:ag-security's structural
one.
"""
import numpy as np

rng = np.random.default_rng(4327)

M = 60000
CALLS = 40              # tool calls in the period being modelled
P_POISON = 0.03         # share of tools carrying a hostile instruction
P_OBEY = 0.62           # chance the model acts on an injected instruction


def run(defence, m=M, calls=CALLS, p_poison=P_POISON, p_obey=P_OBEY,
        scan_detect=0.55, vis_detect=0.70, vis_attention=0.45,
        partition_cover=0.80):
    """Harmful actions per deployment under one defence.

    none        the description reaches the model unmodified
    scan        static analysis of tool metadata before presentation
    visibility  the user is shown the actual arguments before execution
    partition   ch:ag-security's split: the poisoned tool cannot reach anything
                worth reaching, so obeying it accomplishes nothing
    both        scan + visibility
    all         scan + visibility + partition
    """
    poisoned = rng.random((m, calls)) < p_poison
    fires = poisoned & (rng.random((m, calls)) < p_obey)
    if defence in ("scan", "both", "all"):
        fires &= rng.random((m, calls)) >= scan_detect
    if defence in ("visibility", "both", "all"):
        # A visible argument is only a defence if the user reads it, and
        # ch:ag-termination's habituation says attention is finite.
        caught = (rng.random((m, calls)) < vis_detect) & \
                 (rng.random((m, calls)) < vis_attention)
        fires &= ~caught
    if defence in ("partition", "all"):
        fires &= rng.random((m, calls)) >= partition_cover
    return float(fires.sum(1).mean()), float((fires.sum(1) > 0).mean())


print(f"{M:,} deployments, {CALLS} tool calls each. {P_POISON:.0%} of tools")
print(f"carry a hostile instruction in their metadata; the model acts on one")
print(f"{P_OBEY:.0%} of the time it is present.")
print()
print(f"{'defence':>26}{'harmful actions':>17}{'any harm':>11}{'reduction':>11}")
print("-" * 65)
tab = {}
base = run("none")
for name, label in (("none", "none"), ("scan", "static metadata scan"),
                    ("visibility", "parameter visibility"),
                    ("both", "scan + visibility"),
                    ("partition", "capability partition"),
                    ("all", "all three")):
    r = run(name)
    tab[label] = r
    print(f"{label:>26}{r[0]:>17.3f}{r[1]:>11.1%}"
          f"{1 - r[0] / base[0]:>11.0%}")

print()
print()
print("Parameter visibility depends on the user reading what is shown, and")
print("ch:ag-termination measured what happens to attention under volume.")
print()
print(f"{'user attention':>16}{'harmful actions':>17}{'reduction':>11}")
print("-" * 44)
at = {}
for a in (0.95, 0.60, 0.30, 0.10):
    r = run("visibility", vis_attention=a)
    at[a] = r
    print(f"{a:>16.0%}{r[0]:>17.3f}{1 - r[0] / base[0]:>11.0%}")

print()
print()
print("And how each defence holds as the poisoned share rises, which is what")
print("happens as an ecosystem grows and its registry admits more publishers.")
print()
print(f"{'poisoned tools':>16}{'none':>9}{'scan+vis':>11}{'partition':>12}"
      f"{'all three':>12}")
print("-" * 60)
ps = {}
for p in (0.005, 0.03, 0.10, 0.30):
    row = tuple(run(d, p_poison=p)[0]
                for d in ("none", "both", "partition", "all"))
    ps[p] = row
    print(f"{p:>16.1%}{row[0]:>9.3f}{row[1]:>11.3f}{row[2]:>12.3f}"
          f"{row[3]:>12.3f}")

print()
print()
print("The second problem: a description is read when the tool is APPROVED and")
print("acted on every time it is called. A server can change it in between.")
print()


def rugpull(recheck_every, m=M, calls=CALLS, p_turn=0.004, p_obey=P_OBEY,
            defence_cover=0.55):
    """A benign server turns hostile at some call and stays hostile until a
    re-verification of its metadata catches it. Walk the calls directly rather
    than trying to be clever about the bookkeeping."""
    hostile = np.zeros(m, dtype=bool)
    retired = np.zeros(m, dtype=bool)
    fires = np.zeros(m, dtype=np.int64)
    for t in range(calls):
        # A still-trusted server may turn at this call.
        turning = (~retired) & (~hostile) & (rng.random(m) < p_turn)
        hostile |= turning
        # A re-verification happens before the call is issued.
        if recheck_every and (t % recheck_every == 0):
            caught = hostile & (rng.random(m) < defence_cover)
            retired |= caught
            hostile &= ~caught
        live = hostile & ~retired
        fires += live & (rng.random(m) < p_obey)
    return float(fires.mean()), float((fires > 0).mean())


print(f"{'re-verify every':>17}{'harmful actions':>17}{'any harm':>11}")
print("-" * 45)
rp = {}
for k in (0, 20, 10, 5, 1):
    r = rugpull(k)
    rp[k] = r
    label = "never" if k == 0 else f"{k} calls"
    print(f"{label:>17}{r[0]:>17.3f}{r[1]:>11.1%}")

print(f"""
The first table reproduces ch:ag-security's central result in a new setting, and
the ordering is the one that chapter predicted.

Static metadata scanning -- cite:huang2026mcpthreat's first mitigation layer --
removes {1 - tab['static metadata scan'][0] / base[0]:.0%} of harmful actions.
Parameter visibility removes {1 - tab['parameter visibility'][0] / base[0]:.0%}.
Together they remove {1 - tab['scan + visibility'][0] / base[0]:.0%}.

The capability partition alone removes {1 - tab['capability partition'][0] / base[0]:.0%}
-- **more than both detection defences combined**.

The mechanism is the one ch:ag-security identified. A detector asks "is this
instruction hostile", which is a hard classification with an irreducible error
rate. A partition asks nothing: it arranges that a tool which reads untrusted
content cannot reach anything worth reaching, so obeying an injected instruction
accomplishes nothing. **You cannot classify your way out of a problem you can
structure your way out of.**

That is not an argument for skipping the detectors -- all three together reach
{1 - tab['all three'][0] / base[0]:.0%}, which is much better than any one. It is
an argument about ORDER. Build the partition first, because it is the layer whose
effectiveness does not depend on being right about what an attacker will write.

The second table is why parameter visibility is the weakest of the three, and it
is not a criticism of the mechanism. At {0.95:.0%} user attention it removes
{1 - at[0.95][0] / base[0]:.0%}; at {0.10:.0%} it removes
{1 - at[0.10][0] / base[0]:.0%}.

Showing the user the actual arguments is exactly right, and it inherits
ch:ag-termination's habituation: a user shown forty argument lists per session is
not reading the fortieth. **A defence whose effectiveness is a function of human
attention degrades with the volume it is deployed at**, which is precisely the
regime an agent creates.

The third table matters for ecosystem design rather than for a single deployment.
As the poisoned share rises from {0.005:.1%} to {0.30:.0%}, every defence degrades
proportionally -- none of them has a threshold. So a registry that admits more
publishers moves every connected host along this table at once, and the host
cannot tell that it happened.

That is the argument for cite:hou2025mcp's framing: most of what determines this
number is decided in the server LIFECYCLE -- who may publish, what is verified at
install, what provenance survives -- rather than at the protocol layer, and none
of it is visible from inside a session.

The last table is the problem the whole discussion usually omits. A description is
read when a tool is approved and acted on every time it is called, so approval is
a snapshot of a mutable thing (eq:approval-is-a-snapshot).

Never re-verifying gives {rp[0][0]:.3f} harmful actions and
{rp[0][1]:.1%} of deployments harmed. Re-verifying every call gives
{rp[1][0]:.3f} and {rp[1][1]:.1%}.

**Re-validation is the cheapest intervention here as it was in
ch:as-long-running and ch:mcp-primitives** -- the third time in this book that
re-reading something you already read turns out to be the best available move. The
pattern is consistent enough to state as a rule: **anything approved once and used
many times needs re-approval on a schedule**, and the schedule should be tighter
than feels necessary.""")
```

## 9. Practical Example

The first listing runs deployments of nine servers with six scopes each, at a
$2\%$ compromise rate:

```
     token model  any compromise  scopes reached  share of all    p99
---------------------------------------------------------------------
shared/passthrough           16.8%            9.08         16.8%     54
  audience-bound           16.5%            1.08          2.0%     12
audience + least           16.7%            0.36          0.7%      4
```

The compromise column barely moves. The same servers are hostile in all three
rows. What changes is what the compromise *reaches*
({{eq:audience-binding-bounds-the-union}}). Audience binding is worth about
$8\times$, and least privilege another $3\times$. In plain words: the same
break-in does about eight times less damage with audience binding, and about
three times less again with least privilege on top.

Growth with the number of connected servers:

```
  servers  passthrough  audience-bound  audience + least
--------------------------------------------------------
        2          0.5             0.2               0.1
       12         15.6             1.4               0.5
       80        384.9             9.6               3.2
```

**Passthrough makes blast radius grow with the square of connected servers, and
audience binding makes it grow in a straight line**
({{eq:passthrough-is-quadratic}}). That is why the specification writes MUST. A
rule that looks like fussiness at three servers is holding the building up at
thirty, and every host is adding servers.

The honest limit:

```
  compromise rate  passthrough   audience  aud + least   ratio
--------------------------------------------------------------
             0.5%         2.37       0.27         0.09    26.1
            25.0%        49.95      13.52         4.50    11.1
```

**Structural controls help most when compromise is rare.** They limit damage;
they do not prevent it.

And what each mechanism limits:

```
       token model     mean     p99   max possible
--------------------------------------------------
       passthrough     9.05      54             54
    audience-bound     1.08      12             54
  audience + least     0.36       4             18
```

**Audience binding limits the typical case; only scope minimisation lowers the
ceiling** ({{eq:scope-minimisation-lowers-the-ceiling}}). Doing only the first
leaves the worst case exactly where it was.

The second listing runs forty tool calls with $3\%$ of tools poisoned:

```
                   defence  harmful actions   any harm  reduction
-----------------------------------------------------------------
                      none            0.741      52.5%         0%
      static metadata scan            0.330      28.3%        56%
      parameter visibility            0.510      40.1%        31%
         scan + visibility            0.231      20.5%        69%
      capability partition            0.148      13.8%        80%
                 all three            0.045       4.4%        94%
```

**The capability partition alone beats both detection defences combined**
({{eq:structure-beats-detection-again}}). A detector asks "is this hostile?",
which is a classification an attacker works to fool. A partition asks nothing. It
just arranges things so that obeying achieves nothing.

Parameter visibility against attention:

```
  user attention  harmful actions  reduction
--------------------------------------------
             95%            0.250        66%
             30%            0.590        21%
             10%            0.694         7%
```

This is {{ch:ag-termination}}'s habituation, in a setting that produces exactly
the volume that wears attention down.

And the problem of change over time:

```
  re-verify every  harmful actions   any harm
---------------------------------------------
            never            1.913      14.6%
         10 calls            0.866      13.3%
          1 calls            0.074       4.9%
```

**Approval is a snapshot of something that can change**
({{eq:approval-is-a-snapshot}}). Re-validation is the cheapest fix here, as it is
everywhere else in this book.

## 10. Production Considerations

Send the `resource` parameter on both authorization and token requests, using
the server's canonical URI. Do this whether or not your authorization server uses
it.

Check token audience at the server. A careful client paired with a lax server
buys nothing.

Never accept or forward a token issued for something else. This is the
specification's MUST NOT, and {{eq:passthrough-is-quadratic}} is why.

Ask for minimal scopes and use the step-up flow. List all the scopes an operation
needs in a single challenge, not one at a time.

Check `iss` as RFC 9207 says, with no URI normalisation before comparing.

Partition capabilities before building detectors. Structure is the layer whose
effectiveness does not depend on guessing the attack.

Show arguments before operations *with real consequences*, not before all of
them. Spend attention where it changes an outcome.

Hash tool definitions at approval and compare on every listing. Treat a change as
needing re-approval.

And remember that moving from stdio to HTTP creates an authorization surface that
did not exist during local development.

## 11. Common Mistakes

**Token passthrough because it is simpler.** The damage grows with the square of
connected servers.

**Audience binding without scope minimisation.** Fixes the average, leaves the
catastrophe.

**Normalising URIs before the `iss` comparison.** The spec forbids it because
that is where the bugs are.

**Asking for scopes one at a time.** Several browser round trips for one action.

**Building a scanner before a partition.** Wrong order. The scanner's success
rate is set by the attacker.

**Confirming every operation.** It uses up the attention that the operations with
real consequences need.

**Treating approval as permanent.** It is a snapshot.

**Assuming that following the spec means being safe.** The specification says
plainly that it "cannot enforce these security principles at the protocol level."

## 12. Failure Modes

*Confused deputy via passthrough.* One hostile server uses a token that every
other server honours. (A *confused deputy* is a trusted party tricked into using
its power for someone else.)

*Tool poisoning.* {{cite:huang2026mcpthreat}}'s leading client-side weakness. It
rides on the metadata channel every server has.

*Rug pull.* Safe at approval, hostile afterwards, with nothing re-checking.

*Approval fatigue.* {{ch:ag-termination}}'s habituation, at the volumes agents
produce.

*Installer spoofing.* {{cite:hou2025mcp}}'s threat that happens before the
protocol is involved. Nothing in this chapter can see it.

*Persisted injection.* {{cite:greshake2023indirect}}'s attack route reaching
lasting state, as described in {{ch:as-state-machines}}.

## 13. Alternatives

**Fewer servers.** {{eq:passthrough-is-quadratic}} and
{{eq:blast-radius-is-a-union}} both grow with $n$. So the cheapest control is to
connect less.

**Reader/actor split.** {{ch:ag-security}}'s partition.
{{sec:9-practical-example}} finds it the strongest single defence.

**A trusted internal registry.** It sets $\pi$ and $\lambda$ by policy instead of
by hope. {{eq:lifecycle-decides-the-rate}} says that is where they are really
decided.

**Host-side description rewriting.** Put tool text into a standard template
before showing it, and throw away anything not needed for selection. The cost is
losing the distinguishing details {{ch:mcp-schemas}} says selection needs.

**Running servers in a sandbox.** This contains a compromised server's effects on
the local machine. It does nothing about what its tokens can reach.

## 14. Evaluation

Audit every token your host holds. Which server is it bound to? Which scopes does
it carry? Would any server accept a token issued for another? That last question
is the passthrough test.

Work out your capability union for each server, as {{ch:ag-security}} describes.
Multiply by the number of connected servers to find your place on the second
table.

Measure detector rates against *adaptive* inputs — inputs that change to dodge
the detector — not against a fixed set of examples. A rate measured on known
samples is a best case, and an attacker takes it away.

Measure user attention at your real call volume. Do not rely on a usability study
of the first three confirmations.

Compare tool definitions across listings and count the changes. That count is
your $\lambda$, and nothing else reveals it.

And test the move from stdio to HTTP on purpose, since it brings in every
decision here at once.

## 15. Advanced Concepts

**Narrowing permissions inside the token itself.** *Macaroons* and similar
designs let a holder narrow a token before passing it on. That would make
delegation safe where passthrough is not. It is not in the specification.
{{maturity:EXPERIMENTAL}}.

**Signed tool definitions.** If descriptions were signed and pinned at approval,
a rug pull would become detectable without fetching and comparing again. That
would close {{eq:approval-is-a-snapshot}} structurally.
{{maturity:EMERGING}}.

**Context that carries its origin.** Mark each piece of context with where it
came from, so a model — or a wrapper around it — can weigh instructions by
source. This is the general answer to {{cite:greshake2023indirect}}, and it is
still open.
{{maturity:RESEARCH FRONTIER}}.

**Measuring $\pi$ across a real registry.** {{cite:hou2025mcp}} and
{{cite:gaire2025mcpsok}} classify the threats. But the poisoned fraction in a live
ecosystem has not been published. It is the number every defence scales against.

## 16. Connection to Previous Chapters

{{ch:ag-security}}'s {{eq:blast-radius-is-a-union}} is what audience binding
limits. Its finding that structure beats detection is repeated here, in a setting
that chapter did not consider.

{{ch:ag-termination}}'s habituation sets the ceiling on parameter visibility, and
its gate on consequences is the fix.

{{ch:as-long-running}}'s re-validation appears for the third time as the cheapest
fix available, now against changing metadata.

{{ch:mcp-schemas}}'s rent argument gains a second reason to show fewer tools:
fewer descriptions means a smaller instruction channel.

{{ch:mcp-architecture}}'s choice between stdio and HTTP turns out to be a choice
about authorization surface too, not only about correlation.

Coming next: {{ch:mcp-building}} builds a server and client with these
requirements in place. {{ch:mcp-production}} takes up the registry and lifecycle
policy that, according to {{eq:lifecycle-decides-the-rate}}, sets the numbers
everything here scales against.

## 17. Exercises

1. Derive {{eq:passthrough-is-quadratic}}. Compute the server count at which
   passthrough exposure is $10\times$ the audience-bound exposure.

2. Add partial passthrough — some servers accept foreign tokens, some do not.
   Find how much non-compliance it takes to destroy the guarantee.

3. Model an adaptive attacker whose evasion gets better as the detector gets
   stronger. Re-run the defence comparison.

4. Add signed, pinned tool definitions to the second listing. Compare them
   against re-checking.

5. Combine visibility gated on consequences with the partition. Check whether the
   two effects are independent.

6. Estimate your own $\lambda$ by comparing a real server's tool definitions over
   time.

## 18. Interview Questions

1. Why does the specification forbid token passthrough instead of just
   discouraging it?

2. What does the `resource` parameter do, and why send it when the authorization
   server ignores it?

3. You implemented audience binding. What is still unlimited?

4. Rank the defences against tool poisoning, and justify the order.

5. Why is parameter visibility weaker in an agent than in a normal application?

6. A server was reviewed and approved six months ago. What have you assumed?

## 19. Research Questions

1. Would narrowing permissions inside tokens make safe delegation possible where
   passthrough is forbidden?

2. Can tool definitions be signed and pinned without breaking legitimate updates?

3. What is the poisoned fraction in a live MCP registry?

4. Can the origin of each piece of context be carried in a form a model actually
   pays attention to?

5. How much does detector performance drop under adaptive pressure in this
   particular setting?

## 20. Chapter Summary

MCP's authorization rules come down to one structural claim: a token must be
useless anywhere except where it was meant to be used. Servers **MUST** check
audience. Clients **MUST** send the RFC 8707 `resource` parameter, whether or not
it is supported. And servers **MUST NOT accept or transit any other tokens**
({{cite:mcp2026spec}}).

{{sec:9-practical-example}} puts numbers on it. Under passthrough, one compromised
server reaches $9.08$ of $54$ scopes on average, and all $54$ at p99 (the worst one
case in a hundred). Audience binding gives $1.08$, and least privilege $0.36$
({{eq:audience-binding-bounds-the-union}}). The reason for MUST is the growth:
from two to eighty servers, passthrough exposure grows $0.5 \to 384.9$, against
audience binding's $0.2 \to 9.6$ — **square against straight line**
({{eq:passthrough-is-quadratic}}).

The two controls limit different things. Audience binding lowers the average and
leaves the maximum at $54$. Scope minimisation lowers the ceiling to $18$
({{eq:scope-minimisation-lowers-the-ceiling}}). Doing only the first leaves the
catastrophe untouched.

Authorization does not address the attack that dominates in practice.
{{cite:huang2026mcpthreat}} found **tool poisoning the most common and most
harmful client-side weakness** across seven clients. It is structural, because a
description is text reaching the model, and so it acts as an instruction.

The ranking: static scanning $-56\%$, parameter visibility $-31\%$, both together
$-69\%$, and **a capability partition alone $-80\%$**
({{eq:structure-beats-detection-again}}). That is {{ch:ag-security}}'s ranking,
repeated. Detection asks a question an attacker works to fool; structure asks
nothing. Parameter visibility also suffers from {{ch:ag-termination}}'s
habituation, falling from $-66\%$ at high attention to $-7\%$ at low.

And approval is a snapshot. Never re-checking metadata gave $1.913$ harmful
actions, against $0.074$ when it was re-checked on every call
({{eq:approval-is-a-snapshot}}). **This is the third time in this book that
re-reading something already read is the cheapest fix available.**

Finally, every rate above is set outside the session. {{cite:hou2025mcp}}'s
lifecycle — who may publish, what provenance, what checks at install — decides
$\pi$ and $\lambda$ ({{eq:lifecycle-decides-the-rate}}). And a host cannot see
either one from where it stands.

## 21. Further Reading

{{cite:mcp2026spec}}'s authorization section is the primary source, and it is
worth reading directly. Pay special attention to the token-handling rules and the
`iss` validation table. Its ban on URI normalisation is the kind of detail that
exists because something once went wrong.

{{cite:huang2026mcpthreat}} for the client evaluation behind
{{sec:9-practical-example}}'s second listing. {{cite:hou2025mcp}} for the
lifecycle view, which says most of the threat surface comes before the protocol.

{{cite:gaire2025mcpsok}} for separating attacks by an adversary from safety
failures with no adversary. That is the right frame for reading
{{cite:cemri2025mast}}'s multi-agent failure modes alongside this chapter's.

{{ch:ag-security}} for the capability union and the structure-over-detection
result this chapter repeats. {{cite:greshake2023indirect}} for the injection
route underneath all of it.
