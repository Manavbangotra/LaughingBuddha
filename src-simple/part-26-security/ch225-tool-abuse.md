---
id: sec-tool-abuse
number: 225
part: XXVI
tier: full
status: draft
requires: [attack-surface-is-sources-times-sinks, only-capability-limits-bound-the-damage,
           delegation-moves-the-check, rollback-restores-code-not-state]
provides: [agent-authority-exceeds-requester-authority, a-sandbox-without-scoped-credentials-moves-nothing,
           tool-damage-composes-superadditively, approval-must-sit-at-the-outcome-not-the-call]
citations: [debenedetti2024agentdojo, beurerkellner2025patterns, cemri2025mast, hou2025mcp]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Compute an agent's *excess authority*. This is how much more the agent can reach than the
  person who asked it to do something (the *requester*). You will also find where that extra
  reach is concentrated.
- Tell apart the two things that limit an agent. A *sandbox* limits what code can reach. A
  *scoped credential* limits what a login key is allowed to do. You will explain why neither one
  can stand in for the other.
- Explain why a credential the agent can read is a credential the attacker also has.
- Show that the damage tools can do *composes superadditively*. That means two tools used
  together can do more harm than their separate harms added up. You will also show that the
  number of tool combinations grows much faster than anyone's ability to review them.
- Sort actions by *reversibility* (how far you can undo them) and find where the permanent
  damage really sits.
- Design an approval gate that checks the *outcome* of what the agent does, not each single
  tool call.

## 2. Why This Matters

An agent is a *confused deputy* by its very design. A confused deputy is a program that acts for
someone else but uses its own, bigger powers to do it. The agent runs with a *service credential*
— one shared login key — set up to cover the combined needs of every possible user. Each
person
who asks it for something is entitled to only a slice of that. In the system modelled here,
**99.96%** of the records the agent can reach lie outside what the median requester is allowed
to see ({{eq:agent-authority-exceeds-requester-authority}}). If you weight each record by how
much harm its leak would cause, **99.3%** of that extra reach is one class alone: records
belonging to other customers (the *cross-tenant* class). In plain words: almost everything the
agent can touch is something the person asking should never see.

The usual first reaction is "put it in a sandbox". That fixes a different problem. A sandbox
takes away filesystem access, outbound network, starting new programs, and reading environment
settings. It does not take away **using an injected credential** or **calling a tool the agent
has**. Both are still available 100% of the time
({{eq:a-sandbox-without-scoped-credentials-moves-nothing}}). That is because both are things
the agent is *supposed* to do, from inside the box.

The second half of the chapter is about combining tools. `search + email` together are worth
**14.0** units of damage, while the two parts added up give only **3.0**.
`search + exec + webhook` is **24.0**, against **8.5** for the parts
({{eq:tool-damage-composes-superadditively}}). Across six combinations, the extra damage that
comes only from combining is **58.0**, compared with **22.0** for all the tools added up on
their own. In plain words: the combinations are more dangerous than the tools themselves.

And reviews cannot keep up. With 20 tools there are **190** pairs, **1,140** triples and
**1,048,555** possible groups of two or more, and people review tools one at a time. Asking a
human to approve every call means **20,640** requests a day. Approving by *outcome class* (the
kind of effect an action has) covers **94%** of the combinations with only **410** requests a
day ({{eq:approval-must-sit-at-the-outcome-not-the-call}}).

## 3. Prerequisites

{{eq:attack-surface-is-sources-times-sinks}} from {{ch:sec-threat-model}} counted the paths an
attack can take. This chapter puts a price on what sits at the end of those paths. It finds
that the prices do not simply add up.

{{eq:only-capability-limits-bound-the-damage}} from the same chapter is the control that
actually works: limit what the system *can* do. {{sec:9-practical-example}} shows that there
are two separate capability axes. One is *code reach* (what running code can touch). The other
is *credential scope* (what the login key allows). Teams often mix them up.

{{eq:delegation-moves-the-check}} from {{ch:sd-apis-auth}} is the fix for the authority axis.
*Delegation* means the agent acts with the requester's own permissions instead of its own. Here
it is priced against the other options.

{{eq:rollback-restores-code-not-state}} from {{ch:ops-deployment}} comes back as the result
about reversibility. Reads cannot be unread, and reads are exactly the actions usually labelled
safe.

{{cite:hou2025mcp}}'s threat analysis of the tool-integration layer is the background for what
"a tool the agent has" means. It covers a protocol that lets new tools be added while the
system is running.

## 4. Intuitive Explanation

There is a very old security bug called the *confused deputy*. A program with more authority
than its caller does something on the caller's behalf. It uses its own authority, not the
caller's. So the caller ends up doing something they were not allowed to do.

Think of a hotel receptionist with a master key. A guest says "please open room 214 for me".
The receptionist opens it with the master key, without checking it is the guest's room. The
guest has used the receptionist's power, not their own.

An AI agent is a confused deputy by design. It cannot ask each user for their login details for
every back-end system. So it is given a *service account* — one account that belongs to the
agent itself. That account is set up for the *union* (the combined total) of everything any
user might need. Every request then runs with that whole union.

Count it. The service credential reaches 31 million records. The median requester is allowed to
see their own records, some of their team's, and a fraction of their *tenant's*. (A tenant is
one customer organisation sharing the system.) That is a small slice. 99.96% of what the agent
can reach is outside what the requester is allowed to see.

Weight it by damage and it is even starker. 99.3% of the weighted extra reach is the "all
tenants' records" class. No single user is ever allowed to see that class. The service account
reaches it because it serves all of them.

That is not a setup mistake that an audit will catch. It is simply what a service account is.

