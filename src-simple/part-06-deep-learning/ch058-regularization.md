---
id: dl-regularization
number: 58
part: VI
tier: full
status: reviewed
requires: [dl-normalization, dl-optimizers, dl-losses, ml-metrics, mle-splits]
provides: [dropout, weight-decay-dl, early-stopping-dl, data-augmentation,
           stochastic-depth, mixup, double-descent, implicit-regularization]
citations: [srivastava2014, zhang2017rethinking, loshchilov2019adamw,
            ioffe2015, belkin2019]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Explain why the classical way of controlling a model's capacity (how much it
   can memorise) does not describe deep networks.
2. Derive the training form and the inference form of dropout. Explain what
   *inverted* dropout is.
3. Tell weight decay apart from $\ell_2$ regularisation when you use an adaptive
   optimiser. Say what weight decay does in a normalised network.
4. Apply early stopping correctly. Say what it costs you.
5. Choose a data augmentation that matches a given invariance (a change that
   should not change the answer).
6. Explain double descent. Say what it does to the bias–variance picture.
7. Explain what people mean by implicit regularisation. Say how strong the
   evidence for it is.

## 2. Why This Matters

**The classical story of overfitting does not describe deep networks.**
*Overfitting* means a model learns its training data too closely, noise and
all, and then does badly on new data. {{cite:zhang2017rethinking}} showed
something surprising. Standard network designs, trained with standard methods,
fit *randomly labelled* data perfectly. The labels carried no information, and
the networks learned them anyway. So these networks have enough capacity to
memorise the whole training set outright.

That breaks an old tool. {{ch:ml-metrics}} presented a *uniform-convergence
bound*, a formula that promises test error stays close to training error when
the model's capacity is small enough. No bound of that form can explain why the
same networks still generalise (do well on new data) when the labels are real.
{{sec:9-practical-example}} reproduces the result at small scale, so you can
watch it happen.

**Regularisation helps, but it is not what makes generalisation possible.**
*Regularisation* is any technique that trades a little training accuracy for
better test accuracy. The distinction above is the honest position. It is worth
stating before the techniques, not after, because it changes how you should use
them. Treat them as tunable knobs with effects you can measure. Do not treat
them as the thing that keeps the model honest.

**Several techniques regularise without being called regularisers.** Batch
normalisation couples the examples in a batch together ({{ch:dl-normalization}}).
Mini-batch gradients are noisy, because each step sees only a small sample.
Early stopping ends training before the end. All three reduce overfitting. So if
you remove one of them, you can lose accuracy for reasons that look unrelated.

**Dropout's role has narrowed.** In 2015 almost every network used it. Now it is
largely missing from large language models. Their training data is so large
compared with their number of parameters that memorisation is not the thing
holding them back. In plain words: they never see an example often enough to
memorise it. Knowing *why* the practice changed is more useful than knowing
today's default.

## 3. Prerequisites

You need {{ch:ml-metrics}} for the bias–variance decomposition and its limits.
You need {{ch:mle-splits}} for honest evaluation. Without honest evaluation, you
cannot measure anything in this chapter. You need {{ch:dl-normalization}} for
the side-effect regularisation that normalisation brings, which this chapter
must account for. And you need {{ch:dl-optimizers}} for the weight decay that
this chapter looks at in a new way.

## 4. Intuitive Explanation

### 4.1 What "regularisation" means here

The classical definition says regularisation is anything that reduces test
error at the cost of some training error. That is a good enough working
definition. But it hides an assumption. It assumes the way models fail is by
fitting noise in the training set. That is what happens with a model of limited
capacity, one that has to choose between learning the signal and learning the
noise.

A deep network can fit the noise *and* the signal at the same time. So the real
question is not "does the model have enough capacity to memorise?" It does. The
real question is this: "of the many parameter settings that fit the training
data, which one does training find?" Regularisation is one way to influence that
choice. {{sec:6-mathematical-foundation}} argues that it is not the main one.

### 4.2 Dropout

*Dropout* means this: at each training step, you randomly set a fraction $p$ of
the activations (the outputs of the units in a layer) to zero:

```text
   training      h = [0.4, 0.9, 0.2, 0.7]
                 m = [1,   0,   1,   0  ]     random mask
                 h = [0.8, 0,   0.4, 0  ]     kept values SCALED by 1/(1-p)

   inference     h = [0.4, 0.9, 0.2, 0.7]     no mask, no scaling
```

The scaling is the part people get wrong. During training you multiply the kept
activations by $1/(1-p)$. That makes the expected (average) value match the
unmasked value. So at inference, when you use the trained model, you need no
adjustment at all. This is called **inverted dropout**, and every framework
implements it. The original version scaled at inference instead. That gives the
same result, but it is more awkward to run in practice.

In plain words: if you throw away half the activations, you double the ones you
keep. On average, the layer's output stays the same size.

There are two ways to think about what dropout does.

- **Preventing co-adaptation.** A unit cannot rely on one particular other unit
  being present. So it has to be useful on its own. Think of a team where any
  member might be absent on a given day: everyone has to learn to do useful work
  alone.
- **Implicit ensembling.** An *ensemble* is a group of models whose answers you
  average. Each random mask picks out a different smaller network. At inference
  you are, roughly, averaging over all $2^n$ of them.

Both stories are in {{cite:srivastava2014}}. Neither is a proven theorem. The
second is exact only for a linear network.

### 4.3 Weight decay in a normalised network

*Weight decay* shrinks the weights a little toward zero at every step.
{{ch:dl-normalization}} showed that a layer feeding into a normalisation is
scale-invariant. That means multiplying $\mat{W}$ by any positive constant leaves
the output unchanged, because the normalisation divides the scale back out. So
weight decay on that layer **cannot change the function directly.**

What it does instead is control the size of the weights, $\|\mat{W}\|$. The
effective learning rate (how far each step really moves the function) goes as
$\eta/\|\mat{W}\|^2$. So smaller weights mean bigger effective steps, and weight
decay is really acting as a *learning-rate control*.

That is a completely different mechanism from the classical story in
{{ch:ml-linear-regression}}, where weight decay simply shrinks the coefficients.
It explains why weight decay still matters in normalised networks, where the
classical argument says it should do nothing.

### 4.4 Data augmentation

*Data augmentation* means changing the inputs in ways that should not change the
label:

```text
   images     flip, crop, rotate, colour jitter, cutout
   audio      time shift, pitch shift, noise, masking
   text       synonym replacement, back-translation, token dropout
   tabular    usually nothing safe
```

**Augmentation is the only technique here that adds information.** The
information it adds is the fact that a particular change keeps the label the
same. For example, flipping a cat photo left to right still gives a cat.
Everything else in this chapter only rearranges information that is already in
the data.

That is also its limit: the invariance must really hold. A horizontal flip is
right for a photograph of a cat. It is wrong for a photograph of text, because
mirrored letters are not the same letters. If you get it wrong, you teach the
model something false.

### 4.5 Double descent

The classical picture says test error forms a U-shape as capacity grows. First
the model is too small and underfits. Then it reaches a best size. Then it gets
too big and overfits. {{cite:belkin2019}} showed that the curve keeps going:

```text
   test
   error │╲                 ╱╲
         │ ╲               ╱  ╲
         │  ╲___________ ╱     ╲______________
         │                ↑
         └────────────────┴──────────────────▶ capacity
              classical   interpolation
              U-shape     threshold
```

The *interpolation threshold* is the point where the model first becomes able to
fit the training data exactly. Past that point, test error rises to a peak and
then **falls again**. It often ends up below the classical best point. Modern
networks work far to the right of that peak.

This is not just a curiosity. It means the rule "more parameters will overfit"
is false as stated. And it is why the field's habit of making models bigger
worked at all.

## 5. Formal Explanation

### 5.1 Dropout

During training, each unit gets a mask value $m_i \sim \text{Bernoulli}(1-p)$.
That means the mask is 1 (keep) with probability one minus p, and 0 (drop)
otherwise:

$$
\tilde{h}_i = \frac{m_i}{1-p}\,h_i
$$ (eq:inverted-dropout)

so that $\E[\tilde{h}_i] = h_i$. In words, the average of the masked value
equals the original value. At inference, $\tilde{h}_i = h_i$: nothing changes.

The variance (spread) that dropout adds is

