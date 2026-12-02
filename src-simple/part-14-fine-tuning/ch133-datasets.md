---
id: ft-datasets
number: 133
part: XIV
tier: full
status: draft
requires: [ft-sft, ft-when, fm-instruction-tuning, mle-splits]
provides: [coverage-over-count, stratified-selection, skill-taxonomy,
           macro-versus-aggregate, group-aware-splitting, decontamination-overshoot,
           provenance-key]
citations: [zhou2023lima, lee2022dedup, gunasekar2023, wei2022flan, ouyang2022]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Explain why "we need more data" is usually the wrong diagnosis for a
  *heavy-tailed* task, and say what to do instead. A heavy-tailed task is one where
  a few kinds of request are very common and a long list of kinds are rare.
- Split a fixed budget of examples across skills, instead of in proportion to how
  often each skill naturally occurs. And say honestly what you give up by doing so.
- Recognise when an evaluation metric has picked up the same bias as the training
  data's selection, so that it cannot see the problem.
- Split a dataset by **provenance group** instead of at random. *Provenance* means
  where an example came from: which document, customer or template.
- Explain why removing test examples by a similarity threshold fails in **two
  directions at once**.

## 2. Why This Matters

{{ch:ft-sft}} covered how to train on a dataset. This chapter is about the dataset
itself being wrong. That is the more common failure, and the harder one to see.

Measurements make the case. They come from experiments, not from opinion.

**First, allocation beats collection.** *Allocation* means how you share out a
fixed budget of examples. {{sec:9-practical-example}} trains a real classifier on
forty skills. The skills follow a *Zipf* profile: the most common skill is far more
common than the second, and so on down a long tail of rare ones. With a budget of
1,000 examples, random selection scores **0.486**. *Stratified* selection, which
takes a fair share from each skill, scores **0.639**. Same budget, same pool, same
training code. That is **31% better from selection alone.** And **1,000
stratified examples beat 30,000 random ones** (0.639 against 0.630). Thirty times
the data, and it still loses.

**But it is a trade, and the honest version says so.** Now test on a set drawn the
way real production traffic arrives. The ranking **reverses**. Random scores
**0.729** at 1,000, where stratified scores 0.649. Stratification buys accuracy on
the tail (the rare requests) by giving up accuracy on the head (the common ones).
**Treating it as simply better is how curated datasets end up worse than the ones
they replaced.**

**Second, the metric can pick up the same bias.** Suppose you sample the training
data from production traffic, and the evaluation set too. Then the evaluation agrees
with the training selection about what matters. So it **cannot see what that
selection missed.**

**Third, and this is the chapter's sharpest result, a random split lies.** Take
data that comes in clusters, where 50% of examples have near-copies. A random split
reports **0.811**. A split that keeps each group together reports **0.768**.
Nothing about the model changed between those two numbers. Only the way you divided
the data did.

**And removing near-copies by a similarity threshold does not fix it.** It
*overshoots*. The error goes from **+0.031** before to **−0.031** after: from too
high to too low. Meanwhile **50% of the test set that is left is still leaked.**
Push the threshold harder and **92% of the test set is thrown away, while the leaked
share rises to 77%.**

{{maturity:ESTABLISHED}} Splitting by group, deduplication (removing duplicates).
{{maturity:MATURE}} Curating data instead of just collecting more.
{{maturity:EMERGING}} Treating the list of skills as something you design up front,
not an analysis you do afterwards.

## 3. Prerequisites

You need {{ch:ft-sft}} for what the training loop does with these examples, and
{{ch:ft-when}} for whether to fine-tune at all. You need
{{ch:fm-instruction-tuning}} for instruction formats and template variety; this
chapter assumes them rather than repeating them. And you need {{ch:mle-splits}}
for the tools for splitting data, which this chapter shows are usually used wrongly.

**This chapter is about *choosing and splitting* data.** Generating new data is
covered in {{ch:ft-synthetic}}. Preference data is covered in {{ch:ft-preference}}.

## 4. Intuitive Explanation

### "More data" is the wrong diagnosis for a heavy tail

Real tasks are heavy-tailed. A handful of request types make up most of the
traffic. A long tail of rare types holds most of the *variety*. If you sample more
from that mix, you get **more of what you already had**.

{{sec:9-practical-example}} makes this concrete. Random selection with a budget of
1,000 leaves the rarest skill with **3 examples**. At 30,000 it reaches **133**.
The tail grows at the tail's own rate, which is far slower than the budget. The head
was full long ago, and each extra head example adds nothing.

Think of filling a photo album of a city by taking random snaps in the street. You
get hundreds of pictures of the main square before you get one of the small museum.

**Stratified selection spends the budget where it matters.** At 1,000, the rarest
skill gets **25** examples instead of 3. *Macro accuracy* (the plain average of the
accuracy on each skill, so every skill counts equally) is **0.639** against
**0.486**.

> **This is what "curate rather than collect" means in practice.** It does not mean
> that quality is good in some general way. It means a fixed budget, shared out
> across skills, buys abilities that the same budget, shared by frequency, does not.

### The trade, stated honestly

Stratification is not free, and this chapter would be dishonest without saying so.
If you take fewer head examples on purpose, you lose some head accuracy. On a test
set with the natural mix of requests, random wins at **every** budget in the table:
0.729 against 0.649 at 1,000, and 0.798 against 0.760 at the top.

**Both rankings are correct.** They disagree because they answer different
questions. One asks: *how well do you serve a typical request?* The other asks: *how
well do you serve every kind of request?* **Your selection strategy is your answer
to that question, whether or not anyone chose it on purpose.**

### Why nobody notices

Here is the part that makes this hard to catch.

Suppose you sample training data from production traffic. And you sample the
evaluation set from production traffic too. Then **the evaluation set is dominated
by the same head as the training set.** The evaluation cannot see what the selection
missed, because it made the same selection.

So the model looks fine. It fails on exactly the requests that were rare in both
sets. And rare is not the same as unimportant.

**Report macro-averaged metrics next to aggregate ones.** (The *aggregate* metric
is the overall accuracy across all test examples, so common skills count more.)
Without the macro view, the tail is invisible by design.

### Random splits lie about clustered data

