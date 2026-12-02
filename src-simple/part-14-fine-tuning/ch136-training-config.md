---
id: ft-training-config
number: 136
part: XIV
tier: full
status: draft
requires: [ft-lora, ft-sft, ft-preference, dl-optimizers]
provides: [capability-exchange-rate, distance-is-the-lever, rehearsal,
           weight-anchoring, joint-stopping-criterion, forgetting-measurement,
           mitigation-hierarchy]
citations: [kirkpatrick2017ewc, biderman2024loralearnsless, hu2021lora,
            zhou2023lima, ouyang2022]
---
## 1. Learning Objectives

By the end of this chapter you will be able to:

- Measure the **exchange rate** between new capability and old capability at
  every point in a fine-tuning run. The exchange rate says how much new skill you
  gain for each unit of old skill you lose.
- Explain why the standard rule for when to stop training accepts a bad deal
  without anyone choosing it.
- Show that learning rate and number of epochs are **mostly one lever**, and say
  what that lever actually controls. (An *epoch* is one full pass through the
  training data.)
- Rank rehearsal, anchoring and configuration changes by their measured effect,
  not by folklore.
- Order these fixes so the biggest one comes first.

## 2. Why This Matters

*Forgetting* is when a model loses skills it had before fine-tuning. It is usually
a side section in a fine-tuning chapter. In this chapter it is the **backbone**.
The reason is {{ch:ft-lora}}'s {{eq:learns-less-forgets-less}}, which showed that
every fine-tune trades one capability for another. Yet almost nobody measures the
rate of that trade.

{{sec:9-practical-example}} measures it. It fine-tunes a converged model (one
already fully trained) on a new task. The *marginal exchange rate* is the task-B
capability gained for each unit of task-A capability spent, step by step. Task A
is the old skill and task B is the new one. Across a single short run, the rate
goes **19.0 → 5.5 → 3.0 → 1.9 → 1.0 → 0.3 → 0.1**.

**Early steps are nearly free. Late steps are almost pure damage.** By step 12,
task B has gained **59.1%** of everything it will ever gain. It has cost only
**14.6%** of the task-A capability that will eventually be destroyed. The remaining
41% of task B costs the other **85%** of task A. In plain words: the first half of
the new skill is cheap, and the second half is very expensive.

**The standard stopping rule picks the lowest validation loss on the target task.
It takes that expensive second deal without asking anyone.** It does this because
it has no information about the thing being traded away.

Then comes the configuration question, and the answer is a negative result.
{{sec:9-practical-example}} runs three learning rates spanning an order of
magnitude (a factor of ten). The number of steps is matched so that each run covers
the same ground. At a distance of 0.6, the damage to task A is **10.8%, 12.4%,
10.7%.** At 1.5 it is **63.4%, 70.2%, 76.3%.**

**How you travelled barely mattered. How far you travelled decided almost
everything.** Learning rate and epochs are mostly two ways of setting one
quantity: distance.

**The fixes for forgetting are real but small.** Fix the gain at 75% of task B.
Then the plain run costs **36.0%** of task A. A lower learning rate costs
**30.2%**. Rehearsal at 20% costs **33.8%**. Rehearsal at equal parts costs
**27.9%**. Anchoring costs **31.1%**. The best is a **1.29×** improvement.

**Compare that with the stopping decision, which is worth roughly 4×.** That
ordering of effects is what this chapter is about.

{{maturity:ESTABLISHED}} Early stopping, rehearsal.
{{maturity:MATURE}} Forgetting as a measured quantity.
{{maturity:EMERGING}} Treating the exchange rate as the thing you choose.

## 3. Prerequisites

{{ch:ft-lora}} supplies {{eq:forgetting-quadratic}}. The shape of every curve in
this chapter follows from it. That chapter also gives {{eq:rank-constrains-movement}},
which is the structural version of what anchoring does continuously. You need
{{ch:ft-sft}} for the training loop. You need {{ch:ft-preference}} because
preference optimisation is also a fine-tune, so every result here applies to it.
And {{ch:dl-optimizers}} explains what a single training step actually does.

## 4. Intuitive Explanation

### There is an exchange rate, and it collapses

A fine-tune buys new capability by spending old capability. That is not a figure of
speech. {{sec:9-practical-example}} puts a price on each step:

```text
   step   B gained   A lost   marginal exchange
   ────   ────────   ──────   ─────────────────
      3      17.5%     1.0%            19.0
      9      47.3%     8.5%             3.0
     12      59.1%    14.6%             1.9
     18      76.7%    30.2%             1.0
     30      94.3%    65.1%             0.3
     57      99.9%   100.0%             0.2
```

**At the start, each unit of task A buys nineteen units of task B. By the end it
buys a fifth of one.** It is like a shop where the first items are almost free and
the prices keep rising until the last item costs five times its worth.

### Why the shape is what it is

The shape follows from how the two quantities behave. It does not depend on this
particular setup.

{{ch:ft-lora}}'s {{eq:forgetting-quadratic}} says that task-A loss is
**quadratic** in the distance the weights travel from task A's minimum. A quadratic
(like distance squared) is nearly flat close to zero. So the first steps cost
almost nothing. Task-B loss, on the other hand, starts far from its own minimum and
is **concave** in the same distance. That means it improves fast at first, then
more slowly as it gets close.

**A quadratic cost against a concave gain gives exactly this curve.** So the shape
is general, not a coincidence of this experiment.

### The stopping rule is choosing for you

The usual rule stops when the target task's validation loss is lowest. In the
measurement, that happens at **step 57, after giving up 100% of task A.**

There is nothing wrong with that checkpoint *if task A does not matter*. The
problem is that **nobody ever made the decision.** The target task's validation
curve chose the trade silently. And it is the one curve that knows nothing about
what is being given up.

> **The fix is almost free.** The evaluation of base capability that you need
> already exists. It is whatever test told you the base model was good enough to
> start from. Run it at every checkpoint. It costs a small fraction of the training
> budget, and it turns a hidden trade into a visible one.

### Learning rate and epochs are one lever

The standard advice is: lower the learning rate and train fewer epochs, and you
will forget less. {{sec:9-practical-example}} tests this by matching runs on
**distance travelled** instead of on number of steps.

Three learning rates, spread over a factor of ten, agree closely at the same
distance: **10.8%, 12.4%, 10.7%** at 0.6. They differ only a little at large
distances.

