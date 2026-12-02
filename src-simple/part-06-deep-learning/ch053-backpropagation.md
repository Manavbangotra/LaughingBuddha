---
id: dl-backprop
number: 53
part: VI
tier: full
status: reviewed
requires: [dl-forward, dl-losses, dl-activations, math-derivatives, math-matrices]
provides: [backpropagation, reverse-mode-ad, vector-jacobian-product,
           gradient-checking, gradient-accumulation, checkpointing,
           exploding-gradient, gradient-clipping]
citations: [rumelhart1986, goodfellow2016, baydin2018, pascanu2013]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Derive backpropagation from the multivariate chain rule (the chain rule for
   functions with many inputs).
2. Work out the backward pass for a dense layer, an activation and a loss by
   hand.
3. Explain why reverse mode needs only one pass, however many parameters there
   are.
4. Implement reverse-mode automatic differentiation using a tape (a recorded
   list of the operations the forward pass did).
5. Check any gradient numerically and read the result correctly.
6. Explain where a training step's memory and time really go.
7. Diagnose vanishing and exploding gradients from measured gradient sizes at
   each layer.
8. Apply gradient clipping, accumulation and checkpointing, and say what each
   one costs.

## 2. Why This Matters

**This is the algorithm.** Every network in this book is trained by it. Every
framework is this algorithm plus engineering. You can use those frameworks
without deriving it. But you cannot debug a network that will not train
without understanding it. That is because every diagnostic in
{{sec:12-failure-modes}} is a statement about the backward pass.

**Its cost structure explains everything about training.** Why does a training
step cost about three times a forward pass? Why must you store activations
(the outputs of each layer)? Why does memory grow with depth? Why does gradient
checkpointing exist? Why could nobody train very deep networks before residual
connections? These are not separate facts. They all follow from
{{eq:backprop-recursion}}.

**You can see the vanishing and exploding gradient problem in the recursion.**
{{eq:backprop-recursion}} is a product of $L$ matrices, one per layer.
{{cite:pascanu2013}} analysed what such a product does. {{ch:dl-initialization}},
{{ch:dl-normalization}} and residual connections are all responses to it. If
you read the recursion carefully, those chapters will seem obvious rather than
arbitrary.

In plain words: multiply many numbers together and the result either shrinks
towards zero or blows up, unless the numbers are very close to one. Deep
networks multiply many numbers together.

**Gradient checking is the most useful debugging tool in the subject.** It is
ten lines of finite differences: you nudge each input a tiny amount and see
how the loss changes. It catches sign errors, missing transposes, wrong
reductions and dropped branches. {{sec:8-implementation}} uses it on every
component it builds.

## 3. Prerequisites

You need {{ch:dl-forward}} for the computational graph. This chapter walks that
graph in reverse. You need {{ch:dl-losses}} for {{eq:softmax-ce-gradient}},
the first gradient you compute. You need {{ch:dl-activations}} for the
derivatives that appear in the product. You need {{ch:math-derivatives}} for
the chain rule and {{ch:math-matrices}} for Jacobians (tables of how each
output changes with each input).

## 4. Intuitive Explanation

### 4.1 The credit assignment problem

A network has a million parameters and one number that measures how it is
doing: the loss. Change any one parameter and the loss changes. **How much does
it change, for each of the million, without running the network a million
times?**

That is the whole problem, and the obvious answer is bad. You could nudge each
parameter, measure the new loss, and divide by the size of the nudge. That
costs one forward pass per parameter, so a million forward passes for each
training step. Backpropagation gets the same answer with one forward pass and
one backward pass, in total.

Think of a football team that loses a match. The credit assignment problem is
working out how much each player's every move contributed to the loss. Doing it
by replaying the whole match once per move would take forever.

### 4.2 The chain rule, applied backwards

Consider a chain $x \to a \to b \to L$. Here x feeds a, which feeds b, which
feeds the loss L. The chain rule gives

$$
\frac{\partial L}{\partial x}
 = \frac{\partial L}{\partial b}\cdot
   \frac{\partial b}{\partial a}\cdot
   \frac{\partial a}{\partial x}
$$

You can multiply those three factors in either order. If you multiply left to
right, starting from $\partial L/\partial b$, that is **reverse mode**. If you
multiply right to left, that is **forward mode**. With plain numbers the order
does not matter. With matrices it matters enormously.
{{sec:6-mathematical-foundation}} shows why. One order multiplies a row vector
by matrices, which is cheap. The other multiplies matrices by each other, which
is expensive.

```text
   forward pass:    x ──▶ a ──▶ b ──▶ L        compute values
   backward pass:   ∂L/∂x ◀── ∂L/∂a ◀── ∂L/∂b ◀── 1
                                                  ▲
                                         seed: ∂L/∂L = 1
```

Each node receives the gradient of the loss with respect to *its own output*.
It multiplies that by its *local* derivative, meaning how its own output changes
with its own inputs. Then it passes the result to its parents, the nodes that
fed it. No node needs to know anything about the rest of the graph. That
locality is what lets you write the algorithm in a few dozen lines.

In plain words: each step in the chain only has to know its own small piece of
calculus. The pieces are passed back hand to hand, like a bucket chain.

### 4.3 Why one backward pass suffices

Here is the key insight, stated in plain words:

> **Every path from a parameter to the loss passes through the layers above it.**
> So the work of passing gradient back through those upper layers is *shared* by
> every parameter below. Doing it once, from the top down, does that shared work
> exactly once.

Numerical differentiation redoes the shared work for every parameter. That is
why it costs one pass per parameter. Backpropagation does the shared work once
and saves (caches) the result. That is the entire argument for its efficiency.
It is a dynamic-programming argument, not a calculus one. (*Dynamic
programming* means solving a big problem by saving the answers to smaller
sub-problems so you never compute them twice.)

Picture a family tree. To tell every grandchild a message from the
grandparents, you do not visit the grandparents once per grandchild. You tell
the parents once, and each parent tells their own children.

### 4.4 What each node has to know

Very little:

```text
   node:  y = f(x₁, x₂, ...)
   given: ∂L/∂y                     (arrives from the consumer)
   emit:  ∂L/∂xᵢ = (∂y/∂xᵢ)ᵀ · ∂L/∂y   (for each parent)
```

A framework's job is to keep a table of local derivative rules, one for each
kind of operation. Then it runs the graph backwards, applying those rules. To
add a new differentiable operation, you add one row to that table.

## 5. Formal Explanation

### 5.1 Notation

Take a network of $L$ layers with $\vec{h}^{(0)} = \vec{x}$. That is, the
input counts as layer zero. Each layer does this:

$$
\vec{z}^{(l)} = \mat{W}^{(l)}\vec{h}^{(l-1)} + \vec{b}^{(l)},
\qquad
\vec{h}^{(l)} = \phi\big(\vec{z}^{(l)}\big)
$$ (eq:layer-forward-bp)

The first part is the *pre-activation* (the weighted sum plus bias). The second
part applies the activation function to it.

Now define the **error signal** at layer $l$:

$$
\vecgreek{\delta}^{(l)} \equiv \frac{\partial \Like}{\partial \vec{z}^{(l)}}
$$ (eq:delta-def)

This is how much the loss changes when you nudge the pre-activations of that
layer. It is the single most useful definition in the chapter. Everything else
follows from it. Why differentiate with respect to $\vec{z}$ rather than
$\vec{h}$? Because then the parameter gradients drop out in one line.

### 5.2 The four equations

**Output layer.** For softmax with cross-entropy ({{eq:softmax-ce-gradient}}):

$$
\vecgreek{\delta}^{(L)} = \hat{\vec{p}} - \vec{y}
$$ (eq:bp-output)

**Recursion.** For $l = L-1, \dots, 1$, working downwards:

$$
\vecgreek{\delta}^{(l)}
 = \Big(\mat{W}^{(l+1)\top}\vecgreek{\delta}^{(l+1)}\Big)
   \odot \phi'\big(\vec{z}^{(l)}\big)
$$ (eq:backprop-recursion)

**Weight gradient.**

$$
\frac{\partial \Like}{\partial \mat{W}^{(l)}}
 = \vecgreek{\delta}^{(l)}\vec{h}^{(l-1)\top}
$$ (eq:bp-weight)

**Bias gradient.**

$$
\frac{\partial \Like}{\partial \vec{b}^{(l)}} = \vecgreek{\delta}^{(l)}
$$ (eq:bp-bias)

That is four equations, derived in {{sec:6-mathematical-foundation}}. They are
the whole algorithm. {{cite:rumelhart1986}} is these four equations, plus the
observation that they made deep networks trainable.

In plain words: start with the error at the top. Pass it down one layer at a
time. At each layer, read off how to change the weights and biases.

### 5.3 Reading the recursion

{{eq:backprop-recursion}} is worth staring at. Three separate later chapters
are responses to what it says.

**It is a product.** Unroll it from layer $L$ down to layer $l$:

$$
\vecgreek{\delta}^{(l)} = \left[\prod_{k=l+1}^{L}
 \mat{D}^{(k-1)}\mat{W}^{(k)\top}\right]\vecgreek{\delta}^{(L)}
$$ (eq:unrolled-backprop)

