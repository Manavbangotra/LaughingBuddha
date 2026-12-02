---
id: mcp-production
number: 176
part: XIX
tier: full
status: draft
requires: [lifecycle-decides-the-rate, retrieval-crossover-is-small,
           tail-mass-decides, habituation]
provides: [admission-is-a-router, review-does-not-scale,
           marginal-server-turns-negative, retrieval-moves-the-optimum,
           registry-policy-sets-host-capability]
citations: [hou2025mcp, huang2026mcpthreat, gaire2025mcpsok, mcp2026spec,
            qin2023toolllm]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Explain why a registry's *admission policy* — its rules for which servers it
  lets in — is the same decision as {{ch:ag-what-is-an-agent}}'s choice between a
  router and an agent.
- Show why human review of submissions does not scale, and say what does.
- Compute the point at which one more connected server makes a host worse.
- Explain how a retrieval layer changes that number, instead of merely improving
  results.
- State the link between how a registry is governed and how capable a host can
  be. This link is usually left out of the security argument.

## 2. Why This Matters

{{ch:mcp-security}} ended on an uncomfortable point. Every defence it measured
takes two numbers as *given*: the poisoned fraction $\pi$ (the share of servers
that are malicious) and the hostile-turn rate $\lambda$ (how often a turn of the
conversation is attacked). Neither number can be seen from inside a session.
Both come from registry policy ({{eq:lifecycle-decides-the-rate}}). That is
{{cite:hou2025mcp}}'s point about the server lifecycle: the threat rate is decided
before your session ever starts.

A *registry* is the place where people publish servers and where hosts find
them, like an app store. So this chapter asks the two questions that registry
policy actually decides.

**What should a registry admit?** {{sec:9-practical-example}} finds the answer has
a familiar shape. A strict registry admits fewer bad servers — *and fewer good
ones*. This is {{ch:ag-what-is-an-agent}}'s router-versus-agent trade, with
publishers in place of requests ({{eq:admission-is-a-router}}). Requiring
signatures blocked about $40$ bad servers and turned away $186$ good ones. In
plain words: for every bad server kept out, more than four good ones were kept
out too.

More usefully, it finds that the two obvious mechanisms behave completely
differently as the registry grows. A signing requirement keeps the poisoned share
at $2.00\%$ whether there are $150$ submissions or $15{,}000$. Human review does
not hold. It goes from $2.74\%$ at $150$ to $5.92\%$ at $15{,}000$. That is back to
almost exactly the rate of a registry with no rules at all. **Review does not
scale** ({{eq:review-does-not-scale}}). The reason: the number of reviews you can
do is fixed, but the number of submissions is not. And hiring more reviewers runs
into {{ch:ag-termination}}'s *habituation* — people who check too many things
stop checking carefully — instead of escaping it.

**How many servers should a host connect?** This is the closing question of this
part of the book, and nobody computes it. Capability levels off as you add
servers, but schema rent (the token cost of describing tools) and exposure to
hostile servers keep growing. So there is a best number somewhere in the middle,
an *interior optimum* ({{eq:marginal-server-turns-negative}}). Success peaked at
eight servers. It then fell from $59.4\%$ to $38.5\%$ by thirty-two servers. In
plain words: with four times as many servers, the host succeeded on about a
third fewer tasks.

Two things move that best number. A retrieval layer moves it from eight servers
to sixteen, and is worth $+39.2$ points at sixty-four servers
({{eq:retrieval-moves-the-optimum}}). (A *retrieval layer* shows the model only
the few tool descriptions relevant to the current task.) Registry quality moves
it too — from sixteen servers at a $6\%$ hostile rate to thirty-two at $0.2\%$.
**A well-governed registry does not just make hosts safer; it makes them more
capable** ({{eq:registry-policy-sets-host-capability}}). That is not the argument
people usually make for governance.

## 3. Prerequisites

{{ch:mcp-security}}'s {{eq:lifecycle-decides-the-rate}}. It hands the question
over to this chapter.

{{ch:mcp-schemas}}'s {{eq:retrieval-crossover-is-small}}. This is the retrieval
layer that turns out to change the answer here.

{{ch:ag-what-is-an-agent}}'s {{eq:tail-mass-decides}}. Here it is applied to
publishers instead of requests.

{{ch:ag-termination}}'s {{eq:habituation}}. Here it shows up in a review queue
instead of an approval dialogue.

## 4. Intuitive Explanation

An ecosystem needs somewhere to find servers. Call that place a registry. The
first question is: who may publish to it?

The permissive answer is: anyone. That is how package registries (like the ones
that serve Python or JavaScript libraries) work. It is also why they have the
*supply-chain* problems they have — bad code slipping in through a dependency.
The restrictive answer is: only reviewed and verified publishers. That is safer.
It is also how a registry ends up with two hundred entries while the problems
people need solved number ten thousand.

{{ch:ag-what-is-an-agent}} has met this shape before, when choosing between a
router and an agent. A *router* handles a fixed list of known cases safely, and
fails on anything nobody planned for. An *agent* covers everything, but it is
harder to guarantee. The deciding number was *tail mass* — how much of the real
world lies outside the cases you listed.

Registry admission is the same decision, with publishers as the input. A strict
policy is a router over publishers. It admits the *head* — big vendors, signed
identities, organisations with money for reviews. It turns away the *tail*. And
the tail of publishers is exactly where the unusual integrations live: the one
server for a niche internal system, or the hobbyist's adapter for equipment
nobody else supports.

{{sec:9-practical-example}} prices that at roughly fourteen good servers turned
away for each bad one blocked. Is that a good trade? It depends entirely on
whether the rejected servers could be replaced by others. That is a judgement
about your ecosystem, not a fact about registries.

But there is a sharper finding underneath. It is about *which* strict policy you
choose.

Two mechanisms are available.

- **Verification of identity.** You must sign your submission with a verified
  publisher identity. This costs the publisher some effort, once. It costs the
  registry nothing per submission.
- **Human review.** Someone reads each submission. This costs the registry
  attention for every single submission.

As the registry grows, these two behave completely differently. Signing is a
filter that applies to every submission, however many there are. Review has a
fixed capacity. When submissions exceed it, the extra ones get in unreviewed. At
that point the registry's official policy no longer describes what actually
happens. {{sec:9-practical-example}} shows review's effect fading back toward the
open-registry rate as submissions grow, while signing stays flat.

Think of a nightclub. A rule like "you must show an ID card" works the same on a
quiet night and a busy one. A rule like "the manager chats with every guest"
works on a quiet night. On a busy night the queue gets so long that the door
staff start waving people through.

