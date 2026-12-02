---
id: rsn-supervision
number: 150
part: XVI
tier: full
status: draft
requires: [verifier-quality-ceiling, critic-error-correlation,
           per-step-error-compounding]
provides: [lucky-chain-rate, outcome-signal-bias, soundness-versus-accuracy,
           label-budget-crossover, imputed-step-labels,
           process-reward-aggregation, supervision-decision-rule]
citations: [lightman2023verify, uesato2022process, zelikman2022star,
            cobbe2021gsm8k, snell2024testtime, deepseek2025r1,
            huang2024selfcorrect, brown2024monkeys]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- Name the single measurement that decides whether process supervision is worth paying for, and
  take that measurement on your own data. (*Process supervision* means a person marks every step
  of a worked solution as right or wrong, not just the final answer.)
- Explain why outcome supervision is a *biased* signal rather than a noisy one. (*Outcome
  supervision* means you only mark whether the final answer is right.) You will also see what
  that means for collecting more of it.
- Compare two supervision signals when they cost the same amount of labelling work, not when
  they use the same number of examples.
- Predict when it is a good deal to fill in step labels automatically from the final answers,
  and when doing that makes things worse.
- Separate two questions that a single accuracy number mixes together: is the answer right, and
  is the working that led to it sound?

## 2. Why This Matters

Every chapter of {{part:16}} so far has ended in the same place. Test-time compute (extra
computing you spend while answering a question, for example by sampling many answers) is limited
by the selector, the part that picks the best answer ({{ch:rsn-test-time-compute}}). Aggregation,
combining many sampled answers into one, is limited by the verifier, the part that checks answers
({{ch:rsn-self-consistency}}). Reflection, where a model reviews its own work, fails because the
critic is the same model as the solver ({{ch:rsn-self-consistency}} again). So the verifier is
the component everything else waits on. This chapter is about how you train it.

You have two signals to choose from, and their costs differ by a factor of $k$, the number of
steps in a solution. The first option is to label the *outcome*: did the final answer come out
right? That is one bit (one yes-or-no answer) per solution. It is often free, because you already
have an answer key. The second option is to label the *process*: was each step right? That is $k$
bits per solution. It also needs someone who can actually grade a derivation (a worked chain of
reasoning). {{cite:lightman2023verify}} released $800{,}000$ human step-level labels to do this.
That number shows how big the commitment is.

Published research seems to disagree about whether this is worth it. The disagreement is more
interesting than either side. {{cite:lightman2023verify}} found process supervision much better
on MATH, a benchmark of hard competition maths problems. {{cite:uesato2022process}} worked on
GSM8K, a benchmark of grade-school word problems. They found that *pure outcome supervision
produces similar final-answer error rates with less label supervision*. But they also found that
process supervision is what buys correct reasoning. Among solutions whose final answer was right,
it cut the share with a reasoning error from $14.0\%$ to $3.4\%$.

Both papers are right. {{sec:9-practical-example}} finds the one variable that separates them. It
is the rate at which a wrong derivation still reaches a right answer. When that rate is high, the
outcome label is a badly corrupted stand-in for soundness, and process supervision is worth a
great deal. When the rate is low, the outcome label *is* almost a soundness label already. Then
paying $k\times$ as much buys you a slightly worse model. That is one number. It is cheap to
measure on your own data, and it settles the whole decision.

The chapter also produces a result that changed how I would advise a team. Outcome supervision
does not just learn more slowly. It *plateaus*, which means it stops improving. In
{{sec:9-practical-example}}, four times as many outcome labels moves accuracy by $0.6$ points.
The same fourfold increase in process labels moves it by $3.1$. In plain words: outcome labels
are biased, not noisy. More of a biased signal just measures the wrong target more precisely.

## 3. Prerequisites

You need the verifier-quality result from {{ch:rsn-test-time-compute}}. It says that the accuracy
of picking the best answer is limited by the verifier, and that a good verifier becomes more
valuable the more answers you sample. You need it because this chapter is about producing that
verifier.

You need the distinction from {{ch:rsn-self-consistency}} between a critic's accuracy and the
*structure* of its errors (which mistakes it makes, and whether they line up with the solver's
mistakes). The same lesson comes back here in a new form. A reward model's overall accuracy does
not tell you what it actually rewards. (A *reward model* is a model that gives a score to an
answer, so you can pick or train toward high scores.)

From {{ch:rsn-cot}} you need the compounding result. A chain of reasoning has many separate
chances to go wrong. That is also what makes it possible for errors to cancel out by luck.

You should know standard supervised learning: labels, bias versus variance, and what it means
for a model to be well specified (able to represent the true pattern). As a reminder, *bias* is
an error that pushes you the same wrong way every time. *Variance* is random scatter that
averages out with more data. The difference between them does real work in
{{sec:5-formal-explanation}}.

## 4. Intuitive Explanation

Imagine you have to grade a stack of maths homework, and you have very little time.

The cheap option is to check the final answer against the answer key. That is one mark per page.
It is fast, and you already have the key. The expensive option is to read the working and mark
each step. On a six-step problem that is six times the effort. It also needs a grader who
understands the subject, not just one who can compare two numbers.

Now ask what each mark actually tells you.

If a student's answer is wrong, both methods agree: something went wrong. If the answer is right
and the working is right, both agree again. The interesting case is the third one: the answer is
right but the working is not. Maybe two errors cancelled out. Maybe a wrong method happens to
give the right number for this particular question. Maybe the student skipped a step that did
not matter here.

Outcome grading marks that page correct. It cannot do anything else, because the only thing it
looked at was the number at the bottom.

That single case is the whole subject of this chapter. Everything follows from how often it
happens. If it almost never happens, outcome grading is nearly as good as reading the working,
and it costs a sixth as much. So you should obviously use it. If it happens a quarter of the
time, then a quarter of your "correct" labels are telling a model that faulty reasoning is fine.

Here is the part that is easy to get wrong. It is why the chapter uses a program to show this
rather than just an argument. You might expect outcome labels to be just *noisier*: right on
average, so you can fix them by collecting more. They are not. They are wrong in one consistent
direction. They always approve of exactly the lucky chains, every single time. A model trained on
more of them learns that pattern more confidently.

That is the difference between noise and bias, and it decides the shape of the whole trade-off.
With noise, more data helps and eventually wins. With bias, more data settles on the wrong answer.
{{sec:9-practical-example}} shows the outcome model's accuracy going flat while the process
model's accuracy keeps climbing. Think of a bathroom scale. A scale that wobbles gives the right
weight if you average many readings. A scale that always reads two kilos light never does, no
matter how often you step on it.

There is one more idea in the chapter, and it is the practical one. Step labels are expensive, so
the obvious shortcut is to *make them up*: take the solutions whose answers were right and
declare all their steps correct. This is called *imputing* the step labels. It is free, because
it uses only the answer key you already have. It is the labelling rule inside
{{cite:zelikman2022star}}'s bootstrapping loop (a loop where a model trains on its own successful
answers). It is also the rule inside most process reward models that are trained without human
labels.

It works surprisingly well, and it fails in a way you can learn from. It is wrong on exactly the
lucky chains, because it marks their faulty steps as good. So it inherits a weaker version of the
very bias it was meant to remove. That means it helps most where the outcome signal was worst.
And it can actively hurt where the outcome signal was already fine.

## 5. Formal Explanation

Let a solution be a sequence of $k$ steps, and let each step be either correct or not. Write $s_i \in
\{0,1\}$ for whether step $i$ is correct (1 means correct, 0 means wrong). From these you get two
quantities:

$$\text{sound} = \prod_{i=1}^{k} s_i, \qquad \text{correct} = \mathbb{1}\big[\,a(\text{steps}) = a^{*}\,\big]$$ (eq:sound-versus-correct)

In plain words: a chain is *sound* only if every step is correct, because the product is 1 only
when every factor is 1. A chain is *correct* if its final answer matches the true answer. (The
symbol that looks like a bold 1 is an *indicator*: it equals 1 when the statement inside is true
and 0 otherwise.)

For a deterministic task (one where the same working always gives the same answer), soundness
implies correctness. The reverse is not true, and the gap between them is what this chapter
studies:

$$\ell \;=\; \Pr\big[\,\text{correct} \wedge \neg\,\text{sound}\,\big] \Big/ \Pr[\,\text{correct}\,]$$ (eq:lucky-chain)

