---
id: fm-rlhf
number: 85
part: IX
tier: full
status: draft
requires: [fm-instruction-tuning, fm-pretraining, dl-losses, math-probability,
           ml-logistic, math-optimization, dl-optimizers]
provides: [rlhf, bradley-terry, reward-model, preference-pair, kl-penalty,
           reward-hacking, over-optimisation, alignment-tax, policy-optimisation,
           reference-policy, constitutional-ai, rlaif]
citations: [ouyang2022, christiano2017, stiennon2020, schulman2017ppo, bai2022,
            wei2022flan, brown2020, hoffmann2022chinchilla]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Explain why examples of good answers (*demonstrations*) cannot show that one
   answer is better than another, and what you gain by asking people to compare
   two answers instead.
2. Derive the Bradley–Terry model and its log-likelihood. Then use it to fit a
   *reward model* — a model that gives each answer a score — from pairs of
   answers that people have compared.
3. State the KL-regularised RLHF objective (the goal the training tries to
   reach) and explain what each part of it is for.
4. Explain *reward over-optimisation* — pushing so hard on the score that real
   quality drops — and show it as something you can measure.
5. Describe the three-stage pipeline and say what each stage costs.
6. Explain what {{cite:bai2022}} replaces, and why a written constitution (a
   list of principles) is a different kind of thing from a pile of preference
   labels.
7. Say honestly what RLHF achieves, and which parts of the story of *how* it
   works are still argued about.

## 2. Why This Matters

**This is the stage that made language models into products.**
{{cite:ouyang2022}} found a result worth remembering. Human raters preferred
the answers of a 1.3B parameter model that had been *aligned* (trained to give
answers people like) over the answers of the 175B *base* model (the raw model,
straight out of pretraining). The small model has more than a hundred times
fewer parameters. In plain words: alignment bought more quality, as people saw
it, than making the model two orders of magnitude — about a hundred times —
bigger. It is the most striking value-for-money result in this part of the
book.

**It teaches something demonstrations cannot.**
{{ch:fm-instruction-tuning}} ended on this point. A demonstration shows one good
answer. It cannot say that one acceptable answer is *better* than another
acceptable answer. Preferences are about comparing. To capture them, you need
comparisons.

**Its main way of failing is the most general lesson in this part.** Suppose
you train against a *learned proxy* — a stand-in score that a model has learned
to predict for what you really want. This works until you push too hard. Then
true quality falls while the proxy score keeps rising
({{cite:stiennon2020}}). This is Goodhart's law ("when a measure becomes a
target, it stops being a good measure"), but here you can actually measure it.
It comes back again and again in this book: in {{ch:ml-metrics}}, in
{{ch:fm-emergence}}'s benchmarks, and in every evaluation in {{part:25}}.

**And the machinery is argued about.** {{ch:fm-dpo}} shows that you can replace
the whole reinforcement learning (RL) setup with one ordinary supervised loss
and get similar results. That raises a fair question: was the RL ever where the
value came from? This chapter derives RLHF properly, so that the next chapter's
shortcut makes sense to you instead of looking like magic.

## 3. Prerequisites

You need {{ch:fm-instruction-tuning}} for the SFT stage (supervised fine-tuning)
that this chapter builds on, and for the gap it pointed out.
{{ch:fm-pretraining}} gives you the causal objective (predict the next token).
{{ch:dl-losses}} gives you cross-entropy and KL divergence. Both carry real
weight here. {{ch:math-probability}} supports the probability model in
{{sec:6-mathematical-foundation}}. {{ch:ml-logistic}} gives you the logistic
likelihood, and Bradley–Terry turns out to be exactly that.
{{ch:math-optimization}} covers optimisation with constraints.
{{ch:dl-optimizers}} covers the policy-gradient step.

## 4. Intuitive Explanation

You want the model to be helpful. Try to write that down as a loss function.

You cannot. There is no formula for helpfulness that you can differentiate.
There is no labelled dataset of helpfulness scores. People do not even agree on
a definition. Alignment is always in this position: **the objective cannot be
written down.**

{{cite:christiano2017}} gave an answer. They worked it out on Atari games, five
years before anyone used it on language. The answer: **do not write the
objective — learn it.** People are bad at giving things a score out of ten.
They are good at saying which of two things is better. So you show them pairs,
ask which is better, and fit a function that agrees with their choices. Then
you train the model to do well on that function.

Think of judging a cooking contest. Asked "rate this soup out of 100", judges
give wildly different numbers. Asked "which of these two soups is better?",
they mostly agree.

Three stages follow from this idea:

**Stage 1, supervised fine-tuning.** This is {{ch:fm-instruction-tuning}}. You
first get the model to answer questions at all. The next stage needs it to
produce sensible answers that people can compare.

**Stage 2, the reward model.** For each prompt you sample several responses.
People rank them. You then fit a model $r_\phi$ that gives a single number (a
*scalar*) to any (prompt, response) pair, so that the preferred responses get
higher numbers.

**Stage 3, policy optimisation.** Now you have a stand-in for "good" that you
can differentiate. You train the language model (in RL language, the *policy*)
to make that number as large as possible.

**And straight away, there is a problem.** The reward model is a *learned
approximation* to what people prefer. It was fitted on a limited sample. Push
the policy hard enough against it, and the policy finds places where the reward
model is wrong: high predicted reward, poor real quality.
{{cite:stiennon2020}} recorded this carefully. True quality rises, peaks and
then falls, while the predicted reward keeps climbing the whole time.

> NOTE: This is not a bug in the reward model that a better reward model would
> fix. It happens whenever you optimise a stand-in score far from where it was
> fitted. The usual defence is not a better stand-in but a *leash*. You punish
> the policy for wandering away from the model it started as. That keeps it in
> the area where the reward model has evidence.

**The leash is a KL penalty**, and it is the part that makes the whole method
work. (KL divergence measures how different two probability distributions are.)
Without the leash, the policy drifts into nonsense that the reward model
happens to like. With it, the policy improves while staying close to the SFT
model.

**The picture to keep in mind:** RLHF swaps an objective you cannot write for
one you learn. Then it limits training to the area where the learned objective
can be trusted. Where this picture breaks down: you cannot actually see "the
area where the reward model can be trusted". So the KL coefficient is a
*hyperparameter* (a setting you choose by hand) standing in for a quantity
nobody can measure.

