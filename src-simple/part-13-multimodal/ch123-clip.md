---
id: mm-clip
number: 123
part: XIII
tier: full
status: draft
requires: [mm-vit, mm-classification, emb-what-they-are, emb-similarity,
           emb-models, nlp-contextual]
provides: [contrastive-vision-language, shared-embedding-space,
           zero-shot-as-retrieval, modality-gap, prompt-ensembling,
           open-vocabulary-recognition, sigmoid-contrastive-loss]
citations: [radford2021clip, zhai2023siglip, oquab2023dinov2, dosovitskiy2021vit,
            russakovsky2015ilsvrc, oord2018cpc, faysse2025colpali]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

1. Write down the *contrastive* image–text objective (a loss that pulls matching
   pairs together and pushes mismatched pairs apart). Say what it constrains and,
   just as important, what it leaves free.
2. Explain *zero-shot classification* (sorting images into classes the model was
   never trained on) as **retrieval against text embeddings**. From that, work
   out why the "classifier" is really a set of sentences.
3. Measure the **modality gap** (the distance between where images sit and where
   texts sit in the shared space). State exactly why the loss does not remove it.
4. Show that prompt *ensembling* (averaging many wordings) is worth an order of
   magnitude (about ten times) more than prompt *selection* (picking the best
   wording). Explain the $1/\sqrt{N}$ mechanism behind it.
5. Say what {{cite:zhai2023siglip}} changed about how batch size relates to the
   loss.

## 2. Why This Matters

Every vision model before this one had a fixed list of classes. Train on 1000
ImageNet categories and you get a model that can say 1000 things. To add a
1001st, you need new labels and new training.

{{cite:radford2021clip}} removed the list. You train an image encoder and a text
encoder together, so that matching pairs end up close to each other. Then
classification becomes *retrieval*. You embed the image (turn it into a vector).
You embed a sentence describing each candidate class. You pick the nearest
sentence. **The set of labels becomes an argument you pass in at run time.** That
property made CLIP the default vision front-end for almost everything in
{{ch:mm-vlms}} and {{ch:mm-multimodal-rag}}.

**But the shared space is not what people assume.** The phrase "shared space"
suggests that image and text embeddings are now the same kind of object. You
might expect to mix them in one index and compare them with one threshold.
{{sec:9-practical-example}} measures what they actually are. Two random images
score **0.009** on average. An image and its own caption score **0.454**. That
is a fiftyfold difference in the typical value.

And the two distributions overlap at the tail. The 99th percentile of image-image
similarity is **0.444**. In other words, the top 1% of random image pairs score
about as high as an average image with its correct caption.

**No number in this space means "similar" for both kinds of comparison.** That is
not a training defect. {{eq:clip-objective}} never asked for such a number, and
{{sec:5-formal-explanation}} shows why, by its structure, it cannot.

The second measurement changes a common habit. Because the classifier is a set
of sentences, the wording matters. The useful finding is *which* fix pays off.
Choosing the best of eight prompt templates instead of the worst is worth
**0.021** accuracy. **Averaging all eight is worth 0.240.** That is more than ten
times as much. In plain words: stop hunting for the perfect sentence, and average
several decent ones instead.

{{maturity:ESTABLISHED}} Contrastive vision-language pretraining.
{{maturity:MATURE}} Variants with a sigmoid loss ({{cite:zhai2023siglip}}), now
the more common choice for new vision towers (the image-reading part of a
system).

## 3. Prerequisites

You need these earlier chapters:

- {{ch:emb-what-they-are}} for contrastive learning and InfoNCE (the standard
  contrastive loss). This chapter applies that theory across two kinds of data
  and does not derive it again.
- {{ch:emb-similarity}} for the rule "the score is a rank, not a measurement".
  Here it becomes a hard constraint.
- {{ch:emb-models}} for what training an encoder involves.
- {{ch:mm-vit}} for the image tower.
- {{ch:nlp-contextual}} for the text tower.

## 4. Intuitive Explanation

### One space, two encoders, one dot product

Take 400 million (image, caption) pairs from the web. Encode each image and each
caption into a space with the same number of dimensions. Train so that **an image
is closer to its own caption than to any other caption in the batch**, and the
same the other way round: each caption is closer to its own image than to any
other image.

That is the entire idea. What it buys you is that a dot product between an image
vector and a text vector now means something. So anything you can write down, you
can search for.

**The supervision is the interesting part.** Nobody labelled these images. The
caption was already there, written by someone for their own reasons. The model
learns from the *pairing* alone. That is why it could scale to 400 million, when
ImageNet stopped at one million: the labels already existed.

In plain words: instead of paying people to label photos, CLIP used the captions
people had already written.

### Classification without a classifier

Say you want to classify into $\{$cat, dog, car$\}$. You embed "a photo of a cat",
"a photo of a dog" and "a photo of a car". You embed the image. You pick the
nearest sentence.

There is no trained head (no final layer trained for these classes). **The
classifier is three sentences**, and you can change them at run time. That is why
this is called *open-vocabulary* recognition: the list of possible answers is
open. It is also why the class-agnostic SAM from {{ch:mm-segmentation}} pairs
with it so naturally. SAM finds the object; CLIP names it.

The consequence is immediate, and people often miss it: **if the classifier is a
set of sentences, then its decision boundaries move when you rewrite the
sentences.**

### The modality gap

Here is a misconception worth taking apart, because it causes real bugs.

"Shared space" suggests one cloud of points, with images and texts mixed together.
What you actually get is **two clouds**, and the loss is completely happy with
that.

Think about what {{eq:clip-objective}} compares. An image against *texts*. A text
against *images*. **It never once compares an image with another image.** So
nothing in the objective has any opinion about where the image cloud sits
relative to the text cloud. Two well-separated regions, each with the right
internal ordering, minimise the loss perfectly.

Picture two towns joined by good roads. Every house in one town has a clear
partner house in the other. But the towns are still in different places.

{{sec:9-practical-example}} measures the consequence. In practice it shows up as a
mismatch of scale. Similarities within one modality (image with image) cluster
near zero. Matched pairs across modalities (image with its caption) sit near 0.45.
**A threshold tuned on one kind of comparison is meaningless for the other.**

### What the temperature does

