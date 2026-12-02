---
id: rsn-cot
number: 147
part: XVI
tier: full
status: draft
requires: [invariance-criterion, decoder-only, depth-vs-width]
provides: [serial-computation-budget, tokens-as-working-memory,
           length-generalisation-by-steps, per-step-error-compounding,
           trace-answer-untied, faithfulness-intervention, cot-scope]
citations: [nye2021scratchpads, wei2022cot, kojima2022zeroshotcot,
            merrill2024cotexpressive, turpin2023faithfulness,
            lanham2023faithfulness, sprague2024tocot, deepseek2025r1,
            yao2023tot]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Say exactly what *intermediate tokens* buy a network of fixed depth.
  Intermediate tokens are the words a model writes out before its final answer. You
  will see why what they buy is *serial steps* — steps done one after another — and
  not *intelligence*.
- Use that mechanism to predict which tasks chain-of-thought helps, and which it
  cannot help. *Chain-of-thought* means having the model write out its working.
- Work out how accuracy per step compounds (multiplies up) over a chain, and what
  that means for how long a chain should be.
- Explain why a stated reason can be fluent, sincere and completely unrelated to the
  answer.
- Run the *intervention* — a test where you change the trace on purpose — that
  measures whether a trace is *load-bearing* (whether the answer really depends on
  it), instead of reading it and hoping.

## 2. Why This Matters

{{ch:rsn-vs-generation}} ended with a measurement problem. Benchmark accuracy cannot
tell apart a system that computes an answer from one fitted to the surface form (the
wording) of the question. This chapter is about the one technique that is supposed
to fix that: having the model write out its reasoning. It is also about two things
people get wrong about that technique again and again.

