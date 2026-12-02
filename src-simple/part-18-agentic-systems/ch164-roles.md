---
id: as-roles
number: 164
part: XVIII
tier: full
status: draft
requires: [handoff-is-a-bottleneck, decorrelation-is-the-variable,
           feedback-must-be-external]
provides: [roles-are-prompts, critic-must-beat-more-attempts,
           advise-not-gate-roles, capability-roles-not-label-roles,
           role-budget-cost, checker-critic-crossover]
citations: [cemri2025mast, du2023debate, huang2024selfcorrect,
            shinn2023reflexion, greshake2023indirect, liu2024agentbench]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Say what a *role label* (a job title such as "planner" or "critic" given to an agent) does
  supply, and what it does not.
- Show that adding roles costs budget twice. You will also show that roles buy nothing unless
  the agent holding the role is a genuinely different *system*.
- Pick out the critic as the one role that has a real mechanism behind it. You will price it
  against the other options it competes with.
- Set up a critic to advise rather than to block work, and explain why.
- State the one condition under which splitting work into roles really earns the cost of the
  handoffs between agents.

## 2. Why This Matters

Supervisor, worker, planner, critic. You will meet these four job titles everywhere. Every agent
framework (a software library for building agents) uses them. Yet they almost never come with a
*mechanism* — an explanation of how the title makes the system better. This chapter supplies
the measurement that is missing.

{{sec:9-practical-example}} runs a system of three agents, each with a role, against one single
agent. Both get the same cost. The three-agent system is *worse*: $18.2\%$ success against
$35.1\%$. The section also tests one agent that simply *switches between role prompts* (it plays
planner, then worker, then critic itself). That is also worse, at $22.8\%$. So the loss does not
come from the handoffs alone. In plain words: dressing the work up in roles lost points even when
nothing was passed between agents.

**Roles cost budget twice.** The first cost: planning and criticism use up model calls that could
have been spent on real attempts at the task. The second cost: spreading those roles across
separate agents adds the handoff cost from {{ch:as-multi-agent}}. A *handoff* is the moment one
agent passes work to another, and some information is lost each time. Nothing the role label
supplies makes up for either cost.

There is one exception, and it is the most important result in the chapter. Take the same three
agents, but give them a critic whose errors are *decorrelated* from the worker's. "Decorrelated"
means the critic tends to be wrong on different cases from the worker. That system reaches
$45.5\%$. The gain did not come from the label "critic". It came from a reviewer that fails in
different places. This is the covariance term from {{ch:rsn-self-consistency}}, turning up for
the fourth time in this book. (Covariance measures how much two things go wrong together.)

**A role is a prompt, and a prompt does not decorrelate anything.** Suppose you build a critic as
the same model with different instructions. It shares nearly all the worker's blind spots.
{{sec:9-practical-example}} measures that setup doing worse than having no critic at all.

Even so, the critic is the one role with a genuine mechanism. The second listing prices it
properly. Here is the key point. Without a *selector* — something that decides which attempt is
good — extra attempts buy *nothing*. You just keep the last one. So a critic is not competing
with "more tries". It is competing with other selectors. Seen that way, it does real work: it
lifts success from $54.9\% \to 90.6\%$. That is from about half to about nine in ten.

And you should set it up to **advise rather than gate**. A *gating* critic can block work and
send it back. An *advising* critic can only suggest rework. A gating critic can veto correct work.
An advising one cannot.

## 3. Prerequisites

You need two things from {{ch:as-multi-agent}}: the handoff cost, and its rule of comparing
designs at equal cost. Both apply directly here.

From {{ch:rsn-self-consistency}} you need the correlated-critic result: a critic that makes the
same mistakes as the worker cannot catch them. This chapter applies that result to an
organisational chart (a diagram of who does which job), and the finding is the same.

From {{ch:ag-recovery}} you need the difference between advising and gating. A weak signal wired
to a gate is worse than no signal at all. A critic is exactly that kind of signal.

From {{ch:rsn-test-time-compute}} you need the split between *coverage* and *selection*. Coverage
is the chance that at least one of your attempts is right. Selection is your ability to pick out
the right one. The second listing turns out to be that same split, with the critic sitting in the
selector slot.

## 4. Intuitive Explanation

Start by asking what a role actually is, at the level of the machine.

In a framework, a role is a *system prompt* — the standing instructions given to a model before
the task begins. The "planner" is a copy of the model told to produce a plan. The "critic" is a
copy of the model told to find problems. Underneath, the computation is the same. Same model,
same *weights* (the learned numbers inside the model), same ways of failing.

That matters because of what {{ch:as-single-agent}} showed. A second agent can add one thing:
decorrelation. Nothing else. And a prompt does not decorrelate. The copy told to criticise is
wrong about the same things as the copy told to work. They are the same system, asked different
questions. Think of asking one student to sit an exam and then to mark it. If they misunderstood
a topic, they will misunderstand it again when marking.

So your default expectation should be that roles buy nothing. {{sec:9-practical-example}} finds
something worse: they buy less than nothing, because they cost.

The first cost is budget. You have a fixed number of model calls. Roles spend some of them on
planning and criticism instead of on attempts. Planning and criticism must improve the remaining
attempts by more than the attempts they replaced. If they do not, the trade loses.

The second cost is handoffs. Put the roles in separate agents, and the plan has to cross a
boundary to reach the worker. Then the work has to cross another boundary to reach the critic.
{{ch:as-multi-agent}} measured what each crossing costs.

Now for the exception. There is one, and it matters.

A critic *is* a mechanism, not just a job description. Its purpose is to select: to look at a
result and say whether it is good. And selection is the scarcest ingredient in this book.
{{ch:rsn-test-time-compute}} showed that coverage is worthless without it. {{ch:rsn-supervision}}
was about building a selector. {{ch:rsn-tool-assisted}} was about what happens when you have a
perfect one.

That changes the comparison. A critic is not competing with "spend the budget on more attempts".
Without a selector, more attempts do not help. You have no way to know which attempt to keep. So
you keep the last one, and the extra calls were wasted. It is like taking ten photos with no way
to look at them, then keeping whichever was taken last. A critic is really competing with *other
selectors*: an executable check (code that tests the answer), a verifier model, or a human.

Seen that way, the critic does a lot of work, and the second listing measures it. But two things
about how you set it up matter more than how good it is.

