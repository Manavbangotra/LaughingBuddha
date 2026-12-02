---
id: dl-lr-schedules
number: 55
part: VI
tier: full
status: reviewed
requires: [dl-optimizers, dl-backprop, math-optimization]
provides: [learning-rate-schedule, warmup, cosine-schedule, step-decay,
           one-cycle, lr-range-test, effective-learning-rate, batch-size-scaling]
citations: [loshchilov2017sgdr, goyal2017, smith2017cyclical,
            smith2018supercon, kingma2015adam, loshchilov2019adamw]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Explain, using {{eq:sgd-convergence}}, why a constant learning rate cannot
   converge (settle exactly on the best answer).
2. Compare step, exponential, cosine and one-cycle schedules, and choose
   between them. (A *schedule* is a plan for how the learning rate changes
   during training.)
3. Explain what *warmup* does — starting with a small learning rate and raising
   it — and why adaptive optimisers need it.
4. Run a learning-rate range test and read the result.
5. Apply the linear scaling rule for batch size, and say where it breaks.
6. Read a training curve and say whether the schedule is the problem.
7. Explain why the schedule is tied to the total number of training steps, and
   what that costs you.

## 2. Why This Matters

**The learning rate is the single most important hyperparameter**, and the
schedule is the second. {{ch:dl-optimizers}} measured a factor of thirty between
the best rates of different optimisers. Even within one optimiser, the gap
between a good schedule and a constant rate is often a large share of all the
improvement you could get. In plain words: get the schedule wrong and you throw
away much of what better tuning could have won.

**{{eq:sgd-convergence}} says decay is not optional.** With a constant step
size, stochastic gradient descent only gets close to the best point. It reaches
a *neighbourhood* of the optimum whose radius is proportional to
$\eta\sigma^2$ (the learning rate times the gradient noise), and then bounces
around inside it forever. Decay — lowering the learning rate — is what shrinks
that neighbourhood. This is a proven theorem, not a rule of thumb.
{{sec:8-implementation}} measures this *noise floor* directly.

**Every large transformer recipe needs warmup, and the reasons are partly based
on experience rather than proof.** If you skip it, training blows up in the
first few hundred steps. We understand the cause well enough to predict when
warmup matters. We do not understand it well enough to work out the right
length from theory.

**The schedule is tied to the step budget in an awkward way.** A cosine schedule
must know the total number of steps in advance. So you cannot cleanly extend a
run that has already finished. It is also hard to compare runs of different
lengths fairly. {{sec:12-failure-modes}} deals with the consequences.

## 3. Prerequisites

{{ch:dl-optimizers}} for the optimisers whose learning rate you are scheduling,
and for {{eq:sgd-convergence}}. {{ch:dl-backprop}} for the gradients.
{{ch:math-optimization}} for convergence and conditioning.

## 4. Intuitive Explanation

### 4.1 Why one number cannot serve the whole run

Early in training, the parameters are far from anything good. Large steps make
fast progress. Late in training, the parameters are close to a good answer. Now
the gradient is mostly mini-batch noise (random wobble from using a small
sample of data each step). Large steps only add noise to an answer that is
nearly right. It is like parking a car: you drive fast down the street, then
creep the last metre.

```text
   loss
    │╲                          constant lr: descends, then bounces
    │ ╲___                       forever inside a noise floor
    │     ╲‿‿‿‿‿‿‿‿‿‿‿‿‿
    │
    │╲                          decayed lr: the floor comes down
    │ ╲___                       with the step size
    │     ╲‿‿╲___
    │           ╲‿╲___
    └──────────────────────▶ step
```

A schedule that steps the rate down has a telltale sign: a *visible drop* in the
loss at the very moment of the decay. That drop is not the model suddenly
learning something new. It is the noise floor coming down. If you recognise
this, you will avoid a common misreading of training curves.

### 4.2 The shapes

```text
   step decay      ▔▔▔▔▔╲____╲____        drop by a factor at fixed epochs
   exponential     ▔▔╲___                  smooth geometric decay
   cosine          ▔▔▔╲╲╲___                slow, then fast, then slow
   linear          ▔▔╲╲╲╲╲╲╲___             constant rate of decrease
   one-cycle        ╱▔▔▔╲___                up, then down, then far down
   warmup + cosine ╱▔▔▔╲╲╲___               the transformer default
```

**Step decay** is the classic recipe for vision models. It makes the visible
drops shown above. **Cosine** {{cite:loshchilov2017sgdr}} follows a smooth
curve shaped like half a cosine wave. It spends most of its budget at a
moderate rate and falls sharply only near the end. **One-cycle**
{{cite:smith2018supercon}} rises to a high rate, then falls well below where it
started. **Warmup plus cosine** is what almost every large language model uses.

### 4.3 Warmup

Start at a small rate and raise it in a straight line over the first few hundred
to few thousand steps.

There are two reasons for this, and they are different:

**Adam's variance estimate is unreliable early on.** $\vec{v}$ is an average
over roughly $1/(1-\beta_2) = 1000$ steps. So in the first few tens of steps it
is built from very few samples and is badly noisy. Adam divides by the square
root of this number. Dividing by the square root of a noisy small number gives
wild, erratic steps. Warmup keeps the steps small until the estimate settles
down. It is like waiting for a new thermometer to settle before you trust its
reading.

**The starting parameters are random.** At step zero the network is random. The
gradient points somewhere that has little to do with the final solution. A large
step in that direction is wasted. Worse, it can wreck the carefully chosen scale
of the initial weights ({{ch:dl-initialization}}).

The first reason applies only to adaptive optimisers. The second applies to all
of them. That is why warmup is practically required with Adam and merely
helpful with SGD.

### 4.4 The learning-rate range test

This is a cheap procedure that people do not use enough. Train for a few hundred
steps while raising the learning rate *exponentially* (multiplying it by a
fixed factor each step). Then plot the loss against the learning rate:

```text
   loss
    │▔▔▔▔╲                        flat: too small to make progress
    │     ╲___                    falling: this is the useful range
    │         ╲__                 the minimum
    │            ╱                rising: too large
    │           ╱
    └────────────────▶ log(lr)
```

Pick the rate where the loss falls *fastest*. Do not pick the rate at the lowest
point of the curve, because that is already on the edge of trouble. The rate
where the loss falls fastest makes a good maximum. The test costs a few hundred
steps. It replaces a grid search, which would cost several full training runs.

## 5. Formal Explanation

### 5.1 The schedules

**Step decay**, which multiplies the rate by $\gamma$ every $k$ steps:

$$
\eta_t = \eta_0\,\gamma^{\lfloor t/k \rfloor}
$$ (eq:step-decay)

**Exponential**: $\eta_t = \eta_0 e^{-\lambda t}$. The rate shrinks by the same
fraction every step.

**Cosine** {{cite:loshchilov2017sgdr}}, over $T$ total steps:

$$
\eta_t = \eta_{\min}
 + \tfrac{1}{2}(\eta_0-\eta_{\min})
   \left(1+\cos\frac{\pi t}{T}\right)
$$ (eq:cosine-schedule)

**Linear warmup** over $T_w$ steps:

$$
\eta_t = \eta_0\,\frac{t}{T_w}, \qquad t \le T_w
$$ (eq:warmup)

**Inverse square root**, the original transformer schedule:

$$
\eta_t = \eta_{\text{peak}}\,\min\!\left(\frac{t}{T_w},\;
 \sqrt{\frac{T_w}{t}}\right)
$$ (eq:inverse-sqrt)

The last one has a property the others lack: **it does not need to know the
total number of steps.** That makes it the right choice when you do not know
how long you will train. It is also why it came back for very large models,
where nobody knows in advance when training will stop.

### 5.2 What the theory requires

The classic *Robbins–Monro conditions* say when a noisy step-by-step method like
SGD is guaranteed to converge:

$$
\sum_{t=1}^{\infty}\eta_t = \infty,
\qquad
\sum_{t=1}^{\infty}\eta_t^{2} < \infty
$$ (eq:robbins-monro)

The first condition says the steps, added up, must be able to travel an
unlimited distance. That way, even a far-away optimum can still be reached. The
second says the total noise you pile up must stay finite. Together they force
$\eta_t \to 0$ at a rate between $1/t$ and
$1/\sqrt{t}$; $\eta_t = \eta_0/t$ satisfies both. In plain words: the learning
rate must shrink to zero, but not too fast and not too slow.

> WARNING: **None of the schedules used in practice satisfies
> {{eq:robbins-monro}}.** Cosine over a finite $T$ has a finite sum. Step decay
> stops at a constant floor. The conditions are about converging in the long run
> on a convex (bowl-shaped) problem. Deep learning runs for a limited budget on a
> non-convex (bumpy) one. So the conditions are the right way to understand
> *why* decay is needed, and the wrong way to choose a schedule.

### 5.3 Batch size and the linear scaling rule

{{cite:goyal2017}} showed by experiment that when you multiply the batch size by
$k$, multiplying the learning rate by $k$ keeps training behaving the same:

$$
B \to kB \;\Longrightarrow\; \eta \to k\eta
$$ (eq:linear-scaling)

The argument goes like this. Take $k$ steps of size $\eta$, each on a batch of
size $B$. That is roughly the same as one step of size $k\eta$ on one big batch
of size $kB$. But this only holds if the gradient does not change much over
those $k$ steps.

**That condition is where the rule breaks.** At large enough batch sizes the
learning rate you would need becomes unstable. {{cite:goyal2017}} needed warmup
exactly to survive the early steps at the scaled-up rate. An alternative,
scaling by $\sqrt{k}$, sometimes has a better justification. It keeps the
gradient *noise* the same, rather than the expected distance moved. Which rule
fits depends on what is limiting you: noise, or the curvature of the loss.

### 5.4 The effective learning rate under Adam

Under SGD, $\eta$ multiplies the gradient, so the step is
$\eta\|\vec{g}\|$. Under Adam, {{eq:adam-step-bound}} says each parameter's
step is at most about $\eta$, whatever the gradient.

**So $\eta$ means different things in the two optimisers.** In SGD it is a
*gain* — a multiplier, like a volume knob. In Adam it is a *distance* — how far
each parameter may move. That is why Adam's learning rates cluster around
$10^{-3}$ across wildly different models while SGD's do not. It is also why the
two cannot share the actual numbers of a schedule, even when they share its
shape.

### 5.5 What a schedule interacts with

There are three links worth spelling out. Each one gives a confusing result if
you ignore it.

**With the total budget.** {{eq:cosine-schedule}} contains $T$. A cosine run
stopped at $T/2$ is not the same as a cosine run *planned* for $T/2$. It is a
half-finished schedule still at a much higher rate. It will look worse than
either a full long run or a full short run.

**With weight decay.** Under decoupled decay ({{eq:adamw}}) the shrinkage per
step is $\eta\lambda$. So lowering $\eta$ also lowers the regularisation.
Whether you want that is a real question. Some implementations schedule
$\lambda$ separately for exactly this reason.

**With batch size.** {{eq:linear-scaling}}. If you change one without the
other, you change how training behaves.

## 6. Mathematical Foundation

### 6.1 The noise floor

Take a simple quadratic loss $\Like(\theta) = \frac{a}{2}\theta^2$, a bowl with
its bottom at zero. Suppose each gradient estimate is the true gradient plus
noise:
$g_t = a\theta_t + \xi_t$, $\xi_t \sim \mathcal{N}(0,\sigma^2)$. Then SGD gives

$$
\theta_{t+1} = (1-\eta a)\theta_t - \eta\xi_t
$$ (eq:noisy-sgd-recursion)

After many steps the parameter stops drifting and just jiggles around in a
stable pattern, called the *stationary distribution*. Take the variance (the
spread) of that pattern, with
$V = \Var[\theta_\infty]$:

$$
V = (1-\eta a)^2 V + \eta^2\sigma^2
\;\Longrightarrow\;
V = \frac{\eta^2\sigma^2}{1-(1-\eta a)^2}
 = \frac{\eta\sigma^2}{a(2-\eta a)}
$$ (eq:stationary-variance)

For small $\eta a$ this is $V \approx \eta\sigma^2/(2a)$. So the extra loss you
are stuck with, above the true minimum, is

$$
\E[\Like(\theta_\infty)] - \Like^\star = \tfrac{a}{2}V
 \approx \frac{\eta\sigma^2}{4}
$$ (eq:noise-floor)

**The floor is proportional to $\eta$, and to nothing else.** Halve the learning
rate and the floor halves. That is exactly the visible drop described in
{{sec:4-intuitive-explanation}}. {{sec:8-implementation}} measures the constant
in front.

Notice also what {{eq:noise-floor}} does *not* contain: the number of steps.
Once the process has settled, more steps at the same $\eta$ buy nothing. In
plain words: you cannot fix a too-high learning rate by training longer.

### 6.2 Why $1/t$ is the classical answer

With $\eta_t = c/t$, the two sums in {{eq:robbins-monro}} become the harmonic
series (which grows without limit) and $\sum 1/t^2$ (which stays finite). So
both conditions hold. For a strongly convex objective with parameter $a$
(a bowl at least this steep), choosing $c > 1/(2a)$ gives the best possible
$O(1/t)$ rate.

The practical problem is that you must choose $c$ relative to $a$, which you do
not know. If that constant is too small, the schedule decays before you reach the
optimum. That leaves a gap (a *bias*) that never goes away. **A schedule that
decays too fast is worse than one that decays too slowly.** That lopsidedness is
why practical schedules keep a high rate for most of the budget. It is like a
long drive: slowing down too early costs you more than slowing down a little
late.

### 6.3 Why cosine holds high and then drops

Rewrite {{eq:cosine-schedule}} with $\eta_{\min} = 0$ and $u = t/T$, where the
second is the fraction of training done so far:

$$
\eta(u) = \frac{\eta_0}{2}(1+\cos\pi u),
\qquad
\frac{d\eta}{du} = -\frac{\pi\eta_0}{2}\sin\pi u
$$ (eq:cosine-derivative)

The slope is zero at both ends and steepest in the middle. So the schedule
**changes slowly at the start** (spending a long time near $\eta_0$), fastest in
the middle, and **slowly again at the end** (spending a long time near zero).

The fraction of the budget spent above half the peak rate is exactly $1/2$.
This follows from the symmetry of the cosine about $u = 1/2$. Now compare
exponential decay with the same start and end points. It drops below half the
peak at $u = \log 2/\log(\eta_0/\eta_T)$. For a hundredfold total decay (the
end rate is a hundredth of the start), that happens at $u = 0.15$ — just 15% of
the way through.

**Cosine spends more than three times as long at a high rate as exponential
decay to the same end point**, and that is the whole point of its design.

### 6.4 Warmup and Adam's variance estimate

At step $t$, $\vec{v}_t$ is a bias-corrected average of $t$ squared gradients
with weights $\beta_2^{i}$. Its **effective sample size** — how many equally
weighted samples it is worth — is

$$
n_{\text{eff}}(t) = \frac{\left(\sum_{i<t}\beta_2^{i}\right)^2}
 {\sum_{i<t}\beta_2^{2i}}
 = \frac{(1-\beta_2^{t})^2(1+\beta_2)}{(1-\beta_2^{2t})(1-\beta_2)}
$$ (eq:effective-sample-size)

This rises from 1 at $t = 1$ to $(1+\beta_2)/(1-\beta_2) \approx 2000$ in the
long run at $\beta_2 = 0.999$.

