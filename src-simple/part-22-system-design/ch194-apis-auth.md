---
id: sd-apis-auth
number: 194
part: XXII
tier: full
status: draft
requires: [three-properties-break-the-stack, access-shape-decides-the-store,
           variance-not-mean-drives-wait, semantic-failure-has-no-instrument]
provides: [count-limits-cannot-bound-cost, cost-limits-need-a-reservation,
           delegation-moves-the-check, fewer-tools-beats-better-credentials]
citations: [mcp2026spec, hou2025mcp, qin2023toolllm, cemri2025mast]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Show why a *rate limit* based on counting requests cannot both cap cost and treat users
  fairly when requests differ in cost. (A rate limit caps how much a user may do per minute.)
  You will compute both sides of that dilemma.
- Design a limiter based on cost, and deal with the fact that you do not know a request's
  cost when it arrives.
- Find the *hop* (one step in a chain of calls) where a user's identity is swapped for a
  *service identity* (an account that belongs to the software, not a person). You will
  measure how much extra power that hop hands over.
- Rank an agent's tools by *exposure* (how much harm they could actually let through), not by
  how risky each one looks on its own.
- Choose between shrinking an agent's set of tools and rebuilding how it borrows a user's
  authority, with a number attached to each option.

## 2. Why This Matters

Rate limiting and *authorization* (deciding what someone is allowed to do) are the two places
where an AI system's API meets the properties set out in {{ch:sd-architecture}}. Both break
in ways their usual designs cannot even describe.

Rate limiting assumes a request is a unit of work, so that every request costs about the
same. But in {{sec:9-practical-example}}, within a single service, one request costs **106×**
another. A limiter that counts requests has one number to set, and that whole spread has to
fit inside it. Set it to cap the worst-case spending and it throttles **52%** of all traffic.
That includes light users who are using only **1.5%** of the cost ceiling the limit exists to
protect. Set it fairly instead and one *tenant* (one customer account) can reach **4.89×**
the cost ceiling with no violation recorded, because, by the rules, no violation happened
({{eq:count-limits-cannot-bound-cost}}). In plain words: you either block the wrong people or
fail to stop the expensive one.

Authorization breaks in a different way. A user calls an API, which runs an agent, which
calls tools. Something has to decide what is allowed. The convenient way to build it gives
the agent a *service account* that holds every right that any user has, all combined. Under
that design, **50.8%** of the *blast radius* the agent can reach is out of reach for the user
who asked ({{eq:delegation-moves-the-check}}). (Blast radius means how much damage a misused
action could do.) The only thing that stops misuse is the model choosing not to do it.

Both results have the same practical shape. A cheap fix is available before the expensive
one, and it is not the fix teams usually reach for first.

## 3. Prerequisites

You need the three properties from {{ch:sd-architecture}}
({{eq:three-properties-break-the-stack}}). The most important here is *expensive*, because
the big differences in cost between requests are what break the limiter.

{{eq:variance-not-mean-drives-wait}} from {{ch:sd-async}} describes the same spread of costs,
seen from the queueing side. A limiter and a queue are two responses to one problem.

{{ch:ag-security}} and {{ch:mcp-security}} show that a model's decision not to use a power is
not a security control. This chapter measures what that means when the power is handed out
by an *API gateway* (the front door that every request passes through).

{{eq:access-shape-decides-the-store}} from {{ch:sd-storage}} is a useful contrast. Both
chapters make the same move: measure the ratio, not the absolute amount.

## 4. Intuitive Explanation

Every rate limiter answers two questions at once, and normally they have the same answer.
*Is this user taking more than their share?* And *is this user about to cost us more than we
can afford?* When every request costs the same, counting requests answers both.

Now let one request cost a hundred times another. The two questions split apart, and the
limiter still has only one number.

Suppose you set that number to protect the budget. You have to assume the worst, that every
request will be an expensive one, so the limit becomes very small. Now a user sending cheap
requests, who could send hundreds before costing anything much, gets stopped after a handful.
They are blocked by arithmetic that has nothing to do with what they are doing.

Suppose instead you set it to what a typical user needs. The typical user is happy. But the
one user whose requests are enormous may now send a full allowance of enormous requests. That
is several times what their plan was priced at. Your limiter is working perfectly, and your
bill is wrong. It is like a buffet that limits plates per person: fine until one guest piles
each plate a metre high.

There is no third number. The thing being limited is not the thing being protected, and no
setting brings them together. What does bring them together is limiting the right thing.
Give each user a budget of cost per minute, not a count of requests per minute, and charge
each request what it really costs.

That fix has a catch worth understanding, because it is why people avoid it. You do not know
what a request costs until it finishes. Generation cost depends on how long the output is,
and {{ch:sd-async}} showed that this is unknown when the request is *admitted* (let in). So a
cost limiter has to guess on the way in and settle up on the way out. It reserves a cautious,
high amount, then refunds the difference. A hotel does the same thing when it holds a deposit
on your card and releases what you did not spend.

The authorization half has a similar structure: a decision made in the wrong place.

Think about what happens when a user asks an agent to do something. The user *authenticates*
(proves who they are) to your API. Fine. Then the agent needs to search documents, read one,
and maybe update a record. Whose identity makes those calls?

The easy answer is the agent's own. Give the agent a service account with enough permission
to do its job for anybody, and let it serve everybody. This works straight away. It also
means every single request runs with the combined permissions of your entire user base.

The user who could not have read that document directly is now sending requests to something
that can. Nothing stops the agent from reading it except the agent deciding not to. And an
agent's decisions are exactly what an attacker tries to manipulate.

The principled fix is to carry the user's identity all the way down. Then the agent can do
exactly what the user could do and nothing more. It works, and it is expensive. You need
*token exchange* (swapping one login token for another), a separate credential for each tool,
and answers to some hard questions about background work that happens when the user is not
there.

But before that, there is a much cheaper move. The extra permission is not spread evenly
across the agent's tools. It is packed almost entirely into a few, and those few are usually
rarely used. Take the two worst tools away from the agent and hand them back to a human, and
you close nearly half the gap just by editing a list.

## 5. Formal Explanation

