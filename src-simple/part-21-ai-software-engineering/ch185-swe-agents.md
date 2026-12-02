---
id: aise-swe-agents
number: 185
part: XXI
tier: full
status: draft
requires: [localisation-caps-the-rest, retry-needs-a-verifier,
           components-interact-superadditively, guards-cost-the-metric]
provides: [tests-are-a-partial-specification, honest-verifiers-lower-the-metric,
           inflation-scales-with-capability, scaffold-components-interact,
           scaffold-beats-model-improvement]
citations: [jimenez2023swebench, wang2025solvedcorrectly, chan2024mlebench,
            liang2025swebenchillusion, shinn2023reflexion]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Explain why passing a repository's test suite is evidence, not proof. The evidence is only
  as strong as the suite's *coverage* — the share of the code's intended behaviour that the
  tests actually check.
- Work out how much that gap *inflates* a reported resolution rate. (The *resolution rate* is
  the share of issues an agent is counted as having fixed.)
- Explain why the extra check that would remove the inflation makes the headline number go
  down.
- Show that the inflation grows in absolute terms as agents get better.
- *Ablate* a SWE agent's scaffold correctly. To ablate means to remove one part at a time and
  measure what you lose. The *scaffold* is all the machinery around the model.
- Say why a good scaffold is worth more than a large improvement in the model itself.

## 2. Why This Matters

Software engineering has the strongest *verifier* in this book. A verifier is anything that
checks whether an answer is right. Here it is the tests, and tests actually run.
{{cite:jimenez2023swebench}} built a benchmark that grades a *patch* (a proposed change to the
code) by running the repository's own test suite. That is why coding agents are further along
than agents in any other domain. It is also why this part of the book is the least sceptical.

This chapter measures where that verifier stops working.

{{cite:wang2025solvedcorrectly}} used *differential testing* on patches from three
state-of-the-art tools. Differential testing means running two versions of the code on the
same inputs and comparing what they do. They tested on SWE-bench Verified, a hand-checked set
of real software issues. Here is what they found:

- **$29.6\%$ of plausible patches behaving differently from the ground-truth human patch**.
  A *plausible* patch is one that passes the tests. The *ground-truth* patch is the fix the
  human maintainers really made.
- $28.6\%$ of those differing patches were confirmed incorrect when people inspected them.
- $7.8\%$ of patches were counted correct while *failing* the tests the developers had
  written.
- Reported resolution rates were inflated by about **$6.2$ percentage points**.

In plain words: about three in ten patches that "passed" did something different from the
real fix, and the headline scores were roughly six points too high.

The cause is not a bug in the grading. A test suite is a **partial specification**. A
*specification* is a full description of what the code should do. A test suite only pins down
the behaviour someone thought to write a test for. A patch that satisfies the tests may do
anything at all on the rest ({{eq:tests-are-a-partial-specification}}). Think of a driving
test that only checks parking: you can pass it and still be unable to drive on a motorway.
{{sec:9-practical-example}} reproduces $4.3$ points of inflation from its own, independent
assumptions.

Differential testing against the *reference* (the human fix) closes most of the gap. But it
has a property that explains why almost nobody uses it. **It lowers the reported number by
$2.8$ points while leaving the number of correct patches exactly where it was**
({{eq:honest-verifiers-lower-the-metric}}). You met the same thing in {{ch:aids-automl}}, as
the leakage guard. Now it has appeared twice, in two different settings. That is enough to
call it a general hazard.

There is also a result that matters for the next few years: **inflation grows with
capability** ({{eq:inflation-scales-with-capability}}). Suppose the plausible-patch rate rises
from $20\%$ to $85\%$. *Precision* — the share of passing patches that are really right —
stays near $85\%$. But the absolute inflation rises from $2.1$ to $9.2$ points. In plain
words: as agents improve, the share of bad patches stays the same, but the pile of bad
patches gets bigger.

The second listing turns to what makes these agents work at all. It reproduces
{{cite:chan2024mlebench}}'s result: **the scaffold is worth more than a large model
improvement.**

## 3. Prerequisites

{{ch:aise-repo}}'s {{eq:localisation-caps-the-rest}}. That chapter showed that finding the
right files (*localisation*) caps everything else. This chapter takes up what happens after
localisation succeeds.

{{ch:ag-recovery}}'s {{eq:retry-needs-a-verifier}}. It says retrying only helps when
something tells you whether the last try worked. That is why the agent loop works here and not
in {{ch:aids-agentic-eda}}.

{{ch:as-single-agent}}'s {{eq:components-interact-superadditively}} and
{{eq:ablate-not-add}}. These say that parts of an agent can boost each other, so you must
measure them by removing them from the full system. The scaffold ablation in this chapter
relies on that method.

{{ch:aids-automl}}'s {{eq:guards-cost-the-metric}}. That result showed an honest check making
the score look worse. This chapter's differential-testing result is the second case of it.

## 4. Intuitive Explanation

An agent is given an issue. It edits some files and runs the tests. They pass. The benchmark
records the issue as resolved.

Think about what has really been shown. The repository's tests encode the behaviour its
*maintainers* (the people who look after the project) thought to check. The patch satisfies
those checks. But there is every behaviour the suite does not exercise. In most codebases that
is most behaviours. On all of those, the patch is *unconstrained* — nothing stops it from
doing something wrong.

So "the tests pass" really means this: "the patch agrees with the specification, on the part
of the specification that was written down". That is real evidence. Its strength is
proportional to coverage. A suite that checks half the behaviour gives you about half the
assurance.

{{cite:wang2025solvedcorrectly}} measured the gap directly. They ran the agent's patch and the
human's patch side by side on generated inputs and compared what each one did. Nearly a third
of plausible patches behaved differently. Of those, roughly a third were outright wrong when
people inspected them. Some put in a similar-but-different fix. Some changed more than the
issue asked for.

That is the typical failure of this whole book, now arriving in the domain with the best
verifier. The patch is **plausible, well-formed, passes every check anyone runs, and
different from what was wanted.**

The fix exists, and it is exactly what that paper built: compare against a reference.
{{sec:9-practical-example}} shows it cutting the inflation by a lot.

The fix also has an awkward side effect. It removes patches that were being counted as
successes. So **it lowers your reported resolution rate while changing nothing about how many
patches are correct.** A benchmark that adopted it would score lower than one that did not. A
team that adopted it would appear to report a step backwards (a *regression*).

That is the same structure {{ch:aids-automl}} found with leakage guards. It has now turned up a
second time, independently, which suggests a general rule: **when the metric is produced by
the thing being measured, improving the measurement is penalised.** It is like a school that
marks its own exams. If it starts marking more strictly, its results drop, even though the
pupils learned exactly as much.

