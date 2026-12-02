---
id: part-06-assessment
status: final
---

## How to use this

There are four sections. Each asks for more effort than the one before.

- The **knowledge check** should take about an hour. It tells you whether you
  need to re-read anything.
- The **assignment** is the big piece of work. It is the one that will teach
  you the most.
- The **challenge** is optional and open-ended.
- The **interview preparation** lists what to practise if someone is going to
  examine you on this material.

Answers to the knowledge check are not provided. That is on purpose. Every
question can be answered from the chapters, and finding the answer there is the
exercise.

## Knowledge check

**The gradient product**

1. {{eq:unrolled-backprop}} is a product of $L$ matrices multiplied together.
   Name the three different techniques in this part that deal with it. For
   each one, say what it does to that product.

2. Chapter 53 measured a 20-layer network started with small initial weights.
   Its forward signal and its error signal each changed by twelve orders of
   magnitude (a factor of a million million). Yet the *weight gradient*
   profile, the gradient size at each layer, was flat. Explain why the two
   shrinking effects did not show up as a tilted weight-gradient profile.

3. Why is the vanishing-gradient problem (gradients shrinking to nearly zero)
   worse in a recurrent network than in a feedforward network of the same
   depth? Your answer must not simply be "because sequences are long".

4. Exploding gradients are easier to fix than vanishing ones. Give the reason
   in one sentence.

**Activations, losses and the output layer**

5. Chapter 50 measured $\E[\relu(z)^2]/\E[z^2] = 0.5$ exactly, at every input
   scale. In plain words: ReLU keeps exactly half of the signal's average
   squared size. Name two other places in this part where that number appears.

6. Derive $\nabla_{\vec{z}}\ell = \hat{\vec{p}} - \vec{y}$ for softmax combined
   with cross-entropy. Say what cancels out along the way.

7. A model gives probability 0.001 to the correct class. Give the size of the
   gradient in two cases: sigmoid with cross-entropy, and sigmoid with squared
   error. Then say which regime (which kind of behaviour) this is.

8. In Chapter 52's measurement, both unfused cross-entropy implementations
   (ones that compute softmax and log as separate steps) failed when the
   logits (the raw scores before softmax) reached a size of 800. They failed
   for *different* reasons. Give both reasons.

**Optimisation**

9. Chapter 54 measured what Adam does when a gradient spike arrives that is a
   thousand times the normal size. Adam's step *halved*. Explain why the step
   shrank instead of growing.

10. Raising momentum from 0.9 to 0.99, while keeping the learning rate fixed,
    has the same effect as what other change? Give the factor.

11. Why can you not reuse the same $\lambda$ (the weight-decay strength) when
    you switch between Adam-with-$\ell_2$ and AdamW?

12. {{eq:sgd-convergence}} has two terms that pull in opposite directions.
    Say what each term wants from $\eta$ (the learning rate), and what follows
    from that.

**Initialisation and normalisation**

13. Where does the factor of two in $\sqrt{2/n}$ come from? Answer in one
    sentence. Then say why it is wrong for tanh.

14. Chapter 56 measured the *dead-unit fraction* (the share of ReLU units that
    never switch on). It was *identical to every digit* for both the right and
    the wrong initialisation scales. Explain why. Say what that means for using
    it as a diagnostic.

15. Chapter 57 measured the gradient as exactly orthogonal (at right angles)
    to $\mat{W}$, for a layer that feeds a normalisation. State what this means
    for the size $\|\mat{W}\|$ over the course of training. Also state what it
    means for the effective learning rate.

16. What did {{cite:santurkar2018}} do? What did their work establish about
    the explanation {{cite:ioffe2015}} gave?

17. RMSNorm and LayerNorm were measured on two kinds of data. On zero-mean
    data they agreed, with a difference that shrank as $1/\sqrt{d}$. On data
    shifted away from zero they disagreed by a constant amount. RMSNorm works
    well in practice. So what does that imply about trained networks?

**Regularisation and generalisation**

