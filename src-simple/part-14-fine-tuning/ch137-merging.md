---
id: ft-merging
number: 137
part: XIV
tier: full
status: draft
requires: [ft-training-config, ft-lora, ft-qlora-peft, dl-initialization]
provides: [linear-mode-connectivity, shared-base-precondition, task-arithmetic,
           conflict-governs-merging, merge-scale-coefficient, soup-versus-merge,
           distillation-as-transfer]
citations: [wortsman2022modelsoups, ilharco2023taskarithmetic, yadav2023ties,
            hinton2015, hu2021lora]
---
## 1. Learning Objectives

By the end of this chapter you will be able to:

- State the precondition for *merging* in practical terms, and recognise the three
  ways it gets broken. Merging means combining two trained models into one by
  doing arithmetic on their weights.
- Tell a **model soup** from a **task merge**. They share a name and almost nothing
  else.
- Predict how well a merge will work from a property of the tasks that you can
  measure before you merge.
- Explain why no combining rule can fix tasks that truly conflict.
- Place *distillation* correctly, as the technique for the cases merging cannot
  reach. Distillation means training a new model to copy the behaviour of others.

## 2. Why This Matters

{{ch:ft-training-config}} ended with a way out: if the exchange rate between new
and old skill is unacceptable, keep two models. **This chapter asks whether you can
put them back together.** It is the part of the fine-tuning literature with the
most folklore around it.

{{cite:wortsman2022modelsoups}} reported that averaging fine-tuned models gives
something better than any of them. That has no right to work. A network computes
exactly the same function if you shuffle the order of its hidden units (this is
called *permuting* them). So two networks trained separately store the same
feature in different positions. Averaging them then puts the feature nowhere. It
is like averaging two filing cabinets where each person filed "invoices" in a
different drawer.

**It works because of a precondition that gets lost when people retell the
result.** {{sec:9-practical-example}} measures both sides. Fine-tunes that start
from a **shared base** merge to a joint loss of **0.1997**. Models trained from
**independent initialisations** (different random starting weights) merge to
**0.3869**. That is **1.9× worse**, with the same tasks, the same architecture and
the same budget.

**The sharper clue is where each best point sits.** Here α is the mixing weight:
how much of each model goes into the blend. The shared-base optimum is at
$\alpha = 0.5$, a real half-and-half mix. The independent optimum is at
$\alpha = 0.875$, which is almost entirely one model. **That is what a failed
merge looks like. It is not an error message. It is a best point that quietly
turns into "do not merge".**

**Then comes the number that makes merging worth a whole chapter.** The shared-base
merge reaches **0.1997**. A model *trained on both tasks together* reaches
**0.1851**. So the merge is **within 8%**, and it costs only a weighted sum of two
checkpoints you already had.

**And there is a limit, found by a controlled sweep.** The tasks were built to
range from closely related (ρ = 0.9) to directly opposed (ρ = −0.9). Here ρ is a
correlation: positive means the tasks pull the same way, negative means opposite
ways. Merge quality runs **0.0515 → 0.4208**, an **eightfold** worsening. Meanwhile
each specialist model stays flat at **0.0155 → 0.0156.**

**How well a merge works depends on whether the tasks agree, and on nothing else
you control.**

{{maturity:MATURE}} Weight averaging, task arithmetic.
{{maturity:EMERGING}} Merging as a routine step before deployment.
{{maturity:ESTABLISHED}} Distillation.

## 3. Prerequisites

{{ch:ft-training-config}} explains why you might end up with two models instead of
one. {{ch:ft-lora}} treats the *delta* (the change a fine-tune makes to the
weights) as an object you can store and add ({{eq:lora-merge}}). This chapter takes
that idea seriously. {{ch:ft-qlora-peft}} gives {{eq:qlora-forward}}, which ties an
adapter to its exact base. Here that becomes a rule for merging.
{{ch:dl-initialization}} explains why two runs of the same architecture end up in
different places at all.

## 4. Intuitive Explanation

### The precondition, and why it is the whole story

Averaging two neural networks should be a disaster. *Permutation symmetry* means
two separately trained networks store the same features in different positions.
So averaging position by position mixes unrelated things.

**Fine-tuning from a shared base never leaves the region where the positions mean
the same thing.** Both fine-tunes stay in one low-loss *basin*, a valley in the
loss landscape. The straight line between them stays inside that valley too.

{{sec:9-practical-example}} measures the difference at **1.9×**. The shape of the
failure is the useful part. The independent merge's best point sits at one end of
the line. **When you ask the optimiser "how should I combine these?", it answers
"don't".**

> **So state the precondition in practical terms.** Merging works between models
> that **share an ancestor** and **have not moved far from it.**

### Three violations that look innocuous

- **Same architecture, different pretraining runs.** This is not a shared base. It
  is the most common violation, because the models look identical in every
  metadata field anyone checks.
- **A model fine-tuned twice in a row.** It has moved further than the merge
  assumes, so its delta is no longer small.
- **A quantised copy.** (*Quantising* stores weights in fewer bits to save memory.)
  {{ch:ft-qlora-peft}}'s {{eq:qlora-forward}} showed that an adapter is fitted to
  the *quantised* base. So merging across a change of precision means merging
  across different bases.

**Nearly every merge failure seen in practice is one of these.** It is rarely some
subtle flaw in the merging algorithm.

### Soup and merge are different techniques with one name

People often blur this difference, and it matters:

| | **Model soup** | **Task merge** |
|---|---|---|
| ingredients | same task, different hyperparameters | different tasks |
| what averaging does | cancels independent noise | combines skills |
| result vs ingredients | **better than each** | worse than each on its own task |
| why | variance reduction | one model instead of two |

**The headline result of {{cite:wortsman2022modelsoups}} is the first column.** The
measurement in this chapter is the second. The merged model is worse on task A than
model A, and worse on task B than model B. **Merging did not create a model better
at everything. It created one model instead of two, at a measured cost on each
task.**

Only the first is free. Quoting the first to justify the second is the most common
mistake in this area.

### What the merge is actually worth

The right comparison is not with the specialists. It is with **training one model
on both tasks**, because that is what a merge replaces.

**Merged: 0.1997. Trained together: 0.1851. Within 8%.** And the merge is
arithmetic that takes milliseconds on checkpoints you already have.

**So the case for merging is about cost, not quality.** If you were going to run
multi-task training anyway, run it. But if you have two fine-tunes and a serving
budget for only one model, the merge gets back most of what you would have got.

### Conflict is the limit, and it is measurable in advance

{{sec:9-practical-example}}'s second sweep builds pairs of tasks that range from
aligned to opposed:

```text
   relatedness   sign conflict   specialists   merged
   ───────────   ─────────────   ───────────   ──────
        +0.9          18.0%          0.0155    0.0515
        +0.5          19.4%          0.0160    0.1362
         0.0          26.8%          0.0160    0.2419
        -0.5          30.2%          0.0154    0.3521
        -0.9          26.2%          0.0156    0.4208
```

**The specialists column is flat.** Each task is just as easy to learn whatever the
other task is. **The merged column gets eight times worse.**

The reason is a hard limit, not a weak technique. **Suppose two tasks need the same
parameter to move in opposite directions. Then no combining rule can satisfy both,
because no single value satisfies both.** Averaging splits the difference and does
neither job. Picking a sign (a direction) does one job and drops the other. It is
like two people sharing a thermostat, one wanting the room cold and one wanting it
warm: setting it in between pleases neither.

### The diagnostic, with its limitation

The *sign-conflict rate* is a cheap early warning. It is the share of weights where
the two deltas point in opposite directions. You get it from an element-by-element
comparison of two tensors you already have. It **does** rise as the tasks become
more opposed (18.0% → 30.2%).

**But it is a loose measure.** It peaks at ρ = −0.5, not at −0.9. That happens
because counting disagreements weight by weight ignores **how much** each task
disagrees. A few large conflicts hurt more than many small ones.

> **Use it as a screen, not as a prediction.** A low conflict rate is good news you
> can act on. A high one means "look closer", not "give up".

### The negative result on TIES

{{cite:yadav2023ties}} proposes TIES, which adds two steps to fix exactly the
problems above. *Trimming* drops the small changes in each delta. *Sign election*
picks one direction per weight by majority. **In this experiment TIES loses to a
plain average at every conflict level.** It loses even where it should help most:
**0.5320 against 0.4208** at ρ = −0.9, with the scale setting tuned for both.

**That says something about the setting, not about the method.** Even at the
strongest opposition, the disagreement rate here is 30%. TIES was designed for a
setting with much more to work with: eight or more task vectors from a large model,
where deltas are sparse (mostly near zero) and pairwise conflicts pile up. **Two
dense deltas from a small network do not have enough conflict for a
conflict-fixing method to win back what trimming throws away.**

**What carries over is the diagnosis, not the cure.**

## 5. Formal Explanation

### 5.1 Linear mode connectivity

Take fine-tunes $\theta_A, \theta_B$ from a common $\theta_0$. Define the
*barrier*, how much the loss rises along the straight line between them:

$$ B = \max_{\alpha \in [0,1]} \mathcal{L}\big((1-\alpha)\theta_A + \alpha\theta_B\big) - \max\big(\mathcal{L}(\theta_A), \mathcal{L}(\theta_B)\big) $$ (eq:linear-mode-connectivity)

**{{eq:linear-mode-connectivity}} is small when the fine-tunes share a basin and
large when they do not.** A shared ancestor is what gives you the shared basin.
With $\|\theta_A - \theta_0\|$ and $\|\theta_B - \theta_0\|$ both small, the line
between them cannot leave the area around $\theta_0$.

### 5.2 Why permutation symmetry breaks independent merges

For a hidden layer with permutation $P$ (a reordering of its units),

$$ f_{\theta}(x) = f_{P\theta}(x) \quad \forall x $$ (eq:permutation-symmetry)

So the loss landscape has $H!$ equivalent copies of every minimum. (H! means H
factorial, a number that grows enormously fast.) Two independent runs land in
*different* copies with probability $\to 1$, and

$$ \tfrac{1}{2}\big(\theta + P\theta\big) \ne \text{any } P'\theta $$

**{{eq:permutation-symmetry}} is why averaging independent networks fails, and why
a shared base fixes it.** Fine-tuning does not reorder anything.

### 5.3 Task arithmetic

Write $\tau_i = \theta_i - \theta_0$ for the *task vector*, the change that
fine-tuning on task i made to the weights ({{cite:ilharco2023taskarithmetic}}):

$$ \theta_{\text{merged}} = \theta_0 + \lambda \sum_i \tau_i $$ (eq:task-arithmetic)

**In {{eq:task-arithmetic}}, $\lambda$ is a real hyperparameter, not a detail.**
Plain averaging is $\lambda = 1/n$. TIES's "disjoint mean" divides by the number of
tasks that *agree*, which is smaller. So it makes a bigger update at the same
nominal setting. If you compare merge methods at a fixed $\lambda$, you are really
comparing how well the scale happens to be tuned, not the methods. That is why the
measurement tunes $\lambda$ separately for each method.

### 5.4 Conflict bounds every method

Split each parameter's task vectors into parts that agree and parts that conflict.
For two tasks at parameter $j$:

$$ \text{agree}_j \iff \operatorname{sign}(\tau_{1j}) = \operatorname{sign}(\tau_{2j}) $$

Where the tasks agree, any sensible rule moves in the shared direction. Where they
conflict, **any** single value $v$ satisfies

$$ |v - \tau_{1j}| + |v - \tau_{2j}| \ge |\tau_{1j} - \tau_{2j}| $$ (eq:conflict-governs-merging)

with equality for any $v$ between them. **{{eq:conflict-governs-merging}} is a floor
no algorithm can go below.** The total distance from what the two tasks wanted is
at least the gap between them. The merging rule only decides how to share out that
distance.

Averaging shares it evenly. Sign election gives one task everything and the other
nothing. **Neither finds a value that satisfies both, because no such value
exists.**

### 5.5 What the merge is worth, formally

$$ \mathcal{L}_{\text{joint}} \;\le\; \mathcal{L}_{\text{merge}} \;\le\; \mathcal{L}_{\text{base}} $$ (eq:merge-bounds)

The measurement gives **0.1851 ≤ 0.1997 ≤ 0.8002.** The useful number is where in
that range the merge lands:

$$ \text{merge efficiency} = \frac{\mathcal{L}_{\text{base}} - \mathcal{L}_{\text{merge}}}{\mathcal{L}_{\text{base}} - \mathcal{L}_{\text{joint}}} = \frac{0.8002 - 0.1997}{0.8002 - 0.1851} = 97.6\% $$ (eq:merge-efficiency)

**{{eq:merge-efficiency}} is the number to report.** It prices the merge against
its real alternative, joint training, not against the specialists.

### 5.6 Distillation is the other direction

Merging combines weights. Distillation ({{cite:hinton2015}}) combines
*behaviour*. A student model learns to match the outputs of one or more teacher
models:

$$ \mathcal{L}_{\text{distil}} = \mathrm{KL}\big(p_{\text{teacher}}(\cdot \mid x)\,\|\,p_{\text{student}}(\cdot \mid x)\big) $$ (eq:distillation)

**{{eq:distillation}} has no shared-base precondition.** The student does not need
the same architecture, size or ancestor as its teachers. That is exactly the case
merging cannot handle. The price is that distillation needs *training* and *data*,
and a merge needs neither.

> **IMPORTANT:** When combining tasks, distillation also **has no conflict floor**
> of the kind in {{eq:conflict-governs-merging}}. The student can use *different
> parameters* for the two behaviours instead of forcing one parameter to serve
> both. So when the sign-conflict screen says the tasks are opposed,
> **distillation from both teachers is the technique that is not blocked.**

## 6. Mathematical Foundation

### 6.1 Why the failed merge's optimum sits at an endpoint

If the barrier {{eq:linear-mode-connectivity}} is large, the joint loss along the
line is roughly

$$ \mathcal{L}(\alpha) \approx (1-\alpha)\mathcal{L}_A + \alpha\mathcal{L}_B + B\cdot\alpha(1-\alpha) $$

Now minimise it. A best point in the middle exists only if $B$ is small compared
with the difference between the two ends. When $B$ is large, the minimum is **at
one end**. That matches the measured $\alpha = 0.875$, against the shared base's
$\alpha = 0.5$.

**So $\alpha^{*}$ is itself a diagnostic.** A best point in the middle means the
merge is combining. A best point at an end means it is just choosing one model.

### 6.2 Why soups improve and merges do not

Take $n$ models fine-tuned on the *same* task. Each one is the common best point
plus some independent random noise $\epsilon_i$:

$$ \operatorname{Var}\Big[\tfrac{1}{n}\sum_i \epsilon_i\Big] = \frac{\sigma^2}{n} $$ (eq:soup-variance)

**{{eq:soup-variance}} is ordinary variance reduction**, the same reason an average
of many measurements is more reliable than one. That is why a soup beats its
ingredients. For *different* tasks, the $\tau_i$ are not noise around one shared
best point. They are real signals pointing to different best points. Averaging
signals falls under {{eq:conflict-governs-merging}}, not {{eq:soup-variance}}.

**One name, two completely different mathematical situations.**

### 6.3 The conflict floor, quantified

Suppose two tasks conflict on a fraction $c$ of the parameters, with mean
separation $s$ on those parameters. Then the merged model's expected distance from
each task's best point is at least

$$ \mathbb{E}\|\theta_{\text{merge}} - \theta_i\| \;\gtrsim\; \sqrt{c}\;\frac{s}{2} $$

So, by {{ch:ft-lora}}'s {{eq:forgetting-quadratic}}, the loss penalty grows as
$c\,s^2/4$. **That is linear in how often the tasks conflict, and quadratic in how
strongly they disagree.** Double the strength of the disagreement and the penalty
goes up four times.

> **MATH NOTE:** That quadratic dependence on $s$ is why the sign-conflict *rate*
> is a loose proxy. It measures $c$ and ignores $s$. A merge with few but severe
> conflicts looks fine on the screen and does badly in reality. That is exactly the
> non-monotone pattern in the measurement: the highest conflict rate is at
> $\rho = -0.5$, but the worst merge is at $\rho = -0.9$.

## 7. Internal Mechanics

```mermaid {#fig:merge-decision caption="The decision procedure. Two screens run before any merging algorithm is chosen: a shared ancestor (without which the optimum degenerates to an endpoint) and task agreement (which bounds what any rule can achieve, per eq:conflict-governs-merging). Only after both pass does the choice of merging method matter, and it matters less than either screen."}
flowchart TB
    START["two fine-tuned models"] --> Q1{{"same base checkpoint,<br/>same precision,<br/>first fine-tune?"}}
    Q1 -->|no| SEP["keep separate,<br/>or distil from both"]
    Q1 -->|yes| Q2{{"sign agreement<br/>between the deltas?"}}
    Q2 -->|low| CONF["tasks are in tension:<br/>joint training, or<br/>decide which loses"]
    Q2 -->|high| MERGE["merge"]
    MERGE --> LAM["tune the scale<br/>coefficient lambda"]
    LAM --> CHK{{"is the optimum<br/>in the interior?"}}
    CHK -->|"at an endpoint"| SEP
    CHK -->|"interior"| DONE["ship one model"]
```

### 7.1 The methods, and how much they matter

| Method | Rule | When it is the right choice |
|---|---|---|
| uniform average | $\theta_0 + \frac{1}{n}\sum\tau_i$ | the default; hard to beat at small $n$ |
| task arithmetic | $\theta_0 + \lambda\sum\tau_i$ | same, with $\lambda$ tuned |
| weighted | per-task $\lambda_i$ | when tasks differ in importance |
| TIES | trim, elect, disjoint mean | many sparse deltas, high conflict |
| negation | $\theta_0 - \lambda\tau$ | removing a behaviour |

**The last row is the most under-used consequence of
{{eq:task-arithmetic}}.** If a delta is an object, then subtracting it means
something. You deliberately fine-tune *toward* a behaviour you do not want. Then
you subtract the resulting task vector. It is a strange but effective technique,
and every precondition in this chapter still applies to it.

### 7.2 The screens, in order

1. **Shared ancestor?** Same checkpoint, same precision, and this is the first
   fine-tune.
2. **Sign agreement?** One element-by-element comparison.
3. **Tune $\lambda$.** It is a real hyperparameter, and you cannot compare methods
   without tuning it.
4. **Is $\alpha^{*}$ in the middle?** A best point at an end means the merge
   failed.
5. **Report {{eq:merge-efficiency}}**, not the loss compared with the specialists.

### 7.3 When to distil instead

Distillation is the answer when a screen fails:

- **No shared ancestor.** For example, different model families, different
  pretraining, or a teacher model you only have access to through an API.
- **Real task conflict.** The student can give each task its own capacity, where a
  merge must force them to share.
- **You want a different size.** The student can be smaller, which no merge can
  achieve.

**The price is a training run and data**, which is exactly what merging avoids. So
the two complement each other. Merge when the screens pass, because it is free.
Distil when they fail, because nothing else works.

## 8. Implementation