Now the second half. It is a different failure with a similar shape.

Fine-tuning data is rarely made of independent examples. It arrives in
**clusters**: the same question asked three ways; one template filled in once per
customer; a document and its summary; a support ticket and its resolution.

Split that pool at random, and members of the same cluster land on both sides. The
model has **seen the answer** in training. So the held-out score measures memory,
while claiming to measure *generalisation* (how well the model handles new cases).

{{sec:9-practical-example}} measures the gap. It is **+0.042** at a 50% duplication
rate. Compare a control with no clusters at all: **−0.005**, which is just noise.

**This is the most common way a fine-tuning result turns out to be fiction.** You
cannot see it from the inside. The loss curve looks healthy, the held-out score is
good, and the number is about something other than what it claims.

It is like a teacher who sets an exam using questions from the homework, slightly
reworded. The marks are high, but they do not tell you who understood the subject.

### Why the standard remedy fails in both directions

The usual response is to drop any test example that looks too similar to a
training example. This fails twice.

**It misses what leaks.** Leakage (also called *contamination*) is about a shared
*answer*, not about how close the inputs look. The same question asked from a
different angle, or a different document about the same fact, can be far apart in
input space. Yet they give away exactly the same thing. At a threshold that throws
away a third of the test set, **50% of the examples that remain are still leaked.**

**And it gets worse the harder you push.** Push the threshold until it discards
**92%**, and the leaked share **rises to 77%**. An aggressive distance filter tends
to remove surface copies (near-identical wording). It tends to *keep* semantic
copies (same meaning, different wording).

**Meanwhile the reported score overshoots the truth.** The error goes from
**+0.031** to **−0.031**. Removing test examples that are close to training
examples does not remove a *random* sample. It removes the ones the model finds
easy. So what is left is harder than average.

> **Two biases pull in opposite directions and partly cancel.** That is worse than
> either one alone. The cancelling is an accident, so the result lands nowhere in
> particular.

### The fix is upstream and it is cheap

Split by **group**. Use the provenance you had before the examples became vectors:
source document, customer, template, URL, ticket. Every example from one group goes
to the same side.

**That information is free when you collect the data, and mostly impossible to
recover later.** That is the whole practical lesson. The dataset decision that
matters most costs nothing, and it has to be made first.

## 5. Formal Explanation

### 5.1 Coverage under a heavy tail

Let the skill frequencies be $p_1 \ge \dots \ge p_K$, sorted from most to least
common, and let the budget be $N$. Random selection gives skill $k$ about
$N p_k$ examples. Suppose $m$ examples are needed to learn a skill. Then the budget
you need to cover every skill is

$$ N_{\text{cover}} = \frac{m}{p_K} $$ (eq:coverage-saturates)

In plain words: you have to keep sampling until even the rarest skill has enough.

For a Zipf profile, $p_k \propto k^{-s}$, and $p_K \approx K^{-s}/H$, so
$N_{\text{cover}} \propto m K^{s}$. (Here the exponent controls how steep the tail
is, and H is just a normalising constant.) **The budget must grow with how deep the
tail goes, while the useful information in the head is already used up.**

Stratified selection instead sets $n_k = \min(N/K, |{\rm pool}_k|)$: an equal
share for each skill, or everything the pool has if that is less. It reaches full
coverage at $N \approx mK$. That is **a factor $K^{s-1}$ smaller.**

### 5.2 Macro accuracy is bounded by the tail

$$ \mathcal{A}_{\text{macro}} = \frac{1}{K}\sum_k a_k, \qquad \mathcal{A}_{\text{agg}} = \sum_k p_k a_k $$ (eq:macro-versus-aggregate)

Here $a_k$ is the accuracy on skill k, and it rises as $n_k$, that skill's
number of examples, grows. Macro accuracy weights every skill equally. Aggregate accuracy weights
each skill by how common it is. Under random selection, $n_k \propto N p_k$, so

$$ \frac{\partial \mathcal{A}_{\text{macro}}}{\partial N} \propto \frac{1}{K}\sum_k p_k a_k'(n_k) $$

This sum is dominated by the terms with **small** $p_k$, where $a_k'$ is largest.
Those are the rare skills, which still have most to gain. But they are exactly the
ones that grow slowest. **{{eq:macro-versus-aggregate}} is why the two metrics rank
selection strategies in opposite directions.** It is also why reporting only the
second metric hides the problem.

### 5.3 The metric inherits the selection

If the evaluation set is drawn from the same distribution as the training pool,

$$ \mathbb{E}[\mathcal{A}_{\text{eval}}] = \sum_k p_k a_k = \mathcal{A}_{\text{agg}} $$ (eq:metric-inherits-bias)

So the evaluation *weights each skill by exactly the frequency that caused it to be
under-trained*. **{{eq:metric-inherits-bias}} is a blindness built into the set-up,
not a sampling error.** Adding more evaluation data does not fix it. A bigger
sample of the same mix has the same blind spot.

### 5.4 Leakage inflates

Let $\lambda$ be the fraction of test examples that share a cluster with some
training example. Let $a_{\text{mem}}$ be the accuracy on those. (It is near 1 for
a model big enough to memorise.) And let $a_{\text{gen}}$ be the true
generalisation accuracy. Then

$$ \mathcal{A}_{\text{random}} = \lambda\, a_{\text{mem}} + (1-\lambda)\, a_{\text{gen}}, \qquad \mathcal{A}_{\text{group}} = a_{\text{gen}} $$

$$ \text{inflation} = \lambda\,(a_{\text{mem}} - a_{\text{gen}}) $$ (eq:leakage-inflates)

**{{eq:leakage-inflates}} grows in a straight line with the duplication rate and
with the memorisation gap.** That is why it grows with model capacity. A larger
model memorises more. So the *same flaw in the dataset* produces a *bigger lie*.

### 5.5 Why distance thresholds miss

Decontamination keeps test example $i$ when $d(x_i, \mathcal{D}_{\text{train}}) >
\tau$, that is, when its input is far enough from every training input. That is a
statement about **inputs**. Contamination is a statement about **answers**:

$$ \text{leaked}(i) \iff \exists j \in \mathcal{D}_{\text{train}} : g(i) = g(j) $$

