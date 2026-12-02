---
id: rsn-self-consistency
number: 149
part: XVI
tier: full
status: draft
requires: [coverage-selection-decomposition, systematic-versus-random-error,
           per-step-error-compounding]
provides: [path-marginalisation, self-consistency-temperature,
           weighted-self-consistency, verifier-argmax-gaming,
           critic-error-correlation, reflection-is-voting,
           critic-operating-point]
citations: [wang2023selfconsistency, huang2024selfcorrect, madaan2023selfrefine,
            cobbe2021gsm8k, lightman2023verify, brown2024monkeys,
            snell2024testtime, yao2023tot]
---

## 1. Learning Objectives

By the end of this chapter you will be able to:

- State what *self-consistency* actually computes. Self-consistency means sampling several
  answers and keeping the most common one. You will also say why it differs from *greedy
  decoding*, where the model always picks its single most likely next token.
- Set the sampling *temperature* (the setting that controls how random the output is) for
  combining many answers, rather than for a single answer. You will also know which signal tells
  you it is set too high.
- Choose between three ways of picking an answer: counting votes, taking the answer a
  *verifier* (a checker) scores highest, and weighting votes by verifier score. You will base the
  choice on a measured property of your verifier.
- Explain why picking the highest-scored sample gets *worse* as the pool of samples grows.
- Predict whether a *reflection loop* (the model criticising and revising its own answer) will
  help. You will do this by measuring one thing about your critic that is not its accuracy.

## 2. Why This Matters

{{ch:rsn-test-time-compute}} put limits on two things and left a gap between them. *Coverage* is
what sampling produces: the chance that a correct answer is somewhere in your pool of samples.
*Selection* is how much of that you recover by picking one answer. This chapter is about the two
selectors people actually reach for in practice: *voting* and *self-criticism*. It is also about a
result that links the two more tightly than either body of research suggests.

The first selector is not controversial, and it is widely used.
{{cite:wang2023selfconsistency}} sample several *reasoning paths* (step-by-step solutions) and
keep the most frequent answer, and it works. What fewer people understand is *why* it works. The
answer is narrow enough to act on. Greedy decoding follows the single most likely reasoning path.
Voting returns the answer with the most *total* probability behind it, added up over all paths.
Those two differ whenever the correct answer can be reached by several paths and the single most
likely path is not one of them. That is a difference between *argmax* (taking the biggest single
item) and *sum* (adding items up), and nothing more. There is no extra thinking, no error
correction, and no second look.

The consequence people miss follows straight away. Self-consistency does not just sit on top of
your *decoding configuration* (your settings for how text is generated). It *changes what the
right configuration is*. At temperature zero, every sample in the pool is the same answer, so
voting is exactly greedy decoding. {{sec:9-practical-example}} measures a system whose
single-sample accuracy is best at temperature 0 but whose vote is best at 1.5. At 1.5, the
single-sample accuracy has fallen by twelve points.

The second technique is *reflection*, and its research contains a genuine disagreement worth
settling. {{cite:madaan2023selfrefine}} report roughly $20\%$ *absolute* average improvement
(twenty percentage points, not twenty percent of the old score). They got it from a single model
acting as generator, critic and reviser, across seven tasks. {{cite:huang2024selfcorrect}} report
that *intrinsic* self-correction (the model fixing itself with no outside help) does not improve
reasoning, and often makes it worse. Correction with *external feedback* (help from outside the
model) does help. Both are careful papers.

The answer is not that one of them is wrong. And it is not about how good the critic is.
{{sec:9-practical-example}} builds two critics with *identical confusion matrices*. A confusion
matrix is a table of how often a judge says "yes" and "no" to right and wrong answers. So both
critics accept correct answers at the same rate and catch wrong ones at the same rate. Yet they
get different outcomes. The reason is that one of them is wrong about the same problems the
solver is wrong about. The section also measures where the self-critic fails. On problems whose
*modal* answer (most common answer) is wrong, it accepts a correct proposal only $10.6\%$ of the
time. Where it matters, it is not just unhelpful. It is backwards.

That leads to the chapter's most useful result. Reflection against your own judgement settles on
your own modal answer. That is the same thing voting returns. Reflection just gets there one step
at a time, instead of in one parallel batch. The measured numbers are $36.5\%$ and $36.8\%$: in
plain words, the two methods tie.

## 3. Prerequisites

You need the split into coverage and selection from {{ch:rsn-test-time-compute}}. In particular,
you need its result that a majority vote converges to the generator's *mode* (the answer it gives
most often). This chapter measures what that mode is worth, when it beats greedy decoding, and
what else you can do with the same pool.

You need that chapter's distinction between *systematic* error (the same mistake again and again)
and *unsystematic* error (random, scattered mistakes). It comes back here as a property of the
*critic* rather than of the generator. And it turns out to be the factor that decides whether
reflection is worth anything.

From {{ch:rsn-cot}}, the compounding result gives the per-sample success rates that these ways of
combining answers work on. Its *faithfulness* result (a model's stated reasoning need not match
what it really computed) is the reason {{sec:7-internal-mechanics}} treats a model's judgement of
its own answer as a special case, not as an ordinary verifier.

We assume you know sampling and temperature from {{part:8}}. That means what a *softmax
temperature* does to a probability distribution, and what happens at its extremes. (Low
temperature makes the model nearly always pick its top choice. High temperature spreads its
choices out.)

## 4. Intuitive Explanation

Start with what self-consistency is competing against. The comparison is the whole explanation.

Greedy decoding takes the most likely next token at each step. Over a whole reasoning chain, this
roughly follows the single most probable *path* through the model's distribution. It is one
route, chosen because it looks best at every fork in the road.

Now suppose there are several different ways to reach the right answer. Say there are three
different valid approaches to a problem, each one moderately likely. And suppose there is one
tempting wrong approach that is more likely than any one of the three on its own. Greedy decoding
takes the wrong one, because it is the single most probable path. And it will take it every time,
with confidence.

But add the three correct routes together, and they carry more *probability mass* (total
probability) than the wrong one. If you sample many paths and count *answers* rather than paths,
the correct answer wins. It wins because its support was spread across several routes. Any
method that only ever looks at one route cannot see that. In plain words: imagine an election
where one candidate leads every single polling station, but a rival who comes second everywhere
wins the national total.

That is self-consistency. It changes what you are maximising. You move from
$\max_{\text{path}}$ to $\max_{\text{answer}} \sum_{\text{paths to it}}$. In words: instead of
the best single path, you take the answer with the largest total over all the paths that lead to
it. This is called *marginalisation* (summing over the details you do not care about). It is the
reason the technique is worth its cost.

Notice what this account does *not* say. It does not say the model thinks harder, or checks
itself, or catches its own errors. Nothing in the procedure asks the model to judge anything. That
will matter a great deal in the second half of the chapter. The other technique, reflection, does
ask the model to judge, and that is where the difficulty lives.

Two things follow from the mechanism.

**Diversity is a required ingredient, and it is not free.** With no diversity there are no
alternative paths, and the vote is just greedy decoding. With too much, the chains *derail*. The
samples stop being alternative valid routes and become incoherent, and each derailed chain lands on
its own unique wrong answer. So there is a temperature that is right for voting. It is higher than
the one that is right for a single answer. And it is not the same setting you tuned for
single-sample quality.

**The vote is not the only thing you can do with a pool.** If you have a verifier, you can pick
the highest-scoring sample instead of the most frequent one. This looks strictly better, but it is
not. The reason is worth taking to heart. Choosing the maximum of $40$ noisy scores is an
*extreme-value problem*: a question about the largest of many random numbers. With an imperfect
verifier, the top score more and more often belongs to whichever *wrong* sample got the luckiest
random draw. And the effect gets worse as the pool grows. {{sec:9-practical-example}} measures the
accuracy of this "pick the top score" rule *falling* as diversity rises, while coverage stays flat.
The fix is not to throw away the verifier. It is to combine the two signals. Add up the scores
for each distinct answer. Then a single lucky score has to outweigh the combined support of an
answer that several samples reached.

Now reflection. The idea is to ask the model to look at its own answer, criticise it, and try
again. It feels natural, it is cheap to build, and it is in nearly every *agent framework*
(software for building AI systems that take actions in steps).

Here is the problem. It is built into the setup; it is not a question of skill. The critic's
judgement comes from the same probability distribution that produced the answer. Ask "is this
right?", and what the model can actually compute is closer to "is this what I would say?". On a
problem where the model's *consensus* (its most common answer) is correct, those two questions
have the same answer, and the critic is useful. On a problem where the consensus is *wrong*, the
critic will confirm the wrong answer and reject the occasional correct one. And those are exactly
the problems you were hoping to fix.

So the critic is least useful exactly where you need it most. Making the critic "better" does not
change that. "Better", as usually measured, means better on the average problem.

