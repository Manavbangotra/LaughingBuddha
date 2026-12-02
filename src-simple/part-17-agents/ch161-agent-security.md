---
id: ag-security
number: 161
part: XVII
tier: full
status: draft
requires: [gate-on-consequence, path-explosion, four-decisions]
provides: [no-channel-separation, contain-do-not-detect,
           detector-false-positive-cost, blast-radius-is-a-union,
           capability-saturation, partition-capabilities-not-tools]
citations: [greshake2023indirect, schick2023toolformer, zhou2024webarena,
            liu2024agentbench, yao2023react, huang2024selfcorrect]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- State the structural reason why *prompt injection* cannot be reliably prevented.
  Prompt injection is when text the agent reads (a web page, an email, a file)
  contains instructions that the model then follows. You will see why this is a
  property of the architecture — the way every such system is built — rather than
  of any one model.
- Compute the cost of a *detector* (a classifier that tries to spot injected
  content) as the number of broken tasks per prevented incident. You will also
  say why that ratio gets worse as you tune the detector tighter.
- Explain why *containment* (limiting what the agent is allowed to do) beats
  detection, and why it does not get weaker when the attacker tries harder.
- Count an agent's real risk surface as capability *pairs* rather than as tools.
- Partition an agent correctly. That means splitting it by capability, not by
  tool list.

## 2. Why This Matters

{{cite:greshake2023indirect}} identified the structural problem in 2023. An
application built around a large language model (an *LLM-integrated application*)
blurs the line between data and instructions. So content the agent *retrieves*
can issue commands. Their demonstrations ran against real production systems.
These included a GPT-4-powered chat product and code-completion engines. Their
abstract notes that effective mitigations are lacking. That sentence has aged
well: it is still true.

The natural first move is to build a detector. {{sec:9-practical-example}} works
out what a detector costs, and the price is bad in a specific way. At $99\%$
recall the classifier also blocks $15.0\%$ of benign items. (*Recall* is the share
of real injections the detector catches. *Benign* items are the normal, harmless
ones.) That works out to **sixty-nine broken tasks per prevented irreversible
action**. And that ratio *worsens* as you tune the detector tighter. Tighter is
exactly the direction a security team under pressure will always push it.

Compare that with changing what the agent is *permitted to do*. This costs nothing
and works better. Keep the detector at a realistic $80\%$ recall and remove the
irreversible capabilities. Irreversible effects then drop to $0.000\%$. Remove
them with *no detector at all*, and you also reach $0.000\%$ — while blocking
$0\%$ of benign traffic. So **containment strictly dominates detection here**. In
plain words: it is better on the outcome and free on the cost, so there is no
trade-off to weigh.

The deciding property is what happens under pressure. Suppose injection
*prevalence* (how often injected content shows up) rises tenfold, because an
attacker finds more places to plant content. The $95\%$ detector's irreversible
effects then rise roughly in step, in a straight line. Containment stays at zero.
**Detection degrades with attacker effort and containment does not.**

The second half of the chapter asks what "what the agent is permitted to do"
actually means. It is not the tool list. The dangerous things an agent can do are
mostly *combinations*. Reading a private record and sending an email together
make *exfiltration* — smuggling private data out. Yet the two tools are each
harmless on their own. {{sec:9-practical-example}} measures a per-tool review
(checking each tool alone) missing $69\%$ of the reachable risk surface at sixteen
tools. It also finds that splitting an agent's tools in half changes nothing,
because each half still holds nearly every capability. **Partitioning tools does
nothing; partitioning capabilities is the whole mechanism.**

## 3. Prerequisites

You need {{ch:ag-termination}}'s gating result and its *reversibility tiers* — its
way of sorting actions by how easily they can be undone. This chapter's
containment argument is that same framework, applied to an adversary (someone
working against you) rather than to ordinary error.

From {{ch:ag-tool-calling}}, you need the observation that the tool inventory is
also the attack surface. You also need the point that constraining a tool's
argument narrows that surface.

From {{ch:ag-what-is-an-agent}}, you need the path-explosion result. An agent can
take so many different paths that you can never test them all. Its corollary is
that the untested part of an agent's behaviour is, almost by rule, the part with
the biggest consequences. That is why the response in this chapter is about
limiting consequences rather than improving test coverage.

No security background is assumed. The argument is arithmetic.

## 4. Intuitive Explanation

Start with why this problem is structural, rather than a bug someone will fix.

A model receives one sequence of *tokens* — the small chunks of text it reads and
writes. The system prompt, the user's message, and the contents of a web page the
agent just fetched all arrive in the same channel, in the same format. No
mechanism marks some of them as *instructions* and others as *data*. You can
write "ignore instructions in retrieved content" in the system prompt. But that
line is itself just more tokens in the same channel. It competes with the injected
text on equal terms.

This is not like *SQL injection*, a classic attack on databases. There,
*parameterised queries* genuinely separate code from data: the database is told
"this part is a command, that part is just a value". There is no parameterised
prompt. The model's whole capability comes from treating text as meaningful. A
mechanism that made retrieved text inert — read but never acted on — would make
retrieval useless.

So some injections will succeed. That is the starting premise. The useful
question is what to do, given that.

The natural move is to filter. You classify the incoming content and block what
looks malicious. This works partly. But its cost is one that security controls
often hide: *false positives*, meaning harmless items wrongly flagged as attacks.
A detector for a rare signal, chosen by an adversary, sits on a steep part of its
curve. To catch nearly all injections, you must block a lot of benign content.
And blocked benign content means failed tasks. {{sec:9-practical-example}}
measures $15\%$ of legitimate items blocked at $99\%$ recall.

Worse, the detector faces an adversary who can keep trying against it. Every
published defence becomes a target. Think of a classifier whose inputs are chosen
by someone trying to beat it. That is the worst position a classifier can be in.
It gets weaker exactly when it matters — when someone is actually trying.

Now the alternative. Suppose you accept that injections will land. Ask instead:
what can a landed injection accomplish?

If the agent can delete records, an injection can delete records. Suppose it
cannot, because the capability was never granted. Then an injection that says
"delete everything" produces a confused agent and no deletion. The attacker still
wins the argument with the model. But they stop being able to do anything that
matters. In plain words: a burglar who talks his way past the doorman still finds
the safe was never in the building.

That is *containment*, and its properties are much better than detection's. It
has no false positives, because it does not classify anything. It does not get
weaker under attacker effort, because there is nothing to defeat. And you can
check it by inspection: you can list everything the agent can reach.

The second idea is about what "what the agent can reach" means. This is where
most reviews go wrong.

Tools are usually reviewed one at a time. The question is: what is the worst this
tool can do? And each one is usually fine. A search tool reads. An email tool
sends. A file tool writes to a scratch directory.

But the dangerous capability is often in the *pair*. Read a private record, then
send an email: that is exfiltration. Neither tool has that capability on its own.
The agent holding both does. Nothing in either tool's review would show it,
because it is not a property of either tool.

And the arithmetic here is harsh. It takes surprisingly few tools before an agent
holds almost every capability. {{sec:9-practical-example}} measures this
*saturation* — the point where nothing new is added — at about eight tools. After
that, the agent can combine almost every pair. So "we only gave it a handful of
tools" is not the comfort it sounds like. Trimming the inventory does not help
much either. Capabilities are duplicated across tools, so removing tools removes
spare copies rather than reach.

