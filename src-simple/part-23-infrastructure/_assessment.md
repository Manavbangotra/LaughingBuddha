---
id: part-23-assessment
status: draft
---

## How to use this

This assessment has four sections. The knowledge check takes about ninety minutes. The
assignment is a **regime audit**. A *regime* is the set of conditions a result was measured
under, such as batch size, link speed and context length. This part's rule was that every
performance claim is a claim about a regime. The commonest mistake is quoting a number
outside the regime it came from. The challenge problems are open-ended, with no single right
answer. The interview section lists what to practise saying out loud.

No answers are provided. You can answer every question from the chapters.

## Knowledge check

**CPU and GPU fundamentals**

1. Define arithmetic intensity (how many operations you do per byte read from memory). Give
   its value for decode at batch $m$ with $b$ bytes per weight. Why does it not depend on
   model size?
2. A device has 989 TFLOP/s and 3350 GB/s. What is its balance point? What does that
   number mean in practice?
3. Why does a GPU run decode at $0.3\%$ of peak at batch 1? Is that a defect in the GPU?
4. State {{eq:batch-is-the-mechanism-not-an-optimisation}}. Explain why calling batching an
   "optimisation" undersells what it does.
5. Weights are read once per pass, but the KV cache is read once per sequence. Derive the
   crossover context $c^\star(m)$. Explain why it *falls* as batch size grows.
6. Grouped-query attention with four KV heads moves the batch-32 crossover from 772 to
   6176 tokens. Why must you make that decision at training time, not later?
7. CPU decode at batch 1 costs $4.3\times$ as much as a datacentre GPU, not the $309\times$
   the FLOP figures suggest. Explain the gap.

**GPU memory and the roofline**

8. Why is one roofline (one ceiling chart for the whole device) not enough? Give the
   balance points for HBM and for shared memory.
9. FlashAttention cuts HBM traffic $65\times$ at 8192 tokens. Yet it gives only a
   $4.7\times$ speedup, and that speedup does not grow. Explain both numbers.
10. State {{eq:tier-crossing-has-a-ceiling}}. What is the ceiling? Once you reach it, what
    lever is left?
11. State {{eq:batch-times-context-is-the-budget}}. Why are maximum batch and maximum
    context really one setting rather than two?
12. Quantising the cache (storing it in fewer bits) buys $4.0\times$ the token-slots.
    Quantising the weights buys only $1.2\times$. Why the difference?
13. Paging's gain is $1/u$ for length utilisation $u$. What does that tell you about a
    deployment whose requests use their full context window?

**Batching**

14. Derive the utilisation of static batching. Explain why it falls as batch size rises.
15. Continuous batching's gain is $\mathbb{E}[\max]/\bar{L}$. What does that predict about
    trying to reproduce a vendor's reported number?
16. A 3200-token prefill run as its own step costs 347 tokens. Whose tokens are they? Why
    is the victim never the cause?
17. Why is a 263-token prefill chunk free, while a 512-token chunk costs $1.84\times$ a
    decode step? State the mechanism, not just the number.
18. Give the formula for the free chunk size. Explain why you compute it rather than tune
    it by trial and error.
19. Chunking wins at 3200-token prompts, and disaggregation wins at 12,000. What changes
    between the two?

**Parallelism**

20. Derive $C_{\text{tensor}}/C_{\text{pipe}} = 4L/n$. Evaluate it at $L=80$, $n=8$.
21. Tensor parallelism gives $7.76\times$ on a fast link but $0.79\times$ on 25G ethernet.
    What does $0.79\times$ mean? What follows for how you wire the devices together
    (the topology)?
22. Why does the interconnect bandwidth you need rise steeply with the tensor-parallel
    degree? Name both terms and which way each moves.
23. Which parallelism dimension makes a single request faster, and which does not? Give
    the full table.
24. State {{eq:sparsity-erodes-with-batch-size}}. Give the half-coverage batch for 64
    experts at top-2.
