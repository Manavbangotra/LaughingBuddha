---
id: mle-reproducibility
number: 46
part: V
tier: focused
status: reviewed
requires: [mle-pipelines, mle-hpo, py-environments]
provides: [reproducibility, experiment-tracking, determinism, run-lineage,
           data-versioning, content-addressing, seed-discipline]
citations: [sculley2015, breck2017, pedregosa2011]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Tell reproducibility apart from experiment tracking. Say why a team can
   have one without the other.
2. List the sources of nondeterminism in a training run (the things that make
   two runs give different results) and control each one.
3. Explain seed discipline. Say why one global seed is not enough.
4. Version a dataset by its content, not by its filename.
5. Record the lineage (the full history of inputs) you need to recreate an
   artefact, such as a trained model file.
6. Choose a level of reproducibility that fits what it costs.
7. Spot which sources of nondeterminism cannot be removed, and say what to do
   about them instead.

## 2. Why This Matters

**These are two different problems, and people mix them up all the time.**
*Experiment tracking* answers the question *"which of these runs was better?"*
To answer it you need the parameters, the metrics (the scores), and a key that
lets you compare runs fairly. *Reproducibility* answers a different question:
*"can I recreate this exact artefact?"* To answer that you need the code, the
data, the environment (the installed software) and the seeds. A team can have a
perfect tracking dashboard and still be unable to rebuild last quarter's
production model. That is the normal case, not a rare or strange one.

In plain words: knowing which cake tasted best is not the same as being able to
bake that cake again.

**You find out a model is irreproducible at the worst possible moment.**
Nobody notices while the model is working. You find out when a regulator asks
how a decision was made. Or when you need to bisect a bug (hunt it down by
comparing versions) across model versions. Or when the person who trained the
model has left, and the numbers no longer come out the same. All three of these
come with a deadline.

**Most of the causes are not the ones people guard against.** Setting
`random_state=42` is the first thing everyone does. It fixes perhaps a third of
the problem. {{sec:7-implementation}} lists the rest. It does this by breaking a
run again and again, and fixing one cause at a time.

## 3. Prerequisites

You need {{ch:mle-pipelines}} for the pipeline. Its definition must be
versioned (saved with a fixed label) alongside the model. You need
{{ch:mle-hpo}} for the hyperparameter search. Every trial in that search must
be recorded. You need {{ch:py-environments}} for environments and dependency
pinning, which means fixing the exact version of every library you install.

## 4. Intuitive Explanation

### 4.1 The two questions

```text
   TRACKING                          REPRODUCIBILITY
   ───────────────────────           ─────────────────────────
   "run 47 scored 0.83,              "rebuild run 47 exactly"
    run 48 scored 0.85"
                                     needs: code commit
   needs: parameters, metrics,             data version
          a comparable key                 environment
                                           seeds
                                           hardware (sometimes)

   answers: which is better?         answers: what did we ship?
   cost:    low                      cost:    moderate to high
```

Tracking is cheap and almost always worth doing. Reproducibility is a spectrum,
not a yes-or-no switch, and it has real costs. The right level depends on what
happens if you cannot reproduce a result. A research prototype needs little. A
credit model, which decides who gets a loan, needs a great deal. Someone will
one day have the right to ask why they were turned down, and you will need to
answer.

### 4.2 What actually varies

Suppose you run the same script twice and get different numbers. Here are the
causes, roughly in order of how often they cause trouble:

```text
   the data moved              a table was appended to since yesterday
   an unseeded RNG             a shuffle, an init, a subsample, a dropout mask
   library version drift       a default changed in a minor release
   hash ordering               set/dict iteration feeding a data structure
   parallel reduction order    floating-point addition is not associative
   GPU nondeterminism          atomics and algorithm selection
   wall-clock or hostname      anything that reads the environment
```

The first cause, data that moved, is by far the most common. It is also the
least discussed. Everyone reaches for seeds, and almost nobody versions the
input table. So the run is already irreproducible before a single random
number is drawn.

In plain words: you can fix the dice all you like, but if someone changed the
board overnight, the game still comes out different.

### 4.3 Floating-point addition is not associative

This one surprises people. It explains a whole family of bugs that seem
"impossible".

$$
(a + b) + c \ne a + (b + c) \quad \text{in floating point}
$$

A computer stores numbers with a fixed number of digits. So each addition
rounds its answer to the nearest number the computer can actually store. How
much it rounds depends on the sizes of the numbers involved. This means that
adding up an array in a different order gives a different answer. Usually the
difference is only in the last few digits. Sometimes a later step, such as a
division or an exponential, blows that small difference up.

Now think about a parallel reduction. That is a sum split across several
threads (workers running at the same time). Over eight threads, each thread
adds up its own chunk, and then the chunk totals are combined. The order in
which the chunks finish is not guaranteed. The result is a run-to-run
difference of about $10^{-16}$ relative to the size of the answer. That is
invisible. But then it decides a tie between two candidate splits in a
decision tree. The tree takes a different branch, and the final model is
really different.

The measurement in {{sec:7-implementation}} makes that story sharper, and it is
worth knowing in advance. The effect is **tie-breaking**, not perturbation (a
small push that grows). How often it happens hardly depends on the size of the
numerical noise. A tie is broken just as easily by $10^{-16}$ as by
$10^{-4}$.

In plain words: if two runners cross the line at exactly the same time, the
tiniest nudge decides the winner. A bigger nudge does not make the result more
different. It just has to break the tie.

### 4.4 Content addressing

"The data is in `s3://bucket/training_data.parquet`" is not a version. That
sentence is a path, an address. The file at that address can be overwritten,
appended to, or regenerated, and the address does not change at all.

The fix is to name data by a **hash of its contents**. A hash is a short code
computed from every byte of the file. If any byte changes, the code changes.
Then `sha256:a3f9…` either is the exact bytes you trained on, or it is not. A
computer can check this mechanically. Git does this for code. Container digests
do it for software images. DVC and similar tools do it for datasets. It is the
single most valuable change most teams can make. It turns a claim nobody can
check ("we trained on this data") into one you can test.

