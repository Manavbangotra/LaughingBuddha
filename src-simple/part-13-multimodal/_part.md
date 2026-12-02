---
id: part-13-intro
status: final
---

## What this part is for

{{part:12}} ended with an honest admission. Much of what an organisation knows
is not written as text. It sits in tables inside PDFs, and in pages that are
really just pictures of pages. This part gives you the machinery for handling
that kind of material. It also carries a danger that the earlier parts did not.

**The danger is that this part is a history lesson pretending to be a
curriculum.** If you are reading in 2026, you will probably use a
*vision-language model* (VLM) for almost everything in {{ch:mm-classification}}
through {{ch:mm-layout}}. A VLM is a single large model that takes in both images
and text. You will call it, and it will work. So it would be easy to write eleven
chapters of archaeology, digging up old methods nobody uses any more. They would
also be useless to read.

Writing them that way would also be wrong. The reason is this: **a VLM's
failures are the failures of the components it absorbed**. A VLM is built out
of older parts, and it inherits their weak spots. It cannot read small print
because of {{ch:mm-vit}}'s {{eq:patch-compression}}. It miscounts objects because
of {{ch:mm-clip}}'s caption supervision, meaning the way it learned from image
captions. It gets the difference between two chart values wrong because of
{{ch:mm-layout}}'s {{eq:derived-quantity-amplification}}. If you have never seen
those components, you cannot debug them when they go wrong.

> **The rule adopted for this part: teach the older architecture only where its
> failure mode survives into the modern one.** Convolution is taught because
> receptive field still explains what a vision tower can see; anchors get a
> paragraph and NMS gets a section, because NMS's crowd failure is still visible in
> production; the R-CNN lineage gets one table rather than one chapter.

In plain words: an old method earns space here only if its weakness still shows
up in today's models. *Convolution* (sliding a small filter across an image) is
taught in full, because its *receptive field* (how much of the image one output
can "see") still explains what a modern vision model can and cannot see.
*Non-maximum suppression* (NMS, the step that removes duplicate boxes around the
same object) gets a whole section, because it still fails on crowds in real
products. Older ideas that no longer cause trouble get a paragraph or a table
row.

## The organising idea

**Every architecture in this part is a different answer to one question: what is
the unit of visual information, and how many of them can you afford?**

Think of it like a phone camera and a storage budget. You can store many small,
blurry pictures or a few sharp ones. Each architecture below picks a different
"unit" to look at, pays a different price for it, and goes blind to something
different as a result.

```text
   WHAT IS THE UNIT?           WHAT IT COSTS              WHAT IT CANNOT SEE
   ─────────────────────       ──────────────────         ───────────────────
   118 a pixel neighbourhood   O(1) per pixel, shared     beyond its effective
   119 a feature at a scale    depth, and trainability        receptive field
   120 a box                   NMS, anchors              overlapping instances
   121 a pixel, again          resolution vs context     thin structures
   122 a 16x16 patch           O(n^2) attention          sub-patch detail
   123 a whole image           one vector per image      anything compositional
   126 a visual TOKEN          context window            what got downsampled
   128 a frame, mostly         redundant frames          brief events
```

The table reads across in three columns. The first says what unit each chapter
treats as the basic piece of an image. The second says what that choice costs.
The third says what that choice cannot see. Here O(1) means "a fixed small
amount of work", and O(n^2) means "work that grows with the square of the number
of pieces", so doubling the pieces makes the work four times larger.

The thread that runs through the whole part is first stated in
{{ch:mm-cv-fundamentals}} and picked up again in {{ch:mm-video-audio}}:
**resolution is the budget, and every architecture here spends it differently.**
Resolution is how much detail you keep. Every design has to decide where to
spend it. Chapter 126's count of visual tokens (the small pieces a VLM turns an
image into) is really chapter 118's receptive field with a price tag attached.
Chapter 128 spends that same budget in two dimensions at once: across space
inside each frame, and across time between frames.

## Six things worth knowing before you start

**A deep network sees far less than its specification says.**
{{ch:mm-cv-fundamentals}} measures how the *effective* receptive field grows. It
grows as $\sqrt{\text{depth}}$, while the standard textbook formula says it grows
in a straight line with depth. At ten layers, theory says 21 pixels, but the
network really uses about 10.3 of them. So the rule everyone applies is applied
to the wrong number. The gap gets wider the deeper the *backbone* (the main
feature-extracting part of the network) becomes. In plain words: the spec sheet
says the network can see a 21-pixel window, but in practice it mostly pays
attention to about half of that.

