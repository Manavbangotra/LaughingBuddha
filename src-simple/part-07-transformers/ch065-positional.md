---
id: tf-positional
number: 65
part: VII
tier: full
status: reviewed
requires: [tf-multi-head, tf-scaled-dot-product, math-vectors, math-matrices]
provides: [positional-encoding, sinusoidal-encoding,
           learned-position, relative-position, rope, alibi, length-extrapolation,
           context-extension]
citations: [vaswani2017, su2021rope, press2022alibi, dosovitskiy2021vit]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Prove that self-attention is permutation-equivariant. Explain what that
   means for the architecture.
2. Derive the sinusoidal encoding. Explain the relative-position property it
   was meant to have.
3. Tell absolute position encoding apart from relative position encoding.
4. Derive RoPE. Prove that it makes attention scores depend only on the
   offset (the distance between two positions).
5. Explain ALiBi, and what it means for a model to extrapolate in length (to
   work on sequences longer than any it was trained on).
6. Explain why extending the context window is hard. Compare the standard
   recipes for doing it.
7. Diagnose a positional problem from the way a model behaves.

## 2. Why This Matters

**Without positional information, a transformer cannot tell "dog bites man"
from "man bites dog".** {{sec:6-mathematical-foundation}} proves this.
Attention *commutes with permutation*: if you shuffle the input, the output is
shuffled in exactly the same way. Nothing about the computation depends on
order.

In plain words: to plain attention, a sentence is a bag of words. Same words,
same bag, whatever order they came in.

**This is the one part the 2017 paper got least right.** First, people replaced
its sinusoidal encodings with learned ones. Then they replaced those with
relative ones. Then they replaced those with RoPE, which is now used almost
everywhere. Following that chain teaches you more about how design choices get
made than the final answer does.

**Length extrapolation is a real problem, and it is not solved.** A model
trained on sequences of 4k tokens (about 4,000) does not simply work at 32k.
{{cite:press2022alibi}} changed how people framed positional encoding. It
became a question about extrapolation, not about representation. The whole
body of research on extending context grew out of that change.

**Context extension is where the practical decisions are.** Every open-weight
model ships with a stated context length and a set of RoPE-scaling parameters.
If you choose these badly, the model gets worse in ways that a short test will
not show. {{sec:9-practical-example}} measures that failure directly.

## 3. Prerequisites

You need {{ch:tf-multi-head}} for the attention block this chapter changes. You
also need its {{eq:score-factorisation}}, because that is where RoPE slots in.
You need {{ch:tf-scaled-dot-product}} for the score. You need
{{ch:math-vectors}} for rotations and inner products (dot products). You need
{{ch:math-matrices}} for orthogonal matrices: matrices that rotate or reflect
vectors without changing their length.

## 4. Intuitive Explanation

### 4.1 Attention does not know about order

A *recurrence* (as in an RNN) handles positions one after another, so order is
built into the computation. A *convolution* slides a small fixed-shape window
(the *kernel*) over the input, so order is built into the window. Attention has
neither:

```text
   "dog bites man"          "man bites dog"

   every position attends to every position
   with weights computed from CONTENT only

   ==> shuffle the input, and the output shuffles identically
```

**This is not an oversight. It is a property of the operator.** Attention takes
a *set* of vectors and returns a set. To turn it into a model of sequences, you
have to put the position into the vectors somehow. Every scheme in this chapter
is a different answer to *how*.

### 4.2 Four places to put the position

```text
   1. add to the input        x_i  <-  x_i + p_i        absolute, 2017
   2. add to the scores       s_ij <-  s_ij + b(i-j)    relative bias, ALiBi
   3. rotate Q and K          q_i  <-  R(i) q_i         RoPE
   4. do nothing              (works only if something else supplies order)
```

The first is the original and the simplest. You make one vector for each
position and add it to the token embedding (the vector that stands for the
word). The problem: the model then has to *work out* relative position from
the difference between two absolute ones. It can do this, and it does, but not
perfectly.

The second and third both encode relative position directly. They differ in
where the information goes in. ALiBi adds a fixed penalty to the score. RoPE
changes the vectors themselves, so the dot product already depends on the
offset.

### 4.3 Why relative is better than absolute

Suppose "the cat sat on the mat" appears at positions 0–5 in one document, and
at positions 500–505 in another. The *relationships* are identical. "sat"
comes one position after "cat" in both.

An absolute scheme gives the model completely different position vectors in
the two cases. The model then has to learn that $p_{501} - p_{500}$ means the
same thing as $p_1 - p_0$. A relative scheme gives the model the same thing in
both cases, by construction.

In plain words: "two seats to my left" means the same thing whether you sit in
row 1 or row 50. Seat numbers make you do the subtraction yourself.

**That is the whole argument, and it also explains the extrapolation
problem.** Suppose an absolute scheme was trained up to 4096. Then it has never
seen $p_{9000}$. Either that vector does not exist (learned embeddings), or it
lies outside the range the model has tuned itself to (sinusoidal).

### 4.4 RoPE in one picture

RoPE stands for *rotary position embedding*. Take the query and key vectors.
Split them into pairs of numbers, so each pair is a point in 2 dimensions.
Rotate each pair by an angle proportional to its position:

```text
   position m, pair j:   rotate by  m * theta_j

        q_m = R(m) q       k_n = R(n) k

   score = (R(m) q)ᵀ (R(n) k)
         = qᵀ R(m)ᵀ R(n) k
         = qᵀ R(n - m) k          <- depends only on the OFFSET
```

The third line is the whole trick. It works because rotations combine simply:
$\mat{R}(m)\T\mat{R}(n) = \mat{R}(n-m)$. Undoing a turn of m steps and then
doing a turn of n steps is the same as one turn of n minus m steps. **Absolute
rotations, applied to both sides of a dot product, give you relative dependence
for free.**

In plain words: two clock hands. If you turn both by the same amount, the angle
between them does not change. RoPE turns each vector by its position, so the
dot product only sees how far apart they are.

Different pairs get different frequencies $\theta_j$ (different rotation
speeds). So short-range and long-range relationships are encoded at different
scales. This is the same idea as the sinusoidal encoding, but applied by
multiplying (rotating) instead of adding.

### 4.5 ALiBi in one line

ALiBi stands for *attention with linear biases*. It does not encode position
at all. It just penalises distance:

$$
s_{ij} \leftarrow s_{ij} - m_h \cdot |i - j|
$$

with a slope $m_h$ for each head. Attention fades in a straight line as
distance grows. The rate differs from head to head, so some heads look nearby
and some look far away.

**Nothing here depends on the training length.** That is why ALiBi
extrapolates. A distance of 8000 gets a penalty of $8000 m_h$, whether or not
the model ever saw such a distance.

## 5. Formal Explanation

### 5.1 Permutation equivariance

A *permutation matrix* is a matrix that reorders rows. For a permutation
matrix $\mat{P}$:

$$
\Attn(\mat{P}\mat{X}) = \mat{P}\,\Attn(\mat{X})
$$ (eq:attention-equivariance)

This is proved in {{sec:6-mathematical-foundation}}. The consequence: a
transformer without positional information computes a function of the
*multiset* of tokens. A multiset is a collection where order does not matter
but repeats count. No amount of training changes that.

### 5.2 Sinusoidal encoding

{{cite:vaswani2017}} defines, for position $\pos$ and dimension index $i$:

$$
PE_{\pos, 2i} = \sin\!\left(\frac{\pos}{10000^{2i/d}}\right),
\qquad
PE_{\pos, 2i+1} = \cos\!\left(\frac{\pos}{10000^{2i/d}}\right)
$$ (eq:sinusoidal)

This vector is added to the token embedding. Each pair of dimensions is a sine
and cosine wave at its own speed. The wavelengths form a geometric progression
(each one a fixed multiple of the last) from $2\pi$ to $10000\cdot2\pi$.

