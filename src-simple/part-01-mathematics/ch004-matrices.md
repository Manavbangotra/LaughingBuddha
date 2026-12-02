---
id: math-matrices
number: 4
part: I
tier: focused
status: reviewed
requires: [math-vectors]
provides: [matrix, matrix-multiplication, transpose, identity-matrix,
           matrix-inverse, linear-map, rank, broadcasting]
citations: [strang2010, deisenroth2020]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Read a matrix as a function, not as a table. State the mapping
   $\R^{n} \to \R^{m}$ it stands for.
2. Multiply matrices. Predict the shape of the answer before you work it out.
   Explain why the inner sizes must agree.
3. Explain why matrix multiplication is associative (you can regroup it) but not
   commutative (you cannot swap the order). Say what each fact means for neural
   networks.
4. Read a matrix-vector product in three equivalent ways: as dot products, as a
   mix of columns, and as a transformation of space.
5. Use the transpose and its order-reversing rule
   $(\mat{A}\mat{B})\T = \mat{B}\T\mat{A}\T$.
6. Decide when a matrix can be inverted (undone). Explain what it means, in terms
   of lost information, when it cannot.
7. Define rank and work it out for small matrices. Explain why low rank is
   useful, not just a flaw.
8. Apply NumPy's broadcasting rules correctly, and recognise the bugs they hide.

## 2. Why This Matters

A neural network is a stack of matrix multiplications, with nonlinear functions
(functions whose graphs bend) between them. That is not a simplified story for
beginners. It is what the code really does. Strip away the framework, and a
transformer layer is six or seven matrix products, a function applied to each
number separately, and a normalisation step.

This directly shapes how you should think about model size and speed. When
people say a model has 70 billion parameters, nearly all of those parameters are
entries of matrices. When they say training needs a GPU, it is because GPUs
multiply matrices thousands of times faster than ordinary processors (CPUs).
When a model runs out of memory, it is usually because the result of some
in-between matrix product did not fit. Matrix multiplication is the basic unit
of work in this field. It plays the same role as a single instruction does in
ordinary programming.

There is also a payoff in understanding, and it is what this chapter is really
about. Seeing a matrix as a *table of numbers* gets you through the arithmetic.
Seeing it as a *function that transforms space* is what lets you understand
eigenvectors, PCA, LoRA, and the QK circuit inside attention, instead of just
memorising them. Moving from the first view to the second is the most valuable
thing in this chapter.

## 3. Prerequisites

You need {{ch:math-vectors}} for vectors, dot products, linear combinations,
span and linear independence. You need {{ch:math-notation}} for summation
notation.

## 4. Intuitive Explanation

### 4.1 A matrix is a function

A {{term:matrix}} is a rectangular grid of numbers:

$$
\mat{A} = \begin{bmatrix} 2 & 0 \\ 0 & 3 \end{bmatrix}
$$

The grid is how you store it. The useful view is different. $\mat{A}$ is a
*machine that takes in vectors and gives out vectors*. Feed it $[1, 1]\T$ and it
gives back $[2, 3]\T$. Feed it $[5, 0]\T$ and it gives back $[10, 0]\T$. This
particular matrix stretches everything by 2 sideways and by 3 up and down.

Once you take this view, rules that seemed random start to make sense. *Why must
the inner sizes match in a product?* Because you cannot feed a three-number
vector into a machine that expects two numbers. *Why can you not swap the order
in multiplication?* Because turning and then stretching is not the same as
stretching and then turning. *What is an eigenvector?* A direction the machine
does not turn.