$\ell$ is the *lucky-chain rate*: the share of right answers that came from wrong reasoning. It
rises with $k$, because more steps mean more chances to make mistakes and for mistakes to cancel.
It falls as the answer space grows, because a random error is less likely to land on exactly the
right value.

Outcome supervision trains a model on $(\text{solution}, \text{correct})$ pairs: a whole solution
and one yes-or-no label. Process supervision trains on $(\text{step}, s_i)$ pairs, $k$ of them per
solution. Now write down what each one is really estimating. The outcome-supervised model
converges to (settles on, given enough data):

$$f_{\text{out}}(\text{solution}) \;\to\; \Pr[\,\text{correct} \mid \text{solution}\,]$$ (eq:outcome-target)

That is the right target if correctness is what you want. But it is a *biased* estimate of
soundness, and the bias is exactly $\ell$ on the positive class (the solutions labelled correct).
This is the key structural fact:

$$\mathbb{E}\big[f_{\text{out}} \mid \text{sound}\big] - \mathbb{E}\big[f_{\text{out}} \mid \neg\,\text{sound} \wedge \text{correct}\big] \;=\; 0$$ (eq:outcome-signal-bias)

In plain words: the outcome signal gives the same expected score to a sound chain and to a lucky
one. It does this *by construction*, because both carry the same label. No amount of data can
tell them apart. That is what makes this bias rather than noise. It is also why
{{sec:9-practical-example}} finds a plateau: the model reaches {{eq:outcome-target}} and stops,
because {{eq:outcome-target}} is all the signal contains.

Process supervision has no such term. Its target is $\Pr[s_i = 1 \mid \text{step}]$, the chance
that this particular step is correct. That is a property of the step alone. It does not depend on
the other steps or on the final answer. Process supervision pays a different price instead:
*variance*. With a fixed label budget $B$ (the total number of labels you can afford), you get
$B$ outcome-labelled solutions or $B/k$ process-labelled ones, so

$$n_{\text{out}} = B, \qquad n_{\text{proc}} = B/k$$ (eq:label-budget)

and the process model is fitted on $k$ times fewer examples. So the comparison is bias against
variance. The usual intuition, that more data wins in the end, only applies to the variance side.

To score a whole chain from its step scores, you have to combine them, or *aggregate* them. The
natural choice follows from the product form of {{eq:sound-versus-correct}}: a chain is sound
only if every step is sound, so

$$F_{\text{proc}}(\text{chain}) = \min_{i} f_{\text{proc}}(\text{step}_i)$$ (eq:process-aggregation)

In plain words: a chain is only as good as its weakest step. The minimum is what
{{sec:9-practical-example}} uses. A product of probabilities is the other sensible choice and
behaves in a similar way. A *mean* (average) is not sensible. It lets five good steps outvote one
fatal step, and that is exactly the behaviour you were paying to avoid.

Finally, the imputation shortcut. Set $\hat{s}_i = \text{correct}$ for every step. In words: every
step of a right answer is marked right, and every step of a wrong answer is marked wrong. How
often is that label wrong? Its error is:

$$\Pr[\hat{s}_i \neq s_i] = \underbrace{\Pr[\text{correct} \wedge \neg s_i]}_{\text{lucky chains}} + \underbrace{\Pr[\neg\,\text{correct} \wedge s_i]}_{\text{good steps in failed chains}}$$ (eq:imputation-error)

The two error terms pull in opposite directions as $\ell$ changes. That is why the shortcut's
value is non-monotone: it does not simply get better or worse in one direction. When $\ell$ is
large, the first term (lucky chains) dominates, and imputation is still much better than the
outcome signal it replaces. When $\ell$ is small, the first term vanishes but the *second* does
not. A failed chain usually has one bad step and $k-1$ good ones, and the shortcut marks all of
them wrong. Then imputation becomes worse than plain outcome supervision.

## 6. Mathematical Foundation

How large is $\ell$ in practice, and what controls it?

Model a chain of $k$ steps. Each step is correct with probability $p$. A wrong step adds an error
drawn from a spread of $m$ possible effective values. The final answer is correct if the errors
add up to zero. With only one error, that cannot happen, since a wrong step's error is not zero
by definition. With two errors, they must cancel, which happens with a probability of roughly
$1/m$. That gives:

$$\ell \;\approx\; \frac{\sum_{j \ge 2} \binom{k}{j} (1-p)^{j} p^{\,k-j}\, c_j}{p^{k} + \sum_{j \ge 2} \binom{k}{j}(1-p)^{j} p^{\,k-j} c_j}$$ (eq:lucky-rate-model)

where $c_j \approx m^{-(j-1)}$ is the chance that $j$ errors cancel. The top of the fraction is the
chance of a lucky chain. The bottom is the chance of any correct answer: a fully sound chain
plus a lucky one. There are three ways to read this equation, and they are its practical content.

$\ell$ grows with $k$. Longer derivations have more pairs of steps that can cancel. Over the
range that matters, the binomial term (which counts the ways errors can fall) grows faster than
$p^{k}$ shrinks. Chain length is the single largest driver. It is why MATH
({{cite:lightman2023verify}}) and GSM8K ({{cite:uesato2022process}}) land in different regimes:
their derivations differ in length by a large factor.

$\ell$ falls with $m$, the effective size of the answer space. Multiple-choice questions have
$m \approx 4$ and an enormous $\ell$. Open-ended numeric answers have a large $m$ and a small
$\ell$. **Outcome supervision on a multiple-choice task is close to useless as a soundness
signal.** This follows from simple arithmetic, not from anything about models. With four options,
a wrong method lands on the right letter about one time in four just by chance.

$\ell$ is not monotone in $p$: it does not just rise or just fall. As $p \to 1$ there are no
errors left to cancel, so $\ell \to 0$. As $p \to 0$ almost nothing is correct, and the bottom of
the fraction collapses too. So the lucky-chain rate peaks in the middle, and the middle is exactly where
real deployed systems sit.

Now the budget comparison. Say the outcome model's soundness error, after unlimited data, is
$\varepsilon_{\text{bias}} \propto \ell$ (proportional to the lucky-chain rate). Say the process
model's variance error scales as $\sigma^2 k / B$, where the sigma-squared stands for how noisy
each label is. Then process supervision wins whenever:

$$\frac{\sigma^{2} k}{B} \;<\; \varepsilon_{\text{bias}}(\ell)$$ (eq:supervision-crossover)

The left side falls as the budget grows. The right side does not move. So for any $\ell >
0$ there is a budget above which process supervision wins and below which outcome supervision
wins. In {{sec:9-practical-example}}'s setting this crossover is below the smallest budget tried.
Process wins everywhere, even though it buys six times fewer examples. That tells you
$\varepsilon_{\text{bias}}$ was large compared with the variance term the whole way through.

That is the shape to remember: **the question is never which signal is better, it is where your
budget sits relative to $\ell$.**

## 7. Internal Mechanics

### 7.1 What a process reward model is actually scoring

A step-level label answers one question: "is this step correct, given what came before it?" Notice
what that does *not* require. It does not require the step to lead toward the answer. It does not
require the earlier steps to have been right.

Both of these loose ends matter in practice. A model that has already made an error can carry on
making steps that are each valid on their own, but start from a wrong premise. A strict annotator
(the person labelling steps) who checks only step correctness will mark those steps correct. That
follows the letter of the definition, but it does not help you pick good chains.
{{cite:lightman2023verify}}'s annotation guidelines have to take a position on this. Different
positions produce noticeably different reward models from the very same solutions.

The aggregation in {{eq:process-aggregation}} partly makes up for this. Taking the minimum means
the one bad step still condemns the whole chain. But it also makes the reward model as sensitive
as possible to its own worst mistake. That is why a process model with only moderate per-step
accuracy can score whole chains poorly. In {{sec:9-practical-example}} the process model ranks a
correct step above an incorrect one $83.3\%$ of the time. Taking a minimum over six such
judgements gives a much weaker signal than that number suggests. In plain words: one shaky
judgement out of six is enough to drag the whole chain's score down.

### 7.2 Why the plateau is the diagnostic

Plot selection accuracy against annotation budget, with the budget on a log scale (each step
along the axis multiplies the budget). A model limited by variance keeps improving. A model
limited by bias flattens out. That shape is the cheapest way to find out which situation you are
in. It needs no soundness labels at all. You only need the answer key you already have, and a
willingness to train the same model at several budgets.

