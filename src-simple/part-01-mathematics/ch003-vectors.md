---
id: math-vectors
number: 3
part: I
tier: focused
status: reviewed
requires: [math-notation, math-functions]
provides: [vector, vector-space, linear-combination, dot-product, orthogonality]
citations: [deisenroth2020, strang2010]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Read a vector in two ways: as a list of numbers, and as a point or arrow in
   space. Switch between the two readings on purpose.
2. Add vectors, scale them, and take linear combinations of them. Say what each
   operation does in a picture.
3. Compute a dot product. Name the three things it measures: agreement,
   projection, and angle.
4. Derive the geometric form $\vec{x}\T\vec{y} = \norm{\vec{x}}\norm{\vec{y}}\cos\theta$
   from the algebraic definition.
5. Decide whether two vectors are orthogonal (at right angles). Explain what
   that means for the information they carry.
6. Compute the projection of one vector onto another, and say what it means.
7. Explain what a basis and a span are. Explain why dimension is the number of
   independent directions, not the number of stored numbers.
8. Describe how your sense of geometry changes in high dimensions, and why that
   matters for embeddings.

## 2. Why This Matters

Everything in this book is a vector.

That is not a figure of speech. A word is a vector ({{ch:nlp-static-embeddings}}).
A sentence is a vector ({{ch:nlp-similarity}}). An image patch is a vector
({{ch:mm-vit}}). A user's likes and dislikes are a vector. So is a document, a
molecule, and the internal state of a language model at layer 30. Modern AI can
handle text, images and audio with the same machinery for one reason. All three
are first turned into the same kind of object: a list of numbers in a space
where distance means something.

In plain words: once everything is a list of numbers, one set of tools works
on all of it.

The operation you will do to those vectors most often, by far, is the dot
product. A single forward pass through a large language model (one run of the
model to produce one output) takes about $10^{11}$ dot products. That is around
a hundred billion. Attention is dot products ({{ch:tf-scaled-dot-product}}).
Retrieval, the search step that finds matching documents, is dot products
({{ch:emb-similarity}}). A neural network layer is dot products
({{ch:dl-forward}}). So learning what a dot product measures is not warm-up
work. It is most of the intuition you need for the rest of the book.

## 3. Prerequisites

You need {{ch:math-notation}} for summation notation and typography, and
{{ch:math-functions}} for function signatures. Basic coordinate geometry helps.
That is the idea that $(3, 4)$ names a point on a flat plane. But this chapter
builds it up again from scratch, so you do not need it.

## 4. Intuitive Explanation

### 4.1 Two readings of the same object

A {{term:vector}} is an ordered list of numbers. "Ordered" means the position
of each number matters:

$$
\vec{x} = \begin{bmatrix} 3 \\ 4 \end{bmatrix}
$$

You can read it in two ways. Being fluent means you can hold both in your head
at once.

**As a point.** $\vec{x}$ names a location: three units along the first axis
and four along the second. This reading feels natural for data. Think of a
house with three bedrooms and four hundred square metres. You can treat it as a
point in "house space", with one axis for bedrooms and one for area.

**As an arrow.** $\vec{x}$ is a displacement, meaning a direction plus a
distance. The arrow starts at the origin, the point where every axis is zero.
This reading feels natural for change. For example, a gradient is an arrow that
tells you which way to move.

Neither reading is more correct. The point reading wins when you think about
data. The arrow reading wins when you think about operations. This book switches
between them without warning, as all maths writing does. The verb usually gives
the switch away: points *are somewhere*, arrows *point somewhere*.

> NOTE: In this book, vectors are column vectors. You write them vertically, or
> horizontally with a transpose (a flip from row to column), as
> $\vec{x} = [3, 4]\T$. This is a convention, not a fact. But the book sticks to
> it, and it decides the shape of every matrix product in {{ch:math-matrices}}.

### 4.2 Addition is following one arrow then another

To add two vectors, you add them componentwise. That means you add the first
numbers together, then the second numbers together, and so on:

$$
\begin{bmatrix} 3 \\ 4 \end{bmatrix} + \begin{bmatrix} 1 \\ -2 \end{bmatrix}
= \begin{bmatrix} 4 \\ 2 \end{bmatrix}
$$

In a picture: walk along the first arrow. Then, from where you land, walk along
the second. Where you end up is the sum. This shows at once that order does not
matter. Walking east then north lands you in the same place as walking north
then east.