Number the users with $u$. Each user has request rate $\nu_u$, and each request's cost comes
from a distribution with mean $\mu_u$ and standard deviation $s_u$. A request-count limiter
lets in $R$ requests per unit of time per tenant.

The worst-case spending under such a limiter is $R\max_u(\mu_u + z s_u)$, for a chosen tail
multiplier $z$. (The tail multiplier says how far above average you plan for, in standard
deviations.) To keep that below a ceiling $B$ you need

$$ R \;\le\; \frac{B}{\max_u(\mu_u + z s_u)} $$ (eq:count-limits-cannot-bound-cost)

This is set by the most expensive request anyone can send. The throttling it puts on user $u$
is $\max(0, 1 - R/\nu_u)$. Since $R$ was computed from something unrelated to $u$'s
behaviour, users with small $\mu_u$ are throttled by an amount that has nothing to do with
their cost.

Now go the other way. Choose $R$ to satisfy a typical user, so $R \ge \nu_u$ for most $u$.
Then worst-case spending is $R\max_u(\mu_u + z s_u)$. That goes above $B$ by the ratio of
the spread in costs to the typical cost. **The two requirements are met by ranges of $R$
that do not overlap whenever the spread in costs is bigger than the ratio of the ceiling to
typical demand.** That is the general statement of the dilemma. In plain words: no single
number can be both safe and fair.

A cost-based limiter lets requests in while the total charged cost in a time window stays
below $B$. Worst-case spending is $B$ by design. Throttling on user $u$ is
$\max(0, 1 - B/(\nu_u\mu_u))$, which depends on what $u$ actually costs.

The complication is that cost is unknown when the request arrives. Write $\hat{c}$ for a
*reservation* (the amount held back) and $c$ for the real cost. The limiter must hold
$\hat{c}$ against the budget on the way in and give back $\hat{c} - c$ on the way out.
Reserving too much throttles people for no reason. Reserving too little lets spending go
over. If you set $\hat{c}$ at the $q$-th percentile of the cost distribution, the expected
over-reservation is

$$ \mathbb{E}[\hat{c} - c] \;=\; F^{-1}(q) - \mathbb{E}[c] $$ (eq:cost-limits-need-a-reservation)

So choosing the reservation is itself a percentile choice. It has the same shape as every
other tail decision in this part of the book.

For authorization, let the agent have tools $t$. Each needs a scope $\sigma(t)$ (a named
permission), is used with frequency $f_t$, and has blast radius $\beta_t$. Let $h_{\sigma}$
be the share of users who hold scope $\sigma$. Under a service account, the agent holds
$\bigcup_t \sigma(t)$ (every scope combined) on every request. So the expected blast radius
the agent can reach but the invoking user cannot is

$$ E \;=\; \sum_t f_t\,\beta_t\,(1 - h_{\sigma(t)}), \qquad \text{over-permission} = \frac{E}{\sum_t f_t \beta_t} $$ (eq:delegation-moves-the-check)

Under *token passthrough*, where the agent presents the user's own token, the agent holds
exactly the user's scopes, so $E = 0$.

## 6. Mathematical Foundation

{{eq:delegation-moves-the-check}} has a structure that tells you what to do about it. It is
not the structure the usual security conversation assumes.

The exposure of each tool, $e_t = f_t\beta_t(1 - h_{\sigma(t)})$, is a product of three
terms that are **negatively correlated in practice**: when one is big, the others tend to be
small. Tools with a large blast radius are used rarely and held by few users. Tools used all
the time have a small blast radius and almost everyone is allowed to use them. So $e_t$ is
dominated by a few tools in the middle. They are rare enough that few users hold the scope,
common enough to show up in real traffic, and destructive enough to matter.

That concentration is what makes removing tools so effective. Removing the top-$k$ tools by
$e_t$ cuts over-permission by

$$ \frac{\sum_{t \in \text{top-}k} e_t}{\sum_t e_t} \quad \text{while affecting} \quad \sum_{t \in \text{top-}k} f_t \;\text{of traffic} $$ (eq:fewer-tools-beats-better-credentials)

Because $e_t$ and $f_t$ are negatively correlated, the top part of the fraction is large
while the traffic affected is small. {{sec:9-practical-example}} finds **65%** of exposure in
two tools that appear in only **7%** of requests. In plain words: two-thirds of the risk sits
in tools used by about one request in fourteen.

*Row-level filtering*, the usual partial fix, has the opposite profile. It hides rows a user
should not see. It works where permission can be written as a rule over rows, such as reads
from a table with an owner column. It does not work for writes, directory lookups, or
anything whose permission model is not shaped like rows. Write $\phi_t$ for the share that
can be filtered:

$$ E_{\text{filtered}} \;=\; \sum_t f_t\,\beta_t\,(1 - h_{\sigma(t)})(1 - \phi_t) $$

Since $\phi_t \approx 0$ exactly for the high-$\beta_t$ write tools, filtering removes the
small terms and leaves the large ones. **The tools it cannot protect are the ones that
mattered.** That is why it moves over-permission only from **50.8%** to **43.6%**.

## 7. Internal Mechanics

**Why the reservation must be per request, not per window.** A budget check at the window
level lets a request in when the window has room. That is the moment just before an
expensive generation starts. By the time the cost is known, the money is spent. The
reservation in {{eq:cost-limits-need-a-reservation}} has to be taken when the request is
admitted, and held for the request's whole life. That makes the limiter *stateful* (it must
remember things) in a way a request counter is not. And that memory has to survive a process
restart. Otherwise, every deploy wipes the budget clean.

**Bursts and window length.** A cost budget per minute and one per hour are not the same
control, even when they allow the same average spending. The shorter window limits the
damage at any moment, but it rejects honest bursts. The longer one absorbs bursts, but it
allows an hour of runaway spending before it reacts. The agent workload in the listing is
bursty by nature: a document arrives, and thirty expensive calls follow within a minute. So
the honest design uses two budgets on different timescales. The short one is sized to protect
capacity, and the long one is sized to protect the bill. They fail in different ways and you
need both. Teams often lose this argument to a wish for a single number.

**The cost model is a moving part.** A cost limiter needs a price per token, and that price
changes when the model changes. Every tenant's effective rate limit then changes too, with no
configuration edit and no deploy that anyone would link to the complaints that follow. Fixing
the limiter's cost model separately from the serving model, and giving it version numbers, is
the difference between a limiter and a mystery.