This is why an independent critic of *identical measured quality* does better. And it is why an
*executable* check (one that runs code or tests) does better still. The property that matters is
not accuracy. It is *where* the errors fall. In plain words: a second opinion only helps if it
comes from someone who does not share your blind spots.

## 5. Formal Explanation

Let $z$ be a *latent* (hidden) reasoning path, and let $y = a(z)$ be the answer it produces.
The model defines $p(z \mid x)$, the probability of each path given the question. Greedy decoding
approximates:

$$\hat{y}_{\text{greedy}} = a\Big(\arg\max_{z} \; p(z \mid x)\Big)$$ (eq:greedy-maximises-paths)

In plain words: find the single most likely path, then read off its answer.

Self-consistency draws samples $z_1, \ldots, z_n \sim p(z \mid x)$ and returns:

$$\hat{y}_{\text{SC}} = \arg\max_{y} \; \sum_{i} \mathbb{1}[a(z_i) = y] \;\;\xrightarrow{\;n\to\infty\;}\;\; \arg\max_{y} \sum_{z : a(z) = y} p(z \mid x)$$ (eq:marginalise-over-paths)

In plain words: count how many samples give each answer, and take the answer with the most votes.
As the number of samples grows, this becomes the answer with the largest total probability, added
up over every path that leads to it.

The two agree only when the most likely path leads to the answer with the most total probability.
They differ whenever the correct answer is *many-to-one* in paths (many paths lead to it) and the
leading wrong answer is not. That is the ordinary case for problems with several valid ways to
solve them.

Temperature enters through $p_\tau(z \mid x) \propto p(z \mid x)^{1/\tau}$. Two extremes mark the
edges of the useful range. As $\tau \to 0$ the distribution collapses onto its mode. Every sample
is then the same path, and {{eq:marginalise-over-paths}} reduces to
{{eq:greedy-maximises-paths}}. As $\tau$ grows, probability spreads to paths that were never
plausible. In a real generator these are *derailed* chains, and each one lands on its own answer
rather than joining a group.

Model that as a *mixture*. With probability $d(\tau)$ a sample is derailed and produces a unique
wrong answer. Otherwise it draws from the *tempered* route distribution (the distribution after
temperature is applied). Expected vote accuracy is then:

$$A_{\text{SC}}(\tau) = \Pr\Big[\,(1 - d(\tau))\,p_\tau(\text{correct}) \;>\; \max_{y \neq \text{correct}} (1 - d(\tau))\,p_\tau(y)\,\Big]$$ (eq:diversity-accuracy-tradeoff)

In plain words: the vote is right when the correct answer's share, after removing derailed
samples, beats the share of every wrong answer. Here $p_\tau(\text{correct})$ generally rises with
$\tau$, starting from its greedy value, and $d(\tau)$ rises too. Their product has an *interior
optimum*: a best point somewhere in the middle, not at either end. And here is the part you can
act on. That best point is *not* at the $\tau$ that maximises single-sample accuracy. Single-sample
accuracy falls steadily with $\tau$ from the very start.

Now add a verifier that gives each sample a score $s_i$. There are three selection rules:

$$\hat{y}_{\text{vote}} = \arg\max_{y} \sum_i \mathbb{1}[y_i = y], \qquad
\hat{y}_{\text{argmax}} = y_{\arg\max_i s_i}, \qquad
\hat{y}_{\text{wt}} = \arg\max_{y} \sum_{i : y_i = y} w(s_i)$$ (eq:three-selection-rules)

From left to right: count the votes; take the single top-scoring sample; or add up a weight for
each answer based on its samples' scores. The middle rule has a failure mode the other two do not.
Suppose correct samples get scores drawn from $\mathcal{N}(\mu, 1)$, and incorrect ones from
$\mathcal{N}(0, 1)$. (That is, normal bell curves, with correct samples shifted up by mu.) Suppose
the pool holds $k$ incorrect samples. Then the largest incorrect score grows like
$\sqrt{2 \ln k}$. So argmax is reliable only while:

$$\mu \;\gtrsim\; \sqrt{2 \ln k}$$ (eq:argmax-extreme-value)

The right-hand side grows with the pool. **Selecting the maximum of an imperfect score over a
growing candidate set optimises against the scorer's errors.** And the pressure grows with the
very budget the verifier was brought in to use. In plain words: the more lottery tickets the wrong
answers get, the more likely one of them hits a lucky high score. Weighted voting (the right-hand
rule in {{eq:three-selection-rules}}) is protected from this. A single lucky score must overcome
an answer's combined support.

For reflection, model a critic as a yes-or-no judgement $c(x, y) \in
\{\text{accept}, \text{reject}\}$. Describe it not by its accuracy but by its two *conditional
rates* (rates measured separately for right and wrong answers):

$$\alpha = \Pr[\,c = \text{accept} \mid y \text{ correct}\,], \qquad \beta = \Pr[\,c = \text{reject} \mid y \text{ wrong}\,]$$ (eq:critic-operating-point)

Here alpha is the chance the critic accepts a correct answer, and beta is the chance it rejects a
wrong one. Accuracy mixes $\alpha$ and $\beta$ together, weighted by the *base rate* (how often
answers are right in the first place). So two critics with equal accuracy can sit at completely
different *operating points* (pairs of alpha and beta). That is why {{sec:9-practical-example}}
matches the full pair, not just the single summary number.

The self-critic's defining property is that $\alpha$ and $\beta$ *depend on the problem*. In
particular, they depend on whether the model's own mode is correct:

$$\alpha(x) \approx \Pr\big[\text{mode}(x) \text{ is correct}\big] \cdot \text{high} \;+\; \big(1 - \Pr[\cdot]\big) \cdot \text{low}$$ (eq:correlated-critic)

In plain words: the self-critic accepts correct answers at a high rate when its own most common
answer is right, and at a low rate when it is wrong. This happens because the only operation it
can really perform is "would I produce this again?". Where the mode is correct, that is a good
stand-in for correctness. Where the mode is wrong, it is a good stand-in for the wrong answer.

This gives the chapter's structural result. Take a revision loop that regenerates the answer
*conditioned on* the critique (that is, with the critique in view). It moves the answer toward the
critic's preferred answer. For a self-critic, that preference is the model's own mode. So the loop's
*fixed point* (where it settles and stops changing) is:

$$\hat{y}_{\text{reflect}} \;\to\; \arg\max_{y} \; p(y \mid x) \;=\; \hat{y}_{\text{SC}}$$ (eq:reflection-is-voting)

**Intrinsic reflection converges to self-consistency.** It gets there one step at a time and at
higher cost, and it cannot do better. No information enters the loop that was not already in the
distribution being sampled. In plain words: talking to yourself cannot tell you anything you did
not already know.

## 6. Mathematical Foundation

{{eq:reflection-is-voting}} is the claim everything rests on, so it is worth being precise about
where it applies.

It holds when the revision is a regeneration conditioned on the critique, and the critique comes
from the same distribution. It does *not* hold when the critic has information the generator
lacks. Examples are a tool result, a retrieved document, or a second model. Then the loop's fixed
point is a distribution that the generator alone does not define. That is the formal meaning of
{{cite:huang2024selfcorrect}}'s split between intrinsic self-correction and correction with
external feedback. The first has a fixed point inside the model. The second does not.

It also does not limit {{cite:madaan2023selfrefine}}'s results. The reason is worth stating,
because the two papers are usually presented as contradicting each other. Several of Self-Refine's
seven tasks are *generation* tasks: dialogue responses, code readability, and rewriting text for
*sentiment* (emotional tone). For these, the goal is not a single correct answer. It is a quality
the model can honestly judge more easily than it can produce. Noticing that a reply is curt is not
the same computation as writing a reply that is not curt. Where recognising is easier than
generating, the correlation in {{eq:correlated-critic}} is weak, and reflection has real room to
help. Where the goal is *correctness* on a reasoning problem, recognising and generating are the
same computation, and reflection has no such room.

So the two findings fit together, and you can check the boundary in advance. Ask whether your
critic is doing a different computation from your generator. If it is not, expect
{{eq:reflection-is-voting}}.

Now the value of an independent critic, with numbers. Let the solver be wrong with probability
$e_s$, and the critic be wrong with probability $e_c$ on the same judgement. If their errors are
independent, the chance that both fail on a given problem is $e_s e_c$. If their errors are
perfectly correlated, it is $\min(e_s, e_c)$. The loop's benefit grows with the share of problems
where the solver is wrong and the critic is right:

$$\text{recoverable} = \Pr[\text{solver wrong} \wedge \text{critic right}] = e_s(1 - e_c) - \text{Cov}$$ (eq:recoverable-mass)

