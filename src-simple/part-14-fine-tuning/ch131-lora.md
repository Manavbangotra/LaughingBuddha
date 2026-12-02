---
id: ft-lora
number: 131
part: XIV
tier: full
status: draft
requires: [ft-sft, ft-when, math-eigen, math-matrices, dl-optimizers]
provides: [low-rank-hypothesis, lora-parameterisation, effective-rank,
           rank-capacity-limit, learns-less-forgets-less, adapter-merging,
           lora-scaling]
citations: [hu2021lora, biderman2024loralearnsless, houlsby2019adapters,
            kirkpatrick2017ewc, ilharco2023taskarithmetic, zhou2023lima]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

1. State the low-rank hypothesis precisely, and test it. It is about the
   *update* (the change to the weights), not the weights themselves.
2. Show that rank is a **capacity limit rather than a quality dial**, with a
   sharp bend (a "knee") exactly at the task's intrinsic rank.
3. **Measure** the rank a task needs, instead of guessing it.
4. Explain the single mechanism behind *learns less* and *forgets less*, and read
   the trade-off curve in both directions.
5. Say when LoRA's saving in parameters is real, and when it has disappeared.

## 2. Why This Matters

{{cite:hu2021lora}} changed the economics of everything in {{ch:ft-when}}. A
fine-tune used to mean copying a whole model and renting eight GPUs. LoRA turned
it into something you can train on one GPU and serve many of from one base model.
That is why this part of the book looks the way it does.

**But people often retell the claim in a weaker form that is wrong.** The claim
is not that a model's weights are low rank. They are not. The claim is that the
*change* needed to adapt a pretrained model has a low intrinsic rank. *Rank* here
means the number of independent directions the change really moves in. So it is
a claim about **tasks**, and {{sec:9-practical-example}} tests it directly. For a
task whose true update has rank 2, LoRA at rank 1 scores an error of **0.4009**.
At rank 2 it scores **0.0013**. There is a sharp bend exactly at the task's rank,
and nothing more to gain above it.

**So rank is a capacity limit, not a quality dial.** Below the task's intrinsic
rank, the adapter *cannot express* the update. The error left over is not a
training failure that more steps would fix.

In plain words: rank is the size of a container. If the job needs a two-litre
jug and you bring a one-litre jug, no amount of pouring will fit it all in.

The second measurement corrects the slogan "just use LoRA".
{{cite:biderman2024loralearnsless}} found that LoRA learns less *and* forgets
less. {{sec:9-practical-example}} reproduces both halves in one sweep. As the rank
rises, the error on the new task (task B) falls from **0.0890 → 0.0155**. At the
same time, the error on the old task (task A) rises from **0.1110 → 0.1421**. Both
track the size (norm) of the update exactly, which grows from **1.100 →
1.398**.

**Those are not two findings. They are one mechanism seen twice.** Rank limits
how far the weights can travel. And the distance travelled decides both how much
of the new task you reach and how much of the old task you disturb.

{{maturity:ESTABLISHED}} LoRA itself is well established. {{maturity:MATURE}} The
measured understanding of what it trades away is more recent than the method.

## 3. Prerequisites

You need {{ch:ft-sft}} for the training loop that LoRA modifies. You need
{{ch:ft-when}} for the decision, and for {{eq:adaptation-tco}}, whose fixed cost
LoRA lowers. {{ch:math-eigen}} covers the SVD (singular value decomposition),
which is the main tool of this whole chapter. {{ch:math-matrices}} covers matrix
shapes. {{ch:dl-optimizers}} explains how much optimiser memory each "trainable
parameter" costs.

## 4. Intuitive Explanation

### The hypothesis, stated correctly

A weight matrix $W_0$ in a pretrained model is full rank, and it needs to be. It
stores an enormous amount of knowledge. **The hypothesis is about $\Delta W$**,
the change that adaptation needs:

> Adapting a pretrained model to a new task only needs the weights to move in a
> few directions. The *update* has a low intrinsic rank, even though the weights
> do not.

If that is true, you can write $\Delta W = BA$ with $A$ and $B$ thin. You train
only those two thin matrices and leave $W_0$ frozen. **The saving is not in the
model. It is in the things you must keep gradients and optimiser state for.**

In plain words: instead of editing a huge spreadsheet cell by cell, you describe
the change with two short lists, and multiplying them together rebuilds the full
change.

### Rank is a wall, not a knob

The natural way to read "rank 8 vs rank 16" is: *more capacity, better results,
but with diminishing returns*. {{sec:9-practical-example}} shows the truth is
sharper than that.

Take a task whose update really has rank 8. LoRA at rank 4 leaves an error of
**0.3358**. Rank 8 leaves **0.0024**. That is not a gentle improvement. It is a
**wall**, and then nothing more.

**What sits below the wall is not a training problem.** The best rank-$r$
approximation to a rank-8 matrix has an error fixed by the singular values you
leave out. (Singular values measure how much each independent direction
contributes.) No optimiser can get below that error. Extra steps, extra data and
learning-rate tuning cannot help, because the adapter simply cannot represent the
answer.

### You can measure the rank instead of guessing it

The usual advice is to try 8, then 16, then 32. But that is a search over a
quantity you can **measure**.

Fine-tune once with no limit on rank. Take the SVD of the resulting change in the
weights. Then count how many singular values carry most of the energy.
{{sec:9-practical-example}} does exactly this and finds the true rank on every
task: 2 → 2, 8 → 8, 32 → 30.

**That number is a property of your task.** Measuring it costs one run, and you
probably want that run anyway as a baseline to compare against.

### The trade, and why it has one mechanism

Now for the part that matters more than the method itself.

{{sec:9-practical-example}}'s second sweep adapts a model from task A to task B,
at increasing rank. Afterwards it measures **both** tasks:

```text
   rank        task B error      task A error      update norm
   ─────       ────────────      ────────────      ───────────
      1            0.0890            0.1110            1.100
      8            0.0436            0.1359            1.338
     64            0.0155            0.1421            1.398
   full            0.0000            0.1430            1.406
```

If you read either error column on its own, you reach the wrong conclusion. Read
them together and the shape is obvious: **LoRA learns less and forgets less, and
the size of the update explains both.**

Rank limits how far the weights can travel. Travel further and you capture more
of task B. Travel further and you also disturb more of task A. **No rank gives
you one without the other**, because it is the same movement.

So **"is LoRA as good as full fine-tuning?" is the wrong question.** It has two
answers that point in opposite directions. The version you can actually decide
has two halves:

> **How much genuinely new capability does this task need?**
> **How much existing capability must survive?**

A task that adds a big new skill wants a high rank, and it will pay in
forgetting. A task that only adjusts style or format, on a model whose general
ability matters, wants a low rank. The ability it gives up is ability it did not
need.

In plain words: moving further from home gets you to new places, but it also
takes you further from what you knew. You choose how far to go based on which
matters more.

### When the parameter saving disappears

LoRA trains $2Dr$ parameters, against $D^2$ for full fine-tuning. So LoRA saves
when $r < D/2$, and *costs more* above it. In {{sec:9-practical-example}}, rank 64
on a 96-dimensional layer has **1.3× the trainable parameters of a full fine-tune
of that layer.**

**"10,000× fewer parameters" describes one particular rank on one particular model
shape.** It is not a property of the method. If your task needs a high rank, LoRA
is not saving you much. Then you should decide based on forgetting, not cost.

## 5. Formal Explanation

### 5.1 The parameterisation

$$ W = W_0 + \Delta W = W_0 + \frac{\alpha}{r} BA, \qquad A \in \mathbb{R}^{r \times k},\; B \in \mathbb{R}^{d \times r},\; r \ll \min(d,k) $$ (eq:lora-parameterisation)

with $W_0$ frozen. In words: the new weights are the old weights plus a scaled
product of two thin matrices. The number of trainable parameters is:

$$ |\theta_{\text{LoRA}}| = r(d + k) \quad\text{versus}\quad |\theta_{\text{full}}| = dk $$ (eq:lora-params)

So the saving is $r(d+k)/dk$. For a square matrix, $d = k = D$, this is $2r/D$.
**That is a saving only while $r < D/2$.**

### 5.2 Initialisation, and why it matters

$$ A \sim \mathcal{N}(0, \sigma^2), \qquad B = 0 \;\Longrightarrow\; \Delta W = 0 \text{ at step } 0 $$ (eq:lora-init)

In words: you start A with small random numbers and B with zeros. Their product is
zero, so the change starts at zero.

**The adapted model starts exactly at the base model.** That is not just
convenient. It is what makes LoRA safe to attach to a model that already works.
Training starts from the identity, meaning "change nothing"
({{ch:mm-classification}}'s {{eq:identity-is-default}}, showing up in a new
setting). So nothing is disturbed until the optimiser chooses to disturb it.

If you started *both* at zero, the gradient for both would stay zero, by
symmetry, and nothing would ever learn. If you started both with random values,
you would knock a working model off course before it had learned anything.

### 5.3 The scaling factor

The $\alpha/r$ in {{eq:lora-parameterisation}} keeps the size of the update
roughly the same whatever $r$ is:

$$ \left\|\frac{\alpha}{r}BA\right\| \approx \text{const in } r $$ (eq:lora-scaling)

So changing the rank does not secretly change the effective learning rate.
**Without this factor, doubling the rank would double the size of the update, and
you would have to retune every hyperparameter.** That is why $\alpha$ is usually
kept at a fixed multiple of $r$, instead of being tuned on its own.

### 5.4 Rank as a capacity limit

By the Eckart–Young theorem, the best rank-$r$ approximation to $\Delta W^{*}$
(the ideal update) has this error:

$$ \min_{\text{rank}(M) \le r} \|\Delta W^{*} - M\|_F = \sqrt{\sum_{i > r} \sigma_i^2} $$ (eq:eckart-young)

In words: the leftover error is made of all the singular values you had to throw
away.

**{{eq:eckart-young}} is a floor that no optimiser can go below.** If
$\Delta W^{*}$ has rank $\rho$, the floor is exactly zero for $r \ge \rho$, and
strictly above zero for $r < \rho$. That is the knee that
{{sec:9-practical-example}} measures.

### 5.5 Effective rank

Real updates do not have a hard rank. Their singular values fade away gradually
instead (a *decaying spectrum*). So define:

$$ \rho_{\text{eff}}(\tau) = \min\left\{ k : \frac{\sum_{i \le k}\sigma_i^2}{\sum_i \sigma_i^2} \ge \tau \right\} $$ (eq:effective-rank)

In words: the effective rank is the smallest number of directions that together
hold a chosen share (say 99%) of the total energy.

**You can measure {{eq:effective-rank}} from one fine-tune with no rank limit**,
and it is the number to set $r$ from. {{sec:9-practical-example}} recovers 2, 8
and 30, against true ranks of 2, 8 and 32.

### 5.6 The two halves, from one inequality

Rank puts a limit on the size of the update:

$$ \|\Delta W_r\| \le \|\Delta W^{*}\|, \qquad \|\Delta W_r\| \nearrow r $$ (eq:rank-constrains-movement)

The error on the new task is the approximation error from {{eq:eckart-young}},
and it goes down as $r$ goes up. The damage to the old task, to a first
approximation, grows with the movement:

$$ \mathcal{L}_A(W_0 + \Delta W) - \mathcal{L}_A(W_0) \approx \tfrac{1}{2}\,\Delta W^{\top} H_A\, \Delta W \;\propto\; \|\Delta W\|^2 $$ (eq:forgetting-quadratic)