$$
\Var[\tilde{h}_i] = h_i^2\,\frac{p}{1-p}
$$ (eq:dropout-variance)

This formula is worth reading closely. **The added noise is proportional to the
activation's own size.** So large activations get shaken more than small ones.
At $p = 0.5$ the factor is 1. That means the noise's standard deviation equals
the signal itself. In plain words: when you drop half the units, the noise is as
big as the thing you are trying to measure.

### 5.2 Weight decay

Here is the decoupled form, from {{eq:adamw}}. "Decoupled" means the decay is
applied separately from the gradient step:

$$
\vecgreek{\theta}_{t+1} = \vecgreek{\theta}_t - \eta\,\vec{u}_t
 - \eta\lambda\vecgreek{\theta}_t
$$ (eq:decoupled-decay)

Suppose there were no gradient at all. Then this is geometric shrinkage: the
weights shrink by the same fraction each step,
$\theta_t = \theta_0(1-\eta\lambda)^t$. The half-life (the number of steps for
the weights to halve) is
$\ln 2/(\eta\lambda)$ steps. At $\eta = 10^{-3}$ and $\lambda = 0.1$ that is
about 6900 steps. That is about as long as a training run. So you have to choose
$\lambda$ with your step budget in mind, not on its own. A setting that barely
matters in a short run can matter a lot in a long one.

### 5.3 Early stopping

*Early stopping* works like this. You watch the validation loss (the loss on
held-out data). You stop when it has not improved for `patience` evaluations in
a row. Then you go back to the best checkpoint you saved.

Three details are usually left unsaid, and all of them matter.

**The decision uses up the validation set.** When you stop based on the
validation set, it becomes a training signal. So the validation number you
report is biased in your favour: it looks better than the truth. You need a
separate test set ({{ch:mle-splits}}).

**Patience interacts with the learning-rate schedule.** With a cosine schedule,
the loss keeps improving until the very end, by design. So early stopping rarely
fires. When it does fire, it is because something went wrong.

**"Best" needs a definition.** The best validation loss and the best validation
accuracy usually happen at different steps. ({{ch:dl-losses}} measured the two
drifting apart.) So which one you stop on is a choice you have to make.

### 5.4 Stochastic depth

*Stochastic depth* randomly skips whole residual blocks during training. (A
residual block adds its output to its input, so skipping it just passes the
input through.)

$$
\vec{y} = \vec{x} + b\,F(\vec{x}), \qquad b \sim \text{Bernoulli}(1-p_l)
$$ (eq:stochastic-depth)

Here $p_l$ grows linearly with depth, so later blocks are dropped more often.
This is dropout at the level of whole blocks. It makes very deep residual
networks trainable. It also cuts training time, because a skipped block costs
nothing to compute.

### 5.5 Mixup

*Mixup* trains on blends of pairs of examples. You mix two inputs, and you mix
their labels in the same proportion:

$$
\tilde{\vec{x}} = \alpha\vec{x}_i + (1-\alpha)\vec{x}_j,
\qquad
\tilde{y} = \alpha y_i + (1-\alpha)y_j
$$ (eq:mixup)

with $\alpha \sim \text{Beta}(a, a)$, a random mixing weight between 0 and 1. It
pushes the model to behave in a straight-line way between training examples. It
also noticeably improves *calibration*, meaning the model's confidence matches
how often it is actually right.

**It also creates inputs that are not in the data distribution.** A blend of two
photographs is not a photograph. So it is a strange technique that works better
than it should. That is worth pointing out rather than glossing over.

### 5.6 What to use