where $\text{Cov}$ is the *covariance* of the two error indicators: a measure of how much the two
tend to be wrong at the same time. For a self-critic, that covariance is close to its maximum. That
pushes the recoverable share toward zero *without changing either error rate on its own*. This is
why matching confusion matrices in {{sec:9-practical-example}} isolates exactly the right thing.
The individual error rates are equal by design, so the whole measured difference is
$\text{Cov}$.

One consequence is worth drawing out, because it goes against a common instinct. Since
{{eq:recoverable-mass}} is driven by covariance rather than by $e_c$, a *worse* critic that is
wrong in different places can beat a better critic that is wrong in the same places. Adding a weak
second model to an *ensemble* (a group of models whose outputs are combined) can beat improving
your first one. The measurement that tells you which to do is the covariance, not the accuracy.

## 7. Internal Mechanics

### 7.1 Why answer extraction is part of the method

{{eq:marginalise-over-paths}} counts how many answers are *equal*. So deciding *what counts as the
same answer* is a design choice, and it changes the result.

Numeric answers need *normalisation* (converting to one standard form). $0.5$, $1/2$, and "one
half" are one answer. Free-form answers may have no useful notion of equality at all. That is why
self-consistency is reported almost only on tasks with short, standard answers. If your test for
"same answer" is too strict, every sample forms its own group, so voting turns into picking a
random sample. If it is too loose, different answers merge together and the vote becomes
meaningless.

This is a real limit on where voting applies, not a minor coding detail. Voting needs a space of
answers in which "the same answer" can be decided. The tasks where {{cite:sprague2024tocot}} found
chain-of-thought helping are largely the same tasks where that is true. That is not a coincidence:
both properties come from the answer being *symbolic* (a number, a letter, a formula).

### 7.2 The vote is over answers, not over reasoning

Nothing in {{eq:marginalise-over-paths}} looks at the chains themselves. Two samples that reach the
same answer by completely different arguments count as agreeing. Two samples with almost identical
correct reasoning, but one arithmetic slip apart, count as disagreeing.

That is usually the right behaviour. It is exactly why voting is immune to the correlation problem
that ruins reflection. Voting never asks the model to judge anything, so there is no second
judgement that could be correlated with the first. Voting fails in a different way: it fails when
the mode is wrong ({{ch:rsn-test-time-compute}}). The two failure modes do not stack on top of
each other, and that is the argument for using both.

### 7.3 Agreement is not confidence

People often log the vote's *margin* (how far the winning answer is ahead) as a confidence signal.
It is *calibrated* (it matches the real chance of being right) only under the same condition that
makes voting work at all. When errors are unsystematic, a wide margin means the probability is
concentrated on one answer, and that answer is usually correct. When errors are systematic, the
margin is widest exactly where the model is confidently wrong. And the margin *grows* with the
sample budget.

So agreement measures how *concentrated* the generator is, not how *correct* it is. Using it as a
confidence score carries over every property of the error distribution. If you use it to route or
*escalate* requests (send them on to a person or a stronger system), calibrate it against known
correct answers on your own task. Do not assume that a bigger margin always means a better answer.

### 7.4 What the model can actually compute about its own answer

{{ch:rsn-cot}} showed that a model's stated reasoning and its answer are outputs with separate
training goals and nothing tying them together. The same argument applies to a model's judgement
of its own answer, with an extra twist.

When you ask "is this correct?", the only computation available is a *forward pass* (one run of
the model) over the question and the candidate answer. There is no answer key inside the model to
look up. There is no separate part for checking. The same weights that produced the answer produce
the judgement. What the judgement can express is how well the candidate fits what the model itself
would generate. That is {{eq:correlated-critic}}.

This also explains why *asking more sceptically* does not fix it. Raising the bar moves the critic
along its own $\alpha$–$\beta$ curve. It accepts fewer correct answers as it rejects more wrong
ones. But it does not change *which* problems the critic is wrong about. {{sec:9-practical-example}}
sweeps that bar. It finds the critic's overall accuracy improving from $42.7\%$ to $69.0\%$, while
the loop's benefit does not improve at all.

### 7.5 Cost

Self-consistency is $n$ independent generations: one *prefill* (reading the prompt once) and
$n$ decodes, all batched together. On real serving hardware that is much cheaper than
$n\times$ ({{part:15}}).

Reflection is *sequential*. Each round is generate, then critique, then revise, and each step
depends on the last. So $r$ rounds means at least $2r$ back-and-forth trips, one after another, and
none of them can be batched together. For a fixed budget, reflection buys far fewer samples than
voting does. And {{eq:reflection-is-voting}} says its ceiling is the vote's answer anyway. That
combination is the practical case against intrinsic reflection. It is the more expensive way to
compute the same thing.

## 8. Implementation

There are two listings. The first isolates the mechanism behind self-consistency. Then it compares
three ways of turning a pool into one answer. The second adds a revision loop. It measures the
difference between a critic that is wrong in other places and one that is wrong in the same places
as the solver, while keeping the critic's quality exactly the same.

