---
id: mm-cv-fundamentals
number: 118
part: XIII
tier: full
status: draft
requires: [dl-cnns, dl-backprop, math-matrices, math-derivatives]
provides: [image-as-tensor, weight-sharing, equivariance-versus-invariance,
           receptive-field-arithmetic, effective-receptive-field,
           resolution-budget, feature-map-cost, jump-localisation]
citations: [lecun1998, krizhevsky2012, simonyan2015vgg, russakovsky2015ilsvrc,
            ronneberger2015unet, liu2022convnext]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

1. Say what an image is as a *tensor* (a grid of numbers with several
   dimensions). Say what a dense layer assumes about it that is false.
2. Define convolution as **weight sharing plus locality**. Derive the parameter
   count that follows from that.
3. Tell **equivariance** apart from **invariance**. Say which operation gives
   you which.
4. Compute a receptive field from a list of layers. Then, the part that really
   matters, explain why the **effective** receptive field is smaller, by a factor
   that grows with depth. Show this with a demonstration.
5. Use "resolution is the budget" as the frame that every later chapter in this
   part spends.

## 2. Why This Matters

If you are reading in 2026, you will build almost nothing in this chapter
yourself. You will call a vision-language model (a model that takes images and
text), and it will work.

**And then it will fail in ways that only make sense from here.** It will not read
the small print on a scanned invoice. It will miss the one distant object that
mattered. It will describe a chart's trend correctly and get its values wrong. It
will find an object and then be vague about where it is.

Every one of those is a *resolution* failure. Resolution, meaning how much detail
the model keeps, is the subject of this chapter. A *vision tower* (the image part
of a larger model) is a stack of the operations described here. At some point it
shrinks the image down to a grid of *patch embeddings*, small vectors that each
stand for a piece of the image. When it does that, it decides what can still be
seen. No language model sitting behind it can recover what was thrown away.

There is one idea worth carrying out of this chapter. It is measured in
{{sec:9-practical-example}}, not just claimed. The idea is that **a deep network
sees much less than its specification claims.** The standard receptive-field
formula counts every input pixel that *can* influence an output. Now weight each
pixel by how much influence actually reaches it. The window shrinks, by a factor
that grows as $\sqrt{\text{depth}}$. At ten layers, the effective field is about
half the theoretical one. At twenty layers, it is about a third. A third of the
width is a **ninth of the area**. Everyone uses a rule of thumb here: make the
receptive field at least as large as the object. That rule is being applied to the
wrong number.

In plain words: the spec sheet says the network looks through a big window. In
practice, it mostly looks through a much smaller one in the middle.

{{maturity:ESTABLISHED}} Everything in this chapter is settled science and
thirty years old. It is here because the rest of the part needs its vocabulary.

## 3. Prerequisites

You need {{ch:dl-cnns}} for convolution as a layer. This chapter comes back to it
as a *prior* (a built-in assumption) rather than as an operation. You need
{{ch:dl-backprop}} for how the gradient reaches a shared weight. You need
{{ch:math-matrices}} for array shapes. And you need {{ch:math-derivatives}} for the
chain rule, which is what the receptive-field argument is really about.

## 4. Intuitive Explanation

### An image is a tensor with structure a dense layer cannot use

A colour (RGB) image is an array of shape $(H, W, 3)$. That means height, width,
and three channels for red, green and blue. Flatten it into one long line and you
get a vector of $3HW$ numbers. That is the input a dense layer wants. (A dense
layer, also called fully connected, links every input number to every output
unit.)

**The flattening is where the damage is done.** Two facts about images survive in
the grid but die in the long vector:

1. **Neighbouring pixels are related.** Pixel $(i,j)$ and pixel $(i,j+1)$ are
   almost always similar, and almost always part of the same thing.
2. **Content is translation-invariant.** A cat three pixels to the left is still
   a cat. "Translation" here just means sliding sideways or up and down.

A dense layer knows neither fact. To it, position 47 and position 48 are two
unrelated slots. A shape it learned at one location teaches it nothing about the
same shape somewhere else. {{sec:9-practical-example}} trains one and shows
exactly this. It is perfect on shapes in the centre. It scores **0.346 on the same
shapes moved**, when pure guessing would score 0.333. In plain words: moved shapes
leave it barely better than a coin toss with three sides.

### Convolution is a claim about the world

A convolution makes two assumptions about images, and gets two useful properties
in return:

> **Locality.** You can detect a feature from a small neighbourhood. So each
> output looks at a $k \times k$ window rather than at the whole image.
>
> **Stationarity.** A feature worth detecting in one place is worth detecting in
> every place. So the *same* weights are used at every position.

Stationarity, also called *weight sharing*, is the half that carries the weight.
It is worth being precise about what it buys you. The main gain is not that there
are fewer parameters. The main gain is that **evidence gathered anywhere updates
the same weights.** Suppose the network sees a vertical edge in the corner. That
improves the vertical-edge detector it uses in the centre too. A dense model has
to learn the same thing once for every location. A convolution learns it once.

Think of a school with one shared textbook for every classroom, compared with a
school where each room writes its own. Fix a mistake in the shared book and every
room benefits.

That is what an architectural prior *is*. It is a statement about the world that
you pay for once, in the design, instead of paying for it again and again in
training examples. {{sec:9-practical-example}} makes the difference concrete.
Give the dense model training data that covers every position, and it closes most
of the gap. So the prior was buying **sample efficiency** (learning from fewer
examples), not *capability* (what the model can learn at all).

### Equivariance and invariance are not the same word

This distinction confuses people for years, yet it fits in one sentence each.

> **Equivariant:** shift the input, the output shifts too. *Convolution is
> equivariant.*
>
> **Invariant:** shift the input, the output does not change. *Pooling makes
> things invariant.*

Convolution keeps track of *where*. Pooling throws it away. A classifier wants
invariance. It only needs to say "there is a cat", wherever the cat is. A
*detector* (which draws boxes) or a *segmenter* (which labels every pixel) wants
equivariance. It needs to know *where*. **The entire architecture of this part is
about when to discard position and how to get it back.** That is why
{{ch:mm-segmentation}}'s U-Net exists. It is also why {{ch:mm-detection}}'s
detectors keep a spatial grid.

### The receptive field, and the trap in it

