---
id: part-15-intro
status: final
---

## What this part is for

{{part:14}} produced a model. This part is about making that model run on the
hardware you actually have. Of all the parts in the book, it sits closest to the
physical machine.

*Quantization* means storing and computing a model's numbers with fewer bits than
usual. For example, you might keep each weight in 4 bits instead of 16. The model
gets smaller and often faster, but a little less exact.

**The danger is that quantization looks like a menu of methods. In fact it rests on
a small number of physical facts.** You will see people compare GPTQ against AWQ
against Q4_K_M. Those are names of particular methods and file formats. Any such
comparison will be out of date within two years. A part built around it would teach
you nothing that lasts. The facts underneath will still be true:

- A numeric format is a budget split between *range* (how big and how small a
  number it can hold) and *resolution* (how finely it can tell two close numbers
  apart).
- *Decode* is memory-bound, and *prefill* is compute-bound. Decode is the step where
  the model writes one new token at a time. Prefill is the step where it reads your
  whole prompt at once. "Memory-bound" means the speed is limited by how fast you can
  move data from memory, not by how fast you can do the sums.
- The *KV cache* grows with traffic, while the weights do not. The KV cache is the
  stored "keys" and "values" the model keeps for every token it has already seen, so
  it does not have to recompute them. More users and longer conversations mean a
  bigger cache. The weights stay the same size however many people use the model.

> **The rule for this part: teach the arithmetic and the way things fail; mention
> the formats only as examples.** Every chapter must leave you able to *compute*
> whether something fits and *predict* what will break. **If a new file format
> would make a chapter useless, the chapter was written wrong.**

## The organising idea

**Every technique here answers one question: which number are you shortening, and
what does the shortening destroy?**

```text
   WHICH NUMBER              WHAT SHORTENING BUYS       WHAT IT DESTROYS
   ───────────────────────   ────────────────────────   ─────────────────────────
   138 the format itself     range or resolution        whichever you did not pick
   139 (the theory)          the error budget           nothing, until the outliers
   140 weights, INT8/INT4    memory, and decode speed   the outlier channels
   141 weights, on CPU       a model that fits at all   arithmetic throughput
   142 activations, KV       batch size, so throughput  keys and values, unequally
   143 (the arithmetic)      an answer before you buy   comfortable assumptions
   144 (the runtimes)        someone else's choices     visibility into them
   145 (the regime)          latency or throughput      the other one
```

In plain words: each row names one kind of number you can shrink, what you gain by
shrinking it, and what you lose. The numbers on the left are chapter numbers.

The main thread runs through the whole part. It is stated in {{ch:q-formats}} and
picked up again in {{ch:q-throughput-latency}}: **precision is a bandwidth decision,
not a storage decision.** *Bandwidth* is how many bytes per second your hardware can
move from memory to the processor. During decode, the model reads every weight once
for each token and never reuses it. So on a memory-bound device, the number of bits
per weight maps almost linearly onto tokens per second. Halve the bits and you
roughly double the speed. That one fact explains three things. It explains why
4-bit models took over for running AI on your own computer. It explains why
quantization does *not* speed up serving many users at once in large batches. And
it explains why the same technique is essential on a laptop but makes no difference
on a datacentre GPU that is already working flat out.

**A second thread also appeared, one we did not plan.** In every chapter, the number
people quote turned out to be the less important half of the story:

| Chapter | The quoted number | What actually bound |
|---|---|---|
| {{ch:q-theory}} | bits per weight | group size, and outlier ratio |
| {{ch:q-int8-int4}} | the method's error | what the kernel can express |
| {{ch:q-gguf}} | bits saved | unpacking cost, on some machines only |
| {{ch:q-activation-kv}} | cache precision | the allocator |
| {{ch:q-memory-math}} | parameter count | layers × KV heads × head dim |
| {{ch:q-throughput-latency}} | tokens per second | which regime it was measured in |

"What actually bound" means the thing that really set the limit. For example, people
quote "bits per weight", but the real limit was the group size and how extreme the
outlier values were.

**This is not a coincidence that only applies to quantization.** It happens whenever
a field picks a headline number early and then optimises around it. The headline is
usually a correct measurement of something. It is usually not a measurement of the
thing that sets the limit.

## Nine things worth knowing before you start

**A format has one design decision.** A floating-point number is stored as an
*exponent* (which sets how big the number is) and a *mantissa* (which sets the exact
digits). {{ch:q-formats}} tries every way of splitting 16 bits between the
exponent/mantissa parts. It finds **two scoring rules that disagree completely**.
The first rule weights each error by the size of the value, called energy-weighted
error. It picks the largest possible mantissa at every dynamic range. The second
rule counts the values the format cannot represent at all. It picks e≥6 (six or more
exponent bits) when values span eight decades, that is, eight powers of ten. **Both
rules are right. Which one matters depends on the tensor's role** in the model. That
is why FP16 and BF16 both exist, and neither is better than the other.

**Below 16 bits, the scale factor becomes part of the format.** A *scale factor* is a
single number you multiply a whole tensor by, so that its values fit the format
nicely. Unscaled FP8 E4M3 is *worse* than E5M2 on weights. Once you scale it, it is
better, exactly as its designers intended. **An exponent field is a scale for each
value; a scale factor is an exponent for a whole tensor.**