**So the advice works only if you also stop after the same number of steps**,
because then you have travelled less. If you run the lower learning rate until it
converges, as anyone chasing quality on the target task eventually does, you end
up in nearly the same place by a slower route. It is like walking to the shops
instead of cycling: you get there later, but you still get there.

### What actually moves the curve, and by how much

Here every option is compared at the same gain on task B. So these are fair
comparisons of the trade-off:

```text
   strategy                       A lost at 75% of B
   ────────────────────────────   ──────────────────
   plain fine-tune                       36.0%
   lower LR, more steps                  30.2%
   rehearsal: 20% task-A data            33.8%
   rehearsal: equal parts                27.9%
   anchor to base weights                31.1%
```

**Everything helps. The best is 1.29× better than doing nothing.**

Now set that beside the stopping decision. **Accepting 59% of task B instead of 95%
took the damage from 65% down to 15%.** That is a factor of roughly four.

> **The order of importance: decide where to stop, then reduce damage, then tune
> settings. Most teams spend their effort in exactly the reverse order.**

### Why rehearsal is the one to reach for

*Rehearsal* means mixing some old-task data into the fine-tuning data. It is the
only fix here that changes what a given distance **costs**, rather than how much
distance you cover. The gradient (the direction the training step moves the
weights) gains an extra part that pulls back toward task A's minimum. So the path
curves around the damage instead of walking straight through it.

**Teams often skip it for the wrong reason.** You do not need the original
pretraining corpus (the huge body of text the base model learned from). Any data
that exercises the skill you want to keep will do. A few thousand general
instruction-following examples, kept separate from the fine-tuning task, are
enough. **The 20% row is one line in a data loader.**

## 5. Formal Explanation

### 5.1 The exchange rate

Let $d$ be the distance travelled from the base weights. Let $G(d)$ be the fraction
of target-task capability gained, and $L(d)$ the fraction of base capability lost.
Define

$$ R(d) = \frac{dG/dd}{dL/dd} $$ (eq:capability-exchange-rate)

**{{eq:capability-exchange-rate}} is what a fine-tuning run is actually spending.**
It keeps falling whenever $G$ is concave and $L$ is convex. That is the usual case.
(*Convex* means curving upward, like a bowl; *concave* means curving downward, like
a hill.)

### 5.2 Why $R$ collapses

From {{ch:ft-lora}}'s {{eq:forgetting-quadratic}}:

$$ L(d) \approx \tfrac{1}{2} d^{\top} H_A d \;\propto\; d^2 \quad\Rightarrow\quad \frac{dL}{dd} \propto d $$

The target-task loss falls toward its own minimum, which gives

$$ G(d) = 1 - e^{-d/\tau} \ \text{(roughly)} \quad\Rightarrow\quad \frac{dG}{dd} \propto e^{-d/\tau} $$

so

$$ R(d) \;\propto\; \frac{e^{-d/\tau}}{d} \;\xrightarrow[d \to 0]{} \infty, \quad \xrightarrow[d \to \infty]{} 0 $$ (eq:rate-collapses)

**{{eq:rate-collapses}} is the measured 19.0 → 0.1.** As distance shrinks toward
zero ($d \to 0$), the rate shoots up toward infinity. That is why the first steps look free. It
is also why "just train a little" is better advice than it sounds.

### 5.3 The stopping criterion, stated properly

The usual rule is

$$ d^{*}_{\text{naive}} = \arg\min_d \mathcal{L}_B(d) $$

which ignores $\mathcal{L}_A$ completely. A rule that makes the trade explicit is

$$ d^{*} = \arg\min_d \Big[ \mathcal{L}_B(d) + \omega\,\mathcal{L}_A(d) \Big] $$ (eq:joint-stopping)

**In {{eq:joint-stopping}}, $\omega$ is a product decision, not a
hyperparameter.** It is a weight that says how much you care about the old skill.
The point is not that one particular $\omega$ is right. The point is that
$d^{*}_{\text{naive}}$ is the same as setting $\omega = 0$, and nobody chose that.

Another way to say the same thing: stop when the exchange rate drops below a
threshold you set yourself.

$$ \text{stop when } R(d) < R_{\min} $$ (eq:stop-on-rate)

### 5.4 Distance is the lever

For an optimiser with step size $\eta$ over $T$ steps, the distance travelled is
roughly

$$ d \approx \eta \sum_{t=1}^{T} \|\hat{g}_t\| $$ (eq:distance-is-the-lever)

**In {{eq:distance-is-the-lever}}, $\eta$ and $T$ appear multiplied together.**
Halve $\eta$ and double $T$, and $d$ stays about the same. So does $L$. That is
exactly what the measurement shows.

The small leftover difference at large $d$ (63.4% vs 76.3%) is a
**path-efficiency** effect. A smaller step follows the slope of the loss more
closely, and so it gains slightly more $G$ for each unit of $d$.

### 5.5 Rehearsal changes the cost of distance

Training on a mixture $\mathcal{L} = \mathcal{L}_B + \rho\,\mathcal{L}_A$ gives

$$ \nabla \mathcal{L} = \nabla \mathcal{L}_B + \rho\, \nabla\mathcal{L}_A $$ (eq:rehearsal-gradient)

Near the base minimum, $\nabla\mathcal{L}_A = H_A d$. Here the Hessian is the
matrix of second derivatives, which describes how sharply the task-A loss curves in
each direction. So the second term is a **restoring force proportional to the
displacement**, like a spring pulling back toward the base. The path therefore
moves through directions that $H_A$ prices cheaply.

**That is the key difference in structure.** {{eq:rehearsal-gradient}} is
*direction-aware*, because $H_A$ appears in it.

### 5.6 Anchoring is direction-blind

*Anchoring* adds a penalty for moving the weights away from their starting values:

$$ \nabla \mathcal{L} = \nabla \mathcal{L}_B + \gamma\, d $$ (eq:anchor-penalty)

**{{eq:anchor-penalty}} penalises all directions equally.** It is an *isotropic*
(same in every direction) version of {{eq:rehearsal-gradient}}, with $H_A$ replaced
by $\gamma I$. That is exactly the shortcut that {{cite:kirkpatrick2017ewc}}'s
Fisher weighting was invented to remove. (EWC, elastic weight consolidation, uses
the Fisher information to estimate how important each weight is to the old task.)

> **IMPORTANT:** So the theory predicts a strict order: EWC $\ge$ rehearsal
> $\ge$ anchoring. The measurement gives rehearsal **27.9%** against anchoring's
> **31.1%**. That is a small gap, in the predicted direction. **The theory is right
> about the order and wrong about the size.** This is why nobody implements EWC:
> rehearsal captures most of the possible benefit with none of the extra machinery.