{#tbl:reg-choice caption="Regularisation by setting. The right column is the reason, and it is more useful than the recommendation because the recommendations change."}

| Setting | Use | Why |
|---|---|---|
| Small data, large model | Everything: augmentation, dropout, decay, early stopping | Memorisation is the binding constraint |
| Convolutional vision | Augmentation, weight decay, batch norm's implicit noise | Augmentation dominates |
| Transformers, moderate data | Weight decay, dropout 0.1, label smoothing | Standard recipe |
| Large language models | Weight decay only, usually no dropout | Data $\gg$ needed; each token seen roughly once |
| Fine-tuning | Early stopping, low learning rate, sometimes dropout | Few steps, easy to destroy the pretrained weights |

**The large-language-model row of that table is the one that changed.** When a
model sees each training token only about once, it cannot memorise it. So the
techniques meant to prevent memorisation have nothing to do. In plain words: you
cannot cram for a test you only read once.

## 6. Mathematical Foundation

### 6.1 Dropout as an $\ell_2$ penalty, for linear models

Take linear regression and apply dropout to the inputs. The expected loss,
averaged over all the random masks, is

$$
\E_m\big[\|\vec{y} - (\mat{X}\odot\mat{M})\vec{w}\|^2\big]
 = \|\vec{y}-\mat{X}\vec{w}\|^2
 + \frac{p}{1-p}\sum_j \|\vec{x}_j\|^2 w_j^2
$$ (eq:dropout-l2)

**Dropout is exactly an $\ell_2$ penalty, with each feature weighted by
$\|\vec{x}_j\|^2$.** So features with a larger scale get penalised more. That
makes it a data-dependent ridge penalty, not a plain one. (*Ridge* regression is
linear regression with a penalty on the squared size of the weights.)

This is exact for a linear model. For a deep model it is only a hint, because
the average over masks does not split apart so neatly. Even so, it is the
clearest statement of what dropout is *like*.

### 6.2 Weight decay in a scale-invariant layer

From {{eq:norm-scale-invariance}}, the loss satisfies
$\Like(a\mat{W}) = \Like(\mat{W})$ for all $a > 0$. In words: scaling the
weights up or down does not change the loss. Now differentiate with respect
to $a$ at $a = 1$:

$$
\langle \nabla_{\mat{W}}\Like, \mat{W}\rangle = 0
$$ (eq:grad-orthogonal-to-w)

This says the gradient is orthogonal (at right angles) to the weights.
{{ch:dl-normalization}} measured this directly. So a gradient step changes the
size of the weights by

$$
\|\mat{W}_{t+1}\|^2 = \|\mat{W}_t\|^2 + \eta^2\|\vec{g}_t\|^2
$$ (eq:norm-growth)

This follows from Pythagoras. The step is at right angles to the weights, so the
new length squared is the old length squared plus the step length squared. In
plain words: **the norm can only grow.** Adding decay gives

$$
\|\mat{W}_{t+1}\|^2 = (1-\eta\lambda)^2\|\mat{W}_t\|^2
 + \eta^2\|\vec{g}_t\|^2
$$ (eq:norm-equilibrium)

This has a fixed point, where growth and decay balance out. The effective
learning rate is $\propto\eta/\|\mat{W}\|^2$. So **weight decay sets the
effective learning rate at that balance point.**

That is how weight decay works in a normalised network. It is why $\lambda$
matters there, even though {{eq:norm-scale-invariance}} says the function does
not depend on $\|\mat{W}\|$ at all.

### 6.3 Early stopping approximates $\ell_2$

Take a quadratic loss $\Like = \frac{1}{2}(\vecgreek{\theta}-
\vecgreek{\theta}^\star)\T\mat{H}(\vecgreek{\theta}-\vecgreek{\theta}^\star)$.
This is a bowl-shaped loss with its lowest point at the best parameters. Start
from $\vecgreek{\theta}_0 = \vec{0}$ and run gradient descent for $t$ steps.
Work in the eigenbasis of $\mat{H}$, the set of directions where the bowl has a
fixed curvature, with eigenvalues $\lambda_i$ giving those curvatures. You get:

$$
\theta_i^{(t)} = \theta_i^\star\left(1-(1-\eta\lambda_i)^t\right)
$$ (eq:early-stopping-trajectory)

Now compare $\ell_2$ regularisation with strength $\alpha$. Its solution is

$$
\theta_i^{\text{ridge}} = \theta_i^\star\frac{\lambda_i}{\lambda_i+\alpha}
$$ (eq:ridge-solution)

Both formulas shrink each direction by a factor. That factor gets close to 1
for large $\lambda_i$
and close to 0 for small $\lambda_i$. In plain words: both keep the steep
directions and suppress the flat ones. Matching the two for small
$\eta\lambda_i$ gives

$$
\alpha \approx \frac{1}{\eta t}
$$ (eq:early-stopping-equivalence)

**Training for $t$ steps is roughly the same as ridge regression with
$\alpha = 1/(\eta t)$.** Stopping earlier means a larger alpha, so it
regularises more. The match is exact only for a quadratic loss.
{{sec:8-implementation}} measures how well it holds.

### 6.4 Why classical capacity control fails

The uniform-convergence bound of {{ch:ml-metrics}} has this shape:

$$
\text{test} \le \text{train} + O\!\left(\sqrt{\frac{\text{capacity}}{N}}\right)
$$ (eq:uniform-convergence)

In words: test error is at most training error plus a term that grows with
capacity and shrinks with the number of examples N.

{{cite:zhang2017rethinking}}'s argument is a *reductio*: it assumes the bound is
useful and shows that leads to nonsense. A network that can fit
$N$ random labels must have capacity at least $N$, in any measure that makes
{{eq:uniform-convergence}} work. Then the bound reads $\text{test} \le \text{train} +
O(1)$. That is vacuous: it promises nothing, because error is already bounded by
a constant anyway.

**And yet the same network, with the same optimiser and the same regularisation,
generalises well on real labels.** So whatever explains generalisation must
depend on the data and on the training procedure. It cannot depend on the
hypothesis class (the set of functions the model can represent) alone.

The paper also measured two more things. Explicit regularisation shrinks the
generalisation gap (the difference between training and test performance) by a
modest amount. And removing it entirely still leaves the model generalising.
That is the sentence to remember: **regularisation is a tuning knob, not the
mechanism.**

### 6.5 Double descent

Let $P$ be the number of parameters and $N$ the number of examples. The
interpolation threshold is around
$P \approx N$. The test error curve has three parts:

- $P \ll N$ (far fewer parameters than examples): the classical U-shape.
- $P \approx N$: a peak. Exactly one solution fits the data, and the noise in
  the data decides what it looks like.
- $P \gg N$ (far more parameters than examples): many solutions fit. The
  optimiser picks one of them, and test error **falls again**.

Why does it fall? In the overparameterised region (more parameters than
examples), gradient descent that starts from small weights ends up at the
*minimum-norm* solution that fits the data. That is the fitting solution with
the smallest weights. Picking it is a form of regularisation that nobody added
on purpose.

**That is implicit regularisation.** It is the current best explanation for why
overparameterised networks generalise. It is proven for linear and kernel
regression. For deep networks it is only *conjectured* (believed but not
proven).
{{maturity:RESEARCH FRONTIER}}

## 7. Internal Mechanics

### 7.1 Dropout placement

```text
   Linear -> ReLU -> Dropout -> Linear         standard: AFTER the activation
   Conv -> BN -> ReLU -> Dropout               works, and often unnecessary
   Attention -> Dropout -> Residual add        transformer convention
```

**Do not put dropout before a batch normalisation.** Dropout changes the batch
statistics during training but not at inference. That widens the gap between
training and evaluation behaviour that {{ch:dl-normalization}} measured. This
clash is a known cause of worse results, and the fix is simply to change the
order.

### 7.2 Dropout and RNNs

A recurrent network (RNN) carries a state from one time step to the next. If you
use a fresh, independent mask at every time step, the noise builds up over the
sequence and wrecks that state. *Variational dropout* uses the **same mask at
every time step**. That regularises without the build-up. The dropout arguments
on frameworks' recurrent layers do this. Hand-written recurrent dropout usually
does not.

### 7.3 Which parameters to decay

```text
   decay:     weight matrices, convolution kernels
   no decay:  biases, normalisation gamma and beta, embeddings (usually)
```

If you decay a normalisation's $\gamma$ (its learned scale) toward zero, you
fight the normalisation directly. Decaying a bias regularises nothing. This is
the parameter-group advice from {{ch:dl-optimizers}}. Those three lines are the
most often skipped lines in a training script.

### 7.4 Augmentation cost

Augmentation runs on the CPU while the accelerator (the GPU or similar chip)
waits. A heavy augmentation pipeline can make the data loader the bottleneck.
Then the model trains at a fraction of its possible speed, and nothing reports
an error. **Profile the loader, not just the model.** The throughput argument
in {{ch:dl-forward}} applies to the whole pipeline, not just the network.

### 7.5 Early stopping bookkeeping

To go back to the best checkpoint, you must have saved it. That means saving
every time validation improves. Save the optimiser state too
({{ch:dl-optimizers}}), and the schedule's step count
({{ch:dl-lr-schedules}}). Otherwise the restored run will not pick up
correctly where it left off.

## 8. Implementation

The first listing builds dropout, weight decay and early stopping from scratch.
Each one is checked against the theory from sections 5 and 6, so you can see
whether the formulas predict what really happens.

```python {tier=A name=regularizers-from-scratch}
"""Dropout, weight decay and early stopping, each measured against the
theory that predicts what it should do.
"""
import numpy as np

rng = np.random.default_rng(0)


# --- section 5.1: inverted dropout ------------------------------------------
def dropout(h, p, rs, training=True):
    """Eq. 58.1. The 1/(1-p) is what makes inference a no-op."""
    if not training or p == 0.0:
        return h
    mask = (rs.random(h.shape) >= p) / (1.0 - p)
    return h * mask


print("=" * 72)
print("inverted dropout: the expectation is preserved (eq. 58.1)")
print("=" * 72)
h = rng.random((2000, 64)) * 2.0
rs = np.random.default_rng(1)
print(f"{'p':>6} {'E[dropout(h)] / h':>20} {'sd / h  (measured)':>21} "
      f"{'predicted sqrt(p/(1-p))':>25}")
for p in (0.0, 0.1, 0.3, 0.5, 0.8):
    samples = np.array([dropout(h, p, rs) for _ in range(200)])
    ratio_mean = float((samples.mean(axis=0) / h).mean())
    ratio_sd = float((samples.std(axis=0) / h).mean())
    pred = np.sqrt(p / (1 - p)) if p < 1 else np.inf
    print(f"{p:>6.1f} {ratio_mean:>20.5f} {ratio_sd:>21.5f} {pred:>25.5f}")

print("\nThe mean ratio is 1.000 at every rate, which is the point of the")
print("1/(1-p) scaling: inference needs no adjustment because training")
print("already matched the expectation.")
print("\nThe standard deviation matches eq. 58.2's sqrt(p/(1-p)) exactly.")
print("At p = 0.5 the injected noise has the same magnitude as the signal,")
print("and the noise is PROPORTIONAL to each activation — large activations")
print("are perturbed more, which is a data-dependent perturbation rather")
print("than additive noise.")

# --- section 6.1: dropout is an L2 penalty for a linear model ---------------
print("\n" + "=" * 72)
print("for a LINEAR model, dropout IS an L2 penalty (eq. 58.5)")
print("=" * 72)
N, D = 400, 12
Xl = rng.normal(size=(N, D))
Xl[:, :4] *= 3.0                                  # some features larger
w_true = rng.normal(size=D)
yl = Xl @ w_true + rng.normal(0, 0.5, N)


def fit_dropout(X, y, p, steps=6000, lr=0.02, seed=0, n_masks=1):
    rs = np.random.default_rng(seed)
    w = np.zeros(X.shape[1])
    for _ in range(steps):
        Xd = X if p == 0 else X * ((rs.random(X.shape) >= p) / (1 - p))
        w -= lr * (Xd.T @ (Xd @ w - y)) / len(X)
    return w


def fit_ridge_weighted(X, y, p):
    """Eq. 58.5's closed form: ridge with per-feature weight ||x_j||^2."""
    lam = p / (1 - p)
    Pen = np.diag(lam * (X ** 2).sum(axis=0))
    return np.linalg.solve(X.T @ X + Pen, X.T @ y)


print(f"{'p':>6} {'|w| dropout':>13} {'|w| weighted ridge':>20} "
      f"{'max |diff|':>12} {'cos similarity':>16}")
for p in (0.0, 0.1, 0.3, 0.5):
    wd = fit_dropout(Xl, yl, p)
    wr = fit_ridge_weighted(Xl, yl, p) if p > 0 else np.linalg.lstsq(
        Xl, yl, rcond=None)[0]
    cos = float(wd @ wr / (np.linalg.norm(wd) * np.linalg.norm(wr)))
    print(f"{p:>6.1f} {np.linalg.norm(wd):>13.5f} {np.linalg.norm(wr):>20.5f} "
          f"{np.abs(wd - wr).max():>12.5f} {cos:>16.6f}")

print("\nThe two agree closely: SGD with dropout converges to the solution")
print("of the weighted ridge problem eq. 58.5 predicts, without ridge ever")
print("being written down. The residual difference is the sampling noise")
print("in a finite number of masks.")
print("\nNote the weighting. The penalty is per-feature and proportional to")
print("||x_j||^2, so the four features scaled by 3 are penalised nine times")
print("as hard as the rest. Plain ridge would treat them alike, so dropout")
print("is a DATA-DEPENDENT ridge rather than a plain one.")
print("\nThis is exact for a linear model. For a deep one the expectation")
print("over masks does not factor and the correspondence is suggestive")
print("rather than derived — which is worth remembering when the intuition")
print("'dropout is like L2' is applied to a network.")

# --- section 6.3: early stopping approximates ridge -------------------------
print("\n" + "=" * 72)
print("early stopping approximates ridge with alpha = 1/(eta*t) (eq. 58.11)")
print("=" * 72)


def gd_trajectory(X, y, lr, steps):
    w = np.zeros(X.shape[1])
    out = {}
    for t in range(1, steps + 1):
        w -= lr * (X.T @ (X @ w - y)) / len(X)
        out[t] = w.copy()
    return out


def ridge(X, y, alpha):
    return np.linalg.solve(X.T @ X / len(X) + alpha * np.eye(X.shape[1]),
                           X.T @ y / len(X))


lr = 0.01
traj = gd_trajectory(Xl, yl, lr, 20000)
print(f"{'steps t':>9} {'predicted alpha':>17} {'|w_gd|':>10} "
      f"{'|w_ridge|':>11} {'cos(w_gd, w_ridge)':>20} {'max |diff|':>12}")
for t in (50, 200, 1000, 5000, 20000):
    a = 1.0 / (lr * t)
    wg = traj[t]
    wr = ridge(Xl, yl, a)
    cos = float(wg @ wr / (np.linalg.norm(wg) * np.linalg.norm(wr)))
    print(f"{t:>9} {a:>17.5f} {np.linalg.norm(wg):>10.4f} "
          f"{np.linalg.norm(wr):>11.4f} {cos:>20.6f} "
          f"{np.abs(wg - wr).max():>12.5f}")

print("\nThe correspondence of eq. 58.11 holds well: stopping at step t")
print("gives a solution close to ridge at alpha = 1/(eta*t), and both norms")
print("grow together as t increases and the implied penalty weakens.")
print("\nSo early stopping is not a separate idea from weight decay — on a")
print("quadratic they are the same regulariser expressed two ways, one as a")
print("penalty and one as a budget of steps. The approximation is exact")
print("only for a quadratic, and the direction of the effect is robust: FEWER")
print("STEPS MEANS MORE REGULARISATION.")

# --- section 6.2: weight decay in a scale-invariant layer -------------------
print("\n" + "=" * 72)
print("weight decay sets an equilibrium norm, not a smaller function (6.2)")
print("=" * 72)
print("A scale-invariant layer: the loss depends only on W/|W|, so the")
print("gradient is orthogonal to W and eq. 58.8 says |W| can only GROW.\n")


def scale_invariant_run(lam, steps=20000, lr=0.05, d=32, seed=2,
                        noise=1.0):
    """A scale-invariant loss with a STOCHASTIC gradient, so the run never
    converges and the norm growth of eq. 58.8 is not confounded with the
    gradient decaying to zero."""
    rs = np.random.default_rng(seed)
    W = rs.normal(0, 1.0, d)
    hist = []
    for t in range(1, steps + 1):
        u = W / np.linalg.norm(W)
        target = rs.normal(0, 1.0, d)             # a fresh target each step
        target /= np.linalg.norm(target)
        g_u = u - target
        g = (g_u - u * (g_u @ u)) / np.linalg.norm(W)   # radial part removed
        W = W - lr * g - lr * lam * W             # eq. 58.6
        if t in (1, 100, 1000, 5000, 20000):
            hist.append((t, float(np.linalg.norm(W))))
    return hist


STEPS = (1, 100, 1000, 5000, 20000)
print(f"{'lambda':>9} " + " ".join(f"{f'|W| @{t}':>11}" for t in STEPS)
      + f" {'1/|W|^2 @20000':>16}")
for lam in (0.0, 0.0003, 0.003, 0.03):
    h_ = scale_invariant_run(lam)
    final = h_[-1][1]
    print(f"{lam:>9.4f} " + " ".join(f"{v:>11.4f}" for _, v in h_)
          + f" {1.0 / final ** 2:>16.5f}")

print("\nAt lambda = 0 the norm only ever GROWS — monotonically at every")
print("checkpoint, and never once down. That is eq. 58.8: the gradient is")
print("orthogonal to W, so each step adds to the norm by Pythagoras and")
print("nothing subtracts. It grows slowly, because the increment is")
print("eta^2|g|^2 and |g| itself falls as 1/|W|, but the direction is")
print("forced and there is no equilibrium without decay.")
print("\nWith decay the norm settles at an equilibrium where the shrinkage")
print("balances that growth, and the equilibrium is lower for larger")
print("lambda. The last column is the effective learning rate multiplier at")
print("that equilibrium, which spans two orders of magnitude across the")
print("table.")
print("\nThat is the mechanism. In a normalised network weight decay is not")
print("shrinking the function — eq. 57.10 says the function does not depend")
print("on |W| at all — it is setting the step size. Which is why lambda")
print("matters there despite the classical argument saying it should do")
print("nothing.")
```

The second listing reproduces two big results on a laptop. First, a network
fits labels that are pure noise. Second, test error shows double descent as the
network gets wider.

```python {tier=A name=random-labels-and-double-descent}
"""Zhang et al.'s random-label result and double descent, reproduced at a
scale that runs on a laptop.
"""
import numpy as np

rng = np.random.default_rng(0)

D, C = 16, 4


def make_data(n, seed, randomize_labels=False):
    rs = np.random.default_rng(seed)
    X = rs.normal(size=(n, D))
    W1 = np.random.default_rng(555).normal(size=(D, 10))
    W2 = np.random.default_rng(556).normal(size=(10, C))
    logits = np.tanh(X @ W1) @ W2 * 1.5
    p = np.exp(logits) / np.exp(logits).sum(axis=1, keepdims=True)
    y = (p.cumsum(axis=1) < rs.random((n, 1))).sum(axis=1).clip(0, C - 1)
    if randomize_labels:
        y = rs.integers(0, C, n)
    return X, y


class MLP:
    def __init__(self, sizes, seed=0):
        rs = np.random.default_rng(seed)
        self.W = [rs.normal(0, np.sqrt(2 / sizes[i]),
                            (sizes[i], sizes[i + 1]))
                  for i in range(len(sizes) - 1)]
        self.b = [np.zeros(sizes[i + 1]) for i in range(len(sizes) - 1)]
        self.n_params = sum(W.size for W in self.W) + sum(
            b.size for b in self.b)

    def forward(self, X, p_drop=0.0, rs=None):
        self.H, self.Z, self.M = [X], [], []
        h = X
        for i, (W, b) in enumerate(zip(self.W, self.b)):
            z = h @ W + b
            self.Z.append(z)
            if i < len(self.W) - 1:
                h = np.maximum(0.0, z)
                if p_drop > 0 and rs is not None:
                    m = (rs.random(h.shape) >= p_drop) / (1 - p_drop)
                    h = h * m
                    self.M.append(m)
                else:
                    self.M.append(None)
            else:
                h = z
                self.M.append(None)
            self.H.append(h)
        return h

    def loss_and_grads(self, X, y, p_drop=0.0, rs=None):
        logits = self.forward(X, p_drop, rs)
        m = logits.max(axis=1, keepdims=True)
        e = np.exp(logits - m)
        loss = float(np.mean(m[:, 0] + np.log(e.sum(axis=1))
                             - logits[np.arange(len(X)), y]))
        d = e / e.sum(axis=1, keepdims=True)
        d[np.arange(len(X)), y] -= 1.0
        d /= len(X)
        gW, gb = [None] * len(self.W), [None] * len(self.W)
        for l in reversed(range(len(self.W))):
            gW[l] = self.H[l].T @ d
            gb[l] = d.sum(axis=0)
            if l > 0:
                d = d @ self.W[l].T
                if self.M[l - 1] is not None:
                    d = d * self.M[l - 1]
                d = d * (self.Z[l - 1] > 0)
        return loss, gW, gb


def train(net, X, y, Xv, yv, steps=4000, lr=2e-3, batch=64, wd=0.0,
          p_drop=0.0, seed=0):
    params = net.W + net.b
    m = [np.zeros_like(p) for p in params]
    v = [np.zeros_like(p) for p in params]
    rs = np.random.default_rng(seed + 20)
    for t in range(1, steps + 1):
        idx = rs.integers(0, len(X), min(batch, len(X)))
        _, gW, gb = net.loss_and_grads(X[idx], y[idx], p_drop, rs)
        for i, (pp, g) in enumerate(zip(params, gW + gb)):
            m[i] = 0.9 * m[i] + 0.1 * g
            v[i] = 0.999 * v[i] + 0.001 * g * g
            pp -= lr * (m[i] / (1 - 0.9 ** t)) / (
                np.sqrt(v[i] / (1 - 0.999 ** t)) + 1e-8)
            if wd and pp.ndim == 2:
                pp -= lr * wd * pp
    tr = net.loss_and_grads(X, y)[0]
    te = net.loss_and_grads(Xv, yv)[0]
    tr_acc = float((net.forward(X).argmax(axis=1) == y).mean())
    te_acc = float((net.forward(Xv).argmax(axis=1) == yv).mean())
    return tr, te, tr_acc, te_acc


# --- Zhang et al.: networks fit random labels -------------------------------
print("=" * 72)
print("networks fit RANDOM labels perfectly (section 6.4)")
print("=" * 72)
print("Same architecture, same optimiser, same regularisation. Only the")
print("labels differ: real, or drawn uniformly at random.\n")
N_SMALL = 600
Xs, ys = make_data(N_SMALL, 1)
Xr, yr = make_data(N_SMALL, 1, randomize_labels=True)
Xv, yv = make_data(4000, 2)

print(f"{'labels':<12} {'regularisation':<22} {'train acc':>11} "
      f"{'test acc':>10} {'train loss':>12}")
for label, (XX, yy) in (("real", (Xs, ys)), ("RANDOM", (Xr, yr))):
    for reg_name, kw in (("none", {}),
                         ("wd 0.01 + dropout 0.3",
                          {"wd": 0.01, "p_drop": 0.3})):
        net = MLP([D, 256, 256, C], seed=3)
        tr, te, tra, tea = train(net, XX, yy, Xv, yv, steps=8000, **kw)
        print(f"{label:<12} {reg_name:<22} {tra:>11.4f} {tea:>10.4f} "
              f"{tr:>12.5f}")
print(f"\n(chance accuracy is {1 / C:.4f}; the network has "
      f"{MLP([D, 256, 256, C]).n_params:,} parameters "
      f"for {N_SMALL} examples)")

print("\nThe network drives training accuracy high on labels that contain")
print("NO information whatsoever, and its test accuracy on those labels is")
print("at chance — which it must be, since there is nothing to generalise.")
print("\nThat is Zhang et al.'s reductio. Whatever capacity measure appears")
print("in eq. 58.12's bound must be at least large enough to shatter this")
print("training set, which makes the bound vacuous — and yet the SAME")
print("network on real labels generalises.")
print("\nSo the explanation for generalisation cannot live in the hypothesis")
print("class alone. It has to involve the data and the training procedure.")
print("\nNote also what the regularisation did: it slowed the memorisation")
print("without preventing it, and it changed the real-label result by a")
print("modest amount. Regularisation is a knob, not the mechanism.")

# --- double descent ---------------------------------------------------------
print("\n" + "=" * 72)
print("double descent: test error past the interpolation threshold (6.5)")
print("=" * 72)
print(f"A fixed training set of {N_SMALL} examples with 15% label noise,")
print("and networks of increasing width.\n")
Xd, yd = make_data(N_SMALL, 7)
noise_idx = np.random.default_rng(8).choice(N_SMALL, N_SMALL * 15 // 100,
                                            replace=False)
yd = yd.copy()
yd[noise_idx] = np.random.default_rng(9).integers(0, C, len(noise_idx))

print(f"{'width':>7} {'params':>9} {'params/N':>10} {'train acc':>11} "
      f"{'test acc':>10} {'test loss':>11}")
rows = []
for width in (2, 4, 8, 12, 16, 24, 40, 80, 160, 320):
    net = MLP([D, width, C], seed=4)
    tr, te, tra, tea = train(net, Xd, yd, Xv, yv, steps=6000, lr=3e-3)
    rows.append((width, net.n_params, tra, tea, te))
    print(f"{width:>7} {net.n_params:>9,} {net.n_params / N_SMALL:>10.2f} "
          f"{tra:>11.4f} {tea:>10.4f} {te:>11.4f}")

losses = [r[4] for r in rows]
peak = int(np.argmax(losses[1:-1])) + 1
print(f"\nworst test loss at width {rows[peak][0]} "
      f"({rows[peak][1] / N_SMALL:.2f} params per example)")
print(f"best test loss at width {rows[int(np.argmin(losses))][0]} "
      f"({rows[int(np.argmin(losses))][1] / N_SMALL:.2f} params per example)")

print("\nThe peak sits essentially at the interpolation threshold — where")
print("the parameter count first passes the number of training examples and")
print("training accuracy first reaches 1.0 — and BOTH test loss and test")
print("accuracy improve monotonically for every width beyond it. That is")
print("the second descent, and it is clearly present here.")
print("\nThe classical picture predicts only the rise: past the point where")
print("the model can fit the training set, more capacity should mean")
print("monotonically worse test error. It does not.")
print("\nOne honest limitation. The second descent does not get BELOW the")
print("classical optimum at this scale — the tiny width-2 model still has")
print("the lowest test loss, because with 15 per cent label noise a model")
print("that predicts near-uniform scores well on log loss. Belkin et al.'s")
print("stronger claim, that the interpolating regime can beat the classical")
print("optimum, needs more data and more capacity than a laptop-sized")
print("reproduction has.")
print("\nWhat this table does establish is the part that matters for")
print(f"practice: the widest network, with {rows[-1][1] / N_SMALL:.0f} times as many")
print("parameters as training examples, is not the worst model — the one at")
print("the threshold is. 'More parameters means more overfitting' is false")
print("as a general rule, and the field's whole practice of scaling up")
print("depends on that.")
```

## 9. Practical Example

This listing runs every regulariser from the chapter on the same problem, with
the same training budget. The one thing it changes is the amount of training
data, because that turns out to decide which techniques help.

```python {tier=A name=which-regularizer}
"""Every regulariser in the chapter on the same problem, at the same
budget, with the data-size regime varied — because that is what decides.
"""
import numpy as np

rng = np.random.default_rng(11)

D, C = 20, 5
_a = np.random.default_rng(321)
T1, T2 = _a.normal(size=(D, 14)), _a.normal(size=(14, C))


def make_data(n, seed):
    rs = np.random.default_rng(seed)
    X = rs.normal(size=(n, D))
    logits = np.tanh(X @ T1) @ T2 * 1.5
    p = np.exp(logits) / np.exp(logits).sum(axis=1, keepdims=True)
    y = (p.cumsum(axis=1) < rs.random((n, 1))).sum(axis=1).clip(0, C - 1)
    return X, y


# One pool split in half. Val and test must be EXCHANGEABLE, or the
# early-stopping measurement below picks up the difference between two
# separately drawn sets instead of the selection effect it is testing.
_Xpool, _ypool = make_data(24000, 90)
Xva, yva = _Xpool[:12000], _ypool[:12000]
Xte, yte = _Xpool[12000:], _ypool[12000:]
_p = np.exp(np.tanh(Xte @ T1) @ T2 * 1.5)
_p /= _p.sum(axis=1, keepdims=True)
BAYES = float(-np.log(_p[np.arange(len(yte)), yte]).mean())


class Net:
    def __init__(self, sizes, seed=0):
        rs = np.random.default_rng(seed)
        self.W = [rs.normal(0, np.sqrt(2 / sizes[i]),
                            (sizes[i], sizes[i + 1]))
                  for i in range(len(sizes) - 1)]
        self.b = [np.zeros(sizes[i + 1]) for i in range(len(sizes) - 1)]

    def forward(self, X, p_drop=0.0, rs=None):
        self.H, self.Z, self.M = [X], [], []
        h = X
        for i, (W, b) in enumerate(zip(self.W, self.b)):
            z = h @ W + b
            self.Z.append(z)
            if i < len(self.W) - 1:
                h = np.maximum(0.0, z)
                if p_drop > 0 and rs is not None:
                    m = (rs.random(h.shape) >= p_drop) / (1 - p_drop)
                    h, keep = h * m, m
                else:
                    keep = None
                self.M.append(keep)
            else:
                h, keep = z, None
                self.M.append(keep)
            self.H.append(h)
        return h

    def loss_and_grads(self, X, y, p_drop=0.0, rs=None):
        logits = self.forward(X, p_drop, rs)
        m = logits.max(axis=1, keepdims=True)
        e = np.exp(logits - m)
        loss = float(np.mean(m[:, 0] + np.log(e.sum(axis=1))
                             - logits[np.arange(len(X)), y]))
        d = e / e.sum(axis=1, keepdims=True)
        d[np.arange(len(X)), y] -= 1.0
        d /= len(X)
        gW, gb = [None] * len(self.W), [None] * len(self.W)
        for l in reversed(range(len(self.W))):
            gW[l] = self.H[l].T @ d
            gb[l] = d.sum(axis=0)
            if l > 0:
                d = d @ self.W[l].T
                if self.M[l - 1] is not None:
                    d = d * self.M[l - 1]
                d = d * (self.Z[l - 1] > 0)
        return loss, gW, gb


def evaluate(net, X, y):
    loss, _, _ = net.loss_and_grads(X, y)
    acc = float((net.forward(X).argmax(axis=1) == y).mean())
    return loss, acc


def train(Xtr, ytr, wd=0.0, p_drop=0.0, aug=0.0, label_smooth=0.0,
          early_stop=False, steps=6000, lr=2e-3, batch=64, seed=0,
          eval_every=250):
    net = Net([D, 128, 128, C], seed=seed)
    params = net.W + net.b
    m = [np.zeros_like(p) for p in params]
    v = [np.zeros_like(p) for p in params]
    rs = np.random.default_rng(seed + 60)
    best = (np.inf, None, 0)
    for t in range(1, steps + 1):
        idx = rs.integers(0, len(Xtr), min(batch, len(Xtr)))
        xb, yb = Xtr[idx], ytr[idx]
        if aug:                       # Gaussian jitter: the tabular analogue
            xb = xb + rs.normal(0, aug, xb.shape)
        logits = net.forward(xb, p_drop, rs)
        mm = logits.max(axis=1, keepdims=True)
        e = np.exp(logits - mm)
        d = e / e.sum(axis=1, keepdims=True)
        onehot = np.eye(C)[yb]
        if label_smooth:
            onehot = onehot * (1 - label_smooth) + label_smooth / C
        d = (d - onehot) / len(xb)
        gW, gb = [None] * len(net.W), [None] * len(net.W)
        for l in reversed(range(len(net.W))):
            gW[l] = net.H[l].T @ d
            gb[l] = d.sum(axis=0)
            if l > 0:
                d = d @ net.W[l].T
                if net.M[l - 1] is not None:
                    d = d * net.M[l - 1]
                d = d * (net.Z[l - 1] > 0)
        for i, (pp, g) in enumerate(zip(params, gW + gb)):
            m[i] = 0.9 * m[i] + 0.1 * g
            v[i] = 0.999 * v[i] + 0.001 * g * g
            pp -= lr * (m[i] / (1 - 0.9 ** t)) / (
                np.sqrt(v[i] / (1 - 0.999 ** t)) + 1e-8)
            if wd and pp.ndim == 2:
                pp -= lr * wd * pp
        if early_stop and t % eval_every == 0:
            vl, _ = evaluate(net, Xva, yva)
            if vl < best[0]:
                best = (vl, [p.copy() for p in params], t)
    if early_stop and best[1] is not None:
        for pp, saved in zip(params, best[1]):
            pp[...] = saved
    tr_loss, tr_acc = evaluate(net, Xtr, ytr)
    te_loss, te_acc = evaluate(net, Xte, yte)
    return tr_loss, te_loss, tr_acc, te_acc, best[2]


RECIPES = {
    "none": {},
    "weight decay 0.01": {"wd": 0.01},
    "weight decay 0.1": {"wd": 0.1},
    "dropout 0.2": {"p_drop": 0.2},
    "dropout 0.5": {"p_drop": 0.5},
    "input noise 0.3": {"aug": 0.3},
    "label smoothing 0.1": {"label_smooth": 0.1},
    "early stopping": {"early_stop": True},
    "wd 0.01 + drop 0.2 + noise": {"wd": 0.01, "p_drop": 0.2, "aug": 0.3},
}

print("=" * 72)
print("the same regularisers in two data regimes")
print("=" * 72)
print(f"Bayes-optimal test cross-entropy: {BAYES:.4f}")
print("Excess test loss above that floor; lower is better.\n")

for n_train, label in ((500, "SMALL: 500 training examples"),
                       (20000, "LARGE: 20000 training examples")):
    Xtr, ytr = make_data(n_train, 1)
    print(f"{label}   ({n_train} examples, "
          f"{sum(W.size for W in Net([D, 128, 128, C]).W):,} weights)")
    print(f"  {'recipe':<28} {'train loss':>11} {'excess test':>12} "
          f"{'test acc':>10} {'gap':>8}")
    base = None
    for name, kw in RECIPES.items():
        trl, tel, tra, tea, stopped = train(Xtr, ytr, **kw)
        if base is None:
            base = tel - BAYES
        note = f"  (stopped @{stopped})" if kw.get("early_stop") else ""
        print(f"  {name:<28} {trl:>11.4f} {tel - BAYES:>12.4f} "
              f"{tea:>10.4f} {tel - trl:>8.4f}{note}")
    print()

print("Read the GAP column first — the train/test difference, which is")
print("what regularisation exists to reduce.")
print("\nAt 500 examples the network has far more weights than data, the")
print("unregularised gap is enormous, and every technique has something to")
print("work with. At 20000 the unregularised gap is several times smaller")
print("before any technique is applied.")
print("\nThe honest headline is in the 'none' rows: going from 500 to 20000")
print("examples improved the excess test loss by more than any regulariser")
print("achieved within either regime. MORE DATA BEAT EVERY TECHNIQUE ON")
print("THIS TABLE, which is the comparison people skip and the one that")
print("usually decides.")
print("\nRegularisation still helps at the larger size — this is not a")
print("regime where it stops mattering — but the amount available to gain")
print("has shrunk with the gap, and the techniques that cost accuracy by")
print("removing capacity are correspondingly closer to breaking even.")
print("\nExtrapolate that trend and you get the change in practice noted in")
print("section 5.6. A large language model sees each token roughly once,")
print("so its gap is near zero by construction and the techniques aimed at")
print("preventing memorisation have nothing left to prevent — which is why")
print("dropout largely disappeared from them without anyone deciding it was")
print("a bad idea.")

# --- early stopping's honest accounting -------------------------------------
print("=" * 72)
print("early stopping consumes the validation set (section 5.3)")
print("=" * 72)
Xtr, ytr = make_data(500, 1)
print("Validation and test are two halves of ONE pool, so they are")
print("exchangeable and any systematic difference is the selection effect.\n")
print(f"{'seed':>6} {'best VAL loss':>15} {'TEST loss at that point':>25} "
      f"{'optimism':>10}")
opt = []
for seed in range(5):
    net = Net([D, 128, 128, C], seed=seed)
    params = net.W + net.b
    m = [np.zeros_like(p) for p in params]
    v = [np.zeros_like(p) for p in params]
    rs = np.random.default_rng(seed + 60)
    best_v, best_t = np.inf, None
    LR = 2e-3
    for t in range(1, 6001):
        idx = rs.integers(0, len(Xtr), 64)
        _, gW, gb = net.loss_and_grads(Xtr[idx], ytr[idx])
        for i, (pp, g) in enumerate(zip(params, gW + gb)):
            m[i] = 0.9 * m[i] + 0.1 * g
            v[i] = 0.999 * v[i] + 0.001 * g * g
            pp -= LR * (m[i] / (1 - 0.9 ** t)) / (
                np.sqrt(v[i] / (1 - 0.999 ** t)) + 1e-8)
        if t % 250 == 0:
            vl, _ = evaluate(net, Xva, yva)
            if vl < best_v:
                best_v = vl
                best_t = evaluate(net, Xte, yte)[0]
    opt.append(best_t - best_v)
    print(f"{seed:>6} {best_v:>15.4f} {best_t:>25.4f} "
          f"{best_t - best_v:>10.4f}")
print(f"\nmean optimism: {float(np.mean(opt)):+.4f} "
      f"(positive means the validation number FLATTERS the model)")
print(f"consistent in sign across seeds: "
      f"{all(o > 0 for o in opt) or all(o < 0 for o in opt)}")
print("\nThe two sets are exchangeable by construction, so in the absence")
print("of any selection they should agree up to sampling noise. The")
print("systematic component is the price of having CHOSEN the stopping")
print("step by looking at the validation set — the selection effect of")
print("Chapter 43, arriving through a different door.")
print("\nThe magnitude here is small, and that is worth saying rather than")
print("overstating: with a validation set of this size and checkpoints")
print("every 250 steps, there are few opportunities to overfit the split.")
print("It grows with the number of decisions taken on the same set, which")
print("in a real project is not one but dozens.")
print("\nThe fix is Chapter 43's: a third split that no decision touches.")
```

## 10. Production Considerations

**Pick your regularisation from the ratio of data to parameters, not from
habit.** The measurements above show it. The same techniques that help a lot at
500 examples do little or nothing at 20000, and some of them even cost you
accuracy.

**Report early-stopping performance on a third split.** The measured optimism
shows why. The validation loss at the chosen step is always a bit better than the
test loss at the same step.

**Set up parameter groups.** Do not apply decay to biases or to normalisation
parameters ({{ch:dl-optimizers}}).

**Do not put dropout before batch normalisation.** It widens the train/eval
gap that {{ch:dl-normalization}} measured.

**Budget the augmentation pipeline.** A heavy pipeline on the CPU starves the
accelerator of data. There is no error and no symptom, apart from lower
throughput (fewer examples processed per second).

**Account for the regularisation you are removing.** {{ch:dl-normalization}}
measured this. If you replace batch normalisation, you also remove the noise it
injects, which scales as $1/\sqrt{B}$, where B is the batch size.

**Tune $\lambda$ against the step budget.** The half-life of
{{eq:decoupled-decay}} is $\ln 2/(\eta\lambda)$ steps. So the same $\lambda$
means different things in a short run and in a long one.

## 11. Common Mistakes

**Leaving dropout switched on at inference.** {{ch:dl-forward}} measured the
symptom. Each single request gives a slightly different, random answer, but the
averages come out right. So your metrics look fine and the bug hides.

**Reporting the early-stopping validation number as your final performance.**
The measured optimism shows this number flatters the model.

**Using a new, independent dropout mask at each recurrent time step.** Use one
mask for the whole sequence instead.

**Applying decay to normalisation parameters.**

**Using an augmentation whose invariance does not hold.** Examples: a horizontal
flip on text, or colour jitter when the colour *is* the label.

**Adding regularisation to a model that is underfitting.** Check the training
loss first. If the model cannot even fit the training set, regularisation pushes
in exactly the wrong direction.

**Moving a $\lambda$ value between the coupled and decoupled versions of weight
decay.** {{ch:dl-optimizers}} measured the two giving very different weight
sizes for the same number.

**Assuming more parameters means more overfitting.** The measurements show this
is false.

## 12. Failure Modes

**Underfitting from too much regularisation.** Train loss and test loss are both
high and close together. You diagnose this from the *gap* between them, not from
how high they are.

**Dropout set too high in a narrow layer.** At $p = 0.5$ with only 16 units, some
forward passes drop nearly every unit. Then the variance that
{{eq:dropout-variance}} injects drowns out the signal.

**Augmentation that shifts the distribution.** Suppose the augmented data looks
different from the test data. Then you have created train/serve skew
({{ch:mle-pipelines}}): the model trains on one kind of data and serves another.
You did it with the best of intentions, but the damage is the same.

**Early stopping firing on a noisy validation curve.** A small validation set
gives noisy estimates, so the run can stop because of a random dip. Use a bigger
validation set, or more patience.

**Early stopping never firing.** With a cosine schedule, the loss keeps
improving until the end, by design.

**Losing implicit regularisation without noticing.** Removing batch
normalisation, raising the batch size, or cutting the number of steps all reduce
regularisation. None of them touches a setting labelled "regularisation".

## 13. Alternatives

**Getting more data.** This is almost always better than any technique in this
chapter. It is worth making the comparison on purpose. The measured large-data
block shows the gap closing without any regularisation at all.

**Transfer learning.** This means starting from a model already trained on
other data. On a small dataset, a pretrained model needs far less regularisation
than one that starts from random weights. Its internal representation is already
shaped by what it learned before ({{part:14}}).

**Smaller models.** This is the classical answer. Double descent makes it more
complicated: the widest network we measured was not the worst. But a smaller
model is still the right choice when the cost of running it matters.

**Ensembling.** Training several models and averaging them reliably reduces
variance, at $k$ times the cost for k models ({{ch:ml-forests}}). People sometimes
describe dropout as a cheap approximation to this.

**Sharpness-aware minimisation** steers training toward *flat* minima, low
points in the loss where nearby settings are almost as good. It reports real
gains in generalisation, at roughly double the compute.
{{maturity:EMERGING}}

**Doing nothing.** For a model trained on data it sees only once, this is the
honest answer.

## 14. Evaluation

**Look at the gap between train and test loss, not the test loss alone.** A high
test loss with a small gap means underfitting. More regularisation will make it
worse.

**Vary the training-set size.** The measurements show that this changes which
techniques help more than any other single factor.

**Keep a third split for anything you chose using the validation set.**

**Remove each regulariser one at a time to test it** (an *ablation*). They
interact. A stack of techniques tuned all together often contains parts that add
nothing.

**Check that the augmented data looks like the test data.**

**Sweep the width past the interpolation threshold** before you decide a model
is too large.

## 15. Advanced Concepts

**Implicit regularisation of gradient descent.** Suppose a problem has more
unknowns than equations, so many solutions fit. If gradient descent starts from
small weights, it ends up at the minimum-norm solution, the one with the
smallest weights. This is proven for linear and kernel regression and
conjectured for deep networks. It is the current best explanation for why
overparameterised models generalise. {{maturity:RESEARCH FRONTIER}}

**The flat-minimum hypothesis.** The idea is that solutions sitting in wide,
flat valleys of the loss generalise better. But sharpness is not invariant to
reparameterisation: you can rewrite the same network so a flat valley looks
sharp. That weakens the simple version of the claim. Sharpness-aware
minimisation works anyway.

**Grokking.** Sometimes a network trained far past the point of fitting its
training set suddenly switches from memorising to generalising. This can happen
thousands of steps after the training loss reached zero. It is direct evidence
that something keeps happening inside the network after it fits the data.
{{maturity:RESEARCH FRONTIER}}

**Data pruning and scaling laws.** Choosing which examples to keep is itself a
form of regularisation. A carefully pruned dataset can beat a larger random one.

**Regularisation when fine-tuning.** Fine-tuning runs few steps from a strong
starting point. There the danger is *forgetting* what the model already knew,
not overfitting. So the techniques change: layerwise decay, low-rank updates
({{ch:ft-lora}}), and small learning rates.

## 16. Connection to Previous Chapters

{{ch:ml-metrics}} presented the bias–variance decomposition. It warned that the
classical U-shape stops describing what happens. This chapter is where that
warning pays off, and the measured double-descent table is the evidence.

The selection effect from {{ch:mle-splits}} comes back in the measured
early-stopping optimism. It is the same thing, arriving through a different
door. {{ch:dl-normalization}} supplied {{eq:norm-scale-invariance}}. Without it,
the account of weight decay in {{sec:6-mathematical-foundation}} makes no sense.
{{ch:dl-optimizers}} supplied decoupled decay and parameter groups. The label
smoothing from {{ch:dl-losses}} is a regulariser too, and it is measured there.

Looking forward: {{ch:ft-lora}} regularises by limiting the *rank* of the update
rather than its size. {{ch:llm-next-token}} is the setting where most of this
chapter does not apply, for the reason the measured large-data block shows.
{{ch:ev-why-hard}} covers overfitting to benchmarks. That is this chapter's
selection effect, but at the level of a whole research field.

## 17. Exercises

**Beginner**

1. What does inverted dropout scale by, and why?
2. Why does dropout need no adjustment at inference?
3. What is early stopping, and what does it use up?
4. Give an augmentation that is valid for photographs but invalid for text.
5. What is the interpolation threshold?

**Intermediate**

6. Derive {{eq:dropout-variance}}.
7. Derive {{eq:dropout-l2}} for a linear model.
8. Use {{eq:decoupled-decay}} to find the half-life at $\eta = 3\times10^{-4}$
   and $\lambda = 0.1$.
9. Explain why weight decay affects a scale-invariant layer at all.
10. Explain why {{eq:uniform-convergence}} says nothing useful for a network
    that fits random labels.
11. Why has dropout largely disappeared from large language models?

**Advanced**

12. Derive {{eq:early-stopping-equivalence}} from
    {{eq:early-stopping-trajectory}} and {{eq:ridge-solution}}.
13. Find the fixed point of {{eq:norm-equilibrium}}. Write the effective learning
    rate at that point in terms of $\eta$, $\lambda$ and $\|\vec{g}\|$.
14. Explain double descent in the linear-regression case, where you can derive
    it.
15. Explain what "minimum-norm interpolating solution" means. Explain why
    gradient descent finds it in the linear case.
16. Build a case where dropout hurts. Explain it using
    {{eq:dropout-variance}}.

**Implementation**

17. Implement dropout with a forward and a backward pass. Check the gradient
    numerically.
18. Reproduce the match between dropout and weighted ridge for a linear model.
19. Reproduce the random-label result. Vary the data size.
20. Sweep the width across the interpolation threshold. Plot the test error.

**Reasoning**

21. Train loss and test loss are both high and nearly equal. What do you do?
22. Your model's validation loss is much better than its test loss, and there is
    no distribution shift. Explain why.

## 18. Interview Questions

**"How does dropout work?"** — Randomly mask units during training and scale the
kept ones by $1/(1-p)$. Point out that inference is left unchanged, and say why.

**"Why does dropout regularise?"** — Give both stories: it prevents
co-adaptation, and it acts like an implicit ensemble. Add that it is exactly
equivalent to $\ell_2$ for a linear model. The detail that sets a strong answer
apart: that equivalence is exact only in the linear case.

**"Weight decay or $\ell_2$?"** — They differ under adaptive optimisers
({{ch:dl-optimizers}}). And in a normalised network, weight decay controls the
effective learning rate, not the function.

**"Can a neural network overfit?"** — Yes. But it can also fit random labels
perfectly and still generalise on real ones. The second half is the interesting
part of the answer.

**"What is double descent?"** — Test error rises past the interpolation
threshold and then falls again. Point out that this disproves "more parameters
means more overfitting".

**"Why don't large language models use dropout?"** — They see each token about
once, so memorisation is not what holds them back.

**"How do you know whether to add regularisation?"** — Look at the gap. A high
loss with a small gap means underfitting.

## 19. Research Questions

**Why do overparameterised networks generalise?** The implicit-regularisation
explanation is proven for linear and kernel regression and conjectured for deep
networks. This is the central open question of the theory.
{{maturity:RESEARCH FRONTIER}}

**Does double descent happen in practice, at realistic scale?** It shows up
clearly with label noise and a fixed dataset. It is less clear in normal
training, and nobody has fully pinned down the conditions. {{maturity:EMERGING}}

**What is grokking?** It is sudden generalisation long after the training loss
reaches zero. It suggests a sharp change in the network's internal
representation that the loss curve does not show. {{maturity:RESEARCH FRONTIER}}

**Can regularisation be chosen automatically?** Right now it is a hyperparameter
search ({{ch:mle-hpo}}). Nothing predicts the right setting from the properties
of the dataset. {{maturity:EMERGING}}

## 20. Chapter Summary

The classical story does not describe deep networks. We reproduced this at small
scale. A network fit randomly labelled data, labels with no information at all,
while scoring at chance on the test set. That is exactly what it must do. This is
the reductio of {{cite:zhang2017rethinking}}. Any capacity measure that makes
{{eq:uniform-convergence}} work must be big enough to fit any labelling of that
training set. That makes the bound promise nothing. Yet the same network
generalises on real labels. So the explanation cannot live in the hypothesis
class. Regularisation slowed the memorisation but did not prevent it, and it
changed the real-label result only a little. **It is a tuning knob, not the
mechanism.**

Inverted dropout keeps the expected value exactly. We measured the ratio at
1.000 at every rate. That is why inference needs no adjustment. The added noise
matches the $\sqrt{p/(1-p)}$ of {{eq:dropout-variance}}. It is proportional to
each activation's own size, so it is a data-dependent shake, not plain added
noise. For a linear model, dropout is *exactly* a ridge penalty, weighted per
feature by $\|\vec{x}_j\|^2$. We confirmed this by fitting both and comparing.
SGD with dropout landed on the weighted-ridge solution, even though ridge was
never written into the code. That equivalence is exact only in the linear case.

Early stopping is the same regulariser, expressed as a budget of steps instead
of a penalty. The measured path matched ridge at
$\alpha = 1/(\eta t)$ closely. Both weight sizes grew together as the implied
penalty weakened. Fewer steps means more regularisation. That direction holds
up even where the quadratic approximation does not.

Weight decay in a normalised network does something the classical story does not
describe. {{eq:grad-orthogonal-to-w}} makes the gradient orthogonal to the
weights. So, as we measured directly, a plain gradient step can only make the
weights bigger. Decay is what creates a balance point. The effective learning
rate scales as $1/\|\mat{W}\|^2$. So **weight decay is setting the step size,
not shrinking the function**, which does not depend on $\|\mat{W}\|$ at all.

The measured comparison across two data sizes gives the practical result. The
headline is not the one this chapter's topic would suggest. At 500 examples, the
unregularised train/test gap was enormous and every technique helped. At 20000,
the gap was several times smaller and the techniques helped less. But the
biggest single improvement in the whole table came from neither column:
**going from 500 to 20000 examples beat every regulariser used within either
size.** More data is the comparison people skip, and it is usually the one that
decides. Follow that trend further and you get the reason dropout vanished from
large language models. A model that sees each token about once has no gap left
to close.

Finally, early stopping uses up the validation set. We measured this on two
interchangeable halves of one pool of data. The validation loss at the chosen
step was always a bit better than the test loss at the same step, by a small
and steady margin. This is the selection effect from {{ch:mle-splits}},
arriving through a different door. It grows with every decision you make using
the same split. The fix is the same as before: a split that no decision has
touched.

## 21. Further Reading

{{cite:zhang2017rethinking}} is the most important paper in this chapter. It is
also one of the most important in this part of the book. It is short, the
experiments are simple enough to reproduce, and the argument is a clean
reductio, not a new technique. Read it. Then re-read the bias–variance section
of {{ch:ml-metrics}} with it in mind.

{{cite:srivastava2014}} for dropout. Both explanations of how it works,
co-adaptation and ensembling, are in it. Reading them side by side teaches you
something. They are not the same claim, and the paper does not fully commit to
either one.

{{cite:belkin2019}} for double descent. It works out the linear-regression case
in a way that makes the effect understandable, not just surprising. Read that
section if you want to know *why* the curve turns down again.

{{cite:loshchilov2019adamw}} again. This time, read it with
{{eq:norm-equilibrium}} in hand. The reason weight decay matters so much in
normalised networks is not the reason the paper gives. Holding both
explanations in your head at once is a good exercise.

**Where to go next:** {{ch:dl-cnns}} introduces the first architecture whose
built-in assumptions (its *inductive bias*) do regularisation's job through
its structure. A convolution limits which functions the model can learn. It
applies that limit before training, rather than during it.