Here $H_A$ is the task-A Hessian, which describes how curved the loss is around
the starting point. The base model sits at a minimum of $\mathcal{L}_A$, so the
straight-line (linear) term is zero and only the squared term is left. In plain
words: damage grows with the *square* of the distance moved. Move twice as far
and you do about four times the damage. **Therefore:**

$$ \frac{\partial\,\text{learning}}{\partial r} > 0 \quad\text{and}\quad \frac{\partial\,\text{forgetting}}{\partial r} > 0 \quad\text{simultaneously} $$ (eq:learns-less-forgets-less)

**{{eq:learns-less-forgets-less}} is the chapter's main result.** It says the two
observations are really one. {{cite:kirkpatrick2017ewc}}'s elastic weight
consolidation (EWC) attacks the same quantity from the other side. It penalises
movement in the directions that $H_A$ says matter. That makes **LoRA a method for
reducing forgetting, whether or not it was designed as one.**

### 5.7 Merging at inference

$$ W_{\text{merged}} = W_0 + \tfrac{\alpha}{r}BA $$ (eq:lora-merge)

You compute this once and fold it into the weights. So **inference costs exactly
what the base model costs.** There is no extra delay, unlike
{{cite:houlsby2019adapters}}'s inserted modules, which add extra layers to every
forward pass.

That property is why LoRA replaced adapters in practice. It is also what makes
{{ch:ft-merging}}'s arithmetic possible: $\Delta W$ is an object you can store,
add and subtract.

## 6. Mathematical Foundation

### 6.1 The knee, worked

For a rank-8 target and $r = 4$, {{eq:eckart-young}} predicts a relative error of

$$ \frac{\sqrt{\sum_{i>4}\sigma_i^2}}{\|\Delta W^{*}\|} $$

With eight singular values of roughly equal size, that is $\sqrt{4/8} = 0.707$ of
the delta's norm. In plain words: you kept half the directions, so you miss about
71% of the change's size. The delta is only part of the model's total output, so
the *measured* relative error on the task is smaller: **0.3358**. But the shape
comes from {{eq:eckart-young}}. It is a floor set by the directions you discarded,
not by how well you optimised.

At $r = 8$ the sum in {{eq:eckart-young}} has no terms left, and the error drops
to the noise floor: **0.0024**.

### 6.2 Why more steps cannot help

The leftover error when $r < \rho$ satisfies

$$ \inf_{A, B} \|\Delta W^{*} - BA\|_F = \sqrt{\sum_{i>r}\sigma_i^2} > 0 $$

This is an **infimum over every possible setting of the parameters** (the best
value any choice of A and B could reach). It is not about the path a particular
training run takes. So:

$$ \lim_{\text{steps} \to \infty} \text{error} = \text{the same positive number} $$ (eq:capacity-floor)

**{{eq:capacity-floor}} is the practical test.** Suppose a LoRA run levels off
above where you need it. Suppose more steps, more data and a lower learning rate
all fail to move it. Then the rank is too low. You can tell this apart from
under-training precisely because it is a *floor*, not a slow descent.

> **MATH NOTE:** {{eq:forgetting-quadratic}} assumes the base model sits at a
> local minimum of the old task's loss. That is why the linear term drops out.
> This is roughly true for a well-trained model on its pretraining data. It is
> less true for a model that has already been fine-tuned once. **In that second
> case, forgetting has a linear term and can be much faster than quadratic.**
> That is the theoretical reason why stacking one fine-tune on another degrades
> the model faster than the first fine-tune would suggest.

### 6.3 The parameter crossover

$$ r(d+k) < dk \iff r < \frac{dk}{d+k} $$ (eq:lora-crossover)

For $d = k = D$ this is $r < D/2$. In the measurement, $D = 96$ and $r = 64 >
48$. So LoRA has **12,288 trainable parameters, against a full fine-tune's
9,216**. That is **1.33 times as many: a saving in the wrong direction**.

**For a real transformer, $D$ is a few thousand.** So typical ranks of 8–64 are
far below the crossover, and the saving is huge. The crossover still matters. It
shows that the saving is a fact about *the ratio $r/D$*, not about LoRA itself.
And a task that truly needs $\rho_{\text{eff}}$ in the hundreds has already lost
most of the efficiency argument.

## 7. Internal Mechanics

```mermaid {#fig:lora-block caption="LoRA in place. The frozen path is unchanged and carries the base model's behaviour; the trainable path starts at exactly zero (eq:lora-init) so attaching an adapter cannot disturb a working model. At inference the two are folded into one matrix (eq:lora-merge), so there is no latency cost — which is what adapters could not offer."}
flowchart LR
    X["x"] --> W0["W0 (frozen)"]
    X --> A["A (r x k)<br/>random init"]
    A --> B["B (d x r)<br/>ZERO init"]
    W0 --> S(("+"))
    B -->|"scaled by alpha/r"| S
    S --> Y["y"]
    B -.->|"delta W = 0 at step 0"| S
    S -.->|"at inference: fold into<br/>W0 + BA, no extra cost"| S
```

The diagram shows LoRA in place. The input goes down two paths: the frozen
original weights, and the small trainable path through A and B. The two outputs
are added together.

### 7.1 Which matrices to adapt

Not every weight matrix needs an adapter. In practice, which ones you choose
matters more than the rank:

| Target | Effect | Typical |
|---|---|---|
| attention $W_q, W_v$ | the original recommendation; strong per parameter | yes |
| attention $W_k, W_o$ | modest additional gain | often |
| MLP matrices | more capacity, most of the parameters | for harder adaptations |
| embeddings / LM head | needed if the vocabulary or output space changes | rarely |

**The general rule: spread the rank across more matrices, rather than piling it
into a few.** Rank 8 on four matrices usually beats rank 32 on one. That is
because {{eq:eckart-young}}'s floor applies to each matrix separately, and each
matrix has its own spectrum.

### 7.2 Choosing rank, in order of effort

