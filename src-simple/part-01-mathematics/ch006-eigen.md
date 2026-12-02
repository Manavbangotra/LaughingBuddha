---
id: math-eigen
number: 6
part: I
tier: focused
status: reviewed
requires: [math-matrices, math-norms]
provides: [eigenvector, eigenvalue, diagonalisation,
           singular-value-decomposition, low-rank-approximation, spectral-norm,
           condition-number]
citations: [strang2010, deisenroth2020]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Define an eigenvector and an eigenvalue. Explain what each one means as a
   picture in space.
2. Compute the eigenvalues and eigenvectors of a $2 \times 2$ matrix by hand.
3. State the spectral theorem for symmetric matrices. Say why symmetry
   matters.
4. State the singular value decomposition (SVD). Explain what each of its
   three factors does in a picture. Say why it exists for every matrix, while
   diagonalisation does not.
5. Cut an SVD short to get the best rank-$k$ approximation. State the
   Eckart-Young theorem, which promises that this cut is the best one possible.
6. Compute the spectral norm and the condition number from the singular values.
   Explain what a large condition number costs you.
7. Explain how PCA, LoRA and embedding compression are all the same operation.

## 2. Why This Matters

This is the chapter where linear algebra stops being arithmetic and starts
paying for itself.

The key observation is this. Most matrices that come from real data are
*approximately low rank*. That means they hold far less real information than
their size suggests. Take a table of ratings with a million users and a hundred
thousand items. It is not a hundred billion independent numbers. A few hundred
hidden factors (called *latent factors*) describe it better. Think of a factor
like "how much this person likes action films". A batch of image embeddings
does not fill its 768-dimensional space evenly. The points crowd near a surface
with far fewer dimensions. And when you fine-tune a model, the change to its
weights does not touch all directions equally. It piles up in a few.

In plain words: big tables of real numbers usually have a simple pattern
hiding inside them, and you can describe them with much less data.

The singular value decomposition is the tool that finds this hidden structure.
It does so in the best possible way. That is not just a boast: you can state it
exactly and prove it. Once you have the SVD, a surprising number of techniques
that look separate turn out to be the same thing:

- **PCA** is the SVD of centred data ({{ch:ml-pca}}).
- **Low-rank matrix factorisation** for recommenders is a truncated (cut-short)
  SVD ({{ch:ds-recsys}}).
- **LoRA** forces a fine-tuning update to be low rank. It rests on an idea
  checked by experiment: that the update is low-rank anyway
  ({{ch:ft-lora}}).
- **Embedding compression** cuts short the SVD of an embedding matrix.
- **Whitening** and preconditioning rescale the data by the singular values.

Eigenvalues also explain a whole class of training failures directly. Deep
networks sometimes have gradients that explode (grow huge) or vanish (shrink to
nothing) as they pass through many layers. That is a question about multiplying
by a matrix over and over. And repeated multiplication is controlled entirely
by eigenvalues ({{ch:dl-initialization}}). Whether gradient descent zigzags or
heads cleanly downhill is a question about the condition number
({{ch:math-optimization}}).

## 3. Prerequisites

You need {{ch:math-matrices}} for matrices as linear maps, matrix
multiplication, transpose, rank and invertibility. You need {{ch:math-norms}}
for the $L_2$, Frobenius and spectral norms (ways of measuring the size of a
vector or matrix). You need {{ch:math-vectors}} for orthogonality (being at
right angles) and linear independence.

## 4. Intuitive Explanation

### 4.1 Directions a transformation leaves alone

{{ch:math-matrices}} showed that a matrix is a transformation of space. It
moves every point to a new place. Most vectors get both turned and stretched.
But most matrices have a few special directions that are *not* turned at all.
Along those directions, vectors are only stretched or shrunk.

