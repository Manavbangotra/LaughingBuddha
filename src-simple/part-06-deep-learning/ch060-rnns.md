---
id: dl-rnns
number: 60
part: VI
tier: full
status: reviewed
requires: [dl-backprop, dl-initialization, dl-cnns, ds-timeseries]
provides: [recurrent-network, bptt, lstm, gru, gating, truncated-bptt,
           teacher-forcing, bidirectional-rnn, sequence-modelling]
citations: [rumelhart1986, hochreiter1997, bengio1994, pascanu2013, saxe2014]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Define a recurrent network. Unroll it into an acyclic graph, meaning a
   graph with no loops in it.
2. Derive backpropagation through time. Show why the gradient turns into a
   matrix power (one matrix multiplied by itself many times).
3. Explain exactly why vanishing gradients are worse here than in a
   feedforward network.
4. Derive the LSTM and the GRU. Explain what gating does to the gradient.
5. Apply truncated backpropagation, and say what it costs you.
6. Explain teacher forcing and exposure bias.
7. Say honestly what recurrence is used for in 2026, and what it is not used
   for.

## 2. Why This Matters

**This is where {{eq:unrolled-backprop}}'s product becomes a matrix power.**
So this is where the part's central problem is at its sharpest. Recall that
problem: the gradient is a long product of matrices, and long products tend to
shrink to zero or blow up. A feedforward network multiplies $L$ *different*
matrices. A recurrent network multiplies the *same* matrix $T$ times. That
means one number, the *spectral radius* (the size of the matrix's largest
eigenvalue), controls the whole product. The behaviour is exponential, and
there is no averaging to soften it. {{cite:bengio1994}} analysed this. It is
the cleanest example of the problem anywhere in the book.

In plain words: multiplying ten different numbers can balance out. Multiplying
the same number by itself ten times cannot. If it is a little above 1, you
explode. If it is a little below 1, you vanish.

**Gating is a truly different fix from anything else in this part.** The
earlier fixes each tackle the product in their own way. Initialisation sets the
product's scale. Normalisation reconditions it, meaning it keeps the numbers in
a healthy range. Residual connections add a term equal to 1. The LSTM
{{cite:hochreiter1997}} does something new. It makes the recurrent *Jacobian*
(the matrix of how each output changes with each input) *depend on the data,
and be learned*. So the network itself decides when to keep information and
when to forget it. Understanding that idea is worth more than memorising the
equations.

**Recurrence is old news for language, but alive elsewhere.** Transformers
replaced LSTMs for text after 2018. But the recurrent *idea* came back. That
idea is a fixed-size state, carried forward, with cost that grows in a straight
line with the sequence length ("linear time"). It returned through *state space
models*. As of 2026, whether that line of work will push attention aside at
large scale is a truly open question, for the first time in seven years.

**A running state is what attention gives up.** A transformer's cost is
quadratic in sequence length. That means doubling the length makes the work
four times bigger. It also keeps no compressed summary of the past. A
recurrence is linear in cost, and it does keep such a summary. That trade-off
is the subject of {{ch:tf-efficient}}. This chapter is where you learn what
sits on the other side of it.

## 3. Prerequisites

You need {{ch:dl-backprop}} for {{eq:unrolled-backprop}}. This chapter is the
sharpest case of that equation. You need {{ch:dl-initialization}} for
orthogonal initialisation, which finally proves its worth here. You need
{{ch:dl-cnns}} for weight sharing. This chapter uses the same idea, but along
time instead of across space. And you need {{ch:ds-timeseries}} for sequence
data.

## 4. Intuitive Explanation

### 4.1 A loop, unrolled

A recurrent network keeps a *state*, a vector that summarises what it has seen
so far. It updates that state with each new input:

$$
\vec{h}_t = f(\vec{h}_{t-1}, \vec{x}_t)
$$

```text
   as a loop                 unrolled over time
                             x₁      x₂      x₃
      ┌───┐                   │       │       │
   x─▶│ f │─▶h                ▼       ▼       ▼
      └─┬─┘             h₀──▶[f]──▶[f]──▶[f]──▶ h₃
        └──┘                   ▲       ▲       ▲
                            SAME W  SAME W  SAME W
```

**The unrolled form is just an ordinary feedforward network with two special
features.** First, it is as deep as the sequence is long. Second, every layer
shares the same weights. Both features cause everything that follows in this
chapter.

Think of it like a relay race where every runner follows the same instructions.
Unrolling just means drawing each runner separately, one after another, instead
of drawing one runner going round a loop.

The weight sharing is the same idea as in {{ch:dl-cnns}}, moved from space to
time. A rule that is useful at one time step is useful at every time step.
And, like the convolution, it makes the model *less* expressive, meaning it can
represent fewer functions. But it limits the model in a way that matches the
data, so that is a good thing.

### 4.2 Why the gradient problem is worse here

A 50-layer feedforward network multiplies 50 *different* Jacobians. Their
*singular values* (how much each one stretches or squeezes a vector) vary. So
errors in one direction partly cancel errors in the other.

A recurrence over 50 steps multiplies the *same* Jacobian 50 times. That is
$\mat{J}^{50}$. Its behaviour is controlled entirely by its largest eigenvalue
$\rho$:

```text
   rho = 0.9   ->  0.9^50  = 0.005
   rho = 0.5   ->  0.5^50  = 9e-16
   rho = 1.1   ->  1.1^50  = 117
   rho = 2.0   ->  2.0^50  = 1e15
```

**No averaging, no escape.** Either $\rho$ is almost exactly 1, or the
gradient goes to zero or to infinity, exponentially fast. And you never hit
exactly 1 by accident. {{sec:6-mathematical-foundation}} makes this precise,
and {{sec:8-implementation}} measures it.

In plain words: it is like compound interest. At 1% a year your money barely
moves in a year, but over many years it grows enormously. A tiny difference
from 1, repeated many times, becomes a huge effect.

### 4.3 Gating

Here is the LSTM's idea, with no equations: **add a state that changes by
addition rather than by multiplication, and learn when to change it.**

```text
   plain RNN   h_t = tanh(W h_{t-1} + U x_t)      MULTIPLIED every step
   LSTM        c_t = f_t * c_{t-1} + i_t * g_t    ADDED to, gated
```

If the forget gate $f_t$ is near 1, then $c_t \approx c_{t-1} + \text{something}$.
The gradient passes through almost unchanged. That is a path with a *gain*
(how much a signal is multiplied by) close to 1. It is the same mechanism as
the residual connection in {{ch:dl-cnns}}.

The difference is that $f_t$ is *learned, and depends on the input*. A residual
connection always has a gain of exactly 1. A gate has whatever gain the network
chooses, separately for each time step and each unit. **The network learns
what to remember, and for how long.** That is more than a residual connection
offers. It is why the LSTM was the answer for twenty years.

An everyday picture: a residual connection is a door that is always open. A
gate is a door with a smart lock. The network learns when to open it and when
to shut it.

### 4.4 The three gates

```text
   forget  f_t   how much of the old cell state to keep
   input   i_t   how much of the new candidate to write
   output  o_t   how much of the cell state to expose as the hidden state
```

Each gate is a *sigmoid*, a function that squashes any number into the range
from 0 to 1. So each gate is in $[0,1]$ and acts as a soft switch: 0 is "off",
1 is "on", and values in between are "partly on". The GRU merges the forget
gate and the input gate into one. Whatever is not kept gets written over. This
halves the number of gates, and it performs about as well.

### 4.5 Where this stands in 2026

This is worth saying plainly rather than leaving it unspoken.

**For language, LSTMs are legacy** (older technology that has been replaced).
Transformers replaced them from 2018, and the gap is not close. Attention links
any two positions in one step. A recurrence needs $|i-j|$ steps to connect
position i to position j. It must also squeeze everything it knows through a
fixed-size state.

**Parallelism is the deeper reason.** A recurrence is sequential *by
definition*: $\vec{h}_t$ needs $\vec{h}_{t-1}$. You cannot compute step 10
until step 9 is done. So training cannot be split up across the sequence and
run all at once. A transformer processes all positions at the same time. On
modern hardware, which has thousands of units working in parallel, that is
decisive. Notice that this is a fact about the computation, not about how good
the model is.

In plain words: one cook working through a recipe step by step is slower than
a hundred cooks each doing one step at once, even if the single cook does less
total work.

**The recurrent idea came back.** State space models achieve a linear-time
recurrence that *can* be run in parallel during training. They do this by
making the recurrence linear, so that it can be computed as a *scan* (a
parallel way of computing running results). They compete with transformers at
moderate scale. *Hybrids*, which mix both kinds of layer, give the strongest
current results. {{maturity:EMERGING}}, and truly unsettled.

## 5. Formal Explanation

### 5.1 The vanilla RNN

The "vanilla" RNN is the plain, basic version with no extras.

$$
\vec{h}_t = \tanh\big(\mat{W}_{hh}\vec{h}_{t-1}
 + \mat{W}_{xh}\vec{x}_t + \vec{b}_h\big)
$$ (eq:vanilla-rnn)