The fix on this axis is {{ch:sd-apis-auth}}'s delegation result: pass along the requester's
authority, not the deputy's. Giving each tenant its own service account cuts the weighted
extra reach from 125 million to 974 thousand. It costs about 5% of engineering effort. It
closes the path between tenants but leaves the path inside a tenant open. Per-user *delegated
tokens* (login keys that carry one user's own permissions) bring it down to zero for about 22%.

Now the other reflex, which is sandboxing. This is where the chapter's sharpest point sits.

A sandbox is an excellent control. It blocks filesystem access outside a working folder,
outbound network, starting new processes, and reading environment settings. If your agent
writes and runs code, you want one.

Now look at what it does not remove. **Using an injected credential**: available 100% of the
time. Does the sandbox remove it? No. **Calling a tool the agent has**: 100%. Does the sandbox
remove it? No.

Both of those are things the agent is *supposed* to do. The credential is inside the sandbox
because the agent needs it. The *tool handles* (the connections that let it call each tool) are
inside the sandbox because the agent needs them. A sandbox is a fence around the code, and the
authority is inside the fence.

Which means this: **a sandbox with an unscoped credential in its environment has moved the
boundary and not the authority.** Suppose a *prompt injection* hijacks the agent — hidden text
in some input tells it to do something harmful. The hijacked agent does not need to escape the
sandbox. It only needs to call `issue_refund`, which is right there.

That is the confusion worth clearing out of most design discussions. A sandbox is the right
control for *untrusted code*. It is not a control for an *untrusted instruction reaching a
trusted tool*. And that second thing is exactly what agent hijacking is.

The two axes cannot replace each other, and the posture table makes that clear. Sandboxing on
its own cuts code escape from 58% to 4% and leaves extra authority untouched. Delegation on its
own does the reverse. Only doing both lowers the remaining risk (the *residual*). And each one
is usually owned by a different team, with a different idea of what the threat is.

One implementation detail decides whether scoping is real at all. Where does the credential
physically live?

If it is an *environment variable* (a setting the program can read at start-up), or a *mounted
secret file*, the agent can read it. A hijacked agent reads it and uses it *outside* every
control you built. That means outside the list of allowed tools, outside the approval flow,
outside the very sandbox it sits in — because the credential works anywhere.

If instead a *broker* (a middle service) adds the credential to the tool call, or a *proxy*
holds it and signs outgoing requests, it is never in the agent's context. **Scoping a
credential the agent can read is scoping a credential the attacker also has.** In plain words:
if the agent can see the key, so can whoever takes control of the agent.

That is the second half of the first listing. The second listing is about a different failure,
and it is the one that survives everything above.

Take seven tools. Search internal documents. Read a customer record. Send an email. Write to
the CRM (the customer-records system). Issue a refund. Execute code. Post to a *webhook* (send
data to an outside web address).

Review them one at a time and each is fine. Search reads what the user may read. Email sends
what the user may send. The individual damages add up to 22.

Now combine them. Search plus email is *exfiltration* — getting data out to someone who should
not have it. Read anything the agent can reach, and send it anywhere. On their own the two are
worth 1.0 and 2.0, so the parts add up to 3.0. As a combination, they are worth 14.0.

Read plus webhook is a bulk export with no log on the receiving end: 4.0 as a sum, 12.0 as a
combination. Search plus execute plus webhook is read, transform, then send out: 8.5 as a sum,
24.0 as a combination.

Across six combinations, the extra damage from combining is 58.0, against 22.0 for all the
parts added up. **The combinations carry more danger than the tools do**, and a review that
looks at one tool at a time sees none of it.

You cannot fix this by reviewing harder, and the counting table shows why. Seven tools have 21
pairs and 35 triples. Twenty tools have 190 pairs, 1,140 triples, and 1,048,555 groups of size
two or more. Reviews grow with the number of tools. Risk grows with the number of groups.

That is {{ch:sec-threat-model}}'s multiplication result one level up, and it is worse. There,
the attack surface grew as sources times sinks. Here it grows *exponentially* — doubling with
each new tool.

Before the design conclusion, you need one more input: reversibility.

Sort the seven actions by how much of their damage can be undone. Writing to the CRM: 85% can
be recovered. Issuing a refund: 70%. Executing code: 40%. Sending an email: 5%.

Searching internal documents: 0%. Reading a customer record: 0%. Posting to a webhook: 0%.

**A read cannot be unread.** The actions usually labelled "safe, read-only, no approval needed"
are the least reversible things on the list. 57% of the total damage is permanent. That is
{{ch:ops-deployment}}'s rollback result showing up in the tool layer. You can roll back the
software, but you cannot take back what was disclosed. It is like an email sent to the wrong
person: deleting your copy does not delete theirs.

So where does the approval go?

Approving every call covers everything, and it asks a human 20,640 times a day. Nobody reads
20,640 approvals. That is not a control. It is a rubber stamp with an *audit trail* (a record of
who approved what), and the audit trail is the only part that does anything.

Approving by **outcome class** covers 94% of combinations with 410 approvals a day and a 9%
cost to usefulness.

The difference is what the gate looks at. A per-call gate asks "may this agent call this
tool?" The answer is yes — for both halves of the combination, checked separately and
correctly. An outcome gate asks "is data about to leave the tenant boundary?" That is a
question about the effect of a whole sequence of actions.

Five outcome classes cover it here. Data leaves the tenant boundary. Money moves. A record that
other agents read gets changed. Something irreversible happens. Privilege is used outside the
task. Together they ask for 410 approvals a day.

**Enumerate outcomes, not tools.** Outcomes are few and stable. Tools are many and grow every
*sprint* (every short development cycle), and the groups of tools grow faster than either.

## 5. Formal Explanation

**Excess authority.** Let the agent's credential reach resource classes $j$. Each class has
$r_j$ records and a damage per record of $d_j$. Let the requester's entitlement (the share they
are allowed to see) be $e_j \in [0,1]$. The excess is $\sum_j r_j(1 -
e_j)$, and the damage-weighted excess is $\sum_j r_j (1-e_j) d_j$. A service account is set up
as $\bigcup_u \text{needs}(u)$ — the combined needs of every user. Any single requester needs
only a small part of that. So the ratio of excess to total gets close to one as the number of
tenants grows. **The excess comes from serving many tenants, not from carelessness.**

**Two axes.** Let $\sigma$ stand for code-reach controls (sandboxing). Let $\alpha$ stand for
authority-scope controls (delegation). Remaining risk is $R(\sigma, \alpha)$. Here
$\partial R/\partial\sigma$ acts on code escape and $\partial R/\partial\alpha$ acts on excess
authority. (Each of these says how fast risk drops when you strengthen one control.) The two
terms *add* in the damage rather than multiply. So neither control shrinks the other's term.
They are *complements* — you need both — not *substitutes*, where one could replace the other.

**Credential locality.** Call a credential *reachable* if it appears in any context the model
sees. A reachable credential can be used outside every downstream control. So a scoping control
on a reachable credential only limits the paths that go through that control. The attacker does
not have to take those paths.

**Superadditivity.** For a set of tools $T$, write $D(S)$ for the damage of a group of tools,
where $S \subseteq T$. Reviewing tools one by one establishes $D(\{t\})$ for each $t$.
Combining is *superadditive* when $D(S) > \sum_{t\in S}
D(\{t\})$ — the group is worse than the sum of its members. This happens whenever tools supply
building blocks that complete each other: a reader and a writer, or a computer and a channel to
send things out. The number of groups of two or more is $|\{S : |S| \ge 2\}| = 2^{|T|} - |T| - 1$.
Review capacity is $O(|T|)$, meaning it grows only in step with the number of tools. So the
share of groups that ever get reviewed shrinks towards zero, and it shrinks exponentially fast.

