---
id: mm-vit
number: 122
part: XIII
tier: full
status: draft
requires: [mm-cv-fundamentals, mm-classification, tf-scaled-dot-product,
           tf-positional, tf-complexity]
provides: [patchification, patch-compression-ratio, vit-cost-model,
           position-embeddings-for-images, prior-as-data-equivalence,
           invariance-forbids, hybrid-architectures]
citations: [dosovitskiy2021vit, liu2022convnext, oquab2023dinov2,
            carion2020detr, he2016resnet, vaswani2017]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

1. Describe *patchification* (cutting an image into small square tiles) as the
   *only* image-specific decision a ViT makes. A *ViT*, or vision transformer, is
   a transformer that reads images.
2. Start from the patch size and work out three things: the token count, the
   compute, and what the model is structurally unable to resolve.
3. Explain why the standard $16\times16$ patch with $d = 768$ is the setting
   where the patch embedding is **dimensionally lossless** (nothing is thrown
   away just by counting numbers), and what changes when it is not.
4. Say when "attention is quadratic" is true, and when attention is only a small
   part of the cost.
5. Put a price on the *convolutional prior* (the built-in assumptions of a
   convolutional network), measured as an equivalent number of training
   examples.
6. Show the half that is usually left out: what that prior **forbids**.

## 2. Why This Matters

A vision transformer does almost nothing that is specific to images. It cuts the
image into patches. It turns each patch into a vector. It adds a *position
embedding* (a learned vector that tells the model where the patch came from).
Then it hands the result, unchanged, to the transformer architecture from
{{part:07}}.

**That one decision, the patch size, sets everything else.** It fixes the token
count, and so it fixes the compute. It fixes how much the input is compressed,
and so it fixes the finest detail that can reach the model at all. And it fixes
the resolution at which the model can say where anything is.

{{sec:9-practical-example}} makes those claims exact rather than approximate. In
the standard setting, a patch holds $16 \times 16 \times 3 = 768$ raw values
(16 by 16 pixels, with 3 colour channels each). The embedding width is also 768.
That gives a compression ratio of exactly **1.00**: as many numbers come out as
go in.

So the standard ViT's input projection is a *change of basis* (the same
information, rewritten in new coordinates), not a summary. That is not a
coincidence. At patch 32 the ratio is **4.00**. Three quarters of what is inside
each patch is thrown away before any attention runs.

The second measurement settles a claim that people usually quote without its
condition. {{cite:dosovitskiy2021vit}} says a ViT beats a convnet (convolutional
network) *given enough data*. Below that amount, it does not. Here is the
measurement, on a *translation-invariant* task (one where the answer does not
depend on where the object is). At 100 training examples, a small convnet scores
**1.000** and the transformer scores **0.334**, which is chance: no better than
guessing. At 6400 examples the transformer has reached 0.672, and it is still
climbing.

**Now the half that gets left out.** On a task about *position*, the convnet
scores **0.495, 0.528, 0.503, 0.514** across a 64-fold increase in data. That is
chance at every size, and more data does not fix it. {{eq:pooling-invariance}}
threw away exactly the information the task depends on. The transformer reaches
**1.000**.

**A prior is a constraint. Inside its scope it saves you data. Outside its scope
it costs you everything.** In plain words: a built-in assumption is a shortcut
when it is right and a wall when it is wrong.

{{maturity:ESTABLISHED}} ViTs as backbones (the main feature extractor of a
vision system). {{maturity:MATURE}} Hybrid designs that mix convolution and
attention. These keep coming back, for the reason this chapter measures.

## 3. Prerequisites

You need these earlier chapters:

- {{ch:tf-scaled-dot-product}} and {{ch:tf-positional}} for attention and for
  position encoding. This chapter adds no new transformer machinery. It only adds
  a *tokeniser* (the step that turns raw input into tokens).
- {{ch:tf-complexity}} for the quadratic cost term. This chapter pins down the
  *regime* (the range of sizes) where that term matters.
- {{ch:mm-cv-fundamentals}} for {{eq:translation-equivariance}} and
  {{eq:pooling-invariance}}. These are what a ViT gives up.
- {{ch:mm-classification}} for the convnet baseline the ViT is compared against.

## 4. Intuitive Explanation

### An image is a sequence if you cut it up

Split a $224 \times 224$ image into $16 \times 16$ patches. You get 196 of them
(a 14 by 14 grid). Flatten each patch into a list of 768 numbers, project it,
and add a position embedding. Now you have a sequence of 196 tokens, just like a
sentence of 196 words. **Every remaining part is the transformer you already
know.**

The idea is elegant, and it has a real consequence: **the model has no idea that
patch 5 is next to patch 6.** A convolution has "being next to each other" built
into its structure. A transformer has to learn it from the position embeddings,
from data.

That is the whole trade in one sentence, and both sides of it matter.

### The patch embedding is where the detail goes

A patch of $p \times p \times C$ raw values becomes one $d$-dimensional vector.
Here p is the patch side in pixels, C the number of colour channels and d the
embedding width. If $p^2 C > d$, more numbers go in than come out, and
information is destroyed. It is destroyed for good, before the first attention
layer.

$$ p = 16,\; C = 3,\; d = 768 \;\Longrightarrow\; \tfrac{768}{768} = 1.00 $$

**The standard setting sits exactly at the lossless point.** At patch 32 the
ratio is 4.00, and three quarters of each patch is gone.

This is the single most useful fact for predicting failures in VLMs
(vision-language models, which read images and talk about them). Below the scale
of the patch grid, the model does not see pixels. It sees whatever survived one
linear projection. **Small text on a document, tick labels on a chart, a distant
sign: if the stroke is thin compared with the patch, the evidence is gone before
the model starts.** No amount of language model behind it can recover what was
thrown away.

In plain words: it is like photocopying a page at low quality and then hiring a
brilliant reader. The reader is not the problem. The copy is.

### Why not just use smaller patches

Because {{eq:vit-attention-cost}} is quadratic in the token count, and the token
count is quadratic in $1/p$. Halving the patch side gives **four times** as many
tokens and **sixteen times** the attention cost. {{sec:9-practical-example}}
measures 0.06 → 0.94 GFLOPs (billions of arithmetic operations) for that one
change.

### When attention is and is not the bottleneck

Here is a claim that people repeat as though it always held.
{{sec:9-practical-example}} shows the condition under which it holds:

> At $224$ pixels, attention is **9.3%** of a ViT's FLOPs. At $1024$ pixels, it is
> **68.1%**.

Same architecture, same patch size. If you profile a ViT (measure where its time
goes) at the usual benchmark resolution, you will correctly conclude that
attention is not the bottleneck. But it is wrong to generalise that. Attention is
the only term that grows quadratically. Everything else grows linearly in the
token count. So as images get bigger, attention takes over.

**"Attention is quadratic" is a statement about a regime.** It is false where
ViTs are usually measured. It is dominant where documents live, because documents
need high resolution. That is why {{ch:mm-vlms}} has a token-budget problem at
all.

### What the prior is worth, and what it costs

The convolutional prior says two things. First, features are *local*: what
matters is nearby pixels. Second, a feature means the same thing everywhere in
the image. A transformer assumes neither, so it must learn both.

{{sec:9-practical-example}} prices that in training examples. On a task the prior
fits, the convnet is at 1.000 with 100 examples, while the transformer is at
chance. The transformer needs roughly 64× more data to become competitive.

**And then the second task.** The question is which half of the image the shape
is in, a question *about position*. Here the convnet sits at chance at every
training size. Its global pool (the step that averages over the whole image)
threw away position by design. More data does not help. More depth does not
help. **The architecture cannot compute a function of something it has thrown
away.**

That is what "prior" means, in both directions. It is also why hybrids keep
coming back: a convolutional *stem* (the first few layers) for cheap local
structure, and attention above it for the relationships a convolution cannot
represent.

## 5. Formal Explanation

### 5.1 Patchification

Cut the image into N patches, each flattened to a vector:

$$ x \in \mathbb{R}^{H \times W \times C} \;\longrightarrow\; \{x_i\}_{i=1}^{N},\; x_i \in \mathbb{R}^{p^2 C}, \qquad N = \frac{HW}{p^2} $$ (eq:patchify)

Then multiply each patch by a learned matrix E and add its position embedding:

$$ z_i = x_i E + e_{\text{pos}}(i), \qquad E \in \mathbb{R}^{p^2C \times d} $$ (eq:patch-embedding)

{{eq:patch-embedding}} is the same as a convolution with kernel $p$ and stride
$p$. In other words, the tokeniser is a single convolutional layer whose windows
do not overlap. That layer is the entire convolutional content of a ViT.

### 5.2 The compression ratio

The compression ratio is the number of raw values in a patch divided by the
embedding width:

$$ \rho = \frac{p^2 C}{d} $$ (eq:patch-compression)

- $\rho \le 1$: the projection can be *injective* (no two different patches
  have to end up as the same vector). No information is lost just from counting
  dimensions.
- $\rho > 1$: information is destroyed, with no way back, before layer one.

At the standard $p=16$, $C=3$, $d=768$: $\rho = 1.00$ exactly. **The standard
setting is the largest patch that is still dimensionally lossless at that
width.** That is a design choice, not a coincidence.

### 5.3 Cost

The cost of one layer has three parts: the patch embedding, the projections
(the matrix multiplications inside attention and the feed-forward block), and
attention itself:

$$ \text{FLOPs} \approx \underbrace{N p^2 C d}_{\text{patch embed} \,=\, HWCd,\ \text{constant in } p} + \underbrace{4Nd^2}_{\text{projections}} + \underbrace{2N^2 d}_{\text{attention}} $$ (eq:vit-attention-cost)

You can read three things from it, and the measurements confirm all three:

- **The patch-embedding term does not depend on $p$**, since $Np^2 = HW$ (the
  patches together always cover the whole image). It is fixed by image size.
- **Projections grow linearly in $N$**, while attention grows **quadratically**.
- So the attention share, compared with the rest, grows like $\Theta(N)$ (in
  proportion to the token count):

$$ \frac{\text{attention}}{\text{total}} \approx \frac{2N^2d}{HWCd + 4Nd^2 + 2N^2d} \;\xrightarrow[N \to \infty]{}\; 1 $$ (eq:attention-share)

{{eq:attention-share}} is why the regime matters. At $N=196$ it comes to
**9.3%**, and at $N=4096$ to **68.1%**.

### 5.4 Position embeddings are not optional

Self-attention is **permutation-equivariant**. That means: if you reorder the
input tokens, the outputs are reordered in exactly the same way, and nothing else
changes. For any permutation $\pi$,

$$ \text{Attn}(\pi Z) = \pi\,\text{Attn}(Z) $$ (eq:attention-permutation)

So without position information, a ViT computes a function of the *bag* of
patches, an unordered pile. Shuffle the patches of an image like a jigsaw, and
the prediction does not change.

**Compare {{eq:translation-equivariance}}.** A convolution's equivariance is a
built-in guarantee about *shifts*: move the input and the output moves with it.
Attention's equivariance is an unwanted indifference to *any reordering at all*,
and the position embedding exists to break it. These are two very different
facts that both get called "equivariance".

Note the asymmetry. A convolution's prior cannot be switched off. A ViT's
position embedding is *learned*. So a ViT can learn to ignore position where that
helps, and to use it where it matters. That flexibility is exactly what the
second task in {{sec:9-practical-example}} rewards.

### 5.5 Prior as data

Write $n_{\text{eff}}$ for the training-set size at which an unconstrained model
catches up with a constrained one:

$$ \text{prior} \;\equiv\; n_{\text{eff}} \text{ examples}, \qquad \text{gap}(n) \searrow 0 \text{ as } n \to n_{\text{eff}} $$ (eq:prior-as-data)

**{{eq:prior-as-data}} is the honest form of the claim made by
{{cite:dosovitskiy2021vit}}.** A prior is not better or worse than data. It is a
substitute for data, at an exchange rate set by how well the prior fits the task.

In plain words: a good assumption is worth a pile of examples. A bad assumption
is worth nothing, or less.

### 5.6 What a prior forbids

Suppose a model's representation $\phi$ is *invariant* under a group $G$ of
changes (it gives the same output whatever change from that group you apply).
Then for any $g \in G$:

$$ \phi(gx) = \phi(x) \;\Longrightarrow\; f(gx) = f(x) \quad \text{for every head } f $$ (eq:invariance-forbids)

So **no task whose label tells $x$ apart from $gx$ can be learned**, at any data
scale, with any head (the final layer that makes the prediction).
{{eq:pooling-invariance}} makes a globally pooled convnet invariant to
translation. So the question "which half is the object in?" lies entirely outside
its *hypothesis space* (the set of functions it can possibly represent).

