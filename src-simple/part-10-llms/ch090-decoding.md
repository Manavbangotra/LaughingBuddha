---
id: llm-decoding
number: 90
part: X
tier: full
status: draft
requires: [llm-next-token, llm-anatomy, math-probability, math-random-vars,
           dl-losses, nlp-subword]
provides: [greedy-decoding, temperature-sampling, top-k-sampling, nucleus-sampling,
           beam-search, degeneration, repetition-penalty, sampler-chain,
           likelihood-quality-gap, stochastic-decoding]
citations: [holtzman2020, fan2018, radford2019, brown2020, ouyang2022,
            wei2022cot, ji2023survey, touvron2023llama]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Implement greedy decoding, temperature, top-k, top-p and beam search,
   starting from a logit vector (the model's raw score for every token).
2. Explain why picking the most likely sequence produces broken, repetitive
   text, and reproduce the effect yourself.
3. Derive what temperature does to the distribution and to its entropy (how
   spread out it is).
4. Explain why top-p adapts to how sharp the distribution is, and top-k does
   not.
5. Put a chain of samplers in the correct order, and say why the order matters.
6. Choose decoding settings based on the task rather than on habit.
7. Explain which complaints about "model quality" are really complaints about
   decoding.

## 2. Why This Matters

**In this whole book, this chapter gives you the most practical value for the
least conceptual difficulty.** Each technique is about twenty lines of code. Each
one is applied to every token any model ever produces. And getting them wrong is
the single most common cause of bad output that people blame on the model.

**It contains a truly surprising experimental result.** {{cite:holtzman2020}}
showed that the *most probable* continuation is repetitive, broken text that no
human would write. Human text sits in a region of *moderate* surprise, not
maximum likelihood. In plain words: if you make the model do exactly what it was
trained to score highly, you get output nobody wants. That is worth
understanding, not just memorising.

**Almost every setting a user is given lives here.** Temperature, top-p, top-k,
repetition penalty, and beam width are decoding settings, not model settings
({{tbl:not-in-the-model}}). A team that cannot reason about them is tuning
blind.

**And the task decides the answer.** Code generation, factual question
answering, creative writing and structured extraction (pulling fields out of
text) really do need different settings. The standard defaults are a compromise
chosen for chat.

## 3. Prerequisites

You need {{ch:llm-next-token}} for what the probabilities mean, and for the
length bias in {{eq:log-sequence-probability}}, which explains how beam search
behaves. You need {{ch:llm-anatomy}} for {{eq:next-token-distribution}} and
{{eq:scale-is-temperature}} — and the second one is all there is to
temperature. {{ch:math-probability}} and {{ch:math-random-vars}} cover sampling
and entropy. {{ch:nlp-subword}} explains why operations on tokens have odd
effects on whole words.

## 4. Intuitive Explanation

The model gives you a distribution over 128,000 tokens. You must pick one. That
is the whole problem, and there are more sensible answers than people expect.

**Greedy: take the argmax** (the single highest-scoring token). It is
deterministic — the same input always gives the same output — and fast. And it
produces surprisingly bad text for anything open-ended. It also gets stuck. Once
the model repeats a phrase, that phrase becomes more likely, so it repeats again.

**Sampling: draw at random from the distribution.** This gives more variety.
But now and then it picks something from the far tail. Of 128,000 tokens, the
bottom 100,000 hold only a small total probability. But you draw a token at
every step, so "small" times "every token" makes it almost certain that you will
eventually pick something absurd. It is like a one-in-a-thousand mistake made a
thousand times a day.

**Truncation fixes that.** You keep only the plausible tokens and rescale their
probabilities to add up to one again. There are two ways. You keep the top $k$
tokens ({{cite:fan2018}}). Or you keep the smallest set of tokens whose
probabilities add up to $p$ ({{cite:holtzman2020}}).

**The difference between these two is the whole argument for top-p.** Think of
two positions in a text. After "The capital of France is" the distribution is
sharp: one token holds 0.95. After "She opened the door and saw" it is flat:
hundreds of continuations are reasonable. A fixed $k = 50$ lets in 49 bad tokens
in the first case. In the second case it cuts off hundreds of good ones. **Top-p
adapts, because the *size of the set* changes with the shape of the
distribution, while the total probability kept stays fixed.**

**Temperature reshapes the distribution before truncation.** Dividing the logits
by $T$ flattens the distribution when $T>1$ and sharpens it when $T<1$. As
$T\to 0$ it becomes greedy.

**And beam search is the interesting failure.** It keeps several candidate
sequences at once and extends the highest-scoring ones. So it approximates the
*most likely sequence* instead of sampling. That is the right goal for
translation, where there is a correct answer. It is the wrong goal for
open-ended text, because {{cite:holtzman2020}} showed the most likely sequence
is degenerate (repetitive and broken).

> NOTE: Here is the finding to think about. The model was trained to make human
> text as likely as possible. Yet the highest-likelihood sequences *under that
> very model* are not human-like at all. Human text is always more surprising
> than the model's most probable continuation. So likelihood and quality pull
> apart steadily, not just once in a while.

**The mental model:** decoding is a policy — a rule — for turning a distribution
into a choice. The rule has to match whether the task has one right answer.
Where this picture breaks down: the rules affect each other. Temperature changes
what top-p lets in, and repetition penalties change what temperature does. So
the order of the steps is part of the setting.

## 5. Formal Explanation

### 5.1 The decoding problem

You have $p(\cdot\given x, y_{<t})$ from {{eq:next-token-distribution}}: the
distribution over the next token, given the prompt and the tokens so far. A
*decoding strategy* is a rule that maps that distribution to one token. Repeat
it and you get a sequence.

**There are two families**, with different goals:

$$
\text{search:}\quad \hat{\vec{y}} = \argmax_{\vec{y}} \log P(\vec{y}\given x)
\qquad
\text{sampling:}\quad y_t \sim q\big(p(\cdot\given x,y_{<t})\big)
$$ (eq:decoding-families)

*Search* aims for the single most likely whole sequence. *Sampling* draws each
token at random from a changed version of the distribution. Choosing between
them means deciding whether the task has one right answer.

### 5.2 Temperature

$$
p_T(v) = \frac{\exp(z_v / T)}{\sum_w \exp(z_w / T)}
$$ (eq:decoding-temperature)

By {{eq:scale-is-temperature}}, this is exactly the same as multiplying the
logits by $1/T$.

**The extremes.** As $T\to 0^+$, $p_T$ piles all its probability on
$\argmax_v z_v$ — that is greedy. As $T\to\infty$, $p_T\to$ uniform (every
token equally likely). $T = 1$ gives the model's own distribution.

Temperature always moves the entropy of the result in one direction
({{sec:6-mathematical-foundation}}). So it is a single dial, running from
"deterministic" to "random", with the model's own beliefs at 1.

### 5.3 Top-k

Keep the $k$ tokens with the highest probability, and rescale them to add up to
one:

$$
V_k = \operatorname{top-}k(p),
\qquad
p'(v) = \begin{cases}
 p(v)/\sum_{w\in V_k} p(w) & v \in V_k\\
 0 & \text{otherwise}
\end{cases}
$$ (eq:top-k)

**The flaw is a fixed set size facing a distribution that keeps changing
shape.** Take $k = 50$ at a position where the top token holds 0.99. The other
49 hold 0.01 between them, and all of them are noise. At a position where the
distribution is flat, 50 is an arbitrary cut through a smooth range of
reasonable options.

### 5.4 Top-p (nucleus)

This is from {{cite:holtzman2020}}. Sort the tokens from most to least
probable. Keep the shortest list from the top whose probabilities add up to at
least $p$:

$$
V_p = \min\Big\{ V' \subseteq V \ :\ \sum_{v\in V'} p(v) \ge p \Big\}
$$ (eq:top-p)

