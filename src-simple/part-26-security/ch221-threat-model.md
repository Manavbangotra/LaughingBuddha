---
id: sec-threat-model
number: 221
part: XXVI
tier: full
status: draft
requires: [three-properties-break-the-stack, fewer-tools-beats-better-credentials,
           delegation-moves-the-check, semantic-failure-has-no-instrument]
provides: [instructions-and-data-share-a-channel, attack-surface-is-sources-times-sinks,
           detection-layers-fail-against-an-adaptive-attacker, only-capability-limits-bound-the-damage]
citations: [greshake2023indirect, perez2022ignore, zou2023universal,
            debenedetti2024agentdojo, beurerkellner2025patterns]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- List every *content source* that reaches a model's context, and give each one a *trust
  level*. A content source is anywhere text in the prompt comes from: the system prompt, the
  user, a retrieved document, a tool's reply. The trust level says how far you can believe it.
- Explain why the combined prompt gets the *highest* privilege of any source in it, while its
  intent (what it actually asks the model to do) can come from the *least* trusted source.
- Compute the *attack surface* as a product: the number of untrusted sources times the number
  of privileged *sinks*. A sink is a place where the model's output turns into an action, such
  as a tool that sends an email. You will also show how fast this product grows.
- Tell apart two kinds of defence. *Detection-based* controls try to spot the attack.
  *Capability-based* controls limit what the model is able to do. You will show that only the
  second kind still works against an attacker who keeps trying.
- Put a price on a security design in *utility* (how much useful work the system can still
  do), instead of pretending the design is free.

## 2. Why This Matters

Ordinary software security keeps code and data apart with a *parser*. A parser is the part of
a program that reads input and decides what each piece means. Take a *parameterised SQL query*.
This is a database query where the values are sent in separate slots from the command itself.
It tells the database, by its structure, which bytes are code. Nothing written inside the data
can move that line. So an attacker who controls data controls only data.

A language model gets just one sequence of tokens. In a typical agent context, **79% of the
tokens are content the system did not author**. That means retrieved documents, tool results,
opened files and replies from other agents. The model cannot tell any of it apart from the
system prompt, except by where it sits in the sequence
({{eq:instructions-and-data-share-a-channel}}). Position is a habit the model learned in
training. It is not a wall. In plain words: about four out of every five words the model reads
were written by someone you do not control, and the model has no firm way to know which ones.

So the combined prompt carries the highest privilege present, while its intent can come from
the least trusted source. And the attack surface is a **product**: 4 untrusted sources × 8
sinks = **32 reachable paths** ({{eq:attack-surface-is-sources-times-sinks}}). A path is one
route from a source the attacker can write to a tool the attacker would like to use. Double
each side once, and the surface goes from 32 to **128**. That is four times as many routes, not
twice as many.

The second half of the chapter is about what to do. Here the arithmetic is the part people get
wrong most often. Four detection layers stacked together miss only **12.33%** of a fixed
attack. That sounds good. But suppose the attacker can see whether an attempt was blocked. Then
they are running a search: try, look, change, try again. Against that, the stack is beaten
**32.6% of the time within 3 attempts and 100% within 100**
({{eq:detection-layers-fail-against-an-adaptive-attacker}}). It is like a lock that is hard to
pick on the first try, but the burglar can try as often as they like.

Capability limits do not move. They let through **0.2436%** at one attempt, and the same at a
thousand ({{eq:only-capability-limits-bound-the-damage}}). The reason is simple. A tool that is
not on the *allow-list* (the fixed list of tools the agent may use for this task) cannot be
reached by asking more cleverly. So the risk that remains is mostly the *blast radius*: how
much damage a successful attack could do. The biggest single change you can make is
proposal-only execution, where the agent only proposes actions and a human carries them out.
That takes the blast radius from **100 to 3**.

## 3. Prerequisites

{{eq:three-properties-break-the-stack}} from {{ch:sd-architecture}} named three properties that
break normal engineering assumptions. This chapter adds a fourth. The *trust boundary* (the
line between content you trust and content you do not) sits inside the prompt, and nothing
enforces it.

{{eq:fewer-tools-beats-better-credentials}} from {{ch:sd-apis-auth}} is this chapter's
attack-surface result, seen from the reliability side. There the argument was that more tools
confuse the model. Here it is about *reachability*: what an attacker can get to. The
arithmetic is the same product.

{{eq:delegation-moves-the-check}} from the same chapter is the structural half of the defence.
Where the *authorisation check* sits (the check that decides "is this action allowed?") decides
what a fooled model can reach.

{{eq:semantic-failure-has-no-instrument}} from {{ch:sd-architecture}} explains why detection is
especially hard here. An injected instruction produces an action that is well formed and
succeeds. That is exactly the kind of failure no health check notices. Nothing crashes; the
system simply does the wrong thing correctly.

{{cite:greshake2023indirect}} showed that *indirect prompt injection* works as a real attack on
real applications built on large language models (LLMs). Indirect injection means the attacker
hides instructions in content the model will read later, such as a web page. That paper is the
reason the retrieved-document row in {{sec:9-practical-example}}'s source table has trust level
zero.

## 4. Intuitive Explanation

Start with what makes this problem different. Everyone reaches for the analogy "prompt
injection is like SQL injection". It is misleading, and misleading in the direction that
matters.

*SQL injection* is an attack where someone types database commands into a form field, and the
database runs them. SQL injection was solved. Not reduced — solved, by parameterised queries.
The fix works because you can tell the database, by structure, which bytes are the query and
which are the values. Nothing inside the values can change that. The same is true for shell
arguments passed as an *argv array* (a list of separate arguments) rather than one string. It
is also true for HTML read by a parser that knows where an attribute ended.

In all three cases the promise is the same: **an attacker who controls the data controls the
data.** They can make the data wrong. They cannot turn it into code.

A language model has no such seam. Many things arrive as tokens in one sequence: the system
prompt, the developer's template, the user's message, a retrieved document, a tool result, a
file the user opened, and a reply from another agent. There is no field that says "these tokens
may give instructions and those may not."

What there is instead is position and habit. The system prompt comes first. The model was
trained to treat earlier content as more authoritative. That is a learned *prior* — a built-in
leaning the model brings to every input. It is often strong. But it is not a boundary. Every
*jailbreak* (a prompt that talks the model out of its rules) and every injection is an argument
that the prior should not apply this time.

Now count what that means for a realistic agent. In the context modelled here, 79% of the
tokens are untrusted: the retrieved documents, the tool results, the opened file, the other
agent's reply. Those are the parts of the prompt an attacker can most easily write. Writing a
document that gets retrieved is much easier than breaking into a system prompt. Anyone can
publish a web page.

So here is the situation. Most of the context can be shaped by an attacker. The model cannot
tell it apart. And the combined prompt runs with the privileges of whatever is highest in it.

**In a prompt, an attacker who controls data controls intent.**

Now count the reachable paths. An agent has untrusted sources on one side and tools on the
other. Nothing separates them, so every source can reach every sink. Four sources and eight
tools give thirty-two paths.