Read this as: example i is leaked if some training example comes from the same
group. The two ideas match only when being in the same cluster always means being
close in input space. And it does not:

$$ g(i) = g(j) \;\not\Rightarrow\; d(x_i, x_j) < \tau $$ (eq:distance-misses-semantics)

**No threshold fixes {{eq:distance-misses-semantics}}.** The thing being tested
(distance between inputs) is not the thing that matters (a shared answer).

### 5.6 And the filter is not neutral

The test examples that survive have all been chosen for being far from the
training data:

$$ \mathbb{E}\!\left[a \mid d > \tau\right] < \mathbb{E}[a] $$ (eq:decontamination-overshoot)

This holds because $d$ goes down as difficulty goes up: examples near the training
data tend to be easy. **So filtering pushes the score down while leakage pushes it
up.** Together, {{eq:decontamination-overshoot}} and {{eq:leakage-inflates}} give
you a number with **two errors of unknown relative size**.

### 5.7 The only clean estimator

$$ \text{split by } g, \quad \mathcal{D}_{\text{train}} \cap_g \mathcal{D}_{\text{test}} = \varnothing $$ (eq:group-split)

In plain words: no group appears on both sides of the split.
**{{eq:group-split}} is unbiased. It needs no threshold, no embedding, and no
judgement call.** It needs only that $g$ was recorded.

> **IMPORTANT:** $g$ must be the *provenance* key: where the example came from. It
> must not be a cluster id you compute from the data afterwards. Clustering after
> the fact brings back {{eq:distance-misses-semantics}}. It can only group what
> looks similar, and looking similar was never the problem.

## 6. Mathematical Foundation

### 6.1 The budget comparison, worked

Take $K = 40$, $s = 1.1$, $m = 50$. Then $H = \sum k^{-1.1} \approx 3.9$, so
$p_{40} \approx 40^{-1.1}/3.9 \approx 0.0044$. In words: the rarest skill makes up
less than half a percent of the pool. So

$$ N_{\text{cover}}^{\text{random}} = \frac{50}{0.0044} \approx 11{,}400, \qquad N_{\text{cover}}^{\text{strat}} = 50 \times 40 = 2{,}000 $$

The measurement agrees. Stratified selection reaches full coverage at 3,000.
Random reaches it somewhere between 10,000 and 30,000. That is a **factor of
roughly 5**, which is $K^{s-1} = 40^{0.1} \approx 1.45$ times the ratio of head to
tail frequency.

### 6.2 Why leakage grows with capacity

From {{eq:leakage-inflates}}, $\partial(\text{inflation})/\partial a_{\text{mem}}
= \lambda > 0$. So the more the model memorises, the bigger the inflation. A model
with more capacity has $a_{\text{mem}} \to 1$, while
$a_{\text{gen}}$ is limited by how hard the task is. So

$$ \lim_{\text{capacity} \to \infty} \text{inflation} = \lambda\,(1 - a_{\text{gen}}) $$ (eq:leakage-ceiling)

**{{eq:leakage-ceiling}} means the same dataset overstates a larger model by
more.** So a leaked benchmark makes every single result wrong, and on top of that it
makes scaling up look better than it really is.

### 6.3 The overshoot is not a bug in the threshold

Write the filtered estimate as

$$ \hat{a}(\tau) = \mathbb{E}\!\left[a \mid d > \tau\right] = \underbrace{\lambda(\tau) a_{\text{mem}} + (1 - \lambda(\tau)) a_{\text{gen}}(\tau)}_{\text{leak up}},\quad a_{\text{gen}}(\tau) \searrow \tau $$

Both terms move as $\tau$ rises. $\lambda(\tau)$ falls, which is good: less
leakage. But $a_{\text{gen}}(\tau)$ also falls, which is bad: only hard examples
remain. **There is no reason for $\hat{a}(\tau) = a_{\text{gen}}$ at any $\tau$.**
In the measurement, the estimate happens to cross the true value somewhere
between $\tau = 0$ and $\tau = 0.3$. That is a coincidence of this dataset. It is
not a setting you can calibrate to.

> **MATH NOTE:** This is why "we decontaminated at threshold $\tau$" does not prove
> a result is valid. It says that a procedure was run. It does not say the resulting
> number estimates anything. {{eq:group-split}} is the claim worth making.

## 7. Internal Mechanics

```mermaid {#fig:dataset-pipeline caption="The two decisions that determine whether a fine-tuning number means anything, both made before any training. Allocation decides what the model can do; the provenance key decides whether you can measure it. Both are free at collection time and expensive or impossible to add later."}
flowchart TB
    SRC["raw source<br/>(traffic, tickets, docs)"] --> KEY{{"record the<br/>PROVENANCE KEY"}}
    KEY --> TAX{{"write the<br/>SKILL TAXONOMY"}}
    TAX --> ALLOC["allocate budget<br/>across skills"]
    ALLOC -->|"stratified"| TRAIN["training set"]
    KEY --> SPLIT["split by group<br/>eq:group-split"]
    SPLIT --> TRAIN
    SPLIT --> TEST["held-out set"]
    TEST --> M1["aggregate metric<br/>(serves the head)"]
    TEST --> M2["macro metric<br/>(sees the tail)"]
    KEY -.->|"if skipped: no valid<br/>split is recoverable"| X["unknown bias"]
```

### 7.1 The order that matters

1. **Record provenance when you collect the data.** It is free now and impossible
   later.
2. **Write the skill taxonomy before you sample.** A *taxonomy* is a list of the
   kinds of request your task includes. You cannot stratify without knowing the
   strata (the groups you share the budget across). People skip this step not
   because it is hard, but because nobody writes the list down.
3. **Share the budget between head and tail on purpose.** That split *is* the
   product decision.
4. **Split by group.**
5. **Report macro and aggregate metrics**, always both.

### 7.2 Deduplication still has a job

Nothing above says deduplication is useless. {{cite:lee2022dedup}} showed that
duplicates inside the *training* data waste budget and make models worse. That is a
different problem from the one in this chapter, and it has a different fix:

| Problem | Where | Fix |
|---|---|---|
| duplicates inside training | train | dedup ({{cite:lee2022dedup}}) |
| duplicates across the split | train/test | group split |
| tail under-representation | selection | stratify |
| eval blind to the tail | metric | macro-average |

**Mixing up rows one and two is the error this chapter is about.** Removing
duplicates from the training set is worth doing. It does not make a random split
valid.

### 7.3 What a taxonomy costs

Usually about a day, and it is the most valuable day in the project. The taxonomy
does not need to be right. It needs to *exist*, so that allocation and
macro-averaging have something to work on. A taxonomy that is 70% correct still
brings the tail into view. No taxonomy brings nothing into view.

### 7.4 When curation cannot help

Stratification can only use what the pool contains. If a skill is truly
**absent**, no selection strategy can bring it back. The fix is to collect more
data, or, when collecting is not practical, to generate it, which is the subject
of {{ch:ft-synthetic}}.

**The count for the rarest skill tells you which case you are in.** It is the
first thing to check when a fine-tune performs badly. 3 examples means allocate
better. 0 means collect.

## 8. Implementation

```python {tier=A name=coverage-not-count}
"""Coverage, not count. And the metric that hides the difference.

"We need more data" is the default diagnosis for a fine-tune that underperforms,
and it is usually wrong, because real task distributions are heavy-tailed. Drawing
more examples from a Zipf distribution buys mostly more of what you already had
(eq:coverage-saturates).

This listing does not simulate that claim -- it trains a real classifier on real
sampled data and measures it. A pool of examples spans forty latent skills with a
Zipf frequency profile. Two selection strategies get the SAME budget: draw at
random, or stratify across skills. Then both are evaluated two ways, because the
choice of metric turns out to decide whether the problem is visible at all.
"""
import numpy as np

rng = np.random.default_rng(163)

D, K = 24, 40
POOL = 60000
CLASS_SPREAD, WITHIN = 3.0, 1.0

MU = rng.normal(size=(K, D))
MU = CLASS_SPREAD * MU / np.linalg.norm(MU, axis=1, keepdims=True)

freq = 1.0 / (1 + np.arange(K)) ** 1.1
freq = freq / freq.sum()


def draw(labels):
    return MU[labels] + WITHIN * rng.normal(size=(len(labels), D))


pool_y = rng.choice(K, size=POOL, p=freq)
pool_x = draw(pool_y)

# Two test sets, because they answer different questions.
nat_y = rng.choice(K, size=8000, p=freq)          # the natural distribution
nat_x = draw(nat_y)
bal_y = np.repeat(np.arange(K), 200)              # every skill weighted equally
bal_x = draw(bal_y)


def train(X, y, steps=400, lr=0.5):
    W = np.zeros((D, K))
    b = np.zeros(K)
    Y = np.eye(K)[y]
    for _ in range(steps):
        z = X @ W + b
        z -= z.max(axis=1, keepdims=True)
        p = np.exp(z); p /= p.sum(axis=1, keepdims=True)
        g = (p - Y) / len(X)
        W -= lr * (X.T @ g + 1e-4 * W)
        b -= lr * g.sum(axis=0)
    return W, b


def acc(model, X, y):
    W, b = model
    return float(((X @ W + b).argmax(axis=1) == y).mean())


def select_random(n):
    idx = rng.permutation(POOL)[:n]
    return pool_x[idx], pool_y[idx]


def select_stratified(n):
    """Take an equal share of every skill -- capped by what the pool contains,
    which is the honest constraint. You cannot stratify what you do not have."""
    per = max(1, n // K)
    keep = []
    for k in range(K):
        have = np.flatnonzero(pool_y == k)
        keep.append(rng.permutation(have)[:per])
    idx = np.concatenate(keep)
    return pool_x[idx], pool_y[idx]


def counts(y, m=50):
    """Coverage at a threshold that reflects what a skill needs to be learned,
    and the count for the rarest skill -- which is what bounds macro accuracy."""
    c = np.bincount(y, minlength=K)
    return float((c >= m).mean()), int(c.min())


print(f"Pool of {POOL:,} examples over {K} skills, Zipf-distributed. The most "
      f"common\nskill is {freq[0]/freq[-1]:.0f}x more frequent than the rarest.\n")
print(f"{'budget':>8}{'selection':>13}{'skills':>10}{'rarest':>7}"
      f"{'accuracy on':>14}{'accuracy on':>14}")
print(f"{'':>8}{'':>13}{'>= 50 ex':>10}{'ex':>7}{'natural dist':>14}"
      f"{'every skill':>14}")
print("-" * 65)

results = {}
for n in (500, 1000, 3000, 10000, 30000):
    for name, sel in (("random", select_random), ("stratified",
                                                  select_stratified)):
        X, y = sel(n)
        m = train(X, y)
        cov, rare = counts(y)
        r = (cov, acc(m, nat_x, nat_y), acc(m, bal_x, bal_y), len(y), rare)
        results[(n, name)] = r
        print(f"{len(y):>8,}{name:>13}{cov:>10.0%}{rare:>7,}"
              f"{r[1]:>14.3f}{r[2]:>14.3f}")
    print()

s1k = results[(1000, "stratified")]
r1k = results[(1000, "random")]
r30k = results[(30000, "random")]
print(f"""
Start with the two rows at a budget of 1,000, which is a controlled comparison:
same number of examples, same pool, same training code, different selection.
Random scores {r1k[2]:.3f} on the metric that weights every skill equally.
Stratified scores {s1k[2]:.3f} -- {s1k[2]/r1k[2]-1:.0%} better from selection
alone, with no additional data collected.

Then the comparison that makes the point about budgets. Stratified at
{s1k[3]:,} examples scores {s1k[2]:.3f}; random at {r30k[3]:,} examples scores
{r30k[2]:.3f}. Thirty times the data, and it still loses. That is what "curate
rather than collect" means concretely, and it is an argument about allocation
rather than about quality as a virtue.

The rarest-skill column is the mechanism. Random sampling from a heavy-tailed
distribution grows every skill's count in proportion to its frequency, so the
rarest skill has {r1k[4]} examples at a budget of 1,000 and {r30k[4]} at 30,000.
Macro accuracy is bounded by the worst-covered skills, so it improves at the rate
the TAIL grows, and the tail grows far
more slowly than the budget (eq:coverage-saturates). The head, meanwhile, is
already saturated and each additional head example buys nothing.

Now the column that makes this hard to see in practice, and the honest cost of
stratification.

On the NATURAL distribution -- a test set drawn the same way production traffic
arrives -- the ranking REVERSES. Random at 1,000 scores {r1k[1]:.3f} against
stratified's {s1k[1]:.3f}, and random at 30,000 reaches {r30k[1]:.3f}. Random
selection wins that metric at every budget in the table.

Both rankings are correct, and they disagree because the metrics ask different
questions. Stratification deliberately under-samples the head, so it gives up
accuracy on common requests to buy accuracy on rare ones. This is a TRADE, not a
free improvement, and treating it as strictly better is how curated datasets end
up worse than the ones they replaced.

What is not a trade is the visibility problem. If you sample training data from
production traffic and sample your eval set from production traffic, the eval
inherits the training selection's bias and cannot see what that selection missed
(eq:metric-inherits-bias). The model looks fine, and it fails on exactly the
requests that were rare in both -- which are frequently the requests that matter
most, since rare and unimportant are not the same property.

So three things follow for building a fine-tuning dataset. Report macro-averaged
metrics alongside aggregate ones, because the aggregate cannot see the tail.
Decide the skill taxonomy BEFORE sampling, since stratification requires knowing
what the strata are, and the reason this is skipped is not difficulty but that
nobody writes the taxonomy down. And choose the head/tail balance deliberately,
because the selection strategy IS that choice whether or not it was made
consciously.

One honest limit on this experiment. Stratification is capped here by what the
pool contains, so it works because the rare skills are present but under-sampled.
If a skill is genuinely absent, no selection strategy recovers it and the fix is
collection rather than curation. The rarest-skill column is how you tell those
two cases apart, and it is the first thing to check on a fine-tune that
underperforms.""")
```