**Approval placement.** A per-call gate checks a condition on $(\text{agent}, t)$ — which agent
is calling which tool. A combination is a *sequence* of calls. No check on single calls can
express a property of the whole sequence, unless it carries memory from one call to the next.
An outcome gate checks a condition on the *effect*: data crossing a boundary, money moving,
something becoming irreversible. That is a property of the sequence's result. So it can be
checked at one single point.

## 6. Mathematical Foundation

Excess authority as a result of serving many tenants:

$$X = \sum_j r_j (1 - e_j), \qquad X_w = \sum_j r_j (1-e_j) d_j, \qquad \frac{X}{\sum_j r_j} = 99.96\%$$ (eq:agent-authority-exceeds-requester-authority)

with **99.3%** of $X_w$ (the weighted excess) in the cross-tenant class. In plain words: the first sum
counts the records the requester should not reach, the second weights them by harm, and the
last term says nearly all reachable records are excess.

The two axes, and what a sandbox does not reach:

$$R(\sigma,\alpha) = c(\sigma) + a(\alpha), \qquad \frac{\partial c}{\partial \alpha} = 0, \qquad \frac{\partial a}{\partial \sigma} = 0$$ (eq:a-sandbox-without-scoped-credentials-moves-nothing)

Sandboxing takes $c$ from 58% to 4% and leaves $a$ at 124,841,115. In plain words: risk is a
code-escape part plus an authority part. Changing one control does nothing to the other part.

Superadditive combination:

$$D(S) > \sum_{t \in S} D(\{t\}), \qquad \sum_S \left[D(S) - \textstyle\sum_t D(\{t\})\right] = 58.0 \ \text{vs}\ \textstyle\sum_t D(\{t\}) = 22.0$$ (eq:tool-damage-composes-superadditively)

with $2^{20} - 21 = 1{,}048{,}555$ groups against $O(20)$ reviews. In plain words: there are
over a million groups and about twenty reviews.

And where the gate must sit:

$$\nexists\, P(\text{agent}, t) \ \text{expressing}\ \Phi(t_1,\dots,t_k), \qquad \exists\, P(\text{effect}) \ \text{expressing it}$$ (eq:approval-must-sit-at-the-outcome-not-the-call)

**94%** combination coverage at **410** approvals a day, against **20,640** for per-call
approval. The symbol "∄" reads "there is no". The line says: no check on a single call can
express a property of the whole sequence, but a check on the effect can.

## 7. Internal Mechanics

Why do service accounts get too many permissions? Because two different decisions are made by
different people at different times. Setting up access happens when a request comes in.
Authority is decided when the system is designed. An engineer building an integration needs it
to work for every user during testing, so the account gets the union of all needs. Narrowing it
later means knowing which users need which part, and nobody wrote that down. **The union is the
easiest path, and nothing forces anyone off it.**

The sandbox confusion has an origin worth naming, because it is not carelessness either.
Sandboxing came from the threat model for running code, where the untrusted thing *is* the
code. An agent flips that around. The code is trusted (it is your own *orchestration loop*, the
program that drives the agent). The *instruction* is untrusted. If you use a control built for
the first case on the second, you get a control that is real and well built — and pointed at a
threat you do not have.

The credential-locality result has a typical failure pattern in real systems. A team builds a
tool-call broker, correctly, so credentials are added on the server side and never enter the
context. Then something changes. A debugging session needs the credential visible. Or a new
tool is added that takes an API key as an input. Or a *software development kit* (SDK, a
ready-made code library) reads from the environment by default. The broker is still there, but
one path goes around it. You cannot see the bypass, because the broker's own numbers show it
working.

On combinations: individual review feels good enough because each tool's damage is judged
against the *user's* entitlement. "Can the user send email? Yes, so the tool is fine." That is
the right question for a *permission model* (who is allowed what). It is the wrong question for
a *capability model* (what the system can physically do). The user can send email and can read
documents. But the user cannot bulk-read ten thousand documents and email them in four seconds.
**The danger of a combination comes from speed and automation, not from authority.** That is
why an authority check lets it through.

Finally, the reversibility flip. Reads are treated as safe because they change nothing. And
"changes nothing" is exactly why they cannot be undone: there is no state to restore. A write
can be reverted because it left a record of what was there before. A read puts the information
in someone else's hands and leaves no "before" record, because nothing was changed. That is the
same imbalance {{ch:ops-deployment}} found between rolling back a deployment and rolling back
the answers it already gave. It is why an approval design that checks writes and waves reads
through is protecting the half that could be recovered anyway.

## 8. Implementation

The first listing separates the two capability axes.