And adding staff does not fix it. {{ch:ag-termination}}'s habituation applies to
a queue exactly as it applied to an approval dialogue. A reviewer working through
hundreds of submissions does not read the last one the way they read the first.

Now look at the host's side of the same ecosystem.

A host connects servers. Each server brings capability. Each also brings costs
this part has already measured:

- schema rent on every request ({{ch:mcp-schemas}});
- a chance of being hostile ({{ch:mcp-security}});
- a shared way of failing ({{ch:mcp-architecture}}).

The capability *saturates*, meaning it levels off. The tenth issue-tracker
integration adds less than the first, because the first already covered issue
tracking. The costs do not level off. They grow roughly in a straight line with
the number of servers.

A benefit that levels off, set against a cost that keeps rising, has a peak. Past
that peak, every extra server makes the host worse at everything — not just more
expensive. {{sec:9-practical-example}} finds the peak. Breaking down the numbers
at the peak shows the condition most clearly. Going from sixteen servers to
seventeen adds $0.9\%$ of task coverage and $0.84\%$ of harm exposure. The gain
barely beats the risk. The next server is not worth having, and the one after
that is worse.

## 5. Formal Explanation

**Admission.** Let $S$ submissions arrive. A fraction $\beta$ of them are bad. A
policy admits good and bad submissions with probabilities $(a_g, a_b)$. Then the
poisoned share among admitted servers, and the coverage (the share of good
servers let in), are:

$$\pi = \frac{\beta a_b}{\beta a_b + (1-\beta)a_g}, \qquad c = a_g$$ (eq:admission-is-a-router)

Every policy is a point on a curve that trades $\pi$ against $c$. In plain words:
less poison costs you some coverage. This is exactly the structure of
{{eq:tail-mass-decides}}. The deciding question is how much value lies in the
submissions that a strict $a_g$ shuts out.

**Review capacity.** A *structural filter* (a rule, like signing, that applies
automatically) has an $a_b$ that does not depend on $S$. Human review is
different. With capacity $K$, it reviews only $\min(K, S)$ submissions. So:

$$a_b^{\text{review}} = 1 - \frac{\min(K,S)}{S}\,\kappa(\ell), \qquad \ell = \frac{\min(K,S)}{R}$$ (eq:review-does-not-scale)

Here $R$ is the number of reviewers and $\kappa$ is the habituation curve from
{{eq:habituation}} — how a reviewer's catch rate drops as their load grows. Two
things get worse together as $S$ grows. The *fraction* reviewed falls as
$K/S$. And the catch rate on the ones reviewed falls as each reviewer's load
rises. So, as submissions go to infinity:

$$\lim_{S \to \infty} a_b^{\text{review}} = 1$$

In plain words: in the limit, every bad submission gets in.

**Review ends up the same as having no policy at all.** Adding reviewers raises
$K$ in a straight line and lowers $\ell$ (the load per reviewer). But $\kappa$ is
*concave* — it flattens out — so each extra reviewer helps less than the last.
Meanwhile the submission rate is set from outside, by publishers, and you do not
control it.

**The marginal server.** The *marginal* server is the next one you add. Let a host
connect $n$ servers. Each has $t$ tools described at $\tau$ tokens each.
Capability coverage levels off, and costs grow in a straight line:

$$S(n) = \underbrace{\big(1 - e^{-n/\sigma}\big)}_{\text{coverage}}\cdot\underbrace{\big(p_r(1 - \delta\, n t \tau)\big)^{k}}_{\text{rent}}\cdot\underbrace{\big(1 - \omega(1-(1-h)^n)\big)}_{\text{exposure}}$$ (eq:marginal-server-turns-negative)

The formula has three parts multiplied together. *Coverage* is the share of tasks
the servers can handle. *Rent* is the drop in reliability from long tool lists.
*Exposure* is the chance that some connected server is hostile.

Take logs to turn the product into a sum. The coverage term then adds
$+e^{-n/\sigma}/\sigma$ to the slope. That shrinks **exponentially** as you add
servers. The rent and exposure terms add roughly constant negative amounts. So
$\partial_n \log S$ — the slope of success as you add servers — crosses zero
exactly once, at:

$$n^* \approx \sigma \log\!\left(\frac{1}{\sigma\,(k\delta t\tau + \omega h)}\right)$$

Two consequences follow. First, a **retrieval layer** caps the rent term at $r$
shown schemas, instead of all $nt$ of them. That removes $k\delta t\tau$ from the
bottom of the fraction:

$$n^*_{\text{retrieval}} > n^*, \qquad \lim_{n\to\infty} S_{\text{retrieval}}(n) > 0$$ (eq:retrieval-moves-the-optimum)

In plain words: with retrieval, the best number of servers is larger, and success
no longer falls to zero as you keep adding servers.

**Retrieval changes where the peak is, not just how high it is.** Second, the
hostile rate $h$ appears in the same denominator. And that rate is an outcome of
registry policy:

$$\frac{\partial n^*}{\partial h} < 0$$ (eq:registry-policy-sets-host-capability)

In plain words: the more hostile servers in the registry, the fewer servers a
host should connect.

**A better registry raises the number of servers a host can usefully connect.**
That is the link between the two halves of this chapter.

## 6. Mathematical Foundation

Three lessons come out of the maths.

**Filters limited by capacity have an asymptote — a limit they drift toward.
Structural filters do not.** The limit in {{eq:review-does-not-scale}} is the
whole argument. Take any policy whose cost is paid per submission *reviewed*,
rather than imposed on every submission automatically. As the ecosystem succeeds
and grows, that policy drifts toward letting everything in. This applies far
beyond registries. It is the same reason {{ch:as-long-running}} found automated
re-checking scaled while human gates did not.

**The optimum depends on the logarithm of the costs.** From
{{eq:marginal-server-turns-negative}}, $n^*$ depends on $\log(1/\text{cost})$. So
halving the rent or the hostile rate moves the best number of servers by a fixed
amount, not by a multiple. Improvements add up gently. No single fix produces a
dramatic change in how many servers are worth connecting. The good side: the
optimum is robust. Getting the inputs somewhat wrong does not move it much.

**Coverage saturation is the only term with a real shape.** Rent and exposure are
basically straight lines. All the structure of the problem sits in $\sigma$, the
number of servers at which capability levels off. A host that knows its own
$\sigma$ — from the mix of tasks it handles — knows everything it needs. And you
can measure $\sigma$ from a trace (a log of real tasks).

## 7. Internal Mechanics

### 7.1 Admission policies, ordered by what they cost whom

