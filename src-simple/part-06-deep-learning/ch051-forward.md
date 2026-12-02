---
id: dl-forward
number: 51
part: VI
tier: full
status: reviewed
requires: [dl-neural-networks, dl-activations, py-numpy, math-matrices]
provides: [computational-graph, forward-pass, epoch, mini-batch, tensor-shapes,
           broadcasting-dl, static-vs-dynamic-graph]
citations: [rumelhart1986, pedregosa2011]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Draw a network as a *computational graph* — a map of every calculation and
   the order they depend on each other — and explain why this view is the one
   that matters.
2. Write a forward pass for a whole batch of examples as matrix maths, and get
   every shape right.
3. Explain what the forward pass must keep in memory, and why.
4. Tell a *static* graph (built once, run many times) from a *dynamic* one
   (built fresh as the code runs), and say what each costs you.
5. Count the FLOPs (the arithmetic operations) and the memory of a forward pass.
6. Explain why batching is what makes networks fast, and what limits how big a
   batch can be.
7. Fix a shape error by reasoning about the graph, not by guessing.

## 2. Why This Matters

**The computational graph is the data structure that makes automatic
differentiation possible.** *Automatic differentiation* (or *autodiff*) means
the computer works out the gradients for you. {{ch:dl-backprop}} derives
backpropagation as a walk through this graph in reverse. Before you can
describe that walk, the graph has to exist as a real object in the computer,
not just as a picture in your head. Building it is what this whole chapter is
about.

**Almost all deep learning bugs are shape bugs.** They are not mistakes in the
big idea. They are small slips: a matrix flipped the wrong way (transposed), a
batch dimension in the wrong place, or a *broadcast* — NumPy's habit of
stretching a small array to fit a big one — that quietly did something you did
not mean. A clear habit for reasoning about shapes is worth more, hour for
hour, than almost any other skill in this book. {{sec:11-common-mistakes}}
lists the ones that fail *silently*, with no error message.

**Batching is why any of this is fast.** In your head, a network handles one
example at a time. On the hardware, it handles them in groups called batches.
The difference in *throughput* — how many examples you get through per second
— is two orders of magnitude. In plain words: about a hundred times faster.
The real reason is *arithmetic intensity* (explained below), not simply "doing
things in parallel". Once you understand that, you can predict whether a
change will help.

## 3. Prerequisites

{{ch:dl-neural-networks}} for the layer and {{eq:mlp-forward}}.
{{ch:dl-activations}} for the elementwise functions the graph contains
(functions applied to each number on its own, like ReLU).
{{ch:py-numpy}} for arrays, strides and broadcasting — the mechanics work in
exactly the same way here. {{ch:math-matrices}} for shapes and matrix products.

## 4. Intuitive Explanation

### 4.1 A network is a graph of operations

Forget about layers for a moment. What a framework (such as PyTorch or JAX)
actually sees is a *directed acyclic graph*, or DAG. "Directed" means every
link has an arrow, from input to result. "Acyclic" means you can never follow
the arrows round in a loop. Here the boxes hold *tensors* (arrays of numbers
of any number of dimensions) and the arrows are *operations* (matmul, add,
ReLU and so on):

```text
    x ──▶[matmul W₁]──▶ z₁ ──▶[+ b₁]──▶ a₁ ──▶[relu]──▶ h₁ ──┐
                                                              │
                        ┌─────────────────────────────────────┘
                        ▼
                   [matmul W₂]──▶ z₂ ──▶[+ b₂]──▶ ŷ ──▶[loss]──▶ L
                                                          ▲
                                                          y
```

If you take this picture seriously, two things follow.

**"Layer" is a convenience, not a basic building block.** A dense layer is
just a *matmul* (matrix multiplication) followed by an add. The graph does not
know about layers. Neither does the algorithm that computes gradients. That is
why frameworks can differentiate any code you write, not only layer types they
already recognise.

**The graph is what gets differentiated.** {{ch:dl-backprop}} walks it
backwards. Every design choice in this chapter — what to keep, when to build
the graph, how to batch — is really a choice about that backward walk.

### 4.2 The forward pass has a side effect

Running the graph gives you the output. It also produces something less
obvious and more expensive: **the in-between values that the backward pass
will need later.**

```text
   inference:  x ──▶ ... ──▶ ŷ           discard everything as you go
   training:   x ──▶ ... ──▶ ŷ           KEEP h₁, a₁, z₁, ... for later
```

*Inference* means using a finished model to make predictions. *Training*
means adjusting the model so it improves. During training you must keep those
in-between values. That is why training a model needs several times the memory
of serving it to users. This is a fact about the algorithm itself, not about
any one framework. {{sec:7-internal-mechanics}} puts numbers on it, and
{{ch:dl-backprop}} explains exactly which values are needed.

### 4.3 Batching, and why it is not just parallelism

The simple reason to batch is "do many examples at once". The real reason is
**arithmetic intensity**: how much arithmetic you do for each number you move
from memory.

```text
   one example :  matmul (1, n) x (n, m)
                  work = 2nm      data = n + nm + m  ≈ nm
                  intensity ≈ 2 operations per element loaded

   B examples  :  matmul (B, n) x (n, m)
                  work = 2Bnm     data = Bn + nm + Bm
                  intensity ≈ 2B operations per element loaded  (for large nm)
```

The weight matrix is loaded **once** and then used for all $B$ examples.
Modern *accelerators* (chips built for this work, such as GPUs) can do
hundreds of arithmetic operations in the time it takes to fetch one number
from memory. So an intensity of 2 leaves the chip almost entirely idle,
waiting for data. An intensity of 200 keeps it busy.

Think of a chef who can chop a hundred onions a minute, but whose assistant
brings one onion at a time from the cellar. The chef spends most of the time
waiting. Batching is like bringing up a whole sack at once.

That is why a batch size of 1 is terribly slow, while a batch size of 256 is
not 256 times slower than a batch size of 1. {{sec:9-practical-example}}
measures the curve. It has a *knee* — it drops steeply and then flattens out
— rather than a steady slope.

### 4.4 Static and dynamic graphs

There are two ways to get the graph. The difference between them has shaped
every framework.

**Define-and-run (static).** You build the graph once, as a data structure,
and then run it many times. This lets the framework optimise the whole graph
at once. For example, it can do *operator fusion* (merging several steps into
one), memory reuse, and *constant folding* (working out fixed parts ahead of
time). The downside is that control flow becomes awkward. An `if` that depends
on a tensor's value is something a fixed graph cannot express.

**Define-by-run (dynamic).** You build the graph while the code runs, by
recording each operation on a *tape* (a running list). Normal Python control
flow works, and debugging works. But the graph is rebuilt on every iteration.
That adds overhead, and you lose the whole-graph optimisation.

The 2026 position is that this is no longer a choice between frameworks. It is
a mode inside one framework. You write your code dynamically, then *compile*
the *hot path* (the part that runs most often) into a static graph to run it.
Things have been moving this way since roughly 2019, and it is now the default
in the major frameworks.

## 5. Formal Explanation

### 5.1 The graph

A computational graph is a DAG $G = (V, E)$: a set of nodes and a set of
arrows between them. Each node $v$ holds a tensor value. Each node that is
not an input has an operation $f_v$ and an ordered list of *parents* — the
nodes it takes its inputs from:

$$
v = f_v\big(u_1, u_2, \dots, u_{k}\big), \qquad (u_i, v) \in E
$$ (eq:graph-node)

In plain words: a node's value is its operation applied to its parents'
values.

The forward pass works out the nodes in **topological order**. That just means
every node's parents are computed before the node itself — like getting
dressed, where socks must come before shoes. Because the graph has no loops,
such an order always exists. And because it is only a *partial* order (some
nodes do not depend on each other), there are many valid orders. Schedulers
use that freedom to save memory and to run things in parallel.

Three properties matter for what follows.

**Acyclicity** (having no loops) is what makes a topological order exist. It
is also what the reverse walk in {{ch:dl-backprop}} needs. Recurrent networks
look as if they contain loops, but they do not: {{ch:dl-rnns}} *unrolls* them
over time into a graph without loops.

**Nodes may have several consumers.** A *consumer* is a node that uses another
node's value. If a tensor is used twice, it is the parent of two nodes. Then
the gradient contributions from both must be *added together*. This is the
multivariate chain rule. Forgetting it is the cause of a great many bugs in
hand-written autodiff.

**Operations are the basic building block, not layers.** The set of
operations a framework can differentiate decides what it can train.

### 5.2 The batched forward pass

Take a dense layer. Its input is $\mat{H} \in \R^{B \times n_{\text{in}}}$,
meaning a grid of numbers with one row per example in the batch and
one column per input feature. Its weights are
$\mat{W} \in \R^{n_{\text{out}} \times n_{\text{in}}}$. Then:

$$
\mat{Z} = \mat{H}\mat{W}\T + \vec{1}_B\vec{b}\T, \qquad
\mat{H}' = \phi(\mat{Z})
$$ (eq:batched-layer)

with $\mat{Z}, \mat{H}' \in \R^{B \times n_{\text{out}}}$. In plain words: you
multiply the inputs by the weights, add the bias, and apply the activation
function to every number.

The bias term is written as an explicit *outer product* (a column of ones
times the bias row) so that the shapes are honest. In code, it is just a
broadcast: the bias is copied onto every row. **The batch dimension comes
first by convention** in most frameworks. Follow that convention every time,
without thinking about it, because half of all shape bugs come from
disagreeing about where the batch dimension is.

> IMPORTANT: Here is the shape rule that clears up most confusion. Read a
> matmul as using up the *last* axis of the left array against the *first*
> axis of the right array. All the other axes are left untouched. Seen this
> way, a batch dimension is nothing special — it is just an axis that nothing
> used up. The same rule then covers sequences $(B, T, d)$ (batch, time steps,
> features) and images $(B, C, H, W)$ (batch, colour channels, height, width)
> with no new rule needed.

### 5.3 What must be stored

For each operation, the backward pass needs whatever its *local derivative*
(the slope of that one operation) depends on:

{#tbl:forward-storage caption="What the forward pass must retain for each operation. The third column is what actually drives training memory, and it is why activation memory scales with batch size while parameters do not."}

| Operation | Backward needs | Stored size |
|---|---|---|
| $\mat{Z} = \mat{H}\mat{W}\T$ | $\mat{H}$ and $\mat{W}$ | $B n_{\text{in}}$ (activation) |
| bias add | nothing | 0 |
| ReLU | sign of input, or the output | $B n_{\text{out}}$ (or 1 bit each) |
| sigmoid, tanh | the *output* | $B n_{\text{out}}$ |
| GELU, SiLU | the *input* | $B n_{\text{out}}$ |
| softmax + CE | the probabilities and labels | $B C$ |

You keep the *parameters* (weights and biases) in memory anyway. The
*activations* — the in-between outputs of each layer — are extra. They grow
with $B$, and they are usually the bigger number. {{sec:7-internal-mechanics}}
works out the total.

### 5.4 Epochs, steps and batches

There are three units here, and people often mix them up:

- A **step** (or iteration) is one update of the parameters. It is one forward
  pass, one backward pass and one optimiser step.
- A **mini-batch** is the group of examples used in one step.
- An **epoch** is $\lceil N/B \rceil$ steps: one full pass over the data. (The
  brackets mean "round up", so a part-filled last batch still counts.)

> WARNING: **The epoch is a poor unit for comparing training runs.** Two runs
> with different batch sizes see the same data in each epoch. But they make
> different numbers of *updates*, and updates are what change the model.
> Comparing "10 epochs at batch 32" with "10 epochs at batch 512" compares 16×
> different amounts of optimisation — the first run makes sixteen updates for
> every one the second makes. Report steps, or tokens, or examples seen
> instead. Note also that work on large models has dropped the epoch
> completely, because such models see most of their data only once.

### 5.5 Inference is a different computation

Inference is not just training with the backward pass removed. There are four
differences.

**No activation storage.** This is the memory difference described above.

**Some layers behave differently.** *Dropout* (randomly switching off some
activations during training) is turned off. *Batch normalisation* uses running
averages saved during training instead of the current batch's statistics
({{ch:dl-normalization}}). Frameworks handle this with a train/eval mode
switch. Forgetting to set it is one of the most common bugs in deep learning
systems used in the real world.

**Batching works out differently.** When serving users, a batch often holds
just one request. That is exactly the low-arithmetic-intensity situation from
{{sec:4-intuitive-explanation}}. It is why inference servers group together
requests from different users.

**Rougher numbers are acceptable.** Inference copes with far more
*quantisation* (storing numbers with fewer bits) than training does, because
there is no gradient to spoil ({{part:15}}).

## 6. Mathematical Foundation

### 6.1 Why topological order is necessary and sufficient

**Sufficient (it is enough).** Suppose you compute the nodes in an order where
every node comes after its parents. Then, when you apply $f_v$, its inputs are
already there. That is guaranteed by how you chose the order.

**Necessary (you cannot do without it).** Suppose you compute $v$ before one of
its parents, $u$. Then the value of $u$ does not exist yet at that moment. No
amount of cleverness can get it back — there is nothing there to get.

**Existence (such an order is always possible).** A finite DAG always has a
topological order. You can prove it by induction. A finite DAG has at least
one node with no incoming arrows. (If it did not, you could keep following
arrows backwards forever from any node. Since there are only finitely many
nodes, you would eventually visit one twice, and that would be a loop.) Take
that node out, put it first, and repeat with what is left.

The reverse pass of {{ch:dl-backprop}} needs the *reverse* topological order.
That exists for the same reason, applied to the graph with every arrow
flipped. This mirror image — forward in topological order, backward in reverse
— is the entire structure of automatic differentiation. Everything else is
bookkeeping.

### 6.2 FLOPs of a forward pass

A FLOP is one *floating-point operation*: one addition or multiplication of
decimal numbers. A matrix product $(B \times n) \times (n \times m)$ does
$Bnm$ *multiply-accumulates* (a multiply followed by an add). By convention
these are counted as $2Bnm$ floating-point operations. Adding this up over a
whole network gives:

$$
F_{\text{fwd}} = 2B\sum_{l=1}^{L} n_{l}n_{l-1}
 \;+\; \underbrace{O\Big(B\sum_l n_l\Big)}_{\text{bias, activation}}
$$ (eq:forward-flops)

In plain words: for every layer, multiply its input width by its output width,
add those up, and multiply by twice the batch size. The second term covers the
bias adds and activations.

The second term is smaller by a factor of the layer width. So FLOP counts
usually ignore it. But that means reported FLOP figures understate the *time*
spent on elementwise operations. Those operations are *bandwidth-bound*: they
are limited by how fast data moves, not by how fast the chip does sums.
**FLOP counts predict the time of compute-bound work, and mislead you about
memory-bound work.** Knowing which of the two situations you are in is the
point of the next section.

### 6.3 Arithmetic intensity and the roofline

Take an operation that does $W$ arithmetic operations while moving $Q$ bytes.
Its **arithmetic intensity** is $I = W/Q$: operations per byte. Now take a
machine whose peak speed is $\pi$ operations per second and whose *bandwidth*
(how fast it moves data) is $\beta$ bytes per second. The best it can manage is

$$
\text{throughput} = \min(\pi,\; I\beta)
$$ (eq:roofline)

This is called the *roofline model*. It says you are held back by whichever
limit you hit first: the chip's arithmetic speed, or how fast data arrives
times how much work you do with each byte.

So an operation is *memory-bound* when $I < \pi/\beta$, and *compute-bound*
otherwise. The ratio $\pi/\beta$ is the machine's **ridge point**. For today's
accelerators in single precision it is of order 100 or more — that is, about
100 operations for each byte moved before the chip stops waiting. It is
higher still at reduced precision.

Apply this to a dense layer at batch $B$, using 4 bytes for each number:

$$
I = \frac{2Bnm}{4(Bn + nm + Bm)}
$$ (eq:layer-intensity)

For $B = 1$ and large $n, m$, the $nm$ term (the weights) dominates the bottom
of the fraction, and $I \approx 1/2$. That is two hundred times below the ridge
point. So the machine runs at under one per cent of its peak speed. For
$B \gg 1$ (a batch much bigger than one), the $Bn$ and $Bm$ terms dominate and
$I \to \frac{2nm}{4(n+m)}$. For $n = m = 1024$ that is about 256 — comfortably
compute-bound.

**That is the whole argument for batching.** It also explains the shape of the
measured curve in {{sec:9-practical-example}}. Throughput rises steeply with
batch size until the ridge point is crossed, and then it flattens. Past that
point the machine is limited by arithmetic and is no longer waiting for
memory.

### 6.4 Activation memory

Add up the "Stored size" column of {{tbl:forward-storage}}. A network that
stores one activation tensor per layer needs

$$
M_{\text{act}} = B\sum_{l=1}^{L} n_l \cdot s
$$ (eq:activation-memory)

bytes, where each number takes $s$ bytes. Compare the parameters, $M_{\text{par}} = s\sum_l
n_l n_{l-1}$.

The ratio between the two tells you a lot:

$$
\frac{M_{\text{act}}}{M_{\text{par}}}
 = \frac{B\sum_l n_l}{\sum_l n_l n_{l-1}}
 \approx \frac{B}{\bar{n}}
$$ (eq:memory-ratio)

where $\bar{n}$ is a typical layer width. In plain words: activation memory
divided by parameter memory is roughly the batch size divided by the layer
width. So activations take more memory whenever the batch size is bigger than
the layer width. That is normal for small models. It is why a wide model at
batch 8 is dominated by its parameters, while a narrow one at batch 1024 is
dominated by its activations. In transformers the picture changes again,
because attention adds a term that grows with the *square* of the sequence
length ({{ch:tf-complexity}}).

## 7. Internal Mechanics

### 7.1 A tape

The simplest way to build a dynamic graph is with a plain list. Every
operation adds a record of itself to the end:

```text
   tape = [
     (matmul, inputs=(x, W1),  output=z1),
     (add,    inputs=(z1, b1), output=a1),
     (relu,   inputs=(a1,),    output=h1),
     ...
   ]
```

The forward pass adds to the list. The backward pass goes through the list in
reverse. That is the entire mechanism, and {{ch:dl-backprop}} builds it in
about eighty lines.

Two details turn out to matter. First, the tape holds **references** to the
input tensors (pointers to them, not copies). That is what keeps them alive in
memory. The activation cost exists *because* the tape holds them, and clearing
the tape is what frees them. Second, the tape must record enough to compute
each local derivative. For most operations that means the inputs. For a few
(sigmoid, tanh, softmax) it can be the output instead, which is cheaper.

### 7.2 Where the time goes

For a dense network on a modern accelerator, here is a rough breakdown of one
training step:

```text
   forward  matmuls         ~30%   compute-bound, near peak
   backward matmuls         ~60%   two matmuls per forward one (Ch 53)
   elementwise ops          ~5%    memory-bound; more if unfused
   optimiser update         ~5%    memory-bound, proportional to parameters
```

The 1:2 ratio between forward and backward matmuls is derived in
{{ch:dl-backprop}}. It gives the well-known rule that **a training step costs
about three times a forward pass**: one share forward, two shares backward.

The elementwise share is the one that varies wildly. Suppose the steps are
*unfused* (run as separate operations). Then a chain of add-bias, activation
and dropout reads and writes the same tensor three times. It can eat a quarter
of the step. If you *fuse* them into the matmul's *epilogue* (the final stage
of the matmul code, while the numbers are still close at hand), the cost
nearly disappears. This is why the same model can run twice as fast in one
framework as in another, with identical maths.

### 7.3 Memory layout and why transposes are not free

A tensor is a flat block of memory plus a shape and *strides* (how far to jump
in memory to move one step along each axis), exactly as in {{ch:py-numpy}}. A
transpose usually just swaps the strides and copies nothing, so it is free.
But the resulting array is no longer *contiguous* — its numbers are no longer
stored in reading order. If a matmul routine needs contiguous input, it will
make a hidden copy.

In practice, this means `A @ B.T` and `A @ B` can run at noticeably different
speeds even though they need the same number of FLOPs. Which one is faster
depends on the library and the memory layout. This is one of several reasons
why you cannot predict deep learning speed from arithmetic alone.

### 7.4 In-place operations and the graph

An *in-place* operation writes its result over its own input. That saves
memory. But it also destroys a value the backward pass might need. So
frameworks either forbid it for such operations, or raise an error when the
backward pass runs.

The rule is mechanical. You may run an operation in place only if no backward
function needs its input. ReLU qualifies when its backward uses the *output*.
GELU does not, because {{tbl:forward-storage}} says its backward needs the
input.

## 8. Implementation