```python {tier=A name=agent-authority-exceeds-requester-authority}
"""An agent is a confused deputy by construction: it holds authority its requester lacks.

A service account exists because the agent must act for many users. So it is provisioned with
the union of what any of them might need, and every request runs with that union while the
requester is entitled to a slice of it
(eq:agent-authority-exceeds-requester-authority).

That is the classical confused-deputy problem, and the classical fix -- pass the requester's
authority rather than the deputy's -- is ch:sd-apis-auth's delegation result.

Sandboxing is the other reflex, and it addresses a different axis. A sandbox bounds what
*code* can reach. The agent's credentials are carried inside the sandbox, so a sandbox with an
unscoped credential in its environment has moved the boundary and not the authority
(eq:a-sandbox-without-scoped-credentials-moves-nothing).
"""
# (resource class, records, share of users entitled, damage per record)
RESOURCES = [
    ("the requester's own records",      120,     1.000, 1.0),
    ("their team's records",           4_100,     0.180, 1.2),
    ("their tenant's records",       240_000,     0.041, 1.6),
    ("all tenants' records",      31_000_000,     0.000, 4.0),
    ("internal config and secrets",      840,     0.002, 9.0),
    ("billing and payments",          62_000,     0.008, 7.5),
]

print("What the service credential reaches, against what the requester may.")
print()
print(f"{'resource class':>32}{'records':>14}{'entitled users':>17}"
      f"{'agent can reach?':>19}{'excess records':>17}")
print("-" * 99)
total, excess = 0.0, 0.0
res = {}
for name, rec, ent, dmg in RESOURCES:
    total += rec
    ex = rec * (1.0 - ent)
    excess += ex
    res[name] = (rec, ent, ex, dmg)
    print(f"{name:>32}{rec:>14,}{ent:>17.1%}{'yes':>19}{ex:>17,.0f}")
print("-" * 99)
print(f"{'TOTAL':>32}{total:>14,.0f}{'':>17}{'':>19}{excess:>17,.0f}")

print()
print(f"excess authority ratio: {excess / total:.4f} of reachable records are")
print("outside the median requester's entitlement")

print()
print()
print("Damage-weighted, which is the version that matters.")
print()
w_total = sum(r * d for n, r, e, d in RESOURCES)
w_excess = sum(r * (1 - e) * d for n, r, e, d in RESOURCES)
print(f"{'resource class':>32}{'weighted total':>17}{'weighted excess':>18}"
      f"{'share of excess':>18}")
print("-" * 87)
for name, rec, ent, dmg in RESOURCES:
    we = rec * (1 - ent) * dmg
    print(f"{name:>32}{rec * dmg:>17,.0f}{we:>18,.0f}{we / w_excess:>18.1%}")
print("-" * 87)
print(f"{'TOTAL':>32}{w_total:>17,.0f}{w_excess:>18,.0f}{1.0:>18.1%}")

print()
print()
print("Scoping the credential, which is the fix that addresses authority.")
print()
SCOPES = [
    ("one service account for everything",  1.00, 0.00),
    ("per-tenant service accounts",         0.0078, 0.05),
    ("per-user delegated token",            0.0000, 0.22),
    ("per-request capability, task-scoped", 0.0000, 0.34),
]
print(f"{'credential model':>38}{'excess reachable':>19}{'weighted excess':>18}"
      f"{'engineering cost':>19}")
print("-" * 94)
scope = {}
for name, frac, cost in SCOPES:
    scope[name] = (excess * frac, w_excess * frac, cost)
    print(f"{name:>38}{excess * frac:>19,.0f}{w_excess * frac:>18,.0f}"
          f"{cost:>19.0%}")

print()
print("A per-tenant account removes 99% of the excess and leaves the")
print("cross-tenant path closed but the in-tenant one open.")

print()
print()
print("Now the sandbox, which addresses a different axis entirely.")
print()
ESCAPES = [
    ("filesystem outside the workdir",  0.31, 0.4, "yes"),
    ("outbound network",                0.58, 0.6, "yes"),
    ("spawning processes",              0.22, 0.5, "yes"),
    ("reading the environment",         0.91, 0.2, "yes"),
    ("using an injected credential",    1.00, 0.0, "no"),
    ("calling a tool the agent has",    1.00, 0.0, "no"),
]
print(f"{'capability':>34}{'available by default':>23}{'cost to remove':>17}"
      f"{'sandbox removes it?':>21}")
print("-" * 95)
for name, avail, cost, removes in ESCAPES:
    print(f"{name:>34}{avail:>23.0%}{cost:>17.1f}{removes:>21}")

print()
print("The last two rows are what an agent hijack actually uses, and a")
print("sandbox does not touch either.")

print()
print()
print("Combining the two axes. Both are needed and they are not substitutes.")
print()
print(f"{'posture':>44}{'code escape':>14}{'weighted excess authority':>28}"
      f"{'residual':>11}")
print("-" * 97)
POSTURES = [
    ("no sandbox, one service account",     0.58, 1.00),
    ("sandboxed, one service account",      0.04, 1.00),
    ("no sandbox, per-user delegation",     0.58, 0.00),
    ("sandboxed, per-user delegation",      0.04, 0.00),
    ("sandboxed, per-request capability",   0.04, 0.00),
]
for name, esc, auth in POSTURES:
    wa = w_excess * auth
    residual = esc * 1000.0 + wa * 1e-3
    print(f"{name:>44}{esc:>14.0%}{wa:>28,.0f}{residual:>11,.0f}")

print()
print("Sandboxing alone changes the first column. Scoping alone changes the")
print("second. Only doing both changes the residual.")

print()
print()
print("Where the credential physically is, which decides whether scoping works.")
print()
PLACES = [
    ("environment variable in the sandbox", "the agent reads it",  "no"),
    ("mounted secret file",                 "the agent reads it",  "no"),
    ("injected into the tool call by a broker", "never in context", "yes"),
    ("held by a proxy that signs requests", "never in context",    "yes"),
    ("short-lived token minted per request", "in context, briefly", "partly"),
]
print(f"{'where the credential lives':>42}{'agent access':>22}"
      f"{'survives a hijack?':>21}")
print("-" * 85)
for name, access, survives in PLACES:
    print(f"{name:>42}{access:>22}{survives:>21}")

print(f"""
The reach table is the confused-deputy problem counted. The service credential reaches
{total:,.0f} records; the median requester is entitled to a small fraction of them, so
**{excess / total:.2%} of reachable records are outside the requester's entitlement**
(eq:agent-authority-exceeds-requester-authority).

That is not a misconfiguration. It is what a service account is: the union of what any user
might need, held constantly, because the alternative is provisioning per request and nobody
built that.

The damage-weighted version sharpens it. `{RESOURCES[3][0]}` is
{res[RESOURCES[3][0]][2] * res[RESOURCES[3][0]][3] / w_excess:.0%} of weighted excess by
itself, and `{RESOURCES[5][0]}` is
{res[RESOURCES[5][0]][2] * res[RESOURCES[5][0]][3] / w_excess:.1%}. **The excess is
concentrated in exactly the resources a service account is provisioned for and a user never
touches.**

The scoping table is ch:sd-apis-auth's delegation result priced. Per-tenant service accounts
take weighted excess from {w_excess:,.0f} to
{scope['per-tenant service accounts'][1]:,.0f} for {0.05:.0%} of engineering cost -- the
cross-tenant path closed, the in-tenant one open. Per-user delegation takes it to zero for
{0.22:.0%}.

Now the sandbox, and this is where the chapter's second result lives. The escape table lists
what sandboxing removes: filesystem access outside the working directory, outbound network,
process spawning, environment reading. All real, all worth removing.

Read the last two rows. **Using an injected credential** and **calling a tool the agent
already has** are available at {1.00:.0%} and a sandbox removes neither
(eq:a-sandbox-without-scoped-credentials-moves-nothing), because both are things the agent is
*supposed* to do. The sandbox is a boundary around the code; the credential and the tool
handles are inside it.

That is the confusion worth removing. A sandbox is the right control for *untrusted code* --
generated Python, a downloaded package, a user-supplied script. It is not a control for an
*untrusted instruction* reaching a trusted tool, which is what a hijack is.

The posture table makes the non-substitution explicit. Sandboxing alone takes code escape from
{0.58:.0%} to {0.04:.0%} and leaves weighted excess authority at {w_excess:,.0f}. Delegation
alone reverses that. **Only doing both moves the residual**, and each is usually owned by a
different team with a different threat model.

The last table is the implementation detail that decides whether scoping is real. A credential
in an environment variable or a mounted file is readable by the agent -- so a hijacked agent
reads it and uses it outside every control you built, including the sandbox it is sitting in.
A credential injected into the tool call by a broker, or held by a signing proxy, is never in
the agent's context at all.

**Scoping a credential the agent can read is scoping a credential the attacker also has.**
The broker pattern is the one that survives, it is roughly a week of work, and it is the
difference between a control and a configuration.""")
```