The first is decorrelation, again. A critic that shares the worker's blind spots approves exactly
the errors that matter.

The second is whether it *gates*. A critic that can send work back can also send back *correct*
work. Here the lopsided rule from {{ch:ag-recovery}} applies. A signal that only triggers a
rework has a floor: at worst it does nothing. A signal that can also block has no floor: it can
make things worse without limit. A critic's *false-positive rate* — how often it flags good work
as bad — is the error nobody measures. So advising is the safe setup.

Finally, here is where roles genuinely earn their handoffs. Suppose the agent holding a role has
different *capabilities*. For example, a reader that cannot take actions, or an actor that cannot
read private data. Then it is a different system, not just a different prompt. It decorrelates,
because it sees different things. It also *contains* damage, because the *blast radius* (how much
harm one failure can cause) is split between the two. That is the capability split from
{{ch:ag-security}}, arriving as an organisational chart. It is the strongest case for separate
roles in this book.

## 5. Formal Explanation

Now put this in symbols. Say a role-structured system spends a fraction $\beta$ of its budget $B$
on role work (planning, criticism). It spends the rest, $1 - \beta$, on attempts. It uses $h$
handoffs to spread the roles across agents. Compare it with a single agent that spends all of
$B$ on attempts:

$$S_{\text{roles}} = f\big((1-\beta)B\big) \cdot g(\text{critic}) \cdot (wr)^{h}, \qquad S_{\text{solo}} = f(B)$$ (eq:role-budget-cost)

There are three factors here, and two of them are less than one. Roles win only if
$g(\text{critic})$ is bigger than the losses from the other two factors multiplied together. In
plain words: the critic's gain has to pay back both the budget it ate and the handoffs it caused.
And $g$ is where the decorrelation lives.

Describe the critic with three numbers. Its true-positive rate $\tau$ is how often it catches a
real error. Its false-positive rate $\phi$ is how often it flags good work. And $\rho$ is the
fraction of the worker's blind spots the critic shares:

$$g = 1 + \underbrace{(1-\rho)\,\tau\,\Pr[\text{wrong}]\,\pi_{\text{fix}}}_{\text{catches}} - \underbrace{\phi\,\Pr[\text{right}]\,\pi_{\text{break}}}_{\text{vetoes good work}}$$ (eq:roles-are-prompts)

Look at where $(1-\rho)$ appears. It multiplies the positive term, but not the negative one. That
is the whole imbalance. **A critic's benefit is scaled by its decorrelation and its harm is
not.** So a highly correlated critic adds almost none of the first term, and all of the second.
It still makes all of its false alarms, while catching almost nothing new.

For a critic that is the same model with a different prompt, $\rho \approx 1$. So $g < 1$, and
{{eq:role-budget-cost}} becomes three factors that are all below one, multiplied together. The
result can only be a loss.

Now give the critic its proper comparison. Without a selector, $n$ attempts give you the success
rate $p$ of the *last* attempt. They do not give you the coverage $1 - (1-p)^n$, which is the
chance that at least one attempt succeeded:

$$S_{\text{no selector}} = p \quad\text{(independent of } n\text{)}, \qquad S_{\text{oracle}} = 1 - (1-p)^{n}$$ (eq:critic-must-beat-more-attempts)

The gap between those two numbers is the prize every selector is competing for. A critic captures
part of it. So the question changes. It is no longer "is a critic worth the calls?" It becomes
"which selector turns the most coverage into real success, per call?"

Last comes the gating imbalance, following {{ch:ag-recovery}}. Write $A$ for *advising*: rework
happens only when the critic flags something, and nothing is ever blocked. Write $G$ for *gating*:
a flag sends the work back no matter what:

$$S_A \ge S_{\text{no critic}} \text{ always}, \qquad S_G - S_A = -\phi\,\Pr[\text{right}]\,\pi_{\text{break}}$$ (eq:advise-not-gate-roles)

**Advising has a floor and gating does not.** The gap between them is exactly the false-positive
term. {{sec:9-practical-example}} measures that gap growing from $0.0$ to $3.4$ points as $\phi$
goes from $0\%$ to $40\%$. In plain words: the more often the critic cries wolf, the more a gate
costs you.

And the capability case:

$$\rho_{\text{prompt}} \approx 1, \qquad \rho_{\text{capability}} \ll 1$$ (eq:capability-roles-not-label-roles)

This holds because an agent with different access sees different evidence, so it fails in
different places. That is a *structural* decorrelation — built into what the agent can see —
rather than one you asked for in the instructions. It is the only kind a role can supply.

## 6. Mathematical Foundation

Here are three results you can pull out of the formulas.

**The break-even correlation is computable.** Set the product in {{eq:role-budget-cost}} equal to
one and solve for $\rho$. That gives the correlation below which roles pay off.
{{sec:9-practical-example}} finds it is below $0.6$ for its settings. A same-model critic sits far
above that. **Measure $\rho$ before adopting a critic.** You do this by running both prompts on
the same failing cases and counting how often they agree about which ones are wrong.

**Gating's cost is unbounded in $\phi$ and advising's is zero.** From
{{eq:advise-not-gate-roles}}, $\partial S_G/\partial\phi < 0$ and
$\partial S_A/\partial\phi = 0$. In plain words: as false alarms rise, a gating system gets worse,
while an advising one does not change at all. And $\phi$ does drift. A critic prompt tuned on
one kind of input objects more often on another. So the advising setup is also the one that
fails gently when conditions change.

**The checker/critic crossover is a ceiling effect.** An executable check with coverage $c$ can
never do better than $c$. It only checks what it checks. A critic given repeated attempts has no
such cap. {{sec:9-practical-example}} measures the checker ahead at a budget of two
($77.1\%$ against $54.9\%$). It measures the critic ahead at sixteen ($99.8\%$ against
$96.4\%$). **An imperfect checker is better at small budgets and worse at large ones.** This
flips the usual belief that a real checker always wins.

One warning about this model. It treats planning as pure overhead: budget spent that does not
improve the attempts. But {{ch:ag-planning}} found that planning used as *structure* is really
valuable, through checkpoints. So a planner role that produces *verifiable boundaries* (points
where you can check progress) adds something this listing does not capture. The difference is
the one that chapter drew. A plan used as a prediction is overhead. A plan used as structure is
not.

## 7. Internal Mechanics

### 7.1 Where each role's value actually comes from