1. **Measure it** ({{eq:effective-rank}}) from one run with no rank limit, if you
   can afford that run.
2. **Start at 16** and watch for the signature of {{eq:capacity-floor}}: a
   plateau that does not respond to more steps or a different learning rate.
3. **Raise the rank only when you see that signature**, not just on principle.
4. **Check {{eq:lora-crossover}}** before going high. Past $D/2$, you are paying
   more than a full fine-tune of that matrix would cost.

### 7.3 The serving property that changed the field

Because {{eq:lora-merge}} folds in cleanly, one base model can serve many
adapters. You keep $W_0$ in memory once, and swap in the small $BA$ for each
request. That turns "one fine-tuned model per customer" from a fleet of model
copies into a folder of small files.

**This is arguably a bigger practical change than the training saving.** It is
the subject of {{part:23}}, not this part. But notice the limit it brings.
Adapters swapped in at serving time cannot be merged into $W_0$. So they *do* add
a little delay. The zero-cost property holds for a single merged adapter, not for
a server juggling many adapters.

## 8. Implementation

The first listing tests the low-rank hypothesis directly, on tasks whose true
rank is known.

```python {tier=A name=low-rank-hypothesis}
"""The low-rank hypothesis, tested rather than assumed.

cite:hu2021lora's claim is precise and often paraphrased into something weaker.
It is NOT that a model's weights are low rank -- they are not. It is that the
CHANGE required to adapt a pretrained model to a new task has low intrinsic rank,
so the update can be written as a product of two thin matrices
(eq:lora-parameterisation).

That is a claim about tasks, and it is testable. This listing builds adaptation
problems whose true update has a known rank, fits LoRA at a range of ranks, and
finds the knee. Then it does the reverse: fine-tunes without any rank constraint
and inspects the singular value spectrum of the resulting update, to see what rank
the task actually wanted (eq:effective-rank).
"""
import numpy as np

rng = np.random.default_rng(149)

D_IN, D_OUT = 96, 96
N_TRAIN, N_TEST = 4000, 4000
STEPS, LR = 700, 0.05


def make_problem(true_rank, noise=0.05):
    """A frozen base map W0, and a target that differs from it by a delta of
    exactly `true_rank`. Adaptation means recovering that delta."""
    W0 = rng.normal(size=(D_IN, D_OUT)) / np.sqrt(D_IN)
    A = rng.normal(size=(D_IN, true_rank)) / np.sqrt(D_IN)
    B = rng.normal(size=(true_rank, D_OUT)) / np.sqrt(true_rank)
    delta = (A @ B) * 0.8
    X = rng.normal(size=(N_TRAIN, D_IN))
    Y = X @ (W0 + delta) + noise * rng.normal(size=(N_TRAIN, D_OUT))
    Xt = rng.normal(size=(N_TEST, D_IN))
    Yt = Xt @ (W0 + delta)
    return W0, delta, X, Y, Xt, Yt


def fit_lora(W0, X, Y, rank):
    """Train only A and B, with B initialised at zero so the adapted model
    starts exactly at the base model (eq:lora-init)."""
    A = rng.normal(size=(D_IN, rank)) / np.sqrt(D_IN)
    B = np.zeros((rank, D_OUT))
    for _ in range(STEPS):
        pred = X @ (W0 + A @ B)
        G = 2.0 * (pred - Y) / len(X)          # dL/dpred
        GD = X.T @ G                            # dL/d(delta)
        gA, gB = GD @ B.T, A.T @ GD
        A -= LR * gA
        B -= LR * gB
    return A @ B


def fit_full(W0, X, Y):
    """No rank constraint: solve for the delta directly."""
    return np.linalg.lstsq(X, Y - X @ W0, rcond=None)[0]


def rel_err(pred, Y):
    return float(np.linalg.norm(pred - Y) / np.linalg.norm(Y))


def effective_rank(M, thresh=0.99):
    """How many singular values are needed to capture `thresh` of the energy --
    the rank the update actually used (eq:effective-rank)."""
    s = np.linalg.svd(M, compute_uv=False)
    e = np.cumsum(s ** 2) / np.sum(s ** 2)
    return int(np.searchsorted(e, thresh) + 1)


RANKS = (1, 2, 4, 8, 16, 32)
TRUE = (2, 8, 32)

print(f"{D_IN}x{D_OUT} layer. The target differs from the base by a delta of "
      f"known rank.\n")
print(f"{'true rank':>10}{'':>3}" + "".join(f"{'LoRA r=' + str(r):>12}"
                                            for r in RANKS)
      + f"{'full FT':>10}")
print("-" * 92)

for tr in TRUE:
    W0, delta, X, Y, Xt, Yt = make_problem(tr)
    row = []
    for r in RANKS:
        d = fit_lora(W0, X, Y, r)
        row.append(rel_err(Xt @ (W0 + d), Yt))
    dfull = fit_full(W0, X, Y)
    ef = rel_err(Xt @ (W0 + dfull), Yt)
    print(f"{tr:>10}{'':>3}" + "".join(f"{v:>12.4f}" for v in row)
          + f"{ef:>10.4f}")

print(f"\n\nWhat rank did an UNCONSTRAINED fine-tune actually use?\n")
print(f"{'true rank of task':>19}{'effective rank of':>22}{'ratio':>9}")
print(f"{'':>19}{'the fitted delta':>22}{'':>9}")
print("-" * 50)
for tr in TRUE:
    W0, delta, X, Y, Xt, Yt = make_problem(tr)
    dfull = fit_full(W0, X, Y)
    er = effective_rank(dfull)
    print(f"{tr:>19}{er:>22}{er / tr:>9.1f}x")

print("""
Read each row of the first table left to right and the knee is unmistakable. For
a task whose true update has rank 2, LoRA at rank 1 is poor and rank 2 is already
at the floor -- adding rank beyond that buys nothing, because there is nothing
left to represent. For the rank-32 task, every LoRA rank below 32 leaves a
residual that no amount of training removes.

That is eq:lora-parameterisation behaving exactly as claimed, and it makes the
central point sharply: rank is not a quality dial. It is a CAPACITY limit. Below
the task's intrinsic rank the adapter cannot express the required update, and the
error that remains is not an optimisation failure that more steps would fix -- it
is the distance from the true delta to the nearest rank-r matrix, which is
determined by the task's singular values (eq:eckart-young).

The full fine-tuning column is the control: unconstrained, it reaches the noise
floor on every task, because it has no capacity limit to run into.

Now the second table, which is the more useful direction. Given an unconstrained
fine-tune, how many singular values does the resulting update actually need? For
these synthetic tasks the answer tracks the true rank closely, which is the
expected result and confirms the measurement works.

The reason that matters is what it licenses in practice. The effective rank of a
real fine-tuning delta is measurable the same way: fine-tune once without a rank
constraint, take the SVD of the weight change, and read off how many singular
values carry the energy. That number is the rank your adapter needs, and it is a
property of YOUR task rather than a hyperparameter to be guessed.

Which reframes the usual advice. "Try rank 8, then 16, then 32" is a search over
a quantity that can be measured directly, and the measurement costs one run that
you would arguably want anyway as a full-fine-tuning baseline.

One caution before generalising from this table. These deltas are exactly low
rank by construction, so the knee is sharp. A real adaptation delta has a decaying
spectrum rather than a hard cutoff, so the curve is a gentle bend instead of a
corner, and the choice of threshold in the effective-rank calculation matters.
The shape of the argument survives; the crispness does not.""")
```