**Where identity is actually lost.** In {{cite:mcp2026spec}}'s *stateless* request model,
each call stands alone. So the identity that travels with a call is whatever the caller put
in it. There is no session tied to a connection that quietly carries the original user
along. {{cite:hou2025mcp}} and related work describe this as the central authorization
question for tool protocols. The practical result is that **identity loss happens at exactly
one hop and it is a coding decision**. It is not something that just emerges from the
architecture.

**Background work is the hard case for passthrough.** An agent that keeps working after the
user's session ends has no user token to show. There are two honest designs. You can refuse
background work. Or you can create a narrowly scoped borrowed credential when the session
starts, with a clear expiry time and a clear list of allowed tools. That second option is the
per-tool exchanged token row in {{sec:9-practical-example}}, and it is why that row costs
**6.8×**.

**Tool count is an authorization variable.** {{cite:qin2023toolllm}}'s work on large tool
collections treats the number of tools as a question of capability. Under
{{eq:delegation-moves-the-check}} it is also a question of permission. Each added tool widens
the service account's combined set of rights. That widening is permanent, while the tool's
usefulness may not be.

**Correlated misuse.** {{cite:cemri2025mast}}'s list of failure types shows that agent
failures cluster. An agent tricked into one wrong tool call is likely to make several. So you
should read over-permission as a *joint* exposure, not one call at a time. That makes the
concentration in {{eq:fewer-tools-beats-better-credentials}} more useful to act on, not less.

## 8. Implementation

The first listing measures both sides of the rate-limiting dilemma and prices the cost-based
alternative.