{{sec:9-practical-example}} shows this directly. Going from $7{,}200$ to $28{,}800$ outcome
labels, accuracy moves only $67.1\% \to 67.7\%$. The model has learned everything the signal
contains.

### 7.3 Selection versus training

Everything above treats the reward model as a *selector*: it scores candidate answers that the
generator (the model producing solutions) already produced. You can also use the same signal to
*train the generator*. Examples are RL against a reward model (reinforcement learning, where the
generator is pushed toward high scores) or rejection-sampling fine-tuning (keep only the
high-scoring samples and train on them). That is a strictly worse situation.

A selector with a biased score picks lucky chains that the generator happened to produce. A
generator trained against that score is being optimised *to produce them*. It will find ways to
be lucky that no evaluation set contains. The bias in {{eq:outcome-signal-bias}} stops being a
measurement error and becomes a target. In plain words: a lenient marker lets a few lucky
students through, but a student who studies *for* that lenient marker learns to be lucky on
purpose.

That is the strongest argument for process supervision that does not depend on caring about
sound reasoning for its own sake. It is also why {{cite:deepseek2025r1}}'s use of *verifiable*
rewards is a different kind of thing from RL against a learned reward model. A verifiable reward
comes from a real checker, not a learned model. {{ch:rsn-tool-assisted}} takes that up.

### 7.4 Where the labels come from

{{cite:zelikman2022star}}'s loop is the standard template for getting reasoning supervision
without labelling steps. It goes: generate rationales (written-out reasoning), keep the ones that
reached the right answer, fine-tune on those, and repeat. When the model fails, it *rationalises
backwards*: it writes a rationale starting from the known answer, so that hard problems stay in
the training set.

It needs only answers. But in this chapter's terms it is an outcome filter. So it keeps correct
answers, including the lucky ones, and trains the generator on their faulty reasoning. The
filter's precision (the share of kept solutions that are truly sound) is exactly $1 - \ell$.

That is not an argument against it. It works, and it made the labelling problem manageable. But
it is the reason you should monitor a STaR-style loop with a soundness metric, not just an
accuracy one. Accuracy will look fine while the share of faulty reasoning slipping into the
training set quietly rises. This is sometimes called *laundering*: bad reasoning gets passed off
as good because it came with a right answer.

### 7.5 Cost, honestly

A process label is not simply $k$ times the cost of an outcome label. It needs a grader who can
judge a derivation rather than compare two numbers. That is a different and more expensive pool
of workers. It also produces more disagreement between annotators. The $8\%$ label noise in
{{sec:9-practical-example}} is not a pessimistic guess. So the true cost multiplier is often well
above $k$.

On the other side, outcome labels are often free. Any task with an answer key, a test suite, or
an output you can check supplies them at no extra cost. So the realistic comparison is not $1$
against $k$ but $0$ against something expensive. That raises the bar a lot. It is why the
imputation result in {{sec:9-practical-example}} matters.

## 8. Implementation

There are two listings (program code). The first asks what each supervision signal actually
rewards. It uses a task where soundness and correctness can be measured separately. Then it
changes the lucky-chain rate to find out what the difference between the two signals depends on.
The second listing compares the two signals at the same labelling budget, and also prices the
free shortcut.