The first listing shows what rank *is*. The second measures what choosing it
costs, in both directions at once.

```python {tier=A name=learns-less-forgets-less}
"""LoRA learns less and forgets less. Both halves, from one sweep.

cite:biderman2024loralearnsless is the controlled comparison the folklore needed.
The finding is not that LoRA matches full fine-tuning, and not that it is worse.
It is a TRADE with a single mechanism behind both halves: LoRA constrains how far
the weights can move, so it captures less of the new task AND disturbs less of
the old one (eq:rank-constrains-movement).

This listing measures both on one sweep. A base model is optimal for task A; it
is then adapted to task B at a range of LoRA ranks and with an unconstrained
fine-tune, and BOTH tasks are evaluated after. Task B's ideal update has a
decaying spectrum rather than a hard rank, which is what a real adaptation looks
like -- so there is no rank at which the trade disappears.
"""
import numpy as np

rng = np.random.default_rng(151)

D = 96
N, STEPS, LR = 5000, 700, 0.05


def spectrum_delta(decay=1.0):
    """An update whose singular values decay smoothly: no hard rank, so every
    additional rank captures a little more and moves a little further."""
    U, _ = np.linalg.qr(rng.normal(size=(D, D)))
    V, _ = np.linalg.qr(rng.normal(size=(D, D)))
    s = 1.0 / (1.0 + np.arange(D)) ** decay
    s = s / s[0] * 1.1
    return U @ np.diag(s) @ V.T


W_A = rng.normal(size=(D, D)) / np.sqrt(D)          # base model: optimal for A
DELTA = spectrum_delta(decay=1.0)
W_B = W_A + DELTA                                    # target for task B

X_B = rng.normal(size=(N, D)); Y_B = X_B @ W_B
X_A = rng.normal(size=(N, D)); Y_A = X_A @ W_A


def rel(pred, Y):
    return float(np.linalg.norm(pred - Y) / np.linalg.norm(Y))


def fit_lora(rank):
    A = rng.normal(size=(D, rank)) / np.sqrt(D)
    B = np.zeros((rank, D))
    for _ in range(STEPS):
        G = 2.0 * (X_B @ (W_A + A @ B) - Y_B) / N
        GD = X_B.T @ G
        gA, gB = GD @ B.T, A.T @ GD
        A -= LR * gA
        B -= LR * gB
    return A @ B


def fit_full():
    return np.linalg.lstsq(X_B, Y_B - X_B @ W_A, rcond=None)[0]


RANKS = (1, 2, 4, 8, 16, 32, 64)

print(f"{D}x{D} layer. Base model is exact on task A. Task B's ideal update has")
print("a decaying spectrum, so no finite rank captures all of it.\n")
print(f"{'adaptation':>14}{'trainable':>12}{'task B':>10}{'task A':>10}"
      f"{'update':>10}{'captured':>11}")
print(f"{'':>14}{'params':>12}{'error':>10}{'error':>10}{'norm':>10}"
      f"{'of delta':>11}")
print("-" * 68)

rows = {}
full_norm = np.linalg.norm(DELTA)
for r in RANKS:
    d = fit_lora(r)
    b = rel(X_B @ (W_A + d), Y_B)
    a = rel(X_A @ (W_A + d), Y_A)
    rows[r] = (b, a, float(np.linalg.norm(d)))
    print(f"{'LoRA r=' + str(r):>14}{2 * D * r:>12,}{b:>10.4f}{a:>10.4f}"
          f"{np.linalg.norm(d):>10.3f}{np.linalg.norm(d)/full_norm:>11.2f}")

dfull = fit_full()
bf = rel(X_B @ (W_A + dfull), Y_B)
af = rel(X_A @ (W_A + dfull), Y_A)
rows["full"] = (bf, af, float(np.linalg.norm(dfull)))
print(f"{'full FT':>14}{D * D:>12,}{bf:>10.4f}{af:>10.4f}"
      f"{np.linalg.norm(dfull):>10.3f}{np.linalg.norm(dfull)/full_norm:>11.2f}")

r1, r64, fl = rows[1], rows[64], rows["full"]
print(f"""
Read the two error columns together, because reading either alone produces a
wrong conclusion.

Down the task-B column, error falls monotonically with rank: {r1[0]:.4f} at rank
1 to {r64[0]:.4f} at rank 64, and {fl[0]:.4f} unconstrained. LoRA LEARNS LESS,
and it learns less by an amount that shrinks as rank grows but never reaches
zero, because task B's ideal update has a decaying spectrum and any finite rank
truncates it (eq:eckart-young).

Down the task-A column, error RISES with rank, in the same order: {r1[1]:.4f} at
rank 1 to {r64[1]:.4f} at rank 64 and {fl[1]:.4f} unconstrained. LoRA FORGETS
LESS, and it forgets less for exactly the same reason it learns less.

That is the whole finding, and the two halves are not independent observations
that happen to point the same way. They are one mechanism seen twice, and the
update-norm column is the mechanism: {r1[2]:.3f} at rank 1 rising to
{fl[2]:.3f} unconstrained. Rank bounds how far the weights can travel from the
base model (eq:rank-constrains-movement), and how far they travel determines both
how much of the new task they can reach and how much of the old one they disturb.

So "is LoRA as good as full fine-tuning?" is the wrong question, because it has
two answers pointing in opposite directions. The right question has two halves
that can be asked separately: how much NEW capability does this task require, and
how much OLD capability must survive?

That reframing is what makes the choice decidable. A task needing a large,
genuinely novel capability wants rank -- or full fine-tuning -- and will pay in
forgetting. A task that adjusts style or format on a model whose general ability
must be preserved wants low rank, and the capability it gives up was capability it
did not need. The two are different points on one curve rather than competing
techniques.

Note the last column, which prices the parameter argument honestly. Rank 64 has
{2 * D * 64 / (D * D):.1f} times the trainable parameters of a full fine-tune of
this layer, because 2*D*r exceeds D*D once r passes D/2. LoRA's parameter saving
is real at small rank and evaporates at large rank, so "10,000x fewer parameters"
is a statement about a particular rank on a particular model shape rather than a
property of the method. If your task needs high rank, LoRA is not saving you
much, and the choice should be made on forgetting instead.""")
```