{#tbl:matrix-actions caption="Small matrices and what they do to the plane. Reading matrices as actions rather than as tables is the shift this chapter is built around."}

| Matrix | Action on $\R^{2}$ |
|---|---|
| $\begin{bmatrix} 1 & 0 \\ 0 & 1 \end{bmatrix}$ | nothing — the identity |
| $\begin{bmatrix} 2 & 0 \\ 0 & 2 \end{bmatrix}$ | uniform scaling by 2 |
| $\begin{bmatrix} 2 & 0 \\ 0 & 0.5 \end{bmatrix}$ | stretch horizontally, squash vertically |
| $\begin{bmatrix} 0 & -1 \\ 1 & 0 \end{bmatrix}$ | rotate 90° anticlockwise |
| $\begin{bmatrix} 1 & 1 \\ 0 & 1 \end{bmatrix}$ | shear — slide the top sideways |
| $\begin{bmatrix} 1 & 0 \\ 0 & 0 \end{bmatrix}$ | project onto the horizontal axis |
| $\begin{bmatrix} 1 & 2 \\ 2 & 4 \end{bmatrix}$ | collapse the plane onto a single line |

The last two deserve a pause. They destroy information. After you project onto
the horizontal axis, the up-and-down part is gone, and nothing can bring it
back. Matrices like these have no inverse. That is what having no inverse
*means*. It is not a technical blockage. It is a statement that the
transformation threw something away.

In plain words: it is like a shadow on a wall. From the shadow you cannot tell
how tall the object was in the direction the light came from.

### 4.2 Matrix-vector products, three ways

Take $\mat{A} \in \R^{m \times n}$ and $\vec{x} \in \R^{n}$. You can read the
product $\mat{A}\vec{x}$ in three ways. All three give the same answer. Each is
useful in different places.

**As dot products (the row view).** Entry $i$ of the output is the dot product
of row $i$ of $\mat{A}$ with $\vec{x}$. This is how you work it out by hand. It
is also how people usually describe a neural network layer: each output neuron
takes a weighted sum of all the inputs.

**As a mix of columns (the column view).** The output is $x_1$ times column 1,
plus $x_2$ times column 2, and so on. This view tells you more. It says the
outputs you can reach are exactly the span of the columns, that is, every mix
of them. That is what {{term:rank}} measures.

**As a transformation (the geometric view).** $\mat{A}$ moves the point
$\vec{x}$ somewhere else. This view is what makes {{ch:math-eigen}} possible.

Here it is worked out, with $\mat{A} = \begin{bmatrix} 1 & 2 \\ 3 & 4 \end{bmatrix}$
and $\vec{x} = [5, 6]\T$:

- Row view: $[1 \cdot 5 + 2 \cdot 6,\; 3 \cdot 5 + 4 \cdot 6]\T = [17, 39]\T$.
- Column view: $5\begin{bmatrix}1\\3\end{bmatrix} + 6\begin{bmatrix}2\\4\end{bmatrix}
  = \begin{bmatrix}5\\15\end{bmatrix} + \begin{bmatrix}12\\24\end{bmatrix}
  = \begin{bmatrix}17\\39\end{bmatrix}$.

Same answer, different story.

### 4.3 Matrix-matrix products are composition

Multiplying two matrices builds one single matrix that does what applying both,
one after the other, would do:

$$
(\mat{A}\mat{B})\vec{x} = \mat{A}(\mat{B}\vec{x})
$$ (eq:matmul-composition)

Apply $\mat{B}$ first, then $\mat{A}$. This is exactly the composition from
{{ch:math-functions}}, and it reads right to left for the same reason.

It also explains, in one stroke, why a neural network needs nonlinear functions.
Two stacked linear layers compute $\mat{A}(\mat{B}\vec{x}) = (\mat{A}\mat{B})\vec{x}$.
That is just a single matrix. Ten stacked linear layers are also a single
matrix. Without something nonlinear between them, extra depth buys you nothing
at all ({{ch:dl-activations}}).

In plain words: two straight-line moves in a row are still one straight-line
move. To get a curve, you need a bend somewhere.

## 5. Formal Explanation

### 5.1 Definitions

A matrix $\mat{A} \in \R^{m \times n}$ has $m$ rows and $n$ columns. The entry
in row $i$, column $j$ is $A_{ij}$. The matrix stands for a
{{term:linear-map}} $f: \R^{n} \to \R^{m}$. "Linear" means

$$
f(a\vec{x} + b\vec{y}) = a\,f(\vec{x}) + b\,f(\vec{y})
$$ (eq:linearity)

In plain words: scaling or adding the inputs scales or adds the outputs in the
same way. Every linear map between finite-dimensional spaces is a matrix, and
every matrix is a linear map. The match is exact, which is why people use the two
words as if they meant the same thing.

> IMPORTANT: The shape is written rows-by-columns, but the map goes the *other*
> way. An $m \times n$ matrix maps $\R^{n} \to \R^{m}$. This ordering catches
> everyone at least once. Here is how to remember it: $\mat{A}\vec{x}$ needs
> $\vec{x}$ to have as many entries as $\mat{A}$ has columns.

### 5.2 Matrix multiplication

Take $\mat{A} \in \R^{m \times n}$ and $\mat{B} \in \R^{n \times p}$. The
product $\mat{C} = \mat{A}\mat{B} \in \R^{m \times p}$ has entries

$$
C_{ij} = \sum_{k=1}^{n} A_{ik}B_{kj}
$$ (eq:matmul)

Every entry of the result is a dot product: row $i$ of $\mat{A}$ against column
$j$ of $\mat{B}$. The inner sizes must agree. The number of columns in
$\mat{A}$ must equal the number of rows in $\mat{B}$. That is because it is the
length of the two vectors you are dotting together.

The shape rule is worth keeping as a picture:

$$
(m \times \underline{n}) \cdot (\underline{n} \times p) \;\to\; (m \times p)
$$

The underlined inner sizes must match, and then they disappear. The outer ones
survive. In plain words: like dominoes, the touching ends must match, and the
result has the two free ends.

Properties:

$$
(\mat{A}\mat{B})\mat{C} = \mat{A}(\mat{B}\mat{C})
\qquad\text{(associative)}
$$ (eq:matmul-associative)

$$
\mat{A}(\mat{B} + \mat{C}) = \mat{A}\mat{B} + \mat{A}\mat{C}
\qquad\text{(distributive)}
$$ (eq:matmul-distributive)

$$
\mat{A}\mat{B} \neq \mat{B}\mat{A}
\qquad\text{in general (not commutative)}
$$ (eq:matmul-noncommutative)

{{eq:matmul-noncommutative}} is not a technicality. Often $\mat{B}\mat{A}$ is
not even defined, because the shapes do not allow it. When both products exist,
they are usually different matrices. The order in which you transform space
matters.

> PRODUCTION TIP: {{eq:matmul-associative}} has real effects on cost. Suppose
> you compute $\mat{A}\mat{B}\mat{C}$ with $\mat{A} \in \R^{1000 \times 5}$,
> $\mat{B} \in \R^{5 \times 1000}$, $\mat{C} \in \R^{1000 \times 5}$. Grouped as
> $(\mat{A}\mat{B})\mat{C}$, it costs about $10^{7}$ operations (ten million).
> Grouped as $\mat{A}(\mat{B}\mat{C})$, it costs only about $5 \times
> 10^{4}$ (fifty thousand). That is a factor of 200 for the same answer. In plain
> words: the same journey, but one route is 200 times shorter. This is exactly
> the trick that makes LoRA cheap ({{ch:ft-lora}}).

### 5.3 Transpose

The {{term:transpose}} $\mat{A}\T$ swaps rows and columns:
$(\mat{A}\T)_{ij} = A_{ji}$. An $m \times n$ matrix becomes $n \times m$.

$$
(\mat{A}\T)\T = \mat{A}, \qquad
(\mat{A} + \mat{B})\T = \mat{A}\T + \mat{B}\T, \qquad
(\mat{A}\mat{B})\T = \mat{B}\T\mat{A}\T
$$ (eq:transpose-rules)

The last rule is the one to memorise: the order reverses. It follows directly
from {{eq:matmul}}. It appears all the time when working out gradients,
including the backward pass of attention in {{ch:tf-scaled-dot-product}}.

In plain words: to undo "put on socks, then shoes", you take off the shoes
first, then the socks. The transpose of a product works the same way.

A matrix is **symmetric** if $\mat{A}\T = \mat{A}$, that is, it looks the same
when mirrored across its diagonal. Covariance matrices ({{ch:math-covariance}})
and Hessians ({{ch:math-derivatives}}) are symmetric. Symmetry gives you real
structure. {{ch:math-eigen}} shows that such matrices always have a full set of
eigenvectors at right angles to each other.

### 5.4 Identity, inverse, and rank

The {{term:identity-matrix}} $\mat{I}_{n}$ has ones on the diagonal and zeros
everywhere else. It satisfies $\mat{A}\mat{I} = \mat{I}\mat{A} = \mat{A}$. It is
the transformation that does nothing, like multiplying a number by 1.

The {{term:matrix-inverse}} $\mat{A}\inv$, when it exists, satisfies

$$
\mat{A}\mat{A}\inv = \mat{A}\inv\mat{A} = \mat{I}
$$ (eq:inverse-def)

It undoes what the matrix did. It exists only for square matrices, and only for
those that lose no information. Formally, $\mat{A} \in \R^{n \times n}$ is
invertible if and only if its columns are linearly independent (none is a mix of
the others). That is the same as its rank being $n$. That is the same as its
determinant being nonzero. And that is the same as it having no zero singular
value ({{ch:math-eigen}}). These are all one condition wearing different clothes.

The {{term:rank}} of a matrix is the dimension of its column span. In plain
words, it is how many truly independent directions its outputs can reach. It
also equals the dimension of its *row* span. That is not obvious, but the two
are always the same number. For $\mat{A} \in \R^{m \times n}$,
$\rank(\mat{A}) \le \min(m, n)$. The matrix is **full rank** when the two sides
are equal, and **rank-deficient** otherwise.

Rank is the idea that does the most work later in this book. Low rank means the
transformation squeezes its input into a thin slice of the output space. And
*that is often exactly what you want*:

- PCA keeps the top-$k$ directions of variance (spread) and throws away the
  rest ({{ch:ml-pca}}).
- LoRA limits a weight update to rank $r \ll d$, much smaller than the full
  size. That cuts the number of trainable parameters by many factors of ten
  ({{ch:ft-lora}}).
- The rank of an attention head's QK circuit is capped by $d_k$. That cap is
  what makes running many heads affordable ({{ch:tf-multi-head}}).

In plain words: low rank is like a summary. You keep the few directions that
matter and drop the rest.

> NOTE: Determinants get one sentence in this book. The determinant is the
> factor by which a transformation scales volume, and it is zero exactly when the
> transformation flattens space. That is all you need. In machine learning,
> every computing use of determinants has been replaced by decompositions, which
> tell you more and are numerically better behaved.

### 5.5 Broadcasting

{{term:broadcasting}} is not mathematics. It is a convention that number-crunching
libraries use, so that you can combine arrays of different shapes without
copying them by hand. It is here because more beginner bugs come from
broadcasting than from any real matrix algebra.

The rule: line the shapes up from the right. Each pair of sizes must either be
equal, or one of them must be 1. If one is 1, it is treated as if it were
repeated to match.

$$
(3, 4) + (4,) \to (3, 4) \qquad \text{row vector added to every row}
$$
$$
(3, 4) + (3, 1) \to (3, 4) \qquad \text{column vector added to every column}
$$
$$
(3, 4) + (3,) \to \text{error} \qquad \text{4 and 3 are incompatible}
$$

The danger is not the error case. Errors are helpful, because they stop you.
The danger is the *silent* case. That is where a shape mistake broadcasts into
something valid but wrong. {{sec:7-implementation}} shows one.

## 6. Mathematical Foundation

### 6.1 Why the transpose reverses order

$(\mat{A}\mat{B})\T = \mat{B}\T\mat{A}\T$ is used so often, and remembered
wrongly so often, that it is worth deriving.

Take entry $(i, j)$ of the left side. By the definition of the transpose, that
is entry $(j, i)$ of $\mat{A}\mat{B}$:

$$
\big((\mat{A}\mat{B})\T\big)_{ij} = (\mat{A}\mat{B})_{ji} = \sum_{k} A_{jk}B_{ki}
$$

Now take entry $(i, j)$ of the right side. Use {{eq:matmul}}, then use the
definition of the transpose twice:

$$
(\mat{B}\T\mat{A}\T)_{ij} = \sum_{k} (\mat{B}\T)_{ik}(\mat{A}\T)_{kj}
                           = \sum_{k} B_{ki}A_{jk}
$$

The two sums have the same terms. $A_{jk}B_{ki}$ and $B_{ki}A_{jk}$ differ only
in the order of two single numbers, and that order does not matter. So the
matrices are equal. The order reverses because the transpose swaps which index
is being added up against.

### 6.2 A worked product

Work out $\mat{A}\mat{B}$ for

$$
\mat{A} = \begin{bmatrix} 1 & 2 & 3 \\ 4 & 5 & 6 \end{bmatrix},
\qquad
\mat{B} = \begin{bmatrix} 7 & 8 \\ 9 & 10 \\ 11 & 12 \end{bmatrix}
$$ (eq:worked-matrices)

Shapes first: $(2 \times \underline{3})(\underline{3} \times 2) \to (2 \times 2)$.
The inner 3s match, so the product exists. It will have four entries.

$$
C_{11} = 1(7) + 2(9) + 3(11) = 7 + 18 + 33 = 58
$$
$$
C_{12} = 1(8) + 2(10) + 3(12) = 8 + 20 + 36 = 64
$$
$$
C_{21} = 4(7) + 5(9) + 6(11) = 28 + 45 + 66 = 139
$$
$$
C_{22} = 4(8) + 5(10) + 6(12) = 32 + 50 + 72 = 154
$$

$$
\mat{A}\mat{B} = \begin{bmatrix} 58 & 64 \\ 139 & 154 \end{bmatrix}
$$ (eq:worked-product)

Now notice that $\mat{B}\mat{A}$ is $(3 \times 2)(2 \times 3) \to (3 \times 3)$.
That is a completely different shape. The two products are not just unequal.
They are not even the same kind of object.

### 6.3 Rank, computed

Look at

$$
\mat{M} = \begin{bmatrix} 1 & 2 & 3 \\ 2 & 4 & 6 \\ 1 & 1 & 1 \end{bmatrix}
$$ (eq:rank-example)

Row 2 is exactly twice row 1, so it adds no new direction. Rows 1 and 3 are not
multiples of each other, so together they give two directions. The rank is 2.

Here is the picture. $\mat{M}$ maps $\R^{3}$ into a flat two-dimensional plane
inside $\R^{3}$. One whole dimension of the input is wiped out. There is a
nonzero vector $\vec{v}$ with $\mat{M}\vec{v} = \vec{0}$. In other words, the
null space (the set of inputs sent to zero) contains more than just zero. As a
result, $\mat{M}$ has no inverse. Two different inputs give the same output, so
you cannot tell which one to go back to.

> MATH NOTE: The rank-nullity theorem says this exactly. For
> $\mat{A} \in \R^{m \times n}$, $\rank(\mat{A}) + \dim(\text{null}(\mat{A})) = n$.
> Every dimension of the input is either kept as an independent output direction
> or destroyed. Here $2 + 1 = 3$. This is the cleanest way to see that losing
> information and having no inverse are the same thing.

### 6.4 A neural network layer, in matrix form

Now put it all together. Here is a fully connected layer applied to a batch of
$B$ examples, each with $d_{\text{in}}$ features (input numbers):

$$
\mat{H} = \phi\big(\mat{X}\mat{W} + \vec{b}\big)
$$ (eq:dense-layer)

Here $\mat{X} \in \R^{B \times d_{\text{in}}}$ holds the inputs, one example per
row. $\mat{W} \in \R^{d_{\text{in}} \times d_{\text{out}}}$ holds the weights.
$\vec{b} \in \R^{d_{\text{out}}}$ is the bias, broadcast across every row. $\phi$
is a nonlinear function applied to each number separately. And
$\mat{H} \in \R^{B \times d_{\text{out}}}$ is the output.

Every idea in this chapter appears in that one line. The shape rule decides what
fits. The row view says each output feature is a weighted sum of the inputs. The
column view says the output is a mix of $\mat{W}$'s columns. Broadcasting adds
the bias to every row. And $\phi$ is there exactly because, without it,
{{eq:matmul-composition}} would collapse the whole network into one single
matrix.

The number of parameters is $d_{\text{in}} \times d_{\text{out}} + d_{\text{out}}$:
the weights plus the biases. The cost of the forward pass is about
$2 B\, d_{\text{in}} d_{\text{out}}$ floating-point operations (FLOPs), one
multiply and one add per weight per example. You will use these two formulas
again and again. They are how model size and training cost are estimated all
through {{part:23}}.

## 7. Implementation

```python {tier=A name=matrices-numpy}
"""Matrices as transformations, the three readings of a product, rank,
associativity as a cost decision, and the broadcasting bug that hides.
"""
import numpy as np

A = np.array([[1.0, 2.0, 3.0],
              [4.0, 5.0, 6.0]])          # (2, 3) : maps R^3 -> R^2
B = np.array([[7.0, 8.0],
              [9.0, 10.0],
              [11.0, 12.0]])             # (3, 2) : maps R^2 -> R^3

print("A", A.shape, " B", B.shape)
print("A @ B  ->", (A @ B).shape, "\n", A @ B)
print("B @ A  ->", (B @ A).shape, " (a different object entirely)")
assert np.array_equal(A @ B, [[58, 64], [139, 154]])   # eq. 4.10

# --- the three readings of a matrix-vector product --------------------------
M = np.array([[1.0, 2.0], [3.0, 4.0]])
x = np.array([5.0, 6.0])

row_view = np.array([M[0] @ x, M[1] @ x])              # dot products
col_view = x[0] * M[:, 0] + x[1] * M[:, 1]             # linear combination
assert np.allclose(row_view, col_view) and np.allclose(row_view, M @ x)
print(f"\nrow view {row_view} == column view {col_view} == M @ x {M @ x}")

# --- eq. 4.11: the transpose reverses order ---------------------------------
assert np.allclose((A @ B).T, B.T @ A.T)
print("(A B)^T == B^T A^T verified")

# --- matrices as actions on the plane (table 4.1) ---------------------------
actions = {
    "identity":    np.array([[1.0, 0.0], [0.0, 1.0]]),
    "scale x2":    np.array([[2.0, 0.0], [0.0, 2.0]]),
    "rotate 90":   np.array([[0.0, -1.0], [1.0, 0.0]]),
    "shear":       np.array([[1.0, 1.0], [0.0, 1.0]]),
    "project x":   np.array([[1.0, 0.0], [0.0, 0.0]]),
    "collapse":    np.array([[1.0, 2.0], [2.0, 4.0]]),
}
v = np.array([1.0, 1.0])
print(f"\n{'action':<12} {'M @ [1,1]':<18} {'rank':>5} {'invertible':>11}")
for name, Mx in actions.items():
    r = np.linalg.matrix_rank(Mx)
    print(f"{name:<12} {str(Mx @ v):<18} {r:>5} {str(r == 2):>11}")

# --- rank and information loss (eq. 4.13) -----------------------------------
Mr = np.array([[1.0, 2.0, 3.0],
               [2.0, 4.0, 6.0],       # exactly 2x row 1 — no new direction
               [1.0, 1.0, 1.0]])
print(f"\nrank of the 3x3 example: {np.linalg.matrix_rank(Mr)} (not 3)")

# Two different inputs map to the same output, so the map cannot be inverted.
null_vec = np.linalg.svd(Mr)[2][-1]          # last right-singular vector
print(f"a null-space direction: {np.round(null_vec, 4)}")
print(f"M @ that direction    : {np.round(Mr @ null_vec, 12)}  <- zero")
u = np.array([1.0, 1.0, 1.0])
print(f"M @ u == M @ (u + null): "
      f"{np.allclose(Mr @ u, Mr @ (u + null_vec))}  <- information destroyed")

# --- eq. 4.7: associativity is a cost decision ------------------------------
rng = np.random.default_rng(0)
P = rng.normal(size=(1000, 5))
Q = rng.normal(size=(5, 1000))
R = rng.normal(size=(1000, 5))
left = (P @ Q) @ R            # builds a 1000x1000 intermediate
right = P @ (Q @ R)           # builds a 5x5 intermediate
assert np.allclose(left, right)
cost_left = 1000 * 5 * 1000 + 1000 * 1000 * 5
cost_right = 5 * 1000 * 5 + 1000 * 5 * 5
print(f"\nsame result, different cost: (PQ)R ~ {cost_left:,} ops, "
      f"P(QR) ~ {cost_right:,} ops  ({cost_left // cost_right}x)")
print("This is exactly the trick that makes LoRA cheap (Part XIV).")

# --- stacked linear layers collapse to one matrix ---------------------------
W1, W2, W3 = rng.normal(size=(4, 6)), rng.normal(size=(6, 5)), rng.normal(size=(5, 3))
xin = rng.normal(size=(2, 4))
stacked = ((xin @ W1) @ W2) @ W3
single = xin @ (W1 @ W2 @ W3)
assert np.allclose(stacked, single)
print("\nthree linear layers == one matrix — which is why nonlinearities exist")

# --- broadcasting: the helpful error and the silent bug ---------------------
X = np.arange(12, dtype=float).reshape(3, 4)
print("\n(3,4) + (4,)  ->", (X + np.ones(4)).shape, " row vector added to each row")
print("(3,4) + (3,1) ->", (X + np.ones((3, 1))).shape, " column added to each column")
try:
    X + np.ones(3)
except ValueError as exc:
    print("(3,4) + (3,)  -> ValueError:", str(exc)[:60])

# The dangerous case: no error, wrong answer. Intending a per-row offset but
# passing a (3,1) instead of a (1,3) produces a valid array of the wrong shape.
per_column = np.array([10.0, 20.0, 30.0, 40.0])      # intended: one per column
wrong = np.array([10.0, 20.0, 30.0]).reshape(3, 1)   # typo: one per row
print(f"\nintended shape {(X + per_column).shape}, "
      f"typo also valid with shape {(X + wrong).shape} — no error raised")
print("Broadcasting turns a shape mistake into a plausible wrong answer.")
print("Assert your shapes; do not rely on an exception.")
```

## 8. Practical Example

The clearest place to see matrices doing real work is a neural network layer
run on a batch of examples. There, the shape reasoning has to be exactly right.

```python {tier=A name=dense-layer}
"""A fully connected layer, forward pass only, with shapes asserted at every
step and the parameter and FLOP counts computed from the formulas of section 6.4.
"""
import numpy as np

rng = np.random.default_rng(0)

B, d_in, d_out = 8, 128, 64          # batch, input width, output width

X = rng.normal(size=(B, d_in))                       # a batch of examples
W = rng.normal(size=(d_in, d_out)) * np.sqrt(2.0 / d_in)   # He initialisation
b = np.zeros(d_out)


def relu(z):
    return np.maximum(z, 0.0)


def dense_forward(X, W, b, activation=relu):
    """eq. 4.15 : H = phi(XW + b)."""
    assert X.ndim == 2 and W.ndim == 2
    assert X.shape[1] == W.shape[0], (
        f"inner dims must match: X is {X.shape}, W is {W.shape}")
    Z = X @ W + b                     # (B, d_in) @ (d_in, d_out) -> (B, d_out)
    assert Z.shape == (X.shape[0], W.shape[1])
    return activation(Z)


H = dense_forward(X, W, b)
print(f"X {X.shape}  @  W {W.shape}  +  b {b.shape}   ->   H {H.shape}")

params = d_in * d_out + d_out
flops = 2 * B * d_in * d_out
print(f"\nparameters : {params:,}   (d_in*d_out + d_out)")
print(f"FLOPs      : {flops:,}   (2 * B * d_in * d_out)")

# Scale that up to a realistic transformer feed-forward block and the numbers
# stop being abstract.
d_model, d_ff, seq, batch = 4096, 11008, 2048, 1
ffn_params = 2 * d_model * d_ff
ffn_flops = 2 * 2 * batch * seq * d_model * d_ff
print(f"\none transformer FFN block at d_model={d_model}, d_ff={d_ff}:")
print(f"  parameters : {ffn_params/1e6:,.1f} M")
print(f"  FLOPs for {seq} tokens : {ffn_flops/1e9:,.1f} G")
print(f"  across 32 layers : {32*ffn_params/1e9:,.2f} B parameters")

# --- the column view, made visible ------------------------------------------
# Output feature j is a weighted sum of inputs; equivalently the output vector
# is a linear combination of W's columns with the input as coefficients.
x0 = X[0]
combo = sum(x0[i] * W[i] for i in range(d_in))
assert np.allclose(combo, x0 @ W)
print("\ncolumn view confirmed: x @ W == sum_i x_i * W[i, :]")
```

The parameter and FLOP formulas printed there are the same ones used all
through {{part:23}} to size models and to estimate the cost of serving them.
They are not rough teaching versions. They are the real arithmetic. Knowing them
lets you predict whether a model will fit on a given accelerator (GPU or
similar chip) before you even try.

## 9. Common Mistakes

**Getting the shape rule backwards.** An $m \times n$ matrix maps
$\R^{n} \to \R^{m}$. The shape is rows-by-columns, but the map goes right to
left.

**Assuming $\mat{A}\mat{B} = \mat{B}\mat{A}$.** This is usually false, and often
the second product is not even defined. The order carries meaning.

**Forgetting to reverse in the transpose rule.** $(\mat{A}\mat{B})\T$ is
$\mat{B}\T\mat{A}\T$, not $\mat{A}\T\mat{B}\T$. This mistake spreads silently
through gradient derivations.

**Using `A * B` in NumPy for matrix multiplication.** `*` multiplies entry by
entry. Use `@` instead. When the shapes happen to suit both, the bug makes no
noise at all.

**Relying on broadcasting to catch shape errors.** Often it will not. Check your
shapes explicitly with assertions, as the code above does.

**Treating rank deficiency as a numerical nuisance.** It is a statement about
information. A rank-deficient map has thrown something away, and no algorithm
can get it back. A related trap: `np.linalg.matrix_rank` uses a tolerance. So a
matrix that is nearly singular in exact arithmetic may report full rank. Check
the singular values ({{ch:math-eigen}}) rather than trusting the single whole
number it gives you.

**Inverting a matrix to solve a linear system.** Never compute $\mat{A}\inv
\vec{b}$. Use `np.linalg.solve(A, b)`. It is faster and much more accurate.
{{ch:math-eigen}} explains why, using the condition number.

**Ignoring the order of chained products.** {{eq:matmul-associative}} says the
answer is the same either way. It does not say the cost is. A two-hundred-fold
saving can be yours for free.

## 10. Connection to Previous Chapters

{{ch:math-vectors}} supplied the dot product. {{eq:matmul}} does dot products in
bulk. That chapter also supplied span and linear independence, which are what
{{term:rank}} counts. {{ch:math-functions}} supplied composition, and
{{eq:matmul-composition}} shows that composition is matrix multiplication.

Looking forward: {{ch:math-norms}} measures the size of the transformations
defined here. {{ch:math-eigen}} finds the directions a matrix does not turn, and
splits every matrix into pieces you can interpret. That is where rank becomes
truly powerful. {{ch:math-derivatives}} arranges partial derivatives into a
matrix called the Jacobian, and the chain rule becomes matrix multiplication.
{{ch:math-covariance}} builds the covariance matrix.

Beyond Part I: {{ch:dl-forward}} is just {{eq:dense-layer}} repeated.
{{ch:ml-pca}} and {{ch:ft-lora}} are both uses of low rank. And
{{ch:tf-scaled-dot-product}} is built entirely from the products in this
chapter. Its QK circuit is an example of {{eq:matmul-associative}}, regrouped.

## 11. Exercises

**Beginner**

1. For $\mat{A} \in \R^{3 \times 5}$ and $\mat{B} \in \R^{5 \times 2}$, give the
   shapes of $\mat{A}\mat{B}$, $\mat{B}\T\mat{A}\T$, and $\mat{A}\T$. Which of
   $\mat{B}\mat{A}$ and $\mat{A}\mat{B}$ is defined?
2. Work out $\begin{bmatrix}1&2\\3&4\end{bmatrix}\begin{bmatrix}5\\6\end{bmatrix}$
   using the row view. Then do it again using the column view.
3. Write down the $2 \times 2$ matrix that flips the plane over the horizontal
   axis, like a mirror. Check it on $[3, 5]\T$.
4. What is the rank of $\begin{bmatrix}1&2\\2&4\end{bmatrix}$? Can it be
   inverted?
5. Give the shape you get by broadcasting $(5, 3)$ with $(3,)$, with $(5, 1)$,
   and with $(5,)$.

**Intermediate**

6. Check {{eq:worked-product}} by hand. Then work out $\mat{B}\mat{A}$ and state
   its shape.
7. Show that $(\mat{A}\mat{B}\mat{C})\T = \mat{C}\T\mat{B}\T\mat{A}\T$.
8. A dense layer maps 512 features to 2048. How many parameters does it have,
   counting biases? How many FLOPs does it take for a batch of 32?
9. Using {{eq:matmul-composition}}, explain why a network made only of linear
   layers can do no more than a single linear layer.
10. Give a $3 \times 3$ matrix of rank 1. Describe in pictures what it does to
    $\R^{3}$.
11. For $\mat{A} \in \R^{1000 \times 10}$, $\mat{B} \in \R^{10 \times 1000}$ and
    $\vec{x} \in \R^{1000}$, compare the cost of $(\mat{A}\mat{B})\vec{x}$ with
    that of $\mat{A}(\mat{B}\vec{x})$.

**Advanced**

12. Prove that $\rank(\mat{A}\mat{B}) \le \min(\rank(\mat{A}), \rank(\mat{B}))$.
13. Prove that a square matrix can be inverted if and only if its columns are
    linearly independent.
14. Show that the product of two symmetric matrices is symmetric only when they
    commute (when their order can be swapped).
15. Show that any rank-$r$ matrix $\mat{A} \in \R^{m \times n}$ can be written
    as $\mat{U}\mat{V}$ with $\mat{U} \in \R^{m \times r}$ and
    $\mat{V} \in \R^{r \times n}$. Count the parameters in each form. Say when
    the factored form is cheaper. This is the LoRA argument.

**Implementation**

16. Write matrix multiplication with three nested loops. Check it against `@` on
    random matrices. Then time both at $256 \times 256$ and explain the gap.
17. Write `safe_matmul(A, B)`. It should raise a helpful error that names both
    shapes when the inner sizes disagree.
18. Build a broadcasting bug that gives a believable wrong answer without
    raising an error. Then write the assertion that would have caught it.
19. Compare `np.linalg.inv(A) @ b` with `np.linalg.solve(A, b)` by experiment, on
    a system you make ill-conditioned on purpose. Measure both accuracy and time.

**Reasoning**

20. Why do GPUs help so much more with deep learning than with, say, sorting?
    Answer in terms of what {{eq:matmul}} lets happen at the same time.
21. LoRA freezes a weight matrix $\mat{W}$ and learns a low-rank update
    $\Delta\mat{W} = \mat{B}\mat{A}$. Using rank, explain what this assumes about
    how fine-tuning changes a model. When might that assumption fail?

## 12. Chapter Summary

A matrix is a linear map, not a table. An $m \times n$ matrix transforms
$\R^{n} \to \R^{m}$. Reading matrices as actions on space (stretching, turning,
shearing, projecting) is what makes the rest of linear algebra make sense,
instead of being a list of procedures.

A matrix-vector product has three equivalent readings. It is the dot products
of the rows with the input. It is a mix of the columns, weighted by the input.
And it is a transformation of a point. The column view is the one that explains
rank.

Matrix multiplication is composition: $\mat{A}\mat{B}$ applies $\mat{B}$ first.
Inner sizes must match, and then they disappear. The operation is associative
and distributive, but not commutative. Associativity is a real chance to save
work. Regrouping a chain can change its cost by many factors of ten. That
arithmetic is what lies behind LoRA.

The transpose swaps indices and reverses the order of a product:
$(\mat{A}\mat{B})\T = \mat{B}\T\mat{A}\T$. Symmetric matrices, which include
covariance matrices and Hessians, have special structure that
{{ch:math-eigen}} makes use of.

Rank is the number of independent directions a matrix's output can cover.
Full-rank square matrices can be inverted. Rank-deficient ones have destroyed
information and cannot be undone. Low rank is often a feature rather than a
flaw. It is the shared idea behind PCA, LoRA, and the per-head size in
multi-head attention.

Stacked linear layers collapse into a single matrix. So depth is worthless
without a nonlinear function between the layers. That is the whole reason
activation functions exist.

Broadcasting lets arrays of different shapes combine, lining them up from the
right. Its errors are helpful. Its silent successes are not. Check shapes
explicitly.