```mermaid {#fig:admission caption="Admission mechanisms differ by who pays and whether the cost scales with submissions. The first three are per-submission on the publisher; the fourth is per-submission on the registry."}
flowchart TD
    P[submission] --> A{identity verified?}
    A -->|no| R1[rejected]
    A -->|yes| B{signed artefact?}
    B -->|no| R2[rejected]
    B -->|yes| C{automated scan passes?}
    C -->|no| R3[rejected]
    C -->|yes| D{human review capacity?}
    D -->|queue full| ADM1[admitted unreviewed]
    D -->|reviewed| E{approved?}
    E -->|no| R4[rejected]
    E -->|yes| ADM2[admitted]
```

The branch that matters is `queue full`. Every registry has one, whether or not
anyone draws it. It is where the official policy and the real policy split
apart.

**Identity verification** costs the publisher a one-time setup. It costs the
registry nothing per submission. It puts off the low-effort bad actor. As
{{sec:9-practical-example}} shows, it also puts off some low-effort good ones.

**Artefact signing** costs the publisher one extra step when building. (An
*artefact* is the packaged server you actually install.) It gives the registry
the *provenance* — proof of where something came from — that {{cite:hou2025mcp}}
says is missing. It is what makes "this server has not changed since review"
something you can check.

**Automated scanning** is {{cite:huang2026mcpthreat}}'s static analysis of
metadata: a program reads the tool descriptions looking for danger signs. It
costs computing power per submission, and that scales — you can always buy more.
Its detection rate is that of a classifier, with all of {{ch:ag-security}}'s
warnings. But it does not get worse with volume.

**Human review** is the only mechanism whose cost is the registry's attention. It
is also the only one with the asymptote.

### 7.2 What a registry should publish

Registries publish downloads and stars. The numbers that matter to
{{eq:marginal-server-turns-negative}} are different, and mostly missing:

**Provenance** — who published this server, how they were verified, and whether
the artefact matches.

**The tool audit** — {{ch:mcp-building}}'s annotations, added up. How many tools?
How many write data? How many are irreversible? A host deciding whether to connect
a server should see its consequence profile before installing it.

**Schema token count.** This is {{ch:mcp-schemas}}'s rent. It is a fixed property
of the server, yet today you only find it out after connecting.

**Definition history.** Whether the tool descriptions have changed, and when.
This turns {{ch:mcp-security}}'s {{eq:approval-is-a-snapshot}} from a problem each
host faces alone into a signal the whole ecosystem can see.

None of this is hard. All of it can be computed from the server's own
`tools/list`. A registry is the natural place to compute it once for everyone.

### 7.3 Deprecation and the feature lifecycle

{{cite:mcp2026spec}} defines a deprecation policy that is worth copying.
*Deprecating* a feature means announcing it will be removed. Under this policy, a
deprecated feature stays in the specification for at least twelve months — or
ninety days under a special fast-track exception. It must document a migration
path, a way to move off it. Only then can it be removed.

That is the discipline {{ch:mcp-why}}'s connectivity result argues for. A
twelve-month minimum gives implementations time to widen their support windows
before anything disappears. And the published list of deprecated features means
anyone can look up the deadline. It is not just folklore passed around by word of
mouth.

The failure it prevents is the one that creates *version islands*. A change is
announced. The fast movers adopt it quickly. The slow half of the ecosystem is
left unable to talk to the fast half.

### 7.4 Operating servers: first-party, third-party, self-hosted

There are three ways a server can be deployed. Each sets different values in this
chapter's model.

**First-party** — the company that runs the service also publishes and runs the
server. This has the lowest $h$, because the operator's interests line up with
yours and their identity is known. It also has the highest *correlation*: everyone
uses the same instance, so when it fails, it fails for everyone at once
({{ch:mcp-architecture}}).

**Third-party** — someone else wraps the service in a server. This has a higher
$h$. The wrapper can also fall behind the service's real API. That is
{{ch:as-long-running}}'s *drift* — things slowly going out of date — arriving
through the supply chain.

**Self-hosted** — you run the server yourself, from published source code. This
has the lowest correlation and the lowest $h$ for a given artefact. The price is
that you have to operate it. It turns {{ch:mcp-why}}'s maintenance cost back into
something you pay yourself.

The practical rule that follows: **self-host the servers that hold consequential
capability, and use hosted ones for read-only breadth.** In plain words: run the
servers that can change or delete things yourself, and use other people's servers
for things that only look things up. That matches your running cost to your
risk. It is the deployment version of {{ch:ag-security}}'s partition — splitting
powers so no single part holds too much.

### 7.5 Why this is the same finding as the rest of the book

{{sec:9-practical-example}}'s review result is the fourth time one pattern has
appeared. By now it is worth stating as a general claim, not a one-chapter
observation.

- {{ch:ag-security}} found containment beating detection.
- {{ch:as-long-running}} found well-placed gates beating frequent ones, and
  automated re-checking scaling where human gates did not.
- {{ch:mcp-security}} found a capability partition beating both detection
  defences combined.
- And here, a structural admission filter stays flat where human review decays
  to nothing.

The shared structure: **a control whose cost is paid once per unit of *design*
scales, and a control whose cost is paid once per unit of *volume* does not.**
The reason is that someone else sets the volume. Each of those four findings is
that sentence in a different setting.

A lock on a door is paid for once, however many burglars come. A guard who checks
every visitor gets tired as the crowd grows.

This is also why the advice across this book keeps pointing to structure instead
of vigilance. That might look like a matter of taste. It is not. It is what the
measurements keep saying.

### 7.6 Computing your own optimum

{{eq:marginal-server-turns-negative}} needs three numbers. You can measure all of
them.

**$\sigma$, the coverage scale.** Take a trace. Ask: what fraction of tasks could
be done with your $k$ most-used servers? Repeat for many values of $k$. Fit the
levelling-off curve.

**Your schema token count.** This is {{ch:mcp-schemas}}'s number. It is a sum
over the connected servers, and it takes a minute to compute.

**$h$, the hostile rate.** You cannot measure this directly. So use the
registry's policy as a stand-in, and be cautious. A registry that requires
signing and scanning justifies a much lower figure than an open one.
{{sec:9-practical-example}} shows the optimum moving by a factor of two across
that range.

Then connect servers in order, starting with the one that adds the most
coverage. Stop when the coverage gain from the next one falls below the exposure
it adds. {{sec:9-practical-example}} puts that point at around one percent of
tasks newly made possible.

**A server that would newly enable under one percent of your tasks is costing more
than it brings.** That is this chapter in practical form. And most hosts would
fail that test for most of their integrations.

### 7.7 What the ecosystem argument does not settle

The model leaves out two things. It is worth saying them plainly, because the
numbers above are otherwise easy to read too much into.

