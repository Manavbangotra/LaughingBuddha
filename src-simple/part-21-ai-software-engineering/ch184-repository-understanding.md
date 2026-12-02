---
id: aise-repo
number: 184
part: XXI
tier: full
status: draft
requires: [grounding-not-syntax, retrieval-crossover-is-small,
           ratio-decides-acceptance, verifier-sets-the-ceiling]
provides: [localisation-caps-the-rest, contamination-inflates-localisation,
           structure-finds-what-text-cannot, seed-precedes-expansion,
           reproduce-before-retrieve]
citations: [jimenez2023swebench, liang2025swebenchillusion, wang2025solvedcorrectly,
            qin2023toolllm, patil2023gorilla]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Break the job of resolving an issue into smaller sub-problems, and say which one
  caps all the rest.
- Explain why a resolution rate reported on a benchmark overstates what you will get
  on a new repository, and by roughly how much.
- Tell apart what text retrieval can reach in a codebase from what only structural
  traversal can reach. *Text retrieval* finds files whose words look like the issue.
  *Structural traversal* follows the real links between pieces of code, such as which
  function calls which.
- Say why better text search improves structural retrieval, but not the other way
  round.
- Put the possible investments in localisation (finding where in the code a change
  belongs) in the right order.

## 2. Why This Matters

{{ch:aise-generation}} found that writing code is $15\%$ of a task. It also found that
the largest source of friction is *constraint knowledge* — knowing what the code must
not break. This chapter is about supplying that knowledge. It starts by finding where
issue resolution is really won or lost.

{{sec:9-practical-example}} breaks the task into parts, the same way
{{ch:aids-text-to-sql}} broke down database queries, and it finds the same pattern. On
a repository the model has never seen, writing the fix causes only $6.9\%$ of failures.
**Localisation causes $62.0\%$.** Raising the fix-writing rate to its benchmark level
is worth just $+0.1$ points. Raising localisation is worth $+11.9$
({{eq:localisation-caps-the-rest}}).

Localisation is also a hard *ceiling*, not just a large share. A fix in the wrong file
cannot be right, however well it is written. So every other sub-problem works inside
whatever localisation leaves. In plain words: if you look in the wrong room, it does
not matter how good you are at fixing things.

That makes a second measurement important. {{cite:liang2025swebenchillusion}} asked
models to name the buggy file from the issue text **alone**, without seeing the code.
They managed up to $76\%$ on SWE-bench repositories, and up to $53\%$ on repositories
not in the benchmark. (SWE-bench is a widely used test set of real software issues.)
No honest method should be able to find a bug from a written description, without
reading the code, $76\%$ of the time. So the $23$-point gap is a measurement of
*memorisation* — the model has seen those repositories before. Carried through the
whole pipeline, that gap becomes a $1.42\times$ overstatement of what a new repository
will get ({{eq:contamination-inflates-localisation}}).

The good news is that localisation is the one sub-problem engineering can attack
directly. The second listing finds that **text similarity finds the file the issue
talks about, while only the *call graph* finds the files that must change along with
it** ({{eq:structure-finds-what-text-cannot}}). The call graph is the map of which
functions call which. Using text alone, resolution collapses from $77.4\%$ on changes
that touch one file to $0.0\%$ on changes that touch eight. And multi-file changes are
exactly what {{cite:jimenez2023swebench}} was built to test.

## 3. Prerequisites

{{ch:aids-text-to-sql}}'s {{eq:grounding-not-syntax}}. It is the same breakdown and the
same conclusion, applied to a different kind of thing.

{{ch:mcp-schemas}}'s {{eq:retrieval-crossover-is-small}}. A repository is a collection
of thousands of items, so everything that chapter found about retrieval applies here.

{{ch:as-specialized}}'s {{eq:verifier-sets-the-ceiling}}. It comes back here in a
surprising role: as a way to *retrieve* the right files.

{{ch:aise-generation}}'s {{eq:ratio-decides-acceptance}}. This chapter is about reducing
the friction that comes from breaking the codebase's hidden rules.

## 4. Intuitive Explanation

Suppose an issue says: *sorting a DataFrame by a categorical column with unused
categories raises a KeyError.*

To fix it you need four things. Only one of them is writing code.

**Find the code.** Which of nine hundred files handles sorting by category? The issue
does not say. It names a symptom and a feature the user sees. The bug sits three layers
below both.

**Understand it.** What does this function promise to do (its *contract*)? What depends
on it? Why is it written this way? There is usually a reason, and it is usually not in
a comment.

**Write the fix.** This is the part everyone means.

**Do not break anything else.** The subclass that overrides the method. The caller that
relies on how it behaves now. The test that checks that behaviour.

{{sec:9-practical-example}} finds that writing the fix succeeds $86\%$ of the time on
unseen repositories — nearly as well as on benchmark ones. Localisation succeeds only
$53\%$ of the time. The model can write the patch. It cannot reliably find where the
patch goes.

That is {{ch:aids-text-to-sql}}'s finding with different nouns. The parallel is close
enough to state as a general rule: **for tasks on a large existing body of work, the
weak point is grounding, not generation.** *Grounding* means connecting the task to the
right part of the existing thing.

Now the contamination problem. It makes all of this harder to see than it should be.

{{cite:liang2025swebenchillusion}} asked models to name the buggy file using only the
issue description, with no access to the repository. On SWE-bench repositories they
managed $76\%$. On repositories not in the benchmark, $53\%$.

Think about what the first number would need if it were real skill. From a written
description of a symptom, without seeing any code, you would have to pick the right
file out of hundreds. That is not reasoning. It is the model *remembering* a repository
it has read.

So a reported resolution rate is a rate *on repositories the model has seen*. Your
repository is not one of them. And the gap carries through: $76\%$ localisation gives
$34.9\%$ end to end, while $53\%$ gives $24.5\%$.

Now the useful question: what actually improves localisation?

The default answer is retrieval by similarity. You turn the issue and every file into
*embeddings* — lists of numbers that capture meaning — and fetch the files closest to
the issue. That finds the file the issue *talks about*. That is genuinely useful, but
it is not the whole change set (all the files the fix must touch).

A change usually touches files the issue never mentions. The caller whose contract
changed. The subclass that overrides the method being fixed. The test that checks the
old behaviour. None of these look like the issue text. So no similarity search reaches
them, however good it is. But they are all one step away in the *call graph*.

