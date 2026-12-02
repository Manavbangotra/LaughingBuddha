---
id: part-05-intro
status: final
---
## What this part is for

Up to now, the book has been about building a model that gets a good score.
This part is about the gap between that and a model that *keeps* working once
real people use it. The first thing to say is that this gap is mostly not about
the model itself.

{{cite:sculley2015}} drew it as a picture. In a real machine learning system,
the box that holds the model code is small. Around it sit much larger boxes:
configuration (the settings that control the system), data collection, feature
extraction (turning raw data into the inputs the model uses), verification,
serving infrastructure (the machines that answer requests), process management
and monitoring. Eleven years later, that picture has aged better than almost
anything else written about the field. Most of the work of keeping a system
running lives in the surrounding boxes. So do most of the breakdowns.

In plain words: the model is like the engine of a car. It matters, but most of
what goes wrong on a long trip is the tyres, the fuel, the wiring and the
roads.

```text
   ┌────────────┬──────────────┬─────────────┬───────────────┐
   │  config    │   data       │  feature    │  verification │
   │            │  collection  │  extraction │               │
   ├────────────┼──────┬───────┴─────────────┼───────────────┤
   │  process   │      │  ML   │             │   analysis    │
   │ management │      │ code  │             │     tools     │
   ├────────────┼──────┴───────┬─────────────┼───────────────┤
   │  machine   │   serving    │  monitoring │               │
   │  resources │ infrastructure│            │               │
   └────────────┴──────────────┴─────────────┴───────────────┘
        the box in the middle is Parts I-IV.
        this part is about the rest of the diagram.
```

That same paper gave the field a set of words for how ML systems go wrong:

- **glue code** — the large amount of code you write just to connect one tool
  to another;
- **pipeline jungles** — data-preparation steps that grow into a tangled mess
  nobody fully understands;
- **configuration debt** — settings that pile up until no one knows which ones
  matter;
- **undeclared consumers** — other systems quietly using your model's output
  without telling you;
- **correction cascades** — models built to fix the errors of other models, so
  that changing one breaks the next;
- **entanglement** — the way everything in a model affects everything else.

The paper sums up entanglement as the CACE principle: *changing anything
changes everything*. This is still the most useful set of words for explaining
why ML systems slowly decay ("rot"). The words come up again and again in this
part. Learn them as working tools, not as a piece of history.

## What is here

- **Chapters 43–44** — getting an honest score, and then searching efficiently
  for a better one. {{ch:mle-splits}} treats splitting your data as *code* you
  write, not just an idea you understand. {{ch:mle-hpo}} shows why random
  search beats grid search, and then measures what really makes modern search
  methods faster.
- **Chapters 45–46** — the two habits that let a result stay true as time
  passes. {{ch:mle-pipelines}} is about point-in-time correctness: only using
  data that really existed at the moment of each prediction.
  {{ch:mle-reproducibility}} is about being able to re-create a training run at
  all.
- **Chapters 47–48** — handing the model over, and what happens after.
  {{ch:mle-registry}} covers what a deployable artefact (the packaged model you
  ship) must carry with it. {{ch:mle-drift}} covers how you find out that it
  has stopped working.

```mermaid {#fig:part5-deps caption="Dependencies within Part V. The two halves are separated by the deployment boundary: 43-46 are about producing a trustworthy artefact, 47-48 about what happens once someone else depends on it."}
graph LR
  C43[43 · Splits] --> C44[44 · HPO]
  C43 --> C45[45 · Pipelines]
  C45 --> C46[46 · Reproducibility]
  C44 --> C46
  C46 --> C47[47 · Registry]
  C45 --> C47
  C47 --> C48[48 · Drift]
  C45 --> C48
```

## Three things worth saying up front

**The failures here are silent.** A model that overfits gives you a bad
validation score, so you notice. A *training/serving skew* is different. That
is when the data the model sees in real use differs from the data it was
trained on. It gives you an excellent validation score, and then a model that
does worse in production by an amount nobody can explain. Almost everything in
this part is about turning a silent failure into a loud one. That is why
{{ch:mle-drift}} is the chapter all the others point towards.