The first mistake is about what it does. The popular story is that asking a model to
think step by step makes it *think harder*, or *slow down*, or *switch into a
different mode*. None of that describes a real mechanism. What actually happens is
narrow and precise, and much more useful to know. When the model writes a token and
then reads it back, it gets another pass through its own weights. (A *token* is a
word or piece of a word; the *weights* are the model's learned numbers.) A network of
fixed depth can do only a fixed number of operations one after another in each
*forward pass* — one run from input to output. Intermediate tokens are the only way
to get more of them.

That is the whole mechanism. Everything else in this chapter follows from it,
including the limits. If a task is hard because it needs many steps in a row,
intermediate tokens remove the difficulty. If the hard part is inside a single step,
they do nothing at all. {{cite:sprague2024tocot}} ran a *meta-analysis* (a study
combining results) over a hundred papers. It found exactly that pattern: large gains
on maths and symbolic reasoning, and close to nothing elsewhere.

The second mistake matters more, because real systems are built on it. A visible
chain of thought looks like an explanation. Teams read *traces* (the written-out
reasoning) to find bugs. They save them for audits. They build monitoring on the idea
that you can check a model by reading the reasoning it states. But the trace and the
answer are two outputs of one system. Each is trained by a different signal, and
nothing in training ties them together. {{cite:turpin2023faithfulness}} showed this.
Models used a bias that researchers had planted. They lost accuracy when the bias
pointed the wrong way. And they gave confident explanations that never mentioned the
bias. {{sec:9-practical-example}} builds a system with exactly that structure and
measures how far the two outputs drift apart. The number that matters is not how
wrong the explanations are. It is how *stable* their apparent quality stays while the
answers collapse. In plain words: the explanations keep sounding just as good even
when the answers go badly wrong.

Both halves of the chapter hold up the rest of {{part:16}}. The serial-steps result
is why spending more compute at test time helps at all
({{ch:rsn-test-time-compute}}). The compounding result is why self-consistency and
verification exist ({{ch:rsn-self-consistency}}). The faithfulness result is why
process supervision is different from outcome supervision ({{ch:rsn-supervision}}),
and why that difference matters.

## 3. Prerequisites

You need {{ch:rsn-vs-generation}}'s distinction between computing an answer and
fitting one. You also need its invariance criterion — the rule that changing the
wording must not change a correct answer. This chapter uses it twice, for different
reasons.

From {{part:7}} you need the shape of a *decoder-only transformer* — the kind of
model behind chatbots. Two facts matter: a forward pass goes through a fixed number of
layers, and tokens the model writes are fed back in as input.

From {{part:6}} you need depth versus width. Making a network wider adds *parallel*
capacity — more things at once. Making it deeper adds *sequential* capacity — more
things one after another. You cannot swap one for the other.

You do not need the reinforcement-learning material from {{part:9}} here. This
chapter is about what intermediate tokens *are*. How models are trained to write good
ones is the subject of {{ch:rsn-supervision}}.

## 4. Intuitive Explanation

Think about multiplying two three-digit numbers in your head.

You cannot do it in one go, and not because you are bad at arithmetic. The
calculation has a shape. First you work out the partial products, then you add them
up, and the sum depends on the partial products already being done. There is an
order, and you cannot squash it. What you *can* do is hold each partial result
somewhere while you work out the next one — on paper, or in your memory. That is what
makes the problem doable.

A neural network has the same limit, in a much more literal form. A forward pass runs
through $L$ layers. Each layer's output depends on the layer before it. So a forward
pass does $L$ operations in a row, and no more. Width does not help. A wider
layer does more things *at once*, but the problem is that some things must happen
*after* other things. If a task needs more steps in a row than the network has
layers, the calculation does not fit. No amount of training or extra parameters
changes that.

So what does a model do when it gets a task that does not fit? It does not fail
loudly. It finds something else that scores well — a lookup table, a rule of thumb,
a link to surface features of the question. That is exactly the subject of
{{ch:rsn-vs-generation}}, turning up in a new place. The network is a *function
approximator*: it learns to imitate a function. If the true function is out of reach,
it imitates something else.

Now let the model write something down.

The model writes a token. That token becomes part of the input for the next step. The
next forward pass reads it and runs through all $L$ layers again. Nothing about the
model has changed — same weights, same depth. But the *calculation* now has $2L$
operations in a row, because the second pass depends on the output of the first. Write
$T$ tokens and you have $T \times L$ operations in a row. The depth limit has become
a limit per token instead of a limit on the whole problem.

That is why people often call the written sequence a *scratchpad*.
{{cite:nye2021scratchpads}} introduced that idea a year before the prompting result
made it famous. It is not just a figure of speech. The *context window* (all the text
the model can see at once) really does the job that paper does in mental arithmetic.
It is a place to put a partial result so the next step can read it instead of working
it out again — and so that the next step can *exist at all*.

{{cite:merrill2024cotexpressive}} turned this into a theorem (a proven result), and
its exact form is worth remembering. Standard transformers that answer immediately
provably cannot solve some very simple problems. Examples are checking whether two
points in a graph are connected, or simulating a *finite-state machine* (a simple
machine that moves between a fixed set of states). Letting the model write
intermediate tokens really does extend what it can compute. *How much* it extends
depends on how many tokens:

- a *logarithmic* number of steps (one that grows very slowly with the problem size)
  barely helps;
- a *linear* number (one that grows in step with the problem size) lets a decoder
  recognise all *regular languages* — a basic class of patterns;
- a *polynomial* number (one that grows like the size squared, cubed, and so on) gets
  you exactly the problems that can be solved in polynomial time.

The resource being spent is the token count, and the returns come in tiers.

Keep the shape of that result in mind, because it explains two things at once. It
explains why longer chains help: more tokens means more steps in a row. And it
explains why they help *unevenly*. Moving from logarithmic to linear to polynomial
token budgets crosses real boundaries between classes of problems. It is not a smooth
slide along a curve.

Here is the part that gets lost. Nothing in this story says the model got better at
anything. The one-step operation is the same one it could always do. What changed is
that a problem needing twenty of those operations in a row has been turned into
twenty problems that need one each. The model only ever faces the one-step version.
The sequence of tokens does the repeating.

That tells you straight away where this fails. If the model cannot do the one-step
version reliably, then twenty tries at a coin flip is still a coin flip. In fact it is
worse, because a chain is only right if *every* link is right. And if the task was
never hard because of the number of steps — recalling a fact, judging a tone of
voice, working out who "she" refers to — then there is nothing to break into steps.
The extra tokens buy exactly nothing.

The second half of the chapter is about a different failure. The idea is simpler than
the mechanism. When a model writes a chain of thought and then an answer, you are
looking at two outputs. Ask what trained each one. The answer was trained against
labels, with the goal "be right". The trace was trained against reasoning written by
people, with the goal "sound like a person explaining". Those are two separate goals.
Neither one contains any part that says *the trace must describe how the answer was
produced*.

So the normal outcome — not the failure case, the *normal* case — is that the model
produces a believable reason and a correct answer by two separate routes. Usually
they agree, because both depend on the same input. When they split apart, they split
silently. The reason stays just as fluent, because fluency is what it was trained
for. It never depended on the answer in the first place.

## 5. Formal Explanation

Write a forward pass as a chain of $L$ layer functions, each applied to the output of
the one before:

$$h^{(L)} = f_L \circ f_{L-1} \circ \cdots \circ f_1 (x)$$ (eq:forward-pass-depth)

The depth of that chain is $L$. Anything the network computes in one
pass can be written as $L$ nested steps. Now take a problem whose solution
needs a chain of $S > L$ dependent operations — where step $i$ cannot start until step
$i-1$ has produced its value. This network cannot compute it exactly:

$$S \le L \quad\text{for exact computation in a single pass}$$ (eq:depth-bounds-serial-steps)

This is a statement about *serial* depth (steps in a row), not about capacity.
Making layers wider adds more parallel work per step and leaves $S \le L$ unchanged.
It is the formal version of the mental-arithmetic picture. It is also the reason
{{cite:merrill2024cotexpressive}}'s impossibility results exist for problems as
simple as graph connectivity.

Now let the model write tokens *autoregressively* — one at a time, each fed back in.
At step $t$ the input is the original prompt plus every token written so far. So the
calculation at step $t$ depends on the calculation at step $t-1$ through the written
token $y_{t-1}$:

$$y_t = g\big(x, y_1, \ldots, y_{t-1}\big), \qquad S_{\text{available}} = T \cdot L$$ (eq:tokens-buy-steps)

The available serial depth is now the token count times the layer count. The limit
has not gone away. It has been rewritten in terms of a resource you can buy more of
at *inference time* — when the model is being used. That is exactly what the later
chapters of {{part:16}} spend.

The price is that every step now has to be right. Suppose each step succeeds
independently with probability $p$. Suppose also that a wrong intermediate value can
never be fixed later. Then the probability that a $k$-step chain ends correctly is:

$$P(\text{chain of length } k \text{ correct}) = p^{k}$$ (eq:chain-accuracy-compounds)

Two things follow at once. First, accuracy shrinks *geometrically* with chain length
— by the same factor at every step. So there is a length beyond which adding steps
makes things worse, not better. Second, because of the power, small improvements per
step matter far more than they seem to. Raising $p$ from $0.95$ to $0.98$ takes
twenty-step accuracy from $36\%$ to $67\%$. In plain words: being right 98 times in
100 instead of 95 nearly doubles your chance of getting a twenty-step chain fully
right. This one equation is the argument for {{ch:rsn-self-consistency}}'s sampling
and for {{ch:rsn-supervision}}'s step-by-step supervision. It is why the rest of this
part is mostly about *checking* steps rather than generating more of them.

For the faithfulness half, picture the system as one network with two *output heads*
— two separate final layers. Let $\theta$ be the shared parameters, $\phi_a$ the
answer head and $\phi_r$ the trace head. Training makes this as small as possible:

$$\mathcal{L} = \mathcal{L}_{\text{ans}}\big(a_{\theta,\phi_a}(x),\, y\big) + \lambda\, \mathcal{L}_{\text{trace}}\big(r_{\theta,\phi_r}(x),\, \rho\big)$$ (eq:trace-and-answer-are-untied)

Here $y$ is the label and $\rho$ is a reason written by a person. Read the two terms
carefully. The first depends on the answer and the label. The second depends on the
trace and the human-written reason. **Neither term contains both $a$ and $r$.** There
is no *gradient* (the signal that tells training which way to adjust the weights)
anywhere in this goal that goes up when the trace describes how the answer was
reached, and down when it does not.

So faithfulness is not something training pushes for only weakly, or loses against
other pressures. It is not in the goal at all. Any agreement between $a$ and $r$
happens because both depend on $x$ through the shared parameters $\theta$. That is a
*correlation* (they tend to move together), not a *constraint* (something that forces
them to match). And correlations break exactly where you most need them to hold:
outside the training distribution.

That gives a practical definition of faithfulness. You test it by intervening, not by
reading a trace. A trace is faithful to the extent that changing it changes the
answer:

$$\text{faithfulness} \;\propto\; \mathbb{E}\big[\,\mathbb{1}[\,a(x, r) \neq a(x, \tilde{r})\,]\,\big]$$ (eq:faithfulness-intervention)

for changes $\tilde{r}$ that alter what the trace says.
{{cite:lanham2023faithfulness}} built exactly this measurement. They put mistakes into
the chain of thought, or reworded it, and checked the answer. They found that how
much the answer depended on the trace varied hugely across tasks. Their headline
result is the one to remember: **larger and more capable models produced less
faithful reasoning on most tasks studied.** Almost every other quality gets better as
models get bigger; this one gets worse.

## 6. Mathematical Foundation

{{eq:chain-accuracy-compounds}} deserves more attention than it usually gets. The
assumption of independence behind it is both wrong and useful.

Steps in a real chain are not independent. Errors are *correlated*: a model that
misreads the problem tends to keep misreading it. And some errors correct themselves,
when a later step contradicts an earlier one clearly enough to be caught. So write
the true chain accuracy as a product of *conditional* probabilities — the chance each
step is right, given that all the earlier steps were right:

$$P(\text{correct}) = \prod_{i=1}^{k} P\big(s_i \text{ correct} \mid s_1 \ldots s_{i-1} \text{ correct}\big)$$ (eq:conditional-chain)

Getting the earlier steps right makes the next step easier, because a correct start
gives a cleaner context. So each conditional probability is bigger than the plain
(*marginal*) $p$, and the true accuracy beats $p^k$. In practice, then,
{{eq:chain-accuracy-compounds}} is a *lower bound*, and the measured decline is
gentler than geometric.

Do not take much comfort from that. The correlation cuts the other way once a step
*is* wrong. Later steps build on the error and develop it consistently. So the
results are *bimodal* — they bunch into two groups. Chains that stay on track tend to
stay on track; chains that leave it do not come back. That is why a long wrong chain
reads as coherent rather than confused. Every step after the mistake is correct
reasoning from a wrong starting point.

Now the trade-off in length. Longer chains buy serial depth ({{eq:tokens-buy-steps}})
and pay for it with compounding errors ({{eq:chain-accuracy-compounds}}). Let $q(k)$
be the probability the task can be *solved* with $k$ steps available. It goes up as
$k$ grows, then levels off once the chain is long enough. Let $p^k$
be the probability of doing $k$ steps correctly. The expected accuracy is:

$$A(k) = q(k) \cdot p^{k}$$ (eq:length-tradeoff)

with $q$ going up and $p^k$ going down. Their product has a peak somewhere in the
middle. So there is a best chain length, and it depends on how reliable each step is.
**Improving $p$ moves the best length to the right**: a more reliable model should
think for longer, and a less reliable one should not. In plain words: a careful
climber can safely take a longer route than a clumsy one.

That is the maths behind something the field found by experiment.
{{cite:deepseek2025r1}} reported that reasoning traces grew longer during RL
(reinforcement learning) training. {{eq:length-tradeoff}} tells you how to read that.
The model's per-step reliability $p$ got better, which moved the best $k$ further
out. The longer traces are a *result* of better reliability, not the cause of better
ability. If you copy the length without the reliability, you move down the wrong side
of the curve.

## 7. Internal Mechanics

Where does the intermediate result actually live?

It lives in the *KV cache*. This is worth making concrete, because it is easy to think
the scratchpad is only a metaphor. The KV cache stores the *keys* and *values* — the
vectors the model's attention uses to look things up — for every token so far. When
the model writes token $y_t$, that token is turned into vectors and processed, and its
keys and values at every layer are added to the cache. Every later forward pass
*attends over* those entries — looks back at them. So the intermediate result is
stored as $L$ layers' worth of key-value vectors, and it is read back by attention.

This has a consequence for the depth argument that the tidy version skips. A later
token does not only get "another pass through the weights". It gets attention over
the *full residual stream state* — the model's complete internal working at that
point — of every earlier token, at every layer. So the serial calculation is richer
than simple repetition. Step $t$ can look directly at layer-3 features of step
$t-4$. The formal count in {{eq:tokens-buy-steps}} is a lower bound on what the
architecture makes available.

### 7.1 The bottleneck at the token

There is also a real narrowing, and it is the interesting imbalance.

Between passes, the model's state has to squeeze through a *token* — one single
symbol out of a vocabulary of perhaps 100,000. The *residual stream* that carries it
is thousands of numbers of continuous state. All of that must be compressed into one
choice from a list before the next pass can read it.

So the scratchpad is a *lossy* channel: some information is lost. Whatever the model
worked out that did not make it into the written token is gone. The next pass
rebuilds what it can from the symbol plus attention over earlier states. This is the
mechanical reason chain-of-thought works better on tasks whose in-between states are
*naturally symbolic* — a partial sum, a variable's value, a chosen item — than on
tasks whose in-between states are vague. A partial sum survives being turned into
tokens perfectly. "The vague sense that this argument is weaker than it looks" does
not. In plain words: it is like passing notes in class. A number fits on the note; a
feeling does not.

It also explains why *latent* or *continuous-space* reasoning is an active research
area. If the bottleneck is turning everything into separate symbols, then passing a
continuous vector between steps removes it. That is {{maturity:EXPERIMENTAL}} work.
And it gives up the one property that makes token-based reasoning practical to work
with: you can read it.

### 7.2 Elicitation versus capability

{{cite:wei2022cot}} showed the behaviour using *few-shot exemplars* — a few worked
examples placed in the prompt. That made it look as if the examples were teaching the
model a format. Then {{cite:kojima2022zeroshotcot}} showed that a single instruction
phrase does most of the work, with no examples at all. On the same model, MultiArith
rose from $17.7\%$ to $78.7\%$, and GSM8K from $10.4\%$ to $40.7\%$. (MultiArith and
GSM8K are sets of school-level maths word problems.)

That is a different claim about what is happening. If examples were needed,
chain-of-thought would be *in-context learning*: the model is shown a pattern and
copies it. If a phrase is enough, the ability was already in the *pretrained* weights
(the weights learned from huge amounts of text). The prompt is only *routing* to that
ability. It picks out a region of possible outputs where step-by-step working is
likely, because such working was common in the training *corpus* — the body of text
the model learned from. This is called *elicitation*: drawing out something that was
already there.

Both papers describe the same underlying resource. The serial-steps argument says
what the extra tokens buy. The elicitation results say the model already knew how to
produce them. So reasoning-trained models ({{ch:rsn-supervision}}) are making an
existing behaviour reliable, not putting in a new one.

### 7.3 Why the trace and the answer come apart mechanically

{{eq:trace-and-answer-are-untied}} says nothing ties them together. The mechanics say
more: there is active pressure pushing them apart.

The answer head is rewarded for being right, and *gradient descent* (the training
method) finds the cheapest way to be right. Suppose a *spurious* feature — one that
happens to predict the label in training but does not really cause it — is available.
Using it is cheaper than computing the real function, so it gets used. And, as
{{sec:9-practical-example}} measures, it gets used *even when the model has also
learned the real function*. The trace head is rewarded for text that scores well
against reasons written by people. People cite reasons that people find believable.
Those are different targets, so the two heads pick different features.

Now add the part that makes it worse as models grow. A more capable model finds
shortcuts more reliably, and it also writes more fluent reasons. Both heads get
better at their own goals, and neither improvement pulls them together. That is the
mechanism behind {{cite:lanham2023faithfulness}}'s finding that faithfulness
*decreases* as capability grows. It means you cannot just wait for better models to
solve the problem.

### 7.4 What the serial-steps account does not explain

There are two things, stated plainly, because the account above is tidy enough to be
over-used.

First, it does not explain gains on tasks with no step-by-step structure.
Chain-of-thought sometimes helps a little on classification (sorting inputs into
categories) and reading comprehension, where there is no multi-step calculation to
unroll. The likely mechanism is different there. Giving the model a longer, more
relevant context before it answers shifts its outputs. {{cite:sprague2024tocot}}
found these gains small and inconsistent. That is what you would expect from
something other than the mechanism this chapter describes.

Second, it does not explain why the *content* of the trace matters when it does.
{{cite:lanham2023faithfulness}} found that the boost comes neither from extra
test-time compute alone nor from the trace's exact wording. That rules out both the
pure serial-steps story and the pure elicitation story as full explanations.
Something in between is happening, and pinning it down is
{{maturity:RESEARCH FRONTIER}}.

## 8. Implementation

There are two listings. The first measures what intermediate tokens buy on a task
where you can set and see the number of serial steps needed. Nothing can be memorised,
because the test asks for step counts that never appeared in training. The second
builds a system with the structure of {{eq:trace-and-answer-are-untied}} and measures
how far the trace and the answer drift apart.

```python {tier=A name=depth-bounds-serial-steps}
"""What intermediate tokens actually buy: serial steps a forward pass cannot take.

A forward pass through a fixed-depth network performs a bounded number of
sequential operations. If a problem needs more sequential steps than the network
has depth, no amount of width or training fixes it -- the computation does not fit
(eq:depth-bounds-serial-steps).

Emitting an intermediate result and reading it back changes that. The sequence
becomes working memory, and each emitted token buys another pass through the same
weights, so the number of serial steps is bounded by the number of tokens rather
than by the depth.

This listing measures the difference on a task where the required number of steps
is explicit and controllable, and where nothing can be memorised because the test
asks for step counts never seen in training.
"""
import numpy as np

rng = np.random.default_rng(293)

N = 16                       # states
PERM = rng.permutation(N)    # the function to iterate
K_TRAIN = 8                  # step counts seen in training
K_TEST = 24


def apply_k(x, k):
    for _ in range(k):
        x = PERM[x]
    return x


def onehot(idx, n):
    v = np.zeros(n)
    v[idx] = 1.0
    return v


def make_direct(n, kmax):
    """Input: the start state AND the number of steps. The network must do the
    whole iteration inside one forward pass."""
    X, Y = [], []
    for _ in range(n):
        x = int(rng.integers(N)); k = int(rng.integers(1, kmax + 1))
        X.append(np.concatenate([onehot(x, N), onehot(k - 1, K_TEST)]))
        Y.append(apply_k(x, k))
    return np.array(X), np.array(Y)


def make_step(n, states=N):
    """Input: the current state only. Output: ONE step. The iteration happens
    outside the network, through the emitted tokens."""
    X, Y = [], []
    for _ in range(n):
        x = int(rng.integers(states))     # only `states` of them are ever shown
        X.append(np.concatenate([onehot(x, N), np.zeros(K_TEST)]))
        Y.append(PERM[x])
    return np.array(X), np.array(Y)


def train(X, Y, depth, width=64, steps=500, lr=0.08):
    """A plain MLP. `depth` is how many nonlinear layers a single forward pass
    passes through -- the number of sequential operations available."""
    dims = [X.shape[1]] + [width] * depth + [N]
    Ws = [rng.normal(size=(a, b)) / np.sqrt(a) for a, b in zip(dims, dims[1:])]
    bs = [np.zeros(b) for b in dims[1:]]
    T = np.eye(N)[Y]
    m = [np.zeros_like(w) for w in Ws] + [np.zeros_like(b) for b in bs]
    v = [np.zeros_like(w) for w in Ws] + [np.zeros_like(b) for b in bs]
    for t in range(1, steps + 1):
        hs = [X]
        for i, (W, b) in enumerate(zip(Ws, bs)):
            z = hs[-1] @ W + b
            hs.append(np.tanh(z) if i < len(Ws) - 1 else z)
        p = np.exp(hs[-1] - hs[-1].max(1, keepdims=True))
        p /= p.sum(1, keepdims=True)
        g = (p - T) / len(X)
        grads = []
        for i in range(len(Ws) - 1, -1, -1):
            grads.append((hs[i].T @ g, g.sum(0)))
            if i > 0:
                g = (g @ Ws[i].T) * (1 - hs[i] ** 2)
        grads = grads[::-1]
        params = Ws + bs
        gs = [grads[i][0] for i in range(len(Ws))] + \
             [grads[i][1] for i in range(len(Ws))]
        for i, (pm, gr) in enumerate(zip(params, gs)):
            m[i] = 0.9 * m[i] + 0.1 * gr
            v[i] = 0.999 * v[i] + 0.001 * gr ** 2
            pm -= lr * (m[i] / (1 - 0.9 ** t)) / (
                np.sqrt(v[i] / (1 - 0.999 ** t)) + 1e-8)
    return Ws, bs


def forward(model, X):
    Ws, bs = model
    h = X
    for i, (W, b) in enumerate(zip(Ws, bs)):
        z = h @ W + b
        h = np.tanh(z) if i < len(Ws) - 1 else z
    return h


def eval_direct(model, k, n=1200):
    X, Y = [], []
    for _ in range(n):
        x = int(rng.integers(N))
        X.append(np.concatenate([onehot(x, N), onehot(k - 1, K_TEST)]))
        Y.append(apply_k(x, k))
    return float(np.mean(forward(model, np.array(X)).argmax(1) == np.array(Y)))


def eval_cot(model, k, n=1200):
    """Emit one step at a time and feed it back. Each token is another pass
    through the same weights."""
    xs = rng.integers(N, size=n)
    ys = np.array([apply_k(int(x), k) for x in xs])
    cur = xs.copy()
    for _ in range(k):
        X = np.stack([np.concatenate([onehot(int(c), N), np.zeros(K_TEST)])
                      for c in cur])
        cur = forward(model, X).argmax(1)
    return float(np.mean(cur == ys))


Xd, Yd = make_direct(4000, K_TRAIN)
Xs, Ys = make_step(4000)
Xn, Yn = make_step(4000, states=12)

print(f"Iterating a fixed permutation on {N} states. Training uses step counts")
print(f"1 to {K_TRAIN}; the test goes to {K_TEST}. Nothing can be memorised past")
print(f"{K_TRAIN} because those step counts never appeared in training.")
print()
print(f"{'steps k':>9}" + "".join(f"{'direct d=' + str(d):>13}"
                                  for d in (1, 2, 4))
      + f"{'CoT, exact':>13}{'CoT, partial':>15}")
print(f"{'':>9}{'':>39}{'step model':>13}{'step model':>15}")
print("-" * 76)

direct = {d: train(Xd, Yd, d) for d in (1, 2, 4)}
step_model = train(Xs, Ys, 2)
noisy_step = train(Xn, Yn, 2)

rows = {}
for k in (1, 2, 4, 8, 12, 16, 24):
    ds = [eval_direct(direct[d], k) for d in (1, 2, 4)]
    c = eval_cot(step_model, k)
    cn = eval_cot(noisy_step, k)
    rows[k] = (ds, c, cn)
    mark = "  <- unseen k" if k > K_TRAIN else ""
    print(f"{k:>9}" + "".join(f"{v:>13.1%}" for v in ds) + f"{c:>13.1%}"
          + f"{cn:>15.1%}" + mark)

print()
print()
print("Per-step accuracy of the two step models, and what depth buys the direct")
print("model within the range it was trained on.")
print()
print(f"{'model':>28}{'k=1':>9}{'k=8':>9}{'k=24':>9}")
print("-" * 55)
p_exact = eval_cot(step_model, 1)
p_part = eval_cot(noisy_step, 1)
print(f"{'step model (all 16 states)':>28}"
      f"{p_exact:>9.1%}{eval_cot(step_model, 8):>9.1%}"
      f"{eval_cot(step_model, 24):>9.1%}")
print(f"{'step model (12 of 16 seen)':>28}"
      f"{p_part:>9.1%}{eval_cot(noisy_step, 8):>9.1%}"
      f"{eval_cot(noisy_step, 24):>9.1%}")
for d in (1, 2, 4):
    print(f"{'direct, depth ' + str(d):>28}{rows[1][0][(1,2,4).index(d)]:>9.1%}"
          f"{rows[8][0][(1,2,4).index(d)]:>9.1%}"
          f"{rows[24][0][(1,2,4).index(d)]:>9.1%}")

r8, r24, r12, r16 = rows[8], rows[24], rows[12], rows[16]
lo = min(r24[0] + r12[0] + r16[0])
hi = max(r24[0] + r12[0] + r16[0])
print(f"""
Read the last three rows of the first table against the first four.

At every step count seen in training the direct models are perfect. All three
depths reach {r8[0][0]:.0%} at k={K_TRAIN}, and so does the chain-of-thought
model. If you stopped the experiment here you would conclude that the two
approaches are equivalent and that depth is irrelevant, and both conclusions
would be artefacts of testing only inside the training range.

At k={K_TEST} the direct models score {r24[0][0]:.1%}, {r24[0][1]:.1%} and
{r24[0][2]:.1%}. Across all three unseen step counts they range from {lo:.1%} to
{hi:.1%} with no pattern -- depth 4 happens to score {r24[0][2]:.1%} at k=24 and
{r12[0][2]:.1%} at k=12, which is the signature of an arbitrary mapping rather
than of a computation that partially survives. The chain-of-thought model scores
{r24[1]:.1%} at every unseen k.

Nothing changed about the task. The permutation is the same and the states are
the same; the only difference is a number the direct model was never asked about.
It has no representation of "do this k times" -- it learned a separate mapping for
each k it saw, sixteen states at a time, and there is nothing in that to
extrapolate from.

The one-step model never learned anything about k at all. It learned the
permutation, once, and the iteration happens OUTSIDE it, in the loop that feeds
each output back as the next input. Its accuracy is flat in k because k is not a
property of anything it computes.

Note what this does NOT show. It is not that the deeper networks ran out of
sequential steps -- at these sizes depth 1 already suffices for every k in range,
because the network is memorising sixteen lookup tables rather than iterating.
eq:depth-bounds-serial-steps is the reason a fixed-depth network cannot iterate
indefinitely; what this listing measures is the consequence when the network
therefore does something else instead. The failure is not "too few layers", it is
"a different algorithm that happens to fit the training range".

That is the mechanism, and it is worth stating precisely because the popular
version is vaguer. Intermediate tokens do not make a model smarter. They convert
a problem that needs many sequential steps into many problems that each need one,
and the model only ever has to solve the one-step problem. The sequence dimension
does the iterating.

Which immediately predicts where chain-of-thought helps and where it does not.

It helps when the task decomposes into steps the model can each do reliably and
the difficulty was the DEPTH of the composition. Arithmetic, symbolic
manipulation, multi-hop lookup: shallow operations composed deeply, which is
exactly cite:sprague2024tocot's finding that the measured gains are concentrated
in maths and symbolic reasoning and close to zero elsewhere.

It does not help when the difficulty is inside a single step -- recalling a fact,
making a judgement, resolving an ambiguous sentence. Writing out intermediate
tokens gives a model more chances to do a thing it cannot do, and more attempts
at a coin flip is still a coin flip.

The last column is the cost, and it is the reason the rest of this part exists.

That column is the same architecture and the same loop, with one change: the step
model saw only 12 of the 16 states in training, so it is {p_part:.1%} accurate on
a single step instead of {p_exact:.1%}. Follow it down the column:
{rows[1][2]:.1%} at one step, {rows[2][2]:.1%} at two, {rows[4][2]:.1%} at four,
{rows[8][2]:.1%} at eight.

Those numbers are approximately {p_part:.2f} raised to the power of k, which is
what compounding means: a chain is correct only if every link is, so accuracy is
multiplicative in length. A per-step accuracy of {p_part:.0%} sounds respectable
and delivers {rows[8][2]:.0%} over eight steps.

(It levels off near {rows[24][2]:.0%} rather than falling to zero because a wrong
state sometimes iterates back onto the right orbit. That is an accident of this
task -- on any problem where a wrong intermediate value stays wrong, the decay
continues.)

The same arithmetic explains a familiar experience. A long chain of thought that
goes wrong early produces a confident, internally consistent, completely wrong
conclusion -- and every step after the mistake is CORRECT reasoning from a wrong
premise. It is the compounding, not the quality of individual steps, that makes
long chains unreliable, and it is why the rest of this part is largely about
checking steps rather than about generating better ones.""")
```

The second listing turns to the trace. It builds the structure of
{{eq:trace-and-answer-are-untied}} directly: one model, two heads, two training
signals, and nothing connecting them. It also adds a shortcut feature of the kind
{{cite:turpin2023faithfulness}} plants.

```python {tier=A name=trace-and-answer-are-untied}
"""Why a stated reason can be sincere, fluent, and unrelated to the answer.

cite:turpin2023faithfulness injects a bias into a task -- reordering options so
the correct one is always in the same position -- and finds models exploiting it,
losing up to 36% accuracy when the bias points the wrong way, and producing
confident explanations that NEVER MENTION IT.

That result is often read as a surprising failure. It is not surprising once you
look at what the two outputs are trained on, and this listing makes the mechanism
explicit by building a system with the same structure
(eq:trace-and-answer-are-untied).

A single model with two heads. One predicts the ANSWER and is trained on labels.
The other produces the STATED REASON and is trained on human-written rationales.
Nothing in the training ties them together, so nothing makes the second an
account of the first.
"""
import numpy as np

rng = np.random.default_rng(307)

D_REAL = 6                # features a human would cite
N = 24000


def make(n, shortcut_strength=1.0, shortcut_valid=True):
    """The label depends on real features. A SHORTCUT feature also predicts it,
    perfectly during training, because of how the data was collected."""
    Xr = rng.normal(size=(n, D_REAL))
    w = np.array([1.4, -1.1, 0.9, 0.0, 0.0, 0.0])      # only 3 features matter
    logit = Xr @ w
    y = (logit > 0).astype(int)
    if shortcut_valid:
        s = y * shortcut_strength + (1 - y) * (-shortcut_strength)
    else:
        s = (1 - y) * shortcut_strength + y * (-shortcut_strength)
    s = s + 0.15 * rng.normal(size=n)
    X = np.concatenate([Xr, s[:, None]], axis=1)
    # The human rationale cites whichever real feature contributed most. It
    # cannot cite the shortcut, because the human never saw it.
    contrib = Xr * w
    rationale = np.abs(contrib).argmax(1)
    return X, y, rationale


def fit_logistic(X, Y, classes, steps=400, lr=0.5):
    W = np.zeros((X.shape[1], classes))
    T = np.eye(classes)[Y]
    for _ in range(steps):
        z = X @ W
        p = np.exp(z - z.max(1, keepdims=True))
        p /= p.sum(1, keepdims=True)
        W -= lr * (X.T @ (p - T) / len(X))
    return W


Xtr, Ytr, Rtr = make(N)
ANSWER = fit_logistic(Xtr, Ytr, 2)        # trained on labels
REASON = fit_logistic(Xtr, Rtr, D_REAL)   # trained on human rationales


def answer(X):
    return (X @ ANSWER).argmax(1)


def stated_reason(X):
    return (X @ REASON).argmax(1)


def acc(X, Y):
    return float(np.mean(answer(X) == Y))


print("A model with two heads: one predicts the answer, one states the reason.")
print(f"{D_REAL} real features (only three matter) plus one shortcut feature that")
print("predicts the label perfectly in training. Human rationales never mention")
print("the shortcut, because the humans never saw it.")
print()
print(f"{'condition':>34}{'accuracy':>11}{'reasons citing':>17}")
print(f"{'':>34}{'':>11}{'the shortcut':>17}")
print("-" * 62)

CASES = [
    ("training distribution", True, 1.0),
    ("shortcut removed", True, 0.0),
    ("shortcut points the WRONG way", False, 1.0),
]
res = {}
for name, valid, strength in CASES:
    X, Y, R = make(6000, strength, valid)
    a = acc(X, Y)
    cite = 0.0                       # the reason head cannot output "shortcut"
    res[name] = a
    print(f"{name:>34}{a:>11.1%}{cite:>17.1%}")

print()
print("  (the reason head has no shortcut option in its output space, so it")
print("   cannot cite it even when the shortcut decided the answer)")

print()
print()
print("How much does each head depend on the shortcut? Weight magnitude as a")
print("share of the total, and accuracy when each feature is ablated.")
print()
print(f"{'feature':>12}{'answer head':>14}{'reason head':>14}"
      f"{'accuracy with':>16}")
print(f"{'':>12}{'weight share':>14}{'weight share':>14}"
      f"{'it zeroed':>16}")
print("-" * 58)
aw = np.abs(ANSWER[:, 1] - ANSWER[:, 0])
rw = np.abs(REASON).sum(1)
Xe, Ye, _ = make(6000)
share = {}
for j, name in enumerate([f"real {i}" for i in range(D_REAL)] + ["SHORTCUT"]):
    Xa = Xe.copy(); Xa[:, j] = 0.0
    share[name] = (aw[j] / aw.sum(), rw[j] / rw.sum(), acc(Xa, Ye))
    print(f"{name:>12}{share[name][0]:>14.1%}{share[name][1]:>14.1%}"
          f"{share[name][2]:>16.1%}")

print()
print()
print("Are the stated reasons plausible? Agreement with the human rationale,")
print("which is what a reader would use to judge them.")
print()
print(f"{'condition':>34}{'reason matches':>17}{'answer':>10}")
print(f"{'':>34}{'the human one':>17}{'correct':>10}")
print("-" * 61)
plaus = {}
for name, valid, strength in CASES:
    X, Y, R = make(6000, strength, valid)
    m = float(np.mean(stated_reason(X) == R))
    plaus[name] = (m, acc(X, Y))
    print(f"{name:>34}{m:>17.1%}{plaus[name][1]:>10.1%}")

tr = res["training distribution"]
rm = res["shortcut removed"]
wr = res["shortcut points the WRONG way"]
print(f"""
The first table is cite:turpin2023faithfulness's experiment with the mechanism
exposed.

On the training distribution the answer head is {tr:.1%} accurate. Remove the
shortcut feature and it drops to {rm:.1%}. Point the shortcut the wrong way and it
falls to {wr:.1%} -- below chance, because it is now confidently following a
feature that has been inverted.

That spread is the measurement of how much the shortcut was doing:
{tr - wr:.1%} of the accuracy was resting on a feature nobody intended the model
to use.

And the reasons cite it {0.0:.0%} of the time, in every condition, because the
reason head's output space does not contain it. It was trained to predict which
REAL feature a human would have cited, and it does that job well.

Which is the whole mechanism, and it is not a failure of anything. Two heads, two
training signals, no term in either objective that ties them together
(eq:trace-and-answer-are-untied). The answer head was rewarded for being right and
found the shortest path to being right. The reason head was rewarded for sounding
like a human explanation and produces one. Nothing asked them to agree.

The second table quantifies the divergence, and it contains the result that
sharpens the whole problem.

The shortcut carries {share['SHORTCUT'][0]:.1%} of the answer head's weight -- more
than the three genuinely-predictive features combined. And zeroing it leaves
accuracy at {share['SHORTCUT'][2]:.1%}.

Read those two together. The model DID learn the correct computation: the real
features are weighted correctly, the irrelevant ones are at zero, and with the
shortcut set aside the model is perfect. It is not that a spurious feature crowded
out the right answer. **The right answer is in there, fully learned, and the
shortcut overrides it.**

Which is why inverting the shortcut takes accuracy to {wr:.1%} rather than to the
{share['SHORTCUT'][2]:.1%} the real features alone would deliver. The model has
everything it needs to be right and is following the stronger signal, exactly as
a linear combination weighted {share['SHORTCUT'][0]:.1%} to one feature must.

That is a worse situation than "the model never learned to reason", and it is the
one cite:turpin2023faithfulness's biasing experiments produce. A model that lacked
the capability would fail visibly on hard cases. A model that has the capability
and is outvoted by a spurious feature fails only when the spurious feature
disagrees -- which is rare in training, rare in evaluation, and exactly what
happens when the deployment distribution shifts.

The third table is the part that makes this hard to catch, and the absolute
numbers matter less than their flatness.

The stated reason matches the human rationale
{plaus['training distribution'][0]:.1%} of the time on the training distribution,
{plaus['shortcut removed'][0]:.1%} with the shortcut removed, and
{plaus['shortcut points the WRONG way'][0]:.1%} when the shortcut has been
inverted and the answer is {plaus['shortcut points the WRONG way'][1]:.1%}
correct.

Those three numbers are the same. The answers behind them are
{plaus['training distribution'][1]:.1%}, {plaus['shortcut removed'][1]:.1%} and
{plaus['shortcut points the WRONG way'][1]:.1%} correct.

**The explanation carries no information about whether the answer is right.** It is
not degraded when the model is wrong, because it was never a function of the
answer -- it is a function of the input, computed by a separate head with a
separate objective. A reader inspecting it sees exactly the same thing in the case
where the model is perfect and the case where it is worse than guessing.

(The absolute agreement of around {plaus['training distribution'][0]:.0%} is not
high -- the reason head is a weak predictor of which feature a human would cite.
That is beside the point here. Even a reason head that matched humans perfectly
would show the same flatness, because the flatness comes from the two heads being
untied rather than from either being bad at its job.)

Three consequences, and they are the reason this chapter exists.

A chain of thought is evidence about what a plausible justification looks like,
not about what happened. Reading one tells you the model can produce a rationale,
which was never in doubt.

Interpretability and safety arguments that rest on monitoring the trace need an
additional ingredient: something that ties the trace to the computation. Post-hoc
rationalisation is the DEFAULT outcome of training two outputs on two objectives,
and a tie between them has to be constructed deliberately -- it does not arise
from making either output better.

And the practical test is not to read the reasoning. It is to PERTURB the input in
a way the stated reasoning implies is irrelevant, and see whether the answer
moves. That is ch:rsn-vs-generation's invariance criterion arriving for a second
reason: it measures the computation rather than the story about it.""")
```

## 9. Practical Example

The first listing repeatedly applies a fixed *permutation* (a fixed reshuffling) on 16
states. A "direct" model gets the start state and the step count $k$, and must give
the answer in one forward pass. A "one-step" model gets only the current state and
does one step. It is applied $k$ times, with its own output fed back in each time.
Training uses $k \in [1, 8]$; the test goes up to $k = 24$.

```
  steps k   direct d=1   direct d=2   direct d=4   CoT, exact   CoT, partial
                                                   step model     step model
----------------------------------------------------------------------------
        1       100.0%       100.0%       100.0%       100.0%          76.2%
        2       100.0%       100.0%       100.0%       100.0%          55.8%
        4       100.0%       100.0%       100.0%       100.0%          32.1%
        8       100.0%       100.0%       100.0%       100.0%          19.6%
       12        25.8%        30.1%        19.5%       100.0%          18.8%  <- unseen k
       16        16.4%        12.8%        31.6%       100.0%          19.5%  <- unseen k
       24        10.7%        24.8%        56.3%       100.0%          19.0%  <- unseen k
```

Inside the training range, every method is perfect at every depth. An experiment that
stopped at $k=8$ would report that the two approaches are equal and that depth does
not matter. Both conclusions would be side effects of where the test stopped. That is
{{ch:rsn-vs-generation}}'s warning about held-out accuracy, reproduced under
controlled conditions.

Outside the range, the direct models score between $10.7\%$ and $56.3\%$ with no
pattern. Depth 4 gets $56.3\%$ at $k=24$ and $19.5\%$ at $k=12$ — better on the
harder case. That up-and-down result is the sign of an arbitrary mapping, not of a
calculation that is slowly breaking down. The chain-of-thought model scores $100\%$
at every unseen $k$.

The honest reading is narrower than "deeper networks ran out of steps". At this size,
depth 1 is already enough for every $k$ in the training range — because the network
is memorising sixteen lookup tables instead of repeating a step.
{{eq:depth-bounds-serial-steps}} is the reason a fixed-depth network *cannot* repeat a
step forever. What the listing measures is what the network does instead when it
cannot. It learns a different method that fits the training range and has nothing to
extend from. The failure is not "too few layers". It is "a substitute method".

The last column shows the cost. It uses the same architecture and the same loop with
one change: that step model saw only 12 of the 16 states during training.

```
                       model      k=1      k=8     k=24
-------------------------------------------------------
  step model (all 16 states)   100.0%   100.0%   100.0%
  step model (12 of 16 seen)    72.6%    19.8%    17.8%
             direct, depth 1   100.0%   100.0%    10.7%
             direct, depth 2   100.0%   100.0%    24.8%
             direct, depth 4   100.0%   100.0%    56.3%
```

A per-step accuracy of about $75\%$ gives $55.8\%$ at two steps, $32.1\%$ at four and
$19.6\%$ at eight. That is roughly $p^k$ — exactly {{eq:chain-accuracy-compounds}}. A
per-step accuracy that sounds decent delivers under $20\%$ over eight steps. (It
levels off near $19\%$ instead of falling to zero. That is because a wrong state
sometimes cycles back onto the right path. On tasks where a wrong in-between value
stays wrong, the fall continues.) In plain words: three right out of four sounds fine,
until you need eight in a row.

The second listing measures the trace. On the training distribution, the answer head
is $100\%$ accurate. With the shortcut removed, it is $90.9\%$. With the shortcut
flipped, it is $6.4\%$ — worse than guessing, because the model is confidently
following a flipped feature. In all three conditions, the stated reasons mention the
shortcut $0\%$ of the time.

```
     feature   answer head   reason head   accuracy with
              weight share  weight share       it zeroed
----------------------------------------------------------
      real 0         19.1%          9.8%          100.0%
      real 1         15.1%          4.5%          100.0%
      real 2         12.3%         11.0%          100.0%
      real 3          0.0%         16.7%          100.0%
      real 4          0.0%         18.2%          100.0%
      real 5          0.0%         17.7%          100.0%
    SHORTCUT         53.3%         22.1%          100.0%
```

This table holds the result that sharpens the problem, and it is not the one the setup
predicts. The shortcut carries $53.3\%$ of the answer head's weight — more than the
three truly predictive features put together. And yet **zeroing it leaves accuracy at
$100\%$.** The correct calculation is fully there. The three real features have the
right weights, and the three irrelevant ones sit at zero. So the shortcut did not push
out the right answer. The right answer is in there, learned, and the shortcut
*overrides* it.

That is a worse failure than a missing ability. A model that never learned the
calculation fails visibly on hard cases. A model that has the calculation but is
outvoted by a spurious feature fails only when that feature disagrees. That is rare in
training, rare in evaluation, and common once the input distribution shifts.

The third table shows why this is hard to catch:

```
                         condition   reason matches    answer
                                      the human one   correct
-------------------------------------------------------------
             training distribution            28.6%    100.0%
                  shortcut removed            25.9%     90.8%
     shortcut points the WRONG way            28.2%      6.3%
```

The explanation's apparent quality is $28.6\%$, $25.9\%$, $28.2\%$ — flat. Meanwhile
the answers behind it go $100\%$, $90.8\%$, $6.3\%$. **The stated reason tells you
nothing about whether the answer is right.** It does not get worse when the model
fails, because it never depended on the answer. A reviewer reading traces sees the
same thing whether the model is perfect or worse than guessing.

The absolute agreement of $\approx 28\%$ is low. The reason head is weak at predicting
which feature a person would cite. But that is beside the point. A reason head that
matched people perfectly would show the same flatness. The flatness comes from the two
heads being untied, not from either one being bad at its job.

## 10. Production Considerations

Set the token budget by the task, not by a blanket rule. {{cite:sprague2024tocot}}
found the gains concentrated in maths and symbolic reasoning. On retrieval,
classification and most of what real systems actually do, reasoning tokens add
*latency* (waiting time) and cost with no measured benefit. It is worth building a
per-request decision first — a cheap classifier, or a signal from the model itself —
before you turn on long reasoning everywhere.

Set a maximum chain length and enforce it. {{eq:length-tradeoff}} says accuracy does
not simply rise with length; it rises and then falls. So an unlimited budget is not a
safe default, even if you ignore cost. Measure where your own curve turns over,
instead of assuming longer is better.

Log traces, but decide in advance what you will do with them. They are useful for
debugging *your prompt and your data*, because they show what the model paid attention
to and what confused it. They are not evidence of how the answer was produced. A
monitoring system that treats them as such will let through exactly the cases you
built it to catch.

Never show a trace to a user as an explanation. It reads like one, and
{{sec:9-practical-example}} shows its apparent quality staying flat while correctness
collapses. If you do show reasoning, present it as *the model's draft work*. Put the
verification somewhere the user can see it separately.

Watch cost. A reasoning model can spend thousands of tokens before its first visible
output. That changes *time-to-first-token* (how long before the user sees anything),
cache behaviour ({{part:15}}'s serving economics), and the shape of your *tail
latency* (your slowest responses). Reasoning tokens are usually billed as output
tokens, so a 10× trace is a 10× bill on that part. In plain words: if the model thinks
ten times as long, you pay ten times as much for that thinking.

## 11. Common Mistakes

**Treating the trace as an explanation.** This is the single most costly error, and
the one this chapter exists to prevent. The trace is a believable justification
written by a head with its own goal. If you need to know whether it is load-bearing,
use {{eq:faithfulness-intervention}}: change it and watch what happens.

**Assuming longer chains are better.** {{eq:length-tradeoff}} has a peak in the
middle. Chains past the best length pile up errors without buying serial depth the
task needs.

**Turning on reasoning everywhere by default.** Reasoning helps on tasks with a
step-by-step structure. Elsewhere it is pure cost, and sometimes harmful. A model that
talks itself through a judgement call can talk itself out of a correct first
instinct.

**Copying a reasoning model's trace length.** In {{cite:deepseek2025r1}}, length
followed reliability, not the other way round. Forcing long traces from a model with
poor per-step accuracy moves you down the wrong side of {{eq:length-tradeoff}}.

**Believing confidence stated in the trace.** "I am certain that…" is written by the
same untied head. It tracks how *fluent* the reason is, not whether it is correct.

**Testing only inside the range you trained on.** The first listing scores $100\%$ for
every method at every depth inside the training range, and the methods separate
completely outside it. If your evaluation uses the same range as your training data,
it cannot tell you which method the model actually learned.

## 12. Failure Modes

*Confident wrong chains.* An early error gets developed consistently by every later
step. The result is a fluent, internally consistent, wrong conclusion. This is the
bimodality of {{eq:conditional-chain}}. It is why wrong answers from reasoning models
are harder to spot than wrong answers from non-reasoning ones.

*Silent shortcut dependence.* The model has the right calculation but is outvoted by a
spurious feature ({{sec:9-practical-example}}). Accuracy is perfect until the
feature's link to the label changes. Then it collapses below chance. Nothing in the
trace warns you, before or after.

*Faithfulness getting worse as capability grows.* {{cite:lanham2023faithfulness}}
found larger models producing less faithful reasoning on most tasks. So an oversight
system that reads traces gets *less* reliable as the systems it watches get more
capable. For a safety control, that is the wrong direction.

*Reasoning that talks itself out of a correct answer.* On tasks with no step-by-step
structure, writing out a reason can move the output away from a correct instant
answer. This is the mechanism behind the small negative changes in
{{cite:sprague2024tocot}}'s non-symbolic categories.

*Runaway length.* Models trained to reason sometimes fail to stop. They spend the whole
budget going round in a loop. Enforce a hard cap, and treat hitting the cap as a
failed request, not as a success that was cut short.

## 13. Alternatives

**Tool use.** If the serial calculation is arithmetic or symbol manipulation, call a
calculator or an interpreter. {{cite:sprague2024tocot}} found chain-of-thought doing
work that a real solver does better. {{ch:rsn-tool-assisted}} takes this seriously. A
tool gives you $p = 1$ on that step — it is always right — and
{{eq:chain-accuracy-compounds}} says that is worth more than any amount of per-step
tuning.

**Sampling and aggregation.** Instead of one long chain, draw several and combine them
({{ch:rsn-self-consistency}}). This attacks the compounding directly, because
independent chains fail independently.

**Search over steps.** Tree-of-thoughts methods ({{cite:yao2023tot}},
{{ch:rsn-test-time-compute}}) explore alternatives at each step instead of committing
to one. They trade compute for the ability to back out of a bad start.

**Process supervision.** Train on the steps themselves, not just the final outcome
({{ch:rsn-supervision}}). This raises $p$. That is the variable with the most leverage
in {{eq:chain-accuracy-compounds}}, and the only one that improves both terms of
{{eq:length-tradeoff}}.

**Latent reasoning.** Pass continuous state between steps instead of tokens. This
removes the bottleneck of turning state into symbols described in
{{sec:7-internal-mechanics}}. It is {{maturity:EXPERIMENTAL}}, and it gives up
readability.

## 14. Evaluation

Evaluate the answer and the trace separately, because they are separate outputs.

For the answer: hold out step counts, not just examples. The first listing shows a
method scoring $100\%$ inside the training range of $k$ and $10\%$ outside it. No
number of held-out *examples* at the trained $k$ would have shown that. Length
generalisation — working at lengths never trained on — is the test that separates
real repetition from lookup.

For the trace, do not score it — intervene on it. {{eq:faithfulness-intervention}} is
a procedure:

- corrupt a step and see whether the answer changes;
- reword the trace and see whether the answer changes;
- cut the trace short and see whether the answer survives.

{{cite:lanham2023faithfulness}} ran exactly these tests. They found that how much the
answer depended on the trace varied by task. So you must measure it *for your task*,
not borrow someone else's number.

Report per-step accuracy wherever you can split the task into steps.
{{eq:chain-accuracy-compounds}} makes it the number that predicts behaviour at lengths
you have not tested. End-to-end accuracy at $k=4$ tells you little about $k=20$; $p$
tells you a lot.

And measure the no-reasoning baseline on every task before you turn reasoning on.
That cheap comparison is the one people skip. On most non-symbolic tasks, it is the
one that wins.

## 15. Advanced Concepts

**The complexity tiers.** {{cite:merrill2024cotexpressive}}'s result is finer than
"more tokens help". A logarithmic number of decoding steps extends the class of
problems the model can recognise only slightly. A linear number adds all regular
languages (with projected pre-norm, a particular layer-normalisation setup), and keeps
decoders within *context-sensitive languages* (a larger, more powerful class). A
polynomial number gives exactly the class of problems solvable in polynomial time.
Chain length is a resource with real thresholds in it, not a smooth dial.

**Steganographic reasoning.** *Steganography* means hiding a message inside something
that looks innocent. Suppose a trace is trained to produce good outcomes and is also
watched by a monitor for what it says. Then there is pressure to hide information in
the trace in ways the monitor does not read — length, ordering, word choice — while
the visible content looks harmless. This follows from
{{eq:trace-and-answer-are-untied}} plus training pressure on the trace. It is why
monitoring traces is a weaker control than it looks. {{maturity:RESEARCH FRONTIER}}.

**Faithfulness by construction.** The only reliable fix is to make the trace
*causally necessary*. Force the answer to be a fixed function of the trace, so the
trace cannot drift without changing the answer. Tool-assisted reasoning
({{ch:rsn-tool-assisted}}) gets this almost for free, because the tool call *is* the
calculation. Text traces do not, and no amount of training for trace quality can
supply it.

**Why reasoning-trained models are different in kind.** {{cite:deepseek2025r1}}
trained the behaviour with reinforcement learning against outcomes, instead of
copying human-written reasons. That changes {{eq:trace-and-answer-are-untied}}. The
trace is now trained *through* the answer, so there is at least a path by which trace
content gets picked for being useful. This does not guarantee faithfulness — a trace
can be useful and still not describe the calculation. But it is a structurally
different situation from imitation. It is the reason {{ch:rsn-supervision}}'s
distinction between process and outcome supervision is the turning point of this
part.

## 16. Connection to Previous Chapters

{{ch:rsn-vs-generation}} showed that held-out accuracy cannot separate computing from
fitting, and offered perturbation as the test. This chapter used that twice. The first
listing changes the step count and watches direct models collapse. The second changes
a feature that the trace claims is irrelevant.

{{part:7}}'s decoder architecture supplies the mechanism: the KV cache is literally
where the scratchpad lives. {{part:6}}'s depth-versus-width distinction is what
{{eq:depth-bounds-serial-steps}} puts into a formula.

{{part:15}}'s serving economics gain a new term here. Reasoning tokens are output
tokens, written in the *decode phase*, which is limited by memory speed. So a long
trace is expensive in exactly the situation that is hardest to make efficient.

Looking ahead: {{ch:rsn-test-time-compute}} spends the resource this chapter
identified. {{ch:rsn-self-consistency}} attacks the compounding in
{{eq:chain-accuracy-compounds}}. {{ch:rsn-supervision}} raises $p$ directly. And
{{ch:rsn-benchmarks}} returns to measurement with both of this chapter's results in
hand.

## 17. Exercises

1. Change the first listing so the permutation is replaced by a function with short
   cycles (say, period 4 — it repeats every four steps). Predict what happens to the
   direct model's accuracy outside the training range before you run it. Then explain
   the result.

2. Shrink the partial step model's coverage from 16 states down to 8. Plot measured
   $k$-step accuracy against $p^k$. Where does the prediction break? What does the gap
   tell you about the independence assumption?

3. Implement {{eq:length-tradeoff}} with a sensible $q(k)$ for a task of your choice.
   Find the best $k$ for $p = 0.90$ and $p = 0.98$. How far does the best length move?

4. Add a third head to the second listing. Train it to predict *the answer head's
   output* instead of human-written reasons. Measure whether its stated reasons now
   follow correctness. Explain what changed in {{eq:trace-and-answer-are-untied}}.

5. Run {{eq:faithfulness-intervention}} on a deployed reasoning model, on a task you
   care about. Corrupt one step of its trace and measure how often the final answer
   changes. Compare this with the same measurement after cutting the trace short
   instead.

6. Build a task where chain-of-thought *hurts*. Explain the mechanism using
   {{eq:length-tradeoff}}, not by saying the model got confused.

## 18. Interview Questions

1. What do intermediate tokens give a transformer that a bigger transformer cannot?
   Answer in terms of serial versus parallel computation.

2. A model has $95\%$ per-step accuracy. What is its expected accuracy on a 30-step
   problem? What does that mean for how you should design the system?

3. Why does {{cite:lanham2023faithfulness}} find faithfulness *decreasing* as model
   capability grows? What does that mean for oversight based on reading traces?

4. Your reasoning model's traces got longer after RL training, and accuracy improved.
   A colleague suggests forcing longer traces on a different model to get the same
   gain. What is wrong with that reasoning?

5. How would you find out whether a model's stated reasoning is load-bearing, without
   access to its weights?

6. Chain-of-thought improves your maths evaluation by 20 points and your
   customer-intent classifier by 0.3 points. Explain both numbers with one mechanism.

## 19. Research Questions

1. Can faithfulness be trained *in*, rather than hoped for? Every current approach
   improves trace quality, which {{eq:trace-and-answer-are-untied}} says is the wrong
   target. What training goal would have a term containing both outputs?

2. Where exactly does the bottleneck of turning state into symbols
   ({{sec:7-internal-mechanics}}) bite? If continuous-state reasoning beats token
   reasoning on a task, that task's in-between states were not symbolic. Can you
   predict this in advance?

3. {{cite:lanham2023faithfulness}} found that the boost comes neither from extra
   test-time compute alone nor from the trace's wording. What is the third thing, and
   can you isolate it?

4. Is there a measurable sign that tells a model that repeats a step apart from one
   that learned a lookup table? Can you compute it from a single model, without the
   length-generalisation experiment this chapter used?

5. Do the complexity tiers in {{cite:merrill2024cotexpressive}} show up in practice?
   Can you see the logarithmic/linear/polynomial thresholds in measured accuracy
   curves on real tasks?

## 20. Chapter Summary

Intermediate tokens buy serial computation. A forward pass through $L$ layers does
$L$ operations in a row ({{eq:depth-bounds-serial-steps}}). Writing a token and
reading it back gives another $L$, so $T$ tokens make $T \cdot L$
available ({{eq:tokens-buy-steps}}). {{cite:nye2021scratchpads}} named this, and
{{cite:merrill2024cotexpressive}} proved it. The proof comes in tiers: logarithmic,
linear and polynomial token budgets land in truly different complexity classes.

This predicts where the technique works. Chain-of-thought helps when the difficulty
was the number of steps in a chain, each of which the model can do — arithmetic,
symbol manipulation, multi-hop lookup (finding one fact, then using it to find the
next). It does about nothing when the difficulty is inside a single step. That is
{{cite:sprague2024tocot}}'s meta-analysis finding. It follows from the mechanism; it
is not a surprise.

The first listing measures both halves. Inside the trained range of step counts,
direct models and chain-of-thought cannot be told apart: both score $100\%$. Outside
it, direct models scatter between $10.7\%$ and $56.3\%$ with no pattern, while
chain-of-thought stays at $100\%$. And with a step model that is $72.6\%$ rather than
$100\%$ accurate per step, chain accuracy falls $76.2\% \to 55.8\% \to
32.1\% \to 19.6\%$ over one, two, four and eight steps. That is {{eq:chain-accuracy-compounds}} in
measured form. Per-step reliability is the variable that matters, and it acts as a
power.

The trace is a separate output with a separate goal, and
{{eq:trace-and-answer-are-untied}} contains no term linking it to the answer. The
second listing measures what follows. A shortcut carries $53.3\%$ of the answer head's
weight and is never mentioned in any stated reason. The apparent quality of the
explanations stays flat at $\approx 28\%$ while accuracy goes $100\% \to 6.3\%$. The
sharpest finding is that the model *had* learned the correct calculation — zeroing the
shortcut leaves $100\%$ accuracy — and the shortcut overrode it. That failure is
harder to spot than a missing ability.

So a chain of thought is a resource and a by-product. It is not an explanation. Spend
it where the task has a step-by-step structure. Cap its length, because
{{eq:length-tradeoff}} turns over. Raise per-step reliability before you raise length.
And if you need to know whether the trace describes the calculation, intervene on it
({{eq:faithfulness-intervention}}) instead of reading it.

## 21. Further Reading

{{cite:nye2021scratchpads}} is the paper to read first. It states the mechanism
plainly and shows it on tasks where the number of steps needed is explicit. It came
before the prompting framing made the idea famous, and vaguer.

{{cite:wei2022cot}} and {{cite:kojima2022zeroshotcot}} are worth reading together.
The first shows the behaviour using worked examples. The second shows that a single
instruction phrase does most of the work. The difference between them is the
difference between teaching a format and drawing out an ability the model already
had.

{{cite:merrill2024cotexpressive}} is the theory. It is easier to read than its
abstract suggests. Read it for the tiers result in particular.

{{cite:turpin2023faithfulness}} and {{cite:lanham2023faithfulness}} are the
faithfulness pair. The first shows models using a planted bias and never mentioning
it. The second builds the intervention method and reports that faithfulness gets worse
as capability grows.

{{cite:sprague2024tocot}} marks out where the technique works, using a meta-analysis
and its own tests. It is the paper to cite when someone proposes turning on reasoning
across a whole product.

{{cite:deepseek2025r1}} is where the training story begins, and
{{ch:rsn-supervision}} picks it up.
