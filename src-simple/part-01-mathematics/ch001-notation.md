---
id: math-notation
number: 1
part: I
tier: focused
status: reviewed
requires: []
provides: [summation-notation, indicator-function]
citations: [deisenroth2020]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Read an equation and name the *type* of every symbol from how it is printed
   alone. The types are scalar (one number), vector, matrix, set and function.
2. Expand and work out summation and product notation. This includes nested
   sums and sums with conditions.
3. Use set notation and interval notation correctly. Use the "is a member of"
   and "is a subset of" relations correctly.
4. Read function signatures of the form $f: \R^n \to \R^m$. Say the shape of
   the input and of the output.
5. Use indicator functions to turn a counting statement into a sum.
6. Translate freely between maths notation and NumPy code.
7. Follow a step-by-step method when you meet an unfamiliar equation, instead
   of getting stuck.

## 2. Why This Matters

Most people who believe they cannot do maths are really stuck on the notation.
The ideas in this book are within reach of anyone with ordinary patience. The
symbols, though, really are a second language. Nobody learns a language by
being handed a novel in it.

This is not a small obstacle. Look at a line you will meet in Part IX:

$$
\Loss(\theta) = -\frac{1}{N}\sum_{i=1}^{N} \log p_{\theta}(y_i \given \vec{x}_i)
$$ (eq:nll)

Someone fluent in notation sees the meaning at once: *the average, over N
examples, of the negative log-probability the model gives to the correct
answer.* Someone who is not fluent sees eight strange symbols. They decide the
subject is beyond them. The difference between these two readers is not
intelligence. It is not maths ability either. It is vocabulary, and you can
learn the vocabulary in an afternoon.

The second reason for this chapter is precision. Maths notation is short, but
not to be mysterious. It is short because everyday language is too vague for
the job. Take "the average error over the dataset". It leaves at least three
questions open. Average over what? Error measured how? And is "the dataset"
the training set, or all the data? {{eq:nll}} answers all three in one line,
and nobody can misread it.

In plain words: notation is like a recipe written in exact grams instead of
"a handful". It looks stricter, but it means everyone gets the same cake.

## 3. Prerequisites

You need arithmetic, and the idea that a letter (a variable) can stand for a
number. Nothing else.

This is the first chapter of the book. It assumes no maths beyond secondary
school. If you have forgotten what you once knew, that is fine. This chapter
and the next rebuild the parts that matter.

## 4. Intuitive Explanation

### 4.1 Typography is type information

Here is the most useful fact about maths notation. It is also the fact people
least often say out loud. **The way a symbol is printed tells you what kind of
object it is.** Bold, capital, italic, curly: each style means something. This
is not decoration. It works like the type system in a programming language.
Once you know it, you can see the structure of an equation before you
understand any of its content.