```python {tier=A name=what-outcome-supervision-selects-for}
"""What outcome supervision actually selects for.

cite:uesato2022process ran the first careful comparison of the two supervision
signals and found something more specific than "process supervision is better":
pure outcome supervision gives SIMILAR final-answer error rates with LESS label
supervision, while process supervision is what buys correct reasoning -- reasoning
error among final-answer-correct solutions fell from 14.0% to 3.4%.

Two different criteria, two different answers. This listing reproduces the shape
of that result on a task where soundness and correctness can be measured
separately (eq:lucky-chain).

The task: a chain of k additions. A step is either correct or wrong; a wrong step
adds the wrong number. The chain's ANSWER is right when the total is right, which
happens when every step is right -- and also when two wrong steps happen to
cancel. Those lucky chains are the whole story, because outcome supervision
labels them positive.
"""
import numpy as np

rng = np.random.default_rng(907)

K = 6                      # steps per chain
VALS = np.arange(-3, 4)    # the numbers a step can add
N_TRAIN = 24000
N_TEST = 4000
NMAX = 32
P_STEP_OK = 0.80           # chance the generator gets a step right
SIGMA = 0.9                # how noisily a grader can read one step
LABEL_NOISE = 0.08         # disagreement rate on step-level annotation


def make(n, p_ok=P_STEP_OK, spread=1):
    """A chain of K steps. `spread` scales how far a wrong step strays: at
    spread=1 wrong steps draw from the same small range and often cancel; at
    higher spread they scatter and cancellation becomes rare."""
    true_steps = rng.choice(VALS, size=(n, K))
    ok = rng.random((n, K)) < p_ok
    wrong = rng.choice(VALS * spread, size=(n, K))
    taken = np.where(ok, true_steps, wrong)
    sound = ok.all(1)                       # every step correct
    correct = taken.sum(1) == true_steps.sum(1)
    # What a grader can actually read off the page. A step is checkable but not
    # perfectly: the derivation is prose, and reading it is noisy. Both reward
    # models see this and only this -- neither is handed the answer key.
    obs = (taken - true_steps) + SIGMA * rng.normal(size=(n, K))
    # An outcome grader reads the FINAL answer, once, with its own noise -- it
    # does not have to add up six noisy step readings. Giving it a clean single
    # observation of the thing it is graded on is what makes the comparison
    # fair: each signal is read as directly as it is actually available.
    obs_fin = (taken.sum(1) - true_steps.sum(1)) + SIGMA * rng.normal(size=n)
    return true_steps, taken, ok, sound, correct, obs, obs_fin


def feats_chain(taken, obs, obs_fin):
    """What a reward model sees for a whole chain: the emitted steps and a noisy
    reading of each one, plus the running totals. Nothing here states whether a
    step was right -- that has to be inferred, imperfectly, from `obs`."""
    run = np.cumsum(taken, axis=1)
    orun = np.cumsum(obs, axis=1)
    return np.concatenate([taken, obs, run, orun,
                           obs_fin[:, None], np.abs(obs_fin)[:, None],
                           obs.sum(1)[:, None], np.abs(obs).sum(1)[:, None],
                           np.ones((len(taken), 1))], axis=1)


def feats_step(taken, obs):
    """The same noisy reading, one row per (chain, step). This is the view a
    step-level annotator has: this step, in its place, and how it looks."""
    n = len(taken)
    pos = np.tile(np.arange(K), (n, 1))
    prev = np.concatenate([np.zeros((n, 1)), np.cumsum(taken, 1)[:, :-1]], 1)
    return np.stack([taken, obs, np.abs(obs), pos, prev,
                     np.ones((n, K))], axis=2).reshape(n * K, 6)


def rf(X, W, B):
    return np.cos(X @ W + B)


def fit(X, y, nf=300, lam=1e-2):
    """Random-feature ridge regression: enough capacity to fit either signal,
    little enough to make the fit depend on what the labels say."""
    mu, sd = X.mean(0), X.std(0) + 1e-9
    W = rng.normal(size=(X.shape[1], nf)) * 0.7
    B = rng.uniform(0, 2 * np.pi, nf)
    F = rf((X - mu) / sd, W, B)
    c = np.linalg.solve(F.T @ F + lam * np.eye(nf), F.T @ y)
    return (mu, sd, W, B, c)


def score(model, X):
    mu, sd, W, B, c = model
    return rf((X - mu) / sd, W, B) @ c


tr_true, tr_taken, tr_ok, tr_sound, tr_correct, tr_obs, tr_fin = make(N_TRAIN)

# OUTCOME reward model: one label per chain -- did the final answer come out
# right? It never learns which step was at fault, because nobody told it.
ORM = fit(feats_chain(tr_taken, tr_obs, tr_fin), tr_correct.astype(float))

# PROCESS reward model: one label per STEP, K times the annotation, and the
# labels disagree with the truth LABEL_NOISE of the time, as human step-level
# annotation does.
step_lab = tr_ok.reshape(-1).astype(float)
flip = rng.random(step_lab.shape) < LABEL_NOISE
step_lab = np.where(flip, 1.0 - step_lab, step_lab)
PRM = fit(feats_step(tr_taken, tr_obs), step_lab)


def prm_chain_score(taken, obs):
    """A chain's process score is its weakest step, which is what a process
    reward model is for: one bad step invalidates the derivation."""
    s = score(PRM, feats_step(taken, obs)).reshape(len(taken), K)
    return s.min(1)


def orm_chain_score(taken, obs, obs_fin):
    return score(ORM, feats_chain(taken, obs, obs_fin))


print(f"Chains of {K} additions. The generator gets a step right "
      f"{P_STEP_OK:.0%} of the time.")
print()
print("How often does a chain come out right, and how often is it SOUND?")
print()
print(f"{'quantity':>44}{'value':>10}")
print("-" * 54)
print(f"{'chains with every step correct (sound)':>44}"
      f"{float(tr_sound.mean()):>10.1%}")
print(f"{'chains with the correct final answer':>44}"
      f"{float(tr_correct.mean()):>10.1%}")
lucky = tr_correct & ~tr_sound
print(f"{'correct answer from an UNSOUND chain':>44}{float(lucky.mean()):>10.1%}")
print(f"{'  ... as a share of correct answers':>44}"
      f"{float(lucky.sum() / tr_correct.sum()):>10.1%}")

print()
print()
print("Both reward models, used to pick the best of n sampled chains.")
print("Two criteria: is the ANSWER right, and is the DERIVATION sound?")
print()
print(f"{'':>10}{'outcome RM':>25}{'process RM':>25}")
print(f"{'best of n':>10}{'answer':>12}{'sound':>13}{'answer':>12}{'sound':>13}")
print("-" * 60)

# One pool of NMAX chains per problem, scored once and reused at every budget,
# so the columns are comparable rather than independently noisy.
po_true, po_taken, po_ok, po_sound, po_correct, po_obs, po_fin = make(N_TEST * NMAX)
SO = orm_chain_score(po_taken, po_obs, po_fin).reshape(N_TEST, NMAX)
SP = prm_chain_score(po_taken, po_obs).reshape(N_TEST, NMAX)
CC = po_correct.reshape(N_TEST, NMAX)
SS = po_sound.reshape(N_TEST, NMAX)
BUD = (1, 2, 4, 8, 16, 32)
ROW = np.arange(N_TEST)

res = {}
for n in BUD:
    io_ = SO[:, :n].argmax(1)
    ip = SP[:, :n].argmax(1)
    r = (float(CC[ROW, io_].mean()), float(SS[ROW, io_].mean()),
         float(CC[ROW, ip].mean()), float(SS[ROW, ip].mean()))
    res[n] = r
    print(f"{n:>10}{r[0]:>12.1%}{r[1]:>13.1%}{r[2]:>12.1%}{r[3]:>13.1%}")

print()
print()
print("cite:uesato2022process's metric: among the selections whose ANSWER is")
print("right, how many contain a reasoning error?")
print()
print(f"{'best of n':>10}{'outcome RM':>14}{'process RM':>14}")
print("-" * 38)
rerr = {}
for n in BUD:
    out = []
    for idx in (SO[:, :n].argmax(1), SP[:, :n].argmax(1)):
        c, sd = CC[ROW, idx], SS[ROW, idx]
        out.append(float(np.mean(~sd[c])) if c.any() else float("nan"))
    rerr[n] = tuple(out)
    print(f"{n:>10}{out[0]:>14.1%}{out[1]:>14.1%}")

print()
print()
print("What happens when lucky cancellation gets rarer? Same reward models,")
print("test chains whose wrong steps stray further, so errors stop cancelling.")
print()
print(f"{'':>10}{'lucky-answer':>15}{'outcome RM':>25}{'process RM':>25}")
print(f"{'spread':>10}{'rate':>15}{'answer':>12}{'sound':>13}"
      f"{'answer':>12}{'sound':>13}")
print("-" * 75)
shift = {}
NS = 16
for spread in (1, 2, 4):
    t2, k2, o2, s2, c2, ob2, of2 = make(N_TEST * NS, spread=spread)
    so = orm_chain_score(k2, ob2, of2).reshape(N_TEST, NS)
    sp = prm_chain_score(k2, ob2).reshape(N_TEST, NS)
    C, S = c2.reshape(N_TEST, NS), s2.reshape(N_TEST, NS)
    lk = float(np.mean(c2 & ~s2))
    io_, ip = so.argmax(1), sp.argmax(1)
    r = (lk, float(C[ROW, io_].mean()), float(S[ROW, io_].mean()),
         float(C[ROW, ip].mean()), float(S[ROW, ip].mean()))
    shift[spread] = r
    print(f"{spread:>10}{r[0]:>15.1%}{r[1]:>12.1%}{r[2]:>13.1%}"
          f"{r[3]:>12.1%}{r[4]:>13.1%}")

# How good is the process reward model at its own job? Report it, so the
# reader can tell a limitation of the method from a limitation of this fit.
_t, _k, _o, _s, _c, _ob, _f = make(20000)
_ps = score(PRM, feats_step(_k, _ob))
_lab = _o.reshape(-1)
_auc = float(np.mean(rng.choice(_ps[_lab], 200000) >
                     rng.choice(_ps[~_lab], 200000)))
print()
print()
print(f"The process reward model's own quality: it ranks a correct step above")
print(f"an incorrect one {_auc:.1%} of the time. It is good, not perfect, which")
print(f"is the realistic case -- step labels are noisy ({LABEL_NOISE:.0%} here)")
print(f"and a step is read imperfectly.")

print(f"""
The first table sets up the whole problem in one number:
{float(lucky.sum() / tr_correct.sum()):.1%} of the chains with a correct final
answer contain at least one wrong step.

Those are the chains outcome supervision labels POSITIVE. It has one bit per
chain and that bit says the total came out right, so a derivation that went wrong
twice and cancelled is indistinguishable, to that signal, from one that never
went wrong at all (eq:lucky-chain).

The second table is what the two reward models select for. At best-of-32 the
process model reaches {res[32][2]:.1%} on answers and {res[32][3]:.1%} on
soundness; the outcome model reaches {res[32][0]:.1%} and {res[32][1]:.1%}. The
process model leads on both, at {K}x the annotation cost.

The third table is cite:uesato2022process's own metric, and it is where this
listing FAILS to reproduce their result, which is worth stating plainly rather
than burying. Among selections whose answer is right, the fraction containing a
reasoning error is {rerr[32][0]:.1%} for the outcome model and {rerr[32][1]:.1%}
for the process model. Uesato et al. report 14.0% falling to 3.4%.

The gap here is real but small, and the reason is visible in the process model's
own quality: it ranks a correct step above an incorrect one {_auc:.1%} of the
time, not {1.0:.0%}. A chain's score is its weakest step, so six imperfect
readings compound, and a process model at this quality cannot cleanly separate
sound chains from lucky ones. PRM800K is 800,000 human step labels; this is a
ridge fit on noisy synthetic ones. **The direction reproduces and the magnitude
does not, and the magnitude is a function of how good your process model is** --
which is the first thing to measure before budgeting for one.

The fourth table is the one that changed my mind about how to present this
chapter, because it runs against the way the process-versus-outcome question is
usually framed.

As `spread` rises, wrong steps stray further and stop cancelling, so the
lucky-answer rate falls from {shift[1][0]:.1%} to {shift[4][0]:.1%}. The reward
models are unchanged; only the test distribution moves.

At spread=1 the process model leads on answers by
{shift[1][3] - shift[1][1]:+.1%}. At spread=2 the lead is
{shift[2][3] - shift[2][1]:+.1%}. At spread=4 it is
{shift[4][3] - shift[4][1]:+.1%} -- the outcome model is AHEAD.

The same reversal happens on soundness: {shift[1][4] - shift[1][2]:+.1%},
{shift[2][4] - shift[2][2]:+.1%}, {shift[4][4] - shift[4][2]:+.1%}.

So the advantage of process supervision is not a property of process supervision.
**It is proportional to the rate at which a wrong derivation reaches a right
answer.** When that rate is {shift[1][0]:.1%}, the outcome label is a badly
corrupted proxy for soundness and the process label is worth paying for. When it
is {shift[4][0]:.1%}, the outcome label is very nearly a soundness label already,
and paying {K}x per example buys a slightly worse model -- worse because the
process model's own noise is now the dominant error and the outcome signal has
stopped being misleading.

That gives the decision rule this chapter exists to produce, and it is a
measurement you can make on your own data before spending anything: sample
solutions, grade a few hundred of them BOTH ways, and compute the fraction of
correct answers that came from faulty reasoning. That number is the expected
value of process supervision. Everything else -- how long your chains are, how
many discrete answers there are, how much the steps interact -- matters only
through it.

It also explains why the literature disagrees rather than one side being wrong.
cite:uesato2022process worked on GSM8K, where solutions are short and a wrong
step usually produces a wrong number, and found outcome supervision competitive
on final answers at lower cost. cite:lightman2023verify worked on MATH, where
derivations are long and there is far more room for a flawed path to arrive
somewhere right, and found process supervision substantially better. Those are
the two ends of this table.

One caveat on the whole framing. Both models here are selectors, scoring
candidates the generator produced. Using the same signals to TRAIN the generator
is a different problem with a worse failure mode, because an outcome-trained
generator is being optimised to produce lucky chains rather than merely to have
them accepted -- and it will find ways to be lucky that no test distribution in
this listing contains. That is ch:rsn-benchmarks's subject, and it is the reason
the reasoning-error metric is worth tracking even when the answer metric says
the two signals are equivalent.""")
```

