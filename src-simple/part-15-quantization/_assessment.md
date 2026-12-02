---
id: part-15-assessment
status: final
---

## How to use this

This assessment has four sections. The knowledge check takes about two hours. The
assignment is a **capacity plan with arithmetic**. A capacity plan says how many
users a machine can serve, and how fast. That is what this part is for, and it is
what a real deployment needs before anyone buys hardware. The challenge problems
are open-ended. The interview section lists questions worth practising out loud.

No answers are given. You can answer every question from the chapters.

## Knowledge check

**Formats**

1. Using {{eq:format-is-a-budget}}, work out $x_{\max}$, $x_{\min}^{\text{norm}}$ and $x_{\min}^{\text{sub}}$ for E4M3 and E5M2. These are the largest
   value, the smallest normal value and the smallest subnormal value each format
   can hold.
2. On weights, FP16 gave 8× better relative error than BF16. But FP16 zeroed 9.33%
   of gradients, while BF16 zeroed none. Explain why the better-looking number is
   the wrong one to trust. Use {{eq:underflow-is-not-error}}.
3. The sweep over 16-bit splits gave two answers that disagreed at every dynamic
   range. Explain the disagreement using {{eq:energy-concentrates}}. Then state
   the rule that {{eq:optimal-split}} builds from them.
4. Why is unscaled FP8 E4M3 *worse* than E5M2 on a weight tensor with $\sigma = 0.02$? What changes when you add a scale for the whole tensor?
5. State {{eq:scale-factor-as-exponent}}. Then compute the group size at which a
   16-bit scale costs a quarter of a bit per weight.

**Theory**

6. Derive {{eq:errors-add-in-quadrature}}. Explain what the measured exponents of
   0.52, 0.50 and 0.49 confirm.
7. At 80 layers, how big is the gap between errors that grow with the square root
   and errors that grow in a straight line? Why does the whole practice depend on
   this gap?
8. State {{eq:outlier-inflates-the-step}}. Then compute {{eq:effective-levels}} at
   4 bits for $M/m = 4, 16, 64$.
9. Outliers cost 16.4× at a fixed 8 bits. Losing two bits of width cost 4.0×. What
   does that tell you about how people usually frame the choice of bit-width?
10. In the rows with severe outliers, the fitted exponent drifts to 0.80. Explain
    why. Then explain why this is not a real change in how errors accumulate.
11. The relative damage from identical 4-bit quantization grew from +3.8% to
    +4008% across checkpoints. Name both mechanisms in
    {{eq:fragility-grows-with-training}}. Then name the two caveats the listing
    states.

**INT8, INT4, and the four remedies**

12. Derive {{eq:outlier-budget}}. Explain why outliers became urgent at exactly
    the moment 4-bit did.
13. Scaling activations per channel scored best, yet nobody uses it. Explain why,
    using {{eq:reduction-axis-constraint}}. Then say what SmoothQuant does about
    it.
14. Check {{eq:difficulty-migration}} with algebra. What does it change about the
    model? What does it change about what the quantizer sees?
15. State {{eq:output-error-is-the-target}}. Explain why the size of a weight is
    the wrong way to measure how important it is.
16. Explain {{eq:rotation-flattens}}. Compute the outlier ratio after rotation at $k = 4096$. Why does rotation work better as the model gets wider?
17. GPTQ had worse weight error but better output error. Prove
    {{eq:weight-error-floor}}. Say what it implies about how you should check that
    an implementation is correct.
18. With an isotropic calibration set (one with no preferred direction), GPTQ
    scored 0.1603, against 0.1578 for round-to-nearest. State the practical
    warning that follows.

**Bandwidth, cache and budget**

19. Derive {{eq:arithmetic-intensity}} and {{eq:memory-bound-crossover}}. Explain
    why the crossover is *linear* in bit-width.
20. Six extra operations per weight cost a laptop 61% of its speed, and cost both
    GPUs nothing. Explain this with {{eq:dequant-viability}}. Say what it implies
    for how formats should be designed.
