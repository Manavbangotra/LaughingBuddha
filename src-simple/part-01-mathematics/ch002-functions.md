---
id: math-functions
number: 2
part: I
tier: focused
status: reviewed
requires: [math-notation]
provides: [function-term, function-composition, monotonic-function, logarithm,
           exponential-function, logistic-function]
citations: [deisenroth2020]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Say what makes a rule a function, and spot rules that are not functions.
2. Compose functions (feed one into another), and explain why $f \circ g$
   applies $g$ first.
3. Work with exponents and logarithms easily, using their identity laws.
4. Explain the three properties that make logarithms essential in machine
   learning. They turn products into sums, they squash huge ranges, and they
   keep things in the same order.
5. Derive the log-sum-exp trick, and explain the numerical failure it prevents.
6. Define the logistic function and derive its derivative. Explain what
   saturation is and why it stops learning.
7. Explain what a monotonic (always-increasing) transformation keeps the same,
   and why that lets you optimise a log-likelihood instead of a likelihood.

## 2. Why This Matters

A surprisingly small family of functions does almost all the work in machine
learning. Exponentials and logarithms are two of them. The third is the
logistic curve, which is built from both.

They are not there for decoration. Every probability a model produces passes
through an exponential. Every loss you minimise passes through a logarithm.
When a model prints `nan` ("not a number") during training, the cause is very
often an exponential that overflowed (got too big for the computer to store) or
the logarithm of zero. When gradients vanish and a network stops learning, the
cause is very often a logistic function that saturated, meaning it got stuck at
its flat end. These are not rare, exotic failures. They are the two most common
ways training breaks. Both come from the functions in this chapter.

There is also a deeper reason. Composition is the idea that makes deep learning
*deep*. A neural network is nothing more than a long chain of simple functions,
applied one after another. If you understand composition here, the chain rule
in {{ch:math-derivatives}} will feel natural rather than random. And
backpropagation in {{ch:dl-backprop}} will feel like careful bookkeeping rather
than magic.

## 3. Prerequisites

You need {{ch:math-notation}} for function signatures, set and interval
notation, and summation. You also need secondary-school algebra: rearranging
equations, and knowing what a power means.

## 4. Intuitive Explanation

### 4.1 A function is a reliable machine

A {{term:function-term}} is a machine with one slot and one output. Its key
quality is *reliability*. Put the same thing in twice and you get the same
thing out twice.

That is all the formal definition says. It is worth slowing down on, because
people tend to skip it. Take the rule "$y$ is a number whose square is $x$".
This is **not** a function of $x$. For $x = 9$ it offers both $3$ and $-3$ and
refuses to choose. Now take the rule "$y = \sqrt{x}$, the non-negative root".
This *is* a function. The words "non-negative" settle which answer you get.

This matters in practice. A model is a function from inputs to outputs. Suppose
the same input can give different outputs. Then you do not have a function. You
have something with hidden state (memory you cannot see) or randomness inside
it. Debugging that is a completely different kind of problem. Much of the
discipline in {{ch:mle-reproducibility}} is about forcing systems to behave like
functions.

In plain words: a function is like a good vending machine. Press B4 and you
always get the same snack, never a surprise.

### 4.2 Composition, and why it reads backwards

Composition is chaining. You take the output of one machine and feed it into
the next.

$$
(f \circ g)(x) = f(g(x))
$$ (eq:composition)

The notation reads right to left, which is a real and lasting nuisance.
$f \circ g$ means *$g$ first, then $f$*. The reason is that it copies the way
the written-out form $f(g(x))$ nests. The input $x$ goes into the innermost
bracket, and you work outwards.

A three-layer neural network is literally this:

$$
\text{model} = f_3 \circ f_2 \circ f_1
$$ (eq:network-composition)

Data goes in at $f_1$ and comes out of $f_3$. Everything hard about training
deep networks follows from this structure. The layers are chained, not added
side by side. So a change in $f_1$ affects everything after it. And when the
final answer is wrong, you have to trace the blame backwards through the chain.
That tracing is the chain rule ({{ch:math-derivatives}}). Doing it
systematically, layer by layer, is backpropagation ({{ch:dl-backprop}}).

In plain words: it is like a relay race. If the team loses, you have to work
back through every runner to see who lost time.