```python {tier=A name=merging-needs-a-shared-base}
"""Merging works, and the precondition is not optional.

cite:wortsman2022modelsoups reported that averaging the weights of several
fine-tuned models produces a model better than any of them, which sounds like it
should not work. Averaging two neural networks is normally catastrophic: the same
function can be represented by permuting hidden units, so two independently
trained networks put the same feature in different places and their average puts
it nowhere.

The reason soups work is a precondition that gets dropped in retelling: the models
were fine-tuned FROM A SHARED BASE. That keeps them in one low-loss basin, where
the segment between them stays low-loss too (eq:linear-mode-connectivity).

This listing measures the barrier both ways -- shared base and independent
initialisation -- because the difference between them is the whole reason merging
is a technique rather than folklore.
"""
import numpy as np

rng = np.random.default_rng(223)

D, H, DO = 14, 48, 6
N = 2500


def init():
    return [rng.normal(size=(D, H)) / np.sqrt(D), np.zeros(H),
            rng.normal(size=(H, DO)) / np.sqrt(H), np.zeros(DO)]


def forward(p, X):
    h = np.tanh(X @ p[0] + p[1])
    return h, h @ p[2] + p[3]


def grad(p, X, Y):
    h, o = forward(p, X)
    d = 2 * (o - Y) / len(X)
    dh = d @ p[2].T * (1 - h ** 2)
    return [X.T @ dh, dh.sum(0), h.T @ d, d.sum(0)]


def mse(p, X, Y):
    return float(((forward(p, X)[1] - Y) ** 2).mean())


def fit(p, X, Y, steps, lr=0.01):
    p = [w.copy() for w in p]
    m = [np.zeros_like(w) for w in p]
    v = [np.zeros_like(w) for w in p]
    for t in range(steps):
        g = grad(p, X, Y)
        for i in range(4):
            m[i] = 0.9 * m[i] + 0.1 * g[i]
            v[i] = 0.999 * v[i] + 0.001 * g[i] ** 2
            p[i] -= lr * (m[i] / (1 - 0.9 ** (t + 1))) / (
                np.sqrt(v[i] / (1 - 0.999 ** (t + 1))) + 1e-8)
    return p


def lerp(pa, pb, a):
    return [(1 - a) * x + a * y for x, y in zip(pa, pb)]


W_PRE = rng.normal(size=(D, DO)) / np.sqrt(D)
W_A = rng.normal(size=(D, DO)) / np.sqrt(D)
W_B = rng.normal(size=(D, DO)) / np.sqrt(D)


def task(W, n, noise=0.12):
    X = rng.normal(size=(n, D))
    return X, np.tanh(X @ W) + 0.3 * X[:, :DO] + noise * rng.normal(size=(n, DO))


Xp, Yp = task(W_PRE, N)
Xa, Ya = task(W_A, N); Xa_t, Ya_t = task(W_A, 1500)
Xb, Yb = task(W_B, N); Xb_t, Yb_t = task(W_B, 1500)

# Shared base: one pretrained model, two fine-tunes.
BASE = fit(init(), Xp, Yp, 3000)
SA = fit(BASE, Xa, Ya, 900)
SB = fit(BASE, Xb, Yb, 900)

# Independent: two models trained on the same two tasks from scratch.
IA = fit(init(), Xa, Ya, 3000)
IB = fit(init(), Xb, Yb, 3000)

# The thing a merge is a cheap substitute for: one model trained on both tasks.
XJ = np.concatenate([Xa, Xb]); YJ = np.concatenate([Ya, Yb])
JOINT = fit(BASE, XJ, YJ, 1800)

ALPHAS = (0.0, 0.125, 0.25, 0.375, 0.5, 0.625, 0.75, 0.875, 1.0)

print(f"Interpolating between two fine-tunes. alpha=0 is model A, 1 is model B.\n")
print(f"{'alpha':>7}{'SHARED BASE':>34}{'INDEPENDENT INIT':>36}")
print(f"{'':>7}{'A loss':>11}{'B loss':>11}{'joint':>11}{'':>2}"
      f"{'A loss':>11}{'B loss':>11}{'joint':>11}")
print("-" * 77)

sh, ind = [], []
for a in ALPHAS:
    ps, pi = lerp(SA, SB, a), lerp(IA, IB, a)
    sv = (mse(ps, Xa_t, Ya_t), mse(ps, Xb_t, Yb_t))
    iv = (mse(pi, Xa_t, Ya_t), mse(pi, Xb_t, Yb_t))
    sh.append(sv); ind.append(iv)
    print(f"{a:>7.3f}{sv[0]:>11.4f}{sv[1]:>11.4f}"
          f"{(sv[0]+sv[1])/2:>11.4f}{'':>2}"
          f"{iv[0]:>11.4f}{iv[1]:>11.4f}{(iv[0]+iv[1])/2:>11.4f}")

joint = lambda v: (v[0] + v[1]) / 2
m_sh = min(sh, key=joint)
m_ind = min(ind, key=joint)
A_SH = ALPHAS[sh.index(m_sh)]
A_IND = ALPHAS[ind.index(m_ind)]
MID = len(ALPHAS) // 2
J_MULTI = (mse(JOINT, Xa_t, Ya_t), mse(JOINT, Xb_t, Yb_t))
J_BASE = (mse(BASE, Xa_t, Ya_t), mse(BASE, Xb_t, Yb_t))

print("")
print(f"{'one model that does both tasks':>34}{'A loss':>11}{'B loss':>11}"
      f"{'joint':>11}")
print("-" * 67)
for name, v in (("base model, no fine-tuning", J_BASE),
                ("merged, shared base", m_sh),
                ("merged, independent init", m_ind),
                ("trained jointly on both tasks", J_MULTI)):
    print(f"{name:>34}{v[0]:>11.4f}{v[1]:>11.4f}{joint(v):>11.4f}")
print(f"""
The alpha sweep says merging is possible at all. The summary table says what it
is worth.

Start with the sweep. Both columns move smoothly from one specialist to the other
-- there is no wall in the middle, which is already worth noting, because
averaging two neural networks has no right to work. A network's function is
unchanged by permuting its hidden units, so two independently trained networks
that compute similar things generally put those things in different coordinates,
and averaging coordinate-wise then averages unrelated features.

But compare the joint columns at the true midpoint, which is what "average the
two models" actually means. With a shared base, alpha=0.5 gives
{joint(sh[MID]):.4f}. With independent initialisation, {joint(ind[MID]):.4f} --
{joint(ind[MID])/joint(sh[MID]):.1f}x worse, on the same tasks, the same
architecture and the same budget.

Then look at where each column's BEST point sits, which is the sharper diagnostic.
The shared-base optimum is at alpha={A_SH}, in the interior, where the merge is
genuinely combining two models. The independent optimum is at alpha={A_IND},
essentially at an endpoint -- the best thing you can do with those two models is
to pick one and use it. That is what a failed merge looks like from the outside:
not an error, just an optimum that quietly degenerates to "do not merge".

That gap is the precondition, measured. Fine-tuning from a shared base never
leaves the region where the coordinates mean the same thing, so the segment
between two fine-tunes stays inside one low-loss basin
(eq:linear-mode-connectivity). Independent runs land in different basins that
happen to compute similar functions, and the straight line between them leaves
both.

So the precondition is operational rather than theoretical: merging works between
models that share an ancestor and have not travelled far from it. It is not a
general model-combination technique, and essentially every merge failure reported
in practice is a violation of that sentence rather than a subtlety of the merging
algorithm.

Three violations worth naming because they look innocuous. Two models of the same
architecture from different pretraining runs do not share a base. A model
fine-tuned twice in sequence has travelled further than the merge assumes. And a
quantised copy is not the same base as the original, which is
ch:ft-qlora-peft's adapter constraint arriving here in a new form.

Now the summary table, which prices the technique honestly.

The base model before any fine-tuning has a joint loss of {joint(J_BASE):.4f} --
the do-nothing baseline. The shared-base merge reaches {joint(m_sh):.4f}.
Training one model on both tasks together, which is what a merge is a cheap
substitute for, reaches {joint(J_MULTI):.4f}.

That is the number that makes merging worth a chapter. The merge is within
{joint(m_sh)/joint(J_MULTI)-1:.0%} of an actual multi-task training run, and it
cost a weighted sum over two checkpoints you already had. Not an approximation
that gets you most of the way with caveats -- {joint(m_sh)/joint(J_MULTI)-1:.0%},
for milliseconds of arithmetic.

Read the same numbers the other way and the limit is equally clear. The merged
model is worse on task A than model A and worse on task B than model B. Merging
did not produce a model better at everything; it produced ONE model instead of
two, at a measured cost on each.

That distinction matters because it is routinely blurred.
cite:wortsman2022modelsoups's headline -- a soup that beats every ingredient --
comes from averaging models fine-tuned on the SAME task with different
hyperparameters, where averaging cancels independent noise. Merging models
fine-tuned on DIFFERENT tasks combines skills and pays for it. Two techniques, one
name, and only the first is free.""")
```