25. At batch 128, an MoE model costs $0.99\times$ a dense model of its *total* size.
    Reconcile that with the $7\times$ reported by {{cite:fedus2021switch}}.

**Distributed inference**

26. Why do prefix affinity and load balancing pull against each other? Name the quantity
    each one optimises.
27. The best affinity moves from 1.0 at 12% utilisation to 0.0 at 44%. What property of
    the queueing term causes that?
28. Why does the affinity curve dip at $\alpha = 0.2$? What is happening there?
29. State {{eq:parallel-group-is-one-failure-domain}}. At two replicas, why is a 16-way
    group $256\times$ worse than one device, rather than $16\times$?
30. You have sixteen devices. You can run them as one tensor group, or as four groups in a
    pipeline. Which is more reliable, by how much, and what does it cost you?
31. A failure destroys the in-flight KV cache. How many failures do users see as a result,
    and what prevents them?

**Serving stacks**

32. Why does the same feature get 19% of the credit in one ordering and 61% in another?
33. State {{eq:overlapping-techniques-are-substitutes}}. What does it imply for a roadmap
    that multiplies published speedups together?
34. Launch overhead is $31.0\%$ of a decode step at batch 1 *and* at batch 256. Explain why
    it does not shrink as the batch grows.
35. By how much does the roofline underpredict the step time? How would you tell that apart
    from a problem in the memory system?
36. Why does graph capture's benefit not depend on batch size, when nothing else in this
    part is like that?
37. A 70B bf16 model spends $4.3\%$ of its step on launches. A 3B int4 model spends
    $80.8\%$. What does that imply about quantising small models?

**Kubernetes and autoscaling**

38. Why does GPU utilisation have a dynamic range of only $1.0\times$ here (it barely moves
    at all)?
39. Why is queue depth a good scaling signal in most systems but a bad one in this one?
40. State {{eq:trigger-is-the-reciprocal-of-growth}}. Compute the trigger for a 210-second
    cold start when load doubles every five minutes.
41. Above what ramp rate does reactive autoscaling have no solution? Derive the condition.
42. For a 140 GB model, where does a cold start's time actually go? Give the shares.
43. Why is baking the weights into the container image the worst place to put them?
44. Where you put the weights decides how much of the fleet sits idle: 67% against 19%.
    Trace the chain of cause and effect.

**Cloud, edge, and local**

45. State {{eq:self-hosting-is-a-utilisation-bet}}. At what utilisation does the unit cost
    of self-hosting cross the API price?
46. Why is the true break-even 44,000 Mtok/month (million tokens per month) when the
    fixed-cost calculation gives 15,124?
47. Under what condition is there no break-even at any volume?
48. Operations is 62% of fixed cost, even at a modest estimate. What kind of decision does
    that make self-hosting?
49. An 8B int4 model fits on every device tested. Why is "does it fit?" not the real
    question?
50. A mid-range phone bursts at 22.7 tokens/second and sustains 9.5. Which number does a
    benchmark report, and which does a user actually feel?

## Assignment: a regime audit

Pick a serving deployment you can access. It can be yours, your employer's, or a
self-hosted open-source stack you can instrument (add measurements to). Write an audit with
six sections.

**1. The four numbers.** Compute these from your own system: the arithmetic intensity at
the batch you actually run, your device's balance point, your token-slot budget, and your
kernel count per token. Each one takes a single division or one profiler run. Say which of
the four you already knew before you started.

**2. Regime placement.** For each of the eight chapters, say which regime your deployment
is in. For example: is it memory-bound or compute-bound? Is it above or below the KV
crossover? Above or below the free chunk size? Then mark every place where a configuration
value came from a benchmark or a default that was measured in a different regime.

**3. The roofline residual.** Measure your achieved throughput. Compute what the roofline
predicts, add the launch term, and report the gap that is left over (the *residual*). If
the residual is large, say what you think causes it. If it is small, say so: a model that
you have confirmed is a result too.