```python {tier=A name=self-consistency-mechanism}
"""Why self-consistency works, and what it is actually doing.

cite:wang2023selfconsistency's account is precise and worth taking literally:
sampling several reasoning paths and keeping the most frequent ANSWER
marginalises over the paths. Greedy decoding follows the single most likely
PATH, and those are different objects -- the most likely path need not lead to
the answer with the most total probability behind it, because many paths can
reach one answer while each wrong answer is reached by few.

This listing measures that gap directly (eq:marginalise-over-paths). Each problem
gets a set of latent routes with random weights; some fraction of them reach the
correct answer and the rest reach wrong ones, with some wrong answers reachable
by more than one route. Nothing is hand-tuned: the routes and their weights are
drawn, and greedy and voting are then compared on whatever population results.

Then it asks what else you can do with the same pool once a verifier is
available, and how each rule behaves when the verifier is bad.
"""
import numpy as np
from collections import Counter

rng = np.random.default_rng(733)

N_PROB = 6000
R = 12                      # latent routes per problem
NS = 40                     # samples per problem
P_CORRECT_ROUTE = 0.30      # chance a given route reaches the right answer

# Per-problem route structure. `route_ans[i, r]` is the answer route r produces:
# 0 means the correct answer, and positive integers are distinct wrong answers.
# Wrong routes are grouped, so several routes can share one wrong answer -- which
# is what makes a wrong answer competitive in a vote.
logits = rng.normal(size=(N_PROB, R))
is_correct = rng.random((N_PROB, R)) < P_CORRECT_ROUTE
wrong_group = rng.integers(1, 5, size=(N_PROB, R))       # 4 wrong answers
route_ans = np.where(is_correct, 0, wrong_group)


def derail_rate(tau):
    """Higher temperature also breaks chains outright. A derailed sample leaves
    the route set entirely and produces its own unique wrong answer, so derailed
    samples never form a bloc -- which is what an incoherent chain looks like."""
    return 1.0 - np.exp(-0.35 * tau)


def sample_pool(tau):
    """Sample NS routes per problem from softmax(logits / tau) and record the
    answer each one reaches. tau -> 0 is greedy decoding."""
    if tau <= 1e-6:
        best = logits.argmax(1)
        out = np.repeat(route_ans[np.arange(N_PROB), best][:, None], NS, 1)
        return out
    z = logits / tau
    z = z - z.max(1, keepdims=True)
    p = np.exp(z)
    p /= p.sum(1, keepdims=True)
    c = p.cumsum(1)
    u = rng.random((N_PROB, NS))
    idx = (u[:, :, None] > c[:, None, :]).sum(2).clip(0, R - 1)
    out = np.take_along_axis(route_ans, idx, axis=1)
    d = rng.random((N_PROB, NS)) < derail_rate(tau)
    uniq = 100 + np.arange(N_PROB * NS).reshape(N_PROB, NS)
    return np.where(d, uniq, out)


def vote(row):
    return Counter(row.tolist()).most_common(1)[0][0]


def scores(row, mu):
    """A verifier with a REAL error rate. Correct samples draw N(mu, 1) and
    incorrect ones N(0, 1). Unlike a verifier that merely fails to notice
    correct answers, this one produces FALSE POSITIVES -- some wrong sample
    scores high by chance -- which is what makes selecting over a large pool
    hazardous. mu = 0 is a useless verifier; the ranking accuracy it implies is
    measured below rather than assumed."""
    return rng.normal(size=len(row)) + mu * (row == 0)


def ranking_accuracy(mu, n=200000):
    """The verifier's own quality, measured: how often does it score a random
    correct sample above a random incorrect one?"""
    a = rng.normal(size=n) + mu
    b = rng.normal(size=n)
    return float(np.mean(a > b))


def agg_argmax(row, mu):
    return int(row[int(np.argmax(scores(row, mu)))])


def agg_weighted(row, mu):
    """Weighted self-consistency: total each distinct answer's verifier score
    rather than counting samples or trusting a single top score."""
    s = scores(row, mu)
    e = np.exp(s - s.max())          # softmax weights, so one huge score cannot
    e /= e.sum()                     # outvote a well-supported answer outright
    tot = {}
    for a, w in zip(row.tolist(), e.tolist()):
        tot[a] = tot.get(a, 0.0) + w
    return max(tot.items(), key=lambda kv: kv[1])[0]


TAUS = [0.0, 0.15, 0.3, 0.5, 0.75, 1.0, 1.5, 2.5]
MUS = [0.0, 0.4, 0.8, 1.4, 2.2, 4.0]
MU = 0.8            # the verifier used in the second table
TAU_STUDY = 1.5     # where coverage peaks; the third table is run here
Q = ranking_accuracy(MU)

print(f"{N_PROB} problems, {R} latent routes each, pools of {NS} samples.")
print(f"A route reaches the correct answer with probability {P_CORRECT_ROUTE:.0%};")
print("wrong routes are grouped onto 4 distinct wrong answers, so a wrong answer")
print("can be reached several ways too. tau is the sampling temperature.")
print()
print(f"{'tau':>7}{'single sample':>16}{'coverage':>11}{'majority vote':>16}")
print("-" * 50)

pools, single, cov, vt = {}, {}, {}, {}
for tau in TAUS:
    P = sample_pool(tau)
    pools[tau] = P
    single[tau] = float(np.mean(P[:, 0] == 0))
    cov[tau] = float(np.mean((P == 0).any(1)))
    vt[tau] = float(np.mean(np.array([vote(P[i]) for i in range(N_PROB)]) == 0))
    print(f"{tau:>7.2f}{single[tau]:>16.1%}{cov[tau]:>11.1%}{vt[tau]:>16.1%}")

best_tau = max(TAUS, key=lambda t: vt[t])
best_single = max(TAUS, key=lambda t: single[t])

print()
print()
print("Four ways to use the same pool. Throughout, the verifier ranks a")
print(f"correct sample above an incorrect one {Q:.0%} of the time.")
print()
print(f"{'tau':>7}{'single':>10}{'vote':>10}{'verifier':>11}{'weighted':>11}"
      f"{'coverage':>11}")
print(f"{'':>7}{'':>10}{'':>10}{'argmax':>11}{'vote':>11}{'':>11}")
print("-" * 60)

table = {}
for tau in TAUS:
    P = pools[tau]
    row = {
        "single": single[tau],
        "vote": vt[tau],
        "argmax": float(np.mean([agg_argmax(P[i], MU) == 0
                                 for i in range(N_PROB)])),
        "weighted": float(np.mean([agg_weighted(P[i], MU) == 0
                                   for i in range(N_PROB)])),
    }
    table[tau] = row
    print(f"{tau:>7.2f}{row['single']:>10.1%}{row['vote']:>10.1%}"
          f"{row['argmax']:>11.1%}{row['weighted']:>11.1%}{cov[tau]:>11.1%}")

print()
print()
print(f"How each rule responds to verifier quality, at tau={TAU_STUDY}")
print("-- the temperature at which coverage peaks.")
print()
print(f"{'verifier':>10}{'ranks correct':>15}{'vote':>10}{'argmax':>11}"
      f"{'weighted':>11}")
print(f"{'mu':>10}{'above wrong':>15}{'':>10}{'':>11}{'':>11}")
print("-" * 57)
P = pools[TAU_STUDY]
byq, qof = {}, {}
for mu in MUS:
    qq = ranking_accuracy(mu)
    qof[mu] = qq
    r = {"vote": vt[TAU_STUDY],
         "argmax": float(np.mean([agg_argmax(P[i], mu) == 0
                                  for i in range(N_PROB)])),
         "weighted": float(np.mean([agg_weighted(P[i], mu) == 0
                                    for i in range(N_PROB)]))}
    byq[mu] = r
    print(f"{mu:>10.1f}{qq:>15.1%}{r['vote']:>10.1%}{r['argmax']:>11.1%}"
          f"{r['weighted']:>11.1%}")

print(f"""
The first table is self-consistency working, and the first row is why it works.

At tau=0 the generator is greedy: it follows the single highest-weight route
every time. All {NS} samples are identical, coverage equals single-sample
accuracy at {cov[0.0]:.1%}, and the vote returns exactly what one sample
returned. A pool of forty copies of one answer holds no more information than
the answer does.

Raise the temperature and the vote pulls away from the single sample. At
tau={TAU_STUDY} one sample is {single[TAU_STUDY]:.1%} accurate and the vote is
{vt[TAU_STUDY]:.1%} -- {vt[TAU_STUDY] - single[TAU_STUDY]:+.1%} against a sample
from the same distribution, and {vt[TAU_STUDY] - vt[0.0]:+.1%} against greedy
decoding.

The mechanism is the one cite:wang2023selfconsistency names, and this listing is
built so it is the only mechanism available. Several routes reach the correct
answer. Each one individually may be less likely than the single best wrong
route -- which is exactly what greedy decoding follows -- but their probabilities
SUM when you count answers instead of paths. Voting marginalises over the latent
route (eq:marginalise-over-paths); greedy decoding maximises over it. The two
disagree whenever the correct answer is reachable more ways than the most likely
wrong one.

Nothing here involves the model being more careful, or checking its work, or
noticing a mistake. It is an argmax-versus-sum distinction, and that is the whole
of self-consistency. Keep that in mind for the next listing, where a technique
that DOES ask the model to check its work behaves very differently.

The temperature column contains the configuration error worth knowing about.
Single-sample accuracy is best at tau={best_single}
({single[best_single]:.1%}) and falls monotonically -- {single[2.5]:.1%} by
tau=2.5, because high temperature derails chains outright. The vote moves the
other way, {vt[0.0]:.1%} to {vt[2.5]:.1%}, and flattens out past tau={TAU_STUDY}
rather than turning over sharply within the range swept.

So the two objectives want different settings, and **a system whose temperature
was tuned for single-sample accuracy is at the wrong setting for
self-consistency** -- worth {vt[TAU_STUDY] - vt[best_single]:+.1%} here. Coverage
peaks at tau={TAU_STUDY} ({cov[TAU_STUDY]:.1%}) and then declines, which is the
signal to watch: past that point extra temperature is destroying correct samples
rather than diversifying them, and the vote's flatness is hiding it.

The second table adds a verifier and asks what else the pool is worth.

The pattern in the argmax column is the important one. It rises to
{table[1.0]['argmax']:.1%} at tau=1.0 and then FALLS to {table[2.5]['argmax']:.1%}
at tau=2.5, while coverage over the same range is essentially flat. Picking the
single highest-scoring sample is an extreme-value problem: with {NS} samples and
a verifier that is right {Q:.0%} of the time, the top score increasingly belongs
to whichever wrong sample got the luckiest draw. More diversity gives it more
chances. **Selecting by argmax over a large pool optimises against the verifier's
errors**, which is the effect ch:rsn-test-time-compute warned about, measured.

Weighted voting -- summing verifier scores per distinct answer rather than
trusting a single top score -- peaks at {table[TAU_STUDY]['weighted']:.1%} and is
ahead of argmax everywhere from tau=0.75 up. It is harder to fool because one
lucky score has to outweigh the accumulated support of an answer several samples
reached.

The third table sweeps verifier quality at fixed temperature, and it is where the
recommendation comes from -- including its limit.

With a useless verifier (mu=0, ranking correct above incorrect
{qof[0.0]:.1%} of the time -- chance), argmax collapses to {byq[0.0]['argmax']:.1%},
below even a single sample, because it is now deliberately selecting the most
extreme noise draw. Weighted voting gets {byq[0.0]['weighted']:.1%}. The plain
vote gets {byq[0.0]['vote']:.1%}.

That last comparison is the honest limit of the recommendation, and it is not
what I expected to find. Weighted voting does NOT degrade gracefully into plain
voting when the verifier is worthless -- it degrades into a randomly-weighted
vote, which is a noisier estimator of the same thing, and it loses
{byq[0.0]['vote'] - byq[0.0]['weighted']:.1%} for the privilege.

From mu=0.4 upward -- a verifier that ranks correctly {qof[0.4]:.1%} of the time,
which is a low bar -- weighted voting leads: {byq[0.4]['weighted']:.1%} against
the vote's {byq[0.4]['vote']:.1%} and argmax's {byq[0.4]['argmax']:.1%}. It stays
ahead of argmax until the verifier is nearly perfect ({qof[2.2]:.1%}), where the
two converge, and at mu=4.0 argmax is marginally ahead at
{byq[4.0]['argmax']:.1%} against {byq[4.0]['weighted']:.1%}.

So the rule is not "always weight". It is: measure the verifier's ranking
accuracy, and if it is meaningfully above chance, weight; if it is at chance,
count. Argmax is correct only when the verifier is close to perfect, which in
practice means an executable check rather than a learned one -- and it is the
default in most implementations, which is the wrong default for every learned
verifier in the middle of this table.

One boundary on all of it. Every number here is capped by the coverage column,
and coverage is a property of the generator. Aggregation decides how much of what
sampling produced you actually collect; it cannot produce anything.""")
```

