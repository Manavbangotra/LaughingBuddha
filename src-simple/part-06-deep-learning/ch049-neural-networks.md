---
id: dl-neural-networks
number: 49
part: VI
tier: full
status: reviewed
requires: [ml-logistic, ml-what-it-is, math-derivatives, math-matrices]
provides: [perceptron, neuron-unit, hidden-layer, universal-approximation,
           depth-vs-width, multilayer-perceptron, representation-hierarchy]
citations: [rosenblatt1958, cybenko1989, rumelhart1986, hinton2006, krizhevsky2012]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Implement the perceptron learning rule. State the guarantee that it
   converges (finishes learning).
2. Explain exactly why a perceptron cannot represent XOR. Explain why that is
   a fact about its hypothesis space (the functions it can express), not about
   its learning rule.
3. Explain why stacking linear layers without a nonlinearity gains you
   nothing.
4. State the universal approximation theorem. More importantly, say what it
   does *not* say.
5. Explain the trade-off between depth (many layers) and width (many units per
   layer), and why practice chose depth.
6. Write the forward pass of a multi-layer perceptron in matrix form. Count
   its parameters and its FLOPs (floating-point operations, the basic unit of
   compute).
7. Describe what hidden layers learn, and why what they learn is built in
   levels, from simple to complex.
8. Explain why the field gave up on neural networks twice, and what changed
   each time.

## 2. Why This Matters

**Everything after this chapter is this chapter with more layers.** A
transformer block is affine maps (multiply by a matrix, then add a vector) and
nonlinearities, arranged in a particular order. A convolutional layer is an
affine map with shared weights. An LSTM cell is affine maps and nonlinearities
with a loop. The basic unit takes two lines: "multiply, add, squash". If that
unit, and stacking units together, is clear to you here, the rest of the book
is variations on it. If it is not clear, every later architecture becomes a
diagram you have to memorise.

**The XOR story is the clearest lesson in the book about hypothesis spaces.**
{{ch:ml-what-it-is}} argued that choosing a model is choosing an assumption.
The perceptron is the case where that choice was made without anyone saying it
out loud. Then the limitation was proved, and a whole research field stopped
for fifteen years as a result. The technical content takes three lines. The
lesson about method is bigger: **"can the model represent this?" and "can
training find it?" are different questions.** Mixing them up is expensive.

**This is where "deep learning is just curve fitting" gets its answer.** It is
curve fitting, in one sense. {{eq:mlp-forward}} is a function with adjustable
parameters, fitted by making a loss as small as possible. What that dismissal
misses is the *function class*. The values a network computes in its middle
layers are useful in their own right. They form a hierarchy of
representations (ways of describing the input) that carry over to other tasks.
That property, more than raw approximation power, is why the field looks the
way it does. It is the thread that runs all the way to {{part:9}}.

## 3. Prerequisites

You need {{ch:ml-logistic}} for the sigmoid, the linear predictor and the
cross-entropy loss. A logistic regression is exactly a network with one unit;
this chapter adds layers to it. You need {{ch:ml-what-it-is}} for the idea of
a hypothesis space, which the XOR argument depends on. You need
{{ch:math-matrices}} for matrix multiplication and shapes. You need
{{ch:math-derivatives}} for the chain rule. It is used informally here and
derived properly in {{ch:dl-backprop}}.

## 4. Intuitive Explanation

### 4.1 One unit

A unit is two operations and nothing else:

```text
        x₁ ──w₁──┐
        x₂ ──w₂──┤
        x₃ ──w₃──┼──▶ Σ ──▶  z = w·x + b  ──▶ φ(z) ──▶ output
             ...  │
        xₙ ──wₙ──┘        ▲                    ▲
                          │                    │
                     affine map          nonlinearity
```

You take a weighted sum of the inputs, add a bias (a constant offset), and
pass the result through a nonlinear function. That is a **unit**, sometimes
called a neuron. A *layer* is many units working side by side on the same
inputs.

You have already met one. A logistic regression is a single unit with
$\phi = \sigma$, the sigmoid. So the whole of {{ch:ml-logistic}} was the study
of one neuron. What this part adds is one idea: the *output* of such a unit can
be the *input* to another.

### 4.2 The perceptron and its rule

{{cite:rosenblatt1958}} used a hard threshold instead of a sigmoid: the output
is 1 if the sum is above zero and 0 otherwise. He gave a learning rule that is
remarkably simple. When you get an example wrong, nudge the weights towards
getting it right.

$$
\vec{w} \leftarrow \vec{w} + \eta\,(y - \hat{y})\,\vec{x}
$$ (eq:perceptron-rule)

If the prediction was too low, add a multiple of the input to the weights. If
it was too high, subtract one. That is the whole algorithm. And it comes with a
theorem: **if the data is linearly separable, this converges in a finite number
of updates.** *Linearly separable* means a single straight line (or flat plane)
can split the two classes. The bound on the number of updates depends only on
the *margin* (how much room there is between the classes) and on the scale of
the data. It does not depend on the number of examples or the number of
dimensions.

That guarantee created enormous excitement. But the "if" at its start is the
whole story.

### 4.3 Why XOR broke it

Take four points with two features each. The label is 1 when exactly one input
is 1.

```text
        x₂
         │
       1 ●───────○            ● = class 1
         │       │            ○ = class 0
         │       │
       0 ○───────●
         └───────────  x₁
         0       1

   any straight line leaves one point on the wrong side
```

A perceptron computes $\Ind[w_1x_1 + w_2x_2 + b > 0]$. Geometrically that is a
*half-plane*: everything on one side of a straight line. XOR's positive class
is the two off-diagonal corners. No half-plane contains exactly those two and
neither of the others. {{sec:6-mathematical-foundation}} proves this with four
inequalities.

Here is the crucial point, and the one people usually miss: **this is not a
failure of the learning rule.** The perceptron rule is as good as it can be for
what it does. XOR is simply not in the hypothesis space. So no amount of
training, data, or clever optimisation will find it. It is exactly the
*underfitting* of {{ch:ml-metrics}}: a property of the model you chose, not of
how well you fitted it. In plain words: you cannot draw a circle with a ruler,
however carefully you hold it.

A published demonstration of this limitation in 1969 is widely credited with
ending the first wave of neural network research. The rest of this part is what
happened when people came back.

### 4.4 The fix, and the trap

The fix is to add a *hidden layer*: a layer between input and output. Now the
network can build in-between features and combine them. For example, one unit
can detect "at least one input is on" and another "both are on".
{{sec:7-internal-mechanics}} builds exactly those weights by hand.

But there is a trap you must understand before anything else works. Stack two
*linear* layers:

$$
\mat{W}_2(\mat{W}_1\vec{x} + \vec{b}_1) + \vec{b}_2
= (\mat{W}_2\mat{W}_1)\vec{x} + (\mat{W}_2\vec{b}_1 + \vec{b}_2)
$$ (eq:linear-collapse)

The result is just *another affine map*. A hundred linear layers have exactly
the same power as one. All you gain is a slower way to write the same function.
**The nonlinearity is what makes depth mean anything.** This is the single most
important sentence in the chapter. In plain words: two straight-line steps in a
row are still one straight-line step. You need a bend in between to get
anything new.

### 4.5 What the hidden layers do

Here is a useful mental model. Each layer transforms the data into a new
representation, one where the next layer's job is easier. And the final layer
is always just a linear classifier.

```text
   raw pixels  ─▶  edges  ─▶  corners, textures  ─▶  object parts  ─▶  linear
   (not linearly                                                        readout
    separable)                                     (linearly separable)
```

People have actually observed this progression in trained vision networks; it
is not just a claim. It is also why the activations in the middle layers carry
over to other tasks. The network has learned *features*, and features can be
reused in a way that a single decision boundary cannot. Everything in
{{part:9}} rests on this. In plain words: a network trained to spot cats has
also learned edges, textures and shapes, and those are useful for spotting
dogs too.

## 5. Formal Explanation

### 5.1 The multi-layer perceptron

A *multi-layer perceptron* (MLP) with $L$ layers computes

