---
id: aise-cicd
number: 187
part: XXI
tier: full
status: draft
requires: [gate-on-consequence, placement-beats-frequency,
           reversibility-dominates, check-strong-build-weak]
provides: [gate-by-blast-radius-not-author, narrow-gates-survive-habituation,
           automatability-is-verify-times-reverse, architecture-lacks-both,
           build-architectural-verifiers]
citations: [wang2025solvedcorrectly, jimenez2023swebench, becker2025devproductivity,
            chan2024mlebench, cemri2025mast]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Place review gates in a delivery pipeline by *blast radius*, not by who wrote the change. A
  *delivery pipeline* is the chain of automatic steps that takes code from a developer to users.
  A *review gate* is a point where a human must approve a change before it goes on. *Blast
  radius* is how much damage a change can do if it is wrong.
- Say why the number of changes of a kind, and how often that kind is buggy, do not predict
  where a gate pays off.
- Explain why a broad gating policy works worse in a running pipeline than it looks on paper.
- Rank software activities by how well they can be automated, using two properties instead of
  difficulty.
- Explain why architecture resists automation for a reason that is not its difficulty.
- Identify the constructive response: what you can build to change that.

## 2. Why This Matters

The previous four chapters measured what an agent can produce. This one is about what a pipeline
should let through. It opens with a question that every team adopting these tools answers
straight away, and usually wrongly: **which changes need a human?**

The instinctive answer is "by author". Humans merge freely; agents need approval.
{{sec:9-practical-example}} finds this costs $11.0$ review-minutes per change and reaches $12.3$
of *expected escape cost*. (Escape cost is the damage done by bugs that slip through to users,
averaged over many changes. Lower is better.) By contrast, **gating by blast radius costs $2.2$
minutes and reaches $13.9$** ({{eq:gate-by-blast-radius-not-author}}). That is roughly the same
protection for a fifth of the attention. In plain words: you could review one change in five and
be about as safe.

Where a gate pays off is not predicted by anything intuitive. A gate on *schema migrations*
(changes to the structure of a database) returns $33.8$ units of avoided cost per review-minute.
A gate on documentation returns $0.00$. Documentation is $22\%$ of all changes and ranks last.
Schema migrations are $3\%$ of changes and rank first. What predicts the ranking is **escape cost
multiplied by the share of bugs the automated checks do not already catch.**

And the broad policy is worse in practice than on paper. If reviewers give full attention, gating
everything beats gating narrowly. But at $30\%$ attention, which is what the flood of agent
changes produces, it is $24.2$ against $13.9$ ({{eq:narrow-gates-survive-habituation}}). Higher
is worse here. **Gating everything uses up the attention that makes gating work.**

The second half asks which activities should be automated at all. It finds that the two properties
from {{ch:as-specialized}} decide this: can you check the work, and can you undo it? Software
activities span a huge range on both. Debugging is $92\%$ *verifiable* (checkable) and $95\%$
*reversible* (undoable). Setting a *service boundary*, which means deciding where one part of a
system ends and another begins, is $12\%$ and $9\%$. Ranked by net benefit, the activities do not
fade gently from good to bad. **They fall off a cliff**
({{eq:automatability-is-verify-times-reverse}}). The range runs from $+10.5$ for implementing a
feature to $-2227.5$ for setting a service boundary.

**Architecture is the least automatable activity in software, and not because it is the hardest**
({{eq:architecture-lacks-both}}).

## 3. Prerequisites

{{ch:ag-termination}}'s {{eq:gate-on-consequence}} and its result on *habituation*. Habituation
is what happens when a reviewer sees so many requests that they start approving without looking.
This chapter applies both to a *merge queue*, the line of changes waiting to be merged.

{{ch:as-long-running}}'s {{eq:placement-beats-frequency}}. That result said where you put checks
matters more than how often. Here it appears again in a delivery pipeline.

{{ch:as-specialized}}'s {{eq:reversibility-dominates}} and its result on *complementarity*: the two
properties work together, so improving only one barely helps. The second listing reuses this.

{{ch:aids-stack}}'s {{eq:check-strong-build-weak}}, which supplies the constructive half of this
chapter.

## 4. Intuitive Explanation

An agent opens a *pull request*, a proposed change waiting to be merged. Should a human read it?

Most teams pick a policy based on the author. Agent changes need review. Human changes follow the
normal process. This is simple to run, and it is the wrong thing to sort by. The author does not
decide what happens when the change is wrong.

Take two changes. One updates a docstring, the short description on a function. The other changes
a database migration. An agent might have written either one. Either might be faulty. But the
consequences differ by three orders of magnitude, which means about a thousand times. A policy that
reviews both equally spends the same attention on both. It is like a security guard who checks
library cards as carefully as bank vault codes.

{{sec:9-practical-example}} puts a price on that. Gating by blast radius means reviewing schema
migrations, infrastructure settings, and *dependency bumps* (upgrades to the outside libraries your
code uses). That costs about a fifth of the review time of gating everything. It gives a similar
expected cost.

The ranking of what to gate is worth checking against your gut, because two natural guesses both
fail. **Volume** fails. Documentation changes are the biggest category and the least worth
reviewing. **Defect rate** fails too. Feature code has a high defect rate but only ranks third.
That is because *CI* already catches most of its bugs. (CI, short for *continuous integration*, is
the system that automatically builds and tests every change.)

What works is escape cost times the share of bugs the automated checks miss. A schema migration
is rare and moderately prone to bugs. CI catches few of its problems. And when it goes wrong, the
result is a disaster. Multiply those together, and it comes first by a factor of thousands.

Next comes the argument that makes narrow gating not just cheaper but better.

{{ch:ag-termination}} measured reviewer attention falling as the number of reviews rises. A policy
that gates every agent change puts five times as many changes in front of the same reviewers. So
they catch fewer problems in each one. {{sec:9-practical-example}} finds that the broad policy wins
when attention is full and loses badly when attention is realistic. **A policy that looks safer on
a spreadsheet is worse in a pipeline that is actually running.**

The second half asks a bigger question: which parts of software engineering should be automated
at all?

{{ch:as-specialized}} found that two properties decide whether an agent can work somewhere. Can it
check its work? Can it undo a mistake? It also found them *complementary*. Fixing only one bought
almost nothing.

Software activities differ hugely on both, and they tend to differ *together*.