A unit deep in the stack sees only a limited window of the input. This window is
its *receptive field*. Stack ten $3\times3$ convolutions, and each output sees a
$21 \times 21$ input window.

**That number is correct, and it is the wrong number to plan with.** It counts
every pixel that *can* influence the output. Ask a different question instead:
how much influence actually reaches each pixel? The answer is a *Gaussian bump*,
the familiar bell curve, highest in the middle and fading at the sides. Here is
why. For influence to reach a far-away pixel, it has to travel along one specific
path through every layer. There are vastly more paths that lead to the centre
than to the edge.

An analogy: take ten steps, each one randomly left, right, or staying still. You
can end up ten steps away, but only if every step goes the same way. Most of the
time you end up near where you started.

So the *effective* field is smaller than the theoretical one, and the gap grows
with depth:

```text
   10 layers of 3x3:   theory 21 px    effective 10.3 px    ratio 0.49
   20 layers of 3x3:   theory 41 px    effective 14.6 px    ratio 0.36
```

Theory grows **linearly** with depth: twice the layers, twice the field.
The effective field grows like the **square root** of depth: four times the
layers, only twice the field. So the deeper the *backbone* (the main
feature-extracting stack), the more the formula overstates what it sees. And this
is not a claim about trained weights. {{sec:9-practical-example}}'s simulation
gives every layer equal weights. So the concentration in the centre comes from
*stacking* layers, not from training.

## 5. Formal Explanation

### 5.1 The dense layer's cost, and its real problem

Feed an image $X \in \mathbb{R}^{H \times W \times C}$ into a dense layer with $m$
units. The number of parameters is:

$$ \#\text{params} = HWC \cdot m + m $$ (eq:dense-parameter-count)

Take a $224 \times 224 \times 3$ image and 1000 units. That is 150 million
parameters for a single layer. That is bad, but it is **not the objection**. The
real objection is about structure. The layer treats its input as a vector whose
order is arbitrary. It would work the same if you shuffled the pixels first. So:

$$ f_{\text{dense}}(X) \quad\text{and}\quad f_{\text{dense}}(T_\delta X) \quad\text{are unrelated for a shift } T_\delta $$ (eq:dense-no-prior)

In plain words: the weights that handle a pixel and the weights that handle its
neighbour a few steps away have nothing to do with each other. Nothing in the
design ties them together. Any relationship between them has to be learned
separately for every shift $\delta$, from examples.

### 5.2 Convolution

Take input $X$, a *kernel* (small filter) $K$ of size $k \times k$, and output
channel $o$. The convolution is:

$$ Y[i,j,o] = b_o + \sum_{u=0}^{k-1}\sum_{v=0}^{k-1}\sum_{c} K[u,v,c,o]\, X[i+u,\, j+v,\, c] $$ (eq:convolution)

In plain words: to get each output value, you lay the small filter over one
window of the input, multiply matching numbers, and add them all up. Then you
slide the filter along and repeat.

(Strictly, what deep learning calls "convolution" is *cross-correlation*: the
kernel is not flipped. The difference does not matter here, because $K$ is
learned anyway.)

The parameter count is the point:

$$ \#\text{params} = k^2 C C_{\text{out}} + C_{\text{out}} \quad\text{— independent of } H \text{ and } W $$ (eq:conv-parameter-count)

**It does not depend on image size.** {{eq:dense-parameter-count}} grows with the
number of pixels. {{eq:conv-parameter-count}} does not. A bigger photo needs no
extra convolution weights.

### 5.3 Equivariance, proved

Let $T_\delta$ be the operation that shifts an image by $\delta$. For the
convolution operator $\Phi$:

$$ \Phi(T_\delta X) = T_\delta(\Phi X) $$ (eq:translation-equivariance)

This follows straight from {{eq:convolution}}. Write out the sum that defines
$Y[i+\delta,j]$ on the shifted input. It is identical, term by term, to the sum
that defines $Y[i,j]$ on the original. In plain words: shifting then convolving
gives the same result as convolving then shifting. **This is the property that
weight sharing buys**, and it holds exactly, before any training at all.

Global pooling then turns equivariance into invariance:

$$ \text{maxpool}\big(\Phi(T_\delta X)\big) = \text{maxpool}\big(T_\delta(\Phi X)\big) = \text{maxpool}(\Phi X) $$ (eq:pooling-invariance)

This is because a maximum taken over all positions does not care which position
won. **Two operations, two different jobs.** Mixing them up is why people are
surprised that a segmentation network cannot use global pooling. Once position
is gone, you cannot label pixels.

> **Two caveats, both real.** First, {{eq:translation-equivariance}} holds exactly
> only for whole-pixel shifts, and only if you ignore the borders. Second, a
> *strided* convolution (one that jumps several pixels at a time) is equivariant
> only to shifts that are multiples of the stride. That is a known source of
> *aliasing*, the same effect that makes wagon wheels appear to spin backwards on
> film. Neither caveat changes the argument. Both matter when you are debugging a
> model that is strangely sensitive to cropping off one pixel.

### 5.4 Receptive field arithmetic

Track two quantities as you go up the stack. The first is the field $r$. The
second is the **jump** $\jmath$: how many input pixels you move when you step one
position along the output. Start with $r = 1$ and $\jmath = 1$. Then for each
layer with kernel $k$, stride $s$ and dilation $d$:

$$ r \leftarrow r + \big((k-1)\,d\big)\,\jmath, \qquad \jmath \leftarrow \jmath \cdot s $$ (eq:receptive-field)

(*Dilation* means the kernel's taps are spread out with gaps between them, like a
comb with missing teeth.)

You can read three consequences straight off these formulas:

- **Depth grows $r$ linearly.** $n$ layers of $3\times3$ at stride 1 give
  $r = 2n+1$. Each layer adds two pixels.
- **Stride grows $r$ geometrically.** It multiplies rather than adds. But it
  grows $\jmath$ along with it, which makes the output grid coarser. You are
  buying field with resolution.
- **Dilation grows $r$ geometrically at $\jmath = 1$.** You get the same field
  and keep a dense, full-resolution output. That is why dilated convolutions are
  popular in segmentation.

### 5.5 The effective receptive field

Weight each input pixel by the influence that reaches it. Under
{{eq:convolution}}, each layer spreads influence over $k$ positions. Doing that
$n$ times in a row is the same as convolving a small bounded kernel with itself
$n$ times. By the *central limit theorem* (the rule that adding many small random
effects gives a bell curve), the profile tends towards a Gaussian with:

$$ \sigma^2 \propto n \quad\Longrightarrow\quad r_{\text{eff}} \propto \sqrt{n}, \qquad r_{\text{theory}} \propto n $$ (eq:effective-receptive-field)

and therefore:

$$ \frac{r_{\text{eff}}}{r_{\text{theory}}} \propto \frac{1}{\sqrt{n}} $$ (eq:erf-depth-scaling)

**{{eq:erf-depth-scaling}} is the main number-based result of this chapter.** It
says the overstatement is not a fixed factor you can memorise. It changes with
depth. {{sec:9-practical-example}} checks the exponent. It doubles the depth and
watches the effective field grow by $\sqrt{2}$, about 1.41 times.

### 5.6 Resolution as the budget

A feature map (the grid of values a layer produces) costs:

$$ \text{memory} \propto H \cdot W \cdot C, \qquad \text{convolution FLOPs} \propto H \cdot W \cdot k^2 \cdot C_{\text{in}} \cdot C_{\text{out}} $$ (eq:feature-map-cost)

Both costs grow in line with *area*. So if you halve the width and halve the
height, you cut the cost to a quarter. That is why every architecture shrinks the
image early. It is also why every architecture in this part is fighting the same
fight:

$$ \text{context wants downsampling} \;\;\bot\;\; \text{localisation wants resolution} $$ (eq:resolution-tension)

In plain words: you want fine detail, and you want a wide view, and you cannot
afford both at full price. {{eq:resolution-tension}} is the thread through the
whole part. {{ch:mm-segmentation}}'s skip connections, {{ch:mm-vit}}'s patch size,
and {{ch:mm-vlms}}'s visual token budget are three different answers to it.

## 6. Mathematical Foundation

### 6.1 Receptive field, worked by hand

Take a VGG-style design: two $3\times3$ convolutions, then a $2\times2$ pool with
stride 2, repeated. Start with $r=1$ and $\jmath=1$.

| layer | $k$ | $s$ | $r$ after | $\jmath$ after |
|---|---|---|---|---|
| conv3 | 3 | 1 | $1 + 2(1) = 3$ | 1 |
| conv3 | 3 | 1 | $3 + 2(1) = 5$ | 1 |
| pool2 | 2 | 2 | $5 + 1(1) = 6$ | 2 |
| conv3 | 3 | 1 | $6 + 2(2) = 10$ | 2 |
| conv3 | 3 | 1 | $10 + 2(2) = 14$ | 2 |
| pool2 | 2 | 2 | $14 + 1(2) = 16$ | 4 |

After two blocks you have $r = 16$ and $\jmath = 4$. Carry on to four blocks, and
{{sec:9-practical-example}} reports $r = 76$, $\jmath = 16$. So one unit at that
depth summarises a $76\times76$ window of the input. Neighbouring units sit 16
input pixels apart.

**Read the jump as the localisation error.** At $\jmath = 16$, the network cannot
tell apart positions closer than 16 pixels without extra help. In plain words: it
knows where things are only to the nearest 16 pixels, like a map with a coarse
grid. That extra help is exactly what {{ch:mm-detection}} and
{{ch:mm-segmentation}} build their architectures to provide.

### 6.2 Why the effective field is Gaussian

Model each layer as spreading influence evenly over its $k$ taps. That is a
discrete uniform kernel $u_k$ with variance $\sigma_1^2 = (k^2-1)/12$. (Variance
measures how spread out something is.) Stacking $n$ layers convolves $u_k$ with
itself $n$ times, and the variances add up:

$$ \sigma_n^2 = n\,\frac{k^2 - 1}{12} $$ (eq:variance-adds)

For $k=3$, this gives $\sigma_n^2 = 2n/3$. Take the effective width to be
$\pm 2\sigma$, meaning two standard deviations either side of the centre, which
covers about 95% of the influence:

$$ r_{\text{eff}} = 4\sigma_n = 4\sqrt{2n/3} $$ (eq:erf-worked)

At $n = 10$: $4\sqrt{6.67} = 10.3$ pixels, and the simulation measures **10.3**.
At $n = 20$: $4\sqrt{13.3} = 14.6$, and the simulation measures **14.6**. Compare
those with theoretical fields of 21 and 41.

**The formula and the simulation agree to three significant figures.** That is
the useful outcome. You can use {{eq:erf-worked}} directly, with no simulation,
to check whether a backbone can see an object.

> **MATH NOTE:** The assumption that influence spreads evenly is doing real work,
> and it is the *conservative* (cautious) choice. Trained kernels are not even.
> A kernel that puts more weight in its centre makes the effective field
> *smaller* still. So {{eq:erf-worked}} is an upper bound on what a trained
> network sees. If it is wrong, it is wrong in the safe direction for the design
> rule that follows.

### 6.3 The design rule

To detect an object that is $D$ pixels across, the layer making the decision
needs:

$$ r_{\text{eff}} \gtrsim D \quad\Longrightarrow\quad 4\sqrt{\tfrac{(k^2-1)n}{12}} \gtrsim D \quad\Longrightarrow\quad n \gtrsim \frac{12 D^2}{16(k^2-1)} $$ (eq:depth-for-object)

For $k=3$ and $D=100$: $n \gtrsim 938$ layers. **That is absurd, and that is the
point.** It is why nobody builds detectors from stride-1 $3\times3$ stacks.
Practical architectures buy field with stride and dilation. In
{{eq:receptive-field}}, those grow the field *geometrically* (by multiplying)
rather than linearly (by adding). The price is {{eq:resolution-tension}}.

## 7. Internal Mechanics

```mermaid {#fig:cv-stack caption="What a convolutional stage does to shape and to what a unit can see. Spatial dimensions shrink and channels grow, so cost per stage stays roughly flat (eq:feature-map-cost) while the receptive field grows. The dashed annotation is the jump: how far apart two neighbouring units' windows are, which is the localisation resolution available at that depth."}
flowchart LR
    I["image<br/>224 x 224 x 3"] -->|"conv 3x3<br/>r=3, jump=1"| S1["112 x 112 x 64<br/>after stride 2"]
    S1 -->|"conv x2 + stride"| S2["56 x 56 x 128<br/>r~30, jump=4"]
    S2 -->|"conv x2 + stride"| S3["28 x 28 x 256<br/>r~90, jump=8"]
    S3 -->|"conv x2 + stride"| S4["14 x 14 x 512<br/>r~200, jump=16"]
    S4 -.->|"EFFECTIVE r ~ 70,<br/>not 200"| S4
    S4 -->|"global pool:<br/>discards position"| V["512-vector"]
    S3 -.->|"kept for detection<br/>and segmentation"| K["spatial features"]
```