Next comes a result about the future rather than the present. As agents improve, the
proportion of passing patches that are wrong stays roughly constant. But the *number* of
patches grows. So a more capable agent produces more correct patches and more
plausible-but-wrong ones, in the same ratio. That means the total volume of subtly wrong code
entering repositories rises with capability — unless checking improves at the same pace.

The second half of the chapter is more encouraging.

A SWE agent (software-engineering agent) is a loop, and the loop has parts. It reproduces the
bug, finds the files, edits them, runs the tests, tries again based on the result, and undoes
(*reverts*) whatever made things worse. {{sec:9-practical-example}} ablates these parts. It
finds two of them worth about *nothing* on their own, yet eighteen points each when the
others are in place. The reason is simple. Running tests is useless if you cannot act on the
result. And trying again is useless if nothing tells you whether the last attempt worked.

Here is the danger. Picture a team building the agent step by step and measuring as it goes.
It adds the test runner and sees no benefit, so it removes it. In doing so it removes the
thing the next step — iteration — needed in order to matter.

And there is one comparison that should decide where you spend effort. A model $20\%$ better,
with no scaffold, reached $61.0\%$. The baseline model with a full scaffold reached
$91.0\%$. In plain words: building a better loop beat buying a better model, by a wide margin.

## 5. Formal Explanation

Now the same ideas with symbols. Most of the symbols below are probabilities, so each is a number between 0 and 1.

**Partial specification.** Let a patch be plausible with probability $\pi$ and
correct given plausible with probability $\rho$. A test suite covering a fraction
$\kappa$ of the intended behaviour catches an incorrect patch with probability
$\kappa$. In words: the suite catches a wrong patch only if the wrong part happens to fall
inside what the tests check. Then:

$$P_{\text{report}} = \pi\big(\rho + (1-\rho)(1-\kappa)\big), \qquad P_{\text{true}} = \pi\rho$$

$$\text{inflation} = \pi(1-\rho)(1-\kappa)$$ (eq:tests-are-a-partial-specification)

The first line says two things. The *reported* rate counts the right patches plus the wrong
ones that slipped through. The *true* rate counts only the right ones. The inflation is the
difference between them.

**Inflation is proportional to $(1-\kappa)$**, the uncovered share. It only disappears at
complete coverage, and no repository has that. The precision among passing patches is:

$$\text{prec} = \frac{\rho}{\rho + (1-\rho)(1-\kappa)}$$

This does not depend on $\pi$ — which is why the listing's precision column is flat. In plain
words: how often the agent produces a passing patch does not change what fraction of those
patches are right.

**Differential testing.** Add a check that compares behaviour against the reference patch.
Say it catches a fraction $\delta$ of the divergent survivors — the wrong patches that got past
the tests:

$$P_{\text{report}}' = \pi\big(\rho + (1-\rho)(1-\kappa)(1-\delta)\big), \qquad P_{\text{true}}' = \pi\rho$$

$$\frac{\partial P_{\text{report}}}{\partial \delta} < 0, \qquad \frac{\partial P_{\text{true}}}{\partial \delta} = 0$$ (eq:honest-verifiers-lower-the-metric)

The second line uses *partial derivatives*. The symbol ∂ asks "how does this change when I
nudge one thing?" So it reads: as you raise the catch rate, the reported number goes down,
and the true number does not change at all.

**The honest verifier moves the reported number down and the true number not at all.**
That is exactly the sign pattern of {{eq:guards-cost-the-metric}}.

**Scaling with capability.** Inflation is $\pi(1-\rho)(1-\kappa)$, and precision does not
depend on $\pi$. So:

$$\frac{\partial \,\text{inflation}}{\partial \pi} = (1-\rho)(1-\kappa) > 0, \qquad \frac{\partial\, \text{prec}}{\partial \pi} = 0$$ (eq:inflation-scales-with-capability)

The first part is positive: raise the plausible rate and inflation goes up. The second part is
zero: precision does not move.

**A more capable agent produces the same proportion, and a larger absolute number, of
plausible-but-wrong patches.** So the rate of subtly wrong code entering repositories rises
with agent capability, unless $\kappa$ or $\delta$ rises with it.

**Scaffold interaction.** Let the loop's components be a set $C$. Write $S(C)$ for the
resolution rate you get with those components. Two components $a, b$ are *mutually
contingent* when each one is a precondition for the other to have any effect:

$$S(\{a\}) - S(\varnothing) \approx 0, \quad S(\{b\}) - S(\varnothing) \approx 0, \quad S(\{a,b\}) - S(\varnothing) \gg 0$$ (eq:scaffold-components-interact)

Read it like this. Adding only one of them changes almost nothing (≈ 0). Adding both changes a
great deal (≫ 0 means "much bigger than zero").

Running tests and iterating are exactly this pair. A verifier with no loop produces a signal
that nobody acts on. A loop with no verifier is just {{eq:retry-needs-a-verifier}}'s
*resample* — another random try, no better informed than the first. So measuring each one on
its own gives zero, while measuring them together gives a large number. **Ablation from the
full system recovers the true contribution, while addition to the empty one does not.**

**Scaffold against model.** Write $\mu$ for model skill:

$$S(C_{\text{full}}, \mu) - S(\varnothing, \mu) \gg S(\varnothing, \mu') - S(\varnothing, \mu) \quad\text{for realistic } \mu' > \mu$$ (eq:scaffold-beats-model-improvement)

In words: going from no scaffold to a full scaffold gains far more than upgrading the model,
for any realistic upgrade. This is {{cite:chan2024mlebench}}'s finding. It holds because the
scaffold fixes failures that the model's skill on a single attempt does not touch. Those are:
not knowing where to look, not knowing whether the attempt worked, and not being able to undo
damage.

## 6. Mathematical Foundation

Three lessons come out of the maths.

**Precision does not depend on capability, but inflation does.** From
{{eq:inflation-scales-with-capability}}, the two most natural summary numbers move in
different ways. A team that reports precision sees no change as its agent improves. A
repository receiving the patches sees the absolute number of defects grow. **Which statistic
you report decides whether you notice.**

**The honest-verifier penalty is about the sign, not the size.**
{{eq:honest-verifiers-lower-the-metric}} says $\partial P_{\text{report}}/\partial
\delta < 0$ unconditionally — always, whatever the other values are. There is no coverage
level and no agent quality at which better checking raises the headline number. That is why
the bad incentive is built into the structure, rather than being a matter of degree.

**Mutual contingency makes one-at-a-time measurement return zero.**
{{eq:scaffold-components-interact}} is stronger than *superadditivity* (the idea that parts
together are worth more than the sum of their separate values). It says the separate
measurements are about *zero*, not merely too low. A component that measures zero does not
get kept. So the usual method does not just under-invest in these components. It deletes
them.

## 7. Internal Mechanics

### 7.1 The four ways a passing patch is wrong

```mermaid {#fig:patch-divergence caption="A patch that passes the suite. Only the first branch is what the benchmark records it as, and the suite cannot separate them."}
flowchart TD
    P[patch passes the suite] --> A{compared with the human patch}
    A -->|same behaviour| OK["correct"]
    A -->|different| D[divergent]
    D --> D1["similar but different implementation<br/>often fine"]
    D --> D2["broader change than asked<br/>new behaviour nobody wanted"]
    D --> D3["narrower fix<br/>handles the reported case only"]
    D --> D4["passes by coincidence<br/>the test did not exercise the bug"]
```

{{cite:wang2025solvedcorrectly}} reports $46.8\%$ of divergent patches as
similar-but-different implementations. They found $27.3\%$ making broader changes in behaviour
than the reference did. The first group is mostly harmless: different code, same effect. The
second group is the one that matters, because **a patch that does more than the issue asked
has changed behaviour nobody reviewed.**

That is {{ch:aise-generation}}'s *scope creep* — doing more than you were asked — but now
across a whole change.

### 7.2 Differential testing, concretely

The method {{cite:wang2025solvedcorrectly}} built is worth describing. Any team that has a
reference implementation can build it.

Take the function or module the patch touches. Generate inputs for it. You can do this by
*fuzzing* (feeding in lots of random inputs), by *property generation* (producing inputs that
follow stated rules), or by replaying real production traffic. Then run three versions: the
code before the patch, the agent's patch, and (during evaluation) the reference patch. Compare
the outputs.

If the agent's patch and the reference give different answers on any input, that is a warning
sign. There is an even stronger one. Suppose the agent's patch and the *pre-patch* version
differ on inputs that have nothing to do with the issue. Then the patch changed behaviour it
had no business changing.

That second check does not need a reference patch. So you can use it in production, not only
in evaluation. **A patch should change behaviour on the reported case and nowhere else, and
you can check that without knowing the right answer.** It is like a mechanic fixing your
brakes: you can check the radio still works without knowing anything about brakes.

It is the strongest checking technique in this part of the book, and almost nobody uses it.

### 7.3 Why the incentive runs the wrong way

{{eq:honest-verifiers-lower-the-metric}} has a consequence for organisations. Since this is the
second time it has appeared, it is worth spelling out.

A benchmark that adopted differential testing would report lower numbers than one that did
not. People would see it as harder, not as more accurate. A vendor that adopted it internally
would watch its resolution rate fall. A team that adopted it would report a regression to
management.

None of these people is behaving badly. The problem is the structure: **the measurement is
produced by the entity being measured**. So any improvement in measurement quality shows up as
a fall in performance.

The fixes are the ones that separate the two. Option one: report both numbers — the raw one
and the differentially verified one — so the improvement can be seen as an improvement. Option
two: have the checking done by someone who does not report the performance. That is
{{ch:aids-autonomous}}'s independence argument, applied to a whole organisation.

### 7.4 Building the scaffold in the right order

The build-up table in {{sec:9-practical-example}} gives an order. It is not the order teams
usually use.

**Reproduce first.** That means writing a failing test that shows the bug before proposing any
fix. {{ch:aise-repo}} found it the best way to localise. This chapter finds it worth $+11.8$
points even when added last, because it does two jobs: it finds the right place and it gives a
check.

**Then localisation**, because it caps everything else.

**Then the test runner and the iteration loop together.** Not separately. They are mutually
contingent, and measuring either one alone returns zero.

**Then revert.** It is worth $+4.5$ points, and it is the cheapest component here. Keeping a
clean working tree, so that a failed attempt does not spoil the next one, is ordinary version
control, not research.

This order avoids the failure the build-up table shows directly. Adding a test runner on its
own registers $-0.2$ points. A team that prunes based on that measurement removes the thing
iteration needs.

### 7.5 Iteration works here and nowhere else in this book

{{ch:aids-agentic-eda}} found that more exploration produced more noise.
{{ch:aids-automl}} found that more search produced over-optimistic results.
{{ch:ag-recovery}} found retrying worthless without a verifier.

Here, iteration takes resolution from $63.8\%$ to $74.8\%$. The whole difference comes from
one thing: the test suite tells the agent whether its last attempt worked.

**The agent loop is not a general technique that happens to work in software. It is a
technique that needs a verifier, used in the one domain that has one.**
{{cite:shinn2023reflexion}}'s *reflection* (the model reviewing its own attempts) has the same
precondition. That also explains why its gains vary so much from one setting to another.

This is the most useful idea to carry from this part into other domains. Before you deploy an
agent that tries again and again, ask: what tells it that an attempt failed? If the answer is
"the model's own judgement", then {{ch:aids-autonomous}}'s correlation result applies. The
model's checking shares the model's blind spots, and the loop is just a resample.

### 7.6 What the reported numbers mean after three corrections

Three corrections have now built up. Each one multiplies the last. It is worth applying them
to a reported figure step by step.

**Contamination.** *Contamination* means the model saw the benchmark repositories during
training. {{ch:aise-repo}} measured a $1.43\times$ localisation ratio when moving to an unseen
repository ({{cite:liang2025swebenchillusion}}). In plain words: results on familiar
repositories were 1.43 times as good as on new ones.

**Verification.** This chapter's inflation, about $6.2$ points on the reported rate
({{cite:wang2025solvedcorrectly}}).

**Coverage.** Whether the test suites of the graded repositories resemble yours in coverage.
That decides how much of the second correction applies to you.

A reported $65\%$ becomes roughly $59\%$ after the verification correction. It becomes roughly
$41\%$ after the contamination one. And that is before any adjustment for your repository being
less well tested than a popular open-source Python project.

That is not a debunking. Resolving $41\%$ of real issues on its own would have seemed
impossible back at {{cite:jimenez2023swebench}}'s $1.96\%$. The speed of progress really is
remarkable. The point is simply what number you should plan against.

### 7.7 What the benchmark cannot see at all

The three corrections in {{sec:7-internal-mechanics}} adjust a number that is being measured.
There is a further group of things the benchmark does not measure at all, in either direction.
They decide whether these systems are usable more than the resolution rate does.

**Whether the change is one a maintainer would accept.** A patch can be correct, pass
differential testing, and still be wrong for the project. It might duplicate a helper
function that already exists three modules away. It might use a pattern the codebase dropped
two years ago. It might add a new dependency. It might treat the symptom when the maintainers
wanted the cause fixed. None of that is about correctness, yet all of it decides whether the
patch is merged.

**What the change costs to review.** A small patch and a sprawling one can both be correct.
The first takes two minutes to review and the second takes forty. When agents produce patches
in large numbers, review time is the *binding resource* — the thing that runs out first.
{{ch:ag-termination}}'s *habituation* (people stop paying attention to things they see too
often) applies to a queue of pull requests just as it did everywhere else. A benchmark scores
both patches as one resolution.