**Debugging** has a failing test that tells you whether you succeeded. It has version control that
can undo any attempt. It is verifiable and reversible.

**Setting a service boundary** has neither. No test tells you the boundary is wrong. And by the time
anyone knows, three teams have built on top of it, two *APIs* (the interfaces other programs call)
are public, and moving it would take a quarter of a year of work.

{{sec:9-practical-example}} ranks the activities by net benefit and finds no gentle decline. Five
activities are strongly positive and three are strongly negative. There is a factor of a hundred
between the last positive one and the first negative one.

That gives the chapter's headline, and it is worth stating carefully. **Architecture resists
automation not because it needs more intelligence, but because it is unverifiable and
irreversible.** Those are properties of the activity's *situation*, not of its difficulty.

This framing is more useful than a ban, because you can change a situation. A *verifier* (a
checker) is worth $212.6$ on service boundaries and $0.1$ on bug fixing. It is worth most exactly
where none exists. Some examples: layering rules enforced by an import checker; *latency budgets*
(limits on how slow a response may be) asserted in contract tests; and schema compatibility checks
that fail a migration if it breaks the code reading the data. **Each one turns an uncheckable
decision into a partly checkable one, and each one is ordinary engineering.**

## 5. Formal Explanation

**Where to put gates.** Each type of change $i$ has a few numbers. It has a volume share $v_i$, the
fraction of all changes that are this type. It has a defect rate $d_i$. It has an automated catch
rate $a_i$, the share of its bugs that CI catches. It has a review catch rate $r_i$, which costs
$m$ minutes per review. And it has an escape cost $c_i$. Under a set of gated types $G$, the
expected cost per change is:

$$C(G) = \sum_i v_i d_i (1-a_i)\big(1 - r_i \mathbb{1}[i \in G]\big) c_i, \qquad M(G) = m\sum_{i \in G} v_i$$

The value of gating type $i$, per review-minute, is:

$$\frac{\Delta C_i}{\Delta M_i} = \frac{v_i d_i (1-a_i) r_i c_i}{m v_i} = \frac{d_i (1-a_i) r_i c_i}{m}$$ (eq:gate-by-blast-radius-not-author)

**Volume cancels out.** The per-minute return contains no $v_i$. That is why documentation, the
biggest category, ranks last. It is also why "we get a lot of these" is not an argument for gating
them. What is left is defect rate times the share CI does *not* catch times escape cost.

**Habituation.** Now let the reviewer's catch rate be $r_i\alpha(V)$, where $\alpha$ shrinks as the
reviewed volume $V = \sum_{i \in G} v_i$ grows. In plain words, alpha is the reviewer's
alertness, and it drops as the pile of reviews gets bigger:

$$C(G) = \sum_i v_i d_i(1-a_i)\big(1 - r_i\alpha(V)\,\mathbb{1}[i \in G]\big)c_i$$ (eq:narrow-gates-survive-habituation)

Making $G$ bigger adds more gated types. But it also lowers $\alpha$ for *all* of them. So
$\partial C/\partial G$ has two terms that pull in opposite directions. Beyond some $V$, the second
one wins. **Adding a type to the gate set makes the existing gates worse.**

**How automatable an activity is.** Take an activity with verifiability $\nu$, reversibility
$\rho$, error cost $c$, and agent error rate $p$:

$$\mathbb{E}[\text{cost}] = p\nu c\lambda + p(1-\nu)c(1 - \kappa\rho)$$

Here $\lambda$ is the cost of an attempt that is caught and retried. $\kappa$ is the recovery
discount, how much of the damage an undo saves. The second term dominates whenever $\nu$ is small,
and it is scaled by $(1-\kappa\rho)$. So:

$$\mathbb{E}[\text{cost}] \approx pc(1-\nu)(1-\kappa\rho)$$ (eq:automatability-is-verify-times-reverse)

**The two properties enter multiplied together, as $(1-\nu)(1-\rho)$.** This is the
complementarity from {{ch:as-specialized}}. Being weak on both is not just twice as bad. It is bad
in a multiplied way. So when you order activities by $\nu\rho$, you get a cliff, not a slope.

**Where architecture sits.** Write $\nu_A, \rho_A$ for architectural decisions and
$\nu_D, \rho_D$ for debugging:

$$\frac{(1-\nu_A)(1-\rho_A)}{(1-\nu_D)(1-\rho_D)} \approx \frac{0.88 \times 0.91}{0.08 \times 0.05} = 200$$ (eq:architecture-lacks-both)

Then the error cost ratio $c_A/c_D$ multiplies that gap again. **The gap is a product of three
factors, and none of them is how hard the task is.**

**The constructive term.** From {{eq:automatability-is-verify-times-reverse}},
$\partial \mathbb{E}[\text{cost}] /
\partial \nu = -pc(1-\kappa\rho)$. This is *largest in size where $\rho$ is smallest*:

$$\arg\max_i \left|\frac{\partial \mathbb{E}[\text{cost}_i]}{\partial \nu_i}\right| = \arg\min_i \rho_i$$ (eq:build-architectural-verifiers)

**A verifier is worth most exactly where the activity is least reversible.** That is
{{eq:check-strong-build-weak}} again, and it points straight at architecture.

## 6. Mathematical Foundation

Three points come out of the maths.

**Volume cancels in the gating decision.** {{eq:gate-by-blast-radius-not-author}} contains no
$v_i$. That is a stronger claim than "volume is a weak predictor". It says volume is *irrelevant*
to whether a gate pays per minute. Volume only appears in the total budget. Teams tend to reason
about gates by how many changes they see. That is the one quantity that does not enter.

**Making a gate set bigger has a negative term.** {{eq:narrow-gates-survive-habituation}} shows
broad gating undermines itself, not just that it is expensive. Each added type dilutes the
attention that protects the types already gated. That is why the comparison flips as attention
drops, instead of the gap just shrinking.

**Multiplied complementarity produces a cliff.** From
{{eq:automatability-is-verify-times-reverse}}, cost grows as $(1-\nu)(1-\rho)$. So an activity
weak on both is worse than the sum of its two weaknesses. That is why the ranking has no middle.
Activities bunch at the two ends, because the two properties tend to go together and they
multiply.

## 7. Internal Mechanics

### 7.1 Classifying changes by blast radius

