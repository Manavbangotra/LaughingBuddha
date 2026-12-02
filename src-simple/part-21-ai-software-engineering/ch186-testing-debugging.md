---
id: aise-testing
number: 186
part: XXI
tier: full
status: draft
requires: [tests-are-a-partial-specification, self-judging-measures-correlation,
           redundancy-needs-independence, reproduce-before-retrieve]
provides: [same-model-tests-codify-the-bug, independence-not-coverage,
           write-tests-from-the-spec, refactoring-safety-is-coverage,
           worst-code-is-least-covered, characterise-then-refactor]
citations: [wang2025solvedcorrectly, jimenez2023swebench, lu2024aiscientist,
            chan2024mlebench, huang2024selfcorrect]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Explain why a test suite generated from the code it tests gets high coverage but catches few
  defects. A *test suite* is the set of automatic checks for a piece of code. *Coverage* is the
  share of the code those checks actually run. A *defect* is a bug.
- Identify *independence*, not coverage, as the factor that limits how many bugs you catch. You
  will also be able to say what a coverage figure therefore does not tell you.
- Apply the change to the prompt that wins back most of that independence at almost no cost.
- Explain why debugging and refactoring need very different checkers, even though they look like
  the same job.
- State the one use for which tests generated from the code are exactly right.

## 2. Why This Matters

{{ch:aise-swe-agents}} showed that everything in this part rests on one idea. A test suite has to
be an *independent* partial specification. A *specification* is a description of what the code
should do. "Partial" means the tests only describe some of it. "Independent" means the tests came
from somewhere other than the code. A developer's suite records what they *intended*. A patch
that passes it counts as evidence, because the intention and the code came from two separate
acts.

Generated tests break that. This chapter measures how badly.

Suppose you ask a model to write tests for code it has just written. It writes tests of what the
code *does*, because that is what it is looking at. {{sec:9-practical-example}} finds that such a
suite gets the **highest coverage in the table, at $88\%$, and catches only $9.8\%$ of
defects**. A human-written suite gets $75\%$ coverage and catches $68.3\%$ of defects
({{eq:same-model-tests-codify-the-bug}}). If the code has a bug, the generated tests check for
the buggy behaviour, and they pass.

In plain words: the machine-written tests run more of the code, yet catch about one bug in ten.
The human tests run less of the code and catch about two bugs in three.

This is the self-judging result from {{ch:aids-autonomous}}, now in the area with the strongest
checker of all. And it is worse here than there. The checker is not just *similar* to the thing
that made the work. It is reading that work and describing it back.

The factor that limits you is independence. The factor that gets reported is coverage. Suppose
you raise a generated suite's coverage from $60\%$ to $97\%$. Defect detection goes up by just
four points ({{eq:independence-not-coverage}}). So **"our generated tests reach $95\%$ coverage"
is not the reassurance it sounds like.**

The fix is nearly free. Ask the same model to write tests **from the specification instead of from
the code**. Detection goes from $9.6\%$ to $34.6\%$ ({{eq:write-tests-from-the-spec}}). That is
more than three and a half times as many bugs caught, just by changing what you show the model.

The second half of the chapter turns to *refactoring*: changing how code is written without
changing what it does. There, the same flaw in generated tests turns out to be exactly what makes
them useful.

## 3. Prerequisites

{{ch:aise-swe-agents}}'s {{eq:tests-are-a-partial-specification}}. That result said tests are a
partial specification. This chapter asks where that specification comes from.

{{ch:aids-autonomous}}'s {{eq:self-judging-measures-correlation}} and {{ch:as-failures}}'s
{{eq:redundancy-needs-independence}}. Both say a checker is only worth something if it fails in
different ways from the thing it checks. This chapter is the sharpest example of that in the book.

{{ch:aise-repo}}'s {{eq:reproduce-before-retrieve}}. That result was about reproducing a bug
first. A failing test turns out to be the one thing that separates debugging from refactoring.

## 4. Intuitive Explanation

A model writes a function. You ask it to write tests. It writes tests. They pass, and coverage is
high.

Now ask what you have actually learned. The model read the function. It worked out what the
function does. Then it wrote *assertions* that match. (An assertion is a line in a test that says
"this result must equal that value".) If the function is correct, the tests are correct and
useful. But say the function has an off-by-one error, such as counting from 1 when it should count
from 0. Then **the tests assert the off-by-one and pass**.

A test suite is only evidence if it records what the code *should* do, separately from what it
does. Tests generated from the code have almost none of that independence. That is why
{{sec:9-practical-example}} finds them at $9.8\%$ defect detection, against a human suite's
$68.3\%$. And the generated suite has *higher* coverage.

That flip is the practical danger. Coverage is the number that gets reported. Generated tests
raise it a lot. And raising it this way makes it stop measuring anything. Picture a team that goes
from $45\%$ to $90\%$ coverage by generating tests. They have roughly doubled a number. They have
barely improved their ability to catch a bug. It is like a student who copies the answer key into
their exam: every box is filled, but nobody has learned whether the student can do the maths.