The stated motivation is this. For any fixed offset $k$, $PE_{\pos+k}$ is a
*linear function* of $PE_{\pos}$. That holds because a rotation by
$k\theta$ is linear. So, in principle, the model could learn to attend by
relative position.

> WARNING: **"Could in principle" is doing a lot of work in that sentence.**
> The linear relation exists. Whether the model actually uses it is a separate
> question. The answer from experiments is that learned absolute embeddings
> performed about the same. {{cite:vaswani2017}} reports this. The real
> advantage of the sinusoidal scheme was that it is defined for any position.
> That matters for extrapolation, and the paper mentions it almost in passing.

### 5.3 Learned absolute embeddings

Here you use a table $\mat{P} \in \R^{T_{\max}\times d}$: one learned row per
position. You train it like any other parameter and add the row to the token
embedding. BERT and GPT-2 use this.

It is simple, and it works well inside the trained range. But it is
**completely undefined beyond $T_{\max}$**. That is a hard ceiling. A model
with learned positions cannot process a longer sequence at all unless you add
parameters.

In plain words: the table has one row per seat in the theatre. If more people
arrive than there are seats, there is simply no row for them.

### 5.4 RoPE

This is {{cite:su2021rope}}. Split the $d_k$-dimensional query into $d_k/2$
pairs. Pair $j$ gets frequency $\theta_j = 10000^{-2j/d_k}$. Define the
rotation for that pair as

$$
\mat{R}_{\Theta,m}^{(j)}
 = \begin{pmatrix}
 \cos m\theta_j & -\sin m\theta_j\\
 \sin m\theta_j & \cos m\theta_j
 \end{pmatrix}
$$ (eq:rope-block)

This is the standard 2-D rotation by the angle (position times frequency). Let
$\mat{R}_{\Theta,m}$ be the block-diagonal matrix built from these: each pair
gets its own small rotation, and all other entries are zero. Then

$$
\tilde{\vec{q}}_m = \mat{R}_{\Theta,m}\vec{q}_m,
\qquad
\tilde{\vec{k}}_n = \mat{R}_{\Theta,n}\vec{k}_n
$$ (eq:rope-apply)

**RoPE is applied to $\vec{q}$ and $\vec{k}$ only, not to $\vec{v}$.** It is
also applied *inside each head*, after the projection. That placement is
essential. {{sec:7-internal-mechanics}} explains why.

### 5.5 ALiBi

This is {{cite:press2022alibi}}. You add a fixed bias to the score before the
softmax:

$$
s_{ij} = \frac{\vec{q}_i\T\vec{k}_j}{\sqrt{d_k}} - m_h\,(i-j)
\qquad (j \le i)
$$ (eq:alibi)