```mermaid {#fig:blast-radius caption="Changes ordered by what happens when one is wrong. The gate belongs on the right of this diagram, regardless of who authored the change."}
flowchart LR
    A["docs<br/>cost: 2"] --> B["tests<br/>cost: 5"]
    B --> C["bug fix<br/>cost: 90"]
    C --> D["feature<br/>cost: 120"]
    D --> E["dependency<br/>cost: 140"]
    E --> F["config / infra<br/>cost: 900"]
    F --> G["schema migration<br/>cost: 3,400"]
    G --> H(["gate here"])
```

In practice the sorting is mechanical, and you should automate it with **path-based rules**.
Changes that touch migration folders, infrastructure definitions, *lockfiles* (files that pin the
exact versions of every library), or public API surfaces get gated. Changes that touch
documentation, tests or internal code do not. This is a CODEOWNERS-style rule. (CODEOWNERS is a
common file that says which people must approve changes to which folders.) It needs no judgement
for each change, and it puts {{eq:gate-by-blast-radius-not-author}} straight into practice.

### 7.2 What raises $a_i$, and why it is the better investment

The per-minute return contains $(1 - a_i)$. So **if you improve the automated catch rate for a
change type, you no longer need to gate it.** For the types at the top of the ranking, that is
where your effort pays off most:

**Schema migrations.** In CI, run the migration against a copy of real production data. Then run
the previous version's readers against the new schema. This is a *compatibility test*, and you can
build it.

**Config and infrastructure.** Use plan-and-diff (show exactly what would change before applying
it), policy checks, and a quick smoke test against the changed settings. Most config bugs can be
caught by something other than a human reading *YAML* (a common settings-file format).

**Dependency bumps.** Run the full test suite. Check the library's changelog for warnings about
breaking changes. And compare the full tree of indirect dependencies before and after. The $55\%$
catch rate in the model is low because most teams only run their own tests. Suppose a bump changes
how an indirect dependency behaves, in a code path your tests never run. You will not see it until
it breaks. And the lockfile diff that would have shown it is the file nobody reads.

Each of those moves a change type down the gating table for good. That is worth more than
reviewing it forever. It is also the affordance-building argument from {{ch:as-specialized}},
applied to a pipeline: build the tools that make the work checkable.

### 7.3 Where automated changes should stop by default

{{ch:aise-swe-agents}} found that $29.6\%$ of plausible-looking patches behaved differently from
the human reference solution. That is nearly one in three. That number argues for a specific
default in the pipeline.

**An agent's change should reach a human before it reaches production. And it should reach
production before it reaches a state you cannot undo.** Those are two different gates. The first
is review. The second is a way of deploying that allows *rollback*, going back to the previous
version.

In concrete terms, automated changes go out behind a *feature flag* (a switch you can turn off), or
to a *canary* (a small group of users first), or with an automatic revert if the error rate rises.
This is the "manufactured undo" from {{ch:as-specialized}}. It raises $\rho$ for the change
*after* it has been merged. {{eq:automatability-is-verify-times-reverse}} says that is worth as
much as raising $\nu$ before the merge.

What this means for pipeline design: **the way you deploy is part of the agent's safety story.** A
team with instant rollback can safely automate changes that a team without it cannot.

### 7.4 Architecture agents, honestly

Given {{eq:architecture-lacks-both}}, what should an agent do with architecture at all? Three roles
survive, and all of them are advisory.

**List options.** Generating six plausible designs, each with its trade-offs, is useful and cheap.
It carries no risk, because nothing is decided. This is the advise-rather-than-gate distinction
from {{ch:as-roles}}.

**Point out consequences.** "This boundary means these two services share a transaction" is
something you can work out from the design. Things you can work out can be checked.

**Check against written constraints.** If the constraints exist as real artefacts, as
{{sec:7-internal-mechanics}} recommends, then checking a design against them is verification, not
judgement.

What does not survive is **deciding**. This is not because a model cannot produce a good
architecture. It is because nothing will tell anyone it was wrong until undoing it is expensive.

That difference is worth holding onto precisely. It is easy to hear it as a claim about what
models can do, and it is not one. An agent might well produce a better service boundary than the
team would have. The problem is that neither the agent nor the team can find out for eighteen
months. The usual way to settle such questions is to try something, watch, and adjust. A $9\%$
reversibility rules that out. **The objection is to the feedback loop, not to whoever proposes the
design.** That is why the advisory roles survive whole: they put the model's output in front of
someone who will still be there when the consequences arrive.

### 7.5 Building the verifiers architecture lacks

{{eq:build-architectural-verifiers}} says this is where a verifier is worth most. There are more
examples available than you might think:

**Layering and dependency rules.** An import checker that fails the build when the core business
code (the domain layer) imports the web code (the web layer). It takes minutes to set up and works
forever.

**Contract tests between services.** With *consumer-driven contracts*, each service that calls
another writes down what it expects. That turns "did I break my caller?" from a judgement into a
test.

**Schema compatibility gates.** A registry that refuses a schema that would break existing readers
is a verifier for a decision you would otherwise only discover in production.

**Performance budgets in CI.** An assertion about latency turns a *non-functional requirement* (a
requirement about how the system behaves, like speed, rather than what it does) into a failing
build. Such requirements are the classic thing nobody can check.

**Architecture decision records with checkable claims.** An *ADR* is a short document recording an
architecture decision and why it was made. An ADR that states a constraint in a form a tool can
check is a specification. This is the conclusion from {{ch:aids-oversight}} about writing
conventions down so they can be run, applied to a codebase.

**The organisations getting the most from coding agents are the ones that did this.** The reason
can be measured; it is not about culture. They have moved several activities up the table in
{{sec:9-practical-example}}, for good, for every agent and every engineer.

### 7.6 What the CI pipeline becomes

Put this whole part together, and the pipeline stops being just a quality gate. It becomes the
agent's *environment*: the thing that supplies checking, localisation (finding where the problem
is) and recovery.

{{ch:aise-repo}} found reproducing a bug was the best way to locate it. {{ch:aise-swe-agents}}
found the test runner and the iteration loop each depend on the other. {{ch:aise-testing}} found
that the suite's independence decides what iterating even means. This chapter finds the automated
catch rate decides what needs a human.

All four say the same thing about where to invest: **the pipeline is the scaffold.** A team that
improves its CI is improving its agent. A team that adds an agent on top of a weak pipeline has
adopted the part that cannot work without the part it does not have.

### 7.7 What changes when the volume goes up

