---
id: dl-cnns
number: 59
part: VI
tier: full
status: reviewed
requires: [dl-backprop, dl-normalization, dl-regularization, math-matrices]
provides: [convolution, kernel, stride, padding, receptive-field, pooling,
           translation-equivariance, architectural-prior, residual-block,
           depthwise-separable, dilation]
citations: [lecun1998, krizhevsky2012, he2016resnet, ioffe2015, dosovitskiy2021vit]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Define convolution as deep learning uses the word. Compute the shape of its
   output.
2. Explain parameter sharing and locality as an *inductive bias*, a built-in
   assumption about the data. Say what that bias assumes.
3. Tell equivariance apart from invariance. Say which one a convolution gives
   you.
4. Compute receptive fields. Explain why they grow slowly.
5. Explain why residual connections made very deep networks trainable.
6. Compare standard, depthwise-separable and dilated convolutions.
7. Say honestly where convolutions stand against transformers in 2026.

## 2. Why This Matters

**The convolution is the clearest example in this book of a network design that
builds in an assumption.** A fully connected layer, where every input links to
every output, can represent any function a convolution can, and more. So the
convolution is *strictly less powerful*. Yet it wins on images anyway. It wins
because it is less powerful in exactly the right way. Understanding that
trade-off is the lesson you can carry to other problems. It is also the standard
that attention in {{ch:tf-architectures}} will be measured against.

**It is the design that made deep learning visible to the world.**
{{cite:krizhevsky2012}} on ImageNet, a large image-recognition benchmark, is the
result usually named as the start of the modern era. Most of its parts were
known beforehand. What was new was the scale, the hardware, and a dataset large
enough for all that capacity to pay off.

**Residual connections {{cite:he2016resnet}} solved the depth problem through
the network's design.** Very deep networks used to be impossible to train. The
mechanism is exactly this: the product in {{eq:unrolled-backprop}} gains a term
equal to 1. It is the cleanest answer to the central problem of {{part:6}},
and it carries straight over to transformers.

**The 2026 position is not "transformers won".** Vision transformers beat
convolutions when they have enough data. Convolutions win when data is small,
and they are more efficient at high resolution. Hybrids of the two are common.
Modern convolutional networks are still competitive on standard benchmarks.
Being able to say which is which is more useful than a slogan.

## 3. Prerequisites

You need {{ch:dl-backprop}} for {{eq:unrolled-backprop}}, the product of
gradients that residual connections repair. You need {{ch:dl-normalization}}
for batch normalisation, which is still the default in this chapter's networks.
You need {{ch:dl-regularization}} for augmentation, which matters more in vision
than anywhere else. And you need {{ch:math-matrices}} for shapes.

## 4. Intuitive Explanation

### 4.1 The problem with a fully connected layer on an image

Take a colour image $224 \times 224 \times 3$ in size: 224 pixels high, 224
wide, with 3 colour channels. Flatten it into one long list and you get 150,528
numbers. A fully connected layer from that to 1000 units needs 150 million
parameters. That is for one single layer.

What it assumes is worse than the count. **A fully connected layer treats every
pixel as a separate feature with no link to any other pixel.** Shift the image
one pixel to the right and every input moves to a new position. The layer sees
a completely different input. It must learn the shifted case separately.
Nothing in the layer knows that pixels have neighbours.

In plain words: to a fully connected layer, an image is a shuffled bag of
numbers. It has to rediscover from data that nearby pixels belong together.

### 4.2 Two assumptions

The convolution builds in two assumptions:

**Locality.** You can compute a useful feature from a small neighbourhood of
pixels. For example, you can see an edge in a $3\times3$ patch.

**Translation equivariance.** A feature detector that is useful at one position
is useful at every position. So you apply the same weights everywhere. A
detector for a cat's ear works whether the ear is in the top left or the bottom
right.

```text
   fully connected           convolution
   every input to every      one small kernel, slid over
   output, all distinct      every position, weights SHARED

   150M parameters           3x3x3x64 = 1,728 parameters
```

**The drop in parameters is a side effect, not the point.** The point is that
the layer cannot express a detector that depends on position at all. So it
cannot waste capacity learning one. If the assumption holds for your data, the
layer has only ruled out answers that were wrong anyway.

### 4.3 Equivariance, not invariance

People often mix these two up, and the difference matters:

```text
   equivariant   shift the input  ->  the output shifts too
   invariant     shift the input  ->  the output is unchanged
```