Scaling means multiplying every component by the same number. The number is
called a scalar. Scaling stretches the arrow without turning it. A negative
scalar flips it to point the opposite way. Notice what scaling does *not* do. It
never changes direction, except to reverse it. That is why you can cleanly
separate "direction" from "magnitude", meaning size or length
({{ch:math-norms}}).

### 4.3 The dot product measures agreement

Take two vectors. Multiply them component by component, then add up the
results:

$$
\vec{x}\T\vec{y} = \sum_{i=1}^{n} x_i y_i
$$ (eq:dot-product)

This is the {{term:dot-product}}, and it is the most important operation in this
book. It measures *agreement*, in an exact sense. It is large and positive when
the two vectors point the same way. It is near zero when they are perpendicular
(at right angles). It is negative when they point in opposite directions.

This idea is worth building carefully. Say you want to match a search query
against three documents. You describe each one by how much it is about three
topics: sport, finance and cooking.

$$
\vec{q} = \begin{bmatrix} 5 \\ 0 \\ 0 \end{bmatrix},\quad
\vec{d}_1 = \begin{bmatrix} 4 \\ 1 \\ 0 \end{bmatrix},\quad
\vec{d}_2 = \begin{bmatrix} 0 \\ 5 \\ 0 \end{bmatrix},\quad
\vec{d}_3 = \begin{bmatrix} 0 \\ 0 \\ 6 \end{bmatrix}
$$

The dot products are $\vec{q}\T\vec{d}_1 = 20$, $\vec{q}\T\vec{d}_2 = 0$,
$\vec{q}\T\vec{d}_3 = 0$. The query is about sport. Document 1 is mostly about
sport, so it scores high. Documents 2 and 3 are about something else entirely,
so they score zero. In outline, this is exactly how dense retrieval works
({{ch:emb-similarity}}). It is also exactly how an attention head decides what
to read ({{ch:tf-scaled-dot-product}}).

Notice two things about {{eq:dot-product}} straight away. First, it is
*cheap*. It takes $n$ multiplications and $n-1$ additions, and modern hardware
does thousands of them in parallel. Second, it squashes two lists into a single
number. It is a compression from $\R^n \times \R^n$ to $\R$: it takes in two
equally long lists of real numbers and gives back one real number. That single number is
what lets you use it as a score.

### 4.4 Orthogonality is independence of direction

When the dot product is zero, the vectors are {{term:orthogonality}}, which
means they are orthogonal. Orthogonal is the word for "perpendicular" that works
in any number of dimensions, not just two or three.

The useful way to think about orthogonal directions is this: they carry
independent information. Moving along one changes nothing about where you are
along the other. Think of a map. Walking north does not change how far east you
are. Now take an embedding space, the space of vectors a model uses to stand for
words. Say the "plural" direction and the "past tense" direction are orthogonal.
Then a model can change one without disturbing the other. It can also read each
one out on its own.

This is more than just neat. A model's residual stream is the main vector that
carries information from layer to layer. If it has width $d$ (that is, it is a
list of that many numbers), it can hold at most $d$ mutually orthogonal directions. That puts a
hard ceiling on how many features (separate pieces of meaning) it can store
without them getting in each other's way. {{ch:tf-embeddings}} returns to this
limit. It is one reason model width matters.

## 5. Formal Explanation

### 5.1 Vectors and vector spaces

A vector in $\R^{n}$ is an ordered $n$-tuple of real numbers. That
just means a list with exactly that many items. Take the set $\R^{n}$ together with
componentwise addition and scalar multiplication. It forms a
{{term:vector-space}}. That means two things. First, it is closed under both
operations: adding or scaling vectors always gives you another vector in the
same set. Second, it follows the usual rules, called axioms. Addition is
associative and commutative, so grouping and order do not matter. There is an
additive identity $\vec{0}$, the zero vector, which changes nothing when you
add it. Every vector has an inverse that cancels it out. And scalar
multiplication fits together with these rules in the way you would expect.

Here are the two operations, written componentwise:

$$
(\vec{x} + \vec{y})_i = x_i + y_i, \qquad (c\vec{x})_i = c\,x_i
$$ (eq:vector-ops)

A {{term:linear-combination}} of vectors $\vec{v}_1, \ldots, \vec{v}_k$ is any
sum of the form