```python {tier=A name=graph-and-forward}
"""A computational graph as an explicit object, evaluated in topological
order — the structure Chapter 53 will differentiate.
"""
import numpy as np

rng = np.random.default_rng(0)


# --- the graph --------------------------------------------------------------
class Node:
    """One tensor in the graph, with the operation that produced it."""
    _counter = 0

    def __init__(self, op=None, parents=(), name=None, value=None):
        self.op, self.parents, self.value = op, tuple(parents), value
        self.name = name or f"n{Node._counter}"
        Node._counter += 1

    def __repr__(self):
        shape = None if self.value is None else self.value.shape
        return f"<{self.name} {self.op or 'input'} {shape}>"


OPS = {
    "matmul": lambda a, b: a @ b,
    "add": lambda a, b: a + b,
    "relu": lambda a: np.maximum(0.0, a),
    "tanh": lambda a: np.tanh(a),
    "mse": lambda a, b: np.array([[np.mean((a - b) ** 2)]]),
}


def topological_order(node):
    """Section 6.1: parents before children. Depth-first with a visited set,
    which is O(V + E) and detects nothing about cycles — the graph is assumed
    acyclic, which is what 'DAG' asserts."""
    order, seen = [], set()

    def visit(n):
        if id(n) in seen:
            return
        seen.add(id(n))
        for p in n.parents:
            visit(p)
        order.append(n)

    visit(node)
    return order


def evaluate(node, feeds):
    """Evaluate the graph, returning (value, tape).

    The tape is what section 7.1 describes and what Chapter 53 walks
    backwards. Building it is the ONLY thing that distinguishes a training
    forward pass from an inference one.
    """
    order = topological_order(node)
    tape = []
    for n in order:
        if n.op is None:
            n.value = feeds[n.name]
        else:
            n.value = OPS[n.op](*[p.value for p in n.parents])
            tape.append((n.op, n.parents, n))
    return node.value, tape, order


# --- build a two-layer network as a graph -----------------------------------
B, D_IN, H, D_OUT = 8, 5, 4, 1
x = Node(name="x")
W1 = Node(name="W1")
b1 = Node(name="b1")
W2 = Node(name="W2")
b2 = Node(name="b2")
y = Node(name="y")

z1 = Node("matmul", (x, W1), "z1")
a1 = Node("add", (z1, b1), "a1")
h1 = Node("relu", (a1,), "h1")
z2 = Node("matmul", (h1, W2), "z2")
yhat = Node("add", (z2, b2), "yhat")
loss = Node("mse", (yhat, y), "loss")

feeds = {
    "x": rng.normal(size=(B, D_IN)),
    "W1": rng.normal(0, np.sqrt(2 / D_IN), (D_IN, H)),
    "b1": np.zeros((1, H)),
    "W2": rng.normal(0, np.sqrt(2 / H), (H, D_OUT)),
    "b2": np.zeros((1, D_OUT)),
    "y": rng.normal(size=(B, D_OUT)),
}

value, tape, order = evaluate(loss, feeds)

print("=" * 72)
print("the graph, in topological order (section 6.1)")
print("=" * 72)
for i, n in enumerate(order):
    parents = ", ".join(p.name for p in n.parents) or "-"
    print(f"  {i:>2}. {n.name:<6} {(n.op or 'input'):<8} "
          f"parents=({parents:<10}) shape={n.value.shape}")
print(f"\nloss = {value.item():.6f}")
print(f"tape length (differentiable operations): {len(tape)}")

print("\nEvery node appears after all of its parents. That ordering is what")
print("makes the forward pass well defined, and its REVERSE is what makes")
print("the backward pass of Chapter 53 well defined — the same property")
print("read in the other direction.")

# --- a node with two consumers, which is where hand-written autodiff breaks --
print("\n" + "=" * 72)
print("a tensor used twice: the gradient contributions must SUM")
print("=" * 72)
Node._counter = 0
u = Node(name="u")
v1 = Node("tanh", (u,), "v1")
v2 = Node("relu", (u,), "v2")
w = Node("add", (v1, v2), "w")
out = Node("mse", (w, Node(name="t")), "out")
feeds2 = {"u": rng.normal(size=(4, 3)), "t": np.zeros((4, 3))}
_, _, order2 = evaluate(out, feeds2)

consumers = {}
for n in order2:
    for p in n.parents:
        consumers.setdefault(p.name, []).append(n.name)
print("consumers of each node:")
for name, cs in consumers.items():
    flag = "  <-- used more than once" if len(cs) > 1 else ""
    print(f"  {name:<6} -> {cs}{flag}")

print("\nWhen a tensor feeds two operations, the chain rule says its gradient")
print("is the SUM of the contributions from both paths. A hand-written")
print("backward pass that assigns rather than accumulates silently drops one")
print("of them, and the symptom is a gradient that is wrong by exactly the")
print("magnitude of the missing branch — small enough to look like a")
print("learning-rate problem.")

# --- section 5.3: what the forward pass must keep ---------------------------
print("\n" + "=" * 72)
print("training keeps what inference discards (table 51.1)")
print("=" * 72)


def forward_memory(sizes, batch, bytes_per=4, training=True):
    """Bytes for parameters and (if training) stored activations."""
    params = sum(sizes[i] * sizes[i + 1] + sizes[i + 1]
                 for i in range(len(sizes) - 1))
    acts = batch * sum(sizes[1:]) if training else 0
    return params * bytes_per, acts * bytes_per


print(f"{'network':<26} {'batch':>6} {'params MB':>11} {'activations MB':>16} "
      f"{'ratio':>8}")
for label, sizes in (("small MLP  [784,256,256,10]", [784, 256, 256, 10]),
                     ("wide MLP   [784,4096,4096,10]", [784, 4096, 4096, 10])):
    for batch in (1, 32, 512):
        p, a = forward_memory(sizes, batch)
        print(f"{label:<26} {batch:>6} {p / 1e6:>11.2f} {a / 1e6:>16.2f} "
              f"{a / max(p, 1):>8.3f}")

print("\nEq. 51.7 predicts the ratio is about B/n_bar, and the table follows")
print("it. At batch 1 the parameters dominate completely. The small network")
print("has a typical width around 500, so eq. 51.7 says activations should")
print("reach parity at a batch around 500 — and at batch 512 the measured")
print("ratio is 0.99. The wide network has a typical width eight times")
print("larger, so at the same batch it is still firmly parameter-dominated.")
print("\nThat is the memory a framework consumes that a napkin calculation")
print("from the parameter count misses entirely — and it is why the same")
print("model trains on one accelerator and serves comfortably on a much")
print("smaller one.")
```