Allocation decides what the model learns. The second listing is about whether you
can measure it honestly.

```python {tier=A name=contamination-and-splits}
"""Contamination: why a random split lies, and why deduplication does not fix it.

Fine-tuning data is rarely a set of independent examples. It arrives in clusters
-- the same question asked three ways, a template instantiated per customer, a
document and its summary. Split that pool at random and members of one cluster
land on both sides, so the held-out score measures memorisation and reports it as
generalisation (eq:leakage-inflates).

The standard response is deduplication against a similarity threshold. This
listing measures how much of the problem that removes, and finds two failures at
once: what the threshold catches is not what leaks, and what it discards is not a
random sample of the test set.
"""
import numpy as np

rng = np.random.default_rng(167)

D, NF = 8, 400             # input dim, random-feature width (enough to memorise)
N_CLUST = 1500
REPS, REPS2 = 20, 8


def make_pool(dup_rate, far_share=0.5):
    """Clusters share an ANSWER. Some members are surface-similar to each other
    (a paraphrase), some are surface-DIFFERENT but still share the answer (the
    same question posed from another angle). Both are contamination."""
    centres = rng.normal(size=(N_CLUST, D))
    w = rng.normal(size=D)
    y_c = (np.sin(1.2 * centres @ w / np.sqrt(D)) + 0.5 * centres[:, 0]
           > 0).astype(int)

    xs, ys, gs = [], [], []
    for g in range(N_CLUST):
        n_extra = rng.integers(1, 4) if rng.random() < dup_rate else 0
        for j in range(1 + n_extra):
            eps = 0.05 if (j == 0 or rng.random() > far_share) else 0.9
            xs.append(centres[g] + eps * rng.normal(size=D))
            ys.append(y_c[g]); gs.append(g)
    return np.array(xs), np.array(ys), np.array(gs)


W_RF = rng.normal(size=(D, NF)) * 0.9
B_RF = rng.uniform(0, 2 * np.pi, NF)


def feat(X):
    return np.cos(X @ W_RF + B_RF)


def fit_predict(Xtr, ytr, Xte, lam=3e-5):
    """Low ridge: the model CAN memorise, which is the point."""
    P = feat(Xtr)
    A = P.T @ P + lam * len(Xtr) * np.eye(NF)
    c = np.linalg.solve(A, P.T @ (2.0 * ytr - 1))
    return (feat(Xte) @ c > 0).astype(int)


def split_random(n, frac=0.3):
    idx = rng.permutation(n)
    k = int(frac * n)
    return idx[k:], idx[:k]


def split_group(g, frac=0.3):
    groups = np.unique(g)
    gp = rng.permutation(groups)
    held = set(gp[:int(frac * len(groups))].tolist())
    mask = np.array([x in held for x in g])
    return np.flatnonzero(~mask), np.flatnonzero(mask)


print("A pool of clustered examples: members of a cluster share the answer.\n")
print(f"{'duplication':>12}{'random split':>15}{'group split':>14}"
      f"{'inflation':>12}")
print(f"{'rate':>12}{'reports':>15}{'reports':>14}{'':>12}")
print("-" * 53)

table = {}
for dr in (0.0, 0.1, 0.25, 0.5, 0.9):
    ar, ag = [], []
    for _ in range(REPS):
        X, y, g = make_pool(dr)
        tr, te = split_random(len(y))
        ar.append((fit_predict(X[tr], y[tr], X[te]) == y[te]).mean())
        tr, te = split_group(g)
        ag.append((fit_predict(X[tr], y[tr], X[te]) == y[te]).mean())
    a_rand, a_grp = float(np.mean(ar)), float(np.mean(ag))
    table[dr] = (a_rand, a_grp)
    print(f"{dr:>12.0%}{a_rand:>15.3f}{a_grp:>14.3f}{a_rand - a_grp:>+12.3f}")

print("\n\nDoes decontamination by distance threshold recover the truth?\n")
truth = table[0.5][1]
print(f"{'threshold':>10}{'% of test':>12}{'reports':>10}{'error vs':>13}"
      f"{'share of kept':>15}")
print(f"{'':>10}{'discarded':>12}{'':>10}{'group split':>13}"
      f"{'still leaked':>15}")
print("-" * 60)

TAUS = (0.0, 0.3, 0.6, 1.0, 2.0)
agg = {t: [[], [], []] for t in TAUS}
for _ in range(REPS2):
    X, y, g = make_pool(0.5)
    tr, te = split_random(len(y))
    d2 = ((X[te] ** 2).sum(1)[:, None] + (X[tr] ** 2).sum(1)[None, :]
          - 2.0 * X[te] @ X[tr].T)
    d = np.sqrt(np.maximum(d2.min(axis=1), 0.0))
    leaked = np.isin(g[te], g[tr])          # ground truth: shares a cluster
    for tau in TAUS:
        keep = d > tau
        if keep.sum() < 40:
            continue
        a = (fit_predict(X[tr], y[tr], X[te][keep]) == y[te][keep]).mean()
        agg[tau][0].append(1 - keep.mean())
        agg[tau][1].append(a)
        agg[tau][2].append(leaked[keep].mean())

rows = {}
for tau in TAUS:
    rm, ac, rs = (float(np.mean(v)) for v in agg[tau])
    rows[tau] = (rm, ac, rs)
    print(f"{tau:>10.1f}{rm:>12.1%}{ac:>10.3f}{ac - truth:>+13.3f}{rs:>15.1%}")

t0, t3, t20 = rows[0.0], rows[0.3], rows[2.0]
print(f"""
The first table is the size of the problem, and its top row is the control: with
no duplication the two splits agree to {abs(table[0.0][0]-table[0.0][1]):.3f}, as
they must, because with singleton clusters the two procedures are the same
procedure.

Add clustering and they separate, monotonically. At a 50% duplication rate the
random split reports {table[0.5][0]:.3f} where the group split reports
{table[0.5][1]:.3f}, an inflation of {table[0.5][0]-table[0.5][1]:+.3f}; at 90% it
is {table[0.9][0]-table[0.9][1]:+.3f}.

Nothing about the model changed between those two numbers. The same features, the
same training procedure, the same pool -- a different assignment of clusters to
sides. The random split measures how well the model recalls answers it was shown
and reports it as how well the model answers new questions
(eq:leakage-inflates).

This is the most common way a fine-tuning result turns out to be fictional, and
it is invisible from the inside: the loss curve looks healthy, the held-out score
looks good, and the number is simply about something other than what it claims.

The second table is the part that decides what to do about it, and it fails in
two directions at once.

Read the last column first. At a threshold of 0.3, {t3[0]:.0%} of the test set has
been discarded and {t3[2]:.0%} of what remains STILL shares a cluster with a
training example. The threshold removed the surface-similar duplicates and left
the rest, because half of each cluster's members were built to be surface-
DIFFERENT while sharing the answer -- the same question from another angle, a
different document about the same fact. Those are contamination by every meaning
that matters, and they sit far away in input space, so no threshold on surface
distance will find them (eq:distance-misses-semantics).

The bottom row settles it. Push the threshold to 2.0 and {t20[0]:.0%} of the test
set is thrown away -- and the leaked share of what remains goes UP, to
{t20[2]:.0%}. That is not a plateau, it is the wrong direction. An aggressive
distance filter preferentially removes the surface-similar contamination and
preferentially KEEPS the semantic contamination, so the harder you scrub, the
more concentrated in real leakage the surviving test set becomes.

Now read the error column, which is the failure people do not anticipate.
Decontamination does not converge on the truth from above; it swings PAST it.
Undecontaminated, the split over-reports by {t0[1]-truth:+.3f}. After thresholding
it reports {t3[1]-truth:+.3f} against the group split, while half the remaining
test set is still leaked.

Both effects are present at once and they partly cancel, which is worse than
either alone, because the cancellation is accidental. Removing test examples that
are near training examples does not remove a random sample of the test set: it
removes the ones the model finds easy, so what survives is harder than the task
is. The number you get is a leaked score on an unrepresentative subset, and there
is no reason for it to land anywhere in particular.

So the fix is not a better threshold. It is to split by GROUP, using the
provenance you had before the examples became vectors: the document they came
from, the customer, the template, the source URL, the ticket. That information is
free at collection time and largely unrecoverable afterwards, which is the whole
practical lesson of this chapter.

Write down the group key when you build the dataset. If you did not, the honest
options are to reconstruct provenance or to report that your held-out numbers
carry an unknown bias -- and the second is far more common than the literature
would suggest.""")
```

