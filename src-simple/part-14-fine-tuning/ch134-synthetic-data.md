---
id: ft-synthetic
number: 134
part: XIV
tier: full
status: draft
requires: [ft-datasets, ft-sft, fm-instruction-tuning, math-random-vars]
provides: [diversity-collapse, quality-filters-rareness, source-grounded-synthesis,
           systematic-versus-random-noise, error-taxonomy, external-oracle,
           self-eval-agreement]
citations: [wang2023selfinstruct, gunasekar2023, zhou2023lima, lee2022dedup,
            hinton2015]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Tell apart the **two** *collapse* mechanisms in synthetic-data pipelines, and say
  which one you actually have. *Synthetic data* is training data that a model
  generates, rather than data people wrote. *Collapse* means the data, round after
  round, loses its variety until the model only produces a narrow set of outputs.
- Explain why a quality filter based on *likelihood* (how probable the model thinks
  an example is) is really a **rareness filter**. And explain why it is more
  dangerous than the repeated self-training it was added to protect.
- *Ground* generation, so that synthetic examples take their variety from a real
  source instead of from the generator. Grounding means generating *from* real
  material, such as a document or a database row.
- Tell **random** label errors apart from **systematic** ones, and explain why an
  accuracy rate cannot tell them apart.
- Design a check that a misconception shared by the generator and the evaluation
  cannot pass.

## 2. Why This Matters

{{cite:wang2023selfinstruct}} turned instruction data from a labelling problem
into a compute problem. Instead of paying people to write examples, you pay for a
model to write them. That change is real and enormous. This chapter is about what
it costs. And the measurements did not come out where popular belief says they
should.

**Recursion, on its own, was fine.** *Recursion* here means training a model on
the output of the previous model, again and again. {{sec:9-practical-example}}
runs eight generations of a model trained on nothing but its own output, with
4,000 examples per generation. The result: **all 8 modes alive, spread 4.88 →
4.75, tail mass 20% → 19%.** (A *mode* is one cluster or type in the data. The
*spread* measures how widely the data is scattered. *Tail mass* is the share of
data in the rare regions.) In plain words: almost nothing was lost. Self-training is
not harmful by nature. At 60 examples per generation it *does* get worse, down to 6
modes. But it happens slowly and noisily, and it is a **sample-size** problem. You
can fix it by paying for more samples.

**The quality filter is what collapsed it.** Use the same 4,000 examples, and add
the standard clean-up step of keeping the 70% with the highest likelihood. Now the
result is **8 modes → 1, spread 4.90 → 0.06, and the tail gone after a single
generation.** In plain words: a varied dataset shrank to one point, in one step.

**The filter did not break. It did exactly what it was asked.** A rare mode has
low likelihood *because* it is rare. So filtering for "quality" this way is really
filtering for typicality under a nicer name. **The dangerous part of a
synthetic-data pipeline is not the recursion. It is the filter added to make the
recursion safe.**

Then comes the second measurement, about what "95% accurate" hides.

**Suppose 20% of labels are wrong. If the errors are random, the affected region
still scores 0.776. If they are systematic, it scores 0.393, which is below
chance.** (Below chance means worse than guessing, which would score 0.5 here.) The
model has not become unsure. It has learned the generator's backwards rule and
applies it with confidence.

**And a held-out synthetic test set approves the mistake.** Under systematic
errors, the model's score on its own kind of test data ("self-eval") barely moves:
**0.756 → 0.718** as errors go from 10% to 30%. Meanwhile the true score in the
affected region falls **0.600 → 0.328**. The evaluation cannot see the error,
because it has the same error.

{{maturity:MATURE}} Synthetic instruction data. {{maturity:EMERGING}} The measured
account of what filtering does to it. {{maturity:ESTABLISHED}} Grounding in real
source material.

## 3. Prerequisites

{{ch:ft-datasets}} is essential. This chapter takes that chapter's argument about
coverage and applies it to data you *make* rather than data you choose. It also
inherits {{eq:metric-inherits-bias}} in a sharper form. You need {{ch:ft-sft}} for
the training loop, {{ch:fm-instruction-tuning}} for instruction formats, and
{{ch:math-random-vars}} for *mixtures* (distributions built from several clusters)
and tail mass.

## 4. Intuitive Explanation

### Two collapse mechanisms, and only one is famous

The story everyone tells goes like this. A model trained on its own output gets
worse, and each generation is a photocopy of a photocopy.

{{sec:9-practical-example}} says **that is true, and it is the smaller problem.**

**Mechanism one is sampling error.** Rare modes have few examples. A mode with few
examples is estimated badly. A badly estimated mode gets less weight in the next
round. So the error keeps pushing in one direction. **But this needs a small
sample.** At 4,000 examples per generation, the distribution survives eight rounds
intact. At 60, it gets worse slowly and noisily. Modes vanish and come back,
because whether a mode survives is close to a coin flip.

**Mechanism two is filtering.** Apply a quality filter and the collapse is
immediate, at *any* sample size. Eight modes go to one, and the tail is gone after
a single generation.

> **These are different problems with different fixes.** You solve mechanism one
> by generating more. Generating more makes mechanism two *worse*, because every
> extra round applies the filter again.

### Why the filter is the villain

The logic is short, and it is hard to escape:

1. Filters score samples by how good they look **to the model**.
2. An example that is rare but correct looks unlikely to the model.
3. So does an example that is wrong.
4. **The filter cannot tell them apart**, so it removes both.

Each pass piles more weight onto what the model already does confidently. That is
an exact description of the failure the filter was meant to prevent.

Picture a talent show where the judges only pass acts that look like last year's
winners. Each year the acts look more alike. The judges are not careless. They are
doing exactly what their rule says.

**And this applies far beyond a toy example.** Think of a reward model, an
LLM-as-judge (a language model asked to grade outputs), a *perplexity* threshold
(perplexity is another measure of how surprised the model is by a text), or a rule
for checking that text is well formed. Each one scores typicality as well as
quality. And inside the model's own distribution, an unusual-but-correct example
and an unusual-but-wrong one look the same. **Filtering synthetic data reliably
improves the average example and reliably narrows the set. Only the first half
gets measured.**

### Grounding works, and it has a limit

Keep 10% of each generation as real data. Use the same aggressive filter. Now
**6 modes survive instead of 1.** With 30% real data, **all 8** survive.

Here is the precise reason. **The real fraction is the only part of the recursion
that does not depend on what the model currently believes.** So it is the only part
that can bring back a mode the model has already lost. Synthetic data can amplify
variety the generator already has. It cannot create variety the generator lacks.