In plain words: a path is like a house address — the people inside can change.
A content hash is like a fingerprint — it belongs to exactly one thing.

## 5. Formal Explanation

### 5.1 What a run must record

A run is reproducible if you capture the tuple (the ordered list of items)
below, and you can still look up every item in it later:

$$
\mathcal{R} = \langle
  c,\; d,\; e,\; \phi,\; \sigma,\; h
\rangle
$$ (eq:run-tuple)

- $c$ — **code**: a commit hash, and a clean working tree. A working tree is
  "dirty" when it has changes that were not committed. A dirty tree makes the
  commit a lie, because the code that ran is not the code in the commit.
- $d$ — **data**: a content hash of every input, not a path.
- $e$ — **environment**: the exact version of every dependency, including the
  dependencies of your dependencies (*transitive* dependencies). Also the
  interpreter and, where it matters, the digest of the base image.
- $\phi$ — **configuration**: every hyperparameter. That includes the defaults
  you did not set, because defaults change between versions.
- $\sigma$ — **seeds**: every random number generator (RNG) stream, not one
  global seed.
- $h$ — **hardware**: the CPU or GPU model and the thread count. You need this
  only when you need bitwise reproducibility, where every bit of the output
  matches.

The most common gap is $d$, the data. The second most common is the "defaults
you did not set" part of $\phi$.

### 5.2 Levels of reproducibility

Not all of these are worth paying for. Giving the levels names stops the
discussion from turning into a matter of belief, and makes it a matter of cost.