**Whether the issue should have been fixed at all.** Some issues report behaviour that is
intended. Some are duplicates. Some describe a real problem whose right answer is a change to
the documentation, or marking a feature as *deprecated* (on its way out). An agent that
patches all of them scores well, but does harm on some of them. The judgement involved is
{{ch:aids-oversight}}'s ungradeable framing question in different clothes.

These all share a property that makes them invisible to the benchmark: **they are properties
of the change relative to a project's intentions, and a benchmark has no access to
intentions.** SWE-bench can compare against what the maintainer did. It cannot score the
difference between a patch that fits the codebase and one that merely works.

That points to the metric a team deploying an agent should really track. It comes from
ordinary process data, not from any benchmark: **the share of agent-written pull requests
merged without substantive revision** — that is, merged without real changes. This one number
captures correctness, fit, ease of review and whether the issue was worth fixing, all at once.
It is what the work is for. And it is the one measurement in this chapter that nobody has to
build a special tool for.

## 8. Implementation

There are two listings. The first measures the gap between passing and being correct. The
second ablates the scaffold.

```python {tier=A name=tests-are-a-partial-specification}
"""Passing the tests is not the same as fixing the bug.

Software engineering has the strongest verifier in this book: tests execute, and
cite:jimenez2023swebench grades a patch by running the repository's own suite. That
is a real verifier, which is why coding agents are further along than agents in any
other domain.

cite:wang2025solvedcorrectly measured where it stops. Applying differential testing
to patches from three state-of-the-art tools on SWE-bench Verified, they found 7.8%
of patches counted correct while FAILING the developer-written test suite, 29.6% of
plausible patches behaving differently from the ground-truth human patch, 28.6% of
those divergent patches confirmed incorrect by manual inspection, and reported
resolution rates inflated by about 6.2 percentage points.

The mechanism is that a test suite is a PARTIAL SPECIFICATION. Passing it is
evidence proportional to its coverage, and coverage is never complete
(eq:tests-are-a-partial-specification).
"""
import numpy as np

rng = np.random.default_rng(5077)

M = 80000
P_PATCH_PLAUSIBLE = 0.42    # the agent produces something that compiles and runs
COVERAGE = 0.71             # share of the intended behaviour the suite pins down
P_RIGHT_GIVEN_PLAUSIBLE = 0.63


def run(m=M, coverage=COVERAGE, p_plaus=P_PATCH_PLAUSIBLE,
        p_right=P_RIGHT_GIVEN_PLAUSIBLE, differential=0.0, extra_tests=0.0):
    """Returns (passes the suite, actually correct, precision among passing).

    `differential` is the share of divergent-but-passing patches caught by
    comparing behaviour against the reference patch. `extra_tests` raises
    coverage toward 1.
    """
    cov = coverage + (1.0 - coverage) * extra_tests
    plausible = rng.random(m) < p_plaus
    correct = plausible & (rng.random(m) < p_right)
    wrong = plausible & ~correct
    # A wrong patch fails the suite only where the suite covers the divergence.
    caught_by_tests = wrong & (rng.random(m) < cov)
    passes = plausible & ~caught_by_tests
    # Differential testing against the reference catches divergences the suite
    # does not cover.
    survivors = passes & ~correct
    caught_diff = survivors & (rng.random(m) < differential)
    passes = passes & ~caught_diff

    p = float(passes.mean())
    c = float((passes & correct).mean())
    return p, c, (c / p if p else 0.0)


print(f"{M:,} issues. The agent produces a plausible patch {P_PATCH_PLAUSIBLE:.0%}")
print(f"of the time; {P_RIGHT_GIVEN_PLAUSIBLE:.0%} of plausible patches are right.")
print(f"The repository's test suite pins down {COVERAGE:.0%} of the intended")
print("behaviour.")
print()
print(f"{'':>34}{'share of issues':>17}")
print("-" * 53)
p, c, prec = run()
print(f"{'reported resolved (tests pass)':>34}{p:>17.1%}")
print(f"{'actually correct':>34}{c:>17.1%}")
print(f"{'inflation':>34}{p - c:>17.1%}")
print()
print(f"   Of patches that pass, {1 - prec:.1%} are wrong.")

print()
print()
print("Test coverage is what decides it, because the suite is the specification")
print("and an uncovered behaviour is unspecified.")
print()
print(f"{'coverage':>10}{'reported':>11}{'correct':>10}{'inflation':>12}"
      f"{'precision':>11}")
print("-" * 54)
cv = {}
for k in (0.40, 0.55, 0.71, 0.88, 0.98):
    r = run(coverage=k)
    cv[k] = r
    print(f"{k:>10.0%}{r[0]:>11.1%}{r[1]:>10.1%}{r[0] - r[1]:>12.1%}"
          f"{r[2]:>11.1%}")

print()
print()
print("Differential testing against the reference patch -- run both, compare")
print("behaviour on generated inputs -- catches divergences the suite misses.")
print()
print(f"{'differential catch':>20}{'reported':>11}{'correct':>10}"
      f"{'inflation':>12}{'precision':>11}")
print("-" * 64)
df = {}
for d in (0.0, 0.3, 0.6, 0.85):
    r = run(differential=d)
    df[d] = r
    print(f"{d:>20.0%}{r[0]:>11.1%}{r[1]:>10.1%}{r[0] - r[1]:>12.1%}"
          f"{r[2]:>11.1%}")

print()
print()
print("Which is worth more: more tests, or differential testing against the")
print("reference? Both attack the same gap from different sides.")
print()
print(f"{'intervention':>34}{'reported':>11}{'correct':>10}{'inflation':>12}")
print("-" * 67)
iv = {}
for label, kw in (("as is", {}),
                  ("coverage 71% -> 88%", {"extra_tests": 0.59}),
                  ("differential testing at 60%", {"differential": 0.60}),
                  ("both", {"extra_tests": 0.59, "differential": 0.60})):
    r = run(**kw)
    iv[label] = r
    print(f"{label:>34}{r[0]:>11.1%}{r[1]:>10.1%}{r[0] - r[1]:>12.1%}")

print()
print()
print("Note what differential testing does to the REPORTED number, which is")
print("why it is not adopted.")
print()
print(f"{'':>34}{'reported':>11}{'correct':>10}")
print("-" * 55)
print(f"{'without differential testing':>34}{iv['as is'][0]:>11.1%}"
      f"{iv['as is'][1]:>10.1%}")
print(f"{'with it':>34}{iv['differential testing at 60%'][0]:>11.1%}"
      f"{iv['differential testing at 60%'][1]:>10.1%}")
print()
print(f"   Reported falls {(iv['as is'][0] - iv['differential testing at 60%'][0]) * 100:.1f} points.")
print(f"   Correct is unchanged at {iv['as is'][1]:.1%} -- it was always that.")

print()
print()
print("And how the gap scales with how much the agent attempts. A tool that")
print("produces more plausible patches produces more passing-but-wrong ones.")
print()
print(f"{'plausible patch rate':>22}{'reported':>11}{'correct':>10}"
      f"{'inflation':>12}{'precision':>11}")
print("-" * 66)
pl = {}
for pp in (0.20, 0.42, 0.65, 0.85):
    r = run(p_plaus=pp)
    pl[pp] = r
    print(f"{pp:>22.0%}{r[0]:>11.1%}{r[1]:>10.1%}{r[0] - r[1]:>12.1%}"
          f"{r[2]:>11.1%}")

print(f"""
The first block is the shape of the problem. The pipeline reports {p:.1%} resolved
and {c:.1%} are correct, so **{1 - prec:.1%} of the patches that pass the tests are
wrong**.

cite:wang2025solvedcorrectly measured the real version of this on SWE-bench
Verified: 29.6% of plausible patches behaved differently from the ground-truth human
patch, 28.6% of those were confirmed incorrect on inspection, and reported resolution
rates were inflated by about 6.2 percentage points. This listing produces
{(p - c) * 100:.1f} points of inflation from an independent set of assumptions, which is the
same phenomenon at the same order.

The coverage table says why it happens, and it is not a defect in the grading. A
test suite is a **partial specification**: it pins down the behaviour someone thought
to write a test for, and a patch that satisfies it may do anything at all on the
rest. At {0.40:.0%} coverage the inflation is {cv[0.40][0] - cv[0.40][1]:.1%}; at
{0.98:.0%} it is {cv[0.98][0] - cv[0.98][1]:.1%}
(eq:tests-are-a-partial-specification).

**Passing a test suite is evidence proportional to its coverage**, and every
statement about coding agents' capability inherits whatever coverage the graded
repositories happened to have.

The differential-testing table is the fix, and it works: comparing the agent's patch
against the reference patch on generated inputs -- which is what
cite:wang2025solvedcorrectly's PatchDiff does -- takes inflation from
{df[0.0][0] - df[0.0][1]:.1%} to {df[0.85][0] - df[0.85][1]:.1%} and precision from
{df[0.0][2]:.1%} to {df[0.85][2]:.1%}.

Then the table that explains why it is not standard.

Adding differential testing takes the REPORTED number from {iv['as is'][0]:.1%} to
{iv['differential testing at 60%'][0]:.1%} -- a fall of
{(iv['as is'][0] - iv['differential testing at 60%'][0]) * 100:.1f} points -- while
the number of actually-correct patches does not move. It was always
{iv['as is'][1]:.1%}.

**A better verifier makes your headline worse and your knowledge better**, which is
exactly ch:aids-automl's leakage guard in a new setting. Any team or benchmark
reporting resolution rate is measured against the honest measurement, and the
incentive points away from it.

That is the second independent arrival of this structure in this book, and it is
worth naming as a general hazard: **whenever the metric is produced by the thing
being measured, improving the measurement is penalised.**

The last table is the one to carry forward. As the plausible-patch rate rises from
{0.20:.0%} to {0.85:.0%} -- which is what a better agent looks like -- inflation
rises from {pl[0.20][0] - pl[0.20][1]:.1%} to {pl[0.85][0] - pl[0.85][1]:.1%}
while precision stays flat at about {pl[0.85][2]:.0%}.

**A better agent produces more passing-but-wrong patches in absolute terms.** The
proportion holds and the volume grows, so the amount of plausible-wrong code entering
repositories scales with capability rather than shrinking with it -- unless coverage
or differential testing scales too.""")
```