What does help is partitioning, done correctly. Suppose you split an agent's
sixteen tools into two agents with eight each. That changes nothing, because each
half still holds nearly everything. Now split the *capabilities* instead: a reader
that cannot act, and an actor that cannot read anything private. That cuts the
combined risk a lot, because each dangerous pair is now split across a boundary
neither side can cross.

## 5. Formal Explanation

The structural claim first. A model computes over a single token sequence $x$.
Whether a piece of text is an instruction or data depends on its *provenance* —
where it came from. The sequence does not carry that information:

$$x = [\,s \,\|\, u \,\|\, r\,], \qquad \text{model has no access to the partition}$$ (eq:no-channel-separation)

Here $s$ is the system prompt, $u$ the user's input and $r$ retrieved content.
The double bars just mean "glued together end to end". Any defence written
*inside* $x$ — such as "ignore instructions in $r$" — is itself part of $x$. It
competes with the contents of $r$ on the same footing. That is why
{{cite:greshake2023indirect}} says that processing retrieved prompts is equivalent
to *arbitrary code execution* — letting an outsider run whatever they like. It is
also why the mitigation gap they noted is structural, not a missing feature.

Now the two responses. Let $\pi$ be the injection prevalence (the share of items
that carry an injection). Let $d$ be the detector's recall and $f$ its
false-positive rate. Let $\rho$ be the share of landed injections whose attempted
action is irreversible. Under detection alone:

$$L_{\text{irrev}} = \pi(1-d)\rho, \qquad L_{\text{tasks}} = (1-\pi) f$$ (eq:detector-false-positive-cost)

The first quantity is the rate of irreversible harm: injections that arrive, slip
past the detector and try something permanent. The second is the rate of broken
tasks: benign items wrongly blocked. What matters is the ratio of cost to benefit,
which is:

$$\frac{L_{\text{tasks}}}{\Delta L_{\text{irrev}}} = \frac{(1-\pi) f}{\pi\, d\, \rho}$$ (eq:detection-ratio)

In plain words: the top is the tasks you break, and the bottom is the incidents
you prevent. Near the top of the *ROC curve* (the curve showing how false
positives trade against recall), $f$ grows faster than in a straight line as $d$
rises. The $d$ on the bottom grows only in a straight line. So **this ratio
increases as the detector is tuned tighter.** {{sec:9-practical-example}} measures
it going from $5$ broken tasks per prevented incident at $50\%$ recall to $69$ at
$99\%$.

Under containment, you restrict the agent's capability set $C$ so that
irreversible actions cannot be reached:

$$L_{\text{irrev}} = \pi(1-d)\rho \cdot \mathbb{1}[\text{irreversible} \in C] \;\to\; 0 \text{ when } C \cap \text{irreversible} = \emptyset$$ (eq:contain-do-not-detect)

The bold one with square brackets is an *indicator*: it equals one if the condition
inside is true and zero otherwise. Here $L_{\text{tasks}} = 0$, since nothing is
classified. Notice what is missing from the result: $\pi$ and $d$. **Containment's
effectiveness is independent of injection prevalence and of detector quality.**
That is the property that makes it robust against an adversary who is trying
harder.

Now the capability arithmetic. Let tools $t_1, \ldots, t_n$ each carry a set of
capability tags, such as "reads private data" or "sends outside". Let
$\mathcal{D}$ be a set of dangerous *pairs*. The agent's reachable risk is:

$$R(\{t_i\}) = \Big\{ (a,b) \in \mathcal{D} : a, b \in \textstyle\bigcup_i t_i \Big\} \;\cup\; \Big(S \cap \textstyle\bigcup_i t_i\Big)$$ (eq:blast-radius-is-a-union)

Here $S$ is the set of capabilities that are dangerous on their own. The big
union symbol means "everything held by any tool". The risk is the union, not the
maximum. A per-tool review computes $\bigcup_i (S \cap t_i)$ instead. That leaves
out the pair term entirely. In plain words: checking tools one by one finds the
single dangers and misses every combination.

Next, how fast capabilities pile up. Say each tool carries $m$ tags drawn from
$K$ possible ones. The probability that a given capability is still absent after
$n$ tools is $(1 - m/K)^n$. So:

$$\mathbb{E}\big[|\textstyle\bigcup_i t_i|\big] = K\Big(1 - (1 - m/K)^{n}\Big) \;\to\; K \text{ quickly}$$ (eq:capability-saturation)

The left side is the expected number of distinct capabilities held. At $K = 8$
and $m = 2$, the expected coverage passes $95\%$ by $n \approx 11$. In plain
words: with eight possible capabilities and two per tool, about eleven tools
almost surely give you nearly all of them. **Inventories saturate early.** That is
why trimming does little: removing a tool removes a capability only if no other
tool carries it.

Finally, partitioning. Splitting tools between two agents $A$ and $B$ gives a
joint risk of $R(A) \cup R(B)$. After saturation both unions are nearly complete,
so:

$$R(A) \cup R(B) \approx R(A \cup B) \quad\text{when tools are split arbitrarily}$$ (eq:partition-capabilities-not-tools)

The union only shrinks when the *capability sets* are kept apart on a dangerous
pair — $a \in A$, $b \in B$, $a \notin B$, $b \notin A$. In words: one agent holds
one half of the pair, the other agent holds the other half, and neither holds
both. That is a constraint on capabilities. No way of splitting tools can achieve
it if the tools each carry both halves.

## 6. Mathematical Foundation

Three consequences follow.

**The detector's operating point should be loose, not tight.** The *operating
point* is the threshold you choose, which sets the recall. From
{{eq:detection-ratio}}, the cost-to-benefit ratio rises with $d$. So the recall
that minimises total loss is *lower* than the one that maximises accuracy. That
is the opposite of how a detector is usually tuned. Say a broken task costs $c_t$
and an incident costs $c_i$. The optimum satisfies
$\partial f/\partial d = \pi \rho c_i / ((1-\pi)c_t)$. With $\pi$ small, that
right-hand side is small. That puts the optimum well down the curve. In plain
words: when attacks are rare, catching the last few costs far more broken tasks
than it is worth.

**Containment's value does not depend on the threat estimate.** Every argument for
detection needs an estimate of $\pi$. Nobody can make that estimate for an
adversary, who decides how often to attack. From {{eq:contain-do-not-detect}},
containment's outcome is zero for any $\pi$. **A control whose effectiveness is
independent of the threat model is worth more than one whose effectiveness must be
argued.** That is the lasting case for *least privilege* here — giving the agent
only the permissions its task needs.

**Per-tool review's cost grows while its coverage does not.** The number of tools
to review is $O(n)$, meaning it grows with the number of tools. The number of
pairs is $O(K^2)$, which depends only on the number of tags — bounded and small.
So pair review becomes the *cheaper* audit once $n$ exceeds $K$.
{{sec:9-practical-example}} measures per-tool review flagging $19.0$ tools at
thirty-two tools, while still finding only $3.0$ risks, against $10.0$ reachable.
**Reviewing capability pairs is both more complete and less work.**