The first listing shows when merging is possible. The second shows what limits
it.

```python {tier=A name=conflict-governs-merging}
"""What decides whether a merge works: how much the tasks disagree.

cite:ilharco2023taskarithmetic makes the fine-tuning delta an object you can add
and subtract. cite:yadav2023ties observes that adding several of them works less
well than it should, and names two mechanisms -- REDUNDANCY (most entries carry
no task information but dilute the average) and SIGN CONFLICT (where two tasks
want opposite movements, averaging produces something neither wanted). Its
remedy trims small entries, elects a sign per parameter, and averages only the
entries agreeing with it.

That is usually presented as a better averaging rule. This listing tests it as
what it actually is: a rule whose payoff is a function of how much your tasks
conflict. Task pairs are constructed with a controlled relationship, from nearly
aligned to directly opposed, and at each level the sign-disagreement rate and the
merge quality are both measured (eq:conflict-governs-merging).
"""
# --- setup, identical to the previous listing ------------------------
import numpy as np

rng = np.random.default_rng(223)

D, H, DO = 14, 48, 6
N = 2500


def init():
    return [rng.normal(size=(D, H)) / np.sqrt(D), np.zeros(H),
            rng.normal(size=(H, DO)) / np.sqrt(H), np.zeros(DO)]


def forward(p, X):
    h = np.tanh(X @ p[0] + p[1])
    return h, h @ p[2] + p[3]


def grad(p, X, Y):
    h, o = forward(p, X)
    d = 2 * (o - Y) / len(X)
    dh = d @ p[2].T * (1 - h ** 2)
    return [X.T @ dh, dh.sum(0), h.T @ d, d.sum(0)]


def mse(p, X, Y):
    return float(((forward(p, X)[1] - Y) ** 2).mean())


def fit(p, X, Y, steps, lr=0.01):
    p = [w.copy() for w in p]
    m = [np.zeros_like(w) for w in p]
    v = [np.zeros_like(w) for w in p]
    for t in range(steps):
        g = grad(p, X, Y)
        for i in range(4):
            m[i] = 0.9 * m[i] + 0.1 * g[i]
            v[i] = 0.999 * v[i] + 0.001 * g[i] ** 2
            p[i] -= lr * (m[i] / (1 - 0.9 ** (t + 1))) / (
                np.sqrt(v[i] / (1 - 0.999 ** (t + 1))) + 1e-8)
    return p


def lerp(pa, pb, a):
    return [(1 - a) * x + a * y for x, y in zip(pa, pb)]


W_PRE = rng.normal(size=(D, DO)) / np.sqrt(D)
W_A = rng.normal(size=(D, DO)) / np.sqrt(D)
W_B = rng.normal(size=(D, DO)) / np.sqrt(D)


def task(W, n, noise=0.12):
    X = rng.normal(size=(n, D))
    return X, np.tanh(X @ W) + 0.3 * X[:, :DO] + noise * rng.normal(size=(n, DO))


Xp, Yp = task(W_PRE, N)
Xa, Ya = task(W_A, N); Xa_t, Ya_t = task(W_A, 1500)
Xb, Yb = task(W_B, N); Xb_t, Yb_t = task(W_B, 1500)
# --- end of shared setup ---------------------------------------------

BASE = fit(init(), Xp, Yp, 3000)
W_1 = rng.normal(size=(D, DO)) / np.sqrt(D)
W_PERP = rng.normal(size=(D, DO)) / np.sqrt(D)


def paired_tasks(rho):
    """Task 2's target is correlated with task 1's at `rho`: +1 is the same
    task, 0 unrelated, -1 directly opposed."""
    W2 = rho * W_1 + np.sqrt(max(0.0, 1 - rho ** 2)) * W_PERP
    t1 = task(W_1, N) + task(W_1, 1200)
    t2 = task(W2, N) + task(W2, 1200)
    return t1, t2


def combine(deltas, do_trim, do_elect, keep=0.30):
    out = []
    for i in range(4):
        S = np.stack([d[i] for d in deltas])
        if do_trim:
            T = S.copy()
            for t in range(len(S)):
                a = np.abs(T[t])
                if a.size:
                    T[t] = np.where(a >= np.quantile(a, 1 - keep), T[t], 0.0)
            S = T
        if do_elect:
            sign = np.sign((S * (S != 0)).sum(0) + 1e-12)
            ok = (np.sign(S) == sign[None]) & (S != 0)
            n = ok.sum(0)
            C = np.where(n > 0, (S * ok).sum(0) / np.maximum(n, 1), 0.0)
        else:
            C = S.mean(0)
        out.append(C)
    return out


LAMS = (0.3, 0.5, 0.7, 0.85, 1.0, 1.2)


def best(deltas, tests, do_trim, do_elect):
    """Every merge method carries a scale coefficient. Comparing methods at a
    fixed one compares scale tuning rather than the methods."""
    C = combine(deltas, do_trim, do_elect)
    out = None
    for lam in LAMS:
        p = [b + lam * c for b, c in zip(BASE, C)]
        L = float(np.mean([mse(p, Xt, Yt) for Xt, Yt in tests]))
        if out is None or L < out:
            out = L
    return out


def disagreement(deltas):
    """Share of significant entries where the two tasks want opposite signs."""
    tot, bad = 0, 0
    for i in range(4):
        S = np.stack([d[i] for d in deltas])
        a = np.abs(S)
        if not a.size:
            continue
        big = (a >= 0.1 * a.max()).all(0)
        tot += big.sum()
        bad += ((np.sign(S[0]) != np.sign(S[1])) & big).sum()
    return bad / max(tot, 1)


RHOS = (0.9, 0.5, 0.0, -0.5, -0.9)
print(f"Two tasks fine-tuned from one base, merged. `rho` is how related the "
      f"two\ntasks are: +1 identical, 0 unrelated, -1 opposed.\n")
print(f"{'rho':>6}{'sign':>9}{'specialists':>13}{'average of':>13}"
      f"{'TIES':>9}{'better':>10}")
print(f"{'':>6}{'conflict':>9}{'on own task':>13}{'deltas':>13}{'':>9}"
      f"{'method':>10}")
print("-" * 60)

rows = {}
for rho in RHOS:
    (X1, Y1, X1t, Y1t), (X2, Y2, X2t, Y2t) = paired_tasks(rho)
    p1 = fit(BASE, X1, Y1, 900)
    p2 = fit(BASE, X2, Y2, 900)
    deltas = [[w - b for w, b in zip(p, BASE)] for p in (p1, p2)]
    tests = [(X1t, Y1t), (X2t, Y2t)]
    own = float(np.mean([mse(p1, X1t, Y1t), mse(p2, X2t, Y2t)]))
    avg = best(deltas, tests, False, False)
    ties = best(deltas, tests, True, True)
    cf = disagreement(deltas)
    rows[rho] = (cf, own, avg, ties)
    print(f"{rho:>6.1f}{cf:>9.1%}{own:>13.4f}{avg:>13.4f}{ties:>9.4f}"
          f"{('TIES' if ties < avg else 'average'):>10}")

hi, lo = rows[0.9], rows[-0.9]
mid = rows[0.0]
cf_max = max(rows[r][0] for r in RHOS)
print(f"""
Read the two right-hand columns down the page. The specialists column is the
control, and it is flat: {hi[1]:.4f} at rho=0.9 and {lo[1]:.4f} at rho=-0.9. Each
task is equally learnable regardless of what the other task is.

The merge column is not flat at all. Averaging two deltas from closely related
tasks reaches {hi[2]:.4f} -- close to the specialists, so the merge is nearly
free. Averaging two deltas from opposed tasks reaches {lo[2]:.4f}, an eightfold
degradation, on tasks that are individually just as easy.

That is the result, and it is a limit rather than a technique. Merge quality is
governed by how much the tasks AGREE about which way the weights should move.
Where two tasks require the same parameter to move in opposite directions, no
combining rule satisfies both, because no single value satisfies both. Averaging
splits the difference and implements neither; electing a sign implements one and
abandons the other. Both are honest answers to an impossible request
(eq:conflict-governs-merging).

The practical consequence is a question to ask before merging rather than after:
are these tasks compatible? A merge between two tasks that pull the same
direction is close to free and scales to many tasks. A merge between tasks in
genuine tension has a floor set by the tension, and no amount of merging-method
sophistication lowers it.

The sign-conflict column is the cheap proxy for that, and it is worth reporting
with its limitation. It does rise as the tasks become opposed -- {hi[0]:.1%} at
rho=0.9 against {cf_max:.1%} at its peak -- so it carries real signal for the
price of an elementwise comparison of two tensors you already have. But it is
loose: it peaks at rho=-0.5 rather than at rho=-0.9, because measuring
disagreement per-parameter ignores how MUCH each task disagrees, and a few large
conflicts hurt more than many small ones. Use it as a screen, not as a prediction.

Now the part that did not come out as expected, and is reported rather than tuned
away. TIES loses to a plain average at every conflict level here, including at
rho={-0.9} where it should have the most to fix: {lo[3]:.4f} against
{lo[2]:.4f}. Both were given a tuned scale coefficient, so this is not a
calibration artefact.

The reason is visible in the conflict column. Even at maximum opposition the
disagreement rate is only {cf_max:.1%}, and cite:yadav2023ties's setting has far
more to work with -- eight or more task vectors from a large model, where deltas
are sparse and pairwise conflicts accumulate across many pairs. Two dense deltas
from a small network do not present enough conflict for a conflict-resolution
mechanism to recover the signal that trimming discards.

TIES is a real improvement in the regime it was proposed for, and this experiment
is not in that regime. What transfers is the DIAGNOSIS rather than the remedy:
task conflict is the quantity that decides merging, it is measurable in advance,
and it bounds what any merging method can achieve.

So the rule to take away. Measure agreement between the deltas you intend to
merge, and treat a low value as information about the TASKS rather than as a
problem to be solved by a better merging rule. When tasks are in genuine tension
the honest options are to keep separate models, to train one model on both tasks
together, or to decide which task is served worse -- and the last of those is a
product decision that a merging algorithm should not be making silently.""")
```