Every number in the first listing is a rate per change. So the policies that follow from it stay
the same as volume grows. The pipeline itself does not. It is worth saying plainly what breaks
first when a team goes from twenty pull requests a week to two hundred.

**Review capacity runs out before anything else.** It is the only fixed resource in the system. CI
grows if you pay more. Agents grow if you pay more. Reviewers do not. The gating table is a way of
sharing out that fixed resource. Its whole value is that it shares it out by consequence, not by
how fast changes arrive.

**CI cost becomes a real limit.** A suite that takes twenty minutes is fine at twenty changes a
week. At two hundred, with retries, it is four days of computing time. The temptation is to run
less of it. That lowers $a_i$ for every change type at once and moves everything up the gating
table, which is exactly the wrong direction. The right response is *test selection by change
impact*: running only the tests a change could affect. That is the structural analysis from
{{ch:aise-repo}}, used for a second purpose.

**Merge conflicts become a cost for the whole system.** Agents working in parallel on the same
repository make changes that pass one by one but clash when combined. This is the correlated-failure
pattern from {{ch:as-failures}}, now in a merge queue. Separate agents drawing on the same context
produce overlapping edits far more often than separate humans would.

**And the queue becomes a place where things wait.** The wall-clock argument from
{{ch:as-long-running}} applies. Say a change sits for a day while its reviewer works through a
backlog. That is a day of delay no token count records. And the branch gets more out of date the
longer it waits.

Put together, **a pipeline tuned for human volume gets worse in several separate ways at agent
volume**, and in each way the decline is not gradual. So measure the pipeline's own throughput
(changes per day) and latency (waiting time) as key numbers before you increase agent output. Do
not find the ceiling by hitting it.

## 8. Implementation

There are two listings. The first places gates in a delivery pipeline. The second ranks
activities by how automatable they are.

```python {tier=A name=gate-by-blast-radius-not-author}
"""Where the gate goes in a pipeline that automated changes flow through.

ch:ag-termination found that gating everything is close to gating nothing, and
ch:as-long-running found placement worth an eightfold review budget over frequency.
This listing applies both to a delivery pipeline, where the natural instinct is to
gate by AUTHOR -- humans merge freely, agents need approval -- and the measurements
say to gate by BLAST RADIUS instead (eq:gate-by-blast-radius-not-author).

A change flows: propose -> automated checks -> human review -> merge -> deploy. Each
stage can catch a defect, and each costs something. The catch rates differ by change
type, because a type checker has a lot to say about a refactor and nothing to say
about a config value.
"""
M = 50000               # changes per period, for the volume framing

# (change type, share of volume, defect rate, automated catch, review catch,
#  cost if it reaches production)
CHANGES = [
    ("docs and comments",   0.22, 0.04, 0.10, 0.55,    2.0),
    ("test-only",           0.14, 0.09, 0.72, 0.60,    5.0),
    ("dependency bump",     0.11, 0.16, 0.55, 0.35,  140.0),
    ("bug fix",             0.25, 0.14, 0.68, 0.62,   90.0),
    ("feature code",        0.19, 0.19, 0.61, 0.58,  120.0),
    ("config / infra",      0.06, 0.21, 0.24, 0.45, 900.0),
    ("schema migration",    0.03, 0.24, 0.31, 0.66, 3400.0),
]
REVIEW_MIN = 11.0       # analyst-minutes for a human review


def run(gated, attention=1.0):
    """`gated` is the set of change types a human reviews. Returns
    (expected cost per change, review minutes per change, escape rate).

    Computed exactly rather than sampled: the model is a product of
    independent probabilities, so simulation would only add noise to a
    quantity with a closed form -- and the noise swamps the small-volume
    types that turn out to matter most.
    """
    total_cost = 0.0
    minutes = 0.0
    escapes = 0.0
    for name, share, p_def, auto, rev, cost in CHANGES:
        p_escape = p_def * (1.0 - auto)
        if name in gated:
            minutes += share * REVIEW_MIN
            p_escape *= (1.0 - min(rev * attention, 1.0))
        escapes += share * p_escape
        total_cost += share * p_escape * cost
    return total_cost, minutes, escapes


ALL = {c[0] for c in CHANGES}

print(f"{M:,} changes through a pipeline. Each type has its own defect")
print("rate, its own automated catch rate, and its own cost if it escapes.")
print()
print(f"{'change type':>20}{'volume':>9}{'defects':>9}{'auto catch':>12}"
      f"{'escape cost':>13}")
print("-" * 63)
for name, share, p_def, auto, rev, cost in CHANGES:
    print(f"{name:>20}{share:>9.0%}{p_def:>9.0%}{auto:>12.0%}{cost:>13,.0f}")

print()
print()
print("Gating policies. 'Cost' is expected escape cost per change; 'minutes'")
print("is human review time per change.")
print()
print(f"{'policy':>34}{'cost/change':>13}{'minutes':>10}{'escapes':>10}")
print("-" * 67)
POLICIES = [
    ("gate nothing", set()),
    ("gate everything", ALL),
    ("gate by author (all agent changes)", ALL),
    ("gate the big diffs", {"feature code", "bug fix"}),
    ("gate by blast radius", {"schema migration", "config / infra",
                              "dependency bump"}),
]
tab = {}
for label, g in POLICIES:
    r = run(g)
    tab[label] = r
    print(f"{label:>34}{r[0]:>13.1f}{r[1]:>10.1f}{r[2]:>10.2%}")

print()
print()
print("Cost per review-minute spent, which is the comparison that matters when")
print("review capacity is the constraint.")
print()
none = tab["gate nothing"][0]
print(f"{'policy':>34}{'cost avoided':>14}{'minutes':>10}{'per minute':>12}")
print("-" * 70)
for label, g in POLICIES:
    r = tab[label]
    if r[1] <= 0:
        continue
    print(f"{label:>34}{none - r[0]:>14.1f}{r[1]:>10.1f}"
          f"{(none - r[0]) / r[1]:>12.2f}")

print()
print()
print("Every single-type gate, ranked. This is the table a team should build")
print("for its own pipeline.")
print()
print(f"{'gate only this type':>20}{'cost avoided':>14}{'minutes':>10}"
      f"{'per minute':>12}")
print("-" * 56)
single = {}
for name, share, p_def, auto, rev, cost in CHANGES:
    r = run({name})
    single[name] = ((none - r[0]), r[1], (none - r[0]) / max(r[1], 1e-9))
    print(f"{name:>20}{none - r[0]:>14.2f}{r[1]:>10.2f}"
          f"{(none - r[0]) / max(r[1], 1e-9):>12.2f}")

print()
print()
print("Note what does NOT predict the ranking.")
print()
order = sorted(single, key=lambda k: -single[k][2])
look = {c[0]: c for c in CHANGES}
print(f"{'rank':>6}{'type':>20}{'per minute':>12}{'volume':>9}{'defects':>9}"
      f"{'escape cost':>13}")
print("-" * 69)
for i, name in enumerate(order, 1):
    c = look[name]
    print(f"{i:>6}{name:>20}{single[name][2]:>12.2f}{c[1]:>9.0%}"
          f"{c[2]:>9.0%}{c[5]:>13,.0f}")

print()
print()
print("And what happens under ch:ag-termination's habituation, which is what")
print("gating everything actually produces at agent volumes.")
print()
print(f"{'attention':>11}{'gate everything':>18}{'gate by blast radius':>22}")
print("-" * 51)
hb = {}
for a in (1.0, 0.6, 0.3, 0.12):
    x = run(ALL, attention=a)[0]
    y = run({"schema migration", "config / infra", "dependency bump"},
            attention=min(a * 3.5, 1.0))[0]
    hb[a] = (x, y)
    print(f"{a:>11.0%}{x:>18.1f}{y:>22.1f}")

print(f"""
The policy table has the finding in two rows. Gating by AUTHOR -- every agent
change reviewed -- costs {tab['gate by author (all agent changes)'][1]:.1f} review
minutes per change and leaves {tab['gate by author (all agent changes)'][0]:.1f} of
expected escape cost. Gating by BLAST RADIUS costs
{tab['gate by blast radius'][1]:.1f} minutes and leaves
{tab['gate by blast radius'][0]:.1f}.

Roughly the same protection for about a fifth of the review time
(eq:gate-by-blast-radius-not-author), which is ch:as-long-running's
placement-beats-frequency result arriving in a delivery pipeline.

The per-minute table makes the ranking stark. A gate on schema migrations returns
{single['schema migration'][2]:.1f} units of avoided cost per review-minute; a gate
on documentation returns {single['docs and comments'][2]:.2f}. **A factor of
thousands separates the best gate from the worst**, and both are gates on changes an
agent might author.

The next table says what does not predict that ranking, and it is worth checking
against intuition.

Not VOLUME: documentation is {0.22:.0%} of changes and ranks last. Not DEFECT RATE:
feature code has a {0.19:.0%} rate and ranks third. Not who wrote it -- the model
does not contain an author variable at all.

What predicts it is **escape cost multiplied by what the automated checks do not
already catch.** Schema migrations are {0.03:.0%} of volume with a {0.31:.0%}
automated catch rate and a {3400:,} escape cost, and that product is the whole
ranking.

Which gives the practical instruction: **build this table for your own pipeline.**
It requires three numbers per change type -- how often they are wrong, what your CI
catches, what it costs when one escapes -- and the first two are recoverable from
history.

The last table is why the author-based policy is worse than it looks on paper.

At full attention, gating everything costs {hb[1.0][0]:.1f} against blast-radius
gating's {hb[1.0][1]:.1f} -- the broad policy is nominally better. At
{0.30:.0%} attention it is {hb[0.3][0]:.1f} against {hb[0.3][1]:.1f}.

**Gating everything consumes the attention that makes gating work.**
ch:ag-termination measured that curve directly; here it means a policy that looks
safer on a spreadsheet is worse in a pipeline that actually runs, because the
reviewers are seeing five times the volume and reading it five times less carefully.

The blast-radius policy is robust to habituation for a mechanical reason: its
reviewers see about {0.20:.0%} of the changes, so their attention holds where the
broad policy's does not. That is the argument for narrow gating stated as an
attention budget rather than as a preference.""")
```