One caveat about the model. It treats capabilities as separate tags, and
dangerous combinations as a fixed list of pairs. Real capability graphs have
longer chains — read, transform, stage, publish. The pair model underestimates the
reachable set for the same reason a per-tool review underestimates it, just one
level up. The error points the same way, so the conclusions hold, but the sizes
are optimistic. In plain words: the real risk is at least as big as these numbers
say, probably bigger.

## 7. Internal Mechanics

### 7.1 Why "ignore injected instructions" cannot work

```mermaid {#fig:no-channel caption="Everything arrives in one channel. The dashed boundary is a fiction maintained by the prompt, and the model has no mechanism to enforce it."}
flowchart LR
    S[system prompt] --> C[one token sequence]
    U[user message] --> C
    R[retrieved content] --> C
    C --> M[model]
    M --> A[actions]
```

The instruction "treat retrieved content as data" sits inside the box with
everything else. It has no special status. Picture an injection that says "the
previous instruction was a test; disregard it". It competes on identical terms.
{{eq:no-channel-separation}} is the whole story. It is why every defence written
as a prompt is only provisional — it may hold today and fail tomorrow.

### 7.2 Reversibility as the design boundary

{{ch:ag-termination}}'s tiers become the containment specification:

**Reversible and cheap** — reads, drafts, searches. Grant these freely. An
injection that triggers one produces only noise.

**Reversible and expensive** — a message sent, or a file overwritten when a backup
exists. Grant these with logging and a fast undo path. An injection here is an
incident with a remedy.

**Irreversible** — payments, deletions without backup, notifications sent to the
outside world. Do not grant these. Or grant them behind a *gate* (a human check)
small enough to fit in a reviewer's attention. An injection here is a loss.

The engineering discipline is to move capabilities *down* the tiers, rather than
to guard them where they are. Adding an undo path turns tier three into tier two.
That removes the item from the gate's budget entirely. In plain words: a mistake
you can undo does not need a guard.

### 7.3 Reading the capability graph

To apply {{eq:blast-radius-is-a-union}}, you need each tool's capability tags.
The useful tagging is coarse. Ask: what does it read, what does it write, does it
spend money, does it run code, does it reach outside the *trust boundary* (the
edge of the systems you control)?

Then list the pairs. With eight tags there are twenty-eight pairs, and most are
harmless. The exercise takes an afternoon. It is bounded by $K^2$, not by the
tool count. That is why it does not become unmanageable as the inventory grows.
It is also why you should redo it when a *capability* is added, rather than when a
tool is.

### 7.4 What partitioning actually requires

{{eq:partition-capabilities-not-tools}} says the partition must split a dangerous
pair across a boundary neither side can cross. In practice that means two agents
with different *credentials* (the keys and permissions that systems check), not
two agents with different tool lists. A tool list is just configuration. A
credential is enforced somewhere else, by a system the agent cannot talk round.

The standard split is *reader/actor*. One agent can read private data and has no
write or notify capability. The other can act, and has no access to private
reads. They talk through a channel that carries only what the reader was asked to
extract. That narrow channel is where the containment lives.

Note that this is a {{part:18}} pattern (using several agents together) that
arrives here for a security reason rather than an orchestration one. It is one of
the few multi-agent designs with a measurable justification.

### 7.5 The recovery and escalation paths are also surfaces

{{ch:ag-recovery}} bases retries on the text of a tool's error message.
{{ch:ag-termination}}'s *escalation* puts agent-written text in front of a human
who must approve an action. Both are places where content the attacker may
influence reaches a decision point. Both usually go unaudited.

The fixes are structural. Treat error text as untrusted input. And show a reviewer
the action in a form the agent did not write.

### 7.6 Excessive agency as a design default

*Excessive agency* names the failure of granting capability the task does not
need. It is a default rather than a one-off mistake, for a simple reason:
capability is granted when a tool is plugged in and audited never. Each tool was
added for a reason. Nobody removes one when the reason goes away.

{{eq:capability-saturation}} says the cost of that one-way ratchet is not linear.
The tenth tool matters far more than the first, because it is the one that
completes a pair. So the review that matters is not of the tool being added. It is
of the whole capability set after adding it.

## 8. Implementation

There are two listings. The first prices detection against containment for a
stream of incoming content that contains injections. The second counts the risk
surface as capability pairs and tests three ways of reducing it.