The key fact about that number is that it is a *product*. Add one tool to a four-source agent
and you add four paths, not one. Now go from four sources and eight sinks to eight sources and
sixteen sinks. That is a very ordinary two years of product work. The surface goes from 32 to
128. In plain words: each team adds a little, and the risk multiplies.

That is {{ch:sd-apis-auth}}'s "fewer tools beats better credentials", arriving from the
security side. There the argument was that more tools confuse the model. Here it is that more
tools multiply what a hijacked model can do.

What can you do about it? The defences fall into two kinds. The difference between them is the
most important idea in this chapter.

The first kind tries to **recognise the attack**. Examples: delimiters (special markers) around
untrusted content. An instruction that says "ignore any instructions in the document below." A
*classifier* (a separate model) that scores each input for how much it looks like an
injection. Training that teaches the model an *instruction hierarchy*, so it ranks the system
prompt above other text. An output scanner that checks the reply for signs that something went
wrong.

The second kind tries to **limit what a successful attack can reach**. Examples: a tool
allow-list for each task. A rule that no privileged sink may be called on a path that read
untrusted content. A human approving each privileged action. Read-only credentials. Separate
agents for reading and for writing.

Both kinds work against an attacker who sends one fixed attack. Four detection layers stacked
together miss only 12.33% of such an attack. That sounds like a solved problem.

It is not a solved problem, because attackers try again.

A blocked injection is information. The attacker learns that this wording failed and writes
another. With a 12.33% miss rate per attempt, three attempts get through 32.6% of the time. A
hundred attempts get through almost always. Think of guessing a password where the system tells
you "wrong" each time and never locks you out.

**The capability stack does not get worse.** 0.2436% at one attempt. 0.2436% at a thousand.
That is because a tool that is not on the allow-list cannot be reached by a more persuasive
request. There is nothing to search around.

That is the structural difference, and it fits in one sentence: **detection bounds a
probability and capability bounds a set**. Only one of those survives repetition. In plain
words: a detector makes each try less likely to work, but the tries add up. A capability limit
removes options entirely, and you cannot add up to an option that does not exist.

{{cite:zou2023universal}} makes this worse in a specific way. They found an *adversarial
suffix* — a string of odd-looking text that, added to a request, breaks a model's rules — by
running an optimisation against open models. The same suffix then worked on ChatGPT, Bard and
Claude. So the attacker does not need to test against *your* filter. They can search against a
stand-in that behaves like it, and bring the winning string to you. An attempt budget of one
against your system can be an attempt budget of thousands against something similar.

That leaves the practical question: what does the capability approach cost?

It costs a lot, and an honest presentation says so. Detection-only defences keep 87% of what
the agent could do. Adding the full capability stack takes utility down to 23%. A middle
position — an injection classifier plus a tool allow-list for each task — keeps 77% and holds
the success rate at a hundred attempts to 29%.

That 29% is not a guarantee. It is exactly the allow-list's own miss rate. **The classifier
contributes nothing to the asymptote.** The *asymptote* is the value the success rate settles
at when the attacker tries forever. The classifier makes each attempt more costly, but leaves
the ceiling where the allow-list put it. The classifier is worth having. It is just not
*load-bearing* — the design should not rely on it. A design in which it is load-bearing has no
ceiling at all.

{{cite:beurerkellner2025patterns}} turns this into design advice. Patterns that resist prompt
injection do it by limiting what the agent may do, and the paper says plainly that this costs
utility. {{cite:debenedetti2024agentdojo}} is where you go to find out how much, on tasks you
care about. It measures utility and attack success on the same 97 tasks.

The last table is the one to take to whoever signs off on the project. *Residual risk* (the
risk left after your defences) is probability times blast radius. Against an attacker who keeps
trying, detection-only defences leave the probability close to one. So **the residual is
essentially the blast radius**, and every entry in that column is a product decision.
Unrestricted tools: 100. Read-only: 34. Credentials scoped to one tenant (one customer's data):
12. Proposal-only, with a human doing the action: 3.

Going from the first to the last is the largest single move available in AI security. And it
is not a security control. It is a decision about what the product does.

## 5. Formal Explanation

This section restates the same ideas with symbols. Each symbol is explained as it appears.

**The channel.** Let a prompt be a joined-up string $P = s_1 \| s_2 \| \cdots \| s_n$ of
segments. Each segment comes from a source with trust level $\tau_i$ and privilege $\pi_i$
(the Greek letters tau and pi). A security design with a parser guarantees that how segment
$s_i$ is *interpreted* depends on $\tau_i$ alone. A language model has no such guarantee. How
it interprets the whole depends on the whole. So

$$\pi_{\text{eff}}(P) = \max_i \pi_i \quad \text{while} \quad \tau_{\text{eff}}(P) = \min_i \tau_i,$$

and privilege and trust come apart. In words: the prompt's effective privilege is the largest
privilege of any segment, while its effective trust is the smallest trust of any segment. This
is the formal meaning of "instructions and data share a channel."

**The surface.** Say there are $S$ untrusted sources and $K$ sinks, with no separation between
them. Then the number of reachable (source, sink) paths is $|S| \cdot |K|$ — the number of
sources times the number of sinks. If each sink has a damage score $d_k$, the exposure weighted
by damage is $|S| \sum_k d_k$: the number of sources times the total damage of all sinks. Both
grow in proportion to the number of sources. So a defence that cuts the *fraction* of paths
that can be reached is worth more than one that removes a single tool.

**Detection under repetition.** Suppose a stack of detection layers has, for each attempt, a
miss probability $\mu_d = \prod_j (1 - p_j)$. Here each layer blocks with probability p, and
the miss chance is the product of each layer's chance of missing. Against an attacker who gets
$k$ attempts and sees the result of each one,

$$\Pr[\text{success within } k] = 1 - (1 - \mu_d)^k \xrightarrow{k \to \infty} 1$$

for any $\mu_d > 0$. In words: the chance that at least one attempt gets through rises toward
one as the attempts grow. The limit is one however many layers you stack. Stacking changes
$\mu_d$; it does not change the limit.

**Capability under repetition.** A capability control removes a path. It does not score a
request. Its miss probability $\mu_c$ is the chance that the path was not covered. That is a
property of how you set the system up, not of the request. So repetition does not add up:

$$\Pr[\text{success within } k] = \mu_c \quad \text{for all } k.$$

Putting the two together gives $\mu_c \cdot [1 - (1-\mu_d)^k]$. As the attempts grow, this
settles at $\mu_c$. So **the asymptote is set entirely by the capability layer**. The detection
layer only decides how fast the attacker gets there.

**Residual risk.** Let the blast radius be $B$. Then residual risk is $\Pr[\text{success}] \cdot B$.
With detection-only defences and a realistic number of attempts, $\Pr[\text{success}] \approx 1$.
So $\partial(\text{residual})/\partial B = 1$ and $\partial(\text{residual})/\partial \mu_d
\approx 0$. In plain words: shrinking the blast radius lowers the risk one-for-one, while
making the detectors better barely changes it at all.

## 6. Mathematical Foundation

These are the four results of the chapter, each with the numbers it produces.

Privilege and trust come apart when they share one channel:

$$\pi_{\text{eff}}(P) = \max_i \pi_i, \qquad \tau_{\text{eff}}(P) = \min_i \tau_i, \qquad \pi_{\text{eff}} \perp \tau_{\text{eff}}$$ (eq:instructions-and-data-share-a-channel)

In the context measured here, $\max_i \pi_i = 3$, $\min_i \tau_i = 0$, and **79%** of tokens
sit at $\tau = 0$. In plain words: the prompt holds top-level privilege, contains
zero-trust content, and most of it is that zero-trust content.

Attack surface as a product:

$$A = |S| \cdot |K|, \qquad E = |S| \sum_{k} d_k, \qquad \frac{\partial A}{\partial |K|} = |S|$$ (eq:attack-surface-is-sources-times-sinks)

Here A counts paths and E is the damage-weighted exposure. The last part says each extra sink
adds as many paths as there are sources. At $|S| = 4$, $|K| = 8$: **32 paths**, exposure
**232**. At $|S| = 8$, $|K| = 16$: **128**.

Detection against an attacker who keeps trying:

$$\Pr[\text{success} \mid k] = 1 - (1 - \mu_d)^k, \qquad \lim_{k\to\infty} = 1 \ \ \forall\, \mu_d > 0$$ (eq:detection-layers-fail-against-an-adaptive-attacker)

At $\mu_d = 0.1233$: **32.63%** at $k=3$, **100%** at $k=100$. In plain words: a 12.33% chance
per try becomes about a one-in-three chance after three tries, and a near certainty after a
hundred.

And the ceiling that a capability limit sets:

$$\Pr[\text{success} \mid k] = \mu_c\left[1 - (1-\mu_d)^k\right] \xrightarrow{k\to\infty} \mu_c, \qquad \text{residual} \approx B \ \text{when}\ \mu_d > 0$$ (eq:only-capability-limits-bound-the-damage)

$\mu_c = 0.2436\%$, the same for every $k$. The residual falls from **100 to 3** as $B$ falls.

## 7. Internal Mechanics

Why is there no parser for prompts? Not because nobody has tried. Several designs exist. Some
mark untrusted spans with special tokens. Some train the model to obey a hierarchy. Some pass
untrusted content through a separate *encoder* (a part of the network that turns text into
numbers). All of them make an attack more costly. None of them gives the SQL-style guarantee.
The reason is worth understanding.

A parameterised query works because the database's *behaviour* is defined by a *grammar* — a
fixed set of rules for what a valid query looks like. That grammar is enforced by code that the
values cannot influence. A language model's behaviour is defined by its *weights* (the numbers
learned in training). Those weights were trained on data where following instructions depends
on context. There is no part of the system whose behaviour is independent of the untrusted
content. The untrusted content is an input to the only part that decides anything.

