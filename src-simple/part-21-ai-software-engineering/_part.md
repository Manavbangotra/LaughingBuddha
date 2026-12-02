---
id: part-21-intro
status: final
---

## What this part is for

{{part:20}} looked at a domain where the *verifier* was weak. A verifier is anything
that can check whether a piece of work is right. In that domain, automation ended up
concentrated in the one third of the work that could be graded. This part looks at the
opposite case: the domain with the **strongest** verifier in the book. In software,
tests run and either pass or fail. Compilers reject broken code. Types limit what a
value can be. The question is how far that strong checking gets you.

The short answer: further than anywhere else. And you can measure exactly where it
stops.

> **The rule this part follows: every claim about what a tool can do is corrected
> before it is used.** Published numbers for coding agents need three corrections.
> The first is *contamination* — the model may have seen the test problems during
> training. The second is *patch verification* — a fix that passes the tests may still
> be wrong. The third is *coverage* — the tests may check only part of the code. These
> corrections multiply together, so they shrink the number fast. A reported
> $65\%$ becomes roughly $41\%$ after just two of them. And that is before you
> adjust for your own repository, which is probably less well tested than a popular
> open-source Python project.

## Where the published numbers sit

| what | number | source |
|---|---|---|
| SWE-bench at launch | **$1.96\%$** of $2{,}294$ real issues resolved | {{cite:jimenez2023swebench}} |
| "Solved" issues that diverge from the human patch | **$29.6\%$**, of which **$28.6\%$** confirmed wrong; rates inflated **$\sim6.2$ points** | {{cite:wang2025solvedcorrectly}} |
| Buggy-file identification from issue text alone | **$76\%$** on benchmark repos vs **$53\%$** elsewhere | {{cite:liang2025swebenchillusion}} |
| Measured developer productivity | forecast **$-24\%$**, self-reported **$-20\%$**, measured **$+19\%$** | {{cite:becker2025devproductivity}} |

The last row is the most important fact in this part, and the least known. Developers
expected the tools to make them faster. They also *felt* faster afterwards. But when
someone measured them, they were slower. The
$39$-point gap between what developers reported and what was measured matters even
more than the slowdown itself. It means that when people who use these tools tell you
how much they help, that is not evidence of what the tools actually do. In plain words:
you cannot trust the feeling of being faster.

## The organising idea

**Coding agents work because software has a verifier. Every limit in this part is a
place where that verifier stops working.**

```text
   CHAPTER                   THE DECISION IT OWNS       WHAT DECIDES IT
   ───────────────────────   ────────────────────────   ─────────────────────────
   183 generation            which suggestions to take  defect cost over saving
   184 repository            where to invest            localisation, not writing
   185 SWE agents            what a resolution means    test coverage
   186 testing               where the tests come from  independence, not coverage
   187 CI/CD                 which changes need a human blast radius
   188 autonomy              how much to delegate       verify times reverse
```

One idea runs through the whole part: **the pipeline is the scaffold.** The *pipeline*
is your team's automated build-and-test system (often called CI, for continuous
integration). The *scaffold* is the support structure an AI agent works inside. Four
chapters reach this same conclusion on their own. First, reproducing the bug is the best
way to find where it lives. Second, the test runner and the agent's try-again loop each
depend on the other. Third, whether the test suite was written independently of the code
decides what "trying again" actually achieves. Fourth, the share of mistakes caught
automatically decides which changes still need a human to look at them. So a team that
improves its CI is also improving its agent.

**There is a second idea this part shares with {{part:20}}.** Twice more, an honest
verifier turned out to *lower* the reported number:

| Chapter | The honest verifier | What it does to the headline |
|---|---|---|
| {{ch:aids-automl}} | a leakage guard | $-0.177$ reported, $+0.202$ deployed |
| {{ch:aise-swe-agents}} | differential testing | $-2.8$ points reported, correct count unchanged |

Two separate cases make it a rule: **when the thing being measured also produces its own
score, making the measurement more honest is punished.** In plain words: the better
checker makes the result look worse, even when the real result is the same or better.

## Ten things worth knowing before you start

**Writing code is $15\%$ of a task.** Suppose you made writing code *free* — not just
fast, but taking zero time. You would still only get a
$1.17\times$ speedup on the whole task, because the rest of the task stays the same. The stage
everyone means by "AI coding" is the stage that was already small. It became efficient
first precisely because it was easy to check.