```mermaid {#fig:roles caption="The standard four roles, annotated with the mechanism each supplies. Only two of the four supply anything a prompt cannot."}
flowchart LR
    P[planner] -->|structure, if it emits checkpoints| W[worker]
    W -->|the work| C[critic]
    C -->|selection, if decorrelated| O[output]
    S[supervisor] -.->|routing, if capabilities differ| W
```

**Planner**: worth having if it produces checkpoints ({{ch:ag-planning}}). Pure overhead if it
produces predictions.

**Worker**: the only role actually doing the task. It is also the one the other three take budget
from.

**Critic**: worth having in proportion to $(1-\rho)$ ({{eq:roles-are-prompts}}), that is, to how
differently it fails from the worker. Harmful if set up to gate.

**Supervisor**: does routing (deciding which agent gets which job). {{ch:ag-what-is-an-agent}}
priced routing. It is worth having when the routes lead to genuinely different capabilities.
Otherwise it is decoration.

### 7.2 Why a same-model critic shares blind spots

The critic reads the worker's output and judges it. That judgement is a *forward pass* — one run
of the model — over the same weights that produced the output. So it draws on the same learned
associations. Suppose the worker's error came from a systematic misunderstanding. Then the critic
shares the misunderstanding, and reads the wrong output as correct.

This is the result of {{ch:rsn-self-consistency}} and of {{cite:huang2024selfcorrect}}. Putting
the critic in a separate process does not change it. **What changes it is a different model,
different training lineage, or different access to evidence.** ("Training lineage" means the
data and method a model was trained with.) The third option is the cheapest, and the one people
most often overlook.

### 7.3 Making a critic decorrelate

There are three routes. They are listed from weakest effect to strongest.

**Different evidence.** Give the critic something the worker did not have. That could be the test
output, a retrieved document, or a second data source. Its errors now depend on different inputs.

**Different model.** In {{eq:capability-roles-not-label-roles}}, $\rho$ is smallest across model
families (models built by different groups, in different ways). For this reason, a smaller critic
from a different family often beats a same-family critic of any size.

**A real check.** The executable verifier of {{ch:rsn-tool-assisted}} has $\rho = 0$ by
construction on the property it checks. It cannot share the worker's blind spot, because it is
not a model at all. Where one exists, it is the strongest critic you can get.

Notice that "a different prompt" appears nowhere on that list. Yet it is the standard way people
build critics.

### 7.4 Capability roles

The strongest role split in this book is the reader/actor split from {{ch:ag-security}}. One
agent reads untrusted content but cannot act. Another acts but never sees that content.
{{sec:9-practical-example}} shows it doing two jobs at once. It decorrelates, because the two
agents see different evidence. *And* it halves the combined blast radius.

That is the one setup where the handoff cost is clearly paid for. Note that the main reason for
it is security, and performance comes second. A team that adopts it for containment gets the
decorrelation as a free bonus.

### 7.5 What the supervisor is for

In most implementations, nothing you can measure. It routes, which makes it the router from
{{ch:ag-what-is-an-agent}}. That is valuable when there are genuinely different places to send
work. When there are not, it is just an extra model call.

The exception is budget arbitration — deciding how much budget each task gets.
{{ch:ag-termination}} found that pooled budgets beat per-task budgets. (A pooled budget is one
shared pot that any task can draw from.) A supervisor holding the pool is a natural place to
build that. **A supervisor that allocates is doing something; a supervisor that merely delegates
is a handoff.**

### 7.6 Why the role taxonomy persists anyway

If roles buy so little, why does every framework ship them? The answer is that they solve a
different problem from the one this chapter measures.

**They are a decomposition aid for the person writing the system.** "Planner, worker, critic" is
a way of thinking about what a system has to do. Thinking that way produces better prompts than
writing one big, shapeless instruction. That benefit is real. But it arrives at design time, not
at run time. So you get all of it from one agent switching prompts, with no handoffs.

**They are an observability structure.** *Observability* means how easily you can see what a
system did. A trace split up by role is easier to read than one long conversation. And
{{ch:ag-what-is-an-agent}} showed that most of an agent's debugging happens in its trace. You can
also get this benefit without separate agents, just by labelling the parts of the trace.

**And they match how teams divide ownership.** Different people own the planner prompt and the
critic prompt. Separate agents make that boundary enforceable. This is a real organisational
benefit, with a measurable engineering cost. You should recognise it as that trade. Do not
justify it on performance grounds.

So the advice is not to drop the vocabulary. It is to **keep the roles as a design and
observability structure and stop paying handoffs for them**. The exception is when the agent
holding a role has different capabilities. Then the handoff is buying containment, and the
decorrelation comes free.

That difference — roles as a way of thinking versus roles as a *deployment topology* (how agents
are actually laid out when the system runs) — is what the middle two rows in
{{sec:9-practical-example}} separate. It is the practical result of the chapter.

### 7.7 The one number to measure before adopting any role

Everything in this chapter comes down to $\rho$. You can measure it in an afternoon, on data you
already have.

Take a hundred cases your worker got wrong. Run the critic prompt on each, and record whether it
flags them. Take a hundred cases it got right, and do the same. The first set gives you $\tau$.
The second gives you $\phi$. The correlation comes from comparing the critic's flags with a
ranking of the cases by difficulty. A decorrelated critic catches hard cases at roughly the same
rate as easy ones. A correlated one catches almost none of the hard ones.

That last test is the one that tells critics apart, and it is the one nobody runs. A critic can
have a decent overall $\tau$ and still have a $\tau$ near zero on the cases where the worker
failed systematically. Those are exactly the cases the critic was added to catch. **Aggregate
critic accuracy is not evidence about critic value.** This is the lesson of {{ch:ag-loop}} about
the stopping classifier, and of {{ch:rsn-supervision}} about reward models, arriving once more.
In plain words: a good average can hide a total blind spot.

