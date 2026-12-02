---
id: tf-scaled-dot-product
number: 63
part: VII
tier: full
status: reviewed
requires: [math-vectors, math-matrices, math-norms, math-random-vars,
           math-covariance, math-derivatives, dl-activations, dl-backprop,
           dl-losses, tf-why-attention, ml-logistic]
provides: [attention, self-attention, cross-attention, scaled-dot-product-attention,
           query, key, value, attention-weights, attention-head, logit,
           temperature, causal-masking,
           permutation-equivariance, inductive-bias]
citations: [bahdanau2015, luong2015, sukhbaatar2015, vaswani2017, shazeer2019, dao2022flash]
---

## 1. Learning Objectives

After working through this chapter you will be able to:

1. Write the scaled dot-product attention equation from memory. Explain the
   role of every symbol and every dimension in it.
2. Derive the $1/\sqrt{d_k}$ scaling factor from the variance of a dot product
   of independent random vectors. Explain what breaks without it.
3. Explain why the operation uses three separate projections rather than one or
   two, and what you would lose by merging any pair of them.
4. Follow the shapes and the numbers through a complete forward pass by hand,
   on a small example.
5. Derive the backward pass through attention, including the softmax Jacobian.
   Check your derivation numerically against automatic differentiation.
6. Compute the exact arithmetic and memory cost of attention as a function of
   sequence length. Explain why those two costs have different fixes.
7. Explain why self-attention is permutation-equivariant, and what that means
   for positional information.
8. Implement attention from scratch in NumPy and in PyTorch, including causal
   masking and padding masking. Say why the two masks cannot replace each
   other.
9. Diagnose the typical failure modes: attention entropy collapse, the masking
   bugs that silently leak information, and the numerical overflow that fp16
   causes.
10. Explain what FlashAttention changes and, just as importantly, what it does
    not change.

## 2. Why This Matters

Attention is the single operation that carries the most weight in modern AI. It
is the computing core of every large language model, most current vision
models, and almost all *multimodal* systems (ones that mix text, images and
sound). When people say a model has 70 billion parameters, a large share of
those parameters exist to feed this operation. When they say *inference*
(running a trained model) is expensive, they are mostly describing the memory
traffic this operation creates. When they say context length is limited, they
are describing a limit that comes straight from its structure.

The equation itself fits on one line. That shortness is misleading. Almost
every practical question you will face about language models turns out, when
you look closely, to be a question about this operation. For example:

- why long prompts cost what they cost;
- why the model seems to lose track of the middle of a document;
- why serving throughput (requests handled per second) collapses at a certain
  batch size;
- why quantising the KV cache (storing it with fewer bits) is the most
  effective optimisation available.

There is a second reason this chapter matters more than its length suggests.
Attention is where the field's central bet about architecture becomes visible.
Earlier architectures built in strong assumptions about their data.
Convolutions assumed that useful structure is local, and looks the same
wherever it appears. Recurrence assumed that information flows step by step
through time. Attention builds in almost no such assumption. It says only that
any position may need to read from any other, and it leaves *which* ones to be
learned. That is a weaker {{term:inductive-bias}} (a weaker built-in
preference). A weaker inductive bias needs more data before it pays off. The
whole scaling era follows from one observation: past a certain amount of data,
that trade goes the right way.

In plain words: attention starts out knowing less, so it needs more examples,
but with enough examples it ends up learning more.

## 3. Prerequisites

This chapter assumes the following, all covered earlier in the book.

**From Part I.** Vectors, and the dot product as a measure of similarity
({{ch:math-vectors}}). Matrix multiplication, and how to check that shapes fit
together ({{ch:math-matrices}}). The geometric meaning of norms (lengths) and
cosine similarity ({{ch:math-norms}}). The expectation (average) and variance
(spread) of sums of independent random variables ({{ch:math-random-vars}},
{{ch:math-covariance}}). Partial derivatives and the chain rule
({{ch:math-derivatives}}).

**From Part VI.** The softmax function as an activation, and how it saturates
(gets stuck at its extremes) ({{ch:dl-activations}}). Cross-entropy loss
({{ch:dl-losses}}). Backpropagation as the chain rule applied step by step over
a computational graph ({{ch:dl-backprop}}). You do not need to remember the
derivations. But you do need to be comfortable with one idea: every operation in
the forward pass has a matching rule in the backward pass.

**From this part.** {{ch:tf-why-attention}} set out the problem attention
solves. There were two parts: the fixed-length bottleneck in encoder-decoder
models, and the step-by-step dependency that stopped recurrent models from
running in parallel along the time axis.

> NOTE: If the softmax Jacobian in {{ch:dl-activations}} is hazy, re-read that
> section before {{sec:6-mathematical-foundation}} of this chapter. Section 6
> depends on it directly and does not derive it again.

## 4. Intuitive Explanation

### 4.1 The problem, stated concretely

Consider this sentence:

> The trophy did not fit in the suitcase because it was too large.

To represent the word *it* usefully, a model must work out what *it* refers to.
The answer is *the trophy*. Knowing this means combining information from a word
seven positions earlier. Now change one word: *too small* instead of *too
large*. The word *it* now refers to *the suitcase*. No fixed rule about position
solves this. Which word matters depends on the content.

Now make this general. Every position in a sequence needs information from some
other positions. Which positions those are depends on the content. And the model
must learn which ones, without being told. That is the problem attention solves.

### 4.2 Soft dictionary lookup

The most useful mental picture is a dictionary lookup that has been made
*differentiable* (smooth enough that you can take gradients through it).

An ordinary dictionary lookup works like this. You have a query. You compare it
against the stored keys. You find the one that matches exactly. You return the
value stored under that key. It is a *hard* lookup: one key matches, the rest do
not, and the result jumps suddenly. Change the query slightly, and either
nothing happens or you get a completely different value. You cannot take a
gradient through that.

Attention softens every step:

- **Matching is graded, not exact.** Instead of asking "does this key equal the
  query?", you ask "how well does this key match the query?". The answer is a
  real number.
- **Every entry takes part.** Instead of picking one value, you take a weighted
  average of *all* values, weighted by how well each key matched.
- **The weights are a probability distribution.** They are non-negative and sum
  to one. So the output is a *convex combination* of the stored values: it lives
  in the same space as the things being averaged, and it cannot blow up.

An everyday picture: a hard lookup is asking one librarian for one book. A soft
lookup is asking every librarian at once, and blending their answers by how
confident each one is.

Because every step is now a smooth function of its inputs, the whole thing is
differentiable. So gradient descent can learn what to put into the queries and
keys, so that the right things match.

```mermaid {#fig:soft-lookup caption="Hard lookup versus soft lookup. The hard version selects exactly one value and has zero gradient almost everywhere; the soft version returns a weighted mixture and has a useful gradient everywhere."}
graph TB
  subgraph HARD["Hard lookup — not differentiable"]
    HQ[query] --> HM{exact<br/>match?}
    HM -->|yes| HV[return that value]
    HM -->|no| HN[return nothing]
  end
  subgraph SOFT["Soft lookup — attention"]
    SQ[query] --> SC[score against<br/>every key]
    SC --> SS[normalise scores<br/>to weights]
    SS --> SW[weighted average<br/>of all values]
  end
```

### 4.3 Why three roles and not one

The obvious question now: why does each position produce three different
vectors? Why not just compare the token representations against each other
directly?

Because *what makes two things match* and *what one of them should contribute*
are different questions. A single vector cannot answer both separately.

Go back to the pronoun example. The word *it* is looking for a noun that could
plausibly be the subject of *was too large*. That is a description of a search:
it says nothing about what *it* itself gives to other words. Meanwhile, the word
*trophy* advertises "I am a concrete noun, singular, an object that has a size".
Separately, it carries the content "trophy" that the pronoun should take in.
Those two jobs pull in different directions.

So each position produces three vectors:

- a {{term:query}}: what am I looking for?
- a {{term:key}}: what do I advertise, for matching?
- a {{term:value}}: what do I actually contribute if I am selected?

Think of a dating profile. The query is what you are looking for in a partner.
The key is the profile you show. The value is who you actually are once you
meet.

The split between key and value is the important one, and it is older than
Transformers. End-to-end memory networks {{cite:sukhbaatar2015}} used exactly
this structure. They had one embedding of each memory item for matching against
the query, and a second embedding for what gets returned. This was several
years before the names "query", "key" and "value" became standard.

> IMPORTANT: The key/value split is not an implementation detail. If you merge
> them, a position can only be found by things that want what it carries. With
> them separate, a position can advertise "I am the kind of thing you are
> looking for" while contributing content that looks nothing like the query.
> Most of what attention heads actually learn to do depends on this.

### 4.4 The shape of the whole operation

Take a sequence of $n$ positions. Every position produces one query, one key and
one value. Every query is scored against every key, which gives an
$n \times n$ grid of scores. Each row of that grid is turned into a probability
distribution over positions. Each row's distribution is then used to average
the values.