### 4.3 Exponentials grow at a rate equal to their size

You get an exponential function when a quantity grows at a rate set by how much
of it there already is. The more you have, the faster it grows. Compound
interest works like this. So does population growth. So does the number of
parameters in the biggest AI models over the last decade.

The special base $e \approx 2.71828$ is not chosen because it is "natural" in
any everyday sense. It is chosen because it makes calculus clean: $e^x$ is the
only function that is its own derivative. In plain words, its slope at every
point equals its height at that point. Every other exponential is $e^x$ in
disguise, since $b^x = e^{x \ln b}$.

The important practical fact about exponentials is how violently they grow.
$e^{10} \approx 22{,}026$. $e^{100} \approx 2.7 \times 10^{43}$, a number with
44 digits. $e^{800}$ overflows a 64-bit float, the standard way computers store
decimals. That is why you must exponentiate raw scores with care.
{{sec:6-mathematical-foundation}} shows how.

### 4.4 Logarithms are the undo button, and three other things

The {{term:logarithm}} undoes exponentiation. $\log_b(x)$ answers the question
"what power of $b$ gives $x$?" That is the definition. But it undersells why
logarithms appear all over this book. They do three separate jobs.

**They turn multiplication into addition.** $\log(ab) = \log a + \log b$. This
is not just handy. It is what makes likelihoods computable at all. Take the
probability of a thousand independent observations. It is a product of a
thousand numbers, each less than one. On a computer that product underflows:
it gets so tiny that it rounds to exactly zero. Its logarithm, though, is a sum
of a thousand negative numbers. That behaves perfectly well.

In plain words: multiplying many small fractions together is like halving a
pizza a thousand times. You end up with crumbs too small to see. Adding their
logs is like counting the halvings instead, which is easy.

**They squash scale.** The range from $10^{-9}$ to $10^{9}$ covers eighteen
orders of magnitude, that is, eighteen factors of ten. Under a natural log it
becomes just $-20.7$ to $20.7$. When a quantity spans many factors of ten, it is
usually best to think about it, plot it and search over it on a log scale. That
is why people tune learning rates as $10^{-3}$ versus $10^{-4}$ rather than as
$0.001$ versus $0.0001$.

**They keep order.** $\log$ is strictly increasing. So if $a > b$ then
$\log a > \log b$. This property lets you maximise a log-likelihood instead of a
likelihood and get the same answer. People make this swap so often that they
rarely mention it. It is valid only because $\log$ keeps order (its
*monotonicity*).

## 5. Formal Explanation

### 5.1 Functions, domain, codomain, range

A function $f: X \to Y$ gives each $x \in X$ exactly one $y \in Y$. The set $X$
is the **domain**, the allowed inputs. The set $Y$ is the **codomain**, where
outputs are allowed to land. And

$$
\operatorname{range}(f) = \{f(x) : x \in X\} \subseteq Y
$$ (eq:range)

is the **range**: the values the function actually reaches. The difference
matters. You can declare the logistic function to have codomain $\R$. But its
range is only the open interval $(0, 1)$.

A function is **injective** (one-to-one) if different inputs always give
different outputs. It is **surjective** (onto) if its range is all of $Y$. It is
**bijective** if it is both. Only bijections have inverses, that is, functions
that undo them exactly. That is why $\exp: \R \to (0,\infty)$ has the inverse
$\log$, but $x \mapsto x^2$ on all of $\R$ does not. (Both 3 and -3 square to 9,
so you cannot tell which one to go back to.)

### 5.2 Composition

Take $g: X \to Y$ and $f: Y \to Z$. Their composition $f \circ g: X \to Z$ is
defined by {{eq:composition}}. Composition is **associative**:
$(f \circ g) \circ h = f \circ (g \circ h)$. That means you can group the steps
however you like. But it is **not commutative**: $f \circ g \neq g \circ f$ in
general. That means you cannot swap the order.

Here is a quick counterexample worth keeping. Let $f(x) = x^2$ and
$g(x) = x + 1$. Then $(f \circ g)(2) = f(3) = 9$, while
$(g \circ f)(2) = g(4) = 5$.