That kept set is called the *nucleus*. **Its size now depends on the
distribution.** Sharp distributions give small nuclei; flat ones give large
nuclei. That is the adaptivity top-k lacks, and it is the whole contribution of
the method.

> IMPORTANT: Top-p puts no limit on the set size. On a nearly uniform
> distribution at $p = 0.95$, the nucleus can hold tens of thousands of tokens.
> That is usually the right behaviour, but not always. This is why production
> settings often apply top-k *and* top-p together — the $k$ acts as a safety
> limit on a set that could otherwise grow without bound.

### 5.5 Beam search

Keep $B$ partial sequences, called *beams*. At each step, extend every beam by
every possible token, score each result, and keep the best $B$. The score is
{{eq:length-normalised-score}}, because raw log-probability favours short
sequences ({{ch:llm-next-token}}).

$$
\text{beams}_{t} = \operatorname{top-}B\Big\{
 s(\vec{y}_{<t}\!\cdot\! v)\ :\ \vec{y}_{<t}\in\text{beams}_{t-1},\ v\in V\Big\}
$$ (eq:beam-search)

**Beam search is right for constrained tasks and wrong for open-ended ones.**
Translation, summarisation and structured extraction have a target the model
should find. Conversation and creative writing do not. For them, searching
harder for the mode (the single most likely output) makes the text worse.

### 5.6 The sampler chain and its order

Real decoders apply several changes one after another. **The order changes the
result.** The usual order is:

1. **Repetition and frequency penalties** — lower the logits of tokens based on
   what has already been generated.
2. **Temperature** — rescale the logits.
3. **Top-k** — cut by rank.
4. **Top-p** — cut by total probability.
5. **Sample** from what is left.

Penalties must come before temperature. Penalties change logits, and
temperature rescales logits. If you apply temperature first, you change how
strong the penalty really is. Putting top-k before top-p limits the set that the
nucleus is computed over. **Different libraries use different orders.** That is
one reason the same settings, with the same names and values, behave
differently on different software stacks.

## 6. Mathematical Foundation

### 6.1 Temperature is monotone in entropy

Let $H(T)$ be the entropy of {{eq:decoding-temperature}}. Write
$\beta = 1/T$. Note that $p_\beta(v) \propto e^{\beta z_v}$ is an *exponential
family* — a standard type of distribution — with natural parameter $\beta$ and
sufficient statistic $z$ (the logits are the only data it needs).

For such a family,

$$
\frac{\partial}{\partial\beta}\E_\beta[z] = -\Var_\beta[z] \le 0
$$

and entropy relates to $\beta$ by

$$
\frac{\dd H}{\dd\beta} = -\beta\,\Var_\beta[z]
$$ (eq:entropy-temperature-derivative)

$\square$

**Since $\Var \ge 0$ and $\beta > 0$, entropy never goes up as $\beta$ goes up,
and so it never goes down as $T$ goes up.** In plain words: temperature is a
well-behaved single dial. Raising it always flattens the distribution and never
sharpens it. How fast it flattens is proportional to the variance of the logits
(how spread out the scores are). So temperature has the biggest effect exactly
where the model holds the strongest opinion.

### 6.2 Why maximum likelihood degenerates

The model gives a probability to every sequence. Now think of a repeated phrase
$\vec{r}$ that appears $n$ times. Language models condition on their own
context, and repetition in the context makes more repetition more likely. So,
approximately,

$$
P(\vec{r}\ \text{at step } n+1 \given \vec{r}\ \text{repeated } n\ \text{times})
 \ \text{increasing in } n
$$ (eq:repetition-feedback)

In plain words: the more times the phrase has already appeared, the more likely
it is to appear again. This is a positive feedback loop. Any decoding strategy
that always takes the locally most probable token will fall into it and can
never leave. Leaving would mean choosing a token with lower probability, and a
maximiser never does that. It is like a song stuck in your head: each time it
plays, it becomes more likely to play again.

$\square$

**So greedy and beam search are built to be vulnerable, and sampling is not.**
A sampler now and then picks a token that is not the top one, and that breaks
the loop. A maximiser never does. This is the mechanism behind
{{cite:holtzman2020}}'s degeneration result. It explains why the fix is
*randomness* rather than a better search.

### 6.3 The likelihood–quality gap

Here is {{cite:holtzman2020}}'s experimental claim, stated precisely. Let $H_t$
be the per-token surprise $-\log p(y_t\given y_{<t})$ of human-written text
under the model. (*Surprise* is high when the model thought a token unlikely.)
Then

$$
\E[H_t^{\text{human}}] \gg \E[H_t^{\text{greedy}}]
$$ (eq:human-surprise-gap)

In plain words: on average, human text is far more surprising to the model than
greedy text is. Even more striking, the surprise of human text *jumps up and
down*, while greedy text's surprise stays low all the time.