The second listing asks what the loop around the model is worth.

```python {tier=A name=scaffold-components-interact}
"""The scaffold, which cite:chan2024mlebench found mattered as much as the model.

A SWE agent is a loop around a model, and the loop has parts:

  reproduce   build a failing test before proposing anything
  localise    ch:aise-repo's problem: find the files
  edit        apply a change
  run tests   the verifier, which this domain actually has
  iterate     use the test output to try again
  revert      undo an edit that made things worse

This listing ablates them. The structure is ch:as-single-agent's: components that
each remove a blocker on the others compose superadditively, so measuring them one
at a time understates every one (eq:scaffold-components-interact).

It also measures the thing the loop is for. ch:ag-recovery found retry worthless
without a verifier and valuable with one; a test suite is the verifier, which is why
iteration works here and not in ch:aids-agentic-eda.
"""
import numpy as np

rng = np.random.default_rng(5113)

M = 40000
MAX_ITERS = 6

# Each component's effect, and what it is contingent on.
BASE_LOCALISE = 0.53
BASE_EDIT = 0.80


def run(components, m=M, max_iters=MAX_ITERS, model_skill=1.0):
    """`components` is a set drawn from
    {reproduce, localise, tests, iterate, revert}. Returns
    (resolved, mean iterations used)."""
    have = set(components)

    # Reproduction localises by execution (ch:aise-repo) and supplies a signal.
    loc = BASE_LOCALISE
    if "localise" in have:
        loc = 0.79
    if "reproduce" in have:
        loc = max(loc, 0.91)
    loc = min(loc * model_skill, 0.99)

    located = rng.random(m) < loc
    resolved = np.zeros(m, dtype=bool)
    iters = np.zeros(m, dtype=np.int64)
    damaged = np.zeros(m, dtype=bool)

    n_iter = max_iters if "iterate" in have else 1
    for t in range(n_iter):
        live = located & ~resolved & ~damaged
        idx = np.flatnonzero(live)
        if not len(idx):
            break
        iters[idx] += 1
        # An edit attempt succeeds at the model's rate.
        good = rng.random(len(idx)) < min(BASE_EDIT * model_skill, 0.99)
        if "tests" in have:
            # The suite tells the agent whether the edit worked, which is what
            # makes the next iteration informed rather than a resample.
            resolved[idx[good]] = True
            bad = idx[~good]
            if "revert" not in have:
                # Without revert, a bad edit sometimes leaves the tree worse.
                damaged[bad[rng.random(len(bad)) < 0.22]] = True
        else:
            # No verifier: the agent cannot tell, so it stops after one attempt
            # and ships whatever it produced.
            resolved[idx[good]] = True
            break
    return float(resolved.mean()), float(iters.mean())


ALL = {"reproduce", "localise", "tests", "iterate", "revert"}

print(f"{M:,} issues. Ablating a SWE agent's scaffold, one component at a time.")
print()
print(f"{'scaffold':>34}{'resolved':>11}{'iterations':>13}")
print("-" * 58)
full = run(ALL)
none = run(set())
print(f"{'nothing (single-shot edit)':>34}{none[0]:>11.1%}{none[1]:>13.2f}")
print(f"{'everything':>34}{full[0]:>11.1%}{full[1]:>13.2f}")

print()
print()
print("Each component ADDED to nothing, and REMOVED from everything -- which")
print("ch:as-single-agent showed give very different numbers.")
print()
print(f"{'component':>14}{'added to nothing':>19}{'removed from all':>19}"
      f"{'ratio':>9}")
print("-" * 61)
ab = {}
for c in sorted(ALL):
    added = run({c})[0] - none[0]
    removed = full[0] - run(ALL - {c})[0]
    ab[c] = (added, removed)
    cell = "--" if added <= 0.005 else f"{removed / added:.1f}"
    print(f"{c:>14}{added:>+19.1%}{removed:>+19.1%}{cell:>9}")

print()
print()
print("Building the scaffold up, in the order a team usually builds it.")
print()
print(f"{'scaffold':>44}{'resolved':>11}{'gain':>9}")
print("-" * 64)
ORDER = ["localise", "tests", "iterate", "revert", "reproduce"]
bu = {}
have = set()
prev = none[0]
for c in ORDER:
    have.add(c)
    v = run(set(have))[0]
    bu[c] = (v, v - prev)
    print(f"{('+ ' + c + '  (' + ', '.join(sorted(have)) + ')'):>44}"
          f"{v:>11.1%}{v - prev:>+9.1%}")
    prev = v

print()
print()
print("Iteration is worth nothing without the verifier, which is")
print("ch:ag-recovery's result in the one domain that has a real one.")
print()
print(f"{'configuration':>34}{'resolved':>11}{'iterations':>13}")
print("-" * 58)
it = {}
for label, comp in (("iterate, no tests", {"localise", "iterate"}),
                    ("tests, no iterate", {"localise", "tests"}),
                    ("both", {"localise", "tests", "iterate"})):
    r = run(comp)
    it[label] = r
    print(f"{label:>34}{r[0]:>11.1%}{r[1]:>13.2f}")

print()
print()
print("And scaffold against model. cite:chan2024mlebench found scaffolding")
print("mattering as much as the model; this is that comparison.")
print()
print(f"{'model skill':>13}{'no scaffold':>14}{'full scaffold':>16}{'gap':>9}")
print("-" * 52)
ms = {}
for k in (0.85, 1.00, 1.10, 1.20):
    a = run(set(), model_skill=k)[0]
    b = run(ALL, model_skill=k)[0]
    ms[k] = (a, b)
    print(f"{k:>13.2f}{a:>14.1%}{b:>16.1%}{b - a:>+9.1%}")
print()
print(f"   A {0.20:.0%} better model with no scaffold: {ms[1.20][0]:.1%}")
print(f"   The baseline model with a full scaffold:  {ms[1.00][1]:.1%}")

print(f"""
The ablation table is ch:as-single-agent's methodology result at its most extreme.

Adding TESTS to a bare agent is worth {ab['tests'][0]:+.1%} -- nothing, and
fractionally negative. Removing tests from a full scaffold costs
{ab['tests'][1]:+.1%}. Adding ITERATION alone is worth {ab['iterate'][0]:+.1%};
removing it costs {ab['iterate'][1]:+.1%}.

**Two of the five components are worth approximately zero on their own and eighteen
points each in place** (eq:scaffold-components-interact). The reason is
straightforward once stated: running tests is only useful if you can act on the
result, and iterating is only useful if something tells you whether the last attempt
worked. Each is the other's precondition.

The build-up table shows what that does to a team building this incrementally. The
second row -- adding a test runner -- registers {bu['tests'][1]:+.1%}. A team
measuring as it goes would conclude the test runner does not help and remove it,
which removes the precondition for the iteration that would have been worth
{bu['iterate'][1]:+.1%}.

**Measure by ablation from the full system, not by addition to a bare one**, or you
will delete the components that were about to matter.

The iteration table isolates the dependency. Iterating without tests gives
{it['iterate, no tests'][0]:.1%}; tests without iterating gives
{it['tests, no iterate'][0]:.1%}; both gives {it['both'][0]:.1%}.

That is ch:ag-recovery's finding -- retry needs something to retry AGAINST -- in the
one domain that has a real verifier. Software engineering is where the agent loop
works, and it works for exactly this reason: **a test suite converts a retry from a
resample into a correction.** ch:aids-agentic-eda's exploration had no such thing,
which is why more attempts there produced more noise.

The last table is cite:chan2024mlebench's finding reproduced. A model
{0.20:.0%} better with no scaffold reaches {ms[1.20][0]:.1%}. The baseline model with
a full scaffold reaches {ms[1.00][1]:.1%}.

**The scaffold is worth more than a large model improvement**, and it is available
now, to a team, without waiting for anyone. That is the most actionable finding in
this chapter and it is consistent across the model-skill column: the gap between
scaffolded and unscaffolded stays around {ms[1.00][1] - ms[1.00][0]:.0%} points at
every skill level tested.

Note the high-skill rows are clipped by the model's ceiling and should be read as
"at least", not as a plateau.

The practical ordering, from the build-up table: **reproduce, localise, run tests,
iterate on the results, and revert what makes things worse.** Reproduction is worth
{bu['reproduce'][1]:+.1%} even added last, because it is doing two jobs --
localisation and verification -- which is why ch:aise-repo recommended it first.""")
```