## 6. Mathematical Foundation

### 6.1 Where the rate crosses one

From {{eq:rate-collapses}}, $R(d) = 1$ at $d$ satisfying $e^{-d/\tau} = cd$. In the
measurement this crossing happens at **step 18**, where $G = 76.7\%$ and
$L = 30.2\%$.

**This is a useful landmark.** Past the crossing, each extra unit of the new skill
costs more than a unit of the old skill, in whatever units you chose.

### 6.2 The two levers, sized

Stopping moves $L$ from **65.1%** (step 30, $G=94.3\%$) to **14.6%** (step 12,
$G=59.1\%$). That is a factor of **4.5**, and it costs 35 points of $G$.

Reducing damage with a fix moves $L$ from **36.0%** to **27.9%** at fixed
$G = 75\%$. That is a factor of **1.29**, and it costs nothing in $G$.

$$ \frac{\text{stopping lever}}{\text{mitigation lever}} \approx \frac{4.5}{1.29} \approx 3.5 $$ (eq:lever-ratio)

**{{eq:lever-ratio}} is the chapter's main practical claim.** The two levers are
not either-or: the fix is free and stopping early is not. But effort should be
spread in that ratio, and it is usually spread the other way round.

### 6.3 Why epochs are a bad unit

Rewrite {{eq:distance-is-the-lever}} per epoch, with $N/B$ steps per epoch (N
examples, batch size B):

$$ d \approx \eta\,\frac{N}{B}\, E \cdot \overline{\|\hat g\|} $$ (eq:epochs-and-distance)

**{{eq:epochs-and-distance}} shows that "train for 3 epochs" is really a statement
about $\eta N E / B$.** So the same epoch count means different distances for
different dataset sizes and batch sizes. That is why such advice does not carry
over between projects. It is also why {{cite:zhou2023lima}}'s small datasets need
different epoch counts from large ones, for reasons that have nothing to do with
overfitting.

> **MATH NOTE:** {{eq:forgetting-quadratic}} assumes the base model sits at a
> minimum of $\mathcal{L}_A$. Now take a model that has already been fine-tuned
> once. Its linear term no longer vanishes, so $L(d)$ gains a part that grows
> **linearly** in $d$. Then {{eq:rate-collapses}} starts lower and never has the
> nearly-free region. **The second fine-tune has no cheap phase.** This is the
> formal reason why stacking adaptations does more damage than the first one
> suggests.

## 7. Internal Mechanics

```mermaid {#fig:exchange caption="A fine-tuning run as a purchase. Distance travelled is the currency: it buys target capability along a concave curve and spends base capability along a quadratic one, so the exchange rate (eq:capability-exchange-rate) falls monotonically. Configuration sets how far you go; rehearsal and anchoring change what a given distance costs; the stopping rule decides how much you buy, and by default it is chosen by a curve that cannot see the price."}
flowchart LR
    D["distance travelled<br/>d = eta x steps x |g|"] --> G["target capability<br/>G(d): concave"]
    D --> L["base capability lost<br/>L(d): quadratic"]
    G --> R{{"exchange rate<br/>R = dG/dL"}}
    L --> R
    CFG["learning rate,<br/>epochs, batch"] -->|"sets HOW FAR"| D
    MIT["rehearsal,<br/>anchoring"] -->|"changes the PRICE<br/>of distance"| L
    R -->|"stop when R < R_min"| STOP["checkpoint"]
    NAIVE["min validation loss<br/>on the target task"] -.->|"omega = 0:<br/>chooses silently"| STOP
```

### 7.1 The measurement to add

Every fine-tuning run should log these at each checkpoint:

| Quantity | Cost | Why |
|---|---|---|
| target-task validation loss | already logged | $G$ |
| **base-capability eval** | a few minutes | $L$ — the missing half |
| $\|\theta - \theta_0\|$ | microseconds | $d$, which predicts $L$ |
| marginal exchange rate | arithmetic | {{eq:capability-exchange-rate}} |

**The second row is the whole fix.** It is a benchmark you already ran once.
Running it at each checkpoint turns a hidden trade into a visible one.

### 7.2 Choosing $\omega$

The weight in {{eq:joint-stopping}} is a product question with a real answer:

- **The base capability is the product**, and the fine-tune is a refinement. Use a
  large $\omega$, and stop early while the rate is good.
- **The base model is just scaffolding** for a narrow use. Use
  $\omega \approx 0$, train to convergence and ignore the base column.
- **Both matter.** Set $R_{\min}$ and stop using {{eq:stop-on-rate}}.

**All three are valid choices. Letting the default choose for you is not.**

### 7.3 Overfitting is a different failure with a similar look

*Overfitting* is when a model memorises its training data and does worse on new
data. Overfitting and forgetting both look like "the model got worse". But you can
tell them apart:

| Symptom | Overfitting | Forgetting |
|---|---|---|
| target-task **train** loss | keeps falling | keeps falling |
| target-task **val** loss | rises | falls or flat |
| base capability | usually unaffected | falls |
| fix | fewer steps, more data, regularisation | fewer steps, rehearsal |

**They share a fix but not a cause.** That is why "just train less" seems to work
for both while explaining neither. In {{cite:zhou2023lima}}'s small-data setting,
overfitting is the main limit. With large fine-tuning sets, forgetting is the main
limit.

### 7.4 Why this chapter's advice differs from what tooling encourages

Every training framework lets you set learning rate, batch size, epochs and a
scheduler. Almost none shows you a base-capability metric, a distance readout, or
a stopping rule that can see both tasks. So the defaults push your effort toward
the smallest of the three levers. The tools are not so much wrong as incomplete.
They were built for pretraining, where there is no old skill to protect because
there is no old model.

This mismatch explains a common pattern. A team fine-tunes a model. The model gets
worse somewhere nobody checked. The team responds with a hyperparameter sweep
(trying many settings), because settings are what the interface offers. The sweep
gives a small improvement, just as {{eq:lever-ratio}} predicts, and the real trade
never becomes visible.

**The three additions that change this are all cheap.** Log the base benchmark at
each checkpoint. Log $\|\theta - \theta_0\|$. Write down $\omega$ before the run.
None of these needs a new method, a new library or a bigger budget. What they need
is a change of view. Treat the base model's existing skill as something the run is
spending, not as something it simply inherits. That change of view is the whole
practical content of the chapter.

### 7.5 A worked stopping decision