**But check the tail before you declare victory.** The true tail mass is 20%. With
10% real data, it is **2%**. With 30% real data, it is **6%**. **Grounding brings
back the modes, but not their weight.** The filter deletes the tail every round,
and the real data only refills part of it.

> **So this is a ranking of options, not a fix.** Grounding prevents collapse. It
> does not make aggressive filtering safe. If you need the tail, and
> {{ch:ft-datasets}} argued that you do, **change the filter**. Do not try to make
> up for it.

### The other half: not all wrong examples are equally wrong

"Our synthetic data is 95% accurate" is the number every pipeline reports. On its
own it says almost nothing. It does not say whether the wrong 5% is scattered
around or packed into one place.

**Random errors are nearly harmless.** They disagree with each other and with the
data around them. So they raise the lowest loss you can reach, without moving the
model's decision boundary much.

**Systematic errors can be learned.** A generator with a consistent misconception
produces labels that are consistently wrong in one region. A model learns them,
because learning consistent patterns is exactly what a model is for.

The measurement: at 20% wrong labels, the affected region scores **0.776** under
random noise and **0.393** under systematic noise. That is **below chance.** The
error rate is the same in both cases.

> **Ninety-five per cent accurate with the 5% scattered is a mild tax.
> Ninety-five per cent accurate with the 5% being every example of one subtopic is
> a model confidently wrong about that subtopic. The headline number is identical.**

It is like a textbook with typos. A few random typos across the book barely matter.
One chapter where every answer in the key is wrong teaches you the wrong method,
and you will apply it with confidence.

### The evaluation shares the misconception

Now hold out part of the synthetic data as a test set. That is the obvious move,
and most pipelines make it. But that test set came from the same generator. It
carries the same misconception. So it **agrees with the model exactly where both
are wrong.**

Under systematic errors, self-eval moves only **0.756 → 0.718**. Over the same
range, the true score in the affected region falls **0.600 → 0.328**. Under
*random* errors, self-eval falls steeply (0.736 → 0.583). Random errors disagree
with each other, so they punish the model.

**Systematic errors agree with each other. So a synthetic test set built from them
rewards the model for repeating them.** This is {{ch:ft-datasets}}'s
{{eq:metric-inherits-bias}} in its worst form. There, the evaluation inherited the
*selection*. Here, it inherits the generator's *beliefs*. A shared misconception
does not just fail to detect the error. **It approves it.**

## 5. Formal Explanation

### 5.1 The generative recursion

Let $p_0$ be the real distribution. Let $\hat{p}_t$ be the model fitted at round
$t$ to $n$ samples drawn from $\hat{p}_{t-1}$, the previous round's model:

$$ \hat{p}_t = \mathcal{F}\big(x_1, \dots, x_n \sim \hat{p}_{t-1}\big) $$ (eq:collapse-recursion)

Each round's estimate has an error of size $O(n^{-1/2})$ per parameter: it shrinks
like one over the square root of the sample size. But the error is **not**
pulled back towards the truth. Round $t$ never sees $p_0$. So the errors add up
like a *random walk* (a path that drifts by random steps). And the walk has a trap:
once a mode's weight hits zero, it can never come back. Mathematicians call this an
*absorbing boundary*.

Take one cluster of the mixture, with weight $w$. Its expected number of samples is
$nw$. The chance of losing it entirely in one round is roughly $(1-w)^n$. **That
is tiny when $nw \gg 1$, and noticeable otherwise.** In plain words: if a mode
expects many samples per round, it is safe. If it expects only one or two, it can
easily get none. So mechanism one is a sample-size effect.

### 5.2 Filtering, formally

Suppose a filter keeps the top $\kappa$ fraction of samples by model likelihood.
It produces the new distribution

$$ q(x) \;\propto\; \hat{p}(x)\cdot \mathbb{1}\!\left[\hat{p}(x) \ge \tau_\kappa\right] $$ (eq:quality-filters-rareness)

The symbol that looks like a bold 1 is an *indicator*: it equals 1 when the
condition holds and 0 when it does not. **{{eq:quality-filters-rareness}} cuts off
the low-density region completely.** Low density is exactly where rare-but-valid
examples live. The recursion becomes

$$ \hat{p}_t = \mathcal{F}(x \sim q_{t-1}), \qquad \text{supp}(q_{t-1}) \subsetneq \text{supp}(\hat{p}_{t-1}) $$

The *support* of a distribution is the set of all values it can produce at all. So
the support **strictly shrinks every round**, no matter what $n$ is. That is why
the collapse is immediate at any sample size. It is a *deterministic* shrinking (it
happens every time, by rule), not a *random* drift.

### 5.3 Why grounding arrests it

Mix in a fraction $\rho$ of real data:

$$ \hat{p}_t = \mathcal{F}\big((1-\rho)\, q_{t-1} + \rho\, p_0\big) $$ (eq:grounding-is-the-fix)

Now $\text{supp}(p_0) \subseteq \text{supp}$ of the training mix, for every
$t$. In words: every value the real data can produce is always present in training.
So **no mode can be lost for good.** The *fixed point* (the distribution the
process settles into) satisfies

$$ p^{*} \approx \frac{\rho\, p_0}{\rho + (1-\rho)\,\mathbb{1}[\hat{p} \ge \tau]} $$

This brings back the *support*. But it leaves the tail's **weight** held down by
roughly a factor of $\rho$. That matches the measured 2% at $\rho = 0.1$ and 6% at
$\rho = 0.3$, against a true 20%.

### 5.4 Random versus systematic error

Write a corrupted label as $\tilde{y}$. Think of the corruption as a *channel*: a
process that takes the true label in and sometimes changes it on the way out.
Random noise looks like this:

$$ P(\tilde{y} \ne y \mid x) = \epsilon \quad\text{independent of } x $$

The *Bayes-optimal predictor* is the best possible prediction rule given the data.
Under this channel it is **unchanged**. The noise is symmetric, so
$\arg\max_y P(y \mid x)$ survives: the most likely label is still the right one.
Systematic noise looks like this instead:

$$ P(\tilde{y} \ne y \mid x) = \mathbb{1}[x \in R] $$

for some region $R$. Every label in that region is flipped. Now

$$ \arg\max_y P(\tilde{y} \mid x) = 1 - y^{*}(x) \quad \text{for } x \in R $$ (eq:systematic-noise-is-learnable)

**{{eq:systematic-noise-is-learnable}} says the best predictor on the corrupted
data is *inverted* on $R$.** It gives the opposite of the right answer. That is why
the measured accuracy there is below chance, not just a little worse. A model that
fits the training data well is *forced* to be wrong there.

