---
id: mm-detection
number: 120
part: XIII
tier: full
status: draft
requires: [mm-cv-fundamentals, mm-classification, ml-metrics, dl-losses]
provides: [detection-as-set-prediction, intersection-over-union,
           non-maximum-suppression, anchor-assignment, average-precision-mechanics,
           bipartite-matching-loss, crowd-ambiguity, confidence-threshold-gap]
citations: [ren2015fasterrcnn, redmon2016yolo, carion2020detr, he2017maskrcnn,
            lin2014coco, lin2017focal, he2016resnet]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

1. State detection as **set prediction**. Explain why that framing, not the
   architecture, is what separates the three families of detectors.
2. Compute IoU, NMS, and average precision from their definitions.
3. Show that NMS builds in a false assumption about crowded scenes, and measure
   what that costs.
4. Explain why **average precision barely punishes duplicates and never punishes
   low-scored junk**. Say what that means for anything you deploy.
5. Say exactly what bipartite matching replaces, and what it costs to replace it.

## 2. Why This Matters

Classification answers *what*. Detection answers *what, where, and how many*. That
last part is what makes it different in structure from everything in
{{ch:mm-classification}}.

A classifier's output always has the same shape: one probability for each class.
A detector's output is a **set whose size varies**. One image might have two
objects, another forty. The loss functions and metrics of ordinary supervised
learning do not handle sets. Everything strange about detection follows from that.
*Anchors* exist because a network cannot output a list of varying length.
*Non-maximum suppression* exists because anchors produce duplicates. And *mAP*
exists because plain accuracy has no meaning for a set.

**Two of those three are hand-designed parts that sit outside the model.**
{{sec:9-practical-example}} shows what they cost. NMS assumes that two boxes which
overlap heavily are two detections of one object. In a crowd, that is exactly
wrong. The measurements: a badly chosen threshold costs 0.064 AP on objects that
are well spread out, and **0.282 on crowded ones**. That is the same mistake made
4.4× more expensive. The damage falls mostly on the images that contain the most
objects.

The metric has its own surprises. **Adding five hundred junk boxes per image does
not lower mAP.** It raises it slightly. So a detector tuned for the reported number
outputs hundreds of predictions per image. And the threshold you actually ship is
a number the metric never told you.

{{maturity:ESTABLISHED}} Two-stage and single-stage detectors.
{{maturity:MATURE}} Set-prediction detectors ({{cite:carion2020detr}}), now the
basis of most new work.

## 3. Prerequisites

You need {{ch:mm-cv-fundamentals}} for the receptive field and the jump, which
decide how precisely a detector can locate things, and {{eq:erf-worked}} in
particular. You need {{ch:mm-classification}} for the backbone used here. You need
{{ch:ml-metrics}} for precision and recall, which mAP combines in a specific way
that has real consequences. And you need {{ch:dl-losses}} for what a loss over a
*set* has to do differently.

## 4. Intuitive Explanation

### The problem is that the answer is a set

$$ \text{image} \;\longrightarrow\; \big\{(b_1, c_1), \dots, (b_n, c_n)\big\}, \quad n \text{ unknown} $$

In plain words: the answer is a collection of boxes, each with a class label, and
the number of boxes is not fixed. Three difficulties come with that for free.
Every detector is a set of answers to them:

1. **Variable length.** A network outputs tensors of a fixed size. How do you
   produce a varying number of things?
2. **No natural order.** $\{A, B\}$ and $\{B, A\}$ are the same answer. So a loss
   that compares them position by position is measuring something meaningless.
3. **Matching.** Before you can compute *any* loss, you must decide which
   prediction goes with which true object. That decision is itself part of the
   design.

### The classical answer, and the bill it leaves

First, fix the length. Spread a large, fixed set of **anchors** (template boxes of
set sizes and shapes) across the image. Predict a box for every anchor, and let
most of them say "nothing here". That solves the length problem. It also solves
the ordering problem, because the anchors have a natural fixed order. Matching is
then solved by a rule: an anchor is responsible for a true object if it overlaps
it enough.

**And that rule creates the duplicate problem.** Several anchors overlap the same
object, and all of them are trained to fire. So one object produces several boxes.
Something must remove the extras. That something is NMS. Sort the boxes by score,
keep the highest, and delete anything that overlaps it by more than $t$. Then
repeat.

Now look at the assumption NMS is making:

> **"These two boxes overlap a lot, therefore they are two detections of one
> object."**

In a photo of one dog, that is true. In a photo of a crowd, two people standing
shoulder to shoulder really do have overlapping boxes, and NMS deletes one of
them. **The assumption fails exactly where objects are packed most tightly.** That
is where detection is most valuable. And no amount of training fixes it, because
NMS runs after the model has finished.

{{sec:9-practical-example}} measures the shape of that failure, and it is not the
shape people expect. The best threshold barely moves. What changes is how much a
wrong threshold *costs*. That cost grows 4.4× from sparse scenes to crowded ones.
**A default tested on sparse images looks fine, and is quietly disastrous on the
crowded ones.**

### The modern answer: make the matching part of the loss

{{cite:carion2020detr}} removes anchors and NMS together. It does this by changing
the *assignment*. The model outputs a fixed number of predictions, say 100. The
loss then finds the **best one-to-one matching** between predictions and true
objects. It penalises each prediction against its match. Predictions left
unmatched are trained to say "nothing".

One-to-one is the whole trick. If only one prediction may claim each object, then
**producing a duplicate is itself a training error**. So the model learns not to
do it. There is nothing left for NMS to remove, and no threshold to tune. Think of
handing out seats at a dinner: each guest gets exactly one chair, so no one ends
up sitting in two.

It is not free. The matching is a global assignment problem, solved for every
image during training. The model must learn to coordinate its predictions with one
another, and that coordination is slow to learn. The original DETR needed far
more *epochs* (passes through the training data) than the detector it replaced.

### The metric shapes the model more than you would like

**mAP does not punish junk.** Take a prediction ranked below every real
detection. It cannot lower precision at any recall level already reached. And if
it happens to land on an object that was missed, it *adds* recall.
{{sec:9-practical-example}} adds 500 noise boxes per image, and mAP goes **up**.

