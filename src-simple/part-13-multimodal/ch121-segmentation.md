---
id: mm-segmentation
number: 121
part: XIII
tier: full
status: draft
requires: [mm-cv-fundamentals, mm-classification, mm-detection, dl-losses]
provides: [semantic-instance-panoptic, encoder-decoder-skip, boundary-versus-region,
           dice-loss, class-imbalance-geometry, promptable-segmentation,
           mask-quality-metrics]
citations: [ronneberger2015unet, he2017maskrcnn, kirillov2023sam, ravi2024sam2,
            lin2014coco, carion2020detr, lin2017focal]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

1. Tell apart the three kinds of segmentation: *semantic*, *instance* and
   *panoptic*. You will know them by the question each one answers.
2. Explain the *encoder–decoder with skips* (a network that shrinks the image,
   then grows it back, with shortcut wires in between). You will see it as the
   direct answer to {{eq:resolution-tension}}.
3. **Measure what the skip carries.** You will separate *boundary accuracy* (how
   well the edges are placed) from *region accuracy* (how well the inside is
   labelled). This matters because a single mean IoU (the usual overlap score)
   hides the whole effect.
4. Derive why per-pixel cross-entropy (the standard classification loss, applied
   to every pixel) fails under the class imbalance that segmentation's *geometry*
   creates.
5. Explain why inverse-frequency weighting (giving rare pixels a bigger weight) is
   a knob you have to tune, not a fix.
6. State what promptable segmentation ({{cite:kirillov2023sam}}) changed about the
   shape of the task.

## 2. Why This Matters

A box is a poor description of most things. A road is not rectangular. A tumour
is not rectangular. A person holding a bag is two boxes that overlap almost
entirely. *Segmentation* replaces the box with a per-pixel answer: for every
single pixel, it says what that pixel belongs to.

In doing so, it inherits the central tension of {{ch:mm-cv-fundamentals}}, in its
sharpest form: **the network must produce an output at full resolution, using
features computed at low resolution.** In plain words: to understand *what*
something is, the network shrinks the image. But to say *exactly where* its edges
are, it needs the full-size image back.

{{sec:9-practical-example}} measures what that costs. The surprising result is
about *where* the cost lands, not how large it is. Suppose you rebuild a mask (a
per-pixel yes/no map of an object) from a *stride-8 bottleneck*. That means a
version of the image shrunk so that each cell covers an 8-by-8 patch of pixels.
The overall IoU is **0.881**. IoU, short for *intersection over union*, measures
overlap: 1 is perfect, 0 is no overlap at all. So 0.881 looks respectable,
shippable, apparently fine.

But the IoU **at the boundary** is **0.498**. That is barely half. The rebuilt
mask is correct almost everywhere, and wrong exactly where the answer is decided:
at the edge. The overall number hides this. Interior pixels far outnumber
boundary pixels, and the interior was never in doubt.

The second measurement is about the loss (the number the network tries to make
small during training). In segmentation, the balance between classes is set by
geometry, not by how someone collected the dataset. A crack, a defect, a wire or
a lesion takes up a fraction of a per cent of its image. At a 0.3% foreground
fraction (the share of pixels that belong to the object), per-pixel cross-entropy
learns to output *background everywhere*. The IoU falls from **0.822 to 0.025**.
And this happens with the task's difficulty held exactly constant. Only the
balance changed.

The standard fix turns out not to be a fix. **Inverse-frequency weighting is
worse than plain cross-entropy at moderate imbalance**: 0.328 against 0.557. In
plain words: the popular remedy makes things worse in the very situation where
people most often use it.

{{maturity:ESTABLISHED}} Encoder–decoder segmentation.
{{maturity:MATURE}} Promptable, class-agnostic segmentation
({{cite:kirillov2023sam}}, {{cite:ravi2024sam2}}). This is a model you point at
something, and it cuts that thing out without knowing what it is. It has largely
replaced training a new segmenter for each new object type.

## 3. Prerequisites

You need these earlier chapters:

- {{ch:mm-cv-fundamentals}} for {{eq:resolution-tension}} and for the jump (the
  gap between neighbouring grid cells after downsampling). This chapter is that
  equation's answer in the form of an architecture.
- {{ch:mm-classification}} for the encoder (the part of the network that turns an
  image into compact features).
- {{ch:mm-detection}} for {{eq:iou}} and for the assignment problem (matching
  predictions to real objects). That problem returns here in instance form.
- {{ch:dl-losses}} for what a loss is allowed to be.

## 4. Intuitive Explanation

### Three tasks that sound like one

| Task | Question | "Two adjacent cars" |
|---|---|---|
| **semantic** | what class is each pixel? | one region labelled *car* |
| **instance** | which object is each pixel? | two regions, *car 1* and *car 2* |
| **panoptic** | both, for every pixel | two car instances plus labelled road, sky |

**The difference is not cosmetic. It decides the architecture.** Semantic
segmentation is just classification done once per pixel. It needs no idea of
"objects" at all. Instance segmentation must separate touching objects of the
same class. That is a *grouping* problem, and per-pixel classification cannot
express it. No labelling of individual pixels can tell one car apart from two
cars that touch. Every pixel just says "car".

In plain words: semantic segmentation colours in the picture; instance
segmentation also has to count.

That is why instance segmentation is usually built as detection plus a mask
({{cite:he2017maskrcnn}}). It borrows the machinery of {{ch:mm-detection}} to
answer "how many objects are there?". Then it draws a mask inside each answer.

### The U-shape, and what it is fixing

To label a pixel, you need two things that pull in opposite directions:

> **Context** — what is this region? This needs a large *receptive field* (the
> patch of the input that one output value can "see"). A large receptive field
> needs downsampling ({{eq:receptive-field}}).
>
> **Precision** — exactly which pixels? This needs full resolution, and
> downsampling destroys it.

The answer of {{cite:ronneberger2015unet}} is to do both, one after the other, and
then *reconnect* them. First you downsample to gain context. Then you upsample
to get the resolution back. Along the way, you carry the features from before
each downsampling step straight across, on **skip connections**. That way the
decoder (the half that grows the image back) has the fine detail at hand when it
draws the edge. Drawn on paper, this looks like a letter U, which is where the
name *U-Net* comes from.