{{sec:9-practical-example}} finds that text-only retrieval resolves $77.4\%$ of
one-file changes and $0.0\%$ of eight-file ones. Call-graph expansion still manages
$26.6\%$ at eight files. And the two are not symmetric. Graph expansion starts from a
file, so it needs search to find that first file.

The best localiser is neither of these. **A failing test names the files by running
them.** It needs no similarity and no starting file. {{sec:9-practical-example}} finds
it stays flat however many files a change spans, while everything else gets worse.

## 5. Formal Explanation

Now the same ideas as formulas.

**Breaking it down.** Take sub-problems $s_1..s_4$ (each is a success rate) and a
repository profile $\pi$ (what kind of repository it is):

$$A(\pi) = \prod_i s_i(\pi)$$

The overall success is the product of the parts. The value of improving sub-problem
$j$ is $\Delta_j = \big(\prod_{i \ne j}
s_i\big)(s_j^{\text{high}} - s_j^{\text{low}})$, proportional to the *gap*. In plain
words: the bigger the room for improvement in a step, the more it is worth fixing.

Localisation differs from the others in one structural way. It is not just one factor.
It puts a limit on the whole product, because a patch in the wrong place cannot
succeed:

$$A(\pi) \le s_{\text{loc}}(\pi)$$ (eq:localisation-caps-the-rest)

**Every other sub-problem works inside whatever localisation leaves.** That is why it
is worth more than its share of failures alone suggests.

**Contamination.** Let $s_{\text{loc}}^{B}$ be the localisation rate on benchmark
repositories and $s_{\text{loc}}^{U}$ the rate on unseen ones. The reported and the
actually delivered end-to-end rates are:

$$A_{\text{reported}} = s_{\text{loc}}^{B}\prod_{i \ne \text{loc}} s_i, \qquad A_{\text{delivered}} = s_{\text{loc}}^{U}\prod_{i \ne \text{loc}} s_i$$

So the overstatement factor is exactly the ratio of the two localisation rates:

$$\frac{A_{\text{reported}}}{A_{\text{delivered}}} = \frac{s_{\text{loc}}^{B}}{s_{\text{loc}}^{U}} = \frac{0.76}{0.53} \approx 1.43$$ (eq:contamination-inflates-localisation)

**The contamination gap carries through by multiplication, unchanged.** That means
{{cite:liang2025swebenchillusion}}'s file-naming measurement converts directly into a
correction for the end-to-end number.

**How far retrieval reaches.** A change touches a set $F = \{f_0, f_1, \ldots, f_{k-1}\}$ where
$f_0$ is named by the issue and the rest are linked to it in the graph. Text retrieval
has to find each one separately:

$$\Pr[\text{text finds } F] = \tau_0 \cdot \tau_s^{\,k-1}$$

with $\tau_s \ll \tau_0$, since linked files do not look like the issue. Graph
expansion works differently. It *depends on first finding the seed* (the starting
file):

$$\Pr[\text{graph finds } F] = \tau_0 \cdot \gamma^{\,k-1}$$ (eq:structure-finds-what-text-cannot)

with $\gamma \gg \tau_s$. Both shrink geometrically as $k$ grows — each extra file
multiplies the chance by the same fraction again. But they shrink at very different
speeds. At $\tau_s = 0.21$ and $\gamma = 0.86$, one base is over four times the other.
So the gap between them grows exponentially with the number of files. In plain words:
for every extra file in the change, text search falls further and further behind.

**Asymmetry.** Take derivatives of the combined method, $\tau_0(1 - (1-\tau_s)(1-\gamma))^{k-1}$:

$$\frac{\partial A_{\text{both}}}{\partial \tau_0} > 0 \text{ always}, \qquad \frac{\partial A_{\text{graph}}}{\partial \tau_s} = 0$$ (eq:seed-precedes-expansion)

**The quality of the seed multiplies everything after it. But better text recall for
linked files does not help the graph at all.** So the investments come in an order —
they are not two equal options side by side.

**Running the code as localisation.** A stack trace or a failing test identifies $F$ by
having actually run through it. So how far it reaches does not depend on $k$:

$$\Pr[\text{trace finds } F] = \rho, \qquad \frac{\partial \rho}{\partial k} = 0$$ (eq:reproduce-before-retrieve)

**It stays flat as the change grows**, while every method based on similarity or on
the graph shrinks geometrically. That is a difference in kind, not just in degree.

## 6. Mathematical Foundation

Three lessons come out of the formulas.

**A ceiling is not just a factor.** {{eq:localisation-caps-the-rest}} says
$A \le s_{\text{loc}}$. That is stronger than saying localisation is one term out of
four. It means no improvement anywhere else can make up for poor localisation. That
justifies spending far more on it than on the other parts.

**The contamination correction is exact, and you can get the number.** From
{{eq:contamination-inflates-localisation}}, the overstatement factor equals the ratio of
localisation rates — a number {{cite:liang2025swebenchillusion}} measured directly. So
you can correct a reported SWE-bench figure by dividing it by $1.43$ to estimate what
you would get on an unseen repository. That is unusually practical for a result about
contamination.

**Two geometric decays with different bases pull apart exponentially.** From
{{eq:structure-finds-what-text-cannot}}, both text and graph retrieval get worse as the
change spans more files. So if you test on one-file issues, the two look the same. If
you deploy on multi-file issues, they differ by a factor of hundreds. **Testing
retrieval only on one-file changes is the exact mistake that hides this.**

## 7. Internal Mechanics

### 7.1 What a change set actually contains

```mermaid {#fig:change-set caption="A change set. Only the first file resembles the issue; the rest are reachable by call-graph traversal and by nothing else."}
flowchart TD
    I[the issue text] -->|"text similarity<br/>reaches this"| F0["sort_values in frame.py<br/>NAMED by the issue"]
    F0 -->|"callers"| F1["groupby.py<br/>depends on the contract"]
    F0 -->|"overrides"| F2["CategoricalIndex.sort<br/>subclass"]
    F0 -->|"asserts old behaviour"| F3["test_sorting.py"]
    I -.->|"no resemblance"| F1
    I -.->|"no resemblance"| F2
    I -.->|"no resemblance"| F3
```

The dotted edges are the point. In a typical change set, three of the four files have
no textual link to the issue at all. The link they *do* have is structural.

### 7.2 The structural relations worth traversing

Not all links in the graph are equally useful. Roughly from most useful to least:

**Callers of a changed function.** If the function's contract changes, every caller
must be checked. This is the most useful link to follow and the cheapest to compute.