Associativity is what lets you group a deep network into blocks any way you
like. You may treat layers 1–4 as one function or as four, and the result is
the same. Non-commutativity is why the order of layers matters. In plain words:
putting on socks then shoes is not the same as shoes then socks.

### 5.3 Exponents

For $b > 0$:

$$
b^{m}b^{n} = b^{m+n}, \qquad
\frac{b^{m}}{b^{n}} = b^{m-n}, \qquad
(b^{m})^{n} = b^{mn}
$$ (eq:exponent-laws)

$$
b^{0} = 1, \qquad b^{-n} = \frac{1}{b^{n}}, \qquad b^{1/n} = \sqrt[n]{b}
$$ (eq:exponent-special)

The {{term:exponential-function}} is $\exp(x) = e^{x}$. Its domain is $\R$ and
its range is $(0, \infty)$. Its defining feature is

$$
\frac{\dd}{\dd x}e^{x} = e^{x}, \qquad e^{0} = 1
$$ (eq:exp-derivative)

It is also *strictly positive everywhere*. That fact is used all the time. It is
why exponentiating a score always gives a positive number, which you can then
scale into a probability.

### 5.4 Logarithms

For $b > 0$, $b \neq 1$, and $x > 0$:

$$
y = \log_{b}(x) \iff b^{y} = x
$$ (eq:log-def)

The identity laws follow straight from {{eq:exponent-laws}}:

$$
\log(xy) = \log x + \log y, \qquad
\log\!\left(\frac{x}{y}\right) = \log x - \log y, \qquad
\log(x^{n}) = n\log x
$$ (eq:log-laws)

$$
\log_{b}(x) = \frac{\log_{c}(x)}{\log_{c}(b)}, \qquad
\log(1) = 0, \qquad
\log_{b}(b) = 1
$$ (eq:log-change-base)

> IMPORTANT: This book writes $\log$ for the **natural** logarithm, base $e$,
> everywhere. Most machine learning writing does the same. So quantities from
> information theory are measured in *nats* rather than bits, unless a passage
> says otherwise. The conversion is one nat $= 1/\ln 2 \approx 1.4427$ bits.
> Where a result is usually quoted in bits, the book converts it for you.

The rule that $x > 0$ is not a technicality. $\log(0) = -\infty$, and the log
of a negative number is not defined for real numbers. Both cases show up in
practice the moment a model gives probability zero to something that actually
happened.

### 5.5 Monotonicity, and why it licenses a substitution

A function is **monotonically increasing** if $x \le y \implies f(x) \le f(y)$.
In plain words, a bigger input never gives a smaller output. It is **strictly**
increasing if the second inequality is strict, so a bigger input always gives
a bigger output. A {{term:monotonic-function}} keeps things in order, and that
has an immediate consequence:

$$
\argmax_{x} f(x) = \argmax_{x} g(f(x)) \quad \text{for strictly increasing } g
$$ (eq:argmax-invariance)

The *place* where the maximum happens stays the same. The *value* of the
maximum changes. Since $\log$ is strictly increasing on $(0, \infty)$,

$$
\argmax_{\theta} \; p(\Data \given \theta)
  = \argmax_{\theta} \; \log p(\Data \given \theta)
$$ (eq:mle-log)

Maximum likelihood estimation (finding the parameters that make the data most
probable) is always done on the log-likelihood. The reasons are the numerical
ones from {{sec:4-intuitive-explanation}}. {{eq:mle-log}} is the permission
slip that lets you do it. Notice how much rests on a one-line property.

In plain words: if you rank students by their marks, or by their marks
squared, the same student comes top. The top score changes, but the winner
does not.

### 5.6 The logistic function

The {{term:logistic-function}}, also called the sigmoid, is

$$
\sigma(x) = \frac{1}{1 + e^{-x}}
$$ (eq:sigmoid)

Its domain is $\R$ and its range is $(0, 1)$, open at both ends. It is strictly
increasing. It sends $0 \mapsto 0.5$. It pushes large positive inputs towards 1
and large negative inputs towards 0. Its graph is an S-shaped curve.

Its useful identities are:

$$
\sigma(-x) = 1 - \sigma(x), \qquad
\sigma^{-1}(p) = \log\!\left(\frac{p}{1-p}\right), \qquad
\sigma'(x) = \sigma(x)\big(1 - \sigma(x)\big)
$$ (eq:sigmoid-identities)