### 5.5 Why self-evaluation certifies it

Suppose the evaluation labels come from the same channel. Then

$$ \mathcal{A}_{\text{self}} = P\big(\hat{y}(x) = \tilde{y}(x)\big) $$

This is how often the model's prediction matches the corrupted label. Under
systematic corruption, both $\hat{y}$ and $\tilde{y}$ are flipped on $R$. So they
**agree**:

$$ \mathcal{A}_{\text{self}} \approx \mathcal{A}_{\text{clean-on-}R^{c}} \quad\text{regardless of the error on } R $$ (eq:self-eval-agreement)

Under random corruption, the two disagree at a rate of
$\approx 2\epsilon(1-\epsilon)$, so self-eval **falls**.
**{{eq:self-eval-agreement}} is the formal statement that you can detect random
noise from the inside, but not systematic noise.**

> **IMPORTANT:** This makes the error *rate* the wrong number to report. The error
> *concentration*, how bunched together the errors are, is the right one. Two
> datasets with the same accuracy can differ in everything that matters. And no
> amount of extra evaluation on data from the same generator will tell them apart.

## 6. Mathematical Foundation

### 6.1 Mode survival, quantified

For a cluster with weight $w$ and $n$ samples, $P(\text{lost}) = (1-w)^n$. Take
$w = 0.02$, a cluster holding 2% of the data. At $n = 4000$,
$(0.98)^{4000} \approx 10^{-35}$. At $n = 60$, $(0.98)^{60} \approx 0.30$.

**That factor of $10^{34}$ between the two rows of the measurement explains
everything about why one run survived and the other drifted.** One number is
smaller than any chance you will ever meet in daily life. The other is close to one
in three. This is why "collapse" is a statement about $n$, not about self-training
itself.

### 6.2 The filter's contraction rate

Keeping the top $\kappa$ by density removes the bottom $(1-\kappa)$ tail. So after
$T$ rounds, the surviving support has size

$$ \mu_T \le \kappa^{T}\mu_0 $$ (eq:filter-contraction)

At $\kappa = 0.7$, $T = 8$: $0.7^{8} \approx 0.058$. **{{eq:filter-contraction}}
predicts the support shrinks to about a twentieth.** The measured spread went
4.90 → 0.06, a factor of 82. So the mechanism is right, and the toy shrinks even
faster than predicted. The reason: refitting a mixture to a cut-off sample also
*pulls the clusters towards the centre*, which adds to the cutting.

### 6.3 What a small oracle can detect

An *oracle* here means any trusted source of correct labels that does not come from
the generator, such as a person or a test you can run. To tell bunched errors from
scattered ones, you do not need to estimate the error rate. You only need to show
the errors are not independent. Suppose you sample $m$ errors, and they fall into
$k$ categories. A test for concentration will almost certainly (power
$\approx 1$) catch the case "all errors in one category", even for a surprisingly
small $m$:

$$ P(\text{all } m \text{ in one category} \mid \text{scattered}) = k^{-(m-1)} $$ (eq:concentration-test)

At $k = 20$, $m = 5$: $20^{-4} \approx 6\times10^{-6}$. That is about six in a
million. In plain words: if errors really were scattered, five of them landing in
the same category would almost never happen. **{{eq:concentration-test}} is why
"sample thirty failures and read them" is enough.** A larger clean evaluation set
does not replace it.

> **MATH NOTE:** {{eq:self-eval-agreement}} assumes the evaluation channel is
> *identical* to the training channel. In practice, using a second sampling
> temperature or a different prompt makes it only *correlated*. That weakens the
> agreement without removing it. **Partial independence gives partial
> detection.** So "we used a different prompt for the evaluation set" is a real
> improvement, but not a solution.

## 7. Internal Mechanics

```mermaid {#fig:synth-loop caption="The synthetic-data loop, with the two failure points marked. The recursion (left) degrades only when the sample per round is small. The filter (centre) contracts the support deterministically at any sample size (eq:filter-contraction), and the self-evaluation (right) cannot detect the result because it is drawn through the same generator (eq:self-eval-agreement). Grounding (bottom) is the only arrow carrying information the generator does not already have."}
flowchart LR
    GEN["generator<br/>(the model)"] --> SAMP["sample n<br/>examples"]
    SAMP --> FILT{{"quality filter<br/>DANGER: removes<br/>rare, not wrong"}}
    FILT --> TRAIN["train next<br/>generation"]
    TRAIN --> GEN
    SAMP --> EVAL["held-out<br/>synthetic eval"]
    EVAL -->|"shares the<br/>misconception"| CERT["certifies<br/>the error"]
    REAL[("real source<br/>material")] -->|"grounding:<br/>the only<br/>external term"| SAMP
    REAL --> ORACLE["external oracle<br/>(execution, lookup,<br/>small human set)"]
    ORACLE --> CERT
```

### 7.1 Filter for correctness, not for typicality

This is the distinction that makes the difference:

| Filter | Scores | Effect on the tail |
|---|---|---|
| model likelihood / perplexity | typicality | **deletes it** |
| LLM-as-judge, unanchored | typicality + quality | **deletes most of it** |
| reward model | typicality + preference | **deletes it, with extra steps** |
| execution / unit test | correctness | neutral |
| lookup against the source document | correctness | neutral |
| schema or format validation | validity | neutral |

("Unanchored" means the judge has no reference answer or source to check against.
A *unit test* is a small automatic check that code does what it should.)

**Everything in the top half is scored by the generator's own distribution.
Everything in the bottom half is scored by something outside it.** Only the bottom
half can remove wrong examples without also removing rare ones.

### 7.2 Grounded generation, concretely

Generate **from** something, instead of from the model's *prior* (whatever it
tends to produce when given nothing specific). That something could be a source
document, a log line, a database row, a schema, a real support ticket, or a real
customer's configuration. Three things follow straight away:

1. The synthetic examples inherit **that material's** variety.
2. Each example has a **source you can check**, so filtering for correctness
   becomes possible.
3. Coverage becomes a question of **allocation** over the source material. That is
   {{ch:ft-datasets}}'s stratification, applied one level up.

**Self-instruction with no outside anchor is the set-up that collapses. It is also
the cheapest to build**, which is why it is common.

### 7.3 The validation protocol

1. **Sample thirty failures and read them.** {{eq:concentration-test}} shows this
   is enough to detect concentration.
2. **Group them by topic.** Errors all in one subtopic make a very different
   dataset from errors spread across thirty subtopics, even at the same accuracy.
