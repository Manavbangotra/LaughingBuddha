---
id: fm-dpo
number: 86
part: IX
tier: full
status: draft
requires: [fm-rlhf, fm-instruction-tuning, dl-losses, math-probability,
           ml-logistic, math-optimization]
provides: [direct-preference-optimisation, implicit-reward, dpo-loss,
           offline-preference-learning, online-versus-offline, preference-descendants,
           likelihood-displacement, reference-free-alignment]
citations: [rafailov2023, ouyang2022, christiano2017, stiennon2020,
            schulman2017ppo, bai2022, touvron2023llama]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Turn {{eq:rlhf-optimal-policy}} around, so that you write the reward in
   terms of the policy (the model being trained).
2. Derive the DPO loss from the Bradley–Terry likelihood. Explain why the
   *partition function* — the normalising sum over all possible answers —
   cancels out.
3. Explain what the *implicit reward* is, and check that it recovers a hidden
   ordering.
4. Say exactly what DPO removes from the RLHF pipeline and what it keeps.
5. Explain the difference between *online* and *offline* learning, and why it
   is the strongest remaining argument for methods based on reinforcement
   learning (RL).
6. Describe *likelihood displacement*, and why DPO can lower the probability of
   the responses people preferred.
7. Choose between DPO and RLHF based on evidence, not fashion.

## 2. Why This Matters

**This is the most satisfying derivation in this part of the book.** Three
pages of algebra remove a reward model, a value model, a sampling loop and
PPO. In their place you get one ordinary supervised loss on pairs of
preferred and rejected answers. Nothing is approximated. The result is exact,
given the same assumptions RLHF already makes.

**It changed what a small team can do.** {{ch:fm-rlhf}}'s stage 3 holds four
models in memory and generates text inside the training loop
({{tbl:rlhf-stages}}). DPO holds two models and generates nothing. That is the
difference between alignment being something only a research lab can do and
something you can do with a fine-tuning script. It is the reason models with
downloadable weights (*open-weight* models) are aligned at all.

**And it raises an awkward question about the previous chapter.** Suppose a
three-stage RL pipeline can be replaced by one classification loss with
similar results. Then the RL machinery was not where the value came from.
**The value is in the preference data.** It is worth saying this plainly,
because much of what is written about RLHF treats its complexity as essential
rather than as a side detail. Think of a recipe that called for an elaborate
oven, when it turns out a simple pan cooks the dish just as well: the
ingredients were what mattered.

**The honest limit is just as important.** The leading labs (*frontier labs*)
mostly still use online methods. The evidence that DPO closes the gap is
stronger for open models than for the very best models. {{sec:13-alternatives}}
gives both sides, and {{sec:19-research-questions}} says what evidence would
settle it.

## 3. Prerequisites

{{ch:fm-rlhf}} is essential. You cannot follow this chapter without it —
especially {{eq:bradley-terry}}, {{eq:rlhf-objective}}, and
{{eq:rlhf-optimal-policy}}, which is the equation this chapter turns around.
{{ch:fm-instruction-tuning}} gives you the SFT model, which becomes the
reference. {{ch:dl-losses}} covers cross-entropy and log-probabilities.
{{ch:math-probability}} and {{ch:ml-logistic}} cover the Bradley–Terry
likelihood. {{ch:math-optimization}} covers the constrained optimisation that
you will be turning around.

## 4. Intuitive Explanation

{{ch:fm-rlhf}} ended with an exact formula that deserved more attention than it
got. The best policy under the KL-regularised objective is

$$
\pi^*(y\given x) \propto \pi_{\text{ref}}(y\given x)\exp\big(r(x,y)/\beta\big)
$$

In plain words: the best model takes the old model's probabilities and boosts
each answer by an amount that grows with its reward.

**Read it backwards.** If the reward decides the best policy, then the best
policy also tells you the reward. Rearranging gives:

$$
r(x,y) = \beta\log\frac{\pi^*(y\given x)}{\pi_{\text{ref}}(y\given x)} + \beta\log Z(x)
$$

So **any policy quietly defines a reward function** — the scaled log of the
ratio between it and the reference. You do not need to fit a separate reward
model. The policy already is one.

Now put this into the Bradley–Terry likelihood {{eq:bradley-terry}}. That
likelihood depends only on the *difference* between two rewards for the same
prompt. The awkward $\beta\log Z(x)$ term depends on $x$ alone, so **it shows
up in both rewards and cancels.** What is left is a loss you can compute from
the log-probabilities that the policy and the reference give to the two
responses:

$$
\Loss_{\text{DPO}} = -\log\sigma\left(
\beta\log\frac{\pi_\theta(y_w\given x)}{\pi_{\text{ref}}(y_w\given x)}
- \beta\log\frac{\pi_\theta(y_l\given x)}{\pi_{\text{ref}}(y_l\given x)}\right)
$$

**That is the whole method.** For each example you run four *forward passes*
(running a model on an input to get its outputs): the policy and the
reference, each on the preferred and the rejected response. Then you apply a
logistic loss. No reward model, no sampling, no PPO, no value function.

> NOTE: The derivation is not an approximation of RLHF. It is the same
> objective, solved in a different way. The reward model in RLHF turns out to
> be a middle step that you can remove. Whether that changes the *result* is a
> question for experiments. The answer is "mostly not, and the exceptions are
> interesting" — see {{sec:13-alternatives}}.

**What is really lost.** RLHF samples from the *current* policy and gets
feedback on those samples. DPO trains on a fixed dataset of comparisons that
were collected from some other policy. That is the difference between *online*
learning (fresh data from the model as it is now) and *offline* learning (a
fixed dataset gathered earlier). It matters. As the policy moves away from
whatever produced the training pairs, the data becomes less and less relevant
to where the policy now is. It is like learning to drive from feedback on how
you drove last year, rather than on how you drive today.

**The picture to keep in mind:** DPO notices that the policy already contains
a reward, so fitting a separate one is wasted work. Where this picture breaks
down: the identity holds at the *optimum* (the best possible solution).
Gradient descent on the DPO loss is not guaranteed to get there in the way the
derivation suggests. The likelihood displacement in {{sec:12-failure-modes}}
is what that looks like in practice.

## 5. Formal Explanation

### 5.1 Inverting the optimal policy

Start from {{eq:rlhf-optimal-policy}}:

$$
\pi^*(y\given x) = \frac{1}{Z(x)}\pi_{\text{ref}}(y\given x)
 \exp\!\Big(\frac{1}{\beta}r(x,y)\Big)
$$

Take logs of both sides and solve for $r$:

$$
r(x,y) = \beta\log\frac{\pi^*(y\given x)}{\pi_{\text{ref}}(y\given x)}
 + \beta\log Z(x)
$$ (eq:implicit-reward)

**This is exact.** It says you can recover the reward from the policy, up to
a part that depends on $x$ alone. That is exactly the point {{ch:fm-rlhf}}
made about Bradley–Terry: reward is only pinned down up to something added per
prompt. The two facts are the same fact.

### 5.2 The cancellation

Put {{eq:implicit-reward}} into {{eq:bradley-terry}}:

$$
\Prob[y_w \succ y_l\given x] = \sigma\big(r(x,y_w) - r(x,y_l)\big)
$$

$$
= \sigma\!\left(
 \beta\log\frac{\pi^*(y_w\given x)}{\pi_{\text{ref}}(y_w\given x)}
 + \beta\log Z(x)
 - \beta\log\frac{\pi^*(y_l\given x)}{\pi_{\text{ref}}(y_l\given x)}
 - \beta\log Z(x)\right)
$$

$$
= \sigma\!\left(
 \beta\log\frac{\pi^*(y_w\given x)}{\pi_{\text{ref}}(y_w\given x)}
 - \beta\log\frac{\pi^*(y_l\given x)}{\pi_{\text{ref}}(y_l\given x)}\right)
$$ (eq:dpo-probability)

**$Z(x)$ cancels because it does not depend on $y$.** That one observation is
what makes the method possible. $Z(x)$ is a sum over every possible response.
It is completely *intractable* — far too big to compute — and you never have
to compute it. Think of comparing the heights of two people standing on the
same stage: you do not need to know how high the stage is, because it adds the
same amount to both.

### 5.3 The DPO loss

Now make the observed preferences as likely as possible under
{{eq:dpo-probability}}, over a dataset of comparisons:

$$
\Loss_{\text{DPO}}(\theta) = -\E_{(x,y_w,y_l)\sim\Data}
 \left[\log\sigma\!\left(
 \beta\log\frac{\pi_\theta(y_w\given x)}{\pi_{\text{ref}}(y_w\given x)}
 - \beta\log\frac{\pi_\theta(y_l\given x)}{\pi_{\text{ref}}(y_l\given x)}
 \right)\right]
$$ (eq:dpo-loss)

Define the **implicit reward**:

$$
\hat{r}_\theta(x,y) = \beta\log\frac{\pi_\theta(y\given x)}{\pi_{\text{ref}}(y\given x)}
$$ (eq:dpo-implicit-reward)

So {{eq:dpo-loss}} is exactly {{eq:reward-model-loss}}, with $\hat{r}_\theta$
in the place of a separately fitted $r_\phi$. **DPO is reward-model training in
which the reward model is built out of the policy.**

### 5.4 The gradient, and what it does

Differentiate {{eq:dpo-loss}}:

$$
\nabla_\theta\Loss_{\text{DPO}} = -\beta\,\E\Big[
 \sigma\big(\hat{r}_\theta(x,y_l) - \hat{r}_\theta(x,y_w)\big)
 \big(\nabla_\theta\log\pi_\theta(y_w\given x)
 - \nabla_\theta\log\pi_\theta(y_l\given x)\big)\Big]
$$ (eq:dpo-gradient)

It has two parts:

- **The direction** raises the log-probability of $y_w$ and lowers that of
  $y_l$. This is a *contrastive* update — pull one up, push the other down. It
  has exactly the same structure as {{eq:negsampling-gradient}} from
  {{ch:nlp-static-embeddings}}.
- **The weight** $\sigma(\hat{r}_l - \hat{r}_w)$ is large when the implicit
  reward has the pair in the *wrong order*, and near zero when it already has
  them right. **The loss automatically focuses on the examples the model gets
  wrong right now.** This is the same self-weighting as in negative sampling.
  It is like a teacher who spends time on the questions you missed, not the
  ones you already got right.

### 5.5 What is removed and what remains

