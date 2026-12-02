---
id: part-04-intro
status: final
---

## What this part is for

This part covers twelve algorithms. You will not just be told what each one
does. You will derive it, step by step, so you can see why it works.

These methods still win on *tabular data*. That means data that fits in a
table of rows and columns, like a spreadsheet. Most business data looks like
this. These methods are also the base for everything that comes later in the
book.

Here is how they connect. A neural network is a stack of the linear models
from {{ch:ml-linear-regression}} and {{ch:ml-logistic}}, with simple bending
functions (*nonlinearities*) placed between them. Attention, the core of modern
language models, is a similarity calculation. It is the same kind of
calculation that {{ch:ml-knn-nb}} uses to find nearby points. The
*regularisation* in {{ch:ml-metrics}} is a way of holding a model back from
fitting too closely. It is what stops a 70-billion-parameter model from simply
memorising its training set.

In plain words: if you skip Part IV and jump straight to deep learning, you can
end up able to train a transformer but unable to tell whether it is
*overfitting*. Overfitting means the model has learned the quirks of its
training data instead of the real pattern.

One idea holds the whole part together. It is the *bias-variance
decomposition*, which splits a model's error into separate pieces. It is
introduced in {{ch:ml-metrics}}, before most of the algorithms. Once you have
it, the rest of the part reads as a set of answers to one question: **how do
you get a model complex enough to capture the pattern without capturing the
noise?**

Each family of methods gives a different answer:

- *Bagging* averages many models, so their random errors (the *variance*)
  cancel out.
- *Boosting* adds models one after another, each fixing what the last got
  wrong, so the steady error (the *bias*) shrinks.
- *Regularisation* shrinks the model's numbers towards zero.
- *Trees* cut back their own branches. This is called *pruning*.

That framing is why {{ch:ml-metrics}} comes fourth, not last. You need the
question before the answers make sense.

## What is here

- **Chapters 31–34** — the frame. What learning is. The two models whose maths
  you can derive completely. And how to tell whether a model is any good.
- **Chapters 35–39** — the *supervised* algorithms, which learn from examples
  that come with the right answer. They are instance-based, probabilistic,
  tree-based, ensembled and margin-based. Each one has its own *inductive bias*
  — the built-in assumption it makes about what the pattern looks like.
- **Chapters 40–42** — *unsupervised* methods, which learn from data with no
  right answers attached. They cover clustering (grouping similar points),
  dimensionality reduction (squeezing many columns into a few) and anomaly
  detection (spotting the odd one out). Here there is no *ground truth* — no
  answer key — so judging the result is genuinely harder.

```mermaid {#fig:part4-deps caption="Dependencies within Part IV. Chapter 34 is the hinge: every algorithm after it is discussed in terms of where it sits on the bias-variance trade-off."}
graph LR
  C31[31 · What ML is] --> C32[32 · Linear regression]
  C32 --> C33[33 · Logistic regression]
  C33 --> C34[34 · Metrics & bias-variance]
  C34 --> C35[35 · kNN & naive Bayes]
  C34 --> C36[36 · Trees]
  C36 --> C37[37 · Forests & bagging]
  C37 --> C38[38 · Boosting]
  C34 --> C39[39 · SVM & kernels]
  C35 --> C40[40 · Clustering]
  C40 --> C41[41 · PCA]
  C41 --> C42[42 · Anomaly detection]
  C36 --> C42
```

## Two things worth saying up front

**Every algorithm is an assumption.** No method is best in general. That is
what the *no-free-lunch* result in {{ch:ml-what-it-is}} says. Each method bets
on a certain shape of pattern:

- Linear regression assumes the relationship is a flat plane.
- k-nearest neighbours assumes nearby points behave alike.
- Trees assume the boundary between classes runs straight along the axes
  (*axis-aligned*), like the edges of a grid.

So choosing an algorithm means choosing which assumption you are willing to
make about your data. That is why the chapters spend as much time on when each
method fails as on how it works.

**The classical methods have not been replaced on tabular data.** This
surprises people who come from deep learning. *Gradient boosting* has held the
top spot on tabular problems for two decades. {{cite:grinsztajn2022}} explains
why, using concrete properties. Trees are not thrown off by useless columns.
They do not care if you rotate the features (mix the columns together). And
they can fit jagged, irregular patterns that smooth models cannot.

That said, for the first time, this is genuinely changing.
{{cite:hollmann2025}} reports a *tabular foundation model* — one large model
pre-trained to handle many tables — that beats heavily tuned ensembles on
datasets up to around ten thousand rows. It does this in seconds rather than
hours. It works by *in-context learning*: it reads your table and answers
directly, instead of being trained on it.

{{ch:ml-boosting}} treats this honestly. Gradient boosting remains
{{maturity:ESTABLISHED}} at medium and large scale. Tabular foundation models
are {{maturity:EMERGING}}, and they are already the better choice on small
data. The *reasons* behind this trade-off come from the data itself, not from
which year it is. So that section should still be useful when the advice
flips.

## A note on implementation

Every important algorithm here is built from scratch before any library is
used. Where scikit-learn {{cite:pedregosa2011}} has a version, the scratch
version is checked against it.

This is not just ceremony. A gradient boosting library looks like four
*hyperparameters* (settings you choose before training) and a fit method. The
scratch version is where you see what is really happening: each tree is fitted
to the *residual* of the last — the error the earlier trees left behind. That
fact is the only thing that makes the hyperparameters mean anything.

In plain words: use the library versions in real work. Build the scratch
versions so that, when the library misbehaves, you can work out why.

## What this part deliberately does not cover

Some topics are left out on purpose:

- *VC theory* and *PAC bounds*. These are the formal maths behind
  generalisation guarantees. They are mentioned where they matter but not
  developed.
- Kernel theory beyond the kernel trick itself.
- *Manifold learning*. The methods t-SNE and UMAP are named, along with their
  main warning, and left as tools for making pictures.
- Bayesian methods beyond naive Bayes.

Each of these is a complete subject in its own right. Nothing later in this
book needs them.

## What you should be able to do at the end

By the end of this part you should be able to:

- Derive least squares from the projection argument. Explain why the *normal
  equations* are not how you should actually compute it.
- Derive the logistic gradient. Explain why the sigmoid function pairs with
  cross-entropy loss.
- Split an error into bias, variance and noise. Say which lever moves which.
- Read a learning curve and diagnose the problem.
- Explain why bagging reduces variance and boosting reduces bias.
- Build a decision tree, a random forest and gradient boosting from scratch.
- Explain the kernel trick without hand-waving.
- Cluster data, and be honest about whether the clusters mean anything.
- Apply PCA and say what the components are.
- Choose an algorithm from the shape of the problem, and defend the choice.

The assignment at the end asks for most of that, on one dataset.
