---
id: aids-stack
number: 177
part: XX
tier: full
status: draft
requires: [verifier-sets-the-ceiling, detection-decays-with-lag,
           coverage-before-freshness, marginal-server-turns-negative]
provides: [gradeable-is-not-representative, benchmark-share-follows-gradeability,
           amdahl-bounds-the-stack, pipeline-fails-at-the-weakest-verifier,
           check-strong-build-weak]
citations: [testini2025dsautomation, huang2024dacode, chan2024mlebench,
            li2023bird, cemri2025mast]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Explain why benchmark attention in data science follows *gradeability* rather
  than time. Gradeability means how easy it is to mark a task as right or wrong
  automatically. A *benchmark* is a fixed test researchers use to score systems.
- Work out what a skill's presence on benchmarks really tells you about how much
  faster a whole project will get.
- State the *Amdahl bound*. This is the limit on how much you can speed up a
  project by automating only the activities that can be checked.
- Decide where to put checks in an analysis pipeline, given how good each stage's
  checks are at catching errors (its *detection rate*).
- Tell apart where to *spend* checking time and where to *build* a new verifier (a
  new way to check work). You will see that these sit at opposite ends of the
  pipeline.

## 2. Why This Matters

This part is about agents that do data analysis. An *agent* is an AI system that
takes steps on its own: it writes and runs code, looks at the result and decides
what to do next. The part starts by asking what the published numbers do say, and
what they do not.

There are four numbers, from four research groups, each graded in a different way.
First, text-to-SQL on realistic databases. (*Text-to-SQL* means turning a question
in English into a database query.) Machines get **$40.08\%$ execution accuracy
against $92.96\%$ for humans** ({{cite:li2023bird}}). "Execution accuracy" means the
query, when you run it, returns the right answer. Second, data science tasks set up
the way an agent would face them: **$30.5\%$** ({{cite:huang2024dacode}}). Third,
machine learning engineering judged against real Kaggle leaderboards. (Kaggle is a
website that runs data science competitions.) The result: **a bronze medal in
$16.9\%$ of competitions** ({{cite:chan2024mlebench}}). Fourth, a research pipeline
that goes from idea to finished paper, producing papers at **under $15$ each**
({{cite:lu2024aiscientist}}) — that is, under fifteen dollars per paper.

All four agree on one pattern. The demos are impressive, and the share of real
tasks finished is low.

But the more useful finding is about what gets measured in the first place.
{{cite:testini2025dsautomation}} surveyed how people evaluate data science
automation. They found that tests focus on a small group of goal-driven activities.
**Managing data and exploring it were mostly ignored.** They also found two more
gaps. Evaluation only looked at the two extremes of human-AI teamwork: the AI as a
pure helper, or the AI working fully alone. And people quietly assumed that
automation means replacing a human's work, rather than redesigning how the work is
done.

There is a clear cause behind that first gap, and it comes from
{{ch:as-specialized}}. Benchmarks measure what can be **graded**. What can be graded
is the part of the work with an answer you can check. {{sec:9-practical-example}}
finds that modelling gets $3.3$ times its fair share of attention, measured against
the time analysts spend on it. Question-framing (deciding what to ask) gets only
$0.16$ times its share ({{eq:benchmark-share-follows-gradeability}}). So if you judge
AI ability by benchmarks, you overstate it by $13.5$ points compared with judging it
by where the time goes. And only $33\%$ of an analyst's day can be graded at all
({{eq:gradeable-is-not-representative}}). In plain words: two thirds of the job has
no answer key.

Then comes the arithmetic that should calm down every claim in this part. **Fully
automating modelling makes a project only $1.12\times$ faster**
({{eq:amdahl-bounds-the-stack}}) — about 12% faster. Why so little? Because modelling
takes only a small share of the time. And it takes a small share precisely because
it was easy enough to automate first.

## 3. Prerequisites

You need {{eq:verifier-sets-the-ceiling}} from {{ch:as-specialized}}. It says that how
far an agent can go is limited by whether it can check its own work. This whole part
rests on that result. There it was about different fields; here we apply it to the
stages of an analysis.

You need {{eq:detection-decays-with-lag}} and {{eq:coverage-before-freshness}} from
{{ch:as-failures}}. The first says a check is less likely to catch an error the
longer ago the error was made. The second says spreading checks out beats putting
them where errors are fresh. This chapter's second listing returns to these and,
for a specific reason, partly overturns them.

You need {{eq:marginal-server-turns-negative}} from {{ch:mcp-production}}. It has a
shape that comes back here: a benefit that levels off while the cost keeps growing
in a straight line.

This chapter assumes you know the steps of an analysis workflow: access the data,
clean it, explore it, build features, model, validate, and draw a conclusion. It
does not teach them.

## 4. Intuitive Explanation

Ask what a data scientist does all day. The answer has stayed the same for twenty
years: mostly not modelling. They find the data. They check whether a column really
means what its name says. They sort out two systems that disagree about the same
customer. They discover that a field changed its meaning in March.

Now ask what the benchmarks measure. Text-to-SQL, because a query either returns the
right rows or it does not. Model building, because a score on *held-out* data (data
kept back from training) is a single number. Notebook code, because it either runs
or crashes.

Those two lists are not the same. And the reason is not that people forgot. A
benchmark needs a grading function — a rule that marks an answer right or wrong. The
activities that fill most of the day do not have one. There is no correct answer to
"was this the right question?" There is no unit test for "was this exploration
sound?"

So almost all of the field's measured ability sits in the small part of the work
that can be graded. {{sec:9-practical-example}} puts that part at about a third of an
analyst's time. It also finds that benchmark attention follows gradeability more
than three times as strongly as it follows time.

This leads to a common mistake in reasoning. A skill improves on a benchmark. The
benchmark is famous. So people read the improvement as progress on "data science".
The arithmetic says otherwise. Automate the whole modelling stage perfectly — the
most benchmarked activity in the field — and a project gets about $12\%$ faster.
Automate the cleaning stage perfectly, which gets a fifth of the benchmark
attention, and the project gets $35\%$ faster.

This is *Amdahl's law*. It says that speeding up one part of a job can only help as
much as that part's share of the total time. It is harsh on exactly the activities
that were easiest to automate. Being easy to automate, being easy to grade and
taking a small share of time are all the same underlying thing: **the activity had
an answer you could check, which is why it was already efficient.** Think of a
kitchen. If chopping takes five minutes of a two-hour meal, a perfect chopping
machine still leaves you cooking for almost two hours.