**Servers are not interchangeable random draws.** The coverage term treats each
server as adding a random slice of capability. That is wrong, and wrong in a way
that flatters the conclusion. Real collections of servers overlap heavily. Six
servers that all wrap issue trackers add almost nothing to each other. And now and
then a single server is the only route to something essential. So the real
coverage curve is lumpier than a smooth exponential. A host should add servers in
order of *measured* extra coverage, not trust a fitted $\sigma$.

**Exposure is not the same for every server.** The model gives every connected
server the same chance of being hostile. That ignores a big difference. A
first-party server from the company that runs the service is a very different
risk from an anonymous wrapper. In practice, the right move is not to cut the
count evenly. Instead, apply {{sec:7-internal-mechanics}}'s deployment rule. The
exposure term should be weighted by what each server can actually reach. That is
{{ch:ag-security}}'s union of reachable actions, not a simple count.

Both corrections point the same way. They say the *count* is only a stand-in for
what really matters: overlapping capability and reachable consequence. A host
that connects twenty read-only servers from verified publishers is in a much
better position than the model's $n = 20$ row suggests. A host that connects five
anonymous servers with write powers is in a much worse position than its
$n = 5$ row.

So the number worth remembering is not "connect eight servers". It is the
*condition*: **stop when the next server's marginal coverage falls below its
marginal reachable consequence.** Measure both, instead of assuming them.

## 8. Implementation

There are two listings. The first puts a price on registry admission policy. The
second finds the number of servers a host should connect.

```python {tier=A name=admission-is-a-router}
"""Registry admission policy, which sets the parameters every defence scales on.

ch:mcp-security found that the poisoned fraction and the rate servers turn
hostile are not properties a host can observe or control. They are outcomes of
registry policy: who may publish, what is verified, what provenance survives
(cite:hou2025mcp).

So the interesting question is not "how do I defend against a bad server" but
"what admission policy should a registry have", and that turns out to be a
familiar shape. A strict registry admits fewer bad servers AND fewer good ones,
which is ch:ag-what-is-an-agent's router-versus-agent trade with publishers in
place of requests (eq:admission-is-a-router).

Review capacity is the binding constraint, and a review queue habituates exactly
as ch:ag-termination measured.
"""
import numpy as np

rng = np.random.default_rng(4391)

M = 4000                # ecosystems simulated
SUBMISSIONS = 900       # servers submitted over the period
P_BAD = 0.06            # share of submissions that are hostile or negligent
REVIEWERS = 3
REVIEWS_PER_DAY = 14
DAYS = 30
CATCH_0 = 0.88          # a fresh reviewer's detection rate
HALF = 90               # reviews after which attention has halved


def catch_rate(load):
    """ch:ag-termination's habituation, per reviewer over the period."""
    return CATCH_0 / (1.0 + load / HALF)


def run(policy, m=M, submissions=SUBMISSIONS, p_bad=P_BAD,
        reviewers=REVIEWERS, signed_deters=0.75):
    """Returns (admitted, poisoned share, coverage, reviewer load).

    open        anything published is listed
    signed      publishers must sign with a verified identity, which deters
                some bad actors and turns some away who cannot be bothered
    reviewed    every submission is human-reviewed, capped by capacity
    signed+rev  both
    """
    capacity = reviewers * REVIEWS_PER_DAY * DAYS
    bad = rng.random((m, submissions)) < p_bad
    admitted = np.ones((m, submissions), dtype=bool)
    load = 0.0

    if policy in ("signed", "signed+rev"):
        # Signing deters bad actors more than good ones, but deters some good
        # ones too -- a hobbyist who will not set up an identity.
        admitted &= ~(bad & (rng.random((m, submissions)) < signed_deters))
        admitted &= ~(~bad & (rng.random((m, submissions)) < 0.22))

    if policy in ("reviewed", "signed+rev"):
        # Only `capacity` submissions can be reviewed; the rest queue and are
        # admitted unreviewed, which is what actually happens.
        pending = admitted.sum(1)
        reviewed_frac = np.minimum(capacity / np.maximum(pending, 1), 1.0)
        load = float(np.minimum(pending, capacity).mean()) / reviewers
        cr = catch_rate(load)
        got_reviewed = rng.random((m, submissions)) < reviewed_frac[:, None]
        caught = bad & admitted & got_reviewed & (rng.random((m, submissions)) < cr)
        admitted &= ~caught

    n_adm = admitted.sum(1)
    n_bad = (admitted & bad).sum(1)
    n_good_total = (~bad).sum(1)
    n_good_adm = (admitted & ~bad).sum(1)
    return (float(n_adm.mean()),
            float(np.mean(n_bad / np.maximum(n_adm, 1))),
            float(np.mean(n_good_adm / np.maximum(n_good_total, 1))),
            load)


POLICIES = [("open", "open"), ("signed", "signed identity"),
            ("reviewed", "human review"), ("signed+rev", "signed + review")]

print(f"{SUBMISSIONS} servers submitted, {P_BAD:.0%} of them hostile or")
print(f"negligent. {REVIEWERS} reviewers at {REVIEWS_PER_DAY}/day for {DAYS}")
print(f"days = {REVIEWERS * REVIEWS_PER_DAY * DAYS} reviews of capacity.")
print()
print(f"{'policy':>18}{'admitted':>11}{'poisoned share':>16}"
      f"{'good coverage':>15}")
print("-" * 60)
tab = {}
for key, label in POLICIES:
    r = run(key)
    tab[label] = r
    print(f"{label:>18}{r[0]:>11.0f}{r[1]:>16.2%}{r[2]:>15.1%}")

print()
print()
print("The trade, stated as ch:ag-what-is-an-agent stated it: a strict policy")
print("keeps bad servers out and keeps good ones out too.")
print()
print(f"{'policy':>18}{'bad admitted':>14}{'good REJECTED':>16}"
      f"{'ratio':>8}")
print("-" * 56)
for key, label in POLICIES:
    r = tab[label]
    bad_adm = r[0] * r[1]
    good_rej = SUBMISSIONS * (1 - P_BAD) * (1 - r[2])
    print(f"{label:>18}{bad_adm:>14.1f}{good_rej:>16.1f}"
          f"{good_rej / max(bad_adm, 1e-9):>8.1f}")

print()
print()
print("Review capacity is the constraint, and adding reviewers runs into")
print("ch:ag-termination's habituation rather than scaling cleanly.")
print()
print(f"{'reviewers':>11}{'poisoned share':>16}{'load/reviewer':>15}"
      f"{'catch rate':>12}")
print("-" * 54)
rv = {}
for n in (1, 3, 8, 20, 50):
    r = run("reviewed", reviewers=n)
    rv[n] = r
    print(f"{n:>11}{r[1]:>16.2%}{r[3]:>15.0f}{catch_rate(r[3]):>12.1%}")

print()
print()
print("And how each policy holds as submissions grow, which is what success")
print("does to a registry.")
print()
print(f"{'submissions':>13}{'open':>9}{'signed':>10}{'reviewed':>11}"
      f"{'signed+rev':>13}")
print("-" * 56)
sc = {}
for n in (150, 900, 4000, 15000):
    row = tuple(run(key, submissions=n)[1] for key, _ in POLICIES)
    sc[n] = row
    print(f"{n:>13}" + "".join(f"{v:>{w}.2%}" for v, w in
                               zip(row, (9, 10, 11, 13))))

print(f"""
The first table looks like a case for human review and the last table withdraws
it.

At {SUBMISSIONS} submissions, review takes the poisoned share from
{tab['open'][1]:.2%} to {tab['human review'][1]:.2%}. Signing takes it to
{tab['signed identity'][1]:.2%}, and the two together to
{tab['signed + review'][1]:.2%}.

So signing is already the stronger of the two here. The scale table says why, and
it is the more important result. As submissions grow from {150} to {15000},
review's poisoned share goes {sc[150][2]:.2%} to {sc[15000][2]:.2%} -- back to
almost exactly the open-registry rate -- while signing holds at
{sc[15000][1]:.2%} throughout.

**A per-submission structural filter is scale-invariant and human review is not**
(eq:review-does-not-scale). Review has fixed capacity; submissions do not. Past
the point where the queue exceeds capacity, the marginal submission is admitted
unreviewed, and the policy's stated strictness stops describing what happens.

The reviewer table shows that adding capacity does not rescue it. Going from
{1} to {50} reviewers takes the poisoned share from {rv[1][1]:.2%} to
{rv[50][1]:.2%} -- real, and a factor of {rv[1][1] / rv[50][1]:.1f} for fifty
times the people. The catch-rate column is why: at {1} reviewer the load is
{rv[1][3]:.0f} reviews and the catch rate {catch_rate(rv[1][3]):.1%}.

That is ch:ag-termination's habituation in a queue rather than an approval
dialogue, and it is the third setting in this book where the same curve decides
the answer. **A review process whose volume is set by someone else's submission
rate cannot be staffed out of its problem.**

The second table is the cost, and it is the one registries under-report. Signing
blocks {tab['signed identity'][0] * tab['signed identity'][1]:.0f} bad servers and
rejects {SUBMISSIONS * (1 - P_BAD) * (1 - tab['signed identity'][2]):.0f} good
ones -- about {SUBMISSIONS * (1 - P_BAD) * (1 - tab['signed identity'][2]) / max(tab['signed identity'][0] * tab['signed identity'][1], 1e-9):.0f}
good servers turned away per bad one blocked.

Whether that is a good trade depends on something outside this listing: whether
the rejected servers are replaceable. **This is ch:ag-what-is-an-agent's
router-versus-agent decision with publishers in place of requests**
(eq:admission-is-a-router). A strict registry is a router: it handles the head of
the publisher distribution safely and turns the tail away. An open one is an
agent: it covers everything and admits what it cannot check.

And as there, the answer is set by tail mass. If the servers deterred by an
identity requirement are hobbyist duplicates of things already listed, the
coverage loss is nominal. If they are the only integration to some niche system,
the registry has traded away exactly the long tail that made an ecosystem worth
having.

The practical reading for a registry operator: **prefer filters that cost the
publisher effort over filters that cost you attention**, because the first scales
with submissions and the second does not -- and then measure the coverage you are
losing, which is the number nobody publishes.""")
```