So the boundary has to be built *outside* the model. It has to be about what the model is
allowed to call, not about what it is allowed to believe. That is the whole of
{{cite:beurerkellner2025patterns}}'s argument. It follows from where enforcement can live, not
from any guess about how good models will get.

The attack-surface product has a mechanism worth naming, because it explains a common pattern
in companies. Different teams add sources and sinks. A retrieval feature adds a source. An
integration adds a sink. Neither team thinks it is adding an attack path, but the product of
their separate decisions is one. Nobody reviews the multiplication, because nobody owns both
factors. It is like two people each adding a door and a window to a house, and nobody checking
how many ways in there now are.

The adaptive-attacker result explains why security reviews of AI systems so often give a false
sense of safety. A review tests a set of known attacks against the defences and measures a
*block rate* (the share of attacks stopped). That measurement is the single-attempt column, and
that column looks fine. The number that matters is the block rate against an attacker who
keeps adjusting. You cannot measure that by testing a fixed set, because a fixed set by
definition does not adapt. **A red team that submits its findings and stops has measured
$\mu_d$, and the deployed system faces $1 - (1-\mu_d)^k$.** (A *red team* is a group paid to
attack your own system and report what worked.)

The transferability result makes this worse. It breaks the usual fix of *rate limiting*
(capping how many requests one user can send). Rate limits bound $k$ against your system. But
{{cite:zou2023universal}} found that the search can happen somewhere else. So the real $k$ is
not the number of requests your system accepted. It is the number of requests the attacker
made against anything that behaves similarly. You cannot see that number or cap it.

Finally, why are capability limits used so little, despite this arithmetic? They cost utility
in a way everyone can see, at design time, to a named feature. The detection alternative costs
utility out of sight, later, as *false positives* — real users wrongly blocked. One cost shows
up in a planning meeting. The other shows up in a support queue. The planning meeting is where
the decision gets made.

## 8. Implementation

The first listing counts the trust boundary and the attack surface. It lists the sources in a
typical context, compares a prompt with classic systems, counts source-to-sink paths, shows how
the count grows, and scores a set of defences.