## 9. Practical Example

**Rank is a wall, not a knob.** For a task whose update has rank 2: LoRA at rank 1
scores **0.4009**, at rank 2 scores **0.0013**, and higher ranks buy nothing. For
rank 8: **0.3358** at $r=4$, **0.0024** at $r=8$. For rank 32: **0.2671** at
$r=16$, **0.0046** at $r=32$.

**The knee lands exactly at the task's intrinsic rank, every time.**
{{eq:eckart-young}} explains why. {{eq:capacity-floor}} gives the practical
consequence: **below the wall, more steps and more data cannot help.** The
leftover error is the distance to the nearest rank-$r$ matrix, not a gap that
better training could close.

**And you can measure the rank instead of guessing it.** From one fine-tune with
no rank limit, the effective rank of the resulting delta comes out at **2, 8 and
30**, against true ranks of 2, 8 and 32. "Try 8, then 16, then 32" is a search
over a quantity that {{eq:effective-rank}} computes directly, from a run you want
anyway as a baseline.

> **IMPORTANT:** These deltas are exactly low rank by construction, so the knee
> is a sharp corner. A real adaptation delta has a *decaying* spectrum, so the
> curve is a gentle bend, and the threshold you choose in {{eq:effective-rank}}
> matters. **The shape of the argument survives. The sharpness does not.** That is
> exactly why the second listing uses a decaying spectrum.

**The trade: both halves, one sweep.** Task-B error falls **0.0890 → 0.0155 →
0.0000** as the rank goes 1 → 64 → unconstrained. Task-A error rises **0.1110 →
0.1421 → 0.1430** over the same sweep.

**These are not two findings.** The update-norm column is the mechanism: **1.100 →
1.398 → 1.406**, tracking both. {{eq:rank-constrains-movement}} limits the
distance travelled. {{eq:eckart-young}} makes new-task error go down as that
distance grows. {{eq:forgetting-quadratic}} makes old-task damage go up as it
grows. Together, that is {{eq:learns-less-forgets-less}}.

**So "is LoRA as good as full fine-tuning?" has two answers that point opposite
ways.** The version you can decide splits into two questions: *how much new
capability does this task need*, and *how much old capability must survive*. A
task adding a new skill wants rank, and pays in forgetting. A task adjusting style
on a model whose general ability matters wants a low rank, and gives up only
ability it did not need.

**And here is the parameter argument, priced honestly.** At $D = 96$, rank 64
uses **12,288 trainable parameters, against a full fine-tune's 9,216**. That is
**1.33× in the wrong direction**, because {{eq:lora-crossover}} puts the
crossover at $r = D/2$. In a real transformer $D$ is in the thousands, so typical
ranks sit far below it and the saving is huge. **But "10,000× fewer parameters" is
a statement about $r/D$, not about the method.** A task that needs a high
effective rank has already lost that argument.

## 10. Production Considerations

**Measure the effective rank once** ({{eq:effective-rank}}) instead of sweeping
over it, if you can afford one run with no rank limit.

**Learn to recognise the capacity floor** ({{eq:capacity-floor}}). A plateau that
ignores steps, data and learning rate means: raise the rank. A slow descent means:
train longer. **The two look different, and telling them apart tells you what to
do.**

**Spread rank across more matrices instead of piling it into one.** The floor
applies to each matrix separately.

**Keep $\alpha$ in proportion to $r$** ({{eq:lora-scaling}}). Otherwise every
change of rank silently changes the size of the update.

**Always evaluate the base task after adapting.** {{eq:learns-less-forgets-less}}
guarantees you moved it. Only measurement tells you how much.

**Check {{eq:lora-crossover}} before going above $r = D/2$** for any matrix.

**Merge the adapter in when you serve a single adapter** ({{eq:lora-merge}}). It
is free. Do not assume the zero-delay property holds on a server running many
adapters.