The second listing asks which activities should be automated at all.

```python {tier=A name=automatability-is-verify-times-reverse}
"""Architecture, which is the least automatable activity in software and not
because it is the hardest.

ch:as-specialized found two properties deciding whether an agent can work in a
domain: whether it can CHECK its work, and whether it can UNDO a mistake. It found
them complementary -- fixing either alone bought almost nothing and fixing both
bought fifty-four points.

Software engineering activities differ enormously on both, and they differ TOGETHER.
Debugging has a failing test (verifiable) and version control (reversible).
Architecture has neither: no test tells you a service boundary is wrong, and by the
time you find out, three teams have built against it
(eq:automatability-is-verify-times-reverse).

This listing places the activities and prices automating each.
"""
# (activity, share of engineering effort, verifiability, reversibility,
#  cost of a wrong decision, how much cheaper an agent makes the attempt)
ACTIVITIES = [
    ("fix a reported bug",     0.19, 0.92, 0.95,    120.0, 0.45),
    ("write a test",           0.09, 0.70, 0.97,     40.0, 0.35),
    ("refactor a module",      0.11, 0.62, 0.90,    260.0, 0.50),
    ("implement a feature",    0.26, 0.58, 0.78,    380.0, 0.55),
    ("choose a dependency",    0.04, 0.31, 0.34,   2600.0, 0.70),
    ("design a data model",    0.06, 0.24, 0.19,   7000.0, 0.75),
    ("set a service boundary", 0.05, 0.12, 0.09,  21000.0, 0.80),
    ("everything else",        0.20, 0.55, 0.70,    200.0, 0.70),
]

P_AGENT_WRONG = 0.30    # an agent's decision is wrong this often
P_HUMAN_WRONG = 0.17


def expected(activity, who, guarded=False):
    """Expected cost of one decision. A wrong decision is caught by the
    verifier with probability `verifiability`; an uncaught wrong decision is
    undone with probability `reversibility`, at a fraction of its full cost."""
    name, share, ver, rev, cost, _ = activity
    p_wrong = P_AGENT_WRONG if who == "agent" else P_HUMAN_WRONG
    v = min(ver * 1.35, 0.97) if guarded else ver
    caught = p_wrong * v
    escaped = p_wrong * (1 - v)
    # Caught costs a retry; escaped costs the full amount, discounted by how
    # recoverable it is.
    return caught * cost * 0.12 + escaped * cost * (1 - rev * 0.85)


print("Software activities, by whether a mistake can be DETECTED and whether it")
print("can be UNDONE -- ch:as-specialized's two binding properties.")
print()
print(f"{'activity':>24}{'effort':>9}{'verifiable':>12}{'reversible':>12}"
      f"{'cost if wrong':>15}")
print("-" * 72)
for name, share, ver, rev, cost, _ in ACTIVITIES:
    print(f"{name:>24}{share:>9.0%}{ver:>12.0%}{rev:>12.0%}{cost:>15,.0f}")

print()
print()
print("The product of the two is what ch:as-specialized found decisive, and it")
print("orders the activities cleanly.")
print()
print(f"{'activity':>24}{'verify x reverse':>18}{'agent cost':>13}"
      f"{'human cost':>13}{'ratio':>8}")
print("-" * 76)
tab = {}
for a in ACTIVITIES:
    name = a[0]
    ag = expected(a, "agent")
    hu = expected(a, "human")
    tab[name] = (a[2] * a[3], ag, hu, ag / max(hu, 1e-9))
    print(f"{name:>24}{a[2] * a[3]:>18.3f}{ag:>13.1f}{hu:>13.1f}"
          f"{ag / max(hu, 1e-9):>8.2f}")

print()
print()
print("Net effect of automating each activity: the agent is cheaper to run and")
print("more often wrong, so the question is whether the saving covers the risk.")
print()
print(f"{'activity':>24}{'effort saved':>14}{'extra risk':>12}{'net':>10}"
      f"{'verdict':>12}")
print("-" * 72)
net = {}
HOURLY = 95.0
for a in ACTIVITIES:
    name, share, ver, rev, cost, cheaper = a
    # Effort saved, in the same units as risk, per decision.
    saved = cheaper * 4.0 * HOURLY / 10.0
    extra = expected(a, "agent") - expected(a, "human")
    net[name] = (saved, extra, saved - extra)
    print(f"{name:>24}{saved:>14.1f}{extra:>12.1f}{saved - extra:>10.1f}"
          f"{('automate' if saved > extra else 'do not'):>12}")

print()
print()
print("Ranked by net, against the two properties that produced it.")
print()
order = sorted(net, key=lambda k: -net[k][2])
look = {a[0]: a for a in ACTIVITIES}
print(f"{'rank':>6}{'activity':>24}{'net':>10}{'verifiable':>12}"
      f"{'reversible':>12}")
print("-" * 64)
for i, name in enumerate(order, 1):
    a = look[name]
    print(f"{i:>6}{name:>24}{net[name][2]:>10.1f}{a[2]:>12.0%}{a[3]:>12.0%}")

print()
print()
print("What a verifier would buy where one could be built -- ch:aids-stack's")
print("check-strong-build-weak rule, applied here.")
print()
print(f"{'activity':>24}{'as is':>10}{'with a verifier':>18}{'gain':>10}")
print("-" * 62)
gd = {}
for a in ACTIVITIES:
    name = a[0]
    base = expected(a, "agent")
    guard = expected(a, "agent", guarded=True)
    gd[name] = (base, guard, base - guard)
    print(f"{name:>24}{base:>10.1f}{guard:>18.1f}{base - guard:>10.1f}")

print()
print()
print("And the effort-weighted picture, which says how much of software")
print("engineering sits in each regime.")
print()
hi = sum(a[1] for a in ACTIVITIES if a[2] * a[3] >= 0.40)
mid = sum(a[1] for a in ACTIVITIES if 0.10 <= a[2] * a[3] < 0.40)
lo = sum(a[1] for a in ACTIVITIES if a[2] * a[3] < 0.10)
print(f"{'regime':>34}{'share of effort':>18}")
print("-" * 54)
print(f"{'verifiable and reversible':>34}{hi:>18.0%}")
print(f"{'partly one or the other':>34}{mid:>18.0%}")
print(f"{'neither':>34}{lo:>18.0%}")

print(f"""
The ranking table has a cliff in it rather than a slope, and that is the finding.

Implementing a feature nets {net['implement a feature'][2]:+.1f}; choosing a
dependency nets {net['choose a dependency'][2]:+.1f}; setting a service boundary
nets {net['set a service boundary'][2]:+.1f}. **The activities do not shade from
automatable to less automatable. They fall off a cliff**, and the cliff is exactly
where the verify-times-reverse product drops below about
{0.10:.2f} (eq:automatability-is-verify-times-reverse).

That product is ch:as-specialized's finding transplanted. There, fixing observation
alone bought {0.3:+.1f} points and fixing undo alone bought
{12.3:+.1f}, and fixing both bought {54.5:+.1f} -- the properties were
complementary, so a domain weak on both was catastrophically weak. Software
activities span that whole range internally.

Debugging sits at {look['fix a reported bug'][2]:.0%} verifiable and
{look['fix a reported bug'][3]:.0%} reversible: a failing test says whether you
succeeded and version control undoes the attempt. Setting a service boundary sits at
{look['set a service boundary'][2]:.0%} and {look['set a service boundary'][3]:.0%}:
no test says a boundary is wrong, and by the time anyone knows, three teams have
built against it.

**Architecture is the least automatable activity in software, and not because it is
the hardest.** It is because it combines the two properties an agent needs least of
and needs most.

The verifier table is ch:aids-stack's check-strong-build-weak rule, and it points
where that rule always points. A verifier is worth {gd['fix a reported bug'][2]:.1f}
on bug fixing, where one already exists, and {gd['set a service boundary'][2]:.1f} on
service boundaries, where none does.

Which is the constructive reading of this whole chapter, and it is more useful than
"do not automate architecture". **The reason architecture resists automation is a
missing verifier, and verifiers for architectural properties are buildable.** A
layering rule enforced by an import checker. A latency budget asserted in a
contract test. A schema compatibility check that fails a migration that breaks
readers. Each converts an unverifiable decision into a partly verifiable one, and
each is ordinary engineering.

That is also the answer to why some organisations get much more out of coding agents
than others, and it is not model access. **A codebase with executable architectural
constraints has moved several activities up this table**, permanently, for every
agent and every engineer.

The last table sizes the opportunity honestly. About {hi:.0%} of engineering effort
sits in the verifiable-and-reversible regime where agents work well,
{mid:.0%} partly, and {lo:.0%} in the regime where they do not.

So the effort-weighted picture is encouraging and the risk-weighted one is not: the
{lo:.0%} carries the decisions whose costs are measured in
{look['set a service boundary'][4] / look['fix a reported bug'][4]:.0f} times a bug
fix. **Automate the majority of the effort; keep the minority that carries the
consequences** -- which is ch:aids-oversight's divide-by-gradeability rule, arriving
independently in a second domain and with reversibility added as a second
criterion.""")
```