**4. Two corrections.** Take the two biggest mismatches from sections 2 and 3. Compute what
fixing each one would buy, in the units your team cares about. Rank them by gain per week
of work, using the method from {{ch:sd-latency}}.

**5. The economics.** Compute the utilisation you actually achieve. Compute your true cost
per million tokens, including the cost of operations (the people and work to keep it
running). Compare that with a provider's price. Say whether your current choice to build or
buy is the one the arithmetic supports. If it is not, say what non-money reason justifies
it.

**6. What you could not measure.** List every quantity this audit needed that your
telemetry (your system's recorded measurements) does not keep. As in the audit for
{{part:22}}, this is the most valuable section. It is also the reason to do the exercise
before you urgently need it.

Length: six to ten pages and a spreadsheet.

## Challenge problems

**A. The batch is over-determined.** Four different results pull on batch size. It is
limited by {{eq:batch-times-context-is-the-budget}}, harmed by
{{eq:kv-traffic-overtakes-weights}}, required by
{{eq:batch-is-the-mechanism-not-an-optimisation}}, and eroded by
{{eq:sparsity-erodes-with-batch-size}}. Write down a single optimisation problem whose
answer is the batch size, with all four constraints in it. Solve it for a workload of your
choice. What does the answer depend on most?

**B. Correlation everywhere.** The part introduction names four places where events are
assumed to be independent. For each one, work out which way the error goes if that
assumption is false. Which of this part's recommendations still hold under strong
correlation, and which flip?

**C. Dynamic chunk sizing.** {{ch:inf-batching}} notes that the free chunk size is
$I^\star - m_t$ for the *instantaneous* batch, meaning the batch at that exact moment. Under
continuous batching that changes every step. Design a scheduler that picks the chunk size
on the fly. Estimate how much it gains over a fixed chunk size, and name what could go
wrong.

**D. Weight-residency-aware scheduling.** {{ch:inf-kubernetes}} observes that a node which
recently served a model still has its weights in page cache (the operating system's copy
of recently read files in memory). That makes a restart far cheaper. Specify the signal
the scheduler should use and the placement policy. Then describe the failure mode when the
scheduler prefers warm nodes that are also the busiest ones.

**E. The two-tier fleet.** {{ch:inf-distributed}} identifies a tension. Affinity routing
wants stable, specialised nodes. Autoscaling wants nodes that are interchangeable and
disposable. Design a fleet with a stable core plus an elastic margin that grows and
shrinks. Price it against both extremes, and say what decides the size of the core.

**F. Where does the balance point go?** Model how the balance point changes over three
hardware generations, using historical growth rates for compute and bandwidth. Which of
this part's conclusions change, and which stay stable?

## Interview preparation

Practise these until your answer comes out as a structure, not as something you are
trying to remember.

1. "Our GPUs show 100% utilisation." — Explain occupancy versus percent-of-peak, and quote
   the batch-1 number.
2. "We got a 5× speedup from the new serving stack." — Ask about the baseline first, then
   which inefficiency it removed, then the regime.
3. "The 8B model fits on the phone." — Talk about bandwidth per gigabyte, then tokens per
   second, then sustained versus burst speed.
4. "We should self-host, our GPU is cheaper per token." — Talk about utilisation, then
   operations, then the crossover.
5. "Adding GPUs did not reduce latency." — Name the four dimensions of parallelism, and
   which one they added.
6. "Our throughput is 30% below the bandwidth prediction." — Point to launch overhead, and
   give the kernel count.
7. "Scaling is too slow." — Break down the cold start, then look at where the weights are
   stored, then do the trigger arithmetic.
8. "This MoE gives us a 600B model at 40B cost." — Ask about batch size, expert coverage,
   and which economics the claim is really about.

All eight follow the same pattern: **name the regime, then the binding quantity, then check
whether the claim was measured in the same regime you operate in.** The *binding* quantity
is the one that really limits you. That one sentence sums up the whole part, and it is the
question worth having ready.