**Store each adapter with the exact identity of its base model.** A delta only
makes sense relative to the $W_0$ it was trained on.

## 11. Common Mistakes

**Saying "the weights are low rank".** The claim is about the *update*.

**Treating rank as a quality dial**, and sweeping it blindly.

**Training through a capacity floor**: adding steps to a problem that is built
into the structure.

**Tuning $\alpha$ separately from $r$.**

**Not evaluating the base task after adapting.**

**Piling a high rank into one matrix** instead of spreading it out.

**Quoting the parameter saving without the rank.** The saving is a ratio, not a
fixed property.

**Assuming LoRA is simply safer.** It forgets less *and* learns less. Both come
from the same limit.

## 12. Failure Modes

**Capacity floor.** Symptom: the loss levels off above the target and nothing
moves it. Cause: {{eq:capacity-floor}}. Fix: raise the rank, or spread it across
more matrices.

**Silent forgetting.** Symptom: the adapted model is worse at things nobody
evaluated. Cause: {{eq:forgetting-quadratic}}. Only measurement finds it.

**Rank/alpha coupling.** Symptom: changing the rank breaks a recipe that used to
work. Cause: {{eq:lora-scaling}} was not applied.

**Adapter/base mismatch.** Symptom: an adapter produces nonsense on a base model
that looks like the right one. Cause: a different checkpoint, a different
quantisation, or a different tokeniser.

**Stacked fine-tune collapse.** Symptom: the second adapter damages the model much
more than the first did. Cause: the base is no longer at a minimum of the old
loss, so the linear term in {{eq:forgetting-quadratic}} is no longer zero.

**Surprise cost at high rank.** Symptom: LoRA training uses more memory than
expected. Cause: {{eq:lora-crossover}}.

## 13. Alternatives

| Alternative | Trades | When |
|---|---|---|
| full fine-tuning | forgetting, cost, model copies | maximum new capability required |
| adapters ({{cite:houlsby2019adapters}}) | inference latency | multi-task serving with modules |
| prefix tuning ({{ch:ft-qlora-peft}}) | capacity | very light adaptation, tiny footprint |
| QLoRA ({{ch:ft-qlora-peft}}) | numerical headroom | when memory is the binding constraint |
| higher rank on fewer matrices | coverage | rarely correct |
| EWC-style regularisation ({{cite:kirkpatrick2017ewc}}) | complexity | when forgetting must be controlled directly |

**The last row is worth a note, because it is the honest comparison.** LoRA limits
forgetting by limiting *all movement*. EWC limits it by penalising movement in the
directions that matter. EWC is better aimed, and much less used, because LoRA's
protection comes free.

## 14. Evaluation

**Report the rank and which matrices you adapted.** Otherwise nobody can
reproduce the result.

**Report base-task performance next to target-task performance.** A LoRA result
with no measurement of forgetting is half a result.

**Report the effective rank** of the learned delta when you can. It tells you
whether the rank you chose was actually the limit.

**Compare at equal numbers of trainable parameters** when the point is
efficiency. Compare at equal *quality* when the point is forgetting. These are
different experiments.

**Tell a capacity floor apart from under-training** before you conclude anything
about the method.

## 15. Advanced Concepts

**Rank as a regulariser.** {{maturity:MATURE}}
{{eq:rank-constrains-movement}} makes LoRA a limit on what the model can learn
(its *hypothesis class*). So it should behave like regularisation, and it does:
better generalisation on small data, worse fit on large data. **That is the same
trade that {{ch:mm-vit}}'s {{eq:prior-as-data}} described, one part earlier.**

**Adaptive and per-layer rank.** {{maturity:EMERGING}} Different layers have
different effective ranks. So a single $r$ for all layers is too generous in some
places and too tight in others. Setting the rank per layer from its measured
spectrum is simple to do, yet uncommon.

**The delta as an object.** {{maturity:MATURE}}
{{eq:lora-merge}} means adaptation produces something you can store, add and
subtract. That is the starting point of {{cite:ilharco2023taskarithmetic}} and
the subject of {{ch:ft-merging}}. **Fine-tuning becomes a kind of editing.**

**Retention is what LoRA is really selling.** {{maturity:EMERGING}}
{{cite:biderman2024loralearnsless}} turns the usual pitch upside down. People buy
LoRA for the memory saving. They should buy it for how much of the old ability it
keeps. For a model whose general ability *is* the product, that order matters.

**Starting at the identity is an idea that keeps coming back.**
{{maturity:ESTABLISHED}} The zero-initialised $B$ in {{eq:lora-init}} is
{{ch:mm-classification}}'s {{eq:identity-is-default}} again: **make "do nothing"
the default, and let the optimiser choose to move away from it.** The same idea
produced residual connections. It is worth recognising as a design pattern, not as
two coincidences.

## 16. Connection to Previous Chapters

This chapter lowers the fixed cost in {{ch:ft-when}}'s {{eq:adaptation-tco}}. And
{{eq:learns-less-forgets-less}} shows that the discount is not free, which is why
the second condition of {{eq:fine-tuning-decision}} is unchanged.
{{ch:ft-sft}}'s training loop is the same. The only difference is which
parameters receive gradients. {{ch:math-eigen}}'s SVD is the tool for both
{{eq:eckart-young}} and {{eq:effective-rank}}.
{{ch:mm-classification}}'s {{eq:identity-is-default}} is {{eq:lora-init}} in a
different setting. {{ch:mm-vit}}'s {{eq:prior-as-data}} is
{{eq:rank-constrains-movement}} seen as regularisation.
Looking ahead: {{ch:ft-qlora-peft}} makes the base model cheaper to hold in
memory, {{ch:ft-training-config}} measures the forgetting this chapter puts limits
on, and {{ch:ft-merging}} does arithmetic on the delta.

## 17. Exercises

1. Derive {{eq:lora-crossover}}. Compute the crossover rank for a
   $4096 \times 4096$ matrix.