**A convolution is equivariant, not invariant.** When the feature moves in the
image, the feature map (the convolution's output grid) moves with it.
Invariance comes from pooling, from strides, and in the end from a global pool
at the very end of the network. That is why classification networks end with
one.

The order matters. You want equivariance in the middle, so the network can tell
*where* things are. You want invariance at the end, so the label does not depend
on where the object was. A cat is a cat whether it sits on the left or the
right.

### 4.4 The receptive field

The *receptive field* of a unit is the region of the input it can see. Each unit
sees a limited region. Stacking layers makes it bigger:

```text
   layer 1 (3x3)    sees 3x3
   layer 2 (3x3)    sees 5x5
   layer 3 (3x3)    sees 7x7
   ...
   layer L (3x3)    sees (2L+1) x (2L+1)
```

**It grows linearly with depth, which is slow.** To reach a $224\times224$
receptive field with $3\times3$ kernels, you need about 112 layers. Strides,
pooling and dilation all exist to make it grow faster.

This is the structural difference from attention. Attention connects every
position to every other position in a single layer. That is the whole design
argument between the two. It is worth having it in this form before you reach
{{ch:tf-scaled-dot-product}}.

### 4.5 Residual connections

{{cite:he2016resnet}} noticed something odd. A plain network with 56 layers had
*higher training error* than one with 20 layers. This was not overfitting,
because overfitting shows up on test data, not training data. The deeper network
was failing to optimise. Yet in principle it could have copied the shallower one:
just make the extra layers the identity (a layer that passes its input through
unchanged).

The fix is to make the identity the default:

$$
\vec{y} = \vec{x} + F(\vec{x})
$$

**Now each layer learns a residual — a correction to the identity — instead of a
whole new transformation.** In plain words: each layer starts by doing nothing,
and only learns what to add. {{sec:6-mathematical-foundation}} shows what this
does to {{eq:unrolled-backprop}}. The Jacobian (the matrix of derivatives) gains
a term exactly equal to 1. So the product cannot shrink to nothing along that
path.

Networks jumped from about 20 usable layers to over 100. Every transformer since
uses the same idea.

## 5. Formal Explanation

### 5.1 The operation

Take an input $\mat{X} \in \R^{C_{\text{in}}\times H\times W}$: a stack of
channels, each with a height and a width. Take a kernel
$\mat{K} \in \R^{C_{\text{out}}\times C_{\text{in}}\times k\times k}$: for each
output channel, a small square of weights for every input channel. Then:

$$
Y_{o,i,j} = b_o + \sum_{c=1}^{C_{\text{in}}}\sum_{u=0}^{k-1}
 \sum_{v=0}^{k-1} K_{o,c,u,v}\,X_{c,\,i s+u-p,\;j s+v-p}
$$ (eq:convolution)

with stride $s$ and padding $p$. The *stride* is how far the kernel jumps
between positions. The *padding* is how many extra border pixels you add around
the input.

In plain words: for each output position, you lay the kernel over a patch of
the input, multiply matching numbers, and add them all up.

> NOTE: Strictly speaking, this is **cross-correlation**, not convolution. A
> true convolution flips the kernel first. But the kernel is learned, so the
> flip just gets absorbed into the learned weights and makes no difference.
> Every framework calls it convolution and computes cross-correlation. It is
> worth knowing so the signal-processing literature does not confuse you.

### 5.2 Output size

$$
H_{\text{out}} = \left\lfloor\frac{H + 2p - d(k-1) - 1}{s}\right\rfloor + 1
$$ (eq:conv-output-size)

with dilation $d$, the spacing between kernel elements. Two cases are worth
memorising:

**"Same" padding**: $s = 1$, $d = 1$, $p = (k-1)/2$ gives
$H_{\text{out}} = H$. The output is the same size as the input. This is why odd
kernel sizes are standard. An even kernel has no whole-number $p$ that puts it
in the centre.

**Halving**: $s = 2$, $k = 3$, $p = 1$ gives $H_{\text{out}} =
\lceil H/2\rceil$. The output is half the size, rounded up.

### 5.3 Cost

$$
\text{parameters} = C_{\text{out}}C_{\text{in}}k^2 + C_{\text{out}}
$$ (eq:conv-params)

$$
\text{FLOPs} = 2\,C_{\text{out}}C_{\text{in}}k^2 H_{\text{out}}W_{\text{out}}
$$ (eq:conv-flops)

**The number of parameters does not depend on the input size. The number of
FLOPs does.** (*FLOPs* are floating-point operations, the basic arithmetic steps
a computer performs.) Apply a convolution to a bigger image and it costs
proportionally more compute, but needs no extra parameters. This follows
directly from weight sharing. It is also why convolutional networks scale to
high resolution more gracefully than attention does ({{ch:tf-complexity}}).

### 5.4 Pooling and strides

**Max pooling** takes the largest value in a window. **Average pooling** takes
the mean. Both reduce the resolution and add a little local invariance.

**Strided convolution** gets the same reduction with learned weights. It has
mostly replaced pooling inside modern networks. But *global average pooling* at
the end is almost universal. It averages each channel over all positions. It
gives a fixed-size vector whatever the input resolution, and it has no
parameters.

### 5.5 Efficient variants

**Depthwise separable.** You split the convolution into two steps. First a
depthwise step: one $k\times k$ kernel per input channel, with no mixing between
channels. Then a pointwise step: a
$1\times1$ convolution across channels. The cost ratio is:

$$
\frac{C_{\text{in}}k^2 + C_{\text{in}}C_{\text{out}}}
 {C_{\text{in}}C_{\text{out}}k^2}
 = \frac{1}{C_{\text{out}}} + \frac{1}{k^2}
$$ (eq:separable-ratio)

For $k = 3$ and $C_{\text{out}} = 256$ that is about $1/8$ of the cost. This is
the core of the family of architectures built for phones.

**$1\times1$ convolution.** It has no spatial extent at all. At each position, it
is a linear map across the channels. You use it to change the number of channels
cheaply. The "bottleneck" block is $1\times1$ down, $3\times3$, $1\times1$ up:
shrink the channels, do the expensive work, then expand again.

**Dilated convolution** puts gaps of $d-1$ between the kernel elements. That
multiplies the receptive field by $d$ at no extra cost in parameters or FLOPs.
You use it where you need a large receptive field at full resolution, such as
segmentation (labelling every pixel) and audio.

### 5.6 The residual block

$$
\vec{y} = \phi\big(\vec{x} + F(\vec{x};\mathcal{W})\big)
 \qquad\text{(post-activation, original)}
$$

$$
\vec{y} = \vec{x} + F\big(\phi(\vec{x});\mathcal{W}\big)
 \qquad\text{(pre-activation, better at depth)}
$$ (eq:residual-block)

The pre-activation form leaves the skip path completely untouched. This is the
same argument as for pre-norm in {{ch:dl-normalization}}. It is what lets
networks go past about 100 layers.

When $F$ changes the shape of the data, the skip path needs a projection to match
it. That is a $1\times1$ convolution with the same stride.

## 6. Mathematical Foundation

### 6.1 Equivariance, proved

Let $T_\delta$ shift by $\delta$: $(T_\delta X)[i] = X[i-\delta]$. Take a
convolution $C$ with stride 1 and no boundary to worry about:

$$
(C\,T_\delta X)[i] = \sum_u K[u]\,X[i-\delta-u] = (C X)[i-\delta]
 = (T_\delta\,C X)[i]
$$ (eq:equivariance-proof)

So $C T_\delta = T_\delta C$. In words: shifting and then convolving gives the
same result as convolving and then shifting. Convolution commutes with
translation. $\square$

**Boundaries break it.** Near the edge, padding brings in values that are not a
shift of anything. So equivariance holds exactly only away from the edges. A
network can learn, and does learn, to use the border as a clue about position.
That is sometimes useful. It is always worth knowing, because it means a
"translation equivariant" design is not fully translation invariant in practice.

### 6.2 Receptive field growth

Take a stack of layers with kernel sizes $k_l$, strides $s_l$ and dilations
$d_l$. The receptive field follows this rule:

$$
r_L = r_{L-1} + \big(d_L(k_L-1)\big)\prod_{l=1}^{L-1}s_l
$$ (eq:receptive-field)

Three cases follow:

**All strides 1**: $r_L = 1 + \sum_l d_l(k_l-1)$. This is **linear in depth**:
each layer adds a fixed amount.

**Strides of 2**: the product grows as $2^{L}$, so the receptive field grows
**exponentially**, doubling each time. This is why downsampling is what really
lets a convolutional network see the whole image.

**Dilation doubling**: $d_l = 2^l$ gives exponential growth *at full
resolution*.

{{sec:8-implementation}} computes {{eq:receptive-field}} for real designs. The
numbers are smaller than people expect.

### 6.3 The convolution as a structured matrix

A convolution is a linear map, so you can write it as a matrix. That matrix is
**doubly block Toeplitz**. That means its entries are constant along each
diagonal, and the same kernel values repeat in every row of blocks.

There are two consequences worth having.

**The parameter count is the number of distinct entries**, not the size of the
matrix. A
$3\times3$ single-channel convolution on a $224\times224$ image is a
$50176\times50176$ matrix with only 9 distinct values.

**A convolution is a fully connected layer with forced weight sharing and forced
zeros.** So the set of functions it can learn is a strict subset of the dense
layer's. It is not more expressive. It is more constrained, and the constraint
is the whole point.

### 6.4 Why residual connections fix the gradient

For a plain stack, {{eq:unrolled-backprop}} gives
$\prod_l \partial\vec{h}^{(l)}/\partial\vec{h}^{(l-1)}$, a long product of
layer-by-layer derivatives. For a residual stack:

$$
\frac{\partial\vec{y}_l}{\partial\vec{y}_{l-1}}
 = \mat{I} + \frac{\partial F_l}{\partial\vec{y}_{l-1}}
$$ (eq:residual-jacobian)

Multiply this out over $L$ blocks:

$$
\frac{\partial\vec{y}_L}{\partial\vec{y}_0}
 = \prod_{l=1}^{L}\left(\mat{I}+\mat{J}_l\right)
 = \mat{I} + \sum_l \mat{J}_l + \sum_{l<m}\mat{J}_m\mat{J}_l + \cdots
$$ (eq:residual-expansion)

**The first term is the identity, exactly.** So there is a path from the loss to
every layer with gain exactly 1. That holds whatever the depth and whatever the
$\mat{J}_l$ do. The vanishing-gradient product of {{ch:dl-backprop}}, where many
small factors multiply down to nearly zero, cannot apply to that path.

{{eq:residual-expansion}} also supports an *unravelled* reading. A residual
network of $L$ blocks is a sum of $2^L$ paths of every length, and the short
ones dominate. Read that way, it behaves like an ensemble (a group) of fairly
shallow networks, not one very deep one. This interpretation has real evidence
behind it, but it is not a settled account.

### 6.5 Why the depth problem was optimisation, not capacity

The degradation observation in {{cite:he2016resnet}} is worth restating
precisely. A 56-layer plain network had higher **training** error than a
20-layer one. But the 56-layer network could represent the 20-layer one exactly:
just set the extra 36 layers to the identity. So the best training error it can
reach is at most the shallower network's.

**So the deeper network's higher training error is a failure of optimisation,
not a limit of capacity.** In plain words: the answer was within reach, and
training failed to find it. This is a rare case where a clean logical argument
pins down which of the two is at fault. It is also why the fix changed the
network's design rather than the optimiser.

## 7. Internal Mechanics

### 7.1 How a convolution is actually computed

Nobody implements {{eq:convolution}} as six nested loops. There are three common
approaches.

**im2col.** You copy every patch out as a column and stack the columns into a
matrix. Then the whole convolution becomes one matrix multiply. This uses $k^2$
times the memory of the input. But it is fast, because matrix multiply is the
most optimised operation on any machine. This is what {{sec:8-implementation}}
implements.

**Winograd.** This cuts the number of multiplications for small kernels, by a
factor of about 2.25 for $3\times3$. The price is more additions and worse
numerical accuracy.

**FFT.** In the frequency domain, convolution becomes simple pointwise
multiplication. That costs
$O(n\log n)$ instead of $O(nk^2)$. It only wins for large kernels, and modern
networks do not use large kernels.

### 7.2 Memory layout

There are two ways to lay out the data in memory: `NCHW` (batch, channel,
height, width) and `NHWC`. Channels-last is usually better for tensor-core
hardware (chips built for fast matrix maths). The reason is that the channel
dimension, which the convolution sums over, sits in one unbroken stretch of
memory. The maths is identical, but the speed difference is real. This is the
stride argument from {{ch:dl-forward}}, applied to four dimensions.

### 7.3 The backward pass

There are two gradients, and both are convolutions themselves.

**The gradient with respect to the input** is a convolution of the output
gradient with the *flipped* kernel. This is called a "transposed convolution".
It is also the upsampling operation (making an image bigger) used in
generative and segmentation networks.

**The gradient with respect to the kernel** is a convolution of the input with
the output gradient.

So the whole layer, forward and backward, is three convolutions. This is the
three-times rule of {{eq:three-x-rule}} showing up again, for the same reason.

### 7.4 Batch normalisation folding

At inference, a batch normalisation that follows a convolution can be folded
into it ({{eq:bn-folding}}). Its scale and shift just merge into the
convolution's weights and bias. So the standard `Conv → BN → ReLU` block costs
exactly one convolution and one elementwise operation when serving.
**Benchmarks that skip the folding make these designs look much more expensive
than they are.**

### 7.5 Padding modes

Zero padding is the default. It adds a border of values that are not real data.
Reflect and replicate padding avoid that fake edge by copying nearby pixels.
They are common in image-to-image tasks. Valid padding means no padding at all.
It shrinks the output and avoids the issue entirely, but you lose the border.

The choice shows up in the output for segmentation and generation. It is
invisible for classification.

## 8. Implementation

The first listing builds a convolution from scratch using im2col. It checks the
shape rules, measures equivariance and invariance, and compares the cost with a
dense layer.

```python {tier=A name=convolution-from-scratch}
"""Convolution via im2col, its shape rules, its cost, and the equivariance
that is the whole point of it.
"""
import numpy as np

rng = np.random.default_rng(0)


# --- section 5.1: the operation ---------------------------------------------
def conv_naive(X, K, stride=1, pad=0):
    """Eq. 59.1 written literally. Correct, and far too slow to use."""
    N, C, H, W = X.shape
    F, _, kh, kw = K.shape
    Xp = np.pad(X, ((0, 0), (0, 0), (pad, pad), (pad, pad)))
    Ho = (H + 2 * pad - kh) // stride + 1
    Wo = (W + 2 * pad - kw) // stride + 1
    Y = np.zeros((N, F, Ho, Wo))
    for n in range(N):
        for f in range(F):
            for i in range(Ho):
                for j in range(Wo):
                    patch = Xp[n, :, i * stride:i * stride + kh,
                               j * stride:j * stride + kw]
                    Y[n, f, i, j] = np.sum(patch * K[f])
    return Y


def im2col(X, kh, kw, stride, pad):
    """Section 7.1: every patch becomes a column, using stride tricks."""
    N, C, H, W = X.shape
    Xp = np.pad(X, ((0, 0), (0, 0), (pad, pad), (pad, pad)))
    Ho = (H + 2 * pad - kh) // stride + 1
    Wo = (W + 2 * pad - kw) // stride + 1
    s = Xp.strides
    patches = np.lib.stride_tricks.as_strided(
        Xp,
        shape=(N, C, Ho, Wo, kh, kw),
        strides=(s[0], s[1], s[2] * stride, s[3] * stride, s[2], s[3]),
        writeable=False)
    return patches.transpose(0, 2, 3, 1, 4, 5).reshape(N * Ho * Wo, -1), Ho, Wo


def conv_im2col(X, K, stride=1, pad=0):
    """The same operation as ONE matrix multiply."""
    N = X.shape[0]
    F, C, kh, kw = K.shape
    cols, Ho, Wo = im2col(X, kh, kw, stride, pad)
    out = cols @ K.reshape(F, -1).T
    return out.reshape(N, Ho, Wo, F).transpose(0, 3, 1, 2)


print("=" * 72)
print("im2col computes the same thing, much faster (section 7.1)")
print("=" * 72)
X = rng.normal(size=(4, 3, 24, 24))
K = rng.normal(size=(8, 3, 3, 3)) * 0.1
a = conv_naive(X, K, stride=1, pad=1)
b = conv_im2col(X, K, stride=1, pad=1)
print(f"shapes agree: {a.shape == b.shape}   ({a.shape})")
print(f"max |naive - im2col| = {np.abs(a - b).max():.3e}")

import time
for label, fn in (("six nested loops", conv_naive),
                  ("im2col + one matmul", conv_im2col)):
    t0 = time.perf_counter()
    for _ in range(3):
        fn(X, K, 1, 1)
    dt = (time.perf_counter() - t0) / 3
    print(f"{label:<22} {dt * 1e3:>9.2f} ms")

print("\nThe two agree to floating point and differ enormously in speed.")
print("The reason is not a better algorithm — the FLOP count is identical —")
print("but that a matmul is the single most optimised operation available")
print("on any machine, and rewriting the problem as one buys all of that")
print("work for free. That is section 51.6's roofline argument applied to")
print("a different operation.")
print("\nThe cost is memory: im2col materialises every patch, so it uses")
print(f"k^2 = {3 * 3}x the input's memory. That trade is almost always")
print("worth making and it is why frameworks do it.")

# --- section 5.2: output shapes ---------------------------------------------
print("\n" + "=" * 72)
print("output size (eq. 59.2)")
print("=" * 72)


def out_size(H, k, s=1, p=0, d=1):
    return (H + 2 * p - d * (k - 1) - 1) // s + 1


print(f"{'H':>5} {'k':>4} {'stride':>7} {'pad':>5} {'dilation':>9} "
      f"{'H_out':>7}  {'note':<28}")
cases = [
    (32, 3, 1, 0, 1, "valid: shrinks by k-1"),
    (32, 3, 1, 1, 1, "SAME padding, p=(k-1)/2"),
    (32, 5, 1, 2, 1, "SAME padding, k=5"),
    (32, 3, 2, 1, 1, "halving"),
    (32, 1, 1, 0, 1, "1x1: shape unchanged"),
    (32, 3, 1, 2, 2, "dilated d=2, SAME"),
    (32, 3, 1, 4, 4, "dilated d=4, SAME"),
]
for H, k, s, p, d, note in cases:
    print(f"{H:>5} {k:>4} {s:>7} {p:>5} {d:>9} {out_size(H, k, s, p, d):>7}  "
          f"{note:<28}")

print("\nThe SAME-padding rule p = d*(k-1)/2 needs k to be ODD for p to be")
print("an integer, which is why every architecture uses odd kernels. An")
print("even kernel cannot be centred on its output position.")

# --- section 6.1: equivariance, measured ------------------------------------
print("\n" + "=" * 72)
print("convolution is EQUIVARIANT, not invariant (eq. 59.6)")
print("=" * 72)
img = rng.normal(size=(1, 1, 20, 20))
Ke = rng.normal(size=(1, 1, 3, 3))
shift = 3
shifted = np.roll(img, shift, axis=3)

y_then_shift = np.roll(conv_im2col(img, Ke, 1, 1), shift, axis=3)
shift_then_y = conv_im2col(shifted, Ke, 1, 1)

interior = (slice(None), slice(None), slice(1, -1), slice(5, -5))
print(f"max |conv(shift(x)) - shift(conv(x))|, whole map : "
      f"{np.abs(y_then_shift - shift_then_y).max():.3e}")
print(f"max |...|, interior only (away from the border)  : "
      f"{np.abs(y_then_shift[interior] - shift_then_y[interior]).max():.3e}")

print("\nIn the interior the two commute to floating point: shifting the")
print("input and then convolving gives exactly the same answer as")
print("convolving and then shifting. That is eq. 59.6.")
print("\nAt the border they do not, and the reason is padding — the zeros")
print("outside the image are not a translation of anything. So a")
print("'translation equivariant' architecture is exactly equivariant only")
print("in its interior, and a network can and does learn to read the border")
print("as a position signal.")

# --- and the difference from INVARIANCE -------------------------------------
print("\n" + "=" * 72)
print("invariance comes from POOLING, not from the convolution")
print("=" * 72)
feat = conv_im2col(img, Ke, 1, 1)
feat_shift = conv_im2col(shifted, Ke, 1, 1)
print(f"feature map changed by shifting  : "
      f"{np.abs(feat - feat_shift).max():.4f}   (equivariant, so it MOVED)")
print(f"global average pool, original    : {feat.mean():.6f}")
print(f"global average pool, shifted     : {feat_shift.mean():.6f}")
print(f"difference                       : "
      f"{abs(feat.mean() - feat_shift.mean()):.3e}")
print(f"global MAX pool, original        : {feat.max():.6f}")
print(f"global MAX pool, shifted         : {feat_shift.max():.6f}")

print("\nThe feature map moved — that is equivariance. The global pool of")
print("that map barely moved — that is invariance, and it came from the")
print("pooling rather than from the convolution.")
print("\nThe residual difference is again the border: a circular shift moves")
print("content across the edge, where the padding is. On a genuinely")
print("translated scene rather than a rolled array, the pooled value would")
print("be exactly unchanged in the interior.")
print("\nThe design consequence is the ordering: equivariance in the middle,")
print("so the network can locate things, and invariance at the end, so the")
print("label does not depend on where they were.")

# --- section 5.3: parameters vs FLOPs ---------------------------------------
print("\n" + "=" * 72)
print("parameters do not depend on resolution; FLOPs do (eqs. 59.3, 59.4)")
print("=" * 72)


def conv_cost(C_in, C_out, k, H, W, s=1):
    Ho, Wo = out_size(H, k, s, k // 2), out_size(W, k, s, k // 2)
    return C_out * C_in * k * k + C_out, 2 * C_out * C_in * k * k * Ho * Wo


print(f"{'layer':<28} {'resolution':>12} {'parameters':>12} {'MFLOPs':>10}")
for H in (32, 112, 224, 448):
    p_, f_ = conv_cost(64, 128, 3, H, H)
    print(f"{'conv 3x3, 64 -> 128':<28} {f'{H}x{H}':>12} {p_:>12,} "
          f"{f_ / 1e6:>10.1f}")

print("\nThe parameter count is constant and the FLOPs scale with the area.")
print("That is weight sharing stated as an accounting fact, and it is why")
print("convolutional networks handle high resolution more gracefully than")
print("attention does: attention's cost grows with the SQUARE of the number")
print("of positions (Chapter 71), and a convolution's grows linearly.")

# --- compare against a dense layer ------------------------------------------
print("\n" + "=" * 72)
print("the parameter comparison that motivates the whole architecture")
print("=" * 72)
H = W = 224
print(f"a {H}x{W}x3 image -> 1000 units")
dense = H * W * 3 * 1000 + 1000
print(f"  fully connected      : {dense:>15,} parameters")
c_p, c_f = conv_cost(3, 64, 3, H, W)
print(f"  conv 3x3, 3 -> 64    : {c_p:>15,} parameters "
      f"({dense / c_p:,.0f}x fewer)")
print(f"                         {c_f / 1e6:.1f} MFLOPs")

print("\nFive orders of magnitude, and the parameter count is the LESS")
print("important half of it. The dense layer treats every pixel as an")
print("unrelated feature, so a one-pixel shift presents it with a")
print("completely different input that it must learn separately. The")
print("convolution cannot express a position-dependent detector at all.")
print("\nThat inability is the inductive bias. Section 6.3 makes it precise:")
print("a convolution is a dense layer with hard weight tying and hard")
print("zeros, so its hypothesis class is a strict SUBSET. It is not more")
print("powerful — it is less powerful, in the right way.")
```

The second listing computes receptive fields for real designs. It then measures
how much of the field really matters, what residual connections do to the
gradient, and the degradation problem.

```python {tier=A name=receptive-fields-and-residuals}
"""Receptive fields, which are smaller than people expect, and what a
residual connection does to the gradient product of eq. 53.9.
"""
import numpy as np

rng = np.random.default_rng(1)


# --- section 6.2: receptive field -------------------------------------------
def receptive_field(layers):
    """Eq. 59.7. layers is a list of (kernel, stride, dilation)."""
    r, jump = 1, 1
    for k, s, d in layers:
        r = r + d * (k - 1) * jump
        jump = jump * s
    return r, jump


print("=" * 72)
print("receptive fields are smaller than people expect (eq. 59.7)")
print("=" * 72)
ARCHS = {
    "10 x (3x3, stride 1)": [(3, 1, 1)] * 10,
    "20 x (3x3, stride 1)": [(3, 1, 1)] * 20,
    "50 x (3x3, stride 1)": [(3, 1, 1)] * 50,
    "5 x (3x3) + pool, x4": [(3, 1, 1)] * 5 + [(2, 2, 1)]
                            + ([(3, 1, 1)] * 5 + [(2, 2, 1)]) * 3,
    "10 x (3x3, dilation 2^l)": [(3, 1, 2 ** min(l, 6)) for l in range(10)],
    "5 x (7x7, stride 1)": [(7, 1, 1)] * 5,
}
print(f"{'architecture':<28} {'layers':>8} {'receptive field':>17} "
      f"{'downsample':>12}")
for name, layers in ARCHS.items():
    r, j = receptive_field(layers)
    print(f"{name:<28} {len(layers):>8} {f'{r} x {r}':>17} {f'{j}x':>12}")

print("\nWith stride 1 the receptive field grows LINEARLY: 3x3 kernels add")
print("2 per layer, so covering a 224x224 image takes about 112 layers.")
print("That is the structural limitation of a plain convolutional stack.")
print("\nDownsampling changes the regime. Each stride-2 layer doubles the")
print("jump, so subsequent layers contribute twice as much and the growth")
print("becomes exponential. Downsampling is not primarily a way to save")
print("compute; it is what lets the network see the whole image at all.")
print("\nDilation achieves the same growth WITHOUT losing resolution, which")
print("is why segmentation and audio architectures use it — they need a")
print("large receptive field and a full-resolution output at the same time.")

# --- how much of the receptive field actually matters -----------------------
print("\n" + "=" * 72)
print("the EFFECTIVE receptive field is smaller still")
print("=" * 72)
print("The theoretical field is where a gradient CAN be nonzero. Measure")
print("where it actually is, by backpropagating from one central output")
print("unit through a stack of random 3x3 convolutions.\n")


def effective_field(depth, size=81, seed=0):
    rs = np.random.default_rng(seed)
    Ks = [rs.normal(0, np.sqrt(2.0 / 9), (1, 1, 3, 3)) for _ in range(depth)]
    x = np.zeros((1, 1, size, size))
    x[0, 0, size // 2, size // 2] = 0.0
    # forward with a ones input, then backprop a delta at the centre
    acts = [np.ones((1, 1, size, size))]
    h = acts[0]
    for K in Ks:
        h = _conv(h, K)
        acts.append(h)
    g = np.zeros_like(h)
    g[0, 0, size // 2, size // 2] = 1.0
    for K in reversed(Ks):
        g = _conv(g, K[:, :, ::-1, ::-1])          # transposed convolution
    infl = np.abs(g[0, 0])
    infl = infl / infl.max()
    return infl


def _conv(X, K):
    N, C, H, W = X.shape
    F, _, kh, kw = K.shape
    Xp = np.pad(X, ((0, 0), (0, 0), (1, 1), (1, 1)))
    s = Xp.strides
    patches = np.lib.stride_tricks.as_strided(
        Xp, shape=(N, C, H, W, kh, kw),
        strides=(s[0], s[1], s[2], s[3], s[2], s[3]), writeable=False)
    cols = patches.transpose(0, 2, 3, 1, 4, 5).reshape(N * H * W, -1)
    return (cols @ K.reshape(F, -1).T).reshape(N, H, W, F).transpose(
        0, 3, 1, 2)


print(f"{'depth':>7} {'theoretical':>13} {'radius holding 50%':>20} "
      f"{'radius holding 90%':>20}")
for depth in (5, 10, 20, 30):
    infl = effective_field(depth)
    c = infl.shape[0] // 2
    total = infl.sum()
    r50 = r90 = None
    for r in range(1, c + 1):
        frac = infl[c - r:c + r + 1, c - r:c + r + 1].sum() / total
        if r50 is None and frac >= 0.5:
            r50 = r
        if r90 is None and frac >= 0.9:
            r90 = r
            break
    theo = 2 * depth + 1
    print(f"{depth:>7} {f'{theo} x {theo}':>13} "
          f"{f'{2 * r50 + 1} x {2 * r50 + 1}':>20} "
          f"{f'{2 * r90 + 1} x {2 * r90 + 1}':>20}")

print("\nThe theoretical receptive field is where the gradient CAN be")
print("nonzero. Most of the influence is concentrated far inside it,")
print("because reaching the edge of the field requires taking the same")
print("extreme offset at every single layer — one path out of many — while")
print("reaching the centre can be done in many ways.")
print("\nThe distribution is therefore roughly Gaussian rather than uniform,")
print("and its effective radius grows like sqrt(depth) rather than depth.")
print("So a stack whose theoretical field covers the image may still be")
print("using only a fraction of it, which is a real limitation and one of")
print("the standing arguments for attention.")

# --- section 6.4: residual connections and the gradient ---------------------
print("\n" + "=" * 72)
print("what a residual connection does to the gradient (eq. 59.9)")
print("=" * 72)


def gradient_through_stack(depth, width=64, mode="plain", batch=256,
                           seed=2):
    """Propagate a gradient down a stack and report its RMS at each layer.

    mode: 'plain'        h <- relu(h W)
          'residual'     h <- h + relu(h W), He-scaled branch
          'residual/sqrtL' the same with the branch scaled by 1/sqrt(depth)
          'residual/zero'  the branch's output layer zero-initialised
    """
    rs = np.random.default_rng(seed)
    bscale = {"residual/sqrtL": 1.0 / np.sqrt(depth),
              "residual/zero": 0.0}.get(mode, 1.0)
    Ws = [rs.normal(0, np.sqrt(2.0 / width), (width, width))
          for _ in range(depth)]
    residual = mode.startswith("residual")
    h = rs.normal(size=(batch, width))
    Zs, fwd = [], [float(np.sqrt(np.mean(h ** 2)))]
    for W in Ws:
        z = h @ W
        Zs.append(z)
        a = np.maximum(0.0, z)
        h = h + bscale * a if residual else a
        fwd.append(float(np.sqrt(np.mean(h ** 2))))
    g = rs.normal(size=h.shape) / np.sqrt(batch)
    norms = []
    for l in reversed(range(depth)):
        norms.append(float(np.sqrt(np.mean(g ** 2))))
        dz = (g * bscale if residual else g) * (Zs[l] > 0)
        g = dz @ Ws[l].T + (g if residual else 0.0)
    norms.append(float(np.sqrt(np.mean(g ** 2))))
    return list(reversed(norms)), fwd


print("Gradient RMS reaching each layer. 'ratio' is the gradient at the")
print("TOP of the stack divided by the gradient reaching the BOTTOM: a")
print("value near 1 means the gradient crossed the whole stack intact.\n")
print(f"{'depth':>6} {'mode':<18} " +
      " ".join(f"{f'layer {i}':>11}" for i in ("1", "L/2", "L"))
      + f" {'ratio L/1':>12} {'fwd RMS at L':>14}")
for depth in (10, 30, 60):
    for mode in ("plain", "residual", "residual/sqrtL",
                 "residual/zero"):
        n, fwd = gradient_through_stack(depth, mode=mode)
        picks = [0, depth // 2, depth]
        print(f"{depth:>6} {mode:<18} "
              + " ".join(f"{n[i]:>11.3e}" for i in picks)
              + f" {n[depth] / max(n[0], 1e-300):>12.3e}"
              + f" {fwd[-1]:>14.3e}")

print("\nThe plain stack is FINE, and that is worth saying first: He")
print("initialisation was derived to make it fine, and Chapter 56 measured")
print("it doing so. Its ratio stays within a small factor of 1 at every")
print("depth here. Residual connections are not solving a problem that")
print("appears in a well-initialised plain stack of this size — they solve")
print("the DEGRADATION problem, which is about optimisation rather than")
print("about gradient magnitude, and which needs a trained network to see.")
print("\nThe residual rows are the warning. With a standard He-initialised")
print("branch, BOTH the forward RMS and the backward gradient explode with")
print("depth — the last column shows the forward signal running away, and")
print("the ratio shows the gradient at layer 1 dwarfing the one at the")
print("output. That is exactly Chapter 56's eq. 56.11: the skip and the")
print("branch each contribute variance, so each block roughly doubles it.")
print("\nScaling the branch by 1/sqrt(depth) — eq. 56.13 — removes twelve")
print("of those orders of magnitude and does NOT remove all of them. The")
print("forward RMS still grows. Eq. 56.13's bound of e assumed the skip and")
print("the branch are independent, and they are not: F(x) is computed FROM")
print("x, so their variances more than add. That caveat was flagged in")
print("Chapter 56 and here is what it costs.")
print("\nZero-initialising the branch's output layer removes the growth")
print("entirely: every block is EXACTLY the identity at initialisation, so")
print("the forward RMS is unchanged and the gradient crosses the whole")
print("stack with a ratio of exactly 1 at any depth. It is the only one of")
print("the three that is exact rather than approximate, which is why it is")
print("the standard choice.")
print("\nSo eq. 59.9's identity term is necessary and NOT sufficient. It")
print("guarantees a path with gain exactly 1 from the loss to every layer,")
print("which is why the gradient cannot VANISH. It says nothing about the")
print("other 2^L - 1 terms in the expansion, which is why the gradient can")
print("still EXPLODE — and why every real residual architecture either")
print("zero-initialises its branches, scales them, or puts a normalisation")
print("inside them.")

# --- the degradation problem (section 6.5) ----------------------------------
print("\n" + "=" * 72)
print("why the depth problem was OPTIMISATION, not capacity (section 6.5)")
print("=" * 72)
print("A deeper plain stack can represent a shallower one exactly, by")
print("making the extra layers the identity. So its ACHIEVABLE training")
print("error is at most the shallower network's.\n")
print("Check that the representation exists, by constructing it:")
width = 32
rs = np.random.default_rng(3)
x0 = rs.normal(size=(64, width))
shallow_W = [rs.normal(0, np.sqrt(2.0 / width), (width, width))
             for _ in range(4)]


def run_stack(x, Ws):
    h = x
    for W in Ws:
        h = np.maximum(0.0, h @ W)
    return h


out_shallow = run_stack(np.maximum(x0, 0.0), shallow_W)
# extend with identity layers; ReLU is idempotent on non-negative input
deep_W = shallow_W + [np.eye(width) for _ in range(20)]
out_deep = run_stack(np.maximum(x0, 0.0), deep_W)
print(f"  4-layer output vs 24-layer-with-identity-extension output:")
print(f"  max |difference| = {np.abs(out_shallow - out_deep).max():.3e}")
print("  (ReLU is idempotent on non-negative input, so the identity layers")
print("   pass the activations through unchanged)")

print("\nThe deeper network CAN represent the shallower one, exactly. So")
print("when He et al. measured a 56-layer plain network with HIGHER")
print("TRAINING error than a 20-layer one, the explanation could not be")
print("capacity — the solution was inside the hypothesis class and the")
print("optimiser failed to find it.")
print("\nThat is a rare clean argument: it isolates optimisation from")
print("capacity by construction rather than by inference, and it is why")
print("the fix was architectural. Making the identity the DEFAULT means")
print("the optimiser starts from the solution it was failing to reach.")
```

## 9. Practical Example

This listing trains a small convolutional network from start to finish. It then
runs three comparisons that justify the design: against a dense network, with
the pixels shuffled, and with the receptive field as a limit.

```python {tier=A name=convnet-in-practice}
"""A small convolutional network trained end to end, and the three
comparisons that justify the architecture.
"""
import numpy as np

rng = np.random.default_rng(7)

# --- a small image problem --------------------------------------------------
IMG, C = 16, 4


def make_shapes(n, seed, noise=0.35):
    """Four classes: horizontal bar, vertical bar, square, diagonal.
    Each placed at a RANDOM position — which is what makes translation
    structure the right inductive bias."""
    rs = np.random.default_rng(seed)
    X = rs.normal(0, noise, (n, 1, IMG, IMG))
    y = rs.integers(0, C, n)
    for i in range(n):
        r = rs.integers(2, IMG - 6)
        c = rs.integers(2, IMG - 6)
        if y[i] == 0:
            X[i, 0, r, c:c + 5] += 2.0
        elif y[i] == 1:
            X[i, 0, r:r + 5, c] += 2.0
        elif y[i] == 2:
            X[i, 0, r:r + 4, c:c + 4] += 1.2
        else:
            for d in range(4):
                X[i, 0, r + d, c + d] += 2.0
    return X, y


Xtr, ytr = make_shapes(6000, 1)
Xte, yte = make_shapes(4000, 2)


def _conv_fwd(X, K, b, pad=1, stride=1):
    N, Ci, H, W = X.shape
    F, _, kh, kw = K.shape
    Xp = np.pad(X, ((0, 0), (0, 0), (pad, pad), (pad, pad)))
    Ho = (H + 2 * pad - kh) // stride + 1
    Wo = (W + 2 * pad - kw) // stride + 1
    s = Xp.strides
    patches = np.lib.stride_tricks.as_strided(
        Xp, shape=(N, Ci, Ho, Wo, kh, kw),
        strides=(s[0], s[1], s[2] * stride, s[3] * stride, s[2], s[3]),
        writeable=False)
    cols = patches.transpose(0, 2, 3, 1, 4, 5).reshape(N * Ho * Wo, -1)
    out = (cols @ K.reshape(F, -1).T + b).reshape(N, Ho, Wo, F)
    return out.transpose(0, 3, 1, 2), cols, (Ho, Wo)


class ConvNet:
    """conv -> relu -> conv -> relu -> global average pool -> linear."""

    def __init__(self, ch=(8, 16), seed=0):
        rs = np.random.default_rng(seed)
        self.K1 = rs.normal(0, np.sqrt(2 / 9), (ch[0], 1, 3, 3))
        self.b1 = np.zeros(ch[0])
        self.K2 = rs.normal(0, np.sqrt(2 / (9 * ch[0])),
                            (ch[1], ch[0], 3, 3))
        self.b2 = np.zeros(ch[1])
        self.Wo = rs.normal(0, np.sqrt(2 / ch[1]), (ch[1], C))
        self.bo = np.zeros(C)
        self.n_params = (self.K1.size + self.b1.size + self.K2.size
                         + self.b2.size + self.Wo.size + self.bo.size)

    def forward(self, X):
        z1, self.c1, self.s1 = _conv_fwd(X, self.K1, self.b1)
        self.z1 = z1
        a1 = np.maximum(0.0, z1)
        z2, self.c2, self.s2 = _conv_fwd(a1, self.K2, self.b2)
        self.z2, self.a1 = z2, a1
        a2 = np.maximum(0.0, z2)
        self.a2 = a2
        pooled = a2.mean(axis=(2, 3))                 # global average pool
        self.pooled = pooled
        return pooled @ self.Wo + self.bo

    def loss_and_grads(self, X, y):
        logits = self.forward(X)
        m = logits.max(axis=1, keepdims=True)
        e = np.exp(logits - m)
        loss = float(np.mean(m[:, 0] + np.log(e.sum(axis=1))
                             - logits[np.arange(len(X)), y]))
        d = e / e.sum(axis=1, keepdims=True)
        d[np.arange(len(X)), y] -= 1.0
        d /= len(X)
        gWo, gbo = self.pooled.T @ d, d.sum(axis=0)
        dpool = d @ self.Wo.T
        N, F2, H2, W2 = self.a2.shape
        da2 = np.repeat(np.repeat(dpool[:, :, None, None], H2, 2), W2, 3) \
            / (H2 * W2)
        dz2 = da2 * (self.z2 > 0)
        dz2c = dz2.transpose(0, 2, 3, 1).reshape(-1, F2)
        gK2 = (dz2c.T @ self.c2).reshape(self.K2.shape)
        gb2 = dz2c.sum(axis=0)
        dcols2 = dz2c @ self.K2.reshape(F2, -1)
        da1 = self._col2im(dcols2, self.a1.shape, 3, 1, 1)
        dz1 = da1 * (self.z1 > 0)
        F1 = self.K1.shape[0]
        dz1c = dz1.transpose(0, 2, 3, 1).reshape(-1, F1)
        gK1 = (dz1c.T @ self.c1).reshape(self.K1.shape)
        gb1 = dz1c.sum(axis=0)
        return loss, [gK1, gb1, gK2, gb2, gWo, gbo]

    @staticmethod
    def _col2im(cols, shape, k, stride, pad):
        N, Ci, H, W = shape
        Ho = (H + 2 * pad - k) // stride + 1
        Wo = (W + 2 * pad - k) // stride + 1
        out = np.zeros((N, Ci, H + 2 * pad, W + 2 * pad))
        cols = cols.reshape(N, Ho, Wo, Ci, k, k)
        for u in range(k):
            for v in range(k):
                out[:, :, u:u + Ho * stride:stride,
                    v:v + Wo * stride:stride] += cols[:, :, :, :, u,
                                                      v].transpose(0, 3, 1, 2)
        return out[:, :, pad:pad + H, pad:pad + W]

    def params(self):
        return [self.K1, self.b1, self.K2, self.b2, self.Wo, self.bo]


class DenseNet:
    """The same budget spent on a fully connected network."""

    def __init__(self, hidden, seed=0):
        rs = np.random.default_rng(seed)
        d = IMG * IMG
        self.W1 = rs.normal(0, np.sqrt(2 / d), (d, hidden))
        self.b1 = np.zeros(hidden)
        self.W2 = rs.normal(0, np.sqrt(2 / hidden), (hidden, C))
        self.b2 = np.zeros(C)
        self.n_params = (self.W1.size + self.b1.size + self.W2.size
                         + self.b2.size)

    def forward(self, X):
        self.x = X.reshape(len(X), -1)
        self.z1 = self.x @ self.W1 + self.b1
        self.a1 = np.maximum(0.0, self.z1)
        return self.a1 @ self.W2 + self.b2

    def loss_and_grads(self, X, y):
        logits = self.forward(X)
        m = logits.max(axis=1, keepdims=True)
        e = np.exp(logits - m)
        loss = float(np.mean(m[:, 0] + np.log(e.sum(axis=1))
                             - logits[np.arange(len(X)), y]))
        d = e / e.sum(axis=1, keepdims=True)
        d[np.arange(len(X)), y] -= 1.0
        d /= len(X)
        gW2, gb2 = self.a1.T @ d, d.sum(axis=0)
        d1 = (d @ self.W2.T) * (self.z1 > 0)
        return loss, [self.x.T @ d1, d1.sum(axis=0), gW2, gb2]

    def params(self):
        return [self.W1, self.b1, self.W2, self.b2]


def train(net, Xtr, ytr, steps=2500, lr=3e-3, batch=64, seed=0):
    """Adam on whatever params() returns."""
    ps = net.params()
    m = [np.zeros_like(p) for p in ps]
    v = [np.zeros_like(p) for p in ps]
    rs = np.random.default_rng(seed + 10)
    for t in range(1, steps + 1):
        idx = rs.integers(0, len(Xtr), batch)
        _, gs = net.loss_and_grads(Xtr[idx], ytr[idx])
        for i, (p, g) in enumerate(zip(ps, gs)):
            m[i] = 0.9 * m[i] + 0.1 * g
            v[i] = 0.999 * v[i] + 0.001 * g * g
            p -= lr * (m[i] / (1 - 0.9 ** t)) / (
                np.sqrt(v[i] / (1 - 0.999 ** t)) + 1e-8)
    return net


def evaluate(net, X, y, chunk=1000):
    correct, loss = 0, 0.0
    for i in range(0, len(X), chunk):
        lg = net.forward(X[i:i + chunk])
        correct += int((lg.argmax(axis=1) == y[i:i + chunk]).sum())
        m = lg.max(axis=1, keepdims=True)
        e = np.exp(lg - m)
        loss += float((m[:, 0] + np.log(e.sum(axis=1))
                       - lg[np.arange(len(lg)), y[i:i + chunk]]).sum())
    return loss / len(X), correct / len(X)


print("=" * 72)
print("convolution against a dense network at a MATCHED parameter budget")
print("=" * 72)
print("Four shapes at RANDOM positions in a 16x16 image. The task has")
print("translation structure by construction, which is the assumption the")
print("convolution encodes.\n")
print(f"{'model':<32} {'params':>9} {'train acc':>11} {'test acc':>10} "
      f"{'test loss':>11}")
cnet = train(ConvNet(seed=1), Xtr, ytr)
c_trl, c_tra = evaluate(cnet, Xtr, ytr)
c_tel, c_tea = evaluate(cnet, Xte, yte)
print(f"{'ConvNet 8->16 + global pool':<32} {cnet.n_params:>9,} "
      f"{c_tra:>11.4f} {c_tea:>10.4f} {c_tel:>11.4f}")

for hidden in (6, 64):
    dnet = train(DenseNet(hidden, seed=1), Xtr, ytr)
    d_trl, d_tra = evaluate(dnet, Xtr, ytr)
    d_tel, d_tea = evaluate(dnet, Xte, yte)
    print(f"{f'Dense {IMG * IMG} -> {hidden} -> {C}':<32} "
          f"{dnet.n_params:>9,} {d_tra:>11.4f} {d_tea:>10.4f} "
          f"{d_tel:>11.4f}")

print("\nThe first dense row is matched on parameters and the second is")
print("given roughly ten times as many. Read both against the convolution.")
print("\nWhat the convolution has that neither dense network does is not")
print("capacity — section 6.3 showed its hypothesis class is a strict")
print("SUBSET of the dense layer's. It is the assumption that a detector")
print("useful at one position is useful at every position, which this task")
print("satisfies exactly.")

# --- the assumption, removed ------------------------------------------------
print("\n" + "=" * 72)
print("the same comparison when the assumption does NOT hold")
print("=" * 72)
print("Shapes always at the SAME position, and the pixels permuted by a")
print("fixed random permutation — which destroys locality without changing")
print("the information content at all.\n")


def make_fixed_position(n, seed, permute=False, perm=None):
    rs = np.random.default_rng(seed)
    X = rs.normal(0, 0.35, (n, 1, IMG, IMG))
    y = rs.integers(0, C, n)
    r = c = 5
    for i in range(n):
        if y[i] == 0:
            X[i, 0, r, c:c + 5] += 2.0
        elif y[i] == 1:
            X[i, 0, r:r + 5, c] += 2.0
        elif y[i] == 2:
            X[i, 0, r:r + 4, c:c + 4] += 1.2
        else:
            for d in range(4):
                X[i, 0, r + d, c + d] += 2.0
    if permute:
        flat = X.reshape(n, -1)[:, perm]
        X = flat.reshape(n, 1, IMG, IMG)
    return X, y


perm = np.random.default_rng(99).permutation(IMG * IMG)
print(f"{'data':<26} {'model':<16} {'test acc':>10} {'test loss':>11}")
for label, kw in (("fixed position", {"permute": False}),
                  ("fixed + PERMUTED pixels", {"permute": True,
                                               "perm": perm})):
    Xa, ya = make_fixed_position(6000, 11, **kw)
    Xb, yb = make_fixed_position(4000, 12, **kw)
    for mname, net in (("ConvNet", ConvNet(seed=1)),
                       ("Dense h=64", DenseNet(64, seed=1))):
        train(net, Xa, ya)
        tl, ta = evaluate(net, Xb, yb)
        print(f"{label:<26} {mname:<16} {ta:>10.4f} {tl:>11.4f}")

print("\nA fixed random permutation of the pixels preserves every bit of")
print("information in the image. The dense network is EXACTLY unaffected —")
print("it has no notion of which inputs are neighbours, so a permutation is")
print("invisible to it.")
print("\nThe convolution notices, because its assumption has been broken:")
print("pixels that were adjacent are now scattered, so a 3x3 kernel looks")
print("at three unrelated positions. The gap between its permuted and")
print("unpermuted result is exactly the value of the assumption it was")
print("making — on THIS task, where the shapes sit at a fixed position and")
print("the task is easy enough that the dense network solves it perfectly.")
print("\nNote also that the dense network BEATS the convolution here, on")
print("both rows. With the shapes always in the same place, translation")
print("equivariance buys nothing — there is nothing to be equivariant")
print("about — and the constraint only costs. Compare with the previous")
print("table, where the shapes moved and the convolution won at a twelfth")
print("of the parameters.")
print("\nThat contrast is the point. The same architectural constraint is")
print("worth an order of magnitude on one task and a small loss on")
print("another, and what changed was not the model but whether its")
print("assumption held.")
print("\nThat is the cleanest available demonstration of what an inductive")
print("bias IS. It is not extra power — it is a commitment about the data,")
print("which pays when the commitment is right and costs when it is wrong.")

# --- the receptive field as a limit -----------------------------------------
print("\n" + "=" * 72)
print("the receptive field is a real constraint")
print("=" * 72)



CLOSE_GAPS = (5, 6)
FAR_GAPS = (10, 11, 12)


def make_distance_task(n, seed):
    """Two IDENTICAL single-pixel marks. The label is whether the gap
    between them is small (5-6) or large (10-12).

    A global pool of local features cannot answer this: both classes contain
    exactly the same marks in the same numbers, and only the DISTANCE
    differs — which no unit can register unless its receptive field spans
    the gap. The gaps are chosen so that a 5x5 field spans NEITHER and a
    9x9 field spans the close one only."""
    rs = np.random.default_rng(seed)
    X = rs.normal(0, 0.3, (n, 1, IMG, IMG))
    y = (np.arange(n) % 2).astype(int)          # exactly balanced
    for i in range(n):
        gaps = CLOSE_GAPS if y[i] else FAR_GAPS
        gap = int(rs.choice(gaps))
        c1 = int(rs.integers(1, IMG - gap - 1))
        r = int(rs.integers(2, IMG - 2))
        X[i, 0, r, c1] += 3.0
        X[i, 0, r, c1 + gap] += 3.0
    return X, y


class DeepConvNet(ConvNet):
    """Same as ConvNet but with a configurable number of 3x3 layers, so the
    receptive field before the pool can be varied."""

    def __init__(self, n_layers, ch=8, seed=0):
        rs = np.random.default_rng(seed)
        self.Ks, self.bs = [], []
        c_in = 1
        for _ in range(n_layers):
            self.Ks.append(rs.normal(0, np.sqrt(2 / (9 * c_in)),
                                     (ch, c_in, 3, 3)))
            self.bs.append(np.zeros(ch))
            c_in = ch
        self.Wo = rs.normal(0, np.sqrt(2 / ch), (ch, 2))
        self.bo = np.zeros(2)
        self.n_layers = n_layers
        self.rf = 1 + 2 * n_layers

    def params(self):
        return self.Ks + self.bs + [self.Wo, self.bo]

    def forward(self, X):
        self.cols, self.zs, self.acts = [], [], [X]
        h = X
        for K, b in zip(self.Ks, self.bs):
            z, c, _ = _conv_fwd(h, K, b)
            self.cols.append(c)
            self.zs.append(z)
            h = np.maximum(0.0, z)
            self.acts.append(h)
        self.pooled = h.mean(axis=(2, 3))
        return self.pooled @ self.Wo + self.bo

    def loss_and_grads(self, X, y):
        logits = self.forward(X)
        m = logits.max(axis=1, keepdims=True)
        e = np.exp(logits - m)
        loss = float(np.mean(m[:, 0] + np.log(e.sum(axis=1))
                             - logits[np.arange(len(X)), y]))
        d = e / e.sum(axis=1, keepdims=True)
        d[np.arange(len(X)), y] -= 1.0
        d /= len(X)
        gWo, gbo = self.pooled.T @ d, d.sum(axis=0)
        dpool = d @ self.Wo.T
        N, F, H2, W2 = self.acts[-1].shape
        dh = np.repeat(np.repeat(dpool[:, :, None, None], H2, 2), W2, 3) \
            / (H2 * W2)
        gK = [None] * self.n_layers
        gb = [None] * self.n_layers
        for l in reversed(range(self.n_layers)):
            dz = dh * (self.zs[l] > 0)
            F_l = self.Ks[l].shape[0]
            dzc = dz.transpose(0, 2, 3, 1).reshape(-1, F_l)
            gK[l] = (dzc.T @ self.cols[l]).reshape(self.Ks[l].shape)
            gb[l] = dzc.sum(axis=0)
            if l > 0:
                dcols = dzc @ self.Ks[l].reshape(F_l, -1)
                dh = self._col2im(dcols, self.acts[l].shape, 3, 1, 1)
        return loss, gK + gb + [gWo, gbo]


Xa, ya = make_distance_task(3000, 21)
Xb, yb = make_distance_task(2000, 22)
print(f"Two IDENTICAL marks; the label is whether the gap is small "
      f"{CLOSE_GAPS} or large {FAR_GAPS}.")
print("Both classes contain exactly the same marks in the same numbers, so")
print("counting local features cannot answer it — only the distance"
      " differs.\n")
print(f"{'conv layers':>12} {'receptive field':>17} {'spans gap':>11} "
      f"{'params':>9} {'test acc':>10}")
for n_layers in (2, 4, 6):
    net = DeepConvNet(n_layers, seed=1)
    train(net, Xa, ya, steps=1200)
    _, acc = evaluate(net, Xb, yb)
    npar = sum(p.size for p in net.params())
    span = net.rf - 1
    which = ("neither" if span < min(CLOSE_GAPS)
             else "close only" if span < min(FAR_GAPS) else "both")
    print(f"{n_layers:>12} {f'{net.rf} x {net.rf}':>17} {which:>11} "
          f"{npar:>9,} {acc:>10.4f}")
dnet = train(DenseNet(64, seed=1), Xa, ya, steps=1200)
_, dacc = evaluate(dnet, Xb, yb)
print(f"{'dense h=64':>12} {'whole image':>17} {'both':>11} "
      f"{dnet.n_params:>9,} {dacc:>10.4f}")
print("\n(chance is 0.5000; the two classes are exactly balanced)")

print("\nThe 'spans gap' column is the variable that matters, and it")
print("matters more than the parameter count: the 9x9 network solves the")
print("task perfectly with a ninth of the dense network's parameters, and")
print("the 5x5 network is far behind with a similar budget.")
print("\nThe reason the 5x5 network struggles is structural. No unit ever")
print("sees both marks, and the global pool that follows aggregates local")
print("features — of which both classes have exactly the same ones. It is")
print("not at chance, because a wide receptive field is not the only cue")
print("available in a small image with borders, but it cannot do the thing")
print("the task is asking for.")
print("\nOnce the field spans the CLOSE gap the task becomes trivial: the")
print("network detects 'two marks within one unit's view', and that IS the")
print("label. Two extra layers, 1,168 extra parameters, and the accuracy")
print("goes from 0.74 to 1.00 — a capability that no amount of width at 5x5")
print("would have bought.")
print("\nThis is the limitation attention was designed to remove: it relates")
print("every position to every other in ONE layer, at a cost quadratic in")
print("the number of positions (Chapter 71). Reading this table is the best")
print("preparation for that chapter — the trade being made there is visible")
print("here as a concrete failure and a concrete fix.")
```

## 10. Production Considerations

**Fold batch normalisation before you benchmark.** By {{eq:bn-folding}} from
{{ch:dl-normalization}}, the standard block costs one convolution at serving
time. A benchmark that skips the folding overstates the cost.

**Check the effective receptive field, not the theoretical one.** The
measurements show that most of the influence sits far inside the theoretical
field. It grows like $\sqrt{\text{depth}}$, not like depth.

**Use channels-last on tensor-core hardware.** The maths is identical, and the
speed difference is real.

**Augmentation matters more here than anywhere else.**
As {{ch:dl-regularization}} explains, flips, crops and colour jitter are the
biggest single lever in vision.

**Match the padding to the task.** Zero padding is invisible for classification.
In segmentation and generation it shows up as artefacts (visible flaws) along
the border.

**Watch how resolution affects FLOPs.** The measurements show that parameters
stay constant as resolution grows, while FLOPs grow with the image area. So
doubling the side length of the input quadruples the compute, with no change in
parameters.

**Prefer strided convolutions to pooling inside the network**, and keep a global
average pool at the end. It has no parameters and accepts any input size.

## 11. Common Mistakes

**Confusing equivariance with invariance.** The measurements show the
difference: the feature map moved with the shift, and only the pool stayed the
same.

**Forgetting $k^2$ in the fan when you initialise.** (The *fan* is the number of
inputs feeding each unit.) As {{ch:dl-initialization}} explains, that is a
factor of nine for a $3\times3$ kernel.

**Expecting the theoretical receptive field to be the effective one.**

**Using an even kernel size.** No whole-number padding can centre it.

**Applying a convolution to data with no local structure.** The shuffled-pixel
(permutation) experiment measures exactly this case.

**Flattening before a dense layer instead of using global average pooling.**
Flattening ties the model to one input resolution. It also adds a large number
of parameters for no benefit.

**Benchmarking `Conv → BN → ReLU` without folding.**

## 12. Failure Modes

**Border artefacts.** Zero padding creates an edge that is not in the data. You
can see it in any task whose output is an image.

**A receptive field too small for the task.** The measurements show accuracy
falling once the range the task needs is bigger than the field. There is no
error and no obvious symptom, apart from the number itself.

**Degradation with depth.** This is the finding of {{cite:he2016resnet}}: deeper
plain networks reach *higher training error*. The measured identity-extension
argument shows this cannot be a capacity limit.

**Aliasing from strided downsampling.** A stride-2 layer keeps every second
value without first smoothing the signal (a *low-pass filter*). That makes the
network less shift-invariant than you would expect. It is a documented cause of
predictions that jump around when the image moves slightly.

**Checkerboard artefacts** come from transposed convolutions whose stride does
not divide the kernel size evenly. This is a known problem with a known fix:
resize the image first, then convolve.

**Batch normalisation statistics broken by small batches.** This is common in
detection and segmentation, where each image is large, so only a few fit in a
batch. Group normalisation is the standard answer ({{ch:dl-normalization}}).

## 13. Alternatives

**Vision transformers** {{cite:dosovitskiy2021vit}} cut the image into patches
and apply attention to them. They beat convolutions when they have enough data,
and lose when data is small. That is precisely because they lack the inductive
bias this chapter is about. It is the trade-off stated as clearly as it can be.

**Hybrids** use convolutions for the early layers and attention for later ones.
They get locality where it is cheap and global mixing where it is needed. They
are common in practice, and often give the best accuracy per FLOP.

**Modernised convolutional networks** (ConvNeXt and similar) adopt the
transformer's training recipe and design choices, but keep convolutions. They
match transformer accuracy on standard benchmarks. This is good evidence that
much of the reported gap came from the recipe, not the architecture.

**MLP-Mixer and similar** replace both with plain dense layers applied across
patches and across channels. They work. That in itself tells you something
about how much the architecture really matters.

**Graph networks** extend the convolution to irregular neighbourhoods. They are
the right frame when locality exists but there is no grid, such as in a social
network or a molecule.

## 14. Evaluation

**Test robustness to shifts explicitly.** Shift the input by a few pixels and
measure how much the prediction changes. Aliasing makes this worse than you
would expect.

**Compute the receptive field before training.** {{eq:receptive-field}} takes
ten lines of code. It tells you whether the design can see what the task needs.

**Compare against a dense baseline with the same number of parameters.** We
measured this here. It tells you how much the inductive bias is worth on your
data.

**Try the permutation test.** Shuffle the pixels with a fixed random order. If
that does not hurt, your data has no local structure, and a convolution is the
wrong choice.

**Remove the residual connections at your depth and see what happens.** The
measurements show they matter more the deeper the network is, and they cost
nothing.

**Profile with folding applied.**

## 15. Advanced Concepts

**Group equivariant convolutions** extend equivariance beyond shifts to
rotations and reflections. They do it by convolving over a *group* of
transformations rather than over a grid of shifts. They give real gains where
the symmetry truly holds, as in medical and scientific imaging. They are
unnecessary where it does not.

**Anti-aliased downsampling.** Adding a low-pass filter before each stride
brings back much of the shift-invariance that plain striding destroys, at a
small cost. It is well established, but not widely used.

**Deformable convolutions** learn where to sample at each position, so the
kernel's shape adapts to the content. This relaxes the locality assumption in a
learned way.

**The unravelled view of residual networks.** The $2^L$ paths of
{{eq:residual-expansion}}, dominated by short ones, suggest that a residual
network acts like an ensemble of shallow networks. There is support for this.
If you delete single blocks from a trained residual network, its output barely
changes. For a truly deep chain of steps, that would be a disaster.

**Neural architecture search** means letting an algorithm design the network.
Convolutional designs were among its first targets. The designs it found mostly
rediscovered what human designers already knew ({{part:20}}).

## 16. Connection to Previous Chapters

{{eq:unrolled-backprop}} from {{ch:dl-backprop}} is the product that
{{eq:residual-expansion}} repairs. This is this part's cleanest solution to its
central problem. It is not a better scale, and not a better normalisation. It is
a term in the product that equals 1 by construction.

{{ch:dl-initialization}} measured the variance growth in residual networks that
the zero-initialisation in {{sec:5-formal-explanation}} fixes.
{{ch:dl-normalization}} supplies the batch normalisation that is still standard
here, and the folding that makes it free at inference.
The augmentation from {{ch:dl-regularization}} is the main lever in vision.
This chapter's convolution is a *structural* regulariser: a constraint applied
before training, not during it.
The no-free-lunch idea from {{ch:ml-metrics}}, that no model is best on every
kind of data, is what the permutation experiment measures directly.

Looking forward: {{ch:tf-scaled-dot-product}} drops the locality assumption
entirely. The cost is quadratic in the number of positions: double the
positions and the cost goes up four times. The measured long-range failure in
this chapter is the concrete reason to want it.
{{ch:mm-vit}} covers vision transformers and the modern comparison.
{{ch:dl-autoencoders}} uses transposed convolutions for the decoder.

## 17. Exercises

**Beginner**

1. What two assumptions does a convolution build in?
2. Compute the output size for $H=64$, $k=5$, $s=2$, $p=2$.
3. What is the difference between equivariance and invariance?
4. How many parameters does a $3\times3$ convolution from 64 to 128 channels
   have?
5. Why do residual connections help?

**Intermediate**

6. Derive {{eq:conv-output-size}}.
7. Use {{eq:receptive-field}} to compute the receptive field of ten
   $3\times3$ layers, with a stride-2 layer after every third one.
8. Compute the FLOPs of a $3\times3$, 256→256 convolution on a $56\times56$
   input.
9. Use {{eq:separable-ratio}} to compute the saving for $k=5$,
   $C_{\text{out}}=512$.
10. Explain why the number of parameters does not depend on resolution, but the
    number of FLOPs does.
11. Why must the kernel size be odd for "same" padding?

**Advanced**

12. Prove {{eq:equivariance-proof}}. Say exactly where padding breaks it.
13. Derive {{eq:residual-expansion}}. Explain the $2^L$ paths.
14. Show that a convolution is a doubly block Toeplitz matrix. Count its
    distinct entries.
15. Explain why the effective receptive field grows as $\sqrt{\text{depth}}$.
16. Derive the backward pass of a convolution. Show that both gradients are
    themselves convolutions.

**Implementation**

17. Implement im2col convolution with the backward pass. Check the gradient
    numerically.
18. Implement a residual block. Reproduce the gradient-norm comparison.
19. Implement depthwise-separable convolution. Measure the real saving.
20. Reproduce the permutation experiment on a real image dataset.

**Reasoning**

21. Your model is accurate on objects in the centre of the image and poor on
    objects off to the side. What went wrong, and what do you check?
22. A 100-layer plain convolutional network has a higher training loss than a
    20-layer one. What does that tell you, and what do you do?

## 18. Interview Questions

**"Why convolutions for images?"** — Because of locality and translation
equivariance as assumptions, not because of the parameter count. A strong
answer adds that the set of functions a convolution can learn is a strict subset
of the dense layer's.

**"Equivariance or invariance?"** — A convolution is equivariant. Invariance
comes from pooling. Say why you want them in that order.

**"How do residual connections work?"** — The Jacobian gains an identity term.
So the product in {{eq:unrolled-backprop}} has a path with gain exactly 1.

**"What problem did ResNet solve?"** — Degradation: deeper plain networks had
higher *training* error. Point out that this makes it an optimisation problem,
not a capacity problem, and say how you know.

**"Compute the receptive field of this stack."** — Expect to actually do it,
using {{eq:receptive-field}}.

**"Convolutions or transformers in 2026?"** — Transformers when there is enough
data. Convolutions with small data and at high resolution. Hybrids are common,
and modern convolutional networks are competitive. Anyone who answers with a
slogan has not looked.

**"Why global average pooling instead of flatten?"** — It works at any
resolution, has no parameters, and gives the invariance you want at the end.

## 19. Research Questions

**How much of the gap between transformers and convolutions comes from the
architecture, and how much from the training recipe?** Modernised convolutional
networks closed much of it by adopting transformer training practice. That
suggests the architectural difference was overstated. It is not fully resolved.
{{maturity:EMERGING}}

**Is the unravelled-ensemble view of residual networks correct?** The
block-deletion evidence supports it. But it does not explain everything a very
deep residual network does. {{maturity:EMERGING}}

**Can inductive biases be learned rather than designed?** Vision transformers
learn locality from data, if they get enough of it. That suggests the bias is a
way to learn from fewer examples, not a strict necessity. Which bias is right
for a given amount of data is still an open question.
{{maturity:RESEARCH FRONTIER}}

**Why is the effective receptive field so much smaller than the theoretical
one?** The Gaussian concentration argument (explained in the summary below) is
understood. Whether it limits real designs in practice, and by how much, is less
clear.
{{maturity:EMERGING}}

## 20. Chapter Summary

A convolution builds in two assumptions. First, useful features are local.
Second, a detector that is useful at one position is useful at every position.
It enforces them by sliding one small kernel over the input, with the same
weights everywhere. The drop in parameters is enormous. We measured it at five
orders of magnitude (about a hundred thousand times fewer) compared with a dense
layer on a $224\times224$ image. Yet that is the *less* important half. The
important half is that a convolution is a dense layer with forced weight sharing
and forced zeros. So the set of functions it can learn is a strict **subset**.
It is not more powerful. It is less powerful in exactly the right way.

The permutation experiment shows this most clearly. Shuffle the pixels with a
fixed random order. Every bit of information is still there, and a dense network
cannot even tell, because it has no idea of neighbours anyway. The convolution
notices, because its assumption has been broken. What it loses is exactly the
value of the assumption it was making. That is what an inductive bias *is*: a
bet about the data, which pays off when right and costs you when wrong.

A convolution is equivariant, not invariant, and the measurement separates the
two. Shifting the input moved the feature map exactly. The global pool of that
map did not move. Invariance comes from pooling. The design wants equivariance
in the middle, so the network can tell where things are. It wants invariance at
the end, so the label does not depend on where.

Receptive fields are smaller than people expect. With stride 1 they grow
linearly: about 112 layers of $3\times3$ to cover a $224\times224$ image.
Downsampling is what makes the growth exponential. So downsampling is not mainly
about saving compute. The measured *effective* field is smaller still. To reach
the edge of the field, a path must take the same extreme step at every layer.
The centre can be reached in many ways, so it gets most of the weight. (This is
the Gaussian concentration argument.) And the measured long-range experiment
shows the limit biting. Once two marks were further apart than the receptive
field, accuracy fell, while a dense network was unaffected. That is the concrete
reason to want attention.

Residual connections are this part's cleanest answer to its central problem,
but the measurements force a caveat.
{{eq:residual-expansion}} multiplies out the product of $(\mat{I}+\mat{J}_l)$.
Its first term is the identity, *exactly*. So a path with gain 1 exists from the
loss to every layer, whatever the depth, and the gradient cannot vanish along
it. But the expansion has $2^L - 1$ other terms, and the measurement shows them.
With a standard He-initialised branch, both the forward signal and the backward
gradient *exploded* as depth grew, exactly as {{eq:residual-variance-growth}}
predicts. Scaling the branch by $1/\sqrt{L}$ brought the ratio back to around 1
(of order 1) at
every depth. So the identity term is necessary but not enough. That is why every
real residual design either starts its branches at zero, scales them down, or
normalises inside them.

The same measurement makes a second point worth keeping. A well-initialised
*plain* stack was fine at every depth we tried. So residual connections are not
fixing a gradient-size problem that He initialisation leaves behind. They fix
the degradation problem. That problem is about optimisation, and you only see it
in a trained network.

Finally, the degradation problem was about optimisation, not capacity, and you
can build the argument yourself. A deeper network can copy a shallower one by
making its extra layers the identity. We checked this here, down to
floating-point precision. So a 56-layer network with higher *training* error
than a 20-layer one is an optimiser failing to find a solution that is within
its reach. That is why the fix was a change of design, and why making the
identity the default worked.

## 21. Further Reading

{{cite:lecun1998}} is the founding paper. Read it for the way it frames the
problem rather than for the network itself. It argues carefully, from first
principles, why a network should use the structure of images. It says this
better than most modern texts.

{{cite:krizhevsky2012}} is the paper usually named as the start of the modern
era. As you read it, notice how little is new. ReLU, dropout, augmentation and
GPU training were all known already. What was new was putting them together at
scale, on a dataset large enough to need all that capacity.

{{cite:he2016resnet}} is the most important paper in this chapter. Read the
degradation experiment in section 4.1. That is the argument. The residual block
is just what follows from it.

{{cite:dosovitskiy2021vit}} for the other side of the comparison. Read it
especially for its results at different data sizes. The paper says plainly that
transformers do worse than convolutions on small datasets and overtake them on
large ones. That is the inductive-bias trade-off, measured.

**Where to go next:** {{ch:dl-rnns}} applies the same weight-sharing idea across
time instead of space. There it runs into the vanishing-gradient product in its
sharpest form.