Then comes the second question: what to do about errors.

An analysis is a chain. Suppose you join two tables wrongly at the cleaning stage.
That error flows into the features, into the model, into the validation and into the
conclusion. Every stage after it does correct work *given the mistake*. The model
trains well. The validation score is real. The chart is beautiful. The conclusion is
wrong.

That is the error *propagation* from {{ch:as-failures}}. It suggests you should check
early. But there is a second factor that chapter did not have: **the stages differ
hugely in whether anything can check them.** Row counts and schema checks (checks
that the table has the expected columns and types) catch a lot at the access stage.
A held-out score is a real signal at the model stage. There is almost nothing to
check an exploration against. And there is nothing at all to check a conclusion
against.

{{sec:9-practical-example}} finds that these detection rates differ by a factor of
nine, and that this matters more than how fresh an error is. A single check at the
model stage is worth $+11.4$ points. At the exploration stage it is worth $+2.3$.

And then comes the twist that makes this chapter. Suppose you can *build* a new
verifier, not just place a check that already exists. Then the ranking flips.
Improving detection at the conclusion stage is worth $+5.8$ points. Improving it at
the model stage is worth only $+2.2$. The strong stages are already close to their
best. The weak ones are nowhere near it.

## 5. Formal Explanation

**Gradeability and coverage.** Now let us write this down with symbols. Number the
activities with $i$. Each one has a time share $t_i$, with
$\sum t_i = 1$ — that is, all the time shares add up to the whole day. Each has a
gradeability $g_i \in [0,1]$, from 0 (cannot be graded at all) to 1 (fully
gradeable). And each has a current automation quality
$a_i$, meaning how well machines do it today. Suppose benchmark coverage is shared
out in proportion to gradeability,
$b_i = g_i / \sum_j g_j$. Then there are two ways to read overall capability. One
weights each activity by benchmark attention; the other weights it by time:

$$A_{\text{bench}} = \sum_i b_i a_i, \qquad A_{\text{time}} = \sum_i t_i a_i$$ (eq:benchmark-share-follows-gradeability)

These two differ whenever $\text{Cov}(g, a) > \text{Cov}(t, a)$. (*Cov* is
covariance: a measure of how much two things rise and fall together.) In words: they
differ whenever automation quality follows gradeability more closely than it follows
time share. And it does, by the way things are built: **an activity gets automated
because it can be checked.** So the headline number is always higher than the number
that matters to a working analyst. The size of the gap is the difference between the
two covariances.

The share of the work that can be graded is:

$$\gamma = \sum_i t_i g_i$$ (eq:gradeable-is-not-representative)

and $1 - \gamma$ is the fraction of the day where no benchmark reports progress in
*either* direction. You cannot see things getting better there, and you cannot see
them getting worse.

**Amdahl.** If you automate activity $i$ perfectly, the whole project speeds up by:

$$S_i = \frac{1}{1 - t_i}$$ (eq:amdahl-bounds-the-stack)

This depends on $t_i$ alone. It does not depend on how hard the activity was, how
impressive the automation is, or how much benchmark attention it gets. Now automate
every activity whose gradeability is above some threshold $\theta$ (a cut-off
level):

$$S(\theta) = \frac{1}{1 - \sum_{i : g_i \ge \theta} t_i}$$