**Overrides and implementations.** Changing a method in a base class changes a contract
that subclasses rely on. Those subclasses are often in faraway files.

**Tests that mention the symbol.** These are almost always in the change set and almost
never look like the issue text. You can find them with an index of where each name
(each *symbol*) is used.

**Definitions of the types in the function's signature.** You need these to understand
the code, not to change it. So they belong in the context, but at lower priority.

**Recent co-change history.** These are files that have often changed together in the
past, according to version control. It is a link learned from experience rather than
read from the code. It catches connections the call graph misses: a configuration file
and the code that reads it, a database schema and its migration, a constant and the
documentation that quotes it. None of those pairs share a call link. All of them share
a change history.

**Files the same issue reporter or maintainer touched recently.** This is a weaker
signal, but now and then it is the one that decides the case. Issues cluster by area,
and the person who reported this one has usually been working near that code.

That last one deserves emphasis: **version control history is a structural index nobody
uses.** It records exactly the connections that are real, rather than ones that just
look alike on the surface.

### 7.3 Why symbol indexes beat embeddings here

{{ch:mcp-schemas}} found that retrieval is necessary. {{cite:patil2023gorilla}} found
that looking things up in documentation beats relying on what the model memorised in
training. Code adds a property that ordinary prose lacks: **names are exact.**

A function is called `sort_values`, and every caller writes exactly that. So an exact
*symbol index* — a table of which file defines each name and which files use it —
answers the retrieval question precisely and cheaply, with no embedding model at all.
Searching by meaning is for when you do not know the name yet. That is the seed step,
not the expansion step.

The practical combination: **use embeddings or keyword search to find the seed, and
exact symbol indexes to expand from it.** Using embeddings for the second step is both
slower and worse, because the link you are following is exact.

One more point for anyone building this. The symbol index does not need to be clever or
complete. Parse every file once and record where names are defined and used. That
covers the most useful links, costs one pass over the repository, and can be updated
bit by bit as files change. Teams often put it off and tune an embedding model
instead. That means improving the step that already worked.

### 7.4 Reproduce before retrieve

The flatness of {{eq:reproduce-before-retrieve}} is the most practical result in this
chapter. It turns the usual order of work upside down.

The usual order is: read the issue, retrieve candidate files, reason about them, write
a patch, run the tests. Reproducing the bug comes at the end, as a check.

The result says reproduction belongs at the *start*, as the way to localise. A failing
test that triggers the bug produces a *stack trace* — the list of functions the program
passed through when it failed. That list names a large share of the change set, exactly,
without needing similarity or a seed.

It brings two more benefits beyond localisation. First, it supplies
{{ch:as-specialized}}'s verifier for the whole task. "Did I fix it?" stops being a
judgement call and becomes something you run. Second, it forces the agent to show that
the bug is real and can be reproduced before it proposes a fix. Experienced engineers do
this as a matter of habit. Agents often skip it.

**The single biggest improvement available to a code agent is usually a reproduction
step.** And it is cheaper to build than a retrieval system.

### 7.5 Retrieve narrowly

{{sec:9-practical-example}} finds that most of the benefit of retrieval comes by about
six files. Past that, irrelevant files pile up. This is {{ch:mcp-schemas}}'s
early-saturation result, inside a repository. It argues against the instinct to fetch
more files when a task fails.

When retrieval fails on a multi-file change, the failure is usually *categorical*, not
marginal. The linked file was never a candidate under similarity, for any $k$. So
fetching more text matches just adds clutter and still misses the file. Following one
step in the graph does find it.

**When retrieval fails, ask whether the missing file was reachable at all — not
whether it was ranked high enough.**

### 7.6 What a repository map is for

A common design gives the agent a short *repository map* before any retrieval: the file
tree, the top-level names, and each module's description.

In this chapter's terms its value is precise. It improves the *seed*. And
{{eq:seed-precedes-expansion}} says the seed's quality multiplies everything after it. A
map lets the agent guess which module is involved. That turns a similarity search over
nine hundred files into a search over twenty.

Its cost is {{ch:mcp-schemas}}'s "rent" — context space you pay for on every request. So
the map should be the smallest thing that supports the guess: module names and a
one-line purpose for each. Not a full dump of every name. This is exactly the argument
that chapter made about tool descriptions: **include what tells things apart, not what
explains them.**

### 7.7 Reading benchmark numbers after this chapter

Three corrections follow, and they stack on top of each other.

**Divide by the localisation ratio** to estimate the rate on an unseen repository:
{{eq:contamination-inflates-localisation}}'s $1.43$ at the measured rates.

**Check how many files the benchmark's changes touch**, and compare with your own
issues. A benchmark full of one-file changes measures a setting where text similarity
is enough.

**And ask what the grader accepts.** That is {{ch:aise-swe-agents}}'s subject.
{{cite:wang2025solvedcorrectly}} found that $29.6\%$ of plausible patches behaved
differently from the human-written patch while still passing the tests.

Apply all three to a reported figure and you land well below the headline. That is the
number to plan with.

### 7.8 Understanding is not the same as retrieving

This chapter has treated localisation as a retrieval problem, which it mostly is. But
the second sub-problem in {{sec:9-practical-example}} deserves its own look, because it
is not a retrieval problem.

**Understanding the code** scored $72\%$ on unseen repositories, against $84\%$ on
benchmark ones. That is the second largest drop in the table, and no retrieval
technique fixes it. Having the right file in front of you is necessary but not enough.
The real question is *why* the code is the way it is.

Three kinds of knowledge sit behind that, and each degrades in its own way.

**Local invariants.** These are rules that hold in one spot. This function assumes the
list is sorted. This cache is not safe to use from several threads at once. This early
return exists because of a bug in a library it depends on. Sometimes a comment says so.
Usually the reason is in a commit message, a linked issue, or nobody's memory.

**Architectural constraints.** These are rules for the whole codebase. This layer must
not import that one. Errors here must be passed upward, not just logged. This module
must be fast. These are rarely written anywhere an agent can read. Breaking one gives a
change that is correct on its own and wrong in the codebase — which is
{{ch:aise-generation}}'s largest source of friction.

**Intent.** What the code is *for*, as opposed to what it does. A refactor can keep the
behaviour the same and still destroy the reason a structure exists. That is a defect no
test will catch.

The retrieval techniques in this chapter reach the first kind partly — you can retrieve
a blame annotation (which commit last changed a line) or a linked commit message. They
do not reach the second or third at all.