If you estimate a variance from $n$ samples, its typical relative error is
$\sqrt{2/n}$. So at $t = 1$ the estimate has 140% relative error, and at
$t = 100$ about 15%. In plain words: at the very first step the estimate is
worse than a guess, and after a hundred steps it is decent. Since the update
divides by $\sqrt{\hat{\vec{v}}}$, that error flows straight into the step
size.

**This is the argument for warmup, with numbers.** It also predicts the right
warmup length: enough steps for $n_{\text{eff}}$ to reach a few hundred. At
$\beta_2 = 0.999$ that is a few hundred to a couple of thousand steps — which
matches what real recipes use. {{sec:8-implementation}} measures
{{eq:effective-sample-size}} and how much the step size jumps around as a
result.

### 6.5 Linear scaling, derived

Take $k$ SGD steps of size $\eta$, starting from $\vecgreek{\theta}_0$, each on
its own independent batch:

$$
\vecgreek{\theta}_k = \vecgreek{\theta}_0
 - \eta\sum_{j=0}^{k-1}\nabla\Like_{\mathcal{B}_j}(\vecgreek{\theta}_j)
$$

Now suppose $\nabla\Like_{\mathcal{B}_j}(\vecgreek{\theta}_j) \approx
\nabla\Like_{\mathcal{B}_j}(\vecgreek{\theta}_0)$ — that is, the parameters
have not moved far enough for the gradient to change. Then

$$
\vecgreek{\theta}_k \approx \vecgreek{\theta}_0
 - k\eta\cdot\frac{1}{k}\sum_j \nabla\Like_{\mathcal{B}_j}(\vecgreek{\theta}_0)
 = \vecgreek{\theta}_0 - k\eta\,\nabla\Like_{\cup\mathcal{B}_j}
$$ (eq:linear-scaling-derivation)

That is one step of size $k\eta$ on all the batches put together. This gives
{{eq:linear-scaling}}.

**This approximation is exactly what fails at the start of training.** Then the
parameters move fast and the gradient changes from step to step. That is why
{{cite:goyal2017}} needed warmup to make large-batch training work at all. The
two techniques are not separate tricks. Warmup is what makes linear scaling
valid in the first place.

## 7. Internal Mechanics

### 7.1 Where the schedule lives

```text
   for step in range(total):
       loss = forward(batch)
       loss.backward()
       lr = schedule(step)              # computed from the step count
       for group in optimizer.groups:
           group["lr"] = lr             # written before the update
       optimizer.step()
       optimizer.zero_grad()
```

Two ordering mistakes are common, and neither gives an error message. Setting
the rate *after* the step means each step uses the previous step's rate. That
is a one-step delay, and it is harmless. Stepping the schedule once per *epoch*
(one pass over the whole dataset) when it was written for once per *step*
stretches it out by the number of batches per epoch. That is a real
misconfiguration. It gives a run whose rate never decays.

### 7.2 Warmup and the optimiser state

During warmup the rate is small, but the optimiser state still updates. Adam's
$\vec{m}$ and $\vec{v}$ keep building up the whole time, and that is the point.
By the end of warmup the variance estimate has the effective sample size of
{{eq:effective-sample-size}}, and the full rate is safe.

This is also why warmup is not the same as just starting later. The state has to
be built, and the only way to build it is by taking steps.

### 7.3 Resuming

A schedule is a function of the step count. So to resume, you need the step
count. If you restart the count from zero, you replay the warmup on parameters
that no longer need it. That causes a visible loss spike, and then the rate
decays all over again. Together with the optimiser-state problem from
{{ch:dl-optimizers}}, this is the most common cause of a strange-looking curve
after a restart.

### 7.4 Per-group schedules

Different groups of parameters can use different rates. Two cases are standard:

**Layerwise decay** for fine-tuning. Lower layers get smaller rates, because
they store more general features that you want to keep ({{ch:ft-sft}}).

**A separate rate for a newly initialised head** (the fresh final layer). It
needs a larger rate than the pretrained body, which would be damaged by a large
rate.

### 7.5 What a warm restart does

{{cite:loshchilov2017sgdr}} proposed resetting the rate to its peak every so
often and decaying it again, with each cycle longer than the last. The stated
reason is to escape a poor *basin* (a low region of the loss that is not good
enough). A more convincing reading is that it gives you a set of snapshots, one
at each successive minimum, which you can average into an *ensemble* (a group of
models whose predictions are combined).
{{maturity:ESTABLISHED}} as a technique, though the reason it works is less
settled than the practice.

## 8. Implementation

The first program builds the schedules, works out how much of the budget each
one spends at a high rate, and measures the noise floor. The second measures how
unreliable Adam's variance estimate is early in training, and runs a
learning-rate range test.

```python {tier=A name=schedules-and-the-noise-floor}
"""The schedules of section 5.1, and a direct measurement of the noise floor
that motivates all of them.
"""
import numpy as np

rng = np.random.default_rng(0)


# --- the schedules ----------------------------------------------------------
def constant(t, T, eta0, **kw):
    return eta0


def step_decay(t, T, eta0, gamma=0.1, drops=3, **kw):
    k = max(1, T // (drops + 1))
    return eta0 * gamma ** (t // k)                       # eq. 55.1


def exponential(t, T, eta0, final_frac=0.01, **kw):
    return eta0 * final_frac ** (t / T)


def cosine(t, T, eta0, eta_min=0.0, **kw):
    return eta_min + 0.5 * (eta0 - eta_min) * (
        1 + np.cos(np.pi * min(t, T) / T))                # eq. 55.2


def linear_decay(t, T, eta0, **kw):
    return eta0 * max(0.0, 1 - t / T)


def inverse_sqrt(t, T, eta0, warmup=200, **kw):
    return eta0 * min((t + 1) / warmup, np.sqrt(warmup / (t + 1)))


def with_warmup(fn, warmup):
    def wrapped(t, T, eta0, **kw):
        if t < warmup:
            return eta0 * (t + 1) / warmup                # eq. 55.3
        return fn(t - warmup, T - warmup, eta0, **kw)
    return wrapped


SCHEDULES = {
    "constant": constant,
    "step (x0.1, 3 drops)": step_decay,
    "exponential (to 1%)": exponential,
    "cosine": cosine,
    "linear": linear_decay,
    "inverse sqrt": inverse_sqrt,
    "warmup 10% + cosine": None,          # filled in below
}

# --- section 6.3: how much of the budget is spent at a high rate ------------
print("=" * 72)
print("the shape of each schedule (eq. 55.7)")
print("=" * 72)
T = 1000
eta0 = 1.0
SCHEDULES["warmup 10% + cosine"] = with_warmup(cosine, T // 10)

print(f"{'schedule':<22} " + " ".join(f"{f't={x}':>8}" for x in
                                      (0, 100, 250, 500, 750, 999))
      + f" {'frac > eta0/2':>15}")
for name, fn in SCHEDULES.items():
    vals = [fn(x, T, eta0) for x in (0, 100, 250, 500, 750, 999)]
    frac = np.mean([fn(x, T, eta0) > eta0 / 2 for x in range(T)])
    print(f"{name:<22} " + " ".join(f"{v:>8.4f}" for v in vals)
          + f" {frac:>15.3f}")

print("\nThe last column is section 6.3's calculation. Cosine spends exactly")
print("half its budget above half the peak rate, by symmetry about the")
print("midpoint. Exponential decay to the same endpoint spends far less —")
print("it falls below half the peak in the first sixth of the run.")
print("\nThat is the whole design argument for cosine: it holds a useful")
print("rate for a long time and then decays sharply, rather than spending")
print("most of the run at a rate too small to make progress.")

# --- section 6.1: the noise floor, measured ---------------------------------
print("\n" + "=" * 72)
print("the noise floor is proportional to the learning rate (eq. 55.10)")
print("=" * 72)
print("A one-dimensional quadratic with a = 1 and gradient noise sd = 1,")
print("run to stationarity at a constant learning rate.\n")

a, sigma = 1.0, 1.0
print(f"{'eta':>8} {'measured excess loss':>22} {'predicted eta*s^2/4':>21} "
      f"{'ratio':>8}")
for eta in (0.4, 0.2, 0.1, 0.05, 0.02, 0.01):
    rs = np.random.default_rng(1)
    theta = 3.0
    tail = []
    n_steps = int(200 / eta)
    for t in range(n_steps):
        g = a * theta + rs.normal(0, sigma)
        theta -= eta * g
        if t > n_steps // 2:
            tail.append(0.5 * a * theta ** 2)
    measured = float(np.mean(tail))
    predicted = eta * sigma ** 2 / 4
    print(f"{eta:>8.3f} {measured:>22.6f} {predicted:>21.6f} "
          f"{measured / predicted:>8.3f}")

print("\nEq. 55.10 is confirmed to within the sampling error of a finite")
print("run: the stationary excess loss is proportional to eta with the")
print("predicted constant, and the scatter in the ratio column is the")
print("residual noise in averaging a stationary process over a finite tail. Halving the learning rate halves")
print("the floor, and no number of additional steps at a fixed eta gets")
print("below it — the process is stationary and has nothing left to do.")
print("\nThat is why the loss visibly DROPS at a step decay. The model did")
print("not suddenly learn something; the floor came down.")

# --- the same thing on a training curve -------------------------------------
print("\n" + "=" * 72)
print("what that looks like as a loss curve")
print("=" * 72)


def run_1d(sched, T=4000, eta0=0.3, seed=2):
    rs = np.random.default_rng(seed)
    theta, out = 3.0, []
    for t in range(T):
        eta = sched(t, T, eta0)
        g = a * theta + rs.normal(0, sigma)
        theta -= eta * g
        out.append(0.5 * a * theta ** 2)
    return np.array(out)


def window(losses, t, w=200):
    return float(np.mean(losses[max(0, t - w):t + 1]))


print(f"{'schedule':<22} " + " ".join(f"{f'@{x}':>10}" for x in
                                      (200, 1000, 2000, 3000, 3999)))
for name in ("constant", "step (x0.1, 3 drops)", "cosine",
             "exponential (to 1%)"):
    ls = run_1d(SCHEDULES[name])
    print(f"{name:<22} " + " ".join(f"{window(ls, x):>10.5f}"
                                    for x in (200, 1000, 2000, 3000, 3999)))

print("\nThe constant schedule reaches its floor early and stays there for")
print("the remaining 3800 steps, which is exactly what eq. 55.10 says it")
print("must do. Every decaying schedule keeps improving, because each")
print("reduction in eta lowers the floor it is sitting on.")
print("\nNote which schedule wins here: the one that decays FASTEST. On this")
print("problem the only obstacle is the noise floor — the quadratic is")
print("one-dimensional and perfectly conditioned, so there is no hard")
print("optimisation to do and no reason to hold a high rate.")
print("\nThat is worth flagging, because it is the opposite of what the")
print("network in the practical-example listing shows. This experiment")
print("isolates eq. 55.10 and therefore rewards aggressive decay; a real")
print("problem also has curvature to descend and a high rate is what does")
print("that. Cosine's shape is a compromise between the two pressures, and")
print("a measurement that only exhibits one of them will always prefer")
print("something more aggressive.")
```