{{sec:9-practical-example}} confirms that this is not a soft effect: **0.495,
0.528, 0.503, 0.514** across a 64× data increase. Flat, at chance, exactly as
{{eq:invariance-forbids}} requires.

## 6. Mathematical Foundation

### 6.1 The cost of halving the patch

From {{eq:vit-attention-cost}}, going $p \to p/2$ gives $N \to 4N$:

$$ \text{embed} \to \text{embed}, \qquad \text{proj} \to 4 \times, \qquad \text{attn} \to 16 \times $$ (eq:halving-patch)

Measured at $224$:

- attention 0.06 → **0.94** GFLOPs (16×, exactly),
- projections 0.46 → **1.85** (4×, exactly),
- embedding 0.12 → **0.12** (unchanged, exactly),
- total 0.64 → **2.91**, a factor of **4.5**.

**Four times the spatial detail for 4.5 times the compute.** That sounds
acceptable, until you notice that the big multiplier sits on the term that keeps
growing.

### 6.2 Resolution versus patch size: the same token count, different costs

Compare $224/8$ against $448/16$ (image size / patch size). Both give $N = 784$:

| | $224$, $p{=}8$ | $448$, $p{=}16$ |
|---|---|---|
| tokens | 784 | 784 |
| compression $\rho$ | **0.25** | **1.00** |
| embed GFLOPs | 0.12 | 0.46 |
| total GFLOPs | 2.91 | 3.26 |

**Same attention cost, very different inputs.** The $p=8$ setting oversamples a
small image: $\rho = 0.25$ means the projection has four times more dimensions
than it needs. The $448$ setting feeds in four times as many *pixels*, at the
lossless ratio.

For reading a document, the second is what you want. That is why the answer to
"the model cannot read the small print" is almost always *increase the input
resolution*, not *decrease the patch size*.

> **MATH NOTE:** {{eq:patch-compression}} is a count of *dimensions*, not a
> guarantee about information. $\rho \le 1$ says the projection *can* be
> injective. Whether the trained $E$ actually keeps the detail that matters is a
> separate question, and a learned $E$ may throw away fine, high-frequency content
> anyway. So $\rho \le 1$ is necessary but not sufficient. That is the safe
> direction for a design rule, because $\rho > 1$ is *sufficient for loss*.

### 6.3 The exchange rate, from the measurement

On task A, the convnet is at 1.000 from 100 examples. The transformer goes
$0.334 \to 0.328 \to 0.328 \to 0.672$ across 100, 400, 1600, 6400 examples. It
stays flat at chance until somewhere past 1600, then rises steeply.

That shape is typical, and worth learning to recognise. **The transformer is not
slowly approaching the prior. It learns nothing until it has enough data to
discover the pattern, and then it learns quickly.** Here the $n_{\text{eff}}$ of
{{eq:prior-as-data}} is well above 6400, for a task a convnet solves with 100
examples. That is an exchange rate of at least 64×, on a task whose entire
content is the prior.

That ratio is why {{cite:dosovitskiy2021vit}} needed JFT-300M (a private dataset
of about 300 million images) to make its point. It is also why the same
architecture does worse when trained on ImageNet alone.

## 7. Internal Mechanics

```mermaid {#fig:vit-pipeline caption="A ViT is a tokeniser followed by the transformer of Part VII. The only image-specific decisions are in the dashed box, and both are consequences of the patch size: how many tokens (hence eq:vit-attention-cost) and how much of each patch survives (eq:patch-compression). Everything below the box is unchanged from text."}
flowchart TB
    IM["image H x W x C"] --> PT["cut into p x p patches<br/>N = HW/p^2"]
    PT --> PE["linear projection to d<br/>compression p^2C/d"]
    PE --> POS["+ learned position embedding<br/>(required: attention is<br/>permutation-equivariant)"]
    POS --> TR["transformer blocks<br/>(unchanged from Part VII)"]
    TR --> HD["pool or CLS token"] --> OUT["prediction"]
    PT -.-> DEC["THE decision:<br/>patch size p"]
    PE -.-> DEC
```

### 7.1 What the patch size decides, in one table

| Choice | Tokens at 224 | $\rho$ at $d{=}768$ | Attention share | Finest detail |
|---|---|---|---|---|
| $p = 32$ | 49 | 4.00 | 1.6% | quarter of the patch survives |
| $p = 16$ | 196 | 1.00 | 9.3% | lossless projection |
| $p = 14$ | 256 | 0.77 | 12.3% | oversampled |
| $p = 8$ | 784 | 0.25 | 32.5% | heavily oversampled |

**Read the $\rho$ column as a warning about $p = 32$ in particular.** It is the
cheapest setting, and it throws away three quarters of every patch. That is why
$32$-patch models are poor at anything that needs fine detail, however large the
model behind them is.

### 7.2 CLS token or mean pool

There are two ways to get one vector out of $N$ tokens. You can add an extra
learned token at the front (the *CLS token*, short for "classification") and read
its output. Or you can average all the tokens (*mean pooling*). Both work. The
CLS token is the transformer habit inherited from BERT. Mean pooling is simpler
and often just as good.

**What matters more is that both throw away position.** This is the same
{{eq:pooling-invariance}} choice as a convnet's global pool, with the same
consequence. Dense tasks (tasks that need an answer per location, like detection)
read the patch tokens directly instead. That is exactly what
{{cite:carion2020detr}} does.

### 7.3 Why hybrids keep coming back

A convolutional stem for the first stage, with attention above it, is a design
that keeps coming back. {{sec:9-practical-example}} explains why in one line:
**the prior is right about low-level vision and wrong about long-range
relationships.** Edges and textures really are local, and they really do look the
same anywhere in the image. "Which of these two things is to the left of the
other" really is not local.

Using the cheap, constrained tool where its assumption holds, and the expensive,
unconstrained tool where it does not, is not a compromise. It is matching each
part of the problem to a tool whose assumptions fit it. Like using a hammer for
nails and a screwdriver for screws.

### 7.4 Interpolating position embeddings

Here is a practical detail that causes real bugs. Position embeddings are learned
once per grid position. So a model trained at $224$ ($14 \times 14$ patches) has
196 of them. Run it at $448$ and you need 784.

The standard fix is to **bicubically interpolate the embedding grid**: stretch
the 14-by-14 grid of embeddings smoothly to the new size, as you would resize an
image. This works because neighbouring position embeddings are similar to each
other. If you forget, the model accepts the new resolution without complaint and
quietly gets worse.