```python {tier=A name=bz1}
"""A request-count rate limit cannot bound cost when requests are not equivalent.

Rate limiting assumes a request is a unit of work. ch:sd-architecture found that
assumption broken -- one request can cost forty times another -- and a limiter built
on the broken assumption fails in a specific way.

To bound worst-case spend with a request limit you must set it for the most expensive
request, which starves everyone sending cheap ones. To be fair to typical users you
must set it for the average, which admits a runaway
(eq:count-limits-cannot-bound-cost).

This listing measures both horns and prices the alternative.
"""
# A user population. (label, share of users, requests/min they want,
#                     mean cost per request, cost spread)
USERS = [
    ("light interactive",   0.62,  4.0,   1.0,  0.4),
    ("heavy interactive",   0.24, 11.0,   2.8,  1.6),
    ("document workload",   0.11,  6.0,  14.0, 11.0),
    ("agent workload",      0.03, 25.0,  38.0, 34.0),
]
COST_CEILING = 260.0    # cost units per minute the system can afford per tenant


def cost_wanted(u):
    return u[2] * u[3]


def peak_cost(u):
    """What this user costs when their requests land at the expensive end."""
    return u[2] * (u[3] + 2.0 * u[4])


print("Four user profiles. The cost of a request varies within a profile as well")
print("as between them.")
print()
print(f"{'profile':>20}{'share':>8}{'req/min':>10}{'cost/req':>11}"
      f"{'spread':>9}{'cost/min':>11}{'peak':>9}")
print("-" * 78)
for u in USERS:
    print(f"{u[0]:>20}{u[1]:>8.0%}{u[2]:>10.1f}{u[3]:>11.1f}{u[4]:>9.1f}"
          f"{cost_wanted(u):>11.1f}{peak_cost(u):>9.1f}")

worst_unit = max(u[3] + 2.0 * u[4] for u in USERS)
print()
print(f"most expensive single request: {worst_unit:.1f} cost units")
print(f"cheapest typical request:      {USERS[0][3]:.1f} cost units")
print(f"heterogeneity:                 {worst_unit / USERS[0][3]:.0f}x")

print()
print()
print("A request-count limit set to bound worst-case cost at %.0f per minute."
      % COST_CEILING)
print("The limit must assume every request is the most expensive kind.")
print()
SAFE_RPM = COST_CEILING / worst_unit
print(f"limit = {COST_CEILING:.0f} / {worst_unit:.1f} = {SAFE_RPM:.1f} requests/min")
print()
print(f"{'profile':>20}{'wants req/min':>16}{'allowed':>10}{'served':>10}"
      f"{'throttled':>12}")
print("-" * 68)
starve = {}
for u in USERS:
    served = min(u[2], SAFE_RPM)
    thr = 1.0 - served / u[2]
    starve[u[0]] = thr
    print(f"{u[0]:>20}{u[2]:>16.1f}{SAFE_RPM:>10.1f}{served:>10.1f}"
          f"{thr:>12.0%}")

weighted_starve = sum(u[1] * starve[u[0]] for u in USERS)
print()
print(f"population-weighted throttling: {weighted_starve:.0%} of requested traffic")

print()
print()
print("Now a request-count limit set fairly -- at what a typical user needs.")
print("Cost is no longer bounded.")
print()
FAIR_RPM = 12.0
print(f"limit = {FAIR_RPM:.0f} requests/min (covers the 86% of users who are")
print("interactive)")
print()
print(f"{'profile':>20}{'allowed req/min':>18}{'typical cost':>15}"
      f"{'peak cost':>12}{'vs ceiling':>13}")
print("-" * 78)
over = {}
for u in USERS:
    allowed = min(u[2], FAIR_RPM)
    typ = allowed * u[3]
    pk = allowed * (u[3] + 2.0 * u[4])
    over[u[0]] = pk / COST_CEILING
    print(f"{u[0]:>20}{allowed:>18.1f}{typ:>15.1f}{pk:>12.1f}"
          f"{pk / COST_CEILING:>12.2f}x")

print()
print()
print("The two horns, side by side. Neither request-count limit does both jobs.")
print()
print(f"{'limit':>26}{'throttling':>13}{'worst-case cost':>18}"
      f"{'bounds cost':>14}{'fair':>7}")
print("-" * 78)
for label, rpm in (("safe (%.1f req/min)" % SAFE_RPM, SAFE_RPM),
                   ("fair (%.0f req/min)" % FAIR_RPM, FAIR_RPM)):
    thr = sum(u[1] * (1.0 - min(u[2], rpm) / u[2]) for u in USERS)
    wc = max(min(u[2], rpm) * (u[3] + 2.0 * u[4]) for u in USERS)
    print(f"{label:>26}{thr:>13.0%}{wc:>18.1f}"
          f"{('yes' if wc <= COST_CEILING else 'no'):>14}"
          f"{('yes' if thr < 0.10 else 'no'):>7}")

print()
print()
print("A cost-based limiter instead: spend a budget of %.0f cost units per minute,"
      % COST_CEILING)
print("charging each request what it actually costs.")
print()
print(f"{'profile':>20}{'cost/min wanted':>18}{'budget':>10}{'served':>10}"
      f"{'throttled':>12}")
print("-" * 70)
cost_starve = {}
for u in USERS:
    want = cost_wanted(u)
    served_cost = min(want, COST_CEILING)
    thr = 1.0 - served_cost / want
    cost_starve[u[0]] = thr
    print(f"{u[0]:>20}{want:>18.1f}{COST_CEILING:>10.1f}{served_cost:>10.1f}"
          f"{thr:>12.0%}")

cost_weighted = sum(u[1] * cost_starve[u[0]] for u in USERS)
cost_worst = COST_CEILING
print()
print(f"population-weighted throttling: {cost_weighted:.0%}")
print(f"worst-case cost per tenant:     {cost_worst:.0f} (bounded by construction)")

print()
print()
print("All three, on the two questions a limiter has to answer.")
print()
print(f"{'limiter':>26}{'throttling':>13}{'worst-case cost':>18}"
      f"{'bounds cost':>14}{'fair':>7}")
print("-" * 78)
rows = [
    ("count, safe", weighted_starve,
     max(min(u[2], SAFE_RPM) * (u[3] + 2.0 * u[4]) for u in USERS)),
    ("count, fair", sum(u[1] * (1.0 - min(u[2], FAIR_RPM) / u[2]) for u in USERS),
     max(min(u[2], FAIR_RPM) * (u[3] + 2.0 * u[4]) for u in USERS)),
    ("cost-based", cost_weighted, cost_worst),
]
for label, thr, wc in rows:
    print(f"{label:>26}{thr:>13.0%}{wc:>18.1f}"
          f"{('yes' if wc <= COST_CEILING + 0.5 else 'no'):>14}"
          f"{('yes' if thr < 0.10 else 'no'):>7}")

print(f"""
The heterogeneity number is what breaks the usual design. The most expensive request
in this population costs {worst_unit:.1f} units and the cheapest typical one costs
{USERS[0][3]:.1f} -- a spread of **{worst_unit / USERS[0][3]:.0f} times** within a
single service. A request-count limiter has one number to set and that spread has to
fit inside it.

Set it safely and the arithmetic is brutal. Bounding spend at {COST_CEILING:.0f}
units a minute requires assuming every request is the most expensive kind, which
gives {SAFE_RPM:.1f} requests per minute. That throttles the light interactive
users -- who want {USERS[0][2]:.0f} requests a minute and cost
{cost_wanted(USERS[0]):.1f} units doing it -- by {starve['light interactive']:.0%},
and throttles {weighted_starve:.0%} of all requested traffic.

Look at what that means for the light users specifically. They are throttled
{starve['light interactive']:.0%} while consuming {cost_wanted(USERS[0]):.1f} units a
minute against a {COST_CEILING:.0f} unit budget -- **{cost_wanted(USERS[0]) / COST_CEILING:.1%}
of the ceiling the limit exists to protect.** The limit that stopped them was computed
from a request none of them will ever send.

Set it fairly and the cost bound evaporates. At {FAIR_RPM:.0f} requests a minute the
interactive users are served properly, and the agent workload -- {USERS[3][1]:.0%} of
users -- reaches {over['agent workload']:.2f} times the cost ceiling at peak
(eq:count-limits-cannot-bound-cost). One tenant on one plan can spend several times
what the plan was priced for, and the limiter records no violation because no
violation occurred.

That is the shape of the failure: **a request-count limiter is either unfair or
unbounded, and which one you get depends on a number set once by whoever configured
it.** There is no value that does both jobs, because the quantity being limited is
not the quantity being protected.

The cost-based limiter closes it by construction. Charging each request what it
actually costs and spending a budget of {COST_CEILING:.0f} units a minute throttles
{cost_weighted:.0%} of traffic -- against {weighted_starve:.0%} for the safe count
limit -- while bounding worst-case spend at exactly {cost_worst:.0f}, because the
bound IS the mechanism rather than an inference from one.

The light users are no longer throttled at all: at {cost_wanted(USERS[0]):.1f} units
a minute they are nowhere near a {COST_CEILING:.0f} budget, and their consumption is
priced correctly rather than assumed to be worst-case.

Two implementation notes follow from that, and both are awkward. The first is that
the cost of a request is not known when it arrives -- generation cost depends on
output length, which ch:sd-async established is unknown at admission. So a cost
limiter must either reserve a pessimistic amount and refund the difference, or admit
the request and charge afterwards, running slightly over budget by design.

The second is that a cost limiter needs a cost model, and a cost model is a thing that
drifts. When the model changes, the price per token changes, and every tenant's
effective rate limit changes with it -- silently, with no configuration edit and no
deployment anyone would connect to the resulting complaints.""")
```

## 9. Practical Example

Here are four user profiles within one service:

```
             profile   share   req/min   cost/req   spread   cost/min     peak
------------------------------------------------------------------------------
   light interactive     62%       4.0        1.0      0.4        4.0      7.2
   heavy interactive     24%      11.0        2.8      1.6       30.8     66.0
   document workload     11%       6.0       14.0     11.0       84.0    216.0
      agent workload      3%      25.0       38.0     34.0      950.0   2650.0
```

The most expensive single request costs **106.0** units. The cheapest typical one costs
**1.0**. That is **106×** *heterogeneity* (difference in cost) inside one service, and a
request-count limiter has one number to cover it.

To cap spending at 260 units/minute, you must assume every request is the most expensive
kind. That gives **2.5** requests/minute:

```
             profile   wants req/min   allowed    served   throttled
--------------------------------------------------------------------
   light interactive             4.0       2.5       2.5         39%
   heavy interactive            11.0       2.5       2.5         78%
   document workload             6.0       2.5       2.5         59%
      agent workload            25.0       2.5       2.5         90%
```

**52%** of all requested traffic is throttled. The light users are throttled **39%** while
using 4.0 units a minute against a 260-unit budget. That is **1.5%** of the ceiling the limit
exists to protect. The limit that stopped them was computed from a request none of them will
ever send.

Now set it fairly, at 12 requests/minute:

```
             profile   allowed req/min   typical cost   peak cost   vs ceiling
------------------------------------------------------------------------------
   light interactive               4.0            4.0         7.2        0.03x
   heavy interactive              11.0           30.8        66.0        0.25x
   document workload               6.0           84.0       216.0        0.83x
      agent workload              12.0          456.0      1272.0        4.89x
```

The agent workload, which is **3%** of users, reaches **4.89×** the cost ceiling at peak
({{eq:count-limits-cannot-bound-cost}}). The limiter records no violation, because none
happened under its rules.

Here are all three designs together:

```
                   limiter   throttling   worst-case cost   bounds cost   fair
------------------------------------------------------------------------------
               count, safe          52%             260.0           yes     no
               count, fair           2%            1272.0            no    yes
                cost-based           2%             260.0           yes    yes
```

**A request-count limiter is either unfair or unbounded.** Which one you get depends on a
number set once by whoever configured it. The cost-based limiter throttles only **2%**,
matching the fair count limit, while capping spending at exactly **260**. It does this
because the cap is the mechanism itself, not something inferred from another number.

```mermaid {#fig:limiter caption="A count limiter has one setting and two jobs. Bounding cost forces it to the worst-case request; being fair forces it to typical demand. The ranges are disjoint whenever heterogeneity is large."}
flowchart TD
  A["one request-count limit"] --> B["set for worst-case request<br/>2.5 req/min"]
  A --> C["set for typical user<br/>12 req/min"]
  B --> D["cost bounded<br/>52% throttled"]
  C --> E["2% throttled<br/>4.89x ceiling"]
  F["cost-based limit<br/>260 units/min"] --> G["cost bounded<br/>2% throttled"]
```

The second listing turns to delegated authority, meaning the power an agent borrows to act
for a user.