```python {tier=A name=batching-and-shapes}
"""Arithmetic intensity, the batching curve, and the shape rules that
prevent most deep learning bugs.
"""
import time

import numpy as np

rng = np.random.default_rng(1)


# --- section 6.3: the roofline, measured ------------------------------------
def intensity(B, n, m, bytes_per=4):
    """Eq. 51.6: arithmetic operations per byte moved."""
    work = 2 * B * n * m
    data = bytes_per * (B * n + n * m + B * m)
    return work / data


print("=" * 72)
print("arithmetic intensity and the batching curve (eqs. 51.5, 51.6)")
print("=" * 72)
n = m = 1024
A_w = rng.normal(size=(n, m)).astype(np.float32)
print(f"a {n}x{m} dense layer, float32\n")
print(f"{'batch':>7} {'intensity':>11} {'GFLOP/s':>10} "
      f"{'us per example':>16} {'regime':<18}")

ridge_guess = None
prev_per_ex = None
for B in (1, 2, 8, 32, 128, 512, 2048):
    X = rng.normal(size=(B, n)).astype(np.float32)
    reps = max(20, int(4e9 / (2 * B * n * m)))
    for _ in range(5):
        X @ A_w                                    # warm up
    # median of five timed blocks: a single block is badly contaminated by
    # thread-pool wake-up and frequency scaling at small batch sizes
    trials = []
    for _ in range(5):
        t0 = time.perf_counter()
        for _ in range(reps):
            X @ A_w
        trials.append((time.perf_counter() - t0) / reps)
    dt = float(np.median(trials))
    gflops = 2 * B * n * m / dt / 1e9
    per_ex = dt / B * 1e6
    I = intensity(B, n, m)
    regime = "memory-bound" if I < 30 else "approaching compute"
    print(f"{B:>7} {I:>11.1f} {gflops:>10.1f} {per_ex:>16.2f} {regime:<18}")

print("\nThe per-example cost falls steeply and then flattens — a knee, not")
print("a slope. Eq. 51.6 explains it: at batch 1 the weight matrix is loaded")
print("from memory to be used once, giving an intensity below 1, and the")
print("machine spends nearly all its time waiting. Each additional example")
print("reuses that same loaded matrix.")
print("\nPast the knee the operation is arithmetic-limited and further")
print("batching buys nothing per example — it only costs memory. That is the")
print("real reason to batch, and it is a bandwidth argument rather than a")
print("parallelism one.")
print("\nTwo honest caveats about this measurement. The very small batches")
print("are noisy even with the median of five timed blocks, because the")
print("per-call overhead of the library's threading is comparable to the")
print("work itself. And the largest batch does not improve on the previous")
print("one, because once the operation is compute-bound the only thing left")
print("to gain would be better cache behaviour, and a larger working set")
print("makes that worse rather than better.")

# --- the same argument in reverse: why serving batches requests -------------
print("\n" + "=" * 72)
print("the inference consequence")
print("=" * 72)
X1 = rng.normal(size=(1, n)).astype(np.float32)
X64 = rng.normal(size=(64, n)).astype(np.float32)
for label, X in (("one request at a time", X1), ("64 requests batched", X64)):
    reps = 200
    X @ A_w
    t0 = time.perf_counter()
    for _ in range(reps):
        X @ A_w
    dt = (time.perf_counter() - t0) / reps
    print(f"{label:<24} {dt * 1e6:>9.1f} us total   "
          f"{dt / len(X) * 1e6:>8.2f} us per request")
print("\nThat is the trade an inference server makes, and it is worth being")
print("precise about which direction each number moves. Batching 64 requests")
print("makes each individual request take LONGER end to end — the whole")
print("batch must finish before any of it returns — while cutting the cost")
print("per request severalfold. Throughput improves; per-request latency")
print("degrades. Section 5.5's note that serving lives at batch 1 is why the")
print("trade is usually worth making anyway, and the batching window is")
print("chosen so that the added latency stays inside the service objective.")

# --- shape discipline -------------------------------------------------------
print("\n" + "=" * 72)
print("the shape rule that prevents most bugs (section 5.2)")
print("=" * 72)
print("Read a matmul as: consume the LAST axis of the left operand against")
print("the FIRST axis of the right; leave every other axis alone.\n")
cases = [
    ("dense, batched", (32, 784), (784, 256)),
    ("sequence, batched", (8, 128, 512), (512, 2048)),
    ("image features", (16, 49, 768), (768, 768)),
]
for label, sa, sb in cases:
    a, b = np.zeros(sa), np.zeros(sb)
    out = a @ b
    print(f"{label:<20} {str(sa):>18} @ {str(sb):<12} -> {str(out.shape)}")
print("\nNo new rule was needed for the three-dimensional cases. A batch or")
print("sequence axis is simply an axis that nothing consumed.")

# --- the broadcasts that fail SILENTLY --------------------------------------
print("\n" + "=" * 72)
print("broadcasts that do the wrong thing without erroring")
print("=" * 72)

B_, C = 6, 4
logits = rng.normal(size=(B_, C))
bias_ok = rng.normal(size=(C,))                # per-CLASS bias, correct
bias_bad = rng.normal(size=(B_,))              # per-EXAMPLE, a mistake

print(f"logits {logits.shape}, correct bias {bias_ok.shape}")
print(f"  logits + bias  -> {(logits + bias_ok).shape}   correct\n")
print(f"logits {logits.shape}, wrong bias {bias_bad.shape}")
try:
    r = logits + bias_bad
    print(f"  logits + bias  -> {r.shape}")
except ValueError as e:
    print(f"  raises: {str(e)[:60]}")
print(f"  ...but reshaped to {(B_, 1)} it broadcasts happily:")
print(f"  logits + bias[:, None] -> {(logits + bias_bad[:, None]).shape}   "
      f"WRONG, and silent")

print("\nThe second form adds a per-example constant to every class, which")
print("leaves the softmax output completely unchanged (it is shift-invariant")
print("per row) — so the bug produces no error, no shape mismatch, and no")
print("visible symptom beyond a bias vector that never learns anything.")

# a subtler one: the accidental outer product
print("\nthe accidental outer product:")
pred = rng.normal(size=(B_,))
targ = rng.normal(size=(B_,))
correct = float(np.mean((pred - targ) ** 2))
wrong = float(np.mean((pred[:, None] - targ[None, :]) ** 2))
print(f"  mean((pred - targ)**2)                     = {correct:.4f}  correct")
print(f"  mean((pred[:,None] - targ[None,:])**2)     = {wrong:.4f}  WRONG")
print(f"  the second compares every prediction against every target:")
print(f"  it computed a {B_}x{B_} matrix where a length-{B_} vector was meant")
print("\nBoth of these run, produce a plausible float, and train to a")
print("plausible-looking loss curve. Shape assertions at layer boundaries")
print("are cheap and catch all of them:\n")


def assert_shape(t, expected, name):
    if t.shape != expected:
        raise AssertionError(f"{name}: expected {expected}, got {t.shape}")
    return t


try:
    assert_shape(pred[:, None] - targ[None, :], (B_,), "residual")
except AssertionError as e:
    print(f"  caught: {e}")
```

## 9. Practical Example