## 8. Implementation

```python {tier=A name=patch-size-economics}
"""Patch size: the one hyperparameter that sets everything else about a ViT.

A vision transformer's only real decision about images is how to cut them into
tokens. Everything downstream -- how much it can see, what it costs, what it is
structurally unable to resolve -- follows from the patch size, and the
relationships are exact rather than empirical.

Three quantities matter and they pull in opposite directions:
  - token count grows as (H/p)^2, and attention costs its square
    (eq:vit-attention-cost);
  - the patch embedding compresses p*p*C numbers into d, so the compression
    ratio is p^2 C / d (eq:patch-compression);
  - anything finer than a patch has to survive that compression to be
    representable at all.

This listing computes all three across the configurations people actually use.
"""
import numpy as np

C, D = 3, 768                   # input channels, embedding width
HEADS = 12


def config(img, patch):
    n = (img // patch) ** 2                       # tokens (ignoring CLS)
    # Patch embedding: one matmul of (n x p^2 C) by (p^2 C x d).
    embed_flops = n * (patch ** 2 * C) * D
    # Attention: QKV projections, the n x n score matrix, and the value mix.
    proj = 4 * n * D * D
    attn = 2 * n * n * D
    return {
        "tokens": n,
        "compress": (patch ** 2 * C) / D,
        "embed_gf": embed_flops / 1e9,
        "attn_gf": attn / 1e9,
        "proj_gf": proj / 1e9,
        "total_gf": (embed_flops + proj + attn) / 1e9,
        "attn_share": attn / (embed_flops + proj + attn),
    }


print(f"embedding width d = {D}, {C} input channels\n")
print(f"{'image':>7}{'patch':>7}{'tokens':>8}{'p^2C/d':>9}{'embed GF':>10}"
      f"{'proj GF':>9}{'attn GF':>9}{'total GF':>10}{'attn share':>12}")
print("-" * 81)

rows = {}
for img, patch in ((224, 32), (224, 16), (224, 14), (224, 8),
                   (448, 16), (896, 16), (1024, 16)):
    r = config(img, patch)
    rows[(img, patch)] = r
    print(f"{img:>7}{patch:>7}{r['tokens']:>8}{r['compress']:>9.2f}"
          f"{r['embed_gf']:>10.2f}{r['proj_gf']:>9.2f}{r['attn_gf']:>9.2f}"
          f"{r['total_gf']:>10.2f}{r['attn_share']:>12.1%}")

a, b = rows[(224, 16)], rows[(224, 8)]
c, e = rows[(224, 16)], rows[(1024, 16)]
print(f"""
Start with the compression column, because it explains a number everyone treats
as arbitrary. At patch 16 with three channels, a patch holds 16*16*3 = 768 raw
values and the embedding has width 768 -- a ratio of exactly
{rows[(224, 16)]['compress']:.2f}. The standard configuration is the one where
the patch embedding is dimensionally lossless: it is a change of basis, not a
summary. At patch 32 the ratio is {rows[(224, 32)]['compress']:.2f}, so three
quarters of the information inside each patch has to be discarded before a single
attention operation runs.

That is the first thing to know about a vision tower: below the patch grid, it
does not see pixels, it sees whatever survived one linear projection. Text on a
document, a distant road sign, the tick labels on a chart -- if the stroke is thin
relative to the patch and the projection is compressive, the evidence is gone
before the model starts, and no amount of attention recovers it.

Now the cost columns, and the reason patch 16 is not simply replaced by patch 8.
Halving the patch quadruples the token count, {a['tokens']} to {b['tokens']}, and
attention cost goes as the SQUARE of that: {a['attn_gf']:.2f} GFLOPs to
{b['attn_gf']:.2f}, a factor of {b['attn_gf'] / a['attn_gf']:.0f}
(eq:vit-attention-cost). Total cost rises by
{b['total_gf'] / a['total_gf']:.1f}x. Four times the detail for
{b['total_gf'] / a['total_gf']:.0f} times the compute, and the exponent is what
makes fine patches unaffordable rather than merely expensive.

Read the attention-share column down the last three rows, because it settles a
common misconception. At 224 pixels attention is a MINORITY of the cost --
{c['attn_share']:.0%} -- and the projections and patch embedding dominate. People
who profile a ViT at standard resolution correctly conclude that attention is not
the bottleneck, and then generalise it. At 1024 pixels the same architecture
spends {e['attn_share']:.0%} of its FLOPs inside attention, because that term is
the only one growing quadratically while everything else grows linearly in token
count.

So "attention is quadratic" is a statement about a REGIME, not about a model. It
is false at the resolution ViTs are usually benchmarked at and dominant at the
resolution documents need -- which is exactly why high-resolution vision is where
the efficient-attention literature (ch:tf-efficient) actually earns its keep, and
why ch:mm-vlms has to solve the token-budget problem before it can read a page.""")
```

The first listing is about what the architecture costs. The second is about what
its assumptions are worth, and what they cost.