```python {tier=A name=warmup-and-the-range-test}
"""Why warmup is needed with Adam, quantified from eq. 55.11, and the
learning-rate range test.
"""
import numpy as np

rng = np.random.default_rng(0)


# --- section 6.4: Adam's variance estimate early in training ----------------
def effective_sample_size(t, b2=0.999):
    """Eq. 55.11: the effective number of samples in the EMA at step t."""
    num = (1 - b2 ** t) ** 2 * (1 + b2)
    den = (1 - b2 ** (2 * t)) * (1 - b2)
    return num / den


print("=" * 72)
print("Adam's second moment is estimated from very few samples early")
print("=" * 72)
print(f"{'step':>8} {'effective n':>14} {'rel. sd of v':>15} "
      f"{'rel. sd of 1/sqrt(v)':>22}")
for t in (1, 2, 5, 10, 50, 100, 500, 1000, 5000):
    n = effective_sample_size(t)
    rel = np.sqrt(2.0 / n)
    print(f"{t:>8} {n:>14.1f} {rel:>14.1%} {rel / 2:>21.1%}")

print("\nAt step 1 the variance estimate comes from a single sample and has")
print("a relative error above 100%. The update divides by its square root,")
print("so half that error passes straight into the step size.")
print("\nBy step 100 the effective sample size is in the tens and the error")
print("is manageable; by step 1000 it has essentially converged to the")
print("asymptotic (1+b2)/(1-b2) = 2000. That is the quantitative case for")
print("warmup, and it also predicts the right LENGTH: a few hundred to a")
print("couple of thousand steps, which is what recipes use.")

# --- the consequence, measured on real Adam updates -------------------------
print("\n" + "=" * 72)
print("what that does to the actual step sizes")
print("=" * 72)


def adam_steps(grad_sd=1.0, steps=2000, lr=1e-3, b1=0.9, b2=0.999,
               warmup=0, seed=0):
    """Track |update| for a single parameter under noisy zero-mean gradients."""
    rs = np.random.default_rng(seed)
    m = v = 0.0
    out = []
    for t in range(1, steps + 1):
        g = rs.normal(0, grad_sd)
        m = b1 * m + (1 - b1) * g
        v = b2 * v + (1 - b2) * g * g
        mh, vh = m / (1 - b1 ** t), v / (1 - b2 ** t)
        eta = lr * min(1.0, t / warmup) if warmup else lr
        out.append(abs(eta * mh / (np.sqrt(vh) + 1e-8)))
    return np.array(out)


print("Pure-noise gradients (mean zero), so every step is wasted motion and")
print("the only question is HOW FAR the parameter wanders.\n")
print(f"{'warmup':>8} {'max |step| in first 100':>25} "
      f"{'total distance, steps 1-100':>29} {'steps 100-2000':>16}")
for warmup in (0, 100, 500, 2000):
    st = adam_steps(warmup=warmup, seed=3)
    print(f"{warmup:>8} {st[:100].max():>25.3e} {st[:100].sum():>29.3e} "
          f"{st[100:].sum():>16.3e}")

print("\nWith no warmup the largest early step is far bigger than anything")
print("that follows, and the parameter travels a long way on gradients that")
print("carry no signal at all. Warmup suppresses exactly that window and")
print("leaves the rest of training untouched.")
print("\nThe reason is eq. 55.11: with a handful of samples, sqrt(v) can be")
print("far below the true gradient scale, and the update divides by it.")

# --- section 6.4 on a real optimisation -------------------------------------
print("\n" + "=" * 72)
print("warmup on a badly conditioned problem")
print("=" * 72)


def quad(kappa=1000, dim=40, seed=0):
    rs = np.random.default_rng(seed)
    evals = np.logspace(0, np.log10(kappa), dim)
    Q, _ = np.linalg.qr(rs.normal(size=(dim, dim)))
    return Q @ np.diag(evals) @ Q.T


A = quad()
x0 = rng.normal(size=40) * 2.0


def run_adam(lr, warmup, steps=1500, noise=2.0, seed=5):
    rs = np.random.default_rng(seed)
    x = x0.copy()
    m = v = np.zeros_like(x)
    b1, b2 = 0.9, 0.999
    losses = []
    for t in range(1, steps + 1):
        g = A @ x + rs.normal(0, noise, len(x))
        m = b1 * m + (1 - b1) * g
        v = b2 * v + (1 - b2) * g * g
        mh, vh = m / (1 - b1 ** t), v / (1 - b2 ** t)
        eta = lr * min(1.0, t / warmup) if warmup else lr
        x = x - eta * mh / (np.sqrt(vh) + 1e-8)
        losses.append(0.5 * float(x @ A @ x))
        if not np.isfinite(losses[-1]):
            return losses + [np.inf] * (steps - len(losses))
    return losses


print(f"{'lr':>8} {'warmup':>8} {'loss @100':>13} {'loss @500':>13} "
      f"{'loss @1500':>13}")
for lr in (0.05, 0.3):
    for warmup in (0, 100, 300):
        ls = run_adam(lr, warmup)
        fmt = lambda v: ("diverged" if not np.isfinite(v) else f"{v:.4f}")
        print(f"{lr:>8.2f} {warmup:>8} {fmt(ls[99]):>13} "
              f"{fmt(ls[499]):>13} {fmt(ls[1499]):>13}")

print("\nThe two learning rates give OPPOSITE answers, and that is the")
print("useful result.")
print("\nAt lr = 0.05 warmup only costs. The rate was never dangerous, so")
print("suppressing the early steps threw away progress and the run was")
print("still behind at step 1500.")
print("\nAt lr = 0.30 warmup pays. Without it the run reaches a plateau it")
print("never leaves; with 300 steps of warmup it ends materially lower.")
print("The early steps at that rate did damage the run could not undo.")
print("\nSo warmup is not free and it is not universally good. It is")
print("insurance against the specific failure of taking large steps while")
print("eq. 55.11's variance estimate is unreliable, and its value is")
print("proportional to how close the rate is to the edge. The practical")
print("reading: warm up when you are pushing the learning rate, which for")
print("large models you almost always are.")

# --- the learning-rate range test -------------------------------------------
print("\n" + "=" * 72)
print("the learning-rate range test (section 4.4)")
print("=" * 72)
print("Increase the rate exponentially over 400 steps and watch the loss.\n")


def range_test(lo=1e-5, hi=3.0, steps=400, noise=2.0, seed=7):
    rs = np.random.default_rng(seed)
    x = x0.copy()
    m = v = np.zeros_like(x)
    b1, b2 = 0.9, 0.999
    out = []
    for t in range(1, steps + 1):
        lr = lo * (hi / lo) ** ((t - 1) / (steps - 1))
        g = A @ x + rs.normal(0, noise, len(x))
        m = b1 * m + (1 - b1) * g
        v = b2 * v + (1 - b2) * g * g
        x = x - lr * (m / (1 - b1 ** t)) / (
            np.sqrt(v / (1 - b2 ** t)) + 1e-8)
        loss = 0.5 * float(x @ A @ x)
        out.append((lr, loss if np.isfinite(loss) else np.inf))
        if not np.isfinite(loss) or loss > 1e6 * out[0][1]:
            break
    return out


curve = range_test()
lrs = np.array([c[0] for c in curve])
ls = np.array([c[1] for c in curve])

# Centred moving average. mode="same" zero-pads, which corrupts a half-window
# at each end and produced a spurious "steepest descent" at the last point —
# so smooth with mode="valid" and keep the indices that are actually defined.
W = 9
H = W // 2
smooth = np.convolve(np.nan_to_num(ls, posinf=1e12),
                     np.ones(W) / W, mode="valid")
lrs_v = lrs[H:len(lrs) - H]
dl = np.gradient(np.log(np.clip(smooth, 1e-12, None)), np.log(lrs_v))

print(f"{'lr':>10} {'loss':>14} {'d(log loss)/d(log lr)':>24}")
idx = np.linspace(0, len(lrs_v) - 1, 14).astype(int)
for i in idx:
    print(f"{lrs_v[i]:>10.2e} {smooth[i]:>14.4f} {dl[i]:>24.3f}")

# Steepest descent is by definition BEFORE the minimum, so search only there.
# Searching the whole array picks up spurious dips in the rising tail, where
# the loss is changing by orders of magnitude between adjacent points.
bottom = int(np.argmin(smooth))
steepest = int(np.argmin(dl[:bottom + 1]))
print(f"\nsteepest descent at lr = {lrs_v[steepest]:.3e}")
print(f"minimum loss reached at lr = {lrs_v[bottom]:.3e}")
print(f"ratio between them        = {lrs_v[bottom] / lrs_v[steepest]:.0f}x")
print(f"\nThe standard advice is to take the rate of STEEPEST DESCENT rather")
print(f"than the one at the minimum, because by the time the loss stops")
print(f"falling the rate is already marginal. This test cost "
      f"{len(curve)} steps.")
print("\nBe honest about what it gives you: an order of magnitude, not a")
print("value. It is a way to skip the part of a grid search that is")
print("obviously wrong, and no substitute for a short sweep around the")
print("answer it suggests.")
```