The second listing asks how many servers to connect.

```python {tier=A name=marginal-server-turns-negative}
"""How many servers should a host connect? The part's closing question.

Every chapter in part:19 measured one cost of connecting a server:

  ch:mcp-schemas    schema rent -- tokens spent on every request, linear in tools
  ch:mcp-security   exposure -- more servers, more chances one is hostile
  ch:mcp-architecture  correlation -- a shared server's outage hits every client
  ch:mcp-why        integration -- amortised, and the one that gets cheaper

Against those, capability: a new server can do something the others cannot. That
benefit SATURATES, because the tenth issue-tracker integration adds less than the
first (eq:marginal-server-turns-negative).

Saturating benefit against linear costs has an interior optimum, and this listing
finds it. Nobody computes this; hosts connect servers until something feels wrong.
"""
import numpy as np

rng = np.random.default_rng(4423)

M = 30000
STEPS = 6
TOOLS_PER_SERVER = 9
TOKENS_PER_TOOL = 170
DILUTE = 2.0e-6         # per-token degradation, as in ch:mcp-schemas
BASE = 0.995
P_HOSTILE = 0.02        # ch:mcp-security, set by registry policy
P_OBEY = 0.55
COVER_SCALE = 5.5       # servers at which ~63% of needed capability is covered


def coverage(n_servers, scale=COVER_SCALE):
    """Saturating: each server adds less unique capability than the last."""
    return 1.0 - np.exp(-n_servers / scale)


def run(n_servers, m=M, steps=STEPS, retrieval=None, p_hostile=P_HOSTILE,
        dilute=DILUTE, cover_scale=COVER_SCALE):
    """`retrieval` caps how many tool schemas reach context, per ch:mcp-schemas."""
    tools = n_servers * TOOLS_PER_SERVER
    shown = tools if retrieval is None else min(retrieval, tools)
    tokens = shown * TOKENS_PER_TOOL

    # Capability: does the host have a server that can do what the task needs?
    have = rng.random(m) < coverage(n_servers, cover_scale)
    # Rent: everything in context competes with everything else.
    p_step = BASE * (1.0 - dilute * tokens)
    reason_ok = rng.random(m) < np.clip(p_step, 0.0, 1.0) ** steps
    # Exposure: at least one connected server is hostile, and the model obeys.
    hostile = rng.random(m) < (1.0 - (1.0 - p_hostile) ** n_servers)
    harmed = hostile & (rng.random(m) < P_OBEY)

    ok = have & reason_ok & ~harmed
    return (float(ok.mean()), tokens, float(coverage(n_servers, cover_scale)),
            float(harmed.mean()))


print(f"{M:,} tasks. Each server brings {TOOLS_PER_SERVER} tools at about")
print(f"{TOKENS_PER_TOOL} tokens of schema, adds capability with diminishing")
print(f"returns, and is hostile with probability {P_HOSTILE:.0%}.")
print()
print(f"{'servers':>9}{'coverage':>11}{'schema tokens':>15}{'harm rate':>11}"
      f"{'success':>10}")
print("-" * 56)
tab = {}
for n in (1, 2, 4, 8, 16, 32):
    r = run(n)
    tab[n] = r
    print(f"{n:>9}{r[2]:>11.1%}{r[1]:>15,.0f}{r[3]:>11.2%}{r[0]:>10.1%}")

peak = max(tab, key=lambda k: tab[k][0])

print()
print()
print("The same sweep with ch:mcp-schemas' retrieval layer capping how many")
print("schemas reach the context at 24.")
print()
print(f"{'servers':>9}{'no retrieval':>14}{'retrieval 24':>14}{'gain':>9}")
print("-" * 46)
rt = {}
for n in (1, 2, 4, 8, 16, 32, 64):
    a = run(n)[0]
    b = run(n, retrieval=24)[0]
    rt[n] = (a, b)
    print(f"{n:>9}{a:>14.1%}{b:>14.1%}{b - a:>+9.1%}")

peak_rt = max(rt, key=lambda k: rt[k][1])

print()
print()
print("Which cost binds depends on registry policy, and bh1 showed that is")
print("chosen rather than given. Best server count under each:")
print()
print(f"{'hostile rate':>14}{'best n':>9}{'success there':>15}"
      f"{'success at n=32':>17}")
print("-" * 55)
hp = {}
for p in (0.002, 0.02, 0.06):
    vals = {n: run(n, retrieval=24, p_hostile=p)[0]
            for n in (1, 2, 4, 8, 16, 32, 64)}
    b = max(vals, key=lambda k: vals[k])
    hp[p] = (b, vals[b], vals[32])
    print(f"{p:>14.1%}{b:>9}{vals[b]:>15.1%}{vals[32]:>17.1%}")

print()
print()
print("And with how broad the task distribution is -- a host serving varied")
print("work needs more coverage before saturation sets in.")
print()
print(f"{'coverage scale':>16}{'best n':>9}{'success there':>15}")
print("-" * 40)
cs = {}
for s in (2.0, 5.5, 14.0):
    vals = {n: run(n, retrieval=24, cover_scale=s)[0]
            for n in (1, 2, 4, 8, 16, 32, 64)}
    b = max(vals, key=lambda k: vals[k])
    cs[s] = (b, vals[b])
    print(f"{s:>16.1f}{b:>9}{vals[b]:>15.1%}")

print()
print()
print("Decomposing the marginal server at the optimum: what the next one adds")
print("and what it costs.")
print()
print(f"{'from n to n+1':>15}{'coverage gain':>15}{'added tokens':>14}"
      f"{'added harm':>12}{'net':>9}")
print("-" * 65)
mg = {}
for n in (1, 2, 4, 8, 16, 32):
    a = run(n, retrieval=24)
    b = run(n + 1, retrieval=24)
    mg[n] = (b[2] - a[2], b[1] - a[1], b[3] - a[3], b[0] - a[0])
    print(f"{f'{n} -> {n + 1}':>15}{b[2] - a[2]:>+15.1%}{b[1] - a[1]:>+14,.0f}"
          f"{b[3] - a[3]:>+12.2%}{b[0] - a[0]:>+9.1%}")

print(f"""
The first table has a peak in it, which is the answer to a question hosts do not
usually ask.

Success rises to {tab[peak][0]:.1%} at {peak} servers and falls to
{tab[32][0]:.1%} at {32}. Coverage is still climbing -- {tab[32][2]:.1%} at
thirty-two -- and it climbs into two costs that do not stop: schema rent at
{tab[32][1]:,.0f} tokens, and a {tab[32][3]:.1%} chance that one of the connected
servers is hostile and obeyed.

**Saturating benefit against linear costs has an interior optimum**
(eq:marginal-server-turns-negative), and connecting past it makes the host worse
at everything, not just more expensive.

The second table shows that one of those two costs is removable.
ch:mcp-schemas' retrieval layer, capping the schemas that reach context at
{24}, is worth {rt[8][1] - rt[8][0]:+.1%} at {8} servers and
{rt[64][1] - rt[64][0]:+.1%} at {64} -- and it moves the optimum from
{peak} servers to {peak_rt}.

**Retrieval does not merely improve a large inventory; it changes how many
servers it is rational to connect.** A host without one is choosing between
capability and context on every integration decision, and a host with one is only
paying the security cost.

The third table connects this listing to the previous one. At a
{0.002:.1%} hostile rate the best server count is {hp[0.002][0]}; at
{0.06:.0%} it is {hp[0.06][0]}, and connecting {32} costs
{hp[0.06][1] - hp[0.06][2]:.1f} points against the optimum.

**Registry policy sets how many servers a host can afford to connect.** That is
the strongest argument for the admission work in the previous listing, and it is
not the argument usually made for it: a well-governed registry is not merely
safer, it lets every host that uses it be more capable, because the marginal
server stays positive for longer.

The fourth table says the optimum is also a property of the host's own workload.
Narrow, repetitive work saturates at {cs[2.0][0]} servers; varied work at
{cs[14.0][0]}. So there is no ecosystem-wide right answer, and a host should
compute this from its own task distribution rather than copying a number.

The last table is the optimality condition made visible, and it is the most
useful thing here. Going from {16} to {17} servers adds
{mg[16][0]:+.1%} of coverage and {mg[16][2]:+.2%} of harm exposure, for a net of
{mg[16][3]:+.1%}. Going from {8} to {9} adds {mg[8][0]:+.1%} coverage against
{mg[8][2]:+.2%} harm, for {mg[8][3]:+.1%}.

**The marginal server turns negative when the capability it adds falls below the
exposure it adds**, and because the first shrinks while the second is roughly
constant, that crossing always happens. The only question is where.

Which gives the part's closing instruction, and it is one nobody follows.
Before connecting a server, ask what fraction of your tasks it would newly enable.
If the answer is under about one percent, it is costing more than it brings --
and the honest version of "we support fifty integrations" is that most of them are
making the other forty-nine work slightly worse.""")
```