with $\mat{D}^{(k)} = \diag(\phi'(\vec{z}^{(k)}))$, a diagonal matrix holding
the activation slopes. This is a product of $L-l$ matrices. So its size is
controlled by the product of their singular values (roughly, how much each
matrix stretches a vector). Suppose those average slightly below 1. Then the
gradient vanishes exponentially with depth. If they average slightly above 1,
it explodes. This is the central problem of this part of the book, written as
an equation.

In plain words: 0.9 multiplied by itself 50 times is about 0.005. 1.1
multiplied by itself 50 times is about 117. Small differences per layer become
huge differences across many layers.

**It flows through $\mat{W}\T$, not $\mat{W}$.** The transpose (the matrix
flipped over its diagonal) is not decoration. Forward propagation maps
$\R^{n_{l-1}} \to \R^{n_l}$, from the width of one layer to the width of the
next. Gradient propagation goes the other way. If you get it wrong, you get a
shape error when layers have different widths. When they have the same width,
you get a gradient that is silently wrong.

**It is multiplied elementwise by $\phi'$.** A saturated unit (one whose
activation is flat, so its slope is near zero) contributes a factor near zero.
That blocks gradient to *everything below it on that path*. This is
{{ch:dl-activations}}'s argument, arriving at the place where it does its
damage.

### 5.4 Batched form

In practice you process a batch of B examples at once. With
$\mat{H}^{(l)} \in \R^{B \times n_l}$ and
$\mat{\Delta}^{(l)} \in \R^{B \times n_l}$, each row is one example:

$$
\mat{\Delta}^{(l)} = \big(\mat{\Delta}^{(l+1)}\mat{W}^{(l+1)}\big)
 \odot \phi'\big(\mat{Z}^{(l)}\big)
$$ (eq:batched-backprop)

$$
\frac{\partial \Like}{\partial \mat{W}^{(l)}}
 = \frac{1}{B}\,\mat{\Delta}^{(l)\top}\mat{H}^{(l-1)},
\qquad
\frac{\partial \Like}{\partial \vec{b}^{(l)}}
 = \frac{1}{B}\sum_{i=1}^{B}\mat{\Delta}^{(l)}_{i,:}
$$ (eq:batched-param-grads)

There are two things to notice. First, the parameter gradient **sums over the
batch**, because every example contributes to the same shared parameter. The
error signal, by contrast, does not mix examples at all. Row $i$ of
$\mat{\Delta}$ depends only on example $i$. Second, the $1/B$ is the mean
reduction of {{ch:dl-losses}} (averaging over the batch). It must appear
exactly once. Putting it in both the loss and the gradient is a common bug,
and a hard one to spot.

### 5.5 Why reverse and not forward

Both modes compute exact derivatives. Their costs differ:

{#tbl:ad-modes caption="The two modes of automatic differentiation. The choice is determined entirely by the shape of the function: reverse mode is efficient for many inputs and one output, which is exactly what a loss is."}

| | Forward mode | Reverse mode |
|---|---|---|
| Propagates | input perturbation forwards | output sensitivity backwards |
| Cost | $O(n_{\text{in}})$ passes | $O(n_{\text{out}})$ passes |
| Memory | $O(1)$ extra | stores all activations |
| Good for | few inputs, many outputs | many inputs, one output |
| A neural loss | $10^{9}$ passes | 1 pass |

A neural network has $10^6$–$10^{12}$ inputs, from a million to a trillion. Here
the "inputs" are the parameters. It has one output: the loss. Reverse mode is
not a clever choice here. It is the only one that is practical. The price is
memory, because you must store the activations. Every memory technique in
{{sec:15-advanced-concepts}} is an attempt to pay less of that price.

## 6. Mathematical Foundation

### 6.1 The multivariate chain rule

Suppose $\Like$ depends on $\vec{z}^{(l)}$ only through $\vec{z}^{(l+1)}$.
In other words, layer l affects the loss only by way of the next layer. Then:

$$
\frac{\partial \Like}{\partial z_j^{(l)}}
 = \sum_{k} \frac{\partial \Like}{\partial z_k^{(l+1)}}
   \frac{\partial z_k^{(l+1)}}{\partial z_j^{(l)}}
$$ (eq:multivariate-chain)

**The sum over $k$ is the whole content.** A change in $z_j^{(l)}$ reaches the
loss through *every* unit of the next layer, and the effects add up. This is
the same fact as {{ch:dl-forward}}'s rule that "a tensor with two consumers
accumulates". Here the consumers happen to be all the units of a layer.

In plain words: if one rumour reaches you through five friends, its total
effect on you is the sum of what each friend passed on.

### 6.2 Deriving the recursion

From {{eq:layer-forward-bp}}, $z_k^{(l+1)} = \sum_m W^{(l+1)}_{km}
\phi(z^{(l)}_m) + b^{(l+1)}_k$. Only the $m = j$ term depends on $z_j^{(l)}$.
So

$$
\frac{\partial z_k^{(l+1)}}{\partial z_j^{(l)}}
 = W^{(l+1)}_{kj}\,\phi'\big(z_j^{(l)}\big)
$$

Substitute this into {{eq:multivariate-chain}}:

$$
\delta_j^{(l)}
 = \sum_k \delta^{(l+1)}_k W^{(l+1)}_{kj}\,\phi'\big(z_j^{(l)}\big)
 = \Big[\mat{W}^{(l+1)\top}\vecgreek{\delta}^{(l+1)}\Big]_j
   \phi'\big(z_j^{(l)}\big)
$$

which is {{eq:backprop-recursion}}. $\square$

The transpose appears because the sum runs over $k$, which is the *row* index
of $\mat{W}^{(l+1)}$. You pair it with $\vecgreek{\delta}^{(l+1)}$, and
$\sum_k W_{kj}\delta_k = [\mat{W}\T\vecgreek{\delta}]_j$. Summing down a
column of a matrix is the same as using the transposed matrix.

### 6.3 Deriving the parameter gradients

We have $z_i^{(l)} = \sum_j W^{(l)}_{ij}h^{(l-1)}_j + b^{(l)}_i$. So
$\partial z_i^{(l)}/\partial W^{(l)}_{ij} = h_j^{(l-1)}$. Also, only the $i$-th
component of $\vec{z}^{(l)}$ involves $W^{(l)}_{ij}$. Therefore

$$
\frac{\partial \Like}{\partial W^{(l)}_{ij}}
 = \delta_i^{(l)}h_j^{(l-1)}
$$

which is {{eq:bp-weight}} written one entry at a time. It is an outer product:
every error at this layer times every input from the layer below. And
$\partial z_i^{(l)}/\partial b^{(l)}_i = 1$ gives {{eq:bp-bias}}. $\square$

**An interpretation worth keeping:** the gradient of a weight is (how wrong the
unit above was) × (how active the unit below was). A weight is blamed in
proportion to both. So a dead unit below stops the weight learning just as
well as a satisfied unit above does.

Think of a pipe between two rooms. Water flows through it only if the room
below is sending water *and* the room above wants it. If either side is shut,
nothing moves.

### 6.4 The vector-Jacobian product

Here is the general statement. It is what a framework actually implements.
Take $\vec{y} = f(\vec{x})$ with Jacobian
$\mat{J} = \partial\vec{y}/\partial\vec{x}$, and let
$\bar{\vec{y}} = \partial\Like/\partial\vec{y}$ be the gradient arriving from
above. Then:

$$
\bar{\vec{x}} = \mat{J}\T\bar{\vec{y}}
$$ (eq:vjp)

This is called the *vector-Jacobian product*, or VJP.

**The Jacobian is never built.** For a dense layer with 1000 inputs and 1000
outputs, $\mat{J}$ has $10^6$ entries, a million numbers. The VJP is a single
matrix–vector product. Every backward rule in a framework is a routine that
computes {{eq:vjp}} directly.

Here are three examples. The same pattern shows in all of them:

{#tbl:vjp-rules caption="Vector-Jacobian products for the operations of a dense network. Note that none of them constructs a Jacobian — the structure of each operation lets the product be computed directly, which is why the backward pass costs about the same as the forward one."}

| Operation | Jacobian | VJP $\bar{\vec{x}} = \mat{J}\T\bar{\vec{y}}$ |
|---|---|---|
| $\vec{y} = \mat{W}\vec{x}$ | $\mat{W}$ | $\mat{W}\T\bar{\vec{y}}$ |
| $\vec{y} = \phi(\vec{x})$ elementwise | $\diag(\phi'(\vec{x}))$ | $\phi'(\vec{x})\odot\bar{\vec{y}}$ |
| $\vec{y} = \softmax(\vec{x})$ | $\diag(\vec{y}) - \vec{y}\vec{y}\T$ | $\vec{y}\odot(\bar{\vec{y}} - \vec{y}\T\bar{\vec{y}})$ |

People often write the softmax row out as a full matrix. They should not. The
right-hand form costs $O(C)$, while building the Jacobian costs $O(C^2)$. For
a softmax over a whole vocabulary of tens of thousands of words, that
difference decides whether it is practical at all.

### 6.5 The cost of the backward pass

For a dense layer, the forward pass is one matmul (matrix multiplication). The
backward pass is two:

$$
\underbrace{\mat{\Delta}^{(l)}\mat{W}^{(l)}}_{\text{gradient to the input}},
\qquad
\underbrace{\mat{\Delta}^{(l)\top}\mat{H}^{(l-1)}}_{\text{gradient to the weights}}
$$ (eq:two-backward-matmuls)

The first sends the gradient down to the layer below. The second gives the
gradient for this layer's weights. Both are the same size as the forward
matmul. Hence:

$$
F_{\text{step}} \approx 3\,F_{\text{fwd}}
$$ (eq:three-x-rule)

**This is where the rule of thumb "training costs 3× inference" comes from.**
It is exact for the matmuls and approximate overall. Note that you do not need
the first of the two at $l = 1$, because there is no layer below that needs the
gradient. Frameworks skip it when the input does not need gradients.

In plain words: for every multiplication on the way forward, you do two of the
same size on the way back. One forward plus two backward makes three.

### 6.6 Why gradients vanish or explode

Take norms (sizes) on both sides of {{eq:unrolled-backprop}}:

$$
\big\|\vecgreek{\delta}^{(l)}\big\|
 \le \big\|\vecgreek{\delta}^{(L)}\big\|
 \prod_{k=l+1}^{L}\big\|\mat{D}^{(k-1)}\big\|\,\big\|\mat{W}^{(k)}\big\|
$$ (eq:gradient-norm-bound)

Let $\sigma$ be a typical value of $\|\mat{W}^{(k)}\|$ and $\gamma$ a typical
value of $\|\mat{D}^{(k)}\|$. Then the product behaves like
$(\gamma\sigma)^{L-l}$:

- $\gamma\sigma < 1$: **vanishing**, shrinking exponentially with depth.
- $\gamma\sigma > 1$: **exploding**, growing exponentially with depth.
- $\gamma\sigma \approx 1$: trainable.

The safe window is narrow, and it must hold at every layer. So you are unlikely
to land in it by accident. That is why {{ch:dl-initialization}} sets $\sigma$
on purpose. Notice the lopsidedness: **exploding gradients are easy to fix and
vanishing ones are not.** Clipping can cap a gradient that is too large.
Nothing can recover information that has been multiplied by $10^{-12}$, a
millionth of a millionth.

{{cite:pascanu2013}} gives the analysis for recurrent networks. There the same
matrix appears at every time step, so the product becomes a matrix power. That
is a sharper version of the same problem, covered in {{ch:dl-rnns}}.

### 6.7 Gradient checking

For a single-number loss $\Like(\theta)$, the central difference is

$$
\frac{\partial \Like}{\partial\theta}
 \approx \frac{\Like(\theta+\epsilon)-\Like(\theta-\epsilon)}{2\epsilon}
 + O(\epsilon^2)
$$ (eq:central-difference)

You nudge the parameter up and down by a tiny amount, and divide the change in
loss by the total distance moved. Its truncation error (the error from using a
finite nudge instead of an infinitely small one) is $O(\epsilon^2)$. The simpler
forward difference has error $O(\epsilon)$. So the central difference is worth
the extra loss evaluation.

The error has two competing parts. Truncation error falls as $\epsilon^2$.
But **roundoff error grows as $\epsilon^{-1}$**. That is because you subtract
two nearly equal numbers of size $\Like$, and that loses precision. If the
nudge is too big, truncation hurts. If it is too small, roundoff hurts.
Balancing the two:

$$
\epsilon^\star \sim \left(\frac{\varepsilon_{\text{mach}}}{1}\right)^{1/3}
 \approx 6\times10^{-6}\ \text{in float64}
$$ (eq:optimal-epsilon)

So $\epsilon = 10^{-5}$ is close to the best choice in float64 (double
precision). Gradient checking in float32 is close to useless, because the
roundoff floor swamps everything.

Always compare the **relative** error, never the absolute error:

$$
\text{rel} = \frac{|g_{\text{analytic}} - g_{\text{numeric}}|}
 {\max(|g_{\text{analytic}}|, |g_{\text{numeric}}|, 10^{-8})}
$$ (eq:relative-error)

Below $10^{-7}$ means correct. Above $10^{-4}$ means a bug. In between is
suspicious, and it usually means you are near a point where the function is not
smooth. That is the next paragraph.

> WARNING: **ReLU breaks gradient checking near zero.** ReLU is not
> differentiable at zero: it has a sharp corner (a kink) there. So a nudge of
> $\epsilon$ can land on both sides of the kink. The numerical estimate then
> becomes the average of the slopes on the two sides, while the analytic value
> is one of them. Inside that band of width $2\epsilon$, a *correct*
> implementation can report a relative error of up to 1.0. The band is narrow.
> So a small check will usually miss it, and a large one will eventually hit it.
> {{sec:8-implementation}} measures both outcomes. Check with a smooth
> activation instead, or skip points where $|z| < \epsilon$.

## 7. Internal Mechanics

### 7.1 The tape, backwards

{{ch:dl-forward}}'s tape recorded each operation as it ran. The backward pass
is:

```text
   grads = {output_node: 1.0}
   for (op, inputs, output) in reversed(tape):
       g_out = grads.get(output, 0)
       for inp, g_in in zip(inputs, BACKWARD[op](g_out, inputs, output)):
           grads[inp] = grads.get(inp, 0) + g_in      # ACCUMULATE, never assign
   return grads
```

That is six lines. The `+=` is the multivariate chain rule of
{{eq:multivariate-chain}}. Replace it with `=` and you get a wrong gradient
whenever any tensor feeds more than one consumer. This is the most common bug
in hand-written autodiff (automatic differentiation). It is silent on simple
chains and only shows up once the graph branches.

In plain words: if two friends both owe you money, you add up what each pays.
If you write down only the last payment, you have lost one of them.

### 7.2 Where memory goes

A training step holds four things:

```text
   parameters              θ            P values
   gradients               ∂L/∂θ        P values
   optimiser state         e.g. m, v    0, P, or 2P values (Ch 54)
   activations             stored h     B · Σ nₗ values
```

For a small model with a large batch, activations take most of the memory.
For a large model with a small batch, parameters and optimiser state do. Adam
(a popular optimiser) keeps two extra numbers per parameter, called moments.
So a model that needs $P$ for its weights needs $4P$ before a single activation
is stored: weights, gradients, and two moments. That is the arithmetic behind
the saying "you can serve a model four times larger than you can train".

### 7.3 Gradient accumulation

Say you want to train with an effective batch of 512, but you only have memory
for 64:

```text
   zero the gradients
   for 8 micro-batches of 64:
       forward, backward       gradients ACCUMULATE
   scale by 1/8, then step
```

For anything that is a mean over examples, this is mathematically identical to
a single batch of 512. **It is not identical for batch normalisation**, because
that computes its statistics separately for each micro-batch
({{ch:dl-normalization}}). This exception causes a lot of confusion about why
accumulation "does not reproduce".

In plain words: you can carry a heavy load up the stairs in eight trips instead
of one. You end up with the same load at the top, as long as nothing in the
process depends on how big each trip was.

### 7.4 Gradient checkpointing

Standard backprop stores every activation. That is $O(L)$ memory and one
forward pass. Checkpointing stores only every $\sqrt{L}$-th activation. During
the backward pass, it recomputes the stretch between two saved checkpoints:

$$
\text{memory } O\!\left(\sqrt{L}\right), \qquad
\text{compute } \approx 1.33\times
$$ (eq:checkpointing-tradeoff)

The extra compute is about one more forward pass. A step already costs three
forward passes, so that is about a third more. Spending a third more time to
get a square-root cut in memory is usually an easy decision. For example, a
100-layer network would store 10 checkpoints instead of 100 activations. It is
how long-context transformers fit in memory at all.

### 7.5 What frameworks do that this chapter's implementation does not

Frameworks add several optimisations. *Kernel fusion* combines the elementwise
parts of the backward pass, so they do not each read and write the whole tensor
({{ch:dl-forward}}). They accumulate in place into buffers set aside in
advance. They skip the input-gradient matmul at the first layer. They recompute
cheap activations instead of storing them. And they schedule the graph so that
the backward pass overlaps with communication between machines in distributed
training ({{ch:inf-distributed}}).

None of this changes {{eq:backprop-recursion}}. All of it changes the constant
factor in front of the cost.

## 8. Implementation

The first listing builds backpropagation for a dense network straight from the
four equations, and checks it against central differences.

```python {tier=A name=backprop-by-hand}
"""Backpropagation for a dense network, written from eqs. 53.3-53.6 and
verified against central differences.
"""
import numpy as np

rng = np.random.default_rng(0)


def softmax(z):
    z = z - z.max(axis=-1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=-1, keepdims=True)


class Net:
    """A dense network with an explicit, equation-by-equation backward pass."""

    def __init__(self, sizes, act="tanh", seed=0):
        rs = np.random.default_rng(seed)
        self.W = [rs.normal(0, np.sqrt(2.0 / sizes[i]),
                            (sizes[i], sizes[i + 1]))
                  for i in range(len(sizes) - 1)]
        self.b = [np.zeros(sizes[i + 1]) for i in range(len(sizes) - 1)]
        self.act = act

    def _phi(self, z):
        return np.tanh(z) if self.act == "tanh" else np.maximum(0.0, z)

    def _dphi(self, z, h):
        return 1 - h ** 2 if self.act == "tanh" else (z > 0).astype(z.dtype)

    def forward(self, X):
        """Eq. 53.1. Stores Z and H because eqs. 53.4-53.5 need them."""
        self.Z, self.H = [], [X]
        h = X
        for i, (W, b) in enumerate(zip(self.W, self.b)):
            z = h @ W + b
            self.Z.append(z)
            h = self._phi(z) if i < len(self.W) - 1 else z
            self.H.append(h)
        return h                                   # logits

    def loss(self, X, y_idx):
        logits = self.forward(X)
        m = logits.max(axis=1, keepdims=True)
        lse = m[:, 0] + np.log(np.exp(logits - m).sum(axis=1))
        return float(np.mean(lse - logits[np.arange(len(X)), y_idx]))

    def backward(self, y_idx):
        """Eqs. 53.3, 53.7, 53.8 — one line each, in order."""
        B = len(y_idx)
        onehot = np.eye(self.W[-1].shape[1])[y_idx]
        delta = (softmax(self.H[-1]) - onehot)            # eq. 53.3
        gW, gb = [None] * len(self.W), [None] * len(self.W)
        for l in reversed(range(len(self.W))):
            gW[l] = self.H[l].T @ delta / B               # eq. 53.8
            gb[l] = delta.mean(axis=0)                    # eq. 53.8
            if l > 0:
                delta = (delta @ self.W[l].T) * self._dphi(   # eq. 53.7
                    self.Z[l - 1], self.H[l])
        return gW, gb


# --- section 6.7: verify against central differences ------------------------
def gradient_check(net, X, y_idx, eps=1e-5, n_samples=60, seed=0):
    """Eq. 53.18 on a random sample of coordinates, compared by eq. 53.20."""
    net.forward(X)                     # backward() reads what forward stored
    gW, gb = net.backward(y_idx)
    rs = np.random.default_rng(seed)
    worst, results = 0.0, []
    for name, params, grads in (("W", net.W, gW), ("b", net.b, gb)):
        for l, (P, G) in enumerate(zip(params, grads)):
            flat, gflat = P.reshape(-1), G.reshape(-1)
            idx = rs.choice(len(flat), size=min(n_samples, len(flat)),
                            replace=False)
            rels = []
            for i in idx:
                orig = flat[i]
                flat[i] = orig + eps
                lp = net.loss(X, y_idx)
                flat[i] = orig - eps
                lm = net.loss(X, y_idx)
                flat[i] = orig
                num = (lp - lm) / (2 * eps)
                ana = gflat[i]
                rels.append(abs(ana - num)
                            / max(abs(ana), abs(num), 1e-8))
            r = float(np.max(rels))
            results.append((f"{name}[{l}]", P.shape, r))
            worst = max(worst, r)
    net.forward(X)
    return worst, results


print("=" * 72)
print("gradient check: hand-derived backward vs central differences")
print("=" * 72)
X = rng.normal(size=(12, 7))
y = rng.integers(0, 4, size=12)
net = Net([7, 9, 6, 4], act="tanh", seed=1)
worst, results = gradient_check(net, X, y)
print(f"{'parameter':<12} {'shape':>12} {'max relative error':>21}")
for name, shape, r in results:
    print(f"{name:<12} {str(shape):>12} {r:>21.3e}")
print(f"\nworst relative error: {worst:.3e}")
print("verdict:", "CORRECT (< 1e-7)" if worst < 1e-7 else
      "SUSPICIOUS" if worst < 1e-4 else "BUG (> 1e-4)")
print("\nEvery one of eqs. 53.3, 53.7 and 53.8 is confirmed. This check is")
print("ten lines and it is the reason you never have to wonder whether a")
print("hand-written backward pass is right.")

# --- the epsilon trade-off of eq. 53.19 -------------------------------------
print("\n" + "=" * 72)
print("choosing epsilon: truncation against roundoff (eq. 53.19)")
print("=" * 72)
print(f"{'epsilon':>10} {'max rel error':>16} {'dominated by':<24}")
for e in (1e-1, 1e-2, 1e-3, 1e-5, 1e-7, 1e-9, 1e-11, 1e-13):
    w, _ = gradient_check(net, X, y, eps=e, n_samples=25)
    which = ("truncation (O(eps^2))" if e > 1e-5
             else "balanced" if e > 1e-7 else "roundoff (O(eps^-1))")
    print(f"{e:>10.0e} {w:>16.3e} {which:<24}")
print("\nThe error is V-shaped in epsilon, exactly as eq. 53.19 predicts: too")
print("large and the quadratic truncation term dominates, too small and")
print("catastrophic cancellation in the numerator does. The minimum sits")
print("near 1e-5 in float64, which is where the standard advice comes from.")

# --- the ReLU caveat --------------------------------------------------------
print("\n" + "=" * 72)
print("why gradient checking fails on ReLU (section 6.7 warning)")
print("=" * 72)
for act in ("tanh", "relu"):
    net_a = Net([7, 9, 6, 4], act=act, seed=1)
    w, _ = gradient_check(net_a, X, y, n_samples=200, seed=3)
    print(f"{act:<6} worst relative error over 200 coordinates: {w:.3e}")

print("\nBoth pass, which is the honest result and not the one the warning")
print("in section 6.7 might lead you to expect. On a random network no")
print("pre-activation happened to land within epsilon of zero, so the kink")
print("was never crossed and the check never saw it.")
print("\nThe failure is real; it just has to be provoked. Here is the kink")
print("in isolation, checking d/dz of relu(z) at a few distances from it:\n")
eps = 1e-5
print(f"{'z':>12} {'analytic':>10} {'central diff':>14} {'relative error':>16}")
for z in (1.0, 1e-3, 2e-5, 1e-5, 1e-6, 0.0, -1e-6, -2e-5):
    ana = 1.0 if z > 0 else 0.0
    num = (max(0.0, z + eps) - max(0.0, z - eps)) / (2 * eps)
    rel = abs(ana - num) / max(abs(ana), abs(num), 1e-8)
    print(f"{z:>12.1e} {ana:>10.1f} {num:>14.4f} {rel:>16.4f}")

print("\nOutside a band of width 2*epsilon the check is exact. Inside it,")
print("the perturbation straddles the kink and the central difference")
print("returns the AVERAGE of the two one-sided derivatives, so a correct")
print("implementation reports a relative error up to 1.0.")
print("\nThis matters because the natural reaction — 'my ReLU gradient is")
print("broken' — sends people looking for a bug that is not there. The band")
print("is narrow, so on a small check you will usually miss it and on a")
print("large one you will eventually hit it. Check with a smooth activation,")
print("or skip coordinates whose pre-activation is within epsilon of a kink.")

# --- the accumulate-vs-assign bug of section 7.1 ----------------------------
print("\n" + "=" * 72)
print("the accumulate-vs-assign bug, on a branching graph (section 7.1)")
print("=" * 72)
print("f(x) = sum(tanh(Wx) * relu(Wx)) — W is used ONCE but its output")
print("feeds TWO consumers, so its gradient has two contributions.\n")

W0 = rng.normal(size=(5, 5))
x0 = rng.normal(size=(4, 5))


def f(W):
    z = x0 @ W
    return float(np.sum(np.tanh(z) * np.maximum(0.0, z)))


z0 = x0 @ W0
t, r = np.tanh(z0), np.maximum(0.0, z0)
dz_tanh = r * (1 - t ** 2)                    # through the tanh branch
dz_relu = t * (z0 > 0)                        # through the relu branch

g_both = x0.T @ (dz_tanh + dz_relu)           # correct: ACCUMULATE
g_one = x0.T @ dz_relu                        # bug: last write wins

num = np.zeros_like(W0)
for i in range(W0.shape[0]):
    for j in range(W0.shape[1]):
        Wp, Wm = W0.copy(), W0.copy()
        Wp[i, j] += 1e-6
        Wm[i, j] -= 1e-6
        num[i, j] = (f(Wp) - f(Wm)) / 2e-6

rel = lambda g: float(np.max(np.abs(g - num)
                             / np.maximum(np.abs(num), 1e-8)))
print(f"accumulating both branches : relative error {rel(g_both):.3e}")
print(f"assigning (one branch lost): relative error {rel(g_one):.3e}")
print(f"cosine similarity of the two gradients: "
      f"{float(g_both.ravel() @ g_one.ravel() / (np.linalg.norm(g_both) * np.linalg.norm(g_one))):.4f}")
print("\nThat cosine is the reason this bug survives. The wrong gradient")
print("still points broadly downhill, so the model still trains — worse,")
print("and for reasons that look like a bad learning rate. The `+=` in")
print("section 7.1 is not a stylistic choice.")
```

The second listing builds reverse-mode automatic differentiation in about
eighty lines. It takes the tape of Chapter 51 and walks it backwards.

```python {tier=A name=reverse-mode-autodiff}
"""Reverse-mode automatic differentiation in about eighty lines: the tape of
Chapter 51, walked backwards with eq. 53.13.
"""
import numpy as np

rng = np.random.default_rng(0)


class Tensor:
    """A value, its gradient, and how it was produced."""

    def __init__(self, data, parents=(), backward=None, name=""):
        self.data = np.asarray(data, dtype=np.float64)
        self.grad = np.zeros_like(self.data)
        self.parents = parents
        self._backward = backward or (lambda: None)
        self.name = name

    # --- operations: each records its own VJP (eq. 53.13) -------------------
    def __add__(self, other):
        other = other if isinstance(other, Tensor) else Tensor(other)
        out = Tensor(self.data + other.data, (self, other), name="add")

        def back():
            self.grad += _unbroadcast(out.grad, self.data.shape)
            other.grad += _unbroadcast(out.grad, other.data.shape)
        out._backward = back
        return out

    def __mul__(self, other):
        other = other if isinstance(other, Tensor) else Tensor(other)
        out = Tensor(self.data * other.data, (self, other), name="mul")

        def back():
            self.grad += _unbroadcast(other.data * out.grad, self.data.shape)
            other.grad += _unbroadcast(self.data * out.grad, other.data.shape)
        out._backward = back
        return out

    def __matmul__(self, other):
        out = Tensor(self.data @ other.data, (self, other), name="matmul")

        def back():                                    # table 53.2, row 1
            self.grad += out.grad @ other.data.T
            other.grad += self.data.T @ out.grad
        out._backward = back
        return out

    def tanh(self):
        t = np.tanh(self.data)
        out = Tensor(t, (self,), name="tanh")

        def back():
            self.grad += (1 - t ** 2) * out.grad       # table 53.2, row 2
        out._backward = back
        return out

    def relu(self):
        out = Tensor(np.maximum(0.0, self.data), (self,), name="relu")

        def back():
            self.grad += (self.data > 0) * out.grad
        out._backward = back
        return out

    def sum(self):
        out = Tensor(self.data.sum(), (self,), name="sum")

        def back():
            self.grad += np.ones_like(self.data) * out.grad
        out._backward = back
        return out

    def mean(self):
        out = Tensor(self.data.mean(), (self,), name="mean")

        def back():
            self.grad += np.ones_like(self.data) * out.grad / self.data.size
        out._backward = back
        return out

    def log_softmax_nll(self, y_idx):
        """Fused loss (Chapter 52): stable forward, one-subtraction backward."""
        z = self.data
        m = z.max(axis=1, keepdims=True)
        lse = m[:, 0] + np.log(np.exp(z - m).sum(axis=1))
        loss = np.mean(lse - z[np.arange(len(z)), y_idx])
        out = Tensor(loss, (self,), name="ce")

        def back():
            e = np.exp(z - m)
            p = e / e.sum(axis=1, keepdims=True)
            p[np.arange(len(z)), y_idx] -= 1.0
            self.grad += p / len(z) * out.grad         # eq. 53.3
        out._backward = back
        return out

    # --- the reverse traversal ---------------------------------------------
    def backward(self):
        """Section 7.1: reverse topological order, ACCUMULATING gradients."""
        order, seen = [], set()

        def build(t):
            if id(t) in seen:
                return
            seen.add(id(t))
            for p in t.parents:
                build(p)
            order.append(t)

        build(self)
        self.grad = np.ones_like(self.data)
        for t in reversed(order):
            t._backward()


def _unbroadcast(g, shape):
    """Undo NumPy broadcasting by summing the axes that were expanded."""
    while g.ndim > len(shape):
        g = g.sum(axis=0)
    for i, s in enumerate(shape):
        if s == 1 and g.shape[i] != 1:
            g = g.sum(axis=i, keepdims=True)
    return g


# --- it differentiates arbitrary code, not just recognised layers -----------
print("=" * 72)
print("reverse-mode AD, verified on a graph with reuse and broadcasting")
print("=" * 72)

Xd = rng.normal(size=(6, 4))
yd = rng.integers(0, 3, size=6)
params = {
    "W1": Tensor(rng.normal(0, 0.7, (4, 5)), name="W1"),
    "b1": Tensor(np.zeros((1, 5)), name="b1"),
    "W2": Tensor(rng.normal(0, 0.6, (5, 3)), name="W2"),
    "b2": Tensor(np.zeros((1, 3)), name="b2"),
}


def model(p):
    x = Tensor(Xd)
    h = (x @ p["W1"] + p["b1"])
    # deliberately reuse h in two branches AND broadcast b1: both are the
    # cases a naive implementation gets wrong
    h = h.tanh() * h.relu()
    return (h @ p["W2"] + p["b2"]).log_softmax_nll(yd)


for t in params.values():
    t.grad = np.zeros_like(t.data)
loss = model(params)
loss.backward()
print(f"loss = {float(loss.data):.6f}\n")

# Snapshot every gradient NOW. The perturbation loop below re-runs the model,
# which rebinds every .grad — reading them lazily would compare against zeros.
snapshot = {name: t.grad.copy() for name, t in params.items()}

print(f"{'parameter':<10} {'shape':>10} {'max relative error':>21}")
worst = 0.0
for name, t in params.items():
    flat = t.data.reshape(-1)
    gflat = snapshot[name].reshape(-1)
    rels = []
    for i in range(len(flat)):
        orig = flat[i]
        flat[i] = orig + 1e-6
        for u in params.values():
            u.grad = np.zeros_like(u.data)
        lp = float(model(params).data)
        flat[i] = orig - 1e-6
        lm = float(model(params).data)
        flat[i] = orig
        num = (lp - lm) / 2e-6
        rels.append(abs(gflat[i] - num) / max(abs(gflat[i]), abs(num), 1e-8))
    r = float(np.max(rels))
    worst = max(worst, r)
    print(f"{name:<10} {str(t.data.shape):>10} {r:>21.3e}")
print(f"\nworst: {worst:.3e}  ->",
      "CORRECT" if worst < 1e-6 else "CHECK THIS")
print("\nNote what was verified. `b1` has shape (1, 5) and is broadcast over")
print("six rows, so its gradient must sum over the batch — that is what")
print("_unbroadcast does, and getting it wrong gives a gradient six times")
print("too small. And `h` feeds two branches, so its gradient accumulates.")
print("\nNeither case required a special rule. Both fall out of the two")
print("lines that every operation shares: `+=` rather than `=`, and a VJP")
print("that respects the shape it was given.")

# --- eq. 53.11: reverse vs forward mode, measured ---------------------------
print("\n" + "=" * 72)
print("why reverse mode, and not forward mode (table 53.1)")
print("=" * 72)
import time


def timed_reverse(P):
    W = Tensor(rng.normal(0, 0.3, (P, 1)))
    x = Tensor(rng.normal(size=(8, P)))
    t0 = time.perf_counter()
    out = (x @ W).tanh().sum()
    W.grad = np.zeros_like(W.data)
    out.backward()
    return time.perf_counter() - t0


def timed_forward_one(P):
    """Cost of ONE forward-mode pass (one directional derivative)."""
    W = rng.normal(0, 0.3, (P, 1))
    x = rng.normal(size=(8, P))
    v = np.zeros_like(W)
    v[0] = 1.0
    t0 = time.perf_counter()
    z = x @ W
    dz = x @ v
    _ = (1 - np.tanh(z) ** 2) * dz
    return time.perf_counter() - t0


print(f"{'parameters':>11} {'reverse: all grads':>20} "
      f"{'forward: ONE grad':>19} {'forward: all grads':>20}")
for P in (100, 1000, 10000):
    tr = min(timed_reverse(P) for _ in range(5))
    tf = min(timed_forward_one(P) for _ in range(5))
    print(f"{P:>11} {tr * 1e6:>17.1f} us {tf * 1e6:>16.1f} us "
          f"{tf * P:>17.3f} s")
print("\nThe middle column is not slow — a single forward-mode pass is")
print("cheap. The last column is the problem: forward mode needs one pass")
print("PER PARAMETER, so the total scales with the parameter count while")
print("reverse mode does not.")
print("\nThat is table 53.1 as arithmetic. For a model with 10^9 parameters")
print("the last column would be measured in years. Reverse mode is not a")
print("preference; it is the only mode in which training is possible.")
```

## 9. Practical Example

This example watches the recursion at work inside a deep network. It shows what
the gradient looks like at each layer, and what clipping, accumulation and
checkpointing actually do.

```python {tier=A name=gradients-in-a-deep-network}
"""The recursion of eq. 53.7 observed in a deep network: what the gradient
looks like at each layer, and what clipping, accumulation and checkpointing
actually do.
"""
import numpy as np

rng = np.random.default_rng(4)


class DeepNet:
    def __init__(self, depth, width, d_in=12, d_out=3, scale=None,
                 act="tanh", seed=0):
        rs = np.random.default_rng(seed)
        sizes = [d_in] + [width] * depth + [d_out]
        self.W, self.b, self.act = [], [], act
        for i in range(len(sizes) - 1):
            s = scale if scale is not None else np.sqrt(2.0 / sizes[i])
            self.W.append(rs.normal(0, s, (sizes[i], sizes[i + 1])))
            self.b.append(np.zeros(sizes[i + 1]))

    def _phi(self, z):
        return np.tanh(z) if self.act == "tanh" else np.maximum(0.0, z)

    def _dphi(self, z, h):
        return 1 - h ** 2 if self.act == "tanh" else (z > 0).astype(float)

    def forward(self, X):
        self.Z, self.H = [], [X]
        h = X
        for i, (W, b) in enumerate(zip(self.W, self.b)):
            z = h @ W + b
            self.Z.append(z)
            h = self._phi(z) if i < len(self.W) - 1 else z
            self.H.append(h)
        return h

    def backward(self, y_idx):
        B = len(y_idx)
        z = self.H[-1]
        m = z.max(axis=1, keepdims=True)
        e = np.exp(z - m)
        p = e / e.sum(axis=1, keepdims=True)
        delta = p.copy()
        delta[np.arange(B), y_idx] -= 1.0
        delta /= B
        gW, gb, prof = [None] * len(self.W), [None] * len(self.W), []
        for l in reversed(range(len(self.W))):
            gW[l] = self.H[l].T @ delta
            gb[l] = delta.sum(axis=0)
            prof.append({"layer": l,
                         "delta": float(np.sqrt(np.mean(delta ** 2))),
                         "gW": float(np.linalg.norm(gW[l])),
                         "h_in": float(np.sqrt(np.mean(self.H[l] ** 2)))})
            if l > 0:
                delta = (delta @ self.W[l].T) * self._dphi(self.Z[l - 1],
                                                           self.H[l])
        return gW, gb, list(reversed(prof))


X = rng.normal(size=(64, 12))
y = rng.integers(0, 3, size=64)

print("=" * 72)
print("the product of eq. 53.9, seen as a gradient norm per layer")
print("=" * 72)
print("A 20-layer tanh network at three initialisation scales. Three")
print("quantities per layer: the forward activation RMS, the error signal")
print("RMS of eq. 53.2, and the weight-gradient norm of eq. 53.5.\n")

picks = [0, 4, 9, 14, 19, 20]
for label, scale in (("small  (sd 0.05)", 0.05),
                     ("He     (sd sqrt(2/n))", None),
                     ("large  (sd 0.35)", 0.35)):
    net = DeepNet(20, 24, scale=scale, seed=2)
    net.forward(X)
    _, _, prof = net.backward(y)
    print(f"{label}")
    print("  " + " ".join(f"{'layer ' + str(i + 1):>11}" for i in picks))
    for key, name in (("h_in", "forward RMS"), ("delta", "delta RMS"),
                      ("gW", "|grad W|")):
        vals = " ".join(f"{prof[i][key]:>11.3e}" for i in picks)
        print(f"  {vals}   <- {name}")
    r_h = prof[0]["h_in"] / max(prof[-1]["h_in"], 1e-300)
    r_g = prof[0]["gW"] / max(prof[-1]["gW"], 1e-300)
    print(f"  layer-1 / layer-21:  forward {r_h:.3e}   "
          f"grad {r_g:.3e}\n")

print("Two distinct failures are visible here and they are worth separating,")
print("because the usual one-line account of 'vanishing gradients' runs them")
print("together.")
print("\nAt sd 0.05 the forward RMS collapses by twelve orders of magnitude")
print("across the depth, and the error signal of eq. 53.2 vanishes by")
print("twelve orders in the other direction — the textbook vanishing")
print("gradient, visible in the delta row exactly as eq. 53.9 predicts.")
print("\nBut look at the weight-gradient row: it is FLAT, at a uniformly")
print("useless 1e-13. That is worth understanding, because it is not what")
print("the delta row alone would suggest. Eq. 53.5 says the weight gradient")
print("is delta times the incoming activation, and here the two decays run")
print("in OPPOSITE directions with depth — a tiny delta meets a large")
print("activation at layer 1, and a large delta meets a tiny activation at")
print("layer 21. The product is roughly constant, and roughly zero.")
print("\nSo this network does not fail by starving its early layers")
print("relative to its late ones. It fails because every layer's gradient")
print("is negligible: a scale catastrophe rather than a tilt.")
print("\nAt sd 0.35 the profile TILTS: the gradient at layer 1 is several")
print("times the gradient at the output, so the lower layers move faster")
print("than the upper ones and the network is unbalanced rather than dead.")
print("\nThe He scale keeps both the forward RMS and the gradient profile")
print("within a small factor across twenty layers, which is exactly what")
print("Chapter 56 derives it to do.")
print("\nThe diagnostic that follows: print BOTH the forward activation")
print("scale and the per-layer gradient norm. The first tells you whether")
print("the signal survives the forward pass; the second tells you whether")
print("the gradient survives the backward one. They fail independently and")
print("the fixes are different.")

# --- gradient clipping ------------------------------------------------------
print("\n" + "=" * 72)
print("gradient clipping: what it does to the direction (section 6.6)")
print("=" * 72)


def clip_global(grads, max_norm):
    total = np.sqrt(sum(float(np.sum(g ** 2)) for g in grads))
    if total <= max_norm:
        return grads, total, 1.0
    s = max_norm / (total + 1e-12)
    return [g * s for g in grads], total, s


net = DeepNet(20, 24, scale=0.35, seed=2)
net.forward(X)
gW, _, _ = net.backward(y)
for mx in (1e9, 10.0, 1.0, 0.1):
    clipped, total, s = clip_global(gW, mx)
    flat_o = np.concatenate([g.ravel() for g in gW])
    flat_c = np.concatenate([g.ravel() for g in clipped])
    cos = float(flat_o @ flat_c / (np.linalg.norm(flat_o)
                                   * np.linalg.norm(flat_c)))
    print(f"max_norm={mx:>8.1e}  original |g|={total:>9.3f}  "
          f"scale={s:>7.4f}  cosine with original={cos:.6f}")
print("\nGlobal-norm clipping rescales every parameter by ONE shared factor,")
print("so the direction is exactly preserved — the cosine is 1 at every")
print("threshold. It is a step-size cap, not a change of direction.")
print("\nThat is what makes it safe. Per-parameter clipping, which clips each")
print("coordinate independently, does NOT preserve the direction:")
for mx in (1.0, 0.1, 0.01):
    per = [np.clip(g, -mx, mx) for g in gW]
    flat_o = np.concatenate([g.ravel() for g in gW])
    flat_p = np.concatenate([g.ravel() for g in per])
    cos = float(flat_o @ flat_p / (np.linalg.norm(flat_o)
                                   * np.linalg.norm(flat_p)))
    print(f"  per-coordinate clip at {mx:>5.2f}: "
          f"cosine with original = {cos:.6f}")
print("\n(The first per-coordinate row is a no-op: no single coordinate")
print("exceeds 1.0, so nothing is clipped and the cosine is trivially 1.")
print("The distortion appears as soon as the threshold actually binds.)")
print("\nUse global-norm clipping. The per-coordinate version is a different")
print("optimiser, not a safety net.")

# --- gradient accumulation --------------------------------------------------
print("\n" + "=" * 72)
print("gradient accumulation is exact (section 7.3)")
print("=" * 72)
Xb = rng.normal(size=(256, 12))
yb = rng.integers(0, 3, size=256)

net = DeepNet(4, 24, seed=5)
net.forward(Xb)
gfull, _, _ = net.backward(yb)

for micro in (256, 64, 32, 8):
    acc = [np.zeros_like(g) for g in gfull]
    nchunks = 256 // micro
    for c in range(nchunks):
        sl = slice(c * micro, (c + 1) * micro)
        net.forward(Xb[sl])
        gm, _, _ = net.backward(yb[sl])
        for a, g in zip(acc, gm):
            a += g / nchunks              # each micro-batch is already a mean
    err = max(float(np.max(np.abs(a - g)))
              for a, g in zip(acc, gfull))
    rel = max(float(np.max(np.abs(a - g)) / max(float(np.max(np.abs(g))), 1e-12))
              for a, g in zip(acc, gfull))
    print(f"micro-batch {micro:>4} ({nchunks:>2} chunks): "
          f"max abs diff {err:.3e}   max rel diff {rel:.3e}")
print("\nAccumulation reproduces the full-batch gradient to floating-point")
print("round-off. The residual difference is summation order (Chapter 46),")
print("not an approximation — the mathematics is identical.")
print("\nThe caveat from section 7.3 is worth repeating: this holds because")
print("everything here is a mean over independent examples. Batch")
print("normalisation is not, since its statistics are computed within a")
print("micro-batch, so accumulation does NOT reproduce a full batch there.")

# --- checkpointing ----------------------------------------------------------
print("\n" + "=" * 72)
print("gradient checkpointing: the memory/compute trade (eq. 53.17)")
print("=" * 72)


def checkpoint_cost(L, every):
    """Stored activations and forward passes for segment length `every`."""
    stored = np.ceil(L / every) + every          # checkpoints + one segment
    recompute = 1.0 + (every - 1) / every        # forwards per backward
    return stored, recompute


print(f"{'depth':>6} {'every':>7} {'stored (units)':>16} "
      f"{'vs storing all':>16} {'fwd passes':>12} {'step cost':>11}")
for L in (16, 64, 256):
    for every in (1, int(np.sqrt(L)), L):
        stored, recomp = checkpoint_cost(L, every)
        # a step is 1 forward + 2 backward-equivalent; recompute adds forwards
        step = (recomp + 2) / 3.0
        print(f"{L:>6} {every:>7} {stored:>16.0f} {stored / L:>15.2f}x "
              f"{recomp:>12.2f} {step:>10.2f}x")
print("\nThe middle row of each group is the interesting one. At segment")
print("length sqrt(L) the stored activations fall to about 2*sqrt(L)")
print("instead of L — a 64-layer network stores 16 units rather than 64,")
print("and a 256-layer one stores 32 rather than 256 — while the step costs")
print("about a third more, because the extra work is one forward pass")
print("against a step that already costs three.")
print("\nNote that BOTH extremes are bad. Checkpointing every layer stores")
print("everything and saves nothing. Checkpointing only the input stores one")
print("checkpoint and then has to hold an entire segment's activations")
print("during recomputation, which is the whole network again — so it pays")
print("the extra forward pass and saves nothing either. The saving comes")
print("from the interior of the range, and sqrt(L) is where the sum of the")
print("two terms is minimised.")
print("\nThat is eq. 53.17. Trading a third of the time for a square-root")
print("reduction in activation memory is why long-context models fit at")
print("all, and it is a decision you make per model rather than once.")

# --- the 3x rule, measured --------------------------------------------------
print("\n" + "=" * 72)
print("a training step costs about three forward passes (eq. 53.14)")
print("=" * 72)
import time

Xt = rng.normal(size=(512, 12))
yt = rng.integers(0, 3, size=512)


def timeit(fn, reps=10):
    fn()
    t0 = time.perf_counter()
    for _ in range(reps):
        fn()
    return (time.perf_counter() - t0) / reps


print(f"{'network':<22} {'fwd':>8} {'step':>8} {'ratio':>7}   "
      f"{'matmul fwd':>11} {'matmul step':>12} {'ratio':>7}")
for depth, width in ((8, 256), (16, 512)):
    net = DeepNet(depth, width, seed=7)
    tf = timeit(lambda: net.forward(Xt))
    ts = timeit(lambda: (net.forward(Xt), net.backward(yt)))

    # the same FLOPs with the elementwise work removed: forward is one matmul
    # per layer, a step is three (eq. 53.12 adds two)
    Ws = [W for W in net.W]
    H0 = [np.zeros((len(Xt), W.shape[0])) for W in Ws]
    D0 = [np.zeros((len(Xt), W.shape[1])) for W in Ws]

    def mm_fwd():
        for W, h in zip(Ws, H0):
            h @ W

    def mm_step():
        for W, h, d in zip(Ws, H0, D0):
            h @ W
            d @ W.T
            h.T @ d

    tmf = timeit(mm_fwd)
    tms = timeit(mm_step)
    print(f"depth {depth:>2} width {width:>4}     {tf * 1e3:>7.2f}ms "
          f"{ts * 1e3:>7.2f}ms {ts / tf:>6.2f}x   {tmf * 1e3:>10.2f}ms "
          f"{tms * 1e3:>11.2f}ms {tms / tmf:>6.2f}x")

print("\nThe last column is eq. 53.14: strip everything but the matrix")
print("products and a step costs almost exactly three forward passes, which")
print("is what the FLOP count predicts.")
print("\nThe measured ratio for the FULL step is well below three, and the")
print("reason is worth understanding rather than explaining away. The 3x")
print("rule counts matmuls. This forward pass also does a tanh, a bias add")
print("and a list append per layer, and the backward pass does not double")
print("those. If the forward pass costs M of matmul plus E of everything")
print("else, the step costs 3M + E, so the ratio is (3M+E)/(M+E) — which is")
print("3 only when E is negligible and falls toward 1 as E grows.")
print("\nOn a small CPU network E is a large fraction, so the measured")
print("ratio lands near 2. On an accelerator running a large model the")
print("matmuls dominate and fusion removes most of E, so the same")
print("measurement gives close to 3. The rule is right about the")
print("arithmetic and it is a statement about the compute-bound regime,")
print("which is worth remembering before quoting it at a profile that is")
print("not in that regime.")
```

## 10. Production Considerations

**Gradient-check any hand-written backward pass.** The measured check confirmed
correctness to $10^{-10}$ in seconds. There is no excuse for shipping a custom
gradient you have not checked. Custom operations are exactly where gradients
go wrong.

**Log the gradient norm of each layer.** The measured table pins a training
failure to a specific depth straight away. This costs one number per layer per
step. It is the most valuable diagnostic in deep learning.

**Use global-norm clipping, not per-coordinate clipping.** *Global-norm
clipping* shrinks the whole gradient vector if its total size is too big.
*Per-coordinate clipping* caps each entry separately. Measured: global-norm
clipping keeps the gradient's direction exactly (cosine 1.0 at every
threshold). Per-coordinate clipping does not. Clip by global norm. Log how
often clipping happens. Treat a rising clip rate as a warning sign, not as a
problem you have solved.

**Gradient accumulation is exact, with one exception.** Measured to within
floating-point round-off. Batch normalisation is the exception. It is common
enough that you should check for it.

**Budget memory as parameters + gradients + optimiser state + activations.**
With Adam, a model needs roughly $4\times$ its parameter memory before storing
a single activation.

**Checkpoint when activations take most of the memory.** Measured trade: about
a third more compute for a square-root cut in stored activations.

**Watch for `nan` spreading.** One `inf` (infinity) in the backward pass
poisons every parameter it reaches. Check for non-finite gradients before the
optimiser step. If you find any, skip the step rather than corrupt the weights.

## 11. Common Mistakes

**Assigning instead of accumulating.** Measured: the wrong gradient had a
cosine similarity close to 1 with the right one. (Cosine similarity measures
how closely two vectors point the same way; 1 means the same direction.) So the
model still trains, but worse, and the symptom looks like a bad learning rate.

**Forgetting to zero gradients between steps.** Frameworks accumulate by
default. If you forget to reset them, they silently add up the gradients of
every step so far. The loss curve becomes erratic in a way that looks like
instability.

**Using $\mat{W}$ instead of $\mat{W}\T$ in the recursion.** You get a shape
error when widths differ, and a silently wrong gradient when they do not.

**Applying the mean reduction twice.** Once in the loss and once in the
gradient. That is an error by a factor of $B$, and it looks like a learning-rate
problem.

**Gradient checking a ReLU network and deciding the gradient is broken.**
Measured: a correct implementation gives a large relative error at the kink.

**Gradient checking in float32.** {{eq:optimal-epsilon}} says the roundoff
floor swamps the signal.

**Comparing absolute rather than relative gradient error.** An absolute error of
$10^{-4}$ is fine for a gradient of size 10. It is a disaster for a gradient of
size $10^{-6}$.

**Detaching a tensor by accident.** Some operations take a value out of the
graph, such as converting it to a NumPy array, or writing in place on a leaf
tensor. Then every earlier part of the graph silently gets a zero gradient.

## 12. Failure Modes

**Vanishing gradients.** Measured: with a small initialisation, the error signal
fell by twelve orders of magnitude (a factor of a million million) from the
output down to the first layer. In the usual, tilted case, the network trains
its top layers and freezes the rest. It then behaves like a shallower model, and
the loss levels off above what the architecture should reach. In the measured
case the forward signal collapsed too. So the weight gradients were negligible
everywhere, and nothing trained at all. It is the same root cause with a
different symptom.

**Exploding gradients.** The same product, with $\gamma\sigma > 1$. The symptom
is a loss that spikes to `inf` or `nan` within a few steps. This is cheaper to
fix than vanishing, because clipping caps it, while nothing recovers a gradient
multiplied by $10^{-12}$.

**`nan` from the loss, not the gradient.** This is almost always an unfused
softmax ({{ch:dl-losses}}) or a `log` of zero. To tell the two apart, check
whether the forward loss is already non-finite.

**Silent gradient corruption from a wrong custom backward.** There is no error
message, just slower or worse training. Only gradient checking finds it.

**Memory growing every iteration.** If you keep a reference to a loss tensor,
its whole tape stays alive ({{ch:dl-forward}}). The memory then grows steadily
until the job crashes.

**Dead paths.** Sometimes a branch of the graph gets zero gradient, because of a
saturated activation or a hard mask. It does not train at all. The only symptom
is parameters that never change. Logging how much each parameter changes per
update catches it.

## 13. Alternatives

**Numerical differentiation.** It needs one or two forward passes per
parameter. That is far too slow to train with. But it is the right tool for
*checking* an implementation, as {{sec:8-implementation}} does throughout.

**Forward-mode AD.** Measured: each pass is cheap, but you need one pass per
parameter, so the total cost grows with the number of parameters. It is the
right choice for Jacobian-vector products and directional derivatives (the
slope in one chosen direction). It is the wrong choice for a loss.

**Symbolic differentiation.** It produces an explicit formula for the
derivative. That formula can grow exponentially as you stack more functions
inside each other.

**Feedback alignment** replaces $\mat{W}\T$ in the recursion with a fixed
random matrix, and the network still trains. That is a genuinely surprising
result. It suggests that exact gradients are not strictly necessary. It does not
match backprop's accuracy at large scale. {{maturity:EMERGING}}

**Zeroth-order and evolutionary methods** need no gradients at all. They scale
badly as the number of parameters grows. They are useful when the objective is
not differentiable. They cannot compete for supervised learning.

**Local learning rules** include greedy layer-by-layer training, target
propagation and predictive coding. Each layer learns from local information
only. This avoids the backward pass's need for information from the whole
network. That matters for how a brain might learn, and for hardware that cannot
pass messages across the whole chip. {{maturity:RESEARCH FRONTIER}}

## 14. Evaluation

**Gradient-check every custom backward.** Aim for a relative error below
$10^{-7}$ in float64.

**Overfit ten examples.** A network should be able to drive the loss on ten
examples to near zero. If it cannot, either the gradient is wrong or the
architecture cannot represent the target. This test takes seconds. It is the
fastest way to tell a training bug from a modelling problem.

**Check the loss at initialisation** against $\log C$ ({{ch:dl-losses}}).

**Plot the gradient norm of each layer**, at initialisation and after some
training. If the ratio between layers spans orders of magnitude, that is your
finding.

**Log the fraction of steps where clipping kicks in.** If it is rising,
something is making training unstable.

**Track the update-to-weight ratio** $\|\eta\vec{g}\|/\|\vecgreek{\theta}\|$ for
each layer. That is the size of one update compared with the size of the
weights. Around $10^{-3}$, a thousandth, is healthy. Orders of magnitude away in
either direction is a problem. This is more informative than the gradient norm
alone, because it does not depend on the scale of the weights.

## 15. Advanced Concepts

**Higher-order derivatives.** If you differentiate the backward pass, you get
second derivatives. A Hessian-vector product costs about one extra backward
pass. It never builds the full $P \times P$ Hessian (the table of all second
derivatives). That is what makes second-order methods even thinkable
({{ch:dl-optimizers}}).

**Checkpointing beyond $\sqrt{L}$.** The best checkpointing plan for a given
memory budget is itself a dynamic program. Frameworks that solve it beat the
simple, evenly spaced $\sqrt{L}$ rule measured here.

**Reversible architectures.** If you can rebuild a layer's input from its
output, you do not need to store any activations. That gives $O(1)$ activation
memory, whatever the depth. But this puts a real limit on the architecture. That
is why the idea is elegant but not widely used.

**Straight-through estimators.** Some operations are not differentiable, such as
quantisation (rounding to a few levels) or hard thresholding. For these, you
pass the gradient straight through as if the operation did nothing. This is not
the true gradient of anything. Yet it works well enough to train quantised
networks ({{part:15}}). It is {{maturity:ESTABLISHED}} in practice and poorly
understood in theory.

**Implicit differentiation.** Some layers are defined as the solution of an
equation, not by a step-by-step computation. For these, the gradient comes from
the implicit function theorem. It costs $O(1)$ memory, however many iterations
the solver took.

**Differentiating through randomness.** The reparameterisation trick
({{ch:dl-autoencoders}}) moves the random sampling outside the path you
differentiate. Score-function estimators do not, and their estimates are far
noisier (they have much higher variance).

## 16. Connection to Previous Chapters

{{ch:dl-forward}} built the graph and stored the activations. This chapter is
the reason it did. The tape from {{sec:7-internal-mechanics}} of that chapter is
walked backwards here. The storage table in that chapter is exactly the set of
values {{eq:backprop-recursion}} needs.

{{ch:dl-losses}} supplied {{eq:softmax-ce-gradient}}, the starting point of the
backward pass. {{ch:dl-activations}} supplied $\phi'$. Its argument about
saturation now has a location: the $\odot\,\phi'$ in
{{eq:backprop-recursion}}, at every layer.

{{ch:math-derivatives}} supplied the chain rule, and {{ch:math-matrices}} the
Jacobian. {{ch:ml-linear-regression}}'s gradient descent is what uses the
output. {{ch:mle-reproducibility}} explains why accumulation matches to within
round-off rather than exactly.

Looking forward: {{ch:dl-optimizers}} uses these gradients.
{{ch:dl-initialization}} chooses $\sigma$ so that the product in
{{eq:gradient-norm-bound}} stays near 1. {{ch:dl-normalization}} changes how
well-behaved the product is directly. {{ch:dl-rnns}} applies the same recursion
through time. There the same matrix appears again and again, and the product
becomes a matrix power. {{ch:tf-architectures}}'s residual connections add an
identity path, so that one term of the product is exactly 1. That is the
cleanest possible answer to {{eq:unrolled-backprop}}.

## 17. Exercises

**Beginner**

1. What does $\vecgreek{\delta}^{(l)}$ represent?
2. Why does the recursion use $\mat{W}\T$ rather than $\mat{W}$?
3. Why does a training step cost about three times a forward pass?
4. What must the forward pass store, and why?
5. Why must you accumulate gradients rather than assign them?

**Intermediate**

6. Derive {{eq:bp-weight}} from {{eq:multivariate-chain}}.
7. Take a 3-layer network with widths 10, 20, 5. Count the FLOPs (floating-point
   operations) of a forward pass, and of a full step at batch 32.
8. Use {{eq:gradient-norm-bound}} to find the depth at which the gradient falls
   below $10^{-8}$ when $\gamma\sigma = 0.8$.
9. Explain why a gradient check on ReLU can fail on a correct implementation.
10. Derive the VJP for $\vec{y} = \vec{x}/\|\vec{x}\|$.
11. Why is global-norm clipping better than per-coordinate clipping?

**Advanced**

12. Derive the softmax VJP in {{tbl:vjp-rules}}. Show that it costs $O(C)$.
13. Derive {{eq:optimal-epsilon}} by balancing truncation error against
    roundoff error.
14. Show that gradient accumulation over $k$ micro-batches is exact for any
    loss that is a mean over examples. Then construct a loss where it is not.
15. Work out the memory and compute of checkpointing with segment length $s$.
    Find the $s$ that minimises the memory.
16. Explain how you can compute a Hessian-vector product with one extra
    backward pass.

**Implementation**

17. Extend the autodiff class with `exp`, `log`, division and a `reshape`.
    Gradient-check each one.
18. Implement gradient checkpointing for the dense network. Check that it gives
    identical gradients.
19. Implement logging of each layer's gradient norm. Reproduce the measured
    table for a depth of your choice.
20. Implement a Hessian-vector product by differentiating the inner product of
    the gradient with a vector.

**Reasoning**

21. Training loss goes to `nan` at step 40. Give a step-by-step diagnostic
    procedure, in order.
22. A 50-layer network's loss stops improving straight away. What do you
    measure first, and what would each result tell you?

## 18. Interview Questions

**"Derive backpropagation."** — Use the chain rule, define
$\vecgreek{\delta}$, and get the four equations. Being able to do this without
notes is a real sign of understanding.

**"Why is backprop efficient?"** — It reuses the shared work of passing the
gradient through the upper layers. It is dynamic programming on the graph. The
cost argument is about *shared subpaths*, not about calculus.

**"Why reverse mode and not forward mode?"** — One output, many inputs. Give
the cost of each.

**"What does a training step cost relative to inference?"** — About three
times, because there are two backward matmuls for each forward one.

**"How would you check a custom gradient?"** — Central differences, relative
error, $\epsilon \approx 10^{-5}$, float64, and the warning about ReLU.

**"Your deep network will not train. What do you check?"** — The loss at
initialisation against $\log C$. Then overfit ten examples. Then the gradient
norm of each layer. Do them in that order, because each is cheap and each rules
out a whole class of causes.

**"What is gradient checkpointing and when would you use it?"** — It trades
compute for memory. Give the numbers. Use it when activations take most of the
memory.

**"Why do gradients vanish?"** — {{eq:unrolled-backprop}} is a product of $L$
matrices. Say why vanishing is harder to fix than exploding.

## 19. Research Questions

**Do you need exact gradients?** Feedback alignment trains with a random
backward matrix. Straight-through estimators train through operations that are
not differentiable. Both work better than they should. The theory does not
explain how much approximation is acceptable. {{maturity:RESEARCH FRONTIER}}

**How does the brain solve credit assignment?** Backpropagation needs
symmetric weights (the same weights used forwards and backwards) and a separate
backward phase. Neither looks biological. Several local alternatives exist, and
none matches backprop at scale. {{maturity:RESEARCH FRONTIER}}

**Can activation memory be eliminated rather than traded away?** Reversible
architectures achieve $O(1)$ memory in depth, at a cost to the architecture.
Whether that cost is unavoidable is an open question. {{maturity:EMERGING}}

**Do gradient statistics predict in advance whether a network will train?**
Several measures taken at initialisation correlate with final performance.
None is reliable enough to replace actually running the training.
{{maturity:EMERGING}}

## 20. Chapter Summary

Backpropagation is the multivariate chain rule, applied in reverse order
through the graph (from the loss back to the inputs). It boils down to four
equations. There is the output error
$\vecgreek{\delta}^{(L)} = \hat{\vec{p}} - \vec{y}$. There is the recursion
$\vecgreek{\delta}^{(l)} = (\mat{W}^{(l+1)\top}\vecgreek{\delta}^{(l+1)}) \odot
\phi'(\vec{z}^{(l)})$. And there are the two parameter gradients. All four were
derived here, and all four were checked against central differences to a
relative error of around $10^{-10}$.

Its efficiency comes from a dynamic-programming argument, not a calculus one.
Every path from a parameter to the loss runs through the layers above it. So
passing the gradient through those layers once serves every parameter below.
Numerical differentiation redoes that shared work for each parameter.
Forward-mode AD needs one pass per input. The measurement makes the difference
concrete. A single forward-mode pass is cheap. Needing one for every parameter
is what rules it out.

The cost structure follows from the recursion. Two backward matmuls for each
forward one gives the three-times rule, and measurement confirmed it
approximately. The forward pass must store activations. So training needs more
memory than inference, by an amount that grows with the batch size.
Checkpointing trades about a third more compute for a square-root cut in that
storage.

{{eq:unrolled-backprop}} is a product of $L$ matrices. That single fact is the
central problem of this part of the book. The code measured a 20-layer network
with a small initialisation. The forward activation scale and the error signal
each moved by twelve orders of magnitude, in opposite directions. Their product
is the weight gradient of {{eq:bp-weight}}. So it was *flat* across layers and
negligible everywhere, rather than tilted. The usual account of vanishing
gradients skips over this distinction, and it changes the diagnosis. This
network is not starving its early layers compared with its late ones. It is
computing with almost nothing, everywhere. A well-chosen scale kept the forward
RMS (root-mean-square size) and the gradient profile within a small factor
across all twenty layers. Log both quantities, because they fail independently
and the fixes differ.

Two implementation details carry real weight, and both were measured. First,
you must *accumulate* gradients, never assign them. The version that dropped
one branch of a node with two consumers gave a gradient with cosine similarity
close to 1 against the correct one. So the model still trains, but worse, in a
way that looks like a learning-rate problem. Second, global-norm clipping keeps
the gradient direction exactly, while per-coordinate clipping does not. The
first is a cap on step size. The second is effectively a different optimiser.

Gradient checking is the tool that makes all of this checkable. Use central
differences, relative error, $\epsilon \approx 10^{-5}$ in float64. The
measured V-shaped error curve confirms the balance in {{eq:optimal-epsilon}}
between truncation and roundoff. The one trap is ReLU. A correct implementation
gives a large relative error at the kink, because the numerical estimate
averages two one-sided slopes and the analytic value does not.

## 21. Further Reading

{{cite:rumelhart1986}} is the paper to read, and it is short. Its derivation is
the four equations of {{sec:5-formal-explanation}} in slightly different
notation. Read today, what stands out is how much of the paper argues that
internal representations *can* be learned at all. In 1986 the open question
was not whether it was efficient, but whether it was possible.

{{cite:baydin2018}} is the best survey of automatic differentiation for a
machine learning reader. It is the reference for how AD differs from both
symbolic and numerical differentiation, which is muddled almost everywhere
else. It also covers forward mode properly instead of dismissing it.

{{cite:pascanu2013}} analyses the exploding and vanishing gradient problem for
recurrent networks, where the product in {{eq:unrolled-backprop}} becomes a
matrix power. The argument for gradient clipping comes from here. Read it before
{{ch:dl-rnns}}.

{{cite:goodfellow2016}} chapter 6.5 covers backpropagation for general
computational graphs, with more attention to them than the layer-by-layer
treatment here. It is worth reading once the four equations feel solid.

**Where to go next:** {{ch:dl-optimizers}} takes these gradients and decides
what to do with them. {{ch:dl-initialization}} and {{ch:dl-normalization}} both
exist to control the product in {{eq:unrolled-backprop}}. After this chapter,
both will read as obvious consequences rather than as separate tricks.