If the conditional $\tau$ on hard cases (the critic's catch rate there) is low, the critic is decoration. Then the three routes
in {{sec:7-internal-mechanics}} are what to try next. If it is high, the critic is a genuine
second opinion, and the handoff may be worth paying for.

## 8. Implementation

There are two listings. The first compares role-structured designs against one agent, at equal
cost. The second prices the critic against the other selectors it competes with.

```python {tier=A name=roles-are-prompts}
"""Do role labels do anything?

Supervisor, worker, planner, critic. The taxonomy is universal and the mechanism
is rarely stated. This listing asks whether a role LABEL buys anything, by
comparing a role-structured multi-agent system against one agent running the same
prompts in sequence (eq:roles-are-prompts).

The comparison is deliberately unfair to the multi-agent version in exactly one
way, which is the way that matters: both spend the same number of model calls.
"""
import numpy as np

rng = np.random.default_rng(3079)

M = 40000
WORK = 8
BUDGET = 24
P_ORD = 0.93
P_SHARE_STICKY = 0.20
P_STICKY_FRESH = 0.32
P_HANDOFF = 0.884       # measured in ch:as-multi-agent
P_CRITIC_TP = 0.72      # a critic notices a real error
P_CRITIC_FP = 0.12      # a critic objects to correct work


def attempt(sticky, tries, diversity, m):
    ok = np.zeros(m, dtype=bool)
    fresh = np.ones(m, dtype=bool)
    for _ in range(tries):
        p = np.where(sticky, np.where(fresh, P_STICKY_FRESH, 0.05), P_ORD)
        ok |= (~ok) & (rng.random(m) < p)
        fresh = rng.random(m) < diversity
    return ok


def system(kind, m=M, work=WORK, budget=BUDGET, corr=0.9, diversity=0.0):
    """kind:
      solo       one agent, one prompt, all the budget
      solo_roles one agent switching prompts (plan, do, check) -- no handoff
      roles      separate planner/worker/critic agents, handoffs between them
      roles_dec  the same, with a critic whose errors are decorrelated (corr)
    """
    sticky = rng.random((m, work)) < P_SHARE_STICKY
    if kind == "solo":
        tries = budget // work
        ok = np.ones(m, dtype=bool)
        for j in range(work):
            ok &= attempt(sticky[:, j], tries, diversity, m)
        return float(ok.mean())

    # Every role-bearing design spends part of its budget on planning and
    # criticism rather than on doing.
    do_budget = int(budget * 0.6)
    tries = max(1, do_budget // work)
    ok = np.ones(m, dtype=bool)
    for j in range(work):
        ok &= attempt(sticky[:, j], tries, diversity, m)

    # The critic reviews the result. Its errors are correlated with the worker's
    # unless it is genuinely a different system.
    shares = rng.random(m) < corr
    caught = (~ok) & (rng.random(m) < P_CRITIC_TP) & ~shares
    objected = ok & (rng.random(m) < P_CRITIC_FP)
    # A caught error gets one more pass; a false objection wastes one.
    ok |= caught & (rng.random(m) < P_ORD)
    ok &= ~(objected & (rng.random(m) < 0.35))     # some rework breaks things

    if kind in ("roles", "roles_dec"):
        # planner -> worker and worker -> critic are two handoffs.
        ok &= rng.random(m) < P_HANDOFF
        ok &= rng.random(m) < P_HANDOFF
    return float(ok.mean())


DESIGNS = [("one agent, one prompt", dict(kind="solo")),
           ("one agent, role prompts", dict(kind="solo_roles")),
           ("three agents, roles", dict(kind="roles")),
           ("three agents, decorrelated critic",
            dict(kind="roles_dec", corr=0.25))]

print(f"{M:,} tasks, {WORK} steps, {BUDGET} model calls for every design.")
print(f"Role-bearing designs spend 40% of the budget on planning and criticism.")
print(f"A critic catches a real error {P_CRITIC_TP:.0%} of the time and objects")
print(f"to correct work {P_CRITIC_FP:.0%} of the time. Each handoff costs")
print(f"{P_HANDOFF}.")
print()
print(f"{'design':>36}{'completed':>12}{'agents':>9}{'handoffs':>11}")
print("-" * 68)
res = {}
for name, kw in DESIGNS:
    v = system(**kw)
    res[name] = v
    n_ag = 1 if kw["kind"].startswith("solo") else 3
    n_ho = 0 if kw["kind"].startswith("solo") else 2
    print(f"{name:>36}{v:>12.1%}{n_ag:>9}{n_ho:>11}")

print()
print()
print("The critic is the role with a mechanism. Sweep how correlated its errors")
print("are with the worker's, holding everything else fixed.")
print()
print(f"{'critic correlation':>20}{'three agents':>15}{'one agent':>13}"
      f"{'best':>13}")
print("-" * 61)
solo = res["one agent, one prompt"]
cc = {}
for c in (1.0, 0.9, 0.6, 0.3, 0.0):
    a = system(kind="roles", corr=c)
    cc[c] = a
    best = "roles" if a > solo else "one agent"
    print(f"{c:>20.1f}{a:>15.1%}{solo:>13.1%}{best:>13}")

print()
print()
print("What the budget split costs. Role designs spend some of it on roles;")
print("sweep how much.")
print()
print(f"{'spent on doing':>16}{'three agents':>15}{'one agent, roles':>19}")
print("-" * 50)
sp = {}
for frac in (0.4, 0.6, 0.8, 1.0):
    a = system(kind="roles", corr=0.25, budget=int(BUDGET))
    # recompute with an explicit do-share by scaling the budget passed through
    tries_budget = int(BUDGET * frac)
    sticky = rng.random((M, WORK)) < P_SHARE_STICKY
    tr = max(1, tries_budget // WORK)
    ok = np.ones(M, dtype=bool)
    for j in range(WORK):
        ok &= attempt(sticky[:, j], tr, 0.0, M)
    shares = rng.random(M) < 0.25
    caught = (~ok) & (rng.random(M) < P_CRITIC_TP) & ~shares
    ok2 = ok | (caught & (rng.random(M) < P_ORD))
    with_ho = ok2 & (rng.random(M) < P_HANDOFF) & (rng.random(M) < P_HANDOFF)
    sp[frac] = (float(with_ho.mean()), float(ok2.mean()))
    print(f"{frac:>16.0%}{sp[frac][0]:>15.1%}{sp[frac][1]:>19.1%}")

print()
print()
print("And what roles buy when they carry different CAPABILITIES rather than")
print("different labels -- ch:ag-security's partition, as an architecture.")
print()
print(f"{'arrangement':>34}{'completed':>12}{'blast radius':>15}")
print("-" * 61)
cap = {}
for name, corr, radius in [("one agent, all capabilities", 0.9, 8),
                           ("three role agents, all capabilities", 0.9, 8),
                           ("three agents, split capabilities", 0.25, 4)]:
    v = system(kind="roles" if "three" in name else "solo", corr=corr)
    cap[name] = (v, radius)
    print(f"{name:>34}{v:>12.1%}{radius:>15}")

print(f"""
The first table is the comparison, and the middle two rows are the finding.

One agent with one prompt: {res['one agent, one prompt']:.1%}. The SAME agent
switching between a planning prompt, a working prompt and a checking prompt:
{res['one agent, role prompts']:.1%}. Three agents with those roles:
{res['three agents, roles']:.1%}.

**Adding roles made it worse, twice.** Once by spending {0.4:.0%} of the budget on
planning and criticism instead of on doing, and again by paying two handoffs to
distribute those roles across agents.

The last row is the exception and it is the whole chapter:
{res['three agents, decorrelated critic']:.1%}, from the same three agents with a
critic whose errors are decorrelated from the worker's.

So a role is not a mechanism. **A role is a prompt, and a prompt does not
decorrelate anything** (eq:roles-are-prompts). What produced the gain in the last
row was not the label "critic"; it was a reviewer that fails in different places,
which is ch:rsn-self-consistency's finding for the fourth time in this book.

The second table isolates that. Sweeping the critic's correlation with the worker
from {1.0} down to {0.0}, the three-agent design goes from {cc[1.0]:.1%} to
{cc[0.0]:.1%}, crossing the single agent's {solo:.1%} somewhere below {0.6}.

**A critic that shares most of the worker's blind spots is worse than no critic**,
because it costs budget and catches little -- and a critic implemented as the same
model with a different prompt shares almost everything. That is the standard
implementation.

The third table prices the budget split directly. Spending {0.4:.0%} of the budget
on doing gives {sp[0.4][1]:.1%} for the single agent and {sp[0.4][0]:.1%} with the
handoffs; spending {1.0:.0%} gives {sp[1.0][1]:.1%} and {sp[1.0][0]:.1%}.

Two costs, cleanly separated: **the budget the roles consume, and the handoffs
they require.** Neither is a property of having roles conceptually; both are
properties of implementing them as separate agents.

The fourth table is where roles genuinely earn their place, and it is not a
performance argument. Three agents with split CAPABILITIES reach
{cap['three agents, split capabilities'][0]:.1%} -- roughly the same as the
decorrelated-critic row, because splitting capabilities also decorrelates -- and
they halve the blast radius, from {cap['one agent, all capabilities'][1]} composed
risks to {cap['three agents, split capabilities'][1]}.

That is ch:ag-security's capability partition arriving as an architecture, and it
is the strongest case for role separation in this book: **a reader that cannot act
and an actor that cannot read private data are different SYSTEMS, not different
prompts** -- so they decorrelate, and they contain.

Which gives the rule. Roles are worth having when they carry different
capabilities, different credentials, or different model lineage. They are worth
nothing when they carry different instructions to the same model, and they cost
budget and handoffs either way.""")
```

The second listing isolates the critic, so you can study it on its own.

```python {tier=A name=critic-must-beat-more-attempts}
"""The critic role, priced against the thing it is competing with.

The critic is the only role in the standard taxonomy with a mechanism rather than
a job description: it is supposed to catch errors the worker missed. That makes it
ch:rsn-self-consistency's critic problem and ch:ag-recovery's gating problem at
the same time, and both said the same thing -- the value is decorrelation, and a
weak signal that GATES is worse than no signal.

This listing puts a critic agent against the things it is competing with, and the
comparison is sharper than it first looks: more attempts are only worth having if
something can SELECT among them, and the critic is that something. So this is
ch:rsn-test-time-compute's coverage/selection decomposition with the critic in the
selector slot (eq:critic-must-beat-more-attempts).
"""
import numpy as np

rng = np.random.default_rng(3163)

M = 60000
P_TASK = 0.55           # a single attempt produces a correct result
BUDGET = 6              # model calls available per task


def outcome(design, budget=BUDGET, tp=0.72, fp=0.12, corr=0.85, check=0.0,
            m=M):
    """design:
      attempts   spend everything on attempts, keep the last
      critic     spend half on attempts, half on a critic that gates rework
      advise     the critic conditions a rework but never blocks a good result
      checker    an executable check of coverage `check` selects among attempts
    """
    if design == "attempts":
        # No selector: you keep the last attempt, so extra attempts buy nothing.
        return float(np.mean(rng.random(m) < P_TASK))
    if design == "coverage":
        # The ceiling: an oracle selector picking any correct attempt.
        ok = np.zeros(m, dtype=bool)
        for _ in range(budget):
            ok |= (~ok) & (rng.random(m) < P_TASK)
        return float(ok.mean())

    half = budget // 2
    ok = np.zeros(m, dtype=bool)
    for _ in range(half):
        ok |= (~ok) & (rng.random(m) < P_TASK)

    shares = rng.random(m) < corr
    flags_bad = (~ok) & (rng.random(m) < tp) & ~shares
    flags_good = ok & (rng.random(m) < fp)

    if design == "critic":
        # A flagged result is reworked; a good result flagged is also reworked
        # and may be broken by the rework.
        rework = flags_bad | flags_good
        redo = np.zeros(m, dtype=bool)
        for _ in range(budget - half):
            redo |= (~redo) & (rng.random(m) < P_TASK)
        out = np.where(rework, redo, ok)
        return float(out.mean())

    if design == "advise":
        # Only genuinely-flagged failures are reworked; good work is never
        # blocked, so a false positive costs nothing.
        redo = np.zeros(m, dtype=bool)
        for _ in range(budget - half):
            redo |= (~redo) & (rng.random(m) < P_TASK)
        return float((ok | (flags_bad & redo)).mean())

    if design == "checker":
        # An executable check of coverage `check` selects a correct attempt if
        # one exists among all `budget` attempts.
        got = np.zeros(m, dtype=bool)
        for _ in range(budget):
            got |= (~got) & (rng.random(m) < P_TASK)
        detected = got & (rng.random(m) < check)
        return float((detected | (got & (rng.random(m) < 0.3))).mean())
    raise ValueError(design)


print(f"{M:,} tasks. One attempt is correct {P_TASK:.0%} of the time;")
print(f"{BUDGET} model calls available. A critic catches a real failure 72% of")
print("the time, objects to good work 12%, and shares 85% of the worker's")
print("blind spots.")
print()
print(f"{'design':>34}{'completed':>12}{'vs no selector':>16}")
print("-" * 60)
base = outcome("attempts")
res = {}
for name, kw in [("more attempts, no selector", dict(design="attempts")),
                 ("half on a gating critic", dict(design="critic")),
                 ("half on an advising critic", dict(design="advise")),
                 ("executable check, 95% coverage",
                  dict(design="checker", check=0.95)),
                 ("oracle selector (the ceiling)", dict(design="coverage"))]:
    v = outcome(**kw)
    res[name] = v
    print(f"{name:>34}{v:>12.1%}{v - base:>+16.1%}")

print()
print()
print("The gating critic, swept over how correlated it is with the worker.")
print()
print(f"{'correlation':>13}{'gating':>10}{'advising':>11}{'no selector':>13}"
      f"{'best':>12}")
print("-" * 57)
cc = {}
for c in (0.95, 0.85, 0.6, 0.3, 0.0):
    g = outcome("critic", corr=c)
    a = outcome("advise", corr=c)
    cc[c] = (g, a)
    best = max([("gating", g), ("advising", a), ("none", base)],
               key=lambda x: x[1])[0]
    print(f"{c:>13.2f}{g:>10.1%}{a:>11.1%}{base:>13.1%}{best:>12}")

print()
print()
print("And swept over the critic's false-positive rate, which is what makes")
print("gating dangerous.")
print()
print(f"{'false positives':>17}{'gating':>10}{'advising':>11}{'gap':>9}")
print("-" * 47)
ff = {}
for f in (0.0, 0.05, 0.12, 0.25, 0.40):
    g = outcome("critic", fp=f, corr=0.3)
    a = outcome("advise", fp=f, corr=0.3)
    ff[f] = (g, a)
    print(f"{f:>17.0%}{g:>10.1%}{a:>11.1%}{a - g:>+9.1%}")

print()
print()
print("How the comparison moves with the budget. Without a selector the budget")
print("buys nothing; every other column is a way of cashing coverage in.")
print()
print(f"{'budget':>8}{'no selector':>13}{'gating':>10}{'advising':>11}"
      f"{'checker':>10}{'oracle':>10}")
print("-" * 50)
bd = {}
for b in (2, 4, 6, 10, 16):
    row = (outcome("attempts", budget=b), outcome("critic", budget=b),
           outcome("advise", budget=b),
           outcome("checker", budget=b, check=0.95),
           outcome("coverage", budget=b))
    bd[b] = row
    print(f"{b:>8}{row[0]:>13.1%}{row[1]:>10.1%}{row[2]:>11.1%}"
          f"{row[3]:>10.1%}{row[4]:>10.1%}")

print(f"""
The first table reframes what a critic is for, and the first row is the reframing.

**Without a selector, more attempts buy nothing.** You keep the last one, so the
budget column is flat at {res['more attempts, no selector']:.1%} no matter how
much you spend. That is ch:rsn-test-time-compute's coverage with nothing to cash
it in, and it is the situation a critic exists to fix.

An oracle selector reaches {res['oracle selector (the ceiling)']:.1%} -- the
ceiling. A gating critic reaches {res['half on a gating critic']:.1%}, an advising
one {res['half on an advising critic']:.1%}, and an executable check
{res['executable check, 95% coverage']:.1%}.

So the critic is doing real work: {res['half on a gating critic'] - res['more attempts, no selector']:+.1%}
over having no selector at all. **The critic role is a selector, and selectors are
the scarce component in this book** -- which is why this is the one role in the
standard taxonomy with a mechanism.

The second table sweeps its correlation with the worker, and the advising column
is consistently ahead. At {0.85} correlation -- which is what a critic implemented
as the same model with a different prompt actually is -- gating gives
{cc[0.85][0]:.1%} and advising {cc[0.85][1]:.1%}. At {0.0}, {cc[0.0][0]:.1%}
against {cc[0.0][1]:.1%}.

The third table says why. Sweeping the critic's false-positive rate, the gap
between gating and advising grows from {ff[0.0][1] - ff[0.0][0]:+.1%} at
{0:.0%} to {ff[0.4][1] - ff[0.4][0]:+.1%} at {0.4:.0%}.

**A gating critic can veto correct work; an advising one cannot.** That is
ch:ag-recovery's asymmetry exactly: a signal that only conditions a rework has a
floor at doing nothing, and one that also blocks has no floor
(eq:critic-must-beat-more-attempts). Since a critic's false-positive rate is the
error it is least often measured on, the advising configuration is the safe
default.

The last table is the one to size a critic against, and it contains a crossover
worth noticing.

At a budget of {2} the checker leads at {bd[2][3]:.1%} against the critic's
{bd[2][1]:.1%}. At {16} the critic leads, {bd[16][1]:.1%} against
{bd[16][3]:.1%} -- because the executable check's coverage is capped at
{0.95:.0%} and the critic gets repeated chances at the same task.

**An imperfect executable check is better at small budgets and worse at large
ones**, which is the opposite of the usual assumption that a real checker always
dominates a model-based one. The reason is that a check with fixed coverage has a
ceiling and a critic with repeated attempts does not.

The practical reading: use the executable check where it exists, keep a critic for
the part it does not cover, and configure the critic to advise rather than to
gate. And note that every column except the first requires the same thing -- a
selector -- which is ch:rsn-test-time-compute's conclusion arriving as an
organisational chart.""")
```

## 9. Practical Example

The first listing gives every design twenty-four model calls on an eight-step task.

```
                              design   completed   agents   handoffs
--------------------------------------------------------------------
               one agent, one prompt       35.1%        1          0
             one agent, role prompts       22.8%        1          0
                 three agents, roles       18.2%        3          2
   three agents, decorrelated critic       45.5%        3          2
```

**Adding roles made it worse, twice.** First, the budget split took success from $35.1\% \to
22.8\%$, with no handoffs involved at all. Then spreading the roles across agents took it
further down ($22.8\% \to 18.2\%$).

The last row is the exception. The same three agents, with a critic whose errors are
decorrelated, reach $45.5\%$. **What produced that was not the label.** It was a reviewer that
fails in different places.

Now sweep the correlation directly:

```
  critic correlation   three agents    one agent         best
-------------------------------------------------------------
                 1.0          13.7%        35.1%    one agent
                 0.6          31.0%        35.1%    one agent
                 0.3          44.0%        35.1%        roles
                 0.0          56.2%        35.1%        roles
```

The crossover point is below $0.6$. A critic built as the same model with a different prompt sits
far above it. **That configuration is worse than no critic** ({{eq:roles-are-prompts}}). And it
is the standard one people build.

Here is the budget split on its own:

```
  spent on doing   three agents   one agent, roles
--------------------------------------------------
             40%          46.2%              59.2%
            100%          52.7%              67.5%
```

And here is where roles genuinely pay:

```
                       arrangement   completed   blast radius
-------------------------------------------------------------
       one agent, all capabilities       34.8%              8
three role agents, all capabilities       17.5%              8
  three agents, split capabilities       45.6%              4
```

Splitting *capabilities* instead of labels reaches $45.6\%$ **and** halves the combined blast
radius. That is the partition from {{ch:ag-security}} doing two jobs at once
({{eq:capability-roles-not-label-roles}}).

The second listing isolates the critic and changes what it is compared against:

```
                            design   completed   vs no selector
---------------------------------------------------------------
        more attempts, no selector       54.9%           +0.0%
           half on a gating critic       90.6%          +35.7%
        half on an advising critic       91.8%          +36.9%
    executable check, 95% coverage       95.5%          +40.6%
     oracle selector (the ceiling)       99.2%          +44.3%
```

**Without a selector, more attempts buy nothing.** You keep the last one, so the column stays
flat at $54.9\%$ at every budget. So a critic is not competing with "more tries". It is competing
with other selectors. Seen that way, it does a lot of work ({{eq:critic-must-beat-more-attempts}}).

Advising beats gating at every correlation. The gap is the false-positive term:

```
  false positives    gating   advising      gap
-----------------------------------------------
               0%     95.0%      95.0%    +0.0%
              12%     94.2%      95.0%    +0.8%
              40%     91.7%      95.1%    +3.4%
```

**A gating critic can veto correct work; an advising one cannot**
({{eq:advise-not-gate-roles}}). Since $\phi$ is the error nobody measures, advising is the safe
default.

And here is a crossover worth noticing:

```
  budget  no selector    gating   advising   checker    oracle
--------------------------------------------------------------
       2        54.8%     54.9%      57.6%     77.1%     79.8%
       6        54.9%     91.0%      91.6%     95.4%     99.2%
      16        55.3%     99.8%      99.8%     96.4%    100.0%
```

The executable check leads at small budgets. The critic leads at large ones. The reason: a check
with fixed coverage has a ceiling, and a critic with repeated attempts does not. **An imperfect
checker is better cheaply and worse expensively.** That flips the usual belief.

## 10. Production Considerations

Measure how correlated your critic is with your worker before you adopt it. Run both prompts on
the same failing cases, and count how often they agree about which are wrong. Below about $0.6$
the critic pays. Above that, it costs you.

Decorrelate by evidence, by model, or by a real check — never by prompt. Giving the critic
access to something the worker did not have is the cheapest of the three.

Set critics up to advise, not gate. The floor property ({{eq:advise-not-gate-roles}}) matters
more than the critic's accuracy. It also fails gently when $\phi$ drifts.

Do not put roles in separate agents unless they carry different capabilities. One agent can run
the same prompts one after another. That avoids the handoffs and loses nothing.

If you have a planner, make it produce checkpoints, not predictions ({{ch:ag-planning}}). That is
the difference between overhead and structure.

If you have a supervisor, give it the shared budget pool ({{ch:ag-termination}}). A supervisor
that allocates is doing something. One that only delegates is just a handoff.

And adopt the reader/actor split for containment. The decorrelation comes free.

## 11. Common Mistakes

**Implementing a critic as the same model with a different prompt.** Here $\rho \approx
1$, so it adds none of the benefit and all of the harm.

**Letting the critic gate.** It can veto correct work. The cost grows with a false-positive rate
nobody tracks.

**Putting roles in separate agents by default.** You pay two handoffs for prompts that could have
run one after another in a single agent.

**Comparing a role-structured system against a single agent at equal *agents*.** The comparison
must be at equal cost. Otherwise the bigger system wins just by spending more.

**Treating "more attempts" as the critic's competitor.** Without a selector, extra attempts buy
nothing. The real competitor is another selector.

**Assuming an executable check always beats a model critic.** That is true at small budgets and
false at large ones.

**A planner that predicts rather than structures.** This is pure budget overhead
({{ch:ag-planning}}).

## 12. Failure Modes

*Agreeable critic.* A same-model critic approves the worker's systematic errors. It also objects
to correct work that looks unfamiliar. Both mistakes line up with the thing that matters, so the
critic is wrong exactly where it should help.

*Rework churn.* A gating critic and a worker keep disagreeing, and the back-and-forth eats the
budget. This is the non-productive cycle from {{ch:ag-loop}}, at the level of an organisation. It
is also one of the inter-agent misalignment modes in {{cite:cemri2025mast}} — ways that agents
working together drift out of step.

*Budget starvation of the worker.* The roles use up so much of the budget that too few attempts
are left to actually do the task.

*Lost deduplication across the critic boundary.* The agent redoing the work repeats what the
original already tried, because the list of failed attempts did not get passed across
({{ch:as-multi-agent}}). *Deduplication* here means avoiding repeating the same attempt.

*Supervisor as a bottleneck.* Every decision goes through one agent. That adds a handoff at each
step, and forces work into a single line when it could have run in parallel.

## 13. Alternatives

**One agent, sequential prompts.** You get all of the role structure and none of the handoffs.
{{sec:9-practical-example}} finds it ahead of the three-agent version.

**An executable check instead of a critic.** From {{ch:rsn-tool-assisted}}: $\rho = 0$ on the
property being checked. Where one exists, it is the strongest selector available.

**A different-family critic.** This is the cheapest genuine decorrelation. A smaller model is
often enough, because the job is telling good from bad (discrimination), not producing the work
(generation).

**Capability partition.** From {{ch:ag-security}}: it decorrelates and contains damage. It is the
one role split this book recommends without any conditions.

**No critic, more coverage plus a checker.** Where a check exists, spend the critic's budget on
attempts, and let the check do the selecting.

## 14. Evaluation

Measure $\rho$ between any two agents you plan to pair. It is the only variable in
{{eq:roles-are-prompts}}, and you can estimate it from paired traces (records of both agents
working on the same cases).

Measure your critic's $\tau$ and $\phi$ separately, and report $\phi$. It is the number that
decides advise-versus-gate, and it is almost never published.

Compare role structures at equal *cost*. Compare them against one agent running the same prompts
one after another, not against a bare loop.

Report the budget split: what fraction of calls went to attempts, and what fraction went to
roles. The first factor in {{eq:role-budget-cost}} is usually invisible unless you do.

And run the checker/critic comparison at *your* budget. {{sec:9-practical-example}} shows the
winner flips depending on budget.

## 15. Advanced Concepts

**Measuring $\rho$ cheaply.** You can estimate the error correlation of two systems from how
often they agree on a labelled set of examples. That estimate carries over between tasks better
than either system's accuracy does. It should be a standard number, and it is not.
{{maturity:EMERGING}}.

**Evidence-based decorrelation.** Giving a critic access the worker lacked is the cheapest route
to a low $\rho$. It has been studied less than the different-model route. The design question is
which evidence buys the most decorrelation for each unit of cost.

**Adaptive advise/gate.** {{eq:advise-not-gate-roles}} says gating is safe only when $\phi$ is
small. And $\phi$ can be measured while the system runs. So you could build a critic that gates
when it is confident and advises otherwise. That is a small policy layer, and nobody ships it.

**Roles as capability contracts.** Suppose a role were a declared set of capabilities, not a
prompt. Then {{eq:capability-roles-not-label-roles}} could be enforced. The containment from
{{ch:ag-security}} would follow from the architecture itself. That is a question for framework
design, and in practice it is {{maturity:RESEARCH FRONTIER}}.

## 16. Connection to Previous Chapters

The correlated critic from {{ch:rsn-self-consistency}} appears here for the fourth time. In this
chapter it applies to an organisational chart instead of to a prompt.

The advise-versus-gate imbalance from {{ch:ag-recovery}} carries over directly.
{{eq:advise-not-gate-roles}} is that result restated for a critic agent.

The handoff cost from {{ch:as-multi-agent}} is the second of the two costs roles impose. Its
equal-cost rule is what makes the comparison fair.

The capability partition from {{ch:ag-security}} is the one role split with a justification that
needs no conditions. {{sec:9-practical-example}} shows it doing two jobs at once.

Ahead: {{ch:as-graph}} makes the role structure explicit and asks what that buys you.
{{ch:as-failures}} returns to the inter-agent misalignment category of {{cite:cemri2025mast}},
whose mechanisms are this chapter's failure modes.

## 17. Exercises

1. Solve {{eq:role-budget-cost}} for the break-even $\rho$. Check it against the measured
   crossover below $0.6$.

2. Add a planner that produces checkpoints rather than predictions, using the mechanism from
   {{ch:ag-planning}}. How much of the role overhead does that win back?

3. Sweep the critic's true-positive rate while holding $\rho = 0.9$ fixed. Can a *better*
   same-model critic ever beat having no critic?

4. Build the adaptive advise/gate policy from {{sec:15-advanced-concepts}}. Measure it against
   both fixed policies.

5. Find the budget at which the checker and the critic cross, for a checker with $80\%$
   coverage instead of $95\%$.

6. Estimate $\rho$ between your own worker and critic prompts on fifty failing cases. Which side
   of the crossover are you on?

## 18. Interview Questions

1. What does a role label supply that a prompt does not?

2. Your critic is the same model with a different system prompt. What is it worth?

3. Should a critic be able to send work back? Why or why not?

4. A critic costs half your budget. What is it competing with?

5. When does putting roles in separate agents pay for the handoffs?

6. When is an executable check worse than a model critic?

## 19. Research Questions

1. In practice, what is $\rho$ between agents that use the same model with different prompts?
   And how much do the three decorrelation routes change it?

2. Which evidence decorrelates a critic the most for each unit of cost?

3. Can $\phi$ be estimated while the system runs, well enough to drive an adaptive advise/gate
   policy?

4. Does a planner that produces checkpoints win back enough of the role overhead to make a
   separate planner worthwhile?

5. Could roles be written as enforced capability contracts? Would that make the containment from
   {{ch:ag-security}} a property of the architecture?

## 20. Chapter Summary

A role is a prompt, and a prompt does not decorrelate anything ({{eq:roles-are-prompts}}).
{{sec:9-practical-example}} measures a three-agent system with roles at $18.2\%$, against one
agent's $35.1\%$, at equal cost. One agent just switching role prompts scores $22.8\%$. So
**roles cost budget twice**: once for the calls they use up, and once for the handoffs they
require ({{eq:role-budget-cost}}).

The exception is decorrelation. The same three agents, with a critic whose errors are
independent of the worker's, reach $45.5\%$. The crossover in correlation is below $0.6$. A
same-model critic with a different prompt sits far above it. That makes it **worse than no critic
at all**.

Even so, the critic is the one role with a real mechanism. Its proper comparison is not "more
attempts" but "other selectors". Without a selector, extra attempts buy nothing
({{eq:critic-must-beat-more-attempts}}). Seen that way, a critic takes success from $54.9\%$ to
$90.6\%$. Set it up to **advise rather than gate**. Advising has a floor and gating does not. The
gap grows with a false-positive rate nobody measures ({{eq:advise-not-gate-roles}}).

An imperfect executable check beats a critic at small budgets and loses at large ones. A check
with fixed coverage has a ceiling. Repeated criticism does not.

And splitting into roles earns its handoffs in exactly one case: when the roles carry different
**capabilities**, not just different labels ({{eq:capability-roles-not-label-roles}}). A reader
that cannot act and an actor that cannot read private data are different systems. They
decorrelate, *and* they halve the combined blast radius. That is the partition from
{{ch:ag-security}} doing two jobs at once.

## 21. Further Reading

The inter-agent misalignment category in {{cite:cemri2025mast}} lists this chapter's failure
modes, gathered from real traces. It is worth reading alongside {{sec:12-failure-modes}}.

Read {{cite:huang2024selfcorrect}} for why a same-model critic cannot decorrelate, and
{{ch:rsn-self-consistency}} for the measurement.

Read {{cite:du2023debate}} for the one multi-agent design whose critique mechanism this
chapter's model does not capture. That is where the real value of a debate between agents sits.

Read {{ch:ag-security}} for the capability partition. It is the role split this chapter ends up
recommending — and for reasons that have nothing to do with performance.