Those directions are the {{term:eigenvector}}s. The stretch factor along each
one is its {{term:eigenvalue}}. ("Eigen" is German for "own": these are the
matrix's own directions.)

$$
\mat{A}\vec{v} = \lambda\vec{v}
$$ (eq:eigen-def)

Read this as: applying $\mat{A}$ to $\vec{v}$ has the same effect as
multiplying $\vec{v}$ by a plain number. Along this one direction, the whole
transformation acts like simple scaling.

Take $\mat{A} = \begin{bmatrix} 2 & 0 \\ 0 & 3\end{bmatrix}$. The horizontal
direction $[1, 0]\T$ is stretched by 2 and not turned. So it is an eigenvector
with eigenvalue 2. The vertical direction is an eigenvector with eigenvalue 3.
Any other direction, say $[1, 1]\T$, becomes $[2, 3]\T$. That points somewhere
different, so it is not an eigenvector.

In plain words: imagine stretching a rubber sheet. Most arrows drawn on it
swing round to a new angle. A few arrows only get longer or shorter. Those are
the eigenvectors.

### 4.2 Why anyone cares: repeated application

Eigenvectors matter because they make repeated application easy to think
about.

Applying $\mat{A}$ a hundred times to a general vector means a hundred matrix
products. The result is hard to describe. But if $\vec{v}$ is an eigenvector,
then

$$
\mat{A}^{100}\vec{v} = \lambda^{100}\vec{v}
$$ (eq:eigen-power)

and the whole question shrinks to one number raised to a power. You can split
any vector into eigenvector pieces (when there is a full set of them). So the
behaviour of $\mat{A}^{k}$ on *anything* is controlled by the eigenvalues.

The result is stark. If the largest eigenvalue is bigger than 1, repeated
application blows up. If all eigenvalues are below 1, everything shrinks to
zero. Think of money in a bank: 1.1 times a year grows without limit, 0.9 times
a year fades to nothing. This is not an abstract point. It is exactly why
gradients explode or vanish in deep networks ({{ch:dl-initialization}}). It is
why recurrent networks struggle with long sequences ({{ch:dl-rnns}}). And it is
why weight initialisation schemes (the rules for choosing starting weights) are
designed to keep the relevant eigenvalues near 1.

### 4.3 The SVD: every matrix is rotate, stretch, rotate

Eigenvectors have two serious limits. They only exist for square matrices. And
even some square matrices do not have a full set of them.

The {{term:singular-value-decomposition}} has neither problem. It says that
**every** matrix can be written as

$$
\mat{A} = \mat{U}\mat{\Sigma}\mat{V}\T
$$ (eq:svd)

That holds whether the matrix is square or not, invertible or not. Here
$\mat{U}$ and $\mat{V}$ are rotations (more exactly, orthogonal matrices,
which may also flip). $\mat{\Sigma}$ is diagonal, with entries that are zero or
positive.

As a picture: **every linear transformation, with no exceptions, is a rotation,
then a stretch along the axes, then another rotation.** That is a remarkable
statement. Shears, projections, reflections, and every squashing and skewing
transformation you can build all break down this way.

```mermaid {#fig:svd-geometry caption="The SVD as three geometric steps. Any matrix, however complicated it looks, does exactly this: rotate the input onto a set of orthogonal axes, scale along those axes, then rotate into the output space."}
graph LR
  X["input<br/>unit circle"] -->|"V<sup>T</sup><br/>rotate"| R1["aligned<br/>circle"]
  R1 -->|"Σ<br/>scale each axis<br/>by σ<sub>i</sub>"| E["ellipse<br/>axes = σ<sub>1</sub>, σ<sub>2</sub>"]
  E -->|"U<br/>rotate"| Y["output<br/>ellipse in place"]
```

The **singular values** $\sigma_1 \ge \sigma_2 \ge \cdots \ge 0$ sit on the
diagonal of $\mat{\Sigma}$. They are the stretch factors, sorted largest first.
That sorting is what makes the SVD useful for compression. The first few
singular values capture the directions where the matrix does most of its work.
The tail often adds almost nothing.

### 4.4 Low rank is compression

If the singular values shrink quickly, you can throw the small ones away.

Keeping only the top $k$ gives a rank-$k$ matrix $\mat{A}_k$ that is close to
$\mat{A}$. Instead of storing $mn$ numbers you store $k(m + n + 1)$. When
$k \ll \min(m, n)$ (k much smaller than both sides of the matrix), that is a
big saving.

In plain words: it is like describing a photo by its few main shapes instead of
listing every pixel.

The Eckart-Young theorem, stated in {{sec:5-formal-explanation}}, says
something stronger and truly surprising. This cut is the *best possible*
rank-$k$ approximation, in both the Frobenius and spectral norms. It is not just
a good rule of thumb. It is provably the best. No cleverer method exists.

## 5. Formal Explanation

### 5.1 Eigenvalues and eigenvectors

Take a square matrix $\mat{A} \in \R^{n \times n}$. A nonzero vector $\vec{v}$
that satisfies {{eq:eigen-def}} is an eigenvector with eigenvalue $\lambda$.
Moving terms around gives:

$$
(\mat{A} - \lambda\mat{I})\vec{v} = \vec{0}
$$ (eq:eigen-rearranged)

For a nonzero $\vec{v}$ to exist, $\mat{A} - \lambda\mat{I}$ must be singular
(it must squash some direction flat to zero). That happens exactly when

$$
\det(\mat{A} - \lambda\mat{I}) = 0
$$ (eq:characteristic)

This is the **characteristic equation**. It is a degree-$n$ polynomial in
$\lambda$, and its roots are the eigenvalues.

> NOTE: {{eq:characteristic}} is the *definition* route. It is how you work out
> eigenvalues by hand for $2 \times 2$ and $3 \times 3$ matrices. It is firmly
> **not** how computers work them out. Finding the roots of a polynomial is
> unstable: tiny rounding errors grow into large mistakes. Real software uses
> step-by-step methods such as the QR algorithm. This is the one place the
> determinant appears in this book. It appears only to define, not to compute.

Eigenvalues can be complex numbers even when the matrix is real. For example, a
rotation matrix has no real eigenvector. That makes sense: a rotation turns
everything, so no direction stays put. Eigenvectors are only fixed up to scale,
because scaling $\vec{v}$ in {{eq:eigen-def}} changes nothing. By convention you
scale them to length one.

### 5.2 The spectral theorem

Symmetric matrices are special. A symmetric matrix equals its own transpose: it
looks the same flipped across its diagonal. Covariance matrices
({{ch:math-covariance}}) and Hessians ({{ch:math-derivatives}}) are symmetric.
So this special case covers much of what this book needs.

**Spectral theorem.** If $\mat{A} \in \R^{n \times n}$ is symmetric, then all
its eigenvalues are real. It also has $n$ eigenvectors that are all at right
angles to each other. So it can be written

$$
\mat{A} = \mat{Q}\mat{\Lambda}\mat{Q}\T
$$ (eq:spectral-decomposition)

with $\mat{Q}$ orthogonal ($\mat{Q}\T\mat{Q} = \mat{I}$) and $\mat{\Lambda}$
diagonal, holding the eigenvalues.

This is {{term:diagonalisation}}. The fact that $\mat{Q}$ is orthogonal is what
makes it behave well: $\mat{Q}\inv = \mat{Q}\T$. So the inverse costs nothing to
compute and is numerically stable.

In plain words: a symmetric matrix just stretches space along a set of
perpendicular axes, with no twisting.

A symmetric matrix is **positive semi-definite** if all its eigenvalues are
$\ge 0$. An equivalent test is that $\vec{x}\T\mat{A}\vec{x} \ge 0$ for every
$\vec{x}$. Covariance matrices always pass this test. That is why the variance
along any direction is never negative.

### 5.3 The singular value decomposition

For any matrix $\mat{A} \in \R^{m \times n}$:

$$
\mat{A} = \mat{U}\mat{\Sigma}\mat{V}\T
$$

Here $\mat{U} \in \R^{m \times m}$ is orthogonal, $\mat{V} \in \R^{n \times n}$
is orthogonal, and $\mat{\Sigma} \in \R^{m \times n}$ is diagonal with
$\sigma_1 \ge \sigma_2 \ge \cdots \ge 0$.

The columns of $\mat{U}$ are the **left singular vectors**. The columns of
$\mat{V}$ are the **right singular vectors**. They link directly to
eigenvalues:

$$
\mat{A}\T\mat{A} = \mat{V}\mat{\Sigma}\T\mat{\Sigma}\mat{V}\T,
\qquad
\mat{A}\mat{A}\T = \mat{U}\mat{\Sigma}\mat{\Sigma}\T\mat{U}\T
$$ (eq:svd-eigen-relation)

So $\mat{V}$ holds the eigenvectors of $\mat{A}\T\mat{A}$, and $\mat{U}$ holds
those of $\mat{A}\mat{A}\T$. The singular values are the square roots of the
nonzero eigenvalues that both share. Both $\mat{A}\T\mat{A}$ and
$\mat{A}\mat{A}\T$ are symmetric and positive semi-definite. So the spectral
theorem applies to each one. That is, in outline, why the SVD always exists.

Some key facts follow at once:

$$
\rank(\mat{A}) = \#\{i : \sigma_i > 0\}
$$ (eq:rank-from-svd)

$$
\norm{\mat{A}}_2 = \sigma_1, \qquad
\norm{\mat{A}}_F = \sqrt{\textstyle\sum_i \sigma_i^{2}}
$$ (eq:norms-from-svd)

{{eq:rank-from-svd}} is the definition of rank that works on a real computer:
count the singular values that are not tiny. Testing for exact zero does not
work reliably in floating point, because rounding leaves small leftovers.

### 5.4 Low-rank approximation and Eckart-Young

Write the SVD as a sum of rank-1 pieces:

$$
\mat{A} = \sum_{i=1}^{r} \sigma_i\,\vec{u}_i\vec{v}_i\T
$$ (eq:svd-outer-sum)

Each term is a rank-1 matrix scaled by its singular value. The terms are sorted
by importance. Stopping after $k$ terms gives

$$
\mat{A}_k = \sum_{i=1}^{k} \sigma_i\,\vec{u}_i\vec{v}_i\T
$$ (eq:truncated-svd)

**Eckart-Young theorem.** $\mat{A}_k$ makes $\norm{\mat{A} - \mat{B}}$ as small
as possible over all matrices $\mat{B}$ of rank at most $k$. This holds for the
Frobenius and spectral norms at the same time, with errors

$$
\norm{\mat{A} - \mat{A}_k}_2 = \sigma_{k+1},
\qquad
\norm{\mat{A} - \mat{A}_k}_F = \sqrt{\textstyle\sum_{i>k}\sigma_i^{2}}
$$ (eq:eckart-young-error)

This is a strong statement, and it is worth being clear about how strong. Look
at *all* rank-$k$ matrices, including any made by a very clever algorithm. None
of them comes closer to $\mat{A}$ than the truncated SVD. And
{{eq:eckart-young-error}} tells you the error in advance. You read it off the
singular values you already computed, before you decide where to cut.

In plain words: you know exactly how much you lose before you throw anything
away.

### 5.5 Condition number

The {{term:condition-number}} of a matrix is

$$
\kappa(\mat{A}) = \frac{\sigma_{\max}}{\sigma_{\min}}
$$ (eq:condition-number)

It measures how unevenly the matrix distorts space. $\kappa = 1$ means the same
scaling in every direction. A large $\kappa$ means the matrix stretches hugely
in one direction and hardly at all in another.

In practice it tells you how much errors get magnified. When solving
$\mat{A}\vec{x} =
\vec{b}$, a relative error $\epsilon$ in $\vec{b}$ can turn into a relative
error of up to $\kappa(\mat{A})\epsilon$ in $\vec{x}$. Say $\kappa = 10^{8}$,
and your double-precision inputs are accurate to about $10^{-16}$. Then you can
lose half your significant digits. In plain words: of the roughly 16 reliable
digits you started with, only about 8 survive.

An ill-conditioned problem (one with a large condition number) is hard *by its
nature*. No algorithm fixes it, because the difficulty belongs to the problem,
not to the method. {{ch:math-optimization}} shows what this means for
optimisation. Gradient descent on a badly conditioned objective zigzags, and
the number of steps it needs grows with $\kappa$.

## 6. Mathematical Foundation

### 6.1 Eigenvalues of a $2 \times 2$ matrix, by hand

Take

$$
\mat{A} = \begin{bmatrix} 4 & 1 \\ 2 & 3 \end{bmatrix}
$$ (eq:eigen-example)

Form $\mat{A} - \lambda\mat{I}$ and set its determinant to zero:

$$
\det\begin{bmatrix} 4-\lambda & 1 \\ 2 & 3-\lambda \end{bmatrix}
  = (4-\lambda)(3-\lambda) - (1)(2) = 0
$$

Multiply out: $12 - 7\lambda + \lambda^{2} - 2 = \lambda^{2} - 7\lambda + 10 = 0$.
This factors as $(\lambda - 5)(\lambda - 2) = 0$. So $\lambda_1 = 5$ and
$\lambda_2 = 2$.

For $\lambda_1 = 5$, solve $(\mat{A} - 5\mat{I})\vec{v} = \vec{0}$:

$$
\begin{bmatrix} -1 & 1 \\ 2 & -2 \end{bmatrix}\begin{bmatrix} v_1 \\ v_2\end{bmatrix} = \begin{bmatrix} 0 \\ 0 \end{bmatrix}
$$

Both rows give $v_1 = v_2$. So $\vec{v}_1 = [1, 1]\T$ (up to scale). Check:
$\mat{A}[1,1]\T = [5, 5]\T = 5[1,1]\T$. Correct.

For $\lambda_2 = 2$, solve $(\mat{A} - 2\mat{I})\vec{v} = \vec{0}$:

$$
\begin{bmatrix} 2 & 1 \\ 2 & 1 \end{bmatrix}\vec{v} = \vec{0}
$$

This gives $2v_1 + v_2 = 0$, so $\vec{v}_2 = [1, -2]\T$. Check:
$\mat{A}[1,-2]\T = [2, -4]\T = 2[1,-2]\T$. Correct.

Here are two useful checks that work for any square matrix. The eigenvalues add
up to the trace, the sum of the diagonal ($5 + 2 = 7 = 4 + 3$ ✓). They
multiply to the determinant ($5 \times 2 = 10 = 4(3) - 1(2)$ ✓). Use these to
catch arithmetic slips.

Notice that these eigenvectors are *not* orthogonal:
$[1,1]\T \cdot [1,-2]\T =
-1 \neq 0$ — because $\mat{A}$ is not symmetric. When the matrix *is*
symmetric, the spectral theorem promises you orthogonal eigenvectors.

### 6.2 A worked SVD

Take the rank-1 matrix

$$
\mat{B} = \begin{bmatrix} 3 & 0 \\ 4 & 0 \end{bmatrix}
$$ (eq:svd-example)

Compute $\mat{B}\T\mat{B} = \begin{bmatrix} 25 & 0 \\ 0 & 0\end{bmatrix}$. Its
eigenvalues are 25 and 0. The singular values are their square roots:
$\sigma_1 = 5$, $\sigma_2 = 0$.

One nonzero singular value means rank 1. That matches what you see: the second
column is zero, so the map sends all of $\R^{2}$ onto a single line.

The right singular vectors are the eigenvectors of $\mat{B}\T\mat{B}$, namely
$[1,0]\T$ and $[0,1]\T$. The first left singular vector is
$\vec{u}_1 = \mat{B}\vec{v}_1/\sigma_1 = [3,4]\T/5 = [0.6, 0.8]\T$.

So here is what $\mat{B}$ does. It takes every point and projects it onto the
horizontal axis. It scales by 5. Then it rotates onto the direction
$[0.6, 0.8]\T$. The condition number is $5/0 = \infty$. The matrix is singular,
as you would expect: it squashes a whole direction to nothing.

### 6.3 Why the truncated SVD is optimal, in outline

A full proof of Eckart-Young is longer than this chapter can hold. But the
shape of the argument is worth seeing.

Orthogonal matrices keep both the Frobenius and spectral norms the same. So
multiplying by $\mat{U}\T$ on the left and $\mat{V}$ on the right changes
nothing about the size of an error. That turns the problem into a simpler one:
approximate the *diagonal* matrix $\mat{\Sigma}$ by a rank-$k$ matrix.

For a diagonal matrix, the best rank-$k$ approximation is clearly this: keep
the $k$ largest diagonal entries and set the rest to zero. Any other choice
throws away a larger entry and keeps a smaller one, which makes the error
bigger. Rotating back gives {{eq:truncated-svd}}.

The real substance is the first step: you can rotate the problem into a frame
where the answer is obvious. That is what the SVD gives you. It is why the SVD
turns up whenever you need to prove that some low-rank answer is the best.

### 6.4 Singular value spectra tell you about your data

The list of singular values is called the **spectrum**. It is a useful
diagnostic on its own.

**Fast decay** (the values drop quickly) means the data really is
low-dimensional and compresses well. Say a ratings matrix has a spectrum that
drops sharply after 50 values. That tells you there are about 50 meaningful
latent factors.

**Slow decay** means the data really does use all its dimensions. Cutting it
short will cost you.

**A sharp cliff** is a large gap between $\sigma_k$ and $\sigma_{k+1}$. It is
the clearest signal you can get that the true number of dimensions is $k$.
Where there is no cliff, choosing $k$ is a judgement call. You usually make it
by fixing a target share of the "energy" you want to keep:

$$
\text{energy retained} = \frac{\sum_{i \le k}\sigma_i^{2}}{\sum_i \sigma_i^{2}}
$$ (eq:energy-retained)

The squares appear because the Frobenius norm is a root-sum-square. So squared
singular values are the quantities that add up meaningfully. Choosing $k$ to
keep 95% or 99% of the energy is the standard habit in PCA ({{ch:ml-pca}}).

## 7. Implementation

```python {tier=A name=eigen-and-svd}
"""Eigenvalues, the spectral theorem, the SVD, and Eckart-Young optimality.

The optimality claim is tested against random rank-k competitors rather than
taken on trust.
"""
import numpy as np

# --- eigenvalues by hand vs numerically (section 6.1) -----------------------
A = np.array([[4.0, 1.0],
              [2.0, 3.0]])
vals, vecs = np.linalg.eig(A)
order = np.argsort(-vals)
vals, vecs = vals[order], vecs[:, order]
print("eigenvalues :", np.round(vals, 6), " (hand-computed: 5 and 2)")
print("trace check :", np.trace(A), "==", vals.sum().real)
print("det check   :", round(np.linalg.det(A), 6), "==", round(np.prod(vals).real, 6))

for i in range(2):
    v = vecs[:, i]
    print(f"  A v{i} == lambda{i} v{i}: "
          f"{np.allclose(A @ v, vals[i] * v)}   v{i} = {np.round(v, 4)}")

print(f"eigenvectors orthogonal? {abs(vecs[:,0] @ vecs[:,1]) < 1e-9} "
      f"(A is not symmetric, so no reason they should be)")

# --- the spectral theorem: symmetry buys orthogonality ----------------------
rng = np.random.default_rng(0)
M = rng.normal(size=(5, 5))
S = M + M.T                                  # any M + M^T is symmetric
w, Q = np.linalg.eigh(S)                     # eigh: for symmetric matrices
print(f"\nsymmetric matrix: eigenvalues all real? {np.isrealobj(w)}")
print(f"eigenvectors orthonormal? {np.allclose(Q.T @ Q, np.eye(5))}")
assert np.allclose(Q @ np.diag(w) @ Q.T, S)  # eq. 6.5
print("Q Lambda Q^T reconstructs S exactly (eq. 6.5)")

# Positive semi-definiteness: A^T A always has non-negative eigenvalues.
G = M.T @ M
print(f"eigenvalues of M^T M all >= 0? {np.all(np.linalg.eigvalsh(G) > -1e-10)}")

# --- eq. 6.6: the SVD of a non-square, rank-deficient matrix ----------------
B = np.array([[3.0, 0.0],
              [4.0, 0.0]])
U, s, Vt = np.linalg.svd(B)
print(f"\nsingular values of B: {np.round(s, 6)}  (hand-computed: 5 and 0)")
print(f"rank from SVD: {np.sum(s > 1e-10)}  | numpy rank: {np.linalg.matrix_rank(B)}")
print(f"u_1 = {np.round(U[:, 0], 4)}  (hand-computed [0.6, 0.8], up to sign)")
assert np.allclose(U @ np.diag(s) @ Vt, B)

# --- eq. 6.9: norms come straight from the singular values ------------------
C = rng.normal(size=(7, 4))
sc = np.linalg.svd(C, compute_uv=False)
print(f"\nspectral norm : {np.linalg.norm(C, 2):.6f} == sigma_1 = {sc[0]:.6f}")
print(f"frobenius norm: {np.linalg.norm(C, 'fro'):.6f} == "
      f"sqrt(sum sigma^2) = {np.sqrt((sc**2).sum()):.6f}")
print(f"condition number: {np.linalg.cond(C):.4f} == "
      f"sigma_max/sigma_min = {sc[0]/sc[-1]:.4f}")

# --- Eckart-Young, tested against random competitors ------------------------
# Build a matrix that is genuinely low-rank plus noise.
m, n, true_rank = 60, 40, 6
L = rng.normal(size=(m, true_rank)) @ rng.normal(size=(true_rank, n))
A2 = L + 0.15 * rng.normal(size=(m, n))

U2, s2, Vt2 = np.linalg.svd(A2, full_matrices=False)

print(f"\n{'k':>3} {'SVD error':>12} {'predicted':>12} {'best random':>13} "
      f"{'energy':>8}")
for k in (1, 3, 6, 10, 20):
    Ak = (U2[:, :k] * s2[:k]) @ Vt2[:k]
    err = np.linalg.norm(A2 - Ak, "fro")
    predicted = np.sqrt((s2[k:] ** 2).sum())        # eq. 6.12

    # 200 random rank-k competitors, each least-squares fitted to give them the
    # best possible chance.
    best_random = np.inf
    for _ in range(200):
        R = rng.normal(size=(m, k))
        coef, *_ = np.linalg.lstsq(R, A2, rcond=None)
        best_random = min(best_random, np.linalg.norm(A2 - R @ coef, "fro"))

    energy = (s2[:k] ** 2).sum() / (s2 ** 2).sum()
    print(f"{k:>3} {err:>12.5f} {predicted:>12.5f} {best_random:>13.5f} "
          f"{energy:>7.1%}")
    assert np.isclose(err, predicted)
    assert err <= best_random + 1e-9      # no competitor ever beats the SVD

print("\nThe SVD error matches eq. 6.12 exactly, and no random rank-k")
print("competitor ever beats it — Eckart-Young, demonstrated.")

# --- the spectrum reveals the intrinsic dimension ---------------------------
print(f"\nsingular values of a rank-{true_rank} matrix plus noise:")
print(" ", np.round(s2[:12], 3))
gaps = s2[:-1] / s2[1:]
print(f"largest consecutive ratio at index {int(np.argmax(gaps[:15])) + 1} "
      f"(ratio {gaps[:15].max():.2f}) — the cliff marks the true rank")

# --- compression arithmetic --------------------------------------------------
print(f"\nstoring a {m}x{n} matrix:")
print(f"  full            : {m*n:,} numbers")
for k in (3, 6, 10):
    print(f"  rank-{k:<2} truncation: {k*(m+n+1):,} numbers "
          f"({k*(m+n+1)/(m*n):.0%} of full), "
          f"error {np.sqrt((s2[k:]**2).sum())/np.linalg.norm(A2,'fro'):.1%}")
```

## 8. Practical Example

Low-rank approximation is how a recommender system works. The arithmetic is
small enough to see in full.

```python {tier=A name=low-rank-recommender}
"""A ratings matrix, factorised. This is the SVD doing the job that
recommender systems, PCA, and LoRA all ask of it.
"""
import numpy as np

rng = np.random.default_rng(11)

# 300 users, 120 items, but only 4 latent taste factors generate the ratings.
n_users, n_items, n_factors = 300, 120, 4
user_taste = rng.normal(size=(n_users, n_factors))
item_profile = rng.normal(size=(n_factors, n_items))
ratings = user_taste @ item_profile + 0.4 * rng.normal(size=(n_users, n_items))

U, s, Vt = np.linalg.svd(ratings, full_matrices=False)

print("top 10 singular values:")
print(" ", np.round(s[:10], 2))
print(f"\nratio sigma_4 / sigma_5 = {s[3]/s[4]:.2f}  <- the cliff at the true "
      f"number of factors")

energy = np.cumsum(s ** 2) / np.sum(s ** 2)
for k in (1, 2, 3, 4, 5, 10):
    print(f"  rank {k:>2}: {energy[k-1]:6.1%} of energy retained")

# Reconstruct with the true number of factors and compare to the CLEAN signal,
# not to the noisy observations — the point is that truncation removes noise.
k = 4
approx = (U[:, :k] * s[:k]) @ Vt[:k]
clean = user_taste @ item_profile

err_vs_noisy = np.linalg.norm(ratings - approx, "fro") / np.linalg.norm(ratings, "fro")
err_vs_clean = np.linalg.norm(clean - approx, "fro") / np.linalg.norm(clean, "fro")
err_noisy_vs_clean = np.linalg.norm(ratings - clean, "fro") / np.linalg.norm(clean, "fro")

print(f"\nrank-{k} reconstruction:")
print(f"  distance from the noisy observations : {err_vs_noisy:.1%}")
print(f"  distance from the clean signal       : {err_vs_clean:.1%}")
print(f"  distance of raw data from the signal : {err_noisy_vs_clean:.1%}")
print("\nThe approximation is CLOSER to the truth than the raw data is:")
print("discarding the small singular values discarded mostly noise.")

print(f"\nstorage: {n_users*n_items:,} numbers -> "
      f"{k*(n_users+n_items+1):,} ({k*(n_users+n_items+1)/(n_users*n_items):.1%})")
```

That last result is the one to remember. The rank-4 reconstruction is *closer
to the true underlying signal than the observed data is*. Cutting the SVD short
removed more noise than signal. This is how denoising by PCA works. It is also
the honest reason LoRA makes sense. If the thing you are trying to estimate
really is low-rank, then forcing your estimate to be low-rank is not a
compromise. It is an improvement.

In plain words: when a blurry pattern is hidden under random noise, keeping
only the strongest directions throws away mostly noise.

> RESEARCH NOTE: The LoRA idea ({{ch:ft-lora}}) is that the *change to the
> weights* during fine-tuning has a low true rank, even though the weights
> themselves do not. That is a claim based on experiment, about how fine-tuning
> changes models. It is not a mathematical certainty. It holds well when you
> adapt a model to a narrow task. It holds less well when a model must learn
> truly new skills. {{maturity:ESTABLISHED}} for the technique; the claim
> underneath it about true dimension is {{maturity:EMERGING}}.

## 9. Common Mistakes

**Computing eigenvalues through the characteristic polynomial in code.** This
is numerically unstable. Use `np.linalg.eig`, or `np.linalg.eigh` for symmetric
matrices. The second one is both faster and more accurate, and it guarantees
real eigenvalues.

**Expecting real eigenvalues from a non-symmetric matrix.** Rotations have
complex ones. If your code assumes real values, check for symmetry first.

**Using `eig` where `eigh` applies.** For a symmetric matrix, `eig` may return
eigenvalues in any order, with tiny imaginary parts left over from rounding.
`eigh` returns them sorted and real.

**Treating rank as an exact whole-number test.** In floating point, "zero"
singular values come out around $10^{-16}$ times the largest one. Use a
tolerance (a cut-off for "small enough to count as zero"). Look at the actual
spectrum rather than trusting a single number.

**Forgetting that singular vectors can flip sign.** You can negate both
$\vec{u}_i$ and
$\vec{v}_i$ without changing $\mat{A}$. Two correct SVD programs can disagree on
signs. Any comparison must allow for that.

**Assuming the SVD needs a square matrix.** It does not. That is its main
advantage over diagonalisation.

**Choosing $k$ by gut feeling rather than by the spectrum.** Plot the singular
values. If there is a cliff, use it. If there is not, pick an energy target and
say so.

**Ignoring the condition number until something breaks.** A large $\kappa$
means your problem is sensitive by nature. Check it before you blame the
solver.

## 10. Connection to Previous Chapters

{{ch:math-matrices}} set up matrices as transformations and defined rank and
invertibility. This chapter explains what rank means in terms of singular
values, and gives the reliable way to measure it on a computer.
{{ch:math-norms}} defined the spectral and Frobenius norms. Now
{{eq:norms-from-svd}} expresses both of them using singular values.
{{ch:math-vectors}} supplied orthogonality, which is what makes
$\mat{U}$ and $\mat{V}$ behave well.

Looking ahead: {{ch:math-covariance}} builds the covariance matrix. Its
eigenvectors are the main directions in which data varies.
{{ch:math-optimization}} uses the condition number to explain why gradient
descent zigzags. It also uses the Hessian's eigenvalues to sort stationary
points into minima, maxima and saddles.

Beyond Part I: {{ch:ml-pca}} is the SVD of centred data.
{{ch:ds-recsys}} is {{sec:8-practical-example}} at full scale.
{{ch:ft-lora}} forces a weight update to be low rank.
{{ch:dl-initialization}} uses the spectrum to stop signals exploding or
vanishing. And {{ch:tf-multi-head}} makes use of the rank limit created when
each attention head has dimension $d_k < d_{\text{model}}$.

## 11. Exercises

**Beginner**

1. Check that $[1, 0]\T$ is an eigenvector of
   $\begin{bmatrix}2&0\\0&3\end{bmatrix}$. Give its eigenvalue.
2. Find the eigenvalues of $\begin{bmatrix}5&0\\0&-2\end{bmatrix}$ just by
   looking at it.
3. A matrix has singular values $[10, 3, 0.1]$. Give its rank, spectral norm,
   Frobenius norm and condition number.
4. What is the condition number of the identity matrix? Of a singular matrix?
5. A $100 \times 50$ matrix is cut down to rank 5. How many numbers do you
   store? Give it as a fraction of the original.

**Intermediate**

6. Compute the eigenvalues and eigenvectors of
   $\begin{bmatrix}3&1\\1&3\end{bmatrix}$ by hand. Check that they are
   orthogonal. Say why you should have expected that.
7. Check the trace and determinant tests of {{sec:6-mathematical-foundation}}
   on {{eq:eigen-example}}.
8. Explain with a picture why a rotation matrix has no real eigenvectors.
9. Given singular values $[8, 6, 2, 1, 0.5]$, compute the energy kept at
   $k = 2$ and $k = 3$. Compute the Frobenius error at each.
10. Why is the SVD defined for every matrix, while diagonalisation is not?

**Advanced**

11. Prove that the eigenvalues of a symmetric real matrix are real.
12. Prove that eigenvectors of a symmetric matrix with different eigenvalues
    are orthogonal.
13. Derive {{eq:svd-eigen-relation}} from {{eq:svd}}. Use it to show
    $\sigma_i = \sqrt{\lambda_i(\mat{A}\T\mat{A})}$.
14. Show that $\norm{\mat{A}}_F^{2} = \sum_i \sigma_i^{2}$. Use the fact that
    orthogonal matrices keep the Frobenius norm the same.
15. Prove that for a symmetric positive definite $\mat{A}$, the singular values
    equal the eigenvalues. What happens when $\mat{A}$ is symmetric but
    indefinite (has both positive and negative eigenvalues)?

**Implementation**

16. Implement the power iteration method for the dominant eigenvector: apply
    $\mat{A}$ over and over, and rescale to length one each time. Compare your
    answer with `np.linalg.eig`. Find out how the speed of convergence depends
    on $\sigma_1/\sigma_2$.
17. Compress a grayscale image with a truncated SVD at several values of $k$.
    Plot reconstruction error and storage against $k$. Find the knee (the point
    where extra storage stops buying much accuracy).
18. Repeat the Eckart-Young test in {{sec:7-implementation}}, but replace the
    random competitors with a rank-$k$ matrix found by gradient descent.
    Confirm it still cannot beat the SVD.
19. Build matrices with condition numbers from $10^{1}$ to $10^{12}$. For each,
    solve $\mat{A}\vec{x} = \vec{b}$ where you know the true solution. Plot the
    accuracy you get against $\kappa$. Confirm that the loss of digits grows as
    predicted.

**Reasoning**

20. A colleague says their embedding matrix has a slowly shrinking spectrum
    with no cliff. What does that tell you about compressing it? What would you
    advise?
21. LoRA assumes the fine-tuning update is low-rank. Describe a fine-tuning
    task where you would expect this to hold well. Describe one where you
    would expect it to fail. Justify both.

## 12. Chapter Summary

An eigenvector is a direction that a matrix does not turn, only scales. Its
eigenvalue is the scale factor. Eigenvectors matter because they make repeated
application simple: $\mat{A}^{k}\vec{v} = \lambda^{k}\vec{v}$. That is why
eigenvalues decide whether gradients explode or vanish as they pass through
many layers.

The spectral theorem says symmetric matrices have real eigenvalues and a full
set of orthogonal eigenvectors. So they diagonalise as
$\mat{Q}\mat{\Lambda}\mat{Q}\T$ with $\mat{Q}$ orthogonal. Covariance matrices
and Hessians are symmetric, so this case covers most of what the book needs.

The singular value decomposition writes *every* matrix as
$\mat{U}\mat{\Sigma}\mat{V}\T$: rotate, scale along the axes, rotate. Unlike
diagonalisation, it always exists. Its singular values give you the rank, the
spectral norm, the Frobenius norm and the condition number directly.

Cutting the SVD down to the top $k$ singular values gives the best possible
rank-$k$ approximation, in both the Frobenius and spectral norms. That is the
Eckart-Young theorem. You also know the error in advance, from the singular
values you throw away. When data is truly low-rank plus noise, the cut-down
version can be closer to the real signal than the observed data is.

The condition number $\sigma_{\max}/\sigma_{\min}$ measures how unevenly a
matrix distorts space. It limits how much the matrix can magnify errors. A
badly conditioned problem is hard by nature, and no algorithm repairs it.

PCA, low-rank recommender factorisation, embedding compression and LoRA are all
the same operation applied to different matrices. That shared idea is the
reason this chapter earns its place in a book about modern AI, and not just in
a linear algebra course.