Suppose you are fine-tuning a support assistant. The model's general reasoning is
also part of what you sell. The base benchmark scores 71%. The target task starts at
40% and reaches 88% at convergence. By then, the base benchmark reads 58%.

Now use {{eq:stop-on-rate}} with $R_{\min} = 1$. In words: refuse any step that
costs more base skill than it buys target skill. The run stops where the two
marginal curves cross. In the measurement, that was at about 77% of the available
target gain, for 30% of the available damage. Translated into scores: going 77% of
the way from 40% to 88% lands at 77%. Going 30% of the way from 71% down to 58%
lands at 67%.

**So the choice is between 88% and 58%, or 77% and 67%.** That is eleven points of
the new task against nine points of the old one. Neither answer is clearly right,
and that is the point. It is a decision about which skill the product sells. Once
the numbers exist, a team can settle it in a meeting.

**What you cannot defend is ending up at 88/58 without knowing 77/67 was
possible.** And that is exactly what the default stopping rule guarantees.

## 8. Implementation

```python {tier=A name=capability-exchange-rate}
"""The exchange rate between new capability and old capability.

Every fine-tuning run has a stopping rule, and in practice it is the target
task's validation loss. That rule optimises one of the two things a fine-tune
changes and is silent about the other.

This listing tracks both. A network is trained to convergence on task A, then
fine-tuned on task B, and after every few steps BOTH are measured -- along with
the distance travelled from the base weights, which ch:ft-lora's
eq:forgetting-quadratic says should govern the damage.

The column to watch is the last one: how much task-B capability the run is buying
per unit of task-A capability it is spending, at each point along the way
(eq:capability-exchange-rate).
"""
import numpy as np

rng = np.random.default_rng(211)

D, H, DO = 16, 64, 8
N = 3000


def mlp_init():
    return [rng.normal(size=(D, H)) / np.sqrt(D), np.zeros(H),
            rng.normal(size=(H, DO)) / np.sqrt(H), np.zeros(DO)]


def forward(p, X):
    h = np.tanh(X @ p[0] + p[1])
    return h, h @ p[2] + p[3]


def loss_grad(p, X, Y):
    h, o = forward(p, X)
    d = (o - Y) / len(X)
    g3, g4 = h.T @ (2 * d), (2 * d).sum(0)
    dh = (2 * d) @ p[2].T * (1 - h ** 2)
    return [X.T @ dh, dh.sum(0), g3, g4]


def mse(p, X, Y):
    return float(((forward(p, X)[1] - Y) ** 2).mean())


def train(p, X, Y, steps, lr, snap=None, Xa=None, Ya=None, base=None):
    """Plain Adam, full batch, so the trajectory is deterministic and the
    distance travelled is a clean quantity to reason about."""
    m = [np.zeros_like(w) for w in p]
    v = [np.zeros_like(w) for w in p]
    hist = []
    for t in range(steps + 1):
        if snap and t % snap == 0:
            dist = np.sqrt(sum(((a - b) ** 2).sum()
                               for a, b in zip(p, base))) if base else 0.0
            hist.append((t, mse(p, X, Y), mse(p, Xa, Ya), dist))
        g = loss_grad(p, X, Y)
        for i in range(4):
            m[i] = 0.9 * m[i] + 0.1 * g[i]
            v[i] = 0.999 * v[i] + 0.001 * g[i] ** 2
            p[i] -= lr * (m[i] / (1 - 0.9 ** (t + 1))) / (
                np.sqrt(v[i] / (1 - 0.999 ** (t + 1))) + 1e-8)
    return p, hist


WA = rng.normal(size=(D, DO)) / np.sqrt(D)
WB = rng.normal(size=(D, DO)) / np.sqrt(D)


def task(W, n, noise=0.15):
    """Observation noise gives the base model a nonzero loss floor, so
    'degradation' is measured against something meaningful."""
    X = rng.normal(size=(n, D))
    return X, (np.tanh(X @ W) + 0.3 * X[:, :DO]
               + noise * rng.normal(size=(n, DO)))


Xa, Ya = task(WA, N)
Xb, Yb = task(WB, N)
Xa_te, Ya_te = task(WA, 2000)
Xb_te, Yb_te = task(WB, 2000)

base, _ = train(mlp_init(), Xa, Ya, 4000, 0.01)
base = [w.copy() for w in base]
A0, B0 = mse(base, Xa_te, Ya_te), mse(base, Xb_te, Yb_te)
print(f"Base model trained on task A: A loss {A0:.4f}, B loss {B0:.4f}.\n")

p = [w.copy() for w in base]
_, hist = train(p, Xb, Yb, 57, 0.0015, snap=3,
                Xa=Xa_te, Ya=Ya_te, base=base)

B_BEST = min(r[1] for r in hist)
A_WORST = max(r[2] for r in hist)


def gained(lb):
    return (B0 - lb) / (B0 - B_BEST)


def lost(la):
    return (la - A0) / (A_WORST - A0)


print(f"{'step':>6}{'B loss':>9}{'A loss':>9}{'B gained':>10}{'A lost':>9}"
      f"{'||delta||':>11}{'marginal':>11}")
print(f"{'':>6}{'':>9}{'':>9}{'':>10}{'':>9}{'':>11}{'exchange':>11}")
print("-" * 65)
prev = None
for t, lb, la, dist in hist:
    g, l = gained(lb), lost(la)
    rate = ""
    if prev is not None:
        dl = l - prev[1]
        rate = f"{(g - prev[0]) / dl:>11.1f}" if dl > 1e-9 else f"{'--':>11}"
    print(f"{t:>6}{lb:>9.4f}{la:>9.4f}{g:>10.1%}{l:>9.1%}{dist:>11.3f}{rate}")
    prev = (g, l)

b_only = min(hist, key=lambda r: r[1])
cheap = [r for r in hist if lost(r[2]) <= 0.15]
best_cheap = max(cheap, key=lambda r: gained(r[1]))
print(f"""
Read the last column down the page, because it is the whole listing.

Early in the run each unit of task-A capability spent buys several units of
task-B capability. Late in the run it buys a fraction of one. The exchange rate
is not constant, it does not degrade gently, and it crosses 1.0 well before the
target task's loss curve gives any sign of stopping.

That shape follows from the two quantities rather than from this setup. Task A's
loss is quadratic in the distance travelled from its minimum
(ch:ft-lora's eq:forgetting-quadratic), so at small distances it is nearly flat --
the first steps cost almost nothing. Task B's loss starts far from its own minimum
and falls fast and then slower, concave in the same distance. Quadratic against
concave gives exactly this: early steps nearly free, late steps nearly pure
damage (eq:capability-exchange-rate).

The numbers make the trade concrete. By step {best_cheap[0]}, task B has gained
{gained(best_cheap[1]):.0%} of everything it will ever gain, for
{lost(best_cheap[2]):.0%} of the task-A capability it will eventually destroy. The
remaining {1-gained(best_cheap[1]):.0%} of task B costs the other
{1-lost(best_cheap[2]):.0%} of task A.

That is not a marginal call. It is most of the benefit for a small fraction of the
cost, followed by a small benefit for most of the cost, and the usual stopping
rule takes the second deal without being asked.

The standard criterion -- lowest validation loss on the target task -- stops at
step {b_only[0]}, having given up {lost(b_only[2]):.0%} of task A. Nothing about
that checkpoint is wrong if task A does not matter. The problem is that the
decision was never made: the target task's validation curve chose the trade
silently, and it has no information about the thing being traded away.

Which makes the fix cheap and specific. The base-capability evaluation you need
already exists -- it is whatever told you the base model was good enough to start
from. Run it at every checkpoint. It costs a small fraction of the training budget
and converts an invisible exchange into a visible one, with an exchange rate you
can read off directly.

Then choose deliberately. If the base capability is the product and the fine-tune
is a refinement, stop early where the rate is favourable. If the base model is
scaffolding for a narrow deployment and general ability is irrelevant, train to
convergence and ignore the column. Both are legitimate. Picking by default is not,
and picking by default is the current standard.

One thread left for the next listing. Both effects track the distance column, and
if forgetting is a function of HOW FAR the weights moved rather than of how they
got there, then learning rate and epoch count are not independent levers at all --
they are two ways of setting one quantity, and most training-configuration advice
is about that quantity without saying so.""")
```