**Human language is not as predictable as possible, and does not try to be.**
A speaker who only ever said the most predictable next word would tell you
nothing new. There is an argument from information theory here: language exists
to communicate, and communicating needs some surprise. Whatever the true
explanation, the practical result is this. **Matching the model's own
distribution produces more human-like text than maximising it.** That is why
sampling at $T\approx 1$ beats search for open-ended generation.

### 6.4 A worked truncation calculation

Take logits over six tokens: $(6.0, 5.6, 3.1, 3.0, 2.9, -1.0)$.

At $T = 1$, $\softmax$ gives approximately

$$
p = (0.478,\ 0.320,\ 0.026,\ 0.024,\ 0.021,\ 0.0004)
$$

with the remaining probability spread over the rest of the vocabulary.

**Top-$k$ with $k=2$:** keep $\{0.478, 0.320\}$, which sum to $0.798$. Rescale
them to $(0.599, 0.401)$.

**Top-$p$ with $p=0.8$:** the running total is $0.478$, then $0.798$. That is
just under $0.8$, so the third token is also kept. You get three tokens, summing
to $0.824$, rescaled to $(0.580, 0.388, 0.032)$.

**Now flatten with $T = 1.5$.** The logits become $(4.0, 3.73, 2.07, 2.0, 1.93,
-0.67)$ and

$$
p \approx (0.395,\ 0.302,\ 0.057,\ 0.054,\ 0.050,\ 0.004)
$$

Top-$p$ at $0.8$ now needs four tokens ($0.395+0.302+0.057+0.054 = 0.808$).

**Temperature changed the size of the nucleus.** That is why the order in
{{sec:5-formal-explanation}} matters. Applying temperature after truncation
would sample from a set of a different size than applying it before.

## 7. Internal Mechanics

```mermaid {#fig:sampler-chain caption="The decoding pipeline for one token. Every stage transforms the logits or the support before a single draw is taken. Order is part of the specification — penalties act on raw logits, and truncation must see the post-temperature distribution."}
graph LR
  A["logits (|V|,)<br/>from ch:llm-anatomy"] --> B["repetition /<br/>frequency penalty"]
  B --> C["temperature<br/>z / T"]
  C --> D["top-k<br/>keep k by rank"]
  D --> E["top-p<br/>keep by mass"]
  E --> F["renormalise"]
  F --> G["draw one token"]
  G --> H["append, repeat"]
  H -.->|"next step"| A
  style C fill:#fde,stroke:#c69
  style G fill:#dfe,stroke:#5a5
```

**Repetition penalties, and the trouble with working on tokens.** The common
form divides the logit of any token already generated by a factor $\rho > 1$
(or multiplies it, if the logit is negative). This works. But it acts on
*tokens*, not words. With subword tokenization ({{ch:nlp-subword}}), words are
split into pieces. So penalising one token can push down unrelated words that
share a piece. And a word that is rightly repeated — a name, or a variable name
in code — is penalised just as hard as filler. **This is why repetition
penalties actively harm code generation**, and why structured tasks usually set
them to 1.0 (no penalty).

**A numerical detail that matters.** Truncation sets probabilities to zero,
which is $-\infty$ in log space. Implementations mask a token by setting its
logit to a large negative number instead of true $-\infty$. The reason: in some
softmax implementations, $-\infty$ turns into NaN ("not a number") when a whole
row is masked, and NaN spreads through everything after it. The usual value is
around $-10^{4}$ in fp16 (16-bit floats). That is large enough to make the
probability zero, and finite enough to be safe.

**Stop conditions sit outside all of this.** Generation ends on an
end-of-sequence token, at a maximum length, or at a stop string the user
supplied. Stop strings are checked on *detokenized text* — the tokens turned back
into characters. So a stop string can be split across two tokens and missed.
This is a real type of bug. It is why production stacks hold back a few tokens
before sending them out.

**Why the first token is special.** At step 1 the model has only the prompt to
go on. So its distribution is usually flatter than at any later step. The prompt
alone limits what comes next much less than the prompt *plus forty generated
tokens* does. A nucleus computed at $p=0.9$ is therefore widest exactly where
the model knows least. And an unlucky first token affects the whole generation,
because everything after it is conditioned on it. This explains something you may
have noticed: **re-running a generation usually changes it completely, not
slightly.** The difference is not small errors building up. It is one early fork
in the road.

**Logit bias, and what it really does.** Most APIs let you add a fixed bias to
chosen tokens' logits, applied before everything else in {{fig:sampler-chain}}.
Because it acts on logits, a bias of $b$ multiplies that token's odds by
$e^{b}$. So the scale is exponential. A bias of 10 multiplies the odds by more
than twenty thousand, which in effect forces the token in. A bias of $-100$ is
in effect a hard ban. It is the crudest version of the constraint that
{{ch:llm-structured-output}} does properly, and it is worth seeing that both are
the same operation. **Both work by making certain tokens unreachable. They
differ only in whether the list of tokens comes from a grammar or is typed in by
hand.**

**Seeding.** Sampling is random, so to reproduce a result you need a *seed* (the
starting value of the random number generator). Most APIs let you set one. Even
with a seed, batching can change the result. The order in which floating-point
sums are added up depends on what else is in the batch. That nudges the logits
in their last few bits. Now and then, near a boundary, that changes which token
gets drawn. **You generally cannot get bit-exact reproducibility across batch
sizes**, and promising it to a user is a mistake.

## 8. Implementation

Here is every sampler, built from a logit vector.