## 9. Practical Example

**The precondition, measured.** Fine-tunes from a shared base merge to a joint
loss of **0.1997** at $\alpha = 0.5$. Models with independent starting weights
merge to **0.3869** at $\alpha = 0.5$. That is **1.9× worse**, with the same tasks,
architecture and budget.

**Where the best point sits is the sharper signal.** Shared base: in the middle, at
$\alpha = 0.5$. Independent: $\alpha = 0.875$, almost at one end. **The best thing
to do with those two models is to pick one.** {{eq:permutation-symmetry}} explains
why. {{sec:6-mathematical-foundation}} explains why a large barrier pushes the best
point to an end.

**What the merge is worth.** Base model with no fine-tuning: **0.8002.** Merged:
**0.1997.** Trained on both tasks together: **0.1851.** So
{{eq:merge-efficiency}} = **97.6%**. The merge gets 97.6% of the way to a full
multi-task training run, using only a weighted sum of checkpoints you already had.

> **IMPORTANT:** The merged model is still worse on task A than model A, and worse
> on task B than model B. **Merging bought one model instead of two, at a cost on
> each task.** It did not buy a model better at everything.
> {{cite:wortsman2022modelsoups}}'s stronger claim is about **soups**: the same
> task with different hyperparameters, where {{eq:soup-variance}} makes averaging
> pure variance reduction. **Two techniques, one name, and only the first is
> free.**