## 9. Practical Example

**Allocation beats collection.** The pool holds 60,000 examples over 40 skills
that follow a Zipf profile. The most common skill is **58×** as common as the
rarest. With a budget of 1,000, random selection scores **0.486** macro and
stratified scores **0.639**. That is **31% better from selection alone**, with the
same budget, the same pool, and the same code.

**And 1,000 stratified examples beat 30,000 random ones: 0.639 against 0.630.**
Thirty times the data, and it loses.

**The cause is the rarest-skill count**, not some vague idea of quality. Random
selection leaves the rarest skill with **3** examples at 1,000 and **133** at
30,000. Stratified selection gives it **25** at 1,000. Macro accuracy is held back
by the worst-covered skills. So it improves only at the tail's rate, as
{{eq:coverage-saturates}} says, while the head was full long ago.

**But this is a trade, not a free win.** On the test set with the natural mix,
random wins at every budget: **0.729 against 0.649** at 1,000, and **0.798 against
0.760** at the top. Stratification gives up head accuracy to buy tail accuracy.
{{eq:macro-versus-aggregate}} is why both rankings are correct.

> **IMPORTANT:** {{eq:metric-inherits-bias}} is the part that hides this. Sample
> training data from traffic, sample the evaluation from traffic, and the evaluation
> weights each skill by exactly the frequency that under-trained it. **More
> evaluation data does not fix a blindness built into the set-up.**

**A random split lies about clustered data.** First the control: at 0% duplication
the two splits agree to within **0.005**, as they should. At 50%, random reports
**0.811** and group reports **0.768**: an inflation of **+0.042**. At 90%, it is
**+0.041**.

**Nothing about the model changed** between those numbers. Same features, same
training, same pool. Only the assignment of clusters to the two sides changed. That
is {{eq:leakage-inflates}}.