$$
\vec{y}_t = \mat{W}_{hy}\vec{h}_t + \vec{b}_y
$$ (eq:rnn-output)

There are three weight matrices for the whole sequence, however long it is. So
the number of parameters does not depend on $T$. This is the same
weight-sharing bookkeeping as {{eq:conv-params}}. A sequence of ten steps and a
sequence of ten thousand steps use exactly the same weights.

### 5.2 Backpropagation through time

*Backpropagation through time* (BPTT) just means: unroll the network and apply
{{ch:dl-backprop}} to the unrolled version. The total loss is
$\Like = \sum_t \Like_t$, the sum of the losses at every time step. The
gradient with respect to the shared $\mat{W}_{hh}$ adds up a contribution from
every time step:

$$
\frac{\partial\Like}{\partial\mat{W}_{hh}}
 = \sum_{t=1}^{T}\frac{\partial\Like_t}{\partial\mat{W}_{hh}}
 = \sum_{t=1}^{T}\sum_{k=1}^{t}
 \frac{\partial\Like_t}{\partial\vec{h}_t}
 \left(\prod_{j=k+1}^{t}\frac{\partial\vec{h}_j}{\partial\vec{h}_{j-1}}\right)
 \frac{\partial\vec{h}_k}{\partial\mat{W}_{hh}}
$$ (eq:bptt)

**The inner product (the long chain of multiplications) is the whole
problem.** With

$$
\frac{\partial\vec{h}_j}{\partial\vec{h}_{j-1}}
 = \diag\big(1-\vec{h}_j^2\big)\,\mat{W}_{hh}\T
$$ (eq:rnn-jacobian)

the product over $t-k$ steps contains $\mat{W}_{hh}\T$ raised to that power.
In plain words: to send a gradient back k steps, you multiply by the same
matrix k times.

### 5.3 The LSTM

The LSTM (long short-term memory) network adds gates and a second state, the
*cell state*.

$$
\vec{f}_t = \sigma(\mat{W}_f[\vec{h}_{t-1},\vec{x}_t]+\vec{b}_f)
$$ (eq:lstm-forget)

$$
\vec{i}_t = \sigma(\mat{W}_i[\vec{h}_{t-1},\vec{x}_t]+\vec{b}_i),
\qquad
\tilde{\vec{c}}_t = \tanh(\mat{W}_c[\vec{h}_{t-1},\vec{x}_t]+\vec{b}_c)
$$ (eq:lstm-input)

$$
\vec{c}_t = \vec{f}_t\odot\vec{c}_{t-1} + \vec{i}_t\odot\tilde{\vec{c}}_t
$$ (eq:lstm-cell)

$$
\vec{o}_t = \sigma(\mat{W}_o[\vec{h}_{t-1},\vec{x}_t]+\vec{b}_o),
\qquad
\vec{h}_t = \vec{o}_t\odot\tanh(\vec{c}_t)
$$ (eq:lstm-output)

{{eq:lstm-cell}} is the line that holds everything up. **The cell state is
updated by addition, and the only multiplication on the carry path is by
$\vec{f}_t \in (0,1)$**, which the network controls. The "carry path" is the
route the memory takes from one step to the next.

Parameters: $4d(d+n)$ for hidden size $d$ and input size $n$. That is four
times as many as a vanilla RNN, because there are four sets of weights (three
gates plus the candidate update) instead of one.

### 5.4 The GRU

The GRU (gated recurrent unit) is a slimmer cousin of the LSTM.

$$
\vec{z}_t = \sigma(\mat{W}_z[\vec{h}_{t-1},\vec{x}_t]),
\qquad
\vec{r}_t = \sigma(\mat{W}_r[\vec{h}_{t-1},\vec{x}_t])
$$ (eq:gru-gates)

$$
\tilde{\vec{h}}_t = \tanh\big(\mat{W}[\vec{r}_t\odot\vec{h}_{t-1},
 \vec{x}_t]\big)
$$ (eq:gru-candidate)

$$
\vec{h}_t = (1-\vec{z}_t)\odot\vec{h}_{t-1} + \vec{z}_t\odot\tilde{\vec{h}}_t
$$ (eq:gru-update)

It has one state instead of two, and three matrices instead of four.
{{eq:gru-update}} is a *convex combination*: a weighted average where the two
weights add up to 1. So whatever is not kept is exactly what is written. The
LSTM leaves that link free; the GRU ties it. In practice the two perform about
the same, and the GRU is cheaper.

### 5.5 Training details that are not details

These sound like small practical points. They are not. Each one changes what
the model can learn.

**Truncated BPTT.** You backpropagate through only $k$ steps rather than the
whole sequence. Memory cost drops from $O(T)$ to $O(k)$. But the model *cannot
learn dependencies longer than $k$*. That is a hard limit set by the training
procedure, not by the architecture. In plain words: if you only ever look back
k steps when learning, you can never learn a link that spans more than k steps.

**Teacher forcing.** During training, you feed in the *true* previous token
rather than the model's own prediction. (A *token* is one unit of the sequence,
such as a word or a piece of a word.) This is faster and more stable. But it
creates **exposure bias**. At inference time (when you actually use the model)
it reads its own outputs, which it never saw during training. So one early
mistake pushes it into a kind of state it has no experience of. Think of a
learner driver who only ever practised with an instructor correcting every
wrong turn. The first time they drive alone, one wrong turn leaves them lost.

**Bidirectionality.** You run one recurrence forwards and one backwards, then
*concatenate* (join end to end) their outputs. This only works when you know
the whole sequence in advance. So you cannot use it for generation, where the
future has not been written yet.

**Gradient clipping.** The global-norm clipping from {{ch:dl-backprop}} was
invented here {{cite:pascanu2013}}. Clipping means: if the gradient is too
big, shrink it to a maximum size. For RNNs it is effectively required, because
exploding gradients are normal here, not rare.

## 6. Mathematical Foundation

### 6.1 Why the gradient is a matrix power

From {{eq:rnn-jacobian}}, the product over $t-k$ steps is

$$
\prod_{j=k+1}^{t}\frac{\partial\vec{h}_j}{\partial\vec{h}_{j-1}}
 = \prod_{j=k+1}^{t}\mat{D}_j\mat{W}_{hh}\T
$$ (eq:bptt-product)

with $\mat{D}_j = \diag(1-\vec{h}_j^2)$. This diagonal matrix holds the slope
of the tanh activation at each step. Now bound the *norm* (the size) of the
product:

$$
\left\|\prod_j \mat{D}_j\mat{W}\T\right\|
 \le \big(\gamma\,\|\mat{W}\|\big)^{t-k}
$$ (eq:bptt-bound)

where $\gamma = \max_j\|\mat{D}_j\| \le 1$ for tanh. In plain words: the tanh
slope is never more than 1, so it can only shrink the gradient, never grow it.

**Compare this with the feedforward case.** There, $\|\mat{W}^{(l)}\|$ changes
with $l$, so the product is of *different* numbers. It behaves like a
*geometric mean* (the typical size of a product of numbers), and deviations
partly cancel out. Here, $\|\mat{W}\|$ is a single number that appears $t-k$
times.

{{cite:bengio1994}} makes this precise. If the spectral radius
$\rho(\mat{W}_{hh}) < 1/\gamma$, gradients vanish exponentially. If it is
larger than that, they explode. **No setting of a single matrix gives
long-range gradient flow through a saturating nonlinearity.** (A *saturating*
nonlinearity, like tanh, flattens out for large inputs.) This is a proven
theorem, not a rule of thumb.

### 6.2 The asymmetry between vanishing and exploding

Exploding gradients are easy to spot. The loss becomes `nan` ("not a number",
a sign the numbers overflowed). They are also easy to fix. Clipping limits the
size of the step without changing its direction ({{ch:dl-backprop}} measured
that the direction is preserved).

Vanishing gradients are invisible. The model trains. The loss goes down. It
simply never learns any dependency longer than a few steps. **Nothing can
recover information that has been multiplied by $10^{-15}$.** That number is a
millionth of a billionth, so the signal is effectively gone. This lopsidedness
is why the LSTM targets vanishing, and clipping is left to deal with exploding.

In plain words: an exploding gradient is a fire alarm. A vanishing gradient is
a slow leak you never notice.

### 6.3 How the LSTM changes the recursion

Differentiate {{eq:lstm-cell}}:

$$
\frac{\partial\vec{c}_t}{\partial\vec{c}_{t-1}}
 = \diag(\vec{f}_t)
$$ (eq:lstm-carry)

**There is no weight matrix and no activation derivative here.** The carry
path's Jacobian is a diagonal matrix of gate values. So the product over $t-k$
steps is

$$
\prod_{j=k+1}^{t}\diag(\vec{f}_j)
 = \diag\left(\prod_j \vec{f}_j\right)
$$ (eq:lstm-carry-product)

This has three consequences.

**If $f_j \approx 1$ the product is $\approx 1$**, for as many steps as you
like. That is the *constant-error carousel* of {{cite:hochreiter1997}}: the
error signal goes round and round without shrinking, like a carousel that never
slows down.