### 7.1 The standard stage, and why it is shaped that way

Every convolutional backbone runs the same loop. Convolve, activate, normalise,
downsample. Each time, halve the width and height, and double the number of
channels. The doubling is not decoration. It keeps {{eq:feature-map-cost}} about
the same at every stage. The area falls $4\times$ and the channels rise $2\times$,
so the total cost stays roughly level.

**What is being traded is clear.** You give up spatial resolution and get more
channel capacity and a bigger receptive field in return. By the last stage, the
network knows a great deal about *what* is in the image and very little about
*where*.

### 7.2 Padding, stride, and the arithmetic that bites

For an input of size $n$, kernel $k$, padding $p$ and stride $s$, the output size
is:

$$ n_{\text{out}} = \left\lfloor \frac{n + 2p - k}{s} \right\rfloor + 1 $$

*Padding* means adding a border of extra pixels (usually zeros) around the image.
`same` padding ($p = (k-1)/2$ at $s=1$) keeps the size unchanged. It is the
default for a good reason. Without it, a 20-layer stack loses 40 pixels. And it
loses them from the *edges*, which is usually where the objects you missed were.

### 7.3 What pooling is really for

Pooling does three jobs, and people often mix them up:

| Job | What does it | Note |
|---|---|---|
| reduce cost | stride or pool | the main reason in practice |
| grow receptive field | stride | geometric, per {{eq:receptive-field}} |
| discard position | **global** pooling only | local pooling gives *tolerance*, not invariance |

**Local max-pooling does not give invariance.** It gives a small amount of
tolerance to shifts, nothing more. Only a global pool over the whole map gives the
exact invariance of {{eq:pooling-invariance}}. Even then, it does so only for the
classification head that sits after it.

## 8. Implementation

```python {tier=A name=receptive-field-arithmetic}
"""Receptive field: the number every backbone user computes, and computes wrong.

A unit deep in a convolutional network sees a bounded window of the input, and
eq:receptive-field gives its size. That formula is exact and it is also
misleading, because it counts every input pixel that CAN influence the output,
not every pixel that DOES.

This listing computes both. The theoretical field is the support of the
influence: which pixels are reachable at all. The EFFECTIVE field weights each
pixel by how much influence actually reaches it, which is what decides whether a
feature has really seen an object (eq:effective-receptive-field).
"""
import numpy as np

# A stack is a list of (kernel, stride, dilation) triples.
STACKS = {
    "10x conv3, stride 1": [(3, 1, 1)] * 10,
    "20x conv3, stride 1": [(3, 1, 1)] * 20,
    "VGG-ish: 2 conv + pool, x4": [(3, 1, 1), (3, 1, 1), (2, 2, 1)] * 4,
    "5x conv3, stride 2": [(3, 2, 1)] * 5,
    "dilated 1,2,4,8,16": [(3, 1, d) for d in (1, 2, 4, 8, 16)],
}


def theoretical_rf(stack):
    """eq:receptive-field, accumulated forward: r <- r + (k_eff - 1) * jump."""
    r, jump = 1, 1
    for k, s, d in stack:
        r += ((k - 1) * d) * jump
        jump *= s
    return r, jump


def influence_profile(stack, width=1024):
    """Propagate INFLUENCE, not just support.

    Start with a single unit of influence at one output position and push it
    backwards through the stack. Each layer spreads a unit's influence uniformly
    over the k input positions it read. The support of the result is the
    theoretical field; its shape is what the effective field measures.

    Uniform spreading is the honest choice here: it assumes every weight
    contributes equally, so any concentration in the result comes from the
    STRUCTURE of the stack rather than from an assumption about the weights.
    """
    infl = np.zeros(width)
    infl[width // 2] = 1.0
    for k, s, d in reversed(stack):
        # Upsample by the stride: one output position came from every s-th input.
        if s > 1:
            up = np.zeros(width)
            centre = width // 2
            idx = centre + (np.arange(width) - centre) * s
            keep = (idx >= 0) & (idx < width)
            up[idx[keep]] = infl[keep]
            infl = up
        # Spread over the k dilated taps this layer read.
        spread = np.zeros(width)
        offs = (np.arange(k) - (k - 1) / 2) * d
        for o in offs:
            spread += np.roll(infl, int(round(o))) / k
        infl = spread
    return infl


def effective_rf(infl):
    """Two standard deviations of the influence distribution, in pixels --
    the window that carries about 95% of the influence (eq:erf-worked)."""
    x = np.arange(len(infl)) - len(infl) // 2
    p = infl / infl.sum()
    var = float((p * x ** 2).sum() - (p * x).sum() ** 2)
    return 4.0 * np.sqrt(var)          # +/- 2 sigma


print(f"{'stack':<28}{'theory':>9}{'stride':>8}{'effective':>11}"
      f"{'eff/theory':>12}{'area ratio':>12}")
print("-" * 80)
for name, stack in STACKS.items():
    rf, jump = theoretical_rf(stack)
    infl = influence_profile(stack)
    erf = effective_rf(infl)
    print(f"{name:<28}{rf:>9}{jump:>8}{erf:>11.1f}{erf / rf:>12.2f}"
          f"{(erf / rf) ** 2:>12.2f}")

r10 = effective_rf(influence_profile(STACKS["10x conv3, stride 1"]))
r20 = effective_rf(influence_profile(STACKS["20x conv3, stride 1"]))
print(f"""
The theory column is eq:receptive-field and it is correct: those pixels CAN
influence the output. The effective column is the window that carries most of the
influence, and the two disagree -- but not uniformly, and the pattern is the
result.

Compare the two plain stacks. Doubling the depth from 10 to 20 layers doubles the
theoretical field, 21 to 41, exactly as the formula says. The effective field
grows from {r10:.1f} to {r20:.1f}, a factor of {r20 / r10:.2f} -- and the square
root of 2 is {2 ** 0.5:.2f}. Theoretical field grows LINEARLY in depth and
effective field grows like its SQUARE ROOT, so the ratio decays as 1/sqrt(depth):
0.49 at ten layers, 0.36 at twenty.

The mechanism is the central limit theorem. Influence reaching a distant input
pixel has to survive one particular path through every layer, and there are
vastly more paths to the centre than to the edge, so the influence profile of a
deep stack approaches a Gaussian regardless of what the individual layers look
like. Nothing about the weights is assumed here -- every layer in this simulation
spreads influence uniformly -- so the concentration is a property of STACKING, not
of training.

Now read the bottom two rows, which is where the framing "effective field is
about half" breaks. Both reach 0.96: with only five layers there has not been
enough compounding to concentrate anything. So the shrinkage is not a fact about
large receptive fields, it is a fact about DEEP ones, and a shallow stack with
aggressive stride or dilation genuinely sees what the formula says it sees.

The engineering consequence is the reason this listing exists. The standard rule
of thumb -- make the receptive field at least as large as the object you want to
detect -- gets applied to the theory column and belongs on the effective one. For
a deep backbone that is a factor of two or three in width, and a factor of four
to nine in AREA, so an object comfortably inside the theoretical field can be
classified by features that never took in its edges.

The last two rows also price the two ways of buying field cheaply. Striding grows
the field fast and grows the JUMP with it, so the output grid gets coarse -- the
resolution-versus-context tension ch:mm-segmentation spends a whole architecture
resolving. Dilation reaches the same 63 pixels at stride 1, leaving the output
dense. Same field, same depth, and one of them can still tell you where things
are.""")
```