The output has one vector per position, just like the input. Attention does not
change the length of the sequence. It changes what each position knows.

## 5. Formal Explanation

### 5.1 Definition

Let $\mat{X} \in \R^{n \times d_{\text{model}}}$ be a matrix of input
representations. Row $i$ is the vector for position $i$ of a sequence of
length $n$.

> WARNING: This book uses the row convention throughout: tokens index rows.
> Several papers, including some quoted later in this part, use the column
> convention. Their equations are the transpose (rows and columns swapped) of
> the ones here. If your shapes do not fit when you reproduce a result, check
> this first.

Three learned projections produce the three roles:

$$
\mat{Q} = \mat{X}\mat{W}^{Q}, \qquad
\mat{K} = \mat{X}\mat{W}^{K}, \qquad
\mat{V} = \mat{X}\mat{W}^{V}
$$ (eq:qkv-projections)

with $\mat{W}^{Q}, \mat{W}^{K} \in \R^{d_{\text{model}} \times d_k}$ and
$\mat{W}^{V} \in \R^{d_{\text{model}} \times d_v}$. So
$\mat{Q}, \mat{K} \in \R^{n \times d_k}$ and $\mat{V} \in \R^{n \times d_v}$.

In words: you multiply the input by three different learned matrices to get the
queries, the keys and the values.

Scaled dot-product attention is then:

$$
\attn(\mat{Q}, \mat{K}, \mat{V})
  = \softmax\!\left(\frac{\mat{Q}\mat{K}\T}{\sqrt{d_k}}\right)\mat{V}
$$ (eq:sdpa)

where the softmax is applied separately to each row.

Read it from the inside out. Multiply queries by keys to get scores. Divide the
scores by a scaling factor. Turn each row into weights with a softmax. Use the
weights to average the values.

{{eq:sdpa}} is the definition given by {{cite:vaswani2017}}. It is worth being
precise about what was new there. Dot-product scoring came from
{{cite:luong2015}}. Soft alignment came from {{cite:bahdanau2015}}. The
key/value split came from {{cite:sukhbaatar2015}}. What {{eq:sdpa}} added was the
scaling factor, and the decision to build an entire architecture from nothing
else.

### 5.2 Every symbol, and every shape

{#tbl:sdpa-shapes caption="Every quantity in scaled dot-product attention, with its shape and its role. Getting these shapes into your fingers is most of what it takes to read attention code fluently."}

| Symbol | Shape | What it is |
|---|---|---|
| $n$ | scalar | Number of positions (query side) |
| $m$ | scalar | Number of positions attended over (key side); $m = n$ for self-attention |
| $d_{\text{model}}$ | scalar | Width of the residual stream |
| $d_k$ | scalar | Dimension of queries and keys — must match, or the dot product is undefined |
| $d_v$ | scalar | Dimension of values; need not equal $d_k$ |
| $\mat{Q}$ | $n \times d_k$ | Row $i$ is what position $i$ is looking for |
| $\mat{K}$ | $m \times d_k$ | Row $j$ is what position $j$ advertises |
| $\mat{V}$ | $m \times d_v$ | Row $j$ is what position $j$ contributes |
| $\mat{S} = \mat{Q}\mat{K}\T/\sqrt{d_k}$ | $n \times m$ | Scaled scores; $S_{ij}$ is how well query $i$ matches key $j$ |
| $\mat{A} = \softmax(\mat{S})$ | $n \times m$ | {{term:attention-weights}}; each row sums to 1 |
| $\mat{O} = \mat{A}\mat{V}$ | $n \times d_v$ | Output; row $i$ is a convex combination of value rows |

Written out for a single position, {{eq:sdpa}} says:

$$
\vec{o}_i = \sum_{j=1}^{m} A_{ij}\, \vec{v}_j,
\qquad
A_{ij} = \frac{\exp\!\left(\vec{q}_i\T\vec{k}_j / \sqrt{d_k}\right)}
              {\sum_{j'=1}^{m} \exp\!\left(\vec{q}_i\T\vec{k}_{j'} / \sqrt{d_k}\right)}
$$ (eq:sdpa-elementwise)

This form makes two properties obvious. First, $\vec{o}_i$ is a convex
combination of the value vectors. So it lies inside their *convex hull* (the
region they span), and its length cannot be bigger than the longest of them.
Second, computing $\vec{o}_i$ means touching every key and every value. There is
no locality to exploit: you cannot just look at nearby positions.

### 5.3 Self-attention, cross-attention, and the general case

{{eq:sdpa}} does not require $\mat{Q}$, $\mat{K}$ and $\mat{V}$ to come from the
same place. Two cases matter:

**{{term:self-attention}}.** All three are projections of the same $\mat{X}$, as
in {{eq:qkv-projections}}. Every position reads from every position of its own
sequence. Here $m = n$.

**{{term:cross-attention}}.** $\mat{Q}$ comes from one sequence and
$\mat{K}, \mat{V}$ come from another. Two examples: a decoder attending to an
encoder's output, or a vision-language model attending to image patches while it
writes text. Both are cross-attention. Here $m$ is the length of the *other*
sequence, and it need not equal $n$.

The operation is identical in both cases. Only where the inputs come from is
different. That is why one implementation serves both.

### 5.4 Permutation equivariance

Let $\mat{P}$ be an $n \times n$ *permutation matrix*: a matrix that shuffles the
rows of whatever it multiplies. Applying self-attention to $\mat{P}\mat{X}$
gives:

$$
\attn(\mat{P}\mat{Q}, \mat{P}\mat{K}, \mat{P}\mat{V})
  = \softmax\!\left(\frac{\mat{P}\mat{Q}\mat{K}\T\mat{P}\T}{\sqrt{d_k}}\right)\mat{P}\mat{V}
  = \mat{P}\,\attn(\mat{Q}, \mat{K}, \mat{V})
$$ (eq:permutation-equivariance)

The result is the same outputs in the shuffled order. Shuffle the input, and you
get the identical set of output vectors, just reordered.

This is {{term:permutation-equivariance}}, and it has a stark consequence:
**self-attention has no sense of order at all.** To it, a sentence is a bag of
vectors. "Dog bites man" and "man bites dog" look the same. Every fact about
position must be put into the representations themselves. That is what
positional encodings do, and it is why {{ch:tf-positional}} exists.

> NOTE: This is a real design decision, not an oversight. Recurrence hard-codes
> order, and pays for it with a sequential bottleneck. Attention throws order
> away, and pays for it with a separate positional mechanism. But it keeps full
> parallelism. The parallelism is what made scale possible.

## 6. Mathematical Foundation

### 6.1 Why divide by $\sqrt{d_k}$

This is the part of {{eq:sdpa}} that people most often recite without
understanding. Yet you can derive it completely.

Take a query $\vec{q} \in \R^{d_k}$ and a key $\vec{k} \in \R^{d_k}$. Assume their
components are independent random variables with mean $0$ and variance $1$. This
is a reasonable model of what the projections produce at *initialisation* (the
random starting point before training). That is the stage that matters: if
training cannot get started, nothing else follows.

Their dot product is $\vec{q}\T\vec{k} = \sum_{i=1}^{d_k} q_i k_i$. Take its
expectation (its average value), using independence:

$$
\E\!\left[\vec{q}\T\vec{k}\right]
  = \sum_{i=1}^{d_k} \E[q_i k_i]
  = \sum_{i=1}^{d_k} \E[q_i]\,\E[k_i]
  = 0
$$ (eq:dot-mean)

So on average the score is zero. Now the variance, which measures how spread out
the scores are. The terms $q_i k_i$ are independent across $i$, so their
variances add up:

$$
\Var\!\left(\vec{q}\T\vec{k}\right)
  = \sum_{i=1}^{d_k} \Var(q_i k_i)
  = \sum_{i=1}^{d_k} \left(\E[q_i^2 k_i^2] - \E[q_i k_i]^2\right)
  = \sum_{i=1}^{d_k} \E[q_i^2]\,\E[k_i^2]
  = d_k
$$ (eq:dot-variance)

This uses $\E[q_i k_i] = 0$ from {{eq:dot-mean}} and $\E[q_i^2] = \Var(q_i) = 1$.

So the raw scores have standard deviation $\sqrt{d_k}$. **The spread of the
scores grows with the square root of the dimension.** For $d_k = 64$, a typical
per-head dimension, scores are often $\pm 8$ or larger. For $d_k = 128$,
they reach $\pm 11$.

In plain words: the more numbers you multiply and add up, the wilder the total
gets. Adding 64 small random terms gives a total that swings much further than
any single term.

Dividing by $\sqrt{d_k}$ brings the variance back to 1:

$$
\Var\!\left(\frac{\vec{q}\T\vec{k}}{\sqrt{d_k}}\right)
  = \frac{1}{d_k}\Var\!\left(\vec{q}\T\vec{k}\right) = 1
$$ (eq:scaled-variance)