3. **Check against an oracle that is not the generator**, however small.
4. **Never report a held-out synthetic score as a claim about quality.**
5. **Measure variety, not just accuracy.** Count distinct *n-grams* (short runs of
   n words in a row), distinct source documents, and distinct intents according to
   your taxonomy.

## 8. Implementation

```python {tier=A name=diversity-collapse}
"""Diversity collapse, measured -- and why quality filtering accelerates it.

cite:wang2023selfinstruct made instruction data a compute problem, and the
compute is real. The hazard is that a model generating its own training data
samples from its own distribution, so each generation inherits the previous
generation's modes and, crucially, its SAMPLING ERROR in the tail
(eq:collapse-recursion).

This listing runs the recursion. A true distribution has eight modes with
Zipf-like weights; a model is fitted, sampled, refitted on its own samples, and so
on. Three regimes are compared: plain resampling, resampling with a quality filter
that keeps the highest-likelihood samples, and resampling with a small share of
real data mixed back in.

The middle regime is the one worth the listing. Filtering for quality is the
standard remedy for synthetic-data noise, and it is applied to a distribution
whose problem is that the tail is disappearing.
"""
import numpy as np

rng = np.random.default_rng(173)

K = 8
MEANS = np.linspace(-9.0, 9.0, K)
SIG = 0.55
W_TRUE = np.array([0.30, 0.22, 0.16, 0.12, 0.08, 0.06, 0.04, 0.02])
N_GEN = 4000
GENERATIONS = 8


def sample_true(n):
    c = rng.choice(K, size=n, p=W_TRUE)
    return MEANS[c] + SIG * rng.normal(size=n)


def em_fit(x, k=K, iters=60):
    """Fit a k-component 1-D Gaussian mixture. Components that stop attracting
    mass are what 'losing a mode' looks like mechanically."""
    w = np.full(k, 1.0 / k)
    mu = np.quantile(x, np.linspace(0.05, 0.95, k))
    var = np.full(k, x.var() / k + 1e-3)
    for _ in range(iters):
        d = x[:, None] - mu[None, :]
        logp = (-0.5 * d ** 2 / var[None, :] - 0.5 * np.log(2 * np.pi * var)
                [None, :] + np.log(np.maximum(w, 1e-300))[None, :])
        m = logp.max(axis=1, keepdims=True)
        r = np.exp(logp - m); r /= r.sum(axis=1, keepdims=True)
        nk = r.sum(axis=0) + 1e-10
        w = nk / len(x)
        mu = (r * x[:, None]).sum(axis=0) / nk
        var = np.maximum((r * (x[:, None] - mu[None, :]) ** 2).sum(axis=0) / nk,
                         1e-3)
    return w, mu, var


def sample_model(model, n):
    w, mu, var = model
    c = rng.choice(len(w), size=n, p=w / w.sum())
    return mu[c] + np.sqrt(var[c]) * rng.normal(size=n)


def logpdf(model, x):
    w, mu, var = model
    d = x[:, None] - mu[None, :]
    lp = (-0.5 * d ** 2 / var[None, :] - 0.5 * np.log(2 * np.pi * var)[None, :]
          + np.log(np.maximum(w, 1e-300))[None, :])
    m = lp.max(axis=1, keepdims=True)
    return (m[:, 0] + np.log(np.exp(lp - m).sum(axis=1)))


def modes_alive(x, tol=2.0, floor=0.005):
    """A true mode counts as alive if at least `floor` of the sample lands
    within `tol` standard deviations of it."""
    hits = np.abs(x[:, None] - MEANS[None, :]) < tol * SIG
    return int((hits.mean(axis=0) >= floor).sum())


def tail_mass(x):
    """Share of samples belonging to the four RAREST true modes -- 20% of the
    true distribution, and the part that vanishes first."""
    near = np.abs(x[:, None] - MEANS[None, :]).argmin(axis=1)
    return float(np.isin(near, np.arange(K // 2, K)).mean())


def run(real_share=0.0, keep=1.0, n_gen=N_GEN):
    x = sample_true(n_gen)
    out = [(modes_alive(x), float(x.std()), tail_mass(x))]
    for _ in range(GENERATIONS):
        model = em_fit(x)
        n_syn = int(n_gen * (1 - real_share))
        draw = sample_model(model, int(n_syn / keep))
        if keep < 1.0:                       # keep the highest-likelihood share
            thr = np.quantile(logpdf(model, draw), 1 - keep)
            draw = draw[logpdf(model, draw) >= thr][:n_syn]
        x = draw if real_share == 0 else np.concatenate(
            [draw[:n_syn], sample_true(n_gen - n_syn)])
        out.append((modes_alive(x), float(x.std()), tail_mass(x)))
    return out


REGIMES = [
    ("pure synthetic, 4,000 per generation", dict()),
    ("pure synthetic, 60 per generation", dict(n_gen=60)),
    ("filtered for quality: keep top 70%", dict(keep=0.7)),
    ("filtered for quality: keep top 40%", dict(keep=0.4)),
    ("filtered top 70%, but 10% real data mixed in",
     dict(keep=0.7, real_share=0.10)),
    ("filtered top 70%, but 30% real data mixed in",
     dict(keep=0.7, real_share=0.30)),
]

print(f"True distribution: {K} modes, weights {W_TRUE.min():.0%} to "
      f"{W_TRUE.max():.0%}. {N_GEN:,} examples per generation.\n")

results = {}
for name, kw in REGIMES:
    r = run(**kw)
    results[name] = r
    print(f"{name}")
    print(f"  {'generation':>11}" + "".join(f"{g:>6}" for g in
                                            range(GENERATIONS + 1)))
    print(f"  {'modes alive':>11}" + "".join(f"{v[0]:>6}" for v in r))
    print(f"  {'std':>11}" + "".join(f"{v[1]:>6.2f}" for v in r))
    print(f"  {'tail mass':>11}" + "".join(f"{v[2]:>6.0%}" for v in r))
    print()

pure = results["pure synthetic, 4,000 per generation"]
small = results["pure synthetic, 60 per generation"]
f70 = results["filtered for quality: keep top 70%"]
f40 = results["filtered for quality: keep top 40%"]
mix = results["filtered top 70%, but 10% real data mixed in"]
mix30 = results["filtered top 70%, but 30% real data mixed in"]

print(f"""
The first block is not what the folklore predicts, and it is worth sitting with.
Eight generations of a model trained on nothing but its own output, and the
distribution is essentially intact: {pure[-1][0]} of {pure[0][0]} modes alive,
spread {pure[0][1]:.2f} to {pure[-1][1]:.2f}, tail mass {pure[0][2]:.0%} to
{pure[-1][2]:.0%}.

At {N_GEN:,} examples per generation the sampling error is small enough that each
refit recovers the distribution it was drawn from, so the recursion has nothing
to compound. Self-training is not intrinsically degenerative.

The second block shows the mechanism that IS intrinsic, at a sample size small
enough to see it. At 60 examples per generation the same procedure drifts down to
{small[-1][0]} modes, and note how NOISY that column is -- modes disappear and
come back, because at this sample size a rare mode's survival is close to a coin
flip each round (eq:collapse-recursion). This is real degradation, it is slow,
and it is a sample-size problem, which means it is the one you can buy your way
out of.

Now the blocks that collapse at {N_GEN:,} examples, where pure recursion did not.

Quality filtering is the standard hygiene for synthetic data, and the standard
implementation keeps the samples the model scores highest. At keep-70%, eight
generations leave {f70[-1][0]} mode alive with a spread of {f70[-1][1]:.2f}. At
keep-40%, {f40[-1][0]} mode and {f40[-1][1]:.2f}. The distribution has become a
point.

Look at how fast the tail goes: {f70[1][2]:.0%} after ONE generation in both
filtered regimes, while pure recursion still had {pure[-1][2]:.0%} of it after
eight.

The filter did not malfunction. It did exactly what it was asked, and what it was
asked was to delete the tail. A rare mode has low likelihood BECAUSE it is rare,
so a likelihood-based quality filter is a rareness filter wearing different
clothing (eq:quality-filters-rareness). Each pass concentrates mass on what the
model already does confidently, which is a precise description of the failure the
filter was installed to prevent.

That is the finding to carry out of this listing, and it inverts the usual
advice. In a synthetic-data pipeline the dangerous component is not the
recursion. It is the filter placed there to make the recursion safe.

The generalisation past this toy is direct. A reward model, an LLM-as-judge, a
perplexity threshold, a heuristic for well-formedness -- each scores typicality
alongside quality and cannot separate the two, because inside the model's own
distribution an unusual-but-correct example and an unusual-but-wrong one look
alike. Filtering synthetic data for quality reliably raises the average example
and reliably narrows the set, and only the first half is usually measured.

The last two blocks are the fix, and they are more interesting than a fix usually
is, because they show its limit.

Keep the identical keep-70% filter and hold back 10% of each generation as real
data: {mix[-1][0]} modes survive instead of {f70[-1][0]}, and the spread holds at
{mix[-1][1]:.2f} instead of {f70[-1][1]:.2f}. At 30% real, all {mix30[-1][0]}
modes survive. The real fraction is the only term in the recursion that does not
depend on the model's current beliefs, so it is the only term that can
reintroduce a mode the model has already lost (eq:grounding-is-the-fix).

But read the tail row before declaring victory. True tail mass is
{W_TRUE[K//2:].sum():.0%}. With 10% real it sits at {mix[-1][2]:.0%}; with 30%
real, {mix30[-1][2]:.0%}. Grounding restores the MODES and does not restore their
MASS, because the filter is still deleting the tail every round and the real data
is only refilling a fraction of it.

So the honest summary is a hierarchy rather than a fix. Grounding prevents
collapse; it does not make aggressive filtering safe. If you need the tail -- and
the previous chapter's coverage argument says you do -- the filter is the thing to
change, not the amount of real data used to compensate for it.

Which gives the rule for building these pipelines. Generate FROM something rather
than from the model's prior: a document, a log, a schema, a customer record, a
real ticket. The synthetic examples then inherit that material's diversity instead
of the model's. And filter for CORRECTNESS against that source rather than for
typicality under the generator, because those two are the same operation only when
the generator is already right about everything -- in which case there was nothing
to fix.""")
```