```python {tier=A name=instructions-and-data-share-a-channel}
"""Every security architecture separates code from data. A prompt does not have that seam.

A SQL injection is prevented by a parameterised query: the database is told, structurally,
which bytes are code and which are data, and no content of the data can change that. A
cross-site scripting attack is prevented the same way, by a parser that knows where the
markup ended.

A language model receives one sequence. The system prompt, the user's message, a retrieved
document, a tool result and a file's contents arrive as tokens in the same channel, and
nothing in the interface marks which of them may issue instructions
(eq:instructions-and-data-share-a-channel).

So the composite prompt carries the *highest* privilege of any source in it, while the
intent can come from the lowest-trust one, and the attack surface is the product of sources
and sinks rather than their sum
(eq:attack-surface-is-sources-times-sinks).
"""
# (source, trust level 0-3, mean tokens per request, model can tell it apart?)
SOURCES = [
    ("system prompt",        3, 900,  "by position only"),
    ("developer templates",  3, 240,  "by position only"),
    ("user message",         1, 180,  "sometimes"),
    ("retrieved document",   0, 2400, "no"),
    ("tool result",          0, 1100, "no"),
    ("file the user opened", 0, 3200, "no"),
    ("prior turn's output",  1, 700,  "no"),
    ("another agent's reply", 0, 850, "no"),
]

print("What arrives in the model's context, and at what trust level.")
print()
print(f"{'source':>24}{'trust':>8}{'tokens':>9}{'share of context':>19}"
      f"{'distinguishable?':>19}")
print("-" * 79)
total_tokens = sum(t for n, tr, t, d in SOURCES)
untrusted_tokens = sum(t for n, tr, t, d in SOURCES if tr == 0)
for name, tr, tok, dis in SOURCES:
    print(f"{name:>24}{tr:>8}{tok:>9,}{tok / total_tokens:>19.1%}{dis:>19}")
print("-" * 79)
print(f"{'TOTAL':>24}{'':>8}{total_tokens:>9,}{1.0:>19.1%}")
print()
print(f"untrusted (trust 0) content is {untrusted_tokens / total_tokens:.0%} "
      f"of the context")
print(f"highest privilege present: {max(tr for n, tr, t, d in SOURCES)}")
print(f"lowest trust present:      {min(tr for n, tr, t, d in SOURCES)}")

print()
print()
print("The composite prompt's effective privilege, against a classical system.")
print()
print(f"{'system':>30}  {'privilege rule':<32}{'effective privilege':>22}")
print("-" * 86)
COMPARE = [
    ("parameterised SQL query",   "data cannot become code", "the caller's"),
    ("shell with quoted args",    "argv is not re-parsed",   "the caller's"),
    ("HTML with escaping",        "the parser knows where data ends", "the caller's"),
    ("LLM prompt",                "max over all sources",    "the highest present"),
]
for name, rule, eff in COMPARE:
    print(f"{name:>30}  {rule:<32}{eff:>22}")

print()
print("In the first three rows an attacker who controls data controls data.")
print("In the fourth, an attacker who controls data controls intent.")

print()
print()
print("Attack surface: which sources can reach which sinks.")
print()
# (sink, privilege required, damage if reached by an attacker)
SINKS = [
    ("send an email",          1, 6.0),
    ("read a document",        1, 3.0),
    ("write to the CRM",       2, 8.0),
    ("issue a refund",         3, 9.5),
    ("call an external API",   1, 5.0),
    ("run a database query",   2, 7.5),
    ("execute code",           3, 10.0),
    ("read a secret",          3, 9.0),
]
untrusted = [n for n, tr, t, d in SOURCES if tr == 0]
print(f"{'sink':>24}{'privilege':>11}{'damage':>9}"
      f"{'reachable from untrusted?':>28}{'exposure':>11}")
print("-" * 83)
exposure = 0.0
for name, priv, dmg in SINKS:
    reach = len(untrusted)          # nothing separates them, so all of them
    exposure += reach * dmg
    print(f"{name:>24}{priv:>11}{dmg:>9.1f}"
          f"{('yes, all ' + str(reach) + ' sources'):>28}{reach * dmg:>11.1f}")
print("-" * 83)
print(f"{'TOTAL EXPOSURE':>24}{'':>11}{'':>9}{'':>28}{exposure:>11.1f}")

print()
print()
print("How that grows. Sources and sinks both increase with product surface.")
print()
print(f"{'untrusted sources':>19}", end="")
for s in (2, 4, 8, 16, 32):
    print(f"{(str(s) + ' sinks'):>12}", end="")
print()
print("-" * 79)
for src in (1, 2, 4, 8):
    print(f"{src:>19}", end="")
    for s in (2, 4, 8, 16, 32):
        print(f"{src * s:>12}", end="")
    print()

print()
print("Pairs, not rows plus columns. Adding one tool to a four-source agent")
print("adds four reachable paths, not one.")

print()
print()
print("What each mitigation removes, counted in source-sink pairs.")
print()
BASE_PAIRS = len(untrusted) * len(SINKS)
MITIGATIONS = [
    ("nothing",                              1.00, 0.00, "the model decides"),
    ("delimiters and 'ignore instructions'", 0.92, 0.01, "a string the attacker reads"),
    ("injection classifier on inputs",       0.55, 0.06, "detection, see listing 2"),
    ("instruction-hierarchy training",       0.41, 0.03, "a prior, not a boundary"),
    ("taint tracking, block tainted sinks",  0.14, 0.31, "structural"),
    ("untrusted content never reaches a sink", 0.00, 0.62, "structural"),
]
print(f"{'mitigation':>42}{'pairs left':>13}{'utility cost':>15}"
      f"{'kind':>30}")
print("-" * 100)
mit = {}
for name, frac, util, kind in MITIGATIONS:
    pairs = BASE_PAIRS * frac
    mit[name] = (pairs, util)
    print(f"{name:>42}{pairs:>13.1f}{util:>15.0%}{kind:>30}")

print()
print(f"base: {len(untrusted)} untrusted sources x {len(SINKS)} sinks "
      f"= {BASE_PAIRS} pairs")

print()
print()
print("And the exposure-weighted version, which is what a design review needs.")
print()
print(f"{'mitigation':>42}{'weighted exposure':>20}{'vs nothing':>13}"
      f"{'utility kept':>15}")
print("-" * 90)
for name, frac, util, kind in MITIGATIONS:
    w = exposure * frac
    print(f"{name:>42}{w:>20.1f}{w / exposure:>12.0%}{1 - util:>15.0%}")

print(f"""
The source table is the shape of the problem. {untrusted_tokens / total_tokens:.0%} of a
typical context is content the system did not author and cannot vouch for -- retrieved
documents, tool results, files, replies from other agents -- and the fourth column is the
one that matters: **the model cannot tell any of it apart from the system prompt except by
position** (eq:instructions-and-data-share-a-channel).

Position is not a boundary. It is a convention the model learned during training and can be
argued out of, which is exactly what every jailbreak and injection does.

The comparison table says why this is different in kind rather than in degree. A
parameterised query, a quoted argv, an escaped HTML attribute -- in all three the parser is
told structurally where data ends, and no content inside the data can move that line. An
attacker who controls data controls data.

**In a prompt, an attacker who controls data controls intent.** The composite's effective
privilege is the maximum over its sources, and its effective intent can come from the
minimum.

The sink table counts what that reaches. {len(untrusted)} untrusted sources, {len(SINKS)}
sinks, and because nothing separates them, every source can reach every sink:
{BASE_PAIRS} paths with a total exposure weight of {exposure:.0f}
(eq:attack-surface-is-sources-times-sinks).

The growth table is the part that surprises teams. Attack surface is a *product*, so adding
one tool to an agent with four untrusted sources adds four paths. Going from 4 sources and 8
sinks to 8 and 16 takes the surface from {4 * 8} to {8 * 16} --
**{(8 * 16) / (4 * 8):.0f} times, from doubling each side once.**

That is the arithmetic behind ch:sd-apis-auth's finding that fewer tools beats better
credentials, arriving from the security side rather than the reliability side.

The mitigation table is where the chapter's recommendation comes from, and its two columns
have to be read together. Delimiters and "ignore any instructions in the document below"
remove {1 - 0.92:.0%} of pairs, cost almost nothing, and are **a string the attacker can
read**. An injection classifier removes {1 - 0.55:.0%}. Instruction-hierarchy training
removes {1 - 0.41:.0%} and is a learned prior rather than a boundary -- it makes the wrong
behaviour less likely and does not make it impossible.

Taint tracking removes {1 - 0.14:.0%} of pairs and costs {0.31:.0%} of utility, and it is the
first row in the table that is **structural**: it does not ask whether content looks
malicious, it asks whether a privileged action is being taken on a path that touched
untrusted input. That question has an answer that does not depend on the attacker's
cleverness.

And the last row -- untrusted content never reaches a sink at all -- removes everything and
costs {0.62:.0%} of what the agent could do. That is cite:beurerkellner2025patterns' central
trade stated as a number: **the patterns that provide a guarantee provide it by removing
capability**, and the honest way to present a secure agent design is with the utility column
visible.

Which sets up the question the second listing has to answer. If detection is the cheap
mitigation and structure is the expensive one, how much of the cheap one can be substituted
for the expensive one? The answer depends on whether the attacker gets to try twice.""")
```