## 9. Practical Example

The first listing runs $900$ submissions, of which $6\%$ are bad, against three
reviewers:

```
            policy   admitted  poisoned share  good coverage
------------------------------------------------------------
              open        900           6.00%         100.0%
   signed identity        673           2.02%          78.0%
      human review        889           4.84%         100.0%
   signed + review        670           1.52%          78.0%
```

Signing already beats review. The reason shows up in the scale table:

```
  submissions     open    signed   reviewed   signed+rev
--------------------------------------------------------
          150    5.97%     2.02%      2.74%        0.77%
          900    5.97%     2.00%      4.83%        1.50%
        15000    6.01%     2.00%      5.92%        1.97%
```

**Review's effect fades back to the open-registry rate as the ecosystem grows;
signing stays flat** ({{eq:review-does-not-scale}}). Capacity is fixed and
submissions are not. So past the crossover point, each extra submission gets in
unreviewed, and the official policy stops describing what happens.

Adding staff does not fix it:

```
  reviewers  poisoned share  load/reviewer  catch rate
------------------------------------------------------
          1           5.59%            420       15.5%
          8           3.72%            112       39.1%
         50           1.69%             18       73.3%
```

Fifty times the reviewers bought only a factor of $3.3$ — the poisoned share fell
to about a third. The reason is that {{eq:habituation}} applies to a queue exactly
as it applied to an approval dialogue.