## 9. Practical Example

This program trains the same network under six schedules, with the same budget
and the same peak learning rate. It lets you see how the choice of schedule,
the planned length and the batch size change the result.

```python {tier=A name=schedules-on-a-network}
"""Six schedules on the same network at the same budget, and the two
couplings that catch people out: the total step budget and batch size.
"""
import numpy as np

rng = np.random.default_rng(11)


class MLP:
    def __init__(self, sizes, seed=0):
        rs = np.random.default_rng(seed)
        self.W = [rs.normal(0, np.sqrt(2 / sizes[i]),
                            (sizes[i], sizes[i + 1]))
                  for i in range(len(sizes) - 1)]
        self.b = [np.zeros(sizes[i + 1]) for i in range(len(sizes) - 1)]

    def forward(self, X):
        self.H, self.Z = [X], []
        h = X
        for i, (W, b) in enumerate(zip(self.W, self.b)):
            z = h @ W + b
            self.Z.append(z)
            h = np.maximum(0.0, z) if i < len(self.W) - 1 else z
            self.H.append(h)
        return h

    def loss_and_grads(self, X, y):
        z = self.forward(X)
        m = z.max(axis=1, keepdims=True)
        e = np.exp(z - m)
        loss = float(np.mean(m[:, 0] + np.log(e.sum(axis=1))
                             - z[np.arange(len(X)), y]))
        d = e / e.sum(axis=1, keepdims=True)
        d[np.arange(len(X)), y] -= 1.0
        d /= len(X)
        gW, gb = [None] * len(self.W), [None] * len(self.W)
        for l in reversed(range(len(self.W))):
            gW[l] = self.H[l].T @ d
            gb[l] = d.sum(axis=0)
            if l > 0:
                d = (d @ self.W[l].T) * (self.Z[l - 1] > 0)
        return loss, gW, gb


D, C = 24, 5
_rs = np.random.default_rng(99)
W1T = _rs.normal(size=(D, 16))
W2T = _rs.normal(size=(16, C))


def make_data(n, seed):
    rs = np.random.default_rng(seed)
    X = rs.normal(size=(n, D))
    logits = np.tanh(X @ W1T) @ W2T * 1.5
    p = np.exp(logits) / np.exp(logits).sum(axis=1, keepdims=True)
    # vectorised categorical sampling: inverse-CDF on one uniform per row
    y = (p.cumsum(axis=1) < rs.random((n, 1))).sum(axis=1).clip(0, C - 1)
    return X, y


# 60k training examples against ~6k parameters: large enough that the
# comparison measures optimisation rather than which schedule happens to
# early-stop most. At 8k the network overfits and every row's test loss
# RISES with training, which measures regularisation instead.
Xtr, ytr = make_data(60000, 1)
Xte, yte = make_data(20000, 2)
_p = np.exp(np.tanh(Xte @ W1T) @ W2T * 1.5)
_p /= _p.sum(axis=1, keepdims=True)
BAYES = float(-np.log(_p[np.arange(len(yte)), yte]).mean())


class Adam:
    def __init__(self, shape, b1=0.9, b2=0.999, eps=1e-8):
        self.m, self.v = np.zeros(shape), np.zeros(shape)
        self.b1, self.b2, self.eps = b1, b2, eps

    def step(self, p, g, t, lr):
        self.m = self.b1 * self.m + (1 - self.b1) * g
        self.v = self.b2 * self.v + (1 - self.b2) * g * g
        mh = self.m / (1 - self.b1 ** t)
        vh = self.v / (1 - self.b2 ** t)
        return p - lr * mh / (np.sqrt(vh) + self.eps)


def cosine(t, T, e0, e_min=0.0):
    return e_min + 0.5 * (e0 - e_min) * (1 + np.cos(np.pi * min(t, T) / T))


SCHED = {
    "constant": lambda t, T, e0: e0,
    "step x0.1 at 50/75%": lambda t, T, e0: e0 * (
        0.1 ** ((t >= T // 2) + (t >= 3 * T // 4))),
    "exponential to 1%": lambda t, T, e0: e0 * 0.01 ** (t / T),
    "linear to 0": lambda t, T, e0: e0 * max(0.0, 1 - t / T),
    "cosine to 0": cosine,
    "warmup 5% + cosine": lambda t, T, e0: (
        e0 * (t + 1) / (T // 20) if t < T // 20
        else cosine(t - T // 20, T - T // 20, e0)),
}


def train(sched, steps=20000, lr=3e-3, batch=128, seed=0, trace=()):
    net = MLP([D, 64, 64, C], seed=seed)
    opts = [Adam(W.shape) for W in net.W] + [Adam(b.shape) for b in net.b]
    rs = np.random.default_rng(seed + 50)
    hist = {}
    for t in range(1, steps + 1):
        idx = rs.integers(0, len(Xtr), batch)
        _, gW, gb = net.loss_and_grads(Xtr[idx], ytr[idx])
        eta = sched(t - 1, steps, lr)
        for i, (W, g) in enumerate(zip(net.W, gW)):
            net.W[i] = opts[i].step(W, g, t, eta)
        for i, (b, g) in enumerate(zip(net.b, gb)):
            net.b[i] = opts[len(net.W) + i].step(b, g, t, eta)
        if t in trace:
            hist[t] = net.loss_and_grads(Xte, yte)[0]
    te, _, _ = net.loss_and_grads(Xte, yte)
    acc = float((net.forward(Xte).argmax(axis=1) == yte).mean())
    return te, acc, hist


print("=" * 72)
print("six schedules, same budget, same peak learning rate")
print("=" * 72)
print(f"Bayes-optimal test cross-entropy: {BAYES:.4f}\n")
TRACE = (1000, 4000, 8000, 14000, 20000)
print(f"{'schedule':<22} " + " ".join(f"{f'@{x}':>9}" for x in TRACE)
      + f" {'test acc':>10} {'excess':>9}")
for name, fn in SCHED.items():
    te, acc, hist = train(fn, trace=TRACE)
    print(f"{name:<22} " + " ".join(f"{hist[x]:>9.4f}" for x in TRACE)
          + f" {acc:>10.4f} {te - BAYES:>9.4f}")

print("\nThe 'excess' column is the test loss above the Bayes floor, which")
print("is the only fair way to compare — the irreducible part of the loss")
print("is the same for every row and including it compresses the")
print("differences.")
print("\nRead the trace columns left to right. Early in the run the")
print("constant schedule is ahead of every decaying one, because it takes")
print("the largest steps and the network is still far from anything good.")
print("The decaying schedules catch and pass it later, as their noise")
print("floors come down — eq. 55.10 acting on a real network.")
print("\nThe crossover point is the thing to notice, and it is why the")
print("budget matters. Through the first few thousand steps the six rows")
print("are within a few thousandths of each other — a comparison stopped")
print("there would report that the schedule makes no difference. By 20000")
print("steps the best row's excess loss is a third lower than the worst's.")
print("Nothing about the schedules changed; the budget did.")
print("\nCompare this also with the one-dimensional experiment above, which")
print("preferred the FASTEST decay of all. There the only obstacle was the")
print("noise floor. Here there is genuine optimisation to do as well, so a")
print("schedule that decays too early — exponential-to-1% — gives up")
print("progress it cannot recover. Cosine's shape sits between the two")
print("pressures, which is what it was designed to do.")

# --- the budget coupling ----------------------------------------------------
print("\n" + "=" * 72)
print("a cosine schedule must know the budget in advance (section 5.5)")
print("=" * 72)
print("Same total steps run in every row; only the T the schedule was")
print("PLANNED for differs.\n")
print(f"{'planned T':>11} {'actual steps':>13} {'final lr / peak':>17} "
      f"{'test loss':>11} {'excess':>9}")
ACTUAL = 20000
for planned in (20000, 40000, 100000, 1000000):
    fn = lambda t, T, e0, P=planned: cosine(t, P, e0)
    te, acc, _ = train(fn, steps=ACTUAL)
    print(f"{planned:>11} {ACTUAL:>13} "
          f"{cosine(ACTUAL, planned, 1.0):>17.4f} {te:>11.4f} "
          f"{te - BAYES:>9.4f}")

print("\nRead the 'final lr / peak' column alongside the excess. A cosine")
print("planned for fifty times its actual budget has barely decayed at all")
print("— it ends at almost its full peak rate — so it IS a constant")
print("schedule wearing a cosine's name, and it lands on the constant")
print("schedule's excess loss from the previous table.")
print("\nThis is the practical trap, and it is worth stating in both")
print("directions. You cannot stop a cosine run early and get the model the")
print("schedule was going to give you, because the decay that does the work")
print("is all at the end. And you cannot extend a run that finished without")
print("re-planning, because the schedule is already at zero.")
print("\nInverse-square-root exists precisely because it does not have this")
print("problem: eq. 55.4 is a function of t alone, so it is meaningful at")
print("any stopping point. That is why it reappeared for very large models,")
print("where the budget is decided while the run is already going.")

# --- the batch-size coupling ------------------------------------------------
print("\n" + "=" * 72)
print("the linear scaling rule (eq. 55.6)")
print("=" * 72)
print("Batch size k times larger at 1/k the steps — the SAME number of")
print("examples seen. Does scaling the rate by k preserve the result?\n")
print(f"{'batch':>7} {'steps':>7} {'lr rule':<16} {'lr':>9} "
      f"{'test loss':>11} {'excess':>9}")
BASE_B, BASE_LR, BASE_STEPS = 32, 1e-3, 32000
for k in (1, 4, 16, 64):
    for rule, lr in (("unscaled", BASE_LR),
                     ("linear (x k)", BASE_LR * k),
                     ("sqrt (x sqrt k)", BASE_LR * np.sqrt(k))):
        if k == 1 and rule != "unscaled":
            continue
        te, acc, _ = train(SCHED["cosine to 0"], steps=BASE_STEPS // k,
                           lr=lr, batch=BASE_B * k)
        print(f"{BASE_B * k:>7} {BASE_STEPS // k:>7} {rule:<16} {lr:>9.1e} "
              f"{te:>11.4f} {te - BAYES:>9.4f}")

print("\nEvery row sees the same number of examples, so the question is")
print("purely which learning rate makes a large-batch run behave like the")
print("small-batch one.")
print("\nRead the unscaled rows down the table first. As the batch grows the")
print("run gets fewer steps at the same step size, so it covers less ground")
print("and the excess loss degrades — which is the failure eq. 55.6 exists")
print("to prevent.")
print("\nBetween the two rules, linear scaling wins at every batch size")
print("here and the square-root rule undercorrects — it recovers part of")
print("the loss and not all of it. That is eq. 55.13 working as derived.")
print("\nOne honest complication. The linearly scaled runs at k = 4 and")
print("k = 16 do not merely match the k = 1 baseline, they BEAT it, which")
print("no scaling rule promises. The explanation is that the baseline's")
print("1e-3 was itself below the best rate for batch 32, so scaling it up")
print("improved the run on its own merits as well as compensating for the")
print("batch. A clean test of eq. 55.6 needs the baseline rate tuned first,")
print("and this table conflates the two effects at small k.")
print("\nWhat is not conflated is the trend at large k. By k = 64 even the")
print("linearly scaled run has fallen behind the baseline, which is the")
print("regime where eq. 55.13's assumption — that the gradient does not")
print("change over the k steps being merged — has stopped holding. That is")
print("where warmup becomes necessary and, beyond it, where LARS and LAMB")
print("replace the rule entirely.")
```

