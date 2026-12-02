---
id: part-07-assessment
status: final
---

## How to use this

This assessment has four sections.

- The **knowledge check** takes about an hour. Your answers tell you which
  chapters to re-read.
- The **assignment** asks you to build a working transformer from scratch. It
  is the piece of work this part was written for.
- The **challenge** is open-ended. There is no single right result.
- The **interview** section lists what to practise saying out loud.

No answers are provided. Every question can be answered from the chapters.
Looking the answer up is the exercise: the searching is where you learn.

## Knowledge check

**The argument for attention**

1. State the fixed-size bottleneck formally. (This is the problem that a
   recurrent model must squeeze everything it has read into one vector of fixed
   size.) Say why more training does not fix it.
2. Chapter 62 measured the same arithmetic running many times slower as a
   recurrence than as one matmul (one big matrix multiplication). Name the
   theorem that explains this. Say which of its two terms hardware can reduce.
3. Attention does *more* total work than a recurrence at every sequence length.
   So why did it win?
4. Chapter 62 moved a full unit of attention mass (all of the attention weight)
   between two positions, and the output did not change. What does that
   establish? What does it not establish?

**The mechanism**

5. Why does $h$ heads of dimension $d/h$ cost the same as one head of dimension
   $d$? Answer for both parameters and FLOPs (arithmetic operations).
6. Derive the rank bound on a single head's score matrix. (The *rank* is the
   number of independent directions a matrix can express.) What does the bound
   forbid?
7. Chapter 64's measurement showed four heads of width 6 beating one head of
   width 24 at the same total rank. Which operation is responsible, and why?