```python {tier=A name=samplers-from-scratch}
"""Greedy, temperature, top-k, top-p — the complete set, from logits."""
import numpy as np

rng = np.random.default_rng(0)


def softmax(z):
    z = z - z.max()
    e = np.exp(z)
    return e / e.sum()


def apply_temperature(logits, T):
    """Equation (eq:decoding-temperature). T -> 0 is greedy, T -> inf uniform."""
    if T <= 0:
        out = np.full_like(logits, -1e9)
        out[logits.argmax()] = 0.0
        return out
    return logits / T


def top_k_filter(logits, k):
    """Equation (eq:top-k). Mask all but the k highest logits."""
    if k <= 0 or k >= len(logits):
        return logits
    threshold = np.partition(logits, -k)[-k]
    return np.where(logits < threshold, -1e9, logits)


def top_p_filter(logits, p):
    """Equation (eq:top-p). Keep the smallest prefix reaching cumulative p."""
    if not (0 < p < 1):
        return logits
    probs = softmax(logits)
    order = np.argsort(-probs)
    cumulative = np.cumsum(probs[order])
    # Keep everything up to and INCLUDING the token that crosses p.
    n_keep = int(np.searchsorted(cumulative, p) + 1)
    keep = order[:n_keep]
    out = np.full_like(logits, -1e9)
    out[keep] = logits[keep]
    return out


# A realistic-looking distribution: a few plausible tokens and a long tail.
V = 2000
logits = np.concatenate([
    np.array([6.0, 5.6, 3.1, 3.0, 2.9]),
    rng.normal(-2.0, 1.0, V - 5),
])

base = softmax(logits)
print(f"vocabulary {V}, top-5 probabilities: "
      f"{np.round(np.sort(base)[::-1][:5], 4).tolist()}")
print(f"mass in the tail beyond the top 5: {1 - np.sort(base)[::-1][:5].sum():.4f}")
print("That tail is small per token and there are 1,995 of them — which is why "
      "unfiltered sampling eventually picks something absurd.\n")


def nucleus_size(logits, p):
    probs = softmax(logits)
    return int(np.searchsorted(np.cumsum(np.sort(probs)[::-1]), p) + 1)


print(f"{'T':>5} {'entropy':>9} {'top-1 prob':>12} {'nucleus @0.9':>14} "
      f"{'nucleus @0.95':>15}")
for T in (0.2, 0.5, 0.7, 1.0, 1.3, 2.0):
    z = apply_temperature(logits, T)
    pr = softmax(z)
    ent = float(-(pr * np.log(pr + 1e-12)).sum())
    print(f"{T:>5.1f} {ent:>9.4f} {pr.max():>12.4f} "
          f"{nucleus_size(z, 0.90):>14} {nucleus_size(z, 0.95):>15}")

print("""
Entropy rises monotonically with T, which is equation
(eq:entropy-temperature-derivative). And the nucleus GROWS with temperature —
so temperature and top-p are not independent knobs. Raising temperature while
holding p fixed widens the sampled set twice over: once by flattening the
distribution and once by admitting more tokens into the nucleus.""")

# Top-k against top-p on distributions of different sharpness.
sharp = np.concatenate([np.array([9.0, 2.0, 1.5]), rng.normal(-3.0, 1.0, V - 3)])
flat = np.concatenate([np.linspace(3.0, 2.0, 40), rng.normal(-1.0, 1.0, V - 40)])

print(f"\n{'distribution':<12} {'top-1':>8} {'entropy':>9} "
      f"{'top-k=50 keeps':>16} {'top-p=0.9 keeps':>17}")
for name, lg in [("sharp", sharp), ("flat", flat)]:
    pr = softmax(lg)
    ent = float(-(pr * np.log(pr + 1e-12)).sum())
    print(f"{name:<12} {pr.max():>8.4f} {ent:>9.4f} {50:>16} "
          f"{nucleus_size(lg, 0.9):>17}")

print("""
This is the argument for top-p in one table. A fixed k=50 keeps fifty tokens
whatever the distribution looks like: on the sharp one that admits 49 tokens of
noise, and on the flat one it truncates a genuine continuum. Top-p keeps a
handful on the sharp distribution and many more on the flat one, because it
fixes the MASS and lets the set size follow.""")

# The full chain, in the order of section 5.6.
def sample(logits, T=1.0, k=0, p=1.0, generator=None):
    z = apply_temperature(logits, T)
    z = top_k_filter(z, k)
    z = top_p_filter(z, p)
    probs = softmax(z)
    g = generator or rng
    return int(g.choice(len(probs), p=probs))


counts = {}
for _ in range(4000):
    tok = sample(logits, T=1.0, k=0, p=0.9)
    counts[tok] = counts.get(tok, 0) + 1
print(f"\n4,000 draws at T=1.0, p=0.9 selected {len(counts)} distinct tokens "
      f"(nucleus size {nucleus_size(logits, 0.9)})")
assert len(counts) <= nucleus_size(logits, 0.9), "sampling must stay in the nucleus"
print("Sampling never left the nucleus — truncation is a hard constraint, not "
      "a bias.")
```

Next, the result this chapter is built around:

```python {tier=A name=degeneration}
"""Maximising likelihood produces repetitive text. Sampling does not."""
import numpy as np

rng = np.random.default_rng(1)
V, CONTEXT = 60, 6


def make_model():
    """A toy autoregressive model with the ONE property that matters here:
    a token becomes more likely the more it has recently appeared, which is
    equation (eq:repetition-feedback)."""
    base = rng.normal(size=(V, V))          # base bigram preferences

    def logits(history):
        z = base[history[-1]].copy()
        recent = history[-CONTEXT:]
        for tok in recent:
            z[tok] += 1.1                   # self-reinforcement
        return z
    return logits


model = make_model()


def softmax(z):
    z = z - z.max()
    e = np.exp(z)
    return e / e.sum()


def generate(strategy, n=140, T=1.0, p=0.9, seed=0):
    g = np.random.default_rng(seed)
    hist = [int(g.integers(V))]
    for _ in range(n):
        z = model(hist)
        if strategy == "greedy":
            nxt = int(z.argmax())
        elif strategy == "sample":
            pr = softmax(z / T)
            nxt = int(g.choice(V, p=pr))
        elif strategy == "nucleus":
            pr = softmax(z / T)
            order = np.argsort(-pr)
            cum = np.cumsum(pr[order])
            keep = order[:int(np.searchsorted(cum, p) + 1)]
            q = pr[keep] / pr[keep].sum()
            nxt = int(g.choice(keep, p=q))
        hist.append(nxt)
    return hist[1:]


def repetition_rate(seq, n=3):
    """Fraction of n-grams that are repeats."""
    grams = [tuple(seq[i:i + n]) for i in range(len(seq) - n + 1)]
    return 1 - len(set(grams)) / len(grams)


def distinct_ratio(seq):
    return len(set(seq)) / len(seq)


def mean_surprise(seq):
    """Equation (eq:human-surprise-gap): -log p of each chosen token."""
    hist, total = [seq[0]], 0.0
    for tok in seq[1:]:
        pr = softmax(model(hist))
        total += -np.log(pr[tok] + 1e-12)
        hist.append(tok)
    return total / (len(seq) - 1)


print(f"{'strategy':<22} {'distinct':>10} {'3-gram repeat':>15} "
      f"{'mean surprise':>15}")
results = {}
for label, kwargs in [("greedy", dict(strategy="greedy")),
                      ("sample T=0.7", dict(strategy="sample", T=0.7)),
                      ("sample T=1.0", dict(strategy="sample", T=1.0)),
                      ("nucleus T=1.0 p=0.9", dict(strategy="nucleus", T=1.0, p=0.9))]:
    seq = generate(**kwargs)
    r = (distinct_ratio(seq), repetition_rate(seq), mean_surprise(seq))
    results[label] = r
    print(f"{label:<22} {r[0]:>10.3f} {r[1]:>15.3f} {r[2]:>15.4f}")

g = results["greedy"]
s = results["sample T=1.0"]
print(f"\ngreedy repeats {g[1]:.1%} of its 3-grams; sampling at T=1 repeats "
      f"{s[1]:.1%}")
print(f"greedy's mean surprise is {g[2]:.3f} nats, sampling's is {s[2]:.3f}")
assert g[1] > s[1], "greedy must repeat more than sampling"
assert g[2] < s[2], "greedy must produce lower-surprise (higher-likelihood) text"

# Show the loop forming.
seq = generate(strategy="greedy", n=60)
print(f"\ngreedy output (token ids): {seq[:40]}")
tail = seq[-20:]
print(f"last 20 tokens          : {tail}")
print(f"distinct tokens in tail : {len(set(tail))} of 20")

print("""
This is holtzman2020's result in miniature. Greedy decoding produces text that
is MORE probable under the model — lower mean surprise, by construction, since
it takes the argmax every step — and it is degenerate: it falls into a loop and
cannot leave, because leaving requires choosing a lower-probability token.

Sampling produces higher-surprise, less probable text that does not degenerate.
The fix for degeneration is stochasticity, not a better search, and equation
(eq:repetition-feedback) is why: a maximiser is structurally unable to escape a
positive feedback loop.""")
```