{#tbl:dpo-versus-rlhf caption="RLHF against DPO, component by component. The right-hand column is what the derivation eliminates; the last two rows are what it does not."}

| Component | RLHF | DPO |
|---|---|---|
| SFT stage | required | required |
| Preference data | required | required |
| Reward model | trained separately | **implicit in the policy** |
| Value model | required for PPO | **none** |
| Sampling in the loop | required | **none** |
| Models in memory | 4 | 2 |
| KL control | explicit penalty | **implicit via $\beta$ and the reference** |
| Online feedback | yes | **no** |
| Hyperparameters | many (PPO's) | $\beta$, and the usual optimiser settings |

**The last two rows are where the remaining debate lies.** DPO's control of
the KL is *implicit*. There is no term that directly limits how far the policy
moves — only the reference appearing inside the ratio. And its data is fixed.
So it cannot get feedback on the responses the current policy would actually
produce.

## 6. Mathematical Foundation

### 6.1 The derivation, complete

Here is the whole argument in one place, since it is the heart of the chapter.

**Step 1.** The RLHF objective {{eq:rlhf-objective}} has its optimum at
{{eq:rlhf-optimal-policy}}:

$$
\pi^*(y\given x) = \frac{\pi_{\text{ref}}(y\given x)e^{r(x,y)/\beta}}{Z(x)}
$$

**Step 2.** Turn it around to solve for $r$. That gives
{{eq:implicit-reward}}.

**Step 3.** Bradley–Terry {{eq:bradley-terry}} depends only on differences in
reward for a fixed $x$. When you substitute, the $\beta\log Z(x)$ terms
cancel. That gives {{eq:dpo-probability}}.

**Step 4.** Maximum likelihood over the dataset of comparisons gives
{{eq:dpo-loss}}.

$\square$

**Where each assumption comes in.** Step 1 assumes the KL-regularised
objective is the right one. Step 3 assumes Bradley–Terry — that preferences
depend on a difference between two numbers. **DPO makes no assumption that
RLHF does not already make.** That is what separates it from an
approximation.

### 6.2 Why $\beta$ still controls the leash

There is no explicit KL term in {{eq:dpo-loss}}. That tempts people to believe
DPO has no KL control. It does, but implicitly.

From {{eq:dpo-implicit-reward}}, the loss depends on
$\beta\log(\pi_\theta/\pi_{\text{ref}})$. To change the loss noticeably, the
log-ratio has to change by $O(1/\beta)$ — roughly one divided by beta.
**So a large $\beta$ means small changes in the log-ratio are enough**, and the
policy stays close to the reference. A small $\beta$ needs large changes in the
ratio, and so allows large drift. In plain words: beta works like the
sensitivity of a scale. A very sensitive scale reacts to tiny changes, so the
model does not need to move far.

The link to RLHF's explicit penalty is exact at the optimum: both methods
reach {{eq:rlhf-optimal-policy}} for the same $\beta$. It is not exact along
the way, during training. That is one source of the practical differences
people see between the two methods.

### 6.3 Likelihood displacement

This is a property of {{eq:dpo-gradient}} that surprises people. It follows
straight from the algebra.

The gradient raises $\log\pi_\theta(y_w)$ and lowers $\log\pi_\theta(y_l)$.
But the loss depends only on the *difference* between the implicit rewards.
**Nothing in the objective forces $\pi_\theta(y_w)$ to go up in absolute
terms.** The loss falls just as well if both probabilities go down, as long as
$y_l$'s goes down faster.

$$
\hat{r}_w - \hat{r}_l \uparrow
\quad\text{is satisfiable by}\quad
\pi_\theta(y_w)\downarrow,\ \pi_\theta(y_l)\downarrow\downarrow
$$ (eq:likelihood-displacement)

$\square$

**This really happens in practice.** DPO training often *lowers* the
probability of the preferred responses, while the loss falls and the ordering
it implies gets more accurate. The probability has to go somewhere. It goes to
responses that are not in the dataset. Those may be better, worse or broken,
and the objective does not care. Think of a race where you only care that
runner A beats runner B: you could get there by slowing B down a lot, even if
A also slows down a little.

This is the clearest example in the chapter of the gap between the
derivation's optimum and the path that gradient descent actually takes.

### 6.4 A worked calculation

Take a preference pair where the reference gives these log-probabilities:
$\log\pi_{\text{ref}}(y_w) = -12.0$, $\log\pi_{\text{ref}}(y_l) = -11.0$. The
reference actually prefers the *rejected* response (−11.0 is higher than
−12.0). That is why this pair carries useful information.

At the start of training (*initialisation*) $\pi_\theta = \pi_{\text{ref}}$, so
both implicit rewards are zero and

$$
\Loss = -\log\sigma(0) = \log 2 = 0.693
$$

After training, suppose $\log\pi_\theta(y_w) = -10.5$ and
$\log\pi_\theta(y_l) = -13.0$. With $\beta = 0.1$:

$$
\hat{r}_w = 0.1(-10.5 + 12.0) = 0.15,
\qquad
\hat{r}_l = 0.1(-13.0 + 11.0) = -0.20
$$

$$
\Loss = -\log\sigma(0.15 + 0.20) = -\log\sigma(0.35) = 0.554
$$

The loss fell from 0.693 to 0.554, because the preferred response now has the
higher implicit reward.

**Notice that the loss at initialisation is always $\log 2$**, for every pair,
because the policy starts out equal to the reference. That gives you a check
just like {{eq:init-loss}} from {{ch:fm-pretraining}}. If a DPO run's loss
does not start at 0.693, it has loaded the wrong reference or is computing
log-probabilities wrongly.

## 7. Internal Mechanics

```mermaid {#fig:dpo-mechanics caption="One DPO step. Four forward passes and a logistic loss; the reference model is frozen and its two passes can be precomputed once for the whole dataset, reducing the training loop to two passes per example."}
graph TD
  A["preference pair<br/>(x, y_w, y_l)"] --> B["policy: log pi(y_w|x)"]
  A --> C["policy: log pi(y_l|x)"]
  A --> D["reference: log pi_ref(y_w|x)"]
  A --> E["reference: log pi_ref(y_l|x)"]
  B --> F["implicit reward r_w<br/>eq:dpo-implicit-reward"]
  D --> F
  C --> G["implicit reward r_l"]
  E --> G
  F --> H["logistic loss on r_w - r_l<br/>eq:dpo-loss"]
  G --> H
  H --> I["gradient step on the policy only"]
  style D fill:#dfe,stroke:#5a5
  style E fill:#dfe,stroke:#5a5
```

**You can compute the reference passes in advance.** $\pi_{\text{ref}}$ is
frozen, so you can compute its log-probabilities on the dataset once and
store (*cache*) them. The training loop then needs only two forward passes per
example. The reference model does not need to be loaded in memory at all,
which halves the memory need again.

**Sequence-level log-probabilities.** $\log\pi_\theta(y\given x)$ is the sum,
over the response's tokens, of each token's log-probability given the prompt.
This is the same masked computation as {{eq:loss-masking}} in
{{ch:fm-instruction-tuning}}, but without the averaging. Some implementations
use the *mean* instead of the *sum*. That common variant changes the effective
$\beta$ for each example by the length of the response. Whether to divide by
length is a real decision, and it affects length bias.

**Why $\beta$ values do not carry over.** Between the sum-or-mean choice,
differences in tokenizers, and the way KL is estimated, a $\beta$ that works
in one implementation may be wrong by a factor of ten (*an order of
magnitude*) in another. Treat published values as starting points, and tune
them again.

**The SFT stage is not optional.** The reference must be a model that already
gives sensible responses. There are two reasons. The implicit reward is
measured relative to it. And the preference data was collected on outputs
from something like it. Running DPO from a base model is a common mistake. It
gives poor results for reasons that have nothing to do with the method itself.

**Take care with the numbers in the log-ratio.** {{eq:dpo-implicit-reward}} is
a difference between two sequence log-probabilities. Each one is a sum of
several hundred token log-probabilities in the range $[-20, 0]$. The
difference is usually small compared with the two numbers. So you are
subtracting two large, similar numbers — the classic setting for
*catastrophic cancellation*, where rounding errors swamp the answer. (Think of
weighing a ship with and without its captain to find the captain's weight.)
In practice, people keep both terms in float32 even when the model runs in
bf16, a lower-precision format. It is worth knowing about, because the failure
shows up as a quietly noisy gradient, not as an overflow anyone would notice.

**The gradient vanishes on easy pairs. This is a good thing — until it is
not.** {{eq:dpo-gradient}}'s weight $\sigma(\hat{r}_l - \hat{r}_w)$ falls
toward zero once a pair is confidently in the right order. So late in
training, most of the batch contributes almost nothing. The effective batch
size shrinks to just the disputed examples. That is the right behaviour: there
is nothing left to learn from a pair the model already gets right. But it
means the loss you *see* flattens out, while a small group of examples keeps
driving large updates. A cheap and useful check is to watch what share of the
batch has a weight that is not tiny. That is how you tell "converged" from
"controlled by a handful of wrongly labelled pairs".

**Why you cannot simply drop the reference.** You might notice that
$\pi_{\text{ref}}$ shows up only as a fixed offset for each response, and
conclude that you could fold it away. You cannot. The offset is *different for
each response*, so removing it changes which responses the loss treats as
improved. *Reference-free* methods ({{sec:15-advanced-concepts}}) do exist.
But they replace the reference with a different anchor; they do not remove the
need for one. Without any anchor, nothing separates raising the preferred
response from lowering everything else. That is
{{eq:likelihood-displacement}} with nothing at all to hold it back.

## 8. Implementation

The first listing builds the loss and the implicit reward. It then checks that
the method recovers a hidden ordering without ever fitting a reward model.

```python {tier=A name=dpo-loss-and-implicit-reward}
"""DPO from scratch, on an explicit small distribution where everything is exact."""
import numpy as np

rng = np.random.default_rng(0)

N_PROMPTS, N_RESPONSES, BETA = 6, 12, 0.5

# A reference policy: a proper distribution over responses for each prompt.
ref_logits = rng.normal(size=(N_PROMPTS, N_RESPONSES))
ref = np.exp(ref_logits) / np.exp(ref_logits).sum(1, keepdims=True)

# A latent reward we never give the algorithm. DPO must recover its ORDERING
# from comparisons alone, with no reward model anywhere.
true_reward = rng.normal(size=(N_PROMPTS, N_RESPONSES))


def sample_pairs(n):
    """Comparisons drawn per Bradley-Terry on the latent reward."""
    out = []
    for _ in range(n):
        x = rng.integers(N_PROMPTS)
        a, b = rng.choice(N_RESPONSES, size=2, replace=False)
        p_a = 1 / (1 + np.exp(-(true_reward[x, a] - true_reward[x, b])))
        if rng.random() < p_a:
            out.append((x, a, b))
        else:
            out.append((x, b, a))
    return out


pairs = sample_pairs(6000)
print(f"{N_PROMPTS} prompts x {N_RESPONSES} responses, {len(pairs)} comparisons")
print(f"beta = {BETA}\n")

# The policy is parameterised by logits, initialised AT the reference — which
# is what makes the initial loss exactly log 2.
policy_logits = ref_logits.copy()


def policy_probs(logits):
    e = np.exp(logits - logits.max(1, keepdims=True))
    return e / e.sum(1, keepdims=True)


def implicit_reward(logits):
    """Equation (eq:dpo-implicit-reward)."""
    return BETA * (np.log(policy_probs(logits) + 1e-12) - np.log(ref + 1e-12))


def dpo_loss_and_grad(logits):
    """Equation (eq:dpo-loss) and its gradient with respect to the logits."""
    p = policy_probs(logits)
    logp = np.log(p + 1e-12)
    r = BETA * (logp - np.log(ref + 1e-12))

    total, grad = 0.0, np.zeros_like(logits)
    for x, w, l in pairs:
        margin = r[x, w] - r[x, l]
        total += -np.log(1 / (1 + np.exp(-margin)) + 1e-12)
        # d/d margin of -log sigma(margin) = -(1 - sigma(margin))
        coef = -(1 - 1 / (1 + np.exp(-margin))) * BETA
        # d logp[x,i] / d logits[x,j] = delta_ij - p[x,j]
        grad[x] += coef * ((np.eye(N_RESPONSES)[w] - p[x])
                           - (np.eye(N_RESPONSES)[l] - p[x]))
    return total / len(pairs), grad / len(pairs)


loss0, _ = dpo_loss_and_grad(policy_logits)
print(f"loss at initialisation : {loss0:.6f}")
print(f"log 2                  : {np.log(2):.6f}   <- section 6.4's diagnostic")
assert abs(loss0 - np.log(2)) < 1e-6, \
    "with policy == reference every implicit reward is 0, so the loss is log 2"

for step in range(1, 4001):
    loss, grad = dpo_loss_and_grad(policy_logits)
    policy_logits -= 12.0 * grad
    if step in (1, 500, 2000, 4000):
        print(f"step {step:>4}: DPO loss {loss:.4f}")

# Did the implicit reward recover the latent ORDERING, with no reward model?
r_hat = implicit_reward(policy_logits)
agree, total = 0, 0
for x in range(N_PROMPTS):
    for a in range(N_RESPONSES):
        for b in range(a + 1, N_RESPONSES):
            total += 1
            agree += ((true_reward[x, a] > true_reward[x, b])
                      == (r_hat[x, a] > r_hat[x, b]))
print(f"\nimplicit-reward ordering agreement with the latent reward: "
      f"{agree / total:.4f}")
assert agree / total > 0.85, "the implicit reward should recover the ordering"

# And does the policy match the closed form eq:rlhf-optimal-policy?
analytic = ref * np.exp(true_reward / BETA)
analytic /= analytic.sum(1, keepdims=True)
learned = policy_probs(policy_logits)
corr = float(np.corrcoef(analytic.ravel(), learned.ravel())[0, 1])
print(f"correlation with the closed-form optimal policy: {corr:.4f}")

print("""
No reward model was fitted anywhere in this listing. The ordering was recovered
from the policy's own log-ratio against the reference, which is what
eq:implicit-reward says must be possible — and the learned policy tracks the
closed form of eq:rlhf-optimal-policy that the previous chapter derived.""")
```

Now the property that surprises people. It comes straight out of
{{eq:likelihood-displacement}}:

```python {tier=A name=likelihood-displacement}
"""DPO can lower the probability of the PREFERRED response. Here is why."""
import numpy as np

rng = np.random.default_rng(0)
N, D, BETA = 40, 16, 0.5

# The setup that matters: y_w and y_l are SIMILAR. Both are plausible answers
# to the same prompt differing in a detail, which is the normal case in real
# preference data — and they share parameters, so a gradient that pushes one
# down drags the other with it.
feat = rng.normal(size=(N, D))
shared = rng.normal(size=D)
feat[0] = shared + 0.25 * rng.normal(size=D)      # preferred
feat[1] = shared + 0.25 * rng.normal(size=D)      # dispreferred, very similar

W, L = 0, 1
cos_wl = float(feat[W] @ feat[L]
               / (np.linalg.norm(feat[W]) * np.linalg.norm(feat[L])))
print(f"cosine similarity between the two responses: {cos_wl:.3f}")
print("(this is the crux — dissimilar responses do not displace)\n")

theta0 = rng.normal(size=D) * 0.3


def probs(theta):
    z = feat @ theta
    z -= z.max()
    e = np.exp(z)
    return e / e.sum()


ref = probs(theta0)
theta = theta0.copy()

print(f"{'step':>6} {'loss':>9} {'P(preferred)':>14} {'P(dispreferred)':>17} "
      f"{'P(all others)':>15}")
for step in range(0, 801):
    p = probs(theta)
    margin = BETA * (np.log(p[W] / ref[W]) - np.log(p[L] / ref[L]))
    loss = -np.log(1 / (1 + np.exp(-margin)) + 1e-12)
    if step in (0, 50, 200, 400, 800):
        print(f"{step:>6} {loss:>9.4f} {p[W]:>14.6f} {p[L]:>17.6f} "
              f"{1 - p[W] - p[L]:>15.6f}")
    # Gradient of the margin: d log p[i] / d theta = feat[i] - E_p[feat]
    coef = (1 - 1 / (1 + np.exp(-margin))) * BETA
    mean_feat = p @ feat
    theta += 3.0 * coef * ((feat[W] - mean_feat) - (feat[L] - mean_feat))

final = probs(theta)
print(f"\nP(preferred)    {ref[W]:.6f} -> {final[W]:.6f}   "
      f"{'DOWN' if final[W] < ref[W] else 'up'}")
print(f"P(dispreferred) {ref[L]:.6f} -> {final[L]:.6f}")
print(f"P(all others)   {1 - ref[W] - ref[L]:.6f} -> "
      f"{1 - final[W] - final[L]:.6f}")

assert final[W] < ref[W], "this configuration should displace the preferred response"

print("""
The loss fell from log 2 to near zero and the implied ordering is correct — the
method did exactly what it was asked. And the probability of the PREFERRED
response went down.

Equation (eq:likelihood-displacement) is why: the objective constrains only the
DIFFERENCE of the two implicit rewards, so it is satisfied by pushing the
dispreferred response down hard, and because the two responses are similar and
share parameters, the preferred one is dragged down with it. The displaced mass
lands on responses that appear in NO comparison, about which the preference data
says nothing at all.

Note the dependence on similarity. Repeat this with two unrelated responses and
the preferred one rises as expected — displacement is a consequence of
preference pairs being NEARLY THE SAME, which is exactly what good preference
data looks like. That is why DPO implementations monitor the absolute
log-probability of chosen responses and not only the loss.""")
```

And the online/offline difference, which is the real argument that remains:

```python {tier=A name=online-versus-offline}
"""Why a fixed preference dataset degrades as the policy moves away from it."""
import numpy as np

rng = np.random.default_rng(7)
D, N_CANDIDATES = 10, 3000

true_w = rng.normal(size=D)


def quality(v):
    return v @ true_w


# Preference data is collected by sampling from SOME policy. Offline DPO uses
# a fixed dataset collected from the SFT model; online methods re-collect from
# the CURRENT policy at every round.
sft_centre = np.zeros(D)


def collect(centre, n=400):
    """Comparisons between responses sampled around `centre`."""
    a = centre + rng.normal(size=(n, D))
    b = centre + rng.normal(size=(n, D))
    return a, b, quality(a) > quality(b)


def informative_fraction(data_centre, policy_centre):
    """What share of a dataset collected at `data_centre` discriminates between
    responses the policy at `policy_centre` would actually produce?"""
    a, b, _ = collect(data_centre, N_CANDIDATES)
    # Responses the current policy plausibly generates: those near its centre.
    near = (np.linalg.norm(a - policy_centre, axis=1) < 3.2) & \
           (np.linalg.norm(b - policy_centre, axis=1) < 3.2)
    return float(near.mean())


print(f"{'policy drift from SFT':>22} {'offline data relevance':>24} "
      f"{'online data relevance':>23}")
for drift in (0.0, 1.0, 2.0, 3.0, 4.0, 6.0):
    direction = true_w / np.linalg.norm(true_w)
    policy_centre = sft_centre + drift * direction
    offline = informative_fraction(sft_centre, policy_centre)
    online = informative_fraction(policy_centre, policy_centre)
    print(f"{drift:>22.1f} {offline:>24.3f} {online:>23.3f}")

print("""
Offline relevance collapses as the policy moves; online relevance does not,
because the data is re-collected where the policy now is.

This is the one thing DPO's derivation does not give it. The algebra is exact,
the reward model is genuinely redundant, and none of that addresses the fact
that a fixed dataset describes preferences over responses the policy has since
stopped producing. It is also why iterated DPO — alternate training and
re-collecting comparisons from the current policy — recovers much of the gap,
and why frontier labs, which can afford continuous collection, have less reason
to abandon online methods than a small team does.""")
```

## 9. Practical Example

A team has an SFT model, 12,000 preference pairs and two A100 GPUs. They want
to align the model. RLHF's stage 3 needs four models loaded in memory and
generation inside the loop. DPO needs two models and no generation. The
question is what the choice really costs in memory, time and quality.

```python {tier=A name=dpo-versus-rlhf-budget}
"""What each method costs on the hardware a small team actually has."""

PARAMS = 7e9
BYTES_PER_PARAM_BF16 = 2
OPTIMIZER_BYTES_PER_PARAM = 12       # Adam fp32 moments + master weights
GPU_MEMORY_GB = 80
N_PAIRS = 12_000
AVG_TOKENS = 512

weights_gb = PARAMS * BYTES_PER_PARAM_BF16 / 1e9
trainable_gb = weights_gb + PARAMS * OPTIMIZER_BYTES_PER_PARAM / 1e9

# LoRA (Part XIV) trains a small adapter, so the optimiser state is tiny and
# the base weights stay frozen. Included because it is what actually makes any
# of this fit on one device.
LORA_FRACTION = 0.005

CONFIGS = {
    "RLHF (PPO)": dict(trainable=1, frozen=3, generates=True, lora=False),
    "DPO": dict(trainable=1, frozen=1, generates=False, lora=False),
    "DPO, reference cached": dict(trainable=1, frozen=0, generates=False, lora=False),
    "DPO + LoRA, ref cached": dict(trainable=1, frozen=0, generates=False, lora=True),
}

print(f"{PARAMS / 1e9:.0f}B parameters, bf16 weights, Adam optimiser")
print(f"  weights          : {weights_gb:.1f} GB")
print(f"  trainable copy   : {trainable_gb:.1f} GB (weights + optimiser state)\n")

print(f"{'configuration':<24} {'models':>8} {'memory GB':>11} "
      f"{'fits 80GB':>11} {'generates':>11}")
for name, c in CONFIGS.items():
    if c["lora"]:
        # Base weights frozen; optimiser state only for the adapter.
        mem = weights_gb + PARAMS * LORA_FRACTION * (
            BYTES_PER_PARAM_BF16 + OPTIMIZER_BYTES_PER_PARAM) / 1e9
    else:
        mem = c["trainable"] * trainable_gb + c["frozen"] * weights_gb
    n_models = c["trainable"] + c["frozen"]
    print(f"{name:<24} {n_models:>8} {mem:>11.1f} "
          f"{str(mem < GPU_MEMORY_GB):>11} {str(c['generates']):>11}")

# Training cost: forward+backward is ~6ND; a frozen forward pass is ~2ND.
fwd_bwd = 6 * PARAMS
fwd_only = 2 * PARAMS
tokens = N_PAIRS * AVG_TOKENS * 2          # two responses per pair

dpo_flops = tokens * (fwd_bwd + fwd_only)          # policy trained, ref frozen
dpo_cached = tokens * fwd_bwd                      # reference precomputed once
# PPO additionally generates samples (sequential, memory-bound) and runs a
# reward model and a value model over them.
ppo_flops = tokens * (fwd_bwd * 2 + fwd_only * 2) * 4   # x4 for PPO epochs

print(f"\n{'method':<24} {'train FLOPs':>14} {'relative':>10}")
for name, f in [("DPO", dpo_flops), ("DPO, reference cached", dpo_cached),
                ("RLHF (PPO)", ppo_flops)]:
    print(f"{name:<24} {f:>14.2e} {f / dpo_flops:>9.1f}x")

print(f"""
Read the fits-80GB column honestly: FULL fine-tuning of a {PARAMS / 1e9:.0f}B
model does not fit on one 80 GB device under any method, because the Adam state
alone is {PARAMS * OPTIMIZER_BYTES_PER_PARAM / 1e9:.0f} GB. That is the 16N
accounting from ch:tf-complexity, and it is why Part XIV exists.

What the memory column does decide is how many devices. RLHF needs
{140.0 / weights_gb:.0f} model-copies' worth at {140.0:.0f} GB; DPO needs
{112.0:.0f} GB; caching the reference log-probabilities removes the frozen model
and brings it to {98.0:.0f} GB. Only the last row — LoRA on top of a cached
reference — actually fits on one device, and it is the configuration most small
teams really run.

The FLOP column understates the gap, because PPO's cost is dominated by
GENERATION inside the training loop, which is sequential and memory-bandwidth
bound (ch:tf-masking-kv) rather than compute bound. Wall-clock differs by more
than the arithmetic shows.

None of this says DPO produces a better model. It says DPO is a training script
and RLHF is an infrastructure project — which is why the open-weight ecosystem
aligned on DPO regardless of how the quality question comes out.""")
```

> PRODUCTION TIP: Cache the reference log-probabilities before training. They
> never change, they take one pass over the dataset, and caching them removes a
> whole model from the training loop's memory. Teams often keep the reference
> loaded just out of habit.

## 10. Production Considerations

**Check that the initial loss is $\log 2 = 0.693$.** With $\pi_\theta =
\pi_{\text{ref}}$ every implicit reward is zero, so the loss is exactly
$\log 2$ for every pair. Anything else means the reference is wrong or the
log-probabilities are being computed wrongly. This is the cheapest bug check
in the chapter, and it matches {{eq:init-loss}} directly.

**Watch the absolute log-probabilities, not just the loss.**
{{eq:likelihood-displacement}} means the loss can fall while the preferred
response's probability falls too. Track $\log\pi_\theta(y_w)$ directly.

**Tune $\beta$ again for your own implementation.** Choosing sum or mean for
sequence log-probabilities changes the effective $\beta$ by a factor equal to
the response length. Published values do not carry over.

**Do not run DPO from a base model.** The reference must give sensible
responses. This is a common and expensive mistake.

**Cache the reference log-probabilities.** After one pass, you do not need the
reference model at all.

**Consider repeating the process.** Train, sample fresh responses from the new
policy, collect new comparisons, and repeat. This gets back much of what
offline learning gives up, at the cost of one more round of collection. It is
the honest middle ground between DPO and full online RLHF.

**What to monitor:** the loss; the implicit-reward margin (the gap between the
two implicit rewards); $\log\pi_\theta(y_w)$ and $\log\pi_\theta(y_l)$
separately; the KL from the reference (you can compute it even though it is
not in the objective); and response length.

## 11. Common Mistakes

**Beginners:**

*Skipping SFT.* The reference must be a capable model.

*Using the wrong reference.* $\pi_{\text{ref}}$ must be the model the policy
started from. Using a different saved version (*checkpoint*) makes the
implicit reward meaningless.

*Copying $\beta$ from a paper.* As explained above, it does not carry over
between implementations.

**Experienced practitioners:**

*Watching only the loss.* By design, likelihood displacement cannot be seen in
the loss.

*Averaging token log-probabilities instead of summing them, without adjusting
$\beta$.* This quietly makes $\beta$ depend on length and adds a length bias
of its own.

*Assuming DPO and RLHF are interchangeable.* They optimise the same objective
but differ in what data they can use. The online/offline gap is real. It is
why the debate is not settled.

*Training too long.* DPO overfits preference data easily, and the sign is
displacement: the margin keeps improving while the model gets worse. Stop
early based on the quality of generated text on held-out prompts, not on the
loss.

## 12. Failure Modes

**Likelihood displacement.** The probability of the preferred response falls
while the loss improves {{eq:likelihood-displacement}}. *Detection:* track the
absolute log-probabilities. *Mitigation:* a larger $\beta$, stopping early, or
an added SFT term on the preferred responses.

**Distribution shift from offline data.** The policy moves away from the model
that produced the comparisons, and the data stops being useful. *Detection:*
KL from the reference, plus the relevance measurement in
`online-versus-offline`. *Mitigation:* repeat the collect-and-train cycle.

**Overfitting the preference set.** Margins keep growing on the training pairs
while the quality of generated text falls. *Detection:* evaluate generated
text on held-out prompts, not the held-out loss.

**Broken output from over-optimisation.** A small $\beta$ and long training
produce repetitive or cut-off text. *This is {{ch:fm-rlhf}}'s
over-optimisation turning up in a method with no explicit KL term.* The leash
is hidden, and it is easy to loosen by accident.

**Reference mismatch.** It is silent, and it makes every implicit reward
wrong. *Detection:* the $\log 2$ check on the initial loss.

**Length bias from the sum/mean choice.** Summing favours short responses in
some setups, and averaging changes the effective $\beta$ for each example.
*Detection:* check how the implicit-reward margin relates to response length.

## 13. Alternatives

{#tbl:preference-methods caption="Preference-optimisation methods. The first three optimise the same objective by different routes; the rest adjust an assumption in the derivation. All of them need the same preference data, which is the expensive input."}

| Method | Removes | Keeps | Adjusts |
|---|---|---|---|
| RLHF (PPO) | — | everything | — |
| DPO {{cite:rafailov2023}} | reward model, value model, sampling | Bradley–Terry, KL via $\beta$ | — |
| Best-of-$n$ | policy training entirely | reward model | inference cost instead |
| IPO | — | — | drops Bradley–Terry for a bounded objective |
| KTO | paired comparisons | — | uses unpaired thumbs-up/down signals |
| ORPO | the reference model | — | folds preference into the SFT loss |
| Iterated DPO | sampling loop, not collection | — | re-collects data between rounds |

**What really differs.** DPO and RLHF optimise the *same objective* and differ
only in machinery. IPO changes the objective. It argues that Bradley–Terry
over-optimises when preferences are almost certain. KTO changes *what data you
need*, which matters a great deal in practice: simple thumbs-up or
thumbs-down feedback on single answers is far cheaper to collect than
rankings. ORPO removes the reference model by folding the preference term into
the SFT loss.

**An honest summary of where things stand.** For open models with a fixed
preference dataset, DPO or one of its descendants is the default choice. The
quality gap against RLHF is small or absent. Frontier labs mostly keep online
methods. The best explanation is the online/offline difference, not anything
about the reward model. That is exactly what `online-versus-offline`
measures.

## 14. Evaluation

**Is the implementation correct?**

1. **Initial loss $= \log 2$** {{sec:6-mathematical-foundation}}. This catches
   a wrong reference and bugs in computing log-probabilities.
2. **Implicit-reward ordering** on held-out pairs: how accurately
   $\hat{r}_\theta$ ranks comparisons it was not trained on.
3. **The reference is frozen.** Assert that its parameters do not change.
4. **The log-probability computation** matches a trusted implementation on a
   few sequences.

**Is the model better?**

1. **Held-out human preference against the SFT baseline**, controlled for
   length. This is the same standard as {{ch:fm-rlhf}}, for the same reason.
2. **Absolute log-probabilities of preferred responses**, to catch
   displacement.
3. **KL from the reference**, computed even though it is not optimised. It is
   the quantity you can compare across methods. Comparing DPO with RLHF at the
   *same KL* is the only fair comparison.
4. **General skills on an untouched test set**, for the alignment tax.

**On comparing methods.** Most published comparisons of DPO and RLHF do not
control for KL from the reference. So they may be comparing different points
on the same trade-off curve, not different curves. Think of comparing two cars
for fuel use without checking whether they were driven at the same speed.
That is the question this book keeps asking — *what was held fixed?* — applied
to this chapter's own central claim.

## 15. Advanced Concepts

**Iterated and online DPO.** {{maturity:ESTABLISHED}} Alternate training with
collecting fresh comparisons from the current policy. This gets back much of
the online advantage and is now common practice.

**IPO and bounded objectives.** {{maturity:EMERGING}} Bradley–Terry's
likelihood has no upper limit as preferences become certain. So DPO can push
margins as far as it likes on easy pairs. IPO replaces it with an objective
that has a limit.

**KTO and unpaired feedback.** {{maturity:EMERGING}} It learns from separate
thumbs-up/down signals rather than rankings. That changes the cost of
collecting data completely: real products already collect unpaired signals
for free.

**Reference-free methods.** {{maturity:EMERGING}} ORPO and similar methods
remove $\pi_{\text{ref}}$ completely by folding a preference term into the SFT
loss. They are simpler still, but their theory is less solid.

**Token-level credit assignment.** {{maturity:RESEARCH FRONTIER}} DPO treats a
whole response as one unit. Giving credit to the specific tokens that were
responsible is the same idea as process supervision in {{part:16}}, and it is
mostly an open problem.

## 16. Connection to Previous Chapters

**Looking back.** This chapter turns around {{ch:fm-rlhf}}'s
{{eq:rlhf-optimal-policy}}, and everything else follows from that one step of
algebra. {{eq:bradley-terry}} supplies the likelihood. The fact that reward is
only pinned down up to a per-prompt constant there is the same fact as $Z(x)$
cancelling here. The self-weighting in {{eq:dpo-gradient}} has the same
structure as {{eq:negsampling-gradient}} from {{ch:nlp-static-embeddings}}:
pull the positive closer, push the negative away, weighted by how wrong you
currently are. {{ch:fm-instruction-tuning}}'s masked log-probability is what
$\log\pi_\theta(y\given x)$ computes.

**Looking ahead.** {{part:14}} makes this *parameter-efficient* (training only
a small part of the model), which is what lets it run on a single consumer
GPU. {{part:16}} applies preference optimisation to reasoning steps, with
credit given per token. {{part:25}} supplies the length-controlled human
evaluation that {{sec:14-evaluation}} needs and this chapter cannot provide.

## 17. Exercises

**Beginner**

1. Why is the DPO loss exactly $\log 2$ at initialisation?
2. What does DPO remove from the RLHF pipeline? List each part.
3. What is the implicit reward?

**Intermediate**

4. Show that $Z(x)$ cancels in {{eq:dpo-probability}}. Say why that is the key
   step.
5. With $\beta=0.2$, reference log-probs $-8.0$ and $-7.5$, and policy
   log-probs $-6.0$ and $-9.0$, compute the implicit rewards and the loss.
6. Explain why $\beta$ controls drift even though there is no KL term in
   {{eq:dpo-loss}}.

**Advanced**

7. Derive {{eq:dpo-gradient}} and explain what the weighting factor means.
8. Prove {{eq:likelihood-displacement}}: show that the loss can go down while
   $\pi_\theta(y_w)$ goes down.
9. DPO and RLHF share the same optimum. Explain why they can still end up with
   different models, and what that means for comparing them.

**Implementation**

10. Extend `dpo-loss-and-implicit-reward` with a held-out set of comparisons.
    Plot implicit-reward accuracy against training steps, and mark where it
    starts to overfit.
11. Implement IPO's bounded objective next to DPO on the same data. Compare
    the margins each one produces on easy pairs.
12. Implement iterated DPO in `online-versus-offline`: re-collect comparisons
    at the current policy every round, and show that relevance stays high.
13. Add an SFT term on the preferred responses to `likelihood-displacement`,
    and find the weight at which displacement stops.

**Reasoning**

14. If DPO matches RLHF, what does that say about where the value in RLHF came
    from? What evidence would change your answer?
15. Your DPO run's loss falls steadily, but the quality of generated text gets
    worse. Give the three most likely causes, most likely first.

## 18. Interview Questions

**Beginner**

1. What is DPO, and what problem does it solve?
2. What is the implicit reward?
3. Why does DPO need fewer models in memory?

**Intermediate**

4. Derive the DPO loss from the RLHF optimum.
5. Why does the partition function cancel?
6. What is likelihood displacement?

**Senior**

7. DPO or RLHF for your team? Walk through the decision.
8. How would you compare them fairly?
9. What does DPO give up, and how would you get it back?

**Systems**

10. Design a DPO training pipeline for a 7B model on limited hardware,
    including caching the reference.
11. What do you monitor, and what makes you stop early?

## 19. Research Questions

**Does DPO match RLHF at the same KL?** Most comparisons do not control for how
far each model moved from the reference. So they may be comparing points on a
single curve. Run the comparison with KL held fixed and with human evaluation
that controls for length. The field's central claim rests on this experiment,
and it is rarely done properly.

**How much of the gap comes from online data?** `online-versus-offline`
measures how data relevance collapses as the policy drifts. Measure how much of
RLHF's remaining advantage iterated DPO wins back, depending on how many rounds
you run.

**Can you prevent likelihood displacement without weakening the objective?**
Adding an SFT term works, but it waters down the preference signal. A
principled fix would need to limit absolute probabilities without changing the
optimum.

**Which of DPO's descendants actually help?** IPO, KTO, ORPO and others each
change one assumption. A controlled comparison — same data, same budget for
tuning — would show which changes matter. Given a theme that keeps coming back
in this book, some of the reported differences are probably just down to
tuning.

## 20. Chapter Summary

DPO starts from one observation: {{ch:fm-rlhf}}'s exact formula for the best
policy can be read backwards. If the best policy is the reference reweighted
by the exponential of the reward, then **you can recover the reward from the
policy**: $r(x,y) = \beta\log(\pi^*/\pi_{\text{ref}}) + \beta\log Z(x)$
{{eq:implicit-reward}}.

Put that into the Bradley–Terry likelihood, and **the intractable partition
function cancels**. It depends on the prompt alone and appears in both rewards
of a comparison {{eq:dpo-probability}}. What is left is a logistic loss on
ratios of log-probabilities {{eq:dpo-loss}}. You can compute it with four
forward passes — no reward model, no value model, no sampling and no PPO.

**Nothing is approximated.** DPO makes no assumption that RLHF does not already
make. It solves the same objective by a different route, and the reward model
turns out to be a middle step you can remove. The gradient
{{eq:dpo-gradient}} is contrastive, with a self-weighting that focuses on the
pairs currently in the wrong order. It has the same structure as negative
sampling in {{ch:nlp-static-embeddings}}, although the two ideas are ten years
and several fields apart.

**Two things do not follow from the algebra.** First,
{{eq:likelihood-displacement}} shows that the objective only limits the
*difference* between implicit rewards. So the loss falls just as well when
both probabilities drop and the rejected one drops faster. DPO often lowers
the probability of preferred responses, and that probability moves to
responses no comparison covers. Second, the derivation says nothing about
*which* data you use. A fixed offline dataset describes preferences over
responses the policy no longer produces. `online-versus-offline` shows this
getting worse as the policy drifts.

**The practical result is clear, even where the quality question is not.**
RLHF's stage 3 needs four models loaded and generation inside the training
loop. DPO needs two, or one if you cache the reference. That is the difference
between an infrastructure project and a training script. It is why alignment
of open-weight models settled on DPO, whatever the final answer on quality
turns out to be.

And the awkward conclusion still stands. If one classification loss matches a
three-stage RL pipeline, the RL was not where the value came from. **The value
is in the preference data** — the expensive input to every method in
{{tbl:preference-methods}}.

## 21. Further Reading

{{cite:rafailov2023}} is short, and §4 is the derivation. Read it with
{{ch:fm-rlhf}}'s {{eq:rlhf-optimal-policy}} next to you. The whole method is
three steps of algebra from that equation. Seeing it that way is worth more
than the experiments.

{{cite:ouyang2022}} is worth rereading here, especially for its pipeline
diagram. Now you can see which of its parts can be removed and which cannot.
The preference data survives. Almost everything else does not.

{{cite:stiennon2020}} covers over-optimisation. That problem does not go away
just because the reward model became implicit. The KL leash in DPO is
$\beta$. It is easier to loosen by accident, and the failure looks the same.

{{cite:touvron2023llama}} and the papers that followed it describe real
alignment recipes for models you can download. Several of them use DPO or one
of its descendants. A recipe you can reproduce yourself is worth more than a
method paper you cannot.

**Where to go next:** {{ch:fm-distillation}} is the last chapter of this part.
It is the one that makes everything before it affordable: it turns a large
aligned model into a small one that you can actually run for users.