The first listing puts a price on the trade. The second asks which settings
change it.

```python {tier=A name=distance-is-the-lever}
"""Learning rate and epochs set one quantity. Here is what actually moves the curve.

The standard advice for reducing catastrophic forgetting is to lower the learning
rate and train for fewer epochs. The previous listing suggested why that advice
behaves oddly in practice: both effects tracked the DISTANCE travelled from the
base weights, and learning rate and epoch count are two ways of setting one
distance.

This listing tests that directly, then asks the question that follows -- if
configuration mostly sets how far you go rather than what going that far costs,
what changes the cost?
"""
# --- setup, identical to the previous listing -----------------------
import numpy as np

rng = np.random.default_rng(211)

D, H, DO = 16, 64, 8
N = 3000


def mlp_init():
    return [rng.normal(size=(D, H)) / np.sqrt(D), np.zeros(H),
            rng.normal(size=(H, DO)) / np.sqrt(H), np.zeros(DO)]


def forward(p, X):
    h = np.tanh(X @ p[0] + p[1])
    return h, h @ p[2] + p[3]


def loss_grad(p, X, Y):
    h, o = forward(p, X)
    d = (o - Y) / len(X)
    g3, g4 = h.T @ (2 * d), (2 * d).sum(0)
    dh = (2 * d) @ p[2].T * (1 - h ** 2)
    return [X.T @ dh, dh.sum(0), g3, g4]


def mse(p, X, Y):
    return float(((forward(p, X)[1] - Y) ** 2).mean())


def train(p, X, Y, steps, lr, snap=None, Xa=None, Ya=None, base=None):
    """Plain Adam, full batch, so the trajectory is deterministic and the
    distance travelled is a clean quantity to reason about."""
    m = [np.zeros_like(w) for w in p]
    v = [np.zeros_like(w) for w in p]
    hist = []
    for t in range(steps + 1):
        if snap and t % snap == 0:
            dist = np.sqrt(sum(((a - b) ** 2).sum()
                               for a, b in zip(p, base))) if base else 0.0
            hist.append((t, mse(p, X, Y), mse(p, Xa, Ya), dist))
        g = loss_grad(p, X, Y)
        for i in range(4):
            m[i] = 0.9 * m[i] + 0.1 * g[i]
            v[i] = 0.999 * v[i] + 0.001 * g[i] ** 2
            p[i] -= lr * (m[i] / (1 - 0.9 ** (t + 1))) / (
                np.sqrt(v[i] / (1 - 0.999 ** (t + 1))) + 1e-8)
    return p, hist


WA = rng.normal(size=(D, DO)) / np.sqrt(D)
WB = rng.normal(size=(D, DO)) / np.sqrt(D)


def task(W, n, noise=0.15):
    """Observation noise gives the base model a nonzero loss floor, so
    'degradation' is measured against something meaningful."""
    X = rng.normal(size=(n, D))
    return X, (np.tanh(X @ W) + 0.3 * X[:, :DO]
               + noise * rng.normal(size=(n, DO)))


Xa, Ya = task(WA, N)
Xb, Yb = task(WB, N)
Xa_te, Ya_te = task(WA, 2000)
Xb_te, Yb_te = task(WB, 2000)

base, _ = train(mlp_init(), Xa, Ya, 4000, 0.01)
base = [w.copy() for w in base]
A0, B0 = mse(base, Xa_te, Ya_te), mse(base, Xb_te, Yb_te)
# --- end of shared setup --------------------------------------------

base = [w.copy() for w in base]
A0, B0 = mse(base, Xa_te, Ya_te), mse(base, Xb_te, Yb_te)


def run(lr, steps, rehearse=0.0, anchor=0.0, snap=2):
    """Fine-tune on B. `rehearse` mixes task-A examples back into training;
    `anchor` penalises distance from the base weights."""
    p = [w.copy() for w in base]
    m = [np.zeros_like(w) for w in p]
    v = [np.zeros_like(w) for w in p]
    out = []
    n_a = int(len(Xb) * rehearse)
    Xm = np.concatenate([Xb, Xa[:n_a]]) if n_a else Xb
    Ym = np.concatenate([Yb, Ya[:n_a]]) if n_a else Yb
    for t in range(steps + 1):
        if t % snap == 0:
            d = np.sqrt(sum(((a - b) ** 2).sum() for a, b in zip(p, base)))
            out.append((d, mse(p, Xb_te, Yb_te), mse(p, Xa_te, Ya_te)))
        g = loss_grad(p, Xm, Ym)
        for i in range(4):
            if anchor:
                g[i] = g[i] + anchor * (p[i] - base[i])
            m[i] = 0.9 * m[i] + 0.1 * g[i]
            v[i] = 0.999 * v[i] + 0.001 * g[i] ** 2
            p[i] -= lr * (m[i] / (1 - 0.9 ** (t + 1))) / (
                np.sqrt(v[i] / (1 - 0.999 ** (t + 1))) + 1e-8)
    return out


REF = run(0.0015, 300)
B_BEST = min(r[1] for r in REF)
A_WORST = max(r[2] for r in REF)


def gained(lb):
    return (B0 - lb) / (B0 - B_BEST)


def lost(la):
    return (la - A0) / (A_WORST - A0)


print("Does HOW you travel matter, or only how far?\n")
CONFIGS = [(0.0004, 320, 2), (0.0015, 100, 1), (0.0050, 32, 1)]
TARGETS = (0.3, 0.6, 0.9, 1.2, 1.5)
print(f"{'distance':>9}" + "".join(f"{'lr=' + str(lr):>22}"
                                   for lr, _, _ in CONFIGS))
print(f"{'travelled':>9}" + "".join(f"{'B gained':>11}{'A lost':>11}"
                                    for _ in CONFIGS))
print("-" * 75)

traj = {lr: run(lr, st, snap=sn) for lr, st, sn in CONFIGS}
spread, dmg = [], []
for tgt in TARGETS:
    cells = []
    for lr, _, _ in CONFIGS:
        r = min(traj[lr], key=lambda x: abs(x[0] - tgt))
        cells.append((gained(r[1]), lost(r[2])))
    spread.append(max(c[1] for c in cells) - min(c[1] for c in cells))
    dmg.append([c[1] for c in cells])
    print(f"{tgt:>9.1f}" + "".join(f"{g:>11.1%}{l:>11.1%}" for g, l in cells))

print("\n\nWhat DOES move the curve? Compared at matched task-B gain.\n")
STRATS = [("plain fine-tune", dict()),
          ("lower LR, more steps", dict(lr=0.0004, steps=400)),
          ("rehearsal: 20% task-A data", dict(rehearse=0.20)),
          ("rehearsal: equal parts A and B", dict(rehearse=1.00)),
          ("anchor to base weights", dict(anchor=3.0))]

print(f"{'strategy':>32}{'A lost at':>12}{'A lost at':>12}{'A lost at':>12}")
print(f"{'':>32}{'50% of B':>12}{'75% of B':>12}{'90% of B':>12}")
print("-" * 68)
res = {}
for name, kw in STRATS:
    lr = kw.pop("lr", 0.0015)
    st = kw.pop("steps", 300)
    tr = run(lr, st, **kw)
    row = []
    for want in (0.50, 0.75, 0.90):
        hit = [r for r in tr if gained(r[1]) >= want]
        row.append(lost(hit[0][2]) if hit else float("nan"))
    res[name] = row
    print(f"{name:>32}" + "".join(f"{'--':>12}" if np.isnan(v)
                                  else f"{v:>12.1%}" for v in row))

pl = res["plain fine-tune"]
lo = res["lower LR, more steps"]
r2 = res["rehearsal: 20% task-A data"]
r1 = res["rehearsal: equal parts A and B"]
an = res["anchor to base weights"]
print(f"""
The first table is the negative result, and it is the more useful half.

Three learning rates spanning an order of magnitude, with step counts chosen so
each covers the same ground. At short distances the three columns agree closely:
at 0.6 the task-A damage is {tuple(f'{v:.1%}' for v in dmg[1])}. The spread widens
with distance -- at 1.5 it is {tuple(f'{v:.1%}' for v in dmg[-1])} -- so the
fastest configuration is somewhat worse per unit of ground covered, which is a
real effect and a modest one.

The headline is the agreement, not the residual. Across an order of magnitude in
learning rate, distance travelled predicts damage far better than configuration
does. Learning rate and epoch count are not two independent levers on forgetting:
they are mostly two ways of setting one quantity, and the quantity is distance
from the base weights (eq:distance-is-the-lever).

That explains why the standard advice behaves inconsistently in practice. "Lower
the learning rate to forget less" works if you also stop after the same number of
steps, because then you have travelled less. Run the lower learning rate to
convergence, as anyone chasing target-task quality eventually does, and you arrive
at nearly the same place by a slower route.

The second table compares at matched task-B gain rather than matched distance, so
these are genuine trade-off comparisons. Every intervention helps, and the sizes
are the story.

At 75% of task B: the plain run costs {pl[1]:.1%} of task A. Lowering the learning
rate and training longer costs {lo[1]:.1%} -- the small path-efficiency effect the
first table predicted. Rehearsal at 20% costs {r2[1]:.1%}, at equal parts
{r1[1]:.1%}. Anchoring to the base weights costs {an[1]:.1%}.

The best of them improves on the plain run by a factor of
{pl[1]/min(lo[1], r2[1], r1[1], an[1]):.2f}. That is worth having and it is not
the big lever, and saying so is the point of running the comparison rather than
recommending a favourite.

Put it next to the previous listing to see what the big lever is. Stopping early
took 59% of task B for 15% of task A, where training to the target task's best
validation loss took essentially all of task B for essentially all of task A. The
stopping decision moves the damage by roughly a factor of four. Every mitigation
in this table moves it by about {pl[1]/min(lo[1], r2[1], r1[1], an[1]):.1f}.

So the hierarchy is: decide where to stop, then mitigate, then configure -- and
the usual ordering of effort is the exact reverse.

Two notes on the mitigations, since they are the part people can act on today.

Rehearsal is the one that changes what a given distance COSTS rather than how much
of it you cover, because the gradient now contains a term pulling toward task A's
minimum. It is also the cheapest to try, and teams skip it for the wrong reason:
you do not need the original pretraining corpus. Any data exercising the
capability you want to keep will do -- a few thousand general
instruction-following examples, held out from the fine-tuning task. The 20% row is
one line of a data loader.

Anchoring performs comparably here while treating every direction as equally
expensive, which rehearsal does not -- rehearsal implicitly knows which directions
task A cares about. That gap is exactly what cite:kirkpatrick2017ewc's Fisher
weighting exists to close, and it is why an importance-weighted penalty should in
principle beat both. It is also why nobody uses one: rehearsal gets most of the
benefit for none of the machinery.""")
```