**Conflict is the limit.** Across tasks built from ρ = +0.9 to −0.9, the
specialists stay flat (**0.0155 → 0.0156**). The merge gets worse, **0.0515 →
0.4208**: eight times worse, on tasks that are each just as easy on their own.
{{eq:conflict-governs-merging}} sets the floor. Where two tasks want opposite
movements, no value satisfies both. The rule only decides how to share out the
failure.

**The sign-conflict screen works, but loosely.** It rises as tasks become more
opposed (**18.0% → 30.2%**). But it is **not monotone**: it peaks at ρ = −0.5,
while the worst merge is at ρ = −0.9. It counts conflicts and ignores their size,
and the loss penalty is **quadratic** in size. **Use it as a screen, not a
prediction.**

**And here is a negative result, reported rather than tuned away.** TIES lost to a
plain average at every conflict level here: **0.5320 against 0.4208** at the
strongest opposition, with $\lambda$ tuned for both. Even at ρ = −0.9 the
disagreement rate is only ~30%. {{cite:yadav2023ties}}'s setting has eight or more
sparse task vectors, with pairwise conflict piling up. **The method is right for
its setting, and this is not that setting. What carries over is the diagnosis, not
the cure.**

## 10. Production Considerations

**Check the shared ancestor.** Compare the checkpoint hash and the precision, and
check whether either model has been fine-tuned before. This catches most failures.

**Run the sign-agreement screen** before choosing a method. It is one
element-by-element comparison.

**Tune $\lambda$.** Comparing methods without it only compares how well the scale
was tuned.

**Check that $\alpha^{*}$ is in the middle.** A best point at an end means the
merge failed, whatever the loss says.

**Report {{eq:merge-efficiency}}**, measured against joint training rather than
against the specialists.

**Never merge across a change of quantisation** ({{eq:qlora-forward}}).

**Use a uniform average as the default.** For small $n$ it is hard to beat, and it
has no settings to tune beyond $\lambda$.

**When a screen fails, turn to distillation**, not to a cleverer merging rule.

## 11. Common Mistakes

**Quoting the soup result to justify a task merge.**

**Merging models from different pretraining runs** because the architecture
matches.

**Merging a QLoRA adapter into a base that is not quantised.**

**Comparing merge methods at a fixed $\lambda$.**

**Treating a best point at an end as a successful merge** with an unlucky weight.

**Using TIES on two dense deltas**, where it has nothing to fix.

**Expecting a merge to beat the specialists on their own tasks.**

**Answering high conflict with a better algorithm**, instead of with joint training
or separate models.

## 12. Failure Modes

**The merged model is worse than either input everywhere.** Cause: no shared base
({{eq:permutation-symmetry}}), or severe conflict
({{eq:conflict-governs-merging}}).

**The merge works for two tasks and collapses at five.** Cause: pairwise conflicts
pile up. This is the setting TIES was actually built for.

**The best $\lambda$ is at the edge of the range you searched.** Cause: the
combining rule's built-in scale differs from what you assumed. Widen the search
before you conclude anything.

**The merge succeeded in testing, but the model behaves oddly in production.**
Cause: the two tasks were tested separately. Nobody tested the merge on inputs that
need both tasks at once.

**A merge recipe that used to work stops working.** Cause: one input model is now a
second-generation fine-tune.

**The sign-agreement screen said fine, but the merge was poor.** Cause: few but
severe conflicts. The screen measures $c$, and the penalty scales with $c s^2$.

## 13. Alternatives

| Alternative | Trades | When |
|---|---|---|
| uniform average | quality on each task | screens pass; the default |
| task arithmetic with tuned $\lambda$ | a small sweep | same, slightly better |
| TIES ({{cite:yadav2023ties}}) | complexity | many sparse deltas, real conflict |
| joint multi-task training | a training run | the quality ceiling |
| separate models | serving cost | genuine conflict, both tasks matter |
| adapter switching ({{ch:ft-lora}}) | serving complexity | many tasks, one base |
| distillation ({{cite:hinton2015}}) | training run, data | no shared base, or conflict |

**The adapter row deserves emphasis.** Suppose both fine-tunes are LoRA adapters
on one base. Then you do not have to choose. {{ch:ft-lora}}'s {{eq:lora-merge}}
lets you either merge them *or* swap between them for each request. **Merging is a
decision you can put off.** That is a strong reason to keep adaptations as adapters,
even when you expect to merge them later.

## 14. Evaluation

**Report which base checkpoint and which precision** each input model used.

**Report the sign-agreement rate** between the deltas.

**Report $\lambda$ and $\alpha^{*}$**, and say whether the best point was in the
middle.

**Report {{eq:merge-efficiency}}** against joint training.

**Test on inputs that need both tasks**, not only on each task separately. A merge
can pass two separate tests and still fail where the tasks meet.

**Compare merge methods only at their own tuned $\lambda$.**

## 15. Advanced Concepts

**Lining up units before merging.** {{maturity:EMERGING}}
{{eq:permutation-symmetry}} is the obstacle for independent models, and in
principle you can remove it. Find the reordering that lines one network's units up
with the other's, then merge. This works, but it is expensive. It turns "merging
needs a shared base" from a hard rule into a question of cost.

**Negation as a way to edit skills.** {{maturity:EMERGING}}
{{eq:task-arithmetic}} with a negative coefficient removes a behaviour: you train
toward it and then subtract. It is the clearest proof that a delta is an object,
and every precondition here still applies.

**Conflict as a measure of task similarity.** {{maturity:EMERGING}} The
sign-agreement rate is a cheap measure of how related two tasks are, taken from the
models themselves. You can compute it without any human judgement about meaning.
**Its use as a general task-similarity measure is mostly unexplored.** This
chapter's warning still applies: it counts conflicts but does not measure how
severe they are.

**Merging instead of multi-task scheduling.** {{maturity:MATURE}}
{{eq:merge-efficiency}} at 97.6% says that, for compatible tasks, merging removes
the need to balance task mixtures during training. Where it applies, that is a big
practical simplification.

