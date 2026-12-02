---
id: fm-notation
status: final
---

## Why notation is fixed in advance

Notation is the set of symbols used to write maths. In a book this long, written
over a long time, notation slowly drifts unless something stops it. A symbol
might start to mean one thing in one chapter and something else in another.

So the table of symbols was fixed before the first chapter was written, and the
build checks it. {{ch:app-notation}} is generated from the same file the
chapters use. That means a symbol cannot mean one thing in Part VI and another
in Part XV without the change showing up in one single place.

In plain words: there is one master list of symbols, and every chapter has to
follow it.

This section explains the rules behind the table. The table itself is
{{ch:app-notation}}.

## Conventions

A convention is an agreed way of writing things. Here are the ones this book
follows.

**Typography carries type information.** The way a letter is printed tells you
what kind of object it is.

- A lowercase italic letter is a scalar, a single number ($a$, $\alpha$).
- A lowercase bold letter is a column vector, a list of numbers stacked
  vertically ($\vec{x}$).
- An uppercase bold letter is a matrix, a grid of numbers ($\mat{A}$).
- A curly (calligraphic) letter is a set or a functional ($\Data$ for a
  dataset, $\Loss$ for a loss). A functional is something that takes a whole
  function or dataset and gives back a number. A loss is the number that
  measures how wrong a model is.

Once this becomes second nature, you can read the shapes in an equation without
checking the text around it.

**Vectors are columns.** Every vector is a column vector unless it is written
transposed (turned on its side into a row). So an inner product (the dot
product, which gives a single number) is $\vec{x}\T\vec{y}$. An outer product
(which gives a whole matrix) is $\vec{x}\vec{y}\T$.

**Tokens index rows.** A token is a small piece of text, such as a word or part
of a word. This is the one convention most likely to trip you up when you move
between this book and research papers. A batch of token representations is
$\mat{X} \in \R^{n \times d_{\text{model}}}$: row $i$ is the vector for
position $i$. In plain words: each row of the matrix holds one token, and each
column holds one feature. This matches how PyTorch lays out tensors (arrays of
numbers) in memory. It also matches how attention is built in practice. And it
is why attention scores are written $\mat{Q}\mat{K}\T$ rather than
$\mat{K}\T\mat{Q}$.

> WARNING: Several important papers use the opposite convention. In those
> papers, features run along the rows and tokens run along the columns. Their
> equations are the transpose (the flipped version) of the ones here. Whenever
> the book quotes an equation from a paper that uses the other convention, it
> says so at that point and gives both forms. If you work out a result and find
> that your shapes do not match, check this first. It is the most common cause.

**A hat means an estimate.** $y$ is the true answer. $\hat{y}$ is what a model
produced. The same rule applies to parameters (the adjustable numbers inside a
model): $\theta$ is the true or best possible value, and $\hat{\theta}$ is what
an estimator (a method for guessing it from data) returned.

**Subscripts index, superscripts identify.** A subscript is a small label below
a symbol. It picks out one item: $\vec{x}_i$ is the $i$-th example or the
$i$-th coordinate. The chapter tells you which one it means at that point. A
superscript is a small label above a symbol. Here it names *which* object you
mean. For example, $\mat{W}^{Q}$ is the query projection. The superscript tells
you which projection it is. It is not a power and not an index. Powers are
always written so they cannot be confused with this, and the transpose is
always written $\phantom{}\T$.

**Learned parameters are collected in $\theta$.** Sometimes an equation does not
need to tell individual weight matrices apart. Then it writes $\theta$ to stand
for all of them together, and $\nabla_{\theta}\Loss$ for the gradient with
respect to all of them. (A gradient tells you how the loss changes as you nudge
each parameter.) The gradient always has the same shape as the thing you are
differentiating with respect to. In plain words: there is one gradient number
for every parameter.

**Distributions: $p$ is real, $q$ is a model.** A distribution describes how
likely each possible outcome is. Sometimes an equation has two: the
distribution of real data, and the distribution a model has learned. Then $p$
is the one that exists in the world, and $q$ is the one being fitted to it. A
model distribution with its parameters written out is $p_{\theta}$, as long as
no other $p$ appears in the same equation.

**Dimensions have names, not letters.** Attention involves at least four
different sizes of vector. Calling them all $d$ would make the equations
impossible to read. So this book always uses these names:

- $d_{\text{model}}$ for the residual-stream width (the size of the main vector
  each token carries through the model);
- $d_k$ for the query/key dimension;
- $d_v$ for the value dimension;
- $d_{\text{ff}}$ for the feed-forward hidden width (the size of the inner
  layer in each feed-forward block).

Sequence length is $n$, head count is $h$, layer count is $L$, and vocabulary
size (the number of different tokens the model knows) is $V$.

**Logs are natural.** $\log$ means $\log_e$ everywhere in the book. Entropies
(measures of uncertainty) are given in nats, the unit you get with natural
logs, unless a passage clearly says it is working in bits. Some results, such
as certain results from information theory and compression, are usually quoted
in bits. Where that happens, the book shows the conversion.

**Indices are one-based in mathematics, zero-based in code.** In maths the first
item is number 1. In Python the first item is number 0. This book does not try
to make the two agree. Equations are written the way they appear in research
papers. Code is written the way Python runs. When a chapter moves between the
two in the same passage, it points out the switch clearly. That matters because
off-by-one errors at exactly this boundary are among the most common bugs when
people write attention and positional encoding (the way a model knows where
each token sits) in code.

## Reused symbols

A few symbols have more than one standard meaning. There is no way to avoid
this without inventing symbols nobody else uses. So the book keeps the standard
meanings and makes clear which one is meant from the context. Each chapter says
which meaning it uses the first time the symbol appears:

- $\sigma$ is a standard deviation (a measure of spread) when the topic is
  probability, and a singular value when the topic is linear algebra. Some
  writers also use it for the logistic function. This book writes that as
  $\operatorname{sigmoid}$ instead.
- $L$ is the number of layers. A loss is always $\Loss$ or $\ell$, never $L$.
- $\tau$ is sampling temperature (the setting that controls how random a
  model's output is). Where a time constant is needed, it gets its own name.
- $n$ is sequence length from Part VII onward, and a general count in Parts
  I–V. The size of a dataset is always $N$.

## Reading an unfamiliar equation

Sometimes an equation will not make sense however many times you read it. The
most reliable fix is to stop reading it as a sentence and start reading it as a
shape.

Here is the method, step by step:

1. Write the dimension (the size) of every symbol above it.
2. Check that every product is conformable, meaning the sizes fit together so
   the multiplication is allowed.
3. Find which index is being summed over. That is almost always where the
   meaning is.
4. Set every dimension to 1 and see what the scalar case (the version with
   single numbers) says. If the scalar case is obvious, the general case is
   usually the same idea, just repeated along an axis.

{{ch:tf-scaled-dot-product}} does exactly this, in detail, for the attention
equation. The same method works on most of what comes after it.