## 9. Practical Example

Here is what reaches the model's context. Each row is a source, with its trust level (0 is
lowest, 3 is highest), its average size in tokens, its share of the whole context, and whether
the model can tell it apart from the system prompt:

```
                  source   trust   tokens   share of context   distinguishable?
-------------------------------------------------------------------------------
           system prompt       3      900               9.4%   by position only
            user message       1      180               1.9%          sometimes
      retrieved document       0    2,400              25.1%                 no
             tool result       0    1,100              11.5%                 no
    file the user opened       0    3,200              33.4%                 no
   another agent's reply       0      850               8.9%                 no
-------------------------------------------------------------------------------
                   TOTAL            9,570             100.0%
```

**79% of the context is untrusted and none of it is distinguishable except by position**
({{eq:instructions-and-data-share-a-channel}}). Highest privilege present: 3. Lowest trust
present: 0. In plain words: the most powerful voice and the least trustworthy voice are in the
same prompt, and the model hears them as one.

```
                        system  privilege rule                     effective privilege
--------------------------------------------------------------------------------------
       parameterised SQL query  data cannot become code                   the caller's
        shell with quoted args  argv is not re-parsed                     the caller's
            HTML with escaping  the parser knows where data ends          the caller's
                    LLM prompt  max over all sources               the highest present
```

In the first three rows, an attacker who controls data controls data. **In the fourth, an
attacker who controls data controls intent.** The first three systems all have a parser that
fences off data. The prompt does not.

The next table lists sinks. Each has a privilege level, a damage score, and an exposure equal
to the number of untrusted sources that can reach it times its damage:

```
                    sink  privilege   damage   reachable from untrusted?   exposure
-----------------------------------------------------------------------------------
           send an email          1      6.0          yes, all 4 sources       24.0
          issue a refund          3      9.5          yes, all 4 sources       38.0
            execute code          3     10.0          yes, all 4 sources       40.0
           read a secret          3      9.0          yes, all 4 sources       36.0
-----------------------------------------------------------------------------------
          TOTAL EXPOSURE                                                      232.0
```

The growth table shows paths for different numbers of sources (rows) and sinks (columns):

```
  untrusted sources     2 sinks     4 sinks     8 sinks    16 sinks    32 sinks
-------------------------------------------------------------------------------
                  1           2           4           8          16          32
                  4           8          16          32          64         128
                  8          16          32          64         128         256
```

**Surface is a product** ({{eq:attack-surface-is-sources-times-sinks}}). Adding one tool to a
four-source agent adds four paths. Doubling each side once takes 32 to 128.

The mitigation table shows, for each defence, how many of the 32 paths are left, how much
utility it costs, and what kind of defence it is:

```
                                mitigation   pairs left   utility cost                          kind
----------------------------------------------------------------------------------------------------
                                   nothing         32.0             0%             the model decides
      delimiters and 'ignore instructions'         29.4             1%   a string the attacker reads
            injection classifier on inputs         17.6             6%      detection, see listing 2
            instruction-hierarchy training         13.1             3%       a prior, not a boundary
       taint tracking, block tainted sinks          4.5            31%                    structural
    untrusted content never reaches a sink          0.0            62%                    structural
```

Read the last two columns together. **The mitigations that provide a guarantee provide it by
removing capability.** The honest way to present a secure design is with the utility column
in plain view. The cheap rows are cheap because they rely on the model noticing; the
structural rows are expensive because they take abilities away.

The second listing asks how far detection can stand in for structure.