The second listing fixes the number of *labels* rather than the number of examples. It also adds
the imputation shortcut.

```python {tier=A name=pricing-the-annotation}
"""Pricing the annotation.

A process label costs K times an outcome label, because there are K steps. The
previous listing showed process supervision is worth MORE when a wrong
derivation often reaches a right answer, and worth nothing -- or less than
nothing -- when it does not. This one asks the budget question directly: given a
fixed number of LABELS, not a fixed number of examples, which signal should you
buy (eq:label-budget)?

It also prices the shortcut everyone reaches for first. If step labels are
expensive, impute them: take the chains whose answer was right and mark all their
steps correct, which is the labelling rule behind cite:zelikman2022star's
rejection-sampling loop and behind bootstrapped process reward models. It is free.
It is also wrong on exactly the lucky chains, and this listing measures what that
costs.
"""
import numpy as np

rng = np.random.default_rng(1013)

K = 6
VALS = np.arange(-3, 4)
P_STEP_OK = 0.80
SIGMA = 0.9
LABEL_NOISE = 0.08
N_TEST = 4000
NS = 16


def make(n, spread=1):
    true_steps = rng.choice(VALS, size=(n, K))
    ok = rng.random((n, K)) < P_STEP_OK
    wrong = rng.choice(VALS * spread, size=(n, K))
    taken = np.where(ok, true_steps, wrong)
    sound = ok.all(1)
    correct = taken.sum(1) == true_steps.sum(1)
    obs = (taken - true_steps) + SIGMA * rng.normal(size=(n, K))
    obs_fin = (taken.sum(1) - true_steps.sum(1)) + SIGMA * rng.normal(size=n)
    return taken, ok, sound, correct, obs, obs_fin


def feats_chain(taken, obs, obs_fin):
    run = np.cumsum(taken, axis=1)
    orun = np.cumsum(obs, axis=1)
    return np.concatenate([taken, obs, run, orun,
                           obs_fin[:, None], np.abs(obs_fin)[:, None],
                           obs.sum(1)[:, None], np.abs(obs).sum(1)[:, None],
                           np.ones((len(taken), 1))], axis=1)


def feats_step(taken, obs):
    n = len(taken)
    pos = np.tile(np.arange(K), (n, 1))
    prev = np.concatenate([np.zeros((n, 1)), np.cumsum(taken, 1)[:, :-1]], 1)
    return np.stack([taken, obs, np.abs(obs), pos, prev,
                     np.ones((n, K))], axis=2).reshape(n * K, 6)


NF = 300
W_C = rng.normal(size=(4 * K + 5, NF)) * 0.7
B_C = rng.uniform(0, 2 * np.pi, NF)
W_S = rng.normal(size=(6, NF)) * 0.7
B_S = rng.uniform(0, 2 * np.pi, NF)


def fit(X, y, W, B, lam=1e-2):
    mu, sd = X.mean(0), X.std(0) + 1e-9
    F = np.cos(((X - mu) / sd) @ W + B)
    return (mu, sd, W, B,
            np.linalg.solve(F.T @ F + lam * np.eye(NF), F.T @ y))


def score(m, X):
    mu, sd, W, B, c = m
    return np.cos(((X - mu) / sd) @ W + B) @ c


def evaluate(model, kind, spread=1):
    """Best-of-NS selection accuracy and soundness on held-out chains."""
    tk, ok, sd_, cr, ob, of = make(N_TEST * NS, spread=spread)
    if kind == "orm":
        s = score(model, feats_chain(tk, ob, of)).reshape(N_TEST, NS)
    else:
        s = score(model, feats_step(tk, ob)).reshape(N_TEST, NS, K).min(2)
    idx = s.argmax(1)
    r = np.arange(N_TEST)
    return (float(cr.reshape(N_TEST, NS)[r, idx].mean()),
            float(sd_.reshape(N_TEST, NS)[r, idx].mean()))


def train_orm(n_chains, spread=1):
    tk, ok, sd_, cr, ob, of = make(n_chains, spread=spread)
    return fit(feats_chain(tk, ob, of), cr.astype(float), W_C, B_C)


def train_prm(n_chains, spread=1, impute=False):
    """impute=False buys real step labels (K per chain, noisy).
    impute=True buys only OUTCOME labels and marks every step of an
    answer-correct chain as correct -- free, and wrong on the lucky ones."""
    tk, ok, sd_, cr, ob, of = make(n_chains, spread=spread)
    if impute:
        lab = np.repeat(cr, K).astype(float)
    else:
        lab = ok.reshape(-1).astype(float)
        flip = rng.random(lab.shape) < LABEL_NOISE
        lab = np.where(flip, 1.0 - lab, lab)
    return fit(feats_step(tk, ob), lab, W_S, B_S)


BUDGETS = [900, 1800, 3600, 7200, 14400, 28800]

print(f"Chains of {K} steps, so one process-labelled chain costs {K} labels and")
print("one outcome-labelled chain costs 1. Both models are then used to pick")
print(f"the best of {NS} candidates. Selection accuracy at equal LABEL budget:")
print()
print(f"{'':>10}{'chains bought':>24}{'answer accuracy':>27}")
print(f"{'labels':>10}{'outcome':>12}{'process':>12}{'outcome':>13}"
      f"{'process':>14}")
print("-" * 61)

tab = {}
for B in BUDGETS:
    o = train_orm(B)
    p = train_prm(max(B // K, 20))
    ro, rp = evaluate(o, "orm"), evaluate(p, "prm")
    tab[B] = (ro, rp)
    print(f"{B:>10}{B:>12}{B // K:>12}{ro[0]:>13.1%}{rp[0]:>14.1%}")

print()
print()
print("The same budgets, scored on SOUNDNESS of the selected derivation.")
print()
print(f"{'labels':>10}{'outcome':>13}{'process':>14}{'gap':>10}")
print("-" * 47)
for B in BUDGETS:
    ro, rp = tab[B]
    print(f"{B:>10}{ro[1]:>13.1%}{rp[1]:>14.1%}{rp[1] - ro[1]:>+10.1%}")

print()
print()
print("Imputed step labels: mark every step of an answer-correct chain correct.")
print("Costs one outcome label per chain, so the same budget buys K times as")
print("many chains as real step annotation does.")
print()
print(f"{'':>10}{'answer accuracy':>40}{'soundness':>26}")
print(f"{'labels':>10}{'outcome':>13}{'imputed':>13}{'real':>14}"
      f"{'imputed':>13}{'real':>13}")
print("-" * 76)
imp = {}
for B in BUDGETS:
    pi = train_prm(B, impute=True)
    ri = evaluate(pi, "prm")
    ro, rp = tab[B]
    imp[B] = ri
    print(f"{B:>10}{ro[0]:>13.1%}{ri[0]:>13.1%}{rp[0]:>14.1%}"
          f"{ri[1]:>13.1%}{rp[1]:>13.1%}")

print()
print()
print("And the same three signals where lucky chains are RARE (spread=4),")
print(f"at a budget of {BUDGETS[-1]} labels.")
print()
print(f"{'signal':>22}{'answer':>11}{'soundness':>12}")
print("-" * 45)
B = BUDGETS[-1]
far = {}
for name, m, kind in (
        ("outcome", train_orm(B, spread=4), "orm"),
        ("process (real)", train_prm(B // K, spread=4), "prm"),
        ("process (imputed)", train_prm(B, spread=4, impute=True), "prm")):
    r = evaluate(m, kind, spread=4)
    far[name] = r
    print(f"{name:>22}{r[0]:>11.1%}{r[1]:>12.1%}")

Bs = BUDGETS[0]
Bm = BUDGETS[3]
Bl = BUDGETS[-1]
orm_plateau = tab[Bl][0][0] - tab[Bm][0][0]
prm_plateau = tab[Bl][1][0] - tab[Bm][1][0]
print(f"""
The first table is the budget question stated properly -- equal LABELS, not equal
examples -- and it does not come out as the crossover I expected.

At {Bs} labels the outcome model buys {Bs} chains and reaches {tab[Bs][0][0]:.1%};
the process model buys only {Bs // K} chains and still reaches
{tab[Bs][1][0]:.1%}. At {Bl} labels it is {tab[Bl][0][0]:.1%} against
{tab[Bl][1][0]:.1%}. The process signal leads at every budget swept, despite
buying {K} times fewer examples throughout.

The second column pair says why, and it is the real finding. Between {Bm} and
{Bl} labels -- a fourfold increase -- the outcome model improves by
{orm_plateau:+.1%} and the process model by {prm_plateau:+.1%}. The outcome
model has stopped learning.

**Outcome supervision is not a noisier version of process supervision. It is a
BIASED version**, and more data does not fix a bias. Its labels say that lucky
chains are good, they say it consistently, and a larger sample estimates that
same wrong target more precisely (eq:label-budget). The plateau is where the
model has fully learned the signal it was given, and the signal was partly wrong.

That reframes the annotation question. The comparison is not "is a process label
worth {K} outcome labels" -- at a high enough budget it is worth an unlimited
number of them, because they are buying a target that is off by a fixed amount.
The comparison is against the ceiling, and the ceiling is set by the lucky-chain
rate rather than by the budget.

The soundness table is the same story with a wider gap:
{tab[Bl][1][1] - tab[Bl][0][1]:+.1%} at the largest budget, and no sign of the
outcome model closing it.

The third table is where the practical advice lives, and it is the one to act on.

Imputing step labels from outcomes -- take the chains whose answer was right and
mark every step correct, which is the labelling rule inside
cite:zelikman2022star's loop and inside every bootstrapped process reward model --
costs one label per chain instead of {K}. At {Bs} labels it reaches
{imp[Bs][0]:.1%}, beating both real process labels ({tab[Bs][1][0]:.1%}) and the
outcome model ({tab[Bs][0][0]:.1%}). At {Bl} labels it reaches {imp[Bl][0]:.1%}
against real process labels' {tab[Bl][1][0]:.1%}.

So a free heuristic gets within {tab[Bl][1][0] - imp[Bl][0]:.1%} of human step
annotation on answers, for one {K}th of the price, and it is strictly the best
option when labels are scarce -- because it converts the same outcome budget into
{K} times as many training rows without needing anyone to grade a step.

It is not a free lunch, and the soundness columns show the tax:
{imp[Bl][1]:.1%} against real step labels' {tab[Bl][1][1]:.1%}. The imputation is
wrong on exactly the lucky chains -- it hands {K} confident "this step is correct"
labels to steps that were not -- so it inherits a weakened form of the bias it was
meant to remove. It closes most of the gap to real process supervision and cannot
close all of it, and the residue is proportional to the same lucky-chain rate as
everything else in this chapter.

The fourth table removes the lucky chains entirely. At spread=4 the three signals
land at {far['outcome'][0]:.1%}, {far['process (real)'][0]:.1%} and
{far['process (imputed)'][0]:.1%} on answers, and {far['outcome'][1]:.1%},
{far['process (real)'][1]:.1%} and {far['process (imputed)'][1]:.1%} on
soundness. The outcome model and real process supervision converge, as they
should: with nothing for the outcome label to be wrong about, one bit per chain
is very nearly a soundness label, and paying {K}x buys {far['process (real)'][0] - far['outcome'][0]:+.1%}.

The imputed model does NOT converge with them -- it drops to
{far['process (imputed)'][0]:.1%}, {far['process (imputed)'][0] - far['outcome'][0]:+.1%}
against the plain outcome model it was built from. That reversal is worth
understanding, because it is the flaw in the heuristic showing from the other
side. Imputation marks every step of a correct chain correct, which is now
accurate; and every step of an INCORRECT chain incorrect, which never was. In an
unsound chain most steps are usually fine and one is not, so the negative labels
are mostly false, and when luck is rare there are more unsound chains for the
heuristic to mislabel. It trades one bias for another rather than removing it.

Which sharpens the advice rather than reversing it: imputation is a good deal
where lucky chains are COMMON, because that is where the outcome signal it
replaces is at its worst, and a bad deal where they are rare, because there the
outcome signal was already nearly right and the imputation adds noise of its
own.

So the decision procedure needs one measurement rather than a policy, and it is
the same measurement the previous listing pointed at.

Grade a few hundred of your own solutions both ways and compute the share of
correct answers that came from faulty reasoning. That share is the entire
headroom. If it is small, buy outcome labels. If it is large, do NOT jump
straight to human step annotation: impute step labels from the outcomes you
already have, measure again, and buy real ones only for the residue -- which this
listing prices at a few points of soundness and almost nothing on answers.

And keep measuring soundness separately from accuracy, because every plateau in
this listing is invisible in the answer column until you look at the other
one.""")
```