18. {{cite:zhang2017rethinking}}'s result is a *reductio*: an argument that
    assumes something and shows it leads to a contradiction. State the premise,
    the contradiction, and the conclusion.

19. Chapter 58 measured the *double-descent* peak (where test error spikes
    before falling again) at roughly one parameter per training example. What
    is that point called? What happens on either side of it?

20. Chapter 58 compared results across different data sizes. Its headline
    result was not about any regulariser. What was it?

**Architectures**

21. A convolution is strictly *less* expressive than a fully connected layer.
    Explain why that is the very reason it wins on images, and not a price you
    pay for using it.

22. Chapter 59 measured what happens when you shuffle the pixels with one fixed
    random permutation. A dense network did not notice. A convolution was
    damaged. What does the size of that damage measure?

23. Explain the difference between *equivariance* and *invariance*. Say where
    each one belongs in a classification network.

24. The first term of {{eq:residual-expansion}} is the identity (the input
    passed through unchanged). Say why that single fact solves the
    *degradation problem* (deeper networks training worse than shallower ones).

25. Chapter 59 built a deeper network that represents a shallower one exactly.
    What does that construction prove about the degradation problem?

26. Give the *work* (total operations) and the *critical-path length* (the
    longest chain of steps that must happen one after another) for a recurrence
    and for attention. Say which of the two decided the outcome.

27. The LSTM's carry Jacobian is $\diag(\vec{f}_t)$. Name the two things that
    are *missing* from it. Say why each one matters.

28. Why is a positive forget-gate bias the standard choice? Frame your answer
    as a chicken-and-egg problem.

**Autoencoders**

29. A linear autoencoder recovers the same subspace as PCA, but not PCA's
    individual components. Explain the *degeneracy* (the many equally good
    answers) that causes this.

30. Explain *posterior collapse*. Say why calling it a "training failure" is
    wrong.

31. Chapter 61 measured anomaly detection based on reconstruction error. It
    failed almost completely on one class of anomaly. Which one? What does that
    tell you about what reconstruction error really measures?

32. Why does the denoising variant not need a bottleneck? What modern
    technique makes the same move?

## Practical assignment

**Build a deep network from scratch, with automatic differentiation, and
demonstrate that each component earns its place.**

No frameworks. NumPy only. This is the assignment the whole part was written
for. Expect it to take several days.

### Part A — the engine

Implement reverse-mode automatic differentiation with a tape, as in
{{ch:dl-backprop}}. The tape records every operation so you can walk back
through it to get gradients. You need these operations:

- matrix multiply;
- add with broadcasting (stretching a smaller array to match a bigger one);
- elementwise multiply;
- ReLU, tanh, sigmoid, exp and log;
- sum and mean;
- reshape;
- and a fused softmax–cross-entropy (softmax and loss computed in one step).