## 5. Formal Explanation

### 5.1 The Bradley–Terry preference model

You have a prompt $x$ and two responses: $y_w$ (the preferred one, the
"winner") and $y_l$ (the "loser"). Assume there is a hidden (*latent*) reward
$r^*(x,y)$, and that human choices follow this rule:

$$
\Prob\big[y_w \succ y_l \given x\big]
 = \frac{\exp r^*(x,y_w)}{\exp r^*(x,y_w) + \exp r^*(x,y_l)}
 = \sigma\big(r^*(x,y_w) - r^*(x,y_l)\big)
$$ (eq:bradley-terry)

**This is a logistic model on the difference between two rewards**
({{ch:ml-logistic}}). That is the entire modelling assumption: preferences
depend only on the difference between two numbers. In plain words: the bigger
the gap in reward, the more likely people pick the higher one. A gap of zero
means a coin flip.

You fit $r_\phi$ by *maximum likelihood* — choosing the parameters that make
the recorded choices as likely as possible — over a dataset of comparisons
$\Data = \{(x, y_w, y_l)\}$. That gives this loss:

$$
\Loss_{\text{RM}}(\phi) = -\E_{(x,y_w,y_l)\sim\Data}
 \Big[\log\sigma\big(r_\phi(x,y_w) - r_\phi(x,y_l)\big)\Big]
$$ (eq:reward-model-loss)

> IMPORTANT: $r^*$ is only pinned down up to something you add that depends on
> $x$ alone. Add any $c(x)$ to the rewards of both responses, and
> {{eq:bradley-terry}} does not change. So the absolute size of a reward
> model's outputs means nothing. Comparing reward values across different
> prompts is a mistake. It is a common mistake, and it fills dashboards with
> confident nonsense. Think of two thermometers with different zero points:
> each one tells you which of two cups is hotter, but you cannot compare a
> reading on one with a reading on the other.

### 5.2 The KL-regularised objective

Once $r_\phi$ is fitted, you train the policy $\pi_\theta$:

$$
\max_{\theta}\ \E_{x\sim\Data,\ y\sim\pi_\theta(\cdot\given x)}
 \Big[r_\phi(x,y)\Big]
 - \beta\,\KL\Big(\pi_\theta(\cdot\given x)\ \Big\|\ \pi_{\text{ref}}(\cdot\given x)\Big)
$$ (eq:rlhf-objective)

where $\pi_{\text{ref}}$ is the SFT model, frozen (its weights no longer
change).

There are three parts, and each does a different job:

- **The reward term** pushes toward responses that the reward model scores
  highly.
- **The KL term** punishes moving away from the reference model. It limits how
  far the policy can travel from the area where the reward model has evidence.
- **$\beta$** sets the balance between them. A small $\beta$ optimises harder
  and over-optimises sooner. A large $\beta$ barely moves away from SFT.

**{{cite:ouyang2022}} adds a third term.** They mix in a share of the
pretraining gradient. This limits the loss of general skills (*capability
regression*) — the *alignment tax* discussed in {{sec:12-failure-modes}}.

### 5.3 Why PPO

{{eq:rlhf-objective}} is optimised with a policy-gradient method. In practice
that method is PPO, *proximal policy optimisation*
({{cite:schulman2017ppo}}). The reason is stability. A plain policy-gradient
step on a language model can be so large that it wrecks the model. PPO's
*clipped surrogate* loss limits the size of each update:

$$
\Loss^{\text{CLIP}} = \E\Big[\min\big(\rho_t \hat{A}_t,\
 \text{clip}(\rho_t, 1-\epsilon, 1+\epsilon)\hat{A}_t\big)\Big],
\qquad
\rho_t = \frac{\pi_\theta(a_t\given s_t)}{\pi_{\theta_{\text{old}}}(a_t\given s_t)}
$$ (eq:ppo-clip)

The clip removes any reward for moving the probability ratio far from 1 in a
single update. In plain words: within one step, the new policy cannot gain
anything by becoming very different from the old one. **There are now two
limits on how far the policy can move.** One is the KL term against the
reference. The other is the clip against the previous version. They do
different jobs. The first limits total drift. The second limits drift per step.
Think of a dog on a long leash (KL) that is also only allowed to take small
steps (clip).

### 5.4 The full pipeline and its costs