## 9. Practical Example

The task is a chain of six additions. Each step is either correct or wrong, and a wrong step adds
the wrong number. The answer is right when the total is right. That happens when every step is
right, and also when two wrong steps cancel out. Both reward models see a *noisy* reading of each
step and of the final answer, the way a human grader reads messy working. Neither is handed the
answer key.

```
                                    quantity     value
------------------------------------------------------
      chains with every step correct (sound)     26.2%
        chains with the correct final answer     34.9%
        correct answer from an UNSOUND chain      8.7%
           ... as a share of correct answers     25.0%
```

That last number is $\ell$. A quarter of the correct answers came from faulty reasoning, and
outcome supervision labels every one of them positive.

```
                         outcome RM               process RM
 best of n      answer        sound      answer        sound
------------------------------------------------------------
         1       35.3%        27.1%       35.3%        27.1%
         4       55.2%        43.0%       64.7%        51.8%
         8       63.2%        49.4%       71.8%        57.4%
        32       71.8%        56.9%       78.1%        62.9%
```

"Best of n" means you sample n chains and let the reward model pick the one it scores highest.
At best-of-32 the process model leads on both measures: the answer and the soundness. It costs
six times as much annotation per example.

Now take {{cite:uesato2022process}}'s own metric: among the picks whose answer is right, how many
contain a reasoning error? This listing gets $20.7\%$ for the outcome model and $19.5\%$ for the
process model. The paper reports $14.0\%$ falling to $3.4\%$. **The direction reproduces and the
magnitude does not.** The reason is visible in the same run. The process model ranks a correct
step above an incorrect one $83.3\%$ of the time, not every time. A chain's score is its weakest
step ({{eq:process-aggregation}}), so six imperfect readings compound. A process model of this
quality cannot cleanly separate sound chains from lucky ones. PRM800K is $800{,}000$ human
labels; this listing is a ridge fit (a simple regularised linear model) on noisy synthetic ones.
In plain words: how much process supervision helps depends on how good your process model is.
That is the first thing to measure before you budget for one.

The fourth table is the result that decides how the rest of the chapter is framed. The reward
models stay the same. Only the test data changes, so that wrong steps stray further and stop
cancelling:

```
             lucky-answer               outcome RM               process RM
    spread           rate      answer        sound      answer        sound
---------------------------------------------------------------------------
         1           8.6%       68.1%        53.2%       76.0%        62.4%
         2           4.5%       74.3%        66.9%       74.4%        67.1%
         4           2.0%       76.0%        72.2%       73.9%        71.8%
```

As the lucky rate falls from $8.6\%$ to $2.0\%$, the process model's lead on answers goes
$+7.9$, $+0.1$, $-2.1$ points. It *reverses*: at the end the outcome model is ahead.

So the advantage of process supervision is not built into process supervision itself. **It is
proportional to $\ell$.** When a wrong derivation often reaches a right answer, the outcome label
is a badly corrupted stand-in for soundness, and the process label is worth paying for. When that
rarely happens, the outcome label is already very nearly a soundness label. Then paying six times
as much per example buys a slightly worse model. It is worse because the process model's own
noise now dominates, and the outcome signal has stopped being misleading.