**Acceptance criterion.** Every operation must pass a gradient check. Use
*central differences* (nudge the input up and down a tiny amount and compare)
in float64. The relative error must be below $10^{-7}$. Your test inputs must
include at least one tensor that is used by two later operations ("two
consumers"), and at least one broadcast. Report the worst relative error for
each operation in a table.

If your two-consumer test passes when you write `=` instead of `+=`, then your
test is not really testing that case. Fix the test. In plain words: when a value
feeds two places, its gradient must *add up* both contributions. A good test
catches you if you overwrite instead of add.

### Part B — the network

On top of Part A, build a multi-layer network you can configure. It should
have:

- a choice of activation (ReLU, tanh, GELU);
- a choice of initialisation (LeCun, Glorot, He, orthogonal, and one scale that
  is wrong on purpose);
- optional layer normalisation, placed either before or after the activation;
- optional residual connections, where the last layer of each branch can start
  at zero or not;
- dropout, weight decay, and a learning-rate schedule you can configure.

**Acceptance criterion.** The network must reach near-zero loss on ten
examples. This is the "overfit a batch" test from {{ch:dl-backprop}}. Also,
its loss at the start (at initialisation) must be within 5% of $\log C$. In
plain words: an untrained network should be guessing evenly across the classes,
and that gives a known starting loss.

### Part C — the demonstrations

Pick a dataset with real structure. The shape-classification generator in
{{ch:dl-cnns}}'s listings is good enough; a real dataset is better. For each
component below, produce a measurement that shows what it does *at a depth
where it matters*. Where it makes sense, also show a depth where it does not
matter.

1. **Initialisation.** Measure the variance of activations and the gradient
   norm at each layer, at initialisation. Do this for at least four schemes, at
   depths 2 and 20. Reproduce the way the results spread further apart as the
   network gets deeper.

2. **Normalisation.** Use the same four initialisation schemes, with and
   without normalisation, at depth 20. Report the *spread* between them, not
   just the best value.

3. **Residual connections.** Measure the gradient norm at each layer, plain
   network against residual network, at three depths. Confirm the ratio stays
   near 1 for the residual stack.

4. **Optimiser.** Compare SGD, momentum and Adam. Give each its own search for
   the best learning rate. Report the best rate for each, and the shape of the
   whole grid of results.

5. **Schedule.** Compare a constant learning rate against a cosine schedule.
   Use a training budget long enough that the constant schedule reaches its
   *noise floor* (the point where it stops improving because of noise). If it
   has not reached it, your budget is too short. Then the comparison is
   measuring the wrong thing.

6. **Regularisation.** Test your chosen recipe at two training-set sizes that
   differ by at least a factor of twenty. Report the gap between train and test
   performance, not only the test loss.

### Part D — the report

Write it up. For each component, state:

- what you expected, and the equation that led you to expect it;
- what you measured;
- whether the two agree, and if not, what you did about it.

**The third bullet is the point of the assignment.** Several of these
measurements will disagree with what the textbook expects. Most of the
corrections in this part's chapters came from exactly that kind of
disagreement. If everything in your report agreed, your experiments were not
sharp enough to show a disagreement.

**Acceptance criterion.** Every claim in the report is backed by a number your
code produced. Every number appears next to the equation that predicted it.

## Advanced challenge

Pick one. Each is a real, open-ended piece of work.

**Reproduce Santurkar et al. properly.** The reproduction in
{{ch:dl-normalization}} is small. Read its result as a sketch of the shape of
the argument, not as proof. Do it at a scale where you can trust the answer:
a real dataset, a real convolutional network, and an *injection magnitude* (how
much artificial shift you add) chosen carefully. It must let you tell
"covariate shift restored" apart from "signal destroyed". Report the injection
scale at which those two regimes separate. Be ready for the answer to be that
you cannot cleanly separate them.

**Find the edge of stability.** There is evidence that, during training, the
largest *Hessian eigenvalue* (a measure of the sharpest curvature of the loss
surface) hovers right at $2/\eta$, not safely below it. So the learning rate
chooses the curvature, rather than the other way round. Measure the largest
Hessian eigenvalue during training. Use *power iteration* on Hessian-vector
products; each one costs one extra backward pass. Plot it against $2/\eta$.
This is a real research finding, and you can reproduce it on a laptop.

**Implement a parallel scan.** {{ch:dl-rnns}} argues that a *linear*
recurrence is *associative* (you can group its steps in any order). So it can
be computed in $O(\log T)$ depth instead of one step at a time. Implement it.
Check it matches the sequential version up to floating-point error. Measure the
real (wall-clock) time difference at several sequence lengths. Then implement a
gated linear recurrence and train it on the copy task. You will have built the
core of a state space model.

**Measure the effective receptive field properly.** The *receptive field* is
the patch of input that one output can "see". The measurement in
{{ch:dl-cnns}} uses random weights. Do it on a *trained* network instead.
Backpropagate from a single output unit to the input, and measure where the
gradient actually lands. Compare this with the theoretical field and with the
random-weight version. See whether training concentrates the influence or
spreads it out.

**Break your own anomaly detector.** {{ch:dl-autoencoders}} measured
reconstruction-based detection failing on anomalies that lie *on* the learned
manifold (the surface where normal data lives). Take a detector you have built.
Construct that on-manifold failure case for it on purpose. Then build a
detector that catches both that case and the off-manifold case. Report what it
costs.

## Interview preparation

**The eight derivations to be able to do without notes.** Each one has come
up in interviews. Each is a five-minute exercise on a whiteboard.

1. Backpropagation's four equations, from the chain rule
   ({{ch:dl-backprop}}).
2. The softmax cross-entropy gradient, including the term that cancels
   ({{ch:dl-losses}}).
3. He initialisation, from the variance of a sum
   ({{ch:dl-initialization}}).
4. Adam's bias correction, and why the uncorrected step is too *large*
   ({{ch:dl-optimizers}}).
5. Why squared error on a sigmoid saturates (gets stuck with tiny gradients)
   ({{ch:dl-losses}}).
6. The receptive field of a stack of convolutions ({{ch:dl-cnns}}).
7. The LSTM carry path, and what is missing from it ({{ch:dl-rnns}}).
8. The ELBO (evidence lower bound), from Jensen's inequality
   ({{ch:dl-autoencoders}}).

**The five numbers to have ready.**

- A training step costs about **three** forward passes. Why: the backward pass
  does two matrix multiplies for every one in the forward pass.
- Adam needs **16 bytes per parameter** in fp32 (32-bit floating point). So a
  7B model (seven billion parameters) needs 112 GB before you store a single
  activation.
- Sigmoid's largest possible derivative is **0.25**. So ten layers shrink the
  gradient by about $10^{-6}$, roughly a millionth.
- Gradient checkpointing: **$\sqrt{L}$ memory for about a third more compute.**
  You store far fewer activations and recompute the rest.
- A cosine schedule spends exactly **half** its budget above half the peak
  learning rate.

**The seven diagnostics, in the order you would run them.**

1. Check the loss at initialisation against $\log C$. This takes one forward
   pass.
2. Overfit ten examples. This takes seconds.
3. Check the variance of activations at each layer, at initialisation.
4. Check the gradient norm at each layer, at initialisation.
5. During training, check the update-to-weight ratio at each layer (target
   $\approx 10^{-3}$). That is, each step should change a weight by about a
   thousandth of its size.
6. Check the gradient clip rate (how often gradients are cut down for being too
   large).
7. Run a gradient check on anything you wrote by hand.

If you can give this list in order, it is a strong signal. It is the list of
someone who has really debugged a network, not just read about it.

**The four "it depends" questions, and what the answer depends on.**

- *Adam or SGD?* It depends on the architecture and on how much tuning you can
  afford. Use AdamW for transformers. Use SGD with momentum for convolutional
  vision models, if you can tune it. Point out that the claim "SGD generalises
  better" only holds in some settings.
- *BatchNorm or LayerNorm?* It depends on the batch size and on how the model
  is used at inference time.
- *Convolutions or transformers?* It depends on how much data you have. Point
  out that modernised convolutional networks, trained with the transformer's
  training recipe, closed much of the gap.
- *How much regularisation?* It depends on the gap between train and test
  results, and on whether you can get more data. The measurements say more data
  beats every technique.

**The three places to say "the field was wrong about this."** If you can name
them precisely, without claiming more than is true, that is worth more than any
single derivation.

- **Internal covariate shift.** {{cite:ioffe2015}} gave this as the reason
  batch normalisation works. {{cite:santurkar2018}} tested it, and it did not
  survive. The technique is established. The explanation is not.
- **Adam's convergence proof.** The original proof was flawed. The proposed
  fix, AMSGrad, is not used in practice, while Adam is.
- **Weight decay in adaptive optimisers.** {{cite:loshchilov2019adamw}} showed
  that the code everyone was writing did not do what they thought it did. And
  this had been true for years.

The pattern is worth saying out loud in an interview: **in this field, a method
working is not evidence that the stated reason for it working is correct.** That
is the single most useful habit of mind this part can leave you with.