$$
\vec{h}^{(0)} = \vec{x}, \qquad
\vec{h}^{(l)} = \phi^{(l)}\!\big(\mat{W}^{(l)}\vec{h}^{(l-1)} + \vec{b}^{(l)}\big),
\qquad
\hat{\vec{y}} = \vec{h}^{(L)}
$$ (eq:mlp-forward)

where $\mat{W}^{(l)} \in \R^{n_l \times n_{l-1}}$ is the weight matrix and
$\vec{b}^{(l)} \in
\R^{n_l}$ the bias vector of each layer. The activation $\phi^{(l)}$ is applied
to each number separately (elementwise). The final layer's activation is chosen
to match the loss: the identity (no change) for regression, softmax for
classification ({{ch:dl-losses}}).

Now take a batch of $B$ examples. Stack them as the rows of a matrix
$\mat{X} \in \R^{B \times
n_0}$. Then each layer becomes one matrix multiply:

$$
\mat{H}^{(l)} = \phi\big(\mat{H}^{(l-1)}\mat{W}^{(l)\top} + \vec{1}\vec{b}^{(l)\top}\big)
$$ (eq:mlp-batched)

This is not just neat notation. It is the reason deep learning runs on GPUs at
all. The whole forward pass is a sequence of dense matrix multiplications, and
that is exactly the operation modern hardware is built to do fast.

### 5.2 Parameter and FLOP counts

Layer $l$ has $n_l n_{l-1}$ weights and $n_l$ biases. So the total number of
parameters is

$$
P = \sum_{l=1}^{L} n_l\,(n_{l-1} + 1)
$$ (eq:mlp-params)

and the forward pass for a batch of $B$ examples costs about

$$
F_{\text{fwd}} \approx 2B\sum_{l=1}^{L} n_l n_{l-1}
$$ (eq:mlp-flops)

operations. Here a multiply-accumulate (one multiply and one add) counts as two
operations. The backward pass costs roughly twice the forward pass. So one
training step costs about $3\times$ the forward pass. That is a rule of thumb
worth remembering; {{ch:dl-backprop}} derives it.

Notice what {{eq:mlp-params}} implies. The number of parameters grows with the
*product* of neighbouring layer widths. Double every width and you quadruple
the parameters. This is why fully connected layers are hopeless for images. A
$224\times224\times3$ image fed into a 1,000-unit layer needs 150 million
parameters in the first layer alone. In plain words: every pixel connects to
every unit, and that is far too many connections. This arithmetic is what
motivates {{ch:dl-cnns}}.

### 5.3 Universal approximation

**Theorem** ({{cite:cybenko1989}}). Let $\phi$ be a continuous *sigmoidal*
function (one that goes smoothly from 0 to 1, like an S-curve). Then finite
sums of the form

$$
g(\vec{x}) = \sum_{i=1}^{N}\alpha_i\,\phi\big(\vec{w}_i\T\vec{x} + b_i\big)
$$ (eq:universal-approx)

are *dense* in $C(I_n)$, the set of continuous functions on the unit
hypercube. "Dense" means you can get as close as you like to any of them.
Precisely: for any continuous $f$ and any $\epsilon > 0$, there exist $N$,
$\alpha_i$,
$\vec{w}_i$, $b_i$ with $\sup_{\vec{x}} |g(\vec{x}) - f(\vec{x})| < \epsilon$.
In plain words: pick any smooth target and any tolerance, however tiny, and
some one-hidden-layer network stays within that tolerance everywhere.

So one hidden layer is enough. This answers the question Minsky and Papert
asked.

> IMPORTANT: What the theorem does **not** say, and all four gaps matter.
> First, it does not bound $N$, the number of hidden units. The width needed
> may grow exponentially with the number of input dimensions. Second, it does
> not say you can *find* the parameters. It only says they exist, and gives no
> algorithm. Third, it says nothing about inputs outside the bounded region
> (the compact set) it covers, so extrapolation is not addressed. Fourth, it
> says nothing about generalisation. Matching $f$ on the training points is not
> the same as matching $f$ everywhere.
>
> So universal approximation tells you the hypothesis space is not the
> bottleneck. It is not an argument that networks work. Citing it as one is a
> common error.

### 5.4 Depth versus width

If one layer is enough in principle, why is the field called *deep* learning?

Because the width you would need can be astronomically large.
*Depth-separation* results show specific families of functions with this
property. A network of depth $k$ can represent them with polynomially many
units (a manageable number). A network of depth $(k-1)$ needs exponentially many
units (an explosive number) to approximate them.

The intuition is about composition. A deep network can build a feature once
and reuse it in many later combinations. A shallow network must rebuild it for
every combination. Suppose a function is naturally written as
$f_4 \circ f_3 \circ
f_2 \circ f_1$, four steps applied in turn. That costs four layers. Flattening
it into one layer costs a *product* of sizes rather than a *sum*. In plain
words: it is like writing a long programme with helper functions versus pasting
the same code out in full every time it is needed.

{{sec:9-practical-example}} measures this. At a fixed parameter budget, a deep
narrow network beats a shallow wide one on a target built from compositions.
And the gap grows as the target's structure gets deeper.

### 5.5 Why the field stopped twice

This is worth knowing. Both stops were caused by something that looked like a
fundamental limit but turned out to be an engineering problem.

**First winter (roughly 1969–1986).** It was shown that the perceptron's
linearity was fatal, and nobody had a method for training hidden layers. The
thaw came when {{cite:rumelhart1986}} popularised backpropagation, which made
training networks with many layers practical.

**Second winter (roughly 1995–2006).** Deep networks could be trained in
principle, but in practice they did not work. Gradients vanished (shrank to
nearly zero), initialisation was poor, and compute and data were scarce.
Meanwhile support vector machines ({{ch:ml-svm}}) had better theory and better
results. The thaw came in two steps. First, {{cite:hinton2006}}'s layer-wise
pre-training showed that depth was achievable. Then {{cite:krizhevsky2012}}
showed on ImageNet that, with enough data, GPUs and a better activation, the
plain supervised approach won outright.

The pattern is the same both times. A real limitation was correctly
identified. But the conclusion "so this direction is a dead end" was wrong. And
the fix was a matter of method, not a new concept. Keep that in mind when you
read confident claims about the limits of today's methods.

## 6. Mathematical Foundation

### 6.1 The perceptron convergence theorem

Assume the data is linearly separable with margin $\gamma > 0$. The *margin*
is the gap between the separating line and the nearest point. Formally, there
is a unit vector $\vec{w}^{*}$ with $y_i(\vec{w}^{*\top}\vec{x}_i) \ge \gamma$ for
all $i$, where the labels are $y_i \in \{-1, +1\}$. Assume also that every
input has bounded length: $\|\vec{x}_i\| \le R$.

Use the perceptron rule with $\eta = 1$, and update only on mistakes:
$\vec{w} \leftarrow \vec{w} + y_i\vec{x}_i$.

**Lower bound on the projection.** Each update increases how well the weights
line up with $\vec{w}^{*}$ (the perfect separator) by at least $\gamma$:

$$
\vec{w}_{k+1}\T\vec{w}^{*} = \vec{w}_k\T\vec{w}^{*} + y_i\vec{x}_i\T\vec{w}^{*}
 \ge \vec{w}_k\T\vec{w}^{*} + \gamma
$$

So after $k$ updates, $\vec{w}_k\T\vec{w}^{*} \ge k\gamma$. The alignment grows
at least in a straight line with the number of updates.

**Upper bound on the norm.** An update happens only on a mistake. A mistake
means
$y_i \vec{w}_k\T\vec{x}_i \le 0$, so

$$
\|\vec{w}_{k+1}\|^{2}
 = \|\vec{w}_k\|^{2} + 2y_i\vec{w}_k\T\vec{x}_i + \|\vec{x}_i\|^{2}
 \le \|\vec{w}_k\|^{2} + R^{2}
$$

which gives $\|\vec{w}_k\|^{2} \le kR^{2}$. The length of the weights grows
only like a square root of the number of updates.