```python {tier=A name=prior-versus-data}
"""What the convolutional prior buys, and what it forbids.

cite:dosovitskiy2021vit's claim is routinely quoted without its condition. A
transformer over image patches beats a convolutional network GIVEN ENOUGH DATA,
and underperforms it below that, because the convolution's locality and
translation-equivariance are assumptions the transformer has to learn from
examples instead (eq:prior-as-data).

An assumption is not free in either direction. This listing runs two tasks:

  TASK A  which shape is present?   -- translation-invariant, exactly what
                                       eq:pooling-invariance was built for
  TASK B  which half is it in?      -- a question ABOUT position

A conv net with global pooling is invariant to translation by construction, so on
task B it is not merely worse, it is structurally incapable: eq:invariance-forbids
says its output cannot depend on something its representation discarded. That is
the cost of a prior, and it is usually left out of the comparison.
"""
import numpy as np

rng = np.random.default_rng(41)

H = 24
P = 4                     # patch side for the transformer
T = (H // P) ** 2         # tokens
DP = P * P                # raw patch dimension
DM = 24                   # model width
K = 5                     # conv kernel / shape template size
HID = 24

TPL = np.zeros((3, K, K))
TPL[0, 2, :] = 1; TPL[0, :, 2] = 1            # cross
TPL[1, 0, :] = 1; TPL[1, :, 0] = 1            # corner
TPL[2, 1:4, 1:4] = 1                          # block


def place(img, t, r, c):
    img[r:r + K, c:c + K] = np.maximum(img[r:r + K, c:c + K], TPL[t])


def task_a(n):
    """Which shape is present? One shape, anywhere."""
    X = np.zeros((n, H, H)); y = rng.integers(0, 3, size=n)
    for i in range(n):
        r, c = rng.integers(0, H - K + 1, size=2)
        place(X[i], y[i], r, c)
    return X + 0.06 * rng.normal(size=X.shape), y


def task_b(n):
    """Which half of the image is the shape in?

    One shape, its TYPE chosen at random and independent of the label, so the
    two classes contain exactly the same distribution of image CONTENT and
    differ only in where that content sits. A model whose features are
    invariant to translation therefore cannot separate them at all -- not
    poorly, but provably at chance, because eq:pooling-invariance says its
    representation is identical for the two classes.
    """
    X = np.zeros((n, H, H)); y = np.zeros(n, dtype=int)
    for i in range(n):
        t = int(rng.integers(0, 3))
        left = int(rng.integers(0, 2))
        # Both bands sit well inside the frame. That matters: a shape near an
        # edge produces a different set of PARTIAL window views than the same
        # shape near the opposite edge, so translation equivariance is only
        # exact away from the borders (ch:mm-cv-fundamentals). Keeping both
        # bands interior removes that leak, so the only remaining difference
        # between the classes really is position.
        c = int(rng.integers(4, 7)) if left else int(rng.integers(H - K - 6, H - K - 3))
        r = int(rng.integers(4, H - K - 3))
        place(X[i], t, r, c)
        y[i] = left
    return X + 0.06 * rng.normal(size=X.shape), y


def softmax_ce(logits, y):
    z = logits - logits.max(axis=1, keepdims=True)
    p = np.exp(z); p /= p.sum(axis=1, keepdims=True)
    return -np.log(p[np.arange(len(y)), y] + 1e-12).mean(), \
        (p - np.eye(p.shape[1])[y]) / len(y)


class Conv:
    """Shared filters at every position, then a global max over positions --
    translation-equivariant then translation-INVARIANT (eq:pooling-invariance)."""

    def __init__(self, ncls):
        self.F = rng.normal(scale=np.sqrt(2 / (K * K)), size=(K * K, HID))
        self.bf = np.zeros(HID)
        self.W = rng.normal(scale=np.sqrt(2 / HID), size=(HID, ncls))
        self.b = np.zeros(ncls)

    def patches(self, X):
        n, S = len(X), H - K + 1
        out = np.empty((n, S * S, K * K))
        for i in range(S):
            for j in range(S):
                out[:, i * S + j] = X[:, i:i + K, j:j + K].reshape(n, -1)
        return out

    def forward(self, X):
        self.p = self.patches(X)
        self.a = np.maximum(self.p @ self.F + self.bf, 0)
        self.arg = self.a.argmax(axis=1)
        self.h = np.take_along_axis(self.a, self.arg[:, None, :], axis=1)[:, 0]
        return self.h @ self.W + self.b

    def step(self, g, lr):
        gW, gb = self.h.T @ g, g.sum(0)
        gh = (g @ self.W.T) * (self.h > 0)
        gF = np.zeros_like(self.F)
        for c in range(HID):
            gF[:, c] = self.p[np.arange(len(gh)), self.arg[:, c]].T @ gh[:, c]
        self.F -= lr * gF; self.bf -= lr * gh.sum(0)
        self.W -= lr * gW; self.b -= lr * gb


class ViT:
    """Patch embed, learned position embeddings, one self-attention block, mean
    pool. No locality prior and no translation equivariance -- position is an
    explicit learned input rather than an architectural assumption."""

    def __init__(self, ncls):
        s = np.sqrt(2 / DP)
        self.We = rng.normal(scale=s, size=(DP, DM)); self.be = np.zeros(DM)
        self.Pe = rng.normal(scale=0.1, size=(T, DM))
        sm = np.sqrt(1 / DM)
        self.Wq = rng.normal(scale=sm, size=(DM, DM))
        self.Wk = rng.normal(scale=sm, size=(DM, DM))
        self.Wv = rng.normal(scale=sm, size=(DM, DM))
        self.Wo = rng.normal(scale=np.sqrt(2 / DM), size=(DM, ncls))
        self.bo = np.zeros(ncls)

    def tokens(self, X):
        n = len(X)
        g = H // P
        out = np.empty((n, T, DP))
        for i in range(g):
            for j in range(g):
                out[:, i * g + j] = X[:, i*P:(i+1)*P, j*P:(j+1)*P].reshape(n, -1)
        return out

    def forward(self, X):
        self.tk = self.tokens(X)
        self.Z = self.tk @ self.We + self.be + self.Pe
        self.Q, self.Kx, self.V = self.Z @ self.Wq, self.Z @ self.Wk, self.Z @ self.Wv
        S = self.Q @ self.Kx.transpose(0, 2, 1) / np.sqrt(DM)
        S -= S.max(axis=-1, keepdims=True)
        A = np.exp(S); self.A = A / A.sum(axis=-1, keepdims=True)
        self.O = self.A @ self.V
        self.Hh = self.Z + self.O
        self.pool = self.Hh.mean(axis=1)
        return self.pool @ self.Wo + self.bo

    def step(self, g, lr):
        gWo, gbo = self.pool.T @ g, g.sum(0)
        gH = np.repeat((g @ self.Wo.T)[:, None, :], T, axis=1) / T
        gZ, gO = gH.copy(), gH.copy()
        gA = gO @ self.V.transpose(0, 2, 1)
        gV = self.A.transpose(0, 2, 1) @ gO
        gS = self.A * (gA - (gA * self.A).sum(axis=-1, keepdims=True))
        gS /= np.sqrt(DM)
        gQ = gS @ self.Kx
        gK = gS.transpose(0, 2, 1) @ self.Q
        gWq = (self.Z.transpose(0, 2, 1) @ gQ).sum(0)
        gWk = (self.Z.transpose(0, 2, 1) @ gK).sum(0)
        gWv = (self.Z.transpose(0, 2, 1) @ gV).sum(0)
        gZ += gQ @ self.Wq.T + gK @ self.Wk.T + gV @ self.Wv.T
        gWe = (self.tk.transpose(0, 2, 1) @ gZ).sum(0)
        gbe = gZ.sum(axis=(0, 1))
        gPe = gZ.sum(axis=0)
        for p, gp in ((self.Wo, gWo), (self.bo, gbo), (self.Wq, gWq),
                      (self.Wk, gWk), (self.Wv, gWv), (self.We, gWe),
                      (self.be, gbe), (self.Pe, gPe)):
            p -= lr * gp


def run(model_cls, task, n_train, ncls, epochs=40, lr=0.05):
    Xtr, ytr = task(n_train)
    Xte, yte = task(1200)
    m = model_cls(ncls)
    for _ in range(epochs):
        order = rng.permutation(n_train)
        for s in range(0, n_train, 32):
            b = order[s:s + 32]
            _, g = softmax_ce(m.forward(Xtr[b]), ytr[b])
            m.step(g, lr)
    return float((m.forward(Xte).argmax(1) == yte).mean())


SIZES = (100, 400, 1600, 6400)
print(f"{H}x{H} images. Conv: shared {K}x{K} filters + global max pool.")
print(f"ViT: {P}x{P} patches, learned positions, 1 attention block, mean pool.\n")
print(f"{'train size':>11}{'':>3}{'TASK A: which shape':>26}{'':>4}"
      f"{'TASK B: which half':>26}")
print(f"{'':>11}{'':>3}{'conv':>12}{'ViT':>14}{'':>4}{'conv':>12}{'ViT':>14}")
print("-" * 74)

res = {}
for n in SIZES:
    a_c = run(Conv, task_a, n, 3)
    a_v = run(ViT, task_a, n, 3)
    b_c = run(Conv, task_b, n, 2)
    b_v = run(ViT, task_b, n, 2)
    res[n] = (a_c, a_v, b_c, b_v)
    print(f"{n:>11}{'':>3}{a_c:>12.3f}{a_v:>14.3f}{'':>4}{b_c:>12.3f}{b_v:>14.3f}")

lo, hi = SIZES[0], SIZES[-1]
print(f"""
Task A is the case the convolutional prior was designed for, and the sample
efficiency shows. At {lo} training examples the conv model reaches
{res[lo][0]:.3f} while the transformer manages {res[lo][1]:.3f} -- chance for a
three-way choice. The conv model already knows that a shape means the same thing
wherever it appears; the transformer is still learning that from examples, and by
{hi} examples it has reached {res[hi][1]:.3f} and is still climbing.

Look at the SHAPE of the transformer's column, because it is characteristic. It
does not improve gradually from 100 to 1600 -- it sits at chance, learning
nothing, and then rises steeply. It is not slowly approximating the prior; it is
failing until it has enough data to discover the regularity, then learning
quickly. eq:prior-as-data's exchange rate here is at least 64x, on a task whose
entire content IS the prior.

That is cite:dosovitskiy2021vit's claim with its condition attached, and the
condition is the part that decides which architecture to use. Quoting
"transformers beat convnets" without the data scale drops the only operative
detail.

Task B is what the prior FORBIDS, and it is the half of the comparison usually
missing. The question is about position -- which half of the frame the shape is
in -- and the shape's TYPE is random and independent of the label, so the two
classes contain identical image content and differ only in where it sits. The
conv model's global max pool discarded position by construction, so
eq:invariance-forbids says the two classes have identical representations.

The measurement is flat at chance -- {res[lo][2]:.3f}, {res[400][2]:.3f},
{res[1600][2]:.3f}, {res[hi][2]:.3f} -- across a 64-fold increase in training
data. That is not a model that needs more examples. More data cannot help, more
depth cannot help, and a better optimiser cannot help, because the function is
outside the hypothesis space. The transformer reaches {res[hi][3]:.3f} on the
same task with the same budget, because its position embeddings are an INPUT
rather than an assumption: it can learn to be translation-invariant when that is
right, and learn not to be when it is not.

So the trade is not "prior versus no prior, with data deciding". It is: a prior is
a constraint; constraints buy sample efficiency inside their scope and cost
everything outside it; and the transformer's advantage at scale is partly that it
has fewer constraints to be wrong about. That also explains why hybrid designs
keep reappearing -- a convolutional stem where the assumption holds, attention
above for the relations a convolution cannot represent.""")
```