```python {tier=A name=ca2}
"""When an agent acts for a user, the permission check moves to the wrong boundary.

A user calls an API. The API runs an agent. The agent calls tools. The tools touch
data. Somewhere in that chain a decision gets made about what is allowed, and WHERE
it gets made determines how much authority the user effectively gains.

The convenient implementation gives the agent a service account -- one identity with
enough permission to serve any user. Every request then runs with the union of every
user's rights, and the only thing preventing one user's request from reaching another
user's data is the model choosing not to
(eq:delegation-moves-the-check).

This listing measures the over-permission each delegation design produces, against
what it costs to build.
"""
# Tools the agent can call, and what each needs.
# (tool, scope required, share of requests using it, blast radius if misused)
TOOLS = [
    ("search_documents",   "docs:read",      0.91,  40.0),
    ("read_document",      "docs:read",      0.74,  40.0),
    ("list_users",         "dir:read",       0.12, 120.0),
    ("send_message",       "msg:write",      0.09, 260.0),
    ("update_record",      "crm:write",      0.06, 900.0),
    ("run_report",         "analytics:read", 0.04, 310.0),
    ("delete_document",    "docs:delete",    0.01, 1400.0),
]

# What a typical individual user is actually entitled to.
# Share of users holding each scope.
ENTITLED = {
    "docs:read":      0.98,
    "dir:read":       0.34,
    "msg:write":      0.55,
    "crm:write":      0.12,
    "analytics:read": 0.09,
    "docs:delete":    0.04,
}

DESIGNS = [
    # (name, effective scope per request, engineering cost, audit fidelity)
    ("service account",        "union",     1.0, 0.15),
    ("service account + row filter", "union-filtered", 2.4, 0.35),
    ("token passthrough",      "user",      4.1, 0.95),
    ("per-tool exchanged token", "user-tool", 6.8, 1.00),
]


def over_permission(design):
    """Expected share of a request's tool calls the agent could make that the
    invoking user could not make directly, weighted by blast radius."""
    total = 0.0
    excess = 0.0
    for tool, scope, freq, blast in TOOLS:
        held = ENTITLED[scope]
        total += freq * blast
        if design == "union":
            # The agent holds every scope regardless of the user.
            excess += freq * blast * (1.0 - held)
        elif design == "union-filtered":
            # Row filtering catches data the user cannot see, but only where a
            # row-level owner exists. Writes and directory calls have no owner
            # column to filter on.
            filterable = 0.6 if scope.endswith(":read") else 0.0
            excess += freq * blast * (1.0 - held) * (1.0 - filterable)
        elif design == "user":
            # The user's own token is presented; nothing is gained.
            excess += 0.0
        elif design == "user-tool":
            excess += 0.0
    return excess, total


print("Seven tools an agent can call, with what each requires and what a misuse")
print("would reach.")
print()
print(f"{'tool':>20}{'scope':>18}{'used in':>10}{'blast radius':>15}"
      f"{'users holding':>15}")
print("-" * 78)
for tool, scope, freq, blast in TOOLS:
    print(f"{tool:>20}{scope:>18}{freq:>10.0%}{blast:>15.0f}"
          f"{ENTITLED[scope]:>15.0%}")

print()
print()
print("A service account needs the union of every scope, because it must be able")
print("to serve any user. That is what every request then runs with.")
print()
union = sorted(set(s for _, s, _, _ in TOOLS))
print(f"scopes in the union:  {len(union)}")
print(f"scopes a median user holds: "
      f"{sum(1 for s in union if ENTITLED[s] >= 0.5)}")
print()
print(f"{'scope':>18}{'in union':>11}{'users holding':>16}"
      f"{'granted to':>14}")
print("-" * 59)
for s in union:
    print(f"{s:>18}{'yes':>11}{ENTITLED[s]:>16.0%}{1.0:>13.0%}")

print()
print()
print("Over-permission by design: the share of blast radius the agent can reach")
print("that the invoking user could not reach directly.")
print()
print(f"{'design':>30}{'over-permission':>18}{'eng cost':>11}"
      f"{'audit fidelity':>17}")
print("-" * 76)
res = {}
for name, mode, cost, audit in DESIGNS:
    ex, tot = over_permission(mode)
    res[name] = (ex / tot, cost, audit, ex)
    print(f"{name:>30}{ex / tot:>18.1%}{cost:>10.1f}x{audit:>17.0%}")

print()
print()
print("Where the over-permission sits, under a service account. Ranked by")
print("exposure, which is frequency times blast radius times the share of users")
print("who could NOT do it themselves.")
print()
print(f"{'tool':>20}{'used in':>10}{'blast':>9}{'lacking':>10}"
      f"{'exposure':>12}{'share of total':>17}")
print("-" * 78)
ex_total = over_permission("union")[0]
rows = []
for tool, scope, freq, blast in TOOLS:
    e = freq * blast * (1.0 - ENTITLED[scope])
    rows.append((tool, freq, blast, 1.0 - ENTITLED[scope], e))
rows.sort(key=lambda r: -r[4])
for tool, freq, blast, lack, e in rows:
    print(f"{tool:>20}{freq:>10.0%}{blast:>9.0f}{lack:>10.0%}"
          f"{e:>12.1f}{e / ex_total:>17.0%}")

print()
print()
print("The cheap partial fix: remove the two highest-exposure tools from the")
print("agent's set and require a human to invoke them directly.")
print()
drop = [rows[0][0], rows[1][0]]
kept = [t for t in TOOLS if t[0] not in drop]
kept_ex = sum(f * b * (1.0 - ENTITLED[s]) for _, s, f, b in
              [(t[0], t[1], t[2], t[3]) for t in kept])
kept_tot = sum(f * b for _, _, f, b in
               [(t[0], t[1], t[2], t[3]) for t in kept])
print(f"removed: {drop[0]}, {drop[1]}")
print()
print(f"{'configuration':>34}{'over-permission':>18}{'requests affected':>20}")
print("-" * 72)
affected = sum(t[2] for t in TOOLS if t[0] in drop)
print(f"{'service account, all seven tools':>34}"
      f"{res['service account'][0]:>18.1%}{0.0:>20.0%}")
print(f"{'service account, five tools':>34}{kept_ex / kept_tot:>18.1%}"
      f"{affected:>20.0%}")
print(f"{'token passthrough, all seven':>34}"
      f"{res['token passthrough'][0]:>18.1%}{0.0:>20.0%}")

print(f"""
The union table is the whole problem stated once. Serving any user requires
{len(union)} scopes, and a median user holds
{sum(1 for s in union if ENTITLED[s] >= 0.5)} of them. Every request therefore
executes with authority that most of the people making requests do not have.

Under a service account, **{res['service account'][0]:.1%} of the blast radius the
agent can reach is unreachable by the user who invoked it**
(eq:delegation-moves-the-check). The only thing standing between a request and that
authority is the model deciding not to use it -- which ch:ag-security established is
not a security control, because a model's decision is exactly what prompt injection
targets.

Row-level filtering is the usual mitigation and it recovers less than it appears to.
It drops over-permission from {res['service account'][0]:.1%} to
{res['service account + row filter'][0]:.1%}, because filtering works on reads with
an owner column and does not work on writes, on directory lookups, or on anything
whose authorisation is not expressible as a row predicate. **The tools it cannot
protect are the ones with the largest blast radius**, which is the opposite of the
distribution you want a partial mitigation to have.

Token passthrough takes it to {res['token passthrough'][0]:.1%} -- the agent can do
exactly what the user can do -- at {res['token passthrough'][1]:.1f} times the
engineering cost and with audit fidelity rising from
{res['service account'][2]:.0%} to {res['token passthrough'][2]:.0%}. That second
column matters more than it looks: under a service account, the audit log records
that the service account read a document, which is true and useless.

The exposure ranking is where this becomes actionable, because the distribution is
not flat. `{rows[0][0]}` accounts for {rows[0][4] / ex_total:.0%} of all
over-permission and is used in {rows[0][1]:.0%} of requests;
`{rows[1][0]}` accounts for {rows[1][4] / ex_total:.0%}. Together those two are
{(rows[0][4] + rows[1][4]) / ex_total:.0%} of the exposure and appear in
{affected:.0%} of traffic.

So the cheap intervention is available before the expensive one. Removing those two
tools from the agent's set -- requiring a human to invoke them directly -- takes
over-permission from {res['service account'][0]:.1%} to {kept_ex / kept_tot:.1%}
while affecting {affected:.0%} of requests -- **closing
{(res['service account'][0] - kept_ex / kept_tot) / res['service account'][0]:.0%} of
the gap to full passthrough by editing a list**, against
{res['token passthrough'][1]:.1f} times the engineering cost for the remainder.

**The agent's effective authority is a design variable, and the cheapest way to
reduce it is to give the agent fewer tools rather than better credentials.** That is
worth stating plainly because the instinct runs the other way: teams add tools to
make the agent more capable, and reach for a delegation rewrite only once the
security review objects.

The general form is ch:mcp-security's boundary question arriving as an API design
decision. An authorisation check is only meaningful at a boundary where the identity
of the principal is still known, and every hop that replaces a user identity with a
service identity erases the information the check needed. **Authority is not lost
gradually across a call chain; it is lost at exactly one hop**, and which hop that is
is a choice.""")
```

Here are seven tools, with what each needs and what misusing it could reach:

```
                tool             scope   used in   blast radius  users holding
------------------------------------------------------------------------------
    search_documents         docs:read       91%             40            98%
       read_document         docs:read       74%             40            98%
          list_users          dir:read       12%            120            34%
        send_message         msg:write        9%            260            55%
       update_record         crm:write        6%            900            12%
          run_report    analytics:read        4%            310             9%
     delete_document       docs:delete        1%           1400             4%
```

Serving any user needs **6** scopes. A median user holds **2**. So every request under a
service account runs with authority that most of the people sending requests do not have.

```
                        design   over-permission   eng cost   audit fidelity
----------------------------------------------------------------------------
               service account             50.8%       1.0x              15%
  service account + row filter             43.6%       2.4x              35%
             token passthrough              0.0%       4.1x              95%
      per-tool exchanged token              0.0%       6.8x             100%
```