```python {tier=A name=forward-pass-in-practice}
"""A complete forward pass with shape tracking, FLOP accounting and a
train/eval mode — the three things a real implementation must get right.
"""
import numpy as np

rng = np.random.default_rng(5)


class Layer:
    """A dense layer that reports its own shapes, FLOPs and stored memory."""

    def __init__(self, n_in, n_out, act="relu", name="fc", seed=0):
        rs = np.random.default_rng(seed)
        self.W = rs.normal(0, np.sqrt(2.0 / n_in), (n_in, n_out))
        self.b = np.zeros(n_out)
        self.act, self.name = act, name
        self.cache = None

    def forward(self, X, training=True):
        Z = X @ self.W + self.b
        if self.act == "relu":
            H = np.maximum(0.0, Z)
        elif self.act == "tanh":
            H = np.tanh(Z)
        else:
            H = Z
        # section 4.2: the side effect. Only training keeps this.
        self.cache = (X, Z) if training else None
        return H

    def flops(self, B):
        return 2 * B * self.W.shape[0] * self.W.shape[1]

    def params(self):
        return self.W.size + self.b.size

    def stored_bytes(self, B, bytes_per=4):
        if self.cache is None:
            return 0
        return bytes_per * sum(a.size for a in self.cache)


class Net:
    def __init__(self, sizes, seed=0):
        self.layers = [
            Layer(sizes[i], sizes[i + 1],
                  act="relu" if i < len(sizes) - 2 else "linear",
                  name=f"fc{i + 1}", seed=seed + i)
            for i in range(len(sizes) - 1)]

    def forward(self, X, training=True, trace=False):
        if trace:
            print(f"{'layer':<8} {'input':>16} {'weights':>16} "
                  f"{'output':>16} {'MFLOPs':>9} {'stored MB':>11}")
            print(f"{'input':<8} {str(X.shape):>16} {'-':>16} "
                  f"{str(X.shape):>16} {'-':>9} {'-':>11}")
        h = X
        for L in self.layers:
            prev = h.shape
            h = L.forward(h, training=training)
            if trace:
                print(f"{L.name:<8} {str(prev):>16} {str(L.W.shape):>16} "
                      f"{str(h.shape):>16} {L.flops(len(X)) / 1e6:>9.2f} "
                      f"{L.stored_bytes(len(X)) / 1e6:>11.3f}")
        return h

    def totals(self, B, training=True):
        f = sum(L.flops(B) for L in self.layers)
        p = sum(L.params() for L in self.layers)
        m = sum(L.stored_bytes(B) for L in self.layers) if training else 0
        return f, p, m


# --- a traced forward pass --------------------------------------------------
print("=" * 72)
print("a forward pass, traced (eqs. 51.4, 51.6)")
print("=" * 72)
net = Net([784, 512, 512, 10], seed=1)
X = rng.normal(size=(64, 784))
out = net.forward(X, training=True, trace=True)
f, p, m = net.totals(64)
print(f"\ntotal: {f / 1e6:.1f} MFLOPs forward, {p:,} parameters, "
      f"{m / 1e6:.2f} MB stored")
print(f"a training step is roughly 3x the forward FLOPs (section 7.2): "
      f"{3 * f / 1e6:.1f} MFLOPs")

# --- training vs inference memory -------------------------------------------
print("\n" + "=" * 72)
print("training keeps activations; inference does not (section 5.5)")
print("=" * 72)
print(f"{'batch':>7} {'training MB':>13} {'inference MB':>14} "
      f"{'x more to train':>17}")
for B in (1, 8, 64, 256, 1024):
    Xb = rng.normal(size=(B, 784))
    net.forward(Xb, training=True)
    _, params, m_train = net.totals(B, training=True)
    net.forward(Xb, training=False)
    m_inf = sum(L.stored_bytes(B) for L in net.layers)
    par_mb = params * 4 / 1e6
    print(f"{B:>7} {(par_mb + m_train / 1e6):>13.2f} "
          f"{(par_mb + m_inf / 1e6):>14.2f} "
          f"{(par_mb + m_train / 1e6) / (par_mb + m_inf / 1e6):>17.2f}x")

print("\nAt batch 1 the two are nearly identical — the parameters dominate.")
print("By batch 1024 training needs several times the memory, and every byte")
print("of the difference is activations being held for a backward pass that")
print("inference never performs.")

# --- the train/eval mode bug ------------------------------------------------
print("\n" + "=" * 72)
print("the train/eval mode bug (section 5.5)")
print("=" * 72)


class Dropout:
    """Deliberately written to show what forgetting the mode flag costs."""

    def __init__(self, p=0.5):
        self.p = p

    def forward(self, X, training=True, rs=None):
        if not training:
            return X                                  # identity at eval
        mask = (rs.random(X.shape) > self.p) / (1 - self.p)
        return X * mask


rs = np.random.default_rng(9)
h = rng.normal(size=(2000, 64))
drop = Dropout(0.5)

eval_out = drop.forward(h, training=False)
train_outs = np.array([drop.forward(h, training=True, rs=rs).mean()
                       for _ in range(50)])
print(f"activation mean, eval mode      : {eval_out.mean():>9.5f}")
print(f"activation mean, train mode     : {train_outs.mean():>9.5f} "
      f"(mean over 50 masks)")
print(f"activation mean, train mode SD  : {train_outs.std():>9.5f}")
print(f"\nthe expectations match — inverted dropout rescales by 1/(1-p) so")
print(f"that they do — but a single train-mode forward pass differs from")
print(f"the eval-mode one by a random amount:")
one = drop.forward(h, training=True, rs=rs)
print(f"  max |single train-mode pass - eval-mode pass| = "
      f"{np.abs(one - eval_out).max():.4f}")
print(f"  fraction of activations zeroed = {(one == 0).mean():.4f}")

print("\nServing a model left in training mode gives a DIFFERENT answer for")
print("the same input on every call, with half the activations missing. The")
print("expectation is right, so aggregate metrics computed over a large")
print("evaluation set look almost correct — which is what makes this bug")
print("survive. The symptom is per-request nondeterminism, not a bad score.")

# --- and the FLOP/time gap of section 6.2 -----------------------------------
print("\n" + "=" * 72)
print("FLOPs predict compute-bound time and mislead about the rest")
print("=" * 72)
import time

B = 256
Xb = rng.normal(size=(B, 784))
t0 = time.perf_counter()
for _ in range(20):
    net.forward(Xb, training=True)
dt_full = (time.perf_counter() - t0) / 20

Wc = [L.W for L in net.layers]
t0 = time.perf_counter()
for _ in range(20):
    h = Xb
    for W in Wc:
        h = h @ W                                     # matmuls ONLY
dt_mm = (time.perf_counter() - t0) / 20

f, _, _ = net.totals(B)
print(f"matmuls only          : {dt_mm * 1e3:>7.2f} ms  "
      f"({f / dt_mm / 1e9:>6.1f} GFLOP/s)")
print(f"full forward pass     : {dt_full * 1e3:>7.2f} ms")
print(f"elementwise overhead  : {(dt_full - dt_mm) * 1e3:>7.2f} ms "
      f"({(dt_full - dt_mm) / dt_full:.0%} of the total)")
print("\nThe FLOP count in eq. 51.4 counts only the matmuls, and they are")
print("not the whole time. The bias adds and activations contribute a")
print("negligible number of FLOPs and a non-negligible fraction of the")
print("runtime, because they are bandwidth-bound (section 6.3).")
print("\nThat gap is what operator fusion closes, and it is why two")
print("frameworks running identical mathematics can differ by a factor of")
print("two in wall-clock time.")
```

## 10. Production Considerations

**Batch size is a systems setting as much as a learning one.** It controls
three things. It sets arithmetic intensity, which decides throughput. It sets
activation memory, which decides whether the job fits on the chip at all. And
it sets *gradient variance* — how noisy each update is — which affects
learning. {{ch:dl-optimizers}} covers the third. The first two are measured
here. The knee in the throughput curve is the number to find for your own
hardware.

**Serving batches requests.** The measurement shows the cost per request
falling sharply from batch 1 to batch 64. Real inference servers hold incoming
requests for a few milliseconds to form a batch. They trade a little *latency*
(waiting time for each user) for a large gain in throughput. The right waiting
window comes from where the knee sits on your own curve. It is like a bus that
waits a minute at the stop to fill up: each passenger waits slightly longer,
but far more people get carried per trip.