## 9. Practical Example

**The exchange rate collapses.** Here is the task-B gain for each unit of task-A
loss, along one run: **19.0 → 5.5 → 3.0 → 1.9 → 1.0 → 0.3 → 0.1.**

**By step 12, task B has gained 59.1% of everything it will gain, for 14.6% of the
task A it will eventually destroy.** The remaining 41% of B costs the other 85% of
A. {{eq:rate-collapses}} explains the shape: damage that grows quadratically
({{eq:forgetting-quadratic}}) against a gain that slows down (concave).

**The standard stopping rule takes the second deal without asking.** The lowest
target-task validation loss comes at step 57, after giving up **100%** of task A.
{{eq:joint-stopping}} shows that this is $\omega = 0$, a choice nobody made.

> **IMPORTANT:** The fix costs almost nothing. **The base-capability evaluation
> already exists.** Run it at every checkpoint. Then you can read the exchange rate
> straight off the log.

**Learning rate and epochs are mostly one lever.** Take three learning rates across
a factor of ten, matched on distance. The task-A damage is **10.8% / 12.4% /
10.7%** at distance 0.6, and **63.4% / 70.2% / 76.3%** at 1.5.

**How you travelled barely mattered. How far you travelled decided almost
everything** ({{eq:distance-is-the-lever}}, where $\eta$ and $T$ appear multiplied
together). The small difference at large distances is path efficiency: a smaller
step gains slightly more skill per unit of ground.

