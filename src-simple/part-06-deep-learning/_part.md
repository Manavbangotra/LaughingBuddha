---
id: part-06-intro
status: final
---

## What this part is for

In Part IV you chose a *hypothesis space* (the set of all models you are
willing to consider) and then fitted the best one to data. In this part you
**build the hypothesis space** yourself. You make it out of small pieces, each
of which is *differentiable* (you can compute its slope). Then you stack those
pieces into a deep pile. Everything that follows in this part is a consequence
of that one change.

Stacking pieces like this, called *composition*, gives the model enormous
expressive power. That means it can represent a huge range of functions.
{{cite:cybenko1989}} proved that a network with a single hidden layer, if that
layer is wide enough, can approximate any continuous function as closely as you
like. So this class of models is not just bigger than a linear model's. It is
*universal*: it can, in principle, match anything smooth. That result settled a
question that had been open since {{cite:rosenblatt1958}}'s perceptron (an early
one-layer model) was shown to be unable to represent XOR. XOR is the simple rule
"true when exactly one of two inputs is true".

Composition also creates one problem, and it is the same problem everywhere:

> **The chain rule turns a deep network's gradient into a long product, and
> long products of numbers are numerically treacherous.** Slightly less than
> one, multiplied fifty times, is $10^{-9}$. Slightly more than one is
> $10^{9}$.

In plain words: to learn, the network needs its *gradient* (the direction that
reduces its error). In a deep network, the chain rule from calculus makes that
gradient a long chain of numbers multiplied together. If each number is a bit
below one, the product shrinks to almost nothing. If each is a bit above one, it
explodes. Think of a photocopy of a photocopy, fifty times over: tiny errors at
each step become huge by the end.

That single sentence organises nine chapters. Five tools you will meet are
activations, initialisation, learning-rate schedules, normalisation and
residual connections. They are not five unrelated tricks. They are five attacks
on the same problem: keeping that one long product well behaved (well
*conditioned*). If you read them that way, you are not just memorising a
recipe. You can actually debug a network that will not train.

```text
   FORWARD                    THE HINGE                 KEEPING IT STABLE
   ───────────────────        ─────────────────         ─────────────────────
   49 perceptron              53 backpropagation        54 optimisers
   50 activations                                       55 schedules
   51 forward / graphs         everything before        56 initialisation
   52 losses                   builds the graph;        57 normalisation
                               everything after         58 regularisation
                               keeps its gradient
                               well-conditioned        ARCHITECTURES
                                                        59 convolutional
                                                        60 recurrent
                                                        61 autoencoders
```

## The three chapters that carry the most weight

**{{ch:dl-backprop}}** is the chapter the rest of the book leans on most, so
far. *Backpropagation* {{cite:rumelhart1986}} is the method for computing every
gradient in a network efficiently. You first derive it by hand on a concrete
network. Then you implement it as *reverse-mode automatic differentiation* with
a *tape*: the program records each step it takes, then walks back through the
record to compute gradients. Finally you check it against *numerical gradients*
(slopes estimated by nudging inputs a tiny amount). Every framework in the rest
of the book runs this same algorithm, just with better engineering. Building it
once yourself pays off. Afterwards you can reason about what training *costs*:
where the memory goes, why the intermediate results (activations) must be
stored, and why depth is expensive.

**{{ch:dl-initialization}}** covers how to set a network's starting weights.
It derives the methods of {{cite:glorot2010}} and {{cite:he2015init}} from a
four-line calculation about *variance* (how spread out the numbers are). It
does not just quote the formulae. Once you have done the calculation, the
"factor of two" used for rectified units (ReLU, a common activation) looks
obvious rather than magic. It also opens up the wider idea of *signal
propagation*: tracking how signals grow or shrink as they pass through layers.
Normalisation and residual connections both live inside that idea.

**{{ch:dl-normalization}}** carries the part's most useful lesson about how we
know things. {{cite:ioffe2015}} introduced *batch normalisation*. They said it
worked because it reduced *internal covariate shift*, meaning the way each
layer's inputs keep drifting as earlier layers learn. That explanation was in
the paper's title and has been repeated in nearly every tutorial since.
{{cite:santurkar2018}} tested it directly and found it does not hold. The
technique works. But the stated reason was wrong for three years. **A method
working is not evidence that the explanation for why it works is correct.**
This part will point that out wherever it applies. In plain words: a cure can
work even if the doctor's theory of why is wrong.

## What is genuinely unsettled

Three things are still open. Each is labelled honestly where it comes up.