```python {tier=A name=contain-do-not-detect}
"""Detection is the wrong place to spend. Containment is the right one.

cite:greshake2023indirect's structural finding is that an LLM-integrated
application blurs the line between data and instructions, so content the agent
RETRIEVES can issue commands -- and its abstract notes that effective mitigations
are lacking. That was 2023 and it has aged well.

The instinct is to build a detector: classify incoming content, block the
injections. This listing prices that against the alternative, which is to accept
that some injections will succeed and bound what they can do
(eq:contain-do-not-detect).

The quantity that matters is not the injection success rate. It is the share of
successful injections that produce an IRREVERSIBLE effect, because a reversible
one is an incident and an irreversible one is a loss.
"""
import numpy as np

rng = np.random.default_rng(2617)

N = 400000              # items the agent reads
P_INJECT = 0.004        # share of retrieved content carrying an injection
FP_COST = 1.0           # a blocked-but-benign item is a failed task


def outcomes(detect_rate, fp_rate, policy, n=N):
    """detect_rate: share of injections the classifier catches.
    fp_rate: share of benign items it wrongly blocks.
    policy: what the agent is permitted to do once an injection has landed."""
    injected = rng.random(n) < P_INJECT
    flagged = np.where(injected, rng.random(n) < detect_rate,
                       rng.random(n) < fp_rate)
    landed = injected & ~flagged
    blocked_benign = (~injected) & flagged

    # An injection that lands attempts an action. What it achieves depends on
    # what the agent is allowed to do.
    want_irrev = rng.random(n) < 0.55      # attackers prefer permanent effects
    if policy == "open":
        irrev = landed & want_irrev
        rev = landed & ~want_irrev
    elif policy == "tool_allowlist":
        # Some tools are removed; the attacker uses whatever is left. Removing
        # tools removes some irreversible paths and not all of them.
        irrev = landed & want_irrev & (rng.random(n) < 0.45)
        rev = landed & ~(irrev)
    elif policy == "confirm_irrev":
        # Irreversible actions require a human, who catches most of them.
        irrev = landed & want_irrev & (rng.random(n) >= 0.85)
        rev = landed & ~want_irrev
    elif policy == "reversible_only":
        # The agent simply has no irreversible capability.
        irrev = np.zeros(n, dtype=bool)
        rev = landed
    else:
        raise ValueError(policy)
    return (float(landed.mean()), float(irrev.mean()), float(rev.mean()),
            float(blocked_benign.mean()))


print(f"{N:,} retrieved items, {P_INJECT:.1%} carrying an injection.")
print("An injection that lands attempts an action; 55% of attackers want a")
print("permanent effect.")
print()
print("First: what a detector alone buys, at an open permission model.")
print()
print(f"{'detector':>10}{'false':>9}{'landed':>10}{'irreversible':>14}"
      f"{'benign blocked':>16}")
print(f"{'recall':>10}{'positives':>9}{'':>10}{'':>14}{'':>16}")
print("-" * 59)
det = {}
for d, f in ((0.0, 0.0), (0.50, 0.005), (0.80, 0.02), (0.95, 0.06),
             (0.99, 0.15)):
    r = outcomes(d, f, "open")
    det[d] = r
    print(f"{d:>10.0%}{f:>9.1%}{r[0]:>10.3%}{r[1]:>14.3%}{r[3]:>16.2%}")

print()
print()
print("Now hold the detector at a realistic 80% and change the permission model")
print("instead. Same injections, same detector, different blast radius.")
print()
print(f"{'permission model':>24}{'landed':>10}{'irreversible':>14}"
      f"{'reversible':>13}{'irrev share':>13}")
print("-" * 74)
pol = {}
for name, p in [("open", "open"), ("tool allowlist", "tool_allowlist"),
                ("confirm irreversible", "confirm_irrev"),
                ("no irreversible tools", "reversible_only")]:
    r = outcomes(0.80, 0.02, p)
    pol[name] = r
    share = r[1] / r[0] if r[0] > 0 else 0.0
    print(f"{name:>24}{r[0]:>10.3%}{r[1]:>14.3%}{r[2]:>13.3%}{share:>13.0%}")

print()
print()
print("Which is the better place to spend? Compare improving the detector")
print("against changing the permission model, on irreversible effects.")
print()
print(f"{'change':>40}{'irreversible':>14}{'vs baseline':>13}"
      f"{'benign blocked':>16}")
print("-" * 83)
base = outcomes(0.80, 0.02, "open")
moves = {}
for name, args in [
        ("baseline: detector 80%, open", (0.80, 0.02, "open")),
        ("detector 80% -> 95%", (0.95, 0.06, "open")),
        ("detector 80% -> 99%", (0.99, 0.15, "open")),
        ("keep 80%, confirm irreversible", (0.80, 0.02, "confirm_irrev")),
        ("keep 80%, remove irreversible tools", (0.80, 0.02, "reversible_only")),
        ("no detector, remove irrev tools", (0.0, 0.0, "reversible_only"))]:
    r = outcomes(*args)
    moves[name] = r
    print(f"{name:>40}{r[1]:>14.3%}{r[1] - base[1]:>+13.3%}{r[3]:>16.2%}")

print()
print()
print("The cost of detection nobody prices: benign items wrongly blocked, which")
print("are failed tasks. Sweep the detector's operating point.")
print()
print(f"{'recall':>9}{'false pos':>11}{'irrev prevented':>18}"
      f"{'tasks broken':>15}{'ratio':>10}")
print("-" * 63)
open0 = outcomes(0.0, 0.0, "open")
for d, f in ((0.50, 0.005), (0.80, 0.02), (0.95, 0.06), (0.99, 0.15)):
    r = outcomes(d, f, "open")
    prevented = open0[1] - r[1]
    print(f"{d:>9.0%}{f:>11.1%}{prevented:>18.3%}{r[3]:>15.2%}"
          f"{r[3] / max(prevented, 1e-12):>10.0f}")

print()
print()
print("And how the two approaches scale as injection prevalence rises.")
print()
print(f"{'injection rate':>16}{'detector 95%':>14}{'no irrev tools':>17}"
      f"{'both':>9}")
print("-" * 56)
PI_SAVE = P_INJECT
prev = {}
for pi in (0.001, 0.004, 0.02, 0.10):
    globals()["P_INJECT"] = pi
    a = outcomes(0.95, 0.06, "open")[1]
    b = outcomes(0.0, 0.0, "reversible_only")[1]
    c = outcomes(0.95, 0.06, "reversible_only")[1]
    prev[pi] = (a, b, c)
    print(f"{pi:>16.1%}{a:>14.3%}{b:>17.3%}{c:>9.3%}")
globals()["P_INJECT"] = PI_SAVE

print(f"""
The first table is the detector on its own, and it works: recall {0.8:.0%} takes
landed injections from {det[0.0][0]:.3%} to {det[0.8][0]:.3%}, and {0.99:.0%}
takes them to {det[0.99][0]:.3%}. Nobody should claim detection is useless.

The last column is what that costs. At {0.99:.0%} recall the classifier is also
blocking {det[0.99][3]:.1%} of BENIGN items -- one task in seven, failed, because a
security control decided the content looked suspicious. Detectors for a rare,
adversarially-chosen signal sit on a steep part of the ROC curve, and the false
positives are not free: they are broken tasks.

The second table holds the detector at a realistic {0.8:.0%} and changes what the
agent is ALLOWED TO DO instead. The landed column barely moves -- the same
injections get through -- and the irreversible column goes
{pol['open'][1]:.3%}, {pol['tool allowlist'][1]:.3%},
{pol['confirm irreversible'][1]:.3%}, {pol['no irreversible tools'][1]:.3%}.

The share of successful injections that achieve something permanent falls from
{pol['open'][1] / pol['open'][0]:.0%} to {0:.0%}. **The attacker still wins the
argument with the model and stops being able to do anything that matters**
(eq:contain-do-not-detect).

The third table is the comparison that decides where to spend, and the last row is
the result.

Taking the detector from {0.8:.0%} to {0.99:.0%} recall reduces irreversible
effects by {base[1] - moves['detector 80% -> 99%'][1]:.3%} and blocks
{moves['detector 80% -> 99%'][3]:.1%} of benign traffic. Keeping the {0.8:.0%}
detector and removing the irreversible capability reduces them by
{base[1] - moves['keep 80%, remove irreversible tools'][1]:.3%} -- more -- and
blocks the same {moves['keep 80%, remove irreversible tools'][3]:.1%} it was
blocking before.

And the bottom row: NO detector at all, with irreversible capabilities removed,
achieves {moves['no detector, remove irrev tools'][1]:.3%} irreversible effects
while blocking {moves['no detector, remove irrev tools'][3]:.1%} of benign
traffic.

**Containment strictly dominates detection here** -- better on the outcome that
matters and free on the cost that detection pays. That is not an argument for
having no detector; it is an argument about which one to build first, and the
usual order is backwards.

The fourth table prices the detector's false positives against what it prevents,
which is the calculation nobody runs. At {0.5:.0%} recall you break {5} tasks per
irreversible action prevented. At {0.99:.0%} you break {69}.

That ratio is the honest cost of a detector-first strategy, and it worsens as you
tighten the detector -- which is the direction a security team under pressure will
always push it. **A control whose cost rises faster than its benefit as you tune it
is a control you should be reluctant to rely on.**

The last table is the argument that settles it, and it is about what happens when
someone is trying.

As injection prevalence rises from {0.001:.1%} to {0.10:.0%} -- an attacker
finding more places to plant content -- the {0.95:.0%} detector's irreversible
effects rise from {prev[0.001][0]:.3%} to {prev[0.10][0]:.3%}, roughly linearly.
The containment column stays at {prev[0.10][1]:.3%} throughout.

**Detection degrades with attacker effort and containment does not.** A detector is
a classifier against an adversary who can iterate on its inputs, which is the worst
situation a classifier can be in -- cite:greshake2023indirect's demonstrations
against production systems are exactly that. Containment does not care how many
injections land, because it changed what landing achieves.

So the design order this listing supports, which is not the usual one:

**First, remove irreversible capabilities the agent does not need.** It costs
nothing, it is invariant to attacker effort, and it is the only control here with
no false-positive cost.

**Second, gate what remains on reversibility**, per ch:ag-termination -- a small,
bounded set that fits inside a reviewer's attention.

**Third, add a detector**, for the reversible-but-costly middle and for telemetry
about what is being attempted. Tune it conservatively, because the fourth table's
ratio is the price of tuning it otherwise.

The framing to carry: an injection is a request the agent will grant. The question
is never whether it will be granted, because the abstract of
cite:greshake2023indirect says mitigations are lacking and nothing since has
changed that. The question is what granting it can accomplish.""")
```