The inverse is called the **logit** function. It is where the word
{{term:logit}} comes from, a word used all through Parts VII onward. A logit is
a value on the scale where the logistic function is the way back to a
probability. The middle identity says that a logit is the log-odds. The
*odds* are the probability that something happens divided by the probability
that it does not. The log-odds is the log of that ratio.

## 6. Mathematical Foundation

### 6.1 Deriving the logistic derivative

The third identity in {{eq:sigmoid-identities}} is unusually neat, and
{{ch:dl-backprop}} uses it. So it is worth deriving rather than just quoting.

Write $\sigma(x) = (1 + e^{-x})^{-1}$ and apply the chain rule. (For now, take
the chain rule on trust. {{ch:math-derivatives}} derives it.)

$$
\sigma'(x) = -1 \cdot (1 + e^{-x})^{-2} \cdot \frac{\dd}{\dd x}(1 + e^{-x})
$$

The inner derivative is $-e^{-x}$, so the two minus signs cancel:

$$
\sigma'(x) = \frac{e^{-x}}{(1 + e^{-x})^{2}}
$$ (eq:sigmoid-deriv-raw)

Now split the fraction on purpose:

$$
\sigma'(x)
  = \frac{1}{1 + e^{-x}} \cdot \frac{e^{-x}}{1 + e^{-x}}
  = \sigma(x) \cdot \frac{e^{-x}}{1 + e^{-x}}
$$

The second factor is $1 - \sigma(x)$, since

$$
1 - \frac{1}{1+e^{-x}} = \frac{(1+e^{-x}) - 1}{1+e^{-x}} = \frac{e^{-x}}{1+e^{-x}}
$$

which gives

$$
\sigma'(x) = \sigma(x)\big(1 - \sigma(x)\big)
$$ (eq:sigmoid-derivative)

> MATH NOTE: The practical point of {{eq:sigmoid-derivative}} is that you can
> write the derivative using only the output. During training, the backward
> pass can reuse the value it already worked out on the way forward. It does
> not need to keep the input. That is a real memory saving. It is one reason the
> sigmoid stayed popular long after better activation functions existed.

### 6.2 Saturation, and why it kills learning

{{eq:sigmoid-derivative}} is largest at $x = 0$, where $\sigma = 0.5$ and
$\sigma' = 0.25$. Away from zero it collapses fast:

{#tbl:sigmoid-saturation caption="The logistic function saturates quickly. By an input of ±10 the derivative has fallen by four orders of magnitude from its peak."}

| $x$ | $\sigma(x)$ | $\sigma'(x)$ |
|---|---|---|
| 0 | 0.5000 | 0.2500 |
| 2 | 0.8808 | 0.1050 |
| 5 | 0.9933 | 0.0066 |
| 10 | 0.99995 | 0.0000454 |
| 20 | 0.9999999979 | $2.1 \times 10^{-9}$ |

Read the table from top to bottom. As the input grows, the output creeps ever
closer to 1, and the slope shrinks towards nothing. This flattening is called
*saturation*.

Now remember {{eq:network-composition}}. A deep network is a chain of
functions. By the chain rule, its gradient (the signal that tells each layer
how to change) is a *product* of each layer's derivative. Stack ten sigmoid
layers. Each one contributes at most $0.25$. So the gradient reaching the first
layer is at most $0.25^{10} \approx 10^{-6}$ of the signal. That is about one
millionth. And that is the *best* case, at the peak of the derivative. In the
saturated region it is far, far smaller.

In plain words: it is like a whisper passed down a line of ten people, where
each person repeats only a quarter of what they heard. The first person in line
hears almost nothing.

This is the vanishing-gradient problem. It is not a subtle effect or a matter
of tuning. It is plain arithmetic, and you can see it directly in
{{tbl:sigmoid-saturation}}. It is why ReLU replaced the sigmoid in hidden layers
({{ch:dl-activations}}). It is why residual connections exist
({{ch:tf-ffn-residual}}). In a different form, it is also why attention scores
are scaled by $1/\sqrt{d_k}$ ({{ch:tf-scaled-dot-product}}). The same failure
comes back all through the book in different costumes. This table is where you
meet it first.

### 6.3 The log-sum-exp trick

Here is a concrete numerical failure and the standard fix for it.

You need $\log \sum_{i} e^{z_i}$. This quantity appears in the bottom of every
softmax, and so in every classification loss. Take $z = [1000, 1001,
1002]$. Working out $e^{1000}$ directly overflows. The largest 64-bit float is
about $1.8 \times 10^{308}$, and $e^{710}$ is already bigger than that. The
naive calculation returns `inf` (infinity), and every number after it becomes
`nan`.

The fix rests on an exact identity. For any constant $c$:

$$
\log\sum_{i} e^{z_i}
  = \log\sum_{i} e^{z_i - c}e^{c}
  = \log\left(e^{c}\sum_{i} e^{z_i - c}\right)
  = c + \log\sum_{i} e^{z_i - c}
$$ (eq:logsumexp)

This holds for *every* $c$, so choose $c = \max_i z_i$, the biggest score. Then
the biggest exponential is exactly $e^{0} = 1$, and nothing can overflow. The
smallest terms may underflow to zero, but that does no harm. They would have
added almost nothing anyway.

For $z = [1000, 1001, 1002]$, take $c = 1002$. The shifted values are
$[-2, -1, 0]$. Their exponentials are $[0.135, 0.368, 1.0]$, which add up to
$1.503$. Then $\log(1.503) = 0.4076$, and the answer is $1002.4076$.

In plain words: instead of handling three enormous numbers, you measure each
one relative to the biggest. Then you add the biggest back at the end.

> PRODUCTION TIP: Never write `np.log(np.sum(np.exp(z)))`. Use
> `scipy.special.logsumexp`, or subtract the maximum yourself. The same idea is
> behind the subtract-the-max step inside every stable softmax, including the
> one in {{ch:tf-scaled-dot-product}}. This is the single most common source of
> `nan` in hand-written model code.

### 6.4 Why exponentiate to get probabilities

{{ch:math-notation}} showed the softmax without saying why it works. Why take
exponentials, rather than just divide each raw score by the total? You can now
see the reasons:

- Scores can be negative, but probabilities cannot. $\exp$ maps
  $\R \to (0,\infty)$, so every result is positive.
- Dividing raw scores by their total fails whenever the total is zero or
  negative. It also gives negative "probabilities" for negative scores.
- With exponentials, the result depends only on the *differences* between
  scores, since $e^{z_i - c}/\sum_j e^{z_j - c}$ does not depend on $c$. Adding
  the same constant to every score leaves the probabilities unchanged. That is a
  useful property, and it is exactly what {{eq:logsumexp}} takes advantage of.

## 7. Implementation

```python {tier=A name=functions-and-logs}
"""Exponentials, logarithms, the logistic curve, and the log-sum-exp trick.

Every identity stated in the chapter is checked numerically here rather than
taken on trust.
"""
import numpy as np

# --- eq. 2.4 / 2.6: exponent and logarithm laws -----------------------------
x, y, n = 7.0, 3.0, 4
assert np.isclose(np.exp(x) * np.exp(y), np.exp(x + y))
assert np.isclose(np.log(x * y), np.log(x) + np.log(y))
assert np.isclose(np.log(x / y), np.log(x) - np.log(y))
assert np.isclose(np.log(x ** n), n * np.log(x))
print("exponent and logarithm laws verified")

# --- logarithms compress scale ----------------------------------------------
values = np.array([1e-9, 1e-3, 1.0, 1e3, 1e9])
print("\nvalues :", values)
print("log10  :", np.log10(values), " <- 18 orders of magnitude become 18 units")


# --- the logistic function and its derivative -------------------------------
def sigmoid(x):
    """Numerically stable logistic function.

    The naive form 1/(1 + exp(-x)) overflows for large negative x, because
    exp(-x) becomes inf. For x < 0 the algebraically identical form
    exp(x)/(1 + exp(x)) keeps every exponent negative and cannot overflow.
    """
    out = np.empty_like(x, dtype=float)
    pos, neg = x >= 0, x < 0
    out[pos] = 1.0 / (1.0 + np.exp(-x[pos]))
    ex = np.exp(x[neg])
    out[neg] = ex / (1.0 + ex)
    return out


def sigmoid_derivative(x):
    """eq. 2.16 — expressible in terms of the output alone."""
    s = sigmoid(x)
    return s * (1.0 - s)


xs = np.array([0.0, 2.0, 5.0, 10.0, 20.0])
print(f"\n{'x':>6} {'sigma(x)':>14} {'sigma-prime(x)':>16}")
for xi, s, d in zip(xs, sigmoid(xs), sigmoid_derivative(xs)):
    print(f"{xi:>6.1f} {s:>14.10f} {d:>16.3e}")

# eq. 2.14: the symmetry identity, and the peak derivative of 1/4
assert np.allclose(sigmoid(-xs), 1.0 - sigmoid(xs))
assert np.isclose(sigmoid_derivative(np.array([0.0]))[0], 0.25)

# The naive form really does overflow where the stable one does not.
with np.errstate(over="ignore"):
    naive = 1.0 / (1.0 + np.exp(-np.array([-800.0])))
print(f"\nnaive sigmoid(-800) = {naive[0]}  (overflow in exp(800))")
print(f"stable sigmoid(-800) = {sigmoid(np.array([-800.0]))[0]}")

# --- vanishing gradients are just multiplication -----------------------------
print("\nGradient reaching layer 1 through a stack of sigmoids, best case:")
for depth in (1, 5, 10, 20):
    print(f"  depth {depth:>2}: {0.25 ** depth:.3e}")


# --- eq. 2.18: the log-sum-exp trick ----------------------------------------
def logsumexp(z):
    c = np.max(z)
    return c + np.log(np.sum(np.exp(z - c)))


z = np.array([1000.0, 1001.0, 1002.0])
with np.errstate(over="ignore", invalid="ignore"):
    naive_lse = np.log(np.sum(np.exp(z)))
print(f"\nnaive  log-sum-exp: {naive_lse}")
print(f"stable log-sum-exp: {logsumexp(z):.4f}")
assert np.isclose(logsumexp(z), 1002.4076, atol=1e-4)

# It agrees with the naive form wherever the naive form works at all.
small = np.array([1.0, 2.0, 3.0])
assert np.isclose(logsumexp(small), np.log(np.sum(np.exp(small))))
print("stable and naive agree on inputs the naive form can handle")

# --- eq. 2.12: monotonicity preserves the argmax ----------------------------
rng = np.random.default_rng(0)
likelihoods = rng.random(8) + 0.01
assert likelihoods.argmax() == np.log(likelihoods).argmax()
print("\nargmax of a likelihood == argmax of its log (eq. 2.13)")
print(f"  max likelihood {likelihoods.max():.4f} at index {likelihoods.argmax()}")
print(f"  max log-lik   {np.log(likelihoods).max():.4f} at index "
      f"{np.log(likelihoods).argmax()}  <- same index, different value")

# --- why products of probabilities need logs --------------------------------
probs = rng.uniform(0.3, 0.9, size=2000)
print(f"\nproduct of 2000 probabilities : {np.prod(probs)}  <- underflowed to 0")
print(f"sum of their logs             : {np.sum(np.log(probs)):.2f}  <- fine")
```

## 8. Practical Example

Binary classification (sorting things into two groups, labelled 0 and 1) is
where all three functions of this chapter meet.

A model gives a single real-number score $z$ for an input. The score has no
limits and can be positive or negative. Three steps turn it into a trained
classifier.

**Score to probability.** Apply the logistic function:
$\hat{p} = \sigma(z) \in (0,1)$. You can now read the score as the model's
probability that the label is 1.

**Probability to loss.** Use binary cross-entropy. For a true label
$y \in \{0, 1\}$:

$$
\ell(\hat{p}, y) = -\big[y\log\hat{p} + (1-y)\log(1-\hat{p})\big]
$$ (eq:bce)

The structure works like an indicator, so only one term survives for each
example. When $y = 1$ the loss is $-\log\hat{p}$. When $y = 0$ it is
$-\log(1-\hat{p})$. Either way, it is the negative log of the probability the
model gave to what actually happened. That is exactly {{eq:nll}} from
{{ch:math-notation}}, narrowed down to two classes.

**Loss to gradient.** Combine {{eq:bce}} with {{eq:sigmoid-derivative}} and you
get a strikingly simple result. {{ch:ml-logistic}} derives it:

$$
\frac{\partial \ell}{\partial z} = \hat{p} - y
$$ (eq:bce-gradient)

The gradient with respect to the score is just the prediction error: what the
model said minus what was true. The $\sigma(1-\sigma)$ factor from the sigmoid's
derivative cancels exactly against a matching factor from the logarithm in the
loss.

> IMPORTANT: That cancellation is why pairing the logistic function with
> cross-entropy loss is not an arbitrary choice. Pair a sigmoid with squared
> error instead, and the $\sigma'$ factor survives. Then a confidently wrong
> prediction sits deep in saturation, where $\sigma' \approx 0$. It produces
> almost no gradient, so the model cannot correct itself. In plain words: the
> more badly wrong the model is, the less it learns. That is why classification
> uses cross-entropy and not mean squared error. The choice is made for us by
> {{eq:sigmoid-derivative}}.

> PRODUCTION TIP: In practice, never work out $\sigma(z)$ and then take its
> logarithm as a separate step. Libraries provide a fused (combined) operation,
> such as `torch.nn.BCEWithLogitsLoss` or `scipy.special.log_expit`. It uses the
> log-sum-exp trick inside and stays stable for scores of any size. Doing the
> two steps separately is a common source of `nan` in training logs, and it is
> hard to track down.

## 9. Common Mistakes

**Reading $f \circ g$ left to right.** It applies $g$ first. Almost everyone
gets this wrong at least once.

**Taking the log of zero.** $\log(0) = -\infty$, and it spreads to every number
computed from it. Any probability going into a logarithm should be clipped
(held) a little away from zero. Or it should come from a fused log-probability
operation that never actually produces the raw probability.

**Computing `exp` before `log`.** The log-sum-exp trick exists exactly to avoid
this. Use the fused library function.

**Assuming $\log$ means base 10.** In this book, and in most machine learning
writing, it means base $e$. In some engineering fields it means base 10. In
information theory it often means base 2. Check which one is meant.

**Believing $\log(x + y) = \log x + \log y$.** It is false. The identity is for
*products*, not sums. This is the single most common algebra mistake in the
subject. There is no simple way to expand the log of a sum. In a sense, that is
exactly why log-sum-exp needs a trick at all.

**Pairing a sigmoid with squared error.** See {{sec:8-practical-example}}. It
does train, but badly. The reasons stay hidden unless you look at the gradient.

**Forgetting that the range is open.** $\sigma(x)$ never equals 0 or 1. Code
that tests `if p == 1.0` will never fire in theory. And code that assumes a
probability can reach its limits will be surprised when a floating-point value
rounds to exactly that limit.

## 10. Connection to Previous Chapters

{{ch:math-notation}} supplied the function signatures and summation notation
that this chapter builds on. It showed {{eq:nll}} without explaining why it has
a logarithm. {{sec:4-intuitive-explanation}} of this chapter gives that
explanation.

Looking forward: {{ch:math-derivatives}} derives the chain rule that
{{sec:6-mathematical-foundation}} took on trust. {{ch:math-probability}} uses
$\log$ to make products of probabilities manageable. {{ch:math-random-vars}}
uses $\exp$ in the Gaussian density (the bell curve). {{ch:math-optimization}}
builds cross-entropy from {{eq:bce}}. {{ch:dl-activations}} takes up saturation
and the alternatives to the sigmoid. {{ch:ml-logistic}} derives
{{eq:bce-gradient}} in full. The inverse of the {{term:logistic-function}} gives
its name to the {{term:logit}}s that fill Parts VII onward.

The composition in {{eq:network-composition}} is the structural idea that makes
{{part:6}} possible at all.

## 11. Exercises

**Beginner**

1. For $f(x) = 2x + 1$ and $g(x) = x^2$, work out $(f \circ g)(3)$ and
   $(g \circ f)(3)$. Confirm that they differ.
2. Simplify $\log(8) - \log(2)$ and $\log(2^{10})$ without a calculator.
3. Work out $\sigma(0)$, $\sigma(2)$ and $\sigma(-2)$ to four decimal places.
   Check the symmetry identity in {{eq:sigmoid-identities}}.
4. Turn the probability $0.8$ into a logit, then turn it back.
5. State the domain and range of $\exp$, $\log$ and $\sigma$.

**Intermediate**

6. Show that $b^{x} = e^{x\ln b}$. Use it to write $2^{x}$ in terms of $\exp$.
7. Explain why $\log$ has domain $(0, \infty)$ rather than $[0, \infty)$. What
   does this mean in practice for a model that gives probability zero to an
   event that actually happened?
8. Check {{eq:logsumexp}} with algebra. Then use it to work out
   $\log(e^{500} + e^{501})$ by hand.
9. A model gives the score $z = -6$. What probability does that mean, and what
   is $\sigma'(-6)$? What does the second number tell you about how quickly
   this prediction can be corrected?
10. Prove {{eq:argmax-invariance}} for a strictly increasing $g$. Where exactly
    does the proof need *strictly* increasing, rather than just never
    decreasing?

**Advanced**

11. Derive the logit function $\sigma^{-1}(p) = \log(p/(1-p))$ from
    {{eq:sigmoid}} by solving for $x$.
12. Prove that $\sigma'(x) = \sigma(x)(1 - \sigma(x))$ a different way from
    {{sec:6-mathematical-foundation}}: write $\sigma(x) = \frac{1}{2}(1 +
    \tanh(x/2))$ and differentiate.
13. The softmax with two classes reduces to a sigmoid. Show this step by step,
    and say what plays the role of $z$.
14. Show that $\log$ is the *only* continuous function (up to a constant
    factor) with $f(xy) = f(x) + f(y)$ for all positive $x, y$. What does this
    tell you about why logarithms turn up wherever independence does?

**Implementation**

15. Write your own `logsumexp` and test it against `scipy.special.logsumexp` on
    inputs across $[-1000, 1000]$. Then find an input where a naive version
    returns `nan` and yours does not.
16. Implement binary cross-entropy two ways: from probabilities, and fused from
    logits. Find a score size at which the first gives `inf` and the second
    does not.
17. Plot $\sigma$ and $\sigma'$ on $[-10, 10]$. Mark the region where
    $\sigma' < 0.01$. Say what fraction of the plotted range it covers.

**Reasoning**

18. People usually search learning rates on a logarithmic grid
    ($10^{-2}, 10^{-3}, 10^{-4}$) rather than an evenly spaced one. Justify this
    using the scale-squashing property.
19. Cross-entropy punishes a confident mistake far more than an unsure one. Is
    that a good thing? Make up a situation where it is, and one where it makes a
    model fragile.

## 12. Chapter Summary

A function gives exactly one output for each input. That uniqueness is the
whole definition, and it is what makes a model possible to debug. Composition
chains functions together and reads right to left. A deep network is nothing
but a long composition. That is why the chain rule matters so much later.

The exponential function is always positive, with range $(0,\infty)$. It is its
own derivative. It grows fast enough to overflow floating point for inputs above
about 710. The logarithm undoes it. It earns its place everywhere through three
separate properties. It turns products into sums, which makes likelihoods
computable. It squashes many factors of ten into a small range, which is why
hyperparameters are searched on log scales. And it keeps order, which allows
you to maximise a log-likelihood in place of a likelihood.

The logistic function maps $\R$ into the open interval $(0,1)$, so a score with
no limits becomes a probability. Its derivative $\sigma(1-\sigma)$ peaks at
$0.25$ and collapses towards zero away from the middle. A deep network's
gradient is a product of such factors, so the collapse multiplies up. That is
the vanishing-gradient problem. It is arithmetic, not mystery.

The log-sum-exp trick says: subtract the maximum before taking exponentials.
It makes softmax and cross-entropy computable for scores of any size. It is an
exact identity, not an approximation. Forgetting it is the most common cause of
`nan` in hand-written training code.

Pairing the logistic function with cross-entropy makes the gradient with
respect to the score exactly $\hat{p} - y$. That happens because the sigmoid's
derivative cancels against the logarithm's. This cancellation is why
classification uses cross-entropy rather than squared error.

{{cite:deisenroth2020}} covers this material more briefly. If you want more
practice with the algebra, you will find it there.