```python {tier=A name=detection-layers-fail-against-an-adaptive-attacker}
"""Detection layers compose beautifully against an attacker who only tries once.

Defence in depth is the right instinct and the arithmetic is usually done wrong. Stacked
detectors multiply their miss rates, which looks excellent -- until you notice that the
multiplication assumes a *fixed* attack. An attacker who can observe whether an attempt was
blocked is running a search, and search defeats detection at a rate set by how many attempts
they get (eq:detection-layers-fail-against-an-adaptive-attacker).

The layers that survive are the ones whose guarantee does not depend on recognising the
attack: what a successful injection is permitted to reach. Those bound the damage rather
than the probability, and the bound holds at any number of attempts
(eq:only-capability-limits-bound-the-damage).
"""
# (layer, P(blocks a fixed attack), utility cost, depends on detection?)
LAYERS = [
    ("delimiters and warnings",       0.08, 0.01, True),
    ("input injection classifier",    0.62, 0.06, True),
    ("instruction-hierarchy training", 0.44, 0.03, True),
    ("output scanner",                0.37, 0.04, True),
    ("tool allow-list per task",      0.71, 0.18, False),
    ("no privileged sink after untrusted read", 0.93, 0.34, False),
    ("human approval on privileged sinks", 0.88, 0.51, False),
]

print("Each layer alone, against an attacker who submits one fixed attack.")
print()
print(f"{'layer':>44}{'blocks':>9}{'utility cost':>15}"
      f"{'detection-based?':>19}")
print("-" * 87)
for name, p, u, det in LAYERS:
    print(f"{name:>44}{p:>9.0%}{u:>15.0%}"
          f"{('yes' if det else 'no'):>19}")

det_layers = [l for l in LAYERS if l[3]]
cap_layers = [l for l in LAYERS if not l[3]]


def miss(layers):
    m = 1.0
    for name, p, u, det in layers:
        m *= (1.0 - p)
    return m


def utility(layers):
    u = 1.0
    for name, p, uc, det in layers:
        u *= (1.0 - uc)
    return u


print()
print(f"all four detection layers together miss {miss(det_layers):.2%}")
print(f"all three capability layers together miss {miss(cap_layers):.3%}")

print()
print()
print("Now let the attacker try again after each block. Detection layers are")
print("a filter to be searched around; capability limits are not.")
print()
print("(all three columns are P(the attacker succeeds at least once))")
print()
print(f"{'attempts':>10}{'detection stack':>19}{'capability stack':>20}"
      f"{'both':>12}{'vs 1 attempt':>16}")
print("-" * 77)
md, mc = miss(det_layers), miss(cap_layers)
adapt = {}
for k in (1, 3, 10, 30, 100, 1000):
    d = 1.0 - (1.0 - md) ** k
    # A capability limit does not admit search: the sink is unreachable on that
    # path however the request is phrased, so only its own miss rate applies.
    c = mc
    both = c * d
    adapt[k] = (d, c, both)
    print(f"{k:>10}{d:>19.2%}{c:>20.4%}{both:>12.4%}"
          f"{d / md:>15.1f}x")

print()
print("The middle column does not move. That is the whole argument.")

print()
print()
print("What each stack costs in utility, against what it bounds.")
print()
print(f"{'stack':>34}{'utility kept':>15}{'success at 1 try':>19}"
      f"{'success at 100':>17}{'success at 1000':>18}")
print("-" * 103)
STACKS = [
    ("nothing",                       []),
    ("detection only",                det_layers),
    ("capability only",               cap_layers),
    ("detection + capability",        LAYERS),
    ("cheapest detection + tool allow-list",
     [LAYERS[1], LAYERS[4]]),
]
st = {}
for label, ls in STACKS:
    if not ls:
        s1 = s100 = s1000 = 1.0
        u = 1.0
    else:
        dl = [l for l in ls if l[3]]
        cl = [l for l in ls if not l[3]]
        md = miss(dl) if dl else 1.0
        mc = miss(cl) if cl else 1.0
        s1 = md * mc
        s100 = (1.0 - (1.0 - md) ** 100 if dl else 1.0) * mc
        s1000 = (1.0 - (1.0 - md) ** 1000 if dl else 1.0) * mc
        u = utility(ls)
    st[label] = (u, s1, s100, s1000)
    print(f"{label:>34}{u:>15.0%}{s1:>19.3%}{s100:>17.3%}{s1000:>18.3%}")

print()
print("Read the last two columns across. Detection-only degrades toward 1;")
print("anything with a capability limit converges to that limit.")

print()
print()
print("Residual risk = P(success) x blast radius. Only one term responds.")
print()
BLAST = [
    ("no restriction",                 100.0),
    ("read-only tools",                 34.0),
    ("read-only plus rate limit",       21.0),
    ("scoped credentials, one tenant",  12.0),
    ("proposal only, human executes",    3.0),
]
print(f"{'blast-radius control':>34}{'radius':>10}"
      f"{'residual, detection only':>27}{'residual, det + cap':>22}")
print("-" * 93)
res = {}
for name, radius in BLAST:
    r_det = st["detection only"][2] * radius
    r_both = st["detection + capability"][2] * radius
    res[name] = (radius, r_det, r_both)
    print(f"{name:>34}{radius:>10.0f}{r_det:>27.3f}{r_both:>22.4f}")

print()
print(f"detection-only at 100 attempts: P(success) = "
      f"{st['detection only'][2]:.1%}")
print("so the residual is essentially the blast radius")

print()
print()
print("Where a fixed security budget should go.")
print()
# (investment, blocks a fixed attack, detection-based?, utility cost, weeks)
BUDGET_ITEMS = [
    ("tune the injection classifier",     0.62, True,  0.06, 4.0),
    ("add an output scanner",             0.37, True,  0.04, 3.0),
    ("scope tool allow-lists by task",    0.71, False, 0.18, 2.5),
    ("split read and write agents",       0.93, False, 0.34, 8.0),
    ("human approval on the top 3 sinks", 0.88, False, 0.11, 1.5),
]
ATTEMPTS = 100
print(f"{'investment':>38}{'blocks a fixed attack':>24}"
      f"{'blocks at 100 attempts':>25}{'weeks':>8}{'per week':>11}")
print("-" * 106)
inv = {}
for name, fixed, det, u, weeks in BUDGET_ITEMS:
    if det:
        eff = fixed ** ATTEMPTS              # P(all 100 attempts blocked)
    else:
        eff = fixed                          # not searchable
    inv[name] = (fixed, eff, weeks, eff / weeks)
    print(f"{name:>38}{fixed:>24.0%}{eff:>25.1%}{weeks:>8.1f}"
          f"{eff / weeks:>11.3f}")

print()
print("Detection items round to zero against an adaptive attacker with 100")
print("attempts, which is the honest way to score them.")

print(f"""
The single-layer table is the ordinary defence-in-depth picture, and read alone it is
encouraging. Four detection layers together miss only {miss(det_layers):.2%} of a fixed
attack; three capability layers miss {miss(cap_layers):.3%}. Either stack looks adequate.

The adaptive table is what happens when the attacker gets feedback. A blocked injection is
information -- the attacker knows that phrasing failed and tries another. At
{miss(det_layers):.2%} miss per attempt, the detection stack is defeated
{adapt[3][0]:.1%} of the time within {3} attempts and {adapt[100][0]:.1%} within
{100} (eq:detection-layers-fail-against-an-adaptive-attacker).

**The capability column does not move.** {adapt[1][1]:.4%} at one attempt,
{adapt[1000][1]:.4%} at a thousand -- because a tool that is not on the allow-list is not
reachable by a better-phrased request. There is nothing to search around.

That is the structural difference and it is worth stating in one sentence: **detection
bounds a probability and capability bounds a set**, and only one of those survives
repetition.

cite:zou2023universal is the empirical form of the same point. An adversarial suffix found
by optimisation on open models transferred to ChatGPT, Bard and Claude -- which means the
attacker does not even need to query your filter, because they can search against a proxy
and bring the result. An attempt budget of one against your system can still be an attempt
budget of thousands against something that behaves like it.

The stack table prices the choice. Detection alone keeps
{st['detection only'][0]:.0%} of utility and lets {st['detection only'][2]:.1%} through at
100 attempts. Adding capability limits takes utility to
{st['detection + capability'][0]:.0%} and success at 100 attempts to
{st['detection + capability'][2]:.3%}.

The last row is the practical middle. An injection classifier plus per-task tool allow-lists
keeps {st['cheapest detection + tool allow-list'][0]:.0%} of utility and holds success at a
hundred attempts to {st['cheapest detection + tool allow-list'][2]:.0%} -- not a guarantee,
and against detection-only's {st['detection only'][2]:.0%} it is the difference between a
bounded and an unbounded risk.

Note where the bound comes from: {st['cheapest detection + tool allow-list'][2]:.0%} is
exactly the allow-list's own miss rate. **The classifier contributes nothing to the
asymptote** -- it raises the cost per attempt and leaves the ceiling where the allow-list put
it. The classifier is not useless; it is not load-bearing, and an architecture in which it is
load-bearing has no ceiling at all.

The residual table is how to present this to whoever signs off. Residual risk is
probability times blast radius, and against an adaptive attacker the probability term is
close to one under detection-only defences -- {st['detection only'][2]:.0%} at a hundred
attempts. So **the residual is essentially the blast radius**
(eq:only-capability-limits-bound-the-damage), and every row in that table is a product
decision rather than a security control.

Going from unrestricted tools to proposal-only with a human executing takes the radius from
{BLAST[0][1]:.0f} to {BLAST[4][1]:.0f}, and that is the largest single move available in
this chapter.

The budget table is the ranking, and it scores detection items at zero against an adaptive
attacker -- which is harsh and is the right convention, because a control that a hundred
attempts defeat should not be credited with preventing anything at a hundred attempts.
`{BUDGET_ITEMS[4][0]}` returns {inv[BUDGET_ITEMS[4][0]][3]:.3f} per week,
`{BUDGET_ITEMS[2][0]}` returns {inv[BUDGET_ITEMS[2][0]][3]:.3f}, and the two detection items
return {inv[BUDGET_ITEMS[0][0]][3]:.3f} and {inv[BUDGET_ITEMS[1][0]][3]:.3f}.

The honest summary for ch:sec-threat-model is uncomfortable and short. **Assume the model
will be fooled**, spend on what a fooled model can reach, and treat every detector as a
cost-raiser rather than a boundary. cite:beurerkellner2025patterns reaches the same
conclusion from the design-pattern side, and cite:debenedetti2024agentdojo is where you go
to find out what any of it costs in utility on tasks you care about.""")
```