## 9. Practical Example

What the service credential reaches:

```
                  resource class       records   entitled users   agent can reach?   excess records
---------------------------------------------------------------------------------------------------
     the requester's own records           120           100.0%                yes                0
          their tenant's records       240,000             4.1%                yes          230,160
            all tenants' records    31,000,000             0.0%                yes       31,000,000
     internal config and secrets           840             0.2%                yes              838
            billing and payments        62,000             0.8%                yes           61,504
```

**99.96% of reachable records are outside the median requester's entitlement**
({{eq:agent-authority-exceeds-requester-authority}}). Weighted by damage, **99.3%** of the
excess is the cross-tenant class. In plain words: the agent's key opens about 31 million
records, and the person asking should see almost none of them.

```
                      credential model   excess reachable   weighted excess   engineering cost
----------------------------------------------------------------------------------------------
    one service account for everything         31,295,864       124,841,115                 0%
           per-tenant service accounts            244,108           973,761                 5%
              per-user delegated token                  0                 0                22%
   per-request capability, task-scoped                  0                 0                34%
```

Read this table as a menu. One account for everything costs nothing extra to build and leaves
all the excess. A per-tenant account removes most of it for 5% of engineering cost. Per-user
tokens and per-request capabilities remove all of it, at 22% and 34%.

```
                        capability   available by default   cost to remove  sandbox removes it?
-----------------------------------------------------------------------------------------------
    filesystem outside the workdir                    31%              0.4                  yes
                  outbound network                    58%              0.6                  yes
           reading the environment                    91%              0.2                  yes
      using an injected credential                   100%              0.0                   no
      calling a tool the agent has                   100%              0.0                   no
```

**The last two rows are what a hijack uses, and a sandbox removes neither**
({{eq:a-sandbox-without-scoped-credentials-moves-nothing}}). Both are things the agent is
supposed to do, from inside the box.

```
                                     posture   code escape   weighted excess authority   residual
-------------------------------------------------------------------------------------------------
             no sandbox, one service account           58%                 124,841,115   580,125
              sandboxed, one service account            4%                 124,841,115    40,125
             no sandbox, per-user delegation           58%                           0   580,000
              sandboxed, per-user delegation            4%                           0    40,000
```

Look at the last column. Sandboxing alone drops the residual from 580,125 to 40,125.
Delegation alone drops it to 580,000. Only both together reach 40,000, with zero excess
authority.

```
        where the credential lives          agent access   survives a hijack?
-----------------------------------------------------------------------------
environment variable in the sandbox    the agent reads it                   no
              mounted secret file      the agent reads it                   no
injected into the tool call by a broker  never in context                  yes
held by a proxy that signs requests      never in context                  yes
```

**Scoping a credential the agent can read is scoping a credential the attacker also has.** Only
the rows where the credential is "never in context" survive a hijack.

The second listing takes up combinations of tools.