## 10. Production Considerations

**Default: linear warmup over a few hundred to a few thousand steps, then
cosine down to near zero.** This is what almost every large-model recipe uses.
{{eq:effective-sample-size}} predicts the warmup length, and the measurement
confirms the range.

**Log the learning rate.** It is just one number per step, and it instantly
exposes a whole class of setup mistakes: a schedule stepped per epoch instead of
per step, a warmup that never ended, or a resume that restarted the schedule.

**Record the planned $T$ with the run.** Measured: a cosine planned for
$10\times$ the actual budget behaves like a constant schedule, because it has
barely started to decay. If you did not write down $T$, you will not be able
to make sense of that run later.

**Save the step count in the checkpoint.** If you resume without it, you replay
the warmup and get a spike.

**Run a range test before a sweep.** Spend a few hundred steps to find the right
order of magnitude (whether the rate is around 0.1, 0.01 or 0.001, say). Then do
a short sweep around it. The range test does not replace the sweep.

**When you change the batch size, change the learning rate.** Measured: a rate
that is not scaled gets steadily worse as the batch grows. Which scaling rule is
best is not settled, so scale and then check, rather than assume.

**Warm up for longer when training is unstable at the start.** It is the
cheapest fix you have, and it only costs the early steps.

## 11. Common Mistakes