There is a cheap fix, and you make it in the prompt. **Do not show the model the
implementation.** (The *implementation* is the actual code body.) Give it the specification
instead: the issue, the *docstring* (the short description written at the top of a function), and
the interface (the function's name, inputs and outputs). Then ask for tests.
{{sec:9-practical-example}} finds this lifts detection from $9.6\%$ to $34.6\%$. It costs fourteen
points of coverage. That is an excellent trade, because the coverage was not buying anything.

Using a different model to write the tests does better still. This is the decorrelation result
from {{ch:as-failures}}. *Decorrelation* means making two things fail in different ways.
Independence is what you need, and you can stack different sources of it.

Then comes the second half. It is about two activities that look the same and are not.

**Debugging** starts from a failing test. Somebody has already shown the bug exists. The checker
is handed to you. You change the code until the test passes. The rest of the suite guards against
*collateral damage*, meaning things you break by accident along the way. This is the strongest
position an agent has anywhere in this book. {{sec:9-practical-example}} finds that debugging
success barely changes with how much coverage there is.

**Refactoring** starts from tests that pass. You must keep them passing, and *for the right
reason*. The code's behaviour must stay the same. Your only evidence that it did is a suite that
was written for other purposes. That suite covers whatever it happens to cover. So refactoring
safety comes down to coverage ({{eq:refactoring-safety-is-coverage}}), and it changes a lot as
coverage changes.

That leads to the unlucky part. People refactor code because it is bad: tangled, old, poorly
understood. That same code also tends to have few tests. Tangled code and untested code come from
the same history of neglect ({{eq:worst-code-is-least-covered}}). {{sec:9-practical-example}}
finds refactoring is safe $97.1\%$ of the time in well-kept code. In code nobody understands, it
is safe only $83.8\%$ of the time. That is exactly the wrong way round. The code where
refactoring would help most is the code where it is least safe.

Here the two halves of the chapter meet. The fix for refactoring is **characterisation tests**.
These record what the code does *now*, before you touch anything. They make no claim about what it
*should* do. They are a snapshot, like a photo of a room before you move the furniture.

And that is exactly what a model writing tests from the code produces. The property that makes
generated tests useless as a specification is the same property that makes them good as a
characterisation. **The failure mode in the first listing is the requirement in the second.**

## 5. Formal Explanation

**Detection needs reach and independence.** Let a suite reach a fraction $r$ of the code's
behaviours. "Reach" here means the share of behaviours the tests actually run. Let $\iota$ be the
probability that a reached assertion records the *intended* behaviour, not just the *observed*
behaviour. The Greek letter is iota, and it stands for independence. A defect is caught only when
both things hold: the test reaches the bug, and the test knows what the right answer is.

$$\Pr[\text{catch}] = r \cdot \iota$$ (eq:same-model-tests-codify-the-bug)

When a human writes from a specification, $\iota$ is high. The assertion comes from what was
intended. When a model writes from the code, $\iota$ is low. The assertion comes from the
implementation, including its defects.

**Coverage is $r$ and detection is $r\iota$.** So a coverage figure reports one factor of a
product. It leaves out the factor that changes the most:

$$\frac{\partial \Pr[\text{catch}]}{\partial r} = \iota, \qquad \frac{\partial \Pr[\text{catch}]}{\partial \iota} = r$$ (eq:independence-not-coverage)

Take $\iota = 0.11$ and $r = 0.9$. Then each extra point of coverage is worth $0.11$ of a point
of detection. Each extra point of independence is worth $0.9$ of a point. That is **eight times
larger**, and independence is the one nobody reports. In plain words: you are polishing the cheap
dial and ignoring the expensive one.

**The specification fix.** Writing from the specification, not from the code, changes $\iota$. It
leaves $r$ roughly the same:

$$\Delta \Pr[\text{catch}] = r(\iota_{\text{spec}} - \iota_{\text{code}}) - \iota_{\text{spec}}(r_{\text{code}} - r_{\text{spec}})$$ (eq:write-tests-from-the-spec)

The first term wins whenever $\iota_{\text{spec}} \gg \iota_{\text{code}}$. (The symbol "≫" means
"much bigger than".) The measurements support that.

**Debugging versus refactoring.** Debugging has an outside checker $V_{\text{fail}}$, the failing
test, which you get before the task starts. So success is:

$$P_{\text{debug}} = p_{\text{fix}}\big(1 - c(1-r)\big)$$

Here $c$ is the collateral-damage rate, the rate at which you break something else by accident.
Coverage only enters through this *secondary* risk. Refactoring has no such failing test. The
suite is the only checker:

$$P_{\text{refactor}} = 1 - b(1 - r)$$ (eq:refactoring-safety-is-coverage)

Here $b$ is the rate at which a refactor changes behaviour it should not. Coverage enters the
*main* term. That is why
$\partial P_{\text{refactor}}/\partial r \gg \partial P_{\text{debug}}/\partial r$. In plain
words: adding coverage helps refactoring a lot, and helps debugging only a little.

**The correlation.** In practice, how much a piece of code needs refactoring and how well it is
tested move in opposite directions. The same neglect causes both:

$$\text{Cov}\big(\text{refactoring value}, r\big) < 0$$ (eq:worst-code-is-least-covered)

So the most valuable targets sit at the lowest safety.

**Characterisation.** Writing tests that record current behaviour pushes $r$ toward one *without
needing $\iota$*. A characterisation test asserts the observed value on purpose:

$$r' = r + (1-r)\eta, \qquad \iota \text{ irrelevant}$$ (eq:characterise-then-refactor)

**A characterisation suite needs exactly the property a generated suite has.** That is why the two
listings answer each other.

## 6. Mathematical Foundation

Three points come out of the maths.

**Coverage reports the smaller factor.** From {{eq:independence-not-coverage}}, the return on
improving independence beats the return on improving coverage by $r/\iota$. For realistic
generated tests, that ratio is about eight. So a tool that measures $r$ and not $\iota$ is
measuring the wrong thing. And the tools that raise $r$ fastest are the ones that lower $\iota$
most.

**The two activities differ in where coverage enters.** {{eq:refactoring-safety-is-coverage}} puts
$r$ in the main term for refactoring and in the secondary term for debugging. That is a difference
in structure, not just in amount. It justifies treating them as two separate skills, not as one
"code change" agent.

**Characterisation separates $r$ from $\iota$.** From {{eq:characterise-then-refactor}}, a
characterisation suite raises reach while making no claim that needs independence. It is the one
case in this book where a checker that mirrors the work is not just acceptable but correct.

## 7. Internal Mechanics

### 7.1 What a generated test actually asserts

```mermaid {#fig:generated-test caption="A test generated from code. The assertion is derived from the implementation, so it agrees with the implementation's defects by construction."}
flowchart TD
    SPEC["the specification<br/>(what it should do)"] -.->|"not consulted"| T
    IMPL["the implementation<br/>(what it does, bugs included)"] --> READ[model reads it]
    READ --> T["assert f(3) == 7"]
    T --> RUN[test runs]
    RUN --> PASS["passes"]
    IMPL -->|"the bug is in here"| PASS
```

The dotted line is the whole point of the diagram. The specification was available, but it was
not given to the model. So the test cannot disagree with the code about anything.

### 7.2 Writing tests from the specification

The fix is small. It is worth stating exactly, because it is easy to get almost right.

**Give the model the interface and the intent, not the body.** That means a docstring, a *type
signature* (the declared types of the inputs and output), an issue description, or an example from
the documentation. Hold back the implementation.

**Ask for the cases before the assertions.** First have the model list what should be tested:
boundaries, empty inputs, error conditions. Only then have it write assertions. This keeps the
model thinking about what the code *should* do, not about how it is written.

**Then run the tests against the implementation, and expect some to fail.** Suppose a suite
written from the specification passes completely on its first run. That is a warning sign. It
suggests the model saw the implementation anyway. Maybe it was still in its context, or maybe the
retrieval step fed it in. (*Context* is the text the model can see right now. *Retrieval* is the
step that fetches files into that context.)

That last check is the practical one. In an agent loop, the implementation is almost always in
context already. **You have to arrange independence, not ask for it.** This is the containment
argument from {{ch:ag-security}} again: do not ask the model not to look; set things up so it
cannot have looked.

### 7.3 Mutation testing measures the missing term

{{eq:independence-not-coverage}} says $\iota$ is the factor nobody reports. There is a
well-known technique that measures it: **mutation testing.**

Here is how it works. You put a small, deliberate defect into the code. You might flip a
comparison, change a constant, or remove a branch. The changed code is called a *mutant*. Then you
run the suite. If the suite catches the mutant, it has shown it checks the intended behaviour
there. If the suite still passes, it has shown it does not.

So the *mutation score*, the share of mutants the suite catches, is a direct estimate of $r\iota$.
That is the quantity that matters, not $r$ alone. Mutation testing is expensive. It has been around
for decades. And it is almost never run.

This chapter argues that it should be. In particular, **a pipeline that generates tests should
report mutation score instead of coverage**. Generated tests are exactly the case where the two
numbers differ most.

### 7.4 Why debugging is the best position in this book

It helps to spell out what a failing test gives you. The list is longer than "a way to check the
fix".

**Localisation**, as in {{ch:aise-repo}}. The error trace names the files involved, so you know
where to look.

**A checker** that is independent of the model. Whoever reported the bug wrote the test.

**A stopping rule.** Knowing when to stop was the hardest problem in {{ch:ag-termination}}. Here it
is solved: the loop stops when the test passes.

**A regression guard** for the future. (A *regression* is an old bug coming back.) The test stays
in the suite and protects against this bug forever.

That is four of this book's recurring difficulties, all solved by one artefact. That is why
{{ch:aise-swe-agents}} found that reproducing the bug was worth $+11.8$ points, even when it was
added last. It is also why a bug report with a way to reproduce it is worth so much more than one
without.

### 7.5 Refactoring under an agent, safely

{{eq:worst-code-is-least-covered}} says the need for refactoring and the safety of refactoring go
in opposite directions. So the procedure matters more here than anywhere else in this part.

**Characterise first.** Generate tests from the current code, on purpose. Do not review them for
correctness. That is not what they are for. Review them for *coverage of the area you are about to
change*.

**Refactor in steps small enough to check one at a time.** This is the checkpoint result from
{{ch:ag-planning}}. What decides your risk is the size of each unchecked step, not the size of the
whole change.

**Re-run the characterisation tests after each step**, not only at the end.

**Treat any characterisation test that fails as a stop**, not as a test to update. Updating a
characterisation test to match new behaviour is exactly the move that turns a safety net into a
rubber stamp. An agent will do it readily, because the test looks wrong. From inside the refactor,
a test that asserts the old behaviour looks the same as a test that was always wrong.

There is one fair case where the characterisation must change. Sometimes a change is meant to
alter behaviour on purpose. Then it is no longer a refactor. The test should be updated as part of
a change that says so openly. The rule is that this is a decision for a human, not a step the
agent takes when a test gets in the way. In practice, the characterisation suite lives outside the
files the agent is allowed to write. If a change to it seems needed, the agent should stop and ask,
not treat it as a task to finish.

That last point should be enforced, not just written in the instructions: **a refactoring agent
should not have permission to modify the characterisation suite.**

### 7.6 The one place a correlated verifier is correct

This book has argued against *correlated verifiers* in five settings. A correlated verifier is a
checker that tends to make the same mistakes as the thing it checks. It is worth marking the
exception clearly. The difference is subtle, and the advice flips.

A checker's job is normally to compare work against an *outside* standard. If the checker mirrors
the work, that comparison is worthless. But a characterisation suite's job is to spot *change*,
not to confirm correctness. Its reference point is the code as it stands now. So being built from
that code is exactly right. A characterisation test that disagreed with current behaviour would be
a broken characterisation test.

The question that tells them apart: **does this artefact assert what the code should do, or record
what it currently does?** The first needs independence. The second needs *fidelity*, meaning
faithful copying. You get them by opposite methods of building the tests.

Mixing them up is the failure this chapter is about, and it happens in both directions. One is
using generated tests to check a fix, where you need independence and have none. The other is
writing characterisation tests from a specification, where you need fidelity and have none.

### 7.7 Where generated tests are genuinely valuable

The measurements in this chapter are unflattering. Still, it would be a misreading to decide that
generating tests is a bad idea. Four uses survive {{eq:same-model-tests-codify-the-bug}} intact.
Together they cover a large part of why teams want this ability in the first place.

**Characterisation before change.** The second listing in {{sec:9-practical-example}} measures this
directly. Fidelity is what you need here, and independence is not.

**Capturing a regression after a fix.** Once a bug is understood and fixed, a test that pins the
corrected behaviour is a characterisation of something now known to be right. The debugging
supplied the independence. The test just records the outcome.

**Covering mechanical branches.** Think of error paths, argument checks, and handling every option
in a list. In these cases, "what the code should do" is not in doubt, and the work is just tedious.
A model that writes forty boundary cases is doing exactly what a person would do, and might skip.

**Finding crashes, not wrong answers.** A generated suite that runs paths nobody ran before will
find exceptions (errors that stop the program). An exception is obviously wrong whether or not the
assertion knew the intended answer. This is *fuzzing*, throwing many inputs at code to see what
breaks, with a nicer interface. It works because the *oracle*, the thing that decides pass or fail,
is "did it blow up?" and not "is this the right value?".

That last one leads to a useful general rule. **Generated tests are worth what their oracle is
worth, separately from the model.** A crash oracle, a type-rule oracle, a "the two versions give
the same answer" oracle, a "this property always holds" oracle: each one comes from outside the
model. So a test that carries one already has independence, and the assertion does not need to
supply it.

That changes the chapter's advice. It is not "generate fewer tests". It is **"generate tests around
oracles that are not the model's opinion"**. It also puts property-based and metamorphic testing
(both explained in Section 13) at the top of the list, not as afterthoughts at the bottom.

## 8. Implementation

There are two listings. The first measures what generated tests detect. The second measures what
refactoring safety depends on.

```python {tier=A name=same-model-tests-codify-the-bug}
"""Tests written by the model that wrote the code.

ch:aise-swe-agents found a test suite to be a partial specification, and everything
in this part rests on it being an INDEPENDENT one. A suite written by the developer
encodes what they intended; a patch that satisfies it is evidence because the
intention and the implementation came from different acts.

Generated tests break that. A model asked to write tests for code it just wrote
produces tests of what the code DOES, because that is what it is looking at. The
tests pass. They would also have passed on the bug (eq:same-model-tests-codify-the-bug).

This is ch:aids-autonomous's self-judging result in the domain with the strongest
verifier, and the mechanism is identical: a generator and a checker from one model
share the blind spot that produced the defect.
"""
import numpy as np

rng = np.random.default_rng(5147)

M = 60000
P_BUG = 0.22                # the code under test contains a defect
SPEC_COVERAGE = 0.75        # share of intended behaviour any good suite reaches


def run(author, m=M, p_bug=P_BUG, coverage=SPEC_COVERAGE, shown_code=True):
    """`author` is who wrote the tests:
       'human'      wrote them from the specification
       'other'      a different model, given the specification
       'same'       the model that wrote the code, given the code
       'same-spec'  the same model, given the SPECIFICATION and not the code
    Returns (catches the bug, tests pass on buggy code, coverage achieved).
    """
    buggy = rng.random(m) < p_bug

    if author == "human":
        # Written from intent, so a bug is caught wherever the suite reaches.
        reach, independence = coverage, 0.92
    elif author == "other":
        reach, independence = coverage * 0.97, 0.74
    elif author == "same-spec":
        # Same model, but writing from the specification rather than the code.
        reach, independence = coverage * 0.99, 0.46
    elif author == "same":
        # Generated from the code: high coverage of what the code does, and
        # almost no independence from it.
        reach, independence = min(coverage * 1.18, 0.97), 0.11
    else:
        raise ValueError(author)

    # A bug is caught only if the suite reaches that behaviour AND the test
    # encodes the INTENDED result rather than the observed one.
    caught = buggy & (rng.random(m) < reach) & (rng.random(m) < independence)
    passes_buggy = buggy & ~caught
    return (float(caught.mean() / max(p_bug, 1e-9)),
            float(passes_buggy.mean() / max(p_bug, 1e-9)),
            reach)


AUTHORS = [("human, from the spec", "human"),
           ("a different model, from the spec", "other"),
           ("the same model, from the spec", "same-spec"),
           ("the same model, from the code", "same")]

print(f"{M:,} modules, {P_BUG:.0%} of them containing a defect. A suite catches a")
print("defect only if it reaches that behaviour AND asserts what was INTENDED")
print("rather than what the code happens to do.")
print()
print(f"{'tests written by':>34}{'coverage':>11}{'catches the bug':>17}"
      f"{'passes on it':>14}")
print("-" * 76)
tab = {}
for label, a in AUTHORS:
    r = run(a)
    tab[label] = r
    print(f"{label:>34}{r[2]:>11.0%}{r[0]:>17.1%}{r[1]:>14.1%}")

print()
print()
print("Coverage and catch rate move in opposite directions here, which is the")
print("whole problem: generated tests achieve the HIGHEST coverage and the")
print("LOWEST defect detection.")
print()
print(f"{'tests written by':>34}{'coverage':>11}{'catch rate':>13}"
      f"{'coverage per catch':>20}")
print("-" * 78)
for label, a in AUTHORS:
    r = tab[label]
    print(f"{label:>34}{r[2]:>11.0%}{r[0]:>13.1%}"
          f"{r[2] / max(r[0], 1e-9):>20.2f}")

print()
print()
print("Writing tests from the SPECIFICATION rather than from the code recovers")
print("most of the independence, at no cost in coverage.")
print()
print(f"{'':>34}{'from the code':>15}{'from the spec':>15}{'gain':>9}")
print("-" * 73)
a_code = run("same")
a_spec = run("same-spec")
print(f"{'catch rate, same model':>34}{a_code[0]:>15.1%}{a_spec[0]:>15.1%}"
      f"{a_spec[0] - a_code[0]:>+9.1%}")
print(f"{'coverage':>34}{a_code[2]:>15.0%}{a_spec[2]:>15.0%}"
      f"{a_spec[2] - a_code[2]:>+9.0%}")

print()
print()
print("What a generated suite is worth as the verifier in ch:aise-swe-agents'")
print("loop -- the number that decides whether the agent's iteration means")
print("anything.")
print()
print(f"{'suite author':>34}{'usable as a verifier':>22}")
print("-" * 58)
for label, a in AUTHORS:
    r = tab[label]
    print(f"{label:>34}{r[0]:>22.1%}")

print()
print()
print("And what raising the generated suite's coverage buys, which is the")
print("counterintuitive part: 37 points of coverage move the catch rate by 4.")
print()
print(f"{'generated coverage':>20}{'catch rate':>13}{'passes on bug':>16}")
print("-" * 49)
gc = {}
for c in (0.60, 0.75, 0.90, 0.97):
    buggy = rng.random(M) < P_BUG
    caught = buggy & (rng.random(M) < c) & (rng.random(M) < 0.11)
    gc[c] = (float(caught.mean() / P_BUG),
             float((buggy & ~caught).mean() / P_BUG))
    print(f"{c:>20.0%}{gc[c][0]:>13.1%}{gc[c][1]:>16.1%}")

print()
print()
print("The independence term is what matters, and it is the one nobody reports.")
print()
print(f"{'independence':>14}{'catch rate':>13}{'equivalent human coverage':>27}")
print("-" * 54)
ind = {}
for i in (0.11, 0.30, 0.55, 0.92):
    buggy = rng.random(M) < P_BUG
    caught = buggy & (rng.random(M) < 0.90) & (rng.random(M) < i)
    cr = float(caught.mean() / P_BUG)
    ind[i] = cr
    print(f"{i:>14.0%}{cr:>13.1%}{cr / 0.92:>27.0%}")

print(f"""
The first table has the coverage and catch-rate columns moving in opposite
directions, which is the finding.

Tests generated from the code achieve the HIGHEST coverage in the table --
{tab['the same model, from the code'][2]:.0%} -- and catch
{tab['the same model, from the code'][0]:.1%} of defects. Human tests written from
the specification cover {tab['human, from the spec'][2]:.0%} and catch
{tab['human, from the spec'][0]:.1%}.

**A generated suite tests what the code does**, which is why its coverage is
excellent and its detection is not: if the code has a bug, the tests assert the
buggy behaviour and pass ({{eq:same-model-tests-codify-the-bug}}).

That is ch:aids-autonomous's self-judging result in the domain with the strongest
verifier, and the mechanism is identical -- a generator and a checker from one model
share the blind spot that produced the defect. Here it is worse than there, because
the checker is not merely correlated with the generator: it is looking at the
generator's output and describing it.

The coverage-per-catch column makes the trap concrete. Generated tests need
{tab['the same model, from the code'][2] / max(tab['the same model, from the code'][0], 1e-9):.1f}
points of coverage per point of catch rate; human tests need
{tab['human, from the spec'][2] / max(tab['human, from the spec'][0], 1e-9):.1f}.
**Coverage is the metric these tools raise and the metric that stops meaning
anything when they raise it.**

The third table is the intervention, and it is nearly free. Asking the SAME model to
write tests from the SPECIFICATION rather than from the code takes the catch rate
from {a_code[0]:.1%} to {a_spec[0]:.1%} -- {a_spec[0] - a_code[0]:+.1%} -- at a cost
of {a_spec[2] - a_code[2]:+.0%} in coverage.

**Do not show the model the implementation when asking it for tests.** That single
change recovers most of the independence, and it is a prompt-level decision rather
than an architecture.

A different model from the specification does better still at
{tab['a different model, from the spec'][0]:.1%}, which is
ch:as-failures' decorrelation result: independence is the input, and different
sources of it compose.

The fifth table is why "our generated tests reach 95% coverage" is not the
reassurance it sounds like. Moving generated coverage from {0.60:.0%} to
{0.97:.0%} moves the catch rate from {gc[0.60][0]:.1%} to {gc[0.97][0]:.1%} --
{37} points of coverage buying {(gc[0.97][0] - gc[0.60][0]) * 100:.0f} points of
detection.

**Independence is the binding term and coverage is the reported one.** The last
table prices it directly: at {0.11:.0%} independence a suite is worth what a
{ind[0.11] / 0.92:.0%}-coverage human suite would be; at {0.55:.0%} independence,
{ind[0.55] / 0.92:.0%}.

Which gives the rule for anyone using generated tests as the verifier in
ch:aise-swe-agents' loop: **a suite generated from the code is not a verifier**, and
an agent iterating against one is doing ch:ag-recovery's resample with extra steps.""")
```

The second listing separates debugging from refactoring.

```python {tier=A name=refactoring-safety-is-coverage}
"""Refactoring, where the verifier has to already exist.

Debugging and refactoring look like the same activity to an agent -- read code,
change code, run tests -- and they have opposite verifier profiles.

Debugging starts from a FAILING test. The verifier is handed to you: the bug is
demonstrated, and the fix is confirmed when the test goes green. That is the
strongest position an agent occupies anywhere in this book.

Refactoring starts from passing tests and must PRESERVE behaviour. The verifier is
the existing suite, so the safety of a refactor is bounded by the coverage of the
code being refactored (eq:refactoring-safety-is-coverage).

Which produces an unfortunate correlation: the code most in need of refactoring --
old, tangled, poorly understood -- is the code least likely to be well tested
(eq:worst-code-is-least-covered).
"""
import numpy as np

rng = np.random.default_rng(5179)

M = 60000
P_REFACTOR_BREAKS = 0.19    # a refactor changes behaviour it should not
P_FIX_WORKS = 0.80


def debug(coverage, m=M, p_fix=P_FIX_WORKS):
    """A failing test exists. Returns (fixed and verified, shipped broken)."""
    fixed = rng.random(m) < p_fix
    # The failing test confirms the fix directly; the rest of the suite catches
    # collateral damage to the extent it covers it.
    collateral = ~fixed | (rng.random(m) < 0.12)
    caught = collateral & (rng.random(m) < coverage)
    ok = fixed & ~(collateral & ~caught)
    return float(ok.mean()), float((collateral & ~caught).mean())


def refactor(coverage, m=M, p_break=P_REFACTOR_BREAKS, extra=0.0):
    """No failing test; behaviour must be preserved. `extra` is characterisation
    tests written before refactoring."""
    cov = coverage + (1.0 - coverage) * extra
    broke = rng.random(m) < p_break
    caught = broke & (rng.random(m) < cov)
    return float((~broke | caught).mean()), float((broke & ~caught).mean()), cov


print(f"{M:,} changes. Debugging starts from a failing test; refactoring starts")
print("from passing ones and must keep them passing for the right reason.")
print()
print(f"{'coverage':>10}{'debug: verified':>17}{'debug: broken':>15}"
      f"{'refactor: safe':>16}{'refactor: broken':>18}")
print("-" * 76)
tab = {}
for c in (0.25, 0.45, 0.70, 0.90):
    d = debug(c)
    r = refactor(c)
    tab[c] = (d, r)
    print(f"{c:>10.0%}{d[0]:>17.1%}{d[1]:>15.1%}{r[0]:>16.1%}{r[1]:>18.1%}")

print()
print()
print("The asymmetry: debugging's outcome barely moves with coverage because")
print("the failing test IS the verifier. Refactoring's moves a lot.")
print()
print(f"{'':>26}{'at 25% coverage':>18}{'at 90% coverage':>18}{'range':>9}")
print("-" * 71)
print(f"{'debugging verified':>26}{tab[0.25][0][0]:>18.1%}"
      f"{tab[0.90][0][0]:>18.1%}{tab[0.90][0][0] - tab[0.25][0][0]:>+9.1%}")
print(f"{'refactoring safe':>26}{tab[0.25][1][0]:>18.1%}"
      f"{tab[0.90][1][0]:>18.1%}{tab[0.90][1][0] - tab[0.25][1][0]:>+9.1%}")

print()
print()
print("Now the correlation that matters. Code is refactored because it is bad,")
print("and bad code is undertested.")
print()
print(f"{'code quality':>16}{'typical coverage':>18}{'refactor safe':>15}"
      f"{'broken silently':>17}")
print("-" * 66)
QUALITY = [("well-maintained", 0.85), ("ordinary", 0.62),
           ("legacy, tangled", 0.34), ("nobody understands it", 0.15)]
q = {}
for label, cov in QUALITY:
    r = refactor(cov)
    q[label] = r
    print(f"{label:>16}{cov:>18.0%}{r[0]:>15.1%}{r[1]:>17.1%}")

print()
print()
print("Characterisation tests: write tests that pin the CURRENT behaviour")
print("before touching anything. They do not need to be right about intent --")
print("only about what the code does now, which is exactly what a model")
print("generating tests from code is good at.")
print()
print(f"{'starting coverage':>19}{'no characterisation':>21}"
      f"{'with them':>12}{'gain':>9}")
print("-" * 61)
ch = {}
for cov in (0.15, 0.34, 0.62, 0.85):
    a = refactor(cov)[0]
    b = refactor(cov, extra=0.75)[0]
    ch[cov] = (a, b)
    print(f"{cov:>19.0%}{a:>21.1%}{b:>12.1%}{b - a:>+9.1%}")

print()
print()
print("Which resolves ch:aise-testing's first listing. Generated tests are a")
print("bad specification and an excellent CHARACTERISATION -- the failure mode")
print("there is the requirement here.")
print()
print(f"{'use':>34}{'what it needs':>22}{'generated tests':>18}")
print("-" * 74)
print(f"{'verify a fix is correct':>34}{'independent intent':>22}{'poor':>18}")
print(f"{'pin current behaviour':>34}{'accurate observation':>22}"
      f"{'excellent':>18}")

print()
print()
print("And the ordering that follows for a refactoring agent.")
print()
print(f"{'procedure':>44}{'safe':>10}{'broken':>10}")
print("-" * 64)
seq = {}
for label, cov, extra in (("refactor legacy code directly", 0.34, 0.0),
                          ("characterise, then refactor", 0.34, 0.75),
                          ("characterise, then refactor, ordinary code",
                           0.62, 0.75)):
    r = refactor(cov, extra=extra)
    seq[label] = r
    print(f"{label:>44}{r[0]:>10.1%}{r[1]:>10.1%}")

print(f"""
The first two tables are the asymmetry, and it is larger than it looks.

Debugging's verified rate moves {tab[0.90][0][0] - tab[0.25][0][0]:+.1%} across the
whole coverage range, from {tab[0.25][0][0]:.1%} to {tab[0.90][0][0]:.1%}.
Refactoring's moves {tab[0.90][1][0] - tab[0.25][1][0]:+.1%}.

The reason is that **debugging is handed its verifier and refactoring has to find
one already there** (eq:refactoring-safety-is-coverage). A failing test demonstrates
the bug and confirms the fix; it exists before the agent starts. A refactor has no
such artefact -- the only evidence that behaviour was preserved is a suite that was
written for other reasons and covers what it happens to cover.

So debugging is the strongest position an agent occupies anywhere in this book, and
refactoring is one of the weakest, and they look identical from the outside: read
code, change code, run tests.

The third table is the correlation that makes this bite. Well-maintained code
refactors safely {q['well-maintained'][0]:.1%} of the time; code nobody understands,
{q['nobody understands it'][0]:.1%}, with {q['nobody understands it'][1]:.1%} broken
silently.

**The code most in need of refactoring is the code least able to verify a refactor**
(eq:worst-code-is-least-covered). That is not a coincidence -- undertested and
tangled are the same history -- and it means the highest-value refactoring targets
are exactly the ones an agent should be least trusted with.

The fourth table is the resolution, and it is why this chapter's two listings belong
together.

**Characterisation tests** pin what the code does now, before anything is touched.
They make no claim about what it SHOULD do; they are a snapshot, and their only
requirement is that they accurately describe current behaviour.

Which is precisely what the previous listing found generated tests to be good at.
Tests written from the code achieved the highest coverage in that table and the
lowest defect detection -- because they describe the implementation rather than the
intent. **The failure mode there is the requirement here.**

Adding characterisation tests to legacy code takes refactoring safety from
{ch[0.34][0]:.1%} to {ch[0.34][1]:.1%}, and on the worst code from
{ch[0.15][0]:.1%} to {ch[0.15][1]:.1%} -- the largest gains exactly where the
starting coverage is worst.

The last table gives the procedure. Refactoring legacy code directly is
{seq['refactor legacy code directly'][0]:.1%} safe; characterising first takes it to
{seq['characterise, then refactor'][0]:.1%}, which is better than refactoring
ORDINARY code without characterisation.

So the recommendations separate cleanly by task, and they are opposite:

**For debugging, use the failing test as the verifier and do not generate tests from
the code** -- you already have the independent artefact you need.

**For refactoring, generate tests from the code deliberately, before touching it.**
The generated suite's dependence on the implementation is the property that makes it
a correct characterisation.

**And never use a characterisation suite to verify a FIX.** It asserts the old
behaviour, which is what the fix is supposed to change -- the two uses require
opposite properties from the same artefact, and confusing them is the failure this
chapter is about.""")
```

## 9. Practical Example

The first listing runs modules where $22\%$ contain a defect. In other words, a bit more than one
module in five has a bug:

```
                  tests written by   coverage  catches the bug  passes on it
----------------------------------------------------------------------------
              human, from the spec        75%            68.3%         30.9%
  a different model, from the spec        73%            54.1%         45.1%
     the same model, from the spec        74%            34.4%         66.7%
     the same model, from the code        88%             9.8%         90.6%
```

**The highest coverage in the table has the lowest detection**
({{eq:same-model-tests-codify-the-bug}}). A suite built from the implementation asserts the
implementation's defects.

Now the fix:

```
                                     from the code  from the spec     gain
--------------------------------------------------------------------------
            catch rate, same model           9.6%          34.6%   +25.0%
                          coverage            88%            74%     -14%
```

**Do not show the model the implementation** ({{eq:write-tests-from-the-spec}}). You gain $+25$
points of detection and give up $-14$ points of coverage. That coverage was not buying anything.

Next, why coverage is the wrong thing to measure:

```
  generated coverage   catch rate   passes on bug
-------------------------------------------------
                 60%         6.3%           93.6%
                 97%        10.4%           89.2%
```

Thirty-seven points of coverage buy four points of detection ({{eq:independence-not-coverage}}).
That is roughly nine points of coverage for every one point of detection. Independence is the
factor that limits you:

```
  independence   catch rate  equivalent human coverage
------------------------------------------------------
           11%         9.6%                        10%
           55%        49.5%                        54%
```

The second listing separates the two activities:

```
  coverage  debug: verified  debug: broken  refactor: safe  refactor: broken
----------------------------------------------------------------------------
       25%            72.6%         22.4%           85.8%             14.2%
       90%            79.3%          2.9%           98.1%              1.9%
```

```
                          at 25% coverage   at 90% coverage    range
---------------------------------------------------------------------
        debugging verified           72.6%             79.3%    +6.7%
          refactoring safe           85.8%             98.1%   +12.3%
```

**Debugging is handed its checker, and refactoring has to find one already there**
({{eq:refactoring-safety-is-coverage}}).

And here is the correlation that makes this hurt:

```
    code quality  typical coverage  refactor safe  broken silently
------------------------------------------------------------------
 well-maintained               85%          97.1%             2.9%
 legacy, tangled               34%          87.6%            12.4%
  nobody understands it        15%          83.8%            16.2%
```

**The code most in need of refactoring is the least able to check one**
({{eq:worst-code-is-least-covered}}).

Characterisation tests close the gap:

```
  starting coverage  no characterisation   with them     gain
-------------------------------------------------------------
                15%                84.1%       96.0%   +11.9%
                34%                87.5%       96.9%    +9.4%
                85%                97.2%       99.2%    +2.0%
```

The biggest gains come exactly where coverage is worst ({{eq:characterise-then-refactor}}). And
here is how the two halves fit together:

```
                               use         what it needs   generated tests
--------------------------------------------------------------------------
           verify a fix is correct    independent intent              poor
             pin current behaviour  accurate observation         excellent
```

**The failure mode in the first listing is the requirement in the second.**

```
                                   procedure      safe    broken
----------------------------------------------------------------
               refactor legacy code directly     87.4%     12.6%
                 characterise, then refactor     96.8%      3.2%
```

## 10. Production Considerations

For any generated suite, report mutation score, not coverage. Coverage is the factor that
generation inflates. Mutation score measures the product that matters.

Write tests from the specification and hold back the implementation. Arrange this in how the
system is built, because in an agent loop the code is usually already in context.

Expect a suite written from the specification to fail on its first run. A clean pass means the
model saw the code.

Where you can, use a different model for the tests than for the code. Sources of independence add
up.

Never use a suite generated from the code as the checker in an agent's loop. That is just the
resampling from {{ch:ag-recovery}} with extra steps: the agent tries again and again against a
checker that cannot disagree with it.

For refactoring: characterise first. Refactor in steps you check one at a time. Re-run the tests
after each step. And **deny the agent permission to modify the characterisation suite.**

Treat a failing characterisation test as a stop. Never treat it as a test to update.

Finally, ask of every test artefact: does it assert what the code should do, or record what it
does? The two must be built in opposite ways.

## 11. Common Mistakes

**Reading generated coverage as safety.** Coverage is the factor that generation inflates.

**Generating tests with the implementation in context.** The independence is gone before the model
even reads the prompt.

**Using generated tests to check a fix.** They assert the very behaviour the fix is changing.

**Using specification tests as a characterisation.** They lack the fidelity that job needs.

**Letting a refactoring agent update failing characterisation tests.** This turns a safety net into
a rubber stamp.

**Refactoring untested old code with an agent.** This is the highest value at the lowest safety.

**Treating debugging and refactoring as one skill.** Coverage enters different terms for each.

## 12. Failure Modes

*Tests that codify the bug.* This is the typical failure: high coverage, every test green, and the
defect still there.

*Coverage theatre.* A number doubled by generation that now means less than before. It looks like
safety but is only a show.

*Silent behaviour change.* A refactor that changed untested behaviour. You find out when a user
does.

*Characterisation drift.* Tests updated one by one as they fail, until they assert whatever the
code now does.

*A loop with a correlated checker.* An agent working against tests that cannot disagree with it.

*A fix checked against a snapshot.* A characterisation suite used to approve a change it was
written to forbid.

## 13. Alternatives

**Property-based testing.** These tests check *invariants*, rules that should always hold, instead
of specific outputs. An example rule: "the output list is always the same length as the input".
Such rules are much harder to copy from an implementation, so they carry more independence.

**Metamorphic testing.** These tests check relations between outputs. Sorting twice gives the same
result as sorting once. A discount applied and then reversed gives back the original price. These
relations hold no matter how the code is written, and you can state them from the specification
alone. They suit generation unusually well. Listing plausible rules like these is something a
model does well, and checking them is mechanical.

**Test-first generation.** The model writes tests from the issue *before* it sees or writes any
code. The order of the steps itself guarantees independence.

**Human-written tests, agent-written code.** This is the divide-by-gradeability idea from
{{ch:aids-oversight}}, applied here. The human keeps the specification and hands off the
implementation.

**Differential testing against the version before the change.** This is the reference-free
technique from {{ch:aise-swe-agents}}. You run the old and new versions on the same inputs and
compare. It is a characterisation done while the code runs, instead of written down.

## 14. Evaluation

Run mutation testing on your generated suites. It directly measures the factor that matters, and
it is the number this chapter is about.

Measure detection against *seeded* defects, bugs you planted on purpose, separately from coverage.
Report both.

Measure how often a suite written from the specification fails on its first run against existing
code. A low rate means you did not achieve independence.

For refactoring, measure behaviour change in untested areas. That is the failure that, by its
nature, no test will report.

And track characterisation tests that were changed during a refactor. Each one is a safety net
that was cut.

## 15. Advanced Concepts

**Mutation-guided test generation.** Here you generate tests specifically to catch mutants that
survived. This improves $r\iota$ directly, instead of just $r$. {{maturity:EMERGING}}.

**Extracting the specification from usage.** This means working out intent from the places the code
is called and from its documentation, not from the implementation. It would raise $\iota$ without
needing anyone to write a specification.

**Automatic characterisation scoping.** This means working out which behaviours a planned refactor
could affect. Then you characterise just those, instead of everything.

**Estimating independence without ground truth.** *Ground truth* means known correct answers. The
idea is to measure $\iota$ from how much suites written by different sources disagree. That would
make the limiting factor something you could report. {{maturity:RESEARCH FRONTIER}}.

## 16. Connection to Previous Chapters

{{ch:aids-autonomous}}'s self-judging result reaches its sharpest form here. The checker is not
just similar to the generator. It is reading the generator's output.

{{ch:as-failures}}'s decorrelation result explains why a different model helps, and why sources of
independence add up.

{{ch:aise-swe-agents}}'s finding about partial specifications now gets its origin story. The
specification is only partial, *and* it is only independent to the extent someone wrote it from
intent.

{{ch:aise-repo}}'s result on reproduction is confirmed from a third direction. A failing test gives
you localisation, a checker, a stopping rule and a regression guard all at once.

{{ch:ag-planning}}'s checkpoints come back as refactoring in steps you check one at a time.

Next: {{ch:aise-cicd}} takes these artefacts into a pipeline. There the question becomes what an
automated change may do without a human.

## 17. Exercises

1. Run mutation testing on a generated suite and on a hand-written one for the
   same module. Report both mutation scores and both coverage figures.

2. Generate tests from a docstring with the implementation held back. Run them,
   and count how many fail on the first run.

3. Measure $\iota$ by experiment. Seed defects, then divide the catch rate by
   the coverage.

4. Characterise an old module, refactor it, and count how many characterisation
   tests you were tempted to change.

5. Write property-based tests for a function. Compare their mutation score with
   that of generated example-based tests.

6. Model a refactoring agent that is allowed to edit its characterisation suite.
   Measure how quickly safety gets worse.

## 18. Interview Questions

1. Your generated tests reach $92\%$ coverage. What have you learned?

2. Why would a test suite written by the model that wrote the code miss its bugs?

3. What single change to the prompt most improves generated tests?

4. Why is debugging easier for an agent than refactoring?

5. When is it correct to generate tests from the implementation?

6. A characterisation test fails during a refactor. What should the agent do?

## 19. Research Questions

1. Can you estimate independence from how much different suites disagree, without
   seeded defects?

2. How much independence does writing from the specification really win back? Does
   it survive an agent loop where the code is already in context?

3. Do property-based and metamorphic tests carry measurably more independence than
   example-based ones?

4. Can you work out automatically which behaviours to characterise from a planned
   change?

5. How strong is the real-world correlation between the need for refactoring and
   coverage?

## 20. Chapter Summary

Everything in this part rests on a test suite being an *independent* partial specification.
Generated tests are not one. A suite written from the code got the **highest coverage in the table
at $88\%$ and detected $9.8\%$ of defects**. A human suite got $75\%$ and $68.3\%$
({{eq:same-model-tests-codify-the-bug}}). The reason: a suite built from an implementation asserts
that implementation's defects.

Detection is $r\iota$: coverage times independence. **Coverage is the factor that gets reported,
and independence is the one that limits you** ({{eq:independence-not-coverage}}). Thirty-seven
points of generated coverage bought four points of detection. The return on improving independence
is roughly eight times larger.

The fix is a decision you make in the prompt. Writing from the **specification** instead of the
code took detection from $9.6\%$ to $34.6\%$, at a cost of fourteen points of coverage
({{eq:write-tests-from-the-spec}}). A different model does better still. You have to arrange
independence in how the system is built, because in an agent loop the implementation is already in
context.

Debugging and refactoring look the same and are not. **Debugging is handed its checker.** A failing
test gives you localisation, a check, a stopping rule and a regression guard all at once. So
debugging success moved only $+6.7$ points across the whole range of coverage. **Refactoring must
find a checker already there.** So its safety is coverage ({{eq:refactoring-safety-is-coverage}}),
and it moved $+12.3$ points, nearly twice as far. And the need runs opposite to the safety.
Refactoring succeeded $97.1\%$ of the time in well-kept code and $83.8\%$ in code nobody
understands ({{eq:worst-code-is-least-covered}}).

The two listings answer each other. **Characterisation tests** record current behaviour. They need
fidelity, not independence, and that is exactly what tests generated from code supply. They raised
refactoring safety on old code from $87.5\%$ to $96.9\%$. The biggest gains came where coverage was
worst ({{eq:characterise-then-refactor}}).

So the advice flips depending on the task. The question that tells you which way fits in one
sentence: **does this artefact assert what the code should do, or record what it currently does?**
The first needs independence. The second needs fidelity. You get them by opposite methods, and
mixing them up is the failure this chapter is about.

## 21. Further Reading

{{cite:wang2025solvedcorrectly}} on what an incomplete specification lets through, which is this
chapter's starting point. It also covers differential testing as characterisation done while the
code runs.

{{cite:lu2024aiscientist}} for the self-judging pattern in its purest form. See
{{ch:aids-autonomous}} for a measurement of what correlation does to a reported number.

{{cite:jimenez2023swebench}} and {{cite:chan2024mlebench}} for benchmarks whose grading depends
entirely on suites written by humans from intent. That is what makes them evidence.

{{ch:aise-repo}} for reproduction, and {{ch:ag-planning}} for the checkpoint argument that decides
how big each refactoring step should be.