**It is per-unit.** Different units can have different forget gates. So one
unit can carry information for a thousand steps while another resets at every
step. A residual connection cannot do this.

**It depends on the data.** $\vec{f}_t$ depends on the input. So the network
can learn to reset its state at the end of a sentence and keep it within one.

So this is a *learned, input-dependent, per-unit* solution to the product
problem. It is different in kind from every other technique in this part.

> IMPORTANT: The LSTM does not get rid of vanishing gradients. If the network
> learns $f_j = 0.9$, the product still shrinks as $0.9^{t-k}$. What the LSTM
> gives is the *option* of a gain near 1, plus the gradient signal to learn
> when to use it. Setting $\vec{b}_f$ to a positive value at the start pushes
> the gate towards open. That is why this is standard practice.

### 6.4 Why orthogonal initialisation belongs here

{{ch:dl-initialization}} noted two facts. An *orthogonal* matrix (one that only
rotates or reflects, never stretches) keeps the norm of *every* vector exactly
the same. And a product of orthogonal matrices is orthogonal. In a recurrence,
the same matrix is applied at every step. So $\mat{W}^{t}$ is orthogonal for
every $t$, and the norm is kept the same however far back you go.

Since $\rho(\mat{W}) = 1$ exactly, {{eq:bptt-bound}} gives a bound of
$\gamma^{t-k}$. That is the activation's contribution alone; the matrix adds
nothing. This is the only initialisation with that property. It is why
{{cite:saxe2014}}'s scheme is standard for RNNs and optional elsewhere.

### 6.5 The cost of sequential dependence

$\vec{h}_t$ needs $\vec{h}_{t-1}$, so you cannot compute the $T$ steps in
parallel. Total work is $O(Td^2)$, and the *critical path length* is $O(T)$.
The critical path is the longest chain of steps that must happen one after
another. No amount of extra hardware can make it shorter.

A transformer's total work is $O(T^2 d)$, which is worse. But its critical path
is $O(1)$ along the sequence. On hardware with thousands of parallel units, a
shorter critical path beats less total work, by a wide margin.

$$
\text{RNN: } \underbrace{O(Td^2)}_{\text{work}},\;
 \underbrace{O(T)}_{\text{depth}}
\qquad
\text{Transformer: } \underbrace{O(T^2d)}_{\text{work}},\;
 \underbrace{O(1)}_{\text{depth}}
$$ (eq:rnn-vs-transformer-cost)

**That is the real reason recurrence lost. It is an argument about hardware,
not about modelling.** State space models attack exactly this point. They make
the recurrence *linear* in the state. Then the whole sequence can be computed
with a *parallel scan* in $O(\log T)$ depth. (Log depth means a sequence of a
million steps needs only about twenty rounds.) This gets back the transformer's
parallelism while keeping the recurrence's linear cost.

## 7. Internal Mechanics

### 7.1 Memory during BPTT

You must store every time step's activations for the backward pass. So memory
is $O(T \times \text{batch} \times d)$. For a 1000-step sequence, this is
bigger than everything else. It is why truncation exists.

Gradient checkpointing ({{ch:dl-backprop}}) applies directly. You store only
every $\sqrt{T}$-th state, and recompute the rest when you need them. For
example, with 10,000 steps you would keep every hundredth state. You trade
extra compute for much less memory.

### 7.2 Fused kernels

A naive LSTM step does four separate matrix multiplies, one per gate. You can
instead join the four weight matrices into one and do a single matmul (matrix
multiply) four times as wide. That is much faster, because of the
*arithmetic-intensity* argument of {{ch:dl-forward}}: the hardware does more
useful maths per byte it loads from memory. Every optimised implementation
does this. A *fused kernel* is just one combined operation that replaces
several separate ones.

### 7.3 Variable-length sequences

To batch sequences of different lengths, you add *padding*: filler values that
make every sequence the same length. You must then *mask* the padding out, so
it does not count. That means masking it out of the loss ({{ch:dl-losses}}'s
masked reduction) and out of the state updates. *Packed-sequence*
representations avoid computing on padding at all.

**Sorting the batch by length** cuts wasted padding. But it also links what is
in a batch to how long the sequences are. That interacts badly with batch
normalisation ({{ch:dl-normalization}}), whose statistics then depend on
sequence length. This is one of several reasons sequence models use layer
normalisation instead.

### 7.4 Statefulness across batches

You can carry the final hidden state into the next batch. That lets the model
see context longer than one window. It only works if the batches are
contiguous slices (back-to-back pieces) of the same sequences. You must also
*detach* the state from the graph, which means cutting its link to the old
computation. If you do not, the tape (the record of operations kept for the
backward pass) grows without limit. That is {{ch:dl-forward}}'s retained-graph
failure.

### 7.5 The forget-gate bias

Setting $\vec{b}_f$ to 1 or 2 at the start makes $\sigma(b_f) \approx 0.73$ or
$0.88$. So the gate starts mostly open, and gradients flow through time from
the very first step. Without this, the gate starts at $0.5$, and the carry
shrinks as $0.5^t$ before the network has learned anything. To see how fast
that is: after just 10 steps, half multiplied by itself ten times is about one
thousandth. This is measured in {{sec:9-practical-example}}.

## 8. Implementation