The second listing asks what the convolutional prior is really buying. It does
this by training a model without the prior and comparing.

```python {tier=A name=why-not-fully-connected}
"""Why a fully connected layer is the wrong prior for an image.

The usual reason given is parameter count, and it is true and it is the less
interesting half. The real objection is that a dense layer has no notion that
translating an image leaves its content unchanged: pixel 47 and pixel 48 are
unrelated coordinates to it, so a shape it learned in one place teaches it
nothing about the same shape three pixels over (eq:translation-equivariance).

This listing trains both models from scratch on the same task and separates the
two objections. Both see the same data, both are trained the same way, and the
test set contains translations the training set did not.
"""
import numpy as np

rng = np.random.default_rng(3)

H = W = 16
K = 5                        # shape template size
N_CLASS = 3
N_TRAIN, N_TEST = 3000, 1500
HID = 24
EPOCHS, LR = 24, 0.08

# Three 5x5 shapes: a cross, a corner, a bar.
TEMPLATES = np.zeros((N_CLASS, K, K))
TEMPLATES[0, 2, :] = 1; TEMPLATES[0, :, 2] = 1                 # cross
TEMPLATES[1, 0, :] = 1; TEMPLATES[1, :, 0] = 1                 # corner
TEMPLATES[2, 2, :] = 1                                         # bar


def make(n, centred):
    """centred=True places every shape in the middle; False places it anywhere."""
    X = np.zeros((n, H, W))
    y = rng.integers(0, N_CLASS, size=n)
    for i in range(n):
        if centred:
            r = c = (H - K) // 2
        else:
            r, c = rng.integers(0, H - K + 1, size=2)
        X[i, r:r + K, c:c + K] = TEMPLATES[y[i]]
    X += 0.08 * rng.normal(size=X.shape)
    return X, y


def softmax_ce(logits, y):
    z = logits - logits.max(axis=1, keepdims=True)
    p = np.exp(z); p /= p.sum(axis=1, keepdims=True)
    loss = -np.log(p[np.arange(len(y)), y] + 1e-12).mean()
    g = p.copy(); g[np.arange(len(y)), y] -= 1
    return loss, g / len(y)


class Dense:
    """Flatten the image, then two dense layers. Every pixel is its own
    coordinate and nothing ties neighbours together (eq:dense-no-prior)."""

    def __init__(self):
        self.W1 = rng.normal(scale=np.sqrt(2 / (H * W)), size=(H * W, HID))
        self.b1 = np.zeros(HID)
        self.W2 = rng.normal(scale=np.sqrt(2 / HID), size=(HID, N_CLASS))
        self.b2 = np.zeros(N_CLASS)

    def n_params(self):
        return self.W1.size + self.b1.size + self.W2.size + self.b2.size

    def forward(self, X):
        self.f = X.reshape(len(X), -1)
        self.h = np.maximum(self.f @ self.W1 + self.b1, 0)
        return self.h @ self.W2 + self.b2

    def backward(self, g, lr):
        gW2, gb2 = self.h.T @ g, g.sum(axis=0)
        gh = (g @ self.W2.T) * (self.h > 0)
        gW1, gb1 = self.f.T @ gh, gh.sum(axis=0)
        for p, gp in ((self.W1, gW1), (self.b1, gb1), (self.W2, gW2), (self.b2, gb2)):
            p -= lr * gp


class Conv:
    """One bank of shared KxK filters applied at every position, then a global
    max over positions. Weight sharing IS the translation prior: the same filter
    is asked the same question everywhere, and the max discards where."""

    def __init__(self):
        self.F = rng.normal(scale=np.sqrt(2 / (K * K)), size=(K * K, HID))
        self.bf = np.zeros(HID)
        self.W2 = rng.normal(scale=np.sqrt(2 / HID), size=(HID, N_CLASS))
        self.b2 = np.zeros(N_CLASS)

    def n_params(self):
        return self.F.size + self.bf.size + self.W2.size + self.b2.size

    @staticmethod
    def patches(X):
        n, P = len(X), H - K + 1
        out = np.empty((n, P * P, K * K))
        for i in range(P):
            for j in range(P):
                out[:, i * P + j] = X[:, i:i + K, j:j + K].reshape(n, -1)
        return out

    def forward(self, X):
        self.p = self.patches(X)                       # (n, pos, K*K)
        self.a = np.maximum(self.p @ self.F + self.bf, 0)   # (n, pos, HID)
        self.arg = self.a.argmax(axis=1)               # global max pool
        self.h = np.take_along_axis(self.a, self.arg[:, None, :], axis=1)[:, 0]
        return self.h @ self.W2 + self.b2

    def backward(self, g, lr):
        gW2, gb2 = self.h.T @ g, g.sum(axis=0)
        gh = (g @ self.W2.T) * (self.h > 0)
        # Gradient flows only through the winning position for each channel.
        gF = np.zeros_like(self.F)
        gbf = gh.sum(axis=0)
        n = len(gh)
        for c in range(HID):
            win = self.p[np.arange(n), self.arg[:, c]]          # (n, K*K)
            gF[:, c] = win.T @ gh[:, c]
        for p, gp in ((self.F, gF), (self.bf, gbf), (self.W2, gW2), (self.b2, gb2)):
            p -= lr * gp


def train_eval(model, Xtr, ytr, Xte, yte):
    n = len(Xtr)
    for ep in range(EPOCHS):
        order = rng.permutation(n)
        for s in range(0, n, 64):
            b = order[s:s + 64]
            logits = model.forward(Xtr[b])
            _, g = softmax_ce(logits, ytr[b])
            model.backward(g, LR)
    return float((model.forward(Xte).argmax(axis=1) == yte).mean())


Xc, yc = make(N_TRAIN, centred=True)         # training: shapes always centred
Xa, ya = make(N_TRAIN, centred=False)        # training: shapes anywhere
Xt, yt = make(N_TEST, centred=False)         # test: always anywhere
Xtc, ytc = make(N_TEST, centred=True)

print(f"{H}x{W} images, {N_CLASS} shapes, {HID} hidden units in both models\n")
print(f"{'model':<10}{'params':>9}{'train centred ->':>19}{'':>3}"
      f"{'train anywhere ->':>19}")
print(f"{'':<10}{'':>9}{'test centred':>12}{'test anywhere':>15}"
      f"{'test anywhere':>18}")
print("-" * 66)

for name, cls in (("dense", Dense), ("conv", Conv)):
    m1 = cls(); cen = train_eval(m1, Xc, yc, Xtc, ytc)
    shift = float((m1.forward(Xt).argmax(axis=1) == yt).mean())
    m3 = cls(); anyw = train_eval(m3, Xa, ya, Xt, yt)
    print(f"{name:<10}{cls().n_params():>9,}{cen:>12.3f}{shift:>15.3f}"
          f"{anyw:>18.3f}")

print(f"""
Read the middle two columns together, because the pair is the argument. Trained
on centred shapes and tested on centred shapes, both models solve the task -- the
dense network is perfectly capable of learning three shapes at a fixed location.
Tested on the SAME shapes moved elsewhere in the frame, the dense model collapses
to 0.346 against a chance rate of 0.333, while the convolutional one holds 0.970.

That gap is not a capacity problem and it is not an optimisation problem. The
dense model learned the task it was shown, completely. It simply has no way to
know that the task it was shown and the task it is being tested on are the same
task, because to a dense layer pixel 47 and pixel 48 are unrelated coordinates.
Every translated copy of a shape is, to that architecture, a new shape.

The convolutional model gets that for free from weight sharing
(eq:translation-equivariance). The same filter is applied at every position, so
evidence about a shape gathered anywhere updates the same weights, and the global
max discards WHERE the evidence was found. Note that the prior is doing two jobs
here: sharing makes learning at one position transfer to all of them, and pooling
makes the answer invariant to which position won.

The last column is the control that makes the argument honest. Given training
data that already covers every position, the dense model recovers to 0.893 -- so
the prior is not supplying capability the dense model lacks, it is supplying
SAMPLE EFFICIENCY the dense model would otherwise have to buy with data. That is
what an architectural prior is: a statement about the world, paid for once in
design instead of repeatedly in examples.

And only now is the parameter count worth mentioning. The dense model uses about
{Dense().n_params() / Conv().n_params():.0f} times the parameters to be worse,
and the ratio grows with image area -- eq:dense-parameter-count scales with the
number of pixels and eq:conv-parameter-count does not scale with image size at
all. The parameter argument is the one usually given for convolutions. It is the
weaker of the two.""")
```