**Distillation as the general way to combine.** {{maturity:ESTABLISHED}}
{{eq:distillation}} has no shared-base precondition and no conflict floor. That is
because the student gives each behaviour its own capacity instead of forcing shared
values. **It is the technique that is never blocked, and it is never free.**

## 16. Connection to Previous Chapters

{{ch:ft-lora}}'s {{eq:lora-merge}} is this chapter's starting point: the delta as
an object you can store and add. Its ability to swap adapters is why merging can be
put off. {{ch:ft-qlora-peft}}'s {{eq:qlora-forward}} becomes a precondition for
merging: an adapter belongs to its base's precision.
{{ch:ft-training-config}} created the situation this chapter deals with. Its
{{eq:forgetting-quadratic}} supplies the quadratic penalty in
{{sec:6-mathematical-foundation}}'s conflict bound.
{{ch:ft-datasets}} and {{ch:ft-synthetic}} decide whether the two fine-tunes were
worth having in the first place.
Looking ahead: {{part:15}} quantises the merged result, {{part:23}} serves it, and
{{part:25}} evaluates it. That includes testing on the inputs where both tasks
meet, which is where merges fail.

## 17. Exercises

1. Explain {{eq:permutation-symmetry}}. Estimate how many equivalent minima a
   64-unit hidden layer has.
2. Derive the condition under which
   {{sec:6-mathematical-foundation}}'s interpolation minimum lies in the middle.
   Relate it to the measured $\alpha^{*} = 0.5$ against $0.875$.
3. Compute {{eq:merge-efficiency}} for a merge at 0.25, with the base at 0.90 and
   joint training at 0.20.
4. Prove {{eq:conflict-governs-merging}}. Say what it implies about *any* merging
   algorithm.
5. In `conflict-governs-merging`, add a third task. See whether pairwise conflicts
   pile up as predicted.
6. In the same listing, replace the sign-conflict measure with one weighted by the
   size of each conflict. Is it monotone in $\rho$?
7. Implement negation: fine-tune toward an unwanted behaviour, then subtract the
   task vector. What happens to the base capability?
8. For two adapters you have: compute the sign-agreement rate and predict whether
   merging will work. Then check.

## 18. Interview Questions

1. Why should averaging two neural networks fail, and why does it sometimes work?
2. State the precondition for merging in practical terms.
3. Name three ways of breaking the precondition that look harmless.
4. What is the difference between a model soup and a task merge?
5. Your merge's best interpolation weight is 0.95. What does that tell you?
6. What limits the quality of *any* merging algorithm?
7. Why is the sign-conflict rate a loose predictor?
8. What should you compare a merge against, and why not the specialists?
9. When is distillation the right answer instead?
10. Why can you put off merging if your fine-tunes are LoRA adapters?

## 19. Research Questions

1. Lining up units makes the shared-base precondition a matter of cost rather than
   an absolute rule. What are the real costs and benefits at the size of
   production models?
2. {{sec:6-mathematical-foundation}}'s bound predicts a $c\,s^2$ penalty. Does a
   conflict measure weighted by severity predict merge quality monotonically, where
   the simple count does not?
3. {{eq:merge-efficiency}} was 97.6% for two compatible tasks. How does it fall as
   you merge more tasks? Can you predict the fall from pairwise conflict?
4. Task negation changes behaviour without retraining. What are its limits, and can
   the removed skill be recovered?
5. Distillation has no conflict floor because the student gives each behaviour its
   own capacity. Is there a merging rule that does the same, for example by growing
   the model slightly instead of forcing shared values?

## 20. Chapter Summary

**Merging works because of a precondition, and the precondition is the whole
story.** Fine-tunes from a shared base merged to **0.1997**. Models with
independent starting weights merged to **0.3869**, which is **1.9× worse**. The
failed merge's best point sat at $\alpha = 0.875$, almost at one end. **A failed
merge is not an error. It is a best point that turns into "do not merge".**
{{eq:permutation-symmetry}} explains why. The three violations to check for are a
different pretraining run, a second-generation fine-tune, and a change of
precision.

**Soup and merge share a name but no mathematics.**
{{eq:soup-variance}} makes averaging same-task models pure variance reduction, so a
soup beats its ingredients. Averaging *different-task* models combines signal, not
noise. The merged model was worse on each task than that task's specialist. **What
it bought was one model instead of two.**

**And that is worth buying.** Merged: **0.1997**. Joint training: **0.1851**. A
do-nothing baseline: **0.8002**. So {{eq:merge-efficiency}} = **97.6%** of a full
multi-task run, for milliseconds of arithmetic on checkpoints you already had.

**Conflict is the limit, and it cannot be fixed.** Merge quality ran **0.0515 →
0.4208** as tasks went from aligned to opposed. The specialists stayed flat at
**0.0155 → 0.0156.** {{eq:conflict-governs-merging}} is a floor no algorithm can go
below. Where two tasks want opposite movements, no single value satisfies both, and
the rule only shares out the failure.

**The sign-agreement screen is cheap but loose.** It rises from 18.0% → 30.2% as
tasks become more opposed. But it peaks at ρ = −0.5 rather than −0.9. That is
because the penalty grows with the *severity* of conflict squared, while the screen
only counts *how often* conflict happens.

**And TIES lost to a plain average here, at every conflict level.** That says
something about the setting, not the method. Two dense deltas do not have enough
conflict to make up for what trimming throws away. **What carries over is the
diagnosis, not the cure.**

That leaves a clean decision procedure: **check for a shared ancestor, then sign
agreement, then tune $\lambda$, then check the best point is in the middle.** If a
screen fails, **distillation** is the technique that is not blocked. It has no
shared-base requirement and no conflict floor, because the student gives each
behaviour its own capacity instead of forcing shared values. **It is never blocked
and never free.** That makes it exactly the partner merging needs.

## 21. Further Reading

{{cite:wortsman2022modelsoups}} is the result that made this a technique. Read it
carefully for what its models had in common. Both the shared base and the shared
task are doing work, and only the first carries over to task merging.
{{cite:ilharco2023taskarithmetic}} treats the delta as an object you can do algebra
with. It also introduces negation, the most surprising consequence and the least
used.
{{cite:yadav2023ties}} describes the two ways tasks interfere. Read the setup
carefully. Its setting, with many sparse task vectors, is what makes the fix pay
off, and this chapter's measurement lies outside that setting.
{{cite:hinton2015}} introduces distillation. Here it is presented as the general
way to combine models, not only as a way to shrink them.
{{cite:hu2021lora}} explains why keeping adaptations as adapters lets you put off
every decision in this chapter.