**Threshold decontamination fails in both directions.** At $\tau = 0.3$, **33.9%**
of the test set is thrown away, and **50.1%** of what is left still shares a
cluster with a training example. At $\tau = 2.0$, **92.2%** is thrown away and the
leaked share **rises to 77.0%**. That is the wrong direction. An aggressive distance
filter tends to remove *surface* copies and keep *semantic* ones
({{eq:distance-misses-semantics}}).

**Meanwhile the reported score overshoots.** The error is **+0.031** before
filtering and **−0.031** after ({{eq:decontamination-overshoot}}). **Two biases in
opposite directions partly cancel by accident.** That is worse than either alone,
because the result lands nowhere in particular and still looks precise.

**{{eq:group-split}} is the only clean estimator here.** It needs nothing but a
provenance key. That key was free to record, and it cannot be rebuilt afterwards.

## 10. Production Considerations

**Record the provenance key when you collect.** That means the document, customer,
template, URL or ticket. This is the cheapest high-value decision in the chapter.

**Write the skill taxonomy before sampling.** It does not need to be right. It
needs to exist.

**Report macro and aggregate metrics together, always.** One of them cannot see
the tail. The other cannot see the typical case.

**Split by group.** Do not split at random, and do not build groups by clustering
after the fact.

**Treat the head/tail split as a decision**, made with whoever owns the product in
the room. It is not a data-engineering detail.

**Check the rarest-skill count** before you conclude that you need more data.

**Do not report "decontaminated at threshold τ" as proof of validity.** It only says
a procedure ran.

**Remove duplicates from the training set anyway** ({{cite:lee2022dedup}}). It is
a different problem, and still worth doing.

## 11. Common Mistakes

**Deciding "we need more data"** without checking the rarest-skill count.

**Evaluating on a sample from the same mix the training data came from**, and then
concluding the model is fine.

**Reporting only aggregate accuracy.**

**Splitting at random** when the data is clustered.

**Building groups by clustering after the fact.** That brings back
{{eq:distance-misses-semantics}}.

**Believing that decontamination gets closer to the truth the harder you push.**

**Treating stratification as simply better** instead of as a trade.

**Skipping the taxonomy because it feels unscientific.** Then you have no axis on
which to share out the budget or report results.

## 12. Failure Modes

**Great offline scores, but poor behaviour in production on rare requests.** Cause:
{{eq:metric-inherits-bias}}. Fix: macro metrics and a taxonomy.

**A held-out score that falls apart on genuinely new data.** Cause:
{{eq:leakage-inflates}}. Fix: {{eq:group-split}}.

**A curated dataset that made the product worse.** Cause: stratification gave up
head accuracy that mattered. Fix: share the budget on purpose, and measure both
metrics.

**Scores that fall after "cleaning" the evaluation set.** Cause:
{{eq:decontamination-overshoot}}. It is not a real drop in quality.

**A larger model shows a bigger benchmark gain than it deserves.** Cause:
{{eq:leakage-ceiling}}.

**More data does not help at all.** Cause: the missing skills are absent, not just
under-sampled. Fix: collect or generate them ({{ch:ft-synthetic}}).

## 13. Alternatives

| Alternative | Trades | When |
|---|---|---|
| collect more, sample randomly | budget, tail coverage | the tail genuinely does not matter |
| stratified selection | head accuracy | every kind of request matters |
| importance weighting in the loss | optimisation stability | you cannot re-select |
| oversampling the tail | overfitting rare examples | very small tail counts |
| synthetic tail data ({{ch:ft-synthetic}}) | distribution fidelity | the skill is absent |
| group split | test-set size | always, if $g$ exists |
| threshold decontamination | unknown bias | only when $g$ is unrecoverable |

(*Importance weighting* keeps the data as it is but makes rare examples count more
in the loss. *Oversampling* shows the rare examples to the model several times.)

**The last row is a rescue job, not a method.** If nobody recorded provenance,
threshold decontamination is what you do, while reporting that the number carries a
bias of unknown size. That situation is far more common than published papers
suggest.

## 14. Evaluation

**Report macro and aggregate metrics, together with the taxonomy.** A macro number
means nothing if the reader does not know the strata.

**State the split policy clearly**, including the group key.

**Report the rarest-skill count** in the training set. It limits the macro score,
and no other number shows it.

**Report the duplication rate** if you know it. Report the difference between the
random and group splits if you can compute both.

**Never report a decontaminated score as if it were a group-split score.** They
estimate different things, and one of them estimates nothing in particular.

## 15. Advanced Concepts

**Leakage grows with capacity.** {{maturity:MATURE}} {{eq:leakage-ceiling}} means
the same flawed dataset flatters larger models more. So a contaminated benchmark
distorts conclusions about scaling, on top of distorting each single result.

**The taxonomy as a product document.** {{maturity:EMERGING}} The skill list is
the one document that makes three things possible at once: allocation,
macro-averaging, and finding gaps. People usually treat it as an output of
analysis. It is more useful as an input to design.

**Quality filtering is a form of selection.** {{maturity:MATURE}}
{{cite:gunasekar2023}} showed that strict quality filtering can beat sheer scale.
Keep this chapter's warning in mind. Filtering is a *selection* step, so it has
every property above. That includes removing the tail while looking like an
improvement. This is the central danger in {{ch:ft-synthetic}}.

**A thousand examples, revisited.** {{maturity:MATURE}}
People often read {{cite:zhou2023lima}}'s result as "you need very little data".
This chapter suggests a sharper reading: **you need very little data *per skill*,
and the number of skills is what you were never counting.**

**Provenance as an infrastructure decision.** {{maturity:EMERGING}}
{{eq:group-split}} needs a key that only the data-intake pipeline can supply.
{{part:20}}'s pipelines are where this is won or lost, long before anyone opens a
training script.

**And the deduplication result has a limit worth naming.**
{{maturity:EMERGING}} Removing exact and near-identical copies is measurable and
worth doing. But the duplicates that harm a fine-tune most are *semantic*. Fifty
examples that teach the same lesson in different words look varied to every metric
here. To the model they are one example. **Variety measured on the surface wording
overstates variety in what is actually taught.** That is how a dataset can pass
every check and still produce a model with only one behaviour.

## 16. Connection to Previous Chapters