## 9. Practical Example

The first listing simulates issues where the agent produces a plausible patch $42\%$ of the
time. Of those plausible patches, $63\%$ are right. The test suite covers $71\%$ of the
intended behaviour:

```
                                   share of issues
-----------------------------------------------------
    reported resolved (tests pass)            31.0%
                 actually correct            26.7%
                        inflation             4.3%
```

**$14\%$ of the patches that pass the tests are wrong.** The inflation of $4.3$ points
reproduces {{cite:wang2025solvedcorrectly}}'s $6.2$ at the same order of size, from
independent assumptions. In plain words: about one passing patch in seven is wrong, and the
simulation and the real study agree on the rough size of the problem.

Coverage decides it:

```
  coverage   reported   correct   inflation  precision
------------------------------------------------------
       40%      36.0%     26.6%        9.3%      74.1%
       71%      31.0%     26.5%        4.5%      85.5%
       98%      26.7%     26.4%        0.3%      98.8%
```

As coverage rises from 40% to 98%, the inflation shrinks from 9.3 points to almost nothing.
**Passing a suite is evidence proportional to its coverage**
({{eq:tests-are-a-partial-specification}}).

Differential testing:

```
  differential catch   reported   correct   inflation  precision
----------------------------------------------------------------
                  0%      31.0%     26.7%        4.3%      86.0%
                 60%      28.1%     26.3%        1.8%      93.7%
                 85%      27.1%     26.5%        0.7%      97.5%
```