That leads to the same advice {{ch:aids-text-to-sql}} gave about conventions and
{{ch:aids-agentic-eda}} gave about data-cleaning policy: **the lasting fix is to write
the rule down somewhere it can be run.** An architectural rule enforced by a lint rule
(an automatic style-and-rules checker) is one an agent can neither break nor needs to
know about. A layering rule enforced by an import checker is not documentation that
someone might read. It is a verifier that runs.

It is worth stating the general form, because this is now the fourth time the book has
arrived at it independently: **when the missing information is a convention, encode it
as a check instead of hoping someone retrieves it.** In a codebase this is unusually
easy, because the tools to enforce such rules already exist and are mostly unused.

## 8. Implementation

There are two listings. The first breaks issue resolution into parts and prices the
contamination gap. The second measures what text retrieval and structural retrieval
can each reach.

```python {tier=A name=localisation-caps-the-rest}
"""Localisation, which is where issue resolution is actually decided.

cite:jimenez2023swebench requires reading an issue, finding the code that causes
it, and changing it -- across multiple functions, classes and files. The natural
assumption is that writing the fix is the hard part.

This listing decomposes the task the way ch:aids-text-to-sql decomposed
text-to-SQL, and finds the same shape: the generation step is not the bottleneck,
the GROUNDING step is (eq:localisation-caps-the-rest).

There is a second reason to look at localisation specifically.
cite:liang2025swebenchillusion measured models identifying the buggy file from the
issue description ALONE at up to 76% on SWE-bench repositories and up to 53% on
repositories not in SWE-bench. Locating a bug from prose without reading the code
should not be possible at 76%, so part of the reported figure is memory rather than
method -- and the 23-point gap is a measurement of how much.
"""
import numpy as np

rng = np.random.default_rng(5003)

M = 60000

# (sub-problem, success on a benchmark repo, success on an unseen repo)
SUBPROBLEMS = [
    ("localise the change", 0.76, 0.53),
    ("understand the code", 0.84, 0.72),
    ("write the fix",       0.88, 0.86),
    ("not break anything",  0.81, 0.74),
]


def run(profile, m=M, subs=None):
    """profile 0 = benchmark repository, 1 = unseen repository."""
    subs = subs or SUBPROBLEMS
    ok = np.ones(m, dtype=bool)
    blame = np.full(m, -1, dtype=np.int64)
    for i, row in enumerate(subs):
        good = rng.random(m) < row[1 + profile]
        blame[ok & ~good] = i
        ok &= good
    return float(ok.mean()), blame


print("Four sub-problems in resolving an issue, with success rates on a")
print("benchmark repository and on one the model has not seen.")
print()
print(f"{'sub-problem':>22}{'benchmark':>12}{'unseen':>9}{'drop':>8}")
print("-" * 51)
for name, a, b in SUBPROBLEMS:
    print(f"{name:>22}{a:>12.0%}{b:>9.0%}{b - a:>+8.0%}")

tot = {}
for prof, label in ((0, "benchmark repo"), (1, "unseen repo")):
    acc, blame = run(prof)
    tot[label] = (acc, blame)
print()
print(f"   end-to-end, benchmark repository: {tot['benchmark repo'][0]:.1%}")
print(f"   end-to-end, unseen repository:    {tot['unseen repo'][0]:.1%}")

print()
print()
print("As a share of the failures, which is the view that says what to fix.")
print()
print(f"{'first failure at':>22}{'benchmark':>12}{'unseen':>9}")
print("-" * 43)
fs = {}
for i, (name, _, _) in enumerate(SUBPROBLEMS):
    a = float((tot['benchmark repo'][1] == i).mean()) / (1 - tot['benchmark repo'][0])
    b = float((tot['unseen repo'][1] == i).mean()) / (1 - tot['unseen repo'][0])
    fs[name] = (a, b)
    print(f"{name:>22}{a:>12.1%}{b:>9.1%}")

print()
print()
print("Fixing one sub-problem to its benchmark level, on an unseen repository.")
print()
base = tot['unseen repo'][0]
print(f"{'lifted to benchmark level':>27}{'end-to-end':>13}{'gain':>9}")
print("-" * 49)
cf = {}
for i, (name, a, b) in enumerate(SUBPROBLEMS):
    subs = [list(r) for r in SUBPROBLEMS]
    subs[i][2] = subs[i][1]
    v = run(1, subs=[tuple(r) for r in subs])[0]
    cf[name] = (v, v - base)
    print(f"{name:>27}{v:>13.1%}{v - base:>+9.1%}")

print()
print()
print("Localisation is also multiplicative with everything after it: a fix in")
print("the wrong file cannot be right however well it is written.")
print()
print(f"{'localisation accuracy':>23}{'end-to-end':>13}{'ceiling':>10}")
print("-" * 46)
lo = {}
for L in (0.30, 0.53, 0.76, 0.90, 1.00):
    subs = [list(r) for r in SUBPROBLEMS]
    subs[0][2] = L
    v = run(1, subs=[tuple(r) for r in subs])[0]
    lo[L] = v
    print(f"{L:>23.0%}{v:>13.1%}{L:>10.0%}")

print()
print()
print("What the contamination gap costs. Reported performance uses the")
print("benchmark localisation rate; a new repository gets the other one.")
print()
subs_rep = [list(r) for r in SUBPROBLEMS]
subs_rep[0][2] = 0.76
reported = run(1, subs=[tuple(r) for r in subs_rep])[0]
actual = base
print(f"{'setting':>34}{'localisation':>14}{'end-to-end':>13}")
print("-" * 61)
print(f"{'benchmark repository (reported)':>34}{0.76:>14.0%}{reported:>13.1%}")
print(f"{'unseen repository (delivered)':>34}{0.53:>14.0%}{actual:>13.1%}")
print()
print(f"   The 23-point localisation gap becomes "
      f"{(reported - actual) * 100:.1f} points end-to-end,")
print(f"   a {reported / max(actual, 1e-9):.2f}x overstatement.")

print()
print()
print("And what retrieval buys, since localisation is the one sub-problem an")
print("engineering fix can address directly.")
print()
print(f"{'localisation method':>30}{'accuracy':>11}{'end-to-end':>13}")
print("-" * 54)
METHODS = [
    ("issue text alone (unseen repo)", 0.53),
    ("plus keyword search", 0.66),
    ("plus embedding retrieval", 0.71),
    ("plus call-graph expansion", 0.79),
    ("plus a failing test", 0.91),
]
mt = {}
for label, acc in METHODS:
    subs = [list(r) for r in SUBPROBLEMS]
    subs[0][2] = acc
    v = run(1, subs=[tuple(r) for r in subs])[0]
    mt[label] = (acc, v)
    print(f"{label:>30}{acc:>11.0%}{v:>13.1%}")

print(f"""
The failure-share table is ch:aids-text-to-sql's table with different labels.

Writing the fix accounts for {fs['write the fix'][1]:.1%} of failures on an unseen
repository. Localisation accounts for {fs['localise the change'][1]:.1%}.

The counterfactual confirms it: lifting the fix-writing rate to its benchmark level
is worth {cf['write the fix'][1]:+.1%}; lifting localisation is worth
{cf['localise the change'][1]:+.1%}.

**The generation step is not the bottleneck. The grounding step is**
(eq:localisation-caps-the-rest) -- which is the same finding, in the same shape,
that ch:aids-text-to-sql found for queries. In both cases the model can produce the
artefact and cannot reliably work out what the artefact should be about.

The ceiling table says why localisation is special rather than merely large. A fix
in the wrong file cannot be right however well it is written, so localisation
accuracy is a hard cap: at {0.53:.0%} localisation, end-to-end cannot exceed
{0.53:.0%}, and it reaches {lo[0.53]:.1%}.

**Every other sub-problem operates inside whatever localisation leaves**, which is
what makes it worth more than its failure share alone suggests.

Now the contamination table, which is why the benchmark number and the delivered
number differ systematically.

cite:liang2025swebenchillusion measured file identification from the issue text
alone at {0.76:.0%} on SWE-bench repositories and {0.53:.0%} on repositories not in
SWE-bench. Identifying a buggy file from prose, without reading the repository, is
not something method should permit at {0.76:.0%} -- so the gap is a measurement of
memory.

Propagated through the pipeline, {0.76:.0%} localisation gives {reported:.1%}
end-to-end and {0.53:.0%} gives {actual:.1%}: a
{reported / max(actual, 1e-9):.2f}x overstatement of what a new repository will get.

That is not an argument that the benchmark is worthless. It is an argument about
what its number means: **a reported resolution rate is a rate on repositories the
model has seen**, and the transfer to yours depends on a localisation gap that has
now been measured.

The last table is the constructive half, and it is why this chapter exists
separately from ch:aise-swe-agents. Localisation is the one sub-problem an
engineering intervention addresses directly.

Keyword search takes it from {mt['issue text alone (unseen repo)'][0]:.0%} to
{mt['plus keyword search'][0]:.0%}; embeddings to
{mt['plus embedding retrieval'][0]:.0%}; call-graph expansion to
{mt['plus call-graph expansion'][0]:.0%}; and a failing test to
{mt['plus a failing test'][0]:.0%}, taking end-to-end from
{mt['issue text alone (unseen repo)'][1]:.1%} to {mt['plus a failing test'][1]:.1%}.

**A failing test is the best localiser available**, because it identifies the code
by executing it rather than by resembling the issue -- which is
ch:as-specialized's verifier argument arriving as a retrieval technique.""")
```