The key thing to understand is what the skip is *not* doing. It is not making the
bottleneck better. **It routes around the bottleneck.** It carries high-resolution
evidence directly to the layer that needs it. The bottleneck cannot place an edge
more precisely than its own grid, however good it gets at recognising things.

Think of it like a map. A country-level map can tell you a city is "somewhere
here", but not which street. However clever you are, you cannot read a street
name off it. You need the street map, and the skip hands it over.

{{sec:9-practical-example}} turns this into an argument about information, not
about training. It measures the *best possible* rebuild from a bottleneck, which
no amount of training can beat. At stride 16, a decoder can only choose between
edge positions 16 pixels apart. For a small object, that gap is wider than the
object itself.

### Why mean IoU is the wrong number to watch

A large blob is mostly interior. You could get every boundary pixel wrong and the
overall IoU would stay high. The metric averages over pixels, and the pixels are
dominated by the part of the problem that was never hard.

{{sec:9-practical-example}} measures the gap directly: **0.881 overall against
0.498 at the boundary**. If you report only one number, you report the wrong one.
The model will look fine while being systematically unable to place an edge.

In plain words: it is like grading a drawing only by how much of the inside is
coloured. A child who colours the middle perfectly but scribbles over every line
still gets a high mark.

### The imbalance is geometric, and it is not a data problem

In ordinary classification, class imbalance comes from how the dataset was
collected. You can often fix it by collecting differently, for example by
gathering more photos of the rare class. In segmentation, imbalance is a
property of the *world*. A hairline crack in a bridge takes up 0.1% of its
photograph, no matter how many photographs you take.

At that ratio, a model that answers "background everywhere" is 99.9% correct per
pixel. That is a good solution to the loss you wrote, and a useless solution to
the problem you actually have. {{sec:9-practical-example}} shows cross-entropy
settling on exactly that answer.

**Dice attacks this at the level of structure.** The *Dice loss* is built only
from the overlap between the prediction and the target. True negatives
(background pixels correctly called background) appear nowhere in it. So adding
a million background pixels does not change the loss at all. That invariance
(the fact that it stays the same) is why Dice degrades gently where cross-entropy
collapses.

### Promptable segmentation changed the task

The contribution of {{cite:kirillov2023sam}} is worth splitting into two parts,
because the less-discussed part is the bigger one.

The first part is the model. It is *promptable*: you click a point or draw a box,
and you get a mask back. It is also **class-agnostic**: it segments *things*
without knowing what they are. It can cut out an object it has no name for.

That turns segmentation from something you train for each object type into
something you simply *call*, like a function. It pairs naturally with an
open-vocabulary classifier ({{ch:mm-clip}}), a model that can name almost
anything, which then says what the returned region is.

The second part is the **data engine**. The SA-1B dataset has a billion masks.
They were made by bootstrapping: the model being trained helped annotate the
data, the better data trained a better model, and so on in a loop. That loop is
arguably a bigger contribution than the architecture.

## 5. Formal Explanation

### 5.1 The three tasks, written down

Here is each task written as a function. Semantic segmentation maps an image to
one class label per pixel:

$$ \text{semantic: } f: \mathbb{R}^{H\times W\times 3} \to \{1..C\}^{H \times W} $$ (eq:semantic-seg)

$$ \text{instance: } f \to \big\{(m_i, c_i)\big\}_{i=1}^{n},\; m_i \in \{0,1\}^{H\times W},\; n \text{ unknown} $$ (eq:instance-seg)

Instance segmentation instead returns a list of (mask, class) pairs, and you do
not know in advance how long the list will be. So {{eq:instance-seg}} has the
same variable-length output as {{eq:detector-families}} in {{ch:mm-detection}}.
It inherits the same three difficulties and the same family of solutions.
**Semantic segmentation is a dense classification problem. Instance segmentation
is a set-prediction problem that happens to output masks.**

### 5.2 The resolution bound

Let the encoder reduce resolution by stride $s$. A decoder that rebuilds the
mask from the bottleneck alone can only place a boundary on the coarse grid. So
its expected boundary error is

$$ \mathbb{E}[\text{edge error}] \approx \tfrac{s}{4} \text{ pixels}, \qquad \text{IoU}_{\max} \approx 1 - \frac{\kappa\, s\, P}{A} $$ (eq:bottleneck-iou-bound)

for perimeter $P$, area $A$ and a shape constant $\kappa$. In plain words: on
average an edge lands about a quarter of a grid cell away from where it should
be. The bigger the grid cells, the bigger the error.

Two consequences follow, and both show up in the measurement:

- **The penalty scales with $P/A$**, the perimeter-to-area ratio. Large, compact
  objects are barely affected. Small or thin ones are destroyed. For a disc of
  radius $r$, $P/A \sim 1/r$. So halving the size roughly doubles the damage.
- **Structures thinner than $s$ can vanish entirely** when the network averages
  over areas. No decoder can bring them back, because the information is simply
  not in the bottleneck.

The skip connection removes the limit in {{eq:bottleneck-iou-bound}}. It does
this by making the full-resolution feature available to the decoder:

$$ \text{IoU}_{\max}^{\text{skip}} = 1 \quad\text{(information-theoretically)} $$ (eq:skip-removes-bound)

"Information-theoretically" here means: the information needed for a perfect
mask is present. Whether training actually reaches it is a separate question.

### 5.3 Why the aggregate metric hides it

Split the pixels into two groups. One is a *boundary band* $B$ of width $w$ (a
thin strip along the edge). The other is the *interior* $I$ (everything else):

$$ \text{IoU}_{\text{overall}} \approx \frac{|I| \cdot \text{acc}_I + |B| \cdot \text{acc}_B}{|I| + |B|}, \qquad \frac{|B|}{|I|} \approx \frac{wP}{A} $$ (eq:boundary-dilution)

For a large blob, $|B|/|I|$ is small, so $\text{acc}_B$ barely moves the
total. Boundary accuracy has almost no say in the final score.

**{{eq:boundary-dilution}} is the same dilution argument as
{{eq:chunk-dilution}} in {{ch:rag-chunking}}**, just in a different domain. In
both cases, an average over many easy items hides systematic failure on a few
hard ones.

The fix is to report $\text{acc}_B$ separately. You can use *boundary IoU* (IoU
measured only in the edge band), or a *boundary F-score* at some tolerance (how
many edge pixels land within a few pixels of the true edge).

