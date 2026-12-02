---
id: part-23-intro
status: draft
---

## What this part is for

{{part:22}} treated the model as a sealed box. It had a price and a spread of response
times (a *latency distribution*), and that was all you needed to know. This part opens the
box. The first thing you find inside changes how you should think about everything built on
top of it.

**A GPU is a machine for doing arithmetic, and decode barely does any.**

*Decode* is the phase where the model writes its answer, one token at a time. (A *token* is
a small piece of text, roughly a word or part of a word.) To generate one token, the GPU must
read every weight in the model from memory. It then does only two operations per weight: one
multiply and one add. That gives an *arithmetic intensity* of about **1 operation per byte**.
Arithmetic intensity means how much maths you do for each byte you fetch from memory. A
current datacentre GPU needs about **295** operations per byte before its arithmetic units
become the thing that limits speed. Below that, memory is the limit.

So at batch 1 (one user's request at a time), the device runs at **0.3% of its peak
arithmetic**. Over ninety-nine percent of the silicon you are paying for sits idle. It is
waiting for weights to arrive from memory.

Every technique in this part does one of two things. Either it raises that ratio of maths to
bytes, or it arranges the hardware so that the two phases of a request each get what they
need. (The two phases are *prefill*, which reads the prompt, and *decode*, which writes the
answer.)

> **The rule adopted for this part: every performance claim is a claim about a regime.**
> A *regime* is the set of conditions a result was measured under. A speedup belongs to a
> batch size, an *interconnect* (the link between devices), a context length, and a
> baseline you compared against. The published numbers are honest. But people often quote
> them outside the conditions that produced them. So every chapter states the regime next
> to the number.

## Where the numbers land

| what | number | chapter |
|---|---|---|
| Decode arithmetic intensity vs a datacentre GPU's balance point | **1.0** against **295** | {{ch:inf-cpu-gpu}} |
| Utilisation at batch 1, and at batch 256 | **$0.3\%$** to **$86.7\%$** | {{ch:inf-cpu-gpu}} |
| KV-cache crossover context, batch 1 vs batch 128 | **$24{,}704$** to **$193$** tokens | {{ch:inf-cpu-gpu}} |
| FlashAttention's HBM traffic reduction at 8192 tokens | **$65\times$**, for a flat **$4.7\times$** speedup | {{ch:inf-gpu-memory}} |
| Token-slot budget on an 80 GB device | **$476{,}837$**, one curve not two settings | {{ch:inf-gpu-memory}} |
| Static batching utilisation at batch 32 | **$13.4\%$** | {{ch:inf-batching}} |
| Free prefill chunk at batch 32 | **263 tokens**, then a cliff | {{ch:inf-batching}} |
| Tensor parallelism at 8 devices, fast link vs 25G | **$7.76\times$** vs **$0.79\times$** | {{ch:inf-parallelism}} |
| MoE experts touched, batch 1 vs batch 128 | **$3.1\%$** to **$98.3\%$** | {{ch:inf-parallelism}} |
| 16-way tensor group availability vs one device | **$16\times$** the downtime, **$256\times$** at two replicas | {{ch:inf-distributed}} |
| Kernel-launch share of a decode step | **$31.0\%$**, constant from batch 1 to 256 | {{ch:inf-serving-stacks}} |
| Cold start from a container image vs page cache | **486.5s** vs **93.2s** | {{ch:inf-kubernetes}} |
| Self-hosting break-even | **44,000 Mtok/month**, against a naive **15,124** | {{ch:inf-edge}} |

## The organising idea

**Every chapter finds that the quantity people optimise is not the quantity that binds.**

A quantity *binds* when it is the real limit, the thing that actually stops you.

That is a different failure from the one in {{part:22}}. There, the measuring tool was
silent: it simply did not report the problem. Here the tool is loud and correct, but it is
pointed at the wrong thing.

```text
   CHAPTER                  WHAT PEOPLE OPTIMISE      WHAT ACTUALLY BINDS
   ──────────────────────   ───────────────────────   ────────────────────────
   197 CPU and GPU          FLOP/s on the datasheet   bytes per token
   198 GPU memory           does the model fit        batch x context product
   199 batching             the batch size            how the batch is formed
   200 parallelism          how many devices          which dimension, what link
   201 distributed          routing efficiency        the failure domain
   202 serving stacks       the headline speedup      which inefficiency remains
   203 Kubernetes           the autoscaler            where the weights are stored
   204 cloud and edge       price per token           utilisation and bandwidth
```

Read that last column from top to bottom. Not one of those quantities shows up on a default
dashboard, in a vendor's datasheet, or in a standard configuration file. **Every one of
them has to be computed deliberately.** You have to go and work it out on purpose. The good
news is that each one is a single division away from data the system already has.

## The three through-lines

**First: the batch is the axis everything turns on, and the things you want from it
conflict.**

A *batch* is a group of requests the GPU handles together in one step. Batching is what
makes a GPU worth using for decode at all. It lifts utilisation from **0.3%** to **86.7%**
of peak. But a larger batch also causes problems. It moves the KV crossover *closer*
({{ch:inf-cpu-gpu}}); that is the context length at which the stored memory of past tokens
(the *KV cache*) starts to cost more to read than the weights. It makes static batching
*worse* ({{ch:inf-batching}}). It wears down the savings of a mixture-of-experts model
*faster* ({{ch:inf-parallelism}}). And it uses up the token-slot budget, the room in memory
that longer contexts also need ({{ch:inf-gpu-memory}}). **Almost every technique in this
part either needs a large batch or is destroyed by one.** Two chapters escape this trap:
graph capture and speculative decoding. Those are the ones worth noticing.

**Second: a constant divided by a constant is a constant.**

{{ch:inf-cpu-gpu}} showed that decode step time is *flat* below the balance point. The
reason is simple: the GPU reads the weights once per step, however many requests are in the
batch. That single fact produces three of this part's most surprising results. Prefill
chunks ride free until exactly 263 tokens ({{ch:inf-batching}}). Launch overhead is **31%**
of every step at every batch size ({{ch:inf-serving-stacks}}). And GPU utilisation reports
**100%** at every load ({{ch:inf-kubernetes}}). Three different chapters, one mechanism.

**Third: the same product keeps appearing.**

Here "product" means multiplying many numbers together. When you need many parts to all
work, you multiply their chances. Small losses at each part pile up fast.

| Where | The product | Consequence |
|---|---|---|
| {{ch:inf-cpu-gpu}} | coverage across pipeline stages | six stages compose to little |
| {{ch:inf-parallelism}} | expert coverage across a batch | sparsity erodes |
| {{ch:inf-distributed}} | device availability across a group | 16× the downtime |
| {{ch:sd-retrieval-agents}} | per-call reliability across a fan-out | tails amplify |

{{eq:loop-is-not-a-chain}} from {{ch:ag-loop}} appears here for the fifth and sixth times
in this book, now in the form of hardware. **The arithmetic does not care what the
components are.**

## What this part does not settle

**The chunking-versus-disaggregation question is live.** That means experts still disagree.
One approach, from {{cite:agrawal2023sarathi}}, mixes the two phases on the same hardware.
Another, from {{cite:zhong2024distserve}} and {{cite:patel2023splitwise}}, separates them
onto different machines (*disaggregation*). {{ch:inf-batching}} finds that neither one
always wins. The point where one overtakes the other sits inside the range real products
actually work in. A chapter that called either answer settled would be wrong.

**Correlation is assumed away throughout.** Every model in this part assumes that failures
and events are independent, meaning one does not make another more likely. Real systems
break this rule. Devices in the same chassis can fail together. Experts can be chosen
together within a batch. Parallel calls can slow down together because they share the same
network. Each of these violations is noted, but none is measured.

**The balance point is rising.** Each new generation of hardware grows its arithmetic speed
faster than its memory bandwidth. So the batch needed to keep a device fully busy grows
every generation. The methods in this part will still work. The specific numbers have a
shelf life and we know which direction they will move.

## How to read this part

{{ch:inf-cpu-gpu}} is load-bearing for all seven chapters that follow, so do not skip it.
The balance point it defines is the pivot for three later results: the chunking cliff, the
constant launch overhead, and the failure of the autoscaling signal.

If you are diagnosing a real system rather than reading straight through, two chapters give
the quickest wins. {{ch:inf-serving-stacks}} has the cheapest correction in the part:
compare your achieved throughput against the roofline (the hardware's theoretical ceiling)
*plus* the launch term. {{ch:inf-kubernetes}} has the cheapest capacity fix: change where
the weights are stored. You can compute both this afternoon from data you already have.