The second listing keeps the same generator and adds a revision loop.

```python {tier=A name=critic-error-correlation}
"""Why voting works and reflection does not, measured side by side.

cite:huang2024selfcorrect's result is that intrinsic self-correction -- a model
revising its own answer using only its own capabilities -- does not improve
reasoning performance and often degrades it, while correction guided by external
feedback does help. Those two findings are usually reported together as a
puzzle: the model can clearly criticise, so why does criticising itself not
work?

This listing takes the previous one's setup and adds a revision loop
(eq:correlated-critic). A proposal is judged by a critic; if the critic rejects
it, the solver proposes again. Three critics, matched so the comparison is about
CORRELATION and not about competence:

  self-check   the solver's own judgement -- sample again and see whether the
               proposal is what it would say
  independent  a critic with an IDENTICAL confusion matrix whose errors fall
               elsewhere
  oracle       knows the answer

The self-check critic is not a weakened version of the others. It accepts correct
answers and catches wrong ones at exactly the same rates. The only thing that
differs is what it is wrong ABOUT.
"""
import numpy as np
from collections import Counter

rng = np.random.default_rng(811)

N_PROB = 8000
R = 12
P_CORRECT_ROUTE = 0.30
TAU = 1.0
M_CHECK = 5                 # samples the self-check critic draws
ROUNDS = 4

logits = rng.normal(size=(N_PROB, R))
is_correct = rng.random((N_PROB, R)) < P_CORRECT_ROUTE
route_ans = np.where(is_correct, 0, rng.integers(1, 5, size=(N_PROB, R)))

z = logits / TAU
z = z - z.max(1, keepdims=True)
PR = np.exp(z)
PR /= PR.sum(1, keepdims=True)
CUM = PR.cumsum(1)


def draw(idx_rows, n):
    """Draw n samples for each problem in idx_rows."""
    u = rng.random((len(idx_rows), n))
    j = (u[:, :, None] > CUM[idx_rows][:, None, :]).sum(2).clip(0, R - 1)
    return np.take_along_axis(route_ans[idx_rows], j, axis=1)


ALL = np.arange(N_PROB)
# Per-problem answer distribution, used to reason about what the pool contains.
p_correct = np.array([PR[i][route_ans[i] == 0].sum() for i in ALL])
pool = draw(ALL, 200)
modal = np.array([Counter(pool[i].tolist()).most_common(1)[0][0]
                  for i in ALL])

print(f"{N_PROB} problems, {R} routes each, temperature {TAU}.")
print(f"A single sample is correct {float(np.mean(draw(ALL, 1)[:, 0] == 0)):.1%}"
      " of the time.")
print(f"The correct answer is the modal one for {float(np.mean(modal == 0)):.1%}"
      " of problems.")
print()
print()


def self_check(idx_rows, proposals, t):
    """The solver judging itself: draw M_CHECK more samples and accept the
    proposal if it reappears at least t times. This is what "are you sure?"
    amounts to when the reviewer and the author are the same distribution, and
    t is how sceptically the question is asked -- t=1 is a gentle "does this
    still look right", t=4 is "convince me"."""
    s = draw(idx_rows, M_CHECK)
    return (s == proposals[:, None]).sum(1) >= t


def oracle_check(idx_rows, proposals):
    return proposals == 0


# Calibrate an INDEPENDENT critic to the self-check critic's measured accuracy.
probe = draw(ALL, 1)[:, 0]
STRICT = [1, 2, 3, 4]
sc_of = {t: self_check(ALL, probe, t) for t in STRICT}
RATES = {t: (float(np.mean(sc_of[t][probe == 0])),
             float(np.mean(~sc_of[t][probe != 0]))) for t in STRICT}


def independent_check(idx_rows, proposals, tpr, tnr):
    """A critic with the SAME confusion matrix as the self-check critic -- same
    rate of accepting correct proposals, same rate of rejecting wrong ones --
    whose errors fall independently of which problem it is looking at.

    Matching the full confusion matrix rather than overall accuracy matters: two
    critics with equal accuracy can sit at completely different operating
    points, and then the comparison measures the operating point instead of the
    correlation."""
    truth = proposals == 0
    u = rng.random(len(proposals))
    return np.where(truth, u < tpr, u > tnr)


print("Each critic, measured on one round of proposals. t is how many of the")
print(f"{M_CHECK} re-samples must match the proposal for the self-check critic to")
print("accept it. The independent critic is given the SAME two rates.")
print()
print(f"{'strictness t':>14}{'accepts a':>13}{'rejects a':>13}{'overall':>11}")
print(f"{'':>14}{'correct one':>13}{'wrong one':>13}{'accuracy':>11}")
print("-" * 51)
good = probe == 0
for t in STRICT:
    tpr, tnr = RATES[t]
    ov = float(np.mean(sc_of[t] == good))
    print(f"{t:>14}{tpr:>13.1%}{tnr:>13.1%}{ov:>11.1%}")

print()
print()
print(f"Revision loop: propose; if the critic rejects, propose again; "
      f"{ROUNDS} rounds.")
print("Accuracy at the end, for the self-check critic and for an independent")
print("critic with an IDENTICAL confusion matrix.")
print()


# An independent critic is a different model, so it has its own preferred
# answer. Give it one that is correct as often as the solver's mode is, but on
# an independently chosen set of problems.
indep_pref = np.where(rng.random(N_PROB) < float(np.mean(modal == 0)),
                      0, rng.integers(1, 5, size=N_PROB))
GAMMA = 0.75          # how strongly a revision moves toward the critique


def run(kind, t, policy="resample", rounds=ROUNDS):
    """policy='resample' redraws from the solver. policy='toward' regenerates
    CONDITIONED on the critique, which pulls the answer toward whatever the
    critic would have said -- which is what "reconsider, given this objection"
    does in practice."""
    cur = draw(ALL, 1)[:, 0]
    tpr, tnr = RATES[t]
    out = [float(np.mean(cur == 0))]
    for _ in range(rounds):
        if kind == "self":
            keep = self_check(ALL, cur, t)
        elif kind == "indep":
            keep = independent_check(ALL, cur, tpr, tnr)
        elif kind == "oracle":
            keep = oracle_check(ALL, cur)
        else:
            keep = np.ones(N_PROB, dtype=bool)
        redo = np.flatnonzero(~keep)
        if len(redo):
            cur = cur.copy()
            fresh = draw(redo, 1)[:, 0]
            if policy == "toward" and kind in ("self", "indep"):
                pref = modal[redo] if kind == "self" else indep_pref[redo]
                pull = rng.random(len(redo)) < GAMMA
                cur[redo] = np.where(pull, pref, fresh)
            else:
                cur[redo] = fresh
        out.append(float(np.mean(cur == 0)))
    return out


none = run("none", 1)
orac = run("oracle", 1)
print(f"{'':>14}{'redraw on reject':>27}{'revise toward critique':>29}")
print(f"{'strictness t':>14}{'self-check':>14}{'independent':>13}"
      f"{'self-check':>15}{'independent':>14}")
print("-" * 70)
selfc, indep, selft, indt = {}, {}, {}, {}
for t in STRICT:
    selfc[t] = run("self", t)
    indep[t] = run("indep", t)
    selft[t] = run("self", t, "toward")
    indt[t] = run("indep", t, "toward")
    print(f"{t:>14}{selfc[t][ROUNDS]:>14.1%}{indep[t][ROUNDS]:>13.1%}"
          f"{selft[t][ROUNDS]:>15.1%}{indt[t][ROUNDS]:>14.1%}")
print(f"{'none':>14}{none[ROUNDS]:>14.1%}{none[ROUNDS]:>13.1%}"
      f"{none[ROUNDS]:>15.1%}{none[ROUNDS]:>14.1%}")
print(f"{'oracle':>14}{orac[ROUNDS]:>14.1%}{'--':>13}{'--':>15}{'--':>14}")

T_HARD = 3
print()
print()
print(f"Where does the self-check critic go wrong? At t={T_HARD}, split by")
print("whether the solver's modal answer is the correct one.")
print()
print(f"{'problems where the mode is':>30}{'count':>8}{'accepts a':>13}"
      f"{'rejects a':>13}")
print(f"{'':>30}{'':>8}{'correct one':>13}{'wrong one':>13}")
print("-" * 64)
sch = sc_of[T_HARD]
split = {}
for name, m in (("correct", modal == 0), ("wrong", modal != 0)):
    g = good & m
    b = (~good) & m
    tpr = float(np.mean(sch[g])) if g.any() else float("nan")
    tnr = float(np.mean(~sch[b])) if b.any() else float("nan")
    split[name] = (int(m.sum()), tpr, tnr)
    print(f"{name:>30}{int(m.sum()):>8}{tpr:>13.1%}{tnr:>13.1%}")

n0, orc = none, orac
vote_acc = float(np.mean(modal == 0))
gaps = ", ".join("%+.1f%%" % (100 * (indep[t][ROUNDS] - selfc[t][ROUNDS]))
                 for t in STRICT)
best_redraw = max(selfc[t][ROUNDS] for t in STRICT)
best_toward = max(selft[t][ROUNDS] for t in STRICT)
best_itoward = max(indt[t][ROUNDS] for t in STRICT)
print(f"""
The first table is the critic, and it behaves sensibly. Asking more sceptically
trades one error for the other in the ordinary way: at t=1 it accepts a correct
proposal {RATES[1][0]:.1%} of the time and catches a wrong one {RATES[1][1]:.1%}
of the time; at t=4 those are {RATES[4][0]:.1%} and {RATES[4][1]:.1%}. Overall
accuracy improves throughout, from {float(np.mean(sc_of[1] == good)):.1%} to
{float(np.mean(sc_of[4] == good)):.1%}. On any summary statistic this is a critic
getting better at its job.

The second table is the revision loop, and it holds three results.

First: with the redraw policy, self-correction helps a little. The best strictness
takes accuracy from {none[ROUNDS]:.1%} to {best_redraw:.1%}. That is real, and it
is a long way below the oracle's {orc[ROUNDS]:.1%} -- which is the same loop,
same solver, same number of rounds, with a critic that actually knows.

Second: an independent critic with an IDENTICAL confusion matrix does better at
every strictness, by {gaps}. Same acceptance rate on correct proposals, same
rejection rate on wrong ones, different outcome. The difference is not
competence; it is WHERE the errors fall (eq:correlated-critic).

Third, and this is the one to carry: under the "revise toward the critique"
policy -- where a rejected answer is regenerated conditioned on the objection
rather than redrawn from scratch, which is what reconsidering actually does --
self-correction reaches {best_toward:.1%}.

Compare that with the majority vote over the same generator, which is
{vote_acc:.1%}.

Those are the same number, and they are the same number for a reason.
**Self-correction against your own judgement is a slow, sequential, expensive
implementation of self-consistency.** Revising toward what you would say on
reflection moves the answer toward your modal answer, and the modal answer is
exactly what voting returns in one parallel batch. The reflection loop cannot
exceed it, because there is nothing in the loop that was not already in the
distribution being sampled. The independent critic under the same policy reaches
{best_itoward:.1%}, and the difference between those two columns is the entire
value of the critic being a different system.

The third table shows why the ceiling sits where it does, and it is the sharpest
number here.

At t={T_HARD}, on problems where the solver's modal answer is already correct, the
self-check critic accepts a correct proposal {split['correct'][1]:.1%} of the time
and rejects a wrong one {split['correct'][2]:.1%} of the time. A useful critic.

On problems where the mode is WRONG, it accepts a correct proposal
{split['wrong'][1]:.1%} of the time.

That is the whole failure in one number. On exactly the problems the system gets
wrong, a correct answer that does turn up is thrown away nine times in ten,
because the critic's test is "is this what I would say?" and what it would say on
those problems is wrong. The critic is not merely unhelpful where it matters. It
is inverted.

So voting and reflection are not two techniques with different strengths. They
are the same information used two ways, and one of them costs a sequential round
trip per revision.

Voting AGGREGATES: it reads the whole distribution and returns its mode. It never
asks the model to evaluate anything, so there is no second judgement that could
be correlated with the first.

Reflection FILTERS: it conditions on a proposal and asks the model to judge it.
That judgement is computed by the distribution that produced the proposal, so
where the distribution is wrong the judgement is wrong in the same way, and the
filter discards the samples that would have rescued it.

One honest note on what this listing does and does not show. It reproduces
cite:huang2024selfcorrect's finding that intrinsic self-correction adds nothing
the model did not already contain, and their finding that external feedback does
help. It does NOT reproduce the outright DEGRADATION they report on some tasks,
and the reason is a mechanism this model omits: a real model asked to reconsider
will sometimes abandon a correct answer simply because it was challenged,
regardless of what its own distribution says. That is instruction-following under
pressure rather than a property of the reasoning distribution, and leaving it out
makes the picture here optimistic rather than pessimistic.

The practical question is therefore not "is my critic any good" -- the first table
shows that can be answered yes while the loop delivers almost nothing. It is
**how correlated is my critic's error with my solver's**, and the cheapest large
improvement available is not a better critic but a differently-wrong one: another
model, another training lineage, or an executable check that is not a model at
all, which is ch:rsn-tool-assisted's subject.""")
```