This is limited by the gradeable share. **The ceiling on automating everything that
can be checked is
$1/(1-\gamma')$, where $\gamma'$ is the time share of the checkable activities.**
It is a modest number.

**Pipeline error.** Now let the pipeline have stages $1..n$. Each stage makes an
error with probability
$e_i$. Errors are *absorbing*: once made, an error stays. A check at stage $j$
catches an error made at an earlier (or the same) stage $i \le j$ with probability:

$$d_j \cdot \delta^{\,j-i}$$

This combines two things. The first is stage $j$'s verifier strength $d_j$ — how good
its checks are. The second is the decay from {{eq:detection-decays-with-lag}}: the
further back the error, the harder it is to catch. The expected value of a single
check at stage
$j$ is:

$$V_j = d_j \sum_{i \le j} \Pr[\text{error outstanding from } i] \cdot \delta^{\,j-i}$$ (eq:pipeline-fails-at-the-weakest-verifier)

Two forces pull in opposite directions as $j$ gets later. The pile of errors waiting
to be caught grows with $j$. But
$\delta^{j-i}$ shrinks, so old errors are harder to see. When the $d_j$ are similar
across stages, the decay wins, and checking early is right. That is the situation in
{{ch:as-failures}}. When the $d_j$ differ by a factor of ten or more, $d_j$ wins. Then
the check belongs where the strong verifier is.

**Building versus placing.** Suppose a check is already present. How much do you gain
by making it a little stronger, that is, by raising $d_j$? The answer is:

$$\frac{\partial V_j}{\partial d_j} = \sum_{i \le j}\Pr[\text{error from } i]\,\delta^{\,j-i}$$

This does *not depend on $d_j$ itself*. Meanwhile, the errors still slipping through
are proportional to $(1 - d_j)$. So the gain for the whole system from improving a
verifier grows with how much it misses today:

$$\Delta S \;\propto\; (1 - d_j)\quad\Longrightarrow\quad \arg\max_j \Delta S = \arg\min_j d_j$$ (eq:check-strong-build-weak)

In plain words: the best place to improve a verifier is where it is weakest.
**Place checks where $d$ is high; build verifiers where $d$ is low.** The two pieces
of advice point at opposite ends of the pipeline. Both come from the same formula.

## 6. Mathematical Foundation

Three lessons come out of the maths.

**The overstatement is built in, not careless.** Look at
{{eq:benchmark-share-follows-gradeability}}. The gap between the headline number and
the time-weighted number exists because automation quality and gradeability are
linked by cause and effect. Being checkable is what made the activity possible to
automate. So better benchmarking of the gradeable tasks cannot close the gap. Closing
it needs a way to grade the ungradeable tasks — and that is the hard problem.

**Amdahl does not care about difficulty.** $S_i$ in
{{eq:amdahl-bounds-the-stack}} contains only $t_i$. This is worth saying because
people often mix up how technically impressive something is with how much it helps
a project. The formula says the two are unrelated. A brilliant result on an activity
worth $8\%$ of the time is worth $1.09\times$ — a 9% speedup, no matter how brilliant.

**The advice on placing checks and the advice on building verifiers split apart
because one depends on $d_j$ and the other on $1 - d_j$.** That is all of
{{eq:check-strong-build-weak}}. It also explains a common pattern in organisations:
teams improve the things they already measure. But that is exactly where extra
measurement pays back least.

## 7. Internal Mechanics

### 7.1 The stack, drawn by verifier strength

The picture below shows the analysis stages and how strong the checks are at each.

```mermaid {#fig:stack-verifiers caption="An analysis pipeline annotated by what can check each stage. The strong verifiers cluster at the ends; the middle, where most of the time goes, has almost nothing."}
flowchart LR
    A["access<br/>schema, row counts<br/>STRONG"] --> B["clean<br/>partial checks<br/>WEAK"]
    B --> C["explore<br/>nothing<br/>VERY WEAK"]
    C --> D["feature<br/>leakage checks<br/>WEAK"]
    D --> E["model<br/>held-out score<br/>STRONG"]
    E --> F["validate<br/>checks the model<br/>MEDIUM"]
    F --> G["conclude<br/>nothing<br/>VERY WEAK"]
```

Notice where the weak stages sit. `clean`, `explore` and `conclude` together take
more than half of an analyst's time in {{sec:9-practical-example}}'s first listing.
They are also the three stages with the worst detection.

That is not a coincidence either. **An activity that cannot be checked also cannot be
made efficient**, so it keeps its large share of time while the checkable activities
shrink. Think of homework: the exercises with answers at the back are the ones you
get fast at, because you can tell when you are right.

### 7.2 Why validation is not a check on the analysis

The most common check in practice happens at the validate stage. You hold back some
data, score the model on it, and ship the model if it clears a bar.
{{sec:9-practical-example}} finds that this check alone is worth
$+6.5$ points. That gain is real.

But it cannot catch an error that happened before the data it validates on. If the
join was wrong, the held-out rows are wrong in the same way. The score then measures,
faithfully, how well the model does on a broken problem. The validation is correct;
the analysis is not.

This is why, in the listing, the model-stage check beats the validate-stage check,
even though validation is supposedly "about correctness". The model stage's verifier
catches problems with the *fit* itself. Examples are useless (degenerate) features,
data that is impossibly easy to separate, and the tell-tale signs of leakage. A clean
held-out score cannot catch these.

**A held-out score checks the model against the data. Nothing in the standard
pipeline checks the data against the world.**

### 7.3 Leakage is the error the pipeline is shaped to hide

The typical error at the feature stage needs a name here, because {{ch:aids-automl}}
covers it in full.

*Leakage* is when a feature carries information about the target that will not exist
at the moment you make a real prediction. For example, a "refund issued" column used
to predict whether a customer will complain. Leakage gives a *better* validation
score, not a worse one. So the one strong verifier in the middle of the pipeline is
actively fooled by it. And the stronger the leakage, the more convincing the result
looks.

That flips the logic of {{eq:pipeline-fails-at-the-weakest-verifier}} for this one
kind of error. The model-stage check is the best single check in the listing. Yet it
is exactly where leakage looks like success. So leakage checks have to be a separate
tool from validation. A team with strong validation habits and no leakage habits has
a gap it cannot see.

### 7.4 The three gaps, and which one this part addresses

{{cite:testini2025dsautomation}} names three gaps: which activities are covered,
where on the human-AI teamwork range things are tested, and whether automation is
seen as replacing work or redesigning it.

**Activity coverage** is this chapter's subject. It is also the main problem of the
whole part.

**The collaboration spectrum** — testing only pure assistance or full autonomy —
belongs to {{ch:aids-oversight}}. It matters because the useful setting is almost
certainly somewhere in between, and almost nothing measures that.

**Substitution versus redesign** is the gap this book is least able to measure. It
is probably the biggest. If an analysis is cheap enough, you run twenty of them
instead of one. Then the value is in having twenty, not in each one being faster.
{{ch:aids-autonomous}} looks at what that changes. To be honest, none of the listings
here capture it: they all price a fixed amount of work done faster.

### 7.5 What the four headline numbers actually license

Put the benchmark results next to this chapter's arithmetic and see what each one
lets you claim.

$40.08\%$ execution accuracy on realistic text-to-SQL
({{cite:li2023bird}}) is a strong result. But it is in the
finding-and-accessing band of work. That band is $15\%$ of the time, so solving it
completely would give at most $1.18\times$ speedup.

$30.5\%$ on agent-style data science tasks ({{cite:huang2024dacode}}) covers several
stages. It is the closest thing here to an end-to-end number. Read it next to
{{sec:9-practical-example}}'s second listing: a $30.5\%$ completion rate is what you
would expect from a pipeline whose middle stages have no verifier.

The $16.9\%$ medal rate ({{cite:chan2024mlebench}}) is a modelling-stage result. It is
on the activity with the strongest verifier and the smallest time share. Its most
useful finding for other settings is probably that **scaffolding mattered as much as
the model**. (*Scaffolding* is the code and tools wrapped around the model.) That
repeats {{ch:as-single-agent}}'s result about components in a new setting.

None of them justify saying "agents can do $X\%$ of data science". The reason is
{{eq:gradeable-is-not-representative}}: they all measure inside the third of the work
that has an answer key.

### 7.6 What to do with this, practically

The advice in this chapter is unusually concrete, because the model is simple.

**Estimate your own $t_i$.** Use time tracking, or watch yourself honestly for a
week. How time is split varies between organisations far more than benchmark
coverage does.

**Compute $S_i$ before you adopt a tool.** A tool that perfectly automates something
worth $8\%$ of your time cannot give you more than $1.09\times$. Knowing that in
advance saves you from a whole type of disappointment.

**Place checks by how strong detection is.** For most pipelines that means the model
stage and the access stage, not the middle.

**Build one verifier for a middle stage.** {{eq:check-strong-build-weak}} says that is
where the biggest extra return is, and almost nobody does it. For example: write down
what a cleaned table should satisfy, and check it automatically. That is the most
valuable unglamorous work you can do.

### 7.7 Why the ungradeable activities stay ungradeable

It would be convenient if the middle of the pipeline lacked verifiers just because
nobody had got round to building them. The more likely reason is worse. It is worth
stating now, before {{ch:aids-agentic-eda}} goes into detail.

The gradeable activities share one property: **the question has an answer that
exists whatever the analyst thinks.** A query returns certain rows. A model gets a
certain score on held-out data. You can be wrong about these, and the world will tell
you.

The ungradeable activities do not have that property. Whether an exploration was
good enough depends on what you were going to conclude from it. Whether a conclusion
follows depends on what decision it will feed into, and on what it costs to be wrong.
These are not answer keys that happen to be missing. They are questions whose answers
*depend on a purpose the analysis has not been told*.

That has two effects worth keeping in mind through the rest of the part.

First, a verifier for these stages cannot be a checker in the way the strong stages
use one. It has to be more like a *specification*: a statement, made in advance, of
what the analysis is for and what would count as enough. Then "was this exploration
good enough?" can be checked against a stated standard, rather than against some
perfect ideal. That is a lot to ask. It is the real shape of the open problem in
{{sec:15-advanced-concepts}}.

Second, it explains what goes wrong if you automate these stages without solving
that. Ask an agent to "explore this dataset" and it will produce exploration: plots,
summaries, correlations. There is no sense in which the output can be wrong, because
there was no standard. It will look like work. It will arrive quickly. And whether it
was any use is now a judgement the person who asked must make — with less context
than before.

**An activity with no verifier does not become checkable by being automated. It just
becomes faster, which means more unchecked output per hour.** And
{{eq:check-strong-build-weak}} says that is the region where errors already survive.

## 8. Implementation

There are two listings (short programs). The first prices the gap between benchmark
attention and where the time goes. The second decides where to put checks in the
pipeline.

```python {tier=A name=gradeable-is-not-representative}
"""Where the time goes, against where the automation landed.

cite:testini2025dsautomation surveyed how data science automation is evaluated and
found the coverage concentrated on a small subset of goal-oriented activities,
with data management and exploratory work largely ignored.

That is a selection effect with a mechanism. Benchmarks measure what can be
GRADED, and what can be graded is the part with a checkable answer: a query that
returns the right rows, a model that beats a threshold. The activities
practitioners spend most of their time on -- deciding what to ask, finding the
data, cleaning it -- have no reference answer, so they are not benchmarked, so
progress on them is not measured (eq:gradeable-is-not-representative).

This listing prices what that does to any claim of the form "agents now do X% of
data science".
"""
import numpy as np

# Activity shares are this listing's assumptions, stated so they can be
# challenged. The ordering -- data work dominating, modelling small -- is the
# consistent finding of practitioner surveys over two decades.
# (name, share of practitioner time, how gradeable, current automation quality)
ACTIVITIES = [
    ("framing the question",   0.12, 0.05, 0.20),
    ("finding and accessing",  0.15, 0.20, 0.35),
    ("cleaning and shaping",   0.26, 0.35, 0.55),
    ("exploration",            0.17, 0.10, 0.40),
    ("modelling",              0.11, 0.95, 0.75),
    ("validation",             0.08, 0.80, 0.60),
    ("communicating",          0.11, 0.15, 0.50),
]

TOTAL = sum(a[1] for a in ACTIVITIES)
assert abs(TOTAL - 1.0) < 1e-9, TOTAL

print("A data science project's activities, their share of practitioner time,")
print("how gradeable each is, and how well automation currently does it.")
print()
print(f"{'activity':>22}{'time share':>12}{'gradeable':>11}{'automation':>12}")
print("-" * 57)
for name, share, grade, auto in ACTIVITIES:
    print(f"{name:>22}{share:>12.0%}{grade:>11.0%}{auto:>12.0%}")

print()
print()
print("Benchmark attention follows gradeability, not time. Modelling a")
print("benchmark suite that allocates coverage in proportion to how gradeable")
print("an activity is:")
print()
g_total = sum(a[2] for a in ACTIVITIES)
print(f"{'activity':>22}{'time share':>12}{'benchmark share':>17}{'ratio':>9}")
print("-" * 60)
bench = {}
for name, share, grade, auto in ACTIVITIES:
    b = grade / g_total
    bench[name] = b
    print(f"{name:>22}{share:>12.0%}{b:>17.0%}{b / share:>9.2f}")

print()
print()
print("So what does a benchmark-weighted score actually claim? Comparing the")
print("headline number against the one that describes a practitioner's day:")
print()
bench_score = sum(bench[n] * a for n, _, _, a in ACTIVITIES)
time_score = sum(s * a for _, s, _, a in ACTIVITIES)
grade_frac = sum(s * g for _, s, g, _ in ACTIVITIES)
print(f"{'benchmark-weighted automation score':>40}{bench_score:>10.1%}")
print(f"{'time-weighted automation score':>40}{time_score:>10.1%}")
print(f"{'gradeable share of a practitioner day':>40}{grade_frac:>10.1%}")
print()
print(f"   The headline overstates the time-weighted figure by "
      f"{bench_score - time_score:.1f} points,")
print(f"   and only {grade_frac:.0%} of the day is gradeable at all.")

print()
print()
print("Amdahl's law on the analysis pipeline: perfect automation of one")
print("activity, and what it does to total project time.")
print()
print(f"{'activity fully automated':>26}{'time saved':>12}{'speedup':>10}")
print("-" * 48)
amd = {}
for name, share, grade, auto in ACTIVITIES:
    remaining = 1.0 - share
    amd[name] = (share, 1.0 / remaining)
    print(f"{name:>26}{share:>12.0%}{1.0 / remaining:>10.2f}x")

print()
print()
print("And the ceiling: automate everything above a gradeability threshold")
print("perfectly, leave the rest untouched.")
print()
print(f"{'gradeability threshold':>24}{'activities':>12}{'time covered':>14}"
      f"{'speedup':>10}")
print("-" * 61)
ceil = {}
for thr in (0.9, 0.7, 0.3, 0.15, 0.08):
    covered = [a for a in ACTIVITIES if a[2] >= thr]
    share = sum(a[1] for a in covered)
    sp = 1.0 / max(1.0 - share, 1e-9)
    ceil[thr] = (len(covered), share, sp)
    cell = "unbounded" if share > 0.999 else f"{sp:.2f}x"
    print(f"{thr:>24.0%}{len(covered):>12}{share:>14.0%}{cell:>10}")

print()
print()
print("The honest version of the automation figure: current capability applied")
print("to each activity's actual time share, swept over how good automation on")
print("the UNGRADEABLE activities becomes.")
print()
print(f"{'ungradeable automation':>24}{'time-weighted':>15}{'speedup':>10}")
print("-" * 50)
sw = {}
for lift in (0.0, 0.25, 0.50, 0.75, 1.0):
    total_auto = 0.0
    for name, share, grade, auto in ACTIVITIES:
        a = auto if grade >= 0.5 else auto + (1.0 - auto) * lift
        total_auto += share * a
    sw[lift] = (total_auto, 1.0 / max(1.0 - total_auto, 1e-9))
    print(f"{lift:>24.0%}{total_auto:>15.1%}"
          f"{1.0 / max(1.0 - total_auto, 1e-9):>10.2f}x")

print(f"""
The second table is the selection effect, made arithmetic. Modelling gets
{bench['modelling'] / 0.11:.2f} times its share of attention and validation
{bench['validation'] / 0.08:.2f} times, while framing the question gets
{bench['framing the question'] / 0.12:.2f} and exploration
{bench['exploration'] / 0.17:.2f}.

Nothing about that is a conspiracy. **Benchmarks measure what can be graded**, a
model score is a number and a well-posed question is not, so attention follows
gradeability (eq:gradeable-is-not-representative). cite:testini2025dsautomation
found exactly this distribution in the actual literature.

The consequence is in the summary. A benchmark-weighted reading of current
capability gives {bench_score:.1%}; weighting the same capabilities by where the
time actually goes gives {time_score:.1%}. **The headline overstates the
practitioner-relevant figure by {bench_score - time_score:.1f} points** -- and
only {grade_frac:.0%} of a practitioner's day is gradeable at all, so two thirds
of the work is in a region where progress is not being measured in either
direction.

The Amdahl table is the part worth carrying into an argument. Fully automating
modelling -- the single most-benchmarked activity, at
{bench['modelling'] / 0.11:.1f} times its time share of attention -- produces a
{amd['modelling'][1]:.2f}x speedup on the project.

That is not a claim that modelling automation is worthless. It is a claim that
**the size of a capability's benchmark presence tells you nothing about the size
of its effect**, because the benchmark measures a fraction of time that is small
precisely because it was tractable enough to automate first.

Cleaning and shaping, at {0.26:.0%} of the time, would give
{amd['cleaning and shaping'][1]:.2f}x. It gets {bench['cleaning and shaping'] / 0.26:.2f}
times its share of benchmark attention.

The threshold table gives the ceiling for a strategy of automating only what can
be checked. Perfect automation of everything above {0.7:.0%} gradeability -- two
activities -- gives {ceil[0.7][2]:.2f}x. **Every gradeable activity, automated
perfectly, is a {ceil[0.7][2]:.2f}x project speedup**, which is worth having and
is not the transformation the discourse describes.

The last table says where the transformation actually lives. Holding gradeable
automation where it is and lifting the UNGRADEABLE activities from
{0.0:.0%} to {1.0:.0%} of their remaining headroom takes the project from
{sw[0.0][1]:.2f}x to {sw[1.0][1]:.2f}x.

**The whole of the remaining opportunity is in the activities nobody can score.**
Which is an awkward place for it to be, because it means the field's ability to
measure its own progress runs out exactly where the value starts -- and it is why
this part spends more time on oversight and verification than on capability.""")
```

The second listing asks where a check belongs.

```python {tier=A name=pipeline-fails-at-the-weakest-verifier}
"""Errors in an analysis pipeline, and where a check is worth putting.

An analysis is a chain: access, clean, explore, feature, model, validate,
conclude. An error at any stage flows downstream, and the stages after it produce
confident, well-formed output built on it. A model trained on mis-joined data
converges; its validation score is real; the conclusion is wrong.

Two things vary by stage and decide everything:

  error rate       how often that stage gets it wrong
  verifier         whether anything can TELL, which ch:as-specialized found sets
                   a domain's ceiling and which differs sharply by stage

The end of the pipeline has the best verifier -- a held-out score is a real
number -- and the least ability to use it, because by then the error is a premise
that everything agrees with (eq:pipeline-fails-at-the-weakest-verifier).
"""
import numpy as np

rng = np.random.default_rng(4457)

M = 60000

# (stage, per-run error rate, detection rate of the check available there,
#  cost of a check in analyst-hours)
STAGES = [
    ("access",     0.10, 0.90, 0.4),   # row counts, schema, freshness: strong
    ("clean",      0.22, 0.45, 1.2),   # some checks; most errors are plausible
    ("explore",    0.14, 0.15, 0.8),   # almost nothing to check against
    ("feature",    0.16, 0.35, 1.0),   # leakage checks catch some
    ("model",      0.09, 0.80, 0.5),   # a held-out score is a real number
    ("validate",   0.07, 0.55, 0.6),   # checks the model, not the premises
    ("conclude",   0.12, 0.10, 0.3),   # no reference answer at all
]
N = len(STAGES)
DECAY = 0.62        # ch:as-failures: detection falls as an error ages downstream


def run(checks, m=M, decay=DECAY, fix=0.85):
    """`checks` is a set of stage indices where a check is performed. Returns
    (correct conclusions, checks run, analyst-hours spent)."""
    err_at = np.full(m, -1, dtype=np.int64)     # -1 = no outstanding error
    hours = np.zeros(m)
    n_checks = 0
    for i, (name, p_err, detect, cost) in enumerate(STAGES):
        # This stage may introduce an error, if one is not already loose.
        fresh = (err_at < 0) & (rng.random(m) < p_err)
        err_at[fresh] = i
        if i in checks:
            n_checks += 1
            hours += cost
            live = err_at >= 0
            lag = np.where(live, i - err_at, 0)
            # A check at stage i uses stage i's verifier, and its power decays
            # with how long the error has been propagating.
            p = detect * (decay ** np.clip(lag, 0, None))
            caught = live & (rng.random(m) < p) & (rng.random(m) < fix)
            err_at[caught] = -1
    return float((err_at < 0).mean()), n_checks, float(hours.mean())


print(f"{M:,} analyses through {N} stages. An error at any stage propagates,")
print("and every stage after it produces work that agrees with it.")
print()
print(f"{'stage':>12}{'error rate':>12}{'detection here':>16}{'hours':>8}")
print("-" * 48)
for name, p_err, detect, cost in STAGES:
    print(f"{name:>12}{p_err:>12.0%}{detect:>16.0%}{cost:>8.1f}")

print()
print()
print("No checks at all, then the check placements teams actually use.")
print()
PLANS = [
    ("none", set()),
    ("at the end (validate)", {5}),
    ("end pair (model+validate)", {4, 5}),
    ("early pair (access+clean)", {0, 1}),
    ("spread three", {0, 2, 4}),
    ("every stage", set(range(N))),
]
print(f"{'placement':>28}{'correct':>10}{'checks':>9}{'hours':>8}"
      f"{'correct/hour':>14}")
print("-" * 69)
tab = {}
for label, ck in PLANS:
    r = run(ck)
    tab[label] = r
    cell = "--" if r[2] <= 0 else f"{(r[0] - tab['none'][0]) / r[2]:.3f}"
    print(f"{label:>28}{r[0]:>10.1%}{r[1]:>9}{r[2]:>8.1f}{cell:>14}")

print()
print()
print("Two checks, placed every possible way. The best and worst pairs:")
print()
pairs = {}
for i in range(N):
    for j in range(i + 1, N):
        pairs[(i, j)] = run({i, j})[0]
order = sorted(pairs, key=lambda k: -pairs[k])
print(f"{'pair':>26}{'correct':>10}")
print("-" * 36)
for k in order[:3]:
    print(f"{f'{STAGES[k[0]][0]} + {STAGES[k[1]][0]}':>26}{pairs[k]:>10.1%}")
print(f"{'...':>26}")
for k in order[-2:]:
    print(f"{f'{STAGES[k[0]][0]} + {STAGES[k[1]][0]}':>26}{pairs[k]:>10.1%}")

print()
print()
print("What each single check is worth, placed alone -- which separates a")
print("stage's own detection power from how much damage is upstream of it.")
print()
base = run(set())[0]
print(f"{'check at':>12}{'correct':>10}{'gain':>9}{'gain/hour':>12}")
print("-" * 43)
single = {}
for i, (name, p_err, detect, cost) in enumerate(STAGES):
    r = run({i})
    single[name] = (r[0], r[0] - base, (r[0] - base) / cost)
    print(f"{name:>12}{r[0]:>10.1%}{r[0] - base:>+9.1%}"
          f"{(r[0] - base) / cost:>12.3f}")

print()
print()
print("And what a better verifier at the weakest stage would buy, against a")
print("better verifier at the stage that already has the best one.")
print()
print(f"{'intervention':>34}{'correct':>10}{'gain':>9}")
print("-" * 53)
allck = set(range(N))
base_all = run(allck)[0]
print(f"{'checks everywhere, as is':>34}{base_all:>10.1%}{'--':>9}")
imp = {}
for idx, label in ((2, "explore detection 15% -> 60%"),
                   (6, "conclude detection 10% -> 60%"),
                   (4, "model detection 80% -> 98%")):
    saved = STAGES[idx]
    STAGES[idx] = (saved[0], saved[1], 0.60 if idx != 4 else 0.98, saved[3])
    v = run(allck)[0]
    STAGES[idx] = saved
    imp[label] = (v, v - base_all)
    print(f"{label:>34}{v:>10.1%}{v - base_all:>+9.1%}")

print(f"""
The first placement table contains the result and the fourth explains it.

Checking only at the end -- "does the model validate?", which is the default
practice -- takes correctness from {tab['none'][0]:.1%} to
{tab['at the end (validate)'][0]:.1%}. Checking at every stage reaches
{tab['every stage'][0]:.1%} for {tab['every stage'][2]:.1f} analyst-hours.

The early pair, which the previous chapters' logic would recommend, gives
{tab['early pair (access+clean)'][0]:.1%} -- WORSE than the end pair's
{tab['end pair (model+validate)'][0]:.1%}, and at more than the cost.

That is not what ch:as-failures found about critics, and the difference is
instructive. There, every critic had the same detection rate and coverage decided
everything. Here **detection rates differ by a factor of nine across stages**, and
that dominates.

The single-check table shows it cleanly. A check at `model` alone is worth
{single['model'][1]:+.1%}; at `explore` alone, {single['explore'][1]:+.1%}; at
`conclude`, {single['conclude'][1]:+.1%}. Per analyst-hour the model check returns
{single['model'][2]:.3f} against {single['explore'][2]:.3f} for exploration.

The model stage has two things going for it at once: a genuine verifier -- a
held-out score is a real number -- and a position late enough that most upstream
errors have already been made and are available to catch. **Check where the
verifier is strong, not where the error is fresh**
(eq:pipeline-fails-at-the-weakest-verifier), which is the opposite of the
freshness intuition and follows directly from ch:as-specialized's ceiling result.

The pair table agrees: `model` appears in all three best pairs, and the two worst
both consist of weak-verifier stages.

But the last table reverses the advice as soon as the verifiers themselves are in
play, and this is the finding to take away.

With checks already at every stage, improving `conclude` detection from
{0.10:.0%} to {0.60:.0%} is worth {imp['conclude detection 10% -> 60%'][1]:+.1%}
and improving `explore` from {0.15:.0%} to {0.60:.0%} is worth
{imp['explore detection 15% -> 60%'][1]:+.1%}. Improving `model` from
{0.80:.0%} to {0.98:.0%} -- a larger relative gain in detector quality -- is worth
{imp['model detection 80% -> 98%'][1]:+.1%}.

So the two halves say different things and both are right:

**Given the verifiers you have, spend checking time where detection is strong.**
**Given the chance to build a verifier, build it where detection is weakest.**

The strong stages are near their ceiling and the weak ones are nowhere near it, so
the marginal return on a new verifier is inverted relative to the marginal return
on a new check. Teams routinely do the first and almost never do the second,
because building a check for "is this exploration sound" or "does this conclusion
follow" is hard and unglamorous, and adding one more model-validation metric is
neither.

Which is this part's argument in one table. The stages with no verifier are where
the time goes (the previous listing), where the errors survive (this one), and
where nobody is working.""")
```

## 9. Practical Example

The first listing gives each activity three numbers: a time share, a gradeability
and a current automation quality:

```
              activity  time share  gradeable  automation
---------------------------------------------------------
  framing the question         12%         5%         20%
  cleaning and shaping         26%        35%         55%
           exploration         17%        10%         40%
             modelling         11%        95%         75%
            validation          8%        80%         60%
```

Here is what happens if benchmark coverage is shared out in proportion to
gradeability:

```
              activity  time share  benchmark share    ratio
------------------------------------------------------------
  framing the question         12%               2%     0.16
  cleaning and shaping         26%              13%     0.52
           exploration         17%               4%     0.23
             modelling         11%              37%     3.32
            validation          8%              31%     3.85
```

**Attention follows gradeability, not time**
({{eq:benchmark-share-follows-gradeability}}). This is the survey finding of
{{cite:testini2025dsautomation}}, now with a cause attached.

```
     benchmark-weighted automation score     60.8%
          time-weighted automation score     47.3%
    gradeable share of a practitioner day     32.9%
```

The headline overstates ability by $13.5$ points. And **two thirds of the day sits in
an area where no benchmark reports progress in either direction**
({{eq:gradeable-is-not-representative}}).

Now Amdahl:

```
  activity fully automated  time saved   speedup
------------------------------------------------
      cleaning and shaping         26%      1.35x
                 modelling         11%      1.12x
                validation          8%      1.09x
```

**Fully automating modelling — the most benchmarked activity — makes the project only
$1.12\times$ faster** ({{eq:amdahl-bounds-the-stack}}). The formula contains only the
time share. It has no term for difficulty, for how impressive the work is, or for how
famous the benchmark is.

And here is the ceiling, set against the opportunity:

```
  ungradeable automation  time-weighted   speedup
--------------------------------------------------
                      0%          47.3%      1.90x
                     50%          70.7%      3.41x
                    100%          94.1%     16.81x
```

**All of the remaining opportunity is in the activities nobody can score.** That is
exactly where the field loses the ability to measure its own progress.

The second listing runs analyses through seven stages. Each stage has its own error
rate and its own detection rate:

```
       stage  error rate  detection here   hours
------------------------------------------------
      access         10%             90%     0.4
       clean         22%             45%     1.2
     explore         14%             15%     0.8
       model          9%             80%     0.5
    conclude         12%             10%     0.3
```

Now try placing checks in different spots:

```
                   placement   correct   checks   hours  correct/hour
---------------------------------------------------------------------
                        none     37.5%        0     0.0            --
       at the end (validate)     44.2%        1     0.6         0.113
   end pair (model+validate)     54.6%        2     1.1         0.156
   early pair (access+clean)     45.7%        2     1.6         0.051
                 every stage     68.0%        7     4.8         0.064
```

The early pair of checks loses to the end pair. That is *not* what
{{ch:as-failures}} found about critics (agents that review other agents' work). The
difference: there, every critic had the same detection rate. Here, detection rates
differ by a factor of nine.

Now single checks, one at a time:

```
    check at   correct     gain   gain/hour
-------------------------------------------
      access     41.2%    +3.6%       0.090
     explore     39.9%    +2.3%       0.028
       model     49.0%   +11.4%       0.227
    conclude     38.9%    +1.3%       0.043
```

**Check where the verifier is strong, not where the error is fresh**
({{eq:pipeline-fails-at-the-weakest-verifier}}). The model stage has two things going
for it. It has a real verifier. And it sits late enough that errors from earlier
stages have piled up there, ready to be caught.

And then the twist, with checks already at every stage:

```
                      intervention   correct     gain
-----------------------------------------------------
          checks everywhere, as is     68.1%       --
      explore detection 15% -> 60%     72.0%    +3.9%
     conclude detection 10% -> 60%     74.0%    +5.8%
        model detection 80% -> 98%     70.4%    +2.2%
```

**With the verifiers you have, check where detection is strong. If you get the chance
to build a new one, build it where detection is weakest**
({{eq:check-strong-build-weak}}). Teams usually do the first and almost never the
second. Adding one more model metric is easy. Building a check for "does this
conclusion follow?" is not.

## 10. Production Considerations

Estimate your own activity time shares before you judge any tool. How time is split
varies between organisations much more than benchmark coverage does.

Compute the Amdahl bound before you adopt a tool. A tool that perfectly automates
$8\%$ of your time cannot give more than $1.09\times$. Knowing that up front prevents
disappointment you could have predicted.

Read any claim that "agents do $X\%$ of data science" as "of the third that can be
graded". Then ask which activities the benchmark actually touched.

Place checks at the access and model stages first, because those have the strong
verifiers. Do not spread checks out evenly.

Do not treat a held-out score as a check on the analysis. It checks the model against
the data. Nothing checks the data against the world.

Keep leakage checks separate from validation, because leakage makes validation look
better, not worse.

Build one verifier for a middle stage: a written-down rule about what a cleaned table
must satisfy, checked automatically. It is the most valuable unglamorous work you can
do.

## 11. Common Mistakes

**Reading benchmark progress as project progress.** Gradeability and automation
quality rise and fall together (they have a positive covariance), so a gap is
guaranteed.

**Mixing up technical difficulty with impact.** Amdahl's formula contains only the
time share.

**Checking only at the end.** That gives $+6.7$ points, against $+16.9$ for a
well-placed pair of checks.

**Spreading checks evenly.** This is right when detection rates are similar. It is
wrong when they differ by a factor of ten or more.

**Treating validation as a check on the whole analysis.** Validation cannot see errors
made before it.

**Improving the verifier you already have.** The extra return grows with how much a
verifier misses today, so your strongest verifier is the worst place to invest.

**Automating what can be checked and calling the problem solved.** That path's
ceiling is under $2\times$.

## 12. Failure Modes

*Confidently wrong analysis.* Every stage is correct given a wrong starting point. The
validation score is real, and the conclusion is false.

*Leakage rewarded.* The strongest verifier in the middle of the pipeline is fooled by
the very kind of error it is worst at seeing.

*Benchmark-shaped tooling.* Money and effort pile up where measurement exists — which
is where the returns are smallest.

*Unmeasured regression.* Quality falls in the two thirds of the work that cannot be
graded, and there is no tool that would show it.

*Adoption disappointment.* A real improvement in ability produces a $1.1\times$
effect on the project. People then judge the technology a failure, when really their
expectation was wrong.

## 13. Alternatives

**Redesign rather than substitution.** This is the third gap from
{{cite:testini2025dsautomation}}: if analyses are cheap, run twenty. This chapter's
model prices a fixed amount of work done faster, so it cannot see that value.
{{ch:aids-autonomous}} looks at it.

**Human-AI teamwork in the middle.** This is the setting that the survey says nobody
evaluates — the AI is neither just a helper nor fully on its own. It is also where
the ungradeable activities are most likely to get handled well.

**Investing in data infrastructure instead.** Much of the cleaning stage's time is a
sign of problems in the systems that feed it data. Fixing those systems has the same
Amdahl numerator (the same share of time saved), with none of the checking problems.

**Not automating the middle at all.** This is a position you can defend. Automate the
checkable stages, keep humans on the rest, and accept a ceiling below $2\times$. In
return, errors stay detectable.

## 14. Evaluation

Measure your activity time shares. Everything in this chapter scales with them, and
they are cheap to estimate.

Measure the error rate of each stage by auditing finished analyses. How often was the
final conclusion wrong? At which stage did it go wrong?

Measure your detection rates directly. Plant known errors at each stage and count how
many your current checks catch. This is the input to both halves of
{{eq:check-strong-build-weak}}, and nobody has it.

Report the gradeable share of any claim about ability, including your own claims.

And keep track of conclusions that later turned out wrong, by the stage where the
error started. It is the only real ground truth in this chapter, and you can recover
it from past work.

## 15. Advanced Concepts

**Verifiers for exploration.** What would it mean to check that an exploration was
sound? It might mean checking how much of the data was looked at, and how sensitive
the conclusions are to analysis choices. {{eq:check-strong-build-weak}} says this is
the open problem with the highest return in the whole part.
{{maturity:RESEARCH FRONTIER}}.

**Automated assumption registries.** This applies the idea of recording premises,
from {{ch:as-long-running}}, to analyses. You record every assumption you made, along
with a way to re-check it. Then you can re-check the conclusion when the world
changes. {{maturity:EMERGING}}.

**Grading the ungradeable by its results.** Instead of checking an analysis directly,
track whether the decisions based on it turned out well. That gives a slow, noisy
verifier for the stages that have none.

**Measuring the redesign effect.** No benchmark, and not this chapter either,
captures the value of running twenty analyses instead of one. Putting a number on it
would change what the field tries to improve.

## 16. Connection to Previous Chapters

The verifier ceiling from {{ch:as-specialized}} drives this chapter. Applied across
the stages of an analysis, it explains which tasks benchmarks cover, how errors
spread, and where to invest.

The coverage-before-freshness result from {{ch:as-failures}} gets a condition attached
here. It holds when detection rates are similar. It flips when they differ by a
factor of ten or more — and in an analysis pipeline, they do.

The components result from {{ch:as-single-agent}} shows up again in
{{cite:chan2024mlebench}}'s finding that scaffolding mattered as much as the model.

The shape from {{ch:mcp-production}} — a benefit that levels off against a cost that
keeps growing — returns as Amdahl's limit on automating the checkable.

Coming next: {{ch:aids-text-to-sql}} looks at the best-measured activity in the stack
and asks why $40\%$ is the number. {{ch:aids-oversight}} takes up the collaboration
gap named by {{cite:testini2025dsautomation}}.

## 17. Exercises

1. Put your own time shares into the first listing and recompute the Amdahl bounds.
   Which tool would you now not buy?

2. Add a fix probability for each stage to the second listing, since some caught
   errors cannot be repaired. Does the advice on where to place checks still hold?

3. Model leakage directly: an error that *raises* the model-stage detection signal.
   Where should the check go then?

4. Try every possible placement of three checks. Is the model stage in every good set
   of three?

5. Let the decay rate depend on the stage, since some errors become invisible faster
   than others. Work out the best placement again.

6. Estimate the gradeable share for a field other than data science, and compare.

## 18. Interview Questions

1. Why does benchmark attention in data science not follow where the time goes?

2. You automate model selection perfectly. How much faster is the project?

3. Your model passed validation cleanly, but the conclusion was wrong. What happened?

4. Where would you put two checks in an analysis pipeline? Why not at the end?

5. You can improve one verifier. Which stage would you pick? Why is that different
   from where you would put a check?

6. What does a $30\%$ score on a data science agent benchmark let you say?

## 19. Research Questions

1. What would a verifier for exploratory analysis check? Could it be automated?

2. Can the outcomes of decisions act as a delayed verifier for stages that cannot be
   graded? How noisy would it be?

3. How much does the split of time across activities really vary between
   organisations and fields?

4. How big is the redesign effect — running many cheap analyses — compared with the
   speedup effect?

5. Does the link between gradeability and attention hold in other applied fields, or
   is data science unusual?

## 20. Chapter Summary

The published numbers for automated data science agree on one pattern. On realistic
text-to-SQL, machines get $40.08\%$ execution accuracy against $92.96\%$ for humans
({{cite:li2023bird}}). On agent-style analysis tasks they get $30.5\%$
({{cite:huang2024dacode}}). They win a bronze medal in $16.9\%$ of Kaggle competitions
({{cite:chan2024mlebench}}). The demos are impressive, and the completion rates are
low.

The more useful finding is about what gets measured at all.
{{cite:testini2025dsautomation}} found that evaluation focuses on goal-driven
activities and mostly ignores data management and exploration. The cause comes from
{{ch:as-specialized}}: **benchmarks measure what can be graded.**
{{sec:9-practical-example}} finds that modelling gets $3.3\times$ its share of
attention and question-framing gets $0.16\times$
({{eq:benchmark-share-follows-gradeability}}). Judging ability by benchmarks gives a
number $13.5$ points higher than judging it by time. And **only $33\%$ of an analyst's
day can be graded at all** ({{eq:gradeable-is-not-representative}}).

Then comes Amdahl. **Fully automating modelling gives only a $1.12\times$ project
speedup** ({{eq:amdahl-bounds-the-stack}}). The formula contains only the time share.
Modelling's share is small precisely because it was checkable enough to become
efficient first. Automating everything checkable, perfectly, gives under
$2\times$. The rest of the opportunity is in activities nobody can score.

On errors: an analysis is a chain, and every stage after a mistake does correct work
given the mistake. Detection rates differ ninefold across stages, and that matters
more than freshness. A single check at the model stage was worth $+11.4$ points,
against $+2.3$ at exploration. The early pair of checks lost to the end pair. So:
**check where the verifier is strong**
({{eq:pipeline-fails-at-the-weakest-verifier}}). This adds a condition to the coverage
rule from {{ch:as-failures}}, for the case where detectors are not equally good.

And the twist that matters most. With checks everywhere, improving detection at the
*conclusion* stage was worth $+5.8$ points, against $+2.2$ for improving the *model*
stage. **Place checks where detection is strong; build verifiers where it is weak**
({{eq:check-strong-build-weak}}). The weak stages are also where the time goes, where
the errors survive, and where nobody is working.

## 21. Further Reading

{{cite:testini2025dsautomation}} is the paper that frames this part. Its three gaps
organise {{ch:aids-oversight}} as well as this chapter.

Read {{cite:li2023bird}}, {{cite:huang2024dacode}} and {{cite:chan2024mlebench}} for
the three headline numbers. Read {{cite:chan2024mlebench}} in particular for its human
baselines and its comparison of scaffolding. Those transfer to other settings better
than its medal rate does.

Read {{ch:as-specialized}} for the verifier ceiling that produces every result here,
and {{ch:as-failures}} for the error-spreading model that this chapter adds a
condition to.

Read {{cite:cemri2025mast}} for its list of failure types. Its "silent error" type is
what {{sec:9-practical-example}}'s second listing measures in an analysis setting.