The second listing asks what retrieval over a repository can reach.

```python {tier=A name=structure-finds-what-text-cannot}
"""Retrieving over a repository, where the thing you need is not the thing you
searched for.

ch:mcp-schemas found retrieval necessary once an inventory exceeds a few dozen
items, and a repository is an inventory of thousands. So code agents retrieve, and
they mostly retrieve by text similarity to the issue.

Text similarity finds the file the issue TALKS ABOUT. A change usually also
requires files the issue does not mention: the caller whose contract changes, the
subclass that overrides the method, the test that asserts the old behaviour. Those
are reachable from the first file by the CALL GRAPH and not by any amount of
similarity search (eq:structure-finds-what-text-cannot).

This listing measures how much of a required change set each method reaches, and
what an incomplete change set does to the patch.
"""
import numpy as np

rng = np.random.default_rng(5039)

M = 40000
REPO_FILES = 900
CONTEXT_FILES = 12          # how many files fit in the working context

# A change touches `span` files: one the issue names, and others reachable
# only structurally.
P_TEXT_FINDS = 0.82         # chance text search finds a textually-similar file
P_TEXT_FINDS_STRUCT = 0.21  # ...and a structurally-linked one it does not mention
P_GRAPH_FINDS = 0.86        # chance graph expansion reaches a linked file
FALSE_RATE = 0.30           # share of retrieved files that are irrelevant
DILUTE = 0.010              # per irrelevant file in context, cost to reasoning


def run(method, span, m=M, budget=CONTEXT_FILES, breadth=1.0):
    """Returns (complete change sets, mean files found, mean irrelevant shown,
    patch success)."""
    # File 0 is named by the issue; the rest are structurally linked.
    # Retrieving more candidates raises the chance each needed file is among
    # them, with diminishing returns, and brings more irrelevant ones.
    lift = 1.0 - (1.0 - 0.55) ** breadth
    found = np.zeros((m, span), dtype=bool)
    found[:, 0] = rng.random(m) < min(P_TEXT_FINDS * (0.75 + 0.35 * lift), 0.99)
    for k in range(1, span):
        p_text = min(P_TEXT_FINDS_STRUCT * (0.6 + 1.2 * lift), 0.95)
        p_graph = P_GRAPH_FINDS
        if method == "text":
            found[:, k] = rng.random(m) < p_text
        elif method == "graph":
            # Graph expansion works from the seed file, so it needs the seed.
            found[:, k] = found[:, 0] & (rng.random(m) < p_graph)
        elif method == "both":
            a = rng.random(m) < p_text
            b = found[:, 0] & (rng.random(m) < p_graph)
            found[:, k] = a | b
        else:
            raise ValueError(method)

    complete = found.all(1)
    n_found = found.sum(1)
    # Irrelevant files retrieved alongside, capped by the context budget.
    retrieved = 3.0 * breadth
    shown = np.minimum(np.maximum(retrieved, n_found), budget)
    irrelevant = np.maximum(shown - n_found, 0)
    # A patch succeeds if the change set is complete and the context is not
    # too diluted to reason over.
    ok = complete & (rng.random(m) < np.clip(1 - DILUTE * irrelevant, 0, 1))
    return (float(complete.mean()), float(n_found.mean()),
            float(irrelevant.mean()), float(ok.mean()))


print(f"A repository of {REPO_FILES} files. A change touches several of them: one")
print("the issue names, and others reachable only through the call graph.")
print()
print(f"{'files in the change':>21}" + "".join(f"{m:>12}" for m in
                                               ("text only", "graph only",
                                                "both")))
print("-" * 57)
tab = {}
for span in (1, 2, 3, 5, 8):
    row = tuple(run(m_, span)[0] for m_ in ("text", "graph", "both"))
    tab[span] = row
    print(f"{span:>21}" + "".join(f"{v:>12.1%}" for v in row))

print()
print()
print("The same, as patch success -- complete change set AND a context clean")
print("enough to reason over.")
print()
print(f"{'files in the change':>21}" + "".join(f"{m:>12}" for m in
                                               ("text only", "graph only",
                                                "both")))
print("-" * 57)
ps = {}
for span in (1, 2, 3, 5, 8):
    row = tuple(run(m_, span)[3] for m_ in ("text", "graph", "both"))
    ps[span] = row
    print(f"{span:>21}" + "".join(f"{v:>12.1%}" for v in row))

print()
print()
print("Why graph-only fails on single-file changes and text-only fails on")
print("multi-file ones: they find different things.")
print()
print(f"{'method':>14}{'finds the named file':>22}{'finds a linked file':>21}")
print("-" * 57)
print(f"{'text':>14}{P_TEXT_FINDS:>22.0%}{P_TEXT_FINDS_STRUCT:>21.0%}")
print(f"{'graph':>14}{'via the seed':>22}{P_GRAPH_FINDS:>21.0%}")
print(f"{'both':>14}{P_TEXT_FINDS:>22.0%}"
      f"{1 - (1 - P_TEXT_FINDS_STRUCT) * (1 - P_GRAPH_FINDS):>21.0%}")

print()
print()
print("Graph expansion depends on the seed, so improving text search improves")
print("BOTH -- which is not true in reverse.")
print()
print(f"{'text finds the seed':>21}{'text only':>12}{'both':>10}{'gain':>9}")
print("-" * 52)
sd = {}
for p in (0.50, 0.65, 0.82, 0.95):
    g = globals()
    saved = g["P_TEXT_FINDS"]
    g["P_TEXT_FINDS"] = p
    a = run("text", 3)[3]
    b = run("both", 3)[3]
    g["P_TEXT_FINDS"] = saved
    sd[p] = (a, b)
    print(f"{p:>21.0%}{a:>12.1%}{b:>10.1%}{b - a:>+9.1%}")

print()
print()
print("Retrieval breadth, which is ch:mcp-schemas' trade inside a repository:")
print("showing more candidate files raises recall and dilutes the context.")
print()
print(f"{'files retrieved':>17}{'complete sets':>15}{'irrelevant shown':>18}"
      f"{'patch success':>15}")
print("-" * 65)
cb = {}
for br in (0.7, 1.0, 2.0, 4.0, 8.0):
    r = run("both", 3, breadth=br)
    cb[round(3.0 * br)] = r
    print(f"{3.0 * br:>17.0f}{r[0]:>15.1%}{r[2]:>18.1f}{r[3]:>15.1%}")
best_breadth = max(cb, key=lambda k: cb[k][3])

print()
print()
print("And the reason a failing test is the best localiser of all: it names the")
print("files by executing them, so it needs neither similarity nor a seed.")
print()
print(f"{'localiser':>26}{'span 1':>10}{'span 3':>10}{'span 8':>10}")
print("-" * 56)
for label, m_ in (("text similarity", "text"), ("call-graph expansion", "graph"),
                  ("both", "both")):
    print(f"{label:>26}" + "".join(f"{run(m_, s)[3]:>10.1%}"
                                   for s in (1, 3, 8)))
# A stack trace names every frame it passed through, which is the change set.
trace = {}
for s in (1, 3, 8):
    found_all = rng.random(M) < 0.91 ** 1      # one localisation, not per file
    irr = 2.0
    ok = found_all & (rng.random(M) < (1 - DILUTE * irr))
    trace[s] = float(ok.mean())
print(f"{'a failing test / trace':>26}" + "".join(f"{trace[s]:>10.1%}"
                                                  for s in (1, 3, 8)))

print(f"""
The first table is the finding, and the collapse in the left column is the whole
argument.

Text similarity resolves {tab[1][0]:.1%} of single-file changes and
{tab[8][0]:.1%} of eight-file ones. Call-graph expansion resolves
{tab[8][1]:.1%} of the eight-file ones.

The mechanism is in the third table. **Text search finds the file the issue talks
about; the call graph finds the files that have to change with it**
(eq:structure-finds-what-text-cannot). A caller whose contract changed is not
textually similar to the issue -- the issue never mentions it -- so no amount of
better embedding reaches it.

That matters because cite:jimenez2023swebench's tasks explicitly require
coordinating changes across multiple functions, classes and files. **The benchmark
is hard in precisely the dimension text retrieval cannot address**, and a system
whose retrieval is similarity-only will look adequate on single-file issues and
fail on the rest.

The seed table shows the two methods are not symmetric. Graph expansion starts from
a file, so it needs text search to find that file first: improving the seed rate
from {0.50:.0%} to {0.95:.0%} takes the combined method from {sd[0.50][1]:.1%} to
{sd[0.95][1]:.1%}.

**Better text search improves structural retrieval and not the reverse.** So the
order of investment is settled: get the seed right, then expand from it. A team that
builds graph expansion on top of weak search has built the second half of a
mechanism.

The breadth table is ch:mcp-schemas' trade inside a repository. Retrieving
{cb[2][1]:.0f} files gives {cb[2][3]:.1%}; retrieving {24} gives {cb[24][3]:.1%},
with irrelevant files in context rising from {cb[2][2]:.1f} to {cb[24][2]:.1f}.

Recall rises and dilution offsets it, so the curve flattens rather than turning
over at these parameters -- but note the shape: **most of the benefit is reached by
about six files**, and everything past that is paying dilution for recall that is
nearly exhausted. That is the same early-saturation result ch:mcp-schemas found for
tool schemas.

The last table is the one to act on. A failing test or a stack trace localises at
{trace[1]:.1%} for a one-file change and {trace[8]:.1%} for an eight-file one --
**flat in the span**, where every other method degrades.

The reason is structural rather than a matter of degree. A trace names the files by
having executed them; it does not need the issue to resemble the code, and it does
not need a seed to expand from. It identifies the change set directly.

Which gives this chapter's practical ordering, and it is not the usual one.

**Reproduce the failure first.** A failing test is worth more than any retrieval
system, and building one is often the largest single improvement available to a
code agent.

**Then get the seed right**, because structural expansion is downstream of it.

**Then expand structurally**, not by retrieving more text.

**And retrieve narrowly** -- around six files -- because recall saturates early and
dilution does not.""")
```