{{ch:fm-instruction-tuning}} showed that quality matters more than quantity. This
chapter supplies the *mechanism*: coverage, not quality as a general virtue. It also
shows the trade that claim hides. {{ch:ft-sft}}'s training loop uses whatever the
selection produces, and cannot detect a bad selection. {{ch:mle-splits}}'s tools
are correct but often misused, which {{eq:group-split}} corrects.
{{ch:ft-when}}'s decision depends on a *reliable* measurement of the gap. So a
leaked evaluation spoils even the decision about whether to fine-tune at all.
Looking forward: {{ch:ft-synthetic}} generates what curation cannot find, and
inherits every danger here. {{ch:ft-preference}} needs the same care with
provenance for preference pairs. {{part:25}} owns the infrastructure for
evaluation.

## 17. Exercises

1. Compute $N_{\text{cover}}$ from {{eq:coverage-saturates}} for $K=100$,
   $s=1.2$, $m=30$. Compare it with the stratified budget.
2. Derive {{eq:leakage-inflates}}. Then compute the inflation at $\lambda = 0.3$,
   $a_{\text{mem}} = 0.98$, $a_{\text{gen}} = 0.70$.
3. In `coverage-not-count`, change the Zipf exponent to 0.7 and then to 1.5. How
   does the advantage of stratification change, and why?
4. Add a third strategy to the same listing: stratify by skill, but give each skill
   a share in proportion to $\sqrt{p_k}$. Where does it land on both metrics?
5. In `contamination-and-splits`, set `far_share=0.0` so that all duplicates look
   similar on the surface. Does threshold decontamination work now? What does that
   tell you about when it is safe?
6. Using {{eq:decontamination-overshoot}}, explain why a decontaminated score can be
   *below* the true generalisation score.
7. Your dataset has no provenance key. Describe two ways to rebuild one, and what
   each would miss.
8. Write a skill taxonomy for a task you work on. How many strata does it have?
   How many examples does the rarest one have in your current data?

## 18. Interview Questions

1. Your fine-tune performs badly. What do you check before asking for more data?
2. Why can 1,000 curated examples beat 30,000 random ones?
3. What does stratified selection cost you?
4. Why can an evaluation set drawn from production traffic fail to spot a tail
   problem?
5. What is the difference between removing duplicates from training data and
   splitting by group?
6. Why does a random split inflate scores on clustered data, and by how much?
7. Why does the inflation grow with model size?
8. Does decontamination by similarity threshold get closer to the true score as you
   push it?
9. What is a provenance key, and when must you record it?
10. When is curation the wrong answer?

## 19. Research Questions

1. {{eq:leakage-ceiling}} predicts that leakage flatters larger models more. How
   much of the reported scaling on public benchmarks comes from this effect?
2. Could a semantic contamination detector, one that groups by *answer* instead of
   by input distance, be made reliable enough to replace {{eq:group-split}} when
   provenance has been lost?
3. {{eq:decontamination-overshoot}} makes the filtered estimate biased in an unknown
   direction. Is there a correction, using the $d$-distribution, that gives back an
   unbiased estimate?
4. How should you share out the budget when skills differ in *value* as well as in
   frequency? {{eq:macro-versus-aggregate}} assumes every skill is equally valuable.
5. Does the coverage argument still hold for abilities that combine, where one
   skill's examples partly teach its neighbours?

## 20. Chapter Summary

**"More data" is the wrong diagnosis for a heavy tail.** With a budget of 1,000,
stratified selection scores **0.639** against random's **0.486**. That is 31% from
selection alone. And **1,000 stratified examples beat 30,000 random ones** (0.639 vs
0.630). The cause is the rarest-skill count (**3 → 25** at equal budget).
{{eq:coverage-saturates}} makes the cost of coverage grow with the depth of the
tail, while the head was full long ago.

**And it is a trade.** On a test set with the natural mix, the ranking reverses at
every budget (**0.729 vs 0.649** at 1,000). {{eq:macro-versus-aggregate}} says
both rankings are correct. **The selection strategy is a product decision about
whom to serve.** It gets made either on purpose or by default.

**{{eq:metric-inherits-bias}} is why nobody notices.** An evaluation set drawn
from the same traffic weights each skill by the frequency that under-trained it.
**More evaluation data cannot fix a blindness built into the set-up. Only
macro-averaging and a taxonomy can.**

**A random split lies about clustered data.** The control shows **−0.005** with no
duplication. With duplication it is **+0.042** at 50% and **+0.041** at 90%
({{eq:leakage-inflates}}). Nothing about the model changed. **And
{{eq:leakage-ceiling}} means the same flaw flatters bigger models more.**

**Threshold decontamination fails in both directions at once.** First, it misses
what leaks. **50.1%** of the remaining examples are still contaminated after a
third of the test set is thrown away. That **rises to 77.0%** when 92.2% is thrown
away, because distance filters remove surface copies and keep semantic ones
({{eq:distance-misses-semantics}}). Second, it **overshoots the truth**: **+0.031 →
−0.031** ({{eq:decontamination-overshoot}}), because what it removes is the easy
examples. **Two accidental biases that partly cancel are worse than one**, because
the result looks precise and means nothing.

**{{eq:group-split}} is the clean estimator, and it needs only a key that was free
to record.** That is the lesson worth carrying. **Two decisions determine whether a
fine-tune works and whether you can tell: the skill taxonomy and the provenance
key. Both cost nothing. Both must be made before any data is collected. Neither
can be added afterwards.**

## 21. Further Reading

Read {{cite:zhou2023lima}} for the small-data result. Read it as *little data per
skill*, not *little data*; that is the reading this chapter's coverage argument
supports.
Read {{cite:lee2022dedup}} for deduplication done properly. It is also the clearest
statement of the problem this chapter separates from leakage.
Read {{cite:gunasekar2023}} for quality filtering beating scale. Remember that
filtering is a selection step, open to every danger in
{{sec:5-formal-explanation}}.
Read {{cite:wei2022flan}} for task mixtures. That is the taxonomy idea applied at
pretraining scale, before anyone called it that.
Read {{cite:ouyang2022}} to see what a carefully built set of demonstrations looks
like. That includes the parts about choosing annotators, which retellings focused
on the model leave out.