The more divergent patches the comparison catches, the smaller the inflation and the higher
the precision.

And why it is not adopted:

```
                                     reported   correct
-------------------------------------------------------
      without differential testing      31.0%     26.5%
                           with it      28.2%     26.3%
```

**The reported number falls $2.8$ points and the correct number does not move**
({{eq:honest-verifiers-lower-the-metric}}) — it was always $26.5\%$. The check did not break
anything. It only stopped counting broken patches as fixes.

And the trajectory as agents improve:

```
  plausible patch rate   reported   correct   inflation  precision
------------------------------------------------------------------
                   20%      14.8%     12.6%        2.1%      85.6%
                   85%      62.9%     53.7%        9.2%      85.3%
```

**Precision is flat and absolute inflation grows**
({{eq:inflation-scales-with-capability}}). Better agents produce more plausible-but-wrong
patches, not fewer.

The second listing ablates the scaffold:

```
                          scaffold   resolved   iterations
----------------------------------------------------------
        nothing (single-shot edit)      42.4%         0.53
                        everything      91.1%         1.13
```

With nothing around it, the model resolves 42.4% of issues. With the full scaffold, it
resolves 91.1%.

```
     component   added to nothing   removed from all    ratio
-------------------------------------------------------------
       iterate              +0.1%             +18.3%       --
      localise             +20.6%              +0.0%      0.0
     reproduce             +30.5%             +12.4%      0.4
        revert              +0.3%              +5.2%       --
         tests              -0.2%             +18.6%       --
```

The "added to nothing" column measures each part on its own. The "removed from all" column
measures what you lose when you take it out of the full system. **Tests and iteration are
worth approximately zero alone and eighteen points each in place**
({{eq:scaffold-components-interact}}). Each is the other's precondition.

That is a trap for a team building step by step:

```
                      + localise      63.1%   +20.7%
                  + tests              62.9%    -0.2%
       + iterate                       74.7%   +11.8%
+ revert                               79.1%    +4.5%
+ reproduce                            90.9%   +11.8%
```

A team measuring as it builds sees the test runner register $-0.2$ points and removes it. In
doing so it deletes the precondition for the $+11.8$ that was about to come next.

Iteration's dependency, on its own:

```
                     configuration   resolved   iterations
----------------------------------------------------------
                 iterate, no tests      63.6%         0.79
                 tests, no iterate      63.8%         0.79
                              both      74.8%         0.93
```

Iterating without tests gives 63.6%, and tests without iterating gives 63.8%. Together they reach
74.8%. This is {{ch:ag-recovery}}'s result in the one domain with a real verifier: **a test
suite turns a retry from a resample into a correction.**

And scaffold against model:

```
  model skill   no scaffold   full scaffold      gap
----------------------------------------------------
         1.00         42.3%           91.0%   +48.7%
         1.20         61.0%           99.0%   +38.0%
```

A model $20\%$ better with no scaffold reaches $61.0\%$. The baseline model with a full
scaffold reaches $91.0\%$ ({{eq:scaffold-beats-model-improvement}}). That is
{{cite:chan2024mlebench}}'s finding, and the scaffold is something you can build now.

## 10. Production Considerations

Do not treat "the tests passed" as "the issue is fixed". It is evidence, and its strength is
proportional to coverage.

Use differential testing against the pre-patch version. A patch should change behaviour on the
reported case and nowhere else. This form needs no reference patch, so you can run it in
production.

Report the raw and the verified numbers separately. Then better checking reads as an
improvement, not a regression.

Track absolute inflation, not precision. Precision stays flat as agents improve. The volume of
defects does not.

Build the scaffold in this order: reproduce, localise, tests and iteration *together*, then
revert.

When you measure components, ablate from the full system. Adding them one at a time returns
zero for the mutually contingent ones, and they will get deleted.

Before you deploy an iterative agent in any domain, ask what tells it an attempt failed. If the
answer is the model's own judgement, the loop is just a resample.

And apply the contamination and verification corrections before you plan against a reported
resolution rate.

## 11. Common Mistakes

**Reading a resolution rate as a correctness rate.** About $14\%$ of passing patches are
wrong.

**Assuming better agents produce less bad code.** Precision stays flat, and the volume grows.

**Skipping differential testing because the numbers would fall.** The number of correct
patches was always the same.

**Measuring scaffold components by adding them one at a time.** Two of the five return zero.

**Deleting the test runner because it registered nothing.** Iteration depends on it.

**Using iteration without a verifier.** It is a resample, and this book has measured that three
times.

**Accepting patches that change behaviour beyond the issue.** $27.3\%$ of divergent patches do
exactly that.

## 12. Failure Modes

*Passing-but-wrong patch.* The typical failure: plausible, tested, merged, and different from
what was wanted.

*Silent scope expansion.* A patch that fixes the issue and also changes something else that
nobody reviewed.

*Coincidental pass.* A test that never exercised the bug, satisfied by a patch that never fixed
it. This links to {{cite:wang2025solvedcorrectly}}'s $7.8\%$ of patches counted correct while
failing the developers' own tests.

*Scaffold pruning.* A mutually contingent component removed because of a one-at-a-time
measurement.

*Uninformed iteration.* A loop with no verifier, wasting budget on resamples.

*Corrected-number shock.* A system that performs at the reported rate on its benchmark, and
well below it on an unfamiliar, less-tested repository.

## 13. Alternatives

**Property-based testing of the patched module.** You state rules the code must always obey,
and a tool generates many inputs to check them. This produces the inputs differential testing
needs, and it catches over-broad changes without a reference.

**Requiring a failing test with every patch.** This makes reproduction compulsory and supplies
coverage the suite was missing. The cost is that the agent has to write tests itself. That is
{{ch:aise-testing}}'s subject, along with its problem: the tests and the code come from the
same model, so their mistakes are correlated.

**Human review of the diff.** It works, but at agent volumes it suffers from
{{ch:ag-termination}}'s habituation.

**Restricting agents to well-tested modules.** This directly raises $\kappa$ for the code they
touch. It is the cheapest structural change available.