## 9. Practical Example

**The patch size decides everything.** At the standard $224/16$ setting, the
compression ratio is exactly **1.00**. A patch holds $16\times16\times3 = 768$
values and the embedding is 768 wide. **The standard ViT's input projection is a
change of basis, not a summary**, and that is a design choice. At patch 32 the
ratio is **4.00**, and three quarters of every patch is destroyed before
attention runs.

That single number predicts most failures of VLMs on fine detail. Below the patch
grid, the model sees only what survived one linear projection. So thin strokes,
small text and distant signs are gone before the model starts.

**Halving the patch costs exactly what {{eq:halving-patch}} says.** Tokens go
196 → 784. Attention goes **0.06 → 0.94 GFLOPs (16×)**. Projections go **0.46 →
1.85 (4×)**. The patch embedding stays at **0.12 → 0.12 (unchanged)**. The total
goes **0.64 → 2.91**.

> **IMPORTANT:** The attention share settles a claim that is usually stated
> without conditions. At 224 pixels, attention is **9.3%** of FLOPs. At 1024
> pixels, with the same architecture and patch size, it is **68.1%**. Anyone who
> profiles a ViT at benchmark resolution will correctly find that attention is
> not the bottleneck, and will be wrong to generalise that. **"Attention is
> quadratic" is a claim about a regime.** It is false where ViTs are measured and
> dominant where documents live.

Then there is the comparison in {{sec:6-mathematical-foundation}} of
$224/p{=}8$ against $448/p{=}16$. The token counts are identical, but $\rho = 0.25$
against $1.00$. That is why the fix for "it cannot read the small print" is more
input resolution, not smaller patches.

**What the prior is worth.** On the translation-invariant task, the convnet
scores **1.000 at 100 training examples**. The transformer scores **0.334**,
which is chance for three classes (one in three). The transformer's column is
**0.334, 0.328, 0.328, 0.672**: flat at chance until past 1600 examples, then
rising steeply.

**That shape matters.** The transformer is not slowly approaching the prior. It
learns nothing until it has enough data to discover the pattern. The exchange
rate in {{eq:prior-as-data}} is **at least 64×**, on a task whose entire content
is the prior. That is why {{cite:dosovitskiy2021vit}} needed a 300-million-image
dataset to make its point.