$$
c_1\vec{v}_1 + c_2\vec{v}_2 + \cdots + c_k\vec{v}_k = \sum_{j=1}^{k} c_j\vec{v}_j
$$ (eq:linear-combination)

for scalars $c_j$. In plain words: you scale each vector by some number, then
add them all up. It is a weighted sum, like mixing paint from several pots in
chosen amounts.

This is the single most important construction in linear algebra. It is worth
noticing how much of this book is an example of it:

- A neuron's pre-activation (the value it computes before applying its
  activation function) is a linear combination of its inputs.
- An attention output is a linear combination of value vectors. Here the
  weights must be non-negative and must add up to one.
- A PCA reconstruction is a linear combination of principal directions, the
  main directions along which the data varies.

The **span** of a set of vectors is the set of all their linear combinations.
In plain words, it is everywhere you can reach by mixing them. Vectors are
**linearly independent** if none of them is a linear combination of the others.
Put another way: $\sum_j c_j\vec{v}_j = \vec{0}$ happens only when every
$c_j = 0$. So no vector is a "spare" you could build from the rest. A **basis**
is a linearly independent set that spans the whole space. The **dimension** is
the number of vectors in any basis.

> IMPORTANT: Dimension counts *independent directions*, not stored numbers.
> Take three vectors in $\R^{3}$ that all lie in one flat plane. Each has three
> components, but together they span only a two-dimensional subspace (a smaller
> space inside the big one). This difference is the whole idea behind
> {{term:rank}} ({{ch:math-matrices}}). It is also why low-rank approximation
> works ({{ch:math-eigen}}).

### 5.2 The dot product, formally

For $\vec{x}, \vec{y} \in \R^{n}$, {{eq:dot-product}} defines the dot product.
It has these algebraic properties:

$$
\vec{x}\T\vec{y} = \vec{y}\T\vec{x}
\qquad\text{(symmetric)}
$$ (eq:dot-symmetric)

$$
\vec{x}\T(\vec{y} + \vec{z}) = \vec{x}\T\vec{y} + \vec{x}\T\vec{z},
\qquad
(c\vec{x})\T\vec{y} = c(\vec{x}\T\vec{y})
\qquad\text{(bilinear)}
$$ (eq:dot-bilinear)

$$
\vec{x}\T\vec{x} = \sum_i x_i^{2} \ge 0,
\quad\text{with equality iff } \vec{x} = \vec{0}
\qquad\text{(positive definite)}
$$ (eq:dot-positive)

In plain words: order does not matter (symmetric). Sums and scaling pass
through it neatly (bilinear). And a vector dotted with itself is never negative,
and is zero only for the zero vector (positive definite). "Iff" is maths
shorthand for "if and only if".

{{eq:dot-positive}} is what links the dot product to length. The Euclidean
norm, the ordinary straight-line length of a vector, is defined as
$\norm{\vec{x}}_2 = \sqrt{\vec{x}\T\vec{x}}$ ({{ch:math-norms}}).

Two vectors are **orthogonal** when $\vec{x}\T\vec{y} = 0$. Notice that
$\vec{0}$ is orthogonal to everything. This is an odd edge case, but it fits
the rule.

### 5.3 The geometric form

The algebraic definition {{eq:dot-product}} and the geometric statement

$$
\vec{x}\T\vec{y} = \norm{\vec{x}}\,\norm{\vec{y}}\cos\theta
$$ (eq:dot-geometric)

are the same thing. Here theta, the Greek letter, is the angle between the two
vectors.
{{sec:6-mathematical-foundation}} proves it. For now, take it as true. It
explains everything claimed in {{sec:4-intuitive-explanation}}:

- $\theta = 0$: vectors aligned, $\cos\theta = 1$, dot product maximal.
- $\theta = 90°$: perpendicular, $\cos\theta = 0$, dot product zero.
- $\theta = 180°$: opposed, $\cos\theta = -1$, dot product maximally negative.

It also reveals something important. The dot product mixes *direction* with
*magnitude* (length). A long vector pointing somewhat the wrong way can beat a
short vector pointing exactly the right way. Think of a loud voice saying
something only half relevant drowning out a quiet voice saying exactly the
right thing. Whether you want that depends entirely on the job. It is the reason
cosine similarity exists ({{ch:math-norms}}). Cosine similarity divides out the
lengths and keeps only the angle.