**Always set eval mode explicitly.** The measured dropout example gives a
different answer on every call, with no error. The failure shows up as
*per-request nondeterminism* — the same input giving different outputs — not
as a worse overall score. That is exactly what the prediction-distribution
monitoring in {{ch:mle-drift}} catches, and what an accuracy dashboard misses.

**Watch activation memory, not the parameter count.** The measured ratio of
activations to parameters grows with batch size. When training runs out of
memory, the cause is almost always activations. Your options are: reduce the
batch size, use *gradient checkpointing* (store fewer activations and
recompute the rest, {{ch:dl-backprop}}), or use *activation offloading*
(move them to slower, larger memory until needed).

**Profile before optimising.** *Profiling* means measuring where the time
actually goes. The measured elementwise overhead is a large share of a small
model's step, yet nearly zero in a fused implementation. A FLOP count will not
tell you which of those situations you are in.

## 11. Common Mistakes

**Transposing a weight matrix by guessing.** Use the last-axis/first-axis rule
from {{sec:5-formal-explanation}} instead.

**Giving a bias the batch shape instead of the feature shape.** The measured
example adds a constant to each example, and a softmax then throws that
constant away completely. You get no error and no symptom — just a parameter
that never learns.

**The accidental outer product.** `pred[:, None] - targ[None, :]` produces a
$B \times B$ matrix where you meant a length-$B$ vector. The loss still comes
out as a believable number, so nothing looks wrong.

**Comparing runs by epoch at different batch sizes.** They make different
numbers of updates. Report steps instead.

**Forgetting eval mode.** Measured above.

**Assuming FLOPs predict time.** The measured elementwise overhead does not
show up in a FLOP count at all.

**Estimating training memory from the parameter count.** Once the batch is
even moderately large, activations take up most of the memory.

**Running an in-place operation on a value the backward pass needs.**
{{sec:7-internal-mechanics}} gives the rule.

## 12. Failure Modes

**Silent broadcasting.** This is the most dangerous kind of failure in this
chapter. NumPy and every framework will happily broadcast shapes you did not
intend. Both measured examples run cleanly and still give a loss you can
train on.

**Running out of memory at a batch size that worked yesterday.** Activation
memory grows with batch size *and* with sequence length (how long each input
is). An input longer than usual can use up all the memory without any change
to the code.

**Throughput collapse at small batch.** Some change to the data pipeline may
shrink the batch that actually reaches the chip. For example, gradient
accumulation may be set up wrongly, or a data loader may not feed the chip
fast enough ("starving" it). The result is a model that trains correctly but
ten times too slowly, with no error.

**Non-contiguous tensors causing hidden copies.** A transpose is free, but the
copy the next routine makes is not. So a reshape in the wrong place can cost
more than the operation it feeds.

**Keeping the graph alive across iterations.** In a dynamic framework, if you
keep a reference to a loss tensor after its step ends, its entire tape stays
alive — and with it every activation. The symptom is memory that grows by the
same amount every iteration until the job fails.

## 13. Alternatives

**Static graph frameworks** give up flexibility in return for whole-graph
optimisation. This used to be the main difference between frameworks. Now it
is a compilation mode inside them.

**Symbolic differentiation** works out a written formula for the derivative,
the way you would on paper, instead of computing its value numerically. It is
exact. But for deeply nested functions the formula can grow *exponentially*
in size — doubling again and again. That is why frameworks use autodiff, not
symbolic differentiation.

**Forward-mode automatic differentiation** carries derivatives along with the
values during the forward pass. It costs $O(n_{\text{inputs}})$ passes — one
pass for each input. That is ideal when there are few inputs and many outputs.
A loss function is the opposite case: millions of inputs (the parameters) and
one output (the loss). That is why *reverse mode* wins ({{ch:dl-backprop}}).

**Numerical differentiation** by *finite differences* (nudge one parameter a
tiny amount and see how the output changes) needs no graph at all. It costs
one forward pass per parameter, which is far too slow for training. It is
still essential for *checking* an autodiff implementation, and
{{ch:dl-backprop}} uses it for exactly that.

## 14. Evaluation

**Check shapes at layer boundaries.** One `assert` line per layer catches
every silent broadcast in {{sec:8-implementation}}.

**Trace shapes once each time you change the architecture.** The traced table
in {{sec:9-practical-example}} takes seconds to produce. It rules out a whole
class of bug.

**Measure the throughput curve.** Find the knee on your own hardware rather
than copying someone else's batch size.

**Profile the elementwise share.** If it is large, the fix is fusion, not a
faster function.

**Check memory against the prediction.** If measured training memory is much
larger than {{eq:activation-memory}} predicts, something is being kept that
should not be. Usually it is a graph held across iterations.

## 15. Advanced Concepts

**Operator fusion.** This means combining several elementwise operations, or
folding an activation into a matmul's epilogue, so the in-between tensor is
never written to memory at all. Most of the gap between naive and optimised
implementations lives here. It is also why FlashAttention in
{{ch:tf-efficient}} is really an argument about memory.

**Recomputation as a memory/compute trade.** Gradient checkpointing stores only
some of the activations and recomputes the rest when needed. This cuts memory
from $O(L)$ to $O(\sqrt{L})$ (with L the number of layers), at the cost of
roughly one extra forward pass ({{ch:dl-backprop}}). For a 100-layer network,
that means storing about ten layers' worth instead of a hundred.

**Graph-level memory planning.** With a static graph, you know in advance when
each tensor is created and when it is last used — its *lifetime*. Two tensors
whose lifetimes do not overlap can share the same memory buffer. Working out
the sharing is an *interval-graph colouring* problem, and it can cut peak
memory a lot.

**Mixed-precision graphs.** Different operations run at different precisions.
Matmuls run in `bfloat16` (a 16-bit number format), while reductions (sums
over many numbers) and the optimiser state stay in `float32`. Which operation
gets which precision depends on how sensitive it is to rounding errors.
{{part:15}} covers this.

**Vectorising over the batch automatically.** Some frameworks offer a
transform that turns a function written for one example into one that handles
a whole batch. You never write a batch dimension yourself. That is a compiler
working on the graph — a good demonstration that the graph is the real object.

## 16. Connection to Previous Chapters

{{ch:dl-neural-networks}} gave you {{eq:mlp-forward}}. This chapter turns it
into a graph and adds the shapes, the costs and the storage.
{{ch:dl-activations}} supplied the elementwise nodes. {{tbl:forward-storage}}
records which of them need their input and which can use their output — the
memory side of that chapter's analysis.
{{ch:py-numpy}} supplied broadcasting and strides, which work the same way
here. The silent-broadcast failures measured in {{sec:8-implementation}} are
the deep learning version of that chapter's warning.
{{ch:mle-reproducibility}} supplied the argument about the order of additions
that makes `float32` accumulation necessary.

Looking forward: {{ch:dl-backprop}} walks this graph in reverse, and it is the
reason behind every design choice made here. {{ch:dl-normalization}} adds
nodes that behave differently in train and eval mode, which makes the mode
switch matter. {{ch:tf-complexity}} redoes {{eq:activation-memory}} for
attention, where the sequence-length term changes the conclusion.