**And what the prior forbids.** Now take the position task. The *type* of shape
is random and has nothing to do with the label, so both classes contain the same
kind of content. Only the position differs. The convnet scores **0.495, 0.528,
0.503, 0.514** across a 64-fold increase in data. Flat, at chance, exactly as
{{eq:invariance-forbids}} requires.

**This is not a model that needs more data.** More data cannot help. More depth
cannot help. A better optimiser cannot help. {{eq:pooling-invariance}} makes the
representations of the two classes *identical*, so there is nothing to learn
from. The transformer reaches **1.000** on the same task with the same budget.

So the trade is not "prior versus no prior, with data deciding". **A prior is a
constraint. It buys sample efficiency inside its scope and costs everything
outside it.** Part of the transformer's advantage at scale is simply that it has
fewer constraints to be wrong about.

## 10. Production Considerations

**Compute $\rho$ before you choose a vision tower** (the image-reading part of a
larger model). {{eq:patch-compression}} is a single division, and it predicts
whether fine detail can survive at all.

**Raise the input resolution, do not shrink the patch**, when detail is the
problem. The table in {{sec:6-mathematical-foundation}} shows why.

**Know your regime before you optimise attention.** At 224 pixels the savings are
in the projections. At 1024 they are in attention.

**Interpolate position embeddings when you change resolution**, or the model gets
worse without telling you.

**Prefer a convnet or a hybrid below roughly $10^5$ labelled images**, unless you
are starting from strong pretrained weights. Pretrained weights change the
calculation completely, because the pretraining already supplied the data that
{{eq:prior-as-data}} was asking for.

**Do not pool if you need position.** {{eq:invariance-forbids}} applies to a
ViT's mean pool exactly as it does to a convnet's.

**Check what resolution your tower was trained at.** A tower trained at 224 and
run at 896 is outside what it has seen, in a way that no error message will
report.

## 11. Common Mistakes

**Quoting "ViTs beat convnets" without the condition about data.**

**Choosing patch 32 for speed**, and then wondering why small text fails. The
reason is $\rho = 4.00$.

**Optimising attention at 224 pixels**, where it is only 9.3% of the cost.

**Forgetting to interpolate position embeddings.**

**Comparing architectures trained with different recipes.** This is the point of
{{cite:liu2022convnext}}, and it applies to every ViT-versus-convnet comparison.

**Assuming a pooled representation can support a task about position.**

**Treating patchification as lossless** when $\rho > 1$.

## 12. Failure Modes

**Fine-detail blindness.** Symptom: the model cannot read small text or make out
distant objects, whatever prompt you use. Cause: {{eq:patch-compression}} at the
tokeniser. You cannot fix it later in the pipeline.

**Degradation after a resolution change.** Symptom: accuracy drops when the input
size changes. Cause: position embeddings were not interpolated, or the tower is
seeing a kind of input it never saw in training.

**Data-starved ViT.** Symptom: a transformer stalls at chance on a small dataset.
Cause: {{eq:prior-as-data}}. Fix: pretrain, or use a convnet.

**Quadratic blowup at high resolution.** Symptom: memory use explodes faster than
the input size grows. Cause: {{eq:attention-share}} entering the regime where
attention dominates.

**Positional task on a pooled model.** Symptom: chance accuracy that does not
improve with more data. This is the signature of {{eq:invariance-forbids}}, not
of under-training.

**Patch-boundary artefacts.** Symptom: predictions jump suddenly when an object
crosses the edge of a patch. Cause: the patches do not overlap, so the tokeniser
has no equivalent of {{eq:translation-equivariance}}.

## 13. Alternatives

| Alternative | Trades away | When it wins |
|---|---|---|
| ConvNeXt ({{cite:liu2022convnext}}) | global receptive field from layer 1 | small/medium data; strong baseline |
| hierarchical ViT (Swin-style) | full global attention | dense prediction, high resolution |
| convolutional stem + attention | architectural purity | almost always, in practice |
| self-supervised ViT ({{cite:oquab2023dinov2}}) | label supervision | frozen features, dense tasks |
| efficient attention ({{ch:tf-efficient}}) | exactness | only once {{eq:attention-share}} says attention dominates |
| smaller patches | compute, quadratically | when $\rho > 1$ is provably the limit |

**The third row is the honest default.** Pure architectures are cleaner to write
about. Hybrids match the structure of the problem. That is why they keep winning,
and why people keep reinventing them.

## 14. Evaluation

**Report the scale of the training data** with any ViT-versus-convnet comparison.
Without it, the comparison cannot be interpreted ({{eq:prior-as-data}}).

**Report input resolution and patch size**, always. Together they set $\rho$ and
the token count. A result without them cannot be reproduced.

**Evaluate at several resolutions** if you will deploy at more than one.

**Test sensitivity to position directly** if your task needs position. Failures
from {{eq:invariance-forbids}} look like under-training, and they are not.

**Keep the training recipe the same** across the models you compare
({{cite:liu2022convnext}}).

## 15. Advanced Concepts

**The tokeniser is the whole prior.** {{maturity:ESTABLISHED}}
{{eq:patch-embedding}} is a stride-$p$ convolution. So a ViT is not truly
"convolution-free". It has exactly one convolutional layer, and every other
image-specific assumption lives in the position embeddings. Once you see it that
way, hybrids look obvious rather than odd.

**Learned versus fixed position embeddings.** {{maturity:MATURE}} Learned
embeddings need interpolation to change resolution. Relative and rotary schemes
({{ch:tf-positional}}) stretch to new sizes better. For exactly that reason they
are becoming standard in vision.

**Register tokens and attention sinks.** {{maturity:EMERGING}} ViTs pay heavy
attention to a few uninformative background patches. They seem to use them as
scratch paper. Adding dedicated extra tokens, called *register tokens*, removes
the artefact and improves the features used for dense prediction. It is an
architectural fix for a problem nobody designed in.

**Self-supervision as the alternative to scale.** {{maturity:EMERGING}}
{{cite:oquab2023dinov2}} shows that carefully choosing the pretraining data can
replace the labels that {{eq:prior-as-data}} demands. The resulting features also
beat language-supervised ones on dense tasks. This is the counterweight to
{{ch:mm-clip}}.

**Invariance as a design variable.** {{maturity:MATURE}}
{{eq:invariance-forbids}} says every invariance is a commitment. So the right
question about any architecture is not "how much prior?" but "which invariances,
and does my task respect them?". You can answer that from the label definition
alone, before any training.