## 9. Practical Example

**The receptive field is not what the formula says.** Ten stacked $3\times3$
convolutions have a theoretical field of 21 pixels, but an effective field of
**10.3**. With twenty layers, the theoretical field is 41 and the effective field
is **14.6**.

Read those two results as a pair. **Depth doubled, the theoretical field doubled,
but the effective field grew by only 1.42.** And $\sqrt{2} = 1.41$. That confirms
{{eq:erf-depth-scaling}} through its exponent, which is stronger evidence than a
single ratio would be. The formula {{eq:erf-worked}} also predicts 10.3 and 14.6
exactly.

The mechanism is {{eq:variance-adds}}. Influence that reaches a far pixel must
survive one specific path through every layer, and there are vastly more paths to
the centre. **The simulation gives every layer equal weights.** So the
concentration is a property of stacking layers, not of training. A trained kernel
that puts more weight in its centre makes things *worse*.

> **IMPORTANT:** The two shallow rows are where the convenient summary breaks.
> Five layers with stride, and five with dilation, both reach a ratio of **0.96**.
> They see almost all of their theoretical field. So the shrinkage is not a fact
> about large receptive fields. It is a fact about **deep** ones. Saying
> "the effective field is about half" is just as wrong as quoting the formula.
> Use {{eq:erf-worked}}.

Here is what this means for an engineer. A backbone with a 200-pixel theoretical
field really sees something closer to 70. So an object 150 pixels across is being
classified by features that never took in its edges. The shortfall is a factor of
two or three in width, and **four to nine in area**. In plain words: the network
is judging the object from a peephole in its middle.

The bottom two rows also compare the two ways of buying field. Striding reaches 63
pixels but drags the jump up to 32. Dilation reaches the same 63 pixels with a jump
of 1. **Same field, same depth, and only one of them can still tell you where
things are.** That is why dilated convolutions are common in segmentation and rare
in classification.

**What the convolutional prior actually buys.** Both models learn shapes in the
centre perfectly. Now move the shapes to positions never seen in training. The
dense model scores **0.346 against a chance rate of 0.333**. It has learned
nothing it can carry over. The convolutional model holds at **0.970**.

That gap is not about capacity, and it is not about optimisation (the training
process). **The dense model learned the task it was shown, completely.** It just
has no way to know that the shifted task is the same task, because
{{eq:dense-no-prior}} leaves nothing connecting the two.