**Here, being correct is a property of your *code*, not of your
understanding.** {{ch:ds-leakage}} explained what *leakage* is: information from
the future, or from the answer, sneaking into training. You understood it. But
understanding does not stop a leak. The leak will come from a database join
written six months later by a sensible person who meant no harm. So the content
of {{ch:mle-pipelines}} is mechanical. It is about habits and code patterns
that make the honest thing the easy thing to write.

**The tools change; the problems do not.** MLflow, Weights & Biases, DVC,
Feast, Evidently and whatever replaces them are named where that helps. They
are never compared feature by feature, because that kind of comparison is out
of date within a year. What does not go out of date is the way the problems are
sorted into kinds (the *taxonomy*):

- the four causes of training/serving skew;
- the difference between *tracking* an experiment and being able to
  *reproduce* it;
- the three kinds of distribution shift (ways the data can change over time);
- why *label delay* — how long you wait to learn the true answer — decides
  which drift detector you are allowed to use.

Learn the taxonomy. The tools are things you can look up.

## The one genuinely live question

Most of this part is settled practice: people agree on what to do. The
exception is *drift detection*, noticing that the world has changed under your
model. The reason it is still open is worth saying plainly, because most
published advice gets it wrong.

The classic detectors that {{cite:gama2014}} surveys are called DDM, EDDM and
ADWIN. They watch a running error rate and raise an alarm when it gets worse.
They are excellent. But they need the true answers (labels) to arrive quickly.
In production they usually do not:

- a fraud label waits out a chargeback window of one to six months (the time a
  customer has to dispute a payment);
- an insurance claim takes months to years to settle;
- a clinical outcome may take years to become known.

So the detectors that most research is about cannot be used in the areas that
need them most.

What teams really run instead is *unsupervised input monitoring*. This means
watching the inputs for change, without waiting for labels. It is a different
problem, with a different key reference ({{cite:rabanser2019}}) and a different
way of failing: **input drift with no measurable effect on performance is a
false alarm, and false alarms are how monitoring gets switched off.** In plain
words: if the alarm keeps ringing when nothing is wrong, people unplug it, and
then it cannot warn them when something is wrong. So {{ch:mle-drift}} treats
late labels as the normal case. It builds the combined ("conjunction") alert
that follows from that, and measures the false-alarm rate that justifies the
extra complexity.

## What this part deliberately does not cover

- Orchestration mechanics: tools such as Airflow and Dagster, and writing DAGs
  (the step-by-step job graphs they run). The platform layer in general belongs
  to {{part:24}}.
- Distributed and accelerated training (using many machines or special
  hardware), which is {{part:23}}.
- AutoML (software that searches for a whole model automatically), beyond
  naming it as where the search-automation idea ends up.
- Statistical process control theory. CUSUM and EWMA are named as the classic
  tools behind detecting change step by step, but they are not derived.
- Comparisons between vendors of any kind.

## What you should be able to do at the end

- Write a data split that stays honest when the data changes shape, and say why
  a random split would have been wrong.
- Choose how to search for hyperparameters (the settings you pick before
  training) based on the shape of your budget. Explain why the *pruner* (the
  part that stops bad trials early) usually matters more than the *sampler*
  (the part that picks what to try).
- Name the four causes of training/serving skew. Write a point-in-time-correct
  join that avoids all of them.
- Tell experiment tracking apart from reproducibility. List the sources of
  randomness ("nondeterminism") in your own set of tools.
- Say what a registry entry must contain so that someone who did not train the
  model can deploy it safely.
- Design a monitoring plan for a system whose labels arrive four months late,
  and justify every threshold in it.

The assignment at the end asks for a pipeline that is honest, reproducible and
monitored. It also asks for the evidence that it is all three.