And here is the cost nobody reports:

```
            policy  bad admitted   good REJECTED   ratio
--------------------------------------------------------
   signed identity          13.6           186.4    13.7
```

About fourteen good servers were turned away for each bad one blocked
({{eq:admission-is-a-router}}). Whether that is a good trade depends on whether
the rejected servers could be replaced. That is {{ch:ag-what-is-an-agent}}'s
tail-mass question, asked about publishers.

The second listing varies how many servers a host connects:

```
  servers   coverage  schema tokens  harm rate   success
--------------------------------------------------------
        1      16.6%          1,530      1.05%     15.7%
        4      51.7%          6,120      4.36%     44.4%
        8      76.6%         12,240      8.22%     59.4%
       16      94.5%         24,480     15.28%     57.7%
       32      99.7%         48,960     26.21%     38.5%
```

Coverage is still rising at thirty-two servers, yet success is falling.
**A benefit that levels off, set against costs that keep growing, has a peak in
the middle** ({{eq:marginal-server-turns-negative}}).

With {{ch:mcp-schemas}}'s retrieval layer capping the shown schemas at $24$:

```
  servers  no retrieval  retrieval 24     gain
----------------------------------------------
        8         58.5%         64.8%    +6.3%
       16         57.5%         74.1%   +16.6%
       64         15.8%         55.0%   +39.2%
```

**Retrieval moves the optimum from eight servers to sixteen**
({{eq:retrieval-moves-the-optimum}}). It changes how many servers it is sensible
to connect, not just how well a large collection performs.

Registry policy moves it too:

```
  hostile rate   best n  success there  success at n=32
-------------------------------------------------------
          0.2%       32          88.8%            88.8%
          6.0%       16          57.0%            48.8%
```

**A well-governed registry makes hosts more capable, not just safer**
({{eq:registry-policy-sets-host-capability}}). That is the argument for the first
listing's work that people usually leave out.

And the condition for the peak, made visible:

```
  from n to n+1  coverage gain  added tokens  added harm      net
-----------------------------------------------------------------
         2 -> 3         +11.6%        +1,020      +1.06%    +9.5%
         8 -> 9          +3.9%            +0      +1.10%    +2.6%
       16 -> 17          +0.9%            +0      +0.84%    -0.4%
```

**The marginal server turns negative when the capability it adds falls below the
exposure it adds.** The first shrinks while the second stays roughly constant. So
that crossing always happens sooner or later.

## 10. Production Considerations

For a registry: prefer filters whose cost falls on the publisher over filters
whose cost falls on your review queue. The first kind scales with submissions.
The second kind drifts toward having no policy at all.

Publish provenance, the added-up tool audit, the schema token count, and the
definition history. All of these can be computed once for everyone. None are
published today.

Measure the coverage you are losing by being strict. It is the other half of
{{eq:admission-is-a-router}}, and nobody reports it.

Adopt a minimum deprecation period. {{cite:mcp2026spec}}'s twelve-month policy is
a good model. It is what {{ch:mcp-why}}'s connectivity result asks for.

For a host: compute $\sigma$ from your own traces. Connect servers in order of
how much coverage each adds, largest first. Stop when the next server would newly
enable under about one percent of tasks.

Build the retrieval layer before connecting the ninth server, not after the
thirtieth. It moves the optimum, not just the level of success.

Self-host the servers that hold consequential capability. Use hosted ones for
read-only breadth.

And treat the registry you depend on as a setting in your own system, because
{{eq:registry-policy-sets-host-capability}} says it is one.

## 11. Common Mistakes

**Hiring more reviewers to fix admission quality.** Each extra reviewer helps
less, while the submission rate is set by others.

**Claiming a strict policy that the queue does not actually carry out.** The
`queue full` branch is where the official and the real policy split apart.

**Not measuring coverage loss.** Strictness has a cost that no registry
publishes.

**Connecting servers until something feels wrong.** The optimum can be computed,
and you pass it well before anything feels wrong.

**Adding a retrieval layer late.** It changes the optimum. So adding it late means
you were sitting at the wrong optimum in the meantime.

**Treating the choice of registry as a shopping decision.** It sets a value in
your own capability calculation.

**Assuming more integrations make a better product.** Past $n^*$, each one makes
the others work slightly worse.

## 12. Failure Modes

*Silent policy drift.* A registry's review queue overflowed. It now admits most
submissions unreviewed, while its documentation still describes review.

*Tail collapse.* A strict registry blocked the niche integrations that made the
ecosystem worth joining.

*Integration bloat.* A host is past $n^*$. Its marketing page lists fifty
integrations, and its success rate is lower than it was at eight.

*Version islands.* A feature is deprecated with no minimum migration period, and
the ecosystem splits in two.

*Supply-chain lag.* A third-party wrapper falls behind the API it wraps. This
produces {{ch:as-long-running}}'s drift as a property of a dependency.

## 13. Alternatives

**A curated allowlist per organisation.** An *allowlist* is a fixed list of
approved servers. It sets $h$ to nearly zero for that organisation, at the cost of
maintaining the list. Inside a company it is usually the right answer. It is a
router whose tail loss is known and accepted.

**Reputation instead of admission.** Let everything in, then rank servers by how
they actually behave. This moves the filter from publishing time to usage time.
It needs a feedback signal that nobody collects yet.

**Attestation of running artefacts.** At connection time, verify that the running
server is the same build that was reviewed. This tackles
{{eq:approval-is-a-snapshot}} for the whole ecosystem, not one host at a time.

**No registry.** Configure each server by its exact URL. This is where most
production deployments really are. It is an allowlist by another name.

## 14. Evaluation

For a registry: report the admitted poisoned share *and* the rate at which good
submissions are rejected. One without the other describes only half a policy.

Report the fraction of submissions actually reviewed, next to the fraction the
policy claims. The gap between them is the real policy.