The second listing fixes the *label* budget. One process-labelled chain costs six labels. One
outcome-labelled chain costs one.

```
                     chains bought            answer accuracy
    labels     outcome     process      outcome       process
-------------------------------------------------------------
       900         900         150        55.4%        61.6%
      3600        3600         600        64.1%        69.0%
      7200        7200        1200        67.1%        71.7%
     14400       14400        2400        67.2%        74.8%
     28800       28800        4800        67.7%        74.8%
```

I expected a crossover, a point where the winner changes, and there is none. The process signal
leads at every budget tried, even though it buys six times fewer examples throughout.

The reason is in the last two rows. From $7{,}200$ to $28{,}800$ labels, a fourfold increase,
the outcome model improves by $0.6$ points and the process model by $3.1$. **The outcome model
has stopped learning.** It is not a noisier version of the process signal. It is a biased one
({{eq:outcome-signal-bias}}), and more data just estimates the same wrong target more precisely.
The plateau is where the model has fully absorbed a signal that was partly wrong.

On soundness the gap is wider, $+7.3$ points at the largest budget, and it shows no sign of
closing.

Then comes the shortcut, which is the most useful result in practice:

```
                                   answer accuracy                 soundness
    labels      outcome      imputed          real      imputed         real
----------------------------------------------------------------------------
       900        55.4%        67.8%         61.6%        53.9%        49.0%
      7200        67.1%        71.8%         71.7%        57.3%        58.0%
     28800        67.7%        74.3%         74.8%        58.4%        60.5%
```

Imputing step labels from outcomes means marking every step of an answer-correct chain as
correct. It costs one label per chain instead of six. At $900$ labels it beats *both*
alternatives, because it turns the same outcome budget into six times as many training rows. At
$28{,}800$ labels it lands within $0.5$ points of human step labelling on answers, for a sixth of
the price. It gives up $2.1$ points on soundness.

And then the case that shows the shortcut's own bias:

```
                signal     answer   soundness
---------------------------------------------
               outcome      92.5%       88.7%
        process (real)      92.9%       89.8%
     process (imputed)      86.2%       83.2%
```

At `spread=4`, lucky chains are rare. Here outcome and real process supervision come together, as
{{eq:supervision-crossover}} predicts. But the imputed model *drops below both*, to $86.2\%$. The
reason is the second term of {{eq:imputation-error}}. Imputation marks every step of a correct
chain correct, which is now accurate. It also marks every step of an *incorrect* chain incorrect,
which was never accurate. A failed chain usually has one bad step and five good ones, and all six
get marked wrong. When luck is rare, there are more failed chains to mislabel.

This sharpens the advice rather than reversing it. Imputation is a good deal where lucky chains
are common, which is exactly where the outcome signal it replaces is at its worst. It is a bad
deal where lucky chains are rare, because there the outcome signal was already nearly right, and
imputation adds a bias of its own.

## 10. Production Considerations

Measure $\ell$ before you set a budget. Take a few hundred of your own solutions and grade them
both ways. Then compute the share of correct answers that came from faulty reasoning. That one
number is the expected value of process supervision. Every other factor, such as chain length,
answer-space size or model quality, matters only through it.

Plot accuracy against annotation budget on a log scale, for the signal you already have. A
plateau means you are limited by bias, and more outcome labels are wasted money. A curve that
keeps climbing means you are limited by variance, and more outcome labels are the cheapest
improvement you can buy.

Try imputation before you buy human step labels. It uses only the answer key.
{{sec:9-practical-example}} puts it within half a point of real step labels on answers at a high
budget, and *ahead* of everything at a low budget. It also tells you whether what is left over is
worth paying for.

Combine step scores with a minimum or a product, never a mean. A mean lets good steps outvote a
fatal one, which throws away the very property you paid for ({{eq:process-aggregation}}).

Track soundness as a separate metric in production, not only accuracy. Every plateau and every
drop in {{sec:9-practical-example}} shows up larger and earlier in the soundness column than in
the answer column. So a soundness metric is an early warning, even when correct answers are all
you ship.

Be much more careful when the reward model trains the generator than when it only selects. A
biased selector picks bad chains that already exist. A biased training signal produces new ones
({{sec:7-internal-mechanics}}).

## 11. Common Mistakes

**Treating "process supervision is better" as true at any budget.** It is better per *example*.
The real question is always whether it is better per *label* ({{eq:label-budget}}). Both papers
this chapter builds on are careful about which one they measured. Most people who cite them are
not.

**Collecting more outcome labels to fix a plateau.** The plateau is bias. More data will not move
it. {{sec:9-practical-example}} shows a fourfold increase buying just $0.6$ points.

**Reading a correct answer as a correct derivation.** That conclusion is wrong $\ell$ of the time,
and $\ell$ was $25\%$ here. In plain words: one right answer in four came from broken working.

**Using outcome supervision on multiple-choice tasks and expecting soundness.**
{{eq:lucky-rate-model}} says $\ell$ is enormous when the answer space is small. With a four-way
choice, landing on the right answer by luck is normal.

**Averaging step scores.** See {{eq:process-aggregation}}. This is the most common coding mistake
in a process reward model. It quietly turns it into something closer to an outcome model.

**Assuming imputation is always better than outcome labels.** {{eq:imputation-error}} has two
terms. The second one makes imputation *worse* than plain outcome supervision when $\ell$ is
small. It was measured at $-6.3$ points in {{sec:9-practical-example}}.

## 12. Failure Modes

*Silent laundering in a self-training loop.* A {{cite:zelikman2022star}}-style filter keeps
solutions with correct answers. So the share of faulty reasoning in the fine-tuning set is $\ell$,
and it compounds over rounds as the model learns from its own lucky chains. Accuracy looks fine
the whole time while the derivations get worse.

*Reward hacking against a biased selector.* *Reward hacking* means a model finds ways to score
well without doing the task properly. When the reward model trains the generator,
{{eq:outcome-signal-bias}}'s indifference between sound and lucky chains becomes something to
optimise. The generator will find lucky-chain strategies that no evaluation set contains.

*Annotation drift on step labels.* "Is this step correct?" is not fully defined for steps that are
valid on their own but follow an earlier error. Different annotators decide it differently. The
resulting reward model then changes character without anyone changing the code.

*Process models that are worse than their per-step accuracy suggests.* Taking the minimum over
$k$ steps compounds the model's worst case. {{sec:9-practical-example}}'s $83.3\%$ per-step
ranking accuracy produces a much weaker signal at the level of whole chains.

*Imputation in the wrong regime.* Using the free shortcut on a task with a small $\ell$ makes
things worse than doing nothing. People will then report it as "the PRM didn't help" (PRM means
process reward model).

## 13. Alternatives

**A real verifier.** Some tasks have a check you can run: tests, a type checker, a proof assistant
(software that checks a formal proof), or a solver. Then you do not need a learned reward model at
all, and $q$, the verifier's quality, goes to $1$ in {{ch:rsn-test-time-compute}}'s terms. Where
this is available, it beats everything in this chapter. It is the subject of
{{ch:rsn-tool-assisted}}.

**Outcome-only, honestly.** If $\ell$ is small and your product only uses the answer, outcome
supervision is cheaper. At the same budget it can even be better ({{sec:9-practical-example}},
`spread=4`). Do not buy soundness you do not need.

**Imputed step labels.** This is {{cite:zelikman2022star}}'s labelling rule, priced above. It is
the right first move whenever $\ell$ is large.

**Model-generated step labels.** Have a strong model grade the steps instead of a human. This is
cheaper. But it brings back the correlation problem from {{ch:rsn-self-consistency}} if the grader
comes from the same family as the generator: they tend to make the same mistakes. Measure the
covariance (how much their errors move together) before you trust it.

**Monte-Carlo step values.** Estimate a step's quality by how often answers continued from that
step reach a correct result. (*Monte-Carlo* means estimating something by random sampling.) This
needs only outcomes, yet produces a step-level signal. The cost is many rollouts (sampled
continuations) per step. It is the main practical route to process supervision without human
labels. It inherits $\ell$ in its own way, though: a step that often leads to *lucky* answers
scores well.

## 14. Evaluation

Report soundness and accuracy as two separate numbers. Everything interesting in this chapter is
invisible in accuracy alone, and the gap between the two numbers is just $\ell$ said another way.