Under a service account, **50.8%** of the reachable blast radius is out of reach for the
user who asked ({{eq:delegation-moves-the-check}}). Row-level filtering, the usual fix, gets
only to **43.6%**. It works on reads from tables with an owner column. It does not work on
writes, directory lookups, or anything that cannot be written as a rule over rows. **The
tools it cannot protect are the ones with the largest blast radius.**

Note the audit column. *Audit fidelity* is how well the log shows who really did something.
Under a service account it is **15%**: the log records that *the service account* read a
document. That is true, and useless.

Here is where the exposure actually sits:

```
                tool   used in    blast   lacking    exposure   share of total
------------------------------------------------------------------------------
       update_record        6%      900       88%        47.5              51%
     delete_document        1%     1400       96%        13.4              14%
          run_report        4%      310       91%        11.3              12%
        send_message        9%      260       45%        10.5              11%
          list_users       12%      120       66%         9.5              10%
    search_documents       91%       40        2%         0.7               1%
       read_document       74%       40        2%         0.6               1%
```

`update_record` alone is **51%** of all over-permission, yet it appears in only **6%** of
requests. The two most-used tools together are **2%**.

```
                     configuration   over-permission   requests affected
------------------------------------------------------------------------
  service account, all seven tools             50.8%                  0%
       service account, five tools             28.1%                  7%
      token passthrough, all seven              0.0%                  0%
```

Removing the two highest-exposure tools takes over-permission from **50.8%** to **28.1%**,
while affecting **7%** of requests. That closes **45%** of the gap to full passthrough just by
editing a list ({{eq:fewer-tools-beats-better-credentials}}). Closing the rest costs **4.1×**
the engineering effort.

## 10. Production Considerations

Limit on cost, and reserve cautiously when a request is admitted. The reservation percentile
is a real decision, with the same shape as every other tail choice in this part. The p90 of
the cost distribution (the cost that 90% of requests stay under) is a sensible default.

Give the limiter's cost model its own version, separate from the serving model. Treat a
change to it as a change to every tenant's limit, because that is what it is.

Keep a request-count limit as well, set generously. It is not a cost control, but it is a
good control against abuse, and the two kinds of failure are different.

Tell customers what the cost unit is. A limit written in requests is easy to understand and
wrong. A limit written in cost units is correct and needs explaining. Systems that hide the
unit get support requests in proportion to how much their costs vary.

Rank tools by $f_t\beta_t(1 - h_\sigma)$ before you design a delegation model. It is a
spreadsheet and takes an hour. It usually finds a change that closes half the gap for no
engineering cost.

Carry the user's identity to the tool boundary whenever the user started the request. Treat
background work as a separate case with its own clear scope, not as the reason to skip this.

Log the user who asked, not the account that ran the call. An audit fidelity of **15%** means
the security team cannot answer the first question they will be asked: who did this?

## 11. Common Mistakes

**Rate limiting on request count.** This cannot cap cost when costs differ. No setting does
both jobs.

**Charging cost afterwards without reserving.** This lets in the overspending you were trying
to prevent.

**Treating row-level filtering as a delegation model.** It protects the tools that did not
need protecting.

**Adding tools without re-checking the service account's combined rights.** Each tool widens
authority permanently.

**Relying on the model to say no.** {{ch:ag-security}} showed this is not a control.
{{eq:delegation-moves-the-check}} measures how much it is being trusted to cover.

**Auditing the service account.** This records something true and useless.

## 12. Failure Modes

**Silent limit shift on model change.** The cost model changes, so every tenant's effective
limit changes, and no configuration was edited.

**Reservation leak.** Reservations that are not released when an error occurs pile up. In the
end a tenant is throttled to zero while sending no traffic.

**Confused deputy via agent.** A user tricks the agent into using a scope the user does not
hold. (A *confused deputy* is a trusted program misused by someone with less power.) Every
log entry shows the service account acting normally.

**Background-work scope creep.** A credential created for background work outlives its
purpose and becomes a second service account.

**Throttling inversion.** Under a count limit, cheap high-volume users are throttled while an
expensive user is let in. The failure is invisible because both are within policy.

## 13. Alternatives

**Token bucket on tokens rather than cost.** A *token bucket* is a classic limiter that refills
an allowance at a steady rate. Counting model tokens instead of full cost is simpler than a
complete cost model, and it captures most of the difference between requests, since token
count is the biggest cost term. It loses accuracy where tools or retrieval are the main cost.

**Hard spending caps per tenant, with a hard cut-off.** This caps cost absolutely, but it
gives a worse experience than throttling. It is suitable as a safety net under a limiter, not
as the limiter itself.

**Admission by predicted cost.** Use a classifier to estimate cost before serving, so you do
not need a reservation. This swaps over-throttling from the reservation for prediction
errors. The discussion of predicting output length in {{ch:sd-async}} applies without change.

**Capability-scoped agents.** Run several narrow agents with separate tool sets instead of
one broad agent, so the combined set of rights is never formed. This attacks
{{eq:delegation-moves-the-check}} at its root, at the cost of more complex routing.

**A human in the loop for high-exposure tools.** This is the fix that
{{eq:fewer-tools-beats-better-credentials}} prices. It is the cheapest one available, and it
is right whenever the share of affected traffic is small.

## 14. Evaluation

Measure throttling for each group of users, not as one overall number. An overall throttling
rate hides the inversion where cheap users are the ones being stopped.

Report the worst real spending per tenant per window against the ceiling. A count limiter
cannot cap this number. A cost limiter caps it by design.

Measure how accurate reservations are, meaning the distribution of $\hat{c} - c$. Tune the
percentile against the over-throttling you actually see.

Compute over-permission from real entitlement data, not from guesses. The $h_\sigma$ values
dominate {{eq:delegation-moves-the-check}}, and they are the input people guess most often.

Check whether the user who asked appears in tool-call logs. This is a yes-or-no question with
a big security consequence, and it takes one query to answer.

## 15. Advanced Concepts