**A prior is a constraint: it buys sample efficiency inside its scope and costs
everything outside it.** A *prior* is an assumption built into a model before it
sees any data. {{ch:mm-vit}} measures both sides of that deal. With 100
examples, a convnet (a convolutional network) scores 1.000, which is perfect,
while a transformer is at chance, meaning no better than guessing. But on a task
that is about *position*, the convnet is stuck at chance forever, because
{{eq:pooling-invariance}} threw that information away. More data cannot help
with something the architecture cannot express. In plain words: a built-in
assumption is like a shortcut. It gets you there fast when it fits, and it
leads you nowhere when it does not.

**The aggregate metric hides the failure that matters.**
{{ch:mm-segmentation}} measures overall IoU at 0.881 and boundary IoU at 0.498 on
the same masks. IoU (intersection over union) scores how well a predicted shape
overlaps the true one, from 0 (no overlap) to 1 (perfect). So the shapes look
very good overall (0.881), but along their edges they are only about half right
(0.498). {{ch:mm-detection}} finds that mAP, the standard detection score,
barely punishes duplicate boxes or junk boxes. **In both cases the number
everyone reports is dominated by the part of the problem that was never hard.**
It is like grading a driving test mostly on driving in a straight line.

**CLIP's shared space is shared and it is not one region.** CLIP puts images
and text into one shared space of vectors. {{ch:mm-clip}} shows that its loss
(the score it learns to improve) contains no term comparing an image to an
image. So the *modality gap*, the distance between where images sit and where
text sits, is simply left unconstrained. It is not a bug. {{ch:mm-multimodal-rag}}
then measures what that does to a search index that mixes images and text: 83.4%
of results come from one modality in a corpus that is split 50/50. Three lines of
*centring* (shifting each group so its average sits at the same point) fix it.
In plain words: images and text live in the same city, but in different
neighbourhoods, so a search tends to return only your neighbours.

**Perception errors are amplified by the arithmetic you do next.**
{{ch:mm-layout}} finds that a model reads a chart value with a relative error of
0.0046, which is less than half a percent. But when it subtracts two close
values, the *difference* has a relative error of 0.089, almost 9%. That is a
factor of 19 worse, from the same reading. The reason is that differences are
*ill-conditioned*: small errors in the inputs become large errors in the result.
Ratios are not. **Ask what the arithmetic does to the error before blaming the
model.**

**And almost every recommendation here is a measurement you have not taken.**
Here is the list: the effective receptive field, the orphan-boundary share, the
NMS threshold compared with how crowded your scenes are, the character error
rate on *your* documents, caption coverage, and the shortest event you must not
miss. Each of these decides which architecture you should use. Each one takes
about an afternoon to measure.

## What this part does not cover

Attention and how transformers work are covered in {{part:07}}. {{ch:mm-vit}}
is a chapter about *tokenisation* (cutting an image into pieces the model can
read) and does not derive anything again. The theory of contrastive learning,
which teaches a model by pulling matching pairs together and pushing others
apart, is in {{ch:emb-what-they-are}}. The *architecture* of multimodal RAG
(retrieval-augmented generation over images and text) was covered in
{{ch:rag-structured}}. This part covers the retrieval question and chooses not
to repeat that material. Image generation is completely out of scope. This part
is about perception (seeing) and grounding (linking what is seen to words and
facts). Fine-tuning a vision tower, meaning further training the image part of a
model on your own data, is in {{part:14}}.

## How the chapters build

{{ch:mm-cv-fundamentals}} carries a lot of weight but has few new ideas. Read it
for {{eq:erf-worked}} and {{eq:resolution-tension}}. Every later chapter spends
those two results. {{ch:mm-classification}} is worth reading even if you will
never train a CNN (convolutional neural network). That is because the residual
connection, a shortcut that lets information skip past layers, is the idea from
that era that spread everywhere. The convolution is the one that did not.

{{ch:mm-detection}} and {{ch:mm-segmentation}} are the two chapters most likely to
be skipped. They are also the two most likely to explain a failure you see in
production. The two failures are NMS on crowds, and boundary error hidden by mean
IoU. {{ch:mm-vit}} and {{ch:mm-clip}} are the foundation of everything that
comes after. {{ch:mm-clip}}'s modality gap is the single finding most likely to
save you a week of confused debugging.

{{ch:mm-ocr}} through {{ch:mm-vlms}} form the document stack: reading text from
images, understanding page layout, and combining it all. That is what most real
multimodal systems actually are. {{ch:mm-vlms}} is the chapter to read first if
you are building something today. It is the chapter to read last if you are
learning properly, because most of what it explains happened in earlier
chapters.

{{ch:mm-multimodal-rag}} and {{ch:mm-video-audio}} apply all of it. Both end in
the same place: **measure the property of your data that decides the
architecture, before choosing the architecture.**