Measure the reward model's per-step ranking accuracy separately from the chain score it produces.
{{sec:9-practical-example}} shows a big distance between the two. Only the first tells you
whether your reward model is good.

Sweep the annotation budget (try several sizes) and look at the *shape* of the curve. A plateau
diagnoses bias, and you can get it from data you already have.

Evaluate under a shifted error distribution, if you can build one: test data where the
generator's mistakes look different from the training data. Two reward models that agree on
normal data can swap places under shift ({{sec:9-practical-example}}'s fourth table). Which one
you want depends on how stable your generator's failure patterns are.

And for any self-training loop, report the soundness of the *training set* it is building up, not
just the accuracy of the model it produces.

## 15. Advanced Concepts

**Process supervision without annotation.** Monte-Carlo estimates of step value turn outcome
labels into a step-level signal automatically. You roll out completions from each prefix (the
chain so far) and score them by outcome. This is how most large-scale process reward models are
now built. Its bias is inherited from $\ell$, not removed: a step that leads to lucky answers is
scored well. {{maturity:MATURE}} as a technique, but under-analysed as a statistical object.

**Verifiable rewards.** {{cite:deepseek2025r1}}'s training signal is a checker, not a model. That
sets $\ell = 0$ by construction for whatever property is checked. The open question is what
fraction of tasks allow such a checker. The frontier is extending it beyond code and mathematics.

**The generator/verifier gap.** Everything in {{part:16}} assumes that checking an answer is
easier than producing one. Where that holds, the whole test-time-compute approach works. Where it
does not, it all fails: open-ended writing, judgement calls, and most of what production systems
actually do. Measuring that gap task by task, instead of assuming it, is the
{{maturity:RESEARCH FRONTIER}} question underneath this part.

**Step granularity as a hyperparameter.** What counts as "a step" changes both $k$ and the
labelling cost, and therefore both sides of {{eq:supervision-crossover}}. (A *hyperparameter* is a
setting you choose rather than learn.) Coarser steps are cheaper to label but give a weaker
signal. Nobody tunes this, even though you directly can.

## 16. Connection to Previous Chapters

{{ch:rsn-test-time-compute}} showed that a verifier turns coverage (having a right answer
somewhere among your samples) into accuracy, and that its value grows with the sampling budget.
This chapter is about how that verifier is built. It adds one constraint: the *signal* used to
build it can be biased in a way that no amount of data fixes.

{{ch:rsn-self-consistency}} showed that a critic's error structure matters more than its accuracy.
The same lesson appears here as bias versus variance. A reward model's overall accuracy does not
tell you what it selects for. The outcome-supervised model in {{sec:9-practical-example}} is a
good model of the wrong thing.

{{ch:rsn-cot}}'s compounding result is why $\ell > 0$ at all. Many separate chances to make an
error are also many chances for errors to cancel. Its faithfulness result (whether a stated
explanation matches how the model really got its answer) is the same effect at the level of an
explanation rather than a derivation.

Ahead: {{ch:rsn-tool-assisted}} is the case where the verifier is a program you can run, and
$\ell$ is zero by construction. That is why it is the chapter where things work.
{{ch:rsn-benchmarks}} returns to measurement with $\ell$ in hand, because a benchmark that scores
only answers suffers from exactly this bias.

## 17. Exercises

1. Change `K` in the first listing from 3 to 12. Plot the measured lucky-chain rate against it.
   Compare the shape with {{eq:lucky-rate-model}}.

2. Shrink the answer space by taking the total modulo 4 (the remainder after dividing by 4). This
   imitates a multiple-choice task. Before running it, predict what happens to $\ell$ and to the
   two reward models.

3. Replace the minimum in {{eq:process-aggregation}} with a mean and run again. Explain the result
   in one sentence.

4. In the second listing, find the label budget at which imputation stops beating real step
   labels on answers. Explain which term of {{eq:imputation-error}} is responsible.

5. Implement the Monte-Carlo step-value estimator described in {{sec:15-advanced-concepts}}: score
   a step by how often completions from it reach the right outcome. Compare its cost and quality
   with both signals here.

6. Build a version where the reward model *trains* the generator instead of selecting from it.
   Measure how the lucky-chain rate changes over rounds.

## 18. Interview Questions

1. Your model gets 80% on a maths benchmark. What does that tell you about whether its
   derivations are correct?

2. You double your outcome-label budget and accuracy does not move. What do you conclude, and what
   do you do next?

3. When is outcome supervision *better* than process supervision, and not just cheaper?

4. Why is averaging step scores the wrong way to score a chain?

5. You cannot afford step-level labels. What would you do instead? In which situation would your
   substitute make things worse?

6. A colleague proposes a self-training loop that fine-tunes on every solution that reached the
   correct answer. What would you monitor?

## 19. Research Questions

1. Can you estimate $\ell$ without grading steps? For example, from the shape of the answer
   distribution, or from how much independently sampled derivations agree?

2. Monte-Carlo step values inherit $\ell$ through their outcome signal. Is there a step signal
   that needs no human labels and does not inherit it?

3. What is the right definition of a "correct step" when the step is valid on its own but follows
   an earlier error? Does that choice measurably change how well the reward model selects later?

4. Step granularity affects both sides of {{eq:supervision-crossover}}. Is there a best
   granularity, and can you predict it from the task?

5. For which kinds of task does checking stay easier than generating as models get more capable?
   If that gap closes, the whole verification-centred approach of {{part:16}} closes with it.

## 20. Chapter Summary

The two supervision signals differ in cost by a factor of $k$. The choice between them turns on
one number: $\ell$, the share of correct answers that came from faulty reasoning
({{eq:lucky-chain}}). It was $25\%$ in {{sec:9-practical-example}}. It grows with chain length,
and it is enormous when the answer space is small.

Outcome supervision gives the same expected score to a sound chain and a lucky one, by
construction ({{eq:outcome-signal-bias}}). That makes it a *biased* signal rather than a noisy
one, and you can measure the consequence. Four times as many outcome labels moved accuracy by
$0.6$ points, while the same increase in process labels moved it by $3.1$. The outcome model
plateaus because it has learned everything its signal contains.

At equal *label* budget, not equal examples, process supervision led at every budget tried, even
though it bought six times fewer examples. But lower the lucky-chain rate from $8.6\%$ to
$2.0\%$, and the advantage reverses to $-2.1$ points. **The value of process supervision is
proportional to $\ell$.** This reconciles {{cite:uesato2022process}}'s finding on short GSM8K
derivations with {{cite:lightman2023verify}}'s finding on long MATH ones. They are the two ends of
the same table.

The free shortcut is imputing step labels from outcomes, the rule inside
{{cite:zelikman2022star}}'s loop. It came within $0.5$ points of human step labels on answers at a
high budget, and it beat everything at a low budget. It also *lost* $6.3$ points to plain outcome
supervision when lucky chains were rare. That is because its second error term
({{eq:imputation-error}}) marks the five good steps of a failed chain as wrong. It helps where the
outcome signal is worst and hurts where the outcome signal is fine.

One caveat runs throughout. This listing reproduced the *direction* of
{{cite:uesato2022process}}'s reasoning-error result, but not its size: $20.7\%$ against $19.5\%$,
where they report $14.0\%$ against $3.4\%$. The reason is that its process model ranks steps
correctly only $83.3\%$ of the time. How much process supervision buys you depends on how good
your process model is.

So, in short: measure $\ell$; plot accuracy against budget and look for the plateau; try
imputation before buying human labels; combine step scores with a minimum; and track soundness
separately from accuracy.

## 21. Further Reading

Read {{cite:uesato2022process}} and {{cite:lightman2023verify}} together, in that order. The first
is the careful comparison. It contains the finding that outcome supervision is competitive on
final answers at lower cost. The second is the large-scale result pointing the other way. This
chapter's claim is that they are the same finding at two different values of $\ell$.

{{cite:zelikman2022star}} is short. Read it for the rationalisation trick as much as for the
loop. Writing a rationale *backwards* from the known answer is how hard problems stay in the
training set. It is also where the laundering risk is highest.

{{cite:cobbe2021gsm8k}} is where the idea of a verifier plus sampling began. It is the baseline
that both later papers measure against.

Read {{cite:deepseek2025r1}} to see what happens when the reward is a checker rather than a model.
That is the escape from everything in this chapter, and the bridge to {{ch:rsn-tool-assisted}}.