**So "lower the learning rate to forget less" works only if you also stop at the
same step count.** Run it to convergence and you end up in nearly the same place by
a slower route.

**The fixes are real and small.** At 75% of task B: plain run **36.0%**, lower
learning rate **30.2%**, rehearsal 20% **33.8%**, rehearsal equal parts **27.9%**,
anchoring **31.1%**. The best improvement is **1.29×**.

**Rehearsal wins narrowly, and for the right reason.**
{{eq:rehearsal-gradient}} is direction-aware because $H_A$ appears in it.
{{eq:anchor-penalty}} treats every direction the same. **The measured order matches
the theory, and the gap is small.** That is exactly why
{{cite:kirkpatrick2017ewc}}'s Fisher weighting is admired but not used.

**The levers are not the same size.** Stopping moved the damage by **4.5×**. The
fixes moved it by **1.29×** ({{eq:lever-ratio}}). **Decide where to stop, then
reduce damage, then tune settings. The usual order of effort is exactly the
reverse.**

## 10. Production Considerations

**Log base capability at every checkpoint.** It is one line of code, and it is the
missing half of every fine-tuning run.

**Log $\|\theta - \theta_0\|$ as well.** It predicts damage and costs nothing.

**Set $\omega$ or $R_{\min}$ explicitly** before the run, together with whoever
owns the product.

**Add rehearsal by default.** Use any held-out data that exercises the skill you
want to keep. You do not need the pretraining corpus.

**Do not sweep the learning rate to reduce forgetting.** By
{{eq:distance-is-the-lever}}, that does not work. Tune the learning rate so that
training is stable. Control forgetting with the *stopping point*.

**Report epochs together with dataset size and batch size.** Otherwise the number
means nothing ({{eq:epochs-and-distance}}).

**Expect no cheap phase on a second fine-tune.** The linear term is back.

**Tell overfitting and forgetting apart** before you apply a fix that happens to
work for both.

## 11. Common Mistakes

**Stopping on target-task validation loss alone.**

**Never measuring base capability**, then being surprised in production.

**Tuning the learning rate as a cure for forgetting.**

**Quoting epoch counts** as if they carried over between projects.

**Believing rehearsal needs the original pretraining data.**

**Assuming a second fine-tune behaves like the first.**

**Confusing overfitting with forgetting** because both respond to fewer steps.

**Spending your effort on configuration** when the stopping decision is 3.5× more
important.

## 12. Failure Modes

**The model is excellent at the new task and worse at everything else.** Cause:
stopping with $\omega = 0$. Fix: {{eq:joint-stopping}}.

**Lowering the learning rate did not help.** Cause:
{{eq:distance-is-the-lever}}. You ran it for longer, so it travelled just as far.

**The same recipe on a different dataset does very different damage.** Cause:
{{eq:epochs-and-distance}}.

**A second fine-tune does far more damage than the first.** Cause: the base is no
longer at a minimum, so $L$ has a linear term.

**Rehearsal did nothing.** Cause: the rehearsal data does not exercise the skill
that is being lost. You have to measure this, not assume it.

**Anchoring made training unstable.** Cause: {{eq:anchor-penalty}} interacts with
adaptive optimisers (such as Adam), which rescale the penalty's gradient.

## 13. Alternatives

| Alternative | Trades | When |
|---|---|---|
| early stopping on {{eq:stop-on-rate}} | target-task quality | the largest lever; almost always |
| rehearsal | data pipeline work | free; do it by default |
| anchoring / L2-to-base | direction-blindness | when rehearsal data is unavailable |
| EWC ({{cite:kirkpatrick2017ewc}}) | Fisher estimation | theoretically best, rarely worth it |
| LoRA ({{ch:ft-lora}}) | capacity | structural version of the same constraint |
| separate models | serving cost | when the trade is unacceptable |
| lower learning rate | nothing much | not a forgetting remedy |

**The last row is the point of the chapter.** The second-to-last row is the honest
way out. If the exchange rate is bad everywhere, the answer may be **two models**.
{{ch:ft-merging}} asks whether you can then combine them again.

## 14. Evaluation

**Report base capability before and after.** A fine-tuning result without it is
only half a result.

**Report the distance travelled.** It makes runs comparable across settings in a
way that epoch counts do not.

**Report the exchange rate at the checkpoint you chose**, and the $\omega$ or
$R_{\min}$ that chose it.

**Report dataset size and batch size alongside epoch counts.**

**Compare fixes at the same target-task quality, never at the same number of
steps.** Comparing at equal steps really compares distances.

## 15. Advanced Concepts

**The exchange rate as the thing you choose.** {{maturity:EMERGING}}
{{eq:capability-exchange-rate}} reframes fine-tuning as a purchase whose price
keeps rising. Almost no tool shows it, even though you can compute it from data
every run already produces.

**Rehearsal is EWC in disguise.** {{maturity:MATURE}}
{{eq:rehearsal-gradient}} contains $H_A$ automatically, so it approximates Fisher
weighting without estimating anything. **That is why the elegant method lost to the
crude one.**

**Structural versus continuous limits.** {{maturity:MATURE}}
{{ch:ft-lora}} limits movement by restricting which changes are possible.
{{eq:anchor-penalty}} limits it by charging a price for movement. The two can be
combined, and that combination is studied far less than its obviousness deserves.