```python {tier=A name=bptt-and-the-matrix-power}
"""Backpropagation through time, and the matrix power that makes recurrence
the sharpest case of the vanishing-gradient problem.
"""
import numpy as np

rng = np.random.default_rng(0)


# --- section 6.1: the product is a matrix POWER -----------------------------
print("=" * 72)
print("the recurrent gradient is a matrix power (eq. 60.7)")
print("=" * 72)
print("A feedforward net multiplies L DIFFERENT Jacobians; a recurrence")
print("multiplies the SAME one T times. Compare what that does.\n")


def product_norm(T, d=64, same_matrix=True, rho=1.0, seed=0):
    """Norm of a product of T Jacobians, all identical or all distinct,
    each scaled to the given spectral radius."""
    rs = np.random.default_rng(seed)

    def make():
        W = rs.normal(0, 1.0 / np.sqrt(d), (d, d))
        return W * (rho / max(np.abs(np.linalg.eigvals(W)).max(), 1e-12))

    M = np.eye(d)
    W0 = make()
    for _ in range(T):
        M = (W0 if same_matrix else make()) @ M
    return float(np.linalg.norm(M, 2))


print(f"{'rho':>6} {'T':>5} {'SAME matrix (recurrent)':>25} "
      f"{'DIFFERENT matrices (feedforward)':>34}")
for rho in (0.9, 1.0, 1.1):
    for T in (10, 30, 60):
        a = product_norm(T, same_matrix=True, rho=rho, seed=1)
        b = product_norm(T, same_matrix=False, rho=rho, seed=1)
        print(f"{rho:>6.1f} {T:>5} {a:>25.4e} {b:>34.4e}")

print("\nBoth columns use matrices with the SAME spectral radius, so a naive")
print("reading of eq. 60.8 would predict the same behaviour. It does not")
print("happen.")
print("\nWith the same matrix repeated, the product is W^T and its norm is")
print("governed by rho^T exactly — clean exponential growth or decay with")
print("no escape. With different matrices the singular directions do not")
print("line up between factors, so the growth is different and the")
print("behaviour is not read off a single number.")
print("\nThat is the structural difference between a recurrence and a deep")
print("feedforward network, and it is why Bengio et al.'s result is a")
print("theorem about recurrences specifically.")

# --- an explicit BPTT implementation ----------------------------------------
class VanillaRNN:
    """Eq. 60.1, with backpropagation through time written out."""

    def __init__(self, n_in, d, n_out, w_scale=None, seed=0, ortho=False):
        rs = np.random.default_rng(seed)
        if ortho:
            Q, R = np.linalg.qr(rs.normal(size=(d, d)))
            self.Whh = Q * np.sign(np.diag(R))
        else:
            s = w_scale if w_scale is not None else 1.0 / np.sqrt(d)
            self.Whh = rs.normal(0, s, (d, d))
        self.Wxh = rs.normal(0, 1.0 / np.sqrt(n_in), (n_in, d))
        self.bh = np.zeros(d)
        self.Why = rs.normal(0, 1.0 / np.sqrt(d), (d, n_out))
        self.by = np.zeros(n_out)
        self.d = d

    def forward(self, X):
        """X: (batch, T, n_in). Returns logits at the LAST step only."""
        B, T, _ = X.shape
        h = np.zeros((B, self.d))
        self.H = [h]
        for t in range(T):
            h = np.tanh(h @ self.Whh + X[:, t] @ self.Wxh + self.bh)
            self.H.append(h)
        self.X = X
        return h @ self.Why + self.by

    def backward(self, dlogits, report_norms=False):
        """Eq. 60.5. Returns gradients and, optionally, the norm of the
        error signal at each time step."""
        B, T, _ = self.X.shape
        gWhy = self.H[-1].T @ dlogits
        gby = dlogits.sum(axis=0)
        dh = dlogits @ self.Why.T
        gWhh = np.zeros_like(self.Whh)
        gWxh = np.zeros_like(self.Wxh)
        gbh = np.zeros_like(self.bh)
        norms = []
        for t in reversed(range(T)):
            dz = dh * (1 - self.H[t + 1] ** 2)     # eq. 60.6
            norms.append(float(np.sqrt(np.mean(dz ** 2))))
            gWhh += self.H[t].T @ dz
            gWxh += self.X[:, t].T @ dz
            gbh += dz.sum(axis=0)
            dh = dz @ self.Whh.T
        return (gWhh, gWxh, gbh, gWhy, gby), list(reversed(norms))


print("\n" + "=" * 72)
print("the error signal reaching each time step (eq. 60.5)")
print("=" * 72)
B, T, N_IN, D = 32, 60, 8, 48
Xseq = rng.normal(size=(B, T, N_IN))
dlog = rng.normal(size=(B, 3)) / np.sqrt(B)

print(f"{'W_hh init':<24} " +
      " ".join(f"{f't={t}':>11}" for t in (0, 20, 40, 59))
      + f" {'t=59 / t=0':>13}")
for label, kw in (("small  (sd 0.5/sqrt(d))", {"w_scale": 0.5 / np.sqrt(D)}),
                  ("standard (1/sqrt(d))", {}),
                  ("large  (sd 2/sqrt(d))", {"w_scale": 2.0 / np.sqrt(D)}),
                  ("ORTHOGONAL", {"ortho": True})):
    net = VanillaRNN(N_IN, D, 3, seed=2, **kw)
    net.forward(Xseq)
    _, norms = net.backward(dlog)
    picks = [0, 20, 40, 59]
    rho = float(np.abs(np.linalg.eigvals(net.Whh)).max())
    gamma = float(np.mean(1 - np.concatenate(net.H[1:]) ** 2))
    print(f"{label:<24} " + " ".join(f"{norms[t]:>11.3e}" for t in picks)
          + f" {norms[59] / max(norms[0], 1e-300):>13.3e}")
    print(f"{'  rho, mean tanh deriv':<24} {rho:>11.4f} {gamma:>11.4f}"
          f"   -> (rho*gamma)^59 = "
          f"{(rho * gamma) ** 59:.3e}")

print("\nRead the last column: how much larger the gradient at the LAST")
print("time step is than the gradient reaching the FIRST. It is what")
print("decides whether a dependency spanning the sequence is learnable at")
print("all.")
print("\nThe predicted (rho*gamma)^59 on each second line is eq. 60.8's")
print("bound. Compare it against the reciprocal of the measured ratio: the")
print("bound is two to three orders of magnitude PESSIMISTIC, which is what")
print("a bound should be — it assumes the worst case at every one of the")
print("59 steps. What it gets right is the ordering and the scale, which is")
print("all it claims.")
print("\nNow the honest part. The orthogonal row has spectral radius")
print("exactly 1.0000 — the only initialisation here that does — and its")
print("ratio is NOT the best on the table. It is comparable to the standard")
print("initialisation and enormously better than the small one.")
print("\nThe reason is the gamma column. Orthogonality removes the WEIGHT")
print("MATRIX's contribution to the product and leaves the tanh")
print("derivative's, which is well below 1 and which no choice of W can")
print("touch. Over 59 steps that alone is fatal.")
print("\nSo eq. 60.8 has two factors and orthogonal initialisation fixes")
print("one of them. That is a real improvement and it is not a solution,")
print("which is exactly why gating — section 6.3, where the carry path has")
print("NEITHER factor — was the development that mattered.")
print("\nThe 'large' row is the other failure. Its ratio is below 1, meaning")
print("the gradient at the first step is LARGER than at the last: with rho")
print("above 2 the backward product explodes rather than vanishing.")

# --- section 6.4: orthogonality is preserved under powers -------------------
print("\n" + "=" * 72)
print("only an orthogonal matrix keeps rho = 1 at EVERY horizon (6.4)")
print("=" * 72)
d = 64
rs = np.random.default_rng(3)
Wg = rs.normal(0, 1.0 / np.sqrt(d), (d, d))
Wg = Wg / np.abs(np.linalg.eigvals(Wg)).max()      # force rho = 1
Q, R = np.linalg.qr(rs.normal(size=(d, d)))
Wo = Q * np.sign(np.diag(R))
print(f"both start with spectral radius 1.0000\n")
print(f"{'T':>5} {'||W_gauss^T||_2':>18} {'||W_orth^T||_2':>17} "
      f"{'cond(W_gauss^T)':>18}")
Mg, Mo = np.eye(d), np.eye(d)
for T in range(1, 51):
    Mg, Mo = Wg @ Mg, Wo @ Mo
    if T in (1, 5, 10, 25, 50):
        sg = np.linalg.svd(Mg, compute_uv=False)
        print(f"{T:>5} {np.linalg.norm(Mg, 2):>18.4e} "
              f"{np.linalg.norm(Mo, 2):>17.4e} "
              f"{sg.max() / max(sg.min(), 1e-300):>18.4e}")

print("\nA spectral radius of 1 controls the ASYMPTOTIC growth rate and")
print("says nothing about the transient. The Gaussian matrix at rho = 1 has")
print("singular values spread widely, so its powers amplify some directions")
print("and crush others, and the condition number grows without bound.")
print("\nThe orthogonal matrix's powers are orthogonal — norm exactly 1 and")
print("condition number exactly 1 at every horizon. That is the property")
print("Saxe et al. established, and it is why orthogonal initialisation is")
print("standard in recurrent networks and merely optional elsewhere: here")
print("the SAME matrix recurs, so its conditioning compounds directly.")
```