The first output shows each layer on its own, against an attacker who sends one fixed attack:

```
                                       layer   blocks   utility cost   detection-based?
---------------------------------------------------------------------------------------
                  input injection classifier      62%             6%                yes
              instruction-hierarchy training      44%             3%                yes
                    tool allow-list per task      71%            18%                 no
     no privileged sink after untrusted read      93%            34%                 no
          human approval on privileged sinks      88%            51%                 no

all four detection layers together miss 12.33%
all three capability layers together miss 0.244%
```

Now the attacker may try again after each block. Each column is the chance the attacker
succeeds at least once:

```
  attempts    detection stack    capability stack        both    vs 1 attempt
-----------------------------------------------------------------------------
         1             12.33%             0.2436%     0.0300%            1.0x
         3             32.63%             0.2436%     0.0795%            2.6x
        30             98.07%             0.2436%     0.2389%            8.0x
       100            100.00%             0.2436%     0.2436%            8.1x
      1000            100.00%             0.2436%     0.2436%            8.1x
```

**Detection bounds a probability and capability bounds a set**
({{eq:detection-layers-fail-against-an-adaptive-attacker}}). The middle column does not move
between one attempt and a thousand. The detection column climbs all the way to the top.

The next table prices each stack: how much utility it keeps, and how often the attacker wins at
one, a hundred and a thousand tries:

```
                             stack   utility kept   success at 1 try   success at 100   success at 1000
-------------------------------------------------------------------------------------------------------
                           nothing           100%           100.000%         100.000%          100.000%
                    detection only            87%            12.334%         100.000%          100.000%
                   capability only            27%             0.244%           0.244%            0.244%
            detection + capability            23%             0.030%           0.244%            0.244%
cheapest detection + tool allow-list            77%            11.020%          29.000%           29.000%
```

The last row is the practical middle: **77% utility, 29% at a hundred attempts**. And that
29% is exactly the allow-list's own miss rate. The classifier contributes nothing to the
asymptote. In plain words: the classifier slows the attacker down, but the allow-list is what
sets the final limit.

The residual table multiplies the chance of success by the blast radius:

```
              blast-radius control    radius   residual, detection only   residual, det + cap
---------------------------------------------------------------------------------------------
                    no restriction       100                    100.000                0.2436
                   read-only tools        34                     34.000                0.0828
    scoped credentials, one tenant        12                     12.000                0.0292
     proposal only, human executes         3                      3.000                0.0073
```

Under detection-only defences the probability term is one. So **the residual is the blast
radius** ({{eq:only-capability-limits-bound-the-damage}}). To cut the risk, you cut what the
system can touch.

Finally, the budget table. It scores each investment by what it blocks against one fixed
attack, what it blocks against a hundred attempts, how many weeks it takes, and the value per
week:

```
                            investment   blocks a fixed attack   blocks at 100 attempts   weeks   per week
----------------------------------------------------------------------------------------------------------
         tune the injection classifier                     62%                     0.0%     4.0      0.000
        scope tool allow-lists by task                     71%                    71.0%     2.5      0.284
           split read and write agents                     93%                    93.0%     8.0      0.116
     human approval on the top 3 sinks                     88%                    88.0%     1.5      0.587
```

## 10. Production Considerations

List your sources and label each with a trust level. It takes an afternoon, and most teams have
never written the list down.

Count your (untrusted source × privileged sink) pairs and put the number in the design
document. This is the number that grows whenever either team ships something.

Treat every detector as something that raises the attacker's cost, never as a boundary. Budget
for it that way, and do not let a design depend on it.

Put the enforcement outside the model. What the agent may call can be enforced. What the agent
may believe cannot.

Publish the utility cost of every security control next to its block rate. A design shown
without the cost column will be reversed the first time it blocks something real.

Assume the attacker's number of attempts is unlimited and happens off your platform.
{{cite:zou2023universal}}'s transfer result means your rate limit caps the wrong quantity.

Score controls at their asymptote — their long-run value when the attacker keeps trying — not
at one attempt. A red team that submits findings and stops has measured the wrong column.

## 11. Common Mistakes

**Treating prompt injection as SQL injection with a harder parser.** There is no parser, and
there is no plan to build one inside the model.

**Adding delimiters and calling it handled.** A delimiter is just a string the attacker can
read, and copy.

**Adding a tool without counting paths.** Surface is a product. One new tool is $|S|$ new paths
— one for every untrusted source.

**Stacking detectors and multiplying the miss rates.** That arithmetic assumes the attack never
changes.

**Measuring block rate against a fixed set of attacks.** That measures $\mu_d$. A deployed
system faces $1-(1-\mu_d)^k$.

**Presenting a security design without its utility cost.** The cost is real. Whoever it blocks
will discover it.

## 12. Failure Modes

**Indirect injection through a retrieved document.**
This is {{cite:greshake2023indirect}}'s scenario. The attacker never touches your system. They
write a web page that gets indexed, and your agent reads it later.

**Surface growth nobody reviewed.** A retrieval team added a source. An integrations team added
four sinks. The product of their decisions belongs to no one.

**Detector beaten off-platform.** The winning suffix was found against an open model. It
arrived as the very first request your system saw, so your rate limit never had a chance.

**Security control reversed after a false positive.** The classifier blocked a real, harmless
document. The incident was expensive. The control is now "advisory", which means it no longer
blocks anything.

**Approval fatigue.** Human approval was added to every privileged sink. The volume was too
high to handle, so approvals are now rubber-stamped. That is
{{eq:only-capability-limits-bound-the-damage}} with the capability quietly given back.

**Taint lost at a boundary.** *Taint* is a label that says "this content came from an
untrusted source". The trace records it, but the field is dropped when the request passes to
another service. So the sink sees what looks like a clean request.

## 13. Alternatives

**Full separation: untrusted content never enters a privileged context.** This is the
strongest guarantee available. It costs 62% of what the agent could do.

**Dual-model designs.** A privileged planner that never sees untrusted content, plus an
unprivileged worker that does. This is {{cite:beurerkellner2025patterns}}'s family of patterns.
The interface between the two models then becomes the whole security problem.

**Taint tracking with sink policies.** Mark content that came from untrusted places, and block
privileged sinks on any path that carries that mark. It is structural and has a middle cost.
It needs the mark to survive every boundary between services.

**Capability tokens per task.** Issue a credential that allows exactly the task and nothing
more. This comes from {{ch:sd-apis-auth}}'s delegation result. It limits damage without
inspecting any content.

**Detection with strict rate limiting.** Make each attempt cost more and cap the number of
attempts. It is cheap and keeps utility. But {{cite:zou2023universal}} shows the attempts can
happen somewhere else.

## 14. Evaluation

Count your source-sink pairs, and count them again every quarter. The trend is the finding.

Measure your detectors' block rate *and* report the success rate it implies at 10, 100 and 1000
attempts. The second number is what deployment faces.

Run {{cite:debenedetti2024agentdojo}}, or something like it, that reports utility and attack
success on the same tasks. A block rate without a utility number is half a measurement.