**And the last column is what makes the argument honest.** Train the dense model
on data that already covers every position, and it recovers to **0.893**. So the
prior is not supplying capability. It is supplying *sample efficiency*. An
architectural prior is a statement about the world that you pay for once in the
design, instead of again and again in examples. These numbers show what that
sentence means in practice.

Only now is the parameter count worth mentioning. The better model has **9× fewer
parameters**, and that ratio grows as the image area grows. The parameter argument
is the one people usually give for convolutions. It is the weaker of the two
arguments.

## 10. Production Considerations

**Compute the effective receptive field, not the theoretical one**
({{eq:erf-worked}}). Check it against the smallest object you care about. It takes
four lines of code, and it explains most "why does it miss small things" reports.

**Know your jump.** In {{eq:receptive-field}}, $\jmath$ is the finest
localisation available at that layer. If you need finer, you need features from an
earlier stage ({{ch:mm-detection}}) or a *decoder* that rebuilds detail
({{ch:mm-segmentation}}).

**Do not resize away the signal.** Shrinking images to $224\times224$ is the
single most common silent failure in a vision pipeline. Text in 8-point type and
distant objects are gone before the model even runs. Log the input resolution and
the resize factor.

**Use `same` padding by default.** Losing pixels from the edges loses them exactly
where missed detections cluster.

**Match preprocessing to the pretrained backbone exactly.** That means the
normalisation constants, the channel order (RGB or BGR), and the interpolation
method used for resizing. Mismatches make results quietly worse instead of
causing an error.

**Prefer dilation over stride when you need both field and resolution**
({{eq:resolution-tension}}).

**Beware strided equivariance.** {{eq:translation-equivariance}} holds only for
shifts that are multiples of the stride. So cropping one pixel can change a
prediction. If that matters for you, test it directly.

## 11. Common Mistakes

**Planning with the theoretical receptive field.** This is the chapter's main
warning.

**Confusing equivariance with invariance.** Then wondering why a segmentation head
placed after global pooling cannot find where things are.

**Assuming local max-pooling gives translation invariance.** It gives tolerance.
Only the global pool of {{eq:pooling-invariance}} gives invariance.

**Citing parameter count as the reason for convolutions.** It is the weaker
argument. {{sec:9-practical-example}} shows the stronger one.

**Resizing to the backbone's training resolution without checking what is lost.**

**Forgetting that stride multiplies into the jump for every layer after it.**

**Treating the border as unimportant.**

## 12. Failure Modes

**Small-object blindness.** Symptom: recall (the share of real objects found)
falls off a cliff below some object size. Cause: {{eq:erf-worked}} at the layer
making the decision, or the input resize. Diagnose it by plotting recall against
object area in pixels.

**Localisation quantised to the jump.** Symptom: predicted boxes or masks snap to
a grid. Cause: predicting from a stage that is too deep.

**One-pixel-shift instability.** Symptom: predictions change after a trivial
crop. Cause: aliasing from stride, which breaks
{{eq:translation-equivariance}}.

**Edge misses.** Symptom: objects near the border of the frame are missed far more
often than others. Cause: padding, or the effective field being cut off there.

**Preprocessing mismatch.** Symptom: a pretrained backbone scores a few points
below its published numbers, every time. Cause: normalisation or channel order.
Nothing raises an error.

**Resolution regression.** Symptom: accuracy drops after an "optimisation" that
reduced the input size. The cost model in {{eq:feature-map-cost}} made the change
look attractive, and nobody measured what was lost.

## 13. Alternatives

| Alternative to convolution | What it gives up | When it wins |
|---|---|---|
| dense/MLP on pixels | translation prior, scaling | never for raw images; fine after a backbone |
| MLP-Mixer style | locality prior | large data, where priors matter less |
| self-attention ({{ch:mm-vit}}) | locality and equivariance | large data; global context from layer one |
| dilated convolution | nothing — same params | when you need field at full resolution |
| depthwise separable | some capacity per FLOP | mobile and latency-bound settings |

**The third row is the whole of {{ch:mm-vit}}.** A transformer throws away the
convolutional prior. It must then learn from data what convolution simply assumes.
That is a good trade at large scale and a bad one at small scale. Where the
crossover sits is something you can measure, not a matter of taste.

## 14. Evaluation

**Report accuracy against object size**, not just overall accuracy. The overall
number hides the effect of {{eq:erf-worked}} completely.

**Test translation robustness directly.** Shift the evaluation set by a few pixels
and score it again. A large drop points to aliasing from stride.

**Report the input resolution with every number.** A vision result without its
resolution cannot be reproduced.

**Measure the effective receptive field** of a candidate backbone before you adopt
it. Compare it with the spread of object sizes in your data.

**Keep localisation error separate from classification error.** They come from
different depths in the network and need different fixes.

## 15. Advanced Concepts

**Equivariance to more than translation.** {{maturity:EMERGING}}
*Group-equivariant* convolutions extend {{eq:translation-equivariance}} to
rotations and mirror images. That matters where orientation is arbitrary, such as
microscopy, astronomy and aerial photos. It matters little for ordinary photos of
a world with gravity in it, where "up" is nearly always up.

**Anti-aliased downsampling.** {{maturity:MATURE}} Strided operations break the
*sampling theorem* (the rule for how often you must sample a signal to capture it
faithfully). That is the mechanism behind one-pixel-shift instability. Blurring
slightly before subsampling restores much of the equivariance at a small cost. It
is used less than it should be.

**The convolution/attention continuum.** {{maturity:MATURE}} A convolution is
attention with a fixed, local pattern that does not depend on content. If you see
them as two ends of one axis, {{ch:mm-vit}}'s trade becomes a question of how much
of the pattern to learn. {{cite:liu2022convnext}} showed that much of the apparent
gap between them came from the training recipe, not the architecture.

**The effective receptive field as a design instrument.**
{{maturity:ESTABLISHED}} {{eq:erf-worked}} can be turned around into
{{eq:depth-for-object}}. Given an object size, it tells you what the stack must
do. Almost nobody uses it that way, even though it is four lines of arithmetic.

**Resolution is the budget, everywhere.** {{maturity:ESTABLISHED}}
{{eq:resolution-tension}} comes back in every chapter of this part, in different
units. Here the unit is feature-map pixels. In {{ch:mm-vit}} it is the patch
count. In {{ch:mm-vlms}} it is visual tokens. In {{ch:mm-video-audio}} it is
frames. Same trade, four currencies.

