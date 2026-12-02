---
id: part-13-assessment
status: final
---

## How to use this

This assessment has four sections. The knowledge check takes about two hours. It
tells you which chapters to re-read. The assignment has you build a
document-understanding system from start to finish. As in {{part:12}}, what you
hand in is the **measurement table and a decision memo**. That is because every
choice of architecture in this part is settled by a number, and either you
measured that number or you did not. The challenge is open-ended. The interview
section lists questions to practise answering out loud.

No answers are provided. You can answer every question from the chapters.

## Knowledge check

**Fundamentals and resolution**

1. Derive {{eq:translation-equivariance}} from {{eq:convolution}}. Then say where
   the border of the image breaks it.
2. Use {{eq:receptive-field}} to compute the receptive field and the jump of four
   VGG-style blocks. Then compute the *effective* field with {{eq:erf-worked}}.
   Say which of the two numbers the standard design rule should use.
3. The ratio of effective to theoretical receptive field falls as
   $1/\sqrt{n}$. Why? The simulation assumes all weights are equal. Why is that
   the conservative (safe, cautious) choice?
4. {{ch:mm-cv-fundamentals}} measured a dense model at 0.346 on shifted shapes. It
   scored 0.893 when trained on shapes at all positions. What exactly does the
   convolutional prior supply? What does it not supply?
5. State {{eq:resolution-tension}}. Name the answer that each of chapters 121, 122
   and 126 gives to it.

**Classification and the residual connection**

6. State the degradation problem. Explain why {{eq:identity-embedding}} makes it
   surprising. Why is it not overfitting?
7. The measured gradient ratio at depth 32 was 1.8. Why does that make the claim
   "residual connections fix vanishing gradients" an incomplete explanation?
8. Explain {{eq:identity-is-default}}. Then explain why a plain stack failed to
   learn the identity, even at depth 2 and with an adaptive optimiser.
9. Derive {{eq:residual-variance}}. Explain why normalisation is part of the
   structure, not just a training aid.
10. At depths 2 and 4 the plain network *beat* the residual one. Explain why. Say
    what that tells you about adding skip connections to a shallow model.

**Detection and segmentation**

11. Define {{eq:iou}}. Explain why it is a poor regression loss (a poor score to
    train box positions on).
12. State {{eq:crowd-ambiguity}}. Explain why the assumption behind NMS is false
    by definition at a neighbour IoU of 0.36.
13. The best NMS threshold did not move as scenes got more crowded. But the penalty
    for missing it grew 4.4×. Why is that the more dangerous pattern?
14. Prove {{eq:junk-is-free}}. State the condition under which adding one more
    prediction *can* reduce AP.
15. Two detectors scored 0.9557/0.7209 at mAP@0.5 and 0.4180/0.5948 at
    mAP@[.5:.95]. The ranking flips. What does that tell you about reporting a
    single mAP number?
16. Explain {{eq:one-to-one-removes-nms}}. What is DETR's real contribution?
17. Overall IoU read 0.881 while boundary IoU read 0.498. Why? Derive the dilution
    ({{eq:boundary-dilution}}) and say what you should report instead.
18. Why can a structure thinner than the stride never be recovered, at any depth?
19. Derive the gradient ratio in {{eq:ce-imbalance}} at a 0.3% foreground
    fraction. Explain why the optimiser is succeeding here, not failing.
20. Inverse-frequency weighting measured *worse* than plain cross-entropy at 3%
    foreground. Explain why, using {{eq:weighting-overshoot}}.

**Transformers, CLIP, and the vision tower**

21. Compute {{eq:patch-compression}} for $p=16$, $C=3$, $d=768$. Explain why that
    setting is not a coincidence.
22. Attention was 9.3% of FLOPs (the count of arithmetic operations) at 224 px
    and 68.1% at 1024. What does that do to the claim "attention is quadratic"?
23. Using {{eq:halving-patch}}, state the three cost factors that change when the
    patch size halves. Say which one stays the same.
24. A convnet scored 0.495, 0.528, 0.503, 0.514 on a positional task while the
    data grew 64-fold. Why is more data not the answer?
25. State {{eq:no-within-modality-term}}. Derive why the modality gap is left
    unconstrained, rather than being a failure of training.
26. Image-image similarity had a 99th percentile of 0.444. Matched image-text
    pairs had a mean of 0.454. What does this mean for setting thresholds?