2. Explain why {{eq:lora-init}} sets $B = 0$ and $A$ random, rather than the
   other way round, or both zero.
3. Use {{eq:eckart-young}} to predict the relative error at $r=4$ for a rank-8
   delta whose singular values are all equal. Compare it with the measured
   0.3358.
4. In `low-rank-hypothesis`, change the effective-rank threshold from 0.99 to
   0.90. How do the recovered ranks change? What does that tell you about choosing
   $r$ in practice?
5. In `learns-less-forgets-less`, set the spectrum decay to 2.0 (faster decay).
   Does the trade curve get steeper or flatter, and why?
6. Add an EWC-style penalty on the size of the update to the same listing. Can you
   get rank-64 learning with only rank-8 forgetting?
7. Derive {{eq:forgetting-quadratic}}. State what changes when the base model is
   itself a fine-tune.
8. For a model you use: fine-tune one layer with no rank limit, take the SVD of
   the delta, and report the effective rank at thresholds 0.9, 0.95 and 0.99.

## 18. Interview Questions

1. State the low-rank hypothesis precisely. What exactly is low rank?
2. Why is $B$ initialised at zero?
3. What does the rank actually limit?
4. Your LoRA run levels off above the target. How do you tell a capacity floor
   from under-training?
5. How would you choose the rank without a sweep?
6. Does LoRA match full fine-tuning? Answer carefully.
7. What is the single mechanism behind "learns less and forgets less"?
8. When does LoRA stop saving parameters?
9. Why can a LoRA adapter be merged in with no inference cost, and when can it
   not?
10. Why does stacking fine-tunes damage the model faster than the first one
    suggests?

## 19. Research Questions

1. You can measure {{eq:effective-rank}} for each layer. Does setting each layer's
   rank from its measured spectrum beat a single rank for all layers, at the same
   total budget? By how much?
2. {{eq:forgetting-quadratic}} assumes the base is at a minimum. How does the
   forgetting curve change for models that have already been fine-tuned? Does
   that explain the damage seen from stacked adapters?
3. LoRA limits movement equally in all directions (*isotropically*). EWC limits
   it according to how much each direction matters. Is there a cheap
   approximation to the importance-weighted limit that keeps LoRA's low memory
   use?
4. The shape of the trade curve in {{eq:learns-less-forgets-less}} depends on the
   task's spectrum. Can you predict a good operating point from that spectrum
   before training?
5. Real deltas have decaying spectra. What sets the rate of decay? Does it relate
   to how "new" a task is compared with pretraining?

## 20. Chapter Summary

**The low-rank hypothesis is about the update, not the weights.** Adapting a
pretrained model needs movement in only a few directions. So
{{eq:lora-parameterisation}} writes $\Delta W = BA$, with $B$ starting at zero.
That is {{eq:lora-init}}. It makes the adapted model start exactly at the base
model, and it is {{ch:mm-classification}}'s "identity as default" idea in a new
setting.

**Rank is a capacity limit, not a quality dial.** The measured knees land exactly
at each task's intrinsic rank: 0.4009 → **0.0013** across $r=1\to2$ for a rank-2
task, and 0.3358 → **0.0024** across $r=4\to8$ for a rank-8 one.
{{eq:capacity-floor}} turns this into something you can act on. **A plateau that
ignores steps, data and learning rate is a rank problem**, and it looks different
from under-training.

**And you can measure the rank instead of guessing it.** {{eq:effective-rank}} on
an unconstrained delta recovered 2, 8 and 30, against true ranks of 2, 8 and 32,
from one run you want anyway.

**LoRA learns less and forgets less, and that is one mechanism, not two.**
Task-B error fell **0.0890 → 0.0155** as rank rose, while task-A error rose
**0.1110 → 0.1421**. Both tracked the size of the update, **1.100 → 1.398**.
{{eq:rank-constrains-movement}} limits the distance travelled.
{{eq:eckart-young}} makes new-task error fall as that distance grows, and
{{eq:forgetting-quadratic}} makes old-task damage rise. **No rank gives you one
without the other.**

**So "is LoRA as good as full fine-tuning?" has two answers that point opposite
ways.** The useful version splits in two: how much *new* capability you need, and
how much *old* capability must survive. A new skill wants rank and pays in
forgetting. A style adjustment on a generally capable model wants a low rank, and
gives up nothing it needed.

**And the headline parameter saving is a ratio, not a property.**
{{eq:lora-crossover}} puts the crossover at $r = D/2$. The measurement shows rank
64 on a 96-wide layer costing **1.33× a full fine-tune**. Real transformers are
thousands wide, so typical ranks save a huge amount. **But a task that needs a
high effective rank has already lost the efficiency argument, and should be
decided on forgetting instead.**

That is {{cite:biderman2024loralearnsless}}'s reversal, and it is the thing to
take away: **people buy LoRA for the memory saving, but they should buy it for
how much it keeps.**

## 21. Further Reading

Read {{cite:hu2021lora}} for the method. Read its Section 4.2, on which matrices
to adapt. In practice it matters more than the rank discussion that everyone
quotes.
Read {{cite:biderman2024loralearnsless}} straight after, as the controlled
comparison. The measured gap in rank between full fine-tuning and typical LoRA
settings is what explains both halves of the trade.
Read {{cite:houlsby2019adapters}} for the method LoRA replaced, and for what the
zero-delay property of {{eq:lora-merge}} was competing against.
Read {{cite:kirkpatrick2017ewc}} for forgetting tackled directly, rather than as
a side effect. The comparison makes clearer what LoRA is really doing.
Read {{cite:ilharco2023taskarithmetic}} for what becomes possible once the update
is an object you can handle. {{ch:ft-merging}} develops this.
Read {{cite:zhou2023lima}} as a reminder: if a thousand examples are enough, the
rank needed is probably small.