For a host: measure $\sigma$ by *ablating* servers — switching them off one at a
time — and re-running a sample of tasks. It is the only input to
{{eq:marginal-server-turns-negative}} that has any real shape.

Track schema tokens and the number of connected servers as everyday operating
metrics.

Every so often, switch off single servers and check whether removing one costs
anything. Past $n^*$, several will cost nothing.

And compute the optimum again whenever you add a retrieval layer or change
registries, since both move it.

## 15. Advanced Concepts

**Reputation-weighted admission.** Combine a cheap structural filter with
reputation earned from real usage. You would get both scale-independence and tail
coverage. But it needs a behaviour signal that registries do not collect.
{{maturity:EMERGING}}.

**Attested builds.** Check at connection time that the running server matches the
reviewed artefact. This closes the rug-pull gap — a server changing after
approval — across the whole ecosystem, not one host at a time.
{{maturity:EMERGING}}.

**Registry-published capability profiles.** Enough information for a host to
compute marginal coverage *before* connecting. That is what
{{eq:marginal-server-turns-negative}} needs, and nothing provides it.

**Measuring $\pi$ and $\sigma$ in the wild.** These two numbers drive every result
in this chapter. Neither has a published estimate for any real MCP ecosystem.
{{maturity:RESEARCH FRONTIER}}.

## 16. Connection to Previous Chapters

{{ch:ag-what-is-an-agent}}'s router-versus-agent trade turns out to describe
registry admission as well as request handling. Publishers are the input, and
tail mass decides.

{{ch:ag-termination}}'s habituation shows up in a review queue. This is its fourth
setting in this book, and the one where the consequences spread across a whole
ecosystem.

{{ch:mcp-schemas}}'s retrieval layer changes the optimum here, instead of just
improving throughput. That is a stronger claim than that chapter made for it.

{{ch:mcp-security}} handed over a question: $\pi$ and $\lambda$ are outcomes of
policy. This chapter answers it, and adds that governance is a question of
capability as much as of safety.

{{ch:ag-security}}, {{ch:as-long-running}} and {{ch:mcp-security}}, together with
this chapter, make one claim four times: **controls priced per unit of design
scale, and controls priced per unit of volume do not.**

Ahead: {{part:20}} leaves the protocol layer for the systems that use it.

## 17. Exercises

1. Derive $n^*$ from {{eq:marginal-server-turns-negative}}. Evaluate it for your
   own measured $\sigma$ and schema token count.

2. Add reputation to the first listing: admit everything, but weight each server
   by how it behaves. Compare it with signing on both poisoned share and
   coverage.

3. Model a review queue whose backlog carries over from one period to the next.
   Does the asymptote change?

4. Make coverage differ across tasks. Check whether a single $n^*$ still exists.

5. Add {{ch:mcp-architecture}}'s correlation term to the second listing. See how
   far it moves the optimum.

6. Estimate how much coverage a signing requirement would cost a real registry,
   using its mix of publishers.

## 18. Interview Questions

1. Why does human review of registry submissions stop working as an ecosystem
   grows?

2. Your registry blocks fourteen good servers for every bad one. Is that a good
   policy?

3. How many MCP servers should a host connect?

4. Why does adding a retrieval layer change that number, instead of just
   improving things?

5. What does registry governance have to do with host capability?

6. You support fifty integrations. What would you check?

## 19. Research Questions

1. What is $\pi$ in a real MCP registry, and how does it change with admission
   policy?

2. Can reputation signals be collected without one central party watching all
   usage?

3. Would people adopt attested builds, given that they also make legitimate
   updates harder?

4. What information would let a host compute marginal coverage before
   connecting?

5. Does the coverage-scale number $\sigma$ vary so much between hosts that a
   published optimum would be meaningless?

## 20. Chapter Summary

{{ch:mcp-security}} left two numbers unexplained: the poisoned fraction and the
hostile-turn rate. Neither can be seen from inside a session. Both are outcomes
of registry policy. This chapter asks what that policy should be.

**Admission is a router-versus-agent decision** ({{eq:admission-is-a-router}}),
with publishers as the input. A signing requirement blocked about $40$ bad
servers and turned away $186$ good ones — roughly fourteen good for each bad.
Whether that is right depends on {{ch:ag-what-is-an-agent}}'s tail-mass
question.

*Which* strict policy matters more than *how* strict. A signing requirement kept
the poisoned share at $2.00\%$ from $150$ submissions to $15{,}000$. Human review
went from $2.74\%$ to $5.92\%$ — back to the open-registry rate.
**Review does not scale** ({{eq:review-does-not-scale}}). Capacity is fixed and
submissions are not. And fifty times the reviewers bought only a factor of $3.3$
against {{eq:habituation}}.

For hosts, capability levels off while schema rent and hostile exposure do not.
So there is a peak in the middle ({{eq:marginal-server-turns-negative}}). Success
peaked at eight servers and fell from $59.4\%$ to $38.5\%$ by thirty-two. At the
peak the condition is visible: the seventeenth server adds $0.9\%$ coverage
against $0.84\%$ exposure. **A server that would newly enable under about one
percent of your tasks costs more than it brings.**

Two things move that number. {{ch:mcp-schemas}}'s retrieval layer moved it from
eight to sixteen, and was worth $+39.2$ points at sixty-four
({{eq:retrieval-moves-the-optimum}}). Registry quality moved it from sixteen at a
$6\%$ hostile rate to thirty-two at $0.2\%$. **A well-governed registry makes
hosts more capable, not merely safer** ({{eq:registry-policy-sets-host-capability}}).

Finally, this chapter completes a pattern. {{ch:ag-security}} chose containment
over detection. {{ch:as-long-running}} chose automated re-checking over human
gates. {{ch:mcp-security}} chose a partition over scanners. And now a structural
filter beats a review queue. In each case: **controls priced per unit of design
scale, and controls priced per unit of volume do not**, because someone else sets
the volume.

## 21. Further Reading

{{cite:hou2025mcp}} for the four-phase server lifecycle that this chapter turns
into practice. It also finds that most threats land before any protocol message
is sent. That is the argument for treating admission as the main control.

{{cite:huang2026mcpthreat}} for the static-scanning layer that belongs in an
admission pipeline. {{cite:gaire2025mcpsok}} for the split between failures
caused by attackers and failures with no attacker, which a registry policy has to
handle differently.

{{cite:mcp2026spec}}'s pages on versioning and the feature lifecycle, for the
deprecation discipline that {{sec:7-internal-mechanics}} recommends.

{{cite:qin2023toolllm}} for the size of tool collection at which
{{eq:marginal-server-turns-negative}} stops being a curiosity and becomes the
design limit that binds.