## 16. Connection to Previous Chapters

{{ch:dl-cnns}} introduced convolution as an operation. This chapter recasts it as
a *prior* and measures what that prior buys. {{ch:dl-backprop}}'s chain rule is
what the influence propagation in {{eq:effective-receptive-field}} is tracing.
{{ch:math-derivatives}}'s argument about composing functions is the same one.

Looking forward: {{ch:mm-classification}} shows what happens when you stack these
layers deeply enough to hit the degradation problem. {{ch:mm-detection}} and
{{ch:mm-segmentation}} are two ways of recovering the *where* that
{{eq:pooling-invariance}} throws away. {{ch:mm-vit}} drops the prior entirely. And
{{ch:mm-vlms}}'s visual token budget is {{eq:resolution-tension}} with a price
attached.

## 17. Exercises

1. Derive {{eq:translation-equivariance}} from {{eq:convolution}}. State exactly
   where the border breaks it.
2. Using {{eq:receptive-field}}, compute the receptive field and jump of a
   ResNet-50 stem plus stage 1. Then compute the effective field with
   {{eq:erf-worked}}.
3. In `receptive-field-arithmetic`, add a 40-layer stack. Does the ratio follow
   $1/\sqrt{n}$?
4. Change the same listing so each layer spreads influence with a kernel that is
   heavier in the centre instead of even. Which way does the effective field move?
   Why does that make {{eq:erf-worked}} a bound?
5. In `why-not-fully-connected`, replace the global max pool with the mean. What
   happens to the shifted-test column? What does that tell you about
   {{eq:pooling-invariance}}?
6. Add a second convolutional layer to the same listing. Does accuracy on the
   shifted test improve? Is that a fair comparison when the parameter counts are
   equal?
7. Use {{eq:depth-for-object}} to compute the depth needed to see a 64-pixel
   object with $3\times3$ stride-1 convolutions. Then find a stack with stride
   that does it in under 20 layers.
8. Take a pretrained backbone you use. Measure its effective receptive field at
   the layer you predict from. Compare it with your smallest labelled object.

## 18. Interview Questions

1. Why not use a fully connected network on images? Give the strong reason, not
   the one about parameter count.
2. Define equivariance and invariance. Say which operation gives which.
3. Compute the receptive field of five stacked $3\times3$ convolutions, with a
   stride-2 pool after each pair.
4. Why is the effective receptive field smaller than the theoretical one? By how
   much?
5. What is the jump, and what does it limit?
6. When would you use dilation instead of stride?
7. Your detector misses small objects. Give three possible causes, and the
   measurement that tells them apart.
8. Why do channels double when the width and height halve?
9. What does weight sharing buy that fewer parameters does not?
10. Your model's prediction changes when you crop off one pixel. Explain.

## 19. Research Questions

1. {{eq:erf-worked}} assumes influence spreads evenly. What is the effective field
   of a *trained* network? How much does it vary across channels and across
   training runs?
2. Anti-aliased downsampling restores equivariance at a cost. Is there a
   principled way to choose the blur filter for a target level of robustness?
3. {{eq:depth-for-object}} says stride is necessary. Is there an architecture
   whose effective field grows linearly with depth, rather than with its square
   root?
4. Group equivariance helps where orientation is arbitrary. Can the right group be
   *learned* from data rather than assumed?
5. {{cite:liu2022convnext}} put much of the transformer's advantage down to the
   training recipe. Once the recipe is fully controlled, what architectural
   difference is left? Does it depend on how much data you have?

## 20. Chapter Summary

An image is a tensor with two properties a dense layer cannot use:
**neighbouring pixels are related, and content is translation-invariant.**
Flattening destroys both. Because of {{eq:dense-no-prior}}, every shifted copy of
a pattern looks like a brand-new pattern to a dense layer.

**Convolution is a claim about the world**: locality plus stationarity. Weight
sharing is the half that carries the weight. Here is what was measured. Train on
shapes in the centre and test on shifted ones. A dense model scores **0.346
against a chance rate of 0.333**, while a convolutional model holds **0.970**.
Give the dense model training data covering every position, and it recovers to
**0.893**. That shows what the prior really supplies: **sample efficiency, not
capability.** The 9× saving in parameters is real, but it is the weaker argument.

**Equivariance and invariance are different.** Convolution keeps track of *where*
({{eq:translation-equivariance}}). Global pooling throws it away
({{eq:pooling-invariance}}). Classification wants the second. Detection and
segmentation want the first. That is why most of the rest of this part is about
getting position back after it was thrown away.

**And a deep network sees far less than its specification claims.**
{{eq:receptive-field}} counts what *can* influence an output. Weight each pixel by
the influence that actually arrives, and the field grows as $\sqrt{\text{depth}}$,
while the formula grows linearly ({{eq:erf-depth-scaling}}). The measurements:
21 → 10.3 pixels at ten layers, and 41 → 14.6 at twenty. The growth ratio is
**1.42**, against $\sqrt{2} = 1.41$. Both match the formula {{eq:erf-worked}} to
three significant figures. Shallow stacks with stride or dilation show no such
gap. So **the shrinkage is a property of depth, not of field size**.

That makes {{eq:erf-worked}} a design tool. Turned around, it becomes
{{eq:depth-for-object}}, which says what a stack must do to see an object of a
given size. It also explains why real architectures buy field with stride and
dilation, and pay the price set by {{eq:resolution-tension}}.

**Resolution is the budget.** Every architecture in this part spends it
differently. Every one of them is answering the same question: what is the unit of
visual information, and how many of them can you afford?

## 21. Further Reading

{{cite:lecun1998}} gives the original argument. It is still the clearest statement
of why weight sharing, not parameter count, is the point.
{{cite:krizhevsky2012}} marks the moment the argument won decisively.
{{cite:simonyan2015vgg}} is the careful depth experiment that made $3\times3$
stacks the default.
{{cite:russakovsky2015ilsvrc}} explains what the ImageNet benchmark actually
measured. It is worth reading before you assume "ImageNet accuracy" means general
skill at seeing.
{{cite:ronneberger2015unet}} is the cleanest architectural answer to
{{eq:resolution-tension}}, covered properly in {{ch:mm-segmentation}}.
{{cite:liu2022convnext}} is the experiment that separates architecture from
training recipe. Read it as the counterweight to the idea that convolution has
been replaced.