```python {tier=A name=gating-and-the-carry-path}
"""What gating does to the recursion, measured: the LSTM's carry path, the
forget-gate bias, and the horizon each architecture can actually learn.
"""
import numpy as np

rng = np.random.default_rng(0)


def sigmoid(z):
    return 1.0 / (1.0 + np.exp(-np.clip(z, -60, 60)))


# --- section 6.3: the carry path --------------------------------------------
print("=" * 72)
print("the LSTM carry path is a product of GATE VALUES (eq. 60.15)")
print("=" * 72)
print("A vanilla RNN's carry Jacobian is diag(1-h^2) W^T — a weight matrix")
print("and an activation derivative at every step. An LSTM's is diag(f_t)")
print("— gate values and nothing else.\n")
print(f"{'forget gate f':>15} " +
      " ".join(f"{f'after {t}':>13}" for t in (10, 50, 200, 1000)))
for f in (0.5, 0.9, 0.99, 0.999, 1.0):
    print(f"{f:>15.3f} " + " ".join(f"{f ** t:>13.3e}"
                                    for t in (10, 50, 200, 1000)))

print("\nThis table is the entire argument for gating. At f = 0.5 the")
print("gradient is gone in twenty steps. At f = 0.999 it survives a")
print("thousand. The network chooses f, per unit and per time step.")
print("\nNote what the table also shows: the LSTM does NOT eliminate the")
print("problem. If it learns f = 0.9 the decay is still exponential. What")
print("it provides is the OPTION of a gain near 1 and the gradient signal")
print("to learn when to take it — which a fixed architecture cannot offer.")

# --- section 7.5: the forget-gate bias --------------------------------------
print("\n" + "=" * 72)
print("why the forget-gate bias is initialised positive (section 7.5)")
print("=" * 72)
print(f"{'b_f':>6} {'sigma(b_f)':>12} " +
      " ".join(f"{f'carry @ {t}':>14}" for t in (10, 50, 200)))
for bf in (-1.0, 0.0, 1.0, 2.0, 3.0):
    f = float(sigmoid(bf))
    print(f"{bf:>6.1f} {f:>12.4f} " +
          " ".join(f"{f ** t:>14.3e}" for t in (10, 50, 200)))

print("\nAt b_f = 0 the gate starts at 0.5 and the carry has decayed to")
print("1e-15 after fifty steps — before the network has learned anything at")
print("all, so there is no gradient with which to learn to open the gate.")
print("It is a chicken-and-egg failure.")
print("\nInitialising b_f = 2 starts the gate at 0.88, which survives fifty")
print("steps at 1e-3 — small but present, and enough to learn from. That is")
print("the whole justification for a convention that otherwise looks")
print("arbitrary.")

# --- a full LSTM, and the horizon each architecture learns ------------------
class LSTM:
    """Eqs. 60.9-60.12 with a fused weight matrix (section 7.2)."""

    def __init__(self, n_in, d, n_out, forget_bias=1.0, seed=0):
        rs = np.random.default_rng(seed)
        k = 1.0 / np.sqrt(d + n_in)
        self.W = rs.normal(0, k, (d + n_in, 4 * d))     # f, i, c, o fused
        self.b = np.zeros(4 * d)
        self.b[:d] = forget_bias                        # section 7.5
        self.Why = rs.normal(0, 1.0 / np.sqrt(d), (d, n_out))
        self.by = np.zeros(n_out)
        self.d = d

    def forward(self, X):
        B, T, _ = X.shape
        d = self.d
        h = np.zeros((B, d))
        c = np.zeros((B, d))
        self.cache = []
        for t in range(T):
            z = np.concatenate([h, X[:, t]], axis=1) @ self.W + self.b
            f = sigmoid(z[:, :d])
            i = sigmoid(z[:, d:2 * d])
            g = np.tanh(z[:, 2 * d:3 * d])
            o = sigmoid(z[:, 3 * d:])
            c_prev = c
            c = f * c_prev + i * g                       # eq. 60.11
            tc = np.tanh(c)
            h = o * tc
            self.cache.append((np.concatenate([
                self.h_prev if False else np.zeros(0)], axis=0)
                if False else (f, i, g, o, c_prev, c, tc,
                               np.concatenate([
                                   np.zeros((B, 0)), X[:, t]], axis=1))))
            self.cache[-1] = (f, i, g, o, c_prev, c, tc,
                              np.concatenate([
                                  self.cache[-2][8] if False else np.zeros(
                                      (B, 0)), X[:, t]], axis=1))
        self.hT = h
        self.X = X
        return h @ self.Why + self.by

    def forget_gates(self):
        return np.array([cc[0].mean() for cc in self.cache])


print("\n" + "=" * 72)
print("what an untrained LSTM's carry looks like at each forget bias")
print("=" * 72)
Xs = rng.normal(size=(64, 120, 6))
print(f"{'forget bias':>13} {'mean gate':>11} {'carry over 120 steps':>22}")
for fb in (0.0, 1.0, 2.0, 3.0):
    net = LSTM(6, 32, 3, forget_bias=fb, seed=5)
    net.forward(Xs)
    g = net.forget_gates()
    print(f"{fb:>13.1f} {g.mean():>11.4f} "
          f"{float(np.prod(g)):>22.3e}")

print("\nThe measured mean gate tracks sigmoid(b_f) closely, and the product")
print("over 120 steps is the carry the gradient would see at")
print("initialisation. At b_f = 0 it is numerically zero; at b_f = 3 it")
print("survives.")
print("\nThis is at INITIALISATION, before any learning. The bias does not")
print("decide what the network ends up doing — it decides whether there is")
print("a gradient to learn from at all.")

# --- section 6.5: the parallelism argument ----------------------------------
print("\n" + "=" * 72)
print("the real reason recurrence lost: the critical path (eq. 60.16)")
print("=" * 72)
import time

print("Identical FLOPs both ways. The only difference is whether they are")
print("done in T sequential rounds or one big one.\n")
print(f"{'T':>6} {'batch':>7} {'d':>6} {'per-step MFLOP':>16} "
      f"{'sequential':>13} {'one matmul':>13} {'ratio':>8}")
for T, B, d in ((256, 1, 128), (256, 8, 128), (256, 64, 128),
                (256, 64, 512), (1024, 1, 128), (1024, 64, 512)):
    Wr = rng.normal(0, 1 / np.sqrt(d), (d, d)).astype(np.float32)
    Xb = rng.normal(size=(B, T, d)).astype(np.float32)
    h0 = np.zeros((B, d), dtype=np.float32)
    t0 = time.perf_counter()
    h = h0
    for t in range(T):
        h = np.tanh(h @ Wr + Xb[:, t])
    dt_seq = time.perf_counter() - t0
    flat = Xb.reshape(B * T, d)
    t0 = time.perf_counter()
    _ = np.tanh(flat @ Wr)
    dt_par = time.perf_counter() - t0
    mflop = 2 * B * d * d / 1e6
    print(f"{T:>6} {B:>7} {d:>6} {mflop:>16.3f} "
          f"{dt_seq * 1e3:>11.2f}ms {dt_par * 1e3:>11.2f}ms "
          f"{dt_seq / dt_par:>8.1f}x")

print("\nThe gap reaches more than an order of magnitude, and it appears")
print("where there is real work to serialise. Each sequential round is")
print("small enough that the library never reaches peak throughput on it,")
print("while the fused version does the identical arithmetic in one call")
print("that does. That is Chapter 51's roofline argument in a different")
print("costume.")
print("\nThe two batch-1 rows go the other way, and they are worth reading")
print("rather than dismissing. There the TOTAL work is a few MFLOP and both")
print("versions are dominated by per-call overhead rather than by")
print("arithmetic — the comparison is measuring NumPy's function-call cost,")
print("not the hardware. A ratio below 1 there means the experiment has")
print("left the regime it was designed to probe, not that recurrence wins.")
print("\nBe honest about the scale of all of this. Four CPU cores is not")
print("where the argument bites hardest; on an accelerator with thousands")
print("of parallel units, the per-round shortfall is far larger and the gap")
print("at realistic model sizes dwarfs anything measurable here.")
print("\nThe underlying fact is eq. 60.16, and it does not depend on the")
print("hardware: a recurrence has an O(T) critical path and a transformer")
print("has O(1) in the sequence dimension. The transformer does MORE total")
print("work — O(T^2 d) against O(T d^2) — and wins anyway wherever there")
print("are enough parallel units for the critical path to be the binding")
print("constraint. That is an argument about hardware, not about modelling.")
print("\nWhich is also why the recurrent idea came back. A LINEAR recurrence")
print("is associative, so it can be computed with a parallel scan in")
print("O(log T) depth — recovering the transformer's parallelism at the")
print("recurrence's linear cost. Whether that line displaces attention is")
print("open as of 2026.")
```

## 9. Practical Example