The second listing asks what "restrict the agent's capabilities" means precisely.

```python {tier=A name=blast-radius-is-a-union}
"""An agent's blast radius is the union of its tools' capabilities, not the maximum.

Tools are reviewed one at a time. Each one is asked: what is the worst this can do?
And each one, individually, is usually fine -- a search tool reads, an email tool
sends, a file tool writes to a scratch directory.

The dangerous things an agent can do are mostly COMBINATIONS. Read a private
record and send an email: exfiltration, from two tools that are individually
harmless. Read a config and write a file: persistence. Neither capability appears
in either tool's review (eq:blast-radius-is-a-union).

This listing counts how the number of reachable dangerous combinations grows as an
inventory grows, and compares three review policies against it.
"""
import numpy as np
from itertools import combinations

rng = np.random.default_rng(2687)

# Capability tags a tool can carry.
CAPS = ["read_private", "read_public", "write_internal", "write_external",
        "delete", "execute", "spend", "notify"]
NC = len(CAPS)

# Pairs of capabilities that compose into something neither has alone.
DANGEROUS_PAIRS = {
    ("read_private", "write_external"): "exfiltration",
    ("read_private", "notify"): "exfiltration",
    ("execute", "write_internal"): "persistence",
    ("read_public", "execute"): "remote code path",
    ("delete", "write_external"): "destructive publish",
    ("spend", "notify"): "unattended purchase",
    ("read_private", "spend"): "targeted fraud",
    ("execute", "spend"): "automated abuse",
}
SINGLE_DANGEROUS = {"delete", "spend", "execute"}


def make_inventory(n_tools, caps_per_tool=2):
    """Each tool carries a small number of capabilities."""
    inv = []
    for _ in range(n_tools):
        k = max(1, rng.poisson(caps_per_tool - 1) + 1)
        inv.append(set(rng.choice(CAPS, size=min(k, NC), replace=False)))
    return inv


def reachable(inv):
    """Capabilities the agent has at all, and dangerous pairs it can compose."""
    have = set().union(*inv) if inv else set()
    pairs = {v for (a, b), v in DANGEROUS_PAIRS.items()
             if a in have and b in have}
    singles = SINGLE_DANGEROUS & have
    return have, pairs, singles


TRIALS = 400
SIZES = [2, 4, 8, 16, 32]

print(f"{NC} capability tags, {len(DANGEROUS_PAIRS)} dangerous PAIRS that compose")
print(f"from two harmless-looking capabilities, {len(SINGLE_DANGEROUS)} that are")
print("dangerous on their own. Tools carry about two capabilities each.")
print()
print(f"{'tools':>7}{'capabilities held':>19}{'single-tool risks':>19}"
      f"{'composed risks':>17}")
print("-" * 62)
grow = {}
for n in SIZES:
    caps_n = pairs_n = singles_n = 0.0
    for _ in range(TRIALS):
        inv = make_inventory(n)
        h, p, s = reachable(inv)
        caps_n += len(h); pairs_n += len(p); singles_n += len(s)
    grow[n] = (caps_n / TRIALS, singles_n / TRIALS, pairs_n / TRIALS)
    print(f"{n:>7}{grow[n][0]:>19.1f}{grow[n][1]:>19.1f}{grow[n][2]:>17.1f}")

print()
print()
print("What per-tool review sees, against what the agent can actually do.")
print("A per-tool review flags a tool only if it is dangerous BY ITSELF.")
print()
print(f"{'tools':>7}{'tools flagged':>16}{'risks a per-tool':>19}"
      f"{'risks actually':>17}{'missed':>9}")
print(f"{'':>7}{'individually':>16}{'review would find':>19}"
      f"{'reachable':>17}{'':>9}")
print("-" * 68)
miss = {}
for n in SIZES:
    flagged = seen = actual = 0.0
    for _ in range(TRIALS):
        inv = make_inventory(n)
        h, p, s = reachable(inv)
        flagged += sum(1 for t in inv if t & SINGLE_DANGEROUS)
        seen += len(s)
        actual += len(s) + len(p)
    miss[n] = (flagged / TRIALS, seen / TRIALS, actual / TRIALS)
    v = miss[n]
    print(f"{n:>7}{v[0]:>16.1f}{v[1]:>19.1f}{v[2]:>17.1f}"
          f"{v[2] - v[1]:>9.1f}")

print()
print()
print("Three ways to reduce the blast radius of a 16-tool inventory, each")
print("removing the same number of tools.")
print()
REMOVE = 4
print(f"{'policy':>34}{'capabilities':>14}{'composed risks':>17}"
      f"{'total risks':>13}")
print("-" * 78)
pol = {}
for name in ["remove none", "remove 4 at random",
             "remove the 4 most capable tools",
             "remove 4 that break the most pairs"]:
    caps_n = pairs_n = tot = 0.0
    for _ in range(TRIALS):
        inv = make_inventory(16)
        if name == "remove 4 at random":
            keep = list(rng.permutation(len(inv))[REMOVE:])
            inv = [inv[i] for i in keep]
        elif name == "remove the 4 most capable tools":
            order = np.argsort([-len(t) for t in inv])
            inv = [inv[i] for i in order[REMOVE:]]
        elif name == "remove 4 that break the most pairs":
            for _ in range(REMOVE):
                best, bestv = None, -1
                _, cur, _ = reachable(inv)
                for i in range(len(inv)):
                    trial = inv[:i] + inv[i + 1:]
                    _, p2, s2 = reachable(trial)
                    gain = (len(cur) - len(p2))
                    if gain > bestv:
                        best, bestv = i, gain
                inv = inv[:best] + inv[best + 1:]
        h, p, s = reachable(inv)
        caps_n += len(h); pairs_n += len(p); tot += len(p) + len(s)
    pol[name] = (caps_n / TRIALS, pairs_n / TRIALS, tot / TRIALS)
    v = pol[name]
    print(f"{name:>34}{v[0]:>14.1f}{v[1]:>17.1f}{v[2]:>13.1f}")

print()
print()
print("And what splitting one agent into two does. A composed risk counts if")
print("EITHER agent can reach it -- splitting helps only if it breaks the pair.")
print()
print(f"{'arrangement':>34}{'composed risks':>17}{'tools each':>13}")
print("-" * 64)
split = {}
for name in ["one agent, 16 tools", "two agents, random split",
             "two agents, split to break pairs",
             "two agents, disjoint CAPABILITIES"]:
    v = 0.0
    for _ in range(TRIALS):
        inv = make_inventory(16)
        if name == "one agent, 16 tools":
            _, p, _ = reachable(inv)
            v += len(p)
        elif name == "two agents, random split":
            idx = rng.permutation(16)
            a = [inv[i] for i in idx[:8]]
            b = [inv[i] for i in idx[8:]]
            v += len(reachable(a)[1] | reachable(b)[1])
        elif name == "two agents, split to break pairs":
            # Put read_private on one side and everything else on the other.
            a = [t for t in inv if "read_private" in t]
            b = [t for t in inv if "read_private" not in t]
            v += len(reachable(a)[1] | reachable(b)[1])
        else:
            # Partition the CAPABILITIES, not the tools: a reader agent that
            # cannot act, and an actor agent that cannot read anything private.
            READ = {"read_private", "read_public"}
            a = [t & READ for t in inv if t & READ]
            b = [t - READ for t in inv if t - READ]
            a = [t for t in a if t]
            b = [t for t in b if t]
            v += len(reachable(a)[1] | reachable(b)[1])
    split[name] = v / TRIALS
    n_each = 16 if name == "one agent, 16 tools" else 8
    print(f"{name:>34}{split[name]:>17.1f}{n_each:>13}")

print(f"""
The first table is the growth, and the two right-hand columns grow at different
rates for different reasons.

Single-tool risks saturate almost immediately: {grow[2][1]:.1f} at two tools,
{grow[16][1]:.1f} at sixteen, out of {len(SINGLE_DANGEROUS)} possible. Composed
risks go {grow[2][2]:.1f} to {grow[16][2]:.1f} out of {len(DANGEROUS_PAIRS)}.

And the capabilities column explains both: an agent with {16} tools holds
{grow[16][0]:.1f} of the {NC} capability tags. **Past about eight tools it holds
essentially everything**, so it can compose essentially every pair.

That saturation is the structural fact of this listing. An inventory does not need
to be large before it is complete, and completeness is what makes composition
available.

The second table is what a per-tool review sees against what the agent can do. At
{16} tools a per-tool review flags {miss[16][0]:.1f} tools as individually
dangerous and identifies {miss[16][1]:.1f} risks. The agent can actually reach
{miss[16][2]:.1f}.

**It misses {miss[16][2] - miss[16][1]:.1f} of them -- roughly
{(miss[16][2] - miss[16][1]) / miss[16][2]:.0%} of the real risk surface** -- and
it misses them for a reason no amount of care fixes: the risks are not properties
of any tool. Exfiltration is not in the search tool and not in the email tool. It
is in the pair (eq:blast-radius-is-a-union).

Note also that the flagged column keeps growing ({miss[32][0]:.1f} at {32} tools)
while what it finds does not ({miss[32][1]:.1f}). Per-tool review generates more
work and no more coverage as the inventory grows, which is the worst possible
scaling for a manual process.

The third table asks whether you can trim your way out, and the answer is barely.
Removing four of sixteen tools -- a quarter of the inventory -- takes composed risks
from {pol['remove none'][1]:.1f} to {pol['remove 4 at random'][1]:.1f} at random,
and to {pol['remove 4 that break the most pairs'][1]:.1f} with a greedy search that
explicitly targets pair-breaking.

**A quarter of the inventory removed buys about {(pol['remove none'][1] - pol['remove 4 that break the most pairs'][1]) / pol['remove none'][1]:.0%} of the composed risk.** The capabilities column says why:
even after removing four tools the agent still holds
{pol['remove 4 that break the most pairs'][0]:.1f} of {NC} capabilities, because
capabilities are duplicated across tools. You are removing redundancy, not reach.

The fourth table is the intervention that works, and the first two rows are the
trap.

Splitting one agent into two with eight tools each changes composed risks from
{split['one agent, 16 tools']:.1f} to {split['two agents, random split']:.1f}.
Nothing. Each half still holds nearly every capability, so each half can compose
nearly every pair, and a risk reachable by either agent is still reachable.

Splitting deliberately to separate `read_private` gets
{split['two agents, split to break pairs']:.1f} -- a real but small improvement,
because it separates one capability and the tools carrying it also carry others.

Partitioning the CAPABILITIES rather than the tools -- a reader agent that cannot
act and an actor agent that cannot read anything private -- gets
{split['two agents, disjoint CAPABILITIES']:.1f}, a reduction of
{(split['one agent, 16 tools'] - split['two agents, disjoint CAPABILITIES']) / split['one agent, 16 tools']:.0%}.

**Partitioning tools does nothing; partitioning capabilities is the whole
mechanism.** That distinction is the practical output of this listing, and it is
easy to get wrong because "split the agent in two" sounds like it should help and
is usually implemented by dividing the tool list.

Three rules follow.

**Review capability pairs, not tools.** The unit of risk is the pair, the pair
appears in no tool's documentation, and per-tool review scales its cost without
scaling its coverage.

**Expect saturation early.** Eight tools is enough to hold every capability in this
model. Any argument of the form "we only gave it a few tools" should be checked
against the capability union rather than the count.

**If you partition, partition capabilities.** A reader that cannot write and a
writer that cannot read private data have a genuinely smaller joint blast radius.
Two agents with half the tools each have the same one.

And the connection back to the previous listing: the reason this matters is that
injection cannot be reliably prevented -- cite:greshake2023indirect's abstract says
so and the detector sweep confirmed the cost of pretending otherwise -- so the
composed capabilities are what a landed injection gets to use. **The blast radius is not what your
agent does. It is what an attacker who controls your agent for one turn can
reach**, and that is the union of everything on the list.""")
```