## 16. Connection to Previous Chapters

{{ch:tf-scaled-dot-product}} and {{ch:tf-positional}} supply everything below the
tokeniser. This chapter adds only {{eq:patchify}}.

The quadratic term from {{ch:tf-complexity}} becomes {{eq:attention-share}}, and
this chapter pins down the regime where it bites.

From {{ch:mm-cv-fundamentals}}, {{eq:translation-equivariance}} is what the ViT
gives up, and {{eq:pooling-invariance}} is what {{eq:invariance-forbids}} turns
into a hard limit.

The residual wire from {{ch:mm-classification}} survives unchanged into the
transformer. The architecture that replaced convolutions kept the connection that
made deep convolutional networks possible.

Looking forward: {{ch:mm-clip}} trains this tower with language supervision,
{{ch:mm-vlms}} turns its token count into a budget, and {{ch:mm-ocr}} is where
{{eq:patch-compression}} decides whether text is readable at all.

## 17. Exercises

1. Compute $\rho$ for $p = 16$, $C = 3$, $d = 384$. Is the projection lossless?
   What does that predict?
2. Derive {{eq:attention-share}}. Find the token count at which attention reaches
   50% of FLOPs for $d = 768$, $C = 3$, $p = 16$.
3. In `patch-size-economics`, add $1536 \times 1536$ at patch 16. What is the
   attention share? What does that mean for document VLMs?
4. Check the three factors of {{eq:halving-patch}} against the measured table.
5. In `prior-versus-data`, add a training size of 25600 for task A. Does the
   transformer overtake the convnet? What does {{eq:prior-as-data}} predict?
6. Replace the ViT's mean pool with a CLS token. Does task B still reach 1.000?
7. Give the conv model a positional feature channel: the column index as an extra
   input plane. Does task B become learnable? What does that say about
   {{eq:invariance-forbids}}?
8. Pick a vision tower you use. Find its patch size, $d$, and training
   resolution. Compute $\rho$, and predict the smallest text it can read.

## 18. Interview Questions

1. How does a ViT turn an image into tokens?
2. Why is $16\times16$ with $d = 768$ the standard setting?
3. Why not use smaller patches?
4. Is attention the bottleneck in a ViT? Answer carefully.
5. Why do ViTs need position embeddings when convnets do not?
6. When would you choose a convnet over a ViT?
7. What does a prior cost, as opposed to what it buys?
8. Your model cannot read small text. What do you change, and what will not help?
9. What happens when you run a ViT at a different resolution from the one it was
   trained at?
10. Why do hybrid architectures keep coming back?

## 19. Research Questions

1. {{eq:prior-as-data}} treats a prior as an exchange rate for examples. Can you
   predict $n_{\text{eff}}$ from a measure of how well the prior matches the task
   distribution?
2. Register tokens fix an artefact nobody designed in. What causes the attention
   sink? Does the same mechanism appear in text transformers?
3. {{eq:patch-compression}} counts dimensions. What is the right version in terms
   of information, and does a trained $E$ come close to it?
4. Patches that do not overlap have no translation equivariance at all. At small
   data, how much of the gap between ViTs and convnets comes from that alone,
   rather than from locality?
5. {{cite:oquab2023dinov2}} replaces labels with careful data selection. Is there
   a principled account of how much curation is worth how many labels?

## 20. Chapter Summary

A ViT does one image-specific thing: it cuts the image into patches. **That
decision fixes everything else.**

**The compression ratio {{eq:patch-compression}} decides what can be seen at
all.** At the standard $p=16$, $d=768$, $C=3$ it is exactly **1.00**. The
standard setting is the largest patch that is still dimensionally lossless, and
that is a choice, not a coincidence. At $p = 32$ it is **4.00**, and three
quarters of every patch is destroyed before attention runs. **Below the patch
grid, a vision tower does not see pixels. It sees what survived one linear
projection.**

**The cost model {{eq:vit-attention-cost}} decides what you can afford.**
Halving the patch multiplies attention by exactly **16** (0.06 → 0.94 GFLOPs)
and projections by **4**, and leaves the patch embedding **unchanged**. You get
four times the detail for 4.5 times the compute.

**The attention share is a regime, not a fixed property.** It is **9.3%** of
FLOPs at 224 pixels and **68.1%** at 1024. "Attention is quadratic" is false
where ViTs are benchmarked and dominant where documents are read.

**The convolutional prior is worth data.** On a translation-invariant task, the
convnet is at **1.000 with 100 examples** and the transformer at **0.334**, which
is chance. The transformer rises only past 1600 examples and reaches 0.672 at
6400. That is an exchange rate of at least **64×**. The transformer's curve is
flat and then steep, not gradual: it learns nothing until it has enough data to
find the pattern. That is the claim of {{cite:dosovitskiy2021vit}} *with* its
condition, and the condition is the part that matters.

**A prior forbids as well as buys.** On a task about position, with identical
image content in both classes, the convnet scored **0.495, 0.528, 0.503, 0.514**
across a 64-fold increase in data. Flat, at chance, exactly as
{{eq:invariance-forbids}} requires, because {{eq:pooling-invariance}} makes the
two classes look identical to the model. **More data cannot help. The function
lies outside what the model can represent.** The transformer reached **1.000**.

So "prior versus no prior, and data decides" is an incomplete picture. **A prior
is a constraint. It buys sample efficiency inside its scope and costs everything
outside it.** Part of the transformer's advantage at scale is that it has fewer
constraints to be wrong about. That is why the right question about any
architecture is not *how much* prior, but **which invariances, and does my task
respect them**. You can answer it from the label definition alone, before
training.

## 21. Further Reading

- {{cite:dosovitskiy2021vit}} for the architecture. Read the data-scale ablation
  (the experiment that varies the amount of training data), not the headline. It
  is the paper's real claim.
- {{cite:vaswani2017}} for everything below the tokeniser, unchanged.
- {{cite:liu2022convnext}} as the correction: much of the apparent gap came from
  the training recipe. Its method matters more than its conclusion.
- {{cite:oquab2023dinov2}} for the self-supervised route, and for evidence that
  language supervision is neither required nor best for dense features.
- {{cite:carion2020detr}} for what happens when you keep the patch tokens instead
  of pooling them.
- {{cite:he2016resnet}} once more. The residual connection survived the
  architecture that replaced convolutions, and that is the better lesson about
  which ideas last.