## 9. Practical Example

The first listing gives each of $6{,}000$ problems twelve hidden routes with random weights. A
route reaches the correct answer with probability $0.30$. Wrong routes are grouped onto four
distinct wrong answers, so a wrong answer can also be reached in several ways. Each pool holds
$40$ samples.

```
    tau   single sample   coverage   majority vote
--------------------------------------------------
   0.00           29.8%      29.8%           29.8%
   0.15           28.3%      52.7%           30.0%
   0.30           26.8%      72.3%           31.0%
   0.50           24.7%      86.9%           32.3%
   0.75           23.1%      92.6%           34.4%
   1.00           21.3%      95.1%           36.3%
   1.50           17.5%      95.9%           38.2%
   2.50           12.6%      94.7%           38.7%
```

The first row is the whole argument. At $\tau = 0$ every sample is the same route. Coverage equals
single-sample accuracy, and the vote returns exactly what greedy decoding returns. Diversity is not
a nice extra. Without it there is nothing to add up.

At $\tau = 1.5$ a single sample is $17.5\%$ accurate, and the vote is $38.2\%$. That is $+20.7$
points over a single sample from the same distribution, and $+8.4$ over greedy. Only one mechanism
can explain this in the setup. Several routes reach the correct answer, each less likely on its own
than the best wrong route. Their probabilities add up when you count answers instead of paths
({{eq:marginalise-over-paths}}).

The temperature columns reveal a setting mistake worth naming. Single-sample accuracy is best at
$\tau = 0$ and falls steadily to $12.6\%$. The vote rises to $38.7\%$. **A system whose temperature
was tuned for single-sample accuracy is at the wrong setting for self-consistency.** The signal for
the upper limit is coverage. It peaks at $\tau = 1.5$ and then declines. Past that point, extra
temperature destroys correct samples rather than adding variety, and the vote's flat line hides it.

Now add a verifier that ranks a correct sample above an incorrect one $72\%$ of the time:

```
    tau    single      vote   verifier   weighted   coverage
                                argmax       vote           
------------------------------------------------------------
   0.50     24.7%     32.3%      50.5%      46.5%      86.9%
   0.75     23.1%     34.4%      52.4%      53.7%      92.6%
   1.00     21.3%     36.3%      52.6%      59.2%      95.1%
   1.50     17.5%     38.2%      47.9%      61.4%      95.9%
   2.50     12.6%     38.7%      38.1%      57.5%      94.7%
```

The argmax column peaks at $52.6\%$ and then *falls* to $38.1\%$, while coverage stays flat. That
is {{eq:argmax-extreme-value}} in action. With $40$ samples and an imperfect scorer, the top score
more and more often belongs to whichever wrong sample got the luckiest draw. More diversity gives
the wrong samples more chances. Selecting the maximum of an imperfect score over a growing pool
optimises against the scorer's errors.

Weighted voting peaks at $61.4\%$. It leads argmax everywhere from $\tau = 0.75$ upward, because a
lucky score must outweigh an answer's combined support. Here is a sweep of verifier quality at
$\tau = 1.5$:

```
  verifier  ranks correct      vote     argmax   weighted
        mu    above wrong                                
---------------------------------------------------------
       0.0          49.9%     38.2%      18.4%      33.9%
       0.4          61.2%     38.2%      31.3%      48.4%
       0.8          71.5%     38.2%      49.1%      61.3%
       1.4          83.8%     38.2%      71.1%      76.6%
       2.2          94.1%     38.2%      87.9%      88.3%
       4.0          99.8%     38.2%      95.5%      94.9%
```