### 5.4 Projection

The **scalar projection** of $\vec{x}$ onto $\vec{y}$ is how far $\vec{x}$
reaches in the direction of $\vec{y}$. Picture the shadow the first vector casts
on the line through the second, when light shines straight down onto that line:

$$
\text{comp}_{\vec{y}}\vec{x} = \frac{\vec{x}\T\vec{y}}{\norm{\vec{y}}}
$$ (eq:scalar-projection)

The **vector projection** is that same length, but as an arrow pointing along
$\vec{y}$:

$$
\text{proj}_{\vec{y}}\vec{x}
  = \frac{\vec{x}\T\vec{y}}{\vec{y}\T\vec{y}}\,\vec{y}
$$ (eq:vector-projection)

Projection is the operation behind least-squares regression, the standard way
to fit a straight line or plane to data. There, the fitted values are the
projection of the targets onto the space the features can span
({{ch:ml-linear-regression}}). Projection is also behind PCA, where you project
data onto the directions in which it varies most ({{ch:ml-pca}}).

The residual is what is left over: $\vec{x} - \text{proj}_{\vec{y}}\vec{x}$. It
is always orthogonal to $\vec{y}$. That is worth checking for yourself, and
Exercise 11 asks you to.

## 6. Mathematical Foundation

### 6.1 Proving the geometric form

{{eq:dot-geometric}} looks like a separate definition. In fact it is a theorem,
something you can prove. It follows from the law of cosines, a rule from school
trigonometry that links the three sides of any triangle to one of its angles.

Take the triangle with sides $\vec{x}$, $\vec{y}$, and $\vec{x} - \vec{y}$.
Let $\theta$ be the angle between $\vec{x}$ and $\vec{y}$. The law of cosines
gives

$$
\norm{\vec{x} - \vec{y}}^{2}
  = \norm{\vec{x}}^{2} + \norm{\vec{y}}^{2} - 2\norm{\vec{x}}\norm{\vec{y}}\cos\theta
$$ (eq:law-of-cosines)

Now expand the left side using algebra. You use two facts:
$\norm{\vec{v}}^2 = \vec{v}\T\vec{v}$, and bilinearity {{eq:dot-bilinear}}:

$$
\norm{\vec{x} - \vec{y}}^{2}
  = (\vec{x} - \vec{y})\T(\vec{x} - \vec{y})
  = \vec{x}\T\vec{x} - 2\vec{x}\T\vec{y} + \vec{y}\T\vec{y}
  = \norm{\vec{x}}^{2} - 2\vec{x}\T\vec{y} + \norm{\vec{y}}^{2}
$$ (eq:expand-difference)

Set {{eq:law-of-cosines}} equal to {{eq:expand-difference}}. The
$\norm{\vec{x}}^{2}$ and $\norm{\vec{y}}^{2}$ terms appear on both sides, so
they cancel. That leaves

$$
-2\vec{x}\T\vec{y} = -2\norm{\vec{x}}\norm{\vec{y}}\cos\theta
$$

Divide both sides by $-2$ and you get {{eq:dot-geometric}}. So the algebraic and
geometric definitions are really one definition, seen from two directions.

> MATH NOTE: This proof is why you can *use* {{eq:dot-geometric}} rather than
> just take it on trust. It also explains something surprising. The angle
> between two vectors in $\R^{1000}$ makes perfect sense, even though you cannot
> picture it. That is because the angle is *defined* by rearranging
> {{eq:dot-geometric}}. Every property it has comes from the algebra, not from a
> picture.

### 6.2 The Cauchy-Schwarz inequality

Here is a direct consequence. Since $\lvert\cos\theta\rvert \le 1$ (a cosine
always lies between -1 and 1):

$$
\lvert \vec{x}\T\vec{y} \rvert \le \norm{\vec{x}}\,\norm{\vec{y}}
$$ (eq:cauchy-schwarz)

The two sides are equal exactly when the vectors are parallel. In plain words: a
dot product can never be bigger than the two lengths multiplied together. This
sets a limit on how large a dot product can be. It is what guarantees that
cosine similarity lies in $[-1, 1]$ ({{ch:math-norms}}). It is also why, once
an embedding is normalised (scaled to length 1), you can read its inner product
(another name for the dot product) directly as a similarity score. No further
rescaling is needed.