## 17. Exercises

**Beginner**

1. What is a computational graph, and what are its nodes?
2. Why must you compute the nodes in topological order?
3. What does a training forward pass store that an inference one does not?
4. Define step, batch and epoch.
5. Why is comparing runs by epoch misleading?

**Intermediate**

6. Use {{eq:forward-flops}} to compute the forward FLOPs of a
   $512 \to 2048 \to 2048 \to 512$ network at batch 128.
7. Use {{eq:layer-intensity}} to compute the arithmetic intensity of a
   $1024 \times 1024$ layer at batch 1 and at batch 256.
8. Use {{eq:memory-ratio}} to find the batch size at which activations take
   more memory than parameters, for a network of typical width 512.
9. Explain why a tensor with two consumers needs its gradients added together.
10. Give two operations that can run in place and two that cannot.
11. Why does an inference server batch requests from different users?

**Advanced**

12. Prove that a finite DAG has a topological order.
13. Derive {{eq:layer-intensity}}. Then find the batch size at which a
    $n \times n$ layer becomes compute-bound on a machine with ridge point
    $\pi/\beta = 100$.
14. Explain why symbolic differentiation can produce exponentially large
    formulas where autodiff does not.
15. Design a memory-planning scheme that reuses buffers for tensors whose
    lifetimes do not overlap. Say what makes it hard in a dynamic graph.

**Implementation**

16. Extend the graph class with shape inference: it should check shapes before
    running and report any mismatch with the node names.
17. Write a context manager that checks every layer's output shape against a
    declared specification.
18. Measure the throughput curve on your own hardware and find the knee.
19. Add code to a training loop that reports peak activation memory. Compare it
    with {{eq:activation-memory}}.

**Reasoning**

20. A model trains at 30% of the expected throughput, with no errors. List your
    guesses about the cause, most likely first.
21. Memory use grows steadily with each iteration until the job dies. What is
    the most likely cause?

## 18. Interview Questions

**"Why does training need more memory than inference?"** — Because it stores
activations for the backward pass. A strong answer adds that activations grow
with batch size while parameters do not, and says where the crossover is.

**"Why batch?"** — Arithmetic intensity, not parallelism. The weight matrix is
loaded once and reused, so the machine stops waiting on memory. A candidate
who says "to use the GPU better" is not wrong, but has not said why.

**"What is the difference between a static and a dynamic graph?"** — When the
graph is built. A strong answer adds that the difference is now a mode inside
one framework rather than a choice between frameworks.

**"How many FLOPs is a training step relative to a forward pass?"** — About
three times as many. The reason: the backward pass does two matmuls for every
one in the forward pass.

**"You have a shape error. How do you find it?"** — Apply the
last-axis/first-axis rule and trace the shapes forward from the input.
Guessing transposes until the code runs is the wrong answer — and it is what
most people do.

**"Your model gives different predictions for the same input on successive
calls. What is wrong?"** — Training mode was left on, so dropout or batch-norm
batch statistics are active. A good answer notes that overall metrics can
look fine, because the average output is still correct.

## 19. Research Questions

**How much of the fusion gap can compilers close automatically?** Hand-written
fused routines still beat compiler output on the operations that matter most.
Nobody yet knows whether that gap is permanent or just engineering that has
not caught up.
{{maturity:EMERGING}}

**What is the right intermediate representation for deep learning?** An
*intermediate representation* (IR) is the internal language a compiler
translates your code into before producing machine code. Several compiler
projects tackle the problem with different designs. None has become the
obvious answer, the way LLVM's IR did for ordinary (scalar) code.
{{maturity:EMERGING}}

**Can activation memory be reduced without recomputation?** *Reversible*
architectures let you rebuild earlier activations from later ones instead of
storing them. That removes the memory cost, but places some limits on how the
network can be designed. The idea is interesting and not widely used — which
itself tells you something about the trade-off.
{{maturity:EMERGING}}

## 20. Chapter Summary

A network is a directed acyclic graph of tensors and operations. That view —
not the idea of layers — is what gets differentiated. The forward pass
computes the graph in topological order, and {{ch:dl-backprop}} walks it in
reverse. Both orders exist for the same reason, seen from two directions, and
that is the whole structure of automatic differentiation.

The forward pass has a side effect: it stores the in-between values the
backward pass will need. {{tbl:forward-storage}} records which operations need
their input and which can use their output. The measured memory table shows
activations growing from almost nothing at batch 1 to several times the
parameters at batch 1024. That is exactly the $B/\bar{n}$ ratio of
{{eq:memory-ratio}}: batch size divided by layer width.

Batching is about memory bandwidth, not about parallelism. The weight matrix
is loaded once and reused across the whole batch. So arithmetic intensity
rises in step with $B$ until the machine's ridge point is crossed. The
measured throughput curve has a knee rather than a steady slope, and that knee
is the batch size worth finding for your hardware. The same argument, turned
around, is why inference servers batch requests from different users.

The shape rule that prevents most bugs: read a matmul as using up the last axis
of the left array against the first axis of the right. Seen this way, batch
and sequence axes need no special treatment. They are simply axes that nothing
used up.

Two broadcast failures were measured, and both are silent. A bias with the
batch shape adds a constant to each example, which a softmax throws away
completely. So the parameter never learns, and nothing raises an error. An
accidental outer product computes a $B \times B$ matrix where you meant a
length-$B$ vector, and still gives a believable loss. Shape checks at layer
boundaries cost one line each and catch both.

FLOP counts predict compute-bound time and mislead you about the rest. The
measured elementwise overhead was a real share of a small model's step, even
though it adds almost no FLOPs, because those operations are limited by
bandwidth. Fusion is what closes that gap. It is why the same maths can run at
very different speeds.

Finally, inference is not just training without the backward pass. It stores
nothing, some layers behave differently, it usually runs at batch 1, and it
copes with lower precision. The measured dropout example shows the cost of
forgetting the mode switch: a different answer on every call. The average is
still correct, so overall metrics look fine and only the behaviour of each
single request is wrong.

## 21. Further Reading

{{cite:rumelhart1986}} is worth reading again now. Look especially at how it
describes the forward computation before it introduces the backward one. The
graph idea is there but unspoken. It became explicit only with the first
autodiff frameworks.

{{cite:pedregosa2011}} is worth reading for its split between `fit`,
`transform` and `predict`. This is the same train/eval distinction as the mode
switch in {{sec:5-formal-explanation}}, solved in a different way. Comparing
the two designs teaches you something. scikit-learn puts the mode in the
*method name* you call. Deep learning frameworks store it as *state* inside
the object — and that second choice is why the bug in
{{sec:9-practical-example}} can exist at all.

**On the systems material:** the roofline model of {{eq:roofline}} is the
standard tool for deciding whether an operation is memory-bound or
compute-bound. It is worth knowing well beyond deep learning. Any book on
high-performance computing will cover it. Deep learning is an unusually clean
example, because the two situations are so sharply separated.

**Where to go next:** {{ch:dl-losses}} completes the forward pass by defining
the final node, the loss. Then {{ch:dl-backprop}} differentiates everything
built here. These three chapters are best read one after another.