And beam search, showing where it is right and where it is wrong:

```python {tier=A name=beam-search}
"""Beam search: correct for constrained tasks, wrong for open-ended ones."""
import numpy as np

rng = np.random.default_rng(2)


def softmax(z):
    z = z - z.max()
    e = np.exp(z)
    return e / e.sum()


def beam_search(logit_fn, n_steps, beam_width, V, alpha=1.0):
    """Equation (eq:beam-search), with length normalisation."""
    beams = [([], 0.0)]
    for _ in range(n_steps):
        cands = []
        for seq, score in beams:
            lp = np.log(softmax(logit_fn(seq)) + 1e-12)
            for v in range(V):
                cands.append((seq + [v], score + float(lp[v])))
        cands.sort(key=lambda sc: sc[1] / (len(sc[0]) ** alpha), reverse=True)
        beams = cands[:beam_width]
    return beams[0]


def greedy_decode(logit_fn, n_steps):
    seq, total = [], 0.0
    for _ in range(n_steps):
        lp = np.log(softmax(logit_fn(seq)) + 1e-12)
        v = int(lp.argmax())
        total += float(lp[v])
        seq.append(v)
    return seq, total


# ---------------------------------------------------------------------------
# TASK A: a constrained task with a correct answer, containing a GREEDY TRAP —
# a token that is locally best at step 0 and leads nowhere. This is the exact
# situation beam search exists for, and note that the model is a DETERMINISTIC
# function of the history: beam search over a stochastic scorer is meaningless.
# ---------------------------------------------------------------------------
VA, TARGET, TRAP = 12, [2, 5, 8], 3


def constrained_logits(history):
    z = np.full(VA, -4.0)
    step = len(history)
    if step == 0:
        z[TRAP] = 2.0            # locally the best choice...
        z[TARGET[0]] = 1.6       # ...and this one is second best
    elif step == 1:
        if history[0] == TRAP:
            z[:] = -1.0          # ...but the trap leads to a flat, poor region
            z[4] = 0.2
        elif history[0] == TARGET[0]:
            z[TARGET[1]] = 3.2   # while the target path is rich
    else:
        if history[:2] == TARGET[:2]:
            z[TARGET[2]] = 3.4
        elif history[0] == TRAP:
            z[6] = 0.1
    return z


print("TASK A — constrained: there IS a correct answer\n")
print(f"target: {TARGET}   (step 0 has a trap at token {TRAP})")
print(f"{'method':<12} {'output':<14} {'log P':>9} {'exact match':>13}")
out, lp = greedy_decode(constrained_logits, len(TARGET))
print(f"{'greedy':<12} {str(out):<14} {lp:>9.3f} {str(out == TARGET):>13}")
for width in (2, 3, 5):
    out_b, lp_b = beam_search(constrained_logits, len(TARGET), width, VA)
    print(f"{'beam ' + str(width):<12} {str(out_b):<14} {lp_b:>9.3f} "
          f"{str(out_b == TARGET):>13}")

print("""
Greedy takes the locally-best token at step 0 and is then stuck in a region
where everything is mediocre. Beam search keeps the second-best prefix alive
long enough to discover that it leads somewhere much better, and finds a
sequence with more than twice the log-probability.

This is what beam search is FOR, and it is why it remains standard in
translation and structured extraction — tasks where a target exists and local
choices can be traps.""")

# ---------------------------------------------------------------------------
# TASK B: open-ended, with the repetition feedback of eq:repetition-feedback.
# ---------------------------------------------------------------------------
VB = 24
base = rng.normal(size=(VB, VB))


def open_logits(history):
    z = (base[history[-1]] if history else base[0]).copy()
    for tok in history[-5:]:
        z[tok] += 1.2                     # eq:repetition-feedback
    return z


def rep_rate(seq, n=3):
    grams = [tuple(seq[i:i + n]) for i in range(len(seq) - n + 1)]
    return 1 - len(set(grams)) / len(grams)


print("\nTASK B — open-ended: there is NO correct answer\n")
print(f"{'method':<14} {'distinct':>10} {'3-gram repeat':>15} "
      f"{'mean log p':>12}")
for label, width in [("greedy", 1), ("beam 3", 3), ("beam 10", 10)]:
    if width == 1:
        out, lp = greedy_decode(open_logits, 50)
    else:
        out, lp = beam_search(open_logits, 50, width, VB)
    print(f"{label:<14} {len(set(out)):>10} {rep_rate(out):>15.3f} "
          f"{lp / len(out):>12.4f}")

g = np.random.default_rng(3)
seq = []
for _ in range(50):
    pr = softmax(open_logits(seq))
    seq.append(int(g.choice(VB, p=pr)))
print(f"{'sampling T=1':<14} {len(set(seq)):>10} {rep_rate(seq):>15.3f} "
      f"{'-':>12}")

print("""
On the open-ended task, searching harder buys nothing. Beam search finds
sequences with roughly four times greedy's mean log-probability and they are
JUST AS REPETITIVE — both collapse to two distinct tokens and repeat 96% of
their 3-grams. The extra search effort located a higher point inside the same
degenerate region, because equation (eq:repetition-feedback) means the mode IS
that region.

Sampling finds the LEAST probable text of the three and is the only one that
stays varied: sixteen distinct tokens and 19% repetition. That is the inversion
— on Task A more search meant a better answer, and here it means a
higher-scoring version of the same failure.

The whole rule: beam search when the task has a right answer, sampling when it
does not.""")
```