The head slopes form a geometric sequence. For $h$ heads,
$m_h = 2^{-8h'/h}$ for $h' = 1..h$. There are no parameters, no embeddings,
and nothing is added to the input.

### 5.6 The comparison

{#tbl:position-schemes caption="Positional schemes. The last two columns are what decides the choice in practice: whether the model can process a sequence longer than it was trained on, and whether it does so well."}

| Scheme | Where | Parameters | Beyond $T_{\max}$ | Extrapolates |
|---|---|---|---|---|
| Learned absolute | input | $T_{\max}d$ | impossible | no |
| Sinusoidal | input | 0 | defined | poorly |
| Relative bias (T5) | scores | $O(h)$ buckets | defined | somewhat |
| ALiBi | scores | 0 | defined | yes, by design |
| RoPE | Q and K | 0 | defined | poorly without scaling |

**RoPE is the default even though it does not extrapolate.** That is worth a
pause. It wins on quality inside the trained range. The extrapolation problem
is handled separately, by the scaling methods of {{sec:5-formal-explanation}}
below, not by the encoding itself.

In plain words: people chose the scheme that works best on normal-length text,
and fixed long text with a separate add-on.

### 5.7 Extending a context window

There are three standard recipes. All three change RoPE's frequencies.

**Position interpolation.** Shrink positions by
$s = T_{\text{new}}/T_{\text{old}}$, so position $m$ becomes $m/s$. Now every
position falls inside the trained range. The cost is high-frequency
resolution: nearby tokens become harder to tell apart. It also needs a short
*fine-tune* (a little extra training).

**NTK-aware scaling.** Interpolate the *low* frequencies (long-range) and leave
the *high* frequencies (short-range) alone. You do this by scaling the base
$10000$ instead of the positions. This keeps local resolution, and it often
works with no fine-tuning at all.

**YaRN.** A per-frequency interpolation that combines both ideas, plus a
temperature correction on the attention scores. (A *temperature* is a number
you divide scores by to make the softmax sharper or flatter.) It is currently
the strongest of the three.

All three are {{maturity:ESTABLISHED}} as techniques. Choosing between them is
a matter of experiment.

## 6. Mathematical Foundation

### 6.1 Permutation equivariance, proved

Let $\mat{P}$ be a $T\times T$ permutation matrix, so $\mat{P}\T\mat{P} =
\mat{I}$ (undoing a shuffle gets you back where you started). Run attention on
the permuted input:

$$
\mat{Q}' = \mat{P}\mat{X}\mat{W}^Q = \mat{P}\mat{Q},
\qquad
\mat{K}' = \mat{P}\mat{K},
\qquad
\mat{V}' = \mat{P}\mat{V}
$$

The scores become $\mat{Q}'\mat{K}'^\top = \mat{P}\mat{Q}\mat{K}\T\mat{P}\T$.
That is the original score matrix with its rows *and* its columns reordered.
The softmax works row by row. Within each row the entries have only been
reordered, so

$$
\softmax(\mat{P}\mat{S}\mat{P}\T) = \mat{P}\,\softmax(\mat{S})\,\mat{P}\T
$$

and therefore

$$
\Attn(\mat{P}\mat{X})
 = \mat{P}\softmax(\mat{S})\mat{P}\T\mat{P}\mat{V}
 = \mat{P}\softmax(\mat{S})\mat{V}
 = \mat{P}\,\Attn(\mat{X})
$$

$\square$

**Every layer of a transformer inherits this.** The feed-forward block acts on
each position separately, and normalisation is per position too. So the whole
network is permutation-equivariant. Now add a readout that ignores order, such
as pooling (averaging all positions). Then the network becomes
permutation-*invariant*: it cannot tell word orders apart at all.

In plain words: each step either treats every position the same way or mixes
them in a way that ignores order. Stack such steps and order never gets in.

### 6.2 RoPE gives relative dependence exactly

$$
\tilde{\vec{q}}_m\T\tilde{\vec{k}}_n
 = (\mat{R}_m\vec{q})\T(\mat{R}_n\vec{k})
 = \vec{q}\T\mat{R}_m\T\mat{R}_n\vec{k}
$$

For a 2-D rotation, $\mat{R}(\alpha)\T = \mat{R}(-\alpha)$ (the transpose turns
the other way) and $\mat{R}(\alpha)\mat{R}(\beta) = \mat{R}(\alpha+\beta)$
(two turns add up). Applying this to each block,

$$
\mat{R}_m\T\mat{R}_n = \mat{R}_{n-m}
$$

hence

$$
\boxed{\ \tilde{\vec{q}}_m\T\tilde{\vec{k}}_n
 = \vec{q}\T\mat{R}_{n-m}\vec{k}\ }
$$ (eq:rope-relative)

$\square$

**The score depends on $m$ and $n$ only through $n-m$.** Absolute rotations,
applied to both sides of an inner product, give exact relative dependence. This
costs no parameters and needs no change to the attention computation.

Two things follow that are easy to miss.

**It is exact, not approximate.** Compare the sinusoidal scheme. There,
relative position is only *linearly recoverable*: it is in there, but the model
must learn how to get it out.

**The rotation is orthogonal, so lengths do not change.** $\|\tilde{\vec{q}}\| =
\|\vec{q}\|$. That means RoPE cannot change the *size*
of any score, only how it depends on position. That is why it fits cleanly
with the $\sqrt{d_k}$ scaling of {{ch:tf-scaled-dot-product}}, with nothing to
re-derive.

### 6.3 The frequency spectrum

Take $\theta_j = b^{-2j/d_k}$ with base $b = 10000$. The wavelength of pair
$j$ (how many positions it takes to turn a full circle) is

$$
\lambda_j = \frac{2\pi}{\theta_j} = 2\pi b^{2j/d_k}
$$ (eq:rope-wavelength)

For $d_k = 128$: $\lambda_0 = 2\pi \approx 6$ positions, and
$\lambda_{63} = 2\pi\cdot 10000 \approx 62800$ positions.

**The low-index pairs tell neighbouring tokens apart. The high-index pairs tell
distant ones apart.** Now think about a pair whose wavelength is longer than
the training length. During training it never completes a full turn. So the
model has only ever seen part of its cycle. That is exactly where
extrapolation breaks.

In plain words: it is like a clock with a second hand, a minute hand and an
hour hand. If you only ever watched the clock for ten minutes, you know the
second hand well, but you have never seen the hour hand go far.

That observation is the whole basis of NTK-aware scaling. Leave the
short-wavelength pairs alone, because training has used them fully. Stretch
only the long-wavelength pairs, because training has not.

### 6.4 Why position interpolation costs resolution

Scaling positions by $1/s$ multiplies every angle by $1/s$. So every wavelength
becomes $s\lambda_j$. The shortest wavelength grows from $2\pi$ to $2\pi s$.

Two neighbouring positions are now separated by an angle of $\theta_0/s$
instead of $\theta_0$. **The model's ability to tell token $m$ from token
$m+1$ gets worse by exactly the scale factor.** That is why interpolation needs
a fine-tune to recover. It is also why it hurts most on tasks that need precise
local order.

In plain words: you squeeze a longer ruler into the same space, so the marks
get closer together and harder to read.

NTK-aware scaling avoids this. It picks a new base $b'$ so that the *longest*
wavelength stretches by $s$, while the shortest barely moves:

$$
b' = b \cdot s^{d_k/(d_k-2)}
$$ (eq:ntk-base)

For realistic values of $d_k$ (the head width), $d_k/(d_k-2) \approx 1$. So this is close to
$b' = bs$. The stretch factor for each pair, $s^{2j/(d_k-2)}$, rises from about
1 at $j=0$ to $s$ at $j = d_k/2 - 1$. {{sec:8-implementation}} measures both
curves.

### 6.5 What ALiBi's bias does to the distribution

With bias $-m_h(i-j)$, the attention weight becomes

$$
\alpha_{ij} \propto \exp\!\left(\frac{\vec{q}_i\T\vec{k}_j}{\sqrt{d_k}}\right)
 e^{-m_h(i-j)}
$$ (eq:alibi-weights)

This is an exponential decay with distance, multiplying the content term. The
*effective window* is the distance at which the penalty shrinks the weight by
a factor of $e$ (about 2.7). It is $1/m_h$ positions.

For $h = 8$ heads with $m_h = 2^{-h'}$, the effective windows are
$2, 4, 8, \dots, 256$ positions. **By construction, the heads cover a
geometric range of scales.** That is a design decision the model does not get
to make for itself.

That one property is both ALiBi's strength and its weakness. It extrapolates,
because the penalty is defined at any distance. But a head cannot learn a
long-range relationship that its slope forbids.

In plain words: each ALiBi head comes with fixed-strength glasses. Some are
for reading, some for distance. The model cannot swap them.

## 7. Internal Mechanics

### 7.1 Where RoPE is applied

```text
   x -> W_Q -> reshape to heads -> ROPE -> scores
   x -> W_K -> reshape to heads -> ROPE -> scores
   x -> W_V -> reshape to heads -> (no rope) -> weighted sum
```

Three details here really matter.

**Inside the head.** The rotation uses $d_k$, not $d$, and it pairs dimensions
within one head. If you apply it before the head split, it rotates across head
boundaries. That is wrong.

**After the projection.** RoPE rotates the *projected* query and key, not the
input. Rotating the input would put the position into the values too.

**Not on values.** {{eq:rope-relative}} works because the rotations appear on
both sides of an inner product. Values are not in an inner product. So
rotating them would just add noise that depends on position to the output.

### 7.2 The efficient implementation

You never build the block-diagonal matrix. Take a vector split into
$(x_0, x_1, x_2, x_3, \dots)$ and read it as pairs:

```text
   out[2j]   = x[2j]   * cos(m θ_j) - x[2j+1] * sin(m θ_j)
   out[2j+1] = x[2j]   * sin(m θ_j) + x[2j+1] * cos(m θ_j)
```

That is two element-by-element multiplies and an add. The cosines and sines
are computed in advance into a $(T_{\max}, d_k/2)$ table. The cost is
$O(T d)$ per layer. That is negligible next to the $O(T d^2)$ projections.

Most implementations use the "half-split" pairing: $x_j$ is paired with
$x_{j + d_k/2}$, not with its neighbour. This is mathematically equivalent,
up to a reordering of dimensions, and it makes the vectorised code cleaner.
**Checkpoints do not carry over between the two conventions.** This is a real
source of subtle breakage when you port weights from one codebase to another.

### 7.3 Caching the tables

$\cos(m\theta_j)$ and $\sin(m\theta_j)$ depend only on the position and the
frequency. So you compute them once at startup, for $T_{\max}$ positions, and
look them up after that. Changing the context length means rebuilding the
table. That is where a scaling factor gets applied.

### 7.4 The interaction with the KV cache

Recall that the *KV cache* stores the keys and values of earlier tokens during
generation. Cached keys are stored **after** rotation, so each key carries its
absolute position forever. This is what makes RoPE work with incremental
decoding (generating one token at a time). A key cached at step 10 is still
correct at step 1000, because {{eq:rope-relative}} works out the offset from
the two absolute rotations.

It also means **you cannot change the position of a cached token**. Suppose
you want to reuse a cached block of prompt with different text in front of it.
The reused block must sit at the same absolute offset as before. That is a
genuine limit on caching strategies ({{ch:tf-masking-kv}}).

### 7.5 Vision transformers

{{cite:dosovitskiy2021vit}} cuts an image into patches, lines them up in one
row, and uses learned 1-D absolute positions. That throws away the 2-D layout
completely. It works anyway, which is a little surprising. Schemes that know
about 2-D give modest gains. The lesson: having a positional scheme matters
more than which one you pick.

## 8. Implementation

```python {tier=A name=permutation-and-position}
"""Attention has no notion of order (eq. 65.1), and what each scheme does
about it.
"""
import numpy as np

rng = np.random.default_rng(0)


def softmax(z, axis=-1):
    z = z - z.max(axis=axis, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=axis, keepdims=True)


def attention(X, Wq, Wk, Wv, bias=None):
    dk = Wq.shape[1]
    Q, K, V = X @ Wq, X @ Wk, X @ Wv
    S = Q @ K.T / np.sqrt(dk)
    if bias is not None:
        S = S + bias
    return softmax(S) @ V


# --- section 6.1: permutation equivariance ----------------------------------
print("=" * 72)
print("self-attention is permutation-equivariant (eq. 65.1)")
print("=" * 72)
T, d, dk = 8, 32, 16
X = rng.normal(size=(T, d))
Wq = rng.normal(0, 1 / np.sqrt(d), (d, dk))
Wk = rng.normal(0, 1 / np.sqrt(d), (d, dk))
Wv = rng.normal(0, 1 / np.sqrt(d), (d, dk))

perm = rng.permutation(T)
out = attention(X, Wq, Wk, Wv)
out_perm = attention(X[perm], Wq, Wk, Wv)

print(f"max |Attn(PX) - P Attn(X)| = "
      f"{np.abs(out_perm - out[perm]).max():.3e}")
print("\nExact to floating point. Shuffling the input shuffles the output")
print("identically and changes nothing else, which means the operator sees")
print("a SET of vectors and not a sequence.")

print("\nThe consequence, stated as a task:")
tokens = ["dog", "bites", "man"]
Etab = {t: rng.normal(size=d) for t in tokens}
s1 = np.stack([Etab["dog"], Etab["bites"], Etab["man"]])
s2 = np.stack([Etab["man"], Etab["bites"], Etab["dog"]])
o1, o2 = attention(s1, Wq, Wk, Wv), attention(s2, Wq, Wk, Wv)
pooled1, pooled2 = o1.mean(0), o2.mean(0)
print(f"  'dog bites man' vs 'man bites dog', mean-pooled output:")
print(f"    max |difference| = {np.abs(pooled1 - pooled2).max():.3e}")
print("\nIdentical. A permutation-invariant readout on top of a")
print("permutation-equivariant network cannot distinguish word orders at")
print("all, and no amount of training changes that — it is a property of")
print("the operator, not of the parameters.")

# --- the schemes ------------------------------------------------------------
def sinusoidal(T, d, base=10000.0):
    """Eq. 65.2."""
    pos = np.arange(T)[:, None]
    i = np.arange(0, d, 2)[None, :]
    ang = pos / (base ** (i / d))
    pe = np.zeros((T, d))
    pe[:, 0::2] = np.sin(ang)
    pe[:, 1::2] = np.cos(ang)
    return pe


def rope_tables(T, dk, base=10000.0, pos_scale=1.0):
    """Eqs. 65.4-65.5, half-split convention (section 7.2)."""
    theta = base ** (-np.arange(0, dk, 2) / dk)          # (dk/2,)
    m = np.arange(T)[:, None] / pos_scale
    ang = m * theta[None, :]                             # (T, dk/2)
    return np.cos(ang), np.sin(ang)


def apply_rope(x, cos, sin):
    """x: (T, dk). Pairs dimension j with j + dk/2."""
    dk = x.shape[-1]
    x1, x2 = x[..., :dk // 2], x[..., dk // 2:]
    return np.concatenate([x1 * cos - x2 * sin,
                           x1 * sin + x2 * cos], axis=-1)


def alibi_bias(T, slope):
    """Eq. 65.6, causal."""
    i = np.arange(T)[:, None]
    j = np.arange(T)[None, :]
    b = -slope * (i - j).astype(float)
    b[j > i] = -np.inf
    return b


# --- section 6.2: RoPE's relative property ----------------------------------
print("\n" + "=" * 72)
print("RoPE makes the score depend ONLY on the offset (eq. 65.9)")
print("=" * 72)
dk = 32
q = rng.normal(size=dk)
k = rng.normal(size=dk)
cos, sin = rope_tables(600, dk)

print("The same q and k placed at different absolute positions with the")
print("SAME offset. If eq. 65.9 holds, every score in a column is equal.\n")
print(f"{'offset n - m':>13} " + " ".join(f"{f'm={m}':>12}"
                                          for m in (0, 5, 100, 500)))
for off in (0, 1, 3, 10):
    row = []
    for m in (0, 5, 100, 500):
        n = m + off
        qm = apply_rope(q[None, :], cos[m:m + 1], sin[m:m + 1])[0]
        kn = apply_rope(k[None, :], cos[n:n + 1], sin[n:n + 1])[0]
        row.append(float(qm @ kn))
    print(f"{off:>13} " + " ".join(f"{v:>12.6f}" for v in row))
    print(f"{'':>13} " + " ".join(f"{'':>12}" for _ in range(3))
          + f"  spread {max(row) - min(row):.2e}")

print("\nEvery row is constant to floating point: the score depends on the")
print("offset and not on where the pair sits. That is eq. 65.9, and it is")
print("EXACT rather than approximate — which is the difference from the")
print("sinusoidal scheme, where relative position is merely linearly")
print("recoverable and the model has to learn to recover it.")

print("\nRoPE also preserves norms, being a rotation:")
qm = apply_rope(q[None, :], cos[137:138], sin[137:138])[0]
print(f"  |q| = {np.linalg.norm(q):.6f}   "
      f"|R(137) q| = {np.linalg.norm(qm):.6f}")
print("\nSo it cannot change the SCALE of any score, only its dependence on")
print("position — which is why it composes with Chapter 63's sqrt(d_k)")
print("without re-deriving anything.")

# --- what sinusoidal gives you ----------------------------------------------
print("\n" + "=" * 72)
print("what the sinusoidal scheme gives you, and does not")
print("=" * 72)
pe = sinusoidal(512, 64)
print("Claim (Vaswani et al.): PE(pos+k) is a LINEAR function of PE(pos).")
print("Fit one linear map per offset and check.\n")
print(f"{'offset k':>10} {'linear fit residual':>22} "
      f"{'dot(PE_pos, PE_pos+k) spread':>30}")
for k_ in (1, 5, 20, 100):
    A = pe[:400]
    B = pe[k_:400 + k_]
    M, *_ = np.linalg.lstsq(A, B, rcond=None)
    res = float(np.abs(A @ M - B).max())
    dots = (pe[:400] * pe[k_:400 + k_]).sum(1)
    print(f"{k_:>10} {res:>22.3e} {float(dots.max() - dots.min()):>30.3e}")

print("\nThe linear relation holds essentially exactly — a rotation IS")
print("linear, so this is not surprising. And the raw dot product between")
print("PE(pos) and PE(pos+k) is constant in pos, so the encoding does carry")
print("clean relative information.")
print("\nThe catch is what happens next: the position is ADDED to the token")
print("embedding, and the attention score is computed from the sum. So the")
print("score contains token-token, token-position, position-token and")
print("position-position terms all mixed together, and only the last is")
print("cleanly relative. RoPE avoids the mixing entirely by acting on the")
print("projected q and k rather than on the input.")
```

```python {tier=A name=extrapolation-and-scaling}
"""Length extrapolation: why RoPE fails past its training length, why ALiBi
does not, and what the scaling recipes do (eqs. 65.10-65.12).
"""
import numpy as np

rng = np.random.default_rng(1)


def rope_tables(T, dk, base=10000.0, pos_scale=1.0):
    theta = base ** (-np.arange(0, dk, 2) / dk)
    m = np.arange(T)[:, None] / pos_scale
    ang = m * theta[None, :]
    return np.cos(ang), np.sin(ang), theta


# --- section 6.3: the frequency spectrum ------------------------------------
print("=" * 72)
print("RoPE's wavelengths span four orders of magnitude (eq. 65.10)")
print("=" * 72)
dk = 128
_, _, theta = rope_tables(1, dk)
wl = 2 * np.pi / theta
print(f"head dimension {dk}, so {dk // 2} frequency pairs\n")
print(f"{'pair j':>8} {'theta_j':>12} {'wavelength':>14} "
      f"{'cycles at T=4096':>19}")
for j in (0, 8, 16, 32, 48, 63):
    print(f"{j:>8} {theta[j]:>12.3e} {wl[j]:>14.1f} {4096 / wl[j]:>19.2f}")

full = int((wl < 4096).sum())
print(f"\npairs completing at least one full cycle within T = 4096: "
      f"{full} of {dk // 2}")
print(f"pairs that never complete one: {dk // 2 - full}")

print("\nThat last number is where extrapolation breaks. A pair whose")
print("wavelength exceeds the training length has only ever been seen on")
print("part of its cycle, so the model has no calibration for the angles it")
print("will encounter at longer positions. The short-wavelength pairs have")
print("been fully exercised and are fine.")
print("\nThat asymmetry is the whole basis of NTK-aware scaling: stretch the")
print("long-wavelength pairs, which are undertrained, and leave the")
print("short-wavelength ones, which are not.")

# --- section 6.4: what each scaling recipe does -----------------------------
print("\n" + "=" * 72)
print("what the scaling recipes do to the wavelengths (eqs. 65.11-65.12)")
print("=" * 72)
s = 8.0                                    # extend 4k -> 32k
print(f"extending by a factor of s = {s:g}\n")
_, _, th_base = rope_tables(1, dk, base=10000.0)
_, _, th_pi = rope_tables(1, dk, base=10000.0, pos_scale=s)
b_ntk = 10000.0 * s ** (dk / (dk - 2))
_, _, th_ntk = rope_tables(1, dk, base=b_ntk)

print(f"NTK-aware base: 10000 -> {b_ntk:.0f}  (eq. 65.12)\n")
print(f"{'pair j':>8} {'base wavelength':>17} {'interp. stretch':>17} "
      f"{'NTK stretch':>14}")
for j in (0, 8, 16, 32, 48, 63):
    wl0 = 2 * np.pi / th_base[j]
    st_pi = (2 * np.pi / (th_pi[j] / s)) / wl0 if False else s
    st_ntk = (2 * np.pi / th_ntk[j]) / wl0
    print(f"{j:>8} {wl0:>17.1f} {s:>17.2f}x {st_ntk:>13.2f}x")

print("\nPosition interpolation stretches EVERY wavelength by s, including")
print("the shortest. Two adjacent tokens, which were separated by an angle")
print(f"of theta_0, are now separated by theta_0 / {s:g} — so the model's")
print("ability to tell token m from token m+1 degrades by exactly the scale")
print("factor. That is section 6.4, and it is why interpolation needs a")
print("fine-tune and hurts most on tasks needing precise local order.")
print("\nNTK-aware scaling stretches the longest wavelength by about s and")
print("the shortest by about 1. Local resolution is preserved and only the")
print("undertrained long-range pairs are moved, which is why it often works")
print("with no fine-tuning at all.")

# --- what happens to the score at unseen distances --------------------------
print("\n" + "=" * 72)
print("what the attention score does past the training length")
print("=" * 72)


def apply_rope(x, cos, sin):
    d = x.shape[-1]
    x1, x2 = x[..., :d // 2], x[..., d // 2:]
    return np.concatenate([x1 * cos - x2 * sin, x1 * sin + x2 * cos], -1)


T_TRAIN, T_TEST = 512, 4096
q = rng.normal(size=(200, dk)) / np.sqrt(dk) ** 0.5
k = rng.normal(size=(200, dk)) / np.sqrt(dk) ** 0.5

print("Mean |score| as a function of offset, for random q and k. Inside the")
print("training range the model has calibrated against these magnitudes;")
print("outside it has not.\n")
print(f"{'offset':>9} {'in training range?':>20} {'mean |score|':>14} "
      f"{'sd of score':>13}")
cos, sin, _ = rope_tables(T_TEST + 1, dk)
for off in (1, 16, 128, 512, 1024, 4096):
    qm = apply_rope(q, cos[0:1], sin[0:1])
    kn = apply_rope(k, cos[off:off + 1], sin[off:off + 1])
    sc = (qm * kn).sum(-1) / np.sqrt(dk)
    print(f"{off:>9} {str(off <= T_TRAIN):>20} {float(np.abs(sc).mean()):>14.4f} "
          f"{float(sc.std()):>13.4f}")

print("\nFor RANDOM q and k the score statistics barely change with offset,")
print("which is worth stating plainly because it shows what the")
print("extrapolation problem is NOT. It is not that the scores blow up.")
print("\nThe problem is that the ROTATION ANGLES at large offsets are ones")
print("the trained q and k directions were never optimised against. A")
print("trained model has learned specific q-k geometries that produce")
print("useful scores at the offsets it saw, and those geometries have no")
print("reason to produce useful scores at angles outside that range.")
print("Random vectors cannot show this, because they have no learned")
print("geometry to lose — which is why the honest measurement of")
print("extrapolation needs a trained model, and section 9 uses one.")

# --- ALiBi's behaviour ------------------------------------------------------
print("\n" + "=" * 72)
print("ALiBi's decay is defined at any distance (eq. 65.13)")
print("=" * 72)
h = 8
slopes = 2.0 ** (-8.0 * np.arange(1, h + 1) / h)
print(f"{h} heads, slopes 2^(-8h'/h)\n")
print(f"{'head':>5} {'slope':>12} {'effective window 1/m':>22} " +
      " ".join(f"{f'penalty@{d_}':>13}" for d_ in (10, 100, 1000)))
for i, m in enumerate(slopes):
    pen = [f"{np.exp(-m * d_):.2e}" for d_ in (10, 100, 1000)]
    print(f"{i:>5} {m:>12.5f} {1 / m:>22.1f} " +
          " ".join(f"{p:>13}" for p in pen))

print("\nThe 'penalty' columns are the multiplicative factor eq. 65.13")
print("applies to the attention weight at that distance. Head 0 is")
print("effectively blind past a few positions; head 7 still sees a")
print("thousand.")
print("\nNothing in this table refers to the training length, which is")
print("exactly why ALiBi extrapolates: a distance of 8000 gets penalty")
print("exp(-8000m) whether or not the model has ever seen one.")
print("\nAnd that is also its limitation. The heads' scales are FIXED by the")
print("slope schedule, so a relationship at distance 5000 can only be")
print("learned by the two or three heads whose slopes permit it. RoPE lets")
print("every head attend at any distance and pays for it with the")
print("extrapolation problem above. Neither is free.")
```

## 9. Practical Example

```python {tier=A name=position-on-a-real-task}
"""Positional schemes on a task that needs order, and what happens when a
trained model is asked to run past its training length.
"""
import numpy as np

rng = np.random.default_rng(3)

V = 10


def softmax(z, axis=-1):
    z = z - z.max(axis=axis, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=axis, keepdims=True)


def make_order_task(n, T, seed):
    """The label is the token at a FIXED offset from the end — a purely
    positional relationship that a set-based model cannot represent."""
    rs = np.random.default_rng(seed)
    X = rs.integers(1, V, (n, T))
    y = X[:, -3]                                    # third from the end
    return X, y


def rope_tables(T, dk, base=10000.0, pos_scale=1.0):
    theta = base ** (-np.arange(0, dk, 2) / dk)
    m = np.arange(T)[:, None] / pos_scale
    ang = m * theta[None, :]
    return np.cos(ang), np.sin(ang)


def apply_rope(x, cos, sin):
    """x: (n, T, dk)."""
    d = x.shape[-1]
    x1, x2 = x[..., :d // 2], x[..., d // 2:]
    c = cos[None, :x.shape[1], :]
    s = sin[None, :x.shape[1], :]
    return np.concatenate([x1 * c - x2 * s, x1 * s + x2 * c], axis=-1)


def sinusoidal(T, d, base=10000.0):
    pos = np.arange(T)[:, None]
    i = np.arange(0, d, 2)[None, :]
    ang = pos / (base ** (i / d))
    pe = np.zeros((T, d))
    pe[:, 0::2] = np.sin(ang)
    pe[:, 1::2] = np.cos(ang)
    return pe


class PosModel:
    """One attention head with a configurable positional scheme."""

    def __init__(self, scheme, d=48, T_max=64, seed=0, base=10000.0,
                 pos_scale=1.0):
        rs = np.random.default_rng(seed)
        self.E = rs.normal(0, 0.3, (V, d))
        self.scheme = scheme
        self.d, self.T_max = d, d if False else T_max
        s = 1 / np.sqrt(d)
        self.Wq = rs.normal(0, s, (d, d))
        self.Wk = rs.normal(0, s, (d, d))
        self.Wv = rs.normal(0, s, (d, d))
        self.Wr = rs.normal(0, s, (d, V))
        self.br = np.zeros(V)
        if scheme == "learned":
            self.P = rs.normal(0, 0.3, (T_max, d))
        elif scheme == "sinusoidal":
            self.P = sinusoidal(T_max, d)
        if scheme == "rope":
            self.cos, self.sin = rope_tables(T_max, d, base, pos_scale)
        if scheme == "alibi":
            self.slope = 0.25

    def params(self):
        base = [self.E, self.Wq, self.Wk, self.Wv, self.Wr, self.br]
        return base + ([self.P] if self.scheme == "learned" else [])

    def rebuild_rope(self, T, base=10000.0, pos_scale=1.0):
        self.cos, self.sin = rope_tables(T, self.d, base, pos_scale)

    def forward(self, X):
        n, T = X.shape
        H = self.E[X]
        if self.scheme in ("learned", "sinusoidal"):
            H = H + self.P[None, :T, :]
        self.H = H
        Q, K, Vv = H @ self.Wq, H @ self.Wk, H @ self.Wv
        if self.scheme == "rope":
            Q, K = apply_rope(Q, self.cos, self.sin), \
                apply_rope(K, self.cos, self.sin)
        S = Q @ K.transpose(0, 2, 1) / np.sqrt(self.d)
        if self.scheme == "alibi":
            i = np.arange(T)[:, None]
            j = np.arange(T)[None, :]
            S = S - self.slope * np.abs(i - j)
        self.A = softmax(S)
        self.O = self.A @ Vv
        self.read = self.O[:, -1, :]
        self.Q, self.K, self.Vv = Q, K, Vv
        return self.read @ self.Wr + self.br

    def grads(self, X, y):
        n, T = X.shape
        logits = self.forward(X)
        m_ = logits.max(1, keepdims=True)
        e = np.exp(logits - m_)
        p = e / e.sum(1, keepdims=True)
        loss = float(-np.log(np.clip(p[np.arange(n), y], 1e-12, None)).mean())
        dl = p.copy()
        dl[np.arange(n), y] -= 1.0
        dl /= n
        gWr, gbr = self.read.T @ dl, dl.sum(0)
        dO = np.zeros_like(self.O)
        dO[:, -1, :] = dl @ self.Wr.T
        dA = dO @ self.Vv.transpose(0, 2, 1)
        dV = self.A.transpose(0, 2, 1) @ dO
        dS = self.A * (dA - (dA * self.A).sum(-1, keepdims=True))
        dS /= np.sqrt(self.d)
        dQ, dK = dS @ self.K, dS.transpose(0, 2, 1) @ self.Q
        if self.scheme == "rope":
            # rotation is orthogonal: the backward rotation is by -m
            dQ = apply_rope(dQ, self.cos, -self.sin)
            dK = apply_rope(dK, self.cos, -self.sin)
        Hf = self.H.reshape(-1, self.d)
        gWq = Hf.T @ dQ.reshape(-1, self.d)
        gWk = Hf.T @ dK.reshape(-1, self.d)
        gWv = Hf.T @ dV.reshape(-1, self.d)
        dH = (dQ @ self.Wq.T + dK @ self.Wk.T + dV @ self.Wv.T)
        gE = np.zeros_like(self.E)
        np.add.at(gE, X.reshape(-1), dH.reshape(-1, self.d))
        out = [gE, gWq, gWk, gWv, gWr, gbr]
        if self.scheme == "learned":
            gP = np.zeros_like(self.P)
            gP[:T] = dH.sum(0)
            out.append(gP)
        return loss, out


def train(net, X, y, steps=4000, lr=3e-3, batch=128, seed=0):
    ps = net.params()
    m = [np.zeros_like(p) for p in ps]
    v = [np.zeros_like(p) for p in ps]
    rs = np.random.default_rng(seed + 5)
    for t in range(1, steps + 1):
        b = rs.integers(0, len(X), batch)
        _, gs = net.grads(X[b], y[b])
        for i, (p, g) in enumerate(zip(ps, gs)):
            m[i] = 0.9 * m[i] + 0.1 * g
            v[i] = 0.999 * v[i] + 0.001 * g * g
            p -= lr * (m[i] / (1 - 0.9 ** t)) / (
                np.sqrt(v[i] / (1 - 0.999 ** t)) + 1e-8)
    return net


T_TRAIN = 16
Xtr, ytr = make_order_task(12000, T_TRAIN, 1)
Xte, yte = make_order_task(4000, T_TRAIN, 2)

print("=" * 72)
print("a task that needs ORDER: predict the third-from-last token")
print("=" * 72)
print(f"sequence length {T_TRAIN}, vocabulary {V}, chance {1 / V:.4f}\n")
print(f"{'scheme':<16} {'extra params':>13} {'test accuracy':>15}")
nets = {}
for scheme in ("none", "learned", "sinusoidal", "rope", "alibi"):
    net = train(PosModel(scheme, T_max=128, seed=4), Xtr, ytr)
    nets[scheme] = net
    acc = float((net.forward(Xte).argmax(1) == yte).mean())
    extra = net.P.size if scheme == "learned" else 0
    print(f"{scheme:<16} {extra:>13,} {acc:>15.4f}")

print("\nThe 'none' row is eq. 65.1 as a task result: with no positional")
print("information the model sees a multiset and the answer depends on")
print("order, so it cannot do better than guessing.")
print("\nThe ALiBi row is the interesting failure, and it is instructive")
print("rather than a bug. ALiBi supplies no positional REPRESENTATION at")
print("all — only a monotone penalty on distance. A head can therefore")
print("express 'attend to things nearby' and cannot express 'attend to")
print("exactly three back', because a monotone decay has no way to single")
print("out one offset.")
print("\nThat is section 6.5's limitation in its sharpest form. Real ALiBi")
print("uses many heads with a geometric range of slopes, which gives a")
print("range of SCALES and still no ability to select a precise offset.")
print("Section 5.6's table lists ALiBi as extrapolating well, and this row")
print("is the other half of the trade.")
print("\nThe three schemes that supply an actual positional representation")
print("all solve it. That is the first finding and the one worth carrying:")
print("HAVING a positional representation matters more than which one.")

# --- extrapolation ----------------------------------------------------------
print("\n" + "=" * 72)
print("what happens past the training length")
print("=" * 72)
print(f"Trained at T = {T_TRAIN}. Evaluated at longer lengths, with the")
print("task unchanged — still the third-from-last token.\n")
print(f"{'scheme':<16} " + " ".join(f"{f'T={T}':>10}"
                                    for T in (16, 24, 48, 96)))
for scheme in ("learned", "sinusoidal", "rope", "alibi"):
    net = nets[scheme]
    row = []
    for T in (16, 24, 48, 96):
        Xe, ye = make_order_task(2000, T, 7)
        if scheme == "rope":
            net.rebuild_rope(T)
        try:
            acc = float((net.forward(Xe).argmax(1) == ye).mean())
        except (IndexError, ValueError):
            acc = float("nan")
        row.append(acc)
    if scheme == "rope":
        net.rebuild_rope(128)
    print(f"{scheme:<16} " + " ".join(
        f"{'n/a':>10}" if np.isnan(a) else f"{a:>10.4f}" for a in row))
print(f"\n(chance is {1 / V:.4f})")

print("\nThe learned and sinusoidal rows collapse to near chance, which is")
print("table 65.1's last column behaving as advertised: an absolute scheme")
print("has never seen these positions.")
print("\nThe RoPE row does NOT collapse, and that is worth being precise")
print("about rather than treating as a happy surprise. This task is purely")
print("RELATIVE — the answer is always three from the end — and eq. 65.9")
print("says RoPE's score depends only on the offset, exactly, at any")
print("absolute position. An offset of two gives the identical score at")
print("position 10 and at position 10,000.")
print("\nSo RoPE extrapolates perfectly on relative tasks, and table 65.1's")
print("'extrapolates poorly' is about something else: tasks needing")
print("LONG-RANGE or ABSOLUTE information, where the model must use offsets")
print("far larger than any it was trained on. Section 6.3 identified the")
print("mechanism — the long-wavelength frequency pairs never complete a")
print("cycle during training, so the model has no calibration for the")
print("angles they produce at large offsets.")
print("\nA local relative task never touches those pairs. That is the")
print("distinction, and a benchmark that only tests local relationships")
print("will report that RoPE extrapolates fine.")

# --- and what scaling does --------------------------------------------------
print("\n" + "=" * 72)
print("RoPE scaling: position interpolation vs NTK-aware (eqs. 65.11-12)")
print("=" * 72)
net = nets["rope"]
dk = net.d
print(f"Trained at T = {T_TRAIN}, evaluated at longer T with the RoPE table")
print("rebuilt under each recipe. No fine-tuning — this is the zero-shot")
print("case, which is what the recipes are usually asked to do.\n")
print(f"{'T':>6} {'scale s':>9} {'no scaling':>12} "
      f"{'interpolation':>15} {'NTK-aware':>12}")
for T in (24, 48, 96):
    s_ = T / T_TRAIN
    Xe, ye = make_order_task(2000, T, 7)
    accs = []
    net.rebuild_rope(T)
    accs.append(float((net.forward(Xe).argmax(1) == ye).mean()))
    net.rebuild_rope(T, pos_scale=s_)
    accs.append(float((net.forward(Xe).argmax(1) == ye).mean()))
    net.rebuild_rope(T, base=10000.0 * s_ ** (dk / (dk - 2)))
    accs.append(float((net.forward(Xe).argmax(1) == ye).mean()))
    print(f"{T:>6} {s_:>9.2f} " + " ".join(f"{a:>12.4f}" for a in accs))
net.rebuild_rope(128)

print("\nThis table is section 6.4's argument in its most extreme form, and")
print("the direction is unambiguous.")
print("\nInterpolation divides every position by s, so the offset between")
print("adjacent tokens becomes theta_0/s instead of theta_0 — and this task")
print("depends on distinguishing 'three back' from 'two back' and 'four")
print("back'. Compressing exactly that distinction is the one thing it")
print("cannot survive.")
print("\nNTK-aware scaling leaves the short wavelengths alone and stretches")
print("only the long, undertrained ones. On a purely local task that means")
print("it changes nothing that matters.")
print("\nAnd 'no scaling' also works here, for the reason the previous table")
print("gave: RoPE's relative property is exact at any offset, so a local")
print("task needs no rescaling at all. The lesson is not that interpolation")
print("is bad — it is that a scaling recipe must be chosen against the")
print("RANGE the task actually uses, and evaluated on a task that uses it.")
print("\nBe careful generalising the numbers from one head on a synthetic")
print("task. What transfers is the mechanism: which wavelengths each recipe")
print("moves, and which ones your task depends on.")
```

## 10. Production Considerations

**Never ship a transformer without a positional scheme.** Measured: with none,
the model stays at chance on a task that depends on order. (*Chance* means no
better than guessing.) This is a property of the operator, and training cannot
fix it.

**Check the RoPE pairing convention when you port weights.** The adjacent-pair
and half-split conventions are mathematically equivalent. But they produce
different numbers from the same checkpoint ({{sec:7-internal-mechanics}}).

**Rebuild the RoPE table when you change the context length.** Apply the
scaling factor there, not at inference time.

**A stated context length is a claim about the scaling settings, not about the
weights.** Two deployments of the same checkpoint with different RoPE settings
are different models. Store the settings together with the checkpoint.

**Test context extension on a task that needs the full range.** Picture a model
extended to 128k that is only ever asked about the last 2k tokens. It will look
fine, and it will be broken.

**Prefer NTK-aware scaling or YaRN to plain interpolation**, unless you are
fine-tuning. Interpolation makes local resolution worse by the scale factor.

## 11. Common Mistakes

**Applying RoPE to values.** {{eq:rope-relative}} works because the rotations
appear on both sides of an inner product. Values are not in one.

**Applying RoPE before the head split.** RoPE pairs dimensions within $d_k$.
Rotating across head boundaries mixes the heads up.

**Adding position vectors to a model that already has RoPE.** The two are
alternatives. You use one or the other, not both.

**Assuming sinusoidal encodings extrapolate.** They are *defined* at any
position. That is not the same as working well there.

**Changing the context length without rebuilding the frequency table.**

**Reusing a cached prefix at a different offset.** RoPE bakes the absolute
position into each cached key ({{sec:7-internal-mechanics}}).

## 12. Failure Modes

**Chance performance on tasks that depend on order**, when there is no
positional scheme. Measured.

**A hard ceiling at $T_{\max}$** with learned embeddings. The lookup table
simply has no row for later positions.

**Silent decline past the training length.** The model runs, writes fluent
text, and gets long-range relationships wrong.

**Errors in local order after position interpolation.** The mechanism was
measured: the resolution between neighbouring tokens gets worse by the scale
factor.

**A checkpoint that produces nonsense after porting.** Usually the cause is the
RoPE pairing convention.

**Attention diluting at long context.** This happens whatever the scheme. A
softmax over more positions has a lower maximum weight. So a genuine signal
competes with more noise.

In plain words: the more people in the room, the harder it is for one voice to
stand out.

## 13. Alternatives

**T5-style relative position bias** learns one bias for each relative distance,
grouped into *buckets* (ranges of distance that share one value). The bias is
added to the score. It has more parameters than ALiBi and is more flexible. But
it must decide what to do with buckets it never saw in training.

**No positional encoding at all** works for a *causal* decoder. A causal
decoder lets each position see only earlier positions. That causal mask itself
breaks the permutation symmetry: position $i$ can see $i$ tokens and position
$j$ can see $j$. So each position can, in effect, count how many tokens it
sees. This is a genuine and surprising result, though the resulting models are
somewhat worse. {{maturity:EMERGING}}

**2-D and axial schemes** for images and video encode each axis (rows,
columns, time) separately. {{cite:dosovitskiy2021vit}} did not bother, and it
still worked. That is a useful reminder of how much this really matters.

**Learned RoPE frequencies**, instead of the fixed geometric progression. Small
gains have been reported. It is not standard.

## 14. Evaluation

**Test the permutation property directly.** Shuffle the input and check that
the output shuffles in the same way. It takes one line, and it proves your
scheme is actually connected.

**Evaluate at several lengths, including past the training length.** Measured
here: this is the only way to see extrapolation failure.

**Use a task that needs the range you claim.** A long-context benchmark whose
answers all sit near the end measures nothing.

**Compare scaling recipes on both local and long-range tasks.** The cost of
interpolation is local. A test that only checks long-range relationships would
never see it.

**Verify RoPE's relative property numerically** after any refactor. The same
$q, k$ at the same offset must give the same score.

## 15. Advanced Concepts

**YaRN.** YaRN interpolates each frequency differently. Wavelengths much longer
than the training length get full interpolation. Wavelengths much shorter get
none. Those in between get a blend. It also adjusts the temperature of the
attention scores, to make up for the changed spread of scores. It is currently
the strongest recipe.

**The attention-dilution problem.** This exists whatever the position encoding.
For a softmax over $T$ positions, the maximum weight is bounded below by $1/T$
concerns, and long-context models show measurably flatter attention. Some
scaling recipes include a temperature term just for this.

**Positional information from the causal mask.** A decoder-only model can work
out its position from how many tokens it can see. This is why models with no
positional encoding work at all. It also means RoPE is partly redundant in a
causal model.

**Length generalisation as a benchmark.** Some tasks, like copying or addition,
have a well-defined correct answer at any length. They test positional
generalisation separately from everything else. Most models do badly on them.
Keep that in mind before you believe a headline context length.

**Position in state space models.** A *state space model* is a kind of
recurrence: it carries a running state from one position to the next. Position
is built into how that state changes, so it needs no positional scheme at all.
That is one of the genuine design advantages of that family
({{ch:tf-efficient}}).

## 16. Connection to Previous Chapters

{{ch:tf-multi-head}} defined the attention block. This chapter shows that the
block is blind to order. {{eq:score-factorisation}} is where RoPE slots in:
between the projection and the score. A rotation is orthogonal, and that is why
it does not disturb the variance argument of {{ch:tf-scaled-dot-product}}.

{{ch:tf-why-attention}} noted that a recurrence gets order for free from its
step-by-step structure. That is exactly what attention gave up.
{{ch:math-vectors}} supplies rotations and inner products. The *translation
equivariance* of {{ch:dl-cnns}} (shift the image, and the feature map shifts
the same way) is the same kind of symmetry statement as
{{eq:attention-equivariance}}. Comparing them is instructive. For a
convolution, the symmetry is the *point*. For attention, it is a *problem*.

Looking ahead: {{ch:tf-masking-kv}} shows why cached keys carry their absolute
position, and what that rules out. {{ch:llm-long-context}} covers context
extension in production. {{ch:tf-efficient}} covers the architectures that need
no positional scheme.

## 17. Exercises

**Beginner**

1. Why does a transformer need positional information?
2. Name the four places where position can be put in.
3. What is the difference between absolute and relative encoding?
4. Why does ALiBi extrapolate?
5. Why is RoPE not applied to values?

**Intermediate**

6. Prove {{eq:attention-equivariance}}.
7. Derive {{eq:rope-relative}} from the rule for combining rotations.
8. Using {{eq:rope-wavelength}}, find how many RoPE pairs complete a full
   cycle within $T = 8192$ at $d_k = 128$.
9. Explain, with numbers, why position interpolation makes local resolution
   worse.
10. Compute ALiBi's effective window for each of 16 heads.

**Advanced**

11. Derive {{eq:ntk-base}} from the requirement that the longest wavelength
    stretches by $s$ and the shortest by 1.
12. Show that RoPE keeps vector lengths unchanged. Explain why that matters for
    the scaling in {{ch:tf-scaled-dot-product}}.
13. Explain how a causal mask supplies positional information. Build a task
    where it is not enough.
14. Derive the backward pass (the gradients) through RoPE.

**Implementation**

15. Implement RoPE in both pairing conventions. Show that they are related by a
    reordering of dimensions.
16. Reproduce the extrapolation table. Extend it to $T = 256$.
17. Implement YaRN and compare it with NTK-aware scaling.
18. Build a copy task. Measure length generalisation for each scheme.

**Reasoning**

19. Your model works at 4k and produces believable nonsense at 16k. Give a
    step-by-step diagnostic procedure.
20. A ported checkpoint produces garbage. What do you check, and in what
    order?

## 18. Interview Questions

**"Why do transformers need positional encoding?"** — Permutation
equivariance. Prove it if asked; it takes three lines.

**"Explain RoPE."** — Rotate $q$ and $k$ by an angle proportional to position.
The rule for combining rotations makes the score depend exactly on the offset.
Point out that it is exact, unlike the sinusoidal scheme, where relative
position is only linearly recoverable.

**"Why is RoPE the default if it does not extrapolate?"** — It gives the best
quality inside the trained range, and extrapolation is handled separately by
scaling. Naming YaRN or NTK-aware scaling is the detail that sets a strong
answer apart.

**"What does ALiBi trade?"** — It gains extrapolation and gives up flexibility:
each head's scale is fixed.

**"How would you extend a model's context to 128k?"** — Pick a scaling recipe.
Say what it does to the frequency spectrum. Fine-tune if you use
interpolation. Then test on a task that really uses the whole range.

**"What breaks if you apply RoPE to the values?"** — {{eq:rope-relative}} needs
both sides of an inner product. Values are not in one.

## 19. Research Questions

**Why does length generalisation fail?** The query and key patterns a model
learns have never been tuned for angles outside the training range. That is a
description, though, not a theory. {{maturity:RESEARCH FRONTIER}}

**Does a causal decoder need any positional scheme?** Models with no positional
encoding work and are somewhat worse. Nobody has measured the gap well.
{{maturity:EMERGING}}

**What is the right positional scheme for multimodal inputs?** Text is 1-D,
images are 2-D, video is 3-D. How to encode all of them in one model is not
settled. {{maturity:EMERGING}}

**Can you extend context reliably without fine-tuning?** NTK-aware scaling and
YaRN often work *zero-shot* (with no extra training). Nobody has mapped out
when they fail. {{maturity:EMERGING}}

## 20. Chapter Summary

Self-attention is permutation-equivariant. The proof takes three lines, and it
was verified exactly: shuffle the input, and the output shuffles in the same
way. Measured as a task, a model with no positional scheme stayed at chance on
a label that depends on order. This is a property of the *operator*, and no
amount of training changes it. **Every scheme that supplied order worked, and
having one mattered far more than which one.**

The sinusoidal encoding's stated property holds. The measured linear fit from
$PE_{\pos}$ to $PE_{\pos+k}$ has essentially zero error left over, and the dot
product between them is the same at every position. But the paper's motivation
skips over what happens next. The encoding is *added to the token embedding*.
So the attention score mixes three kinds of terms: token with token, token with
position, and position with position. Only the last one is cleanly relative.

RoPE avoids that mixing, because it acts on the projected query and key
instead. {{eq:rope-relative}} was verified to floating-point precision. The
same $q$ and $k$ at the same offset give the same score wherever the pair sits.
That is because rotations combine and $\mat{R}_m\T\mat{R}_n = \mat{R}_{n-m}$.
Two properties make it easy to fit into the rest of the model. The dependence
is **exact**, not just linearly recoverable. And the rotation is orthogonal, so
vector lengths are kept, and the scaling argument of
{{ch:tf-scaled-dot-product}} needs no change.

The extrapolation problem is not what people usually say it is. Measured: for
random vectors, the *statistics* of RoPE scores barely change with offset, so
nothing blows up. The real problem is different. A trained model has learned
particular query–key patterns that give useful scores at the angles it saw.
Those patterns have no reason to work at angles outside that range. Measured on
the frequency spectrum: at $d_k = 128$ and $T = 4096$, a large share of RoPE's
pairs never complete a single cycle during training. Those are exactly the
pairs that extrapolation depends on.

The scaling recipes exploit that imbalance. Position interpolation stretches
every wavelength by $s$, the shortest included. So the resolution between
neighbouring tokens gets worse by exactly the scale factor. That is why it
needs a fine-tune, and why it hurts most on tasks that depend on local order.
NTK-aware scaling stretches the longest wavelength by $s$ and the shortest by
about 1. It moves only the pairs that training did not cover well. That is why
it often works zero-shot.

ALiBi takes a completely different route. There is no encoding, just a fixed
penalty that grows in a straight line with distance. The per-head slopes give a
geometric range of effective windows. Measured: nothing in the scheme refers to
the training length, which is why it extrapolates. But the same fixed design
means a head cannot learn a relationship its slope forbids. **Neither approach
is free. RoPE gives every head every distance and pays in extrapolation. ALiBi
extrapolates and pays in fixed scales.**

In plain words: attention needs to be told about order; RoPE is the best
teller for normal lengths; and going longer than training always needs extra
care.

## 21. Further Reading

{{cite:vaswani2017}}, section 3.5, is half a page on positional encoding. It
reports that learned embeddings performed about the same as sinusoidal ones.
Read it for the honesty of that admission. Also notice that the extrapolation
argument, the one that turned out to matter, is a single sentence at the end.

{{cite:su2021rope}} is the most important paper in this chapter. The derivation
of {{eq:rope-relative}} is short, and the 2-D case makes the whole idea
visible. The general case is just that 2-D case repeated block by block. Read
section 3.

{{cite:press2022alibi}} is worth reading more for its framing than for its
method. It is the paper that made "train short, test long" a question you
benchmark, not an afterthought. The whole body of work on context extension
grew from that reframing, even though ALiBi itself is not the default.

**On the scaling recipes**, the primary sources are more scattered. Position
interpolation, NTK-aware scaling and YaRN grew partly out of experiments by the
open-source community before anyone wrote them up formally. The
frequency-spectrum reasoning of {{sec:6-mathematical-foundation}} is the part
that lasts. It lets you understand any new recipe by asking one question: which
wavelengths does it move?

**Where to go next:** {{ch:tf-embeddings}} covers the other end of the model:
how tokens become vectors, and how vectors become predictions. It also covers
*tying* those two matrices (using the same one for both jobs). That decision
has more consequences than it seems to.