The two halves of this chapter affect each other in a way worth noting. A cost-based limiter
needs to assign cost to a *principal* (the person or account responsible). Under a service
account there is only one principal. **A system that has lost user identity at the agent
boundary cannot rate-limit per user either.** The same hop that broke authorization also broke
the ability to say who spent what. Teams usually discover this second consequence months after
accepting the first.

The over-permission model treats each tool call on its own, and that understates the risk in
a specific way. An agent that can both `search_documents` and `send_message` can *exfiltrate*
(smuggle data out). It reads something the user could not see, then sends it somewhere the
user could not reach. Neither tool alone is the problem. The *combination* is. Formally, you
should compute exposure over pairs of tools the agent can reach, not over single tools. That
raises the count from $|T|$ to $O(|T|^2)$ and changes which removals work best.
{{sec:19-research-questions}} returns to this.

A second interaction concerns what happens when a limiter throttles an agent in the middle of
a task. In a normal API, a rejected request is just a rejected request. But a rejected tool
call halfway through an agent's plan leaves half-done work. By the reasoning of
{{ch:as-state-machines}}, that half-done work may not be safe to resume. So a limiter that
throttles at the tool boundary is really making a correctness decision, dressed up as a
capacity decision. The cleaner design admits or rejects a whole *task* by reserving its
estimated total cost at the start. That is harder, because the estimate covers an unknown
number of steps. But it keeps rejection at a point where nothing has happened yet. This is
the same admission-versus-scheduling distinction that {{ch:sd-async}} reached from the
queueing side, and it ends in the same place: the lever worth having is at admission.

The reservation policy in {{eq:cost-limits-need-a-reservation}} also interacts with the
queueing result in {{ch:sd-async}}. Reserving at the p90 of cost means holding budget that is
usually not spent. That lowers how many requests can run at once. So an aggressive reservation
policy is also a cut in capacity. The two should be tuned together, not separately by
different teams.

## 16. Connection to Previous Chapters

{{eq:three-properties-break-the-stack}} from {{ch:sd-architecture}} listed the techniques that
break when costs differ widely. Rate limiting was not on that list and should have been. This
chapter adds the missing row.

{{eq:variance-not-mean-drives-wait}} from {{ch:sd-async}} and
{{eq:count-limits-cannot-bound-cost}} are two results of one spread of costs. One shows up in
the queue, the other at the gate.

{{eq:semantic-failure-has-no-instrument}} appears again in the audit column. A log that
faithfully records the wrong principal is accurate and useless.

{{ch:ag-security}} and {{ch:mcp-security}} showed that a model obeying the rules is not a
control. {{eq:delegation-moves-the-check}} measures how much is being asked of it.

## 17. Exercises

1. Work out the level of cost difference above which no request-count limit can meet both a
   given ceiling and a given fairness target.

2. Extend the first listing with a reservation policy at the p75, p90, and p99 of cost. Plot
   over-throttling against overspending.

3. Compute over-permission for a tool set you work with, using real entitlement rates. Which
   two tools dominate?

4. Change the second listing to compute exposure over *pairs* of tools rather than single
   tools. Does the ranking change?

5. Design the background-work credential for an agent you know. Give its scope, its expiry,
   and what cancels it.

## 18. Interview Questions

1. Our rate limit is 100 requests per minute, and our bill is three times the forecast.
   Explain how both can be true.

2. Why can a cost-based limiter not simply charge after the request completes?

3. An agent uses a service account. What security property have you given up, and what is
   standing in for it?

4. We added row-level filtering, and over-permission barely moved. Why?

5. You have one sprint. Would you spend it on token passthrough or on shrinking the tool set?
   What number would you look at to decide?

## 19. Research Questions

1. On real tool sets, how much do combinations of tools raise measured over-permission above
   the per-tool figure?

2. Can you predict a request's cost well enough at admission to replace reservation? What does
   the prediction error cost compared with over-reservation?

3. Is there a delegation design with passthrough's security properties and clearly less than
   **4.1×** the engineering cost?

4. How should you weight exposure when tool failures are correlated ({{cite:cemri2025mast}})
   rather than independent?

## 20. Chapter Summary

A request-count rate limiter has one setting and two jobs. With **106×** difference in cost
inside one service, capping spending needs a 2.5 requests/minute limit. That throttles **52%**
of traffic, including light users who use only **1.5%** of the ceiling. A fair 12
requests/minute limit instead lets one tenant reach **4.89×** the ceiling with no violation
recorded ({{eq:count-limits-cannot-bound-cost}}).

A cost-based limiter throttles only **2%** and keeps spending capped at exactly the ceiling,
because the cap is the mechanism. Its complication is that cost is unknown at admission, so
it needs a reservation and a refund ({{eq:cost-limits-need-a-reservation}}).

When an agent runs under a service account, **50.8%** of the blast radius it can reach is out
of reach for the user who asked ({{eq:delegation-moves-the-check}}). Audit fidelity is only
**15%**. Row-level filtering gets only to **43.6%**, because it protects reads and not the
high-blast-radius writes.

Exposure is concentrated. `update_record` is **51%** of it, while appearing in only **6%** of
requests. Removing the two worst tools takes over-permission to **28.1%**. That is **45%** of
the way to full passthrough, just by editing a list, compared with **4.1×** the engineering
cost for the rest ({{eq:fewer-tools-beats-better-credentials}}).

Both halves also share a lesson. In each case, the system was set up with a number that felt
like the right control: requests per minute, or a service account's list of scopes. And in
each case, the number was a *proxy*, a stand-in for the thing that really mattered. The proxy
was chosen because it was easy to measure and easy to enforce. It kept working until the real
quantities stopped moving in step with it. Big differences between requests are what break
that link, and big differences are exactly what a workload built on models brings.

Carry forward: **limit the quantity you are protecting**, and **give the agent fewer tools
before giving it better credentials**.

## 21. Further Reading

- {{cite:mcp2026spec}}: the stateless request model. Explains why identity must travel
  explicitly with each call.
- {{cite:hou2025mcp}}: authorization in tool protocols, and where the user's identity is lost.
- {{cite:qin2023toolllm}}: large tool collections. Treats the number of tools as a design
  choice.
- {{cite:cemri2025mast}}: correlated agent failures, which make exposure joint rather than
  per call.