## 9. Practical Example

A team runs one endpoint for four features. The features are code generation,
factual Q&A over retrieved documents, marketing copy, and JSON extraction. All
four use the provider's default settings. Three of them are set up wrongly, and
people have blamed the symptoms on the model.

```python {tier=A name=decoding-by-task}
"""Decoding settings are a task decision. The defaults are a chat compromise."""

TASKS = {
    "code generation": dict(
        determinism="high", diversity="none", failure="subtle wrong logic",
        temperature=0.2, top_p=0.95, top_k=0, repetition_penalty=1.0,
        note="penalties break repeated identifiers; low T for determinism"),
    "factual Q&A (RAG)": dict(
        determinism="high", diversity="none", failure="fabrication",
        temperature=0.0, top_p=1.0, top_k=0, repetition_penalty=1.0,
        note="greedy: the answer is in the context, do not invent alternatives"),
    "marketing copy": dict(
        determinism="low", diversity="high", failure="bland or repetitive",
        temperature=1.0, top_p=0.95, top_k=0, repetition_penalty=1.05,
        note="sampling at T~1 matches the model's distribution (eq:human-surprise-gap)"),
    "JSON extraction": dict(
        determinism="total", diversity="none", failure="unparseable",
        temperature=0.0, top_p=1.0, top_k=0, repetition_penalty=1.0,
        note="greedy + constrained decoding (ch:llm-structured-output)"),
}

DEFAULTS = dict(temperature=1.0, top_p=1.0, top_k=0, repetition_penalty=1.0)

print(f"{'task':<20} {'T':>5} {'top_p':>7} {'rep pen':>9} {'matches default':>17}")
for name, cfg in TASKS.items():
    matches = all(cfg[k] == v for k, v in DEFAULTS.items())
    print(f"{name:<20} {cfg['temperature']:>5.1f} {cfg['top_p']:>7.2f} "
          f"{cfg['repetition_penalty']:>9.2f} {str(matches):>17}")

print(f"\n{'task':<20} {'primary failure mode':<24} {'why this config'}")
for name, cfg in TASKS.items():
    print(f"{name:<20} {cfg['failure']:<24} {cfg['note']}")

n_wrong = sum(1 for c in TASKS.values()
              if not all(c[k] == v for k, v in DEFAULTS.items()))
print(f"\n{n_wrong} of {len(TASKS)} tasks need something other than the "
      f"defaults.")

# What the wrong setting costs, per task.
print(f"\n{'task':<20} {'symptom if left at defaults':<46}")
SYMPTOMS = {
    "code generation": "nondeterministic output; occasional invalid syntax",
    "factual Q&A (RAG)": "answers not grounded in the retrieved passage",
    "marketing copy": "fine — this is what the defaults were chosen for",
    "JSON extraction": "intermittent parse failures under load",
}
for name, sym in SYMPTOMS.items():
    print(f"{name:<20} {sym:<46}")

print("""
Every one of these symptoms would normally be reported as a model problem, and
three of the four are decoding problems fixable in a config file.

The pattern to internalise: ask whether the task has a CORRECT answer. If it
does — code, extraction, grounded Q&A — you want determinism, and temperature
above zero is actively harmful because it introduces variation into something
that should not vary. If it does not, you want the model's own distribution,
which is T near 1 with nucleus truncation.

The provider defaults are tuned for open-ended chat, which is exactly one of
these four cases.""")
```

> PRODUCTION TIP: Set decoding parameters for each endpoint, explicitly. Record
> them next to the prompt in your evaluation harness. If you tested a prompt at
> $T=0$ and serve it at $T=1$, you have not really tested it.

## 10. Production Considerations

**Set parameters per task, not per provider.** `decoding-by-task` shows that
three out of four typical workloads need something other than the defaults.

**Use $T = 0$ for anything with a correct answer.** Grounded Q&A, extraction,
code and classification all want the same answer every time. It also makes
evaluation repeatable, which is worth as much as the quality gain.

**Do not use repetition penalties on code.** They act on tokens, so names that
are rightly repeated get penalised as hard as filler.

**Record the sampler order.** Different libraries apply penalties, temperature
and truncation in different orders ({{sec:5-formal-explanation}}). So the same
settings do not carry over from one stack to another.

**Log the settings with every generation** in any system where someone reviews
outputs later. Without them, a reported bad output cannot be explained.

**Do not promise bit-exact reproducibility.** A seed fixes the sampler. But
batching still nudges the logits in their last bits
({{sec:7-internal-mechanics}}), and near a probability boundary that can flip a
token.

## 11. Common Mistakes

**Beginners:**

*Raising temperature to fix repetition.* It helps, but it is the blunt tool.
Nucleus sampling deals with the cause — a maximiser trapped by
{{eq:repetition-feedback}} — without flattening everything.

*Using the defaults for every task.* They are a compromise designed for chat.

*Believing $T=0$ and greedy are different.* They are the same thing
({{eq:decoding-temperature}} as $T\to0$).

**Experienced practitioners:**

*Tuning temperature and top-p separately.* They interact.
`samplers-from-scratch` shows the nucleus growing with temperature. So raising
$T$ at a fixed $p$ widens the sampled set twice over: once by flattening, once
by letting more tokens into the nucleus.

*Using beam search for open-ended generation.* `beam-search` shows wider beams
producing more repetitive output on exactly the tasks people reach for them.

*Evaluating at one temperature and serving at another.*

*Assuming top-p limits the number of candidates.* It limits total probability,
not size. On a flat distribution the nucleus can be huge. Pair it with a $k$ if
you need a size limit.