8. State {{eq:mha-sum}}. Say what three things it allows you to do.
9. Which two matrices per head are *identifiable* (can be pinned down uniquely
   from the model's behaviour), and which four are not?

**Position**

10. Prove that self-attention is permutation-equivariant. (Shuffling the inputs
    just shuffles the outputs the same way.)
11. Derive RoPE's relative-position property. Say why it is *exact* where the
    sinusoidal scheme's is not.
12. Chapter 65 measured RoPE's score statistics as nearly unchanged at unseen
    offsets (distances the model never saw in training). So what exactly fails
    when you run a model past its training length?
13. Why does position interpolation reduce local resolution by exactly the
    scale factor? Why does NTK-aware scaling not?
14. What does ALiBi give up in exchange for its extrapolation (its ability to
    work on longer inputs than it was trained on)?

**The two ends and the middle**

15. Why is an embedding a lookup, while the unembedding is not?
16. Chapter 66 measured a rare token receiving a much larger Adam update than a
    common one, from the same gradient. Explain why, and give the fix.
17. Derive the softmax bottleneck. Is it a limit on training, or on the
    architecture?
18. Derive the crossover point at which weight tying (sharing one matrix for
    the embedding and the unembedding) stops being worth it.
19. What fraction of a transformer's parameters is the feed-forward block? What
    fraction of its FLOPs?
20. State {{eq:residual-stream}}. Say what makes the logit lens type-correct
    (why it is valid to read the middle of the model with the output layer).
21. Why does pre-norm have an exact identity term in its Jacobian (the matrix of
    all its derivatives), while post-norm does not?
22. Chapter 67 measured the residual norm growing as $\sqrt{L}$. Give two
    consequences.

**Architecture and serving**

23. What is the only architectural difference between encoder-only,
    decoder-only and prefix-LM models?
24. Chapter 68 trained a model without a causal mask (the rule that stops each
    position from seeing later ones). It had better training metrics than the
    correct model, yet generated text at chance level. Explain both halves.
25. Give the information-theoretic argument for bidirectional representations
    (ones that see both left and right context). Give the compute argument
    against them.
26. Why can a bidirectional model not have a KV cache?
27. Chapter 69 measured per-token decode latency (the time to produce each new
    token) as nearly flat in context length. Explain this. Say what long
    contexts *are* expensive in.
28. Why can a RoPE-cached key not be moved to a different offset?
29. Why does throwing away token 0 damage a model far more than its content
    would suggest?

**Cost**

30. Derive $6ND$ (the training-cost formula). State its correction term.
31. Attention's FLOP crossover is at $T = 6d$, and its memory crossover is at
    $T \approx 14d/h$. Why does that gap make the phrase "attention is
    quadratic" misleading?
32. How much memory does training a model need, per parameter? How does that
    compare to serving it?
33. Why is Chinchilla-optimal the wrong target for a model that many people
    will use?

**Efficiency**

34. Prove that the online softmax is exact. How long is the proof?
35. What does FlashAttention change? Name two things it does not change.
36. Derive the effective-context ceiling for a windowed model (one where each
    position only looks at a fixed window of recent positions).
37. Why can linear attention not perform exact retrieval?
38. Why can a linear recurrence be parallelised, when a nonlinear one cannot?
39. Chapter 71's honest accounting shows an inverse relationship: the more
    papers a technique has, the less it tends to be used in real systems. Give
    an explanation that is *not* "the field is conservative".

## Practical assignment

**Build a working decoder-only transformer from scratch, in NumPy, with every
component from this part. Then show that each component does what its chapter
claims.**

This is the assignment {{part:7}} was written for. Plan for several days of
work.

### Part A — the model

Write each of the pieces below with a hand-written backward pass (the code that
computes gradients). Check every gradient against central differences (a
numerical estimate of the slope). The relative error must be below $10^{-7}$,
which is less than one part in ten million.

- token embedding and unembedding, with a `tie_weights` flag;
- RoPE, applied inside the heads to $\mat{Q}$ and $\mat{K}$ only, with a
  frequency table you can rebuild;
- multi-head attention with a configurable number of key/value heads
  (so MHA, GQA and MQA are all one implementation);
- a pre-norm block with RMSNorm and a gated feed-forward network;
- a causal mask, a prefix mask and no mask, chosen at run time.

**Acceptance criteria.** These are the tests your model must pass:

- Every parameter passes the gradient check.
- The loss at initialisation is within 5% of $\log V$. (A model that guesses
  uniformly over all V vocabulary tokens gets exactly this loss, so a fresh
  model should be close to it.)
- The model reaches near-zero loss on ten examples. In plain words: it can
  memorise a tiny dataset, which shows that learning works at all.

### Part B — the verifications

Each item below is a claim from a chapter. Reproduce it on *your*
implementation, not on the book's.

1. **Permutation equivariance** ({{ch:tf-positional}}). With positional
   information removed, shuffling the input shuffles the output in exactly the
   same way. Then show that your positional scheme breaks this.
2. **RoPE's relative property** ({{ch:tf-positional}}). The same $q, k$ at the
   same offset give the same score at every absolute position.
3. **The head decomposition** ({{ch:tf-multi-head}}). The block's output equals
   the sum of per-head terms, exactly.
4. **The residual stream** ({{ch:tf-ffn-residual}}). The final hidden state
   equals the embedding plus the sum of all $2L$ sublayer outputs, exactly.
5. **The parameter split** ({{ch:tf-ffn-residual}}). Two-thirds of the
   parameters are feed-forward, at every width.
6. **KV cache exactness** ({{ch:tf-masking-kv}}). The step-by-step cached path
   matches the full forward pass at every position, not only the last.
7. **The missing mask** ({{ch:tf-architectures}}). Train without a causal mask.
   Report the excellent training metrics. Then report the generation accuracy.

**Acceptance criterion.** Each verification must be either a test that passes
or a number that matches the predicted one. "It looked right" is not a result.

### Part C — the measurements

Pick a task with real structure. A synthetic language with a two-token
dependency rule is good enough. A real corpus (a collection of real text) is
better.

1. **Positional schemes.** Compare learned, sinusoidal, RoPE, ALiBi, and none.
   Report accuracy at the training length, and at $2\times$, $4\times$ and
   $8\times$ that length. Keep the task the same throughout.
2. **Head count at fixed width.** Confirm that the parameter count is identical.
   Report quality across different values of $h$.
3. **Weight tying** at two model widths. Report the embedding fraction (the
   share of parameters in the embedding) alongside.
4. **Pre-norm against post-norm** at three depths, with and without warmup (a
   slow ramp-up of the learning rate at the start).
5. **Attention variants.** Compare MHA, GQA and MQA at matched quality where
   possible. Give the measured cache size for each.
6. **A sliding window.** First compute $Lw$, the furthest distance the model can
   reach. Then measure on a task that needs a range beyond it, and on a task
   within it.

### Part D — the cost model

Write a calculator that takes an architecture and a workload. It should return:

- the number of parameters;
- the training FLOPs;
- the training memory, broken into its four terms;
- the KV cache size per sequence;
- the decode arithmetic intensity (operations per byte of memory moved) at a
  given batch size.

Check the calculator against your own implementation's measured peak memory and
step time.

**Acceptance criterion.** The predicted memory is within 20% of the measured
peak, and you can explain the difference.

### Part E — the report

For each measurement, write down four things:

- what you expected, and from which equation;
- what you measured;
- whether they agree;
- what you did if they did not.

**The last item is the point.** Several of these will disagree. Most of the
corrections in this part's chapters came from exactly that kind of
disagreement. A report where everything agreed is a report whose experiments
were not sharp enough to catch anything.

## Advanced challenge

Pick one.

**Implement FlashAttention properly.** Make it tiled (working on small blocks
at a time), use the online softmax, and give it a backward pass that recomputes
values rather than storing them. Check that it is exact against a reference at
several sequence lengths. Then measure the actual memory traffic with a
profiler, rather than by counting operations. Report where your
implementation's best tile size sits, and why.

**Build a hybrid.** Implement a selective state space layer with a parallel
scan. Interleave it with full-attention layers. Find the ratio at which the
hybrid matches full attention on a retrieval task. {{ch:tf-efficient}} claims
that neither mechanism is enough on its own; test that claim.

**Extend a context window and evaluate honestly.** Take a small model trained
at one length. Apply position interpolation, NTK-aware scaling and YaRN.
Evaluate on *both* a long-range task and a task that needs precise local order.
The second task shows what interpolation costs. A benchmark that only tests
long range would miss it.

**Measure attention faithfulness at scale.** {{ch:tf-why-attention}} showed that
attention weights are non-identifiable when value vectors coincide. (If two
positions hold the same value, you cannot tell which one the model "looked
at".) Build a faithfulness test: change the weights a little and measure how
much the output changes. Run it across the heads and layers of a trained model.
Report which heads' weights are faithful and which are not.

**Reproduce the decoder-only convergence argument.** Train an encoder-only, a
decoder-only and a prefix-LM model at matched compute (the same total
arithmetic), not matched steps. Measure both representation quality (using a
frozen probe, a small classifier trained on top of the fixed model) and
generation quality. {{eq:signal-efficiency}} predicts roughly a sevenfold
difference in supervision per FLOP: about seven times as many learning signals
for the same work. Measure whether that shows up as a sevenfold difference in
anything you can observe.

## Interview preparation

**The seven derivations to do without notes.**

1. Scaled dot-product attention and the $\sqrt{d_k}$ scaling, from the variance
   of a dot product ({{ch:tf-scaled-dot-product}}).
2. Permutation equivariance ({{ch:tf-positional}}). It takes three lines.
3. RoPE's relative property, from the rule for combining rotations
   ({{ch:tf-positional}}).
4. The head rank bound and the $\mat{W}^O$ decomposition
   ({{ch:tf-multi-head}}).
5. $6ND$, including where the 6 comes from ({{ch:tf-complexity}}).
6. The KV cache size and the decode arithmetic intensity
   ({{ch:tf-masking-kv}}).
7. The online softmax's exactness ({{ch:tf-efficient}}). It takes one line.

**The six numbers.**

- **Two-thirds** of a transformer is the feed-forward block, in parameters and
  in FLOPs.
- **$T = 6d$** is where attention's FLOPs overtake everything else.
  **$T \approx 14d/h$** is where its memory does. They differ by an order of
  magnitude, meaning about a factor of ten.
- **$16N$ bytes** to train, **$2N$** to serve. That is a factor of eight: a
  model needs eight times as much memory to train as to run.
- **$6ND$** training FLOPs, with a $T/6d$ correction.
- **~1 operation per byte** during decode at batch 1. That is three orders of
  magnitude (about a thousand times) below the ridge point, the intensity where
  the hardware stops waiting on memory.
- **20 tokens per parameter** is Chinchilla-optimal. A model that will be served
  to many users should be trained past it.

**The five things people get wrong, and the correction.**

- *"Attention is quadratic."* In memory, always. In FLOPs, only past $T = 6d$.
- *"FlashAttention makes attention faster."* It removes a memory term. It
  performs exactly the same arithmetic, and it does nothing for the KV cache.
- *"More heads cost more."* The parameters and FLOPs are identical. What
  changes is the rank of each head.
- *"Attention weights show what the model looked at."* They are
  non-identifiable when values coincide. And the residual stream can carry
  information around the attention block entirely.
- *"Decoder-only is better."* At generation and generality, yes. At
  representation it is provably worse, by {{eq:bidirectional-entropy}}.

**The debugging order for a transformer that will not work.**

1. Compare the loss at initialisation against $\log V$.
2. Overfit ten examples.
3. **Generate autoregressively** (one token at a time, feeding each output back
   in). This is the only check that catches a missing mask.
4. Check the cached path against the uncached one.
5. Look at the per-layer residual norm and rotation angle.
6. Check the attention weight on masked positions. It must be exactly zero, not
   merely small.
7. Gradient-check anything you wrote by hand.

Steps 3 and 4 are the ones specific to this part. They catch the failures that
no loss curve shows.

**The one habit to carry forward.** This part's most useful lesson is not about
attention. It is the lesson of {{ch:tf-efficient}}: **FlashAttention, an exact
algorithm with better memory behaviour, displaced a decade of approximate
methods.** When an expensive operation gets a better implementation, every
approximation of it has to be judged again against the new baseline. Most do
not survive. In plain words: shortcuts are only worth it while the direct road
is slow. That pattern comes up again and again, and spotting it early is worth
more than any single technique in these ten chapters.