**No cheap phase the second time.** {{maturity:EMERGING}} The linear term in
{{eq:forgetting-quadratic}} vanishes only for a model sitting at its minimum.
**So adapting a model again and again has very different economics.** And most
real pipelines adapt models in sequence.

**Curriculum as a way of spending distance.** {{maturity:RESEARCH FRONTIER}}
If damage depends on distance and direction, you could order the training data so
the model travels through cheap directions first. This is a well-defined problem
that has hardly been studied outside continual learning.

## 16. Connection to Previous Chapters

{{ch:ft-lora}} is this chapter's foundation in two ways.
{{eq:forgetting-quadratic}} produces the shape of the exchange rate. And
{{eq:learns-less-forgets-less}} is the same trade seen through rank instead of
distance. **LoRA sets a maximum distance through its structure. This chapter
chooses a distance while training runs.**
{{ch:ft-sft}} and {{ch:ft-preference}} both produce runs that this chapter
measures. Preference optimisation is a fine-tune, and it forgets like one.
{{ch:ft-datasets}} supplies the rehearsal data, and its rules about group splits
apply to that data too.
{{ch:dl-optimizers}} explains why {{eq:anchor-penalty}} misbehaves with adaptive
methods.
Looking ahead: {{ch:ft-merging}} covers what to do when the exchange rate is
unacceptable and you need two models after all.

## 17. Exercises

1. Derive {{eq:rate-collapses}} from a quadratic $L$ and an exponential $G$. Find
   where $R = 1$.
2. Use {{eq:distance-is-the-lever}} to predict the damage at half the learning rate
   and twice the steps. Check it against `distance-is-the-lever`.
3. Compute {{eq:epochs-and-distance}} for two projects with the same epoch count
   and a 10× difference in dataset size. Which travels further?
4. In `capability-exchange-rate`, change how well the base model has converged:
   train it for 1,000 steps instead of 4,000. Does the cheap phase survive? Why?
5. Add a second fine-tune, run after the first, to the same listing. Compare its
   exchange rate with the first. Explain the difference using the linear term.
6. Implement {{eq:stop-on-rate}} with $R_{\min} = 1$ and report where it stops.
7. Show that {{eq:rehearsal-gradient}} and {{eq:anchor-penalty}} are the same when
   $H_A = \gamma I$. Say what that assumption means physically.
8. For a model you fine-tune yourself: log base capability at every checkpoint for
   one run, and report the exchange-rate curve.

## 18. Interview Questions

1. What does a fine-tune spend, and what does it buy?
2. Why are the early steps nearly free?
3. What is wrong with stopping on target-task validation loss?
4. Does lowering the learning rate reduce forgetting? Answer carefully.
5. Why is "3 epochs" not advice you can carry between projects?
6. Why does rehearsal beat an L2 penalty toward the base weights?
7. Why is EWC better in theory but unused in practice?
8. How do you tell overfitting from forgetting?
9. Why does a second fine-tune have no cheap phase?
10. You have a fixed amount of effort to spend. Where do you spend it, and why?

## 19. Research Questions

1. {{eq:capability-exchange-rate}} can be computed for every run. What do real
   exchange-rate curves look like across model sizes? Can you predict where they
   cross one?
2. {{eq:lever-ratio}} was 3.5 here. Does the ratio between the stopping lever and
   the damage-reduction lever hold for large models?
3. Rehearsal approximates Fisher weighting without saying so. How close is the
   approximation, and where does explicit EWC still win?
4. Fine-tuning in sequence loses the flat region of the quadratic. Can you
   "re-centre" a model, returning it to a minimum of the combined objective, cheaply
   enough to get that flat region back?
5. If damage depends on direction as well as distance, can you order the training
   data so the model travels through cheap directions first?

## 20. Chapter Summary

**A fine-tune buys new capability with old capability, and the exchange rate
collapses.** Along one run it measured **19.0 → 5.5 → 3.0 → 1.9 → 1.0 → 0.3 →
0.1**. By step 12, task B had gained **59.1%** of its total for **14.6%** of task A.
The remaining 41% cost the other 85%. {{eq:rate-collapses}} shows this shape is
general: damage that grows quadratically against a gain that slows down.

**The standard stopping rule takes the expensive half without asking anyone.** The
lowest target-task validation loss came after **100% of task A had been given up**.
{{eq:joint-stopping}} identifies this as $\omega = 0$. Nobody made that choice. It
was made by the one curve that cannot see the price. **The fix is to run the
base-capability test you already have, at every checkpoint.**

**Learning rate and epochs are mostly one lever.** Across a factor of ten in
learning rate, matched on distance, the damage agreed to within a point or two at
short distances (**10.8 / 12.4 / 10.7**). It differed modestly at long distances
(**63.4 / 70.2 / 76.3**). In {{eq:distance-is-the-lever}}, $\eta$ and $T$ appear
multiplied together. So "lower the learning rate to forget less" works only if you
also stop sooner.

**The fixes are real and small.** Damage went from 36.0% to **27.9%** at the same
new-task skill, a **1.29×** improvement. Rehearsal came narrowly ahead of anchoring,
because {{eq:rehearsal-gradient}} contains $H_A$ and {{eq:anchor-penalty}} does
not. That is the order {{cite:kirkpatrick2017ewc}} predicts, at a size that
explains why nobody implements EWC.

**The levers are not the same size.** Stopping moved the damage by **4.5×**, against
the fixes' **1.29×** ({{eq:lever-ratio}}). **Decide where to stop, then reduce
damage, then tune settings. The usual order of effort is exactly the reverse.**

That leaves one honest way out. Suppose the exchange rate is unacceptable
everywhere: the task really needs more movement than the base skill can afford.
**Then the answer is two models.** Whether you can put them back together is the
subject of {{ch:ft-merging}}.

## 21. Further Reading

{{cite:kirkpatrick2017ewc}} attacks forgetting directly. Read
{{eq:rehearsal-gradient}} alongside it: the paper's Fisher matrix is what rehearsal
supplies without saying so. That is the most useful thing to know about both.
{{cite:biderman2024loralearnsless}} measures the same trade through rank rather
than distance. The two accounts describe the same thing in different coordinates.
{{cite:hu2021lora}} gives the structural version of the limit that this chapter
applies while training runs.
{{cite:zhou2023lima}} covers the small-data setting, where overfitting rather than
forgetting is the main limit. That is the case the standard advice was written for.
{{cite:ouyang2022}} describes a real fine-tuning pipeline in enough detail to see
where base capability was measured and where it was not.