## 9. Practical Example

The first listing runs changes through a pipeline:

```
         change type   volume  defects  auto catch  escape cost
---------------------------------------------------------------
   docs and comments      22%       4%         10%             2
     dependency bump      11%      16%         55%           140
        feature code      19%      19%         61%           120
      config / infra       6%      21%         24%           900
    schema migration       3%      24%         31%         3,400
```

The policies:

```
                            policy  cost/change   minutes   escapes
-------------------------------------------------------------------
                      gate nothing         29.3       0.0     5.92%
gate by author (all agent changes)         12.3      11.0     2.72%
                gate the big diffs         27.7       4.8     4.41%
              gate by blast radius         13.9       2.2     4.88%
```

**Roughly the same protection for a fifth of the review time**
({{eq:gate-by-blast-radius-not-author}}).

Ranked per review-minute:

```
  rank                type  per minute   volume  defects  escape cost
---------------------------------------------------------------------
     1    schema migration       33.78       3%      24%        3,400
     2      config / infra        5.88       6%      21%          900
     3        feature code        0.47      19%      19%          120
     7   docs and comments        0.00      22%       4%            2
```

**Volume does not predict it.** Documentation is the biggest category and ranks last. Volume drops
out of the per-minute formula completely. What predicts the ranking is escape cost times what CI
misses.