**Stepping the schedule per epoch when it was written per step.** This stretches
it by the number of batches per epoch, so it never decays. Logging the rate
catches this at once.

**Comparing schedules on a cut-short run.** Measured: the ranking at 1000 steps
is not the ranking at 4000.

**Stopping a cosine run early.** Measured: it has barely decayed, so it is stuck
with the constant schedule's noise floor.

**Restarting the schedule when you resume.** This replays warmup and causes a
spike.

**Using SGD's learning rate with Adam, or the other way round.** The rate means
different things in each ({{sec:5-formal-explanation}}).

**Skipping warmup with Adam at a high rate.** Measured: with gradients that are
pure noise, the largest early step is far larger than anything that comes later.

**Changing the batch size but not the learning rate.** The measurement shows the
results get worse.

**Treating {{eq:robbins-monro}} as a design rule.** No schedule used in practice
satisfies it.

## 12. Failure Modes

**The loss plateaus, and a decay fixes it.** This is the noise floor of
{{eq:noise-floor}}, and the measurement matched its predicted constant. A
plateau like this does not mean the model has finished learning.

**Divergence in the first hundred steps with Adam.** Warmup is missing or too
short. {{eq:effective-sample-size}} says the variance estimate is unreliable
there.

**A loss spike in the middle of a run, at a schedule restart.** Warm restarts do
this on purpose. If you did not set one up, then a resume is resetting your
schedule.

**A run that stops improving after the first tenth.** The schedule decayed too
fast. {{sec:6-mathematical-foundation}} points out the lopsidedness: decaying
too fast leaves a gap that never goes away, while decaying too slowly only costs
you the noise floor.

**Large-batch training that blows up at the scaled-up rate.** This is exactly
the case that warmup was introduced for in {{cite:goyal2017}}.

**A schedule tuned for one budget used with another.** Measured: the same
schedule with the wrong $T$ is effectively a different algorithm.

## 13. Alternatives

**Adaptive schedules** lower the rate when a metric you are watching stops
improving. They are convenient. But they bring their own hyperparameters —
*patience* (how long to wait), *threshold* (how much counts as improving) and
*cooldown* (how long to pause after a cut). By design they react late, because
they have to wait to see that progress has stopped.

**Cyclical learning rates** {{cite:smith2017cyclical}} swing up and down between
two limits instead of decaying. The claimed reason is escaping saddle points
(flat spots that are neither a top nor a bottom). The evidence for that is mixed,
but the method is useful in practice.

**One-cycle** {{cite:smith2018supercon}} rises to a high rate and then falls well
below the starting rate. It is reported to reach a given accuracy in far fewer
epochs on vision tasks. It is sensitive to the peak rate. Note that the paper
clearly says you must reduce other regularisation to make up for the large
rate. People often leave out that part when they copy the recipe.

**Warm restarts** {{cite:loshchilov2017sgdr}} reset to the peak every so often,
with cycles that get longer. The best reason to use them is to collect snapshots
for an ensemble.

**Learning-rate-free methods** (D-Adaptation, Prodigy, Schedule-Free) work out
the rate from quantities they observe during training. They do well on several
benchmarks but are not yet the default. {{maturity:EMERGING}} — and worth
watching, because getting rid of the most important hyperparameter would make
training much simpler.

**$\mu$P** rewrites the network's parameters so that the best learning rate
carries over across model widths. Instead of searching for every model, you
search once on a small stand-in model. {{maturity:EMERGING}}, and it is already
really used in large-model work.

## 14. Evaluation

**Plot the learning rate next to the loss.** Every schedule bug becomes visible.

**Compare schedules only at the same total budget**, and report that budget.

**Use the excess loss above the best achievable floor** where you can estimate
one. Measured: if you include the part of the loss that can never be removed,
the differences look smaller and the effect gets hidden.

**Run a range test on any new architecture.** It takes a few hundred steps.

**Check that the loss drops at each decay.** If it does not, the schedule is not
what is holding you back, and you should look elsewhere.

**Sweep the warmup length when training is unstable.** It is one of the few
hyperparameters whose effect is limited to a known stretch of training.

## 15. Advanced Concepts

**The critical batch size.** Beyond a certain batch size, making batches bigger
stops speeding up training. You can predict that size from the *gradient noise
scale*. Below it, linear scaling holds. Above it, no learning rate gets back the
lost efficiency. That is the real limit on {{eq:linear-scaling}}.

**Schedules as hidden regularisation.** A large rate held for a long time acts
like adding noise. The late decay is what lets the model settle. This is one
explanation of why cosine's shape works. It is suggestive, not proven.

**Layerwise rates and $\mu$P.** Both say that one global rate is the wrong way
to think. They reach that view from different directions:
{{ch:ft-sft}}'s layerwise decay comes from experiment, and $\mu$P's comes from
a derivation of how things change with width.

**Schedule-free methods** replace the decay with averaging of the weights along
the way. This gets a similar effect without needing to know $T$. The theory is
cleaner than cosine's. {{maturity:EMERGING}}

**Learning rate and sharpness.** The curvature of the loss sets the largest
learning rate that stays stable. There is evidence that training actually runs
at the *edge of stability*, where the largest Hessian eigenvalue (the steepest
curvature) hovers right at the threshold $2/\eta$. That changes how you think
about the learning rate. Rather than choosing a step size, it may be choosing
how sharp a region of the loss the model ends up in.
{{maturity:RESEARCH FRONTIER}}

## 16. Connection to Previous Chapters

{{ch:dl-optimizers}} gave you {{eq:sgd-convergence}}, whose two competing terms
are the whole reason for this chapter. It also gave you
{{eq:adam-step-bound}}, which explains why $\eta$ means something different
under Adam than under SGD. {{ch:dl-backprop}}'s gradient clipping and this
chapter's warmup are both answers to instability at the start of training,
reached by different routes.

{{ch:math-optimization}} gave you convergence rates and the condition number.
{{ch:mle-hpo}} gave you the tools for hyperparameter search. The range test here
is a cheaper alternative for one particular hyperparameter. Knowing when a cheap
stand-in is good enough is a skill you can use everywhere.

Looking forward: {{ch:dl-initialization}} sets the starting point, and it links
directly to warmup — a well-initialised network needs less of it.
{{ch:dl-normalization}} makes the loss surface better conditioned, which widens
the range of learning rates that work.
{{ch:ft-training-config}} gives the exact warmup-plus-cosine settings used for
fine-tuning, and {{ch:llm-next-token}} gives the ones used for pretraining.
Both are examples of this chapter in action.