### 6.3 A worked numerical example

Take $\vec{x} = [3, 4]\T$ and $\vec{y} = [4, 3]\T$.

**Dot product.** $3 \cdot 4 + 4 \cdot 3 = 12 + 12 = 24$.

**Norms.** These are the lengths. $\norm{\vec{x}} = \sqrt{9 + 16} = 5$ and
$\norm{\vec{y}} = \sqrt{16 + 9} = 5$.

**Angle.** From {{eq:dot-geometric}}, $\cos\theta = 24 / (5 \cdot 5) = 0.96$, so
$\theta = \arccos(0.96) \approx 16.26°$. The two vectors are nearly aligned,
only about 16 degrees apart. That matches the picture: both point up and to the
right at similar slopes.

**Projection.** From {{eq:vector-projection}},
$\text{proj}_{\vec{y}}\vec{x} = \frac{24}{25}[4, 3]\T = [3.84, 2.88]\T$.

**Residual.** $\vec{x} - \text{proj}_{\vec{y}}\vec{x} = [-0.84, 1.12]\T$. Now
check that it is orthogonal: $(-0.84)(4) + (1.12)(3) = -3.36 + 3.36 = 0$. The
dot product is zero, so it is orthogonal, as promised.

### 6.4 High dimensions behave differently

Your sense of geometry was trained in two and three dimensions. It does not
carry over cleanly to more. Embeddings live in hundreds or thousands of
dimensions, so the differences matter.

**Random vectors are nearly orthogonal.** Pick two vectors at random, evenly
spread over the unit sphere in $\R^{n}$ (all vectors of length 1). On average,
the cosine of the angle between them is 0. Its standard deviation, a measure of
how much it typically strays from that average, is about $1/\sqrt{n}$. In
$\R^{2}$ random vectors point at all sorts of angles to each other. In
$\R^{1000}$ they are almost always within a few degrees of perpendicular.

This is truly useful, not just a curiosity. It means a high-dimensional space
can hold a huge number of *approximately* orthogonal directions. It can hold
far more than $n$ of them. So a model can give nearly independent directions to
far more features than it has dimensions. This idea is the starting point for
the superposition hypothesis in interpretability, the study of what is going on
inside a model ({{ch:rai-interpretability}}).

**Distances concentrate.** As the number of dimensions grows, something odd
happens to a random set of points. The ratio between the farthest distance and
the nearest distance gets closer and closer to 1. In plain words: everything
ends up roughly the same distance from everything else. That is why
nearest-neighbour search (finding the closest stored point to a query) is
harder in high dimensions than it sounds. It is also why approximate methods
({{ch:emb-ann}}) are not just a way to go faster.

**Volume moves to the shell.** In a high-dimensional ball, almost all the
volume lies near the surface. So a "typical" random point inside the ball is not
near the centre. Think of an orange whose peel holds nearly all of the fruit.

{{sec:7-implementation}} shows all three effects with real numbers. Seeing the
numbers is the only way they become believable.

## 7. Implementation