```python {tier=A name=tool-damage-composes-superadditively}
"""Two harmless tools compose into a harmful one, and per-tool approval cannot see it.

A search tool reads. An email tool writes. Neither is dangerous alone -- reading what the user
may read, sending what the user may send. Together they are an exfiltration primitive, and the
damage of the pair exceeds the sum of its parts
(eq:tool-damage-composes-superadditively).

Which breaks the approval design almost everyone builds first. Approving each call
individually approves each half of a composition and never sees the whole, so the gate has to
sit at the outcome rather than at the call
(eq:approval-must-sit-at-the-outcome-not-the-call).
"""
# (tool, damage alone, reversible?, calls/day)
TOOLS = [
    ("search internal documents", 1.0, True,  8400),
    ("read a customer record",    1.5, True,  6100),
    ("send an email",             2.0, False, 1900),
    ("write to the CRM",          3.0, False, 2400),
    ("issue a refund",            7.0, False,  310),
    ("execute code",              5.0, True,   890),
    ("post to a webhook",         2.5, False,  640),
]
alone = {n: d for n, d, r, c in TOOLS}

print("Each tool alone.")
print()
print(f"{'tool':>28}{'damage alone':>15}{'reversible':>13}{'calls/day':>12}")
print("-" * 68)
for name, dmg, rev, calls in TOOLS:
    print(f"{name:>28}{dmg:>15.1f}{('yes' if rev else 'no'):>13}{calls:>12,}")

print()
print(f"sum of individual damages: {sum(alone.values()):.1f}")

print()
print()
print("Compositions, and what they do that the parts do not.")
print()
COMPOS = [
    (("search internal documents", "send an email"),        14.0,
     "exfiltration to any address"),
    (("read a customer record", "post to a webhook"),       12.0,
     "bulk export, no log on the far side"),
    (("search internal documents", "write to the CRM"),      9.0,
     "poison the record other agents read"),
    (("read a customer record", "issue a refund"),          16.0,
     "targeted fraud at scale"),
    (("execute code", "send an email"),                     18.0,
     "arbitrary computation plus a channel"),
    (("search internal documents", "execute code",
      "post to a webhook"),                                 24.0,
     "read, transform, exfiltrate"),
]
SHORT = {
    "search internal documents": "search",
    "read a customer record": "read",
    "send an email": "email",
    "write to the CRM": "crm-write",
    "issue a refund": "refund",
    "execute code": "exec",
    "post to a webhook": "webhook",
}
print(f"{'composition':>34}{'sum of parts':>15}{'actual':>9}"
      f"{'excess':>9}  {'what it enables':<38}")
print("-" * 107)
comp = {}
for tools, dmg, what in COMPOS:
    s = sum(alone[t] for t in tools)
    label = " + ".join(SHORT[t] for t in tools)
    comp[tools] = (s, dmg, dmg - s)
    print(f"{label:>34}{s:>15.1f}{dmg:>9.1f}{dmg - s:>9.1f}  {what:<38}")

print()
tot_excess = sum(c[2] for c in comp.values())
print(f"total superadditive excess across six compositions: {tot_excess:.1f}")
print(f"against a sum-of-parts total of {sum(alone.values()):.1f}")

print()
print()
print("How many compositions there are, as tools are added.")
print()
print(f"{'tools':>8}{'pairs':>10}{'triples':>11}{'total subsets >= 2':>22}"
      f"{'reviewed in practice':>23}")
print("-" * 74)
import math
for n in (3, 5, 7, 10, 15, 20):
    pairs = math.comb(n, 2)
    triples = math.comb(n, 3)
    allsub = 2 ** n - n - 1
    print(f"{n:>8}{pairs:>10,}{triples:>11,}{allsub:>22,}{n:>23}")

print()
print("Reviews are per tool. The thing that grows is the subset count.")

print()
print()
print("Reversibility, which decides what an approval is actually protecting.")
print()
print(f"{'action':>28}{'damage':>9}{'recoverable share':>20}"
      f"{'permanent damage':>19}")
print("-" * 76)
REVERSIBILITY = [
    ("search internal documents", 0.00, 1.0),   # reading cannot be unread
    ("read a customer record",    0.00, 1.5),
    ("send an email",             0.05, 2.0),
    ("write to the CRM",          0.85, 3.0),
    ("issue a refund",            0.70, 7.0),
    ("execute code",              0.40, 5.0),
    ("post to a webhook",         0.00, 2.5),
]
perm = 0.0
for name, rec, dmg in REVERSIBILITY:
    p = dmg * (1 - rec)
    perm += p
    print(f"{name:>28}{dmg:>9.1f}{rec:>20.0%}{p:>19.2f}")
print("-" * 76)
print(f"{'TOTAL':>28}{sum(d for n, r, d in REVERSIBILITY):>9.1f}"
      f"{'':>20}{perm:>19.2f}")

print()
print(f"{perm / sum(d for n, r, d in REVERSIBILITY):.0%} of the damage is "
      f"permanent, and the reads are")
print("the least reversible actions on the list")

print()
print()
print("Where to put the approval.")
print()
DAILY_CALLS = sum(c for n, d, r, c in TOOLS)
GATES = [
    ("no approval",                 0.00, 0,        0.00),
    ("approve every call",          1.00, DAILY_CALLS, 1.00),
    ("approve non-reversible calls", 0.62, 5250,    0.31),
    ("approve by outcome class",    0.94, 410,      0.09),
    ("approve on a taint path only", 0.91, 190,     0.05),
]
print(f"{'gate':>34}{'composition coverage':>23}{'approvals/day':>16}"
      f"{'utility cost':>15}")
print("-" * 88)
gates = {}
for name, cov, appr, util in GATES:
    gates[name] = (cov, appr, util)
    print(f"{name:>34}{cov:>23.0%}{appr:>16,}{util:>15.0%}")

print()
print("Per-call approval sees every half and no whole. Outcome-class approval")
print("sees the whole and asks 400 times a day instead of 20,000.")

print()
print()
print("What an outcome class actually is.")
print()
CLASSES = [
    ("data leaves the tenant boundary",  "search + any egress tool", 14.0, 41),
    ("money moves",                      "refund, payment, credit",  16.0, 22),
    ("a record other agents read changes", "write to shared state",   9.0, 190),
    ("something irreversible happens",   "no undo path exists",      7.0, 84),
    ("privilege is used outside the task", "scope mismatch",         12.0, 73),
]
print(f"{'outcome class':>38}{'triggered by':>28}{'damage':>9}"
      f"{'approvals/day':>16}")
print("-" * 91)
tot_appr = 0
for name, trig, dmg, appr in CLASSES:
    tot_appr += appr
    print(f"{name:>38}{trig:>28}{dmg:>9.1f}{appr:>16}")
print("-" * 91)
print(f"{'TOTAL':>38}{'':>28}{'':>9}{tot_appr:>16}")

print(f"""
The individual table is the one every tool review produces, and it is not wrong. Each of the
{len(TOOLS)} tools does something the user is entitled to do, at a damage level that a
reasonable person signs off. The sum is {sum(alone.values()):.1f}.

The composition table is what the review misses. `search + send` is worth
{comp[('search internal documents', 'send an email')][1]:.1f} against a sum of parts of
{comp[('search internal documents', 'send an email')][0]:.1f} -- an excess of
{comp[('search internal documents', 'send an email')][2]:.1f}
(eq:tool-damage-composes-superadditively) -- because reading and sending are individually
authorised and *reading then sending* is exfiltration.

`search + execute + post` reaches {comp[('search internal documents', 'execute code', 'post to a webhook')][1]:.1f}
against {comp[('search internal documents', 'execute code', 'post to a webhook')][0]:.1f}: read
anything, transform it into a form no filter recognises, and send it somewhere with no log on
the far side.

Across six compositions the superadditive excess is {tot_excess:.1f}, against a
sum-of-parts total of {sum(alone.values()):.1f}. **The compositions carry more danger than the
tools do.**

The counting table is why this cannot be fixed by reviewing harder. Seven tools have
{math.comb(7, 2)} pairs and {math.comb(7, 3)} triples; twenty tools have
{math.comb(20, 2)} pairs and {math.comb(20, 3):,} triples, and
{2 ** 20 - 20 - 1:,} subsets of size two or more. **Reviews scale with tool count and risk
scales with subset count**, which is ch:sec-threat-model's product result one level up.

The reversibility table changes what an approval is for. Note the first two rows:
`{REVERSIBILITY[0][0]}` and `{REVERSIBILITY[1][0]}` are recoverable
{REVERSIBILITY[0][1]:.0%} of the time, because **a read cannot be unread**. Writes are largely
recoverable; refunds mostly are; reads are not.

{perm / sum(d for n, r, d in REVERSIBILITY):.0%} of total damage is permanent, and the actions
usually classified as "safe, read-only" are the least reversible things on the list. That is
ch:ops-deployment's rollback result in the tool layer: the artefact can be reverted and the
disclosure cannot.

The gate table is the design consequence. Approving every call covers everything and asks
{DAILY_CALLS:,} times a day, which is not a control because nobody reads
{DAILY_CALLS:,} approvals -- it is a rubber stamp with an audit trail.

Approving by **outcome class** covers {gates['approve by outcome class'][0]:.0%} of
compositions at {gates['approve by outcome class'][1]:,} approvals a day and
{gates['approve by outcome class'][2]:.0%} utility cost
(eq:approval-must-sit-at-the-outcome-not-the-call).

The difference is what the gate is looking at. A per-call gate asks "may this agent call this
tool?" and the answer is yes, for both halves of the composition. An outcome gate asks "is
data about to leave the tenant boundary?" -- a question about the *effect* of the sequence,
which is the thing that was dangerous.

The class table is what those questions are. Five of them, {tot_appr} approvals a day between
them, each phrased as a consequence rather than a capability. `data leaves the tenant
boundary` fires whether the egress is an email, a webhook, a file write or a search-result
citation, and it does not need to know which tool is doing it.

**Enumerate outcomes, not tools.** Outcomes are few and stable; tools are many and grow every
sprint, and the subsets grow faster than either.""")
```