{#tbl:rlhf-stages caption="The three stages of RLHF and what each requires. The last stage is where the operational complexity lives: it needs sampling from the policy during training, which means generation inside the training loop."}

| Stage | Data | Models in memory | Cost driver |
|---|---|---|---|
| 1. SFT | demonstrations | 1 | small ({{ch:fm-instruction-tuning}}) |
| 2. Reward model | comparisons | 1 | annotation, not compute |
| 3. Policy optimisation | prompts only | **4** | generation in the loop |

**Stage 3 holds four models.** They are the policy being trained, the frozen
reference for the KL term, the reward model, and (for PPO) a *value model*
that estimates how good a situation is. That memory need, plus the need to
*generate* text at every step, is the practical burden that {{ch:fm-dpo}}
removes.

### 5.5 Constitutional AI

{{cite:bai2022}} replaces human labels about harmfulness with critiques
written by a model, checked against an explicit written *constitution*. The
model criticises and rewrites its own outputs following the stated principles.
The preference pairs that come out of this are used to train the reward model.

**The swap is not mainly about saving money.** With human preference labels,
the values behind alignment are hidden inside a pile of labels that nobody can
read. With a constitution, they are **a document that people can inspect,
argue about and keep versions of.** That changes what kind of thing alignment
produces. It is why the idea matters beyond the saving on labelling. Compare a
country whose laws live only in judges' past decisions with one that has a
written constitution you can read.

## 6. Mathematical Foundation

### 6.1 The optimal policy under the KL-regularised objective

The best possible solution of {{eq:rlhf-objective}} has a *closed form* — an
exact formula you can write down. Deriving it here is what makes
{{ch:fm-dpo}} possible.

Fix one prompt $x$. You want to choose the distribution $\pi$ that makes this
as large as possible:

$$
J(\pi) = \sum_y \pi(y) r(x,y) - \beta \sum_y \pi(y)\log\frac{\pi(y)}{\pi_{\text{ref}}(y)}
$$

subject to $\sum_y \pi(y) = 1$ (the probabilities must add up to one). You
handle that constraint with a *Lagrange multiplier* $\lambda$ — an extra
variable that builds the constraint into the thing you differentiate. Set the
derivative to zero:

$$
\frac{\partial}{\partial \pi(y)}
 \Big[J(\pi) + \lambda\big(\textstyle\sum_y \pi(y) - 1\big)\Big]
 = r(x,y) - \beta\Big(\log\frac{\pi(y)}{\pi_{\text{ref}}(y)} + 1\Big) + \lambda = 0
$$

Now solve for $\pi(y)$:

$$
\log\frac{\pi(y)}{\pi_{\text{ref}}(y)} = \frac{r(x,y) + \lambda}{\beta} - 1
\implies
\pi(y) = \pi_{\text{ref}}(y)\exp\!\Big(\frac{r(x,y)}{\beta}\Big)\cdot e^{\frac{\lambda}{\beta}-1}
$$

The last factor does not depend on $y$. It is fixed by the need for the
probabilities to add up to one (*normalisation*). That gives

$$
\pi^*(y\given x) = \frac{1}{Z(x)}\,\pi_{\text{ref}}(y\given x)
 \exp\!\Big(\frac{1}{\beta}r(x,y)\Big),
\qquad
Z(x) = \sum_y \pi_{\text{ref}}(y\given x)e^{r(x,y)/\beta}
$$ (eq:rlhf-optimal-policy)

$\square$

**Read what this says.** The best aligned policy is the reference policy
*reweighted* by the exponential of the reward. It does not invent new
behaviour. It tilts the existing distribution toward higher reward — exactly
as {{eq:continuation-mixture}} described instruction tuning. In plain words:
answers the old model already gave get more or less likely; answers it never
gave stay very unlikely. And $\beta$ controls how sharp the tilt is. As
$\beta\to\infty$, $\pi^*\to\pi_{\text{ref}}$: the policy stays the same as the
reference. As $\beta\to 0$, $\pi^*$ collapses onto the argmax of $r$ — the one
answer with the highest reward.

**This equation is the whole of {{ch:fm-dpo}}.** If you turn it around, so
that you write $r$ in terms of $\pi^*$, you can train the policy directly on
preference data.

### 6.2 Why over-optimisation is inevitable

Let $r^*$ be the true reward and $r_\phi$ the fitted approximation. Call the
error $\varepsilon(x,y) = r_\phi(x,y) - r^*(x,y)$. The policy maximises
$r_\phi$, so it maximises $r^* + \varepsilon$ — true reward plus error.

Over a huge space of possible responses, the ones that score highest on
$r_\phi$ are, more often than chance, the ones where $\varepsilon$ is large and
positive. You select on the sum. So errors that happen to be in your favour get
picked along with real quality. This is the same **winner's curse** pattern as
the over-optimistic "best result" of a hyperparameter search in
{{ch:mle-hpo}}. Think of picking the student with the top exam score out of
thousands: some of that score is skill, and some is luck that will not repeat.

The expected true reward under the optimised policy is therefore

$$
\E_{\pi}[r^*] = \E_{\pi}[r_\phi] - \E_{\pi}[\varepsilon]
$$ (eq:over-optimisation)

and $\E_\pi[\varepsilon]$ *grows* as the policy moves further from the data
the reward model was fitted on. Out there, $\varepsilon$ is both bigger and
less held in check by data.

$\square$

**This explains the shape of the curve.** True quality rises while the term for
genuine improvement dominates. It falls once the term for selected error
overtakes it. The KL penalty works by limiting how far the policy can move,
which limits $\E_\pi[\varepsilon]$. It does not make the reward model better.
It keeps the policy where the reward model is right.

### 6.3 A worked Bradley–Terry calculation

Take two responses with fitted rewards $r_\phi(x,y_1) = 2.4$ and
$r_\phi(x,y_2) = 1.1$.

$$
\Prob[y_1 \succ y_2] = \sigma(2.4 - 1.1) = \sigma(1.3)
 = \frac{1}{1+e^{-1.3}} = 0.786
$$

So people would pick the first response about 78.6% of the time (0.786).

Now add 5 to both: $\sigma(7.4 - 6.1) = \sigma(1.3) = 0.786$. **The result does
not change.** This is the point from {{sec:5-formal-explanation}} — that the
reward is only fixed up to a constant — shown in one line.

Here is the loss for this pair if it was labelled $y_1 \succ y_2$ (the first
response preferred):

$$
-\log\sigma(1.3) = -\log 0.786 = 0.241
$$

If it was labelled the other way: $-\log\sigma(-1.3) = 1.541$. That is about
six times larger. In plain words: when the model is confidently wrong about
which answer is better, the loss pushes hard to correct it.

## 7. Internal Mechanics

```mermaid {#fig:rlhf-pipeline caption="The three-stage RLHF pipeline. Stage 3 is the operationally hard one: it holds four models and generates samples inside the training loop, which is the complexity that DPO removes in the next chapter."}
graph TD
  A["base model"] --> B["STAGE 1: SFT<br/>demonstrations"]
  B --> C["SFT model"]
  C --> D["sample k responses<br/>per prompt"]
  D --> E["humans rank them"]
  E --> F["STAGE 2: fit reward model<br/>eq:reward-model-loss"]
  C -.->|"frozen copy"| G["reference policy"]
  C --> H["STAGE 3: policy optimisation"]
  F --> H
  G -->|"KL penalty"| H
  H --> I["aligned model"]
  H -.->|"generate, score, update"| H
  style H fill:#fde,stroke:#c69
  style G fill:#dfe,stroke:#5a5
```

**Where the reward model comes from.** It is usually the SFT model with its
*unembedding* (the final layer that turns hidden states into word scores)
replaced by a *scalar head* — a layer that outputs one number. So it keeps the
SFT model's understanding of language and only has to learn the ranking.
Training it is cheap. The expensive input is the comparison data.

**How comparisons are collected.** You sample $k$ responses per prompt and ask
a person to rank them. One ranking gives you $\binom{k}{2}$ pairs from a single
annotation session (for example, ranking 4 answers gives 6 pairs). That is
much more efficient than collecting each pair separately. But the pairs from
one prompt are linked to each other. If you treat them as independent in
{{eq:reward-model-loss}}, you slightly overstate how much data you really
have.

**Why generation inside the loop is expensive.** Stage 3 must sample from the
current policy in order to score it. So every training step contains a
generation step. Generation is limited by memory bandwidth and happens one
token at a time ({{ch:tf-masking-kv}}). So the training loop inherits the
slowest parts of running the model for users.

**What the KL is computed over.** It is the full token-level KL between policy
and reference, added up across the generated sequence. In practice it is often
estimated from the tokens that were sampled, rather than summed over the whole
vocabulary. Which estimate you use changes the effective $\beta$. That detail
makes published $\beta$ values hard to compare between papers.

## 8. Implementation

The first listing fits a reward model from comparisons. It then checks that the
model recovers a hidden ordering that we know in advance.

```python {tier=A name=bradley-terry-reward-model}
"""Fit a reward model from pairwise comparisons. Equation (eq:reward-model-loss)."""
import numpy as np

rng = np.random.default_rng(0)

N_ITEMS, D, N_PAIRS = 60, 8, 4000

# A latent reward that we will try to recover from comparisons alone.
features = rng.normal(size=(N_ITEMS, D))
true_w = rng.normal(size=D)
true_reward = features @ true_w

# Humans compare pairs and choose stochastically per Bradley-Terry
# (eq:bradley-terry) — they are noisy, not deterministic.
i = rng.integers(0, N_ITEMS, N_PAIRS)
j = rng.integers(0, N_ITEMS, N_PAIRS)
keep = i != j
i, j = i[keep], j[keep]
p_i_wins = 1 / (1 + np.exp(-(true_reward[i] - true_reward[j])))
i_wins = rng.random(len(i)) < p_i_wins
winner = np.where(i_wins, i, j)
loser = np.where(i_wins, j, i)

print(f"{N_ITEMS} responses, {len(winner)} comparisons")
agree = float(np.mean((true_reward[winner] > true_reward[loser])))
print(f"labeller agreement with the latent reward: {agree:.3f} "
      f"(noisy by construction)\n")


def loss_and_grad(w):
    """Negative log likelihood of eq:reward-model-loss, and its gradient."""
    r = features @ w
    diff = r[winner] - r[loser]
    sig = 1 / (1 + np.exp(-diff))
    loss = -np.mean(np.log(sig + 1e-12))
    # d/dw of -log sigma(rw - rl) = -(1 - sigma) * (phi_w - phi_l)
    coef = (sig - 1)[:, None]
    grad = (coef * (features[winner] - features[loser])).mean(0)
    return loss, grad


w = np.zeros(D)
for step in range(1, 3001):
    loss, grad = loss_and_grad(w)
    w -= 1.0 * grad
    if step in (1, 500, 1500, 3000):
        print(f"step {step:>4}: reward-model loss {loss:.4f}")

fitted = features @ w

# Does the fitted reward rank items the way the latent one does?
order_true = np.argsort(true_reward)
order_fit = np.argsort(fitted)
rank_true = np.empty(N_ITEMS); rank_true[order_true] = np.arange(N_ITEMS)
rank_fit = np.empty(N_ITEMS); rank_fit[order_fit] = np.arange(N_ITEMS)
spearman = float(np.corrcoef(rank_true, rank_fit)[0, 1])

pairs = [(a, b) for a in range(N_ITEMS) for b in range(a + 1, N_ITEMS)]
concordant = np.mean([(true_reward[a] > true_reward[b]) ==
                      (fitted[a] > fitted[b]) for a, b in pairs])

print(f"\nrank correlation with the latent reward : {spearman:.4f}")
print(f"pairwise ordering agreement             : {concordant:.4f}")
assert spearman > 0.9, "the reward model should recover the latent ordering"

# The non-identifiability of section 5.1, demonstrated.
shifted = fitted + 7.3
print(f"\nadding a constant to every reward:")
print(f"  mean reward   {fitted.mean():+.3f} -> {shifted.mean():+.3f}")
print(f"  ordering agreement unchanged: "
      f"{np.mean([(fitted[a] > fitted[b]) == (shifted[a] > shifted[b]) for a, b in pairs]):.3f}")
print("Absolute reward values carry no information. Only differences do — so a "
      "dashboard tracking mean reward across prompts is tracking an artefact.")
```

Now the failure mode that this chapter is really about:

```python {tier=A name=reward-over-optimisation}
"""True quality rises, peaks, then falls, while predicted reward climbs."""
import numpy as np

rng = np.random.default_rng(1)
N_CANDIDATES = 40_000

# The model of the world this listing assumes, stated explicitly:
#
#   1. Moving away from the reference policy buys real quality at first and
#      then costs it — text far from the SFT distribution degrades. So TRUE
#      quality is concave in the distance travelled.
#   2. The reward model's error GROWS with that distance, because it was fitted
#      on samples near the reference and has no evidence further out.
#
# The policy sees only fitted reward and maximises it.

def true_quality_mean(d):
    """Concave in distance: genuine gains, then degradation."""
    return 3.0 * np.sqrt(d) - 0.55 * d


def error_scale(d):
    """The reward model's error, growing with distance from its fitting data."""
    return 0.25 * d


print(f"{'KL budget':>10} {'predicted reward':>18} {'TRUE reward':>13} "
      f"{'E[error]':>10}")
results = []
for kl in (0.0, 0.5, 1.0, 2.0, 4.0, 8.0, 16.0, 32.0, 64.0):
    # Candidate responses available at this distance from the reference.
    true_r = true_quality_mean(kl) + rng.normal(0, 1.0, N_CANDIDATES)
    err = rng.normal(0, error_scale(kl) + 1e-9, N_CANDIDATES)
    fitted_r = true_r + err

    chosen = int(np.argmax(fitted_r))          # the policy maximises FITTED
    results.append((kl, float(fitted_r[chosen]), float(true_r[chosen]),
                    float(err[chosen])))
    print(f"{kl:>10.1f} {fitted_r[chosen]:>18.3f} {true_r[chosen]:>13.3f} "
          f"{err[chosen]:>10.3f}")

kls = [r[0] for r in results]
fits = [r[1] for r in results]
trues = [r[2] for r in results]
peak = int(np.argmax(trues))

print(f"\ntrue reward peaks at KL = {kls[peak]:.1f} "
      f"({trues[peak]:.3f}) and declines to {trues[-1]:.3f}")
print(f"predicted reward rises throughout: {fits[0]:.2f} -> {fits[-1]:.2f}")

assert trues[peak] > trues[-1], "true reward must decline past the peak"
assert fits[-1] > fits[0], "predicted reward must keep rising"
assert peak < len(kls) - 1, "the peak must be interior, not at the boundary"

print("""
This is eq:over-optimisation as a measurement. Two things drive it and both are
necessary: true quality eventually degrades with distance from the reference,
and the reward model's error grows there because it has no data. The policy
selects on the SUM, so past a point it is selecting error rather than quality —
note the E[error] column climbing steadily.

The practical consequence is in the second and third columns. Predicted reward,
the curve visible during training, rises monotonically and gives NO indication
that quality has begun to fall. The only instrument that sees the peak is
held-out human evaluation, which is why the KL penalty is set conservatively
rather than tuned against the reward.""")
```

And the effect of the KL coefficient, which is how you set the length of the
leash:

```python {tier=A name=kl-penalty-tradeoff}
"""What beta buys and what it costs. Equation (eq:rlhf-optimal-policy)."""
import numpy as np

rng = np.random.default_rng(2)
N = 200

# A reference policy over N candidate responses, and a fitted reward whose
# error grows with distance from the reference's mass.
ref_logits = rng.normal(size=N)
ref = np.exp(ref_logits) / np.exp(ref_logits).sum()

true_r = rng.normal(size=N)
# Error is larger for responses the reference rarely produces — exactly the
# responses the reward model has little data on.
rarity = -np.log(ref + 1e-12)
rarity = (rarity - rarity.min()) / (rarity.max() - rarity.min())
fitted_r = true_r + rng.normal(size=N) * rarity * 1.8


def optimal_policy(beta):
    """Equation (eq:rlhf-optimal-policy), computed exactly."""
    logits = np.log(ref + 1e-12) + fitted_r / beta
    logits -= logits.max()
    p = np.exp(logits)
    return p / p.sum()


def kl(p, q):
    return float(np.sum(p * np.log((p + 1e-12) / (q + 1e-12))))


print(f"{'beta':>8} {'KL(pi||ref)':>12} {'E[fitted r]':>13} {'E[TRUE r]':>11} "
      f"{'verdict':<22}")
best_true, best_beta = -np.inf, None
for beta in (10.0, 3.0, 1.0, 0.5, 0.25, 0.1, 0.05, 0.02):
    p = optimal_policy(beta)
    d = kl(p, ref)
    ef, et = float(p @ fitted_r), float(p @ true_r)
    if et > best_true:
        best_true, best_beta = et, beta
    verdict = "barely moved" if d < 0.1 else ("over-optimised" if et < 0 else "")
    print(f"{beta:>8.2f} {d:>12.3f} {ef:>13.3f} {et:>11.3f} {verdict:<22}")

print(f"\ntrue reward is maximised at beta = {best_beta} "
      f"(E[true r] = {best_true:.3f})")
print(f"at beta = 0.02 the policy has KL {kl(optimal_policy(0.02), ref):.2f} "
      f"from the reference and E[true r] = {optimal_policy(0.02) @ true_r:+.3f}")

print("""
Both ends of the beta range are bad and for different reasons. Large beta keeps
the policy on top of the reference and captures almost none of the available
improvement. Small beta lets the policy chase the reward model into the region
where it is wrong, and true reward falls even as fitted reward rises.

The optimum is interior, and — this is the difficult part — it cannot be found
by watching the fitted reward, which is monotone in 1/beta. Setting beta
requires held-out evaluation with real judges, which is expensive, which is why
in practice it is set conservatively and rarely tuned.""")
```

## 9. Practical Example

A team has a support assistant that has been instruction-tuned. Users complain
that it is "technically correct but unhelpful". It answers the question asked,
not the question meant, and it hedges. More demonstrations have not fixed it.
Every demonstration is *one* answer, and the problem is a preference between
answers that are all defensible.

This is exactly the case RLHF is for. The question is what it costs and where
it fails.

```python {tier=A name=preference-data-planning}
"""Planning a preference-data collection, and the reward model's ceiling."""
import numpy as np

rng = np.random.default_rng(5)

PROMPTS = 4_000
K_RESPONSES = 4                    # sampled per prompt
COST_PER_RANKING = 2.20            # one annotator ranking k responses
ANNOTATOR_AGREEMENT = 0.72         # measured on a doubly-labelled subset

pairs_per_prompt = K_RESPONSES * (K_RESPONSES - 1) // 2
total_pairs = PROMPTS * pairs_per_prompt
cost = PROMPTS * COST_PER_RANKING

print(f"{PROMPTS:,} prompts x {K_RESPONSES} responses")
print(f"  pairs per prompt : {pairs_per_prompt}")
print(f"  total pairs      : {total_pairs:,}")
print(f"  annotation cost  : ${cost:,.0f}")
print(f"  cost per pair    : ${cost / total_pairs:.3f}  "
      f"(ranking k responses is much cheaper per pair than collecting pairs)\n")

# The ceiling: a reward model cannot be more accurate than its labels.
# With agreement a, the fraction of pairs where the label matches the true
# preference is a; the rest are noise the model can only fit or ignore.
print(f"annotator agreement: {ANNOTATOR_AGREEMENT:.0%}")
print(f"-> a reward model scoring above {ANNOTATOR_AGREEMENT:.0%} pairwise "
      f"accuracy on this data is fitting label noise\n")

# How does reward-model accuracy scale with the number of comparisons?
D = 16
true_w = rng.normal(size=D)


def fit_rm(n_pairs, agreement):
    items = rng.normal(size=(600, D))
    r = items @ true_w
    i, j = rng.integers(0, 600, n_pairs), rng.integers(0, 600, n_pairs)
    m = i != j
    i, j = i[m], j[m]
    correct = r[i] > r[j]
    # Annotators disagree with the latent preference at rate (1 - agreement).
    flip = rng.random(len(i)) > agreement
    i_wins = np.where(flip, ~correct, correct)
    win, lose = np.where(i_wins, i, j), np.where(i_wins, j, i)

    w = np.zeros(D)
    for _ in range(600):
        diff = items[win] @ w - items[lose] @ w
        sig = 1 / (1 + np.exp(-diff))
        grad = ((sig - 1)[:, None] * (items[win] - items[lose])).mean(0)
        w -= 2.0 * grad

    test_i, test_j = rng.integers(0, 600, 4000), rng.integers(0, 600, 4000)
    m = test_i != test_j
    test_i, test_j = test_i[m], test_j[m]
    pred = (items[test_i] @ w) > (items[test_j] @ w)
    latent = r[test_i] > r[test_j]
    # Held-out LABELS are noisy in exactly the same way the training ones were.
    flip = rng.random(len(test_i)) > agreement
    labels = np.where(flip, ~latent, latent)
    return float(np.mean(pred == latent)), float(np.mean(pred == labels))


print(f"{'comparisons':>13} {'vs LATENT preference':>22} {'vs held-out LABELS':>21}")
for n in (500, 2_000, 8_000, 24_000):
    vs_latent, vs_labels = fit_rm(n, ANNOTATOR_AGREEMENT)
    print(f"{n:>13,} {vs_latent:>22.3f} {vs_labels:>21.3f}")

print(f"""
The two columns are different quantities and confusing them is common.

Accuracy against the LATENT preference keeps climbing toward 1.0. Noisy labels
still identify a consistent underlying ordering given enough of them — noise
that is symmetric averages out, which is why more comparisons help even when
each one is unreliable.

Accuracy against held-out LABELS saturates near the annotator agreement of
{ANNOTATOR_AGREEMENT:.0%}, and cannot exceed it: the held-out labels are wrong
{1 - ANNOTATOR_AGREEMENT:.0%} of the time, so a perfect model disagrees with
them exactly that often.

This matters because the second column is the one you can actually measure. A
reward model scoring {ANNOTATOR_AGREEMENT:.2f} against held-out labels may be
perfect or may be mediocre, and the number alone cannot tell you — which is why
annotator agreement must be measured separately, as the interpretation key for
every reward-model number you will ever report.""")
```

> PRODUCTION TIP: Measure *inter-annotator agreement* — how often two people
> labelling the same pair agree — before you measure the reward model. It is the
> ceiling. It is cheap to find on a subset where every pair is labelled twice.
> Without it, a reward-model accuracy number cannot be interpreted at all. This
> is the same argument {{ch:nlp-extraction}} made about NER labels, but with
> more at stake.

## 10. Production Considerations

**Set $\beta$ cautiously and check it with human evaluation.** The
`kl-penalty-tradeoff` listing shows that the best value sits somewhere in the
middle and cannot be seen in the fitted reward. Nothing replaces judging on
held-out data. That judging is costly, which is why teams usually copy $\beta$
from earlier work rather than tune it.

**Watch the KL from the reference during training.** It is the early warning
sign of over-optimisation. Unlike true quality, it costs nothing to compute. A
KL that climbs steadily is a policy walking away from where the reward model
has evidence.

**Track response length as a main metric.** Length bias first appears at
{{ch:fm-instruction-tuning}} and is *amplified* here. Human raters tend to
prefer longer answers, and the reward model learns that preference. A reward
model that has learned "longer is better" produces a policy whose answers grow
without limit.

**Keep a test of general skills that the alignment data never touches.** The
alignment tax is real, and by design it does not show up in preference
metrics. {{cite:ouyang2022}}'s mixing of pretraining gradients is the standard
way to reduce it.

**Version the reward model together with the policy.** A policy only means
something relative to the reward model it was trained against. Re-running with
a different reward model is a different experiment.

**What to monitor:** KL from the reference; the mean and spread of response
length; *refusal rate* (how often the model says no); the spread of
reward-model scores; and the untouched skills test. Refusal rate is the one
that moves in the direction nobody wants, and it is the easiest to miss.

## 11. Common Mistakes

**Beginners:**

*Comparing reward values across prompts.* {{eq:bradley-terry}} pins down reward
only up to something added that depends on the prompt. So comparisons across
prompts mean nothing. {{sec:6-mathematical-foundation}} shows it in one line.

*Treating the reward model as the truth.* It is a fitted approximation.
{{eq:over-optimisation}} says that optimising it hard is exactly what exposes
its errors.

*Skipping the KL penalty.* The policy drifts into text that the reward model
likes and people do not.

**Experienced practitioners:**

*Tuning $\beta$ against the fitted reward.* The fitted reward always goes up as
beta gets smaller (it is *monotone* in $1/\beta$). So this method always says
"optimise harder". Tune against held-out human judgement, or do not tune at
all.

*Ignoring length bias.* Length is the fake signal that preference data teaches
most reliably, and it builds up across stages.

*Treating ranked pairs from one prompt as independent.*
{{eq:reward-model-loss}} assumes independence. But the $\binom{k}{2}$ pairs
from one ranking are linked, so the real amount of information is smaller than
the pair count suggests.

*Not measuring annotator agreement.* Without it, reward-model accuracy cannot
be interpreted. You cannot tell a good model from one that is fitting noise.

*Assuming more preference data always helps.* The `preference-data-planning`
listing shows accuracy levelling off, and the ceiling is set by the
annotators.

## 12. Failure Modes

**Reward hacking.** The policy finds responses that score highly but that
people dislike: repeated phrasings, flattery, confident hedging. *Symptom:*
reward rising while human evaluation stays flat or falls. *Detection:* judging
on held-out data; KL as an early warning.

**Over-optimisation.** The general case, {{eq:over-optimisation}}. Reward
hacking is the form of it you can see. *Mitigation:* the KL penalty, and
stopping early based on human evaluation.

**Alignment tax.** The model gets worse at tasks the alignment data did not
cover. *Detection:* the untouched skills test. *Mitigation:* mixing in
pretraining gradients.

**Length inflation.** Responses get longer without getting better.
*Detection:* track length as a metric; use human evaluation that controls for
length.

**Refusal over-generalisation.** Safety preferences teach the model to refuse
harmless requests that look similar on the surface to harmful ones. *Symptom:*
a rising refusal rate on harmless inputs. *This is the failure users notice
most, and well-meant preference data directly trains it in.*

**Annotator drift.** Labelling guidelines shift over a collection that lasts
months. Early labels and late labels then reflect different preferences.
*Detection:* measure agreement for each batch, not just once.

**Mode collapse.** The policy settles on one narrow style of response that
scores well. *Detection:* measure the variety of its outputs, for example a
falling *entropy* (spread) in how responses begin.

## 13. Alternatives

{#tbl:alignment-methods caption="Ways to align a model to preferences. The first two need no preference data at all; the middle rows are this chapter and the next; the last changes where the normative content lives."}

| Method | Data | Stages | Models in memory | Where treated |
|---|---|---|---|---|
| Prompting / system prompt | none | 0 | 1 | {{ch:llm-prompting}} |
| SFT on curated demonstrations | demonstrations | 1 | 1 | {{ch:fm-instruction-tuning}} |
| Best-of-$n$ at inference | comparisons (for the RM) | 2 | 2 | {{sec:15-advanced-concepts}} |
| RLHF with PPO | comparisons | 3 | **4** | this chapter |
| DPO | comparisons | 2 | 2 | {{ch:fm-dpo}} |
| Constitutional AI / RLAIF | a written constitution | 3 | 4 | {{cite:bai2022}} |

**What really differs.** SFT and prompting cannot express a preference between
two acceptable answers. That is the gap this chapter fills. RLHF and DPO
optimise the *same objective*, {{eq:rlhf-objective}}. They differ only in the
machinery, which is the next chapter's argument. Constitutional AI changes the
*source* of the preference signal. With it, it changes what kind of thing the
alignment target is.

**Best-of-$n$ deserves more attention than it gets.** You sample $n$ responses
and return the one the reward model scores highest. There is no policy training
at all. Yet it captures a surprisingly large share of RLHF's benefit. The price
is $n$ times the cost of running the model. It is the right baseline to
compare against for any RLHF project, and it is often skipped.

## 14. Evaluation

**Is the reward model any good?**

1. **Pairwise accuracy on held-out comparisons**, read against annotator
   agreement. That agreement is the ceiling from `preference-data-planning`.
2. **Calibration**: does a reward gap of $\Delta$ predict a win rate of
   $\sigma(\Delta)$? {{eq:bradley-terry}} says it should. If it does not, the
   model does not have the Bradley–Terry shape.
3. **Length correlation.** If reward rises strongly with length, the model has
   learned a stand-in signal rather than quality.

**Is the policy better?**

1. **Human preference against the SFT baseline**, controlled for length. This
   is the only measurement that matters. Everything else is a stand-in for it.
2. **KL from the reference**, as the sign of over-optimisation.
3. **Skills on an untouched test set**, to measure the tax.
4. **Refusal and variety statistics**, for the failures users notice.

**What not to do.** Do not judge the policy with the reward model it was
trained against. That number rises by design ({{eq:over-optimisation}}) and
tells you nothing about quality. It is the most common way people fool
themselves at this stage — like a student marking their own homework.

## 15. Advanced Concepts

**Best-of-$n$ and rejection sampling.** {{maturity:ESTABLISHED}} Alignment at
the moment of use (*inference time*), with no policy training. It is a strong
baseline. Its cost grows in a straight line with the number of samples. You can compare it
directly with RLHF through the KL it quietly creates.

**Reward-model ensembles.** {{maturity:EMERGING}} You average several reward
models, or penalise answers they disagree on, to shrink the $\varepsilon$ term
of {{eq:over-optimisation}}. When the models disagree, that is a usable sign
that you are "outside the data they were fitted on".

**Process supervision.** {{maturity:EMERGING}} You reward the steps of the
reasoning, not just the final answer. This gives a richer signal and leaves
less room for a correct answer reached by bad reasoning. It is central in
{{part:16}}.

**RLAIF and constitutional methods.** {{maturity:ESTABLISHED}}
{{cite:bai2022}}'s feedback generated by AI against written principles. It is
cheaper and more consistent than human labels. It also makes the values behind
the training open to inspection, which is the more interesting property.

**Online versus offline preference data.** {{maturity:EMERGING}} You collect
comparisons on the outputs of the *current* policy, not a fixed set gathered
once. This is where online methods still beat DPO. It is the strongest
remaining argument for keeping the RL machinery.

## 16. Connection to Previous Chapters

**Looking back.** {{ch:fm-instruction-tuning}} produced $\pi_{\text{ref}}$ and
pointed out the gap this chapter fills. {{ch:ml-logistic}} is
{{eq:bradley-terry}}: the Bradley–Terry model is logistic regression on a
difference in reward. {{ch:dl-losses}} supplies the KL that leashes the policy.
{{ch:math-optimization}} supplies the Lagrangian that gives
{{eq:rlhf-optimal-policy}}. {{ch:mle-hpo}}'s winner's curse is exactly the
"selecting on error" pattern of {{eq:over-optimisation}}, one level up.
{{ch:nlp-extraction}} insisted that annotator agreement sets a ceiling. That
applies here too, at much higher cost.

**Looking ahead.** {{ch:fm-dpo}} turns {{eq:rlhf-optimal-policy}} around and
removes the reward model and the RL loop completely. The derivation in
{{sec:6-mathematical-foundation}} is what makes that possible. {{part:16}}
applies process supervision to reasoning. {{part:25}} builds the habits of
human evaluation that this chapter relies on but cannot supply. {{part:26}} is
about prompts that defeat the alignment this chapter installs. {{part:27}} is
about whose preferences the comparisons actually capture.

## 17. Exercises

**Beginner**

1. Why can a demonstration not express a preference?
2. Given rewards 3.2 and 1.9, compute the Bradley–Terry win probability.
3. In one sentence, what is the KL penalty for?

**Intermediate**

4. Show that adding $c(x)$ to both rewards leaves {{eq:bradley-terry}}
   unchanged. Say what that means for how you report results.
5. Compute the loss for a pair with reward gap $-0.8$ that was labelled in
   favour of the response with the lower reward.
6. With $k=5$ sampled responses, how many pairs does one ranking give you? Why
   is it too optimistic to treat them as independent?

**Advanced**

7. Derive {{eq:rlhf-optimal-policy}} in full. Say where the constraint and the
   multiplier come in.
8. Explain {{eq:over-optimisation}} and link it to the winner's curse in
   {{ch:mle-hpo}}. What does the KL penalty limit?
9. Show that as $\beta\to 0$ the optimal policy in
   {{eq:rlhf-optimal-policy}} piles all its probability on
   $\argmax_y r(x,y)$. Say why that is a bad thing.

**Implementation**

10. Extend `bradley-terry-reward-model` with a held-out set. Plot accuracy
    against the number of comparisons, and mark the annotator-agreement
    ceiling.
11. Add a length feature to the reward model's inputs. Make the simulated
    annotators slightly prefer longer responses. Show the reward model
    learning length as a stand-in for quality.
12. Implement best-of-$n$ against the fitted reward model. Compare its true
    reward with the KL-optimal policy at the same KL.
13. Add reward-model ensembling to `reward-over-optimisation`. Show that
    penalising disagreement moves the true-reward peak to a higher KL.

**Reasoning**

14. Your reward model scores 0.91 pairwise accuracy, and annotators agree 0.74
    of the time. What is going on?
15. Argue for and against replacing human preference labels with a written
    constitution, in terms of what each one lets you inspect.

## 18. Interview Questions

**Beginner**

1. What is RLHF, and what problem does it solve?
2. What is a reward model?
3. Why is there a KL penalty?

**Intermediate**

4. Derive the Bradley–Terry loss.
5. What is reward hacking, and how would you detect it?
6. Why does stage 3 need four models in memory?

**Senior**

7. How would you set $\beta$? What would you measure?
8. Your aligned model scores better on the reward model and worse with users.
   Work out what is wrong.
9. When would you use best-of-$n$ instead of RLHF?

**Systems**

10. Design the pipeline for collecting preferences: sampling, the ranking
    interface, measuring agreement, and versioning.
11. What do you monitor during policy optimisation, and what makes you stop?

## 19. Research Questions

**How much of RLHF's benefit comes from the RL?** {{ch:fm-dpo}} suggests not
much. Compare RLHF, DPO and best-of-$n$ at the same KL from the reference, with
human evaluation that controls for length. Matching the KL is the control that
makes the comparison fair, and people rarely apply it.

**Can you detect over-optimisation without human evaluation?** Disagreement
between reward models, and KL, are stand-in signals. Measure how well each one
predicts the true-reward peak across many settings. A reliable stand-in would
remove the main cost of tuning $\beta$.

**Whose preferences do reward models capture?** The pools of annotators do not
represent everyone. {{eq:bradley-terry}} assumes one hidden reward shared by
everyone. Fit a separate reward for each annotator and measure how they
disagree. If the disagreement is large, the single-reward assumption is doing
real damage that pooling everyone together hides.

**Does the alignment tax have to exist?** People observe it and reduce it, but
nobody has explained it. Is it the model giving up capacity, a shift in the
data, or a side effect of how the tax is measured? Each answer points to a
different fix.

## 20. Chapter Summary

Alignment is the situation where **the objective cannot be written down**.
{{cite:christiano2017}}'s answer is to learn it. People compare reliably even
when they cannot give scores. So you fit a reward function to their
comparisons and optimise against that.

**The Bradley–Terry model** {{eq:bradley-terry}} is the bridge. It is logistic
regression on a difference in reward. It pins down reward only up to something
added that depends on the prompt. So absolute reward values carry no
information, and comparisons across prompts mean nothing.

**The objective is reward minus a KL leash** {{eq:rlhf-objective}}. Its best
solution has an exact formula: the reference policy reweighted by the
exponential of the reward {{eq:rlhf-optimal-policy}}. That equation says
alignment *tilts a distribution that already exists* rather than creating new
behaviour. {{eq:continuation-mixture}} reached the same conclusion for
instruction tuning. It is also the equation that {{ch:fm-dpo}} turns around to
remove the RL completely.

**Over-optimisation is built in, not a defect.** The policy maximises
$r^* + \varepsilon$. So it picks responses where the fitted reward's error is
in its favour {{eq:over-optimisation}}. True quality rises, peaks and falls,
while predicted reward climbs the whole time. The predicted curve is the one
you can see during training, and it gives no warning. The KL penalty does not
improve the reward model. It keeps the policy where the reward model has
evidence.

**So you cannot tune $\beta$ against anything cheap.** The
`kl-penalty-tradeoff` listing shows that both extremes fail, for different
reasons, and the best value lies in between. But the fitted reward always rises
with $1/\beta$, so tuning against it always says "optimise harder". Only
held-out human evaluation finds the peak.

The result that justifies all of this: {{cite:ouyang2022}}'s 1.3B aligned model
was preferred to the 175B base model. And it comes with caveats: length bias
amplified from the previous stage, refusals spreading to harmless requests, an
alignment tax that preference metrics cannot see, and a ceiling set by how much
annotators agree, not by the model.

## 21. Further Reading

{{cite:ouyang2022}} is the key paper. Read §3 for the pipeline and §4.1 for the
result. Notice how much of the paper is about *collecting data* rather than
about algorithms. That ratio is an honest picture of where the work really is.

{{cite:christiano2017}} is worth reading because the idea started outside
language altogether. The method was developed on Atari games and simulated
robots. That separates the idea — learn the reward from comparisons — from the
area it is now linked with.

{{cite:stiennon2020}} is the over-optimisation paper. Its §4.3 contains the
figure that this chapter's second listing reproduces. It is also the clearest
proof that the KL penalty does necessary work, rather than being a regulariser
someone added out of habit.

{{cite:schulman2017ppo}} is the source for the optimiser. Read §3 for the
clipped objective. The rest is about continuous control (such as robot motion)
and is not what RLHF uses it for. Note that it was never published in a
peer-reviewed venue. For a paper this influential, that is worth noticing.

{{cite:bai2022}} covers constitutional methods. Look especially at the
appendix that contains the constitution itself. Reading the actual principles
tells you more than the description of the method. It is the clearest example
of what becomes open to inspection when the values are written down.

**Where to go next:** {{ch:fm-dpo}} takes {{eq:rlhf-optimal-policy}}, turns it
around, and shows that you can remove the reward model and the whole RL loop.
What is left is a single supervised loss on preference pairs.