```python {tier=A name=vectors-and-dot-products}
"""Vectors, dot products, projection, and what changes in high dimensions.

Everything the chapter asserts geometrically is checked numerically here.
"""
import numpy as np

# --- basics ------------------------------------------------------------------
x = np.array([3.0, 4.0])
y = np.array([4.0, 3.0])

print("x + y      :", x + y)
print("2x         :", 2 * x)
print("x . y      :", x @ y, "| same via sum:", np.sum(x * y))

# The three equivalent spellings of a dot product in NumPy. Prefer @ or np.dot;
# `*` is ELEMENTWISE and silently gives a vector, not a scalar.
assert x @ y == np.dot(x, y) == np.sum(x * y) == 24.0
print("elementwise x * y :", x * y, " <- NOT the dot product")

# --- norms and the angle (eq. 3.9) ------------------------------------------
nx, ny = np.linalg.norm(x), np.linalg.norm(y)
cos_theta = (x @ y) / (nx * ny)
print(f"\n|x| = {nx}, |y| = {ny}")
print(f"cos(theta) = {cos_theta:.4f}, theta = {np.degrees(np.arccos(cos_theta)):.2f} deg")
assert np.isclose(cos_theta, 0.96)

# --- projection (eq. 3.11) and the orthogonal residual ----------------------
proj = ((x @ y) / (y @ y)) * y
residual = x - proj
print(f"\nprojection of x onto y : {proj}")
print(f"residual               : {residual}")
print(f"residual . y           : {residual @ y:.2e}  <- orthogonal, as claimed")
assert abs(residual @ y) < 1e-12

# --- eq. 3.13: Cauchy-Schwarz, checked on random pairs ----------------------
rng = np.random.default_rng(0)
for _ in range(1000):
    a, b = rng.normal(size=5), rng.normal(size=5)
    assert abs(a @ b) <= np.linalg.norm(a) * np.linalg.norm(b) + 1e-12
print("\nCauchy-Schwarz holds on 1000 random pairs")

# --- orthogonality carries independent information --------------------------
e1, e2 = np.array([1.0, 0.0, 0.0]), np.array([0.0, 1.0, 0.0])
v = 3 * e1 + 7 * e2
print(f"\nv = 3*e1 + 7*e2 = {v}")
print(f"read off the e1 component with a dot product: {v @ e1}")
print(f"read off the e2 component: {v @ e2}   <- unaffected by the e1 part")

# --- high dimensions: random vectors are nearly orthogonal ------------------
print(f"\n{'dim':>6} {'mean |cos|':>12} {'std cos':>10} {'1/sqrt(n)':>11} "
      f"{'% within 5 deg of 90':>22}")
for n in (2, 3, 10, 100, 1000, 10000):
    a = rng.normal(size=(4000, n))
    b = rng.normal(size=(4000, n))
    a /= np.linalg.norm(a, axis=1, keepdims=True)
    b /= np.linalg.norm(b, axis=1, keepdims=True)
    cos = np.sum(a * b, axis=1)
    angles = np.degrees(np.arccos(np.clip(cos, -1, 1)))
    near_perp = np.mean(np.abs(angles - 90) < 5) * 100
    print(f"{n:>6} {np.abs(cos).mean():>12.4f} {cos.std():>10.4f} "
          f"{1/np.sqrt(n):>11.4f} {near_perp:>21.1f}%")

print("\nstd of the cosine tracks 1/sqrt(n): in high dimensions two random")
print("directions are almost always close to perpendicular.")

# --- high dimensions: distances concentrate ---------------------------------
print(f"\n{'dim':>6} {'nearest':>10} {'farthest':>10} {'ratio':>8}")
for n in (2, 10, 100, 1000):
    pts = rng.normal(size=(500, n))
    d = np.linalg.norm(pts[:, None, :] - pts[None, :, :], axis=-1)
    d = d[~np.eye(len(pts), dtype=bool)]
    print(f"{n:>6} {d.min():>10.3f} {d.max():>10.3f} {d.max()/d.min():>8.2f}")

print("\nThe far/near ratio collapses toward 1 as dimension grows — which is")
print("why exact nearest-neighbour search stops being informative (Part XI).")
```

## 8. Practical Example

Semantic search, meaning search by meaning rather than by exact words, is a dot
product. Seeing that in actual code teaches you more than a paragraph of
description.

A retrieval system stores each document as a vector. An embedding model
({{ch:emb-models}}) produces these vectors. It is trained so that documents
about similar things point in similar directions. The query is turned into a
vector in the same way. Ranking is then simple: compute one dot product per
document, and sort.

```python {tier=A name=semantic-search-toy}
"""Ranking by dot product — the arithmetic underneath semantic search.

The embeddings here are hand-built so the geometry is inspectable. Real ones
come from a trained model (Part XI); the ranking arithmetic is identical.
"""
import numpy as np

# Three interpretable axes: [sport, finance, cooking]
docs = {
    "Match report: late winner":      np.array([9.0, 0.0, 0.0]),
    "Club posts record revenues":     np.array([6.0, 7.0, 0.0]),
    "Interest rates held steady":     np.array([0.0, 9.0, 0.0]),
    "Braising for beginners":         np.array([0.0, 0.0, 8.0]),
    "Stadium caterer wins award":     np.array([3.0, 1.0, 6.0]),
}
names = list(docs)
D = np.stack([docs[k] for k in names])          # (5, 3)

query = np.array([5.0, 4.0, 0.0])               # "football club finances"

# One matrix-vector product scores every document at once (Chapter 4).
scores = D @ query
order = np.argsort(-scores)

print("query: football club finances -> [sport=5, finance=4, cooking=0]\n")
print(f"{'score':>7}  {'cos':>6}  document")
for i in order:
    cos = scores[i] / (np.linalg.norm(D[i]) * np.linalg.norm(query))
    print(f"{scores[i]:>7.1f}  {cos:>6.3f}  {names[i]}")

print("\nNote the disagreement between the two columns:")
best_dot = names[int(np.argmax(scores))]
cosines = scores / (np.linalg.norm(D, axis=1) * np.linalg.norm(query))
best_cos = names[int(np.argmax(cosines))]
print(f"  highest dot product : {best_dot}")
print(f"  highest cosine      : {best_cos}")
print("The dot product rewards long vectors — documents that are simply")
print("'about more' — while the cosine judges direction alone. Which you want")
print("is a design decision, not a detail (Chapter 5).")
```