### 5.4 Cross-entropy under geometric imbalance

For foreground fraction $\phi$, mean binary cross-entropy is

$$ \mathcal{L}_{\text{CE}} = -\phi\,\mathbb{E}_{+}[\log p] - (1-\phi)\,\mathbb{E}_{-}[\log(1-p)] $$ (eq:ce-imbalance)

Read it as two terms. The first averages the loss over foreground pixels and
weights it by their share. The second does the same for background pixels.

The gradient contributions (how hard each group pushes on the model during
training) come in the ratio $\phi : (1-\phi)$. So at $\phi =
0.003$ the background outvotes the foreground **332 to 1**. Picture a vote
where 332 people say "background" for every one person who says "object".

The all-background predictor gets a loss of $-\phi \log \epsilon$, which is
bounded (it cannot blow up), and a pixel accuracy of $1 - \phi$. Here epsilon is
the tiny probability the model gives to the foreground. By every quantity the
loss can see, that is an excellent local optimum (a resting point that looks
best from where the model stands).

**Nothing is broken.** {{eq:ce-imbalance}} is being minimised correctly. It is
just not the objective anyone wanted.

### 5.5 Dice

The Dice loss compares the soft prediction (each pixel's probability) with the
true mask:

$$ \mathcal{L}_{\text{Dice}} = 1 - \frac{2\sum_i p_i y_i}{\sum_i p_i + \sum_i y_i} $$ (eq:dice)

Here the sum of p times y is the soft overlap. The two sums underneath are the
total predicted foreground and the total true foreground.

Note what is missing: $\sum_i (1-p_i)(1-y_i)$, the true negatives. So

$$ \frac{\partial \mathcal{L}_{\text{Dice}}}{\partial(\text{number of background pixels})} = 0 $$ (eq:dice-invariance)

**{{eq:dice-invariance}} is the whole reason Dice works here.** It is built into
the structure, not a correction someone tuned. Dice is a soft version of the
*F1 score* (a standard score that balances precision and recall). F1, like IoU,
ignores true negatives by design.

In plain words: Dice only looks at the object and the prediction. It does not
care how big the empty background is, so a huge background cannot drown it out.

### 5.6 Weighted cross-entropy is a knob, not a fix

Reweighting positives by $1/\phi$ makes the gradient contributions equal.
Each foreground pixel now counts as much as all its background neighbours put
together. But making them equal is not the same as making the result best. It
pushes the model's *operating point* (where it draws the line between yes and
no) toward predicting foreground, and

$$ \text{recall} \nearrow, \qquad \text{precision} \searrow, \qquad \text{IoU} = \frac{\text{TP}}{\text{TP}+\text{FP}+\text{FN}} \text{ can fall} $$ (eq:weighting-overshoot)

In words: *recall* goes up (you miss fewer real object pixels), *precision* goes
down (more of your "object" pixels are actually background), and IoU can fall.

{{sec:9-practical-example}} measures exactly this. Weighted CE scores **0.328
against plain CE's 0.557** at a 3% foreground fraction. That is *worse*. It has
swapped a recall failure (missing the object) for a precision failure (painting
too much). The correct weight is neither 1 nor $1/\phi$. It is a value specific
to your dataset that you have to tune, and tune again whenever the balance
drifts.

## 6. Mathematical Foundation

### 6.1 The perimeter-to-area argument, worked

For a disc of radius $r$: $A = \pi r^2$, $P = 2\pi r$, so $P/A = 2/r$. With a
boundary band of half-width $w$ (so the band is w pixels on each side of the
edge):

$$ \frac{|B|}{A} \approx \frac{2wP}{A} = \frac{4w}{r} $$ (eq:band-share)

At $w = 2$: a radius-34 blob has a band share $8/34 = 0.24$, and a radius-12
blob has $8/12 = 0.67$. So about a quarter of the large blob is "edge", but about
two thirds of the small one is.

The measured values are **0.334** and **0.938**. They are a little larger because
they were computed on wobbly shapes, not perfect discs, and a wobbly edge is
longer.

**The small object is almost entirely boundary.** So the hiding effect of
{{eq:boundary-dilution}} works in reverse there. For a small object, the overall
metric *is* the boundary metric. It falls to 0.464 at stride 16, while the large
blob still reads 0.773.

### 6.2 What stride 16 means for a small object

A radius-12 blob is 24 pixels across. At stride 16, the decoder places edges on
a 16-pixel grid. So the whole object spans between one and two grid cells. The
best available rebuild is a square of 16 or 32 pixels on a side, against a
roughly circular target of diameter 24:

$$ \text{IoU} \approx \frac{\min(A_{\text{sq}}, A_{\text{circ}})}{\max(A_{\text{sq}}, A_{\text{circ}})} \approx \frac{256}{452} \approx 0.57 $$ (eq:small-object-stride)

The measured value is 0.464. The difference comes from alignment: the grid is
not centred on the object. **Geometry alone sets the order of magnitude**, before
any network exists. In plain words: you can predict the ceiling with a pencil and
paper.