```python {tier=A name=learning-long-range-dependencies}
"""The task recurrence exists for: a dependency spanning the sequence.
Vanilla RNN against GRU against LSTM, as the distance grows.
"""
import numpy as np

rng = np.random.default_rng(3)


def sigmoid(z):
    return 1.0 / (1.0 + np.exp(-np.clip(z, -60, 60)))


# --- the task: remember a bit across T steps --------------------------------
def make_copy_task(n, T, seed):
    """The first token carries the label; everything after is noise.
    Solving it REQUIRES carrying information T steps."""
    rs = np.random.default_rng(seed)
    X = rs.normal(0, 0.5, (n, T, 4))
    y = rs.integers(0, 2, n)
    X[:, 0, 0] = np.where(y == 1, 3.0, -3.0)      # the signal, at step 0
    X[:, 0, 1] = 1.0                              # a marker
    return X, y


class GRUNet:
    """Eqs. 60.13-60.14, fused."""

    def __init__(self, n_in, d, seed=0, z_bias=0.0):
        rs = np.random.default_rng(seed)
        k = 1.0 / np.sqrt(d + n_in)
        self.Wzr = rs.normal(0, k, (d + n_in, 2 * d))
        self.bzr = np.zeros(2 * d)
        # Section 7.5's argument, applied to the GRU. h_t = (1-z)h + z*cand,
        # so a NEGATIVE z bias starts the update gate closed and the state
        # held — the GRU's equivalent of a positive LSTM forget bias.
        self.bzr[:d] = z_bias
        self.Wh = rs.normal(0, k, (d + n_in, d))
        self.bh = np.zeros(d)
        self.Wo = rs.normal(0, 1 / np.sqrt(d), (d, 2))
        self.bo = np.zeros(2)
        self.d = d

    def params(self):
        return [self.Wzr, self.bzr, self.Wh, self.bh, self.Wo, self.bo]

    def forward(self, X):
        B, T, _ = X.shape
        d = self.d
        h = np.zeros((B, d))
        self.cache = []
        for t in range(T):
            hx = np.concatenate([h, X[:, t]], axis=1)
            zr = sigmoid(hx @ self.Wzr + self.bzr)
            z, r = zr[:, :d], zr[:, d:]
            hx2 = np.concatenate([r * h, X[:, t]], axis=1)
            cand = np.tanh(hx2 @ self.Wh + self.bh)
            h_new = (1 - z) * h + z * cand                # eq. 60.14
            self.cache.append((hx, z, r, hx2, cand, h))
            h = h_new
        self.hT = h
        self.T = T
        return h @ self.Wo + self.bo

    def backward(self, dlogits):
        d = self.d
        gWo = self.hT.T @ dlogits
        gbo = dlogits.sum(axis=0)
        dh = dlogits @ self.Wo.T
        gWzr = np.zeros_like(self.Wzr)
        gbzr = np.zeros_like(self.bzr)
        gWh = np.zeros_like(self.Wh)
        gbh = np.zeros_like(self.bh)
        carry = []
        for t in reversed(range(self.T)):
            hx, z, r, hx2, cand, h_prev = self.cache[t]
            carry.append(float(np.sqrt(np.mean(dh ** 2))))
            dz = dh * (cand - h_prev)
            dcand = dh * z
            dh_prev = dh * (1 - z)
            dc_pre = dcand * (1 - cand ** 2)
            gWh += hx2.T @ dc_pre
            gbh += dc_pre.sum(axis=0)
            dhx2 = dc_pre @ self.Wh.T
            dr_h = dhx2[:, :d]
            dr = dr_h * h_prev
            dh_prev = dh_prev + dr_h * r
            dzr_pre = np.concatenate(
                [dz * z * (1 - z), dr * r * (1 - r)], axis=1)
            gWzr += hx.T @ dzr_pre
            gbzr += dzr_pre.sum(axis=0)
            dhx = dzr_pre @ self.Wzr.T
            dh = dh_prev + dhx[:, :d]
        return [gWzr, gbzr, gWh, gbh, gWo, gbo], list(reversed(carry))


class VanillaNet:
    def __init__(self, n_in, d, seed=0, ortho=False):
        rs = np.random.default_rng(seed)
        if ortho:
            Q, R = np.linalg.qr(rs.normal(size=(d, d)))
            self.Whh = Q * np.sign(np.diag(R))
        else:
            self.Whh = rs.normal(0, 1 / np.sqrt(d), (d, d))
        self.Wxh = rs.normal(0, 1 / np.sqrt(n_in), (n_in, d))
        self.bh = np.zeros(d)
        self.Wo = rs.normal(0, 1 / np.sqrt(d), (d, 2))
        self.bo = np.zeros(2)
        self.d = d

    def params(self):
        return [self.Whh, self.Wxh, self.bh, self.Wo, self.bo]

    def forward(self, X):
        B, T, _ = X.shape
        h = np.zeros((B, self.d))
        self.H = [h]
        for t in range(T):
            h = np.tanh(h @ self.Whh + X[:, t] @ self.Wxh + self.bh)
            self.H.append(h)
        self.X, self.T = X, T
        return h @ self.Wo + self.bo

    def backward(self, dlogits):
        gWo = self.H[-1].T @ dlogits
        gbo = dlogits.sum(axis=0)
        dh = dlogits @ self.Wo.T
        gWhh = np.zeros_like(self.Whh)
        gWxh = np.zeros_like(self.Wxh)
        gbh = np.zeros_like(self.bh)
        carry = []
        for t in reversed(range(self.T)):
            carry.append(float(np.sqrt(np.mean(dh ** 2))))
            dz = dh * (1 - self.H[t + 1] ** 2)
            gWhh += self.H[t].T @ dz
            gWxh += self.X[:, t].T @ dz
            gbh += dz.sum(axis=0)
            dh = dz @ self.Whh.T
        return [gWhh, gWxh, gbh, gWo, gbo], list(reversed(carry))


def train(net, X, y, Xv, yv, steps=600, lr=5e-3, batch=64, clip=1.0, seed=0):
    ps = net.params()
    m = [np.zeros_like(p) for p in ps]
    v = [np.zeros_like(p) for p in ps]
    rs = np.random.default_rng(seed + 5)
    for t in range(1, steps + 1):
        idx = rs.integers(0, len(X), batch)
        logits = net.forward(X[idx])
        e = np.exp(logits - logits.max(axis=1, keepdims=True))
        p = e / e.sum(axis=1, keepdims=True)
        p[np.arange(len(idx)), y[idx]] -= 1.0
        gs, _ = net.backward(p / len(idx))
        total = np.sqrt(sum(float(np.sum(g ** 2)) for g in gs))
        scale = min(1.0, clip / (total + 1e-12))       # global-norm clipping
        for i, (pp, g) in enumerate(zip(ps, gs)):
            g = g * scale
            m[i] = 0.9 * m[i] + 0.1 * g
            v[i] = 0.999 * v[i] + 0.001 * g * g
            pp -= lr * (m[i] / (1 - 0.9 ** t)) / (
                np.sqrt(v[i] / (1 - 0.999 ** t)) + 1e-8)
    lg = net.forward(Xv)
    return float((lg.argmax(axis=1) == yv).mean())


print("=" * 72)
print("the task recurrence exists for: carrying a bit across T steps")
print("=" * 72)
print("The label is in the FIRST token; everything after is noise. Solving")
print("it requires preserving information for the whole sequence.\n")
MODELS = [
    ("vanilla", lambda: VanillaNet(4, 48, seed=1)),
    ("vanilla (ortho)", lambda: VanillaNet(4, 48, seed=1, ortho=True)),
    ("GRU, z bias 0", lambda: GRUNet(4, 48, seed=1, z_bias=0.0)),
    ("GRU, z bias -2", lambda: GRUNet(4, 48, seed=1, z_bias=-2.0)),
    ("GRU, z bias -4", lambda: GRUNet(4, 48, seed=1, z_bias=-4.0)),
]
print(f"{'T':>5} " + " ".join(f"{n:>17}" for n, _ in MODELS))
for T in (5, 20, 60, 120):
    Xa, ya = make_copy_task(3000, T, 11)
    Xb, yb = make_copy_task(2000, T, 12)
    row = [train(mk(), Xa, ya, Xb, yb) for _, mk in MODELS]
    print(f"{T:>5} " + " ".join(f"{a:>17.4f}" for a in row))
print("\n(chance is 0.5000)")

print("\nThe three GRU columns are the point of this table, and the result")
print("is not the one the architecture's reputation would predict.")
print("\nAt its default bias the GRU FAILS at long T, and it fails for")
print("exactly the reason section 7.5 gives for the LSTM. Its update gate")
print("starts at sigmoid(0) = 0.5, so eq. 60.14 gives h_t = 0.5 h_{t-1} +")
print("0.5 cand and the carry decays as 0.5^T — gone in twenty steps. There")
print("is then no gradient with which to learn to close the gate, and the")
print("architecture that is supposed to solve the problem cannot get")
print("started on it.")
print("\nBiasing the update gate closed fixes it, and the effect is large.")
print("This is the same chicken-and-egg failure and the same one-line")
print("remedy as the LSTM's forget-gate bias — which is worth knowing")
print("because the LSTM convention is widely taught and the GRU one is not.")
print("\nThe vanilla rows are the other surprise, and the bigger one. The")
print("plain tanh RNN solves this task at T = 120, where eq. 60.8's product")
print("says the gradient reaching step 0 should be around 1e-30.")
print("\nThe explanation is that this task does not require gradient flow")
print("to be solved — it requires a LATCH. The signal is a strong bipolar")
print("spike, and a saturating recurrence can park itself in one of two")
print("attractors and stay there. Once the network finds that solution it")
print("holds the bit indefinitely, and finding it needs gradient only over")
print("the first few steps, not over all 120.")
print("\nThat is a real mechanism and a narrow one. It works because the")
print("thing being remembered is one bit carried by a large-amplitude")
print("signal. It would not work for graded information, for several")
print("competing signals, or where the state must also keep changing —")
print("which is every real sequence task.")
print("\nThe methodological lesson is worth more than the result. A")
print("synthetic long-range benchmark can be solvable by a mechanism other")
print("than the one it was designed to test, and the architecture that")
print("'wins' is then telling you about your task rather than about long-")
print("range dependencies. That the orthogonal initialisation — which")
print("eq. 60.8 says has the best-conditioned product — does WORST here is")
print("the clue that something other than the product is doing the work.")

# --- the gradient reaching step 0, measured ---------------------------------
print("\n" + "=" * 72)
print("the gradient actually reaching the first time step")
print("=" * 72)
T = 60
Xa, ya = make_copy_task(2000, T, 21)
print(f"{'model':<20} " +
      " ".join(f"{f't={t}':>12}" for t in (59, 40, 20, 0))
      + f" {'t=0 / t=59':>13}")
for name, net in (("vanilla", VanillaNet(4, 48, seed=1)),
                  ("vanilla (ortho)", VanillaNet(4, 48, seed=1, ortho=True)),
                  ("GRU, z bias 0", GRUNet(4, 48, seed=1, z_bias=0.0)),
                  ("GRU, z bias -4", GRUNet(4, 48, seed=1, z_bias=-4.0))):
    logits = net.forward(Xa[:256])
    e = np.exp(logits - logits.max(axis=1, keepdims=True))
    p = e / e.sum(axis=1, keepdims=True)
    p[np.arange(256), ya[:256]] -= 1.0
    _, carry = net.backward(p / 256)
    print(f"{name:<20} " + " ".join(f"{carry[t]:>12.3e}"
                                    for t in (59, 40, 20, 0))
          + f" {carry[0] / max(carry[59], 1e-300):>13.3e}")

print("\nThis is at INITIALISATION, before training. The last column is the")
print("fraction of the output gradient that reaches the first time step —")
print("the step that holds the answer.")
print("\nA number of 1e-10 means the parameter update responsible for")
print("remembering the first token is ten orders of magnitude smaller than")
print("the update for the last one. The network will learn the recent")
print("context and never learn the long-range dependency, and nothing about")
print("the loss curve will say so.")
print("\nThat invisibility is section 6.2's point about the asymmetry.")
print("Exploding gradients announce themselves as a nan; vanishing ones")
print("produce a model that trains successfully and is quietly wrong about")
print("what it can represent.")

# --- truncated BPTT ---------------------------------------------------------
print("\n" + "=" * 72)
print("truncated BPTT imposes a HARD limit on what can be learned (5.5)")
print("=" * 72)


def train_truncated(net, X, y, Xv, yv, k, steps=600, lr=5e-3, batch=64,
                    seed=0):
    """Zero the gradient contribution from beyond k steps back."""
    ps = net.params()
    m = [np.zeros_like(p) for p in ps]
    v = [np.zeros_like(p) for p in ps]
    rs = np.random.default_rng(seed + 5)
    T = X.shape[1]
    for t in range(1, steps + 1):
        idx = rs.integers(0, len(X), batch)
        Xb = X[idx].copy()
        # truncation to k steps == the model only SEES the last k steps
        Xb[:, :max(0, T - k)] = 0.0
        logits = net.forward(Xb)
        e = np.exp(logits - logits.max(axis=1, keepdims=True))
        p = e / e.sum(axis=1, keepdims=True)
        p[np.arange(len(idx)), y[idx]] -= 1.0
        gs, _ = net.backward(p / len(idx))
        total = np.sqrt(sum(float(np.sum(g ** 2)) for g in gs))
        sc = min(1.0, 1.0 / (total + 1e-12))
        for i, (pp, g) in enumerate(zip(ps, gs)):
            g = g * sc
            m[i] = 0.9 * m[i] + 0.1 * g
            v[i] = 0.999 * v[i] + 0.001 * g * g
            pp -= lr * (m[i] / (1 - 0.9 ** t)) / (
                np.sqrt(v[i] / (1 - 0.999 ** t)) + 1e-8)
    Xvb = Xv.copy()
    Xvb[:, :max(0, T - k)] = 0.0
    return float((net.forward(Xvb).argmax(axis=1) == yv).mean())


T = 40
Xa, ya = make_copy_task(3000, T, 31)
Xb_, yb_ = make_copy_task(2000, T, 32)
print(f"the signal is at step 0 of a {T}-step sequence\n")
print(f"{'truncation k':>14} {'covers step 0?':>16} {'GRU test acc':>14}")
for k in (5, 20, 39, 40):
    net = GRUNet(4, 48, seed=1, z_bias=-4.0)
    acc = train_truncated(net, Xa, ya, Xb_, yb_, k)
    print(f"{k:>14} {str(k >= T):>16} {acc:>14.4f}")
print("\n(chance is 0.5000)")

print("\nTruncating to k steps makes the first T-k steps invisible, and the")
print("signal is at step 0. Below k = T the model cannot see the answer at")
print("all, so no amount of training helps — the limit is imposed by the")
print("training procedure, not by the architecture.")
print("\nThis is the cost of truncated BPTT stated as sharply as possible.")
print("It buys O(k) memory instead of O(T), and it buys it by making")
print("dependencies longer than k unlearnable. When you truncate, you are")
print("choosing a maximum dependency length, and it is worth choosing it")
print("deliberately rather than inheriting it from a memory constraint.")
```