> MATH NOTE: The assumption of zero-mean, unit-variance, independent components
> is doing real work here. It is only true at initialisation, with a suitable
> initialisation scheme ({{ch:dl-initialization}}). During training, the
> statistics drift. The scaling factor stays fixed anyway. Its job is to make
> optimisation possible at the start. Once training is under way, the network
> can absorb any leftover scale into $\mat{W}^{Q}$ and $\mat{W}^{K}$.
> This is a general pattern worth remembering: many normalisation choices in
> deep learning are justified by analysis at initialisation, and then kept as
> fixed constants afterwards.

### 6.2 Why large scores are fatal

Knowing that scores grow with $\sqrt{d_k}$ is only half the argument. The other
half is why that does harm. The answer is in the gradient of the softmax.

For $\vec{s} = \softmax(\vec{z})$, the Jacobian (the table of how each output
changes with each input) is:

$$
\frac{\partial s_i}{\partial z_j} = s_i(\delta_{ij} - s_j)
$$ (eq:softmax-jacobian)

where $\delta_{ij}$ is 1 when $i = j$ and 0 otherwise.

Now think about what happens as the scores grow. Softmax does not change if you
add the same constant to every input. But it *does* change if you multiply them.
Multiplying all *logits* (the raw scores going into the softmax) by
$\alpha > 1$ makes the distribution sharper. As $\alpha \to \infty$, it turns
into a *one-hot* vector: 1 at the largest score (the argmax), 0 everywhere else.

And when $\vec{s}$ is nearly one-hot, {{eq:softmax-jacobian}} is almost zero
everywhere. Suppose $s_p \approx 1$ and $s_i \approx 0$ for
$i \neq p$. Then:

- $\partial s_p / \partial z_p = s_p(1 - s_p) \approx 1 \cdot 0 = 0$
- $\partial s_i / \partial z_j \approx 0$ for every other pair, since each term
  carries a factor of some $s_i \approx 0$

The gradient vanishes. No learning signal reaches $\mat{W}^{Q}$ or
$\mat{W}^{K}$. The attention pattern is frozen, whatever random pattern the
initialisation happened to produce.

This is the failure the scaling factor prevents. Without it, at $d_k = 64$, a
freshly initialised model starts with scores spread over roughly $\pm 8$. After
taking the exponential, that is a ratio of $e^{16} \approx 9 \times 10^{6}$
between the largest and smallest. That is about nine million to one. So the
softmax is effectively one-hot before a single gradient step has been taken.
The model does not learn a bad attention pattern. It fails to learn one at all.

An everyday picture: it is like a volume knob turned so far that every song is
pure distortion. You cannot fine-tune the sound, because every small turn of the
knob makes no audible difference.

> IMPORTANT: This is why the factor is $\sqrt{d_k}$ and not $d_k$. The goal is
> to bring the *standard deviation* of the scores to a constant, not their size.
> Dividing by $d_k$ would shrink the scores toward zero as the dimension grows.
> That drives the softmax toward uniform. This is the opposite problem: every
> position attends equally to everything, and the operation carries no
> information.

### 6.3 A worked numerical example

Take $d_k = 4$ and three positions, with these queries and keys:

$$
\mat{Q} = \begin{bmatrix} 1 & 0 & 1 & 0 \\ 0 & 2 & 0 & 0 \\ 1 & 1 & 0 & 1 \end{bmatrix},
\qquad
\mat{K} = \begin{bmatrix} 1 & 0 & 1 & 0 \\ 0 & 1 & 0 & 1 \\ 1 & 1 & 1 & 1 \end{bmatrix}
$$ (eq:worked-qk)

The raw score matrix $\mat{Q}\mat{K}\T$ is:

$$
\mat{Q}\mat{K}\T = \begin{bmatrix} 2 & 0 & 2 \\ 0 & 2 & 2 \\ 1 & 2 & 3 \end{bmatrix}
$$ (eq:worked-scores)

Take row 1 as an example: $\vec{q}_1\T\vec{k}_1 = 1 + 0 + 1 + 0 = 2$;
$\vec{q}_1\T\vec{k}_2 = 0 + 0 + 0 + 0 = 0$; $\vec{q}_1\T\vec{k}_3 = 1+0+1+0 = 2$.
Each score is just the matching entries multiplied and added up.

Dividing by $\sqrt{d_k} = 2$:

$$
\mat{S} = \begin{bmatrix} 1 & 0 & 1 \\ 0 & 1 & 1 \\ 0.5 & 1 & 1.5 \end{bmatrix}
$$ (eq:worked-scaled)

Now take the softmax of the first row: $\exp(1) = 2.718$, $\exp(0) = 1$,
$\exp(1) = 2.718$. These add up to $6.436$. Divide each by the total, and you get
$\vec{a}_1 = [0.422,\; 0.155,\; 0.422]$. So position 1 splits its attention
almost equally between positions 1 and 3, and mostly ignores position 2. That
matches the raw scores: $\vec{q}_1$ matched $\vec{k}_1$ and $\vec{k}_3$ equally
well, and $\vec{k}_2$ not at all.

Notice what the scaling did. Without it, the first row would have been
$[2, 0, 2] \to [0.468, 0.063, 0.468]$, which is more peaked. At $d_k = 4$ the
difference is small. At $d_k = 128$ it is the difference between learning and
not learning.

### 6.4 The backward pass

In practice, autograd (automatic differentiation) computes attention's
gradients for you. But deriving them once by hand shows you where the memory
goes, and where numerical trouble starts.

Write the forward pass as three steps, with $\mat{S} = \mat{Q}\mat{K}\T/\sqrt{d_k}$,
$\mat{A} = \softmax(\mat{S})$ row-wise, and $\mat{O} = \mat{A}\mat{V}$. Let
$\mat{G} = \partial\Loss/\partial\mat{O}$ be the incoming gradient (how the loss
changes with the output). You now work backwards through each step.

**Through $\mat{O} = \mat{A}\mat{V}$.** This is a standard matrix product:

$$
\frac{\partial \Loss}{\partial \mat{V}} = \mat{A}\T\mat{G},
\qquad
\frac{\partial \Loss}{\partial \mat{A}} = \mat{G}\mat{V}\T
$$ (eq:grad-av)

**Through the softmax.** Apply {{eq:softmax-jacobian}} to each row, and write
$\mat{D} = \partial\Loss/\partial\mat{A}$. Row $i$ gives
$\sum_j D_{ij}\, A_{ij}(\delta_{jk} - A_{ik})$, which simplifies to:

$$
\frac{\partial \Loss}{\partial \mat{S}}
  = \mat{A} \odot \left(\mat{D} - \operatorname{rowsum}(\mat{D} \odot \mat{A})\,\mathbb{1}\T\right)
$$ (eq:grad-softmax)

Here $\odot$ is element-wise multiplication, and the row-sum is copied across
the row. This form is worth noticing. The whole softmax backward pass costs one
element-wise product and one sum per row. It never builds the $n \times n
\times n$ Jacobian that a naive reading of {{eq:softmax-jacobian}} would suggest.

**Through the scaled product.** With $\mat{E} = \partial\Loss/\partial\mat{S}$:

$$
\frac{\partial \Loss}{\partial \mat{Q}} = \frac{\mat{E}\mat{K}}{\sqrt{d_k}},
\qquad
\frac{\partial \Loss}{\partial \mat{K}} = \frac{\mat{E}\T\mat{Q}}{\sqrt{d_k}}
$$ (eq:grad-qk)

> MATH NOTE: {{eq:grad-softmax}} is why the backward pass needs $\mat{A}$, not
> $\mat{S}$. So a naive implementation stores the full $n \times n$
> attention matrix for the backward pass. That is exactly the $O(n^2)$
> memory that {{cite:dao2022flash}} removes, by recomputing tiles (small blocks)
> of $\mat{A}$ on the fly instead of storing them. The derivation above is what
> lets you see that this optimisation is possible.

### 6.5 Complexity

Count the multiply-accumulates (one multiply plus one add) in the forward pass,
for $n$ queries and $m$ keys:

{#tbl:complexity caption="Cost of one attention operation. Arithmetic and memory are both quadratic in sequence length, but for different reasons and with different remedies."}

| Step | Arithmetic | Peak memory |
|---|---|---|
| $\mat{Q}\mat{K}\T$ | $O(n\,m\,d_k)$ | $O(nm)$ for the scores |
| Scale and softmax | $O(nm)$ | reuses the score buffer |
| $\mat{A}\mat{V}$ | $O(n\,m\,d_v)$ | $O(n d_v)$ for the output |
| **Total (self-attention, $m = n$)** | $O(n^2 d)$ | $O(n^2 + nd)$ |

Both totals are quadratic in $n$. This is the single most important fact about
the architecture. Doubling the context length makes the work four times as
large.

But the two quadratics are not the same kind of problem:

- The **arithmetic** cost is built in. Every query must be compared with every
  key; that is what the operation means. Getting it below $O(n^2)$ means
  computing something other than exact attention.
- The **memory** cost comes from how the operation is usually implemented.
  Nothing requires the full $n \times n$ matrix to exist all at once.
  {{cite:dao2022flash}} showed that it does not have to.

In plain words: the work is unavoidable, but the scratch paper is not. You can
do a long sum in pieces without writing every step down.

Mixing up these two led to a decade of research on approximate attention. That
research was driven by a memory problem that turned out to have an exact
solution. {{ch:tf-efficient}} takes this up properly.

## 7. Internal Mechanics

### 7.1 The data path, with shapes

```mermaid {#fig:sdpa-dataflow caption="Scaled dot-product attention as a data path, annotated with tensor shapes. The n×n score matrix in the middle is the origin of both the quadratic cost and the long-context problem."}
graph LR
  X["X<br/>n × d_model"] --> WQ["× W^Q"]
  X --> WK["× W^K"]
  X --> WV["× W^V"]
  WQ --> Q["Q<br/>n × d_k"]
  WK --> K["K<br/>n × d_k"]
  WV --> V["V<br/>n × d_v"]
  Q --> MM["Q K^T"]
  K --> MM
  MM --> S["S<br/>n × n"]
  S --> SC["÷ √d_k"]
  SC --> MSK["+ mask<br/>(optional)"]
  MSK --> SM["row-wise<br/>softmax"]
  SM --> A["A<br/>n × n<br/>rows sum to 1"]
  A --> OUT["A V"]
  V --> OUT
  OUT --> O["O<br/>n × d_v"]
```

### 7.2 What the projections are actually doing

It is tempting to think of $\mat{W}^{Q}$ and $\mat{W}^{K}$ as two independent
objects. For the forward pass they are not: only their product matters.

Substitute {{eq:qkv-projections}} into the score computation:

$$
\mat{S} = \frac{\mat{X}\mat{W}^{Q}(\mat{X}\mat{W}^{K})\T}{\sqrt{d_k}}
        = \frac{\mat{X}\left(\mat{W}^{Q}\mat{W}^{K\top}\right)\mat{X}\T}{\sqrt{d_k}}
$$ (eq:qk-circuit)

The scores depend on $\mat{W}^{Q}$ and $\mat{W}^{K}$ only through the single
matrix $\mat{W}^{Q}\mat{W}^{K\top} \in \R^{d_{\text{model}} \times d_{\text{model}}}$.
This combined matrix is sometimes called the *QK circuit*. It is a learned
*bilinear form*: a rule that takes any two token representations and gives one
number saying how much the first should attend to the second.

Two consequences follow. First, splitting it into two matrices is a *rank
constraint*, not extra expressive power. With $d_k <
d_{\text{model}}$, the combined matrix has rank at most $d_k$. (The *rank* is
the number of independent directions a matrix can use.) That constraint is the
point: it is what makes multi-head attention affordable ({{ch:tf-multi-head}}).
Second, $d_k$ is not just a dial for how much compute you spend. It limits how
many independent directions a head can tell apart.

By the same substitution, $\mat{W}^{V}$ combined with the output projection
$\mat{W}^{O}$ forms an *OV circuit*. It controls what gets written back into
the {{term:residual-stream}}. The clean split is: QK decides *where to read
from*, OV decides *what to write*. It is one of the more useful lenses for
reasoning about what a trained head does.

### 7.3 Masking

Two different situations need parts of the attention matrix to be zeroed out.
People often confuse them.

**{{term:causal-masking}}.** In an *autoregressive* model (one that generates
one token at a time, left to right), position $i$ must not see positions
$j > i$. Otherwise the training task becomes trivial: the model would read the
answer it is being asked to predict. The mask is upper-triangular, and it is the
same for every sequence in a batch:

$$
M_{ij} = \begin{cases} 0 & j \le i \\ -\infty & j > i \end{cases}
$$ (eq:causal-mask)

It is added to the scores *before* the softmax: $\mat{A} = \softmax(\mat{S} + \mat{M})$.
Since $\exp(-\infty) = 0$, those weights become exactly zero. The remaining
weights are renormalised over the visible positions, so they still sum to one.

**Padding masking.** Sequences in a batch have different lengths, so the short
ones are padded with filler to a common length. Padding positions carry no
information and must not be attended to. This mask depends on each individual
sequence, not on position.

> IMPORTANT: The two masks combine, but one cannot replace the other. A causal
> mask does not hide padding. Padding at the end of a short sequence sits at
> positions $j > i$ for early queries, but at $j \le i$ for late ones. So a
> causal mask lets late queries attend to padding. Systems that use only a
> causal mask on right-padded batches leak padding into the representation. The
> effect is subtle enough to survive into production.

> WARNING: Use a large negative number, not literal `-inf`, when working in
> reduced precision. In fp16, an entire row can be masked. This happens when a
> padding query can only attend to padding keys. The softmax then computes
> `-inf` minus `-inf` in its max-subtraction step. That gives `NaN` (not a
> number), which then spreads through the whole batch. The usual practice is a
> value like `-1e9` in fp32 or `-1e4` in fp16. It is chosen to become zero after
> taking the exponential, without being infinite.

### 7.4 The KV cache

At generation time, an autoregressive model produces one token at a time. Each
new token needs a query. It must attend over the keys and values of every
earlier token. Those keys and values do not change, because they depend only on
tokens that are already fixed.

If you recomputed them at every step, generating $n$ tokens would cost $O(n^3)$
overall. If you cache them, each step costs $O(n d)$, and the whole generation
costs $O(n^2 d)$, the same as a single forward pass. This store is the
{{term:kv-cache}}, and it is why generation is practical at all.

Its cost is memory. The arithmetic is worth learning by heart:

$$
\text{KV bytes} = 2 \times L \times n \times h \times d_k \times \text{bytes per element}
$$ (eq:kv-cache-size)

The factor of 2 is for K and V. $L$ is the number of layers; $h$ is the number
of heads.

Take a 32-layer model with 32 heads of dimension 128, at 8192 tokens in fp16
(2 bytes per number):
$2 \times 32 \times 8192 \times 32 \times 128 \times 2 = 4.3$ GB, **per
sequence**. Serve sixteen such requests in one batch, and the cache needs about
69 GB. That is about five times the 14 GB that the weights of a 7B model would
take at the same precision. The cache, not the model, is what fills the
accelerator.

In plain words: the model's "notes" on each conversation end up taking far more
room than the model itself.

This is why {{cite:shazeer2019}} proposed sharing keys and values across heads.
It is also why quantising the KV cache is among the most effective
optimisations available in serving ({{ch:q-memory-math}}).

## 8. Implementation

### 8.1 From scratch in NumPy

We build it in the order the equation reads. At every step there is a shape
assertion (a line that stops the program if a shape is wrong). That is the
single most effective debugging habit for this kind of code.

```python {tier=A name=sdpa-numpy}
"""Scaled dot-product attention from first principles, in NumPy.

Every intermediate is named and shape-checked so that the mapping between the
equation and the code is one-to-one.
"""
import numpy as np


def softmax(z, axis=-1):
    """Numerically stable row-wise softmax.

    Subtracting the row max leaves the result unchanged — softmax is invariant
    to adding a constant to every logit — but it bounds the largest exponent at
    exp(0) = 1, which prevents overflow when scores are large.
    """
    z_max = np.max(z, axis=axis, keepdims=True)
    # Where a whole row is -inf (a fully masked query), z_max is -inf and the
    # subtraction would give nan. Clamp the max to a finite value first.
    z_max = np.where(np.isfinite(z_max), z_max, 0.0)
    e = np.exp(z - z_max)
    return e / np.sum(e, axis=axis, keepdims=True)


def scaled_dot_product_attention(Q, K, V, mask=None):
    """Compute Attention(Q, K, V) = softmax(Q K^T / sqrt(d_k)) V.

    Q:    (n, d_k)   queries      — what each position is looking for
    K:    (m, d_k)   keys         — what each position advertises
    V:    (m, d_v)   values       — what each position contributes
    mask: (n, m) additive mask, 0 to keep and a large negative to suppress

    Returns (output, attention_weights) with shapes (n, d_v) and (n, m).
    """
    n, d_k = Q.shape
    m, d_k_key = K.shape
    assert d_k == d_k_key, f"query dim {d_k} != key dim {d_k_key}"
    assert V.shape[0] == m, f"K has {m} rows but V has {V.shape[0]}"

    # Step 1: every query against every key. (n, d_k) @ (d_k, m) -> (n, m)
    scores = Q @ K.T
    assert scores.shape == (n, m)

    # Step 2: the scaling of eq. 63.5 — normalise the score standard deviation
    # so the softmax does not start out saturated.
    scores = scores / np.sqrt(d_k)

    # Step 3: suppress forbidden positions BEFORE the softmax, so the surviving
    # weights renormalise over what remains.
    if mask is not None:
        assert mask.shape == (n, m), f"mask {mask.shape} != scores {(n, m)}"
        scores = scores + mask

    # Step 4: each row becomes a distribution over the m key positions.
    attn = softmax(scores, axis=-1)

    # Step 5: convex combination of value rows. (n, m) @ (m, d_v) -> (n, d_v)
    output = attn @ V
    assert output.shape == (n, V.shape[1])
    return output, attn


def causal_mask(n, m=None, neg=-1e9):
    """Upper-triangular additive mask: position i may not see j > i."""
    m = n if m is None else m
    keep = np.tril(np.ones((n, m), dtype=bool))
    return np.where(keep, 0.0, neg)


if __name__ == "__main__":
    rng = np.random.default_rng(0)
    n, d_k, d_v = 5, 8, 16
    Q, K = rng.normal(size=(n, d_k)), rng.normal(size=(n, d_k))
    V = rng.normal(size=(n, d_v))

    out, A = scaled_dot_product_attention(Q, K, V)
    print("output shape         ", out.shape)
    print("attention shape      ", A.shape)

    # Property 1: every row of A is a probability distribution.
    assert np.allclose(A.sum(axis=-1), 1.0), "rows must sum to 1"
    assert (A >= 0).all(), "weights must be non-negative"

    # Property 2: the output is a convex combination of value rows, so its norm
    # cannot exceed the largest value-row norm.
    bound_holds = (np.linalg.norm(out, axis=-1).max()
                   <= np.linalg.norm(V, axis=-1).max() + 1e-9)
    assert bound_holds
    print("convex-combination bound holds:", bound_holds)

    # Property 3: causal masking makes A strictly lower-triangular.
    out_c, A_c = scaled_dot_product_attention(Q, K, V, mask=causal_mask(n))
    assert np.allclose(np.triu(A_c, k=1), 0.0), "causal mask leaked"
    assert np.allclose(A_c.sum(axis=-1), 1.0), "rows must still sum to 1"
    print("causal mask: strictly lower-triangular, rows still normalised")
    print("row 0 attends only to itself:", np.round(A_c[0], 4))
```

The three assertions at the end are not decoration. Together they are the
complete specification of how the operation should behave:

- the weights form a probability distribution;
- the output is a convex combination of the values;
- masking hides exactly what it should, and the remaining weights still sum to
  one.

An implementation that passes all three is almost certainly correct.

### 8.2 Verifying the $\sqrt{d_k}$ argument empirically

The derivation in {{sec:6-mathematical-foundation}} makes a prediction you can
test. Testing it takes ten lines. It makes the argument concrete in a way that
reading it does not.

```python {tier=A name=scaling-experiment}
"""Empirical check of eq. 63.7: Var(q·k) = d_k, and what that does to softmax.

Reported entropy is in nats, normalised by log(n) so that 1.0 means a uniform
distribution over n positions and 0.0 means all mass on one position.
"""
import numpy as np

rng = np.random.default_rng(0)
n_trials, n_keys = 20_000, 64


def normalised_entropy(p, axis=-1):
    """Shannon entropy divided by its maximum, log(n)."""
    p = np.clip(p, 1e-12, None)
    h = -(p * np.log(p)).sum(axis=axis)
    return h / np.log(p.shape[axis])


def softmax(z, axis=-1):
    e = np.exp(z - z.max(axis=axis, keepdims=True))
    return e / e.sum(axis=axis, keepdims=True)


print(f"{'d_k':>6} {'Var(q·k)':>10} {'predicted':>10} "
      f"{'H unscaled':>12} {'H scaled':>10} {'max weight':>11}")
for d_k in (4, 16, 64, 256, 1024):
    q = rng.normal(size=(n_trials, d_k))
    k = rng.normal(size=(n_trials, d_k))
    dots = (q * k).sum(axis=-1)

    # One query scored against n_keys independent keys, repeated many times.
    q1 = rng.normal(size=(2000, 1, d_k))
    ks = rng.normal(size=(2000, n_keys, d_k))
    scores = (q1 * ks).sum(axis=-1)

    h_unscaled = normalised_entropy(softmax(scores)).mean()
    h_scaled = normalised_entropy(softmax(scores / np.sqrt(d_k))).mean()
    max_w = softmax(scores).max(axis=-1).mean()

    print(f"{d_k:>6} {dots.var():>10.2f} {d_k:>10} "
          f"{h_unscaled:>12.4f} {h_scaled:>10.4f} {max_w:>11.4f}")

print("\nVar(q·k) tracks d_k, confirming eq. 63.7.")
print("Unscaled: entropy collapses toward 0 as d_k grows, and the mean largest")
print("weight approaches 1 — a near-one-hot distribution whose softmax Jacobian")
print("is ~0, so no gradient reaches W^Q or W^K.")
print("Scaled: entropy is essentially CONSTANT across four orders of magnitude")
print("of d_k. That dimension-independence is the whole point of the factor.")
```

### 8.3 PyTorch, batched and multi-head-ready

Real implementations work on tensors shaped `(batch, heads, seq, dim)`.
*Broadcasting* (automatically repeating an operation across extra dimensions)
handles the leading dimensions. So the core of the function stays the same.

```python {tier=A name=sdpa-torch}
"""Batched, multi-head-shaped attention in PyTorch, checked against the
built-in fused kernel.
"""
import math

import torch
import torch.nn.functional as F


def sdpa(q, k, v, mask=None):
    """Scaled dot-product attention over (..., seq, dim) tensors.

    Leading dimensions are arbitrary and broadcast — typically (batch, heads).
    q: (..., n, d_k)   k: (..., m, d_k)   v: (..., m, d_v)
    mask: broadcastable to (..., n, m), additive
    """
    d_k = q.size(-1)
    # transpose(-2, -1) swaps only the last two axes, leaving batch/head intact.
    scores = q @ k.transpose(-2, -1) / math.sqrt(d_k)
    if mask is not None:
        scores = scores + mask
    attn = torch.softmax(scores, dim=-1)
    return attn @ v, attn


torch.manual_seed(0)
B, H, N, Dk, Dv = 2, 4, 7, 16, 16
q = torch.randn(B, H, N, Dk, dtype=torch.float64)
k = torch.randn(B, H, N, Dk, dtype=torch.float64)
v = torch.randn(B, H, N, Dv, dtype=torch.float64)

out, attn = sdpa(q, k, v)
print("output shape:", tuple(out.shape), " attention shape:", tuple(attn.shape))

# Agreement with PyTorch's fused implementation. It computes the same function;
# it differs only in how it schedules memory.
ref = F.scaled_dot_product_attention(q, k, v)
print("max abs difference vs F.scaled_dot_product_attention:",
      (out - ref).abs().max().item())
assert torch.allclose(out, ref, atol=1e-10)

# Causal masking, both ways, must also agree.
causal = torch.triu(torch.full((N, N), float("-inf"), dtype=torch.float64),
                    diagonal=1)
out_c, attn_c = sdpa(q, k, v, mask=causal)
ref_c = F.scaled_dot_product_attention(q, k, v, is_causal=True)
assert torch.allclose(out_c, ref_c, atol=1e-10)
assert torch.allclose(attn_c.triu(diagonal=1),
                      torch.zeros_like(attn_c.triu(diagonal=1)))
print("causal path agrees with is_causal=True; upper triangle is exactly zero")

# Permutation equivariance (eq. 63.10): permute the sequence, and the outputs
# are the same vectors in the permuted order.
perm = torch.randperm(N)
out_p, _ = sdpa(q[:, :, perm], k[:, :, perm], v[:, :, perm])
print("permutation equivariance holds:",
      torch.allclose(out_p, out[:, :, perm], atol=1e-10))
```

> PRODUCTION TIP: In real code, call the fused kernel
> (`F.scaled_dot_product_attention`) rather than the hand-written version. It
> uses a FlashAttention-style implementation where available. That is both
> faster and far more memory-efficient, and it computes exactly the same
> function, as the assertion above confirms. Write the loop yourself to
> understand it; ship the kernel.

### 8.4 Verifying the hand-derived backward pass

You can check the gradients of {{sec:6-mathematical-foundation}} directly
against autograd. If your derivation is right, the two agree exactly, up to
floating-point rounding. If it is wrong, they will not be close.

```python {tier=A name=sdpa-backward}
"""Hand-derived gradients for attention, checked against autograd.

Implements eqs. 63.13-63.15 and compares to torch.autograd on the same inputs.
Run in float64 so that a mismatch means an error in the derivation rather than
accumulated rounding.
"""
import math

import torch

torch.manual_seed(0)
N, M, Dk, Dv = 6, 6, 8, 5
Q = torch.randn(N, Dk, dtype=torch.float64, requires_grad=True)
K = torch.randn(M, Dk, dtype=torch.float64, requires_grad=True)
V = torch.randn(M, Dv, dtype=torch.float64, requires_grad=True)

# --- forward, keeping every intermediate the backward pass needs -------------
S = Q @ K.T / math.sqrt(Dk)
A = torch.softmax(S, dim=-1)
O = A @ V

# An arbitrary scalar loss, so that dL/dO is a fixed known matrix.
G = torch.randn(N, Dv, dtype=torch.float64)
loss = (O * G).sum()
loss.backward()

# --- the same gradients, derived by hand -------------------------------------
with torch.no_grad():
    # eq. 63.13: through O = A V
    dV = A.T @ G
    dA = G @ V.T

    # eq. 63.14: through the row-wise softmax.
    # The row-sum term is what makes each row's gradient sum to zero, which is
    # the differential form of "the row must keep summing to one".
    rowsum = (dA * A).sum(dim=-1, keepdim=True)
    dS = A * (dA - rowsum)

    # eq. 63.15: through the scaled product
    dQ = dS @ K / math.sqrt(Dk)
    dK = dS.T @ Q / math.sqrt(Dk)

for name, mine, auto in (("dQ", dQ, Q.grad), ("dK", dK, K.grad),
                         ("dV", dV, V.grad)):
    err = (mine - auto).abs().max().item()
    print(f"{name}: max abs error vs autograd = {err:.3e}")
    assert err < 1e-12, f"{name} derivation disagrees with autograd"

print("\nAll three hand-derived gradients match autograd to float64 precision.")
print("Note dS rows sum to ~0:", dS.sum(dim=-1).abs().max().item() < 1e-12,
      "— the softmax constraint, differentiated.")
```

> NOTE: The last line is a useful rule to remember. Each row of $\mat{A}$ must
> sum to one. So each row of the gradient with respect to $\mat{S}$ must sum to
> zero. If you ever write a custom attention kernel, that is the cheapest
> correctness check available.

## 9. Practical Example

Consider a retrieval-augmented question-answering system, often called RAG
({{part:12}} covers these in full). A user asks a question. A *retriever* (a
search component) returns five candidate passages. The model must answer using
them. Attention is what decides which passage actually gets used. Looking at it
is one of the few truly diagnostic tools you have when such a system misbehaves.

```python {tier=A name=attention-over-passages}
"""Attention over retrieved passages, using toy embeddings.

The point is not the embedding quality — real embeddings come from a trained
model (Part XI). The point is what the attention weights tell you when the
system gives a wrong answer.
"""
import numpy as np

rng = np.random.default_rng(7)


def softmax(z, axis=-1):
    e = np.exp(z - z.max(axis=axis, keepdims=True))
    return e / e.sum(axis=axis, keepdims=True)


passages = [
    "Refunds are processed within 5 business days.",
    "Our head office is located in Bristol.",
    "Refund requests must be filed within 30 days of purchase.",
    "The support line is open 09:00 to 17:00.",
    "Shipping is free on orders over 50 pounds.",
]

# A crude embedding: bag of words over a small shared vocabulary. Real systems
# use a trained encoder; the attention arithmetic downstream is identical.
vocab = sorted({w.strip(".,:").lower()
                for p in passages + ["How long do refunds take?"]
                for w in p.split()})
index = {w: i for i, w in enumerate(vocab)}


def embed(text, d=32):
    """Bag-of-words counts, randomly projected to d dimensions and normalised."""
    counts = np.zeros(len(vocab))
    for w in text.split():
        w = w.strip(".,:").lower()
        if w in index:
            counts[index[w]] += 1
    proj = rng.normal(size=(len(vocab), d)) / np.sqrt(len(vocab))
    v = counts @ proj
    return v / (np.linalg.norm(v) + 1e-9)


d_k = 32
question = "How long do refunds take?"
Q = embed(question, d_k)[None, :]           # (1, d_k)  — one query
K = np.stack([embed(p, d_k) for p in passages])   # (5, d_k)
V = K.copy()                                       # values = keys, for clarity

scores = (Q @ K.T) / np.sqrt(d_k)
weights = softmax(scores)[0]

print(f"Question: {question}\n")
for w, p in sorted(zip(weights, passages), reverse=True):
    bar = "█" * int(round(w * 40))
    print(f"  {w:6.3f} {bar:<40} {p}")

print(f"\nAttention entropy: {-(weights * np.log(weights + 1e-12)).sum():.3f} "
      f"nats (max {np.log(len(passages)):.3f})")
print("Near-maximum entropy means the query failed to discriminate between")
print("passages — the retrieval is being ignored, not used. That is a")
print("diagnosable condition, and section 12 explains what causes it.")
```

The diagnostic value here is real. Suppose a RAG system retrieves the correct
passage and still answers wrongly. There are two very different explanations.
Either the model attended to the right passage and reasoned badly, or it never
attended to it. The attention distribution tells them apart. The fixes are
completely different. In the first case, you need better prompting or a stronger
model. In the second, you need better embeddings or *reranking* (re-sorting the
retrieved passages) ({{ch:rag-failures}}).

## 10. Production Considerations

**Latency is dominated by memory traffic, not arithmetic.**
{{maturity:ESTABLISHED}} During single-token decoding, attention reads the whole
KV cache, but it does only $O(nd)$ arithmetic on it. The *arithmetic intensity*
(FLOPs per byte moved) is close to one. Modern accelerators need far more than
that to stay busy. So decoding is *memory-bandwidth-bound*: the chip spends its
time waiting for data, not computing. This is why {{cite:shazeer2019}} attacks
the cache *size* rather than the FLOP count. It is also why a GPU can look
almost idle while it generates tokens slowly.

An everyday picture: a fast cook with a slow waiter. The cook is idle most of
the time, waiting for ingredients to arrive.

**Prefill and decode behave in opposite ways.** *Prefill* is processing the
prompt. It computes attention over all $n$ positions at once: large matrix
products, limited by compute, with excellent use of the hardware. *Decode* is
generating each following token. It is one query against a growing cache:
limited by memory, with poor use of the hardware. A serving system that treats
them the same will do at least one of them badly. That is why running prefill
and decode separately ("disaggregated") has become standard
({{ch:inf-distributed}}).

**KV cache memory sets the batch size, which sets the throughput.** From
{{eq:kv-cache-size}}, the cache grows linearly with both sequence length and
batch size. Throughput depends on batch size. Batch size is capped by whatever
memory the cache leaves free. So in effect, cache size decides throughput.
Grouped-query attention, cache quantisation, and paged allocation all attack
this same number.

**Precision needs care.** Before the softmax, scores can exceed the range that
fp16 can store. This happens when sequences are long, or when a head has learned
large query and key norms. The standard practice is to add up scores in fp32,
even when weights are fp16 or bf16. bf16 has the same exponent range as fp32, so
it is safer here, but it gives up some *mantissa* precision (fewer significant
digits).

**Observability.** Two cheap metrics catch most attention problems in
production. The first is the mean attention entropy (how spread out the weights
are) per layer and per head. The second is the fraction of attention mass that
lands on the first token. You can compute both from the weights you already have
during evaluation runs. Both move noticeably before quality drops in a way users
notice ({{ch:ops-observability}}).

## 11. Common Mistakes

**Applying the mask after the softmax.** If you zero weights after the softmax,
the remaining weights add up to less than one. That silently shrinks the output
by an amount that varies. The mask must be added, and applied before the
softmax, so that the weights are renormalised over the surviving positions.

**Using `-inf` in reduced precision.** As described in
{{sec:7-internal-mechanics}}, a fully masked row gives `NaN`. Use a large finite
negative value instead.

**Forgetting the scaling entirely.** This gives a model that trains but stalls
early. The symptom is nearly one-hot attention from the very first step, and
you cannot see it unless you look at the weights. It is one of the most common
bugs in hand-written attention.

**Scaling by $d_k$ instead of $\sqrt{d_k}$.** This shrinks the scores too much
and drives the softmax toward uniform. The model trains slowly, to a worse
result.

**Assuming $d_k = d_v$.** Nothing in {{eq:sdpa}} requires it. The two are equal
in most implementations by habit. Code that hard-codes that assumption breaks
the first time someone tries different values.

**Reading attention weights as explanations.** {{maturity:ESTABLISHED}} A high
attention weight means a position contributed to a weighted average, in one
layer, in one head. Information also flows through the residual stream, through
earlier layers, and through the feed-forward blocks. Attention weights are a
useful diagnostic and a poor explanation. The research literature is clear about
the difference.

**Confusing the causal mask with a padding mask.** Discussed in
{{sec:7-internal-mechanics}}. It is worth repeating, because the bug makes no
noise.

**Transposing the wrong axes in batched code.** `K.T` on a 4-D tensor reverses
*all* axes. The correct operation is `K.transpose(-2, -1)`. The resulting shape
error is usually caught at once, unless the batch and head dimensions happen to
be equal. Then it is not caught.

## 12. Failure Modes

**Entropy collapse.** The attention weights become nearly one-hot, the softmax
Jacobian goes to zero, and the head stops learning. Causes: missing or wrong
scaling, query and key norms that keep growing during training, or a learning
rate that is too high early on. You detect it by logging mean attention entropy
per head. A healthy head early in training sits well away from zero. Fixes
include query-key normalisation and warmup (starting with a small learning rate
and raising it gradually) ({{ch:dl-lr-schedules}}).

**Attention dispersion.** The opposite problem. The weights stay near uniform,
and the output is roughly the average of all values, which tells you nothing.
Causes: too much scaling; key and query projections that have shrunk to near
zero; or, in the retrieval setting of {{sec:9-practical-example}}, embeddings
that really cannot tell the passages apart. You detect it with the same entropy
metric, at the other extreme.

**Attention sinks.** {{maturity:EMERGING}} Trained models often put a large
share of attention mass on the first token, whatever its content. The leading
explanation: the softmax forces every row to sum to one, even when a head has
nothing useful to attend to. So the head learns to dump its weight somewhere
harmless, like a parking spot. This has a practical consequence. If you naively
throw away early tokens from the KV cache to save memory, quality drops far more
than their content would suggest.

**Length generalisation failure.** A model trained at one context length gets
worse on longer inputs, often sharply. Attention is involved in two ways. First,
the positional encodings are being pushed outside the range they saw in
training ({{ch:tf-positional}}). Second, with more positions in the softmax,
the largest weight any one position can get is lower, which changes the shape
of the distribution. This is a different problem from running out of memory,
and the fixes differ.

**Silent information leakage.** The masking bugs above do not raise errors.
They produce a model with suspiciously good training loss and poor generation
quality. The giveaway is a training loss far below what the architecture should
be able to reach. That is why the causal-mask assertion in
{{sec:8-implementation}} belongs in the test suite, not just in the chapter.

**Numerical overflow in long-context fp16.** In practice, scores grow with
sequence length, and the largest number fp16 can hold is about 65504. Add up in
fp32.

## 13. Alternatives

{#tbl:attention-alternatives caption="Scoring functions and attention variants, with what each trades away. Only the first two rows compute the same function as eq. 63.2."}

| Approach | Score function | Cost | Trade-off |
|---|---|---|---|
| Scaled dot-product {{cite:vaswani2017}} | $\vec{q}\T\vec{k}/\sqrt{d_k}$ | $O(n^2 d)$ | The baseline |
| FlashAttention {{cite:dao2022flash}} | identical | $O(n^2 d)$ time, $O(n)$ memory | Exact; needs a fused kernel |
| Additive {{cite:bahdanau2015}} | $\vec{w}\T\tanh(\mat{W}_q\vec{q} + \mat{W}_k\vec{k})$ | $O(n^2 d)$, larger constant | More expressive per pair; not a single matmul, so far slower in practice |
| Multiplicative {{cite:luong2015}} | $\vec{q}\T\mat{W}\vec{k}$ | $O(n^2 d)$ | A learned bilinear form; subsumed by the QK circuit of eq. 63.16 |
| Multi-query {{cite:shazeer2019}} | identical, shared K/V | $O(n^2 d)$ time, cache ÷ $h$ | Small quality loss for a large cache reduction |
| Linear attention | kernel feature map | $O(n d^2)$ | Loses the softmax's sharpness; quality gap on many tasks |
| Sparse / windowed | restricted to a subset | $O(n w d)$ | Reintroduces a locality inductive bias |

Two points about this table matter more than its contents.

First, **FlashAttention is not an approximation.** It computes exactly
{{eq:sdpa}}, bit for bit, apart from tiny rounding differences that come from
adding numbers in a different order. It only changes where the in-between
values are kept. People often group it with the approximate methods. That
misunderstands what it did.

Second, **the approximate methods were mostly driven by the memory problem.**
Once that problem had an exact solution, the case for accepting worse quality to
avoid it became much weaker. The methods that are still worth it are the ones
that also shrink the KV cache, which FlashAttention does not touch.
{{ch:tf-efficient}} works through this properly.

## 14. Evaluation

Attention is a component, not a whole system. So "evaluating" it means two
different activities.

**Verifying an implementation.** The specification is the three properties
asserted in {{sec:8-implementation}}:

- rows of $\mat{A}$ form probability distributions;
- the output is a convex combination of value rows;
- masking zeroes exactly the intended entries, and the rest renormalise.

Add three more tests: a gradient check against autograd or finite differences;
a comparison against a reference implementation in float64 (high precision); and
a permutation-equivariance test. Together these come close to a complete
correctness suite, and all six run in under a second.

**Judging how a trained head behaves.** This is a different question, with
different tools:

- *Attention entropy*, per layer and per head, divided by $\log n$ (the largest
  possible value). It tracks whether heads are picking out anything at all.
- *Attention distance*: the mean $|i - j|$ weighted by $A_{ij}$. In plain
  words, how far away the head usually looks. It shows whether a head does local
  or long-range work, and it usually differs sharply between layers.
- *Ablation.* Switch off one head and measure how task performance changes.
  This is the only one of these tools that shows a head actually *causes*
  something. It often contradicts what the weights suggest.
- *Sink fraction*: the attention mass on position 0.

> WARNING: Do not treat attention weights as a faithful explanation of what the
> model does. {{maturity:ESTABLISHED}} A large body of research shows that you
> can change attention distributions a lot while the predictions barely change.
> That means they cannot be the only causal path. Use them as measuring
> instruments, and use ablation when you need to claim cause and effect.
> {{ch:rai-interpretability}} treats this properly.

## 15. Advanced Concepts

**The QK circuit as a bilinear form.** {{eq:qk-circuit}} showed that only the
product $\mat{W}^{Q}\mat{W}^{K\top}$ affects the forward pass. Studying that
combined matrix directly tells you more than examining either factor. You can
look at its eigenstructure (its main directions), its rank, and which
token-embedding directions it links together. This is the basis of the
"circuits" view of Transformer interpretability.
{{maturity:EMERGING}}

**Low-rank structure in attention matrices.** In practice, the attention matrix
after the softmax is often close to *low-rank*: it can be described with far
fewer numbers than its full size. This inspired a family of efficient-attention
methods. The measured claim is better supported than the theory offered to
explain it. And it does not hold equally across all layers or heads.
{{maturity:EXPERIMENTAL}}

**Softmax-with-a-null-option.** Add a constant to the softmax denominator, with
no matching term on top. Then a row can sum to less than one. That gives a head
the option of attending to nothing. This is a direct response to the
attention-sink observation. It is a small change, with reported benefits for
quantisation, and it is still not standard practice.
{{maturity:EXPERIMENTAL}}

**Online softmax and the tiling recurrence.** The key idea behind
{{cite:dao2022flash}} is that you can compute a softmax in a single streaming
pass. You keep a running maximum and a running sum. When the maximum changes,
you rescale what you have added up so far. That lets you compute the softmax
tile by tile, combining the tiles in any grouping. So attention can be computed
without ever building $\mat{A}$ in full. Working through the recurrence yourself
is the fastest way to understand modern attention kernels.
{{maturity:ESTABLISHED}}

**Attention as kernel smoothing.** {{eq:sdpa-elementwise}} is a
*Nadaraya-Watson kernel regression estimator* with an exponential kernel,
evaluated at the query point. That is a classic statistics method that predicts
a value by averaging nearby examples, weighting closer ones more. The connection
is exact. It gives you a statistical vocabulary for reasoning about attention:
bandwidth, the bias-variance trade-off, effective sample size. The bandwidth
(how wide the averaging window is) is $\sqrt{d_k}$. {{maturity:ESTABLISHED}}

## 16. Connection to Previous Chapters

{{ch:tf-why-attention}} set out the problem. Recurrence forced information
through a fixed-size bottleneck, and it prevented parallelism along the
sequence. This chapter answers the first half of that. The second half,
parallelism, follows because {{eq:sdpa}} is two matrix multiplications and a
softmax, with no loop over positions.

Many earlier ideas come together here:

- the dot product of {{ch:math-vectors}} is the similarity measure;
- the matrix multiplication of {{ch:math-matrices}} computes all pairs at once;
- the variance of sums from {{ch:math-covariance}} justifies the scaling factor;
- the softmax of {{ch:dl-activations}} is the normaliser;
- the chain rule of {{ch:dl-backprop}} makes {{sec:6-mathematical-foundation}}
  workable.

This chapter is where Part I stops being preparation and starts carrying real
weight.

Looking forward: {{ch:tf-multi-head}} runs several of these in parallel. That is
where the rank constraint of {{eq:qk-circuit}} pays off. {{ch:tf-positional}}
supplies the order information that {{eq:permutation-equivariance}} proves is
missing. {{ch:tf-masking-kv}} develops masking and the KV cache in full.
{{ch:tf-complexity}} and {{ch:tf-efficient}} take up the cost analysis of
{{sec:6-mathematical-foundation}}. Every later part that uses a Transformer,
which is most of them, rests on this operation.

## 17. Exercises

**Beginner**

1. For $\mat{Q}, \mat{K} \in \R^{10 \times 64}$ and $\mat{V} \in \R^{10 \times 32}$,
   give the shape of $\mat{Q}\mat{K}\T$, of $\mat{A}$, and of the output.
2. Compute $\softmax([1, 0, 1])$ by hand to three decimal places. Then compute
   $\softmax([2, 0, 2])$ and describe how the distribution changed.
3. Explain in two sentences why the mask must be applied before the softmax,
   not after.
4. Using {{eq:kv-cache-size}}, compute the KV cache in gigabytes for a 40-layer
   model with 40 heads of dimension 128, at 4096 tokens, in bf16.

**Intermediate**

5. Check {{eq:worked-scores}} by hand. Then compute the softmax of all three
   rows of {{eq:worked-scaled}}. Which position spreads its attention most
   widely, and why?
6. Prove that the output of attention lies within the convex hull of the value
   vectors. What does this tell you about the output's norm?
7. Show that softmax does not change when you add a constant to every logit.
   Explain how the NumPy implementation in {{sec:8-implementation}} uses this.
8. A colleague proposes dividing by $d_k$ rather than $\sqrt{d_k}$. Predict the
   effect on attention entropy at $d_k = 128$. Then change the experiment in
   {{sec:8-implementation}} to test your prediction.
9. Build a concrete case where a causal mask alone fails to stop a query from
   attending to padding in a right-padded batch. Give the sequence lengths and
   the offending pair of indices.

**Advanced**

10. Prove {{eq:permutation-equivariance}} from first principles. Be explicit
    about why $\mat{P}\T\mat{P} = \mat{I}$ is needed and where it is used.
11. Derive {{eq:grad-softmax}} from {{eq:softmax-jacobian}}. Show why the
    row-sum term appears, and why each row of $\partial\Loss/\partial\mat{S}$
    must sum to zero.
12. Suppose the components of $\vec{q}$ and $\vec{k}$ have variance $\sigma^2$
    rather than 1. What scaling factor brings the score variance back to 1? Why
    is the fixed $1/\sqrt{d_k}$ still the right engineering choice?
13. Derive the online-softmax recurrence. You are given a running maximum $m$
    and running sum $\ell$ over a prefix, and a new block of scores. Give the
    update rule that produces the correct overall softmax. This is the core of
    {{cite:dao2022flash}}.

**Implementation**

14. Extend the NumPy implementation to support a separate padding mask of shape
    $(m,)$, combined with the causal mask. Write the test that would have caught
    the bug in Exercise 9.
15. Implement attention with an explicit loop over query positions. Check it
    against the vectorised version. Then time both at $n \in \{64, 256,
    1024\}$ and plot time against $n$. Confirm the quadratic scaling.
16. Implement the backward pass of {{sec:6-mathematical-foundation}} in NumPy,
    with no autograd. Check it against finite differences.
17. Add measurements to a forward pass that report per-head attention entropy
    and mean attention distance. Run it on a small pretrained model, and
    describe how the two numbers change with depth.
18. Implement a memory-efficient attention that processes keys in blocks of size
    $b$, keeping the running softmax statistics of Exercise 13. Check that it
    matches the reference to float64 tolerance. Measure peak memory against
    $b$.

**Reasoning**

19. Attention is permutation-equivariant, so a Transformer without positional
    information cannot tell word orders apart. Why, then, does such a model
    still do far better than chance on many language tasks?
20. Entropy collapse and attention dispersion are both problems, and both are
    detected by the same metric. Suppose you have only a single entropy number
    for a head. What else would you need to know to decide which problem, if
    either, you are looking at?

## 18. Interview Questions

**Beginner**

1. Write the scaled dot-product attention equation and explain each term.
2. What are queries, keys and values, and why do you need three?
3. Why use a softmax, rather than simply dividing the scores by their sum?
4. What is the difference between self-attention and cross-attention?

**Intermediate**

5. Why divide by $\sqrt{d_k}$? Derive it.
6. What is the time and memory complexity of attention? Are they the same kind
   of problem?
7. What is a KV cache, and what problem does it solve? What does it cost?
8. Why does self-attention need positional encodings?
9. Walk through how a causal mask is implemented, and why it is applied where
   it is.

**Advanced**

10. Attention weights are often shown as explanations of model behaviour. Make
    the case against that practice.
11. Why does decoding leave a GPU underused while prefill does not?
12. What exactly does FlashAttention change, and what does it leave unchanged?
13. Derive the backward pass through the softmax in attention. Why does it not
    need the full Jacobian to be built?
14. Multi-query attention shares keys and values across heads. What does it
    cost in quality, and why is that cost usually worth paying?

**Senior / systems**

15. You are serving a 70B model, and throughput is a third of what you
    projected. Attention is the suspect. What do you measure, in what order, and
    what would each result tell you?
16. Design an attention variant for a 1M-token context. State your constraints,
    your approach, and what you are giving up.
17. A model trained at 4K context gets sharply worse at 16K, and memory is not
    the limit. List the possible causes and how you would tell them apart.

## 19. Research Questions

1. Read {{cite:bahdanau2015}}, {{cite:luong2015}} and {{cite:vaswani2017}} in
   that order. For each, identify the specific limitation of the earlier work
   it fixes. What did Vaswani et al. take over unchanged from Luong et al.?
2. {{cite:vaswani2017}} justifies the scaling factor in a footnote. The
   argument is rebuilt in {{sec:6-mathematical-foundation}}. What assumptions
   does that argument make, and under what training conditions do they fail?
   Design an experiment to detect the failure.
3. The attention-sink effect has several competing explanations in the
   research literature. Find two. Say what each predicts, and describe an
   experiment that would tell them apart.
4. Work through {{cite:dao2022flash}} and reproduce the tiling argument on
   paper. What is the arithmetic intensity of the tiled algorithm as a function
   of tile size, and where is the best value?
5. {{cite:shazeer2019}} reports a small quality cost for multi-query attention.
   Grouped-query attention sits between multi-query and multi-head. What
   decides the right number of groups, and does the answer depend on scale?
6. Attention is exactly Nadaraya-Watson kernel regression with an exponential
   kernel. Which results from nonparametric statistics carry over, and which are
   blocked because the kernel here is learned?

## 20. Chapter Summary

Scaled dot-product attention is a differentiable lookup by content. Each
position produces three vectors: a query describing what it needs, a key
advertising what it offers, and a value carrying what it contributes. Each
query is scored against all keys by dot product. The scores are scaled by
$1/\sqrt{d_k}$, turned into weights by a row-wise softmax, and used to take a
convex combination (weighted average) of the values.

The scaling factor is not arbitrary. Take two $d_k$-dimensional random vectors
with unit-variance components. Their dot product has variance $d_k$, so raw
scores grow as $\sqrt{d_k}$. Without scaling, the softmax saturates at
initialisation, its Jacobian vanishes, and no gradient reaches the query and key
projections. The factor $\sqrt{d_k}$ brings the score standard deviation back to
one. That is why it is a square root, and not $d_k$ itself.

There are three projections rather than one because matching and contributing
are different jobs. Separating keys from values lets a position be found for one
reason and contribute something else. Most of what trained heads do depends on
this.

The operation is permutation-equivariant, so it has no sense of order at all.
Position must be supplied separately. It costs $O(n^2 d)$ arithmetic and, in a
naive implementation, $O(n^2)$ memory. But only the first of those is built in.
FlashAttention uses that fact to compute exactly the same function in linear
memory.

In deployment, attention's cost is dominated by KV-cache memory traffic, not
arithmetic. That has three consequences. Generation is memory-bandwidth-bound.
Cache size decides the batch size you can reach, and so the throughput. And
sharing keys and values across heads is worth a small loss in quality.

The typical failure modes are entropy collapse, dispersion, sinks,
length-generalisation failure, and silent masking bugs. You can detect all of
them with two cheap metrics, attention entropy and sink fraction. Both belong in
any serious evaluation setup.

## 21. Further Reading

**Primary sources.** Read {{cite:vaswani2017}} for the architecture and the
scaling factor. Read section 3.2 closely, and notice that the justification for
$1/\sqrt{d_k}$ appears in a footnote. Read {{cite:bahdanau2015}} and
{{cite:luong2015}} for the history, in that order: Bahdanau for why soft
alignment was needed, Luong for why the dot product replaced the additive
network. Read {{cite:sukhbaatar2015}} to see the key/value split arriving before
the names did.

**Systems.** Read {{cite:dao2022flash}} for the IO-aware reformulation (a
version designed around the cost of moving data). The tiling and online-softmax
derivation in section 3 is the part to work through. Read {{cite:shazeer2019}}
for multi-query attention and, more importantly, for its reframing of decoding
as a memory-bandwidth problem.

**In this book.** {{ch:tf-multi-head}} covers multiple heads, and why the rank
constraint of {{eq:qk-circuit}} matters. {{ch:tf-positional}} covers what
{{eq:permutation-equivariance}} makes necessary. {{ch:tf-masking-kv}} covers
masking and caching in depth. {{ch:tf-complexity}} and {{ch:tf-efficient}} cover
the cost analysis and its fixes. {{ch:q-memory-math}} covers the cache
arithmetic in a serving setting. {{ch:rai-interpretability}} explains why
attention weights are not explanations.