**Why overparameterised networks generalise.** An *overparameterised* network
has more parameters than it has training examples. To *generalise* means to do
well on new data, not just the data it trained on.
{{cite:zhang2017rethinking}} showed that standard architectures, trained in
standard ways, can perfectly fit data whose labels were assigned *at random*.
So these networks have enough capacity to simply memorise the whole training
set. That means the *uniform-convergence bound* of
{{eq:generalisation-bound}}, the classical guarantee from earlier in the book,
cannot explain why they still generalise when the labels are real.
*Regularisation* (penalties that discourage overly complex models) helps. But
it is not what makes generalisation possible. This is a
{{maturity:RESEARCH FRONTIER}} question. It is the honest follow-up to the
warning in {{ch:ml-metrics}} that the classical U-shaped curve (error falls,
then rises as models grow) stops describing what really happens.

**Whether normalisation is needed at all.** *RMSNorm* with
*pre-normalisation* {{cite:zhang2019rmsnorm}} is the {{maturity:ESTABLISHED}}
default. Every major open-weight language model since 2023 uses it.
("Open-weight" means the trained parameters are published.) Some newer methods
drop normalisation and replace its statistics with a fixed nonlinear function.
Those are {{maturity:EMERGING}}. As of 2026, no production model uses them.

**What comes after the transformer.** {{ch:dl-rnns}} ends with a note. The
recurrent idea, a state that is updated step by step in time that grows
linearly with sequence length, has come back through *state space models*. For
the first time in seven years, the question "what replaces the transformer?" is
genuinely open. The part that carries over is the vanishing-gradient analysis
of {{cite:bengio1994}}. The LSTM itself is now mostly a legacy design for
language.

## Two things worth saying up front

**An architecture is an assumption**, exactly as in Part IV. A *convolution*
assumes *locality* (nearby pixels matter most) and *translation equivariance*
(a pattern means the same thing wherever it appears) {{cite:lecun1998}}. A
*recurrence* assumes that a fixed-size state can summarise everything in the
past. So choosing an architecture is choosing a *prior*, a built-in belief
about the data. Convolutions beat fully connected layers on images. The reason
is not that they are more powerful. They are strictly *less* powerful. But they
are less powerful *in the right way*. In plain words: a tool designed for one
job often beats a general tool, because it does not waste effort on things that
never happen.

**Most of what people call "deep learning" is engineering, not theory.** The
parts used by {{cite:krizhevsky2012}} were mostly known beforehand. What was
new was the combination: scale, hardware, and a dataset large enough for all
that capacity to pay off. That is why the chapters that follow are full of
measurements. With this material, what works is a question you answer by
experiment. And the literature has been wrong about *why* things work more than
once.

## What this part deliberately does not cover

Attention and transformers are in {{part:7}}. This part stops exactly where the
limits of recurrence make you want them. Distributed and mixed-precision
training (spreading training over many machines, and using lower-precision
numbers to save memory) are in {{part:23}}. Numerics still appear in every
Production Considerations section. Neural architecture search (letting an
algorithm design the network) is in {{part:20}}. Graph networks, GANs and
diffusion models are each named once where relevant. Second-order optimisation
(methods that use curvature, not just slope) gets only an explanation of why it
costs too much. The *neural tangent kernel* is named in
{{ch:dl-initialization}}'s research section but not developed.

## What you should be able to do at the end

By the end of this part you should be able to do the following.

- Derive backpropagation from the chain rule, and implement reverse-mode
  autodiff with a tape.
- Say where a training run's memory goes, and why *gradient checkpointing*
  (recomputing some values instead of storing them) helps.
- Derive the Glorot and He initialisation scales. Predict what happens to the
  variance of activations under each.
- Explain what normalisation does to the gradient. State what is known, and
  what is not known, about why it helps.
- Diagnose a network that will not train by looking at its gradient norms (the
  sizes of its gradients).
- Choose between SGD and Adam, two common optimisers, and give a reason.
- Explain the convolution's *inductive bias* (its built-in assumption), and
  say when it is the wrong one.
- Derive why gradients vanish through a recurrence. Explain how gating and
  residual connections solve the same problem in two different settings.

The assignment at the end asks you to build a network from scratch, autodiff
included. You train it to a target accuracy. And you provide the diagnostics
that prove each component earns its place.

## A note on the chapters themselves

This is the book's first **full-tier** part. Each chapter has twenty-one
sections, not twelve. Four of the added sections change the feel of the
writing, so it helps to know about them now.

**Internal Mechanics** describes what an implementation really does, including
what libraries hide from you. **Production Considerations** covers numerics,
speed (throughput) and memory. It applies Part V's discipline to models that
cost real money to train. **Failure Modes** is different from Common Mistakes.
A *mistake* is something a person does wrong. A *failure mode* is something the
method itself does wrong, even when you apply it correctly. **Research
Questions** names open problems and labels them as open.

The chapters are roughly twice as long as Part V's. They were written to one
rule: every section must derive something, measure something, or state a
decision rule.