{#tbl:typography caption="The typographic convention used throughout this book. It is close to universal in machine learning, though not every paper follows it; when one does not, this book says so."}

| Looks like | Is a | Example |
|---|---|---|
| lowercase italic | scalar — a single number | $a$, $n$, $\eta$, $\alpha$ |
| lowercase **bold** | vector — an ordered list of numbers | $\vec{x}$, $\vec{q}$ |
| uppercase **bold** | matrix — a rectangular grid | $\mat{A}$, $\mat{W}$ |
| uppercase italic | a set, or a count | $S$, $N$, $V$ |
| blackboard bold | a standard set | $\R$, $\N$, $\Z$ |
| calligraphic | a collection or a functional | $\Data$, $\Loss$ |
| Greek lowercase | usually a parameter | $\theta$, $\lambda$, $\sigma$ |

A *functional*, in the table, is a function that takes something big (like a
whole model or a whole dataset) and gives back one number. A *parameter* is a
setting the model learns or that you choose.

Now look again at {{eq:nll}}. You do not yet know what it means. But the
printing already tells you a lot. $\Loss$ is a functional, $\theta$ is a
parameter, $N$ is a count, $y_i$ is a scalar, and $\vec{x}_i$ is a vector.
That is most of the structure, and you got it from the fonts alone.

> IMPORTANT: When you meet an unfamiliar equation, read how it is printed
> before you read what it says. Working out what kind of object each symbol is
> takes ten seconds. It makes the rest of the equation much easier to handle.

### 4.2 Sums are loops

The most common piece of notation in this book is the summation sign, the
big Greek letter sigma. It is exactly a `for` loop with a running total.

$$
\sum_{i=1}^{5} i^{2}
$$ (eq:sum-example)

You read this as: *start with $i = 1$; add $i^2$; increase $i$ by one; stop
after $i = 5$.* That gives $1 + 4 + 9 + 16 + 25 = 55$. In Python:

```python {tier=C name=sum-as-loop}
total = 0
for i in range(1, 6):      # i = 1, 2, 3, 4, 5
    total += i ** 2
# total == 55
```

There are always three parts, always in the same places. **Below** the sigma
is the index variable (the loop counter) and where it starts. **Above** is
where it stops. **To the right** is the thing being added. That thing usually
mentions the index.

Everything else about summation notation is a variation on this. A sum with no
top limit runs over whatever set is named below it. A sum with a condition
below it includes only the terms that meet the condition. A double sum is a
loop inside a loop.

### 4.3 Functions are contracts

Take a function signature like this one:

$$
f: \R^{n} \to \R^{m}
$$ (eq:signature)

It is a type declaration, exactly as a programmer means it. It says: give this
function a vector of $n$ real numbers, and it gives back a vector of $m$ real
numbers. It does not say what the function *does*. It only says what shapes
go in and what shapes come out.

In plain words: a signature is like the label on a vending machine slot. It
tells you "coins in, drink out", not how the machine works inside.

Take this seriously. Many of the bugs you will write from Part VI onward are
shape errors. Many of the equations you will fail to understand are ones whose
shapes you never checked. A neural network layer is a function
$\R^{d_{\text{in}}} \to \R^{d_{\text{out}}}$: a list of numbers in, a list of
a different length out. A loss is a function $\R^{m} \times \R^{m} \to \R$:
two lists in, one number out. A whole model is a chain of such functions.
Reading signatures is how you keep track of it all.

## 5. Formal Explanation

### 5.1 Sets

A **set** is a collection of different objects, with no order. There are two
ways to write one down:

- By listing the members: $S = \{2, 3, 5, 7\}$.
- By a rule: $S = \{x \in \N : x < 10 \text{ and } x \text{ is prime}\}$. You
  read this as "the set of natural numbers $x$ such that $x$ is less than 10
  and prime". The colon means "such that". Some writers use a vertical bar
  instead.

{#tbl:set-notation caption="Set notation used in this book."}

| Notation | Meaning |
|---|---|
| $x \in S$ | $x$ is an element of $S$ |
| $x \notin S$ | $x$ is not an element of $S$ |
| $A \subseteq B$ | every element of $A$ is in $B$ |
| $A \cup B$ | union: in $A$, or $B$, or both |
| $A \cap B$ | intersection: in both |
| $A \setminus B$ | in $A$ but not in $B$ |
| $\varnothing$ | the empty set |
| $\lvert S \rvert$ | cardinality: the number of elements |
| $A \times B$ | all ordered pairs $(a, b)$ with $a \in A$, $b \in B$ |

The standard sets of numbers are $\N$ (natural numbers, which here start at 1),
$\Z$ (integers, the whole numbers including negatives), and $\R$ (real
numbers, including decimals). A superscript builds lists. $\R^{n}$ is the set
of ordered lists of $n$ real numbers. In other words, it is the set of vectors
of length $n$. And $\R^{m \times n}$ is the set of real matrices with $m$ rows
and $n$ columns.

> NOTE: Sets have no order and no repeats. So $\{1, 2\}$ and $\{2, 1\}$ are the
> same set, and $\{1, 1, 2\}$ is just $\{1, 2\}$. When order matters, the object
> is a *tuple*, written with round brackets: $(1, 2) \neq (2, 1)$. A vector is a
> tuple, not a set. That is why $\R^{n}$ is built with a Cartesian product (all
> ordered combinations) rather than as a set of values.

**Intervals** are sets of real numbers between two limits. A square bracket
includes the end point. A round bracket leaves it out. So $[0, 1]$ contains
both 0 and 1, $(0, 1)$ contains neither, and $[0, 1)$ contains 0 but not 1.
This matters more than it looks. A probability lies in $[0, 1]$. But the output
of a logistic function lies in $(0, 1)$. It gets closer and closer to the ends
without ever reaching them. That is why such a model can never be *exactly*
certain.

In plain words: a square bracket is a closed door you can stand on, a round
bracket is a line you can walk up to but never touch.

### 5.2 Summation and product notation

Formally,

$$
\sum_{i=a}^{b} f(i) = f(a) + f(a+1) + \cdots + f(b)
$$ (eq:sum-def)

There is one rule to add. When $b < a$, the sum is **empty**: there is nothing
to add, so it equals 0. The matching product is

$$
\prod_{i=a}^{b} f(i) = f(a) \cdot f(a+1) \cdots f(b)
$$ (eq:prod-def)

An empty product equals **1** when $b < a$. In each case the empty answer is the
"do nothing" value of the operation. Adding 0 changes nothing, and multiplying
by 1 changes nothing. That is why a loop that never runs leaves the total at
its starting value.

Here are variations you will meet all the time:

- **Over a set:** $\sum_{x \in S} f(x)$ adds $f(x)$ for every member of $S$.
  Sets have no order, so this only makes sense because addition does not care
  about order (it is *commutative*).
- **With a condition:** $\sum_{i : y_i = 1} x_i$ adds $x_i$ only for those $i$
  where $y_i = 1$.
- **Nested:** $\sum_{i=1}^{m}\sum_{j=1}^{n} A_{ij}$ is a double loop. It adds
  up every entry of an $m \times n$ grid.
- **Range left out:** $\sum_i x_i$ drops the limits when the context makes them
  obvious. This is common, and it sometimes causes real confusion.

Three properties are used all the time. They are worth stating once:

$$
\sum_{i} c\,f(i) = c\sum_{i} f(i), \qquad
\sum_{i}\big(f(i) + g(i)\big) = \sum_{i} f(i) + \sum_{i} g(i)
$$ (eq:sum-linearity)

$$
\sum_{i=1}^{m}\sum_{j=1}^{n} a_{ij} = \sum_{j=1}^{n}\sum_{i=1}^{m} a_{ij}
$$ (eq:sum-swap)

{{eq:sum-linearity}} is called the linearity of summation. A constant can be
pulled out of a sum, and a sum of two things can be split into two sums.
{{eq:sum-swap}} says that, for nested sums with a finite number of terms, the
order of the loops does not matter. The book uses both without comment.
{{eq:sum-linearity}} is also the reason expectation (the average value) is
linear ({{ch:math-random-vars}}).

> WARNING: {{eq:sum-swap}} always holds for *finite* sums. For infinite sums it
> needs a condition called absolute convergence. There are some double series
> (called conditionally convergent) where swapping the order changes the
> answer. This book only ever adds up a finite number of terms, so the problem
> never comes up. But it is worth knowing the warning exists. The same warning
> is what makes averages of heavy-tailed distributions (ones with rare, huge
> values) behave badly.

### 5.3 Functions

A **function** $f: X \to Y$ gives each element of the **domain** $X$ exactly
one element of the **codomain** $Y$. The domain is the set of allowed inputs.
The codomain is the set the outputs live in. "Exactly one" is the whole point
of the definition. A rule that might give two different answers for the same
input is not a function.

People write the same function in different ways:

$$
f(x) = x^{2} + 1
\qquad\text{or}\qquad
f : x \mapsto x^{2} + 1
$$ (eq:function-notation)

The arrow with a bar, $\mapsto$, sends an *element* to an element. The plain
arrow, $\to$, sends a *set* to a set. So $f: \R \to \R$ and
$f: x \mapsto x^2 + 1$ say different things about the same object. The first
gives its type. The second gives its rule.

Some conventions for the inputs are worth recognising:

- $f(x; \theta)$ — a semicolon separates the inputs from the parameters. This
  is the same as $f_{\theta}(x)$. Both mean that $x$ changes while $\theta$ is
  held fixed for now.
- $f(x \given y)$ — the vertical bar means *conditioning*, "given that". It is
  used for probabilities ({{ch:math-probability}}). $p(x \given y)$ is a
  distribution over $x$ for each fixed $y$.
- $f \circ g$ — composition, which means $f(g(x))$. You apply it right to left:
  the inner g first, then the outer f. This trips up many beginners ({{ch:math-functions}}).

### 5.4 Indicator functions

The **indicator function** turns a true-or-false condition into a number:

$$
\mathbb{1}[P] = \begin{cases} 1 & \text{if } P \text{ is true} \\ 0 & \text{otherwise}\end{cases}
$$ (eq:indicator)

It exists because it turns counting into adding. "The number of examples whose
label is 1" is clumsy in words, but quick in symbols:

$$
\lvert \{i : y_i = 1\} \rvert = \sum_{i=1}^{N} \mathbb{1}[y_i = 1]
$$ (eq:indicator-count)

In plain words: give each example a 1 if it passes the test and a 0 if it
does not. Add up the ones and you have your count.

Accuracy, the fraction of predictions that are correct, then becomes a single
expression:

$$
\text{accuracy} = \frac{1}{N}\sum_{i=1}^{N} \mathbb{1}[\hat{y}_i = y_i]
$$ (eq:accuracy)

The indicator has one more important property, which {{ch:math-random-vars}}
uses. Its expectation (its long-run average) is a probability:
$\E[\mathbb{1}[P]] = \Prob(P)$.

### 5.5 Symbols used throughout

{#tbl:common-symbols caption="Symbols that appear across the whole book. The complete table is in the notation appendix; these are the ones worth recognising immediately."}

| Symbol | Read as | Note |
|---|---|---|
| $\approx$ | approximately equal to | |
| $\propto$ | proportional to | equal up to a constant factor |
| $\triangleq$ | is defined as | distinguishes a definition from a derived equality |
| $\forall$ | for all | |
| $\exists$ | there exists | |
| $\implies$ | implies | |
| $\iff$ | if and only if | implication in both directions |
| $\to$ | maps to / tends to | context distinguishes them |
| $\lvert x \rvert$ | absolute value | for a set, cardinality |
| $\norm{\vec{x}}$ | norm | the size of a vector ({{ch:math-norms}}) |
| $\hat{y}$ | "y hat" | an estimate, never the truth |
| $\bar{x}$ | "x bar" | a sample mean |
| $x^{*}$ | "x star" | an optimal value |
| $\E[\cdot]$ | expectation | ({{ch:math-random-vars}}) |
| $\argmax_{x}$ | the $x$ that maximises | returns an argument, not a value |

> IMPORTANT: $\max$ and $\argmax$ are different, and the difference matters.
> Take $f(x) = -(x-3)^2$. Then $\max_x f(x) = 0$ is the largest *value* the
> function reaches. But $\argmax_x f(x) = 3$ is the *input* that reaches it. A
> classifier gives back an argmax (the label), not a max. In plain words: max
> is "the highest score", argmax is "who got the highest score".

## 6. Mathematical Foundation

### 6.1 Reading a real equation

This chapter is about a method, not a list of symbols. Here is the method
applied to {{eq:nll}}. This is the cross-entropy loss. You will meet it properly
in {{ch:math-optimization}} and use it all the time from Part VI onward.

$$
\Loss(\theta) = -\frac{1}{N}\sum_{i=1}^{N} \log p_{\theta}(y_i \given \vec{x}_i)
$$

**Step 1 — types.** $\Loss$ is curly (calligraphic), so it is a functional
that returns one number. $\theta$ is a small Greek letter, so it stands for
parameters. $N$ is a capital italic, so it is a count. $\vec{x}_i$ is bold and
lowercase, so it is a vector. $y_i$ is italic and lowercase, so it is a single
number. $p_{\theta}$ is a function with the parameters written as a subscript.

**Step 2 — the outermost structure.** Cover up everything inside the sum. What
is left is $\Loss(\theta) = -\frac{1}{N}\sum(\cdots)$: an average with a minus
sign in front. Whatever is inside, this is a mean.

**Step 3 — the index.** $i$ runs from 1 to $N$. It appears in both $y_i$ and
$\vec{x}_i$. So the sum runs over examples. Each example has an input vector
and a single-number label.

**Step 4 — the innermost term.** $p_{\theta}(y_i \given \vec{x}_i)$ is a
probability. It is the probability the model gives to the true label $y_i$,
given the input $\vec{x}_i$. You take its log.

**Step 5 — put it back together.** The average, over the dataset, of the
negative log of the probability the model gave to the correct answer.

**Step 6 — check the sign.** A probability lies in $(0, 1]$, so its log is
$\le 0$, so minus the log is $\ge 0$. The loss is never negative. It is zero
exactly when the model gives probability 1 to every correct answer. So making
the loss smaller means making the model confident and right.

That last step is the one to make a habit. Checking the sign and the extreme
cases takes fifteen seconds. It catches your own misreadings. Now and then it
also catches real mistakes in what you are reading.

### 6.2 A worked numerical example

Take $N = 3$ examples. The model gives the true labels the probabilities
$0.9$, $0.6$ and $0.2$.

$$
\Loss = -\tfrac{1}{3}\big(\log 0.9 + \log 0.6 + \log 0.2\big)
$$

Work it term by term, using natural logs: $\log 0.9 = -0.1054$,
$\log 0.6 = -0.5108$, $\log 0.2 = -1.6094$. Their sum is $-2.2256$. Dividing
by 3 gives $-0.7419$. Flipping the sign gives $\Loss = 0.7419$.

Notice two things. First, the confident, correct example adds almost nothing
($0.105$). The example the model nearly got wrong adds $1.609$. That is more
than fifteen times as much. Cross-entropy punishes confident mistakes much
harder than small ones. Nobody designed it that way on purpose. It comes from
the shape of the logarithm. In plain words: it is like a teacher who takes off
one mark for a shaky answer, but fifteen marks for a wrong answer given with
total confidence.

Second, if any single probability were 0, the loss would be infinite, because
the log of 0 is minus infinity. That is why real code clamps probabilities,
holding them a little way above zero.

## 7. Implementation

Notation exists to be turned into code. The two match closely enough that
reading one should suggest the other.

```python {tier=A name=notation-to-numpy}
"""Mathematical notation and its NumPy equivalents, with the identities of
section 5.2 checked numerically rather than asserted.
"""
import numpy as np

# --- summation: sum_{i=1}^{5} i^2 ------------------------------------------
print("sum i^2, i=1..5 :", sum(i**2 for i in range(1, 6)),
      "| numpy:", int((np.arange(1, 6) ** 2).sum()))

# --- product: prod_{i=1}^{5} i  (= 5!) -------------------------------------
print("prod i, i=1..5  :", int(np.prod(np.arange(1, 6))))

# --- the empty-sum and empty-product conventions ---------------------------
# A sum with no terms is 0; a product with no terms is 1. NumPy agrees, and it
# matters: it is why an unnormalised probability of "no evidence" is 1, not 0.
print("empty sum       :", np.sum(np.array([])),
      "| empty product:", np.prod(np.array([])))

# --- conditional sum: sum over i where y_i == 1 ----------------------------
x = np.array([10.0, 20.0, 30.0, 40.0])
y = np.array([1, 0, 1, 1])
print("sum x_i where y_i==1 :", x[y == 1].sum())

# --- indicator functions and eq. 1.10 --------------------------------------
y_true = np.array([1, 0, 1, 1, 0])
y_pred = np.array([1, 0, 0, 1, 0])
indicator = (y_pred == y_true).astype(float)     # 1[y_hat == y]
print("indicators      :", indicator, "| accuracy:", indicator.mean())

# --- nested sums, and eq. 1.7 (order does not matter for finite sums) -------
A = np.arange(12).reshape(3, 4)
print("sum over i then j:", A.sum(axis=0).sum(),
      "| j then i:", A.sum(axis=1).sum(),
      "| all at once:", A.sum())
assert A.sum(axis=0).sum() == A.sum(axis=1).sum() == A.sum()

# --- eq. 1.6: linearity of summation ---------------------------------------
f = np.array([1.0, 2.0, 3.0])
g = np.array([10.0, 20.0, 30.0])
c = 2.5
assert np.isclose((c * f).sum(), c * f.sum())
assert np.isclose((f + g).sum(), f.sum() + g.sum())
print("linearity of summation verified")

# --- max vs argmax ----------------------------------------------------------
scores = np.array([0.1, 0.7, 0.2])
print("max  :", scores.max(), "(the value)")
print("argmax:", scores.argmax(), "(the index) — a classifier returns this")

# --- eq. 1.1 on the worked example of section 6.2 ---------------------------
p_true = np.array([0.9, 0.6, 0.2])
loss = -np.mean(np.log(p_true))
print(f"\ncross-entropy loss: {loss:.4f}")
assert np.isclose(loss, 0.7419, atol=1e-4)
print("per-example contributions:", np.round(-np.log(p_true), 4))
print(f"the near-miss contributes {np.log(0.2) / np.log(0.9):.1f}x as much "
      f"as the confident-correct example")
```

> NOTE: Maths counts from 1 and code counts from 0. The two are matched up by
> habit, not by anything clever. A sum written $\sum_{i=1}^{N}$ becomes
> `range(N)` or a whole-array operation, and the index shifts by one. This book
> writes maths the way research papers do and code the way Python runs. Where
> both appear in the same passage, it points out the switch. Off-by-one errors
> (being out by exactly one) made at exactly this point are among the most
> common bugs in code for positional encoding and attention masks.

## 8. Practical Example

Here is a piece of a real paper's method section. By the end of Part I you will
be able to read text like this:

$$
\hat{y} = \argmax_{c \in \mathcal{C}} \; p(c \given \vec{x}), \qquad
p(c \given \vec{x}) = \frac{\exp(z_c)}{\sum_{c' \in \mathcal{C}} \exp(z_{c'})}
$$ (eq:classifier)

Apply the method. $\hat{y}$ has a hat, so it is a prediction. $\mathcal{C}$ is
curly, so it is a set: here, the set of classes. $\vec{x}$ is a vector: the
input. $z_c$ is a single number labelled by a class: a score. The second
equation divides $\exp$ of one score by the sum of $\exp$ over all scores. So
its outputs are positive and add up to one. That makes them a probability
distribution over the classes. The first equation takes the argmax. It gives
back the class itself, not its probability.

Read as plain prose: *turn each class's score into a probability by taking the
exponential and dividing by the total, then predict the class with the highest
probability.* The second equation is called the softmax. You now have its
definition. {{ch:math-functions}} will explain why taking the exponential first
is the right move.

Notice also the index with a dash, $c'$, in the bottom part of the fraction.
The dash ("prime") marks the summation variable as different from the fixed
$c$ in the top part. Without it the expression would be ambiguous. It is a
small convention, but it trips up many first-time readers, and it appears in
almost every softmax ever written down.

## 9. Common Mistakes

**Reading $\sum$ as one single quantity.** It is an operator with three parts:
the index below, the limit above, and the thing being added on the right. All
three matter. Skip any one and you will misread it.

**Mixing up $\max$ and $\argmax$.** One gives back a value. The other gives
back an input. {{ch:math-optimization}} depends on the difference, and so does
every classifier.

**Ignoring the printing style.** If you treat $\vec{x}$ and $x$ as the same
object, you will get shape errors that no amount of algebra will fix.

**Missing the difference between $\in$ and $\subseteq$.** $x \in S$ says $x$ is
an *element* of the set. $A \subseteq S$ says $A$ is a *subset*, a smaller set
inside it. For $S = \{1, 2, 3\}$: $1 \in S$ is true, $\{1\} \in S$ is false,
and $\{1\} \subseteq S$ is true.

**Assuming $[0,1]$ and $(0,1)$ are the same.** A logistic output lies in the
open interval. It can never equal 0 or 1 exactly. That is why a saturated
sigmoid (one pushed far to its flat end) gives vanishing gradients, tiny
learning signals, rather than a clean answer.

**Reading composition left to right.** $f \circ g$ means you apply $g$ first.
The notation really does read backwards compared with the order you do things.

**Not checking the sign.** By habit, you minimise losses, and they are usually
not negative. You maximise log-likelihoods, and they are usually negative. If
you get the sign backwards, the model trains confidently in the wrong
direction. The symptom is a loss that rises steadily, and that is easy to
blame on something else.

## 10. Connection to Previous Chapters

This is the first chapter, so nothing comes before it. Here is what comes next.

{{ch:math-functions}} uses the function notation from
{{sec:5-formal-explanation}} to build up the exponential and the logarithm.
{{sec:6-mathematical-foundation}} has already used both informally.
{{ch:math-vectors}} gives the dot product. That is just this chapter's
summation notation applied to two vectors at once. {{ch:math-random-vars}}
defines expectation. Its linearity is exactly {{eq:sum-linearity}}. It also
shows that the expectation of an indicator is a probability.
{{ch:math-optimization}} comes back to {{eq:nll}} and derives it, rather than
just reading it.

Beyond Part I, the book uses this notation everywhere without further comment.
The notation appendix is the reference. This chapter is the tutorial.

## 11. Exercises

**Beginner**

1. Work out $\sum_{i=1}^{4} (2i + 1)$ by hand.
2. Work out $\prod_{i=1}^{4} i$ and $\sum_{i=5}^{3} i$. Explain the second
   answer.
3. For $S = \{1, 2, 3, 4\}$ and $T = \{3, 4, 5\}$, write out $S \cup T$,
   $S \cap T$, $S \setminus T$, and $\lvert S \times T \rvert$.
4. Say whether each is true: $2 \in S$; $\{2\} \in S$; $\{2\} \subseteq S$;
   $\varnothing \subseteq S$.
5. For $f(x) = 3x - 2$, write the signature $f: ? \to ?$ and work out $f(4)$.

**Intermediate**

6. Using summation and indicator notation, write "the number of examples in a
   dataset of size $N$ whose label is 1 and whose prediction is 0". This
   quantity has a name you will meet in Part IV.
7. Expand $\sum_{i=1}^{2}\sum_{j=1}^{3} (i \cdot j)$ fully. Then check
   {{eq:sum-swap}} by working it out in the other order.
8. A function has signature $f: \R^{5} \to \R^{3}$. What is the shape of its
   input, of its output, and of its Jacobian ({{ch:math-derivatives}})?
9. Rewrite $\frac{1}{N}\sum_{i=1}^{N}(y_i - \hat{y}_i)^2$ in words. Then say
   what it measures, and whether you should make it as big or as small as
   possible.
10. Explain the job of the primed index $c'$ in {{eq:classifier}}. What would
    go wrong without it?

**Advanced**

11. Prove {{eq:sum-linearity}} using only the fact that addition can be
    regrouped and reordered (associativity and commutativity).
12. Show that $\E[\mathbb{1}[P]] = \Prob(P)$, given that expectation is an
    average weighted by probability. (You may take the definition of
    expectation from {{ch:math-random-vars}} on trust for now.)
13. Give an example of a rule from $\R$ to $\R$ that is *not* a function. Say
    exactly which part of the definition it breaks.

**Implementation**

14. Write a function `nll(probs)` that computes {{eq:nll}} from an array of the
    probabilities given to the true labels. Handle the case where a probability
    is 0 in a way you can defend, and explain your choice.
15. Implement {{eq:accuracy}} without using `==` on arrays. Use an explicit
    loop and an indicator instead. Then check it against the vectorised
    (whole-array) version on random data.
16. Write a function that takes a NumPy array `A` of shape $(m, n)$ and returns
    $\sum_{i}\sum_{j} A_{ij}^2$ in three different ways: with nested loops, with
    one `np.sum`, and with a dot product of a flattened copy. Confirm that all
    three agree.

**Reasoning**

17. Why does maths notation count from 1, while nearly every programming
    language counts from 0? What kind of bug does the mismatch cause? Where in
    this book would you expect to see it?
18. {{eq:nll}} divides by $N$. What would change in practice if it did not?
    Think about both the size of the number and the learning rate you would
    need.

## 12. Chapter Summary

Maths notation is a type system. The printing style tells you what kind of
object each symbol is: scalar, vector, matrix, set, function or parameter. You
learn this before you understand anything about its meaning. Reading the types
first is the single most useful habit for making sense of unfamiliar equations.

Summation notation is a `for` loop with a running total. The index and its
start go below, the stop goes above, and the thing being added goes to the
right. An empty sum is 0 and an empty product is 1. Summation is linear, and for
finite nested sums the order of the loops does not matter.

A function signature $f: X \to Y$ is a promise about shapes, not about
behaviour. Keeping track of signatures is how you avoid the shape errors that
dominate practical work with tensors (multi-dimensional arrays of numbers).

Indicator functions turn counting into adding. That is how accuracy, error
counts and many probability quantities get written in a short form. The
expectation of an indicator is a probability.

The method for an unfamiliar equation has six steps. Find the types. Strip it
down to the outermost structure. Find what the index runs over. Read the
innermost term. Put it back together in words. Then check the sign and the
extreme cases. That last step takes seconds and catches most misreadings.

For a second explanation of this material, {{cite:deisenroth2020}} covers the
same ground with a different emphasis, and it is free to read.