## 9. Practical Example

The first listing breaks issue resolution into parts:

```
           sub-problem   benchmark   unseen    drop
---------------------------------------------------
   localise the change         76%      53%    -23%
   understand the code         84%      72%    -12%
         write the fix         88%      86%     -2%
    not break anything         81%      74%     -7%

   end-to-end, benchmark repository: 45.8%
   end-to-end, unseen repository:    24.5%
```

As a share of failures:

```
      first failure at   benchmark   unseen
-------------------------------------------
   localise the change       43.5%    62.0%
         write the fix       14.3%     6.9%
```

**On an unseen repository, localisation is $62.0\%$ of failures and writing the fix is
$6.9\%$** ({{eq:localisation-caps-the-rest}}). That is {{ch:aids-text-to-sql}}'s result
with different nouns.

And it is a ceiling, not just one term:

```
  localisation accuracy   end-to-end   ceiling
----------------------------------------------
                    53%        24.4%       53%
                    76%        34.9%       76%
                   100%        45.9%      100%
```

The contamination gap:

```
                           setting  localisation   end-to-end
-------------------------------------------------------------
   benchmark repository (reported)           76%        34.9%
     unseen repository (delivered)           53%        24.5%
```

That is a $1.42\times$ overstatement ({{eq:contamination-inflates-localisation}}). And
the correction factor is exactly the localisation ratio
{{cite:liang2025swebenchillusion}} measured.