**Acceptance rate is not a measure of quality.** *Acceptance rate* is how often a
developer accepts a suggestion from the tool. It is recorded at the very moment when a
correct suggestion and a plausible-but-wrong one look identical. As acceptance went up
across the experiment, the time each block of code *seemed* to take fell the whole way.
But the true cost, once you count the time spent debugging, *rose*.

**People review generated code less carefully than code they write.** When you write,
you must make a decision for every token (every small piece of code). When you read, you
can make just one decision per block. And a neat-looking function invites you to agree,
while a blank line forces you to decide. With high acceptance and shallow review, the
saving people saw was $+66\%$, but the true saving was $-171\%$. In plain words: it
looked like a big time saving and was actually a big time loss.

**The weak point in fixing issues is finding the place, not writing the fix.** Finding
the right place in the code is called *localisation*. On a repository the model has
never seen, writing the fix causes only $6.9\%$ of failures, while localisation causes
$62.0\%$. And localisation is a *ceiling*: a patch in the wrong file cannot succeed, no
matter how well it is written.

**Text similarity cannot find three quarters of a change set.** A *change set* is all
the files a fix needs to touch. Matching words between the issue and the code finds the
file the issue talks about. But think of a function that calls the changed code and whose
expectations have now shifted. Its text looks nothing like an issue that never mentions
it. Resolution using text alone fell from $77.4\%$ when the fix touched one file to
$0.0\%$ when it touched eight.

**A failing test is the best localiser you have.** Its success rate stays flat however
many files a change spans, while every other method drops off fast (geometrically). That
is because a test names the right files by actually running them. A failing test also
gives you a verifier, a way to know when you are done, and a guard against breaking the
same thing again later (a *regression guard*).

**Passing the tests is only as strong as the tests' coverage.** *Coverage* is how much of
the code the tests actually exercise. About $14\%$ of patches that pass the tests are
wrong. And **the inflation grows in absolute terms as agents get better**, while the
share of passing patches that are truly right stays flat. Better agents write more
subtly wrong code, not less.

**Tests generated from the code get the highest coverage and the worst detection.**
*Detection* is how often the tests catch a real bug. Tests written by reading the code
score $88\%$ coverage but only $9.8\%$ detection. A human-written suite scores $75\%$ and
$68.3\%$. Writing tests from the *specification* — the description of what the code
should do — instead of from the code wins back $+25$ points of detection.

**Decide what needs review by blast radius, not by who wrote it.** *Blast radius* is how
much damage a mistake could do. A review gate on database schema changes (migrations)
returns $33.8$ units of value for every minute of review. A gate on documentation returns
$0.00$. How many changes there are drops out of the formula completely.

**How much freedom an agent can safely have depends on its environment.** Today's model,
with seven safety measures in place, reaches $18.7\%$ safe autonomy. A model $60\%$
better but with none of them reaches only $5.8\%$. The largest single step is having a
**rollback path** — a way to undo a change. No improvement to the model can give you
that.

## What this part deliberately does not cover

**Programming.** We assume you already write software. This part is about what changes
when a machine writes some of it.

**Particular tools or frameworks.** By the time you read this, they will have changed.
The properties measured here — coverage, reversibility, localisation, independence —
will not.

**Training code models.** That belongs to {{part:14}}. Here, the models are given.

**The redesign effect.** {{ch:aise-autonomy}} admits this and nothing here measures it.
Every listing in this part prices a fixed workload done in a different way. None can see
the value of changes that became worth trying *because* they got cheap. That effect
probably points the opposite way from most of this part's caution.

## How to read it

{{ch:aise-generation}} and {{ch:aise-autonomy}} are the two chapters about *effect*.
They ask what these tools do to a working developer and to a whole organisation. They
open and close the part. If you read just those two, first and last, you get the argument
without the machinery.

{{ch:aise-repo}}, {{ch:aise-swe-agents}} and {{ch:aise-testing}} are the machinery, and
you should read them in order. Finding the right place limits how many issues get
resolved. Resolution is graded by a test suite. And where the suite came from decides
what the grade means.

{{ch:aise-cicd}} is the practical chapter. Read it first if your job is running a build
pipeline rather than writing code.

> **One thing to notice on a second reading**: {{ch:aise-repo}} concludes that
> reproducing the bug should come first. {{ch:aise-testing}} concludes that a failing
> test gives you four things at once. {{ch:aise-swe-agents}} finds it worth $+11.8$
> points even when it is added last. {{ch:aise-autonomy}} puts it third in the build
> order. **All four are the same recommendation.** A reproduction is not just a checking
> step that happens to come early. It is at the same time the localiser, the verifier,
> the stopping condition and the regression guard. It is the single thing that most
> changes what an agent can do in a codebase.