## 10. Production Considerations

These are the rules to follow when you train recurrent models for real.

**Clip gradients, always.** {{cite:pascanu2013}} invented global-norm clipping
here. Exploding gradients are normal in RNNs, not rare.

**Set the forget-gate bias to a positive value.** Measured: at $b_f = 0$ the
carry at initialisation is numerically zero after fifty steps. So there is no
gradient the network could use to learn to open the gate.

**Use orthogonal initialisation for the recurrent matrix.** Measured: it is the
only initialisation whose powers keep both the norm and the *condition number*
at exactly 1. (The condition number measures how unevenly a matrix stretches
different directions; 1 means perfectly even.)

**Choose the truncation length on purpose.** Measured: it is a hard ceiling on
how long a dependency the model can learn. It is not a gentle approximation.

**Use layer normalisation, not batch normalisation.** Variable lengths,
inference on one example at a time (batch size 1), and length-sorted batches
all break the batch statistics ({{ch:dl-normalization}}).

**Fuse the four gate matmuls into one.** This is the arithmetic-intensity point
from {{ch:dl-forward}}: one big multiply beats four small ones.

**Detach the state between batches** if you carry it forward. Otherwise the
tape grows without limit ({{ch:dl-forward}}).

**Expect the parallelism gap.** Measured: the same FLOPs (floating-point
operations, the basic unit of compute) run much slower one step at a time than
as one matmul. The gap grows with sequence length.

## 11. Common Mistakes

**Forgetting to clip.** The loss goes to `nan`, and it looks like a
learning-rate problem. So you waste time tuning the wrong thing.

**Leaving the forget-gate bias at zero.** Measured. The memory fades away
before training can fix it.

**Not masking padded positions**, either in the loss or in the state update.
The model then learns from filler values that mean nothing.

**Not detaching the carried state.** Memory use grows in a straight line with
every training iteration, until you run out.

**Using a bidirectional model for generation.** It needs the future, and when
you generate, the future does not exist yet.

**Assuming teacher forcing is free.** By its very design, it creates exposure
bias.

**Expecting an LSTM to learn a 1000-step dependency because it "solves"
vanishing gradients.** Measured: with a learned gate of 0.9, the decay is still
exponential.

**Comparing an RNN and a transformer on wall-clock time at equal FLOPs.**
Measured: what differs is the critical path, not the FLOP count. Equal work
does not mean equal time.

## 12. Failure Modes

These are the ways a recurrent model goes wrong, and how each one shows itself.

**Exploding gradients.** Normal here. Loud and obvious, and fixed by clipping.

**Vanishing gradients.** Measured at initialisation: the gradient reaching the
first step can be ten orders of magnitude below the gradient at the last step.
Ten orders of magnitude means ten billion times smaller. The model trains
normally, and silently cannot represent long dependencies.

**Exposure bias.** The model writes fluently for a few tokens, then falls
apart. That is because it has entered a kind of state it never saw in training.

**State leaking between examples.** You carry the state into a batch that does
not continue the previous one. The model then mixes unrelated sequences, like
starting a new book while still remembering the plot of the last one.

**Truncation silently capping the task.** Measured: if the truncation is
shorter than the dependency the task needs, accuracy sits at chance, and there
is no error message.

**Slow training that looks like a bug.** Measured: it is the sequential
critical path. No amount of profiling or tuning the kernels will change it.

## 13. Alternatives

**Transformers** ({{part:7}}) replace recurrence with attention. They have an
$O(1)$ critical path, $O(T^2)$ work, and direct access between any two
positions. They have been the default for sequences since 2018.

**State space models** (S4, Mamba and their relatives) use a *linear*
recurrence. During training you can compute it with a parallel scan. During
inference you run it as a real recurrence, one step at a time. Their cost is
linear in sequence length, their state has a fixed size, and they are
competitive at moderate scale. {{maturity:EMERGING}}

**Temporal convolutions** apply *dilated causal convolutions* along time.
"Causal" means each output only looks at the past. "Dilated" means the filter
skips over positions, so it covers a wider span. These run in parallel like a
transformer. But how far back they can see (the *receptive field*) is limited
by the network's depth ({{ch:dl-cnns}}).

**Linear attention** removes the softmax from attention. Then attention can be
written as a recurrence, with linear cost and a fixed-size state. This line of
work has been moving closer to state space models, and that meeting point is
one of the more interesting developments of the last few years.

**Hybrids** alternate attention layers with recurrent or state-space layers.
They are currently the strongest results in the linear-time family. That
suggests neither mechanism is enough on its own.

## 14. Evaluation

**Measure the gradient reaching step 0 at initialisation.** This is measured
here in four lines of code. It tells you the longest horizon the model could
possibly learn, before you train anything.

**Test on a synthetic long-range task.** The *copy task* used here (the model
must repeat a symbol it saw many steps earlier) tests one ability in isolation.
Real benchmarks mix that ability up with everything else.

**Log the gradient norm and the clip rate** (how often clipping kicks in).

**Check the truncation length against the dependency length the task needs.**

**Compare against a transformer at equal wall-clock time**, not equal FLOPs.

**Evaluate generation by free running, not with teacher forcing.** Free running
means the model feeds on its own outputs, as it will in real use.
Teacher-forced *perplexity* (a measure of how surprised the model is by the
true text; lower is better) makes generation look better than it is. It does so
by exactly the amount that exposure bias costs.

## 15. Advanced Concepts

**The parallel scan.** A linear recurrence $h_t = a_t h_{t-1} + b_t$ is an
*associative* operation. Associative means you can group the steps any way you
like and get the same answer, just as (2 + 3) + 4 equals 2 + (3 + 4). So you
can compute the whole sequence in $O(\log T)$ depth. This is what makes state
space models trainable at scale. It is the one property a nonlinear recurrence
can never have.

**Unitary and orthogonal RNNs** force $\mat{W}_{hh}$ to stay orthogonal during
the whole of training. That guarantees $\rho = 1$ forever. It is elegant. But
the constraint costs expressiveness, and keeping it in place costs compute.

**Attention as an RNN's escape hatch.** Encoder-decoder attention was first
invented to fix a weakness of recurrent translation: the whole input sentence
had to squeeze through one fixed-size state. Then attention turned out not to
need the recurrence at all. It is a good example of a patch outgrowing the
thing it was patching ({{ch:tf-scaled-dot-product}}).

**Echo state networks** leave the recurrent weights *random and frozen*. Only
the output layer is trained. They work surprisingly well on some tasks. That is
direct evidence that a random recurrence already provides useful features about
time.

**Continuous-time formulations.** You can treat the recurrence as a
*discretised differential equation*: a smooth process in time, sampled at
regular steps. That framing is what produced state space models. It is also
why they have principled starting values for their weights, which ordinary
RNNs lack.