At chance level ($\mu = 0$, a verifier no better than a coin flip), argmax collapses to $18.4\%$.
That is worse than a single sample, because it is actively choosing the most extreme noise. The
honest limit of the advice is in the same row. Weighted voting gets $33.9\%$, against the plain
vote's $38.2\%$. It does *not* fall back smoothly into plain voting. It falls back into a vote with
random weights, which is a noisier estimate of the same thing.

From $\mu = 0.4$, a verifier right $61.2\%$ of the time (a low bar), weighted voting beats both
other rules. It stays ahead of argmax until the verifier is nearly perfect. So the rule is this.
Measure the verifier's ranking accuracy. If it is clearly above chance, weight the votes. If it is
at chance, just count them. Use argmax only when the check is essentially exact, which in practice
means executable (code or tests) rather than learned.

The second listing adds a revision loop at $\tau = 1.0$. There, a single sample is $29.5\%$
accurate, and the correct answer is the modal one for $36.8\%$ of problems.

```
  strictness t    accepts a    rejects a    overall
                correct one    wrong one   accuracy
---------------------------------------------------
             1        86.5%        23.9%      42.7%
             2        62.4%        54.2%      56.6%
             3        37.4%        76.4%      64.8%
             4        16.7%        91.3%      69.0%
```

Asking more sceptically trades one error for the other. The critic's overall accuracy improves from
$42.7\%$ to $69.0\%$. On any summary statistic, this critic is getting better. Now the loop:

```
                         redraw on reject       revise toward critique
  strictness t    self-check  independent     self-check   independent
----------------------------------------------------------------------
             1         33.3%        36.0%          35.3%         38.3%
             2         34.5%        36.2%          36.5%         39.1%
             3         32.0%        33.2%          36.0%         36.4%
             4         31.4%        31.4%          35.5%         35.8%
          none         29.8%        29.8%          29.8%         29.8%
        oracle         72.7%           --             --            --
```

There are three results.

First, self-correction helps a little, from $29.8\%$ to $34.5\%$. The *oracle* critic, the same
loop with a critic that really knows the answer, reaches $72.7\%$. That gap is what correlation is
costing.

Second, the independent critic beats the self-check critic at every strictness level
($+2.7, +1.7, +1.2, +0.0$ points). It does so with an *identical* confusion matrix. Equal
$\alpha$, equal $\beta$, different outcome. The difference is entirely the
$\text{Cov}$ term in {{eq:recoverable-mass}}.

Third, under the revise-toward-critique policy, self-correction reaches $36.5\%$, against a
majority vote of $36.8\%$. Those are the same number, which is {{eq:reflection-is-voting}}.
Revising toward what you would say on reflection moves the answer toward your modal answer. The
vote returns the modal answer directly, in one parallel batch instead of four rounds one after
another. The independent critic under the same policy reaches $39.1\%$. That difference is the
entire value of the critic being a different system.

The last table shows exactly where the failure happens:

```
    problems where the mode is   count    accepts a    rejects a
                                        correct one    wrong one
----------------------------------------------------------------
                       correct    2943        54.2%        91.3%
                         wrong    5057        10.6%        71.2%
```

Where the mode is correct, the self-critic is useful. Where the mode is wrong, it accepts a correct
proposal only $10.6\%$ of the time. Those are the $5{,}057$ problems you were hoping to fix. A
correct answer that does turn up gets thrown away nine times in ten. The critic's test is "is this
what I would say?", and on these problems what it would say is wrong.

One caveat, stated in the listing and worth repeating. This reproduces
{{cite:huang2024selfcorrect}}'s finding that intrinsic self-correction adds nothing the model did
not already contain, and that external feedback helps. It does not reproduce the outright
*degradation* (getting worse) they report on some tasks. The model here leaves out a real
mechanism: giving up a correct answer just because it was challenged. Leaving that out makes these
numbers *optimistic*, that is, better than real life.

## 10. Production Considerations

Tune temperature for the combined answer, not for one sample. Suppose you deploy self-consistency
on a system tuned at temperature $0.2$ for single-answer quality. Then you are leaving most of the
benefit on the table. Sweep temperature against the vote, and use coverage as the signal to stop.
When coverage stops rising, more temperature is just destroying samples.

Normalise answers before counting. Voting tests whether extracted answers are equal. A mediocre
*extractor* (the code that pulls the final answer out of the text) silently turns self-consistency
into picking a random sample from the pool.

Default to weighted voting when you have any real verifier signal. Measure the signal first.
*Pairwise ranking accuracy* (how often the verifier scores a correct sample above a wrong one) on a
*held-out set* (data kept aside for testing) is cheap to measure, and it is the number that picks
the rule. Save pure argmax for executable checks.

Do not log the vote margin as confidence without calibrating it. It measures how concentrated the
generator is. When errors are systematic, it is widest exactly where the system is confidently
wrong ({{ch:rsn-test-time-compute}}).

Treat intrinsic reflection loops as a *cost centre* (something that costs money without proven
return) until shown otherwise. They are sequential and expensive. On correctness tasks,
{{eq:reflection-is-voting}} says their ceiling is a number you can get in one parallel batch. If
you have one in production, the measurement that settles it is an *ablation*: a test where you
swap out one part. Use the same budget, and compare voting against reflecting.

Where you do want criticism, pay for independence rather than quality. A second model from a
different *lineage* (a different training history), a critic with a different prompt, or best of
all an executable check will beat a better copy of the same system. {{eq:recoverable-mass}} says
why.

## 11. Common Mistakes

**Running self-consistency at low temperature.** At $\tau \to 0$ the vote is greedy decoding, at
$n$ times the cost. This is the single most common way to deploy the technique and get nothing.

**Picking the highest-scoring sample.** It feels natural, and it gets worse as the pool grows
({{eq:argmax-extreme-value}}). With a verifier at chance level, it is worse than taking one sample
at random.

**Judging a critic by its accuracy.** Accuracy mixes $\alpha$ and $\beta$ through the base rate.
Neither of those decides the loop's value. {{sec:9-practical-example}} improves critic accuracy by
26 points with no improvement in the loop.

**Assuming a better self-critic will fix reflection.** The limit in {{eq:reflection-is-voting}} is
built into the setup. Improving the critic moves it along its own operating curve, but it does not
change which problems it is wrong about.

**Reading {{cite:madaan2023selfrefine}} and {{cite:huang2024selfcorrect}} as
contradictory.** They measure different kinds of task. Where recognising is an easier computation
than generating, reflection has room to help. Where they are the same computation, it does not.

**Using agreement as a stopping rule in an agent loop.** If the agent's errors are systematic,
agreement arrives fastest on exactly the cases it gets wrong.

## 12. Failure Modes

*Voting at zero temperature.* It is silent and expensive. On a dashboard it looks just like
success, because accuracy is unchanged while cost is $n$ times higher.

*Answer-extraction collapse.* If normalisation is too strict, every sample is its own answer, and
the vote just returns the first sample. You can detect this by logging the modal answer's share. A
share near $1/n$ means the vote is not really voting.

*Verifier gaming at scale.* Suppose argmax accuracy improves during evaluation at
$n=8$ but gets worse in production at $n=64$. That is {{eq:argmax-extreme-value}}. It looks like the
model got worse, when really the selection rule is to blame.

*Reflection loops that never terminate.* A critic with low $\alpha$ keeps rejecting correct answers
forever. Cap the number of rounds, and treat hitting the cap as a failure.

*Confidently reinforced consensus.* Reflection with a self-critic pushes the answer toward the mode
({{eq:reflection-is-voting}}). So on problems where the mode is wrong, the loop makes the system
more confident in a wrong answer, and it also produces a well-argued justification for it.

## 13. Alternatives

**A learned verifier.** {{cite:cobbe2021gsm8k}} and {{cite:lightman2023verify}} train a model to
score solutions. That raises $\mu$ in {{eq:argmax-extreme-value}} and makes selection worth more at
every budget. {{ch:rsn-supervision}} covers how these are trained, and why *process supervision*
(scoring each step) differs from *outcome supervision* (scoring only the final answer).

**Search rather than restart.** {{cite:yao2023tot}} and {{cite:snell2024testtime}}'s *beam
search* against a *process reward model* spend the budget on branching out from partial solutions.
That fixes bad starts the model cannot recover from, rather than randomness.

**More samples.** {{cite:brown2024monkeys}}: if coverage is still climbing, extra samples are the
cheapest improvement available, and they run in parallel.

**External feedback loops.** This is {{cite:huang2024selfcorrect}}'s positive case, and the subject
of {{ch:rsn-tool-assisted}}. A code interpreter, a test suite, or a retrieved document breaks the
correlation in {{eq:correlated-critic}}, because it is not a sample from the model.

**Debate between differently-prompted instances.** Several copies of the model, each prompted
differently, argue with each other. This is a cheap stand-in for independence. It is
{{maturity:EMERGING}}. Its value should be measured as error covariance, not assumed from how the
idea is framed.