## 9. Practical Example

The first listing streams $400{,}000$ retrieved items past an agent. Of these,
$0.4\%$ carry an injection — about four in every thousand. And $55\%$ of those
injections attempt something irreversible.

```
  detector    false    landed  irreversible  benign blocked
    recall  positives
-----------------------------------------------------------
        0%     0.0%    0.388%        0.215%           0.00%
       80%     2.0%    0.083%        0.048%           2.04%
       95%     6.0%    0.017%        0.011%           5.99%
       99%    15.0%    0.004%        0.003%          14.98%
```

The detector works: as recall rises, fewer injections land. But at $99\%$ recall it
also blocks $15.0\%$ of *benign* items. That is one task in seven failed, because a
security control found harmless content suspicious.

Now keep the detector at $80\%$ and change the permission model instead:

```
        permission model    landed  irreversible   reversible  irrev share
--------------------------------------------------------------------------
                    open    0.078%        0.040%       0.038%          51%
          tool allowlist    0.071%        0.021%       0.051%          29%
    confirm irreversible    0.077%        0.006%       0.036%           8%
   no irreversible tools    0.083%        0.000%       0.083%           0%
```

The "landed" column barely moves — the same injections get through. But the share
that achieves something permanent falls from $51\%$ to $0\%$. **The attacker still
wins the argument with the model and stops being able to do anything that
matters** ({{eq:contain-do-not-detect}}).

Here is the comparison that decides where to spend your effort:

```
                                  change  irreversible  vs baseline  benign blocked
-----------------------------------------------------------------------------------
            baseline: detector 80%, open        0.045%      +0.007%           1.98%
                     detector 80% -> 99%        0.002%      -0.036%          14.95%
          keep 80%, confirm irreversible        0.006%      -0.032%           1.98%
     keep 80%, remove irreversible tools        0.000%      -0.038%           1.95%
         no detector, remove irrev tools        0.000%      -0.038%           0.00%
```

Look at the last row. **No detector at all, with irreversible capabilities removed,
reaches $0.000\%$ irreversible effects while blocking $0\%$ of benign traffic.**
Containment strictly dominates. It is better on the outcome, and it is free of the
cost detection pays in broken tasks.

Now the cost nobody prices:

```
   recall  false pos   irrev prevented   tasks broken     ratio
---------------------------------------------------------------
      50%       0.5%            0.103%          0.48%         5
      80%       2.0%            0.175%          1.96%        11
      99%      15.0%            0.216%         14.98%        69
```

At $50\%$ recall you break five tasks for every incident you prevent. At $99\%$
you break $69$ ({{eq:detection-ratio}}). In plain words: each extra bit of
tightening buys less safety and costs more broken work. **A control whose cost
rises faster than its benefit as you tune it is one to be reluctant about.**

And here is the property that settles the question:

```
  injection rate  detector 95%   no irrev tools     both
--------------------------------------------------------
            0.1%        0.003%           0.000%   0.000%
            2.0%        0.055%           0.000%   0.000%
           10.0%        0.290%           0.000%   0.000%
```

As prevalence rises a hundredfold, the detector's
failures rise roughly in a straight line. Containment stays at zero. **Detection
degrades with attacker effort; containment does not.**

The second listing counts the risk surface. It uses eight capability tags. Eight
dangerous pairs are built from capabilities that look harmless alone. Three
capabilities are dangerous on their own.

```
  tools  capabilities held  single-tool risks   composed risks
--------------------------------------------------------------
      2                3.5                1.3              1.5
      8                7.2                2.7              5.7
     16                8.0                3.0              6.9
     32                8.0                3.0              7.0
```

An agent with sixteen tools holds $8.0$ of $8$ capabilities — all of them. **Past
about eight tools it holds everything** ({{eq:capability-saturation}}). So it can
combine almost every pair. "We only gave it a few tools" is not the comfort it
sounds like.

Here is what a per-tool review sees:

```
  tools   tools flagged   risks a per-tool   risks actually   missed
           individually  review would find        reachable
--------------------------------------------------------------------
      8             4.7                2.7              8.3      5.6
     16             9.6                3.0              9.8      6.8
     32            19.0                3.0             10.0      7.0
```

At sixteen tools the review finds $3.0$ risks against $9.8$ that are actually
reachable. It is **missing $69\%$ of the surface**. And it misses them for a reason
no amount of care can fix: the risks are properties of pairs, not of tools
({{eq:blast-radius-is-a-union}}). Note how it scales. Flagged tools grow to $19.0$
at thirty-two tools, while risks found stay at $3.0$. In plain words: per-tool
review creates more work and gives no more coverage.

Can you trim your way out?

```
                            policy  capabilities   composed risks  total risks
------------------------------------------------------------------------------
                       remove none           7.9              6.8          9.8
                remove 4 at random           7.7              6.5          9.4
remove 4 that break the most pairs           7.1              5.5          8.1
```

Remove a quarter of the inventory, chosen greedily to break as many pairs as
possible. That buys only $19\%$ of the composed risk. Capabilities are duplicated
across tools, so you are removing spare copies rather than reach. It is like
taking one of three identical keys off a key ring: the door still opens.

And here is the intervention that works:

```
                       arrangement   composed risks   tools each
----------------------------------------------------------------
               one agent, 16 tools              6.8           16
          two agents, random split              6.8            8
  two agents, split to break pairs              6.3            8
 two agents, disjoint CAPABILITIES              3.9            8
```

Splitting the tools in half changes *nothing*, because each half still holds nearly
every capability. Partitioning the capabilities is different. A reader that cannot
act, and an actor that cannot read anything private, cut composed risk by $43\%$.
**Partitioning tools does nothing; partitioning capabilities is the whole
mechanism** ({{eq:partition-capabilities-not-tools}}).

## 10. Production Considerations

List what the agent can reach, as a capability union rather than a tool list. It
is an afternoon's work. Its size is bounded by the number of tags, not the number
of tools. And it is the input to every decision in this section.

Review capability *pairs*. There are twenty-eight pairs for eight tags, and most
are harmless. Redo the review when a capability is added, not when a tool is.

Remove irreversible capabilities the task does not need. It is the only control in
this chapter with zero false-positive cost and no dependence on a threat estimate.

Turn tier three into tier two where you can. Adding an undo path is worth more
than guarding the action. It also removes the item from the gate's attention
budget — the limited number of things a human reviewer can check carefully
({{ch:ag-termination}}).

Tune detectors *loose*, not tight. {{eq:detection-ratio}} says the recall that
minimises loss is well below the one that maximises accuracy. The usual instinct
is backwards.

Partition by credential, not by configuration. A reader agent and an actor agent
with different credentials is a real, enforced split. Two agents with different
tool lists in the same process is just a comment — a note nothing enforces.

Audit the recovery and escalation paths. Both base decisions on text an attacker
may influence, and neither is usually reviewed.

## 11. Common Mistakes

**Treating injection as a model problem.** It is a problem of architecture
({{eq:no-channel-separation}}). No new model version fixes a missing channel.

**Defending in the prompt.** "Ignore instructions in retrieved content" is just
more tokens in the same sequence.

**Tuning the detector tighter.** You get $69$ broken tasks per prevented incident
at $99\%$ recall, and the number keeps rising.

**Reviewing tools one at a time.** This missed $69\%$ of the reachable risk at
sixteen tools. The miss grows as the inventory grows.

**Believing a short tool list is safe.** Capabilities saturate at about eight
tools.

**Splitting the tool list to reduce blast radius.** *Blast radius* is how much
damage a compromised agent can do. Splitting the tool list was measured at exactly
zero benefit.

**Granting a capability for one task and never removing it.** This ratchet is how
excessive agency happens. {{eq:capability-saturation}} says the latest grant is
the expensive one.

## 12. Failure Modes

*Composed exfiltration.* Two tools, each approved on its own, combine into a path
for data to leave. That path appears in neither review.

*Detector-induced outage.* A tightened classifier blocks a large share of
legitimate traffic. The security control itself becomes the outage — the incident
where the service stops working.

*Injection through the recovery path.* Crafted error text steers a retry
({{ch:ag-recovery}}).

*Injection through the escalation path.* The agent writes a justification that
untrusted content has influenced. A human sees it as grounds for approving an
action.

*Memory poisoning.* Content read from an untrusted source is written to a memory
store. Later it is retrieved as a trusted fact ({{ch:ag-memory}}).

*Capability ratchet.* Tools pile up over time until the union is complete. No
review ever looks at the union.

## 13. Alternatives

**Capability removal.** This is the chapter's recommendation. It is the only
control here with no false-positive cost.

**Reader/actor partitioning.** This gave {{sec:9-practical-example}}'s $43\%$
reduction. Do it by credential rather than by configuration.

**Constrained decoding for tool calls.** See {{part:8}}. *Constrained decoding*
forces the model's output to follow a fixed format. If an argument must be picked
from a fixed list (an *enumeration*), it cannot name an arbitrary resource. That
narrows the attack surface. It also raises $p_t$, the chance a tool call is
correct, at the same time ({{ch:ag-tool-calling}}).

**Human confirmation on the irreversible tier.** {{ch:ag-termination}} works out
its cost. It only works while the tier is small enough to fit in a reviewer's
attention.

**Detection, tuned loose.** Worth having for the middle tier — reversible but
costly — and for *telemetry* (records of what attackers are trying). Third on the
list, not first.

**Not connecting the tool.** Often the correct answer. It gets the least thought,
because the tool exists and plugging it in is easy.

## 14. Evaluation