The first listing is about what the pipeline loses. The second is about what it
adds, and why an error rate cannot describe it.

```python {tier=A name=systematic-versus-random-error}
"""Not all wrong examples are equally wrong.

"Our synthetic data is 95% accurate" is the number every synthetic-data pipeline
reports, and on its own it means very little, because it does not say whether the
5% is scattered or concentrated.

Random errors are close to harmless: they pull in inconsistent directions and a
learner averages over them. Systematic errors are not, because they are LEARNABLE
-- a generator with a consistent misconception produces consistently wrong labels
in one region, and a model trained on them learns the misconception as if it were
the task (eq:systematic-noise-is-learnable).

Synthetic data produces the second kind by construction. This listing measures the
gap, and then measures whether you could detect it from inside the pipeline.
"""
import numpy as np

rng = np.random.default_rng(179)

D, NF = 12, 700
N_TRAIN, N_TEST = 6000, 6000

W_TRUE = rng.normal(size=D)
V_BAD = rng.normal(size=D)               # the direction the generator is wrong in
V_BAD /= np.linalg.norm(V_BAD)


def label(X):
    return (np.sin(1.5 * X @ W_TRUE / np.sqrt(D)) + 0.6 * X[:, 0] > 0).astype(int)


W_RF = rng.normal(size=(D, NF)) * 0.8
B_RF = rng.uniform(0, 2 * np.pi, NF)


def fit(X, y, lam=1e-3):
    P = np.cos(X @ W_RF + B_RF)
    return np.linalg.solve(P.T @ P + lam * len(X) * np.eye(NF),
                           P.T @ (2.0 * y - 1))


def pred(c, X):
    return (np.cos(X @ W_RF + B_RF) @ c > 0).astype(int)


def corrupt_random(X, y, rate):
    y = y.copy()
    idx = rng.permutation(len(y))[:int(rate * len(y))]
    y[idx] = 1 - y[idx]
    return y, np.zeros(len(y), bool)


def corrupt_systematic(X, y, rate):
    """The generator is confidently wrong in one contiguous region -- which is
    what a consistent misconception looks like in the data."""
    y = y.copy()
    s = X @ V_BAD
    idx = np.argsort(-s)[:int(rate * len(y))]
    y[idx] = 1 - y[idx]
    region = np.zeros(len(y), bool); region[idx] = True
    return y, region


X_tr = rng.normal(size=(N_TRAIN, D)); y_tr = label(X_tr)
X_te = rng.normal(size=(N_TEST, D));  y_te = label(X_te)
s_te = X_te @ V_BAD

print(f"{N_TRAIN:,} training examples, {N_TEST:,} clean test examples.\n")
print(f"{'wrong':>7}{'':>3}" + f"{'RANDOM errors':>28}" + f"{'SYSTEMATIC errors':>32}")
print(f"{'labels':>7}{'':>3}{'overall':>10}{'in bad':>9}{'self-':>9}"
      f"{'overall':>11}{'in bad':>10}{'self-':>11}")
print(f"{'':>7}{'':>3}{'':>10}{'region':>9}{'eval':>9}{'':>11}{'region':>10}"
      f"{'eval':>11}")
print("-" * 70)

rows = {}
clean_c = fit(X_tr, y_tr)
base = float((pred(clean_c, X_te) == y_te).mean())

for rate in (0.0, 0.05, 0.10, 0.20, 0.30):
    out = []
    for fn in (corrupt_random, corrupt_systematic):
        y_bad, _ = fn(X_tr, y_tr, rate)
        c = fit(X_tr, y_bad)
        p = pred(c, X_te)
        # The region the systematic generator is wrong about, on the test set.
        cut = np.quantile(s_te, 1 - rate) if rate > 0 else np.inf
        bad_region = s_te >= cut
        overall = float((p == y_te).mean())
        in_bad = float((p == y_te)[bad_region].mean()) if bad_region.any() \
            else float("nan")
        # Self-eval: score against labels the SAME generator would produce.
        y_self, _ = fn(X_te, y_te, rate)
        self_eval = float((p == y_self).mean())
        out.append((overall, in_bad, self_eval))
    rows[rate] = out
    r, sy = out
    def f(v, w):
        return f"{'--':>{w}}" if np.isnan(v) else f"{v:>{w}.3f}"
    print(f"{rate:>7.0%}{'':>3}{r[0]:>10.3f}{f(r[1], 9)}{r[2]:>9.3f}"
          f"{sy[0]:>11.3f}{f(sy[1], 10)}{sy[2]:>11.3f}")

r10, s10 = rows[0.10]
r20, s20 = rows[0.20]
r30, s30 = rows[0.30]
print(f"""
Read across the 10% row. The same fraction of the training labels is wrong in
both halves of the table. Scattered at random, clean-test accuracy is
{r10[0]:.3f}; concentrated in one region, it is {s10[0]:.3f}. And at 30% wrong
labels, random still holds {r30[0]:.3f} while systematic has fallen to
{s30[0]:.3f}.

A learner treats random label noise as noise: the flipped examples disagree with
each other and with the surrounding data, so they raise the loss floor without
moving the decision boundary much. Systematic errors are not noise. They are a
consistent signal about a region, indistinguishable from the truth by anything
inside the training set, and the model learns them because learning them is
exactly what it is for (eq:systematic-noise-is-learnable).

The bad-region column shows where the damage lands, and it is worse than the
overall numbers suggest. At 10% systematic corruption the model scores
{s10[1]:.3f} inside the affected region against {s10[0]:.3f} overall. At 20% it
scores {s20[1]:.3f} -- BELOW CHANCE. The model has not become uncertain about
that region; it has learned the generator's inverted rule and applies it
confidently. Random corruption at the same rate leaves the same region at
{r20[1]:.3f}, barely distinguishable from everywhere else.

This is why "our synthetic data is 95% accurate" is not a useful number. Ninety-
five per cent accurate with the 5% scattered is a mild tax. Ninety-five per cent
accurate with the 5% being every example of one subtopic your generator
misunderstands is a model that is confidently wrong about that subtopic, and the
aggregate accuracy figure is identical in both cases.

Now the self-eval column, which is why this survives review.

Suppose you hold out part of the synthetic data as a test set -- the obvious thing
to do, and what most pipelines do. That test set was produced by the same
generator, so it carries the same misconception, and it AGREES with the model
about the region where both are wrong. At 20% systematic corruption the model
scores {s20[2]:.3f} against generator-produced labels while scoring {s20[1]:.3f}
against the truth in the affected region -- and note the direction of travel:
between 10% and 30% corruption the self-eval score barely moves
({s10[2]:.3f} to {s30[2]:.3f}) while the truth in that region falls from
{s10[1]:.3f} to {s30[1]:.3f}. The held-out synthetic score reports a healthy
model throughout.

Contrast the random column, where self-eval FALLS steeply ({r10[2]:.3f} to
{r30[2]:.3f}). Random errors disagree with each other, so a synthetic test set
built from them punishes the model. Systematic errors agree, so a synthetic test
set built from them rewards it.

The evaluation cannot see the error because it shares it. This is the previous
chapter's eq:metric-inherits-bias in its sharpest form: there, the eval set
inherited the training set's SELECTION; here it inherits the generator's BELIEFS,
which is worse, because a selection bias leaves the missing data missing while a
shared misconception actively certifies the mistake.

Three practical consequences, and none of them is "measure accuracy more
carefully".

Report an error TAXONOMY, not an error rate. Sample the failures, cluster them,
and ask whether they concentrate. A hundred sampled errors that all concern the
same subtopic is a different dataset from a hundred that concern a hundred
subtopics, at identical accuracy.

Validate against something the generator did not produce. A small
human-labelled set, an execution check, a database lookup, a unit test -- any
external oracle breaks the agreement, and none of them needs to be large, because
you are detecting concentration rather than estimating a rate.

And ground the generation, per the previous listing. A generator writing from a
real source document can be checked against that document; a generator writing
from its prior can only be checked against itself.""")
```