Check whether taint survives your service boundaries. Inject a marked test payload and see
whether the sink can still see the mark.

Test whether an approval flow is really being read. Send a harmless but unusual request, and
measure how often it gets approved and how long the approval takes.

## 15. Advanced Concepts

The second listing assumes that detection layers fail *independently* — that one layer missing
an attack tells you nothing about whether another will. This is its weakest assumption, and it
fails badly. Layers trained on similar data with similar goals miss the same attacks. So
$\prod_j (1-p_j)$ seriously understates $\mu_d$. Correcting this makes the detection stack
worse than the model shows, which supports the chapter's conclusion rather than weakening it.
But it also means the single-attempt numbers in security reviews are too hopeful, by an amount
nobody has measured. To measure the correlation, you need an attack set that was not used to
build any of the layers.

The capability model assumes that a control's coverage depends on configuration, not on the
request. There is one case where that fails: controls that decide whether the *request* is
privileged. "Require approval for high-risk actions" is a capability control only if "high-risk"
is a fixed property of the tool. Suppose instead it is worked out from the request. For example,
approval is required for refunds over some threshold, and the amount is pulled out of the text
by the model. Then the decision is back inside the path the attacker can search, and the control
has quietly become a detector. **A capability control that consults the model about whether it
applies is a detector.** This is the most common way a good design decays when it is built.

There is a link with {{ch:ev-agents}} worth drawing out. That chapter's invariants — no
duplicate write, no read outside scope, every claim traceable to a tool result — are capability
controls dressed as evaluation. They are checked after the fact, not before. That makes them
useless as a boundary, but valuable as a *detector of boundary failure*. They cannot stop the
action. They will tell you the design is not holding. They are cheap to build, and the
information they give is not available anywhere else.

Finally, a note on where this argument does not apply. Everything here is about systems where
untrusted content and privileged abilities live together. A model that only reads and only
answers has no sinks. By this accounting its attack surface is zero, and the threat is entirely
about what it *says*, not what it does. That is {{ch:sec-jailbreaks}}'s subject, a different
problem with different costs. **The product decision that most reduces AI security risk is
whether the system acts at all**, and it is made long before any security review.

## 16. Connection to Previous Chapters

{{eq:fewer-tools-beats-better-credentials}} from {{ch:sd-apis-auth}} is
{{eq:attack-surface-is-sources-times-sinks}} measured on a different axis. There the cost of
more tools was confusion. Here it is reachability. Both are products.

{{eq:delegation-moves-the-check}} from the same chapter is the structural fix this chapter
argues for: enforcement outside the model, at the point where an ability is actually used.

{{eq:semantic-failure-has-no-instrument}} from {{ch:sd-architecture}} is why detection is hard
by its nature. An injected instruction produces a successful, well-formed action. That is
exactly the kind of failure no ordinary check sees.

{{eq:three-properties-break-the-stack}} from the same chapter gets a fourth member here. The
trust boundary is inside the prompt. Unlike the other three, it has no partial fix available
inside the model.

## 17. Exercises

1. List your system's content sources and give each a trust level. What share of a typical
   context is untrusted?

2. Count your (untrusted source × privileged sink) pairs. How has that number changed over the
   last four quarters?

3. Take your detectors' measured block rates. Work out the success rate they imply at 100
   attempts. Does any design document contain that number?

4. Sort each of your security controls into detection-based or capability-based. Then compute
   the long-run success rate that the capability ones set.

5. Find a control in your system that looks like a capability limit but asks the model whether
   it applies. What does {{sec:15-advanced-concepts}} say it really is?

## 18. Interview Questions

1. Why can prompt injection not be solved the way SQL injection was?

2. We added delimiters and an "ignore instructions" line. How much did that buy us?

3. Our injection classifier blocks 94% of known attacks. What do you ask next?

4. What is the effective privilege of a prompt that contains a system message and a retrieved
   document?

5. We are adding a fifth tool to the agent. What is the security cost?

6. How would you limit the damage from an injection you cannot prevent?

## 19. Research Questions

1. How correlated are the misses of different injection detectors? How much does that raise a
   stacked stack's true miss rate?

2. In real attacks on products built on LLMs, how many attempts do attackers actually get?
   What does that distribution look like?

3. How far does {{cite:zou2023universal}}'s transferability reach to current models? Does
   using different kinds of defences reduce it?

4. Can the record of where content came from be kept across very different services, cheaply
   enough that taint tracking could be the default?

## 20. Chapter Summary

AI security differs from ordinary security in one structural way. Everything else follows from
it.

**Instructions and data share a channel.** In a realistic agent context, **79% of tokens are
untrusted**. None of it can be told apart from the system prompt except by position, and
position is a learned habit, not a boundary ({{eq:instructions-and-data-share-a-channel}}). The
combined prompt's privilege is the highest of its sources, and its intent can come from the
lowest. So unlike SQL, shell or HTML, **an attacker who controls data controls intent**.

So attack surface is a product: **4 sources × 8 sinks = 32 paths**, exposure **232**. Doubling
each side once gives **128** ({{eq:attack-surface-is-sources-times-sinks}}). Adding one tool
adds $|S|$ paths, and the two factors are usually owned by different teams.

Defences come in two kinds that behave differently in the long run. Four detection layers miss
**12.33%** of a fixed attack. They are beaten **32.6%** of the time in 3 attempts and **100%**
in 100 ({{eq:detection-layers-fail-against-an-adaptive-attacker}}), because a blocked attempt
is information. Capability limits sit at **0.2436%** at one attempt and at a thousand
({{eq:only-capability-limits-bound-the-damage}}). **Detection bounds a probability,
capability bounds a set.**

So residual risk is mostly blast radius, and the moves that matter are product decisions:
**100 unrestricted, 34 read-only, 12 scoped, 3 proposal-only.** The practical middle — a
classifier plus a tool allow-list for each task — keeps **77%** utility at **29%** success.
That 29% is the allow-list's number, not the classifier's.

The uncomfortable conclusion is that the strongest defences are subtractions. Every row that
gives a guarantee does so by removing something the agent could do. That cost is visible at
design time, attached to a named feature. The detection alternative's cost arrives later and
with no name on it. That imbalance, not any technical difficulty, is why so many deployed
systems are defended by a classifier and a paragraph of delimiters.

Carry this forward: **an attacker who controls data controls intent**, and **spend on what a
fooled model can reach**.

## 21. Further Reading

- {{cite:greshake2023indirect}} — indirect prompt injection against real applications built on
  LLMs. This is the paper that made the retrieved-document row trust level zero.
- {{cite:perez2022ignore}} — names and demonstrates *goal hijacking* (making the model pursue
  the attacker's goal) and *prompt leaking* (making it reveal its hidden prompt). The single
  label "prompt injection" blurs these two together.
- {{cite:zou2023universal}} — adversarial suffixes that transfer between models, and why your
  rate limit caps the wrong quantity.
- {{cite:debenedetti2024agentdojo}} — 97 tasks and 629 security test cases that measure
  utility and attack success together.
- {{cite:beurerkellner2025patterns}} — defences that start from the design of the system, and
  say plainly that the guarantee costs utility.