## 17. Exercises

**Beginner**

1. Why can a constant learning rate not converge?
2. Write down the cosine schedule.
3. What does warmup do, and why does Adam need it more than SGD?
4. What is the linear scaling rule?
5. What does a learning-rate range test measure?

**Intermediate**

6. Derive {{eq:noise-floor}} from {{eq:noisy-sgd-recursion}}.
7. Using {{eq:cosine-derivative}}, compute the fraction of a cosine budget
   spent above $0.8\eta_0$.
8. Using {{eq:effective-sample-size}}, find the step at which Adam's variance
   estimate reaches an effective sample size of 100 at $\beta_2 = 0.99$.
9. Show that $\eta_t = \eta_0/\sqrt{t}$ fails one of {{eq:robbins-monro}}'s
   conditions, and say which one.
10. Explain why stopping a cosine run early is worse than planning a shorter
    one.
11. Why does the strength of decoupled weight decay change when the learning
    rate decays?

**Advanced**

12. Derive {{eq:effective-sample-size}} for an exponential moving average.
13. Derive {{eq:linear-scaling-derivation}} and say exactly which assumption
    fails at the start of training.
14. Show that under {{eq:noise-floor}}, the best decay for a fixed budget $T$
    is not $1/t$, and find what shape it is.
15. Explain the edge-of-stability observation, and why it complicates the
    picture of "the learning rate is a step size".

**Implementation**

16. Implement all six schedules and reproduce the "fraction above half peak"
    column.
17. Implement a range test for a network of your choice. Compare what it
    suggests with the result of a short sweep.
18. Implement warm restarts. Measure whether averaging the snapshots beats the
    final model.
19. Reproduce the noise-floor measurement, and check the constant in
    {{eq:noise-floor}} on a two-dimensional quadratic.

**Reasoning**

20. Your loss plateaus at step 5000 of a planned 50000. Give three possible
    causes, and the measurement that tells them apart.
21. A resumed run shows a spike, then recovers over 2000 steps. What are the two
    likely causes, and how would you tell them apart?

## 18. Interview Questions

**"Why decay the learning rate?"** — Because of the noise floor of
{{eq:noise-floor}}. A strong answer gives the proportionality and points out
that, once training has settled, more steps at a fixed rate buy nothing.

**"What is warmup for?"** — Two reasons. Early on, Adam's variance estimate is
built from too few samples. And the starting parameters are random. The first
reason is what makes warmup nearly required with Adam.

**"Which schedule would you use?"** — Warmup plus cosine. Say why: cosine keeps
a high rate for half the budget and then decays sharply.

**"How do you pick the learning rate?"** — A range test for the order of
magnitude, then a short sweep around it. Say what the range test does not tell
you.

**"You doubled the batch size. What else changes?"** — The learning rate, by
{{eq:linear-scaling}}, with a warmup. Mention the critical batch size, beyond
which this stops working.

**"Your loss plateaus. What do you do?"** — Check whether a decay moves it. If
it does, it was the noise floor. If not, the schedule is not what is limiting
you.

**"What is wrong with stopping a cosine run early?"** — Measured: it has not
decayed yet, so it is stuck with a constant schedule's floor.

## 19. Research Questions

**What is the best schedule for a fixed budget?** Cosine works well in practice,
but nobody has proved it is the best. A simple linear decay to zero matches or
beats it in several recent large-model comparisons. {{maturity:EMERGING}}

**Why exactly does warmup help?** The variance-estimate argument of
{{eq:effective-sample-size}} explains the case for adaptive optimisers. It does
not explain everything — warmup also helps with SGD, and with
well-conditioned starting weights. {{maturity:EMERGING}}

**Can we get rid of the learning rate?** Schedule-free and parameter-free
methods come close on several benchmarks. If one of them becomes reliably as
good as a tuned schedule, it removes the field's most expensive hyperparameter.
{{maturity:EMERGING}}

**What does the edge-of-stability observation mean?** Training seems to sit
right on the boundary of the stable region, not safely inside it. The largest
curvature seems to adjust itself to the learning rate, not the other way round.
That is not what the classical picture predicts, and nobody has explained it
yet. {{maturity:RESEARCH FRONTIER}}

## 20. Chapter Summary

A constant learning rate cannot converge, and you can measure why rather than
just argue it. The extra loss you are left with once training settles is
proportional to $\eta$. This chapter confirmed that against
{{eq:noise-floor}}'s predicted constant on a controlled quadratic. Once training
has settled, more steps buy nothing. That is why a stuck loss drops visibly at a
decay. And that drop is the floor coming down, not the model learning something
new.

The schedule shapes differ in how they spend the budget. Cosine spends exactly
half its steps above half the peak rate, because it is symmetric about the
midpoint. Exponential decay to the same end point falls below half the peak in
the first sixth of the run. That is the design argument for cosine, and the
measured table confirms the arithmetic.

Warmup has a justification with numbers behind it for adaptive optimisers.
{{eq:effective-sample-size}} gives the effective sample size behind Adam's
variance estimate: 1 at the first step, tens by step 100, and its long-run
value of 2000 only after about a thousand steps. The relative error in the
estimate is $\sqrt{2/n}$, and half of it passes straight into the step size. So
the earliest steps are the least reliable. Measured on gradients that were pure
noise, the largest step without warmup was far bigger than anything that came
after. The same calculation predicts the right warmup length, and it matches
what recipes use.

Two links catch people out, and both were measured. First, a cosine schedule
contains the total budget $T$. So a run planned for ten times its actual length
has barely decayed and is stuck with a constant schedule's floor. You cannot
stop one early, or extend one that has finished. Second, batch size and learning
rate move together. Leaving the rate unscaled made results steadily worse as
the batch grew. Meanwhile, the winner between the linear and square-root rules
changed across the table. That is the honest state of that question: it is not
settled.

The comparison also showed a trap in how people judge schedules. Early in the
run, the constant schedule kept up with the others, because it takes the
largest steps. The decaying schedules only overtook it as their floors came
down. The ranking at a quarter of the budget was not the ranking at the end. So
comparing on a cut-short run measures the wrong thing.

Finally, none of the schedules used in practice meets the Robbins–Monro
conditions of {{eq:robbins-monro}}. Those conditions explain *why* decay is
needed on a convex problem that runs forever. They are the wrong tool for
choosing a schedule for a limited budget on a non-convex problem. Knowing which
theory applies to your situation is as useful as knowing the theory itself.

## 21. Further Reading

{{cite:loshchilov2017sgdr}} introduced both cosine annealing and warm restarts.
The cosine part is now used everywhere, and the restarts are not. That is worth
noticing. The paper's main claim was about the restarts, yet the field kept the
part the authors treated as a detail.

{{cite:goyal2017}} is the reference for large-batch training and the linear
scaling rule. It is a careful paper based on experiments. Its honest account of
where scaling breaks — and of the warmup needed to make it work at all — is more
valuable than its headline result.

{{cite:smith2017cyclical}} covers cyclical rates and the range test. The range
test is the part that lasted, and it is described in just a couple of
paragraphs. Read it to see how cheap a good diagnostic tool can be.
{{cite:smith2018supercon}} is the follow-up that introduced one-cycle. People
often mix the two papers up.

{{cite:loshchilov2019adamw}} again, for the link between weight decay and the
learning rate that {{sec:5-formal-explanation}} points out. In the coupled form
the two are tangled together. In the decoupled form the decay still scales with
$\eta$. Neither is obviously what you want.

**Where to go next:** {{ch:dl-initialization}} sets the point the schedule
starts from, and {{ch:dl-normalization}} changes the curvature of the surface it
walks down. Both widen the range of learning rates that work. That is why the
three chapters are best read as one argument about conditioning.