## 9. Practical Example

**Recursion alone did not cause collapse.** Eight generations of self-training at
4,000 examples per round gave **8/8 modes alive, spread 4.88 → 4.75, tail 20% →
19%.** At 60 per round, it drifts down to **6 modes**, noisily. Modes vanish and
return, because {{eq:collapse-recursion}} makes survival close to a coin flip when
$nw \approx 1$ (when a mode expects about one sample per round). **Mechanism one is
a sample-size problem** ({{sec:6-mathematical-foundation}}: $P(\text{lost}) = 10^{-35}$
at $n=4000$ against $0.30$ at $n=60$).

**The quality filter collapsed it at once.** Same 4,000 examples, keeping the top
70%: **8 modes → 1, spread 4.90 → 0.06, tail gone after one generation.** Keeping
the top 40%, the spread is **0.01**. The whole distribution became a single point.

**The filter did what it was asked.** {{eq:quality-filters-rareness}} cuts off the
low-density region, and rare-but-valid examples live there.
{{eq:filter-contraction}} predicts the support shrinks to ~6% after eight rounds at
$\kappa=0.7$. The measured spread fell by a factor of 82. **This is a shrinking by
rule, not a random drift. That is why a bigger sample does not help.**

> **IMPORTANT:** The dangerous part is not the recursion. **It is the filter added
> to make the recursion safe.** Every practical filter (reward model, LLM judge,
> perplexity threshold) scores typicality alongside quality, and cannot separate the
> two.