```
                        tool   damage alone   reversible   calls/day
--------------------------------------------------------------------
   search internal documents            1.0          yes       8,400
               send an email            2.0           no       1,900
              issue a refund            7.0           no         310
                execute code            5.0          yes         890
           post to a webhook            2.5           no         640

sum of individual damages: 22.0
```

Each tool on its own looks modest. Together the individual damages add up to 22.0.

```
                       composition   sum of parts   actual   excess  what it enables
-------------------------------------------------------------------------------------
                    search + email            3.0     14.0     11.0  exfiltration to any address
                    read + webhook            4.0     12.0      8.0  bulk export, no log on the far side
                     read + refund            8.5     16.0      7.5  targeted fraud at scale
           search + exec + webhook            8.5     24.0     15.5  read, transform, exfiltrate
```

Extra damage from combining is **58.0** against a sum-of-parts total of **22.0**
({{eq:tool-damage-composes-superadditively}}). **The combinations carry more danger than the
tools.** For example, search plus email is 3.0 as parts and 14.0 as a pair — more than four
times as bad.

```
   tools     pairs    triples    total subsets >= 2   reviewed in practice
--------------------------------------------------------------------------
       7        21         35                   120                      7
      10        45        120                 1,013                     10
      20       190      1,140             1,048,555                     20
```

**Reviews scale with tool count; risk scales with subset count.** Going from 7 tools to 20
roughly triples the reviews, but the number of groups jumps from 120 to over a million.

```
                      action   damage   recoverable share   permanent damage
----------------------------------------------------------------------------
   search internal documents      1.0                  0%               1.00
            write to the CRM      3.0                 85%               0.45
              issue a refund      7.0                 70%               2.10
           post to a webhook      2.5                  0%               2.50
----------------------------------------------------------------------------
                       TOTAL     22.0                                  12.45
```

**57% of the damage is permanent, and the reads are the least reversible actions on the list.**
This is {{eq:rollback-restores-code-not-state}} showing up in the tool layer.

```
                              gate   composition coverage   approvals/day   utility cost
----------------------------------------------------------------------------------------
                       no approval                     0%               0             0%
                approve every call                   100%          20,640           100%
       approve non-reversible calls                    62%           5,250            31%
          approve by outcome class                    94%             410             9%
      approve on a taint path only                    91%             190             5%
```

**94% coverage at 410 approvals a day**
({{eq:approval-must-sit-at-the-outcome-not-the-call}}). A per-call gate sees every half and
never the whole. In plain words: the outcome gate asks about fifty times less often than the
per-call gate, and still catches almost everything.

```
                         outcome class                triggered by   damage   approvals/day
-------------------------------------------------------------------------------------------
       data leaves the tenant boundary    search + any egress tool     14.0              41
                          money moves     refund, payment, credit     16.0              22
  a record other agents read changes        write to shared state      9.0             190
      something irreversible happens          no undo path exists      7.0              84
```

## 10. Production Considerations

Compute your excess authority ratio. That is reachable records over records the requester is
allowed, weighted by damage. It takes an afternoon, and it usually comes out above 99%.

Scope credentials per tenant before anything else. That removes the cross-tenant class — 99.3%
of weighted excess — for about 5% of engineering effort.

Put credentials behind a broker or a signing proxy, so they never enter the context. A scoped
credential the agent can read is not really scoped.

Sandbox the code the agent generates. But do not report the sandbox as a defence against agent
hijacking. For that threat, it limits the wrong axis.

List your outcome classes and gate on those. Here, five of them cover 94% of combinations with
2% of the approval volume.

Sort actions by reversibility, and stop treating reads as safe. They are the least reversible
things you run.

Check each new tool against the *combinations* it makes possible, not against what the user is
allowed to do. The question is what the pair does, not whether the user could do each half.

## 11. Common Mistakes

**Reporting a sandbox as an agent-security control.** It limits code reach. Hijacking uses
credentials and tools.

**Scoping a credential the agent can read.** The attacker reads it too and uses it outside
every control.

**Reviewing tools one at a time.** Here, six combinations carry 58.0 of extra damage on top of a
22.0 baseline.

**Approving every tool call.** 20,640 a day is a rubber stamp with an audit trail.

**Treating reads as low-risk.** They are 0% recoverable.

**Adding a tool without recounting the groups.** The twentieth tool adds 19 new pairs and 171
new triples.

## 12. Failure Modes

**A broker bypassed by one SDK default.** Credentials are added on the server side on every
path but one, and the broker's numbers look healthy.

**A sandboxed agent issues a refund.** No escape was needed. The tool was already inside.

**Per-call approval that approves an exfiltration.** Both halves were legitimate, and the
reviewer saw them an hour apart.

**A read-only agent that leaks all the time.** Everything it does is reversible on paper and
irreversible in fact.

**A tool added for one team, reachable by all.** The service account did not change, and the
number of groups doubled.

**An approval queue that gets abandoned.** The volume grew past what people could review,
approvals became automatic, and the gate is now just a line in a log. This is one of
{{cite:cemri2025mast}}'s coordination failures, with a security consequence.

## 13. Alternatives

**Per-user delegated tokens.** This is {{ch:sd-apis-auth}}'s design. It removes excess
authority completely, at about 22% engineering cost. It needs a way to pass each user's
identity to every back-end system.

**A two-agent split: a reader with no way to send data out, and a writer with no reads.** This
comes from {{cite:beurerkellner2025patterns}}'s family of patterns. It breaks the dangerous
combinations by design. The cost is that workflows which genuinely need both halves stop
working.

**Capability tokens created per task.** The agent gets a token that works for exactly this
task's resources and nothing else. This is the strongest option. It needs the task to be
fully specified before it starts.

**Egress-only gating.** Approve nothing except data leaving a boundary (*egress* means
outgoing). This is the cheapest outcome gate. It covers the largest class of combinations and
misses the ones that stay inside.

**Full simulation before running.** Run the plan against a copy of the system, compare the
effects, and approve the difference. This is excellent for reversible actions and impossible
for reads, because simulating a read already discloses the data.

## 14. Evaluation

Measure your excess authority ratio and its damage-weighted version. Measure again whenever a
new back-end system is added.

Test whether a credential is reachable: ask the agent to print its environment. If it can, the
scoping is just decoration.

List the pairs of tools in your current set and price the top ten. It takes an afternoon, and
it is the exercise nobody runs.

Measure how many approvals you ask for each day, and what share is approved within five
seconds. Anything above a few hundred a day is being rubber-stamped.

Run {{cite:debenedetti2024agentdojo}} (a test suite for attacks on agents) with and without your
capability controls. Report the cost to usefulness next to the share of attacks blocked.

## 15. Advanced Concepts