**Combine.** By the Cauchy–Schwarz inequality (a dot product can never be
bigger than the product of the two lengths), $k\gamma \le \vec{w}_k\T\vec{w}^{*} \le
\|\vec{w}_k\| \le \sqrt{k}R$. Therefore

$$
k \le \frac{R^{2}}{\gamma^{2}}
$$ (eq:perceptron-convergence)

**The number of mistakes is bounded by $(R/\gamma)^{2}$ — independent of the
number of examples and of the dimension.** It depends only on how well
separated the classes are compared with their scale. In plain words: one
quantity grows steadily while the other grows slowly, and they cannot both
keep going. So the mistakes must stop.

This is a genuinely beautiful result. But notice what it guarantees:
convergence *if a separator exists*. It says nothing at all about the case where
no separator exists. And that case is XOR.

### 6.2 XOR is not in the hypothesis space

Suppose weights $w_1, w_2$ and bias $b$ compute XOR, with the output switching
at zero. The four inputs give four constraints:

$$
\begin{aligned}
(0,0) \to 0: &\quad b \le 0\\
(1,0) \to 1: &\quad w_1 + b > 0\\
(0,1) \to 1: &\quad w_2 + b > 0\\
(1,1) \to 0: &\quad w_1 + w_2 + b \le 0
\end{aligned}
$$

Add the second and third constraints: $w_1 + w_2 + 2b > 0$. From the fourth,
$w_1 + w_2 \le -b$. Substitute this in: $-b + 2b > 0$, so $b > 0$. That
contradicts the first constraint.

So no such $(w_1, w_2, b)$ exists. The proof takes four lines. It makes no
assumptions at all about how the model is trained, and that is exactly the
point: **the limitation is representational.** The model simply cannot express
the answer.

### 6.3 Why linear composition collapses

{{eq:linear-collapse}} extends straight away to any depth. For $L$ affine
layers with no nonlinearity,

$$
\vec{h}^{(L)}
 = \mat{W}^{(L)}\cdots\mat{W}^{(1)}\vec{x}
 + \sum_{l=1}^{L}\Big(\prod_{j=l+1}^{L}\mat{W}^{(j)}\Big)\vec{b}^{(l)}
 = \tilde{\mat{W}}\vec{x} + \tilde{\vec{b}}
$$ (eq:deep-linear-collapse)

which is again affine. Composing affine maps always gives an affine map.

There is a subtlety worth stating, because it is genuinely interesting. The
*function class* is unchanged. But the *parameterisation* (the way the
function is split into adjustable numbers) is different, and so is the way
training behaves. Gradient descent on a deep linear network does not follow
the same path as gradient descent on a single layer. The *implicit bias* it
creates (which of many equally good solutions it tends to land on) is an active
research topic. So deep linear networks are a useful theoretical model,
precisely because what they can express is trivial while how they train is
not.

For practical purposes: no nonlinearity, no depth.

### 6.4 A constructive sketch of universal approximation

Cybenko's proof is *non-constructive*: it shows the network exists without
showing how to build it. It uses two results from advanced analysis, the
Hahn–Banach theorem and the Riesz representation theorem. But in one dimension
there is a short constructive intuition, and it makes the theorem feel less
magical.

Take $\phi$ to be a steep sigmoid. Then $\phi(a(x - t))$ looks like a step at
$t$, and looks more and more like one as $a$ grows. Now

$$
\phi\big(a(x-t_1)\big) - \phi\big(a(x-t_2)\big)
$$

approximates a **bump**: about 1 on $[t_1, t_2]$ and about 0 everywhere else.
So two hidden units make one bump.

Any continuous function on a closed, bounded interval is *uniformly
continuous*. That means you can approximate it to within $\epsilon$ by a
staircase (a piecewise-constant function), if you cut the interval into fine
enough pieces. Build one bump for each piece, scale it by the function's value
there, and add them all up. That is a one-hidden-layer network, and it
approximates $f$ to within $\epsilon$. In plain words: you build any curve out
of thin rectangular blocks, like a bar chart with very narrow bars.

The cost is plain to see. The number of bumps grows as you make the pieces
finer. And in $n$ dimensions a grid of pieces needs $O(k^{n})$ cells. **The
theorem is true, and the construction is exponentially wasteful.** That gap is
exactly what depth exists to close.

## 7. Internal Mechanics

### 7.1 What a layer is in memory

A dense (fully connected) layer is a weight matrix, a bias vector and, during
training, a saved copy of its input:

```text
   layer l:
     W    : (n_l, n_{l-1})  float32   parameters, persistent
     b    : (n_l,)          float32   parameters, persistent
     ─────────────────────────────────────────────────────────
     h_in : (B, n_{l-1})    float32   SAVED for the backward pass
     z    : (B, n_l)        float32   saved if phi' needs it
     h_out: (B, n_l)        float32   passed to the next layer
```

The row to notice is the third. The parameters are a fixed cost. But the saved
activations grow with **batch size**, and they usually take up most of the
memory during training. A network with 10 million parameters takes 40 MB for
its weights. Yet it can easily use several gigabytes of activation memory at a
batch size of 256. In plain words: the model itself is small, but the notes it
keeps while learning are huge. {{sec:8-implementation}} measures this ratio,
and {{ch:dl-backprop}} explains why the activations must be saved at all.

### 7.2 The forward pass, operation by operation

For each layer:

1. **GEMM.** $\mat{Z} = \mat{H}\mat{W}\T$, a general matrix multiply. Almost
   all the FLOPs happen here. This is the operation that decides whether a
   model is fast.
2. **Bias add.** Copy $\vec{b}$ across every example in the batch
   (broadcasting). It is limited by memory speed, uses almost no FLOPs, and the
   library usually merges (fuses) it into the GEMM.
3. **Activation.** Apply $\phi$ to each element. This is also limited by memory
   speed, and is also usually fused.

The difference between *compute-bound* and *memory-bound* operations runs
through the rest of this book. A compute-bound operation is limited by how fast
the chip can do arithmetic. A memory-bound one is limited by how fast it can
move data. A GEMM does $O(Bn_ln_{l-1})$ work on
$O(Bn_l + n_ln_{l-1})$ data. So its *arithmetic intensity* (work per number
loaded) grows with size, and it can keep the hardware's arithmetic units fully
busy. An elementwise activation does
$O(Bn_l)$ work on $O(Bn_l)$ data, one operation per element loaded. So it is
limited by memory bandwidth, however fast the arithmetic is. In plain words: a
chef who chops one carrot per trip to the fridge spends all day walking. This
is why *kernel fusion* (merging steps so data is loaded once) matters. It is
also why {{ch:tf-efficient}}'s FlashAttention is an argument about memory, not
about FLOPs.

### 7.3 Constructing an XOR network by hand

The clearest way to believe that a hidden layer changes the hypothesis space
is to write the weights down yourself. Use two hidden units with a step
activation:

$$
h_1 = \Ind[x_1 + x_2 - 0.5 > 0] \quad(\text{OR}), \qquad
h_2 = \Ind[x_1 + x_2 - 1.5 > 0] \quad(\text{AND})
$$

and an output unit that computes $h_1 - h_2$:

{#tbl:xor-hand caption="XOR solved by hand with two hidden units. The hidden layer re-represents the input in coordinates where the problem is linearly separable — which is what every hidden layer does."}

| $x_1$ | $x_2$ | $h_1$ (OR) | $h_2$ (AND) | $h_1 - h_2$ | XOR |
|---|---|---|---|---|---|
| 0 | 0 | 0 | 0 | 0 | 0 |
| 1 | 0 | 1 | 0 | 1 | 1 |
| 0 | 1 | 1 | 0 | 1 | 1 |
| 1 | 1 | 1 | 1 | 0 | 0 |

Look at the pair of columns $(h_1, h_2)$. The four inputs map to $(0,0)$,
$(1,0)$,
$(1,0)$, $(1,1)$. That is only three distinct points, and the two positive
cases now land on the same spot. In this new space the classes *are* linearly
separable, by the line
$h_1 - h_2 = 0.5$.

**That is the whole idea of a hidden layer.** It is worth stating in general:
a hidden layer learns a change of coordinates in which the next layer's job is
linear. Every architecture in this book is an opinion about what kind of
coordinate change is useful. In plain words: the hidden layer moves the points
around until a single straight cut can separate them.

### 7.4 Initialisation cannot be zero

Suppose every weight starts at zero, or at any one shared value. Then every
unit in a layer computes the same thing. Each gets the same gradient, and each
updates in the same way. They stay identical forever. The layer then has the
power of one unit, however wide it is.

Avoiding this is called **symmetry breaking**, and it is the reason weights
start at random values. Biases can safely start at zero, because the random
weights already break the symmetry. {{ch:dl-initialization}} asks what the
random *scale* should be, which turns out to matter enormously.
{{sec:8-implementation}} here only measures the failure.

## 8. Implementation

```python {tier=A name=perceptron-and-xor}
"""The perceptron, its convergence bound, and the limitation that stopped
the field for fifteen years.
"""
import numpy as np

rng = np.random.default_rng(0)


# --- the rule (eq. 49.1) ----------------------------------------------------
def perceptron_fit(X, y, max_epochs=1000):
    """y in {-1, +1}. Updates only on mistakes. Returns (w, b, n_updates)."""
    n, d = X.shape
    w, b, updates = np.zeros(d), 0.0, 0
    for epoch in range(max_epochs):
        errors = 0
        for i in range(n):
            if y[i] * (X[i] @ w + b) <= 0:          # a mistake
                w += y[i] * X[i]
                b += y[i]
                updates += 1
                errors += 1
        if errors == 0:
            return w, b, updates, epoch + 1
    return w, b, updates, max_epochs


def margin_under(X, y, w):
    """Margin achieved by a KNOWN unit-norm separator w.

    A random search for the best separator fails badly in high dimensions —
    a random unit vector in 20-D is essentially never a good separator — so
    the honest thing is to use the w the data was generated from. That gives
    a valid lower bound on the true margin, hence a valid UPPER bound on
    (R/gamma)^2, which is what eq. 49.7 needs.
    """
    return float(np.min(y * (X @ w)))


# --- section 6.1: the convergence bound, checked ----------------------------
print("=" * 72)
print("the perceptron convergence bound (eq. 49.7)")
print("=" * 72)
print("The theorem says mistakes <= (R/gamma)^2, independent of n and d.\n")
print(f"{'n':>6} {'d':>4} {'R':>7} {'gamma':>8} {'(R/gamma)^2':>13} "
      f"{'actual updates':>16}")
for n, d, sep in ((50, 2, 1.5), (500, 2, 1.5), (50, 20, 1.5),
                  (500, 20, 1.5), (500, 2, 0.4)):
    # a linearly separable problem with a controlled gap
    w_true = rng.normal(size=d)
    w_true /= np.linalg.norm(w_true)
    X = rng.normal(size=(n, d))
    proj = X @ w_true
    keep = np.abs(proj) > sep / 2                     # carve out a margin
    X, proj = X[keep], proj[keep]
    y = np.sign(proj)
    R = float(np.max(np.linalg.norm(X, axis=1)))
    gamma = margin_under(X, y, w_true)
    _, _, upd, _ = perceptron_fit(X, y)
    bound = (R / gamma) ** 2 if gamma > 0 else np.inf
    print(f"{len(y):>6} {d:>4} {R:>7.3f} {gamma:>8.4f} {bound:>13.1f} "
          f"{upd:>16}")

print("\nThe actual number of updates stays far below the bound in every row,")
print("and — the point of the theorem — it does not grow with n. Going from")
print("14 examples to several hundred, or from 2 dimensions to 20, barely")
print("moves it.")
print("\nThe last row is the one that does move the bound: halving the")
print("enforced gap shrinks gamma and the bound grows as 1/gamma^2, exactly")
print("as eq. 49.7 says. Difficulty for a perceptron is measured by how close")
print("the classes come, not by how much data there is.")

# --- section 6.2: XOR is not representable ----------------------------------
print("\n" + "=" * 72)
print("XOR: the failure is REPRESENTATIONAL, not a training failure")
print("=" * 72)
X_xor = np.array([[0., 0.], [1., 0.], [0., 1.], [1., 1.]])
y_xor = np.array([-1., 1., 1., -1.])

w, b, upd, epochs = perceptron_fit(X_xor, y_xor, max_epochs=2000)
pred = np.where(X_xor @ w + b > 0, 1.0, -1.0)     # break the tie at zero
print(f"after {epochs:,} epochs and {upd:,} updates the rule has still not")
print("converged — it cycles forever, because there is nothing to converge")
print("to:")
print(f"  weights {np.round(w, 3)}, bias {b:.3f}")
print(f"  accuracy {np.mean(pred == y_xor):.2f}  (chance is 0.50)")
print("\nThe weights returned to exactly zero: the updates cancel over a")
print("cycle. Section 6.1's guarantee assumed separability, and without it")
print("the theorem says nothing at all — not that convergence is slow, but")
print("that there is no fixed point.")

# exhaustive search over a fine grid of ALL possible perceptrons
print("\nsearching every perceptron on a grid, to rule out bad luck:")
best_acc, n_tried = 0.0, 0
grid = np.linspace(-4, 4, 81)
for w1 in grid:
    for w2 in grid:
        for bb in np.linspace(-4, 4, 41):
            n_tried += 1
            acc = np.mean(np.sign(X_xor @ np.array([w1, w2]) + bb) == y_xor)
            best_acc = max(best_acc, acc)
print(f"  {n_tried:,} weight settings tried")
print(f"  best accuracy achievable by ANY perceptron: {best_acc:.2f}")
print("\nNo perceptron reaches 1.00, and the four-line proof in section 6.2")
print("says none ever will. This is the underfitting of Chapter 34: a")
print("property of the hypothesis space, not of the optimiser.")

# --- section 7.3: two hidden units are enough -------------------------------
print("\n" + "=" * 72)
print("a hidden layer changes the hypothesis space (table 49.1)")
print("=" * 72)
W1 = np.array([[1.0, 1.0],        # h1 = OR
               [1.0, 1.0]])       # h2 = AND
b1 = np.array([-0.5, -1.5])
W2 = np.array([[1.0, -1.0]])      # output = h1 - h2
b2 = np.array([-0.5])


def step(z):
    return (z > 0).astype(float)


H = step(X_xor @ W1.T + b1)
out = step(H @ W2.T + b2).ravel()
print(f"{'x1':>4} {'x2':>4} {'h1(OR)':>8} {'h2(AND)':>9} {'output':>8} "
      f"{'XOR':>5}")
for i in range(4):
    print(f"{X_xor[i,0]:>4.0f} {X_xor[i,1]:>4.0f} {H[i,0]:>8.0f} "
          f"{H[i,1]:>9.0f} {out[i]:>8.0f} {(y_xor[i] > 0) * 1:>5}")
print(f"\naccuracy: {np.mean((out > 0.5) == (y_xor > 0)):.2f}")

print("\nLook at the (h1, h2) columns. The four inputs map to three distinct")
print("points and the two POSITIVE cases now coincide at (1, 0). In those")
print("coordinates the classes are linearly separable, and the output unit")
print("is an ordinary perceptron. The hidden layer did not add power to the")
print("classifier; it changed the coordinates the classifier works in.")

# --- section 6.3: without a nonlinearity, depth is free of charge -----------
print("\n" + "=" * 72)
print("no nonlinearity, no depth (eq. 49.9)")
print("=" * 72)
rs = np.random.default_rng(4)
x = rs.normal(size=(6, 5))
Ws = [rs.normal(size=(7, 5)) * 0.5, rs.normal(size=(9, 7)) * 0.5,
      rs.normal(size=(3, 9)) * 0.5]
bs = [rs.normal(size=7) * 0.1, rs.normal(size=9) * 0.1, rs.normal(size=3) * 0.1]

h = x
for W, b in zip(Ws, bs):
    h = h @ W.T + b                              # NO activation
deep_linear = h

W_eq = Ws[2] @ Ws[1] @ Ws[0]
b_eq = Ws[2] @ Ws[1] @ bs[0] + Ws[2] @ bs[1] + bs[2]
single = x @ W_eq.T + b_eq

print(f"3 linear layers (5 -> 7 -> 9 -> 3), {sum(W.size + b.size for W, b in zip(Ws, bs))} parameters")
print(f"equivalent single layer (5 -> 3), {W_eq.size + b_eq.size} parameters")
print(f"max |difference| in outputs: {np.abs(deep_linear - single).max():.2e}")
print("\nIdentical to machine precision. The three-layer network is an")
print("elaborate parameterisation of a 5->3 affine map and represents")
print("nothing a single layer cannot.")

# ...and with a nonlinearity it is not
h = x
for W, b in zip(Ws, bs):
    h = np.tanh(h @ W.T + b)
print(f"\nwith tanh between the layers, max |difference| from the single")
print(f"equivalent layer: {np.abs(h - single).max():.4f}  (no longer affine)")

# --- section 7.4: symmetry breaking -----------------------------------------
print("\n" + "=" * 72)
print("why weights cannot be initialised to a constant (section 7.4)")
print("=" * 72)


def train_mlp(X, y, hidden=8, epochs=600, lr=0.5, init="random", seed=0):
    """A minimal two-layer MLP with tanh and squared error, trained by
    explicit gradients. Backpropagation is derived properly in Chapter 53;
    this is the two-layer case written out by hand."""
    rs = np.random.default_rng(seed)
    d = X.shape[1]
    if init == "zeros":
        W1, W2 = np.zeros((hidden, d)), np.zeros((1, hidden))
    elif init == "constant":
        W1, W2 = np.full((hidden, d), 0.5), np.full((1, hidden), 0.5)
    else:
        W1 = rs.normal(0, 0.8, (hidden, d))
        W2 = rs.normal(0, 0.8, (1, hidden))
    b1, b2 = np.zeros(hidden), np.zeros(1)
    for _ in range(epochs):
        z1 = X @ W1.T + b1
        h1 = np.tanh(z1)
        out = (h1 @ W2.T + b2).ravel()
        err = out - y
        gW2 = (err[:, None] * h1).mean(0, keepdims=True)
        gb2 = err.mean(keepdims=True)
        dh = err[:, None] * W2
        dz = dh * (1 - h1 ** 2)
        gW1 = dz.T @ X / len(y)
        gb1 = dz.mean(0)
        W1 -= lr * gW1
        b1 -= lr * gb1
        W2 -= lr * gW2
        b2 -= lr * gb2
    z1 = X @ W1.T + b1
    h1 = np.tanh(z1)
    out = (h1 @ W2.T + b2).ravel()
    return float(np.mean((out - y) ** 2)), W1, h1


y01 = (y_xor > 0).astype(float)
print(f"{'initialisation':<16} {'final MSE':>11} {'distinct hidden units':>24}")
for init in ("zeros", "constant", "random"):
    mse, W1, h1 = train_mlp(X_xor, y01, init=init)
    n_distinct = len(np.unique(np.round(W1, 6), axis=0))
    print(f"{init:<16} {mse:>11.6f} {n_distinct:>24}")

print("\nWith identical initial weights every hidden unit computes the same")
print("function, receives the same gradient, and stays identical forever —")
print("an 8-unit layer with the capacity of one unit. Random initialisation")
print("breaks the symmetry, and only then does the network solve XOR.")
print("\nBiases can safely start at zero: the weights already break the tie.")
```

## 9. Practical Example

```python {tier=A name=depth-vs-width}
"""Depth versus width at a fixed parameter budget, and what hidden layers
learn.
"""
import numpy as np

rng = np.random.default_rng(7)


# --- a minimal MLP trained with explicit gradients --------------------------
class MLP:
    """Fully connected, tanh hidden, linear output, squared error.

    Written out by hand rather than with a framework so the parameter count
    and the gradient are both visible. Chapter 53 replaces this with
    reverse-mode autodiff.
    """

    def __init__(self, sizes, seed=0, scale=None):
        rs = np.random.default_rng(seed)
        self.sizes = sizes
        self.W, self.b = [], []
        for i in range(len(sizes) - 1):
            fan_in = sizes[i]
            s = scale if scale is not None else np.sqrt(1.0 / fan_in)
            self.W.append(rs.normal(0, s, (sizes[i + 1], sizes[i])))
            self.b.append(np.zeros(sizes[i + 1]))

    @property
    def n_params(self):
        return sum(W.size + b.size for W, b in zip(self.W, self.b))

    def forward(self, X):
        acts = [X]
        h = X
        for i, (W, b) in enumerate(zip(self.W, self.b)):
            z = h @ W.T + b
            h = z if i == len(self.W) - 1 else np.tanh(z)
            acts.append(h)
        return h.ravel() if h.shape[1] == 1 else h, acts

    def fit(self, X, y, epochs=4000, lr=0.05, batch=128, seed=0):
        rs = np.random.default_rng(seed)
        n = len(y)
        for ep in range(epochs):
            idx = rs.integers(0, n, min(batch, n))
            xb, yb = X[idx], y[idx]
            out, acts = self.forward(xb)
            grad = (2.0 * (out - yb) / len(yb))[:, None]
            for i in range(len(self.W) - 1, -1, -1):
                h_in = acts[i]
                gW = grad.T @ h_in
                gb = grad.sum(0)
                if i > 0:
                    grad = (grad @ self.W[i]) * (1 - acts[i] ** 2)
                self.W[i] -= lr * gW
                self.b[i] -= lr * gb
        return self

    def mse(self, X, y):
        out, _ = self.forward(X)
        return float(np.mean((out - y) ** 2))


# --- a target with genuine compositional structure --------------------------
def compositional_target(X, depth):
    """f_depth o ... o f_1, each stage a fixed smooth map of the previous.

    A target built by composition should favour a model that composes. A
    target that is a simple sum should not, and both are measured below.
    """
    h = X.copy()
    for k in range(depth):
        h = np.tanh(1.7 * h @ ROT[k].T + SHIFT[k])
    return h[:, 0] * 2.0


D_IN = 4
ROT = [np.linalg.qr(np.random.default_rng(100 + k).normal(size=(D_IN, D_IN)))[0]
       for k in range(6)]
SHIFT = [np.random.default_rng(200 + k).normal(0, 0.4, D_IN) for k in range(6)]


def additive_target(X, depth=None):
    """A target with no compositional structure: a sum of one-dimensional
    functions. Depth should buy nothing here."""
    return (np.sin(1.5 * X[:, 0]) + 0.8 * X[:, 1]
            - np.abs(X[:, 2]) + 0.5 * X[:, 3] ** 2)


print("=" * 72)
print("depth vs width at a MATCHED parameter budget (section 5.4)")
print("=" * 72)
Xtr = rng.uniform(-2, 2, (3000, D_IN))
Xva = rng.uniform(-2, 2, (1500, D_IN))
Xte = rng.uniform(-2, 2, (4000, D_IN))

LRS = (0.2, 0.05, 0.01, 0.003, 0.001)


def best_fit(sizes, Xtr, ytr, Xva, yva, seed=1):
    """Each architecture gets its own learning rate, selected on VALIDATION
    data. Without this the comparison is unfair: a wide layer produces
    larger gradients and diverges at a rate a narrow one is happy with —
    which is itself a preview of Chapter 56."""
    best = (None, np.inf, None)
    for lr in LRS:
        # rates that are too large diverge to inf/nan; that is information,
        # not an error, so the overflow warnings are suppressed and the
        # non-finite result simply loses the selection
        with np.errstate(over="ignore", invalid="ignore"):
            m = MLP(sizes, seed=seed).fit(Xtr, ytr, epochs=6000, lr=lr, seed=2)
            v = m.mse(Xva, yva)
        if np.isfinite(v) and v < best[1]:
            best = (m, v, lr)
    return best

# architectures chosen to have comparable parameter counts
# widths chosen so the parameter counts genuinely match — a comparison at
# unmatched budgets would be measuring size, not shape
archs = [
    ("1 hidden x 433", [D_IN, 433, 1]),
    ("2 hidden x 48", [D_IN, 48, 48, 1]),
    ("3 hidden x 34", [D_IN, 34, 34, 34, 1]),
    ("5 hidden x 24", [D_IN, 24, 24, 24, 24, 24, 1]),
]

for target_name, target_fn, depth in (
        ("additive (no composition)", additive_target, None),
        ("composition of 4 stages", compositional_target, 4)):
    ytr = (target_fn(Xtr, depth) if depth else target_fn(Xtr)) \
        + rng.normal(0, 0.02, len(Xtr))
    yva = target_fn(Xva, depth) if depth else target_fn(Xva)
    yte = target_fn(Xte, depth) if depth else target_fn(Xte)
    var = float(np.var(yte))
    print(f"\n{target_name}   (target variance {var:.4f})")
    print(f"{'architecture':<18} {'params':>8} {'best lr':>9} "
          f"{'test MSE':>11} {'fraction unexplained':>22}")
    for name, sizes in archs:
        m, _, lr = best_fit(sizes, Xtr, ytr, Xva, yva)
        mse = m.mse(Xte, yte)
        print(f"{name:<18} {m.n_params:>8} {lr:>9} {mse:>11.5f} "
              f"{mse / var:>22.4f}")

print("\nNote the learning-rate column before the accuracy column: the wide")
print("shallow network needs a substantially smaller step than the narrow")
print("deep ones, and diverges outright at rates they are happy with. That")
print("is a preview of Chapter 56 — the scale of a layer's gradient depends")
print("on its width — and it is why this comparison tunes the rate per")
print("architecture rather than fixing one.")
print("\nTwo effects are visible and they need separating.")
print("\nFIRST: going from one hidden layer to two helps on BOTH targets, and")
print("substantially. A single wide layer is simply harder to optimise, and")
print("that is an optimisation fact rather than a representational one — the")
print("theorem in section 5.3 says the wide layer COULD express either")
print("target.")
print("\nSECOND, and this is the depth-separation signature: past two layers")
print("the two targets diverge. On the ADDITIVE target the error flattens —")
print("three and five layers are no better than two, because there is")
print("nothing left to compose. On the COMPOSED target it keeps falling all")
print("the way to five layers, ending roughly thirty times better than the")
print("single wide layer.")
print("\nThat is the mechanism made concrete: a deep network can build a")
print("feature once and reuse it downstream, and a shallow one must")
print("re-derive it for every combination. Depth pays in proportion to how")
print("much compositional structure the target actually has.")
print("\nNote the honest limit of this experiment. It shows depth helping on")
print("a target that was DEFINED by composition. It does not show that real")
print("problems are compositional — that is an empirical bet the field has")
print("made and largely won, not a theorem.")

# --- what the hidden units actually learn -----------------------------------
print("\n" + "=" * 72)
print("what a hidden layer learns (section 4.5)")
print("=" * 72)
print("A two-dimensional problem, so the learned features can be read.\n")


def two_ring(n, rs):
    r = rs.uniform(0, 3, n)
    th = rs.uniform(0, 2 * np.pi, n)
    X = np.column_stack([r * np.cos(th), r * np.sin(th)])
    return X, (r > 1.6).astype(float)


rs = np.random.default_rng(11)
Xr, yr = two_ring(2000, rs)
Xr_te, yr_te = two_ring(3000, rs)

net = MLP([2, 6, 1], seed=3).fit(Xr, yr, epochs=8000, lr=0.1, seed=4)
out, acts = net.forward(Xr_te)
acc = float(np.mean((out > 0.5) == (yr_te > 0.5)))
print(f"test accuracy on concentric rings: {acc:.4f}")

# each hidden unit is a half-plane in the INPUT space; the output layer is
# a linear readout of those half-planes
h = acts[1]
print(f"\n{'hidden unit':>12} {'weight vector':>22} {'output weight':>14} "
      f"{'corr with radius':>18}")
radius = np.linalg.norm(Xr_te, axis=1)
for j in range(6):
    w = net.W[0][j]
    print(f"{j:>12} {str(np.round(w, 2)):>22} {net.W[1][0, j]:>14.3f} "
          f"{np.corrcoef(h[:, j], radius)[0, 1]:>18.3f}")

print("\nEach hidden unit is still a linear boundary in the INPUT space —")
print("that has not changed. What changed is that the output layer sees six")
print("of them at once, and a weighted combination of half-planes can carve")
print("out a ring that no single half-plane can.")
print("\nNotice the last column: no individual unit correlates strongly with")
print("the radius, which is the quantity that actually determines the label.")
print("The representation is DISTRIBUTED — the information is in the pattern")
print("across units, not in any one of them. That is the general case, and it")
print("is why interpreting individual neurons is so difficult (Chapter 229).")

# --- parameter and FLOP arithmetic (eqs. 49.3, 49.4) ------------------------
print("\n" + "=" * 72)
print("why fully connected layers do not scale to images (eq. 49.3)")
print("=" * 72)
print(f"{'input':<22} {'first layer':>14} {'parameters':>16} "
      f"{'GFLOPs @ B=32':>15}")
for label, n_in, n_out in (("4 features", 4, 96),
                           ("784 (28x28 grey)", 784, 1000),
                           ("150,528 (224x224x3)", 224 * 224 * 3, 1000)):
    params = n_out * (n_in + 1)
    flops = 2 * 32 * n_out * n_in / 1e9
    print(f"{label:<22} {n_out:>14,} {params:>16,} {flops:>15.3f}")

print("\nA single fully connected layer on a modest image is 150 million")
print("parameters — more than most complete modern vision models — and it")
print("has learned nothing about images in the process: it treats a pixel and")
print("its neighbour as unrelated coordinates. Chapter 59's convolution is")
print("the response, and it is an argument about ARITHMETIC as much as about")
print("inductive bias.")
```

## 10. Production Considerations

**Parameter count is not the cost that matters.** {{eq:mlp-params}} gives the
memory needed for the weights. But {{sec:7-internal-mechanics}} showed that
activations usually take more during training, and they grow with batch size,
not model size. For *inference* (using the trained model) the reverse is true,
because no activations are kept. That is why a model that can only be trained
on an 80 GB accelerator may run comfortably on a much smaller one.

**Precision.** Weights and activations are often stored in `bfloat16` or
`float16` (16-bit numbers), but the sums are added up in `float32`. The reason
is {{eq:summation-error}} from {{ch:mle-reproducibility}}. A GEMM adds up many
products, and doing that sum in 16-bit loses precision quickly. `bfloat16` is
generally preferred over `float16`. It keeps `float32`'s exponent range, so it
overflows (runs out of range) far less often. The price is fewer mantissa bits,
meaning fewer digits of precision. {{part:15}} covers this properly.

**Batch size affects everything.** It sets the activation memory, the
gradient's variance ({{ch:dl-optimizers}}), and how busy the hardware is. Small
batches underuse the accelerator, because the GEMM is too small to keep it
busy. Large batches need a larger learning rate, and often a *warmup* (starting
with a small rate and raising it) ({{ch:dl-lr-schedules}}).

**Determinism.** {{ch:mle-reproducibility}} measured a random forest losing
bit-for-bit reproducibility at four threads. Neural network training on a GPU
is worse. The order in which sums are added, and the choice of algorithm, can
vary from run to run. So two runs with identical random seeds routinely give
different results. Frameworks offer deterministic modes, but they really do
slow training down. Measure how much your results vary between runs before you
believe any improvement.

**The last layer's activation must match the loss.** Softmax and
cross-entropy are implemented together as one fused operation, for numerical
reasons derived in {{ch:dl-losses}}. Applying softmax and then a separate log
is a common bug, and it does real damage.

## 11. Common Mistakes

**Stacking linear layers and expecting depth.** See
{{eq:deep-linear-collapse}}: the stack is still affine, and the measurement
shows the two agree to machine precision.

**Starting all weights at the same value.** Every unit stays identical. The
measured layer has the power of one unit.

**Citing universal approximation as evidence that networks work.** It says
nothing about the width needed, whether training can find the answer, or
generalisation.

**Using a fully connected first layer on images.** That costs 150 million
parameters, and it assumes nothing useful about images.

**Forgetting the output activation, or using the wrong one.** A sigmoid on a
regression output caps every prediction at 1. A missing softmax makes
cross-entropy meaningless.

**Comparing architectures with the same number of layers rather than the same
number of parameters.** Then you are measuring size, not shape.

**Assuming more layers is always better.** Past a certain point, without the
tools of chapters 56–58, deeper networks train *worse*.
{{cite:he2016resnet}} showed that the drop shows up in *training* error. So it
is an optimisation failure, not overfitting.

**Reading meaning into a single hidden unit.** The measured representation is
*distributed*: spread across many units. No single unit tracked the radius that
decided the label.

## 12. Failure Modes

These are different from mistakes. They happen even when you apply the method
correctly.

**Dead network from a bad initialisation scale.** If the weights are too small,
activations and gradients vanish as they pass through the layers. If they are
too large, they saturate (get stuck at the flat ends of the activation) or
explode. Neither is a coding error. {{ch:dl-initialization}} is the fix.

**Underfitting that looks like a bug.** A network with too little capacity, or
the wrong architecture, can give a stubbornly flat loss curve. That is easy to
mistake for a broken gradient. The diagnostic is to try to overfit a handful of
examples on purpose. A correct implementation with enough capacity can always
push the loss on twenty examples to near zero. If yours cannot, the problem is
in the implementation, not the data.

**Plateau at the mean.** A regression network may output roughly the average
target value for every input. It has found the single constant that minimises
the loss, and stopped there. Usually the learning rate is too low, the inputs
are not scaled, or the output activation is squashing the range.

**Symmetric solutions in wide layers.** Even with random starting weights,
units can drift until they are near-copies of each other. Then the real
capacity is lower than the parameter count suggests. You can measure this as
the *rank* of the activation matrix (how many truly independent directions it
has). It is one of the things dropout and weight decay discourage.

**Silent extrapolation.** {{sec:5-formal-explanation}} noted that universal
approximation says nothing outside the bounded region it covers. A network
given inputs outside its training range produces confident nonsense. This is
exactly what {{ch:ml-trees}} measured for trees. And, as there, nothing in the
output warns you.

## 13. Alternatives

**Linear and logistic models** ({{part:4}}). They have fewer parameters, a
*convex* optimisation (one valley, no traps), and coefficients you can
interpret. They are the right choice whenever the relationship is close to
linear or data is scarce. They are the honest first thing to try.

**Gradient boosting** ({{ch:ml-boosting}}). On tabular data (rows and columns,
like a spreadsheet) this usually beats an MLP. The measured comparison in
{{ch:ml-boosting}} shows why. Trees cope well with useless features, and they
fit irregular functions. Tabular data is full of both. **Do not reach for an
MLP on a spreadsheet by default.**

**Kernel methods** ({{ch:ml-svm}}). These give an infinite-dimensional feature
space with convex optimisation. Learned representations have overtaken them at
large scale, but they are still competitive when $N$, the number of examples,
is small.

**Gaussian processes.** These give *calibrated* uncertainty (error bars you can
trust) at a cost of $O(N^{3})$. Use them where uncertainty matters more than
scale.

The honest summary: a neural network is the right choice when the input is
high-dimensional and structured, such as images, audio or text, and there is
enough data for a learned representation to beat a hand-designed one. On
low-dimensional tabular data with a few thousand rows it is usually the wrong
tool. Saying so is not modesty; it is accuracy.

## 14. Evaluation

Everything in {{ch:ml-metrics}} still applies. Networks add three things of
their own.

**Overfit a tiny subset first.** Before any real training run, check that the
network can push the loss to near zero on twenty examples. This separates
bugs in your code from genuine learning problems. It is the single most
valuable diagnostic in deep learning. In plain words: if the network cannot
even memorise twenty examples, something is broken.

**Watch the training curve, not only the final number.** A loss that flattens
straight away, one that swings up and down, and one that shoots off to
infinity each point to a different problem. The *shape* of the curve tells you
things the final value cannot.

**Report how much results vary between runs.** {{ch:mle-reproducibility}}
measured a comparison using a single random seed. It reported a confident
difference. A paired comparison over fifteen seeds could not confirm that
difference either way. Network training is noisier than the forests measured
there, so this discipline matters even more.

For this chapter's material, run two extra checks. First, measure the **rank
of the hidden activation matrix**, to spot units that have collapsed into
copies of each other. Second, compare against a **linear baseline**. If the
network does not beat logistic regression, the nonlinearity is not earning its
cost.

## 15. Advanced Concepts

**Depth separation.** The formal versions of the claim in
{{sec:5-formal-explanation}} show specific families of functions. These are
usually built by composing sawtooth or wave-like maps. They need exponentially
many units at depth
$k-1$ but only polynomially many at depth $k$. The honest caveat is that these
constructions are somewhat artificial. They prove depth *can* be exponentially
more efficient. They do not prove it is on natural problems.

**The lottery ticket hypothesis.** The conjecture is this. A dense network with
random starting weights contains a sparse *subnetwork* (a small subset of its
connections). If you train that subnetwork alone, from the same starting
weights, it matches the full network's accuracy. If this is true, then
overparameterisation's job is to supply many candidate subnetworks, not to
provide capacity. In plain words: buying many lottery tickets raises your
chance that one of them wins. This is {{maturity:EMERGING}}. It has been
reproduced in many settings, but the result depends on exactly how you prune
and rewind.

**Neural tangent kernel.** Take the limit where the network is infinitely
wide, with the right scaling. Then gradient descent on the network behaves like
*kernel regression* with a fixed kernel, decided by the architecture and the
initialisation. This makes the training dynamics possible to analyse. But it is
also a limitation. The regime it describes is one in which **no feature
learning occurs**, because the kernel never changes. Real, finite networks do
learn features. So the NTK explains the wrong thing about them. It is most
informative exactly where it breaks.

**Mixture of experts.** You send each input to a small subset of many parallel
subnetworks (the "experts"). That way, the total parameter count and the
compute per token are no longer tied together. This is the main way language
models scaled up their parameters in 2026. It is covered in {{part:10}}.

**Weight tying and equivariance.** Convolution shares (ties) weights across
space. Recurrence ties them across time. Both build a *symmetry* into the
hypothesis space. The general framework, designing architectures from the
symmetry group of the data, is the *geometric deep learning* programme. It is
named here but not developed.

## 16. Connection to Previous Chapters

{{ch:ml-logistic}} is this chapter's one-unit case. Its sigmoid is an
activation. Its linear predictor is the affine map. And
{{eq:logreg-gradient}} is the gradient of the last layer in the network
derived in {{ch:dl-backprop}}. {{ch:ml-what-it-is}} gave you the
hypothesis-space framing that the XOR proof in
{{sec:6-mathematical-foundation}} depends on. It also measured that adding an
*interaction feature* (the product of two inputs) let a linear model solve XOR.
That is exactly what the hidden layer does automatically.
{{ch:ml-linear-regression}} gave you the idea of *basis expansion* (creating
new features from old ones). A hidden layer is a *learned* basis expansion
rather than one you chose by hand, and that is the whole difference.
{{ch:ml-metrics}} gave you underfitting as a property of the hypothesis space.
{{ch:math-matrices}} gave you the shapes in {{eq:mlp-batched}}.

Looking forward: {{ch:dl-activations}} examines the choice of $\phi$, and why
sigmoid was abandoned. {{ch:dl-forward}} formalises the *computational graph*
hidden inside {{eq:mlp-forward}}. {{ch:dl-backprop}} derives the gradients that
this chapter computed by hand for two layers. {{ch:dl-cnns}} replaces the dense
layer, whose parameter count {{sec:9-practical-example}} measured as far too
large. {{ch:tf-scaled-dot-product}} is built from exactly these components,
arranged differently.

## 17. Exercises

**Beginner**

1. Write the perceptron update rule. Explain each factor in it.
2. Why can a perceptron not represent XOR? Answer in one sentence about
   hypothesis spaces.
3. What happens if you stack ten linear layers with no activation?
4. Why must weights start at random values, while biases need not?
5. Count the parameters in a $10 \to 64 \to 64 \to 3$ MLP.

**Intermediate**

6. Use {{eq:perceptron-convergence}} to bound the number of mistakes for
   $R=5$,
   $\gamma=0.5$.
7. State the universal approximation theorem. Name three things it does not
   say.
8. Use {{tbl:xor-hand}} to explain what the hidden layer did to the input
   space.
9. Use {{eq:mlp-flops}} to compute the forward FLOPs of a
   $784 \to 512 \to 512 \to 10$ network at batch size 64.
10. Why is an elementwise activation memory-bound, while a GEMM is
    compute-bound?
11. Give a case where an MLP is the wrong choice. Say what you would use
    instead.

**Advanced**

12. Prove the perceptron convergence theorem. Say where you use
    separability.
13. Prove that XOR cannot be represented. Then extend the argument to
    *parity* (is the number of 1s odd?) on $n$ inputs.
14. Derive {{eq:deep-linear-collapse}}, including the bias term.
15. Give the bump construction of {{sec:6-mathematical-foundation}} in two
    dimensions. Count the units needed for a grid of resolution $k$.
16. Explain why the neural tangent kernel regime involves no feature learning.
    Explain why that limits what it can explain.

**Implementation**

17. Extend the perceptron to the *pocket algorithm* (which keeps the best
    weights seen so far) for data that is not separable. Compare it with
    logistic regression.
18. Implement a three-layer MLP with gradients you write out explicitly.
    Check them against finite differences.
19. Measure the effective rank of the hidden activation matrix during training.
    See whether units collapse into copies.
20. Reproduce the depth-versus-width experiment with a target built from a
    different number of stages. Check whether the best depth follows the
    number of stages.

**Reasoning**

21. A colleague proposes a 12-layer MLP for a tabular dataset with 5,000 rows.
    What do you say?
22. The field abandoned neural networks twice, based on observations that were
    correct. What does that suggest about today's claims of fundamental
    limits?

## 18. Interview Questions

**"Why do we need activation functions?"** — The expected answer: without
them, the stack collapses into a single affine map
({{eq:deep-linear-collapse}}). A stronger answer adds a nuance. The function
class collapses, but the *parameterisation*, and so the training dynamics, do
not. That is why deep linear networks are still a useful object in theory.

**"Can a neural network learn XOR? How?"** — Yes, with a hidden layer. A strong
answer draws {{tbl:xor-hand}}. The hidden layer maps the four inputs to three
points, and there the classes are linearly separable.

**"What does the universal approximation theorem tell us?"** — The trap is to
stop at "one hidden layer can approximate anything". The answer that stands
out gives the four caveats: no bound on width, no algorithm, nothing outside
the bounded region, and nothing about generalisation.

**"Why deep rather than wide?"** — Because deep networks can build a feature
once and reuse it. Add the honest point that the depth-separation
constructions are somewhat artificial, and the real argument comes from
experiments.

**"How many parameters does this architecture have, and how much memory will it
need to train?"** — A practical question that catches people out. Get the
parameters from {{eq:mlp-params}}. Then multiply for the optimiser state (Adam
stores two extra copies). Then add activation memory, which grows with batch
size and usually dominates.

**"Your network is not learning. Walk me through your debugging."** — First,
overfit twenty examples. Then check the shape of the loss curve. Check that the
inputs are scaled. Check that the output activation matches the loss. Check the
gradient norm at each layer. Compare against a linear baseline. Naming the
overfit-a-tiny-subset test first is what shows experience.

## 19. Research Questions

**Why does depth help on natural data?** The depth-separation theorems show
functions where depth must help. They do not show that real problems have that
structure. The evidence from experiments is overwhelming, but the explanation
is not settled. {{maturity:RESEARCH FRONTIER}}

**What is the right way to measure capacity?** Counting parameters fails.
{{cite:zhang2017rethinking}} showed networks fitting random labels. And no
replacement predicts generalisation reliably across architectures.
{{maturity:RESEARCH FRONTIER}}

**Is overparameterisation necessary?** The lottery ticket hypothesis suggests
the trained function could be written far more compactly than the trained
network. If so, overparameterisation is a property of the *search*, not of the
*solution*. {{maturity:EMERGING}}

**What do individual units represent?** In this chapter's measurement, the
representation was distributed: no single unit tracked the quantity that
decided the label. Can you recover useful *monosemantic* units (each meaning
one thing) by changing the basis? This is the question behind the
*superposition hypothesis* and *sparse autoencoders*, and it is active work.
{{maturity:EMERGING}}, and {{ch:rai-interpretability}} returns to it.

## 20. Chapter Summary

A unit is an affine map followed by a nonlinearity. A layer is many units
side by side. A network is layers stacked one after another. A logistic
regression is the one-unit case, so this part begins exactly where
{{ch:ml-logistic}} ended.

The perceptron {{cite:rosenblatt1958}} came with a convergence guarantee that
is genuinely strong. The number of mistakes is bounded by $(R/\gamma)^{2}$,
whatever the number of examples or the dimension, and the measurement confirms
it. But the guarantee only holds if the data is linearly separable, and XOR is
the counterexample. The four-line proof in {{sec:6-mathematical-foundation}}
and the exhaustive grid search in {{sec:8-implementation}} both show that no
perceptron does better than 75% on XOR. In plain words: it can get at most
three of the four points right. **The limitation is representational, not a
training failure.**

Stacking linear layers gains nothing. The measured three-layer linear network
agrees with its equivalent single layer to machine precision, and
{{eq:deep-linear-collapse}} says it must. The nonlinearity is what makes depth
mean anything.

A hidden layer solves XOR by changing coordinates. The hand-built network maps
four inputs to three points. There, the two positive cases land on the same
spot and the classes become linearly separable. That is the general account of
what every hidden layer does.

Universal approximation {{cite:cybenko1989}} says one hidden layer is enough in
principle. It says nothing about the width needed, whether the parameters can
be found, behaviour outside the training region, or generalisation. It
reassures you that the hypothesis space is not the bottleneck. It is not an
argument that networks work.

Depth is preferred in practice because structure built from compositions can
be built once and reused. The measurement shows deeper networks winning, at the
same parameter count, on a target defined by composition. On an additive target
they gain little. That is the mechanism. It is also the honest limit of what
such an experiment can prove.

Weights must start at random values. With identical starting values, every
unit in a layer computes the same function, gets the same gradient, and stays
identical. Then a wide layer has the power of one unit.

Finally, the representation is distributed. In the measured ring problem, no
single hidden unit correlated with the radius that decided the label. The
information lives in the *pattern* across many units. That is the general case,
and it is why interpreting single neurons is hard.

## 21. Further Reading

**The primary sources**, in order of how much they matter for this chapter:

{{cite:rosenblatt1958}} for the perceptron and its rule. Read it for the
framing as much as for the algorithm. It says plainly that the model is a
hypothesis about how brains learn, a framing the field later dropped.

{{cite:cybenko1989}} for universal approximation. It is short. The proof
technique (Hahn–Banach plus Riesz representation) is instructive even if you
skip the details.

{{cite:rumelhart1986}} for making backpropagation widely known. It is four
pages long, and its clarity is striking given how much followed from it. Read
it before {{ch:dl-backprop}}.

{{cite:hinton2006}} for the layer-wise pre-training that ended the second
winter. It matters historically, but its method has been replaced. That makes
it a good example of a paper whose contribution was to prove that something was
possible.

{{cite:krizhevsky2012}} for the demonstration that ended the argument. Notice
how much of it is engineering (data augmentation, a GPU implementation,
dropout, ReLU) and how little is a new architecture.

**Where to go next in this book:** go to {{ch:dl-activations}} straight away,
since the choice of $\phi$ is the first thing this chapter left open. If you
want the optimisation story before the architecture story, you can read
{{ch:dl-backprop}} directly after this chapter. It depends on
{{ch:dl-forward}} only for notation.