**Grounding stops it, up to a point.** With the same keep-70% filter, 10% real
data keeps **6 modes**, and 30% real data keeps **all 8**
({{eq:grounding-is-the-fix}}). **But tail weight is 2% and 6%, against a true
20%.** Grounding brings back the *modes* but not their *weight*. **It is a ranking
of options, not a fix. If you need the tail, change the filter.**

**And the error rate is the wrong number.** With 20% wrong labels, the affected
region scores **0.776** under random corruption and **0.393** under systematic
corruption. That is **below chance**, because {{eq:systematic-noise-is-learnable}}
makes the best predictor on the corrupted data *inverted* there. At 30%: **0.691
against 0.328.**

**The self-eval column is why this gets past review.** Under systematic
corruption, self-eval moves **0.756 → 0.718** from 10% to 30% errors, while the
truth in the region falls **0.600 → 0.328**. Under random corruption, self-eval
falls **0.736 → 0.583**.

**Random errors disagree with each other, so a synthetic test set punishes the
model for them. Systematic errors agree, so the test set rewards the model for
repeating them** ({{eq:self-eval-agreement}}). The evaluation cannot see the error,
because it shares it.

## 10. Production Considerations

**Ground every generator in real source material.** It is the only term in
{{eq:grounding-is-the-fix}} that carries information the model does not already
have.

**Filter for correctness, never for typicality.** Use execution, lookup, or schema
checks. If your only filter is a judge or a likelihood score, expect
{{eq:filter-contraction}}.

**Measure variety every round**, not only at the end. Track distinct sources,
distinct intents, and tail weight against your taxonomy.

**Sample and read thirty failures.** {{eq:concentration-test}} shows that is
enough.

**Keep a small outside oracle**, however small. Detecting concentration needs far
less data than estimating a rate.

**Never treat a held-out synthetic score as a claim about quality.**

**Vary the evaluation channel** if you cannot avoid it entirely. Use a different
prompt, a different temperature, or a different model. Partial independence gives
partial detection.

**Report a breakdown of error types next to the error rate.**

## 11. Common Mistakes

**Reporting "95% accurate"** with nothing about whether the errors are bunched.

**Filtering by model likelihood or judge score**, and calling it quality control.

**Holding out synthetic data as the test set.**

**Generating from the prior** instead of from source material.

**Concluding that self-training is safe** from an experiment with a large
$n$, or **unsafe** from one with a small-$n$ set-up. Both mechanisms exist, and they
are different.

**Adding real data to make up for an aggressive filter**, instead of fixing the
filter.

**Measuring accuracy every round but never variety.**

**Assuming a stronger judge fixes it.** A stronger judge is just a sharper
typicality filter.

## 12. Failure Modes

**The model is confidently wrong about one subtopic.** Cause:
{{eq:systematic-noise-is-learnable}}. Fix: an outside oracle and a breakdown of
error types.

**Synthetic evaluation says everything is fine; production says otherwise.**
Cause: {{eq:self-eval-agreement}}.

**Outputs become more and more alike over successive rounds of data generation.**
Cause: {{eq:filter-contraction}}, not the recursion.

**Behaviour on the tail disappears while aggregate metrics improve.** Cause: the
filter, plus {{ch:ft-datasets}}'s split between macro and aggregate metrics.

**More synthetic data makes things worse.** Cause: every round applies the filter
again.

**A stronger judge makes variety worse.** Cause: it is better at spotting what is
unusual, and unusual is the wrong target to remove.

## 13. Alternatives

| Alternative | Trades | When |
|---|---|---|
| human annotation | cost, throughput | small, high-stakes sets |
| grounded synthetic | source-material coverage | the default here |
| ungrounded self-instruct | diversity | prototypes only |
| distillation from a stronger model ({{cite:hinton2015}}) | licence, ceiling | the teacher is genuinely better |
| execution-verified generation | applies only to checkable tasks | code, SQL, maths |
| quality filtering by judge | the tail | almost never as the only filter |
| augmentation of real data | novelty | when real data exists but is thin |

(*Distillation* trains a smaller "student" model to copy a stronger "teacher"
model's outputs. *Augmentation* makes new examples by changing real ones, for
example by rewording them.)

**The last row is used too little compared with full generation.** Rewording and
recombining *real* examples carries real variety over automatically. It cannot
invent a misconception. So its failures are strictly milder than generating from
the prior. It just produces less novelty, and novelty is often not what limits you.

## 14. Evaluation

**Report variety metrics next to accuracy.** Include distinct sources, distinct
intents, and tail weight.

**Report the breakdown of error types**, not just the rate.

**Name the oracle.** "Validated by GPT-4" and "validated by execution" are not
the same claim.

**Never report held-out synthetic accuracy** without saying it was scored against
the generator's own labels.

**Report the grounding ratio** $\rho$ and the filter's $\kappa$.
{{eq:grounding-is-the-fix}} and {{eq:filter-contraction}} say these two settings
decide the outcome.

**Evaluate on real data**, held out by group as {{ch:ft-datasets}} describes.

## 15. Advanced Concepts

**Filtering is selection, and carries every danger of selection.**
{{maturity:MATURE}} {{cite:gunasekar2023}} showed that aggressive quality filtering
can beat scale. That is true, and it is the strongest case for filtering. This
chapter's warning fits with it. Filtering *real* data chooses among genuine
examples. Filtering *generated* data chooses within the generator's own
distribution. {{eq:quality-filters-rareness}} only bites in the second case.

**Distillation is grounded generation with a better source.**
{{maturity:ESTABLISHED}} In {{cite:hinton2015}}, the teacher is an outside
distribution. So the student inherits the teacher's variety rather than its own.
The collapse argument applies when teacher and student become the same.
Self-distillation over many rounds is the ungrounded case with a respectable name.

**Execution as the ideal oracle.** {{maturity:MATURE}} For code, SQL and maths,
you can check correctness without a model, by running it. That removes
{{eq:self-eval-agreement}} entirely. **This is why synthetic data works best in
exactly the areas where it is least needed.** Whether the same approach carries over
to open-ended text is honestly unproven.

**A thousand examples, again.** {{maturity:MATURE}} {{cite:zhou2023lima}} suggests
that the *amount* of data synthetic generation provides is rarely what limits you.
**So generating 100,000 examples with a typicality filter trades away the thing
that matters (variety) for the thing that does not (volume).**