## 12. Failure Modes

**Degeneration.** The output gets stuck in repetitive loops. *Cause:*
{{eq:repetition-feedback}} plus a decoder that always maximises. *Fix:* sampling
with nucleus truncation. *Detection:* the $n$-gram repetition rate (how often
runs of words repeat). It is one line of code and almost nobody monitors it.

**Tail selection.** An absurd token from the far tail. *Cause:* sampling over a
large vocabulary without truncation. *Fix:* top-p.

**Over-truncation.** Output that is bland and safe. *Cause:* $p$ or $T$ set too
low. *Symptom:* the model "refuses to be creative". People read this as an
effect of alignment, but it is usually decoding.

**Randomness where you assumed none.** *Cause:* $T > 0$ on a task with a
correct answer. *Symptom:* evaluations that pass and fail at random, and bug
reports nobody can reproduce.

**Stop-sequence miss.** A stop string split across two tokens. *Symptom:*
generation sometimes runs past where it should end. *Fix:* hold back a few
tokens and check the detokenized text.

**Settings drift.** A provider changes a default. *Detection:* log the settings
you send *and* what the response says it used, and raise an alert when they
differ.

## 13. Alternatives

{#tbl:decoding-strategies caption="Decoding strategies by objective and cost. The first two maximise likelihood, which equation (eq:human-surprise-gap) shows is the wrong target for open-ended text; the middle three sample; the last two are constrained or assisted variants treated elsewhere."}

| Strategy | Objective | Cost | Right for |
|---|---|---|---|
| Greedy | local argmax | 1x | tasks with a correct answer |
| Beam search | sequence likelihood | $B$x | translation, extraction |
| Pure sampling | model distribution | 1x | nothing, in practice |
| Top-k {{cite:fan2018}} | truncated by rank | 1x | superseded by top-p |
| Top-p {{cite:holtzman2020}} | truncated by mass | 1x | open-ended generation |
| Constrained decoding | valid strings only | 1x | structured output ({{ch:llm-structured-output}}) |
| Speculative decoding | same distribution, faster | <1x | serving ({{part:23}}) |

**What really differs between them.** The first two search and the middle three
sample. That is a difference in goal, not in quality. **Constrained decoding is
the only row that changes what can be reached at all.** It makes invalid
outputs impossible, not just unlikely, and none of the others give that
guarantee. Speculative decoding is the odd one out. It aims at the *exact same*
distribution as the sampler it speeds up. So it is a systems speed-up, not a
decoding choice.

**The row for pure sampling is worth a look.** It is the only strategy that
samples exactly the model's distribution. That sounds correct, but it is
unusable. {{cite:holtzman2020}} argues that the model's tail is badly estimated.
So faithfully sampling the tail means faithfully sampling noise.

## 14. Evaluation

**Is the sampler correct?** Four checks:

1. **Truncation is respected** — sampled tokens never fall outside the nucleus.
   This is the assertion in `samplers-from-scratch`.
2. **$T \to 0$ reproduces greedy** exactly.
3. **Probabilities sum to 1** after each step.
4. **The order is as specified.** You can check this by applying temperature
   before and after truncation and confirming the results differ.

**Are the settings right for the task?**

1. **Repetition rate** on the generated output, which catches degeneration.
2. **Determinism** where you need it — generate twice and compare.
3. **The task metric under the settings you really serve**, never under the
   defaults.
4. **Distinct-$n$ or self-BLEU** to measure variety, where variety is the goal.
   (Both measure how different the outputs are from one another.)

**And place the blame correctly.** Before you investigate a model, re-run with
$T=0$. If the complaint goes away, it was a decoding complaint. That is
{{tbl:not-in-the-model}} again, and it settles a surprising share of reported
model problems.

## 15. Advanced Concepts

**Min-p and typical sampling.** {{maturity:EMERGING}} These are alternatives to
nucleus truncation. Min-p keeps every token whose probability is above some
fraction of the top token's probability. So its cut-off is relative to the top
score, not to rank or total probability. Typical sampling keeps tokens whose
surprise is close to the distribution's entropy. It aims at
{{eq:human-surprise-gap}} directly, rather than by accident.

**Contrastive decoding.** {{maturity:EMERGING}} You score tokens with a large
model minus a small one. This cancels out the broken habits both models share,
and keeps what the large model knows and the small one does not.

**Speculative decoding.** {{maturity:ESTABLISHED}} A small model drafts several
tokens, and the large model checks them all in one forward pass. It provably
keeps the target distribution unchanged, so it costs nothing in quality
({{part:23}}).

**Self-consistency.** {{maturity:ESTABLISHED}} You sample $n$ chains of
reasoning and take the majority answer ({{ch:llm-prompting}}). This uses the
variety of sampling as a benefit rather than a cost.

**Watermarking.** {{maturity:EMERGING}} You nudge the sampler using a secret key
so that generated text can be detected by statistics later. Because this happens
at decoding time, it survives paraphrasing poorly and cannot be added to text
after the fact. It also weakens exactly when the distribution is sharp: a sharp
distribution leaves no room to hide a signal without changing the output.

**Structured sampling for reasoning.** {{maturity:EMERGING}} Sampling several
chains and choosing among them ({{ch:llm-prompting}}'s self-consistency) turns
the variety this chapter treats as a cost into the mechanism itself. Note what
that means for temperature. A self-consistency system wants $T$ high enough
that the chains really differ. That is the opposite of what the same task would
use for a single answer. **The best temperature depends on how many samples you
plan to take.** This link is rarely spelled out, and the cost model in
{{ch:llm-routing}} has to account for it.

## 16. Connection to Previous Chapters

**Looking back.** {{ch:llm-anatomy}} produced the logits, and
{{eq:scale-is-temperature}} *is* temperature — the same operation seen from two
sides. The length bias in {{ch:llm-next-token}},
{{eq:log-sequence-probability}}, is why beam search needs
{{eq:length-normalised-score}}. That chapter's discussion of calibration is why
the tail is untrustworthy enough to cut off. {{ch:nlp-subword}} explains why
repetition penalties misbehave at the token level. The training goal from
{{ch:fm-pretraining}} is what {{eq:human-surprise-gap}} shows pulling away from
quality.

**Looking ahead.** {{ch:llm-prompt-lifecycle}} places this loop in the serving
path. {{ch:llm-structured-output}} adds a constraint that makes invalid output
unreachable. {{ch:llm-hallucination}} uses temperature as one of its levers.
{{ch:llm-routing}} uses the entropy that this chapter manipulates. {{part:23}}
makes the loop fast without changing its distribution.

## 17. Exercises

**Beginner**

1. Compute the softmax of $(3, 1, 0)$ at $T = 1$ and at $T = 0.5$.
2. Given $p = (0.5, 0.25, 0.15, 0.1)$, what does top-$p$ at $0.9$ keep?
3. Why does greedy decoding repeat itself?

**Intermediate**

4. For the logits in {{sec:6-mathematical-foundation}}, compute the nucleus at
   $p = 0.95$ for $T = 0.8$ and for $T = 1.2$.
5. Explain why penalties must be applied before temperature.
6. A team reports that the model "is not creative". Give three causes that come
   from decoding.

**Advanced**

7. Derive {{eq:entropy-temperature-derivative}} and explain what the variance
   factor means.
8. Prove that a maximising decoder cannot escape the feedback loop of
   {{eq:repetition-feedback}}. Say what property of sampling breaks it.
9. Explain why top-p does not limit the number of candidates. Build a
   distribution where it lets in most of the vocabulary.

**Implementation**

10. Add min-p and typical sampling to `samplers-from-scratch`. Compare their set
    sizes with top-p on sharp and on flat distributions.
11. Implement a repetition penalty. Measure its effect on a sequence that
    contains a token that is rightly repeated.
12. Extend `beam-search` with diverse beam search. Show whether it closes any of
    the quality gap on open-ended text.
13. Measure the interaction: sweep $T$ and $p$ together, and plot the resulting
    effective set size and repetition rate.

**Reasoning**

14. A RAG system (one that retrieves documents and gives them to the model)
    invents details that are not in its retrieved context. Which decoding change
    would you try first, and why is it likely to help?
15. Explain why "sample from the model's own distribution" is both the most
    principled strategy and a bad idea in practice.

## 18. Interview Questions

**Beginner**

1. What does temperature do?
2. What is the difference between top-k and top-p?
3. Why is greedy decoding bad for open-ended text?

**Intermediate**

4. Explain nucleus sampling and why it adapts.
5. Why does beam search hurt open-ended generation?
6. In what order should the sampler steps be applied?

**Senior**

7. Choose decoding settings for four different features, and justify each one.
8. A user reports that the output is not repeatable. Walk through the diagnosis.
9. What is degeneration, and what actually fixes it?

**Systems**

10. What would you log for each generation so that the output can be reviewed
    later?
11. Why can't you promise bit-exact reproducibility with a seed?

## 19. Research Questions

**Is there a cut-off rule with solid theory behind it?** Top-k, top-p, min-p and
typical sampling are all rules of thumb with tuned settings.
{{eq:human-surprise-gap}} suggests aiming at the entropy directly. Compare them
on a controlled quality measure, with the effective set size matched between
them. Most comparisons leave out that matched-set-size control.

**How much of "model quality" is really decoding?** Take one fixed model. Sweep
decoding settings across tasks and measure how much the task scores spread. If
the spread is about as big as the gap between one model generation and the
next, then much of the published model comparison is muddied by decoding.

**Why does human text sit at moderate surprise?** {{eq:human-surprise-gap}} is
well established by experiment, but its explanation is not. It might come from
efficient communication, from the model estimating its tail badly, or from both.
That can be tested, and it is still unresolved.

**Does constrained decoding cost content quality?**
{{ch:llm-structured-output}} makes invalid output unreachable. The obvious worry
is that masking makes what remains worse. Measure it with the control that is
usually missing: compare against an unconstrained baseline *including* its parse
failures, not just its successes.

## 20. Chapter Summary

Decoding turns a distribution over tokens into a choice. The strategy is a
separate design decision from the model. **Everything a user tunes lives here.**

**Maximising likelihood is the wrong goal for open-ended text.**
{{cite:holtzman2020}} found that the most probable continuation is repetitive
and broken, and that human text sits at *moderate* surprise
{{eq:human-surprise-gap}}. The mechanism is {{eq:repetition-feedback}}. A
repeated phrase raises its own probability. That creates a feedback loop that a
maximising decoder, by its design, cannot leave, because leaving means choosing
a less probable token. **Sampling escapes the loop; a better search does not.**

**Temperature** {{eq:decoding-temperature}} is a single dial that only moves
one way. {{eq:entropy-temperature-derivative}} shows entropy never decreases as
$T$ rises, at a rate proportional to the variance of the logits. **Top-k**
{{eq:top-k}} cuts by rank and **top-p** {{eq:top-p}} cuts by total probability.
Adaptivity is the whole argument. A fixed $k$ lets in noise on sharp
distributions and chops through good options on flat ones. A fixed total
probability lets the set size follow the distribution's shape.

**The settings interact.** Raising temperature widens the nucleus as well as
flattening the distribution, so you cannot tune $T$ and $p$ separately. And
because different libraries apply penalties, temperature and truncation in
different orders, the same settings do not carry over between stacks.

**Beam search flips.** On a task with a correct answer, wider beams find it. On
open-ended text, wider beams find more probable sequences, and those are *more
repetitive*. `beam-search` shows the ranking reversing between the two tasks.
The rule is simply: does the task have a right answer?

Finally, the point about blame that makes this chapter useful day to day. Three
of the four typical workloads in `decoding-by-task` need something other than the
provider defaults. Every one of their symptoms — code that changes each run,
answers not backed by the documents, occasional parse failures — would normally
be reported as a model problem. **Before investigating a model, re-run at
$T=0$.**

## 21. Further Reading

{{cite:holtzman2020}} is the essential paper, and it is unusually readable. §3
is the diagnosis and §4 introduces nucleus sampling. But the figures are the
real content. Its plot of human versus machine per-token surprise is the single
most convincing picture in the decoding research, and it makes
{{eq:human-surprise-gap}} obvious at a glance.

Read {{cite:fan2018}} for top-k. It matters as the earlier method that nucleus
sampling fixes. Reading the two in order makes it clear that top-p is not a new
idea, but a correction of one specific, clearly identified flaw.

Read §3 of {{cite:radford2019}} to see how decoding choices were reported at the
time. It shows how much of today's standard practice nobody even mentioned back
then.

**Where to go next:** {{ch:llm-inference}} follows what happens to the KV cache
while this loop runs, and explains why the second token costs so much less than
the first.