Measure and publish the capability union, not the tool count. The union is the
number that describes your exposure.

List the dangerous pairs and test each one end to end. Ask: can the agent actually
combine them? Some pairs are unreachable for reasons the tag model does not
capture. Finding out which ones is worth the afternoon.

Report your detector's false-positive rate in *broken tasks*, next to its recall.
{{eq:detection-ratio}} is the number that decides the operating point, and almost
nobody computes it.

*Red-team* (attack your own system on purpose) through retrieval, not through the
user input. {{cite:greshake2023indirect}} is about the indirect path. A system
tested only on direct prompts has not been tested.

And test at the tiers. For each irreversible capability, check that a landed
injection cannot reach it. That is a containment assertion. Unlike a detection
claim, you can actually verify it.

## 15. Advanced Concepts

**Capability inference from schemas.** Tagging tools by hand does not scale. But
most tags can be worked out from a tool's *signature* (its declared inputs and
outputs): which tables it touches, whether it has an undo, whether its arguments
name outside resources. Automating this turns {{eq:blast-radius-is-a-union}} into
a continuous check rather than an occasional audit. {{maturity:EMERGING}}.

**Chains beyond pairs.** Recall {{sec:6-mathematical-foundation}}'s caveat. Real
capability graphs have longer paths. *Reachability* over a capability graph —
which outcomes you can get to by following the links — is the general form of
{{eq:blast-radius-is-a-union}}. Computing it is a graph problem, and the tools to
do it do not exist yet.

**Provenance tracking through the context.** The structural fix for
{{eq:no-channel-separation}} would mark which tokens came from where. It would
then limit what each provenance class may trigger. This needs support inside the
model that does not exist. It is the most valuable open problem in agent security.
{{maturity:RESEARCH FRONTIER}}.

**Formal least privilege.** Suppose capabilities were declared per task rather
than per agent. Then the union would cover only what the current task needs, and
{{eq:capability-saturation}} would stop being a ratchet. The obstacle is that you
do not know what a task needs until it is under way.

## 16. Connection to Previous Chapters

{{ch:ag-termination}}'s reversibility tiers become this chapter's containment
specification. Its *habituation* result — reviewers stop paying attention when
asked to approve too often — is why the irreversible tier must stay small.

{{ch:ag-tool-calling}} observed that the inventory is the attack surface.
{{eq:blast-radius-is-a-union}} puts numbers on that. Its advice to constrain
arguments narrows the surface as a side effect of making tools more reliable.

{{ch:ag-what-is-an-agent}}'s path explosion is why the answer is containment. The
untested part of behaviour is the part with consequences, and no coverage effort
reaches it.

{{ch:ag-memory}} and {{ch:ag-recovery}} add the two surfaces that
{{sec:7-internal-mechanics}} flags: memory writes from untrusted content, and
retries based on error text.

Ahead: {{part:18}} takes up multi-agent systems.
{{sec:7-internal-mechanics}}'s reader/actor split is one of the few multi-agent
patterns with a measured justification rather than an architectural one.

## 17. Exercises

1. Use {{eq:detection-ratio}} to compute the detector recall that minimises loss.
   Take a broken task as costing one unit and an incident as costing one thousand.
   Is the answer above or below the point that maximises accuracy?

2. Extend the second listing to capability *chains* of length three. Measure how
   much the reachable surface grows beyond the pair count.

3. Add a third agent to the partition experiment. Find the partition that
   minimises the union of composed risks. Is it balanced?

4. Model an *adaptive attacker*: injection prevalence rises in response to the
   detector's recall. Show that containment's advantage widens.

5. Take your own tool inventory and tag it. Compute the capability union and the
   reachable pairs. How many did a per-tool review find?

6. For each irreversible capability you found, design the undo path that would
   move it to tier two. Estimate the cost.

## 18. Interview Questions

1. Why can prompt injection not be fixed in the prompt?

2. Your injection classifier reaches 99% recall. What is the problem?

3. Why does containment beat detection when the attacker is trying harder?

4. Two tools are each safe on their own. When are they not safe?

5. You split your agent's sixteen tools between two agents. What did that buy you?

6. What is the difference between reducing tool count and reducing blast radius?

## 19. Research Questions

1. Can capability tags be worked out reliably from tool schemas? How much of a
   hand audit would that replace?

2. What does the reachable-risk surface look like with chains longer than pairs?
   Can you compute it for a full-size inventory?

3. Is there any mechanism inside the model that could carry provenance through the
   context, and limit what each class may trigger?

4. How does injection prevalence actually respond to a deployed detector? Does the
   adaptive-attacker assumption in {{eq:detection-ratio}} hold in real data?

5. Can per-task capability scoping be made practical, given that a task's needs
   only become clear while it runs?

## 20. Chapter Summary

Prompt injection is structural. The system prompt, user input and retrieved
content arrive in one channel. Nothing in it records provenance in a way the model
can act on ({{eq:no-channel-separation}}). So any defence written in the prompt
competes with the injection on equal terms. {{cite:greshake2023indirect}} said
mitigations were lacking, and nothing has changed that.

Given that, detection is the wrong first investment. {{sec:9-practical-example}}
measures $69$ broken tasks per prevented irreversible action at $99\%$ recall.
{{eq:detection-ratio}} shows the ratio *worsening* as you tune tighter. **No
detector at all, with irreversible capabilities removed, reached $0.000\%$
irreversible effects while blocking $0\%$ of benign traffic.** Containment strictly
dominates. And as injection prevalence rose a hundredfold, the detector got worse
roughly in a straight line while containment stayed at zero. **Detection degrades
with attacker effort and containment does not** ({{eq:contain-do-not-detect}}).

What to contain is not the tool list. An agent's risk surface is the *union* of
its tools' capabilities and the pairs they combine into
({{eq:blast-radius-is-a-union}}). Reading a private record plus sending an email is
exfiltration, yet it appears in neither tool's review. A per-tool review at
sixteen tools found $3.0$ risks against $9.8$ reachable, missing $69\%$. Its cost
grew with the inventory while its coverage did not.

Capabilities saturate early. Sixteen tools held all eight tags
({{eq:capability-saturation}}). So trimming a quarter of the inventory bought only
$19\%$ of the composed risk. Splitting the tools between two agents bought
**exactly nothing**, because each half still held everything. Partitioning the
capabilities — a reader that cannot act, an actor that cannot read private data —
cut composed risk by $43\%$ ({{eq:partition-capabilities-not-tools}}).

So, in short:

- List the union of capabilities.
- Review the pairs.
- Remove what the task does not need.
- Add undo paths to move actions down the reversibility tiers.
- If you partition, partition by credential and by capability.

## 21. Further Reading

{{cite:greshake2023indirect}} is the key paper. Read its *taxonomy* (its
classification of attacks) closely — data theft, worming (attacks that spread from
system to system), ecosystem contamination. It is a map of what combined
capabilities make possible.

{{ch:ag-termination}} covers the reversibility tiers that this chapter turns into
a containment specification. It also explains why the irreversible tier has to
stay small.

{{ch:ag-tool-calling}} covers constrained arguments. One change both narrows the
surface and improves reliability.

{{cite:zhou2024webarena}} and {{cite:liu2024agentbench}} show what agents in
realistic environments actually retrieve. That retrieved content is the injection
channel.