The loss divides similarities by a *temperature* $\tau$ before the softmax, and
$\tau$ is *learned*. A small $\tau$ sharpens things: the loss focuses on the
hardest negative (the wrong caption that looks most right). A large $\tau$
flattens things: all negatives contribute.

**This matters more than it looks.** The temperature also sets the scale of the
final similarities, and so it sets where any threshold you pick will land. Two
CLIP models trained the same way except for $\tau$ produce similarity scores on
different scales. That is one more reason the rule from {{ch:emb-similarity}}
holds here.

### Why the batch is the loss

CLIP's negatives are *the other items in the batch*. So batch size is not just a
speed setting. It is the number of negatives, and so it is part of the objective
itself. Doubling the batch changes what is being optimised.

{{cite:zhai2023siglip}} breaks that link. It replaces the softmax over the batch
with an independent sigmoid on each pair (a separate yes/no judgement: "do these
two match?"). The loss becomes a sum over pairs with no normalising across the
batch. So batch size goes back to being an engineering choice. **That is why
SigLIP encoders largely replaced CLIP encoders as vision towers.** The reason is
not so much better scores as an objective that behaves better.

## 5. Formal Explanation

### 5.1 The objective

Take a batch of $N$ pairs. The image embeddings are $u_i$ and the text
embeddings are $v_j$, both L2-normalised (scaled to length 1). The learned
temperature is $\tau$:

$$ \mathcal{L} = -\frac{1}{2N}\sum_{i=1}^{N}\left[ \log \frac{e^{u_i \cdot v_i/\tau}}{\sum_j e^{u_i \cdot v_j/\tau}} + \log \frac{e^{u_i \cdot v_i/\tau}}{\sum_j e^{u_j \cdot v_i/\tau}} \right] $$ (eq:clip-objective)

The first log term asks: for image i, does its own caption win among all
captions? The second asks: for caption i, does its own image win among all
images?

This is the InfoNCE loss from {{ch:emb-what-they-are}} ({{cite:oord2018cpc}}),
applied in both directions across modalities. Two structural facts follow. The
second is the one this chapter is about.

**Fact one: only rankings are constrained.** {{eq:clip-objective}} depends on the
similarities only through their *differences* inside a softmax. So any change that
keeps the ordering of $\{u_i \cdot v_j\}_j$ leaves the loss unchanged.

**Fact two: no term compares within a modality.** Every dot product in
{{eq:clip-objective}} is $u \cdot v$: image against text. There is no $u_i \cdot
u_j$ anywhere:

$$ \frac{\partial \mathcal{L}}{\partial (u_i \cdot u_j)} = 0 \qquad \forall\, i, j $$ (eq:no-within-modality-term)

### 5.2 The modality gap, derived

Let $\mu_I$ and $\mu_T$ be the *centroids* (average positions) of the image cloud
and the text cloud. Now imagine sliding the whole image cloud:
$u_i \mapsto \tilde{u}_i = \Pi(u_i + \delta)$ for a shared
$\delta$, where $\Pi$ renormalises (scales back to length 1). For a small shift
$\delta$, to first order, every similarity changes by roughly the same amount:

$$ \tilde{u}_i \cdot v_j \approx u_i \cdot v_j + \delta \cdot v_j - (u_i\cdot\delta)(u_i \cdot v_j) $$ (eq:gap-shift)

The first correction term $\delta \cdot v_j$ is **independent of $i$**. It shifts
a whole column of the similarity matrix by the same amount. A softmax ignores a
constant added to every term it sums over. (Careful: it is the constant across
the *summed* index that cancels, not just any constant.) So a shared shift costs
*almost* nothing, and

$$ \text{a separation } \|\mu_I - \mu_T\| > 0 \text{ costs the loss almost nothing} $$ (eq:modality-gap)

**{{eq:modality-gap}} is the key point.** The gap is not something the model
learns to fight. It is simply unconstrained. So it ends up wherever the starting
values and the optimisation happen to leave it. It varies with temperature, batch
size and random seed. That is why it is a property of the training run, not of
the content.

> Note the direction of the argument. It does not say a gap is *required*. It
> says the loss does not care, and a loss that does not care leaves whatever it
> started with. In real CLIP models the gap turns out to be large.
> The toy in {{sec:9-practical-example}} shows a smaller but clearly detectable
> version.

### 5.3 Zero-shot classification

For classes $c$ with prompt template $t$, you predict the class whose sentence is
most similar to the image:

$$ \hat{y}(x) = \arg\max_{c}\; f_I(x) \cdot f_T\big(t(c)\big) $$ (eq:zero-shot-as-retrieval)

**There is no trained head**, so the boundary between classes $c$ and $c'$ is

$$ \{u : u \cdot (v_c - v_{c'}) = 0\} $$ (eq:zero-shot-boundary)

This is the flat surface (hyperplane) at right angles to the *difference of two
text embeddings*. Change the template and $v_c$ moves, so
{{eq:zero-shot-boundary}} moves too. **A zero-shot classifier's errors are
sentence errors.**

### 5.4 Why prompt ensembling works, and how much

Model a template as adding two unwanted extras, or *nuisance terms*, to the true
class direction $c$:

- a **shared** offset $s_t$. It is the same for every class, so it carries no
  information about the class.
- a **per-class** wording wobble $w_{t,c}$. It depends on how this template
  happens to fit this class name.

$$ v_{t,c} = \Pi\big(c + s_t + w_{t,c}\big) $$ (eq:template-model)

Average over $T$ templates:

$$ \bar{v}_c = \Pi\!\left(c + \frac{1}{T}\sum_t s_t + \frac{1}{T}\sum_t w_{t,c}\right) $$ (eq:prompt-ensembling)

Both nuisance terms vary independently from one template to the next. So their
averages shrink as $1/\sqrt{T}$, while $c$, which is the same in every
template, is untouched:

$$ \|\text{nuisance}\| \;\propto\; \frac{1}{\sqrt{T}} $$ (eq:ensembling-rate)

In plain words: it is like asking several people the same question. Each answer
has its own random quirk, but the quirks cancel out and the shared truth stays.

**Prompt ensembling is not a trick. It averages out a nuisance variable.**
{{eq:ensembling-rate}} says the returns get smaller as you add templates, but never
stop. {{sec:9-practical-example}} measures the ensemble at **0.445**, against
**0.205** for the best single template.

### 5.5 The shared offset changes the answer even though it carries no information

This is worth looking at on its own, because it goes against intuition. $s_t$ is
added to *every* class, so it cannot tell classes apart. Yet from
{{eq:template-model}}, after renormalising:

$$ \Pi(c + s) \cdot u \;\ne\; \alpha\,(c \cdot u) + \beta \quad \text{for any } \alpha, \beta \text{ independent of } c $$ (eq:renormalisation-not-rank-preserving)

The reason is that $\|c + s\|$ depends on the angle between $c$ and $s$, and that
angle is different for each class. **Renormalising turns a shift that is the same
for every class into one that differs by class**, and the argmax (the winning
class) moves. A completely uninformative change to the prompt changes the
predictions.

### 5.6 Sigmoid contrastive loss

$$ \mathcal{L}_{\text{sig}} = \frac{1}{N}\sum_{i}\sum_{j} \log\Big(1 + e^{\,z_{ij}(-\alpha\, u_i \cdot v_j + b)}\Big), \qquad z_{ij} = \begin{cases} +1 & i = j \\ -1 & i \ne j\end{cases} $$ (eq:siglip)

Here each pair gets its own sigmoid, with a positive label for matching pairs and
a negative label for all others. There is no softmax, so there is no normalising
across the batch. So

$$ \frac{\partial \mathcal{L}_{\text{sig}}}{\partial(\text{batch size})} \text{ is a variance effect only, not an objective change} $$ (eq:siglip-batch-decoupled)

{{eq:siglip-batch-decoupled}} is the contribution of {{cite:zhai2023siglip}}:
batch size goes back to being an engineering decision. Under
{{eq:clip-objective}} it is a *hyperparameter of the loss*. That makes it
genuinely hard to reproduce CLIP results at small scale.

## 6. Mathematical Foundation

### 6.1 The two similarity scales, worked

From the measurement: image–image mean **0.009**, image–own-caption mean
**0.454**, image–random-caption mean **0.001**.

A within-modality mean near zero is expected. Two random unit vectors in $d$
dimensions have an expected cosine of 0, with a standard deviation of $1/\sqrt{d}$.
At $d = 32$ that is $0.177$. The measured spread (from the 5th to the 95th
percentile) is $-0.308$ to
$0.325$, i.e. about $\pm 1.8$ standard deviations. **The image cloud is
essentially isotropic**: it spreads out evenly in every direction, like random
points.

The matched cross-modal mean of 0.454 is what training produced. So:

$$ \frac{\text{matched cross-modal}}{\text{typical within-modal}} = \frac{0.454}{0.009} \approx 50 $$ (eq:scale-ratio)

In plain words: a typical "match" score is about fifty times a typical
"two random images" score.

**But the distributions overlap.** The 99th percentile of image–image similarity
is **0.444**, essentially the mean matched-caption score. A threshold at 0.45 lets
in a typical caption match *and* the top 1% of image pairs. A threshold at 0.05
lets in half the image pairs and rejects nothing cross-modal.

$$ \nexists\, \theta \text{ separating "similar" from "not" for both comparisons} $$ (eq:no-universal-threshold)

### 6.2 Retrieval works while the gap persists

Top-1 retrieval (the correct caption ranked first) was **0.173** against 2000
candidates. Chance is **0.0005**, so that is a factor of **346** better than
guessing. The alignment is real.

That pair of numbers holds the whole tension: **retrieval is excellent, and the
clouds can still be told apart.** A *linear probe* (a simple straight-line
classifier) can tell which modality an embedding came from with accuracy
**0.677** (chance is 0.5). And a typical image embedding sits closer to the image
centroid (**0.089**) than to the text centroid (**0.006**).

{{eq:no-within-modality-term}} explains why this is no contradiction. The loss
optimised ranking across the gap, and it had no term that could have closed the
gap.

### 6.3 Ensembling against selection, quantified

From the measurement: eight templates spanning $[0.184, 0.205]$, ensemble
$0.445$, oracle $0.560$. The *oracle* is the score you would get using the true
class directions, with no wording noise at all.

$$ \text{gain from selecting best} = 0.205 - 0.184 = 0.021 $$
$$ \text{gain from averaging} = 0.445 - 0.205 = 0.240 $$ (eq:ensemble-vs-select)

**A ratio of about 11.** And the ensemble recovers $0.445/0.560 = 79\%$ of the gap
to the oracle. The rest is the part of $w_{t,c}$ that eight samples cannot
average away. That fits {{eq:ensembling-rate}}, which leaves a fraction
$1/\sqrt{8} =
0.354$ of the noise.

> **MATH NOTE:** The single-template accuracies are far below the oracle (0.20
> against 0.56). That is more damage than real CLIP shows from prompt choice
> alone. The toy's per-class wording wobble is made large on purpose, so the
> ensembling effect is visible with eight samples instead of eighty. **The ordering
> and the $1/\sqrt{T}$ mechanism are the parts that carry over.** The size of the
> effect is a modelling choice. In practice, ensembling buys a few points, not
> twenty.

## 7. Internal Mechanics

```mermaid {#fig:clip-training caption="Training and inference share one space and use it differently. The loss (dashed) only ever compares across the diagonal — image against text — which is why eq:no-within-modality-term holds and why the two clouds are free to separate. At inference the class list is text, so it is an argument rather than a trained head."}
flowchart TB
    IMG["images"] --> IE["image tower<br/>(ch:mm-vit)"] --> U["u, normalised"]
    TXT["captions"] --> TE["text tower"] --> V["v, normalised"]
    U --> S["N x N similarity matrix<br/>u . v / tau"]
    V --> S
    S -.->|"softmax over ROWS<br/>and over COLUMNS;<br/>never within a modality"| L["contrastive loss"]
    U2["new image"] --> IE
    C["'a photo of a {class}'<br/>for each candidate class"] --> TE
    IE --> ZS["nearest text = prediction"]
    TE --> ZS
```

### 7.1 What the data actually was

The data was 400 million (image, alt-text) pairs from the web. *Alt-text* is the
short description a web page attaches to an image. Two properties of that
collection decide what the model can and cannot do:

- **A caption describes what a person thought was worth mentioning.** Common
  objects get named. Fine-grained species, technical readings, exact counts and
  spatial relations mostly do not. So CLIP is excellent at "is there a dog?" and
  poor at counting, at fine distinctions, and at "what is left of what".
- **Web text is not even.** It concentrates on the popular, the much-photographed,
  and the English-speaking. Every system built on top inherits that.

**Zero-shot performance is a property of the pretraining data.** It does not carry
over to a domain the web does not caption, such as medical imaging, factory
inspection or satellite images. Checking this before you adopt a zero-shot
pipeline saves a great deal of time.

### 7.2 Prompt engineering as classifier design

Since {{eq:zero-shot-boundary}} depends on the text embeddings, choosing the
wording is designing the classifier:

| Choice | Why it matters |
|---|---|
| `"cat"` vs `"a photo of a cat"` | captions are sentences; bare nouns are off-distribution |
| domain framing (`"a satellite photo of..."`) | moves the whole class set toward the right region |
| disambiguation (`"a crane (bird)"`) | the text tower has no idea which sense you meant |
| ensembling over templates | {{eq:prompt-ensembling}} — worth ~11× selection |

**The third row is a failure people hit and then misdiagnose.** A *polysemous*
class name (one word with several meanings, like "crane") embeds as a blend of
its meanings. The fix is in the sentence, not in the model.

### 7.3 What CLIP features are and are not good for

There are two separate uses, and they have different quality profiles:

- **As a shared space** for retrieval and zero-shot classification. This is what
  CLIP was trained for, and it is excellent at it.
- **As a frozen image backbone** for dense tasks such as segmentation, depth and
  correspondence (matching points between images). Here {{cite:oquab2023dinov2}}
  is the counterweight. Purely self-supervised features, trained with no language
  at all, are *better* at pixel-level tasks.

The reason lies in the objective. {{eq:clip-objective}} rewards whatever tells
captions apart. Captions describe *what is in the image*, not *where* it is or
*how much* there is. **Language supervision optimises for the information
language carries**, and that is only part of what an image contains.

## 8. Implementation

```python {tier=A name=modality-gap}
"""The modality gap: CLIP's shared space is shared, and it is not one region.

Contrastive image-text training puts both modalities in one vector space so a
dot product can compare them (eq:clip-objective). The natural conclusion -- that
an image embedding and a text embedding are now the same kind of object -- is
false, and the way it is false breaks thresholds, clustering, and any index that
mixes modalities.

Image embeddings and text embeddings occupy SEPARATE CONES. The contrastive loss
only ever compares an image against texts and a text against images, so nothing in
it ever asks the two clouds to coincide -- it asks for the right RANKING across
the gap, which a pair of well-separated cones satisfies perfectly
(eq:modality-gap).

This listing trains a small two-tower model and measures the gap, then measures
what the gap does to a similarity threshold.
"""
import numpy as np

rng = np.random.default_rng(53)

N_CONCEPT, DIM_RAW, DIM = 20000, 64, 32
STEPS, BATCH, LR = 4000, 256, 0.5
TAU = 0.07


def unit(x):
    return x / (np.linalg.norm(x, axis=-1, keepdims=True) + 1e-9)


# A latent concept per training pair. The two encoders see the SAME concept
# through different, modality-specific transformations -- which is the situation
# contrastive alignment is meant to handle.
concept = unit(rng.normal(size=(N_CONCEPT, DIM_RAW)))
A_img = rng.normal(size=(DIM_RAW, DIM_RAW)) / np.sqrt(DIM_RAW)
A_txt = rng.normal(size=(DIM_RAW, DIM_RAW)) / np.sqrt(DIM_RAW)
b_img = rng.normal(size=DIM_RAW) * 0.6          # modality-specific offset
b_txt = rng.normal(size=DIM_RAW) * 0.6


def sample(n, distinct=False):
    c = (rng.choice(N_CONCEPT, size=n, replace=False) if distinct
         else rng.integers(0, N_CONCEPT, size=n))
    xi = unit(concept[c] @ A_img + b_img + 0.15 * rng.normal(size=(n, DIM_RAW)))
    xt = unit(concept[c] @ A_txt + b_txt + 0.15 * rng.normal(size=(n, DIM_RAW)))
    return xi, xt, c


Wi = rng.normal(size=(DIM_RAW, DIM)) / np.sqrt(DIM_RAW)
Wt = rng.normal(size=(DIM_RAW, DIM)) / np.sqrt(DIM_RAW)

for step in range(STEPS):
    xi, xt, _ = sample(BATCH)
    zi, zt = unit(xi @ Wi), unit(xt @ Wt)
    S = zi @ zt.T / TAU
    Pi = np.exp(S - S.max(1, keepdims=True)); Pi /= Pi.sum(1, keepdims=True)
    Pt = np.exp(S - S.max(0, keepdims=True)); Pt /= Pt.sum(0, keepdims=True)
    tgt = np.eye(BATCH)
    gS = ((Pi - tgt) + (Pt - tgt).T) / (2 * BATCH * TAU)
    gzi, gzt = gS @ zt, gS.T @ zi
    # Backprop through the L2 normalisation.
    def dnorm(g, z, x):
        n = np.linalg.norm(x, axis=1, keepdims=True) + 1e-9
        return (g - (g * z).sum(1, keepdims=True) * z) / n
    Wi -= LR * (xi.T @ dnorm(gzi, zi, xi @ Wi))
    Wt -= LR * (xt.T @ dnorm(gzt, zt, xt @ Wt))

xi, xt, c = sample(2000, distinct=True)
zi, zt = unit(xi @ Wi), unit(xt @ Wt)

# --- does retrieval work? ---
S = zi @ zt.T
top1 = float((S.argmax(1) == np.arange(len(S))).mean())

# --- the gap, measured as SEPARABILITY rather than as centroid distance ---
# Centroid distance is misleading on a sphere: both means sit near the origin.
# The question that matters is whether the two clouds are distinguishable at
# all, so fit a linear probe to predict which modality an embedding came from.
mi, mt = zi.mean(0), zt.mean(0)
gap = float(np.linalg.norm(mi - mt))
Z = np.vstack([zi, zt])
lab = np.concatenate([np.zeros(len(zi)), np.ones(len(zt))])
Zc = np.hstack([Z, np.ones((len(Z), 1))])
w = np.linalg.lstsq(Zc, 2 * lab - 1, rcond=None)[0]
separability = float(((Zc @ w > 0) == (lab > 0)).mean())
# How far is a typical embedding from its OWN modality's centroid, versus from
# the other modality's? If the clouds were interleaved these would be equal.
own = float(np.mean([unit(mi[None])[0] @ z for z in zi[:800]]))
other = float(np.mean([unit(mt[None])[0] @ z for z in zi[:800]]))

# --- similarity distributions ---
def offdiag(M):
    return M[~np.eye(len(M), dtype=bool)]

ii = offdiag(zi[:600] @ zi[:600].T)
tt = offdiag(zt[:600] @ zt[:600].T)
it_pos = np.diag(zi[:600] @ zt[:600].T)
it_neg = offdiag(zi[:600] @ zt[:600].T)

print(f"trained {STEPS} steps, batch {BATCH}, temperature {TAU}\n")
print(f"image->text retrieval, top-1 of 2000:      {top1:.3f}")
print(f"difference of modality means (norm):       {gap:.3f}")
print(f"chance retrieval rate would be:             {1/len(S):.4f}")
print(f"linear probe -- which modality is this?     {separability:.3f}")
print(f"mean cosine to OWN modality centroid:       {own:.3f}")
print(f"mean cosine to OTHER modality centroid:     {other:.3f}")
print()
print(f"{'similarity between':<34}{'mean':>9}{'p5':>9}{'p95':>9}")
print("-" * 61)
for name, v in (("two images", ii), ("two texts", tt),
                ("an image and ITS text", it_pos),
                ("an image and a random text", it_neg)):
    print(f"{name:<34}{v.mean():>9.3f}{np.percentile(v, 5):>9.3f}"
          f"{np.percentile(v, 95):>9.3f}")

ii_hi = float(np.percentile(ii, 99))
print(f"""
Retrieval works, and by a wide margin: {top1:.3f} top-1 against 2000 candidates
where chance is {1/len(S):.4f}. The alignment succeeded. By the measure the
objective optimised, there is nothing wrong with this space.

Now the two similarity scales, which is the result. Two random images score
{ii.mean():.3f} on average; an image and its own caption score {it_pos.mean():.3f}.
Those are not the same scale, and the gap is not a quality difference -- it is
where each kind of comparison LIVES. Cross-modal matched pairs sit far above
everything, and within-modality pairs cluster near zero however related their
content is.

So a threshold means different things depending on what it is comparing, and the
two distributions are not merely offset -- they overlap at the tail while
differing fiftyfold in the middle. The 99th percentile of image-image similarity
is {ii_hi:.3f}, which is essentially the MEAN image-caption score
({it_pos.mean():.3f}). So a cutoff at 0.45 admits a typical matched caption and
also the top one per cent of image pairs, while a cutoff at 0.05 admits half the
image pairs and rejects nothing cross-modal. There is no value that separates
"similar" from "not similar" for both kinds of comparison at once.

The linear probe puts the structural version of this at {separability:.3f}: an
embedding carries enough information about WHICH MODALITY produced it that a
linear classifier beats chance at recovering it, and a typical image embedding
sits closer to the image centroid ({own:.3f}) than to the text centroid
({other:.3f}). Be aware that this toy UNDERSTATES the effect -- with real
encoders, deeper towers and web-scale data, the two clouds are close to perfectly
separable, and the reported gap is much larger than the one measured here. The
direction is right and the magnitude is a lower bound.

The reason is in eq:clip-objective and it is not a training failure. The loss only
ever compares an image against texts and a text against images. It therefore
constrains the RANKING across the gap and says nothing whatsoever about where
either cloud sits, so two separated cones with matching internal ordering minimise
it perfectly. Nothing was ever asked to bring them together.

This is ch:emb-similarity's rule with a second modality attached: the score is a
rank, not a measurement. Within one modality that is a caution. Across two it is a
hard constraint, because the offset between the clouds is a property of the
training run -- it moves with temperature, batch size and initialisation -- rather
than a property of the content.

The practical response is the one ch:emb-what-they-are used for anisotropy:
centre each modality separately before comparing within it, calibrate any
threshold on the specific comparison it will be applied to, and never compare a
within-modality score against a cross-modality one. What you must not do is
assume the shared space made the two interchangeable. It made them comparable by
ranking, which is strictly weaker, and is the only thing the loss requested.""")
```

The first listing is about the space. The second is about the classifier built
from it.

```python {tier=A name=prompt-sensitivity}
"""Zero-shot classification is retrieval, and that changes what it depends on.

CLIP classifies without a classifier: embed the image, embed a text description of
each candidate class, and take the nearest (eq:zero-shot-as-retrieval). No head is
trained, no class list is fixed at training time, and the label set can change at
runtime -- which is the property that made the technique matter.

It also means the "classifier" is a set of text embeddings, so its decision
boundary is determined by how the classes were WORDED (eq:zero-shot-boundary).
This listing measures that dependence, and measures the standard mitigation.

The class-name geometry here is deliberately not uniform: some classes are near
neighbours in the shared space and some are isolated, because that is what a real
label set looks like and it is what makes prompt wording matter unevenly.
"""
import numpy as np

rng = np.random.default_rng(61)

N_CLASS, DIM = 40, 48
N_IMG = 4000
N_TEMPLATE = 8


def unit(x):
    return x / (np.linalg.norm(x, axis=-1, keepdims=True) + 1e-9)


# True class directions in the shared space. Half the classes are grouped into
# tight clusters of near-synonyms, which is where prompt wording does damage.
base = unit(rng.normal(size=(N_CLASS // 2, DIM)))
cls_dir = np.zeros((N_CLASS, DIM))
cls_dir[:N_CLASS // 2] = base
for i in range(N_CLASS // 2):
    cls_dir[N_CLASS // 2 + i] = unit(base[i] + 0.45 * rng.normal(size=DIM))
cls_dir = unit(cls_dir)

# Images: the class direction plus content the caption never mentions.
y = rng.integers(0, N_CLASS, size=N_IMG)
img = unit(cls_dir[y] + 0.42 * rng.normal(size=(N_IMG, DIM)))

# A prompt template shifts every class embedding by a shared, template-specific
# direction ("a photo of a {}", "a blurry photo of a {}", ...) and adds a small
# per-class wording effect (eq:template-model). The shared component is the
# interesting one: it is the same for every class, so it cannot carry class
# information, and it still moves the decision boundary.
TEMPLATES = []
for t in range(N_TEMPLATE):
    shared = unit(rng.normal(size=DIM)) * rng.uniform(0.15, 0.75)
    per_class = 0.22 * rng.normal(size=(N_CLASS, DIM))
    TEMPLATES.append(unit(cls_dir + shared + per_class))


def accuracy(text_emb):
    return float((img @ text_emb.T).argmax(1).__eq__(y).mean())


print(f"{N_CLASS} classes ({N_CLASS // 2} of them near-synonym pairs), "
      f"{N_IMG} images\n")
print(f"{'prompt template':<22}{'accuracy':>11}")
print("-" * 34)
accs = []
for t in range(N_TEMPLATE):
    a = accuracy(TEMPLATES[t])
    accs.append(a)
    print(f"{'template ' + str(t + 1):<22}{a:>11.3f}")

oracle = accuracy(cls_dir)
ens = accuracy(unit(np.mean(TEMPLATES, axis=0)))
best_single = max(accs)

print("-" * 34)
print(f"{'worst template':<22}{min(accs):>11.3f}")
print(f"{'best template':<22}{best_single:>11.3f}")
print(f"{'ENSEMBLE of all 8':<22}{ens:>11.3f}")
print(f"{'oracle class direction':<22}{oracle:>11.3f}")

print(f"""
Read the single-template rows first. They span {min(accs):.3f} to
{best_single:.3f} -- a spread of {best_single - min(accs):.3f} from nothing but
how the classes were phrased. Identical images, identical class set, identical
model. Only the sentences standing in for the classifier changed.

That is eq:zero-shot-as-retrieval's direct consequence and it is easy to miss.
There is no trained head, so the boundary between two classes is the
perpendicular bisector of their two TEXT embeddings, and a template moves those
embeddings. A zero-shot classifier IS a set of sentences, so its errors are
sentence errors.

Now compare every single template against the oracle row, {oracle:.3f}, which
uses the true class directions with no wording at all. The best template reaches
{best_single:.3f}. Wording is not costing a couple of points here -- it is costing
most of the available accuracy, because each template adds a direction to every
class embedding that has nothing to do with the class.

And now the row that changes what you should DO about it. The ensemble -- the
mean of all eight templates' embeddings, re-normalised -- scores {ens:.3f}. That
is {ens - best_single:.3f} above the best single template, while CHOOSING the
best template rather than the worst was worth only
{best_single - min(accs):.3f}. Averaging is worth {(ens - best_single) / max(best_single - min(accs), 1e-9):.0f} times as much as
selecting.

The mechanism is why this generalises. Each template contributes two nuisance
terms: a shared direction added to every class, and a per-class wording effect.
Neither carries class information, and both are independent across templates, so
their average shrinks like 1/sqrt(N) while the class direction -- common to every
template -- survives untouched (eq:ensembling-rate). Prompt ensembling is not a
trick; it is averaging out a nuisance variable, and the square-root law says the
returns diminish but do not stop.

The shared component deserves one note because it is counter-intuitive. It is the
SAME vector added to every class, so it cannot possibly carry information that
distinguishes classes -- and it still changes the answer, because adding a
constant vector to points on a sphere and re-normalising does not preserve their
ranking against a query (eq:renormalisation-not-rank-preserving). A perfectly
uninformative change to the prompt moves the decision boundary.

Note also where the damage concentrates. Half of these classes are near-synonym
pairs sitting close together in the space, and those are the pairs a template
shift can reorder; well-separated classes survive any wording. That is why prompt
sensitivity shows up in practice as confusion between specific confusable pairs
rather than as a uniform drop, and why a per-class error breakdown is the right
way to look for it.

The practical conclusion: a zero-shot classifier needs a validation set as much as
a trained one, not to fit weights but to choose sentences -- and the first thing
to do with it is not to pick the best prompt, it is to stop picking one.""")
```

## 9. Practical Example

**Retrieval works, and the clouds stay apart.** Top-1 retrieval is **0.173**
against 2000 candidates, where chance is **0.0005**: a factor of **346**. By the
measure the objective optimised, the alignment succeeded.

**And the space is still two spaces.** A linear probe can tell which modality
produced an embedding, with accuracy **0.677**. A typical image embedding sits
closer to the image centroid (**0.089**) than to the text centroid (**0.006**).
{{eq:no-within-modality-term}} says there was never a term that could have closed
that gap.

**In practice, this shows up as a mismatch of scale.** Two random images:
**0.009**. An image and its own caption: **0.454**. That is a fiftyfold
difference in the typical value.

> **IMPORTANT:** The distributions do not just sit at different levels. They
> **overlap at the tail**. The 99th percentile of image-image similarity is
> **0.444**, essentially the mean image-caption score. So a cutoff at 0.45 lets in
> a typical matched caption *and* the top 1% of image pairs. A cutoff at 0.05 lets
> in half the image pairs and rejects nothing cross-modal.
> {{eq:no-universal-threshold}}: **no single value means "similar" for both kinds
> of comparison.** Any index that mixes modalities and uses one threshold is
> comparing quantities that cannot be compared. Its errors will be systematic by
> modality, not random.

This toy **understates** the effect. With real encoders and web-scale data, the
two clouds are close to perfectly separable. So 0.677 is a lower bound, and the
direction of the result is what carries over.

**Prompt sensitivity, and the fix that actually pays.** Eight templates span
**0.184 to 0.205**. That is a spread of 0.021 from wording alone, with the same
images, classes and model. By {{eq:zero-shot-boundary}}, the boundary is the
perpendicular bisector of two *text* embeddings (the surface exactly halfway
between them). So a zero-shot classifier's errors are sentence errors.

Every single template sits far below the oracle's **0.560**. **The ensemble
reaches 0.445.** That is **0.240 above the best single template**, while
*choosing* the best template over the worst was worth only **0.021**.

**Averaging is worth about eleven times as much as selecting.** The mechanism is
{{eq:ensembling-rate}}. Both nuisance terms vary independently across templates
and shrink as $1/\sqrt{T}$. The class direction is shared by all of them, so it
survives. The ensemble recovers 79% of the gap to the oracle, which fits with
$1/\sqrt{8} = 0.354$ of the nuisance remaining.

**The shared part changes the answer while carrying no information.** It is added
to every class in the same way, so it cannot tell them apart. Yet by
{{eq:renormalisation-not-rank-preserving}}, renormalising after a shared shift
does not preserve the ranking. So the argmax moves anyway.

## 10. Production Considerations

**Never use one similarity threshold across modalities**
({{eq:no-universal-threshold}}). Calibrate a threshold for each type of
comparison.

**Centre each modality separately** (subtract its own average vector) before any
operation within one modality, such as clustering, removing duplicates or finding
nearest neighbours. It is the same fix as the anisotropy correction in
{{ch:emb-what-they-are}}.

**Ensemble prompts; do not hunt for the best one.** You get eleven times the
return, and it takes three lines of code.

**Build a validation set for a zero-shot classifier.** It is not for fitting
weights. It is for choosing sentences, and for finding the easily confused pairs
of classes where wording matters.

**Check that your domain is one the web captions.** Zero-shot performance is a
property of the pretraining data. Medical, industrial and satellite images are
mostly outside it.

**Use CLIP or SigLIP features for retrieval and meaning; use a self-supervised
backbone for dense tasks** ({{cite:oquab2023dinov2}}).

**Pin the model version together with the index.** The gap, the temperature and
the similarity scale all depend on the training run. So embeddings from two CLIP
versions cannot be compared. This is the versioned-schema rule from
{{ch:emb-what-they-are}}, with an extra reason.

**Disambiguate class names with several meanings in the prompt.** The text tower
cannot know which meaning you intended.

## 11. Common Mistakes

**Treating "shared space" as "interchangeable vectors".**

**Using one threshold for both image-image and image-text similarity.**

**Reporting a raw CLIP similarity as an absolute quality score.**

**Picking the best prompt template instead of averaging.**

**Using bare class names** instead of sentences. A text tower trained on captions
has rarely seen a lone noun.

**Using CLIP features for segmentation or depth**, and then concluding that vision
models are bad at it.

**Assuming zero-shot works in a specialist domain.**

**Comparing embeddings across model versions.**

## 12. Failure Modes

**Threshold nonsense in a mixed index.** Symptom: retrieval quality differs
systematically by modality. Cause: {{eq:no-universal-threshold}}.

**Confusable-pair collapse.** Symptom: two similar classes are always confused,
while everything else is fine. Cause: {{eq:zero-shot-boundary}} with text
embeddings that are close together. Fix it in the prompt.

**Polysemy.** Symptom: one class behaves as though it means something else.
Cause: the class name has two meanings and its embedding is a blend.

**Domain mismatch.** Symptom: zero-shot accuracy near chance on a specialist
collection. Prompting cannot fix it.

**Counting and spatial failures.** Symptom: "three cats" and "a cat left of a
dog" fail. Cause: captions rarely state these things, so the objective never
rewarded them.

**Batch-size dependence.** Symptom: a small-scale copy of CLIP does worse for no
obvious reason. Cause: {{eq:clip-objective}} makes batch size part of the loss.
{{cite:zhai2023siglip}} exists to fix this.

**Version skew.** Symptom: retrieval gets worse after a model upgrade, with no
code change. Cause: embeddings from different versions mixed in one index.

## 13. Alternatives

| Alternative | Trades away | When it wins |
|---|---|---|
| SigLIP ({{cite:zhai2023siglip}}) | nothing much | new vision towers; batch size decoupled |
| DINOv2 ({{cite:oquab2023dinov2}}) | language alignment | dense tasks, frozen features |
| supervised classifier | open vocabulary | fixed class set, labels available |
| linear probe on CLIP features | zero-shot flexibility | some labels available; usually much better |
| fine-tuned CLIP | zero-shot generality | in-domain accuracy matters most |
| late-interaction VLM ({{cite:faysse2025colpali}}) | single-vector efficiency | document retrieval |

**The fourth row is the most under-used option.** Suppose you have even a hundred
labelled examples per class. Then a linear probe on frozen CLIP features usually
beats zero-shot by a wide margin. People reach for prompt engineering instead,
because zero-shot is the feature everyone advertises.

## 14. Evaluation

**Report the prompt template**, or nobody can reproduce the result. This is as
important as reporting the model.

**Report accuracy per class.** Prompt sensitivity concentrates on easily confused
pairs, and an overall average hides it.

**Calibrate thresholds for each type of comparison**, and report which one you
used.

**Compare against a linear probe** before you claim a zero-shot result is good.

**Evaluate on your own domain, not on {{cite:russakovsky2015ilsvrc}}.** Zero-shot
ImageNet accuracy says little about a specialist collection.

**For retrieval, report both directions.** Image→text and text→image can differ,
and the difference tells you which tower is weaker.

## 15. Advanced Concepts

**The gap is a free parameter, and you can close it afterwards.**
{{maturity:EMERGING}} {{eq:modality-gap}} shows the loss does not care about the
gap. So you can shrink it after training by sliding one cloud. Doing that changes
the scale of cross-modal similarities without changing any rankings. Whether it
helps depends entirely on whether anything downstream uses absolute scores.

**Temperature sets the scale of the scores.** {{maturity:MATURE}} The learned
$\tau$ controls how sharply the loss focuses on hard negatives, *and* how spread
out the final similarities are. Two models with different $\tau$ produce scores
that cannot be compared. That is a second reason to pin versions.

**A sigmoid loss separates the batch from the objective.**
{{maturity:MATURE}} {{eq:siglip-batch-decoupled}} is a bigger practical
contribution than its benchmark numbers suggest, because it makes small-scale
work meaningful.

**Language supervision optimises for what language carries.**
{{maturity:ESTABLISHED}} The result of {{cite:oquab2023dinov2}}, that
self-supervised features beat language-supervised ones on dense tasks, follows
from {{eq:clip-objective}} rewarding only information that tells captions apart.
**Choose the kind of supervision to match the downstream task, not how popular
the method is.**

**Compositionality is the standing weakness.** {{maturity:EMERGING}} Models like
CLIP behave largely like *bags of concepts*. "A red cube on a blue sphere" and "a
blue cube on a red sphere" get similar embeddings. The contrastive objective
rarely needs to tell them apart, because the negatives in a random batch rarely
differ only in how the parts are arranged. That makes it a data problem as much
as an architecture problem.

## 16. Connection to Previous Chapters

The InfoNCE loss from {{ch:emb-what-they-are}} is {{eq:clip-objective}} with two
towers. Its anisotropy correction is the fix for the modality gap.

The rule from {{ch:emb-similarity}}, "the score is a rank, not a measurement",
becomes {{eq:no-universal-threshold}}. It is a caution within one modality and a
hard constraint across two.

{{ch:mm-vit}} is the image tower, and its {{eq:patch-compression}} limits what
detail can reach this space at all.

The fixed 1000-way head of {{ch:mm-classification}} is what
{{eq:zero-shot-as-retrieval}} replaces.

Looking forward: {{ch:mm-vlms}} uses this tower as its vision front-end.
{{ch:mm-multimodal-rag}} builds an index in this space and inherits the gap. And
the class-agnostic SAM from {{ch:mm-segmentation}} is the natural partner for an
open-vocabulary classifier.

## 17. Exercises

1. Show from {{eq:clip-objective}} that no term involves $u_i \cdot u_j$. State
   what that implies about the geometry within one modality.
2. Derive {{eq:renormalisation-not-rank-preserving}}. Give a two-dimensional
   example where a shared shift changes the argmax.
3. In `modality-gap`, set `b_img` and `b_txt` to zero. What happens to the linear
   probe? What does that tell you about where the gap comes from?
4. In the same listing, sweep `TAU` over $\{0.02, 0.07, 0.2\}$. How do the
   similarity scales move? What does that imply for a fixed threshold?
5. Implement centring per modality and re-measure the probe and the similarity
   tables. What improves, and what does not?
6. In `prompt-sensitivity`, sweep the number of ensembled templates from 1 to 32.
   Does the gain follow the $1/\sqrt{T}$ of {{eq:ensembling-rate}}?
7. Set the per-class wording term to zero, leaving only the shared shift. Does
   ensembling still help, and by how much?
8. Take a real CLIP model. On your own data, measure its modality gap and its
   image-image and image-text similarity distributions. Then check whether any
   threshold in your system is applied across both.

## 18. Interview Questions

1. How does CLIP classify without a classifier?
2. What supervision does CLIP use, and why did that let it scale?
3. What is the modality gap, and why does the loss not remove it?
4. Can you use one similarity threshold for image-image and image-text? Justify
   your answer.
5. Why does the wording of a prompt change a zero-shot prediction?
6. Is it better to pick the best prompt or to average several? By how much?
7. Why is batch size part of CLIP's loss, and what does SigLIP change?
8. When would you use DINOv2 instead of CLIP?
9. Your zero-shot classifier confuses two specific classes. What do you try?
10. You have 100 labelled examples per class. What should you do?

## 19. Research Questions

1. {{eq:modality-gap}} says the gap is unconstrained. Does closing it after
   training ever improve a downstream task, or is it purely cosmetic?
2. {{eq:ensembling-rate}} predicts $1/\sqrt{T}$. Is there a way of choosing
   templates that beats random averaging, by picking *diverse* nuisance
   directions?
3. Failures of composition happen because batch negatives rarely differ only in
   composition. Would hard compositional negatives fix it? What would they cost in
   general performance?
4. Language supervision optimises for what captions carry. Can the missing
   information, such as counts and spatial relations, be added by an extra
   targeted objective without weakening the main one?
5. The learned temperature sets the score scale. Is there a way of setting up the
   model so that similarities can be compared across training runs?

## 20. Chapter Summary

{{cite:radford2021clip}} removed the fixed list of classes. You train two encoders
so that matching image–text pairs are close. Then classification becomes
**retrieval against sentences** ({{eq:zero-shot-as-retrieval}}). The label set is
an argument you pass at run time, and the supervision was already on the web.

**The shared space is shared, but it is not one region.** Retrieval works:
**0.173 top-1 against 2000 candidates where chance is 0.0005**. Yet a linear probe
still recovers the modality at **0.677**. There is no contradiction.
{{eq:no-within-modality-term}} shows the loss has no term comparing an image with
an image, so {{eq:modality-gap}} leaves the separation unconstrained. **It is not
a training defect. The loss simply does not care.**

**In practice, no threshold means one thing.** Two random images score **0.009**,
and an image with its caption **0.454**. They are fiftyfold apart in the middle
and *overlap at the tail*: image-image p99 (the 99th percentile) is **0.444**,
against a matched-caption mean of **0.454**. That is
{{eq:no-universal-threshold}}. Centre each modality separately, calibrate per
comparison, and never compare a within-modality score with a cross-modality one.

**A zero-shot classifier is a set of sentences.** So by
{{eq:zero-shot-boundary}} its errors are sentence errors. They concentrate on
easily confused pairs instead of spreading evenly.

**The fix that pays is not the one people reach for.** Choosing the best of eight
templates instead of the worst was worth **0.021**. Averaging all eight was worth
**0.240**, about **eleven times** as much. {{eq:ensembling-rate}} explains it:
the nuisance terms vary independently across templates and shrink as
$1/\sqrt{T}$, while the class direction survives. **Prompt ensembling averages out
a nuisance variable. It is not a hack.** More strikingly, a shared shift that
carries *no class information at all* still moves predictions, because
{{eq:renormalisation-not-rank-preserving}} makes renormalising change the
ranking.

**Finally, choose the supervision to fit the task.** {{eq:clip-objective}}
rewards whatever tells *captions* apart. Captions describe what is in an image,
not where it is or how much. That is why the purely self-supervised features of
{{cite:oquab2023dinov2}} beat language-supervised ones on dense tasks, and why
CLIP is weak at counting and spatial relations. It is also why the sigmoid loss
of {{cite:zhai2023siglip}} matters: it removes batch size from the objective, and
that is what makes this work reproducible outside a large lab.

## 21. Further Reading

- {{cite:radford2021clip}} for the method. Read Section 3.1.4 on prompt
  engineering. It turns out to be the part that matters most in practice, and
  people usually skip it.
- {{cite:zhai2023siglip}} for the sigmoid loss, and for why separating batch size
  from the objective matters more than the gain on benchmarks.
- {{cite:oquab2023dinov2}} as the counterweight: language supervision is neither
  necessary for strong visual features nor best for dense tasks.
- {{cite:oord2018cpc}} for InfoNCE itself, developed properly in
  {{ch:emb-what-they-are}}.
- {{cite:dosovitskiy2021vit}} for the tower, and {{cite:faysse2025colpali}} for
  what happens when you keep the patch tokens instead of pooling them into one
  vector.
- {{cite:russakovsky2015ilsvrc}} for the benchmark that zero-shot numbers are
  quoted against, and for why that number says less about your domain than it
  seems to.