21. Bit allocation beat a uniform bit-width by 1.67× at 4 bits, but lost at 3 bits.
    Explain both results. Then state the general lesson about Lagrangian
    allocation (splitting a budget by balancing the marginal gain of each part).
22. Explain why keys want per-channel quantization and values want per-token
    quantization. Use {{eq:group-homogeneity}} *and*
    {{eq:streaming-forces-the-axis}}. Why is a static comparison the wrong
    experiment?
23. State {{eq:partner-absorbs-the-scale}}. Say which of the four axis choices need
    migration.
24. Rank the three levers on KV memory by their measured effect. Say which one you
    can still pull at deployment time.
25. Compute {{eq:inference-budget}} for a 13B GQA-8 model at 32k context and batch
    24. Name the binding term, the one that sets the limit.
26. A 70B GQA-8 model and a 7B MHA model fit the same number of sequences at once.
    Explain why with {{eq:capacity-ratio}}.
27. During prefill at 131k tokens, the score matrix was 2,199 GB. Explain
    {{eq:prefill-is-the-peak}}. Say why no improvement in hardware rescues it.
28. Why does a batch-48 deployment pass every sequential benchmark and then fail in
    production? State both limits in {{eq:admission-control-memory}}.

**Runtimes and regimes**

29. Derive {{eq:static-occupancy}}. Explain the measured 1.94×.
30. What does continuous batching make worse? What does chunked prefill cost?
31. The rejection policy completed 487 of 500 requests. Why can you not compare its
    throughput number with the others?
32. State {{eq:swap-versus-recompute}}. Compute the threshold using the listing's
    constants.
33. Why is {{eq:wasted-work-fraction}} a better health metric than the preemption
    count or the utilisation?
34. Explain {{eq:cache-caps-throughput}}. Explain why the crossover from
    {{ch:q-gguf}} never happens once you include the cache.
35. {{eq:batch-buys-throughput}} contains no parameter count. Explain why. Say what
    that means for choosing a model when throughput is your limit.
36. Why do speculative decoding and batching substitute for each other? Use
    {{eq:speculation-spends-idleness}}.
37. Why should you pick a draft model by how often it agrees with the main model,
    rather than by its own quality?

## Assignment: a capacity plan, with arithmetic

Pick a model you might deploy and a machine you might deploy it on. **You will
hand in a two-page capacity plan and the calculations behind it.** The point is not
to be right about the hardware. The point is to make a plan where every number came
from an equation, not from a benchmark someone else ran.

**Establish the regime**

1. State the **batch size and context length** you expect. Find your place in the
   regime table in {{ch:q-throughput-latency}}. Everything after this depends on
   it.
2. Compute {{eq:memory-bound-crossover}} and {{eq:cache-caps-throughput}} for your
   machine. Are you memory-bound at your batch size now? Will you be at your
   target batch size?
3. Compute {{eq:batch-buys-throughput}}. This is your ceiling. Notice that it does
   not depend on which model you chose.

**Choose the precision**

4. Measure $M/m$ for each weight tensor on the exact checkpoint you will ship. Apply {{eq:outlier-budget}} at each bit-width you are considering.
5. State the **group size and scale precision**. Justify them with
   {{eq:group-size-cost}}, compared against the option of adding one more bit.
6. If you use GPTQ or AWQ, **state the calibration set**. Explain why it matches
   the data you will see in deployment. If it does not match,
   {{sec:9-practical-example}} of {{ch:q-int8-int4}} says what that costs.
7. Measure the **decode speed on the kind of hardware you will deploy on**, not on
   a different kind. Check it against {{eq:dequant-viability}}.

**Size the memory**

8. Compute every term of {{eq:inference-budget}} at your real batch size and
   context. Report the **binding term**.
9. Compute the **prefill peak** for the longest prompt you will accept
   ({{eq:fused-prefill-peak}}). Confirm that fused attention is in use. Set a chunk
   size using {{eq:chunk-size}}.
10. Set **two** admission limits ({{eq:admission-control-memory}}). An admission
    limit decides when a new request is let in. Say what each limit is.
11. Compute {{eq:capacity-not-size}}. State how many sequences you can serve at
    once.