> **MATH NOTE:** This is why "just train longer" and "use a bigger model" do not
> help small-object segmentation. The fixes that work are all about resolution:
> keep a higher-resolution branch, use skips, use *dilation* (spreading out a
> filter's taps) instead of stride ({{ch:mm-cv-fundamentals}}), or run at a larger
> input size. {{eq:bottleneck-iou-bound}} is a limit on the architecture, not on
> the training.

### 6.3 The imbalance ratio, worked

At $\phi = 0.003$ the ratio of background to foreground gradient is $(1-\phi)/\phi =
332$. For the foreground to move the model's parameters against the background
majority, each foreground pixel's gradient must be bigger than the *average*
background gradient by that factor.

Early in training, $p \approx 0.5$ everywhere. The model is unsure about every
pixel. So per-pixel gradients are about the same size, and the background wins
332 to 1. The model drives its bias $b$ strongly negative, so $p \to 0$
everywhere. The foreground gradient per foreground pixel is now
$|p - y| \to 1$, its largest possible size. But it is still outnumbered.

The measured escape rate confirms it. The fraction of pixels that cross-entropy
calls foreground goes **0.2910, 0.0899, 0.0219, 0.0029, 0.0001** across the sweep.
That is the model gradually deciding the class does not exist.

## 7. Internal Mechanics

```mermaid {#fig:unet caption="The U-shape, drawn to show what each path carries. The bottom of the U has the context and cannot localise below its own grid (eq:bottleneck-iou-bound); the skips carry the resolution the encoder discarded straight to the decoder layer that needs it (eq:skip-removes-bound). The skip is not improving the bottleneck — it is routing around it."}
flowchart TB
    I["image H x W"] --> E1["enc /2"] --> E2["enc /4"] --> E3["enc /8"] --> B["bottleneck /16<br/>large receptive field,<br/>coarse grid"]
    B --> D3["dec /8"] --> D2["dec /4"] --> D1["dec /2"] --> O["mask H x W"]
    E3 -.->|"skip: full detail<br/>at this resolution"| D3
    E2 -.->|"skip"| D2
    E1 -.->|"skip"| D1
    B -.->|"answers WHAT"| B
    E1 -.->|"answers WHERE"| E1
```

### 7.1 Getting resolution back: three mechanisms

| Mechanism | What it does | Cost |
|---|---|---|
| skip connections | carry fine features across | memory for stored activations |
| dilated convolution | field without stride ({{ch:mm-cv-fundamentals}}) | compute at full resolution |
| learned upsampling | transposed conv | checkerboard artefacts if stride and kernel mismatch |
| higher input resolution | avoid the problem | quadratic compute |

**All four mechanisms pay a price to escape {{eq:bottleneck-iou-bound}}.** The
right mix depends on your $P/A$ distribution. That is, it depends on how thin
and small your objects are. You can measure that from your labels before you
choose.

### 7.2 Instance segmentation, and where the assignment problem returns

There are two families, and they are the families from {{ch:mm-detection}}
again.

**Detect then segment** ({{cite:he2017maskrcnn}}). First get boxes, then segment
inside each box. It is simple. It also inherits detection's failure in crowds:
{{eq:crowd-ambiguity}} deletes an object when boxes overlap heavily, and the
mask disappears with it.

**Mask-level set prediction.** Predict $N$ masks and match them one-to-one with
the true objects, exactly as in {{eq:set-prediction}}. There is no NMS
(*non-maximum suppression*, the step that throws away duplicate boxes). The
matching cost uses mask overlap instead of box IoU. This is where the
contribution of {{cite:carion2020detr}} ended up mattering most.

### 7.3 SAM's shape, and what it is not

SAM has three parts:

1. A heavy image encoder that runs **once** per image.
2. A light prompt encoder that turns your click or box into numbers.
3. A light mask decoder that runs **once per prompt**.

That split is what makes interactive use practical. The expensive part is paid
once and then shared across every click. In plain words: SAM studies the photo
once, slowly, and then answers each of your clicks quickly.

Two limits are worth spelling out, because people often miss them:

- **It does not know what things are.** It is class-agnostic by design. If you
  need a label, pairing it with a classifier is your job.
- **A point prompt is ambiguous by nature.** A click on a shirt could mean the
  shirt, the person, or the whole group. So the model returns *several* masks,
  each with a confidence score. If you only use the top one, you silently throw
  away the disambiguation the model was built to give you.

## 8. Implementation

```python {tier=A name=what-skips-carry}
"""What skip connections are actually for, and why mean IoU hides it.

ch:mm-cv-fundamentals stated the tension every dense-prediction task has: context
wants downsampling and localisation wants resolution (eq:resolution-tension).
cite:ronneberger2015unet's answer is to do both -- downsample for context, then
upsample, and carry the high-resolution detail across on skip connections.

This listing measures what that carrying is worth. Nothing is trained: the
question is what an encoder-decoder CAN represent, and the answer without skips
is bounded by the information surviving the bottleneck
(eq:bottleneck-iou-bound). An upper bound is a stronger statement than a trained
result, because no amount of training beats it.

The measurement is split into interior pixels and boundary pixels, because
reporting one number for both is exactly how this effect stays invisible.
"""
import numpy as np

rng = np.random.default_rng(29)

H = 128
N_SHAPE = 200


def make_mask(radius, thin=False):
    """A blob, optionally with a thin protrusion -- the structure that dense
    prediction is asked for and that a coarse grid cannot hold."""
    yy, xx = np.mgrid[0:H, 0:H]
    cy, cx = rng.uniform(0.35 * H, 0.65 * H, size=2)
    # A wobbly blob: radius modulated by a few Fourier components.
    ang = np.arctan2(yy - cy, xx - cx)
    r = radius * (1.0 + 0.18 * np.sin(3 * ang + rng.uniform(0, 6))
                  + 0.12 * np.sin(5 * ang + rng.uniform(0, 6)))
    m = ((yy - cy) ** 2 + (xx - cx) ** 2) <= r ** 2
    if thin:
        w = max(int(radius * 0.12), 1)
        y0 = int(np.clip(cy, 0, H - 1))
        m[max(y0 - w, 0):y0 + w, :] = True
    return m


def downsample(mask, s):
    """Area-average to a coarse grid: what the encoder's bottleneck retains."""
    h = H // s
    return mask.reshape(h, s, h, s).mean(axis=(1, 3))


def upsample(coarse, s):
    """Nearest-neighbour expansion, thresholded -- the best a decoder can do
    from the bottleneck alone."""
    return np.repeat(np.repeat(coarse, s, axis=0), s, axis=1) >= 0.5


def boundary_band(mask, width=2):
    """Pixels within `width` of the mask edge, found by comparing the mask with
    shifted copies of itself."""
    edge = np.zeros_like(mask)
    for dy in range(-width, width + 1):
        for dx in range(-width, width + 1):
            edge |= (np.roll(np.roll(mask, dy, 0), dx, 1) != mask)
    return edge


def iou(a, b, where=None):
    if where is not None:
        a, b = a & where, b & where
    inter = float((a & b).sum())
    union = float((a | b).sum())
    return inter / union if union else 1.0


print(f"{H}x{H} masks. Every row is the BEST a decoder could do from the")
print("bottleneck alone. Nothing is trained, so these are upper bounds that no")
print("amount of training beats. WITH a skip connection the full-resolution "
      "evidence is available directly, so that column would read 1.000 in "
      "every row and is omitted -- the question is what the "
      "bottleneck-only path has already thrown away." + chr(10))
print(f"{'object':<16}{'stride':>8}{'overall IoU':>14}{'boundary IoU':>15}"
      f"{'band/object':>14}{'overall hides':>15}")
print("-" * 82)

for label, radius, thin in (("large blob", 34, False),
                            ("small blob", 12, False),
                            ("blob + thin bar", 30, True)):
    for s in (4, 8, 16):
        ov, bd, frac = [], [], []
        for _ in range(N_SHAPE):
            m = make_mask(radius, thin)
            rec = upsample(downsample(m, s), s)
            band = boundary_band(m)
            ov.append(iou(m, rec))
            bd.append(iou(m, rec, where=band))
            frac.append(float(band.sum()) / max(float(m.sum()), 1.0))
        o, b = float(np.mean(ov)), float(np.mean(bd))
        print(f"{label:<16}{s:>8}{o:>14.3f}{b:>15.3f}{np.mean(frac):>14.3f}"
              f"{o - b:>15.3f}")

print("""
Read the last column first, because it is the reason this measurement is split.
Overall IoU and boundary IoU are not close, and the gap is the amount of error
that a single reported mean IoU is concealing. For a large blob at stride 8, the
overall number stays high while the boundary number is far lower -- the
reconstruction is correct almost everywhere and wrong exactly where the answer is
decided.

The mechanism is a counting argument, not a modelling one (eq:boundary-dilution).
A large blob is mostly interior: the boundary band is a third of its pixels, so
getting every boundary pixel wrong still leaves overall IoU respectable. Mean IoU
averages over pixels, and pixels are dominated by the easy part of the problem.

Now read down each block. Increasing the stride makes both numbers worse, and it
makes the boundary number worse much faster, because the reconstruction can only
place an edge on a multiple of the stride. At stride 16 the decoder is choosing
between edges 16 pixels apart -- for a blob of radius 12 that is larger than the
object.

Compare the three blocks and the pattern sharpens. The band/object column is the
explanation: it is 0.334 for the large blob and 0.938 for the small one, so the
small blob is almost ENTIRELY boundary and there is no easy interior to dilute
its errors. Its overall IoU therefore falls to 0.464 at stride 16 where the large
blob still reads 0.773. And the thin bar is the worst case: a structure narrower
than the stride is erased by area-averaging, so no decoder recovers it, however
deep.

That is what the skip connection buys, and it explains why the U-shape is drawn
the way it is. The bottleneck answers WHAT -- it has the context, the receptive
field, the semantics. It cannot answer WHERE to a precision finer than its own
grid, and eq:resolution-tension says making it finer costs the context that made
it useful. The skip does not improve the bottleneck. It routes around it, carrying
the high-resolution evidence directly to the layer that has to draw the edge.

The practical consequence is a reporting rule. Report boundary IoU separately, or
a boundary F-score, because the aggregate is dominated by interior pixels that
were never in doubt -- and it will tell you a segmentation model is fine while it
is systematically unable to place an edge.""")
```

The first listing is about what the architecture *can* represent. The second is
about whether the loss will *ask* for it.

```python {tier=A name=dice-versus-cross-entropy}
"""Class imbalance in segmentation, and why cross-entropy quietly gives up.

Segmentation is per-pixel classification, so the obvious loss is per-pixel
cross-entropy. It has a failure mode that does not appear in ordinary
classification, because segmentation's class balance is set by GEOMETRY: a tumour,
a crack, a defect, or a thin wire occupies a tiny fraction of its image, and the
fraction can be 1% or 0.1% without anything being unusual.

At that ratio, predicting "background" everywhere is already 99% accurate and has
low cross-entropy (eq:ce-imbalance). The all-background solution is a good local
optimum, and the gradient pointing away from it is outnumbered.

The Dice loss (eq:dice) is built from overlap rather than from per-pixel
correctness, so it is invariant to how much background there is
(eq:dice-invariance). This listing trains the same model with each loss across a
sweep of foreground fractions, and reports IoU -- which is what anyone actually
cares about.
"""
import numpy as np

rng = np.random.default_rng(37)

N_PIX, D = 4000, 12
STEPS, LR = 700, 0.5
N_TRIAL = 5


def make_task(fg_frac, sep=3.0):
    """Per-pixel features. Foreground pixels are shifted along one direction by
    `sep` -- the same separability at every foreground fraction, so the only
    thing changing down the sweep is the CLASS BALANCE."""
    y = (rng.random(N_PIX) < fg_frac).astype(float)
    w_true = rng.normal(size=D)
    w_true /= np.linalg.norm(w_true)
    X = rng.normal(size=(N_PIX, D)) + sep * y[:, None] * w_true[None, :]
    return X, y


def sigmoid(z):
    return 1.0 / (1.0 + np.exp(-np.clip(z, -30, 30)))


def train(X, y, loss, steps=STEPS):
    w, b = np.zeros(D), 0.0
    for _ in range(steps):
        p = sigmoid(X @ w + b)
        if loss == "ce":
            # dL/dz for mean binary cross-entropy.
            gz = (p - y) / len(y)
        elif loss == "weighted-ce":
            # Positives reweighted by the inverse class frequency.
            pos = max(y.mean(), 1e-6)
            wt = np.where(y > 0, 1.0 / pos, 1.0 / (1.0 - pos))
            gz = wt * (p - y) / len(y)
        else:
            # eq:dice, soft form: 1 - 2<p,y> / (sum p + sum y).
            num, den = 2.0 * (p * y).sum(), p.sum() + y.sum() + 1e-8
            gz = -((2.0 * y * den - num) / den ** 2) * p * (1 - p)
        w -= LR * (X.T @ gz)
        b -= LR * gz.sum()
    return w, b


def iou_of(X, y, w, b, thr=0.5):
    pred = sigmoid(X @ w + b) >= thr
    t = y > 0
    union = float((pred | t).sum())
    return float((pred & t).sum()) / union if union else 1.0


FRACTIONS = (0.30, 0.10, 0.03, 0.01, 0.003)
LOSSES = ("ce", "weighted-ce", "dice")

print(f"{N_PIX} pixels, {D} features, identical class separability in every row.")
print("Only the foreground fraction changes.\n")
print(f"{'foreground':>11}{'':>3}" + "".join(f"{L + ' IoU':>16}" for L in LOSSES)
      + f"{'CE predicts fg':>17}")
print("-" * 79)

for f in FRACTIONS:
    scores = {L: [] for L in LOSSES}
    ce_rate = []
    for _ in range(N_TRIAL):
        X, y = make_task(f)
        for L in LOSSES:
            w, b = train(X, y, L)
            scores[L].append(iou_of(X, y, w, b))
            if L == "ce":
                ce_rate.append(float((sigmoid(X @ w + b) >= 0.5).mean()))
    print(f"{f:>11.3f}{'':>3}"
          + "".join(f"{np.mean(scores[L]):>16.3f}" for L in LOSSES)
          + f"{np.mean(ce_rate):>17.4f}")

print("""
Read the last column alongside the first. As the foreground fraction falls,
cross-entropy stops predicting foreground at all -- the share of pixels it calls
positive goes 0.2910, 0.0899, 0.0219, 0.0029, 0.0001, and its IoU follows it
down: 0.822 to 0.025, a factor of thirty-three.

Nothing about the problem got harder. The separability is identical in every row
-- the same feature shift, the same noise, the same pixel count. The only thing
that changed is how many pixels are foreground, and cross-entropy responded by
abandoning the class it was asked to find.

That is eq:ce-imbalance behaving as written rather than misbehaving. Mean
cross-entropy averages over pixels, so at a 0.3% foreground fraction the
background terms outnumber the foreground terms three hundred to one. The
all-background predictor already scores 99.7% pixel accuracy at a low loss, and
the gradient pulling toward the foreground is averaged against three hundred
pulling the other way. The optimiser is not failing; it is succeeding at the
objective it was given, and the objective was the wrong one.

Now the weighted-cross-entropy column, which is the standard first response and
does not behave the way the standard advice implies. At moderate imbalance it is
WORSE than plain cross-entropy -- 0.328 against 0.557 at a 3% foreground, and
0.134 against 0.300 at 1%. Reweighting the positive term by the inverse class
frequency does stop the model ignoring the foreground, and it overshoots: the
model now over-predicts foreground, precision falls, and IoU falls with it
(eq:weighting-overshoot). The fix has traded a recall failure for a precision
failure and kept the same shape of problem.

It only overtakes plain cross-entropy in the last row, where plain CE has
collapsed entirely. So inverse-frequency weighting is not a solution to imbalance,
it is a knob that moves the operating point, and the correct weight is neither 1
nor 1/frequency but something dataset-specific that has to be tuned and re-tuned
as the balance drifts.

Dice needs no such constant. It is built from the OVERLAP between prediction and
target (eq:dice), and true negatives appear nowhere in it -- adding a million
background pixels changes the loss not at all. That invariance is structural, and
it shows: 0.821 down to 0.368 across a hundredfold change in class balance, a
factor of 2.2 against cross-entropy's 33. Dice degrades; cross-entropy collapses.

The transferable rule: when the metric you care about is defined by overlap,
optimising per-pixel correctness is optimising a proxy -- and the proxy diverges
from the metric exactly as the class becomes rare, which is exactly the regime
that made anyone build the model.""")
```

## 9. Practical Example

**What the skip carries.** Rebuilding from a stride-8 bottleneck gives overall
IoU **0.881** and boundary IoU **0.498**. That is a gap of **0.383**, and a
single reported mean IoU hides it completely. Nothing here is trained, so this
is an upper limit. {{eq:bottleneck-iou-bound}} is a fact about the architecture
that no training can beat.

The mechanism is {{eq:boundary-dilution}}. The band/object column (the share of
each object that lies in the edge band) makes it explicit: **0.334** for the
large blob and **0.938** for the small one.

**The small object is almost entirely boundary.** It has no easy interior to
water down its errors. That is why its overall IoU falls to **0.464** at stride
16, while the large blob still reads **0.773**. {{eq:band-share}} predicted 0.24
and 0.67 for perfect discs. The measured 0.334 and 0.938 are larger because the
shapes are wobbly. What matters is the ordering: small objects suffer far more.

**And the thin bar cannot be recovered.** Area-averaging erases any structure
narrower than the stride. The information is not in the bottleneck at all. More
depth does not help; only more resolution does.

> **IMPORTANT:** This is why "train longer" and "use a bigger model" do not fix
> small-object segmentation. {{eq:small-object-stride}} puts the best possible
> IoU at roughly 0.57 for a 24-pixel object on a 16-pixel grid, **from geometry
> alone**, before any network exists. The interventions that work are all about
> resolution: skips, dilation instead of stride, a higher-resolution branch, or a
> larger input.

**What the loss will ask for.** Here the *separability* (how easy the object is
to tell apart from the background) is held exactly constant. Only the class
balance changes. Cross-entropy's IoU falls **0.822 → 0.025**, a factor of
**33**. The share of pixels it calls foreground goes **0.2910 → 0.0001**. The
model has learned that the class does not exist.

{{eq:ce-imbalance}} is being minimised correctly. At $\phi = 0.003$ the
background outvotes the foreground **332 to 1**, and "background everywhere" is
99.7% correct per pixel. **The optimiser is succeeding at an objective nobody
wanted.** In plain words: the student aced the test, but the test was the wrong
one.

**And the standard fix is not a fix.** Inverse-frequency weighting scores
**0.328 against plain cross-entropy's 0.557** at a 3% foreground fraction, and
**0.134 against 0.300** at 1%. It is *worse in both*. This is
{{eq:weighting-overshoot}} in action. Weighting stops the model ignoring the
foreground, but it overshoots into over-predicting it. It trades a recall
failure for a precision failure. It only wins in the last row, where plain CE
has already collapsed.

**Dice needs no tuning constant.** By {{eq:dice-invariance}}, true negatives are
absent from the loss, so the amount of background does not matter by
construction. Dice goes **0.821 → 0.368** across a hundredfold change in
balance. That is a drop by a factor of **2.2**, against cross-entropy's 33.
**Dice degrades; cross-entropy collapses.**

## 10. Production Considerations

**Report boundary IoU separately** from overall IoU, every time. The overall
number is dominated by pixels that were never in doubt.

**Measure the $P/A$ distribution of your objects from the labels** before you
choose a stride. You can compute {{eq:bottleneck-iou-bound}} in advance.

**Use Dice, or Dice combined with cross-entropy**, whenever the foreground is
below roughly 10% of pixels. The combination is common because CE gives
better-calibrated probabilities (its confidence numbers mean what they say) and
Dice gives the invariance to background.

**Do not reach for inverse-frequency weighting by default.** If you use
weighting, tune the weight, and check it again when the data changes.

**Never resize away thin structures.** A wire two pixels wide at native
resolution does not exist at half resolution, and no model can bring it back.

**Prefer SAM plus a classifier over training a segmenter** for a new object
type, unless you have a specific reason not to. It is usually faster and better.

**Use all of SAM's masks.** A point prompt is ambiguous by design. Taking only
the top mask throws away the disambiguation.

**Check that the train and evaluation resize paths match.** If images and masks
are resized with different interpolation, the masks shift slightly. That is a
common, silent loss of a few points.

## 11. Common Mistakes

**Reporting only mean IoU.** This is the chapter's headline mistake.

**Using per-pixel cross-entropy on a 1% foreground class.**

**Assuming inverse-frequency weighting fixes imbalance.** It measured worse than
plain CE at moderate imbalance.

**Downsampling before segmenting**, and then wondering where the thin structures
went.

**Using semantic segmentation where you need instances.** No pixel labelling can
separate two touching cars.

**Interpolating masks with bilinear resizing and thresholding at 0.5** without
checking how far this shifts the boundary.

**Ignoring SAM's ambiguity outputs** (its extra masks).

## 12. Failure Modes

**Boundary blur.** Symptom: masks look right at a glance but are always a few
pixels off. Cause: {{eq:bottleneck-iou-bound}}. Detect it with boundary IoU.

**Thin-structure erasure.** Symptom: wires, cracks or catheters are missing
entirely. Cause: the stride is wider than the structure. You cannot fix this
later in the pipeline.

**All-background collapse.** Symptom: the training loss looks excellent, but IoU
is zero. Cause: {{eq:ce-imbalance}}. Detect it by logging the predicted
foreground fraction. That is the single most useful number to watch while
training a segmenter.

**Over-prediction after reweighting.** Symptom: recall is high, precision is
poor, and IoU is still bad. Cause: {{eq:weighting-overshoot}}.

**Instance merging.** Symptom: touching objects of the same class become one.
Cause: a semantic architecture used for an instance task.

**Checkerboard artefacts.** Symptom: a regular grid pattern in the masks. Cause:
a *transposed convolution* (a learned upsampling layer) whose stride does not
divide its kernel size evenly, so some output pixels get more input than others.

**Class leakage at boundaries.** Symptom: a thin halo of the wrong class around
every object. This is the boundary band failing systematically. You only see it
if you look at the boundary separately.

## 13. Alternatives

| Approach | Trades away | When it wins |
|---|---|---|
| U-Net and descendants | nothing much | the default for semantic segmentation |
| dilated/atrous networks | compute at full resolution | when memory allows and boundaries matter |
| Mask R-CNN ({{cite:he2017maskrcnn}}) | crowd robustness | instances, when detection already works |
| mask set prediction | convergence speed | crowded instance scenes |
| SAM + classifier ({{cite:kirillov2023sam}}) | class knowledge, latency | novel object types, no labels |
| SAM 2 ({{cite:ravi2024sam2}}) | — | video, and faster than SAM on images |
| classical (watershed, graph cuts) | semantics | high-contrast, well-specified domains |

**The last row is not a joke.** Think of a controlled imaging setup, such as
microscopy, or factory inspection with fixed lighting. There, a classical
thresholding pipeline can beat a neural network. It runs in microseconds, and a
human can debug it.

## 14. Evaluation

**Boundary IoU or boundary F-score, reported separately.** Given
{{eq:boundary-dilution}}, this is not optional.

**IoU per class, and per object size.** The mean over classes hides rare
classes. The mean over sizes hides {{eq:bottleneck-iou-bound}}.

**Predicted foreground fraction during training.** It is the earliest warning
of {{eq:ce-imbalance}} collapse.

**For instances, use panoptic quality or mask AP** (average precision computed
on masks), not semantic IoU. They measure different things, and semantic IoU
cannot see two objects merged into one.

**Evaluate at native resolution.** Evaluating on shrunk masks measures a
different, easier problem.

**Count connected components** (separate blobs in the mask) and compare with the
expected number of instances. It is a cheap check that catches merging and
fragmentation (one object split into pieces).

## 15. Advanced Concepts

**Boundary-aware losses.** {{maturity:MATURE}} These weight the loss by distance
to the boundary. They attack {{eq:boundary-dilution}} in the objective, not only
in the metric. It works, and it needs the same care as any reweighting
({{eq:weighting-overshoot}}).

**Panoptic segmentation as unified set prediction.** {{maturity:MATURE}}
{{eq:instance-seg}} and {{eq:semantic-seg}} become one problem once both are
written as predicting a set of masks with labels. That is why architectures
descended from {{cite:carion2020detr}} now do all three tasks with one head.

**The data engine.** {{maturity:EMERGING}} The billion masks of SA-1B came from
bootstrapping annotation with the model being trained.
**That loop, not the architecture, is the idea you can take elsewhere.** It
applies wherever labels are the bottleneck.

**Segmentation as a general interface.** {{maturity:EMERGING}} A class-agnostic
segmenter is a *region proposer* (a tool that suggests "look here") for anything
downstream: a VLM ({{ch:mm-vlms}}), a retrieval system ({{ch:mm-multimodal-rag}}),
or an image editor. The mask is becoming a basic building block rather than a
final output.

**Temporal propagation.** {{maturity:EMERGING}} The streaming memory of
{{cite:ravi2024sam2}} turns tracking into a segmentation prompt instead of a
separate task. You mark an object once and the model follows it through the
video. {{ch:mm-video-audio}} takes this up.

## 16. Connection to Previous Chapters

{{eq:resolution-tension}} from {{ch:mm-cv-fundamentals}} is the problem this
chapter exists to solve. Its jump is what {{eq:bottleneck-iou-bound}} turns into
a limit on quality.

The encoder from {{ch:mm-classification}} is the left arm of the U. The wire in
{{eq:residual-block}} is the same idea as the skip at a different scale: both
route information around a step that loses information.

From {{ch:mm-detection}}, {{eq:iou}} defines correctness here too,
{{eq:set-prediction}} solves instance assignment, and {{eq:crowd-ambiguity}} is
inherited whole by detect-then-segment.

{{eq:boundary-dilution}} is {{eq:chunk-dilution}} from {{ch:rag-chunking}} in a
new domain.

Looking forward: {{ch:mm-clip}} supplies the class knowledge that SAM lacks, and
{{ch:mm-video-audio}} extends masks through time.

## 17. Exercises

1. Derive {{eq:band-share}} for a disc. Check it against the measured
   band/object values for radius 34 and 12.
2. Use {{eq:bottleneck-iou-bound}} to predict the overall IoU for a radius-20
   blob at stride 8. Then check your prediction by adding that blob to
   `what-skips-carry`.
3. In the same listing, replace nearest-neighbour upsampling with bilinear. How
   much of the boundary gap closes? Why not all of it?
4. Add a structure two pixels wide. At what stride does it disappear entirely?
5. Derive the gradient of {{eq:dice}}. Show that it does not depend on the number
   of true negatives.
6. In `dice-versus-cross-entropy`, sweep the positive weight from 1 to $1/\phi$
   at a 3% foreground fraction. Where is the IoU-optimal weight? Is it at either
   end?
7. Combine Dice and cross-entropy with a mixing coefficient and sweep it. Does
   the combination beat both?
8. Take a segmentation model you use. Report boundary IoU and overall IoU
   separately, plus the predicted foreground fraction. Which of the modes in
   {{sec:12-failure-modes}} do you have?

## 18. Interview Questions

1. Tell apart semantic, instance and panoptic segmentation.
2. Why can semantic segmentation not separate two touching cars?
3. What problem do skip connections solve? What would happen without them?
4. Why is mean IoU a misleading metric? What would you report instead?
5. Why does cross-entropy fail on a 1% foreground class?
6. Why does Dice not care how much background there is?
7. Is inverse-frequency weighting a fix for imbalance? Justify your answer.
8. Your model misses thin structures entirely. Diagnose the cause, and say what
   will not help.
9. What did SAM change about how segmentation systems are built?
10. Why does a point prompt produce several masks?

## 19. Research Questions

1. {{eq:bottleneck-iou-bound}} limits a decoder that uses only the bottleneck.
   What is the matching limit with skips at strides $\{2,4,8\}$? Does it explain
   the benefit seen at each level?
2. {{eq:weighting-overshoot}} says the best positive weight lies somewhere in
   between the extremes. Is there a principled way to estimate it from the
   foreground fraction and the separability?
3. Dice degrades from 0.821 to 0.368 across the sweep. Which loss, if any, is
   truly unaffected by class balance when separability is fixed?
4. The SA-1B data engine produced a billion masks. In general, when does
   annotation with a model in the loop converge, rather than amplify its own
   mistakes?
5. Boundary metrics need a tolerance. Is there a tolerance-free measure of mask
   quality that tracks how well downstream tasks perform?

## 20. Chapter Summary

Segmentation replaces the box with a per-pixel answer. It inherits
{{eq:resolution-tension}} in its sharpest form: **full-resolution output from
low-resolution features.**

**The encoder–decoder with skips is the direct response**, and you can measure
what the skip carries. Rebuilding from a stride-8 bottleneck gives overall IoU
**0.881** and boundary IoU **0.498**. Nothing is trained, so
{{eq:bottleneck-iou-bound}} is a limit on the architecture that training cannot
beat. **The skip does not improve the bottleneck; it routes around it.**

**The overall metric hides the whole effect.** By {{eq:boundary-dilution}},
interior pixels outnumber boundary pixels and were never in doubt. The
band/object share is **0.334** for a large blob and **0.938** for a small one.
That is why the small object's overall IoU falls to **0.464** at stride 16, while
the large one still reads 0.773. A small object has no interior to hide behind.
**Report boundary IoU separately, or you will not see this.**

**Structures thinner than the stride cannot be recovered.** The information is
not in the bottleneck, so more depth does not help.
{{eq:small-object-stride}} sets the ceiling from geometry alone. Only
interventions that raise resolution work.

**Class imbalance in segmentation comes from geometry, not from how data was
collected.** With separability held constant, cross-entropy's IoU fell
**0.822 → 0.025** as the foreground went from 30% → 0.3%. The fraction of pixels
it called foreground fell to **0.0001**. {{eq:ce-imbalance}} is being minimised
correctly (the background outvotes the foreground 332 to 1), and it is the wrong
objective.

**The standard fix does worse.** Inverse-frequency weighting measured **worse
than plain cross-entropy** at moderate imbalance (0.328 against 0.557). That is
because {{eq:weighting-overshoot}} trades a recall failure for a precision
failure. It is a knob, not a solution.

**Dice's invariance is built into its structure** ({{eq:dice-invariance}}): true
negatives are absent from the loss. It degrades by a factor of **2.2** where
cross-entropy collapses by **33**.

**And {{cite:kirillov2023sam}} changed the shape of the task.** Segmentation
became something you *prompt* rather than something you train. It is
class-agnostic by design, and you pair it with a classifier for the meaning. The
data engine that produced its billion masks is arguably the bigger contribution,
and the idea works anywhere labels are the bottleneck.

## 21. Further Reading

- {{cite:ronneberger2015unet}} for the architecture. As you read it, notice how
  much of the paper is about *data augmentation* (making extra training examples
  by flipping, warping and shifting images). The skips are the famous part, but
  they were not the only contribution.
- {{cite:he2017maskrcnn}} for instance segmentation and for RoIAlign. RoIAlign is
  a lesson in how much a single rounding operation can cost.
- {{cite:kirillov2023sam}} for promptable segmentation. Read Section 4 for the
  data engine; that is the part worth stealing.
- {{cite:ravi2024sam2}} for the video extension. Note that it is faster on single
  images than the model before it.
- {{cite:carion2020detr}} again, because mask set prediction is where its
  contribution mattered most.
- {{cite:lin2017focal}} for the other standard response to {{eq:ce-imbalance}}
  (the *focal loss*), and {{cite:lin2014coco}} for the mask conventions that
  every number in this chapter inherits.
