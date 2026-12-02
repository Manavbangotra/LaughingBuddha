---
id: part-03-intro
status: final
---

## What this part is for

Parts I and II gave you tools. This part is about pointing those tools at real
data and getting an answer that is actually true. That takes discipline.

Most of that discipline is about not being fooled. The mathematics in
{{part:1}} is clear-cut: a step is right or wrong. The code in {{part:2}} either
runs or it does not. Data is neither of these. It arrives with problems. Missing
values can mean three different things. Correlations (patterns where two things
move together) can flip direction when you look closer. A join key, the column
you use to match rows between two tables, may not be unique. A target column,
the thing you want to predict, may have been filled in after the event you are
trying to predict. None of these problems announce themselves. Every one of
them still produces a number that looks believable.

In plain words: bad data does not crash. It quietly gives you a wrong answer
that looks right.

So Part III is built around failure. Each chapter teaches a technique. Then it
spends real time on how that technique can give confident wrong answers. Why?
Because spotting a wrong answer is the skill that carries over to every new
project.

## What is here

- **Chapters 21–24** — the ground floor. What data science actually is, how you
  get data in, how you clean it, and how you look at it before you build a
  model on it.
- **Chapters 25–26** — the causal core. Why correlation misleads you, and the
  one reliable method for showing that one thing caused another.
- **Chapters 27–28** — building features (the inputs a model uses), and the
  problems that make good validation scores meaningless. A validation score is
  how well the model does on data held back for testing.
- **Chapters 29–30** — two kinds of problem that break the usual assumptions:
  data where the order matters, and data created by the system's own
  recommendations.

```mermaid {#fig:part3-deps caption="Dependencies within Part III. Chapters 25 and 28 are the two that most often decide whether a project's conclusions are correct."}
graph LR
  C21[21 · What DS is] --> C22[22 · Collection]
  C22 --> C23[23 · Cleaning]
  C23 --> C24[24 · EDA]
  C24 --> C25[25 · Causation]
  C25 --> C26[26 · Experiments]
  C23 --> C27[27 · Features]
  C24 --> C27
  C27 --> C28[28 · Leakage]
  C26 --> C28
  C28 --> C29[29 · Time series]
  C27 --> C30[30 · Recommenders]
  C28 --> C30
```

## The uncomfortable part

Two chapters here matter more than the rest. Both are about being wrong, not
about doing something.

{{ch:ds-causation}} is the most important chapter in the part. Almost every
data-science claim that turns out false is a causal claim ("X causes Y") backed
only by an association ("X and Y show up together"). Take Simpson's paradox
{{cite:simpson1951}}. It is a case where a relationship holds inside every
subgroup, but flips the other way when you pool the groups together. This is
not just a curiosity. It is the clearest proof that **the data does not contain
enough information to determine the right answer**. You also need to know how
the data was generated.

In plain words: the same table of numbers can support two opposite
conclusions. Only knowledge from outside the table tells you which one is
right.

{{ch:ds-leakage}} is the most important in practice. *Leakage*
{{cite:kaufman2012}} means the model was accidentally given information during
training that it will not have when it is used for real. It is the usual
reason a model with excellent validation scores fails in production (real use).
And it almost always comes from a step that looked completely reasonable at the
time.

If you read only two chapters of this part properly, read those.

## How AI has changed this

The book sets out to ask how modern AI is changing data science. The honest
answer is more specific than either of the usual answers ("AI will replace
analysts" or "nothing has changed").

**What has genuinely been automated is the execution.** An agent (an AI system
that takes actions on its own) will write the SQL database query for you. It
will produce a first-pass exploratory analysis. It will suggest ways to
transform features, and try out many families of model. It does this
competently and in seconds. A capable human analyst would have needed hours to
reach the same standard. Frameworks now attempt whole workflows from start to
finish, not just small snippets of code {{cite:automind2025}}.
{{maturity:EMERGING}}

**What has not been automated is the judgement.** Judgement means things like:

- Deciding which question is worth asking.
- Knowing that the `signup_date` column was backfilled (filled in later) in
  March, so it is unreliable before then.
- Seeing that the treatment group is younger because of how the rollout was
  staged.
- Noticing that a join added 3% more rows than it should have.
- Deciding whether a two-week lift (rise in a metric) is a real improvement or
  just a novelty effect, where people try something because it is new.

These are not harder versions of the automated tasks. They are a different
kind of task. They depend on knowing things that are not in the dataset.

> IMPORTANT: The practical result is the opposite of what you might expect.
> Producing an analysis that looks plausible is now nearly free. So the
> *checking* is worth more, compared with the rest of the work, than it used
> to be. An agent will happily produce a confounded comparison (one where a
> hidden third factor drives the result), a leaking feature, or a join that
> silently duplicated rows. It makes these mistakes just as easily as a human
> does, and much faster. The failure modes in this part are the content that
> has gone up in value, not down.

{{part:20}} returns to this properly, once agents have been covered.

## What this part deliberately does not cover

- Data infrastructure at large scale, such as Spark, data warehouses and
  orchestration (tools that schedule and run data jobs). That belongs in
  {{part:23}}.
- Formal causal inference beyond confounding and randomisation. Instrumental
  variables, difference-in-differences and the do-calculus would fill a whole
  book. {{ch:ds-causation}} teaches enough to stop you making the common error,
  and enough to read further on your own.
- Classical time-series identification. What carries over to {{part:7}} is the
  rule that you must respect the order of time, not the Box-Jenkins method.
- Deep recommenders. These need the embeddings (numeric representations of
  items) from {{part:11}} first.

## What you should be able to do at the end

- Question where a dataset came from before you trust it.
- Clean data, with a written reason for every decision.
- Produce an exploratory analysis that brings problems to the surface, rather
  than one that just confirms what you expected.
- Explain why a correlation does not prove causation, and build a case where
  the subgroup answers and the pooled answer disagree.
- Design an A/B test with enough power (enough data to detect a real effect)
  and analyse it without peeking at results early.
- Engineer features that will actually exist at the moment you make a
  prediction.
- Find leakage in someone else's pipeline.
- Validate a time-ordered model without training on the future.
- Build a recommender and explain its feedback loop.

The assignment at the end of this part asks you to do all of it on one messy
dataset.