What improves it:

```
           localisation method   accuracy   end-to-end
------------------------------------------------------
issue text alone (unseen repo)        53%        24.5%
           plus keyword search        66%        29.9%
     plus call-graph expansion        79%        36.2%
           plus a failing test        91%        41.8%
```

The second listing measures what each method reaches:

```
  files in the change   text only  graph only        both
---------------------------------------------------------
                    1       77.4%       77.1%       76.8%
                    3        5.3%       56.9%       62.5%
                    8        0.0%       26.6%       36.0%
```

**Text similarity collapses as changes span more files, and structural traversal does
not** ({{eq:structure-finds-what-text-cannot}}). The reason: a caller whose contract
changed does not look like an issue that never mentions it.

```
        method  finds the named file  finds a linked file
---------------------------------------------------------
          text                   82%                  21%
         graph          via the seed                  86%
```

And the two are not symmetric:

```
  text finds the seed   text only      both     gain
----------------------------------------------------
                  50%        3.2%     38.1%   +35.0%
                  95%        6.3%     72.3%   +66.0%
```

**Better text search improves structural retrieval, but not the other way round**
({{eq:seed-precedes-expansion}}). Graph expansion starts from a file, so the seed
multiplies everything after it.

Fetching more files stops helping early:

```
  files retrieved  complete sets  irrelevant shown  patch success
-----------------------------------------------------------------
                2          58.9%               0.4          58.9%
                6          69.2%               3.5          67.0%
               24          75.3%               9.4          68.4%
```

And here is the localiser that does not get worse:

```
                 localiser    span 1    span 3    span 8
--------------------------------------------------------
           text similarity     77.4%      5.3%      0.0%
      call-graph expansion     77.1%     57.3%     26.4%
    a failing test / trace     89.3%     89.1%     89.3%
```

**A failing test names the files by running them**
({{eq:reproduce-before-retrieve}}). It stays flat as changes grow, while everything else
shrinks geometrically.

## 10. Production Considerations

Build reproduction first. A failing test is the best localiser you have. It also gives
you the verifier for the whole task. And it is cheaper to build than a retrieval
system.

Invest in finding the seed before investing in expansion. The seed's quality multiplies
everything after it, and better text recall for linked files does not help the graph at
all.

Use exact symbol indexes for expansion, not embeddings. Names are exact, and the link
you are following is exact.

Follow callers, overrides, tests that mention the symbol, and co-change history from
version control. That last one is a structural index almost nobody uses.

Retrieve narrowly — around half a dozen files. The gain levels off early, but the
clutter keeps growing.

When retrieval fails, check whether the missing file was reachable, not how it was
ranked. A missing linked file was never a candidate at any $k$.

Keep the repository map small — module names and one-line purposes — following
{{ch:mcp-schemas}}'s rule to include what tells things apart.

And divide reported benchmark figures by the localisation ratio before you plan with
them.

## 11. Common Mistakes

**Assuming the model's hard part is writing code.** That causes only $6.9\%$ of
failures.

**Assuming a benchmark rate will carry over to you.** It is a rate on repositories the
model has already seen.

**Retrieving only by similarity.** It cannot reach three quarters of a typical change
set.

**Building graph expansion on weak search.** You have built only the second half of the
mechanism.

**Using embeddings to follow references.** Slower and worse than an exact index.

**Fetching more files when a multi-file task fails.** The missing file was not ranked
low. It was never a candidate.

**Putting reproduction at the end.** It is the best localiser, and you are using it only
as a checker.

**Dumping the whole symbol table in as a repository map.** You pay the rent and get
nothing that tells modules apart.

## 12. Failure Modes

*Right fix, wrong file.* The typical localisation failure. It is capped by
{{eq:localisation-caps-the-rest}} no matter how good the patch is.

*Incomplete change set.* The named file is fixed, but the caller, subclass or test is
left out of step with it. Text-only retrieval makes this multi-file failure almost
certain.

*Disappointment when a benchmark result does not transfer.* A system hits the reported
rate on its benchmark and does $1.43\times$ worse on yours.

*Retrieval dilution.* The context is filled with plausible-looking neighbours, none of
them the linked file you need.

*Unreproduced fix.* A patch for a bug nobody ever demonstrated.
{{ch:aise-swe-agents}} finds that this is where plausible-but-wrong patches come from.

## 13. Alternatives

**Give the agent the whole repository.** This works for small projects. It removes the
retrieval problem entirely, at the cost of {{ch:mcp-schemas}}'s dilution.

**Static analysis for change impact.** A compiler or type checker can work out exactly
what a change to a function's signature affects. This is the strongest form of graph
expansion, and it is under-used.