So a detector tuned for a leaderboard outputs everything it can. What you show a
user is controlled by a *confidence threshold*, a cutoff on the score. And **the
metric contains no information about where to set it.** This gap between the
reported number and the deployed system is the most common surprise for people
shipping their first detector.

## 5. Formal Explanation

### 5.1 IoU

$$ \text{IoU}(A, B) = \frac{|A \cap B|}{|A \cup B|} \in [0, 1] $$ (eq:iou)

IoU, *intersection over union*, is the area where two boxes overlap divided by the
total area they cover together. It runs from 0 (no overlap) to 1 (identical boxes).
It is the universal currency of detection. It defines what counts as correct, it
drives NMS, and it appears in the loss.

Note what it is *not*: a distance. It *saturates*, meaning it gets stuck at one
value. Two boxes that do not overlap have IoU 0 whether they are side by side or
on opposite sides of the image. So it gives no gradient pointing toward a distant
target. That is why box regression (learning box coordinates) is trained on the
coordinates directly, and only *evaluated* with IoU.

### 5.2 Anchor assignment

For anchors $\{a_i\}$ and true boxes $\{g_j\}$, the standard rule is:

$$ \text{match}(a_i) = \begin{cases} g_j & \text{if } \text{IoU}(a_i, g_j) \ge \tau_+ \\ \varnothing & \text{if } \max_j \text{IoU}(a_i, g_j) < \tau_- \\ \text{ignored} & \text{otherwise} \end{cases} $$ (eq:anchor-assignment)

**This is one-to-many**: many anchors may match one true object. That design
decision is what makes duplicates unavoidable and NMS necessary. The two are the
same choice, seen once at training time and once at inference time (when the
model is used).

It also creates a severe *class imbalance*. With tens of thousands of anchors and
only a handful of objects, "nothing here" examples outnumber real ones by about a
thousand to one. {{cite:lin2017focal}}'s focal loss exists to deal with that.

### 5.3 Non-maximum suppression

$$ \text{keep } b_i \iff \nexists\, b_j : s_j > s_i \wedge \text{IoU}(b_i, b_j) > t \wedge b_j \text{ kept} $$ (eq:nms)

NMS is greedy (it takes the best option at each step without looking ahead). It
is discrete. It is not differentiable, so it cannot be learned. It has a
hyperparameter, and it is applied after the model. Its hidden claim is:

$$ \text{IoU}(b_i, b_j) > t \;\Longrightarrow\; b_i \text{ and } b_j \text{ describe the same object} $$ (eq:crowd-ambiguity)

{{eq:crowd-ambiguity}} is **false whenever two different objects overlap by
more than $t$**. In {{sec:9-practical-example}}'s most crowded scenes, neighbouring
objects have a true IoU of 0.36. So any $t \le 0.36$ is guaranteed to delete real
detections.

### 5.4 Average precision, and what it rewards

Rank all predictions by score. Going down the list, match each one to a true
object that is not yet claimed, if the IoU is above the threshold. Then add up:

$$ P(k) = \frac{\text{TP}(k)}{k}, \qquad R(k) = \frac{\text{TP}(k)}{|G|}, \qquad \text{AP} = \frac{1}{101}\sum_{r \in \{0, 0.01, \dots, 1\}} \max_{k : R(k) \ge r} P(k) $$ (eq:average-precision)

In plain words: *precision* is the share of your boxes that are right, and
*recall* is the share of real objects you found. AP summarises precision across all
recall levels, using the best precision available at each level.

Two properties follow directly. Both matter more than their obscurity suggests.