The disagreement that this code prints is the practical lesson. The dot product
mixes up *relevance* with *magnitude*. And the length of an embedding often
records something beside the point, such as how long the document is, or how
confidently the encoder placed it. That is exactly why most retrieval systems
normalise their embeddings to length 1. Doing so turns the dot product into
cosine similarity. It is also why {{ch:math-norms}} exists.

## 9. Common Mistakes

**Using `*` for the dot product in NumPy.** `x * y` works elementwise and
returns a vector. `x @ y` returns a scalar, a single number. The bug gives no
error when later code broadcasts, meaning NumPy quietly stretches arrays to
fit. It often does.

**Confusing dimension with number of components.** Three vectors in $\R^{3}$
that lie in one plane span two dimensions, not three. Dimension counts
independent directions.

**Assuming the dot product measures similarity directly.** It measures
similarity *scaled by both lengths*. Unless your vectors are normalised, a high
dot product might mean "very relevant". Or it might just mean "very long".

**Trusting two- and three-dimensional intuition in high dimensions.** Almost
everything about distance and angle behaves differently at $n = 1000$. Run the
demonstration in {{sec:7-implementation}} yourself rather than just reading it.

**Forgetting that orthogonal does not mean independent in the statistical
sense.** Orthogonality is a geometric property of two fixed vectors. Statistical
independence is a property of random variables ({{ch:math-probability}}). For
centred data vectors (data with the average subtracted), zero correlation and
orthogonality do turn out to be the same ({{ch:math-covariance}}). That makes
the mix-up easy. But they are still different claims.

**Mixing row and column conventions.** $\vec{x}\T\vec{y}$ is a scalar.
$\vec{x}\vec{y}\T$ is an $n \times n$ matrix. The notation differs by just one
transpose, but the results could not be more different.

## 10. Connection to Previous Chapters

{{ch:math-notation}} gave you the summation notation that {{eq:dot-product}} is
written in. It also gave you the typography that tells $\vec{x}$ apart from $x$.
{{ch:math-functions}} supplied the function signatures. The dot product is a
function $\R^{n} \times \R^{n} \to \R$: two vectors in, one number out.

Looking ahead: {{ch:math-matrices}} shows that a matrix product is a grid of
dot products. It also shows that a matrix is a function that acts on vectors.
{{ch:math-norms}} builds length and distance on {{eq:dot-positive}}, and derives
cosine similarity from {{eq:dot-geometric}}. {{ch:math-eigen}} finds the
special directions that a transformation does not rotate.
{{ch:math-covariance}} shows that covariance is a dot product of centred data.
{{ch:math-derivatives}} shows that the directional derivative is a dot product
with the gradient.

Beyond Part I, {{ch:tf-scaled-dot-product}} uses this chapter's dot product as a
learned matching score. {{ch:emb-similarity}} uses it as a retrieval score. If
you want a fuller treatment of the linear algebra, {{cite:strang2010}} is the
recommended free course.

## 11. Exercises

**Beginner**

1. For $\vec{a} = [1, 2, 3]\T$ and $\vec{b} = [4, 5, 6]\T$, compute
   $\vec{a} + \vec{b}$, $3\vec{a}$, and $\vec{a}\T\vec{b}$.
2. Are $[1, 2]\T$ and $[-2, 1]\T$ orthogonal? Show your working.
3. Compute $\norm{[6, 8]\T}$. Then find the unit vector (length 1) that points
   the same way.