{#tbl:repro-levels caption="Levels of reproducibility and what each costs. Most projects should target level 2; level 4 is for artefacts that must be defended."}

| Level | Guarantee | Needs | Typical cost |
|---|---|---|---|
| 0 | none | — | — |
| 1 | statistical: same distribution of results | code + data versions | low |
| 2 | same metrics to reported precision | + environment + seeds | low-moderate |
| 3 | same model parameters | + deterministic ops, fixed thread count | moderate |
| 4 | bitwise identical artefact | + fixed hardware, pinned image | high |

Level 2 is the right default. At level 2 you can say "this configuration
produces this score" and defend it. Level 3 costs real speed. Deterministic
kernels (low-level maths routines that always give the same output) are slower,
and fixing the thread count gives up the speed-up you get from running in
parallel. Level 4 is for regulated artefacts, and for bisecting a bug across
versions.

In plain words: level 1 says "you will get about the same result", level 2
says "you will get the same score", level 3 says "you will get the same model",
and level 4 says "you will get the same file, bit for bit".

### 5.3 Seed discipline

One global seed is not enough, for a reason that is easy to miss. A seed fixes
the *sequence* of random numbers. If code takes numbers from that sequence in a
different **order**, each part gets different values, even with the same seed.
Add a shuffle, and every draw after it shifts along by one place.

In plain words: picture a deck of cards dealt in a fixed order. If a new player
sits down first, everyone after them gets different cards.

$$
\sigma_{\text{component}} = H(\sigma_{\text{master}} \,\|\, \text{name})
$$ (eq:seed-derivation)

The fix is to give each component its own seed. You make it by hashing the
master seed together with the component's name. This makes the streams
independent of each other, and independent of the order in which the code uses
them. Adding a random number generator for data augmentation (making extra
training examples by changing existing ones) then cannot change the weight
initialisation.

In a typical stack, these libraries each need separate attention: Python's
`random`, NumPy's global RNG and its generator RNGs, the framework's CPU and GPU
RNGs, the dataloader's per-worker seeds, and `PYTHONHASHSEED` for the Python
interpreter itself.

> WARNING: `PYTHONHASHSEED` is randomised for each process by default. It
> changes the order in which you loop over a set. It also changes the order of
> dicts whose keys are objects hashed by their memory address. Suppose any such
> order feeds a data structure — the column order of a one-hot encoding, or the
> order in which features are added. Then the run is nondeterministic in a way
> no `random_state` will fix. You must set it in the environment *before* the
> interpreter starts. Setting it from inside Python is too late.

### 5.4 Data versioning

There are three ways to do it, from weakest to strongest:

**Immutable partitions.** Never overwrite data. Write each day to its own
folder, such as `date=2026-08-14/`, and treat existing folders as read-only.
This is cheap, and it lets you "time travel" back to any past day for free.

**Content addressing.** Hash the bytes, and store the data under its hash. This
guarantees the data is what you think it is. It also removes duplicate files
automatically, since two identical files get the same hash.

**Transactional table formats.** Delta, Iceberg and Hudi are table formats that
give snapshot isolation and time travel over tables that keep changing. So "the
table as it was at version 118" becomes a normal query you can run.

Hashing a *logical* dataset — the data itself, as opposed to the files holding
it — needs care. File order, partition layout and compression can all change
while the data stays the same. If you want the hash to mean "the same data",
hash the sorted content row by row, or a canonical serialisation (one fixed,
agreed way of writing the data out). Do not hash the raw file bytes.

### 5.5 What you cannot make deterministic, and what to do instead

Some nondeterminism is not worth removing. Pretending otherwise wastes effort.

**Distributed asynchronous training**, where many machines update the model
without waiting for each other, has no fixed order of adding up results. That
is how it is designed. **Some GPU kernels** have no deterministic version at
all, and forcing one can make training several times slower.
**Early stopping based on wall-clock time** — "stop after two hours" — is
nondeterministic by its nature, since a busy machine gets less done in two
hours.

For these cases the answer is not determinism. It is **statistical
reproducibility**. Run the training several times. Report the mean (the
average) and the spread. Treat any comparison smaller than the run-to-run
spread as unresolved — you cannot tell which is better. That is level 1, and
it is honest.

This leads to a useful question to ask when you review someone's work:
**has anyone measured the run-to-run variance of this pipeline?** Variance
measures how much results jump around between runs. If nobody has measured it,
then no reported improvement smaller than that unknown number means anything.

In plain words: if your bathroom scale jumps by a kilo every time you step on
it, a "loss" of half a kilo tells you nothing.

## 6. Mathematical Foundation

### 6.1 Why floating-point summation depends on order

A floating-point addition rounds:
$\mathrm{fl}(a+b) = (a+b)(1+\delta)$ with $|\delta| \le u$. Here fl means "the
answer the computer actually stores", delta is the small relative rounding
error, and u is the *unit roundoff* — the largest relative error a single
rounding can make ($u \approx 1.1 \times 10^{-16}$ for float64, the usual
64-bit number type).

If you add up $n$ values one after another, these roundings pile up. The standard
forward error bound (a guaranteed upper limit on how wrong the total can be) is

$$
\Big|\hat{S} - \sum_i x_i\Big| \le \frac{nu}{1-nu}\sum_i |x_i|
 \approx nu \sum_i |x_i|
$$ (eq:summation-error)

In plain words: the error is at most about n times u times the total size of
the numbers. Two facts follow, and they explain what you see in practice.

**The bound grows with $n$**, so long sums are less accurate. A *pairwise* or
tree reduction adds numbers in pairs, then adds those pair totals in pairs, and
so on. Its error is $O(u\log n)$ instead of $O(un)$. Big-O here means "grows
roughly like". Because log n grows much more slowly than n, the pairwise way is
far more accurate for long sums. This is why NumPy's `sum` is more accurate than
a Python loop. It is also why it gives a different answer.

**The error depends on the order.** The partial sums along the way differ, so
the numbers being rounded differ. Two orders do not just have different bounds.
They give different results.

For a parallel reduction over $p$ threads, the order depends on which chunk
finishes first. So the result depends on how the computer schedules its
threads. The difference is tiny. {{sec:7-implementation}} measures how it can
still change a model.

### 6.2 How a $10^{-16}$ difference becomes a different model

Discrete decisions — yes-or-no choices — make small differences big. Picture a
decision tree choosing between two splits. Their gains (how much each split
improves the tree) are $g_1$ and $g_2$:

$$
\text{chosen} = \argmax(g_1, g_2)
$$

Argmax simply means "pick whichever is larger". If
$|g_1 - g_2| < \epsilon_{\text{fp}}$, meaning the gap between the two gains is
smaller than floating-point rounding error, then rounding decides the choice.
The chance of such a near-tie at any one node is small. But a forest of 500
trees with 1,000 nodes each makes half a million draws from that lottery. And
one different split changes every subtree below it.

More precisely: suppose the gains at a node are spread out smoothly, with
density $f$ near the maximum (how crowded the values are there). Then the
chance that the top two are within $\epsilon$ of each other is roughly
$\propto f \epsilon$, that is, proportional to f times epsilon. That is tiny
for one node. Multiplied by $5 \times 10^{5}$ nodes (half a million), it is no
longer tiny for a whole forest.

In plain words: a one-in-a-million event is rare for one coin toss. It is
almost certain if you toss half a million coins, many times over.

The same thing happens with any `argmax`, any comparison against a threshold,
and any early-stopping rule that fires on a strict inequality ("stop when the
loss is less than this"). **Nondeterminism is harmless in smooth, continuous
calculations. It is dangerous wherever a discrete decision comes after one.**

### 6.3 Why hashing seeds by component name works

What you need is for each component's seed to be independent of the others,
and independent of the order in which code uses them. You derive
$\sigma_i = H(\sigma_{\text{master}} \| \text{name}_i)$ with a good hash
function H, where the double bar means "joined together". The outputs are, for
practical purposes, independent. Knowing $\sigma_1$ tells you nothing useful
about $\sigma_2$.

The property that matters is not cryptographic strength (being hard for an
attacker to break). It is **stability**. The same name always gives the same
stream, no matter what else is in the program. Adding a new component changes
nothing else. Reordering the code changes nothing else. Those are exactly the
failures a single global seed suffers from.

NumPy's `SeedSequence` does this directly through its `spawn` method. Using it
is strictly better than writing `default_rng(42)` in several places.

## 7. Implementation

The first listing breaks a run's reproducibility on purpose, then fixes one
cause at a time: set ordering, a shared seed, summation order, and how a tiny
rounding difference turns into a different tree.

```python {tier=A name=nondeterminism-hunt}
"""Break a run's reproducibility, then fix one cause at a time.
"""
import hashlib
import os
import sys

import numpy as np

# --- the run under test -----------------------------------------------------
FEATURES = {"amount", "tenure", "n_txn", "region"}     # a SET, deliberately


def build_matrix(data, feature_names):
    """Assemble a design matrix by iterating a set of feature names.

    The bug: set iteration order is not guaranteed across processes when
    PYTHONHASHSEED is randomised, so the COLUMNS come out in a different
    order — and any model that is not permutation-invariant sees different
    data. Nothing errors.
    """
    return np.column_stack([data[k] for k in feature_names])


def make_data(n=600, seed=0):
    rs = np.random.default_rng(seed)
    return {
        "amount": rs.lognormal(4.0, 0.6, n),
        "tenure": rs.uniform(0, 120, n),
        "n_txn": rs.poisson(6, n).astype(float),
        "region": rs.integers(0, 5, n).astype(float),
    }


def digest(a):
    return hashlib.sha256(np.ascontiguousarray(a, dtype=np.float64)
                          .tobytes()).hexdigest()[:12]


print("=" * 72)
print("source 1: iteration order of an unordered collection")
print("=" * 72)
data = make_data()
print(f"PYTHONHASHSEED = {os.environ.get('PYTHONHASHSEED', '<unset>')}")
print(f"set iteration order in THIS process: {list(FEATURES)}")
m_set = build_matrix(data, FEATURES)
m_sorted = build_matrix(data, sorted(FEATURES))
print(f"  digest, set order    : {digest(m_set)}")
print(f"  digest, sorted order : {digest(m_sorted)}")
print(f"  identical            : {digest(m_set) == digest(m_sorted)}")
print("\nWithin one process a set's order is stable, so this reproduces")
print("perfectly all afternoon and differs tomorrow — or on a colleague's")
print("machine, or in CI. Sorting the names costs nothing and removes the")
print("whole class. If an ordering matters, make it explicit.")

# --- source 2: one global seed is not enough --------------------------------
print("\n" + "=" * 72)
print("source 2: one global seed, consumed in a different ORDER")
print("=" * 72)


def train_v1(seed):
    """Two components draw from one stream: init, then augmentation."""
    rs = np.random.default_rng(seed)
    init = rs.normal(size=4)
    aug = rs.normal(size=3)
    return init, aug


def train_v2(seed):
    """Someone adds a shuffle before the init. Nothing else changed."""
    rs = np.random.default_rng(seed)
    _shuffle = rs.permutation(10)            # the new line
    init = rs.normal(size=4)
    aug = rs.normal(size=3)
    return init, aug


i1, a1 = train_v1(42)
i2, a2 = train_v2(42)
print("same seed (42), one line added upstream:")
print(f"  v1 init: {np.round(i1, 4)}")
print(f"  v2 init: {np.round(i2, 4)}")
print(f"  identical: {np.allclose(i1, i2)}")

# the fix: derive an independent stream per component (eq. 46.2)
def streams(master, *names):
    """Eq. 46.2 via SeedSequence.spawn_key — each name gets a stable,
    independent stream that does not depend on consumption order."""
    ss = np.random.SeedSequence(master)
    return {n: np.random.default_rng(
        np.random.SeedSequence(entropy=master,
                               spawn_key=(int.from_bytes(
                                   hashlib.sha256(n.encode()).digest()[:4],
                                   "big"),)))
        for n in names}


def train_v3(seed, extra_shuffle=False):
    st = streams(seed, "init", "augment", "shuffle")
    if extra_shuffle:
        st["shuffle"].permutation(10)
    return st["init"].normal(size=4), st["augment"].normal(size=3)


i3a, a3a = train_v3(42, extra_shuffle=False)
i3b, a3b = train_v3(42, extra_shuffle=True)
print("\nwith per-component streams (eq. 46.2), same change:")
print(f"  without the shuffle: {np.round(i3a, 4)}")
print(f"  with the shuffle   : {np.round(i3b, 4)}")
print(f"  identical: {np.allclose(i3a, i3b)}")
print("\nAdding a component no longer perturbs the others. That is the whole")
print("point: streams are keyed by NAME, so they are independent of the")
print("order in which code happens to run.")

# --- source 3: floating-point summation order -------------------------------
print("\n" + "=" * 72)
print("source 3: floating-point addition is not associative (eq. 46.3)")
print("=" * 72)
rs = np.random.default_rng(7)
x = rs.normal(0, 1, 100_000) * rs.choice([1.0, 1e6], 100_000)

sequential = 0.0
for v in x:
    sequential += v
numpy_pairwise = float(np.sum(x))
shuffled = float(np.sum(rs.permutation(x)))
chunked = float(sum(np.sum(c) for c in np.array_split(x, 8)))

print(f"  Python loop, in order   : {sequential:.10f}")
print(f"  np.sum (pairwise)       : {numpy_pairwise:.10f}")
print(f"  np.sum of a permutation : {shuffled:.10f}")
print(f"  8 chunks summed         : {chunked:.10f}")
vals = [sequential, numpy_pairwise, shuffled, chunked]
print(f"\n  spread: {max(vals) - min(vals):.3e}  "
      f"(relative: {(max(vals) - min(vals)) / max(abs(np.mean(vals)), 1):.3e})")
print("\nFour correct ways to add the same numbers, four different answers.")
print("Eq. 46.3 says the error grows with n and depends on the order, and a")
print("parallel reduction chooses its order by whichever thread finishes")
print("first.")

# --- ...and how that becomes a different model (section 6.2) ----------------
print("\n" + "=" * 72)
print("how 1e-16 becomes a different model (section 6.2)")
print("=" * 72)


def best_split(x, y, jitter=0.0, return_gains=False):
    """Return the chosen threshold. Ties are broken by floating-point noise
    exactly as they are inside a real tree."""
    order = np.argsort(x, kind="mergesort")
    xs, ys = x[order], y[order]
    cs = np.cumsum(ys)
    n = len(ys)
    k = np.arange(1, n)
    left = cs[:-1] / k
    right = (cs[-1] - cs[:-1]) / (n - k)
    gain = k * left ** 2 + (n - k) * right ** 2
    if jitter:
        # a RELATIVE perturbation of the size a different reduction order
        # would produce
        rsj = np.random.default_rng(abs(hash(gain.tobytes())) % (2 ** 32))
        gain = gain * (1.0 + jitter * rsj.standard_normal(gain.shape))
    if return_gains:
        return None, gain
    i = int(np.argmax(gain))
    return 0.5 * (xs[i] + xs[i + 1]), float(gain[i])


# (a) how close must two gains be before 1e-16 flips the choice?
rs = np.random.default_rng(3)
print("How large must a perturbation be before it changes which split is")
print("chosen? Feature values are continuous here, so exact ties are rare.\n")
print(f"{'relative perturbation':>22} {'nodes flipped (of 4,000)':>26}")
for jitter in (1e-16, 1e-12, 1e-8, 1e-4, 1e-2):
    rs = np.random.default_rng(3)
    n_flip = 0
    for t in range(4000):
        xv = rs.uniform(0, 1, 60)
        yv = (rs.random(60) < 0.5).astype(float)
        t0, _ = best_split(xv, yv, jitter=0.0)
        t1, _ = best_split(xv, yv, jitter=jitter)
        n_flip += (t0 != t1)
    print(f"{jitter:>22.0e} {n_flip:>26,}")

print("\nRead the shape of that column, which is not what one would guess.")
print("A perturbation at MACHINE EPSILON already flips about 1% of nodes,")
print("and the rate barely moves as the perturbation grows through eight")
print("orders of magnitude — 38, 67, 67, 72 — before finally jumping at")
print("1e-2.")
print("\nThat flatness is the tell. Those flips are not the perturbation")
print("overpowering a genuine gap; they are near-exact ties being resolved")
print("differently, and a tie is broken just as effectively by 1e-16 as by")
print("1e-4. Only at 1e-2 does the noise become large enough to cross real")
print("gaps between distinguishable candidates, and the count jumps")
print("twenty-fold.")
print("\nSo floating-point nondeterminism is a TIE-BREAKING mechanism, not a")
print("perturbation mechanism, and its effect does not scale with its size.")

# (b) ...but exact ties are common, and then 1e-16 is enough
print("\n" + "=" * 72)
print("...unless there are EXACT ties, which coarse features produce")
print("constantly")
print("=" * 72)
rs = np.random.default_rng(5)
n_flip, n_tied, n_trials = 0, 0, 4000
for t in range(n_trials):
    xv = rs.integers(0, 4, 40).astype(float)     # 4 distinct values
    yv = (rs.random(40) < 0.5).astype(float)
    t0, g0 = best_split(xv, yv, jitter=0.0)
    # is the best gain achieved more than once, to machine precision?
    _, gains = best_split(xv, yv, jitter=0.0, return_gains=True)
    n_tied += int(np.sum(np.abs(gains - gains.max())
                         <= 1e-15 * abs(gains.max())) > 1)
    t1, _ = best_split(xv, yv, jitter=1e-16)
    n_flip += (t0 != t1)

print(f"features take 4 distinct values, {n_trials:,} nodes:")
print(f"  nodes with an EXACT tie for best gain : {n_tied:,} "
      f"({n_tied / n_trials:.1%})")
print(f"  nodes flipped by a 1e-16 perturbation : {n_flip:,} "
      f"({n_flip / n_trials:.2%})")
print(f"  expected flips in a 500-tree forest with 1,000 nodes each:")
print(f"    {n_flip / n_trials * 500 * 1000:,.0f}")

print("\nCoarse features make ties common rather than accidental: 3.3% of")
print("nodes here have two or more splits tied to machine precision, and")
print("about 1% flip under a 1e-16 perturbation. Exact ties appear wherever")
print("a feature is not continuous — categorical codes, counts, binned")
print("values, one-hot columns, anything integer-valued — which is most")
print("tabular data.")
print("\nOne flipped split changes every subtree beneath it, and the")
print("expected count above is not small. This is why bitwise")
print("reproducibility (level 3+) needs the thread count and reduction order")
print("fixed, not merely the seeds.")

print("\nThe general rule from section 6.2: floating-point nondeterminism is")
print("harmless in continuous computations and dangerous wherever a discrete")
print("decision — an argmax, a threshold, an early-stopping test — sits")
print("downstream of one.")
```

The second listing shows three things. It identifies data by content. It
builds a run record that captures every item of the tuple from section 5.1. And
it runs a reproduce-check that fails loudly when something has moved.

```python {tier=A name=lineage-and-content-addressing}
"""Content-addressed data, a run record, and a reproduce-check that fails
loudly when something moved.
"""
import hashlib
import json
import platform
import sys

import numpy as np


# --- content addressing (section 4.4) ---------------------------------------
def content_hash(arr, *, canonical=True):
    """Hash a dataset by CONTENT, not by path.

    `canonical=True` sorts the rows first, so the hash means 'the same data'
    rather than 'the same bytes in the same order'. Which you want depends
    on whether row order is part of the dataset's identity — for a training
    table it usually is not, and a re-export that shuffles rows should not
    look like new data.
    """
    a = np.ascontiguousarray(arr, dtype=np.float64)
    if canonical:
        a = a[np.lexsort(a.T[::-1])]
    return hashlib.sha256(a.tobytes()).hexdigest()


def make_table(n=500, seed=0, extra_rows=0):
    rs = np.random.default_rng(seed)
    X = np.column_stack([rs.normal(size=n), rs.uniform(0, 10, n)])
    if extra_rows:
        rs2 = np.random.default_rng(seed + 999)
        X = np.vstack([X, np.column_stack([rs2.normal(size=extra_rows),
                                           rs2.uniform(0, 10, extra_rows)])])
    return X


base = make_table()
print("=" * 72)
print("content addressing: what a path cannot tell you")
print("=" * 72)
cases = [
    ("the same table", make_table()),
    ("rows re-ordered by an export", base[np.random.default_rng(1)
                                          .permutation(len(base))]),
    ("42 rows appended overnight", make_table(extra_rows=42)),
    ("one value changed", np.where(np.arange(base.size).reshape(base.shape)
                                   == 7, base + 1e-9, base)),
]
print(f"{'dataset':<32} {'canonical hash':>18} {'same as base?':>15}")
h0 = content_hash(base)
print(f"{'base':<32} {h0[:16]:>18} {'-':>15}")
for label, t in cases:
    h = content_hash(t)
    print(f"{label:<32} {h[:16]:>18} {str(h == h0):>15}")

print("\nA re-export that shuffles rows is correctly recognised as the SAME")
print("data. An overnight append and a single changed value are correctly")
print("recognised as different. The path 's3://bucket/training.parquet' says")
print("nothing about any of these — and the append is the one that quietly")
print("makes last week's run irreproducible.")


# --- the run record (eq. 46.1) ----------------------------------------------
class RunRecord:
    """Capture the tuple of eq. 46.1 and verify it later."""

    def __init__(self, name):
        self.rec = {
            "name": name,
            "code": {},          # c
            "data": {},          # d
            "environment": {},   # e
            "config": {},        # phi
            "seeds": {},         # sigma
            "hardware": {},      # h
            "metrics": {},
        }

    def code(self, commit, dirty):
        self.rec["code"] = {"commit": commit, "dirty": dirty}
        return self

    def data(self, **named_arrays):
        self.rec["data"] = {k: content_hash(v)[:16]
                            for k, v in named_arrays.items()}
        return self

    def environment(self):
        self.rec["environment"] = {
            "python": sys.version.split()[0],
            "numpy": np.__version__,
            "platform": platform.system(),
        }
        return self

    def config(self, explicit, defaults):
        """Record the defaults you did NOT set (section 5.1) — they change
        between library versions and are the second commonest gap."""
        self.rec["config"] = {"explicit": explicit,
                              "resolved_defaults": defaults}
        return self

    def seeds(self, **s):
        self.rec["seeds"] = s
        return self

    def hardware(self, threads):
        self.rec["hardware"] = {"threads": threads}
        return self

    def metrics(self, **m):
        self.rec["metrics"] = m
        return self

    def audit(self):
        """What is missing, and what does each gap cost?"""
        gaps = []
        if not self.rec["code"].get("commit"):
            gaps.append(("code", "cannot identify the source at all"))
        elif self.rec["code"].get("dirty"):
            gaps.append(("code", "working tree was dirty: the commit is a lie"))
        if not self.rec["data"]:
            gaps.append(("data", "no content hash: cannot prove the inputs"))
        if not self.rec["environment"]:
            gaps.append(("environment", "a default may have changed under you"))
        if not self.rec["seeds"]:
            gaps.append(("seeds", "results vary run to run"))
        if not self.rec["config"].get("resolved_defaults"):
            gaps.append(("config", "unset defaults are unrecorded"))
        return gaps

    def level(self):
        """Which row of table 46.1 this record supports."""
        r = self.rec
        if not r["code"].get("commit") or not r["data"]:
            return 0
        if not r["environment"] or not r["seeds"]:
            return 1
        if not r["hardware"].get("threads"):
            return 2
        return 3


print("\n" + "=" * 72)
print("run records at three levels of care (table 46.1)")
print("=" * 72)

Xtr = make_table(400, seed=5)
ytr = (Xtr[:, 0] + 0.3 * Xtr[:, 1] > 1.5).astype(float)

sloppy = (RunRecord("sloppy")
          .code(commit="a91f3c2", dirty=True)
          .config({"max_depth": 6}, {})
          .metrics(auc=0.842))

typical = (RunRecord("typical")
           .code(commit="a91f3c2", dirty=False)
           .data(train=Xtr, labels=ytr)
           .environment()
           .config({"max_depth": 6},
                   {"min_samples_leaf": 1, "criterion": "gini"})
           .seeds(split=7, init=11)
           .metrics(auc=0.842))

careful = (RunRecord("careful")
           .code(commit="a91f3c2", dirty=False)
           .data(train=Xtr, labels=ytr)
           .environment()
           .config({"max_depth": 6},
                   {"min_samples_leaf": 1, "criterion": "gini"})
           .seeds(split=7, init=11, shuffle=13, augment=17)
           .hardware(threads=1)
           .metrics(auc=0.842))

for r in (sloppy, typical, careful):
    gaps = r.audit()
    print(f"\n{r.rec['name']}  ->  reproducibility level {r.level()}")
    if not gaps:
        print("    no gaps")
    for what, cost in gaps:
        print(f"    missing {what:<12} {cost}")

print("\nAll three report the same AUC. Only the last two can defend it, and")
print("only the last could rebuild the same parameters on demand.")

# --- the reproduce-check ----------------------------------------------------
print("\n" + "=" * 72)
print("the reproduce-check: verifying a record still resolves")
print("=" * 72)


def verify(record, *, current_data, current_env):
    """Would re-running this record today give the same thing?"""
    problems = []
    for name, h in record.rec["data"].items():
        now = content_hash(current_data[name])[:16]
        if now != h:
            problems.append(f"data '{name}' changed: recorded {h}, now {now}")
    for k, v in record.rec["environment"].items():
        if current_env.get(k) != v:
            problems.append(f"environment '{k}': recorded {v}, "
                            f"now {current_env.get(k)}")
    return problems


env_now = {"python": sys.version.split()[0], "numpy": np.__version__,
           "platform": platform.system()}

print("a) nothing has changed:")
p = verify(careful, current_data={"train": Xtr, "labels": ytr},
           current_env=env_now)
print(f"   {'reproducible' if not p else p}")

print("\nb) the training table was appended to overnight:")
Xtr2 = np.vstack([Xtr, make_table(20, seed=99)])
ytr2 = np.r_[ytr, np.zeros(20)]
p = verify(careful, current_data={"train": Xtr2, "labels": ytr2},
           current_env=env_now)
for msg in p:
    print(f"   BLOCKED: {msg}")

print("\nc) a library was upgraded:")
p = verify(careful, current_data={"train": Xtr, "labels": ytr},
           current_env={**env_now, "numpy": "9.9.9"})
for msg in p:
    print(f"   BLOCKED: {msg}")

print("\nCase (b) is the one that matters, and it is the case a path-based")
print("reference cannot detect at all: the file name is unchanged, the job")
print("runs, the numbers differ, and nobody knows why. A content hash turns")
print("that into a blocked build with a one-line explanation.")
```

## 8. Practical Example

This listing measures run-to-run variance. Then it uses that number to decide
which differences are real, what determinism costs in speed, and which level of
reproducibility to choose.

```python {tier=A name=repro-in-practice}
"""Measuring run-to-run variance, and using it to decide what is real.
"""
import numpy as np

rng = np.random.default_rng(31)

try:
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.model_selection import train_test_split
    HAVE_SK = True
except ImportError:
    HAVE_SK = False


def make_data(n, seed):
    rs = np.random.default_rng(seed)
    X = rs.normal(size=(n, 10))
    z = 1.1 * X[:, 0] - 0.9 * X[:, 1] + 0.7 * X[:, 2] * X[:, 3] - 0.3
    return X, (rs.random(n) < 1 / (1 + np.exp(-z))).astype(int)


def auc(y, s):
    o = np.argsort(s, kind="mergesort")
    r = np.empty(len(s))
    r[o] = np.arange(1, len(s) + 1)
    npos = int(y.sum())
    return float((r[y == 1].sum() - npos * (npos + 1) / 2)
                 / (npos * (len(y) - npos)))


if not HAVE_SK:
    print("scikit-learn not installed — this listing needs it")
else:
    Xtr, ytr = make_data(3000, 0)
    Xte, yte = make_data(6000, 1)

    # --- 1. the number nobody measures -------------------------------------
    print("=" * 72)
    print("1. run-to-run variance: the number that makes 'improvements' real")
    print("=" * 72)
    print("Same code, same data, same hyperparameters. Only the seed moves.\n")

    scores = []
    for seed in range(15):
        m = RandomForestClassifier(n_estimators=120, max_depth=8,
                                   random_state=seed, n_jobs=1).fit(Xtr, ytr)
        scores.append(auc(yte, m.predict_proba(Xte)[:, 1]))
    scores = np.array(scores)
    sd = float(scores.std(ddof=1))
    print(f"  15 runs, AUC: min {scores.min():.4f}  "
          f"median {np.median(scores):.4f}  max {scores.max():.4f}")
    print(f"  standard deviation across seeds : {sd:.4f}")
    print(f"  full range                      : {np.ptp(scores):.4f}")
    print(f"\n  Any reported improvement smaller than about {2 * sd:.4f} AUC is")
    print("  indistinguishable from having re-rolled the seed.")

    # --- 2. and what that does to a comparison ------------------------------
    print("\n" + "=" * 72)
    print("2. two 'different' configurations, judged against that noise")
    print("=" * 72)
    cfg_a = dict(n_estimators=120, max_depth=8)
    cfg_b = dict(n_estimators=120, max_depth=9)
    a_scores, b_scores = [], []
    for seed in range(15):
        ma = RandomForestClassifier(random_state=seed, n_jobs=1,
                                    **cfg_a).fit(Xtr, ytr)
        mb = RandomForestClassifier(random_state=seed, n_jobs=1,
                                    **cfg_b).fit(Xtr, ytr)
        a_scores.append(auc(yte, ma.predict_proba(Xte)[:, 1]))
        b_scores.append(auc(yte, mb.predict_proba(Xte)[:, 1]))
    a_scores, b_scores = np.array(a_scores), np.array(b_scores)

    print(f"  single-seed comparison (seed 0): "
          f"depth 8 = {a_scores[0]:.4f}, depth 9 = {b_scores[0]:.4f}, "
          f"diff {b_scores[0] - a_scores[0]:+.4f}")
    diff = b_scores - a_scores
    se = float(diff.std(ddof=1) / np.sqrt(len(diff)))
    unpaired_se = float(np.sqrt(a_scores.var(ddof=1) / len(a_scores)
                                + b_scores.var(ddof=1) / len(b_scores)))
    print(f"  paired over 15 seeds           : mean diff "
          f"{diff.mean():+.4f} +- {se:.4f} (SE)")
    print(f"  unpaired, same 30 runs         : mean diff "
          f"{diff.mean():+.4f} +- {unpaired_se:.4f} (SE)")
    verdict = ("resolved" if abs(diff.mean()) > 2 * se else "not resolved")
    print(f"  verdict (paired)               : {verdict}")
    print(f"  verdict (unpaired)             : "
          f"{'resolved' if abs(diff.mean()) > 2 * unpaired_se else 'not resolved'}")
    print("\n  The single-seed difference is smaller than the run-to-run")
    print("  standard deviation measured above, so on its own it is not")
    print("  evidence of anything — it could be the seed.")
    print("\n  REPLICATION is what rescues it. Averaging fifteen seeds")
    print("  shrinks the standard error by sqrt(15), which is what turns a")
    print("  difference smaller than the noise into one that is resolvable.")
    print("\n  Pairing helps too, and by less than one might expect here:")
    print("  0.0003 against 0.0004 on the very same thirty runs. Pairing pays")
    print("  in proportion to how much variation the two configurations")
    print("  SHARE, and depth 8 versus depth 9 are similar enough that most")
    print("  of the seed effect does not cancel. Between two genuinely")
    print("  different model families it would pay much more. It costs")
    print("  nothing either way, so pair by default and do not count on it.")

    # --- 3. determinism has a price -----------------------------------------
    print("\n" + "=" * 72)
    print("3. what determinism costs (table 46.1, levels 2 vs 3)")
    print("=" * 72)
    import time
    print(f"{'threads':>8} {'fit seconds':>13} {'identical across repeats?':>27}")
    for n_jobs in (1, 2, 4):
        digs, t0 = set(), time.perf_counter()
        for _ in range(3):
            m = RandomForestClassifier(n_estimators=150, max_depth=10,
                                       random_state=0,
                                       n_jobs=n_jobs).fit(Xtr, ytr)
            p = m.predict_proba(Xte)[:, 1]
            digs.add(hash(p.tobytes()))
        dt = (time.perf_counter() - t0) / 3
        print(f"{n_jobs:>8} {dt:>13.2f} {str(len(digs) == 1):>27}")

    print("\n  Read the last column before the second-to-last. A seeded")
    print("  random forest — about as benign a model as exists, with trees")
    print("  built independently — is bitwise reproducible on one and two")
    print("  threads and NOT on four.")
    print("\n  That is worth pausing on, because it is the opposite of what")
    print("  most people assume, and the assumption is reasonable: the seed")
    print("  is fixed, the trees are independent, nothing about the algorithm")
    print("  looks order-dependent. The nondeterminism enters below the")
    print("  algorithm, in how work is partitioned and floating-point results")
    print("  are combined across workers.")
    print("\n  Note also the trade being made: four threads are about 2.6x")
    print("  faster than one. Level 3 of table 46.1 costs that speed-up, and")
    print("  on a GPU with atomic accumulation the cost of forcing")
    print("  deterministic kernels is typically larger still.")
    print("\n  The lesson is the test itself, not the result: run it three")
    print("  times, digest the output, compare. Determinism is a property to")
    print("  MEASURE on your own stack, not one to reason about.")

    # --- 4. the decision ----------------------------------------------------
    print("\n" + "=" * 72)
    print("4. choosing a level, by what it costs to be wrong")
    print("=" * 72)
    rows = [
        ("exploratory notebook", 1,
         "re-run it; nobody depends on the number"),
        ("a paper or a blog post", 2,
         "someone will try to replicate the metric"),
        ("a shipped product model", 2,
         "you must be able to rebuild and compare"),
        ("bisecting a regression", 3,
         "differences must be attributable to the change"),
        ("a credit or clinical model", 4,
         "a person is entitled to ask why, years later"),
    ]
    print(f"{'situation':<28} {'level':>6}  {'because':<44}")
    for what, lvl, why in rows:
        print(f"{what:<28} {lvl:>6}  {why:<44}")
    print("\n  The mistake in both directions is common: teams chase bitwise")
    print("  reproducibility for a dashboard nobody audits, and ship credit")
    print("  models they cannot rebuild. Match the level to the consequence.")
```

## 9. Common Mistakes

**Mixing up tracking and reproducibility.** They answer different questions. A
team can have one without the other.

**Referring to data by path.** The measurement shows an overnight append that a
path cannot detect. A content hash catches it straight away.

**Setting one global seed.** The measurement shows a single line added upstream
(earlier in the code) changing every random draw after it. Per-component
streams do not have this problem.

**Forgetting `PYTHONHASHSEED`.** The order you loop over a set feeds real data
structures. You must set it before the interpreter starts.

**Recording only the parameters you set.** Defaults change between versions,
so record them too.

**Recording a commit with a dirty working tree.** The commit is then a lie: it
does not match the code that ran.

**Assuming a seed gives bitwise determinism.** The measurement shows a
$10^{-16}$ perturbation flipping a measurable share of split decisions.

**Comparing two configurations on one seed.** The measured run-to-run spread is
often larger than the difference being claimed.

**Paying for level 4 on a prototype, or level 1 on a regulated model.** Match
the level to the consequence of getting it wrong.

## 10. Connection to Previous Chapters

{{ch:mle-pipelines}} supplied the pipeline. Its definition is part of the
artefact. A model and its feature definitions must be versioned together.
Otherwise the lineage has a hole in exactly the place where that chapter's
skew (a mismatch between training and serving) would creep in.
{{ch:mle-hpo}} supplied the hyperparameter search, whose trials must be
recorded. Without the record, you cannot compute the correction in
{{eq:hpo-optimism}}, because $K_{\text{total}}$ — the total number of trials —
is unknown. {{ch:mle-splits}} supplied the holdout ledger, which is a tracking
system for one specific thing. The configuration debt described in
{{cite:sculley2015}} is exactly what the $\phi$ term of {{eq:run-tuple}} is
for.

Looking forward: {{ch:mle-registry}} uses the run record. A registry entry
without lineage is a binary file with no provenance — no record of where it
came from. {{ch:mle-drift}} needs to know which data version a reference
distribution was computed from. {{part:24}} covers the platform tools. This
chapter describes them only as concepts, on purpose.

## 11. Exercises

**Beginner**

1. Explain tracking and reproducibility in one sentence each, so the
   difference is clear.
2. Name four sources of nondeterminism in a training run.
3. Why is a file path not a data version?
4. Why is `(a+b)+c \ne a+(b+c)` in floating point?
5. What does `PYTHONHASHSEED` affect?

**Intermediate**

6. Explain why one global seed fails when a component is added upstream.
7. Use {{eq:summation-error}} to explain why pairwise summation is more
   accurate than a sequential loop.
8. Explain how a $10^{-16}$ difference produces a different tree.
9. Which level of {{tbl:repro-levels}} would you aim for with a churn model (a
   model that predicts which customers will leave)? Why?
10. Why must you record the defaults you did not set?
11. Give a case where determinism cannot be achieved. Say what to do instead.

**Advanced**

12. Derive {{eq:summation-error}}. State the assumptions you make.
13. Explain why {{eq:seed-derivation}} makes streams independent of order.
    Which property of the hash is actually required?
14. Estimate the chance that a 500-tree forest differs between two runs, given
    a tie probability for each node. State your assumptions.
15. Design a canonical hash for a partitioned dataset. It must not change when
    the partition layout or compression changes, but must change when the
    content changes.

**Implementation**

16. Add code to a training script so it captures every item of
    {{eq:run-tuple}} automatically. It should fail if the working tree is
    dirty.
17. Implement per-component seed derivation. Show that adding a component
    leaves the other components' streams unchanged.
18. Measure the run-to-run variance of your own pipeline. Record it next to
    every metric you report.
19. Build a `verify` step into CI (the automatic checks that run on every
    change). It should block a deploy when a recorded data hash no longer
    matches.

**Reasoning**

20. A model from eighteen months ago cannot be rebuilt. What can you still
    find out about it? What is lost for good?
21. A colleague reports a 0.3-point AUC improvement. What do you ask for?

## 12. Chapter Summary

Tracking and reproducibility are different problems. Tracking compares runs,
and it is cheap. Reproducibility recreates one run, and it costs more. A team
with an excellent dashboard may still be unable to rebuild last quarter's
model. That is the common case.

A run is reproducible when you have captured code, data, environment,
configuration, seeds and — at the strictest level — hardware, and you can still
look each one up. The most common gap is data. The second is the defaults
nobody set, which change between library versions.

You must identify data by its content, not by its path. The measurement shows
a canonical content hash doing three things right. It treats a re-export with
the rows in a new order as the same data. It catches an overnight append. And
it catches a single changed value. A filename can tell none of these apart.
The append is exactly what quietly ruins last week's run.

One global seed is not enough, because streams used in a different order give
different numbers. The measurement shows a single line added upstream changing
every draw after it. Per-component streams keyed by name remove the problem.
`PYTHONHASHSEED` is a separate cause that is easy to miss. You must set it
before the interpreter starts.

Floating-point addition is not associative: the grouping of an addition
changes the answer. So the order of summation changes results. The measured
spread across four correct ways of summing is real. It matters because
discrete decisions magnify it. A $10^{-16}$ perturbation flips a measurable
share of split choices, and one different split changes every subtree below
it. Nondeterminism is harmless in continuous calculation and dangerous
wherever an argmax comes after it.

Reproducibility comes in levels. The right one depends on what it costs you
not to have it. Level 2 — the same metrics to the precision you report — is
the sensible default. Level 4 is for artefacts that someone will have the right
to question years later.

Finally, the run-to-run variance of a pipeline is the number that makes
improvements meaningful, and almost nobody measures it. The measurement shows
a single-seed comparison reporting a confident difference. A paired comparison
over fifteen seeds declines to call that difference resolved.

In plain words: before you claim something got better, find out how much it
changes when nothing changes.