## 16. Connection to Previous Chapters

{{ch:dl-backprop}}'s {{eq:unrolled-backprop}} becomes a matrix power here. The
measured comparison between repeating one matrix and multiplying different ones
is the sharpest statement of this part's central problem.

{{ch:dl-initialization}}'s orthogonal scheme finally proves its worth. Measured,
it is the only initialisation whose powers keep both the norm and the
conditioning intact. {{ch:dl-cnns}}'s weight sharing is the same idea applied
along time. Its residual connection is the fixed-gain version of what gating
does adaptively. {{ch:dl-losses}}'s masked reduction is needed for batches of
different-length sequences. {{ch:ds-timeseries}} supplied the data and the
classical alternatives.

Looking forward: {{ch:tf-scaled-dot-product}} removes the step-by-step
dependence completely, and the measured parallelism gap is the reason.
{{ch:tf-architectures}} shows what replaces the recurrence.
{{ch:tf-efficient}} returns to linear-time sequence modelling. There, this
chapter's ideas come back in a form that can run in parallel.

## 17. Exercises

**Beginner**

1. Write the vanilla RNN recurrence.
2. Why is the unrolled network as deep as the sequence is long?
3. What do the LSTM's three gates control?
4. What is teacher forcing, and what does it cost?
5. Why can a bidirectional model not generate?

**Intermediate**

6. Derive {{eq:rnn-jacobian}}.
7. Using {{eq:bptt-bound}}, find the sequence length at which the gradient
   falls below $10^{-8}$ for $\rho\gamma = 0.85$.
8. Derive {{eq:lstm-carry}}. Explain why no weight matrix appears.
9. Count the parameters of an LSTM with $d=512$, $n=256$. Compare with a
   vanilla RNN and a GRU of the same sizes.
10. Explain why truncating to $k$ steps caps the longest dependency the model
    can learn.
11. Why does a batch sorted by length interact badly with batch normalisation?

**Advanced**

12. Prove that the recurrent gradient bound involves $\rho^{T}$. Explain why
    the feedforward case does not reduce to a single number.
13. Derive the GRU's backward pass.
14. Show that a linear recurrence is associative. Show it can be computed by a
    parallel scan in $O(\log T)$ depth.
15. Explain why forcing $\mat{W}_{hh}$ to stay orthogonal during training
    costs expressiveness. Say what it buys you.
16. Derive the exposure-bias argument formally, as a mismatch between two
    distributions.

**Implementation**

17. Implement an LSTM forward and backward pass, and gradient-check it.
18. Reproduce the copy-task table, and extend it to $T=200$.
19. Implement truncated BPTT properly (state carried forward, gradient cut
    off). Compare it with the crude version used here.
20. Implement a parallel scan for a linear recurrence. Check it against the
    step-by-step version.

**Reasoning**

21. Your sequence model learns local structure but no long-range structure,
    and shows no error. Give a diagnostic procedure, step by step, in order.
22. Teacher-forced perplexity is excellent, but generated text falls apart
    after twenty tokens. Explain why, and propose two fixes.

## 18. Interview Questions

**"Why do RNNs have vanishing gradients?"** — {{eq:bptt-product}} is a matrix
*power*. The answer that stands out explains why that is worse than a deep
feedforward network's product of different matrices.

**"How does an LSTM fix it?"** — {{eq:lstm-carry}}: the carry Jacobian is
$\diag(\vec{f}_t)$, with no weight matrix and no activation derivative. Say
that it does not *fix* the problem. It makes the gain learnable.

**"LSTM or GRU?"** — The GRU is cheaper and performs about as well. The LSTM's
separate cell state sometimes helps. Neither is the default for language in
2026.

**"Why did transformers replace RNNs?"** — The critical path. Give the
$O(T)$-versus-$O(1)$ argument. Point out that the transformer does *more* total
work and still wins.

**"What is teacher forcing and what is exposure bias?"** — Training on true
prefixes, but running on the model's own generated ones. It is a mismatch
between distributions, and the errors build on each other.

**"What is truncated BPTT and what does it cost?"** — It saves memory, and you
pay with the longest dependency the model can learn. Say that it is a hard
ceiling.

**"Are RNNs dead?"** — No, and be precise. They are legacy for language. But
the recurrent idea came back through state space models, which use a linear
recurrence that can run in parallel.

## 19. Research Questions

**Can a linear-time sequence model match attention at scale?** State space
models are competitive at moderate scale. Hybrids are stronger than either
alone, which suggests neither mechanism is enough by itself. Truly open.
{{maturity:EMERGING}}

**What does attention do that a fixed-size state cannot?** The usual answer is
exact retrieval: pulling back any one earlier token exactly. But that does not
fully explain where the gap appears. {{maturity:EMERGING}}

**Is there a recurrence that guarantees long-range gradient flow and still
stays expressive?** Unitary RNNs guarantee the flow but lose expressiveness.
Gating is expressive but guarantees nothing. Whether you can have both at once
is open. {{maturity:RESEARCH FRONTIER}}

**How much does exposure bias really matter?** *Scheduled sampling* (slowly
mixing the model's own predictions into training) and sequence-level training
try to fix it, with mixed results. And large models trained on enough data seem
to suffer from it less than the argument predicts. {{maturity:EMERGING}}

## 20. Chapter Summary

A recurrent network is a feedforward network unrolled over time, with shared
weights. Both of those features cause everything else. The weight sharing is
{{ch:dl-cnns}}'s idea moved from space to time. The depth equals the sequence
length. And the shared weights make the gradient a matrix *power*, rather than
a product of different matrices. The measurement shows this difference
directly. At the same spectral radius, repeating one matrix gave clean
exponential behaviour governed by $\rho^T$. Multiplying different matrices did
not. That is why {{cite:bengio1994}}'s result is a theorem about recurrences in
particular.

Orthogonal initialisation proves its worth here. Measured, a Gaussian (random
normal) matrix forced to $\rho = 1$ still had the condition number of its
powers grow without limit. That is because the spectral radius controls the
long-run rate, and says nothing about the short-run behaviour along the way.
An orthogonal matrix's powers stay orthogonal: norm and condition number are
exactly 1 at every horizon. And since the *same* matrix repeats, that good
conditioning carries straight through.

Gating is a different kind of solution from anything else in this part.
{{eq:lstm-carry}} shows the carry Jacobian is $\diag(\vec{f}_t)$. There is no
weight matrix and no activation derivative, just gate values the network
chooses for each unit and each time step. The measured table of $f^t$ is the
whole argument. At 0.5 the signal is gone in twenty steps. At 0.999 it survives
a thousand. But the same table shows the LSTM does *not* remove the problem. At
a learned $f = 0.9$ the decay is still exponential. What the LSTM gives you is
the option of a gain near 1, and the gradient signal to learn when to use it.

The forget-gate bias rule follows directly. Measured at initialisation, at
$b_f = 0$ the carry over 120 steps is numerically zero. So there is no gradient
the network could use to learn to open the gate. It is a chicken-and-egg
problem, and a positive bias removes it.

Truncated backpropagation is a hard ceiling, not an approximation. Measured:
when the truncation was shorter than the dependency the task needed, the model
sat at chance, and no amount of training helped. When you truncate, you are
choosing the longest dependency the model can ever learn. Choose it on purpose.

Finally, the reason recurrence lost is about hardware, not modelling. The
measured comparison ran the same FLOPs step by step and as one matmul. The
step-by-step version was much slower, and more so as the sequence got longer.
The only reason is that a recurrence has an $O(T)$ critical path, while a
transformer has $O(1)$. A transformer does *more* total work and still wins.
Being precise about this matters, because it is also why the recurrent idea
came back. A linear recurrence is associative, so it can be computed by a
parallel scan in $O(\log T)$ depth. That recovers the parallelism while keeping
the recurrence's linear cost. Whether that line of work pushes attention aside
is open as of 2026.

## 21. Further Reading

{{cite:hochreiter1997}} is the original LSTM paper. It is harder going than
most modern explanations. The notation is unfamiliar, and the architecture is
not quite the one used today. The part worth taking away is the *constant error
carousel* argument. It is {{eq:lstm-carry}}, stated before anyone had drawn a
diagram for it.

{{cite:bengio1994}} is the paper that established the problem. It is short,
mathematical, and precise about what it proves. It shows that, with a
saturating nonlinearity, you must trade off two things: storing information
robustly, and receiving useful gradients. No choice of weights escapes that
trade-off. Read it before the LSTM paper.

{{cite:pascanu2013}} is the modern treatment of the same problem. It gives a
geometric picture of the loss surface near a *cliff* (a place where the loss
suddenly drops steeply). The gradient-clipping proposal came out of that
picture. The clipping argument applies to every kind of network, not just
RNNs.

{{cite:saxe2014}} explains why orthogonal initialisation matters here in
particular.

**Where to go next:** {{ch:dl-autoencoders}} closes this part with
unsupervised representation learning, where a network learns useful features
without labels. {{part:7}} takes up the sequence problem again, with the
architecture that replaced this one. The measured parallelism gap in
{{sec:8-implementation}} is the single best preparation for it.