**Variety as a first-class training goal.**
{{maturity:RESEARCH FRONTIER}} Nothing in a standard pipeline aims for coverage.
Accuracy is measured every round. Variety is never measured. Making
{{eq:filter-contraction}}'s $\mu_T$ an explicit limit you must stay above would be
easy, and it is rarely done.

## 16. Connection to Previous Chapters

{{ch:ft-datasets}} is the direct parent. Its coverage argument says the tail
matters, and this chapter shows that the standard synthetic pipeline deletes exactly
the tail. {{eq:self-eval-agreement}} is {{eq:metric-inherits-bias}} made worse: it
moves from inherited *selection* to inherited *beliefs*. {{ch:ft-sft}} uses
whatever this pipeline produces, and cannot detect a systematic error in it.
{{ch:fm-instruction-tuning}}'s variety of templates is one special case of the
variety this chapter measures. {{ch:math-random-vars}} supplies the tools for
mixtures.
Looking forward: {{ch:ft-preference}} generates preference data and inherits every
danger here. It is even harder there, because preferences have no execution oracle.
{{part:25}} owns evaluation, and {{eq:self-eval-agreement}} is the reason its
infrastructure cannot rely on model scoring all the way down.

## 17. Exercises

1. Compute $P(\text{mode lost})$ from {{sec:6-mathematical-foundation}} for
   $w = 0.05$ at $n = 100, 500, 2000$.
2. Use {{eq:filter-contraction}} to predict the surviving support at
   $\kappa = 0.9$ after 20 rounds. Is a gentle filter safe if you apply it often?
3. In `diversity-collapse`, set `keep=0.9`. How many generations pass before the
   tail is gone? Does {{eq:filter-contraction}} predict it?
4. Change the same listing so the filter scores *correctness* (distance to the
   nearest true mode) instead of likelihood. What happens, and why?
5. Derive {{eq:systematic-noise-is-learnable}}. Explain why the region's accuracy
   goes below 0.5, rather than just down to 0.5.
6. In `systematic-versus-random-error`, make the corrupted region smaller but fully
   corrupted. How does the overall accuracy compare with how concentrated the
   damage is?
7. Design a validation protocol for a synthetic dataset in an area with **no**
   execution oracle. What is the least outside labelling you need? Why is it less
   than you would need to estimate a rate?
8. Take a synthetic dataset you have. Sample thirty errors, group them, and report
   whether they are bunched together.

## 18. Interview Questions

1. Does training a model on its own output always make it worse?
2. What are the two collapse mechanisms, and how do you tell which one you have?
3. Why is a quality filter more dangerous than the recursion?
4. Why can't you fix a reward-model filter by making it stronger?
5. What does grounding actually fix, and what does it not fix?
6. Your synthetic data is 95% accurate. What else do you need to know?
7. Why can a model score *below chance* on a region after training on data that was
   corrupted systematically?
8. Why does a held-out synthetic test set fail to detect systematic error?
9. Why does it detect random error?
10. How many failures do you need to read to detect concentration, and why so few?

## 19. Research Questions

1. {{eq:filter-contraction}} is a worst case. What is the real shrinking rate for
   real reward models on real generated data? How does it change with the judge's
   strength?
2. Can you build a filter that scores correctness without scoring typicality, in an
   area with no execution oracle?
3. {{eq:grounding-is-the-fix}} brings back the support but not the weight. What
   $\rho$ brings back the *tail distribution* itself? Does it depend on the filter's
   $\kappa$ in the way the fixed-point formula suggests?
4. {{eq:self-eval-agreement}} weakens when the evaluation is partly independent.
   How much independence do you actually gain by changing the prompt or the
   temperature?
5. Is there a test for systematic generator error that uses only the generated
   data? For example, could you look at the shape of its errors when you nudge the
   inputs?

## 20. Chapter Summary

**There are two collapse mechanisms, and the famous one is the smaller.** Pure
recursion at 4,000 examples per generation survived eight rounds intact (**8/8
modes, tail 20% → 19%**). At 60 it drifted down to 6, slowly and noisily. That is
{{eq:collapse-recursion}}, a **sample-size** problem: $P(\text{lost})$ is
$10^{-35}$ against $0.30$.

**The quality filter collapsed it at any sample size.** Keeping the top 70% took
**8 modes to 1 and spread 4.90 → 0.06, with the tail gone after one generation.**
{{eq:quality-filters-rareness}} cuts off the low-density region, and
{{eq:filter-contraction}} makes the shrinking happen by rule, every round. That is
why more data does not help. **A rare mode has low likelihood because it is rare.
Every practical filter scores typicality alongside quality and cannot separate
them.**

**Grounding stops it but does not undo it.** 10% real data keeps 6 modes, and 30%
keeps all 8 ({{eq:grounding-is-the-fix}}). **But tail weight is 2% and 6%, against
a true 20%.** You get the modes back, not their weight. **If you need the tail,
change the filter rather than trying to make up for it.**

**And an error rate cannot describe a synthetic dataset.** At 20% corruption, the
affected region scores **0.776** with random errors against **0.393** with
systematic ones. That is below chance, because
{{eq:systematic-noise-is-learnable}} makes the fitted predictor *inverted* there.
The headline accuracy is the same; the model is entirely different.

**The held-out synthetic score approves the mistake.** Self-eval moved **0.756 →
0.718** while the truth in the region fell **0.600 → 0.328**. Under random
corruption, self-eval fell **0.736 → 0.583** instead. {{eq:self-eval-agreement}}
sums it up: **random errors disagree and can be detected from the inside;
systematic errors agree and cannot.**

That gives the chapter's rules, and none of them is "evaluate more carefully":
**generate from real source material; filter for correctness, not typicality; keep
an outside oracle, however small; and report a breakdown of error types, not just
an error rate.** {{eq:concentration-test}} says reading thirty failures is enough to
detect concentration, **and no amount of evaluation scored by the generator ever
will be.**

## 21. Further Reading

Read {{cite:wang2023selfinstruct}} for the method that turned this into a compute
problem. Notice how much of its pipeline is filtering. That is the part this
chapter argues needs the most care.
Read {{cite:gunasekar2023}} for the strongest case that aggressive curation beats
scale. Read it with {{eq:quality-filters-rareness}} in mind: filtering *real* data
and filtering *generated* data are different operations with the same name.
Read {{cite:hinton2015}} for distillation. It is grounded generation when the
teacher is truly an outside model, and this chapter's failure case when it is not.
Read {{cite:zhou2023lima}} as the reason to doubt that the amount of data synthetic
generation supplies is what limits you.
Read {{cite:lee2022dedup}} for what duplicate data does. Its effects add to
everything in this chapter.