**Shadow deployment.** Run the patched and unpatched versions side by side on real traffic and
compare. It is the strongest check and the slowest.

## 14. Evaluation

Measure your inflation directly. Take a sample of patches that passed, review them properly,
and count how many were really right. That is the number this chapter is about, and nobody has
it for their own system.

Measure your repositories' coverage. It is the setting that decides how much of the published
inflation applies to you.

Report the resolution rate next to a differentially verified rate.

Measure changes in behaviour outside the issue's scope. That is the strongest signal you have,
and it needs no reference.

Ablate the scaffold from the full system, never by adding parts one at a time.

And measure the absolute volume of defects as your agent improves, because precision will not
move.

## 15. Advanced Concepts

**Reference-free differential testing.** Compare against the pre-patch version on inputs
outside the issue's scope. You can do this in production, and it detects the most damaging
kind of divergence. {{maturity:EMERGING}}.

**Coverage-aware confidence.** Report how confident you are in a patch based on the coverage of
the code it touched. A patch in untested code is then flagged as weakly checked. This is
simple to do, and nobody has done it yet.

**Automatic scope checking.** Deciding, by machine, whether a patch's change in behaviour goes
beyond what the issue asked for.

**Contamination-free evaluation.** Using repositories created after the model's training data
was collected (its *training cutoff*). This is the only honest way to measure the trend in
{{eq:inflation-scales-with-capability}}. {{maturity:RESEARCH FRONTIER}}.

## 16. Connection to Previous Chapters

{{ch:as-specialized}}'s verifier ceiling — the idea that an agent can only be as good as its
checker — is this chapter's subject in its best case. Here is the strongest verifier in the
book, and still a measurable gap where it stops.

{{ch:aids-automl}}'s leakage guard comes back exactly: an honest verifier that lowers the
reported number. A second case makes it a general hazard, not a one-off quirk.

{{ch:as-single-agent}}'s ablation method is not just better here but necessary. Two
components measure zero when you add them one at a time.

{{ch:ag-recovery}}'s retry precondition explains why the agent loop works in this domain and
produced noise in {{ch:aids-agentic-eda}}.

{{ch:aise-repo}}'s result on reproduction is confirmed from a second direction: it is worth
$+11.8$ points even when added last.

Ahead: {{ch:aise-testing}} looks at generating the tests themselves. There, the verifier and
the thing being verified come from the same model.

## 17. Exercises

1. Derive why precision does not depend on $\pi$ in
   {{eq:tests-are-a-partial-specification}}. Check it against the last table.

2. Build reference-free differential testing for a real patch. Compare behaviour before and
   after the patch on inputs unrelated to the issue.

3. Measure coverage for the modules your agent touches most often. Use it to compute your own
   estimate of inflation.

4. Ablate a real SWE agent's scaffold, starting from the full configuration. Compare the
   results with one-at-a-time measurements.

5. Model a scaffold component that depends on two others. Find which measurement recovers its
   value.

6. Apply all three corrections to a resolution rate someone currently reports. State the number
   you would plan against.

## 18. Interview Questions

1. An agent resolves $65\%$ of SWE-bench Verified. What has actually been shown?

2. Why does adding differential testing look like a regression?

3. Your agent got better, but your defect rate did not fall. Why?

4. You add a test runner to your agent and resolution does not improve. Do you keep it?

5. Why does iteration work for coding agents but not for exploratory data analysis?

6. Would you spend on a better model or a better scaffold?

## 19. Research Questions

1. How much divergence does reference-free differential testing catch, compared with
   reference-based testing?

2. Can a patch's change in behaviour outside the issue's scope be bounded automatically?

3. What is the inflation on repositories with the coverage typical of private codebases,
   rather than popular open-source ones?

4. Does the pattern of flat precision and growing volume hold in real data as agents improve?

5. How many scaffold components are mutually contingent? Does the count grow as scaffolds get
   more complex?

## 20. Chapter Summary

Coding has the strongest verifier in this book, and this chapter measures where it stops. A
test suite is a **partial specification**. Passing it is evidence proportional to coverage,
and the inflation is $\pi(1-\rho)(1-\kappa)$
({{eq:tests-are-a-partial-specification}}). {{cite:wang2025solvedcorrectly}} found $29.6\%$ of
plausible patches behaving differently from the human patch, and $28.6\%$ of those confirmed
incorrect. Reported rates were inflated by about $6.2$ points. {{sec:9-practical-example}}
reproduces $4.3$ points from independent assumptions, with $14\%$ of passing patches wrong.

Differential testing closes most of the gap. At high catch rates it takes inflation from $4.3$
to $0.7$ points. It also **lowers the reported number by $2.8$ points while leaving the correct
count exactly where it was** ({{eq:honest-verifiers-lower-the-metric}}). That is
{{ch:aids-automl}}'s leakage guard again. Two independent cases make it a rule: **when the
metric is produced by the thing being measured, improving the measurement is penalised.**

The trend over time matters too: **precision does not depend on capability, but absolute
inflation does** ({{eq:inflation-scales-with-capability}}). Going from a $20\%$ to an $85\%$
plausible-patch rate, precision stayed near $85\%$ while inflation rose from $2.1$ to $9.2$
points. Better agents write more subtly wrong code, not less.

On the scaffold, ablation found **tests and iteration worth approximately zero alone and
eighteen points each in place** ({{eq:scaffold-components-interact}}). Each is the other's
precondition. So one-at-a-time measurement returns zero, and a team measuring as it builds
will delete them. Iterating without tests gave $63.6\%$; with tests it gave $74.8\%$. That is
{{ch:ag-recovery}}'s result in the one domain with a real verifier. It is the reason the agent
loop works here and produced noise in {{ch:aids-agentic-eda}}.

Finally, a model $20\%$ better with no scaffold reached $61.0\%$. The baseline model with a
full scaffold reached $91.0\%$ ({{eq:scaffold-beats-model-improvement}}). **The scaffold is
worth more than a large model improvement, and you can have it now.**

## 21. Further Reading

{{cite:wang2025solvedcorrectly}} is the essential paper here. Its PatchDiff technique can be
built by any team. Read it for its list of the kinds of divergence as much as for the headline
number.

{{cite:jimenez2023swebench}} for the benchmark and its $1.96\%$ starting point. That is the
right anchor for how far things have moved.

{{cite:chan2024mlebench}} for the scaffolding result this chapter reproduces. And
{{cite:liang2025swebenchillusion}} for the contamination correction, which combines with this
chapter's verification correction.

{{cite:shinn2023reflexion}} for iteration with a verifier, and {{ch:ag-recovery}} for why that
precondition is the whole story.