## 14. Evaluation

Report the vote against greedy decoding at the *same* temperature. Also report it against greedy
at greedy's own best temperature. Only the second comparison tells you what self-consistency
bought. Only the first tells you whether your temperature is set correctly.

Log the modal share, not just accuracy. It reveals answer-extraction failure. It is the quantity
that {{eq:vote-condition}} makes predictions from. And it costs almost nothing.

Measure your verifier's pairwise ranking accuracy on a held-out pool that contains both correct and
incorrect samples. That single number picks between voting, weighting and argmax.

For any reflection loop, measure the critic's $\alpha$ and $\beta$ *separately for cases where the
system was right and cases where it was wrong*. That table predicts the loop's value. The overall
confusion matrix does not.

And run the ablation that matters: the same token budget spent on voting, versus spent on
reflecting. {{eq:reflection-is-voting}} predicts a tie on correctness tasks. A tie is a strong
argument for the cheaper, parallel option.

## 15. Advanced Concepts

**Universal self-consistency.** Where answers cannot be compared for equality, you can ask a model
to group the samples into *clusters* of similar answers and pick the largest cluster. That extends
voting to free-form outputs. But it brings back exactly the correlation problem this chapter is
about, because the model doing the clustering is the generator. It should be measured, not
assumed. {{maturity:EMERGING}}.

**Adaptive sample counts.** Stop sampling once the vote's margin is decisive. This saves most of
the budget on easy problems. It is the voting version of {{ch:rsn-test-time-compute}}'s early
stopping. The subtle point is that the margin is not calibrated. So the stopping rule inherits the
dependence on the shape of the errors.

**Error covariance as the design variable.** {{eq:recoverable-mass}} suggests building groups of
critics for *decorrelation* (making their errors fall in different places) rather than for
accuracy. That means different base models, different data, different prompting lineages. This is
the same principle as ensemble diversity in {{ch:rsn-vs-generation}}, and it arrives for the same
reason.

**Where the boundary really is.** {{eq:reflection-is-voting}} predicts that reflection helps
exactly when recognising is a different computation from generating. Making that testable in
advance is an open problem. You would want a measurable property of a task that says whether
self-criticism has room to help. That would settle the Self-Refine versus self-correct
disagreement task by task, rather than paper by paper. {{maturity:RESEARCH FRONTIER}}.

## 16. Connection to Previous Chapters

{{ch:rsn-test-time-compute}} showed the vote converging to the generator's mode and put a limit on
it with {{eq:vote-condition}}. This chapter measured what that mode is worth against greedy
decoding. It found that the gap is created by *diversity*. That is why the coverage curve from the
same chapter is also the right signal for setting temperature.

{{ch:rsn-cot}}'s faithfulness result is the direct ancestor of {{eq:correlated-critic}}. A model's
account of its own answer is computed by the same weights that produced it, so it cannot be an
independent check. Reflection is that finding applied to a *control loop* (a process that acts and
then corrects itself) instead of to an explanation.

{{ch:rsn-vs-generation}} warned that disagreement within an ensemble measures how differently the
models *extrapolate* (guess beyond what they saw), not how far you are from the training data.
That is the same principle as {{eq:recoverable-mass}}. Both say the useful quantity is covariance
rather than quality.

Coming next: {{ch:rsn-supervision}} builds the verifier that {{eq:argmax-extreme-value}} says is
worth so much. {{ch:rsn-tool-assisted}} covers the case where the critic is not a model at all.
That is the only clean escape from {{eq:correlated-critic}}.

## 17. Exercises

1. In the first listing, set `P_CORRECT_ROUTE` to $0.6$, so most routes are correct. Before
   running it, predict what happens to the gap between greedy decoding and the vote. Then explain
   the result using {{eq:marginalise-over-paths}}.

2. Change `wrong_group` so that all wrong routes lead to a *single* wrong answer. Measure the vote
   across temperatures, and connect the result to {{eq:vote-condition}}.

3. Sweep the pool size `NS` at a fixed $\mu$, and plot argmax accuracy against it. Fit the decline,
   and compare it with the $\sqrt{2 \ln k}$ prediction of {{eq:argmax-extreme-value}}.

4. In the second listing, give the independent critic a *lower* accuracy than the self-check
   critic. Find the point where it stops winning. What does that crossover point tell you about how
   much independence is worth?

5. Add a fourth revision policy in which the critic's rejection is ignored half the time, at
   random. Explain why this can beat always obeying the critic.

6. Build a task where recognising really is easier than generating. Show that
   {{eq:reflection-is-voting}} does not apply to it. What property of the task made the difference?

## 18. Interview Questions

1. Why does self-consistency beat greedy decoding? Answer without using the words "checks" or
   "errors cancel".

2. You turn on self-consistency and accuracy does not move. Name three possible causes, and the
   measurement that tells them apart.

3. Why does picking the highest-scoring sample get worse as you sample more?

4. Two critics have the same accuracy. One improves your reflection loop and one does not. What is
   different, and how would you measure it?

5. {{cite:madaan2023selfrefine}} reports large gains from self-refinement.
   {{cite:huang2024selfcorrect}} reports none. Reconcile the two.

6. Your agent framework runs a reflect-and-revise loop. What experiment would you run to decide
   whether to keep it?

## 19. Research Questions

1. Can the error covariance between a solver and a critic be estimated cheaply before deployment?
   {{eq:recoverable-mass}} says it is the quantity that decides a loop's value.

2. Is there a way of combining answers that keeps voting's floor when the verifier is at chance,
   and argmax's ceiling when the verifier is perfect? It should avoid the loss weighted voting
   shows at $\mu = 0$.

3. What measurable property of a task predicts whether recognising is easier than generating for a
   given model? That is the condition under which {{eq:reflection-is-voting}} does not apply.

4. Can universal self-consistency be made robust to the fact that the clustering model is the
   generator? Or does it inherit {{eq:correlated-critic}} in full?

5. Does the best self-consistency temperature vary from problem to problem in a way you can
   predict before sampling? Would setting temperature per request beat one global setting?

## 20. Chapter Summary

Self-consistency works because voting *adds up* over reasoning paths, while greedy decoding *picks
the best single* path ({{eq:marginalise-over-paths}}). It was measured on a generator where that is
the only possible mechanism. There the vote beat greedy decoding by $8.4$ points, and beat a single
sample at the same temperature by $20.7$. It involves no checking, no second look, and no extra
reasoning. It is argmax versus sum.

Diversity is the required ingredient, and it has a cost. Single-sample accuracy fell steadily as
temperature rose, while the vote rose. So the temperature that is right for one answer is wrong for
combining many. Coverage, which peaked and then declined, is the signal for the upper limit.

With a verifier there are three rules, and the intuitive one is the worst. Argmax accuracy
*fell* from $52.6\%$ to $38.1\%$ as diversity rose, while coverage stayed flat. Selecting the
maximum of an imperfect score over a growing pool optimises against the scorer's errors
({{eq:argmax-extreme-value}}). Weighted voting led from a ranking accuracy of $61.2\%$ upward. It
only lost to argmax with near-perfect verifiers. But it lost to plain voting at chance level. So
the rule is: measure the verifier first.

Reflection is where the correlation problem bites. Two critics with identical confusion matrices
produced different outcomes. So what matters is not skill but where the errors fall
({{eq:recoverable-mass}}). The self-critic accepted a correct proposal only $10.6\%$ of the time on
problems whose modal answer was wrong. It was backwards exactly where it was needed. And revising
toward one's own critique reached $36.5\%$, against a majority vote of $36.8\%$: **intrinsic
reflection converges to self-consistency** ({{eq:reflection-is-voting}}). It gets there one step at
a time, for more money, with no ceiling above the vote.

So the practical summary is short. Sample in parallel. Combine answers by weighted vote if your
verifier beats chance, and by plain vote if it does not. Set the temperature for the combined
answer. And if you want criticism, get a critic that is wrong somewhere else.

## 21. Further Reading

{{cite:wang2023selfconsistency}} is short and worth reading for how it frames the method.
Marginalising over reasoning paths is the correct description, and everything in the first half of
this chapter follows from taking it literally.

{{cite:madaan2023selfrefine}} and {{cite:huang2024selfcorrect}} should be read one after the
other, with {{sec:6-mathematical-foundation}}'s reconciliation in mind. The disagreement is about
the type of task, and both papers are more careful than their headline numbers suggest.

{{cite:lightman2023verify}} is the natural next step and belongs to {{ch:rsn-supervision}}. It is
about building the verifier that this chapter kept finding to be the real limit.

Read {{cite:brown2024monkeys}} for the coverage side, if you have not read it after
{{ch:rsn-test-time-compute}}. Read {{cite:snell2024testtime}} for what search buys over starting
again from scratch.