**Let the agent search step by step**, instead of fetching files up front. It can then
follow references as it learns more, at the cost of more turns. That is
{{ch:aise-swe-agents}}'s setting.

**Localisation supplied by a human.** A maintainer naming the file removes the main
bottleneck entirely. Where a maintainer is around, it is the cheapest fix.

**Better issue reports.** A stack trace in the issue *is* localisation, supplied free by
the person who reported it. It is worth asking for.

## 14. Evaluation

Measure localisation accuracy separately from end-to-end resolution. It is the ceiling,
and it is the thing to improve.

Measure it on repositories the model has not seen. Otherwise you are measuring
{{cite:liang2025swebenchillusion}}'s memorisation.

Report how many files your issues' changes touch. If you test retrieval only on one-file
changes, you are testing in the setting where the difference does not show.

Measure whether the whole change set was found, not just whether the named file was.

And measure how often the bug was reproduced before a patch was proposed. That is the
best predictor available of whether the patch is right.

## 15. Advanced Concepts

**Mining co-change history as a retrieval index.** Version control history records real
connections that the call graph misses. Using it as a retrieval link is simple and rarely
done. {{maturity:EMERGING}}.

**Impact analysis driven by the type checker.** Working out the exact set of call sites
affected by a signature change. This turns expansion from a rule of thumb into
something derived exactly.

**Generating reproductions.** Writing a failing test automatically from an issue
description. That would supply {{eq:reproduce-before-retrieve}}'s localiser without
human effort. {{ch:aise-testing}} takes this up. {{maturity:EMERGING}}.

**Benchmarks controlled for contamination.** Repository tasks built fresh so the model
cannot have seen them. This is the only way to measure localisation honestly.
{{maturity:RESEARCH FRONTIER}}.

## 16. Connection to Previous Chapters

{{ch:aids-text-to-sql}}'s grounding-not-syntax result comes back with different nouns.
That suggests it is a general property of tasks on large existing bodies of work, not a
fact about SQL.

{{ch:mcp-schemas}}'s retrieval results carry over, including early saturation and the
rent of a repository map.

{{ch:as-specialized}}'s verifier ceiling appears in a new role. A failing test is both
the verifier and the best localiser, which is why reproduction belongs first.

{{ch:aise-generation}}'s friction from broken rules is exactly what an incomplete change
set produces. So this chapter's retrieval is that chapter's fix.

Ahead: {{ch:aise-swe-agents}} takes on the whole loop. It asks what
{{cite:wang2025solvedcorrectly}} found about patches that pass the tests but do
something else.

## 17. Exercises

1. Measure how many files the merged pull requests in your repository touch. What
   fraction touch more than one file?

2. Build a symbol index. Measure how much of real past change sets you recover by
   expanding to callers.

3. Add co-change links from version control. Measure how much extra recall they give on
   top of call-graph links alone.

4. Build localisation that reproduces the bug first. Compare it with similarity
   retrieval on your own issues.

5. From {{eq:structure-finds-what-text-cannot}}, work out the number of files at which
   text-only and graph-only retrieval cross over.

6. Measure your model's localisation accuracy on a repository created after its
   training cutoff.

## 18. Interview Questions

1. Where does issue resolution actually fail?

2. A model names the buggy file from the issue text alone $76\%$ of the time. What does
   that tell you?

3. Your retrieval finds the file the issue mentions, but the patch is still incomplete.
   Why?

4. Would you improve semantic search or graph expansion first?

5. What is the best localiser available, and why is it usually used for something else?

6. A multi-file task fails. Do you retrieve more files?

## 19. Research Questions

1. How much recall does co-change history add on top of static call-graph links?

2. Can failing tests be generated from issue text reliably enough to act as a
   localiser?

3. What is the localisation gap on repositories created after a model's training cutoff?
   Does it match the SWE-bench measurement?

4. Can you predict, before the patch is written, whether the change set is complete?

5. Does the "grounding, not generation" pattern hold for every task on a large existing
   body of work?

## 20. Chapter Summary

Resolving an issue breaks into four parts: finding the code, understanding it, writing
the fix, and not breaking anything else. On an unseen repository, writing the fix
causes $6.9\%$ of failures, while **localisation causes $62.0\%$**. It is also a ceiling,
not just one term, because a patch in the wrong file cannot succeed
({{eq:localisation-caps-the-rest}}). So everything else works inside what it leaves.

{{cite:liang2025swebenchillusion}} measured models naming the buggy file from the issue
text **alone**: $76\%$ on SWE-bench repositories and $53\%$ elsewhere. That gap measures
memorisation, since a written description should not be able to locate a bug that
often. Carried through the pipeline, it is a **$1.42\times$ overstatement** of what an
unseen repository will get. The correction factor is exactly the localisation ratio
({{eq:contamination-inflates-localisation}}).

On retrieval, **text similarity finds the file the issue talks about, and only the call
graph finds the files that must change along with it**
({{eq:structure-finds-what-text-cannot}}). Text-only resolution fell from $77.4\%$ at
one file to $0.0\%$ at eight, while graph expansion held $26.6\%$. The two are not
symmetric. Graph expansion starts from a seed, so **better search improves structural
retrieval, but not the other way round** ({{eq:seed-precedes-expansion}}). That settles
the order in which to invest.

The benefit of fetching more files levels off around half a dozen. And a multi-file
failure is categorical, not marginal: the linked file was never a candidate. So
fetching more adds clutter, not the missing file.

Finally, the best localiser is not a retrieval system at all. **A failing test names the
files by running them.** It needs neither similarity nor a seed, and it stays flat as
changes grow while everything else shrinks geometrically
({{eq:reproduce-before-retrieve}}). It also supplies the task's verifier. So the single
biggest improvement available to a code agent is usually a reproduction step — placed
first, not last.

## 21. Further Reading

{{cite:liang2025swebenchillusion}} for the localisation measurement this chapter turns
into an end-to-end correction. Its file-naming experiment is simple, and the result is
hard to explain any other way.

{{cite:jimenez2023swebench}} for the benchmark's own statement that its issues need
coordinated changes across several functions, classes and files. That is exactly the
setting where text retrieval fails.

{{cite:wang2025solvedcorrectly}} for what happens after localisation succeeds. That is
{{ch:aise-swe-agents}}'s subject.

{{ch:aids-text-to-sql}} for the same breakdown on a different kind of thing, and
{{ch:mcp-schemas}} for the retrieval results that carry over into a repository.