And under realistic attention:

```
  attention   gate everything  gate by blast radius
---------------------------------------------------
       100%              12.3                  13.9
        30%              24.2                  13.9
        12%              27.3                  22.9
```

**Gating everything uses up the attention that makes gating work**
({{eq:narrow-gates-survive-habituation}}). The broad policy wins on paper and loses in a pipeline
that runs.

The second listing places the activities:

```
                activity   effort  verifiable  reversible  cost if wrong
------------------------------------------------------------------------
      fix a reported bug      19%         92%         95%             120
     implement a feature      26%         58%         78%             380
     choose a dependency       4%         31%         34%           2,600
  set a service boundary       5%         12%          9%          21,000
```

Ranked by the net benefit of automating them:

```
  rank                activity       net  verifiable  reversible
----------------------------------------------------------------
     2      fix a reported bug      15.1         92%         95%
     5     implement a feature      10.5         58%         78%
     6     choose a dependency    -151.8         31%         34%
     8  set a service boundary   -2227.5         12%          9%
```

**A cliff, not a slope** ({{eq:automatability-is-verify-times-reverse}}). The two properties are
multiplied together, so weakness on both is worse than the sum of the weaknesses.

**Architecture is the least automatable activity in software, and not because it is the hardest**
({{eq:architecture-lacks-both}}). A service boundary has no test that says it is wrong. By the time
anyone knows, three teams have built on top of it.

The constructive half:

```
                activity     as is   with a verifier      gain
--------------------------------------------------------------
      fix a reported bug       4.5               4.4       0.1
     implement a feature      24.1              19.0       5.0
  set a service boundary    5210.6            4998.0     212.6
```

**A verifier is worth most exactly where none exists** ({{eq:build-architectural-verifiers}}):
$212.6$ against $0.1$. That is more than two thousand times as much.

And how big each group is:

```
                            regime   share of effort
------------------------------------------------------
         verifiable and reversible               65%
           partly one or the other               24%
                           neither               11%
```

$65\%$ of the effort sits where agents work well. Only $11\%$ carries the decisions that cost $175$
times as much as a bug fix when they go wrong. In plain words: about two thirds of the work is safe
to hand over, and about one tenth holds most of the risk.

## 10. Production Considerations

Gate by blast radius, not by author. Set it up as path-based rules covering migration folders,
infrastructure definitions, lockfiles and public API surfaces. Then nobody has to judge each change.

Build the gating table for your own pipeline. You need the defect rate, the CI catch rate and the
escape cost for each change type. You can recover the first two from your history.

For the types that rank highest, raise the automated catch rate instead of reviewing them forever.
Examples: migration compatibility tests, config plan-and-diff, and comparing dependency trees.

Do not gate documentation or test-only changes. They are the biggest volume and the smallest
return.

Give automated changes a way back: a flag, a canary, or an automatic revert. That raises
reversibility after the merge, which is worth as much as checking before it.

Let architecture agents list options, work out consequences and check against written constraints.
Do not let them decide.

Build architectural verifiers: import checkers, contract tests, schema compatibility gates, and
performance budgets. They are worth most where nothing exists yet.

And treat the CI pipeline as the agent's scaffold, not as its examiner.

## 11. Common Mistakes

**Gating by author.** Five times the attention for similar protection.

**Gating by volume.** Volume drops out of the per-minute return completely.

**Gating everything.** It undermines itself, because it dilutes the attention that protects the
gates that matter.

**Reviewing a change type forever instead of raising its CI catch rate.**

**Deploying agent changes with no way to roll back.** Reversibility after the merge is half the
equation.

**Letting an architecture agent decide.** There is no checker and no undo.

**Adding an agent on top of a weak pipeline.** The pipeline is the scaffold.

## 12. Failure Modes

*Rubber-stamped merge queue.* A broad gate where reviewers have stopped looking closely. It produces
a paper trail and few catches.

*Migration shipped unreviewed.* The highest-cost category slips past a policy that judged changes by
how many lines they touched.

*Config defect in production.* $24\%$ automated catch and a $900$ escape cost. That is the
second-worst cell in the table.

*Architecture drift.* Boundaries slowly worn away by many automated changes, each reasonable on its
own, with nothing checking the constraint.

*Automated deploy that cannot be undone.* A change that looked correct, with no path back.

*Pipeline debt.* An agent does poorly. People blame the model, but the real cause is CI.

## 13. Alternatives

**Gate by change size.** Better than by author, worse than by blast radius.
{{sec:9-practical-example}} puts it at $21.2$ against $13.9$.

**Gate at random.** Review a random sample of everything. {{ch:aids-oversight}} showed this is a
weaker second check than a targeted full review.

**Progressive autonomy.** Start with everything gated. Then relax the gate for each change type as
its record of escapes builds up. This is the learn-as-you-go version of this chapter's table.