27. Choosing the best prompt was worth 0.021. Averaging many prompts (prompt
    ensembling) was worth 0.240. Explain the $1/\sqrt{T}$ mechanism. Explain why
    a shared shift that carries no class information still changes predictions.

**Documents, VLMs, retrieval, video**

28. Convert a 99% character error rate into field accuracy for a 40-character
    field. Then invert {{eq:required-cer}} to find what you need for 99% field
    accuracy.
29. Which OCR errors does a format check catch, and what fraction of them? What
    catches the rest?
30. Derive {{eq:crossover-inverse-length}}. Explain why the same document can need
    two different architectures.
31. Reading-order association scored exactly 0.500 on a two-column form. Show why
    the number is exactly one half, and why it does not depend on how many fields
    there are.
32. Why is a nearly-correct table worse than one that failed completely
    ({{eq:table-misalignment-silent}})?
33. A chart value read to 0.0046 error gave a difference at 0.089 and a ratio at
    0.0066. Explain both. Say which questions the system should refuse.
34. Derive {{eq:legible-times-attended}}. Explain why the best setting moved from
    256 to 1024 tokens between content types.
35. A fixed-query connector recovered 0.213 at *four* facts. Why is that a flat
    tax on every fact, rather than a sudden capacity cliff? What does it explain
    about BLIP-2 versus LLaVA?
36. A mixed index returned 83.4% text from a 50/50 corpus. Explain
    {{eq:modality-bias-in-ranking}} and why centring is safe.
37. Caption indexes scored 0.135 on attributes the caption mentioned and 0.006 on
    ones it left out. Why does raising coverage not fix this
    ({{eq:coverage-tradeoff}})?
38. Derive {{eq:temporal-redundancy}}. Compute the ceiling for a 10-minute video
    with $\tau = 4$ s.
39. A 0.5-second event was caught 0.069, 0.140, 0.259, 0.538 of the time as the
    number of frames doubled. Why is that curve not levelling off? Why does
    $\tau$ not appear?
40. Compute {{eq:required-video-budget}} for reading a 20-pixel timestamp at a
    1-second event in a 5-minute video. What architecture does the answer point
    to?

## Practical assignment: a document-understanding system and its decision memo

Build a system that answers questions over a collection of at least 500 **real**
document pages that you did not generate yourself. Good sources are scanned
invoices, regulatory filings, academic papers with figures, and product manuals.
It must include scans or photographs, not only *born-digital* PDFs (files created
on a computer, never printed). The failures in {{ch:mm-ocr}} and {{ch:mm-layout}}
do not happen on clean text, so you need messy pages to see them.

**Required measurements, before you choose any architecture.**

1. **Character error rate on your own pages.** Label twenty of them by hand.
   Then convert the rate to field accuracy with
   {{eq:field-error-amplification}}, using your real field lengths.
2. **The smallest feature you must read**, measured in pixels at the resolution
   you capture at. Also record the token count that {{eq:tokens-for-feature}}
   implies.
3. **Caption coverage.** Pick thirty images or figures. List the attributes a
   user might search by. Count how many of them a captioning model mentions.
4. **Layout census.** What fraction of your pages are single-column,
   multi-column, forms, or tables? This decides whether
   {{eq:reading-order-loses-2d}} applies to you.

**Required components.**

5. **A parse pipeline that produces a text layer.** Measure the loss at each
   stage ({{eq:pipeline-composition}}). Keep the text as an artefact you can
   reuse.
6. **A layout-aware path, or one that keeps 2D positions**, for whatever fraction
   of your corpus the census says needs it. Evaluate it on **key–value
   association** (matching each label to its value) separately from value
   extraction.
7. **A table extractor with arithmetic validation.** Report accuracy per cell and
   per row ({{eq:table-row-accuracy}}). Add a check that columns which should add
   up do add up.
8. **A VLM path** at two token budgets. Evaluate it against the pipeline on the
   same questions. Record the cost per page.
9. **A retrieval index** that holds both text and page images. Log the mix of
   modalities in the results. **Implement per-modality centring and ablate it**
   (run with and without it to see its effect) ({{eq:per-modality-centring}}).
10. **Silent-error instrumentation.** For numeric fields, measure how often a
    value is corrupted but still parses as a valid number
    ({{eq:silent-numeric-error}}). Implement one redundancy check that catches
    those cases.