**Quantization error grows with the square root of depth, not in a straight line.**
The measured exponents are **0.52, 0.50, 0.49** across three bit-widths. All are close
to one half, which means a square root. This happens because the errors in different
layers are independent. Independent errors add "in quadrature", like the sides of a
right-angled triangle, and partly cancel. At 80 layers, the error grows by a factor
of nine (the square root of 80 is about nine), not eighty. **The whole practice of
quantization depends on that square root.**

**So correlation is the real threat, and bit-width is a side issue.** Suppose two per
cent of weight columns are 16× larger than the rest. At a fixed 8 bits, that raises
the damage by **16.4×**. Dropping two bits from every weight only costs **4.0×**.
**An outlier does damage by making the step size bigger for its neighbours.** The
*step size* is the gap between two neighbouring values the format can store. One huge
value forces a coarse grid on everyone sharing its scale. The fix is a smaller *group
size*: you give each small group of weights its own scale. That is worth about one
bit of precision, and costs only about a quarter of a bit.

**You validate a quantization recipe on one checkpoint, not on a whole
architecture.** A *checkpoint* is a saved copy of a model at one point in training.
Take one model and apply identical 4-bit quantization at different checkpoints. It
costs **+3.8% at 50 steps and +4008% at 9,600**. Meanwhile the weight norm (the
overall size of the weights) grows from 8.88 to 50.98. In plain words: **a
better-trained model is a more fragile one.** {{cite:kumar2024precisionscaling}}
finds the effect is strong at large scale too. There, extra pretraining eventually
makes the quantized model worse.

**The best-scoring outlier fix cannot be used.** Scaling the activations separately
for each channel scores **0.0109** error at 8 bits, against **0.0186** for SmoothQuant.
But that per-channel scale varies along the *reduction axis*, the axis you add up over
in a dot product. A scale that varies along that axis cannot be pulled out of an INT8
dot product, so integer hardware cannot use it. **SmoothQuant exists to move that
scale onto the weights instead.** That is why production systems use the
second-worst performer. **If you rank these methods by error alone, you get the
answer backwards.**

**Weight-only quantization is a bandwidth technique.** Weight-only means you shrink
the weights but keep the activations at higher precision. At 4 bits, decode performs
**4 FLOPs per byte** it reads. (A FLOP is one floating-point operation, such as one
multiply.) The hardware needs **296** to keep its compute busy. So memory is the
limit, and fewer bits means more speed: **71.4 → 285.7** tokens per second on a
consumer GPU. But there is a cost. Before using a quantized weight, you must
*dequantize* it, turning it back into a normal number. That cost falls **entirely on
the machines quantization exists to serve.** At six operations per weight, both GPU
columns stay unchanged, but a laptop loses **61%** of its speed.

**The KV cache is two tensors that want opposite axes, and the reason is
streaming.** If you compare them in a fixed snapshot, both keys and values prefer a
per-channel scale. But tokens arrive one at a time. With a 32-token warmup, the
recommendation for values flips. A per-channel scale needs the maximum over all
tokens, including ones that have not arrived yet. **One fact about keys meets one
fact about caches.**

**Parameter count barely predicts how many users you can serve.** Take a GPU with
80 GB of memory and a context of 8k tokens. A 70B model with GQA-8 fits **16**
sequences running at the same time. A 7B multi-head model fits **17**. An 8B GQA-8
model fits **69**. (GQA, grouped-query attention, lets several query heads share one
key/value head, which shrinks the cache.) **Ten times the parameters, the same
number of users at once.**

## What this part deliberately does not cover

**Quantization during training** is not covered beyond {{ch:q-formats}}'s basics of
mixed precision. *Quantization-aware training* means training the model while it
already "feels" the rounding. {{ch:q-theory}} names it as the escape route and does
not develop it.

**Serving across many machines, autoscaling and deployment** belong to {{part:23}}.
This part stops at the question "will it fit on one machine, and how fast will it
go?"

**Evaluating quantized models** uses the vocabulary of {{part:25}}. The duty to
measure, from {{cite:kumar2024precisionscaling}}, belongs here. The tools for doing
the measuring do not.

**Attention complexity** belongs to {{part:7}}. {{ch:q-memory-math}} reuses that
work rather than deriving it again.

## How to read it

{{ch:q-formats}} and {{ch:q-theory}} are the foundation, and the rest depends on
them. In particular, every later chapter uses {{eq:scale-group-condition}} and
{{eq:outlier-inflates-the-step}}.

{{ch:q-int8-int4}} is the methods chapter, and it is the one most likely to go out of
date. Read it for the **four distinct ideas** about outliers, and for
{{eq:reduction-axis-constraint}}, which is the part that will last.

{{ch:q-gguf}} through {{ch:q-throughput-latency}} make one argument in four steps.
First, bits become speed on a memory-bound device. Second, the cache becomes the term
that sets the limit. Third, the memory budget decides how many users fit. Fourth,
the regime (one user at a time, or many in a batch) decides which technique is worth
anything. **Read them in order.**

> **One thing to notice on a second reading**: {{ch:q-throughput-latency}} corrects
> the compute-bound crossover point from {{ch:q-gguf}}. That earlier result came from
> setting the KV term to zero. We left the correction visible instead of going back
> and fixing the earlier chapter. The reason: **the simplification is genuinely useful
> at batch 1 and genuinely wrong at batch 64.** Seeing where a model stops working
> teaches you more than only ever meeting models that always work.