**Full autonomy with strong rollback.** Raise $\rho$ so far that escapes are cheap, and skip
review. This works for *stateless* services (ones that store no data of their own). It does not
work for migrations.

**Human-designed architecture, agent-built code.** This is the divide-by-gradeability idea from
{{ch:aids-oversight}}, applied to the one activity that fails both tests.

## 14. Evaluation

Measure how often defects escape, and what they cost, for each change type. You can recover both
from your incident history. Together they make up the gating table.

Measure your CI catch rate for each type by planting defects on purpose.

Measure reviewer catch rate against review volume. This shows you your own habituation curve.

Measure time-to-rollback. It is the reversibility term, and it decides what can be automated
safely.

Track breaches of architectural constraints that reached production. They are the failure no test
catches.

And measure the share of your effort in each group, so the sizing is yours and not this chapter's.

## 15. Advanced Concepts

**Learned gate placement.** Estimating escape cost for each change from past incidents, so the
gating table keeps itself up to date. {{maturity:EMERGING}}.

**Automatic blast-radius inference.** Working out what a change can affect using *static analysis*
(examining the code without running it), instead of path rules. This is the impact analysis from
{{ch:aise-repo}}, used for gating.

**Executable architecture decision records.** ADRs that carry constraints a machine can check.
{{sec:7-internal-mechanics}} argues this is the missing artefact. {{maturity:EMERGING}}.

**Verifiers for design properties.** Expressing coupling (how tangled parts are with each other),
cohesion (how well each part sticks to one job) and boundary stability as assertions, not reviews.
{{maturity:RESEARCH FRONTIER}}.

## 16. Connection to Previous Chapters

{{ch:ag-termination}}'s consequence gate and habituation result join here into a single policy. The
habituation term is what makes narrow gating better, not just cheaper.

{{ch:as-long-running}}'s placement-beats-frequency result shows up again in a merge queue, with the
same eightfold-budget shape.

{{ch:as-specialized}}'s two properties carry straight over and explain the cliff. They are
complementary, so weakness on both multiplies.

{{ch:aids-stack}}'s check-strong-build-weak rule points at architecture. That is where this
chapter's constructive advice comes from.

{{ch:aise-repo}}, {{ch:aise-swe-agents}} and {{ch:aise-testing}} all meet here: the pipeline is the
scaffold.

Next: {{ch:aise-autonomy}} closes the part. It asks what the measured evidence on productivity
actually supports.

## 17. Exercises

1. Build the gating table for your repository from its incident history. Compare it
   with your current policy.

2. Derive the result that volume cancels out from
   {{eq:gate-by-blast-radius-not-author}}. Check it against the ranking.

3. Add a migration compatibility test. Measure how far it moves that row.

4. Model progressive autonomy, where gates relax as escape records build up. How long
   until the policy settles on the best one?

5. Place your own activities on the verify-reverse plane. Find where your cliff is.

6. Build one architectural verifier. Estimate how much it moves things, in the
   second listing's terms.

## 18. Interview Questions

1. Which pull requests should need human review?

2. Why is gating every agent change worse than gating a fifth of them?

3. Documentation changes are your biggest category. Should you review them?

4. Why is architecture hard to automate?

5. You can build one verifier. Where should it go?

6. Your coding agent is doing poorly. What do you check before changing the model?

## 19. Research Questions

1. Can static analysis work out blast radius reliably enough to drive gating?

2. Can escape cost for each change type be estimated from incident data
   automatically?

3. What share of architectural constraints can be written as assertions a machine
   can check?

4. Does the verify-times-reverse cliff appear in other kinds of engineering?

5. How much of the difference in coding-agent results between organisations is
   explained by how mature their pipeline is?

## 20. Chapter Summary

The instinctive gating policy sorts changes by author, and that is the wrong thing to sort by.
Gating by **blast radius** gave a similar expected cost for about a fifth of the review time
({{eq:gate-by-blast-radius-not-author}}). The per-minute return has no volume term at all.
Documentation is $22\%$ of changes and ranks last. Schema migrations are $3\%$ and return $33.8$,
against documentation's $0.00$. What predicts the ranking is **escape cost times what CI does not
already catch.**

Broad gating also undermines itself. With full attention, it beats narrow gating. At the $30\%$
attention that agent volumes produce, it is $24.2$ against $13.9$
({{eq:narrow-gates-survive-habituation}}). **Gating everything uses up the attention that makes
gating work.**

On which activities to automate, the two properties from {{ch:as-specialized}} decide, and they
are multiplied together. Ranked by net benefit, the activities do not fade gently. **They fall off a
cliff** ({{eq:automatability-is-verify-times-reverse}}), from $+10.5$ for implementing a feature to
$-2227.5$ for setting a service boundary. Debugging is $92\%$ verifiable and $95\%$ reversible. A
service boundary is $12\%$ and $9\%$.

So **architecture is the least automatable activity in software, and not because it is the
hardest** ({{eq:architecture-lacks-both}}). No test says a boundary is wrong. By the time anyone
knows, three teams have built on top of it.

That is a situation, not a fixed fact, and situations can change. A verifier is worth $212.6$ on
service boundaries and $0.1$ on bug fixing. It is worth **most exactly where none exists**
({{eq:build-architectural-verifiers}}). Import checkers, contract tests, schema compatibility
gates, performance budgets: each one moves an activity up the table for good, for every agent and
every engineer. And each one is ordinary engineering.

Finally, $65\%$ of the effort sits where agents work well, and $11\%$ carries decisions that cost
$175$ times as much as a bug fix. **Automate most of the effort; keep the small part that carries
the consequences.** And treat the pipeline as the agent's scaffold, not its examiner. Every chapter
in this part has now arrived at that same point.

## 21. Further Reading

{{cite:wang2025solvedcorrectly}}: its divergence rate is the argument for the review gate this
chapter places. It is worth rereading with blast radius in mind.

{{cite:becker2025devproductivity}} on how results depend on the setting. Pipeline maturity may well
explain that. {{sec:19-research-questions}} raises this as an open question.

{{cite:chan2024mlebench}} on scaffolding mattering as much as the model. This chapter extends that:
the pipeline is the scaffold.

{{ch:ag-termination}} for the habituation curve that makes narrow gating better, and
{{ch:as-specialized}} for the two properties that produce the cliff.