**You hand in two artefacts.** The first is a table with one row per
configuration. Its columns are accuracy by question type, cost per page, and
latency. Report field-level accuracy, not CER. Report boundary and structural
accuracy separately from the overall score. The second is a **two-page decision
memo**. Using numbers, it states which architecture you chose for which fraction
of the corpus, what {{eq:ocr-crossover}} said, and which measurement would change
your mind.

## Advanced challenge

Pick one.

**Find your resolution floor.** Measure the effective receptive field
({{eq:erf-worked}}) of the vision tower you use. Also measure its patch
compression ratio ({{eq:patch-compression}}). Predict the smallest text it can
read. Then test that prediction. Render the same page at lower and lower
resolutions until accuracy collapses. Report the gap between what you predicted
and what you measured, and explain it.

**Break your own detector or segmenter.** Measure how crowded your scenes are,
as a distribution. Then find the crowding level at which your NMS threshold starts
deleting real objects ({{eq:crowd-ambiguity}}). Or, for a segmenter, find the
object size at which boundary IoU falls below half of region IoU. Predict the
point from the equations first, then check it. **A well-argued prediction that
misses is a complete answer if you explain the miss.**

**Quantify the modality gap in a system you use.** Take a real CLIP or SigLIP
model and your own data. Measure three things: how linearly separable the two
modalities are (whether a straight line can split images from text), the
distributions of image-image and image-text similarity, and the modality mix of
your top-20 results. Then implement per-modality centring and measure all three
again. Report what improved and what did not. Also report whether any threshold in
your system was being applied across both modalities.

**Price the video question properly.** Pick a video task you care about. Measure
$d$, the shortest event you must not miss, and $s$, the smallest thing you must
see. Compute $B^*$ from {{eq:required-video-budget}}. Compare it with what uniform
sampling at your budget actually gives you. If $B^*$ is larger than your budget,
design and evaluate a temporal cascade: a cheap first stage that flags moments,
then a costly second stage that looks closely. Measure the cheap stage's
**recall** (the share of real events it flags), because that is the ceiling for
the whole system.

## Interview preparation

**"Why can't the model read the small text?"** The cause is patch compression at
the tokeniser, or the resizing of the input image. Both happen before anything a
prompt can reach. A strong answer computes $\rho = p^2C/d$ and asks what
resolution the page was sent at.

**"Is attention the bottleneck in a ViT?"** At benchmark resolution, no. It is
under a tenth of the FLOPs. At document resolution, yes. It is over two thirds.
The question cannot be answered without a resolution.

**"Should we use a transformer or a convnet?"** This is a question about how much
data you have, not about which is correct. And the answer flips on tasks the
convolutional prior rules out. A strong answer asks how much labelled data exists,
and whether the task depends on absolute position in the image.

**"Our detector misses things in busy scenes."** The cause is NMS assuming that
overlap means duplication. Ask for the distribution of neighbour IoU. Point out
that the *penalty* for a wrong threshold grows with crowding, even when the best
threshold itself does not move.

**"Our segmentation IoU is 0.88 and users complain."** Report boundary IoU. The
overall score is dominated by interior pixels that were never in doubt.

**"Our OCR is 99% accurate."** In what units? Convert it to field accuracy for
your field lengths. Then ask which errors get past a format check.

**"Should we drop OCR and use a VLM?"** For which fields? Short, structured
fields favour the pipeline. Long free-text fields favour the model. Also, the
pipeline leaves a text layer that you can index, cite, and cheaply embed again.
That is usually what decides it.

**"Our image search returns mostly text results."** This is the modality gap
showing up in a ranked list. Centre each modality, or combine results by rank
rather than by raw score. A strong answer notices that this is a problem of scale
(the scores of the two modalities sit at different levels), not a problem of
relevance.

**"How many frames should we sample?"** Divide the video's length by the shortest
event you must not miss. If nobody knows that number, finding it is the first job.
For tasks where the evidence lasts a long time, the answer is far fewer frames than
people expect.

**"Can the VLM read this chart and tell me the difference between the bars?"**
It can read each value well, but the difference badly. That is because
differences between close numbers are ill-conditioned: small reading errors become
large errors in the result. Extract the data series into a table and compute the
difference yourself.