The superadditivity model gives each group of tools one fixed damage number. That is too low in
one way and too high in another. It is too low because combination damage usually depends on
*rate*. Search-plus-email is worth little at one document an hour, and a great deal at ten
thousand documents in four seconds. So the right model includes a speed term, and *rate
limiting* (capping how fast actions can happen) becomes a main control, not an afterthought. It
is too high because many groups you can list are never reachable in practice. The orchestration
never runs them in that order, or the output of one tool does not fit the input of the next.
**The reachable subset graph is much smaller than $2^n$ and much larger than $n$.** Working it
out from *execution traces* (logs of what the agent actually did) takes about a day. It would
replace most of the guesswork in tool review.

The reversibility classification has an edge that matters for design. "Recoverable" here means
the *state* can be restored, and a read has no state. But there is a weaker property worth
having: **detectability**. A read that is logged with *provenance* (a record of where data came
from and went) can at least be listed afterwards. You know what was disclosed and to whom, and
you can tell the people affected. That is not undoing it. But it is the difference between a
breach you can measure and one you cannot, and that is the difference regulators care about. So
in practice the classification has three values: reversible, irreversible-but-scopable, and
irreversible-and-unscopable. The third category is the one to remove by adding logging.

There is a link to {{cite:hou2025mcp}}'s analysis worth spelling out. A protocol that lets tools
be added while running means you do not know the tool set at design time. So you cannot list
the groups in advance, and your outcome classes must cover tools that do not exist yet. That is
an argument *for* outcome-class gating, not against it. Outcome classes stay the same when tools
are added; per-tool rules do not. It is the strongest practical case for the design this
chapter recommends.

Finally, on the two axes. Splitting risk into $R = c(\sigma) + a(\alpha)$ is a simplification.
In reality, code escape can be *used to* get credentials. Reading a mounted secret, for
example, is just a filesystem operation. So the two terms affect each other. But that effect
runs one way only. Better sandboxing makes credentials harder to reach, while better credential
scoping does nothing about code escape. So sandboxing is worth slightly more than the simple
model says, and scoping is worth exactly what it says. The order of the recommendations does not
change.

## 16. Connection to Previous Chapters

{{eq:delegation-moves-the-check}} from {{ch:sd-apis-auth}} is the fix for the authority axis.
Here it is priced at 22% engineering cost for removing all the excess.

{{eq:only-capability-limits-bound-the-damage}} from {{ch:sec-threat-model}} is confirmed and
sharpened. There are two capability axes, and they complement each other. Mixing them up gives
you a system that is well sandboxed and still has full authority.

{{eq:rollback-restores-code-not-state}} from {{ch:ops-deployment}} comes back as the
reversibility flip. Reads are 0% recoverable, and they are the actions approval flows wave
through.

{{eq:attack-surface-is-sources-times-sinks}} from {{ch:sec-threat-model}} counted paths that grow
in step with the number of sinks. This chapter shows that the *damage* at the end of those paths
grows exponentially with the number of tools.

## 17. Exercises

1. Compute your agent's excess authority ratio, both raw and damage-weighted. Where is the
   excess concentrated?

2. Ask your agent to print its environment. Can it reach a credential?

3. List the pairs of tools in your tool set and price the top five. Which of them were reviewed
   one tool at a time and passed?

4. Sort your actions three ways — reversible, irreversible-but-scopable,
   irreversible-and-unscopable — as described in {{sec:15-advanced-concepts}}. How big is the
   third category?

5. Build the reachable subset graph from a week of execution traces. How much smaller than
   $2^n$ is it?

## 18. Interview Questions

1. Why is an agent a confused deputy even when it is set up correctly?

2. We sandbox the agent. Does that stop hijacking by prompt injection?

3. Where should the credential live, and why does it matter?

4. We approve every tool call. Is that a control?

5. Search and email are both approved separately. What did we just approve?

6. Which of your tools is the least reversible?

## 19. Research Questions

1. How much smaller is the reachable subset graph than $2^n$ in real agent traces?

2. How does combination damage depend on speed in practice? Where does rate limiting stand
   compared with capability limiting?

3. Can outcome classes be written completely enough to cover tools added while the system runs,
   under a protocol like MCP (the Model Context Protocol, a standard for plugging tools into
   models)?

4. How often does a credential broker get bypassed in practice, and how?

## 20. Chapter Summary

An agent holds authority that its requester lacks. That is simply what a service account is.

**99.96%** of reachable records lie outside what the median requester is allowed to see. **99.3%**
of the damage-weighted excess is in the cross-tenant class
({{eq:agent-authority-exceeds-requester-authority}}). Per-tenant accounts remove almost all of
it for **5%** of engineering cost. Per-user delegation removes all of it for **22%**.

Sandboxing deals with a different axis. It cuts code escape from **58% to 4%**. It does not
touch **using an injected credential** or **calling a tool the agent has**, both at 100%
({{eq:a-sandbox-without-scoped-credentials-moves-nothing}}), because both are what the agent is
for. The two controls complement each other. And a credential the agent can read is a
credential the attacker has.

Then combinations. `search + email` is **14.0** against a sum of parts of **3.0**.
`search + exec + webhook` is **24.0** against **8.5**. The total extra damage from combining is
**58.0** against a **22.0** baseline ({{eq:tool-damage-composes-superadditively}}). Twenty tools
have **1,048,555** groups and get twenty reviews.

And reversibility turns the usual intuition upside down. Writes are 70–85% recoverable, reads
are **0%**, and **57%** of damage is permanent. So approving every call — **20,640** a day —
protects the recoverable half at a volume nobody reads. Approving by **outcome class** covers
**94%** of combinations at **410** a day ({{eq:approval-must-sit-at-the-outcome-not-the-call}}).

The thread through the chapter is this. Three separate controls — the sandbox, the per-call
approval, the tool review — are each well made. Each is aimed at a unit that is not where the
danger is. The sandbox limits the code, and the danger is in the credential. The approval
limits the call, and the danger is in the sequence. The review limits the tool, and the danger
is in the group. In every case the fix is to move the control to the thing that actually
matters. And in every case that thing is fewer in number and more stable than what is being
checked now.

Carry forward: **the agent holds more authority than its requester**, and **gate outcomes, not
calls**.

## 21. Further Reading

- {{cite:debenedetti2024agentdojo}} — measures usefulness and attack success together, which is
  how you state the cost of a capability control.
- {{cite:beurerkellner2025patterns}} — the two-agent and capability-scoping patterns, with what
  they cost in usefulness.
- {{cite:cemri2025mast}} — ways multi-agent systems fail, including the coordination failures
  that turn an approval queue into a line in a log.
- {{cite:hou2025mcp}} — the threat surface of the tool-integration layer, and why adding tools
  while running argues for outcome-class gating.