4. Write $[7, 5]\T$ as a linear combination of $[1, 0]\T$ and $[0, 1]\T$.
5. Give a vector orthogonal to $[3, 0, 4]\T$. How many such vectors are there?

**Intermediate**

6. Use {{eq:dot-geometric}} to compute the angle between $[1, 0]\T$ and
   $[1, 1]\T$.
7. Do $[1, 2]\T$, $[2, 4]\T$ and $[3, 1]\T$ span $\R^{2}$? Which of them is
   redundant (not needed), and why?
8. Compute the projection of $[5, 2]\T$ onto $[1, 1]\T$. Check that the
   residual is orthogonal to $[1, 1]\T$.
9. Two documents have embeddings $[3, 4]\T$ and $[30, 40]\T$. Compare them by
   dot product and by angle. Which comparison would you want in a search system?
   Why?
10. Explain why the dot product of a vector with itself can never be negative.
    What is that fact used for?

**Advanced**

11. Prove that $\vec{x} - \text{proj}_{\vec{y}}\vec{x}$ is orthogonal to
    $\vec{y}$ for any nonzero $\vec{y}$.
12. Prove the Cauchy-Schwarz inequality {{eq:cauchy-schwarz}} *without* using
    {{eq:dot-geometric}}. (Hint: treat
    $\norm{\vec{x} - t\vec{y}}^{2} \ge 0$ as a quadratic in $t$. Since it is
    never negative, its discriminant must be zero or negative.)
13. Prove the triangle inequality
    $\norm{\vec{x} + \vec{y}} \le \norm{\vec{x}} + \norm{\vec{y}}$ from
    Cauchy-Schwarz.
14. Show that if $\{\vec{v}_1, \ldots, \vec{v}_k\}$ are mutually orthogonal and
    nonzero, they are linearly independent. What upper limit does this put on
    $k$ in $\R^{n}$?

**Implementation**

15. Write the dot product as an explicit loop. Check it against `@` on random
    vectors of length 1000. Then time both, and explain the difference.
16. Write `project(x, y)` so it returns the vector projection. Write a test that
    checks the residual is orthogonal.
17. Extend the high-dimensional experiment in {{sec:7-implementation}}. Measure
    what fraction of a unit ball's volume lies within the inner 90% of its
    radius, as a function of $n$. Do this by sampling random points, and explain
    the result.
18. Take a set of 10 random vectors in $\R^{2}$, and another in $\R^{500}$. In
    each case, compute the cosine for every pair and report the largest. Explain
    the difference using the near-orthogonality result.

**Reasoning**

19. A model's residual stream has width 768. Argue that it can represent far
    more than 768 distinguishable features. State exactly what is given up.
20. Retrieval systems usually normalise embeddings before indexing (storing
    them for search). Give one situation where *not* normalising is the better
    choice.

## 12. Chapter Summary

A vector is an ordered list of numbers. You can read it as a point or as an
arrow. The book uses both readings all the time, and being fluent means
switching between them freely. Addition and scaling work componentwise. Adding
means following one arrow and then the next. Scaling means stretching an arrow.

A linear combination is a weighted sum of vectors. It sits underneath almost
every operation in this book: neuron pre-activations, attention outputs, PCA
reconstructions. The span of a set of vectors is everything their linear
combinations can reach. The dimension of a space is the number of independent
directions in it. That is not the same as the number of components you store.

The dot product multiplies componentwise and then sums. It measures agreement.
It is positive for aligned vectors, zero for orthogonal ones, and negative for
opposed ones. In algebra terms it is symmetric, bilinear and positive definite.
In geometry terms it equals $\norm{\vec{x}}\norm{\vec{y}}\cos\theta$. The law of
cosines proves the two descriptions are the same. Cauchy-Schwarz says it can
never be bigger than the product of the two lengths.

The dot product mixes direction with magnitude. So on its own it is not a
similarity measure: a long, irrelevant vector can beat a short, relevant one.
Removing the lengths gives cosine similarity. That is why retrieval systems
normalise.

Orthogonal directions carry independent information. A $d$-dimensional space
holds at most $d$ exactly orthogonal directions, but vastly more nearly
orthogonal ones. That fact, plus the way distances bunch together, is why
high-dimensional geometry does not match your two-dimensional intuition. It is
also why embedding spaces behave as they do.