**Low-ranked predictions are nearly free.** A prediction at rank $k$ affects only
$P(k')$ for $k' \ge k$. And the interpolated maximum in
{{eq:average-precision}} takes the *best* precision at each recall level. So adding
predictions below every true positive cannot reduce any term already achieved:

$$ \text{AP}(\text{preds} \cup \text{low-scored junk}) \;\gtrsim\; \text{AP}(\text{preds}) $$ (eq:junk-is-free)

**Duplicates are cheap too.** A duplicate ranks just below the box it copies. So
it hurts precision only at high recall, where most of the area has already been
counted. {{sec:9-practical-example}} measures that switching NMS off completely
costs only **0.011** AP on sparse scenes. That means **mAP is not the reason to
run NMS.** The real reason is that a user who sees three boxes on one object sees
a broken product.

### 5.5 Set prediction

Let the model output a fixed number $N$ of predictions, padded out with a "no
object" class. Find:

$$ \hat{\sigma} = \arg\min_{\sigma \in \mathfrak{S}_N} \sum_{i=1}^{N} \mathcal{L}_{\text{match}}\big(y_i,\, \hat{y}_{\sigma(i)}\big) $$ (eq:set-prediction)

You find it with the *Hungarian algorithm*, a classic method for the best
one-to-one pairing. Then you train against $\hat{\sigma}$. Because $\sigma$ is a
**permutation** (a reordering where each item appears once), the assignment is
one-to-one, and:

$$ \text{one-to-one assignment} \;\Longrightarrow\; \text{a duplicate is a training error} \;\Longrightarrow\; \text{no NMS} $$ (eq:one-to-one-removes-nms)

{{eq:one-to-one-removes-nms}} is the chapter's main structural point. **NMS was
never just an inference detail. It was the inference-time result of a choice made
about assignment at training time.** Change the assignment, and the inference step
disappears.

The costs are real. Matching costs $O(N^3)$ per image, which is small in practice.
The serious cost is that the model must learn *global coordination* between its
predictions. Whether prediction 7 should fire depends on whether prediction 12 has
already claimed that object. That is a much harder *credit-assignment* problem
(working out which part deserves blame or praise) than "does this anchor overlap
something". It is why the original model learned slowly.

### 5.6 The three families, in one equation each

$$ \text{two-stage: } \text{propose} \to \text{refine}, \qquad \text{one-stage: } \text{dense predict} \to \text{NMS}, \qquad \text{set: } \text{predict } N \to \text{match} $$ (eq:detector-families)

{{cite:ren2015fasterrcnn}} made the *proposal stage* (the step that suggests
candidate regions) learned and shared. The two-stage family buys accuracy with a
second pass. {{cite:redmon2016yolo}} removed the proposal stage and made detection
a single forward pass, trading some accuracy for speed. {{cite:carion2020detr}}
instead removed the hand-designed components.

## 6. Mathematical Foundation

### 6.1 Why the NMS threshold cannot be right

Suppose neighbouring objects in a scene have a true pairwise IoU with average
$\mu_d$, which rises with density $d$ (how crowded the scene is). NMS with
threshold $t$ makes two kinds of error:

$$ \Prob[\text{delete a real object}] = \Prob[\text{IoU}_{\text{neighbours}} > t] \nearrow d, \qquad \Prob[\text{keep a duplicate}] = \Prob[\text{IoU}_{\text{dup}} < t] \nearrow t $$ (eq:nms-two-errors)

In plain words: set the threshold too high and duplicates survive; set it too low and real
neighbours get deleted. Minimising the total gives a best threshold $t^*(d)$ that
depends on **density**, which is a property of the scene. But one deployed
threshold has to serve every density you will see. So its extra loss is:

$$ \mathbb{E}_d\big[L(t^*_{\text{global}}, d) - L(t^*(d), d)\big] > 0 $$ (eq:threshold-regret)

The gap grows as the range of densities widens. {{sec:9-practical-example}}
measures the second-derivative version of this (how sharply the cost curves). At
$t = 0.3$ the penalty, compared with the best available threshold, is 0.064 when
sparse and **0.282 when crowded**.

> **MATH NOTE:** The measurement did not show $t^*$ *moving*. 0.5 was best in
> every row. {{eq:nms-two-errors}} predicts movement. It does not appear here
> because the IoU of duplicates and the IoU of neighbours stay well apart until
> the most crowded setting. The honest reading is this: density sharpens the
> *curvature* of the loss around $t^*$ before it moves $t^*$ itself. That is the
> more dangerous failure. A wrong threshold stays wrong in the same direction and
> simply costs more and more.

### 6.2 Why junk is free, worked

Take 8 true objects and 7 correct detections ranked 1–7, giving AP $\approx 0.875$.
Add 500 junk boxes with scores below all of them. The precision at every $k \le
7$ is unchanged, so every term $\max_{k: R(k) \ge r} P(k)$ for $r \le 7/8$ is
unchanged. The only new terms are at $r > 7/8$. There, precision was **zero**
before, because that recall was never reached.

So the junk can only add. And suppose one of the 500 lands on the missed object
with IoU $\ge 0.5$. With 500 tries, that is not unlikely. Then recall reaches 1,
and a positive term appears where there was none:

$$ \Delta\text{AP} \;\ge\; 0, \qquad \mathbb{E}[\Delta\text{AP}] > 0 \text{ when junk can hit} $$ (eq:junk-expected-gain)

{{sec:9-practical-example}} measures AP going **0.8542 → 0.8622** as boxes per
image go from 6.9 to 506.8. It is like a lottery where extra tickets are free:
buying more can only help.

### 6.3 The threshold the metric does not give you

To deploy, you need a score cutoff $\theta$. The metric averages over *all*
$\theta$, so it says nothing about any single one. What decides $\theta$ is an
outside requirement. Examples are "no more than one false alarm per hundred
images" or "recall at least 0.9". Each requirement picks out a point on the
precision–recall curve:

$$ \theta^* = \min\{\theta : P(\theta) \ge P_{\text{required}}\} \quad\text{or}\quad \max\{\theta : R(\theta) \ge R_{\text{required}}\} $$ (eq:operating-point)

**{{eq:operating-point}} is the number you ship, and mAP is the number you
report.** They are different numbers that come from different requirements.
Mixing them up is why a detector with excellent mAP can be unusable straight out
of the box.

## 7. Internal Mechanics

```mermaid {#fig:detector-families caption="Three answers to the same set-prediction problem. The dashed box is the part that is not learned: anchor assignment at training time and NMS at inference are the same design decision seen twice (eq:one-to-one-removes-nms). The set-prediction path replaces both with a matching inside the loss, and pays for it in convergence speed."}
flowchart TB
    IM["image"] --> BB["backbone<br/>(ch:mm-classification)"]
    BB --> TWO["two-stage:<br/>propose, then refine"]
    BB --> ONE["one-stage:<br/>dense anchor grid"]
    BB --> SET["set prediction:<br/>N learned queries"]
    TWO --> NMS{"NMS<br/>threshold t"}
    ONE --> NMS
    NMS --> OUT["boxes"]
    SET --> HUN["Hungarian matching<br/>INSIDE the loss"]
    HUN --> OUT
    NMS -.->|"not learned;<br/>assumes overlap = duplicate<br/>(eq:crowd-ambiguity)"| NMS
    OUT --> TH{"confidence threshold<br/>-- NOT given by mAP"}
    TH --> SHIP["what the user sees"]
```

### 7.1 Where the backbone is tapped, and why it matters here

The jump from {{ch:mm-cv-fundamentals}} is the localisation resolution. At stage 4
the jump is 32 pixels. So a detector that predicts only from there cannot place a
box more precisely than that. *Feature pyramids* exist to fix this. They predict
small objects from early, high-resolution stages with small receptive fields, and
large objects from deep stages with large ones.

**Match the effective receptive field to the object size at each level**
({{eq:erf-worked}}), not the theoretical one. A pyramid level whose effective
field is 40 pixels will not classify a 120-pixel object well, however generous its
theoretical field is.

### 7.2 What actually breaks in production detection

Roughly in order of how often it happens:

| Failure | Where it comes from |
|---|---|
| small objects missed | input resize, and {{eq:erf-worked}} at the prediction layer |
| crowded scenes | {{eq:crowd-ambiguity}} |
| too many boxes shown | {{eq:junk-is-free}} plus no {{eq:operating-point}} |
| duplicate boxes | NMS threshold too high, or class-agnostic NMS not applied |
| good mAP, unhappy users | the operating point was never chosen |

**Three of those five are not problems with the model.** They come from the parts
and metrics that sit around the model. That is the argument for knowing this
chapter even when you are calling someone else's detector.

### 7.3 Class-wise versus class-agnostic NMS

This detail causes real bugs. Run NMS separately for each class, and two different
objects that overlap both survive. That is correct. But two *predictions of
different classes* for the **same** object also both survive. The user sees a box
labelled "dog" inside a box labelled "cat". Run NMS across all classes together
(*class-agnostic*), and that is fixed. The cost is deleting real overlapping
objects of different classes, which is common. Think of a person holding a phone.

No setting is right in both cases. That is {{eq:crowd-ambiguity}} showing up a
second time.

## 8. Implementation

```python {tier=A name=nms-and-crowds}
"""Non-maximum suppression: a hand-designed piece of the model, run at inference.

A detector trained with anchors produces many boxes per object, because many
anchors overlap the same thing and all of them are trained to fire. NMS removes
the duplicates by deleting any box that overlaps a higher-scoring one by more
than a threshold (eq:nms).

That step is not learned, has a hyperparameter nobody tunes per deployment, and
makes an assumption that is false in exactly the scenes people care about:
that two boxes overlapping a lot are two detections of ONE object rather than
detections of two objects that happen to be close (eq:crowd-ambiguity).

This listing sweeps the threshold against crowd density and measures average
precision, with IoU, NMS and AP all implemented from scratch so what the metric
rewards is visible.
"""
import numpy as np

rng = np.random.default_rng(19)

IMG, SIZE = 120.0, 24.0        # canvas, object side length
N_SCENE = 80
DETS_PER_OBJ = 4               # anchors that fire on one object
N_FALSE = 12                   # false positives per scene


def iou(a, b):
    """a: (n,4), b: (m,4), boxes as x1,y1,x2,y2. Returns (n,m). eq:iou."""
    x1 = np.maximum(a[:, None, 0], b[None, :, 0])
    y1 = np.maximum(a[:, None, 1], b[None, :, 1])
    x2 = np.minimum(a[:, None, 2], b[None, :, 2])
    y2 = np.minimum(a[:, None, 3], b[None, :, 3])
    inter = np.clip(x2 - x1, 0, None) * np.clip(y2 - y1, 0, None)
    ar_a = (a[:, 2] - a[:, 0]) * (a[:, 3] - a[:, 1])
    ar_b = (b[:, 2] - b[:, 0]) * (b[:, 3] - b[:, 1])
    return inter / (ar_a[:, None] + ar_b[None, :] - inter + 1e-9)


def nms(boxes, scores, thresh):
    """eq:nms -- keep the highest scorer, delete everything overlapping it."""
    order = np.argsort(-scores)
    keep = []
    while len(order):
        i = order[0]
        keep.append(i)
        if len(order) == 1:
            break
        ious = iou(boxes[i:i + 1], boxes[order[1:]])[0]
        order = order[1:][ious <= thresh]
    return np.array(keep, dtype=int)


def scene(spacing):
    """Objects on a jittered grid. Small spacing means a crowded scene."""
    per_side = max(int(IMG // spacing), 1)
    gt = []
    for i in range(per_side):
        for j in range(per_side):
            cx = (i + 0.5) * spacing + rng.normal(scale=spacing * 0.06)
            cy = (j + 0.5) * spacing + rng.normal(scale=spacing * 0.06)
            gt.append([cx - SIZE / 2, cy - SIZE / 2, cx + SIZE / 2, cy + SIZE / 2])
    gt = np.array(gt)

    boxes, scores = [], []
    for g in gt:
        for d in range(DETS_PER_OBJ):
            jit = rng.normal(scale=SIZE * 0.16, size=4)
            boxes.append(g + jit)
            # The best-aligned proposal usually scores highest, but not always.
            scores.append(0.95 - 0.10 * d + rng.normal(scale=0.06))
    for _ in range(N_FALSE):
        cx, cy = rng.uniform(0, IMG, size=2)
        boxes.append([cx - SIZE / 2, cy - SIZE / 2, cx + SIZE / 2, cy + SIZE / 2])
        scores.append(rng.uniform(0.30, 0.80))
    return gt, np.array(boxes), np.array(scores)


def average_precision(gt, boxes, scores, iou_thresh=0.5):
    """eq:average-precision with greedy highest-score-first matching, each
    ground truth claimed once -- the COCO convention, written out so the
    behaviour is visible."""
    if len(boxes) == 0:
        return 0.0
    order = np.argsort(-scores)
    boxes, scores = boxes[order], scores[order]
    ious = iou(boxes, gt)
    claimed = np.zeros(len(gt), dtype=bool)
    tp = np.zeros(len(boxes))
    for i in range(len(boxes)):
        j = int(np.argmax(np.where(claimed, -1.0, ious[i])))
        if ious[i, j] >= iou_thresh and not claimed[j]:
            tp[i], claimed[j] = 1.0, True
    ctp = np.cumsum(tp)
    prec = ctp / np.arange(1, len(tp) + 1)
    rec = ctp / len(gt)
    # 101-point interpolated AP, as COCO computes it.
    ap = 0.0
    for r in np.linspace(0, 1, 101):
        p = prec[rec >= r].max() if (rec >= r).any() else 0.0
        ap += p / 101
    return float(ap)


SPACINGS = (60.0, 30.0, 20.0, 15.0, 12.0)
THRESHOLDS = (0.3, 0.5, 0.7, 0.9, 1.0)

print(f"objects are {SIZE:.0f} px wide on a {IMG:.0f} px canvas; "
      f"{DETS_PER_OBJ} proposals per object\n")
print(f"{'spacing':>9}{'neighbour IoU':>15}{'objects':>9}   "
      + "".join(f"{'t=' + str(t):>9}" for t in THRESHOLDS) + f"{'best t':>9}")
print("-" * 92)

table = {}
for sp in SPACINGS:
    aps = {t: [] for t in THRESHOLDS}
    nbr, nobj = [], 0
    for _ in range(N_SCENE):
        gt, boxes, scores = scene(sp)
        nobj = len(gt)
        m = iou(gt, gt)
        np.fill_diagonal(m, 0)
        nbr.append(float(m.max(axis=1).mean()))
        for t in THRESHOLDS:
            k = nms(boxes, scores, t)
            aps[t].append(average_precision(gt, boxes[k], scores[k]))
    row = {t: float(np.mean(v)) for t, v in aps.items()}
    best = max(row, key=row.get)
    table[sp] = (row, best, float(np.mean(nbr)))
    print(f"{sp:>9.0f}{np.mean(nbr):>15.3f}{nobj:>9}   "
          + "".join(f"{row[t]:>9.3f}" for t in THRESHOLDS) + f"{best:>9.1f}")

sparse, dense = SPACINGS[0], SPACINGS[-1]
gap_sparse = table[sparse][0][0.5] - table[sparse][0][0.3]
gap_dense = table[dense][0][0.5] - table[dense][0][0.3]
print(f"""
Start with the t=1.0 column, which is NMS switched off. In the sparse scene it
scores {table[sparse][0][1.0]:.3f} against the best setting's
{table[sparse][0][0.5]:.3f} -- a gap of only
{table[sparse][0][0.5] - table[sparse][0][1.0]:.3f}, even though every object is
contributing {DETS_PER_OBJ} boxes and three of them are duplicates.

That is worth pausing on, because it is not what the metric is supposed to do.
Average precision barely punishes duplicates: a duplicate scores just below the
box it duplicates, so it damages precision only at the high-recall end of the
curve, where the interpolation has already collected most of the area. So mAP is
not the reason to run NMS. The reason is that a user looking at three boxes
around one object sees a broken detector, which is a fact about the product and
not about the number.

Now the sensitivity, which is the real finding. Compare t=0.3 against the best
setting in each row. In the sparse scene it costs {gap_sparse:.3f}. In the
crowded scene it costs {gap_dense:.3f} -- {gap_dense / gap_sparse:.1f} times as
much, from the same hyperparameter error.

The mechanism is visible in the neighbour-IoU column. At spacing {dense:.0f} two
adjacent objects genuinely overlap by {table[dense][2]:.2f}, so a threshold of
0.3 cannot tell "second detection of one object" from "detection of a second
object" -- and it deletes the second object. NMS assumes high overlap means
duplication, and in a crowd that assumption is simply false.

Note what did NOT happen: the best threshold stayed at 0.5 in every row. Density
does not move the optimum here so much as sharpen the penalty for missing it,
which is the more dangerous shape. A default chosen on sparse validation images
looks entirely fine, and then costs {gap_dense:.3f} of AP on the crowded images
-- the ones with the most objects in them, and usually the ones that matter.

And none of it is trainable. The threshold is applied after the model, so no
amount of training adapts it, and it cannot vary per image because nothing
measures density at inference. That is the argument cite:carion2020detr acts on:
NMS is a piece of the model that was moved out of the model -- a discrete,
non-differentiable, hand-tuned decision about which predictions are duplicates.
Predict a SET directly, with a loss that already forbids two predictions claiming
one object (eq:set-prediction), and the step has nothing left to do.""")
```

The first listing measured what NMS costs. The second measures what the metric
used to judge it actually rewards.

```python {tier=A name=what-map-rewards}
"""What mAP rewards, and why a detector tuned for it is not deployable as-is.

Detection is reported in mAP, and mAP has two properties that shape every
detector built to maximise it. Both are consequences of eq:average-precision
rather than accidents, and both are invisible if you only ever read the number.

First: adding low-scoring predictions can only help (eq:junk-is-free). A
prediction ranked below everything else cannot lower precision at any recall
level already achieved, and it might add recall. So the metric actively rewards
emitting junk.

Second: the IoU threshold is not a detail. mAP@0.5 asks "did you find it" and
mAP@[.5:.95] asks "did you find it and draw the box accurately", and those are
different questions that can rank two detectors in opposite orders.

This listing measures both on the same detections.
"""
import numpy as np

rng = np.random.default_rng(23)

IMG, SIZE = 120.0, 24.0
N_SCENE, N_OBJ = 200, 8


def iou(a, b):
    x1 = np.maximum(a[:, None, 0], b[None, :, 0])
    y1 = np.maximum(a[:, None, 1], b[None, :, 1])
    x2 = np.minimum(a[:, None, 2], b[None, :, 2])
    y2 = np.minimum(a[:, None, 3], b[None, :, 3])
    inter = np.clip(x2 - x1, 0, None) * np.clip(y2 - y1, 0, None)
    ar_a = (a[:, 2] - a[:, 0]) * (a[:, 3] - a[:, 1])
    ar_b = (b[:, 2] - b[:, 0]) * (b[:, 3] - b[:, 1])
    return inter / (ar_a[:, None] + ar_b[None, :] - inter + 1e-9)


def average_precision(gt, boxes, scores, thr):
    if len(boxes) == 0:
        return 0.0
    order = np.argsort(-scores)
    boxes = boxes[order]
    ious = iou(boxes, gt)
    claimed = np.zeros(len(gt), dtype=bool)
    tp = np.zeros(len(boxes))
    for i in range(len(boxes)):
        j = int(np.argmax(np.where(claimed, -1.0, ious[i])))
        if ious[i, j] >= thr and not claimed[j]:
            tp[i], claimed[j] = 1.0, True
    ctp = np.cumsum(tp)
    prec, rec = ctp / np.arange(1, len(tp) + 1), ctp / len(gt)
    return float(sum((prec[rec >= r].max() if (rec >= r).any() else 0.0)
                     for r in np.linspace(0, 1, 101)) / 101)


def coco_map(gt, boxes, scores):
    """mAP@[.5:.95] -- the COCO primary metric, averaged over ten thresholds."""
    return float(np.mean([average_precision(gt, boxes, scores, t)
                          for t in np.arange(0.5, 1.0, 0.05)]))


def make_scene(loc_noise, miss_rate):
    """A detector with two independent weaknesses: how precisely it localises
    (loc_noise) and how often it misses an object entirely (miss_rate)."""
    gt = []
    for _ in range(N_OBJ):
        cx, cy = rng.uniform(SIZE, IMG - SIZE, size=2)
        gt.append([cx - SIZE / 2, cy - SIZE / 2, cx + SIZE / 2, cy + SIZE / 2])
    gt = np.array(gt)
    boxes, scores = [], []
    for g in gt:
        if rng.random() < miss_rate:
            continue
        boxes.append(g + rng.normal(scale=SIZE * loc_noise, size=4))
        scores.append(rng.uniform(0.55, 0.99))
    return gt, np.array(boxes).reshape(-1, 4), np.array(scores)


def junk(n):
    """Confident-looking nonsense, scored below everything real."""
    b, s = [], []
    for _ in range(n):
        cx, cy = rng.uniform(0, IMG, size=2)
        b.append([cx - SIZE / 2, cy - SIZE / 2, cx + SIZE / 2, cy + SIZE / 2])
        s.append(rng.uniform(0.001, 0.05))
    return np.array(b).reshape(-1, 4), np.array(s)


print("PART 1 -- what happens when you append low-scoring junk predictions\n")
print(f"{'junk boxes added':>18}{'mAP@0.5':>12}{'mAP@[.5:.95]':>16}"
      f"{'boxes per image':>18}")
print("-" * 64)
base = None
for n_junk in (0, 5, 20, 100, 500):
    a5, a95, nb = [], [], []
    for _ in range(N_SCENE):
        gt, boxes, scores = make_scene(0.10, 0.15)
        if n_junk:
            jb, js = junk(n_junk)
            boxes, scores = np.vstack([boxes, jb]), np.concatenate([scores, js])
        a5.append(average_precision(gt, boxes, scores, 0.5))
        a95.append(coco_map(gt, boxes, scores))
        nb.append(len(boxes))
    if base is None:
        base = (float(np.mean(a5)), float(np.mean(a95)))
    print(f"{n_junk:>18}{np.mean(a5):>12.4f}{np.mean(a95):>16.4f}"
          f"{np.mean(nb):>18.1f}")

print("\n\nPART 2 -- two detectors, and which one is better depends on the metric\n")
print(f"{'detector':<34}{'mAP@0.5':>12}{'mAP@[.5:.95]':>16}")
print("-" * 62)
DETECTORS = {
    "A: finds everything, sloppy boxes": (0.11, 0.02),
    "B: precise boxes, misses more":     (0.035, 0.28),
}
res = {}
for name, (loc, miss) in DETECTORS.items():
    a5, a95 = [], []
    for _ in range(N_SCENE):
        gt, boxes, scores = make_scene(loc, miss)
        a5.append(average_precision(gt, boxes, scores, 0.5))
        a95.append(coco_map(gt, boxes, scores))
    res[name] = (float(np.mean(a5)), float(np.mean(a95)))
    print(f"{name:<34}{res[name][0]:>12.4f}{res[name][1]:>16.4f}")

A, B = list(DETECTORS)
print(f"""
Part 1 is the property that shapes every detector's output. Appending 500 junk
boxes per image -- scored near zero, overlapping nothing, pure noise -- moves
mAP@0.5 from {base[0]:.4f} to the last row's value, and the movement is upward or
negligible. It is never a real penalty.

The reason is in eq:average-precision. Precision is only ever evaluated at recall
levels the ranking has already reached, and a box ranked below every real
detection cannot displace anything above it. If one of those junk boxes happens
to land on a missed object, recall goes UP. The metric offers a free lottery
ticket with no cost per ticket.

So a detector tuned to maximise mAP emits hundreds of boxes per image, and the
right number to show a user is not in the metric anywhere. That confidence
threshold has to come from somewhere else -- a precision/recall requirement
someone states in product terms (eq:operating-point) -- and teams that report mAP
and ship the raw output are shipping the lottery tickets.

Part 2 is the other property, and it is why COCO averages over ten IoU
thresholds instead of using one. Detector {A[0]} finds nearly every object and
draws loose boxes. Detector {B[0]} draws tight boxes and misses more of them. At
mAP@0.5 -- which asks only "is there a box roughly here" -- A scores
{res[A][0]:.4f} against B's {res[B][0]:.4f}. Under the stricter average, which
keeps raising the bar for how well the box must fit, the ordering
{'REVERSES' if (res[A][0] > res[B][0]) != (res[A][1] > res[B][1]) else 'holds but narrows sharply'}:
{res[A][1]:.4f} against {res[B][1]:.4f}.

Neither detector is better. They are better at different things, and the metric
chooses which. That is a decision about the application rather than about the
model: a counting system wants A, a robot that has to grasp the object wants B,
and quoting a single mAP hides which question was asked.""")
```

## 9. Practical Example

**What NMS costs, and where.** Switching NMS off completely costs only **0.011**
AP on sparse scenes: 0.832 against 0.843. That is despite every object
contributing four boxes. It is a close cousin of {{eq:junk-is-free}}. Duplicates
rank just below the box they copy, and hurt precision only at high recall.

**So mAP is not the reason to run NMS.** The reason is that a user who sees three
boxes on one object sees a broken detector. That is a fact about the product, not
about the metric. It is worth knowing before you tune the threshold against a
leaderboard.

**The real finding is the sensitivity.** Choosing $t = 0.3$ instead of the best
available threshold costs **0.064** AP on well-separated objects and **0.282** on
crowded ones. It is the same hyperparameter mistake, made **4.4× more
expensive**.

The mechanism shows in the neighbour-IoU column. At the tightest spacing,
neighbouring objects really do overlap by **0.36**. So any threshold below that is
*guaranteed* to delete real detections. {{eq:crowd-ambiguity}} is not roughly
false there. It is false by definition.

> **IMPORTANT:** The best threshold stayed at 0.5 in every row. So the movement of
> $t^*$ predicted by {{eq:nms-two-errors}} did not appear at these densities.
> **What density changed was the curvature, not the location.** That is the more
> dangerous pattern. A default tested on sparse images looks completely correct.
> Then it costs 0.282 AP on exactly the images with the most objects in them. A
> moving optimum would at least show up during validation.

And none of this can be fixed by training. The threshold runs after the model, and
nothing measures density when the model is used. That is the argument
{{cite:carion2020detr}} acts on. {{eq:one-to-one-removes-nms}} is the answer:
change the *assignment*, and the inference step has nothing left to do.

**What the metric rewards.** Adding **500 junk boxes per image** moves mAP@0.5
from 0.8542 to **0.8622**. It goes up. Meanwhile, boxes per image go from 6.9 to
**506.8**. This is exactly {{eq:junk-expected-gain}}. Junk ranked below every true
positive cannot push anything out, and with 500 tries, some of it lands on a missed
object.

**So a detector tuned for mAP outputs everything it can.** The confidence threshold
you actually ship appears nowhere in the metric. {{eq:operating-point}} has to come
from a product requirement.

**And the IoU threshold picks the winner.** Detector A finds nearly everything,
with loose boxes. Detector B draws tight boxes but misses more. At mAP@0.5, A wins
**0.9557 to 0.7209**. Under mAP@[.5:.95], which demands tighter boxes, the order
**reverses**: **0.4180 against 0.5948**.

Neither is better overall. **They are better at different things, and the metric
picks which.** A counting system wants A. A robot that must grasp the object wants
B. A single reported mAP hides which question was asked.

## 10. Production Considerations

**Choose the operating point from a stated requirement**
({{eq:operating-point}}), not from the metric. Write down the false alarm rate you
can accept before you look at any curve.

**Tune the NMS threshold on the density of your own scenes**, and check the most
crowded ones separately. The sparse average will not show you
{{eq:threshold-regret}}.

**Report mAP@0.5 and mAP@[.5:.95] separately.** As measured, they can rank systems
in opposite orders.

**Evaluate by object size.** COCO's split into small, medium and large exists
because {{eq:erf-worked}} makes them different problems.

**Decide between class-wise and class-agnostic NMS on purpose**, and know which
failure you chose.

**Log boxes per image after thresholding.** A sudden rise is the earliest sign that
the scores have drifted.

**Do not resize away small objects.** The most common detection failure happens
before the detector even runs.

**Prefer a set-prediction detector for crowded domains**, unless speed rules it
out. The crowd failure is built into the anchor-based family.

## 11. Common Mistakes

**Shipping the output that maximises mAP.** That means hundreds of boxes per
image.

**Treating the NMS threshold as a constant.** It is really a scene-density setting
that is being held fixed.

**Reporting one mAP number**, which hides the trade between tight boxes and high
recall.

**Comparing detectors at different input resolutions.**

**Using IoU as a regression loss without care.** {{eq:iou}} is flat when boxes do
not overlap, and gives no gradient toward a distant box.

**Ignoring the mismatch between anchor sizes and object sizes.** If all your
objects are smaller than your smallest anchor, {{eq:anchor-assignment}} assigns
nothing. The model then trains on pure background.

**Assuming DETR-style models are drop-in replacements.** They learn slowly and need
different training schedules.

## 12. Failure Modes

**Crowd collapse.** Symptom: recall falls sharply as the number of objects per
image rises. Cause: {{eq:crowd-ambiguity}}. Diagnose it by plotting recall against
scene density.

**Duplicate boxes in production.** Symptom: users report things being counted
twice. Cause: the threshold is too high, or per-class NMS with classes that
overlap.

**Box flood.** Symptom: hundreds of low-confidence boxes. Cause:
{{eq:junk-is-free}} and no chosen operating point.

**Small-object blindness.** Symptom: recall collapses below some area in pixels.
Cause: resizing, the pyramid level, or {{eq:erf-worked}}.

**Score drift.** Symptom: a fixed confidence threshold silently starts behaving
differently after retraining. That happens because scores are not *calibrated*
(made to mean the same thing) across model versions.

**Anchor mismatch.** Symptom: the training loss looks fine, but detection recall is
near zero. Cause: {{eq:anchor-assignment}} never fires.

**Good mAP, bad product.** The most common outcome of all. It means
{{eq:operating-point}} was never chosen.

## 13. Alternatives

| Family | Trades away | When it wins |
|---|---|---|
| two-stage ({{cite:ren2015fasterrcnn}}) | latency | accuracy-first, offline batch |
| one-stage ({{cite:redmon2016yolo}}) | some accuracy | real time, embedded, video |
| set prediction ({{cite:carion2020detr}}) | convergence speed | crowded scenes; no threshold to tune |
| detection via segmentation ({{cite:he2017maskrcnn}}) | compute | when you need masks anyway |
| open-vocabulary detection ({{ch:mm-clip}}) | closed-set accuracy | classes not known at training time |
| a VLM asked to point | precision, latency, throughput | few images, novel classes, no training budget |

**The last row is now a real option**, and it is worth saying plainly. For a task
with few images and no labelled data, prompting a vision-language model
({{ch:mm-vlms}}) beats training a detector. It stops being competitive as soon as
throughput (images per second) or precise box placement matters.

## 14. Evaluation

**Report mAP@0.5 and mAP@[.5:.95] separately**, plus a breakdown by object size.

**Report the operating point** alongside mAP. That means precision and recall at
the threshold you ship. That pair is what the system actually does.

**Split results by scene density.** The overall number hides the crowd failure
completely.

**Count boxes per image** before and after thresholding.

**Evaluate localisation and classification separately.** A box in the right place
with the wrong label, and a right label in the wrong place, are different bugs.
mAP merges them.

**Use a fixed evaluation resolution**, and state it.

## 15. Advanced Concepts

**Soft-NMS and learned NMS.** {{maturity:MATURE}} Instead of deleting a
neighbour, lower its score. Then a real second object survives with a reduced
score. This softens {{eq:crowd-ambiguity}} without solving it, and it adds a second
hyperparameter.

**One-to-one assignment as the real contribution.**
{{maturity:MATURE}} {{eq:one-to-one-removes-nms}} is what removes NMS, not the
transformer. Later work applied one-to-one matching to convolutional detectors and
removed NMS there too. That is the clean statement of what
{{cite:carion2020detr}} really showed.

**IoU-based regression losses.** {{maturity:MATURE}} GIoU and the losses that
followed extend {{eq:iou}} with a term that still carries information when boxes do
not overlap. That fixes the flat-gradient problem directly, instead of working
around it.

**The metric as a design constraint.** {{maturity:ESTABLISHED}}
{{eq:junk-is-free}} means the research community optimised for a metric that
rewards *verbosity* (saying too much). Every deployed detector then needs a
threshold the metric never specified. **A metric that cannot be shipped shapes
models that cannot be shipped.** That is worth remembering well beyond detection.
{{ch:ev-why-hard}} makes the general case.

**Detection as the wrong abstraction.** {{maturity:EMERGING}} A box is a poor
description of an object that is not rectangular. For many later uses,
segmentation ({{ch:mm-segmentation}}) or *keypoints* (marked points such as joints)
are the better output. The box survives partly because {{cite:lin2014coco}} made
it the thing being measured.

## 16. Connection to Previous Chapters

The jump and {{eq:erf-worked}} from {{ch:mm-cv-fundamentals}} decide what a
detector can locate, and at what size. That is why feature pyramids exist.
{{ch:mm-classification}} supplies the backbone. {{eq:pooling-invariance}} is
exactly what a detector must *not* do, because the position it throws away is half
the answer. {{eq:average-precision}} combines {{ch:ml-metrics}}'s precision and
recall in a way that has consequences neither one has on its own.

Looking forward: {{ch:mm-segmentation}} replaces the box with a mask and inherits
the assignment problem. {{ch:mm-vit}} supplies the architecture that
{{cite:carion2020detr}} needed. And {{ch:mm-clip}} makes the set of classes open,
which changes the starting assumption of {{eq:anchor-assignment}} completely.

## 17. Exercises

1. Compute {{eq:iou}} for two 24-pixel boxes offset by 12 pixels along one axis.
   Check it against the listing's neighbour-IoU column.
2. Prove {{eq:junk-is-free}} from {{eq:average-precision}}. State the condition
   under which adding a prediction *can* reduce AP.
3. In `nms-and-crowds`, add a spacing of 8. Does the best threshold finally move?
   Does that match {{eq:nms-two-errors}}?
4. Change the same listing to implement soft-NMS. Does it reduce the penalty in
   crowded scenes? What does it cost in the sparse rows?
5. In `what-map-rewards`, give the junk boxes scores *above* the real detections.
   What happens? Why is that the condition from exercise 2?
6. Implement Hungarian matching for {{eq:set-prediction}} on a small example.
   Check that it produces no duplicates.
7. Using {{eq:operating-point}}, pick a threshold for "at most one false positive
   per ten images" from a precision–recall curve you compute.
8. Take a detector you use. Plot recall against object area in pixels, and against
   scene density. Say which of the modes in {{sec:12-failure-modes}} you have.

## 18. Interview Questions

1. Why is detection harder than classification, in structure?
2. What is NMS, and what assumption does it make?
3. When does that assumption fail, and what does it cost?
4. Why does adding low-confidence boxes not hurt mAP?
5. What threshold do you ship, and where does it come from?
6. Explain the difference between mAP@0.5 and mAP@[.5:.95], and when they disagree.
7. What does bipartite matching replace, and what does it cost?
8. Why is IoU a poor regression loss?
9. Your detector's recall collapses on busy images. Diagnose it.
10. When would you use a VLM instead of a detector?

## 19. Research Questions

1. {{eq:threshold-regret}} says one global threshold is not the best choice. Can
   density be estimated cheaply at inference time, so the threshold adapts for each
   image?
2. {{eq:nms-two-errors}} predicts that $t^*$ moves with density, but the
   measurement shows the curvature changing first. At what density does the best
   threshold actually move? Does that depend on the spread of scores rather than
   on the geometry?
3. One-to-one assignment removes NMS but slows learning. What is the smallest
   change to the matching that restores learning speed without bringing back
   duplicates?
4. {{eq:junk-is-free}} shaped a decade of detectors. What metric would reward a set
   of outputs you could actually deploy? Would optimising it change architectures?
5. Boxes survive because they are what gets measured. What would a benchmark that
   measured a downstream task, instead of boxes, select for?

## 20. Chapter Summary

**Detection is set prediction.** That creates three difficulties: variable length,
no natural order, and matching. They produce everything unusual about the field.
Anchors fix the length. The one-to-many rule of {{eq:anchor-assignment}} fixes the
matching. NMS cleans up the duplicates that rule guarantees.

**NMS is a hand-designed part that runs outside the model.** Its claim,
{{eq:crowd-ambiguity}}, is that high overlap means duplication. That is false
whenever two real objects overlap. The measurement: at the tightest spacing,
neighbouring objects really overlap by **0.36**. So any threshold below that
deletes real detections by design.

**The shape of the failure is worse than expected.** The best threshold did not
move across densities. The *penalty for missing it* grew instead: 0.064 AP on
sparse scenes and **0.282 on crowded ones**, a 4.4× increase. So a default tested
on sparse images looks correct, and is quietly disastrous on the images with the
most objects. Those are usually the ones that matter.

**And the metric will not warn you**, because switching NMS off completely costs
only **0.011** AP. mAP is not the reason to run NMS. The user is.

**mAP has two properties that shaped the field.** The first is
{{eq:junk-is-free}}. Adding **500 junk boxes per image** raised mAP@0.5 from 0.8542
to **0.8622**, while boxes per image went from 6.9 to 506.8. The metric rewards
saying too much, so detectors say too much. And the confidence threshold you ship
({{eq:operating-point}}) is nowhere in the reported number. The second is that the
IoU threshold picks the winner. Two detectors ranked **0.9557 to 0.7209** at
mAP@0.5 swap places, to **0.4180 against 0.5948**, under mAP@[.5:.95].

**Bipartite matching removes NMS by changing the assignment, not the
architecture.** That is {{eq:one-to-one-removes-nms}}. If only one prediction may
claim each object, a duplicate is a training error, and there is nothing left to
suppress. The cost is slower learning. The model must learn to coordinate its
predictions with one another.

The general lesson is worth more than the techniques. **A hand-designed inference
step is usually a training-time assignment decision in disguise.** And a metric
that cannot be shipped shapes models that cannot be shipped.

## 21. Further Reading

{{cite:ren2015fasterrcnn}} gives the two-stage architecture. Read it to see how
completely the proposal stage was absorbed into the network.
{{cite:redmon2016yolo}} makes the opposite trade. It is also the clearest
statement of detection as a single regression problem.
{{cite:carion2020detr}} introduces set prediction. Read Section 3 for the matching
loss, and note that the contribution is the assignment rather than the
transformer.
{{cite:he2017maskrcnn}} introduces RoIAlign. It is a lesson in how much a single
rounding step can cost.
{{cite:lin2017focal}} tackles the class imbalance that {{eq:anchor-assignment}}
creates.
{{cite:lin2014coco}} is the benchmark whose conventions are built into every number
in this chapter: the sweep over IoU thresholds, the split by object size, and the
101-point interpolation.