**Choose the configuration**

12. Compute {{eq:slo-to-throughput}} for your latency target. Turn it into a cost
    per million tokens.
13. Choose the **preemption policy** from {{eq:swap-versus-recompute}}, measured on
    your machine. Preemption means pausing a running request to free memory.
14. If you run at low batch sizes, evaluate speculative decoding. **Measure the
    acceptance rate** for a candidate draft model and compute
    {{eq:optimal-depth}}. If you run at high batch sizes, say why you are not
    evaluating it.

**The plan**

State, in this order:

- the regime;
- the binding term;
- the three numbers you measured rather than assumed;
- the biggest lever you did *not* pull, and why;
- **what you would measure again when the checkpoint changes.**

The last item is there because {{eq:fragility-grows-with-training}} makes it
necessary. Almost nobody plans for it.

## Challenge problems

**A. The arithmetic that contradicts a benchmark.** Find a published benchmark for
quantization or serving. Work out the regime it was run in: batch size, context
length and hardware. Compute what this part's equations predict. Where they
disagree, work out which term the benchmark's setup made dominant. **The useful
result is a statement about what the benchmark really measured, not a verdict on
whether it was wrong.**

**B. Effective rank of the outlier problem.** For a real model, measure $M/m$ for each tensor and each activation channel. Find which tensor would fail first at each
bit-width. Does {{eq:outlier-budget}} predict the same order that the real error
per layer shows?

**C. Reconstruct the wasted-work fraction.** For a serving stack you use, derive
{{eq:wasted-work-fraction}} from whatever counters it exposes. If it exposes none,
say what would need to be added. Then push it to 95% cache use and see whether the
number is above zero.

**D. The checkpoint-fragility measurement.** Take two checkpoints of the same
model. They could differ in training length, or be a base model and its
instruction-tuned version. Quantize both in exactly the same way. Does the
direction predicted by {{eq:fragility-grows-with-training}} hold?

**E. The streaming axis experiment.** Add measurement code to a KV cache, and
measure {{eq:group-homogeneity}} on real keys and values. Then measure accuracy **as
a function of position in the sequence**, using chunked per-channel key
quantization. {{eq:streaming-forces-the-axis}} predicts damage that depends on
position. No standard evaluation would reveal it.

**F. Ceiling versus model.** Take two models with very different parameter counts
but similar attention designs. Check the prediction of
{{eq:batch-buys-throughput}} that their maximum decode throughput is the same. **If
it is, that is a strong argument to bring to whoever chooses the models.**

## Interview preparation

**These questions separate people who have deployed this from people who have only
read about it:**

1. FP16 and BF16 are both 16 bits. What is the difference, and which would you use
   for what?
2. Why does quantization error not explode as it passes through an 80-layer model?
3. Which matters more: one more bit, or half the group size?
4. What is missing when someone just says "4-bit"?
5. Your INT8 recipe worked at 7B and fails at 70B. What happened?
6. The best-scoring outlier fix is not used in production. Why?
7. When is GPTQ worse than doing nothing?
8. Why does 4-bit quantization roughly quadruple decode speed, and when does it
   not?
9. Why is a 3-bit format sometimes slower than a 4-bit one?
10. A 70B model at 4 bits is 35 GB. Does it fit on a 48 GB card?
11. Why might a 7B model and a 70B model serve the same number of users?
12. Your deployment passes every load test, then runs out of memory (OOMs) in
    production. What is the likely cause?
13. Why is continuous batching faster, and what does it make worse?
14. Two teams disagree about whether an optimisation helped. How do you settle it
    without repeating either measurement?
15. What sets the maximum decode throughput of a machine, and why is the model not
    part of that answer?

**On the last one**: {{eq:batch-buys-throughput}} is the bandwidth divided by the
cache bytes per token per unit of context. **The single most useful skill from this
part is being able to explain why the parameter count is missing. It follows that,
when choosing a model for throughput, you should read $L$, $h_{\text{kv}}$ and $d_h$ before the number in the model's name.** Those are the number of layers, the
number of key/value heads, and the size of each head.
